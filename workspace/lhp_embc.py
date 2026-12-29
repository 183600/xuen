from __future__ import annotations
from dataclasses import dataclass, field, replace
from typing import Dict, List, Set, Tuple, Optional, FrozenSet
import math
import random

# ==================== 1. 平台抽象：能力档案 + 技能契约 ====================

@dataclass(frozen=True)
class Embodiment:
    """通用机器人平台上的一个具身能力档案（embodiment capability profile）。"""
    name: str
    capabilities: FrozenSet[str]
    dof: int = 7
    payload: float = 1.0
    reach: float = 0.8

    def supports(self, requires: FrozenSet[str]) -> bool:
        return requires.issubset(self.capabilities)


@dataclass(frozen=True)
class SkillContract:
    """平台无关任务节点与平台相关技能之间的契约。"""
    name: str
    effect: str
    requires: FrozenSet[str]
    cost: float
    risk: float
    reliability: float
    preconditions: FrozenSet[str] = field(default_factory=frozenset)

    def score(self, lambda_risk: float = 0.5) -> float:
        return (self.cost + lambda_risk * self.risk) / max(1e-6, self.reliability)


@dataclass(frozen=True)
class TaskNode:
    id: str
    effect: str
    weight: float = 1.0
    risk: float = 0.5
    deadline: Optional[float] = None


@dataclass
class TaskGraph:
    """平台无关的抽象长程任务图（DAG）：AND 依赖 + OR 技能备选。"""
    name: str
    nodes: Dict[str, TaskNode]
    edges: List[Tuple[str, str]]

    def topo_order(self) -> List[str]:
        indeg = {n: 0 for n in self.nodes}
        children: Dict[str, List[str]] = {n: [] for n in self.nodes}
        for u, v in self.edges:
            if u not in self.nodes or v not in self.nodes:
                raise ValueError(f"unknown edge {u}->{v}")
            children[u].append(v)
            indeg[v] += 1
        q = [n for n in self.nodes if indeg[n] == 0]
        out: List[str] = []
        while q:
            u = q.pop()
            out.append(u)
            for v in children[u]:
                indeg[v] -= 1
                if indeg[v] == 0:
                    q.append(v)
        if len(out) != len(self.nodes):
            raise ValueError("task graph contains a cycle")
        return out

    def parents(self, node_id: str) -> List[str]:
        return [u for u, v in self.edges if v == node_id]

    def children(self, node_id: str) -> List[str]:
        return [v for u, v in self.edges if u == node_id]

    def total_weight(self) -> float:
        return sum(n.weight for n in self.nodes.values())


@dataclass
class GroundedPlan:
    task: TaskGraph
    embodiment: Embodiment
    skills: Dict[str, SkillContract]
    infeasible: List[str] = field(default_factory=list)

    @property
    def feasible(self) -> bool:
        return not self.infeasible

    @property
    def total_cost(self) -> float:
        return sum(self.skills[n].cost for n in self.task.topo_order() if n in self.skills)

    def expected_survival(self) -> float:
        if not self.feasible:
            return 0.0
        p = 1.0
        for n in self.task.topo_order():
            p *= self.skills[n].reliability
        return p

    def describe(self) -> str:
        seq = [f"{self.task.nodes[n].effect}:{self.skills[n].name}"
               for n in self.task.topo_order() if n in self.skills]
        return " | ".join(seq)


class PlatformRegistry:
    """通用平台注册表：把抽象任务图编译到任意具身平台。"""

    def __init__(self) -> None:
        self.embodiments: Dict[str, Embodiment] = {}
        self.skills: List[SkillContract] = []

    def register_embodiment(self, emb: Embodiment) -> None:
        self.embodiments[emb.name] = emb

    def register_skill(self, skill: SkillContract) -> None:
        self.skills.append(skill)

    def candidate_skills(self, node: TaskNode, emb: Embodiment) -> List[SkillContract]:
        cands = [s for s in self.skills
                 if s.effect == node.effect and emb.supports(s.requires)]
        cands.sort(key=lambda s: s.score())
        return cands

    def ground(self, task: TaskGraph, emb: Embodiment,
               lambda_risk: float = 0.5) -> GroundedPlan:
        chosen: Dict[str, SkillContract] = {}
        infeasible: List[str] = []
        for nid in task.topo_order():
            node = task.nodes[nid]
            cands = [s for s in self.skills
                     if s.effect == node.effect
                     and emb.supports(s.requires)]
            if not cands:
                infeasible.append(nid)
                continue
            cands.sort(key=lambda s: s.score(lambda_risk))
            chosen[nid] = cands[0]
        return GroundedPlan(task, emb, chosen, infeasible)

    def alternatives(self, node: TaskNode, emb: Embodiment) -> List[SkillContract]:
        return self.candidate_skills(node, emb)

    def platform_invariance_report(self, task: TaskGraph,
                                   emb_names: Optional[List[str]] = None) -> Dict[str, dict]:
        names = emb_names or list(self.embodiments)
        out: Dict[str, dict] = {}
        for name in names:
            emb = self.embodiments[name]
            plan = self.ground(task, emb)
            out[name] = {
                "feasible": plan.feasible,
                "skills": {n: plan.skills[n].name for n in plan.skills},
                "cost": round(plan.total_cost, 3),
                "survival": round(plan.expected_survival(), 4),
                "infeasible": plan.infeasible,
            }
        return out


# ==================== 2. 全局进度账本 + PBRS ====================

class ProgressLedger:
    """跨平台共享的符号化进度账本；保存可回滚快照。"""

    def __init__(self, task: TaskGraph) -> None:
        self.task = task
        self.status: Dict[str, str] = {n: "pending" for n in task.nodes}
        self.completed_at: Dict[str, int] = {}
        self.step = 0
        self.resources: Dict[str, float] = {"energy": 1.0, "time": 0.0}
        self.history: List[Tuple[str, int, str]] = []

    def __deepcopy__(self) -> "ProgressLedger":
        clone = ProgressLedger(self.task)
        clone.status = dict(self.status)
        clone.completed_at = dict(self.completed_at)
        clone.step = self.step
        clone.resources = dict(self.resources)
        clone.history = list(self.history)
        return clone

    def snapshot(self) -> "ProgressLedger":
        return self.__deepcopy__()

    def rollback(self, snap: "ProgressLedger") -> None:
        self.status = dict(snap.status)
        self.completed_at = dict(snap.completed_at)
        self.step = snap.step
        self.resources = dict(snap.resources)
        self.history = list(snap.history)

    def ready(self) -> List[str]:
        ready = []
        for nid, st in self.status.items():
            if st == "pending" and all(self.status[p] == "done"
                                       for p in self.task.parents(nid)):
                ready.append(nid)
        return ready

    def commit(self, node_id: str, energy: float = 0.0, time: float = 0.0) -> None:
        if node_id not in self.status:
            raise KeyError(node_id)
        self.status[node_id] = "done"
        self.completed_at[node_id] = self.step
        self.resources["energy"] -= energy
        self.resources["time"] += time
        self.history.append((node_id, self.step, "commit"))
        self.step += 1

    def fail(self, node_id: str) -> None:
        self.status[node_id] = "failed"
        self.history.append((node_id, self.step, "fail"))

    def reset_failed(self, node_id: str) -> None:
        self.status[node_id] = "pending"

    def potential(self) -> float:
        total = self.task.total_weight()
        if total <= 0:
            return 0.0
        return sum(self.task.nodes[n].weight
                   for n, st in self.status.items() if st == "done") / total

    def remaining_weight(self) -> float:
        total = self.task.total_weight()
        done = sum(self.task.nodes[n].weight
                   for n, st in self.status.items() if st == "done")
        return max(0.0, total - done)

    def complete(self) -> bool:
        return all(st == "done" for st in self.status.values())

    def progress_vector(self) -> Dict[str, bool]:
        return {n: st == "done" for n, st in self.status.items()}


def potential_shaping(prev_potential: float, next_potential: float,
                      task_reward: float = 0.0, gamma: float = 0.99) -> float:
    """PBRS：F(s,a,s') = r + γΦ(s') - Φ(s)，不改变最优策略。"""
    return task_reward + gamma * next_potential - prev_potential


# ==================== 3. 长程可靠性预算分配 ====================

@dataclass
class AllocationResult:
    levels: Dict[str, int]
    effective_reliability: Dict[str, float]
    survival: float
    budget_used: int


def reliability_at(base: float, level: int, eta: float = 0.45) -> float:
    """每增加一级验证/冗余，将剩余失败概率乘以 eta。"""
    return 1.0 - (1.0 - base) * (eta ** level)


def allocate_verification(plan: GroundedPlan, budget: int,
                          max_level: int = 2, eta: float = 0.45) -> AllocationResult:
    """DP：在整数预算下最大化 Σ log r_i(l)，等价于最大化长程存活率 ∏r_i。"""
    if not plan.feasible:
        raise ValueError("cannot allocate on infeasible plan")
    order = plan.task.topo_order()
    n = len(order)
    base = [plan.skills[nid].reliability for nid in order]
    neg_inf = float("-inf")
    # dp[i][b] = max log-survival for first i nodes using exactly b budget
    dp = [[neg_inf] * (budget + 1) for _ in range(n + 1)]
    choice = [[0] * (budget + 1) for _ in range(n + 1)]
    dp[0][0] = 0.0
    for i in range(n):
        for b in range(budget + 1):
            if dp[i][b] == neg_inf:
                continue
            for lvl in range(max_level + 1):
                nb = b + lvl
                if nb > budget:
                    continue
                val = dp[i][b] + math.log(max(1e-9, reliability_at(base[i], lvl, eta)))
                if val > dp[i + 1][nb]:
                    dp[i + 1][nb] = val
                    choice[i + 1][nb] = lvl
    best_b = max(range(budget + 1), key=lambda b: dp[n][b])
    levels_list = [0] * n
    b = best_b
    for i in range(n, 0, -1):
        lvl = choice[i][b]
        levels_list[i - 1] = lvl
        b -= lvl
    levels = {nid: lvl for nid, lvl in zip(order, levels_list)}
    eff = {nid: reliability_at(plan.skills[nid].reliability, levels[nid], eta)
           for nid in order}
    survival = 1.0
    for nid in order:
        survival *= eff[nid]
    return AllocationResult(levels, eff, survival, sum(levels_list))


def uniform_verification(plan: GroundedPlan, budget: int,
                         max_level: int = 2, eta: float = 0.45) -> AllocationResult:
    """对照：把预算按拓扑顺序循环均分（不考虑各节点失败代价）。"""
    order = plan.task.topo_order()
    levels = {nid: 0 for nid in order}
    b = budget
    while b > 0:
        progressed = False
        for nid in order:
            if b <= 0:
                break
            if levels[nid] < max_level:
                levels[nid] += 1
                b -= 1
                progressed = True
        if not progressed:
            break
    eff = {nid: reliability_at(plan.skills[nid].reliability, levels[nid], eta)
           for nid in order}
    survival = 1.0
    for nid in order:
        survival *= eff[nid]
    return AllocationResult(levels, eff, survival, budget - b)


# ==================== 4. 长程任务执行与恢复仿真 ====================

@dataclass
class SimConfig:
    trials: int = 1000
    seed: int = 7
    cycle_len: int = 4
    base_detect: float = 0.35
    verify_detect_gain: float = 0.20
    max_detect: float = 0.98
    local_retries: int = 2
    max_rollbacks: int = 1
    verify_cost_ratio: float = 0.20


def chain_plan(registry: PlatformRegistry, platform: str,
               cycles: int) -> GroundedPlan:
    """生成 pick-place 循环长程任务图并 grounding 到指定平台。"""
    effects = ["approach", "grasp", "carry", "place"]
    nodes: Dict[str, TaskNode] = {}
    edges: List[Tuple[str, str]] = []
    prev = None
    weights = {"approach": 0.15, "grasp": 0.35, "carry": 0.25, "place": 0.25}
    risks = {"approach": 0.2, "grasp": 0.8, "carry": 0.5, "place": 0.6}
    for c in range(cycles):
        for e in effects:
            nid = f"{e}_{c}"
            nodes[nid] = TaskNode(nid, e, weight=weights[e] / cycles,
                                  risk=risks[e])
            if prev is not None:
                edges.append((prev, nid))
            prev = nid
    task = TaskGraph(f"long_pick_place_x{cycles}", nodes, edges)
    emb = registry.embodiments[platform]
    return registry.ground(task, emb)


def simulate_trial(plan: GroundedPlan, levels: Dict[str, int],
                   cfg: SimConfig, rng: random.Random,
                   retries: int, rollbacks: int,
                   checkpoint_every_cycle: bool) -> Tuple[bool, float]:
    order = plan.task.topo_order()
    n = len(order)
    i = 0
    last_checkpoint = 0
    corrupted = False
    cost = 0.0
    rollback_used = 0

    def attempt_cost(idx: int) -> float:
        lvl = levels.get(order[idx], 0)
        return plan.skills[order[idx]].cost + cfg.verify_cost_ratio * lvl

    while i < n:
        nid = order[i]
        skill = plan.skills[nid]
        lvl = levels.get(nid, 0)
        detect = min(cfg.max_detect,
                     cfg.base_detect + cfg.verify_detect_gain * lvl)
        attempts = 0
        while True:
            attempts += 1
            cost += attempt_cost(i)
            ok = rng.random() < skill.reliability
            if ok:
                break
            if rng.random() < detect:
                if attempts <= retries:
                    continue
                if rollbacks > 0 and checkpoint_every_cycle and rollback_used < rollbacks:
                    rollback_used += 1
                    i = last_checkpoint
                    corrupted = False
                    break
                return False, cost
            else:
                corrupted = True
                break
        if i < n and corrupted and checkpoint_every_cycle and (i + 1) % cfg.cycle_len == 0:
            if rollbacks > 0 and rollback_used < rollbacks:
                rollback_used += 1
                i = last_checkpoint
                corrupted = False
                continue
            return False, cost
        i += 1
        if checkpoint_every_cycle and i % cfg.cycle_len == 0 and not corrupted:
            last_checkpoint = i
    if corrupted:
        return False, cost
    return True, cost


def simulate_policy(plan: GroundedPlan, levels: Dict[str, int],
                    cfg: SimConfig, retries: int, rollbacks: int,
                    checkpoint_every_cycle: bool) -> dict:
    rng = random.Random(cfg.seed)
    succ = 0
    costs = []
    for _ in range(cfg.trials):
        ok, cost = simulate_trial(plan, levels, cfg, rng, retries, rollbacks,
                                  checkpoint_every_cycle)
        succ += int(ok)
        costs.append(cost)
    mean = sum(costs) / len(costs)
    var = sum((c - mean) ** 2 for c in costs) / max(1, len(costs) - 1)
    p = succ / cfg.trials
    return {
        "success_rate": p,
        "mean_cost": mean,
        "ci95": 1.96 * math.sqrt(max(0.0, p * (1.0 - p)) / cfg.trials),
        "cost_ci95": 1.96 * math.sqrt(var / cfg.trials),
    }


# ==================== 5. 默认平台/任务/演示 ====================

def default_registry() -> PlatformRegistry:
    reg = PlatformRegistry()
    reg.register_embodiment(Embodiment(
        "arm7", frozenset({"arm", "dof7", "payload1", "vision", "gripper", "single_arm"}),
        dof=7, payload=1.0, reach=0.8))
    reg.register_embodiment(Embodiment(
        "arm7_hand",
        frozenset({"arm", "dof7", "payload1", "vision", "gripper", "single_arm",
                   "tactile", "dexterous_hand"}),
        dof=7, payload=1.0, reach=0.8))
    reg.register_embodiment(Embodiment(
        "dual_arm",
        frozenset({"arm", "dof7", "payload2", "vision", "gripper", "bimanual"}),
        dof=14, payload=2.0, reach=1.0))
    # held-out combination: bimanual + dexterous hand, never registered before
    reg.register_embodiment(Embodiment(
        "dual_dexterous",
        frozenset({"arm", "dof7", "payload2", "vision", "gripper", "bimanual",
                   "tactile", "dexterous_hand"}),
        dof=14, payload=2.0, reach=1.0))

    skills = [
        SkillContract("look_vision", "perceive", frozenset({"vision"}), 0.2, 0.05, 0.995),
        SkillContract("reach_cartesian", "reach", frozenset({"arm"}), 0.8, 0.2, 0.985),
        SkillContract("soft_grasp", "grasp", frozenset({"gripper"}), 0.9, 0.10, 0.91),
        SkillContract("power_grasp", "grasp", frozenset({"gripper", "payload1"}), 1.0, 0.20, 0.94),
        SkillContract("dexterous_grasp", "grasp", frozenset({"dexterous_hand"}), 0.85, 0.08, 0.965),
        SkillContract("single_arm_carry", "carry", frozenset({"arm", "payload1"}), 1.0, 0.15, 0.96),
        SkillContract("bimanual_carry", "carry", frozenset({"bimanual"}), 1.1, 0.10, 0.985),
        SkillContract("place_pose", "place", frozenset({"arm", "vision"}), 0.9, 0.20, 0.95),
        SkillContract("handoff_single", "handoff", frozenset({"arm", "vision"}), 0.7, 0.25, 0.93),
        SkillContract("handoff_bimanual", "handoff", frozenset({"bimanual"}), 0.8, 0.12, 0.97),
        SkillContract("release_grip", "release", frozenset({"gripper"}), 0.2, 0.05, 0.99),
        SkillContract("approach", "approach", frozenset({"arm", "vision"}), 0.7, 0.15, 0.985),
    ]
    for s in skills:
        reg.register_skill(s)
    return reg


def handoff_task() -> TaskGraph:
    nodes = {
        "perceive": TaskNode("perceive", "perceive", weight=0.05, risk=0.05),
        "reach": TaskNode("reach", "reach", weight=0.15, risk=0.20),
        "grasp": TaskNode("grasp", "grasp", weight=0.25, risk=0.70),
        "carry": TaskNode("carry", "carry", weight=0.25, risk=0.45),
        "place": TaskNode("place", "place", weight=0.15, risk=0.55),
        "handoff": TaskNode("handoff", "handoff", weight=0.10, risk=0.60),
        "release": TaskNode("release", "release", weight=0.05, risk=0.05),
    }
    edges = [("perceive", "reach"), ("reach", "grasp"), ("grasp", "carry"),
             ("carry", "place"), ("place", "handoff"), ("handoff", "release")]
    return TaskGraph("pick_place_handoff", nodes, edges)


def demo() -> None:
    reg = default_registry()
    task = handoff_task()

    print("=" * 78)
    print("[Demo 1] 平台无关任务图编译到多具身平台（含未注册组合 zero-shot）")
    report = reg.platform_invariance_report(task)
    for name, info in report.items():
        plan = reg.ground(task, reg.embodiments[name])
        print(f"  {name:<15s} feasible={info['feasible']} cost={info['cost']:<5} "
              f"survival={info['survival']:.3f}")
        print(f"      plan: {plan.describe()}")
    # 不可行示例：只有 3-DOF 的受限平台
    limited = Embodiment("limited3", frozenset({"arm", "dof3", "gripper", "vision"}),
                         dof=3, payload=0.2, reach=0.4)
    p_lim = reg.ground(task, limited)
    print(f"  limited3        feasible={p_lim.feasible} infeasible={p_lim.infeasible}")
    print()

    print("=" * 78)
    print("[Demo 2] 进度账本、PBRS 与安全回滚")
    plan = reg.ground(task, reg.embodiments["arm7_hand"])
    ledger = ProgressLedger(task)
    rewards = []
    prev_p = ledger.potential()
    for nid in plan.task.topo_order():
        ledger.commit(nid, energy=0.05, time=0.5)
        p = ledger.potential()
        rewards.append(potential_shaping(prev_p, p, gamma=1.0))
        prev_p = p
    print(f"  potential_after_all={prev_p:.3f} sum_shaping={sum(rewards):.3f} "
          f"complete={ledger.complete()}")
    snap = ledger.snapshot()
    ledger.fail("handoff")
    print(f"  after_fail: potential={ledger.potential():.3f} status_handoff={ledger.status['handoff']}")
    ledger.rollback(snap)
    print(f"  after_rollback: potential={ledger.potential():.3f} status_handoff={ledger.status['handoff']}")
    print()

    print("=" * 78)
    print("[Demo 3] 长程可靠性预算分配（24 节点，预算 8，最多 2 级验证）")
    lp = chain_plan(reg, "arm7_hand", cycles=6)
    base_surv = lp.expected_survival()
    opt = allocate_verification(lp, budget=8, max_level=2, eta=0.45)
    uni = uniform_verification(lp, budget=8, max_level=2, eta=0.45)
    print(f"  baseline_survival={base_surv:.4f}")
    print(f"  uniform_survival ={uni.survival:.4f} (used={uni.budget_used})")
    print(f"  optimal_survival ={opt.survival:.4f} (used={opt.budget_used})")
    print(f"  optimal_levels={{{', '.join(f'{k}:{v}' for k, v in opt.levels.items() if v > 0)}}}")
    print()

    print("=" * 78)
    print("[Demo 4] 长程任务蒙特卡洛对比（6 个 pick-place 循环 = 24 块，1000 trials）")
    cfg = SimConfig()
    zero = {n: 0 for n in lp.task.topo_order()}
    results = {
        "B0_no_recovery": simulate_policy(lp, zero, cfg, retries=0, rollbacks=0,
                                          checkpoint_every_cycle=False),
        "B1_retry_only": simulate_policy(lp, zero, cfg, retries=2, rollbacks=0,
                                         checkpoint_every_cycle=False),
        "B2_uniform_ckpt": simulate_policy(lp, uni.levels, cfg, retries=2, rollbacks=1,
                                           checkpoint_every_cycle=True),
        "B3_LHP_opt_ckpt": simulate_policy(lp, opt.levels, cfg, retries=2, rollbacks=1,
                                           checkpoint_every_cycle=True),
    }
    for name, r in results.items():
        print(f"  {name:<18s} success={r['success_rate']:.3f} "
              f"(±{r['ci95']:.3f}) mean_cost={r['mean_cost']:.2f}")
    print()

    print("=" * 78)
    print("[Demo 5] 自动合成自检")
    assert all(info["feasible"] for name, info in report.items())
    # 同一抽象任务在不同平台产生不同技能，但进度账本完全同构
    assert report["arm7"]["skills"]["grasp"] == "soft_grasp"
    assert report["arm7_hand"]["skills"]["grasp"] == "dexterous_grasp"
    assert report["dual_arm"]["skills"]["carry"] == "bimanual_carry"
    assert report["dual_dexterous"]["skills"]["grasp"] == "dexterous_grasp"
    assert report["dual_dexterous"]["skills"]["carry"] == "bimanual_carry"
    assert not p_lim.feasible and "carry" in p_lim.infeasible
    # PBRS 势能增量在 gamma=1 时严格望远镜求和
    assert abs(prev_p - task.total_weight() / task.total_weight()) < 1e-9
    assert abs(sum(rewards) - 1.0) < 1e-9
    # 最优分配不劣于均匀分配
    assert opt.survival >= uni.survival - 1e-12
    # 长程恢复策略应优于无恢复
    assert results["B3_LHP_opt_ckpt"]["success_rate"] >= results["B0_no_recovery"]["success_rate"]
    assert results["B2_uniform_ckpt"]["success_rate"] >= results["B1_retry_only"]["success_rate"]
    assert results["B3_LHP_opt_ckpt"]["success_rate"] >= results["B2_uniform_ckpt"]["success_rate"] - 1e-9
    print("  all assertions passed")
    print("=" * 78)


if __name__ == "__main__":
    demo()
