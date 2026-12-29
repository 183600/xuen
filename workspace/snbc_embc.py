"""SNBC-EMBC: Social-Norm-aware Balance-Constrained Embodied Multi-modal Behavior Controller.

Self-contained synthetic prototype: coupled CBF-QP for balance + social norms,
Bayesian norm-profile inference from social cues, and a norm/turn-taking behavior
automaton.  Only numpy is required.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import numpy as np


# ---------------------------------------------------------------------------
# Norm profiles and Bayesian belief
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class NormProfile:
    name: str
    r_base: float      # minimum base-center distance to human
    r_hand: float      # minimum end-effector distance to human
    speed_cap: float   # speed cap near human


PROFILES: Dict[str, NormProfile] = {
    "friend":    NormProfile("friend",    0.80, 0.25, 0.70),
    "colleague": NormProfile("colleague", 1.20, 0.40, 0.55),
    "stranger":  NormProfile("stranger",  1.80, 0.60, 0.35),
}


class SocialNormBelief:
    """Categorical posterior over norm profiles updated from human social cues."""

    def __init__(self, prior: Optional[Dict[str, float]] = None):
        if prior is None:
            prior = {"friend": 0.20, "colleague": 0.78, "stranger": 0.02}
        s = sum(prior.values())
        self.post: Dict[str, float] = {k: v / s for k, v in prior.items()}

    def _p_discomfort(self, profile: str, dist: float) -> float:
        r = PROFILES[profile].r_base
        # Soft step: high if inside personal radius, low if outside.
        return float(1.0 / (1.0 + np.exp(12.0 * (dist - r))))

    def update(self, cue: str, dist: float) -> None:
        if cue not in ("discomfort", "comfortable"):
            return
        new = {}
        for k, p in self.post.items():
            pd = self._p_discomfort(k, dist)
            lik = pd if cue == "discomfort" else (1.0 - pd)
            lik = float(np.clip(lik, 1e-4, 1.0))
            new[k] = p * lik
        s = sum(new.values())
        self.post = {k: v / s for k, v in new.items()}

    def robust_profile(self, q: float = 0.95) -> NormProfile:
        """Smallest radius profile whose cumulative posterior mass reaches q."""
        items = sorted(PROFILES.values(), key=lambda p: p.r_base)
        cum = 0.0
        for p in items:
            cum += self.post.get(p.name, 0.0)
            if cum >= q:
                return p
        return items[-1]

    def map_profile(self) -> str:
        return max(self.post, key=self.post.get)


# ---------------------------------------------------------------------------
# Small convex QP solver (dual coordinate descent) for min .5 z'Pz + q'z, Az<=b
# ---------------------------------------------------------------------------
class DualQP:
    def __init__(self, P: np.ndarray, q: np.ndarray, A: np.ndarray, b: np.ndarray):
        self.P = P
        self.q = q
        self.A = A
        self.b = b
        self.Pinv = np.linalg.inv(P)
        self.M = A @ self.Pinv @ A.T
        self.c = b + A @ self.Pinv @ q
        self.lam = np.zeros(A.shape[0])

    def solve(self, iters: int = 400, tol: float = 1e-9) -> np.ndarray:
        m = self.M.shape[0]
        lam = self.lam.copy()
        c = self.c
        M = self.M
        # projected coordinate descent on nonnegative dual
        for _ in range(iters):
            max_delta = 0.0
            for j in range(m):
                djj = M[j, j]
                if djj <= 1e-12:
                    continue
                g = c[j] + M[j] @ lam
                new = max(0.0, lam[j] - g / djj)
                delta = new - lam[j]
                if delta != 0.0:
                    lam[j] = new
                    # incremental gradient update: M @ lam changed by M[:,j]*delta
                    c = c + M[:, j] * delta  # NOTE: do not mutate shared c
                    max_delta = max(max_delta, abs(delta))
            if max_delta < tol:
                break
        # recompute true gradient to avoid drift then one final solve pass omitted
        # (small problem; incremental update is exact enough).  Use exact solve below:
        # Find lam by re-running a few times with exact gradient every 20 sweeps.
        self.lam = lam
        z = -self.Pinv @ (self.q + self.A.T @ lam)
        return z


def solve_qp_admm(P, q, A, b, warm=None, rho=2.0, iters=800,
                  tol=1e-7):
    """ADMM for min .5 z'Pz + q'z  s.t. A z <= b (slack form A z + s = b, s>=0)."""
    n = A.shape[1]
    m = A.shape[0]
    M = P + rho * (A.T @ A)
    Minv = np.linalg.inv(M)
    z = np.zeros(n) if warm is None else warm.copy()
    s = np.maximum(0.0, b - A @ z)
    u = np.zeros(m)
    for k in range(iters):
        rhs = -q + rho * (A.T @ (b - s - u))
        z_new = Minv @ rhs
        az = A @ z_new
        s_new = np.maximum(0.0, b - az - u)
        u = u + az + s_new - b
        primal = np.max(np.abs(az + s_new - b))
        dual_change = np.max(np.abs(A.T @ (s_new - s)))
        z = z_new
        s = s_new
        if primal < tol and dual_change < tol:
            break
    return z, None


# ---------------------------------------------------------------------------
# Controller
# ---------------------------------------------------------------------------
@dataclass
class Affect:
    label: str = "calm"
    confidence: float = 0.85

    @property
    def margin_boost(self) -> float:
        return {"calm": 0.0, "anxious": 0.03, "excited": 0.01,
                "fatigued": 0.02}[self.label]


class SNBCController:
    """Coupled social-norm + balance controller with a behavior automaton."""

    def __init__(self,
                 human_pos: Tuple[float, float] = (0.0, 0.0),
                 affect: Optional[Affect] = None,
                 prior: Optional[Dict[str, float]] = None,
                 q_quantile: float = 0.95,
                 use_balance: bool = True,
                 use_social: bool = True,
                 use_inference: bool = True,
                 use_turn_taking: bool = True,
                 dt: float = 0.05):
        self.h = np.array(human_pos, dtype=float)
        self.affect = affect or Affect()
        self.belief = SocialNormBelief(prior)
        self.q = q_quantile
        self.use_balance = use_balance
        self.use_social = use_social
        self.use_inference = use_inference
        self.use_turn_taking = use_turn_taking
        self.dt = dt

        # physical parameters
        self.a = np.array([0.22, 0.22])     # support polygon half extents (m)
        self.lam_com = 0.6                  # arm extension -> CoM offset factor
        self.tau_dyn = 0.0                  # optional velocity -> margin proxy (disabled)
        self.delta0 = 0.04                  # base balance safety margin
        self.arm_lim = np.array([0.50, 0.50])
        self.robot_radius = 0.35
        self.soc_buffer = 0.02             # safety buffer on social constraints
        self.bal_buffer = 0.005            # solver/robustness buffer on balance

        # behavior / state
        self.b = np.array([-2.0, 0.0])
        self.e = np.zeros(2)
        self.state = "APPROACH"
        self.permission = False
        self.asked = False
        self.ask_time: Optional[float] = None
        self.denied = False
        self.t = 0.0
        self.est_profile = self.belief.robust_profile(self.q).name

    # ---- norm inference -------------------------------------------------
    def calibrate_social_cue(self, cue: str) -> None:
        if self.use_inference:
            d = float(np.linalg.norm(self.b - self.h))
            self.belief.update(cue, d)
            self.est_profile = self.belief.robust_profile(self.q).name

    def effective_radii(self) -> Tuple[float, float, float]:
        prof = PROFILES[self.belief.robust_profile(self.q).name]
        if not self.use_inference:
            prof = PROFILES["colleague"]
        if not self.use_social:
            return 0.0, 0.0, prof.speed_cap
        if self.permission:
            return self.robot_radius, max(0.35, 0.5 * prof.r_hand), prof.speed_cap
        return prof.r_base, prof.r_hand, prof.speed_cap

    # ---- balance reachability box --------------------------------------
    def arm_box(self, c_ext: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        cap = self.a - (self.delta0 + self.affect.margin_boost + self.bal_buffer)
        cap = np.maximum(cap, 0.0)
        lo = (-cap - c_ext) / self.lam_com
        hi = (cap - c_ext) / self.lam_com
        lo = np.maximum(lo, -self.arm_lim)
        hi = np.minimum(hi, self.arm_lim)
        return lo, hi

    def reachable_without_permission(self, goal: np.ndarray,
                                     c_ext: np.ndarray) -> bool:
        R_base, R_hand, _ = self.effective_radii()
        R_base_q = R_base + (self.soc_buffer if R_base > 1e-9 else 0.0)
        R_hand_q = R_hand + (self.soc_buffer if R_hand > 1e-9 else 0.0)
        if np.linalg.norm(goal - self.h) < R_hand_q:
            return False
        if R_base_q <= 1e-9:
            return True
        lo, hi = self.arm_box(c_ext)
        if np.any(lo > hi):
            return False
        # feasible base set b = goal - e, e in [lo, hi] (axis-aligned box).
        # We need EXISTS b in the box with ||b - h|| >= R_base, which is
        # equivalent to max_{b in box} ||b - h|| >= R_base (farthest corner).
        b_lo = goal - hi
        b_hi = goal - lo
        gaps = np.maximum(np.abs(b_lo - self.h), np.abs(b_hi - self.h))
        max_dist = float(np.linalg.norm(gaps))
        return max_dist >= R_base_q - 1e-9

    # ---- automaton transition ------------------------------------------
    def update_automaton(self, goal: np.ndarray, c_ext: np.ndarray,
                         human_speaking: bool) -> None:
        R_base, R_hand, _ = self.effective_radii()
        goal_hand_safe = np.linalg.norm(goal - self.h) >= (PROFILES[
            "colleague" if not self.use_inference else
            self.belief.robust_profile(self.q).name].r_hand if not self.permission else 0.35)
        can_without = self.reachable_without_permission(goal, c_ext)
        if self.permission:
            self.state = "EXECUTE"
            return
        if self.state in ("WAIT_TURN", "ASK", "EXECUTE", "DEFER"):
            if self.state == "WAIT_TURN" and (not human_speaking or not self.use_turn_taking):
                if goal_hand_safe:
                    self.state = "ASK"
                    self.asked = True
                    if self.ask_time is None:
                        self.ask_time = self.t
                else:
                    self.state = "DEFER"
            return
        if can_without:
            self.state = "APPROACH"
        elif not goal_hand_safe:
            self.state = "DEFER"
        elif human_speaking and self.use_turn_taking:
            self.state = "WAIT_TURN"
        else:
            self.state = "ASK"
            self.asked = True
            if self.ask_time is None:
                self.ask_time = self.t

    def grant_permission(self) -> None:
        self.permission = True
        self.state = "EXECUTE"

    def deny_permission(self) -> None:
        self.denied = True
        self.state = "DEFER"

    # ---- per-step control ------------------------------------------------
    def step(self, goal: np.ndarray, c_ext: Optional[np.ndarray] = None,
             human_speaking: bool = False) -> Dict[str, object]:
        c_ext = np.zeros(2) if c_ext is None else np.asarray(c_ext, dtype=float)
        goal = np.asarray(goal, dtype=float)
        self.update_automaton(goal, c_ext, human_speaking)

        R_base, R_hand, speed_cap = self.effective_radii()
        dt = self.dt
        ee = self.b + self.e
        delta_bal = self.delta0 + self.affect.margin_boost

        # desired task velocity
        if self.state in ("APPROACH", "EXECUTE"):
            v_des = np.clip(2.0 * (goal - ee), -0.8, 0.8)
        else:
            v_des = np.zeros(2)

        # variables z = [vbx, vby, vex, vey, s]
        w_task, w_b, w_e = 25.0, 0.05, 0.25
        w_s, w_s2 = 800.0, 200.0
        P = np.zeros((5, 5))
        # task cost: (vb + ve - v_des)^2
        J = np.array([[1.0, 0.0, 1.0, 0.0],
                      [0.0, 1.0, 0.0, 1.0]])
        P[:4, :4] += 2.0 * w_task * (J.T @ J)
        P[0, 0] += 2.0 * w_b
        P[1, 1] += 2.0 * w_b
        P[2, 2] += 2.0 * w_e
        P[3, 3] += 2.0 * w_e
        P[4, 4] += 2.0 * w_s2
        qvec = np.zeros(5)
        qvec[:4] += -2.0 * w_task * (J.T @ v_des)
        qvec[4] = w_s

        rows, rhs = [], []

        # speed box constraints
        v_cap = speed_cap if self.use_social else 0.8
        v_arm_cap = 0.7
        for idx, cap in ((0, v_cap), (1, v_cap), (2, v_arm_cap), (3, v_arm_cap)):
            r = np.zeros(5); r[idx] = 1.0; rows.append(r); rhs.append(cap)
            r = np.zeros(5); r[idx] = -1.0; rows.append(r); rhs.append(cap)
        # slack nonnegative  -s <= 0
        r = np.zeros(5); r[4] = -1.0; rows.append(r); rhs.append(0.0)

        # balance constraints: |lam*(e + dt*ve) + c_ext| + tau*|vb| <= a - delta
        if self.use_balance:
            cap = self.a - (delta_bal + self.bal_buffer)
            for axis in (0, 1):
                v_idx = 0 + axis        # vbx/vby
                ve_idx = 2 + axis       # vex/vey
                base_const = self.lam_com * self.e[axis] + c_ext[axis]
                coef_e = self.lam_com * dt
                for s_e in (+1.0, -1.0):
                    for s_v in (+1.0, -1.0):
                        r = np.zeros(5)
                        r[v_idx] = s_v * self.tau_dyn
                        r[ve_idx] = s_e * coef_e
                        rows.append(r)
                        rhs.append(cap[axis] - s_e * base_const)

        # social constraints with slack s (n^T (x + dt v - h) + s >= R)
        if self.use_social:
            R_base_q = R_base + (self.soc_buffer if R_base > 1e-9 else 0.0)
            R_hand_q = R_hand + (self.soc_buffer if R_hand > 1e-9 else 0.0)
            # base
            dvec_b = self.b - self.h
            nb = dvec_b / (np.linalg.norm(dvec_b) + 1e-9)
            r = np.zeros(5); r[0] = -dt * nb[0]; r[1] = -dt * nb[1]; r[4] = -1.0
            rows.append(r); rhs.append(float(nb @ dvec_b) - R_base_q)
            # end-effector
            dvec_e = ee - self.h
            ne = dvec_e / (np.linalg.norm(dvec_e) + 1e-9)
            r = np.zeros(5)
            r[0] = -dt * ne[0]; r[1] = -dt * ne[1]
            r[2] = -dt * ne[0]; r[3] = -dt * ne[1]; r[4] = -1.0
            rows.append(r); rhs.append(float(ne @ dvec_e) - R_hand_q)

        A = np.array(rows)
        rhs = np.array(rhs)
        z, _ = solve_qp_admm(P, qvec, A, rhs, rho=2.0, iters=600, tol=1e-7)

        vb = z[0:2]
        ve = z[2:4]
        s = max(0.0, float(z[4]))
        self.b = self.b + dt * vb
        self.e = np.clip(self.e + dt * ve, -self.arm_lim, self.arm_lim)
        self.t += dt

        # measured margins (negative = violation)
        bal_x = self.a[0] - delta_bal - (abs(self.lam_com * self.e[0] + c_ext[0])
                                         + self.tau_dyn * abs(vb[0]))
        bal_y = self.a[1] - delta_bal - (abs(self.lam_com * self.e[1] + c_ext[1])
                                         + self.tau_dyn * abs(vb[1]))
        bal_margin = float(min(bal_x, bal_y))
        dist_base = float(np.linalg.norm(self.b - self.h))
        dist_hand = float(np.linalg.norm(self.b + self.e - self.h))
        soc_margin_base = dist_base - R_base
        soc_margin_hand = dist_hand - R_hand

        return {
            "t": self.t,
            "state": self.state,
            "b": self.b.copy(),
            "e": self.e.copy(),
            "vb": vb,
            "slack": s,
            "goal_dist": float(np.linalg.norm((self.b + self.e) - goal)),
            "bal_margin": bal_margin,
            "soc_margin_base": soc_margin_base,
            "soc_margin_hand": soc_margin_hand,
            "dist_base": dist_base,
            "dist_hand": dist_hand,
            "est_profile": self.belief.robust_profile(self.q).name if self.use_inference else "colleague",
            "permission": self.permission,
        }


# ---------------------------------------------------------------------------
# Episode simulation
# ---------------------------------------------------------------------------
def simulate(scenario: str = "S1", variant: str = "coupled",
             steps: int = 400, seed: int = 0, verbose: bool = False) -> Dict[str, object]:
    rng = np.random.default_rng(seed)
    h = np.array([0.0, 0.0])
    prior = {"friend": 0.20, "colleague": 0.78, "stranger": 0.02}
    true_profile = "colleague"
    human_speaking_steps = 0
    c_ext = np.zeros(2)
    goal = np.array([1.35, 0.20])

    if scenario == "S1":
        true_profile = "colleague"
        goal = np.array([1.35, 0.20])
    elif scenario == "S2":
        true_profile = "stranger"
        goal = np.array([1.35, 0.20])
    elif scenario == "S3":
        true_profile = "colleague"
        goal = np.array([1.32, 0.25])
        c_ext = np.array([0.12, 0.0])
    elif scenario == "S4":
        true_profile = "colleague"
        goal = np.array([0.55, 0.10])
        human_speaking_steps = 60
    else:
        raise ValueError(scenario)

    use_balance = variant != "no_balance"
    use_social = variant != "no_social"
    use_inference = variant not in ("fixed_colleague",)
    use_turn_taking = variant != "no_turn_taking"

    ctrl = SNBCController(human_pos=tuple(h), prior=prior,
                          use_balance=use_balance, use_social=use_social,
                          use_inference=use_inference,
                          use_turn_taking=use_turn_taking)

    # For fixed_colleague, replace belief with a point mass.
    if variant == "fixed_colleague":
        ctrl.belief.post = {"friend": 0.0, "colleague": 1.0, "stranger": 0.0}

    true_prof = PROFILES[true_profile]
    log = []
    ask_observed = False
    ask_step = None
    interrupted = False
    permission_granted_step = None
    granted_wait = 0
    cue_emitted = 0

    for step in range(steps):
        human_speaking = step < human_speaking_steps
        # social cue from human according to true profile and distance
        d = float(np.linalg.norm(ctrl.b - h))
        if d < true_prof.r_base:
            cue = "discomfort"
        else:
            cue = "comfortable"
        if cue == "discomfort":
            cue_emitted += 1
        ctrl.calibrate_social_cue(cue)

        # human responds to ASK after delay
        if ctrl.state == "ASK":
            if not ask_observed:
                ask_observed = True
                ask_step = step
                if human_speaking:
                    interrupted = True
            else:
                granted_wait += 1
                if granted_wait >= 10:
                    ctrl.grant_permission()
                    permission_granted_step = step
        elif ctrl.state == "WAIT_TURN":
            if ask_step is None:
                # detect any ASK during speaking by inspecting state transitions
                pass

        out = ctrl.step(goal, c_ext=c_ext, human_speaking=human_speaking)
        out["true_profile"] = true_profile
        out["true_violation"] = (not ctrl.permission) and (
            out["dist_base"] < true_prof.r_base - 1e-6
            or out["dist_hand"] < true_prof.r_hand - 1e-6)
        log.append(out)
        if verbose and step % 20 == 0:
            print(f"  t={out['t']:.2f} state={out['state']:<10s} "
                  f"b=({out['b'][0]:.2f},{out['b'][1]:.2f}) "
                  f"e=({out['e'][0]:.2f},{out['e'][1]:.2f}) "
                  f"goal_d={out['goal_dist']:.2f} bal={out['bal_margin']:.3f} "
                  f"dist={out['dist_base']:.2f} prof={out['est_profile']} "
                  f"perm={out['permission']}")

    final_goal_dist = log[-1]["goal_dist"]
    success = final_goal_dist < 0.08
    success = bool(success and ctrl.state in ("EXECUTE", "APPROACH"))
    # task success should not depend on final state label if goal reached
    success = bool(final_goal_dist < 0.08)

    bal_violation_steps = sum(1 for r in log if r["bal_margin"] < -1e-6)
    min_bal_margin = min(r["bal_margin"] for r in log)
    if min_bal_margin > -1e-6:
        min_bal_margin = 0.0
    # true norm violations: count only while no permission, and separately post-inference
    violation_steps = sum(1 for r in log if r["true_violation"])
    first_update_step = next((i for i, r in enumerate(log)
                              if r["est_profile"] == "stranger"), None)
    post_update_violations = 0
    if first_update_step is not None:
        post_update_violations = sum(
            1 for r in log[first_update_step:]
            if r["true_violation"] and r["state"] != "ASK")
    inject = ctrl.use_inference and true_profile == "stranger"
    est_final = ctrl.belief.map_profile() if ctrl.use_inference else "colleague"
    return {
        "scenario": scenario,
        "variant": variant,
        "success": success,
        "final_goal_dist": round(final_goal_dist, 3),
        "task_steps_to_goal": next((i for i, r in enumerate(log)
                                    if r["goal_dist"] < 0.08), None),
        "min_balance_margin": round(float(min_bal_margin), 3),
        "balance_violation_steps": bal_violation_steps,
        "true_norm_violation_steps": violation_steps,
        "post_inference_violation_steps": post_update_violations,
        "ask_step": ask_step,
        "interrupted": interrupted,
        "final_state": log[-1]["state"],
        "inferred_profile": est_final,
        "inference_correct": (est_final == true_profile) if ctrl.use_inference else None,
        "permission_granted": permission_granted_step is not None,
        "cue_steps": cue_emitted,
        "log": log if verbose else None,
    }


def run_all(verbose: bool = False) -> None:
    print("=" * 78)
    print("SNBC-EMBC synthetic self-check")
    print("=" * 78)
    variants = ["coupled", "no_social", "no_balance",
                "fixed_colleague", "no_turn_taking"]
    scenarios = ["S1", "S2", "S3", "S4"]
    print(f"{'scenario':<9}{'variant':<18}{'succ':<6}{'bal_min':<9}"
          f"{'bal_vio':<8}{'norm_vio':<9}{'post_inf':<9}{'ask':<5}{'inter':<6}{'est':<10}")
    for sc in scenarios:
        for v in variants:
            r = simulate(sc, v, verbose=verbose and (v == "coupled"))
            print(f"{sc:<9}{v:<18}{str(r['success']):<6}{r['min_balance_margin']:<9}"
                  f"{r['balance_violation_steps']:<8}{r['true_norm_violation_steps']:<9}"
                  f"{r['post_inference_violation_steps']:<9}"
                  f"{str(r['ask_step']):<5}{str(r['interrupted']):<6}"
                  f"{r['inferred_profile']:<10}")
        print("-" * 78)

    # Detail for coupled on key scenarios
    print("\n[coupled / S2 stranger adaptation details]")
    r2 = simulate("S2", "coupled", verbose=True)
    print(f"  -> success={r2['success']} inferred={r2['inferred_profile']} "
          f"ask_step={r2['ask_step']} norm_viol_steps={r2['true_norm_violation_steps']} "
          f"post_inf_viol={r2['post_inference_violation_steps']}")

    print("\n[coupled / S3 load disturbance details]")
    r3 = simulate("S3", "coupled", verbose=True)
    print(f"  -> success={r3['success']} min_bal={r3['min_balance_margin']} "
          f"ask_step={r3['ask_step']}")

    print("\n[coupled / S4 turn-taking details]")
    r4 = simulate("S4", "coupled", verbose=True)
    print(f"  -> success={r4['success']} ask_step={r4['ask_step']} "
          f"interrupted={r4['interrupted']}")

    # Baseline summary comparisons
    print("\n[key comparisons]")
    a = simulate("S2", "coupled")
    b = simulate("S2", "fixed_colleague")
    print(f"  S2 norm violation steps: coupled={a['true_norm_violation_steps']} "
          f"vs fixed_colleague={b['true_norm_violation_steps']}; "
          f"inferred coupled={a['inferred_profile']}")
    c = simulate("S1", "no_social")
    print(f"  S1 no_social norm violation steps={c['true_norm_violation_steps']}")
    d = simulate("S3", "no_balance")
    print(f"  S3 no_balance balance violation steps={d['balance_violation_steps']} "
          f"min_bal={d['min_balance_margin']} vs coupled min_bal={r3['min_balance_margin']}")
    e = simulate("S4", "coupled")
    f = simulate("S4", "no_turn_taking")
    print(f"  S4 interruption: coupled={e['interrupted']} vs no_turn_taking={f['interrupted']}")


if __name__ == "__main__":
    import sys
    run_all(verbose="--verbose" in sys.argv)
