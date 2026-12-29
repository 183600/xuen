from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple, Any
from collections import deque
import math

MODES = ("WHEEL", "LEG", "HYBRID")

@dataclass
class Affect:
    label: str = "calm"          # calm / anxious / excited / fatigued
    confidence: float = 0.8

    @property
    def speed_cap(self) -> float:
        return {"calm": 1.0, "anxious": 0.55, "excited": 1.1, "fatigued": 0.7}[self.label]

    @property
    def margin_boost(self) -> float:
        return {"calm": 0.05, "anxious": 0.18, "excited": 0.08, "fatigued": 0.12}[self.label]

    @property
    def ask_cost_scale(self) -> float:
        return 0.55 if self.label in ("anxious", "excited") else 1.0

    @property
    def risk_scale(self) -> float:
        return {"calm": 1.0, "anxious": 1.10, "excited": 1.15, "fatigued": 1.05}[self.label]

@dataclass
class Terrain:
    slope_deg: float = 0.0
    step_height: float = 0.0
    roughness: float = 0.1

@dataclass
class SystemState:
    terrain: Terrain
    arm_reach: float = 0.0        # 0..1 normalized CoM shift caused by arm
    speed_norm: float = 0.5       # 0..1 fraction of cap
    payload: float = 0.0          # kg
    battery: float = 1.0          # 0..1

# ---------- 1. Morphology-aware technology roadmap ----------

@dataclass
class Milestone:
    name: str
    verify: str
    allowed_modes: Optional[Set[str]] = None
    risk_weight: float = 1.0
    confidence: float = 0.6
    passed: bool = False
    retries: int = 0

@dataclass
class Roadmap:
    nodes: Dict[str, Milestone] = field(default_factory=dict)
    edges: Dict[str, List[str]] = field(default_factory=dict)

    def add(self, name: str, verify: str, deps: Optional[List[str]] = None,
            allowed_modes: Optional[Set[str]] = None,
            risk_weight: float = 1.0) -> None:
        self.nodes[name] = Milestone(name, verify, allowed_modes, risk_weight)
        self.edges.setdefault(name, [])
        for d in (deps or []):
            self.edges.setdefault(d, []).append(name)

    def predecessors(self, name: str) -> List[str]:
        return [u for u, succ in self.edges.items() if name in succ]

    def ready_nodes(self, tau: float = 0.8) -> List[str]:
        ready = []
        for name, node in self.nodes.items():
            if node.passed:
                continue
            preds = self.predecessors(name)
            if all(self.nodes[p].passed or self.nodes[p].confidence >= tau
                   for p in preds):
                ready.append(name)
        return ready

    def topo_order(self) -> List[str]:
        indeg = {n: 0 for n in self.nodes}
        for _, succ in self.edges.items():
            for v in succ:
                indeg[v] += 1
        q = deque([n for n, d in indeg.items() if d == 0])
        order = []
        while q:
            u = q.popleft()
            order.append(u)
            for v in self.edges.get(u, []):
                indeg[v] -= 1
                if indeg[v] == 0:
                    q.append(v)
        if len(order) != len(self.nodes):
            raise ValueError("roadmap must be a DAG")
        return order

    def update(self, name: str, confidence: float,
               predicate_result: Optional[bool] = None) -> None:
        node = self.nodes[name]
        node.confidence = max(0.0, min(1.0, float(confidence)))
        if predicate_result is not None:
            node.passed = bool(predicate_result)
            node.confidence = 1.0 if predicate_result else 0.0
            if not predicate_result:
                node.retries += 1

    def rollback(self, failed: str, decay: float = 0.3) -> None:
        for p in self.predecessors(failed):
            node = self.nodes[p]
            node.passed = False
            node.confidence = max(0.0, node.confidence - decay)

class RoadmapLibrary:
    def instantiate(self, task_type: str) -> Roadmap:
        r = Roadmap()
        if task_type == "mobile_handoff":
            r.add("navigate_to_target", "at_target", risk_weight=1.0)
            r.add("stabilise_base", "stability_ok", deps=["navigate_to_target"],
                  allowed_modes={"HYBRID", "LEG"}, risk_weight=1.2)
            r.add("grasp_object", "grip_force_ok", deps=["stabilise_base"],
                  allowed_modes={"HYBRID", "LEG"}, risk_weight=2.0)
            r.add("carry_to_user", "at_user", deps=["grasp_object"], risk_weight=1.5)
            r.add("handoff", "handoff_ok", deps=["carry_to_user"],
                  allowed_modes={"HYBRID"}, risk_weight=2.0)
            r.add("release_verified", "pose_and_force_ok", deps=["handoff"],
                  allowed_modes={"HYBRID", "LEG"}, risk_weight=1.8)
        elif task_type == "slope_inspection":
            r.add("navigate_flat", "at_ramp", risk_weight=1.0)
            r.add("climb_ramp", "on_platform", deps=["navigate_flat"],
                  allowed_modes={"HYBRID", "LEG"}, risk_weight=2.0)
            r.add("inspect", "sensor_sweep_ok", deps=["climb_ramp"],
                  allowed_modes={"LEG"}, risk_weight=1.5)
            r.add("return", "at_base", deps=["inspect"], risk_weight=1.5)
        else:
            r.add("navigate", "at_target", risk_weight=1.0)
            r.add("grasp", "grip_force_ok", deps=["navigate"],
                  allowed_modes={"HYBRID", "LEG"}, risk_weight=2.0)
        return r

# ---------- 2. Wheel-legged mode feasibility & selection ----------

class WheelLegModel:
    """Simplified capability + stability margin model for WHEEL / LEG / HYBRID."""
    CAPS = {
        "WHEEL":  {"slope": 12.0, "step": 0.04, "rough": 0.40, "energy": 1.0, "base_margin": 0.96},
        "LEG":    {"slope": 32.0, "step": 0.28, "rough": 0.95, "energy": 2.6, "base_margin": 0.90},
        "HYBRID": {"slope": 22.0, "step": 0.18, "rough": 0.70, "energy": 1.7, "base_margin": 0.93},
    }
    PENALTY = {
        "WHEEL":  (0.015, 1.50, 0.20, 0.16),
        "LEG":    (0.006, 0.40, 0.10, 0.12),
        "HYBRID": (0.009, 0.80, 0.15, 0.12),
    }

    def terrain_feasible(self, mode: str, t: Terrain) -> bool:
        c = self.CAPS[mode]
        return (t.slope_deg <= c["slope"] and
                t.step_height <= c["step"] and
                t.roughness <= c["rough"])

    def stability_margin(self, mode: str, s: SystemState) -> float:
        c = self.CAPS[mode]
        cs, cstep, cr, carm = self.PENALTY[mode]
        t = s.terrain
        m = (c["base_margin"] - cs * t.slope_deg - cstep * t.step_height
             - cr * t.roughness - carm * s.arm_reach
             - 0.04 * s.speed_norm - 0.01 * s.payload)
        return max(0.0, min(1.0, m))

    def hard_violation(self, mode: str, s: SystemState) -> bool:
        """Physical tip-over/instability threshold (independent of affect)."""
        return (not self.terrain_feasible(mode, s.terrain)
                or self.stability_margin(mode, s) < 0.30)

    def energy_rate(self, mode: str, s: SystemState) -> float:
        return self.CAPS[mode]["energy"] * (0.5 + s.speed_norm)

class ModeSelector:
    def __init__(self, model: Optional[WheelLegModel] = None,
                 lambda_switch: float = 0.55,
                 lambda_risk: float = 2.0,
                 min_dwell: int = 3,
                 hazard_penalty: float = 5.0):
        self.model = model or WheelLegModel()
        self.lambda_switch = lambda_switch
        self.lambda_risk = lambda_risk
        self.min_dwell = min_dwell
        self.hazard_penalty = hazard_penalty
        self.current = "WHEEL"
        self.dwell = min_dwell
        self.last_switch_step = -999

    def required_margin(self, affect: Affect) -> float:
        return 0.42 + affect.margin_boost

    def candidate_costs(self, s: SystemState, affect: Affect,
                        allowed: Optional[Set[str]] = None,
                        step: int = 0) -> Dict[str, float]:
        costs = {}
        req = self.required_margin(affect)
        for mode in MODES:
            if allowed is not None and mode not in allowed:
                continue
            if not self.model.terrain_feasible(mode, s.terrain):
                continue
            margin = self.model.stability_margin(mode, s)
            if margin < req:
                continue
            cost = self.model.energy_rate(mode, s)
            cost += self.lambda_risk * (1.0 - margin)
            if mode != self.current and (step - self.last_switch_step) >= self.min_dwell:
                cost += self.lambda_switch
            elif mode != self.current and (step - self.last_switch_step) < self.min_dwell:
                cost += self.lambda_switch * self.hazard_penalty
            costs[mode] = cost
        return costs

    def select(self, s: SystemState, affect: Affect,
               allowed: Optional[Set[str]] = None, step: int = 0) -> Tuple[str, float, Dict[str, float]]:
        costs = self.candidate_costs(s, affect, allowed, step)
        if not costs:
            return "STOP", 0.0, {}
        # keep current mode if it is still feasible and within small cost gap (hysteresis)
        if self.current in costs:
            best_other = min(c for m, c in costs.items() if m != self.current) \
                if len(costs) > 1 else float("inf")
            if costs[self.current] <= best_other + 0.15:
                chosen = self.current
            else:
                chosen = min(costs, key=costs.get)
        else:
            chosen = min(costs, key=costs.get)
        if chosen != self.current:
            self.current = chosen
            self.last_switch_step = step
        self.dwell = (step - self.last_switch_step)
        return chosen, costs[chosen], costs

# ---------- 3. Proactive interaction & capability model ----------

@dataclass
class InteractionAction:
    kind: str
    utility: float = 0.0
    query: Optional[str] = None

@dataclass
class CapabilityModel:
    stats: Dict[Tuple[str, str], List[float]] = field(default_factory=dict)

    def reliability(self, primitive: str, affect_label: str, prior: float = 0.8) -> float:
        vals = self.stats.get((primitive, affect_label), [])
        n = len(vals)
        if n == 0:
            return prior
        mean = sum(vals) / n
        return (mean * n + prior * 2.0) / (n + 2.0)

    def update(self, primitive: str, affect_label: str, success: bool) -> None:
        self.stats.setdefault((primitive, affect_label), []).append(1.0 if success else 0.0)

class ProactiveInteractor:
    def __init__(self, trigger_threshold: float = 0.02,
                 lambda_cost: float = 0.2, lambda_risk: float = 1.2):
        self.theta = trigger_threshold
        self.lambda_cost = lambda_cost
        self.lambda_risk = lambda_risk

    def risk(self, node: Optional[Milestone], margin: float, terrain: Terrain,
             affect: Affect, fragile: bool) -> float:
        base = 0.22 * (node.risk_weight if node else 1.0)
        base += 0.55 * max(0.0, 0.6 - margin)
        base += 0.25 * min(1.0, terrain.roughness + terrain.step_height * 2.0)
        base += 0.2 if fragile else 0.0
        base *= (1.0 + 0.35 * affect.margin_boost) * affect.risk_scale
        return max(0.0, min(1.0, base))

    def expected_utility(self, kind: str, confidence: float, risk: float,
                         affect: Affect, burden: float) -> float:
        if kind == "ACT":
            gain = confidence * (1.0 - risk)
            cost = risk * self.lambda_risk
        elif kind == "ASK":
            gain = (1.0 - confidence) * (0.6 + 0.4 * risk)
            cost = burden * self.lambda_cost * 2.0 * affect.ask_cost_scale + risk * self.lambda_risk * 0.2
        elif kind == "WAIT":
            gain, cost = 0.05 * (1.0 - risk), 0.05
        else:  # DEFER
            gain, cost = 0.35 * risk, 0.2
        return gain - cost

    def decide(self, node: Optional[Milestone], margin: float,
               affect: Affect, terrain: Terrain, fragile: bool,
               capability_reliability: float = 0.8) -> InteractionAction:
        confidence = 0.5 * (node.confidence if node else 0.0) + 0.5 * affect.confidence
        risk = self.risk(node, margin, terrain, affect, fragile)
        candidates = []
        for kind in ("ACT", "ASK", "WAIT", "DEFER"):
            if kind == "ACT" and (margin < 0.42 + affect.margin_boost
                                  or confidence < 0.35
                                  or capability_reliability < 0.5
                                  or risk > 0.65):
                continue
            u = self.expected_utility(kind, confidence, risk, affect, 1.0 - affect.confidence)
            candidates.append(InteractionAction(kind, u))
        best = max(candidates, key=lambda a: a.utility) if candidates else InteractionAction("WAIT", 0.0)
        if best.kind != "ACT" and best.utility < self.theta:
            best = InteractionAction("WAIT", best.utility)
        if best.kind == "ASK":
            best.query = self.select_query(node.name if node else "navigate", risk, fragile)
        return best

    @staticmethod
    def select_query(milestone: str, risk: float, fragile: bool) -> str:
        if milestone in ("grasp_object", "grasp"):
            return "我要抓取目标了：它是否易碎，或需要从特定方向接近？"
        if milestone in ("handoff", "release_verified"):
            return "交接前确认：请先站稳并示意我松手，可以吗？"
        if milestone == "climb_ramp":
            return "前方坡道较陡，我会切换足式慢速上行，是否继续？"
        if fragile or risk > 0.5:
            return "检测到较高风险，是否放慢并先确认稳定后再继续？"
        return "请确认目标位置与下一步动作。"

# ---------- 4. Integrated controller ----------

class MorphRoadController:
    def __init__(self, task_type: str = "mobile_handoff"):
        self.roadmap = RoadmapLibrary().instantiate(task_type)
        self.model = WheelLegModel()
        self.selector = ModeSelector(self.model)
        self.interactor = ProactiveInteractor()
        self.capability = CapabilityModel()
        self.step_index = 0
        self.last_decision: Optional[Dict[str, Any]] = None
        self.history: List[Dict[str, Any]] = []

    def step(self, state: SystemState, affect: Affect,
             fragile: bool = False) -> Dict[str, Any]:
        ready = self.roadmap.ready_nodes()
        node = self.roadmap.nodes[ready[0]] if ready else None
        allowed = node.allowed_modes if node else None
        mode, cost, costs = self.selector.select(state, affect, allowed, self.step_index)
        margin = self.model.stability_margin(mode, state) if mode != "STOP" else 0.0
        primitive = node.name if node else "navigate"
        rel = self.capability.reliability(primitive, affect.label)
        decision = self.interactor.decide(node, margin, affect, state.terrain, fragile, rel)

        # enforce mode-level safety monotonicity
        if mode == "STOP" or decision.kind == "ACT" and (
                margin < 0.42 + affect.margin_boost or self.model.hard_violation(mode, state)):
            decision = InteractionAction("ASK" if mode == "STOP" else "WAIT",
                                         decision.utility,
                                         "当前地形或稳定性不满足安全条件，请确认是否换路线。")
        out = {
            "step": self.step_index,
            "ready": ready,
            "milestone": node.name if node else None,
            "mode": mode,
            "margin": round(margin, 3),
            "mode_cost": round(cost, 3),
            "action": decision.kind,
            "query": decision.query,
            "utility": round(decision.utility, 3),
            "speed_cap": affect.speed_cap,
        }
        self.last_decision = out
        self.history.append(out)
        self.step_index += 1
        return out

    def verify_and_update(self, milestone: str, predicate_ok: bool,
                          primitive: Optional[str] = None,
                          affect_label: str = "calm") -> None:
        self.roadmap.update(milestone, 1.0 if predicate_ok else 0.0, predicate_ok)
        self.capability.update(primitive or milestone, affect_label, predicate_ok)
        if not predicate_ok:
            self.roadmap.rollback(milestone)

# ---------- 5. Demo / simulation ----------

def make_terrain_profile() -> List[Terrain]:
    return (
        [Terrain(0, 0.0, 0.1)] * 4 +
        [Terrain(8, 0.01, 0.2)] * 3 +
        [Terrain(15, 0.08, 0.4)] * 3 +
        [Terrain(5, 0.22, 0.8)] * 3 +
        [Terrain(0, 0.0, 0.1)] * 2
    )

def simulate_mode_episode(strategy: str, terrain: List[Terrain],
                          affect: Affect) -> Dict[str, Any]:
    model = WheelLegModel()
    selector = ModeSelector(model)
    prev = None
    switches = 0
    energy = 0.0
    min_margin = 1.0
    hard_violations = 0
    infeasible = 0
    modes = []
    for i, t in enumerate(terrain):
        s = SystemState(terrain=t, arm_reach=0.35 if 7 <= i < 13 else 0.0,
                        speed_norm=0.6 * affect.speed_cap, payload=1.0, battery=0.9)
        if strategy == "WHEEL_ONLY":
            mode = "WHEEL"
        elif strategy == "LEG_ONLY":
            mode = "LEG"
        elif strategy == "HEURISTIC":
            mode = "WHEEL" if (t.slope_deg < 10 and t.step_height < 0.03 and t.roughness < 0.35) else "LEG"
        else:  # MORPHROAD
            mode, _, _ = selector.select(s, affect, None, i)
        margin = model.stability_margin(mode, s) if mode != "STOP" else 0.0
        feasible = mode != "STOP" and model.terrain_feasible(mode, t)
        if not feasible:
            infeasible += 1
        if model.hard_violation(mode, s) if mode != "STOP" else True:
            hard_violations += 1
        energy += model.energy_rate(mode, s) if mode != "STOP" else 0.0
        min_margin = min(min_margin, margin)
        if prev is not None and mode != prev:
            switches += 1
        prev = mode
        modes.append(mode)
    return {"strategy": strategy, "energy": round(energy, 2),
            "switches": switches, "min_margin": round(min_margin, 3),
            "hard_violations": hard_violations, "infeasible": infeasible,
            "modes": modes}

def run_demos() -> None:
    print("=" * 72)
    print("[Demo 1] 技术路线图拓扑执行 + 受约束模式选择 (地形: 平地→缓坡→陡坡→台阶)")
    ctrl = MorphRoadController("mobile_handoff")
    profile = [Terrain(0, 0.0, 0.1), Terrain(0, 0.0, 0.1),
               Terrain(8, 0.01, 0.2), Terrain(15, 0.08, 0.4),
               Terrain(15, 0.08, 0.4), Terrain(5, 0.22, 0.8),
               Terrain(0, 0.0, 0.1), Terrain(0, 0.0, 0.1)]
    affect = Affect("calm", 0.9)
    for terrain in profile:
        s = SystemState(terrain=terrain, arm_reach=0.3, speed_norm=0.5, payload=1.0)
        out = ctrl.step(s, affect, fragile=False)
        ms = out['milestone'] or "-"
        print(f"  step={out['step']:2d} milestone={ms:<20s} mode={out['mode']:<6s} "
              f"margin={out['margin']:.2f} action={out['action']:<4s} speed_cap={out['speed_cap']}")
        # demo assumes the active milestone's verifier eventually passes
        if out["milestone"] is not None:
            ctrl.verify_and_update(out["milestone"], True, affect.label)
    print("  topo_order:", ctrl.roadmap.topo_order())
    print("  history length:", len(ctrl.history), "final modes:",
          [h["mode"] for h in ctrl.history])

    print("=" * 72)
    print("[Demo 2] 情感调制对比 (同地形: 18°坡 + 0.10m 台阶 + 易碎物体)")
    terrain = Terrain(18, 0.10, 0.45)
    for label in ("calm", "anxious", "excited"):
        af = Affect(label, 0.7)
        ctrl = MorphRoadController("mobile_handoff")
        out = ctrl.step(SystemState(terrain=terrain, arm_reach=0.5, speed_norm=0.6), af, fragile=True)
        print(f"  affect={label:<8s} mode={out['mode']:<6s} margin={out['margin']:.2f} "
              f"action={out['action']:<4s} speed_cap={out['speed_cap']:.2f} "
              f"query={out['query']}")

    print("=" * 72)
    print("[Demo 3] 验证失败与回滚")
    ctrl = MorphRoadController("mobile_handoff")
    flat = SystemState(Terrain(0, 0, 0.1), arm_reach=0.1, speed_norm=0.5)
    af = Affect("calm", 0.85)
    for _ in range(4):
        out = ctrl.step(flat, af)
        print(f"  step={out['step']} milestone={out['milestone']} action={out['action']}")
        ctrl.verify_and_update(out["milestone"], True, affect.label)
    state_before = {n: (m.passed, m.confidence) for n, m in ctrl.roadmap.nodes.items()}
    target = ctrl.roadmap.ready_nodes()[0]
    ctrl.verify_and_update(target, False, affect.label)
    state_after = {n: (m.passed, m.confidence) for n, m in ctrl.roadmap.nodes.items()}
    print("  failed node:", target)
    print("  before:", state_before)
    print("  after :", state_after)

    print("=" * 72)
    print("[Demo 4] 模式切换策略对比 (4 种策略 × 同一复合地形, anxious)")
    terrain = make_terrain_profile()
    for strat in ("WHEEL_ONLY", "LEG_ONLY", "HEURISTIC", "MORPHROAD"):
        res = simulate_mode_episode(strat, terrain, Affect("anxious", 0.7))
        print(f"  {strat:<10s} energy={res['energy']:6.2f} switches={res['switches']} "
              f"min_margin={res['min_margin']:.3f} hard_viol={res['hard_violations']} "
              f"infeasible={res['infeasible']}")
    print("=" * 72)

if __name__ == "__main__":
    run_demos()
