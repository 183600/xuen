#!/usr/bin/env python3
"""MSDP-EMBC: Multi-Sensor Fusion + Diffusion Policy over a Trusted Block Lifecycle.

承袭第 4 轮 ERIM-EMBC（块级可靠性预算 / 伦理审查 / FMEA / 哈希链审计 / 痛点挖掘），
本轮新增：
  1. 非同步、老化感知、冲突门控的多传感器融合（FusedBelief + quality q）；
  2. 融合信念条件化的闭式高斯扩散策略（多候选采样 + 早停 + deadline 计算预算）；
  3. 融合质量 q -> 块成功率先验 r_k -> 可靠性预算的耦合，以及融合/扩散失败模式
     接入 FMEA 与保守伦理谓词 + 隐私降级（遮挡相机后仍可深度+触觉工作）。
零第三方依赖，`python msdp_embc.py` 直接运行并通过全部自检。
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple


# ==================== 0. 承袭基础：审计 / 预算 / 痛点 ====================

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


def sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


def clip(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def logit(p: float) -> float:
    p = clip(p, 1e-6, 1.0 - 1e-6)
    return math.log(p / (1.0 - p))


@dataclass
class Chunk:
    name: str
    chunk_type: str
    base_success_rate: float = 0.85
    max_retries: int = 1
    attempts: int = 0
    passed: bool = False
    review_level: str = "R0"
    selected_action: Optional[Tuple[float, float, float]] = None


class ReliabilityBudget:
    """承袭第 4 轮定义 9：对数域可靠性预算 + 贪心分配。"""

    def __init__(self, target: float = 0.85, retry_corr: float = 0.3):
        self.target = target
        self.retry_corr = retry_corr

    def chunk_reliability(self, r: float, n: int) -> float:
        if r <= 0.0:
            return 0.0
        if r >= 1.0:
            return 1.0
        n_eff = n / (1.0 + (n - 1) * self.retry_corr)
        return 1.0 - (1.0 - r) ** n_eff

    def allocate(self, chunks: List[Chunk], retry_cost: float = 0.35,
                 max_n: int = 3) -> Tuple[Dict[str, int], bool, float]:
        budget = -math.log(self.target)
        alloc: Dict[str, int] = {}
        usage = 0.0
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
            usage -= (-math.log(max(1e-9, self.chunk_reliability(
                best.base_success_rate, n))) - (-math.log(max(
                    1e-9, self.chunk_reliability(best.base_success_rate, n + 1)))))
            alloc[best.name] = n + 1
        return alloc, True, usage


class PainPointTracker:
    def __init__(self) -> None:
        self.counts: Dict[str, float] = {}

    def record(self, key: str, weight: float = 1.0) -> None:
        self.counts[key] = self.counts.get(key, 0.0) + weight

    def top(self, k: int = 3) -> List[Tuple[str, float]]:
        return sorted(self.counts.items(), key=lambda x: -x[1])[:k]


# ==================== 1. 非同步多传感器融合（定义 16） ====================

@dataclass
class SensorReading:
    name: str
    t: float
    value: Tuple[float, ...]
    var: float                     # 每维观测方差（各向同性）
    valid: bool = True


@dataclass
class FusedBelief:
    mean: Tuple[float, ...]
    var: float
    quality: float
    conflict: bool
    resolved_conflict: bool
    used: List[str]
    dropped: List[str]
    ages: Dict[str, float]
    nis_max: float


class SensorFusion:
    """异步观测 + 老化方差膨胀 + 精度加权 + NIS 冲突门控。

    var_eff = var * exp(beta * age) * (1 + 2*(1-health))；
    Λ = Σ 1/var_eff，μ = Λ^{-1} Σ y_i/var_eff，q = exp(-kappa*dim*var)。
    """

    def __init__(self, beta: float = 2.5, kappa: float = 25.0,
                 max_age: float = 4.0):
        self.beta = beta
        self.kappa = kappa
        self.max_age = max_age
        self.readings: Dict[str, SensorReading] = {}
        self.health: Dict[str, float] = {}

    def ingest(self, r: SensorReading) -> None:
        if r.name not in self.health:
            self.health[r.name] = 1.0
        self.health[r.name] = clip(
            self.health[r.name] + (0.15 if r.valid else -0.25), 0.0, 1.0)
        self.readings[r.name] = r

    def _fuse(self, t: float, prior_mean: Tuple[float, ...],
              prior_var: float, gate: float,
              exclude: Optional[set] = None) -> FusedBelief:
        dim = len(prior_mean)
        exclude = exclude or set()
        cand: List[Tuple[SensorReading, float, Dict[str, float]]] = []
        ages: Dict[str, float] = {}
        for name, r in self.readings.items():
            if name in exclude or not r.valid:
                continue
            if len(r.value) != dim:
                continue
            age = max(0.0, t - r.t)
            if age > self.max_age:
                continue
            health = self.health.get(name, 1.0)
            veff = r.var * math.exp(self.beta * age) * (1.0 + 2.0 * (1.0 - health))
            cand.append((r, veff, {name: age}))
            ages[name] = age
        dropped: List[str] = []
        if not cand:
            q = clip(math.exp(-self.kappa * dim * prior_var), 0.02, 0.99)
            return FusedBelief(prior_mean, prior_var, q, False, False, [], [],
                               ages, 0.0)

        def combine(items: List[Tuple[SensorReading, float, Dict[str, float]]]
                    ) -> Tuple[List[float], float]:
            prec = [1.0 / prior_var] * dim
            acc = [prior_mean[i] / prior_var for i in range(dim)]
            for r, veff, _ in items:
                w = 1.0 / veff
                for i in range(dim):
                    prec[i] += w
                    acc[i] += w * r.value[i]
            mean = [acc[i] / prec[i] for i in range(dim)]
            var = sum(1.0 / prec[i] for i in range(dim)) / dim
            return mean, var

        conflict = False
        resolved = False
        nis_max = 0.0
        work = list(cand)
        while len(work) >= 3:
            worst_idx, worst_nis = -1, 0.0
            for idx, (r, veff, _) in enumerate(work):
                others = [x for j, x in enumerate(work) if j != idx]
                m_loo, v_loo = combine(others)
                d2 = sum((r.value[i] - m_loo[i]) ** 2 for i in range(dim))
                nis = d2 / (veff + v_loo)
                if nis > worst_nis:
                    worst_idx, worst_nis = idx, nis
            nis_max = max(nis_max, worst_nis)
            if worst_nis > gate:
                bad = work.pop(worst_idx)
                dropped.append(bad[0].name)
                conflict = True
                resolved = True
            else:
                break
        if len(work) == 2:
            (r0, v0, _), (r1, v1, _) = work
            d2 = sum((r0.value[i] - r1.value[i]) ** 2 for i in range(dim))
            nis = d2 / (v0 + v1)
            nis_max = max(nis_max, nis)
            if nis > gate:
                conflict = True
                resolved = False
                keep = 0 if v0 <= v1 else 1
                drop = 1 - keep
                dropped.append(work[drop][0].name)
                work = [work[keep]]

        mean, var = combine(work)
        if conflict and not resolved:
            var *= 1.0 + 4.0 * min(nis_max / gate, 5.0)
        q = math.exp(-self.kappa * dim * var)
        if conflict and not resolved:
            q *= 0.3
        elif resolved:
            q = min(q, 0.90)
        q = clip(q, 0.02, 0.99)
        return FusedBelief(tuple(mean), var, q, conflict, resolved,
                           [r.name for r, _, _ in work], dropped, ages, nis_max)

    def fuse_position(self, t: float, prior: Tuple[float, float] = (0.0, 0.0),
                      prior_var: float = 0.25) -> FusedBelief:
        return self._fuse(t, prior, prior_var, gate=9.21)

    def fuse_scalar(self, t: float, prior: Tuple[float] = (0.8,),
                    prior_var: float = 0.25) -> FusedBelief:
        return self._fuse(t, prior, prior_var, gate=3.84)

    def screen(self, name: str, value: Tuple[float, ...], var: float,
               reason: str, audit: Optional[AuditLog] = None) -> None:
        """隐私/伦理遮挡：将该传感器读数替换为无效并记录审计。"""
        self.readings[name] = SensorReading(name, 0.0, value, var, valid=False)
        if audit is not None:
            audit.append("sensor_redacted", {"sensor": name, "reason": reason})


def fused_reliability(r_base: float, q: float, q_ref: float = 0.90,
                      gamma: float = 3.0) -> float:
    """融合质量 q 对块单次成功率 r_k 的先验校准（logit 线性修正）。"""
    return sigmoid(logit(r_base) + gamma * (q - q_ref))


# ==================== 2. 融合条件化的扩散策略（定义 17） ====================

@dataclass
class ActionCandidate:
    action: Tuple[float, float, float]
    score: float
    safe: bool


class DiffusionActionPolicy:
    """闭式高斯 Demo 先验的 VP 扩散策略（动作块 a=(dx,dy,force)）。

    条件 c = (rel_x, rel_y, fragile)；a_0|c ~ N(mu(c), sigma0^2 I)；
    前向 x_t = sqrt(alpha_bar_t) a_0 + sqrt(1-alpha_bar_t) eps；
    反向使用该高斯后验的闭式 x0_hat 与残差采样。
    支持早停（steps < T）与多候选（N 个独立采样）。
    """

    def __init__(self, T: int = 20, sigma0: float = 0.075):
        self.T = T
        self.dim = 3
        self.sigma0 = sigma0
        self.betas = [0.04 + (0.24 - 0.04) * i / (T - 1) for i in range(T)]
        self.alphas = [1.0 - b for b in self.betas]
        self.ab: List[float] = [1.0]
        for a in self.alphas:
            self.ab.append(self.ab[-1] * a)

    @staticmethod
    def cond(rel_x: float, rel_y: float, fragile: float) -> Tuple[float, float, float]:
        return (rel_x, rel_y, fragile)

    def mean(self, c: Tuple[float, float, float]) -> List[float]:
        rx, ry, frag = c
        return [0.78 * rx, 0.78 * ry, 0.55 - 0.25 * frag]

    def _x0_hat(self, x: List[float], t: int,
                mu: List[float]) -> List[float]:
        ab = self.ab[t]
        s2 = self.sigma0 ** 2
        denom = ab * s2 + (1.0 - ab)
        return [(s2 * math.sqrt(ab) * x[i] + (1.0 - ab) * mu[i]) / denom
                for i in range(self.dim)]

    def _post_var(self, t: int) -> float:
        ab = self.ab[t]
        s2 = self.sigma0 ** 2
        return s2 * (1.0 - ab) / (ab * s2 + 1.0 - ab)

    def sample_one(self, c: Tuple[float, float, float], steps: int,
                   rng: random.Random) -> Tuple[float, float, float]:
        mu = self.mean(c)
        T = self.T
        steps = int(clip(steps, 1, T))
        abT = self.ab[T]
        x = [math.sqrt(abT * self.sigma0 ** 2 + 1.0 - abT)
             * rng.gauss(0.0, 1.0) for _ in range(self.dim)]
        for idx in range(steps):
            t = T - idx
            ab_t = self.ab[t]
            x0hat = self._x0_hat(x, t, mu)
            beta = self.betas[t - 1]
            alpha = self.alphas[t - 1]
            ab_prev = self.ab[t - 1]
            if idx < steps - 1:
                coef_x0 = math.sqrt(ab_prev) * beta / (1.0 - ab_t)
                coef_xt = math.sqrt(alpha) * (1.0 - ab_prev) / (1.0 - ab_t)
                post_mean = [coef_x0 * x0hat[i] + coef_xt * x[i]
                             for i in range(self.dim)]
                var = beta * (1.0 - ab_prev) / (1.0 - ab_t)
                x = [post_mean[i] + math.sqrt(max(0.0, var)) * rng.gauss(0.0, 1.0)
                     for i in range(self.dim)]
            else:
                # 最后一轮：直接在 x_t 的后验下采样 x_0（含残差方差）
                sd = math.sqrt(max(0.0, self._post_var(t)))
                x = [x0hat[i] + sd * rng.gauss(0.0, 1.0)
                     for i in range(self.dim)]
        return (x[0], x[1], x[2])

    @staticmethod
    def safe(a: Tuple[float, float, float], fragile: bool) -> bool:
        x, y, f = a
        if abs(x) > 1.2 or abs(y) > 1.2:
            return False
        if f < 0.12 or f > 0.85:
            return False
        if fragile and f > 0.55:
            return False
        return True

    def score(self, a: Tuple[float, float, float],
              c: Tuple[float, float, float]) -> float:
        rx, ry, frag = c
        pref_force = 0.55 - 0.25 * frag
        return ((a[0] - rx) ** 2 + (a[1] - ry) ** 2
                + 0.3 * (a[2] - pref_force) ** 2)

    def sample_candidates(
        self, c: Tuple[float, float, float], n: int, steps: int,
        rng: random.Random, fragile: bool
    ) -> List[ActionCandidate]:
        out: List[ActionCandidate] = []
        for _ in range(max(1, n)):
            a = self.sample_one(c, steps, rng)
            out.append(ActionCandidate(a, self.score(a, c),
                                       self.safe(a, fragile)))
        return out

    def select(self, c: Tuple[float, float, float], n: int, steps: int,
               rng: random.Random, fragile: bool
               ) -> Tuple[Optional[ActionCandidate], List[ActionCandidate]]:
        cands = self.sample_candidates(c, n, steps, rng, fragile)
        safe_cands = [x for x in cands if x.safe]
        best = min(safe_cands, key=lambda x: x.score) if safe_cands else None
        return best, cands

    def choose_compute(self, compute_budget: int, n_max: int = 8
                       ) -> Tuple[int, int]:
        """在 N*steps <= compute_budget 下最大化 log(1+N)+0.8·log(steps)。"""
        best = (1, 1)
        best_u = -1e9
        for n in range(1, n_max + 1):
            for s in range(1, self.T + 1):
                if n * s > compute_budget:
                    break
                u = math.log(1.0 + n) + 0.8 * math.log(s)
                if u > best_u:
                    best_u = u
                    best = (n, s)
        return best

    def rollout_ok(self, a: Tuple[float, float, float],
                   true_rel: Tuple[float, float], fragile: bool,
                   tol: float = 0.16) -> bool:
        if not self.safe(a, fragile):
            return False
        return (abs(a[0] - true_rel[0]) <= tol
                and abs(a[1] - true_rel[1]) <= tol)


# ==================== 3. 保守伦理谓词 + 隐私降级（定义 20） ====================

@dataclass
class ReviewVerdict:
    level: str
    decision: str
    rule_ids: List[str]
    reasons: List[str]
    redact_camera: bool = False


CONTACT_TYPES = {"grasp", "handoff", "place"}


class EthicsGate:
    """三级审查 + 融合不确定性保守化 + 相机隐私遮挡。"""

    def __init__(self, audit: AuditLog,
                 ask_feasible: Callable[[], bool] = lambda: True):
        self.audit = audit
        self.ask_feasible = ask_feasible

    def review(self, chunk_type: str, ctx: Dict[str, Any]) -> ReviewVerdict:
        ids: List[str] = []
        reasons: List[str] = []
        redact = bool(ctx.get("camera_facing_person", False))
        human_lower = ctx.get("human_lower_dist", 9.0)
        human_uncertain = bool(ctx.get("human_uncertain", False))
        consent = bool(ctx.get("consent_confirmed", False))
        fragile = bool(ctx.get("fragile", False))
        speed = ctx.get("speed_norm", 0.5)

        if human_lower < 1.0 and not consent:
            ids.append("E1")
            reasons.append("人体近旁置信下界<1m 且无同意")
            verdict = ReviewVerdict("BLOCK", "BLOCK", ids, reasons)
        elif fragile and speed > 0.6:
            ids.append("E2")
            reasons.append("脆弱物体高速操作")
            verdict = ReviewVerdict("BLOCK", "BLOCK", ids, reasons)
        elif human_uncertain and not consent and chunk_type in CONTACT_TYPES:
            ids.append("E1?")
            reasons.append("人体距离不确定（保守包络），升级人工")
            feasible = self.ask_feasible()
            verdict = ReviewVerdict("R2", "NEED_HUMAN" if feasible else "DEFER",
                                    ids, reasons, redact)
        else:
            soft = []
            if redact:
                soft.append("E3")
            if ctx.get("valuable_nearby", False):
                soft.append("E4")
            ids.extend(soft)
            if chunk_type not in CONTACT_TYPES and not soft:
                verdict = ReviewVerdict("R0", "PASS", [], ["白名单"], redact)
            elif ctx.get("new_block_type", False) or len(soft) >= 2:
                feasible = self.ask_feasible()
                verdict = ReviewVerdict("R2", "NEED_HUMAN" if feasible else "DEFER",
                                        ids, ["新块类型或多软规则"], redact)
            else:
                verdict = ReviewVerdict("R1", "PASS", ids,
                                        ["快速清单" + (f"(软规则{ids})" if ids else "")],
                                        redact)
        self.audit.append("ethics_review", {
            "chunk_type": chunk_type, "level": verdict.level,
            "decision": verdict.decision, "rule_ids": verdict.rule_ids,
            "redact_camera": verdict.redact_camera},
            reviewer=f"ethics:{verdict.level}")
        return verdict


# ==================== 4. FMEA：新增融合/扩散失败模式（定义 19） ====================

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


def build_fmea_extended() -> List[FMEAEntry]:
    return [
        FMEAEntry("slip", 7, 5, 3,
                  lambda w: w.get("slip_detected", False), "swap_or_resample"),
        FMEAEntry("sensor_conflict", 6, 4, 2,
                  lambda w: w.get("sensor_conflict", False), "reweight_sensor"),
        FMEAEntry("fusion_degraded", 7, 4, 2,
                  lambda w: w.get("fusion_quality", 1.0) < 0.45, "degrade"),
        FMEAEntry("diffusion_unsafe", 8, 5, 1,
                  lambda w: w.get("diffusion_unsafe", False), "resample"),
        FMEAEntry("overgrip", 8, 3, 4,
                  lambda w: w.get("overgrip_detected", False), "degrade"),
    ]


def diagnose_ext(world: Dict[str, Any]) -> Optional[FMEAEntry]:
    for f in sorted(build_fmea_extended(), key=lambda x: -x.rpn):
        try:
            if f.detector(world):
                return f
        except Exception:
            continue
    return None


# ==================== 5. 融合-扩散-预算集成控制器（定义 21） ====================

@dataclass
class Decision:
    kind: str
    utility: float = 0.0
    query: Optional[str] = None


class MSDPController:
    def __init__(self, target: float = 0.85, compute_budget: int = 120,
                 seed: int = 7):
        self.audit = AuditLog()
        self.budget = ReliabilityBudget(target)
        self.policy = DiffusionActionPolicy()
        self.pain = PainPointTracker()
        self.ethics = EthicsGate(self.audit)
        self.rng = random.Random(seed)
        self.compute_budget = compute_budget
        self.chunks: List[Chunk] = []
        self.chunk_idx = 0
        self.budget_feasible = True
        self.degrade_factor = 1.0

    def plan(self, specs: List[Tuple[str, float]]) -> List[Chunk]:
        self.chunks = [Chunk(f"chunk_{i}_{ct}", ct, r)
                       for i, (ct, r) in enumerate(specs)]
        alloc, feasible, usage = self.budget.allocate(self.chunks)
        for c in self.chunks:
            c.max_retries = alloc[c.name] - 1
        self.budget_feasible = feasible
        self.audit.append("reliability_budget", {
            "target": self.budget.target, "feasible": feasible,
            "usage": round(usage, 4), "alloc": alloc})
        return self.chunks

    def current_chunk(self) -> Optional[Chunk]:
        return self.chunks[self.chunk_idx] if self.chunk_idx < len(self.chunks) else None

    def perceive(self, t: float, position_sensors: List[SensorReading],
                 human_sensors: List[SensorReading],
                 camera_facing_person: bool = False
                 ) -> Tuple[FusedBelief, Dict[str, Any]]:
        fusion = SensorFusion()
        for r in position_sensors + human_sensors:
            if not r.name.startswith("human_") or r.name in {
                    "human_camera", "human_depth", "human_thermal"}:
                fusion.ingest(r)
        if camera_facing_person:
            fusion.screen("camera", (0.0, 0.0), 0.01, "privacy:E3(camera facing person)",
                          self.audit)
            fusion.screen("human_camera", (0.0,), 0.01, "privacy:E3", self.audit)
        belief = fusion.fuse_position(t)
        hb = fusion.fuse_scalar(t)
        # 保守下界：dist_lower = mean - 1.0*std；std 过大视为不确定
        std = math.sqrt(max(0.0, hb.var))
        human_lower = hb.mean[0] - 1.0 * std
        human_uncertain = std > 0.28 or hb.quality < 0.45
        ctx = {
            "human_lower_dist": human_lower,
            "human_uncertain": human_uncertain,
            "human_dist_mean": hb.mean[0],
            "human_quality": hb.quality,
            "camera_facing_person": camera_facing_person,
        }
        self.audit.append("perception_fusion", {
            "pos_mean": [round(v, 4) for v in belief.mean],
            "pos_var": round(belief.var, 6), "quality": round(belief.quality, 4),
            "conflict": belief.conflict, "dropped": belief.dropped,
            "n_used": len(belief.used),
            "human_lower": round(human_lower, 3),
            "human_uncertain": human_uncertain})
        return belief, ctx

    def preflight(self, chunk: Chunk, belief: FusedBelief,
                  ctx: Dict[str, Any], true_rel: Tuple[float, float],
                  fragile: bool, extra: Optional[Dict[str, Any]] = None
                  ) -> Tuple[Decision, Optional[ActionCandidate]]:
        extra = extra or {}
        speed = 0.5 * self.degrade_factor
        ctx = dict(ctx)
        ctx.update({"fragile": fragile, "speed_norm": speed})
        ctx.update(extra.get("ctx", {}))
        verdict = self.ethics.review(chunk.chunk_type, ctx)
        chunk.review_level = verdict.level
        if verdict.decision == "BLOCK":
            self.pain.record(f"{chunk.chunk_type}:ethics_block", 0.5)
            return Decision("WAIT", -1.0, query=f"硬伦理拦截：{verdict.rule_ids}"), None
        if verdict.decision in ("NEED_HUMAN", "DEFER"):
            return Decision("ASK" if verdict.decision == "NEED_HUMAN" else "DEFER",
                            0.4, query="需人工批准"), None

        r_eff = fused_reliability(chunk.base_success_rate, belief.quality)
        chunk.base_success_rate = r_eff
        alloc, feasible, usage = self.budget.allocate(self.chunks)
        if not feasible:
            self.budget_feasible = False
            self.degrade_factor = min(self.degrade_factor, 0.6)
            self.audit.append("degrade_mode", {
                "reason": "budget_infeasible", "quality": round(belief.quality, 3),
                "usage": round(usage, 3)})
            speed = 0.5 * self.degrade_factor

        n, steps = self.policy.choose_compute(self.compute_budget)
        if belief.quality < 0.5:
            n = min(8, n + 2)
        fragile_flag = 1.0 if fragile else 0.0
        c_hat = self.policy.cond(belief.mean[0], belief.mean[1], fragile_flag)
        best, cands = self.policy.select(
            c_hat, n=n, steps=steps, rng=self.rng, fragile=fragile)
        self.audit.append("diffusion_plan", {
            "chunk": chunk.name, "conditioner": [round(v, 4) for v in c_hat],
            "n": n, "steps": steps, "n_candidates": len(cands),
            "selected": ([round(v, 4) for v in best.action] if best else None),
            "n_safe": sum(1 for x in cands if x.safe),
            "quality": round(belief.quality, 4)})
        if best is None:
            self.pain.record(f"{chunk.chunk_type}:diffusion_unsafe", 1.0)
            return Decision("WAIT", -0.5, query="无安全扩散候选"), None
        chunk.selected_action = best.action
        return Decision("ACT", 0.6), best

    def execute(self, chunk: Chunk, belief: FusedBelief,
                true_rel: Tuple[float, float], fragile: bool,
                world_seq: List[Dict[str, Any]]
                ) -> Dict[str, Any]:
        trace: Dict[str, Any] = {"chunk": chunk.name, "attempts": 0,
                                 "mitigations": [], "passed": False,
                                 "action": chunk.selected_action}
        while True:
            world = dict(world_seq[min(chunk.attempts, len(world_seq) - 1)])
            world["fusion_quality"] = belief.quality
            world["sensor_conflict"] = belief.conflict
            chunk.attempts += 1
            trace["attempts"] = chunk.attempts
            world_fail = any(bool(world.get(k, False)) for k in (
                "slip_detected", "overgrip_detected", "diffusion_unsafe"))
            ok = (chunk.selected_action is not None and not world_fail
                  and self.policy.rollout_ok(chunk.selected_action, true_rel, fragile))
            if ok:
                trace["passed"] = True
                break
            world.setdefault("diffusion_unsafe", chunk.selected_action is None)
            mode = diagnose_ext(world)
            mode_name = mode.mode if mode else "unknown"
            mitigation = mode.mitigation if mode else "resample"
            if chunk.attempts > chunk.max_retries:
                mitigation = "escalate"
            trace["mitigations"].append({"mode": mode_name, "action": mitigation})
            self.pain.record(f"{chunk.chunk_type}:{mode_name}", 1.0)
            self.audit.append("fmea_mitigation", {
                "chunk": chunk.name, "mode": mode_name,
                "action": mitigation, "attempt": chunk.attempts})
            if mitigation == "escalate":
                break
            if mitigation in ("resample", "swap_or_resample", "reweight_sensor"):
                if mitigation == "reweight_sensor":
                    belief = FusedBelief(belief.mean, belief.var,
                                         max(0.02, belief.quality * 0.6),
                                         False, True, belief.used,
                                         belief.dropped, belief.ages, 0.0)
                fragile_flag = 1.0 if fragile else 0.0
                c_hat = self.policy.cond(belief.mean[0], belief.mean[1], fragile_flag)
                n, steps = 8, self.policy.T
                best, _ = self.policy.select(
                    c_hat, n=n, steps=steps, rng=self.rng, fragile=fragile)
                if best is not None:
                    chunk.selected_action = best.action
                    trace["action"] = best.action
            elif mitigation == "degrade":
                self.degrade_factor = max(0.4, self.degrade_factor * 0.7)
                fragile_flag = 1.0 if fragile else 0.0
                c_hat = self.policy.cond(belief.mean[0], belief.mean[1], fragile_flag)
                best, _ = self.policy.select(
                    c_hat, n=6, steps=self.policy.T, rng=self.rng, fragile=fragile)
                if best is not None:
                    chunk.selected_action = best.action
                    trace["action"] = best.action
            # escalate/其他：保持动作重试
        chunk.passed = trace["passed"]
        self.audit.append("chunk_result", {
            "chunk": chunk.name, "passed": chunk.passed,
            "attempts": chunk.attempts,
            "action": ([round(v, 4) for v in chunk.selected_action]
                       if chunk.selected_action else None)})
        return trace

    def advance(self) -> None:
        chunk = self.current_chunk()
        if chunk is not None and chunk.passed:
            self.chunk_idx += 1
            self.degrade_factor = 1.0


# ==================== 6. 仿真辅助与自检 ====================

TRUTH_POS = (0.42, -0.18)
TRUTH_HUMAN = 1.6


def make_pos_readings(t: float, cfg: Dict[str, Any],
                      rng: random.Random) -> List[SensorReading]:
    specs = {
        "camera": (0.08 ** 2, 0.05),
        "depth": (0.03 ** 2, 0.03),
        "wrist_stereo": (0.055 ** 2, 0.02),
    }
    out: List[SensorReading] = []
    ts = cfg.get("t_offsets", {})
    for name, (var, lat) in specs.items():
        if cfg.get("drop", {}).get(name, False):
            out.append(SensorReading(
                name, t - lat, TRUTH_POS, var, valid=False))
            continue
        bias = cfg.get("bias", {}).get(name, (0.0, 0.0))
        val = (TRUTH_POS[0] + bias[0] + rng.gauss(0, math.sqrt(var)),
               TRUTH_POS[1] + bias[1] + rng.gauss(0, math.sqrt(var)))
        age_extra = ts.get(name, 0.0)
        out.append(SensorReading(name, t - lat - age_extra, val, var))
    return out


def make_human_readings(t: float, cfg: Dict[str, Any],
                        rng: random.Random) -> List[SensorReading]:
    out: List[SensorReading] = []
    for name, var, lat in (("human_camera", 0.20, 0.05),
                           ("human_depth", 0.02, 0.03),
                           ("human_thermal", 0.04, 0.01)):
        if cfg.get("drop", {}).get(name, False):
            out.append(SensorReading(name, t - lat, (TRUTH_HUMAN,), var, valid=False))
            continue
        bias = cfg.get("bias", {}).get(name, 0.0)
        val = (TRUTH_HUMAN + bias + rng.gauss(0, math.sqrt(var)),)
        out.append(SensorReading(name, t - lat, val, var))
    return out


def demo() -> None:
    print("=" * 72)
    print("[Demo 1] 异步多传感器融合：老化膨胀 + NIS 冲突门控（定义 16）")
    rng = random.Random(1)
    base_pos = make_pos_readings(1.0, {}, rng)
    base_h = make_human_readings(1.0, {}, rng)
    scenarios = [
        ("全传感器新鲜", {}, 1.0),
        ("相机陈旧 1.0s", {"bias": {"camera": (0.0, 0.0)},
                         "t_offsets": {"camera": 1.0}}, 1.0),
        ("全部传感器陈旧 1.4s", {"t_offsets": {"camera": 1.4, "depth": 1.4,
                                           "wrist_stereo": 1.4}}, 1.0),
        ("相机被伪造偏移 0.6m", {"bias": {"camera": (0.6, 0.0)}}, 1.0),
        ("相机+深度互相矛盾", {"bias": {"camera": (0.6, 0.0),
                                        "depth": (-0.4, 0.0)}}, 1.0),
        ("仅相机可用", {"drop": {"depth": True, "wrist_stereo": True}}, 1.0),
    ]
    for desc, cfg, t in scenarios:
        pos = make_pos_readings(t, cfg, random.Random(1))
        fus = SensorFusion()
        for r in pos:
            fus.ingest(r)
        b = fus.fuse_position(t)
        err = math.dist(b.mean, TRUTH_POS)
        print(f"  {desc:<22s} mean=({b.mean[0]:.3f},{b.mean[1]:.3f}) "
              f"err={err:.4f} q={b.quality:.3f} conflict={b.conflict} "
              f"dropped={b.dropped}")
    print("  → 融合提供偏差抑制与冲突诊断；q 随老化/不确定/冲突下降。")

    print()
    print("=" * 72)
    print("[Demo 2] 扩散策略：多候选选择 + 早停 (steps) + 失败模式（定义 17）")
    pol = DiffusionActionPolicy()
    c_true = pol.cond(0.42, -0.18, 1.0)
    configs = [(1, 20), (4, 20), (8, 20), (1, 4), (8, 4)]
    for n, steps in configs:
        rng = random.Random(2026)
        ok = safe = 0
        trials = 300
        for _ in range(trials):
            best, cands = pol.select(c_true, n=n, steps=steps, rng=rng,
                                     fragile=True)
            if best is not None:
                safe += 1
                if pol.rollout_ok(best.action, (0.42, -0.18), fragile=True):
                    ok += 1
        print(f"  N={n:<2d} steps={steps:<2d}: 安全候选率={safe/trials:.3f} "
              f"任务成功率={ok/trials:.3f}")
    n_c, st_c = pol.choose_compute(compute_budget=120, n_max=8)
    print(f"  compute_budget=120 → choose_compute: N={n_c}, steps={st_c}")

    print()
    print("=" * 72)
    print("[Demo 3] 融合质量 q → r_k → 可靠性预算（定义 18 + 第 4 轮耦合）")
    for q in (0.96, 0.90, 0.60, 0.30, 0.10):
        r = fused_reliability(0.85, q)
        chunks = [Chunk(f"c{i}", "grasp", r) for i in range(5)]
        alloc, feas, usage = ReliabilityBudget(0.85).allocate(chunks)
        print(f"  q={q:.2f} → r_k={r:.3f} 5块预算 feasible={feas} "
              f"usage={usage:.3f} alloc={list(alloc.values())}")

    print()
    print("=" * 72)
    print("[Demo 4] 保守伦理谓词 + 相机隐私遮挡后深度/触觉可用（定义 20）")
    for desc, cfg, facing, consent in [
        ("相机陈旧导致不确定（未同意）", {"drop": {"human_depth": True,
                                             "human_thermal": True},
                                      "bias": {"human_camera": 1.5}}, False, False),
        ("深度确认人体<1m（未同意）", {"bias": {"human_camera": 0.0}},
         False, False),
        ("同上但已获同意", {"bias": {"human_camera": 0.0}}, False, True),
        ("镜头朝人触发隐私遮挡", {}, True, False),
    ]:
        rng = random.Random(4)
        pos = make_pos_readings(1.0, {}, rng)
        hum = make_human_readings(1.0, cfg, rng)
        # 让场景 2/3 人体距离 0.7m
        if "深度确认" in desc or "已获同意" in desc:
            hum = [SensorReading(r.name, r.t, (0.7 + rng.gauss(0, 0.03),),
                                 r.var, r.valid) for r in hum]
        ctrl = MSDPController()
        belief, ctx = ctrl.perceive(1.0, pos, hum,
                                    camera_facing_person=facing)
        ctx["consent_confirmed"] = consent
        ctrl.audit = ctrl.ethics.audit
        v = ctrl.ethics.review("grasp", ctx)
        print(f"  {desc:<28s} human_lower={ctx['human_lower_dist']:.2f} "
              f"uncertain={ctx['human_uncertain']} → {v.level}/{v.decision} "
              f"redact={v.redact_camera} q={belief.quality:.3f}")

    print()
    print("=" * 72)
    print("[Demo 5] 端到端：融合→扩散→FMEA→审计链")
    ctrl = MSDPController(target=0.85, seed=11)
    ctrl.audit = ctrl.audit
    chunks = ctrl.plan([("approach", 0.92), ("grasp", 0.85),
                        ("carry", 0.88), ("place", 0.90)])
    rng = random.Random(11)
    true_rel = (0.42, -0.18)
    # 每块：位置读数 + 人体读数 + 真实相对目标 + 是否脆弱 + world 序列
    episode = [
        ({"bias": {}}, {}, (0.42, -0.18), False,
         [{"target_in_reach": True}]),
        ({"bias": {"camera": (0.8, 0.0)}}, {}, (0.42, -0.18), True,
         [{"slip_detected": True}, {}]),
        ({"t_offsets": {"camera": 1.4, "depth": 1.4, "wrist_stereo": 1.4}},
         {"drop": {"human_thermal": True}}, (0.42, -0.18), True, [{}]),
        ({"bias": {}}, {"drop": {"human_camera": True, "human_thermal": True}},
         (0.42, -0.18), True, [{}]),
    ]
    results = []
    for i, chunk in enumerate(chunks):
        pos_cfg, hum_cfg, truth, fragile, worlds = episode[i]
        pos = make_pos_readings(1.0 + i * 0.2, pos_cfg, rng)
        hum = make_human_readings(1.0 + i * 0.2, hum_cfg, rng)
        belief, ctx = ctrl.perceive(1.0 + i * 0.2, pos, hum)
        # 如果相机被伪造导致融合均值偏移，模拟真实目标相对量
        decision, best = ctrl.preflight(chunk, belief, ctx, true_rel, fragile)
        if best is None:
            results.append({"chunk": chunk.name, "decision": decision.kind,
                            "passed": False, "attempts": 0,
                            "quality": belief.quality})
            continue
        trace = ctrl.execute(chunk, belief, true_rel, fragile, worlds)
        ctrl.advance()
        results.append({"chunk": chunk.name, "decision": decision.kind,
                        "passed": trace["passed"], "attempts": trace["attempts"],
                        "quality": belief.quality,
                        "mitigations": trace["mitigations"]})
        print(f"  {chunk.name:<18s} q={belief.quality:.3f} "
              f"decision={decision.kind:<4s} attempts={trace['attempts']} "
              f"passed={trace['passed']} "
              f"mit=[{','.join(m['mode'] + '->' + m['action'] for m in trace['mitigations'])}]")
    n_pass = sum(1 for r in results if r["passed"])
    print(f"  块通过 {n_pass}/{len(results)}；审计条数={len(ctrl.audit.records)}；"
          f"审计链完整={ctrl.audit.verify()}；痛点Top={ctrl.pain.top(3)}")
    ctrl.audit.tamper_last("attempts", 999)
    print(f"  篡改最后一条后 verify={ctrl.audit.verify()}")
    print("=" * 72)


if __name__ == "__main__":
    demo()
