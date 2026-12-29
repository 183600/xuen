from __future__ import annotations

import itertools
import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple


# ==================== 1. 时空场景图与区间代数 ====================

@dataclass(frozen=True)
class Point:
    x: float
    y: float

    def dist(self, other: "Point") -> float:
        return math.hypot(self.x - other.x, self.y - other.y)


def allen_relation(a: Tuple[float, float], b: Tuple[float, float]) -> str:
    """Allen 区间代数 13 关系；返回 a 相对 b 的关系名。"""
    a1, a2 = a
    b1, b2 = b
    if a2 < b1:
        return "before"
    if a2 == b1:
        return "meets"
    if a1 == b1:
        if a2 == b2:
            return "equals"
        return "starts" if a2 < b2 else "started_by"
    if a2 == b2:
        return "finishes" if a1 > b1 else "finished_by"
    if a1 < b1 and a2 > b2:
        return "contains"
    if a1 > b1 and a2 < b2:
        return "during"
    if a1 < b1 < a2 < b2:
        return "overlaps"
    if b1 < a1 < b2 < a2:
        return "overlapped_by"
    if a1 == b2:
        return "met_by"
    if a1 > b2:
        return "after"
    return "unknown"

@dataclass
class DynamicTube:
    """动态体/人的时空轨迹管：trajectory 为按时间排序的 (t, Point)。"""
    trajectory: List[Tuple[float, Point]]
    radius: float = 0.8

    def position(self, t: float) -> Point:
        tr = self.trajectory
        if not tr:
            return Point(1e9, 1e9)
        if t <= tr[0][0]:
            return tr[0][1]
        if t >= tr[-1][0]:
            return tr[-1][1]
        for i in range(len(tr) - 1):
            t0, p0 = tr[i]
            t1, p1 = tr[i + 1]
            if t0 <= t <= t1:
                w = 0.0 if t1 == t0 else (t - t0) / (t1 - t0)
                return Point(p0.x + w * (p1.x - p0.x), p0.y + w * (p1.y - p0.y))
        return tr[-1][1]

    def conflicts(self, loc: Point, t0: float, t1: float, samples: int = 24) -> bool:
        if t1 < t0:
            t0, t1 = t1, t0
        for i in range(samples + 1):
            t = t0 + (t1 - t0) * i / samples
            if loc.dist(self.position(t)) <= self.radius:
                return True
        return False


@dataclass
class STScene:
    human_tubes: List[DynamicTube] = field(default_factory=list)

    def conflict(self, loc: Point, t0: float, t1: float) -> bool:
        return any(tube.conflicts(loc, t0, t1) for tube in self.human_tubes)


# ==================== 2. 商业模式 / 契约 / 资源 ====================

@dataclass
class Material:
    name: str
    fto: bool
    energy_rate: float
    license_fee: float
    risk: float
    speed: float
    switch_time: float = 0.35

    def __str__(self) -> str:  # pragma: no cover
        return self.name


@dataclass
class Contract:
    id: str
    loc: Point
    release: float
    deadline: float
    duration: float
    value: float          # 官方任务价值 / 社会价值
    price: float          # 契约价格（不含税费/折扣）
    pricing: str = "outcome"   # fee / outcome / subscription
    material: str = "std"
    needs_confirmation: bool = False
    affect_sensitive: bool = True
    already_paid: float = 0.0  # subscription 预付款占比


@dataclass
class CostModel:
    energy_price: float = 0.45
    ask_base_cost: float = 1.0
    ask_time: float = 0.35
    switch_energy: float = 0.25
    fto_penalty: float = 12.0
    late_penalty: float = 1.5
    safety_penalty: float = 12.0
    risk_price: float = 2.0
    trust_revenue_floor: float = 0.85
    trust_revenue_gain: float = 0.30


@dataclass
class Affect:
    label: str = "calm"
    intensity: float = 0.8

    @property
    def attention_mult(self) -> float:
        table = {"calm": 1.0, "anxious": 1.25, "excited": 0.85, "fatigued": 1.15}
        return 1.0 + self.intensity * (table.get(self.label, 1.0) - 1.0)

    @property
    def trust_gain(self) -> float:
        table = {"calm": 1.0, "anxious": 1.35, "excited": 1.1, "fatigued": 0.9}
        return table.get(self.label, 1.0)


@dataclass
class TrustLedger:
    trust: float = 0.5
    history: List[float] = field(default_factory=list)

    def multiplier(self, cost: CostModel) -> float:
        return cost.trust_revenue_floor + cost.trust_revenue_gain * self.trust

    def update(self, success: bool, affect: Affect, eta: float = 0.06) -> None:
        delta = eta * affect.trust_gain if success else -eta
        self.trust = max(0.0, min(1.0, self.trust + delta))
        self.history.append(self.trust)


# ==================== 3. 计划与执行 ====================

@dataclass
class ScheduledTask:
    contract: Contract
    material: Material
    start: float
    end: float
    asked: bool
    travel_time: float
    switch_cost: float


@dataclass
class Plan:
    tasks: List[ScheduledTask]
    planner: str
    planned_value: float = 0.0


def material_map() -> Dict[str, Material]:
    return {
        "std": Material("std", True, 0.55, 0.0, 0.15, 1.5),
        "fast": Material("fast", True, 1.05, 0.25, 0.30, 2.0),
        "precision": Material("precision", True, 0.80, 0.15, 0.10, 1.3),
        "restricted": Material("restricted", False, 0.35, 0.0, 0.35, 2.2),
    }


def safe_material(c: Contract, mats: Dict[str, Material]) -> Material:
    m = mats.get(c.material, mats["std"])
    if m.fto:
        return m
    return mats["std"]


def simulate_plan(
    tasks: Sequence[ScheduledTask],
    mats: Dict[str, Material],
    cost_model: CostModel,
    scene: STScene,
    affect: Affect,
    trust0: float = 0.5,
    initial_pos: Point = Point(0.0, 0.0),
) -> Dict[str, float]:
    """严格按真实执行重放计划：返回官方得分 ρ 与商业净剩余 W。"""
    t = 0.0
    pos = initial_pos
    current_mat = "std"
    trust = TrustLedger(trust0)
    rho = 0.0
    revenue = 0.0
    costs = 0.0
    penalties = 0.0
    n_success = 0
    n_late = 0
    n_safety = 0
    n_fto = 0
    asked_tasks = 0

    for st in tasks:
        c = st.contract
        m = st.material
        # 真实转移（计划已给出实际起止时间，含等待/切换/询问耗时）
        if m.name != current_mat:
            costs += cost_model.switch_energy
            current_mat = m.name
        travel = st.travel_time
        start = st.start
        end = st.end
        if st.asked:
            asked_tasks += 1
        duration = c.duration
        conflict = scene.conflict(c.loc, start, end)
        legal = m.fto
        confirmed = (not c.needs_confirmation) or st.asked
        on_time = end <= c.deadline + 1e-9
        success = (not conflict) and legal and confirmed and on_time

        # 直接成本（无论成功与否，只要执行就发生）
        costs += duration * m.energy_rate * cost_model.energy_price
        costs += m.license_fee
        costs += cost_model.risk_price * m.risk
        if st.asked:
            costs += cost_model.ask_base_cost * affect.attention_mult

        # 价格/商业模式结算
        trust_factor = trust.multiplier(cost_model)
        if conflict or not confirmed or not legal:
            rev = 0.0
        else:
            if c.pricing == "outcome":
                rev = c.price * trust_factor if on_time else 0.0
            elif c.pricing == "fee":
                rev = c.price * 0.85 * trust_factor
                if not on_time:
                    penalties += c.price * 0.15
            elif c.pricing == "subscription":
                rev = c.price * max(0.5, c.already_paid) * trust_factor
                if not on_time:
                    penalties += c.price * 0.20
            else:
                rev = c.price * trust_factor if on_time else 0.0

        if not legal:
            n_fto += 1
            penalties += cost_model.fto_penalty
        if conflict:
            n_safety += 1
            penalties += cost_model.safety_penalty
        if (not on_time) and (not conflict) and legal and confirmed:
            n_late += 1
            penalties += cost_model.late_penalty

        revenue += rev
        if success:
            n_success += 1
            rho += c.value
        trust.update(success, affect)

        # 推进机器人状态
        t = end
        pos = c.loc

    margin = revenue - costs - penalties
    return {
        "rho": rho,
        "margin": margin,
        "revenue": revenue,
        "costs": costs,
        "penalties": penalties,
        "success": float(n_success),
        "planned": float(len(tasks)),
        "late": float(n_late),
        "safety_viol": float(n_safety),
        "fto_viol": float(n_fto),
        "asks": float(asked_tasks),
        "final_trust": trust.trust,
    }


def _schedule_order(
    order: Sequence[Contract],
    mats: Dict[str, Material],
    cost_model: CostModel,
    scene: STScene,
    affect: Affect,
    trust0: float,
    initial_pos: Point,
    ask_needed: bool,
    substitute_fto: bool,
    check_windows: bool,
    check_conflicts: bool,
    allow_wait: bool = False,
    wait_step: float = 0.25,
) -> Optional[List[ScheduledTask]]:
    """按给定顺序生成计划；返回 None 表示在启用的约束下不可行。"""
    t = 0.0
    pos = initial_pos
    current_mat = "std"
    out: List[ScheduledTask] = []
    for c in order:
        m = safe_material(c, mats) if substitute_fto else mats.get(c.material, mats["std"])
        if substitute_fto and not m.fto:
            return None
        switch_cost = 0.0
        if m.name != current_mat:
            t += m.switch_time
            switch_cost = cost_model.switch_energy
            current_mat = m.name
        travel = pos.dist(c.loc) / max(1e-6, m.speed)
        base_start = max(c.release, t + travel)
        asked = bool(c.needs_confirmation and ask_needed)
        start = base_start + (cost_model.ask_time if asked else 0.0)
        end = start + c.duration
        if check_conflicts and scene.conflict(c.loc, start, end):
            if not allow_wait:
                return None
            feasible = False
            while start + wait_step <= max(c.release, c.deadline - c.duration) + 1e-9:
                start += wait_step
                end = start + c.duration
                if not scene.conflict(c.loc, start, end):
                    feasible = True
                    break
            if not feasible:
                return None
        if check_windows and end > c.deadline + 1e-9:
            return None
        out.append(ScheduledTask(c, m, start, end, asked, travel, switch_cost))
        t = end
        pos = c.loc
    return out

def _plan_value(
    tasks: List[ScheduledTask],
    cost_model: CostModel,
    affect: Affect,
    trust0: float,
) -> float:
    trust = TrustLedger(trust0)
    value = 0.0
    for st in tasks:
        c = st.contract
        m = st.material
        costs = c.duration * m.energy_rate * cost_model.energy_price
        costs += m.license_fee + cost_model.risk_price * m.risk
        if st.asked:
            costs += cost_model.ask_base_cost * affect.attention_mult
        rev = 0.0
        if st.asked or not c.needs_confirmation:
            trust_factor = trust.multiplier(cost_model)
            if c.pricing == "outcome":
                rev = c.price * trust_factor
            elif c.pricing == "fee":
                rev = c.price * 0.85 * trust_factor
            elif c.pricing == "subscription":
                rev = c.price * max(0.5, c.already_paid) * trust_factor
            else:
                rev = c.price * trust_factor
        success = (st.asked or not c.needs_confirmation) and m.fto
        trust.update(success, affect)
        value += rev - costs
    return value


def plan_full(
    contracts: Sequence[Contract],
    mats: Dict[str, Material],
    cost_model: CostModel,
    scene: STScene,
    affect: Affect,
    trust0: float = 0.5,
    initial_pos: Point = Point(0.0, 0.0),
    allow_ask: bool = True,
    substitute_fto: bool = True,
    check_windows: bool = True,
    check_conflicts: bool = True,
) -> Plan:
    """STBM-EMBC 规划器：枚举子集序列，最大化净社会剩余 W。"""
    n = len(contracts)
    best_tasks: List[ScheduledTask] = []
    best_val = 0.0
    idxs = list(range(n))
    for k in range(1, n + 1):
        for perm in itertools.permutations(idxs, k):
            order = [contracts[i] for i in perm]
            tasks = _schedule_order(
                order, mats, cost_model, scene, affect, trust0, initial_pos,
                ask_needed=allow_ask, substitute_fto=substitute_fto,
                check_windows=check_windows, check_conflicts=check_conflicts,
                allow_wait=check_conflicts,
            )
            if tasks is None:
                continue
            val = _plan_value(tasks, cost_model, affect, trust0)
            if val > best_val:
                best_val = val
                best_tasks = tasks
    return Plan(best_tasks, "STBM-full" if allow_ask and substitute_fto else "ablation", best_val)


def plan_st_only(
    contracts: Sequence[Contract],
    mats: Dict[str, Material],
    cost_model: CostModel,
    scene: STScene,
    affect: Affect,
    trust0: float = 0.5,
    initial_pos: Point = Point(0.0, 0.0),
) -> Plan:
    """B2：纯时空可行 + 最大化官方价值；无商业/合法/注意力建模。"""
    n = len(contracts)
    best_tasks: List[ScheduledTask] = []
    best_rho = 0.0
    for k in range(1, n + 1):
        for perm in itertools.permutations(range(n), k):
            order = [contracts[i] for i in perm]
            tasks = _schedule_order(
                order, mats, cost_model, scene, affect, trust0, initial_pos,
                ask_needed=False, substitute_fto=False,
                check_windows=True, check_conflicts=True, allow_wait=True,
            )
            if tasks is None:
                continue
            rho = sum(st.contract.value for st in tasks)
            if rho > best_rho:
                best_rho = rho
                best_tasks = tasks
    return Plan(best_tasks, "ST-only", best_rho)


def plan_business_only(
    contracts: Sequence[Contract],
    mats: Dict[str, Material],
    cost_model: CostModel,
    scene: STScene,
    affect: Affect,
    trust0: float = 0.5,
    initial_pos: Point = Point(0.0, 0.0),
) -> Plan:
    """B3：仅做商业净剩余筛选，忽视时空窗口/冲突/转移耗时。"""
    trust = TrustLedger(trust0)
    chosen: List[Contract] = []
    for c in sorted(contracts, key=lambda x: (x.deadline, -x.value)):
        m = safe_material(c, mats)
        costs = c.duration * m.energy_rate * cost_model.energy_price
        costs += m.license_fee + cost_model.risk_price * m.risk
        if c.needs_confirmation:
            costs += cost_model.ask_base_cost * affect.attention_mult
        rev = c.price * trust.multiplier(cost_model) * (0.85 if c.pricing == "fee" else 1.0)
        if rev - costs > 0:
            chosen.append(c)
            trust.update(True, affect)
    tasks: List[ScheduledTask] = []
    t = 0.0
    pos = initial_pos
    current = "std"
    for c in chosen:
        m = safe_material(c, mats)
        if m.name != current:
            t += m.switch_time
            current = m.name
        travel = pos.dist(c.loc) / max(1e-6, m.speed)
        start = max(c.release, t + travel)
        asked = c.needs_confirmation
        if asked:
            start += cost_model.ask_time
        end = start + c.duration
        tasks.append(ScheduledTask(c, m, start, end, asked, travel, 0.0))
        t = end
        pos = c.loc
    # 保持顺序即商业优先级（截止期 + 价值）
    return Plan(tasks, "business-only", 0.0)


def plan_reward_only(
    contracts: Sequence[Contract],
    mats: Dict[str, Material],
    cost_model: CostModel,
    scene: STScene,
    affect: Affect,
    trust0: float = 0.5,
    initial_pos: Point = Point(0.0, 0.0),
) -> Plan:
    """B1：只看官方价值，无时空/成本/合法/注意力推理。"""
    chosen = sorted(contracts, key=lambda c: (c.deadline, -c.value))
    tasks: List[ScheduledTask] = []
    t = 0.0
    pos = initial_pos
    current = "std"
    for c in chosen:
        m = mats.get(c.material, mats["std"])
        if m.name != current:
            t += m.switch_time
            current = m.name
        travel = pos.dist(c.loc) / max(1e-6, m.speed)
        start = max(c.release, t + travel)
        end = start + c.duration
        tasks.append(ScheduledTask(c, m, start, end, False, travel, 0.0))
        t = end
        pos = c.loc
    return Plan(tasks, "reward-only", 0.0)


# ==================== 4. 合成场景与对照实验 ====================

def make_episode(seed: int) -> Tuple[List[Contract], STScene]:
    rng = random.Random(seed)
    mats = ["std", "fast", "precision", "std", "std", "restricted"]
    pricing_modes = ["outcome", "fee", "subscription"]
    contracts: List[Contract] = []
    n = 6
    for i in range(n):
        x = rng.uniform(0.0, 5.0)
        y = rng.uniform(0.0, 4.0)
        release = rng.uniform(0.0, 3.0)
        duration = rng.uniform(0.6, 1.2)
        slack = rng.uniform(2.0, 4.5)
        deadline = release + duration + slack
        value = rng.uniform(6.0, 14.0)
        price_ratio = rng.uniform(0.85, 1.10)
        contracts.append(Contract(
            id=f"t{i}",
            loc=Point(x, y),
            release=release,
            deadline=deadline,
            duration=duration,
            value=value,
            price=value * price_ratio,
            pricing=rng.choice(pricing_modes),
            material=mats[i],
            needs_confirmation=(i in (1, 4)),
            already_paid=rng.uniform(0.6, 0.9),
        ))
    # 人类动态轨迹：横向穿过工作区，制造部分时空冲突
    y0 = rng.uniform(1.2, 2.8)
    tube = DynamicTube([
        (0.0, Point(-1.0, y0)),
        (6.0, Point(6.5, y0 + rng.uniform(-0.8, 0.8))),
        (12.0, Point(6.5, 0.5)),
    ], radius=0.65)
    scene = STScene([tube])
    return contracts, scene

def run_benchmark(n_episodes: int = 24, verbose: bool = False) -> Dict[str, Dict[str, float]]:
    mats = material_map()
    cost_model = CostModel()
    affect = Affect("anxious", 0.8)
    planners = {
        "reward-only": plan_reward_only,
        "ST-only": plan_st_only,
        "business-only": plan_business_only,
        "STBM-no-ask": lambda cs, m, cm, sc, af: plan_full(
            cs, m, cm, sc, af, allow_ask=False, substitute_fto=True,
            check_windows=True, check_conflicts=True),
        "STBM-no-St": lambda cs, m, cm, sc, af: plan_full(
            cs, m, cm, sc, af, allow_ask=True, substitute_fto=True,
            check_windows=False, check_conflicts=False),
        "STBM-full": lambda cs, m, cm, sc, af: plan_full(
            cs, m, cm, sc, af, allow_ask=True, substitute_fto=True,
            check_windows=True, check_conflicts=True),
    }
    agg: Dict[str, Dict[str, float]] = {}
    raw: Dict[str, Dict[str, List[float]]] = {}
    for name in planners:
        raw[name] = {}
        agg[name] = {}
    for seed in range(n_episodes):
        contracts, scene = make_episode(seed)
        for name, fn in planners.items():
            plan = fn(contracts, mats, cost_model, scene, affect)
            metrics = simulate_plan(plan.tasks, mats, cost_model, scene, affect)
            metrics["planned_value"] = plan.planned_value
            for k, v in metrics.items():
                raw[name].setdefault(k, []).append(v)
    for name in planners:
        for k, vals in raw[name].items():
            agg[name][k] = sum(vals) / len(vals)
    if verbose:
        print(f"{'planner':<16s} {'rho':>7s} {'margin':>8s} {'succ':>5s} {'late':>5s} "
              f"{'saf':>4s} {'fto':>4s} {'asks':>5s} {'trust':>6s}")
        for name, m in agg.items():
            print(f"{name:<16s} {m['rho']:7.2f} {m['margin']:8.2f} {m['success']:5.2f} "
                  f"{m['late']:5.2f} {m['safety_viol']:4.2f} {m['fto_viol']:4.2f} "
                  f"{m['asks']:5.2f} {m['final_trust']:6.2f}")
    return agg


def self_check() -> None:
    print("=" * 74)
    print("[Check 1] Allen 区间关系与时空冲突/STN 剪枝")
    assert allen_relation((0, 2), (3, 5)) == "before"
    assert allen_relation((0, 2), (2, 4)) == "meets"
    assert allen_relation((0, 3), (2, 5)) == "overlaps"
    assert allen_relation((0, 5), (1, 4)) == "contains"
    assert allen_relation((2, 5), (0, 3)) == "overlapped_by"
    assert allen_relation((0, 3), (0, 3)) == "equals"
    print("  Allen relations: before/meets/overlaps/contains/overlapped_by/equals OK")

    # 时空冲突：任务区间 [1,2] 位于人类轨迹附近
    tube = DynamicTube([(0.0, Point(0.0, 0.0)), (5.0, Point(5.0, 0.0))], radius=1.0)
    scene = STScene([tube])
    assert scene.conflict(Point(1.0, 0.0), 1.0, 2.0) is True
    assert scene.conflict(Point(1.0, 5.0), 1.0, 2.0) is False
    print("  ST conflict: human tube collision detected / far location free OK")

    # STN 可行性：同一任务顺序，宽松窗口可行，紧窗口被剪枝
    mats = material_map()
    cm = CostModel()
    aff = Affect("calm", 0.8)
    c1 = Contract("a", Point(2.0, 0.0), 0.0, 10.0, 1.0, 10.0, 10.0, material="std")
    c2 = Contract("b", Point(8.0, 0.0), 0.0, 20.0, 1.0, 10.0, 10.0, material="std")
    ok_plan = _schedule_order([c1, c2], mats, cm, STScene([]), aff, 0.5, Point(0, 0),
                              ask_needed=False, substitute_fto=True,
                              check_windows=True, check_conflicts=True)
    assert ok_plan is not None
    c2_tight = Contract("b2", Point(8.0, 0.0), 0.0, 4.0, 1.0, 10.0, 10.0, material="std")
    bad_plan = _schedule_order([c1, c2_tight], mats, cm, STScene([]), aff, 0.5, Point(0, 0),
                               ask_needed=False, substitute_fto=True,
                               check_windows=True, check_conflicts=True)
    assert bad_plan is None
    print("  STN/reachability: feasible sequence kept, tight deadline pruned OK")

    print("=" * 74)
    print("[Check 2] FTO 过滤与注意力 VOI")
    restricted = mats["restricted"]
    assert restricted.fto is False
    c_req = Contract("r", Point(1, 1), 0, 10, 1, 10, 10, material="restricted",
                     needs_confirmation=True)
    assert safe_material(c_req, mats).fto is True
    # 焦虑的人像注意力成本更高，但确认带来的 VOI 仍为正时应当 ASK
    vois = {}
    for label in ("calm", "anxious", "excited", "fatigued"):
        a = Affect(label, 0.8)
        ask_cost = cm.ask_base_cost * a.attention_mult
        voi = c_req.value - ask_cost
        vois[label] = voi
        assert voi > 0
    print(f"  FTO: restricted -> fallback {safe_material(c_req, mats).name}; "
          f"VOI(anxious)={vois['anxious']:.2f} > 0 -> ASK")
    print("=" * 74)

    print("[Check 3] 对照实验（24 个随机时空场景，anxious 人像）")
    agg = run_benchmark(24, verbose=True)
    print("=" * 74)
    full = agg["STBM-full"]
    print(f"  STBM-full vs ST-only:   margin {full['margin']:.2f} vs "
          f"{agg['ST-only']['margin']:.2f}; rho {full['rho']:.2f} vs {agg['ST-only']['rho']:.2f}")
    print(f"  STBM-full vs reward:    rho {full['rho']:.2f} vs {agg['reward-only']['rho']:.2f}; "
          f"safety {full['safety_viol']:.2f} vs {agg['reward-only']['safety_viol']:.2f}")
    print(f"  STBM-full vs business:  margin {full['margin']:.2f} vs "
          f"{agg['business-only']['margin']:.2f}; late {full['late']:.2f} vs "
          f"{agg['business-only']['late']:.2f}")
    print(f"  STBM-full vs no-ask:    rho {full['rho']:.2f} vs "
          f"{agg['STBM-no-ask']['rho']:.2f}; trust {full['final_trust']:.2f} vs "
          f"{agg['STBM-no-ask']['final_trust']:.2f}")
    print("=" * 74)


if __name__ == "__main__":
    self_check()
