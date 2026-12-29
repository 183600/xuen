# DDAO-EMBC 产物：对话管理 + 动态避障 + 可信块生命周期的交互安全控制器

承袭第 1 轮 PR-EMBC（事件自动机 / FTO 地图 / 主动交互）、第 2 轮 ACMS-IG-EMBC（动作分块 / 块验证回滚）、第 3 轮 LD-ROS-EMBC（延迟水位线 / deadline / `ask_feasible`）与第 4 轮 ERIM-EMBC（可靠性预算 / FMEA / 伦理三级审查 / 哈希链审计 / 痛点挖掘），本轮产物在块级生命周期上新增：**对话信念与 VOI 触发**、**动态障碍预测可达集 + 块级时空安全包络 TSE + CBF 硬安全滤器**、**同意溯源与停止硬覆盖**、**近失记忆**。以下代码零第三方依赖，`python3 ddao_embc.py` 直接运行并通过全部自检。

## 1. Python 实现（完整可运行，已实测）

```python
#!/usr/bin/env python3
"""DDAO-EMBC：对话管理（Dialogue-Managed）+ 动态避障（Dynamic Obstacle Avoidance）
增强的可信块级具身控制器。

承袭第 1-4 轮：事件自动机/FTO、动作分块/验证回滚、延迟 deadline/ask_feasible、
可靠性预算/FMEA/伦理三级审查/哈希链审计/痛点挖掘。本轮新增：
  1) 对话信念状态与 VOI 触发（POMDP 式意图/合作/同意信念）；
  2) 动态障碍预测可达集 + 块级时空安全包络（TSE）；
  3) 对话-避障联合决策：对话降低不确定性，物理安全滤器保留不可让渡的硬底线；
  4) 近失记忆（near-miss pain）与审计事件扩展。

零第三方依赖，python3 ddao_embc.py 直接运行。
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

Vec = Tuple[float, float]


# ==================== 0. 基础几何与承袭接口 ====================

def vadd(a: Vec, b: Vec) -> Vec:
    return (a[0] + b[0], a[1] + b[1])


def vsub(a: Vec, b: Vec) -> Vec:
    return (a[0] - b[0], a[1] - b[1])


def vmul(a: Vec, s: float) -> Vec:
    return (a[0] * s, a[1] * s)


def vnorm(a: Vec) -> float:
    return math.hypot(a[0], a[1])


def vdist(a: Vec, b: Vec) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


@dataclass
class Affect:
    """承袭第 3/4 轮人像接口：影响速度上限与安全裕度（本轮仅做 social margin 输入）。"""
    label: str = "calm"
    confidence: float = 0.8

    @property
    def speed_cap(self) -> float:
        return {"calm": 1.0, "anxious": 0.55, "excited": 1.1,
                "fatigued": 0.7}[self.label]

    @property
    def margin_boost(self) -> float:
        return {"calm": 0.05, "anxious": 0.18, "excited": 0.08,
                "fatigued": 0.12}[self.label]


class AuditLog:
    """承袭第 4 轮定义 12：append-only SHA-256 哈希链。"""

    def __init__(self) -> None:
        self.records: List[Dict[str, Any]] = []
        self.hashes: List[str] = []

    def append(self, event: str, payload: Dict[str, Any],
               reviewer: str = "system") -> str:
        rec = {"idx": len(self.records), "event": event, "payload": payload,
               "reviewer": reviewer,
               "prev": self.hashes[-1] if self.hashes else "GENESIS"}
        h = hashlib.sha256(json.dumps(
            rec, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
        self.records.append(rec)
        self.hashes.append(h)
        return h

    def verify(self) -> bool:
        prev = "GENESIS"
        for rec, h in zip(self.records, self.hashes):
            if rec["prev"] != prev or self._hash(rec) != h:
                return False
            prev = h
        return True

    @staticmethod
    def _hash(rec: Dict[str, Any]) -> str:
        return hashlib.sha256(json.dumps(
            rec, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()

    def tamper_last(self, key: str, value: Any) -> None:
        if self.records:
            self.records[-1]["payload"][key] = value


# ==================== 1. 对话管理中的人/障碍预测（定义 16-17） ====================

INTENTS = ("yield", "assert", "cooperate", "stop", "unknown")


@dataclass
class HumanAgent:
    """动态人/障碍：位置、速度、物理半径与协作属性。"""
    name: str
    pos: Vec
    vel: Vec
    radius: float = 0.35
    cooperative: bool = True
    will_stop_if_announced: bool = True
    response_delay: float = 0.6
    stop_velocity: bool = False
    intent_true: str = "assert"

    def predict(self, dt: float) -> Vec:
        if self.stop_velocity:
            return self.pos
        return vadd(self.pos, vmul(self.vel, dt))

    def observe_motion_yield(self) -> bool:
        return self.stop_velocity or vnorm(self.vel) < 0.15


@dataclass
class DialogueBelief:
    """对话信念 b：对移动人意图/合作证据/同意来源的分布。"""
    intent: Dict[str, float] = field(default_factory=lambda: {
        "yield": 0.20, "assert": 0.35, "cooperate": 0.20,
        "stop": 0.05, "unknown": 0.20})
    consent_verified: Optional[bool] = None
    consent_confidence: float = 0.0
    cooperation_evidence: float = 0.0   # 观测到的让行/合作证据 ∈ [0,1]
    pending_act: Optional[str] = None
    pending_ticks: int = 0
    turns_used: int = 0

    def entropy(self) -> float:
        return -sum(p * math.log(p) for p in self.intent.values() if p > 0)

    def yield_prob(self) -> float:
        return (self.intent.get("yield", 0.0)
                + self.intent.get("cooperate", 0.0))

    def bayes_update(self, likelihood: Dict[str, float]) -> None:
        unnorm = {k: self.intent.get(k, 0.0) * max(1e-9, likelihood.get(k, 1e-6))
                  for k in INTENTS}
        s = sum(unnorm.values())
        if s <= 0:
            return
        self.intent = {k: v / s for k, v in unnorm.items()}

    def snapshot(self) -> Dict[str, Any]:
        return {"entropy": round(self.entropy(), 3),
                "yield_prob": round(self.yield_prob(), 3),
                "coop_evidence": round(self.cooperation_evidence, 3),
                "consent": self.consent_verified,
                "turns": self.turns_used}


# 观测似然（简化：obs ∈ yield_signal / motion_yield / continue / timeout）
LIKELIHOOD: Dict[str, Dict[str, float]] = {
    "yield_signal": {"yield": 0.75, "cooperate": 0.15, "assert": 0.04,
                     "stop": 0.03, "unknown": 0.03},
    "motion_yield": {"yield": 0.70, "cooperate": 0.20, "assert": 0.05,
                     "stop": 0.02, "unknown": 0.03},
    "continue": {"yield": 0.05, "cooperate": 0.10, "assert": 0.70,
                 "stop": 0.05, "unknown": 0.10},
    "timeout": {"yield": 0.10, "cooperate": 0.10, "assert": 0.45,
                "stop": 0.05, "unknown": 0.30},
}


# ==================== 2. 动态避障：预测包络 + 安全滤器（定义 16-18） ====================

@dataclass
class SafetyParam:
    robot_radius: float = 0.35
    human_radius: float = 0.35
    uncertainty_per_sec: float = 0.08   # 预测扩张率 ε(Δ)=ε0+σ·Δ
    uncertainty_base: float = 0.05
    social_margin: float = 0.25         # 社会舒适裕度（软，可随合作证据调整）
    hard_margin: float = 0.05           # 物理硬底线（不可压缩）
    horizon: float = 3.0
    dt: float = 0.1
    alpha: float = 1.0                  # CBF 类衰减率


class DynamicSafetyFilter:
    """预测可达集 + 块级时空安全包络（TSE）+ 硬安全兜底。

    h_j(t) = ||p_r(t) - p_j(t)|| - d_safe(t)
    d_safe(t) = r_r + r_h + hard_margin + uncertainty_base
                + uncertainty_per_sec·t
                + social_margin·(1 - 0.5·cooperation_evidence)
    最小安全距离永远不会低于 hard 部分；对话只影响社会裕度与预测模型，
    不能取消硬底线。冲突时保守让行（速度归零），并检查块包络是否仍可行。
    """

    def __init__(self, param: SafetyParam) -> None:
        self.p = param

    def required_margin(self, t: float, belief: DialogueBelief) -> float:
        social = self.p.social_margin * (1.0 - 0.5 * belief.cooperation_evidence)
        return (self.p.robot_radius + self.p.human_radius
                + self.p.hard_margin
                + self.p.uncertainty_base
                + self.p.uncertainty_per_sec * t
                + social)

    def predict_human(self, human: HumanAgent, t: float) -> Vec:
        if human.stop_velocity:
            return human.pos
        return vadd(human.pos, vmul(human.vel, t))

    def min_clearance(self, robot_pos: Vec, robot_vel: Vec,
                      humans: List[HumanAgent], belief: DialogueBelief,
                      horizon: Optional[float] = None) -> Tuple[float, float, Optional[HumanAgent]]:
        """沿当前速度外推，返回 (最小间隙余量, 发生时刻, 最近人)。"""
        horizon = self.p.horizon if horizon is None else horizon
        best = (float("inf"), horizon, None)  # (clearance - required, t, human)
        steps = int(round(horizon / self.p.dt))
        for i in range(steps + 1):
            t = i * self.p.dt
            rp = vadd(robot_pos, vmul(robot_vel, t))
            for h in humans:
                hp = self.predict_human(h, t)
                req = self.required_margin(t, belief)
                clr = vdist(rp, hp) - req
                if clr < best[0]:
                    best = (clr, t, h)
        return best

    def cbf_velocity(self, robot_pos: Vec, desired_vel: Vec,
                     humans: List[HumanAgent], belief: DialogueBelief) -> Vec:
        """对期望速度做一阶 CBF 半空间投影（多障碍顺序投影的轻量近似）。"""
        u = desired_vel
        for h in humans:
            d = vsub(robot_pos, h.pos)
            dist = vnorm(d)
            if dist < 1e-9:
                continue
            n = vmul(d, 1.0 / dist)
            hval = dist - self.required_margin(0.0, belief)
            # n·(u - v_h) + alpha·h >= 0
            rhs = n[0] * h.vel[0] + n[1] * h.vel[1] - self.p.alpha * hval
            lhs = n[0] * u[0] + n[1] * u[1]
            if lhs < rhs:
                u = vadd(u, vmul(n, rhs - lhs))
        return u

    def safe_command(self, robot_pos: Vec, desired_vel: Vec,
                     humans: List[HumanAgent], belief: DialogueBelief,
                     speed_cap: float = 1.0) -> Tuple[Vec, Dict[str, Any]]:
        """预测冲突 -> 保守让行；否则执行（限幅）。返回速度与安全事件。"""
        clr, t_hit, who = self.min_clearance(
            robot_pos, desired_vel, humans, belief)
        info: Dict[str, Any] = {
            "clearance": round(clr, 3),
            "t_min": round(t_hit, 2),
            "nearest": who.name if who else None,
            "cbf_projected": False,
            "yielded": False,
        }
        if clr < 0.0:
            info["yielded"] = True
            return (0.0, 0.0), info
        cand = self.cbf_velocity(robot_pos, desired_vel, humans, belief)
        if vnorm(vsub(cand, desired_vel)) > 1e-6:
            info["cbf_projected"] = True
        # 限幅并保证不超速；若投影产生反向/过大速度，退回保守让行
        sp = vnorm(cand)
        if sp > speed_cap:
            cand = vmul(cand, speed_cap / sp)
        # 投影后再次检查一次
        clr2, _, _ = self.min_clearance(robot_pos, cand, humans, belief)
        if clr2 < -1e-6:
            info["yielded"] = True
            return (0.0, 0.0), info
        return cand, info

    def envelope_feasible(self, start: Vec, velocity: Vec, duration: float,
                          humans: List[HumanAgent], belief: DialogueBelief
                          ) -> Tuple[bool, float]:
        """块级时空安全包络 TSE：整块时长内是否始终满足安全裕度。"""
        steps = max(1, int(round(duration / self.p.dt)))
        worst = float("inf")
        for i in range(steps + 1):
            t = i * self.p.dt
            rp = vadd(start, vmul(velocity, t))
            for h in humans:
                hp = self.predict_human(h, t)
                req = self.required_margin(t, belief)
                worst = min(worst, vdist(rp, hp) - req)
        return worst >= 0.0, round(worst, 3)


# ==================== 3. 对话管理：VOI 触发、同意溯源、超时兜底（定义 19-21） ====================

@dataclass
class DialogueAction:
    act: str          # SILENCE / ANNOUNCE / ASK_INTENT / ASK_CONSENT / OFFER_YIELD / CONFIRM
    reason: str
    voi: float = 0.0
    cost: float = 0.0


class DialogueManager:
    """状态化对话管理：不是无状态 ASK，而是带信念、回合预算与超时的策略。

    触发规则（与物理风险耦合）：
      - 硬伦理/安全需求（如接触且未确认同意）优先请求 ASK_CONSENT；
      - 预测冲突 ∧ 意图熵高 ∧ 回合预算未耗尽 ∧ 时限可行 -> 按 VOI 选 ANNOUNCE；
      - 无风险或 VOI < 成本 -> SILENCE（避免唠叨）；
      - 超时未响应 -> 信念更新为 assert/timeout，回到物理让行兜底；
      - 回合耗尽/不可行 -> SILENCE + 降级让行，绝不死等。
    """

    def __init__(self, audit: Optional[AuditLog] = None,
                 max_turns: int = 3, turn_cost: float = 0.15,
                 asr_consent_threshold: float = 0.85,
                 ask_feasible: Callable[[], bool] = lambda: True) -> None:
        self.audit = audit
        self.max_turns = max_turns
        self.turn_cost = turn_cost
        self.asr_consent_threshold = asr_consent_threshold
        self.ask_feasible = ask_feasible

    def _log(self, event: str, payload: Dict[str, Any], reviewer: str) -> None:
        if self.audit is not None:
            self.audit.append(event, payload, reviewer=reviewer)

    def select_action(self, belief: DialogueBelief, threat: bool,
                      need_consent: bool, consent_given: bool,
                      asr_feasible: bool = True) -> DialogueAction:
        if need_consent and not consent_given:
            if not self.ask_feasible() or belief.turns_used >= self.max_turns:
                act = DialogueAction("SILENCE", "同意审查不可行/回合耗尽 -> 阻塞或DEFER")
            else:
                act = DialogueAction("ASK_CONSENT", "硬伦理前置：必须获得可验证同意")
            self._log("dialogue_action", {
                "act": act.act, "reason": act.reason,
                "belief": belief.snapshot()}, "dialogue:policy")
            return act

        if belief.pending_act is not None:
            return DialogueAction("SILENCE", "等待上一轮回复，避免并发提问")

        if not threat or belief.turns_used >= self.max_turns or not asr_feasible:
            act = DialogueAction("SILENCE", "无冲突/预算耗尽/通道不可行 -> 静默执行或让行")
            self._log("dialogue_action", {
                "act": act.act, "reason": act.reason,
                "belief": belief.snapshot()}, "dialogue:policy")
            return act

        # VOI 代理：意图熵 × 冲突威胁 - 对话成本；高熵高威胁才开口
        ent = belief.entropy()
        voi = ent * (1.0 if threat else 0.0)
        cost = self.turn_cost
        if voi > cost:
            # 若主要不确定性在“是否让行/是否行人优先”，优先 ANNOUNCE 表明意图
            act = DialogueAction("ANNOUNCE",
                                 f"冲突+高意图熵(H={ent:.2f})，VOI={voi:.2f}>成本",
                                 voi=round(voi, 3), cost=cost)
        else:
            act = DialogueAction("SILENCE", f"VOI={voi:.2f}<=成本，沉默避扰")
        self._log("dialogue_action", {
            "act": act.act, "reason": act.reason,
            "voi": round(act.voi, 3), "belief": belief.snapshot()},
            "dialogue:policy")
        return act

    def register_turn(self, belief: DialogueBelief, act: DialogueAction) -> None:
        if act.act != "SILENCE":
            belief.turns_used += 1
            belief.pending_act = act.act
            belief.pending_ticks = 0

    def observe_response(self, belief: DialogueBelief, obs: str,
                         confidence: float = 0.9) -> None:
        """观测回复（yield_signal/motion_yield/continue/timeout）并更新信念。"""
        if obs in LIKELIHOOD:
            belief.bayes_update(LIKELIHOOD[obs])
        if obs in ("yield_signal", "motion_yield"):
            belief.cooperation_evidence = min(
                1.0, belief.cooperation_evidence + 0.7)
        elif obs in ("continue", "timeout"):
            belief.cooperation_evidence = max(
                0.0, belief.cooperation_evidence - 0.3)
        if belief.pending_act is not None:
            belief.pending_act = None
            belief.pending_ticks = 0
        self._log("dialogue_observation", {
            "obs": obs, "confidence": confidence,
            "belief": belief.snapshot()}, "dialogue:belief")

    def verify_consent(self, belief: DialogueBelief, utterance: str,
                       asr_confidence: float) -> Tuple[bool, str]:
        """同意溯源：低置信/模糊表达不解锁硬伦理谓词；要求复述或保持阻塞。"""
        text = utterance.strip().lower()
        affirmative = any(w in text for w in
                          ("yes", "ok", "agree", "confirm", "可以", "同意", "确认"))
        negative = any(w in text for w in ("no", "stop", "don't", "不要", "拒绝", "停"))
        if negative:
            belief.consent_verified = False
            belief.consent_confidence = asr_confidence
            self._log("consent_check", {
                "utterance": utterance, "asr_confidence": asr_confidence,
                "result": "DENIED"}, "dialogue:consent")
            return False, "被明确拒绝"
        if not affirmative:
            belief.consent_verified = None
            self._log("consent_check", {
                "utterance": utterance, "asr_confidence": asr_confidence,
                "result": "AMBIGUOUS"}, "dialogue:consent")
            return False, "未识别到明确肯定，需复述"
        if asr_confidence < self.asr_consent_threshold:
            belief.consent_verified = None
            belief.consent_confidence = asr_confidence
            self._log("consent_check", {
                "utterance": utterance, "asr_confidence": asr_confidence,
                "result": "LOW_CONFIDENCE_REPAIR"}, "dialogue:consent")
            return False, "ASR 置信度不足，需重复确认（不得用低置信语音解锁）"
        belief.consent_verified = True
        belief.consent_confidence = asr_confidence
        self._log("consent_check", {
            "utterance": utterance, "asr_confidence": asr_confidence,
            "result": "VERIFIED"}, "dialogue:consent")
        return True, "同意已验证"

    def handle_stop_command(self, belief: DialogueBelief, utterance: str,
                            asr_confidence: float = 0.9) -> bool:
        """人类停止指令 -> 硬控制覆盖（安全侧保守触发；低置信也先停再确认）。"""
        text = utterance.strip().lower()
        stop = any(w in text for w in ("stop", "wait", "停", "等等", "别动"))
        if stop:
            self._log("human_stop_override", {
                "utterance": utterance, "asr_confidence": asr_confidence,
                "action": "ZERO_VELOCITY"}, "human:override")
            return True
        return False


# ==================== 4. 近失记忆与伦理接口（承接第 4 轮） ====================

def ethics_preflight(chunk_type: str, ctx: Dict[str, Any],
                     belief: DialogueBelief) -> str:
    """承袭第 4 轮定义 11 的硬伦理谓词：对话只能补足同意证据，不能绕过硬规则。

    接触类动作在人体近旁且无同意 -> 阻塞；同意必须来自 DialogueManager 的
    verify_consent（低置信 ASR 不置 True）。脆弱物体高速仍是独立硬谓词。
    """
    contact = chunk_type in ("grasp", "place", "handoff")
    if contact and ctx.get("human_near") and not ctx.get("consent_confirmed", False):
        if belief.consent_verified is True:
            return "R1_PASS_VERIFIED_CONSENT"
        return "BLOCK_E1_CONSENT_REQUIRED"
    if ctx.get("fragile") and ctx.get("speed_norm", 0.0) > 0.6:
        return "BLOCK_E2_FRAGILE_SPEED"
    return "R0_PASS"


@dataclass
class NearMissMemory:
    """近失/险情计数 -> 提升后续裕度与降低遮挡区速度上限。"""
    counts: Dict[str, int] = field(default_factory=dict)
    margin_bonus: float = 0.0
    speed_cap: float = 1.0

    def record(self, key: str, near_miss: bool = True) -> None:
        self.counts[key] = self.counts.get(key, 0) + 1
        if near_miss:
            self.margin_bonus = min(0.35, self.margin_bonus + 0.12)
            self.speed_cap = max(0.55, self.speed_cap - 0.08)

    def top(self, k: int = 3) -> List[Tuple[str, int]]:
        return sorted(self.counts.items(), key=lambda x: -x[1])[:k]


# ==================== 5. DDAO-EMBC 集成控制器与仿真 ====================

@dataclass
class ChunkPlan:
    name: str
    chunk_type: str
    start_x: float
    end_x: float
    duration: float
    verify_radius: float = 0.5


class DDAOController:
    """块执行 + 预测避障 + 对话状态机 + 审计/近失记忆。"""

    def __init__(self, audit: Optional[AuditLog] = None,
                 dialog: Optional[DialogueManager] = None,
                 safety: Optional[DynamicSafetyFilter] = None,
                 memory: Optional[NearMissMemory] = None,
                 affect: Optional[Affect] = None) -> None:
        self.audit = audit or AuditLog()
        self.dialog = dialog or DialogueManager(self.audit)
        self.safety = safety or DynamicSafetyFilter(SafetyParam())
        self.memory = memory or NearMissMemory()
        self.affect = affect or Affect()
        self.belief = DialogueBelief()

    def plan_tse(self, chunks: List[ChunkPlan], humans: List[HumanAgent]
                 ) -> List[Dict[str, Any]]:
        """块级时空安全包络检查：标出不可执行的块，需要等待/重规划/对话。"""
        out = []
        for c in chunks:
            vel = ((c.end_x - c.start_x) / max(c.duration, 1e-6), 0.0)
            ok, worst = self.safety.envelope_feasible(
                (c.start_x, 0.0), vel, c.duration, humans, self.belief)
            out.append({"chunk": c.name, "tse_ok": ok, "worst_clearance": worst})
            self.audit.append("tse_check", {
                "chunk": c.name, "tse_ok": ok, "worst_clearance": worst},
                reviewer="safety:tse")
        return out

    def run_line_episode(self, mode: str, cooperative: bool,
                         seed: int = 0, max_steps: int = 220
                         ) -> Dict[str, Any]:
        """简化 1D 走廊 / 2D 横穿场景，用于对照与机制自检。

        mode ∈ {none, yield, ours}:
          none  : 无避障直行（碰撞对照）
          yield : 预测冲突即保守让行，但无对话
          ours  : 预测 + 对话管理（announce 触发合作者让行；不合作仍让行兜底）
        """
        rng = random.Random(seed)
        dt = 0.1
        robot_pos: Vec = (0.0, 0.0)
        goal_x = 10.0
        speed = 1.0 * self.affect.speed_cap * self.memory.speed_cap
        human = HumanAgent("pedestrian", (5.0, -3.0), (0.0, 0.6),
                           cooperative=cooperative, will_stop_if_announced=True,
                           response_delay=round(0.4 + 0.4 * rng.random(), 2),
                           intent_true="yield" if cooperative else "assert")
        self.belief = DialogueBelief()
        self.belief.intent = {"yield": 0.15, "assert": 0.35, "cooperate": 0.15,
                              "stop": 0.05, "unknown": 0.30}
        announced_at: Optional[float] = None
        response_at: Optional[float] = None
        human_responded = False
        collision = False
        min_dist = float("inf")
        steps = 0
        yielded_steps = 0
        dialogue_act = "SILENCE"
        dialogues: List[Dict[str, Any]] = []
        for step in range(max_steps):
            t = step * dt
            # 人类运动更新（若已响应 announce 则提前停止让行）
            if (mode == "ours" and announced_at is not None
                    and not human_responded
                    and human.cooperative and human.will_stop_if_announced
                    and t >= announced_at + human.response_delay):
                human.stop_velocity = True
                human_responded = True
                response_at = t
                self.dialog.observe_response(self.belief, "motion_yield")
                dialogues.append({"t": round(t, 2), "obs": "motion_yield",
                                  "entropy": round(self.belief.entropy(), 3)})
            if not human.stop_velocity:
                human.pos = vadd(human.pos, vmul(human.vel, dt))
            # 机器人决策
            desired = (speed, 0.0)
            humans = [human]
            threat = self.safety.min_clearance(
                robot_pos, desired, humans, self.belief)[0] < 0.0
            if mode == "none":
                vel = desired
                sec_info = {"yielded": False, "clearance": 0.0}
            else:
                if mode == "ours":
                    act = self.dialog.select_action(
                        self.belief, threat=threat, need_consent=False,
                        consent_given=True, asr_feasible=True)
                    dialogue_act = act.act
                    if act.act == "ANNOUNCE" and self.belief.pending_act is None:
                        self.dialog.register_turn(self.belief, act)
                        announced_at = t
                        dialogues.append({"t": round(t, 2), "act": "ANNOUNCE",
                                          "entropy": round(self.belief.entropy(), 3)})
                    elif self.belief.pending_act is not None:
                        self.belief.pending_ticks += 1
                        if self.belief.pending_ticks > 12 and not human_responded:
                            self.dialog.observe_response(self.belief, "timeout")
                            dialogues.append({
                                "t": round(t, 2), "obs": "timeout",
                                "entropy": round(self.belief.entropy(), 3)})
                vel, sec_info = self.safety.safe_command(
                    robot_pos, desired, humans, self.belief,
                    speed_cap=speed)
                if sec_info.get("yielded"):
                    yielded_steps += 1
            robot_pos = vadd(robot_pos, vmul(vel, dt))
            steps += 1
            d = vdist(robot_pos, human.pos)
            min_dist = min(min_dist, d)
            if d < self.safety.p.robot_radius + self.safety.p.human_radius:
                collision = True
                self.audit.append("collision", {
                    "t": round(t, 2), "dist": round(d, 3), "mode": mode},
                    reviewer="sim")
                break
            # 近失记录（非碰撞但进入预警带）
            if not collision and d < 1.3:
                self.memory.record("crossing:near_miss", near_miss=True)
            if robot_pos[0] >= goal_x:
                break
        result = {
            "mode": mode, "cooperative": cooperative, "seed": seed,
            "collision": collision, "min_dist": round(min_dist, 3),
            "time": round(steps * dt, 2), "yielded_steps": yielded_steps,
            "final_x": round(robot_pos[0], 2),
            "dialogue_act": dialogue_act,
            "entropy_final": round(self.belief.entropy(), 3),
            "yield_prob_final": round(self.belief.yield_prob(), 3),
            "dialogues": dialogues,
        }
        self.audit.append("episode_result", result, reviewer="controller")
        return result


# ==================== 6. 演示与自检 ====================

def demo_belief_and_dialogue() -> None:
    print("=" * 72)
    print("[Demo 1] 对话信念更新 + VOI 触发 + 同意溯源（定义 19-20）")
    audit = AuditLog()
    dm = DialogueManager(audit, ask_feasible=lambda: True)
    b = DialogueBelief()
    b.intent = {"yield": 0.15, "assert": 0.35, "cooperate": 0.15,
                "stop": 0.05, "unknown": 0.30}
    print(f"  初始信念 entropy={b.entropy():.3f} yield_prob={b.yield_prob():.3f}")
    act = dm.select_action(b, threat=True, need_consent=False, consent_given=True)
    dm.register_turn(b, act)
    print(f"  高冲突+高熵 -> act={act.act} (VOI={act.voi:.3f}, cost={act.cost:.2f})")
    dm.observe_response(b, "yield_signal")
    print(f"  观测到让行信号后 entropy={b.entropy():.3f} "
          f"yield_prob={b.yield_prob():.3f} coop={b.cooperation_evidence:.2f}")
    act2 = dm.select_action(b, threat=False, need_consent=False, consent_given=True)
    print(f"  观测让行且冲突解除后再触发 -> act={act2.act} ({act2.reason})")
    # 低风险应静默
    b2 = DialogueBelief()
    act3 = dm.select_action(b2, threat=False, need_consent=False, consent_given=True)
    print(f"  无冲突场景 -> act={act3.act}")
    # 同意溯源 + 硬伦理谓词
    print("  同意溯源与伦理预检：")
    for utt, conf in [("可以，继续", 0.95), ("ok", 0.45), ("不要", 0.95), ("嗯？", 0.9)]:
        bb = DialogueBelief()
        ok, msg = dm.verify_consent(bb, utt, conf)
        verdict = ethics_preflight("grasp", {"human_near": True}, bb)
        print(f"    utterance={utt!r} conf={conf:.2f} -> verified={ok} "
              f"ethics={verdict} ({msg})")
    # 停止指令
    bb = DialogueBelief()
    stop = dm.handle_stop_command(bb, "stop now", 0.92)
    print(f"  人类停止指令 -> hard_override={stop}")
    frag = ethics_preflight("grasp", {"fragile": True, "speed_norm": 0.7},
                            DialogueBelief())
    print(f"  脆弱物体高速硬谓词 -> {frag}")
    print(f"  审计条数={len(audit.records)} 链完整={audit.verify()}")


def demo_tse_and_cbf() -> None:
    print()
    print("=" * 72)
    print("[Demo 2] 动态障碍预测 + 块级时空安全包络 TSE + CBF 投影（定义 16-18）")
    safety = DynamicSafetyFilter(SafetyParam())
    belief = DialogueBelief()
    human = HumanAgent("crossing", (5.0, -2.0), (0.0, 0.6))
    ok, worst = safety.envelope_feasible((2.0, 0.0), (1.0, 0.0), 3.0,
                                         [human], belief)
    print(f"  块 envelope(2->5.0, 3.0s) 对人类横穿: feasible={ok} worst={worst}")
    human.stop_velocity = True
    ok2, worst2 = safety.envelope_feasible((2.0, 0.0), (1.0, 0.0), 3.0,
                                           [human], belief)
    print(f"  人类已停步让行后: feasible={ok2} worst={worst2}")
    # 一阶 CBF 半空间投影示例：人距 1.2m，期望速度朝人方向，安全裕度约 1.05m
    human2 = HumanAgent("near", (1.2, 0.0), (0.0, 0.0))
    u_proj = safety.cbf_velocity((0.0, 0.0), (1.0, 0.0), [human2], belief)
    print(f"  CBF 投影: desired=(1.00,0.00) -> projected=({u_proj[0]:.2f},{u_proj[1]:.2f})")
    u_safe, info = safety.safe_command((0.0, 0.0), (1.0, 0.0), [human2], belief)
    print(f"  预测冲突决策: safe_u=({u_safe[0]:.2f},{u_safe[1]:.2f}) "
          f"yielded={info['yielded']} clearance={info['clearance']}")


def demo_episode_comparison() -> None:
    print()
    print("=" * 72)
    print("[Demo 3] 横穿行人场景：无避障 / 保守让行 / 对话协商（种子 7）")
    for mode in ("none", "yield", "ours"):
        ctrl = DDAOController(affect=Affect("calm"))
        res = ctrl.run_line_episode(mode, cooperative=True, seed=7)
        print(f"  mode={mode:<5s} collision={res['collision']} "
              f"min_dist={res['min_dist']:.2f} time={res['time']:.1f}s "
              f"yielded_steps={res['yielded_steps']} act={res['dialogue_act']} "
              f"entropy={res['entropy_final']}")
        if res["dialogues"]:
            print(f"    dialogue_trace={res['dialogues']}")
    print("  非合作行人（disregard announce）:")
    ctrl = DDAOController(affect=Affect("calm"))
    res = ctrl.run_line_episode("ours", cooperative=False, seed=7)
    print(f"  mode=ours cooperative=False collision={res['collision']} "
          f"min_dist={res['min_dist']:.2f} time={res['time']:.1f}s "
          f"yielded_steps={res['yielded_steps']} entropy={res['entropy_final']}")


def demo_occlusion_and_audit() -> None:
    print()
    print("=" * 72)
    print("[Demo 4] 遮挡突现行人 + 近失记忆 + 审计篡改检测（定义 22）")
    audit = AuditLog()
    memory = NearMissMemory()
    safety = DynamicSafetyFilter(SafetyParam())
    # 遮挡区突然出现静止行人（t=2.5 时机器人在 x=2.5，行人在 x=4.0）
    robot_pos: Vec = (0.0, 0.0)
    human = HumanAgent("occluded", (4.0, 0.0), (0.0, 0.0))
    hidden = True
    dt = 0.1
    min_dist = 9.9
    for step in range(120):
        t = step * dt
        if hidden and t >= 2.9:
            hidden = False
            audit.append("obstacle_detected", {
                "t": round(t, 2), "human": human.name,
                "dist": round(vdist(robot_pos, human.pos), 2)},
                reviewer="perception")
        speed = 1.0 * (1.0 - memory.margin_bonus) if memory.margin_bonus else 1.0
        speed *= memory.speed_cap
        desired = (speed, 0.0)
        if not hidden:
            vel, info = safety.safe_command(
                robot_pos, desired, [human], DialogueBelief(),
                speed_cap=speed)
        else:
            vel = desired
        robot_pos = vadd(robot_pos, vmul(vel, dt))
        min_dist = min(min_dist, vdist(robot_pos, human.pos))
        if robot_pos[0] >= 4.0 - safety.p.robot_radius - safety.p.human_radius:
            break
    near = min_dist < 1.3
    if near:
        memory.record("occlusion:emergence", near_miss=True)
        audit.append("near_miss", {
            "scenario": "occlusion_emergence", "min_dist": round(min_dist, 2),
            "new_margin_bonus": round(memory.margin_bonus, 2),
            "new_speed_cap": round(memory.speed_cap, 2)}, reviewer="memory")
    print(f"  首次遮挡突现: min_dist={min_dist:.2f} near_miss={near} "
          f"memory_top={memory.top()} margin_bonus={memory.margin_bonus:.2f} "
          f"speed_cap={memory.speed_cap:.2f}")
    # 第二次同场景（记忆生效，速度更低 => 发现时更远/更早让行）
    robot_pos = (0.0, 0.0)
    human = HumanAgent("occluded", (4.0, 0.0), (0.0, 0.0))
    hidden = True
    min_dist2 = 9.9
    for step in range(120):
        t = step * dt
        if hidden and t >= 2.9:
            hidden = False
        speed = 1.0 * memory.speed_cap
        desired = (speed, 0.0)
        if not hidden:
            vel, _ = safety.safe_command(robot_pos, desired, [human],
                                         DialogueBelief(), speed_cap=speed)
        else:
            vel = desired
        robot_pos = vadd(robot_pos, vmul(vel, dt))
        min_dist2 = min(min_dist2, vdist(robot_pos, human.pos))
        if robot_pos[0] >= 4.0 - safety.p.robot_radius - safety.p.human_radius:
            break
    print(f"  记忆生效后第二次: min_dist={min_dist2:.2f} (>首次 {min_dist2 > min_dist})")
    print(f"  审计条数={len(audit.records)} 链完整={audit.verify()}")
    audit.tamper_last("dist", 9.99)
    print(f"  篡改后链完整={audit.verify()}")


def demo_batch() -> None:
    print()
    print("=" * 72)
    print("[Demo 5] 批量对照（每种 40 回合；50% 合作 / 50% 不合作；种子 0..39）")
    modes = ("none", "yield", "ours")
    stats = {m: {"collision": 0, "time_coop": [], "time_noncoop": [],
                 "min_dist": []} for m in modes}
    for m in modes:
        for seed in range(40):
            coop = (seed % 2 == 0)
            ctrl = DDAOController(affect=Affect("calm"))
            res = ctrl.run_line_episode(m, cooperative=coop, seed=seed)
            s = stats[m]
            if res["collision"]:
                s["collision"] += 1
            s["min_dist"].append(res["min_dist"])
            if coop:
                s["time_coop"].append(res["time"])
            else:
                s["time_noncoop"].append(res["time"])
    for m in modes:
        s = stats[m]
        tc = sum(s["time_coop"]) / len(s["time_coop"])
        tn = sum(s["time_noncoop"]) / len(s["time_noncoop"])
        md = sum(s["min_dist"]) / len(s["min_dist"])
        print(f"  {m:<5s}: collision={s['collision']:2d}/40 "
              f"mean_time_coop={tc:5.2f}s mean_time_noncoop={tn:5.2f}s "
              f"mean_min_dist={md:.2f}")


def main() -> None:
    demo_belief_and_dialogue()
    demo_tse_and_cbf()
    demo_episode_comparison()
    demo_occlusion_and_audit()
    demo_batch()
    print("=" * 72)


if __name__ == "__main__":
    main()

```

## 2. 关键算法细节

### (1) 对话信念与 VOI 触发（定义 19–20 → `DialogueBelief` / `DialogueManager`）
信念维护 `intent ∈ {yield, assert, cooperate, stop, unknown}` 的分布，观测（`yield_signal / motion_yield / continue / timeout`）经似然表做贝叶斯更新；`cooperation_evidence` 仅在正向观测时上升，并据此有界调整社会裕度。`select_action` 先处理硬伦理同意需求，再检查 pending/回合预算/通道可行性，最后用 `VOI ≈ H(b) × threat` 与打断成本比较决定 ANNOUNCE 或 SILENCE；`register_turn` 消耗回合预算并设 pending，超时注入 `timeout` 观测并回到物理让行兜底。实测：高冲突+高熵时 `entropy=1.448` 触发 `ANNOUNCE`；观测让行信号后 `entropy=0.942, yield_prob=0.846`；无冲突/已解除时 `SILENCE`；人类不合作时超时后信念收敛到 assert（`entropy=0.551`）且零碰撞让行，时间与无对话让行相同（12.60s），没有额外风险或死等。

### (2) 动态避障：预测可达集、TSE 与硬安全滤器（定义 16–18 → `DynamicSafetyFilter`）
预测障碍占用 `O_j(Δ)` 并随提前量扩张不确定半径；安全距离含 robot/human 半径、硬底线 `ε_hard`、定位与速度不确定度，以及随合作证据有界下降的社会裕度（下限为硬底线）。`min_clearance` 沿当前速度外推检查最小间隙；`safe_command` 在预测冲突时输出零速让行，否则做一阶 CBF 半空间投影并限幅，投影后仍复检；`envelope_feasible` 是整个块时长内的 TSE 检查。实测：块 envelop(2→5.0, 3.0s) 对人类横穿 `feasible=False worst=-1.09`，人类停步让行后 `feasible=True worst=0.71`；CBF 投影把 `(1.00,0.00)` 修正为 `(0.15,0.00)`；对已侵入预测冲突的期望速度，安全层直接输出 `safe_u=(0,0), yielded=True`。

### (3) 同意溯源、停止硬覆盖与伦理预检（定义 22 → `verify_consent` / `ethics_preflight`）
`verify_consent` 要求明确肯定、无否定、且 ASR 置信度 `≥ 0.85` 才置 `consent_verified=True`；低置信/歧义/拒绝均不解锁硬伦理谓词。`ethics_preflight` 延续第 4 轮硬伦理：接触动作在人体近旁且无验证同意 -> `BLOCK_E1_CONSENT_REQUIRED`；经对话验证同意后 -> `R1_PASS_VERIFIED_CONSENT`；脆弱物体高速仍独立 `BLOCK_E2_FRAGILE_SPEED`。人类停止指令触发 `human_stop_override` 事件（安全侧硬覆盖）。实测 4 类回复：`可以，继续`(0.95)->verified；`ok`(0.45)/`不要`(0.95)/`嗯？`(0.90)->均未解锁；停止指令 `hard_override=True`。

### (4) 遮挡近失记忆与审计链（定义 22 → `NearMissMemory` / `AuditLog`）
遮挡区突现行人（检测时距 1.10m < 1.3m 预警带）记为近失：`margin_bonus=0.12, speed_cap=0.92` 并对齐第 4 轮痛点；同场景第二次运行最小间距由 1.10m 提升到 1.33m。审计链覆盖对话动作/观测、同意检查、停止覆盖、TSE 检查、近失与回合结果；未篡改 `verify=True`，`tamper_last` 后 `verify=False`。

## 3. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 |
|------|------------|------------|
| 预测可达集（每 tick）| `O(M·H/Δt)` | `O(M·H/Δt)` |
| CBF/安全滤器（每 tick）| `O(M)` | `O(M)` |
| 块 TSE 预检（每规划）| `O(K·M·L_c/Δt)` | `O(K)` |
| 信念更新（每观测）| `O(|Θ|)` | `O(|Θ|)` |
| VOI 选动作（每决策）| `O(|M|·|Θ|)` | `O(|M|)` |
| 同意溯源/停止检测 | `O(1)` | `O(1)` |
| 审计 append / verify | `O(|payload|)` / `O(N_rec)` | `O(N_rec)` / `O(1)` |
| 近失记忆 | `O(1)` | `O(|Mem|)` |

高频层由 `M·H/Δt` 主导，对话为事件驱动，主要延迟仍在 ASR/R2 人工；`ask_feasible`、回合预算、超时与 DEFER 提供兜底。

## 4. 验证方法与实测结果

```bash
cd /home/runner/work/xuen/xuen/workspace && python3 ddao_embc.py
```

实测输出摘要（与本文件代码一致）：

1. **Demo 1 对话与伦理**：初始 `entropy=1.448, yield_prob=0.300`；高冲突高熵 -> `ANNOUNCE (VOI=1.448, cost=0.15)`；观测让行信号后 `entropy=0.942, yield_prob=0.846, coop=0.70`；冲突解除后 -> `SILENCE`；同意溯源 4 用例分别为 verified / 低置信拒绝 / 明确拒绝 / 歧义拒绝；停止指令 `hard_override=True`；脆弱高速 `BLOCK_E2_FRAGILE_SPEED`；审计 9 条链完整 True。
2. **Demo 2 动态避障**：TSE 对人类横穿 `feasible=False worst=-1.09`，停步后 `True worst=0.71`；CBF 投影 `(1.00,0.00)->(0.15,0.00)`；冲突决策 `safe_u=(0.00,0.00) yielded=True clearance=-1.146`。
3. **Demo 3 横穿场景（种子 7）**：`none` 碰撞 `True`（min_dist=0.70，4.4s）；`yield` 碰撞 `False`（min_dist=1.32，12.6s，yielded_steps=25）；`ours` 碰撞 `False`（min_dist=2.10，10.7s，yielded_steps=6，对话 t=0.9 ANNOUNCE -> t=1.5 motion_yield）；`ours` 非合作行人碰撞 `False`（min_dist=1.32，12.6s，yielded_steps=25，entropy=0.551）。
4. **Demo 4 遮挡与审计**：首次遮挡突现 min_dist=1.10, near_miss=True，记忆 `occlusion:emergence=1, margin_bonus=0.12, speed_cap=0.92`；第二次 min_dist=1.33；审计 2 条链完整 True，篡改后 False。
5. **Demo 5 批量对照（每模式 40 回合，50% 合作/50% 非合作，种子 0..39）**：

| 模式 | 碰撞 | 合作场景均时 | 非合作场景均时 | 平均最小间距 |
|------|------|--------------|----------------|--------------|
| `none` | 40/40 | 4.40s | 4.40s | 0.70 |
| `yield` | 0/40 | 12.60s | 12.60s | 1.32 |
| `ours` | 0/40 | 10.75s | 12.60s | 1.69 |

**诚实说明**：以上是轻量离散仿真自检，用于验证机制闭环与数值趋势，不等于真实机器人/真人实验；真实验证需按第 6 节协议与留出场景进行，并报告置信区间与失败案例。

## 5. 消融与实验设计

- **对照**：B1=ERIM-EMBC（无动态避障/无对话）；B2=反应式避障（DWA/APF）；B3=预测式速度障碍/MPC 无对话；B4=脚本化对话+反应式；B5=保守让行无对话；B6=DDAO-EMBC（本方案）。
- **消融**：A1 无信念；A2 无 VOI（有冲突必问）；A3 无超时/回合预算；A4 无 TSE；A5 无同意溯源；A6 无停止硬覆盖；A7 无承诺迟滞；A8 无近失记忆；A9 无 CBF 仅停车。
- **指标**：碰撞率、硬安全裕度违例、最小间距、deadline 内任务成功率、完成时间、让行步数、对话回合数、不必要打断率、同意假接受/假拒绝率、硬伦理违规率、死锁率、舒适度、审计完整率与篡改检出率、近失复发率。
- **协议**：5 种子 × 10^4 场景回合，80/20 场景与人类策略留出，留一场景族测试，均值 ± 95% CI；对 `m_soc`、`θ_asr`、`λ_turn`、`ε_0/σ` 做敏感性分析；真机小样本做 Sim2Real 初探。

## 6. 本轮结论一句话

把「对话管理」从无状态问答升级为带信念、VOI、超时与同意溯源的交互策略，把「动态避障」从静态块验证升级为预测可达集 + 块级 TSE + CBF 硬安全滤器；对话只降低意图不确定性并协商合作，物理与伦理硬底线不可让渡，近失记忆与哈希链审计使 LLM-EMBC-AVD++ 从「能干活、抗延迟、可问责」进化为「会协商、可预测、遇动态人也能守住硬安全」的具身协作者。
