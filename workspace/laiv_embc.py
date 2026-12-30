#!/usr/bin/env python3
"""LAIV-EMBC: Latency-Aware Innovation Validation for Embodied Multi-modal
Behavioral Control.

承袭第 4 轮 ERIM-EMBC（可靠性预算/FMEA、伦理三级审查、哈希链审计、痛点挖掘），
本轮把「通信延迟」与「创新点」耦合起来：
  1. 延迟画像 + 信息年龄（AoI）新鲜度门；
  2. 延迟痛点（stale_obs / comm_loss / ask_timeout）进入痛点统计；
  3. 创新候选显式携带「延迟杠杆」并在评分中占权重；
  4. 延迟到达的 A/B 结果用 anytime-valid e-process 验证（Ville 界，允许可选停止）；
  5. 延迟/分批调度（在 RTT 与证据新鲜度间取最优批大小）；
  6. 异步审计使用哈希 DAG，支持边云弱网合并与篡改检测。

零第三方依赖：python laiv_embc.py
"""
from __future__ import annotations

import copy
import hashlib
import heapq
import json
import math
import random
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple


# ==================== 1. 通信延迟画像与 AoI ====================


class LatencyProfile:
    """经验 RTT 分布：分位数水位线、均值与批调度所需统计量。"""

    def __init__(self, samples_ms: Optional[List[float]] = None) -> None:
        self.samples_ms: List[float] = sorted(samples_ms or [])

    def add(self, rtt_ms: float) -> None:
        self.samples_ms.append(rtt_ms)
        self.samples_ms.sort()

    def mean(self) -> float:
        return sum(self.samples_ms) / len(self.samples_ms) if self.samples_ms else 0.0

    def quantile(self, q: float) -> float:
        if not self.samples_ms:
            return 0.0
        q = min(1.0, max(0.0, q))
        idx = min(len(self.samples_ms) - 1,
                  max(0, math.ceil(q * len(self.samples_ms)) - 1))
        return self.samples_ms[idx]

    def watermark(self, q: float = 0.95) -> float:
        return self.quantile(q)

    def sample(self, rng: random.Random) -> float:
        return rng.choice(self.samples_ms) if self.samples_ms else 0.0


class AoITracker:
    """Age of Information：AoI(t) = t - 最近一次观测的时间戳；
    乱序/迟到消息用 max 时间戳更新，防止旧包把 AoI 拉回。"""

    def __init__(self) -> None:
        self.last_stamp: Dict[str, float] = {}

    def observe(self, key: str, stamp: float) -> None:
        prev = self.last_stamp.get(key, float("-inf"))
        self.last_stamp[key] = max(prev, stamp)

    def age(self, key: str, now: float) -> float:
        if key not in self.last_stamp:
            return float("inf")
        return max(0.0, now - self.last_stamp[key])

    def fresh(self, key: str, now: float, freshness: float) -> bool:
        return self.age(key, now) <= freshness

    def gate(self, key: str, now: float, freshness: float) -> Tuple[bool, float]:
        a = self.age(key, now)
        return a <= freshness, a


# ==================== 2. 异步审计：哈希 DAG（支持弱网分叉合并） ====================


class AsyncAuditDAG:
    """异步哈希 DAG 审计。节点记录 parents（可为多个当前 tip），
    合并两个分叉后再 append 会自动产生引用两个 tip 的合并节点。"""

    def __init__(self, origin: str = "robot") -> None:
        self.origin = origin
        self.records: List[Dict[str, Any]] = []
        self.by_hash: Dict[str, Dict[str, Any]] = {}
        self.tips: set = set()
        self.lamport = 0
        g = {"origin": origin, "lamport": 0, "event": "genesis",
             "payload": {}, "reviewer": "system", "parents": []}
        g["hash"] = self._digest(g)
        self._insert(g)

    @staticmethod
    def _digest(rec: Dict[str, Any]) -> str:
        body = {k: rec[k] for k in
                ("origin", "lamport", "event", "payload", "reviewer", "parents")}
        return hashlib.sha256(json.dumps(
            body, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()

    def _insert(self, rec: Dict[str, Any]) -> None:
        self.records.append(rec)
        self.by_hash[rec["hash"]] = rec

    def append(self, event: str, payload: Dict[str, Any],
               reviewer: str = "system", origin: Optional[str] = None) -> str:
        self.lamport += 1
        parents = sorted(self.tips) if self.tips else []
        rec = {"origin": origin or self.origin, "lamport": self.lamport,
               "event": event, "payload": payload, "reviewer": reviewer,
               "parents": parents}
        rec["hash"] = self._digest(rec)
        self._insert(rec)
        self.tips = {rec["hash"]}
        return rec["hash"]

    def merge(self, other: "AsyncAuditDAG") -> bool:
        for rec in other.records:
            h = rec["hash"]
            if h in self.by_hash:
                continue
            if self._digest(rec) != h:
                return False
            if any(p not in self.by_hash for p in rec["parents"]):
                return False
            self._insert(copy.deepcopy(rec))
            self.lamport = max(self.lamport, int(rec.get("lamport", 0)))
        parent_set = {p for r in self.records for p in r["parents"]}
        self.tips = {r["hash"] for r in self.records if r["hash"] not in parent_set}
        return True

    def verify(self) -> bool:
        for rec in self.records:
            if self._digest(rec) != rec["hash"]:
                return False
            if any(p not in self.by_hash for p in rec["parents"]):
                return False
        return True

    def tamper(self, h: str, key: str, value: Any) -> None:
        if h in self.by_hash:
            self.by_hash[h]["payload"][key] = value


# ==================== 3. 延迟痛点 + 延迟感知创新挖掘 ====================


@dataclass
class Material:
    name: str
    kind: str
    energy: float
    risk: float
    fto: bool
    applies_to: set
    comm_rounds: float = 1.0        # 使用该材料/策略所需远程通信轮数
    status: str = "verified"


@dataclass
class InnovationCandidate:
    design: str
    pain_key: str
    risk_tier: str                  # normal / safety_critical
    score: float
    fto_margin: float
    novelty: float
    latency_leverage: float
    expected_comm_rounds: float
    status: str = "screened"        # screened/shadow/verified/rejected/deferred


class PainPointTracker:
    """痛点键扩展为 chunk_type:mode；mode 含延迟类 stale_obs/comm_loss/ask_timeout。"""

    def __init__(self) -> None:
        self.counts: Dict[str, float] = {}

    def record(self, key: str, weight: float = 1.0) -> None:
        self.counts[key] = self.counts.get(key, 0.0) + weight

    def top(self, k: int = 3) -> List[Tuple[str, float]]:
        return sorted(self.counts.items(), key=lambda x: -x[1])[:k]


class LatencyAwareMiner:
    """score = relief - 0.3*cost + 0.4*novelty + 0.35*latency_leverage。
    FTO 余量 >= m_min 是硬门槛；延迟杠杆用候选平均 comm_rounds 相对基线的减少量估计。"""

    GAIN = {"slip": 0.6, "overgrip": 0.5, "drop": 0.55,
            "mislocalize": 0.4, "path_blocked": 0.3, "comm_loss": 0.35,
            "stale_obs": 0.45, "ask_timeout": 0.4, "ethics_block": 0.4,
            "generic": 0.3}
    SAFETY_MODES = {"slip", "overgrip", "drop", "ethics_block"}
    CONTACT_TYPES = {"grasp", "handoff", "place"}

    def __init__(self, material_lib: Dict[str, Material], pain: PainPointTracker,
                 fto_margin_fn: Optional[Callable[[str], float]] = None,
                 m_min: float = 0.3, baseline_comm_rounds: float = 1.0,
                 lam_latency: float = 0.35) -> None:
        self.material_lib = material_lib
        self.pain = pain
        self.fto_margin_fn = fto_margin_fn or (lambda name: 0.8)
        self.m_min = m_min
        self.baseline_comm_rounds = baseline_comm_rounds
        self.lam_latency = lam_latency

    @staticmethod
    def _features(m: Material) -> List[float]:
        return [m.energy, m.risk, 0.0 if m.fto else 1.0,
                len(m.applies_to) / 4.0]

    def _novelty(self, combo: Tuple[str, ...]) -> float:
        k = max(1, len(combo))
        v = [sum(self._features(self.material_lib[n])[i] for n in combo) / k
             for i in range(4)]
        dmin = float("inf")
        for name, m in self.material_lib.items():
            if name in combo:
                continue
            u = self._features(m)
            dmin = min(dmin, math.sqrt(sum((a - b) ** 2 for a, b in zip(u, v))))
        return 0.0 if dmin == float("inf") else max(0.0, dmin)

    def mine(self, pain_key: str, n_candidates: int = 3) -> List[InnovationCandidate]:
        ctype = pain_key.split(":")[0]
        mode = pain_key.split(":")[1] if ":" in pain_key else "generic"
        pool = [m for m in self.material_lib.values()
                if m.fto and (ctype in m.applies_to or "any" in m.applies_to)]
        combos: List[Tuple[str, ...]] = [(m.name,) for m in pool]
        combos += [(a.name, b.name) for i, a in enumerate(pool)
                   for b in pool[i + 1:]]
        out: List[InnovationCandidate] = []
        for combo in combos:
            fto_margin = min(self.fto_margin_fn(n) for n in combo)
            if fto_margin < self.m_min:
                continue
            cost = sum(self.material_lib[n].energy + self.material_lib[n].risk
                       for n in combo)
            relief = self.GAIN.get(mode, 0.3) * (1.0 + 0.3 * (len(combo) - 1))
            novelty = self._novelty(combo)
            exp_comm = sum(self.material_lib[n].comm_rounds for n in combo) / len(combo)
            lev = max(0.0, min(1.0, 1.0 - exp_comm / self.baseline_comm_rounds))
            risk_tier = "safety_critical" if mode in self.SAFETY_MODES else "normal"
            score = (relief - 0.3 * cost + 0.4 * novelty + self.lam_latency * lev)
            out.append(InnovationCandidate(
                design="+".join(combo), pain_key=pain_key, risk_tier=risk_tier,
                score=round(score, 3), fto_margin=round(fto_margin, 3),
                novelty=round(novelty, 3), latency_leverage=round(lev, 3),
                expected_comm_rounds=round(exp_comm, 3)))
        out.sort(key=lambda c: -c.score)
        return out[:n_candidates]


# ==================== 4. 延迟反馈 e-process 验证门 ====================


class DelayedBernoulliEProcess:
    """检验 H0: p <= p_ref（p_ref = baseline + tau） vs H1: p >= p_alt。
    对 Bernoulli 单边复合原假设，单调似然比使逐观测 LR 为 e-value；
    乘积为 e-process，任意到达时刻可选停止，Ville 界 P(∃n E_n >= 1/a) <= a。
    观测可带到达延迟：只有到达的时刻才并入 e-value。"""

    def __init__(self, p_ref: float, p_alt: float, alpha: float = 0.05) -> None:
        assert 0.0 < p_ref < p_alt < 1.0
        self.p_ref, self.p_alt, self.alpha = p_ref, p_alt, alpha
        self.pending: List[Tuple[float, int]] = []   # (arrival, outcome)
        self.log_e = 0.0
        self.n = 0
        self.history: List[Tuple[float, float, int]] = []

    def submit(self, outcome: int, arrival: float) -> None:
        heapq.heappush(self.pending, (arrival, int(outcome)))

    def update(self, now: float) -> float:
        while self.pending and self.pending[0][0] <= now:
            arrival, x = heapq.heappop(self.pending)
            if x == 1:
                self.log_e += math.log(self.p_alt / self.p_ref)
            else:
                self.log_e += math.log((1.0 - self.p_alt) / (1.0 - self.p_ref))
            self.n += 1
            self.history.append((now, self.log_e, self.n))
        return self.e_value()

    def log_threshold(self) -> float:
        return math.log(1.0 / self.alpha)

    def e_value(self) -> float:
        return math.exp(min(self.log_e, 700.0))

    def promoted(self, min_samples: int = 20) -> bool:
        return self.n >= min_samples and self.log_e >= self.log_threshold()


class ValidationGate:
    """把 e-process 裁决与不可旁路约束合流：
    FTO/伦理硬门槛不因延迟降低；safety_critical 必须远程验证 + 人工批准，
    人工不可达时 DEFER 而非偷跑。"""

    def __init__(self, alpha: float = 0.05, tau: float = 0.05,
                 mde: float = 0.10, min_samples: int = 20) -> None:
        self.alpha, self.tau, self.mde = alpha, tau, mde
        self.min_samples = min_samples

    def new_test(self, p_baseline: float) -> DelayedBernoulliEProcess:
        p_ref = min(0.999, p_baseline + self.tau)
        p_alt = min(0.9999, p_ref + self.mde)
        return DelayedBernoulliEProcess(p_ref, p_alt, self.alpha)

    def screen(self, cand: InnovationCandidate, allow_shadow: bool = True) -> str:
        if not allow_shadow or cand.risk_tier == "safety_critical":
            cand.status = "screened"
            return cand.status
        cand.status = "shadow"          # 仅影子执行，不驱动物理动作
        return cand.status

    def finalize(self, cand: InnovationCandidate, test: DelayedBernoulliEProcess,
                 fto_ok: bool, ethics_ok: bool,
                 human_approved: Optional[bool] = None,
                 ttl_ok: bool = True) -> str:
        if not fto_ok or not ethics_ok:
            cand.status = "rejected"
            return cand.status
        if not ttl_ok:
            cand.status = "rejected"
            return cand.status
        if cand.risk_tier == "safety_critical":
            if human_approved is False:
                cand.status = "deferred"
                return cand.status
            if human_approved is not True:
                cand.status = "deferred"
                return cand.status
            if not test.promoted(self.min_samples):
                cand.status = "deferred"
                return cand.status
        if test.promoted(self.min_samples):
            cand.status = "verified"
        else:
            cand.status = "rejected" if test.n >= self.min_samples else "shadow"
        return cand.status


class LatencyAwareScheduler:
    """选择远程验证批大小 B：最小化
       ceil(m/B)*(E[RTT] + B*tx) + w*(B-1)/2*interval
    约束：首批证据到达时的年龄 (B-1)/2*interval + E[RTT] <= freshness。
    """

    def __init__(self, profile: LatencyProfile,
                 tx_per_sample: float = 0.01,
                 sample_interval: float = 0.05,
                 staleness_weight: float = 0.5) -> None:
        self.profile = profile
        self.tx = tx_per_sample
        self.interval = sample_interval
        self.w = staleness_weight

    def choose(self, m: int, freshness: float) -> Tuple[int, float]:
        mean_rtt = self.profile.mean() / 1000.0
        best_B, best_cost = 1, float("inf")
        for B in range(1, m + 1):
            batches = math.ceil(m / B)
            t_total = batches * (mean_rtt + B * self.tx)
            stale = (B - 1) / 2.0 * self.interval
            if stale + mean_rtt > freshness:
                continue
            cost = t_total + self.w * stale
            if cost < best_cost:
                best_B, best_cost = B, cost
        return best_B, best_cost


# ==================== 5. 集成：延迟感知创新闭环控制器 ====================


class LAIVController:
    def __init__(self, material_lib: Dict[str, Material],
                 profile: LatencyProfile, freshness_default: float = 0.30) -> None:
        self.materials = material_lib
        self.profile = profile
        self.freshness_default = freshness_default
        self.aoi = AoITracker()
        self.pain = PainPointTracker()
        self.miner = LatencyAwareMiner(material_lib, self.pain)
        self.gate = ValidationGate()
        self.scheduler = LatencyAwareScheduler(profile)
        self.audit = AsyncAuditDAG("robot")
        self.adopted: Dict[str, InnovationCandidate] = {}

    def observe(self, key: str, stamp: float) -> None:
        self.aoi.observe(key, stamp)
        self.audit.append("remote_observe", {"key": key, "stamp": stamp})

    def preflight_latency(self, key: str, now: float,
                          freshness: Optional[float] = None) -> str:
        F = self.freshness_default if freshness is None else freshness
        ok, age = self.aoi.gate(key, now, F)
        if ok:
            self.audit.append("freshness_pass", {"key": key, "age": round(age, 4)})
            return "ACT"
        self.pain.record(f"{key}:stale_obs", 1.0)
        self.audit.append("freshness_wait",
                          {"key": key, "age": round(age, 4), "F": F},
                          reviewer="safety_gate")
        return "WAIT"

    def record_failure(self, chunk_type: str, mode: str, weight: float = 1.0) -> None:
        self.pain.record(f"{chunk_type}:{mode}", weight)
        self.audit.append("failure_pain",
                          {"chunk_type": chunk_type, "mode": mode, "weight": weight})

    def mine_and_screen(self, top_k: int = 1) -> List[InnovationCandidate]:
        cands: List[InnovationCandidate] = []
        for key, _w in self.pain.top(top_k):
            for c in self.miner.mine(key):
                st = self.gate.screen(c)
                self.audit.append("innovation_screen", {
                    "design": c.design, "pain": key, "score": c.score,
                    "latency_leverage": c.latency_leverage,
                    "risk_tier": c.risk_tier, "status": st})
                cands.append(c)
        return cands

    def validate_remote(self, cand: InnovationCandidate, p_baseline: float,
                        p_true: float, n_samples: int, rng: random.Random,
                        freshness: float = 0.60, human_approved: Optional[bool] = None,
                        fto_ok: bool = True, ethics_ok: bool = True,
                        ttl_ok: bool = True) -> Dict[str, Any]:
        B, sched_cost = self.scheduler.choose(n_samples, freshness)
        batches = math.ceil(n_samples / B)
        test = self.gate.new_test(p_baseline)
        interval = self.scheduler.interval
        for i in range(n_samples):
            x = 1 if rng.random() < p_true else 0
            arrival = i * interval + self.profile.sample(rng) / 1000.0
            test.submit(x, arrival)
        # 逐到达事件推进（展示延迟反馈与可选停止）
        promo_at = None
        events = sorted(test.pending)
        for arrival, _x in events:
            test.update(arrival)
            if promo_at is None and test.promoted(self.gate.min_samples):
                promo_at = arrival
        final = self.gate.finalize(cand, test, fto_ok=fto_ok,
                                   ethics_ok=ethics_ok,
                                   human_approved=human_approved, ttl_ok=ttl_ok)
        self.audit.append("innovation_validation", {
            "design": cand.design, "batch_size": B, "batches": batches,
            "n": test.n, "log_e": round(test.log_e, 3),
            "status": final, "promo_at": promo_at,
            "risk_tier": cand.risk_tier})
        if final == "verified":
            self.adopted[cand.pain_key] = cand
        return {"batch_size": B, "batches": batches, "schedule_cost": round(sched_cost, 3),
                "log_e": round(test.log_e, 3), "e_value": round(test.e_value(), 3),
                "n": test.n, "promo_at": promo_at, "status": final,
                "certified_time": round(max(a for a, _ in events), 3) if events else 0.0}

    def expected_comm_rounds(self, pain_key: str) -> float:
        c = self.adopted.get(pain_key)
        return c.expected_comm_rounds if c else self.miner.baseline_comm_rounds


# ==================== 6. 演示与自检 ====================


def build_materials() -> Dict[str, Material]:
    return {
        "soft_gripper": Material("soft_gripper", "gripper", 0.4, 0.2, True,
                                 {"grasp", "handoff", "place", "any"}, 0.90),
        "hard_gripper": Material("hard_gripper", "gripper", 0.6, 0.4, True,
                                 {"grasp", "carry", "place", "any"}, 0.95),
        "magnetic_gripper": Material("magnetic_gripper", "gripper", 0.3, 0.3,
                                     False, {"carry", "place"}, 0.50),
        "low_impedance": Material("low_impedance", "impedance", 0.3, 0.2, True,
                                  {"grasp", "handoff", "place", "any"}, 0.80),
        "high_impedance": Material("high_impedance", "impedance", 0.5, 0.3,
                                   True, {"carry"}, 0.90),
        "edge_predictor": Material("edge_predictor", "compute", 0.55, 0.35,
                                   True, {"grasp", "handoff", "place", "any"}, 0.15),
    }


def demo() -> None:
    rng = random.Random(7)
    profile = LatencyProfile([40, 55, 70, 80, 100, 140, 210, 330])
    print("=" * 74)
    print("[Demo 1] 延迟画像 + AoI 新鲜度门 + 延迟感知批调度")
    print(f"  RTT mean={profile.mean():.1f}ms  p95={profile.watermark(0.95):.1f}ms")
    aoi = AoITracker()
    aoi.observe("grasp", 10.0)
    print(f"  AoI at t=10.4 for grasp: {aoi.age('grasp', 10.4):.2f}s "
          f"fresh(F=0.3)={aoi.fresh('grasp', 10.4, 0.3)}")
    sched = LatencyAwareScheduler(profile)
    B, cost = sched.choose(120, freshness=0.60)
    print(f"  n=120 样本、freshness=0.60s → 最优批大小 B={B}, "
          f"批数={math.ceil(120/B)}, 调度代价={cost:.3f}s (B=1 时≈"
          f"{120*(profile.mean()/1000+0.01):.2f}s)")

    print()
    print("=" * 74)
    print("[Demo 2] 延迟痛点 + 延迟杠杆进入创新评分")
    mats = build_materials()
    ctrl = LAIVController(mats, profile)
    ctrl.record_failure("grasp", "comm_loss", weight=3.0)
    ctrl.record_failure("grasp", "stale_obs", weight=1.0)
    cands = ctrl.mine_and_screen(top_k=1)
    for c in cands:
        print(f"  候选 {c.design:<36s} score={c.score:<6.3f} "
              f"lev={c.latency_leverage:.2f} comm={c.expected_comm_rounds:.2f} "
              f"tier={c.risk_tier} status={c.status}")
    # 消融：去掉延迟杠杆
    miner_no_lev = LatencyAwareMiner(mats, ctrl.pain, lam_latency=0.0)
    top_no_lev = miner_no_lev.mine("grasp:comm_loss", n_candidates=1)[0]
    print(f"  消融(无延迟杠杆) top={top_no_lev.design} "
          f"score={top_no_lev.score:.3f} → 延迟感知 top={cands[0].design}")

    print()
    print("=" * 74)
    print("[Demo 3] 延迟到达反馈的 anytime-valid e-process 验证门")
    cand = cands[0]
    res = ctrl.validate_remote(cand, p_baseline=0.70, p_true=0.84,
                               n_samples=240, rng=rng, freshness=0.60,
                               human_approved=True)
    print(f"  design={cand.design} B={res['batch_size']} batches={res['batches']} "
          f"n={res['n']} log_e={res['log_e']} status={res['status']}")
    print(f"  首次越过 1/α 的到达时刻={res['promo_at']}s；"
          f"全部证据到达时刻={res['certified_time']}s")
    # 原假设下不应误升（p=0.70 <= p_ref=0.75）
    null_fp = 0
    for s in range(200):
        r = random.Random(1000 + s)
        t = ctrl.gate.new_test(0.70)
        for i in range(240):
            t.submit(1 if r.random() < 0.70 else 0, i * 0.05 + profile.sample(r) / 1000)
        for arrival, _ in sorted(t.pending):
            t.update(arrival)
        null_fp += int(t.promoted(20))
    print(f"  原假设 p=0.70 下 200 次模拟误升率={null_fp/200:.3f} ≤ α=0.05")

    print()
    print("=" * 74)
    print("[Demo 4] safety_critical 候选：e 值通过也不能绕过人工/DEFER")
    ctrl2 = LAIVController(build_materials(), profile)
    ctrl2.record_failure("grasp", "slip", weight=3.0)
    sc = ctrl2.mine_and_screen(top_k=1)[0]
    print(f"  候选 {sc.design} risk_tier={sc.risk_tier} "
          f"screen_status={sc.status} (不进入影子执行)")
    r_defer = ctrl2.validate_remote(sc, 0.70, 0.88, 240, random.Random(11),
                                    human_approved=None)
    r_ok = ctrl2.validate_remote(sc, 0.70, 0.88, 240, random.Random(11),
                                 human_approved=True)
    print(f"  人工未批准: status={r_defer['status']} (e 值={r_defer['e_value']})；"
          f"人工批准: status={r_ok['status']}")

    print()
    print("=" * 74)
    print("[Demo 5] 延迟闭环效应 + 异步哈希 DAG 审计合并/篡改检测")
    before = ctrl.miner.baseline_comm_rounds
    after = ctrl.adopted["grasp:comm_loss"].expected_comm_rounds
    print(f"  采纳创新后 grasp:comm_loss 期望通信轮数 {before:.2f} → {after:.2f} "
          f"(延迟暴露降低 {(1-after/before)*100:.1f}%)")
    # 边云弱网分叉：云端节点独立 append，再合并
    cloud = AsyncAuditDAG("cloud")
    # 把 genesis 同步给 cloud（实际系统用同一创世块）
    cloud.records = [copy.deepcopy(ctrl.audit.records[0])]
    cloud.by_hash = {cloud.records[0]["hash"]: cloud.records[0]}
    cloud.tips = {cloud.records[0]["hash"]}
    cloud.append("innovation_audit_review",
                 {"design": ctrl.adopted["grasp:comm_loss"].design},
                 reviewer="cloud:human", origin="cloud")
    ok_merge = ctrl.audit.merge(cloud)
    ctrl.audit.append("merge_ack", {"cloud_tip": sorted(cloud.tips)[0][:12]})
    print(f"  merge_ok={ok_merge} 节点数={len(ctrl.audit.records)} "
          f"verify={ctrl.audit.verify()} 环数(lamport)={ctrl.audit.lamport}")
    victim = ctrl.audit.records[-2]["hash"]
    ctrl.audit.tamper(victim, "design", "FAKE")
    print(f"  篡改中间节点 payload 后 verify={ctrl.audit.verify()}")
    print("=" * 74)


if __name__ == "__main__":
    demo()
