#!/usr/bin/env python3
"""CoST-EMBC: Compositional Skill Transfer with Reliability Contracts.

本轮承接第 5 轮 SC-GAM-CCG（共享控制水平线 / 全局姿态记忆 / 协同成本引导），
引入灵感词「技能组合」与「迁移学习」：
  - 技能组合：用带前置/后置条件的原子技能构造 DAG/序列，并允许同签名技能做
    并行回退（fallback），以可靠性契约保证组合有效；
  - 迁移学习：用任务上下文相似度对源任务技能计数做加权伪计数迁移，并加入
    基于上下文距离的迁移门控（gate），避免负迁移；
  - 承接：技能可靠性的几何平均水平线决定哪些技能进入可组合池，隔离技能把
    FMEA 诊断输出到共享池；成本目标沿用 CCG 的拉格朗日加权思路。

零第三方依赖：python cost_embc.py
"""
from __future__ import annotations

import math
import random
import statistics
from dataclasses import dataclass, field
from typing import Dict, FrozenSet, List, Optional, Sequence, Tuple

Literal = str
Context = Tuple[float, float]


# ==================== 1. 原子技能与可靠性信念 ====================

@dataclass(frozen=True)
class Skill:
    name: str
    pre: FrozenSet[str]
    add: FrozenSet[str]
    delete: FrozenSet[str]
    cost: float
    base_p: float
    sensitivity: Tuple[float, float]
    failure_modes: Tuple[str, ...] = ()

    def signature(self) -> Tuple[FrozenSet[str], FrozenSet[str], FrozenSet[str]]:
        return (self.pre, self.add, self.delete)

    def true_p(self, ctx: Context) -> float:
        penalty = self.sensitivity[0] * ctx[0] + self.sensitivity[1] * ctx[1]
        return min(0.99, max(0.05, self.base_p - penalty))


@dataclass
class SkillBelief:
    """Beta(alpha, beta) 后验；amp 是正态近似的 z 值（单侧 95%）。"""
    alpha: float = 0.5
    beta: float = 0.5
    z: float = 1.645

    def mean(self) -> float:
        return self.alpha / (self.alpha + self.beta)

    def var(self) -> float:
        a, b = self.alpha, self.beta
        return a * b / ((a + b) ** 2 * (a + b + 1.0))

    def interval(self) -> Tuple[float, float]:
        m = self.mean()
        sd = math.sqrt(max(0.0, self.var()))
        lo = max(0.001, min(0.999, m - self.z * sd))
        hi = max(0.001, min(0.999, m + self.z * sd))
        return lo, hi

    def lcb(self) -> float:
        return self.interval()[0]

    def update(self, success: bool) -> None:
        if success:
            self.alpha += 1.0
        else:
            self.beta += 1.0


def make_skill_library() -> Dict[str, Skill]:
    return {
        s.name: s
        for s in [
            Skill("calibrate", frozenset({"robot_home", "hand_empty"}),
                  frozenset({"calibrated"}), frozenset(), 2.0, 0.95, (0.02, 0.02),
                  ("sensor_drift",)),
            Skill("move_to_table", frozenset({"robot_home"}),
                  frozenset({"robot_table"}), frozenset({"robot_home"}), 3.0, 0.96,
                  (0.03, 0.05), ("wheel_slip",)),
            Skill("move_to_table_cal", frozenset({"robot_home", "calibrated"}),
                  frozenset({"robot_table"}), frozenset({"robot_home"}), 2.0, 0.97,
                  (0.01, 0.02), ("wheel_slip",)),
            Skill("pick_visual", frozenset({"robot_table", "block_table", "hand_empty"}),
                  frozenset({"holding"}), frozenset({"hand_empty", "block_table"}),
                  2.0, 0.93, (0.12, 0.02), ("occlusion",)),
            Skill("pick_tactile", frozenset({"robot_table", "block_table", "hand_empty"}),
                  frozenset({"holding"}), frozenset({"hand_empty", "block_table"}),
                  3.0, 0.91, (0.02, 0.08), ("slip",)),
            Skill("move_to_shelf", frozenset({"robot_table", "holding"}),
                  frozenset({"robot_shelf"}), frozenset({"robot_table"}), 3.0, 0.96,
                  (0.03, 0.05), ("wheel_slip",)),
            Skill("move_to_shelf_cal", frozenset({"robot_table", "holding", "calibrated"}),
                  frozenset({"robot_shelf"}), frozenset({"robot_table"}), 2.0, 0.97,
                  (0.01, 0.02), ("wheel_slip",)),
            Skill("place", frozenset({"robot_shelf", "holding"}),
                  frozenset({"block_shelf", "hand_empty"}), frozenset({"holding"}),
                  2.0, 0.95, (0.03, 0.04), ("tilt",)),
        ]
    }


# ==================== 2. 迁移学习：相似度加权伪计数 + 门控 ====================

@dataclass
class SourceExperience:
    ctx: Context
    counts: Dict[str, Tuple[int, int]]  # skill -> (successes, trials)


def ctx_distance(a: Context, b: Context) -> float:
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def transfer_beliefs(
    target_ctx: Context,
    skills: Dict[str, Skill],
    sources: Sequence[SourceExperience],
    sigma: float = 0.25,
    gate_rho: float = 0.35,
    use_gate: bool = True,
    use_similarity: bool = True,
) -> Tuple[Dict[str, SkillBelief], Dict[str, float]]:
    """返回每个技能的 Beta 后验与总迁移权重（用于诊断）。"""
    beliefs: Dict[str, SkillBelief] = {}
    reused: Dict[str, float] = {}
    for name in skills:
        alpha, beta = 0.5, 0.5
        total_w = 0.0
        for src in sources:
            d = ctx_distance(target_ctx, src.ctx)
            if use_gate and d > gate_rho:
                continue
            if use_similarity:
                w = math.exp(-(d * d) / (2.0 * sigma * sigma))
            else:
                w = 1.0
            if w <= 1e-6:
                continue
            succ, n = src.counts.get(name, (0, 0))
            alpha += w * succ
            beta += w * (n - succ)
            total_w += w
        beliefs[name] = SkillBelief(alpha, beta)
        reused[name] = total_w
    return beliefs, reused


def update_with_target_data(
    beliefs: Dict[str, SkillBelief],
    target_counts: Dict[str, Tuple[int, int]],
) -> None:
    for name, (succ, n) in target_counts.items():
        b = beliefs[name]
        b.alpha += succ
        b.beta += (n - succ)


# ==================== 3. 技能组合：符号规划 + 可靠性契约 ====================

@dataclass
class StageOption:
    skills: Tuple[Skill, ...]
    reliability_lcb: float
    reliability_est: float
    cost: float
    frechet_lcb: float


@dataclass
class Plan:
    stages: Tuple[StageOption, ...]
    reliability_lcb: float
    reliability_est: float
    frechet_lcb: float
    cost: float
    goal_reachable: bool = True


def build_signature_groups(skills: Dict[str, Skill]):
    groups: Dict[Tuple[FrozenSet[str], FrozenSet[str], FrozenSet[str]], List[Skill]] = {}
    for s in skills.values():
        groups.setdefault(s.signature(), []).append(s)
    return groups


def apply_signature(state: FrozenSet[str], sig) -> FrozenSet[str]:
    pre, add, delete = sig
    return (state - delete) | add


def enumerate_paths(
    initial: FrozenSet[str],
    goal: FrozenSet[str],
    groups,
    max_depth: int = 7,
    max_paths: int = 64,
) -> List[List[Tuple[FrozenSet[str], FrozenSet[str], FrozenSet[str]]]]:
    paths: List[List[Tuple[FrozenSet[str], FrozenSet[str], FrozenSet[str]]]] = []

    def dfs(state: FrozenSet[str], visited: FrozenSet[str], path):
        if len(paths) >= max_paths:
            return
        if goal.issubset(state):
            paths.append(list(path))
            return
        if len(path) >= max_depth:
            return
        for sig, _ in groups.items():
            pre, _, _ = sig
            if pre.issubset(state):
                nxt = apply_signature(state, sig)
                if nxt == state:
                    continue
                key = frozenset(nxt)
                if key in visited:
                    continue
                path.append(sig)
                dfs(nxt, visited | {key}, path)
                path.pop()

    dfs(initial, frozenset({initial}), [])
    return paths


def stage_options_for_group(
    group: Sequence[Skill],
    beliefs: Dict[str, SkillBelief],
) -> List[StageOption]:
    options: List[StageOption] = []
    singles: List[StageOption] = []
    for sk in group:
        lo, _hi = beliefs[sk.name].interval()
        mean = beliefs[sk.name].mean()
        singles.append(StageOption((sk,), lo, mean, sk.cost, lo))
    options.extend(singles)
    # 同签名技能可做并行回退：可靠性按独立假设 1-(1-l1)(1-l2)，
    # 保守 Fréchet 下界为 max(l1,l2)；期望成本 c1 + (1-p1)*c2。
    for i in range(len(group)):
        for j in range(i + 1, len(group)):
            s1, s2 = group[i], group[j]
            b1, b2 = beliefs[s1.name], beliefs[s2.name]
            l1, l2 = b1.lcb(), b2.lcb()
            p1 = b1.mean()
            rel_lcb = 1.0 - (1.0 - l1) * (1.0 - l2)
            rel_est = 1.0 - (1.0 - b1.mean()) * (1.0 - b2.mean())
            cost = s1.cost + (1.0 - p1) * s2.cost
            options.append(StageOption((s1, s2), rel_lcb, rel_est, cost, max(l1, l2)))
    # 去掉被支配选项（可靠性更高且成本不高于另者）
    pruned: List[StageOption] = []
    for o in options:
        dominated = any(
            (p.reliability_lcb >= o.reliability_lcb and p.cost <= o.cost)
            and (p.reliability_lcb > o.reliability_lcb or p.cost < o.cost)
            for p in options
        )
        if not dominated:
            pruned.append(o)
    return pruned if pruned else options[:1]


def plan_composition(
    initial: FrozenSet[str],
    goal: FrozenSet[str],
    skills: Dict[str, Skill],
    beliefs: Dict[str, SkillBelief],
    reliability_target: float,
) -> Optional[Plan]:
    groups = build_signature_groups(skills)
    paths = enumerate_paths(initial, goal, groups)
    if not paths:
        return None

    best_feasible: Optional[Plan] = None
    best_overall: Optional[Plan] = None

    for path in paths:
        option_lists = [stage_options_for_group(groups[sig], beliefs) for sig in path]
        # 路径很短（<=7），直接枚举组合
        def rec(idx: int, chosen: List[StageOption]):
            nonlocal best_feasible, best_overall
            if idx == len(option_lists):
                rel_lcb = 1.0
                rel_est = 1.0
                frechet = 1.0
                for opt in chosen:
                    rel_lcb *= opt.reliability_lcb
                    rel_est *= opt.reliability_est
                    # Fréchet 串联下界：max(0, l1+l2-1)（任意相关）
                    frechet = max(0.0, frechet + opt.frechet_lcb - 1.0)
                cost = sum(o.cost for o in chosen)
                plan = Plan(tuple(chosen), rel_lcb, rel_est, frechet, cost)
                if best_overall is None or (
                    plan.reliability_lcb > best_overall.reliability_lcb
                    or (
                        abs(plan.reliability_lcb - best_overall.reliability_lcb) < 1e-12
                        and plan.cost < best_overall.cost
                    )
                ):
                    best_overall = plan
                if rel_lcb >= reliability_target:
                    if best_feasible is None or (
                        plan.cost < best_feasible.cost
                        or (
                            abs(plan.cost - best_feasible.cost) < 1e-12
                            and plan.reliability_lcb > best_feasible.reliability_lcb
                        )
                    ):
                        best_feasible = plan
                return
            for opt in option_lists[idx]:
                chosen.append(opt)
                rec(idx + 1, chosen)
                chosen.pop()

        rec(0, [])
    return best_feasible if best_feasible is not None else best_overall


# ==================== 4. 真值执行与可靠性评估 ====================

def plan_true_reliability(plan: Plan, ctx: Context) -> float:
    rel = 1.0
    for stage in plan.stages:
        if len(stage.skills) == 1:
            stage_rel = stage.skills[0].true_p(ctx)
        else:
            p1, p2 = (sk.true_p(ctx) for sk in stage.skills)
            stage_rel = 1.0 - (1.0 - p1) * (1.0 - p2)
        rel *= stage_rel
    return rel


def execute_plan(
    plan: Plan,
    ctx: Context,
    beliefs: Dict[str, SkillBelief],
    rng: random.Random,
) -> Tuple[bool, float]:
    total_cost = 0.0
    for stage in plan.stages:
        stage_ok = False
        for sk in stage.skills:
            total_cost += sk.cost
            ok = rng.random() < sk.true_p(ctx)
            beliefs[sk.name].update(ok)
            if ok:
                stage_ok = True
                break
        if not stage_ok:
            return False, total_cost
    return True, total_cost


# ==================== 5. 仿真基础设施 ====================

INITIAL = frozenset({"robot_home", "block_table", "hand_empty"})
GOAL = frozenset({"block_shelf", "hand_empty"})
SOURCE_CONTEXTS: List[Context] = [
    (0.05, 0.05), (0.15, 0.20), (0.25, 0.10), (0.10, 0.30),
]
TARGET_CONTEXTS: List[Context] = [
    (0.12, 0.12),  # 近源：应触发迁移
    (0.30, 0.25),  # 中近：部分迁移
    (0.85, 0.85),  # 远源：门控应关闭
    (0.75, 0.15),  # 远源偏置：门控应关闭
]


def sample_counts(
    skills: Dict[str, Skill], ctx: Context, n: int, rng: random.Random
) -> Dict[str, Tuple[int, int]]:
    out = {}
    for name, sk in skills.items():
        p = sk.true_p(ctx)
        succ = sum(1 for _ in range(n) if rng.random() < p)
        out[name] = (succ, n)
    return out


def make_source_experience(
    skills: Dict[str, Skill], rng: random.Random, n_per_skill: int = 25
) -> List[SourceExperience]:
    return [
        SourceExperience(ctx, sample_counts(skills, ctx, n_per_skill, rng))
        for ctx in SOURCE_CONTEXTS
    ]


def method_beliefs(
    method: str,
    target_ctx: Context,
    skills: Dict[str, Skill],
    sources: Sequence[SourceExperience],
    target_counts: Dict[str, Tuple[int, int]],
) -> Tuple[Dict[str, SkillBelief], Dict[str, float]]:
    if method == "scratch":
        beliefs = {name: SkillBelief() for name in skills}
        reused = {name: 0.0 for name in skills}
    elif method == "naive_all":
        beliefs, reused = transfer_beliefs(
            target_ctx, skills, sources,
            use_gate=False, use_similarity=False,
        )
    elif method == "similarity_no_gate":
        beliefs, reused = transfer_beliefs(
            target_ctx, skills, sources,
            use_gate=False, use_similarity=True,
        )
    else:  # "cost" / CoST
        beliefs, reused = transfer_beliefs(
            target_ctx, skills, sources,
            use_gate=True, use_similarity=True,
        )
    update_with_target_data(beliefs, target_counts)
    return beliefs, reused


# ==================== 6. 实验：组合选择 + 在线适应 ====================

def run_experiment(
    reliability_target: float = 0.66,
    online_episodes: int = 30,
    seeds: int = 40,
) -> None:
    skills = make_skill_library()
    methods = ["scratch", "naive_all", "similarity_no_gate", "cost"]
    regimes = {"near": TARGET_CONTEXTS[:2], "far": TARGET_CONTEXTS[2:]}

    zero_stats = {
        r: {m: {"rel": [], "sat": [], "cert": [], "cost": [], "lcb": []}
            for m in methods}
        for r in regimes
    }
    online_stats = {
        r: {m: {"succ": [], "rel": [], "cost": [], "cert_frac": [],
                "cert_ep": []}
            for m in methods}
        for r in regimes
    }

    for seed in range(seeds):
        rng = random.Random(1000 + seed)
        sources = make_source_experience(skills, rng, n_per_skill=25)
        for regime_name, ctx_list in regimes.items():
            for ctx in ctx_list:
                target_counts = sample_counts(skills, ctx, 2, rng)
                for method in methods:
                    beliefs, _ = method_beliefs(
                        method, ctx, skills, sources, target_counts
                    )
                    plan = plan_composition(
                        INITIAL, GOAL, skills, beliefs, reliability_target
                    )
                    if plan is None:
                        continue
                    true_rel = plan_true_reliability(plan, ctx)
                    zs = zero_stats[regime_name][method]
                    zs["rel"].append(true_rel)
                    zs["sat"].append(1.0 if true_rel >= reliability_target else 0.0)
                    zs["cert"].append(
                        1.0 if plan.reliability_lcb >= reliability_target else 0.0
                    )
                    zs["cost"].append(plan.cost)
                    zs["lcb"].append(plan.reliability_lcb)

                # 在线适应：用当前信念规划→执行→更新
                for method in methods:
                    beliefs, _ = method_beliefs(
                        method, ctx, skills, sources, target_counts
                    )
                    succ_count = 0
                    cert_count = 0
                    cost_sum = 0.0
                    rel_sum = 0.0
                    first_cert = None
                    rng_exec = random.Random(
                        50000 + seed * 97 + int(ctx[0] * 1000) + int(ctx[1] * 100)
                    )
                    for ep in range(online_episodes):
                        plan = plan_composition(
                            INITIAL, GOAL, skills, beliefs, reliability_target
                        )
                        if plan is None:
                            break
                        rel_sum += plan_true_reliability(plan, ctx)
                        if plan.reliability_lcb >= reliability_target:
                            cert_count += 1
                            if first_cert is None:
                                first_cert = ep + 1
                        ok, cost = execute_plan(plan, ctx, beliefs, rng_exec)
                        cost_sum += cost
                        succ_count += 1 if ok else 0
                    os_ = online_stats[regime_name][method]
                    os_["succ"].append(succ_count / online_episodes)
                    os_["rel"].append(rel_sum / online_episodes)
                    os_["cost"].append(cost_sum / online_episodes)
                    os_["cert_frac"].append(cert_count / online_episodes)
                    os_["cert_ep"].append(
                        first_cert if first_cert is not None else online_episodes + 5
                    )

    # ---- 报告 ----
    print("=" * 72)
    print("CoST-EMBC 仿真：技能组合 + 迁移学习（承接 SC-GAM-CCG）")
    print("=" * 72)
    print(f"可靠性目标 R_target = {reliability_target}, seeds = {seeds}, "
          f"online_episodes = {online_episodes}")

    print("\n[A] 上下文距离与迁移门控（sigma=0.25, rho=0.35）")
    for ctx in TARGET_CONTEXTS:
        dists = [round(ctx_distance(ctx, s), 3) for s in SOURCE_CONTEXTS]
        wgate = [round(math.exp(-(d * d) / (2 * 0.25 ** 2)), 3) if d <= 0.35 else 0.0
                 for d in dists]
        print(f"  ctx={ctx}  dists={dists}  gate_weights={wgate}  "
              f"active={sum(1 for w in wgate if w > 0)}")

    for regime_name in ["near", "far"]:
        print(f"\n[B-{regime_name}] 零样本规划（目标 2 次/技能 + 源经验，40 seeds）")
        print(f"  {'method':<20}{'true_rel':>9}{'satisfy':>9}{'certified':>10}"
              f"{'lcb':>8}{'cost':>7}")
        for m in methods:
            z = zero_stats[regime_name][m]
            print(f"  {m:<20}{statistics.mean(z['rel']):>9.4f}"
                  f"{statistics.mean(z['sat']):>9.3f}"
                  f"{statistics.mean(z['cert']):>10.3f}"
                  f"{statistics.mean(z['lcb']):>8.3f}"
                  f"{statistics.mean(z['cost']):>7.2f}")

        print(f"\n[C-{regime_name}] 在线适应（{online_episodes} episodes，每 episode 重规划）")
        print(f"  {'method':<20}{'success':>9}{'true_rel':>9}{'cert_ep':>9}"
              f"{'cert_frac':>10}{'cost/ep':>8}")
        for m in methods:
            o = online_stats[regime_name][m]
            print(f"  {m:<20}{statistics.mean(o['succ']):>9.4f}"
                  f"{statistics.mean(o['rel']):>9.4f}"
                  f"{statistics.mean(o['cert_ep']):>9.2f}"
                  f"{statistics.mean(o['cert_frac']):>10.3f}"
                  f"{statistics.mean(o['cost']):>8.2f}")

    print("\n[D] 示例组合（近源 ctx=(0.12,0.12)，CoST）")
    rng = random.Random(42)
    sources = make_source_experience(skills, rng, n_per_skill=25)
    ctx = TARGET_CONTEXTS[0]
    target_counts = sample_counts(skills, ctx, 2, rng)
    beliefs, _ = method_beliefs("cost", ctx, skills, sources, target_counts)
    plan = plan_composition(INITIAL, GOAL, skills, beliefs, reliability_target)
    if plan:
        for i, st in enumerate(plan.stages):
            names = " + ".join(sk.name for sk in st.skills)
            print(f"  stage {i + 1}: {names:<44} lcb={st.reliability_lcb:.3f} "
                  f"cost={st.cost:.2f}")
        print(f"  total: lcb={plan.reliability_lcb:.4f} "
              f"est={plan.reliability_est:.4f} "
              f"frechet_lcb={plan.frechet_lcb:.4f} cost={plan.cost:.2f} "
              f"true={plan_true_reliability(plan, ctx):.4f}")

    print("\n[风险] 本轮最大风险：")
    print("  源任务与目标任务的上下文相似度由手工/在线核函数估计，若上下文描述")
    print("  遗漏关键隐变量（如物体材质变化），门控仍可能放行错误迁移，使组合")
    print("  可靠性下界失真。")


if __name__ == "__main__":
    run_experiment()
