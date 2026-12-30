#!/usr/bin/env python3
"""MVP-Care: 最小可行策略 + 预测性维护 + 闭环升级运行时
第 8 轮灵感循环产物 —— 承接第 7 轮 Geo-Flex-GNN 与第 6 轮 DIM-MW

灵感词：最小可行产品 / 预测性维护 / 闭环控制

核心转变：从"更聪明的脑"到"会自我维护的闭环运行时"
  1. MVP 能力阶梯（最小可行产品）：ℓ0 反射 → ℓ1 缓存核心 → ℓ2 软硬 Flex → ℓ3 全栈，
     每周期只运行最小充分等级 ℓ* = min{ℓ : v̂(ℓ, ẑ) ≥ v_req}；ℓ0 无模型 ⇒ 安全地板。
  2. 预测性维护：模块健康状态空间模型 z_{t+1} = z_t + μ + w + Kalman 滤波，
     RUL = (ẑ - h_req)/μ̂，P(RUL ≤ L_lead) ≥ 1-δ 时触发最小代价维护动作。
  3. 闭环控制：内环 PI 调节软硬比例 σ（闭环极点 1-K_I·g）；
     外环 Hedge 无遗憾调节可行需求偏置 + v̂ 在线校准。
"""

import math
from typing import Dict, List, Optional, Tuple

import numpy as np

# ---------------- 全局定义（定义 25：能力阶梯） ----------------
MODULES = ("GEO", "FGN", "IMB", "INQ")  # 几何图 / FlexorGNN / 意图总线 / 创新池
LEVELS = (0, 1, 2, 3)
LEVEL_COST = {0: 0.2, 1: 2.0, 2: 6.0, 3: 14.0}
LEVEL_BASE = {0: 0.55, 1: 0.78, 2: 0.88, 3: 0.96}
LEVEL_EXP = {  # 各等级依赖模块的健康指数 κ_{ℓ,m}
    0: {},
    1: {"IMB": 1.0, "GEO": 0.3},                    # 缓存图容错高
    2: {"IMB": 1.0, "GEO": 0.8, "FGN": 0.8},
    3: {"IMB": 1.0, "GEO": 1.0, "FGN": 1.0, "INQ": 0.6},
}
H_REQ = 0.5          # 健康可行边界 h_req
V_MIN = 0.7          # 最低可行需求
L_LEAD = 40          # 维护提前期（周期）
DELTA_ALARM = 0.10   # 报警裕度
Z90 = 1.2815515655446004
MAINT_ACTIONS = {"recal": (0.20, 1.5), "refit": (0.50, 4.5), "rebuild": (0.85, 10.0)}
HEDGE_OFFSETS = (-0.05, 0.0, 0.05, 0.10, 0.15, 0.20)  # K=6 个阈值策略
N_INTENTS = 5
LN_K = math.log(N_INTENTS)

SCENE_CHANGES = (180, 420)   # 场景变更事件（GEO 跳变 + INQ 污染 + σ_opt 抬升）
IMB_BURSTS = (250, 500)      # 意图信念发散事件（IMB 跳变）
FGN_AGING_AT = 350           # 执行器磨损加速起点
T_TOTAL = 600


def norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


# ---------------- 定义 26：健康-漂移状态空间 + Kalman ----------------
class HealthKalman:
    """二维状态 x = [h, μ]：健康水平与漂移速率。y = h + N(0, R)。"""

    def __init__(self, sigma_obs: float, h0: float = 1.0):
        self.x = np.array([h0, 5e-4])
        self.P = np.diag([0.02, 1e-4])
        self.F = np.array([[1.0, 1.0], [0.0, 1.0]])
        self.H = np.array([[1.0, 0.0]])
        self.Q = np.diag([2e-5, 1e-7])
        self.R = np.array([[sigma_obs ** 2]])

    def predict(self) -> None:
        self.x = self.F @ self.x
        self.P = self.F @ self.P @ self.F.T + self.Q
        self.x[0] = min(max(self.x[0], 0.0), 1.0)

    def update(self, y: float) -> None:
        innov = y - float((self.H @ self.x).item())
        S = float((self.H @ self.P @ self.H.T + self.R).item())
        K = (self.P @ self.H.T) / S
        self.x = self.x + K[:, 0] * innov
        self.P = (np.eye(2) - K @ self.H) @ self.P
        self.x[0] = min(max(self.x[0], 0.0), 1.0)
        self.x[1] = max(self.x[1], 0.0)  # 磨损漂移非负

    def nudge(self, dh: float) -> None:
        """维护动作使健康恢复 Δh：状态平移，漂移速率减半（重新磨合）。"""
        self.x[0] = min(max(self.x[0] + dh, 0.0), 1.0)
        self.x[1] *= 0.5
        self.P = self.P + np.diag([0.01, 0.0])

    @property
    def h_hat(self) -> float:
        return float(self.x[0])

    @property
    def mu_hat(self) -> float:
        return float(self.x[1])

    @property
    def sigma_h(self) -> float:
        return math.sqrt(max(self.P[0, 0], 1e-9))


# ---------------- 定义 27：预测性维护（RUL + 动作选择） ----------------
class PredictiveMaintainer:
    def __init__(self, h_req: float = H_REQ, l_lead: int = L_LEAD):
        self.h_req = h_req
        self.l_lead = l_lead

    def rul(self, kf: HealthKalman) -> Tuple[float, float]:
        mu = max(kf.mu_hat, 1e-4)
        rul = max(kf.h_hat - self.h_req, 0.0) / mu
        sigma_rul = kf.sigma_h / mu
        return rul, sigma_rul

    def triggered(self, kf: HealthKalman) -> bool:
        """P(RUL ≤ L_lead) ≥ 0.9，或点估计健康已低于 0.8（漂移报警）。"""
        rul, sigma_rul = self.rul(kf)
        p_miss = norm_cdf((self.l_lead - rul) / max(sigma_rul, 1e-6))
        return (p_miss >= 0.9 or kf.h_hat < 0.8) and kf.h_hat < 0.97

    def choose_action(self, kf: HealthKalman) -> Tuple[str, float, float]:
        """最便宜的、预期恢复量满足 (h_req + margin − ẑ) + μ̂·L_lead 的动作。"""
        need = (self.h_req + DELTA_ALARM - kf.h_hat) + kf.mu_hat * self.l_lead
        for name in ("recal", "refit", "rebuild"):
            dh, cost = MAINT_ACTIONS[name]
            if dh >= need:
                return name, dh, cost
        dh, cost = MAINT_ACTIONS["rebuild"]
        return "rebuild", dh, cost


# ---------------- 定义 28a：内环 σ-PI（闭环控制） ----------------
class SigmaPI:
    """σ_{t+1} = clip(σ_t + K_I·e_t + K_P·(e_t − e_{t−1}), 0, 0.9)，抗积分饱和。"""

    def __init__(self, k_i: float = 0.25, k_p: float = 0.10, sigma0: float = 0.2):
        self.k_i = k_i
        self.k_p = k_p
        self.sigma = sigma0
        self.prev_e = 0.0

    def step(self, sigma_opt_hat: float) -> float:
        e = sigma_opt_hat - self.sigma
        self.sigma = float(np.clip(
            self.sigma + self.k_i * e + self.k_p * (e - self.prev_e), 0.0, 0.9))
        self.prev_e = e
        return self.sigma


# ---------------- 定义 28b：外环 Hedge 无遗憾阈值策略 ----------------
class HedgeThreshold:
    """K 个可行需求偏置策略的指数加权；全信息更新，遗憾 O(√(T ln K))。"""

    def __init__(self, offsets: Tuple[float, ...] = HEDGE_OFFSETS, eta: float = 0.15):
        self.offsets = offsets
        self.eta = eta
        self.w = np.ones(len(offsets))
        self.cum = np.zeros(len(offsets))

    def sample(self) -> int:
        p = self.w / self.w.sum()
        return int(np.random.choice(len(self.offsets), p=p))

    def update(self, hyp_rewards: np.ndarray) -> None:
        self.w *= np.exp(self.eta * hyp_rewards)
        self.w /= self.w.sum()
        self.cum += hyp_rewards

    def regret(self) -> float:
        return float(self.cum.max() - self.cum[int(np.argmax(self.w))])


# ---------------- 可行度模型（v̂ 校准，外环闭环） ----------------
class ViabilityModel:
    def __init__(self, health_aware: bool):
        self.health_aware = health_aware  # False ⇒ 静态表（B2：无健康感知）
        self.bias: Dict[int, float] = {l: 0.0 for l in LEVELS}

    def estimate(self, level: int, h_hat: Dict[str, float],
                 fgn_factor: float) -> float:
        v = LEVEL_BASE[level] + self.bias[level]
        for m, kappa in LEVEL_EXP[level].items():
            hm = h_hat.get(m, 1.0) if self.health_aware else 1.0
            if m == "FGN":
                hm *= fgn_factor
            v *= max(hm, 1e-3) ** kappa
        return float(np.clip(v, 0.0, 1.0))

    def calibrate(self, level: int, success: bool, v_hat: float) -> None:
        self.bias[level] = float(np.clip(
            self.bias[level] + 0.05 * (float(success) - v_hat), -0.2, 0.2))


def true_viability(level: int, h: Dict[str, float], fgn_factor: float) -> float:
    """真实可行度 v(ℓ, z)：健康乘性衰减（校准后的真值）。"""
    v = LEVEL_BASE[level]
    for m, kappa in LEVEL_EXP[level].items():
        hm = h[m]
        if m == "FGN":
            hm = hm * fgn_factor
        v *= max(hm, 1e-3) ** kappa
    return float(np.clip(v, 0.0, 1.0))


# ---------------- DIM-MW 意图总线迷你桩（R6 血统，提供 H(b)） ----------------
class IntentBusStub:
    def __init__(self):
        self.logits = np.zeros(N_INTENTS)

    def step(self, h_imb: float, rng) -> float:
        sigma_ll = 0.6 + 2.5 * (1.0 - h_imb)  # 总线退化 ⇒ 似然噪声增大
        self.logits = 0.9 * self.logits + rng.normal(0.0, sigma_ll, N_INTENTS)
        b = np.exp(self.logits - self.logits.max())
        b /= b.sum()
        return float(-np.sum(b * np.log(b + 1e-12)))


# ---------------- 单配置运行时 ----------------
OBS_EVERY = {"GEO": 5, "FGN": 4, "IMB": 3, "INQ": 6}   # 观测周期
OBS_SIGMA = {"GEO": 0.04, "FGN": 0.06, "IMB": 0.05, "INQ": 0.06}


def run_config(name: str, seed: int, use_ladder: bool, use_pm: bool,
               use_cl: bool, hedge_on: bool) -> Dict:
    rng = np.random.default_rng(seed)
    h = {m: 1.0 for m in MODULES}                       # 真实健康
    kfs = {m: HealthKalman(OBS_SIGMA[m]) for m in MODULES}
    pm = PredictiveMaintainer()
    pi = SigmaPI() if use_cl else None
    vm = ViabilityModel(health_aware=use_pm)            # B2 无健康感知
    hedge = HedgeThreshold() if hedge_on else None
    bus = IntentBusStub()

    cost_total = 0.0
    succ = fails = unsafe = 0
    consecutive_fails = 0
    min_level = 0
    good_since_fail = 0
    maint_count = 0
    maint_cost = 0.0
    cooldown = {m: -99 for m in MODULES}
    last_repair_t = -1
    sigma_mae_sum = 0.0
    hb_sum = hb_n = 0
    level_hist = {l: 0 for l in LEVELS}
    # 事件检测：跳变事件 (t_event, module) → 首次检出/维护时刻
    jump_events = [(t, "GEO") for t in SCENE_CHANGES] + [(t, "IMB") for t in IMB_BURSTS]
    detected: Dict[Tuple[int, str], Optional[int]] = {ev: None for ev in jump_events}

    for t in range(T_TOTAL):
        # ---- 1. 退化动力学（真实健康，模拟器私有） ----
        wear = {"GEO": 6e-4, "FGN": 4e-4, "IMB": 3e-4, "INQ": 5e-4}
        if t >= FGN_AGING_AT:
            wear["FGN"] = 12e-4  # 执行器老化：漂移 ×3
        for m in MODULES:
            h[m] = max(h[m] - wear[m] - rng.uniform(0.0, 2e-4), 0.02)
        if t in SCENE_CHANGES:
            h["GEO"] *= 0.62     # 场景变更 ⇒ 几何图静默过时
            h["INQ"] *= 0.72     # 布局变更 ⇒ 创新池污染
        if t in IMB_BURSTS:
            h["IMB"] *= 0.78     # 意图信念发散
        t_last_scene = max([s for s in SCENE_CHANGES if s <= t], default=-999)
        scene_recency = math.exp(-(t - t_last_scene) / 50.0) if t - t_last_scene < 120 else 0.0

        # ---- 2. 健康观测 + Kalman 滤波 ----
        for m in MODULES:
            kfs[m].predict()
            if t % OBS_EVERY[m] == 0:
                y = float(np.clip(h[m] + rng.normal(0.0, OBS_SIGMA[m]), 0.0, 1.0))
                kfs[m].update(y)

        # ---- 3. 预测性维护（触发 + 最小代价动作） ----
        if use_pm:
            for m in MODULES:
                if t - cooldown[m] < 20:
                    continue
                if pm.triggered(kfs[m]):
                    act, dh, c = pm.choose_action(kfs[m])
                    h[m] = min(h[m] + dh, 1.0)
                    kfs[m].nudge(dh)
                    cooldown[m] = t
                    maint_count += 1
                    maint_cost += c
                    cost_total += c

        # ---- 4. 意图总线 + 风险 → 可行需求 v_req ----
        hb = bus.step(h["IMB"], rng)
        hb_sum += hb
        hb_n += 1
        rho = float(np.clip(0.10 + 0.35 * hb / LN_K + 0.40 * scene_recency, 0.0, 1.0))
        v_req = V_MIN + (1.0 - V_MIN) * rho

        # ---- 5. 闭环 σ（内环 PI）或固定 σ ----
        sigma_opt = float(np.clip(
            0.15 + 0.15 * math.sin(2 * math.pi * t / 250.0) + 0.15 * scene_recency, 0.0, 0.9))
        if pi is not None:
            sigma_used = pi.step(sigma_opt + float(rng.normal(0.0, 0.05)))
        else:
            sigma_used = 0.2  # R7 默认
        sigma_mae_sum += abs(sigma_used - sigma_opt)

        # ---- 6. 阶梯调度：最小充分等级 ----
        def estimate(level: int, fgn_est: float, vm_: ViabilityModel,
                     hh: Dict[str, float]) -> float:
            return vm_.estimate(level, hh, fgn_est)

        def select(v_req_: float, fgn_est: float, vm_: ViabilityModel,
                   hh: Dict[str, float], floor: int) -> int:
            if not use_ladder:
                return 3
            for l in LEVELS:
                if l < floor:
                    continue
                if estimate(l, fgn_est, vm_, hh) >= v_req_:
                    return l
            return 3

        def fgn_est_for(off: float) -> float:
            so_hat = sigma_opt + float(rng.normal(0.0, 0.05)) if use_pm else sigma_opt
            return max(1.0 - 0.6 * abs(sigma_used - so_hat), 0.4)

        h_hat = {m: kfs[m].h_hat for m in MODULES}
        if hedge is not None:
            k = hedge.sample()
            offset = hedge.offsets[k]
        else:
            offset = 0.05
        v_req_k = float(np.clip(v_req + offset, 0.0, 1.0))
        level = select(v_req_k, fgn_est_for(offset), vm, h_hat, min_level)
        level_hist[level] += 1
        cost_total += LEVEL_COST[level]

        # ---- 7. 任务结果（真实可行度） ----
        fgn_factor = max(1.0 - 0.6 * abs(sigma_used - sigma_opt), 0.4)
        v_true = true_viability(level, h, fgn_factor)
        u = float(rng.uniform())
        success = u <= v_true
        if not success:
            fails += 1
            consecutive_fails += 1
            min_level = min(level + 1, 3)
            good_since_fail = 0
            if v_true < v_req - 0.1:
                unsafe += 1
        else:
            succ += 1
            consecutive_fails = 0
            good_since_fail += 1
            if good_since_fail >= 10:
                min_level = max(min_level - 1, 0)

        # 反事实奖励（Hedge 全信息更新：同一均匀随机数 u 的一致反事实）
        if hedge is not None:
            hyp = np.zeros(len(hedge.offsets))
            for i, off in enumerate(hedge.offsets):
                vr_i = float(np.clip(v_req + off, 0.0, 1.0))
                l_i = select(vr_i, fgn_est_for(off), vm, h_hat, min_level)
                v_i = true_viability(l_i, h, fgn_factor)
                s_i = u <= v_i
                un_i = (not s_i) and (v_i < vr_i - 0.1)
                hyp[i] = float(s_i) - 0.03 * LEVEL_COST[l_i] - 0.5 * float(un_i)
            hedge.update(hyp)

        # ---- 8. v̂ 在线校准（外环闭环） ----
        vm.calibrate(level, success, estimate(level, fgn_est_for(offset), vm, h_hat))

        # ---- 9. 反应式维修（连续 3 次失败 ⇒ 事后大修） ----
        if consecutive_fails >= 3:
            for m in MODULES:
                h[m] = min(h[m] + 0.6, 1.0)
                kfs[m].nudge(0.6)
            cost_total += 15.0
            maint_count += 1
            maint_cost += 15.0
            last_repair_t = t
            consecutive_fails = 0
            min_level = 0

        # ---- 10. 事件检出延迟（PM：健康报警；反应式：大修时刻） ----
        for ev in jump_events:
            t_ev, m = ev
            if t_ev <= t and detected[ev] is None:
                alarm = use_pm and (kfs[m].h_hat < 0.8 or pm.triggered(kfs[m]))
                repaired = last_repair_t >= t_ev
                if alarm or repaired:
                    detected[ev] = t - t_ev

    sigma_mae = sigma_mae_sum / T_TOTAL
    return dict(
        name=name, cost=cost_total, maint_cost=maint_cost, maint_count=maint_count,
        completion=succ / T_TOTAL, unsafe=unsafe,
        sigma_mae=sigma_mae, hb_mean=hb_sum / hb_n,
        level_hist=level_hist, hedge_regret=(hedge.regret() if hedge else float("nan")),
        latencies=detected, final_health=dict(h),
    )


def main() -> None:
    print("=" * 72)
    print("MVP-Care Simulation (Round 8) | T = %d 周期, 4 模块, 4 级能力阶梯" % T_TOTAL)
    print("=" * 72)
    configs = [
        ("B1 R7全栈开环(恒ℓ3)", dict(use_ladder=False, use_pm=False, use_cl=False, hedge_on=False)),
        ("B2 MVP阶梯(无感知)", dict(use_ladder=True, use_pm=False, use_cl=False, hedge_on=False)),
        ("B3 MVP+预测维护", dict(use_ladder=True, use_pm=True, use_cl=False, hedge_on=False)),
        ("B4 MVP-Care全闭环", dict(use_ladder=True, use_pm=True, use_cl=True, hedge_on=True)),
    ]
    results = []
    for i, (name, kw) in enumerate(configs):
        np.random.seed(1234 + i)
        results.append(run_config(name, seed=1234 + i, **kw))

    hdr = f"{'配置':<18}{'算力总成本':>10}{'维护成本':>9}{'维护次数':>8}{'完成率':>8}{'不安全':>7}{'σ-MAE':>8}{'H(b)均':>8}"
    print("\n" + hdr)
    print("-" * len(hdr))
    for r in results:
        print(f"{r['name']:<18}{r['cost']:>10.1f}{r['maint_cost']:>9.1f}"
              f"{r['maint_count']:>8d}{r['completion']:>8.3f}{r['unsafe']:>7d}"
              f"{r['sigma_mae']:>8.3f}{r['hb_mean']:>8.3f}")

    print("\n[B4] 等级分布（ℓ0/ℓ1/ℓ2/ℓ3）：",
          [results[-1]["level_hist"][l] for l in LEVELS],
          "| Hedge 遗憾 = %.2f" % results[-1]["hedge_regret"])
    print("[B4] 期末模块健康：",
          {m: round(results[-1]["final_health"][m], 3) for m in MODULES})
    print("[B1] 期末模块健康：",
          {m: round(results[0]["final_health"][m], 3) for m in MODULES})

    print("\n跳变事件检出延迟（周期；None=未在窗口内检出）:")
    for r in results:
        lats = {f"t={t},{m}": (v if v is not None else "未检出")
                for (t, m), v in r["latencies"].items()}
        print(f"  {r['name']:<18} {lats}")

    b1, b4 = results[0], results[-1]
    print("\n[结论] B4 vs B1：算力成本 %.0f → %.0f（-%.0f%%），完成率 %.3f → %.3f，"
          "不安全事件 %d → %d"
          % (b1["cost"], b4["cost"], 100 * (1 - b4["cost"] / b1["cost"]),
             b1["completion"], b4["completion"], b1["unsafe"], b4["unsafe"]))
    print("=" * 72)


if __name__ == "__main__":
    main()
