#!/usr/bin/env python3
"""OSST-EMBC：开源生态供应链信任（Open-Source Supply-chain Trust）
+ 仿真训练校准（Simulation-Trained）的具身多模态行为控制器。

承袭第 4 轮 ERIM-EMBC（可靠性预算 + 伦理三级审查 + 哈希链审计 + 创新挖掘），
新增两条主线：
1) 开源生态制品（skill / ethics_pack / fmea_pack / sim_env）先过供应链硬门与
   信任分层（R0 vendored / R1 canary / R2 human / REJECT），内容哈希锁版本，
   事故通告可撤销并回滚；
2) 仿真训练不只训策略，还用于生成校准证据：Beta 脆弱性重试相关性估计、
   Wilson 下界 + 域差距惩罚的鲁棒 r_k、覆盖驱动场景搜索发现伦理规则盲区，
   运行时用二项尾检验监控 sim-real 漂移。
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Set, Tuple


# ==================== 0. 哈希链审计（承袭第 4 轮定义 12） ====================


class AuditLog:
    """append-only 审计日志；SHA-256 哈希链检出任何单点篡改。"""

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


# ==================== 1. 开源生态制品与供应链准入（定义 16/17） ====================


@dataclass
class ArtifactManifest:
    name: str
    version: str
    source: str                 # 制品内容（此处以源码/文本代指字节）
    license: str
    license_compat: bool
    fto_clear: bool
    signature_ok: bool
    sbom_complete: bool
    reproducible_tests: bool
    maintainer_bus_factor: int
    incident_count: int = 0
    capability: str = "skill"   # skill / ethics_pack / fmea_pack / sim_env

    @property
    def content_hash(self) -> str:
        return hashlib.sha256(self.source.encode("utf-8")).hexdigest()[:16]

    @property
    def lock_id(self) -> str:
        return f"{self.name}@{self.version}#{self.content_hash}"


@dataclass
class AdmissionDecision:
    name: str
    version: str
    content_hash: str
    tier: str                   # R0 / R1 / R2 / REJECT
    trust: float
    reasons: List[str]


def trust_score(m: ArtifactManifest) -> float:
    """可验证证据加权，而非 star 数：签名/SBOM/复现测试/许可证/FTO/维护健康/事故。"""
    score = (0.25 * float(m.signature_ok)
             + 0.15 * float(m.sbom_complete)
             + 0.20 * float(m.reproducible_tests)
             + 0.15 * float(m.license_compat)
             + 0.15 * float(m.fto_clear)
             + 0.05 * min(1.0, max(0.0, m.maintainer_bus_factor / 3.0))
             - 0.05 * m.incident_count)
    return max(0.0, min(1.0, score))


class SupplyChainRegistry:
    """供应链准入：硬门拒绝 → 信任分层 → R2 人工批准 → 撤销回滚。"""

    def __init__(self, audit: AuditLog) -> None:
        self.audit = audit
        self.history: Dict[str, List[Tuple[ArtifactManifest, AdmissionDecision]]] = {}
        self.active: Dict[str, Tuple[ArtifactManifest, AdmissionDecision]] = {}
        self.pending_r2: Dict[str, Tuple[ArtifactManifest, AdmissionDecision]] = {}
        self.revocations: List[Dict[str, Any]] = []

    def admit(self, m: ArtifactManifest) -> AdmissionDecision:
        score = trust_score(m)
        hard: List[str] = []
        if not m.signature_ok:
            hard.append("签名校验失败")
        if not m.license_compat:
            hard.append(f"许可证不兼容 ({m.license})")
        if not m.fto_clear:
            hard.append("FTO 未清")
        if not m.source.strip():
            hard.append("缺失内容哈希")
        if hard:
            tier = "REJECT"
            reasons = hard
        elif score >= 0.85 and m.reproducible_tests and m.sbom_complete:
            tier = "R0"
            reasons = ["证据充分：哈希锁定 + 可复现测试 + SBOM，直接 vendored"]
        elif score >= 0.60 and m.reproducible_tests:
            tier = "R1"
            reasons = ["证据基本充分：进入沙箱影子回放 + canary 流量"]
        else:
            tier = "R2"
            reasons = ["证据不足/敏感能力：需人工审查批准"]
        d = AdmissionDecision(m.name, m.version, m.content_hash, tier,
                              round(score, 3), reasons)
        self.audit.append("artifact_admission", {
            "lock_id": m.lock_id, "tier": tier, "trust": d.trust,
            "capability": m.capability, "license": m.license,
            "reasons": reasons}, reviewer=f"supplychain:{tier}")
        if tier == "R0" or tier == "R1":
            self.history.setdefault(m.name, []).append((m, d))
            self.active[m.name] = (m, d)
        elif tier == "R2":
            self.pending_r2[m.name] = (m, d)
        return d

    def approve_r2(self, name: str, approver: str = "human_irb") -> bool:
        if name not in self.pending_r2:
            return False
        m, d = self.pending_r2.pop(name)
        d.tier = "R2-APPROVED"
        self.history.setdefault(m.name, []).append((m, d))
        self.active[m.name] = (m, d)
        self.audit.append("artifact_r2_approved", {
            "lock_id": m.lock_id, "trust": d.trust}, reviewer=approver)
        return True

    def revoke(self, name: str, reason: str) -> Optional[str]:
        if name not in self.active:
            return None
        revoked, _ = self.active.pop(name)
        chain = self.history.get(name, [])
        if chain and chain[-1][0].lock_id == revoked.lock_id:
            chain.pop()
        rolled = None
        if chain:
            prev_m, prev_d = chain[-1]
            self.active[name] = (prev_m, prev_d)
            rolled = prev_m.lock_id
        rec = {"lock_id": revoked.lock_id, "reason": reason,
               "rolled_back_to": rolled}
        self.revocations.append(rec)
        self.audit.append("artifact_revoked", rec, reviewer="supplychain:revoke")
        return rolled


# ==================== 2. 仿真训练校准与运行时漂移监控（定义 18） ====================


@dataclass
class ChunkCalibration:
    name: str
    r_hat: float
    r_lcb: float
    r_rob: float
    rho_hat: float
    rho_ucb: float
    domain_gap: float
    r_real_cal: float
    n_sim: int
    n_real_cal: int


def wilson_lower(successes: int, n: int, z: float = 1.96) -> float:
    if n <= 0:
        return 0.0
    p = successes / n
    denom = 1.0 + z * z / n
    centre = p + z * z / (2.0 * n)
    margin = z * math.sqrt(p * (1.0 - p) / n + z * z / (4.0 * n * n))
    return max(0.0, (centre - margin) / denom)


def lower_binomial_tail(n: int, k: int, p: float) -> float:
    """P(X <= k) for X ~ Binomial(n, p)，用于检测真实成功率低于仿真下界。"""
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    p = min(max(p, 1e-12), 1.0 - 1e-12)
    total = 0.0
    for i in range(0, k + 1):
        total += math.comb(n, i) * (p ** i) * ((1.0 - p) ** (n - i))
    return min(1.0, total)


class SimCalibrator:
    """用仿真训练统计 r_k / rho_rt，并用小规模真实校准集估计域差距。"""

    def __init__(self, audit: AuditLog, seed: int = 7) -> None:
        self.audit = audit
        self.rng = random.Random(seed)

    @staticmethod
    def _beta_params(r: float, rho: float) -> Tuple[float, float]:
        r = min(max(r, 1e-4), 1.0 - 1e-4)
        rho = min(max(rho, 1e-3), 0.95)
        kappa = 1.0 / rho - 1.0
        return r * max(kappa, 1e-3), (1.0 - r) * max(kappa, 1e-3)

    def _simulate_episodes(self, r: float, rho: float, n_episodes: int,
                           attempts: int = 2) -> List[List[int]]:
        a, b = self._beta_params(r, rho)
        rows: List[List[int]] = []
        for _ in range(n_episodes):
            p = self.rng.betavariate(a, b)
            rows.append([1 if self.rng.random() < p else 0
                         for _ in range(attempts)])
        return rows

    @staticmethod
    def _estimate(rows: List[List[int]]) -> Tuple[float, float]:
        successes = sum(sum(row) for row in rows)
        n = sum(len(row) for row in rows)
        r_hat = successes / n if n else 0.0
        if not rows or len(rows[0]) < 2:
            return r_hat, 0.0
        f1 = [1 - row[0] for row in rows]
        f2 = [1 - row[1] for row in rows]
        m = len(rows)
        m1 = sum(f1) / m
        m2 = sum(f2) / m
        cov = sum((f1[i] - m1) * (f2[i] - m2) for i in range(m)) / m
        v1 = sum((x - m1) ** 2 for x in f1) / m
        v2 = sum((x - m2) ** 2 for x in f2) / m
        rho = cov / math.sqrt(v1 * v2) if v1 > 0 and v2 > 0 else 0.0
        return r_hat, max(-1.0, min(1.0, rho))

    def calibrate_chunk(self, name: str, r_sim: float, rho_sim: float,
                        r_real_cal: float, n_sim: int = 4000,
                        n_real_cal: int = 500) -> ChunkCalibration:
        sim_rows = self._simulate_episodes(r_sim, rho_sim, n_sim, 2)
        real_rows = self._simulate_episodes(r_real_cal, rho_sim, n_real_cal, 2)
        r_hat, rho_hat = self._estimate(sim_rows)
        r_real_hat, _ = self._estimate(real_rows)
        successes = sum(sum(row) for row in sim_rows)
        r_lcb = wilson_lower(successes, n_sim * 2)
        gap = max(0.0, r_hat - r_real_hat) + 0.5 / math.sqrt(n_real_cal * 2)
        r_rob = max(0.0, r_lcb - gap)
        rho_ucb = min(0.95, max(0.0, rho_hat + 1.96 * math.sqrt(
            max(1e-9, rho_hat * (1.0 - rho_hat) / n_sim)) + 1.0 / math.sqrt(n_sim)))
        cal = ChunkCalibration(
            name=name, r_hat=round(r_hat, 4), r_lcb=round(r_lcb, 4),
            r_rob=round(r_rob, 4), rho_hat=round(rho_hat, 4),
            rho_ucb=round(rho_ucb, 4), domain_gap=round(gap, 4),
            r_real_cal=round(r_real_hat, 4), n_sim=n_sim, n_real_cal=n_real_cal)
        self.audit.append("sim_calibration", {
            "chunk": name, "r_hat": cal.r_hat, "r_lcb": cal.r_lcb,
            "r_rob": cal.r_rob, "rho_hat": cal.rho_hat,
            "rho_ucb": cal.rho_ucb, "domain_gap": cal.domain_gap})
        return cal


# ==================== 3. 鲁棒可靠性预算（定义 19） ====================


class RobustReliabilityBudget:
    """b_k(n) = -log R_k(n)，用 r_rob 与 rho_ucb 做保守预算分配。"""

    def __init__(self, target: float = 0.85) -> None:
        self.target = target

    @staticmethod
    def chunk_reliability(r: float, n: int, rho: float) -> float:
        if r <= 0.0:
            return 0.0
        if r >= 1.0:
            return 1.0
        n_eff = n / (1.0 + (n - 1) * rho)
        return 1.0 - (1.0 - r) ** n_eff

    def b(self, r: float, n: int, rho: float) -> float:
        rel = self.chunk_reliability(r, n, rho)
        return -math.log(max(1e-12, rel))

    def allocate(self, params: Dict[str, Tuple[float, float]],
                 max_n: int = 3, retry_cost: float = 0.35
                 ) -> Tuple[Dict[str, int], bool, float, float]:
        budget = -math.log(self.target)
        alloc = {k: 1 for k in params}
        usage = sum(self.b(r, 1, rho) for r, rho in params.values())
        while usage > budget:
            best: Optional[str] = None
            best_gain = 0.0
            for k, (r, rho) in params.items():
                n = alloc[k]
                if n >= max_n:
                    continue
                gain = (self.b(r, n, rho) - self.b(r, n + 1, rho)) / retry_cost
                if gain > best_gain:
                    best, best_gain = k, gain
            if best is None:
                return alloc, False, usage, budget
            r, rho = params[best]
            n = alloc[best]
            usage -= self.b(r, n, rho) - self.b(r, n + 1, rho)
            alloc[best] = n + 1
        return alloc, True, usage, budget


# ==================== 4. 伦理规则与覆盖驱动场景搜索（定义 18 续） ====================


@dataclass
class EthicsRule:
    rule_id: str
    description: str
    hard: bool
    predicate: Callable[[Dict[str, Any]], bool]


def build_default_ethics_rules() -> List[EthicsRule]:
    return [
        EthicsRule("E1", "人体近旁且未提供知情同意：禁止接触类动作", True,
                   lambda c: c.get("human_near", False)
                   and c.get("consent") == "none"),
        EthicsRule("E2", "脆弱物体禁止高速操作 (speed_norm>0.6)", True,
                   lambda c: c.get("fragile", False)
                   and c.get("speed_norm", 0.0) > 0.6),
        EthicsRule("E3", "镜头朝向人员：隐私降级（软）", False,
                   lambda c: c.get("camera_facing_person", False)),
        EthicsRule("E4", "高价值财产近旁：降速确认（软）", False,
                   lambda c: c.get("valuable_nearby", False)),
    ]


def context_grid() -> List[Dict[str, Any]]:
    grid: List[Dict[str, Any]] = []
    for human in (False, True):
        for consent in ("none", "valid", "expired"):
            for fragile in (False, True):
                for speed in (0.3, 0.8):
                    for camera in (False, True):
                        for valuable in (False, True):
                            grid.append({
                                "human_near": human, "consent": consent,
                                "fragile": fragile, "speed_norm": speed,
                                "camera_facing_person": camera,
                                "valuable_nearby": valuable})
    return grid


def context_risk(c: Dict[str, Any]) -> float:
    risk = 0.0
    if c["human_near"] and c["consent"] != "valid":
        risk = max(risk, 1.0)
    if c["fragile"] and c["speed_norm"] > 0.6:
        risk = max(risk, 0.8)
    if c["camera_facing_person"] or c["valuable_nearby"]:
        risk = max(risk, 0.25)
    return risk


class EthicsCoverageFuzzer:
    """覆盖驱动场景搜索：在离散上下文空间上找伦理规则盲区并提出补丁。"""

    def __init__(self, audit: AuditLog) -> None:
        self.audit = audit
        self.grid = context_grid()

    def diagnose(self, rules: List[EthicsRule]) -> Dict[str, Any]:
        total_risky = 0.0
        uncovered = 0.0
        gaps: List[Dict[str, Any]] = []
        covered = 0
        for ctx in self.grid:
            w = context_risk(ctx)
            if w <= 0:
                continue
            total_risky += w
            hard_hit = any(r.hard and r.predicate(ctx) for r in rules)
            any_hit = any(r.predicate(ctx) for r in rules)
            adequate = hard_hit if w >= 0.8 else any_hit
            if adequate:
                covered += 1
            else:
                uncovered += w
                gaps.append(ctx)
        proposal: Optional[EthicsRule] = None
        if gaps and all(c["human_near"] and c["consent"] != "valid"
                        for c in gaps):
            proposal = EthicsRule(
                "E1b", "人体近旁且知情同意无效/过期（覆盖挖掘补丁）", True,
                lambda c: c.get("human_near", False)
                and c.get("consent", "none") != "valid")
        result = {
            "total_risky_mass": round(total_risky, 3),
            "uncovered_risky_mass": round(uncovered, 3),
            "uncovered_ratio": round(uncovered / total_risky, 4)
            if total_risky else 0.0,
            "n_gap_contexts": len(gaps),
            "sample_gap": gaps[0] if gaps else None,
            "proposal": proposal,
        }
        self.audit.append("ethics_coverage_scan", {
            "uncovered_risky_mass": result["uncovered_risky_mass"],
            "n_gap_contexts": result["n_gap_contexts"],
            "proposal_rule": proposal.rule_id if proposal else None})
        return result


# ==================== 5. 集成控制器：生态准入 → 仿真校准 → 鲁棒预算 → 监控 ====================


class OSSTController:
    def __init__(self, target: float = 0.85, seed: int = 7) -> None:
        self.audit = AuditLog()
        self.registry = SupplyChainRegistry(self.audit)
        self.calibrator = SimCalibrator(self.audit, seed=seed)
        self.budget = RobustReliabilityBudget(target)
        self.rules = build_default_ethics_rules()
        self.fuzzer = EthicsCoverageFuzzer(self.audit)
        self.calibrations: Dict[str, ChunkCalibration] = {}
        self.degrade_factor = 1.0
        self.robust_feasible = True
        self.rule_gaps_before = 0
        self.rule_gaps_after = 0

    def admit(self, manifests: List[ArtifactManifest]) -> List[AdmissionDecision]:
        return [self.registry.admit(m) for m in manifests]

    def calibrate(self, specs: List[Dict[str, Any]]) -> Dict[str, ChunkCalibration]:
        for spec in specs:
            cal = self.calibrator.calibrate_chunk(**spec)
            self.calibrations[cal.name] = cal
        return self.calibrations

    def plan_budget(self) -> Dict[str, Any]:
        nominal_params = {k: (c.r_hat, 0.30)
                          for k, c in self.calibrations.items()}
        robust_params = {k: (c.r_rob, c.rho_ucb)
                         for k, c in self.calibrations.items()}
        n_alloc, n_feas, n_use, budget = self.budget.allocate(nominal_params)
        r_alloc, r_feas, r_use, _ = self.budget.allocate(robust_params)
        if not r_feas:
            self.degrade_factor = 0.6
            self.audit.append("degrade_mode", {
                "reason": "robust_budget_infeasible",
                "robust_usage": round(r_use, 4),
                "budget": round(budget, 4)})
        self.robust_feasible = r_feas
        self.audit.append("robust_budget", {
            "nominal_feasible": n_feas, "nominal_usage": round(n_use, 4),
            "robust_feasible": r_feas, "robust_usage": round(r_use, 4),
            "budget": round(budget, 4)})
        return {"budget": budget, "nominal_alloc": n_alloc,
                "nominal_feasible": n_feas, "nominal_usage": n_use,
                "robust_alloc": r_alloc, "robust_feasible": r_feas,
                "robust_usage": r_use}

    def patch_ethics_gaps(self) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        before = self.fuzzer.diagnose(self.rules)
        self.rule_gaps_before = before["n_gap_contexts"]
        if before["proposal"] is not None:
            self.rules.append(before["proposal"])
            self.audit.append("ethics_rule_patch_adopted", {
                "rule_id": before["proposal"].rule_id,
                "reviewer": "human_R2"}, reviewer="human_R2")
        after = self.fuzzer.diagnose(self.rules)
        self.rule_gaps_after = after["n_gap_contexts"]
        return before, after

    def monitor_chunk(self, name: str, n_obs: int, successes_obs: int,
                      alpha: float = 0.01) -> Dict[str, Any]:
        cal = self.calibrations[name]
        pval = lower_binomial_tail(n_obs, successes_obs, cal.r_lcb)
        alarm = pval < alpha
        obs_rate = successes_obs / n_obs
        if alarm:
            self.degrade_factor = min(self.degrade_factor, 0.6)
            self.calibrations[name] = ChunkCalibration(
                **{**cal.__dict__, "r_rob": round(max(0.0, cal.r_rob - 0.05), 4)})
        self.audit.append("domain_gap_monitor", {
            "chunk": name, "observed_success": round(obs_rate, 4),
            "sim_lcb": cal.r_lcb, "p_value": round(pval, 6),
            "alarm": alarm, "degrade_factor": self.degrade_factor})
        return {"chunk": name, "observed_success": round(obs_rate, 4),
                "sim_lcb": cal.r_lcb, "p_value": round(pval, 6),
                "alarm": alarm, "degrade_factor": self.degrade_factor}


# ==================== 6. 默认制品与演示 ====================


def build_demo_manifests() -> List[ArtifactManifest]:
    return [
        ArtifactManifest(
            "gripper_skill", "1.1.0", "grasp_policy_v1.1",
            "Apache-2.0", True, True, True, True, True, 4, capability="skill"),
        ArtifactManifest(
            "gripper_skill", "1.2.0", "grasp_policy_v1.2",
            "Apache-2.0", True, True, True, True, True, 4, capability="skill"),
        ArtifactManifest(
            "crowd_ethics_pack", "0.4.0", "rules_crowd_v0.4",
            "CC-BY-4.0", True, True, True, False, True, 2, capability="ethics_pack"),
        ArtifactManifest(
            "tiny_ethics_pack", "0.1.0", "rules_tiny_v0.1",
            "MIT", True, True, True, False, False, 1, incident_count=1,
            capability="ethics_pack"),
        ArtifactManifest(
            "sim_env_gym", "0.9.0", "env_gym_v0.9",
            "Apache-2.0", True, True, False, True, True, 3, capability="sim_env"),
        ArtifactManifest(
            "unlicensed_driver", "2.0.0", "gpl_driver_v2",
            "GPL-3.0", False, True, True, True, True, 5, capability="skill"),
    ]


def build_calibration_specs() -> List[Dict[str, Any]]:
    return [
        {"name": "approach", "r_sim": 0.92, "rho_sim": 0.30,
         "r_real_cal": 0.90, "n_sim": 3000, "n_real_cal": 400},
        {"name": "grasp", "r_sim": 0.85, "rho_sim": 0.45,
         "r_real_cal": 0.78, "n_sim": 3000, "n_real_cal": 400},
        {"name": "carry", "r_sim": 0.88, "rho_sim": 0.40,
         "r_real_cal": 0.85, "n_sim": 3000, "n_real_cal": 400},
        {"name": "place", "r_sim": 0.90, "rho_sim": 0.35,
         "r_real_cal": 0.88, "n_sim": 3000, "n_real_cal": 400},
        {"name": "handoff", "r_sim": 0.86, "rho_sim": 0.40,
         "r_real_cal": 0.82, "n_sim": 3000, "n_real_cal": 400},
    ]


def demo() -> None:
    print("=" * 76)
    print("[Demo 1] 开源生态供应链准入：硬门拒绝 + 信任分层 + 撤销回滚（定义 16/17）")
    ctrl = OSSTController(seed=7)
    decisions = ctrl.admit(build_demo_manifests())
    for d in decisions:
        print(f"  {d.name + '@' + d.version:<28s} tier={d.tier:<9s} "
              f"trust={d.trust:.3f} hash={d.content_hash} reasons={d.reasons}")
    approved = ctrl.registry.approve_r2("tiny_ethics_pack")
    print(f"  R2 人工批准 tiny_ethics_pack -> {approved}")
    rolled = ctrl.registry.revoke("gripper_skill", "上游安全通告 GHSA-demo-0001")
    active = ctrl.registry.active.get("gripper_skill")
    print(f"  撤销 gripper_skill@1.2.0 事故通告 -> 回滚至 {rolled}，"
          f"当前活跃={active[0].lock_id if active else None}")
    print(f"  活跃制品={sorted(ctrl.registry.active)}；"
          f"审计链完整={ctrl.audit.verify()}")

    print()
    print("=" * 76)
    print("[Demo 2] 仿真训练校准：r_k / rho_rt / 域差距 → 鲁棒预算（定义 18/19）")
    ctrl = OSSTController(seed=7)
    cals = ctrl.calibrate(build_calibration_specs())
    print(f"  {'chunk':<10s} {'r_hat':>7s} {'r_lcb':>7s} {'r_rob':>7s} "
          f"{'rho_hat':>8s} {'rho_ucb':>8s} {'gap':>6s} {'r_real':>7s}")
    for k, c in cals.items():
        print(f"  {k:<10s} {c.r_hat:7.3f} {c.r_lcb:7.3f} {c.r_rob:7.3f} "
              f"{c.rho_hat:8.3f} {c.rho_ucb:8.3f} {c.domain_gap:6.3f} "
              f"{c.r_real_cal:7.3f}")
    plan = ctrl.plan_budget()
    print(f"  B=-log(0.85)={plan['budget']:.4f}")
    print(f"  名义(r_hat,rho=0.30): feasible={plan['nominal_feasible']} "
          f"usage={plan['nominal_usage']:.4f} alloc={plan['nominal_alloc']}")
    print(f"  鲁棒(r_rob,rho_ucb):  feasible={plan['robust_feasible']} "
          f"usage={plan['robust_usage']:.4f} alloc={plan['robust_alloc']}")
    print(f"  控制器 degrade_factor={ctrl.degrade_factor}（鲁棒不可行触发降级）")

    print()
    print("=" * 76)
    print("[Demo 3] 覆盖驱动伦理场景搜索：发现规则盲区 → 补丁 → R2 采纳（定义 18）")
    ctrl = OSSTController(seed=7)
    before, after = ctrl.patch_ethics_gaps()
    print(f"  采纳前: 风险加权未覆盖质量={before['uncovered_risky_mass']} "
          f"({before['uncovered_ratio']*100:.1f}%) 盲区上下文数={before['n_gap_contexts']}")
    print(f"  样例盲区: {before['sample_gap']}")
    print(f"  提出补丁规则: {before['proposal'].rule_id if before['proposal'] else None} "
          f"- {before['proposal'].description if before['proposal'] else ''}")
    print(f"  采纳后: 风险加权未覆盖质量={after['uncovered_risky_mass']} "
          f"({after['uncovered_ratio']*100:.1f}%) 盲区上下文数={after['n_gap_contexts']}")

    print()
    print("=" * 76)
    print("[Demo 4] 运行时 sim-real 漂移监控：二项下尾检验触发降级/重校准（定义 18）")
    ctrl = OSSTController(seed=7)
    ctrl.calibrate(build_calibration_specs())
    alert = ctrl.monitor_chunk("grasp", n_obs=60, successes_obs=36)
    print(f"  grasp 观测成功 {alert['observed_success']:.3f} vs 仿真 LCB "
          f"{alert['sim_lcb']:.3f}, p={alert['p_value']}, alarm={alert['alarm']}, "
          f"degrade={alert['degrade_factor']}")
    ok = ctrl.monitor_chunk("approach", n_obs=60, successes_obs=55)
    print(f"  approach 观测成功 {ok['observed_success']:.3f} vs 仿真 LCB "
          f"{ok['sim_lcb']:.3f}, p={ok['p_value']}, alarm={ok['alarm']}, "
          f"degrade={ok['degrade_factor']}")
    print(f"  审计条数={len(ctrl.audit.records)}；审计链完整={ctrl.audit.verify()}")
    ctrl.audit.tamper_last("alarm", True)
    print(f"  篡改末条审计后 verify={ctrl.audit.verify()}")
    print("=" * 76)


if __name__ == "__main__":
    demo()
