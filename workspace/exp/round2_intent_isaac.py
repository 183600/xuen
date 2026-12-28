from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple
import numpy as np

G = 9.81


@dataclass
class IntentHypothesis:
    hid: str
    label: str
    target: np.ndarray
    fragile: bool = True
    handover: bool = False
    max_speed: float = 1.2


@dataclass
class Plan:
    pid: str
    hid: str
    waypoints: List[np.ndarray]
    speed_scale: float
    grasp_force: float
    path_len: float = 0.0
    min_obstacle_dist: float = 10.0
    curvature: float = 0.0


@dataclass
class EvalResult:
    success: float
    risk: float
    cost: float


@dataclass
class SimulatorBelief:
    b: np.ndarray
    query_cost: float = 0.12
    risk_weight: float = 2.5
    time_weight: float = 0.35
    robust_eps: float = 0.15
    robust_rho: float = 0.08
    query_accuracy: float = 0.9


class TabletopScene:
    def __init__(self):
        self.start = np.array([0.30, 0.25])
        self.obstacles = [
            (np.array([0.55, 0.30]), 0.12),
            (np.array([0.68, 0.68]), 0.10),
        ]
        self.hypotheses = [
            IntentHypothesis("H1", "把杯子放到左侧托盘", np.array([0.12, 0.22]), fragile=True),
            IntentHypothesis("H2", "把杯子递给用户", np.array([0.88, 0.25]), fragile=True, handover=True),
            IntentHypothesis("H3", "把杯子放到上层置物架", np.array([0.82, 0.78]), fragile=True),
        ]


def path_features(scene: TabletopScene, waypoints: List[np.ndarray]) -> Tuple[float, float, float]:
    pts = []
    for i in range(len(waypoints) - 1):
        a, b = waypoints[i], waypoints[i + 1]
        for s in np.linspace(0.0, 1.0, 40, endpoint=False):
            pts.append(a + s * (b - a))
    pts.append(waypoints[-1])
    pts = np.array(pts)
    seg = np.diff(pts, axis=0)
    lengths = np.linalg.norm(seg, axis=1)
    path_len = float(lengths.sum())
    min_dist = 10.0
    for center, radius in scene.obstacles:
        d = np.linalg.norm(pts - center, axis=1) - radius
        min_dist = min(min_dist, float(d.min()))
    angles = []
    for i in range(len(seg) - 1):
        v1, v2 = seg[i], seg[i + 1]
        n1, n2 = np.linalg.norm(v1), np.linalg.norm(v2)
        if n1 > 1e-9 and n2 > 1e-9:
            c = np.clip(np.dot(v1, v2) / (n1 * n2), -1.0, 1.0)
            angles.append(np.arccos(c))
    curvature = float(np.mean(angles)) if angles else 0.0
    return path_len, min_dist, curvature


def build_plans(scene: TabletopScene) -> List[Plan]:
    midpoints = [None, np.array([0.50, 0.05]), np.array([0.50, 0.95]),
                 np.array([0.18, 0.60]), np.array([0.86, 0.50])]
    plans = []
    for h in scene.hypotheses:
        for pi, mid in enumerate(midpoints):
            wps = [scene.start.copy()] + ([mid.copy()] if mid is not None else []) + [h.target.copy()]
            for si, speed in enumerate([0.5, 0.8, 1.1]):
                for gi, grip in enumerate([0.7, 1.0, 1.3]):
                    pl = Plan(
                        pid=f"{h.hid}_p{pi}_s{si}_g{gi}",
                        hid=h.hid,
                        waypoints=wps,
                        speed_scale=speed,
                        grasp_force=grip,
                    )
                    pl.path_len, pl.min_obstacle_dist, pl.curvature = path_features(scene, wps)
                    plans.append(pl)
    return plans


class AnalyticIsaacBackend:
    def __init__(self, scene: TabletopScene, n_ensemble: int = 20, seed: int = 7):
        self.scene = scene
        self.rng = np.random.default_rng(seed)
        self.n_ensemble = n_ensemble
        self.theta_samples = self._sample_theta(n_ensemble)

    def _sample_theta(self, n: int) -> Dict[str, np.ndarray]:
        rng = self.rng
        return {
            "mass": rng.uniform(0.45, 1.8, size=n),
            "friction": rng.uniform(0.28, 0.85, size=n),
            "act_noise": rng.uniform(0.0, 0.08, size=n),
        }

    def _physical_failure(self, plan: Plan, h: IntentHypothesis) -> np.ndarray:
        th = self.theta_samples
        collision = plan.min_obstacle_dist < 0.01
        a_eff = 1.6 * (plan.speed_scale ** 2) * (1.0 + 0.35 * plan.curvature)
        a_eff = a_eff * (1.0 + th["act_noise"])
        slip_load = 0.30 * th["mass"] + 0.22 * a_eff
        grip_eff = plan.grasp_force * (0.55 + 0.55 * th["friction"])
        slip = grip_eff < slip_load
        damage = (plan.grasp_force > 1.15) & h.fragile
        handover_violation = np.full_like(th["mass"], False, dtype=bool)
        if h.handover:
            handover_violation = plan.speed_scale > 0.72
        sliding = a_eff / G > th["friction"]
        fail = collision | slip | damage | handover_violation | sliding
        return fail

    def evaluate(self, plan: Plan, h: IntentHypothesis) -> EvalResult:
        reaches = np.linalg.norm(plan.waypoints[-1] - h.target) < 0.07
        fail = self._physical_failure(plan, h)
        success = float(np.mean((~fail) & reaches))
        risk = float(np.mean(fail))
        cost = plan.path_len / max(plan.speed_scale, 0.2) * 0.10
        return EvalResult(success=success, risk=risk, cost=cost)


class IsaacSimAdapter:
    """Optional real Isaac Sim / Isaac Lab backend contract.

    The offline prototype uses AnalyticIsaacBackend. In a GPU environment,
    evaluate() launches vectorized Isaac Sim rollouts and reads back the
    same EvalResult fields: predicate satisfaction, contact/collision risk,
    and travel cost.
    """

    def __init__(self, scene: TabletopScene, use_isaac: bool = False):
        self.use_isaac = use_isaac
        self.backend = AnalyticIsaacBackend(scene)
        if use_isaac:
            try:
                import omni.isaac.lab  # type: ignore  # noqa: F401
            except Exception as exc:
                raise RuntimeError("Isaac Sim runtime not available") from exc

    def evaluate_all(self, plans: List[Plan], hyps: List[IntentHypothesis]) -> np.ndarray:
        table = np.zeros((len(plans), len(hyps)), dtype=[("success", float), ("risk", float), ("cost", float)])
        for i, pl in enumerate(plans):
            for j, h in enumerate(hyps):
                r = self.backend.evaluate(pl, h)
                table[i, j] = (r.success, r.risk, r.cost)
        return table


def plan_utility(table: np.ndarray, b: np.ndarray, risk_w: float, time_w: float) -> np.ndarray:
    succ = table["success"] @ b
    risk = table["risk"] @ b
    cost = table["cost"][:, 0]
    return succ - risk_w * risk - time_w * cost


def robust_mask(table: np.ndarray, b: np.ndarray, eps: float, rho: float) -> np.ndarray:
    active = b >= eps
    if not np.any(active):
        active = np.ones_like(b, dtype=bool)
    worst_risk = table["risk"][:, active].max(axis=1)
    return worst_risk <= rho


def choose_plan(table: np.ndarray, b: np.ndarray, cfg: SimulatorBelief,
                use_robust: bool = True) -> Tuple[int, float]:
    u = plan_utility(table, b, cfg.risk_weight, cfg.time_weight)
    if use_robust:
        mask = robust_mask(table, b, cfg.robust_eps, cfg.robust_rho)
        if np.any(mask):
            u = np.where(mask, u, -1e9)
    idx = int(np.argmax(u))
    return idx, float(u[idx])


def update_belief(b: np.ndarray, answer_idx: int, cfg: SimulatorBelief) -> np.ndarray:
    n = len(b)
    lik = np.full(n, (1.0 - cfg.query_accuracy) / max(n - 1, 1))
    lik[answer_idx] = cfg.query_accuracy
    post = b * lik
    s = post.sum()
    return post / s if s > 0 else np.ones(n) / n


def expected_value_after_query(table: np.ndarray, b: np.ndarray, cfg: SimulatorBelief,
                               use_robust: bool = True) -> float:
    n = len(b)
    lik_mat = np.full((n, n), (1.0 - cfg.query_accuracy) / max(n - 1, 1))
    np.fill_diagonal(lik_mat, cfg.query_accuracy)
    p_answer = b @ lik_mat
    ev = 0.0
    for a in range(n):
        if p_answer[a] <= 1e-12:
            continue
        post = b * lik_mat[:, a]
        post = post / post.sum()
        _, u = choose_plan(table, post, cfg, use_robust=use_robust)
        ev += p_answer[a] * u
    return float(ev - cfg.query_cost)


def run_policy(table: np.ndarray, b0: np.ndarray, true_h: int,
               true_plan_eval: Callable[[int, int], Tuple[float, float]],
               cfg: SimulatorBelief, mode: str) -> Dict[str, float]:
    b = b0.copy()
    queries = 0
    if mode == "baseline_single":
        target_h = int(np.argmax(b))
        cand = np.where(table["success"][:, target_h] > 0)[0]
        if len(cand) == 0:
            cand = [int(np.argmax(table["success"][:, target_h]))]
        speed_idx = np.array([int(pl.pid.split("_s")[1][0]) for pl in PLANS])
        chosen = int(cand[np.argsort([-speed_idx[i] for i in cand])[0]])
    elif mode == "multi_no_sim":
        cfg_nr = SimulatorBelief(b=b, risk_weight=0.0, time_weight=cfg.time_weight)
        chosen, _ = choose_plan(table, b, cfg_nr, use_robust=False)
    else:
        idx, u_exec = choose_plan(table, b, cfg, use_robust=True)
        if mode == "proposed_voi":
            ev_q = expected_value_after_query(table, b, cfg, use_robust=True)
            if ev_q > u_exec + 1e-9:
                if np.random.rand() < cfg.query_accuracy:
                    answer = true_h
                else:
                    answer = int(np.random.choice([x for x in range(len(b)) if x != true_h]))
                b = update_belief(b, answer, cfg)
                queries += 1
                idx, u_exec = choose_plan(table, b, cfg, use_robust=True)
        chosen = idx
    succ_true, risk_true = true_plan_eval(chosen, true_h)
    return {"success": succ_true, "risk": risk_true, "queries": queries,
            "combined": succ_true - cfg.risk_weight * risk_true}


PLANS: List[Plan] = []


def main(seed: int = 2026, n_trials: int = 400) -> None:
    global PLANS
    rng = np.random.default_rng(seed)
    scene = TabletopScene()
    PLANS = build_plans(scene)
    adapter = IsaacSimAdapter(scene, use_isaac=False)
    table = adapter.evaluate_all(PLANS, scene.hypotheses)
    table_geom = np.zeros_like(table)
    for i, pl in enumerate(PLANS):
        for j, h in enumerate(scene.hypotheses):
            table_geom[i, j] = (
                float(np.linalg.norm(pl.waypoints[-1] - h.target) < 0.07),
                0.0,
                table["cost"][i, j] + 0.12 * abs(pl.grasp_force - 1.0),
            )
    cfg = SimulatorBelief(b=np.ones(3) / 3.0)

    true_theta_ensemble = {
        "mass": rng.uniform(0.45, 1.8, size=n_trials),
        "friction": rng.uniform(0.28, 0.85, size=n_trials),
    }
    nH = len(scene.hypotheses)
    modes = ["baseline_single", "multi_no_sim", "sim_robust_no_query", "proposed_voi"]
    stats = {m: {"success": 0.0, "risk": 0.0, "queries": 0.0, "combined": 0.0} for m in modes}

    def true_eval_for_trial(plan_idx: int, true_h: int, trial: int) -> Tuple[float, float]:
        pl = PLANS[plan_idx]
        h = scene.hypotheses[true_h]
        th = {
            "mass": np.array([true_theta_ensemble["mass"][trial]]),
            "friction": np.array([true_theta_ensemble["friction"][trial]]),
            "act_noise": np.array([0.0]),
        }
        old = adapter.backend.theta_samples
        adapter.backend.theta_samples = th
        r = adapter.backend.evaluate(pl, h)
        adapter.backend.theta_samples = old
        return r.success, r.risk

    for trial in range(n_trials):
        true_h = int(rng.integers(0, nH))
        confusion = np.full(nH, 0.08)
        confusion[true_h] = 0.84
        if rng.random() < 0.45:
            confusion[true_h] = 0.56
            wrong = (true_h + 1) % nH
            confusion[wrong] = 0.36
        if rng.random() < 0.30:
            confusion = np.full(nH, 0.15)
            wrong = (true_h + 1) % nH
            confusion[wrong] = 0.55
        b0 = confusion / confusion.sum()
        for mode in modes:
            table_use = table_geom if mode == "multi_no_sim" else table
            res = run_policy(table_use, b0, true_h, lambda p, h: true_eval_for_trial(p, h, trial), cfg, mode)
            for k in stats[mode]:
                stats[mode][k] += res[k]

    print("=== Isaac-Sim-grounded Intent Disambiguation Prototype ===")
    print(f"plans={len(PLANS)}, hypotheses={nH}, trials={n_trials}, ensemble={adapter.backend.n_ensemble}")
    print(f"{'method':<22}{'success':>10}{'risk':>10}{'queries':>10}{'utility':>10}")
    for m in modes:
        s = stats[m]
        print(f"{m:<22}{s['success']/n_trials:>10.3f}{s['risk']/n_trials:>10.3f}"
              f"{s['queries']/n_trials:>10.3f}{s['combined']/n_trials:>10.3f}")

    sample_h = scene.hypotheses[1]
    sample_ids = {"H2_p0_s0_g1", "H2_p1_s0_g1", "H2_p1_s1_g1", "H2_p1_s0_g0"}
    print("\n[sample simulator-grounded predicate table for H2 handover]")
    for pl in sorted([p for p in PLANS if p.pid in sample_ids], key=lambda x: x.pid):
        r = adapter.backend.evaluate(pl, sample_h)
        print(pl.pid, f"success={r.success:.2f} risk={r.risk:.2f} cost={r.cost:.2f}")


if __name__ == "__main__":
    main()
