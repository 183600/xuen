#!/usr/bin/env python3
"""CMFC-EMBC: Cooperative Multi-modal Fusion Controller for Embodied tasks.

承袭第 4 轮 ERIM-EMBC 的可信块生命周期（可靠性预算、伦理审查、哈希链审计），
本轮引入两个新机制：
  1) 时效感知的多模态融合 + 冲突门 + 延迟约束下的模态调度（定义 16/17）；
  2) 多智能体协同契约（角色、一致性、分离屏障）+ 共因可靠性预算（定义 18/19）。

零第三方依赖，`python cmfc_embc.py` 直接运行并通过全部自检。
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple


# ==================== 0. 承袭：哈希链审计（第 4 轮定义 12） ====================

class AuditLog:
    """append-only SHA-256 哈希链审计日志。"""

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


# ==================== 1. 时效感知多模态融合（定义 16） ====================

@dataclass
class ModalityReading:
    """一个模态对某标量状态量的读数。
    var: 传感器固有方差；timestamp: 采样时刻；latency: 传输/计算延迟。"""
    name: str
    value: float
    var: float
    timestamp: float
    latency: float = 0.0


@dataclass
class FusionResult:
    value: float
    var: float
    precision: float
    conflict: bool
    max_z: float
    used: List[str]
    fallback: Optional[str] = None

    @property
    def std(self) -> float:
        return math.sqrt(max(self.var, 1e-12))


class FusionEngine:
    """时效方差膨胀 + 相关性保守膨胀 + 一致性冲突门。

    σ̃_i² = σ_i²(1 + α·age_i) + (β·age_i)²
    w_i = 1/σ̃_i², K_eff = (Σw)²/Σw²
    V = (1 + ρ̄·(K_eff - 1)) / Σw      (相关性使方差保守膨胀)
    conflict iff max_{i≠j} |v_i - v_j| / sqrt(σ̃_i²+σ̃_j²) > z_gate
    """

    def __init__(self, staleness_alpha: float = 0.15,
                 staleness_beta: float = 0.01,
                 corr: float = 0.15, z_gate: float = 2.0):
        self.alpha = staleness_alpha
        self.beta = staleness_beta
        self.corr = corr
        self.z_gate = z_gate

    def effective_var(self, r: ModalityReading, t: float) -> float:
        age = max(0.0, t - r.timestamp)
        return r.var * (1.0 + self.alpha * age) + (self.beta * age) ** 2

    def fuse(self, readings: List[ModalityReading], t: float) -> FusionResult:
        avail = [r for r in readings if r.var > 0.0]
        if not avail:
            return FusionResult(0.0, 1e9, 0.0, False, 0.0, [])
        vars_ = [self.effective_var(r, t) for r in avail]
        ws = [1.0 / v for v in vars_]
        sw = sum(ws)
        val = sum(w * r.value for w, r in zip(ws, avail)) / sw
        k_eff = (sw * sw) / sum(w * w for w in ws)
        var = (1.0 + self.corr * max(0.0, k_eff - 1.0)) / sw
        max_z = 0.0
        for i in range(len(avail)):
            for j in range(i + 1, len(avail)):
                z = abs(avail[i].value - avail[j].value) / math.sqrt(
                    vars_[i] + vars_[j])
                max_z = max(max_z, z)
        conflict = max_z > self.z_gate
        fallback = None
        if conflict:
            # 冲突时不允许静默平均：退回最高时效精度的单模态，并标记需复观测
            best_i = min(range(len(avail)), key=lambda i: vars_[i])
            fallback = avail[best_i].name
            val = avail[best_i].value
            var = vars_[best_i] * 2.0
        return FusionResult(round(val, 4), round(var, 6), round(1.0 / var, 3),
                            conflict, round(max_z, 3),
                            [r.name for r in avail], fallback)


# ==================== 2. 延迟约束模态调度（定义 17） ====================

@dataclass
class ModalitySpec:
    name: str
    latency: float
    expected_precision: float


class ModalityScheduler:
    """在延迟预算内按 信息增益/延迟 贪心选模态子集（次模贪心）。"""

    def __init__(self, prior_precision: float = 4.0):
        self.prior_precision = prior_precision

    def schedule(self, specs: List[ModalitySpec], deadline: float
                 ) -> Tuple[List[str], float, float]:
        remaining = deadline
        chosen: List[str] = []
        w_cur = self.prior_precision
        gain_total = 0.0
        pool = list(specs)
        while True:
            best = None
            best_ratio = 0.0
            for s in pool:
                if s.latency > remaining + 1e-12:
                    continue
                gain = 0.5 * math.log(1.0 + s.expected_precision / w_cur)
                ratio = gain / max(s.latency, 1e-9)
                if ratio > best_ratio:
                    best, best_ratio, best_gain = s, ratio, gain
            if best is None:
                break
            chosen.append(best.name)
            remaining -= best.latency
            w_cur += best.expected_precision
            gain_total += best_gain
            pool.remove(best)
        return chosen, round(gain_total, 4), round(remaining, 4)


# ==================== 3. 协同契约 + 一致性 + 分离屏障（定义 18） ====================

@dataclass
class AgentBelief:
    name: str
    value: float          # 对共享对象状态的融合估计
    precision: float      # 融合精度 1/var
    x: float              # 平面位置（用于分离屏障）
    y: float


@dataclass
class CooperativeContract:
    chunk: str
    agents: List[str]
    leader: str
    consensus_eps: float = 0.03
    max_skew: float = 0.10
    sep_min: float = 0.30
    roles: Dict[str, str] = field(default_factory=dict)


@dataclass
class CoopVerdict:
    ok: bool
    reason: str
    consensus_value: float
    consensus_err: float
    min_sep: float
    iterations: int
    role_changed: Optional[str] = None


class CooperativeCoordinator:
    """加权一致性协商 + 分离屏障 + 角色重分配。

    x_a(k+1) = x_a(k) + η Σ_b W_ab (x_b(k) - x_a(k)), W_ab∝precision_b。
    仅当协商后 max_a |x_a - x*| ≤ consensus_eps 且最小间距 ≥ sep_min 才放行；
    否则可先尝试交换 leader 角色，仍失败则返回 not ok 交由上层降级/上抛。
    """

    def __init__(self, eta: float = 1.0, max_iters: int = 4):
        self.eta = eta
        self.max_iters = max_iters

    @staticmethod
    def _sep(beliefs: List[AgentBelief]) -> float:
        if len(beliefs) < 2:
            return float("inf")
        dmin = float("inf")
        for i in range(len(beliefs)):
            for j in range(i + 1, len(beliefs)):
                d = math.hypot(beliefs[i].x - beliefs[j].x,
                               beliefs[i].y - beliefs[j].y)
                dmin = min(dmin, d)
        return dmin

    def agree(self, beliefs: List[AgentBelief], contract: CooperativeContract,
              timestamps: Dict[str, float]) -> CoopVerdict:
        for attempt in range(2):
            vals = {b.name: b.value for b in beliefs}
            prec = {b.name: b.precision for b in beliefs}
            it = 0
            for it in range(1, self.max_iters + 1):
                new = {}
                for b in beliefs:
                    others = [o for o in beliefs if o.name != b.name]
                    sw = sum(prec[o.name] for o in others)
                    if sw <= 0:
                        new[b.name] = vals[b.name]
                        continue
                    pull = sum(prec[o.name] * vals[o.name] for o in others) / sw
                    new[b.name] = vals[b.name] + self.eta * 0.5 * (pull - vals[b.name])
                vals = new
                err = max(vals.values()) - min(vals.values())
                if err <= contract.consensus_eps:
                    break
            star = sum(prec[n] * vals[n] for n in vals) / max(
                1e-12, sum(prec.values()))
            err = max(abs(v - star) for v in vals.values())
            sep = self._sep(beliefs)
            ts = [timestamps.get(b.name, 0.0) for b in beliefs]
            skew = max(ts) - min(ts) if ts else 0.0
            if err <= contract.consensus_eps and sep >= contract.sep_min \
                    and skew <= contract.max_skew:
                return CoopVerdict(True, "ok", round(star, 4), round(err, 4),
                                   round(sep, 3), it)
            if attempt == 0:
                # 决策冲突/同步失败：轮换 leader 并要求重观测（角色重分配）
                old = contract.leader
                contract.leader = next(n for n in contract.agents if n != old)
                contract.roles = {a: ("leader" if a == contract.leader
                                      else "follower")
                                  for a in contract.agents}
                continue
            return CoopVerdict(False,
                               f"unresolved(err={err:.3f},sep={sep:.3f},skew={skew:.3f})",
                               round(star, 4), round(err, 4), round(sep, 3),
                               it, role_changed=contract.leader)
        return CoopVerdict(False, "unreachable", 0.0, 0.0, 0.0, 0)


# ==================== 4. 共因可靠性预算（定义 19） ====================

class CooperativeReliability:
    """把第 4 轮可靠性预算扩展到协同块：
    共因模型：P_joint = (1 - c) Π_i R_i，log 域 b_joint = -log(1-c) + Σ b_i。
    重试时有多样性重配置（换模态/换 leader），共因以 ρ_c^r 衰减。
    分配器在总预算内选择各协同块的重试次数。"""

    def __init__(self, target: float = 0.85, rho_c: float = 0.5,
                 retry_corr: float = 0.25):
        self.target = target
        self.rho_c = rho_c
        self.retry_corr = retry_corr

    def agent_rel(self, r: float, n: int) -> float:
        if r <= 0.0:
            return 0.0
        n_eff = n / (1.0 + (n - 1) * self.retry_corr)
        return 1.0 - (1.0 - r) ** n_eff

    def joint_rel(self, rs: List[float], c0: float, n: int) -> float:
        r_agent = 1.0
        for r in rs:
            r_agent *= self.agent_rel(r, n)
        c_eff = c0 * (self.rho_c ** (n - 1)) if n > 1 else c0
        return (1.0 - c_eff) * r_agent

    def allocate(self, blocks: List[Tuple[str, List[float], float]],
                 max_n: int = 3) -> Tuple[Dict[str, int], bool, float]:
        budget = -math.log(self.target)
        alloc = {name: 1 for name, _, _ in blocks}
        usage = sum(-math.log(max(1e-9, self.joint_rel(rs, c0, 1)))
                    for _, rs, c0 in blocks)
        cost_per_retry = {name: 1.0 for name, _, _ in blocks}
        while usage > budget:
            best, best_ratio = None, 0.0
            for name, rs, c0 in blocks:
                n = alloc[name]
                if n >= max_n:
                    continue
                b_now = -math.log(max(1e-9, self.joint_rel(rs, c0, n)))
                b_nxt = -math.log(max(1e-9, self.joint_rel(rs, c0, n + 1)))
                ratio = (b_now - b_nxt) / cost_per_retry[name]
                if ratio > best_ratio:
                    best, best_ratio, best_delta = (name, rs, c0), ratio, (b_now - b_nxt)
            if best is None:
                return alloc, False, round(usage, 4)
            alloc[best[0]] += 1
            usage -= best_delta
        return alloc, True, round(usage, 4)


# ==================== 5. 集成控制器：融合→协同→审计 ====================

@dataclass
class SensorFrame:
    t: float
    readings: List[ModalityReading]
    belief_x: float = 0.0
    belief_y: float = 0.0


@dataclass
class EpisodeResult:
    chunk: str
    used_modalities: List[str]
    fusion: Optional[FusionResult]
    coop: Optional[CoopVerdict]
    passed: bool
    reason: str
    retries: int = 0


class CMFCController:
    """单/多智能体协同块执行器：调度模态→融合→冲突处理→协同契约→审计。"""

    def __init__(self, audit: Optional[AuditLog] = None,
                 target: float = 0.85):
        self.audit = audit or AuditLog()
        self.fusion = FusionEngine()
        self.scheduler = ModalityScheduler()
        self.coordinator = CooperativeCoordinator()
        self.rel_budget = CooperativeReliability(target)

    def execute_block(self, contract: CooperativeContract,
                      frames: Dict[str, SensorFrame],
                      specs: List[ModalitySpec], deadline: float,
                      max_retries: int = 1,
                      reobserve: Optional[Callable[[str, int], Optional[FusionResult]]] = None
                      ) -> EpisodeResult:
        chosen, info_gain, slack = self.scheduler.schedule(specs, deadline)
        self.audit.append("modality_schedule", {
            "chunk": contract.chunk, "deadline": deadline, "chosen": chosen,
            "info_gain": info_gain, "slack": slack})
        last_reason = ""
        for attempt in range(1, max_retries + 2):
            beliefs: List[AgentBelief] = []
            last_fusion: Optional[FusionResult] = None
            timestamps: Dict[str, float] = {}
            conflict_any = False
            for name in contract.agents:
                fr = frames[name]
                readings = [r for r in fr.readings if r.name in chosen]
                fused = self.fusion.fuse(readings, fr.t)
                last_fusion = fused
                timestamps[name] = fr.t
                if fused.conflict:
                    conflict_any = True
                    self.audit.append("fusion_conflict", {
                        "chunk": contract.chunk, "agent": name,
                        "max_z": fused.max_z, "fallback": fused.fallback,
                        "attempt": attempt})
                    if reobserve is not None:
                        fix = reobserve(name, attempt)
                        if fix is not None and not fix.conflict:
                            fused = fix
                            conflict_any = False
                beliefs.append(AgentBelief(name, fused.value, fused.precision,
                                           fr.belief_x, fr.belief_y))
            if conflict_any:
                last_reason = "fusion_conflict"
                self.audit.append("chunk_retry", {
                    "chunk": contract.chunk, "attempt": attempt,
                    "reason": last_reason})
                continue
            coop = self.coordinator.agree(beliefs, contract, timestamps)
            self.audit.append("coop_verdict", {
                "chunk": contract.chunk, "leader": contract.leader,
                "ok": coop.ok, "reason": coop.reason,
                "consensus": coop.consensus_value,
                "err": coop.consensus_err, "sep": coop.min_sep,
                "roles": contract.roles, "attempt": attempt})
            if coop.ok:
                self.audit.append("chunk_result", {
                    "chunk": contract.chunk, "passed": True,
                    "leader": contract.leader, "attempt": attempt})
                return EpisodeResult(contract.chunk, chosen, last_fusion, coop,
                                     True, "ok", attempt - 1)
            last_reason = coop.reason
            self.audit.append("chunk_retry", {
                "chunk": contract.chunk, "attempt": attempt,
                "reason": last_reason})
        self.audit.append("chunk_escalate", {
            "chunk": contract.chunk, "reason": last_reason,
            "max_retries": max_retries})
        return EpisodeResult(contract.chunk, chosen, None, None, False,
                             last_reason, max_retries)


# ==================== 6. 自检与演示 ====================

def demo() -> None:
    print("=" * 72)
    print("[Demo 1] 时效感知融合 + 相关性保守方差 + 冲突门（定义 16）")
    engine = FusionEngine(corr=0.15, z_gate=2.0)
    rs = [ModalityReading("vision", 0.80, 0.04, 0.0),
          ModalityReading("tactile", 0.82, 0.01, 0.0),
          ModalityReading("proprio", 0.78, 0.02, 0.0)]
    fr = engine.fuse(rs, t=1.0)
    fr0 = engine.fuse(rs, t=0.0)
    print(f"  t=0: value={fr0.value:.4f} var={fr0.var:.6f} conflict={fr0.conflict}")
    print(f"  t=1: value={fr.value:.4f} var={fr.var:.6f} conflict={fr.conflict} "
          f"max_z={fr.max_z} fallback={fr.fallback}")
    print(f"  时效膨胀使方差 {fr0.var:.6f} -> {fr.var:.6f}（age=1s）")
    bad = [ModalityReading("vision", 0.30, 0.04, 0.0),
           ModalityReading("tactile", 0.82, 0.01, 0.0)]
    fb = engine.fuse(bad, t=0.0)
    print(f"  冲突帧: value={fb.value:.4f} conflict={fb.conflict} "
          f"max_z={fb.max_z} fallback={fb.fallback}")
    assert abs(fr0.value - 0.8057) < 1e-3 and not fr0.conflict
    assert fr.var > fr0.var
    assert fb.conflict and fb.fallback == "tactile"

    print()
    print("=" * 72)
    print("[Demo 2] 延迟约束模态调度：信息增益/延迟 贪心（定义 17）")
    sched = ModalityScheduler(prior_precision=4.0)
    specs = [ModalitySpec("vision", 0.05, 25.0),
             ModalitySpec("tactile", 0.03, 100.0),
             ModalitySpec("proprio", 0.01, 50.0),
             ModalitySpec("audio", 0.03, 5.0)]
    for dl in (0.06, 0.09):
        chosen, gain, slack = sched.schedule(specs, dl)
        print(f"  deadline={dl:.2f}s -> chosen={chosen} gain={gain} slack={slack}")
    c1, g1, _ = sched.schedule(specs, 0.06)
    c2, g2, _ = sched.schedule(specs, 0.09)
    assert c1 == ["proprio", "tactile"], c1
    assert set(c2) == {"proprio", "tactile", "vision"}, c2
    assert g2 > g1

    print()
    print("=" * 72)
    print("[Demo 3] 协同契约：加权一致 + 分离屏障 + 角色重分配（定义 18）")
    coord = CooperativeCoordinator()
    contract = CooperativeContract("coop_carry", ["A", "B"], "A",
                                   consensus_eps=0.03, max_skew=0.10,
                                   sep_min=0.30, roles={"A": "leader", "B": "follower"})
    beliefs = [AgentBelief("A", 0.60, 50.0, 0.0, 0.0),
               AgentBelief("B", 0.90, 100.0, 0.5, 0.0)]
    ts = {"A": 1.0, "B": 1.05}
    v = coord.agree(beliefs, contract, ts)
    print(f"  存在分歧但可协商: ok={v.ok} consensus={v.consensus_value} "
          f"err={v.consensus_err} sep={v.min_sep} iters={v.iterations}")
    assert v.ok and v.consensus_value > 0.70
    c_safe = CooperativeContract("coop_carry2", ["A", "B"], "A", sep_min=0.30)
    v_bad = coord.agree([AgentBelief("A", 0.8, 50.0, 0.0, 0.0),
                         AgentBelief("B", 0.8, 50.0, 0.2, 0.0)],
                        c_safe, {"A": 1.0, "B": 1.0})
    print(f"  分离屏障违规: ok={v_bad.ok} reason={v_bad.reason} sep={v_bad.min_sep}")
    assert not v_bad.ok

    print()
    print("=" * 72)
    print("[Demo 4] 共因可靠性预算：协同块 vs 独立块（定义 19）")
    rel = CooperativeReliability(target=0.85, rho_c=0.5)
    blocks = [("coop_approach", [0.92, 0.90], 0.02),
              ("coop_carry", [0.88, 0.86], 0.08),
              ("coop_place", [0.90, 0.89], 0.05)]
    base = [(-math.log(rel.joint_rel(rs, c, 1)), name, rs, c)
            for name, rs, c in blocks]
    usage1 = sum(b for b, *_ in base)
    alloc, feasible, usage = rel.allocate(blocks, max_n=3)
    print(f"  预算 B=-log(0.85)={-math.log(0.85):.4f}；一次尝试消耗={usage1:.4f}")
    print(f"  分配={alloc} feasible={feasible} usage={usage:.4f}")
    for name, rs, c in blocks:
        r1 = rel.joint_rel(rs, c, 1)
        r2 = rel.joint_rel(rs, c, 2)
        print(f"    {name:<14s} c0={c:.2f} R(1)={r1:.3f} R(2)={r2:.3f}")
    assert feasible and usage <= -math.log(0.85) + 1e-9
    assert alloc["coop_carry"] > alloc["coop_approach"]

    print()
    print("=" * 72)
    print("[Demo 5] 端到端协同回合：冲突复观测 + 连续融合 + 哈希链审计")
    ctrl = CMFCController()
    specs = [ModalitySpec("vision", 0.05, 25.0),
             ModalitySpec("tactile", 0.03, 100.0),
             ModalitySpec("proprio", 0.01, 50.0)]
    _chosen, _gain, _slack = ctrl.scheduler.schedule(specs, 0.09)
    frames = {
        "A": SensorFrame(1.0, [
            ModalityReading("vision", 0.80, 0.04, 1.0),
            ModalityReading("tactile", 0.82, 0.01, 1.0),
            ModalityReading("proprio", 0.78, 0.02, 1.0)], 0.0, 0.0),
        "B": SensorFrame(1.05, [
            ModalityReading("vision", 0.30, 0.04, 1.05),   # 遮挡导致冲突
            ModalityReading("tactile", 0.81, 0.01, 1.05),
            ModalityReading("proprio", 0.79, 0.02, 1.05)], 0.5, 0.0),
    }

    def reobserve(agent: str, attempt: int) -> Optional[FusionResult]:
        if agent == "B" and attempt == 1:
            fixed = [ModalityReading("vision", 0.80, 0.04, 1.10),
                     ModalityReading("tactile", 0.81, 0.01, 1.05)]
            return ctrl.fusion.fuse(fixed, 1.10)
        return None

    contract = CooperativeContract("coop_carry", ["A", "B"], "A",
                                   consensus_eps=0.03, max_skew=0.10,
                                   sep_min=0.30,
                                   roles={"A": "leader", "B": "follower"})
    res = ctrl.execute_block(contract, frames, specs, deadline=0.09,
                             max_retries=1, reobserve=reobserve)
    print(f"  chunk={res.chunk} passed={res.passed} retries={res.retries} "
          f"reason={res.reason}")
    print(f"  used_modalities={res.used_modalities} "
          f"coop_consensus={res.coop.consensus_value if res.coop else None}")
    print(f"  审计条数={len(ctrl.audit.records)} 链完整={ctrl.audit.verify()}")
    assert res.passed and res.retries == 0
    assert any(r["event"] == "fusion_conflict" for r in ctrl.audit.records)
    assert ctrl.audit.verify()
    ctrl.audit.tamper_last("passed", False)
    assert not ctrl.audit.verify()
    print(f"  篡改后链完整={ctrl.audit.verify()}（应为 False）")

    print()
    print("=" * 72)
    print("[Demo 6] 不可恢复冲突 → 预算耗尽 → 升级而非静默通过")
    ctrl2 = CMFCController()
    bad_frames = {
        "A": SensorFrame(1.0, [
            ModalityReading("vision", 0.30, 0.04, 1.0),
            ModalityReading("tactile", 0.82, 0.01, 1.0)], 0.0, 0.0),
        "B": SensorFrame(1.0, [
            ModalityReading("vision", 0.31, 0.04, 1.0),
            ModalityReading("tactile", 0.81, 0.01, 1.0)], 0.5, 0.0),
    }
    res2 = ctrl2.execute_block(contract, bad_frames, [
        ModalitySpec("vision", 0.05, 25.0),
        ModalitySpec("tactile", 0.03, 100.0)], deadline=0.09, max_retries=1)
    print(f"  passed={res2.passed} reason={res2.reason} retries={res2.retries} "
          f"escalate_audited={any(r['event'] == 'chunk_escalate' for r in ctrl2.audit.records)}")
    assert not res2.passed and res2.reason == "fusion_conflict"
    assert any(r["event"] == "chunk_escalate" for r in ctrl2.audit.records)
    print("=" * 72)


if __name__ == "__main__":
    demo()
