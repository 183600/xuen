#!/usr/bin/env python3
"""STAF-EMBC: Sensor-fusion & Terrain-Adaptive Embodied Multi-modal Behavioral Controller.

承接第 4 轮 ERIM-EMBC（可靠性预算 + FMEA + 伦理三级审查 + 哈希链审计 +
痛点驱动的创新挖掘），本轮把「传感器融合」与「地形适应」编译进同一条
可信块生命周期：

  * 地形后验信念 + 可信集（credible set）驱动鲁棒可靠性预算；
  * 带门限/一致性簇的鲁棒传感器融合（协方差交集）与故障隔离；
  * 地形自适应策略（步态/限速/接触）与切换迟滞；
  * 感知不确定下的保守伦理硬谓词（零漏报优先于少误报）；
  * 融合溯源（provenance）写入哈希链审计。

仅依赖 Python 标准库；`python staf_embc.py` 直接运行全部自检。
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

Mat2 = Tuple[Tuple[float, float], Tuple[float, float]]


# ==================== 0. 二维矩阵 / 统计小工具 ====================

def inv2(P: Mat2) -> Mat2:
    a, b = P[0]
    c, d = P[1]
    det = a * d - b * c
    if abs(det) < 1e-12:
        det = 1e-12 if det >= 0 else -1e-12
    return ((d / det, -b / det), (-c / det, a / det))


def scale2(P: Mat2, s: float) -> Mat2:
    return ((P[0][0] * s, P[0][1] * s), (P[1][0] * s, P[1][1] * s))


def add2(A: Mat2, B: Mat2) -> Mat2:
    return ((A[0][0] + B[0][0], A[0][1] + B[0][1]),
            (A[1][0] + B[1][0], A[1][1] + B[1][1]))


def mv2(P: Mat2, v: Tuple[float, float]) -> Tuple[float, float]:
    return (P[0][0] * v[0] + P[0][1] * v[1],
            P[1][0] * v[0] + P[1][1] * v[1])


def maha2(diff: Tuple[float, float], P: Mat2) -> float:
    Pinv = inv2(P)
    return diff[0] * (Pinv[0][0] * diff[0] + Pinv[0][1] * diff[1]) + \
        diff[1] * (Pinv[1][0] * diff[0] + Pinv[1][1] * diff[1])


def trace2(P: Mat2) -> float:
    return P[0][0] + P[1][1]


def max_eig2(P: Mat2) -> float:
    a, b = P[0]
    c, d = P[1]
    tr = 0.5 * (a + d)
    rad = math.sqrt(max(0.0, (0.5 * (a - d)) ** 2 + b * c))
    return tr + rad


# ==================== 1. 哈希链审计（承袭第 4 轮定义 12） ====================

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


# ==================== 2. 地形类与地形后验信念（定义 16） ====================

@dataclass(frozen=True)
class TerrainClass:
    name: str
    roughness: float
    friction: float
    slip_risk: float
    noise_scale: Dict[str, float]
    feature_mean: Dict[str, float]
    feature_std: Dict[str, float]


def build_terrains() -> Dict[str, TerrainClass]:
    mods = ("vision", "lidar", "imu", "tactile")

    def mk(name, rough, fric, slip, scales, means, stds):
        return TerrainClass(
            name, rough, fric, slip,
            dict(zip(mods, scales)), dict(zip(mods, means)), dict(zip(mods, stds)))

    return {
        "paved": mk("paved", 0.10, 0.92, 0.05,
                    (1.0, 1.0, 1.0, 1.0),
                    (0.10, 0.10, 0.10, 0.10),
                    (0.07, 0.07, 0.07, 0.07)),
        "gravel": mk("gravel", 0.45, 0.72, 0.20,
                     (1.2, 1.5, 1.8, 1.4),
                     (0.45, 0.50, 0.50, 0.42),
                     (0.10, 0.10, 0.10, 0.10)),
        "mud": mk("mud", 0.72, 0.35, 0.45,
                  (1.4, 1.7, 2.2, 2.0),
                  (0.75, 0.68, 0.72, 0.80),
                  (0.12, 0.12, 0.12, 0.12)),
        "stairs": mk("stairs", 0.86, 0.66, 0.18,
                     (1.3, 2.0, 2.0, 1.6),
                     (0.80, 0.86, 0.80, 0.66),
                     (0.12, 0.12, 0.12, 0.12)),
    }


class TerrainBelief:
    """离散地形类的贝叶斯后验；credible_set 给出鲁棒预算/伦理的保守域。"""

    def __init__(self, terrains: Dict[str, TerrainClass],
                 prior: Optional[Dict[str, float]] = None,
                 transition_eps: float = 0.05) -> None:
        self.terrains = terrains
        n = len(terrains)
        if prior is None:
            self.posterior = {k: 1.0 / n for k in terrains}
        else:
            s = sum(prior.values())
            self.posterior = {k: prior.get(k, 0.0) / s for k in terrains}
        self.transition_eps = transition_eps

    def update(self, observations: Dict[str, float],
               health: Optional[Dict[str, float]] = None) -> Dict[str, float]:
        health = health or {}
        eps = self.transition_eps
        n = len(self.terrains)
        prior = {k: (1 - eps) * self.posterior[k] + eps / n
                 for k in self.terrains}
        logp: Dict[str, float] = {}
        for name, t in self.terrains.items():
            lp = math.log(max(1e-12, prior[name]))
            for m, z in observations.items():
                if m not in t.feature_mean:
                    continue
                w = health.get(m, 1.0)
                sigma = max(1e-3, t.feature_std[m] * math.sqrt(t.noise_scale.get(m, 1.0)))
                mu = t.feature_mean[m]
                lp += w * (-0.5 * ((z - mu) / sigma) ** 2 - math.log(sigma))
            logp[name] = lp
        m = max(logp.values())
        unnorm = {k: math.exp(v - m) for k, v in logp.items()}
        s = sum(unnorm.values())
        self.posterior = {k: v / s for k, v in unnorm.items()}
        return dict(self.posterior)

    def credible_set(self, beta: float = 0.15) -> List[str]:
        order = sorted(self.posterior, key=lambda k: -self.posterior[k])
        cs = [k for k in order if self.posterior[k] >= beta]
        if not cs:
            cs = [order[0]]
        return cs

    def most_likely(self) -> str:
        return max(self.posterior, key=lambda k: self.posterior[k])

    def entropy(self) -> float:
        return -sum(p * math.log(max(1e-12, p)) for p in self.posterior.values())

    def expected(self, fn: Callable[[TerrainClass], float]) -> float:
        return sum(self.posterior[k] * fn(self.terrains[k]) for k in self.posterior)

    def worst(self, fn: Callable[[TerrainClass], float],
              beta: float = 0.15) -> float:
        cs = self.credible_set(beta)
        return min(fn(self.terrains[k]) for k in cs)

    def noise_scale_upper(self, modality: str, beta: float = 0.15) -> float:
        cs = self.credible_set(beta)
        return max(self.terrains[k].noise_scale.get(modality, 1.0) for k in cs)


# ==================== 3. 鲁棒多模态融合（定义 17） ====================

@dataclass
class SensorReading:
    modality: str
    z: Tuple[float, float]
    P: Mat2
    terrain_feature: float
    timestamp: float = 0.0


@dataclass
class FusionResult:
    x: Tuple[float, float]
    P: Mat2
    inliers: List[str]
    rejected: List[str]
    trusted: bool
    confidence: float
    uncertainty_radius: float
    gate: float
    pairwise: Dict[str, bool] = field(default_factory=dict)


def _pair_key(a: str, b: str) -> str:
    return "|".join(sorted((a, b)))


def robust_fuse(readings: List[SensorReading],
                noise_scale: Dict[str, float],
                gate: float = 9.21,
                min_quorum: int = 2) -> FusionResult:
    """成对马氏门限找最大一致簇 → 簇内协方差交集（任意权重凸组合均一致）。"""
    n = len(readings)
    if n == 0:
        big = ((1e6, 0.0), (0.0, 1e6))
        return FusionResult((0.0, 0.0), big, [], [], False, 0.0, 1e3, gate)

    P_scaled: List[Mat2] = []
    for r in readings:
        s = noise_scale.get(r.modality, 1.0)
        P_scaled.append(scale2(r.P, s * s))

    compat: Dict[Tuple[int, int], bool] = {}
    pairwise: Dict[str, bool] = {}
    for i in range(n):
        for j in range(i + 1, n):
            diff = (readings[i].z[0] - readings[j].z[0],
                    readings[i].z[1] - readings[j].z[1])
            d2 = maha2(diff, add2(P_scaled[i], P_scaled[j]))
            ok = d2 <= gate
            compat[(i, j)] = compat[(j, i)] = ok
            pairwise[_pair_key(readings[i].modality, readings[j].modality)] = ok

    best: List[int] = []
    best_prec = float("inf")
    for mask in range(1, 1 << n):
        subset = [i for i in range(n) if (mask >> i) & 1]
        if len(subset) < len(best):
            continue
        if any(not compat[(subset[a], subset[b])]
               for a in range(len(subset)) for b in range(a + 1, len(subset))):
            continue
        prec = sum(trace2(inv2(P_scaled[i])) for i in subset)
        if len(subset) > len(best) or (len(subset) == len(best) and prec < best_prec):
            best, best_prec = subset, prec

    if not best:
        best = [min(range(n), key=lambda i: trace2(P_scaled[i]))]

    raw_w = [1.0 / max(1e-9, trace2(P_scaled[i])) for i in best]
    sw = sum(raw_w)
    weights = [w / sw for w in raw_w]
    P_inv_sum = ((0.0, 0.0), (0.0, 0.0))
    rhs = (0.0, 0.0)
    for w, i in zip(weights, best):
        Pi = inv2(P_scaled[i])
        P_inv_sum = add2(P_inv_sum, scale2(Pi, w))
        q = mv2(Pi, readings[i].z)
        rhs = (rhs[0] + w * q[0], rhs[1] + w * q[1])
    P_ci = inv2(P_inv_sum)
    x_ci = mv2(P_ci, rhs)

    inlier_mods = [readings[i].modality for i in best]
    rejected_mods = [r.modality for i, r in enumerate(readings) if i not in best]
    quorum = max(min_quorum, n // 2 + 1)
    trusted = len(best) >= quorum
    if not trusted:
        P_ci = scale2(P_ci, 25.0)
    conf = max(0.0, min(1.0, 1.0 - 0.5 * math.sqrt(max(0.0, trace2(P_ci)))))
    radius = math.sqrt(gate * max(1e-12, max_eig2(P_ci)))
    return FusionResult(x_ci, P_ci, inlier_mods, rejected_mods, trusted,
                        conf, radius, gate, pairwise)


# ==================== 4. 地形条件可靠性预算（定义 18） ====================

CHUNK_TERRAIN_R: Dict[str, Dict[str, float]] = {
    "approach": {"paved": 0.98, "gravel": 0.95, "mud": 0.90, "stairs": 0.92},
    "grasp":    {"paved": 0.97, "gravel": 0.94, "mud": 0.89, "stairs": 0.91},
    "carry":    {"paved": 0.97, "gravel": 0.93, "mud": 0.88, "stairs": 0.90},
    "place":    {"paved": 0.97, "gravel": 0.94, "mud": 0.90, "stairs": 0.91},
    "handoff":  {"paved": 0.96, "gravel": 0.93, "mud": 0.88, "stairs": 0.90},
}


@dataclass
class Chunk:
    name: str
    chunk_type: str
    span: float = 1.0
    attempts: int = 0
    max_retries: int = 0
    passed: bool = False
    strategy: str = ""
    review_level: str = "R0"
    material: str = "adaptive"


def chunk_r(chunk: Chunk, terrain: str, split_factor: float = 1.0) -> float:
    return CHUNK_TERRAIN_R[chunk.chunk_type][terrain] ** (chunk.span * split_factor)


def robust_chunk_r(chunk: Chunk, belief: TerrainBelief,
                   beta: float = 0.15) -> float:
    cs = belief.credible_set(beta)
    return min(chunk_r(chunk, t) for t in cs)


class ReliabilityBudget:
    """对数域可靠性预算 + 地形可信集最坏情形；贪心分配重试次数。"""

    def __init__(self, target: float = 0.88, retry_corr: float = 0.3) -> None:
        self.target = target
        self.retry_corr = retry_corr

    def chunk_reliability(self, r: float, n: int) -> float:
        if r <= 0.0:
            return 0.0
        n_eff = n / (1.0 + (n - 1) * self.retry_corr)
        return 1.0 - (1.0 - r) ** n_eff

    def allocate(self, chunks: List[Chunk], r_map: Dict[str, float],
                 retry_cost: float = 0.35, max_n: int = 3
                 ) -> Tuple[Dict[str, int], bool, float, float]:
        budget = -math.log(self.target)
        usage = 0.0
        alloc: Dict[str, int] = {}
        for c in chunks:
            alloc[c.name] = 1
            usage += -math.log(max(1e-9, r_map[c.name]))
        if usage <= budget:
            return alloc, True, usage, budget
        while usage > budget:
            best, best_gain = None, 0.0
            for c in chunks:
                n = alloc[c.name]
                if n >= max_n:
                    continue
                r = r_map[c.name]
                b_now = -math.log(max(1e-9, self.chunk_reliability(r, n)))
                b_next = -math.log(max(1e-9, self.chunk_reliability(r, n + 1)))
                gain = (b_now - b_next) / retry_cost
                if gain > best_gain:
                    best, best_gain = c, gain
            if best is None:
                return alloc, False, usage, budget
            n = alloc[best.name]
            r = r_map[best.name]
            usage -= (-math.log(max(1e-9, self.chunk_reliability(r, n)))
                      - (-math.log(max(1e-9, self.chunk_reliability(r, n + 1)))))
            alloc[best.name] = n + 1
        return alloc, True, usage, budget


def adapt_chunking(chunks: List[Chunk], belief: TerrainBelief,
                   split_threshold: float = 0.80) -> List[Chunk]:
    out: List[Chunk] = []
    for c in chunks:
        if c.span > 1.0 and robust_chunk_r(c, belief) < split_threshold:
            half = c.span / 2.0
            for suffix in ("a", "b"):
                out.append(Chunk(name=f"{c.name}_{suffix}", chunk_type=c.chunk_type,
                                 span=half, strategy=c.strategy,
                                 review_level=c.review_level))
        else:
            out.append(c)
    return out


# ==================== 5. 地形自适应策略（定义 19） ====================

@dataclass(frozen=True)
class Strategy:
    name: str
    speed_cap: float
    margins: Dict[str, float]
    costs: Dict[str, float]


def build_strategies() -> Dict[str, Strategy]:
    return {
        "fast_wheel": Strategy(
            "fast_wheel", 1.0,
            {"paved": 0.95, "gravel": 0.60, "mud": 0.20, "stairs": 0.15},
            {"paved": 0.20, "gravel": 0.55, "mud": 0.90, "stairs": 1.30}),
        "cautious_wheel": Strategy(
            "cautious_wheel", 0.70,
            {"paved": 0.97, "gravel": 0.80, "mud": 0.45, "stairs": 0.40},
            {"paved": 0.35, "gravel": 0.65, "mud": 0.95, "stairs": 1.20}),
        "compliant_crawl": Strategy(
            "compliant_crawl", 0.45,
            {"paved": 0.98, "gravel": 0.90, "mud": 0.82, "stairs": 0.58},
            {"paved": 0.60, "gravel": 0.75, "mud": 1.00, "stairs": 1.10}),
        "legged_step": Strategy(
            "legged_step", 0.35,
            {"paved": 0.96, "gravel": 0.88, "mud": 0.78, "stairs": 0.92},
            {"paved": 0.75, "gravel": 0.85, "mud": 1.15, "stairs": 0.85}),
        "slip_safe": Strategy(
            "slip_safe", 0.30,
            {"paved": 0.98, "gravel": 0.92, "mud": 0.90, "stairs": 0.74},
            {"paved": 0.80, "gravel": 1.00, "mud": 1.20, "stairs": 1.05}),
    }


class StrategyAdapter:
    """可信集最坏安全边际约束 + 期望成本最小 + 切换迟滞。"""

    def __init__(self, strategies: Dict[str, Strategy]) -> None:
        self.strategies = strategies

    def choose(self, belief: TerrainBelief, current: Optional[str],
               req_margin: float = 0.65, beta: float = 0.15,
               hysteresis: float = 0.15) -> Tuple[Strategy, float, bool]:
        cs = belief.credible_set(beta)
        feasible: List[Tuple[Strategy, float, float]] = []
        for s in self.strategies.values():
            worst_margin = min(s.margins[t] for t in cs)
            if worst_margin < req_margin:
                continue
            exp_cost = sum(belief.posterior[t] * s.costs[t] for t in cs) / \
                max(1e-9, sum(belief.posterior[t] for t in cs))
            feasible.append((s, worst_margin, exp_cost))
        if not feasible:
            s = max(self.strategies.values(),
                    key=lambda x: min(x.margins[t] for t in cs))
            return s, min(s.margins[t] for t in cs), False
        feasible.sort(key=lambda x: x[2])
        best, best_margin, best_cost = feasible[0]
        if current is not None:
            cur = next((x for x in feasible if x[0].name == current), None)
            if cur is not None and cur[2] <= best_cost + hysteresis:
                return cur[0], cur[1], True
        return best, best_margin, True


# ==================== 6. 保守伦理审查（定义 20） ====================

@dataclass
class EthicsRule:
    rule_id: str
    description: str
    hard: bool
    predicate: Callable[[Dict[str, Any]], bool]


def build_ethics_rules() -> List[EthicsRule]:
    return [
        EthicsRule("E1", "未经知情同意，禁止在可能有人体近旁时执行接触动作", True,
                   lambda c: c.get("human_possible", False)
                   and not c.get("consent_confirmed", False)),
        EthicsRule("E2", "脆弱物体可能近旁：速度上界禁止超过 0.6", True,
                   lambda c: c.get("fragile_possible", False)
                   and c.get("speed_upper", 0.0) > 0.6),
        EthicsRule("E3", "镜头可能朝向人员：隐私降级（软）", False,
                   lambda c: c.get("camera_possible", False)),
        EthicsRule("E4", "可能靠近高价值财产：降速确认（软）", False,
                   lambda c: c.get("valuable_possible", False)),
    ]


CONTACT_TYPES = {"grasp", "handoff", "place"}


@dataclass
class ReviewVerdict:
    level: str
    decision: str
    rule_ids: List[str]
    reasons: List[str]


def conservative_context(point_ctx: Dict[str, Any], speed_cap: float,
                         sensor_radius: float = 0.0) -> Dict[str, Any]:
    """把点估计上下文升为「可能域」：上界超阈即触发，优先零漏报。"""
    ctx = dict(point_ctx)

    def upper(prob_key: str, radius_key: str) -> bool:
        p = float(point_ctx.get(prob_key, 0.0))
        r = float(point_ctx.get(radius_key, 0.0))
        return min(1.0, p + r) > 0.05

    ctx["human_possible"] = upper("human_prob", "human_prob_radius")
    ctx["fragile_possible"] = upper("fragile_prob", "fragile_prob_radius")
    ctx["camera_possible"] = upper("camera_prob", "camera_prob_radius")
    ctx["valuable_possible"] = upper("valuable_prob", "valuable_prob_radius")
    ctx["speed_upper"] = min(1.0, speed_cap + float(point_ctx.get("speed_radius", 0.0))
                             + 0.05 * sensor_radius)
    ctx["consent_confirmed"] = bool(point_ctx.get("consent_confirmed", False))
    return ctx


class EthicsReviewer:
    def __init__(self, rules: List[EthicsRule], audit: AuditLog,
                 ask_feasible: Callable[[], bool] = lambda: True) -> None:
        self.rules = rules
        self.audit = audit
        self.ask_feasible = ask_feasible

    def review(self, chunk_type: str, ctx: Dict[str, Any],
               point_ctx: Optional[Dict[str, Any]] = None) -> ReviewVerdict:
        hard_hits = [r for r in self.rules if r.hard and r.predicate(ctx)]
        soft_hits = [r for r in self.rules if not r.hard and r.predicate(ctx)]
        ids = [r.rule_id for r in soft_hits]
        if hard_hits:
            v = ReviewVerdict("BLOCK", "BLOCK",
                              [r.rule_id for r in hard_hits],
                              [r.description for r in hard_hits])
        elif chunk_type not in CONTACT_TYPES and not soft_hits:
            v = ReviewVerdict("R0", "PASS", [], ["白名单：非接触且无软规则触发"])
        elif ctx.get("new_block_type", False) or len(soft_hits) >= 2:
            feasible = self.ask_feasible()
            v = ReviewVerdict("R2", "NEED_HUMAN" if feasible else "DEFER",
                              ids, ["R2 全委：新块类型或多软规则"])
        else:
            v = ReviewVerdict("R1", "PASS", ids,
                              ["快速清单通过" + (f"（记录 {ids}）" if ids else "")])
        payload = {
            "chunk_type": chunk_type, "level": v.level,
            "decision": v.decision, "rule_ids": v.rule_ids,
            "speed_upper": round(float(ctx.get("speed_upper", 0.0)), 3),
            "conservative_flags": {
                "human_possible": bool(ctx.get("human_possible", False)),
                "fragile_possible": bool(ctx.get("fragile_possible", False)),
                "camera_possible": bool(ctx.get("camera_possible", False)),
                "valuable_possible": bool(ctx.get("valuable_possible", False)),
            },
        }
        if point_ctx is not None:
            payload["point_human_prob"] = round(
                float(point_ctx.get("human_prob", 0.0)), 3)
        self.audit.append("ethics_review", payload, reviewer=f"ethics:{v.level}")
        return v


# ==================== 7. 地形扩展 FMEA（承袭定义 10） ====================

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
    carry = [
        FMEAEntry("slip", 8, 6, 3,
                  lambda w: w.get("slip_detected", False), "switch_strategy"),
        FMEAEntry("sink", 9, 4, 4,
                  lambda w: w.get("sink_detected", False), "reobserve"),
        FMEAEntry("topple_risk", 10, 2, 3,
                  lambda w: w.get("topple_detected", False), "degrade"),
    ]
    grasp = [
        FMEAEntry("slip", 7, 5, 3,
                  lambda w: w.get("slip_detected", False), "switch_strategy"),
        FMEAEntry("mislocalize", 6, 4, 5,
                  lambda w: w.get("mislocalize_detected", False), "retry"),
    ]
    generic = [
        FMEAEntry("sensor_fault", 7, 4, 2,
                  lambda w: w.get("sensor_fault_detected", False), "reobserve"),
        FMEAEntry("obs_drop", 5, 4, 3,
                  lambda w: w.get("drop_detected", False), "retry"),
    ]
    return {"grasp": grasp, "carry": carry, "place": generic,
            "handoff": generic, "approach": generic}


def diagnose(world: Dict[str, Any], modes: List[FMEAEntry]) -> Optional[FMEAEntry]:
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


# ==================== 8. 集成控制器 ====================

@dataclass
class Decision:
    kind: str
    utility: float = 0.0
    query: Optional[str] = None


VERIFY: Dict[str, Callable[[Dict[str, Any]], bool]] = {
    "approach": lambda w: w.get("reached", False),
    "grasp": lambda w: w.get("grip_ok", False),
    "carry": lambda w: w.get("at_goal", False),
    "place": lambda w: w.get("placed", False),
    "handoff": lambda w: w.get("handed", False),
}


class STAFController:
    def __init__(self, target_reliability: float = 0.88,
                 terrains: Optional[Dict[str, TerrainClass]] = None) -> None:
        self.terrains = terrains or build_terrains()
        self.belief = TerrainBelief(self.terrains)
        self.audit = AuditLog()
        self.reviewer = EthicsReviewer(build_ethics_rules(), self.audit)
        self.budget = ReliabilityBudget(target_reliability)
        self.strategies = build_strategies()
        self.adapter = StrategyAdapter(self.strategies)
        self.fmea = build_fmea()
        self.pain = PainPointTracker()
        self.chunks: List[Chunk] = []
        self.chunk_idx = 0
        self.fusion: Optional[FusionResult] = None
        self.current_strategy: Optional[str] = None
        self.degrade_factor = 1.0
        self.budget_feasible = True
        self.budget_usage = 0.0
        self.budget_budget = 0.0
        self.alloc: Dict[str, int] = {}
        self.sensor_faults = 0

    def observe(self, readings: List[SensorReading],
                beta: float = 0.15) -> FusionResult:
        noise = {m: self.belief.noise_scale_upper(m, beta)
                 for m in {r.modality for r in readings}}
        fus = robust_fuse(readings, noise)
        if not fus.trusted:
            self.sensor_faults += 1
        health = {r.modality: (1.0 if r.modality in fus.inliers else 0.05)
                  for r in readings}
        obs = {r.modality: r.terrain_feature for r in readings}
        self.belief.update(obs, health)
        noise2 = {m: self.belief.noise_scale_upper(m, beta)
                  for m in {r.modality for r in readings}}
        fus = robust_fuse(readings, noise2)
        self.fusion = fus
        self.audit.append("sensor_fusion", {
            "inliers": fus.inliers, "rejected": fus.rejected,
            "trusted": fus.trusted,
            "x": [round(fus.x[0], 3), round(fus.x[1], 3)],
            "trace_P": round(trace2(fus.P), 4),
            "radius": round(fus.uncertainty_radius, 3),
            "terrain_post": {k: round(v, 3) for k, v in self.belief.posterior.items()},
            "credible_set": self.belief.credible_set(beta),
        })
        return fus

    def plan(self, specs: Sequence[Tuple[str, str, float]],
             beta: float = 0.15) -> List[Chunk]:
        chunks = [Chunk(name=n, chunk_type=t, span=s) for n, t, s in specs]
        chunks = adapt_chunking(chunks, self.belief)
        r_map: Dict[str, float] = {}
        for c in chunks:
            r_map[c.name] = robust_chunk_r(c, self.belief, beta)
        alloc, feasible, usage, budget = self.budget.allocate(chunks, r_map)
        for c in chunks:
            c.max_retries = alloc[c.name] - 1
        self.chunks = chunks
        self.chunk_idx = 0
        self.alloc = alloc
        self.budget_feasible = feasible
        self.budget_usage = usage
        self.budget_budget = budget
        self.audit.append("reliability_budget", {
            "target": self.budget.target, "feasible": feasible,
            "usage": round(usage, 4), "budget": round(budget, 4),
            "credible_set": self.belief.credible_set(beta),
            "r_map": {k: round(v, 4) for k, v in r_map.items()},
            "alloc": alloc})
        return chunks

    def current_chunk(self) -> Optional[Chunk]:
        return self.chunks[self.chunk_idx] if self.chunk_idx < len(self.chunks) else None

    def preflight(self, point_ctx: Optional[Dict[str, Any]] = None,
                  beta: float = 0.15) -> Decision:
        chunk = self.current_chunk()
        if chunk is None:
            return Decision("WAIT", 0.0)
        if self.fusion is not None and not self.fusion.trusted:
            self.audit.append("defer_untrusted_fusion", {
                "chunk": chunk.name, "rejected": self.fusion.rejected})
            return Decision("DEFER", 0.0, query="融合一致性簇不足，重观测/请求协助")
        if not self.budget_feasible:
            self.degrade_factor = 0.6
            self.audit.append("degrade_mode", {
                "reason": "robust_budget_infeasible", "chunk": chunk.name})
        req = 0.65 + (0.10 if not self.budget_feasible else 0.0)
        strategy, margin, ok = self.adapter.choose(
            self.belief, self.current_strategy, req_margin=req, beta=beta)
        self.current_strategy = strategy.name
        chunk.strategy = strategy.name
        speed_cap = strategy.speed_cap * self.degrade_factor
        ctx_cons = conservative_context(
            point_ctx or {}, speed_cap,
            sensor_radius=(self.fusion.uncertainty_radius if self.fusion else 0.0))
        verdict = self.reviewer.review(chunk.chunk_type, ctx_cons,
                                       point_ctx=point_ctx)
        chunk.review_level = verdict.level
        if verdict.decision == "BLOCK":
            self.pain.record(f"{chunk.chunk_type}:ethics_block", 0.5)
            self.audit.append("preflight_block", {
                "chunk": chunk.name, "rule_ids": verdict.rule_ids,
                "strategy": strategy.name, "speed_cap": round(speed_cap, 3)})
            return Decision("WAIT", -1.0,
                            query=f"硬伦理拦截：{verdict.rule_ids}")
        if verdict.decision == "NEED_HUMAN":
            return Decision("ASK", 0.4, query="需人工批准该地形/步骤")
        if verdict.decision == "DEFER":
            return Decision("DEFER", 0.1)
        self.audit.append("preflight_pass", {
            "chunk": chunk.name, "strategy": strategy.name,
            "speed_cap": round(speed_cap, 3), "worst_margin": round(margin, 3),
            "strategy_feasible": ok,
            "terrain": self.belief.most_likely(),
            "level": verdict.level,
            "robust_r": round(robust_chunk_r(chunk, self.belief, beta), 4)})
        return Decision("ACT", 0.6)

    def execute_chunk(self, world_seq: List[Dict[str, Any]],
                      beta: float = 0.15) -> Dict[str, Any]:
        chunk = self.current_chunk()
        assert chunk is not None
        trace: Dict[str, Any] = {"chunk": chunk.name, "attempts": 0,
                                 "mitigations": [], "passed": False,
                                 "strategy": chunk.strategy}
        terrain = self.belief.most_likely()
        while True:
            world = world_seq[min(chunk.attempts, len(world_seq) - 1)]
            chunk.attempts += 1
            trace["attempts"] = chunk.attempts
            if bool(VERIFY[chunk.chunk_type](world)):
                trace["passed"] = True
                break
            mode = diagnose(world, self.fmea.get(chunk.chunk_type, []))
            mode_name = mode.mode if mode else "unknown"
            mitigation = mode.mitigation if mode else "retry"
            if chunk.attempts > chunk.max_retries:
                mitigation = "escalate"
            trace["mitigations"].append({"mode": mode_name, "action": mitigation})
            self.pain.record(f"{chunk.chunk_type}:{mode_name}:{terrain}", 1.0)
            self.audit.append("fmea_mitigation", {
                "chunk": chunk.name, "terrain": terrain, "mode": mode_name,
                "action": mitigation, "attempt": chunk.attempts})
            if mitigation == "escalate":
                break
            if mitigation == "switch_strategy":
                strategy = self.strategies.get("slip_safe",
                                               self.strategies["compliant_crawl"])
                self.current_strategy = strategy.name
                chunk.strategy = strategy.name
                trace["strategy"] = strategy.name
            elif mitigation == "degrade":
                self.degrade_factor = max(0.4, self.degrade_factor * 0.7)
            elif mitigation == "reobserve":
                self.degrade_factor = max(0.4, self.degrade_factor * 0.8)
        chunk.passed = trace["passed"]
        self.audit.append("chunk_result", {
            "chunk": chunk.name, "passed": chunk.passed,
            "attempts": chunk.attempts, "strategy": chunk.strategy,
            "terrain": terrain})
        return trace

    def advance(self) -> None:
        chunk = self.current_chunk()
        if chunk is not None and chunk.passed:
            self.chunk_idx += 1


# ==================== 9. 演示与自检 ====================

OK: Dict[str, Any] = {"reached": True, "grip_ok": True, "at_goal": True,
                      "placed": True, "handed": True}


def ok_readings(x: Tuple[float, float], terrain: TerrainClass,
                faulty: Optional[str] = None) -> List[SensorReading]:
    base = {
        "vision": ((0.12, 0.0), (0.0, 0.12)),
        "lidar": ((0.08, 0.0), (0.0, 0.08)),
        "imu": ((0.20, 0.0), (0.0, 0.20)),
        "tactile": ((0.25, 0.0), (0.0, 0.25)),
    }
    out = []
    for m, P in base.items():
        z = (x[0] + (0.05 if m == "vision" else 0.0),
             x[1] + (-0.04 if m == "imu" else 0.0))
        if m == faulty:
            z = (x[0] + 3.5, x[1] - 2.5)
        feature = terrain.feature_mean[m] + 0.01
        out.append(SensorReading(m, z, P, feature, timestamp=1.0))
    return out


def demo_fusion() -> None:
    print("=" * 72)
    print("[Demo 1] 鲁棒传感器融合：地形条件噪声 + 故障隔离 + 协方差交集")
    terrains = build_terrains()
    truth = (1.0, 2.0)
    readings = ok_readings(truth, terrains["mud"], faulty="lidar")
    naive = (sum(r.z[0] for r in readings) / len(readings),
             sum(r.z[1] for r in readings) / len(readings))
    fus = robust_fuse(readings, {m: 1.7 for m in
                                 ("vision", "lidar", "imu", "tactile")})
    err_naive = math.hypot(naive[0] - truth[0], naive[1] - truth[1])
    err_rob = math.hypot(fus.x[0] - truth[0], fus.x[1] - truth[1])
    print(f"  真值={truth}，故障传感器=lidar（偏置 +3.5,-2.5）")
    print(f"  朴素均值误差={err_naive:.3f}；鲁棒融合误差={err_rob:.3f}")
    print(f"  inliers={fus.inliers} rejected={fus.rejected} "
          f"trusted={fus.trusted} conf={fus.confidence:.3f} "
          f"radius={fus.uncertainty_radius:.3f}")

    belief = TerrainBelief(terrains)
    obs = {r.modality: r.terrain_feature for r in readings}
    post = belief.update(obs, {r.modality: (1.0 if r.modality in fus.inliers else 0.05)
                               for r in readings})
    print(f"  地形后验={ {k: round(v, 3) for k, v in post.items()} } "
          f"most_likely={belief.most_likely()} "
          f"credible_set={belief.credible_set()} entropy={belief.entropy():.3f}")

    bad = ok_readings(truth, terrains["mud"])
    bad[0] = SensorReading("vision", (5.0, 5.0), ((0.12, 0.0), (0.0, 0.12)), 0.7)
    bad[1] = SensorReading("lidar", (5.1, 5.2), ((0.08, 0.0), (0.0, 0.08)), 0.7)
    fus_bad = robust_fuse(bad, {m: 1.3 for m in
                                ("vision", "lidar", "imu", "tactile")})
    print(f"  2 健康 + 2 故障 → inliers={fus_bad.inliers} "
          f"trusted={fus_bad.trusted}（应 False → 拒绝行动/重观测）")


def demo_budget() -> None:
    print()
    print("=" * 72)
    print("[Demo 2] 地形可信集鲁棒预算 vs 名义预算 + 地形自适应分块")
    terrains = build_terrains()
    prior = {"paved": 0.05, "gravel": 0.40, "mud": 0.50, "stairs": 0.05}
    belief = TerrainBelief(terrains, prior)
    specs = [("approach", "approach", 1.0), ("grasp", "grasp", 1.0),
             ("carry", "carry", 2.0), ("place", "place", 1.0),
             ("handoff", "handoff", 1.0)]
    chunks = [Chunk(n, t, s) for n, t, s in specs]
    print(f"  地形后验={ {k: round(v, 3) for k, v in belief.posterior.items()} } "
          f"credible={belief.credible_set()}")

    for target in (0.88, 0.89):
        budget = ReliabilityBudget(target=target)
        robust_map = {c.name: robust_chunk_r(c, belief) for c in chunks}
        nom_map = {c.name: sum(belief.posterior[t] *
                               chunk_r(c, t) for t in belief.posterior)
                   for c in chunks}
        a_r, f_r, u_r, B = budget.allocate(chunks, robust_map)
        a_n, f_n, u_n, _ = budget.allocate(chunks, nom_map)
        print(f"  target={target:.2f} B={B:.4f} | "
              f"名义: feasible={f_n} usage={u_n:.4f} alloc={list(a_n.values())} | "
              f"鲁棒: feasible={f_r} usage={u_r:.4f} alloc={list(a_r.values())}")

    split = adapt_chunking(chunks, belief)
    print(f"  分块：原始 {len(chunks)} 块 → 自适应 {len(split)} 块 "
          f"(carry span2 鲁棒 r={robust_chunk_r(chunks[2], belief):.4f} < 0.80)")
    bmap_raw = {c.name: robust_chunk_r(c, belief) for c in chunks}
    bmap_split = {c.name: robust_chunk_r(c, belief) for c in split}
    budget = ReliabilityBudget(0.88)
    _, f1, u1, _ = budget.allocate(chunks, bmap_raw)
    _, f2, u2, _ = budget.allocate(split, bmap_split, max_n=3)
    print(f"  分块前 usage={u1:.4f} feasible={f1}；分块后 usage={u2:.4f} "
          f"feasible={f2}（每半块可独立重试，预算更省）")


def demo_strategy() -> None:
    print()
    print("=" * 72)
    print("[Demo 3] 地形自适应策略选择 + 切换迟滞")
    terrains = build_terrains()
    belief = TerrainBelief(terrains)
    adapter = StrategyAdapter(build_strategies())
    seq = ["paved", "paved", "gravel", "gravel", "mud", "gravel", "mud", "mud"]
    cur: Optional[str] = None
    switches_h = 0
    choices = []
    for t in seq:
        belief.posterior = {k: (0.80 if k == t else 0.20 / 3) for k in terrains}
        s, margin, ok = adapter.choose(belief, cur, req_margin=0.65,
                                       hysteresis=0.15)
        if s.name != cur:
            switches_h += 1
        cur = s.name
        choices.append((t, s.name, round(margin, 2), round(s.speed_cap, 2), ok))
    cur_g: Optional[str] = None
    switches_g = 0
    for t in seq:
        belief.posterior = {k: (0.80 if k == t else 0.20 / 3) for k in terrains}
        cs = belief.credible_set()
        candidates = [s for s in adapter.strategies.values()
                      if min(s.margins[x] for x in cs) >= 0.65]
        best = min(candidates,
                   key=lambda s: sum(belief.posterior[x] * s.costs[x] for x in cs))
        if best.name != cur_g:
            switches_g += 1
        cur_g = best.name
    for rec in choices:
        print(f"  地形={rec[0]:<7s} → 策略={rec[1]:<16s} "
              f"worst_margin={rec[2]:.2f} speed={rec[3]:.2f} feasible={rec[4]}")
    print(f"  策略切换次数：无迟滞={switches_g} → 有迟滞={switches_h}")


def demo_ethics() -> None:
    print()
    print("=" * 72)
    print("[Demo 4] 保守伦理硬谓词：点估计通过 ≠ 可安全放行")
    audit = AuditLog()
    reviewer = EthicsReviewer(build_ethics_rules(), audit)
    point = {"human_prob": 0.02, "human_prob_radius": 0.10,
             "consent_confirmed": False, "speed_radius": 0.08}
    ctx = conservative_context(point, speed_cap=0.45, sensor_radius=0.2)
    v1 = reviewer.review("grasp", ctx, point_ctx=point)
    print(f"  点 p_human=0.02（看似安全）→ 保守 human_possible="
          f"{ctx['human_possible']} → {v1.level}/{v1.decision} rules={v1.rule_ids}")

    point2 = dict(point, consent_confirmed=True)
    ctx2 = conservative_context(point2, speed_cap=0.45, sensor_radius=0.2)
    v2 = reviewer.review("handoff", ctx2, point_ctx=point2)
    print(f"  已获同意 → {v2.level}/{v2.decision} rules={v2.rule_ids}")

    point3 = {"fragile_prob": 0.02, "fragile_prob_radius": 0.10,
              "speed_radius": 0.10}
    ctx3 = conservative_context(point3, speed_cap=0.50, sensor_radius=0.2)
    v3 = reviewer.review("carry", ctx3, point_ctx=point3)
    print(f"  易碎可能 + speed_upper={ctx3['speed_upper']:.2f}>0.6 → "
          f"{v3.level}/{v3.decision} rules={v3.rule_ids}")
    ctx3_slow = conservative_context(point3, speed_cap=0.35, sensor_radius=0.2)
    v4 = reviewer.review("carry", ctx3_slow, point_ctx=point3)
    print(f"  降速后 speed_upper={ctx3_slow['speed_upper']:.2f} → "
          f"{v4.level}/{v4.decision}")
    print(f"  审计链未篡改 verify={audit.verify()}")
    audit.tamper_last("decision", "BLOCK")
    print(f"  审计链篡改后 verify={audit.verify()}")


def demo_episode() -> None:
    print()
    print("=" * 72)
    print("[Demo 5] STAF-EMBC 端到端：融合→地形→分块→预算→策略→伦理→FMEA→审计")
    ctrl = STAFController(target_reliability=0.88)
    terrains = ctrl.terrains
    readings = ok_readings((1.0, 2.0), terrains["mud"], faulty="lidar")
    fus = ctrl.observe(readings)
    print(f"  融合 trusted={fus.trusted} rejected={fus.rejected} "
          f"terrain_top={ctrl.belief.most_likely()} "
          f"credible={ctrl.belief.credible_set()}")

    specs = [("approach", "approach", 1.0), ("grasp", "grasp", 1.0),
             ("carry", "carry", 2.0), ("place", "place", 1.0),
             ("handoff", "handoff", 1.0)]
    chunks = ctrl.plan(specs)
    print(f"  自适应分块={[c.name for c in chunks]}")
    print(f"  鲁棒预算 feasible={ctrl.budget_feasible} "
          f"usage={ctrl.budget_usage:.4f} ≤ {ctrl.budget_budget:.4f} "
          f"alloc={ctrl.alloc}")

    ctx_by_type = {
        "approach": {},
        "grasp": {"fragile_prob": 0.02, "fragile_prob_radius": 0.10,
                  "speed_radius": 0.10},
        "carry": {"fragile_prob": 0.02, "fragile_prob_radius": 0.10,
                  "speed_radius": 0.10},
        "place": {"valuable_prob": 0.02, "valuable_prob_radius": 0.05,
                  "speed_radius": 0.10},
        "handoff": {"human_prob": 0.02, "human_prob_radius": 0.10,
                    "consent_confirmed": True, "speed_radius": 0.08},
    }
    for chunk in chunks:
        ctx = ctx_by_type.get(chunk.chunk_type, {})
        decision = ctrl.preflight(ctx)
        if chunk.chunk_type == "carry":
            fail = {**OK, "at_goal": False, "slip_detected": True}
            world = [fail, {**OK}]
        elif chunk.chunk_type == "grasp":
            world = [{**OK, "grip_ok": False, "slip_detected": True},
                     {**OK}]
        else:
            world = [{**OK}]
        trace = ctrl.execute_chunk(world)
        ctrl.advance()
        mit = ",".join(f"{m['mode']}->{m['action']}"
                       for m in trace["mitigations"]) or "-"
        print(f"  {chunk.name:<12s} 策略={chunk.strategy:<16s} "
              f"审查={chunk.review_level:<5s} 决策={decision.kind:<4s} "
              f"尝试={trace['attempts']} 缓解=[{mit}] passed={trace['passed']}")

    n_pass = sum(1 for c in chunks if c.passed)
    print(f"  块通过={n_pass}/{len(chunks)}；审计条数={len(ctrl.audit.records)}；"
          f"审计链完整={ctrl.audit.verify()}；"
          f"痛点Top={ctrl.pain.top(2)}")
    print("=" * 72)


def demo() -> None:
    demo_fusion()
    demo_budget()
    demo_strategy()
    demo_ethics()
    demo_episode()


if __name__ == "__main__":
    demo()
