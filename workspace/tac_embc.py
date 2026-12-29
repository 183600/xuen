"""TAC-EMBC: Torque- and Avoidance-aware Chunked Embodied Multi-modal Behavioral Controller.

Inspiration words: obstacle avoidance control (避障控制) + torque sensing (力矩传感).
Simulation: 2-link planar arm, generalized-momentum torque observer, CBF-QP avoidance
filter, torque-gated event chunks, affect-modulated safety margin and material selection.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple
import math
import numpy as np

# ---------------------------------------------------------------------------
# 2-link planar arm model
L1, L2 = 0.45, 0.35
M1, M2 = 2.0, 1.5
LC1, LC2 = L1 / 2.0, L2 / 2.0
I1, I2 = 0.05, 0.03
GRAV = 9.81


def fk(q: np.ndarray) -> np.ndarray:
    q1, q2 = q
    return np.array([L1 * math.cos(q1) + L2 * math.cos(q1 + q2),
                     L1 * math.sin(q1) + L2 * math.sin(q1 + q2)])


def jac(q: np.ndarray) -> np.ndarray:
    q1, q2 = q
    s1, c1 = math.sin(q1), math.cos(q1)
    s12, c12 = math.sin(q1 + q2), math.cos(q1 + q2)
    return np.array([[-L1 * s1 - L2 * s12, -L2 * s12],
                     [L1 * c1 + L2 * c12, L2 * c12]])


def jdot_qd(q: np.ndarray, qd: np.ndarray) -> np.ndarray:
    q1, q2 = q
    qd1, qd2 = qd
    s1, c1 = math.sin(q1), math.cos(q1)
    s12, c12 = math.sin(q1 + q2), math.cos(q1 + q2)
    return np.array([-L1 * c1 * qd1 ** 2 - L2 * c12 * (qd1 + qd2) ** 2,
                     -L1 * s1 * qd1 ** 2 - L2 * s12 * (qd1 + qd2) ** 2])


def mass_matrix(q: np.ndarray) -> np.ndarray:
    q2 = q[1]
    c2, s2 = math.cos(q2), math.sin(q2)
    m11 = (M1 * LC1 ** 2 + I1 + M2 * (L1 ** 2 + LC2 ** 2 + 2 * L1 * LC2 * c2) + I2)
    m12 = M2 * (LC2 ** 2 + L1 * LC2 * c2) + I2
    m22 = M2 * LC2 ** 2 + I2
    return np.array([[m11, m12], [m12, m22]])


def coriolis_gravity(q: np.ndarray, qd: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    q1, q2 = q
    qd1, qd2 = qd
    h = M2 * L1 * LC2 * math.sin(q2)
    C = np.array([-h * (2 * qd1 * qd2 + qd2 ** 2),
                  h * qd1 ** 2])
    G = np.array([(M1 * LC1 + M2 * L1) * GRAV * math.cos(q1) + M2 * LC2 * GRAV * math.cos(q1 + q2),
                  M2 * LC2 * GRAV * math.cos(q1 + q2)])
    return C, G


# ---------------------------------------------------------------------------
# Torque sensing: generalized momentum observer (GMO)
class TorqueObserver:
    """r = K_O (p - ∫(τ_cmd - C qd - G + r) dt), p = M(q) qd; r -> τ_ext."""

    def __init__(self, k_obs: float = 40.0, dt: float = 0.001):
        self.k_obs = k_obs
        self.dt = dt
        self.p_int = np.zeros(2)
        self.r = np.zeros(2)
        self.initialized = False

    def reset(self, q: np.ndarray, qd: np.ndarray) -> None:
        self.p_int = mass_matrix(q) @ qd
        self.r = np.zeros(2)
        self.initialized = True

    def update(self, q: np.ndarray, qd: np.ndarray, tau_cmd: np.ndarray) -> np.ndarray:
        if not self.initialized:
            self.reset(q, qd)
        C, G = coriolis_gravity(q, qd)
        p = mass_matrix(q) @ qd
        self.p_int = self.p_int + self.dt * (tau_cmd + C.T @ qd - G + self.r)
        self.r = self.k_obs * (p - self.p_int)
        return self.r


# ---------------------------------------------------------------------------
# Affect and materials
@dataclass
class Affect:
    label: str = "calm"
    confidence: float = 0.8

    @property
    def avoidance_margin(self) -> float:
        return {"calm": 0.05, "anxious": 0.14, "excited": 0.025, "fatigued": 0.10}[self.label]

    @property
    def speed_cap(self) -> float:
        return {"calm": 1.0, "anxious": 0.55, "excited": 1.1, "fatigued": 0.7}[self.label]

    @property
    def force_margin(self) -> float:
        return {"calm": 0.10, "anxious": 0.30, "excited": 0.05, "fatigued": 0.20}[self.label]

    @property
    def stiffness_scale(self) -> float:
        return {"calm": 1.0, "anxious": 0.65, "excited": 1.15, "fatigued": 0.80}[self.label]


@dataclass
class Material:
    name: str
    kind: str
    energy: float
    risk: float
    fto: bool
    force_limit: float
    stiffness: float
    applies_to: set = field(default_factory=set)


def default_materials() -> Dict[str, Material]:
    return {
        "soft_gripper": Material("soft_gripper", "gripper", 0.4, 0.2, True, 14.0, 0.75,
                                 {"approach", "grasp", "carry", "place", "any"}),
        "rigid_gripper": Material("rigid_gripper", "gripper", 0.6, 0.35, True, 32.0, 1.25,
                                  {"approach", "grasp", "carry", "place", "any"}),
        "magnetic_gripper": Material("magnetic_gripper", "gripper", 0.3, 0.3, False, 40.0, 1.5,
                                     {"grasp", "carry"}),
        "low_impedance": Material("low_impedance", "impedance", 0.3, 0.2, True, 10.0, 0.6,
                                  {"approach", "grasp", "carry", "place", "any"}),
    }


class MaterialSelector:
    def __init__(self, lib: Dict[str, Material], affect: Affect,
                 lambda_energy: float = 1.0, lambda_risk: float = 2.0,
                 lambda_switch: float = 0.4):
        self.lib = lib
        self.affect = affect
        self.lambda_energy = lambda_energy
        self.lambda_risk = lambda_risk
        self.lambda_switch = lambda_switch
        self.last: Optional[Material] = None

    def select(self, chunk_type: str, measured_force: float = 0.0) -> Optional[Material]:
        req = measured_force * (1.0 + self.affect.force_margin)
        best, best_cost = None, float("inf")
        for m in self.lib.values():
            if not m.fto:
                continue
            if chunk_type not in m.applies_to and "any" not in m.applies_to:
                continue
            if m.force_limit < req:
                continue
            sw = 0.0 if self.last is None or self.last.name == m.name else 0.5
            cost = (self.lambda_energy * m.energy
                    + self.lambda_risk * m.risk * (1.0 - min(1.0, m.force_limit / 40.0))
                    + self.lambda_switch * sw)
            if cost < best_cost:
                best, best_cost = m, cost
        if best is not None:
            self.last = best
        return best


# ---------------------------------------------------------------------------
# Safety filter: 2-D task-acceleration QP with obstacle CBF + box bounds
def solve_cbf_qp(a_nom: np.ndarray, c: np.ndarray, b: float, a_max: float) -> np.ndarray:
    """min ||a - a_nom||^2 s.t. c·a >= b, |a_i| <= a_max (exact for dim=2)."""
    def ok(a: np.ndarray) -> bool:
        return np.all(np.abs(a) <= a_max + 1e-9) and (c @ a >= b - 1e-9)

    if ok(a_nom):
        return a_nom.copy()
    candidates: List[np.ndarray] = []
    cn = c @ c
    if cn > 1e-12:
        proj = a_nom + ((b - c @ a_nom) / cn) * c
        candidates.append(proj)
    # boundary faces of the box, solve remaining coordinate for the halfspace
    for i in range(2):
        j = 1 - i
        for val in (-a_max, a_max):
            for other in (a_nom[j],):
                a = np.array([0.0, 0.0])
                a[i] = val
                a[j] = other
                if c[j] != 0 and c @ a < b:
                    a[j] = (b - c[i] * val) / c[j]
                a[j] = float(np.clip(a[j], -a_max, a_max))
                candidates.append(a)
    # corners
    for s0 in (-a_max, a_max):
        for s1 in (-a_max, a_max):
            candidates.append(np.array([s0, s1]))
    best, best_cost = None, float("inf")
    for a in candidates:
        a = np.clip(a, -a_max, a_max)
        if c @ a < b - 1e-6:
            continue
        cost = float(np.sum((a - a_nom) ** 2))
        if cost < best_cost:
            best, best_cost = a, cost
    if best is None:
        # infeasible: pick box corner maximizing c·a
        best = np.array([math.copysign(a_max, c[0]), math.copysign(a_max, c[1])])
    return best


# ---------------------------------------------------------------------------
# Chunked event logic
CHUNK_ORDER = ["approach", "grasp", "carry", "place"]


@dataclass
class Chunk:
    name: str
    chunk_type: str
    timeout: int
    material: Optional[Material] = None
    passed: bool = False
    retries: int = 0


class EventAutomaton:
    def __init__(self):
        self.cur = "start"
        self.history = ["start"]
        self.transition = {
            ("start", "approach_done"): "approached",
            ("approached", "force_ok"): "grasped",
            ("grasped", "slip"): "approached",
            ("grasped", "carry_done"): "carried",
            ("carried", "place_ok"): "done",
            ("approached", "collision"): "hold",
            ("grasped", "collision"): "hold",
            ("carried", "collision"): "hold",
            ("hold", "resume"): "approached",
        }

    def step(self, event: str) -> Optional[str]:
        nxt = self.transition.get((self.cur, event))
        if nxt is not None:
            self.cur = nxt
            self.history.append(nxt)
        return self.cur


# ---------------------------------------------------------------------------
# Simulation episode
def run_episode(affect: Affect, use_cbf: bool = True, use_torque_guard: bool = True,
                use_affect_modulation: bool = True, seed: int = 0) -> Dict[str, Any]:
    rng = np.random.default_rng(seed)
    dt = 0.001
    q = np.array([0.0, 0.40])
    qd = np.zeros(2)
    obs = np.array([0.46, 0.30])
    obs_r = 0.11
    p_target = np.array([0.20, 0.50])
    offset = np.array([-0.025, -0.015])
    p_grasp = p_target + offset
    p_place = np.array([0.45, 0.58])
    force_limit_grasp = 12.0
    tau_coll = 5.5
    obs_det = TorqueObserver(40.0, dt)
    mats = default_materials()
    selector = MaterialSelector(mats, affect)
    auto = EventAutomaton()

    margin = affect.avoidance_margin if use_affect_modulation else 0.05
    speed_cap = affect.speed_cap if use_affect_modulation else 1.0
    stiff_scale = affect.stiffness_scale if use_affect_modulation else 1.0

    chunks: List[Chunk] = []
    def start_chunk(ctype: str):
        nonlocal chunk_steps
        chunk_steps = 0
        nominal_force = 8.5 if ctype == "grasp" else 0.0
        m = selector.select(ctype, nominal_force)
        c = Chunk(f"chunk_{len(chunks)}_{ctype}", ctype, timeout=5000, material=m)
        chunks.append(c)
        return c

    cur_chunk = start_chunk("approach")
    # phase: approach -> grasp -> carry -> place
    phase = "approach"
    step_idx = 0
    max_steps = 16000
    grasp_force_sustained = 0
    collisions = 0
    collision_steps = 0
    min_clearance = 1e9
    max_force_est = 0.0
    residual_errs: List[float] = []
    energy = 0.0
    rollbacks = 0
    hold_counter = 0
    chunk_steps = 0
    perturbation_done = False
    force_est = 0.0
    guard_triggered = 0
    carry_perturb_steps = 0
    qdd_true = np.zeros(2)
    contact_on = False

    while step_idx < max_steps:
        p = fk(q)
        J = jac(q)
        pd = J @ qd

        # -------- task reference --------
        if phase == "approach":
            ref = p_grasp
            Kp, Kd = 60.0, 14.0
        elif phase == "grasp":
            ref = p_grasp
            Kp, Kd = 320.0, 34.0
            contact_on = True
        elif phase == "carry":
            ref = p_place
            Kp, Kd = 60.0, 14.0
        else:  # place
            ref = p_place
            Kp, Kd = 55.0, 14.0
            contact_on = False

        material = cur_chunk.material
        m_stiff = material.stiffness if material else 1.0
        kp_eff = Kp * speed_cap * stiff_scale * m_stiff
        kd_eff = Kd * speed_cap * math.sqrt(stiff_scale * m_stiff)
        e = ref - p
        a_nom = kp_eff * e - kd_eff * pd
        a_nom = np.clip(a_nom, -12.0 * speed_cap, 12.0 * speed_cap)

        # -------- obstacle avoidance CBF-QP (+ tangential escape guidance) --------
        diff = p - obs
        d = float(np.linalg.norm(diff))
        clearance = d - obs_r
        min_clearance = min(min_clearance, clearance)
        a_safe = a_nom
        if use_cbf:
            h = clearance - margin
            n = diff / max(d, 1e-6)
            to_ref = ref - p
            dn = float(np.linalg.norm(to_ref))
            if dn > 1e-6 and clearance - margin < 0.18:
                n_ref = to_ref / dn
                if float(n @ n_ref) < 0.35:
                    t = np.array([-n[1], n[0]])
                    if float(t @ n_ref) < 0:
                        t = -t
                    a_nom = a_nom + 7.0 * t
            hd = float(n @ pd)
            hdd_drift = (float(pd @ pd) - hd * hd) / max(d, 1e-6)
            k1, k2 = 6.0, 9.0
            # h_ddot + k1 h_dot + k2 h >= 0  ->  n·a >= -k1 hd - k2 h - drift
            c = n
            b = -k1 * hd - k2 * h - hdd_drift
            a_safe = solve_cbf_qp(a_nom, c, b, a_max=14.0)

        # -------- contact / external force model --------
        F_ext = np.zeros(2)
        if contact_on:
            if phase == "grasp":
                dist_obj = float(np.linalg.norm(p - p_target))
                pen = max(0.0, 0.05 - dist_obj)
                if pen > 0:
                    direction = (p - p_target) / max(dist_obj, 1e-6)
                    F_ext += (400.0 * pen) * direction
            else:
                # carry: light grip reaction
                F_ext += np.array([0.5, 0.0])
        # unexpected contact perturbation once, shortly after entering carry
        if not perturbation_done and phase == "carry":
            carry_perturb_steps += 1
            if 60 <= carry_perturb_steps < 120:
                F_ext += np.array([9.0, -3.0])
            if carry_perturb_steps >= 120:
                perturbation_done = True
        # obstacle contact force if penetration (mostly in no-CBF ablation)
        pen_obs = max(0.0, obs_r - d)
        if pen_obs > 0:
            n_out = diff / max(d, 1e-6)
            F_ext += 350.0 * pen_obs * n_out
            collision_steps += 1

        tau_ext_true = J.T @ F_ext

        # -------- torque guard (from previous sample force estimate) --------
        if use_torque_guard:
            unexpected = phase != "grasp" and force_est > tau_coll
            too_hard = phase == "grasp" and force_est > force_limit_grasp * (1.0 + affect.force_margin)
            if (unexpected or too_hard) and hold_counter == 0:
                guard_triggered += 1
                hold_counter = 150
                auto.step("collision")
                cur_chunk.retries += 1
                rollbacks += 1
                cur_chunk.passed = False
                if phase == "grasp":
                    contact_on = False
                phase = "approach"
                cur_chunk = start_chunk("approach")
            if hold_counter > 0:
                hold_counter -= 1
                diff2 = p - obs
                n2 = diff2 / max(np.linalg.norm(diff2), 1e-6)
                a_safe = -10.0 * pd - 7.0 * n2
                if hold_counter == 0:
                    auto.step("resume")

        # -------- inverse dynamics -> torque command --------
        Jdqd = jdot_qd(q, qd)
        lam = 0.04
        JJt = J @ J.T + lam * np.eye(2)
        qdd_des = J.T @ np.linalg.solve(JJt, a_safe - Jdqd)
        M = mass_matrix(q)
        C, G = coriolis_gravity(q, qd)
        tau_cmd = M @ qdd_des + C + G
        tau_max = 34.0
        tau_cmd = np.clip(tau_cmd, -tau_max, tau_max)
        energy += float(tau_cmd @ tau_cmd) * dt

        # -------- integrate true dynamics with external torque --------
        qdd_true = np.linalg.solve(M, tau_cmd + tau_ext_true - C - G)
        # semi-implicit Euler
        qd = qd + dt * qdd_true
        q = q + dt * qd
        # joint limits / damping
        q = np.clip(q, -2.8, 2.8)

        # -------- torque observer + guard --------
        r_est = obs_det.update(q, qd, tau_cmd)
        r_est_noisy = r_est + rng.normal(0.0, 0.03, 2)
        J_now = jac(q)
        # damped inverse so near-singular configurations do not amplify torque noise
        lam_f = 0.08
        F_est_vec = J_now @ np.linalg.solve(J_now.T @ J_now + lam_f * np.eye(2), r_est_noisy)
        force_est = float(np.linalg.norm(F_est_vec))
        max_force_est = max(max_force_est, force_est)
        F_true = F_ext
        if step_idx % 20 == 0:
            residual_errs.append(float(np.linalg.norm(F_est_vec - F_true)))


        # -------- chunk verification / phase transitions --------
        step_idx += 1
        chunk_steps += 1
        if chunk_steps > cur_chunk.timeout:
            cur_chunk.retries += 1
            rollbacks += 1
            break
        if phase == "approach":
            if float(np.linalg.norm(p - p_grasp)) < 0.045:
                cur_chunk.passed = True
                auto.step("approach_done")
                auto.step("resume")
                phase = "grasp"
                cur_chunk = start_chunk("grasp")
        elif phase == "grasp":
            in_band = 1.5 <= force_est <= force_limit_grasp * (1.0 + affect.force_margin)
            grasp_force_sustained = grasp_force_sustained + 1 if in_band else 0
            if grasp_force_sustained >= 40:
                cur_chunk.passed = True
                auto.step("force_ok")
                phase = "carry"
                cur_chunk = start_chunk("carry")
        elif phase == "carry":
            if float(np.linalg.norm(p - p_place)) < 0.055:
                cur_chunk.passed = True
                auto.step("carry_done")
                phase = "place"
                cur_chunk = start_chunk("place")
        elif phase == "place":
            if float(np.linalg.norm(p - p_place)) < 0.035 and force_est < 2.0:
                cur_chunk.passed = True
                auto.step("place_ok")
                phase = "done"
                break


    success = phase == "done"
    return {
        "affect": affect.label,
        "variant": dict(cbf=use_cbf, torque_guard=use_torque_guard,
                        affect_mod=use_affect_modulation),
        "success": bool(success),
        "final_phase": phase,
        "min_clearance": round(min_clearance, 4),
        "collision_steps": collision_steps,
        "rollbacks": rollbacks,
        "guard_triggers": guard_triggered,
        "max_force_est": round(max_force_est, 2),
        "force_rms": round(float(np.sqrt(np.mean(np.square(residual_errs)))) if residual_errs else 0.0, 3),
        "energy": round(energy, 2),
        "chunks": [{"type": c.chunk_type, "passed": c.passed,
                    "material": c.material.name if c.material else None} for c in chunks],
        "materials": [c.material.name for c in chunks if c.material],
        "auto_state": auto.cur,
        "final_ee": [round(float(x), 3) for x in fk(q)],
        "final_force_est": round(force_est, 2),
        "steps": step_idx,
    }


def demo() -> None:
    print("=" * 72)
    print("[1] Torque observer (GMO) residual tracking under injected contact")
    dt = 0.001
    q0 = np.array([0.0, 0.4])
    q = q0.copy()
    qd = np.zeros(2)
    obsv = TorqueObserver(40.0, dt)
    errs = []
    for k in range(800):
        F = np.array([8.0, -2.0]) if 250 <= k < 450 else np.zeros(2)
        tau_ext = jac(q).T @ F
        C, G = coriolis_gravity(q, qd)
        # PD hold keeps the arm near q0 so the observer sees external torque
        tau_cmd = 60.0 * (q0 - q) - 8.0 * qd + G
        M = mass_matrix(q)
        qdd = np.linalg.solve(M, tau_cmd + tau_ext - C - G)
        qd = qd + dt * qdd
        q = q + dt * qd
        r = obsv.update(q, qd, tau_cmd)
        if k >= 300:
            errs.append(float(np.linalg.norm(r - tau_ext)))
    print(f"  residual torque RMSE after convergence: {np.sqrt(np.mean(np.square(errs))):.4f} Nm")
    print()

    print("=" * 72)
    print("[2] Variant comparison across affect states")
    variants = [
        ("B1_no_filter", False, False, False),
        ("B2_CBF_only", True, False, False),
        ("B3_CBF_torque", True, True, False),
        ("B4_TAC_full", True, True, True),
    ]
    affects = [Affect("calm"), Affect("anxious"), Affect("excited"), Affect("fatigued")]
    rows = []
    for name, cbf, tg, am in variants:
        for aff in affects:
            res = run_episode(aff, use_cbf=cbf, use_torque_guard=tg,
                              use_affect_modulation=am, seed=0)
            rows.append((name, res))
            print(f"  {name:<14s} {aff.label:<9s} success={str(res['success']):<5s} "
                  f"clearance={res['min_clearance']:+.3f} collisions={res['collision_steps']:<4d} "
                  f"rollbacks={res['rollbacks']} guard={res['guard_triggers']} "
                  f"maxF={res['max_force_est']:.2f} energy={res['energy']:.1f}")
    print()

    print("=" * 72)
    print("[3] Material selection under affect (grasp chunk, measured force=8N)")
    for aff in affects:
        sel = MaterialSelector(default_materials(), aff)
        m = sel.select("grasp", measured_force=8.0)
        print(f"  affect={aff.label:<9s} force_limit_req={8.0*(1+aff.force_margin):.1f}N "
              f"-> material={m.name if m else 'NONE'} "
              f"(limit={m.force_limit if m else '-'}, fto={m.fto if m else '-'})")
    print()

    print("=" * 72)
    print("[4] Chunk automaton trace from full run")
    res = run_episode(Affect("calm"), True, True, True, seed=0)
    print(f"  success={res['success']} final_state={res['auto_state']} "
          f"chunks={[(c['type'], c['passed'], c['material']) for c in res['chunks']]}")
    print("=" * 72)


if __name__ == "__main__":
    demo()
