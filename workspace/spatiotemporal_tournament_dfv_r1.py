#!/usr/bin/env python3
"""DFV-STC (Round 1): Spatio-Temporal reasoning + Competition-certified DFV.

承接 DFV-SR（Scalable Roadmap DFV），引入灵感词「时空推理」与「机器人竞赛」：
1. STLSpec / stl_robustness : 有界时序逻辑（Always/Eventually/Until）鲁棒度
2. simulate_stl_episodes    : 2D 动态障碍下的闭环 STL 代理仿真
3. ScalingLawFitter         : 扩展状态 x=(N,D,M,E,H,P) 的幂律缩放律
4. RoadmapScheduler         : 含 H/P 动作的路线图瓶颈调度
5. CompetitionArena         : Swiss 赛制 + Elo + 隐藏任务分布，选择与认证
6. certify_gate             : 锦标赛胜率 Wilson 下界，控制里程碑误放行

运行:
  PYTHONPATH=/home/runner/work/xuen/xuen/workspace/.pylibs python3 spatiotemporal_tournament_dfv_r1.py
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Dict, List, Tuple

import numpy as np

SEED = 20261231
EXPONENTS = dict(alpha=0.34, beta=0.28, gamma=0.45,
                 delta=0.52, eps_h=0.90, zeta=0.80)
METRIC_NAMES = ("zero", "cross", "dynamic", "stl", "forecast", "usability")
METRIC_CN = dict(zero="Zero-Shot", cross="Cross-Emb", dynamic="Dyn-Avoid",
                 stl="STL-Temporal", forecast="Forecast", usability="Usability")

TRUE_PARAMS = {
    "zero":      dict(eps=0.030, a=0.32, b=0.30, c=0.12, d=0.07, e=0.015, f=0.010),
    "cross":     dict(eps=0.020, a=0.22, b=0.26, c=0.16, d=0.23, e=0.010, f=0.010),
    "dynamic":   dict(eps=0.020, a=0.12, b=0.22, c=0.08, d=0.10, e=0.030, f=0.020),
    "stl":       dict(eps=0.015, a=0.05, b=0.10, c=0.08, d=0.03, e=0.200, f=0.200),
    "forecast":  dict(eps=0.020, a=0.06, b=0.12, c=0.06, d=0.03, e=0.220, f=0.180),
    "usability": dict(eps=0.020, a=0.10, b=0.25, c=0.15, d=0.12, e=0.015, f=0.015),
}

BASELINE = dict(N=128.0, D=128.0, M=12.0, E=4.0, H=2.0, P=4.0)
DEADLINE_MS = 15.0
TOP_K = 2

STAGES = [
    ("S0 Simulation",  60.0,  dict(zero=0.780, stl=0.820)),
    ("S1 Tabletop",   180.0,  dict(zero=0.800, cross=0.750, dynamic=0.840,
                                   stl=0.860, forecast=0.850, usability=0.820)),
    ("S2 Clutter",    340.0,  dict(zero=0.820, cross=0.790, dynamic=0.870,
                                   stl=0.880, forecast=0.880, usability=0.845)),
    ("S3 Open-world", 560.0,  dict(zero=0.840, cross=0.820, dynamic=0.890,
                                   stl=0.900, forecast=0.900, usability=0.865)),
]


def feat(x: Dict[str, float]) -> np.ndarray:
    return np.array([
        1.0,
        x["N"] ** (-EXPONENTS["alpha"]),
        x["D"] ** (-EXPONENTS["beta"]),
        x["M"] ** (-EXPONENTS["gamma"]),
        x["E"] ** (-EXPONENTS["delta"]),
        x["H"] ** (-EXPONENTS["eps_h"]),
        x["P"] ** (-EXPONENTS["zeta"]),
    ])


def true_error(metric: str, x: Dict[str, float]) -> float:
    p = TRUE_PARAMS[metric]
    return (p["eps"]
            + p["a"] * x["N"] ** (-EXPONENTS["alpha"])
            + p["b"] * x["D"] ** (-EXPONENTS["beta"])
            + p["c"] * x["M"] ** (-EXPONENTS["gamma"])
            + p["d"] * x["E"] ** (-EXPONENTS["delta"])
            + p["e"] * x["H"] ** (-EXPONENTS["eps_h"])
            + p["f"] * x["P"] ** (-EXPONENTS["zeta"]))


def true_success(metric: str, x: Dict[str, float]) -> float:
    return float(np.clip(1.0 - true_error(metric, x), 0.0, 1.0))


@dataclass
class FittedLaw:
    metric: str
    coef: np.ndarray
    mae: float
    r2: float

    def error(self, x: Dict[str, float]) -> float:
        return float(feat(x) @ self.coef)

    def success(self, x: Dict[str, float]) -> float:
        return float(np.clip(1.0 - self.error(x), 0.0, 1.0))


def fit_scaling_laws(seed: int, n_samples: int = 320) -> Dict[str, FittedLaw]:
    rng = np.random.default_rng(seed)
    laws: Dict[str, FittedLaw] = {}
    for metric in METRIC_NAMES:
        X, y = [], []
        for _ in range(n_samples):
            x = dict(
                N=float(np.exp(rng.uniform(np.log(32), np.log(1024)))),
                D=float(np.exp(rng.uniform(np.log(32), np.log(1024)))),
                M=float(np.exp(rng.uniform(np.log(4), np.log(64)))),
                E=float(np.exp(rng.uniform(np.log(2), np.log(16)))),
                H=float(np.exp(rng.uniform(np.log(2), np.log(16)))),
                P=float(np.exp(rng.uniform(np.log(4), np.log(64)))),
            )
            X.append(feat(x))
            noise = rng.normal(0.0, 0.004)
            y.append(float(np.clip(true_error(metric, x) + noise, 0.005, 0.95)))
        X, y = np.array(X), np.array(y)
        coef, *_ = np.linalg.lstsq(X, y, rcond=None)
        coef = np.maximum(coef, 0.0)
        pred = X @ coef
        mae = float(np.mean(np.abs(y - pred)))
        ss_res = float(np.sum((y - pred) ** 2))
        ss_tot = float(np.sum((y - y.mean()) ** 2))
        laws[metric] = FittedLaw(metric, coef, mae, 1.0 - ss_res / max(ss_tot, 1e-12))
    return laws


def latency_mofe(x: Dict[str, float], k: int = TOP_K) -> float:
    compute_params = x["N"] + k * 0.25 * x["N"]
    return (7.0 + 0.0028 * compute_params + 0.35 * k
            + 0.08 * x["E"] + 0.008 * x["M"]
            + 0.06 * min(x["H"], 12.0) + 0.03 * math.sqrt(4.0 * x["P"]))


def latency_dense(x: Dict[str, float]) -> float:
    total_params = x["N"] * (1.0 + 0.25 * x["M"])
    return 7.0 + 0.003 * total_params + 0.08 * x["E"] + 0.06 * min(x["H"], 12.0)


def metrics_at(x: Dict[str, float], laws: Dict[str, FittedLaw] | None = None):
    if laws is None:
        return {m: true_success(m, x) for m in METRIC_NAMES}
    return {m: laws[m].success(x) for m in METRIC_NAMES}


def next_actions(x: Dict[str, float]) -> List[Tuple[str, Dict[str, float], float]]:
    cand = []
    if x["N"] < 1024.0:
        xn = dict(x); xn["N"] = min(1024.0, round(x["N"] * 1.4 + 1.0, 1))
        cand.append(("scale_N", xn, 0.05 * xn["N"]))
    if x["D"] < 1024.0:
        xd = dict(x); xd["D"] = min(1024.0, round(x["D"] * 1.5))
        cand.append(("add_data", xd, 0.03 * xd["D"]))
    if x["M"] < 64.0:
        xm = dict(x); xm["M"] = min(64.0, x["M"] + 4.0)
        cand.append(("add_experts", xm, 2.0 + 0.25 * xm["M"]))
    if x["E"] < 16.0:
        xe = dict(x); xe["E"] = min(16.0, x["E"] + 2.0)
        cand.append(("add_adapters", xe, 2.0 + 0.5 * xe["E"]))
    if x["H"] < 16.0:
        xh = dict(x); xh["H"] = min(16.0, x["H"] + 2.0)
        cand.append(("extend_horizon", xh, 3.0 + 0.5 * xh["H"]))
    if x["P"] < 64.0:
        xp = dict(x); xp["P"] = min(64.0, math.ceil(x["P"] * 1.4))
        cand.append(("add_predicates", xp, 2.0 + 0.25 * xp["P"]))
    return cand


def milestone_met(metrics, targets, x) -> bool:
    return (all(metrics[m] >= t for m, t in targets.items())
            and latency_mofe(x) <= DEADLINE_MS)


def run_allocation(mode: str, laws: Dict[str, FittedLaw], seed: int = SEED) -> Dict:
    rng = random.Random(seed)
    x = dict(BASELINE)
    cost = 0.0
    reached: Dict[str, float] = {}
    stage_idx = 0
    step = 0
    uniform_cycle = 0
    order = ["scale_N", "add_data", "add_experts", "add_adapters",
             "extend_horizon", "add_predicates"]
    while stage_idx < len(STAGES) and step < 320:
        step += 1
        sname, budget, targets = STAGES[stage_idx]
        metrics = metrics_at(x, laws)
        if milestone_met(metrics, targets, x):
            reached[sname] = cost
            stage_idx += 1
            continue
        if cost > budget:
            break
        cand = [(n, s, c) for n, s, c in next_actions(x)
                if latency_mofe(s) <= DEADLINE_MS and cost + c <= budget]
        if not cand:
            break
        if mode == "roadmap":
            weights = {m: max(0.0, targets.get(m, 0.0) - metrics[m]) + 0.015
                       for m in METRIC_NAMES}
            def score(item):
                _, s, c = item
                newm = metrics_at(s, laws)
                gain = sum(weights[m] * (newm[m] - metrics[m]) for m in METRIC_NAMES)
                return gain / max(c, 1e-6)
            choice = max(cand, key=score)
        elif mode == "metric_blind":
            def score(item):
                _, s, c = item
                newm = metrics_at(s, laws)
                return (newm["zero"] - metrics["zero"]) / max(c, 1e-6)
            choice = max(cand, key=score)
        elif mode == "uniform":
            want = order[uniform_cycle % len(order)]
            uniform_cycle += 1
            picked = [item for item in cand if item[0] == want]
            choice = picked[0] if picked else cand[0]
        elif mode == "random":
            choice = rng.choice(cand)
        else:
            raise ValueError(mode)
        name, nx, inc = choice
        x, cost = nx, cost + inc
    return dict(x=x, cost=cost, reached=reached, metrics=metrics_at(x, laws),
                stage_reached=stage_idx, latency=latency_mofe(x))


# ---------------------------------------------------------------------------
# STL: bounded always / eventually / until robustness over a trajectory
# ---------------------------------------------------------------------------

def robust_always(signal: np.ndarray) -> float:
    return float(np.min(signal))


def robust_eventually(signal: np.ndarray) -> float:
    return float(np.max(signal))


def robust_until(phi: np.ndarray, psi: np.ndarray) -> float:
    n = len(phi)
    vals = []
    for t in range(n):
        prefix = np.min(phi[t:])
        for u in range(t, n):
            vals.append(min(prefix, psi[u]))
            prefix = np.min(phi[t:u + 1]) if u + 1 < n else prefix
    return float(np.max(vals))


def stl_robustness(clearance: np.ndarray, goal_robust: np.ndarray) -> float:
    # phi = G_[0,T] (clearance > 0)  /\  F_[0,T] (goal_robust > 0)
    return min(robust_always(clearance), robust_eventually(goal_robust))


def _episode_env(rng: np.random.Generator, n_steps: int, dt: float):
    obstacles = []
    for i in range(3):
        x0 = rng.uniform(1.2, 3.8)
        if i % 2 == 0:
            y0, vy = rng.uniform(0.9, 2.4), -rng.uniform(0.45, 0.85)
        else:
            y0, vy = rng.uniform(-2.4, -0.9), rng.uniform(0.45, 0.85)
        vx = rng.uniform(-0.15, 0.15)
        t = np.arange(n_steps) * dt
        obstacles.append(np.stack([x0 + vx * t, y0 + vy * t], axis=1))
    start = np.array([0.0, rng.uniform(-0.3, 0.3)])
    goal = np.array([4.6, rng.uniform(-0.4, 0.4)])
    return np.array(obstacles), start, goal


def run_stl_episode(H: int, P: int, seed: int,
                    n_steps: int = 26, dt: float = 0.2) -> Dict[str, float]:
    rng = np.random.default_rng(seed)
    obstacles, pos, goal = _episode_env(rng, n_steps, dt)
    obs_r = 0.32
    goal_r = 0.45
    look = max(1, min(H, 12))
    sigma = 0.36 / math.sqrt(max(P, 1))
    n_dirs = min(32, max(8, 4 + int(2 * math.sqrt(P))))
    angles = np.linspace(0, 2 * math.pi, n_dirs, endpoint=False) + rng.uniform(0, 0.2)
    actions = np.stack([np.cos(angles), np.sin(angles)], axis=1)
    prev_vel = np.zeros(2)
    traj = [pos.copy()]
    for t in range(n_steps - 1):
        if np.linalg.norm(pos - goal) < goal_r:
            pos = pos + 0.0 * prev_vel
            traj.append(pos.copy())
            continue
        obs_now = obstacles[:, t, :]
        if t > 0:
            obs_vel = obstacles[:, t, :] - obstacles[:, t - 1, :]
        else:
            obs_vel = np.zeros((obstacles.shape[0], 2))
        hs = np.arange(1, look + 1)
        noise = rng.normal(0.0, 1.0, size=(len(hs), obstacles.shape[0], 2))
        pred_obs = (obs_now[None, :, :]
                    + hs[:, None, None] * obs_vel[None, :, :]
                    + sigma * noise)  # (H, K, 2)
        cand_pos = pos[None, :] + (dt * hs[:, None])[:, None, :] * actions[None, :, :]
        # candidate step positions: (H, A, 2)
        diff = cand_pos[:, :, None, :] - pred_obs[:, None, :, :]  # (H,A,K,2)
        dist = np.linalg.norm(diff, axis=-1) - obs_r  # (H,A,K)
        min_clear = np.min(dist, axis=(0, 2))  # (A,)
        progs = actions @ (goal - pos) / (np.linalg.norm(goal - pos) + 1e-8)
        wall_pen = 0.0
        cand_y = pos[1] + dt * look * actions[:, 1]
        wall_pen_arr = np.maximum(0.0, np.abs(cand_y) - 2.8)
        score = progs - 4.0 * np.maximum(0.0, 0.08 - min_clear) - wall_pen_arr
        act = actions[int(np.argmax(score))]
        prev_vel = act
        pos = pos + act * dt
        traj.append(pos.copy())
    traj = np.array(traj)
    # true robustness against actual obstacle trajectories
    obs_xy = obstacles[:, :n_steps, :].transpose(1, 0, 2)  # (T,K,2)
    d = np.linalg.norm(traj[:, None, :] - obs_xy, axis=-1) - obs_r
    clearance = np.min(d, axis=1)
    goal_robust = goal_r - np.linalg.norm(traj - goal[None, :], axis=1)
    rob = stl_robustness(clearance, goal_robust)
    return dict(robustness=rob, success=float(rob >= 0.0),
                min_clearance=float(np.min(clearance)),
                goal_reached=float(np.max(goal_robust) >= 0.0),
                final_dist=float(np.linalg.norm(traj[-1] - goal)))


def evaluate_stl_grid(n_episodes: int = 60) -> List[Dict]:
    configs = [
        ("Reactive (H=2,P=4)", 2, 4),
        ("H=4,P=8", 4, 8),
        ("H=6,P=16", 6, 16),
        ("H=8,P=24", 8, 24),
        ("H=10,P=32", 10, 32),
        ("H=12,P=48 (Full)", 12, 48),
        ("H=14,P=64", 14, 64),
    ]
    rows = []
    for name, H, P in configs:
        res = [run_stl_episode(H, P, seed=SEED + 100 + i) for i in range(n_episodes)]
        rows.append(dict(
            name=name, H=H, P=P,
            success=float(np.mean([r["success"] for r in res])),
            robustness=float(np.mean([r["robustness"] for r in res])),
            min_clear=float(np.mean([r["min_clearance"] for r in res])),
            goal_rate=float(np.mean([r["goal_reached"] for r in res])),
        ))
    return rows


# ---------------------------------------------------------------------------
# Robot competition: Swiss tournament + Elo + hidden task distribution
# ---------------------------------------------------------------------------

HIDDEN_WEIGHTS = dict(zero=0.12, cross=0.16, dynamic=0.22,
                      stl=0.24, forecast=0.16, usability=0.10)
PUBLIC_WEIGHTS = dict(zero=0.60, cross=0.0, dynamic=0.0,
                      stl=0.0, forecast=0.0, usability=0.40)

POLICIES = [
    ("DFV-R (baseline)", dict(N=128., D=128., M=12., E=4., H=2., P=4.), False),
    ("DFV-SR (no ST)", dict(N=384., D=256., M=24., E=8., H=2., P=4.), False),
    ("Reactive+Data (public)", dict(N=512., D=512., M=28., E=12., H=2., P=4.), True),
    ("STL-lite", dict(N=256., D=256., M=20., E=8., H=6., P=16.), False),
    ("STL-mid", dict(N=384., D=384., M=24., E=10., H=10., P=32.), False),
    ("STL-full", dict(N=512., D=512., M=28., E=12., H=14., P=56.), False),
    ("Forecast-heavy", dict(N=384., D=384., M=24., E=10., H=14., P=40.), False),
    ("Predicate-heavy", dict(N=384., D=384., M=24., E=10., H=6., P=64.), False),
    ("Public-tuner", dict(N=512., D=256., M=28., E=8., H=2., P=4.), True),
    ("Balanced-train", dict(N=640., D=512., M=32., E=12., H=12., P=48.), False),
]


def policy_scores(x: Dict[str, float], overfit: bool):
    m = {k: true_success(k, x) for k in METRIC_NAMES}
    if overfit:
        m = dict(m)
        m["stl"] = max(0.0, m["stl"] - 0.10)
        m["forecast"] = max(0.0, m["forecast"] - 0.07)
    hidden = sum(HIDDEN_WEIGHTS[k] * m[k] for k in METRIC_NAMES)
    public = sum(PUBLIC_WEIGHTS[k] * m[k] for k in METRIC_NAMES)
    if overfit:
        public += 0.070
    comp = 0.60 * hidden + 0.20 * m["stl"] + 0.20 * m["forecast"]
    return hidden, public, comp


def _match(rng, pi, pj, n_tasks: int) -> int:
    si = rng.binomial(n_tasks, float(np.clip(pi, 0, 1)))
    sj = rng.binomial(n_tasks, float(np.clip(pj, 0, 1)))
    if si == sj:
        return int(rng.integers(0, 2))
    return 1 if si > sj else 0


def run_swiss(seed: int, rounds: int = 8, n_tasks: int = 40) -> List[float]:
    rng = np.random.default_rng(seed)
    n = len(POLICIES)
    true_p = [max(0.05, min(0.95, policy_scores(x, overfit)[2]))
              for _, x, overfit in POLICIES]
    elo = np.full(n, 1000.0)
    k_factor = 24.0
    for r in range(rounds):
        order = list(rng.permutation(n))
        if r > 0:
            order = sorted(order, key=lambda i: -elo[i])
        for a in range(0, n - 1, 2):
            i, j = order[a], order[a + 1]
            y = _match(rng, true_p[i], true_p[j], n_tasks)
            ei = 1.0 / (1.0 + 10 ** ((elo[j] - elo[i]) / 400.0))
            elo[i] += k_factor * (y - ei)
            elo[j] += k_factor * ((1 - y) - (1 - ei))
    return elo.tolist()


def tournament_study(n_runs: int = 40) -> Dict:
    hidden_scores, public_scores = [], []
    for name, x, overfit in POLICIES:
        h, p, _ = policy_scores(x, overfit)
        hidden_scores.append(h)
        public_scores.append(p)
    elo_sum = np.zeros(len(POLICIES))
    pick_tour, pick_pub, pick_oracle = [], [], []
    for s in range(n_runs):
        elo = np.array(run_swiss(SEED + 500 + s))
        elo_sum += elo
        pick_tour.append(int(np.argmax(elo)))
        pick_pub.append(int(np.argmax(public_scores)))
        pick_oracle.append(int(np.argmax(hidden_scores)))
    mean_elo = elo_sum / n_runs
    hidden_arr = np.array(hidden_scores)
    public_arr = np.array(public_scores)
    tour_hidden = float(np.mean(hidden_arr[pick_tour]))
    pub_hidden = float(np.mean(hidden_arr[pick_pub]))
    oracle_hidden = float(np.max(hidden_arr))
    return dict(
        hidden=hidden_scores, public=public_scores, mean_elo=mean_elo.tolist(),
        tour_pick_rate={i: pick_tour.count(i) / n_runs for i in range(len(POLICIES))},
        pub_pick_rate={i: pick_pub.count(i) / n_runs for i in range(len(POLICIES))},
        tour_hidden=tour_hidden, pub_hidden=pub_hidden, oracle_hidden=oracle_hidden,
        regret_tour=oracle_hidden - tour_hidden,
        regret_pub=oracle_hidden - pub_hidden,
    )


def wilson_lb(wins: int, n: int, z: float = 1.645) -> float:
    if n == 0:
        return 0.0
    p = wins / n
    denom = 1.0 + z * z / n
    center = p + z * z / (2 * n)
    rad = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0.0, (center - rad) / denom)


def certify_study(n_matches: int = 50, n_mc: int = 20000) -> List[Dict]:
    rng = np.random.default_rng(SEED + 9)
    rows = []
    for p_true in (0.50, 0.55, 0.60, 0.65):
        wins = rng.binomial(n_matches, p_true, size=n_mc)
        point_pass = float(np.mean(wins / n_matches > 0.50))
        uniq, counts = np.unique(wins, return_counts=True)
        lcb_u = np.array([wilson_lb(int(w), n_matches, z=1.645) for w in uniq])
        lcb_pass = float(np.sum((lcb_u > 0.50) * counts) / n_mc)
        mean_lcb = float(np.sum(lcb_u * counts) / n_mc)
        rows.append(dict(p=p_true, point_pass=point_pass, lcb_pass=lcb_pass,
                         mean_lcb=mean_lcb))
    return rows


def main() -> None:
    np.random.seed(SEED)
    random.seed(SEED)
    laws = fit_scaling_laws(SEED + 1)

    print("=" * 100)
    print("Spatio-Temporal + Competition-certified DFV (DFV-STC, Round 1)")
    print("=" * 100)
    print(f"seed={SEED} | deadline={DEADLINE_MS}ms | top-k={TOP_K} | state=(N,D,M,E,H,P)")

    print("\n[1] Extended scaling-law fit (7 features, 320 noisy samples/metric)")
    print(f"{'Metric':14s} {'eps':>7s} {'a_N':>7s} {'b_D':>7s} {'c_M':>7s} {'d_E':>7s} {'e_H':>7s} {'f_P':>7s} {'MAE':>8s} {'R2':>7s}")
    for m in METRIC_NAMES:
        law = laws[m]
        print(f"{METRIC_CN[m]:14s} " + " ".join(f"{v:7.4f}" for v in law.coef)
              + f" {law.mae:8.4f} {law.r2:7.4f}")

    print("\n[2] Closed-loop STL proxy simulation (2D moving obstacles, bounded G/F)")
    stl_rows = evaluate_stl_grid()
    print(f"{'Config':24s} {'STL-Success':>12s} {'MeanRobust':>11s} {'MinClear':>9s} {'GoalRate':>9s}")
    print("-" * 68)
    for r in stl_rows:
        print(f"{r['name']:24s} {r['success']:12.3f} {r['robustness']:11.3f} "
              f"{r['min_clear']:9.3f} {r['goal_rate']:9.3f}")

    print("\n[3] STL-augmented roadmap scheduling")
    modes = [("roadmap", "DFV-STC Roadmap (proposed)"),
             ("metric_blind", "Zero-only greedy"),
             ("uniform", "Uniform round-robin"),
             ("random", "Random allocation")]
    results = {mode: run_allocation(mode, laws, SEED + 7)
               for mode, _ in modes if mode != "random"}
    rand_runs = [run_allocation("random", laws, s) for s in range(40)]
    results["random"] = dict(
        x={k: float(np.mean([r["x"][k] for r in rand_runs])) for k in BASELINE},
        cost=float(np.mean([r["cost"] for r in rand_runs])),
        stage_reached=float(np.mean([r["stage_reached"] for r in rand_runs])),
        metrics={m: float(np.mean([r["metrics"][m] for r in rand_runs])) for m in METRIC_NAMES},
        latency=float(np.mean([r["latency"] for r in rand_runs])),
        full_rate=float(np.mean([r["stage_reached"] == len(STAGES) for r in rand_runs])),
    )
    hdr = (f"{'Allocation':30s} {'Cost':>6s} {'Stage':>6s} {'Zero':>5s} {'Cross':>5s} "
           f"{'Dyn':>5s} {'STL':>5s} {'Fcst':>5s} {'Usab':>5s} {'Lat':>6s}")
    print(hdr)
    print("-" * len(hdr))
    for mode, label in modes:
        r = results[mode]
        mm = r["metrics"]
        print(f"{label:30s} {r['cost']:6.1f} {r['stage_reached']:6.2f} "
              f"{mm['zero']:5.3f} {mm['cross']:5.3f} {mm['dynamic']:5.3f} "
              f"{mm['stl']:5.3f} {mm['forecast']:5.3f} {mm['usability']:5.3f} "
              f"{r['latency']:5.2f}m")
    full = results["roadmap"]
    print("\n  Roadmap final state: " + ", ".join(f"{k}={v:.0f}" for k, v in full["x"].items())
          + f", cumulative cost={full['cost']:.1f}")
    print("  Milestone costs: " + ", ".join(
        f"{s[0]}={full['reached'].get(s[0], float('nan')):.1f}" for s in STAGES))

    print("\n[4] Ablations at roadmap final state (plus STL/competition variants)")
    fx = full["x"]
    ab = [
        ("DFV-R (prev baseline)", BASELINE),
        ("DFV-SR (no ST module)", dict(fx, H=2., P=4.)),
        ("DFV-STC w/o STL (zero-only)", results["metric_blind"]["x"]),
        ("DFV-STC Full", fx),
    ]
    print(f"{'Variant':30s} {'Zero':>5s} {'Cross':>5s} {'Dyn':>5s} {'STL':>5s} "
          f"{'Fcst':>5s} {'Usab':>5s} {'Cost':>6s} {'Lat(ms)':>8s} {'DL':>4s}")
    print("-" * 92)
    for name, st in ab:
        mm = metrics_at(st, laws)
        lat = latency_mofe(st)
        cost = full["cost"] if name not in ("DFV-R (prev baseline)",) else 0.0
        if name == "DFV-STC w/o STL (zero-only)":
            cost = results["metric_blind"]["cost"]
        print(f"{name:30s} {mm['zero']:5.3f} {mm['cross']:5.3f} {mm['dynamic']:5.3f} "
              f"{mm['stl']:5.3f} {mm['forecast']:5.3f} {mm['usability']:5.3f} "
              f"{cost:6.1f} {lat:8.2f} {str(lat <= DEADLINE_MS):>4s}")

    print("\n[5] Robot-competition policy pool (true hidden vs public split scores)")
    tour = tournament_study()
    print(f"{'Policy':28s} {'Hidden':>7s} {'Public':>7s} {'Elo':>8s} {'TourPick%':>9s} {'PubPick%':>8s}")
    print("-" * 78)
    for i, (name, _, _) in enumerate(POLICIES):
        print(f"{name:28s} {tour['hidden'][i]:7.3f} {tour['public'][i]:7.3f} "
              f"{tour['mean_elo'][i]:8.1f} {tour['tour_pick_rate'][i]*100:9.1f} "
              f"{tour['pub_pick_rate'][i]*100:8.1f}")
    print(f"  Oracle hidden={tour['oracle_hidden']:.3f} | "
          f"Tournament-selected hidden={tour['tour_hidden']:.3f} "
          f"(regret={tour['regret_tour']:.4f}) | "
          f"Public-selected hidden={tour['pub_hidden']:.3f} "
          f"(regret={tour['regret_pub']:.4f})")

    print("\n[6] Certification gate: point win-rate vs Wilson LCB (n=50 matches)")
    cert = certify_study()
    print(f"{'TrueWinP':>9s} {'P(point>0.50)':>14s} {'P(LCB>0.50)':>13s} {'MeanLCB':>9s}")
    print("-" * 48)
    for r in cert:
        print(f"{r['p']:9.2f} {r['point_pass']*100:13.2f}% {r['lcb_pass']*100:12.2f}% "
              f"{r['mean_lcb']:9.4f}")

    print("\n[7] Capacity pressure: M x E x H x P (MoFE sparse vs dense latency)")
    print(f"{'State (N,M,E,H,P)':24s} {'Zero':>6s} {'STL':>6s} {'LatMoFE':>8s} {'LatDense':>8s} {'DenseOK':>7s}")
    print("-" * 68)
    for M, E, H, P in ((12, 4, 4, 8), (24, 8, 8, 24), (32, 12, 12, 48),
                       (56, 16, 16, 64), (64, 16, 16, 64)):
        st = dict(N=512., D=512., M=float(M), E=float(E), H=float(H), P=float(P))
        mm = metrics_at(st, laws)
        lm, ld = latency_mofe(st), latency_dense(st)
        print(f"M={M:<2d},E={E:<2d},H={H:<2d},P={P:<2d}       "
              f"{mm['zero']:6.3f} {mm['stl']:6.3f} {lm:7.2f}m {ld:7.2f}m {str(ld <= DEADLINE_MS):>7s}")

    print("\n[Key takeaways]")
    print(f"  - STL closed-loop success rises from {stl_rows[0]['success']:.3f} (reactive) "
          f"to {stl_rows[-1]['success']:.3f} (H=14,P=64); mean robustness "
          f"{stl_rows[0]['robustness']:.3f} -> {stl_rows[-1]['robustness']:.3f}")
    print(f"  - Scaling law max MAE={max(l.mae for l in laws.values()):.4f}, "
          f"min R2={min(l.r2 for l in laws.values()):.4f}")
    print(f"  - Roadmap: {full['stage_reached']}/4 stages at cost {full['cost']:.1f} "
          f"(uniform {results['uniform']['stage_reached']}/4@{results['uniform']['cost']:.1f}, "
          f"zero-only {results['metric_blind']['stage_reached']}/4@{results['metric_blind']['cost']:.1f}, "
          f"random {results['random']['stage_reached']:.2f}/4@{results['random']['cost']:.1f} "
          f"[{results['random']['full_rate']*100:.0f}% full])")
    print(f"  - Tournament selection regret {tour['regret_tour']:.4f} vs public-split "
          f"selection regret {tour['regret_pub']:.4f} "
          f"(hidden {tour['tour_hidden']:.3f} vs {tour['pub_hidden']:.3f})")
    print(f"  - Certification gate at p=0.50: false pass "
          f"{cert[0]['point_pass']*100:.1f}% (point) -> {cert[0]['lcb_pass']*100:.1f}% (Wilson LCB); "
          f"power at p=0.65: {cert[-1]['point_pass']*100:.1f}% -> {cert[-1]['lcb_pass']*100:.1f}%")
    print(f"  - At M=64,E=16,H=16,P=64: MoFE {latency_mofe(dict(N=512.,D=512.,M=64.,E=16.,H=16.,P=64.)):.2f}ms "
          f"vs dense {latency_dense(dict(N=512.,D=512.,M=64.,E=16.,H=16.,P=64.)):.2f}ms")


if __name__ == "__main__":
    main()
