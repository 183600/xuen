#!/usr/bin/env python3
"""GapSM-EMBC: gap-aware self-repairing state machine for chunk-level control.

Round 3 prototype. Extends round 2 (ACMS-IG-EMBC) by replacing the fixed
offline event DFA with a partially-observable guarded state machine that:
  1. learns transition guards online from observations,
  2. quantifies three kinds of "research gaps" on transitions
     (structural / coverage / calibration),
  3. repairs the machine (add missing edges, recalibrate guards),
  4. shields unsafe transitions using safety invariants over belief states,
  5. selects active probes by expected gap reduction per unit cost.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Set, Tuple
import math


# ==================== 1. Guard & Transition ====================

@dataclass
class Guard:
    """Learnable transition guard g_e(o) = sigmoid(w·o + b)."""
    name: str
    weights: Dict[str, float] = field(default_factory=dict)
    bias: float = 0.0
    lr: float = 0.03

    def predict(self, obs: Dict[str, float]) -> float:
        z = self.bias + sum(w * obs.get(f, 0.0) for f, w in self.weights.items())
        z = max(-30.0, min(30.0, z))
        return 1.0 / (1.0 + math.exp(-z))

    def update(self, obs: Dict[str, float], success: bool) -> None:
        p = self.predict(obs)
        grad = (1.0 if success else 0.0) - p
        self.bias += self.lr * grad
        for f, v in obs.items():
            self.weights[f] = self.weights.get(f, 0.0) + self.lr * grad * v


@dataclass
class Transition:
    src: str
    event: str
    dst: str
    guard: Guard
    structural: bool = True     # True if present in the rule-derived machine
    support: int = 0
    failures: int = 0
    data: List[Tuple[Dict[str, float], bool]] = field(default_factory=list)

    def calibration_gap(self) -> float:
        """|mean predicted guard probability - smoothed empirical success|."""
        if len(self.data) < 2:
            return 0.0
        preds = [self.guard.predict(o) for o, _ in self.data]
        s = sum(1 for _, y in self.data if y)
        emp = (s + 1.0) / (len(self.data) + 2.0)
        return abs(sum(preds) / len(preds) - emp)

    def recalibrate(self) -> Optional[str]:
        """Monotone bias calibration so mean predicted prob matches empirical."""
        if len(self.data) < 2:
            return None
        s = sum(1 for _, y in self.data if y)
        emp = (s + 1.0) / (len(self.data) + 2.0)
        before = self.guard.predict(self.data[0][0])
        if abs(self.calibration_gap()) <= 0.08:
            return None
        orig = self.guard.bias

        def mean_pred(delta: float) -> float:
            self.guard.bias = orig + delta
            return sum(self.guard.predict(o) for o, _ in self.data) / len(self.data)

        lo, hi = -3.0, 3.0
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            if mean_pred(mid) > emp:
                hi = mid
            else:
                lo = mid
        self.guard.bias = orig + 0.5 * (lo + hi)
        return (f"recalibrate {self.src}--{self.event}-->{self.dst}: "
                f"bias {orig:.2f}->{self.guard.bias:.2f} "
                f"(p0 {before:.2f}, target {emp:.2f})")


# ==================== 2. Gap report ====================

@dataclass
class GapRecord:
    kind: str                 # structural / coverage / calibration
    edge: str
    raw_gap: float            # in [0, 1]
    priority: float           # weighted contribution
    detail: str
    transition: Optional[Transition] = None


# ==================== 3. Belief state machine ====================

class BeliefStateMachine:
    def __init__(self, states: Set[str], start: str, accepting: Set[str],
                 transitions: List[Transition]):
        self.states = set(states)
        self.start = start
        self.accepting = set(accepting)
        self.transitions: Dict[Tuple[str, str], Transition] = {
            (t.src, t.event): t for t in transitions
        }
        self.unknown_edges: Dict[Tuple[str, str], int] = defaultdict(int)

    def add_transition(self, tr: Transition) -> None:
        self.transitions[(tr.src, tr.event)] = tr
        self.states.add(tr.src)
        self.states.add(tr.dst)

    def observe(self, q: str, event: str, obs: Dict[str, float],
                success: bool) -> Optional[Transition]:
        tr = self.transitions.get((q, event))
        if tr is None:
            self.unknown_edges[(q, event)] += 1
            return None
        tr.guard.update(obs, success)
        tr.support += 1
        if not success:
            tr.failures += 1
        tr.data.append((dict(obs), bool(success)))
        return tr

    def predict_belief(self, belief: Dict[str, float], event: str,
                       obs: Dict[str, float]) -> Dict[str, float]:
        nxt: Dict[str, float] = defaultdict(float)
        for q, b in belief.items():
            if b <= 0.0:
                continue
            tr = self.transitions.get((q, event))
            if tr is None:
                continue
            nxt[tr.dst] += b * tr.guard.predict(obs)
        total = sum(nxt.values())
        if total <= 1e-9:
            return dict(belief)
        return {q: v / total for q, v in nxt.items()}

    def update_belief(self, belief: Dict[str, float], event: str,
                      obs: Dict[str, float]) -> Dict[str, float]:
        return self.predict_belief(belief, event, obs)

    def gap_report(self, alpha: float = 0.40, beta: float = 0.30,
                   gamma: float = 0.30, min_detail_gap: float = 0.08
                   ) -> List[GapRecord]:
        recs: List[GapRecord] = []
        # structural: empirical edges absent from the rule-derived machine
        for (q, ev), count in sorted(self.unknown_edges.items()):
            if count <= 0:
                continue
            recs.append(GapRecord(
                kind="structural",
                edge=f"{q} --{ev}--> ?",
                raw_gap=1.0,
                priority=alpha,
                detail=f"unmatched empirical edge count={count}",
            ))
        # coverage / calibration on nominal edges
        for tr in self.transitions.values():
            cov = 1.0 / (1.0 + tr.support)
            cal = min(1.0, tr.calibration_gap())
            if cov >= min_detail_gap:
                recs.append(GapRecord(
                    kind="coverage",
                    edge=f"{tr.src} --{tr.event}--> {tr.dst}",
                    raw_gap=cov,
                    priority=beta * cov,
                    detail=f"support={tr.support}",
                    transition=tr,
                ))
            if cal >= min_detail_gap:
                recs.append(GapRecord(
                    kind="calibration",
                    edge=f"{tr.src} --{tr.event}--> {tr.dst}",
                    raw_gap=cal,
                    priority=gamma * cal,
                    detail=(f"mean_pred vs empirical diff={cal:.3f}, "
                            f"support={tr.support}"),
                    transition=tr,
                ))
        recs.sort(key=lambda r: r.priority, reverse=True)
        return recs

    def repair(self, min_unknown_support: int = 2) -> List[str]:
        actions: List[str] = []
        for (q, ev), count in sorted(self.unknown_edges.items()):
            if count >= min_unknown_support and (q, ev) not in self.transitions:
                dst = f"{q}__{ev}"
                tr = Transition(q, ev, dst, Guard(f"guard_{q}_{ev}"),
                                structural=False, support=count)
                self.add_transition(tr)
                actions.append(
                    f"add_edge {q}--{ev}-->{dst} (support={count})")
        self.unknown_edges.clear()
        for tr in list(self.transitions.values()):
            msg = tr.recalibrate()
            if msg:
                actions.append(msg)
        return actions


# ==================== 4. Safety invariant & shield ====================

@dataclass
class SafetyInvariant:
    name: str
    forbidden_states: Set[str]
    min_prob: float = 0.15

    def violated(self, belief: Dict[str, float]) -> bool:
        mass = sum(belief.get(q, 0.0) for q in self.forbidden_states)
        return mass >= self.min_prob


class SafetyShield:
    def __init__(self, invariants: List[SafetyInvariant]):
        self.invariants = invariants

    def check(self, machine: BeliefStateMachine,
              belief: Dict[str, float], event: str,
              obs: Dict[str, float]) -> Tuple[bool, Optional[str]]:
        nxt = machine.predict_belief(belief, event, obs)
        for inv in self.invariants:
            if inv.violated(nxt):
                return False, inv.name
        return True, None


# ==================== 5. Affect & gap-driven controller ====================

@dataclass
class Affect:
    label: str = "calm"
    confidence: float = 0.8

    @property
    def probe_threshold(self) -> float:
        return {"calm": 0.25, "anxious": 0.15,
                "excited": 0.20, "fatigued": 0.30}[self.label]


KIND_COST = {"structural": 0.6, "coverage": 1.0, "calibration": 0.4}


def select_probe(gaps: List[GapRecord],
                 cost: Dict[str, float] = KIND_COST
                 ) -> Tuple[Optional[GapRecord], float]:
    best, best_ratio = None, -1.0
    for r in gaps:
        ratio = r.priority / cost.get(r.kind, 1.0)
        if ratio > best_ratio:
            best, best_ratio = r, ratio
    return best, best_ratio


class GapSMController:
    def __init__(self, machine: BeliefStateMachine, shield: SafetyShield,
                 affect: Optional[Affect] = None):
        self.machine = machine
        self.shield = shield
        self.affect = affect or Affect()
        self.belief: Dict[str, float] = {machine.start: 1.0}

    def decide(self, event: str, obs: Dict[str, float]) -> Dict[str, Any]:
        ok, inv = self.shield.check(self.machine, self.belief, event, obs)
        if not ok:
            return {"action": "ASK", "target": inv,
                    "reason": "shield blocked invariant-violating transition"}
        gaps = self.machine.gap_report()
        top = gaps[0] if gaps else None
        probe, ratio = select_probe(gaps)
        if top is not None and top.priority >= self.affect.probe_threshold:
            kind = "ASK" if top.kind == "structural" else "PROBE"
            return {"action": kind, "target": top.edge,
                    "reason": f"{top.kind} gap (priority={top.priority:.2f}); "
                              f"best EIG/cost={probe.edge if probe else None} "
                              f"ratio={ratio:.2f}"}
        return {"action": "EXECUTE", "target": event,
                "reason": "no dominant gap; shield passed"}


# ==================== 6. Demo ====================

def build_nominal_machine() -> BeliefStateMachine:
    def g(name: str, w: Dict[str, float], b: float) -> Guard:
        return Guard(name=name, weights=w, bias=b)

    transitions = [
        Transition("start", "reach_target", "reached",
                   g("reach", {"target_in_reach": 1.5}, -0.5)),
        Transition("reached", "grasp_success", "grasped",
                   g("grasp", {"force_ok": 1.5, "slip": -1.0}, 1.0)),
        Transition("grasped", "carry_complete", "carried",
                   g("carry", {"at_goal": 1.5}, -0.5)),
        Transition("carried", "place_ok", "placed",
                   g("place", {"pose_ok": 1.5}, -0.5)),
        Transition("placed", "handoff_complete", "handed",
                   g("handoff", {"handoff_signal": 1.5}, -0.5)),
        Transition("handed", "release_ok", "done",
                   g("release", {"release_ok": 1.5}, -0.5)),
        # structurally allowed shortcut, but forbidden by safety invariant
        Transition("carried", "release_early", "drop",
                   g("release_early", {"release_ok": 2.0}, 1.5)),
    ]
    states = {"start", "reached", "grasped", "carried",
              "placed", "handed", "done", "drop"}
    return BeliefStateMachine(states, "start", {"done"}, transitions)


def feed_demo_traces(m: BeliefStateMachine) -> None:
    for _ in range(4):
        m.observe("start", "reach_target", {"target_in_reach": 1.0}, True)
    for success, slip in [(True, 0.0), (True, 0.0),
                          (False, 1.0), (False, 1.0)]:
        m.observe("reached", "grasp_success",
                  {"force_ok": 1.0, "slip": slip}, success)
    for _ in range(3):
        m.observe("grasped", "carry_complete", {"at_goal": 1.0}, True)
    m.observe("carried", "place_ok", {"pose_ok": 1.0}, True)
    # empirical edge not present in the rule-derived machine
    for _ in range(3):
        m.observe("reached", "regrasp", {"force_ok": 1.0, "slip": 0.0}, True)


def demo() -> None:
    print("=" * 74)
    print("[Demo 1] Build nominal guarded state machine + feed execution traces")
    m = build_nominal_machine()
    feed_demo_traces(m)
    print(f"  states={sorted(m.states)}")
    print(f"  nominal_edges={len(m.transitions)} "
          f"unknown_edges={dict(m.unknown_edges)}")
    print()

    print("=" * 74)
    print("[Demo 2] Gap report: structural / coverage / calibration")
    gaps = m.gap_report()
    for r in gaps[:9]:
        print(f"  [{r.kind:<11s}] {r.edge:<44s} "
              f"raw={r.raw_gap:.2f} prio={r.priority:.2f}  {r.detail}")
    probe, ratio = select_probe(gaps)
    print(f"  -> active-probe pick (max EIG/cost): "
          f"{probe.edge if probe else None} ratio={ratio:.2f}")
    print()

    print("=" * 74)
    print("[Demo 3] Repair: add missing edge + recalibrate overconfident guard")
    actions = m.repair(min_unknown_support=2)
    for a in actions:
        print(f"  repair action: {a}")
    gaps_after = m.gap_report()
    print(f"  remaining structural gaps: "
          f"{sum(1 for r in gaps_after if r.kind == 'structural')}")
    print(f"  remaining calibration gaps: "
          f"{sum(1 for r in gaps_after if r.kind == 'calibration')}")
    print("  top gaps after repair:")
    for r in gaps_after[:5]:
        print(f"    [{r.kind:<11s}] {r.edge:<44s} "
              f"raw={r.raw_gap:.2f} prio={r.priority:.2f}")
    probe2, ratio2 = select_probe(gaps_after)
    print(f"  -> active-probe pick after repair: "
          f"{probe2.edge if probe2 else None} ratio={ratio2:.2f}")
    print()

    print("=" * 74)
    print("[Demo 4] Belief update + safety shield + gap-driven decision")
    m2 = build_nominal_machine()
    feed_demo_traces(m2)
    inv = SafetyInvariant("no_drop_before_handoff", forbidden_states={"drop"},
                          min_prob=0.15)
    ctrl = GapSMController(m2, SafetyShield([inv]), Affect("anxious", 0.7))
    ctrl.belief = {"carried": 1.0}
    decision = ctrl.decide("release_early", {"release_ok": 1.0})
    print(f"  belief={ctrl.belief}")
    print(f"  candidate=release_early -> {decision}")
    # legal transition belief update
    nb = m2.update_belief(ctrl.belief, "place_ok", {"pose_ok": 1.0})
    print(f"  belief after place_ok = {nb}")
    print("=" * 74)


if __name__ == "__main__":
    demo()
