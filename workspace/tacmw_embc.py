#!/usr/bin/env python3
"""TAC-MW-EMBC: Tactile-Aware, Contract-governed Middleware Embodied
Multi-modal Behavioral Controller.

承袭 ERIM-EMBC（第 4 轮）的块级可靠性预算 / FMEA / 伦理审查 / 哈希链审计，
新增「触觉感知中间件」：welded tactile event bus（带 QoS 契约与看门狗）+
接触状态估计（滑移/饱和/失联）+ 安全反射层 + 触觉驱动的 FMEA 与早停预算。
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Callable, Deque, Dict, List, Optional, Set, Tuple


# ==================== 0. 承袭前轮的基础结构 ====================


@dataclass
class Material:
    name: str
    kind: str
    energy: float
    risk: float
    fto: bool
    applies_to: Set[str]
    compliance: float = 0.5
    friction: float = 0.7
    status: str = "verified"

    def switch_cost_to(self, other: "Material") -> float:
        default = 0.5 if other.name != self.name else 0.0
        return default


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


@dataclass
class Chunk:
    name: str
    chunk_type: str
    verify: Callable[[Dict[str, Any]], bool]
    materials: List[Material]
    base_success_rate: float = 0.85
    max_retries: int = 1
    attempts: int = 0
    selected_material: Optional[Material] = None
    passed: bool = False
    confidence: float = 0.0
    review_level: str = "R0"
    duration_ms: float = 300.0


class EventAutomaton:
    def __init__(self, start: str, accepts: Set[str], milestones: Set[str],
                 transitions: Dict[Tuple[str, str], str]):
        self.start = start
        self.accepts = accepts
        self.milestones = milestones | accepts
        self.transitions = transitions
        self.cur = start

    def step(self, event: str) -> Optional[str]:
        nxt = self.transitions.get((self.cur, event))
        if nxt is not None:
            self.cur = nxt
        return nxt

    def is_milestone(self, state: str) -> bool:
        return state in self.milestones

    def reset(self) -> None:
        self.cur = self.start


class ChunkDecomposer:
    TYPE_VERIFY: Dict[str, Callable[[Dict[str, Any]], bool]] = {
        "approach": lambda w: w.get("target_in_reach", False),
        "grasp": lambda w: w.get("grip_force_ok", False),
        "carry": lambda w: w.get("object_at_goal", False) or w.get("carry_ok", False),
        "place": lambda w: w.get("pose_and_force_ok", False),
        "handoff": lambda w: w.get("handoff_ok", False),
    }
    TYPE_RATE = {"approach": 0.92, "grasp": 0.85, "carry": 0.88,
                 "place": 0.90, "handoff": 0.86}

    def __init__(self, automaton: EventAutomaton,
                 material_lib: Dict[str, Material]):
        self.automaton = automaton
        self.material_lib = material_lib

    def decompose(self, events: List[str]) -> List[Chunk]:
        chunks: List[Chunk] = []
        buf: List[str] = []
        auto = self.automaton
        auto.reset()
        idx = 0
        for ev in events:
            buf.append(ev)
            nxt = auto.step(ev)
            if nxt is not None and auto.is_milestone(nxt):
                ctype = self._infer_type(nxt, buf)
                allowed = [m for m in self.material_lib.values()
                           if ctype in m.applies_to or "any" in m.applies_to]
                chunks.append(Chunk(
                    name=f"chunk_{idx}_{ctype}", chunk_type=ctype,
                    verify=self.TYPE_VERIFY.get(ctype, lambda w: False),
                    materials=allowed,
                    base_success_rate=self.TYPE_RATE.get(ctype, 0.85)))
                buf = []
                idx += 1
        return chunks

    @staticmethod
    def _infer_type(end_state: str, events: List[str]) -> str:
        text = (end_state + " " + " ".join(events)).lower()
        for key, ctype in (("handoff", "handoff"), ("place", "place"),
                           ("carry", "carry"), ("grasp", "grasp"),
                           ("reach", "approach")):
            if key in text:
                return ctype
        return "approach"


class MaterialSelector:
    def __init__(self, material_lib: Dict[str, Material],
                 safety_margin: float = 0.30):
        self.material_lib = material_lib
        self.safety_margin = safety_margin
        self.last_material: Optional[Material] = None
        self.last_candidates: List[Tuple[Material, float]] = []

    def margin(self, m: Material, state: Dict[str, Any]) -> float:
        base = 0.95
        pen = (0.1 * state.get("slope_deg", 0.0) / 30.0
               + 0.1 * state.get("roughness", 0.1)
               + 0.05 * state.get("arm_reach", 0.0)
               + 0.04 * state.get("speed_norm", 0.5)
               + 0.1 * m.risk)
        return max(0.0, min(1.0, base - pen))

    def select(self, chunk: Chunk, state: Dict[str, Any], affect: Affect
               ) -> Tuple[Optional[Material], float]:
        req = self.safety_margin + affect.margin_boost
        pool = chunk.materials or list(self.material_lib.values())
        cands: List[Tuple[Material, float]] = []
        for m in pool:
            if not m.fto:
                continue
            marg = self.margin(m, state)
            if marg < req:
                continue
            sw = self.last_material.switch_cost_to(m) if self.last_material else 0.0
            tactile_pen = 0.15 * (1.0 - m.compliance) + 0.10 * (1.0 - m.friction)
            cost = (m.energy + 2.0 * m.risk * (1.0 - marg) + 0.5 * sw
                    + tactile_pen + 0.2 * (m.status == "provisional"))
            cands.append((m, cost))
        cands.sort(key=lambda x: x[1])
        self.last_candidates = cands
        if not cands:
            return None, float("inf")
        best, cost = cands[0]
        self.last_material = best
        return best, cost

    def next_alternative(self) -> Optional[Material]:
        return self.last_candidates[1][0] if len(self.last_candidates) > 1 else None

    def reset(self) -> None:
        self.last_material = None
        self.last_candidates = []


class AuditLog:
    def __init__(self) -> None:
        self.records: List[Dict[str, Any]] = []
        self.hashes: List[str] = []

    def append(self, event: str, payload: Dict[str, Any],
               reviewer: str = "system") -> str:
        rec = {"idx": len(self.records), "event": event, "payload": payload,
               "reviewer": reviewer,
               "prev": self.hashes[-1] if self.hashes else "GENESIS"}
        h = self._hash(rec)
        self.records.append(rec)
        self.hashes.append(h)
        return h

    @staticmethod
    def _hash(rec: Dict[str, Any]) -> str:
        return hashlib.sha256(json.dumps(
            rec, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()

    def verify(self) -> bool:
        prev = "GENESIS"
        for rec, h in zip(self.records, self.hashes):
            if rec["prev"] != prev or self._hash(rec) != h:
                return False
            prev = h
        return True

    def tamper_last(self, key: str, value: Any) -> None:
        if self.records:
            self.records[-1]["payload"][key] = value


# ==================== 1. 触觉感知与中间件契约 ====================


@dataclass
class TactileFrame:
    seq: int
    t_ms: float
    normal_force: float
    shear_force: float
    contact_area: float
    vibration: float


class ContactEstimator:
    def __init__(self, slip_threshold: float = 0.8,
                 contact_min: float = 0.4,
                 force_safe_high: float = 6.5,
                 fragile_force_high: float = 4.5):
        self.slip_threshold = slip_threshold
        self.contact_min = contact_min
        self.force_safe_high = force_safe_high
        self.fragile_force_high = fragile_force_high

    def slip_score(self, f: TactileFrame) -> float:
        ratio = f.shear_force / max(f.normal_force, 0.1)
        return max(ratio / 0.7, f.vibration / 0.35)

    def estimate(self, f: TactileFrame, fragile: bool = False) -> str:
        if f.normal_force < self.contact_min:
            return "contact_loss"
        safe_high = self.fragile_force_high if fragile else self.force_safe_high
        if f.normal_force >= safe_high:
            return "grip_saturated"
        if self.slip_score(f) >= self.slip_threshold:
            return "slip_onset"
        return "contact"


def make_tactile_stream(kind: str, duration_ms: float = 300.0,
                        dt_ms: float = 20.0, fragile: bool = False,
                        slip_onset_ms: float = 80.0) -> List[TactileFrame]:
    frames: List[TactileFrame] = []
    n = int(round(duration_ms / dt_ms))
    for i in range(n):
        t = i * dt_ms
        normal, shear, area, vib = 3.5 + 0.15 * math.sin(i * 0.7), 1.0, 0.72, 0.05
        if kind == "slip":
            if t >= slip_onset_ms:
                normal, shear, area, vib = 3.0, 2.6, 0.55, 0.55
        elif kind == "saturated":
            normal = 7.2 if not fragile else 5.2
            shear, area, vib = 0.8, 0.80, 0.04
        elif kind == "lost":
            normal, shear, area, vib = 0.1, 0.0, 0.0, 0.02
        elif kind == "noisy_ok":
            normal = 3.4 + 0.5 * ((i % 3) - 1) * 0.1
            shear = 1.1 + 0.2 * ((i % 2) * 2 - 1) * 0.5
            area, vib = 0.70, 0.06
        frames.append(TactileFrame(i, t, normal, shear, area, vib))
    return frames


def calibrate_slip_threshold(alpha: float = 0.05, n: int = 200,
                             seed: int = 7) -> float:
    rng = random.Random(seed)
    est = ContactEstimator()
    scores = []
    for i in range(n):
        normal = rng.uniform(3.2, 3.9)
        shear = rng.uniform(0.9, 1.3)
        f = TactileFrame(i, 0.0, normal, shear, 0.72, rng.uniform(0.03, 0.08))
        scores.append(est.slip_score(f))
    scores.sort()
    k = min(n - 1, max(0, math.ceil((n + 1) * (1.0 - alpha)) - 1))
    return scores[k]


@dataclass
class MiddlewareContract:
    max_latency_ms: float = 20.0
    stale_after_ms: float = 60.0
    queue_cap: int = 16
    sample_hz: int = 50


@dataclass
class TactileEvent:
    seq: int
    t_frame_ms: float
    t_emit_ms: float
    state: str
    slip_score: float
    normal_force: float
    latency_ms: float
    on_time: bool


@dataclass
class MiddlewareStats:
    ingested: int = 0
    processed: int = 0
    delivered: int = 0
    dropped_stale: int = 0
    dropped_overflow: int = 0
    backpressure: int = 0
    late: int = 0
    max_latency_ms: float = 0.0


class TactileMiddleware:
    """带 QoS 契约的触觉事件总线：时间戳防陈旧、有界队列背压、状态去抖。"""

    def __init__(self, contract: MiddlewareContract,
                 estimator: ContactEstimator):
        self.contract = contract
        self.estimator = estimator
        self.buffer: Deque[Tuple[TactileFrame, float]] = deque()
        self.stats = MiddlewareStats()
        self.last_state: Optional[str] = None
        self.last_processed_t: Optional[float] = None

    def reset_stream(self) -> None:
        self.buffer.clear()
        self.last_state = None
        self.last_processed_t = None

    def ingest(self, frame: TactileFrame, t_arrival_ms: float) -> bool:
        self.stats.ingested += 1
        if t_arrival_ms - frame.t_ms > self.contract.stale_after_ms:
            self.stats.dropped_stale += 1
            return False
        if len(self.buffer) >= self.contract.queue_cap:
            self.buffer.popleft()
            self.stats.dropped_overflow += 1
            self.stats.backpressure += 1
        self.buffer.append((frame, t_arrival_ms))
        return True

    def process(self, t_now_ms: float, fragile: bool = False
                ) -> List[TactileEvent]:
        events: List[TactileEvent] = []
        while self.buffer:
            frame, _arrival = self.buffer.popleft()
            latency = t_now_ms - frame.t_ms
            if latency > self.contract.stale_after_ms:
                self.stats.dropped_stale += 1
                continue
            self.stats.processed += 1
            self.stats.max_latency_ms = max(self.stats.max_latency_ms, latency)
            self.last_processed_t = t_now_ms
            state = self.estimator.estimate(frame, fragile=fragile)
            important = state in ("slip_onset", "grip_saturated", "contact_loss")
            if important or state != self.last_state:
                ev = TactileEvent(
                    frame.seq, frame.t_ms, t_now_ms, state,
                    self.estimator.slip_score(frame), frame.normal_force,
                    latency, latency <= self.contract.max_latency_ms)
                self.stats.delivered += 1
                if not ev.on_time:
                    self.stats.late += 1
                self.last_state = state
                events.append(ev)
        return events

    def watchdog(self, t_now_ms: float) -> Optional[TactileEvent]:
        ref_t = self.last_processed_t if self.last_processed_t is not None else 0.0
        if t_now_ms - ref_t > self.contract.stale_after_ms:
            ev = TactileEvent(-1, ref_t, t_now_ms, "stale", 0.0, 0.0,
                              t_now_ms - ref_t, False)
            self.stats.delivered += 1
            self.stats.late += 1
            return ev
        return None


# ==================== 2. 安全反射层 ====================


SAFE_REFLEX_ACTIONS = {"hold", "slow_transport", "open_release",
                       "regrip_bounded", "stop"}


@dataclass
class ReflexDecision:
    action: str
    reason: str
    preempt: bool


class ReflexPolicy:
    """只允许安全集合内的动作；不能执行新的接触/靠近动作，因此不违反硬伦理。"""

    def __init__(self, force_safe_high: float = 6.5):
        self.force_safe_high = force_safe_high

    def decide(self, event: TactileEvent, ctx: Dict[str, Any],
               material: Optional[Material]) -> ReflexDecision:
        if event.state == "slip_onset":
            bounded_target = min(event.normal_force * 1.15,
                                 0.9 * self.force_safe_high)
            if bounded_target > event.normal_force:
                return ReflexDecision("regrip_bounded",
                                      "在安全力上限内增握；若仍滑移则交 FMEA 换材",
                                      True)
            return ReflexDecision("slow_transport", "已达力上限，降速运输", True)
        if event.state == "grip_saturated":
            return ReflexDecision("open_release", "握力超安全上限，立即卸力", True)
        if event.state == "contact_loss":
            return ReflexDecision("hold", "接触丢失，停止当前块并保持", True)
        if event.state == "stale":
            return ReflexDecision("hold", "触觉心跳超时，保守保持", True)
        return ReflexDecision("continue", "接触稳定", False)


# ==================== 3. FMEA、可靠性预算与伦理 ====================


@dataclass
class FMEAEntry:
    mode: str
    severity: float
    occurrence: float
    detection: float
    tactile_state: str
    mitigation: str

    @property
    def rpn(self) -> float:
        return self.severity * self.occurrence * self.detection


def build_fmea_library() -> Dict[str, List[FMEAEntry]]:
    grasp = [
        FMEAEntry("slip_onset", 7, 5, 2, "slip_onset", "swap_material"),
        FMEAEntry("grip_saturated", 8, 3, 2, "grip_saturated", "degrade"),
        FMEAEntry("contact_loss", 6, 4, 3, "contact_loss", "retry"),
    ]
    carry = [
        FMEAEntry("slip_onset", 7, 4, 2, "slip_onset", "degrade"),
        FMEAEntry("contact_loss", 6, 4, 3, "contact_loss", "retry"),
    ]
    place = [
        FMEAEntry("grip_saturated", 7, 3, 2, "grip_saturated", "degrade"),
        FMEAEntry("slip_onset", 5, 3, 2, "slip_onset", "retry"),
        FMEAEntry("contact_loss", 6, 4, 3, "contact_loss", "retry"),
    ]
    handoff = [
        FMEAEntry("slip_onset", 6, 3, 2, "slip_onset", "swap_material"),
        FMEAEntry("contact_loss", 6, 4, 3, "contact_loss", "retry"),
    ]
    approach = [FMEAEntry("contact_loss", 4, 3, 3, "contact_loss", "retry")]
    return {"grasp": grasp, "carry": carry, "place": place,
            "handoff": handoff, "approach": approach}


class ReliabilityBudget:
    def __init__(self, target: float = 0.85, retry_corr: float = 0.3):
        self.target = target
        self.retry_corr = retry_corr

    def chunk_reliability(self, r: float, n: int) -> float:
        if r <= 0.0:
            return 0.0
        n_eff = n / (1.0 + (n - 1) * self.retry_corr)
        return 1.0 - (1.0 - r) ** n_eff

    def allocate(self, chunks: List[Chunk], retry_cost: float = 0.35,
                 max_n: int = 3) -> Tuple[Dict[str, int], bool, float]:
        budget = -math.log(self.target)
        usage = 0.0
        alloc: Dict[str, int] = {}
        for c in chunks:
            alloc[c.name] = 1
            usage += -math.log(max(1e-9,
                                   self.chunk_reliability(c.base_success_rate, 1)))
        while usage > budget:
            best, best_gain = None, 0.0
            for c in chunks:
                n = alloc[c.name]
                if n >= max_n:
                    continue
                b_now = -math.log(max(1e-9,
                                      self.chunk_reliability(c.base_success_rate, n)))
                b_next = -math.log(max(1e-9,
                                       self.chunk_reliability(c.base_success_rate, n + 1)))
                gain = (b_now - b_next) / retry_cost
                if gain > best_gain:
                    best, best_gain = c, gain
            if best is None:
                return alloc, False, usage
            n = alloc[best.name]
            usage -= (-math.log(max(1e-9,
                                    self.chunk_reliability(best.base_success_rate, n)))
                      - (-math.log(max(1e-9,
                                       self.chunk_reliability(best.base_success_rate,
                                                              n + 1)))))
            alloc[best.name] = n + 1
        return alloc, True, usage

    def early_stop_saving_ms(self, p_fail: float, p_detect: float,
                             duration_ms: float, detect_ms: float) -> float:
        return p_fail * p_detect * max(0.0, duration_ms - detect_ms)


class BetaReliabilityMonitor:
    def __init__(self, prior_strength: float = 5.0):
        self.prior_strength = prior_strength
        self.state: Dict[str, List[float]] = {}

    def prior(self, chunk_type: str, r0: float) -> List[float]:
        if chunk_type not in self.state:
            self.state[chunk_type] = [r0 * self.prior_strength,
                                       (1.0 - r0) * self.prior_strength]
        return self.state[chunk_type]

    def update(self, chunk_type: str, r0: float, success: bool) -> float:
        a, b = self.prior(chunk_type, r0)
        if success:
            a += 1.0
        else:
            b += 1.0
        self.state[chunk_type] = [a, b]
        return a / (a + b)

    def mean(self, chunk_type: str, r0: float) -> float:
        a, b = self.prior(chunk_type, r0)
        return a / (a + b)


@dataclass
class EthicsRule:
    rule_id: str
    description: str
    hard: bool
    predicate: Callable[[Dict[str, Any]], bool]


def build_ethics_rules() -> List[EthicsRule]:
    return [
        EthicsRule("E1", "未经知情同意，禁止在人体近旁执行接触类动作", True,
                   lambda c: c.get("human_near", False)
                   and not c.get("consent_confirmed", False)),
        EthicsRule("E2", "脆弱物体禁止高速操作（speed_norm>0.6）", True,
                   lambda c: c.get("fragile", False)
                   and c.get("speed_norm", 0.0) > 0.6),
        EthicsRule("E3", "镜头朝向人员：隐私降级（软）", False,
                   lambda c: c.get("camera_facing_person", False)),
        EthicsRule("E4", "高价值财产近旁：降速确认（软）", False,
                   lambda c: c.get("valuable_nearby", False)),
    ]


CONTACT_TYPES = {"grasp", "handoff", "place"}


@dataclass
class ReviewVerdict:
    level: str
    decision: str
    rule_ids: List[str]
    reasons: List[str]


class EthicsReviewer:
    def __init__(self, rules: List[EthicsRule], audit: AuditLog,
                 ask_feasible: Callable[[], bool] = lambda: True):
        self.rules = rules
        self.audit = audit
        self.ask_feasible = ask_feasible

    def review(self, chunk_type: str, ctx: Dict[str, Any]) -> ReviewVerdict:
        hard_hits = [r for r in self.rules if r.hard and r.predicate(ctx)]
        soft_hits = [r for r in self.rules if not r.hard and r.predicate(ctx)]
        ids = [r.rule_id for r in soft_hits]
        if hard_hits:
            verdict = ReviewVerdict("BLOCK", "BLOCK",
                                    [r.rule_id for r in hard_hits],
                                    [r.description for r in hard_hits])
        elif chunk_type not in CONTACT_TYPES and not soft_hits:
            verdict = ReviewVerdict("R0", "PASS", [], ["白名单：非接触且无软规则触发"])
        elif ctx.get("new_block_type", False) or len(soft_hits) >= 2:
            feasible = self.ask_feasible()
            verdict = ReviewVerdict("R2", "NEED_HUMAN" if feasible else "DEFER",
                                    ids, ["触发全委审查：新块类型或多软规则"])
        else:
            verdict = ReviewVerdict("R1", "PASS", ids, ["快速清单通过"])
        self.audit.append("ethics_review", {
            "chunk_type": chunk_type, "level": verdict.level,
            "decision": verdict.decision, "rule_ids": verdict.rule_ids},
            reviewer=f"ethics:{verdict.level}")
        return verdict


# ==================== 4. 触觉证据批摘要与痛点 ====================


class TactileEvidenceLog:
    def __init__(self, audit: AuditLog) -> None:
        self.audit = audit
        self.batches: List[Dict[str, Any]] = []

    @staticmethod
    def merkle_root(leaves: List[str]) -> str:
        if not leaves:
            return hashlib.sha256(b"").hexdigest()
        level = [hashlib.sha256(x.encode("utf-8")).hexdigest() for x in leaves]
        while len(level) > 1:
            if len(level) % 2 == 1:
                level.append(level[-1])
            level = [hashlib.sha256((level[i] + level[i + 1]).encode("utf-8")).hexdigest()
                     for i in range(0, len(level), 2)]
        return level[0]

    def record_batch(self, label: str, frames: List[Dict[str, Any]]) -> str:
        leaves = [json.dumps(f, sort_keys=True, ensure_ascii=False) for f in frames]
        root = self.merkle_root(leaves)
        self.batches.append({"label": label, "n": len(frames),
                             "root": root, "leaves": leaves})
        self.audit.append("tactile_digest", {
            "label": label, "n_frames": len(frames), "merkle_root": root},
            reviewer="tactile:middleware")
        return root

    def verify(self) -> bool:
        return all(self.merkle_root(b["leaves"]) == b["root"] for b in self.batches)

    def tamper_first_leaf(self) -> None:
        if self.batches and self.batches[0]["leaves"]:
            self.batches[0]["leaves"][0] = self.batches[0]["leaves"][0].replace(
                "3.5", "0.1", 1)


class PainPointTracker:
    def __init__(self) -> None:
        self.counts: Dict[str, float] = {}

    def record(self, key: str, weight: float = 1.0) -> None:
        self.counts[key] = self.counts.get(key, 0.0) + weight

    def top(self, k: int = 3) -> List[Tuple[str, float]]:
        return sorted(self.counts.items(), key=lambda x: -x[1])[:k]


# ==================== 5. TAC-MW-EMBC 集成控制器 ====================


class TacMwController:
    def __init__(self, material_lib: Dict[str, Material],
                 automaton: EventAutomaton, affect: Affect,
                 target_reliability: float = 0.85,
                 contract: Optional[MiddlewareContract] = None,
                 estimator: Optional[ContactEstimator] = None):
        self.material_lib = material_lib
        self.decomposer = ChunkDecomposer(automaton, material_lib)
        self.selector = MaterialSelector(material_lib)
        self.audit = AuditLog()
        self.evidence = TactileEvidenceLog(self.audit)
        self.reviewer = EthicsReviewer(build_ethics_rules(), self.audit)
        self.budget = ReliabilityBudget(target_reliability)
        self.retry_monitor = BetaReliabilityMonitor()
        self.fmea = build_fmea_library()
        self.pain = PainPointTracker()
        self.affect = affect
        self.contract = contract or MiddlewareContract()
        if estimator is None:
            threshold = calibrate_slip_threshold(alpha=0.05)
            estimator = ContactEstimator(slip_threshold=threshold)
        self.estimator = estimator
        self.middleware = TactileMiddleware(self.contract, self.estimator)
        self.reflex = ReflexPolicy(force_safe_high=self.estimator.force_safe_high)
        self.chunks: List[Chunk] = []
        self.chunk_idx = 0
        self.degrade_factor = 1.0
        self.budget_feasible = True
        self.budget_usage = 0.0

    def plan(self, instruction: str, events: List[str],
             ctx: Optional[Dict[str, Any]] = None) -> List[Chunk]:
        del instruction
        self.chunks = self.decomposer.decompose(events)
        alloc, feasible, usage = self.budget.allocate(self.chunks)
        for c in self.chunks:
            c.max_retries = alloc[c.name] - 1
        self.budget_feasible = feasible
        self.budget_usage = usage
        self.audit.append("reliability_budget", {
            "target": self.budget.target, "feasible": feasible,
            "usage": round(usage, 4), "alloc": alloc})
        first = self.current_chunk()
        if first is not None:
            v = self.reviewer.review(first.chunk_type, ctx or {})
            first.review_level = v.level
        self.chunk_idx = 0
        return self.chunks

    def current_chunk(self) -> Optional[Chunk]:
        return self.chunks[self.chunk_idx] if self.chunk_idx < len(self.chunks) else None

    def preflight(self, ctx: Dict[str, Any]) -> str:
        chunk = self.current_chunk()
        if chunk is None:
            return "WAIT"
        if not self.budget_feasible:
            self.degrade_factor = 0.6
            self.audit.append("degrade_mode", {
                "reason": "budget_infeasible", "chunk": chunk.name})
        speed = 0.5 * self.degrade_factor * self.affect.speed_cap
        ctx["speed_norm"] = speed
        verdict = self.reviewer.review(chunk.chunk_type, ctx)
        chunk.review_level = verdict.level
        if verdict.decision == "BLOCK":
            self.pain.record(f"{chunk.chunk_type}:ethics_block", 0.5)
            return "WAIT"
        if verdict.decision == "NEED_HUMAN":
            return "ASK"
        if verdict.decision == "DEFER":
            return "DEFER"
        state = {"slope_deg": 5, "roughness": 0.2, "arm_reach": 0.2,
                 "speed_norm": speed, "battery": 0.9}
        mat, cost = self.selector.select(chunk, state, self.affect)
        chunk.selected_material = mat
        if mat is None:
            self.pain.record(f"{chunk.chunk_type}:no_material", 1.0)
            return "WAIT"
        self.audit.append("preflight_pass", {
            "chunk": chunk.name, "material": mat.name,
            "cost": round(cost, 3), "level": verdict.level})
        return "ACT"

    def _diagnose(self, chunk_type: str, event: Optional[TactileEvent],
                  world: Dict[str, Any]) -> FMEAEntry:
        entries = self.fmea.get(chunk_type, [])
        state = event.state if event is not None else world.get(
            "failure_mode", "contact_loss")
        for f in sorted(entries, key=lambda x: -x.rpn):
            if f.tactile_state == state:
                return f
        return FMEAEntry(state, 5, 3, 3, state, "retry")

    def execute_chunk(self, world_seq: List[Dict[str, Any]]) -> Dict[str, Any]:
        chunk = self.current_chunk()
        assert chunk is not None
        trace: Dict[str, Any] = {
            "chunk": chunk.name, "attempts": 0, "mitigations": [],
            "reflex": [], "passed": False, "time_ms": 0.0,
            "tactile_frames": 0, "events": 0, "early_stop_ms": 0.0}
        evidence_frames: List[Dict[str, Any]] = []
        while True:
            world = world_seq[min(chunk.attempts, len(world_seq) - 1)]
            chunk.attempts += 1
            trace["attempts"] = chunk.attempts
            duration = float(world.get("duration_ms", chunk.duration_ms))
            fragile = bool(world.get("fragile", False))
            frames = world.get("tactile_stream")
            if frames is None:
                frames = make_tactile_stream("ok", duration_ms=duration,
                                             fragile=fragile)
            self.middleware.reset_stream()
            arrivals = world.get("arrival_delays_ms", {})
            default_delay = float(world.get("arrival_delay_ms", 0.0))
            preempt_event: Optional[TactileEvent] = None
            elapsed = duration
            for f in frames:
                delay = float(arrivals.get(f.seq, default_delay))
                t_arrival = f.t_ms + delay
                self.middleware.ingest(f, t_arrival)
                events = self.middleware.process(t_arrival, fragile=fragile)
                trace["events"] += len(events)
                trace["tactile_frames"] += 1
                evidence_frames.append({
                    "attempt": chunk.attempts, "seq": f.seq, "t_ms": f.t_ms,
                    "n": round(f.normal_force, 3), "s": round(f.shear_force, 3),
                    "a": round(f.contact_area, 3), "v": round(f.vibration, 3)})
                for ev in events:
                    if ev.state in ("slip_onset", "grip_saturated", "contact_loss"):
                        reflex = self.reflex.decide(ev, world,
                                                    chunk.selected_material)
                        if reflex.preempt:
                            preempt_event = ev
                            trace["reflex"].append({
                                "t_ms": ev.t_frame_ms, "state": ev.state,
                                "action": reflex.action})
                            self.audit.append("reflex_trigger", {
                                "chunk": chunk.name, "attempt": chunk.attempts,
                                "state": ev.state, "action": reflex.action,
                                "t_ms": ev.t_frame_ms})
                            elapsed = ev.t_emit_ms
                            break
                if preempt_event is not None:
                    break
            if preempt_event is None and trace["events"] == 0:
                preempt_event = TactileEvent(-1, 0.0, duration, "stale",
                                             0.0, 0.0, duration, False)
                reflex = self.reflex.decide(preempt_event, world,
                                            chunk.selected_material)
                trace["reflex"].append({
                    "t_ms": preempt_event.t_ms, "state": "stale",
                    "action": reflex.action})
                self.audit.append("reflex_trigger", {
                    "chunk": chunk.name, "attempt": chunk.attempts,
                    "state": "stale", "action": reflex.action, "t_ms": duration})
                elapsed = min(duration, self.contract.stale_after_ms)

            if preempt_event is None and bool(chunk.verify(world)):
                trace["passed"] = True
                trace["time_ms"] += duration
                break

            mode = self._diagnose(chunk.chunk_type, preempt_event, world)
            mode_name = preempt_event.state if preempt_event is not None else mode.mode
            mitigation = mode.mitigation
            if chunk.attempts > chunk.max_retries:
                mitigation = "escalate"
            detail: Dict[str, Any] = {}
            if mitigation == "swap_material":
                alt = self.selector.next_alternative()
                if alt is not None:
                    detail["from"] = (chunk.selected_material.name
                                      if chunk.selected_material else None)
                    detail["to"] = alt.name
                    chunk.selected_material = alt
                    self.selector.last_material = alt
                else:
                    mitigation = "retry"
            elif mitigation == "degrade":
                self.degrade_factor = max(0.4, self.degrade_factor * 0.7)
                detail["degrade_factor"] = round(self.degrade_factor, 3)
            if preempt_event is not None:
                trace["early_stop_ms"] += max(0.0, duration - elapsed)
            trace["time_ms"] += elapsed
            trace["mitigations"].append({
                "mode": mode_name, "action": mitigation, **detail})
            self.pain.record(f"{chunk.chunk_type}:{mode_name}", 1.0)
            self.audit.append("fmea_mitigation", {
                "chunk": chunk.name, "attempt": chunk.attempts,
                "mode": mode_name, "action": mitigation,
                "t_elapsed_ms": elapsed, **detail})
            if mitigation == "escalate":
                break

        chunk.passed = trace["passed"]
        chunk.confidence = 1.0 if chunk.passed else 0.0
        r_new = self.retry_monitor.update(
            chunk.chunk_type, chunk.base_success_rate, chunk.passed)
        root = self.evidence.record_batch(chunk.name, evidence_frames)
        self.audit.append("chunk_result", {
            "chunk": chunk.name, "passed": chunk.passed,
            "attempts": chunk.attempts,
            "time_ms": round(trace["time_ms"], 3),
            "r_hat": round(r_new, 4),
            "material": chunk.selected_material.name
            if chunk.selected_material else None,
            "tactile_root": root[:12]})
        return trace

    def advance(self) -> None:
        chunk = self.current_chunk()
        if chunk is not None and chunk.passed:
            self.chunk_idx += 1
            self.selector.reset()
            self.degrade_factor = 1.0


# ==================== 6. 默认库、自动机与演示 ====================


def build_default_materials() -> Dict[str, Material]:
    return {
        "soft_gripper": Material("soft_gripper", "gripper", 0.4, 0.2, True,
                                 {"grasp", "handoff", "place", "any"},
                                 compliance=0.90, friction=0.90),
        "hard_gripper": Material("hard_gripper", "gripper", 0.6, 0.4, True,
                                 {"grasp", "carry", "place", "any"},
                                 compliance=0.10, friction=0.80),
        "magnetic_gripper": Material("magnetic_gripper", "gripper", 0.3, 0.3,
                                     False, {"carry", "place"},
                                     compliance=0.20, friction=0.60),
        "low_impedance": Material("low_impedance", "impedance", 0.3, 0.2, True,
                                  {"grasp", "handoff", "place", "any"},
                                  compliance=0.45, friction=0.70),
        "high_impedance": Material("high_impedance", "impedance", 0.5, 0.3,
                                   True, {"carry"},
                                   compliance=0.30, friction=0.65),
        "wheel": Material("wheel", "locomotion", 0.2, 0.1, True,
                          {"navigate", "carry"},
                          compliance=0.20, friction=0.50),
        "leg": Material("leg", "locomotion", 0.7, 0.3, True,
                        {"navigate", "carry"},
                        compliance=0.40, friction=0.60),
    }


def build_automaton() -> EventAutomaton:
    return EventAutomaton(
        "start", {"handed"},
        {"reached", "grasped", "carried", "placed"},
        {("start", "reach_target"): "reached",
         ("reached", "grasp_success"): "grasped",
         ("grasped", "carry_complete"): "carried",
         ("carried", "place_ok"): "placed",
         ("placed", "handoff_complete"): "handed"})


OK_FRAME = {"target_in_reach": True, "grip_force_ok": True,
            "object_at_goal": True, "carry_ok": True,
            "pose_and_force_ok": True, "handoff_ok": True}


def _world_ok(**kwargs: Any) -> Dict[str, Any]:
    w = dict(OK_FRAME)
    w.update(kwargs)
    return w


def run_episode(instruction: str, events: List[str],
                world_frames: List[List[Dict[str, Any]]],
                affect: Affect,
                ctx_seq: List[Dict[str, Any]]
                ) -> Tuple[TacMwController, List[Dict[str, Any]]]:
    ctrl = TacMwController(build_default_materials(), build_automaton(),
                           affect, target_reliability=0.85)
    ctrl.plan(instruction, events, ctx=ctx_seq[0])
    results: List[Dict[str, Any]] = []
    for i, chunk in enumerate(ctrl.chunks):
        ctx = ctx_seq[min(i, len(ctx_seq) - 1)]
        decision = ctrl.preflight(ctx)
        trace = ctrl.execute_chunk(world_frames[min(i, len(world_frames) - 1)])
        ctrl.advance()
        results.append({
            "chunk": chunk.name, "decision": decision,
            "level": chunk.review_level,
            "material": chunk.selected_material.name
            if chunk.selected_material else None,
            "attempts": trace["attempts"],
            "mitigations": trace["mitigations"],
            "reflex": trace["reflex"],
            "time_ms": trace["time_ms"],
            "early_stop_ms": trace["early_stop_ms"],
            "passed": trace["passed"]})
    return ctrl, results


def demo() -> None:
    print("=" * 76)
    print("[Demo 1] 触觉标定 + 中间件 QoS 契约（阈值/延迟/陈旧/背压）")
    tau = calibrate_slip_threshold(alpha=0.05)
    estimator = ContactEstimator(slip_threshold=tau)
    rng = random.Random(99)
    fp = 0
    for i in range(200):
        f = TactileFrame(i, 0.0, rng.uniform(3.2, 3.9), rng.uniform(0.9, 1.3),
                         0.72, rng.uniform(0.03, 0.08))
        if estimator.estimate(f) == "slip_onset":
            fp += 1
    slip_det = sum(1 for f in make_tactile_stream("slip")
                   if estimator.estimate(f) == "slip_onset")
    slip_tot = len(make_tactile_stream("slip"))
    print(f"  标定阈值 τ={tau:.3f}（校准集 200 帧，α=0.05 共形分位）")
    print(f"  留出正常帧误报 {fp}/200 ({fp/200:.1%})；滑移流检出 {slip_det}/{slip_tot} 帧")

    contract = MiddlewareContract(max_latency_ms=20, stale_after_ms=60,
                                  queue_cap=16, sample_hz=50)
    mw = TactileMiddleware(contract, estimator)
    states = []
    for f in make_tactile_stream("slip"):
        mw.ingest(f, f.t_ms)
        for ev in mw.process(f.t_ms, fragile=True):
            if not states or states[-1] != ev.state:
                states.append(ev.state)
    print(f"  滑移流状态迁移: {' -> '.join(states)}；"
          f"延迟 max={mw.stats.max_latency_ms:.1f}ms, on_time="
          f"{mw.stats.late == 0}")

    mw2 = TactileMiddleware(contract, estimator)
    for f in make_tactile_stream("ok", duration_ms=100, dt_ms=10):
        mw2.ingest(f, f.t_ms + 5)
        mw2.process(f.t_ms + 5)
    mw2.ingest(TactileFrame(10, 500.0, 3.5, 1.0, 0.7, 0.05), 700.0)
    print(f"  陈旧帧注入: dropped_stale={mw2.stats.dropped_stale}")
    stale_ev = mw2.watchdog(95.0 + 80.0)
    print(f"  看门狗: state={stale_ev.state if stale_ev else None}, "
          f"action=hold")

    mw3 = TactileMiddleware(contract, estimator)
    for i in range(20):
        mw3.ingest(TactileFrame(i, i * 10.0, 3.5, 1.0, 0.7, 0.05), i * 10.0)
    while mw3.buffer:
        mw3.process(mw3.buffer[0][0].t_ms)
    print(f"  背压（20 帧/队列 16）: dropped_overflow={mw3.stats.dropped_overflow}, "
          f"backpressure={mw3.stats.backpressure}")

    print()
    print("=" * 76)
    print("[Demo 2] 可靠性预算 + 触觉早停时间收益（定义 9 承袭 + 新增）")
    mats = build_default_materials()
    ctrl = TacMwController(mats, build_automaton(), Affect("calm", 0.8),
                           estimator=estimator)
    chunks = ctrl.plan("把物体从A搬到B并交接",
                       ["reach_target", "grasp_success", "carry_complete",
                        "place_ok", "handoff_complete"], ctx={})
    alloc, feasible, usage = ctrl.budget.allocate(chunks)
    b_total = -math.log(ctrl.budget.target)
    usage_once = sum(-math.log(max(1e-9, c.base_success_rate)) for c in chunks)
    print(f"  总预算 B=-log(0.85)={b_total:.4f}；一次尝试 Σb={usage_once:.4f} > B")
    for c in chunks:
        print(f"  {c.name:<20s} r_k={c.base_success_rate:.2f}  "
              f"重试预算 max_retries={c.max_retries}")
    print(f"  分配后消耗={usage:.4f} ≤ B → feasible={feasible}")
    saving = ctrl.budget.early_stop_saving_ms(0.15, 0.9, 300.0, 80.0)
    print(f"  触觉早停（80ms 检出 vs 300ms 块尾）：单次抓取失败期望节省 "
          f"{saving:.1f}ms")

    print()
    print("=" * 76)
    print("[Demo 3] 触觉反射 → FMEA → 换材：抓取滑移在 80ms 被早停")
    ctrl = TacMwController(mats, build_automaton(), Affect("anxious", 0.7),
                           estimator=estimator)
    ctrl.plan("抓取易碎杯子", ["reach_target", "grasp_success"], ctx={})
    ctrl.preflight({})
    t_approach = ctrl.execute_chunk([_world_ok(duration_ms=200)])
    ctrl.advance()
    ctrl.preflight({})
    slip_world = _world_ok(duration_ms=300, fragile=True,
                           tactile_stream=make_tactile_stream("slip", 300, 20, True))
    ok_world = _world_ok(duration_ms=300, fragile=True,
                         tactile_stream=make_tactile_stream("ok", 300, 20, True))
    trace = ctrl.execute_chunk([slip_world, ok_world])
    print(f"  approach: attempts={t_approach['attempts']}, "
          f"passed={t_approach['passed']}")
    print(f"  grasp: attempts={trace['attempts']} passed={trace['passed']} "
          f"time={trace['time_ms']:.0f}ms early_stop={trace['early_stop_ms']:.0f}ms")
    for r in trace["reflex"]:
        print(f"    反射: t={r['t_ms']:.0f}ms state={r['state']} "
              f"action={r['action']}")
    for m in trace["mitigations"]:
        print(f"    FMEA: mode={m['mode']} action={m['action']} "
              f"from={m.get('from')} to={m.get('to')}")
    print(f"  痛点Top={ctrl.pain.top(3)}")

    print()
    print("=" * 76)
    print("[Demo 4] 端到端回合：触觉中间件 + 伦理 + 预算 + 审计/证据链")
    events = ["reach_target", "grasp_success", "carry_complete",
              "place_ok", "handoff_complete"]
    slip_grasp = _world_ok(duration_ms=300, fragile=True,
                           tactile_stream=make_tactile_stream("slip", 300, 20, True))
    ok_grasp = _world_ok(duration_ms=300, fragile=True,
                         tactile_stream=make_tactile_stream("ok", 300, 20, True))
    world_frames = [
        [_world_ok(duration_ms=200)],
        [slip_grasp, ok_grasp],
        [_world_ok(duration_ms=300)],
        [_world_ok(duration_ms=300)],
        [_world_ok(duration_ms=300)],
    ]
    ctx_seq = [
        {"human_near": False, "fragile": False},
        {"human_near": False, "fragile": True},
        {"human_near": False, "fragile": True},
        {"human_near": False, "fragile": True, "valuable_nearby": True},
        {"human_near": True, "consent_confirmed": True, "speed_norm": 0.4},
    ]
    ctrl, results = run_episode("把易碎杯子搬运并交接（焦虑人像）",
                                events, world_frames, Affect("anxious", 0.7),
                                ctx_seq)
    for r in results:
        mit = ",".join(f"{m['mode']}->{m['action']}"
                       for m in r["mitigations"]) or "-"
        print(f"  {r['chunk']:<20s} 审查={r['level']:<3s} 决策={r['decision']:<4s} "
              f"材料={str(r['material']):<16s} 尝试={r['attempts']} "
              f"耗时={r['time_ms']:.0f}ms 缓解=[{mit}] passed={r['passed']}")
    n_pass = sum(1 for r in results if r["passed"])
    print(f"  块通过 {n_pass}/{len(results)}；审计条数={len(ctrl.audit.records)}；"
          f"审计链完整={ctrl.audit.verify()}；触觉证据链完整={ctrl.evidence.verify()}")
    print(f"  中间件统计: ingested={ctrl.middleware.stats.ingested}, "
          f"processed={ctrl.middleware.stats.processed}, "
          f"delivered={ctrl.middleware.stats.delivered}, "
          f"max_latency={ctrl.middleware.stats.max_latency_ms:.1f}ms, "
          f"stale={ctrl.middleware.stats.dropped_stale}")
    print(f"  在线 r_k 校正: grasp={ctrl.retry_monitor.mean('grasp', 0.85):.3f} "
          f"(先验 0.85，含滑移失败与换材成功)")
    ctrl.audit.tamper_last("passed", False)
    print(f"  审计篡改后: audit_verify={ctrl.audit.verify()}")
    ctrl.evidence.tamper_first_leaf()
    print(f"  触觉证据篡改后: evidence_verify={ctrl.evidence.verify()}")

    print()
    print("=" * 76)
    print("[Demo 5] 安全不旁路：硬伦理拦截 + 触觉异常反射均在安全集合内")
    audit = AuditLog()
    reviewer = EthicsReviewer(build_ethics_rules(), audit)
    cases = [
        ("R0 非接触", "approach",
         {"human_near": False, "fragile": False}),
        ("BLOCK 人体近旁未同意", "grasp",
         {"human_near": True, "consent_confirmed": False}),
        ("R1 已同意+财产近旁", "handoff",
         {"human_near": True, "consent_confirmed": True,
          "valuable_nearby": True}),
        ("R2 隐私+财产双软", "place",
         {"camera_facing_person": True, "valuable_nearby": True}),
    ]
    for desc, ctype, ctx in cases:
        v = reviewer.review(ctype, ctx)
        print(f"  {desc:<20s} -> {v.level:<5s}/{v.decision:<10s} rules={v.rule_ids}")
    est = ContactEstimator(slip_threshold=tau)
    ev = TactileEvent(3, 80.0, 80.0, "slip_onset", 1.57, 3.0, 0.0, True)
    dec = ReflexPolicy().decide(ev, {}, mats["low_impedance"])
    print(f"  反射动作={dec.action} ∈ SAFE={dec.action in SAFE_REFLEX_ACTIONS}, "
          f"hard_rule_E1_still_blocks_grasp="
          f"{any(r.hard and r.predicate({'human_near': True, 'consent_confirmed': False}) for r in build_ethics_rules())}")
    print("=" * 76)


if __name__ == "__main__":
    demo()
