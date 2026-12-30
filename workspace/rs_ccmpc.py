#!/usr/bin/env python3
"""RS-CCMPC: Reward-Shaped Chance-Constrained Model Predictive Control
本轮灵感词：奖励设计 × 模型预测控制。
承接第 5 轮 SC-GAM-CCG 的可靠性水平线 / 姿态记忆 / 成本约束概念，
把"事后分配"升级为"前瞻规划 + 奖励塑形 + 机会约束"。
零第三方依赖，运行 `python rs_ccmpc.py` 验证。
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Tuple

# ==================== 0. 问题设定 ====================

ACTIONS = ("fast", "steady", "cautious", "diagnose")

# dx: 前进一步进度; dR: 可靠性变化; dc: 姿态置信度变化;
# cost: 动作成本; risk: 基准失效风险系数
ACTION_SPEC: Dict[str, Dict[str, float]] = {
    "fast":     {"dx": 1.20, "dR": -0.035, "dc": -0.030, "cost": 0.05, "risk": 0.35},
    "steady":   {"dx": 0.80, "dR": -0.010, "dc":  0.000, "cost": 0.03, "risk": 0.12},
    "cautious": {"dx": 0.45, "dR":  0.025, "dc":  0.030, "cost": 0.04, "risk": 0.03},
    "diagnose": {"dx": 0.00, "dR":  0.045, "dc":  0.060, "cost": 0.10, "risk": 0.00},
}

GOAL = 10.0
HORIZON = 4
MAX_STEPS = 60
R_TARGET = 0.80       # 可靠性目标（来自共享水平线 τ）
R_MIN = 0.72          # 硬可靠性下限（安全约束）
C_MIN = 0.35          # 姿态置信度下限
ALPHA_RISK = 0.12     # 机会约束风险预算（union bound）
GAMMA = 0.95


def clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, v))


@dataclass
class State:
    x: float = 0.0
    R: float = 0.88
    c: float = 0.75


@dataclass
class RewardDesigner:
    """奖励设计：任务项 + 可靠性/姿态塑形项 + 势函数塑形 + 对偶自适应。"""
    task: float = 1.0
    rel: float = 2.0
    pose: float = 1.2
    risk: float = 3.0
    cost: float = 0.5
    phi_R: float = 0.20
    phi_c: float = 0.20
    dual_lr: float = 0.15
    lam_rel: float = 0.0

    def phi(self, s: State) -> float:
        # 上界为 0 的势函数：超过目标后不再给额外奖励，避免"停在安全区"
        return (self.phi_R * (min(s.R, R_TARGET) - R_TARGET)
                + self.phi_c * (min(s.c, C_MIN) - C_MIN))

    def reward(self, s: State, a: str, s2: State, p_fail: float) -> float:
        sp = ACTION_SPEC[a]
        r = self.task * (s2.x - s.x)
        r -= self.rel * max(0.0, R_TARGET - s2.R)
        r -= self.pose * max(0.0, C_MIN - s2.c)
        r -= self.risk * p_fail
        r -= self.cost * sp["cost"]
        r += GAMMA * self.phi(s2) - self.phi(s)
        return r

    def dual_update(self, realized_reliability: float) -> float:
        """对偶上升：可靠性低于目标时增大可靠性塑形权重。"""
        self.lam_rel = max(0.0, self.lam_rel + self.dual_lr * (R_TARGET - realized_reliability))
        self.rel = 2.0 + self.lam_rel
        return self.lam_rel


# ==================== 1. 预测模型 ====================

@dataclass
class PredictiveModel:
    """可靠性-姿态增广动力学，供 MPC 前瞻使用（略微低估可靠性以抗模型失配）。"""
    drift_R: float = -0.004
    drift_c: float = -0.005

    def step(self, s: State, a: str) -> Tuple[State, float]:
        sp = ACTION_SPEC[a]
        x2 = min(GOAL, s.x + sp["dx"])
        R2 = clamp(s.R + sp["dR"] + self.drift_R)
        c2 = clamp(s.c + sp["dc"] + self.drift_c)
        # 失效概率随可靠性余量与姿态置信度恶化而升高
        p_fail = sp["risk"] * (1.0 - s.R) * (1.0 + 1.5 * (1.0 - s.c))
        return State(x2, R2, c2), p_fail


# ==================== 2. 奖励塑形机会约束 MPC ====================

class RSCCMPC:
    def __init__(self, designer: RewardDesigner, model: PredictiveModel,
                 horizon: int = HORIZON, alpha: float = ALPHA_RISK):
        self.designer = designer
        self.model = model
        self.H = horizon
        self.alpha = alpha
        self.plans_evaluated = 0

    def _rollout(self, s0: State, seq: Tuple[str, ...]):
        s = s0
        total = 0.0
        risk = 0.0
        feasible = True
        for a in seq:
            s2, p_fail = self.model.step(s, a)
            total += self.designer.reward(s, a, s2, p_fail)
            risk += p_fail
            if s2.R < R_MIN or s2.c < C_MIN or risk > self.alpha:
                feasible = False
                break
            if s2.x >= GOAL:
                total += 5.0  # 提前到达终点奖励
                break
            s = s2
        return total, risk, feasible

    def _sequences(self, depth: int):
        if depth == 0:
            yield ()
            return
        for head in ACTIONS:
            for tail in self._sequences(depth - 1):
                yield (head,) + tail

    def plan(self, s: State) -> str:
        """枚举有限时域动作序列，选满足机会约束的最优序列的首动作。"""
        best_seq: Tuple[str, ...] = ("steady",)
        best_val = -math.inf
        all_seqs = list(self._sequences(self.H))
        for seq in all_seqs:
            self.plans_evaluated += 1
            val, _, feasible = self._rollout(s, seq)
            if feasible and val > best_val:
                best_val = val
                best_seq = seq
        if best_val == -math.inf:
            # 无可行序列：退回最保守动作（递归可行性保护）
            return "diagnose"
        return best_seq[0]


# ==================== 3. 真实环境（含随机失效与模型失配） ====================

@dataclass
class EnvStats:
    completed: bool = False
    steps: int = 0
    failures: int = 0
    violations: int = 0
    reward: float = 0.0
    final_x: float = 0.0
    final_R: float = 0.0
    final_c: float = 0.0


class Environment:
    def __init__(self, seed: int):
        self.rng = random.Random(seed)

    def step(self, s: State, a: str) -> Tuple[State, bool]:
        sp = ACTION_SPEC[a]
        noise = self.rng.gauss(0.0, 0.02)
        x2 = min(GOAL, s.x + sp["dx"] + self.rng.gauss(0.0, 0.03))
        R2 = clamp(s.R + sp["dR"] - 0.006 + noise)
        c2 = clamp(s.c + sp["dc"] - 0.006 + self.rng.gauss(0.0, 0.025))
        p_fail = sp["risk"] * (1.0 - s.R) * (1.0 + 1.5 * (1.0 - s.c))
        failed = self.rng.random() < p_fail
        if failed:
            x2 = max(s.x, x2 - sp["dx"] * 0.7)
            R2 = clamp(R2 - 0.05)
            c2 = clamp(c2 - 0.06)
        return State(x2, R2, c2), failed


def run_episode(policy: str, seed: int, designer: RewardDesigner,
                model: PredictiveModel) -> EnvStats:
    env = Environment(seed)
    s = State()
    stats = EnvStats()
    eval_designer = RewardDesigner()
    if policy == "rs_ccmpc":
        planner = RSCCMPC(designer, model)
        planner.plans_evaluated = 0
    else:
        planner = None

    for t in range(MAX_STEPS):
        if policy == "greedy":
            a = "fast"
        elif policy == "reactive":
            if s.R < R_TARGET or s.c < C_MIN:
                a = "diagnose" if s.R < R_TARGET else "cautious"
            else:
                a = "fast"
        elif policy == "ccmpc_plain":
            plain = RewardDesigner(task=1.0, rel=0.0, pose=0.0, risk=0.0,
                                   cost=0.05, phi_R=0.0, phi_c=0.0)
            a = RSCCMPC(plain, model).plan(s)
        elif policy == "rs_ccmpc":
            a = planner.plan(s)
        else:
            raise ValueError(policy)

        s2, failed = env.step(s, a)
        # 用真实转移计算奖励（奖励设计器 + 势函数）
        sp = ACTION_SPEC[a]
        p_fail = sp["risk"] * (1.0 - s.R) * (1.0 + 1.5 * (1.0 - s.c))
        stats.reward += eval_designer.reward(s, a, s2, p_fail)
        if failed:
            stats.failures += 1
        if s2.R < R_MIN or s2.c < C_MIN:
            stats.violations += 1
        if policy == "rs_ccmpc":
            designer.dual_update(s2.R)
        s = s2
        stats.steps = t + 1
        if planner is not None:
            stats.__dict__["plans"] = getattr(stats, "plans", 0) + planner.plans_evaluated
            planner.plans_evaluated = 0
        if s.x >= GOAL:
            stats.completed = True
            break

    stats.final_x = s.x
    stats.final_R = s.R
    stats.final_c = s.c
    return stats


def evaluate(policy: str, seeds: int = 20) -> Dict[str, float]:
    designer = RewardDesigner()
    model = PredictiveModel()
    results: List[EnvStats] = []
    for seed in range(seeds):
        d = RewardDesigner()
        results.append(run_episode(policy, seed, d, model))
    n = len(results)
    return {
        "completion": sum(r.completed for r in results) / n,
        "steps": sum(r.steps for r in results) / n,
        "failures": sum(r.failures for r in results) / n,
        "violations": sum(r.violations for r in results) / n,
        "reward": sum(r.reward for r in results) / n,
        "final_x": sum(r.final_x for r in results) / n,
        "final_R": sum(r.final_R for r in results) / n,
        "final_c": sum(r.final_c for r in results) / n,
    }


def main() -> None:
    print("=" * 70)
    print("[RS-CCMPC] 奖励塑形 + 机会约束模型预测控制")
    print("=" * 70)
    policies = [
        ("greedy", "B0 贪心任务奖励"),
        ("reactive", "B1 阈值反应式 (SC-GAM-CCG 风格)"),
        ("ccmpc_plain", "B2 机会约束 MPC（纯任务奖励）"),
        ("rs_ccmpc", "B3 RS-CCMPC（奖励塑形+机会约束+对偶）"),
    ]
    print(f"{'策略':<38}{'完成率':>8}{'步数':>7}{'失效':>7}{'越界':>7}{'回报':>9}{'终R':>7}{'终c':>7}")
    summary = {}
    for key, name in policies:
        m = evaluate(key)
        summary[key] = m
        print(f"{name:<38}{m['completion']:>8.2f}{m['steps']:>7.1f}"
              f"{m['failures']:>7.2f}{m['violations']:>7.2f}"
              f"{m['reward']:>9.2f}{m['final_R']:>7.3f}{m['final_c']:>7.3f}")

    # 对偶自适应演示：可靠性持续低于目标 -> 权重上升
    d = RewardDesigner()
    hist = []
    for _ in range(5):
        hist.append(round(d.dual_update(0.65), 4))
    print("\n[对偶自适应] 可靠性持续=0.65 时 lam_rel 轨迹:", hist)

    # 机会约束可行性演示：horizon 内风险预算
    print(f"[机会约束] alpha={ALPHA_RISK}, horizon={HORIZON}, "
          f"pruning='无可行序列时退回 diagnose'")
    print("\n" + "=" * 70)
    print("[本轮最大风险] 预测模型失配会使机会约束与真实失效概率脱节，")
    print("             奖励塑形仍可能被策略利用（reward hacking）。")
    print("=" * 70)


if __name__ == "__main__":
    main()
