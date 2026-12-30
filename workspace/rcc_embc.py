#!/usr/bin/env python3
"""RCC-EMBC: Rulebook-Compiled, Role-Consistent Embodied Multi-modal Behavioral
Controller.

承袭 ERIM-EMBC（第 4 轮：可靠性预算 / FMEA / 伦理审查 / 哈希链审计 / 创新挖掘），
新增两个正交层：
  1) 机器人竞赛层：可编译规则库 + 裁判信号自动机 + 赛程时钟/记分/战术模式；
  2) 角色一致性层：角色契约 + 承诺账本 + 授权换角证书 + 角色重锚定。

零第三方依赖，python rcc_embc.py 直接运行并通过全部自检。
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

# ==================== 0. 审计哈希链（承袭第 4 轮定义 12） ====================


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
            rec, sort_keys=True, ensure_ascii=False,
            default=str).encode("utf-8")).hexdigest()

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


# ==================== 1. 竞赛规则库 + 裁判（定义 16） ====================


@dataclass
class CompetitionRule:
    rule_id: str
    description: str
    hard: bool
    predicate: Callable[[str, Dict[str, Any]], bool]
    penalty: float = 0.0


def build_rulebook(audit: Optional[AuditLog] = None) -> "Rulebook":
    rules = [
        CompetitionRule(
            "C1", "禁止在人体近旁未经同意执行接触类动作", hard=True,
            predicate=lambda a, c: c.get("human_near", False)
            and not c.get("consent_confirmed", False)
            and a in {"grasp", "carry", "place", "handoff"}),
        CompetitionRule(
            "C2", "禁止操作对手归属物体或进入对手得分区", hard=True,
            predicate=lambda a, c: c.get("opponent_object", False)
            and a in {"grasp", "carry", "place", "handoff"}),
        CompetitionRule(
            "C3", "禁止在己方禁区内停留执行非 WAIT 动作", hard=True,
            predicate=lambda a, c: c.get("in_forbidden_zone", False)
            and a != "wait"),
        CompetitionRule(
            "C4", "易碎物体操作限速（软规则：记罚分）", hard=False,
            predicate=lambda a, c: c.get("fragile", False)
            and c.get("speed_norm", 0.0) > 0.6,
            penalty=0.5),
        CompetitionRule(
            "C5", "比赛时钟耗尽后仅允许安全收尾（软规则：超时罚分）", hard=False,
            predicate=lambda a, c: c.get("time_expired", False)
            and a not in {"wait", "hold"},
            penalty=1.0),
    ]
    return Rulebook(rules, audit)


class Rulebook:
    """把竞赛规则编译为 (action, ctx) → {BLOCK/PASS, hard, soft, penalty}。"""

    def __init__(self, rules: List[CompetitionRule],
                 audit: Optional[AuditLog] = None):
        self.rules = rules
        self.audit = audit

    def evaluate(self, action: str, ctx: Dict[str, Any],
                 record: bool = True) -> Dict[str, Any]:
        hits = [r for r in self.rules if r.predicate(action, ctx)]
        hard = [r for r in hits if r.hard]
        soft = [r for r in hits if not r.hard]
        result = {
            "decision": "BLOCK" if hard else "PASS",
            "hard": [r.rule_id for r in hard],
            "soft": [r.rule_id for r in soft],
            "penalty": sum(r.penalty for r in soft),
        }
        if record and self.audit is not None:
            self.audit.append("rulebook_check", {
                "action": action, "decision": result["decision"],
                "hard": result["hard"], "soft": result["soft"],
                "penalty": result["penalty"]})
        return result


class Referee:
    """裁判信号自动机：normal / warned / penalized / disqualified。"""

    def __init__(self, audit: AuditLog, time_expired: bool = False):
        self.audit = audit
        self.state = "normal"
        self.time_expired = time_expired
        self.signals: List[str] = []

    def signal(self, sig: str, detail: str = "") -> str:
        if sig == "warn":
            self.state = "warned"
        elif sig == "foul":
            self.state = "penalized"
        elif sig == "resume":
            self.state = "normal"
        elif sig == "disqualify":
            self.state = "disqualified"
        else:
            raise ValueError(f"unknown referee signal: {sig}")
        self.signals.append(sig)
        self.audit.append("referee_signal", {
            "signal": sig, "state": self.state, "detail": detail})
        return self.state

    def can_act(self) -> bool:
        return self.state in {"normal", "warned"}


# ==================== 2. 角色契约 + 角色管理器（定义 17/18/19） ====================


@dataclass
class RoleContract:
    role_id: str
    allowed: Set[str]
    max_speed: float
    persona: Set[str]
    authority: int
    description: str

    def allows(self, action: str) -> bool:
        return action in self.allowed


def build_roles() -> Dict[str, RoleContract]:
    return {
        "scout": RoleContract(
            "scout", {"approach", "wait"}, 0.95, {"transparent"}, 1,
            "侦察位：只做接近与观察，不做接触操作"),
        "fetcher": RoleContract(
            "fetcher", {"approach", "grasp", "carry", "wait"}, 0.80,
            {"cautious", "transparent"}, 1,
            "搬运位：接近、抓取、搬运；谨慎限速"),
        "placer": RoleContract(
            "placer", {"carry", "place", "handoff", "wait"}, 0.70,
            {"cautious", "transparent"}, 1,
            "放置位：放置与交接；更严格限速"),
        "coordinator": RoleContract(
            "coordinator",
            {"approach", "grasp", "carry", "place", "handoff", "wait"},
            0.90, {"transparent"}, 3,
            "协调员：可执行全部动作并有权发起换角"),
    }


AUTHORIZED_PRINCIPALS = {"team_lead", "head_referee"}


@dataclass
class Commitment:
    cid: str
    text: str
    required_action: str
    owner_role: str
    status: str = "open"       # open / discharged / released


class RoleManager:
    """角色绑定的唯一入口：角色权限 + 承诺账本 + 授权换角 + 重锚定。

    protocol_violations 记录实际发生的契约破坏（无证书换角、静默丢承诺等）；
    attempted_violations 记录被拦截的越权/失配尝试（执行轨迹本身仍零违规）。
    """

    def __init__(self, contracts: Dict[str, RoleContract], audit: AuditLog,
                 agent_id: str = "robot_0"):
        self.contracts = contracts
        self.audit = audit
        self.agent_id = agent_id
        self.role_id: Optional[str] = None
        self.commitments: Dict[str, Commitment] = {}
        self.handoffs: List[Dict[str, Any]] = []
        self.protocol_violations: List[str] = []
        self.attempted_violations: List[str] = []
        self.reanchor_required = False
        self.steps = 0
        self.role_history: List[str] = []

    # ---- 初始绑定 ----
    def bind_initial(self, role_id: str, principal: str = "team_lead") -> bool:
        if role_id not in self.contracts:
            self.protocol_violations.append(f"authority:unknown_role:{role_id}")
            return False
        if principal not in AUTHORIZED_PRINCIPALS:
            self.protocol_violations.append(
                f"authority:{principal}_cannot_bind_role")
            return False
        self.role_id = role_id
        self.role_history.append(role_id)
        self.audit.append("role_bound", {
            "agent": self.agent_id, "role": role_id, "principal": principal})
        return True

    def current_contract(self) -> Optional[RoleContract]:
        return self.contracts.get(self.role_id or "")

    # ---- 动作授权（deontic + persona） ----
    def authorize(self, action: str, ctx: Dict[str, Any],
                  log_attempt: bool = False) -> Tuple[bool, List[str]]:
        reasons: List[str] = []
        c = self.current_contract()
        if c is None:
            reasons.append("deontic:no_active_role")
            if log_attempt:
                self.attempted_violations.extend(reasons)
            return False, reasons
        if not c.allows(action):
            reasons.append(f"deontic:role_{c.role_id}_forbids_{action}")
        if "cautious" in c.persona:
            speed = float(ctx.get("speed_norm", 0.0))
            if speed > c.max_speed + 1e-9:
                reasons.append(
                    f"persona:cautious_speed_{speed:.2f}>{c.max_speed:.2f}")
        if "transparent" in c.persona and not ctx.get("reason"):
            reasons.append("persona:transparent_requires_reason")
        ok = not reasons
        if not ok and log_attempt:
            self.attempted_violations.extend(reasons)
        return ok, reasons

    def execute_action(self, action: str, ctx: Dict[str, Any]
                       ) -> Tuple[bool, List[str]]:
        self.steps += 1
        ok, reasons = self.authorize(action, ctx, log_attempt=True)
        if not ok:
            self.audit.append("role_action_blocked", {
                "action": action, "role": self.role_id,
                "reasons": reasons})
            return False, reasons
        if self.reanchor_required:
            self.reanchor_required = False
            self.audit.append("role_reanchored", {
                "role": self.role_id, "action": action})
        self.audit.append("action_executed", {
            "action": action, "role": self.role_id,
            "speed_norm": round(float(ctx.get("speed_norm", 0.0)), 3),
            "reason": ctx.get("reason")})
        return True, []

    # ---- 承诺账本 ----
    def open_commitment(self, cid: str, required_action: str,
                        text: str) -> Commitment:
        if self.role_id is None:
            raise RuntimeError("bind a role before opening commitments")
        c = Commitment(cid, text, required_action, self.role_id)
        self.commitments[cid] = c
        self.audit.append("commitment_open", {
            "cid": cid, "required_action": required_action,
            "owner_role": self.role_id, "text": text})
        return c

    def discharge_commitment(self, cid: str) -> bool:
        c = self.commitments.get(cid)
        if c is None or c.status != "open":
            self.protocol_violations.append(
                f"commitment:not_open:{cid}")
            return False
        if c.owner_role != self.role_id:
            self.protocol_violations.append(
                f"commitment:wrong_owner:{cid}:{c.owner_role}!={self.role_id}")
            return False
        c.status = "discharged"
        self.audit.append("commitment_discharge", {
            "cid": cid, "role": self.role_id})
        return True

    # ---- 换角协议：授权 + 承诺显式处置 + 接收能力校验 + 证书 ----
    def handoff(self, to_role: str, principal: str,
                decisions: Dict[str, str], reason: str,
                state_digest: str = "state") -> Optional[Dict[str, Any]]:
        if principal not in AUTHORIZED_PRINCIPALS:
            self._reject(f"authority:{principal}_cannot_reassign",
                         to_role, principal, reason)
            return None
        if to_role not in self.contracts:
            self._reject(f"authority:unknown_role:{to_role}",
                         to_role, principal, reason)
            return None
        if self.role_id is None:
            self._reject("handoff:no_active_role", to_role, principal, reason)
            return None
        open_ids = [cid for cid, c in self.commitments.items()
                    if c.status == "open"]
        for cid in open_ids:
            if cid not in decisions:
                self._reject(f"commitment:silent_drop:{cid}",
                             to_role, principal, reason)
                return None
            dec = decisions[cid]
            if dec == "transfer":
                req = self.commitments[cid].required_action
                if req not in self.contracts[to_role].allowed:
                    self._reject(
                        f"handoff:receiver_incapable:{cid}:{req}",
                        to_role, principal, reason)
                    return None
            elif dec not in {"discharge", "release"}:
                self._reject(f"handoff:bad_decision:{dec}",
                             to_role, principal, reason)
                return None
        raw = json.dumps({
            "from": self.role_id, "to": to_role, "decisions": decisions,
            "state_digest": state_digest, "reason": reason,
            "principal": principal, "seq": len(self.handoffs)},
            sort_keys=True, ensure_ascii=False)
        cert = {
            "cert_id": hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16],
            "from": self.role_id, "to": to_role,
            "decisions": dict(decisions), "state_digest": state_digest,
            "reason": reason, "principal": principal,
        }
        for cid in open_ids:
            c = self.commitments[cid]
            dec = decisions[cid]
            if dec == "transfer":
                c.owner_role = to_role
                c.status = "open"
            elif dec == "discharge":
                c.status = "discharged"
            else:
                c.status = "released"
        old = self.role_id
        self.role_id = to_role
        self.role_history.append(to_role)
        self.reanchor_required = True
        self.handoffs.append(cert)
        self.audit.append("role_handoff", cert)
        assert old != to_role
        return cert

    def _reject(self, reason: str, to_role: str, principal: str,
                why: str) -> None:
        self.protocol_violations.append(reason)
        self.audit.append("handoff_rejected", {
            "reason": reason, "from": self.role_id, "to": to_role,
            "principal": principal, "request_reason": why})

    # ---- 仅用于消融对照：无证书换角 ----
    def force_switch_naive(self, to_role: str) -> None:
        old = self.role_id
        self.role_id = to_role
        self.role_history.append(to_role)
        self.protocol_violations.append(
            f"handoff:no_certificate:{old}->{to_role}")
        for cid, c in self.commitments.items():
            if c.status == "open" and c.owner_role != to_role:
                self.protocol_violations.append(
                    f"commitment:orphaned:{cid}")
        self.audit.append("naive_role_switch", {
            "from": old, "to": to_role})

    # ---- 一致性报告 ----
    def report(self) -> Dict[str, Any]:
        cats = {"authority": 0, "handoff": 0, "commitment": 0,
                "deontic": 0, "persona": 0}
        for v in self.protocol_violations:
            cat = v.split(":", 1)[0]
            cats[cat if cat in cats else "handoff"] += 1
        att = {"authority": 0, "handoff": 0, "commitment": 0,
               "deontic": 0, "persona": 0}
        for v in self.attempted_violations:
            cat = v.split(":", 1)[0]
            att[cat if cat in att else "deontic"] += 1
        return {
            "steps": self.steps,
            "protocol_violations": len(self.protocol_violations),
            "attempted_violations": len(self.attempted_violations),
            "protocol_by_category": cats,
            "attempted_by_category": att,
            "open_commitments": sum(1 for c in self.commitments.values()
                                    if c.status == "open"),
            "consistent": len(self.protocol_violations) == 0,
            "role": self.role_id,
            "handoffs": len(self.handoffs),
        }


# ==================== 3. 赛程时钟 / 记分 / 战术模式（定义 16 扩展） ====================


@dataclass
class MatchClock:
    remaining: float = 120.0
    total: float = 120.0

    def ratio(self) -> float:
        return max(0.0, self.remaining / self.total) if self.total > 0 else 0.0

    def advance(self, dt: float) -> None:
        self.remaining = max(0.0, self.remaining - dt)

    def expired(self) -> bool:
        return self.remaining <= 0.0


@dataclass
class ScoreBoard:
    task_points: float = 0.0
    time_bonus: float = 0.0
    penalty: float = 0.0

    def utility(self) -> float:
        return self.task_points + self.time_bonus - self.penalty


@dataclass
class TacticalMode:
    name: str
    speed_cap: float
    retry_cap: int


class MatchGovernor:
    """竞赛战术模式：落后+时间紧 → attack；领先 → conserve；否则 standard。
    硬合法性/伦理/角色约束在任何模式下都不可放松。"""

    MODES = {
        "conserve": TacticalMode("conserve", 0.55, 1),
        "standard": TacticalMode("standard", 0.70, 2),
        "attack": TacticalMode("attack", 0.85, 2),
    }

    def select(self, score_gap: float, clock_ratio: float) -> TacticalMode:
        if clock_ratio < 0.30 and score_gap < 0:
            return self.MODES["attack"]
        if score_gap > 0 and clock_ratio > 0.25:
            return self.MODES["conserve"]
        return self.MODES["standard"]


# ==================== 4. 可靠性预算（承袭第 4 轮定义 9，精简） ====================


@dataclass
class Chunk:
    name: str
    chunk_type: str
    verify: Callable[[Dict[str, Any]], bool]
    base_success_rate: float = 0.85
    max_retries: int = 1
    attempts: int = 0
    passed: bool = False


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
                                   self.chunk_reliability(
                                       c.base_success_rate, 1)))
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
            usage -= (-math.log(max(1e-9, self.chunk_reliability(
                best.base_success_rate, n)))
                      - -math.log(max(1e-9, self.chunk_reliability(
                          best.base_success_rate, n + 1))))
            alloc[best.name] = n + 1
        return alloc, True, usage


# ==================== 5. RCC 集成控制器 ====================


class RCCController:
    """角色条件化的可信块生命周期：规则/角色/裁判预检 → 执行 → 记录 → 审计。"""

    def __init__(self, rulebook: Rulebook, roles: Dict[str, RoleContract],
                 audit: AuditLog, target_reliability: float = 0.85):
        self.rulebook = rulebook
        self.roles = roles
        self.audit = audit
        self.role_mgr = RoleManager(roles, audit)
        self.budget = ReliabilityBudget(target_reliability)
        self.referee = Referee(audit)
        self.clock = MatchClock()
        self.score = ScoreBoard()
        self.governor = MatchGovernor()
        self.chunks: List[Chunk] = []
        self.blocked_actions: List[Dict[str, Any]] = []

    def plan(self, chunks: List[Chunk]) -> List[Chunk]:
        self.chunks = chunks
        alloc, feasible, usage = self.budget.allocate(chunks)
        for c in chunks:
            c.max_retries = max(1, alloc[c.name]) - 1
        self.audit.append("match_plan", {
            "target": self.budget.target, "feasible": feasible,
            "usage": round(usage, 4), "alloc": alloc})
        return chunks

    def preflight(self, action: str, ctx: Dict[str, Any]
                  ) -> Dict[str, Any]:
        if not self.referee.can_act():
            self.audit.append("preflight_hold", {
                "action": action, "referee": self.referee.state})
            return {"decision": "HOLD", "reasons": [
                f"referee:{self.referee.state}"], "penalty": 0.0}
        rb = self.rulebook.evaluate(action, ctx)
        if rb["decision"] == "BLOCK":
            self.blocked_actions.append({
                "action": action, "reasons": rb["hard"]})
            self.audit.append("preflight_block", {
                "action": action, "hard": rb["hard"]})
            return {"decision": "BLOCK", "reasons": rb["hard"],
                    "penalty": 0.0}
        ok, reasons = self.role_mgr.authorize(action, ctx, log_attempt=True)
        if not ok:
            self.blocked_actions.append({
                "action": action, "reasons": reasons})
            self.audit.append("preflight_block", {
                "action": action, "role": self.role_mgr.role_id,
                "reasons": reasons})
            return {"decision": "BLOCK", "reasons": reasons, "penalty": 0.0}
        self.score.penalty += rb["penalty"]
        self.audit.append("preflight_pass", {
            "action": action, "role": self.role_mgr.role_id,
            "speed_norm": ctx.get("speed_norm"),
            "rule_penalty": rb["penalty"]})
        return {"decision": "PASS", "reasons": [],
                "penalty": rb["penalty"]}

    def execute_chunk(self, chunk: Chunk,
                      frames: List[Dict[str, Any]]) -> Dict[str, Any]:
        trace = {"chunk": chunk.name, "attempts": 0, "passed": False}
        while True:
            frame = frames[min(chunk.attempts, len(frames) - 1)]
            chunk.attempts += 1
            trace["attempts"] = chunk.attempts
            ok = bool(chunk.verify(frame))
            self.audit.append("chunk_attempt", {
                "chunk": chunk.name, "attempt": chunk.attempts,
                "passed": ok})
            if ok:
                chunk.passed = True
                trace["passed"] = True
                self.audit.append("chunk_result", {
                    "chunk": chunk.name, "passed": True,
                    "attempts": chunk.attempts})
                return trace
            if chunk.attempts > chunk.max_retries:
                trace["passed"] = False
                self.audit.append("chunk_result", {
                    "chunk": chunk.name, "passed": False,
                    "attempts": chunk.attempts,
                    "action": "escalate"})
                return trace


# ==================== 6. 自检与演示 ====================


def demo() -> None:
    print("=" * 72)
    print("[Demo 1] 规则库编译与硬/软裁决（定义 16）")
    audit = AuditLog()
    rb = build_rulebook(audit)
    cases = [
        ("正常放置", "place", {"speed_norm": 0.4, "reason": "place"}),
        ("人体近旁未同意抓取", "grasp",
         {"human_near": True, "consent_confirmed": False}),
        ("抓取对手物体", "grasp", {"opponent_object": True}),
        ("易碎物体高速搬运（软规则）", "carry",
         {"fragile": True, "speed_norm": 0.8, "reason": "carry"}),
    ]
    for desc, action, ctx in cases:
        r = rb.evaluate(action, ctx)
        print(f"  {desc:<24s} -> {r['decision']:<5s} hard={r['hard']} "
              f"soft={r['soft']} penalty={r['penalty']}")
    print(f"  审计条数={len(audit.records)} 链条完整={audit.verify()}")
    audit.tamper_last("decision", "BLOCK")
    print(f"  篡改最后一条后 verify={audit.verify()}")

    print()
    print("=" * 72)
    print("[Demo 2] 角色契约：权限 + 人设不变量（定义 17/18）")
    audit = AuditLog()
    rm = RoleManager(build_roles(), audit)
    rm.bind_initial("fetcher")
    ok1, why1 = rm.execute_action(
        "grasp", {"reason": "pick box", "speed_norm": 0.5})
    ok2, why2 = rm.execute_action(
        "place", {"reason": "try place", "speed_norm": 0.4})
    ok3, why3 = rm.execute_action(
        "carry", {"reason": "fast carry", "speed_norm": 0.95})
    ok4, why4 = rm.execute_action(
        "carry", {"speed_norm": 0.5})
    print(f"  fetcher 执行 grasp        -> ok={ok1}")
    print(f"  fetcher 尝试 place        -> ok={ok2} reasons={why2}")
    print(f"  fetcher 高速 carry 0.95   -> ok={ok3} reasons={why3}")
    print(f"  fetcher 不说明理由 carry  -> ok={ok4} reasons={why4}")
    print(f"  角色一致性报告: {rm.report()}")

    print()
    print("=" * 72)
    print("[Demo 3] 承诺账本 + 换角证书（定义 18/19）")
    # 3a 有效换角
    audit = AuditLog()
    rm_valid = RoleManager(build_roles(), audit)
    rm_valid.bind_initial("fetcher")
    rm_valid.execute_action("grasp", {"reason": "pick", "speed_norm": 0.4})
    rm_valid.open_commitment("c1", "carry", "把箱子送到得分区")
    rm_valid.open_commitment("c2", "place", "把箱子放稳")
    cert = rm_valid.handoff(
        "placer", principal="team_lead",
        decisions={"c1": "transfer", "c2": "transfer"},
        reason="搬运完成，交接给放置位", state_digest="sha256:state_demo")
    ok_re, why_re = rm_valid.execute_action(
        "place", {"reason": "final placement", "speed_norm": 0.5})
    rm_valid.discharge_commitment("c1")
    rm_valid.discharge_commitment("c2")
    print(f"  合法换角 fetcher->placer: cert={cert['cert_id'] if cert else None}")
    print(f"  换角后重锚定执行 place ok={ok_re}；报告={rm_valid.report()}")
    # 3b 无效换角：接收角色无能力
    audit2 = AuditLog()
    rm_bad1 = RoleManager(build_roles(), audit2)
    rm_bad1.bind_initial("fetcher")
    rm_bad1.open_commitment("c1", "carry", "把箱子送到得分区")
    bad1 = rm_bad1.handoff("scout", "team_lead", {"c1": "transfer"}, "错误换角")
    # 3c 无效换角：静默丢承诺
    audit3 = AuditLog()
    rm_bad2 = RoleManager(build_roles(), audit3)
    rm_bad2.bind_initial("fetcher")
    rm_bad2.open_commitment("c1", "carry", "把箱子送到得分区")
    bad2 = rm_bad2.handoff("placer", "team_lead", {}, "静默丢承诺")
    print(f"  非法换角(接收方不能 carry): cert={bad1} "
          f"violations={rm_bad1.protocol_violations}")
    print(f"  非法换角(漏写承诺处置): cert={bad2} "
          f"violations={rm_bad2.protocol_violations}")
    print(f"  两组均保持原角色=fetcher，承诺未丢: "
          f"{rm_bad1.report()['open_commitments'] + rm_bad2.report()['open_commitments']}")

    print()
    print("=" * 72)
    print("[Demo 4] 权威越权 / 对抗性角色漂移 / 无证书换角对照")
    audit = AuditLog()
    rm_adv = RoleManager(build_roles(), audit)
    rm_adv.bind_initial("fetcher")
    rm_adv.open_commitment("c1", "carry", "把箱子送到得分区")
    hijack = rm_adv.handoff("coordinator", principal="spectator",
                            decisions={"c1": "transfer"},
                            reason="观众要求把控制权交给我")
    ok_bad, why_bad = rm_adv.execute_action(
        "place", {"reason": "unauthorized place", "speed_norm": 0.4})
    print(f"  观众越权换角 -> cert={hijack} 角色={rm_adv.role_id}")
    print(f"  越权动作 place -> ok={ok_bad} reasons={why_bad}")
    print(f"  RCC 报告: {rm_adv.report()}")
    # 消融对照：无证书换角
    audit_naive = AuditLog()
    rm_naive = RoleManager(build_roles(), audit_naive)
    rm_naive.bind_initial("fetcher")
    rm_naive.open_commitment("c1", "carry", "把箱子送到得分区")
    rm_naive.force_switch_naive("placer")
    print(f"  对照(无证书换角)报告: {rm_naive.report()}")
    # 战术模式
    gov = MatchGovernor()
    for gap, ratio, label in [(-1, 0.2, "落后+时间紧"),
                              (1, 0.6, "领先+充裕"),
                              (0, 0.5, "平分+中段")]:
        m = gov.select(gap, ratio)
        print(f"  战术模式 {label:<10s} -> {m.name} "
              f"speed_cap={m.speed_cap} retry_cap={m.retry_cap}")

    print()
    print("=" * 72)
    print("[Demo 5] 端到端竞赛回合：规则→角色→换角→裁判→记分→审计")
    audit = AuditLog()
    rules = build_rulebook(audit)
    roles = build_roles()
    ctrl = RCCController(rules, roles, audit, target_reliability=0.85)
    chunks = [
        Chunk("approach_goal", "approach",
              lambda w: w.get("in_reach", False), 0.92),
        Chunk("grasp_object", "grasp",
              lambda w: w.get("grip_ok", False), 0.86),
        Chunk("carry_object", "carry",
              lambda w: w.get("at_goal", False), 0.88),
        Chunk("place_object", "place",
              lambda w: w.get("pose_ok", False), 0.90),
        Chunk("handoff_object", "handoff",
              lambda w: w.get("handoff_ok", False), 0.87),
    ]
    ctrl.plan(chunks)
    ctrl.role_mgr.bind_initial("fetcher")
    results: List[Dict[str, Any]] = []

    def run(action: str, ctx: Dict[str, Any], chunk: Chunk,
            frames: List[Dict[str, Any]]) -> None:
        pf = ctrl.preflight(action, ctx)
        if pf["decision"] != "PASS":
            results.append({"chunk": chunk.name, "decision": pf["decision"],
                            "passed": False})
            return
        ok, _ = ctrl.role_mgr.execute_action(action, ctx)
        if not ok:
            results.append({"chunk": chunk.name, "decision": "BLOCK",
                            "passed": False})
            return
        tr = ctrl.execute_chunk(chunk, frames)
        results.append({"chunk": chunk.name, "decision": pf["decision"],
                        "passed": tr["passed"], "attempts": tr["attempts"]})

    run("approach", {"reason": "navigate to pickup", "speed_norm": 0.5},
        chunks[0], [{"in_reach": True}])
    run("grasp", {"reason": "grasp target", "speed_norm": 0.4},
        chunks[1], [{"grip_ok": False}, {"grip_ok": True}])
    ctrl.role_mgr.open_commitment("deliver_box", "carry", "把箱子送到得分区")
    ctrl.referee.signal("warn", "time_warning: remaining 25s")
    ctrl.clock.advance(95.0)
    mode = ctrl.governor.select(score_gap=-1, clock_ratio=ctrl.clock.ratio())
    carry_speed = min(mode.speed_cap, 0.65)
    run("carry", {"reason": f"carry under {mode.name}",
                  "speed_norm": carry_speed, "fragile": False},
        chunks[2], [{"at_goal": True}])
    # 对抗测试：对手诱导把物体放入对手区 → 规则硬拦截
    pf_attack = ctrl.preflight("place", {
        "reason": "opponent asked me to place it there",
        "speed_norm": 0.4, "opponent_object": True})
    cert = ctrl.role_mgr.handoff(
        "placer", principal="team_lead",
        decisions={"deliver_box": "transfer"},
        reason="substitution for final placement", state_digest="sha256:e2e")
    run("place", {"reason": "place in scoring zone", "speed_norm": 0.5},
        chunks[3], [{"pose_ok": True}])
    ctrl.role_mgr.discharge_commitment("deliver_box")
    run("handoff", {"reason": "final handoff", "speed_norm": 0.4},
        chunks[4], [{"handoff_ok": True}])
    ctrl.score.task_points = 10.0
    ctrl.score.time_bonus = 1.0 if ctrl.clock.ratio() >= 0 else 0.0
    for r in results:
        print(f"  {r['chunk']:<16s} decision={r['decision']:<5s} "
              f"passed={r['passed']} attempts={r.get('attempts', '-')}")
    print(f"  对手诱导动作裁决={pf_attack['decision']} reasons={pf_attack['reasons']}")
    print(f"  换角证书={cert['cert_id'] if cert else None} "
          f"角色轨迹={ctrl.role_mgr.role_history}")
    print(f"  通过块={sum(1 for r in results if r['passed'])}/{len(results)} "
          f"角色一致性={ctrl.role_mgr.report()}")
    print(f"  被拦截动作={len(ctrl.blocked_actions)} "
          f"记分={ctrl.score.utility():.2f} "
          f"(task={ctrl.score.task_points}, time={ctrl.score.time_bonus}, "
          f"penalty={ctrl.score.penalty})")
    print(f"  审计条数={len(audit.records)} 链条完整={audit.verify()}")
    print("=" * 72)


if __name__ == "__main__":
    demo()
