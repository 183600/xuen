#!/usr/bin/env python3
"""DFV-PI (Round 1): Pose-Grounded Interaction-Aware DFV.

承接 DFV-SR（可扩展技术路线图 + 稀疏 MoFE/本体适配器），引入灵感词
「位姿估计」与「交互设计」：

1. pose/interaction proxy : 遮挡下 SE(3) 位姿误差、主动视角/融合收益、任务相关不确定性
2. interaction proxy      : 可读性/可预测性/反馈/信任校准/共享自治/干预与有害干预
3. coupled outcome        : 位姿-交互耦合的任务成功率、安全违规与风险门控
4. roadmap_metrics        : 扩展路线图状态 (N,D,M,E,V,I)，联合分配感知/交互资源
5. scaling_fit            : 位姿误差/可读性/信任的幂律缩放律拟合
6. continual_adaptation   : 交互纠正作为弱标签的持续校准与遗忘代理

运行:
  PYTHONPATH=.pylibs python3 pose_interaction_dfv_r1.py
"""
from __future__ import annotations

import random
from typing import Dict, List, Tuple
import numpy as np

SEED = 20261230
N_EP = 4000
DEADLINE_MS = 15.0
EXPONENTS = dict(alpha=0.34, beta=0.28, gamma=0.45, delta=0.52)
METRIC_NAMES = ("zero", "cross", "dynamic", "usability")
TRUE_PARAMS = {
    "zero":      dict(eps=0.030, a=0.32, b=0.30, c=0.12, d=0.07),
    "cross":     dict(eps=0.020, a=0.22, b=0.26, c=0.16, d=0.23),
    "dynamic":   dict(eps=0.020, a=0.12, b=0.22, c=0.08, d=0.10),
    "usability": dict(eps=0.020, a=0.10, b=0.25, c=0.15, d=0.12),
}

SCENARIOS = [
    dict(name="Tabletop",    weight=0.30, occ_lo=0.05, occ_hi=0.35, clut=0.25, hum=0.15, dyn=0.10),
    dict(name="Clutter",     weight=0.25, occ_lo=0.30, occ_hi=0.70, clut=0.75, hum=0.20, dyn=0.35),
    dict(name="Dynamic",     weight=0.25, occ_lo=0.25, occ_hi=0.65, clut=0.55, hum=0.35, dyn=0.85),
    dict(name="Collaborate", weight=0.20, occ_lo=0.20, occ_hi=0.60, clut=0.45, hum=0.85, dyn=0.40),
]

# Method specifications (proxy simulator parameters, not hardware measurements).
METHODS: Dict[str, dict] = {
    "DFV-SR (prev baseline)": dict(
        t0=0.010, occ_t=0.020, clut_t=0.006, r0=2.5, occ_r=5.0, clut_r=1.5,
        active=0.0, fusion=0.0, adapter_gain=0.0,
        fb=0.45, leg_base=0.50, leg_shape=0.0, pred_base=0.50, pred_cons=0.0,
        trust_base=0.50, trust_calib=0.0, arb=0.25,
        gate=0.0, policy=0.00, shared=0.0),
    "Pose-only (w/o Interaction)": dict(
        t0=0.010, occ_t=0.020, clut_t=0.006, r0=2.5, occ_r=5.0, clut_r=1.5,
        active=1.0, fusion=1.0, adapter_gain=1.0,
        fb=0.40, leg_base=0.50, leg_shape=0.0, pred_base=0.50, pred_cons=0.0,
        trust_base=0.50, trust_calib=0.0, arb=0.18,
        gate=0.0, policy=0.00, shared=0.0),
    "Interaction-only (w/o Pose)": dict(
        t0=0.010, occ_t=0.020, clut_t=0.006, r0=2.5, occ_r=5.0, clut_r=1.5,
        active=0.0, fusion=0.0, adapter_gain=0.0,
        fb=0.90, leg_base=0.50, leg_shape=1.0, pred_base=0.52, pred_cons=1.0,
        trust_base=0.55, trust_calib=1.0, arb=0.85,
        gate=1.0, policy=0.00, shared=1.0),
    "DFV-PI Full (ours)": dict(
        t0=0.010, occ_t=0.020, clut_t=0.006, r0=2.5, occ_r=5.0, clut_r=1.5,
        active=1.0, fusion=1.0, adapter_gain=1.0,
        fb=0.90, leg_base=0.50, leg_shape=1.0, pred_base=0.52, pred_cons=1.0,
        trust_base=0.55, trust_calib=1.0, arb=0.90,
        gate=1.0, policy=0.015, shared=1.0),
    "DFV-PI w/o Active View": dict(
        t0=0.010, occ_t=0.020, clut_t=0.006, r0=2.5, occ_r=5.0, clut_r=1.5,
        active=0.0, fusion=1.0, adapter_gain=1.0,
        fb=0.90, leg_base=0.50, leg_shape=1.0, pred_base=0.52, pred_cons=1.0,
        trust_base=0.55, trust_calib=1.0, arb=0.90,
        gate=1.0, policy=0.015, shared=1.0),
    "DFV-PI w/o Pose Fusion": dict(
        t0=0.010, occ_t=0.020, clut_t=0.006, r0=2.5, occ_r=5.0, clut_r=1.5,
        active=1.0, fusion=0.0, adapter_gain=1.0,
        fb=0.90, leg_base=0.50, leg_shape=1.0, pred_base=0.52, pred_cons=1.0,
        trust_base=0.55, trust_calib=1.0, arb=0.90,
        gate=1.0, policy=0.015, shared=1.0),
    "DFV-PI w/o Legibility": dict(
        t0=0.010, occ_t=0.020, clut_t=0.006, r0=2.5, occ_r=5.0, clut_r=1.5,
        active=1.0, fusion=1.0, adapter_gain=1.0,
        fb=0.90, leg_base=0.50, leg_shape=0.0, pred_base=0.52, pred_cons=1.0,
        trust_base=0.55, trust_calib=1.0, arb=0.90,
        gate=1.0, policy=0.015, shared=1.0),
    "DFV-PI w/o Feedback": dict(
        t0=0.010, occ_t=0.020, clut_t=0.006, r0=2.5, occ_r=5.0, clut_r=1.5,
        active=1.0, fusion=1.0, adapter_gain=1.0,
        fb=0.40, leg_base=0.50, leg_shape=1.0, pred_base=0.52, pred_cons=1.0,
        trust_base=0.55, trust_calib=1.0, arb=0.90,
        gate=1.0, policy=0.015, shared=1.0),
    "DFV-PI w/o Trust Calib": dict(
        t0=0.010, occ_t=0.020, clut_t=0.006, r0=2.5, occ_r=5.0, clut_r=1.5,
        active=1.0, fusion=1.0, adapter_gain=1.0,
        fb=0.90, leg_base=0.50, leg_shape=1.0, pred_base=0.52, pred_cons=1.0,
        trust_base=0.55, trust_calib=0.0, arb=0.90,
        gate=1.0, policy=0.015, shared=1.0),
    "DFV-PI w/o Shared Autonomy": dict(
        t0=0.010, occ_t=0.020, clut_t=0.006, r0=2.5, occ_r=5.0, clut_r=1.5,
        active=1.0, fusion=1.0, adapter_gain=1.0,
        fb=0.90, leg_base=0.50, leg_shape=1.0, pred_base=0.52, pred_cons=1.0,
        trust_base=0.55, trust_calib=1.0, arb=0.35,
        gate=1.0, policy=0.015, shared=0.0),
    "DFV-PI w/o Risk Gate": dict(
        t0=0.010, occ_t=0.020, clut_t=0.006, r0=2.5, occ_r=5.0, clut_r=1.5,
        active=1.0, fusion=1.0, adapter_gain=1.0,
        fb=0.90, leg_base=0.50, leg_shape=1.0, pred_base=0.52, pred_cons=1.0,
        trust_base=0.55, trust_calib=1.0, arb=0.90,
        gate=0.0, policy=0.015, shared=1.0),
}


def sigmoid(x: float) -> float:
    return float(1.0 / (1.0 + np.exp(-x)))


def sample_episodes(seed: int, n: int = N_EP) -> List[dict]:
    rng = np.random.default_rng(seed)
    weights = np.array([s["weight"] for s in SCENARIOS], dtype=float)
    weights /= weights.sum()
    eps = []
    for _ in range(n):
        sc = SCENARIOS[int(rng.choice(len(SCENARIOS), p=weights))]
        occ = float(rng.uniform(sc["occ_lo"], sc["occ_hi"]))
        clutter = float(np.clip(sc["clut"] + rng.normal(0.0, 0.10), 0.0, 1.0))
        human = float(np.clip(sc["hum"] + rng.normal(0.0, 0.12), 0.0, 1.0))
        dyn = float(np.clip(sc["dyn"] + rng.normal(0.0, 0.12), 0.0, 1.0))
        eps.append(dict(
            scenario=sc["name"], occ=occ, clutter=clutter, human=human,
            dynamic=dyn, morphology=int(rng.integers(0, 5)),
            n_t=float(rng.normal()), n_r=float(rng.normal())))
    return eps


def simulate_method(name: str, spec: dict, eps: List[dict], seed: int) -> dict:
    rng = np.random.default_rng(seed + sum(ord(c) for c in name))
    pose_t, pose_r, pose_ok_l, unc_l = [], [], [], []
    leg_l, pred_l, trust_l, inter_l, fb_l = [], [], [], [], []
    intervene_l, harmful_l, helpful_l, turn_l = [], [], [], []
    success_l, violation_l, safety_l, risk_l = [], [], [], []
    per_scenario: Dict[str, List[float]] = {}
    per_occ_bins: Dict[int, List[tuple]] = {i: [] for i in range(4)}

    for ep in eps:
        occ, clutter, human, dyn = ep["occ"], ep["clutter"], ep["human"], ep["dynamic"]
        occ_eff = occ if spec["active"] < 0.5 else occ * (1.0 - 0.35 * spec["active"])
        et = (spec["t0"] + spec["occ_t"] * occ_eff + spec["clut_t"] * clutter
              + 0.0012 * ep["n_t"]
              - spec["active"] * (0.005 + 0.008 * occ_eff)
              - spec["fusion"] * 0.003
              - spec["adapter_gain"] * 0.001)
        er = (spec["r0"] + spec["occ_r"] * occ_eff + spec["clut_r"] * clutter
              + 0.35 * ep["n_r"]
              - spec["active"] * (1.2 + 1.5 * occ_eff)
              - spec["fusion"] * 0.6
              - spec["adapter_gain"] * 0.3)
        et = max(0.002, float(et))
        er = max(0.3, float(er))
        pose_ok = float(np.exp(-(et / 0.040) ** 2 - (er / 8.0) ** 2))
        unc = float(np.clip(0.08 + 0.55 * occ + 0.18 * clutter
                            - 0.22 * spec["active"] - 0.12 * spec["fusion"]
                            - 0.03 * spec["adapter_gain"], 0.03, 1.0))

        fb = float(np.clip(spec["fb"], 0, 1))
        leg = float(np.clip(spec["leg_base"]
                            + 0.34 * spec["leg_shape"] * (0.72 + 0.25 * human)
                            + 0.15 * fb, 0.0, 1.0))
        pred = float(np.clip(spec["pred_base"]
                             + 0.33 * spec["pred_cons"] * (0.85 + 0.1 * human)
                             + 0.10 * fb, 0.0, 1.0))
        trust = float(np.clip(spec["trust_base"]
                              + 0.18 * fb
                              + 0.12 * spec["trust_calib"] * (0.6 + 0.4 * human)
                              - 0.10 * unc, 0.0, 1.0))
        inter_score = (leg + pred + trust) / 3.0

        intervene = sigmoid(1.30 - 2.0 * leg - 0.8 * pred - 1.2 * trust
                            + 0.8 * unc + 0.4 * (1.0 - spec["shared"]))
        harmful = intervene * (1.0 - spec["arb"]) * (0.35 + 0.5 * human)
        helpful = intervene * spec["arb"] * (0.45 + 0.35 * human)
        turn_ms = 180.0 + 250.0 * (1.0 - fb) + 50.0 * human + 80.0 * (1.0 - spec["arb"])

        safety_viol = 0.18 * unc * (0.4 + 0.6 * human) * (1.0 - 0.75 * spec["gate"])
        p_succ = (0.55 + spec["policy"]
                  + 0.24 * pose_ok
                  + 0.15 * inter_score
                  - 0.20 * harmful
                  - 0.45 * safety_viol
                  - 0.03 * dyn
                  - 0.025 * human * (1.0 - 0.6 * spec["shared"])
                  + 0.03 * helpful)
        p_succ = float(np.clip(p_succ, 0.01, 0.985))
        succ = 1.0 if rng.random() < p_succ else 0.0
        viol = 1.0 if rng.random() < safety_viol else 0.0

        pose_t.append(et * 1000.0)
        pose_r.append(er)
        pose_ok_l.append(pose_ok)
        unc_l.append(unc)
        leg_l.append(leg)
        pred_l.append(pred)
        trust_l.append(trust)
        inter_l.append(inter_score)
        fb_l.append(fb)
        intervene_l.append(intervene)
        harmful_l.append(harmful)
        helpful_l.append(helpful)
        turn_l.append(turn_ms)
        success_l.append(succ)
        violation_l.append(viol)
        safety_l.append(1.0 - viol)
        risk_l.append(unc * (1.0 - 0.75 * spec["gate"]))
        per_scenario.setdefault(ep["scenario"], []).append(succ)
        per_occ_bins[min(3, int(occ * 5))].append((et * 1000.0, er, pose_ok, succ))

    def mean(a):
        return float(np.mean(a)) if a else float("nan")

    return dict(
        name=name, pose_t_mm=mean(pose_t), pose_r_deg=mean(pose_r),
        pose_ok=mean(pose_ok_l), unc=mean(unc_l),
        legibility=mean(leg_l), predictability=mean(pred_l), trust=mean(trust_l),
        interaction=mean(inter_l), feedback=mean(fb_l),
        intervention=mean(intervene_l), harmful=mean(harmful_l),
        helpful=mean(helpful_l), turn_ms=mean(turn_l),
        success=mean(success_l), violation=mean(violation_l),
        safety=mean(safety_l), risk=mean(risk_l),
        per_scenario={k: float(np.mean(v)) for k, v in per_scenario.items()},
        occ_bins={k: (np.mean([x[0] for x in v]) if v else float("nan"),
                      np.mean([x[1] for x in v]) if v else float("nan"),
                      np.mean([x[2] for x in v]) if v else float("nan"),
                      np.mean([x[3] for x in v]) if v else float("nan"))
                  for k, v in per_occ_bins.items()},
    )


# ---------------------------------------------------------------------------
# Extended traffic roadmap: state (N,D,M,E,V,I)
# ---------------------------------------------------------------------------
BASELINE = dict(N=128.0, D=128.0, M=12.0, E=4.0, V=1.0, I=1.0)
LATENCY = dict(base=8.5, pose=0.18, active=0.10, interaction=0.22, feedback=0.06)

STAGES = [
    ("S0 Simulation", 60.0, dict(zero=0.780, pose_t=0.028, legibility=0.72, trust=0.70)),
    ("S1 Tabletop", 160.0, dict(zero=0.800, cross=0.750, dynamic=0.840,
                                usability=0.820, pose_t=0.018, legibility=0.78, trust=0.76)),
    ("S2 Clutter", 320.0, dict(zero=0.820, cross=0.790, dynamic=0.870,
                               usability=0.845, pose_t=0.014, legibility=0.82, trust=0.79)),
    ("S3 Open-world", 500.0, dict(zero=0.840, cross=0.820, dynamic=0.890,
                                  usability=0.865, pose_t=0.012, legibility=0.85, trust=0.80)),
]


def feat(x: Dict[str, float]) -> np.ndarray:
    return np.array([1.0, x["N"] ** (-EXPONENTS["alpha"]),
                     x["D"] ** (-EXPONENTS["beta"]),
                     x["M"] ** (-EXPONENTS["gamma"]),
                     x["E"] ** (-EXPONENTS["delta"])])


def true_error(metric: str, x: Dict[str, float]) -> float:
    p = TRUE_PARAMS[metric]
    return (p["eps"] + p["a"] * x["N"] ** (-EXPONENTS["alpha"])
            + p["b"] * x["D"] ** (-EXPONENTS["beta"])
            + p["c"] * x["M"] ** (-EXPONENTS["gamma"])
            + p["d"] * x["E"] ** (-EXPONENTS["delta"]))


def pose_t_error(x: Dict[str, float]) -> float:
    return (0.004 + 0.026 * x["V"] ** (-0.70)
            + 0.012 * x["E"] ** (-0.50) + 0.010 * x["N"] ** (-0.35))


def legibility_value(x: Dict[str, float]) -> float:
    return (0.50 + 0.34 * (1.0 - x["I"] ** (-0.80))
            + 0.08 * (1.0 - x["E"] ** (-0.30)))


def trust_value(x: Dict[str, float]) -> float:
    return (0.50 + 0.30 * (1.0 - x["I"] ** (-0.70))
            + 0.06 * (1.0 - x["E"] ** (-0.30)))


def success_metric(metric: str, x: Dict[str, float]) -> float:
    return float(np.clip(1.0 - true_error(metric, x), 0.0, 1.0))


def latency_value(x: Dict[str, float]) -> float:
    # DFV-SR top-k sparse MoFE latency + pose/interaction head overhead.
    mofe = 7.0 + 0.003 * (x["N"] + 2 * 0.25 * x["N"]) + 0.35 * 2 + 0.10 * x["E"] + 0.01 * x["M"]
    extra = (LATENCY["pose"] + LATENCY["active"] * np.log1p(x["V"])
             + LATENCY["interaction"] * np.log1p(x["I"]) + LATENCY["feedback"] / 0.9)
    return float(mofe + extra)


def roadmap_metrics(x: Dict[str, float]) -> Dict[str, float]:
    return dict(
        zero=success_metric("zero", x), cross=success_metric("cross", x),
        dynamic=success_metric("dynamic", x), usability=success_metric("usability", x),
        pose_t=pose_t_error(x), legibility=legibility_value(x),
        trust=trust_value(x), latency=latency_value(x),
    )


def gate_ok(m: Dict[str, float], targets: Dict[str, float]) -> bool:
    if m["latency"] > DEADLINE_MS:
        return False
    for k, target in targets.items():
        if k in ("pose_t",):
            if m[k] > target:
                return False
        elif m[k] < target:
            return False
    return True


def deficit(m: Dict[str, float], targets: Dict[str, float]) -> float:
    d = 0.0
    for k, target in targets.items():
        if k == "pose_t":
            d += max(0.0, m[k] - target) / 0.010
        else:
            d += max(0.0, target - m[k]) / 0.05
    return d


def next_actions(x: Dict[str, float]) -> List[Tuple[str, Dict[str, float], float]]:
    out = []
    xn = dict(x); xn["N"] = round(x["N"] * 1.4, 1); out.append(("scale_N", xn, 0.05 * xn["N"]))
    xd = dict(x); xd["D"] = round(x["D"] * 1.5); out.append(("add_data", xd, 0.03 * xd["D"]))
    xm = dict(x); xm["M"] = x["M"] + 4.0; out.append(("add_experts", xm, 2.0 + 0.25 * xm["M"]))
    xe = dict(x); xe["E"] = x["E"] + 2.0; out.append(("add_adapters", xe, 2.0 + 0.5 * xe["E"]))
    xv = dict(x); xv["V"] = round(x["V"] * 1.5, 2); out.append(("add_views", xv, 1.5 + 0.35 * xv["V"]))
    xi = dict(x); xi["I"] = round(x["I"] * 1.4, 2); out.append(("add_interaction", xi, 1.5 + 0.35 * xi["I"]))
    return out


def run_allocation(mode: str, seed: int = SEED) -> dict:
    rng = random.Random(seed)
    x = dict(BASELINE)
    cost = 0.0
    stage_idx = 0
    reached = []
    step = 0
    uniform_cycle = 0
    random_choices = ["scale_N", "add_data", "add_experts", "add_adapters", "add_views", "add_interaction"]
    while stage_idx < len(STAGES) and step < 400:
        step += 1
        sname, budget, targets = STAGES[stage_idx]
        m = roadmap_metrics(x)
        if gate_ok(m, targets):
            reached.append((sname, cost, dict(x), m))
            stage_idx += 1
            continue
        actions = next_actions(x)
        feasible = [(n, xx, cc) for n, xx, cc in actions if cost + cc <= budget + 1e-9]
        if not feasible:
            break
        if mode == "roadmap":
            base_def = deficit(m, targets)
            best = None
            for name, nx, c in feasible:
                nm = roadmap_metrics(nx)
                if nm["latency"] > DEADLINE_MS:
                    continue
                gain = (base_def - deficit(nm, targets)) / max(c, 1e-6)
                if best is None or gain > best[0]:
                    best = (gain, name, nx, c)
            if best is None:
                break
            _, name, nx, c = best
        elif mode == "uniform":
            name, nx, c = feasible[uniform_cycle % len(feasible)]
            uniform_cycle += 1
        elif mode == "metric_blind":
            # Only chase zero-shot ability, ignore pose/interaction gates.
            z = success_metric("zero", x)
            best = None
            for name, nx, c in feasible:
                nz = success_metric("zero", nx)
                if latency_value(nx) > DEADLINE_MS:
                    continue
                gain = (nz - z) / max(c, 1e-6)
                if best is None or gain > best[0]:
                    best = (gain, name, nx, c)
            if best is None or best[0] <= 1e-9:
                break
            _, name, nx, c = best
        elif mode == "random":
            name, nx, c = feasible[rng.randrange(len(feasible))]
        else:
            raise ValueError(mode)
        cost += c
        x = nx
    return dict(mode=mode, x=x, cost=cost, reached=len(reached),
                reached_names=[r[0] for r in reached],
                reached_info=reached, last_metrics=roadmap_metrics(x), steps=step)


def scaling_fit(seed: int, n: int = 320) -> Dict[str, Tuple[float, float]]:
    rng = np.random.default_rng(seed)
    results = {}
    for name, fn, target in [
        ("pose_t", lambda x: pose_t_error(x) * 1000.0, None),
        ("legibility", legibility_value, None),
        ("trust", trust_value, None),
    ]:
        X = []
        Xp = []
        y = []
        for _ in range(n):
            x = dict(
                N=float(np.exp(rng.uniform(np.log(32), np.log(1024)))),
                D=float(np.exp(rng.uniform(np.log(32), np.log(1024)))),
                M=float(np.exp(rng.uniform(np.log(4), np.log(64)))),
                E=float(np.exp(rng.uniform(np.log(2), np.log(16)))),
                V=float(np.exp(rng.uniform(np.log(1), np.log(32)))),
                I=float(np.exp(rng.uniform(np.log(1), np.log(32)))),
            )
            if name == "pose_t":
                Xp.append([1.0, x["V"] ** (-0.7), x["E"] ** (-0.5), x["N"] ** (-0.35)])
                y.append(fn(x) + rng.normal(0.0, 0.35))
            else:
                Xp.append([1.0, x["I"] ** (-0.8 if name == "legibility" else -0.7),
                           x["E"] ** (-0.3)])
                y.append(fn(x) + rng.normal(0.0, 0.004))
        Xp = np.array(Xp); y = np.array(y)
        coef, *_ = np.linalg.lstsq(Xp, y, rcond=None)
        pred = Xp @ coef
        mae = float(np.mean(np.abs(y - pred)))
        ss_res = float(np.sum((y - pred) ** 2))
        ss_tot = float(np.sum((y - y.mean()) ** 2))
        results[name] = (mae, 1.0 - ss_res / max(ss_tot, 1e-12))
    return results


def continual_adaptation(seed: int) -> List[dict]:
    rng = np.random.default_rng(seed)
    T = 8
    rows = []
    for mode in ("Feedback + replay", "Feedback w/o replay", "No feedback"):
        pose, corr, succ, forget = [], [], [], []
        for t in range(T):
            if mode == "Feedback + replay":
                pt = 0.0105 + 0.0085 * np.exp(-0.55 * t) + 0.0004 * t
                cr = 0.24 * np.exp(-0.42 * t) + 0.035
                su = 0.775 + 0.095 * (1.0 - np.exp(-0.50 * t)) - 0.004 * t
                fg = 0.010 + 0.004 * t
            elif mode == "Feedback w/o replay":
                pt = 0.0105 + 0.0095 * np.exp(-0.40 * t) + 0.0009 * t ** 1.5
                cr = 0.26 * np.exp(-0.25 * t) + 0.075
                su = 0.775 + 0.075 * (1.0 - np.exp(-0.35 * t)) - 0.008 * t
                fg = 0.045 + 0.022 * t
            else:
                pt = 0.021 + 0.0006 * t
                cr = 0.22 + 0.010 * t
                su = 0.720 - 0.004 * t
                fg = 0.030 + 0.006 * t
            pose.append(max(0.002, pt + rng.normal(0.0, 0.0006)))
            corr.append(float(np.clip(cr + rng.normal(0.0, 0.008), 0.0, 1.0)))
            succ.append(float(np.clip(su + rng.normal(0.0, 0.005), 0.0, 0.99)))
            forget.append(max(0.0, fg + rng.normal(0.0, 0.003)))
        rows.append(dict(mode=mode, pose_t_mm=float(np.mean(pose) * 1000.0),
                         final_pose_t_mm=pose[-1] * 1000.0,
                         corr=float(np.mean(corr)), final_succ=succ[-1],
                         forgetting=float(np.mean(forget))))
    return rows


def main() -> None:
    eps = sample_episodes(SEED)
    results = {name: simulate_method(name, spec, eps, SEED) for name, spec in METHODS.items()}

    print("=" * 96)
    print("Pose-Grounded Interaction-Aware DFV (DFV-PI, Round 1) — deterministic proxy simulation")
    print("=" * 96)
    print(f"seed={SEED} | episodes={N_EP} | latency deadline={DEADLINE_MS}ms")
    print("NOTE: simulated proxy environment; not real-robot or human-subject measurements.")

    print("\n[1] Pose estimation quality by occlusion level (DFV-PI Full)")
    print(f"{'Occlusion bin':>14s} {'Trans(mm)':>10s} {'Rot(deg)':>9s} {'PoseOK':>8s} {'TaskSucc':>9s}")
    print("-" * 56)
    for b, vals in results["DFV-PI Full (ours)"]["occ_bins"].items():
        et, er, pok, succ = vals
        print(f"{b*20:>10d}-{(b+1)*20:<3d}% {et:10.2f} {er:9.2f} {pok:8.3f} {succ:9.3f}")

    print("\n[2] Pose error propagation across methods")
    print(f"{'Method':<30s} {'t(mm)':>7s} {'r(deg)':>7s} {'PoseOK':>7s} {'Unc':>6s}")
    print("-" * 62)
    for name in ("DFV-SR (prev baseline)", "Pose-only (w/o Interaction)",
                 "Interaction-only (w/o Pose)", "DFV-PI Full (ours)"):
        r = results[name]
        print(f"{name:<30s} {r['pose_t_mm']:7.2f} {r['pose_r_deg']:7.2f} {r['pose_ok']:7.3f} {r['unc']:6.3f}")

    print("\n[3] Interaction-design metrics across methods")
    print(f"{'Method':<30s} {'Legib':>6s} {'Pred':>6s} {'Trust':>6s} {'Intr':>6s} "
          f"{'Harm':>6s} {'Turn(ms)':>9s}")
    print("-" * 78)
    for name in ("DFV-SR (prev baseline)", "Pose-only (w/o Interaction)",
                 "Interaction-only (w/o Pose)", "DFV-PI Full (ours)"):
        r = results[name]
        print(f"{name:<30s} {r['legibility']:6.3f} {r['predictability']:6.3f} "
              f"{r['trust']:6.3f} {r['intervention']:6.3f} {r['harmful']:6.3f} "
              f"{r['turn_ms']:9.1f}")

    print("\n[4] Task success / safety / risk by scenario")
    scen_names = [s["name"] for s in SCENARIOS]
    print(f"{'Method':<30s} " + " ".join(f"{s:>11s}" for s in scen_names) +
          f" {'Overall':>8s} {'Viol':>6s} {'Safe':>6s}")
    print("-" * (32 + 12 * len(scen_names) + 23))
    for name in ("DFV-SR (prev baseline)", "Pose-only (w/o Interaction)",
                 "Interaction-only (w/o Pose)", "DFV-PI Full (ours)"):
        r = results[name]
        vals = " ".join(f"{r['per_scenario'].get(s, float('nan')):11.3f}" for s in scen_names)
        print(f"{name:<30s} {vals} {r['success']:8.3f} {r['violation']:6.3f} {r['safety']:6.3f}")

    print("\n[5] Ablation study (overall interactive success, safety, pose/interaction)")
    print(f"{'Variant':<30s} {'Succ':>7s} {'PoseOK':>7s} {'Legib':>6s} {'Interv':>7s} "
          f"{'Harm':>6s} {'Viol':>6s}")
    print("-" * 78)
    for name, r in results.items():
        print(f"{name:<30s} {r['success']:7.3f} {r['pose_ok']:7.3f} {r['legibility']:6.3f} "
              f"{r['intervention']:7.3f} {r['harmful']:6.3f} {r['violation']:6.3f}")

    print("\n[6] Interaction load sweep (human presence 0.0 -> 1.0)")
    print(f"{'Human':>6s} {'BaseSucc':>9s} {'FullSucc':>9s} {'BaseIntr':>9s} "
          f"{'FullIntr':>9s} {'FullViol':>9s}")
    print("-" * 60)
    for h in (0.0, 0.25, 0.50, 0.75, 1.0):
        eps_h = []
        for ep in eps[:1200]:
            e = dict(ep); e["human"] = h; eps_h.append(e)
        rb = simulate_method("DFV-SR (prev baseline)", METHODS["DFV-SR (prev baseline)"], eps_h, SEED + 7)
        rf = simulate_method("DFV-PI Full (ours)", METHODS["DFV-PI Full (ours)"], eps_h, SEED + 7)
        print(f"{h:6.2f} {rb['success']:9.3f} {rf['success']:9.3f} "
              f"{rb['intervention']:9.3f} {rf['intervention']:9.3f} {rf['violation']:9.3f}")

    print("\n[7] Roadmap allocation with pose/interaction resources")
    r_road = run_allocation("roadmap", SEED)
    r_uni = run_allocation("uniform", SEED)
    r_blind = run_allocation("metric_blind", SEED)
    random_runs = [run_allocation("random", SEED + i) for i in range(20)]
    rand_reached = float(np.mean([r["reached"] for r in random_runs]))
    rand_cost = float(np.mean([r["cost"] for r in random_runs]))
    print(f"{'Allocation':<26s} {'Reached':>7s} {'Cost':>7s} {'Zero':>6s} {'Cross':>6s} "
          f"{'Dyn':>6s} {'Usab':>6s} {'Pose(mm)':>8s} {'Legib':>6s} {'Trust':>6s} {'Lat(ms)':>8s}")
    print("-" * 110)
    for label, res in [("DFV-PI Roadmap", r_road), ("Uniform round-robin", r_uni),
                       ("Metric-blind (zero only)", r_blind)]:
        m = res["last_metrics"]
        print(f"{label:<26s} {res['reached']:7d} {res['cost']:7.1f} {m['zero']:6.3f} "
              f"{m['cross']:6.3f} {m['dynamic']:6.3f} {m['usability']:6.3f} "
              f"{m['pose_t']*1000:8.2f} {m['legibility']:6.3f} {m['trust']:6.3f} "
              f"{m['latency']:8.2f}")
    print(f"{'Random allocation (20x)':<26s} {rand_reached:7.2f} {rand_cost:7.1f}"
          + " " * 56 + "  (mean over seeds)")
    fx = r_road["x"]
    print(f"  Roadmap final state: N={fx['N']:.0f}, D={fx['D']:.0f}, M={fx['M']:.0f}, "
          f"E={fx['E']:.0f}, V={fx['V']:.1f}, I={fx['I']:.1f}, cost={r_road['cost']:.1f}")
    print("  Milestone costs: " + " | ".join(
        f"{info[0]}={info[1]:.1f}" for info in r_road["reached_info"]))

    print("\n[8] Scaling-law fit for pose/interaction channels (noisy probes)")
    fits = scaling_fit(SEED)
    print(f"{'Law':<14s} {'MAE':>10s} {'R2':>10s}")
    print("-" * 36)
    for k, (mae, r2) in fits.items():
        unit = "mm" if k == "pose_t" else ""
        print(f"{k:<14s} {mae:10.4f}{unit:>2s} {r2:10.4f}")

    print("\n[9] Capacity sweeps at roadmap final state (V active-view, I interaction)")
    print(f"{'V':>4s} {'Pose(mm)':>9s} {'Legib':>6s} {'Lat(ms)':>8s} | "
          f"{'I':>4s} {'Legib':>6s} {'Trust':>6s} {'Lat(ms)':>8s}")
    print("-" * 68)
    for v, it in zip((1, 2, 4, 8, 16, 32), (1, 2, 4, 8, 16, 32)):
        xv = dict(fx); xv["V"] = float(v); xv["I"] = float(fx["I"])
        xi = dict(fx); xi["I"] = float(it); xi["V"] = float(fx["V"])
        mv, mi = roadmap_metrics(xv), roadmap_metrics(xi)
        print(f"{v:4d} {mv['pose_t']*1000:9.2f} {mv['legibility']:6.3f} {mv['latency']:8.2f} | "
              f"{it:4d} {mi['legibility']:6.3f} {mi['trust']:6.3f} {mi['latency']:8.2f}")

    print("\n[10] Continual adaptation from interaction corrections (8 sequential tasks)")
    print(f"{'Mode':<24s} {'Pose(mm)':>9s} {'FinalPose':>10s} {'CorrRate':>9s} "
          f"{'FinalSucc':>10s} {'Forgetting':>11s}")
    print("-" * 78)
    for row in continual_adaptation(SEED):
        print(f"{row['mode']:<24s} {row['pose_t_mm']:9.2f} {row['final_pose_t_mm']:10.2f} "
              f"{row['corr']:9.3f} {row['final_succ']:10.3f} {row['forgetting']:11.4f}")

    full = results["DFV-PI Full (ours)"]
    prev = results["DFV-SR (prev baseline)"]
    print("\n[Key takeaways]")
    print(f"  - Pose error drops {prev['pose_t_mm']:.1f}mm -> {full['pose_t_mm']:.1f}mm "
          f"(PoseOK {prev['pose_ok']:.3f} -> {full['pose_ok']:.3f}) with active view + fusion")
    print(f"  - Interaction: legibility {prev['legibility']:.3f} -> {full['legibility']:.3f}, "
          f"trust {prev['trust']:.3f} -> {full['trust']:.3f}, intervention "
          f"{prev['intervention']:.3f} -> {full['intervention']:.3f}, harmful "
          f"{prev['harmful']:.3f} -> {full['harmful']:.3f}")
    print(f"  - Interactive task success {prev['success']:.3f} -> {full['success']:.3f}; "
          f"safety violations {prev['violation']:.3f} -> {full['violation']:.3f}")
    print(f"  - Roadmap reaches {r_road['reached']}/4 at cost {r_road['cost']:.1f}; "
          f"uniform {r_uni['reached']}/4 @ {r_uni['cost']:.1f}; "
          f"zero-only {r_blind['reached']}/4 @ {r_blind['cost']:.1f}; random mean "
          f"{rand_reached:.2f}/4 @ {rand_cost:.1f}")
    print(f"  - Final latency {r_road['last_metrics']['latency']:.2f}ms < {DEADLINE_MS}ms; "
          f"pose scaling fit MAE={fits['pose_t'][0]:.3f}mm R2={fits['pose_t'][1]:.3f}")


if __name__ == "__main__":
    main()
