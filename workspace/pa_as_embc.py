from __future__ import annotations

"""PA-AS-EMBC: Pain-point Analysis driven Adaptive Action-Space controller.

Inspiration: action space + pain-point analysis.
Implements:
  1. Composable action-space primitives with frame, dimension and latency sensitivity.
  2. Failure-trace -> pain-point attribution (root cause -> action-space edit).
  3. Context-conditioned adaptive action-space policy with safety gating + UCB.
  4. Synthetic benchmark: fixed Cartesian, fixed skill map vs. PA-AS.
"""

import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

CHUNK_TYPES = ["approach", "grasp", "carry", "place", "handoff", "navigate"]
AFFECTS = ["calm", "anxious", "excited", "fatigued"]
LATENCIES = ["LAN", "WiFi", "Congested", "Skew"]
LAT_LEVEL = {"LAN": 0.0, "WiFi": 0.05, "Congested": 0.25, "Skew": 0.35}


@dataclass(frozen=True)
class ActionPrimitive:
    name: str
    dim: int
    frame: str
    latency_sensitive: float
    applicable: Set[str]
    base_cost: float


PRIMITIVES: Dict[str, ActionPrimitive] = {
    "cartesian_vel": ActionPrimitive("cartesian_vel", 6, "cartesian", 1.0,
                                     {"approach", "carry", "place"}, 1.0),
    "joint_vel": ActionPrimitive("joint_vel", 7, "joint", 0.9,
                                 {"approach", "carry", "navigate"}, 1.2),
    "force_ctrl": ActionPrimitive("force_ctrl", 2, "contact", 0.4,
                                  {"grasp", "place", "handoff"}, 0.8),
    "admittance": ActionPrimitive("admittance", 3, "contact", 0.3,
                                  {"carry", "place", "handoff"}, 0.9),
    "macro_move": ActionPrimitive("macro_move", 1, "task_macro", 0.1,
                                  {"approach", "navigate", "carry"}, 0.6),
    "hold": ActionPrimitive("hold", 1, "brake", 0.0,
                            set(CHUNK_TYPES), 0.2),
}

# --- hidden ground-truth dynamics (used only by the simulator) ---
_AFFINITY = {
    "approach": {"cartesian_vel": 0.90, "joint_vel": 0.82, "macro_move": 0.88,
                 "admittance": 0.55, "force_ctrl": 0.35, "hold": 0.10},
    "grasp": {"force_ctrl": 0.94, "admittance": 0.86, "joint_vel": 0.55,
              "cartesian_vel": 0.48, "macro_move": 0.30, "hold": 0.10},
    "carry": {"admittance": 0.92, "cartesian_vel": 0.80, "joint_vel": 0.72,
              "macro_move": 0.80, "force_ctrl": 0.45, "hold": 0.12},
    "place": {"admittance": 0.90, "force_ctrl": 0.90, "cartesian_vel": 0.70,
              "joint_vel": 0.65, "macro_move": 0.50, "hold": 0.15},
    "handoff": {"admittance": 0.93, "force_ctrl": 0.84, "cartesian_vel": 0.55,
                "joint_vel": 0.50, "macro_move": 0.35, "hold": 0.12},
    "navigate": {"macro_move": 0.92, "cartesian_vel": 0.75, "joint_vel": 0.70,
                 "admittance": 0.45, "force_ctrl": 0.30, "hold": 0.08},
}


@dataclass
class PainPoint:
    failure_mode: str
    root_cause: str
    context: Tuple[str, str, str]
    primitive: str
    count: int
    severity: float
    safety_violations: int = 0

    @property
    def pain_score(self) -> float:
        return (self.count * self.severity
                + 2.0 * self.safety_violations) * (1.0 + 0.5 * self.safety_violations)


class PainPointAnalyzer:
    """Attribute each failure trace to a root cause and an action-space edit."""

    _ROOT_CAUSE = {
        "drift": "under_parameterized_contact",
        "timeout": "over_dimension",
        "force_excess": "missing_force_primitive",
        "unreachable": "missing_redundancy",
        "speed_violation": "missing_affect_gate",
        "safety": "unsafe_primitive",
        "stale": "missing_latency_gate",
    }
    # which action-space operator addresses which root cause
    _EDIT = {
        "under_parameterized_contact": ("ADD", "force_ctrl"),
        "over_dimension": ("RESHAPE", "macro_move"),
        "missing_force_primitive": ("ADD", "force_ctrl"),
        "missing_redundancy": ("ADD", "admittance"),
        "missing_affect_gate": ("GATE", "cartesian_vel"),
        "unsafe_primitive": ("GATE", "cartesian_vel"),
        "missing_latency_gate": ("REFRAME", "macro_move"),
    }

    def __init__(self) -> None:
        self.pains: Dict[Tuple, PainPoint] = {}

    def record(self, context: Tuple[str, str, str], primitive: str,
               reason: Optional[str], safety: bool = False) -> None:
        if reason is None and not safety:
            return
        fm = reason or "safety"
        rc = self._ROOT_CAUSE.get(fm, "unsafe_primitive")
        sev = 1.0 if fm in ("drift", "timeout", "unreachable") else 1.5
        key = (context, primitive, fm)
        pp = self.pains.get(key)
        if pp is None:
            pp = PainPoint(fm, rc, context, primitive, count=0, severity=sev)
            self.pains[key] = pp
        pp.count += 1
        if safety:
            pp.safety_violations += 1

    def ranked(self) -> List[PainPoint]:
        return sorted(self.pains.values(), key=lambda p: -p.pain_score)

    def propose_edits(self, min_score: float = 3.0) -> List[Tuple[str, str, str, str]]:
        edits = []
        for pp in self.ranked():
            if pp.pain_score < min_score:
                continue
            op, target = self._EDIT.get(pp.root_cause, ("GATE", pp.primitive))
            if op == "GATE":
                target = pp.primitive
            edits.append((op, target, pp.failure_mode, pp.primitive))
        return edits


class PAASController:
    """Pain-point driven adaptive action-space selector."""

    def __init__(self, seed: int = 0, gate_pain: float = 3.0,
                 exploration: float = 0.7) -> None:
        self.rng = random.Random(seed)
        self.analyzer = PainPointAnalyzer()
        self.gate_pain = gate_pain
        self.exploration = exploration
        self.stats: Dict[Tuple, List[float]] = {}  # (ctx, prim) -> [n, succ, safe, utility]
        self.gated: Set[Tuple] = set()             # (ctx, prim)
        self.edits: List[Tuple[str, str, str, str]] = []

    def _prior(self, ctx: Tuple[str, str, str], prim: ActionPrimitive) -> float:
        chunk, affect, latency = ctx
        p = 0.50 if chunk in prim.applicable else 0.15
        p -= 0.05 * prim.latency_sensitive * (LAT_LEVEL[latency] / 0.35)
        if affect == "anxious" and prim.frame == "cartesian":
            p -= 0.10
        if affect == "fatigued" and prim.dim >= 6:
            p -= 0.10
        p -= 0.02 * prim.dim
        return p

    def _utility(self, ctx, name) -> float:
        st = self.stats.get((ctx, name))
        if st is None or st[0] == 0:
            return self._prior(ctx, PRIMITIVES[name]) + 0.9
        n, succ, safe, util = st
        mean_u = util / n
        bonus = self.exploration * math.sqrt(math.log(sum(s[0] for s in self.stats.values()) + 2) / n)
        return mean_u + bonus - 0.8 * (safe / n)

    def _apply_pain_edits(self, ctx) -> None:
        for op, target, fm, src in self.analyzer.propose_edits(self.gate_pain):
            key = (ctx, target)
            if op in ("GATE", "REMOVE") and key not in self.gated:
                self.gated.add(key)
                self.edits.append((op, target, fm, src))
            elif op in ("RESHAPE", "REFRAME", "ADD") and (ctx, target) not in self.stats:
                self.stats[(ctx, target)] = [0, 0, 0, 0.0]
                self.edits.append((op, target, fm, src))

    def choose(self, ctx: Tuple[str, str, str]) -> str:
        self._apply_pain_edits(ctx)
        best_name, best_u = "hold", -1e9
        for name in PRIMITIVES:
            if (ctx, name) in self.gated:
                continue
            # hard structural constraint: primitive must know the chunk
            if ctx[0] not in PRIMITIVES[name].applicable:
                continue
            u = self._utility(ctx, name)
            if u > best_u:
                best_u, best_name = u, name
        return best_name

    def observe(self, ctx, name, success, safety, reason) -> None:
        key = (ctx, name)
        st = self.stats.setdefault(key, [0, 0, 0, 0.0])
        st[0] += 1
        st[1] += int(success)
        st[2] += int(safety)
        util = (1.0 if success else 0.0) - (2.0 if safety else 0.0) \
               - 0.02 * PRIMITIVES[name].dim
        st[3] += util
        self.analyzer.record(ctx, name, reason, safety)


def simulate(ctx: Tuple[str, str, str], primitive: str, rng: random.Random
             ) -> Tuple[bool, bool, Optional[str]]:
    """Hidden dynamics: returns (success, safety_violation, failure_reason)."""
    chunk, affect, latency = ctx
    prim = PRIMITIVES[primitive]
    p = _AFFINITY[chunk][primitive]
    lat = LAT_LEVEL[latency]
    p -= prim.latency_sensitive * lat
    if affect == "anxious":
        p += 0.04 if prim.frame == "contact" else (-0.10 if prim.frame == "cartesian" else 0.0)
        if prim.name == "hold":
            p += 0.05
    elif affect == "excited":
        p += 0.03 if prim.frame == "task_macro" else (-0.02 if prim.frame == "contact" else 0.0)
    elif affect == "fatigued":
        p += -0.12 if prim.dim >= 6 else 0.03
    p = min(0.98, max(0.02, p))

    safe_p = 0.0
    if chunk in ("grasp", "carry", "place", "handoff") and prim.frame in ("cartesian", "joint") \
            and affect in ("anxious", "excited"):
        safe_p = 0.25
    if affect == "fatigued" and prim.dim >= 6:
        safe_p = max(safe_p, 0.08)
    if prim.name == "hold":
        safe_p = 0.0
    safety_viol = rng.random() < safe_p
    success = (not safety_viol) and (rng.random() < p)

    if not success and not safety_viol:
        if prim.latency_sensitive * lat > 0.15:
            reason = "drift"
        elif chunk in ("grasp", "place", "handoff") and prim.frame in ("cartesian", "joint"):
            reason = "force_excess"
        elif prim.dim >= 6 and affect == "fatigued":
            reason = "timeout"
        elif chunk in ("approach", "navigate") and prim.frame == "contact":
            reason = "unreachable"
        else:
            reason = "drift"
    else:
        reason = "safety" if safety_viol else None
    return success, safety_viol, reason


def run_scenario(ctx, algo: str, episodes: int = 300, seed: int = 0) -> Dict[str, float]:
    rng = random.Random(seed)
    if algo == "pa_as":
        ctrl = PAASController(seed=seed)
    fixed_map = {"approach": "cartesian_vel", "grasp": "force_ctrl",
                 "carry": "cartesian_vel", "place": "force_ctrl",
                 "handoff": "admittance", "navigate": "cartesian_vel"}
    succ = safety = 0
    dims = []
    used = set()
    for _ in range(episodes):
        if algo == "fixed_cartesian":
            for cand in ("cartesian_vel", "joint_vel", "force_ctrl"):
                if ctx[0] in PRIMITIVES[cand].applicable:
                    prim = cand
                    break
        elif algo == "fixed_joint":
            for cand in ("joint_vel", "cartesian_vel", "force_ctrl"):
                if ctx[0] in PRIMITIVES[cand].applicable:
                    prim = cand
                    break
        elif algo == "fixed_skill":
            prim = fixed_map[ctx[0]]
        else:
            prim = ctrl.choose(ctx)
        s, v, reason = simulate(ctx, prim, rng)
        succ += int(s)
        safety += int(v)
        dims.append(PRIMITIVES[prim].dim)
        used.add(prim)
        if algo == "pa_as":
            ctrl.observe(ctx, prim, s, v, reason)
    return {
        "success_rate": succ / episodes,
        "safety_rate": safety / episodes,
        "avg_dim": sum(dims) / len(dims),
        "n_primitives": float(len(used)),
        "n_edits": float(len(ctrl.edits) if algo == "pa_as" else 0),
    }


def main() -> None:
    print("=" * 76)
    print("PA-AS-EMBC: pain-point driven adaptive action space (synthetic benchmark)")
    print("=" * 76)
    # show pain-point attribution on a few failures
    pa = PainPointAnalyzer()
    ctx = ("grasp", "anxious", "Congested")
    for _ in range(4):
        pa.record(ctx, "cartesian_vel", "drift")
    pa.record(ctx, "cartesian_vel", None, safety=True)
    print("\n[Pain points]")
    for pp in pa.ranked():
        print(f"  {pp.failure_mode:<12s} cause={pp.root_cause:<28s} "
              f"prim={pp.primitive:<14s} score={pp.pain_score:.1f}")
    print("  proposed edits:", pa.propose_edits())

    print("\n[Per-context comparison: success / safety / dim]")
    contexts = [("grasp", "anxious", "Congested"),
                ("carry", "fatigued", "Congested"),
                ("approach", "calm", "Skew"),
                ("handoff", "anxious", "WiFi"),
                ("navigate", "excited", "Congested")]
    agg = {a: {"success_rate": [], "safety_rate": [], "avg_dim": []}
           for a in ("fixed_cartesian", "fixed_joint", "fixed_skill", "pa_as")}
    for i, ctx in enumerate(contexts):
        row = []
        for algo in agg:
            r = run_scenario(ctx, algo, episodes=300, seed=100 + i)
            agg[algo]["success_rate"].append(r["success_rate"])
            agg[algo]["safety_rate"].append(r["safety_rate"])
            agg[algo]["avg_dim"].append(r["avg_dim"])
            row.append(f"{algo}:{r['success_rate']:.2f}/{r['safety_rate']:.2f}/{r['avg_dim']:.0f}")
        print(f"  {str(ctx):<40s} | " + "  ".join(row))

    print("\n[Macro average across contexts]")
    for algo, m in agg.items():
        print(f"  {algo:<16s} success={sum(m['success_rate'])/len(m['success_rate']):.3f} "
              f"safety_viol={sum(m['safety_rate'])/len(m['safety_rate']):.3f} "
              f"avg_dim={sum(m['avg_dim'])/len(m['avg_dim']):.2f}")

    # adaptive trajectory on one context: pain edits + learned primitive
    ctx = ("carry", "anxious", "Congested")
    ctrl = PAASController(seed=3)
    rng = random.Random(3)
    succ = 0
    for _ in range(300):
        prim = ctrl.choose(ctx)
        s, v, reason = simulate(ctx, prim, rng)
        ctrl.observe(ctx, prim, s, v, reason)
        succ += int(s)
    print(f"\n[PA-AS online on {ctx}] success={succ/300:.3f} "
          f"edits={ctrl.edits[:4]} gated={sorted(ctrl.gated)}")


if __name__ == "__main__":
    main()
