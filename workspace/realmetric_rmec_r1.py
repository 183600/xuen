#!/usr/bin/env python3
"""RME (Real-Metric-Evidence): 面向真机评测的指标校准与序贯认证
第 1 轮灵感循环产物（承接 Geo-Flex-GNN，灵感词：评测指标 / 真机评测）

核心模块:
1. SimRealCalibrator: 配对仿真-真机试验的控制变量估计器
2. EProcessCI: 基于 betting e-process 的随时有效置信序列 (anytime-valid)
3. RealMetricEvaluator: 分层指标 + 安全门控 + 序贯早停 + 策略选择
4. 合成真机实验: 比较 Naive 固定样本评测与 RME 序贯评测
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np

SEED = 20261230
THRESHOLD = 0.75
ALPHA = 0.10
N_MAX = 120
N_MIN = 8
GRID_N = 201


def norm_ppf(p: float) -> float:
    # Acklam 逆正态近似，避免依赖 scipy
    if p <= 0.0:
        return -math.inf
    if p >= 1.0:
        return math.inf
    a = [-3.969683028665376e+01, 2.209460984245205e+02,
         -2.759285104469687e+02, 1.383577518672690e+02,
         -3.066479806614716e+01, 2.506628277459239e+00]
    b = [-5.447609879822406e+01, 1.615858368580409e+02,
         -1.556989798598866e+02, 6.680131188771972e+01,
         -1.328068155288572e+01]
    c = [-7.784894002430293e-03, -3.223964580411365e-01,
         -2.400758277161838e+00, -2.549732539343734e+00,
         4.374664141464968e+00, 2.938163982698783e+00]
    d = [7.784695709041462e-03, 3.224671290700398e-01,
         2.445134137142996e+00, 3.754408661907416e+00]
    plow = 0.02425
    phigh = 1 - plow
    if p < plow:
        q = math.sqrt(-2 * math.log(p))
        return (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / \
               ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    if p > phigh:
        q = math.sqrt(-2 * math.log(1 - p))
        return -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / \
               ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    q = p - 0.5
    r = q * q
    return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q / \
           (((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1)


def correlated_bernoulli(p_real: float, p_sim: float, rho: float,
                         rng: np.random.Generator) -> Tuple[int, int]:
    """高斯 copula 生成配对的真机/仿真结果 (X, Y)."""
    z1 = rng.normal()
    z2 = rho * z1 + math.sqrt(max(1.0 - rho * rho, 0.0)) * rng.normal()
    x = int(z1 < norm_ppf(p_real))
    y = int(z2 < norm_ppf(p_sim))
    return x, y


@dataclass
class PolicySpec:
    name: str
    p_real: float
    p_sim: float
    rho: float = 0.75


class SimRealCalibrator:
    """配对控制变量估计: p_hat = mean(X) + beta * (mu_sim - mean(Y))."""
    def __init__(self, mu_sim: float):
        self.mu_sim = float(mu_sim)
        self.xs: List[int] = []
        self.ys: List[int] = []
        self.beta = 0.0

    def update(self, x: int, y: int) -> None:
        self.xs.append(int(x))
        self.ys.append(int(y))
        n = len(self.xs)
        if n >= 4:
            x = np.asarray(self.xs, dtype=float)
            y = np.asarray(self.ys, dtype=float)
            var_y = y.var(ddof=1)
            if var_y > 1e-9:
                beta_raw = float(np.cov(x, y, ddof=1)[0, 1] / var_y)
                beta_raw = float(np.clip(beta_raw, 0.0, 1.0))
                # 小样本收缩，防止早期噪声放大
                self.beta = beta_raw * n / (n + 8.0)

    def estimate(self) -> float:
        if not self.xs:
            return self.mu_sim
        x = np.asarray(self.xs, dtype=float)
        y = np.asarray(self.ys, dtype=float)
        est = float(x.mean() + self.beta * (self.mu_sim - y.mean()))
        return float(np.clip(est, 0.0, 1.0))

    def adjusted_sample(self, x: int, y: int) -> float:
        """用于 e-process 的有界校准样本 Z' in [0,1]（beta 可预测）."""
        z = x + self.beta * (self.mu_sim - y)
        return float((z + 1.0) / 3.0)


class EProcessCI:
    """网格 betting e-process 的随时有效置信序列.

    对每个候选 m, 零假设 H0: mu' <= m 的财富过程:
      W_t(m) = prod_i (1 + lambda_i(m) * (z_i - m))
    其中 z_i in [0,1], lambda_i in [0, 1/m] 可预测, 由 Ville 不等式给出
    P(存在 t: W_t(m) >= 1/alpha) <= alpha. 对称地给出上界.
    """
    def __init__(self, alpha: float = ALPHA, grid_n: int = GRID_N):
        self.alpha = alpha
        self.m = np.linspace(0.0, 1.0, grid_n)
        self.log_w_low = np.zeros_like(self.m)
        self.log_w_high = np.zeros_like(self.m)
        self.n = 0
        self.threshold = math.log(1.0 / alpha)

    def update(self, z: float) -> None:
        self.n += 1
        m = self.m
        # 预测式 lambda；限制在安全区(0, 1/m)内避免财富因子非正
        denom_low = np.maximum(m, 1e-3)
        lam_low = np.minimum(0.9 / denom_low, 0.6)
        denom_high = np.maximum(1.0 - m, 1e-3)
        lam_high = np.minimum(0.9 / denom_high, 0.6)
        # 下界检验: 证据支持 mu' > m
        with np.errstate(divide='ignore', invalid='ignore'):
            f_low = 1.0 + lam_low * (z - m)
        f_low = np.maximum(f_low, 1e-12)
        self.log_w_low += np.log(f_low)
        # 上界检验: 证据支持 mu' < m
        f_high = 1.0 + lam_high * (m - z)
        f_high = np.maximum(f_high, 1e-12)
        self.log_w_high += np.log(f_high)

    def bounds(self) -> Tuple[float, float]:
        """返回真机成功率 p 的置信下界/上界（映射回原尺度）."""
        rejected_low = self.log_w_low >= self.threshold
        # 下界 = 被拒绝的 m 的最大值 (mu' > m)
        if np.any(rejected_low):
            l_prime = float(self.m[rejected_low].max())
        else:
            l_prime = 0.0
        rejected_high = self.log_w_high >= self.threshold
        if np.any(rejected_high):
            u_prime = float(self.m[rejected_high].min())
        else:
            u_prime = 1.0
        # z' = (z+1)/3, 且 z 的均值等于 p，所以 p = 3 p' - 1
        lo = max(0.0, 3.0 * l_prime - 1.0)
        hi = min(1.0, 3.0 * u_prime - 1.0)
        if hi < lo:
            lo, hi = hi, lo
        return lo, hi


@dataclass
class EvalRecord:
    name: str
    trials: int = 0
    estimate: float = 0.0
    ci: Tuple[float, float] = (0.0, 1.0)
    decision: str = "undecided"
    sim_mean: float = 0.0
    unsafe: int = 0


class RealMetricEvaluator:
    """RME 序贯真机评测: 配对采样 -> CV 估计 -> e-process 认证 -> 早停."""
    def __init__(self, spec: PolicySpec, threshold: float = THRESHOLD,
                 alpha: float = ALPHA, n_max: int = N_MAX,
                 n_min: int = N_MIN, shield_margin: float = 0.02):
        self.spec = spec
        self.threshold = threshold
        self.n_max = n_max
        self.n_min = n_min
        self.shield_margin = shield_margin
        self.cal = SimRealCalibrator(mu_sim=spec.p_sim)
        self.ci = EProcessCI(alpha=alpha)
        self.record = EvalRecord(name=spec.name, sim_mean=spec.p_sim)
        self._xs: List[int] = []
        self._ys: List[int] = []

    def step(self, rng: np.random.Generator) -> bool:
        x, y = correlated_bernoulli(self.spec.p_real, self.spec.p_sim,
                                    self.spec.rho, rng)
        self.cal.update(x, y)
        self._xs.append(x)
        self._ys.append(y)
        z_prime = self.cal.adjusted_sample(x, y)
        self.ci.update(z_prime)
        self.record.trials += 1
        self.record.estimate = self.cal.estimate()
        lo, hi = self.ci.bounds()
        # 安全盾: 若上界明显低于阈值或观测到违规，直接判失败
        self.record.ci = (lo, hi)
        self.record.unsafe += int(x == 0)
        if self.record.trials >= self.n_min:
            if lo > self.threshold:
                self.record.decision = "pass"
                return True
            if hi < self.threshold:
                self.record.decision = "fail"
                return True
        if self.record.trials >= self.n_max:
            self.record.decision = "undecided"
            return True
        return False

    def run(self, rng: np.random.Generator) -> EvalRecord:
        while True:
            if self.step(rng):
                break
        return self.record


def wilson_ci(p: float, n: int, z: float = 1.96) -> Tuple[float, float]:
    if n == 0:
        return 0.0, 1.0
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return max(0.0, center - half), min(1.0, center + half)


def naive_evaluate(spec: PolicySpec, n: int, rng: np.random.Generator
                   ) -> EvalRecord:
    rec = EvalRecord(name=spec.name, sim_mean=spec.p_sim)
    xs = []
    for _ in range(n):
        x, _ = correlated_bernoulli(spec.p_real, spec.p_sim, spec.rho, rng)
        xs.append(x)
        rec.trials += 1
        rec.unsafe += int(x == 0)
    p_hat = float(np.mean(xs))
    lo, hi = wilson_ci(p_hat, n)
    rec.estimate = p_hat
    rec.ci = (lo, hi)
    rec.decision = "pass" if lo > THRESHOLD else ("fail" if hi < THRESHOLD
                                                  else "undecided")
    return rec


def run_experiment(n_runs: int = 200) -> Dict[str, float]:
    specs = [
        PolicySpec("P1_rigid", 0.60, 0.68, 0.75),
        PolicySpec("P2_mix",   0.78, 0.74, 0.75),
        PolicySpec("P3_soft",  0.92, 0.84, 0.75),
        PolicySpec("P4_innov", 0.86, 0.92, 0.70),
        PolicySpec("P5_noisy", 0.55, 0.45, 0.65),
    ]
    best_true = max(s.p_real for s in specs)
    rng = np.random.default_rng(SEED)

    stats = {
        "rme_trials": [], "naive_trials": [],
        "rme_mae": [], "naive_mae": [],
        "rme_regret": [], "naive_regret": [],
        "rme_certified": [], "rme_wrong_cert": [],
        "naive_wrong_cert": [],
        "rme_undecided": [],
    }
    for _ in range(n_runs):
        rme_recs = []
        for spec in specs:
            ev = RealMetricEvaluator(spec)
            rme_recs.append(ev.run(rng))
        naive_recs = [naive_evaluate(s, N_MAX, rng) for s in specs]

        for recs, prefix in ((rme_recs, "rme"), (naive_recs, "naive")):
            stats[f"{prefix}_trials"].append(
                float(np.mean([r.trials for r in recs])))
            stats[f"{prefix}_mae"].append(
                float(np.mean([abs(r.estimate - s.p_real)
                               for r, s in zip(recs, specs)])))
            # 选择: RME 用 LCB, Naive 用点估计
            if prefix == "rme":
                sel = max(range(len(specs)),
                          key=lambda i: (recs[i].ci[0], recs[i].estimate))
            else:
                sel = max(range(len(specs)),
                          key=lambda i: recs[i].estimate)
            stats[f"{prefix}_regret"].append(
                float(best_true - specs[sel].p_real))
            wrong = 0
            for rec, s in zip(recs, specs):
                true_pass = s.p_real > THRESHOLD
                if rec.decision == "pass" and not true_pass:
                    wrong += 1
                if rec.decision == "fail" and true_pass:
                    wrong += 1
            if prefix == "rme":
                stats["rme_wrong_cert"].append(float(wrong))
                stats["rme_undecided"].append(float(
                    sum(r.decision == "undecided" for r in recs)))
                stats["rme_certified"].append(float(
                    sum(r.decision != "undecided" for r in recs)))
            else:
                stats["naive_wrong_cert"].append(float(wrong))

    return {k: float(np.mean(v)) for k, v in stats.items()}


if __name__ == "__main__":
    res = run_experiment(n_runs=200)
    print("RME vs Naive 真机评测对比 (200 次蒙特卡洛重复, 5 个候选策略)")
    print(f"  Naive 每策略真机试验数: {res['naive_trials']:.1f}")
    print(f"  RME   每策略真机试验数: {res['rme_trials']:.1f} "
          f"(节省 {100*(1-res['rme_trials']/res['naive_trials']):.1f}%)")
    print(f"  Naive 成功率估计 MAE: {res['naive_mae']:.4f}")
    print(f"  RME   成功率估计 MAE: {res['rme_mae']:.4f}")
    print(f"  Naive 策略选择遗憾: {res['naive_regret']:.4f}")
    print(f"  RME   策略选择遗憾: {res['rme_regret']:.4f}")
    print(f"  Naive 错误认证策略数/轮: {res['naive_wrong_cert']:.3f}")
    print(f"  RME   错误认证策略数/轮: {res['rme_wrong_cert']:.3f}")
    print(f"  RME   已认证策略数/轮: {res['rme_certified']:.2f}, "
          f"未决 {res['rme_undecided']:.2f}")
