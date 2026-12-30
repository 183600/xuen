#!/usr/bin/env python3
"""ITG-EMBC: Inertial-Torque Grounded Embodied Multi-modal Behavioral Controller.

承袭第 1-4 轮：事件自动机 / FTO 地图 / 动作分块与材料选型 /
延迟 deadline 与 ask_feasible / 可靠性预算 + FMEA + 伦理审查 + 哈希链审计。
本轮（第 5 轮，灵感词：惯性测量单元 IMU、力矩传感 torque sensing）新增：
  1. 物理契约（torque + IMU 特征包络）与三值块验证 PASS/FAIL/UNKNOWN；
  2. 传感器完整性自检（卡死/饱和/噪声/IMU 重力一致性/时间戳缺口）；
  3. 物理量驱动的 FMEA 失效诊断（slip/overgrip/drop/mislocalize/path_blocked）；
  4. 传感器不确定性感知的保守可靠性预算（Wilson 下界）；
  5. 跨回合物理签名记忆（EMA，用于先验与离群检测）。

零第三方依赖：python itg_embc.py
"""
from __future__ import annotations

import hashlib
import json
import math
import statistics
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

# ==================== 0. 承袭第 1-4 轮的基础结构（精简） ====================


@dataclass
class Material:
    name: str
    kind: str
    energy: float
    risk: float
    fto: bool
    applies_to: Set[str]
    status: str = "verified"


@dataclass
class Chunk:
    name: str
    chunk_type: str
    materials: List[Material]
    base_success_rate: float
    max_retries: int = 1
    attempts: int = 0
    selected_material: Optional[Material] = None
    passed: bool = False
    review_level: str = "R0"


class AuditLog:
    """哈希链审计（承袭第 4 轮定义 12）。"""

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


class SignatureMemory:
    """跨回合物理签名记忆：key=(chunk_type, material) 的 EMA 特征原型。"""

    def __init__(self, alpha: float = 0.35) -> None:
        self.alpha = alpha
        self.prototypes: Dict[str, List[float]] = {}
        self.counts: Dict[str, int] = {}

    def record(self, key: str, features: List[float]) -> List[float]:
        if key not in self.prototypes:
            self.prototypes[key] = list(features)
            self.counts[key] = 1
        else:
            a = self.alpha
            self.prototypes[key] = [
                (1 - a) * old + a * new
                for old, new in zip(self.prototypes[key], features)]
            self.counts[key] += 1
        return self.prototypes[key]

    def distance(self, key: str, features: List[float]) -> Optional[float]:
        proto = self.prototypes.get(key)
        if proto is None:
            return None
        return math.sqrt(sum((a - b) ** 2 for a, b in zip(proto, features)))


# ==================== 1. 传感器观测、特征与物理契约（定义 16/19） ====================

FEATURE_NAMES = ["torque_mean", "torque_peak", "torque_std",
                 "torque_delta", "tilt_max", "jerk_max"]


@dataclass
class SensorWindow:
    torque: List[float]
    tilt_deg: List[float]
    accel_z_g: List[float]
    gyro: List[float]
    timestamps: List[float] = field(default_factory=list)
    contact_expected: bool = True


def window_features(w: SensorWindow) -> List[float]:
    t = w.torque
    if not t:
        return [0.0] * 6
    torque_mean = sum(t) / len(t)
    torque_peak = max(t)
    torque_std = statistics.pstdev(t) if len(t) > 1 else 0.0
    torque_delta = max((abs(t[i] - t[i - 1]) for i in range(1, len(t))),
                       default=0.0)
    tilt_max = max((abs(x) for x in w.tilt_deg), default=0.0)
    a = w.accel_z_g
    jerk_max = max((abs(a[i] - a[i - 1]) for i in range(1, len(a))),
                   default=0.0)
    return [torque_mean, torque_peak, torque_std, torque_delta,
            tilt_max, jerk_max]


@dataclass
class ContractResult:
    passed: bool
    score: float                 # <=1 通过；越大越偏离契约
    margin: float                # 1 - score
    violations: Dict[str, float]  # 仅记录越界特征及其归一化偏离
    features: List[float]


@dataclass
class PhysicalContract:
    chunk_type: str
    lo: List[float]
    hi: List[float]
    band_ratio: float = 0.15    # 容差带 = 15% * 区间宽度

    def evaluate(self, w: SensorWindow) -> ContractResult:
        feats = window_features(w)
        worst = 0.0
        violations: Dict[str, float] = {}
        for name, x, lo, hi in zip(FEATURE_NAMES, feats, self.lo, self.hi):
            width = max(hi - lo, 1e-6)
            band = max(self.band_ratio * width, 1e-6)
            excess = 0.0
            if x < lo:
                excess = lo - x
            elif x > hi:
                excess = x - hi
            norm = excess / band
            if norm > 0.0:
                violations[name] = round(norm, 3)
            worst = max(worst, norm)
        return ContractResult(passed=worst <= 1.0, score=round(worst, 4),
                              margin=round(1.0 - worst, 4),
                              violations=violations, features=feats)


def build_default_contracts() -> Dict[str, PhysicalContract]:
    return {
        "approach": PhysicalContract(
            "approach", [0.15, 0.25, 0.0, 0.0, 0.0, 0.0],
            [0.95, 1.30, 0.30, 0.55, 12.0, 0.65]),
        "grasp": PhysicalContract(
            "grasp", [3.40, 3.50, 0.0, 0.0, 0.0, 0.0],
            [5.50, 6.50, 0.70, 1.50, 20.0, 1.20]),
        "carry": PhysicalContract(
            "carry", [4.00, 4.10, 0.0, 0.0, 0.0, 0.0],
            [6.00, 7.00, 0.70, 1.20, 25.0, 1.00]),
        "place": PhysicalContract(
            "place", [3.30, 3.40, 0.0, 0.0, 0.0, 0.0],
            [5.20, 6.00, 0.60, 1.00, 20.0, 1.00]),
        "handoff": PhysicalContract(
            "handoff", [2.30, 2.40, 0.0, 0.0, 0.0, 0.0],
            [4.00, 4.80, 0.60, 1.00, 20.0, 1.00]),
    }


# ==================== 2. 传感器完整性自检（定义 20） ====================


class SensorIntegrityMonitor:
    """卡死/饱和/噪声/IMU 重力一致性/时间戳缺口检查。"""

    def __init__(self, stuck_eps: float = 1e-6,
                 torque_sat: float = 9.5, noise_max: float = 3.5,
                 accel_tol: float = 0.25, gap_max: float = 0.25) -> None:
        self.stuck_eps = stuck_eps
        self.torque_sat = torque_sat
        self.noise_max = noise_max
        self.accel_tol = accel_tol
        self.gap_max = gap_max

    def check(self, w: SensorWindow) -> Tuple[bool, List[str]]:
        reasons: List[str] = []
        if len(w.torque) < 2:
            reasons.append("short_window")
        if w.torque and max(w.torque) - min(w.torque) <= self.stuck_eps:
            reasons.append("torque_stuck")
        if w.torque and max(w.torque) >= self.torque_sat:
            reasons.append("torque_saturated")
        if len(w.torque) > 1 and statistics.pstdev(w.torque) > self.noise_max:
            reasons.append("torque_noise")
        if w.gyro and max(abs(g) for g in w.gyro) < 0.05:
            if abs(statistics.mean(w.accel_z_g) - 1.0) > self.accel_tol:
                reasons.append("imu_gravity_inconsistent")
        if len(w.timestamps) > 1:
            if any(w.timestamps[i] - w.timestamps[i - 1] > self.gap_max
                   for i in range(1, len(w.timestamps))):
                reasons.append("timestamp_gap")
        return (len(reasons) == 0, reasons)


@dataclass
class PhysVerdict:
    status: str                  # PASS / FAIL / UNKNOWN
    score: float
    margin: float
    integrity_ok: bool
    integrity_reasons: List[str]
    violations: Dict[str, float]
    features: List[float]


class ProprioceptiveVerifier:
    """review-then-act 的物理版：完整性门 → 物理契约 → 三值验证。"""

    def __init__(self, contracts: Dict[str, PhysicalContract],
                 integrity: Optional[SensorIntegrityMonitor] = None) -> None:
        self.contracts = contracts
        self.integrity = integrity or SensorIntegrityMonitor()

    def contract_for(self, chunk_type: str,
                     material: Optional[str] = None) -> PhysicalContract:
        if material and f"{chunk_type}@{material}" in self.contracts:
            return self.contracts[f"{chunk_type}@{material}"]
        return self.contracts[chunk_type]

    def verify(self, chunk_type: str, material: Optional[str],
               window: SensorWindow, semantic_ok: bool = True) -> PhysVerdict:
        ok, reasons = self.integrity.check(window)
        res = self.contract_for(chunk_type, material).evaluate(window)
        if not ok:
            return PhysVerdict("UNKNOWN", res.score, res.margin, False,
                               reasons, res.violations, res.features)
        if semantic_ok and res.passed:
            return PhysVerdict("PASS", res.score, res.margin, True, [],
                               res.violations, res.features)
        return PhysVerdict("FAIL", res.score, res.margin, True, [],
                           res.violations, res.features)


# ==================== 3. 物理量驱动的 FMEA（定义 18） ====================


@dataclass
class PhysicalFMEARule:
    mode: str
    severity: float
    occurrence: float
    detection: float
    detector: Callable[[SensorWindow, List[float]], bool]
    mitigation: str             # retry / swap_material / degrade / escalate

    @property
    def rpn(self) -> float:
        return self.severity * self.occurrence * self.detection


def _last(w: SensorWindow) -> float:
    return w.torque[-1] if w.torque else 0.0


def build_physical_fmea() -> Dict[str, List[PhysicalFMEARule]]:
    grasp = [
        PhysicalFMEARule(
            "mislocalize", 6, 4, 5,
            lambda w, f: f[0] < 1.0 and w.contact_expected, "retry"),
        PhysicalFMEARule(
            "slip", 7, 5, 3,
            lambda w, f: f[2] > 0.6 and f[0] < 3.5, "swap_material"),
        PhysicalFMEARule(
            "overgrip", 8, 3, 4,
            lambda w, f: f[1] > 6.5, "degrade"),
    ]
    carry = [
        PhysicalFMEARule(
            "drop", 9, 4, 3,
            lambda w, f: _last(w) < 1.0 and f[1] > 2.0, "degrade"),
        PhysicalFMEARule(
            "path_blocked", 5, 5, 2,
            lambda w, f: f[3] > 2.0 and f[4] > 10.0, "retry"),
    ]
    generic = [
        PhysicalFMEARule(
            "comm_loss", 6, 4, 2,
            lambda w, f: f[0] < 0.05 and w.contact_expected, "retry"),
    ]
    return {"grasp": grasp, "carry": carry, "place": generic,
            "handoff": generic, "approach": generic}


def diagnose_physical(window: SensorWindow,
                      rules: List[PhysicalFMEARule]
                      ) -> Optional[PhysicalFMEARule]:
    feats = window_features(window)
    for rule in sorted(rules, key=lambda r: -r.rpn):
        try:
            if rule.detector(window, feats):
                return rule
        except Exception:
            continue
    return None


# ==================== 4. 传感器不确定性感知的可靠性预算（定义 17/21） ====================


class CalibratedReliabilityBudget:
    """保守下界 r^- (Wilson) 进入第 4 轮对数域预算 b_k=-log R_k(n)。"""

    def __init__(self, target: float = 0.85, retry_corr: float = 0.3,
                 sensor_uncertainty: float = 1.0, n_calib: int = 100,
                 z: float = 1.0) -> None:
        self.target = target
        self.retry_corr = retry_corr
        self.sensor_uncertainty = sensor_uncertainty
        self.n_calib = n_calib
        self.z = z

    def lower_rate(self, p_hat: float) -> float:
        n = self.n_calib
        z = self.z
        denom = 1.0 + z * z / n
        center = (p_hat + z * z / (2.0 * n)) / denom
        margin = (z / denom) * math.sqrt(
            p_hat * (1.0 - p_hat) / n + z * z / (4.0 * n * n))
        return max(0.0, center - self.sensor_uncertainty * margin)

    def chunk_reliability(self, r: float, n: int) -> float:
        if r <= 0.0:
            return 0.0
        n_eff = n / (1.0 + (n - 1) * self.retry_corr)
        return 1.0 - (1.0 - r) ** n_eff

    def _b(self, r: float, n: int) -> float:
        return -math.log(max(1e-9, self.chunk_reliability(r, n)))

    def allocate(self, chunks: List[Chunk], retry_cost: float = 0.35,
                 max_n: int = 3) -> Tuple[Dict[str, int], bool, float]:
        budget = -math.log(self.target)
        alloc: Dict[str, int] = {c.name: 1 for c in chunks}
        usage = sum(self._b(self.lower_rate(c.base_success_rate), 1)
                    for c in chunks)
        while usage > budget:
            best, best_gain = None, 0.0
            for c in chunks:
                n = alloc[c.name]
                if n >= max_n:
                    continue
                r = self.lower_rate(c.base_success_rate)
                gain = (self._b(r, n) - self._b(r, n + 1)) / retry_cost
                if gain > best_gain:
                    best, best_gain = c, gain
            if best is None:
                return alloc, False, usage
            n = alloc[best.name]
            r = self.lower_rate(best.base_success_rate)
            usage -= self._b(r, n) - self._b(r, n + 1)
            alloc[best.name] = n + 1
        return alloc, True, usage


# ==================== 5. 集成控制器（定义 19/22） ====================


class MaterialSelector:
    def __init__(self, material_lib: Dict[str, Material]) -> None:
        self.material_lib = material_lib
        self.last_candidates: List[Material] = []

    def select(self, chunk: Chunk) -> Optional[Material]:
        pool = chunk.materials or list(self.material_lib.values())
        pool = [m for m in pool if m.fto]
        pool.sort(key=lambda m: m.energy + m.risk)
        self.last_candidates = pool
        return pool[0] if pool else None

    def next_alternative(self, current: Optional[Material]) -> Optional[Material]:
        for m in self.last_candidates:
            if current is None or m.name != current.name:
                return m
        return None


class ITGController:
    """Inertial-Torque Grounded 可信块生命周期控制器。"""

    def __init__(self, material_lib: Dict[str, Material],
                 target_reliability: float = 0.85,
                 sensor_uncertainty: float = 1.0) -> None:
        self.material_lib = material_lib
        self.selector = MaterialSelector(material_lib)
        self.audit = AuditLog()
        self.memory = SignatureMemory()
        self.verifier = ProprioceptiveVerifier(build_default_contracts())
        self.budget = CalibratedReliabilityBudget(
            target_reliability, sensor_uncertainty=sensor_uncertainty)
        self.fmea = build_physical_fmea()
        self.chunks: List[Chunk] = []
        self.budget_feasible = True
        self.budget_usage = 0.0
        self.degrade_factor = 1.0
        self.pain: Dict[str, int] = {}

    def plan(self, chunks: List[Chunk]) -> List[Chunk]:
        self.chunks = chunks
        alloc, feasible, usage = self.budget.allocate(chunks)
        for c in chunks:
            c.max_retries = alloc[c.name] - 1
        self.budget_feasible = feasible
        self.budget_usage = usage
        self.audit.append("reliability_budget", {
            "target": self.budget.target,
            "sensor_uncertainty": self.budget.sensor_uncertainty,
            "feasible": feasible, "usage": round(usage, 4), "alloc": alloc})
        return chunks

    def preflight(self, chunk: Chunk) -> str:
        if not self.budget_feasible:
            self.degrade_factor = 0.6
            self.audit.append("degrade_mode",
                              {"reason": "budget_infeasible",
                               "chunk": chunk.name})
        mat = self.selector.select(chunk)
        chunk.selected_material = mat
        if mat is None:
            return "NO_MATERIAL"
        self.audit.append("preflight_pass", {
            "chunk": chunk.name, "material": mat.name,
            "degrade_factor": self.degrade_factor})
        return "ACT"

    def execute_chunk(self, chunk: Chunk, windows: List[SensorWindow],
                      semantic_flags: Optional[List[bool]] = None
                      ) -> Dict[str, Any]:
        trace: Dict[str, Any] = {"chunk": chunk.name, "attempts": 0,
                                 "mitigations": [], "passed": False,
                                 "status": "FAIL"}
        while True:
            idx = min(chunk.attempts, len(windows) - 1)
            window = windows[idx]
            chunk.attempts += 1
            trace["attempts"] = chunk.attempts
            sem_ok = (semantic_flags[min(idx, len(semantic_flags) - 1)]
                      if semantic_flags else True)
            material_name = (chunk.selected_material.name
                             if chunk.selected_material else None)
            verdict = self.verifier.verify(chunk.chunk_type, material_name,
                                           window, sem_ok)
            if verdict.status == "PASS":
                trace["passed"] = True
                trace["status"] = "PASS"
                key = f"{chunk.chunk_type}@{material_name}"
                self.memory.record(key, verdict.features)
                self.audit.append("chunk_result", {
                    "chunk": chunk.name, "passed": True,
                    "attempts": chunk.attempts,
                    "material": material_name,
                    "contract_score": verdict.score,
                    "signature_distance": round(
                        self.memory.distance(key, verdict.features) or 0.0, 3)})
                break
            if verdict.status == "UNKNOWN":
                trace["status"] = "SENSOR_UNTRUSTED"
                trace["mitigations"].append(
                    {"mode": "sensor_fault", "action": "safe_hold"})
                self.pain[f"{chunk.chunk_type}:sensor_fault"] = (
                    self.pain.get(f"{chunk.chunk_type}:sensor_fault", 0) + 1)
                self.audit.append("sensor_fault", {
                    "chunk": chunk.name, "reasons": verdict.integrity_reasons,
                    "action": "safe_hold"})
                self.audit.append("chunk_result", {
                    "chunk": chunk.name, "passed": False,
                    "attempts": chunk.attempts,
                    "material": material_name,
                    "status": "SENSOR_UNTRUSTED"})
                break
            # FAIL：按物理 FMEA 诊断
            rule = diagnose_physical(window, self.fmea.get(chunk.chunk_type, []))
            mode_name = rule.mode if rule else "unknown"
            mitigation = rule.mitigation if rule else "retry"
            if chunk.attempts > chunk.max_retries + 1:
                mitigation = "escalate"
            trace["mitigations"].append(
                {"mode": mode_name, "action": mitigation})
            self.pain[f"{chunk.chunk_type}:{mode_name}"] = (
                self.pain.get(f"{chunk.chunk_type}:{mode_name}", 0) + 1)
            self.audit.append("fmea_mitigation", {
                "chunk": chunk.name, "mode": mode_name,
                "action": mitigation, "attempt": chunk.attempts,
                "violations": verdict.violations})
            if mitigation == "escalate":
                trace["status"] = "ESCALATED"
                self.audit.append("chunk_result", {
                    "chunk": chunk.name, "passed": False,
                    "attempts": chunk.attempts,
                    "material": material_name, "status": "ESCALATED"})
                break
            if mitigation == "swap_material":
                alt = self.selector.next_alternative(chunk.selected_material)
                if alt is not None:
                    chunk.selected_material = alt
                    self.audit.append("material_swap", {
                        "chunk": chunk.name, "to": alt.name})
            if mitigation == "degrade":
                self.degrade_factor = max(0.4, self.degrade_factor * 0.7)
        chunk.passed = trace["passed"]
        return trace


# ==================== 6. 默认库、传感器窗口与演示 ====================


def build_default_materials() -> Dict[str, Material]:
    return {
        "soft_gripper": Material("soft_gripper", "gripper", 0.4, 0.2, True,
                                 {"grasp", "handoff", "place", "any"}),
        "hard_gripper": Material("hard_gripper", "gripper", 0.6, 0.4, True,
                                 {"grasp", "carry", "place", "any"}),
        "magnetic_gripper": Material("magnetic_gripper", "gripper", 0.3, 0.3,
                                     False, {"carry", "place"}),
        "low_impedance": Material("low_impedance", "impedance", 0.3, 0.2, True,
                                  {"grasp", "handoff", "place", "any"}),
        "high_impedance": Material("high_impedance", "impedance", 0.5, 0.3,
                                   True, {"carry"}),
        "wheel": Material("wheel", "locomotion", 0.2, 0.1, True,
                          {"navigate", "carry"}),
        "leg": Material("leg", "locomotion", 0.7, 0.3, True,
                        {"navigate", "carry"}),
    }


def make_chunk(name: str, chunk_type: str, r: float,
               lib: Dict[str, Material]) -> Chunk:
    mats = [m for m in lib.values()
            if m.fto and (chunk_type in m.applies_to or "any" in m.applies_to)]
    return Chunk(name=name, chunk_type=chunk_type, materials=mats,
                 base_success_rate=r)


def make_window(torque: List[float], tilt: Optional[List[float]] = None,
                accel: Optional[List[float]] = None,
                gyro: Optional[List[float]] = None,
                contact_expected: bool = True) -> SensorWindow:
    n = len(torque)
    return SensorWindow(
        torque=torque,
        tilt_deg=tilt if tilt is not None else [2.0 + 0.3 * (i % 3)
                                                for i in range(n)],
        accel_z_g=accel if accel is not None else [1.0, 1.02, 0.99, 1.01,
                                                   1.0, 0.98][:n],
        gyro=gyro if gyro is not None else [0.2] * n,
        timestamps=[0.1 * i for i in range(n)],
        contact_expected=contact_expected)


GOOD_APPROACH = make_window([0.45, 0.50, 0.48, 0.52, 0.47, 0.49])
GOOD_GRASP = make_window([4.00, 4.05, 4.02, 3.98, 4.01, 4.03])
SLIP_GRASP = make_window([4.80, 3.20, 2.10, 1.50, 1.20, 1.00],
                         tilt=[2.0, 3.0, 5.0, 7.0, 8.0, 8.5],
                         accel=[1.0, 1.1, 1.3, 1.5, 1.4, 1.2])
STUCK_TORQUE = make_window([4.50, 4.50, 4.50, 4.50, 4.50, 4.50])
GOOD_CARRY = make_window([4.80, 4.78, 4.82, 4.79, 4.81, 4.80])
GOOD_PLACE = make_window([4.00, 4.02, 3.99, 4.01, 4.00, 4.03])
GOOD_HANDOFF = make_window([3.00, 3.02, 2.99, 3.01, 3.00, 3.03])


def demo_budget() -> None:
    print("=" * 72)
    print("[Demo 1] 传感器不确定性感知的保守可靠性预算（定义 17/21）")
    lib = build_default_materials()
    rates = [0.92, 0.85, 0.88, 0.90, 0.86]
    types = ["approach", "grasp", "carry", "place", "handoff"]
    chunks = [make_chunk(f"chunk_{i}_{t}", t, r, lib)
              for i, (t, r) in enumerate(zip(types, rates))]
    budget = CalibratedReliabilityBudget(target=0.85, sensor_uncertainty=1.0)
    B = -math.log(0.85)
    nominal_once = sum(-math.log(r) for r in rates)
    lower = [round(budget.lower_rate(r), 4) for r in rates]
    conservative_once = sum(-math.log(max(1e-9, budget.lower_rate(r)))
                            for r in rates)
    alloc, feasible, usage = budget.allocate(chunks)
    print(f"  B=-log(0.85)={B:.4f}; 名义一次Σb={nominal_once:.4f}; "
          f"保守下界 r^-={lower}")
    print(f"  保守一次Σb={conservative_once:.4f} > B → 需重试；"
          f"alloc={alloc}, usage={usage:.4f}, feasible={feasible}")
    high = CalibratedReliabilityBudget(target=0.85, sensor_uncertainty=3.0)
    alloc2, feasible2, usage2 = high.allocate(chunks)
    print(f"  传感器不确定性×3（Sim2Real 失配）→ usage={usage2:.4f}, "
          f"feasible={feasible2} → 触发降级档位")
    print(f"  低 r_k 块获得更多重试: {alloc}")


def demo_verify() -> None:
    print()
    print("=" * 72)
    print("[Demo 2] 物理契约三值验证 + 传感器完整性自检（定义 16/19/20）")
    verifier = ProprioceptiveVerifier(build_default_contracts())
    cases = [
        ("正常抓取", "grasp", "low_impedance", GOOD_GRASP),
        ("滑落抓取", "grasp", "low_impedance", SLIP_GRASP),
        ("力矩传感器卡死", "grasp", "soft_gripper", STUCK_TORQUE),
    ]
    for desc, ctype, mat, win in cases:
        v = verifier.verify(ctype, mat, win, semantic_ok=True)
        print(f"  {desc:<14s} -> {v.status:<7s} score={v.score:.3f} "
              f"margin={v.margin:.3f} reasons={v.integrity_reasons} "
              f"viol={v.violations}")
    print("  说明：卡死传感器即使读数落在正常区间，也因完整性门返回 UNKNOWN，"
          "绝不静默 PASS。")


def demo_fmea() -> None:
    print()
    print("=" * 72)
    print("[Demo 3] 物理量驱动的 FMEA 诊断（定义 18）")
    rules = build_physical_fmea()
    cases = [
        ("grasp 滑落", "grasp", SLIP_GRASP),
        ("grasp 过压", "grasp",
         make_window([5.0, 6.0, 7.0, 7.8, 8.0, 7.9])),
        ("carry 掉落", "carry",
         make_window([4.8, 4.7, 4.6, 2.0, 0.5, 0.2],
                     accel=[1.0, 1.0, 1.1, 0.7, 0.5, 1.6],
                     tilt=[3, 4, 5, 9, 14, 18])),
    ]
    for desc, ctype, win in cases:
        rule = diagnose_physical(win, rules.get(ctype, []))
        print(f"  {desc:<12s} -> mode={rule.mode if rule else None} "
              f"rpn={rule.rpn if rule else '-'} "
              f"mitigation={rule.mitigation if rule else '-'}")


def demo_memory() -> None:
    print()
    print("=" * 72)
    print("[Demo 4] 跨回合物理签名记忆与离群检测（定义 22）")
    mem = SignatureMemory()
    f_good = window_features(GOOD_GRASP)
    proto = mem.record("grasp@low_impedance", f_good)
    d_good = mem.distance("grasp@low_impedance", f_good)
    d_slip = mem.distance("grasp@low_impedance", window_features(SLIP_GRASP))
    print(f"  原型={[round(x, 3) for x in proto]}")
    print(f"  正常窗口到原型距离={d_good:.3f}；滑落窗口距离={d_slip:.3f} "
          f"→ 高离群可作为未建模失效预警")


def demo_end_to_end() -> None:
    print()
    print("=" * 72)
    print("[Demo 5] 端到端 ITG-EMBC：物理契约→FMEA 换材→签名记忆→审计链")
    lib = build_default_materials()
    chunks = [
        make_chunk("chunk_0_approach", "approach", 0.92, lib),
        make_chunk("chunk_1_grasp", "grasp", 0.85, lib),
        make_chunk("chunk_2_carry", "carry", 0.88, lib),
        make_chunk("chunk_3_place", "place", 0.90, lib),
        make_chunk("chunk_4_handoff", "handoff", 0.86, lib),
    ]
    ctrl = ITGController(lib, target_reliability=0.85, sensor_uncertainty=1.0)
    ctrl.plan(chunks)
    streams = [
        [GOOD_APPROACH],
        [SLIP_GRASP, GOOD_GRASP],
        [GOOD_CARRY],
        [GOOD_PLACE],
        [GOOD_HANDOFF],
    ]
    for chunk, windows in zip(ctrl.chunks, streams):
        decision = ctrl.preflight(chunk)
        trace = ctrl.execute_chunk(chunk, windows)
        mit = ",".join(f"{m['mode']}->{m['action']}"
                       for m in trace["mitigations"]) or "-"
        print(f"  {chunk.name:<18s} material="
              f"{str(chunk.selected_material.name if chunk.selected_material else None):<14s}"
              f" status={trace['status']:<7s} attempts={trace['attempts']} "
              f"mit=[{mit}]")
    n_pass = sum(1 for c in ctrl.chunks if c.passed)
    print(f"  块通过 {n_pass}/{len(ctrl.chunks)}; 预算 feasible="
          f"{ctrl.budget_feasible} usage={ctrl.budget_usage:.4f}; "
          f"痛点={ctrl.pain}; 审计条数={len(ctrl.audit.records)}; "
          f"审计链完整={ctrl.audit.verify()}")
    # 传感器故障场景：坏传感器绝不能静默通过
    ctrl2 = ITGController(lib, target_reliability=0.85)
    chunk = make_chunk("grasp_fault", "grasp", 0.85, lib)
    ctrl2.plan([chunk])
    ctrl2.preflight(chunk)
    tr = ctrl2.execute_chunk(chunk, [STUCK_TORQUE])
    print(f"  传感器故障回合: status={tr['status']} passed={tr['passed']} "
          f"mit={tr['mitigations']} audit_ok={ctrl2.audit.verify()}")


def demo() -> None:
    demo_budget()
    demo_verify()
    demo_fmea()
    demo_memory()
    demo_end_to_end()
    print("=" * 72)


if __name__ == "__main__":
    demo()
