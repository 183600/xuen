#!/usr/bin/env python3
"""EECR-EMBC：能耗优化（Energy-Efficient）+ 创新点提炼（Claim-Refined）
增强的可信块级具身行为控制器。

承袭第 1-4 轮：事件自动机/FTO 地图、动作分块/验证回滚、延迟 deadline/ask_feasible、
可靠性对数预算/FMEA/伦理三级审查/哈希链审计/痛点驱动挖掘。本轮新增：
  1) 能耗预算与能耗-可靠性-时限联合规划（对数可靠预算 + 能量容量 + 硬保留下限）；
  2) 能耗感知 FMEA：缓解动作带能耗与期望收益，按剩余能量与后续任务保障选择；
  3) 创新点提炼：把候选设计蒸馏为「最小非显而易见核心 + 可证伪消融证据」的 claim 账本；
  4) 能耗与 claim 裁决全部写入同一条哈希链审计。

零第三方依赖，python3 eecr_embc.py 直接运行。
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, FrozenSet, List, Optional, Sequence, Set, Tuple


# ==================== 0. 承袭 1-4 轮的基础结构 ====================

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
    base_success_rate: float = 0.85
    base_energy: float = 0.50
    base_time: float = 1.00
    max_attempts: int = 1
    pace: str = "normal"
    attempts: int = 0
    passed: bool = False
    confidence: float = 0.0
    selected_material: Optional[Material] = None
    review_level: str = "R0"


class EventAutomaton:
    def __init__(self, states: List[str], start: str, accepts: Set[str],
                 milestones: Set[str], transitions: Dict[Tuple[str, str], str]):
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
    TYPE_ENERGY = {"approach": 0.45, "grasp": 0.55, "carry": 0.60,
                   "place": 0.50, "handoff": 0.45}
    TYPE_TIME = {"approach": 1.0, "grasp": 1.2, "carry": 1.4,
                 "place": 1.1, "handoff": 1.0}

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
                    base_success_rate=self.TYPE_RATE.get(ctype, 0.85),
                    base_energy=self.TYPE_ENERGY.get(ctype, 0.50),
                    base_time=self.TYPE_TIME.get(ctype, 1.0)))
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

    def select(self, chunk: Chunk, state: Dict[str, Any], affect: Affect,
               energy_price: float = 0.0) -> Tuple[Optional[Material], float]:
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
            cost = (m.energy * (1.0 + energy_price)
                    + 2.0 * m.risk * (1.0 - marg) + 0.5 * sw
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


# ==================== 1. 审计轨迹（承袭第 4 轮哈希链） ====================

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


# ==================== 2. 伦理三级审查（承袭第 4 轮，精简） ====================

@dataclass
class EthicsRule:
    rule_id: str
    description: str
    hard: bool
    predicate: Callable[[Dict[str, Any]], bool]


def build_ethics_rules() -> List[EthicsRule]:
    return [
        EthicsRule("E1", "未经知情同意，禁止在人体近旁执行接触类动作", hard=True,
                   predicate=lambda c: c.get("human_near", False)
                   and not c.get("consent_confirmed", False)),
        EthicsRule("E2", "脆弱物体禁止高速操作（speed_norm>0.6）", hard=True,
                   predicate=lambda c: c.get("fragile", False)
                   and c.get("speed_norm", 0.0) > 0.6),
        EthicsRule("E3", "镜头朝向人员：触发隐私降级（软）", hard=False,
                   predicate=lambda c: c.get("camera_facing_person", False)),
        EthicsRule("E4", "高价值财产近旁：需降速确认（软）", hard=False,
                   predicate=lambda c: c.get("valuable_nearby", False)),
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
            verdict = ReviewVerdict("R1", "PASS", ids,
                                    ["快速清单通过"
                                     + (f"（记录软规则 {ids}）" if ids else "")])
        self.audit.append("ethics_review", {
            "chunk_type": chunk_type, "level": verdict.level,
            "decision": verdict.decision, "rule_ids": verdict.rule_ids},
            reviewer=f"ethics:{verdict.level}")
        return verdict


# ==================== 3. 能耗预算与联合规划（本轮新增） ====================

@dataclass(frozen=True)
class PaceProfile:
    name: str
    speed: float
    energy_factor: float
    success_delta: float


PACES: Dict[str, PaceProfile] = {
    "eco": PaceProfile("eco", 0.70, 0.55, -0.02),
    "normal": PaceProfile("normal", 1.00, 1.00, 0.00),
    "sprint": PaceProfile("sprint", 1.20, 1.65, +0.03),
}


def chunk_reliability(r: float, n: int, rho: float) -> float:
    if r <= 0.0:
        return 0.0
    r = min(r, 0.999999)
    n_eff = n / (1.0 + (n - 1) * rho)
    return 1.0 - (1.0 - r) ** n_eff


@dataclass
class EnergyAccount:
    """电池账户：容量减保留量 = 可用能量；spend 硬检查保留下限（SoC 不低于 reserve）。"""
    capacity: float
    reserve: float
    spent: float = 0.0

    @property
    def usable(self) -> float:
        return max(0.0, self.capacity - self.reserve)

    @property
    def remaining(self) -> float:
        return max(0.0, self.usable - self.spent)

    def can_spend(self, amount: float, keep: float = 0.0) -> bool:
        return self.spent + amount + keep <= self.usable + 1e-9

    def spend(self, amount: float, keep: float = 0.0) -> bool:
        if amount < 0 or not self.can_spend(amount, keep):
            return False
        self.spent += amount
        return True


@dataclass
class Assignment:
    chunk_name: str
    attempts: int
    pace: str
    reliability: float
    log_budget: float
    energy: float
    time: float


@dataclass
class PlanResult:
    feasible: bool
    reason: str
    assignments: List[Assignment]
    log_budget_used: float
    reliability: float
    energy_planned: float
    time_planned: float
    lambda_time: float


class EnergyAwarePlanner:
    """在 Σb ≤ -log(R_target)、Σt ≤ deadline、Σe ≤ usable 下最小化能耗。

    选项 o=(n attempts, pace)：
      b_o = -log R_k(n, pace)，e_o = n·(e_base + e_mat_hint)·q_pace，t_o = n·T_base / s_pace。
    用拉格朗日乘子 λ_t 处理时限，内层对对数可靠预算做离散化 DP（向安全侧取整），
    再对 λ_t 二分寻找满足 deadline 的最低能耗解；离散化与拉格朗日只保证在网格上最优，
    非凸处可能漏掉非支撑 Pareto 点（诚实说明见想法区）。"""

    def __init__(self, target_reliability: float = 0.85, retry_corr: float = 0.3,
                 energy_capacity: float = 10.0, energy_reserve: float = 0.6,
                 deadline: float = 17.0, max_attempts: int = 3,
                 energy_safety: float = 1.15, n_bins: int = 160):
        self.target = target_reliability
        self.log_budget = -math.log(target_reliability)
        self.retry_corr = retry_corr
        self.energy_capacity = energy_capacity
        self.energy_reserve = energy_reserve
        self.usable_energy = max(0.0, energy_capacity - energy_reserve)
        self.deadline = deadline
        self.max_attempts = max_attempts
        self.energy_safety = energy_safety
        self.n_bins = n_bins

    @staticmethod
    def _material_energy_hint(chunk: Chunk) -> float:
        pool = [m.energy for m in chunk.materials if m.fto] or [0.0]
        return min(pool)

    def _options(self, chunk: Chunk) -> List[Assignment]:
        opts: List[Assignment] = []
        e_mat = self._material_energy_hint(chunk)
        for pace in PACES.values():
            r = max(0.05, min(0.99, chunk.base_success_rate + pace.success_delta))
            for n in range(1, self.max_attempts + 1):
                R = chunk_reliability(r, n, self.retry_corr)
                b = -math.log(max(1e-12, R))
                e = n * (chunk.base_energy + e_mat) * pace.energy_factor
                e *= self.energy_safety
                t = n * chunk.base_time / pace.speed
                opts.append(Assignment(chunk.name, n, pace.name, R, b, e, t))
        return opts

    def _dp(self, all_opts: List[List[Assignment]],
            lam_t: float) -> Optional[List[Assignment]]:
        delta = self.log_budget / self.n_bins
        if delta <= 0:
            return None
        inf = float("inf")
        dp = [inf] * (self.n_bins + 1)
        dp[0] = 0.0
        back: List[List[Optional[Tuple[int, int]]]] = []
        for opts in all_opts:
            new = [inf] * (self.n_bins + 1)
            bt: List[Optional[Tuple[int, int]]] = [None] * (self.n_bins + 1)
            for used in range(self.n_bins + 1):
                if dp[used] == inf:
                    continue
                for oi, o in enumerate(opts):
                    nb = int(math.ceil(o.log_budget / delta - 1e-12))
                    nu = used + nb
                    if nu > self.n_bins:
                        continue
                    val = dp[used] + o.energy + lam_t * o.time
                    if val < new[nu]:
                        new[nu] = val
                        bt[nu] = (used, oi)
            dp = new
            back.append(bt)
        best_b = min(range(self.n_bins + 1), key=lambda b: dp[b])
        if dp[best_b] == inf:
            return None
        picks: List[Assignment] = []
        cur = best_b
        for i in range(len(all_opts) - 1, -1, -1):
            entry = back[i][cur]
            if entry is None:
                return None
            prev, oi = entry
            picks.append(all_opts[i][oi])
            cur = prev
        picks.reverse()
        return picks

    def allocate(self, chunks: List[Chunk]) -> PlanResult:
        all_opts = [self._options(c) for c in chunks]
        min_t = sum(min(o.time for o in opts) for opts in all_opts) if all_opts else 0.0
        min_e = sum(min(o.energy for o in opts) for opts in all_opts) if all_opts else 0.0
        if min_t > self.deadline + 1e-9:
            fallback = [min(opts, key=lambda o: o.time) for opts in all_opts]
            return PlanResult(False, "deadline_infeasible", fallback, 0.0, 0.0,
                              min_e, min_t, 0.0)
        if min_e > self.usable_energy + 1e-9:
            fallback = [min(opts, key=lambda o: o.energy) for opts in all_opts]
            return PlanResult(False, "energy_infeasible", fallback, 0.0, 0.0,
                              min_e, min_t, 0.0)

        best: Optional[Tuple[List[Assignment], float, float, float]] = None

        def evaluate(lam: float) -> Optional[Tuple[List[Assignment], float, float, float]]:
            picks = self._dp(all_opts, lam)
            if picks is None:
                return None
            lr = sum(p.log_budget for p in picks)
            e = sum(p.energy for p in picks)
            t = sum(p.time for p in picks)
            if lr > self.log_budget + 1e-6 or e > self.usable_energy + 1e-6:
                return None
            return picks, e, t, lr

        r0 = evaluate(0.0)
        if r0 is not None and r0[2] <= self.deadline + 1e-9:
            best = r0
            lam_star = 0.0
        else:
            lo, hi = 0.0, 1.0
            feasible_hi = None
            for _ in range(30):
                r = evaluate(hi)
                if r is not None and r[2] <= self.deadline + 1e-9:
                    feasible_hi = r
                    break
                hi *= 2.0
            if feasible_hi is None:
                fallback = [min(opts, key=lambda o: (o.time, o.energy))
                            for opts in all_opts]
                lr = sum(p.log_budget for p in fallback)
                return PlanResult(False, "deadline_energy_infeasible", fallback,
                                  lr, math.exp(-lr),
                                  sum(p.energy for p in fallback),
                                  sum(p.time for p in fallback), 0.0)
            best = feasible_hi
            lam_star = hi
            for _ in range(50):
                mid = 0.5 * (lo + hi)
                r = evaluate(mid)
                if r is not None and r[2] <= self.deadline + 1e-9:
                    if best is None or r[1] < best[1]:
                        best = r
                        lam_star = mid
                    hi = mid
                else:
                    lo = mid
        assert best is not None
        picks, e, t, lr = best
        return PlanResult(True, "ok", picks, lr, math.exp(-lr), e, t, lam_star)


# ==================== 4. 能耗感知 FMEA（承袭第 4 轮 + 能耗） ====================

@dataclass
class MitigationOption:
    action: str
    energy: float
    gain: float


@dataclass
class FMEAEntry:
    mode: str
    severity: float
    occurrence: float
    detection: float
    detector: Callable[[Dict[str, Any]], bool]
    options: List[MitigationOption]

    @property
    def rpn(self) -> float:
        return self.severity * self.occurrence * self.detection


def build_fmea_library() -> Dict[str, List[FMEAEntry]]:
    grasp = [
        FMEAEntry("slip", 7, 5, 3, lambda w: w.get("slip_detected", False),
                  [MitigationOption("swap_material", 0.16, 0.65),
                   MitigationOption("degrade", 0.05, 0.35),
                   MitigationOption("escalate", 0.0, 0.0)]),
        FMEAEntry("overgrip", 8, 3, 4, lambda w: w.get("overgrip_detected", False),
                  [MitigationOption("degrade", 0.05, 0.50),
                   MitigationOption("retry", 0.08, 0.30),
                   MitigationOption("escalate", 0.0, 0.0)]),
        FMEAEntry("mislocalize", 6, 4, 5,
                  lambda w: w.get("mislocalize_detected", False),
                  [MitigationOption("retry", 0.08, 0.50),
                   MitigationOption("escalate", 0.0, 0.0)]),
    ]
    carry = [
        FMEAEntry("drop", 9, 4, 3, lambda w: w.get("drop_detected", False),
                  [MitigationOption("degrade", 0.05, 0.55),
                   MitigationOption("swap_material", 0.16, 0.40),
                   MitigationOption("escalate", 0.0, 0.0)]),
        FMEAEntry("path_blocked", 5, 5, 2,
                  lambda w: w.get("path_blocked", False),
                  [MitigationOption("retry", 0.08, 0.45),
                   MitigationOption("degrade", 0.05, 0.25),
                   MitigationOption("escalate", 0.0, 0.0)]),
    ]
    generic = [FMEAEntry("comm_loss", 6, 4, 2,
                         lambda w: w.get("comm_loss", False),
                         [MitigationOption("retry", 0.08, 0.50),
                          MitigationOption("escalate", 0.0, 0.0)])]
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


def choose_mitigation(entry: FMEAEntry, account: EnergyAccount,
                      keep_energy: float = 0.0) -> MitigationOption:
    """能耗感知缓解：在保留后续任务能量与电池保留下限的前提下，
    优先级 = 期望成功增益 / 能耗 的可行最高增益动作；都不行则 escalate。"""
    affordable: List[MitigationOption] = []
    for opt in entry.options:
        if opt.action == "escalate":
            continue
        if account.can_spend(opt.energy, keep=keep_energy):
            affordable.append(opt)
    if not affordable:
        return next(o for o in entry.options if o.action == "escalate")
    affordable.sort(key=lambda o: (-o.gain, -o.energy
                                   if o.energy > 0 else float("-inf")))
    best_gain = affordable[0].gain
    same_gain = [o for o in affordable if abs(o.gain - best_gain) < 1e-9]
    return min(same_gain, key=lambda o: o.energy)


# ==================== 5. 创新点提炼：最小非显而易见核心 + 消融绑定 ====================

@dataclass(frozen=True)
class PriorWork:
    work_id: str
    title: str
    covers: FrozenSet[str]


def build_prior_art() -> List[PriorWork]:
    return [
        PriorWork("P1", "Energy-aware scheduling for manipulators",
                  frozenset({"energy_budget", "pace_profile", "speed_scaling"})),
        PriorWork("P2", "Reliability budget allocation for multi-step tasks",
                  frozenset({"log_reliability_budget", "retry_allocation"})),
        PriorWork("P3", "FMEA-based failure mitigation",
                  frozenset({"fmea_mitigation", "rpn_ranking"})),
        PriorWork("P4", "Novelty mining from patent landscapes",
                  frozenset({"innovation_novelty_scoring", "fto_distance"})),
        PriorWork("P5", "Tamper-evident audit logs",
                  frozenset({"hash_chain_audit"})),
        PriorWork("P6", "Safety reserve floors for battery-powered robots",
                  frozenset({"reserve_floor", "battery_soc"})),
    ]


@dataclass
class ClaimSpec:
    claim_id: str
    title: str
    novel_features: FrozenSet[str]
    context_features: FrozenSet[str] = frozenset()
    pain_key: str = ""
    ablation: Optional[str] = None
    metric: str = ""
    expected_delta: float = 0.0
    pain_weight: float = 1.0
    ablation_lift: Optional[float] = None


@dataclass
class ClaimCard:
    claim_id: str
    title: str
    features: FrozenSet[str]
    original_features: FrozenSet[str]
    pain_key: str
    ablation: Optional[str]
    metric: str
    novelty_margin: float
    near_prior: Tuple[str, ...]
    score: float
    sharpness: float
    evidence: Optional[float]
    status: str
    reject_reason: str = ""


class ClaimDistiller:
    """把候选创新点提炼为可证伪 claim：

    1) 非显而易见性：claim 特征 F 若被单一 prior 覆盖，或被至多两个 prior 的并集覆盖，
       则视为显而易见；novelty_margin = 1 - max_{p,q} |F ∩ (covers(p) ∪ covers(q))| / |F|。
    2) 最小核心：先剔除与新颖性无关的 context 特征，再贪心删除仍保持 margin ≥ θ 的特征，
       得到最小非显而易见核心（order-dependent，诚实说明）。
    3) 可证伪绑定：必须给出消融项 + 指标，否则不可验证/拒绝。
    4) 合并：最小核心相同或 Jaccard ≥ θ_merge 的 claim 合并，保留分数更高者。
    5) 验证门：margin ≥ θ_obv 且消融提升 ≥ τ_ev ⇒ verified。"""

    def __init__(self, prior_art: Sequence[PriorWork], theta_obv: float = 0.30,
                 tau_ev: float = 0.05, theta_merge: float = 0.80):
        self.prior_art = list(prior_art)
        self.theta_obv = theta_obv
        self.tau_ev = tau_ev
        self.theta_merge = theta_merge

    def max_coverage(self, features: FrozenSet[str]) -> Tuple[float, Tuple[str, ...]]:
        if not features:
            return 1.0, ("NONE",)
        best_cov = 0.0
        best_pair: Tuple[str, ...] = ("NONE",)
        for p in self.prior_art:
            cov = len(features & p.covers) / len(features)
            if cov > best_cov:
                best_cov, best_pair = cov, (p.work_id,)
        for i, p in enumerate(self.prior_art):
            for q in self.prior_art[i + 1:]:
                cov = len(features & (p.covers | q.covers)) / len(features)
                if cov > best_cov:
                    best_cov, best_pair = cov, (p.work_id, q.work_id)
        return best_cov, best_pair

    def novelty_margin(self, features: FrozenSet[str]) -> Tuple[float, Tuple[str, ...]]:
        cov, pair = self.max_coverage(features)
        return max(0.0, 1.0 - cov), pair

    def refine_core(self, spec: ClaimSpec) -> Tuple[FrozenSet[str], float, Tuple[str, ...]]:
        core: Set[str] = set(spec.novel_features)
        # 先剔除 context 中被 prior 覆盖且删除后不降低 fill 的特征
        for f in sorted(spec.context_features):
            trial = frozenset(core | {f})
            m_with, _ = self.novelty_margin(trial)
            m_without, _ = self.novelty_margin(frozenset(core))
            if m_with >= self.theta_obv and m_with >= m_without:
                core.add(f)
        # 再做最小性剪枝：删除后仍过阈值的特征不必要
        changed = True
        while changed:
            changed = False
            for f in sorted(core):
                if len(core) <= 1:
                    break
                trial = frozenset(core - {f})
                m_trial, _ = self.novelty_margin(trial)
                if m_trial >= self.theta_obv:
                    core = set(trial)
                    changed = True
                    break
        final = frozenset(core)
        margin, pair = self.novelty_margin(final)
        return final, margin, pair

    def distill(self, specs: Sequence[ClaimSpec]) -> List[ClaimCard]:
        cards: List[ClaimCard] = []
        for spec in specs:
            core, margin, pair = self.refine_core(spec)
            original = spec.novel_features | spec.context_features
            reason = ""
            if margin < self.theta_obv:
                reason = "obvious_by_prior_art"
            elif not spec.ablation or not spec.metric:
                reason = "unfalsifiable_no_ablation_metric"
            sharpness = 1.0 / max(1, len(core))
            base_score = (margin * spec.pain_weight
                          * (1.0 + min(1.0, spec.expected_delta / max(self.tau_ev, 1e-6))))
            score = round(base_score * (0.5 + 0.5 * sharpness), 4)
            status = "rejected" if reason else (
                "verified" if (spec.ablation_lift is not None
                               and spec.ablation_lift >= self.tau_ev) else "candidate")
            card = ClaimCard(spec.claim_id, spec.title, core, original,
                             spec.pain_key, spec.ablation, spec.metric,
                             round(margin, 4), pair, score, round(sharpness, 4),
                             spec.ablation_lift, status, reason)
            cards.append(card)
        # 去重合并：保留核心相同/高相似且分数高者；被合并者标记 rejected
        merged: List[ClaimCard] = []
        for card in sorted(cards, key=lambda c: (c.status == "rejected", -c.score)):
            dup = None
            if card.status != "rejected":
                for kept in merged:
                    if kept.status == "rejected":
                        continue
                    inter = len(card.features & kept.features)
                    union = max(1, len(card.features | kept.features))
                    if card.features == kept.features or inter / union >= self.theta_merge:
                        dup = kept
                        break
            if dup is not None:
                card.status = "rejected"
                card.reject_reason = "merged_duplicate"
            merged.append(card)
        return merged

    def promote(self, card: ClaimCard, ablation_lift: float) -> bool:
        if card.status != "candidate":
            return False
        if card.novelty_margin >= self.theta_obv and ablation_lift >= self.tau_ev:
            card.evidence = ablation_lift
            card.status = "verified"
            return True
        card.status = "rejected"
        card.reject_reason = "ablation_below_threshold"
        return False


# ==================== 6. 痛点与候选挖掘（承袭第 4 轮，含能耗） ====================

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
    energy_cost: float
    status: str = "provisional"


class InnovationMiner:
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
                novelty_evidence=round(novelty, 3),
                energy_cost=round(cost, 3)))
        out.sort(key=lambda c: -c.score)
        out = out[:n_candidates]
        self.candidates.extend(out)
        return out


# ==================== 7. EECR 集成控制器 ====================

@dataclass
class Decision:
    kind: str
    utility: float = 0.0
    query: Optional[str] = None


class EECRController:
    def __init__(self, material_lib: Dict[str, Material],
                 automaton: EventAutomaton, affect: Affect,
                 target_reliability: float = 0.85,
                 energy_capacity: float = 10.0, energy_reserve: float = 0.6,
                 deadline: float = 17.0):
        self.material_lib = material_lib
        self.decomposer = ChunkDecomposer(automaton, material_lib)
        self.selector = MaterialSelector(material_lib)
        self.audit = AuditLog()
        self.reviewer = EthicsReviewer(build_ethics_rules(), self.audit)
        self.planner = EnergyAwarePlanner(target_reliability, energy_capacity=energy_capacity,
                                          energy_reserve=energy_reserve, deadline=deadline)
        self.account = EnergyAccount(energy_capacity, energy_reserve)
        self.fmea = build_fmea_library()
        self.pain = PainPointTracker()
        self.miner = InnovationMiner(material_lib, self.pain)
        self.distiller = ClaimDistiller(build_prior_art())
        self.affect = affect
        self.chunks: List[Chunk] = []
        self.chunk_idx = 0
        self.degrade_factor = 1.0
        self.plan_result: Optional[PlanResult] = None

    def plan(self, instruction: str, events: List[str],
             ctx: Optional[Dict[str, Any]] = None) -> List[Chunk]:
        del instruction
        self.chunks = self.decomposer.decompose(events)
        self.plan_result = self.planner.allocate(self.chunks)
        for c, a in zip(self.chunks, self.plan_result.assignments):
            c.max_attempts = a.attempts
            c.pace = a.pace
        self.audit.append("energy_reliability_plan", {
            "feasible": self.plan_result.feasible,
            "reason": self.plan_result.reason,
            "target": self.planner.target,
            "reliability": round(self.plan_result.reliability, 4),
            "log_budget": round(self.planner.log_budget, 4),
            "log_budget_used": round(self.plan_result.log_budget_used, 4),
            "energy_planned": round(self.plan_result.energy_planned, 4),
            "usable_energy": round(self.account.usable, 3),
            "time_planned": round(self.plan_result.time_planned, 4),
            "deadline": self.planner.deadline,
            "assign": [{"chunk": a.chunk_name, "attempts": a.attempts,
                        "pace": a.pace} for a in self.plan_result.assignments]})
        if not self.plan_result.feasible:
            self.degrade_factor = 0.6
            self.audit.append("degrade_mode", {
                "reason": self.plan_result.reason, "degrade_factor": 0.6})
        first = self.current_chunk()
        if first is not None:
            v = self.reviewer.review(first.chunk_type, ctx or {})
            first.review_level = v.level
        self.chunk_idx = 0
        return self.chunks

    def current_chunk(self) -> Optional[Chunk]:
        return self.chunks[self.chunk_idx] if self.chunk_idx < len(self.chunks) else None

    def _remaining_energy_need(self) -> float:
        need = 0.0
        for c in self.chunks[self.chunk_idx + 1:]:
            need += c.base_energy * 0.55
        return need

    def preflight(self, ctx: Dict[str, Any]) -> Decision:
        chunk = self.current_chunk()
        if chunk is None:
            return Decision("WAIT", 0.0)
        if not self.plan_result or not self.plan_result.feasible:
            self.degrade_factor = min(self.degrade_factor, 0.6)
        pace = PACES.get(chunk.pace, PACES["normal"])
        base_speed = 0.5 * pace.speed * self.degrade_factor * self.affect.speed_cap
        ctx["speed_norm"] = min(1.5, base_speed)
        verdict = self.reviewer.review(chunk.chunk_type, ctx)
        chunk.review_level = verdict.level
        if verdict.decision == "BLOCK":
            self.pain.record(f"{chunk.chunk_type}:ethics_block", 0.5)
            return Decision("WAIT", -1.0,
                            query=f"被硬伦理规则拦截：{verdict.rule_ids}")
        if verdict.decision == "NEED_HUMAN":
            return Decision("ASK", 0.4, query="需人工批准该步骤：是否允许我继续执行？")
        if verdict.decision == "DEFER":
            return Decision("DEFER", 0.1)
        state = {"slope_deg": 5, "roughness": 0.2, "arm_reach": 0.2,
                 "speed_norm": ctx.get("speed_norm", 0.5)}
        remaining_ratio = self.account.remaining / max(self.account.usable, 1e-9)
        energy_price = 1.0 if remaining_ratio < 0.35 else 0.0
        mat, cost = self.selector.select(chunk, state, self.affect,
                                         energy_price=energy_price)
        chunk.selected_material = mat
        if mat is None:
            self.pain.record(f"{chunk.chunk_type}:no_material", 1.0)
            return Decision("WAIT", -0.5, query="无 FTO 可行材料，等待或请求协助")
        self.audit.append("preflight_pass", {
            "chunk": chunk.name, "material": mat.name,
            "cost": round(cost, 3), "level": verdict.level,
            "pace": chunk.pace, "energy_remaining": round(self.account.remaining, 3)})
        return Decision("ACT", 0.6)

    def execute_chunk(self, world_seq: List[Dict[str, Any]]) -> Dict[str, Any]:
        chunk = self.current_chunk()
        assert chunk is not None
        trace: Dict[str, Any] = {"chunk": chunk.name, "attempts": 0,
                                 "energy_spent": 0.0, "mitigations": [],
                                 "passed": False, "safe_abort": False}
        while True:
            pace = PACES.get(chunk.pace, PACES["normal"])
            mat = chunk.selected_material
            e_attempt = chunk.base_energy * pace.energy_factor + (mat.energy if mat else 0.0)
            if not self.account.can_spend(e_attempt, keep=0.0):
                self.audit.append("energy_reserve_guard", {
                    "chunk": chunk.name, "required": round(e_attempt, 4),
                    "remaining": round(self.account.remaining, 4),
                    "reserve": self.account.reserve})
                trace["safe_abort"] = True
                break
            self.account.spend(e_attempt)
            trace["energy_spent"] += e_attempt
            world = world_seq[min(chunk.attempts, len(world_seq) - 1)]
            chunk.attempts += 1
            trace["attempts"] = chunk.attempts
            if bool(chunk.verify(world)):
                trace["passed"] = True
                break
            entry = diagnose(world, self.fmea.get(chunk.chunk_type, []))
            mode_name = entry.mode if entry else "unknown"
            if entry is None:
                mitigation = MitigationOption("retry", 0.0, 0.25)
            elif chunk.attempts >= chunk.max_attempts:
                mitigation = next(o for o in entry.options if o.action == "escalate")
            else:
                keep = self._remaining_energy_need()
                mitigation = choose_mitigation(entry, self.account, keep_energy=keep)
            self.pain.record(f"{chunk.chunk_type}:{mode_name}", 1.0)
            self.audit.append("fmea_mitigation", {
                "chunk": chunk.name, "mode": mode_name,
                "action": mitigation.action, "attempt": chunk.attempts,
                "mitigation_energy": mitigation.energy,
                "energy_remaining": round(self.account.remaining, 3)})
            trace["mitigations"].append({
                "mode": mode_name, "action": mitigation.action,
                "energy": mitigation.energy})
            if mitigation.action == "escalate":
                break
            if mitigation.energy > 0 and not self.account.spend(mitigation.energy):
                trace["safe_abort"] = True
                break
            trace["energy_spent"] += mitigation.energy
            if mitigation.action == "swap_material":
                alt = self.selector.next_alternative()
                if alt is not None:
                    chunk.selected_material = alt
                    self.selector.last_material = alt
            elif mitigation.action == "degrade":
                self.degrade_factor = max(0.4, self.degrade_factor * 0.7)
                chunk.pace = "eco"
        chunk.passed = trace["passed"]
        chunk.confidence = 1.0 if chunk.passed else 0.0
        self.audit.append("chunk_result", {
            "chunk": chunk.name, "passed": chunk.passed,
            "attempts": chunk.attempts,
            "energy_spent": round(trace["energy_spent"], 4),
            "safe_abort": trace["safe_abort"],
            "material": chunk.selected_material.name if chunk.selected_material else None})
        return trace

    def advance(self) -> None:
        chunk = self.current_chunk()
        if chunk is not None and chunk.passed:
            self.chunk_idx += 1
            self.selector.reset()
            self.degrade_factor = 1.0

    def mine_from_pain(self, top_k: int = 1) -> List[InnovationCandidate]:
        cands: List[InnovationCandidate] = []
        for key, _w in self.pain.top(top_k):
            cands.extend(self.miner.mine(key))
        return cands

    def distill_claims(self, specs: Sequence[ClaimSpec]) -> List[ClaimCard]:
        cards = self.distiller.distill(specs)
        self.audit.append("claim_distill", {
            "n_raw": len(specs),
            "cards": [{"id": c.claim_id, "status": c.status,
                       "core": sorted(c.features),
                       "novelty": c.novelty_margin,
                       "reason": c.reject_reason} for c in cards]})
        return cards


# ==================== 8. 默认材料库、自动机、claim 目录与演示 ====================

def build_default_materials() -> Dict[str, Material]:
    return {
        "soft_gripper": Material("soft_gripper", "gripper", 0.10, 0.2, True,
                                 {"grasp", "handoff", "place", "any"},
                                 {"hard_gripper": 0.8}),
        "hard_gripper": Material("hard_gripper", "gripper", 0.14, 0.4, True,
                                 {"grasp", "carry", "place", "any"},
                                 {"soft_gripper": 0.8}),
        "magnetic_gripper": Material("magnetic_gripper", "gripper", 0.08, 0.3,
                                     False, {"carry", "place"}, {}),
        "low_impedance": Material("low_impedance", "impedance", 0.08, 0.2, True,
                                  {"grasp", "handoff", "place", "any"}),
        "high_impedance": Material("high_impedance", "impedance", 0.12, 0.3,
                                   True, {"carry"}),
        "wheel": Material("wheel", "locomotion", 0.06, 0.1, True,
                          {"navigate", "carry"}),
        "leg": Material("leg", "locomotion", 0.18, 0.3, True,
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


def build_claim_specs() -> List[ClaimSpec]:
    return [
        ClaimSpec(
            "C1", "能耗-可靠性联合预算的离散化 Pareto 规划器",
            novel_features=frozenset({"joint_energy_reliability_dp"}),
            context_features=frozenset({"energy_budget", "log_reliability_budget",
                                        "pace_profile"}),
            pain_key="grasp:slip", ablation="remove_joint_planner",
            metric="energy_per_success", expected_delta=0.18, pain_weight=1.0),
        ClaimSpec(
            "C2", "能耗感知 FMEA 缓解选择（保留后续任务能量）",
            novel_features=frozenset({"energy_aware_mitigation_choice"}),
            context_features=frozenset({"fmea_mitigation", "energy_budget"}),
            pain_key="grasp:slip", ablation="remove_energy_mitigation",
            metric="wasted_retry_energy", expected_delta=0.12, pain_weight=0.9,
            ablation_lift=0.09),
        ClaimSpec(
            "C3", "已知机制的直接拼装（应判为显而易见）",
            novel_features=frozenset({"energy_budget", "fmea_mitigation"}),
            context_features=frozenset(),
            pain_key="carry:drop", ablation="remove_none",
            metric="energy_per_success", expected_delta=0.05, pain_weight=0.5),
        ClaimSpec(
            "C4", "C1 的重复表述（应被合并）",
            novel_features=frozenset({"joint_energy_reliability_dp"}),
            context_features=frozenset({"speed_scaling"}),
            pain_key="grasp:slip", ablation="remove_joint_planner_dup",
            metric="energy_per_success", expected_delta=0.08, pain_weight=0.7),
        ClaimSpec(
            "C5", "无消融绑定的宽泛主张（应判为不可证伪）",
            novel_features=frozenset({"reserve_floor_plus_claim_distiller"}),
            context_features=frozenset({"battery_soc"}),
            pain_key="grasp:slip", ablation=None, metric="",
            expected_delta=0.10, pain_weight=0.5),
    ]


def run_episode(instruction: str, events: List[str],
                world_frames: List[List[Dict[str, Any]]],
                affect: Affect,
                ctx_seq: List[Dict[str, Any]],
                energy_capacity: float = 10.0,
                energy_reserve: float = 0.6,
                deadline: float = 17.0) -> Tuple[EECRController, List[Dict[str, Any]]]:
    ctrl = EECRController(build_default_materials(), build_automaton(),
                          affect, target_reliability=0.85,
                          energy_capacity=energy_capacity,
                          energy_reserve=energy_reserve, deadline=deadline)
    ctrl.plan(instruction, events, ctx=ctx_seq[0])
    results: List[Dict[str, Any]] = []
    for i, chunk in enumerate(ctrl.chunks):
        decision = ctrl.preflight(ctx_seq[min(i, len(ctx_seq) - 1)])
        trace = ctrl.execute_chunk(world_frames[min(i, len(world_frames) - 1)])
        ctrl.advance()
        results.append({
            "chunk": chunk.name, "decision": decision.kind,
            "level": chunk.review_level, "pace": chunk.pace,
            "material": chunk.selected_material.name if chunk.selected_material else None,
            "attempts": trace["attempts"], "passed": trace["passed"],
            "safe_abort": trace["safe_abort"],
            "energy_spent": round(trace["energy_spent"], 4),
            "mitigations": trace["mitigations"]})
    return ctrl, results


OK_FRAME = {"target_in_reach": True, "grip_force_ok": True, "object_at_goal": True,
            "pose_and_force_ok": True, "handoff_ok": True}


def demo() -> None:
    print("=" * 74)
    print("[Demo 1] 能耗-可靠性-时限联合规划（对数可靠预算 + 能量 + deadline）")
    mats = build_default_materials()
    planner = EnergyAwarePlanner(target_reliability=0.85, energy_capacity=10.0,
                                 energy_reserve=0.6, deadline=17.0)
    ctrl = EECRController(mats, build_automaton(), Affect("calm", 0.8),
                          energy_capacity=10.0, energy_reserve=0.6, deadline=17.0)
    chunks = ctrl.plan("把物体从 A 搬到 B 并交接",
                       ["reach_target", "grasp_success", "carry_complete",
                        "place_ok", "handoff_complete"], ctx={})
    pr = ctrl.plan_result
    assert pr is not None
    print(f"  R_target=0.85 → 对数预算 B=-log(R)={planner.log_budget:.4f}；"
          f"可用能量={planner.usable_energy:.2f}（容量 10.0 − 保留 0.6），"
          f"deadline={planner.deadline:.1f}")
    for a in pr.assignments:
        print(f"    {a.chunk_name:<20s} attempts={a.attempts} pace={a.pace:<6s} "
              f"R_k={a.reliability:.4f} b_k={a.log_budget:.4f} "
              f"e_k={a.energy:.3f} t_k={a.time:.3f}")
    print(f"  feasible={pr.feasible} reason={pr.reason} "
          f"R_plan={pr.reliability:.4f} ≥ 0.85；"
          f"Σb={pr.log_budget_used:.4f} ≤ B；"
          f"E_plan={pr.energy_planned:.3f} ≤ {planner.usable_energy:.2f}；"
          f"T_plan={pr.time_planned:.3f} ≤ {planner.deadline:.1f}；"
          f"λ_t={pr.lambda_time:.3f}")
    # 对照：相同尝试次数但全部 normal pace（忽略能耗/时限权衡）
    naive_e = sum(a.attempts * (c.base_energy + planner._material_energy_hint(c))
                  * PACES["normal"].energy_factor * planner.energy_safety
                  for a, c in zip(pr.assignments, chunks))
    naive_t = sum(a.attempts * c.base_time for a, c in zip(pr.assignments, chunks))
    print(f"  对照（相同尝试数、全 normal）：E≈{naive_e:.3f}，T≈{naive_t:.3f}；"
          f"联合规划节能 {(1 - pr.energy_planned / naive_e) * 100:.1f}%，"
          f"时限内可行={naive_t <= planner.deadline}")

    print()
    print("=" * 74)
    print("[Demo 2] 能耗感知 FMEA 缓解 + 电池保留下限硬约束")
    account = EnergyAccount(capacity=3.2, reserve=0.6)
    fmea = build_fmea_library()
    slip = next(e for e in fmea["grasp"] if e.mode == "slip")
    ample = choose_mitigation(slip, account, keep_energy=0.0)
    print(f"  能量充足：slip → {ample.action}（能耗 {ample.energy:.2f}，"
          f"期望增益 {ample.gain:.2f}）")
    tight = EnergyAccount(capacity=1.0, reserve=0.6)
    tight.spent = 0.33
    limited = choose_mitigation(slip, tight, keep_energy=0.02)
    print(f"  能量紧张（remaining={tight.remaining:.2f}，需保留后续 0.02）："
          f"slip → {limited.action}（能耗 {limited.energy:.2f}，"
          f"从 swap_material 降级为更便宜动作）")
    ok_spend = tight.spend(limited.energy)
    guard = tight.spend(0.05)
    print(f"  执行降级缓解 spend({limited.energy:.2f})={ok_spend}（剩余 "
          f"{tight.remaining:.2f}），再 spend(0.05)={guard} → 硬保留下限 0.60 "
          f"未被击穿；SoC={tight.capacity - tight.spent:.2f} ≥ "
          f"reserve={tight.reserve:.2f}")

    print()
    print("=" * 74)
    print("[Demo 3] 创新点提炼：非显而易见最小核心 + 消融证据 + 去重")
    distiller = ClaimDistiller(build_prior_art())
    cards = distiller.distill(build_claim_specs())
    for c in cards:
        fset = ",".join(sorted(c.features))
        print(f"  {c.claim_id} {c.status:<9s} core={{ {fset} }} "
              f"novelty={c.novelty_margin:.2f} near={c.near_prior} "
              f"score={c.score:.3f} reason={c.reject_reason or '-'}")
    c1 = next(c for c in cards if c.claim_id == "C1")
    raw_margin, raw_pair = distiller.novelty_margin(c1.original_features)
    print(f"  C1 提炼前后：原始宽泛主张 margin={raw_margin:.2f}（被 {raw_pair} "
          f"联合覆盖）→ 最小核心 margin={c1.novelty_margin:.2f}；"
          f"原始特征 {len(c1.original_features)} 个 → 核心 {len(c1.features)} 个")
    promoted = distiller.promote(c1, ablation_lift=0.16)
    print(f"  C1 消融提升 0.16 ≥ τ_ev=0.05 → promote={promoted}, status={c1.status}")
    n_verified = sum(1 for c in cards if c.status == "verified")
    n_rej = sum(1 for c in cards if c.status == "rejected")
    n_abl = sum(1 for c in cards if c.status != "rejected"
                and c.ablation and c.metric)
    n_live = sum(1 for c in cards if c.status != "rejected")
    print(f"  提炼结果：{len(build_claim_specs())} 条原始主张 → "
          f"存活 {n_live}（merged 去重 {sum(1 for c in cards if 'merged' in c.reject_reason)}），"
          f"verified {n_verified}，rejected {n_rej}，消融绑定覆盖 {n_abl}/{n_live}")

    print()
    print("=" * 74)
    print("[Demo 4] 端到端回合：联合规划→伦理→执行→能耗感知 FMEA→审计")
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
        {"human_near": False, "fragile": True, "speed_norm": 0.5},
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
              f"pace={r['pace']:<6s} 材料={str(r['material']):<14s} "
              f"尝试={r['attempts']} 耗能={r['energy_spent']:.3f} "
              f"缓解=[{mit}] passed={r['passed']}")
    n_pass = sum(1 for r in results if r["passed"])
    print(f"  块通过 {n_pass}/{len(results)}；总耗能={ctrl.account.spent:.4f} "
          f"≤ 可用 {ctrl.account.usable:.2f}；SoC={ctrl.account.capacity - ctrl.account.spent:.3f} "
          f"≥ reserve {ctrl.account.reserve:.2f}")
    print(f"  审计条数={len(ctrl.audit.records)}；审计链完整={ctrl.audit.verify()}；"
          f"痛点Top={ctrl.pain.top(2)}")
    cands = ctrl.mine_from_pain(top_k=1)
    if cands:
        cand = cands[0]
        print(f"  挖候选={cand.design} score={cand.score} energy_cost={cand.energy_cost} "
              f"fto_margin={cand.fto_margin}")
    claims = ctrl.distill_claims(build_claim_specs())
    n_live = sum(1 for c in claims if c.status != "rejected")
    print(f"  claim 提炼：存活 {n_live}/{len(claims)}，"
          f"verified={sum(1 for c in claims if c.status == 'verified')}；"
          f"审计条数={len(ctrl.audit.records)}；审计链完整={ctrl.audit.verify()}")
    print("=" * 74)


if __name__ == "__main__":
    demo()
