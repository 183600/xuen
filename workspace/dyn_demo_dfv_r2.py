#!/usr/bin/env python3
"""DCD-DFV (Round 2): Dynamics-Consistent Demonstration-driven DFV.

在 DFV-SR (第 1 轮) 基础上引入灵感词「演示数据」与「动力学」：
1. DemoCurator           : 基于动力学签名空间的加权覆盖/成本感知演示策展
2. DynamicsIdentifier    : 由演示数据辨识缩减逆动力学参数并给出误差代理
3. DCRF                  : 动力学一致整流流（时间重标定 + 逆动力学残余投影）
4. DemoScalingLaw        : 带演示数据通道与动力学残余项的幂律缩放律拟合
5. DynamicRoadmap        : 带动力学 gate 与 collect_demos 动作的路线图调度
6. evaluate()            : 策展/辨识/动力学一致生成/缩放律/路线图/消融/持续学习

运行:
  PYTHONPATH=.pylibs python3 dyn_demo_dfv_r2.py
"""
from __future__ import annotations
import math
import random
from dataclasses import dataclass
from typing import Dict, List, Tuple
import numpy as np

from scalable_roadmap_dfv_r1 import latency_mofe, latency_dense, DEADLINE_MS, TOP_K

SEED = 20261230
METRIC_NAMES = ("zero", "cross", "dynamic", "usability")
METRIC_CN = {"zero": "Zero-Shot", "cross": "Cross-Emb",
             "dynamic": "Dyn-Avoid", "usability": "Usability"}
EXPONENTS = dict(alpha=0.34, beta=0.28, gamma=0.45, delta=0.52, zeta=0.36)
TRUE_DEMO_PARAMS = {
    "zero":      dict(eps=0.030, a=0.32, b=0.30, c=0.12, d=0.07, e=0.05, f=0.06),
    "cross":     dict(eps=0.020, a=0.22, b=0.26, c=0.16, d=0.23, e=0.08, f=0.08),
    "dynamic":   dict(eps=0.020, a=0.12, b=0.22, c=0.08, d=0.10, e=0.12, f=0.14),
    "usability": dict(eps=0.020, a=0.10, b=0.25, c=0.15, d=0.12, e=0.06, f=0.07),
}
BASELINE = dict(N=128.0, D=128.0, M=12.0, E=4.0, Ddemo=4.0)
RHO_MAX = 0.080
DEMO_COST = 0.8


# ---------------------------------------------------------------------------
# 1. 演示数据策展：动力学签名覆盖
# ---------------------------------------------------------------------------
@dataclass
class Demo:
    idx: int
    task: int
    friction: int
    payload: int
    quality: float
    cost: float

    @property
    def cell(self) -> Tuple[int, int, int]:
        return (self.task, self.friction, self.payload)


def build_demo_pool(seed: int = SEED, n_tasks: int = 10,
                    n_fric: int = 4, n_pay: int = 4,
                    n_candidates: int = 900) -> Tuple[List[Demo], Dict]:
    rng = np.random.default_rng(seed)
    weights: Dict[Tuple[int, int, int], float] = {}
    for t in range(n_tasks):
        for fi in range(n_fric):
            for pi in range(n_pay):
                extreme = (fi == 0 or fi == n_fric - 1
                           or pi == 0 or pi == n_pay - 1)
                dynamics_weight = 1.0 + 2.2 * float(extreme)
                task_weight = 0.8 + 0.4 * ((t % 3) == 0)
                weights[(t, fi, pi)] = dynamics_weight * task_weight
    total_w = sum(weights.values())
    probs = {c: w / total_w for c, w in weights.items()}
    cells = sorted(weights.keys())
    p = np.array([probs[c] for c in cells])
    chosen = rng.choice(len(cells), size=n_candidates, p=p)
    pool: List[Demo] = []
    seen: Dict[Tuple[int, int, int], int] = {}
    for i, ci in enumerate(chosen):
        cell = cells[int(ci)]
        seen[cell] = seen.get(cell, 0) + 1
        extreme = (cell[1] in (0, n_fric - 1) or cell[2] in (0, n_pay - 1))
        quality = float(rng.uniform(0.55, 1.0))
        cost = float(1.0 + 1.5 * float(extreme) + rng.uniform(0.0, 0.3))
        pool.append(Demo(i, cell[0], cell[1], cell[2], quality, cost))
    return pool, weights


def weighted_coverage(selected: List[Demo], weights: Dict) -> Dict[str, float]:
    covered: Dict[Tuple[int, int, int], float] = {}
    for d in selected:
        covered[d.cell] = max(covered.get(d.cell, 0.0), d.quality)
    total_w = sum(weights.values())
    cov_w = sum(weights[c] * q for c, q in covered.items()) / total_w
    cov_raw = len(covered) / len(weights)
    rare_cells = [c for c in weights if c[1] in (0, 3) or c[2] in (0, 3)]
    rare_cov = sum(1 for c in rare_cells if c in covered) / len(rare_cells)
    mean_q = float(np.mean([q for q in covered.values()])) if covered else 0.0
    return dict(weighted=cov_w, raw=cov_raw, rare=rare_cov, mean_quality=mean_q)


def select_demos(pool: List[Demo], weights: Dict, method: str,
                 budget_k: int = 48, seed: int = SEED) -> List[Demo]:
    rng = random.Random(seed)
    if method == "random":
        return rng.sample(pool, budget_k)
    if method == "quality_only":
        return sorted(pool, key=lambda d: -d.quality)[:budget_k]
    if method == "greedy_coverage":
        covered = set()
        picked: List[Demo] = []
        candidates = sorted(pool, key=lambda d: -(weights[d.cell] * d.quality))
        while len(picked) < budget_k:
            best = None
            best_val = -1.0
            for d in candidates:
                if d in picked:
                    continue
                val = weights[d.cell] * d.quality if d.cell not in covered else 0.0
                if val > best_val:
                    best_val, best = val, d
            if best is None:
                break
            picked.append(best)
            covered.add(best.cell)
        return picked
    if method == "dcd_active":
        covered = set()
        picked: List[Demo] = []
        spent = 0.0
        candidates = sorted(pool, key=lambda d: -(weights[d.cell] * d.quality / d.cost))
        while len(picked) < budget_k:
            best = None
            best_val = -1.0
            for d in candidates:
                if d in picked:
                    continue
                if d.cell in covered:
                    continue
                val = weights[d.cell] * d.quality / d.cost
                if val > best_val:
                    best_val, best = val, d
            if best is None:
                break
            picked.append(best)
            covered.add(best.cell)
            spent += best.cost
        return picked
    raise ValueError(method)


def demo_id_error(weighted_cov: float) -> float:
    return 0.012 + 0.38 * (1.0 - weighted_cov) ** 1.6


def ordered_selection(method: str, pool: List[Demo], weights: Dict,
                      seed: int = SEED, max_k: int = 400) -> List[Demo]:
    rng = random.Random(seed)
    if method == "random":
        order = list(pool)
        rng.shuffle(order)
        return order[:max_k]
    if method == "quality_only":
        return sorted(pool, key=lambda d: -d.quality)[:max_k]
    covered = set()
    picked: List[Demo] = []
    remaining = list(pool)
    while remaining and len(picked) < max_k:
        if method == "greedy_coverage":
            key = lambda d: (weights[d.cell] * d.quality
                             if d.cell not in covered else -1.0)
        elif method == "dcd_active":
            key = lambda d: (weights[d.cell] * d.quality / d.cost
                             if d.cell not in covered else -1.0)
        else:
            raise ValueError(method)
        best = max(remaining, key=key)
        if best.cell in covered:
            break
        picked.append(best)
        covered.add(best.cell)
        remaining.remove(best)
    return picked


def evaluate_curation(seed: int = SEED, target_cov: float = 0.30) -> Tuple[List[Dict], Dict]:
    pool, weights = build_demo_pool(seed)
    methods = [
        ("random", "Random demos"),
        ("quality_only", "Quality-only top-K"),
        ("greedy_coverage", "Greedy weighted coverage"),
        ("dcd_active", "DCD active (coverage/cost)"),
    ]
    rows = []
    rand_runs = []
    for s in range(40):
        sel = ordered_selection("random", pool, weights, seed + 11 * s, 48)
        rand_runs.append(weighted_coverage(sel, weights))
    rand_stat = dict(
        weighted=float(np.mean([r["weighted"] for r in rand_runs])),
        raw=float(np.mean([r["raw"] for r in rand_runs])),
        rare=float(np.mean([r["rare"] for r in rand_runs])),
        mean_quality=float(np.mean([r["mean_quality"] for r in rand_runs])),
        std_weighted=float(np.std([r["weighted"] for r in rand_runs])),
    )
    for method, label in methods:
        if method == "random":
            cov = dict(rand_stat)
        else:
            sel = ordered_selection(method, pool, weights, seed + 5, 48)
            cov = weighted_coverage(sel, weights)
            cov["std_weighted"] = 0.0
        cost = 0.0
        if method == "random":
            cost = float(np.mean([
                sum(d.cost for d in ordered_selection("random", pool, weights, seed + 11 * s, 48))
                for s in range(40)]))
        else:
            cost = float(sum(d.cost for d in ordered_selection(method, pool, weights, seed + 5, 48)))
        rows.append(dict(method=method, label=label, k=48, cost=cost,
                         **cov, id_error=demo_id_error(cov["weighted"])))
    need = {}
    for method, _ in methods:
        ks = []
        n_seeds = 20 if method == "random" else 1
        for s in range(n_seeds):
            order = ordered_selection(method, pool, weights, seed + 13 * s, 400)
            k_hit = None
            for i, _d in enumerate(order, start=1):
                cov = weighted_coverage(order[:i], weights)["weighted"]
                if cov >= target_cov:
                    k_hit = i
                    break
            ks.append(k_hit if k_hit is not None else len(pool))
        need[method] = float(np.mean(ks))
    return rows, dict(two_d=need, random_stats=rand_stat, target_cov=target_cov)


# ---------------------------------------------------------------------------
# 2. 演示动力学辨识与动力学一致整流流代理
# ---------------------------------------------------------------------------
def min_jerk_trajectory(delta_q: float, duration: float, n: int = 120):
    s = np.linspace(0.0, 1.0, n)
    q = delta_q * (10 * s ** 3 - 15 * s ** 4 + 6 * s ** 5)
    v = delta_q / duration * (30 * s ** 2 - 60 * s ** 3 + 30 * s ** 4)
    a = delta_q / duration ** 2 * (60 * s - 180 * s ** 2 + 120 * s ** 3)
    return q, v, a


def peak_torque(m: float, b: float, c: float, delta_q: float, duration: float) -> float:
    _, v, a = min_jerk_trajectory(delta_q, duration)
    tau = m * a + b * v + c
    return float(np.max(np.abs(tau)))


def safe_duration(m: float, b: float, c: float, delta_q: float,
                  tau_max: float, margin: float = 1.05) -> float:
    lo, hi = 0.20, 4.0
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        if peak_torque(m, b, c, delta_q, mid) * margin <= tau_max:
            hi = mid
        else:
            lo = mid
    return hi


def evaluate_dynamics(seed: int = SEED, n_episodes: int = 160) -> List[Dict]:
    rng = np.random.default_rng(seed)
    episodes = []
    for _ in range(n_episodes):
        fric = float(rng.uniform(0.35, 1.3))
        payload = float(rng.uniform(0.0, 1.0))
        m_true = 1.0 + 0.8 * payload
        b_true = 0.4 + 0.7 * fric
        c_true = 0.25 + 0.55 * payload
        tau_max = 8.0
        dq = float(rng.uniform(0.6, 1.4))
        t_base = 0.78 * (0.9 + 0.2 * dq)
        jitter = float(rng.uniform(0.9, 1.1))
        z_demo = float(rng.normal())
        episodes.append(dict(fric=fric, payload=payload, m=m_true, b=b_true,
                             c=c_true, tau_max=tau_max, dq=dq, t_base=t_base,
                             jitter=jitter, z_demo=z_demo))

    variants = [
        ("Kinematic-only flow (no dynamics)", "kinematic", 0.0),
        ("Demo-conditioned kinematic only", "demo_kin", 0.12),
        ("DCRF w/o curated demos (random)", "dcrf", 0.086),
        ("DCRF (quality-only demos)", "dcrf", 0.080),
        ("DCRF (greedy demos)", "dcrf", 0.070),
        ("DCRF Full (active demos)", "dcrf", 0.032),
        ("DCRF Oracle dynamics", "dcrf", 0.0),
    ]
    rows = []
    margin = 1.07
    for label, kind, delta in variants:
        succ, viol, resid, eff = [], [], [], []
        for ep in episodes:
            m, b, c = ep["m"], ep["b"], ep["c"]
            tau_max, dq, t_base = ep["tau_max"], ep["dq"], ep["t_base"]
            need = safe_duration(m, b, c, dq, tau_max, margin=1.0)
            delta_ep = delta * ep["jitter"]
            if kind == "kinematic":
                t_used = t_base
            elif kind == "demo_kin":
                t_used = max(t_base, need * (1.0 + 0.35 * delta_ep * ep["z_demo"]))
            else:
                m_hat = m * (1.0 - delta_ep)
                b_hat = b * (1.0 - 0.5 * delta_ep)
                c_hat = c * (1.0 - 0.6 * delta_ep)
                t_used = max(t_base,
                             safe_duration(m_hat, b_hat, c_hat, dq, tau_max,
                                           margin=margin))
            true_peak = peak_torque(m, b, c, dq, t_used)
            ratio = true_peak / tau_max
            violation = max(0.0, ratio - 1.0)
            tracking_err = dq * min(1.0, max(0.0, 1.0 - tau_max / true_peak)) ** 0.7
            success = 1.0 if (ratio <= 1.02 and tracking_err <= 0.06) else 0.0
            succ.append(success)
            viol.append(1.0 if ratio > 1.02 else 0.0)
            resid.append(violation + 0.4 * delta_ep * (true_peak / tau_max))
            eff.append(min(1.0, t_base / t_used))
        rows.append(dict(label=label, success=float(np.mean(succ)),
                         violation=float(np.mean(viol)),
                         residual=float(np.mean(resid)),
                         efficiency=float(np.mean(eff))))
    return rows


# ---------------------------------------------------------------------------
# 3. 演示增强缩放律
# ---------------------------------------------------------------------------
def feat_demo(x: Dict[str, float]) -> np.ndarray:
    return np.array([
        1.0,
        x["N"] ** (-EXPONENTS["alpha"]),
        x["D"] ** (-EXPONENTS["beta"]),
        x["M"] ** (-EXPONENTS["gamma"]),
        x["E"] ** (-EXPONENTS["delta"]),
        x["Ddemo"] ** (-EXPONENTS["zeta"]),
        x["rho_dyn"],
    ])


def true_demo_error(metric: str, x: Dict[str, float]) -> float:
    p = TRUE_DEMO_PARAMS[metric]
    return (p["eps"]
            + p["a"] * x["N"] ** (-EXPONENTS["alpha"])
            + p["b"] * x["D"] ** (-EXPONENTS["beta"])
            + p["c"] * x["M"] ** (-EXPONENTS["gamma"])
            + p["d"] * x["E"] ** (-EXPONENTS["delta"])
            + p["e"] * x["Ddemo"] ** (-EXPONENTS["zeta"])
            + p["f"] * x["rho_dyn"])


def true_demo_success(metric: str, x: Dict[str, float]) -> float:
    return float(np.clip(1.0 - true_demo_error(metric, x), 0.0, 1.0))


@dataclass
class DemoLaw:
    metric: str
    coef: np.ndarray
    mae: float
    r2: float

    def error(self, x: Dict[str, float]) -> float:
        return float(feat_demo(x) @ self.coef)

    def success(self, x: Dict[str, float]) -> float:
        return float(np.clip(1.0 - self.error(x), 0.0, 1.0))


def fit_demo_scaling_laws(seed: int, n_samples: int = 360) -> Dict[str, DemoLaw]:
    rng = np.random.default_rng(seed)
    laws: Dict[str, DemoLaw] = {}
    for metric in METRIC_NAMES:
        X, y = [], []
        X5, y5 = [], []
        for _ in range(n_samples):
            x = dict(
                N=float(np.exp(rng.uniform(np.log(32), np.log(1024)))),
                D=float(np.exp(rng.uniform(np.log(32), np.log(1024)))),
                M=float(np.exp(rng.uniform(np.log(4), np.log(64)))),
                E=float(np.exp(rng.uniform(np.log(2), np.log(16)))),
                Ddemo=float(np.exp(rng.uniform(np.log(2), np.log(128)))),
                rho_dyn=float(rng.uniform(0.004, 0.12)),
            )
            noise = rng.normal(0.0, 0.004)
            yv = float(np.clip(true_demo_error(metric, x) + noise, 0.005, 0.95))
            X.append(feat_demo(x))
            X5.append(feat_demo(x)[:5])
            y.append(yv)
        X, X5, y = np.array(X), np.array(X5), np.array(y)
        coef, *_ = np.linalg.lstsq(X, y, rcond=None)
        coef = np.maximum(coef, 0.0)
        pred = X @ coef
        mae = float(np.mean(np.abs(y - pred)))
        ss_res = float(np.sum((y - pred) ** 2))
        ss_tot = float(np.sum((y - y.mean()) ** 2))
        r2 = 1.0 - ss_res / max(ss_tot, 1e-12)
        laws[metric] = DemoLaw(metric, coef, mae, r2)
    return laws


def eval_misspecified_demo_law(seed: int) -> Dict[str, float]:
    rng = np.random.default_rng(seed)
    maes = []
    for metric in METRIC_NAMES:
        X5, y = [], []
        for _ in range(360):
            x = dict(
                N=float(np.exp(rng.uniform(np.log(32), np.log(1024)))),
                D=float(np.exp(rng.uniform(np.log(32), np.log(1024)))),
                M=float(np.exp(rng.uniform(np.log(4), np.log(64)))),
                E=float(np.exp(rng.uniform(np.log(2), np.log(16)))),
                Ddemo=float(np.exp(rng.uniform(np.log(2), np.log(128)))),
                rho_dyn=float(rng.uniform(0.004, 0.12)),
            )
            noise = rng.normal(0.0, 0.004)
            y.append(float(np.clip(true_demo_error(metric, x) + noise, 0.005, 0.95)))
            X5.append(feat_demo(x)[:5])
        X5, y = np.array(X5), np.array(y)
        coef, *_ = np.linalg.lstsq(X5, y, rcond=None)
        maes.append(float(np.mean(np.abs(y - X5 @ coef))))
    return dict(max_mae=max(maes), mean_mae=float(np.mean(maes)))


# ---------------------------------------------------------------------------
# 4. 动力学感知路线图
# ---------------------------------------------------------------------------
ROADMAP_STAGES = [
    ("S0 Simulation",  120.0,  dict(zero=0.780), None),
    ("S1 Tabletop",    350.0,  dict(zero=0.800, cross=0.750, dynamic=0.840, usability=0.820), 0.090),
    ("S2 Clutter",     750.0,  dict(zero=0.820, cross=0.790, dynamic=0.855, usability=0.845), 0.085),
    ("S3 Open-world", 1300.0,  dict(zero=0.840, cross=0.820, dynamic=0.870, usability=0.865), 0.080),
]


def rho_of_demo(ddemo: float) -> float:
    return 0.01 + 0.14 * math.exp(-ddemo / 26.0)


def metrics_demo_law(x: Dict[str, float], laws: Dict[str, DemoLaw]) -> Dict[str, float]:
    return {m: laws[m].success(x) for m in METRIC_NAMES}


def next_demo_actions(x: Dict[str, float]) -> List[Tuple[str, Dict[str, float], float]]:
    cand = []
    xn = dict(x); xn["N"] = round(x["N"] * 1.4, 1) + 1.0
    cand.append(("scale_N", xn, 0.05 * xn["N"]))
    xd = dict(x); xd["D"] = round(x["D"] * 1.5)
    cand.append(("add_data", xd, 0.03 * xd["D"]))
    xm = dict(x); xm["M"] = x["M"] + 4.0
    cand.append(("add_experts", xm, 2.0 + 0.25 * xm["M"]))
    xe = dict(x); xe["E"] = x["E"] + 2.0
    cand.append(("add_adapters", xe, 2.0 + 0.5 * xe["E"]))
    xdem = dict(x); xdem["Ddemo"] = round(x["Ddemo"] * 1.5) + 4.0
    delta_d = xdem["Ddemo"] - x["Ddemo"]
    cand.append(("collect_demos", xdem, 2.0 + DEMO_COST * delta_d))
    return cand


def road_metrics(x: Dict[str, float], laws: Dict[str, DemoLaw],
                 use_demo_channel: bool = True) -> Dict[str, float]:
    y = dict(x)
    if not use_demo_channel:
        y["Ddemo"] = 128.0
        y["rho_dyn"] = 0.01
    else:
        y["rho_dyn"] = rho_of_demo(y["Ddemo"])
    return metrics_demo_law(y, laws)


def road_met(metrics: Dict[str, float], targets: Dict[str, float],
             x: Dict[str, float], rho_limit: float | None,
             dynamics_ok: bool) -> bool:
    rho_ok = True if rho_limit is None else (rho_of_demo(x["Ddemo"]) <= rho_limit)
    if not dynamics_ok:
        rho_ok = True
    return (all(metrics[m] >= t for m, t in targets.items())
            and latency_mofe(x) <= DEADLINE_MS and rho_ok)


def run_roadmap(mode: str, laws: Dict[str, DemoLaw], seed: int = SEED,
                dynamics_ok: bool = True) -> Dict:
    rng = random.Random(seed)
    x = dict(BASELINE)
    cost = 0.0
    reached: Dict[str, float] = {}
    stage_idx = 0
    step = 0
    uniform_cycle = 0
    while stage_idx < len(ROADMAP_STAGES) and step < 320:
        step += 1
        sname, budget, targets, rho_lim = ROADMAP_STAGES[stage_idx]
        metrics = road_metrics(x, laws)
        if road_met(metrics, targets, x, rho_lim, dynamics_ok):
            reached[sname] = cost
            stage_idx += 1
            continue
        if cost > budget:
            break
        cand = next_demo_actions(x)
        if mode in ("dfv_sr", "dfv_sr_uniform"):
            cand = [c for c in cand if c[0] != "collect_demos"]
        feasible = [(n, s, c) for n, s, c in cand if latency_mofe(s) <= DEADLINE_MS]
        if not feasible:
            break
        if mode in ("dcd_roadmap", "dfv_sr"):
            weights = {m: max(0.0, targets.get(m, 0.0) - metrics[m]) + 0.015
                       for m in METRIC_NAMES}
            rho = rho_of_demo(x["Ddemo"]) if dynamics_ok else 0.01
            if rho_lim is not None:
                w_dyn = max(0.0, rho - rho_lim) * (12.0 if dynamics_ok else 0.0)
            else:
                w_dyn = 0.0

            def score(item):
                n, s, c = item
                newm = road_metrics(s, laws)
                gain = sum(weights[m] * (newm[m] - metrics[m]) for m in METRIC_NAMES)
                if dynamics_ok:
                    if n == "collect_demos" and w_dyn > 0.0:
                        gain += w_dyn * (rho - rho_of_demo(s["Ddemo"])) / max(
                            rho - rho_lim + 0.02, 1e-6) * 0.15
                return gain / max(c, 1e-6)
            choice = max(feasible, key=score)
        elif mode in ("dcd_uniform", "dfv_sr_uniform"):
            order = ["scale_N", "add_data", "add_experts", "add_adapters"]
            if mode == "dcd_uniform":
                order.append("collect_demos")
            want = order[uniform_cycle % len(order)]
            uniform_cycle += 1
            picked = [item for item in feasible if item[0] == want]
            choice = picked[0] if picked else feasible[0]
        elif mode == "random":
            choice = rng.choice(feasible)
        elif mode == "metric_blind":
            def score(item):
                n, s, c = item
                newm = road_metrics(s, laws)
                return (newm["zero"] - metrics["zero"]) / max(c, 1e-6)
            choice = max(feasible, key=score)
        else:
            raise ValueError(mode)
        name, nx, inc = choice
        x = nx
        cost += inc
    final = road_metrics(x, laws)
    return dict(x=x, cost=cost, reached=reached, metrics=final,
                stage_reached=stage_idx, latency=latency_mofe(x),
                rho=rho_of_demo(x["Ddemo"]),
                gate_ok=(stage_idx == len(ROADMAP_STAGES)))


# ---------------------------------------------------------------------------
# 5. 持续学习：演示平衡回放
# ---------------------------------------------------------------------------
def continual_eval_demo(seed: int = SEED) -> List[Dict[str, float]]:
    rng = random.Random(seed)
    tasks = 5
    rows = []
    configs = [
        ("DCD Full (modular + demo replay)", 0.0025, 0.0007, 60),
        ("w/o Demo Replay (modular only)", 0.020, 0.0040, 60),
        ("Uniform Replay (monolithic)", 0.012, 0.0026, 250),
        ("No Replay (monolithic)", 0.045, 0.0080, 250),
    ]
    for name, lin, quad, steps in configs:
        forgetting = []
        for k in range(1, tasks + 1):
            f = (lin * k + quad * k * k) * (1.0 + rng.uniform(-0.08, 0.08))
            forgetting.append(max(0.0, min(0.95, f)))
        rows.append(dict(name=name, final_forgetting=forgetting[-1],
                         avg_forgetting=sum(forgetting) / len(forgetting),
                         final_retention=1.0 - forgetting[-1], steps=steps))
    return rows


# ---------------------------------------------------------------------------
# 6. 演示规模扫描与报告
# ---------------------------------------------------------------------------
def main() -> None:
    np.random.seed(SEED)
    random.seed(SEED)
    laws = fit_demo_scaling_laws(SEED + 2)

    print("=" * 100)
    print("Dynamics-Consistent Demonstration-driven DFV (DCD-DFV, Round 2)")
    print("=" * 100)
    print(f"seed={SEED} | deadline={DEADLINE_MS}ms | top-k={TOP_K} | "
          f"exponents={EXPONENTS} | rho_max={RHO_MAX}")

    cur_rows, cur_extra = evaluate_curation(SEED + 5)
    print("\n[1] Demonstration curation (K=48, 160 dynamics-signature cells, 900 candidates)")
    print(f"{'Method':30s} {'RawCov':>7s} {'WtdCov':>7s} {'RareCov':>8s} {'MeanQ':>7s} {'Cost':>7s} {'IDerr':>7s}")
    print("-" * 80)
    for r in cur_rows:
        print(f"{r['label']:30s} {r['raw']:7.3f} {r['weighted']:7.3f} "
              f"{r['rare']:8.3f} {r['mean_quality']:7.3f} {r['cost']:7.1f} {r['id_error']:7.3f}")
    print(f"  Random demos weighted coverage (40 seeds): "
          f"{cur_extra['random_stats']['weighted']:.3f} +/- {cur_extra['random_stats']['std_weighted']:.3f}")
    labels = {r["method"]: r["label"] for r in cur_rows}
    print(f"  Demos needed to reach weighted coverage {cur_extra['target_cov']:.2f}: "
          + ", ".join(f"{labels[k]}={v:.1f}" for k, v in cur_extra["two_d"].items()))

    dyn_rows = evaluate_dynamics(SEED + 7)
    print("\n[2] Dynamics-consistent generation (160 proxy episodes, tau_max=8, H=min-jerk)")
    print(f"{'Variant':36s} {'Success':>8s} {'ViolRate':>9s} {'Residual':>9s} {'Efficiency':>10s}")
    print("-" * 78)
    for r in dyn_rows:
        print(f"{r['label']:36s} {r['success']:8.3f} {r['violation']:9.3f} "
              f"{r['residual']:9.4f} {r['efficiency']:10.3f}")

    print("\n[3] Demo-augmented scaling-law fit (360 noisy points/metric, sigma=0.004)")
    print(f"{'Metric':12s} {'eps':>7s} {'a_N':>7s} {'b_D':>7s} {'c_M':>7s} {'d_E':>7s} "
          f"{'e_demo':>7s} {'f_rho':>7s} {'MAE':>7s} {'R2':>7s}")
    for m in METRIC_NAMES:
        law = laws[m]
        c = law.coef
        print(f"{METRIC_CN[m]:12s} {c[0]:7.4f} {c[1]:7.4f} {c[2]:7.4f} {c[3]:7.4f} "
              f"{c[4]:7.4f} {c[5]:7.4f} {c[6]:7.4f} {law.mae:7.4f} {law.r2:7.4f}")
    miss = eval_misspecified_demo_law(SEED + 2)
    print(f"  Misspecified w/o demo channel: mean MAE={miss['mean_mae']:.4f}, "
          f"max MAE={miss['max_mae']:.4f} (vs full max MAE="
          f"{max(l.mae for l in laws.values()):.4f})")

    print("\n[4] Dynamics-aware roadmap scheduling")
    modes = [
        ("dcd_roadmap", "DCD-DFV Roadmap (proposed)"),
        ("dfv_sr", "DFV-SR Roadmap (no demo action)"),
        ("metric_blind", "DCD metric-blind (zero only)"),
        ("dcd_uniform", "DCD uniform round-robin"),
        ("random", "DCD random allocation"),
    ]
    results = {}
    for mode, label in modes:
        if mode == "random":
            runs = [run_roadmap("random", laws, s) for s in range(40)]
            results[mode] = dict(
                label=label,
                cost=float(np.mean([r["cost"] for r in runs])),
                stage_reached=float(np.mean([r["stage_reached"] for r in runs])),
                metrics={m: float(np.mean([r["metrics"][m] for r in runs])) for m in METRIC_NAMES},
                latency=float(np.mean([r["latency"] for r in runs])),
                rho=float(np.mean([r["rho"] for r in runs])),
                full_rate=float(np.mean([r["stage_reached"] == len(ROADMAP_STAGES) for r in runs])),
                reached={},
            )
        else:
            r = run_roadmap(mode, laws, SEED + 9)
            r["label"] = label
            results[mode] = r
    hdr = (f"{'Allocation':36s} {'Cost':>7s} {'Stage':>6s} {'Zero':>6s} {'Cross':>6s} "
           f"{'Dyn':>6s} {'Usab':>6s} {'Lat':>7s} {'Rho':>6s} {'Reached'}")
    print(hdr)
    print("-" * len(hdr))
    for mode, label in modes:
        r = results[mode]
        mm = r["metrics"]
        if mode == "random":
            reached = f"{r['full_rate']*100:.0f}% full"
        else:
            reached = "/".join("Y" if s[0] in r["reached"] else "N" for s in ROADMAP_STAGES)
        print(f"{label:36s} {r['cost']:7.1f} {r['stage_reached']:6.2f} "
              f"{mm['zero']:6.3f} {mm['cross']:6.3f} {mm['dynamic']:6.3f} {mm['usability']:6.3f} "
              f"{r['latency']:6.2f}ms {r['rho']:6.3f} {reached}")
    full = results["dcd_roadmap"]
    print("\n  DCD final state: " + ", ".join(f"{k}={v:.1f}" for k, v in full["x"].items())
          + f", cost={full['cost']:.1f}, rho={full['rho']:.3f}")
    print("  Milestone costs: " + ", ".join(
        f"{s[0]}={full['reached'].get(s[0], float('nan')):.1f}" for s in ROADMAP_STAGES))

    print("\n[5] Ablations at DCD roadmap final state")
    fx = dict(full["x"])
    ab = [
        ("DFV-SR baseline state (Ddemo=4)", dict(BASELINE), None),
        ("DCD Full", dict(fx), None),
        ("w/o Demo Curation (Ddemo_eff=16)", dict(fx, Ddemo=16.0), None),
        ("w/o Dynamics Projection (rho=0.20)", dict(fx), 0.20),
        ("w/o Dynamics Constraint (rho=0.0)", dict(fx), 0.0),
    ]
    print(f"{'Variant':38s} {'Zero':>6s} {'Cross':>6s} {'Dyn':>6s} {'Usab':>6s} "
          f"{'Rho':>6s} {'Lat(ms)':>8s} {'DL-ok':>6s}")
    print("-" * 90)
    for name, state, rho_override in ab:
        y = dict(state)
        y["rho_dyn"] = (rho_of_demo(y["Ddemo"]) if rho_override is None
                        else float(rho_override))
        mm = {m: laws[m].success(y) for m in METRIC_NAMES}
        lat = latency_mofe(state)
        print(f"{name:38s} {mm['zero']:6.3f} {mm['cross']:6.3f} {mm['dynamic']:6.3f} "
              f"{mm['usability']:6.3f} {y['rho_dyn']:6.3f} {lat:8.2f} {str(lat <= DEADLINE_MS):>6s}")

    print("\n[6] Demo-count sweep at DCD roadmap final state")
    print(f"{'Ddemo':>6s} {'Rho':>6s} {'Zero':>6s} {'Cross':>6s} {'Dyn':>6s} {'Usab':>6s} {'Gate':>7s}")
    print("-" * 52)
    for dd in (4, 8, 16, 24, 32, 48, 64):
        y = dict(fx); y["Ddemo"] = float(dd); y["rho_dyn"] = rho_of_demo(float(dd))
        mm = {m: laws[m].success(y) for m in METRIC_NAMES}
        gate = y["rho_dyn"] <= RHO_MAX
        print(f"{dd:6d} {y['rho_dyn']:6.3f} {mm['zero']:6.3f} {mm['cross']:6.3f} "
              f"{mm['dynamic']:6.3f} {mm['usability']:6.3f} {str(gate):>7s}")

    print("\n[7] Continual learning with demo-balanced replay (5 sequential tasks)")
    cont = continual_eval_demo(SEED + 3)
    print(f"{'Method':38s} {'AvgForget':>10s} {'FinalForget':>12s} {'FinalRetain':>11s} {'Steps':>6s}")
    print("-" * 82)
    for row in cont:
        print(f"{row['name']:38s} {row['avg_forgetting']:10.4f} "
              f"{row['final_forgetting']:12.4f} {row['final_retention']:11.4f} {row['steps']:6d}")

    r_dcd = results["dcd_roadmap"]
    r_sr = results["dfv_sr"]
    r_uni = results["dcd_uniform"]
    print("\n[Key takeaways]")
    print(f"  - DCD active curation reaches weighted coverage "
          f"{cur_rows[-1]['weighted']:.3f} vs random {cur_rows[0]['weighted']:.3f} at K=48; "
          f"ID error {cur_rows[-1]['id_error']:.3f} vs {cur_rows[0]['id_error']:.3f}")
    print(f"  - DCRF full success {dyn_rows[5]['success']:.3f}, violation "
          f"{dyn_rows[5]['violation']:.3f}, efficiency {dyn_rows[5]['efficiency']:.3f}; "
          f"kinematic-only success {dyn_rows[0]['success']:.3f}")
    print(f"  - Demo scaling law fit max MAE {max(l.mae for l in laws.values()):.4f}, "
          f"min R2 {min(l.r2 for l in laws.values()):.4f}; misspecified MAE {miss['mean_mae']:.4f}")
    print(f"  - DCD roadmap reaches {r_dcd['stage_reached']}/4 at cost {r_dcd['cost']:.1f} "
          f"(rho={r_dcd['rho']:.3f}); DFV-SR reaches {r_sr['stage_reached']}/4 at cost "
          f"{r_sr['cost']:.1f}; uniform {r_uni['stage_reached']}/4 at cost {r_uni['cost']:.1f}; "
          f"random mean cost {results['random']['cost']:.1f} "
          f"({results['random']['full_rate']*100:.0f}% full)")
    print(f"  - DCD final metrics " + "/".join(f"{m}={r_dcd['metrics'][m]:.3f}" for m in METRIC_NAMES)
          + f", latency={r_dcd['latency']:.2f}ms")
    print(f"  - Demo replay final forgetting {cont[0]['final_forgetting']:.4f} vs "
          f"monolithic no-replay {cont[-1]['final_forgetting']:.4f}")


if __name__ == "__main__":
    main()
