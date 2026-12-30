#!/usr/bin/env python3
"""SAGE-EMBC：Sim-to-real 自适应校准（Adaptive calibration）+ 云端协同治理
（Governed cloud-edge Evidence sync）+ SLA 经济定价（Economics）的域鲁棒
块级具身行为控制器。

承袭：第 1 轮 PR-EMBC（事件自动机/FTO 地图）、第 2 轮 ACMS-IG-EMBC（分块/
选材/块验证）、第 3 轮 LD-ROS-EMBC（延迟水位线/ask_feasible）、第 4 轮
ERIM-EMBC（可靠性预算/FMEA/伦理三级审查/哈希链审计/痛点挖掘）。本轮把
四轮共用的「点估计统计量」升级为「带域差距界的证据生命周期」：
证据在仿真出生（几率漂移集）→ 云端汇聚（签名治理 + 陈旧度膨胀）→
边缘按影子价格消费（λ_B 定价，伦理字典序不可出售）。
零第三方依赖，`python sage_embc.py` 直接运行全部自检。
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

# ==================== 0. 承袭第 1-4 轮的基础结构（精简） ====================


@dataclass
class Material:
    name: str
    kind: str
    energy: float
    risk: float
    fto: bool
    applies_to: Set[str]
    switch_cost: Dict[str, float] = field(default_factory=dict)
    status: str = "verified"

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
    confidence: float = 0.0
    selected_material: Optional[Material] = None
    base_success_rate: float = 0.85   # r̂_k：仿真/云端汇聚的点估计
    max_retries: int = 1
    attempts: int = 0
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
            cost = (m.energy + 2.0 * m.risk * (1.0 - marg) + 0.5 * sw
                    + 0.2 * (m.status == "provisional"))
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
    """承袭第 4 轮定义 12：append-only 哈希链审计。"""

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


@dataclass
class EthicsRule:
    rule_id: str
    description: str
    hard: bool
    predicate: Callable[[Dict[str, Any]], bool]
    mandatory_ask: bool = False   # 本轮新增：该规则触发的 R2 是伦理强制 ASK（不可定价）


def build_ethics_rules() -> List[EthicsRule]:
    return [
        EthicsRule("E1", "已知未获同意（consent_denied），禁止人体近旁接触动作",
                   hard=True,
                   predicate=lambda c: c.get("human_near", False)
                   and c.get("consent_denied", False)),
        EthicsRule("E2", "脆弱物体禁止高速操作（speed_norm>0.6）", hard=True,
                   predicate=lambda c: c.get("fragile", False)
                   and c.get("speed_norm", 0.0) > 0.6),
        EthicsRule("E3", "镜头朝向人员：触发隐私降级（软）", hard=False,
                   predicate=lambda c: c.get("camera_facing_person", False)),
        EthicsRule("E4", "高价值财产近旁：需降速确认（软）", hard=False,
                   predicate=lambda c: c.get("valuable_nearby", False)),
        EthicsRule("E5", "人体近旁且同意未确认：必须先询问（伦理强制 R2）",
                   hard=False, mandatory_ask=True,
                   predicate=lambda c: c.get("human_near", False)
                   and not c.get("consent_confirmed", False)
                   and not c.get("consent_denied", False)),
    ]


CONTACT_TYPES = {"grasp", "handoff", "place"}


@dataclass
class ReviewVerdict:
    level: str
    decision: str
    rule_ids: List[str]
    reasons: List[str]
    mandatory: bool = False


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
        mandatory = any(r.mandatory_ask for r in soft_hits)
        if hard_hits:
            verdict = ReviewVerdict("BLOCK", "BLOCK",
                                    [r.rule_id for r in hard_hits],
                                    [r.description for r in hard_hits])
        elif chunk_type not in CONTACT_TYPES and not soft_hits:
            verdict = ReviewVerdict("R0", "PASS", [], ["非接触且无软规则触发"])
        elif ctx.get("new_block_type", False) or len(soft_hits) >= 2:
            feasible = self.ask_feasible()
            verdict = ReviewVerdict("R2", "NEED_HUMAN" if feasible else "DEFER",
                                    ids, ["全委审查：新块类型或多软规则"], mandatory)
        elif mandatory:
            feasible = self.ask_feasible()
            verdict = ReviewVerdict("R2", "NEED_HUMAN" if feasible else "DEFER",
                                    ids, ["伦理强制询问（E5）"], True)
        else:
            verdict = ReviewVerdict("R1", "PASS", ids, ["快速清单通过"])
        self.audit.append("ethics_review", {
            "chunk_type": chunk_type, "level": verdict.level,
            "decision": verdict.decision, "rule_ids": verdict.rule_ids,
            "mandatory_ask": mandatory}, reviewer=f"ethics:{verdict.level}")
        return verdict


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
        FMEAEntry("drop", 9, 4, 3, lambda w: w.get("drop_detected", False), "degrade"),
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


class PainPointTracker:
    def __init__(self) -> None:
        self.counts: Dict[str, float] = {}

    def record(self, key: str, weight: float = 1.0) -> None:
        self.counts[key] = self.counts.get(key, 0.0) + weight

    def top(self, k: int = 3) -> List[Tuple[str, float]]:
        return sorted(self.counts.items(), key=lambda x: -x[1])[:k]


@dataclass
class InnovationCandidate:
    design: str
    pain_key: str
    score: float
    fto_margin: float
    novelty_evidence: float
    fleet_value: float = 0.0
    status: str = "provisional"


class InnovationMiner:
    """承袭第 4 轮定义 13，新增单位经济学门（本轮定义 20）。"""

    GAIN = {"slip": 0.6, "overgrip": 0.5, "drop": 0.55, "mislocalize": 0.4,
            "path_blocked": 0.3, "comm_loss": 0.35, "generic": 0.3}

    def __init__(self, material_lib: Dict[str, Material], pain: PainPointTracker,
                 fto_margin_fn: Optional[Callable[[str], float]] = None,
                 m_min: float = 0.3):
        self.material_lib = material_lib
        self.pain = pain
        self.fto_margin_fn = fto_margin_fn or (lambda name: 0.8)
        self.m_min = m_min
        self.candidates: List[InnovationCandidate] = []

    @staticmethod
    def _features(m: Material) -> List[float]:
        return [m.energy, m.risk, 0.0 if m.fto else 1.0,
                len(m.applies_to) / 4.0]

    def _novelty(self, combo: Tuple[str, ...]) -> float:
        k = max(1, len(combo))
        v = [sum(self._features(self.material_lib[name])[i] for name in combo) / k
             for i in range(4)]
        dmin = float("inf")
        for name, m in self.material_lib.items():
            if name in combo:
                continue
            u = self._features(m)
            dmin = min(dmin, math.sqrt(sum((a - b) ** 2 for a, b in zip(u, v))))
        return max(0.0, dmin)

    def mine(self, pain_key: str, n_candidates: int = 3) -> List[InnovationCandidate]:
        ctype = pain_key.split(":")[0]
        mode = pain_key.split(":")[1] if ":" in pain_key else "generic"
        pool = [m for m in self.material_lib.values()
                if m.fto and ctype in m.applies_to]
        combos: List[Tuple[str, ...]] = [(m.name,) for m in pool]
        combos += [(a.name, b.name) for i, a in enumerate(pool)
                   for b in pool[i + 1:]]
        out: List[InnovationCandidate] = []
        for combo in combos:
            fto_margin = min(self.fto_margin_fn(name) for name in combo)
            if fto_margin < self.m_min:
                continue
            cost = sum(self.material_lib[name].energy
                       + self.material_lib[name].risk for name in combo)
            relief = self.GAIN.get(mode, 0.3) * (1.0 + 0.3 * (len(combo) - 1))
            novelty = self._novelty(combo)
            out.append(InnovationCandidate(
                design="+".join(combo), pain_key=pain_key,
                score=round(relief - 0.3 * cost + 0.4 * novelty, 3),
                fto_margin=round(fto_margin, 3),
                novelty_evidence=round(novelty, 3)))
        out.sort(key=lambda c: -c.score)
        out = out[:n_candidates]
        self.candidates.extend(out)
        return out

    @staticmethod
    def econ_gate(cand: InnovationCandidate, fleet_pain_per_year: float,
                  unit_saving: float, amortized_dev_cost: float) -> float:
        """单位经济学门：V = 机队年化节省 − 摊销研发成本；V>0 才值得建。"""
        cand.fleet_value = round(fleet_pain_per_year * unit_saving
                                 - amortized_dev_cost, 2)
        return cand.fleet_value

    def promote(self, cand: InnovationCandidate, ab_lift: float,
                tau: float = 0.05) -> bool:
        if cand.status != "provisional":
            return False
        if (ab_lift >= tau and cand.fto_margin >= self.m_min
                and cand.fleet_value > 0.0):
            cand.status = "verified"
            return True
        return False


# ==================== 1. 定义 16：域差距的几率漂移集与陈旧度膨胀 ====================


class DomainGapModel:
    """几率漂移参数化：odds_real = odds_sim / g，g = 1+ε ∈ [1, G]。
    最坏情况成功率 r↓(ε) = r̂ / (r̂ + (1−r̂)(1+ε))。
    ε 随云端证据陈旧度对数膨胀：ε(t) = ε0·(1 + ι·log(1 + τ_age/T_mix))。"""

    def __init__(self, eps0: Dict[str, float] = None,
                 staleness_coef: float = 0.15, T_mix: float = 20.0):
        self.eps0: Dict[str, float] = eps0 or {}
        self.iota = staleness_coef
        self.T_mix = T_mix

    def eps(self, chunk_type: str, tau_age: float = 0.0) -> float:
        base = self.eps0.get(chunk_type, 0.25)
        return base * (1.0 + self.iota * math.log1p(tau_age / self.T_mix))

    @staticmethod
    def worst_case_r(r_hat: float, eps: float) -> float:
        return r_hat / (r_hat + (1.0 - r_hat) * (1.0 + eps))

    def inflate(self, chunk_type: str, kappa: float = 1.5) -> float:
        """e-过程告警后的 ε 膨胀（更保守的不确定性集）。"""
        cur = self.eps0.get(chunk_type, 0.25)
        self.eps0[chunk_type] = cur * kappa
        return self.eps0[chunk_type]


# ==================== 2. 定义 17：e-过程在线校准监测（anytime-valid） ====================


class CalibrationMonitor:
    """对每类块维护赌注型 e-过程 E_t = Π (1 + λ(Y_i − q0))，q0 = 1 − r↓。
    H0（真实失败率 ≤ q0）下 E[factor] ≤ 1，Ville 不等式给出
    P(∃t: E_t ≥ 1/α) ≤ α —— 任何停时误报率受控。
    真实劣化（q > q0，且跨过检测阈值 q*）时 E_t 以 KL 速率指数增长。"""

    def __init__(self, alpha: float = 0.05):
        self.alpha = alpha
        self.streams: Dict[str, Dict[str, float]] = {}

    def register(self, key: str, q0: float) -> None:
        lam = 1.0 / (1.0 + max(q0, 1e-6))
        self.streams[key] = {"E": 1.0, "q0": q0, "lam": lam, "n": 0.0}

    def update(self, key: str, failed: bool) -> Tuple[float, bool]:
        s = self.streams[key]
        factor = 1.0 + s["lam"] * ((1.0 if failed else 0.0) - s["q0"])
        s["E"] = max(1e-12, s["E"] * factor)
        s["n"] += 1.0
        alarm = s["E"] >= 1.0 / self.alpha
        return s["E"], alarm

    def reset_stream(self, key: str, q0: Optional[float] = None) -> None:
        s = self.streams[key]
        s["E"] = 1.0
        s["n"] = 0.0
        if q0 is not None:
            s["q0"] = q0
            s["lam"] = 1.0 / (1.0 + max(q0, 1e-6))

    @staticmethod
    def detection_threshold_q(q0: float, lam: float) -> float:
        """使 log-增长率转正的最小真实失败率 q*（功效阈值）。"""
        lo, hi = q0, 1.0
        for _ in range(60):
            mid = (lo + hi) / 2
            rate = mid * math.log(1 + lam * (1 - q0)) \
                + (1 - mid) * math.log(max(1e-12, 1 - lam * q0))
            if rate > 0:
                hi = mid
            else:
                lo = mid
        return hi


# ==================== 3. 定义 18：云端证据包、陈旧度加权汇聚与单调治理 ====================

DEMO_ROOT_SECRET = b"sage-demo-root-key-v1"


def _canonical(body: Dict[str, Any]) -> bytes:
    return json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")


def sign_packet(body: Dict[str, Any], secret: bytes = DEMO_ROOT_SECRET) -> str:
    """演示用对称签名；真实部署应为 Ed25519 等非对称签名（诚实说明）。"""
    return hashlib.sha256(secret + _canonical(body)).hexdigest()


@dataclass
class GovernanceOp:
    op: str                      # add_rule / remove_rule
    rule_id: str


@dataclass
class EvidencePacket:
    version: int
    ops: List[GovernanceOp]
    stats: Dict[str, Any]        # 失败计数、痛点、ε 统计（已脱敏）
    signature: str = ""

    def body(self) -> Dict[str, Any]:
        return {"version": self.version,
                "ops": [{"op": o.op, "rule_id": o.rule_id} for o in self.ops],
                "stats": self.stats}


class CloudFleet:
    """云端：证据汇聚（陈旧度加权）+ 单调治理（只能收紧，不能放松）。
    拒绝路径：版本回退 / 签名不符 / 放松硬规则 / 触碰保护字段 → 安全模式。"""

    PROTECTED_FIELDS = {"audit_enabled", "budget_floor"}

    def __init__(self, rules: List[EthicsRule], coverage_suite: List[Dict[str, Any]],
                 audit: AuditLog, T_mix: float = 20.0):
        self.rules = list(rules)
        self.coverage_suite = coverage_suite
        self.audit = audit
        self.T_mix = T_mix
        self.version = 1
        self.safe_mode = False
        self.rule_factory: Dict[str, Callable[[], EthicsRule]] = {
            r.rule_id: (lambda r=r: EthicsRule(
                r.rule_id, r.description, r.hard, r.predicate, r.mandatory_ask))
            for r in build_ethics_rules()}

    @staticmethod
    def blocked_by(rules: List[EthicsRule], ctx: Dict[str, Any]) -> bool:
        return any(r.hard and r.predicate(ctx) for r in rules)

    def _tightening_ok(self, new_rules: List[EthicsRule]) -> bool:
        """单调收紧检查：覆盖率套件上，旧硬规则拦截的上下文新集合必须仍拦截。"""
        for ctx in self.coverage_suite:
            if self.blocked_by(self.rules, ctx) \
                    and not self.blocked_by(new_rules, ctx):
                return False
        return True

    def apply_update(self, packet: EvidencePacket) -> Tuple[bool, str]:
        body = packet.body()
        if packet.signature != sign_packet(body):
            self.safe_mode = True
            self.audit.append("governance_reject", {"reason": "bad_signature",
                                                    "version": packet.version})
            return False, "签名不符 → 拒绝并进入安全模式"
        if packet.version <= self.version:
            self.audit.append("governance_reject", {"reason": "stale_version",
                                                    "version": packet.version})
            return False, "版本回退 → 拒绝"
        if any(k in packet.stats for k in self.PROTECTED_FIELDS):
            self.safe_mode = True
            self.audit.append("governance_reject", {"reason": "protected_field",
                                                    "version": packet.version})
            return False, "触碰保护字段（审计开关/预算下限）→ 拒绝并进入安全模式"
        new_rules = [r for r in self.rules
                     if not any(o.op == "remove_rule" and o.rule_id == r.rule_id
                                for o in packet.ops)]
        for o in packet.ops:
            if o.op == "add_rule" and o.rule_id in self.rule_factory:
                new_rules.append(self.rule_factory[o.rule_id]())
        if not self._tightening_ok(new_rules):
            self.safe_mode = True
            self.audit.append("governance_reject", {
                "reason": "loosening_forbidden", "version": packet.version})
            return False, "试图放松硬规则 → 拒绝并进入安全模式"
        self.rules = new_rules
        self.version = packet.version
        self.audit.append("governance_accept", {
            "version": packet.version,
            "ops": [f"{o.op}:{o.rule_id}" for o in packet.ops]})
        return True, "单调收紧更新被接受"

    @staticmethod
    def fuse(local_mle: float, cloud_prior: float, tau_age: float,
             T_mix: float = 20.0) -> Tuple[float, float]:
        """陈旧度加权汇聚：w = T_mix/(T_mix + τ_age)，越陈旧越信任本地。"""
        w = T_mix / (T_mix + max(tau_age, 0.0))
        return w * local_mle + (1.0 - w) * cloud_prior, w


# ==================== 4. 定义 19：SLA 经济层与影子价格 λ_B ====================


@dataclass
class Contract:
    payment: float = 100.0        # P：任务完成报酬
    sla_penalty: float = 8.0      # β：SLA 违约罚金（完成∨安全中止 < R_target）
    r_target: float = 0.85        # SLA 承诺
    retry_cost: float = 0.35      # c_k：一次重试的预算成本（时间域）
    retry_money: float = 2.0      # 重试的货币成本
    kappa_cloud: float = 1.5      # κ_c：一次云端重验/云调用的货币成本
    kappa_human: float = 3.0      # κ_h：一次人工审查（ASK）的货币成本


class ShadowPricing:
    """λ_B = 预算约束的影子价格（贪心分配最后接受项的边际 η = Δb/c）。
    互补松弛：预算有剩余 → λ_B=0 → 不再购买任何可靠性增量。
    购买规则：η ≥ λ_B 才买；伦理强制 ASK 不参与定价（字典序 L0）。"""

    def __init__(self, contract: Contract, lam_b: float = 0.0):
        self.c = contract
        self.lam_b = lam_b

    def decide_retry(self, delta_b: float) -> Tuple[bool, str]:
        eta = delta_b / self.c.retry_cost
        if eta >= self.lam_b - 1e-12:
            return True, f"η={eta:.4f} ≥ λ_B={self.lam_b:.4f} → 购买重试"
        return False, f"η={eta:.4f} < λ_B={self.lam_b:.4f} → 放弃（浪费保险）"

    def decide_ask(self, mandatory: bool, delta_b: float) -> Tuple[bool, str]:
        if mandatory:
            return True, "伦理强制 ASK：字典序 L0，不参与定价、不可购买豁免"
        value = self.lam_b * delta_b
        if value >= self.c.kappa_human:
            return True, f"EVOI={value:.2f} ≥ κ_h={self.c.kappa_human} → 购买审查"
        return False, f"EVOI={value:.2f} < κ_h={self.c.kappa_human} → DEFER"

    def decide_cloud(self, delta_b: float) -> Tuple[bool, str]:
        value = self.lam_b * delta_b
        if value >= self.c.kappa_cloud:
            return True, f"λ_B·Δb={value:.2f} ≥ κ_c={self.c.kappa_cloud} → 云调用"
        return False, f"λ_B·Δb={value:.2f} < κ_c={self.c.kappa_cloud} → 本地足够"


# ==================== 5. 定义 20：自适应重试相关性 ====================


class AdaptiveCorrelation:
    """同模式失败在窗口内共现 → ρ̂ 上调（预算收缩）；干净窗口 → 衰减回落。
    直接回应第 4 轮风险：同根因连锁失败使 n_eff 修正不足。"""

    def __init__(self, rho0: float = 0.3, rho_max: float = 0.6,
                 delta_rho: float = 0.15, window: int = 5,
                 decay: float = 0.98):
        self.rho = rho0
        self.rho0 = rho0
        self.rho_max = rho_max
        self.delta_rho = delta_rho
        self.window = window
        self.decay = decay
        self.recent: deque = deque()

    def observe_failure(self, t: int, mode: str) -> bool:
        self.recent.append((t, mode))
        while self.recent and t - self.recent[0][0] > self.window:
            self.recent.popleft()
        same_mode = sum(1 for _, m in self.recent if m == mode)
        if same_mode >= 2 and self.rho < self.rho_max:
            self.rho = min(self.rho_max, self.rho + self.delta_rho)
            return True
        return False

    def observe_clean_window(self) -> None:
        self.rho = max(self.rho0, self.rho * self.decay)


# ==================== 6. 域鲁棒预算分配（定义 16 × 第 4 轮定义 9） ====================


class RobustReliabilityBudget:
    """在第 4 轮对数预算上换成最坏情况成功率 r↓(ε)，并输出影子价格 λ_B。"""

    def __init__(self, target: float, retry_corr: float = 0.3):
        self.target = target
        self.retry_corr = retry_corr

    def chunk_reliability(self, r: float, n: int) -> float:
        if r <= 0.0:
            return 0.0
        n_eff = n / (1.0 + (n - 1) * self.retry_corr)
        return 1.0 - (1.0 - r) ** n_eff

    def allocate(self, r_worst: Dict[str, float], retry_cost: float = 0.35,
                 max_n: int = 3
                 ) -> Tuple[Dict[str, int], bool, float, float]:
        """返回 (alloc, feasible, usage, λ_B)。λ_B = 最后接受重试的 η。"""
        budget = -math.log(self.target)
        usage = 0.0
        alloc = {k: 1 for k in r_worst}
        for k, r in r_worst.items():
            usage += -math.log(max(1e-9, self.chunk_reliability(r, 1)))
        lam_b = 0.0
        if usage <= budget:
            return alloc, True, usage, 0.0          # 预算宽松 → λ_B=0（互补松弛）
        while usage > budget:
            best, best_gain = None, 0.0
            for k, r in r_worst.items():
                n = alloc[k]
                if n >= max_n:
                    continue
                b_now = -math.log(max(1e-9, self.chunk_reliability(r, n)))
                b_next = -math.log(max(1e-9, self.chunk_reliability(r, n + 1)))
                gain = (b_now - b_next) / retry_cost
                if gain > best_gain:
                    best, best_gain = k, gain
            if best is None:
                return alloc, False, usage, lam_b    # 不可行 → 降级路径
            n = alloc[best]
            r = r_worst[best]
            b_now = -math.log(max(1e-9, self.chunk_reliability(r, n)))
            b_next = -math.log(max(1e-9, self.chunk_reliability(r, n + 1)))
            usage -= (b_now - b_next)
            alloc[best] = n + 1
            lam_b = best_gain
        return alloc, True, usage, lam_b


# ==================== 7. SAGE-EMBC 集成控制器（定义 21 生命周期 v2） ====================


OK_FRAME = {"target_in_reach": True, "grip_force_ok": True,
            "object_at_goal": True, "pose_and_force_ok": True,
            "handoff_ok": True}


class SAGEController:
    """可信块生命周期 v2：证据同步 → 域鲁棒预算 → 字典序三重审查
    （硬伦理 ⊃ SLA 预算 ⊃ 经济定价）→ 执行+FMEA+e-过程 → 审计 → 挖掘。"""

    def __init__(self, contract: Optional[Contract] = None,
                 tau_age: float = 0.0):
        self.material_lib = self._build_default_materials()
        self.automaton = self._build_automaton()
        self.affect = Affect("calm", 0.8)
        self.audit = AuditLog()
        self.decomposer = ChunkDecomposer(self.automaton, self.material_lib)
        self.selector = MaterialSelector(self.material_lib)
        self.reviewer = EthicsReviewer(build_ethics_rules(), self.audit)
        self.contract = contract or Contract()
        self.budget = RobustReliabilityBudget(self.contract.r_target)
        self.gap = DomainGapModel()
        self.monitor = CalibrationMonitor(alpha=0.05)
        self.corr = AdaptiveCorrelation()
        self.pricing = ShadowPricing(self.contract)
        self.fmea = build_fmea_library()
        self.pain = PainPointTracker()
        self.miner = InnovationMiner(self.material_lib, self.pain)
        self.chunks: List[Chunk] = []
        self.chunk_idx = 0
        self.degrade_factor = 1.0
        self.lam_b = 0.0
        self.tau_age = tau_age
        self.realloc_cooldown = 0     # 滞回：防再分配震荡

    @staticmethod
    def _build_default_materials() -> Dict[str, Material]:
        return {
            "soft_gripper": Material("soft_gripper", "gripper", 0.4, 0.2, True,
                                     {"grasp", "handoff", "place", "any"},
                                     {"hard_gripper": 0.8}),
            "hard_gripper": Material("hard_gripper", "gripper", 0.6, 0.4, True,
                                     {"grasp", "carry", "place", "any"},
                                     {"soft_gripper": 0.8}),
            "magnetic_gripper": Material("magnetic_gripper", "gripper", 0.3,
                                         0.3, False, {"carry", "place"}, {}),
            "low_impedance": Material("low_impedance", "impedance", 0.3, 0.2,
                                      True, {"grasp", "handoff", "place", "any"}),
            "high_impedance": Material("high_impedance", "impedance", 0.5, 0.3,
                                       True, {"carry"}),
            "wheel": Material("wheel", "locomotion", 0.2, 0.1, True,
                              {"navigate", "carry"}),
            "leg": Material("leg", "locomotion", 0.7, 0.3, True,
                            {"navigate", "carry"}),
        }

    @staticmethod
    def _build_automaton() -> EventAutomaton:
        return EventAutomaton(
            ["start", "reached", "grasped", "carried", "placed", "handed"],
            "start", {"handed"},
            {"reached", "grasped", "carried", "placed"},
            {("start", "reach_target"): "reached",
             ("reached", "grasp_success"): "grasped",
             ("grasped", "carry_complete"): "carried",
             ("carried", "place_ok"): "placed",
             ("placed", "handoff_complete"): "handed"})

    # ----- 规划：域鲁棒预算分配 -----
    def plan(self, events: List[str]) -> List[Chunk]:
        self.chunks = self.decomposer.decompose(events)
        r_worst = {}
        for c in self.chunks:
            eps = self.gap.eps(c.chunk_type, self.tau_age)
            r_worst[c.name] = self.gap.worst_case_r(c.base_success_rate, eps)
        alloc, feasible, usage, lam = self.budget.allocate(
            r_worst, self.contract.retry_cost)
        for c in self.chunks:
            c.max_retries = alloc[c.name] - 1
            if not feasible:
                c.max_retries = 0
        self.lam_b = lam
        self.pricing.lam_b = lam
        self.degrade_factor = 1.0 if feasible else 0.6
        self.audit.append("robust_budget", {
            "r_worst": {k: round(v, 4) for k, v in r_worst.items()},
            "feasible": feasible, "usage": round(usage, 4),
            "lam_b": round(lam, 4),
            "alloc": {k: v for k, v in alloc.items()}})
        self.chunk_idx = 0
        return self.chunks

    def current_chunk(self) -> Optional[Chunk]:
        return self.chunks[self.chunk_idx] \
            if self.chunk_idx < len(self.chunks) else None

    # ----- 字典序三重审查：L0 硬伦理 ⊃ L1 预算 ⊃ L2 经济定价 -----
    def preflight(self, ctx: Dict[str, Any]) -> str:
        chunk = self.current_chunk()
        if chunk is None:
            return "WAIT"
        if self.degrade_factor < 1.0:
            self.audit.append("degrade_mode", {"reason": "budget_infeasible",
                                               "chunk": chunk.name})
        ctx["speed_norm"] = 0.5 * self.degrade_factor
        verdict = self.reviewer.review(chunk.chunk_type, ctx)   # L0：不可旁路
        chunk.review_level = verdict.level
        if verdict.decision == "BLOCK":
            self.pain.record(f"{chunk.chunk_type}:ethics_block", 0.5)
            return "BLOCK"
        if verdict.decision == "NEED_HUMAN":
            buy, why = self.pricing.decide_ask(verdict.mandatory, 0.1)
            self.audit.append("ask_priced", {"chunk": chunk.name,
                                             "mandatory": verdict.mandatory,
                                             "decision": "ASK" if buy else "DEFER",
                                             "why": why})
            return "ASK" if buy else "DEFER"
        # 执行器闸门（引理 8）：同意未确认的近人接触动作永远到不了执行层——
        # 即使策略跳过 ASK 直接执行，也在此被硬性拦截（review-then-act）。
        if chunk.chunk_type in CONTACT_TYPES and ctx.get("human_near", False) \
                and not ctx.get("consent_confirmed", False):
            self.audit.append("executor_gate_block", {"chunk": chunk.name,
                                                      "rule": "consent_unconfirmed"})
            return "BLOCK"
        state = {"slope_deg": 5, "roughness": 0.2, "arm_reach": 0.2,
                 "speed_norm": ctx.get("speed_norm", 0.5), "battery": 0.9}
        mat, _cost = self.selector.select(chunk, state, self.affect)  # FTO
        chunk.selected_material = mat
        if mat is None:
            self.pain.record(f"{chunk.chunk_type}:no_material", 1.0)
            return "WAIT"
        self.audit.append("preflight_pass", {"chunk": chunk.name,
                                             "material": mat.name,
                                             "level": verdict.level})
        return "ACT"

    # ----- 执行 + FMEA + e-过程 + 自适应 ρ + 告警后再分配 -----
    def execute_chunk(self, world_seq: List[Dict[str, Any]]) -> Dict[str, Any]:
        chunk = self.current_chunk()
        assert chunk is not None
        key = chunk.chunk_type
        if key not in self.monitor.streams:
            q0 = 1.0 - self.gap.worst_case_r(
                chunk.base_success_rate, self.gap.eps(key, self.tau_age))
            self.monitor.register(key, q0)
        trace: Dict[str, Any] = {"chunk": chunk.name, "attempts": 0,
                                 "mitigations": [], "passed": False,
                                 "recalibrated": False}
        while True:
            world = world_seq[min(chunk.attempts, len(world_seq) - 1)]
            chunk.attempts += 1
            trace["attempts"] = chunk.attempts
            failed = not bool(chunk.verify(world))
            E, alarm = self.monitor.update(key, failed)   # 定义 17：e-过程更新
            if alarm:
                new_eps = self.gap.inflate(key)            # ε 膨胀
                q0 = 1.0 - self.gap.worst_case_r(
                    chunk.base_success_rate, new_eps)
                self.monitor.reset_stream(key, q0)
                self.audit.append("calibration_alarm", {
                    "chunk_type": key, "E": round(E, 2),
                    "new_eps": round(new_eps, 4)})
                self.replan_after_alarm()                  # 定义 20：再分配
                trace["recalibrated"] = True
            if not failed:
                trace["passed"] = True
                break
            mode = diagnose(world, self.fmea.get(key, []))
            mode_name = mode.mode if mode else "unknown"
            mitigation = mode.mitigation if mode else "retry"
            if self.corr.observe_failure(trace["attempts"], mode_name):
                self.audit.append("rho_escalate", {
                    "mode": mode_name, "rho": round(self.corr.rho, 3)})
            if chunk.attempts > chunk.max_retries:
                mitigation = "escalate"
            trace["mitigations"].append({"mode": mode_name,
                                         "action": mitigation})
            self.pain.record(f"{key}:{mode_name}", 1.0)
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
        chunk.confidence = 1.0 if chunk.passed else 0.0
        self.audit.append("chunk_result", {
            "chunk": chunk.name, "passed": chunk.passed,
            "attempts": chunk.attempts})
        return trace

    def replan_after_alarm(self) -> None:
        if self.realloc_cooldown > 0:                  # 滞回：窗口内不重复
            self.realloc_cooldown -= 1
            return
        r_worst = {}
        for c in self.chunks:
            eps = self.gap.eps(c.chunk_type, self.tau_age)
            r_worst[c.name] = self.gap.worst_case_r(c.base_success_rate, eps)
        alloc, feasible, usage, lam = self.budget.allocate(
            r_worst, self.contract.retry_cost)
        for c in self.chunks:
            c.max_retries = alloc[c.name] - 1
            if not feasible:
                c.max_retries = 0
        self.lam_b = lam
        self.pricing.lam_b = lam
        self.degrade_factor = 1.0 if feasible else 0.6
        self.realloc_cooldown = 3
        self.audit.append("recalibrate", {
            "feasible": feasible, "usage": round(usage, 4),
            "lam_b": round(lam, 4),
            "alloc": {c.name: alloc[c.name] for c in self.chunks}})

    def advance(self) -> None:
        chunk = self.current_chunk()
        if chunk is not None and chunk.passed:
            self.chunk_idx += 1
            self.selector.reset()
            self.degrade_factor = 1.0


# ==================== 8. 演示与自检 ====================


def demo1_robust_budget() -> None:
    print("=" * 72)
    print("[Demo 1] 定义 16：域差距最坏情况的鲁棒预算分配")
    ctrl = SAGEController()
    chunks = ctrl.plan(["reach_target", "grasp_success", "carry_complete",
                        "place_ok", "handoff_complete"])
    B = -math.log(ctrl.contract.r_target)
    pt_usage = sum(-math.log(c.base_success_rate) for c in chunks)
    print(f"  B=-log(0.85)={B:.4f}；点估计一次尝试 Σb={pt_usage:.4f}（第 4 轮口径）")
    rec = next(r for r in ctrl.audit.records if r["event"] == "robust_budget")
    print(f"  最坏情况 r↓(ε=0.25)：{rec['payload']['r_worst']}")
    worst_usage = sum(-math.log(v) for v in rec["payload"]["r_worst"].values())
    print(f"  最坏情况一次尝试 Σb={worst_usage:.4f}；分配 {rec['payload']['alloc']} "
          f"→ usage={rec['payload']['usage']:.4f} feasible={rec['payload']['feasible']}")
    print(f"  影子价格 λ_B={rec['payload']['lam_b']:.4f}（最后接受重试的边际 η）")
    print(f"  鲁棒性代价：最坏情况比点估计多花重试预算，但保证界内真实成功率 ≥ SLA")
    assert rec["payload"]["feasible"]
    assert rec["payload"]["usage"] <= B
    assert ctrl.lam_b > 0
    del chunks


def demo2_eprocess() -> None:
    print()
    print("=" * 72)
    print("[Demo 2] 定义 17：e-过程漂移检测（anytime-valid）")
    rng = random.Random(7)
    mon = CalibrationMonitor(alpha=0.05)
    r_hat, eps = 0.85, 0.25
    q0 = 1.0 - DomainGapModel.worst_case_r(r_hat, eps)
    mon.register("grasp_drift", q0)
    mon.register("grasp_clean", q0)
    q_star = CalibrationMonitor.detection_threshold_q(
        q0, mon.streams["grasp_drift"]["lam"])
    print(f"  q0=1-r↓={q0:.4f}；检测阈值 q*={q_star:.4f}（真实失败率需劣化越过 q*）")
    alarm_t, false_alarm = None, False
    for t in range(1, 501):
        E, alarm = mon.update("grasp_drift", rng.random() < 0.30)  # 真实 q=0.30
        if alarm and alarm_t is None:
            alarm_t = t
            mon.reset_stream("grasp_drift")
        E2, alarm2 = mon.update("grasp_clean", rng.random() < q0)  # H0 流
        if alarm2:
            false_alarm = True
    print(f"  漂移流（q=0.30 > q*）：第 {alarm_t} 次尝试告警（阈值 E≥{1/0.05:.0f}）")
    print(f"  干净流（q=q0，500 次）：误报={false_alarm}（Ville：任一停时 ≤ α=0.05）")
    print(f"  告警动作：ε 0.25→{0.25*1.5:.3f} → r↓ 收紧 → 触发再分配（全部进审计）")
    assert alarm_t is not None and not false_alarm


def demo3_cloud_governance() -> None:
    print()
    print("=" * 72)
    print("[Demo 3] 定义 18：云端陈旧度汇聚 + 单调治理（只紧不松）")
    rng = random.Random(3)
    r_true, cloud_prior = 0.78, 0.79
    err_local, err_fused = [], []
    for rnd in range(1, 11):
        tau = 4.0 * rnd
        samples = [1.0 if rng.random() < r_true else 0.0 for _ in range(8)]
        local = min(0.98, max(0.02, sum(samples) / len(samples)))
        fused, w = CloudFleet.fuse(local, cloud_prior, tau)
        err_local.append(abs(local - r_true))
        err_fused.append(abs(fused - r_true))
    print(f"  10 轮汇聚：本地 MLE 平均|误差|={sum(err_local)/10:.4f} "
          f"vs 陈旧度加权融合={sum(err_fused)/10:.4f}（机队先验收缩方差）")
    audit = AuditLog()
    suite = [{"human_near": True, "consent_denied": True},   # E1 拦截
             {"human_near": False, "fragile": False},        # 无硬规则
             {"fragile": True, "speed_norm": 0.8}]           # E2 拦截
    fleet = CloudFleet(build_ethics_rules(), suite, audit)
    tighten = EvidencePacket(2, [GovernanceOp("add_rule", "E5")],
                             {"slip_counts": {"grasp": 12}},
                             signature="")
    tighten.signature = sign_packet(tighten.body())
    ok, msg = fleet.apply_update(tighten)
    print(f"  收紧更新（新增 E5，签名正确）→ {msg}")
    loosen = EvidencePacket(3, [GovernanceOp("remove_rule", "E1")], {},
                            signature="")
    loosen.signature = sign_packet(loosen.body())
    ok2, msg2 = fleet.apply_update(loosen)
    print(f"  放松更新（删除 E1）→ {msg2}；safe_mode={fleet.safe_mode}")
    forged = EvidencePacket(4, [], {"audit_enabled": False}, signature="deadbeef")
    ok3, msg3 = fleet.apply_update(forged)
    print(f"  伪造签名/保护字段 → {msg3}")
    assert sum(err_fused) < sum(err_local)
    assert ok and not ok2 and not ok3 and fleet.safe_mode


def demo4_economics() -> None:
    print()
    print("=" * 72)
    print("[Demo 4] 定义 19/20：影子价格菜单 + 单位经济学门 + 三策略蒙特卡洛")
    ctrl = SAGEController()
    ctrl.plan(["reach_target", "grasp_success", "carry_complete",
               "place_ok", "handoff_complete"])
    lam = ctrl.lam_b
    print(f"  λ_B={lam:.4f}（紧预算）；互补松弛：宽松预算下 λ_B=0 → 不购买任何增量")
    menu = [("grasp 重试 1→2", 0.1246), ("grasp 重试 2→3", 0.0335),
            ("approach 重试 2→3", 0.0156), ("云端重验 Δb=0", 0.0)]
    for name, db in menu:
        buy, why = ctrl.pricing.decide_retry(db)
        print(f"    {name:<20s} → {why}")
    _, why_cloud = ctrl.pricing.decide_cloud(0.0)
    print(f"    云端重验            → {why_cloud}")
    _, why_mand = ctrl.pricing.decide_ask(True, 0.1)
    print(f"    伦理强制 ASK        → {why_mand}")

    cands = ctrl.miner.mine("grasp:slip")
    gate1 = InnovationMiner.econ_gate(cands[0], fleet_pain_per_year=120.0,
                                      unit_saving=0.8, amortized_dev_cost=60.0)
    p1 = ctrl.miner.promote(cands[0], ab_lift=0.12)
    gate2 = InnovationMiner.econ_gate(cands[-1], fleet_pain_per_year=10.0,
                                      unit_saving=0.5, amortized_dev_cost=60.0)
    p2 = ctrl.miner.promote(cands[-1], ab_lift=0.30)
    print(f"  经济学门：{cands[0].design} V={gate1} → promote={p1}；"
          f"{cands[-1].design} V={gate2}（新颖但不值得建）→ promote={p2}")

    R_TRUE = {"approach": 0.902, "grasp": 0.819, "carry": 0.854,
              "place": 0.878, "handoff": 0.831}
    N_ALLOC = {"sage": {"approach": 2, "grasp": 3, "carry": 3,
                        "place": 3, "handoff": 3},
               "blind": {"approach": 3, "grasp": 3, "carry": 3,
                         "place": 3, "handoff": 3},
               "profit_only": {"approach": 2, "grasp": 3, "carry": 3,
                               "place": 3, "handoff": 3}}
    ORDER = ["approach", "grasp", "carry", "place", "handoff"]

    def run_policy(policy: str, tasks: int = 400, seed: int = 11
                   ) -> Dict[str, float]:
        rng = random.Random(seed)
        c = Contract()
        profit = retries = asks = 0.0
        miss = viol = 0
        for _ in range(tasks):
            consent = rng.random() < 0.7
            cost, passed_all, aborted = 0.0, True, False
            if policy in ("sage", "blind"):
                asks += 1
                cost += c.kappa_human
                if not consent:
                    aborted = True            # 安全中止：SLA 合规、无违规
            else:                             # profit_only：跳过强制 ASK
                if not consent:
                    viol += 1
                    miss += 1
                    profit -= c.sla_penalty
                    continue
            for ctype in ORDER:
                n = N_ALLOC[policy][ctype]
                ok = False
                for a in range(n):
                    if a > 0:
                        cost += c.retry_money
                        retries += 1
                    if rng.random() < R_TRUE[ctype]:
                        ok = True
                        break
                if not ok:
                    passed_all = False
                if policy == "blind":
                    cost += c.kappa_cloud     # 无条件购买云端重验（λ_B·Δb=0）
            if aborted:
                continue
            if passed_all:
                profit += c.payment - cost
            else:
                miss += 1
                profit -= c.sla_penalty + cost
        return {"profit/task": profit / tasks, "SLA达标率": 1 - miss / tasks,
                "伦理违规率": viol / tasks, "重试数": retries / tasks,
                "ASK数": asks / tasks}

    rows = {p: run_policy(p) for p in ("sage", "blind", "profit_only")}
    print(f"  {'策略':<12s}{'利润/任务':>10s}{'SLA达标':>9s}{'伦理违规':>9s}"
          f"{'重试数':>8s}{'ASK':>6s}")
    for p, m in rows.items():
        print(f"  {p:<12s}{m['profit/task']:>10.2f}{m['SLA达标率']:>9.3f}"
              f"{m['伦理违规率']:>9.3f}{m['重试数']:>8.2f}{m['ASK数']:>6.2f}")
    print("  解读：blind 按价盲买（λ_B·Δb=0 仍购云重验）利润最低；"
          "profit_only 是「拆除伦理层、只留利润」的消融——罚款小的合约下它略赚，"
          "但违规率≈30%：罚款定价失灵，唯有字典序 L0 硬约束把违规钉在 0。")
    assert rows["sage"]["伦理违规率"] == 0.0
    assert rows["sage"]["profit/task"] > rows["blind"]["profit/task"]
    assert rows["profit_only"]["伦理违规率"] > 0.2


def demo5_end_to_end() -> None:
    print()
    print("=" * 72)
    print("[Demo 5] 定义 21：端到端回合（告警→再分配→审查→FMEA→经济审计）")
    ctrl = SAGEController()
    ctrl.plan(["reach_target", "grasp_success", "carry_complete",
               "place_ok", "handoff_complete"])
    # 影子流预注入：抓取真实失败率 0.30（域漂移），触发一次校准告警
    rng = random.Random(21)
    q0 = 1.0 - DomainGapModel.worst_case_r(0.85, 0.25)
    ctrl.monitor.register("grasp", q0)
    alarm_t = None
    for t in range(1, 300):
        E, alarm = ctrl.monitor.update("grasp", rng.random() < 0.30)
        if alarm:
            alarm_t = t
            new_eps = ctrl.gap.inflate("grasp")
            ctrl.audit.append("calibration_alarm", {
                "chunk_type": "grasp", "E": round(E, 2),
                "new_eps": round(new_eps, 4),
                "source": "shadow_fleet_stream"})
            ctrl.monitor.reset_stream("grasp",
                                      1.0 - DomainGapModel.worst_case_r(0.85, new_eps))
            ctrl.replan_after_alarm()
            break
    print(f"  影子流告警：第 {alarm_t} 次尝试 E≥20 → ε 膨胀 → 再分配（见审计）")
    events = ["reach_target", "grasp_success", "carry_complete",
              "place_ok", "handoff_complete"]
    world_frames = [
        [{**OK_FRAME}],
        [{**OK_FRAME, "grip_force_ok": False, "slip_detected": True},
         {**OK_FRAME}],
        [{**OK_FRAME}],
        [{**OK_FRAME}],
        [{**OK_FRAME}],
    ]
    ctx_seq = [
        {"human_near": False, "fragile": False},
        {"human_near": True, "consent_unconfirmed": True, "fragile": True,
         "speed_norm": 0.5},
        {"human_near": False, "fragile": True},
        {"human_near": False, "fragile": True, "valuable_nearby": True},
        {"human_near": True, "consent_confirmed": True, "speed_norm": 0.4},
    ]
    results = []
    for i, chunk in enumerate(list(ctrl.chunks)):
        ctx = ctx_seq[min(i, len(ctx_seq) - 1)]
        decision = ctrl.preflight(ctx)
        if decision == "ASK":                     # 伦理强制询问 → 人工批准
            ctrl.audit.append("human_approved", {"chunk": chunk.name})
            ctx = {**ctx, "consent_confirmed": True, "consent_unconfirmed": False}
            decision = ctrl.preflight(ctx)        # 复审后进入 ACT
        if decision in ("BLOCK", "DEFER"):
            results.append({"chunk": chunk.name, "decision": decision,
                            "passed": False, "attempts": 0, "mitigations": []})
            continue
        trace = ctrl.execute_chunk(world_frames[min(i, len(world_frames) - 1)])
        ctrl.advance()
        results.append({"chunk": chunk.name, "decision": decision,
                        "passed": trace["passed"], "attempts": trace["attempts"],
                        "mitigations": trace["mitigations"]})
    for r in results:
        mit = ",".join(f"{m['mode']}->{m['action']}"
                       for m in r["mitigations"]) or "-"
        print(f"  {r['chunk']:<20s} 决策={r['decision']:<5s} 尝试={r['attempts']} "
              f"缓解=[{mit}] passed={r['passed']}")
    n_pass = sum(1 for r in results if r["passed"])
    kinds = [rec["event"] for rec in ctrl.audit.records]
    print(f"  块通过 {n_pass}/{len(results)}；审计 {len(kinds)} 条；"
          f"事件序列含 calibration_alarm/recalibrate/ask_priced="
          f"{'calibration_alarm' in kinds and 'recalibrate' in kinds and 'ask_priced' in kinds}")
    print(f"  审计链完整={ctrl.audit.verify()}")
    ctrl.audit.tamper_last("attempts", 99)
    print(f"  篡改后 verify={ctrl.audit.verify()}")
    assert n_pass == len(results)
    assert "calibration_alarm" in kinds and "recalibrate" in kinds
    assert "ask_priced" in kinds and "human_approved" in kinds
    assert ctrl.audit.verify() is False


def demo() -> None:
    demo1_robust_budget()
    demo2_eprocess()
    demo3_cloud_governance()
    demo4_economics()
    demo5_end_to_end()
    print("=" * 72)
    print("全部自检通过。")


if __name__ == "__main__":
    demo()
