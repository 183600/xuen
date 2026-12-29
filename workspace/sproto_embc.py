#!/usr/bin/env python3
"""SPV-EMBC prototype kernel: semantic-segmentation evidence + prototype validation.

This is a self-contained, deterministic prototype-validation artifact. It does not
depend on ROS or a GPU: it simulates the 8-D mask/affordance evidence vectors that a
segmentation front-end would emit and tests the conformal prototype-validation gate.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple
import math
import numpy as np

# ---------- 8-D semantic-segmentation evidence schema ----------
# [contact_overlap, support_overlap, reach_score, human_overlap,
#  temporal_mask_iou, seg_confidence, boundary_entropy, region_purity]
FEATURE_NAMES = [
    "contact", "support", "reach", "human",
    "temporal_iou", "seg_conf", "entropy", "purity",
]
CHUNK_TYPES = ["approach", "grasp", "carry", "place", "handoff"]
AFFECTS = ["calm", "anxious"]

BASE = {
    "approach": np.array([0.15, 0.05, 0.90, 0.05, 0.88, 0.92, 0.10, 0.88]),
    "grasp":    np.array([0.90, 0.05, 0.72, 0.05, 0.84, 0.90, 0.16, 0.91]),
    "carry":    np.array([0.76, 0.38, 0.55, 0.05, 0.90, 0.90, 0.12, 0.92]),
    "place":    np.array([0.18, 0.90, 0.42, 0.05, 0.86, 0.90, 0.11, 0.90]),
    "handoff":  np.array([0.30, 0.18, 0.46, 0.90, 0.86, 0.90, 0.14, 0.90]),
}
AFFECT_SHIFT = {
    "calm": np.zeros(8),
    "anxious": np.array([0.03, 0.00, -0.02, 0.00, -0.01, 0.00, 0.02, 0.00]),
}
PRIMARY_MATERIAL = {
    "approach": "wheel",
    "grasp": "soft_gripper",
    "carry": "low_impedance",
    "place": "soft_gripper",
    "handoff": "soft_gripper",
}

Key = Tuple[str, str, str]  # (chunk_type, material, affect)


def default_key(ctype: str, affect: str = "calm") -> Key:
    return (ctype, PRIMARY_MATERIAL[ctype], affect)


def valid_feature(key: Key, rng: np.random.Generator, noise: float = 0.025) -> np.ndarray:
    ctype, _, affect = key
    center = BASE[ctype] + AFFECT_SHIFT[affect]
    return np.clip(center + rng.normal(0.0, noise, size=8), 0.0, 1.0)


def invalid_mask_feature(key: Key, rng: np.random.Generator) -> np.ndarray:
    """A scalar predicate says OK, but the segmentation/mask evidence is wrong."""
    ctype, _, _ = key
    x = BASE[ctype].copy()
    if ctype == "approach":
        x[2], x[6] = 0.18, 0.78          # target not actually reachable
    elif ctype == "grasp":
        x[0], x[7], x[2] = 0.10, 0.32, 0.25  # no contact, impure region
    elif ctype == "carry":
        x[7], x[4], x[0] = 0.30, 0.28, 0.20  # mask drift / no stable carry
    elif ctype == "place":
        x[1], x[7] = 0.12, 0.35          # object not on support
    else:  # handoff
        x[3], x[7] = 0.08, 0.34          # no human hand / unstable mask
    return np.clip(x + rng.normal(0.0, 0.02, size=8), 0.0, 1.0)


def unknown_feature(rng: np.random.Generator) -> np.ndarray:
    """Unseen object/affordance signature: outside all calibrated prototypes."""
    return np.clip(rng.uniform(0.35, 0.65, size=8), 0.0, 1.0)


# ---------- conformal prototype bank ----------
@dataclass
class Prototype:
    center: np.ndarray
    cal_scores: np.ndarray
    radius: float
    alpha: float

    def score(self, x: np.ndarray) -> float:
        return float(np.linalg.norm(x - self.center))

    def p_value(self, x: np.ndarray) -> float:
        s = self.score(x)
        n = len(self.cal_scores)
        return float((1 + np.sum(self.cal_scores >= s)) / (n + 1))

    def z(self, x: np.ndarray) -> float:
        return self.score(x) / max(self.radius, 1e-9)


@dataclass
class ValidationResult:
    status: str          # ACCEPT_FAST / VERIFY_FULL / WAIT_STALE / ABSTAIN / REJECT_SCALAR
    score: float = 0.0
    radius: float = 0.0
    p_value: float = 0.0
    z: float = 0.0
    reason: str = ""


class SemanticPrototypeBank:
    """Conformal prototype validation with a cheap-fast / full-seg cascade."""

    def __init__(self, alpha: float = 0.10, fast_z: float = 0.70):
        self.alpha = alpha
        self.fast_z = fast_z
        self.protos: Dict[Key, Prototype] = {}
        self.stats: Dict[str, int] = defaultdict(int)

    def fit(self, samples: Dict[Key, Sequence[np.ndarray]]) -> None:
        n_train, n_cal = 40, 20
        for key, arr in samples.items():
            xs = [np.asarray(x, dtype=float) for x in arr]
            if len(xs) < n_train + n_cal:
                raise ValueError(f"need at least {n_train + n_cal} samples for {key}")
            train, cal = xs[:n_train], xs[n_train:n_train + n_cal]
            center = np.mean(train, axis=0)
            cal_scores = np.array(sorted(float(np.linalg.norm(x - center)) for x in cal))
            # split-conformal quantile: ceil((n+1)(1-alpha))-th smallest score
            k = int(math.ceil((len(cal_scores) + 1) * (1.0 - self.alpha)))
            k = min(max(k, 1), len(cal_scores)) - 1
            radius = float(cal_scores[k])
            self.protos[key] = Prototype(center, cal_scores, radius, self.alpha)

    def validate(self, key: Key, x: np.ndarray, scalar_ok: bool,
                 age_s: float = 0.0, latency_hat: float = 0.0,
                 mask_ok: Optional[bool] = None) -> ValidationResult:
        if key not in self.protos:
            self.stats["ABSTAIN_UNKNOWN_KEY"] += 1
            return ValidationResult("ABSTAIN", reason="unknown prototype key")
        if not scalar_ok:
            self.stats["REJECT_SCALAR"] += 1
            return ValidationResult("REJECT_SCALAR", reason="scalar verification failed")
        stale_thresh = max(0.25, 1.5 * latency_hat)
        if age_s > stale_thresh:
            self.stats["WAIT_STALE"] += 1
            return ValidationResult("WAIT_STALE", reason=f"age {age_s:.2f}>{stale_thresh:.2f}")
        p = self.protos[key]
        s = p.score(x)
        pv = p.p_value(x)
        z = p.z(x)
        if pv <= self.alpha or z > 1.0:
            self.stats["ABSTAIN"] += 1
            return ValidationResult("ABSTAIN", s, p.radius, pv, z,
                                    reason="outside conformal prototype region")
        if z > self.fast_z:
            if mask_ok is False:
                self.stats["REJECT_MASK"] += 1
                return ValidationResult("REJECT_SCALAR", s, p.radius, pv, z,
                                        reason="full-resolution mask predicate failed")
            self.stats["VERIFY_FULL"] += 1
            return ValidationResult("VERIFY_FULL", s, p.radius, pv, z,
                                    reason="borderline: request full segmentation")
        self.stats["ACCEPT_FAST"] += 1
        return ValidationResult("ACCEPT_FAST", s, p.radius, pv, z,
                                reason="inside fast prototype region")


# ---------- latency-adaptive horizon (inherited from LD-ROS-EMBC) ----------
def adaptive_horizon(L: float, alpha: float = 0.05, beta: float = 0.5,
                     speed_cap: float = 1.0, risk: float = 0.2) -> float:
    h = math.sqrt(alpha * (1.0 + L) / beta)
    h_max = 0.50 * speed_cap * (1.0 - 0.5 * risk)
    return float(np.clip(h, 0.05, h_max))


def build_bank(seed: int = 7) -> SemanticPrototypeBank:
    rng = np.random.default_rng(seed)
    samples: Dict[Key, List[np.ndarray]] = {}
    for ctype in CHUNK_TYPES:
        for affect in AFFECTS:
            key = default_key(ctype, affect)
            samples[key] = [valid_feature(key, rng) for _ in range(60)]
    bank = SemanticPrototypeBank(alpha=0.08, fast_z=0.85)
    bank.fit(samples)
    return bank


def demo() -> None:
    rng = np.random.default_rng(2026)
    bank = build_bank(seed=7)
    keys = [default_key(c, a) for c in CHUNK_TYPES for a in AFFECTS]

    print("=" * 72)
    print("[Demo 1] 语义分割证据原型校准与标量谓词误接受抑制")
    print("  key                                      radius   fast/verify/reject")
    for key in keys:
        p = bank.protos[key]
        print(f"  {str(key):<40s} {p.radius:6.3f}   alpha={p.alpha}")

    # cal coverage on held-out valid samples
    valid_total = valid_accept = valid_fast = valid_full = 0
    for key in keys:
        for _ in range(200):
            x = valid_feature(key, rng)
            r = bank.validate(key, x, scalar_ok=True, age_s=0.0, latency_hat=0.0)
            valid_total += 1
            if r.status in ("ACCEPT_FAST", "VERIFY_FULL"):
                valid_accept += 1
            if r.status == "ACCEPT_FAST":
                valid_fast += 1
            if r.status == "VERIFY_FULL":
                valid_full += 1
    print(f"  合法样本接受率(目标>=0.90) = {valid_accept/valid_total:.3f}")
    print(f"  其中 fast={valid_fast/valid_total:.3f}, verify_full={valid_full/valid_total:.3f}")

    # scalar predicate false-positive suppression
    bad_total = scalar_accept = proto_accept = proto_abstain = 0
    for key in keys:
        for _ in range(100):
            x = invalid_mask_feature(key, rng)
            bad_total += 1
            scalar_accept += 1  # scalar predicate force_ok=True by construction
            r = bank.validate(key, x, scalar_ok=True, age_s=0.0, latency_hat=0.0)
            if r.status in ("ACCEPT_FAST", "VERIFY_FULL"):
                proto_accept += 1
            if r.status == "ABSTAIN":
                proto_abstain += 1
    print()
    print("[Demo 2] 标量谓词假阳性 vs 原型验证")
    print(f"  标量谓词接受率 = {scalar_accept/bad_total:.3f} ({scalar_accept}/{bad_total})")
    print(f"  原型验证接受率 = {proto_accept/bad_total:.3f}")
    print(f"  原型验证拒识(ABSTAIN→ASK/HOLD)率 = {proto_abstain/bad_total:.3f}")

    # unseen segmentation signature open-set rejection
    unk_total = unk_reject = 0
    for _ in range(300):
        key = keys[int(rng.integers(len(keys)))]
        x = unknown_feature(rng)
        r = bank.validate(key, x, scalar_ok=True, age_s=0.0, latency_hat=0.0)
        unk_total += 1
        if r.status == "ABSTAIN":
            unk_reject += 1
    print()
    print("[Demo 3] 未见物体/新型掩码签名的开放集拒识")
    print(f"  未知签名 ABSTAIN 率 = {unk_reject/unk_total:.3f} ({unk_reject}/{unk_total})")

    # semantic staleness gate under latency
    key = default_key("grasp", "anxious")
    x = BASE["grasp"] + AFFECT_SHIFT["anxious"]
    r_low = bank.validate(key, x, scalar_ok=True, age_s=0.60, latency_hat=0.02)
    r_high = bank.validate(key, x, scalar_ok=True, age_s=0.60, latency_hat=0.80)
    print()
    print("[Demo 4] 语义证据年龄与延迟条件化守卫")
    print(f"  age=0.60, L_hat=0.02 -> {r_low.status} ({r_low.reason})")
    print(f"  age=0.60, L_hat=0.80 -> {r_high.status} ({r_high.reason})")
    h_low = adaptive_horizon(0.02)
    h_high = adaptive_horizon(0.80)
    print(f"  H*(0.02)={h_low:.3f}s, H*(0.80)={h_high:.3f}s (继承 LD-ROS-EMBC)")

    # integration: 6 chunks, one scalar false positive caught and retried
    print()
    print("[Demo 5] 6 块任务：抓取掩码假阳性被原型验证拦截，仅回滚当前块")
    seq = [
        ("approach", "wheel"),
        ("grasp", "soft_gripper"),
        ("carry", "low_impedance"),
        ("place", "soft_gripper"),
        ("handoff", "soft_gripper"),
        ("handoff", "soft_gripper"),
    ]
    passed = 0
    asks = 0
    rollbacks = 0
    log = []
    for i, (ctype, mat) in enumerate(seq):
        key = (ctype, mat, "anxious")
        if i == 1:
            obs = invalid_mask_feature(key, rng)
        else:
            obs = BASE[ctype] + AFFECT_SHIFT["anxious"]
        r = bank.validate(key, obs, scalar_ok=True, age_s=0.05, latency_hat=0.12)
        if r.status in ("ACCEPT_FAST", "VERIFY_FULL"):
            passed += 1
            log.append((i, ctype, r.status, "pass"))
        else:
            asks += 1
            rollbacks += 1
            log.append((i, ctype, r.status, "ASK/retry"))
            # retry current chunk only, with valid mask evidence
            obs2 = BASE[ctype] + AFFECT_SHIFT["anxious"]
            r2 = bank.validate(key, obs2, scalar_ok=True, age_s=0.05, latency_hat=0.12)
            if r2.status in ("ACCEPT_FAST", "VERIFY_FULL"):
                passed += 1
                log.append((i, ctype, r2.status, "pass(after retry)"))
    for row in log:
        print(f"    chunk {row[0]} {row[1]:<8s} {row[2]:<12s} {row[3]}")
    print(f"  passed={passed}/{len(seq)}, asks={asks}, rollbacks={rollbacks}")
    print(f"  bank stats: {dict(bank.stats)}")
    print("=" * 72)


if __name__ == "__main__":
    demo()
