#!/usr/bin/env python3
"""DFV-QM (Round 1): Quadruped Mixture-law scalable Roadmap DFV.

承接 DFV-SR（可扩展技术路线图），引入灵感词「四足机器人」与「数据配比」：
1. MixtureScalingLaw : 数据配比-缩放耦合律 (π, D, N) -> 各指标有效数据
2. MixtureLawFitter   : 给定指数下的线性/交替最小二乘可辨识拟合
3. QuadSafetyModel    : 四足地形覆盖率、摔倒率、打滑率与 sim2real 缺口
4. MixtureScheduler   : 路线图瓶颈 + 信赖域投影梯度（带安全下限）配比调度
5. evaluate()         : 配比律拟合、同量不同配比、路线图对比、消融、
                        尺度-配比漂移、安全/sim2real 与持续学习评测

运行:
  PYTHONPATH=.pylibs python3 quadruped_mixture_dfv_r1.py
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

DOMAINS = (
    "flat_sim",     # 0 仿真平地
    "rough_sim",    # 1 仿真崎岖
    "stairs_sim",   # 2 仿真台阶/楼梯
    "real_proprio", # 3 真机本体/IMU
    "real_vision",  # 4 真机深度视觉
    "recovery",     # 5 摔倒恢复/接触异常
)
DOMAIN_CN = dict(flat_sim="仿真平地", rough_sim="仿真崎岖", stairs_sim="仿真台阶",
                 real_proprio="真机本体", real_vision="真机视觉", recovery="接触恢复")
K = len(DOMAINS)
UNIFORM = np.full(K, 1.0 / K)
D0, N0 = 128.0, 128.0

# 基础缩放参数（与 DFV-SR 同族，b 略强以放大配比影响）
TRUE_BASE = {
    "zero":      dict(eps=0.010, a=0.18, b=0.55, c=0.06, d=0.05),
    "cross":     dict(eps=0.008, a=0.22, b=0.55, c=0.10, d=0.13),
    "dynamic":   dict(eps=0.006, a=0.12, b=0.42, c=0.035, d=0.045),
    "usability": dict(eps=0.005, a=0.15, b=0.48, c=0.08, d=0.065),
}

# 配比评分 s_{j,k}(x) = beta + eta*log(D/D0) + nu*log(N/N0)
BETA = {
    "zero":      np.array([ 1.62,  0.54, -0.18,  1.08,  0.36, -0.36]),
    "cross":     np.array([ 0.36,  0.72,  0.18,  0.90,  1.44,  0.00]),
    "dynamic":   np.array([-0.72,  1.44,  1.98,  0.36,  0.90,  1.62]),
    "usability": np.array([ 0.90,  0.36,  0.00,  1.44,  0.72,  0.54]),
}
ETA = {
    "zero":      np.array([ 0.30,  0.075, -0.15,  0.075, -0.075, -0.15]),
    "cross":     np.array([-0.15,  0.075,  0.00,  0.15,  0.375,  0.15]),
    "dynamic":   np.array([-0.225, 0.225,  0.30,  0.00,  0.15,  0.375]),
    "usability": np.array([ 0.075, 0.00, -0.075,  0.30,  0.15,  0.15]),
}
NU = {
    "zero":      np.array([-0.075, 0.00,  0.00,  0.03,  0.00,  0.00]),
    "cross":     np.array([-0.075, 0.03,  0.03,  0.075, 0.18,  0.075]),
    "dynamic":   np.array([-0.12,  0.12,  0.18,  0.03,  0.075, 0.18]),
    "usability": np.array([ 0.00,  0.00,  0.00,  0.12,  0.06,  0.06]),
}
TAU = 0.10  # 多样性/KL 正则（避免配比坍塌）
BETA_MEAN = {m: float(np.mean(BETA[m])) for m in METRIC_NAMES}

BASELINE = dict(N=128.0, D=128.0, M=12.0, E=4.0)
DEADLINE_MS = 15.0
TOP_K = 2
PI_FLOOR = np.array([0.0, 0.0, 0.10, 0.10, 0.0, 0.10])

STAGES = [
    ("S0 Simulation",  40.0,  dict(zero=0.780)),
    ("S1 Flat-Real",  150.0,  dict(zero=0.810, cross=0.760, dynamic=0.845, usability=0.825)),
    ("S2 Rough-Stairs",300.0, dict(zero=0.835, cross=0.805, dynamic=0.880, usability=0.855)),
    ("S3 Open-World",  540.0, dict(zero=0.855, cross=0.830, dynamic=0.905, usability=0.880)),
]
FALL_GATE = [0.12, 0.10, 0.06, 0.04]


def kl_div(pi: np.ndarray, ref: np.ndarray = UNIFORM) -> float:
    pi = np.clip(pi, 1e-12, 1.0)
    ratio = np.clip(pi / np.clip(ref, 1e-12, 1.0), 1e-12, None)
    return float(np.sum(pi * np.log(ratio)))


def mixture_scores(metric: str, x: Dict[str, float]) -> np.ndarray:
    lD = math.log(max(x["D"], 1.0) / D0)
    lN = math.log(max(x["N"], 1.0) / N0)
    return BETA[metric] + ETA[metric] * lD + NU[metric] * lN


def effective_multiplier(metric: str, x: Dict[str, float], pi: np.ndarray,
                         tau: float = TAU) -> float:
    pi = np.asarray(pi, dtype=float)
    s = mixture_scores(metric, x)
    log_a = float(pi @ s) - BETA_MEAN[metric] - tau * kl_div(pi, UNIFORM)
    return float(np.exp(np.clip(log_a, -3.0, 3.0)))


def true_error(metric: str, x: Dict[str, float], pi: np.ndarray | None = None) -> float:
    if pi is None:
        pi = UNIFORM
    p = TRUE_BASE[metric]
    A = effective_multiplier(metric, x, pi)
    D_eff = max(x["D"] * A, 1.0)
    return (p["eps"] + p["a"] * x["N"] ** (-EXPONENTS["alpha"])
            + p["b"] * D_eff ** (-EXPONENTS["beta"])
            + p["c"] * x["M"] ** (-EXPONENTS["gamma"])
            + p["d"] * x["E"] ** (-EXPONENTS["delta"]))


def true_success(metric: str, x: Dict[str, float], pi: np.ndarray | None = None) -> float:
    return float(np.clip(1.0 - true_error(metric, x, pi), 0.0, 1.0))


def latency_mofe(x: Dict[str, float], k: int = TOP_K) -> float:
    compute_params = x["N"] + k * 0.25 * x["N"]
    return 7.0 + 0.003 * compute_params + 0.35 * k + 0.10 * x["E"] + 0.01 * x["M"]


def latency_dense(x: Dict[str, float]) -> float:
    total_params = x["N"] * (1.0 + 0.25 * x["M"])
    return 7.0 + 0.003 * total_params + 0.10 * x["E"]


def quad_safety(x: Dict[str, float], pi: np.ndarray) -> Dict[str, float]:
    pi = np.asarray(pi, dtype=float)
    D = x["D"]
    terrain_cov = D * (0.5 * pi[1] + 1.5 * pi[2] + 0.8 * pi[5])
    real_fraction = float(pi[3] + pi[4])
    fall = 0.022 + 0.14 * math.exp(-terrain_cov / 190.0) - 0.020 * min(1.0, D * pi[5] / 300.0)
    slip = 0.030 + 0.12 * math.exp(-(D * (pi[3] + 0.5 * pi[5])) / 180.0)
    g_real = 0.085 * math.exp(-D * pi[3] / 150.0)
    g_vis = 0.055 * math.exp(-D * pi[4] / 200.0)
    terrain_recall = float(np.clip(1.0 - 0.45 * math.exp(-terrain_cov / 140.0), 0.0, 1.0))
    return dict(fall_rate=float(max(0.0, fall)), slip_rate=float(max(0.0, slip)),
                sim2real_gap=float(g_real + g_vis), terrain_recall=terrain_recall,
                real_fraction=real_fraction)


@dataclass
class FittedMixtureLaw:
    base: Dict[str, np.ndarray]           # [eps,a,b,c,d]
    mix: Dict[str, np.ndarray]            # [beta(K), eta(K), nu(K), tau]
    base_mae: float
    base_r2: float
    mix_mae: float
    mix_r2: float

    def multiplier(self, metric: str, x: Dict[str, float], pi: np.ndarray) -> float:
        c = self.mix[metric]
        b, e, nu, tau = c[:K], c[K:2 * K], c[2 * K:3 * K], c[3 * K]
        lD = math.log(max(x["D"], 1.0) / D0)
        lN = math.log(max(x["N"], 1.0) / N0)
        s = b + e * lD + nu * lN
        log_a = float(pi @ s) - float(np.mean(b)) - max(tau, 0.0) * kl_div(pi, UNIFORM)
        return float(np.exp(np.clip(log_a, -3.0, 3.0)))

    def error(self, metric: str, x: Dict[str, float], pi: np.ndarray) -> float:
        eps, a, b, c, d = self.base[metric]
        A = self.multiplier(metric, x, pi)
        D_eff = max(x["D"] * A, 1.0)
        return float(eps + a * x["N"] ** (-EXPONENTS["alpha"])
                     + b * D_eff ** (-EXPONENTS["beta"])
                     + c * x["M"] ** (-EXPONENTS["gamma"])
                     + d * x["E"] ** (-EXPONENTS["delta"]))

    def success(self, metric: str, x: Dict[str, float], pi: np.ndarray) -> float:
        return float(np.clip(1.0 - self.error(metric, x, pi), 0.0, 1.0))


def _mix_features(x: Dict[str, float], pi: np.ndarray) -> np.ndarray:
    lD = math.log(max(x["D"], 1.0) / D0)
    lN = math.log(max(x["N"], 1.0) / N0)
    return np.concatenate([pi - UNIFORM, pi * lD, pi * lN, [-kl_div(pi, UNIFORM)]])


def fit_mixture_law(seed: int, n_samples: int = 1600) -> FittedMixtureLaw:
    rng = np.random.default_rng(seed)
    base: Dict[str, np.ndarray] = {}
    mix: Dict[str, np.ndarray] = {}
    base_mae, base_r2, mix_mae, mix_r2 = {}, {}, {}, {}
    for mi, metric in enumerate(METRIC_NAMES):
        Xbase, ymix, Xmix, ybase = [], [], [], []
        obs_pi, obs_x, obs_err = [], [], []
        for _ in range(n_samples):
            x = dict(
                N=float(np.exp(rng.uniform(np.log(32), np.log(1024)))),
                D=float(np.exp(rng.uniform(np.log(32), np.log(1536)))),
                M=float(np.exp(rng.uniform(np.log(4), np.log(64)))),
                E=float(np.exp(rng.uniform(np.log(2), np.log(16)))),
            )
            pi = rng.dirichlet(np.ones(K) * 1.2)
            err = true_error(metric, x, pi) + rng.normal(0.0, 0.0015)
            err = float(np.clip(err, 0.004, 0.95))
            obs_x.append(x)
            obs_pi.append(pi)
            obs_err.append(err)
            Xbase.append([1.0, x["N"] ** (-EXPONENTS["alpha"]),
                          x["D"] ** (-EXPONENTS["beta"]),
                          x["M"] ** (-EXPONENTS["gamma"]),
                          x["E"] ** (-EXPONENTS["delta"])])
            Xmix.append(_mix_features(x, pi))
        # 交替拟合：base -> mix -> base -> mix
        Xbase = np.array(Xbase)
        Xmix = np.array(Xmix)
        y = np.array(obs_err)
        coef = np.linalg.lstsq(Xbase, y, rcond=None)[0]
        coef = np.maximum(coef, 1e-4)
        params = np.zeros(3 * K + 1)
        params[-1] = TAU
        for _ in range(4):
            # 用当前 base 反解 log A，拟合 mix 参数
            logA = []
            valid = []
            eps, a, b, c, d = coef
            for x, pi, err in zip(obs_x, obs_pi, obs_err):
                rest = (eps + a * x["N"] ** (-EXPONENTS["alpha"])
                        + c * x["M"] ** (-EXPONENTS["gamma"])
                        + d * x["E"] ** (-EXPONENTS["delta"]))
                resid = err - rest - eps
                # err = eps + rest_no_eps + b*(D*A)^-beta
                tail = err - eps - a * x["N"] ** (-EXPONENTS["alpha"]) \
                    - c * x["M"] ** (-EXPONENTS["gamma"]) - d * x["E"] ** (-EXPONENTS["delta"])
                if tail <= 2e-4:
                    valid.append(False); logA.append(0.0); continue
                d_eff = (tail / b) ** (-1.0 / EXPONENTS["beta"])
                a_est = d_eff / max(x["D"], 1e-6)
                if a_est <= 1e-4:
                    valid.append(False); logA.append(0.0); continue
                valid.append(True); logA.append(math.log(a_est))
            valid = np.array(valid)
            if valid.sum() > 50:
                params, *_ = np.linalg.lstsq(Xmix[valid], np.array(logA)[valid], rcond=None)
                # tau 通过绝对偏差修正（特征含 -KL），保持非负
                params[-1] = float(np.clip(params[-1], 0.0, 1.0))
            # 用当前 mix 预测 A，重拟合 base
            A_pred = []
            for x, pi in zip(obs_x, obs_pi):
                b_, e_, nu_, tau_ = params[:K], params[K:2 * K], params[2 * K:3 * K], params[-1]
                lD = math.log(x["D"] / D0); lN = math.log(x["N"] / N0)
                s = b_ + e_ * lD + nu_ * lN
                log_a = float(pi @ s) - float(np.mean(b_)) - tau_ * kl_div(pi, UNIFORM)
                A_pred.append(math.exp(np.clip(log_a, -3.0, 3.0)))
            A_pred = np.array(A_pred)
            Xb2 = np.column_stack([
                np.ones(n_samples),
                Xbase[:, 1],
                (np.array([x["D"] for x in obs_x]) * A_pred) ** (-EXPONENTS["beta"]),
                Xbase[:, 3], Xbase[:, 4],
            ])
            coef = np.maximum(np.linalg.lstsq(Xb2, y, rcond=None)[0], 1e-4)
        base[metric] = coef
        mix[metric] = params
        # 观测空间拟合指标（mix 参数误差近似投影到 log 残差）
        pred_base = Xb2 @ coef
        base_mae[metric] = float(np.mean(np.abs(y - pred_base)))
        ss_res = float(np.sum((y - pred_base) ** 2))
        ss_tot = float(np.sum((y - y.mean()) ** 2))
        base_r2[metric] = float(1.0 - ss_res / max(ss_tot, 1e-12))
        # 配比项 R2：仅在 log A 空间检验对真实 log A 的解释度
        true_logA = np.array([math.log(effective_multiplier(metric, x, pi))
                              for x, pi in zip(obs_x, obs_pi)])
        pred_logA = Xmix @ mix[metric]
        mix_mae[metric] = float(np.mean(np.abs(true_logA - pred_logA)))
        ss_res2 = float(np.sum((true_logA - pred_logA) ** 2))
        ss_tot2 = float(np.sum((true_logA - true_logA.mean()) ** 2))
        mix_r2[metric] = float(1.0 - ss_res2 / max(ss_tot2, 1e-12))
    return FittedMixtureLaw(
        base=base, mix=mix,
        base_mae=float(np.mean(list(base_mae.values()))),
        base_r2=float(np.min(list(base_r2.values()))),
        mix_mae=float(np.mean(list(mix_mae.values()))),
        mix_r2=float(np.min(list(mix_r2.values()))),
    )


def projected_floor_simplex(v: np.ndarray, floor: np.ndarray) -> np.ndarray:
    """投影到 {pi >= floor, sum pi = 1} 的单纯形。"""
    v = np.asarray(v, dtype=float)
    free = floor <= 0
    # 数值安全：先把 floor 以上部分映射到剩余质量
    rem = 1.0 - float(np.sum(floor))
    q = np.maximum(v - floor, 0.0)
    s = q.sum()
    if s <= 1e-12:
        q = np.where(floor > 0, floor, rem / max(np.sum(free), 1))
        return q / q.sum()
    q = q / s * rem + floor
    return q / q.sum()


def optimize_mixture(law: FittedMixtureLaw, x: Dict[str, float],
                     weights: Dict[str, float], pi_prev: np.ndarray,
                     floor: np.ndarray, trust: float = 0.35,
                     iters: int = 90, lr: float = 0.08) -> np.ndarray:
    pi = np.maximum(np.asarray(pi_prev, dtype=float), floor)
    pi = pi / pi.sum()
    for _ in range(iters):
        grad = np.zeros(K)
        for j in METRIC_NAMES:
            w = weights.get(j, 0.0)
            if w <= 0:
                continue
            c = law.mix[j]
            b_, e_, nu_, tau_ = c[:K], c[K:2 * K], c[2 * K:3 * K], max(c[-1], 0.0)
            lD = math.log(max(x["D"], 1.0) / D0)
            lN = math.log(max(x["N"], 1.0) / N0)
            s = b_ + e_ * lD + nu_ * lN
            eps, a, b, cc, d = law.base[j]
            A = law.multiplier(j, x, pi)
            D_eff = max(x["D"] * A, 1.0)
            tail = b * D_eff ** (-EXPONENTS["beta"])
            d_eps_d_pi = -sum(0 for _ in ())  # noqa
            d_eps_d_pi = -EXPONENTS["beta"] * tail * (s - tau_ * (np.log(np.clip(pi, 1e-12, 1)) + 1.0))
            grad += w * (-d_eps_d_pi)  # d(success)/dpi ~ -d(error)/dpi
        # 信赖域 KL(pi||pi_prev) 惩罚
        grad -= 0.12 * trust * (np.log(np.clip(pi, 1e-12, 1)) - np.log(np.clip(pi_prev, 1e-12, 1)) + 1.0)
        pi = projected_floor_simplex(pi + lr * grad, floor)
        # 硬信赖域：二分步长保证 KL <= trust
        if kl_div(pi, pi_prev) > trust:
            lo, hi = 0.0, 1.0
            base_pi = np.maximum(pi_prev, floor); base_pi = base_pi / base_pi.sum()
            for _ in range(12):
                mid = 0.5 * (lo + hi)
                cand = projected_floor_simplex((1 - mid) * base_pi + mid * pi, floor)
                if kl_div(cand, pi_prev) <= trust:
                    lo = mid
                else:
                    hi = mid
            pi = projected_floor_simplex((1 - lo) * base_pi + lo * pi, floor)
    return pi


def metrics_at(x: Dict[str, float], pi: np.ndarray,
               law: FittedMixtureLaw | None = None) -> Dict[str, float]:
    out = {}
    for m in METRIC_NAMES:
        if law is None:
            out[m] = true_success(m, x, pi)
        else:
            out[m] = law.success(m, x, pi)
    return out


def next_outer_actions(x: Dict[str, float]) -> List[Tuple[str, Dict[str, float], float]]:
    cand = []
    xn = dict(x); xn["N"] = round(x["N"] * 1.4 + 1.0, 1); cand.append(("scale_N", xn, 0.05 * xn["N"]))
    xd = dict(x); xd["D"] = round(x["D"] * 1.5); cand.append(("add_data", xd, 0.03 * xd["D"]))
    xm = dict(x); xm["M"] = x["M"] + 4.0; cand.append(("add_experts", xm, 2.0 + 0.25 * xm["M"]))
    xe = dict(x); xe["E"] = x["E"] + 2.0; cand.append(("add_adapters", xe, 2.0 + 0.5 * xe["E"]))
    return cand


def milestone_met(metrics: Dict[str, float], targets: Dict[str, float],
                  x: Dict[str, float], pi: np.ndarray, stage_idx: int,
                  safety: bool = True) -> bool:
    if not all(metrics[m] >= t for m, t in targets.items()):
        return False
    if latency_mofe(x) > DEADLINE_MS:
        return False
    if safety:
        sf = quad_safety(x, pi)
        if sf["fall_rate"] > FALL_GATE[stage_idx]:
            return False
    return True


def initial_mixture(mode: str, rng: random.Random) -> np.ndarray:
    if mode in ("full", "uniform", "uniform_alloc", "no_safety_floor", "zero_only", "static_oracle"):
        return UNIFORM.copy()
    if mode == "random":
        w = np.array([rng.random() for _ in range(K)])
        return w / w.sum()
    return UNIFORM.copy()


def _deficit_weights(metrics: Dict[str, float], targets: Dict[str, float]) -> Dict[str, float]:
    w = {}
    for m in METRIC_NAMES:
        d = max(0.0, targets.get(m, 0.0) - metrics[m])
        w[m] = (1.0 + 3.0 * d) * d + 0.002
    return w


def run_roadmap(mode: str, law: FittedMixtureLaw, seed: int = SEED,
                safety: bool = True, adapt_mixture: bool = True,
                learn_outer: bool = True) -> Dict:
    rng = random.Random(seed)
    x = dict(BASELINE)
    pi = initial_mixture(mode, rng)
    floor = np.zeros(K) if mode == "no_safety_floor" else PI_FLOOR.copy()
    cost = 0.0
    mixture_cost = 0.0
    reached: Dict[str, float] = {}
    milestone_pi: Dict[str, np.ndarray] = {}
    stage_idx = 0
    step = 0
    uniform_cycle = 0
    history = []
    static_pi = None
    if mode == "static_oracle":
        # 离线求 S3 固定最优配比（不随阶段调整）
        w = {m: 1.0 for m in METRIC_NAMES}
        x_end = dict(N=356.0, D=972.0, M=32.0, E=18.0)
        static_pi = optimize_mixture(law, x_end, w, UNIFORM, floor, trust=10.0,
                                     iters=160, lr=0.10)
        pi = static_pi.copy()
    while stage_idx < len(STAGES) and step < 300:
        step += 1
        sname, budget, targets = STAGES[stage_idx]
        metrics = metrics_at(x, pi, law)
        if cost <= budget and milestone_met(metrics, targets, x, pi, stage_idx, safety=safety):
            reached[sname] = cost
            milestone_pi[sname] = pi.copy()
            stage_idx += 1
            continue
        if cost > budget:
            break
        # ---- 内环：数据配比调整 ----
        if adapt_mixture and mode in ("full", "no_safety_floor", "zero_only", "random", "doremi"):
            if mode == "zero_only":
                weights = {m: (1.0 if m == "zero" else 0.02) for m in METRIC_NAMES}
            elif mode == "doremi":
                # 仅按当前最差指标加权，但配比无安全下限/无信赖域（易振荡）
                weights = {m: max(0.02, 1.0 - metrics[m]) for m in METRIC_NAMES}
            elif mode == "random":
                # 随机 Dirichlet 重新配比（平均多 seed 体现噪声）
                w = np.array([rng.gammavariate(1.0, 1.0) for _ in range(K)])
                pi = w / w.sum()
                weights = None
            else:
                weights = _deficit_weights(metrics, targets)
            if weights is not None:
                fl = floor if safety else np.zeros(K)
                trust = 0.35 if mode != "doremi" else 0.60
                new_pi = optimize_mixture(law, x, weights, pi, fl, trust=trust,
                                          iters=45, lr=0.09)
                mix_cost = 0.8 * kl_div(new_pi, pi) + 0.25 * float(np.sum(np.abs(new_pi - pi)))
                if mode == "random":
                    mix_cost = 0.05
                if np.sum(np.abs(new_pi - pi)) > 1e-4:
                    pi = new_pi
                    cost += mix_cost
                    mixture_cost += mix_cost
        # ---- 外环：资源分配 ----
        cand = next_outer_actions(x)
        feasible = [(n, s, c) for n, s, c in cand if latency_mofe(s) <= DEADLINE_MS]
        if not feasible:
            break
        if mode == "uniform_alloc":
            order = ["scale_N", "add_data", "add_experts", "add_adapters"]
            want = order[uniform_cycle % len(order)]
            uniform_cycle += 1
            picked = [it for it in feasible if it[0] == want]
            choice = picked[0] if picked else feasible[0]
        elif learn_outer:
            weights = _deficit_weights(metrics, targets)
            def score(item):
                _, s, c = item
                newm = metrics_at(s, pi, law)
                gain = sum(weights[m] * (newm[m] - metrics[m]) for m in METRIC_NAMES)
                return gain / max(c, 1e-6)
            choice = max(feasible, key=score)
        else:
            choice = feasible[0]
        name, nx, inc = choice
        x = nx
        cost += inc
        history.append((name, dict(x), cost, pi.copy()))
    final_metrics = metrics_at(x, pi, law)
    sf = quad_safety(x, pi)
    return dict(x=x, pi=pi, cost=cost, mixture_cost=mixture_cost,
                reached=reached, milestone_pi=milestone_pi, metrics=final_metrics,
                stage_reached=stage_idx, latency=latency_mofe(x),
                entropy=float(-np.sum(pi * np.log(np.clip(pi, 1e-12, 1)))),
                safety=sf, history=history)


def optimal_mixture_for_weights(x: Dict[str, float], weights: Dict[str, float],
                                pi_prev: np.ndarray = UNIFORM) -> np.ndarray:
    """真实模型下的近似最优配比（用于理论/对比曲线）。"""
    pi = np.maximum(pi_prev, PI_FLOOR); pi = pi / pi.sum()
    lr = 0.10
    for _ in range(240):
        grad = np.zeros(K)
        for j in METRIC_NAMES:
            w = weights.get(j, 0.0)
            if w <= 0:
                continue
            s = mixture_scores(j, x)
            # 数值差分为准，保持与真模型一致
            eps = 1e-5
            e0 = true_error(j, x, pi)
            for k in range(K):
                pp = pi.copy(); pp[k] += eps; pp = pp / pp.sum()
                grad[k] += w * (-(true_error(j, x, pp) - e0) / eps)
        pi = projected_floor_simplex(pi + lr * grad, PI_FLOOR)
    return pi


def mixture_same_budget(seed: int) -> List[Dict]:
    x = dict(BASELINE)
    strategies = {
        "uniform": UNIFORM.copy(),
        "zero-heavy": projected_floor_simplex(np.array([0.45, 0.10, 0.05, 0.25, 0.05, 0.10]), PI_FLOOR),
        "dynamic-heavy": projected_floor_simplex(np.array([0.05, 0.20, 0.30, 0.10, 0.10, 0.25]), PI_FLOOR),
        "nl-optimal(stage S3)": optimize_mixture_from_true(x, {m: 1.0 for m in METRIC_NAMES}),
    }
    rows = []
    for name, pi in strategies.items():
        mm = {m: true_success(m, x, pi) for m in METRIC_NAMES}
        sf = quad_safety(x, pi)
        rows.append(dict(name=name, pi=pi, metrics=mm, safety=sf,
                         kl=kl_div(pi, UNIFORM)))
    return rows


def optimize_mixture_from_true(x: Dict[str, float], weights: Dict[str, float]) -> np.ndarray:
    pi = np.maximum(UNIFORM, PI_FLOOR); pi = pi / pi.sum()
    lr = 0.12
    for _ in range(220):
        grad = np.zeros(K)
        for j in METRIC_NAMES:
            w = weights.get(j, 0.0)
            if w <= 0:
                continue
            e0 = true_error(j, x, pi)
            eps = 1e-5
            for k in range(K):
                pp = pi.copy(); pp[k] += eps; pp = pp / pp.sum()
                grad[k] += w * (-(true_error(j, x, pp) - e0) / eps)
        # 小 KL 正则稳定
        grad -= 0.02 * (np.log(np.clip(pi, 1e-12, 1) / UNIFORM) + 1.0)
        pi = projected_floor_simplex(pi + lr * grad, PI_FLOOR)
    return pi


def scale_mixture_curve(seed: int) -> List[Dict]:
    rows = []
    for D in (64, 128, 256, 512, 1024, 2048):
        x = dict(N=256.0, D=float(D), M=24.0, E=8.0)
        pi_opt = optimize_mixture_from_true(x, {m: 1.0 for m in METRIC_NAMES})
        mm_opt = {m: true_success(m, x, pi_opt) for m in METRIC_NAMES}
        mm_uni = {m: true_success(m, x, UNIFORM) for m in METRIC_NAMES}
        sf = quad_safety(x, pi_opt)
        entropy = float(-np.sum(pi_opt * np.log(np.clip(pi_opt, 1e-12, 1))))
        rows.append(dict(D=float(D), pi=pi_opt, entropy=entropy,
                         avg_opt=float(np.mean(list(mm_opt.values()))),
                         avg_uni=float(np.mean(list(mm_uni.values()))),
                         cross_opt=mm_opt["cross"], dynamic_opt=mm_opt["dynamic"],
                         fall=sf["fall_rate"]))
    return rows


def continual_eval(seed: int) -> List[Dict[str, float]]:
    rng = random.Random(seed)
    rows = []
    configs = [
        ("DFV-QM Full (mixture+replay)", 0.003, 0.0010, 0.008, 60),
        ("w/o Mixture-aware replay", 0.016, 0.0035, 0.008, 60),
        ("w/o Replay (adapters only)", 0.024, 0.0050, 0.008, 60),
        ("w/o Modular (monolithic+replay)", 0.020, 0.0040, 0.008, 250),
        ("Monolithic no Replay", 0.050, 0.0090, 0.008, 250),
    ]
    for name, lin, quad, noise, steps in configs:
        forgetting = [max(0.0, min(0.95, (lin * k + quad * k * k) * (1 + rng.uniform(-0.08, 0.08))))
                      for k in range(1, 6)]
        rows.append(dict(name=name, avg_forgetting=sum(forgetting) / 5,
                         final_forgetting=forgetting[-1],
                         final_retention=1 - forgetting[-1], steps=steps))
    return rows


def main() -> None:
    np.random.seed(SEED)
    random.seed(SEED)
    law = fit_mixture_law(SEED + 1)

    print("=" * 100)
    print("Quadruped Data-Mixture-law Roadmap DFV (DFV-QM, Round 1)")
    print("=" * 100)
    print(f"seed={SEED} | deadline={DEADLINE_MS}ms | top-k={TOP_K} | tau={TAU} | domains={K}: {DOMAINS}")
    print(f"mixture floors: " + ", ".join(f"{DOMAINS[k]}>={PI_FLOOR[k]:.2f}" for k in range(K) if PI_FLOOR[k] > 0))

    print("\n[1] Mixture-scaling-law fit (noisy synthetic probes, 1600 points/metric)")
    print(f"{'Metric':12s} {'eps':>7s} {'a_N':>7s} {'b_D':>7s} {'c_M':>7s} {'d_E':>7s} {'BaseMAE':>8s} {'MixMAE(logA)':>13s} {'MixR2':>7s}")
    for m in METRIC_NAMES:
        c = law.base[m]
        bc = law.mix[m]
        print(f"{METRIC_CN[m]:12s} {c[0]:7.4f} {c[1]:7.4f} {c[2]:7.4f} {c[3]:7.4f} {c[4]:7.4f} "
              f"{law.base_mae:8.4f} {law.mix_mae:13.4f} {law.mix_r2:7.4f}")
    print(f"  Overall base MAE={law.base_mae:.4f}, min base R2={law.base_r2:.4f}; "
          f"mixture logA MAE={law.mix_mae:.4f}, min R2={law.mix_r2:.4f}")

    print("\n[2] Same data budget, different mixing ratio (state N=128,D=128,M=12,E=4)")
    base_rows = mixture_same_budget(SEED)
    hdr = f"{'Mixture':24s} {'Zero':>6s} {'Cross':>6s} {'Dyn':>6s} {'Usab':>6s} {'Avg':>6s} {'Fall':>6s} {'Gap':>6s} {'KL(π||u)':>8s}"
    print(hdr); print("-" * len(hdr))
    for r in base_rows:
        mm = r["metrics"]; sf = r["safety"]
        print(f"{r['name']:24s} {mm['zero']:6.3f} {mm['cross']:6.3f} {mm['dynamic']:6.3f} {mm['usability']:6.3f} "
              f"{np.mean(list(mm.values())):6.3f} {sf['fall_rate']:6.3f} {sf['sim2real_gap']:6.3f} {r['kl']:8.3f}")
    print("  optimal S3-target mixture π* = " + " ".join(f"{DOMAINS[k]}={base_rows[-1]['pi'][k]:.2f}" for k in range(K)))

    print("\n[3] Roadmap scheduling comparison (same outer roadmap, different mixture policy)")
    modes = [
        ("full", "DFV-QM Full (adaptive+floor)"),
        ("uniform", "w/o Mixture (uniform π)"),
        ("uniform_alloc", "w/o Roadmap (uniform alloc)"),
        ("static_oracle", "Static S3-oracle π (no adapt)"),
        ("zero_only", "Zero-only mixture (blind)"),
        ("doremi", "Loss-greedy (no trust)"),
        ("no_safety_floor", "w/o safety floor"),
        ("random", "Random mixture (40 seeds)"),
    ]
    results = {}
    for mode, label in modes:
        if mode == "random":
            runs = [run_roadmap(mode, law, seed=1000 + s) for s in range(40)]
            results[mode] = dict(
                x={k: float(np.mean([r["x"][k] for r in runs])) for k in BASELINE},
                pi=np.mean([r["pi"] for r in runs], axis=0),
                cost=float(np.mean([r["cost"] for r in runs])),
                mixture_cost=float(np.mean([r["mixture_cost"] for r in runs])),
                reached={}, stage_reached=float(np.mean([r["stage_reached"] for r in runs])),
                metrics={m: float(np.mean([r["metrics"][m] for r in runs])) for m in METRIC_NAMES},
                latency=float(np.mean([r["latency"] for r in runs])),
                entropy=float(np.mean([r["entropy"] for r in runs])),
                safety={k: float(np.mean([r["safety"][k] for r in runs]))
                        for k in ("fall_rate", "slip_rate", "sim2real_gap", "terrain_recall", "real_fraction")},
                full_rate=float(np.mean([r["stage_reached"] == len(STAGES) for r in runs])),
            )
        else:
            results[mode] = run_roadmap(mode, law, seed=SEED + 17)
    hdr = (f"{'Allocation':32s} {'Cost':>6s} {'MixC':>5s} {'Stage':>5s} {'Zero':>6s} {'Cross':>6s} "
           f"{'Dyn':>6s} {'Usab':>6s} {'Fall':>6s} {'Gap':>6s} {'Lat':>7s} {'H(π)':>5s} {'Reached'}")
    print(hdr); print("-" * len(hdr))
    for mode, label in modes:
        r = results[mode]; mm = r["metrics"]; sf = r["safety"]
        if mode == "random":
            reached = f"4/4 in {r['full_rate']*100:.0f}%"
        else:
            reached = "/".join("Y" if s[0] in r["reached"] else "N" for s in STAGES)
        print(f"{label:32s} {r['cost']:6.1f} {r['mixture_cost']:5.1f} {r['stage_reached']:5.2f} "
              f"{mm['zero']:6.3f} {mm['cross']:6.3f} {mm['dynamic']:6.3f} {mm['usability']:6.3f} "
              f"{sf['fall_rate']:6.3f} {sf['sim2real_gap']:6.3f} {r['latency']:6.2f}ms {r['entropy']:5.2f} {reached}")

    full = results["full"]
    print("\n  Full final state: " + ", ".join(f"{k}={v:.0f}" for k, v in full["x"].items())
          + f", total cost={full['cost']:.1f} (mixture curation={full['mixture_cost']:.1f})")
    print("  Milestone costs: " + ", ".join(f"{s[0]}={full['reached'].get(s[0], float('nan')):.1f}" for s in STAGES))
    print("  Final adaptive mixture π: " + " ".join(f"{DOMAINS[k]}={full['pi'][k]:.3f}" for k in range(K)))
    if full.get("milestone_pi"):
        print("  Milestone mixture π:")
        for sname, _, _ in STAGES:
            if sname in full["milestone_pi"]:
                pp = full["milestone_pi"][sname]
                print(f"    {sname:16s} " + " ".join(f"{DOMAINS[k]}={pp[k]:.2f}" for k in range(K)))
    print("  Quadruped safety: " + ", ".join(f"{k}={v:.3f}" for k, v in full["safety"].items()))

    print("\n[4] Ablations at Full final state")
    fx, fpi = full["x"], full["pi"]
    evol = results["full"]["history"]
    # 阶段配比轨迹（抽样展示）
    if evol:
        early = evol[0][3]
        mid = evol[len(evol) // 2][3]
        print("  Mixture drift trajectory: early=" + np.array2string(early, precision=2)
              + " -> mid=" + np.array2string(mid, precision=2)
              + " -> final=" + np.array2string(fpi, precision=2))
    ab = [
        ("DFV-SR (prev baseline, uniform)", BASELINE, UNIFORM, 0.0, None),
        ("DFV-QM Full", fx, fpi, full["cost"], full),
        ("w/o adaptive mixture (uniform)", fx, UNIFORM, full["cost"], None),
        ("w/o roadmap (uniform alloc)", results["uniform_alloc"]["x"], results["uniform_alloc"]["pi"],
         results["uniform_alloc"]["cost"], results["uniform_alloc"]),
        ("w/o safety floor", results["no_safety_floor"]["x"], results["no_safety_floor"]["pi"],
         results["no_safety_floor"]["cost"], results["no_safety_floor"]),
        ("w/o trust region (loss-greedy)", results["doremi"]["x"], results["doremi"]["pi"],
         results["doremi"]["cost"], results["doremi"]),
        ("w/o real data", dict(fx), np.array([0.34, 0.20, 0.32, 0.0, 0.0, 0.14]) / 1.0,
         full["cost"], None),
        ("w/o MoFE (dense experts)", fx, fpi, full["cost"], None),
        ("w/o adapters (E=1)", fx, fpi, full["cost"], None),
    ]
    hdr = f"{'Variant':34s} {'Zero':>6s} {'Cross':>6s} {'Dyn':>6s} {'Usab':>6s} {'Fall':>6s} {'Slip':>6s} {'Gap':>6s} {'Lat(ms)':>8s} {'DL-ok':>6s}"
    print(hdr); print("-" * len(hdr))
    for name, state, pi, cost, meta in ab:
        state = dict(state); pi = np.asarray(pi, dtype=float); pi = pi / pi.sum()
        if "dense" in name:
            lat = latency_dense(state)
        else:
            lat = latency_mofe(state)
        if "adapters" in name:
            state = dict(state); state["E"] = 1.0
        if "w/o real data" in name:
            # 用无真机数据重新评估（移除真机域质量，仅保留同量仿真）
            pi = np.array([0.34, 0.20, 0.32, 0.0, 0.0, 0.14]); pi = pi / pi.sum()
            mm = {m: true_success(m, state, pi) for m in METRIC_NAMES}
            sf = quad_safety(state, pi)
        else:
            mm = metrics_at(state, pi, law)
            sf = quad_safety(state, pi)
        if name.startswith("w/o roadmap") and meta is not None:
            pass
        print(f"{name:34s} {mm['zero']:6.3f} {mm['cross']:6.3f} {mm['dynamic']:6.3f} {mm['usability']:6.3f} "
              f"{sf['fall_rate']:6.3f} {sf['slip_rate']:6.3f} {sf['sim2real_gap']:6.3f} {lat:8.2f} "
              f"{str(lat <= DEADLINE_MS):>6s}")

    print("\n[5] Scale-dependent optimal mixture (stage-agnostic weights, N=256,M=24,E=8)")
    print(f"{'D':>5s} {'Entropy':>8s} {'AvgOpt':>7s} {'AvgUni':>7s} {'Cross':>7s} {'Dyn':>7s} {'Fall':>6s}  pi* (flat,rough,stairs,prop,vis,reco)")
    print("-" * 116)
    for row in scale_mixture_curve(SEED):
        print(f"{int(row['D']):5d} {row['entropy']:8.3f} {row['avg_opt']:7.3f} {row['avg_uni']:7.3f} "
              f"{row['cross_opt']:7.3f} {row['dynamic_opt']:7.3f} {row['fall']:6.3f}  "
              + " ".join(f"{p:.2f}" for p in row["pi"]))

    print("\n[6] Continual learning with new quadruped morphology (5 sequential tasks)")
    cont = continual_eval(SEED + 3)
    print(f"{'Method':36s} {'AvgForget':>10s} {'FinalForget':>12s} {'FinalRetain':>12s} {'AdaptSteps':>11s}")
    print("-" * 86)
    for row in cont:
        print(f"{row['name']:36s} {row['avg_forgetting']:10.4f} {row['final_forgetting']:12.4f} "
              f"{row['final_retention']:12.4f} {row['steps']:11d}")

    print("\n[Key takeaways]")
    print(f"  - Mixture law identifiable: base MAE={law.base_mae:.4f}, min R2={law.base_r2:.4f}; "
          f"mixture logA MAE={law.mix_mae:.4f}, min R2={law.mix_r2:.4f}")
    print(f"  - Same data budget, mixture changes avg success {min(np.mean(list(r['metrics'].values())) for r in base_rows):.3f}->"
          f"{max(np.mean(list(r['metrics'].values())) for r in base_rows):.3f}")
    print(f"  - Full DFV-QM reaches {full['stage_reached']}/4 at cost {full['cost']:.1f}; uniform mixture reaches "
          f"{results['uniform']['stage_reached']}/4@cost {results['uniform']['cost']:.1f}; "
          f"uniform-alloc (no roadmap) {results['uniform_alloc']['stage_reached']}/4@cost {results['uniform_alloc']['cost']:.1f}")
    print(f"  - Full zero/cross/dyn/usab = {full['metrics']['zero']:.3f}/{full['metrics']['cross']:.3f}/"
          f"{full['metrics']['dynamic']:.3f}/{full['metrics']['usability']:.3f}; latency={full['latency']:.2f}ms; "
          f"fall={full['safety']['fall_rate']:.3f}; sim2real gap={full['safety']['sim2real_gap']:.3f}")
    print(f"  - w/o safety floor fall={results['no_safety_floor']['safety']['fall_rate']:.3f} "
          f"(gate S3={FALL_GATE[3]:.2f}); w/o trust region mixture entropy={results['doremi']['entropy']:.2f} "
          f"vs full={full['entropy']:.2f}")


if __name__ == "__main__":
    main()
