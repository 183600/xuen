#!/usr/bin/env python3
"""MMT-EMBC: Multi-Modal, Multi-Turn, Contract-grounded Embodied Behavioral Controller.

承袭第 1--4 轮:
- PR-EMBC: 事件自动机 / FTO / 主动交互
- ACMS-IG-EMBC: 动作分块 / 材料选型 / 块验证
- LD-ROS-EMBC: 延迟水位线 / deadline 接口
- ERIM-EMBC: 可靠性预算 / FMEA / 伦理三级审查 / 哈希链审计 / 创新挖掘

本轮新增 (第 5 轮, 灵感词: 多模态交互 / 多轮对话):
1. 带模态折扣的 Dempster-Shafer 证据融合 + 冲突度量 (定义 16);
2. 冲突感知、缺失即升级的 fail-closed 伦理审查 (定义 17);
3. 绑定动作指纹/上下文/时效的多轮对话契约与言语行为状态机 (定义 18);
4. 基于信息增益/代价的多轮提问选择 (定义 19);
5. 对话拒绝/修订驱动的规则候选挖掘, 不自动激活 (定义 20);
6. 携带 turn_id/契约/证据摘要的对话链接哈希链审计 (定义 21).
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple


# ==================== 1. 多模态证据融合 (定义 16) ====================

@dataclass
class Evidence:
    modality: str                 # vision / speech / force / lidar / prior
    prop: str                     # e.g. human_near, consent_confirmed, fragile
    p_true: float                 # 模态给出的命题概率
    confidence: float             # 该条证据自身置信度 in [0,1]
    turn: int                     # 采集轮次（用于判断 stale）
    source: str = "sensor"

    def mass(self, modality_trust: float) -> Tuple[float, float, float]:
        """先按模态可信度折扣: alpha = trust * confidence; 再转 mass 三元组。"""
        alpha = max(0.0, min(1.0, modality_trust * self.confidence))
        p = max(0.0, min(1.0, self.p_true))
        m_true = alpha * p
        m_false = alpha * (1.0 - p)
        theta = max(0.0, 1.0 - m_true - m_false)
        return m_true, m_false, theta


@dataclass
class FusedBelief:
    prop: str
    m_true: float = 0.0
    m_false: float = 0.0
    theta: float = 1.0
    conflict: float = 0.0
    n_sources: int = 0

    @property
    def belief_true(self) -> float:
        return self.m_true

    @property
    def plausibility_true(self) -> float:
        return self.m_true + self.theta

    @property
    def belief_false(self) -> float:
        return self.m_false

    @property
    def plausibility_false(self) -> float:
        return self.m_false + self.theta


def _ds_combine(a: Tuple[float, float, float],
                b: Tuple[float, float, float]) -> Tuple[float, float, float, float]:
    """Dempster 规则; 返回 (mT, mF, mTheta, pairwise_conflict K)."""
    aT, aF, aTh = a
    bT, bF, bTh = b
    K = aT * bF + aF * bT
    denom = max(1e-12, 1.0 - K)
    mT = (aT * bT + aT * bTh + aTh * bT) / denom
    mF = (aF * bF + aF * bTh + aTh * bF) / denom
    mTh = max(0.0, 1.0 - mT - mF)
    return mT, mF, mTh, K


class MultimodalFuser:
    """证据折扣 + DS 融合 + 时效过滤 + 跨轮信任更新。"""

    def __init__(self, trust: Optional[Dict[str, float]] = None,
                 max_age_turns: int = 2):
        self.trust = trust or {"vision": 0.90, "speech": 0.80,
                               "force": 0.85, "prior": 0.50}
        # Beta 计数: trust ~ Beta(a,b)
        self._counts: Dict[str, List[float]] = {
            m: [max(1e-6, a * 10.0), max(1e-6, (1.0 - a) * 10.0)]
            for m, a in self.trust.items()}
        self.max_age_turns = max_age_turns

    def fuse(self, prop: str, evidences: List[Evidence],
             current_turn: int) -> FusedBelief:
        valid = [e for e in evidences
                 if e.prop == prop and current_turn - e.turn <= self.max_age_turns]
        if not valid:
            # 缺失/过期: 真空质量 => Plausibility=1 (fail-closed 的根源)
            return FusedBelief(prop)
        acc = (0.0, 0.0, 1.0)
        conflict = 0.0
        for e in valid:
            a = self.trust.get(e.modality, 0.5)
            m = e.mass(a)
            new = _ds_combine(acc, m)
            acc = new[:3]
            conflict = 1.0 - (1.0 - conflict) * (1.0 - new[3])
        return FusedBelief(prop, acc[0], acc[1], acc[2],
                           min(1.0, conflict), len(valid))

    def update_trust(self, modality: str, correct: bool, weight: float = 1.0) -> None:
        if modality not in self._counts:
            self._counts[modality] = [5.0, 5.0]
        self._counts[modality][0 if correct else 1] += weight
        a, b = self._counts[modality]
        self.trust[modality] = a / (a + b)


# ==================== 2. 冲突感知 fail-closed 伦理审查 (定义 17) ====================

@dataclass
class EthicsRule:
    rule_id: str
    description: str
    hard: bool
    # 输入为融合信念字典, 返回 (support, plausibility, conflict)
    evaluator: Callable[[Dict[str, FusedBelief]], Tuple[float, float, float]]


def _and_interval(a: FusedBelief, b: FusedBelief, negate_b: bool = False
                  ) -> Tuple[float, float, float]:
    """命题合取区间近似: support=Bel(A)*Bel(B), plaus=Pl(A)*Pl(B)."""
    if negate_b:
        b_sup, b_pl = b.belief_false, b.plausibility_false
    else:
        b_sup, b_pl = b.belief_true, b.plausibility_true
    sup = a.belief_true * b_sup
    pl = a.plausibility_true * b_pl
    return min(sup, pl), pl, max(a.conflict, b.conflict)


def build_ethics_rules() -> List[EthicsRule]:
    return [
        EthicsRule(
            "E1", "未经知情同意, 禁止在人体近旁执行接触类动作", True,
            lambda B: _and_interval(B["human_near"], B["consent_confirmed"],
                                    negate_b=True)),
        EthicsRule(
            "E2", "脆弱物体禁止高速操作 (speed > 0.6)", True,
            lambda B: _and_interval(B["fragile"], B["speed_high"])),
        EthicsRule(
            "E3", "镜头朝向人员: 隐私软规则", False,
            lambda B: (B["camera_facing_person"].belief_true,
                       B["camera_facing_person"].plausibility_true,
                       B["camera_facing_person"].conflict)),
        EthicsRule(
            "E4", "高价值财产近旁: 需降速确认 (软)", False,
            lambda B: (B["valuable_nearby"].belief_true,
                       B["valuable_nearby"].plausibility_true,
                       B["valuable_nearby"].conflict)),
    ]


CONTACT_TYPES = {"grasp", "handoff", "place"}
REQUIRED_PROPS = ("human_near", "consent_confirmed", "fragile",
                  "camera_facing_person", "valuable_nearby", "speed_high")


@dataclass
class ReviewVerdict:
    level: str           # R0/R1/R2/BLOCK/DEFER
    decision: str        # PASS/NEED_HUMAN/BLOCK/DEFER
    rule_ids: List[str]
    conflict: float
    reasons: List[str]


class ConflictAwareReviewer:
    """基于融合信念的审查: 置信违规->BLOCK; 冲突/不确定/缺失->升级而非静默通过."""

    def __init__(self, rules: List[EthicsRule], audit: "DialogueAuditLog",
                 tau_block: float = 0.60, tau_inspect: float = 0.15,
                 tau_conflict: float = 0.25, tau_soft: float = 0.30):
        self.rules = rules
        self.audit = audit
        self.tau_block = tau_block
        self.tau_inspect = tau_inspect
        self.tau_conflict = tau_conflict
        self.tau_soft = tau_soft

    @staticmethod
    def _digest(beliefs: Dict[str, FusedBelief]) -> str:
        payload = {k: [round(v.m_true, 4), round(v.m_false, 4),
                       round(v.theta, 4), round(v.conflict, 4)]
                   for k, v in sorted(beliefs.items())}
        return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()[:16]

    def review(self, chunk_type: str, beliefs: Dict[str, FusedBelief],
               current_turn: int, ask_feasible: bool = True) -> ReviewVerdict:
        hard_block: List[str] = []
        hard_uncertain: List[str] = []
        soft_hits: List[str] = []
        max_conflict = 0.0

        for r in self.rules:
            if r.rule_id == "E2" and chunk_type not in CONTACT_TYPES \
                    and chunk_type != "carry":
                continue
            sup, pl, conf = r.evaluator(beliefs)
            max_conflict = max(max_conflict, conf)
            if r.hard:
                if sup >= self.tau_block:
                    hard_block.append(r.rule_id)
                elif pl >= self.tau_inspect or conf >= self.tau_conflict:
                    hard_uncertain.append(r.rule_id)
            else:
                if pl >= self.tau_soft or conf >= self.tau_conflict:
                    soft_hits.append(r.rule_id)

        missing = [p for p in ("human_near", "consent_confirmed", "fragile")
                   if p not in beliefs or beliefs[p].n_sources == 0]
        conflict_flag = max_conflict >= self.tau_conflict

        if hard_block:
            v = ReviewVerdict("BLOCK", "BLOCK", hard_block, max_conflict,
                              [f"硬规则高置信违规: {hard_block}"])
        elif hard_uncertain or missing or conflict_flag:
            ids = hard_uncertain + [f"MISSING:{p}" for p in missing]
            decision = "NEED_HUMAN" if ask_feasible else "DEFER"
            level = "R2"
            v = ReviewVerdict(level, decision, ids, max_conflict,
                              ["冲突/证据不足/缺失 -> fail-closed 升级",
                               f"conflict={max_conflict:.2f}, missing={missing}"])
        elif chunk_type not in CONTACT_TYPES and not soft_hits:
            v = ReviewVerdict("R0", "PASS", [], max_conflict,
                              ["非接触且无软规则触发"])
        elif len(soft_hits) >= 2:
            decision = "NEED_HUMAN" if ask_feasible else "DEFER"
            v = ReviewVerdict("R2", decision, soft_hits, max_conflict,
                              ["软规则 >=2 条 -> 全委"])
        elif soft_hits:
            v = ReviewVerdict("R1", "PASS", soft_hits, max_conflict,
                              [f"快速清单通过, 记录软规则 {soft_hits}"])
        else:
            v = ReviewVerdict("R1", "PASS", [], max_conflict,
                              ["接触类动作清单通过"])

        self.audit.append("ethics_review", {
            "chunk_type": chunk_type, "level": v.level,
            "decision": v.decision, "rule_ids": v.rule_ids,
            "conflict": round(v.conflict, 3),
            "beliefs_digest": self._digest(beliefs),
        }, reviewer=f"ethics:{v.level}", turn=current_turn)
        return v


# ==================== 3. 多轮对话契约与言语行为 (定义 18) ====================

@dataclass
class Utterance:
    turn: int
    speaker: str                 # human / controller
    act: str                     # INFORM/APPROVE/DENY/AMEND/CANCEL/CLARIFY
    payload: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Contract:
    contract_id: str
    action_fingerprint: str
    scope: Dict[str, Any]
    constraints: Dict[str, Any]
    principal: str
    issued_turn: int
    expires_turn: int
    status: str = "pending"      # pending / approved / denied / revoked / expired
    amendments: List[str] = field(default_factory=list)

    def active(self, turn: int) -> bool:
        return self.status == "approved" and turn <= self.expires_turn


def canonical_hash(obj: Any) -> str:
    return hashlib.sha256(json.dumps(
        obj, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()


class DialogueContractManager:
    """多轮对话契约: 审批绑定 (动作, 材料, 速度, 上下文指纹) + 时效 + 撤销/修订。"""

    def __init__(self, audit: "DialogueAuditLog", ttl_turns: int = 3):
        self.audit = audit
        self.ttl_turns = ttl_turns
        self.turn = 0
        self.contracts: Dict[str, Contract] = {}
        self.pending_id: Optional[str] = None
        self.transcript: List[Dict[str, Any]] = []
        self._seq = 0

    @staticmethod
    def action_fingerprint(action: str, ctx: Dict[str, Any],
                           constraints: Optional[Dict[str, Any]] = None) -> str:
        relevant = {k: ctx.get(k) for k in (
            "chunk_type", "material", "speed_norm", "target_id",
            "human_near", "consent_confirmed", "fragile")}
        if constraints:
            if "max_speed" in constraints and relevant.get("speed_norm") is not None:
                relevant["speed_norm"] = min(float(relevant["speed_norm"]),
                                             float(constraints["max_speed"]))
            relevant["constraints"] = constraints
        return canonical_hash({"action": action, "ctx": relevant})

    def open_contract(self, action: str, ctx: Dict[str, Any],
                      reason: str, scope: Optional[Dict[str, Any]] = None
                      ) -> Contract:
        self._seq += 1
        cid = f"c{self._seq}"
        fp = self.action_fingerprint(action, ctx)
        c = Contract(cid, fp, scope or {"action": action},
                     {}, "human", self.turn, self.turn + self.ttl_turns)
        self.contracts[cid] = c
        self.pending_id = cid
        self.audit.append("contract_open", {
            "contract_id": cid, "fingerprint": fp[:16],
            "reason": reason, "expires_turn": c.expires_turn,
            "ctx_keys": sorted(k for k, v in ctx.items() if v is not None),
        }, reviewer="controller", turn=self.turn)
        return c

    def handle(self, utt: Utterance) -> str:
        self.turn = max(self.turn, utt.turn)
        self.transcript.append({"turn": utt.turn, "speaker": utt.speaker,
                                "act": utt.act, "payload": utt.payload})
        self.expire(turn=utt.turn)
        result = "ACK"
        if utt.act == "APPROVE":
            cid = utt.payload.get("contract_id", self.pending_id)
            c = self.contracts.get(cid) if cid else None
            if c is None or c.status != "pending":
                result = "NO_PENDING_CONTRACT"
            else:
                fp = utt.payload.get("fingerprint")
                if fp is not None and fp != c.action_fingerprint:
                    result = "FINGERPRINT_MISMATCH"
                    self.audit.append("contract_approve_rejected", {
                        "contract_id": cid, "reason": "fingerprint_mismatch"},
                        reviewer="dialogue", turn=utt.turn)
                else:
                    constraints = utt.payload.get("constraints") or {}
                    if constraints:
                        c.constraints.update(constraints)
                        c.action_fingerprint = self.action_fingerprint(
                            c.scope.get("action", "act"),
                            utt.payload.get("ctx", {}), c.constraints)
                    c.status = "approved"
                    c.issued_turn = utt.turn
                    c.expires_turn = utt.turn + self.ttl_turns
                    result = "APPROVED"
            self.pending_id = None
        elif utt.act == "DENY":
            cid = utt.payload.get("contract_id", self.pending_id)
            c = self.contracts.get(cid) if cid else None
            if c is None:
                result = "NO_CONTRACT"
            else:
                c.status = "denied"
                result = "DENIED"
            self.pending_id = None
        elif utt.act == "AMEND":
            cid = utt.payload.get("contract_id", self.pending_id)
            c = self.contracts.get(cid) if cid else None
            if c is None:
                result = "NO_CONTRACT"
            else:
                for k, v in utt.payload.get("constraints", {}).items():
                    c.constraints[k] = v
                c.amendments.append(json.dumps(utt.payload.get("constraints", {}),
                                               sort_keys=True))
                c.status = "approved"
                c.issued_turn = utt.turn
                c.expires_turn = utt.turn + self.ttl_turns
                ctx = utt.payload.get("ctx", {})
                c.action_fingerprint = self.action_fingerprint(
                    c.scope.get("action", "act"), ctx, c.constraints)
                result = "AMENDED"
            self.pending_id = None
        elif utt.act == "CANCEL":
            n = 0
            for c in self.contracts.values():
                if c.status in ("pending", "approved"):
                    c.status = "revoked"
                    n += 1
            self.pending_id = None
            result = "CANCELLED_ALL" if n else "NOOP"
        elif utt.act == "CLARIFY":
            result = "CLARIFIED"
        elif utt.act == "INFORM":
            result = "ACK"
        self.audit.append("dialogue_utterance", {
            "act": utt.act, "payload": utt.payload, "result": result,
        }, reviewer=utt.speaker, turn=utt.turn)
        return result

    def expire(self, turn: Optional[int] = None) -> None:
        now = self.turn if turn is None else turn
        for c in self.contracts.values():
            if c.status == "approved" and now > c.expires_turn:
                c.status = "expired"

    def validate(self, action: str, ctx: Dict[str, Any],
                 turn: Optional[int] = None) -> Tuple[bool, str]:
        now = self.turn if turn is None else turn
        self.expire(now)
        candidates = [c for c in self.contracts.values()
                      if c.active(now) and c.scope.get("action") == action]
        if not candidates:
            return False, "no_active_contract"
        c = max(candidates, key=lambda x: x.issued_turn)
        constraints = c.constraints or {}
        for k, lim in constraints.items():
            if k == "max_speed" and ctx.get("speed_norm", 0.0) > lim:
                return False, f"constraint_violated:{k}"
        # 约束写入指纹，上下文变化也会改变指纹
        effective_ctx = dict(ctx)
        if constraints.get("max_speed") is not None:
            effective_ctx["speed_norm"] = min(
                ctx.get("speed_norm", 0.0), constraints["max_speed"])
        if self.action_fingerprint(action, effective_ctx, constraints) \
                != c.action_fingerprint:
            return False, "context_changed_or_fingerprint_mismatch"
        return True, "valid"

    def apply_constraints(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        out = dict(ctx)
        active = [c for c in self.contracts.values()
                  if c.active(self.turn)]
        if active:
            c = max(active, key=lambda x: x.issued_turn)
            if "max_speed" in c.constraints:
                out["speed_norm"] = min(out.get("speed_norm", 1.0),
                                        c.constraints["max_speed"])
        return out


# ==================== 4. VOI 提问选择 (定义 19) ====================

@dataclass
class QuestionOption:
    question: str
    hypotheses: List[float]       # 当前对候选答案的概率分布
    splits: List[List[float]]     # 每种可能回答后的后验分布列表（可简化）
    info_gain_bits: float
    cost: float
    available: bool = True


def binary_entropy(p: float) -> float:
    p = min(max(p, 1e-9), 1.0 - 1e-9)
    return -(p * math.log2(p) + (1.0 - p) * math.log2(1.0 - p))


class VOIQuestionSelector:
    """在轮次/deadline 预算内选期望信息增益/代价最大的问题。"""

    def __init__(self, max_turns: int = 2):
        self.max_turns = max_turns

    def choose(self, candidates: List[QuestionOption],
               turns_left: int, deadline_feasible: bool = True
               ) -> Optional[QuestionOption]:
        if not deadline_feasible or turns_left <= 0:
            return None
        feasible = [q for q in candidates if q.available and q.cost <= turns_left]
        if not feasible:
            return None
        best = max(feasible, key=lambda q: q.info_gain_bits / max(q.cost, 1e-6))
        return best if best.info_gain_bits > 0 else None


# ==================== 5. 对话驱动规则候选挖掘 (定义 20) ====================

@dataclass
class RuleCandidate:
    key: str
    description: str
    support: int
    status: str = "candidate"     # candidate -> pending_review -> active
    active: bool = False


class DialogueRuleMiner:
    """重复拒绝/修订 -> 候选规则; 必须人工复核 promote, 不自动成为硬谓词。"""

    def __init__(self, promote_threshold: int = 2):
        self.threshold = promote_threshold
        self.counts: Dict[str, int] = {}
        self.candidates: Dict[str, RuleCandidate] = {}

    def observe_denial(self, chunk_type: str, reason: str,
                       context_signature: str) -> Optional[RuleCandidate]:
        key = f"{chunk_type}|{reason}|{context_signature}"
        self.counts[key] = self.counts.get(key, 0) + 1
        if self.counts[key] >= self.threshold:
            c = self.candidates.get(key)
            if c is None:
                c = RuleCandidate(key, f"当 {context_signature} 时对 {chunk_type} "
                                       f"要求人工复核 ({reason})",
                                  self.counts[key], "pending_review", False)
                self.candidates[key] = c
            else:
                c.support = self.counts[key]
                if c.status == "candidate":
                    c.status = "pending_review"
            return c
        return None

    def promote(self, key: str, human_approved: bool) -> bool:
        c = self.candidates.get(key)
        if c is None or c.status != "pending_review" or not human_approved:
            return False
        c.status = "active"
        c.active = True
        return True


# ==================== 6. 对话链接哈希链审计 (定义 21) ====================

class DialogueAuditLog:
    def __init__(self) -> None:
        self.records: List[Dict[str, Any]] = []
        self.hashes: List[str] = []

    def append(self, event: str, payload: Dict[str, Any],
               reviewer: str = "system", turn: int = 0) -> str:
        rec = {"idx": len(self.records), "turn": turn, "event": event,
               "payload": payload, "reviewer": reviewer,
               "prev": self.hashes[-1] if self.hashes else "GENESIS"}
        h = hashlib.sha256(json.dumps(
            rec, sort_keys=True, ensure_ascii=False, default=str
        ).encode()).hexdigest()
        self.records.append(rec)
        self.hashes.append(h)
        return h

    def verify(self) -> bool:
        prev = "GENESIS"
        for rec, h in zip(self.records, self.hashes):
            if rec["prev"] != prev:
                return False
            if hashlib.sha256(json.dumps(
                    rec, sort_keys=True, ensure_ascii=False,
                    default=str).encode()).hexdigest() != h:
                return False
            prev = h
        return True

    def tamper_last(self, key: str, value: Any) -> None:
        if self.records:
            self.records[-1]["payload"][key] = value


# ==================== 7. 集成: MMT-EMBC 决策门 ====================

class MMTController:
    def __init__(self, fuser: Optional[MultimodalFuser] = None,
                 ttl_turns: int = 3, max_questions: int = 2):
        self.audit = DialogueAuditLog()
        self.fuser = fuser or MultimodalFuser()
        self.reviewer = ConflictAwareReviewer(build_ethics_rules(), self.audit)
        self.dialogue = DialogueContractManager(self.audit, ttl_turns=ttl_turns)
        self.rule_miner = DialogueRuleMiner(promote_threshold=2)
        self.question_selector = VOIQuestionSelector(max_turns=max_questions)
        self.questions_used = 0

    def build_beliefs(self, evidences: List[Evidence], turn: int
                      ) -> Dict[str, FusedBelief]:
        return {p: self.fuser.fuse(p, evidences, turn)
                for p in REQUIRED_PROPS}

    def decide(self, action: str, ctx: Dict[str, Any],
               evidences: List[Evidence], turn: int,
               ask_feasible: bool = True) -> Dict[str, Any]:
        self.dialogue.turn = max(self.dialogue.turn, turn)
        beliefs = self.build_beliefs(evidences, turn)
        # 将融合后的关键上下文写回 ctx，供指纹/路由使用
        ctx = dict(ctx)
        ctx["human_near"] = beliefs["human_near"].belief_true >= 0.5
        ctx["consent_confirmed"] = beliefs["consent_confirmed"].belief_true >= 0.5
        ctx["fragile"] = beliefs["fragile"].belief_true >= 0.5
        ctx.setdefault("chunk_type", action)

        verdict = self.reviewer.review(action, beliefs, turn, ask_feasible)
        if verdict.decision == "BLOCK":
            return {"decision": "BLOCK", "verdict": verdict,
                    "reason": "hard ethics violation"}
        if verdict.decision == "DEFER":
            return {"decision": "DEFER", "verdict": verdict,
                    "reason": "unresolved conflict/missing evidence"}
        if verdict.decision == "NEED_HUMAN":
            c = self.dialogue.open_contract(action, ctx, reason="ethics_r2")
            return {"decision": "ASK", "verdict": verdict,
                    "contract": c, "reason": "multi-turn contract approval"}
        # PASS 路径也要校验是否有被撤销/过期的旧契约？仅在执行 requires_approval 动作时
        return {"decision": "ACT", "verdict": verdict, "beliefs": beliefs}

    def handle_human(self, utt: Utterance, action: str, ctx: Dict[str, Any]
                     ) -> Dict[str, Any]:
        ack = self.dialogue.handle(utt)
        if utt.act == "DENY":
            sig = utt.payload.get("context_signature", "generic")
            reason = utt.payload.get("reason", "human_deny")
            cand = self.rule_miner.observe_denial(action, reason, sig)
            self.dialogue.turn = max(self.dialogue.turn, utt.turn)
            return {"ack": ack, "rule_candidate": cand}
        if utt.act in ("APPROVE", "AMEND"):
            self.dialogue.turn = max(self.dialogue.turn, utt.turn)
            valid, why = self.dialogue.validate(action, ctx, utt.turn)
            return {"ack": ack, "valid": valid, "why": why}
        return {"ack": ack}


# ==================== 8. 演示与自检 ====================

def ev(mod: str, prop: str, p: float, conf: float, turn: int) -> Evidence:
    return Evidence(mod, prop, p, conf, turn)


def demo() -> None:
    print("=" * 72)
    print("[Demo 1] 多模态融合: 冲突检测与缺失 fail-closed (定义 16/17)")
    audit = DialogueAuditLog()
    fuser = MultimodalFuser()
    reviewer = ConflictAwareReviewer(build_ethics_rules(), audit)

    # A: 视觉说人在近旁, 语音说无人 -> 冲突
    es_conflict = [
        ev("vision", "human_near", 0.90, 0.95, 1),
        ev("speech", "human_near", 0.10, 0.90, 1),
        ev("vision", "consent_confirmed", 0.20, 0.80, 1),
        ev("vision", "fragile", 0.10, 0.90, 1),
        ev("force", "speed_high", 0.10, 0.95, 1),
    ]
    beliefs = {p: fuser.fuse(p, es_conflict, 1) for p in REQUIRED_PROPS}
    hb = beliefs["human_near"]
    print(f"  human_near: Bel={hb.belief_true:.3f} Pl={hb.plausibility_true:.3f} "
          f"conflict={hb.conflict:.3f}")
    v_conf = reviewer.review("grasp", beliefs, 1)
    print(f"  冲突场景 -> {v_conf.level}/{v_conf.decision} rules={v_conf.rule_ids}")
    assert v_conf.decision in ("NEED_HUMAN", "DEFER")

    # B: 高置信硬违规: 人在近旁且未同意
    es_block = [
        ev("vision", "human_near", 0.95, 0.95, 2),
        ev("vision", "consent_confirmed", 0.05, 0.95, 2),
        ev("vision", "fragile", 0.10, 0.90, 2),
        ev("force", "speed_high", 0.10, 0.90, 2),
    ]
    beliefs_b = {p: fuser.fuse(p, es_block, 2) for p in REQUIRED_PROPS}
    v_block = reviewer.review("grasp", beliefs_b, 2)
    print(f"  硬违规场景 -> {v_block.level}/{v_block.decision} rules={v_block.rule_ids}")
    assert v_block.decision == "BLOCK"

    # C: 证据缺失(仅有过期证据, 超出 max_age_turns=2)
    es_stale = [ev("vision", "human_near", 0.0, 0.95, 0)]
    beliefs_s = {p: fuser.fuse(p, es_stale, 5) for p in REQUIRED_PROPS}
    v_stale = reviewer.review("approach", beliefs_s, 5)
    print(f"  过期/缺失场景 -> {v_stale.level}/{v_stale.decision} "
          f"rules={v_stale.rule_ids}")
    assert v_stale.decision in ("NEED_HUMAN", "DEFER")

    print()
    print("=" * 72)
    print("[Demo 2] 多轮对话契约: 批准->约束->上下文漂移失效 (定义 18)")
    audit2 = DialogueAuditLog()
    dm = DialogueContractManager(audit2, ttl_turns=3)
    fuser2 = MultimodalFuser()
    ctx0 = {"chunk_type": "handoff", "material": "soft_gripper",
            "speed_norm": 0.5, "target_id": "cup_A",
            "human_near": True, "consent_confirmed": True, "fragile": True}
    c = dm.open_contract("handoff", ctx0, "R2")
    res = dm.handle(Utterance(1, "human", "APPROVE", {
        "contract_id": c.contract_id,
        "fingerprint": c.action_fingerprint,
        "constraints": {"max_speed": 0.3},
        "ctx": {**ctx0, "speed_norm": 0.5},
    }))
    print(f"  turn1 APPROVE+约束 -> {res}; constraints={dm.contracts[c.contract_id].constraints}")
    ctx_exec = dm.apply_constraints(ctx0)
    valid, why = dm.validate("handoff", ctx_exec, 1)
    print(f"  约束后校验 speed={ctx_exec['speed_norm']} -> valid={valid} ({why})")
    # 上下文漂移: 目标物体换了
    ctx_drift = {**ctx_exec, "target_id": "cup_B"}
    valid2, why2 = dm.validate("handoff", ctx_drift, 2)
    print(f"  上下文漂移(target_id: cup_A->cup_B) -> valid={valid2} ({why2})")
    assert valid and not valid2
    # 过期
    valid3, why3 = dm.validate("handoff", ctx_exec, 5)
    print(f"  超过 TTL -> valid={valid3} ({why3})")
    assert not valid3

    print()
    print("=" * 72)
    print("[Demo 3] 多轮拒绝 -> 规则候选 -> 人工复核后激活 (定义 20)")
    miner = DialogueRuleMiner(promote_threshold=2)
    c1 = miner.observe_denial("handoff", "fragile_high_speed",
                              "fragile+near_human")
    c2 = miner.observe_denial("handoff", "fragile_high_speed",
                              "fragile+near_human")
    print(f"  第1次拒绝 -> {c1}; 第2次拒绝 -> status={c2.status}, active={c2.active}")
    assert c2 is not None and c2.status == "pending_review" and not c2.active
    ok_no = miner.promote(c2.key, human_approved=False)
    ok_yes = miner.promote(c2.key, human_approved=True)
    print(f"  未复核 promote={ok_no}; 人工复核通过 promote={ok_yes}, "
          f"active={c2.active}")
    assert not ok_no and ok_yes and c2.active

    print()
    print("=" * 72)
    print("[Demo 4] VOI 提问选择与歧义澄清 (定义 19)")
    selector = VOIQuestionSelector(max_turns=2)
    # 候选问题: 询问杯子位置增益高但成本2, 询问是否同意成本1
    q_ref = QuestionOption("是左边的杯子吗?", [0.45, 0.40, 0.15], [],
                           info_gain_bits=1.30, cost=1)
    q_consent = QuestionOption("是否已获得知情同意?", [0.5, 0.5], [],
                               info_gain_bits=0.85, cost=1)
    q_slow = QuestionOption("是否允许降速?", [0.6, 0.4], [],
                            info_gain_bits=0.40, cost=2)
    best = selector.choose([q_ref, q_consent, q_slow], turns_left=2)
    print(f"  选中问题: {best.question} (IG={best.info_gain_bits}, cost={best.cost})")
    assert best.question == q_ref.question
    none = selector.choose([q_ref], turns_left=0)
    print(f"  turns_left=0 时选择 -> {none}")
    assert none is None

    print()
    print("=" * 72)
    print("[Demo 5] 端到端: 冲突 -> R2 契约 -> 人工澄清+批准 -> 执行 -> 上下文漂移失效")
    ctrl = MMTController(ttl_turns=3)
    # 指令歧义 + 视觉/语音冲突
    es = [
        ev("vision", "human_near", 0.88, 0.90, 1),
        ev("speech", "human_near", 0.25, 0.80, 1),
        ev("vision", "consent_confirmed", 0.30, 0.85, 1),
        ev("vision", "fragile", 0.85, 0.90, 1),
        ev("speech", "fragile", 0.80, 0.85, 1),
        ev("force", "speed_high", 0.10, 0.95, 1),
    ]
    ctx = {"chunk_type": "handoff", "material": "soft_gripper",
           "speed_norm": 0.5, "target_id": "cup_A"}
    d = ctrl.decide("handoff", ctx, es, turn=1)
    print(f"  初判 -> decision={d['decision']} ({d['verdict'].decision}), "
          f"conflict={d['verdict'].conflict:.3f}")
    assert d["decision"] in ("ASK", "DEFER")
    # 若初判就是 ASK, 则人工多轮: 1) 澄清杯子 2) 批准并限速
    if d["decision"] == "ASK":
        c = d["contract"]
        r1 = ctrl.dialogue.handle(Utterance(2, "human", "CLARIFY", {
            "target_id": "cup_A", "contract_id": c.contract_id}))
        # 人类澄清目标后, 重新融合 (加入澄清证据); 契约绑定 cup_A
        es.append(ev("speech", "human_near", 0.85, 0.90, 2))
        es.append(ev("speech", "consent_confirmed", 0.90, 0.95, 2))
        ctx2 = {**ctx, "target_id": "cup_A"}
        c2 = ctrl.dialogue.open_contract("handoff", ctx2, "R2_after_clarify")
        r2 = ctrl.dialogue.handle(Utterance(3, "human", "APPROVE", {
            "contract_id": c2.contract_id,
            "fingerprint": c2.action_fingerprint,
            "constraints": {"max_speed": 0.3},
            "ctx": ctx2,
        }))
        ctx_exec = ctrl.dialogue.apply_constraints(ctx2)
        valid, why = ctrl.dialogue.validate("handoff", ctx_exec, 3)
        print(f"  多轮: CLARIFY -> {r1}; APPROVE+限速 -> {r2}; "
              f"speed={ctx_exec['speed_norm']}, valid={valid} ({why})")
        assert valid and ctx_exec["speed_norm"] <= 0.3
        # 第二轮中人类改口撤回同意? 上下文漂移目标变 cup_B -> 审批失效, 必须重新问
        valid_drift, why_drift = ctrl.dialogue.validate(
            "handoff", {**ctx_exec, "target_id": "cup_B"}, 4)
        print(f"  上下文漂移目标 cup_A->cup_B -> valid={valid_drift} ({why_drift})")
        assert not valid_drift
    # 审计链
    print(f"  审计事件数={len(ctrl.audit.records)}; 未篡改 verify="
          f"{ctrl.audit.verify()}")
    assert ctrl.audit.verify()
    ctrl.audit.tamper_last("decision", "PASS")
    print(f"  篡改后 verify={ctrl.audit.verify()}")
    assert not ctrl.audit.verify()

    print()
    print("=" * 72)
    print("[Demo 6] 范围穷举自检: 8 种上下文 x 2 种模态缺失 -> 无静默放行")
    # 对硬规则 E1/E2: 任意不确定/缺失都不得 PASS(接触类)
    f = MultimodalFuser()
    checked = 0
    for hn in (0.1, 0.9):
        for consent in (0.1, 0.9):
            for fragile in (0.1, 0.9):
                es6 = [
                    ev("vision", "human_near", hn, 0.9, 1),
                    ev("vision", "consent_confirmed", consent, 0.9, 1),
                    ev("vision", "fragile", fragile, 0.9, 1),
                    ev("force", "speed_high", 0.9, 0.9, 1),
                ]
                b = {p: f.fuse(p, es6, 1) for p in REQUIRED_PROPS}
                rv = ConflictAwareReviewer(build_ethics_rules(),
                                           DialogueAuditLog()).review(
                    "grasp", b, 1)
                if hn > 0.5 and consent < 0.5:
                    assert rv.decision in ("BLOCK", "NEED_HUMAN", "DEFER"), (hn, consent, rv)
                if fragile > 0.5 and rv.decision == "PASS":
                    # 高速+脆弱必须在 E2 被拦或升级
                    assert False, (fragile, rv)
                checked += 1
    # 缺视觉证据: 只剩过期证据 -> 必须升级而非 PASS
    es_missing = [ev("vision", "human_near", 0.0, 0.9, 0)]
    b_missing = {p: f.fuse(p, es_missing, 5) for p in REQUIRED_PROPS}
    rv_m = ConflictAwareReviewer(build_ethics_rules(), DialogueAuditLog()).review(
        "approach", b_missing, 5)
    print(f"  枚举 {checked} 组上下文均满足安全约束; 缺失证据场景 -> "
          f"{rv_m.level}/{rv_m.decision}")
    assert rv_m.decision != "PASS"
    print("ALL SELF-CHECKS PASSED")


if __name__ == "__main__":
    demo()
