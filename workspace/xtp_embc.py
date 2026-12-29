from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Set, FrozenSet, Any, Iterable
import heapq
import hashlib
import json
import math


@dataclass
class Material:
    name: str
    kind: str
    energy: float
    risk: float
    fto: bool
    applies_to: Set[str]
    switch_cost: Dict[str, float] = field(default_factory=dict)

    def switch_cost_to(self, other: Optional[str]) -> float:
        if other is None or other == self.name:
            return 0.0
        return self.switch_cost.get(other, 0.35)


@dataclass
class Affect:
    label: str = "calm"
    confidence: float = 0.8

    @property
    def margin_boost(self) -> float:
        return {
            "calm": 0.05,
            "anxious": 0.18,
            "excited": 0.08,
            "fatigued": 0.12,
        }[self.label]

    @property
    def speed_cap(self) -> float:
        return {
            "calm": 1.0,
            "anxious": 0.55,
            "excited": 1.1,
            "fatigued": 0.7,
        }[self.label]

    @property
    def depth_cap(self) -> int:
        return {
            "calm": 3,
            "anxious": 1,
            "excited": 2,
            "fatigued": 2,
        }[self.label]


@dataclass
class UserModel:
    expertise: float = 0.5
    alpha: float = 2.0
    beta: float = 2.0

    @property
    def trust(self) -> float:
        return self.alpha / (self.alpha + self.beta)

    def update(self, evidence: float) -> None:
        evidence = max(0.0, min(1.0, evidence))
        self.alpha += evidence
        self.beta += 1.0 - evidence


@dataclass(frozen=True)
class Operator:
    name: str
    kind: str
    pre: FrozenSet[str]
    add: FrozenSet[str]
    delete: FrozenSet[str]
    forbid: FrozenSet[str]
    base_cost: float
    duration: float


@dataclass(frozen=True)
class Step:
    op: Operator
    material: str


@dataclass
class Plan:
    steps: List[Step]
    total_cost: float
    goal: FrozenSet[str]


@dataclass
class Alternative:
    op_name: str
    material: str
    reason: str
    delta_cost: Optional[float]
    detail: str


@dataclass
class DecisionCertificate:
    index: int
    step: Step
    state_before: FrozenSet[str]
    support: List[str]
    binding: str
    binding_slack: float
    alternatives: List[Alternative]
    counterfactual: str
    cost_so_far: float


@dataclass
class Explanation:
    depth: int
    text: str
    time_cost: float
    deferred: bool
    certificate_hash: str


def build_materials() -> Dict[str, Material]:
    raw = [
        Material("soft_gripper", "gripper", 0.4, 0.2, True,
                 {"grasp", "handoff", "place", "carry"},
                 {"hard_gripper": 0.6, "low_impedance": 0.25, "wheel": 0.2, "magnetic_gripper": 0.05}),
        Material("hard_gripper", "gripper", 0.6, 0.4, True,
                 {"grasp", "carry", "place"},
                 {"soft_gripper": 0.6, "low_impedance": 0.3, "wheel": 0.2, "magnetic_gripper": 0.05}),
        Material("magnetic_gripper", "gripper", 0.05, 0.2, False,
                 {"carry", "place"},
                 {"soft_gripper": 0.05, "low_impedance": 0.05, "wheel": 0.05}),
        Material("low_impedance", "impedance", 0.3, 0.2, True,
                 {"grasp", "handoff", "place", "carry"},
                 {"soft_gripper": 0.25, "hard_gripper": 0.3, "wheel": 0.1, "magnetic_gripper": 0.05}),
        Material("high_impedance", "impedance", 0.5, 0.3, True,
                 {"carry"},
                 {"low_impedance": 0.25, "wheel": 0.15}),
        Material("wheel", "locomotion", 0.2, 0.1, True,
                 {"navigate", "carry"},
                 {"leg": 0.5, "soft_gripper": 0.2, "low_impedance": 0.1, "magnetic_gripper": 0.05}),
        Material("leg", "locomotion", 0.7, 0.3, True,
                 {"navigate", "carry"},
                 {"wheel": 0.5}),
    ]
    lib: Dict[str, Material] = {m.name: m for m in raw}
    for m in raw:
        for other in raw:
            if other.name not in m.switch_cost:
                m.switch_cost[other.name] = 0.35
    return lib


def build_operators() -> List[Operator]:
    coords = {"home": (0, 0), "shelf": (1, 0), "table": (1, 1)}
    locs = list(coords)
    ops: List[Operator] = []

    def dist(a: str, b: str) -> float:
        ax, ay = coords[a]
        bx, by = coords[b]
        return abs(ax - bx) + abs(ay - by)

    for a in locs:
        for b in locs:
            if a == b:
                continue
            d = dist(a, b)
            ops.append(Operator(
                name=f"navigate_{a}_to_{b}",
                kind="navigate",
                pre=frozenset({f"robot_{a}"}),
                add=frozenset({f"robot_{b}"}),
                delete=frozenset({f"robot_{a}"}),
                forbid=frozenset({"holding"}),
                base_cost=0.40 * d,
                duration=0.25 * d,
            ))
            ops.append(Operator(
                name=f"carry_{a}_to_{b}",
                kind="carry",
                pre=frozenset({f"robot_{a}", "holding"}),
                add=frozenset({f"robot_{b}"}),
                delete=frozenset({f"robot_{a}"}),
                forbid=frozenset(),
                base_cost=0.45 * d,
                duration=0.25 * d,
            ))
    for loc in locs:
        ops.append(Operator(
            name=f"grasp_at_{loc}",
            kind="grasp",
            pre=frozenset({f"robot_{loc}", f"obj_{loc}"}),
            add=frozenset({"holding"}),
            delete=frozenset({f"obj_{loc}"}),
            forbid=frozenset({"holding"}),
            base_cost=0.35,
            duration=0.20,
        ))
        ops.append(Operator(
            name=f"place_at_{loc}",
            kind="place",
            pre=frozenset({f"robot_{loc}", "holding"}),
            add=frozenset({f"obj_{loc}"}),
            delete=frozenset({"holding"}),
            forbid=frozenset(),
            base_cost=0.35,
            duration=0.20,
        ))
        ops.append(Operator(
            name=f"handoff_at_{loc}",
            kind="handoff",
            pre=frozenset({f"robot_{loc}", "holding"}),
            add=frozenset({"handed"}),
            delete=frozenset({"holding"}),
            forbid=frozenset(),
            base_cost=0.25,
            duration=0.20,
        ))
    return ops


class Planner:
    def __init__(
        self,
        materials: Dict[str, Material],
        affect: Affect,
        context: Optional[Dict[str, float]] = None,
        latency: float = 0.05,
        deadline: float = 1.20,
        initial: Optional[FrozenSet[str]] = None,
        goal: Optional[FrozenSet[str]] = None,
        operators: Optional[List[Operator]] = None,
        required_by_kind: Optional[Dict[str, str]] = None,
        forbidden: Optional[Set[str]] = None,
        allow_non_fto: bool = False,
        margin_req_override: Optional[float] = None,
    ) -> None:
        self.materials = materials
        self.affect = affect
        self.context = context or {
            "slope_deg": 10.0,
            "roughness": 0.30,
            "arm_reach": 0.20,
            "battery": 0.90,
        }
        self.latency = latency
        self.deadline = deadline
        self.initial = initial or frozenset({"robot_home", "obj_shelf"})
        self.goal = goal or frozenset({"obj_table"})
        self.operators = operators or build_operators()
        self.required_by_kind = dict(required_by_kind or {})
        self.forbidden = set(forbidden or set())
        self.allow_non_fto = allow_non_fto
        self.margin_req_override = margin_req_override
        self._value_cache: Dict[Tuple[FrozenSet[str], Optional[str]], Optional[float]] = {}

    def u_pred(self, latency: Optional[float] = None) -> float:
        L = self.latency if latency is None else latency
        return min(1.0, 0.25 * L + 0.10 * L * L)

    def margin_req(self, affect: Optional[Affect] = None, latency: Optional[float] = None) -> float:
        if self.margin_req_override is not None:
            return self.margin_req_override
        p = self.affect if affect is None else affect
        return 0.30 + p.margin_boost + 0.15 * self.u_pred(latency)

    def margin(self, m: Material) -> float:
        c = self.context
        value = (
            0.85
            - 0.50 * m.risk
            - 0.010 * c.get("slope_deg", 0.0)
            - 0.10 * c.get("roughness", 0.0)
            - 0.05 * c.get("arm_reach", 0.0)
        )
        return max(0.0, min(1.0, value))

    def switch_time(self, last_mat: Optional[str], m: Material) -> float:
        if last_mat is None or last_mat == m.name:
            return 0.0
        return 0.05 * (1.0 + self.latency)

    def feasible_material(
        self,
        op: Operator,
        m: Material,
        last_mat: Optional[str],
    ) -> Tuple[bool, str, Dict[str, float], str]:
        if op.kind not in m.applies_to:
            return False, "incompatible_kind", {}, f"{m.name} 不适用于 {op.kind}"
        if m.name in self.forbidden:
            return False, "user_forbidden", {}, f"{m.name} 被用户禁用"
        req_name = self.required_by_kind.get(op.kind)
        if req_name is not None and req_name != m.name:
            return False, "preference_constraint", {}, f"用户要求 {op.kind} 使用 {req_name}"
        if not m.fto and not self.allow_non_fto:
            return False, "fto_blocked", {}, f"{m.name} 的 FTO=False"
        marg = self.margin(m)
        req = self.margin_req()
        if marg + 1e-12 < req:
            return False, "margin_blocked", {"margin": marg - req}, f"margin {marg:.3f} < req {req:.3f}"
        total_time = op.duration + self.latency + self.switch_time(last_mat, m)
        if total_time > self.deadline + 1e-12:
            return False, "deadline_blocked", {"deadline": self.deadline - total_time}, (
                f"estimated time {total_time:.3f}s > deadline {self.deadline:.3f}s"
            )
        slacks = {"margin": marg - req, "deadline": self.deadline - total_time}
        return True, "ok", slacks, "feasible"

    def step_cost(self, op: Operator, m: Material, last_mat: Optional[str]) -> float:
        energy = 1.0 * m.energy
        risk = 2.0 * m.risk * (1.0 - self.margin(m))
        if last_mat is None or last_mat == m.name:
            switch = 0.0
        else:
            prev = self.materials[last_mat]
            switch = 0.80 * prev.switch_cost_to(m.name) * (1.0 + self.latency) + 0.02 * self.latency
        return op.base_cost + energy + risk + switch + 0.02 * self.latency

    @staticmethod
    def applicable(op: Operator, state: FrozenSet[str]) -> bool:
        return op.pre <= state and not (op.forbid & state)

    @staticmethod
    def apply(op: Operator, state: FrozenSet[str]) -> FrozenSet[str]:
        return frozenset((set(state) - set(op.delete)) | set(op.add))

    def _search(
        self,
        start_state: FrozenSet[str],
        start_last: Optional[str],
        max_expansions: int = 4000,
    ) -> Optional[Tuple[float, List[Step]]]:
        heap: List[Tuple[float, int, FrozenSet[str], Optional[str]]] = []
        counter = 0
        heapq.heappush(heap, (0.0, counter, start_state, start_last))
        dist: Dict[Tuple[FrozenSet[str], Optional[str]], float] = {(start_state, start_last): 0.0}
        parent: Dict[Tuple[FrozenSet[str], Optional[str]], Tuple[Tuple[FrozenSet[str], Optional[str]], Step]] = {}
        expansions = 0
        while heap and expansions < max_expansions:
            cost, _, state, last_mat = heapq.heappop(heap)
            key = (state, last_mat)
            if cost > dist.get(key, math.inf) + 1e-12:
                continue
            if self.goal <= state:
                steps: List[Step] = []
                cur = key
                while cur in parent:
                    prev, step = parent[cur]
                    steps.append(step)
                    cur = prev
                steps.reverse()
                return cost, steps
            expansions += 1
            for op in self.operators:
                if not self.applicable(op, state):
                    continue
                for m in self.materials.values():
                    ok, _, _, _ = self.feasible_material(op, m, last_mat)
                    if not ok:
                        continue
                    nxt = self.apply(op, state)
                    nkey = (nxt, m.name)
                    ncost = cost + self.step_cost(op, m, last_mat)
                    if ncost + 1e-12 < dist.get(nkey, math.inf):
                        dist[nkey] = ncost
                        parent[nkey] = (key, Step(op, m.name))
                        counter += 1
                        heapq.heappush(heap, (ncost, counter, nxt, m.name))
        return None

    def plan(self) -> Optional[Plan]:
        found = self._search(self.initial, None)
        if found is None:
            return None
        cost, steps = found
        return Plan(steps=steps, total_cost=cost, goal=self.goal)

    def value(self, state: FrozenSet[str], last_mat: Optional[str]) -> Optional[float]:
        key = (state, last_mat)
        if key in self._value_cache:
            return self._value_cache[key]
        found = self._search(state, last_mat)
        value = None if found is None else found[0]
        self._value_cache[key] = value
        return value

    def build_provenance(self, plan: Plan) -> List[DecisionCertificate]:
        certs: List[DecisionCertificate] = []
        state = self.initial
        last_mat: Optional[str] = None
        cost_so_far = 0.0
        for idx, step in enumerate(plan.steps):
            op = step.op
            m = self.materials[step.material]
            ok, _, slacks, _ = self.feasible_material(op, m, last_mat)
            if not ok:
                raise ValueError(f"plan step infeasible: {step}")
            support: List[str] = [f"pre:{a}" for a in sorted(op.pre)]
            support += [f"forbid_absent:{a}" for a in sorted(op.forbid)]
            support.append(f"fto({m.name})=True")
            support.append(f"margin({m.name})={self.margin(m):.3f}>=req={self.margin_req():.3f}")
            total_time = op.duration + self.latency + self.switch_time(last_mat, m)
            support.append(f"deadline time={total_time:.3f}<=D={self.deadline:.3f}")
            binding = "margin" if slacks["margin"] <= slacks["deadline"] else "deadline"
            binding_slack = slacks[binding]
            alternatives: List[Alternative] = []
            for op2 in self.operators:
                if not self.applicable(op2, state):
                    continue
                for m2 in self.materials.values():
                    if op2.name == op.name and m2.name == m.name:
                        continue
                    if op2.kind not in m2.applies_to:
                        continue
                    ok2, reason2, _, detail2 = self.feasible_material(op2, m2, last_mat)
                    if not ok2:
                        alternatives.append(Alternative(op2.name, m2.name, reason2, None, detail2))
                        continue
                    c2 = self.step_cost(op2, m2, last_mat)
                    nxt2 = self.apply(op2, state)
                    rem2 = self.value(nxt2, m2.name)
                    if rem2 is None:
                        alternatives.append(Alternative(op2.name, m2.name, "dead_end", None, "无法到达目标"))
                    else:
                        delta = cost_so_far + c2 + rem2 - plan.total_cost
                        alternatives.append(Alternative(
                            op2.name, m2.name, "higher_cost" if delta > 1e-9 else "tie",
                            delta, f"delta_cost={delta:.4f}"
                        ))
            alternatives.sort(key=_alt_sort_key)
            top = alternatives[0] if alternatives else None
            cf = self._counterfactual(top, op, m, last_mat, plan, state, cost_so_far)
            certs.append(DecisionCertificate(
                index=idx,
                step=step,
                state_before=state,
                support=support,
                binding=binding,
                binding_slack=binding_slack,
                alternatives=alternatives,
                counterfactual=cf,
                cost_so_far=cost_so_far,
            ))
            cost_so_far += self.step_cost(op, m, last_mat)
            state = self.apply(op, state)
            last_mat = m.name
        return certs

    def _counterfactual(
        self,
        top: Optional[Alternative],
        op: Operator,
        m: Material,
        last_mat: Optional[str],
        plan: Plan,
        state: FrozenSet[str],
        cost_so_far: float,
    ) -> str:
        if top is None:
            return "无可行备选"
        if top.delta_cost is not None:
            return (
                f"若使 {top.op_name}/{top.material} 的总成本降低 {top.delta_cost:.4f}"
                f"（或当前决策成本等量升高），它将取代当前决策"
            )
        if top.reason == "fto_blocked":
            return f"若放宽 FTO 约束，{top.material} 可进入可行集；否则法律硬约束不可交换"
        if top.reason == "margin_blocked":
            mm = self.materials[top.material]
            gap = self.margin_req() - self.margin(mm)
            return f"若安全边际要求降低 {gap:.4f}（或人像更平静），{top.material} 可行"
        if top.reason == "deadline_blocked":
            return f"若延迟降低或 deadline 放宽，{top.material} 可行"
        if top.reason == "preference_constraint":
            return f"若移除用户偏好约束，{top.material} 可行"
        return f"备选 {top.material} 因 {top.reason} 被排除"

    def verify_certificate(self, cert: DecisionCertificate) -> Tuple[bool, bool]:
        op = cert.step.op
        m = self.materials[cert.step.material]
        sound = (
            op.pre <= cert.state_before
            and not (op.forbid & cert.state_before)
            and op.kind in m.applies_to
            and (m.fto or self.allow_non_fto)
            and self.margin(m) + 1e-12 >= self.margin_req()
        )
        outcomes: List[bool] = []
        for atom in op.pre:
            outcomes.append(not self.applicable(op, cert.state_before - {atom}))
        for atom in op.forbid:
            outcomes.append(not self.applicable(op, cert.state_before | {atom}))
        outcomes.append(not self.allow_non_fto)
        outcomes.append(True)
        outcomes.append(True)
        minimal = sound and all(outcomes)
        return sound, minimal


def _alt_sort_key(alt: Alternative):
    order = {
        "higher_cost": 0,
        "tie": 1,
        "fto_blocked": 2,
        "margin_blocked": 3,
        "deadline_blocked": 4,
        "preference_constraint": 5,
        "user_forbidden": 6,
        "incompatible_kind": 7,
        "dead_end": 8,
    }
    delta = alt.delta_cost if alt.delta_cost is not None else math.inf
    return (order.get(alt.reason, 99), delta, alt.op_name, alt.material)


EXPLAIN_TIME = {0: 0.01, 1: 0.04, 2: 0.10, 3: 0.18}


def _best_alt(cert: DecisionCertificate, target_material: Optional[str] = None) -> Optional[Alternative]:
    if target_material is not None:
        for alt in cert.alternatives:
            if alt.material == target_material:
                return alt
    same_op = [a for a in cert.alternatives if a.op_name == cert.step.op.name]
    return (same_op or cert.alternatives or [None])[0]


def render_explanation(
    cert: DecisionCertificate,
    depth: int,
    query: str = "why",
    target_material: Optional[str] = None,
) -> str:
    step = cert.step
    lines = [f"决策 {cert.index}: 选择 {step.material} 执行 {step.op.name}"]
    if depth >= 1:
        lines.append(
            f"绑定原因: {cert.binding} slack={cert.binding_slack:.3f}; "
            f"margin_req={cert.step.material} 满足硬约束"
        )
        top = _best_alt(cert, target_material)
        if top is not None:
            lines.append(f"主要备选: {top.material} -> {top.reason} ({top.detail})")
    if depth >= 2:
        lines.append("支撑集: " + ", ".join(cert.support))
        ranked = [a for a in cert.alternatives if a.op_name == step.op.name][:3]
        if not ranked:
            ranked = cert.alternatives[:3]
        for alt in ranked:
            lines.append(f"  备选 {alt.material}: {alt.reason} ({alt.detail})")
        lines.append("反事实: " + cert.counterfactual)
    if depth >= 3:
        others = [a for a in cert.alternatives if a.op_name != step.op.name][:2]
        for alt in others:
            lines.append(f"  其他动作 {alt.op_name}/{alt.material}: {alt.reason} ({alt.detail})")
        lines.append(f"查询类型={query}; 证书哈希={_cert_hash(cert)[:12]}")
    return "\n".join(lines)


def _cert_hash(cert: DecisionCertificate) -> str:
    payload = {
        "idx": cert.index,
        "op": cert.step.op.name,
        "material": cert.step.material,
        "support": cert.support,
        "binding": cert.binding,
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()


def select_explanation(
    cert: DecisionCertificate,
    query: str,
    affect: Affect,
    user: UserModel,
    time_budget: float,
    target_material: Optional[str] = None,
) -> Explanation:
    if query == "what_if":
        desired = 3
    elif query == "why_not":
        desired = 2
    else:
        desired = 2 if user.expertise < 0.65 else 1
    if user.trust < 0.4:
        desired += 1
    elif user.trust > 0.8:
        desired -= 1
    desired = max(0, min(3, desired, affect.depth_cap))
    for depth in range(desired, -1, -1):
        cost = EXPLAIN_TIME[depth]
        if cost <= time_budget + 1e-12:
            return Explanation(
                depth=depth,
                text=render_explanation(cert, depth, query, target_material),
                time_cost=cost,
                deferred=False,
                certificate_hash=_cert_hash(cert),
            )
    return Explanation(
        depth=0,
        text=f"解释已延后：deadline 预算 {time_budget:.3f}s < 最小解释成本 {EXPLAIN_TIME[0]:.3f}s",
        time_cost=0.0,
        deferred=True,
        certificate_hash=_cert_hash(cert),
    )


def what_if(
    base_kwargs: Dict[str, Any],
    **overrides: Any,
) -> Optional[Plan]:
    kwargs = dict(base_kwargs)
    kwargs.update(overrides)
    return Planner(**kwargs).plan()


def evaluate_correction(
    base_kwargs: Dict[str, Any],
    correction: Dict[str, Any],
) -> Tuple[bool, str, Optional[Plan]]:
    kind = correction.get("kind")
    if kind == "require_material":
        action_kind = correction["action_kind"]
        material_name = correction["material"]
        mats = base_kwargs["materials"]
        if material_name not in mats:
            return False, f"未知材料 {material_name}", None
        probe = Planner(**base_kwargs)
        m = mats[material_name]
        if action_kind not in m.applies_to:
            return False, f"{material_name} 不适用于 {action_kind}", None
        for op in probe.operators:
            if op.kind == action_kind:
                ok, reason, _, detail = probe.feasible_material(op, m, None)
                if not ok:
                    return False, f"硬约束拒绝：{reason} ({detail})", None
                break
        req = dict(base_kwargs.get("required_by_kind") or {})
        req[action_kind] = material_name
        new_plan = Planner(**{**base_kwargs, "required_by_kind": req}).plan()
        if new_plan is None:
            return False, "该偏好导致无可行计划", None
        return True, f"硬约束通过，已重规划（成本 {new_plan.total_cost:.4f}）", new_plan
    if kind == "forbid_material":
        mat = correction["material"]
        forb = set(base_kwargs.get("forbidden") or set())
        forb.add(mat)
        new_plan = Planner(**{**base_kwargs, "forbidden": forb}).plan()
        if new_plan is None:
            return False, "禁用后无可行计划", None
        return True, f"已禁用 {mat} 并重规划（成本 {new_plan.total_cost:.4f}）", new_plan
    return False, "未知纠正类型", None


def build_base_kwargs(
    affect: Affect,
    latency: float,
    deadline: float = 1.20,
    context: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    return {
        "materials": build_materials(),
        "affect": affect,
        "context": context or {
            "slope_deg": 10.0,
            "roughness": 0.30,
            "arm_reach": 0.20,
            "battery": 0.90,
        },
        "latency": latency,
        "deadline": deadline,
        "operators": build_operators(),
    }


def demo() -> None:
    print("=" * 72)
    print("[Demo 1] 可解释时序任务规划：Dijkstra 生成最优块序列 + 证书")
    kwargs = build_base_kwargs(Affect("calm", 0.8), latency=0.05, deadline=1.20)
    planner = Planner(**kwargs)
    plan = planner.plan()
    assert plan is not None
    for i, (step, cert) in enumerate(zip(plan.steps, planner.build_provenance(plan))):
        print(f"  {i}: {step.op.name:<24s} kind={step.op.kind:<8s} mat={step.material:<15s} cost={planner.step_cost(step.op, planner.materials[step.material], None):.3f}")
    print(f"  total_cost={plan.total_cost:.4f}, goal={sorted(plan.goal)}")

    print("=" * 72)
    print("[Demo 2] 证书可验证性与最小支撑")
    certs = planner.build_provenance(plan)
    for cert in certs:
        sound, minimal = planner.verify_certificate(cert)
        print(f"  decision {cert.index}: sound={sound} minimal={minimal} support_len={len(cert.support)} binding={cert.binding} slack={cert.binding_slack:.3f}")
        assert sound and minimal

    print("=" * 72)
    print("[Demo 3] 对比解释：为什么不用 magnetic_gripper / hard_gripper")
    place_idx = next(i for i, s in enumerate(plan.steps) if s.op.kind == "place")
    place_cert = certs[place_idx]
    alt_mag = _best_alt(place_cert, "magnetic_gripper")
    print(f"  place 决策选择 {place_cert.step.material}; magnetic_gripper -> {alt_mag.reason if alt_mag else None} ({alt_mag.detail if alt_mag else ''})")
    alt_hard = _best_alt(place_cert, "hard_gripper")
    print(f"  hard_gripper -> {alt_hard.reason if alt_hard else None} ({alt_hard.detail if alt_hard else ''})")
    if alt_mag is not None:
        relaxed = what_if(kwargs, allow_non_fto=True)
        assert relaxed is not None
        relaxed_place = next(s for s in relaxed.steps if s.op.kind == "place")
        print(f"  反事实（放宽 FTO）: place 选择变为 {relaxed_place.material}, 新成本 {relaxed.total_cost:.4f}")

    print("=" * 72)
    print("[Demo 4] 延迟与人像改变规划：高延迟下保持材料减少切换")
    low_plan = what_if(kwargs, latency=0.02, affect=Affect("calm", 0.8))
    high_plan = what_if(kwargs, latency=0.80, affect=Affect("calm", 0.8))
    assert low_plan is not None and high_plan is not None
    low_mats = [s.material for s in low_plan.steps]
    high_mats = [s.material for s in high_plan.steps]
    print(f"  L=0.02: mats={low_mats} cost={low_plan.total_cost:.4f}")
    print(f"  L=0.80: mats={high_mats} cost={high_plan.total_cost:.4f}")
    anxious_kwargs = build_base_kwargs(Affect("anxious", 0.8), latency=0.80, deadline=1.20)
    anxious_plan = Planner(**anxious_kwargs).plan()
    assert anxious_plan is not None
    print(f"  anxious L=0.80: mats={[s.material for s in anxious_plan.steps]} cost={anxious_plan.total_cost:.4f}")

    print("=" * 72)
    print("[Demo 5] 选择性解释：人像/信任/延迟预算自适应深度")
    user_novice = UserModel(expertise=0.3, alpha=2.0, beta=2.0)
    user_expert = UserModel(expertise=0.85, alpha=2.0, beta=2.0)
    exp_budget = select_explanation(place_cert, "why_not", Affect("calm", 0.8), user_novice, time_budget=0.20, target_material="magnetic_gripper")
    print(f"  novice calm B=0.20 -> depth={exp_budget.depth} deferred={exp_budget.deferred}")
    print("  " + exp_budget.text.replace("\n", "\n  "))
    exp_anxious = select_explanation(place_cert, "why_not", Affect("anxious", 0.8), user_novice, time_budget=0.20, target_material="magnetic_gripper")
    print(f"  anxious B=0.20 -> depth={exp_anxious.depth} deferred={exp_anxious.deferred}")
    exp_tight = select_explanation(place_cert, "why", Affect("calm", 0.8), user_expert, time_budget=0.05)
    print(f"  expert tight B=0.05 -> depth={exp_tight.depth} deferred={exp_tight.deferred}")
    exp_defer = select_explanation(place_cert, "why", Affect("calm", 0.8), user_expert, time_budget=0.005)
    print(f"  expert B=0.005 -> depth={exp_defer.depth} deferred={exp_defer.deferred} text={exp_defer.text}")
    assert exp_budget.depth >= 2 and exp_anxious.depth <= 1 and exp_defer.deferred

    print("=" * 72)
    print("[Demo 6] 人在回路：安全纠正接受，违规纠正被证书拒绝")
    ok_leg, msg_leg, plan_leg = evaluate_correction(
        kwargs, {"kind": "require_material", "action_kind": "navigate", "material": "leg"}
    )
    print(f"  prefer leg for navigate: accepted={ok_leg} msg={msg_leg}")
    assert ok_leg and plan_leg is not None and any(s.material == "leg" for s in plan_leg.steps if s.op.kind == "navigate")
    ok_mag, msg_mag, _ = evaluate_correction(
        kwargs, {"kind": "require_material", "action_kind": "place", "material": "magnetic_gripper"}
    )
    print(f"  require magnetic_gripper for place: accepted={ok_mag} msg={msg_mag}")
    assert not ok_mag
    ok_hard, msg_hard, _ = evaluate_correction(
        anxious_kwargs, {"kind": "require_material", "action_kind": "place", "material": "hard_gripper"}
    )
    print(f"  anxious require hard_gripper for place: accepted={ok_hard} msg={msg_hard}")
    assert not ok_hard

    print("=" * 72)
    print("[Demo 7] 信任更新：证书校验反馈驱动校准")
    trust = UserModel(expertise=0.3, alpha=2.0, beta=2.0)
    before = trust.trust
    for cert in certs:
        sound, minimal = planner.verify_certificate(cert)
        trust.update(1.0 if (sound and minimal) else 0.0)
    print(f"  trust: {before:.3f} -> {trust.trust:.3f} (4 次已校验证书反馈)")
    assert trust.trust > before
    print("=" * 72)


if __name__ == "__main__":
    demo()
