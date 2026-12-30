#!/usr/bin/env python3
"""Q-CEG: Quadruped Counterfactual-Experiment Gait selection.

第 1 轮灵感循环产物（承接第 7 轮 Geo-Flex-GNN；灵感词：四足机器人 / 对比实验）

核心机制：
1. 四足步态-地形图：把 (地形几何 ξ, 4 条腿接触相位 φ_i) 作为上下文，
   候选动作是 4 种步态 {walk, trot, bound, gallop}。
2. 配对反事实对比实验（paired counterfactual experiment）：
   在同一地形扰动/噪声种子下并行评估候选步态（common random numbers），
   用配对差 D = R(g) - R(g_ref) 估计优势，方差只含非共享噪声。
3. 先验剪枝 + 序贯淘汰（racing）+ 置信下界（LCB）提交：
   用 Geo-Flex-GNN 几何先验缩小候选集，按配对 LCB 逐轮淘汰劣势步态，
   仅在"领先者下界 > 落后者上界 + 安全边际"时提交，剩余预算返回。

运行：PYTHONPATH=.pylibs python qce_gait_r1.py
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np

SEED = 20261230
GAITS = ["walk", "trot", "bound", "gallop"]
G = len(GAITS)

# 步态物理特性（速度、稳定裕度、离地净空）
SPEED = np.array([1.0, 1.6, 2.2, 2.6])
STABILITY = np.array([0.95, 0.80, 0.55, 0.38])
CLEARANCE = np.array([0.90, 0.75, 0.50, 0.35])

# 实验常数
SIGMA_NOISE = 0.20          # 单次 rollout 总噪声标准差
RHO_COMMON = 0.80           # 地形扰动中"共享成分"的比例（配对可抵消）
COST_PER_ROLLOUT = 1        # 统一按环境 rollout 计数
BUDGET = 24                 # 每次决策最多允许的真实 rollout 数
ALPHA = 0.10                # LCB 置信水平
T_CRIT = {1: 6.314, 2: 2.920, 3: 2.353, 4: 2.132, 5: 2.015,
          6: 1.943, 7: 1.895, 8: 1.860, 12: 1.782, 20: 1.725}


@dataclass
class TerrainContext:
    slope: float        # 0 平 ~ 1 陡
    roughness: float    # 0 平 ~ 1 崎岖
    friction: float     # 1 高摩擦 ~ 0 低摩擦
    family: int = 0

    @property
    def xi(self) -> np.ndarray:
        return np.array([self.slope, self.roughness, self.friction])


@dataclass
class QuadrupedSpec:
    """四足机器人几何参数：腿长、质心高度、最大关节力矩归一化。"""
    name: str = "unit-quadruped"
    leg_ratio: float = 1.0
    com_height: float = 0.35
    torque_scale: float = 1.0


def true_reward(c: TerrainContext, gait: int, robot: QuadrupedSpec) -> float:
    """解析的真实期望收益（环境内部真值，控制器不可见）。"""
    speed = SPEED[gait] * (0.8 + 0.2 * robot.torque_scale)
    rough_pen = 0.65 * c.roughness * (1.0 - CLEARANCE[gait])
    slope_pen = 0.55 * c.slope * (1.0 - STABILITY[gait])
    slip_pen = 0.45 * (1.0 - c.friction) * (1.0 - STABILITY[gait])
    # 机构几何耦合：腿长比例与净空/质心高度匹配时增益
    geom_gain = 0.06 * (CLEARANCE[gait] * robot.leg_ratio - robot.com_height)
    return 0.55 + 0.35 * speed - rough_pen - slope_pen - slip_pen + geom_gain


def geometry_prior(c: TerrainContext, robot: QuadrupedSpec) -> np.ndarray:
    """Geo-Flex-GNN 几何先验：用粗粒度（量化）地形几何预测步态收益。

    先验只看到场景几何的粗略分箱版本，并对高速步态存在已知的乐观偏差，
    因此可用于剪枝但不能替代真实对比实验。
    """
    s = round(c.slope * 5) / 5.0
    r = round(c.roughness * 5) / 5.0
    f = round(c.friction * 5) / 5.0
    speed = SPEED * (0.8 + 0.2 * robot.torque_scale)
    rough_pen = 0.65 * r * (1.0 - CLEARANCE)
    slope_pen = 0.55 * s * (1.0 - STABILITY)
    slip_pen = 0.45 * (1.0 - f) * (1.0 - STABILITY)
    geom_gain = 0.06 * (CLEARANCE * robot.leg_ratio - robot.com_height)
    # 已知先验偏差：高估 gallop/bound，低估 trot
    bias = np.array([0.02, -0.02, 0.03, 0.06])
    return np.clip(0.55 + 0.35 * speed - rough_pen - slope_pen - slip_pen
                   + geom_gain + bias + 0.02 * (robot.leg_ratio - 1.0), 0.0, 1.5)


def sample_context(rng: np.random.Generator, family: Optional[int] = None) -> TerrainContext:
    if family is None:
        family = int(rng.integers(0, 5))
    if family == 0:      # 平地
        slope, rough, fric = rng.uniform(0, 0.15), rng.uniform(0, 0.10), rng.uniform(0.85, 1.0)
    elif family == 1:    # 缓坡硬地
        slope, rough, fric = rng.uniform(0.3, 0.6), rng.uniform(0.0, 0.2), rng.uniform(0.8, 1.0)
    elif family == 2:    # 碎石路
        slope, rough, fric = rng.uniform(0.0, 0.3), rng.uniform(0.5, 0.9), rng.uniform(0.5, 0.75)
    elif family == 3:    # 陡坡滑地
        slope, rough, fric = rng.uniform(0.5, 0.9), rng.uniform(0.1, 0.4), rng.uniform(0.25, 0.5)
    else:                # 崎岖陡坡
        slope, rough, fric = rng.uniform(0.3, 0.8), rng.uniform(0.5, 0.9), rng.uniform(0.35, 0.65)
    return TerrainContext(slope, rough, fric, family)


def rollout(c: TerrainContext, gait: int, robot: QuadrupedSpec,
            common_noise: float, private_noise: float) -> float:
    """一次单步步态评估的带噪观测。common_noise 在同一配对块内共享。"""
    return float(true_reward(c, gait, robot)
                 + SIGMA_NOISE * (math.sqrt(RHO_COMMON) * common_noise
                                  + math.sqrt(1.0 - RHO_COMMON) * private_noise))


def _tcrit(m: int) -> float:
    if m <= 0:
        return 1e9
    if m in T_CRIT:
        return T_CRIT[m]
    if m <= 8:
        return T_CRIT[8]
    if m <= 12:
        return T_CRIT[12]
    return T_CRIT[20]


class SelectionResult:
    def __init__(self, arm: int, cost: int, trace: List[int]):
        self.arm = arm
        self.cost = cost
        self.trace = trace


def policy_prior_greedy(c: TerrainContext, robot: QuadrupedSpec, rng: np.random.Generator) -> SelectionResult:
    arm = int(np.argmax(geometry_prior(c, robot)))
    return SelectionResult(arm, 0, [])


def _fixed_budget_compare(c, robot, rng, arms: List[int], m: int,
                          paired: bool, prior: bool) -> SelectionResult:
    """固定预算对比：每臂 m 次 rollout；paired 时同一轮共享 common noise。"""
    scores = {a: [] for a in arms}
    common = rng.standard_normal((m,))
    for i in range(m):
        for a in arms:
            if paired:
                u = common[i]
            else:
                u = rng.standard_normal()
            v = rng.standard_normal()
            scores[a].append(rollout(c, a, robot, u, v))
    means = {a: float(np.mean(scores[a])) for a in arms}
    arm = max(arms, key=lambda a: means[a])
    cost = len(arms) * m
    return SelectionResult(arm, cost, [])


def policy_naive_ab(c, robot, rng) -> SelectionResult:
    """B1：独立 A/B，无配对、无先验，4 臂各 6 次。"""
    return _fixed_budget_compare(c, robot, rng, list(range(G)), 6, paired=False, prior=False)


def policy_paired_fixed(c, robot, rng) -> SelectionResult:
    """B2：配对 CRN，但固定预算、无先验剪枝、无储蓄早停。"""
    return _fixed_budget_compare(c, robot, rng, list(range(G)), 6, paired=True, prior=False)


def policy_paired_prior_fixed(c, robot, rng) -> SelectionResult:
    """B3：几何先验剪枝到 top-3 + 固定配对预算。"""
    prior = geometry_prior(c, robot)
    arms = list(np.argsort(-prior)[:3])
    return _fixed_budget_compare(c, robot, rng, arms, 8, paired=True, prior=True)


def policy_qceg(c: TerrainContext, robot: QuadrupedSpec, rng: np.random.Generator,
                use_prior: bool = True, use_racing: bool = True,
                use_pairing: bool = True, budget: int = BUDGET,
                prior_delta: float = 0.10, elim_margin: float = -0.02) -> SelectionResult:
    """Q-CEG：先验剪枝 + 配对反事实 + 序贯淘汰 + LCB 提交。

    每一轮对所有仍在候选集中的步态使用同一共享噪声（CRN）做一次 rollout，
    因此任意两臂的逐轮配对差可抵消共享地形扰动。按配对差异的单侧上界
    淘汰无法击败当前领先者的臂；预算耗尽或仅剩一臂时提交。
    """
    prior = geometry_prior(c, robot)
    if use_prior:
        order = np.argsort(-prior)
        active = [int(a) for a in order if prior[a] >= prior[order[0]] - prior_delta][:3]
    else:
        active = list(range(G))

    if len(active) == 1:
        return SelectionResult(int(active[0]), 0, [])

    hist: Dict[int, List[float]] = {a: [] for a in active}
    cost = 0
    trace: List[int] = []
    episode = 0

    while active and episode < budget:
        common = rng.standard_normal()
        ep_scores = {}
        for a in active:
            if cost + 1 > budget:
                break
            u = common if use_pairing else rng.standard_normal()
            v = rng.standard_normal()
            ep_scores[a] = rollout(c, a, robot, u, v)
            cost += 1
        if len(ep_scores) < len(active):
            break
        for a, sc in ep_scores.items():
            hist[a].append(sc)
        episode += 1
        trace.append(len(active))

        if not use_racing or episode < 2 or len(active) == 1:
            continue

        # 当前经验最优者作为临时领先者
        means = {a: float(np.mean(hist[a])) for a in active}
        leader = max(active, key=lambda a: means[a])
        m = len(hist[leader])
        if m < 2:
            continue
        remaining = [leader]
        for a in active:
            if a == leader:
                continue
            d = np.array(hist[a]) - np.array(hist[leader])
            sd = float(d.std(ddof=1))
            half = _tcrit(m) * sd / math.sqrt(m)
            ucb_adv = float(d.mean()) + half  # a 相对 leader 的优势上界
            if ucb_adv > elim_margin:
                remaining.append(a)
        if len(remaining) < len(active):
            active = remaining
            if len(active) == 1:
                break

    if len(active) == 1:
        chosen = active[0]
    elif active:
        chosen = max(active, key=lambda a: float(np.mean(hist[a])))
    else:
        chosen = int(np.argmax(prior))
    return SelectionResult(int(chosen), cost, trace)

def evaluate_policy(policy_fn, contexts: List[TerrainContext], robot: QuadrupedSpec,
                    seed_base: int = 0) -> Dict[str, float]:
    regrets, costs, hits = [], [], []
    for i, c in enumerate(contexts):
        rng = np.random.default_rng((seed_base, i, 7919))
        res = policy_fn(c, robot, rng)
        opt = max(true_reward(c, g, robot) for g in range(G))
        r_chosen = true_reward(c, res.arm, robot)
        regrets.append(opt - r_chosen)
        costs.append(res.cost)
        hits.append(1.0 if (opt - r_chosen) <= 0.03 else 0.0)
    return {
        "accuracy": float(np.mean(hits)),
        "regret": float(np.mean(regrets)),
        "cost": float(np.mean(costs)),
    }


def advantage_variance_experiment(contexts: List[TerrainContext], robot: QuadrupedSpec,
                                  m: int = 6, trials: int = 200) -> Dict[str, float]:
    """度量配对 vs 独立 A/B 的优势估计方差（同一真实差值）。"""
    rng = np.random.default_rng(SEED + 17)
    var_paired, var_indep = [], []
    for _ in range(trials):
        c = contexts[int(rng.integers(0, len(contexts)))]
        g1, g2 = 0, 3  # walk vs gallop
        common = rng.standard_normal((m,))
        # paired
        d_p = [rollout(c, g1, robot, common[j], rng.standard_normal())
               - rollout(c, g2, robot, common[j], rng.standard_normal())
               for j in range(m)]
        # independent
        d_i = [rollout(c, g1, robot, rng.standard_normal(), rng.standard_normal())
               - rollout(c, g2, robot, rng.standard_normal(), rng.standard_normal())
               for j in range(m)]
        var_paired.append(float(np.var(d_p, ddof=1)))
        var_indep.append(float(np.var(d_i, ddof=1)))
    return {"var_paired": float(np.mean(var_paired)),
            "var_indep": float(np.mean(var_indep)),
            "reduction": float(1 - np.mean(var_paired) / np.mean(var_indep))}


def main() -> None:
    rng = np.random.default_rng(SEED)
    robot = QuadrupedSpec()
    contexts = [sample_context(rng) for _ in range(300)]

    # 1) 优势估计方差：配对 vs 独立
    v = advantage_variance_experiment(contexts, robot)
    print("=== 1. 配对 CRN vs 独立 A/B 的优势方差 (m=6, 200 trials) ===")
    print(f"Var_paired={v['var_paired']:.5f}  Var_indep={v['var_indep']:.5f}  "
          f"reduction={v['reduction']*100:.1f}%")

    # 2) 主对比实验
    policies = {
        "B0 PriorGreedy (0 rollout)": policy_prior_greedy,
        "B1 Naive A/B (indep, B=24)": policy_naive_ab,
        "B2 Paired fixed (B=24)": policy_paired_fixed,
        "B3 Prior+Paired fixed (B=24)": policy_paired_prior_fixed,
        "B4 Q-CEG full": policy_qceg,
        "B5 Q-CEG no-prior": lambda c, r, g: policy_qceg(c, r, g, use_prior=False),
        "B6 Q-CEG no-racing": lambda c, r, g: policy_qceg(c, r, g, use_racing=False),
        "B7 Q-CEG no-pairing": lambda c, r, g: policy_qceg(c, r, g, use_pairing=False),
    }
    print("\n=== 2. 主对比实验 (300 地形上下文, robot=unit-quadruped) ===")
    print(f"{'policy':34s} {'acc':>6s} {'regret':>8s} {'rollouts':>9s}")
    results = {}
    for name, fn in policies.items():
        r = evaluate_policy(fn, contexts, robot, seed_base=SEED)
        results[name] = r
        print(f"{name:34s} {r['accuracy']:6.3f} {r['regret']:8.4f} {r['cost']:9.2f}")

    # 3) 因子消融 + 配对 t 检验（Q-CEG vs B2）
    qceg_fn = policies["B4 Q-CEG full"]
    b2_fn = policies["B2 Paired fixed (B=24)"]
    per_ctx_q, per_ctx_b = [], []
    for i, c in enumerate(contexts):
        opt = max(true_reward(c, g, robot) for g in range(G))
        rq = qceg_fn(c, robot, np.random.default_rng((SEED, i, 11)))
        rb = b2_fn(c, robot, np.random.default_rng((SEED, i, 11)))
        per_ctx_q.append(opt - true_reward(c, rq.arm, robot))
        per_ctx_b.append(opt - true_reward(c, rb.arm, robot))
    diff = np.array(per_ctx_b) - np.array(per_ctx_q)
    mean_d = float(diff.mean())
    sd_d = float(diff.std(ddof=1))
    t_stat = mean_d / (sd_d / math.sqrt(len(diff)) + 1e-12)
    print("\n=== 3. 配对差异检验 Regret(B2)-Regret(Q-CEG) ===")
    print(f"mean_diff={mean_d:.4f} sd={sd_d:.4f} t={t_stat:.2f} n={len(diff)}")

    # 4) 不同共享噪声比例 rho 下鲁棒性
    print("\n=== 4. 噪声共享比例 rho 消融 (accuracy) ===")
    global RHO_COMMON
    for rho in (0.0, 0.4, 0.8, 0.95):
        RHO_COMMON = rho
        a_p = evaluate_policy(policy_paired_fixed, contexts, robot, seed_base=SEED)["accuracy"]
        a_i = evaluate_policy(policy_naive_ab, contexts, robot, seed_base=SEED)["accuracy"]
        a_q = evaluate_policy(policy_qceg, contexts, robot, seed_base=SEED)["accuracy"]
        print(f"rho={rho:.2f}  naive={a_i:.3f}  paired={a_p:.3f}  qceg={a_q:.3f}")
    RHO_COMMON = 0.80

    # 5) 四足机器人形态迁移（腿长/质心变化）
    print("\n=== 5. 四足形态迁移 (Q-CEG accuracy / regret) ===")
    for name, r in [("short-leg", QuadrupedSpec("short", 0.8, 0.30, 0.9)),
                    ("unit", QuadrupedSpec("unit", 1.0, 0.35, 1.0)),
                    ("long-leg", QuadrupedSpec("long", 1.25, 0.40, 1.1))]:
        out = evaluate_policy(policy_qceg, contexts, r, seed_base=SEED)
        print(f"{name:10s} leg={r.leg_ratio:.2f} com={r.com_height:.2f} "
              f"acc={out['accuracy']:.3f} regret={out['regret']:.4f} cost={out['cost']:.2f}")


if __name__ == "__main__":
    main()
