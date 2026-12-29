#!/usr/bin/env python3
"""BSC-EMBC 轻量合成参考实现（仅依赖 numpy）。

核心演示：
1. 预算定价定时事件自动机（B-PTA）与统一多维成本账本；
2. 验证级联（verification cascade）在强制安全门下的成本-误报权衡；
3. 组合式技能卡带 + cost-to-go 缓存的在线规划可扩展性；
4. 联邦经验共享（层次收缩 UCB）的冷启动技能选择 regret；
5. 预算感知控制器 vs 只看分数 / 只用便宜验证的基线（预算合规、
   优雅降级、防「未验证即宣称成功」的奖励黑客）。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple
import numpy as np


# ==================== 0. 人像与成本向量 ====================

@dataclass
class Affect:
    label: str = "calm"
    confidence: float = 0.8

    @property
    def speed_cap(self) -> float:
        return {"calm": 1.0, "anxious": 0.55, "excited": 1.1, "fatigued": 0.7}[self.label]

    @property
    def margin_boost(self) -> float:
        return {"calm": 0.05, "anxious": 0.18, "excited": 0.08, "fatigued": 0.12}[self.label]


COST_KEYS = ("compute", "comm", "energy", "material", "human", "verify", "risk")


@dataclass
class CostVector:
    compute: float = 0.0
    comm: float = 0.0
    energy: float = 0.0
    material: float = 0.0
    human: float = 0.0
    verify: float = 0.0
    risk: float = 0.0

    def __add__(self, other: "CostVector") -> "CostVector":
        return CostVector(*(getattr(self, k) + getattr(other, k) for k in COST_KEYS))

    def scaled(self, s: float) -> "CostVector":
        return CostVector(*(s * getattr(self, k) for k in COST_KEYS))

    def to_dict(self) -> Dict[str, float]:
        return {k: getattr(self, k) for k in COST_KEYS}


DEFAULT_WEIGHTS = {k: 1.0 for k in COST_KEYS}


def scalarize(cv: CostVector, weights: Optional[Dict[str, float]] = None) -> float:
    w = weights or DEFAULT_WEIGHTS
    return float(sum(w[k] * getattr(cv, k) for k in COST_KEYS))


class CostLedger:
    """统一成本账本：把多维成本按情境权重标量化，并维护硬预算不变式。"""

    def __init__(self, budget: float, weights: Optional[Dict[str, float]] = None):
        self.budget = float(budget)
        self.weights = dict(weights or DEFAULT_WEIGHTS)
        self.spent = CostVector()

    def scalar_spent(self) -> float:
        return scalarize(self.spent, self.weights)

    def remaining(self) -> float:
        return self.budget - self.scalar_spent()

    def can_afford(self, cv: CostVector, reserve: float = 0.0) -> bool:
        return self.scalar_spent() + scalarize(cv, self.weights) + reserve <= self.budget + 1e-12

    def charge(self, cv: CostVector) -> None:
        self.spent = self.spent + cv

    def breakdown(self) -> Dict[str, float]:
        return {k: round(v, 4) for k, v in self.spent.to_dict().items()}


# ==================== 1. 预算定价定时事件自动机 ====================

class BudgetPricedAutomaton:
    """带成本时钟的定时事件自动机：每个迁移带成本，预算不足即拒绝提交。

    继承 LD-ROS-EMBC 的里程碑分块；新增预算守卫 Inv_budget:
    spent + reserve(chunk) <= B，保证任何被接受的回放都满足预算硬约束。
    """

    def __init__(self, transitions: Dict[Tuple[str, str], str],
                 start: str, accepts: set, milestones: set,
                 transition_costs: Optional[Dict[str, CostVector]] = None):
        self.transitions = transitions
        self.start = start
        self.accepts = accepts
        self.milestones = milestones | accepts
        self.transition_costs = transition_costs or {}

    def decompose_under_budget(self, events: Sequence[str], ledger: CostLedger,
                               event_cost: Optional[CostVector] = None) -> Dict:
        cur = self.start
        chunks: List[List[str]] = []
        buf: List[str] = []
        rejected_at: Optional[int] = None
        ev_cost = event_cost or CostVector(compute=0.05, energy=0.05)
        for idx, ev in enumerate(events):
            cv = self.transition_costs.get((cur, ev), ev_cost)
            if not ledger.can_afford(cv):
                rejected_at = idx
                break
            ledger.charge(cv)
            nxt = self.transitions.get((cur, ev))
            buf.append(ev)
            if nxt is None:
                continue
            cur = nxt
            if cur in self.milestones:
                chunks.append(buf)
                buf = []
        if buf and rejected_at is None:
            chunks.append(buf)
        return {
            "chunks": chunks,
            "claimed_events": sum(len(c) for c in chunks),
            "rejected_at": rejected_at,
            "within_budget": ledger.remaining() >= -1e-12,
            "spent": round(ledger.scalar_spent(), 4),
        }


def build_task_automaton() -> BudgetPricedAutomaton:
    transitions = {
        ("start", "reach_target"): "reached",
        ("reached", "grasp_success"): "grasped",
        ("grasped", "carry_complete"): "carried",
        ("carried", "place_ok"): "placed",
        ("placed", "handoff_complete"): "handed",
        ("handed", "release_ok"): "done",
    }
    return BudgetPricedAutomaton(
        transitions, "start", {"done"},
        {"reached", "grasped", "carried", "placed", "handed"},
    )


# ==================== 2. 验证级联最优停止 ====================

@dataclass
class VerifierSpec:
    name: str
    cost: float
    sensitivity: float
    specificity: float


DEFAULT_LEVELS = [
    VerifierSpec("proprio", 0.02, 0.55, 0.98),
    VerifierSpec("vision", 0.25, 0.90, 0.97),
    VerifierSpec("vlm", 1.20, 0.99, 0.99),
]
DEFAULT_SAFETY = VerifierSpec("safety_gate", 0.05, 0.995, 0.999)


class VerificationCascade:
    """成本最优的验证级联：低不确定性只跑便宜验证器，高风险才升级。

    最优停时：在已通过前 i-1 层的前提下，若后验失败概率 u 满足
        u * sensitivity_i * L_err > cost_i
    则运行第 i 层；安全门是硬约束，任何策略都必须运行。
    """

    def __init__(self, levels: Sequence[VerifierSpec] = DEFAULT_LEVELS,
                 safety_gate: VerifierSpec = DEFAULT_SAFETY,
                 loss: float = 4.0):
        self.levels = list(levels)
        self.safety_gate = safety_gate
        self.loss = loss

    @staticmethod
    def posterior_after_pass(u: float, spec: VerifierSpec) -> float:
        num = u * (1.0 - spec.sensitivity)
        den = num + (1.0 - u) * spec.specificity
        return num / den if den > 1e-12 else 0.0

    def plan_levels(self, u0: float) -> List[int]:
        chosen: List[int] = []
        u = float(u0)
        for i, v in enumerate(self.levels):
            if u * v.sensitivity * self.loss > v.cost:
                chosen.append(i)
                u = self.posterior_after_pass(u, v)
            else:
                break
        return chosen

    def verify_cost(self, indices: Sequence[int]) -> float:
        return self.safety_gate.cost + float(sum(self.levels[i].cost for i in indices))

    def outcome(self, p_true: float, indices: Sequence[int], rng: np.random.Generator,
                p_safety: float = 0.03) -> Dict[str, bool]:
        """给定已选验证层，模拟一次块的验证结果。"""
        safety_fail = rng.random() < p_safety
        safety_detected = safety_fail and (rng.random() < self.safety_gate.sensitivity)
        progress_fail = rng.random() < p_true
        claimed = not safety_detected
        if claimed:
            for i in indices:
                spec = self.levels[i]
                if progress_fail:
                    triggered = rng.random() < spec.sensitivity
                else:
                    triggered = rng.random() < (1.0 - spec.specificity)
                if triggered:
                    claimed = False
                    break
        if not indices:
            claimed = False  # 未做任何进度验证不得宣称成功（防奖励黑客）
        true_success = (not progress_fail) and (not safety_fail)
        return {
            "claimed": bool(claimed),
            "true_success": bool(true_success),
            "false_claim": bool(claimed and not true_success),
            "unmitigated_safety": bool(safety_fail and not safety_detected),
        }


def _sample_prior_and_truth(rng: np.random.Generator) -> Tuple[float, float]:
    """难度先验 u0 ∈ {0.05,0.2,0.5}，真实失败率由该先验附近的 Beta 分布采样。"""
    r = rng.random()
    u0 = 0.05 if r < 0.60 else (0.20 if r < 0.90 else 0.50)
    conc = 20.0
    p_true = float(rng.beta(max(u0 * conc, 1e-3), max((1.0 - u0) * conc, 1e-3)))
    return u0, p_true


def demo_verification_cascade(n: int = 20000, seed: int = 0) -> Dict[str, Dict[str, float]]:
    cas = VerificationCascade()
    policies = {
        "cheap": lambda u0: [0],
        "cascade": cas.plan_levels,
        "expensive": lambda u0: list(range(len(cas.levels))),
    }
    rows: Dict[str, Dict[str, float]] = {}
    for name, fn in policies.items():
        rng = np.random.default_rng(seed + 17)
        cost_sum = 0.0
        claimed = true_ok = false_claim = unsafe = 0
        for _ in range(n):
            u0, p_true = _sample_prior_and_truth(rng)
            idx = fn(u0)
            res = cas.outcome(p_true, idx, rng)
            cost_sum += cas.verify_cost(idx)
            claimed += int(res["claimed"])
            true_ok += int(res["claimed"] and res["true_success"])
            false_claim += int(res["false_claim"])
            unsafe += int(res["unmitigated_safety"])
        rows[name] = {
            "mean_verify_cost": cost_sum / n,
            "claimed_rate": claimed / n,
            "true_success_rate": true_ok / n,
            "false_claim_rate": false_claim / max(1, claimed),
            "unsafe_rate": unsafe / n,
        }
    return rows


# ==================== 3. 组合式技能卡带与可扩展性 ====================

class SkillCartridgeLibrary:
    """把块模板编译为可复用『技能卡带』；按 (技能, 后条件, 延迟档) 规范化键去重。"""

    def __init__(self, base_skills: Sequence[str], n_latency_buckets: int = 3):
        self.base_skills = list(base_skills)
        self.n_latency_buckets = n_latency_buckets
        self.pre = {s: f"pre_{s}" for s in self.base_skills}
        self.eff = {s: f"eff_{s}" for s in self.base_skills}
        self.cache: Dict[Tuple[str, str, str, int], Dict] = {}
        self.compile_ops = 0

    def signature(self, skill: str, latency_bucket: int) -> Tuple[str, str, str, int]:
        return (skill, self.pre[skill], self.eff[skill], latency_bucket)

    def instantiate(self, skill: str, latency_bucket: int) -> bool:
        sig = self.signature(skill, latency_bucket)
        if sig in self.cache:
            return False
        self.compile_ops += 1
        self.cache[sig] = {"skill": skill, "params": 4, "latency_bucket": latency_bucket}
        return True


def _make_tasks(rng: np.random.Generator, skills: Sequence[str], n_tasks: int) -> List[List[str]]:
    tasks = []
    for _ in range(n_tasks):
        length = int(rng.integers(4, 9))
        tasks.append([skills[int(rng.integers(0, len(skills)))] for _ in range(length)])
    return tasks


def demo_scaling(tasks_counts: Sequence[int] = (10, 100, 1000), seed: int = 0) -> List[Dict]:
    skills = [f"skill_{i}" for i in range(12)]
    n_lat_buckets = 3
    rows: List[Dict] = []
    for n_tasks in tasks_counts:
        rng = np.random.default_rng(seed + 100 + n_tasks)
        tasks = _make_tasks(rng, skills, n_tasks)
        total_chunks = sum(len(t) for t in tasks)
        lib = SkillCartridgeLibrary(skills, n_lat_buckets)
        for task_idx, t in enumerate(tasks):
            lat_bucket = task_idx % n_lat_buckets
            for s in t:
                lib.instantiate(s, lat_bucket)
        # 平铺基线：每个指令的每个块都当作全新参数
        flat_unique = total_chunks
        unique = len(lib.cache)
        rows.append({
            "n_tasks": n_tasks,
            "total_chunks": total_chunks,
            "bsc_unique_cartridges": unique,
            "flat_unique_cartridges": flat_unique,
            "bsc_compile_ops": lib.compile_ops,
            "flat_compile_ops": total_chunks,
            "bsc_per_task_ops": lib.compile_ops / n_tasks,
            "flat_per_task_ops": total_chunks / n_tasks,
            "reuse_hit_rate": 1.0 - lib.compile_ops / total_chunks,
        })
    # 留出指令（相同技能的新组合）上的零样本覆盖
    rng_h = np.random.default_rng(seed + 999)
    train_tasks = _make_tasks(np.random.default_rng(seed + 7), skills, 100)
    lib = SkillCartridgeLibrary(skills, n_lat_buckets)
    for task_idx, t in enumerate(train_tasks):
        for s in t:
            lib.instantiate(s, task_idx % n_lat_buckets)
    heldout = _make_tasks(rng_h, skills, 50)
    covered = total_h = 0
    for task_idx, t in enumerate(heldout):
        for s in t:
            total_h += 1
            if lib.signature(s, task_idx % n_lat_buckets) in lib.cache:
                covered += 1
    rows[-1]["heldout_chunk_coverage"] = covered / max(1, total_h)
    return rows


# ==================== 4. 联邦经验共享（层次收缩 UCB） ====================

def run_bandit_demo(n_robots: int = 32, n_skills: int = 30,
                    rounds: int = 150, seed: int = 0) -> Dict[str, object]:
    rng = np.random.default_rng(seed)
    base = rng.uniform(0.35, 0.85, n_skills)
    offsets = rng.normal(0.0, 0.08, (n_robots, n_skills))
    true = np.clip(base[None, :] + offsets, 0.05, 0.98)
    best = true.max(axis=1)

    def simulate(federated: bool) -> Tuple[List[float], float]:
        r = np.random.default_rng(seed + 31)
        sums = np.zeros((n_robots, n_skills))
        counts = np.zeros((n_robots, n_skills))
        g_sums = np.zeros(n_skills)
        g_counts = np.zeros(n_skills)
        cum_regret = np.zeros(n_robots)
        history: List[float] = []
        sync_every = 10
        messages = 0
        for t in range(1, rounds + 1):
            for i in range(n_robots):
                if federated and g_counts.sum() > 0:
                    m = 8.0  # 经验贝叶斯收缩强度：约等于局部/全局方差比
                    g_mean = (g_sums + 1e-9) / (g_counts + 1e-9)
                    est = (sums[i] + m * g_mean) / (counts[i] + m)
                    denom = counts[i] + m
                else:
                    est = (sums[i] + 1e-9) / (counts[i] + 1e-9)
                    denom = counts[i] + 1e-9
                bonus = np.sqrt(2.0 * np.log(t + 1.0) / np.maximum(denom, 1e-9))
                arm = int(np.argmax(est + bonus))
                reward = float(np.clip(true[i, arm] + r.normal(0, 0.05), 0.0, 1.0))
                sums[i, arm] += reward
                counts[i, arm] += 1
                cum_regret[i] += best[i] - true[i, arm]
            if federated and t % sync_every == 0:
                g_sums = sums.sum(axis=0)
                g_counts = counts.sum(axis=0)
                messages += n_robots * n_skills
            history.append(float(cum_regret.mean()))
        return history, messages

    local_hist, _ = simulate(False)
    fed_hist, fed_msgs = simulate(True)
    return {
        "local_regret_50": local_hist[49],
        "federated_regret_50": fed_hist[49],
        "local_regret_100": local_hist[99],
        "federated_regret_100": fed_hist[99],
        "local_regret_200": local_hist[-1],
        "federated_regret_200": fed_hist[-1],
        "federated_reduction": 1.0 - fed_hist[-1] / max(local_hist[-1], 1e-9),
        "comm_messages": fed_msgs,
    }


# ==================== 5. 预算感知集成控制器 ====================

def _base_chunk_cost(latency: str = "LAN") -> CostVector:
    comm_mult = {"LAN": 1.0, "WiFi": 1.5, "Congested": 3.0, "Skew": 3.0}.get(latency, 1.0)
    return CostVector(compute=0.08, comm=0.02 * comm_mult, energy=0.06, material=0.04)


def run_budget_policy(policy: str, budget: float, n_episodes: int = 200,
                      n_chunks: int = 8, latency: str = "Congested",
                      seed: int = 0) -> Dict[str, float]:
    cas = VerificationCascade()
    base_cv = _base_chunk_cost(latency)
    min_chunk_cost = scalarize(base_cv) + cas.verify_cost([0])  # 基础+安全门+v0
    rng = np.random.default_rng(seed + 7)
    totals = {"episodes": n_episodes, "chunks_attempted": 0, "completed": 0,
              "claimed": 0, "true_verified": 0, "false_claims": 0,
              "unsafe": 0, "cost_sum": 0.0, "budget_violations": 0,
              "expensive_chunks": 0, "episode_progress": 0.0}
    for _ in range(n_episodes):
        ledger = CostLedger(budget)
        progress = 0
        for _chunk in range(n_chunks):
            u0, p_true = _sample_prior_and_truth(rng)
            if policy == "score_only":
                idx = list(range(len(cas.levels)))
            elif policy == "cheap_only":
                idx = [0]
            else:  # budgeted：先保底，再按剩余预算从级联计划里挑选
                if not ledger.can_afford(base_cv) or ledger.remaining() < min_chunk_cost:
                    break
                planned = cas.plan_levels(u0)
                idx = []
                for li in planned:
                    trial = base_cv + CostVector(verify=cas.verify_cost(idx + [li]))
                    if ledger.can_afford(trial):
                        idx.append(li)
                if not idx:
                    idx = [0]
                if not ledger.can_afford(base_cv + CostVector(verify=cas.verify_cost(idx))):
                    if 0 in idx:
                        idx.remove(0)
                    if not idx:
                        break
            vcost = cas.verify_cost(idx)
            chunk_cv = base_cv + CostVector(verify=vcost)
            ledger.charge(chunk_cv)
            res = cas.outcome(p_true, idx, rng)
            totals["chunks_attempted"] += 1
            totals["completed"] += 1
            progress += 1
            totals["claimed"] += int(res["claimed"])
            totals["true_verified"] += int(res["claimed"] and res["true_success"])
            totals["false_claims"] += int(res["false_claim"])
            totals["unsafe"] += int(res["unmitigated_safety"])
            totals["expensive_chunks"] += int(any(i >= 1 for i in idx))
        totals["episode_progress"] += progress
        totals["cost_sum"] += ledger.scalar_spent()
        if ledger.scalar_spent() > budget + 1e-9:
            totals["budget_violations"] += 1

    att = max(1, totals["chunks_attempted"])
    cl = max(1, totals["claimed"])
    return {
        "budget": budget,
        "policy": policy,
        "completed_per_episode": totals["episode_progress"] / n_episodes,
        "mean_cost": totals["cost_sum"] / n_episodes,
        "budget_violation_rate": totals["budget_violations"] / n_episodes,
        "claimed_rate": totals["claimed"] / att,
        "true_verified_rate": totals["true_verified"] / att,
        "false_claim_rate": totals["false_claims"] / cl,
        "unsafe_rate": totals["unsafe"] / att,
        "expensive_verify_rate": totals["expensive_chunks"] / att,
    }


# ==================== 6. 演示入口 ====================

def demo() -> Dict[str, object]:
    print("=" * 72)
    print("[1] 预算定价定时事件自动机：紧张预算触发拒绝，宽松预算全通过")
    events = ["reach_target", "grasp_success", "carry_complete",
              "place_ok", "handoff_complete", "release_ok"]
    auto = build_task_automaton()
    for budget in (0.25, 2.0):
        ledger = CostLedger(budget)
        out = auto.decompose_under_budget(events, ledger)
        print(f"  budget={budget:4.2f} | chunks={len(out['chunks'])} "
              f"rejected_at={out['rejected_at']} spent={out['spent']:.3f} "
              f"within_budget={out['within_budget']}")

    print("=" * 72)
    print("[2] 验证级联 vs 便宜/全量验证（n=20000）")
    vrows = demo_verification_cascade()
    for name in ("cheap", "cascade", "expensive"):
        r = vrows[name]
        print(f"  {name:9s} | cost={r['mean_verify_cost']:.4f} "
              f"claimed={r['claimed_rate']:.3f} true={r['true_success_rate']:.3f} "
              f"false_claim={r['false_claim_rate']:.4f} unsafe={r['unsafe_rate']:.4f}")

    print("=" * 72)
    print("[3] 组合式技能卡带：规划成本随任务数亚线性增长")
    srows = demo_scaling()
    for r in srows:
        print(f"  tasks={r['n_tasks']:4d} chunks={r['total_chunks']:5d} "
              f"bsc_unique={r['bsc_unique_cartridges']:2d} flat_unique={r['flat_unique_cartridges']:5d} "
              f"bsc_ops/task={r['bsc_per_task_ops']:5.2f} flat_ops/task={r['flat_per_task_ops']:5.2f} "
              f"hit={r['reuse_hit_rate']:.3f}")
    print(f"  留出组合指令零样本块覆盖率 = {srows[-1]['heldout_chunk_coverage']:.3f}")

    print("=" * 72)
    print("[4] 联邦经验共享（32 机器人 × 30 技能 × 150 轮）")
    b = run_bandit_demo()
    print(f"  regret@50  local={b['local_regret_50']:.3f} fed={b['federated_regret_50']:.3f}")
    print(f"  regret@100 local={b['local_regret_100']:.3f} fed={b['federated_regret_100']:.3f}")
    print(f"  regret@150 local={b['local_regret_200']:.3f} fed={b['federated_regret_200']:.3f} "
          f"reduction={b['federated_reduction']*100:.1f}%")

    print("=" * 72)
    print("[5] 预算感知控制器（Congested 延迟，8 块/回合，200 回合）")
    irows = []
    for budget in (1.0, 2.5, 6.0):
        for policy in ("score_only", "cheap_only", "budgeted"):
            r = run_budget_policy(policy, budget)
            irows.append(r)
            print(f"  B={budget:3.1f} {policy:10s} | done={r['completed_per_episode']:.2f} "
                  f"cost={r['mean_cost']:.3f} viol={r['budget_violation_rate']:.3f} "
                  f"true={r['true_verified_rate']:.3f} false={r['false_claim_rate']:.4f} "
                  f"unsafe={r['unsafe_rate']:.4f} exp={r['expensive_verify_rate']:.2f}")
    print("=" * 72)
    return {"verification": vrows, "scaling": srows, "bandit": b, "integrated": irows}


if __name__ == "__main__":
    demo()
