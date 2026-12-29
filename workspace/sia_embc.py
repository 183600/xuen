from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any, Set
import copy
import math


# ==================== 基础数据结构 ====================

class IsolationError(RuntimeError):
    """跨命名空间写入、隔离态写入或过期 epoch 写入被拒绝。"""


@dataclass
class Material:
    name: str
    kind: str
    energy: float
    risk: float
    fto: bool
    applies_to: Set[str] = field(default_factory=set)


@dataclass
class Affect:
    label: str = "calm"
    confidence: float = 0.8

    @property
    def margin_boost(self) -> float:
        return {"calm": 0.05, "anxious": 0.18,
                "excited": 0.08, "fatigued": 0.12}[self.label]

    @property
    def speed_cap(self) -> float:
        return {"calm": 1.0, "anxious": 0.55,
                "excited": 1.1, "fatigued": 0.7}[self.label]

    @property
    def quorum_boost(self) -> float:
        return {"calm": 0.0, "anxious": 0.15,
                "excited": 0.0, "fatigued": 0.10}[self.label]

    @property
    def extra_robots(self) -> int:
        return {"calm": 0, "anxious": 1,
                "excited": 0, "fatigued": 1}[self.label]


@dataclass
class BlockSpec:
    name: str
    block_type: str
    requirements: Set[str]
    min_robots: int = 1
    quorum_frac: float = 0.67
    target: Tuple[int, int] = (0, 0)
    status: str = "pending"


@dataclass
class RobotAgent:
    sid: str
    capabilities: Set[str]
    materials: List[Material]
    pos: Tuple[float, float]
    battery: float = 1.0
    reliability: float = 0.9
    avail: float = 0.95          # 单机稳态可用度（健康概率）
    trust: float = 1.0
    active: bool = True

    def capable(self, block: BlockSpec) -> bool:
        if not self.active:
            return False
        if not block.requirements.issubset(self.capabilities):
            return False
        return any(m.fto and (block.block_type in m.applies_to or "any" in m.applies_to)
                   for m in self.materials)

    def distance_to(self, target: Tuple[float, float]) -> float:
        return math.dist(self.pos, target)


@dataclass(frozen=True)
class StateEnvelope:
    owner: str
    version: int
    epoch: int
    payload: Dict[str, Any]


# ==================== 1. 状态隔离：分区存储 + 快照/事务 + 检疫 ====================

class IsolatedStateStore:
    """每个机器人拥有独立分区；写操作必须由 owner 发起（令牌校验）。

    - 分区：owner -> {key: value}，不同 owner 不可互相读写；
    - 快照/恢复：restore 后 bump epoch，旧 epoch 的在途写入被拒绝；
    - 事务：暂存写入，commit 原子落盘，异常自动丢弃；
    - 检疫：隔离故障机器人，拒绝对其分区的后续写入。
    """

    def __init__(self) -> None:
        self._parts: Dict[str, Dict[str, Any]] = {}
        self._version: Dict[str, int] = {}
        self._epoch: Dict[str, int] = {}
        self._quarantine: Set[str] = set()
        self._audit: List[Dict[str, Any]] = []
        self._txn: Optional[Dict[str, Dict[str, Any]]] = None

    def register(self, owner: str, initial: Optional[Dict[str, Any]] = None) -> None:
        self._parts.setdefault(owner, copy.deepcopy(initial or {}))
        self._version.setdefault(owner, 0)
        self._epoch.setdefault(owner, 0)

    def _check_actor(self, actor: str, owner: str) -> None:
        if actor != owner:
            self._audit.append({"kind": "cross_owner_write", "actor": actor,
                                "owner": owner})
            raise IsolationError(f"actor {actor!r} 不能写 owner {owner!r} 的分区")

    def write(self, actor: str, owner: str, key: str, value: Any,
              expected_epoch: Optional[int] = None) -> None:
        self._check_actor(actor, owner)
        if owner in self._quarantine:
            self._audit.append({"kind": "quarantined_write", "owner": owner,
                                "key": key})
            raise IsolationError(f"owner {owner!r} 已检疫，拒绝写入")
        cur_epoch = self._epoch.get(owner, 0)
        if expected_epoch is not None and expected_epoch != cur_epoch:
            self._audit.append({"kind": "stale_epoch_write", "owner": owner,
                                "expected": expected_epoch, "actual": cur_epoch})
            raise IsolationError(
                f"epoch 过期：{expected_epoch} != {cur_epoch}")
        target = self._parts if self._txn is None else self._txn
        target.setdefault(owner, {})[key] = copy.deepcopy(value)
        if self._txn is None:
            self._version[owner] = self._version.get(owner, 0) + 1

    def read(self, actor: str, owner: str, key: str,
             default: Any = None) -> Any:
        self._check_actor(actor, owner)
        return copy.deepcopy(self._parts.get(owner, {}).get(key, default))

    def snapshot(self, owner: str) -> StateEnvelope:
        return StateEnvelope(
            owner=owner,
            version=self._version.get(owner, 0),
            epoch=self._epoch.get(owner, 0),
            payload=copy.deepcopy(self._parts.get(owner, {})),
        )

    def restore(self, owner: str, env: StateEnvelope) -> None:
        if env.owner != owner:
            self._audit.append({"kind": "cross_owner_restore", "owner": owner,
                                "snapshot_owner": env.owner})
            raise IsolationError("不能把其他 owner 的快照恢复到本分区")
        self._parts[owner] = copy.deepcopy(env.payload)
        self._version[owner] = env.version
        self._epoch[owner] = env.epoch + 1

    def quarantine(self, owner: str) -> None:
        self._quarantine.add(owner)
        self._audit.append({"kind": "quarantine", "owner": owner})

    def release(self, owner: str) -> None:
        self._quarantine.discard(owner)
        self._audit.append({"kind": "release", "owner": owner})

    def is_quarantined(self, owner: str) -> bool:
        return owner in self._quarantine

    def begin(self) -> None:
        self._txn = copy.deepcopy(self._parts)

    def commit(self) -> None:
        if self._txn is None:
            raise IsolationError("没有活动事务")
        for owner, part in self._txn.items():
            old = self._parts.get(owner, {})
            if part != old:
                self._parts[owner] = copy.deepcopy(part)
                self._version[owner] = self._version.get(owner, 0) + 1
        self._txn = None

    def rollback(self) -> None:
        self._txn = None

    @property
    def violations(self) -> int:
        return len(self._audit)

    @property
    def audit(self) -> List[Dict[str, Any]]:
        return list(self._audit)


class ReadOnlyView:
    """共享信息素/进度的只读快照视图，防止别名写入污染其他分区。"""

    def __init__(self, mapping: Dict[str, Any]):
        self._mapping = copy.deepcopy(mapping)

    def get(self, key: str, default: Any = None) -> Any:
        return copy.deepcopy(self._mapping.get(key, default))

    def as_dict(self) -> Dict[str, Any]:
        return copy.deepcopy(self._mapping)


# ==================== 2. 可用性评估：系统可用性 + 人因可用性 ====================

def poisson_binomial_tail(probs: List[float], k: int) -> float:
    """独立伯努利变量之和 >= k 的概率（O(n^2) 动态规划）。"""
    n = len(probs)
    if k <= 0:
        return 1.0
    if k > n:
        return 0.0
    dp = [0.0] * (n + 1)
    dp[0] = 1.0
    for p in probs:
        p = min(1.0, max(0.0, p))
        for j in range(n, 0, -1):
            dp[j] = dp[j] * (1.0 - p) + dp[j - 1] * p
        dp[0] *= (1.0 - p)
    return min(1.0, max(0.0, sum(dp[k:])))


@dataclass
class AvailabilityReport:
    block_availability: Dict[str, float]
    quorum_liveness: Dict[str, float]
    mission_availability: float
    steady_state: float
    blast_radius_full: int
    blast_radius_isolated: int
    usability: float
    degraded_mode: bool


class AvailabilityEvaluator:
    """同时评估系统可用性（任务连续可用、法定人数活性、故障隔离度）
    与人因可用性（任务连续性、交互负担、信任校准）。"""

    def __init__(self, store: Optional[IsolatedStateStore] = None,
                 availability_threshold: float = 0.60,
                 isolation_enabled: bool = True) -> None:
        self.store = store
        self.threshold = availability_threshold
        self.isolation_enabled = isolation_enabled

    @staticmethod
    def steady_state(mtbf: float, mttr: float) -> float:
        if mtbf <= 0.0:
            return 0.0
        return mtbf / (mtbf + mttr)

    def eligible(self, block: BlockSpec, robots: List[RobotAgent]
                 ) -> List[RobotAgent]:
        out = []
        for r in robots:
            if not r.capable(block):
                continue
            if self.store is not None and self.store.is_quarantined(r.sid):
                continue
            out.append(r)
        return out

    def block_availability(self, block: BlockSpec, robots: List[RobotAgent],
                           affect: Affect) -> Tuple[float, List[RobotAgent]]:
        pool = self.eligible(block, robots)
        probs = [r.reliability * r.avail for r in pool]
        need = block.min_robots + affect.extra_robots
        return poisson_binomial_tail(probs, need), pool

    def quorum_liveness(self, block: BlockSpec, robots: List[RobotAgent],
                        affect: Affect) -> Tuple[float, List[RobotAgent]]:
        pool = self.eligible(block, robots)
        n = len(pool)
        if n == 0:
            return 0.0, pool
        probs = [r.reliability * r.avail for r in pool]
        quorum = min(1.0, block.quorum_frac + affect.quorum_boost)
        need_q = max(1, math.ceil(quorum * n - 1e-9))
        need = max(need_q, block.min_robots + affect.extra_robots)
        return poisson_binomial_tail(probs, need), pool

    def mission_availability(self, blocks: List[BlockSpec],
                             robots: List[RobotAgent],
                             affect: Affect) -> Tuple[float, Dict[str, float],
                                                      Dict[str, float]]:
        per_block: Dict[str, float] = {}
        per_quorum: Dict[str, float] = {}
        prod = 1.0
        for b in blocks:
            ab, _ = self.block_availability(b, robots, affect)
            ql, _ = self.quorum_liveness(b, robots, affect)
            per_block[b.name] = ab
            per_quorum[b.name] = ql
            prod *= ab
        return prod, per_block, per_quorum

    @staticmethod
    def blast_radius(n_agents: int, n_faulty: int, isolation: bool) -> int:
        """状态故障的影响半径：无隔离时共享状态被污染传播到全体；
        有隔离时仅初始故障分区被污染/检疫。"""
        if n_faulty <= 0:
            return 0
        return min(n_agents, n_faulty) if isolation else n_agents

    @staticmethod
    def usability_score(mission_avail: float, interaction_cost: float,
                        trust: float, isolation_ok: bool) -> float:
        """人因可用性启发式评分（[0,1]）：任务连续性 45%、信任 25%、
        交互负担 20%、隔离完整性 10%。"""
        interaction_term = 1.0 - min(1.0, max(0.0, interaction_cost / 10.0))
        return (0.45 * mission_avail + 0.25 * trust
                + 0.20 * interaction_term
                + 0.10 * (1.0 if isolation_ok else 0.0))

    def evaluate(self, blocks: List[BlockSpec], robots: List[RobotAgent],
                 affect: Affect, n_faulty: int = 1,
                 interaction_cost: float = 2.0,
                 trust: float = 0.9) -> AvailabilityReport:
        ma, per_b, per_q = self.mission_availability(blocks, robots, affect)
        ss = self.steady_state(100.0, 5.0)
        full = self.blast_radius(len(robots), n_faulty, isolation=False)
        iso = self.blast_radius(len(robots), n_faulty, isolation=True)
        radius = iso if self.isolation_enabled else full
        u = self.usability_score(
            ma, interaction_cost, trust, isolation_ok=self.isolation_enabled)
        return AvailabilityReport(
            block_availability=per_b,
            quorum_liveness=per_q,
            mission_availability=ma,
            steady_state=ss,
            blast_radius_full=full,
            blast_radius_isolated=iso,
            usability=round(u, 4),
            degraded_mode=ma < self.threshold,
        )


# ==================== 3. 状态隔离感知的块级控制器 ====================

def verify_quorum(block: BlockSpec, team: List[RobotAgent],
                  reports: Dict[str, bool], affect: Affect
                  ) -> Tuple[bool, float]:
    if len(team) < block.min_robots:
        return False, 0.0
    total = 0.0
    yes = 0.0
    for r in team:
        w = max(0.05, r.trust * r.reliability * r.avail)
        total += w
        if reports.get(r.sid, False):
            yes += w
    frac = yes / total if total > 0 else 0.0
    quorum = min(1.0, block.quorum_frac + affect.quorum_boost)
    return frac >= quorum, frac


class StateIsolatedSwarmController:
    """SIA-EMBC 集成控制器：状态隔离 + 可用性门控 + 可用性感知选队 +
    法定人数验证 + 故障检疫/回滚（只回滚当前块）。"""

    def __init__(self, robots: List[RobotAgent], blocks: List[BlockSpec],
                 affect: Affect, store: Optional[IsolatedStateStore] = None,
                 evaluator: Optional[AvailabilityEvaluator] = None,
                 availability_threshold: float = 0.60) -> None:
        self.robots = list(robots)
        self.by_id = {r.sid: r for r in robots}
        self.blocks = blocks
        self.affect = affect
        self.store = store or IsolatedStateStore()
        for r in robots:
            self.store.register(r.sid, {"last_block": None, "progress": 0})
        self.evaluator = evaluator or AvailabilityEvaluator(
            self.store, availability_threshold)
        self.evaluator.store = self.store
        self.threshold = availability_threshold
        self.idx = 0
        self.trace: List[Dict[str, Any]] = []

    def current_block(self) -> Optional[BlockSpec]:
        return self.blocks[self.idx] if self.idx < len(self.blocks) else None

    def choose_team(self, block: BlockSpec,
                    exclude: Set[str] = frozenset()) -> List[RobotAgent]:
        pool = [r for r in self.evaluator.eligible(block, self.robots)
                if r.sid not in exclude]
        need = block.min_robots + self.affect.extra_robots

        def score(r: RobotAgent) -> float:
            mat_cost = min((m.energy + m.risk for m in r.materials if m.fto
                            and (block.block_type in m.applies_to
                                 or "any" in m.applies_to)),
                           default=float("inf"))
            return (0.45 * r.reliability * r.avail + 0.25 * r.trust
                    + 0.15 * r.battery + 0.15 / (1.0 + mat_cost)
                    - 0.02 * r.distance_to(block.target))

        pool.sort(key=score, reverse=True)
        return pool[:need]

    def execute_block(self, block: BlockSpec,
                      reports: Dict[str, bool],
                      faulty: Optional[Set[str]] = None) -> Dict[str, Any]:
        faulty = set(faulty or set())
        snaps = {r.sid: self.store.snapshot(r.sid) for r in self.robots}
        a_block, pool = self.evaluator.block_availability(
            block, self.robots, self.affect)
        q_live, _ = self.evaluator.quorum_liveness(
            block, self.robots, self.affect)
        degraded = a_block < self.threshold
        team = self.choose_team(block)
        passed, frac = verify_quorum(block, team, reports, self.affect)

        row: Dict[str, Any] = {
            "block": block.name,
            "type": block.block_type,
            "team": [r.sid for r in team],
            "block_availability": round(a_block, 4),
            "quorum_liveness": round(q_live, 4),
            "degraded": degraded,
            "quorum_frac": round(frac, 3),
            "passed": passed,
        }

        if passed:
            for r in team:
                self.store.write(r.sid, r.sid, "last_block", block.name)
                self.store.write(r.sid, r.sid, "progress",
                                 self.store.read(r.sid, r.sid, "progress", 0) + 1)
            block.status = "passed"
            self.idx += 1
            self.trace.append(row)
            return row

        # 失败处理（仅回滚当前块，不回滚已通过块）
        suspects = [sid for sid in faulty if sid in self.by_id] or [
            r.sid for r in team if not reports.get(r.sid, False)]
        quarantined = []
        for sid in suspects:
            self.store.quarantine(sid)
            self.by_id[sid].active = False
            quarantined.append(sid)
        for r in self.robots:
            if r.sid not in quarantined:
                self.store.restore(r.sid, snaps[r.sid])
        retry_team = self.choose_team(
            block, exclude=set(quarantined))
        retry_reports = {r.sid: True for r in retry_team}
        retry_passed, retry_frac = verify_quorum(
            block, retry_team, retry_reports, self.affect)
        row.update({
            "quarantined": quarantined,
            "retry_team": [r.sid for r in retry_team],
            "retry_frac": round(retry_frac, 3),
            "retry_passed": retry_passed,
            "blast_radius": len(quarantined),
        })
        if retry_passed:
            for r in retry_team:
                self.store.write(r.sid, r.sid, "last_block", block.name)
            block.status = "passed"
            self.idx += 1
        self.trace.append(row)
        return row

    def run_mission(self, report_fn, max_attempts: int = 3) -> Dict[str, Any]:
        attempts: Dict[str, int] = {}
        while self.current_block() is not None:
            block = self.current_block()
            attempts[block.name] = attempts.get(block.name, 0) + 1
            reports, faulty = report_fn(block)
            self.execute_block(block, reports, faulty)
            if attempts[block.name] >= max_attempts and block.status != "passed":
                block.status = "blocked"
                break
        return {
            "blocks": [b.name for b in self.blocks],
            "statuses": {b.name: b.status for b in self.blocks},
            "trace": self.trace,
            "violations": self.store.violations,
        }


# ==================== 4. 合成演示与自检 ====================

def build_materials() -> Dict[str, Material]:
    return {
        "soft_gripper": Material("soft_gripper", "gripper", 0.4, 0.2, True,
                                 {"grasp", "handoff", "place", "any"}),
        "hard_gripper": Material("hard_gripper", "gripper", 0.6, 0.4, True,
                                 {"grasp", "carry", "place", "any"}),
        "magnetic_gripper": Material("magnetic_gripper", "gripper", 0.3, 0.3,
                                     False, {"carry", "place"}),
        "low_impedance": Material("low_impedance", "impedance", 0.3, 0.2,
                                  True, {"grasp", "handoff", "place", "any"}),
        "wheel": Material("wheel", "locomotion", 0.2, 0.1, True,
                          {"navigate", "carry"}),
    }


def build_robots(mats: Dict[str, Material]) -> List[RobotAgent]:
    return [
        RobotAgent("r1", {"navigate", "grasp", "carry", "place", "handoff"},
                   [mats["soft_gripper"], mats["low_impedance"], mats["wheel"]],
                   (1.0, 1.0), battery=0.9, reliability=0.95, avail=0.95,
                   trust=1.0),
        RobotAgent("r2", {"navigate", "grasp", "carry", "handoff"},
                   [mats["hard_gripper"], mats["magnetic_gripper"], mats["wheel"]],
                   (2.0, 2.0), battery=0.7, reliability=0.85, avail=0.90,
                   trust=0.95),
        RobotAgent("r3", {"navigate", "grasp", "carry", "place", "handoff"},
                   [mats["soft_gripper"], mats["low_impedance"], mats["wheel"]],
                   (5.0, 5.0), battery=0.8, reliability=0.90, avail=0.92,
                   trust=0.90),
    ]


def build_blocks() -> List[BlockSpec]:
    return [
        BlockSpec("b_approach", "approach", {"navigate"}, 1, 0.67, (1, 1)),
        BlockSpec("b_grasp", "grasp", {"grasp"}, 2, 0.67, (2, 2)),
        BlockSpec("b_carry", "carry", {"carry"}, 2, 0.67, (5, 5)),
        BlockSpec("b_place", "place", {"place"}, 1, 0.67, (7, 7)),
        BlockSpec("b_handoff", "handoff", {"handoff"}, 2, 0.67, (9, 9)),
    ]


def demo() -> None:
    print("=" * 72)
    print("[Demo 1] 状态隔离：分区写入、跨 owner 拒绝、快照/epoch、检疫")
    store = IsolatedStateStore()
    store.register("r1", {"progress": 0})
    store.register("r2", {"progress": 0})
    store.write("r1", "r1", "progress", 1)
    store.write("r2", "r2", "progress", 2)
    print(f"  r1.progress={store.read('r1', 'r1', 'progress')} "
          f"r2.progress={store.read('r2', 'r2', 'progress')}")
    try:
        store.write("r1", "r2", "progress", 99)
    except IsolationError as e:
        print(f"  跨 owner 写入被拒绝：{e}")
    snap = store.snapshot("r1")
    store.write("r1", "r1", "progress", 10)
    store.restore("r1", snap)
    print(f"  恢复快照后 r1.progress={store.read('r1', 'r1', 'progress')} "
          f"epoch={store._epoch['r1']}")
    try:
        store.write("r1", "r1", "progress", 42, expected_epoch=0)
    except IsolationError as e:
        print(f"  过期 epoch 写入被拒绝：{e}")
    store.quarantine("r2")
    try:
        store.write("r2", "r2", "progress", 3)
    except IsolationError as e:
        print(f"  检疫分区写入被拒绝：{e}")
    print(f"  audit 事件数={store.violations} "
          f"kinds={[a['kind'] for a in store.audit]}")

    print("=" * 72)
    print("[Demo 2] 可用性评估：calm vs anxious（焦虑增加冗余并提高法定人数）")
    mats = build_materials()
    blocks = build_blocks()
    for label, conf in (("calm", 0.8), ("anxious", 0.7)):
        robots = build_robots(mats)
        ev = AvailabilityEvaluator(isolation_enabled=True)
        rep = ev.evaluate(blocks, robots, Affect(label, conf))
        print(f"  affect={label:<7s} mission_avail={rep.mission_availability:.4f} "
              f"grasp_block={rep.block_availability['b_grasp']:.4f} "
              f"grasp_quorum={rep.quorum_liveness['b_grasp']:.4f} "
              f"usability={rep.usability:.3f} degraded={rep.degraded_mode}")

    print("=" * 72)
    print("[Demo 3] 可用性感知选队：优先高可靠/高可用/高信任")
    robots = build_robots(mats)
    ctrl = StateIsolatedSwarmController(
        robots, build_blocks(), Affect("calm", 0.8))
    team = ctrl.choose_team(ctrl.blocks[1])
    print(f"  b_grasp team={[r.sid for r in team]} "
          f"(r3 距离远/可靠性低，排在后面)")

    print("=" * 72)
    print("[Demo 4] 故障隔离与仅当前块回滚（r2 误报，r1/r3 已通过块不回滚）")
    robots = build_robots(mats)
    ctrl = StateIsolatedSwarmController(
        robots, build_blocks(), Affect("anxious", 0.7))
    seq = [
        ({"r1": True, "r2": True}, set()),
        ({"r1": True, "r2": False, "r3": True}, {"r2"}),
        ({"r1": True, "r3": True}, set()),
        ({"r1": True, "r3": True}, set()),
        ({"r1": True, "r3": True}, set()),
    ]
    it = iter(seq)

    def report_fn(block):
        return next(it, ({}, set()))

    result = ctrl.run_mission(report_fn)
    print(f"  statuses={result['statuses']}")
    for row in result["trace"]:
        print(f"  {row['block']:<12s} team={row['team']} "
              f"passed={row['passed']} avail={row['block_availability']} "
              f"quorum={row['quorum_frac']}"
              + (f" quarantined={row['quarantined']} "
                 f"retry={row['retry_team']} retry_passed={row['retry_passed']}"
                 if "quarantined" in row else ""))
    print(f"  r1.progress={ctrl.store.read('r1', 'r1', 'progress')} "
          f"r2.quarantined={ctrl.store.is_quarantined('r2')} "
          f"r3.progress={ctrl.store.read('r3', 'r3', 'progress')}")

    print("=" * 72)
    print("[Demo 5] 影响半径与人因可用性：隔离 vs 无隔离")
    full = AvailabilityEvaluator.blast_radius(3, 1, isolation=False)
    iso = AvailabilityEvaluator.blast_radius(3, 1, isolation=True)
    ev = AvailabilityEvaluator(isolation_enabled=True)
    rep = ev.evaluate(build_blocks(), build_robots(mats), Affect("calm", 0.8),
                      n_faulty=1, interaction_cost=2.0, trust=0.9)
    u_no_iso = AvailabilityEvaluator.usability_score(
        rep.mission_availability, 2.0, 0.9, isolation_ok=False)
    print(f"  blast_radius: full={full} isolated={iso}")
    print(f"  usability_isolated={rep.usability:.3f} "
          f"usability_no_isolation={u_no_iso:.3f}")
    print("=" * 72)


if __name__ == "__main__":
    demo()
