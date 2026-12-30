"""HICAC-EMBC: Human-Intent-Conditioned Action Chunking.

核心：把动作块从「机器人单方面提交的不可中断计划」升级为
「人机共享的可协商契约」——块携带人类可读意图、安全检查点、
权限仲裁与同意门；人类信号异步更新意图信念，块长按人响应延迟、
意图不确定度与风险自适应；干预时只回退到最近安全检查点并复用前缀。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import math


# ==================== 1. 数据结构 ====================

@dataclass
class HumanSignal:
    t: float
    kind: str                 # gaze / gesture / speech / override / consent
    content: str              # 目标假设名，或 "STOP" / "ACCEPT" / "REJECT"
    confidence: float = 0.8


@dataclass
class Checkpoint:
    step: int                 # 块内步索引
    safe: bool = True


@dataclass
class ChunkContract:
    """定义 1：协作块契约。"""
    chunk_id: int
    intent: str                       # 人类可读意图（当前最可能目标）
    horizon_steps: int                # H，块长（步）
    checkpoints: List[Checkpoint]
    verify_ok: bool = False
    required_consent: bool = False
    authority: str = "AUTONOMOUS"     # AUTONOMOUS / SHARED / TELEOP / PAUSE
    summary: str = ""


# ==================== 2. 人类意图信念 ====================

class IntentBelief:
    """定义 2：对离散目标假设的在线贝叶斯式信念。"""

    def __init__(self, goals: List[str], prior: Optional[Dict[str, float]] = None):
        n = len(goals)
        self.goals = list(goals)
        p = prior or {g: 1.0 / n for g in goals}
        self.belief: Dict[str, float] = {g: float(p.get(g, 0.0)) for g in goals}
        self._normalize()

    def _normalize(self) -> None:
        s = sum(self.belief.values())
        if s <= 1e-12:
            for g in self.goals:
                self.belief[g] = 1.0 / len(self.goals)
        else:
            for g in self.goals:
                self.belief[g] /= s

    def update(self, sig: HumanSignal, weight: float = 1.0) -> None:
        if sig.content in self.belief:
            for g in self.goals:
                boost = 1.0 + 2.0 * sig.confidence if g == sig.content else 1.0
                self.belief[g] *= boost ** weight
            self._normalize()

    def entropy(self) -> float:
        """归一化熵 U ∈ [0,1]。"""
        n = len(self.goals)
        if n <= 1:
            return 0.0
        h = -sum(p * math.log(p + 1e-12) for p in self.belief.values())
        return max(0.0, min(1.0, h / math.log(n)))

    def confidence(self, top_k: int = 1) -> float:
        vals = sorted(self.belief.values(), reverse=True)
        return float(sum(vals[:top_k]))

    def map_goal(self) -> str:
        return max(self.belief.items(), key=lambda kv: kv[1])[0]


# ==================== 3. 自适应块长与权限仲裁 ====================

@dataclass
class HorizonConfig:
    alpha_c: float = 0.30   # 每次协同/重规划开销
    beta_c: float = 0.50    # 开环偏离代价
    lambda_u: float = 0.80  # 意图不确定度权重
    lambda_r: float = 0.60  # 风险权重
    h_min: int = 2
    h_max: int = 20
    tau_h: float = 0.20     # 人类响应延迟（归一化秒）


class HorizonPolicy:
    """定义 4：H*(t)=clip(sqrt(α_c(1+τ_h)/(β_c+λ_u U+λ_r R)))。"""

    def __init__(self, cfg: Optional[HorizonConfig] = None):
        self.cfg = cfg or HorizonConfig()

    def horizon(self, uncertainty: float, risk: float,
                trust: float = 1.0, proximity: float = 1.0) -> int:
        c = self.cfg
        denom = c.beta_c + c.lambda_u * uncertainty + c.lambda_r * risk
        h = math.sqrt(c.alpha_c * (1.0 + c.tau_h) / max(denom, 1e-6))
        scale = max(0.4, min(1.2, trust * proximity))
        h = max(c.h_min, min(c.h_max, h * scale * c.h_max))
        return int(round(h))


class AuthorityArbiter:
    """定义 3：权限仲裁；人类最终否决权优先。"""

    def __init__(self, risk_high: float = 0.65, conf_low: float = 0.55):
        self.risk_high = risk_high
        self.conf_low = conf_low

    def decide(self, risk: float, intent_conf: float,
               override: Optional[str]) -> Tuple[str, float]:
        """返回 (authority_mode, human_authority_alpha)。"""
        if override == "STOP":
            return "PAUSE", 1.0
        if override == "TELEOP":
            return "TELEOP", 1.0
        if risk >= self.risk_high or intent_conf < self.conf_low:
            return "SHARED", 0.5
        return "AUTONOMOUS", 0.0


class ConsentGate:
    """定义 5：高风险/低置信块需人类同意；超时回退安全动作。"""

    def __init__(self, risk_gate: float = 0.6, conf_gate: float = 0.6,
                 timeout: float = 2.0):
        self.risk_gate = risk_gate
        self.conf_gate = conf_gate
        self.timeout = timeout

    def requires_consent(self, risk: float, intent_conf: float) -> bool:
        return risk >= self.risk_gate or intent_conf < self.conf_gate

    def resolve(self, signals: List[HumanSignal], t_now: float,
                t_ask: float) -> str:
        for s in signals:
            if s.t >= t_ask and s.kind in ("speech", "consent", "gesture"):
                if s.content == "REJECT":
                    return "REJECT"
                if s.content == "ACCEPT":
                    return "ACCEPT"
        if t_now - t_ask >= self.timeout:
            return "TIMEOUT"
        return "PENDING"


# ==================== 4. 可中断块执行器 ====================

@dataclass
class ExecStats:
    completed: bool = False
    wasted_steps: int = 0          # 因干预被浪费/回退的步数
    executed_steps: int = 0
    interventions: int = 0
    consent_waits: int = 0
    mode_log: List[str] = field(default_factory=list)


class InterruptibleExecutor:
    """在安全检查点响应异步人类信号：复用已完成前缀，仅回退最近检查点。"""

    def __init__(self, checkpoint_interval: int = 2,
                 emergency_immediate: bool = True):
        self.checkpoint_interval = checkpoint_interval
        self.emergency_immediate = emergency_immediate

    def run(self, goal: str, start_progress: int, target_progress: int,
            signals: List[HumanSignal], belief: IntentBelief,
            risk: float, naive: bool = False,
            horizon_fn: Optional[HorizonPolicy] = None) -> Tuple[str, int, ExecStats]:
        stats = ExecStats()
        prog = start_progress
        cur_goal = goal
        applied = 0
        pending_goal: Optional[str] = None
        pending_since: Optional[int] = None
        hpol = horizon_fn or HorizonPolicy()
        step = 0
        while prog < target_progress:
            step += 1
            # 收集到达的人类信号
            while applied < len(signals) and signals[applied].t <= step * 0.1:
                sig = signals[applied]
                applied += 1
                if sig.content == "STOP" or sig.kind == "override":
                    stats.interventions += 1
                    if not naive and not self.emergency_immediate:
                        continue
                    # 紧急停止：立即暂停；非紧急在检查点处理
                    if sig.content == "STOP":
                        stats.mode_log.append("PAUSE")
                        stats.wasted_steps += max(0, target_progress - prog) if naive else 0
                        return "PAUSE", prog, stats
                if sig.content in belief.goals and sig.content != cur_goal:
                    belief.update(sig)
                    if pending_since is None:
                        pending_since = prog
                    pending_goal = sig.content
                elif sig.content in belief.goals:
                    belief.update(sig)

            at_cp = (prog % self.checkpoint_interval == 0)
            if pending_goal is not None and (naive or at_cp):
                new_goal = pending_goal
                pending_goal = None
                if new_goal != cur_goal:
                    stats.interventions += 1
                    if naive:
                        # 朴素：整块作废，回到起点重做（浪费已执行前缀）
                        stats.wasted_steps += max(0, prog - start_progress)
                        return new_goal, start_progress, stats
                    else:
                        # 可中断：回退到信号到达前最近安全检查点，复用前缀
                        floor = ((pending_since if pending_since is not None else prog)
                                 // self.checkpoint_interval) * self.checkpoint_interval
                        stats.wasted_steps += max(0, prog - floor)
                        prog = floor
                        pending_since = None
                        cur_goal = new_goal
                        # 动态重算剩余块长
                        h = hpol.horizon(belief.entropy(), risk)
                        target_progress = min(target_progress, prog + h)

            # 执行一步（简化：朝目标推进）
            prog += 1
            stats.executed_steps += 1
            stats.mode_log.append("ACT")

        # 块末验证
        stats.completed = True
        return cur_goal, prog, stats


# ==================== 5. 协作块规划器 ====================

class CollaborativePlanner:
    """把块契约、意图信念、权限仲裁、同意门与可中断执行串起来。"""

    def __init__(self, goals: List[str], risk: float = 0.3,
                 checkpoint_interval: int = 2):
        self.belief = IntentBelief(goals)
        self.arbiter = AuthorityArbiter()
        self.consent = ConsentGate()
        self.horizon = HorizonPolicy()
        self.executor = InterruptibleExecutor(checkpoint_interval)

    def plan_chunk(self, chunk_id: int, risk: float,
                   trust: float = 1.0, proximity: float = 1.0) -> ChunkContract:
        conf = self.belief.confidence()
        mode, alpha = self.arbiter.decide(risk, conf, None)
        h = self.horizon.horizon(self.belief.entropy(), risk, trust, proximity)
        cps = [Checkpoint(i) for i in range(0, h + 1, 2)]
        intent = self.belief.map_goal()
        return ChunkContract(
            chunk_id=chunk_id,
            intent=intent,
            horizon_steps=h,
            checkpoints=cps,
            required_consent=self.consent.requires_consent(risk, conf),
            authority=mode,
            summary=f"意图『{intent}』，计划 {h} 步，权限={mode}，需同意={self.consent.requires_consent(risk, conf)}",
        )


# ==================== 6. 合成自检 ====================

def run_comparison() -> Dict[str, object]:
    goals = ["grasp_cup", "grasp_bottle"]
    # 人类在第 5 步发出改变目标的信号（原目标 grasp_cup -> grasp_bottle）
    signals = [HumanSignal(t=0.50, kind="gesture", content="grasp_bottle", confidence=0.9)]
    out = {}
    for mode in ("naive", "interruptible"):
        belief = IntentBelief(goals)
        executor = InterruptibleExecutor(checkpoint_interval=2)
        final_goal, prog, stats = executor.run(
            goal="grasp_cup", start_progress=0, target_progress=10,
            signals=signals, belief=belief, risk=0.3, naive=(mode == "naive"))
        out[mode] = {
            "final_goal": final_goal, "progress": prog,
            "wasted_steps": stats.wasted_steps,
            "executed_steps": stats.executed_steps,
            "interventions": stats.interventions,
        }
    return out


def run_selfcheck() -> None:
    print("=" * 72)
    print("[SelfCheck 1] 自适应块长：不确定/高风险 -> 短块，高置信/低风险 -> 长块")
    hp = HorizonPolicy()
    cases = [
        ("uncertain+risky", 0.95, 0.70),
        ("mid", 0.40, 0.35),
        ("confident+safe", 0.05, 0.10),
    ]
    for name, u, r in cases:
        print(f"  {name:16s} U={u:.2f} R={r:.2f} -> H*={hp.horizon(u, r)}")

    print("=" * 72)
    print("[SelfCheck 2] 意图信念更新与熵")
    b = IntentBelief(["grasp_cup", "grasp_bottle"])
    print(f"  prior: {b.belief} entropy={b.entropy():.3f} map={b.map_goal()}")
    b.update(HumanSignal(t=0.4, kind="gesture", content="grasp_bottle", confidence=0.9))
    print(f"  after gesture: {b.belief} entropy={b.entropy():.3f} map={b.map_goal()}")

    print("=" * 72)
    print("[SelfCheck 3] 权限仲裁与同意门")
    arb = AuthorityArbiter(); gate = ConsentGate()
    for name, risk, conf, ov in [
        ("safe/confident", 0.2, 0.9, None),
        ("risky", 0.8, 0.9, None),
        ("uncertain", 0.3, 0.4, None),
        ("human STOP", 0.2, 0.9, "STOP"),
    ]:
        mode, alpha = arb.decide(risk, conf, ov)
        print(f"  {name:16s} -> mode={mode:12s} alpha_h={alpha:.2f} consent={gate.requires_consent(risk, conf)}")

    print("=" * 72)
    print("[SelfCheck 4] 中途改目标：朴素整块回滚 vs 可中断前缀复用")
    res = run_comparison()
    for mode, d in res.items():
        print(f"  {mode:14s}: final_goal={d['final_goal']:<13s} progress={d['progress']} "
              f"wasted={d['wasted_steps']} executed={d['executed_steps']} interventions={d['interventions']}")

    print("=" * 72)
    print("[SelfCheck 5] 规划器输出的人类可读块契约")
    pl = CollaborativePlanner(["grasp_cup", "grasp_bottle"])
    pl.belief.update(HumanSignal(t=0.4, kind="gesture", content="grasp_bottle", confidence=0.7))
    c = pl.plan_chunk(chunk_id=0, risk=0.7)
    print(f"  summary: {c.summary}")
    print(f"  checkpoints: {[cp.step for cp in c.checkpoints]}")
    print("=" * 72)


if __name__ == "__main__":
    run_selfcheck()
