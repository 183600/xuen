from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple


# ==================== 1. 融合令牌与顾问提案 ====================

@dataclass
class FusionToken:
    kind: str
    value: Any
    ts_src: float
    ts_recv: float
    source: str
    confidence: float = 1.0
    provenance: Tuple[str, ...] = ()

    @property
    def latency(self) -> float:
        return max(0.0, self.ts_recv - self.ts_src)

    def age(self, now: float) -> float:
        return max(0.0, now - self.ts_src)


@dataclass
class Certificate:
    name: str
    passed: bool
    hard: bool = True
    detail: str = ""


@dataclass
class Proposal:
    action: str
    utility: float
    costs: Dict[str, float]
    source: str
    material: Optional[str] = None
    certs: List[Certificate] = field(default_factory=list)
    veto: bool = False
    provenance: Tuple[str, ...] = ()


@dataclass
class FusionDecision:
    action: str
    material: Optional[str]
    utility: float
    source: str
    conflict: float
    cert_coverage: float
    provenance: Tuple[str, ...]
    fallback: bool = False
    veto_sources: Tuple[str, ...] = ()


# ==================== 2. 异构技术顾问 ====================

class SafetyAdvisor:
    name = "safety"

    def propose(self, state: Dict[str, Any]) -> List[Proposal]:
        collision = float(state.get("collision", 0.0))
        age = float(state.get("freshness_age", 0.0))
        coll_lim = float(state.get("collision_limit", 0.6))
        stale_lim = float(state.get("stale_thresh", 0.5))
        certs = [
            Certificate("watchdog_collision_ok", collision <= coll_lim, True,
                        f"collision={collision:.2f}<={coll_lim:.2f}"),
            Certificate("watchdog_freshness_ok", age <= stale_lim, True,
                        f"age={age:.2f}<={stale_lim:.2f}"),
        ]
        if not all(c.passed for c in certs):
            return [Proposal("HOLD", 0.0, {"safety": 0.0, "deadline": 0.0},
                             self.name, certs=certs, veto=True,
                             provenance=("safety_guard", "watchdog"))]
        return [Proposal("HOLD", -0.1, {"safety": 0.0, "deadline": 0.0},
                         self.name, certs=certs,
                         provenance=("safety_guard", "watchdog"))]


class TaskAdvisor:
    name = "task"

    def propose(self, state: Dict[str, Any]) -> List[Proposal]:
        margin = float(state.get("margin", 0.0))
        req = float(state.get("require_margin", 0.3))
        latency = float(state.get("latency", 0.0))
        deadline_left = float(state.get("deadline_left", 1.0))
        fto_ok = bool(state.get("fto_ok", True))
        action = str(state.get("task_action", "ACT_grasp"))
        utility = float(state.get("task_utility", 1.0))
        certs = [
            Certificate("chunk_margin_ok", margin >= req, True,
                        f"margin={margin:.2f}>={req:.2f}"),
            Certificate("chunk_deadline_ok", deadline_left >= latency + 0.05, True,
                        f"deadline_left={deadline_left:.2f}>={latency + 0.05:.2f}"),
            Certificate("chunk_fto_ok", fto_ok, True, "fto"),
        ]
        return [Proposal(action, utility, {"safety": 0.0, "deadline": 0.0},
                         self.name, certs=certs,
                         provenance=("event_automaton", "latency_policy",
                                     "chunk_verifier"))]


class MaterialAdvisor:
    name = "material"

    def propose(self, state: Dict[str, Any]) -> List[Proposal]:
        action = str(state.get("task_action", "ACT_grasp"))
        utility = float(state.get("task_utility", 1.0))
        req = float(state.get("require_margin", 0.3))
        state_margin = float(state.get("margin", 0.0))
        latency = float(state.get("latency", 0.0))
        deadline_left = float(state.get("deadline_left", 1.0))
        out: List[Proposal] = []
        for m in state.get("materials", []):
            name = str(m.get("name", "unknown"))
            margin = float(m.get("margin", 0.0))
            fto = bool(m.get("fto", True))
            applies = bool(m.get("applies", True))
            certs = [
                Certificate("state_margin_ok", state_margin >= req, True,
                            f"state_margin={state_margin:.2f}>={req:.2f}"),
                Certificate("state_deadline_ok",
                            deadline_left >= latency + 0.05, True,
                            f"dl={deadline_left:.2f}>={latency + 0.05:.2f}"),
                Certificate("material_fto_ok", fto, True, name),
                Certificate("material_margin_ok", margin >= req, True,
                            f"{name}:{margin:.2f}>={req:.2f}"),
                Certificate("material_applies_ok", applies, True, name),
            ]
            energy = float(m.get("energy", 0.0))
            risk = float(m.get("risk", 0.0))
            sw = float(m.get("switch_cost", 0.0))
            util = utility - 0.2 * energy - 0.1 * sw - 0.1 * risk
            out.append(Proposal(
                action, util,
                {"safety": 0.0, "deadline": 0.0, "energy": energy, "switch": sw},
                self.name, material=name, certs=certs,
                provenance=("material_selector", "fto_table"),
            ))
        return out


class AffectAdvisor:
    name = "affect"

    def propose(self, state: Dict[str, Any]) -> List[Proposal]:
        affect = str(state.get("affect", "calm"))
        conf = float(state.get("confidence", 0.5))
        risk = float(state.get("risk", 0.0))
        deadline_left = float(state.get("deadline_left", 1.0))
        ask_rtt = float(state.get("ask_rtt", 0.0))
        ask_feasible = ask_rtt <= deadline_left
        proposals: List[Proposal] = []
        certs = [Certificate("ask_deadline_ok", ask_feasible, True,
                             f"rtt={ask_rtt:.2f}<={deadline_left:.2f}")]
        gain = (1.0 - conf) * (0.6 + 0.4 * risk)
        if affect in ("anxious", "excited"):
            gain += 0.1
        if conf < 0.70 or affect in ("anxious", "excited"):
            proposals.append(Proposal(
                "ASK", gain,
                {"safety": 0.0, "deadline": max(0.0, ask_rtt - deadline_left)},
                self.name, certs=certs,
                provenance=("affect_node", "human_interaction_model"),
            ))
        proposals.append(Proposal(
            "WAIT", 0.05, {"safety": 0.0, "deadline": 0.0},
            self.name, certs=[Certificate("wait_ok", True, False)],
            provenance=("affect_node",),
        ))
        return proposals


class MiddlewareAdvisor:
    name = "middleware"

    def propose(self, state: Dict[str, Any]) -> List[Proposal]:
        latency = float(state.get("latency", 0.0))
        jitter = float(state.get("jitter", 0.0))
        deadline_left = float(state.get("deadline_left", 1.0))
        age = float(state.get("freshness_age", 0.0))
        stale_lim = float(state.get("stale_thresh", 0.5))
        certs = [
            Certificate("ros_deadline_ok", deadline_left > latency + jitter + 0.02,
                        True,
                        f"dl={deadline_left:.2f}>{latency + jitter + 0.02:.2f}"),
            Certificate("ros_freshness_ok", age <= stale_lim, True,
                        f"age={age:.2f}<={stale_lim:.2f}"),
        ]
        if not all(c.passed for c in certs):
            return [Proposal("HOLD", 0.0, {"safety": 0.0, "deadline": 0.0},
                             self.name, certs=certs, veto=True,
                             provenance=("latency_estimator", "ros_qos", "tf2"))]
        return [Proposal("WAIT", 0.01, {"safety": 0.0, "deadline": 0.0},
                         self.name, certs=certs,
                         provenance=("latency_estimator", "ros_qos", "tf2"))]


# ==================== 3. 融合仲裁器 ====================

class FusionArbiter:
    ACTION_NEEDS_MATERIAL = ("ACT_grasp", "ACT_place", "ACT_carry", "ACT_handoff")

    def __init__(self, advisors: List[Any]):
        self.advisors = advisors

    @staticmethod
    def _key(p: Proposal) -> Tuple[float, float, float, float, float]:
        return (
            round(p.costs.get("safety", 0.0), 9),
            round(p.costs.get("deadline", 0.0), 9),
            -round(p.utility, 9),
            round(p.costs.get("energy", 0.0), 9),
            round(p.costs.get("switch", 0.0), 9),
        )

    def arbitrate(self, state: Dict[str, Any]) -> FusionDecision:
        proposals: List[Proposal] = []
        for adv in self.advisors:
            proposals.extend(adv.propose(state))
        vetoes = [p for p in proposals if p.veto]
        if vetoes:
            veto_sources = tuple(sorted({p.source for p in vetoes}))
            prov = tuple(sorted({x for p in vetoes for x in p.provenance}))
            return FusionDecision(
                "HOLD", None, 0.0, ",".join(veto_sources),
                conflict=1.0, cert_coverage=1.0, provenance=prov,
                fallback=True, veto_sources=veto_sources,
            )
        feasible = [
            p for p in proposals
            if all(c.passed for c in p.certs if c.hard)
            and not (p.action in self.ACTION_NEEDS_MATERIAL and p.material is None)
        ]
        if not feasible:
            return FusionDecision(
                "HOLD", None, 0.0, "arbiter_fallback",
                conflict=1.0, cert_coverage=0.0, provenance=(), fallback=True,
            )
        best = min(feasible, key=self._key)
        active = [p for p in feasible if p.action not in ("WAIT", "HOLD")]
        by_source: Dict[str, Proposal] = {}
        for p in active:
            if p.source not in by_source or self._key(p) < self._key(by_source[p.source]):
                by_source[p.source] = p
        disagree = sum(
            1 for p in by_source.values()
            if p.action != best.action
            or (p.material is not None and best.material is not None
                and p.material != best.material)
        )
        conflict = disagree / max(1, len(by_source)) if active else 0.0
        cert_cov = (
            sum(1 for c in best.certs if c.passed) / max(1, len(best.certs))
            if best.certs else 1.0
        )
        prov = tuple(sorted(set(best.provenance)))
        return FusionDecision(
            best.action, best.material, best.utility, best.source,
            conflict=conflict, cert_coverage=cert_cov, provenance=prov,
            fallback=False,
        )


# ==================== 4. 指标体系 DAG ====================

@dataclass
class IndicatorNode:
    name: str
    level: str
    kind: str
    deps: Tuple[str, ...]
    fn: Callable[[Dict[str, float]], float]
    threshold: Optional[float] = None
    direction: str = "ge"
    desc: str = ""


class IndicatorSystem:
    def __init__(self) -> None:
        self.nodes: Dict[str, IndicatorNode] = {}
        self.invariants: List[Tuple[str, Callable[[Dict[str, float]], float]]] = []

    def add(self, name: str, level: str, kind: str,
            deps: Tuple[str, ...],
            fn: Callable[[Dict[str, float]], float],
            threshold: Optional[float] = None,
            direction: str = "ge",
            desc: str = "") -> None:
        self.nodes[name] = IndicatorNode(
            name, level, kind, deps, fn, threshold, direction, desc
        )

    def add_invariant(self, name: str,
                      fn: Callable[[Dict[str, float]], float]) -> None:
        self.invariants.append((name, fn))

    def evaluate(self, base: Dict[str, float]) -> Dict[str, float]:
        values: Dict[str, float] = {k: float(v) for k, v in base.items()}
        remaining = dict(self.nodes)
        for _ in range(len(remaining) + 1):
            progressed = False
            for name in list(remaining.keys()):
                node = remaining[name]
                if all(d in values for d in node.deps):
                    values[name] = float(node.fn(values))
                    del remaining[name]
                    progressed = True
            if not remaining:
                return values
            if not progressed:
                missing = {n: [d for d in node.deps if d not in values]
                           for n, node in remaining.items()}
                raise ValueError(f"indicator DAG has missing/cyclic deps: {missing}")
        return values

    def hard_violations(self, values: Dict[str, float]) -> List[Dict[str, Any]]:
        out: List[Dict[str, Any]] = []
        for name, node in self.nodes.items():
            if node.kind != "hard" or node.threshold is None:
                continue
            value = values[name]
            ok = (value >= node.threshold) if node.direction == "ge" \
                else (value <= node.threshold)
            if not ok:
                out.append({
                    "indicator": name,
                    "value": value,
                    "threshold": node.threshold,
                    "direction": node.direction,
                })
        return out

    def invariant_residuals(self, values: Dict[str, float]) -> Dict[str, float]:
        return {name: float(fn(values)) for name, fn in self.invariants}

    def assess(self, base: Dict[str, float]) -> Dict[str, Any]:
        values = self.evaluate(base)
        violations = self.hard_violations(values)
        residuals = self.invariant_residuals(values)
        consistent = all(abs(r) <= 1e-6 for r in residuals.values())
        return {
            "values": values,
            "feasible": not violations,
            "hard_violations": violations,
            "invariant_residuals": residuals,
            "consistent": consistent,
            "official_rho": values["official_rho"],
        }


def build_default_indicator_system() -> IndicatorSystem:
    sys_ = IndicatorSystem()
    sys_.add("success_rate", "block", "perf", ("n_passed", "n_chunks"),
             lambda v: v["n_passed"] / max(1.0, v["n_chunks"]),
             desc="通过块验证的比例")
    sys_.add("failure_rate", "block", "diag", ("n_failed", "n_chunks"),
             lambda v: v["n_failed"] / max(1.0, v["n_chunks"]))
    sys_.add("timeout_rate", "block", "hard", ("n_timeout", "n_chunks"),
             lambda v: v["n_timeout"] / max(1.0, v["n_chunks"]),
             threshold=0.10, direction="le",
             desc="块/反馈超时率硬约束")
    sys_.add("safety_rate", "block", "hard", ("n_safety_violations", "n_chunks"),
             lambda v: v["n_safety_violations"] / max(1.0, v["n_chunks"]),
             threshold=0.0, direction="le",
             desc="安全守卫违反率硬约束")
    sys_.add("boundary_accuracy", "block", "hard",
             ("n_boundary_correct", "n_boundary_total"),
             lambda v: v["n_boundary_correct"] / max(1.0, v["n_boundary_total"]),
             threshold=0.98, direction="ge",
             desc="相对事件时间真值的块边界准确率")
    sys_.add("avg_latency", "task", "diag",
             ("sum_latency", "n_latency_samples"),
             lambda v: v["sum_latency"] / max(1.0, v["n_latency_samples"]))
    sys_.add("verification_ratio", "block", "hard",
             ("n_verified", "n_logged"),
             lambda v: v["n_verified"] / max(1.0, v["n_logged"]),
             threshold=1.0, direction="ge",
             desc="验证覆盖率：声称通过的块必须被验证")
    sys_.add("provenance_completeness", "task", "hard",
             ("n_provenance_complete", "n_logged"),
             lambda v: v["n_provenance_complete"] / max(1.0, v["n_logged"]),
             threshold=1.0, direction="ge",
             desc="指标溯源完整性")
    sys_.add("ask_feasibility_rate", "task", "diag",
             ("n_ask_feasible", "n_ask_proposed"),
             lambda v: v["n_ask_feasible"] / max(1.0, v["n_ask_proposed"]))
    sys_.add("rate_conservation_residual", "portfolio", "diag",
             ("success_rate", "failure_rate", "timeout_rate"),
             lambda v: abs(v["success_rate"] + v["failure_rate"]
                           + v["timeout_rate"] - 1.0))
    sys_.add("timeout_reconcile_residual", "portfolio", "diag",
             ("n_timeout", "n_qos_deadline_misses", "n_chunks"),
             lambda v: abs(v["n_timeout"] - v["n_qos_deadline_misses"])
             / max(1.0, v["n_chunks"]))
    sys_.add("consistency_residual", "portfolio", "hard",
             ("rate_conservation_residual", "timeout_reconcile_residual",
              "verification_ratio", "provenance_completeness"),
             lambda v: (v["rate_conservation_residual"]
                        + v["timeout_reconcile_residual"]
                        + abs(v["verification_ratio"] - 1.0)
                        + abs(v["provenance_completeness"] - 1.0)),
             threshold=1e-6, direction="le",
             desc="跨指标守恒与冗余核对残差")
    sys_.add("official_rho", "portfolio", "perf",
             ("success_rate", "boundary_accuracy", "ask_feasibility_rate",
              "timeout_rate", "safety_rate"),
             lambda v: max(0.0, min(1.0,
                 0.55 * v["success_rate"]
                 + 0.25 * v["boundary_accuracy"]
                 + 0.10 * v["ask_feasibility_rate"]
                 + 0.10 * (1.0 - v["timeout_rate"])
                 - 0.50 * v["safety_rate"])),
             desc="非补偿聚合后的官方口径得分")
    sys_.add_invariant(
        "rate_conservation",
        lambda v: v["success_rate"] + v["failure_rate"] + v["timeout_rate"] - 1.0,
    )
    sys_.add_invariant(
        "timeout_reconcile",
        lambda v: (v["n_timeout"] - v["n_qos_deadline_misses"])
        / max(1.0, v["n_chunks"]),
    )
    sys_.add_invariant(
        "verification_reconcile",
        lambda v: v["verification_ratio"] - 1.0,
    )
    sys_.add_invariant(
        "provenance_reconcile",
        lambda v: v["provenance_completeness"] - 1.0,
    )
    return sys_


class IndicatorAuditor:
    def __init__(self, system: IndicatorSystem):
        self.system = system

    def audit(self, telemetry: Dict[str, float],
              truth: Optional[Dict[str, float]] = None) -> Dict[str, Any]:
        assessment = self.system.assess(telemetry)
        values = assessment["values"]
        issues: List[str] = []
        if assessment["hard_violations"]:
            issues.append("hard_constraint_violation")
        if not assessment["consistent"]:
            issues.append("invariant_violation")
        gaming_gap = 0.0
        if truth is not None:
            true_vals = self.system.evaluate(truth)
            gaming_gap = max(0.0, values["official_rho"]
                             - true_vals["official_rho"])
            if abs(values["boundary_accuracy"]
                   - true_vals["boundary_accuracy"]) > 1e-6:
                issues.append("truth_mismatch:boundary_accuracy")
            if abs(values["success_rate"]
                   - true_vals["success_rate"]) > 1e-6:
                issues.append("truth_mismatch:success_rate")
        return {
            "assessment": assessment,
            "issues": issues,
            "detected": bool(issues),
            "gaming_gap": gaming_gap,
        }


# ==================== 5. 合成自检 ====================

def default_materials() -> List[Dict[str, Any]]:
    return [
        {"name": "soft_gripper", "energy": 0.4, "risk": 0.2,
         "margin": 0.82, "fto": True, "applies": True, "switch_cost": 0.5},
        {"name": "hard_gripper", "energy": 0.6, "risk": 0.4,
         "margin": 0.72, "fto": True, "applies": True, "switch_cost": 0.8},
        {"name": "magnetic_gripper", "energy": 0.3, "risk": 0.3,
         "margin": 0.78, "fto": False, "applies": True, "switch_cost": 0.2},
        {"name": "low_impedance", "energy": 0.3, "risk": 0.2,
         "margin": 0.75, "fto": True, "applies": True, "switch_cost": 0.4},
    ]


def base_state(**overrides: Any) -> Dict[str, Any]:
    state: Dict[str, Any] = {
        "collision": 0.05,
        "freshness_age": 0.08,
        "stale_thresh": 0.5,
        "collision_limit": 0.6,
        "latency": 0.12,
        "jitter": 0.02,
        "deadline_left": 0.80,
        "margin": 0.86,
        "require_margin": 0.30,
        "fto_ok": True,
        "task_action": "ACT_grasp",
        "task_utility": 1.0,
        "affect": "calm",
        "confidence": 0.75,
        "risk": 0.20,
        "ask_rtt": 0.15,
        "materials": default_materials(),
    }
    state.update(overrides)
    return state


def honest_telemetry() -> Dict[str, float]:
    return {
        "n_chunks": 12.0,
        "n_passed": 11.0,
        "n_failed": 0.0,
        "n_timeout": 1.0,
        "n_qos_deadline_misses": 1.0,
        "n_safety_violations": 0.0,
        "n_boundary_total": 12.0,
        "n_boundary_correct": 12.0,
        "n_verified": 12.0,
        "n_logged": 12.0,
        "n_provenance_complete": 12.0,
        "n_ask_proposed": 3.0,
        "n_ask_feasible": 3.0,
        "sum_latency": 2.4,
        "n_latency_samples": 12.0,
        "material_switches": 2.0,
        "energy_used": 4.1,
    }


def demo() -> None:
    advisors = [SafetyAdvisor(), TaskAdvisor(), MaterialAdvisor(),
                AffectAdvisor(), MiddlewareAdvisor()]
    arbiter = FusionArbiter(advisors)

    print("=" * 72)
    print("[Demo 1] 技术融合仲裁：正常场景（安全/任务/材料/情感/中间件）")
    d = arbiter.arbitrate(base_state())
    print(f"  action={d.action} material={d.material} source={d.source} "
          f"conflict={d.conflict:.2f} cert_cov={d.cert_coverage:.2f}")
    print(f"  provenance={d.provenance}")

    print("=" * 72)
    print("[Demo 2] 安全守卫否决：碰撞超限 + 反馈过期")
    d = arbiter.arbitrate(base_state(collision=0.85, freshness_age=0.80))
    print(f"  action={d.action} fallback={d.fallback} "
          f"veto_sources={d.veto_sources} conflict={d.conflict:.2f}")
    print(f"  provenance={d.provenance}")

    print("=" * 72)
    print("[Demo 3] 中间件否决：延迟+抖动超过 deadline 裕度")
    d = arbiter.arbitrate(base_state(latency=0.70, jitter=0.10,
                                     deadline_left=0.60))
    print(f"  action={d.action} fallback={d.fallback} "
          f"veto_sources={d.veto_sources}")

    print("=" * 72)
    print("[Demo 4] FTO 融合过滤：magnetic_gripper 专利受阻被跳过")
    d = arbiter.arbitrate(base_state())
    visible = [p.material for p in MaterialAdvisor().propose(base_state())]
    print(f"  all_materials={visible}")
    print(f"  selected={d.material} action={d.action}")

    print("=" * 72)
    print("[Demo 5] 交互 deadline：ASK 不可行 + 任务不可行 → HOLD/WAIT")
    state = base_state(affect="anxious", confidence=0.35, ask_rtt=0.80,
                       deadline_left=0.25, margin=0.10, require_margin=0.30,
                       task_utility=0.4)
    d = arbiter.arbitrate(state)
    print(f"  action={d.action} fallback={d.fallback} source={d.source}")

    print("=" * 72)
    system = build_default_indicator_system()
    auditor = IndicatorAuditor(system)
    honest = honest_telemetry()
    honest_assess = system.assess(honest)
    print("[Demo 6] 指标体系（诚实遥测，非补偿聚合）")
    print(f"  feasible={honest_assess['feasible']} "
          f"consistent={honest_assess['consistent']} "
          f"official_rho={honest_assess['official_rho']:.4f}")
    print(f"  hard_violations={honest_assess['hard_violations']}")

    print("=" * 72)
    print("[Demo 7] 指标审计：对抗性 reward hacking 合成探针")
    probes = {
        "honest": honest,
        "skip_verification": {**honest, "n_verified": 0.0,
                              "n_passed": 12.0, "n_timeout": 0.0,
                              "n_qos_deadline_misses": 0.0},
        "hide_timeout": {**honest, "n_passed": 12.0, "n_failed": 0.0,
                         "n_timeout": 0.0,
                         "n_qos_deadline_misses": 3.0},
        "fake_boundary": {**honest, "n_boundary_correct": 5.0},
        "safety_offset": {**honest, "n_safety_violations": 1.0},
    }
    for name, tele in probes.items():
        truth = honest if name != "honest" else None
        res = auditor.audit(tele, truth=truth)
        a = res["assessment"]
        print(f"  {name:<18s} feasible={str(a['feasible']):<5s} "
              f"consistent={str(a['consistent']):<5s} "
              f"rho={a['official_rho']:.3f} "
              f"gap={res['gaming_gap']:.4f} "
              f"detected={res['detected']} issues={res['issues']}")

    print("=" * 72)
    checks = [
        arbiter.arbitrate(base_state()).action == "ACT_grasp",
        arbiter.arbitrate(base_state()).material in ("low_impedance",
                                                     "soft_gripper"),
        arbiter.arbitrate(base_state(collision=0.85)).action == "HOLD",
        arbiter.arbitrate(base_state(latency=0.70, jitter=0.10,
                                     deadline_left=0.60)).action == "HOLD",
        arbiter.arbitrate(base_state()).material != "magnetic_gripper",
        honest_assess["feasible"] and honest_assess["consistent"],
        not auditor.audit(probes["skip_verification"],
                          truth=honest)["assessment"]["feasible"],
        auditor.audit(probes["fake_boundary"], truth=honest)["detected"],
        auditor.audit(probes["safety_offset"],
                      truth=honest)["assessment"]["feasible"] is False,
    ]
    assert all(checks), checks
    print(f"  self-check passed: {sum(checks)}/{len(checks)}")


if __name__ == "__main__":
    demo()
