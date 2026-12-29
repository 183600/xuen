"""LLM-EMBC-GMC demo: Generalist Multi-robot Coordination.

Extends LLM-EMBC-AVD+ (voice/affect/dual-arm) from one dual-arm body to a
heterogeneous fleet of general-purpose robots:
  capability profile -> embodiment-agnostic task graph -> auction grounding
  -> collective world model -> collective safety envelope + coupling
  -> lease commit -> collective projection -> execution/monitor -> degradation.

Run: python3 gmc_demo.py
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple
import numpy as np


# ---------------- capability profile & task graph ----------------

@dataclass
class RobotProfile:
    rid: str
    embodiment: str
    dof: int
    skills: Set[str]
    payload: float
    max_speed: float
    safety_margin: float
    force_limit: float
    comm_range: float = 10.0
    pos: np.ndarray = field(default_factory=lambda: np.zeros(3))

    def supports(self, slot: "SkillSlot") -> bool:
        return slot.skill in self.skills and slot.payload <= self.payload


@dataclass
class SkillSlot:
    sid: str
    skill: str
    obj: str
    payload: float
    duration: float
    workers: int = 1
    shared: bool = False
    deps: List[str] = field(default_factory=list)


@dataclass
class TaskGraph:
    slots: List[SkillSlot]
    source_text: str

    def by_id(self) -> Dict[str, SkillSlot]:
        return {s.sid: s for s in self.slots}


class GeneralistPlanner:
    """LLM stand-in: maps instruction to embodiment-agnostic skill slots."""

    def parse(self, text: str) -> TaskGraph:
        slots: List[SkillSlot] = []
        if "长条形" in text or "协同搬运" in text:
            slots.append(SkillSlot("s0", "collaborative_carry", "long_bar",
                                   payload=3.0, duration=2.0, workers=2,
                                   shared=True))
            slots.append(SkillSlot("s1", "place", "long_bar", payload=3.0,
                                   duration=1.0, workers=2, shared=True,
                                   deps=["s0"]))
        elif "交接" in text:
            slots.append(SkillSlot("s0", "pick", "box", payload=1.5, duration=1.0))
            slots.append(SkillSlot("s1", "handover", "box", payload=1.5,
                                   duration=1.2, workers=2, shared=True,
                                   deps=["s0"]))
            slots.append(SkillSlot("s2", "place", "box", payload=1.5,
                                   duration=1.0, deps=["s1"]))
        elif "整理" in text or "清理" in text:
            for i, obj in enumerate(["cup", "book", "tool"]):
                slots.append(SkillSlot(f"s{i}", "pick", obj, payload=0.8,
                                       duration=0.8))
                slots.append(SkillSlot(f"p{i}", "place", obj, payload=0.8,
                                       duration=0.7, deps=[f"s{i}"]))
        else:
            slots.append(SkillSlot("s0", "pick", "cup", payload=0.5, duration=1.0))
            slots.append(SkillSlot("s1", "place", "cup", payload=0.5,
                                   duration=0.8, deps=["s0"]))
        return TaskGraph(slots=slots, source_text=text)


# ---------------- grounding / auction ----------------

@dataclass
class Assignment:
    slot_id: str
    robots: List[str]
    bid: float


class AuctionGrounder:
    """Capability-constrained auction with load balancing and worker sync."""

    def __init__(self, robots: List[RobotProfile]):
        self.robots = {r.rid: r for r in robots}
        self.load: Dict[str, List[str]] = {r.rid: [] for r in robots}
        self.lease: Dict[str, Dict] = {}

    def ground(self, graph: TaskGraph) -> Tuple[List[Assignment], List[str]]:
        assignments: List[Assignment] = []
        unassigned: List[str] = []
        order = self._topo(graph)
        for sid in order:
            slot = graph.by_id()[sid]
            eligible = [r for r in self.robots.values() if r.supports(slot)]
            if len(eligible) < slot.workers:
                unassigned.append(f"{sid}:能力/数量不足")
                continue
            bids = []
            for r in eligible:
                cost = slot.duration * (1.0 + 0.35 * len(self.load[r.rid]))
                cost += 0.15 / max(r.max_speed, 1e-6)
                if slot.shared and r.comm_range < 2.0:
                    cost += 10.0
                bids.append((cost, r.rid))
            bids.sort()
            chosen = self._pick_connected(slot, bids)
            if len(chosen) < slot.workers:
                unassigned.append(f"{sid}:通信邻接不足")
                continue
            chosen_r = [rid for _, rid in chosen]
            # sync dependency: shared workers must wait on same dep set
            for rid in chosen_r:
                self.load[rid].append(sid)
            assignments.append(Assignment(
                slot_id=sid, robots=chosen_r,
                bid=float(sum(b for b, _ in chosen))))
            self.lease[sid] = {
                "robots": chosen_r,
                "issued": True,
                "expires_after": 3.0,
            }
        return assignments, unassigned

    def _pick_connected(self, slot: SkillSlot, bids):
        if not slot.shared or slot.workers <= 1:
            return bids[:slot.workers]
        # pick cheapest anchor, then cheapest partner within comm range
        anchor = bids[0]
        r0 = self.robots[anchor[1]]
        rest = []
        for b, rid in bids[1:]:
            r1 = self.robots[rid]
            dist = float(np.linalg.norm(r0.pos - r1.pos))
            if dist <= min(r0.comm_range, r1.comm_range):
                rest.append((b + 0.1 * dist, rid))
        rest.sort()
        if not rest:
            return [anchor]
        return [anchor, rest[0]]

    def _topo(self, graph: TaskGraph) -> List[str]:
        ids = [s.sid for s in graph.slots]
        deps = {s.sid: set(s.deps) for s in graph.slots}
        out: List[str] = []
        while deps:
            ready = [i for i in ids if i in deps and not (deps[i] - set(out))]
            if not ready:
                ready = [min(deps, key=lambda k: len(deps[k]))]
            for i in ready:
                if i not in out:
                    out.append(i)
                deps.pop(i, None)
        return out


# ---------------- collective world model & envelope ----------------

@dataclass
class CollectiveWorldModel:
    object_poses: Dict[str, np.ndarray]
    robot_positions: Dict[str, np.ndarray]
    state_age: Dict[str, float]
    comm_ok: Dict[str, bool]
    coupling_error_override: Optional[float] = None
    sync_error_override: Optional[float] = None

    def max_age(self) -> float:
        return max(self.state_age.values()) if self.state_age else 0.0


@dataclass
class CollectiveEnvelope:
    local_margins: Dict[str, float]
    force_limits: Dict[str, float]
    coupling_feasible: bool
    coupling_error: float
    sync_error: float
    stale: bool
    feasible: bool


class CollectiveEnvelopeBuilder:
    def __init__(self, coupling_thr: float = 0.3, sync_thr: float = 0.1,
                 stale_age: float = 0.5):
        self.coupling_thr = coupling_thr
        self.sync_thr = sync_thr
        self.stale_age = stale_age

    def build(self, robots: Dict[str, RobotProfile],
              assignments: List[Assignment],
              world: CollectiveWorldModel,
              affects: Optional[Dict[str, float]] = None) -> CollectiveEnvelope:
        affects = affects or {}
        local_margins, force_limits = {}, {}
        for rid, r in robots.items():
            a = float(affects.get("urgency", 0.0)) if rid in affects else 0.0
            local_margins[rid] = max(0.05, r.safety_margin * (1.0 - 0.3 * a))
            force_limits[rid] = r.force_limit
        stale = world.max_age() > self.stale_age
        coupling_err, sync_err = 0.0, 0.0
        for asg in assignments:
            if len(asg.robots) < 2:
                continue
            f = [force_limits[rid] * 0.7 for rid in asg.robots]
            coupling_err = abs(f[0] - f[1]) / (sum(f) + 1e-6)
            p = [world.robot_positions.get(rid, np.zeros(3))
                 for rid in asg.robots]
            sync_err = float(np.linalg.norm(p[0] - p[1])) * 0.05
        if world.coupling_error_override is not None:
            coupling_err = world.coupling_error_override
        if world.sync_error_override is not None:
            sync_err = world.sync_error_override
        feasible = ((not stale)
                    and coupling_err <= self.coupling_thr
                    and sync_err <= self.sync_thr)
        return CollectiveEnvelope(
            local_margins=local_margins, force_limits=force_limits,
            coupling_feasible=coupling_err <= self.coupling_thr,
            coupling_error=float(coupling_err), sync_error=float(sync_err),
            stale=stale, feasible=feasible)


# ---------------- controller & simulation ----------------

@dataclass
class StepTrace:
    text: str
    n_slots: int
    n_assigned: int
    unassigned: List[str]
    makespan: float
    degraded: bool
    degrade_reason: str
    envelope: CollectiveEnvelope
    assignments: List[Assignment]


class GeneralistGMCController:
    def __init__(self, robots: List[RobotProfile]):
        self.robots = {r.rid: r for r in robots}
        self.planner = GeneralistPlanner()
        self.grounder = AuctionGrounder(robots)
        self.envelope_builder = CollectiveEnvelopeBuilder()

    def step(self, text: str, world: CollectiveWorldModel,
             affect: Optional[Dict[str, float]] = None) -> StepTrace:
        graph = self.planner.parse(text)
        assignments, unassigned = self.grounder.ground(graph)
        env = self.envelope_builder.build(
            self.robots, assignments, world, affect)
        degraded, reason = False, ""
        if not env.feasible:
            degraded = True
            if env.stale:
                reason = "状态过期→各机器人回退本地安全保持"
            elif not env.coupling_feasible:
                reason = "力/位耦合超阈→降速并重协商负载"
            else:
                reason = "同步误差超阈→时序错开"
        makespan = self._makespan(graph, assignments, degraded)
        return StepTrace(
            text=text, n_slots=len(graph.slots),
            n_assigned=len(assignments), unassigned=unassigned,
            makespan=makespan, degraded=degraded, degrade_reason=reason,
            envelope=env, assignments=assignments)

    def _makespan(self, graph: TaskGraph, assignments: List[Assignment],
                  degraded: bool) -> float:
        if not assignments:
            return float("inf")
        finish: Dict[str, float] = {}
        robot_free = {rid: 0.0 for rid in self.robots}
        asg_by_slot = {a.slot_id: a for a in assignments}
        by_id = graph.by_id()
        for sid in [s.sid for s in graph.slots]:
            if sid not in asg_by_slot:
                continue
            slot = by_id[sid]
            start = max([finish.get(d, 0.0) for d in slot.deps] or [0.0])
            dur = slot.duration * (1.8 if degraded else 1.0)
            end = max([start, max(robot_free[r] for r in asg_by_slot[sid].robots)]) + dur
            finish[sid] = end
            for r in asg_by_slot[sid].robots:
                robot_free[r] = end
        return float(max(finish.values()))


# ---------------- scenario runner ----------------

def make_fleet() -> List[RobotProfile]:
    return [
        RobotProfile("r1", "mobile_manipulator_7dof", 7,
                     {"pick", "place", "collaborative_carry", "handover",
                      "navigate"},
                     payload=4.0, max_speed=1.2, safety_margin=0.20,
                     force_limit=18.0, comm_range=8.0,
                     pos=np.array([0.0, 0.0, 0.0])),
        RobotProfile("r2", "dual_arm_torso_14dof", 14,
                     {"pick", "place", "collaborative_carry", "handover"},
                     payload=5.0, max_speed=1.0, safety_margin=0.22,
                     force_limit=22.0, comm_range=8.0,
                     pos=np.array([0.4, 0.0, 0.0])),
        RobotProfile("r3", "humanoid_20dof", 20,
                     {"pick", "place", "handover", "navigate"},
                     payload=2.0, max_speed=1.4, safety_margin=0.18,
                     force_limit=14.0, comm_range=6.0,
                     pos=np.array([0.8, 0.2, 0.0])),
    ]


def run_scenarios():
    print("=== LLM-EMBC-GMC 演示 ===")
    fleet = make_fleet()
    rows = []

    cases = [
        ("整理房间：把杯子、书和工具放回架子上", 0.0, False, {}, None, None),
        ("双臂协同搬运长条形物体", 0.1, False, {"urgency": 0.7}, None, None),
        ("把盒子交接给另一台机器人再放到桌上", 0.8, True, {}, None, None),
        ("双臂协同搬运长条形物体", 0.05, False, {}, 0.45, 0.08),
    ]
    for text, age, drop, affect, c_ovr, s_ovr in cases:
        ctrl = GeneralistGMCController(fleet)
        comm_ok = {r.rid: (not drop or r.rid == "r1") for r in fleet}
        world = CollectiveWorldModel(
            object_poses={"cup": np.array([0.5, 0.1, 0.3]),
                          "long_bar": np.array([0.6, 0.0, 0.4])},
            robot_positions={r.rid: r.pos.copy() for r in fleet},
            state_age={r.rid: age for r in fleet},
            comm_ok=comm_ok,
            coupling_error_override=c_ovr,
            sync_error_override=s_ovr,
        )
        tr = ctrl.step(text, world, affect)
        assign_str = "; ".join(f"{a.slot_id}->{','.join(a.robots)}"
                               for a in tr.assignments)
        rows.append((text, tr.n_slots, tr.n_assigned, tr.makespan,
                     tr.degraded, tr.degrade_reason,
                     round(tr.envelope.coupling_error, 3),
                     round(tr.envelope.sync_error, 3), assign_str))
        print(f"\n指令: {text}")
        print(f"  槽位 {tr.n_slots} / 已分配 {tr.n_assigned} / "
              f"未分配 {tr.unassigned}")
        print(f"  分配: {assign_str}")
        print(f"  包络: feasible={tr.envelope.feasible}, "
              f"stale={tr.envelope.stale}, "
              f"coupling={tr.envelope.coupling_error:.3f}, "
              f"sync={tr.envelope.sync_error:.3f}")
        print(f"  降级: {tr.degraded} {tr.degrade_reason}")
        print(f"  预计 makespan: {tr.makespan:.2f}s")
    return rows


if __name__ == "__main__":
    run_scenarios()
