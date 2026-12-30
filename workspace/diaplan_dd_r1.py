#!/usr/bin/env python3
"""DiaPlan: Dialogue-Aware Decision Planning with Coupled Value of Information.

灵感词：决策规划 / 对话管理
承接第 7 轮 Geo-Flex-GNN（意图先验 + 几何拓扑 + 全身控制），
把“先对话再规划”的流水线改为“规划价值驱动的对话管理”：
  对话动作只有在能提升规划价值、且足以解除不可逆动作的安全约束时才被触发。

运行：PYTHONPATH=.pylibs python diaplan_dd_r1.py
"""

import math
import numpy as np
from dataclasses import dataclass
from typing import Dict, List, Tuple, Optional

N_GOALS = 4
TAU_SAFE = 0.90          # 不可逆动作所需的后验置信阈值
REWARD_CORRECT = 1.0
REWARD_WRONG = -1.0
REWARD_SAFE = 0.35
PLAN_COST = 0.02
INIT_ACC = 0.55          # 初始自然语言指令的准确率
STATIC_ACC = 0.88
CONFIRM_ACC = 0.93
STATIC_COST = 0.10
CONFIRM_COST = 0.07
HORIZON = 3
ENTROPY_TH = 0.75
N_EPISODES = 4000
SEED = 20261230


def normalize(v: np.ndarray) -> np.ndarray:
    v = np.asarray(v, dtype=float)
    s = v.sum()
    return v / s if s > 0 else np.ones_like(v) / len(v)


def entropy(b: np.ndarray) -> float:
    b = b[b > 0]
    return float(-(b * np.log(b)).sum())


@dataclass(frozen=True)
class Query:
    name: str
    subset: Tuple[int, ...]
    acc: float
    cost: float


STATIC_QUERIES = [
    Query("q_group_01", (0, 1), STATIC_ACC, STATIC_COST),
    Query("q_group_02", (0, 2), STATIC_ACC, STATIC_COST),
    Query("q_group_03", (0, 3), STATIC_ACC, STATIC_COST),
]


def confirm_query(b: np.ndarray) -> Query:
    k = int(np.argmax(b))
    return Query(f"confirm_{k}", (k,), CONFIRM_ACC, CONFIRM_COST)


def observe_prob(q: Query, y: int, theta: int) -> float:
    in_sub = theta in q.subset
    if y == 1:
        return q.acc if in_sub else 1.0 - q.acc
    return 1.0 - q.acc if in_sub else q.acc


def update(b: np.ndarray, q: Query, y: int) -> np.ndarray:
    lik = np.array([observe_prob(q, y, k) for k in range(N_GOALS)])
    return normalize(b * lik)


def obs_probability(b: np.ndarray, q: Query, y: int) -> float:
    return float(sum(b[k] * observe_prob(q, y, k) for k in range(N_GOALS)))


def plan_value(b: np.ndarray, plan: str) -> float:
    if plan == "safe":
        return REWARD_SAFE - PLAN_COST
    k = int(plan[1:])
    exp = b[k] * REWARD_CORRECT + (1.0 - b[k]) * REWARD_WRONG
    return exp - PLAN_COST


def allowed_plans(b: np.ndarray, safety: bool = True) -> List[str]:
    plans = ["safe"]
    for k in range(N_GOALS):
        if (not safety) or b[k] >= TAU_SAFE:
            plans.append(f"p{k}")
    return plans


def best_plan(b: np.ndarray, safety: bool = True) -> Tuple[str, float]:
    plans = allowed_plans(b, safety)
    best = max(plans, key=lambda p: (plan_value(b, p), p == "safe"))
    return best, plan_value(b, best)


def dialog_candidates(b: np.ndarray) -> List[Query]:
    return STATIC_QUERIES + [confirm_query(b)]


def solve_voi(b: np.ndarray, horizon: int, safety: bool = True,
              cache: Optional[Dict] = None) -> Tuple[float, Tuple[str, object]]:
    """有限时域联合求解：返回 (价值, ('plan', plan) 或 ('dialog', query))."""
    if cache is None:
        cache = {}
    key = (tuple(np.round(b, 8)), horizon, safety)
    if key in cache:
        return cache[key]
    p_best, p_val = best_plan(b, safety)
    best_val, best_act = p_val, ("plan", p_best)
    if horizon > 0:
        for q in dialog_candidates(b):
            ev = -q.cost
            for y in (0, 1):
                py = obs_probability(b, q, y)
                if py <= 1e-12:
                    continue
                by = update(b, q, y)
                ev += py * solve_voi(by, horizon - 1, safety, cache)[0]
            if ev > best_val + 1e-9:
                best_val, best_act = ev, ("dialog", q)
    cache[key] = (best_val, best_act)
    return best_val, best_act


def entropy_gain(b: np.ndarray, q: Query) -> float:
    h0 = entropy(b)
    h1 = entropy(update(b, q, 1))
    h0_ = entropy(update(b, q, 0))
    p1 = obs_probability(b, q, 1)
    return h0 - (p1 * h1 + (1 - p1) * h0_)


def init_belief(theta: int, rng: np.random.Generator) -> np.ndarray:
    """初始自然语言指令：以 INIT_ACC 命中真实目标，其余均匀混淆。"""
    obs = theta if rng.random() < INIT_ACC else int(rng.integers(0, N_GOALS))
    lik = np.full(N_GOALS, (1.0 - INIT_ACC) / (N_GOALS - 1))
    lik[obs] = INIT_ACC
    return normalize(lik)


def choose_response(theta: int, q: Query, rng: np.random.Generator) -> int:
    p1 = observe_prob(q, 1, theta)
    return 1 if rng.random() < p1 else 0


def run_policy(policy: str, theta: int, b0: np.ndarray,
               rng: np.random.Generator) -> Dict:
    b = b0.copy()
    turns = 0
    comm_cost = 0.0
    done = False
    plan = None
    if policy == "no_dialog":
        plan, _ = best_plan(b, safety=True)
        done = True
    elif policy == "ask_all":
        for q in STATIC_QUERIES:
            y = choose_response(theta, q, rng)
            b = update(b, q, y)
            turns += 1
            comm_cost += q.cost
        plan, _ = best_plan(b, safety=True)
        done = True
    while not done:
        if policy == "entropy_greedy":
            if turns >= HORIZON or entropy(b) <= ENTROPY_TH:
                plan, _ = best_plan(b, safety=True)
                done = True
                break
            q = max(dialog_candidates(b),
                    key=lambda qq: entropy_gain(b, qq) - qq.cost)
            if entropy_gain(b, q) <= q.cost:
                plan, _ = best_plan(b, safety=True)
                done = True
                break
        else:
            if policy in ("diaplan", "diaplan_nosafety"):
                safety = policy == "diaplan"
                _, act = solve_voi(b, HORIZON - turns, safety=safety)
            elif policy == "diaplan_h1":
                _, act = solve_voi(b, max(0, 1 - turns), safety=True)
            else:
                raise ValueError(policy)
            if act[0] == "plan":
                plan = act[1]
                done = True
                break
            q = act[1]
        y = choose_response(theta, q, rng)
        b = update(b, q, y)
        turns += 1
        comm_cost += q.cost
        if turns >= HORIZON:
            plan, _ = best_plan(b, safety=True)
            done = True
    if plan == "safe":
        reward = REWARD_SAFE
        violation = 0
        success = 0
    else:
        k = int(plan[1:])
        if k == theta:
            reward = REWARD_CORRECT
            success = 1
            violation = 0
        else:
            reward = REWARD_WRONG
            success = 0
            violation = 1
    utility = reward - PLAN_COST - comm_cost
    return {
        "success": success,
        "violation": violation,
        "turns": turns,
        "comm_cost": comm_cost,
        "utility": utility,
        "reward": reward,
    }


POLICIES = [
    ("B1_NoDialog", "no_dialog"),
    ("B2_AskAll", "ask_all"),
    ("B3_EntropyGreedy", "entropy_greedy"),
    ("B4_DiaPlan", "diaplan"),
    ("B5_DiaPlan_H1", "diaplan_h1"),
    ("B6_DiaPlan_NoSafety", "diaplan_nosafety"),
]


def evaluate(policy_key: str) -> Dict[str, float]:
    rng = np.random.default_rng(SEED)
    rows = []
    for _ in range(N_EPISODES):
        theta = int(rng.integers(0, N_GOALS))
        b0 = init_belief(theta, rng)
        # 每条策略用同一 episode 的 theta/b0，但独立噪声流（同 seed 分层）
        pol_rng = np.random.default_rng(SEED + 17 * theta + len(rows))
        rows.append(run_policy(policy_key, theta, b0, pol_rng))
    return {
        "success": float(np.mean([r["success"] for r in rows])),
        "violation": float(np.mean([r["violation"] for r in rows])),
        "turns": float(np.mean([r["turns"] for r in rows])),
        "comm_cost": float(np.mean([r["comm_cost"] for r in rows])),
        "utility": float(np.mean([r["utility"] for r in rows])),
    }


def main() -> None:
    print("=== DiaPlan: dialogue-aware decision planning ===")
    print(f"episodes={N_EPISODES}, horizon={HORIZON}, tau_safe={TAU_SAFE}, "
          f"init_acc={INIT_ACC}, static_acc={STATIC_ACC}, confirm_acc={CONFIRM_ACC}")
    print(f"{'policy':<24}{'success':>9}{'violation':>11}{'turns':>8}"
          f"{'comm':>8}{'utility':>9}")
    results = {}
    for name, key in POLICIES:
        r = evaluate(key)
        results[name] = r
        print(f"{name:<24}{r['success']:>9.3f}{r['violation']:>11.3f}"
              f"{r['turns']:>8.2f}{r['comm_cost']:>8.3f}{r['utility']:>9.3f}")
    # 安全约束消融与 VOI 统计
    base = results["B1_NoDialog"]
    dp = results["B4_DiaPlan"]
    aa = results["B2_AskAll"]
    print("\n=== Key deltas ===")
    print(f"DiaPlan - NoDialog: success {dp['success']-base['success']:+.3f}, "
          f"utility {dp['utility']-base['utility']:+.3f}, "
          f"turns {dp['turns']-base['turns']:+.2f}")
    print(f"DiaPlan - AskAll:   success {dp['success']-aa['success']:+.3f}, "
          f"utility {dp['utility']-aa['utility']:+.3f}, "
          f"turns {dp['turns']-aa['turns']:+.2f}")
    print(f"Safety ablation violation: DiaPlan={dp['violation']:.3f} vs "
          f"NoSafety={results['B6_DiaPlan_NoSafety']['violation']:.3f}")
    # 一次 VOI 决策示例
    b_demo = normalize(np.array([0.55, 0.25, 0.12, 0.08]))
    val, act = solve_voi(b_demo, HORIZON, safety=True)
    print(f"\nDemo belief={np.round(b_demo,3).tolist()} -> "
          f"plan_val={best_plan(b_demo)[1]:.3f}, VOI={val:.3f}, "
          f"action={act[0]}:{getattr(act[1], 'name', act[1])}")


if __name__ == "__main__":
    main()
