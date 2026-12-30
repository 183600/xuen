#!/usr/bin/env python3
"""PAPER-EMBC：预注册（Pre-registration）+ 同行评审证据（Peer Evidence）
+ 可复现定稿（camera-ready）+ 撤稿传播（Retraction）的放置级具身行为控制器。

灵感词：放置（placement）+ 论文发表（publication lifecycle）。
承袭第 4 轮 ERIM-EMBC：把「放置」视为一条可被发表/撤稿的科学主张，
用 e-值 anytime-valid 证据控制自适应重试带来的假发表率（防 p-hacking）。
零第三方依赖，python paper_embc.py 直接运行并通过全部自检。
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import dataclass, field, replace
from typing import Any, Dict, List, Optional, Set, Tuple


# ==================== 0. 哈希链审计（承袭 ERIM 定义 12） ====================
class AuditLedger:
    def __init__(self) -> None:
        self.records: List[Dict[str, Any]] = []
        self.hashes: List[str] = []

    @staticmethod
    def _hash(rec: Dict[str, Any]) -> str:
        return hashlib.sha256(json.dumps(
            rec, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()

    def append(self, event: str, payload: Dict[str, Any]) -> str:
        rec = {"idx": len(self.records), "event": event, "payload": payload,
               "prev": self.hashes[-1] if self.hashes else "GENESIS"}
        h = self._hash(rec)
        self.records.append(rec)
        self.hashes.append(h)
        return h

    def root(self) -> str:
        return self.hashes[-1] if self.hashes else "GENESIS"

    def verify(self) -> bool:
        prev = "GENESIS"
        for rec, h in zip(self.records, self.hashes):
            if rec["prev"] != prev or self._hash(rec) != h:
                return False
            prev = h
        return True

    def tamper(self, idx: int, key: str, value: Any) -> None:
        self.records[idx]["payload"][key] = value


# ==================== 1. 预注册（定义 16） ====================
@dataclass(frozen=True)
class PlacementClaim:
    claim_id: str
    chunk_type: str
    target: Tuple[float, float, float]
    tolerance: float
    primary_metric: str
    venue: str
    reviewer_modalities: Tuple[str, ...]
    alpha: float
    max_rebuttals: int


def claim_commitment(claim: PlacementClaim, nonce: str = "paper-2026") -> str:
    body = json.dumps({
        "claim_id": claim.claim_id, "chunk_type": claim.chunk_type,
        "target": list(claim.target), "tolerance": claim.tolerance,
        "primary_metric": claim.primary_metric, "venue": claim.venue,
        "reviewer_modalities": list(claim.reviewer_modalities),
        "alpha": claim.alpha, "max_rebuttals": claim.max_rebuttals,
    }, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256((body + "|" + nonce).encode("utf-8")).hexdigest()


class PreRegistration:
    """执行前承诺主张；执行后任何字段改动（放宽容差/换主指标）都使哈希失配。"""

    def __init__(self, ledger: AuditLedger) -> None:
        self.ledger = ledger
        self.committed: Dict[str, Dict[str, Any]] = {}

    def register(self, claim: PlacementClaim) -> str:
        h = claim_commitment(claim)
        self.committed[claim.claim_id] = {"claim": claim, "commitment": h}
        self.ledger.append("preregister", {
            "claim_id": claim.claim_id, "venue": claim.venue,
            "tolerance": claim.tolerance, "alpha": claim.alpha,
            "commitment": h})
        return h

    def verify(self, claim: PlacementClaim) -> bool:
        entry = self.committed.get(claim.claim_id)
        ok = entry is not None and claim_commitment(claim) == entry["commitment"]
        self.ledger.append("preregister_verify", {
            "claim_id": claim.claim_id, "ok": ok})
        return ok


# ==================== 2. 发表档位（定义 17） ====================
VENUE_TABLE: Dict[str, Dict[str, Any]] = {
    "workshop":   {"tolerance": 0.020, "alpha": 0.10, "rebuttals": 1,
                   "modalities": ("pose", "force")},
    "conference": {"tolerance": 0.010, "alpha": 0.05, "rebuttals": 1,
                   "modalities": ("pose", "force", "stability")},
    "journal":    {"tolerance": 0.005, "alpha": 0.01, "rebuttals": 2,
                   "modalities": ("pose", "force", "stability", "human")},
}


def choose_venue(fragile: bool = False, valuable: bool = False,
                 human_near: bool = False, affect_label: str = "calm") -> str:
    """按物品易损/价值/人近/人像焦虑映射「发表档位」（越严格档位容差越小）。"""
    if fragile and (valuable or human_near):
        return "journal"
    if fragile or valuable or human_near or affect_label in ("anxious", "fatigued"):
        return "conference"
    return "workshop"


def make_claim(claim_id: str, chunk_type: str, target: Tuple[float, float, float],
               fragile: bool = False, valuable: bool = False,
               human_near: bool = False, affect_label: str = "calm") -> PlacementClaim:
    venue = choose_venue(fragile, valuable, human_near, affect_label)
    cfg = VENUE_TABLE[venue]
    return PlacementClaim(
        claim_id=claim_id, chunk_type=chunk_type, target=target,
        tolerance=cfg["tolerance"], primary_metric="pose_error<=tolerance",
        venue=venue, reviewer_modalities=tuple(cfg["modalities"]),
        alpha=cfg["alpha"], max_rebuttals=cfg["rebuttals"])


# ==================== 3. e-值同行评审（定义 18/19） ====================
# 每个评审模态是一个简单检验：H0（放置实际不达标）下 pass 概率 p0，
# H1（实际达标）下 pass 概率 p1；单次 e-值 = p1/p0（pass）或
# (1-p1)/(1-p0)（fail），满足 E_H0[e] = 1。独立模态乘积仍是 e-值，
# 跨重试累乘得到非负鞅 E_t；由 Ville 不等式，
# P_H0(∃t: E_t >= 1/alpha) <= alpha（任意停时/可选停止均成立）。
REVIEWER_CONFIG: Dict[str, Tuple[float, float]] = {
    "pose": (0.35, 0.90),
    "force": (0.40, 0.90),
    "stability": (0.30, 0.88),
    "human": (0.30, 0.95),
}


@dataclass
class EProcess:
    alpha: float
    log_e: float = 0.0
    trace: List[Tuple[str, bool, float]] = field(default_factory=list)

    @property
    def e(self) -> float:
        return math.exp(self.log_e)

    @property
    def threshold(self) -> float:
        return 1.0 / self.alpha

    def update(self, modality: str, passed: bool) -> float:
        p0, p1 = REVIEWER_CONFIG[modality]
        ev = p1 / p0 if passed else (1.0 - p1) / (1.0 - p0)
        self.log_e += math.log(ev)
        self.trace.append((modality, passed, round(ev, 4)))
        return self.e

    def accepted(self) -> bool:
        return self.e >= self.threshold


def run_review_panel(modalities: Tuple[str, ...], rng: random.Random,
                     world_good: bool) -> List[Tuple[str, bool]]:
    obs: List[Tuple[str, bool]] = []
    for mod in modalities:
        p0, p1 = REVIEWER_CONFIG[mod]
        prob = p1 if world_good else p0
        obs.append((mod, rng.random() < prob))
    return obs


def peer_review(claim: PlacementClaim, rng: random.Random, world_good: bool,
                max_attempts: int = 12, ledger: Optional[AuditLedger] = None
                ) -> Tuple[str, EProcess, int]:
    """评审循环：接受 ⇔ E_t >= 1/alpha；否则进入修改/申诉再评。"""
    proc = EProcess(claim.alpha)
    verdict, attempts = "withdraw", max_attempts
    for t in range(1, max_attempts + 1):
        for mod, passed in run_review_panel(claim.reviewer_modalities, rng, world_good):
            proc.update(mod, passed)
        if proc.accepted():
            verdict, attempts = "accept", t
            break
    if ledger is not None:
        ledger.append("peer_review_verdict", {
            "claim_id": claim.claim_id, "verdict": verdict,
            "attempts": attempts, "e_value": round(proc.e, 4),
            "threshold": round(proc.threshold, 4)})
    return verdict, proc, attempts


# ==================== 4. 可复现定稿 / 相机就绪（定义 20） ====================
def run_placement_sim(seed: int, tolerance: float, fragile: bool,
                      material: str) -> Dict[str, Any]:
    """确定性放置仿真：同 seed + 同参数 ⇒ 同 state_hash（供 replay 验证）。"""
    rng = random.Random(seed)
    bias = 0.004 if material == "soft_gripper" else 0.009
    if fragile:
        bias *= 1.5
    ex = rng.gauss(bias, tolerance / 2.0)
    ey = rng.gauss(-bias / 2.0, tolerance / 2.0)
    eyaw = rng.gauss(0.0, 0.005)
    err = math.sqrt(ex * ex + ey * ey)
    slip = rng.random() < (0.05 if material == "soft_gripper" else 0.15)
    final = {"x": round(ex, 6), "y": round(ey, 6), "yaw": round(eyaw, 6),
             "error": round(err, 6), "slip_flag": slip, "material": material}
    state_hash = hashlib.sha256(json.dumps(
        final, sort_keys=True).encode("utf-8")).hexdigest()
    return {"final": final, "state_hash": state_hash,
            "within_tolerance": err <= tolerance and not slip}


REQUIRED_BUNDLE_FIELDS = ("claim_id", "claim_commitment", "seed", "material",
                          "state_hash", "e_value", "audit_root", "measurements")


def build_bundle(claim: PlacementClaim, claim_hash: str, seed: int,
                 material: str, sim_result: Dict[str, Any], e_value: float,
                 measurements: List[Tuple[str, bool]], ledger: AuditLedger
                 ) -> Dict[str, Any]:
    return {
        "claim_id": claim.claim_id, "claim_commitment": claim_hash,
        "seed": seed, "material": material,
        "state_hash": sim_result["state_hash"], "e_value": round(e_value, 4),
        "audit_root": ledger.root(),
        "measurements": [{"modality": m[0], "pass": m[1]} for m in measurements],
    }


def evaluate_camera_ready(bundle: Dict[str, Any], claim: PlacementClaim,
                          ledger: AuditLedger, fragile: bool = True,
                          audit_event: bool = True
                          ) -> Tuple[str, Dict[str, bool]]:
    """产物评审：字段完整 + 承诺匹配 + 审计链 + 重放复现。"""
    checks: Dict[str, bool] = {}
    checks["fields"] = all(k in bundle and bundle[k] is not None
                           for k in REQUIRED_BUNDLE_FIELDS)
    checks["commitment"] = (bundle.get("claim_commitment")
                            == claim_commitment(claim))
    checks["audit_chain"] = ledger.verify()
    checks["audit_root"] = (bundle.get("audit_root") in ledger.hashes)
    replay = run_placement_sim(bundle.get("seed", -1), claim.tolerance,
                               fragile, bundle.get("material", ""))
    checks["replay"] = (replay["state_hash"] == bundle.get("state_hash"))
    if all(checks.values()):
        badge = "reproducible"
    elif checks["audit_chain"] and checks["commitment"]:
        badge = "functional"
    else:
        badge = "none"
    if audit_event:
        ledger.append("camera_ready_badge", {
            "claim_id": claim.claim_id, "badge": badge, "checks": checks})
    return badge, checks


# ==================== 5. 发表后监控与撤稿传播（定义 21/22） ====================
@dataclass
class PlacementRecord:
    claim_id: str
    chunk_id: str
    status: str = "published"          # published -> retracted
    tainted_dependents: Set[str] = field(default_factory=set)


class RetractionManager:
    """结果发表后可被后续证据推翻（撤稿）；沿依赖 DAG 传播，并更新先验。"""

    def __init__(self, ledger: AuditLedger,
                 deps: Dict[str, List[str]],
                 beta_prior: Dict[str, Tuple[float, float]]):
        self.ledger = ledger
        self.deps = deps
        self.beta = dict(beta_prior)          # chunk_type -> (alpha, beta)
        self.fmea_occ: Dict[str, float] = {"slip": 4.0, "drift": 2.0}
        self.retracted: List[str] = []

    def reliability(self, chunk_type: str) -> float:
        a, b = self.beta[chunk_type]
        return a / (a + b)

    def _propagate(self, chunk_id: str) -> Set[str]:
        seen: Set[str] = set()
        stack = list(self.deps.get(chunk_id, []))
        while stack:
            c = stack.pop()
            if c in seen:
                continue
            seen.add(c)
            stack.extend(self.deps.get(c, []))
        return seen

    def retract(self, rec: PlacementRecord, reason: str,
                chunk_type: str = "place") -> Set[str]:
        if rec.status == "retracted":
            return set()
        rec.status = "retracted"
        self.retracted.append(rec.claim_id)
        tainted = self._propagate(rec.chunk_id)
        rec.tainted_dependents |= tainted
        a, b = self.beta.get(chunk_type, (10.0, 1.0))
        self.beta[chunk_type] = (a, b + 1.0)              # Beta-Binomial 失败更新
        mode = "slip" if "slip" in reason.lower() else "drift"
        self.fmea_occ[mode] = self.fmea_occ.get(mode, 1.0) + 1.0
        self.ledger.append("retraction", {
            "claim_id": rec.claim_id, "chunk": rec.chunk_id, "reason": reason,
            "tainted": sorted(tainted),
            "r_place": round(self.reliability(chunk_type), 4),
            "fmea_occ": dict(self.fmea_occ)})
        return tainted


def monitor(rec: PlacementRecord, manager: RetractionManager,
            frames: List[Dict[str, Any]], tolerance: float
            ) -> Tuple[bool, Set[str]]:
    """发表后观察窗：出现滑落或漂移超容差 → 撤稿并传播。"""
    for fr in frames:
        drift = fr.get("drift", 0.0)
        if fr.get("slip", False) or drift > tolerance:
            reason = fr.get("reason", "post-publication slip")
            return True, manager.retract(rec, reason)
    manager.ledger.append("surveillance_pass", {
        "claim_id": rec.claim_id, "window": len(frames)})
    return False, set()


# ==================== 6. 演示与自检 ====================
def calibration_experiment(n_trials: int = 4000, alpha: float = 0.05,
                           modalities: Tuple[str, ...] = ("pose", "force", "stability"),
                           max_attempts: int = 12, seed: int = 42
                           ) -> Dict[str, float]:
    """在 H0（真实放置不达标）下比较 e-过程 vs 朴素重试多数票的假发表率。"""
    rng = random.Random(seed)
    fp_e = 0
    fp_naive = 0
    for _ in range(n_trials):
        proc = EProcess(alpha)
        naive_published = False
        for _t in range(max_attempts):
            obs = run_review_panel(modalities, rng, world_good=False)
            passes = sum(1 for _, p in obs if p)
            for mod, p in obs:
                proc.update(mod, p)
            if proc.accepted():
                fp_e += 1
                break
            if passes >= 2:
                naive_published = True
        if naive_published:
            fp_naive += 1
    return {"false_publication_e": fp_e / n_trials,
            "false_publication_naive": fp_naive / n_trials}


def power_experiment(n_trials: int = 1000, alpha: float = 0.05,
                     modalities: Tuple[str, ...] = ("pose", "force", "stability"),
                     max_attempts: int = 12, seed: int = 7) -> float:
    rng = random.Random(seed)
    accepted = 0
    for _ in range(n_trials):
        proc = EProcess(alpha)
        for _t in range(max_attempts):
            for mod, p in run_review_panel(modalities, rng, world_good=True):
                proc.update(mod, p)
            if proc.accepted():
                accepted += 1
                break
    return accepted / n_trials


def demo() -> None:
    print("=" * 72)
    print("[Demo 1] 预注册：执行前承诺，执行后放宽容差被哈希检出（定义 16）")
    ledger = AuditLedger()
    reg = PreRegistration(ledger)
    claim = make_claim("place-cup-001", "place", (0.30, 0.20, 0.0),
                       fragile=True, valuable=True)
    h = reg.register(claim)
    print(f"  档位={claim.venue} tolerance={claim.tolerance} alpha={claim.alpha} "
          f"modalities={claim.reviewer_modalities}")
    print(f"  承诺哈希={h[:16]}…; 原样复核 verify={reg.verify(claim)}")
    loosened = replace(claim, tolerance=0.05)          # 事后放宽容差
    print(f"  事后放宽 tolerance 0.005→0.05: verify={reg.verify(loosened)} (应为 False)")

    print()
    print("=" * 72)
    print("[Demo 2] 发表档位映射（定义 17）")
    for desc, kw in [
        ("常规搬运", {}),
        ("易碎杯", {"fragile": True}),
        ("易碎+高价值", {"fragile": True, "valuable": True}),
        ("人体近旁+焦虑人像", {"fragile": True, "human_near": True,
                              "affect_label": "anxious"}),
    ]:
        c = make_claim("x", "place", (0, 0, 0), **kw)
        cfg = VENUE_TABLE[c.venue]
        print(f"  {desc:<18s} -> {c.venue:<10s} tol={c.tolerance} "
              f"alpha={c.alpha} reviewers={c.reviewer_modalities}")

    print()
    print("=" * 72)
    print("[Demo 3] e-过程 anytime-valid 证据 vs 朴素多数票（定义 18/19）")
    cal = calibration_experiment()
    pw = power_experiment()
    print(f"  H0 假发表率: e-过程={cal['false_publication_e']:.4f} ≤ alpha=0.05; "
          f"朴素投票={cal['false_publication_naive']:.4f} (严重膨胀)")
    print(f"  H1 真达标时的接受率（检定力）={pw:.3f}")

    print()
    print("=" * 72)
    print("[Demo 4] 同行评审 + 可复现定稿 / 相机就绪（定义 18/20）")
    rng = random.Random(2026)
    verdict, proc, attempts = peer_review(claim, rng, world_good=True,
                                          ledger=ledger)
    print(f"  评审裁决={verdict} attempts={attempts} E={proc.e:.3f} "
          f"threshold={proc.threshold:.1f}")
    seed = 12345
    sim = run_placement_sim(seed, claim.tolerance, fragile=True,
                            material="soft_gripper")
    bundle = build_bundle(claim, h, seed, "soft_gripper", sim, proc.e,
                          proc.trace, ledger)
    badge, checks = evaluate_camera_ready(bundle, claim, ledger, fragile=True)
    print(f"  定稿徽章={badge} checks={checks}")
    bad_bundle = dict(bundle, state_hash="0" * 64)
    badge2, checks2 = evaluate_camera_ready(bad_bundle, claim, ledger, fragile=True)
    print(f"  篡改 state_hash 后徽章={badge2} replay={checks2['replay']} "
          f"(checks={checks2})")

    print()
    print("=" * 72)
    print("[Demo 5] 发表后监控 → 撤稿 → 依赖污染 + 先验更新（定义 21/22）")
    deps = {"place": ["handoff", "report"], "handoff": [], "report": []}
    mgr = RetractionManager(ledger, deps, {"place": (18.0, 2.0)})
    rec = PlacementRecord("place-cup-001", "place")
    print(f"  撤稿前: status={rec.status} r_place={mgr.reliability('place'):.4f} "
          f"fmea_occ={mgr.fmea_occ}")
    retracted, tainted = monitor(rec, mgr,
                                 [{"drift": 0.001}, {"slip": True,
                                  "reason": "post-publication slip"}],
                                 claim.tolerance)
    print(f"  撤稿={retracted} status={rec.status} 污染依赖={sorted(tainted)}")
    print(f"  撤稿后: r_place={mgr.reliability('place'):.4f} "
          f"fmea_occ={mgr.fmea_occ}")

    print()
    print("=" * 72)
    print("[Demo 6] 审计链与覆盖自检（定义 22）")
    print(f"  审计记录数={len(ledger.records)} 链条完整={ledger.verify()}")
    events = [r["event"] for r in ledger.records]
    required = {"preregister", "preregister_verify", "peer_review_verdict",
                "camera_ready_badge", "retraction"}
    print(f"  必需事件覆盖={required.issubset(set(events))} 事件集合={sorted(set(events))}")
    ledger.tamper(len(ledger.records) - 1, "reason", "no slip")
    print(f"  篡改末条记录后 verify={ledger.verify()} (应为 False)")

    assert cal["false_publication_e"] <= 0.05 + 1e-9
    assert cal["false_publication_naive"] > cal["false_publication_e"]
    assert pw > 0.8
    assert badge == "reproducible"
    assert badge2 != "reproducible" and checks2["replay"] is False
    assert retracted and rec.status == "retracted"
    assert tainted == {"handoff", "report"}
    assert abs(mgr.reliability("place") - 18.0 / 21.0) < 1e-9
    print("  全部自检断言通过 ✓")


if __name__ == "__main__":
    demo()
