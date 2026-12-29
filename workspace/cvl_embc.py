"""CVL-EMBC: Conformal Vision-Language Embodied Multi-modal Behavioral Controller.

第 4 轮产物（承接第 3 轮 LD-ROS-EMBC；灵感词：大语言模型 / 视觉编码器）：
- LLM 规划器 -> 受类型约束的定时事件自动机 + VPL 谓词块模板；
- 视觉编码器 -> 带共形校准预测集的视觉谓词接地；
- 跨模态一致性门 + 不确定性驱动主动感知/提问 + 块级验证/回滚；
- 保留 FTO 材料硬约束、人像条件化安全边际与块级指令泛化。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Set, Any
import math
import numpy as np


# ==================== 0. 基础数据结构 ====================

@dataclass
class Material:
    name: str
    kind: str
    energy: float
    risk: float
    fto: bool
    applies_to: Set[str]
    switch_cost: Dict[str, float] = field(default_factory=dict)

    def switch_cost_to(self, other: "Material") -> float:
        return self.switch_cost.get(other.name, 0.5)


@dataclass
class Affect:
    label: str = "calm"
    confidence: float = 0.8

    @property
    def margin_boost(self) -> float:
        return {"calm": 0.05, "anxious": 0.18, "excited": 0.08,
                "fatigued": 0.12}[self.label]

    @property
    def speed_cap(self) -> float:
        return {"calm": 1.0, "anxious": 0.55, "excited": 1.1,
                "fatigued": 0.7}[self.label]


VPL_ATOMS = ("on_table", "target_in_reach", "in_hand",
             "at_goal", "handoff_ready", "fragile")
SKILL_TYPES = {"approach", "grasp", "carry", "place", "handoff", "navigate"}


@dataclass
class AtomSpec:
    name: str
    expect: bool = True


@dataclass
class ChunkSpec:
    name: str
    chunk_type: str
    pre: List[AtomSpec]
    post: List[AtomSpec]
    materials: List[str]
    deadline: float = 2.0


@dataclass
class PlanSpec:
    instruction: str
    affect_label: str
    chunks: List[ChunkSpec]
    llm_confidence: float = 0.8
    need_clarification: bool = False
    clarification_question: Optional[str] = None


class PlanValidationError(ValueError):
    pass


# ==================== 1. 视觉编码器 + 共形校准 ====================

@dataclass
class VisionObservation:
    probs: Dict[str, float]
    embedding: np.ndarray
    ood: bool = False


class VisionEncoder:
    """视觉编码器 f_phi + 共形接地器 g_psi。

    观测似然为带噪符号特征；遮挡时信号衰减，OOD 时显式标记。
    通过 split conformal 为每个视觉谓词给出预测集 Γ_t(phi; alpha)。
    """

    def __init__(self, seed: int = 0, signal: float = 5.5,
                 noise: float = 0.30):
        self.rng = np.random.default_rng(seed)
        self.signal = signal
        self.noise = noise
        self.alpha = 0.1
        self.thresholds: Dict[str, float] = {}

    def observe(self, world: Dict[str, Any]) -> VisionObservation:
        occluded = bool(world.get("occluded", False))
        sig = 0.6 if occluded else self.signal
        logits, probs = [], {}
        for atom in VPL_ATOMS:
            y = 1.0 if world.get(atom, False) else -1.0
            z = sig * y + float(self.rng.normal(0.0, self.noise))
            logits.append(z)
            probs[atom] = 1.0 / (1.0 + math.exp(-z))
        embedding = np.asarray(logits, dtype=float)
        ood = bool(world.get("ood", False)) or bool(
            world.get("lighting_ood", False))
        return VisionObservation(probs=probs, embedding=embedding, ood=ood)

    def calibrate(self, worlds: List[Dict[str, Any]],
                  alpha: float = 0.1) -> None:
        self.alpha = alpha
        self.thresholds = {}
        n = len(worlds)
        for atom in VPL_ATOMS:
            scores = []
            for w in worlds:
                obs = self.observe(w)
                p1 = obs.probs[atom]
                y = 1 if w.get(atom, False) else 0
                p_y = p1 if y == 1 else (1.0 - p1)
                scores.append(1.0 - p_y)
            scores.sort()
            k = min(n - 1, math.ceil((n + 1) * (1.0 - alpha)) - 1)
            self.thresholds[atom] = float(scores[max(0, k)])

    def prediction_set(self, probs: Dict[str, float],
                       atom: str) -> Tuple[int, ...]:
        thr = self.thresholds[atom]
        p1 = float(probs[atom])
        labels = []
        for y, p_y in ((0, 1.0 - p1), (1, p1)):
            if 1.0 - p_y <= thr + 1e-12:
                labels.append(y)
        return tuple(labels)

    def empirical_coverage(self, worlds: List[Dict[str, Any]]
                           ) -> Tuple[float, Dict[str, float]]:
        hits, total = 0, 0
        per_atom_hits = {a: 0 for a in VPL_ATOMS}
        per_atom_tot = {a: 0 for a in VPL_ATOMS}
        for w in worlds:
            obs = self.observe(w)
            for atom in VPL_ATOMS:
                pset = self.prediction_set(obs.probs, atom)
                y = 1 if w.get(atom, False) else 0
                hit = y in pset
                hits += int(hit)
                total += 1
                per_atom_hits[atom] += int(hit)
                per_atom_tot[atom] += 1
        per_atom = {a: per_atom_hits[a] / max(1, per_atom_tot[a])
                    for a in VPL_ATOMS}
        return hits / max(1, total), per_atom


# ==================== 2. LLM 符号编译 + 类型检查 ====================

class LLMPlanCompiler:
    """把自然语言指令 + 人像编译为类型化块计划；含拒绝采样与修复接口。"""

    def __init__(self, materials: Dict[str, Material],
                 max_retries: int = 3):
        self.materials = materials
        self.max_retries = max_retries
        self.rejected_attempts = 0

    def _allowed_materials(self, ctype: str) -> List[str]:
        return [name for name, m in self.materials.items()
                if ctype in m.applies_to or "any" in m.applies_to]

    def _raw_compile(self, instruction: str, affect: Affect,
                     injected_bug: Optional[str] = None) -> PlanSpec:
        has_handoff = any(k in instruction for k in ("交接", "递交", "交给", "hand"))
        chunks = [
            ChunkSpec(
                "chunk_approach", "approach",
                pre=[AtomSpec("on_table", True)],
                post=[AtomSpec("target_in_reach", True)],
                materials=self._allowed_materials("approach")),
            ChunkSpec(
                "chunk_grasp", "grasp",
                pre=[AtomSpec("target_in_reach", True),
                     AtomSpec("on_table", True)],
                post=[AtomSpec("in_hand", True),
                      AtomSpec("on_table", False)],
                materials=self._allowed_materials("grasp")),
            ChunkSpec(
                "chunk_carry", "carry",
                pre=[AtomSpec("in_hand", True)],
                post=[AtomSpec("at_goal", True)],
                materials=self._allowed_materials("carry")),
            ChunkSpec(
                "chunk_place", "place",
                pre=[AtomSpec("at_goal", True),
                     AtomSpec("in_hand", True)],
                post=[AtomSpec("in_hand", False),
                      AtomSpec("on_table", True)],
                materials=self._allowed_materials("place")),
        ]
        if has_handoff:
            chunks.append(ChunkSpec(
                "chunk_handoff", "handoff",
                pre=[AtomSpec("on_table", True),
                     AtomSpec("in_hand", False)],
                post=[AtomSpec("handoff_ready", True)],
                materials=self._allowed_materials("handoff")))
        # 模拟典型 LLM 幻觉：未注册技能 / 未注册谓词 / 未注册材料
        if injected_bug == "unknown_skill":
            chunks[1].chunk_type = "teleport"
        elif injected_bug == "unknown_predicate":
            chunks[0].post.append(AtomSpec("magic_reachable", True))
        elif injected_bug == "unknown_material":
            chunks[1].materials.append("unobtainium_gripper")
        conf = float(np.clip(0.9 - 0.05 * (not has_handoff)
                             - 0.05 * (affect.label == "anxious"), 0.0, 1.0))
        return PlanSpec(instruction=instruction, affect_label=affect.label,
                        chunks=chunks, llm_confidence=conf)

    def validate(self, plan: PlanSpec) -> None:
        errs: List[str] = []
        if not plan.chunks:
            errs.append("empty plan")
        names = set()
        for c in plan.chunks:
            if c.chunk_type not in SKILL_TYPES:
                errs.append(f"unknown skill {c.chunk_type!r}")
            if c.name in names:
                errs.append(f"duplicate chunk {c.name!r}")
            names.add(c.name)
            for atom in c.pre + c.post:
                if atom.name not in VPL_ATOMS:
                    errs.append(f"unknown predicate {atom.name!r}")
            if not c.pre or not c.post:
                errs.append(f"chunk {c.name} missing pre/post")
            if c.deadline <= 0:
                errs.append(f"chunk {c.name} non-positive deadline")
            for mat in c.materials:
                if mat not in self.materials:
                    errs.append(f"unknown material {mat!r}")
            if not c.materials:
                errs.append(f"chunk {c.name} has no candidate materials")
        if errs:
            raise PlanValidationError("; ".join(errs))

    def compile_checked(self, instruction: str, affect: Affect,
                        injected_bug: Optional[str] = None
                        ) -> Tuple[Optional[PlanSpec], int]:
        rejected = 0
        for attempt in range(self.max_retries):
            bug = injected_bug if attempt == 0 else None
            plan = self._raw_compile(instruction, affect, injected_bug=bug)
            try:
                self.validate(plan)
                self.rejected_attempts += rejected
                return plan, rejected
            except PlanValidationError:
                rejected += 1
        self.rejected_attempts += rejected
        return None, rejected

    def repair(self, plan: PlanSpec, failure_evidence: str
               ) -> Optional[PlanSpec]:
        """简化修复：LLM 收到视觉失败证据后只允许补齐/替换已注册谓词块。"""
        fixed = PlanSpec(
            instruction=plan.instruction + f" [repair:{failure_evidence}]",
            affect_label=plan.affect_label,
            chunks=[ChunkSpec(c.name, c.chunk_type, list(c.pre), list(c.post),
                              list(c.materials), c.deadline)
                    for c in plan.chunks],
            llm_confidence=max(0.1, plan.llm_confidence - 0.15),
        )
        try:
            self.validate(fixed)
            return fixed
        except PlanValidationError:
            return None

    @staticmethod
    def plan_signature(plan: PlanSpec) -> Tuple[Any, ...]:
        return tuple(
            (c.chunk_type,
             tuple(sorted((a.name, a.expect) for a in c.pre)),
             tuple(sorted((a.name, a.expect) for a in c.post)))
            for c in plan.chunks)


# ==================== 3. 跨模态一致性门 ====================

@dataclass
class GateResult:
    status: str                  # accept / unknown / reject
    detail: List[str] = field(default_factory=list)
    min_margin: float = 0.0


class CrossModalGate:
    """把 LLM 计划的谓词期望与视觉编码器的共形预测集做一致性仲裁。"""

    def __init__(self, vision: VisionEncoder):
        self.vision = vision

    def evaluate(self, obs: VisionObservation,
                 conditions: List[AtomSpec]) -> GateResult:
        if obs.ood:
            return GateResult("unknown", ["ood_detected"], 0.0)
        reject, unknown = [], []
        min_margin = 1.0
        for atom in conditions:
            pset = self.vision.prediction_set(obs.probs, atom.name)
            expected = 1 if atom.expect else 0
            p1 = obs.probs[atom.name]
            p_exp = p1 if expected == 1 else (1.0 - p1)
            min_margin = min(min_margin, p_exp)
            if len(pset) == 0:
                unknown.append(f"{atom.name}:empty_set")
            elif expected not in pset:
                reject.append(f"{atom.name}:expected={int(atom.expect)},"
                              f"set={pset}")
            elif len(pset) > 1:
                unknown.append(f"{atom.name}:ambiguous({pset})")
        if reject:
            return GateResult("reject", reject, min_margin)
        if unknown:
            return GateResult("unknown", unknown, min_margin)
        return GateResult("accept", [], min_margin)


# ==================== 4. 主动感知 / 主动交互 ====================

@dataclass
class PerceptionDecision:
    action: str                  # EXEC / OBSERVE / ASK / HOLD / REPLAN
    reason: str = ""
    query: Optional[str] = None
    utility: float = 0.0


class ActivePerception:
    def __init__(self, observe_cost: float = 0.15,
                 ask_cost: float = 0.35):
        self.observe_cost = observe_cost
        self.ask_cost = ask_cost

    def decide(self, gate: GateResult, world: Dict[str, Any],
               affect: Affect, observe_budget: int,
               ask_budget: int) -> PerceptionDecision:
        if gate.status == "accept":
            return PerceptionDecision("EXEC", "gate_accept", utility=1.0)
        if gate.status == "unknown":
            if world.get("occluded", False) and observe_budget > 0:
                utility = 0.8 - self.observe_cost
                return PerceptionDecision("OBSERVE", "resolve_occlusion",
                                          utility=utility)
            if ask_budget > 0:
                cost = self.ask_cost * (
                    0.6 if affect.label in ("anxious", "excited") else 1.0)
                return PerceptionDecision(
                    "ASK", "visual_ambiguity",
                    query="我看不清当前状态，请确认目标是否已经在手/到位？",
                    utility=0.55 - cost)
            return PerceptionDecision("HOLD", "uncertain_without_budget")
        # reject = LLM 计划与视觉证据矛盾
        if ask_budget > 0:
            return PerceptionDecision(
                "REPLAN", "plan_visual_conflict",
                query="计划与当前视觉状态不一致，是否按当前场景重新规划？",
                utility=0.45 - self.ask_cost)
        return PerceptionDecision("HOLD", "conflict_without_budget")


# ==================== 5. FTO 感知材料选型 ====================

class MaterialSelector:
    def __init__(self, library: Dict[str, Material],
                 lambda_energy: float = 1.0, lambda_risk: float = 2.0,
                 lambda_switch: float = 0.5, safety_margin: float = 0.30):
        self.library = library
        self.lambda_energy = lambda_energy
        self.lambda_risk = lambda_risk
        self.lambda_switch = lambda_switch
        self.safety_margin = safety_margin
        self.last_material: Optional[Material] = None

    def margin(self, m: Material, state: Dict[str, Any]) -> float:
        base = 0.95
        pen = (0.1 * state.get("slope_deg", 0.0) / 30.0
               + 0.1 * state.get("roughness", 0.1)
               + 0.05 * state.get("arm_reach", 0.0)
               + 0.04 * state.get("speed_norm", 0.5)
               + 0.1 * m.risk)
        return max(0.0, min(1.0, base - pen))

    def select(self, chunk_type: str, state: Dict[str, Any],
               affect: Affect) -> Tuple[Optional[Material], float,
                                        List[str]]:
        req = self.safety_margin + affect.margin_boost
        blocked_fto = []
        candidates = []
        for m in self.library.values():
            if chunk_type not in m.applies_to and "any" not in m.applies_to:
                continue
            if not m.fto:
                blocked_fto.append(m.name)
                continue
            if state.get("battery", 1.0) <= 0.1:
                continue
            marg = self.margin(m, state)
            if marg < req:
                continue
            sw = (self.last_material.switch_cost_to(m)
                  if self.last_material else 0.0)
            cost = (self.lambda_energy * m.energy
                    + self.lambda_risk * m.risk * (1.0 - marg)
                    + self.lambda_switch * sw)
            candidates.append((m, cost))
        if not candidates:
            return None, float("inf"), blocked_fto
        candidates.sort(key=lambda x: x[1])
        best = candidates[0][0]
        self.last_material = best
        return best, candidates[0][1], blocked_fto


# ==================== 6. CVL-EMBC 集成控制器 ====================

@dataclass
class StepTrace:
    chunk: str
    action: str
    material: Optional[str]
    gate_pre: str
    gate_post: str
    rollback: bool


class CVLController:
    def __init__(self, materials: Dict[str, Material],
                 affect: Affect, seed: int = 0):
        self.materials = materials
        self.affect = affect
        self.vision = VisionEncoder(seed=seed)
        self.gate = CrossModalGate(self.vision)
        self.active = ActivePerception()
        self.selector = MaterialSelector(materials)
        self.compiler = LLMPlanCompiler(materials)
        self.param_bank: Dict[Tuple[Any, ...], np.ndarray] = {}

    def calibrate_vision(self, worlds: List[Dict[str, Any]],
                         alpha: float = 0.1) -> None:
        self.vision.calibrate(worlds, alpha=alpha)

    def _apply_effect(self, world: Dict[str, Any], ctype: str,
                      fail: bool = False) -> None:
        if fail:
            return
        if ctype == "approach":
            world["target_in_reach"] = True
        elif ctype == "grasp":
            world["in_hand"] = True
            world["on_table"] = False
        elif ctype == "carry":
            world["at_goal"] = True
        elif ctype == "place":
            world["in_hand"] = False
            world["on_table"] = True
        elif ctype == "handoff":
            world["handoff_ready"] = True
        elif ctype == "navigate":
            world["target_in_reach"] = True

    def _run_chunk(self, chunk: ChunkSpec, world: Dict[str, Any],
                   trace: List[StepTrace], fail_first: bool = False,
                   max_attempts: int = 2) -> Tuple[bool, Optional[Material]]:
        obs_budget, ask_budget = 1, 1
        material = None
        for attempt in range(max_attempts):
            obs = self.vision.observe(world)
            gate_pre = self.gate.evaluate(obs, chunk.pre)
            if gate_pre.status != "accept":
                dec = self.active.decide(gate_pre, world, self.affect,
                                         obs_budget, ask_budget)
                if dec.action == "OBSERVE":
                    obs_budget -= 1
                    world["occluded"] = False
                    obs = self.vision.observe(world)
                    gate_pre = self.gate.evaluate(obs, chunk.pre)
                elif dec.action == "ASK":
                    ask_budget -= 1
                    # 模拟人回答：清除非关键遮挡并确认前置条件
                    world["occluded"] = False
                    obs = self.vision.observe(world)
                    gate_pre = self.gate.evaluate(obs, chunk.pre)
                elif dec.action == "REPLAN":
                    ask_budget -= 1
                    plan = self.compiler.repair(
                        PlanSpec("", self.affect.label, [chunk]),
                        failure_evidence=";".join(gate_pre.detail))
                    if plan is not None:
                        chunk = plan.chunks[0]
                        obs = self.vision.observe(world)
                        gate_pre = self.gate.evaluate(obs, chunk.pre)
                if gate_pre.status != "accept":
                    trace.append(StepTrace(
                        chunk.name, dec.action, None, gate_pre.status,
                        "not_executed", False))
                    return False, material
            mat, _, _ = self.selector.select(
                chunk.chunk_type,
                {"slope_deg": 5, "roughness": 0.2, "arm_reach": 0.2,
                 "speed_norm": 0.4, "battery": 0.9},
                self.affect)
            if mat is None:
                trace.append(StepTrace(
                    chunk.name, "HOLD", None, "accept", "no_material",
                    False))
                return False, None
            material = mat
            snapshot = dict(world)
            self._apply_effect(world, chunk.chunk_type,
                               fail=(fail_first and attempt == 0))
            obs_post = self.vision.observe(world)
            gate_post = self.gate.evaluate(obs_post, chunk.post)
            if gate_post.status == "accept":
                trace.append(StepTrace(
                    chunk.name, "EXEC", mat.name, "accept", "accept",
                    False))
                return True, mat
            # 失败：仅回滚当前块，不重放已通过块
            for k in list(world.keys()):
                if k not in snapshot:
                    del world[k]
            world.update(snapshot)
            trace.append(StepTrace(
                chunk.name, "EXEC", mat.name, "accept", gate_post.status,
                True))
        return False, material

    def run_episode(self, instruction: str, world: Dict[str, Any],
                    injected_bug: Optional[str] = None,
                    fail_chunk_idx: Optional[int] = None
                    ) -> Dict[str, Any]:
        plan, rejected = self.compiler.compile_checked(
            instruction, self.affect, injected_bug=injected_bug)
        if plan is None:
            return {"success": False, "passed": 0, "n_chunks": 0,
                    "rejected": rejected, "trace": [], "materials": []}
        trace: List[StepTrace] = []
        passed = 0
        mat_used: List[str] = []
        for idx, chunk in enumerate(plan.chunks):
            ok, mat = self._run_chunk(
                chunk, world, trace,
                fail_first=(fail_chunk_idx == idx))
            if mat is not None:
                mat_used.append(mat.name)
                signature = (chunk.chunk_type,
                             tuple(a.name for a in chunk.pre),
                             tuple(a.name for a in chunk.post))
                self.param_bank[signature] = np.ones(len(VPL_ATOMS))
            if not ok:
                break
            passed += 1
        return {
            "success": passed == len(plan.chunks),
            "passed": passed,
            "n_chunks": len(plan.chunks),
            "rejected": rejected,
            "trace": trace,
            "materials": mat_used,
            "plan_signature": LLMPlanCompiler.plan_signature(plan),
        }


# ==================== 7. 合成自检 ====================

def build_materials() -> Dict[str, Material]:
    return {
        "soft_gripper": Material(
            "soft_gripper", "gripper", 0.4, 0.2, True,
            {"grasp", "place", "handoff"},
            {"hard_gripper": 0.8, "magnetic_gripper": 0.6}),
        "hard_gripper": Material(
            "hard_gripper", "gripper", 0.6, 0.4, True,
            {"grasp", "carry", "place", "handoff"},
            {"soft_gripper": 0.8, "magnetic_gripper": 0.5}),
        "magnetic_gripper": Material(
            "magnetic_gripper", "gripper", 0.3, 0.3, False,
            {"carry", "place"},
            {"soft_gripper": 0.6, "hard_gripper": 0.5}),
        "low_impedance": Material(
            "low_impedance", "impedance", 0.3, 0.2, True,
            {"approach", "grasp", "handoff"}),
        "wheel": Material(
            "wheel", "locomotion", 0.2, 0.1, True,
            {"approach", "carry", "navigate"}),
        "leg": Material(
            "leg", "locomotion", 0.7, 0.3, True,
            {"approach", "navigate"}),
    }


def random_world(rng: np.random.Generator,
                 occluded_p: float = 0.05) -> Dict[str, Any]:
    return {
        "on_table": bool(rng.random() < 0.5),
        "target_in_reach": bool(rng.random() < 0.5),
        "in_hand": bool(rng.random() < 0.3),
        "at_goal": bool(rng.random() < 0.5),
        "handoff_ready": bool(rng.random() < 0.3),
        "fragile": bool(rng.random() < 0.4),
        "occluded": bool(rng.random() < occluded_p),
        "ood": False,
    }


def demo() -> None:
    print("=" * 78)
    print("[1] 共形校准：视觉谓词预测集覆盖率（目标 1-alpha=0.90）")
    rng = np.random.default_rng(123)
    calib_worlds = [random_world(rng) for _ in range(1000)]
    test_worlds = [random_world(rng) for _ in range(1200)]
    vision = VisionEncoder(seed=7)
    vision.calibrate(calib_worlds, alpha=0.10)
    cov, per_atom = vision.empirical_coverage(test_worlds)
    print(f"  marginal_coverage={cov:.3f} "
          f"min_atom={min(per_atom.values()):.3f} "
          f"thresholds_sample={ {k: round(v, 3) for k, v in list(vision.thresholds.items())[:2]} }")

    print("=" * 78)
    print("[2] LLM 符号编译：幻觉技能被类型检查拒绝并重采样")
    mats = build_materials()
    affect = Affect("anxious", 0.7)
    compiler = LLMPlanCompiler(mats)
    plan, rejected = compiler.compile_checked(
        "把易碎杯子从桌上抓取并搬运到目标位置后交给用户",
        affect, injected_bug="unknown_skill")
    print(f"  rejected_attempts={rejected} n_chunks={len(plan.chunks)} "
          f"types={[c.chunk_type for c in plan.chunks]}")
    plan2, rej2 = compiler.compile_checked(
        "把易碎杯子从桌上抓取并搬运到目标位置后交给用户",
        affect, injected_bug=None)
    sig1, sig2 = LLMPlanCompiler.plan_signature(plan), LLMPlanCompiler.plan_signature(plan2)
    print(f"  second_compile_rejected={rej2} signature_match={sig1 == sig2}")

    print("=" * 78)
    print("[3] 跨模态一致性门：正常 / 幻觉前置 / 遮挡不确定 / OOD")
    ctrl = CVLController(mats, affect, seed=11)
    ctrl.vision.calibrate(calib_worlds, alpha=0.10)
    base_world = {
        "on_table": True, "target_in_reach": True, "in_hand": False,
        "at_goal": False, "handoff_ready": False, "fragile": True,
        "occluded": False, "ood": False,
    }
    chunk_grasp = plan.chunks[1]
    for label, world in [
        ("valid", dict(base_world)),
        ("hallucinated_on_table_false", {**base_world, "on_table": False}),
        ("occluded", {**base_world, "occluded": True}),
        ("ood", {**base_world, "lighting_ood": True}),
    ]:
        obs = ctrl.vision.observe(world)
        gr = ctrl.gate.evaluate(obs, chunk_grasp.pre)
        dec = ctrl.active.decide(gr, world, affect, 1, 1)
        print(f"  {label:<28s} gate={gr.status:<7s} "
              f"active={dec.action:<8s} detail={gr.detail}")

    print("=" * 78)
    print("[4] 完整 episode：视觉失败触发当前块回滚，已通过块保留")
    world = {
        "on_table": True, "target_in_reach": False, "in_hand": False,
        "at_goal": False, "handoff_ready": False, "fragile": True,
        "occluded": False, "ood": False,
    }
    res = ctrl.run_episode(
        "把易碎杯子从桌上抓取并搬运到目标位置后交给用户",
        world, fail_chunk_idx=1)
    print(f"  success={res['success']} passed={res['passed']}/{res['n_chunks']} "
          f"materials={res['materials']}")
    for tr in res["trace"]:
        print(f"  {tr.chunk:<16s} action={tr.action:<7s} "
              f"mat={str(tr.material):<14s} pre={tr.gate_pre:<7s} "
              f"post={tr.gate_post:<8s} rollback={tr.rollback}")
    rollbacks = sum(1 for tr in res["trace"] if tr.rollback)
    print(f"  rollbacks={rollbacks} (仅当前块回滚，前序块已提交)")

    print("=" * 78)
    print("[5] FTO 材料硬约束与指令泛化签名复用")
    sel = MaterialSelector(mats)
    mat, cost, blocked = sel.select(
        "carry", {"slope_deg": 5, "roughness": 0.2, "arm_reach": 0.2,
                  "speed_norm": 0.4, "battery": 0.9}, affect)
    print(f"  carry selected={mat.name} cost={cost:.3f} "
          f"fto_blocked={blocked}")
    p_a = LLMPlanCompiler(mats)._raw_compile(
        "把易碎杯子搬运并交接给用户", affect)
    p_b = LLMPlanCompiler(mats)._raw_compile(
        "请将脆杯子从桌面拿到目标并递交", affect)
    same = LLMPlanCompiler.plan_signature(p_a) == LLMPlanCompiler.plan_signature(p_b)
    print(f"  paraphrase_signature_reuse={same} "
          f"n_chunks={len(p_a.chunks)}/{len(p_b.chunks)}")
    print("=" * 78)


if __name__ == "__main__":
    demo()
