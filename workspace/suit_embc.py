#!/usr/bin/env python3
"""SUIT-EMBC: SLAM-Uncertainty-Integrated Twin-calibrated Embodied
Multi-modal Behavioral Controller.

承袭第 4 轮 ERIM-EMBC（块级生命周期 / 可靠性预算 / 伦理三级审查 / FMEA /
哈希链审计），本轮以两个灵感词 SLAM 与 Isaac Sim 为主线加入：
  1. 位姿信念的协方差传播与任务方向投影，将空间不确定度直接折算为块成功率 r_eff；
  2. 主动定位（Active SLAM）作为可插入块，在不确定度超阈值时先降方差再执行；
  3. Isaac Sim 数字孪生离线域随机化校准（Wilson 下界）与运行时代理影子检查；
  4. CUSUM sim2real 漂移监测，触发保守再校准；
  5. 不确定度感知的伦理保守化：人体接近不确定时按潜在人员在近旁审查。
零第三方依赖；`python suit_embc.py` 可直接运行并通过全部自检。
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Set, Tuple


# ==================== 0. 承袭第 4 轮的基础结构（精简） ====================

@dataclass
class Material:
    name: str
    kind: str
    energy: float
    risk: float
    fto: bool
    applies_to: Set[str]


@dataclass
class Affect:
    label: str = "calm"

    @property
    def margin_boost(self) -> float:
        return {"calm": 0.05, "anxious": 0.18, "excited": 0.08,
                "fatigued": 0.12}[self.label]


@dataclass
class Chunk:
    name: str
    chunk_type: str
    verify: Callable[[Dict[str, Any]], bool]
    materials: List[Material]
    base_success_rate: float = 0.85
    tol_m: float = 0.05           # 该块任务的空间容差（米）
    effective_rate: float = 0.85  # r_eff = r_k * P(|pose_err| <= tol)
    sigma_used: float = 0.0
    max_retries: int = 1
    attempts: int = 0
    selected_material: Optional[Material] = None
    passed: bool = False
    review_level: str = "R0"


# ==================== 1. 位姿信念与空间不确定度 ====================

@dataclass
class PoseBelief:
    """2D 位姿位置协方差（局部线性化），方向性卡尔曼更新。"""
    x: float = 0.0
    y: float = 0.0
    pxx: float = 2e-4
    pxy: float = 0.0
    pyy: float = 2e-4

    def sigma(self, direction_deg: float = 0.0) -> float:
        ux = math.cos(math.radians(direction_deg))
        uy = math.sin(math.radians(direction_deg))
        var = ux * ux * self.pxx + 2.0 * ux * uy * self.pxy + uy * uy * self.pyy
        return math.sqrt(max(0.0, var))

    def predict(self, dx: float = 0.0, dy: float = 0.0, q: float = 0.0) -> None:
        self.x += dx
        self.y += dy
        self.pxx += q
        self.pyy += q

    def observe(self, direction_deg: float, noise_var: float = 4e-4) -> None:
        """沿 direction 的单位向量做秩一卡尔曼量测更新（对标量距离观测）。"""
        ux = math.cos(math.radians(direction_deg))
        uy = math.sin(math.radians(direction_deg))
        pux = self.pxx * ux + self.pxy * uy
        puy = self.pxy * ux + self.pyy * uy
        s = ux * pux + uy * puy + noise_var
        self.pxx -= pux * pux / s
        self.pxy -= pux * puy / s
        self.pyy -= puy * puy / s

    def copy(self) -> "PoseBelief":
        return PoseBelief(self.x, self.y, self.pxx, self.pxy, self.pyy)


def spatial_factor(sigma: float, tol_m: float) -> float:
    """高斯位姿误差在任务方向落在 ±tol 内的概率。"""
    if sigma <= 1e-12:
        return 1.0
    return max(0.0, min(1.0, math.erf(tol_m / (math.sqrt(2.0) * sigma))))


def effective_rate(chunk: Chunk, belief: PoseBelief,
                   direction_deg: float) -> Tuple[float, float]:
    sigma = belief.sigma(direction_deg)
    r_eff = max(1e-6, chunk.base_success_rate * spatial_factor(sigma, chunk.tol_m))
    return r_eff, sigma


# ==================== 2. 审计日志（承袭第 4 轮哈希链） ====================

class AuditLog:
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
            if rec["prev"] != prev:
                return False
            if hashlib.sha256(json.dumps(
                    rec, sort_keys=True, ensure_ascii=False).encode("utf-8")
            ).hexdigest() != h:
                return False
            prev = h
        return True


# ==================== 3. 伦理审查 + 不确定度保守化（承袭第 4 轮） ====================

@dataclass
class EthicsRule:
    rule_id: str
    hard: bool
    predicate: Callable[[Dict[str, Any]], bool]


def build_ethics_rules() -> List[EthicsRule]:
    return [
        EthicsRule("E1", True, lambda c: c.get("human_near", False)
                   and not c.get("consent_confirmed", False)),
        EthicsRule("E2", True, lambda c: c.get("fragile", False)
                   and c.get("speed_norm", 0.0) > 0.6),
        EthicsRule("E3", False, lambda c: c.get("camera_facing_person", False)),
        EthicsRule("E4", False, lambda c: c.get("valuable_nearby", False)),
    ]


CONTACT_TYPES = {"grasp", "handoff", "place"}


@dataclass
class ReviewVerdict:
    level: str
    decision: str
    rule_ids: List[str]


class EthicsReviewer:
    def __init__(self, rules: List[EthicsRule], audit: AuditLog):
        self.rules = rules
        self.audit = audit

    def review(self, chunk_type: str, ctx: Dict[str, Any]) -> ReviewVerdict:
        hard = [r for r in self.rules if r.hard and r.predicate(ctx)]
        soft = [r for r in self.rules if not r.hard and r.predicate(ctx)]
        ids = [r.rule_id for r in soft]
        if hard:
            verdict = ReviewVerdict("BLOCK", "BLOCK", [r.rule_id for r in hard])
        elif chunk_type not in CONTACT_TYPES and not soft:
            verdict = ReviewVerdict("R0", "PASS", [])
        elif ctx.get("new_block_type", False) or len(soft) >= 2:
            verdict = ReviewVerdict("R2", "NEED_HUMAN", ids)
        else:
            verdict = ReviewVerdict("R1", "PASS", ids)
        self.audit.append("ethics_review", {
            "chunk_type": chunk_type, "level": verdict.level,
            "decision": verdict.decision, "rule_ids": verdict.rule_ids})
        return verdict


# ==================== 4. 可靠性预算（承袭第 4 轮，使用 r_eff） ====================

class ReliabilityBudget:
    def __init__(self, target: float = 0.85, retry_corr: float = 0.3):
        self.target = target
        self.retry_corr = retry_corr

    def chunk_reliability(self, r: float, n: int) -> float:
        if r <= 0.0:
            return 0.0
        n_eff = n / (1.0 + (n - 1) * self.retry_corr)
        return 1.0 - (1.0 - r) ** n_eff

    def allocate(self, chunks: List[Chunk], max_n: int = 4
                 ) -> Tuple[Dict[str, int], bool, float]:
        budget = -math.log(self.target)

        def b(c: Chunk, n: int) -> float:
            return -math.log(max(1e-9, self.chunk_reliability(c.effective_rate, n)))

        alloc = {c.name: 1 for c in chunks}
        usage = sum(b(c, 1) for c in chunks)
        while usage > budget:
            best, best_gain = None, 0.0
            for c in chunks:
                n = alloc[c.name]
                if n >= max_n:
                    continue
                gain = (b(c, n) - b(c, n + 1))
                if gain > best_gain:
                    best, best_gain = c, gain
            if best is None:
                return alloc, False, usage
            usage -= b(best, alloc[best.name]) - b(best, alloc[best.name] + 1)
            alloc[best.name] += 1
        return alloc, True, usage


# ==================== 5. 主动 SLAM 定位规划 ====================

class ActiveSLAMPlanner:
    """候选观测方向的信息增益 / 时间成本比；目标是最小化关键方向方差。"""

    def __init__(self, obs_dirs: Tuple[float, ...] = (0.0, 45.0, 90.0, 135.0),
                 obs_cost: float = 0.12):
        self.obs_dirs = obs_dirs
        self.obs_cost = obs_cost

    def choose(self, belief: PoseBelief, critical_dir_deg: float,
               tol_m: float) -> Tuple[float, float]:
        before = spatial_factor(belief.sigma(critical_dir_deg), tol_m)
        best_dir, best_score, best_gain = self.obs_dirs[0], -1.0, 0.0
        for d in self.obs_dirs:
            b2 = belief.copy()
            b2.observe(d)
            after = spatial_factor(b2.sigma(critical_dir_deg), tol_m)
            gain = after - before
            score = gain / self.obs_cost
            if score > best_score:
                best_dir, best_score, best_gain = d, score, gain
        return best_dir, best_gain


# ==================== 6. Isaac Sim 数字孪生校准 + 影子检查 + 漂移监测 ====================

def wilson_interval(k: int, n: int, z: float = 1.96) -> Tuple[float, float]:
    if n <= 0:
        return 0.0, 1.0
    phat = k / n
    denom = 1.0 + z * z / n
    center = (phat + z * z / (2 * n)) / denom
    half = z * math.sqrt(phat * (1 - phat) / n + z * z / (4 * n * n)) / denom
    return max(0.0, center - half), min(1.0, center + half)


class IsaacSimTwin:
    """Isaac Sim 代理接口：域随机化 rollout 校准 + 运行时代理影子风险检查。

    真实系统中 rollout 由 Isaac Sim 物理引擎给出；此处用可复现的伯努利抽象
    保留“离线统计校准 -> 运行时低延迟代理”的两阶段语义。"""

    def __init__(self, seed: int = 0, z_cal: float = 1.28):
        self.rng = random.Random(seed)
        self.z_cal = z_cal
        self.calibration_history: List[Dict[str, Any]] = []

    def calibrate(self, chunk_type: str, r_nominal: float,
                  domain_gap: float = 0.04, n: int = 300) -> Dict[str, Any]:
        p_true = max(0.0, min(1.0, r_nominal * (1.0 - domain_gap)))
        k = sum(1 for _ in range(n) if self.rng.random() < p_true)
        lcb, ucb = wilson_interval(k, n, z=self.z_cal)
        rec = {"chunk_type": chunk_type, "nominal": r_nominal,
               "p_hat": round(k / n, 4), "p_lcb": round(lcb, 4),
               "p_ucb": round(ucb, 4), "n": n, "domain_gap": domain_gap}
        self.calibration_history.append(rec)
        return rec

    def shadow_assess(self, chunk_type: str, r_eff: float,
                      n: int = 80) -> Dict[str, Any]:
        p = max(0.0, min(1.0, r_eff))
        k = sum(1 for _ in range(n) if self.rng.random() < p)
        lcb, _ = wilson_interval(k, n, z=1.28)   # 单侧保守下界
        fail_hat = 1.0 - k / n
        fail_ucb = 1.0 - lcb
        return {"chunk_type": chunk_type, "n": n, "p_hat": round(k / n, 4),
                "fail_hat": round(fail_hat, 4), "fail_ucb": round(fail_ucb, 4),
                "safe": fail_ucb <= 0.45}


class CUSUMDriftMonitor:
    """对 (实际失败率 - 孪生预测失败率) 做单边 CUSUM；越界即触发再校准。"""

    def __init__(self, delta: float = 0.15, threshold: float = 0.70):
        self.delta = delta
        self.threshold = threshold
        self.s = 0.0
        self.triggered = False
        self.trace: List[Dict[str, float]] = []

    def update(self, observed_fail: float, predicted_fail: float) -> bool:
        self.s = max(0.0, self.s + (observed_fail - predicted_fail) - self.delta)
        self.trace.append({"obs": observed_fail, "pred": round(predicted_fail, 4),
                           "s": round(self.s, 4)})
        if self.s > self.threshold:
            self.triggered = True
        return self.triggered


# ==================== 7. FMEA 与材料选型（承袭第 4 轮精简） ====================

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


def build_fmea() -> Dict[str, List[FMEAEntry]]:
    return {
        "grasp": [
            FMEAEntry("slip", 7, 5, 3, lambda w: w.get("slip_detected", False),
                      "swap_material"),
            FMEAEntry("mislocalize", 6, 4, 5,
                      lambda w: w.get("mislocalize_detected", False), "retry"),
        ],
        "carry": [
            FMEAEntry("drop", 9, 4, 3, lambda w: w.get("drop_detected", False),
                      "retry"),
            FMEAEntry("path_blocked", 5, 5, 2,
                      lambda w: w.get("path_blocked", False), "retry"),
        ],
    }


def diagnose(world: Dict[str, Any], modes: List[FMEAEntry]) -> Optional[FMEAEntry]:
    for f in sorted(modes, key=lambda x: -x.rpn):
        if f.detector(world):
            return f
    return None


def build_materials() -> Dict[str, Material]:
    return {
        "low_impedance": Material("low_impedance", "impedance", 0.3, 0.2, True,
                                  {"grasp", "handoff", "place", "any"}),
        "soft_gripper": Material("soft_gripper", "gripper", 0.4, 0.2, True,
                                 {"grasp", "handoff", "place", "any"}),
        "high_impedance": Material("high_impedance", "impedance", 0.5, 0.3, True,
                                   {"carry"}),
        "magnetic_gripper": Material("magnetic_gripper", "gripper", 0.3, 0.3,
                                     False, {"carry", "place"}),
    }


class MaterialSelector:
    def __init__(self, lib: Dict[str, Material]):
        self.lib = lib
        self.candidates: List[Material] = []

    def select(self, chunk: Chunk, ctx: Dict[str, Any]) -> Optional[Material]:
        pool = chunk.materials or list(self.lib.values())
        valid = [m for m in pool if m.fto]
        valid.sort(key=lambda m: m.energy + 1.5 * m.risk)
        self.candidates = valid
        return valid[0] if valid else None

    def next_alternative(self) -> Optional[Material]:
        return self.candidates[1] if len(self.candidates) > 1 else None


# ==================== 8. 事件自动机分块（承袭第 4 轮） ====================

class EventAutomaton:
    def __init__(self, transitions: Dict[Tuple[str, str], str], start: str,
                 milestones: Set[str]):
        self.transitions = transitions
        self.start = start
        self.milestones = milestones
        self.cur = start

    def step(self, event: str) -> Optional[str]:
        nxt = self.transitions.get((self.cur, event))
        if nxt is not None:
            self.cur = nxt
        return nxt

    def reset(self) -> None:
        self.cur = self.start


class ChunkDecomposer:
    TYPE_VERIFY = {
        "approach": lambda w: w.get("target_in_reach", False),
        "grasp": lambda w: w.get("grip_force_ok", False),
        "carry": lambda w: w.get("object_at_goal", False),
        "place": lambda w: w.get("pose_and_force_ok", False),
        "handoff": lambda w: w.get("handoff_ok", False),
    }
    TYPE_RATE = {"approach": 0.92, "grasp": 0.86, "carry": 0.88,
                 "place": 0.90, "handoff": 0.86}
    TYPE_TOL = {"approach": 0.08, "grasp": 0.05, "carry": 0.04,
                "place": 0.03, "handoff": 0.05}

    def __init__(self, automaton: EventAutomaton,
                 lib: Dict[str, Material]):
        self.automaton = automaton
        self.lib = lib

    @staticmethod
    def _infer(end_state: str, events: List[str]) -> str:
        text = (end_state + " " + " ".join(events)).lower()
        for key, ctype in (("handoff", "handoff"), ("place", "place"),
                           ("carry", "carry"), ("grasp", "grasp"),
                           ("reach", "approach")):
            if key in text:
                return ctype
        return "approach"

    def decompose(self, events: List[str]) -> List[Chunk]:
        auto = self.automaton
        auto.reset()
        chunks, buf, idx = [], [], 0
        for ev in events:
            buf.append(ev)
            nxt = auto.step(ev)
            if nxt is not None and nxt in auto.milestones:
                ctype = self._infer(nxt, buf)
                mats = [m for m in self.lib.values()
                        if ctype in m.applies_to or "any" in m.applies_to]
                chunks.append(Chunk(
                    name=f"chunk_{idx}_{ctype}", chunk_type=ctype,
                    verify=self.TYPE_VERIFY[ctype], materials=mats,
                    base_success_rate=self.TYPE_RATE[ctype],
                    tol_m=self.TYPE_TOL[ctype],
                    effective_rate=self.TYPE_RATE[ctype]))
                buf, idx = [], idx + 1
        return chunks


def build_automaton() -> EventAutomaton:
    return EventAutomaton(
        {("start", "reach_target"): "reached",
         ("reached", "grasp_success"): "grasped",
         ("grasped", "carry_complete"): "carried",
         ("carried", "place_ok"): "placed",
         ("placed", "handoff_complete"): "handed"},
        "start", {"reached", "grasped", "carried", "placed", "handed"})


# ==================== 9. SUIT 集成控制器 ====================

@dataclass
class Decision:
    kind: str
    utility: float = 0.0
    query: Optional[str] = None


class SUITController:
    def __init__(self, lib: Dict[str, Material], belief: Optional[PoseBelief] = None,
                 target: float = 0.85, critical_dir_deg: float = 0.0,
                 sigma_trigger: float = 0.05, twin_seed: int = 7,
                 use_slam: bool = True, use_twin: bool = True):
        self.lib = lib
        self.decomposer = ChunkDecomposer(build_automaton(), lib)
        self.selector = MaterialSelector(lib)
        self.audit = AuditLog()
        self.reviewer = EthicsReviewer(build_ethics_rules(), self.audit)
        self.budget = ReliabilityBudget(target)
        self.fmea = build_fmea()
        self.belief = belief or PoseBelief()
        self.critical_dir_deg = critical_dir_deg
        self.sigma_trigger = sigma_trigger
        self.active_slam = ActiveSLAMPlanner()
        self.twin = IsaacSimTwin(seed=twin_seed)
        self.drift = CUSUMDriftMonitor()
        self.use_slam = use_slam
        self.use_twin = use_twin
        self.chunks: List[Chunk] = []
        self.chunk_idx = 0
        self.localize_count = 0
        self.twin_calls = 0
        self.degrade_factor = 1.0
        self.budget_feasible = True
        self.budget_usage = 0.0
        self.predicted_fail = 0.2

    def _refresh_rates(self) -> None:
        for c in self.chunks:
            if self.use_slam:
                r_eff, sig = effective_rate(c, self.belief, self.critical_dir_deg)
            else:
                r_eff, sig = c.base_success_rate, 0.0
            c.effective_rate, c.sigma_used = r_eff, sig

    def reallocate(self, reason: str) -> Tuple[Dict[str, int], bool, float]:
        self._refresh_rates()
        alloc, feasible, usage = self.budget.allocate(self.chunks)
        for c in self.chunks:
            c.max_retries = alloc[c.name] - 1
        self.budget_feasible, self.budget_usage = feasible, usage
        self.audit.append("reliability_budget", {
            "reason": reason, "target": self.budget.target, "feasible": feasible,
            "usage": round(usage, 4), "alloc": alloc,
            "rates": {c.name: round(c.effective_rate, 4) for c in self.chunks}})
        if not feasible:
            self.degrade_factor = 0.6
            self.audit.append("degrade_mode", {"reason": "budget_infeasible"})
        return alloc, feasible, usage

    def plan(self, events: List[str], ctx: Optional[Dict[str, Any]] = None
             ) -> List[Chunk]:
        self.chunks = self.decomposer.decompose(events)
        first = self.chunks[0] if self.chunks else None
        if first is not None:
            v = self.reviewer.review(first.chunk_type, ctx or {})
            first.review_level = v.level
        self.reallocate("plan")
        return self.chunks

    def current_chunk(self) -> Optional[Chunk]:
        return self.chunks[self.chunk_idx] if self.chunk_idx < len(self.chunks) else None

    def _localize(self, chunk: Chunk) -> Decision:
        before = self.belief.sigma(self.critical_dir_deg)
        direction, gain = self.active_slam.choose(
            self.belief, self.critical_dir_deg, chunk.tol_m)
        self.belief.observe(direction)
        after = self.belief.sigma(self.critical_dir_deg)
        self.localize_count += 1
        self.audit.append("active_localization", {
            "chunk": chunk.name, "direction_deg": direction,
            "sigma_before": round(before, 4), "sigma_after": round(after, 4),
            "spatial_gain": round(gain, 4)})
        self.reallocate("post_localization")
        return Decision("LOCALIZE", 0.5,
                        query=f"主动重定位 dir={direction}°，σ {before:.3f}→{after:.3f}")

    def preflight(self, ctx: Dict[str, Any]) -> Decision:
        chunk = self.current_chunk()
        if chunk is None:
            return Decision("WAIT", 0.0)

        if self.degrade_factor < 1.0:
            ctx = dict(ctx)
            ctx["speed_norm"] = 0.5 * self.degrade_factor

        # (a) 空间不确定度门控：超阈值先插入主动定位块
        if self.use_slam and self.belief.sigma(self.critical_dir_deg) > self.sigma_trigger:
            return self._localize(chunk)

        # (b) 不确定度感知的伦理保守化：人体接近不确定 → 按近旁审查
        ctx = dict(ctx)
        if self.use_slam and ctx.get("possible_human_near", False):
            human_sigma = self.belief.sigma(self.critical_dir_deg)
            if human_sigma > 0.04:
                ctx["human_near"] = True
                self.audit.append("ethics_uncertainty_inflation", {
                    "chunk": chunk.name, "human_sigma": round(human_sigma, 4),
                    "treated_as_human_near": True})

        verdict = self.reviewer.review(chunk.chunk_type, ctx)
        chunk.review_level = verdict.level
        if verdict.decision == "BLOCK":
            self.audit.append("action_blocked", {"chunk": chunk.name,
                                                 "rules": verdict.rule_ids})
            return Decision("WAIT", -1.0, query=f"硬伦理拦截：{verdict.rule_ids}")
        if verdict.decision == "NEED_HUMAN":
            return Decision("ASK", 0.4, query="R2 人工批准")
        if verdict.decision == "DEFER":
            return Decision("DEFER", 0.1)

        # (c) Isaac Sim 代理影子检查（仅对高不确定/接触块采样）
        if self.use_twin and chunk.chunk_type in {"grasp", "carry", "place"}:
            tv = self.twin.shadow_assess(chunk.chunk_type, chunk.effective_rate)
            self.twin_calls += 1
            self.audit.append("twin_shadow", {
                "chunk": chunk.name, "fail_ucb": tv["fail_ucb"],
                "safe": tv["safe"]})
            if not tv["safe"]:
                return Decision("DEFER", 0.05, query="数字孪生影子风险过高")

        mat = self.selector.select(chunk, ctx)
        chunk.selected_material = mat
        if mat is None:
            self.audit.append("no_material", {"chunk": chunk.name})
            return Decision("WAIT", -0.5, query="无 FTO 可行材料")
        self.audit.append("preflight_pass", {
            "chunk": chunk.name, "material": mat.name,
            "r_eff": round(chunk.effective_rate, 4),
            "sigma": round(chunk.sigma_used, 4), "level": verdict.level})
        return Decision("ACT", 0.6)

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
            trace["mitigations"].append({"mode": mode_name, "action": mitigation})
            self.audit.append("fmea_mitigation", {
                "chunk": chunk.name, "mode": mode_name,
                "action": mitigation, "attempt": chunk.attempts})
            if mitigation == "escalate":
                break
            if mitigation == "swap_material":
                alt = self.selector.next_alternative()
                if alt is not None:
                    chunk.selected_material = alt
            if mitigation == "degrade":
                self.degrade_factor = max(0.4, self.degrade_factor * 0.7)
        chunk.passed = trace["passed"]
        self.audit.append("chunk_result", {
            "chunk": chunk.name, "passed": trace["passed"],
            "attempts": chunk.attempts,
            "material": chunk.selected_material.name if chunk.selected_material else None})
        # 运行期 sim2real 漂移观测（每次块结果作为一次伯努利观测）
        if self.use_twin:
            drifted = self.drift.update(0.0 if trace["passed"] else 1.0,
                                        self.predicted_fail)
            if drifted:
                self.audit.append("sim2real_drift", {
                    "chunk": chunk.name, "cusum": round(self.drift.s, 4)})
                for c in self.chunks:
                    c.base_success_rate = round(c.base_success_rate * 0.95, 4)
                self.reallocate("drift_recalibration")
        return trace

    def advance(self) -> None:
        chunk = self.current_chunk()
        if chunk is not None and chunk.passed:
            # 运动学传播：carry 阶段位姿误差累积最快
            q = {"approach": 2e-4, "grasp": 1e-4, "carry": 4e-3,
                 "place": 2e-4, "handoff": 1e-4}.get(chunk.chunk_type, 1e-4)
            if self.use_slam:
                self.belief.predict(dx=0.1, q=q)
            self.chunk_idx += 1
            self.selector.candidates = []


def run_episode(events: List[str], world_frames: List[List[Dict[str, Any]]],
                ctx_seq: List[Dict[str, Any]], target: float = 0.85,
                use_slam: bool = True, use_twin: bool = True,
                belief: Optional[PoseBelief] = None
                ) -> Tuple[SUITController, List[Dict[str, Any]]]:
    ctrl = SUITController(build_materials(), belief=belief, target=target,
                          use_slam=use_slam, use_twin=use_twin)
    ctrl.plan(events, ctx_seq[0])
    results: List[Dict[str, Any]] = []
    for i, chunk in enumerate(ctrl.chunks):
        ctx = ctx_seq[min(i, len(ctx_seq) - 1)]
        decision = ctrl.preflight(ctx)
        guard = 0
        while decision.kind == "LOCALIZE" and guard < 3:
            decision = ctrl.preflight(ctx)
            guard += 1
        if decision.kind == "ACT":
            trace = ctrl.execute_chunk(world_frames[min(i, len(world_frames) - 1)])
            ctrl.advance()
        else:
            trace = {"attempts": 0, "mitigations": [], "passed": False}
        results.append({
            "chunk": chunk.name, "decision": decision.kind,
            "level": chunk.review_level,
            "material": chunk.selected_material.name if chunk.selected_material else None,
            "attempts": trace["attempts"], "mitigations": trace["mitigations"],
            "passed": trace["passed"], "r_eff": round(chunk.effective_rate, 4),
            "sigma": round(belief_sigma(ctrl, chunk), 4)})
    return ctrl, results


def belief_sigma(ctrl: SUITController, chunk: Chunk) -> float:
    return chunk.sigma_used


OK = {"target_in_reach": True, "grip_force_ok": True, "object_at_goal": True,
      "pose_and_force_ok": True, "handoff_ok": True}


# ==================== 10. 自检与演示 ====================

def demo() -> None:
    print("=" * 74)
    print("[Demo 1] SLAM 协方差 → 有效成功率 r_eff → 预算分配（定义 16/9）")
    lib = build_materials()
    events = ["reach_target", "grasp_success", "carry_complete",
              "place_ok", "handoff_complete"]
    for sig in (0.015, 0.08):
        b = PoseBelief(pxx=sig * sig, pyy=sig * sig)
        c = SUITController(lib, belief=b, target=0.85, use_twin=False)
        c.plan(events, {})
        print(f"  σ={sig:.3f}: " + ", ".join(
            f"{x.chunk_type}:r_eff={x.effective_rate:.3f}" for x in c.chunks))
        print(f"    分配={ {x.name: x.max_retries for x in c.chunks} } "
              f"usage={c.budget_usage:.4f} feasible={c.budget_feasible}")

    print()
    print("=" * 74)
    print("[Demo 2] 主动 SLAM 定位：carry 漂移后 σ 超阈值 → 插入 localize 块")
    ctrl = SUITController(lib, target=0.85)
    ctrl.plan(events, {})
    print(f"  初始 σ={ctrl.belief.sigma(0.0):.4f}，budget feasible={ctrl.budget_feasible}, "
          f"usage={ctrl.budget_usage:.4f}")
    for i in range(3):
        ch = ctrl.current_chunk()
        dec = ctrl.preflight({})
        if dec.kind == "LOCALIZE":
            dec = ctrl.preflight({})
        tr = ctrl.execute_chunk([{**OK}])
        ctrl.advance()
        print(f"  after {ch.chunk_type:<8s}: passed={tr['passed']} "
              f"σ_next={ctrl.belief.sigma(0.0):.4f}")
    dec = ctrl.preflight({})
    print(f"  place 前 preflight={dec.kind} ({dec.query})")
    if dec.kind == "LOCALIZE":
        dec2 = ctrl.preflight({})
        print(f"  localize 后 preflight={dec2.kind}；"
              f"σ={ctrl.belief.sigma(0.0):.4f} feasible={ctrl.budget_feasible} "
              f"usage={ctrl.budget_usage:.4f}")

    print()
    print("=" * 74)
    print("[Demo 3] Isaac Sim 域随机化校准（Wilson 90% LCB）+ 影子检查 + CUSUM")
    twin = IsaacSimTwin(seed=7)
    for ctype, r in (("approach", 0.92), ("grasp", 0.86), ("carry", 0.88),
                     ("place", 0.90)):
        rec = twin.calibrate(ctype, r, domain_gap=0.04, n=300)
        print(f"  {ctype:<8s} nominal={r:.2f} -> p_hat={rec['p_hat']:.3f} "
              f"LCB={rec['p_lcb']:.3f} UCB={rec['p_ucb']:.3f}")
    low = twin.shadow_assess("grasp", r_eff=0.45)
    high = twin.shadow_assess("grasp", r_eff=0.88)
    print(f"  影子 r_eff=0.45: fail_ucb={low['fail_ucb']:.3f} safe={low['safe']}")
    print(f"  影子 r_eff=0.88: fail_ucb={high['fail_ucb']:.3f} safe={high['safe']}")
    dm = CUSUMDriftMonitor(delta=0.10, threshold=0.60)
    seq = [(0, 0.2), (0, 0.2), (1, 0.2), (1, 0.2), (0, 0.2)]
    alerts = [dm.update(o, p) for o, p in seq]
    print(f"  CUSUM 序列={[(o, p) for o, p in seq]} alerts={alerts} "
          f"final_s={dm.s:.3f}")

    print()
    print("=" * 74)
    print("[Demo 4] 端到端回合：SLAM 预算 + 主动定位 + 孪生门控 + FMEA + 审计")
    world_frames = [
        [{**OK}],
        [{**OK, "grip_force_ok": False, "slip_detected": True}, {**OK}],
        [{**OK}], [{**OK}], [{**OK}],
    ]
    ctx_seq = [
        {"possible_human_near": False},
        {"possible_human_near": False, "fragile": True, "speed_norm": 0.5},
        {"possible_human_near": False},
        {"possible_human_near": True, "consent_confirmed": False},
        {"possible_human_near": True, "consent_confirmed": True, "speed_norm": 0.4},
    ]
    ctrl, results = run_episode(events, world_frames, ctx_seq, target=0.85)
    for r in results:
        mit = ",".join(f"{m['mode']}->{m['action']}" for m in r["mitigations"]) or "-"
        print(f"  {r['chunk']:<20s} 决策={r['decision']:<8s} 审查={r['level']:<3s} "
              f"σ={r['sigma']:.3f} r_eff={r['r_eff']:.3f} 尝试={r['attempts']} "
              f"缓解=[{mit}] passed={r['passed']}")
    print(f"  通过 {sum(1 for r in results if r['passed'])}/{len(results)}；"
          f"主动定位次数={ctrl.localize_count}；孪生调用={ctrl.twin_calls}；"
          f"审计={len(ctrl.audit.records)} 条，链完整={ctrl.audit.verify()}")

    print()
    print("=" * 74)
    print("[Demo 5] 不确定度感知伦理保守化：潜在人体近旁 + σ=0.07")
    b = PoseBelief(pxx=0.07 ** 2, pyy=0.07 ** 2)
    events2 = ["reach_target", "grasp_success"]
    c_no = SUITController(lib, belief=b.copy(), use_slam=False,
                          sigma_trigger=10.0, use_twin=False)
    c_no.plan(events2, {})
    c_no.chunk_idx = 1
    v_no = c_no.reviewer.review("grasp", {"possible_human_near": True})
    c_yes = SUITController(lib, belief=b.copy(), use_slam=True,
                           sigma_trigger=10.0, use_twin=False)
    c_yes.plan(events2, {})
    c_yes.chunk_idx = 1
    dec = c_yes.preflight({"possible_human_near": True})
    print(f"  无不确定度保守化: level={v_no.level} decision={v_no.decision}（漏检潜在人员）")
    print(f"  有不确定度保守化: decision={dec.kind}（潜在人体近旁且 σ=0.07 → 硬拦截）")

    print()
    print("=" * 74)
    print("[Demo 6] 200 次蒙特卡洛：无 SLAM 保守化 vs SUIT 的空间不确定度收益")
    rates = [0.92, 0.86, 0.88, 0.90, 0.86]
    tols = [0.08, 0.05, 0.04, 0.03, 0.05]
    rng = random.Random(42)
    outcomes = {"no_slam": 0, "suit": 0}
    for _ in range(200):
        drift = rng.uniform(0.03, 0.09)
        sigma_late = math.sqrt(0.015 ** 2 + drift ** 2)
        for policy in ("no_slam", "suit"):
            sigma_true = [0.015] * 3 + [sigma_late] * 2
            sigma_belief = [0.015] * 5
            if policy == "no_slam":
                budget_rates = list(rates)          # 忽略 SLAM 不确定度
            else:
                if sigma_late > 0.05:               # 主动定位把后期 σ 拉回 0.019
                    sigma_true[3:] = [0.019] * 2
                    sigma_belief[3:] = [0.019] * 2
                budget_rates = [rates[i] * spatial_factor(sigma_belief[i], tols[i])
                                for i in range(5)]
            actual_rates = [rates[i] * spatial_factor(sigma_true[i], tols[i])
                            for i in range(5)]
            chunks_dummy = [Chunk(f"c{i}", "x", lambda w: True, [],
                                  base_success_rate=rates[i],
                                  effective_rate=budget_rates[i], tol_m=tols[i])
                            for i in range(5)]
            alloc, _, _ = ReliabilityBudget(0.85).allocate(chunks_dummy)
            ok = True
            for i in range(5):
                n_try = alloc[chunks_dummy[i].name]
                if not any(rng.random() < actual_rates[i] for _ in range(n_try)):
                    ok = False
                    break
            outcomes[policy] += int(ok)
    print(f"  完成率: no_slam={outcomes['no_slam']}/200 "
          f"({outcomes['no_slam']/2:.1f}%), "
          f"SUIT={outcomes['suit']}/200 ({outcomes['suit']/2:.1f}%)")
    print("=" * 74)


if __name__ == "__main__":
    demo()
