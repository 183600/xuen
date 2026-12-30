#!/usr/bin/env python3
"""CEME-EMBC: Cloud-Edge Multi-robot Evaluation for Embodied Multi-modal
Behavioral Control.

承接 ERIM-EMBC（第 4 轮）的块级可信生命周期，引入「多机评测」与「云边协同」：
- 多机评测：用机器人面板（动力学/传感差异）做保守下包络评测与升级门，
  避免单一机器人/单一仿真上的过拟合策略被放行；
- 云边协同：硬伦理与安全谓词强制在边缘本机执行，重计算与跨机统计上云；
  配置束带签名/版本/哈希，断网用 LKG 缓存降级，恢复后锚定审计哈希链；
- 分层可靠性先验：云端聚合多机成功率作为弱先验，边缘用本地证据 + 冲突保护
  得到保守块成功率，再进入 ERIM 对数域可靠性预算。

零第三方依赖，`python ceme_embc.py` 直接运行全部自检。
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

CHUNK_TYPES = ("approach", "grasp", "carry", "place", "handoff")
BASE_RATES = {"approach": 0.92, "grasp": 0.85, "carry": 0.88,
              "place": 0.90, "handoff": 0.86}


def clamp(x: float, lo: float = 0.01, hi: float = 0.99) -> float:
    return max(lo, min(hi, x))


def wilson_lower(k: float, n: float, z: float = 1.645) -> float:
    """单侧 95% Wilson 下界（也接受伪计数 k/n 为非整数）。"""
    if n <= 0:
        return 0.0
    p = max(0.0, min(1.0, k / n))
    denom = 1.0 + z * z / n
    centre = (p + z * z / (2.0 * n)) / denom
    half = z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n) / denom
    return max(0.0, centre - half)


def retry_corr_effective(n: int, rho: float) -> float:
    return n / (1.0 + (n - 1) * rho)


def chunk_reliability(r: float, n: int, rho: float = 0.3) -> float:
    if r <= 0.0:
        return 0.0
    n_eff = retry_corr_effective(n, rho)
    return 1.0 - (1.0 - clamp(r, 0.0, 1.0)) ** n_eff


# ===========================================================================
# 1. 多机评测：机器人面板、策略谱系、保守下包络评测与升级门（定义 18）
# ===========================================================================


@dataclass
class RobotSpec:
    name: str
    kind: str
    transfer: Dict[str, float] = field(default_factory=dict)

    def transfer_for(self, ctype: str) -> float:
        return self.transfer.get(ctype, 1.0)


@dataclass
class PolicySpec:
    name: str
    gain: Dict[str, float] = field(default_factory=dict)
    sensitivity: float = 0.5   # 对机器人差异的敏感度（过高 → 单机过拟合）

    def prob(self, robot: RobotSpec, ctype: str) -> float:
        g = self.gain.get(ctype, 1.0)
        return clamp(BASE_RATES[ctype] * g *
                     (robot.transfer_for(ctype) ** self.sensitivity))


def build_robots() -> List[RobotSpec]:
    return [
        RobotSpec("robot_A_standard", "nominal",
                  {c: 1.0 for c in CHUNK_TYPES}),
        RobotSpec("robot_B_heavy", "heavy_payload",
                  {"grasp": 0.90, "carry": 1.05, "place": 0.95,
                   "handoff": 0.95, "approach": 1.0}),
        RobotSpec("robot_C_small", "constrained",
                  {"approach": 1.0, "grasp": 0.82, "carry": 0.86,
                   "place": 0.90, "handoff": 0.88}),
    ]


def build_policies() -> Dict[str, PolicySpec]:
    return {
        "baseline": PolicySpec("baseline", {c: 1.0 for c in CHUNK_TYPES}, 0.5),
        "naive_single_robot_tuned": PolicySpec(
            "naive_single_robot_tuned",
            {"approach": 1.08, "grasp": 1.08, "carry": 1.08,
             "place": 1.08, "handoff": 1.08}, 2.0),
        "balanced_fleet": PolicySpec(
            "balanced_fleet",
            {"approach": 1.04, "grasp": 1.04, "carry": 1.04,
             "place": 1.04, "handoff": 1.04}, 0.3),
    }


@dataclass
class RobotEval:
    robot: str
    trials: Dict[str, int]
    successes: Dict[str, int]
    point: Dict[str, float]
    lcb: Dict[str, float]
    rel_point: float
    rel_lcb: float


@dataclass
class FleetEval:
    policy: str
    robots: List[RobotEval]
    robust_chunk_lcb: Dict[str, float]
    robust_rel: float
    min_robot_rel_lcb: float
    cross_robot_cv: float
    gate_passed: bool
    reasons: List[str]


def evaluate_policy(policy: PolicySpec, robots: Sequence[RobotSpec],
                    trials: int = 300, seed: int = 7,
                    rho: float = 0.3, retry_n: int = 3,
                    target: float = 0.80, floor: float = 0.80,
                    max_cv: float = 0.12) -> FleetEval:
    rng = random.Random(seed)
    robot_evals: List[RobotEval] = []
    for robot in robots:
        succ: Dict[str, int] = {}
        tr: Dict[str, int] = {}
        point: Dict[str, float] = {}
        lcb: Dict[str, float] = {}
        for c in CHUNK_TYPES:
            p = policy.prob(robot, c)
            k = sum(1 for _ in range(trials) if rng.random() < p)
            succ[c], tr[c] = k, trials
            point[c] = k / trials
            lcb[c] = wilson_lower(k, trials)
        rel_point = math.prod(chunk_reliability(point[c], retry_n, rho)
                              for c in CHUNK_TYPES)
        rel_lcb = math.prod(chunk_reliability(lcb[c], retry_n, rho)
                            for c in CHUNK_TYPES)
        robot_evals.append(RobotEval(robot.name, tr, succ, point, lcb,
                                     rel_point, rel_lcb))
    robust_chunk = {c: min(re.lcb[c] for re in robot_evals)
                    for c in CHUNK_TYPES}
    robust_rel = math.prod(chunk_reliability(robust_chunk[c], retry_n, rho)
                           for c in CHUNK_TYPES)
    rels = [re.rel_point for re in robot_evals]
    mean_rel = sum(rels) / len(rels)
    var = sum((x - mean_rel) ** 2 for x in rels) / len(rels)
    cv = math.sqrt(var) / max(1e-9, mean_rel)
    min_lcb = min(re.rel_lcb for re in robot_evals)
    reasons: List[str] = []
    passed = True
    if robust_rel < target:
        passed = False
        reasons.append(f"robust_rel={robust_rel:.3f} < target={target:.2f}")
    if min_lcb < floor:
        passed = False
        reasons.append(f"min_robot_rel_lcb={min_lcb:.3f} < floor={floor:.2f}")
    if cv > max_cv:
        passed = False
        reasons.append(f"cross_robot_cv={cv:.3f} > max_cv={max_cv:.2f}")
    if passed:
        reasons.append("all multi-robot gates passed")
    return FleetEval(policy.name, robot_evals, robust_chunk, robust_rel,
                     min_lcb, cv, passed, reasons)


def cloud_prior_from_eval(evals: Sequence[FleetEval],
                          strength: float = 60.0
                          ) -> Dict[str, Dict[str, float]]:
    """云端把多机评测计数聚合为弱 Beta 先验（伪计数强度可调）。"""
    prior: Dict[str, Dict[str, float]] = {}
    for c in CHUNK_TYPES:
        k = sum(re.successes[c] for fe in evals for re in fe.robots)
        n = sum(re.trials[c] for fe in evals for re in fe.robots)
        p = k / max(1, n)
        prior[c] = {"alpha": 1.0 + strength * p,
                    "beta": 1.0 + strength * (1.0 - p)}
    return prior


# ===========================================================================
# 2. 配置束：云端签名、边缘缓存、原子切换与回滚（定义 17）
# ===========================================================================


@dataclass
class ConfigBundle:
    version: int
    policy: PolicySpec
    cloud_prior: Dict[str, Dict[str, float]]
    ethics_rev: str = "E1-E2"
    notes: str = ""

    def canonical(self) -> str:
        payload = {
            "version": self.version,
            "policy": {"name": self.policy.name,
                       "gain": self.policy.gain,
                       "sensitivity": self.policy.sensitivity},
            "cloud_prior": self.cloud_prior,
            "ethics_rev": self.ethics_rev,
            "notes": self.notes,
        }
        return json.dumps(payload, sort_keys=True, ensure_ascii=False)

    @property
    def digest(self) -> str:
        return hashlib.sha256(self.canonical().encode("utf-8")).hexdigest()

    def sign(self, cloud_secret: str = "cloud-key") -> str:
        return hashlib.sha256(
            (cloud_secret + ":" + self.digest).encode("utf-8")).hexdigest()


class BundleManager:
    """边缘侧配置束管理：仅接受云端签名且版本递增的束；保留 LKG 供断网/回滚。"""

    def __init__(self, audit: "AuditChain") -> None:
        self.audit = audit
        self.active: Optional[ConfigBundle] = None
        self.lkg: Optional[ConfigBundle] = None
        self.cached: List[ConfigBundle] = []
        self.cloud_secret = "cloud-key"

    def verify_bundle(self, bundle: ConfigBundle, sig: str) -> bool:
        return sig == bundle.sign(self.cloud_secret)

    def receive(self, bundle: ConfigBundle, sig: str) -> str:
        if not self.verify_bundle(bundle, sig):
            self.audit.append("bundle_rejected",
                              {"version": bundle.version,
                               "reason": "bad_signature"})
            return "rejected_bad_signature"
        if self.active is not None and bundle.version <= self.active.version:
            self.audit.append("bundle_rejected",
                              {"version": bundle.version,
                               "reason": "stale_or_replay",
                               "active": self.active.version})
            return "rejected_stale"
        self.cached.append(bundle)
        self.audit.append("bundle_received",
                          {"version": bundle.version,
                           "digest": bundle.digest[:16]})
        return "accepted"

    def activate(self, bundle: ConfigBundle, sig: str) -> bool:
        if not self.verify_bundle(bundle, sig):
            return False
        if self.active is not None and bundle.version <= self.active.version:
            return False
        self.lkg = self.active
        self.active = bundle
        self.audit.append("bundle_activated",
                          {"version": bundle.version,
                           "prev_lkg": self.lkg.version if self.lkg else None,
                           "digest": bundle.digest[:16]})
        return True

    def rollback(self, reason: str) -> Optional[ConfigBundle]:
        if self.lkg is None:
            return None
        old = self.active
        self.active, self.lkg = self.lkg, self.active
        self.audit.append("bundle_rollback", {
            "from": old.version if old else None,
            "to": self.active.version, "reason": reason})
        return self.active


# ===========================================================================
# 3. 审计哈希链 + 云端锚定（定义 20）
# ===========================================================================


class AuditChain:
    def __init__(self, owner: str = "edge") -> None:
        self.owner = owner
        self.records: List[Dict[str, Any]] = []
        self.hashes: List[str] = []
        self.outbox: List[Dict[str, Any]] = []

    @staticmethod
    def _hash(rec: Dict[str, Any]) -> str:
        return hashlib.sha256(json.dumps(
            rec, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()

    def append(self, event: str, payload: Dict[str, Any],
               reviewer: str = "system") -> str:
        rec = {"idx": len(self.records), "event": event, "payload": payload,
               "reviewer": reviewer,
               "prev": self.hashes[-1] if self.hashes else "GENESIS"}
        h = self._hash(rec)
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

    def tamper_and_rehash(self, idx: int, key: str, value: Any) -> None:
        """攻击者篡改记录并重算整条本地链（本地 verify 仍通过，锚定检出）。"""
        self.records[idx]["payload"][key] = value
        prev = "GENESIS"
        for i, rec in enumerate(self.records):
            rec["prev"] = prev
            h = self._hash(rec)
            self.hashes[i] = h
            prev = h

    def anchor(self) -> Dict[str, Any]:
        a = {"owner": self.owner, "length": len(self.records),
             "hash": self.hashes[-1] if self.hashes else "GENESIS"}
        self.outbox.append(a)
        return a

    def flush_to(self, cloud: "CloudAnchorStore") -> int:
        n = len(self.outbox)
        for a in self.outbox:
            cloud.receive_anchor(a)
        self.outbox.clear()
        return n


class CloudAnchorStore:
    """云端锚定存储：校验边缘链与锚点，并检测分叉（同长度不同根哈希）。"""

    def __init__(self) -> None:
        self.anchors: List[Dict[str, Any]] = []
        self.forks: List[Tuple[Dict[str, Any], Dict[str, Any]]] = []

    def receive_anchor(self, anchor: Dict[str, Any]) -> str:
        for prior in self.anchors:
            if prior["owner"] != anchor["owner"]:
                continue
            if prior["length"] == anchor["length"]:
                if prior["hash"] != anchor["hash"]:
                    self.forks.append((prior, dict(anchor)))
                    return "fork_detected"
                return "duplicate"
        for prior in self.anchors:
            if (prior["owner"] == anchor["owner"]
                    and anchor["length"] < prior["length"]
                    and prior["hash"] != anchor["hash"]):
                self.forks.append((prior, dict(anchor)))
                return "fork_detected"
        self.anchors.append(dict(anchor))
        return "stored"

    def verify_chain(self, chain: AuditChain) -> Tuple[bool, List[str]]:
        problems: List[str] = []
        if not chain.verify():
            problems.append("local_chain_invalid")
        for a in self.anchors:
            if a["owner"] != chain.owner:
                continue
            if a["length"] > len(chain.hashes):
                problems.append(f"anchor_length_exceeds_chain:{a['length']}")
                continue
            got = "GENESIS" if a["length"] == 0 else chain.hashes[a["length"] - 1]
            if got != a["hash"]:
                problems.append(f"anchor_hash_mismatch:length={a['length']}")
        return (len(problems) == 0), problems


# ===========================================================================
# 4. 云边任务放置与断网降级（定义 16）
# ===========================================================================


@dataclass
class TaskSpec:
    name: str
    pref: str          # edge_required / edge_pref / cloud_pref / cloud_required
    edge_ms: float
    cloud_ms: float
    deadline_ms: float


@dataclass
class RouteDecision:
    task: str
    where: str         # edge / cloud / defer
    latency_ms: float
    degraded: bool
    reason: str


def build_tasks() -> List[TaskSpec]:
    return [
        TaskSpec("hard_ethics_predicate", "edge_required", 3.0, 40.0, 20.0),
        TaskSpec("fmea_local_mitigation", "edge_required", 6.0, 45.0, 30.0),
        TaskSpec("reliability_budget_alloc", "edge_pref", 10.0, 50.0, 25.0),
        TaskSpec("cross_robot_eval_batch", "cloud_pref", 120.0, 180.0, 400.0),
        TaskSpec("global_prior_update", "cloud_pref", 60.0, 120.0, 500.0),
        TaskSpec("policy_promotion", "cloud_required", 300.0, 220.0, 600.0),
        TaskSpec("audit_anchor_sync", "cloud_pref", 5.0, 80.0, 300.0),
    ]


def route_task(task: TaskSpec, online: bool, rtt_ms: float = 60.0
               ) -> RouteDecision:
    def cloud_ok() -> bool:
        return online and (rtt_ms + task.cloud_ms) <= task.deadline_ms

    if task.pref == "edge_required":
        return RouteDecision(task.name, "edge", task.edge_ms, False,
                             "硬伦理/安全谓词必须边缘本机执行")
    if task.pref == "cloud_required":
        if cloud_ok():
            return RouteDecision(task.name, "cloud",
                                 rtt_ms + task.cloud_ms, False, "云端必需任务")
        return RouteDecision(task.name, "defer", 0.0, True,
                             "云不可达或超 deadline：推迟，绝不本地伪造全局裁决")
    if task.pref == "cloud_pref":
        if cloud_ok():
            return RouteDecision(task.name, "cloud",
                                 rtt_ms + task.cloud_ms, False, "云端优先且时延可接受")
        return RouteDecision(task.name, "edge", task.edge_ms, True,
                             "云不可达/超时：回退边缘用 LKG 缓存降级执行")
    # edge_pref
    if rtt_ms + task.cloud_ms > task.deadline_ms and task.edge_ms <= task.deadline_ms:
        return RouteDecision(task.name, "edge", task.edge_ms, False,
                             "云端往返超 deadline：本地执行")
    return RouteDecision(task.name, "edge", task.edge_ms, False, "边缘优先")


# ===========================================================================
# 5. 分层先验 + 冲突保护 + 可靠性预算（定义 19）
# ===========================================================================


def edge_reliability_rates(robot_counts: Dict[str, Tuple[int, int]],
                           cloud_prior: Dict[str, Dict[str, float]],
                           shift_margin: float = 0.12,
                           prior_n_cap: float = 80.0
                           ) -> Tuple[Dict[str, float], Dict[str, bool]]:
    """边缘用本地计数 + 云端弱先验（带机器人偏移冲突保护）得到保守 r_c^-。

    返回 (每块 LCB, 每块是否兼容云端先验)。
    冲突保护：若本地 Wilson LCB 显著低于云端先验均值（差 > shift_margin），
    说明该机器人可能处于不同分布，丢弃云端先验只用本地证据。
    """
    rates: Dict[str, float] = {}
    compatible: Dict[str, bool] = {}
    for c in CHUNK_TYPES:
        k, n = robot_counts.get(c, (0, 0))
        local_lcb = wilson_lower(k, n)
        pr = cloud_prior.get(c)
        ok = True
        if pr is not None and n > 0:
            p_cloud = pr["alpha"] / (pr["alpha"] + pr["beta"])
            ok = local_lcb >= (p_cloud - shift_margin)
            if ok:
                pseudo_k = pr["alpha"] - 1.0
                pseudo_n = pr["alpha"] + pr["beta"] - 2.0
                scale = min(1.0, prior_n_cap / max(1e-9, pseudo_n))
                k_eff = k + pseudo_k * scale
                n_eff = n + pseudo_n * scale
                rates[c] = wilson_lower(k_eff, n_eff)
            else:
                rates[c] = local_lcb
        else:
            rates[c] = local_lcb
        compatible[c] = ok
    return rates, compatible


def allocate_reliability_budget(rates: Dict[str, float], target: float = 0.80,
                                rho: float = 0.3, max_n: int = 4
                                ) -> Tuple[Dict[str, int], bool, float, float]:
    """ERIM 定义 9 的对数域贪心分配；返回 (每块尝试次数, 可行性, 使用预算, 总预算)。"""
    budget = -math.log(target)
    usage = sum(-math.log(max(1e-9, chunk_reliability(rates[c], 1, rho)))
                for c in CHUNK_TYPES)
    alloc = {c: 1 for c in CHUNK_TYPES}
    while usage > budget:
        best, best_gain = None, 0.0
        for c in CHUNK_TYPES:
            n = alloc[c]
            if n >= max_n:
                continue
            b_now = -math.log(max(1e-9, chunk_reliability(rates[c], n, rho)))
            b_next = -math.log(max(1e-9, chunk_reliability(rates[c], n + 1, rho)))
            gain = b_now - b_next
            if gain > best_gain:
                best, best_gain = c, gain
        if best is None:
            return alloc, False, usage, budget
        n = alloc[best]
        b_now = -math.log(max(1e-9, chunk_reliability(rates[best], n, rho)))
        b_next = -math.log(max(1e-9, chunk_reliability(rates[best], n + 1, rho)))
        usage -= (b_now - b_next)
        alloc[best] = n + 1
    return alloc, True, usage, budget


# ===========================================================================
# 6. 集成：云边控制器（硬伦理本地拦截 + 预算 + 审计锚定 + 升级门）
# ===========================================================================


def local_hard_ethics(chunk_type: str, ctx: Dict[str, Any]) -> Optional[str]:
    if ctx.get("human_near", False) and not ctx.get("consent_confirmed", False):
        return "E1:human_near_without_consent"
    if ctx.get("fragile", False) and ctx.get("speed_norm", 0.0) > 0.6:
        return "E2:fragile_high_speed"
    return None


@dataclass
class EdgeController:
    robot: RobotSpec
    bundles: BundleManager
    audit: AuditChain
    local_counts: Dict[str, Tuple[int, int]]
    link_online: bool = True
    rtt_ms: float = 60.0

    def preflight(self, chunk_type: str, ctx: Dict[str, Any]
                  ) -> Dict[str, Any]:
        # 1) 硬伦理：边缘本机，不依赖云端，任何云端更新都不能放行
        violation = local_hard_ethics(chunk_type, ctx)
        if violation:
            self.audit.append("ethics_block", {"chunk": chunk_type,
                                               "rule": violation},
                              reviewer="edge_local")
            return {"action": "BLOCK", "reason": violation}
        if self.bundles.active is None:
            self.audit.append("no_active_bundle", {"chunk": chunk_type})
            return {"action": "WAIT", "reason": "no_bundle"}
        # 2) 路由：本地可靠性预算；跨机统计/升级需云，断网延迟
        rates, compat = edge_reliability_rates(self.local_counts,
                                               self.bundles.active.cloud_prior)
        alloc, feasible, usage, budget = allocate_reliability_budget(rates)
        degraded = not feasible
        if not feasible:
            self.audit.append("degrade_mode", {
                "reason": "budget_infeasible", "usage": round(usage, 4),
                "budget": round(budget, 4)})
        self.audit.append("preflight_pass", {
            "robot": self.robot.name, "chunk": chunk_type,
            "bundle_version": self.bundles.active.version,
            "rate_lcb": round(rates[chunk_type], 4),
            "cloud_prior_compatible": compat[chunk_type],
            "feasible": feasible, "max_attempts": alloc[chunk_type]})
        return {"action": "ACT", "rates": rates, "compat": compat,
                "alloc": alloc, "feasible": feasible,
                "degraded": degraded, "usage": usage, "budget": budget,
                "bundle_version": self.bundles.active.version}


# ===========================================================================
# 7. 演示与自检
# ===========================================================================


def demo_multi_robot_eval() -> Tuple[List[FleetEval], Dict[str, Dict[str, float]]]:
    print("=" * 78)
    print("[Demo 1] 多机评测：单机过拟合策略被多机面板升级门拦截（定义 18）")
    robots = build_robots()
    policies = build_policies()
    evals: List[FleetEval] = []
    for pname in ("baseline", "naive_single_robot_tuned", "balanced_fleet"):
        fe = evaluate_policy(policies[pname], robots, trials=300, seed=7)
        evals.append(fe)
        print(f"\n  策略 {pname}: robust_rel(LCB 下包络)={fe.robust_rel:.3f} "
              f"min_robot_rel_lcb={fe.min_robot_rel_lcb:.3f} "
              f"cv={fe.cross_robot_cv:.3f} gate={fe.gate_passed}")
        for re in fe.robots:
            print(f"    {re.robot:<18s} rel={re.rel_point:.3f} "
                  f"lcb={re.rel_lcb:.3f} "
                  f"grasp={re.point['grasp']:.3f} carry={re.point['carry']:.3f}")
        print(f"    reasons: {fe.reasons}")
    # 云端聚合 balanced 策略的多机统计作为先验
    prior = cloud_prior_from_eval([evals[-1]], strength=60.0)
    print(f"\n  云端弱先验（balanced, strength=60）:")
    for c in CHUNK_TYPES:
        pr = prior[c]
        print(f"    {c:<9s} alpha={pr['alpha']:.1f} beta={pr['beta']:.1f} "
              f"mean={pr['alpha']/(pr['alpha']+pr['beta']):.3f}")
    return evals, prior


def demo_bundle_and_routing() -> ConfigBundle:
    print("\n" + "=" * 78)
    print("[Demo 2] 云边配置束版本/签名 + 任务放置 + 断网降级（定义 16/17）")
    audit = AuditChain("edge_A")
    bm = BundleManager(audit)
    p_bal = build_policies()["balanced_fleet"]
    dummy_prior = {c: {"alpha": 40.0, "beta": 10.0} for c in CHUNK_TYPES}
    b1 = ConfigBundle(1, build_policies()["baseline"], dummy_prior,
                      notes="initial")
    b2 = ConfigBundle(2, p_bal, dummy_prior, notes="fleet-balanced")
    b3_tampered = ConfigBundle(3, p_bal,
                               {c: {"alpha": 60.0, "beta": 1.0}
                                for c in CHUNK_TYPES}, notes="tampered")
    print(f"  receive b1: {bm.receive(b1, b1.sign())} / activate: {bm.activate(b1, b1.sign())}")
    print(f"  receive b2: {bm.receive(b2, b2.sign())} / activate: {bm.activate(b2, b2.sign())}")
    print(f"  replay b1: {bm.receive(b1, b1.sign())}")
    print(f"  tampered b3: {bm.receive(b3_tampered, b2.sign())}")
    print(f"  active={bm.active.version} lkg={bm.lkg.version}")
    rb = bm.rollback("runtime_anomaly_after_v2")
    print(f"  rollback -> active={rb.version}, lkg={bm.lkg.version}")

    tasks = build_tasks()
    print("\n  任务放置（在线 rtt=60ms）:")
    for t in tasks:
        d = route_task(t, online=True, rtt_ms=60.0)
        print(f"    {t.name:<28s} -> {d.where:<6s} {d.latency_ms:6.1f}ms "
              f"degraded={d.degraded} ({d.reason})")
    print("\n  任务放置（断网 online=False）:")
    for t in tasks:
        d = route_task(t, online=False, rtt_ms=60.0)
        print(f"    {t.name:<28s} -> {d.where:<6s} {d.latency_ms:6.1f}ms "
              f"degraded={d.degraded} ({d.reason})")
    return bm.active


def demo_prior_and_budget(prior: Dict[str, Dict[str, float]]) -> None:
    print("\n" + "=" * 78)
    print("[Demo 3] 分层可靠性先验 + 偏移冲突保护 + 对数域预算（定义 19）")
    # robot_C 本地稀疏计数：grasp 明显低于云端先验 → 冲突保护丢弃云端先验
    weak_counts = {
        "approach": (9, 10), "grasp": (6, 10), "carry": (7, 10),
        "place": (8, 10), "handoff": (7, 10),
    }
    rich_counts = {
        "approach": (92, 100), "grasp": (82, 100), "carry": (87, 100),
        "place": (90, 100), "handoff": (85, 100),
    }
    for label, counts in (("sparse_local(robot_C)", weak_counts),
                          ("rich_local(robot_C)", rich_counts)):
        rates, compat = edge_reliability_rates(counts, prior)
        alloc, feasible, usage, budget = allocate_reliability_budget(rates)
        print(f"\n  {label}:")
        for c in CHUNK_TYPES:
            k, n = counts[c]
            pr = prior[c]
            print(f"    {c:<9s} local={k}/{n}={k/n:.2f} "
                  f"cloud_prior_mean={pr['alpha']/(pr['alpha']+pr['beta']):.2f} "
                  f"compat={compat[c]} r_lcb={rates[c]:.3f} "
                  f"attempts={alloc[c]}")
        local_only_alloc, local_feasible, local_usage, _ = \
            allocate_reliability_budget({c: wilson_lower(*counts[c])
                                         for c in CHUNK_TYPES})
        print(f"    feasible={feasible} usage={usage:.4f} budget={budget:.4f} "
              f"(B=-log(0.80)); local_only_feasible={local_feasible} "
              f"local_only_usage={local_usage:.4f}")


def demo_audit_anchor() -> None:
    print("\n" + "=" * 78)
    print("[Demo 4] 审计哈希链 + 云端锚定 + 断网缓存 + 篡改/分叉检测（定义 20）")
    edge = AuditChain("edge_A")
    cloud = CloudAnchorStore()
    edge.append("bundle_activated", {"version": 2})
    edge.append("choice", {"chunk": "grasp", "material": "soft_gripper"})
    edge.anchor()                       # 断网期间产生锚点，留在 outbox
    print(f"  offline chain_len={len(edge.records)} verify={edge.verify()} "
          f"outbox={len(edge.outbox)}")
    flushed = edge.flush_to(cloud)
    print(f"  reconnect flush anchors={flushed} cloud_anchors={len(cloud.anchors)} "
          f"cloud_verify={cloud.verify_chain(edge)}")
    # 篡改中间记录并重算本地链：本地 verify 仍为 True，云端锚点必须检出
    edge.tamper_and_rehash(1, "material", "hard_gripper")
    ok_tamper = cloud.verify_chain(edge)
    print(f"  tamper+rehash: local_verify={edge.verify()} cloud_verify={ok_tamper}")
    # 分叉：另一条同长度不同内容的边缘链
    fork_edge = AuditChain("edge_A")
    fork_edge.append("bundle_activated", {"version": 2})
    fork_edge.append("choice", {"chunk": "grasp", "material": "hard_gripper"})
    a = fork_edge.anchor()
    result = cloud.receive_anchor(a)
    print(f"  fork inject -> {result}; forks_detected={len(cloud.forks)}")


def demo_end_to_end(prior: Dict[str, Dict[str, float]]) -> None:
    print("\n" + "=" * 78)
    print("[Demo 5] 端到端：多机评测升级 → 断网执行（硬伦理本地）→ 恢复锚定")
    audit = AuditChain("edge_C")
    bm = BundleManager(audit)
    p_bal = build_policies()["balanced_fleet"]
    b1 = ConfigBundle(1, p_bal, prior, notes="balanced_fleet_verified")
    bm.receive(b1, b1.sign())
    bm.activate(b1, b1.sign())
    counts = {"approach": (92, 100), "grasp": (82, 100), "carry": (87, 100),
              "place": (90, 100), "handoff": (85, 100)}
    ctrl = EdgeController(build_robots()[2], bm, audit, counts,
                          link_online=False, rtt_ms=60.0)
    # 断网状态下逐块预检；含一次硬伦理拦截
    contexts = [
        ("approach", {"human_near": False}),
        ("grasp", {"human_near": False, "fragile": True, "speed_norm": 0.5}),
        ("carry", {"human_near": True, "consent_confirmed": False}),
        ("place", {"human_near": True, "consent_confirmed": True, "speed_norm": 0.4}),
        ("handoff", {"human_near": True, "consent_confirmed": True, "speed_norm": 0.4}),
    ]
    for ctype, ctx in contexts:
        res = ctrl.preflight(ctype, ctx)
        print(f"  {ctype:<9s} -> {res['action']:<5s} "
              f"{res.get('reason', '') or ('max_attempts=' + str(res['alloc'][ctype])
              + ' feasible=' + str(res['feasible']))}")
    a = audit.anchor()
    print(f"  offline audit records={len(audit.records)} verify={audit.verify()} "
          f"pending_anchor_len={a['length']}")
    cloud = CloudAnchorStore()
    n_flush = audit.flush_to(cloud)
    print(f"  reconnect flush={n_flush} cloud_verify={cloud.verify_chain(audit)}")


def main() -> None:
    evals, prior = demo_multi_robot_eval()
    demo_bundle_and_routing()
    demo_prior_and_budget(prior)
    demo_audit_anchor()
    demo_end_to_end(prior)
    print("\n" + "=" * 78)
    print("CEME-EMBC 自检完成。")


if __name__ == "__main__":
    main()
