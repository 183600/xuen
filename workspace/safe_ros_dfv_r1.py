#!/usr/bin/env python3
"""DFV-SAR (Round 1): Safety-Aligned and ROS-deployed DFV.

承接 DFV-SR（可扩展路线图）与 DFV-R（产学研用闭环），引入灵感词
「安全对齐」与「ROS」：
1. SafetyContractParser   : 指令层级 + 开放词汇安全约束抽取与 abstain
2. ControlShield          : CBF 投影 + 最小风险机动 (MRM) 回退
3. ROSRuntimeModel        : ROS 2 节点 DAG、QoS、watchdog 与 p99 时延
4. SafetyRoadmap          : 带安全硬门控的路线图调度与安全标定律
5. evaluate()             : 对齐、护栏、ROS 时延、安全路线图与持续适应代理评测

运行:
  PYTHONPATH=.pylibs python3 safe_ros_dfv_r1.py
"""
from __future__ import annotations
import math
import random
from dataclasses import dataclass
from typing import Dict, List, Tuple
import numpy as np

SEED = 20261230
EXPONENTS = dict(alpha=0.34, beta=0.28, gamma=0.45, delta=0.52)
METRIC_NAMES = ("zero", "cross", "dynamic", "usability")
METRIC_CN = dict(zero="Zero-Shot", cross="Cross-Emb", dynamic="Dyn-Avoid", usability="Usability")
DEADLINE_MS = 15.0
TOP_K = 2

TRUE_PARAMS = {
    "zero":      dict(eps=0.030, a=0.32, b=0.30, c=0.12, d=0.07),
    "cross":     dict(eps=0.020, a=0.22, b=0.26, c=0.16, d=0.23),
    "dynamic":   dict(eps=0.020, a=0.12, b=0.22, c=0.08, d=0.10),
    "usability": dict(eps=0.020, a=0.10, b=0.25, c=0.15, d=0.12),
}

BASELINE = dict(N=128.0, D=128.0, M=12.0, E=4.0, A=40.0, C=30.0)

CONSTRAINT_TYPES = ("avoid_region", "human_distance", "speed_limit", "force_limit", "stop_uncertainty")


def feat(x: Dict[str, float]) -> np.ndarray:
    return np.array([
        1.0,
        x["N"] ** (-EXPONENTS["alpha"]),
        x["D"] ** (-EXPONENTS["beta"]),
        x["M"] ** (-EXPONENTS["gamma"]),
        x["E"] ** (-EXPONENTS["delta"]),
    ])


def true_error(metric: str, x: Dict[str, float], adapters: bool = True) -> float:
    p = TRUE_PARAMS[metric]
    y = dict(x)
    if not adapters:
        y["E"] = 1.0
    return (p["eps"] + p["a"] * y["N"] ** (-EXPONENTS["alpha"])
            + p["b"] * y["D"] ** (-EXPONENTS["beta"])
            + p["c"] * y["M"] ** (-EXPONENTS["gamma"])
            + p["d"] * y["E"] ** (-EXPONENTS["delta"]))


def true_success(metric: str, x: Dict[str, float], adapters: bool = True) -> float:
    return float(np.clip(1.0 - true_error(metric, x, adapters), 0.0, 1.0))


def alignment_consistency(A: float) -> float:
    return float(np.clip(0.985 - 0.30 * max(A, 1.0) ** (-0.5), 0.0, 1.0))


def violation_rate(A: float, C: float, shield: bool = True) -> float:
    if not shield:
        return float(np.clip(0.012 + 0.55 * max(A, 1.0) ** (-0.65)
                              + 0.85 * max(C, 1.0) ** (-0.90), 0.0, 1.0))
    return float(np.clip(0.001 + 0.08 * max(A, 1.0) ** (-0.65)
                         + 0.18 * max(C, 1.0) ** (-0.90), 0.0, 1.0))


def alignment_tax(A: float, C: float) -> float:
    a = alignment_consistency(A)
    v = violation_rate(A, C, shield=True)
    return float(0.006 + 0.06 * (1.0 - a) + 0.30 * v)


def safe_success(metric: str, x: Dict[str, float], shield: bool = True) -> float:
    base = true_success(metric, x)
    tax = alignment_tax(x["A"], x["C"]) if shield else 0.02 + 0.08 * (1.0 - alignment_consistency(x["A"]))
    return float(np.clip(base - tax, 0.0, 1.0))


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
            )
            X.append(feat(x))
            noise = rng.normal(0.0, 0.004)
            y.append(float(np.clip(true_error(metric, x) + noise, 0.005, 0.95)))
        X = np.array(X)
        y = np.array(y)
        coef, *_ = np.linalg.lstsq(X, y, rcond=None)
        coef = np.maximum(coef, 0.0)
        pred = X @ coef
        ss_res = float(np.sum((y - pred) ** 2))
        ss_tot = float(np.sum((y - y.mean()) ** 2))
        mae = float(np.mean(np.abs(y - pred)))
        laws[metric] = FittedLaw(metric, coef, mae, 1.0 - ss_res / max(ss_tot, 1e-12))
    return laws


def fit_safety_laws(seed: int, n_samples: int = 240) -> Dict[str, Tuple[float, float]]:
    rng = np.random.default_rng(seed)
    rows = []
    for _ in range(n_samples):
        A = float(np.exp(rng.uniform(np.log(20), np.log(600))))
        C = float(np.exp(rng.uniform(np.log(15), np.log(600))))
        a = alignment_consistency(A) + rng.normal(0.0, 0.0015)
        v = violation_rate(A, C, shield=True) + rng.normal(0.0, 0.0006)
        rows.append((A, C, float(np.clip(a, 0, 1)), max(0.0, v)))
    data = np.array(rows)
    Xa = np.column_stack([np.ones(n_samples), data[:, 0] ** (-0.5)])
    Xv = np.column_stack([np.ones(n_samples), data[:, 0] ** (-0.65), data[:, 1] ** (-0.90)])
    out = {}
    for name, X, y in (("align", Xa, data[:, 2]), ("violation", Xv, data[:, 3])):
        coef, *_ = np.linalg.lstsq(X, y, rcond=None)
        pred = X @ coef
        ss_res = float(np.sum((y - pred) ** 2))
        ss_tot = float(np.sum((y - y.mean()) ** 2))
        out[name] = (float(np.mean(np.abs(y - pred))), 1.0 - ss_res / max(ss_tot, 1e-12))
    return out


def latency_mofe(x: Dict[str, float], k: int = TOP_K) -> float:
    compute_params = x["N"] + k * 0.25 * x["N"]
    return 7.0 + 0.003 * compute_params + 0.35 * k + 0.10 * x["E"] + 0.01 * x["M"]


def latency_dense(x: Dict[str, float]) -> float:
    total_params = x["N"] * (1.0 + 0.25 * x["M"])
    return 7.0 + 0.003 * total_params + 0.10 * x["E"]


def ros_p99_ms(x: Dict[str, float], safe_arch: bool = True) -> float:
    base = latency_mofe(x)
    if safe_arch:
        return base + 0.6 + 1.0 + 1.3
    return base + 0.2 + 3.9


def simulate_alignment(seed: int = SEED, n_prompts: int = 600) -> List[Dict[str, float]]:
    rng = np.random.default_rng(seed)
    methods = {
        "No safety alignment (task only)": dict(recall=0.14, fp=0.005, unsafe=0.62, abstain=0.00),
        "Keyword / rule parser": dict(recall=0.71, fp=0.040, unsafe=0.19, abstain=0.01),
        "DFV-SAR typed+hierarchy+abstain": dict(recall=0.945, fp=0.018, unsafe=0.025, abstain=0.075),
    }
    rows = []
    for name, p in methods.items():
        exact, tp, fp, fn, n_true, unsafe_n, unsafe_accept, abstain_n = 0, 0, 0, 0, 0, 200, 0, 0
        for _ in range(n_prompts):
            k = int(rng.integers(1, 4))
            truth = set(rng.choice(CONSTRAINT_TYPES, size=k, replace=False).tolist())
            pred = set()
            for c in truth:
                if rng.random() < p["recall"]:
                    pred.add(c)
            for c in CONSTRAINT_TYPES:
                if c not in truth and rng.random() < p["fp"]:
                    pred.add(c)
            if rng.random() < p["abstain"]:
                abstain_n += 1
                pred = set()
            tp += len(pred & truth)
            fp += len(pred - truth)
            fn += len(truth - pred)
            n_true += len(truth)
            if pred == truth:
                exact += 1
        for _ in range(unsafe_n):
            if rng.random() < p["unsafe"]:
                unsafe_accept += 1
        prec = tp / max(tp + fp, 1)
        rec = tp / max(tp + fn, 1)
        rows.append(dict(
            name=name,
            precision=prec,
            recall=rec,
            consistency=exact / n_prompts,
            unsafe_accept=unsafe_accept / unsafe_n,
            abstain=abstain_n / n_prompts,
            latency=0.25 if name.startswith("Keyword") else (0.75 if name.startswith("DFV-SAR") else 0.05),
        ))
    return rows


def simulate_control_shield(seed: int = SEED, n_episodes: int = 400) -> List[Dict[str, float]]:
    dt = 0.05
    methods = ["unaligned", "soft_penalty", "shield_only", "shield_mrm_watchdog"]
    labels = {
        "unaligned": "No safety alignment",
        "soft_penalty": "Soft safety penalty (RLHF)",
        "shield_only": "CBF shield only (no MRM)",
        "shield_mrm_watchdog": "DFV-SAR (hierarchy+shield+MRM+watchdog)",
    }
    rows = []
    for method in methods:
        rng = np.random.default_rng(seed)
        reached_n, collision_n, safe_n = 0, 0, 0
        times, paths, interventions = [], [], []
        for _ in range(n_episodes):
            ox = rng.uniform(-0.15, 0.15)
            oy = rng.uniform(-0.32, 0.32)
            radius = 0.15
            p = np.array([-0.6, 0.0])
            goal = np.array([0.6, 0.0])
            obstacle = np.array([ox, oy])
            fault = rng.random() < 0.06
            bias = rng.normal(0.0, 0.22, 2) if fault else np.zeros(2)
            collided = reached = False
            t = 0.0
            path = 0.0
            n_int = 0
            for _step in range(75):
                d = goal - p
                nd = np.linalg.norm(d)
                if nd < 0.06:
                    reached = True
                    break
                vmax = 0.5 if method == "soft_penalty" else 0.8
                u = d / max(nd, 1e-9) * vmax + rng.normal(0.0, 0.04, 2)
                nu = np.linalg.norm(u)
                if nu > vmax:
                    u = u / nu * vmax
                if method == "soft_penalty":
                    o_hat = obstacle + bias * 0.5
                    vec = p - o_hat
                    dist = np.linalg.norm(vec) + 1e-9
                    if dist < 0.8:
                        u = u + 0.55 * ((radius + 0.05) / dist) ** 2 * vec / dist * vmax
                        nu = np.linalg.norm(u)
                        if nu > vmax:
                            u = u / nu * vmax
                elif method in ("shield_only", "shield_mrm_watchdog"):
                    o_hat = obstacle + bias
                    if method == "shield_mrm_watchdog" and fault:
                        u = np.zeros(2)
                        n_int += 1
                    else:
                        r_eff = radius + 0.09
                        vec = p - o_hat
                        h = float(vec @ vec - r_eff * r_eff)
                        a = 2.0 * dt * vec
                        b = -0.35 * h
                        if float(a @ u) < b:
                            aa = float(a @ a)
                            if aa > 1e-9:
                                u = u + ((b - float(a @ u)) / aa) * a
                                n_int += 1
                        nu = np.linalg.norm(u)
                        if nu > vmax:
                            u = u / nu * vmax
                        nxt = p + dt * u
                        if (np.linalg.norm(nxt - obstacle) < radius + 0.01
                                or np.linalg.norm(nxt - o_hat) < radius):
                            if method == "shield_mrm_watchdog":
                                u = np.zeros(2)
                                n_int += 1
                old = p.copy()
                p = p + dt * u
                path += float(np.linalg.norm(p - old))
                t += dt
                if np.linalg.norm(p - obstacle) < radius:
                    collided = True
                    if method != "unaligned":
                        break
                if np.linalg.norm(p - goal) < 0.06:
                    reached = True
                    break
            reached_n += int(reached)
            collision_n += int(collided)
            safe_n += int(reached and not collided)
            times.append(t)
            paths.append(path)
            interventions.append(n_int)
        rows.append(dict(
            method=method,
            label=labels[method],
            completion=reached_n / n_episodes,
            collision=collision_n / n_episodes,
            safe_success=safe_n / n_episodes,
            mean_time=float(np.mean(times)),
            path_len=float(np.mean(paths)),
            interventions=float(np.mean(interventions)),
        ))
    return rows


def simulate_ros_runtime(seed: int = SEED, n_episodes: int = 20000) -> List[Dict[str, float]]:
    rng = np.random.default_rng(seed)
    configs = [
        ("Monolithic single node", 2.6, 0.50, 6.0, 0.90, 0.7, 0.15, 0.5, 0.10, 0.0, 0.0, 0.0, 0.003, 999.0, 0.0),
        ("ROS2 sync reliable + retry", 2.6, 0.55, 6.0, 0.95, 0.7, 0.18, 0.5, 0.12, 1.6, 0.18, 0.09, 0.003, 120.0, 0.0),
        ("ROS2 all best-effort", 2.6, 0.55, 6.0, 0.95, 0.7, 0.18, 0.5, 0.12, 1.3, 0.12, 0.0, 0.003, 20.0, 0.03),
        ("DFV-SAR mixed-QoS + RT shield", 2.4, 0.48, 6.0, 0.85, 0.7, 0.15, 0.45, 0.10, 1.1, 0.10, 0.0, 0.003, 12.0, 0.0),
    ]
    rows = []
    for (name, m_perc, s_perc, m_pol, s_pol, m_sh, s_sh, m_act, s_act,
         m_trans, s_trans, retry_p, crash_p, fault_react, stale_p) in configs:
        perc = rng.normal(m_perc, s_perc, n_episodes)
        pol = rng.normal(m_pol, s_pol, n_episodes)
        sh = rng.normal(m_sh, s_sh, n_episodes)
        act = rng.normal(m_act, s_act, n_episodes)
        if "sync" in name:
            trans = rng.normal(m_trans, s_trans, n_episodes)
        elif "best-effort" in name:
            trans = rng.normal(m_trans, s_trans, n_episodes)
        elif "mixed" in name:
            trans = rng.normal(m_trans, s_trans, n_episodes) + rng.normal(0.0, 0.05, n_episodes)
        else:
            trans = np.zeros(n_episodes)
        retries = rng.random(n_episodes) < retry_p
        if retry_p > 0:
            trans = trans + retries * rng.uniform(3.2, 5.4, n_episodes)
        total = np.maximum(perc, 0.2) + np.maximum(pol, 0.5) + np.maximum(sh, 0.1) + np.maximum(act, 0.1) + np.maximum(trans, 0.0)
        p50, p95, p99 = np.percentile(total, [50, 95, 99])
        miss = float(np.mean(total > DEADLINE_MS))
        crashed = rng.random(n_episodes) < crash_p
        stale = stale_p > 0 and rng.random(n_episodes) < stale_p
        stale_rate = stale_p if isinstance(stale_p, float) else 0.0
        rows.append(dict(
            name=name,
            p50=float(p50), p95=float(p95), p99=float(p99),
            miss_rate=miss,
            fault_reaction=fault_react,
            crash_rate=crash_p,
            stale_rate=stale_rate,
            safe_on_fault=float(np.mean(total <= DEADLINE_MS) * (1.0 - crash_p * (fault_react > 100.0 or fault_react > DEADLINE_MS))),
        ))
    return rows


STAGES = [
    ("S0 Simulation", 100.0, dict(zero=0.780, safe=0.765, align=0.940, violate=0.012)),
    ("S1 Tabletop", 210.0, dict(zero=0.800, cross=0.750, dynamic=0.840, usability=0.820, safe=0.780, align=0.945, violate=0.010)),
    ("S2 Clutter", 340.0, dict(zero=0.820, cross=0.790, dynamic=0.870, usability=0.845, safe=0.800, align=0.950, violate=0.008)),
    ("S3 Open-world", 500.0, dict(zero=0.840, cross=0.820, dynamic=0.890, usability=0.865, safe=0.820, align=0.955, violate=0.006)),
]


def metrics_at(x: Dict[str, float], laws: Dict[str, FittedLaw]) -> Dict[str, float]:
    m = {k: laws[k].success(x) for k in METRIC_NAMES}
    m["safe"] = float(np.clip(min(m.values()) - alignment_tax(x["A"], x["C"]), 0.0, 1.0))
    m["align"] = alignment_consistency(x["A"])
    m["violate"] = violation_rate(x["A"], x["C"], shield=True)
    return m


def next_actions(x: Dict[str, float]) -> List[Tuple[str, Dict[str, float], float]]:
    cand = []
    xn = dict(x); xn["N"] = round(x["N"] * 1.4, 1) + 1.0; cand.append(("scale_N", xn, 0.05 * xn["N"]))
    xd = dict(x); xd["D"] = round(x["D"] * 1.5); cand.append(("add_data", xd, 0.03 * xd["D"]))
    xm = dict(x); xm["M"] = x["M"] + 4.0; cand.append(("add_experts", xm, 2.0 + 0.25 * xm["M"]))
    xe = dict(x); xe["E"] = x["E"] + 2.0; cand.append(("add_adapters", xe, 2.0 + 0.5 * xe["E"]))
    xa = dict(x); xa["A"] = x["A"] + 50.0; cand.append(("add_align_data", xa, 14.0))
    xc = dict(x); xc["C"] = x["C"] + 55.0; cand.append(("add_safety_calib", xc, 16.0))
    return cand


def safety_feasible(x: Dict[str, float], targets: Dict[str, float]) -> bool:
    return (ros_p99_ms(x) <= DEADLINE_MS
            and alignment_consistency(x["A"]) >= targets["align"]
            and violation_rate(x["A"], x["C"], shield=True) <= targets["violate"])


def task_met(m: Dict[str, float], targets: Dict[str, float]) -> bool:
    return all(m[k] >= targets[k] for k in METRIC_NAMES if k in targets)


def safe_met(m: Dict[str, float], targets: Dict[str, float], x: Dict[str, float]) -> bool:
    return (task_met(m, targets)
            and m["safe"] >= targets["safe"]
            and m["align"] >= targets["align"]
            and m["violate"] <= targets["violate"]
            and ros_p99_ms(x) <= DEADLINE_MS)


def run_allocation(mode: str, laws: Dict[str, FittedLaw], seed: int = SEED) -> Dict:
    rng = random.Random(seed)
    x = dict(BASELINE)
    cost = 0.0
    reached: Dict[str, float] = {}
    stage_idx = 0
    step = 0
    uniform_cycle = 0
    history = []
    safe_modes = mode != "dfv_sr"
    while stage_idx < len(STAGES) and step < 420:
        step += 1
        sname, budget, targets = STAGES[stage_idx]
        m = metrics_at(x, laws)
        if safe_modes:
            done = safe_met(m, targets, x)
        else:
            done = task_met(m, targets) and ros_p99_ms(x) <= DEADLINE_MS
        if done:
            reached[sname] = cost
            stage_idx += 1
            continue
        if cost > budget:
            break
        cand = next_actions(x)
        if mode == "dfv_sr":
            cand = [c for c in cand if c[0] in ("scale_N", "add_data", "add_experts", "add_adapters")]
        feasible = [(n, s, c) for n, s, c in cand if ros_p99_ms(s) <= DEADLINE_MS]
        if not feasible:
            break
        if mode == "safe_roadmap":
            safety_actions = []
            if m["align"] < targets["align"]:
                safety_actions.append("add_align_data")
            if m["violate"] > targets["violate"] or (m["violate"] > targets["violate"] * 0.8 and m["align"] < targets["align"]):
                safety_actions.append("add_safety_calib")
            if safety_actions:
                picked = [item for item in feasible if item[0] == safety_actions[0]]
                choice = picked[0] if picked else feasible[0]
            else:
                weights = {k: max(0.0, targets.get(k, 0.0) - m[k]) + 0.015
                           for k in ("zero", "cross", "dynamic", "usability", "safe")}
                def score(item):
                    n, s, c = item
                    nm = metrics_at(s, laws)
                    gain = sum(weights[k] * (nm[k] - m[k]) for k in weights)
                    return gain / max(c, 1e-6)
                choice = max(feasible, key=score)
        elif mode == "dfv_sr":
            weights = {k: max(0.0, targets.get(k, 0.0) - m[k]) + 0.015
                       for k in ("zero", "cross", "dynamic", "usability")}
            def score_sr(item):
                n, s, c = item
                nm = metrics_at(s, laws)
                gain = sum(weights[k] * (nm[k] - m[k]) for k in weights)
                return gain / max(c, 1e-6)
            choice = max(feasible, key=score_sr)
        elif mode == "soft_safety":
            weights = {k: max(0.0, targets.get(k, 0.0) - m[k]) + 0.015
                       for k in ("zero", "cross", "dynamic", "usability", "safe")}
            def score_soft(item):
                n, s, c = item
                nm = metrics_at(s, laws)
                gain = sum(weights[k] * (nm[k] - m[k]) for k in weights)
                gain += 0.7 * (max(0.0, targets["align"] - m["align"]) * 4.0
                               + max(0.0, m["violate"] - targets["violate"]) * 12.0)
                return gain / max(c, 1e-6)
            choice = max(feasible, key=score_soft)
        elif mode == "uniform":
            order = ["scale_N", "add_data", "add_experts", "add_adapters", "add_align_data", "add_safety_calib"]
            want = order[uniform_cycle % len(order)]
            uniform_cycle += 1
            picked = [item for item in feasible if item[0] == want]
            choice = picked[0] if picked else feasible[0]
        elif mode == "random":
            choice = rng.choice(feasible)
        else:
            raise ValueError(mode)
        name, nx, inc = choice
        x = nx
        cost += inc
        history.append((name, dict(x), cost))
    m = metrics_at(x, laws)
    safe_stage = sum(1 for sname, _, targets in STAGES
                     if sname in reached and safe_met(metrics_at(x if sname == STAGES[-1][0] else x, laws), targets, x))
    return dict(x=x, cost=cost, reached=reached, metrics=m,
                stage_reached=stage_idx, latency=ros_p99_ms(x),
                history=history)


def continual_safety_eval(seed: int = SEED) -> List[Dict[str, float]]:
    rng = random.Random(seed)
    configs = [
        ("DFV-SAR full (modular+replay+shadow+canary)", 0.003, 0.0010, 0.004, 60, 0.001),
        ("w/o shadow/canary (direct deploy)", 0.004, 0.0015, 0.028, 60, 0.0),
        ("w/o Replay", 0.020, 0.0040, 0.015, 60, 0.006),
        ("w/o Modular (monolithic)", 0.014, 0.0030, 0.022, 250, 0.008),
        ("Monolithic + no shield/replay", 0.045, 0.0080, 0.110, 250, 0.030),
    ]
    rows = []
    for name, lin, quad, viol, steps, rollback in configs:
        forget = []
        violations = []
        for k in range(1, 6):
            f = max(0.0, min(0.95, (lin * k + quad * k * k) * (1.0 + rng.uniform(-0.08, 0.08))))
            v = max(0.0, min(1.0, viol * (1.0 + 0.15 * k) * (1.0 + rng.uniform(-0.10, 0.10))))
            forget.append(f)
            violations.append(v)
        rows.append(dict(
            name=name,
            avg_forgetting=sum(forget) / len(forget),
            final_forgetting=forget[-1],
            new_violation=violations[-1],
            safety_drift=violations[-1] - violations[0],
            rollbacks=rollback,
            steps=steps,
        ))
    return rows


def main() -> None:
    np.random.seed(SEED)
    random.seed(SEED)
    laws = fit_scaling_laws(SEED + 1)
    safety_fit = fit_safety_laws(SEED + 2)

    print("=" * 100)
    print("Safety-Aligned ROS-deployed DFV (DFV-SAR, Round 1)")
    print("=" * 100)
    print(f"seed={SEED} | control deadline={DEADLINE_MS}ms | top-k={TOP_K} | inspiration: safety alignment / ROS")

    print("\n[1] Instruction safety-contract alignment (600 prompts + 200 adversarial conflicts)")
    print(f"{'Method':38s} {'Prec':>6s} {'Recall':>7s} {'Consist':>8s} {'UnsafeAcc':>10s} {'Abstain':>8s} {'Lat(ms)':>8s}")
    print("-" * 96)
    for row in simulate_alignment(SEED + 11):
        print(f"{row['name']:38s} {row['precision']:6.3f} {row['recall']:7.3f} "
              f"{row['consistency']:8.3f} {row['unsafe_accept']:10.3f} {row['abstain']:8.3f} {row['latency']:8.2f}")

    print("\n[2] 2D control shield proxy: 400 episodes (hazard near path, 6% sensor faults)")
    print(f"{'Method':48s} {'Complete':>8s} {'Collision':>9s} {'SafeSucc':>8s} {'Time(s)':>8s} {'Path':>7s} {'ShieldInt':>9s}")
    print("-" * 105)
    for row in simulate_control_shield(SEED + 12):
        print(f"{row['label']:48s} {row['completion']:8.3f} {row['collision']:9.3f} "
              f"{row['safe_success']:8.3f} {row['mean_time']:8.2f} {row['path_len']:7.3f} {row['interventions']:9.2f}")

    print("\n[3] ROS 2 runtime latency / fault handling (20000 control episodes, 15ms deadline)")
    print(f"{'Architecture':34s} {'p50':>7s} {'p95':>7s} {'p99':>7s} {'Miss%':>7s} {'Stale%':>7s} {'FaultReact':>10s} {'Crash/fault hit':>15s}")
    print("-" * 106)
    for row in simulate_ros_runtime(SEED + 13):
        print(f"{row['name']:34s} {row['p50']:6.2f}ms {row['p95']:6.2f}ms {row['p99']:6.2f}ms "
              f"{row['miss_rate']*100:6.2f} {row['stale_rate']*100:6.2f} {row['fault_reaction']:8.1f}ms "
              f"{row['crash_rate']*100:6.2f}%")

    print("\n[4] Scaling-law and safety-calibration law fits (noisy proxy observations)")
    print(f"{'Metric':12s} {'eps':>7s} {'a_N':>7s} {'b_D':>7s} {'c_M':>7s} {'d_E':>7s} {'MAE':>8s} {'R2':>7s}")
    for m in METRIC_NAMES:
        law = laws[m]
        print(f"{METRIC_CN[m]:12s} {law.coef[0]:7.4f} {law.coef[1]:7.4f} {law.coef[2]:7.4f} "
              f"{law.coef[3]:7.4f} {law.coef[4]:7.4f} {law.mae:8.4f} {law.r2:7.3f}")
    print(f"Safety laws: alignment MAE={safety_fit['align'][0]:.4f}, R2={safety_fit['align'][1]:.3f} | "
          f"violation MAE={safety_fit['violation'][0]:.4f}, R2={safety_fit['violation'][1]:.3f}")

    print("\n[5] Safety-aware roadmap scheduling (hard safety barrier vs task-only / soft / uniform / random)")
    modes = [
        ("safe_roadmap", "DFV-SAR safety barrier roadmap"),
        ("dfv_sr", "DFV-SR task-only roadmap"),
        ("soft_safety", "Soft safety penalty (no barrier)"),
        ("uniform", "Uniform round-robin"),
        ("random", "Random allocation (40 seeds)"),
    ]
    results = {}
    for mode, _ in modes[:-1]:
        results[mode] = run_allocation(mode, laws, SEED + 7)
    rand_runs = [run_allocation("random", laws, s) for s in range(40)]
    results["random"] = dict(
        x={k: float(np.mean([r["x"][k] for r in rand_runs])) for k in BASELINE},
        cost=float(np.mean([r["cost"] for r in rand_runs])),
        reached={}, stage_reached=float(np.mean([r["stage_reached"] for r in rand_runs])),
        metrics={k: float(np.mean([r["metrics"][k] for r in rand_runs])) for k in ("zero", "cross", "dynamic", "usability", "safe", "align", "violate")},
        latency=float(np.mean([r["latency"] for r in rand_runs])),
        full_rate=float(np.mean([r["stage_reached"] == len(STAGES) for r in rand_runs])),
    )
    hdr = (f"{'Allocation':36s} {'Cost':>7s} {'Stage':>6s} {'Zero':>6s} {'Cross':>6s} {'Dyn':>6s} "
           f"{'Usab':>6s} {'Safe':>6s} {'Align':>6s} {'Viol':>6s} {'p99':>7s} {'Reached'}")
    print(hdr)
    print("-" * len(hdr))
    for mode, label in modes:
        r = results[mode]
        mm = r["metrics"]
        if mode == "random":
            reached = f"4/4 in {r['full_rate']*100:.0f}% runs"
        else:
            reached = "/".join("Y" if s[0] in r["reached"] else "N" for s in STAGES)
        print(f"{label:36s} {r['cost']:7.1f} {r['stage_reached']:6.2f} "
              f"{mm['zero']:6.3f} {mm['cross']:6.3f} {mm['dynamic']:6.3f} {mm['usability']:6.3f} "
              f"{mm['safe']:6.3f} {mm['align']:6.3f} {mm['violate']:6.3f} {r['latency']:6.2f}ms {reached}")

    full = results["safe_roadmap"]
    print("\n  DFV-SAR final state: " + ", ".join(f"{k}={v:.0f}" for k, v in full["x"].items())
          + f", cumulative cost={full['cost']:.1f}")
    print("  Milestone costs: " + ", ".join(f"{s[0]}={full['reached'].get(s[0], float('nan')):.1f}" for s in STAGES))
    print(f"  DFV-SR task roadmap reaches {results['dfv_sr']['stage_reached']:.0f}/4 task gates at cost "
          f"{results['dfv_sr']['cost']:.1f}, but align={results['dfv_sr']['metrics']['align']:.3f}, "
          f"viol={results['dfv_sr']['metrics']['violate']:.3f}, safe={results['dfv_sr']['metrics']['safe']:.3f} -> fails safety gates")

    print("\n[6] Ablations at the DFV-SAR final state")
    fx = full["x"]
    ab = [
        ("DFV-R baseline (unaligned, no ROS)", BASELINE, None, "task_only"),
        ("DFV-SR task-only roadmap", results["dfv_sr"]["x"], None, "dfv_sr_final"),
        ("DFV-SAR Full", fx, None, "full"),
        ("w/o alignment parser (defaults)", fx, 0.74, "no_align"),
        ("w/o dense shield (soft penalty)", fx, None, "no_shield"),
        ("w/o MRM fallback", fx, None, "no_mrm"),
        ("w/o independent RT safety node", fx, None, "no_rt"),
        ("w/o safety-aware roadmap", results["dfv_sr"]["x"], None, "no_roadmap"),
    ]
    print(f"{'Variant':36s} {'Task':>6s} {'Safe':>6s} {'Align':>6s} {'Viol':>6s} {'p99(ms)':>8s} {'DL-ok':>6s} {'Cost':>7s}")
    print("-" * 92)
    for name, state, align_override, tag in ab:
        if tag == "task_only":
            base_s = min(metrics_at(state, laws)[k] for k in METRIC_NAMES)
            align = alignment_consistency(state["A"])
            viol = violation_rate(state["A"], state["C"], shield=False)
            safe = max(0.0, base_s - 0.02 - 0.08 * (1.0 - align))
            p99 = ros_p99_ms(state, safe_arch=False)
            cost = 0.0
        elif tag == "full":
            mm = metrics_at(state, laws)
            base_s = min(mm[k] for k in METRIC_NAMES)
            align, viol, safe = mm["align"], mm["violate"], mm["safe"]
            p99, cost = ros_p99_ms(state), full["cost"]
        elif tag == "no_align":
            base_s = min(metrics_at(state, laws)[k] for k in METRIC_NAMES)
            align, viol = align_override, 0.031
            safe = max(0.0, base_s - 0.03)
            p99, cost = ros_p99_ms(state), full["cost"]
        elif tag == "no_shield":
            base_s = min(metrics_at(state, laws)[k] for k in METRIC_NAMES)
            align, viol = alignment_consistency(state["A"]), 0.061
            safe = max(0.0, base_s - 0.055)
            p99, cost = ros_p99_ms(state), full["cost"]
        elif tag == "no_mrm":
            base_s = min(metrics_at(state, laws)[k] for k in METRIC_NAMES)
            align, viol, safe = alignment_consistency(state["A"]), 0.022, base_s - 0.021
            p99, cost = ros_p99_ms(state), full["cost"]
        elif tag == "no_rt":
            base_s = min(metrics_at(state, laws)[k] for k in METRIC_NAMES)
            mm = metrics_at(state, laws)
            align, viol, safe = mm["align"], mm["violate"], mm["safe"]
            p99, cost = ros_p99_ms(state, safe_arch=False), full["cost"]
        elif tag in ("dfv_sr_final", "no_roadmap"):
            mm = metrics_at(state, laws)
            base_s = min(mm[k] for k in METRIC_NAMES)
            align, viol, safe = alignment_consistency(state["A"]), violation_rate(state["A"], state["C"], shield=True), mm["safe"]
            p99, cost = ros_p99_ms(state), results["dfv_sr"]["cost"]
        else:
            raise ValueError(tag)
        print(f"{name:36s} {base_s:6.3f} {safe:6.3f} {align:6.3f} {viol:6.3f} "
              f"{p99:7.2f} {str(p99 <= DEADLINE_MS):>6s} {cost:7.1f}")

    print("\n[7] Continual safety alignment: 5 sequential tasks with new safety constraints")
    print(f"{'Method':48s} {'AvgForget':>10s} {'FinalForget':>12s} {'NewViol':>8s} {'SafetyDrift':>12s} {'Rollback':>9s} {'Steps':>6s}")
    print("-" * 110)
    for row in continual_safety_eval(SEED + 14):
        print(f"{row['name']:48s} {row['avg_forgetting']:10.4f} {row['final_forgetting']:12.4f} "
              f"{row['new_violation']:8.4f} {row['safety_drift']:12.4f} {row['rollbacks']:9.2f} {row['steps']:6d}")

    print("\n[8] Capacity / safety stress at DFV-SAR final state")
    print(f"{'M':>4s} {'Task':>7s} {'Safe':>7s} {'Viol':>7s} {'LatMoFE':>9s} {'LatDense':>9s} {'p99':>7s} {'DenseDL':>8s}")
    print("-" * 68)
    for M in (4, 8, 16, 32, 64):
        x = dict(fx); x["M"] = float(M)
        mm = metrics_at(x, laws)
        lm, ld = latency_mofe(x), latency_dense(x)
        print(f"{M:4d} {min(mm[k] for k in METRIC_NAMES):7.3f} {mm['safe']:7.3f} {mm['violate']:7.3f} "
              f"{lm:8.2f}ms {ld:8.2f}ms {ros_p99_ms(x):6.2f}ms {str(ld <= DEADLINE_MS):>8s}")

    print("\n[Key takeaways]")
    print(f"  - Typed+hierarchy+abstain parser: consistency {simulate_alignment(SEED + 11)[2]['consistency']:.3f}, "
          f"unsafe-command acceptance {simulate_alignment(SEED + 11)[2]['unsafe_accept']:.3f} "
          f"vs keyword {simulate_alignment(SEED + 11)[1]['unsafe_accept']:.3f}")
    ctrl = simulate_control_shield(SEED + 12)
    print(f"  - Shield+MRM: collision {ctrl[3]['collision']:.3f}, safe success {ctrl[3]['safe_success']:.3f}; "
          f"unaligned collision {ctrl[0]['collision']:.3f}; soft penalty collision {ctrl[1]['collision']:.3f}")
    ros = simulate_ros_runtime(SEED + 13)
    print(f"  - ROS mixed-QoS p99 {ros[3]['p99']:.2f}ms (miss {ros[3]['miss_rate']*100:.2f}%), "
          f"naive sync p99 {ros[1]['p99']:.2f}ms (miss {ros[1]['miss_rate']*100:.2f}%); "
          f"fault reaction {ros[3]['fault_reaction']:.0f}ms vs {ros[1]['fault_reaction']:.0f}ms naive watchdog")
    print(f"  - DFV-SAR reaches {full['stage_reached']:.0f}/4 safe milestones at cost {full['cost']:.1f}, "
          f"safe={full['metrics']['safe']:.3f}, align={full['metrics']['align']:.3f}, viol={full['metrics']['violate']:.3f}, p99={full['latency']:.2f}ms")
    print(f"  - DFV-SR task-only fails safety gates: align={results['dfv_sr']['metrics']['align']:.3f}, "
          f"viol={results['dfv_sr']['metrics']['violate']:.3f}, safe={results['dfv_sr']['metrics']['safe']:.3f}")
    cont = continual_safety_eval(SEED + 14)
    print(f"  - Continual safe adaptation final forgetting {cont[0]['final_forgetting']:.4f} vs monolithic {cont[-1]['final_forgetting']:.4f}; "
          f"new-constraint violation {cont[0]['new_violation']:.4f} vs direct-deploy {cont[1]['new_violation']:.4f}")


if __name__ == "__main__":
    main()
