from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Set, Tuple
import numpy as np


# ==================== 1. 手势 -> 事件 的信念转导 ====================

@dataclass
class GestureObservation:
    label: str
    confidence: float
    affect_hint: Optional[str] = None
    timestamp: float = 0.0


# 手势语义 -> 第 1/2 轮事件自动机事件；可按任务/人像配置
DEFAULT_GESTURE_EVENT_MAP: Dict[str, str] = {
    "point": "reach_target",
    "pinch": "grasp_success",
    "fist": "carry_complete",
    "thumb_up": "place_ok",
    "wave": "handoff_complete",
    "open_palm": "release_ok",
}


class GestureEventTransducer:
    """H: 手势观测流 -> (事件, 置信度) 流。

    使用置信度阈值 + 连续帧迟滞（hysteresis）+ 冷却去抖，抑制误识别
    导致的块边界错位；同时以指数滑动平均维护人像/情感后验。
    """

    def __init__(
        self,
        event_map: Optional[Dict[str, str]] = None,
        min_confidence: float = 0.6,
        min_frames: int = 2,
        cooldown: float = 0.3,
        affect_alpha: float = 0.3,
        affect_prior: str = "calm",
    ):
        self.event_map = dict(event_map or DEFAULT_GESTURE_EVENT_MAP)
        self.min_confidence = min_confidence
        self.min_frames = min_frames
        self.cooldown = cooldown
        self.affect_alpha = affect_alpha
        self.label_buffer: List[str] = []
        self.last_emit_time = -1e9
        self.last_event: Optional[str] = None
        self.affect_scores: Dict[str, float] = {
            k: (1.0 if k == affect_prior else 0.0)
            for k in ("calm", "anxious", "excited", "fatigued")
        }

    @property
    def affect(self) -> str:
        return max(self.affect_scores, key=self.affect_scores.get)

    def affect_confidence(self) -> float:
        vals = sorted(self.affect_scores.values(), reverse=True)
        return float(vals[0]) if vals else 0.0

    def push(self, obs: GestureObservation) -> Optional[Tuple[str, float]]:
        if obs.confidence < self.min_confidence:
            self.label_buffer.clear()
            return None

        if obs.affect_hint and obs.affect_hint in self.affect_scores:
            for k in self.affect_scores:
                target = 1.0 if k == obs.affect_hint else 0.0
                self.affect_scores[k] += self.affect_alpha * (
                    target - self.affect_scores[k]
                )

        if not self.label_buffer or self.label_buffer[-1] != obs.label:
            self.label_buffer = [obs.label]
        else:
            self.label_buffer.append(obs.label)
        if len(self.label_buffer) < self.min_frames:
            return None

        if obs.timestamp - self.last_emit_time < self.cooldown:
            return None
        event = self.event_map.get(obs.label)
        if event is None:
            return None
        if event == self.last_event and obs.timestamp - self.last_emit_time < self.cooldown * 2:
            return None

        conf = min(1.0, obs.confidence * min(1.0, len(self.label_buffer) / self.min_frames))
        self.last_emit_time = obs.timestamp
        self.last_event = event
        self.label_buffer.clear()
        return event, float(conf)


# ==================== 2. Gazebo 数字孪生证书 ====================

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
class Certificate:
    """Gazebo 影子 rollout 给出的块-材料可行性证书。"""
    p_success: float
    margin: float
    residual_pred: float
    energy_pred: float
    seed: int = 0


class GazeboOracle:
    """抽象 Gazebo 桥：真实实现调用 gazebo_ros / 并行仿真器。"""

    def rollout_certificate(
        self,
        chunk_type: str,
        material: Material,
        state: Dict[str, Any],
        seed: int = 0,
    ) -> Certificate:
        raise NotImplementedError


class MockGazeboOracle(GazeboOracle):
    """无 Gazebo 守护进程时的可复现替代实现（用于单元自检）。"""

    def __init__(self, noise: float = 0.03, residual_scale: float = 0.05):
        self.noise = noise
        self.residual_scale = residual_scale

    def rollout_certificate(
        self,
        chunk_type: str,
        material: Material,
        state: Dict[str, Any],
        seed: int = 0,
    ) -> Certificate:
        rng = np.random.default_rng(seed)
        difficulty = (
            0.5 * float(state.get("roughness", 0.1))
            + 0.4 * float(state.get("slope_deg", 0.0)) / 30.0
            + 0.5 * float(state.get("fragile", 0.0))
            + 0.3 * float(state.get("collision", 0.0))
        )
        type_bias = {
            "grasp": -0.08,
            "carry": -0.04,
            "place": -0.06,
            "handoff": -0.10,
            "navigate": 0.04,
        }.get(chunk_type, 0.0)
        p = 0.92 - 0.25 * material.risk - 0.30 * difficulty + type_bias
        p = float(np.clip(p + rng.normal(0.0, self.noise), 0.01, 0.99))
        margin = float(np.clip(
            0.95 - 0.10 * difficulty - 0.25 * material.risk
            + rng.normal(0.0, self.noise), 0.0, 1.0
        ))
        residual = float(abs(rng.normal(0.0, self.residual_scale * (1.0 + difficulty))))
        energy = float(material.energy * (1.0 + 0.5 * float(state.get("speed_norm", 0.5))))
        return Certificate(p, margin, residual, energy, seed)


# ==================== 3. 块与自动机 ====================

@dataclass
class Chunk:
    name: str
    chunk_type: str
    verify: Callable[[Dict[str, Any]], bool]
    materials: List[Material]
    passed: bool = False
    confidence: float = 0.0
    selected_material: Optional[Material] = None
    certificate: Optional[Certificate] = None


class EventAutomaton:
    def __init__(
        self,
        states: List[str],
        start: str,
        accepts: Set[str],
        milestones: Set[str],
        transitions: Dict[Tuple[str, str], str],
    ):
        self.states = list(states)
        self.start = start
        self.accepts = accepts
        self.milestones = milestones | accepts
        self.transitions = transitions
        self.cur = start
        self.history = [start]

    def step(self, event: str) -> Optional[str]:
        key = (self.cur, event)
        if key in self.transitions:
            self.cur = self.transitions[key]
            self.history.append(self.cur)
            return self.cur
        return None

    def is_milestone(self, state: str) -> bool:
        return state in self.milestones

    def reset(self) -> None:
        self.cur = self.start
        self.history = [self.start]


class ChunkDecomposer:
    def __init__(self, automaton: EventAutomaton, material_lib: Dict[str, Material]):
        self.automaton = automaton
        self.material_lib = material_lib

    def decompose(self, events: List[str]) -> List[Chunk]:
        chunks: List[Chunk] = []
        buf: List[str] = []
        self.automaton.reset()
        idx = 0
        for ev in events:
            nxt = self.automaton.step(ev)
            if nxt is None:
                buf.append(ev)
                continue
            buf.append(ev)
            if self.automaton.is_milestone(nxt):
                chunks.append(self._make_chunk(idx, buf, nxt))
                buf = []
                idx += 1
        if buf:
            chunks.append(self._make_chunk(idx, buf, self.automaton.cur))
        return chunks

    def _make_chunk(self, idx: int, events: List[str], end_state: str) -> Chunk:
        ctype = self._infer_type(end_state, events)
        allowed = [
            m for m in self.material_lib.values()
            if ctype in m.applies_to or "any" in m.applies_to
        ]
        return Chunk(
            name=f"chunk_{idx}_{ctype}",
            chunk_type=ctype,
            verify=self._default_verify(ctype),
            materials=allowed,
        )

    @staticmethod
    def _infer_type(end_state: str, events: List[str]) -> str:
        s = (end_state + " " + " ".join(events)).lower()
        for key, ctype in (
            ("handoff", "handoff"), ("place", "place"), ("carry", "carry"),
            ("transport", "carry"), ("grasp", "grasp"), ("reach", "approach"),
            ("approach", "approach"), ("release", "release"),
        ):
            if key in s:
                return ctype
        return "navigate"

    @staticmethod
    def _default_verify(ctype: str) -> Callable[[Dict[str, Any]], bool]:
        def _v(w: Dict[str, Any]) -> bool:
            return {
                "grasp": w.get("grip_force_ok", False),
                "place": w.get("pose_and_force_ok", False),
                "handoff": w.get("handoff_ok", False),
                "carry": w.get("object_at_goal", False),
                "release": w.get("release_ok", False),
            }.get(ctype, w.get("target_in_reach", False))
        return _v


# ==================== 4. 集成控制器：手势驱动 + Gazebo 接地 ====================

class GaGeController:
    def __init__(
        self,
        material_lib: Dict[str, Material],
        automaton: EventAutomaton,
        oracle: GazeboOracle,
        transducer: Optional[GestureEventTransducer] = None,
        min_success_cert: float = 0.55,
        max_residual: float = 0.35,
        lambda_switch: float = 0.5,
    ):
        self.material_lib = material_lib
        self.automaton = automaton
        self.oracle = oracle
        self.transducer = transducer or GestureEventTransducer()
        self.decomposer = ChunkDecomposer(automaton, material_lib)
        self.min_success_cert = min_success_cert
        self.max_residual = max_residual
        self.lambda_switch = lambda_switch
        self.chunks: List[Chunk] = []
        self.chunk_idx = 0
        self.last_material: Optional[Material] = None
        self.pending_events: List[str] = []

    def feed_gesture(self, obs: GestureObservation) -> Optional[str]:
        emitted = self.transducer.push(obs)
        if emitted is None:
            return None
        event, _conf = emitted
        self.pending_events.append(event)
        return event

    def plan(self, events: Optional[List[str]] = None) -> List[Chunk]:
        evs = list(events or self.pending_events)
        self.chunks = self.decomposer.decompose(evs)
        self.chunk_idx = 0
        self.pending_events.clear()
        return self.chunks

    def current_chunk(self) -> Optional[Chunk]:
        return self.chunks[self.chunk_idx] if self.chunk_idx < len(self.chunks) else None

    def select_material(
        self, state: Dict[str, Any], affect: str = "calm"
    ) -> Tuple[Optional[Material], Optional[Certificate], float]:
        chunk = self.current_chunk()
        if chunk is None:
            return None, None, float("inf")
        margin_req = {"calm": 0.30, "anxious": 0.48, "excited": 0.38, "fatigued": 0.42}.get(affect, 0.30)
        best = (None, None, float("inf"))
        for m in chunk.materials:
            if not m.fto:
                continue
            cert = self.oracle.rollout_certificate(chunk.chunk_type, m, state, seed=self.chunk_idx)
            if cert.p_success < self.min_success_cert or cert.margin < margin_req:
                continue
            sw = self.last_material.switch_cost_to(m) if self.last_material else 0.0
            cost = cert.energy_pred + 2.0 * m.risk * (1.0 - cert.margin) + self.lambda_switch * sw
            if cost < best[2]:
                best = (m, cert, cost)
        if best[0] is not None:
            chunk.selected_material = best[0]
            chunk.certificate = best[1]
            self.last_material = best[0]
        return best

    def shadow_consistency(self, cert: Certificate, real_obs_residual: float) -> bool:
        """实机观测与 Gazebo 预测残差监控；超阈触发回滚/询问。"""
        return abs(real_obs_residual - cert.residual_pred) <= self.max_residual

    def verify_and_update(
        self, world: Dict[str, Any], real_obs_residual: float = 0.0
    ) -> bool:
        chunk = self.current_chunk()
        if chunk is None:
            return False
        cert = chunk.certificate
        if cert is not None and not self.shadow_consistency(cert, real_obs_residual):
            chunk.passed = False
            chunk.confidence = 0.0
            self.last_material = None
            return False
        ok = chunk.verify(world)
        chunk.passed = ok
        chunk.confidence = 1.0 if ok else 0.0
        if ok:
            self.chunk_idx += 1
        else:
            self.last_material = None
        return ok


# ==================== 5. 合成演示与自检 ====================

def build_default_materials() -> Dict[str, Material]:
    return {
        "soft_gripper": Material(
            "soft_gripper", "gripper", 0.4, 0.2, True,
            {"grasp", "handoff", "place", "any"},
            {"hard_gripper": 0.8, "magnetic_gripper": 0.6},
        ),
        "hard_gripper": Material(
            "hard_gripper", "gripper", 0.6, 0.4, True,
            {"grasp", "carry", "place", "any"},
            {"soft_gripper": 0.8, "magnetic_gripper": 0.5},
        ),
        "magnetic_gripper": Material(
            "magnetic_gripper", "gripper", 0.3, 0.3, False,
            {"carry", "place"},
            {"soft_gripper": 0.6, "hard_gripper": 0.5},
        ),
        "low_impedance": Material(
            "low_impedance", "impedance", 0.3, 0.2, True,
            {"grasp", "handoff", "place", "any"},
        ),
        "wheel": Material(
            "wheel", "locomotion", 0.2, 0.1, True, {"navigate", "carry"},
        ),
    }


def build_automaton() -> EventAutomaton:
    states = ["start", "reached", "grasped", "carried", "placed", "handed", "done"]
    return EventAutomaton(
        states=states,
        start="start",
        accepts={"done"},
        milestones={"reached", "grasped", "carried", "placed", "handed"},
        transitions={
            ("start", "reach_target"): "reached",
            ("reached", "grasp_success"): "grasped",
            ("grasped", "carry_complete"): "carried",
            ("carried", "place_ok"): "placed",
            ("placed", "handoff_complete"): "handed",
            ("handed", "release_ok"): "done",
        },
    )


def demo() -> None:
    mats = build_default_materials()
    oracle = MockGazeboOracle()
    tr = GestureEventTransducer()
    ctrl = GaGeController(mats, build_automaton(), oracle, tr)

    # 手势流：每类重复两帧以满足迟滞，并带情感提示
    raw = [
        ("point", 0.9, "anxious", 0.0),
        ("point", 0.9, "anxious", 0.1),
        ("pinch", 0.8, "anxious", 0.4),
        ("pinch", 0.85, "anxious", 0.5),
        ("fist", 0.9, None, 0.8),
        ("fist", 0.9, None, 0.9),
        ("thumb_up", 0.9, None, 1.2),
        ("thumb_up", 0.9, None, 1.3),
        ("wave", 0.85, None, 1.6),
        ("wave", 0.85, None, 1.7),
        ("open_palm", 0.9, None, 2.0),
        ("open_palm", 0.9, None, 2.1),
    ]
    emitted = []
    for label, conf, hint, t in raw:
        ev = ctrl.feed_gesture(GestureObservation(label, conf, hint, t))
        if ev:
            emitted.append(ev)
    print("[1] 手势->事件序列:", emitted)
    assert emitted == [
        "reach_target", "grasp_success", "carry_complete",
        "place_ok", "handoff_complete", "release_ok",
    ]

    chunks = ctrl.plan(emitted)
    print("[2] 分块:", [(c.name, c.chunk_type) for c in chunks])
    assert len(chunks) == 6

    world_seq = [
        {"target_in_reach": True, "roughness": 0.1, "fragile": 0.0},
        {"grip_force_ok": True, "roughness": 0.2, "fragile": 1.0},
        {"object_at_goal": True, "roughness": 0.2, "fragile": 1.0},
        {"pose_and_force_ok": True, "roughness": 0.2, "fragile": 1.0},
        {"handoff_ok": True, "roughness": 0.1, "fragile": 0.5},
        {"release_ok": True, "roughness": 0.0, "fragile": 0.0},
    ]
    used = []
    for w in world_seq:
        mat, cert, cost = ctrl.select_material(w, tr.affect)
        assert mat is not None and cert is not None
        assert mat.fto is True
        used.append(mat.name)
        ok = ctrl.verify_and_update(w, real_obs_residual=0.05)
        assert ok
    print("[3] 情感后验:", tr.affect, "选材序列:", used)
    assert "magnetic_gripper" not in used
    print("[4] 全部块通过, chunk_idx =", ctrl.chunk_idx)

    # 残差过大触发回滚自检
    ctrl2 = GaGeController(mats, build_automaton(), MockGazeboOracle(), GestureEventTransducer())
    ctrl2.plan(["reach_target", "grasp_success"])
    ctrl2.select_material({"roughness": 0.1}, "calm")
    ok = ctrl2.verify_and_update({"target_in_reach": True}, real_obs_residual=10.0)
    print("[5] 影子仿真残差超阈 -> 回滚:", ok is False, "idx =", ctrl2.chunk_idx)
    assert ok is False and ctrl2.chunk_idx == 0
    print("ALL CHECKS PASSED")


if __name__ == "__main__":
    demo()
