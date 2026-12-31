#!/usr/bin/env python3
"""DFV-UR (Round 2): Robustness- and User-testing-gated DFV.

承接 DFV-SR（技术路线图 + 可扩展稀疏 MoFE），引入灵感词「鲁棒性」与「用户测试」：
1. RobustnessModel        : 已知扰动 + 用户长尾失效的鲁棒误差模型
2. RobustScalingLawFitter : 对 (q, lambda) 做 profile least squares 拟合鲁棒缩放律
3. UserStudyGate          : Wilson 下置信界 + 分组最差 LCB + 顺序窥视对照实验
4. RobustRoadmapScheduler : 将鲁棒压力 gate 与用户测试 gate 纳入路线图
5. evaluate()             : 缩放律辨识、顺序检验偏差、分组偏差、路线图对比、鲁棒性曲线与 fallback 消融

运行:
  PYTHONPATH=.pylibs python3 robust_usertest_dfv_r2.py
"""
from __future__ import annotations
import math
import random
from dataclasses import dataclass
from statistics import NormalDist
from typing import Dict, List, Tuple
import numpy as np

SEED = 20261231
EXPONENTS = dict(alpha=0.34, beta=0.28, gamma=0.45, delta=0.52)
METRIC_NAMES = ("zero", "cross", "dynamic", "usability")
METRIC_CN = dict(zero="Zero-Shot", cross="Cross-Emb", dynamic="Dyn-Avoid", usability="Usability")

TRUE_PARAMS = {
    "zero":      dict(eps=0.030, a=0.32, b=0.30, c=0.12, d=0.07),
    "cross":     dict(eps=0.020, a=0.22, b=0.26, c=0.16, d=0.23),
    "dynamic":   dict(eps=0.020, a=0.12, b=0.22, c=0.08, d=0.10),
    "usability": dict(eps=0.020, a=0.10, b=0.25, c=0.15, d=0.12),
}
BASELINE = dict(N=128.0, D=128.0, M=12.0, E=4.0, A=0.0, U=0.0, n_user=0.0)

# 鲁棒误差模型：gap = rho^q * g0 * [known_part + tail_part]
# known 部分可由合成鲁棒数据 A 消除；tail 部分只能由用户测试 U 发现，A 仅能覆盖其 25%。
G0 = dict(zero=0.20, cross=0.30, dynamic=0.26, usability=0.16)
QP = dict(zero=1.4, cross=1.5, dynamic=1.6, usability=1.3)
LAM = dict(zero=1.5, cross=1.6, dynamic=1.4, usability=1.7)
TAIL_FRAC = 0.60
AUG_TAIL_EFF = 0.25
# 隐藏现场测试：更严格压力与更长的未发现尾部分布
HIDDEN_RHO = 0.90
HIDDEN_TAIL_FRAC = 0.75
HIDDEN_AUG_TAIL_EFF = 0.20
FIELD_BIAS_STUDY = 0.96
FIELD_BIAS_HIDDEN = 0.94
STRESS_RHO = 0.80

DEADLINE_MS = 15.0
TOP_K = 2

STAGES_RU = [
    ("S0 Simulation",  30.0,  dict(zero=0.780), {}, None, 0),
    ("S1 Tabletop",   160.0,
     dict(zero=0.800, cross=0.750, dynamic=0.840, usability=0.820),
     dict(zero=0.740, cross=0.700, dynamic=0.770, usability=0.760), 0.700, 60),
    ("S2 Clutter",    320.0,
     dict(zero=0.820, cross=0.790, dynamic=0.870, usability=0.845),
     dict(zero=0.760, cross=0.730, dynamic=0.800, usability=0.790), 0.730, 120),
    ("S3 Open-world", 520.0,
     dict(zero=0.840, cross=0.820, dynamic=0.890, usability=0.865),
     dict(zero=0.790, cross=0.760, dynamic=0.830, usability=0.820), 0.750, 180),
]


def feat(x: Dict[str, float]) -> np.ndarray:
    return np.array([
        1.0,
        x["N"] ** (-EXPONENTS["alpha"]),
        x["D"] ** (-EXPONENTS["beta"]),
        x["M"] ** (-EXPONENTS["gamma"]),
        x["E"] ** (-EXPONENTS["delta"]),
    ])


def true_nominal_error(metric: str, x: Dict[str, float]) -> float:
    p = TRUE_PARAMS[metric]
    return (p["eps"] + p["a"] * x["N"] ** (-EXPONENTS["alpha"])
            + p["b"] * x["D"] ** (-EXPONENTS["beta"])
            + p["c"] * x["M"] ** (-EXPONENTS["gamma"])
            + p["d"] * x["E"] ** (-EXPONENTS["delta"]))


def true_nominal_success(metric: str, x: Dict[str, float]) -> float:
    return float(np.clip(1.0 - true_nominal_error(metric, x), 0.0, 1.0))


def gap_shape(x: Dict[str, float], rho: float, lam: float,
              tail_frac: float = TAIL_FRAC,
              aug_tail_eff: float = AUG_TAIL_EFF) -> float:
    A = float(x.get("A", 0.0))
    U = float(x.get("U", 0.0))
    known = (1.0 - tail_frac) * math.exp(-lam * A)
    tail = tail_frac * math.exp(-lam * (aug_tail_eff * A + U))
    return (rho ** 1.0) * (known + tail)  # q folded by caller


def true_robust_success(metric: str, x: Dict[str, float], rho: float,
                        hidden: bool = False) -> float:
    tail = HIDDEN_TAIL_FRAC if hidden else TAIL_FRAC
    aeff = HIDDEN_AUG_TAIL_EFF if hidden else AUG_TAIL_EFF
    A = float(x.get("A", 0.0))
    U = float(x.get("U", 0.0))
    known = (1.0 - tail) * math.exp(-LAM[metric] * A)
    tail_term = tail * math.exp(-LAM[metric] * (aeff * A + U))
    gap = (rho ** QP[metric]) * G0[metric] * (known + tail_term)
    return float(np.clip(true_nominal_success(metric, x) - gap, 0.0, 1.0))


def latency_mofe(x: Dict[str, float], k: int = TOP_K) -> float:
    compute_params = x["N"] + k * 0.25 * x["N"]
    return 7.0 + 0.003 * compute_params + 0.35 * k + 0.10 * x["E"] + 0.01 * x["M"]


@dataclass
class NominalLaw:
    metric: str
    coef: np.ndarray
    mae: float
    r2: float

    def error(self, x: Dict[str, float]) -> float:
        return float(feat(x) @ self.coef)

    def success(self, x: Dict[str, float]) -> float:
        return float(np.clip(1.0 - self.error(x), 0.0, 1.0))


@dataclass
class RobustLaw:
    metric: str
    q: float
    lam: float
    coef: np.ndarray  # 6 dims: [eps,a,b,c,d,g0]
    mae: float
    r2: float

    def _features(self, x: Dict[str, float], rho: float) -> np.ndarray:
        A = float(x.get("A", 0.0))
        U = float(x.get("U", 0.0))
        known = (1.0 - TAIL_FRAC) * math.exp(-self.lam * A)
        tail = TAIL_FRAC * math.exp(-self.lam * (AUG_TAIL_EFF * A + U))
        gap_feat = (rho ** self.q) * (known + tail)
        return np.append(feat(x), gap_feat)

    def robust_error(self, x: Dict[str, float], rho: float) -> float:
        return float(self._features(x, rho) @ self.coef)

    def robust_success(self, x: Dict[str, float], rho: float) -> float:
        return float(np.clip(1.0 - self.robust_error(x, rho), 0.0, 1.0))


def fit_nominal_laws(seed: int, n_samples: int = 320) -> Dict[str, NominalLaw]:
    rng = np.random.default_rng(seed)
    laws: Dict[str, NominalLaw] = {}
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
            y.append(float(np.clip(true_nominal_error(metric, x)
                                   + rng.normal(0.0, 0.004), 0.005, 0.95)))
        X = np.array(X); y = np.array(y)
        coef, *_ = np.linalg.lstsq(X, y, rcond=None)
        coef = np.maximum(coef, 0.0)
        pred = X @ coef
        mae = float(np.mean(np.abs(y - pred)))
        ss_res = float(np.sum((y - pred) ** 2))
        ss_tot = float(np.sum((y - y.mean()) ** 2))
        laws[metric] = NominalLaw(metric, coef, mae, 1.0 - ss_res / max(ss_tot, 1e-12))
    return laws


def fit_robust_laws(seed: int, n_samples: int = 400) -> Dict[str, RobustLaw]:
    """Profile least squares: grid over (q, lambda), linear solve over 6 coefs."""
    rng = np.random.default_rng(seed)
    q_grid = np.linspace(0.7, 2.3, 17)
    lam_grid = np.linspace(0.5, 2.9, 25)
    laws: Dict[str, RobustLaw] = {}
    for metric in METRIC_NAMES:
        records = []
        for _ in range(n_samples):
            x = dict(
                N=float(np.exp(rng.uniform(np.log(32), np.log(1024)))),
                D=float(np.exp(rng.uniform(np.log(32), np.log(1024)))),
                M=float(np.exp(rng.uniform(np.log(4), np.log(64)))),
                E=float(np.exp(rng.uniform(np.log(2), np.log(16)))),
                A=float(rng.uniform(0.0, 1.0)),
                U=float(rng.uniform(0.0, 1.0)),
                rho=float(rng.uniform(0.0, 1.0)),
            )
            err = 1.0 - true_robust_success(metric, x, x["rho"])
            y = float(np.clip(err + rng.normal(0.0, 0.004), 0.005, 0.98))
            records.append((x, y))
        ys = np.array([r[1] for r in records])
        base_feats = np.array([feat(r[0]) for r in records])
        best = None
        for q in q_grid:
            for lam in lam_grid:
                gap_feats = np.array([
                    (r[0]["rho"] ** q) * (
                        (1.0 - TAIL_FRAC) * math.exp(-lam * r[0]["A"])
                        + TAIL_FRAC * math.exp(-lam * (AUG_TAIL_EFF * r[0]["A"] + r[0]["U"]))
                    )
                    for r in records
                ])
                X = np.column_stack([base_feats, gap_feats])
                coef, *_ = np.linalg.lstsq(X, ys, rcond=None)
                pred = X @ coef
                mse = float(np.mean((ys - pred) ** 2))
                if best is None or mse < best[0]:
                    best = (mse, float(q), float(lam), coef, pred)
        mse, q_hat, lam_hat, coef, pred = best
        coef = np.maximum(coef, 0.0)
        mae = float(np.mean(np.abs(ys - pred)))
        ss_res = float(np.sum((ys - pred) ** 2))
        ss_tot = float(np.sum((ys - ys.mean()) ** 2))
        laws[metric] = RobustLaw(metric, q_hat, lam_hat, coef, mae,
                                 1.0 - ss_res / max(ss_tot, 1e-12))
    return laws


def nominal_metrics(x: Dict[str, float], laws: Dict[str, NominalLaw]) -> Dict[str, float]:
    return {m: laws[m].success(x) for m in METRIC_NAMES}


def robust_metrics(x: Dict[str, float], rho: float,
                   laws: Dict[str, RobustLaw]) -> Dict[str, float]:
    return {m: laws[m].robust_success(x, rho) for m in METRIC_NAMES}


def true_robust_metrics(x: Dict[str, float], rho: float,
                        hidden: bool = False) -> Dict[str, float]:
    return {m: true_robust_success(m, x, rho, hidden=hidden) for m in METRIC_NAMES}


def wilson_lcb(p_hat: float, n: int, z: float = 1.6448536269514722) -> float:
    if n <= 0:
        return 0.0
    p_hat = min(max(p_hat, 0.0), 1.0)
    denom = 1.0 + z * z / n
    center = (p_hat + z * z / (2.0 * n)) / denom
    half = (z / denom) * math.sqrt(
        p_hat * (1.0 - p_hat) / n + z * z / (4.0 * n * n))
    return max(0.0, center - half)


def user_base_prob(metric_robust_fn, x: Dict[str, float], has_feedback: bool) -> float:
    y = dict(x)
    if not has_feedback:
        y["U"] = 0.0
    return metric_robust_fn(y, 0.50)


def user_gate_lcb(x: Dict[str, float], robust_laws: Dict[str, RobustLaw],
                  has_feedback: bool) -> Tuple[float, float, float]:
    """Stratified user study: 60% lab users, 40% field users; worst-group LCB."""
    n_total = int(round(x.get("n_user", 0.0)))
    if n_total <= 0:
        return 0.0, 0.0, 0.0
    n_lab = int(round(0.6 * n_total))
    n_field = n_total - n_lab
    law_u = robust_laws["usability"]
    y = dict(x)
    if not has_feedback:
        y["U"] = 0.0
    p_lab = law_u.robust_success(y, 0.50)
    p_field = FIELD_BIAS_STUDY * p_lab
    lcb_lab = wilson_lcb(p_lab, n_lab)
    lcb_field = wilson_lcb(p_field, n_field)
    return min(lcb_lab, lcb_field), lcb_lab, lcb_field


def next_actions_ur(x: Dict[str, float], allow_user_study: bool = True) -> List[Tuple[str, Dict[str, float], float]]:
    cand = []
    xn = dict(x); xn["N"] = round(x["N"] * 1.4, 1) + 1.0
    cand.append(("scale_N", xn, 0.05 * xn["N"]))
    xd = dict(x); xd["D"] = round(x["D"] * 1.5)
    cand.append(("add_data", xd, 0.03 * xd["D"]))
    xm = dict(x); xm["M"] = x["M"] + 4.0
    cand.append(("add_experts", xm, 2.0 + 0.25 * xm["M"]))
    xe = dict(x); xe["E"] = x["E"] + 2.0
    cand.append(("add_adapters", xe, 2.0 + 0.5 * xe["E"]))
    if x.get("A", 0.0) < 1.0 - 1e-9:
        xa = dict(x); xa["A"] = min(1.0, round(x["A"] + 0.15, 2))
        cand.append(("robust_augment", xa, 10.0))
    if allow_user_study:
        xu = dict(x); xu["U"] = min(1.0, round(x["U"] + 0.15, 2))
        xu["n_user"] = x.get("n_user", 0.0) + 60.0
        cand.append(("run_user_study", xu, 8.0))
    return cand


def stage_met_ru(x: Dict[str, float], nom_targets: Dict[str, float],
                 rob_targets: Dict[str, float], user_target, min_user: int,
                 nom_laws: Dict[str, NominalLaw], rob_laws: Dict[str, RobustLaw],
                 use_user_feedback: bool) -> Tuple[bool, Dict[str, bool]]:
    nm = nominal_metrics(x, nom_laws)
    ok_nom = all(nm[m] >= t for m, t in nom_targets.items())
    if rob_targets:
        y_rob = dict(x)
        if not use_user_feedback:
            y_rob["U"] = 0.0
        rm = robust_metrics(y_rob, STRESS_RHO, rob_laws)
        ok_rob = all(rm[m] >= t for m, t in rob_targets.items())
    else:
        ok_rob = True
    if user_target is not None:
        if int(round(x.get("n_user", 0))) < min_user:
            ok_user = False
        else:
            lcb, _, _ = user_gate_lcb(x, rob_laws, use_user_feedback)
            ok_user = lcb >= user_target
    else:
        ok_user = True
    ok_lat = latency_mofe(x) <= DEADLINE_MS
    return (ok_nom and ok_rob and ok_user and ok_lat,
            dict(nom=ok_nom, rob=ok_rob, user=ok_user, lat=ok_lat))


def run_roadmap_ur(mode: str, nom_laws: Dict[str, NominalLaw],
                   rob_laws: Dict[str, RobustLaw], seed: int = SEED) -> Dict:
    """mode in {'lab_only', 'robust_no_feedback', 'dfv_ur_full'}."""
    rng = random.Random(seed)
    x = dict(BASELINE)
    cost = 0.0
    reached: Dict[str, float] = {}
    stage_idx = 0
    step = 0
    history = []
    use_feedback = (mode == "dfv_ur_full")
    while stage_idx < len(STAGES_RU) and step < 360:
        step += 1
        sname, budget, nom_t, rob_t, user_t, min_user = STAGES_RU[stage_idx]
        if mode == "lab_only":
            active_rob_t, active_user_t, active_min_user = {}, None, 0
        else:
            active_rob_t, active_user_t, active_min_user = rob_t, user_t, min_user
        ok, det = stage_met_ru(x, nom_t, active_rob_t, active_user_t, active_min_user,
                               nom_laws, rob_laws, use_feedback)
        if ok:
            reached[sname] = cost
            stage_idx += 1
            continue
        cand = next_actions_ur(x, allow_user_study=(mode != "lab_only"))
        if mode == "lab_only":
            cand = [c for c in cand if c[0] in ("scale_N", "add_data", "add_experts", "add_adapters")]
        else:
            if not rob_t:
                cand = [c for c in cand if c[0] != "robust_augment"]
            if user_t is None:
                cand = [c for c in cand if c[0] != "run_user_study"]
        feasible = [(n, s, c) for n, s, c in cand
                    if latency_mofe(s) <= DEADLINE_MS and cost + c <= budget + 1e-9]
        if not feasible:
            break
        nm = nominal_metrics(x, nom_laws)
        if mode == "lab_only":
            w_nom = {m: max(0.0, nom_t.get(m, 0.0) - nm[m]) + 0.015 for m in METRIC_NAMES}
            def score(item):
                n, s, c = item
                newnm = nominal_metrics(s, nom_laws)
                gain = sum(w_nom[m] * (newnm[m] - nm[m]) for m in METRIC_NAMES)
                return gain / max(c, 1e-6)
        else:
            x_eval = dict(x)
            if not use_feedback:
                x_eval["U"] = 0.0
            rm = robust_metrics(x_eval, STRESS_RHO, rob_laws)
            lcb0, _, _ = user_gate_lcb(x, rob_laws, use_feedback)
            w_nom = {m: max(0.0, nom_t.get(m, 0.0) - nm[m]) + 0.015 for m in METRIC_NAMES}
            w_rob = {m: max(0.0, rob_t.get(m, 0.0) - rm[m]) + 0.015 for m in METRIC_NAMES}
            w_user = (max(0.0, (user_t or 0.0) - lcb0) + 0.01) if user_t is not None else 0.0
            def score(item):
                n, s, c = item
                newnm = nominal_metrics(s, nom_laws)
                s_eval = dict(s)
                if not use_feedback:
                    s_eval["U"] = 0.0
                newrm = robust_metrics(s_eval, STRESS_RHO, rob_laws)
                newlcb, _, _ = user_gate_lcb(s, rob_laws, use_feedback)
                gain = (sum(w_nom[m] * (newnm[m] - nm[m]) for m in METRIC_NAMES)
                        + sum(w_rob[m] * (newrm[m] - rm[m]) for m in METRIC_NAMES)
                        + 3.0 * w_user * (newlcb - lcb0))
                return gain / max(c, 1e-6)
        choice = max(feasible, key=score)
        name, nx, inc = choice
        x = nx
        cost += inc
        history.append((name, dict(x), cost))
    return dict(x=x, cost=cost, reached=reached, stage_reached=stage_idx,
                latency=latency_mofe(x), history=history)


def hidden_eval(x: Dict[str, float], mode: str) -> Dict[str, float]:
    nom = {m: true_nominal_success(m, x) for m in METRIC_NAMES}
    y = dict(x)
    if mode == "robust_no_feedback":
        # 无反馈时用户测试未转化为训练信号，部署鲁棒性仍等价于 U=0
        y["U"] = 0.0
    rob_gate = true_robust_metrics(y, STRESS_RHO)
    rob_hidden = true_robust_metrics(y, HIDDEN_RHO, hidden=True)
    # 隐藏现场用户：更严格压力 + field bias，且只有真实被访样本可认证
    n_total = int(round(x.get("n_user", 0.0)))
    n_field = int(round(0.4 * n_total))
    p_field_true = FIELD_BIAS_HIDDEN * true_robust_success("usability", y, 0.50, hidden=True)
    lcb_field = wilson_lcb(p_field_true, n_field) if n_field > 0 else 0.0
    s3_nom, s3_rob, s3_user, s3_min = STAGES_RU[-1][2], STAGES_RU[-1][3], STAGES_RU[-1][4], STAGES_RU[-1][5]
    pass_nom = all(nom[m] >= t for m, t in s3_nom.items())
    pass_rob = all(rob_hidden[m] >= t for m, t in s3_rob.items())
    pass_user = (n_total >= s3_min) and (lcb_field >= s3_user)
    return dict(nom=nom, rob_gate=rob_gate, rob_hidden=rob_hidden,
                user_p=p_field_true, user_lcb=lcb_field,
                pass_nom=pass_nom, pass_rob=pass_rob, pass_user=pass_user,
                hidden_gate_pass=pass_nom and pass_rob and pass_user)


def simulate_sequential(seed: int, p_true: float, tau: float = 0.80,
                        n_chunks: int = 45, chunk: int = 20,
                        n_rep: int = 4000) -> Dict[str, float]:
    rng = np.random.default_rng(seed)
    nd = NormalDist()
    # cumulative chunk successes shape (n_rep, n_chunks)
    incr = rng.binomial(chunk, p_true, size=(n_rep, n_chunks))
    cum = np.cumsum(incr, axis=1)
    n_arr = np.arange(1, n_chunks + 1) * chunk
    p_hat = cum / n_arr[None, :]
    naive_pass = np.zeros(n_rep, dtype=bool)
    naive_trials = np.full(n_rep, np.nan)
    lcb_pass = np.zeros(n_rep, dtype=bool)
    lcb_trials = np.full(n_rep, np.nan)
    if n_arr[1] >= 40:
        pass
    for t in range(n_chunks):
        n = n_arr[t]
        if n < 40:
            continue
        ph = p_hat[:, t]
        # naive gate: point estimate >= tau
        hit = (~naive_pass) & (ph >= tau)
        naive_pass |= hit
        naive_trials[hit & np.isnan(naive_trials)] = n
        # anytime-valid LCB: alpha_t = 6*alpha/(pi^2 * t_peek^2), union < alpha
        t_peek = t + 1
        alpha_t = 6.0 * 0.05 / (math.pi ** 2 * t_peek ** 2)
        z = nd.inv_cdf(1.0 - alpha_t / 2.0)
        denom = 1.0 + z * z / n
        center = (ph + z * z / (2.0 * n)) / denom
        half = (z / denom) * np.sqrt(ph * (1.0 - ph) / n + z * z / (4.0 * n * n))
        lcb = np.maximum(0.0, center - half)
        hit2 = (~lcb_pass) & (lcb >= tau)
        lcb_pass |= hit2
        lcb_trials[hit2 & np.isnan(lcb_trials)] = n
    def med(arr, mask):
        vals = arr[mask]
        return float(np.median(vals)) if len(vals) else float('nan')
    return dict(p_true=p_true, naive_rate=float(naive_pass.mean()),
                lcb_rate=float(lcb_pass.mean()),
                naive_med=med(naive_trials, naive_pass),
                lcb_med=med(lcb_trials, lcb_pass))


def fallback_eval(x: Dict[str, float], rho: float) -> Dict[str, float]:
    s_rob = true_robust_success("dynamic", x, rho)
    detect = 0.75 * rho
    sev_base = 0.10 + 0.25 * rho * (1.0 - s_rob)
    out = dict(rho=rho, success_no_fb=s_rob, severe_no_fb=sev_base)
    out["success_fb"] = s_rob - 0.03 * detect
    out["severe_fb"] = sev_base * (1.0 - 0.85 * detect)
    out["detect"] = detect
    return out


def main() -> None:
    np.random.seed(SEED)
    random.seed(SEED)
    nom_laws = fit_nominal_laws(SEED + 1)
    rob_laws = fit_robust_laws(SEED + 2)

    print("=" * 100)
    print("Robustness- and User-testing-gated DFV (DFV-UR, Round 2)")
    print("=" * 100)
    print(f"seed={SEED} | deadline={DEADLINE_MS}ms | stress_rho={STRESS_RHO} | hidden_rho={HIDDEN_RHO}")
    print(f"robust model: gap=rho^q*g0*[(1-tail)e^-lam*A + tail*e^-lam*(0.25A+U)], tail={TAIL_FRAC}")

    print("\n[1] Robust scaling-law identification (profile LS, 400 pts/metric, noise=0.004)")
    print(f"{'Metric':12s} {'q_true':>7s} {'q_hat':>7s} {'lam_t':>7s} {'lam_h':>7s} "
          f"{'g0_t':>7s} {'g0_h':>7s} {'MAE':>8s} {'R2':>7s}")
    print("-" * 80)
    for m in METRIC_NAMES:
        law = rob_laws[m]
        print(f"{METRIC_CN[m]:12s} {QP[m]:7.2f} {law.q:7.2f} {LAM[m]:7.2f} {law.lam:7.2f} "
              f"{G0[m]:7.3f} {law.coef[5]:7.3f} {law.mae:8.4f} {law.r2:7.4f}")

    print("\n[2] Nominal baseline state " + str({k: BASELINE[k] for k in ('N','D','M','E')}))
    nm0 = nominal_metrics(BASELINE, nom_laws)
    rm0 = robust_metrics(BASELINE, STRESS_RHO, rob_laws)
    print("  nominal  : " + " ".join(f"{METRIC_CN[m]}={nm0[m]:.3f}" for m in METRIC_NAMES))
    print(f"  stress@0.8: " + " ".join(f"{METRIC_CN[m]}={rm0[m]:.3f}" for m in METRIC_NAMES)
          + f" | latency={latency_mofe(BASELINE):.2f}ms")

    print("\n[3] User-study gate: sequential peeking vs anytime-valid LCB (tau=0.80)")
    print(f"{'Scenario':28s} {'p_true':>7s} {'NaivePass':>10s} {'LCBPass':>9s} "
          f"{'NaiveN':>8s} {'LCBN':>8s}")
    print("-" * 74)
    seq_rows = []
    for label, p_true in (("H0: p slightly below tau", 0.78),
                          ("H1: p above tau", 0.87)):
        r = simulate_sequential(SEED + 100 + int(p_true * 100), p_true)
        seq_rows.append((label, r))
        nnm = f"{r['naive_med']:.0f}" if (r['naive_rate'] > 0.01 and r['naive_med'] == r['naive_med']) else "-"
        lnm = f"{r['lcb_med']:.0f}" if (r['lcb_rate'] > 0.01 and r['lcb_med'] == r['lcb_med']) else "-"
        print(f"{label:28s} {r['p_true']:7.2f} {r['naive_rate']:10.3f} {r['lcb_rate']:9.3f} "
              f"{nnm:>8s} {lnm:>8s}")

    print("\n[4] User-study sample composition bias (pooled vs stratified worst-group LCB)")
    p_lab, p_field = 0.87, 0.77
    configs = [
        ("Lab-only users (n=200)", 200, 0),
        ("Stratified 200 lab + 50 field", 200, 50),
    ]
    print(f"{'Design':34s} {'Pooled':>7s} {'Field':>7s} {'PoolLCB':>8s} {'WorstLCB':>9s} "
          f"{'Naive':>7s} {'Strat':>7s} {'HiddenField':>12s}")
    print("-" * 100)
    for label, n_lab, n_field in configs:
        n_tot = n_lab + n_field
        pooled = (n_lab * p_lab + n_field * p_field) / n_tot
        pool_lcb = wilson_lcb(pooled, n_tot)
        measured_field = p_field if n_field > 0 else float('nan')
        worst = min(wilson_lcb(p_lab, n_lab), wilson_lcb(p_field, n_field)) if n_field > 0 else wilson_lcb(p_lab, n_lab)
        print(f"{label:34s} {pooled:7.3f} {measured_field:7.3f} {pool_lcb:8.3f} "
              f"{worst:9.3f} {str(pooled >= 0.80):>7s} {str(worst >= 0.80):>7s} {p_field:12.3f}")

    print("\n[5] Robustness roadmap scheduling: lab-only vs robust-no-feedback vs DFV-UR")
    modes = [
        ("lab_only", "DFV-SR lab-only roadmap"),
        ("robust_no_feedback", "Robust gate, no user feedback"),
        ("dfv_ur_full", "DFV-UR full (feedback + gates)"),
    ]
    results = {}
    for mode, label in modes:
        r = run_roadmap_ur(mode, nom_laws, rob_laws, SEED + 7)
        results[mode] = r
    print(f"{'Mode':36s} {'Cost':>7s} {'Stage':>6s} {'N':>6s} {'D':>6s} {'M':>5s} "
          f"{'E':>5s} {'A':>5s} {'U':>5s} {'nUser':>6s} {'Lat':>7s}")
    print("-" * 105)
    for mode, label in modes:
        r = results[mode]; x = r["x"]
        print(f"{label:36s} {r['cost']:7.1f} {r['stage_reached']:6.1f} "
              f"{x['N']:6.0f} {x['D']:6.0f} {x['M']:5.0f} {x['E']:5.0f} "
              f"{x.get('A',0):5.2f} {x.get('U',0):5.2f} {x.get('n_user',0):6.0f} "
              f"{r['latency']:6.2f}ms")
    print("\n  Milestone costs:")
    for mode, label in modes:
        r = results[mode]
        parts = []
        for s in STAGES_RU:
            val = r["reached"].get(s[0])
            parts.append(f"{s[0].split()[0]}={val:.0f}" if val is not None else f"{s[0].split()[0]}=--")
        print(f"    {label:36s} " + " ".join(parts))

    print("\n[6] Hidden field test (rho=0.90, tail=0.75, field bias=0.94)")
    print(f"{'Mode':36s} {'RobZero':>8s} {'RobCross':>8s} {'RobDyn':>7s} {'RobUsab':>8s} "
          f"{'UserP':>7s} {'UserLCB':>8s} {'HiddenGate':>10s}")
    print("-" * 104)
    for mode, label in modes:
        r = results[mode]
        he = hidden_eval(r["x"], mode)
        rh = he["rob_hidden"]
        print(f"{label:36s} {rh['zero']:8.3f} {rh['cross']:8.3f} {rh['dynamic']:7.3f} "
              f"{rh['usability']:8.3f} {he['user_p']:7.3f} {he['user_lcb']:8.3f} "
              f"{str(he['hidden_gate_pass']):>10s}")

    print("\n[7] Robustness decomposition at DFV-UR final state (stress rho=0.80 / 1.00)")
    fx = results["dfv_ur_full"]["x"]
    print(f"{'Variant':28s} {'Zero':>6s} {'Cross':>6s} {'Dyn':>6s} {'Usab':>6s} "
          f"{'Zero@1.0':>8s} {'AUC(0..1)':>10s}")
    print("-" * 76)
    for label, A, U in (("A=0.0, U=0.0 (no robust)", 0.0, 0.0),
                        ("A=1.0, U=0.0 (aug only)", 1.0, 0.0),
                        ("A=0.0, U=1.0 (user only)", 0.0, 1.0),
                        (f"A={fx.get('A',0):.2f}, U={fx.get('U',0):.2f} (final)", fx.get('A',0), fx.get('U',0))):
        y = dict(fx); y["A"] = A; y["U"] = U
        vals = [np.clip(true_nominal_success(m, y) - (
            (1 - TAIL_FRAC) * math.exp(-LAM[m] * A)
            + TAIL_FRAC * math.exp(-LAM[m] * (AUG_TAIL_EFF * A + U))
        ) * G0[m] * (STRESS_RHO ** QP[m]), 0.0, 1.0) for m in METRIC_NAMES]
        z1 = true_robust_success("zero", y, 1.0)
        rhos = np.linspace(0.0, 1.0, 21)
        ys_curve = np.array([true_robust_success("zero", y, float(r)) for r in rhos])
        auc = float(np.sum((ys_curve[1:] + ys_curve[:-1]) * 0.5 * np.diff(rhos)))
        print(f"{label:28s} {vals[0]:6.3f} {vals[1]:6.3f} {vals[2]:6.3f} {vals[3]:6.3f} "
              f"{z1:8.3f} {auc:10.3f}")

    print("\n[8] Conservative fallback ablation (DFV-UR final state, dynamic metric)")
    print(f"{'rho':>5s} {'SuccNoFB':>9s} {'SuccFB':>8s} {'SevNoFB':>8s} {'SevFB':>7s} {'Detect':>7s}")
    print("-" * 52)
    for rho in (0.8, 1.0):
        fb = fallback_eval(fx, rho)
        print(f"{rho:5.2f} {fb['success_no_fb']:9.3f} {fb['success_fb']:8.3f} "
              f"{fb['severe_no_fb']:8.3f} {fb['severe_fb']:7.3f} {fb['detect']:7.2f}")

    print("\n[9] Ablation summary at fixed DFV-UR final state")
    print(f"{'Variant':34s} {'StressZero':>10s} {'HiddenZero':>10s} {'UserLCB':>8s} {'GatePass':>9s}")
    print("-" * 78)
    for label, A, U in (("No robust training (A=U=0)", 0.0, 0.0),
                        ("Augmentation only (A=1,U=0)", 1.0, 0.0),
                        ("User feedback only (A=0,U=1)", 0.0, 1.0),
                        (f"Full DFV-UR (A={fx.get('A',0):.2f},U={fx.get('U',0):.2f})", fx.get('A',0), fx.get('U',0))):
        y = dict(fx); y["A"] = A; y["U"] = U
        sz = true_robust_success("zero", y, STRESS_RHO)
        hz = true_robust_success("zero", y, HIDDEN_RHO, hidden=True)
        n_field = int(round(0.4 * y.get("n_user", 0)))
        p_field = FIELD_BIAS_HIDDEN * true_robust_success("usability", y, 0.50, hidden=True)
        lcb = wilson_lcb(p_field, n_field) if n_field > 0 else 0.0
        print(f"{label:34s} {sz:10.3f} {hz:10.3f} {lcb:8.3f} "
              f"{str(sz >= 0.79 and hz >= 0.79 and lcb >= 0.75):>9s}")

    print("\n[Key takeaways]")
    max_mae = max(l.mae for l in rob_laws.values())
    min_r2 = min(l.r2 for l in rob_laws.values())
    print(f"  - Robust scaling law recovered q/lambda/g0 on grid; MAE <= {max_mae:.4f}, R2 >= {min_r2:.4f}")
    for label, r in seq_rows:
        nm = f"{r['naive_med']:.0f}" if (r['naive_rate'] > 0.01 and r['naive_med'] == r['naive_med']) else "-"
        lm = f"{r['lcb_med']:.0f}" if (r['lcb_rate'] > 0.01 and r['lcb_med'] == r['lcb_med']) else "-"
        print(f"  - User gate [{label}]: naive peeking pass={r['naive_rate']:.3f}, "
              f"anytime LCB pass={r['lcb_rate']:.3f}; median trials naive={nm}, LCB={lm}")
    print(f"  - Lab-only roadmap: {results['lab_only']['stage_reached']}/4 stages, cost={results['lab_only']['cost']:.1f}, "
          f"hidden gate pass={hidden_eval(results['lab_only']['x'], 'lab_only')['hidden_gate_pass']}")
    print(f"  - Robust-no-feedback roadmap: {results['robust_no_feedback']['stage_reached']}/4 stages, "
          f"cost={results['robust_no_feedback']['cost']:.1f}, "
          f"hidden gate pass={hidden_eval(results['robust_no_feedback']['x'], 'robust_no_feedback')['hidden_gate_pass']}")
    print(f"  - DFV-UR full roadmap: {results['dfv_ur_full']['stage_reached']}/4 stages, "
          f"cost={results['dfv_ur_full']['cost']:.1f}, "
          f"hidden gate pass={hidden_eval(fx, 'dfv_ur_full')['hidden_gate_pass']}, "
          f"latency={results['dfv_ur_full']['latency']:.2f}ms")
    hfull = hidden_eval(fx, 'dfv_ur_full')
    print(f"  - Hidden field at DFV-UR final: robust zero/cross/dyn/usab="
          f"{hfull['rob_hidden']['zero']:.3f}/{hfull['rob_hidden']['cross']:.3f}/"
          f"{hfull['rob_hidden']['dynamic']:.3f}/{hfull['rob_hidden']['usability']:.3f}, "
          f"user LCB={hfull['user_lcb']:.3f}")


if __name__ == "__main__":
    main()
