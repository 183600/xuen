from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import math

# ==================== 数据结构 ====================

@dataclass
class ChunkSpec:
    name: str
    chunk_type: str
    boundary_conf: float
    expected_deps: List[str] = field(default_factory=list)

@dataclass
class Material:
    name: str
    energy: float
    risk: float
    fto: bool = True

@dataclass
class ROSEvent:
    t: float
    kind: str                      # state / action_sent / action_done / cancel / error
    chunk: str
    payload: Dict[str, float] = field(default_factory=dict)

@dataclass
class UsabilitySample:
    task_success: bool
    time_s: float
    dominant_hand_s: float
    interventions: int
    prompts: int
    false_alarms: int
    confidence: float
    sus_items: List[int] = field(default_factory=list)   # 10 项，1..5
    tlx: List[float] = field(default_factory=list)      # 6 项，0..20

@dataclass
class UsabilityReport:
    success_rate: float
    time_on_task: float
    intervention_rate: float
    false_alarm_rate: float
    trust_error: float
    sus: float
    tlx: float
    composite: float


class UsabilityEvaluator:
    """把 ROS bag / 交互日志转成可约束的可用性向量。"""

    def __init__(self, w_success=1.0, w_time=0.15, w_intervention=0.6,
                 w_false_alarm=0.5, w_trust=0.4, w_sus=0.01, w_tlx=0.02):
        self.w = dict(success=w_success, time=w_time,
                      intervention=w_intervention, false_alarm=w_false_alarm,
                      trust=w_trust, sus=w_sus, tlx=w_tlx)

    @staticmethod
    def sus_score(items: List[int]) -> float:
        if len(items) != 10:
            return float("nan")
        s = 0.0
        for i, x in enumerate(items):
            s += (x - 1) if i % 2 == 0 else (5 - x)
        return 2.5 * s  # 0..100

    @staticmethod
    def tlx_score(items: List[float]) -> float:
        if len(items) != 6:
            return float("nan")
        return sum(items) / 6.0  # 0..20

    def evaluate(self, samples: List[UsabilitySample]) -> UsabilityReport:
        n = max(1, len(samples))
        succ = sum(s.task_success for s in samples) / n
        tot_time = sum(s.time_s for s in samples)
        tot_hand = sum(s.dominant_hand_s for s in samples)
        interventions = sum(s.interventions for s in samples)
        prompts = sum(s.prompts for s in samples)
        false_alarms = sum(s.false_alarms for s in samples)
        trust_err = sum(abs(s.confidence - (1.0 if s.task_success else 0.0))
                        for s in samples) / n
        sus_vals = [self.sus_score(s.sus_items) for s in samples
                    if len(s.sus_items) == 10]
        tlx_vals = [self.tlx_score(s.tlx) for s in samples if len(s.tlx) == 6]
        sus = sum(sus_vals) / len(sus_vals) if sus_vals else float("nan")
        tlx = sum(tlx_vals) / len(tlx_vals) if tlx_vals else float("nan")
        time_on_task = tot_time / n
        intervention_rate = interventions / max(1, prompts + interventions)
        false_alarm_rate = false_alarms / max(1, prompts + interventions)
        def norm_t(x: float) -> float:
            return x / 60.0
        sus_term = 0.0 if math.isnan(sus) else (100.0 - sus) / 100.0
        tlx_term = 0.0 if math.isnan(tlx) else tlx / 20.0
        composite = (self.w["success"] * succ
                     - self.w["time"] * norm_t(time_on_task)
                     - self.w["time"] * 0.05 * norm_t(tot_hand / n)
                     - self.w["intervention"] * intervention_rate
                     - self.w["false_alarm"] * false_alarm_rate
                     - self.w["trust"] * trust_err
                     - self.w["sus"] * sus_term * 100.0
                     - self.w["tlx"] * tlx_term * 20.0)
        return UsabilityReport(succ, time_on_task, intervention_rate,
                               false_alarm_rate, trust_err, sus, tlx, composite)


class ROSRuntime:
    """轻量 ROS 2 动作图运行时：模拟 action execute/cancel/timeout/fallback。"""

    def __init__(self, deadline_s: float = 1.0):
        self.deadline_s = deadline_s
        self.events: List[ROSEvent] = []
        self.action_state: Dict[str, str] = {}
        self.t = 0.0

    def send_action(self, chunk: ChunkSpec, now: float) -> bool:
        self.t = now
        missing = [d for d in chunk.expected_deps
                   if self.action_state.get(d) != "succeeded"]
        if missing:
            self.events.append(ROSEvent(now, "error", chunk.name,
                                        {"missing_deps": float(len(missing))}))
            return False
        self.action_state[chunk.name] = "active"
        self.events.append(ROSEvent(now, "action_sent", chunk.name))
        return True

    def complete_action(self, chunk: ChunkSpec, ok: bool, now: float) -> bool:
        if chunk.name not in self.action_state:
            return False
        status = "succeeded" if ok else "aborted"
        self.action_state[chunk.name] = status
        self.events.append(ROSEvent(now, "action_done", chunk.name,
                                    {"ok": 1.0 if ok else 0.0}))
        return True

    def check_timeout_and_cancel(self, chunk: ChunkSpec, now: float) -> bool:
        """超时则发 cancel 并置 aborted；返回是否发生了超时取消。"""
        if self.action_state.get(chunk.name) == "active" and \
                now - self.t > self.deadline_s:
            self.action_state[chunk.name] = "aborted"
            self.events.append(ROSEvent(now, "cancel", chunk.name))
            return True
        return False


class AdaptiveChunkPlanner:
    """按边界置信度、可用性成本与 ROS 原子依赖自适应分块/合并。"""

    def __init__(self, split_threshold: float = 0.65):
        self.split_threshold = split_threshold

    def refine(self, chunks: List[ChunkSpec]) -> List[ChunkSpec]:
        out: List[ChunkSpec] = []
        for c in chunks:
            if c.boundary_conf < self.split_threshold:
                mid = c.name + "_a"
                out.append(ChunkSpec(mid, c.chunk_type, c.boundary_conf,
                                     c.expected_deps))
                out.append(ChunkSpec(c.name + "_b", "recovery", 0.9,
                                     [mid]))
            else:
                out.append(c)
        return out


class InteractionPolicy:
    """可用性感知 ACT/ASK/WAIT/DEFER：显式计入打断成本与误报成本。"""

    def __init__(self, ask_cost: float = 0.25, false_alarm_cost: float = 0.35,
                 time_cost: float = 0.1):
        self.ask_cost = ask_cost
        self.false_alarm_cost = false_alarm_cost
        self.time_cost = time_cost

    def choose(self, confidence: float, risk: float,
               uncertainty: float) -> Tuple[str, float]:
        options: Dict[str, float] = {}
        options["ACT"] = confidence * (1.0 - risk) - 2.0 * risk
        options["ASK"] = (1.0 - confidence) * (1.0 - risk) - self.ask_cost \
            - self.false_alarm_cost * risk
        options["WAIT"] = 0.1 - self.time_cost * uncertainty
        options["DEFER"] = risk * 0.6 - self.ask_cost * 0.5
        kind = max(options, key=options.get)
        return kind, round(options[kind], 4)


# ==================== 合成演示 ====================

def demo() -> None:
    print("=" * 72)
    print("[1] ROS 动作执行：超时取消 + 缺失依赖报错")
    rt = ROSRuntime(deadline_s=1.0)
    c0 = ChunkSpec("approach", "approach", 0.9)
    c1 = ChunkSpec("grasp", "grasp", 0.8, ["approach"])
    assert rt.send_action(c0, 0.0)
    assert rt.complete_action(c0, True, 0.4)
    assert rt.send_action(c1, 0.5)
    assert rt.check_timeout_and_cancel(c1, 2.0)
    assert not rt.send_action(ChunkSpec("place", "place", 0.8, ["grasp"]), 2.1)
    for e in rt.events:
        print(f"  t={e.t:.1f} {e.kind:<11s} {e.chunk:<12s} {e.payload}")
    print()

    print("=" * 72)
    print("[2] 可用性评估：SUS / NASA-TLX / 干预率 / 复合分")
    ev = UsabilityEvaluator()
    sus10 = [4, 1, 4, 2, 5, 2, 4, 1, 5, 2]  # 标准 SUS 计算应得 85
    print(f"  SUS(示例) = {ev.sus_score(sus10):.1f} (期望 85.0)")
    good = [UsabilitySample(True, 20.0, 4.0, 0, 1, 0, 0.85,
                            sus10, [4, 5, 6, 5, 4, 5]) for _ in range(5)]
    bad = [UsabilitySample(False, 45.0, 12.0, 2, 4, 2, 0.45,
                           [2, 2, 3, 2, 2, 3, 2, 2, 3, 2],
                           [14, 15, 13, 12, 11, 14]) for _ in range(5)]
    rg, rb = ev.evaluate(good), ev.evaluate(bad)
    for tag, r in (("良好", rg), ("较差", rb)):
        print(f"  {tag}: succ={r.success_rate:.2f} time={r.time_on_task:.1f}s "
              f"intv={r.intervention_rate:.2f} fa={r.false_alarm_rate:.2f} "
              f"trust_err={r.trust_error:.2f} SUS={r.sus:.1f} "
              f"TLX={r.tlx:.1f} composite={r.composite:.3f}")
    assert rg.composite > rb.composite
    print()

    print("=" * 72)
    print("[3] 自适应分块：低边界置信度块被拆为执行 + 恢复块")
    planner = AdaptiveChunkPlanner(split_threshold=0.65)
    raw = [ChunkSpec("approach", "approach", 0.9),
           ChunkSpec("grasp", "grasp", 0.45, ["approach"]),
           ChunkSpec("place", "place", 0.8, ["grasp"])]
    refined = planner.refine(raw)
    for c in refined:
        print(f"  {c.name:<14s} type={c.chunk_type:<9s} "
              f"conf={c.boundary_conf:.2f} deps={c.expected_deps}")
    assert len(refined) == 4 and any(c.chunk_type == "recovery"
                                     for c in refined)
    print()

    print("=" * 72)
    print("[4] 交互策略在不确定性/风险下的 ACT/ASK/WAIT/DEFER 选择")
    pol = InteractionPolicy()
    cases = [(0.9, 0.1, 0.2), (0.4, 0.15, 0.7), (0.85, 0.7, 0.6),
             (0.55, 0.9, 0.9)]
    for conf, risk, unc in cases:
        kind, u = pol.choose(conf, risk, unc)
        print(f"  conf={conf:.2f} risk={risk:.2f} unc={unc:.2f} -> "
              f"{kind:<5s} utility={u:+.3f}")
    print("=" * 72)


if __name__ == "__main__":
    demo()
