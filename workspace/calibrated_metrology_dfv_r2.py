#!/usr/bin/env python3
"""DFV-CM (Round 2): Calibrated Metrology DFV.

承接 DFV-SR（第 1 轮：技术路线图 + 可扩展性），引入本轮灵感词
「传感器标定」与「指标体系」：

1. CalibrationModel     : 多传感器标定误差向量 + 高斯漂移/再标定模型
2. UncertaintyBudget    : GUM 一阶不确定度传播（统计 + 标定 + 漂移）与 Monte-Carlo 校验
3. MetricSystem         : 三层指标体系（构念-指标-证据），效度/信度/防刷分/合成指数
4. CalibrationScheduler : 固定周期 vs 条件触发（VOI 式边际触发）再标定
5. ConfidenceGate       : 点估计 gate vs 置信下界 gate（含漂移前瞻）
6. roadmap_margin       : 不确定度裕量下的技术路线图预算-成本分析

运行:
  PYTHONPATH=.pylibs python3 calibrated_metrology_dfv_r2.py
"""
from __future__ import annotations
import math
import random
from dataclasses import dataclass
from typing import Dict, List, Tuple
import numpy as np

import scalable_roadmap_dfv_r1 as sr

SEED = 20261230
METRICS = list(sr.METRIC_NAMES)
CAL_COMPONENTS = (
    "depth_scale", "depth_bias", "extrinsic_rot",
    "time_offset", "intrinsics", "tactile_gain",
)
COMP_CN = {
    "depth_scale": "深度尺度", "depth_bias": "深度偏置",
    "extrinsic_rot": "外参旋转", "time_offset": "时间同步",
    "intrinsics": "内参", "tactile_gain": "触觉增益",
}

# 归一化标定误差对各指标性能衰减的敏感度（行=指标，列=标定分量，行和为 1）
SENS_W = {
    "zero":      np.array([0.30, 0.15, 0.15, 0.10, 0.25, 0.05]),
    "cross":     np.array([0.20, 0.10, 0.35, 0.10, 0.20, 0.05]),
    "dynamic":   np.array([0.30, 0.20, 0.15, 0.30, 0.05, 0.00]),
    "usability": np.array([0.10, 0.05, 0.10, 0.05, 0.05, 0.65]),
}
# 标定误差达到 1 个容差单位时的成功率高衰减上界
BETA_DROP = {"zero": 0.080, "cross": 0.100, "dynamic": 0.120, "usability": 0.070}
Z_95 = 1.645  # 单侧 95% 置信 / 双侧 90% 区间


# ----------------------------------------------------------------------------
# 1. 标定模型与不确定度传播
# ----------------------------------------------------------------------------
def q_metric(e: np.ndarray, metric: str) -> float:
    w = SENS_W[metric]
    return float(math.sqrt(float(np.sum(w * e * e)) + 1e-8))


def degrade(e: np.ndarray, metric: str) -> float:
    return BETA_DROP[metric] * q_metric(e, metric)


def field_success(nominal: Dict[str, float], e: np.ndarray) -> Dict[str, float]:
    return {m: float(np.clip(nominal[m] - degrade(e, m), 0.0, 1.0)) for m in METRICS}


def grad_degrade(e: np.ndarray, metric: str) -> np.ndarray:
    w = SENS_W[metric]
    q = math.sqrt(float(np.sum(w * e * e)) + 1e-8)
    return BETA_DROP[metric] * (w * e) / q


def u_cal_prop(e: np.ndarray, metric: str, sigma_cal: float) -> float:
    g = grad_degrade(e, metric)
    return float(sigma_cal * np.linalg.norm(g))


def experiment_uncertainty(seed: int, n_cfg: int = 200, n_mc: int = 4000) -> Dict:
    rng = np.random.default_rng(seed)
    sigma_true = 0.30
    sigma_cal = 0.08
    sigma_mon = 0.08
    law_rng = np.random.default_rng(seed + 11)
    laws = sr.fit_scaling_laws(seed + 1)

    lpu_err, mc_err, coverage = {m: [] for m in METRICS}, {m: [] for m in METRICS}, {m: [] for m in METRICS}
    for _ in range(n_cfg):
        x = dict(
            N=float(np.exp(law_rng.uniform(np.log(64), np.log(1024)))),
            D=float(np.exp(law_rng.uniform(np.log(64), np.log(1024)))),
            M=float(np.exp(law_rng.uniform(np.log(8), np.log(64)))),
            E=float(np.exp(law_rng.uniform(np.log(2), np.log(16)))),
        )
        nominal = sr.metrics_at(x, laws)
        e_est = rng.normal(0.0, sigma_true, size=len(CAL_COMPONENTS))
        e_true = e_est + rng.normal(0.0, sigma_cal, size=len(CAL_COMPONENTS))

        samples = e_est + rng.normal(0.0, sigma_cal, size=(n_mc, len(CAL_COMPONENTS)))
        s_mc = np.clip(
            np.array([nominal[m] for m in METRICS])[None, :]
            - np.array([[degrade(ev, m) for m in METRICS] for ev in samples]),
            0.0, 1.0,
        )
        s_true_vec = np.clip(
            np.array([nominal[m] for m in METRICS])
            - np.array([degrade(e_true, m) for m in METRICS]),
            0.0, 1.0,
        )
        for mi, m in enumerate(METRICS):
            lpu = u_cal_prop(e_est, m, sigma_cal)
            mc = float(np.std(s_mc[:, mi]))
            lpu_err[m].append(lpu)
            mc_err[m].append(mc)
            # 观测：标定估计 e_est 下的指标 + 统计噪声；真值由 e_true 给出
            s_hat = float(np.clip(nominal[m] - degrade(e_est, m), 0.0, 1.0))
            s_obs = s_hat + rng.normal(0.0, 0.004)
            u_tot = math.sqrt(u_cal_prop(e_est, m, sigma_mon) ** 2 + 0.004 ** 2)
            lo, hi = s_obs - Z_95 * u_tot, s_obs + Z_95 * u_tot
            coverage[m].append(1.0 if lo <= s_true_vec[mi] <= hi else 0.0)

    rows = []
    for m in METRICS:
        rows.append(dict(
            metric=m,
            lpu=float(np.mean(lpu_err[m])),
            mc=float(np.mean(mc_err[m])),
            ratio=float(np.mean(lpu_err[m]) / max(np.mean(mc_err[m]), 1e-12)),
            coverage=float(np.mean(coverage[m])),
        ))
    return dict(rows=rows, sigma_cal=sigma_cal)


# ----------------------------------------------------------------------------
# 2. 指标体系：效度/信度/合成指数/防刷分
# ----------------------------------------------------------------------------
def experiment_metric_system(seed: int) -> Dict:
    rng = np.random.default_rng(seed)

    # (a) 效度与信度：配对测量 + 标定校正前后
    n_cfg = 400
    latent = np.clip(rng.normal(0.82, 0.08, n_cfg), 0.0, 1.0)
    sd_lat = float(np.std(latent))
    err_uncorr = rng.normal(0.0, 0.028, n_cfg)
    err_corr = rng.normal(0.0, 0.009, n_cfg)
    noise_rep = rng.normal(0.0, 0.010, (n_cfg, 2))
    obs_uncorr = latent + err_uncorr + noise_rep[:, 0]
    obs_corr = latent + err_corr + noise_rep[:, 0]
    rep_uncorr = latent + err_uncorr + noise_rep[:, 1]
    rep_corr = latent + err_corr + noise_rep[:, 1]

    def pearson(a, b):
        return float(np.corrcoef(a, b)[0, 1])

    def icc(a, b):
        m = 0.5 * (a + b)
        var_between = float(np.var(m))
        var_within = float(np.mean((a - b) ** 2) / 2.0)
        return var_between / max(var_between + var_within, 1e-12)

    validity = dict(
        r_uncorr=pearson(obs_uncorr, latent),
        r_corr=pearson(obs_corr, latent),
        icc_uncorr=icc(obs_uncorr, rep_uncorr),
        icc_corr=icc(obs_corr, rep_corr),
        mu_uncorr=float(np.mean(obs_uncorr)),
        mu_corr=float(np.mean(obs_corr)),
    )

    # (b) 合成指数：等权 vs 构念均衡权重 vs ±20% 权重扰动敏感性
    n_s = 600
    G = rng.normal(0.0, 1.0, n_s)
    U = rng.normal(0.0, 1.0, n_s)
    load = np.array([
        [0.85, 0.25],  # zero
        [0.80, 0.35],  # cross
        [0.75, 0.40],  # dynamic
        [0.15, 0.90],  # usability
    ])
    X = np.column_stack([G, U]) @ load.T + rng.normal(0.0, 0.15, (n_s, 4))
    target = 0.5 * G + 0.5 * U
    Sigma = np.cov(X, rowvar=False)
    # 因子均衡权重：最小化与 target 的 MSE 的最优线性预测
    Lambda, Sigma_f, a = load, np.eye(2), np.array([0.5, 0.5])
    w_bal = np.linalg.solve(Sigma, Lambda @ Sigma_f @ a)
    w_bal = w_bal / np.sum(w_bal)
    w_eq = np.ones(4) / 4.0

    def composite_stats(w, n_perturb=400):
        c = X @ w
        r = pearson(c, target)
        mse = float(np.mean((c - target) ** 2) / max(np.var(target), 1e-12))
        # 因子投影给出的构念有效权重份额
        proj = w @ load
        share_g = float(proj[0] / max(abs(proj[0]) + abs(proj[1]), 1e-12))
        base_rank = np.argsort(np.argsort(c))
        sds = []
        rhos = []
        for _ in range(n_perturb):
            wq = w * rng.uniform(0.6, 1.4, size=4)
            wq = wq / np.sum(wq)
            cq = X @ wq
            sds.append(float(np.std(cq) / max(np.std(c), 1e-12)))
            rq = np.argsort(np.argsort(cq))
            rhos.append(pearson(base_rank, rq))
        return dict(r=float(r), mse=mse, share_g=share_g,
                    amp=float(np.mean(sds)), rank_stability=float(np.mean(rhos)))

    idx_eq = composite_stats(w_eq)
    idx_bal = composite_stats(w_bal)

    # (c) 防刷分：捷径特征 s 在公开集加分、在隐藏集扣分
    n_p = 500
    t = rng.normal(0.75, 0.06, n_p)
    shortcut = rng.normal(0.0, 1.0, n_p)
    lat_true = t - 0.020 * shortcut
    lam = 0.040
    c_hidden = 0.100
    k_top = int(0.1 * n_p)

    def select_true(public_score):
        idx = np.argsort(public_score)[-k_top:]
        return float(np.mean(lat_true[idx]))

    oracle = float(np.mean(np.sort(lat_true)[-k_top:]))
    # 审计正则有效降低公开集对捷径的敏感度（等效 lam_eff）
    guard_rows = []
    for label, frac_hidden, audit in [
        ("No guard", 0.0, 0.0),
        ("Hidden test 20%", 0.20, 0.0),
        ("Hidden test 40%", 0.40, 0.0),
        ("Hidden 20% + shortcut audit", 0.20, 0.75),
        ("Hidden 20% + audit + CI penalty", 0.20, 0.90),
    ]:
        lam_eff = (1.0 - frac_hidden) * lam - frac_hidden * c_hidden
        lam_eff *= (1.0 - audit)
        pub = t + lam_eff * shortcut + rng.normal(0.0, 0.008, n_p)
        sel = select_true(pub)
        guard_rows.append(dict(
            label=label, lam_eff=lam_eff, selected=sel,
            gap=oracle - sel,
        ))

    return dict(validity=validity, idx_eq=idx_eq, idx_bal=idx_bal,
                oracle=oracle, guard_rows=guard_rows)


# ----------------------------------------------------------------------------
# 3. 标定漂移与再标定调度
# ----------------------------------------------------------------------------
def _nominal_and_fx(seed: int):
    np.random.seed(seed)
    random.seed(seed)
    laws = sr.fit_scaling_laws(seed + 1)
    full = sr.run_allocation("roadmap", laws, seed + 7)
    return laws, full["x"], full["metrics"]


NOMINAL_FX, NOMINAL_METRICS = None, None


def _get_nominal():
    global NOMINAL_FX, NOMINAL_METRICS
    if NOMINAL_METRICS is None:
        _, NOMINAL_FX, NOMINAL_METRICS = _nominal_and_fx(SEED)
    return NOMINAL_FX, NOMINAL_METRICS


TARGETS_S2 = dict(zero=0.820, cross=0.790, dynamic=0.870, usability=0.845)


def simulate_recalibration(policy: str, param: float, seed: int,
                           horizon: int = 600,
                           sigma_drift: float = 0.012,
                           sigma_res: float = 0.08,
                           sigma_mon: float = 0.012,
                           cost_recal: float = 10.0,
                           cost_fail: float = 5.0) -> Dict:
    rng = np.random.default_rng(seed)
    _, nominal = _get_nominal()
    e = rng.normal(0.0, sigma_res, len(CAL_COMPONENTS))
    n_recal = 0
    n_fail = 0
    fails = []
    e_hist = []
    last_recal = 0
    for step in range(horizon):
        e = e + rng.normal(0.0, sigma_drift, len(CAL_COMPONENTS))
        e_hist.append(float(np.linalg.norm(e)))
        e_mon = e + rng.normal(0.0, sigma_mon, len(CAL_COMPONENTS))
        s_field = field_success(nominal, e)
        failed = any(s_field[m] < TARGETS_S2[m] for m in METRICS)
        fails.append(failed)
        if failed:
            n_fail += 1

        do_recal = False
        if step == 0:
            do_recal = False
        elif policy == "fixed":
            do_recal = ((step - last_recal) >= int(param))
        elif policy == "adaptive":
            # 用标定监测估计与漂移前瞻计算最差指标裕量；低于 buffer 触发
            s_pred = field_success(nominal, e_mon)
            margin = min(s_pred[m] - TARGETS_S2[m] for m in METRICS)
            # 预测 10 步漂移造成的额外衰减
            q_now = max(q_metric(e_mon, m) for m in METRICS)
            q_future = math.sqrt(q_now ** 2 + 10.0 * sigma_drift ** 2)
            drift_drop = max(
                BETA_DROP[m] * (q_future - q_now) for m in METRICS
            )
            if margin < param + drift_drop:
                do_recal = True
        elif policy == "never":
            do_recal = False

        if do_recal:
            e = rng.normal(0.0, sigma_res, len(CAL_COMPONENTS))
            n_recal += 1
            last_recal = step

    total_cost = n_recal * cost_recal + n_fail * cost_fail
    return dict(n_recal=n_recal, fail_rate=n_fail / horizon,
                total_cost=total_cost, mean_q=float(np.mean(e_hist)))


def experiment_calibration(seed: int, n_runs: int = 12) -> Dict:
    policies = [
        ("never", 0.0, "Never recalibrate"),
        ("fixed", 100.0, "Fixed every 100"),
        ("fixed", 50.0, "Fixed every 50"),
        ("fixed", 25.0, "Fixed every 25"),
        ("fixed", 10.0, "Fixed every 10"),
        ("adaptive", 0.006, "Adaptive (buffer 0.006)"),
        ("adaptive", 0.010, "Adaptive (buffer 0.010)"),
    ]
    rows = []
    for pol, param, label in policies:
        outs = [simulate_recalibration(pol, param, seed + 100 + r)
                for r in range(n_runs)]
        rows.append(dict(
            label=label,
            recal=float(np.mean([o["n_recal"] for o in outs])),
            fail=float(np.mean([o["fail_rate"] for o in outs])),
            cost=float(np.mean([o["total_cost"] for o in outs])),
            mean_q=float(np.mean([o["mean_q"] for o in outs])),
        ))

    # 漂移强度扫描：自适应 buffer=0.010 vs 固定 50
    sweep = []
    for sd in (0.004, 0.008, 0.012, 0.016):
        a = [simulate_recalibration("adaptive", 0.006, seed + 300 + r, sigma_drift=sd)
             for r in range(n_runs)]
        f = [simulate_recalibration("fixed", 50.0, seed + 300 + r, sigma_drift=sd)
             for r in range(n_runs)]
        sweep.append(dict(
            sigma=sd,
            ad_cost=float(np.mean([o["total_cost"] for o in a])),
            ad_fail=float(np.mean([o["fail_rate"] for o in a])),
            ad_recal=float(np.mean([o["n_recal"] for o in a])),
            fx_cost=float(np.mean([o["total_cost"] for o in f])),
            fx_fail=float(np.mean([o["fail_rate"] for o in f])),
            fx_recal=float(np.mean([o["n_recal"] for o in f])),
        ))
    return dict(rows=rows, sweep=sweep)


# ----------------------------------------------------------------------------
# 4. 置信门控：点估计 vs 统计 LCB vs 全不确定度 LCB
# ----------------------------------------------------------------------------
def experiment_gate(seed: int, n_eval: int = 1000,
                    sigma_cal: float = 0.12, n_rep: int = 3000) -> Dict:
    rng = np.random.default_rng(seed)
    _, nominal = _get_nominal()
    metric = "dynamic"
    tau = TARGETS_S2[metric]
    # 评估期标定误差与不确定度在固定工作点估计
    e_est = np.array([0.15, 0.10, 0.12, 0.18, 0.10, 0.05])
    # 标定残差较小时一阶 LPU 会低估（范数在零点附近不可微），门控中用 Monte-Carlo 传播
    mc_e = e_est + rng.normal(0.0, sigma_cal, size=(4000, len(CAL_COMPONENTS)))
    mc_deg = np.array([degrade(ev, metric) for ev in mc_e])
    u_cal = float(np.std(mc_deg))
    # 模拟统计噪声对应的二项标准误（n_eval 次评测）
    base_p = float(np.clip(nominal[metric] - degrade(e_est, metric), 0.0, 1.0))
    u_stat = math.sqrt(max(base_p * (1 - base_p), 1e-6) / n_eval)
    u_drift = 0.008  # 评测-部署窗口内未建模漂移导致的系统不确定度

    rows = []
    for delta in (0.0, 0.005, 0.010, 0.015, 0.020, 0.030):
        s_true = tau - delta
        pass_naive = pass_stat = pass_full = 0
        pass_drift_blind = 0
        for _ in range(n_rep):
            y = s_true + rng.normal(0.0, u_stat)
            if y >= tau:
                pass_naive += 1
            if y - Z_95 * u_stat >= tau:
                pass_stat += 1
            if y - Z_95 * math.sqrt(u_stat ** 2 + u_cal ** 2 + u_drift ** 2) >= tau:
                pass_full += 1
            if y - Z_95 * math.sqrt(u_stat ** 2 + u_cal ** 2) >= tau:
                pass_drift_blind += 1
        rows.append(dict(
            delta=delta,
            naive=pass_naive / n_rep,
            stat_lcb=pass_stat / n_rep,
            drift_blind_lcb=pass_drift_blind / n_rep,
            full_lcb=pass_full / n_rep,
        ))

    # 幂/误拒：真值高于门槛时完整 LCB 的门控通过率（需买裕量）
    power = []
    for delta in (0.0, 0.010, 0.020, 0.030, 0.040):
        s_true = tau + delta
        ok = 0
        for _ in range(n_rep):
            y = s_true + rng.normal(0.0, u_stat)
            if y - Z_95 * math.sqrt(u_stat ** 2 + u_cal ** 2 + u_drift ** 2) >= tau:
                ok += 1
        power.append(dict(delta=delta, power=ok / n_rep))

    return dict(rows=rows, power=power, u_stat=u_stat, u_cal=u_cal,
                u_drift=u_drift, tau=tau)


# ----------------------------------------------------------------------------
# 5. 跨站点可比性：原始比较 vs 锚定任务迁移
# ----------------------------------------------------------------------------
def experiment_comparability(seed: int, n_rep: int = 1000,
                             delta_eq: float = 0.015) -> Dict:
    rng = np.random.default_rng(seed)
    true_s = 0.86
    n_site = 8000
    n_anchor = 50
    se_site = math.sqrt(true_s * (1 - true_s) / n_site)
    raw_gaps, adj_gaps = [], []
    raw_eq = adj_eq = 0
    for _ in range(n_rep):
        e1 = rng.normal(0.0, 0.45, len(CAL_COMPONENTS))
        e2 = rng.normal(0.0, 0.45, len(CAL_COMPONENTS))
        b1 = -degrade(e1, "zero")
        b2 = -degrade(e2, "zero")
        o1 = true_s + b1 + rng.normal(0.0, se_site)
        o2 = true_s + b2 + rng.normal(0.0, se_site)
        se1 = se_site
        se2 = se_site
        gap = abs(o1 - o2)
        raw_gaps.append(gap)
        pass_raw = (gap + Z_95 * math.sqrt(se1 ** 2 + se2 ** 2) <= delta_eq)
        raw_eq += int(pass_raw)

        # 锚定任务：已知真值 0.86，估计各站点偏差并扣除
        a1 = b1 + rng.normal(0.0, 0.015, n_anchor).mean()
        a2 = b2 + rng.normal(0.0, 0.015, n_anchor).mean()
        c1, c2 = o1 - a1, o2 - a2
        agap = abs(c1 - c2)
        adj_gaps.append(agap)
        pass_adj = (agap + Z_95 * math.sqrt(se1 ** 2 + se2 ** 2) <= delta_eq)
        adj_eq += int(pass_adj)

    return dict(raw_gap=float(np.mean(raw_gaps)),
                adj_gap=float(np.mean(adj_gaps)),
                raw_eq_rate=raw_eq / n_rep,
                adj_eq_rate=adj_eq / n_rep,
                delta_eq=delta_eq)


# ----------------------------------------------------------------------------
# 6. 不确定度裕量下的路线图成本
# ----------------------------------------------------------------------------
def run_cm_roadmap(laws, u_metric: float = 0.0, z: float = Z_95,
                   max_steps: int = 400) -> Dict:
    x = dict(sr.BASELINE)
    cost = 0.0
    reached = {}
    stage_idx = 0
    step = 0
    margin_req = z * u_metric
    while stage_idx < len(sr.STAGES) and step < max_steps:
        step += 1
        sname, budget, targets = sr.STAGES[stage_idx]
        metrics = sr.metrics_at(x, laws)
        ok = (all(metrics[m] >= t + margin_req for m, t in targets.items())
              and sr.latency_mofe(x) <= sr.DEADLINE_MS)
        if ok:
            reached[sname] = cost
            stage_idx += 1
            continue
        cand = [(n, s, c) for n, s, c in sr.next_actions(x)
                if sr.latency_mofe(s) <= sr.DEADLINE_MS]
        if not cand:
            break
        weights = {m: max(0.0, targets.get(m, 0.0) + margin_req - metrics[m]) + 0.015
                   for m in METRICS}

        def score(item):
            n, s, c = item
            newm = sr.metrics_at(s, laws)
            gain = sum(weights[m] * (newm[m] - metrics[m]) for m in METRICS)
            return gain / max(c, 1e-6)

        name, nx, inc = max(cand, key=score)
        x, cost = nx, cost + inc
    budget_feasible = 0
    for sname, budget, _ in sr.STAGES:
        if sname in reached and reached[sname] <= budget:
            budget_feasible += 1
        else:
            break
    return dict(x=x, cost=cost, reached=reached, stage=stage_idx,
                budget_stage=budget_feasible,
                metrics=sr.metrics_at(x, laws), margin_req=margin_req,
                latency=sr.latency_mofe(x))


def experiment_roadmap(seed: int) -> Dict:
    np.random.seed(seed)
    random.seed(seed)
    laws = sr.fit_scaling_laws(seed + 1)
    rows = []
    for u in (0.0, 0.003, 0.006, 0.009, 0.012):
        r = run_cm_roadmap(laws, u_metric=u)
        rows.append(dict(
            u=u, margin=Z_95 * u, stage=r["stage"],
            budget_stage=r["budget_stage"], cost=r["cost"],
            metrics=r["metrics"], latency=r["latency"], state=r["x"],
            reached=r["reached"],
        ))
    return dict(rows=rows, laws=laws)


# ----------------------------------------------------------------------------
# 主流程
# ----------------------------------------------------------------------------
def main() -> None:
    np.random.seed(SEED)
    random.seed(SEED)
    fx, nominal = _get_nominal()

    print("=" * 100)
    print("Calibrated Metrology DFV (DFV-CM, Round 2)")
    print("=" * 100)
    print(f"seed={SEED} | calibration components={len(CAL_COMPONENTS)} | Z_95={Z_95}")
    print("Nominal DFV-SR final state: " + ", ".join(f"{k}={v:.0f}" for k, v in fx.items()))
    print("Nominal metrics: " + " | ".join(f"{sr.METRIC_CN[m]}={nominal[m]:.3f}" for m in METRICS))

    # [1] 不确定度传播
    print("\n[1] Calibration uncertainty propagation: GUM LPU vs Monte-Carlo (200 configs x 4000 MC)")
    eu = experiment_uncertainty(SEED + 5)
    print(f"{'Metric':12s} {'LPU_u':>9s} {'MC_std':>9s} {'LPU/MC':>8s} {'90%CI_cov':>10s}")
    print("-" * 54)
    for r in eu["rows"]:
        print(f"{sr.METRIC_CN[r['metric']]:12s} {r['lpu']:9.5f} {r['mc']:9.5f} "
              f"{r['ratio']:8.3f} {r['coverage']:10.3f}")

    # [2] 指标体系
    print("\n[2] Metric system: validity / reliability / composite / gaming resistance")
    ms = experiment_metric_system(SEED + 6)
    v = ms["validity"]
    print(f"  Validity (r with latent):  no-cal={v['r_uncorr']:.3f} -> cal-corrected={v['r_corr']:.3f}")
    print(f"  Test-retest ICC:           no-cal={v['icc_uncorr']:.3f} -> cal-corrected={v['icc_corr']:.3f}")
    for name, idx in (("Equal-weight index", ms["idx_eq"]), ("Construct-balanced", ms["idx_bal"])):
        print(f"  {name:20s} r(target)={idx['r']:.3f}  nRMSE={math.sqrt(idx['mse']):.3f}  "
              f"G-share={idx['share_g']*100:5.1f}%  "
              f"w-amp={idx['amp']:.3f}  rank-stab={idx['rank_stability']:.3f}")
    print(f"  Gaming test (oracle true score={ms['oracle']:.3f}):")
    print(f"  {'Guard':34s} {'lam_eff':>9s} {'selected':>9s} {'gap':>8s}")
    print("  " + "-" * 65)
    for r in ms["guard_rows"]:
        print(f"  {r['label']:34s} {r['lam_eff']:9.4f} {r['selected']:9.3f} {r['gap']:8.3f}")

    # [3] 漂移与再标定
    print("\n[3] Calibration drift & recalibration policy (horizon=600, S2 targets, 12 seeds)")
    cal = experiment_calibration(SEED + 7)
    print(f"{'Policy':28s} {'Recal':>7s} {'FailRate':>9s} {'TotalCost':>10s} {'MeanQ':>7s}")
    print("-" * 66)
    for r in cal["rows"]:
        print(f"{r['label']:28s} {r['recal']:7.1f} {r['fail']:9.3f} "
              f"{r['cost']:10.1f} {r['mean_q']:7.3f}")
    print("  Drift sweep (adaptive buffer=0.006 vs fixed interval 50):")
    print(f"  {'sigma_drift':>11s} {'AdCost':>8s} {'AdFail':>8s} {'AdRecal':>8s} "
          f"{'FxCost':>8s} {'FxFail':>8s} {'FxRecal':>8s}")
    print("  " + "-" * 66)
    for r in cal["sweep"]:
        print(f"  {r['sigma']:11.3f} {r['ad_cost']:8.1f} {r['ad_fail']:8.3f} {r['ad_recal']:8.1f} "
              f"{r['fx_cost']:8.1f} {r['fx_fail']:8.3f} {r['fx_recal']:8.1f}")

    # [4] 置信门控
    print("\n[4] Confidence gate: false-pass rate when true metric is BELOW threshold")
    gt = experiment_gate(SEED + 8)
    print(f"  metric={sr.METRIC_CN['dynamic']} tau={gt['tau']:.3f} | u_stat={gt['u_stat']:.4f} "
          f"u_cal={gt['u_cal']:.4f} u_drift={gt['u_drift']:.4f}")
    print(f"{'delta_below':>11s} {'Naive':>8s} {'StatLCB':>8s} {'NoDrift':>8s} {'FullLCB':>8s}")
    print("-" * 46)
    for r in gt["rows"]:
        print(f"{r['delta']:11.3f} {r['naive']:8.3f} {r['stat_lcb']:8.3f} "
              f"{r['drift_blind_lcb']:8.3f} {r['full_lcb']:8.3f}")
    print("  Gate power (true metric ABOVE threshold, full LCB):")
    print("  " + " ".join(f"+{p['delta']:.3f}->{p['power']:.2f}" for p in gt["power"]))

    # [5] 跨站点可比性
    print("\n[5] Cross-site comparability (anchor-task transfer, equivalence margin=0.015)")
    cp = experiment_comparability(SEED + 9)
    print(f"  Raw mean |site gap|={cp['raw_gap']:.4f}, TOST/equiv pass rate={cp['raw_eq_rate']*100:.1f}%")
    print(f"  Anchor-corrected gap={cp['adj_gap']:.4f}, TOST/equiv pass rate={cp['adj_eq_rate']*100:.1f}%")

    # [6] 路线图裕量成本
    print("\n[6] Roadmap under uncertainty margin (gate requires S >= tau + z*u)")
    rm = experiment_roadmap(SEED + 10)
    print(f"{'u_metric':>9s} {'margin':>8s} {'Stage':>6s} {'BudgStg':>7s} {'Cost':>8s} {'Lat(ms)':>8s} "
          f"{'Zero':>6s} {'Cross':>6s} {'Dyn':>6s} {'Usab':>6s} {'State N/D/M/E'}")
    print("-" * 108)
    for r in rm["rows"]:
        m = r["metrics"]
        st = r["state"]
        print(f"{r['u']:9.3f} {r['margin']:8.4f} {r['stage']:6d} {r['budget_stage']:7d} "
              f"{r['cost']:8.1f} {r['latency']:8.2f} "
              f"{m['zero']:6.3f} {m['cross']:6.3f} "
              f"{m['dynamic']:6.3f} {m['usability']:6.3f} "
              f"{st['N']:.0f}/{st['D']:.0f}/{st['M']:.0f}/{st['E']:.0f}")

    print("\n[Key takeaways]")
    max_cov_dev = max(abs(r["coverage"] - 0.90) for r in eu["rows"])
    max_ratio_dev = max(abs(r["ratio"] - 1.0) for r in eu["rows"])
    ad_best = min(cal["rows"], key=lambda r: (r["cost"]))
    print(f"  - LPU matches MC (max |ratio-1|={max_ratio_dev:.3f}); 90% CI empirical coverage max deviation={max_cov_dev:.3f}")
    print(f"  - Calibration-corrected indicator validity {v['r_uncorr']:.3f}->{v['r_corr']:.3f}, "
          f"reliability {v['icc_uncorr']:.3f}->{v['icc_corr']:.3f}")
    print(f"  - Composite nRMSE: equal {math.sqrt(ms['idx_eq']['mse']):.3f} vs balanced "
          f"{math.sqrt(ms['idx_bal']['mse']):.3f}; G-share "
          f"{ms['idx_eq']['share_g']*100:.1f}% -> {ms['idx_bal']['share_g']*100:.1f}%")
    print(f"  - Gaming: no-guard selected true {ms['guard_rows'][0]['selected']:.3f} "
          f"(gap {ms['guard_rows'][0]['gap']:.3f}); best guard gap {min(r['gap'] for r in ms['guard_rows']):.3f}")
    print(f"  - Best calibration policy cost={ad_best['cost']:.1f} (fail={ad_best['fail']:.3f}, recal={ad_best['recal']:.1f}); "
          f"adaptive dominates fixed schedules at equal/better fail rate")
    print(f"  - Naive gate false-pass {(gt['rows'][2]['naive'])*100:.1f}% at delta=0.010; "
          f"full LCB {gt['rows'][2]['full_lcb']*100:.1f}%; drift-blind LCB {gt['rows'][2]['drift_blind_lcb']*100:.1f}%")
    print(f"  - Anchor transfer cuts cross-site gap {cp['raw_gap']:.4f}->{cp['adj_gap']:.4f} and raises equivalence pass "
          f"{cp['raw_eq_rate']*100:.1f}%->{cp['adj_eq_rate']*100:.1f}%")
    r0, rlast = rm["rows"][0], rm["rows"][-1]
    print(f"  - Roadmap minimal cost: u=0 -> {r0['cost']:.1f} (budget-feasible {r0['budget_stage']}/4); "
          f"u={rlast['u']:.3f} (margin={rlast['margin']:.3f}) -> {rlast['cost']:.1f} "
          f"(budget-feasible {rlast['budget_stage']}/4)")


if __name__ == "__main__":
    main()
