from __future__ import annotations

"""ABT-LD-EMBC: Agent-Behavior-Tree Latency/Deadline-aware Embodied Controller.

Inspiration: multi-agent systems + behavior trees.
Self-contained synthetic verification of:
  1. Behavior-tree tick semantics with reactive fallback / deadline & staleness guards.
  2. Typed blackboard + source-time watermark reordering of ROS-like events.
  3. Multi-agent contracts (planner / material / safety / interaction / critic / skill).
  4. BT compilation from the milestone automaton + recovery subtrees.
  5. Comparative grid vs flat automaton, static BT and single-agent baselines.
"""

from dataclasses import dataclass, field
from enum import Enum
import heapq
import math
import random
from collections import Counter
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np


# ============================================================================
# 1. Basic types: status, messages, blackboard, latency estimator
# ============================================================================

class Status(Enum):
    SUCCESS = "S"
    FAILURE = "F"
    RUNNING = "R"


@dataclass
class Msg:
    topic: str
    payload: Any
    t_src: float
    t_recv: float
    seq: int


class LatencyEstimator:
    """Sliding-window quantile estimator: q50 / q95 / max."""

    def __init__(self, window: int = 64, prior_max: float = 0.05):
        self.window = window
        self.samples: List[float] = []
        self.prior_max = prior_max

    def observe(self, d: float) -> None:
        self.samples.append(max(0.0, float(d)))
        if len(self.samples) > self.window:
            self.samples = self.samples[-self.window:]

    def estimate(self) -> Tuple[float, float, float]:
        if not self.samples:
            return 0.0, self.prior_max, self.prior_max
        arr = np.sort(np.asarray(self.samples))
        q50 = float(np.quantile(arr, 0.50))
        q95 = float(np.quantile(arr, 0.95))
        return q50, q95, float(arr[-1])


class Blackboard:
    """Typed shared memory with optional event-time watermark reordering."""

    def __init__(self, reorder: bool = True, delta: float = 0.0):
        self.reorder = reorder
        self.delta = delta
        self.L_max = 0.0
        self.now = 0.0
        self.heap: List[Tuple[float, int, Msg]] = []
        self.latest: Dict[str, Tuple[Any, float]] = {}
        self.processed: List[Msg] = []
        self.event_order: List[str] = []
        self.rejected_late = 0
        self.buffer_max = 0
        self.watermark = -1e18
        self._seq = 0

    def publish(self, m: Msg) -> None:
        if not self.reorder:
            self._deliver(m)
            return
        self._seq += 1
        heapq.heappush(self.heap, (m.t_src, self._seq, m))
        self.buffer_max = max(self.buffer_max, len(self.heap))

    def _deliver(self, m: Msg) -> None:
        self.processed.append(m)
        if m.topic == "state":
            self.latest["state"] = (m.payload, m.t_src)
        elif m.topic == "event":
            self.latest[f"event:{m.payload}"] = (m.payload, m.t_src)
            self.event_order.append(m.payload)

    def step(self, t: float, L_max: float) -> None:
        self.now = t
        self.L_max = L_max
        if not self.reorder:
            return
        self.watermark = t - (L_max + self.delta)
        while self.heap and self.heap[0][0] <= self.watermark:
            _, _, m = heapq.heappop(self.heap)
            if m.t_src < (self.processed[-1].t_src if self.processed else -1e18):
                self.rejected_late += 1
                continue
            self._deliver(m)

    def age(self, topic: str, t: float) -> float:
        if topic not in self.latest:
            return float("inf")
        return max(0.0, t - self.latest[topic][1])

    def obs_age(self, t: float) -> float:
        return self.age("state", t)

    def has_event(self, ev: str) -> bool:
        return f"event:{ev}" in self.latest


# ============================================================================
# 2. Behavior-tree nodes (reactive selectors, memory sequences, decorators)
# ============================================================================

class Node:
    def __init__(self, name: str = ""):
        self.name = name
        self.ticks = 0

    def tick(self, bb: Blackboard, t: float) -> Status:
        self.ticks += 1
        return self._tick(bb, t)

    def _tick(self, bb: Blackboard, t: float) -> Status:
        raise NotImplementedError

    def reset(self) -> None:
        pass


class Condition(Node):
    def __init__(self, pred: Callable[[Blackboard, float], bool], name: str = "cond"):
        super().__init__(name)
        self.pred = pred

    def _tick(self, bb: Blackboard, t: float) -> Status:
        return Status.SUCCESS if self.pred(bb, t) else Status.FAILURE


class Action(Node):
    def __init__(self, fn: Callable[[Blackboard, float], Status], name: str = "act"):
        super().__init__(name)
        self.fn = fn

    def _tick(self, bb: Blackboard, t: float) -> Status:
        return self.fn(bb, t)


class ReactiveSequence(Node):
    """Ticks children from first each tick: re-evaluates guards reactively."""

    def __init__(self, children: List[Node], name: str = "rseq"):
        super().__init__(name)
        self.children = children

    def _tick(self, bb: Blackboard, t: float) -> Status:
        for ch in self.children:
            s = ch.tick(bb, t)
            if s is not Status.SUCCESS:
                return s
        return Status.SUCCESS

    def reset(self) -> None:
        for ch in self.children:
            ch.reset()


class Sequence(Node):
    """Memory sequence: resumes a running child; resets to first on failure."""

    def __init__(self, children: List[Node], name: str = "seq"):
        super().__init__(name)
        self.children = children
        self.idx = 0

    def _tick(self, bb: Blackboard, t: float) -> Status:
        while self.idx < len(self.children):
            s = self.children[self.idx].tick(bb, t)
            if s is Status.RUNNING:
                return Status.RUNNING
            if s is Status.FAILURE:
                self.idx = 0
                return Status.FAILURE
            self.idx += 1
        self.idx = 0
        return Status.SUCCESS

    def reset(self) -> None:
        self.idx = 0
        for ch in self.children:
            ch.reset()


class ReactiveSelector(Node):
    """Highest-priority child that is not FAILURE wins; re-checks priority."""

    def __init__(self, children: List[Node], name: str = "rsel"):
        super().__init__(name)
        self.children = children

    def _tick(self, bb: Blackboard, t: float) -> Status:
        for ch in self.children:
            s = ch.tick(bb, t)
            if s is not Status.FAILURE:
                return s
        return Status.FAILURE

    def reset(self) -> None:
        for ch in self.children:
            ch.reset()


class Inverter(Node):
    def __init__(self, child: Node, name: str = "inv"):
        super().__init__(name)
        self.child = child

    def _tick(self, bb: Blackboard, t: float) -> Status:
        s = self.child.tick(bb, t)
        if s is Status.SUCCESS:
            return Status.FAILURE
        if s is Status.FAILURE:
            return Status.SUCCESS
        return s

    def reset(self) -> None:
        self.child.reset()


class Retry(Node):
    def __init__(self, child: Node, attempts: int = 2, name: str = "retry"):
        super().__init__(name)
        self.child = child
        self.attempts = attempts
        self.used = 0

    def _tick(self, bb: Blackboard, t: float) -> Status:
        s = self.child.tick(bb, t)
        if s is Status.SUCCESS:
            self.used = 0
            return s
        if s is Status.FAILURE:
            self.used += 1
            if self.used < self.attempts:
                self.child.reset()
                return Status.RUNNING
            self.used = 0
            return Status.FAILURE
        return Status.RUNNING

    def reset(self) -> None:
        self.used = 0
        self.child.reset()


class StaleGuard(Node):
    """Fails when observation age exceeds max(0.25, L_q95) + slack."""

    def __init__(self, child: Node, thresh_fn: Callable[[Blackboard, float], float],
                 name: str = "fresh"):
        super().__init__(name)
        self.child = child
        self.thresh_fn = thresh_fn

    def _tick(self, bb: Blackboard, t: float) -> Status:
        th = self.thresh_fn(bb, t)
        if bb.obs_age(t) > th:
            return Status.FAILURE
        return self.child.tick(bb, t)

    def reset(self) -> None:
        self.child.reset()


class DeadlineGuard(Node):
    def __init__(self, child: Node, budget_fn: Callable[[Blackboard, float], float],
                 spec_name: str, name: str = "deadline"):
        super().__init__(name)
        self.child = child
        self.budget_fn = budget_fn
        self.spec_name = spec_name

    def _tick(self, bb: Blackboard, t: float) -> Status:
        rec = bb.chunk_state[self.spec_name]
        if rec["attempt"] > 0 and not rec["passed"]:
            if t - rec["start_t"] > self.budget_fn(bb, t):
                if not rec["deadline_counted"]:
                    rec["deadline_counted"] = True
                    bb.metrics["deadline_miss"] += 1
                return Status.FAILURE
        return self.child.tick(bb, t)

    def reset(self) -> None:
        self.child.reset()


class Parallel(Node):
    def __init__(self, children: List[Node], name: str = "par"):
        super().__init__(name)
        self.children = children

    def _tick(self, bb: Blackboard, t: float) -> Status:
        statuses = [ch.tick(bb, t) for ch in self.children]
        if all(s is Status.SUCCESS for s in statuses):
            return Status.SUCCESS
        if any(s is Status.FAILURE for s in statuses):
            return Status.FAILURE
        return Status.RUNNING

    def reset(self) -> None:
        for ch in self.children:
            ch.reset()


# ============================================================================
# 3. Agents + material / affect logic
# ============================================================================

@dataclass
class Material:
    name: str
    kind: str
    energy: float
    risk: float
    fto: bool
    applies_to: set
    switch_cost: Dict[str, float] = field(default_factory=dict)

    def switch_cost_to(self, other: Optional["Material"]) -> float:
        if other is None:
            return 0.0
        return self.switch_cost.get(other.name, 0.5)


AFFECT_CFG = {
    "calm": {"margin": 0.05, "speed": 1.0, "ask_cost": 1.0},
    "anxious": {"margin": 0.18, "speed": 0.60, "ask_cost": 0.5},
    "excited": {"margin": 0.08, "speed": 1.1, "ask_cost": 0.5},
    "fatigued": {"margin": 0.12, "speed": 0.75, "ask_cost": 1.2},
}


def build_materials() -> Dict[str, Material]:
    return {
        "soft_gripper": Material("soft_gripper", "gripper", 0.4, 0.2, True,
                                 {"grasp", "handoff", "place", "any"},
                                 {"hard_gripper": 0.8, "magnetic_gripper": 0.6}),
        "hard_gripper": Material("hard_gripper", "gripper", 0.6, 0.4, True,
                                 {"grasp", "carry", "place", "any"},
                                 {"soft_gripper": 0.8, "magnetic_gripper": 0.5}),
        "magnetic_gripper": Material("magnetic_gripper", "gripper", 0.3, 0.3,
                                     False, {"carry", "place"}),
        "low_impedance": Material("low_impedance", "impedance", 0.3, 0.2, True,
                                  {"grasp", "handoff", "place", "any"}),
        "high_impedance": Material("high_impedance", "impedance", 0.5, 0.3, True,
                                   {"carry"}),
        "wheel": Material("wheel", "locomotion", 0.2, 0.1, True,
                          {"navigate", "carry"}),
    }


@dataclass
class ChunkSpec:
    name: str
    chunk_type: str
    milestone_event: str
    duration: float
    verify_key: str


def build_chunks() -> List[ChunkSpec]:
    return [
        ChunkSpec("approach_0", "approach", "reach_target", 0.30, "target_in_reach"),
        ChunkSpec("grasp_1", "grasp", "grasp_success", 0.42, "grip_force_ok"),
        ChunkSpec("carry_2", "carry", "carry_complete", 0.34, "object_at_goal"),
        ChunkSpec("place_3", "place", "place_ok", 0.38, "pose_and_force_ok"),
        ChunkSpec("handoff_4", "handoff", "handoff_complete", 0.36, "handoff_ok"),
        ChunkSpec("release_5", "place", "release_ok", 0.22, "release_ok"),
    ]


class Agent:
    name = "agent"
    role = "base"

    def __init__(self):
        self.log: List[str] = []


class PlannerAgent(Agent):
    name = "planner"
    role = "milestone automaton -> chunk plan"

    def __init__(self, chunks: List[ChunkSpec]):
        super().__init__()
        self.chunks = chunks

    def plan(self) -> List[ChunkSpec]:
        return list(self.chunks)


class MaterialAgent(Agent):
    name = "material"
    role = "FTO + latency-aware material selection"

    def __init__(self, lib: Dict[str, Material]):
        super().__init__()
        self.lib = lib
        self.last: Optional[Material] = None
        self.switches = 0

    def margin(self, m: Material, bb: Blackboard) -> float:
        st = bb.world
        base = 0.96
        pen = (0.10 * st.get("slope_deg", 5.0) / 30.0
               + 0.10 * st.get("roughness", 0.2)
               + 0.10 * m.risk
               + 0.04 * st.get("speed_norm", 0.4))
        return max(0.0, min(1.0, base - pen))

    def select(self, spec: ChunkSpec, bb: Blackboard, force_alt: bool = False
               ) -> Optional[Material]:
        cfg = bb.cfg
        _, q95, _ = bb.latency.estimate()
        L = q95
        affect = AFFECT_CFG[bb.affect] if cfg.use_affect else AFFECT_CFG["calm"]
        u_pred = min(1.0, 2.5 * L + 0.5 * L * L)
        req = 0.30 + affect["margin"] + 0.15 * u_pred
        pool = [m for m in self.lib.values()
                if (m.fto or not cfg.use_fto)
                and (spec.chunk_type in m.applies_to or "any" in m.applies_to)]
        if not pool:
            pool = list(self.lib.values())
        cands = []
        for m in pool:
            if not spec.chunk_type in m.applies_to and "any" not in m.applies_to:
                continue
            marg = self.margin(m, bb)
            if marg < req:
                continue
            sw = m.switch_cost_to(self.last)
            # Switching cost is inflated by latency and must fit remaining budget.
            latency_switch = sw * (1.0 + L)
            energy = m.energy * (1.0 + 0.2 * L)
            cost = energy + 2.0 * m.risk * (1.0 - marg) + 0.5 * latency_switch
            if force_alt and self.last is not None and m.name == self.last.name:
                cost += 2.0
            cands.append((cost, m))
        if not cands:
            return None
        cands.sort(key=lambda x: x[0])
        chosen = cands[0][1]
        if self.last is not None and chosen.name != self.last.name:
            self.switches += 1
            self.log.append(f"switch {self.last.name}->{chosen.name}")
        self.last = chosen
        return chosen

    def reset(self) -> None:
        self.last = None


class SafetyAgent(Agent):
    name = "safety"
    role = "stale/deadline/FTO veto + watchdog"

    def __init__(self):
        super().__init__()
        self.vetoes = 0

    def veto(self, bb: Blackboard, t: float, material: Optional[Material]) -> bool:
        if bb.cfg.use_fto and material is not None and not material.fto:
            self.vetoes += 1
            return True
        if material is None:
            self.vetoes += 1
            return True
        if bb.cfg.use_stale_guard and bb.obs_age(t) > bb.cfg.stale_thresh(bb, t):
            self.vetoes += 1
            return True
        return False


class InteractionAgent(Agent):
    name = "interaction"
    role = "ASK/ACT feasibility under deadline"

    def __init__(self, human_rtt: float = 0.8):
        super().__init__()
        self.human_rtt = human_rtt
        self.asks = 0

    def decide(self, bb: Blackboard, t: float, spec: ChunkSpec) -> str:
        _, q95, _ = bb.latency.estimate()
        budget = bb.cfg.deadline_for(bb, t, spec) - (t - bb.ctx["current_rec"]["start_t"])
        if q95 + self.human_rtt + q95 <= budget:
            self.asks += 1
            return "ASK"
        if bb.obs_age(t) > bb.cfg.stale_thresh(bb, t):
            return "WAIT"
        return "ACT"


class InteractionNode(Node):
    """Leaf agent node: records interaction decision without blocking execution."""

    def __init__(self, agents: Dict[str, Agent]):
        super().__init__("interaction_agent")
        self.inter = agents["interaction"]

    def _tick(self, bb: Blackboard, t: float) -> Status:
        rec = bb.ctx.get("current_rec")
        if rec is not None:
            bb.ctx["last_interaction"] = self.inter.decide(bb, t, rec["spec"])
        return Status.SUCCESS


class CriticAgent(Agent):
    name = "critic"
    role = "verify predicates + recovery trace"

    def verify(self, bb: Blackboard, spec: ChunkSpec) -> bool:
        return bool(bb.world.get(spec.verify_key, False))


# ============================================================================
# 4. BT leaf nodes for chunk execution / recovery / hold
# ============================================================================

class ExecuteChunkNode(Node):
    def __init__(self, spec: ChunkSpec, agents: Dict[str, Agent]):
        super().__init__(f"exec[{spec.name}]")
        self.spec = spec
        self.agents = agents
        self.progress = 0.0
        self.started = False

    def reset(self) -> None:
        self.progress = 0.0
        self.started = False

    def _tick(self, bb: Blackboard, t: float) -> Status:
        cfg = bb.cfg
        spec = self.spec
        rec = bb.chunk_state[spec.name]
        bb.ctx["current_rec"] = rec
        if rec["passed"]:
            return Status.SUCCESS
        if not self.started:
            force_alt = bb.ctx.get("force_alt") == spec.name
            mat = self.agents["material"].select(spec, bb, force_alt=force_alt)
            if self.agents["safety"].veto(bb, t, mat):
                return Status.FAILURE
            rec["material"] = mat
            rec["attempt"] += 1
            rec["start_t"] = t
            rec["deadline_counted"] = False
            self.started = True
            self.progress = 0.0
            bb.metrics["attempts"] += 1
            # Interaction agent may ask only if round-trip fits the block deadline.
            bb.ctx["last_interaction"] = self.agents["interaction"].decide(bb, t, spec)
        # Hard latency guard: do not execute on stale observations.
        stale = bb.obs_age(t) > cfg.stale_thresh(bb, t)
        if cfg.use_stale_guard and stale:
            return Status.FAILURE
        if not cfg.use_stale_guard and stale:
            bb.metrics["stale_violations"] += 1
        # Deadline bookkeeping / guard.
        elapsed = t - rec["start_t"]
        budget = cfg.deadline_for(bb, t, spec)
        if elapsed > budget and not rec["deadline_counted"]:
            rec["deadline_counted"] = True
            bb.metrics["deadline_miss"] += 1
            if cfg.use_deadline_guard:
                return Status.FAILURE
        # Physical progress at affect-modulated speed.
        speed = AFFECT_CFG[bb.affect]["speed"] if cfg.use_affect else 1.0
        self.progress += bb.dt * speed
        if self.progress < spec.duration:
            return Status.RUNNING
        # Completion: injected failure consumes this attempt.
        if bb.env.fail_on_attempt(spec, rec["attempt"]):
            bb.metrics["injected_failures"] += 1
            return Status.FAILURE
        # World predicate must hold.
        if not self.agents["critic"].verify(bb, spec):
            return Status.FAILURE
        # Publish milestone event once, then require watermark-released event.
        if not rec["event_published"]:
            rec["event_published"] = True
            bb.env.schedule("event", spec.milestone_event, t)
        if cfg.use_watermark:
            if not bb.has_event(spec.milestone_event):
                return Status.RUNNING
        rec["passed"] = True
        bb.metrics["chunks_passed"] += 1
        return Status.SUCCESS


class HoldNode(Node):
    def __init__(self, agents: Dict[str, Agent]):
        super().__init__("hold")
        self.safety = agents["safety"]

    def _tick(self, bb: Blackboard, t: float) -> Status:
        bb.metrics["hold_ticks"] += 1
        return Status.RUNNING


class SwapMaterialNode(Node):
    def __init__(self, spec: ChunkSpec, agents: Dict[str, Agent]):
        super().__init__(f"swap[{spec.name}]")
        self.spec = spec
        self.agents = agents

    def _tick(self, bb: Blackboard, t: float) -> Status:
        bb.ctx["force_alt"] = self.spec.name
        rec = bb.chunk_state[self.spec.name]
        if rec.get("material") is not None:
            self.agents["material"].last = rec["material"]
        rec["event_published"] = False
        return Status.SUCCESS


class PassedCondition(Node):
    def __init__(self, spec: ChunkSpec):
        super().__init__(f"passed[{spec.name}]")
        self.spec = spec

    def _tick(self, bb: Blackboard, t: float) -> Status:
        return (Status.SUCCESS if bb.chunk_state[self.spec.name]["passed"]
                else Status.FAILURE)


# ============================================================================
# 5. Compiler: milestone automaton -> behavior tree with recovery subtrees
# ============================================================================

@dataclass
class ControllerConfig:
    use_watermark: bool = True
    use_stale_guard: bool = True
    use_deadline_guard: bool = True
    use_recovery: bool = True
    use_fto: bool = True
    use_affect: bool = True
    use_agents: bool = True
    stale_base: float = 0.25
    deadline_slack: float = 0.45

    def stale_thresh(self, bb: Blackboard, t: float) -> float:
        _, q95, _ = bb.latency.estimate()
        if self.use_watermark:
            return max(self.stale_base, q95 + 0.15, bb.L_max + 0.10)
        return self.stale_base

    def deadline_for(self, bb: Blackboard, t: float, spec: ChunkSpec) -> float:
        _, q95, _ = bb.latency.estimate()
        L = max(q95, bb.L_max) if self.use_watermark else q95
        speed = AFFECT_CFG[bb.affect]["speed"] if self.use_affect else 1.0
        return spec.duration / speed + 2.0 * L + self.deadline_slack


def compile_chunk_subtree(spec: ChunkSpec, agents: Dict[str, Agent],
                          cfg: ControllerConfig) -> Node:
    main_guard: Node = ExecuteChunkNode(spec, agents)
    if cfg.use_deadline_guard:
        main_guard = DeadlineGuard(
            main_guard, lambda bb, t: cfg.deadline_for(bb, t, spec),
            spec_name=spec.name, name=f"dl[{spec.name}]")
    if cfg.use_stale_guard:
        main_guard = StaleGuard(
            main_guard, lambda bb, t: cfg.stale_thresh(bb, t),
            name=f"fresh[{spec.name}]")
    if cfg.use_recovery:
        recovery_exec = ExecuteChunkNode(spec, agents)
        recovery = Sequence([
            Action(lambda bb, t: Status.SUCCESS, "fresh_check_attach"),
            SwapMaterialNode(spec, agents),
            Retry(recovery_exec, attempts=2, name=f"retry[{spec.name}]"),
        ], name=f"recovery[{spec.name}]")
        return ReactiveSelector([
            ReactiveSequence([PassedCondition(spec)], name=f"skip[{spec.name}]"),
            main_guard,
            recovery,
            HoldNode(agents),
        ], name=f"subtree[{spec.name}]")
    return ReactiveSelector([
        PassedCondition(spec),
        main_guard,
    ], name=f"static_subtree[{spec.name}]")


def compile_task_tree(chunks: List[ChunkSpec], agents: Dict[str, Agent],
                      cfg: ControllerConfig) -> Node:
    task = Sequence([compile_chunk_subtree(c, agents, cfg) for c in chunks],
                    name="task_sequence")
    if cfg.use_stale_guard:
        stale_hold = ReactiveSequence([
            Condition(lambda bb, t: bb.obs_age(t) > cfg.stale_thresh(bb, t),
                      name="is_stale"),
            HoldNode(agents),
        ], name="stale_hold_branch")
    else:
        stale_hold = Condition(lambda bb, t: False, name="no_hold")
    root = ReactiveSelector([
        stale_hold,
        ReactiveSequence([
            InteractionNode(agents),
            task,
        ], name="main_with_interaction"),
        HoldNode(agents),
    ], name="root")
    return root


# ============================================================================
# 6. Latency profiles + synthetic environment
# ============================================================================

@dataclass
class LatencyProfile:
    name: str
    q50: float
    q95: float
    jitter: float
    skew: float = 0.0
    ooo_prob: float = 0.0
    loss_prob: float = 0.0

    def sample(self, rng: random.Random) -> float:
        # Bounded symmetric-beta distribution in [q50-? , q95].
        lo = max(0.0, self.q50 - self.jitter)
        hi = max(lo, self.q95)
        x = rng.betavariate(1.6, 2.6)
        return lo + (hi - lo) * x

    def oracle_bound(self) -> float:
        return self.q95 + 2.0 * abs(self.skew) + 1e-3


PROFILES = {
    "LAN": LatencyProfile("LAN", 0.005, 0.020, 0.002),
    "WiFi": LatencyProfile("WiFi", 0.040, 0.120, 0.025),
    "Congested": LatencyProfile("Congested", 0.150, 0.800, 0.150),
    "Skew": LatencyProfile("Skew", 0.150, 0.800, 0.150, skew=0.020),
}


class Env:
    def __init__(self, profile: LatencyProfile, seed: int,
                 fail_schedule: Optional[Dict[str, int]] = None,
                 stale_windows: Optional[List[Tuple[float, float]]] = None,
                 stale_extra: float = 0.65):
        self.profile = profile
        self.rng = random.Random(seed)
        self.heap: List[Tuple[float, int, Msg]] = []
        self.seq = 0
        self.fail_schedule = dict(fail_schedule or {})
        self.fail_attempts: Counter = Counter()
        self.stale_windows = stale_windows or []
        self.stale_extra = stale_extra
        self.obs_timer = 0.0
        self.world_pos = 0.0

    def schedule(self, topic: str, payload: Any, t_src: float,
                 delay: Optional[float] = None) -> None:
        if delay is None:
            delay = self.profile.sample(self.rng)
        delay = max(0.0, delay)
        t_recv = t_src + delay
        self.seq += 1
        heapq.heappush(self.heap, (t_recv, self.seq,
                                   Msg(topic, payload, t_src, t_recv, self.seq)))

    def publish_sensors(self, t: float) -> None:
        if t + 1e-12 >= self.obs_timer:
            src = t
            self.obs_timer += 0.05
            extra = 0.0
            for a, b in self.stale_windows:
                if a <= src <= b:
                    extra = self.stale_extra
                    break
            self.schedule("state", {"pos": self.world_pos, "t": src}, src,
                          delay=self.profile.sample(self.rng) + extra)

    def deliver(self, bb: Blackboard, t: float) -> None:
        while self.heap and self.heap[0][0] <= t + 1e-12:
            _, _, m = heapq.heappop(self.heap)
            if m.topic == "state":
                # Latency estimator observes measured transport delay.
                bb.latency.observe(m.t_recv - m.t_src)
            bb.publish(m)

    def fail_on_attempt(self, spec: ChunkSpec, attempt: int) -> bool:
        self.fail_attempts[spec.name] += 1
        return self.fail_attempts[spec.name] <= self.fail_schedule.get(spec.name, 0)


def init_world() -> Dict[str, Any]:
    return {
        "target_in_reach": True,
        "grip_force_ok": True,
        "object_at_goal": True,
        "pose_and_force_ok": True,
        "handoff_ok": True,
        "release_ok": True,
        "slope_deg": 5.0,
        "roughness": 0.2,
        "speed_norm": 0.4,
        "battery": 0.9,
    }


# ============================================================================
# 7. Episode runners: ABT vs baselines
# ============================================================================

@dataclass
class Scheme:
    name: str
    use_watermark: bool
    use_stale_guard: bool
    use_deadline_guard: bool
    use_recovery: bool
    use_fto: bool = True
    use_affect: bool = True
    use_agents: bool = True


SCHEMES = {
    "B1_FlatAutomaton": Scheme("B1_FlatAutomaton", False, False, False, False),
    "B2_StaticBT": Scheme("B2_StaticBT", False, False, False, True,
                          use_agents=False),
    "B3_WatermarkBT": Scheme("B3_WatermarkBT", True, False, False, True,
                             use_agents=False),
    "B4_ABT_LD_EMBC": Scheme("B4_ABT_LD_EMBC", True, True, True, True),
}


def make_agents() -> Dict[str, Agent]:
    mats = build_materials()
    return {
        "planner": PlannerAgent(build_chunks()),
        "material": MaterialAgent(mats),
        "safety": SafetyAgent(),
        "interaction": InteractionAgent(),
        "critic": CriticAgent(),
    }


def make_bb(cfg: ControllerConfig, profile: LatencyProfile, affect: str,
            seed: int, fail_schedule: Optional[Dict[str, int]] = None,
            stale_windows: Optional[List[Tuple[float, float]]] = None
            ) -> Tuple[Blackboard, Env, Dict[str, Agent]]:
    bb = Blackboard(reorder=cfg.use_watermark)
    bb.cfg = cfg
    bb.affect = affect
    bb.dt = 0.02
    bb.metrics = {
        "attempts": 0, "chunks_passed": 0, "injected_failures": 0,
        "deadline_miss": 0, "stale_violations": 0, "hold_ticks": 0,
    }
    bb.chunk_state = {
        c.name: {"passed": False, "attempt": 0, "material": None,
                 "start_t": 0.0, "event_published": False,
                 "deadline_counted": False, "spec": c}
        for c in build_chunks()
    }
    bb.ctx = {}
    bb.world = init_world()
    bb.env = Env(profile, seed, fail_schedule, stale_windows)
    bb.latency = LatencyEstimator(prior_max=profile.oracle_bound())
    agents = make_agents()
    return bb, bb.env, agents


def run_abt_episode(scheme: Scheme, profile_name: str, affect: str = "calm",
                    seed: int = 0, max_time: float = 14.0,
                    fail_schedule: Optional[Dict[str, int]] = None,
                    stale_windows: Optional[List[Tuple[float, float]]] = None
                    ) -> Dict[str, Any]:
    profile = PROFILES[profile_name]
    cfg = ControllerConfig(
        use_watermark=scheme.use_watermark,
        use_stale_guard=scheme.use_stale_guard,
        use_deadline_guard=scheme.use_deadline_guard,
        use_recovery=scheme.use_recovery,
        use_fto=scheme.use_fto, use_affect=scheme.use_affect,
        use_agents=scheme.use_agents,
    )
    bb, env, agents = make_bb(cfg, profile, affect, seed,
                              fail_schedule, stale_windows)
    chunks = build_chunks()
    tree = compile_task_tree(chunks, agents, cfg)
    dt = 0.02
    t = 0.0
    ticks = 0
    L_bound = profile.oracle_bound()
    while t <= max_time and ticks < int(max_time / dt):
        env.publish_sensors(t)
        env.deliver(bb, t)
        bb.step(t, L_bound)
        st = tree.tick(bb, t)
        ticks += 1
        if all(bb.chunk_state[c.name]["passed"] for c in chunks):
            break
        if st is Status.FAILURE:
            break
        t += dt
    passed = sum(1 for c in chunks if bb.chunk_state[c.name]["passed"])
    success = passed == len(chunks)
    return {
        "scheme": scheme.name, "profile": profile_name, "affect": affect,
        "seed": seed, "success": success, "passed": passed,
        "n_chunks": len(chunks), "time": round(t, 3), "ticks": ticks,
        "deadline_miss": bb.metrics["deadline_miss"],
        "stale_violations": bb.metrics["stale_violations"],
        "hold_ticks": bb.metrics["hold_ticks"],
        "attempts": bb.metrics["attempts"],
        "injected_failures": bb.metrics["injected_failures"],
        "material_switches": agents["material"].switches,
        "material": [bb.chunk_state[c.name]["material"].name
                     if bb.chunk_state[c.name]["material"] else None
                     for c in chunks],
    }


# ============================================================================
# 8. Event-boundary (watermark) benchmark
# ============================================================================

def event_boundary_benchmark(profile_name: str, n_events: int = 6,
                             seeds: int = 20) -> Dict[str, float]:
    profile = PROFILES[profile_name]
    event_names = ["reach_target", "grasp_success", "carry_complete",
                   "place_ok", "handoff_complete", "release_ok"]
    correct_watermark = 0
    correct_recv = 0
    total = 0
    latencies = []
    for seed in range(seeds):
        rng = random.Random(seed + 1000)
        t_srcs = [0.2 * (i + 1) for i in range(n_events)]
        msgs = []
        for i, name in enumerate(event_names):
            d = profile.sample(rng)
            latencies.append(d)
            msgs.append(Msg("event", name, t_srcs[i] + (profile.skew if i % 2 else 0.0),
                            t_srcs[i] + d, i + 1))
        # Receive-order baseline: sort by delivery time.
        recv_order = [m.payload for m in sorted(msgs, key=lambda m: m.t_recv)]
        correct_recv += sum(1 for a, b in zip(recv_order, event_names) if a == b)
        # Watermark reorder with q95 + 2*delta bound.
        bb = Blackboard(reorder=True, delta=profile.skew)
        L_bound = profile.oracle_bound()
        deliver_heap = sorted(msgs, key=lambda m: m.t_recv)
        idx = 0
        t = 0.0
        dt = 0.005
        while t < 12.0 and len(bb.event_order) < n_events:
            while idx < len(deliver_heap) and deliver_heap[idx].t_recv <= t + 1e-12:
                bb.publish(deliver_heap[idx])
                idx += 1
            bb.step(t, L_bound)
            t += dt
        correct_watermark += sum(1 for a, b in zip(bb.event_order, event_names)
                                 if a == b)
        total += n_events
    return {
        "profile": profile_name,
        "recv_boundary_acc": round(correct_recv / total, 4),
        "watermark_boundary_acc": round(correct_watermark / total, 4),
        "mean_latency": round(float(np.mean(latencies)), 4),
        "p95_latency": round(float(np.quantile(latencies, 0.95)), 4),
    }


# ============================================================================
# 9. Comparative experiment grid + demos
# ============================================================================

DEFAULT_FAIL = {"grasp_1": 1}
DEFAULT_STALE = [(0.9, 1.4), (2.2, 2.6)]


def run_grid(profiles: Optional[List[str]] = None,
             affects: Optional[List[str]] = None,
             seeds: int = 5) -> Dict[str, Any]:
    profiles = profiles or ["LAN", "WiFi", "Congested", "Skew"]
    affects = affects or ["calm", "anxious", "excited", "fatigued"]
    rows = {}
    for scheme_name, scheme in SCHEMES.items():
        for pname in profiles:
            for aff in affects:
                outs = [run_abt_episode(scheme, pname, aff, seed,
                                        fail_schedule=DEFAULT_FAIL,
                                        stale_windows=DEFAULT_STALE)
                        for seed in range(seeds)]
                rows[(scheme_name, pname, aff)] = {
                    "success_rate": round(float(np.mean([o["success"] for o in outs])), 3),
                    "avg_time": round(float(np.mean([o["time"] for o in outs])), 3),
                    "deadline_miss": round(float(np.mean([o["deadline_miss"] for o in outs])), 3),
                    "stale_violations": round(float(np.mean([o["stale_violations"] for o in outs])), 3),
                    "hold_ticks": round(float(np.mean([o["hold_ticks"] for o in outs])), 3),
                    "switches": round(float(np.mean([o["material_switches"] for o in outs])), 3),
                }
    return rows


def summarize_grid(rows: Dict[Any, Any]) -> None:
    print("\n[Grid] mean over latency x affect x seeds")
    print(f"{'scheme':<20s} {'succ':>6s} {'time':>7s} {'dl':>6s} {'stale':>7s} {'hold':>6s} {'switch':>7s}")
    for scheme_name in SCHEMES:
        vals = [v for (s, p, a), v in rows.items() if s == scheme_name]
        print(f"{scheme_name:<20s} "
              f"{np.mean([v['success_rate'] for v in vals]):6.3f} "
              f"{np.mean([v['avg_time'] for v in vals]):7.3f} "
              f"{np.mean([v['deadline_miss'] for v in vals]):6.3f} "
              f"{np.mean([v['stale_violations'] for v in vals]):7.3f} "
              f"{np.mean([v['hold_ticks'] for v in vals]):6.3f} "
              f"{np.mean([v['switches'] for v in vals]):7.3f}")


def demo() -> None:
    print("=" * 78)
    print("[Demo 1] Watermark event-boundary benchmark (6 out-of-order milestones)")
    for p in ["LAN", "WiFi", "Congested", "Skew"]:
        print(" ", event_boundary_benchmark(p, seeds=20))

    print("=" * 78)
    print("[Demo 2] BT reactive fallback: injected grasp failure + stale-observation blackout")
    for sname in ["B1_FlatAutomaton", "B2_StaticBT", "B3_WatermarkBT", "B4_ABT_LD_EMBC"]:
        out = run_abt_episode(SCHEMES[sname], "WiFi", "anxious", seed=0,
                              fail_schedule=DEFAULT_FAIL,
                              stale_windows=DEFAULT_STALE)
        print(f"  {sname:<18s} success={out['success']} passed={out['passed']}/6 "
              f"time={out['time']:.2f}s dl_miss={out['deadline_miss']} "
              f"stale_viol={out['stale_violations']} hold_ticks={out['hold_ticks']} "
              f"attempts={out['attempts']} switches={out['material_switches']}")

    print("=" * 78)
    print("[Demo 3] Material FTO + affect modulation (anxious vs excited)")
    for aff in ["calm", "anxious", "excited", "fatigued"]:
        out = run_abt_episode(SCHEMES["B4_ABT_LD_EMBC"], "Congested", aff, seed=0,
                              fail_schedule=DEFAULT_FAIL,
                              stale_windows=DEFAULT_STALE)
        print(f"  affect={aff:<9s} materials={out['material']} "
              f"switches={out['material_switches']} success={out['success']} "
              f"time={out['time']:.2f}s")

    print("=" * 78)
    print("[Demo 4] Full factor grid (4 latency x 4 affect x 5 seeds)")
    rows = run_grid(seeds=5)
    summarize_grid(rows)
    print("=" * 78)


if __name__ == "__main__":
    demo()
