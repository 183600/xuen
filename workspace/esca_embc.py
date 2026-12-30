"""ESCA-EMBC prototype: Estimation-aware Skill Composition Algebra.

Self-contained reference implementation:
  A. Delayed-measurement Kalman estimation (rewind/replay vs naive late update)
  B. Skill contracts with belief pre/post conditions and uncertainty propagation
  C. Contract-validating belief-space skill planner (active estimation skills)
  D. Monte-Carlo composition experiment (fixed / planned / monitored+recomposed)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, FrozenSet, List, Optional, Set, Tuple
import heapq
import math
import numpy as np


# ============================================================
# A. Gaussian belief + delayed-measurement Kalman filter
# ============================================================

@dataclass
class Belief:
    mean: np.ndarray
    cov: np.ndarray

    def copy(self) -> "Belief":
        return Belief(self.mean.copy(), self.cov.copy())

    def predict(self, F: np.ndarray, Q: np.ndarray) -> None:
        self.mean = F @ self.mean
        self.cov = F @ self.cov @ F.T + Q

    def update(self, H: np.ndarray, z: np.ndarray, R: np.ndarray) -> float:
        S = H @ self.cov @ H.T + R
        K = self.cov @ H.T @ np.linalg.inv(S)
        y = z - H @ self.mean
        self.mean = self.mean + K @ y
        I = np.eye(self.cov.shape[0])
        self.cov = (I - K @ H) @ self.cov @ (I - K @ H).T + K @ R @ K.T
        nis = float(y.T @ np.linalg.inv(S) @ y)
        return nis


def cv_matrices(dt: float, sigma_a: float = 0.8) -> Tuple[np.ndarray, np.ndarray]:
    """Constant-velocity 2D model: state [x, y, vx, vy]."""
    F = np.eye(4)
    F[0, 2] = dt
    F[1, 3] = dt
    q = sigma_a ** 2
    Q = np.zeros((4, 4))
    for i in (0, 1):
        Q[i, i] = q * dt ** 4 / 4.0
        Q[i, i + 2] = Q[i + 2, i] = q * dt ** 3 / 2.0
        Q[i + 2, i + 2] = q * dt ** 2
    return F, Q


class DelayAwareKF:
    """Kalman filter that rewinds history for delayed measurements.

    Measurements carry their source timestamp. When a stale measurement
    arrives, we backtrack to the historical snapshot at that timestamp,
    apply the update, then replay the stored process transitions to now.
    """

    def __init__(self, dt: float = 0.1, sigma_a: float = 0.8):
        self.dt = dt
        self.sigma_a = sigma_a
        self.t = 0.0
        self.belief = Belief(np.zeros(4), np.diag([1e-3, 1e-3, 1e-3, 1e-3]))
        self._hist: List[Tuple[float, Belief]] = [
            (0.0, self.belief.copy())
        ]

    def advance(self) -> None:
        F, Q = cv_matrices(self.dt, self.sigma_a)
        self.belief.predict(F, Q)
        self.t += self.dt
        self._hist.append((self.t, self.belief.copy()))

    def naive_update(self, z: np.ndarray, R: np.ndarray) -> float:
        H = np.zeros((2, 4))
        H[0, 0] = H[1, 1] = 1.0
        return self.belief.update(H, z, R)

    def delayed_update(self, stamp: float, z: np.ndarray,
                       R: np.ndarray) -> float:
        H = np.zeros((2, 4))
        H[0, 0] = H[1, 1] = 1.0
        idx = min(range(len(self._hist)),
                  key=lambda i: abs(self._hist[i][0] - stamp))
        t0, b0 = self._hist[idx]
        b = b0.copy()
        nis = b.update(H, z, R)
        F, Q = cv_matrices(self.dt, self.sigma_a)
        for j in range(idx + 1, len(self._hist)):
            b.predict(F, Q)
            self._hist[j] = (self._hist[j][0], b.copy())
        self.belief = b
        return nis


def delayed_estimation_demo(seed: int = 3, T: int = 90,
                            delay_steps: int = 4) -> Dict[str, float]:
    """Moving target observed through a delayed noisy channel."""
    rng = np.random.default_rng(seed)
    dt = 0.1
    F, Q = cv_matrices(dt, sigma_a=0.8)
    H = np.zeros((2, 4))
    H[0, 0] = H[1, 1] = 1.0
    R = np.diag([0.2 ** 2, 0.2 ** 2])

    # true trajectory: wander + two turns
    true = np.zeros((T + 1, 4))
    true[:, 2:] = np.array([0.6, 0.4])
    for k in range(1, T + 1):
        if k in (30, 60):
            true[k:, 2:] = np.array([-0.5, 0.7]) if k == 30 else np.array([0.7, -0.2])
        true[k] = F @ true[k - 1] + rng.normal(0, 0.03, 4)

    kf_naive = DelayAwareKF(dt, sigma_a=0.8)
    kf_delay = DelayAwareKF(dt, sigma_a=0.8)
    err_naive, err_delay = [], []
    nis_naive, nis_delay = [], []
    pending: List[Tuple[int, np.ndarray]] = []
    for k in range(1, T + 1):
        kf_naive.advance()
        kf_delay.advance()
        meas = H @ true[k] + rng.normal(0, 0.2, 2)
        pending.append((k, meas))
        # deliver measurements whose delay has elapsed
        arrived = [p for p in pending if k - p[0] >= delay_steps]
        for (ts, z) in arrived:
            pending.remove((ts, z))
            n1 = kf_naive.naive_update(z, R)
            n2 = kf_delay.delayed_update(ts * dt, z, R)
            nis_naive.append(n1)
            nis_delay.append(n2)
        if k > delay_steps:
            err_naive.append(np.linalg.norm(
                kf_naive.belief.mean[:2] - true[k, :2]))
            err_delay.append(np.linalg.norm(
                kf_delay.belief.mean[:2] - true[k, :2]))
    return {
        "rmse_naive": float(np.sqrt(np.mean(np.square(err_naive)))),
        "rmse_delay_aware": float(np.sqrt(np.mean(np.square(err_delay)))),
        "mean_nis_naive": float(np.mean(nis_naive)),
        "mean_nis_delay_aware": float(np.mean(nis_delay)),
    }


# ============================================================
# B. Skill contracts and belief-space propagation
# ============================================================

@dataclass
class SkillContract:
    """A typed operator on belief states.

    pre_flags / add_flags / remove_flags: discrete symbolic pre/post.
    pre_var_max: uncertainty precontract (iso variance per axis).
    q: additive process-noise variance on execution.
    meas_r: if set, the skill is an active-estimation skill whose
            execution contracts variance via a Kalman measurement update.
    """

    name: str
    pre_flags: Set[str] = field(default_factory=set)
    pre_var_max: float = float("inf")
    add_flags: Set[str] = field(default_factory=set)
    remove_flags: Set[str] = field(default_factory=set)
    q: float = 0.0
    meas_r: Optional[float] = None
    cost: float = 1.0
    duration: float = 1.0
    risk: float = 0.0
    tolerance_scale: float = 2.5

    @property
    def write_flags(self) -> Set[str]:
        return set(self.add_flags) | set(self.remove_flags)

    def pre_ok(self, flags: FrozenSet[str], var: float) -> bool:
        return self.pre_flags <= flags and var <= self.pre_var_max + 1e-12

    def post_var(self, var: float) -> float:
        if self.meas_r is not None:
            return var * self.meas_r / (var + self.meas_r + 1e-15)
        return var + self.q

    def post_flags(self, flags: FrozenSet[str]) -> FrozenSet[str]:
        return frozenset((set(flags) - self.remove_flags) | self.add_flags)

    def apply(self, flags: FrozenSet[str], var: float
              ) -> Tuple[FrozenSet[str], float]:
        return self.post_flags(flags), self.post_var(var)


def build_skill_library() -> Dict[str, SkillContract]:
    return {
        "observe": SkillContract(
            "observe", pre_flags=set(), pre_var_max=float("inf"),
            meas_r=0.004, cost=0.35, duration=0.25, risk=0.02,
            tolerance_scale=float("inf")),
        "resync": SkillContract(
            "resync", pre_flags=set(), pre_var_max=float("inf"),
            meas_r=0.008, cost=0.45, duration=0.35, risk=0.03,
            tolerance_scale=float("inf")),
        "navigate": SkillContract(
            "navigate", pre_flags={"nav_ok"}, pre_var_max=0.15,
            add_flags={"at_obj"}, q=0.008, cost=1.0, duration=1.0,
            risk=0.05, tolerance_scale=2.5),
        "approach": SkillContract(
            "approach", pre_flags={"at_obj"}, pre_var_max=0.02,
            add_flags={"near"}, q=0.0015, cost=0.45, duration=0.5,
            risk=0.10, tolerance_scale=2.5),
        "grasp": SkillContract(
            "grasp", pre_flags={"near"}, pre_var_max=0.007,
            add_flags={"held"}, q=0.0005, cost=0.6, duration=0.6,
            risk=0.25, tolerance_scale=2.5),
        "lift": SkillContract(
            "lift", pre_flags={"held"}, pre_var_max=0.02,
            add_flags={"lifted"}, q=0.0015, cost=0.25, duration=0.3,
            risk=0.15, tolerance_scale=2.5),
        "carry": SkillContract(
            "carry", pre_flags={"lifted"}, pre_var_max=0.03,
            add_flags={"at_goal"}, q=0.008, cost=0.8, duration=0.8,
            risk=0.12, tolerance_scale=2.5),
        "place": SkillContract(
            "place", pre_flags={"at_goal", "lifted"}, pre_var_max=0.008,
            add_flags={"placed"}, q=0.0005, cost=0.5, duration=0.5,
            risk=0.20, tolerance_scale=2.5),
        "ask_human_ready": SkillContract(
            "ask_human_ready", pre_flags={"at_goal"}, pre_var_max=0.05,
            add_flags={"human_near"}, q=0.0, cost=0.4, duration=0.4,
            risk=0.0, tolerance_scale=float("inf")),
        "handoff": SkillContract(
            "handoff", pre_flags={"at_goal", "lifted", "human_near"},
            pre_var_max=0.012, add_flags={"handed"}, q=0.0005,
            cost=0.6, duration=0.6, risk=0.25, tolerance_scale=2.5),
    }


# ============================================================
# C. Belief-space contract-validating planner
# ============================================================

def plan_skill_sequence(
    library: Dict[str, SkillContract],
    start_flags: FrozenSet[str],
    start_var: float,
    goal_flags: Set[str],
    final_var_max: float = 0.05,
    allowed_skills: Optional[Set[str]] = None,
    max_expansions: int = 20000,
) -> Optional[Dict[str, object]]:
    """Dijkstra over (discrete flags, quantized iso-variance) belief states."""
    names = sorted(library) if allowed_skills is None else sorted(allowed_skills)
    start = (start_flags, round(start_var, 4))
    pq = [(0.0, 0.0, start, [])]
    best: Dict[Tuple[FrozenSet[str], float], float] = {start: 0.0}
    expanded = 0
    while pq and expanded < max_expansions:
        cost, _, (flags, var), path = heapq.heappop(pq)
        expanded += 1
        if goal_flags <= flags and var <= final_var_max:
            return {
                "plan": path,
                "cost": cost,
                "terminal_var": var,
                "terminal_flags": sorted(flags),
                "expanded": expanded,
            }
        if best.get((flags, var), float("inf")) < cost - 1e-12:
            continue
        for nm in names:
            sk = library[nm]
            if not sk.pre_ok(flags, var):
                continue
            nflags, nvar = sk.apply(flags, var)
            if nvar > 0.30 or len(path) >= 12:
                continue
            ncost = cost + sk.cost + 0.5 * sk.risk
            key = (nflags, round(nvar, 4))
            if ncost < best.get(key, float("inf")) - 1e-12:
                best[key] = ncost
                heapq.heappush(pq, (ncost, ncost, key, path + [nm]))
    return None


def validate_plan_trace(
    library: Dict[str, SkillContract],
    plan: List[str],
    start_flags: FrozenSet[str],
    start_var: float,
) -> List[Dict[str, object]]:
    flags, var = start_flags, start_var
    trace = []
    for nm in plan:
        sk = library[nm]
        ok = sk.pre_ok(flags, var)
        nflags, nvar = sk.apply(flags, var)
        trace.append({
            "skill": nm, "pre_ok": ok,
            "var_before": round(var, 5),
            "var_after": round(nvar, 5),
            "flags_after": sorted(nflags),
        })
        if not ok:
            break
        flags, var = nflags, nvar
    return trace


# ============================================================
# D. Composition experiments (Monte Carlo)
# ============================================================

def simulate_sequence(
    library: Dict[str, SkillContract],
    plan: List[str],
    start_flags: FrozenSet[str],
    start_var: float,
    goal_flags: Set[str],
    rng: np.random.Generator,
    monitor: bool = False,
    fallback: bool = False,
    disturbance_prob: float = 0.0,
) -> Dict[str, object]:
    """Stochastic execution of a skill composition.

    Actual estimation error is sampled from N(0, var*I_2); a skill with
    uncertainty precontract var_max has effective tolerance
        tau = k * sqrt(var_max) * sqrt(var_max / var)   if var > var_max
        tau = k * sqrt(var_max)                         otherwise.
    """
    flags = set(start_flags)
    var = float(start_var)
    cost = 0.0
    duration = 0.0
    n_obs = 0
    n_recompose = 0
    n_rescue = 0
    failed_at: Optional[str] = None

    def do_skill(nm: str, allow_retry: bool = True) -> bool:
        nonlocal flags, var, cost, duration, n_obs, n_recompose, n_rescue
        sk = library[nm]
        if monitor and var > sk.pre_var_max + 1e-12:
            while var > sk.pre_var_max + 1e-12:
                obs = library["observe"]
                flags_v, var = obs.apply(frozenset(flags), var)
                flags = set(flags_v)
                cost += obs.cost
                duration += obs.duration
                n_obs += 1
                n_recompose += 1
        if not (sk.pre_flags <= flags):
            return False
        effective_max = sk.pre_var_max
        if var > effective_max + 1e-12:
            tol = (sk.tolerance_scale * math.sqrt(max(effective_max, 1e-9))
                   * math.sqrt(max(effective_max, 1e-9) / var))
        else:
            tol = sk.tolerance_scale * math.sqrt(max(effective_max, 1e-9))
        if sk.meas_r is not None:
            ok = True
        else:
            err = rng.normal(0.0, math.sqrt(max(var, 1e-12)), size=2)
            ok = float(np.linalg.norm(err)) <= tol
        # cost/uncertainty applied even on failure attempt
        if sk.meas_r is not None:
            nflags, nvar = sk.apply(frozenset(flags), var)
            flags = set(nflags)
            var = nvar
            if nm == "observe":
                n_obs += 1
        else:
            nflags, nvar = sk.apply(frozenset(flags), var)
            flags = set(nflags)
            var = nvar
        cost += sk.cost
        duration += sk.duration
        if disturbance_prob > 0 and sk.meas_r is None:
            if rng.random() < disturbance_prob:
                var += 0.02
                n_recompose += 0
        if ok or sk.meas_r is not None:
            return True
        if allow_retry and fallback:
            # local rescue: observe then retry the same skill once
            obs = library["observe"]
            flags_v, var = obs.apply(frozenset(flags), var)
            flags = set(flags_v)
            cost += obs.cost
            duration += obs.duration
            n_obs += 1
            n_rescue += 1
            tol2 = sk.tolerance_scale * math.sqrt(max(sk.pre_var_max, 1e-9))
            err2 = rng.normal(0.0, math.sqrt(max(var, 1e-12)), size=2)
            if float(np.linalg.norm(err2)) <= tol2:
                nflags, nvar = sk.apply(frozenset(flags), var)
                flags = set(nflags)
                var = nvar
                cost += sk.cost + 0.0
                return True
        return False

    for nm in plan:
        if nm in ("observe", "resync"):
            do_skill(nm, allow_retry=False)
            continue
        if not do_skill(nm, allow_retry=fallback):
            failed_at = nm
            break

    return {
        "success": failed_at is None and goal_flags <= flags,
        "failed_at": failed_at,
        "cost": cost,
        "duration": duration,
        "n_obs": n_obs,
        "n_recompose": n_recompose,
        "n_rescue": n_rescue,
    }


def composition_experiment(n_episodes: int = 2000, seed: int = 7
                           ) -> Dict[str, object]:
    library = build_skill_library()
    start_flags = frozenset({"nav_ok"})
    start_var = 0.09
    goal_flags = {"placed"}

    plan_no_active = plan_skill_sequence(
        library, start_flags, start_var, goal_flags,
        allowed_skills=set(library) - {"observe", "resync"})
    plan = plan_skill_sequence(library, start_flags, start_var, goal_flags)
    if plan is None:
        raise RuntimeError("planner failed to find a composition")

    trace = validate_plan_trace(library, plan["plan"], start_flags, start_var)
    fixed = ["navigate", "approach", "grasp", "lift", "carry", "place"]
    periodic = ["observe", "navigate", "observe", "approach", "observe",
                "grasp", "lift", "carry", "observe", "place"]

    policies = {
        "fixed_no_estimation": (fixed, False, False, 0.0),
        "fixed_periodic_estimation": (periodic, False, False, 0.0),
        "planned_open_loop": (plan["plan"], False, False, 0.0),
        "esca_monitor_fallback": (plan["plan"], True, True, 0.15),
    }
    rng = np.random.default_rng(seed)
    summary = {}
    for name, (pl, mon, fb, dist) in policies.items():
        runs = [simulate_sequence(library, pl, start_flags, start_var,
                                  goal_flags, rng, monitor=mon,
                                  fallback=fb, disturbance_prob=dist)
                for _ in range(n_episodes)]
        summary[name] = {
            "success_rate": round(float(np.mean([r["success"] for r in runs])), 4),
            "avg_cost": round(float(np.mean([r["cost"] for r in runs])), 3),
            "avg_duration": round(float(np.mean([r["duration"] for r in runs])), 3),
            "avg_obs": round(float(np.mean([r["n_obs"] for r in runs])), 3),
            "avg_recompose": round(float(np.mean([r["n_recompose"] for r in runs])), 3),
            "avg_rescue": round(float(np.mean([r["n_rescue"] for r in runs])), 3),
        }
    return {
        "plan": plan,
        "plan_without_active_estimation": plan_no_active,
        "trace": trace,
        "policies": summary,
    }


def parallel_legal(a: SkillContract, b: SkillContract) -> bool:
    """Data-race check: no write-write, read-write, or write-read conflict."""
    a_rw = a.pre_flags | a.write_flags
    b_rw = b.pre_flags | b.write_flags
    return not (a.write_flags & b_rw) and not (b.write_flags & a_rw)


def demo() -> None:
    print("=" * 76)
    print("[A] Delayed-measurement state estimation (rewind/replay vs naive)")
    est = delayed_estimation_demo()
    for k, v in est.items():
        print(f"  {k:<26s} = {v:.4f}")
    print()

    print("=" * 76)
    print("[B] Contract-validating belief-space skill planner")
    lib = build_skill_library()
    start = frozenset({"nav_ok"})
    no_active = plan_skill_sequence(
        lib, start, 0.09, {"placed"},
        allowed_skills=set(lib) - {"observe", "resync"})
    print(f"  without active estimation : "
          f"{'NO PLAN (infeasible)' if no_active is None else no_active['plan']}")
    res = composition_experiment()
    plan = res["plan"]
    print(f"  with active estimation    : {plan['plan']}")
    print(f"  cost={plan['cost']:.3f} terminal_var={plan['terminal_var']:.5f} "
          f"expanded={plan['expanded']}")
    print("  contract trace:")
    for row in res["trace"]:
        print(f"    {row['skill']:<14s} pre_ok={str(row['pre_ok']):<5s} "
              f"var {row['var_before']:.5f} -> {row['var_after']:.5f}")
    print()

    print("=" * 76)
    print("[C] Composition algebra checks")
    print(f"  parallel(observe, navigate) legal = "
          f"{parallel_legal(lib['observe'], lib['navigate'])}")
    print(f"  parallel(grasp, lift) legal      = "
          f"{parallel_legal(lib['grasp'], lib['lift'])} (conflict: held)")
    print()

    print("=" * 76)
    print("[D] Monte-Carlo composition comparison (n=2000)")
    for name, stats in res["policies"].items():
        print(f"  {name:<26s} success={stats['success_rate']:.3f} "
              f"cost={stats['avg_cost']:.3f} dur={stats['avg_duration']:.2f} "
              f"obs={stats['avg_obs']:.2f} recompose={stats['avg_recompose']:.2f} "
              f"rescue={stats['avg_rescue']:.2f}")
    print("=" * 76)


if __name__ == "__main__":
    demo()
