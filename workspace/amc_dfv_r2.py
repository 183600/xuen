#!/usr/bin/env python3
"""AMC-DFV (Round 2): Affective-Motion Coupled DFV.

承接 DFV-SR（第 1 轮：可扩展技术路线图 + 稀疏 MoFE + 缩放律），本轮引入
灵感词「情感计算」与「运动控制」，把 DFV-SR 从“按任务/规模规划”推进到
“按人的情感状态闭环调节运动，同时受舒适/安全约束”的 AMC-DFV：

  1. AffectObserver   : 多模态情感线索（运动学 + 交互信号）的 Kalman 后验
  2. UserAdapter      : 对用户偏好节奏 p 与舒适敏感度 s 的离散贝叶斯适配器
  3. AffectivePlanner : 情感-运动耦合的一步前瞻规划，带舒适机会约束
  4. SafetyFilter     : 后验风险超阈值时向保守运动基元回退的安全门
  5. evaluate()       : 主对比、观测噪声鲁棒性、消融、舒适预算扫描与路线图 gate

运行（纯标准库，无需第三方依赖）:
  python3 amc_dfv_r2.py --mode all
"""
from __future__ import annotations

import argparse
import math
import random
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

SEED = 20261230
T_STEPS = 10
N_USERS = 20
EPISODES_PER_USER = 24
U_GRID = [0.20, 0.30, 0.40, 0.50, 0.60, 0.70, 0.80, 0.90, 1.00]
P_GRID = [0.25, 0.35, 0.45, 0.55, 0.65, 0.75]
S_GRID = [0.70, 0.90, 1.10, 1.30]
OBS_SD = 0.12
Q_SD = 0.045
R_DECAY = 0.75
V_DECAY = 0.78
R_GAIN = 0.52
V_OVER = 0.30
V_STRESS = 0.14
V_UNDER = 0.10
R_LIMIT = 0.45
V_LIMIT = -0.35
RISK_BUDGET = 0.05
# 舒适/安全约束下的固定代理延迟（ms）：感知-流-锚定 13.9ms + 情感编码 0.8ms
LATENCY_NO_AFFECT = 13.9
LATENCY_AFFECT = 14.7
LATENCY_MAX = 15.0
# 路线图 S2 阶段 gate（与 DFV-SR 第 1 轮兼容）
GATE_SUCCESS = 0.72
GATE_VIOLATION = 0.02
GATE_SATISFACTION = 0.90


def clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def norm_cdf(z: float) -> float:
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def normal_sf(z: float) -> float:
    return 1.0 - norm_cdf(z)


@dataclass
class User:
    p: float          # preferred motion tempo / aggressiveness
    s: float          # affective comfort sensitivity


@dataclass
class Episode:
    difficulty: float
    r0: float
    v0: float
    obs_noise: List[Tuple[float, float]]
    proc_noise: List[Tuple[float, float]]
    obs_mask: List[bool]


def build_users(seed: int) -> List[User]:
    rng = random.Random(seed + 11)
    users = []
    for _ in range(N_USERS):
        users.append(User(
            p=rng.uniform(0.25, 0.75),
            s=rng.uniform(0.70, 1.30),
        ))
    return users


def build_episodes(seed: int, obs_sd: float) -> List[List[Episode]]:
    rng = random.Random(seed + 23)
    all_eps: List[List[Episode]] = []
    for _ in range(N_USERS):
        eps = []
        for _ in range(EPISODES_PER_USER):
            # 20% 低质量信号片段 + 每步 6% 异常尖峰（真实多模态情感线索常见）
            ep_scale = 2.2 if rng.random() < 0.20 else 1.0
            obs_noise = []
            obs_mask = []
            for _ in range(T_STEPS):
                spike = 3.0 if rng.random() < 0.06 else 1.0
                obs_noise.append((ep_scale * spike * rng.gauss(0.0, 1.0),
                                  ep_scale * spike * rng.gauss(0.0, 1.0)))
                obs_mask.append(rng.random() > 0.14)
            proc_noise = [(rng.gauss(0.0, 1.0), rng.gauss(0.0, 1.0))
                          for _ in range(T_STEPS)]
            eps.append(Episode(
                difficulty=rng.uniform(0.35, 0.85),
                r0=clamp(rng.gauss(0.10, 0.22), -0.60, 0.55),
                v0=clamp(rng.gauss(0.10, 0.22), -0.55, 0.65),
                obs_noise=obs_noise,
                proc_noise=proc_noise,
                obs_mask=obs_mask,
            ))
        all_eps.append(eps)
    return all_eps


def affect_step(r: float, v: float, u: float, p: float, s: float) -> Tuple[float, float]:
    """确定性子步：情感状态 (r,v) 在运动速度 u 下的转移。"""
    over = max(0.0, u - p)
    under = max(0.0, p - u)
    r_next = R_DECAY * r + R_GAIN * s * (u - p)
    v_next = (V_DECAY * v - V_OVER * s * over
              - V_STRESS * max(0.0, r - 0.15) + V_UNDER * under)
    return clamp(r_next, -1.0, 1.0), clamp(v_next, -1.0, 1.0)


def dynamics(r: float, v: float, u: float, p: float, s: float,
             nr: float, nv: float, q_sd: float = Q_SD) -> Tuple[float, float]:
    r_next, v_next = affect_step(r, v, u, p, s)
    r_next = clamp(r_next + q_sd * nr, -1.0, 1.0)
    v_next = clamp(v_next + q_sd * nv, -1.0, 1.0)
    return r_next, v_next


class UserAdapter:
    """离散贝叶斯后验 over (p,s)，从在线情感响应反推用户运动偏好/敏感度。"""

    def __init__(self):
        self.logw = [[0.0 for _ in S_GRID] for _ in P_GRID]
        self.weights = [[1.0 / (len(P_GRID) * len(S_GRID))
                         for _ in S_GRID] for _ in P_GRID]

    def _normalize(self):
        vals = []
        for i in range(len(P_GRID)):
            for j in range(len(S_GRID)):
                vals.append((self.logw[i][j], i, j))
        m = max(v for v, _, _ in vals)
        ws = []
        for lw, i, j in vals:
            w = math.exp(max(-60.0, lw - m))
            self.weights[i][j] = w
            ws.append((i, j, w))
        z = sum(w for _, _, w in ws) + 1e-12
        for i, j, w in ws:
            self.weights[i][j] = w / z

    def update(self, r_prev_hat: float, v_prev_hat: float,
               u_prev: float, obs_r: float, obs_v: float,
               obs_sd: float):
        """用上一状态的观测残差更新对 (p,s) 的置信度。"""
        lik_sd_r = math.sqrt(obs_sd * obs_sd + 0.14 * 0.14)
        lik_sd_v = math.sqrt(obs_sd * obs_sd + 0.16 * 0.16)
        rr = math.sqrt(Q_SD * Q_SD + 0.10 * 0.10)
        rv = math.sqrt(Q_SD * Q_SD + 0.12 * 0.12)
        for i, p in enumerate(P_GRID):
            for j, s in enumerate(S_GRID):
                over = max(0.0, u_prev - p)
                under = max(0.0, p - u_prev)
                r_pred, v_pred = affect_step(r_prev_hat, v_prev_hat, u_prev, p, s)
                er = (obs_r - r_pred) / lik_sd_r
                ev = (obs_v - v_pred) / lik_sd_v
                # 另加温和先验项，防止早期过度自信
                self.logw[i][j] += -0.5 * er * er - 0.5 * ev * ev - 0.001
        self._normalize()

    def moments(self) -> Tuple[float, float, float, float]:
        p_hat = s_hat = 0.0
        p2 = s2 = 0.0
        for i, p in enumerate(P_GRID):
            for j, s in enumerate(S_GRID):
                w = self.weights[i][j]
                p_hat += w * p
                s_hat += w * s
                p2 += w * p * p
                s2 += w * s * s
        return p_hat, s_hat, max(1e-6, p2 - p_hat * p_hat), max(1e-6, s2 - s_hat * s_hat)


class AffectObserver:
    """(r,v) 的对角 Kalman 后验 + 在线新息方差校准。

    实际情感线索存在低质量片段与尖峰，名义噪声方差会低估不确定性。
    通过新息残差的指数滑动平均在线校准观测方差，使后验协方差反映真实置信度。
    """

    def __init__(self, obs_sd: float):
        self.obs_var = obs_sd * obs_sd
        self.r_hat = 0.10
        self.v_hat = 0.12
        self.pr = 0.08
        self.pv = 0.08
        self.res_var_r = self.obs_var
        self.res_var_v = self.obs_var

    def noise_sd(self) -> float:
        return math.sqrt(max(self.obs_var, 0.5 * (self.res_var_r + self.res_var_v)))

    def update(self, obs_r: float, obs_v: float):
        er = obs_r - self.r_hat
        ev = obs_v - self.v_hat
        self.res_var_r = 0.85 * self.res_var_r + 0.15 * min(er * er, 4.0)
        self.res_var_v = 0.85 * self.res_var_v + 0.15 * min(ev * ev, 4.0)
        r_obs_var = max(self.obs_var, self.res_var_r)
        v_obs_var = max(self.obs_var, self.res_var_v)
        kr = self.pr / (self.pr + r_obs_var)
        kv = self.pv / (self.pv + v_obs_var)
        self.r_hat = clamp(self.r_hat + kr * (obs_r - self.r_hat), -1.0, 1.0)
        self.v_hat = clamp(self.v_hat + kv * (obs_v - self.v_hat), -1.0, 1.0)
        self.pr = (1.0 - kr) * self.pr
        self.pv = (1.0 - kv) * self.pv

    def predict(self, u_prev: float, p_hat: float, s_hat: float,
                p_var: float, s_var: float, use_param_unc: bool = True):
        r_next, v_next = affect_step(self.r_hat, self.v_hat, u_prev, p_hat, s_hat)
        var_r = (R_DECAY ** 2) * self.pr + Q_SD * Q_SD
        var_v = (V_DECAY ** 2) * self.pv + Q_SD * Q_SD
        if use_param_unc:
            # 参数后验不确定性向下一步预测方差传播
            cc = var_contrib(s_var, p_var, u_prev, p_hat, s_hat)
            var_r += (R_GAIN ** 2) * cc
            var_v += (V_OVER ** 2) * cc
        self.r_hat, self.v_hat = r_next, v_next
        self.pr, self.pv = max(1e-4, var_r), max(1e-4, var_v)


def var_contrib(s_var: float, p_var: float, u: float, p_hat: float, s_hat: float) -> float:
    # 近似 Var(s*(u-p)) ≈ s_var*(u-p_hat)^2 + s_hat^2*p_var
    return s_var * (u - p_hat) ** 2 + s_hat * s_hat * p_var


@dataclass
class PolicyConfig:
    use_affect: bool = True
    use_uncertainty: bool = True
    use_adapter: bool = True
    risk_budget: float = RISK_BUDGET
    fallback: str = "safe"   # safe / none
    oracle: bool = False
    name: str = "AMC-DFV"


def predict_action_effect(u: float, r: float, v: float, p: float, s: float) -> Tuple[float, float]:
    over = max(0.0, u - p)
    under = max(0.0, p - u)
    r2 = clamp(0.75 * r + 0.30 * s * (u - p), -1.0, 1.0)
    v2 = clamp(0.78 * v - 0.18 * s * over - 0.12 * max(0.0, r - 0.15) + 0.06 * under, -1.0, 1.0)
    return r2, v2


def choose_action(cfg: PolicyConfig,
                  r_hat: float, v_hat: float, sr: float, sv: float,
                  p_hat: float, s_hat: float, p_var: float, s_var: float,
                  difficulty: float, prev_u: float,
                  acc_sd_r: float, acc_sd_v: float) -> Tuple[float, float]:
    """返回 (u, p_risk)。带安全机会约束的一步前瞻运动选择。"""
    best_u = 0.50
    best_val = -1e18
    best_risk = 1.0
    safe_candidates = []
    free_best_risk = 0.0
    for u in U_GRID:
        r2, v2 = affect_step(r_hat, v_hat, u, p_hat, s_hat)
        if cfg.use_affect:
            progress = u * (1.0 - 0.45 * difficulty) * (1.0 - 0.35 * max(0.0, r2))
            stress = s_hat * (0.32 * u * u
                              + 0.25 * max(0.0, r2 - 0.15)
                              + 0.18 * max(0.0, -v2 - 0.05)
                              + 2.50 * (u - p_hat) ** 2)
        else:
            progress = u * (1.0 - 0.45 * difficulty)
            stress = 0.35 * u * u + 2.50 * (u - 0.50) ** 2
        jerk = abs(u - prev_u)
        if cfg.use_affect and cfg.use_uncertainty:
            # 参数不确定性额外传播到风险预测
            sr_eff = math.sqrt(sr * sr + (R_GAIN ** 2) * var_contrib(s_var, p_var, u, p_hat, s_hat))
            sv_eff = math.sqrt(sv * sv + (V_OVER ** 2) * var_contrib(s_var, p_var, u, p_hat, s_hat))
            pr_risk = normal_sf((R_LIMIT - r2) / max(1e-4, sr_eff))
            pv_risk = norm_cdf((V_LIMIT - v2) / max(1e-4, sv_eff))
            risk = clamp(pr_risk + pv_risk, 0.0, 1.0)
        elif cfg.use_affect:
            risk = 1.0 if (r2 > R_LIMIT or v2 < V_LIMIT) else 0.0
        else:
            risk = 0.0
        # 目标：任务推进 - 舒适代价 - 风险 - 抖动；安全约束在打分中显式体现
        score = 1.0 * progress - 1.0 * stress - 0.10 * jerk
        if cfg.use_affect and cfg.use_uncertainty:
            score -= 2.0 * risk
            if risk <= cfg.risk_budget:
                safe_candidates.append((score, u, risk))
        elif cfg.use_affect:
            score -= 1.5 * risk
        if score > best_val:
            best_val, best_u, best_risk = score, u, risk
            free_best_risk = risk
    overridden = False
    if cfg.use_affect and cfg.use_uncertainty and cfg.fallback == "safe":
        if safe_candidates:
            safe_candidates.sort(key=lambda t: t[0], reverse=True)
            if free_best_risk > cfg.risk_budget:
                overridden = True
            best_val, best_u, best_risk = safe_candidates[0]
        else:
            overridden = True
            # 无安全候选：选择风险最小的动作
            min_risk = 1e9
            for u in U_GRID:
                r2, v2 = affect_step(r_hat, v_hat, u, p_hat, s_hat)
                sr_eff = math.sqrt(sr * sr + (R_GAIN ** 2) * var_contrib(s_var, p_var, u, p_hat, s_hat))
                sv_eff = math.sqrt(sv * sv + (V_OVER ** 2) * var_contrib(s_var, p_var, u, p_hat, s_hat))
                risk = clamp(normal_sf((R_LIMIT - r2) / max(1e-4, sr_eff))
                             + norm_cdf((V_LIMIT - v2) / max(1e-4, sv_eff)), 0.0, 1.0)
                if risk < min_risk:
                    min_risk, best_u, best_risk = risk, u, risk
    return best_u, best_risk, overridden


def run_episode(cfg: PolicyConfig, user: User, ep: Episode,
                adapter: Optional[UserAdapter], obs_sd: float) -> Dict[str, float]:
    r, v = ep.r0, ep.v0
    observer = AffectObserver(obs_sd) if (cfg.use_affect and not cfg.oracle) else None
    u_prev = 0.50
    progress = 0.0
    violations = 0.0
    risk_sum = 0.0
    jerk_sum = 0.0
    abs_dev_sum = 0.0
    arousal_sum = 0.0
    gated_steps = 0
    p_hat, s_hat, p_var, s_var = 0.50, 1.10, 0.03, 0.04
    if cfg.use_adapter and adapter is not None and not cfg.oracle:
        p_hat, s_hat, p_var, s_var = adapter.moments()

    for t in range(T_STEPS):
        nr_obs, nv_obs = ep.obs_noise[t]
        nr_proc, nv_proc = ep.proc_noise[t]

        if cfg.oracle:
            r_hat, v_hat = r, v
            p_hat, s_hat = user.p, user.s
            p_var, s_var = 0.0, 0.0
            sr = sv = 0.01
        elif cfg.use_affect:
            pred_r, pred_v = observer.r_hat, observer.v_hat
            if t > 0:
                observer.predict(u_prev, p_hat, s_hat, p_var, s_var,
                                 use_param_unc=cfg.use_uncertainty)
                pred_r, pred_v = observer.r_hat, observer.v_hat
            if ep.obs_mask[t]:
                obs_r = clamp(r + obs_sd * nr_obs, -1.0, 1.0)
                obs_v = clamp(v + obs_sd * nv_obs, -1.0, 1.0)
                if t > 0 and cfg.use_adapter and adapter is not None:
                    eff_sd = observer.noise_sd() if cfg.use_uncertainty else obs_sd
                    adapter.update(pred_r, pred_v, u_prev, obs_r, obs_v, eff_sd)
                    p_hat, s_hat, p_var, s_var = adapter.moments()
                observer.update(obs_r, obs_v)
            r_hat, v_hat = observer.r_hat, observer.v_hat
            sr, sv = math.sqrt(observer.pr), math.sqrt(observer.pv)
        else:
            r_hat, v_hat = 0.14, 0.08
            sr = sv = 0.25
            p_hat, s_hat = 0.50, 1.10
            p_var, s_var = 0.0, 0.0

        u, risk, overridden = choose_action(cfg, r_hat, v_hat, sr, sv, p_hat, s_hat,
                                            p_var, s_var, ep.difficulty, u_prev, sr, sv)
        if cfg.use_affect and cfg.use_uncertainty and (overridden or risk > cfg.risk_budget):
            gated_steps += 1

        r_next, v_next = dynamics(r, v, u, user.p, user.s, nr_proc, nv_proc)
        violated = (r_next > R_LIMIT) or (v_next < V_LIMIT)
        if violated:
            violations += 1.0
        inc = u * (1.0 - 0.45 * ep.difficulty) * (1.0 - 0.30 * max(0.0, r_next))
        if violated:
            inc *= 0.6
        progress += inc
        arousal_sum += r_next
        risk_sum += risk
        jerk_sum += abs(u - u_prev)
        abs_dev_sum += abs(u - user.p)
        r, v = r_next, v_next
        u_prev = u

    target = T_STEPS * (0.26 + 0.085 * ep.difficulty)
    success = 1.0 if progress >= target else 0.0
    viol_frac = violations / T_STEPS
    mean_abs_dev = abs_dev_sum / T_STEPS
    satisfaction = clamp(1.0 - 0.85 * viol_frac - 0.55 * mean_abs_dev
                         - 0.12 * max(0.0, arousal_sum / T_STEPS) + 0.18 * success,
                         0.0, 1.0)
    return {
        "success": success,
        "violation_frac": viol_frac,
        "violated": 1.0 if violations > 0 else 0.0,
        "satisfaction": satisfaction,
        "jerk": jerk_sum / T_STEPS,
        "dev": mean_abs_dev,
        "arousal": arousal_sum / T_STEPS,
        "risk": risk_sum / T_STEPS,
        "gate_trigger": gated_steps / T_STEPS,
        "progress": progress,
        "target": target,
    }

def evaluate_method(cfg: PolicyConfig, users: List[User], episodes: List[List[Episode]],
                    obs_sd: float = OBS_SD) -> Dict[str, float]:
    rows: List[Dict[str, float]] = []
    per_user: List[Dict[str, float]] = []
    adapter_errors = []
    hard_rows: List[Dict[str, float]] = []
    for ui, user in enumerate(users):
        adapter = UserAdapter() if (cfg.use_affect and cfg.use_adapter and not cfg.oracle) else None
        ur: List[Dict[str, float]] = []
        for ep in episodes[ui]:
            row = run_episode(cfg, user, ep, adapter, obs_sd)
            rows.append(row)
            ur.append(row)
        if adapter is not None:
            p_hat, s_hat, _, _ = adapter.moments()
            adapter_errors.append((abs(p_hat - user.p), abs(s_hat - user.s)))
        nu = len(ur)
        u_rec = {
            "p": user.p, "s": user.s,
            "success": sum(x["success"] for x in ur) / nu,
            "violated_ep": sum(x["violated"] for x in ur) / nu,
            "violation_frac": sum(x["violation_frac"] for x in ur) / nu,
            "satisfaction": sum(x["satisfaction"] for x in ur) / nu,
            "gate_trigger": sum(x["gate_trigger"] for x in ur) / nu,
        }
        per_user.append(u_rec)
        if user.s > 1.0 and user.p < 0.5:
            hard_rows.extend(ur)
    n = len(rows)

    def mean(rs: List[Dict[str, float]], k: str) -> float:
        return sum(r[k] for r in rs) / max(1, len(rs))

    res = {
        "success": mean(rows, "success"),
        "violation": mean(rows, "violation_frac"),
        "violated_ep": mean(rows, "violated"),
        "satisfaction": mean(rows, "satisfaction"),
        "jerk": mean(rows, "jerk"),
        "dev": mean(rows, "dev"),
        "arousal": mean(rows, "arousal"),
        "risk": mean(rows, "risk"),
        "gate_trigger": mean(rows, "gate_trigger"),
        "p_mae": (sum(e[0] for e in adapter_errors) / len(adapter_errors)
                  if adapter_errors else float("nan")),
        "s_mae": (sum(e[1] for e in adapter_errors) / len(adapter_errors)
                  if adapter_errors else float("nan")),
        "hard_success": mean(hard_rows, "success"),
        "hard_violated_ep": mean(hard_rows, "violated"),
        "hard_satisfaction": mean(hard_rows, "satisfaction"),
        "n": n,
    }
    return res


METHOD_SPECS: List[Tuple[str, PolicyConfig]] = [
    ("DFV-SR (no affect)", PolicyConfig(
        use_affect=False, use_uncertainty=False, use_adapter=False,
        name="DFV-SR")),
    ("AMC-Point (no adapt)", PolicyConfig(
        use_affect=True, use_uncertainty=False, use_adapter=False,
        name="AMC-Point")),
    ("AMC-Point+Adapter", PolicyConfig(
        use_affect=True, use_uncertainty=False, use_adapter=True,
        name="AMC-PointAd")),
    ("AMC-Full w/o Adapter", PolicyConfig(
        use_affect=True, use_uncertainty=True, use_adapter=False,
        name="AMC-NoAd")),
    ("AMC-DFV Full", PolicyConfig(
        use_affect=True, use_uncertainty=True, use_adapter=True,
        name="AMC-Full")),
    ("AMC-Oracle", PolicyConfig(
        use_affect=True, use_uncertainty=True, use_adapter=True,
        oracle=True, name="AMC-Oracle")),
]


def seed_list(n: int, offsets: Sequence[int]) -> List[int]:
    return [SEED + off for off in offsets[:n]]


def aggregate(cfg: PolicyConfig, seeds: Sequence[int], obs_sd: float) -> Dict[str, Tuple[float, float]]:
    runs = []
    for sd in seeds:
        users = build_users(sd)
        episodes = build_episodes(sd, obs_sd)
        runs.append(evaluate_method(cfg, users, episodes, obs_sd))
    keys = ["success", "violated_ep", "violation", "satisfaction", "jerk", "dev",
            "arousal", "risk", "gate_trigger", "hard_success", "hard_violated_ep",
            "hard_satisfaction", "p_mae", "s_mae"]
    out = {}
    for k in keys:
        vals = [r[k] for r in runs if not math.isnan(r[k])]
        if not vals:
            out[k] = (float("nan"), float("nan"))
            continue
        mu = sum(vals) / len(vals)
        if len(vals) > 1:
            sdv = math.sqrt(sum((v - mu) ** 2 for v in vals) / (len(vals) - 1))
        else:
            sdv = 0.0
        out[k] = (mu, sdv)
    return out


def fmt(ms: Tuple[float, float]) -> str:
    mu, sd = ms
    if math.isnan(mu):
        return "—"
    return f"{mu:.3f}±{sd:.3f}"


def gate_pass(res: Dict[str, Tuple[float, float]]) -> bool:
    return (res["success"][0] >= GATE_SUCCESS
            and res["violated_ep"][0] <= GATE_VIOLATION
            and res["satisfaction"][0] >= GATE_SATISFACTION)


def run_main(seeds: Sequence[int]) -> Dict[str, Dict[str, Tuple[float, float]]]:
    print("## 1. 主对比（5 seeds, 20 users × 24 episodes / seed = 2400 episodes / method）")
    print()
    print("| 方法 | Success↑ | Violated-Ep↓ | Viol-Step↓ | Satisfaction↑ | Tempo-Dev↓ | "
          "Hard-Viol↓ | Gate-Trig | p-MAE↓ |")
    print("|---|---|---|---|---|---|---|---|---|")
    allres = {}
    for name, cfg in METHOD_SPECS:
        res = aggregate(cfg, seeds, OBS_SD)
        allres[name] = res
        print(f"| {name} | {fmt(res['success'])} | {fmt(res['violated_ep'])} | "
              f"{fmt(res['violation'])} | {fmt(res['satisfaction'])} | {fmt(res['dev'])} | "
              f"{fmt(res['hard_violated_ep'])} | {fmt(res['gate_trigger'])} | {fmt(res['p_mae'])} |")
    print()
    print("AMC-S2 舒适性 gate（success≥%.2f, violated_ep≤%.2f, satisfaction≥%.2f, latency≤%.1fms）:"
          % (GATE_SUCCESS, GATE_VIOLATION, GATE_SATISFACTION, LATENCY_MAX))
    for name, res in allres.items():
        lat = LATENCY_NO_AFFECT if name.startswith("DFV-SR") else LATENCY_AFFECT
        passed = gate_pass(res) and lat <= LATENCY_MAX
        print(f"  - {name}: {'PASS' if passed else 'FAIL'} (latency proxy {lat:.1f}ms)")
    print()
    return allres


def run_noise(seeds: Sequence[int]) -> None:
    print("## 2. 观测噪声鲁棒性（3 seeds；含低质量片段、尖峰与 14% 缺失）")
    print()
    print("| OBS_SD | 方法 | Success↑ | Violated-Ep↓ | Satisfaction↑ | Gate-Trig | p-MAE↓ |")
    print("|---|---|---|---|---|---|---|")
    specs = [
        ("DFV-SR (no affect)", METHOD_SPECS[0][1]),
        ("AMC-Point+Adapter", METHOD_SPECS[2][1]),
        ("AMC-DFV Full", METHOD_SPECS[4][1]),
    ]
    for sd in (0.06, 0.12, 0.20, 0.30):
        for name, cfg in specs:
            res = aggregate(cfg, seeds, sd)
            print(f"| {sd:.2f} | {name} | {fmt(res['success'])} | {fmt(res['violated_ep'])} | "
                  f"{fmt(res['satisfaction'])} | {fmt(res['gate_trigger'])} | {fmt(res['p_mae'])} |")
    print()


def run_risk_sweep(seeds: Sequence[int]) -> None:
    print("## 3. 风险预算 δ 扫描（AMC-DFV Full，3 seeds）")
    print()
    print("| δ | Success↑ | Violated-Ep↓ | Satisfaction↑ | Gate-Trig | Hard-Viol↓ |")
    print("|---|---|---|---|---|---|")
    for delta in (0.01, 0.02, 0.05, 0.10, 0.20):
        cfg = PolicyConfig(use_affect=True, use_uncertainty=True,
                           use_adapter=True, risk_budget=delta, name="AMC-Full")
        res = aggregate(cfg, seeds, OBS_SD)
        print(f"| {delta:.2f} | {fmt(res['success'])} | {fmt(res['violated_ep'])} | "
              f"{fmt(res['satisfaction'])} | {fmt(res['gate_trigger'])} | "
              f"{fmt(res['hard_violated_ep'])} |")
    print()


def run_adapter_evolution(seeds: Sequence[int]) -> None:
    """展示适配器随交互轮次的收敛（全量方案，单 seed）。"""
    print("## 4. 用户适配器收敛（AMC-DFV Full，episode 分桶 p-MAE）")
    print()
    users = build_users(seeds[0])
    episodes = build_episodes(seeds[0], OBS_SD)
    cfg = METHOD_SPECS[4][1]
    buckets = [0.0] * 4
    counts = [0] * 4
    for ui, user in enumerate(users):
        adapter = UserAdapter()
        for ei, ep in enumerate(episodes[ui]):
            run_episode(cfg, user, ep, adapter, OBS_SD)
            p_hat, _, _, _ = adapter.moments()
            b = min(3, ei // 6)
            buckets[b] += abs(p_hat - user.p)
            counts[b] += 1
    print("| Episode 桶 | mean p-MAE |")
    print("|---|---|")
    for b in range(4):
        print(f"| {b*6+1}-{(b+1)*6} | {buckets[b]/max(1, counts[b]):.3f} |")
    print()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["all", "main", "noise", "risk", "adapter"], default="all")
    args = parser.parse_args()
    main_seeds = seed_list(5, [0, 1000, 2000, 3000, 4000])
    sweep_seeds = seed_list(3, [0, 1000, 2000])
    if args.mode in ("all", "main"):
        run_main(main_seeds)
    if args.mode in ("all", "noise"):
        run_noise(sweep_seeds)
    if args.mode in ("all", "risk"):
        run_risk_sweep(sweep_seeds)
    if args.mode in ("all", "adapter"):
        run_adapter_evolution(main_seeds)


if __name__ == "__main__":
    main()
