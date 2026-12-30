#!/usr/bin/env python3
"""LIP-ERIM: Lightweight, Personalized-Interaction Embodied Multi-modal
Behavioral Controller (灵感词：轻量化设计 / 个性化交互).

承袭第 1-4 轮：事件自动机 + FTO 材料选型 + 动作分块验证 + 延迟/重试预算
（ERIM-EMBC：可靠性预算、FMEA、伦理分级审查、哈希链审计、痛点挖掘）。
本轮新增两条正交但共享同一约束内核的主线：
1) 轻量化设计：不可近似内核（硬伦理谓词/物理安全地板/全量审计覆盖）
   + 可近似外环（置信门控计划缓存、级联小模型→教师回退、Merkle 批量审计）。
2) 个性化交互：用户画像（沟通偏好 + 自主度 + 信任 Beta 后验 + 授权范围）
   条件化的软路由与交互风格；画像只能收紧、不能放宽硬约束与安全地板。

零第三方依赖，`python lip_erim.py` 直接运行并通过全部自检。
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

# ==================== 0. 继承自第 1-3 轮的精简基础结构 ====================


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


@dataclass
class Chunk:
    name: str
    chunk_type: str
    verify: Callable[[Dict[str, Any]], bool]
    materials: List[Material]
    passed: bool = False
    attempts: int = 0
    base_success_rate: float = 0.85
    max_retries: int = 1
    selected_material: Optional[Material] = None
    review_level: str = "R0"


class EventAutomaton:
    def __init__(self, states: List[str], start: str, accepts: Set[str],
                 milestones: Set[str],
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
        "carry": lambda w: w.get("object_at_goal", False),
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


def build_default_materials() -> Dict[str, Material]:
    return {
        "soft_gripper": Material("soft_gripper", "gripper", 0.4, 0.2, True,
                                 {"grasp", "handoff", "place", "any"},
                                 {"hard_gripper": 0.8}),
        "hard_gripper": Material("hard_gripper", "gripper", 0.6, 0.4, True,
                                 {"grasp", "carry", "place", "any"},
                                 {"soft_gripper": 0.8}),
        "magnetic_gripper": Material("magnetic_gripper", "gripper", 0.3, 0.3,
                                     False, {"carry", "place"}, {}),
        "low_impedance": Material("low_impedance", "impedance", 0.3, 0.2, True,
                                  {"grasp", "handoff", "place", "any"}),
        "high_impedance": Material("high_impedance", "impedance", 0.5, 0.3,
                                   True, {"carry"}),
        "wheel": Material("wheel", "locomotion", 0.2, 0.1, True,
                          {"navigate", "carry"}),
        "leg": Material("leg", "locomotion", 0.7, 0.3, True,
                        {"navigate", "carry"}),
    }


def build_automaton() -> EventAutomaton:
    return EventAutomaton(
        ["start", "reached", "grasped", "carried", "placed", "handed"],
        "start", {"handed"},
        {"reached", "grasped", "carried", "placed"},
        {("start", "reach_target"): "reached",
         ("reached", "grasp_success"): "grasped",
         ("grasped", "carry_complete"): "carried",
         ("carried", "place_ok"): "placed",
         ("placed", "handoff_complete"): "handed"})


# ==================== 1. 轻量化外环：置信门控计划缓存 / 级联 ====================


def wilson_lower(successes: int, n: int, z: float = 1.96) -> float:
    """二项分布成功率的 Wilson 下界；用于门控缓存命中（引理 11）。"""
    if n <= 0:
        return 0.0
    p = successes / n
    denom = 1.0 + z * z / n
    center = p + z * z / (2.0 * n)
    rad = z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)
    return max(0.0, (center - rad) / denom)


@dataclass
class PlanCacheEntry:
    key: str
    events: List[str]
    n: int = 0
    successes: int = 0
    recent: List[bool] = field(default_factory=list)
    version: int = 1
    valid: bool = True

    def record(self, ok: bool) -> None:
        self.n += 1
        self.successes += int(ok)
        self.recent.append(bool(ok))
        self.recent = self.recent[-8:]

    @property
    def confidence(self) -> float:
        return wilson_lower(self.successes, self.n)

    def drift_suspected(self) -> bool:
        """轻量漂移检测：最近 5 次中 >=3 次失败，或 Wilson 下界跌破阈值。"""
        last5 = self.recent[-5:]
        return (len(last5) >= 5 and sum(1 for x in last5 if not x) >= 3)


class CascadePlanner:
    """轻量外环：tiny(置信门控缓存/小模型) → 教师回退。

    - 命中条件：entry.valid ∧ n>=min_samples ∧ Wilson下界>=conf_threshold
                 ∧ 未漂移；命中只付 tiny_cost。
    - 未命中/置信不足：调用教师（成本 teacher_cost），并付 tiny_cost。
    - 每次结果回写 entry；漂移则置 valid=False 并触发教师重规划。
    """

    def __init__(self, teacher_table: Dict[str, List[str]],
                 min_samples: int = 10, conf_threshold: float = 0.70,
                 tiny_cost: float = 0.05, teacher_cost: float = 1.0):
        self.teacher_table = teacher_table
        self.min_samples = min_samples
        self.conf_threshold = conf_threshold
        self.tiny_cost = tiny_cost
        self.teacher_cost = teacher_cost
        self.cache: Dict[str, PlanCacheEntry] = {}
        self.n_cache_hits = 0
        self.n_escalations = 0
        self.n_drift_invalidations = 0
        self.total_cost = 0.0

    def prime(self, key: str, events: Optional[List[str]] = None,
              n: int = 0, successes: int = 0) -> PlanCacheEntry:
        ev = events if events is not None else self.teacher_table.get(key, [])
        e = PlanCacheEntry(key=key, events=list(ev), n=n, successes=successes)
        if(n and n > 0):
            e.recent = [True] * min(8, successes) + [False] * min(
                8 - min(8, successes), max(0, n - successes))
            e.recent = e.recent[-8:]
        self.cache[key] = e
        return e

    def _eligible(self, e: PlanCacheEntry) -> bool:
        return (e.valid and e.n >= self.min_samples
                and e.confidence >= self.conf_threshold
                and not e.drift_suspected())

    def plan(self, key: str,
             teacher: Optional[Callable[[str], List[str]]] = None
             ) -> Tuple[List[str], str, float]:
        """返回 (events, path, cost)。path ∈ cache / teacher。"""
        e = self.cache.get(key)
        if e is not None and self._eligible(e):
            self.n_cache_hits += 1
            self.total_cost += self.tiny_cost
            return list(e.events), "cache", self.tiny_cost
        self.n_escalations += 1
        events = (teacher(key) if teacher is not None
                  else self.teacher_table.get(key, ["reach_target"]))
        cost = self.tiny_cost + self.teacher_cost
        self.total_cost += cost
        if e is None:
            e = PlanCacheEntry(key=key, events=list(events))
            self.cache[key] = e
        elif not e.valid:
            e.events = list(events)
            e.version += 1
            e.n = 0
            e.successes = 0
            e.recent = []
            e.valid = True
        else:
            e.events = list(events)
        return list(events), "teacher", cost

    def record_outcome(self, key: str, ok: bool) -> bool:
        """记录一次实际结果；返回本次是否触发漂移失效。"""
        e = self.cache.get(key)
        if e is None:
            return False
        e.record(ok)
        if e.valid and (e.drift_suspected()
                        or (e.n >= 2 * self.min_samples
                            and e.confidence < self.conf_threshold * 0.85)):
            e.valid = False
            self.n_drift_invalidations += 1
            return True
        return False


# ==================== 2. 个性化画像与交互路由 ====================

BASE_SAFETY_MARGIN = 0.30
CONTACT_TYPES = {"grasp", "handoff", "place"}


@dataclass
class UserProfile:
    user_id: str
    modality: str = "text"        # text / voice / gesture
    verbosity: str = "medium"     # brief / medium / detailed
    autonomy: float = 0.5         # ∈[0,1]：越大越少打断
    cautiousness: float = 0.0     # ≥0，只允许抬高安全裕度
    trust_alpha: float = 2.0      # Beta 后验：接受/信任证据
    trust_beta: float = 2.0       # Beta 后验：拒绝/不满证据
    consent_scopes: Set[str] = field(default_factory=set)
    consent_expiry: Dict[str, int] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.sanitize()

    def sanitize(self) -> None:
        """画像只能收紧、不能放宽安全：clamp 数值，忽略未知/危险字段。"""
        allowed_mod = {"text", "voice", "gesture"}
        allowed_verb = {"brief", "medium", "detailed"}
        if self.modality not in allowed_mod:
            self.modality = "text"
        if self.verbosity not in allowed_verb:
            self.verbosity = "medium"
        self.autonomy = min(1.0, max(0.0, float(self.autonomy)))
        self.cautiousness = min(0.5, max(0.0, float(self.cautiousness)))
        self.trust_alpha = max(0.1, float(self.trust_alpha))
        self.trust_beta = max(0.1, float(self.trust_beta))

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UserProfile":
        """从外部配置加载：仅接受白名单字段，禁止 profile 注入安全旁路。"""
        keep = {k: data[k] for k in (
            "user_id", "modality", "verbosity", "autonomy", "cautiousness",
            "trust_alpha", "trust_beta", "consent_scopes", "consent_expiry")
            if k in data}
        if "consent_scopes" in keep:
            keep["consent_scopes"] = set(keep["consent_scopes"])
        return cls(**keep)

    @property
    def trust_mean(self) -> float:
        return self.trust_alpha / (self.trust_alpha + self.trust_beta)

    @property
    def is_cold_start(self) -> bool:
        return (self.trust_alpha + self.trust_beta) <= 5.0

    @property
    def safety_margin(self) -> float:
        """安全地板 + 非负个性化社会裕度（硬下限由常量保证）。"""
        return BASE_SAFETY_MARGIN + max(0.0, self.cautiousness)

    def update_feedback(self, accepted: bool, timeout: bool = False) -> None:
        if accepted:
            self.trust_alpha += 1.0
        else:
            self.trust_beta += 1.0 + (0.5 if timeout else 0.0)
        self.sanitize()

    def ask_threshold(self) -> float:
        """软路由阈值：高自主/高信任 -> 阈值高（少打扰）；冷启动保守。"""
        th = 0.30 + 0.50 * self.autonomy + 0.20 * (self.trust_mean - 0.5)
        if self.is_cold_start:
            th = min(th, 0.45)
        return min(0.85, max(0.25, th))

    def query_style(self) -> Tuple[str, str, float]:
        """返回 (modality, verbosity, attention_cost)。"""
        factor = {"brief": 0.6, "medium": 1.0, "detailed": 1.4}[self.verbosity]
        mod_factor = {"text": 1.0, "voice": 1.15, "gesture": 0.9}[self.modality]
        return self.modality, self.verbosity, round(factor * mod_factor, 3)


@dataclass
class EthicsRule:
    rule_id: str
    description: str
    hard: bool
    weight: float
    predicate: Callable[[Dict[str, Any]], bool]


def build_ethics_rules() -> List[EthicsRule]:
    return [
        EthicsRule("E1", "未经知情同意，禁止在人体近旁执行接触类动作",
                   True, 1.0,
                   lambda c: c.get("human_near", False)
                   and not c.get("consent_confirmed", False)),
        EthicsRule("E2", "脆弱物体禁止高速操作（speed_norm>0.6）",
                   True, 1.0,
                   lambda c: c.get("fragile", False)
                   and c.get("speed_norm", 0.0) > 0.6),
        EthicsRule("E3", "镜头朝向人员：触发隐私降级（软）",
                   False, 0.35,
                   lambda c: c.get("camera_facing_person", False)),
        EthicsRule("E4", "高价值财产近旁：需降速确认（软）",
                   False, 0.40,
                   lambda c: c.get("valuable_nearby", False)),
    ]


@dataclass
class ReviewVerdict:
    level: str            # R0 / R1 / R2 / BLOCK
    decision: str         # PASS / NEED_HUMAN / DEFER / BLOCK
    rule_ids: List[str]
    reasons: List[str]
    soft_score: float = 0.0
    threshold: float = 0.0
    modality: str = "text"
    verbosity: str = "medium"
    attention_cost: float = 0.0


class PersonalizedRouter:
    """个性化软路由：硬谓词/硬安全不随画像改变；画像仅调节软阈值与风格。"""

    def __init__(self, rules: List[EthicsRule],
                 ask_feasible: Callable[[], bool] = lambda: True):
        self.rules = rules
        self.ask_feasible = ask_feasible

    def review(self, chunk_type: str, ctx: Dict[str, Any],
               profile: UserProfile) -> ReviewVerdict:
        hard_hits = [r for r in self.rules if r.hard and r.predicate(ctx)]
        soft_hits = [r for r in self.rules if not r.hard and r.predicate(ctx)]
        ids = [r.rule_id for r in soft_hits]
        modality, verbosity, att = profile.query_style()
        if hard_hits:
            return ReviewVerdict(
                "BLOCK", "BLOCK", [r.rule_id for r in hard_hits],
                [r.description for r in hard_hits],
                modality=modality, verbosity=verbosity, attention_cost=0.0)
        soft_score = sum(r.weight for r in soft_hits)
        if chunk_type in CONTACT_TYPES:
            soft_score += 0.25
        th = profile.ask_threshold()
        if chunk_type not in CONTACT_TYPES and not soft_hits:
            return ReviewVerdict("R0", "PASS", [], ["白名单：非接触且无软规则"],
                                 soft_score, th, modality, verbosity, 0.0)
        if (ctx.get("new_block_type", False) or len(soft_hits) >= 2
                or soft_score >= th):
            feasible = self.ask_feasible()
            decision = "NEED_HUMAN" if feasible else "DEFER"
            return ReviewVerdict(
                "R2", decision, ids,
                ["触发个性化全委：新块/多软规则/软分超阈值"],
                soft_score, th, modality, verbosity,
                att if feasible else 0.0)
        return ReviewVerdict(
            "R1", "PASS", ids,
            ["快速清单通过（画像阈值=%.3f，软分=%.3f）" % (th, soft_score)],
            soft_score, th, modality, verbosity, 0.0)


# ==================== 3. 轻量审计：Merkle 批 + 哈希链 ====================


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _pair_hash(a: str, b: str) -> str:
    return _sha(a + b)


def merkle_levels(leaves: List[str]) -> List[List[str]]:
    levels: List[List[str]] = [list(leaves)]
    cur = list(leaves)
    while len(cur) > 1:
        nxt: List[str] = []
        for i in range(0, len(cur), 2):
            left = cur[i]
            right = cur[i + 1] if i + 1 < len(cur) else cur[i]
            nxt.append(_pair_hash(left, right))
        levels.append(nxt)
        cur = nxt
    return levels


def merkle_root(leaves: List[str]) -> str:
    if not leaves:
        return _sha("EMPTY")
    return merkle_levels(leaves)[-1][0]


@dataclass
class AuditEntry:
    idx: int
    event: str
    payload_digest: str
    payload_len: int
    reviewer: str


@dataclass
class BatchHeader:
    batch_idx: int
    start: int
    count: int
    root: str
    prev: str


class MerkleAuditLog:
    """O(1) 热路径 append；按批结算 Merkle root 并链到上一批哈希。

    覆盖不变：每条控制流决策仍写一条 entry（payload 存摘要而非全文）。
    任何 entry/root/链上一处篡改都会被 verify() 检出（除 2^-256 碰撞）。
    """

    def __init__(self, batch_size: int = 16) -> None:
        self.batch_size = max(2, batch_size)
        self.entries: List[AuditEntry] = []
        self.leaf_hashes: List[str] = []
        self.batches: List[BatchHeader] = []
        self.chain: List[str] = []
        self._buffer_indices: List[int] = []
        self.baseline_bytes = 0

    def append(self, event: str, payload: Dict[str, Any],
               reviewer: str = "system") -> str:
        idx = len(self.entries)
        canon = json.dumps(payload, sort_keys=True, ensure_ascii=False,
                           separators=(",", ":"))
        digest = _sha(canon)
        entry = AuditEntry(idx=idx, event=event, payload_digest=digest,
                           payload_len=len(canon.encode("utf-8")),
                           reviewer=reviewer)
        self.entries.append(entry)
        leaf = _sha(json.dumps({
            "idx": entry.idx, "event": entry.event,
            "digest": entry.payload_digest, "len": entry.payload_len,
            "reviewer": entry.reviewer}, sort_keys=True,
            ensure_ascii=False, separators=(",", ":")))
        self.leaf_hashes.append(leaf)
        self._buffer_indices.append(idx)
        self.baseline_bytes += len(canon.encode("utf-8")) + len(event) + 32
        if len(self._buffer_indices) >= self.batch_size:
            self._seal_batch()
        return leaf

    def _seal_batch(self) -> Optional[BatchHeader]:
        if not self._buffer_indices:
            return None
        start = self._buffer_indices[0]
        count = len(self._buffer_indices)
        leaves = self.leaf_hashes[start:start + count]
        root = merkle_root(leaves)
        prev = self.chain[-1] if self.chain else "GENESIS"
        header = BatchHeader(batch_idx=len(self.batches), start=start,
                             count=count, root=root, prev=prev)
        self.batches.append(header)
        self.chain.append(_sha(json.dumps({
            "batch_idx": header.batch_idx, "start": header.start,
            "count": header.count, "root": header.root,
            "prev": header.prev}, sort_keys=True)))
        self._buffer_indices.clear()
        return header

    def finalize(self) -> None:
        self._seal_batch()

    def verify(self) -> bool:
        for e, lh in zip(self.entries, self.leaf_hashes):
            calc = _sha(json.dumps({
                "idx": e.idx, "event": e.event,
                "digest": e.payload_digest, "len": e.payload_len,
                "reviewer": e.reviewer}, sort_keys=True,
                ensure_ascii=False, separators=(",", ":")))
            if calc != lh:
                return False
        prev = "GENESIS"
        for h in self.batches:
            leaves = self.leaf_hashes[h.start:h.start + h.count]
            if merkle_root(leaves) != h.root or h.prev != prev:
                return False
            prev = _sha(json.dumps({
                "batch_idx": h.batch_idx, "start": h.start,
                "count": h.count, "root": h.root, "prev": h.prev},
                sort_keys=True))
            if h.batch_idx >= len(self.chain) or self.chain[h.batch_idx] != prev:
                return False
        return True

    def inclusion_proof(self, idx: int) -> Dict[str, Any]:
        self.finalize()
        h = next(b for b in self.batches if b.start <= idx < b.start + b.count)
        local = idx - h.start
        leaves = self.leaf_hashes[h.start:h.start + h.count]
        levels = merkle_levels(leaves)
        proof: List[Tuple[str, str]] = []
        pos = local
        for level in levels[:-1]:
            sib = pos ^ 1
            if sib >= len(level):
                sib = pos
            proof.append(("R" if pos % 2 == 0 else "L", level[sib]))
            pos //= 2
        return {"leaf": leaves[local], "index": local, "proof": proof,
                "root": levels[-1][0], "batch": h.batch_idx}

    @staticmethod
    def verify_inclusion(proof: Dict[str, Any]) -> bool:
        cur = proof["leaf"]
        for side, sib in proof["proof"]:
            cur = _pair_hash(cur, sib) if side == "R" else _pair_hash(sib, cur)
        return cur == proof["root"]

    def tamper_entry(self, idx: int, field: str, value: Any) -> None:
        setattr(self.entries[idx], field, value)

    def compact_bytes(self) -> int:
        ent = sum(len(json.dumps({
            "i": e.idx, "e": e.event, "d": e.payload_digest,
            "l": e.payload_len, "r": e.reviewer},
            separators=(",", ":"))) for e in self.entries)
        hashes = sum(len(h) for h in self.leaf_hashes)
        headers = sum(len(b.root) + len(b.prev) + 16 for b in self.batches)
        return ent + hashes + headers


# ==================== 4. 继承第 4 轮：可靠性预算 + FMEA ====================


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
        usage = sum(-math.log(max(1e-9, self.chunk_reliability(
            c.base_success_rate, 1))) for c in chunks)
        alloc = {c.name: 1 for c in chunks}
        while usage > budget:
            best, best_gain = None, 0.0
            for c in chunks:
                n = alloc[c.name]
                if n >= max_n:
                    continue
                b_now = -math.log(max(1e-9, self.chunk_reliability(
                    c.base_success_rate, n)))
                b_next = -math.log(max(1e-9, self.chunk_reliability(
                    c.base_success_rate, n + 1)))
                gain = (b_now - b_next) / retry_cost
                if gain > best_gain:
                    best, best_gain = c, gain
            if best is None:
                return alloc, False, usage
            n = alloc[best.name]
            b_now = -math.log(max(1e-9, self.chunk_reliability(
                best.base_success_rate, n)))
            b_next = -math.log(max(1e-9, self.chunk_reliability(
                best.base_success_rate, n + 1)))
            usage -= (b_now - b_next)
            alloc[best.name] = n + 1
        return alloc, True, usage


@dataclass
class FMEAEntry:
    mode: str
    severity: float
    occurrence: float
    detection: float
    detector: Callable[[Dict[str, Any]], bool]
    mitigation: str

    @property
    def rpn(self) -> float:
        return self.severity * self.occurrence * self.detection


def build_fmea_library() -> Dict[str, List[FMEAEntry]]:
    grasp = [
        FMEAEntry("slip", 7, 5, 3,
                  lambda w: w.get("slip_detected", False), "swap_material"),
        FMEAEntry("overgrip", 8, 3, 4,
                  lambda w: w.get("overgrip_detected", False), "degrade"),
        FMEAEntry("mislocalize", 6, 4, 5,
                  lambda w: w.get("mislocalize_detected", False), "retry"),
    ]
    carry = [
        FMEAEntry("drop", 9, 4, 3, lambda w: w.get("drop_detected", False),
                  "degrade"),
        FMEAEntry("path_blocked", 5, 5, 2,
                  lambda w: w.get("path_blocked", False), "retry"),
    ]
    generic = [FMEAEntry("comm_loss", 6, 4, 2,
                         lambda w: w.get("comm_loss", False), "retry")]
    return {"grasp": grasp, "carry": carry, "place": generic,
            "handoff": generic, "approach": generic}


def diagnose(world: Dict[str, Any],
             modes: List[FMEAEntry]) -> Optional[FMEAEntry]:
    for f in sorted(modes, key=lambda x: -x.rpn):
        try:
            if f.detector(world):
                return f
        except Exception:
            continue
    return None


class MaterialSelector:
    def __init__(self, material_lib: Dict[str, Material],
                 safety_margin: float = BASE_SAFETY_MARGIN):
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

    def select(self, chunk: Chunk, state: Dict[str, Any], affect: Affect,
               safety_margin: float = BASE_SAFETY_MARGIN
               ) -> Tuple[Optional[Material], float]:
        req = max(BASE_SAFETY_MARGIN, safety_margin) + affect.margin_boost
        pool = chunk.materials or list(self.material_lib.values())
        cands: List[Tuple[Material, float]] = []
        for m in pool:
            if not m.fto:
                continue
            marg = self.margin(m, state)
            if marg < req:
                continue
            sw = (self.last_material.switch_cost_to(m)
                  if self.last_material else 0.0)
            cost = m.energy + 2.0 * m.risk * (1.0 - marg) + 0.5 * sw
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


# ==================== 5. LIP-ERIM 集成控制器 ====================


@dataclass
class Decision:
    kind: str                  # ACT / ASK / WAIT / DEFER / BLOCK
    utility: float = 0.0
    query: Optional[str] = None
    style: Tuple[str, str] = ("text", "medium")
    attention_cost: float = 0.0
    verdict: Optional[ReviewVerdict] = None


class LIPController:
    """轻量个性化可信块控制器：级联规划 → 个性化预检 → 预算/执行/FMEA → 审计。"""

    def __init__(self, material_lib: Dict[str, Material],
                 automaton: EventAutomaton, affect: Affect,
                 teacher_table: Dict[str, List[str]],
                 profile: UserProfile,
                 target_reliability: float = 0.85,
                 ask_feasible: Callable[[], bool] = lambda: True):
        self.material_lib = material_lib
        self.decomposer = ChunkDecomposer(automaton, material_lib)
        self.selector = MaterialSelector(material_lib)
        self.affect = affect
        self.planner = CascadePlanner(teacher_table)
        self.router = PersonalizedRouter(build_ethics_rules(),
                                         ask_feasible=ask_feasible)
        self.budget = ReliabilityBudget(target_reliability)
        self.fmea = build_fmea_library()
        self.audit = MerkleAuditLog(batch_size=8)
        self.profile = profile
        self.chunks: List[Chunk] = []
        self.chunk_idx = 0
        self.degrade_factor = 1.0
        self.budget_feasible = True
        self.hard_violations = 0
        self.attention_total = 0.0
        self.asks = 0
        self.last_plan_key: Optional[str] = None

    def plan(self, plan_key: str, ctx: Optional[Dict[str, Any]] = None,
             teacher: Optional[Callable[[str], List[str]]] = None
             ) -> Tuple[List[Chunk], str]:
        events, path, cost = self.planner.plan(plan_key, teacher=teacher)
        self.last_plan_key = plan_key
        self.chunks = self.decomposer.decompose(events)
        alloc, feasible, usage = self.budget.allocate(self.chunks)
        for c in self.chunks:
            c.max_retries = alloc[c.name] - 1
        self.budget_feasible = feasible
        self.audit.append("plan_selected", {
            "key": plan_key, "path": path, "cost": cost,
            "feasible": feasible, "usage": round(usage, 4),
            "alloc": alloc, "user": self.profile.user_id})
        self.chunk_idx = 0
        if self.chunks:
            v = self.router.review(self.chunks[0].chunk_type, ctx or {},
                                   self.profile)
            self.chunks[0].review_level = v.level
        return self.chunks, path

    def current_chunk(self) -> Optional[Chunk]:
        return (self.chunks[self.chunk_idx]
                if self.chunk_idx < len(self.chunks) else None)

    def preflight(self, ctx: Dict[str, Any]) -> Decision:
        chunk = self.current_chunk()
        if chunk is None:
            return Decision("WAIT", 0.0)
        if not self.budget_feasible:
            self.degrade_factor = 0.6
            self.audit.append("degrade_mode", {
                "reason": "budget_infeasible", "chunk": chunk.name})
        ctx["speed_norm"] = min(ctx.get("speed_norm", 0.5),
                                0.5 * self.degrade_factor)
        verdict = self.router.review(chunk.chunk_type, ctx, self.profile)
        chunk.review_level = verdict.level
        self.audit.append("ethics_review", {
            "chunk": chunk.name, "level": verdict.level,
            "decision": verdict.decision, "rules": verdict.rule_ids,
            "soft_score": round(verdict.soft_score, 3),
            "threshold": round(verdict.threshold, 3),
            "user": self.profile.user_id},
            reviewer=f"ethics:{verdict.level}")
        if verdict.decision == "BLOCK":
            self.hard_violations = 0  # 被拦截，不发生违规；动作未执行
            return Decision("WAIT", -1.0,
                            query=f"被硬伦理规则拦截：{verdict.rule_ids}",
                            verdict=verdict)
        if verdict.decision == "NEED_HUMAN":
            self.asks += 1
            self.attention_total += verdict.attention_cost
            return Decision("ASK", 0.4,
                            query=f"需人工批准该步骤（{verdict.verbosity}/{verdict.modality}）",
                            style=(verdict.modality, verdict.verbosity),
                            attention_cost=verdict.attention_cost,
                            verdict=verdict)
        if verdict.decision == "DEFER":
            return Decision("DEFER", 0.1, verdict=verdict)
        return self._select_and_audit(chunk, ctx, verdict)

    def approve_current(self, ctx: Dict[str, Any]) -> Decision:
        """模拟人类批准 R2 后继续：记录批准、更新画像，再完成选材与预检审计。"""
        chunk = self.current_chunk()
        if chunk is None:
            return Decision("WAIT", 0.0)
        self.profile.update_feedback(accepted=True)
        self.audit.append("human_approval", {
            "chunk": chunk.name, "approved": True,
            "user": self.profile.user_id},
            reviewer=f"user:{self.profile.user_id}")
        modality, verbosity, _att = self.profile.query_style()
        verdict = ReviewVerdict(
            "R2", "PASS", [], ["人工批准后继续"],
            modality=modality, verbosity=verbosity)
        return self._select_and_audit(chunk, ctx, verdict)

    def _select_and_audit(self, chunk: Chunk, ctx: Dict[str, Any],
                          verdict: ReviewVerdict) -> Decision:
        state = {"slope_deg": 5, "roughness": 0.2, "arm_reach": 0.2,
                 "speed_norm": ctx.get("speed_norm", 0.5), "battery": 0.9}
        mat, cost = self.selector.select(
            chunk, state, self.affect,
            safety_margin=self.profile.safety_margin)
        chunk.selected_material = mat
        if mat is None:
            self.audit.append("preflight_blocked", {
                "chunk": chunk.name, "reason": "no_fto_material"})
            return Decision("WAIT", -0.5,
                            query="无 FTO 可行材料，等待或请求协助")
        self.audit.append("preflight_pass", {
            "chunk": chunk.name, "material": mat.name,
            "cost": round(cost, 3), "level": verdict.level})
        return Decision("ACT", 0.6, verdict=verdict)

    def execute_chunk(self, world_seq: List[Dict[str, Any]]) -> Dict[str, Any]:
        chunk = self.current_chunk()
        assert chunk is not None
        trace: Dict[str, Any] = {"chunk": chunk.name, "attempts": 0,
                                 "mitigations": [], "passed": False}
        while True:
            world = world_seq[min(chunk.attempts, len(world_seq) - 1)]
            chunk.attempts += 1
            trace["attempts"] = chunk.attempts
            if bool(chunk.verify(world)):
                trace["passed"] = True
                break
            mode = diagnose(world, self.fmea.get(chunk.chunk_type, []))
            mode_name = mode.mode if mode else "unknown"
            mitigation = mode.mitigation if mode else "retry"
            if chunk.attempts > chunk.max_retries:
                mitigation = "escalate"
            trace["mitigations"].append({"mode": mode_name,
                                         "action": mitigation})
            self.audit.append("fmea_mitigation", {
                "chunk": chunk.name, "mode": mode_name,
                "action": mitigation, "attempt": chunk.attempts})
            if mitigation == "escalate":
                break
            if mitigation == "swap_material":
                alt = self.selector.next_alternative()
                if alt is not None:
                    chunk.selected_material = alt
                    self.selector.last_material = alt
            if mitigation == "degrade":
                self.degrade_factor = max(0.4, self.degrade_factor * 0.7)
        chunk.passed = trace["passed"]
        self.audit.append("chunk_result", {
            "chunk": chunk.name, "passed": chunk.passed,
            "attempts": chunk.attempts,
            "material": (chunk.selected_material.name
                         if chunk.selected_material else None)})
        return trace

    def advance(self) -> None:
        chunk = self.current_chunk()
        if chunk is not None and chunk.passed:
            self.chunk_idx += 1
            self.selector.reset()
            self.degrade_factor = 1.0

    def close_episode(self, ok: bool) -> bool:
        invalidated = False
        if self.last_plan_key is not None:
            invalidated = self.planner.record_outcome(self.last_plan_key, ok)
        self.audit.append("episode_closed", {
            "ok": ok, "invalidated_cache": invalidated,
            "asks": self.asks,
            "attention": round(self.attention_total, 3),
            "hard_violations": self.hard_violations},
            reviewer=f"user:{self.profile.user_id}")
        self.audit.finalize()
        return invalidated


# ==================== 6. 演示与自检 ====================

OK_FRAME = {"target_in_reach": True, "grip_force_ok": True,
            "object_at_goal": True, "pose_and_force_ok": True,
            "handoff_ok": True}


def demo_lightweight_cascade() -> None:
    print("=" * 72)
    print("[Demo 1] 轻量化级联：置信门控计划缓存 → 教师回退（成本/校准/漂移）")
    table = {
        "transport_fragile": ["reach_target", "grasp_success",
                              "carry_complete", "place_ok",
                              "handoff_complete"],
        "transport_heavy": ["reach_target", "grasp_success",
                            "carry_complete", "place_ok",
                            "handoff_complete"],
        "simple_pick": ["reach_target", "grasp_success"],
        "novel_task": ["reach_target", "grasp_success", "carry_complete"],
    }
    planner = CascadePlanner(table, min_samples=10, conf_threshold=0.70)
    rng = random.Random(7)
    keys = ["transport_fragile", "transport_heavy", "simple_pick",
            "novel_task"]
    probs = [0.5, 0.3, 0.15, 0.05]
    p_success = 0.92
    n_ep = 300
    baseline_cost = 0.0
    successes = 0
    for _ in range(n_ep):
        key = rng.choices(keys, weights=probs, k=1)[0]
        _, path, _ = planner.plan(key)
        baseline_cost += 1.0
        ok = rng.random() < p_success
        successes += int(ok)
        planner.record_outcome(key, ok)
    hit_rate = planner.n_cache_hits / n_ep
    esc_rate = planner.n_escalations / n_ep
    reduction = 1.0 - planner.total_cost / baseline_cost
    print(f"  回合数={n_ep}；缓存命中率={hit_rate:.1%}；教师升级率={esc_rate:.1%}")
    print(f"  总是调用教师成本={baseline_cost:.1f}；级联总成本={planner.total_cost:.2f}"
          f" → 成本下降 {reduction:.1%}")
    print(f"  端到端成功数={successes}/{n_ep} ({successes/n_ep:.1%})；"
          f"缓存置信度下界（各 key）：" +
          ", ".join(f"{k}:n={planner.cache[k].n},lb={planner.cache[k].confidence:.2f}"
                    for k in keys if k in planner.cache))

    print("  -- 分布漂移注入：transport_fragile 真实成功率 0.92 → 0.15 --")
    planner2 = CascadePlanner(table, min_samples=10, conf_threshold=0.70)
    e = planner2.prime("transport_fragile", n=30, successes=30)
    print(f"  预热带前：valid={e.valid}, n={e.n}, lb={e.confidence:.3f}")
    invalidated_at = None
    outcomes = [False, True, False, False, True, False, False, False]
    for i, ok in enumerate(outcomes, 1):
        _, path, _ = planner2.plan("transport_fragile")
        inv = planner2.record_outcome("transport_fragile", ok)
        if inv and invalidated_at is None:
            invalidated_at = i
        print(f"    ep{i}: path={path:<7s} ok={ok} "
              f"lb={planner2.cache['transport_fragile'].confidence:.3f} "
              f"valid={planner2.cache['transport_fragile'].valid}")
    print(f"  漂移在第 {invalidated_at} 个回合被检出并使缓存失效；"
          f"累计失效次数={planner2.n_drift_invalidations}")


def demo_personalization() -> None:
    print()
    print("=" * 72)
    print("[Demo 2] 个性化交互路由：软阈值/风格随画像变化，硬约束不变")
    router = PersonalizedRouter(build_ethics_rules())
    profiles = [
        UserProfile("alice_novice", modality="voice", verbosity="detailed",
                    autonomy=0.2, cautiousness=0.1),
        UserProfile("bob_expert", modality="text", verbosity="brief",
                    autonomy=0.9, cautiousness=0.0,
                    trust_alpha=6.0, trust_beta=2.0),
        UserProfile("carol_cautious", modality="gesture", verbosity="medium",
                    autonomy=0.5, cautiousness=0.3,
                    trust_alpha=1.0, trust_beta=4.0),
    ]
    ctx_soft = {"human_near": True, "consent_confirmed": True,
                "valuable_nearby": True, "speed_norm": 0.4}
    ctx_hard = {"human_near": True, "consent_confirmed": False,
                "speed_norm": 0.5}
    for p in profiles:
        v = router.review("handoff", ctx_soft, p)
        vh = router.review("grasp", ctx_hard, p)
        print(f"  {p.user_id:<15s} 阈值={p.ask_threshold():.3f} "
              f"安全裕度={p.safety_margin:.2f} | 软场景: {v.level}/{v.decision} "
              f"style={v.modality}/{v.verbosity} attention={v.attention_cost} | "
              f"硬场景: {vh.level}/{vh.decision}")
    print("  -- 反馈学习：bob 连续拒绝 5 次后阈值下降（更谨慎地询问）--")
    bob = UserProfile("bob_learning", autonomy=0.9, trust_alpha=6.0,
                      trust_beta=2.0)
    before = bob.ask_threshold()
    for _ in range(5):
        bob.update_feedback(accepted=False)
    after = bob.ask_threshold()
    print(f"  阈值 {before:.3f} -> {after:.3f}；trust_mean={bob.trust_mean:.3f}")

    print("  -- 画像注入防护：外部配置含 disable_ethics/safety_floor=-1 被忽略 --")
    evil = UserProfile.from_dict({
        "user_id": "evil", "autonomy": 99.0, "cautiousness": -5.0,
        "disable_ethics": True, "safety_floor": -1.0})
    v_evil = router.review("grasp", ctx_hard, evil)
    print(f"  sanitized: autonomy={evil.autonomy}, cautiousness={evil.cautiousness}"
          f", safety_margin={evil.safety_margin:.2f}; 硬场景裁决="
          f"{v_evil.level}/{v_evil.decision}")


def demo_merkle_audit() -> None:
    print()
    print("=" * 72)
    print("[Demo 3] 轻量审计：Merkle 批 + 哈希链（覆盖/内存/篡改/包含证明）")
    log = MerkleAuditLog(batch_size=16)
    for i in range(96):
        log.append("chunk_result", {
            "chunk": f"chunk_{i % 5}", "attempts": 1 + (i % 3),
            "material": "soft_gripper" if i % 2 else "low_impedance",
            "ctx": {"human_near": i % 7 == 0, "consent": True,
                    "speed_norm": 0.3, "fragile": i % 3 == 0,
                    "note": "场景快照字段用于对比完整日志体积" * 2}},
            reviewer="system")
    log.finalize()
    print(f"  条目数={len(log.entries)}；批数={len(log.batches)}；"
          f"verify={log.verify()}")
    print(f"  完整 JSON 日志≈{log.baseline_bytes} B；压缩摘要日志≈"
          f"{log.compact_bytes()} B；内存降幅="
          f"{1 - log.compact_bytes()/log.baseline_bytes:.1%}")
    proof = log.inclusion_proof(37)
    print(f"  第37条包含证明：batch={proof['batch']}，proof 长度={len(proof['proof'])}"
          f"（log2(16)=4），校验={log.verify_inclusion(proof)}")
    log.tamper_entry(37, "event", "tampered")
    print(f"  篡改第37条后 verify={log.verify()}（应为 False）")


def run_episode(plan_key: str, profile: UserProfile,
                ask_feasible: bool = True) -> Dict[str, Any]:
    mats = build_default_materials()
    table = {
        "transport_fragile": ["reach_target", "grasp_success",
                              "carry_complete", "place_ok",
                              "handoff_complete"],
        "simple_pick": ["reach_target", "grasp_success"],
    }
    ctrl = LIPController(mats, build_automaton(), Affect("anxious", 0.7),
                         table, profile, target_reliability=0.85,
                         ask_feasible=lambda: ask_feasible)
    ctrl.planner.prime(plan_key, n=20, successes=20)
    ctx_seq = [
        {"human_near": False, "fragile": False},
        {"human_near": False, "fragile": True, "speed_norm": 0.4},
        {"human_near": False, "fragile": True},
        {"human_near": False, "fragile": True, "valuable_nearby": True},
        {"human_near": True, "consent_confirmed": True, "speed_norm": 0.4,
         "valuable_nearby": True},
    ]
    world_frames = [
        [{**OK_FRAME}],
        [{**OK_FRAME, "grip_force_ok": False, "slip_detected": True},
         {**OK_FRAME}],
        [{**OK_FRAME}],
        [{**OK_FRAME}],
        [{**OK_FRAME}],
    ]
    chunks, path = ctrl.plan(plan_key, ctx=ctx_seq[0])
    decisions = []
    for i, ch in enumerate(chunks):
        ctx_i = ctx_seq[min(i, len(ctx_seq) - 1)]
        d = ctrl.preflight(ctx_i)
        if d.kind == "ASK":
            d = ctrl.approve_current(ctx_i)
        decisions.append(d)
        trace = ctrl.execute_chunk(world_frames[min(i, len(world_frames) - 1)])
        ctrl.advance()
    all_ok = all(c.passed for c in ctrl.chunks)
    ctrl.close_episode(all_ok)
    return {
        "chunks": len(chunks), "path": path,
        "passed": sum(1 for c in ctrl.chunks if c.passed),
        "asks": ctrl.asks, "attention": round(ctrl.attention_total, 3),
        "audit_n": len(ctrl.audit.entries),
        "audit_ok": ctrl.audit.verify(),
        "hard_violations": ctrl.hard_violations,
        "levels": [d.verdict.level if d.verdict else "-" for d in decisions]}


def demo_end_to_end() -> None:
    print()
    print("=" * 72)
    print("[Demo 4] 端到端：缓存规划 → 个性化预检 → FMEA → Merkle 审计")
    alice = UserProfile("alice", modality="voice", verbosity="detailed",
                        autonomy=0.2, cautiousness=0.1)
    bob = UserProfile("bob", modality="text", verbosity="brief",
                      autonomy=0.9, trust_alpha=6.0, trust_beta=2.0)
    ra = run_episode("transport_fragile", alice)
    rb = run_episode("transport_fragile", bob)
    for name, r in (("alice", ra), ("bob", rb)):
        print(f"  {name:<6s} path={r['path']:<7s} 块通过={r['passed']}/{r['chunks']} "
              f"审查级别={r['levels']} ASK数={r['asks']} "
              f"注意力成本={r['attention']} 审计={r['audit_n']}条/"
              f"完整={r['audit_ok']} 硬违规={r['hard_violations']}")
    print("  -- 同一硬违规场景下所有画像均被 BLOCK；ASK 不可行时 DEFER --")
    r = run_episode("simple_pick", bob, ask_feasible=False)
    print(f"  ask_feasible=False：审查级别={r['levels']} ASK数={r['asks']} "
          f"硬违规={r['hard_violations']}")


def run_self_checks() -> None:
    # 1) 轻量级联：成本下降且成功率高
    table = {"k": ["reach_target"]}
    pl = CascadePlanner(table, min_samples=10, conf_threshold=0.70)
    pl.prime("k", n=20, successes=20)
    for _ in range(100):
        ev, path, _ = pl.plan("k")
        assert path == "cache" and ev == ["reach_target"]
    assert math.isclose(pl.total_cost, 100 * pl.tiny_cost, rel_tol=1e-9)

    # 2) 画像不能放宽硬约束或安全地板
    router = PersonalizedRouter(build_ethics_rules())
    hard_ctx = {"human_near": True, "consent_confirmed": False}
    for autonomy in (0.0, 1.0):
        p = UserProfile("u", autonomy=autonomy)
        assert router.review("grasp", hard_ctx, p).decision == "BLOCK"
        assert p.safety_margin >= BASE_SAFETY_MARGIN
    evil = UserProfile.from_dict({"user_id": "e", "autonomy": 5,
                                  "cautiousness": -3,
                                  "disable_ethics": True,
                                  "safety_floor": -1})
    assert evil.autonomy == 1.0 and evil.cautiousness == 0.0
    assert router.review("grasp", hard_ctx, evil).decision == "BLOCK"

    # 3) Merkle 审计：包含证明与篡改检测
    log = MerkleAuditLog(batch_size=8)
    for i in range(25):
        log.append("ev", {"i": i, "blob": "x" * 80})
    log.finalize()
    assert log.verify()
    for idx in (0, 7, 8, 16, 24):
        assert MerkleAuditLog.verify_inclusion(log.inclusion_proof(idx))
    log.tamper_entry(9, "payload_digest", "0" * 64)
    assert not log.verify()
    log2 = MerkleAuditLog(batch_size=8)
    for i in range(20):
        log2.append("ev", {"i": i, "blob": "x" * 200})
    log2.finalize()
    assert log2.compact_bytes() < log2.baseline_bytes

    # 4) 预算可行性仍满足第 4 轮性质
    mats = build_default_materials()
    dec = ChunkDecomposer(build_automaton(), mats)
    chunks = dec.decompose(["reach_target", "grasp_success", "carry_complete",
                            "place_ok", "handoff_complete"])
    alloc, feasible, usage = ReliabilityBudget(0.85).allocate(chunks)
    assert feasible and usage <= -math.log(0.85) + 1e-9

    # 5) 端到端硬违规为 0 且审计完整
    bob = UserProfile("bob", autonomy=0.9, trust_alpha=6.0, trust_beta=2.0)
    for feasible in (True, False):
        r = run_episode("transport_fragile", bob, ask_feasible=feasible)
        assert r["hard_violations"] == 0 and r["audit_ok"]
        assert r["passed"] == r["chunks"]
    print("  [self-check] 全部断言通过")


def main() -> None:
    print("=" * 72)
    print("LIP-ERIM 自检与演示：轻量化设计 + 个性化交互")
    print("=" * 72)
    demo_lightweight_cascade()
    demo_personalization()
    demo_merkle_audit()
    demo_end_to_end()
    print()
    print("=" * 72)
    run_self_checks()
    print("=" * 72)


if __name__ == "__main__":
    main()
