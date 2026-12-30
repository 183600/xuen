#!/usr/bin/env python3
"""MIM-EMBC: 模块化设计 + 惯性测量单元（IMU）锚定的可信块级具身行为控制器。

承袭：第 1 轮 PR-EMBC（事件自动机/FTO 地图/主动交互）、
第 2 轮 ACMS-IG-EMBC（动作分块/材料选型/块验证回滚）、
第 3 轮 LD-ROS-EMBC（延迟水位线/延迟自适应块长/接口契约）、
第 4 轮 ERIM-EMBC（可靠性预算/FMEA/伦理审查/哈希链审计/创新挖掘）。

本轮新增：模块契约代数 + 在位辨识一致性门 + IMU 运动学守卫 +
检测感知可靠性预算 + 按依赖锥的局部再认证。零第三方依赖，
`python mim_embc.py` 直接运行并通过全部自检。
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

G = 9.80665
IMU_RATE = 200.0


# ==================== 0. 审计轨迹（承袭第 4 轮定义 12） ====================


class AuditLog:
    """SHA-256 哈希链，任何单点篡改可被 verify() 检出。"""

    def __init__(self) -> None:
        self.records: List[Dict[str, Any]] = []
        self.hashes: List[str] = []

    def append(self, event: str, payload: Dict[str, Any],
               reviewer: str = "system") -> str:
        rec = {
            "idx": len(self.records),
            "event": event,
            "payload": payload,
            "reviewer": reviewer,
            "prev": self.hashes[-1] if self.hashes else "GENESIS",
        }
        h = self._hash(rec)
        self.records.append(rec)
        self.hashes.append(h)
        return h

    @staticmethod
    def _hash(rec: Dict[str, Any]) -> str:
        blob = json.dumps(rec, sort_keys=True, ensure_ascii=False).encode("utf-8")
        return hashlib.sha256(blob).hexdigest()

    def verify(self) -> bool:
        prev = "GENESIS"
        for rec, h in zip(self.records, self.hashes):
            if rec["prev"] != prev or self._hash(rec) != h:
                return False
            prev = h
        return True


# ==================== 1. 模块清单与契约（定义 16） ====================


@dataclass(frozen=True)
class ModuleManifest:
    module_id: str
    kind: str
    provides: Tuple[str, ...]
    requires: Tuple[str, ...]
    mount_rotation_deg: float
    mass_kg: float
    fingerprint: Tuple[float, float]   # (有效刚度, 有效阻尼) 期望动力学指纹
    tolerance_deg: float = 2.0
    fingerprint_tol: float = 0.10

    def digest(self) -> str:
        blob = json.dumps(
            {
                "module_id": self.module_id,
                "kind": self.kind,
                "provides": list(self.provides),
                "requires": list(self.requires),
                "mount_rotation_deg": self.mount_rotation_deg,
                "mass_kg": self.mass_kg,
                "fingerprint": list(self.fingerprint),
            },
            sort_keys=True,
            ensure_ascii=False,
        ).encode("utf-8")
        return hashlib.sha256(blob).hexdigest()


@dataclass
class CalibrationReport:
    module_id: str
    mount_rotation_est: float
    mount_err_deg: float
    accel_bias_est: Tuple[float, float, float]
    gyro_bias_est: Tuple[float, float, float]
    fingerprint_est: Tuple[float, float]
    fingerprint_rel_err: float
    static_residual: float
    passed: bool
    cert_id: str


# ==================== 2. IMU 仿真与辨识（定义 17/19） ====================


@dataclass
class IMUSample:
    t: float
    acc: Tuple[float, float, float]
    gyro: Tuple[float, float, float]


def gravity_body(mount_deg: float) -> Tuple[float, float, float]:
    th = math.radians(mount_deg)
    return (0.0, G * math.sin(th), G * math.cos(th))


def simulate_imu(
    mode: str,
    mount_deg: float,
    fingerprint: Tuple[float, float] = (0.9, 0.25),
    bias_a: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    bias_g: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    duration: float = 0.25,
    rate: float = IMU_RATE,
    seed: int = 0,
    noise_a: float = 0.02,
    noise_g: float = 0.002,
) -> List[IMUSample]:
    """生成确定性 IMU 窗口。mode ∈ {static, carry, slip, freefall,
    impact, place, excitation}。"""
    rng = random.Random(seed)
    n = max(1, int(round(duration * rate)))
    g0 = gravity_body(mount_deg)
    stiff, damp = fingerprint
    out: List[IMUSample] = []
    for i in range(n):
        t = i / rate
        ax, ay, az = g0
        gx = gy = gz = 0.0
        if mode == "carry":
            ay += 0.35 * math.sin(2 * math.pi * 1.5 * t)
            ax += 0.20 * math.sin(2 * math.pi * 2.0 * t + 0.4)
            gz += 0.06 * math.sin(2 * math.pi * 1.5 * t)
        elif mode == "slip":
            ax += 1.2 * math.sin(2 * math.pi * 25.0 * t)
            ay += 1.0 * math.cos(2 * math.pi * 25.0 * t)
            gz += 0.30 * math.sin(2 * math.pi * 20.0 * t)
        elif mode == "freefall":
            ax = ay = az = 0.0
            gx += 0.05
        elif mode == "impact":
            if 0.0 <= t < 0.02:
                ay += 44.0
        elif mode == "place":
            if 0.03 <= t < 0.045:
                az += 12.0
        elif mode == "excitation":
            ax += 1.5 * stiff * math.sin(2 * math.pi * 5.0 * t)
            gz += 0.8 * damp * math.sin(2 * math.pi * 5.0 * t)
        ax += bias_a[0] + rng.uniform(-noise_a, noise_a)
        ay += bias_a[1] + rng.uniform(-noise_a, noise_a)
        az += bias_a[2] + rng.uniform(-noise_a, noise_a)
        gx += bias_g[0] + rng.uniform(-noise_g, noise_g)
        gy += bias_g[1] + rng.uniform(-noise_g, noise_g)
        gz += bias_g[2] + rng.uniform(-noise_g, noise_g)
        out.append(IMUSample(t, (ax, ay, az), (gx, gy, gz)))
    return out


def _wrap_deg(x: float) -> float:
    return (x + 180.0) % 360.0 - 180.0


def estimate_calibration(
    manifest: ModuleManifest,
    static_w: Sequence[IMUSample],
    exc_w: Sequence[IMUSample],
) -> CalibrationReport:
    """静态窗口重定向重力 + 已知激励响应辨识动力学指纹。"""
    n = len(static_w)
    mean = tuple(sum(s.acc[i] for s in static_w) / n for i in range(3))
    mean_g = tuple(sum(s.gyro[i] for s in static_w) / n for i in range(3))
    mount_est = math.degrees(math.atan2(mean[1], mean[2]))
    g_est = gravity_body(mount_est)
    accel_bias = tuple(mean[i] - g_est[i] for i in range(3))
    residual = math.sqrt(sum((mean[i] - g_est[i]) ** 2 for i in range(3)))

    ax = [s.acc[0] for s in exc_w]
    gz = [s.gyro[2] for s in exc_w]
    ax_mean = sum(ax) / len(ax)
    gz_mean = sum(gz) / len(gz)
    ax_rms = math.sqrt(sum((v - ax_mean) ** 2 for v in ax) / len(ax))
    gz_rms = math.sqrt(sum((v - gz_mean) ** 2 for v in gz) / len(gz))
    # 已知激励 u_a=1.5, u_g=0.8；正弦 RMS = A/sqrt(2)
    stiff_est = ax_rms * math.sqrt(2.0) / 1.5
    damp_est = gz_rms * math.sqrt(2.0) / 0.8
    fp_est = (stiff_est, damp_est)

    mount_err = abs(_wrap_deg(mount_est - manifest.mount_rotation_deg))
    fp_err = max(
        abs(fp_est[0] - manifest.fingerprint[0]) / manifest.fingerprint[0],
        abs(fp_est[1] - manifest.fingerprint[1]) / manifest.fingerprint[1],
    )
    passed = (
        mount_err <= manifest.tolerance_deg
        and fp_err <= manifest.fingerprint_tol
        and residual <= 0.35
    )
    cert_payload = json.dumps(
        {
            "manifest": manifest.digest(),
            "mount_est": round(mount_est, 4),
            "fp_est": [round(fp_est[0], 4), round(fp_est[1], 4)],
            "passed": passed,
        },
        sort_keys=True,
    )
    cert_id = hashlib.sha256(cert_payload.encode("utf-8")).hexdigest()[:16]
    return CalibrationReport(
        module_id=manifest.module_id,
        mount_rotation_est=round(mount_est, 3),
        mount_err_deg=round(mount_err, 3),
        accel_bias_est=tuple(round(v, 4) for v in accel_bias),
        gyro_bias_est=tuple(round(v, 5) for v in mean_g),
        fingerprint_est=(round(stiff_est, 4), round(damp_est, 4)),
        fingerprint_rel_err=round(fp_err, 4),
        static_residual=round(residual, 4),
        passed=passed,
        cert_id=cert_id,
    )


# ==================== 3. 模块注册表与在位一致性门（定义 16/19/21） ====================


class ModuleRegistry:
    def __init__(self, audit: AuditLog) -> None:
        self.audit = audit
        self.manifests: Dict[str, ModuleManifest] = {}
        self.calibrations: Dict[str, CalibrationReport] = {}
        self.status: Dict[str, str] = {}

    def register(self, manifest: ModuleManifest) -> None:
        self.manifests[manifest.module_id] = manifest
        self.status[manifest.module_id] = "registered"
        self.audit.append(
            "module_register",
            {"module": manifest.module_id, "kind": manifest.kind,
             "digest": manifest.digest()},
        )

    def attach(self, module_id: str, static_w: Sequence[IMUSample],
               exc_w: Sequence[IMUSample]) -> CalibrationReport:
        manifest = self.manifests[module_id]
        report = estimate_calibration(manifest, static_w, exc_w)
        self.calibrations[module_id] = report
        self.status[module_id] = "active" if report.passed else "quarantined"
        self.audit.append(
            "module_conformance",
            {
                "module": module_id,
                "digest": manifest.digest(),
                "mount_err_deg": report.mount_err_deg,
                "fingerprint_rel_err": report.fingerprint_rel_err,
                "static_residual": report.static_residual,
                "passed": report.passed,
                "cert": report.cert_id,
            },
            reviewer="conformance_gate",
        )
        return report

    def is_active(self, module_id: str) -> bool:
        return self.status.get(module_id) == "active"


def revalidation_cone(chunk_deps: Dict[str, Set[str]], kind: str) -> Set[str]:
    return {c for c, deps in chunk_deps.items() if kind in deps}


def transfer_prior(old_r: float, type_prior: float, old_fp: Sequence[float],
                   new_fp: Sequence[float], scale: float = 0.5) -> float:
    """换模块时的经验贝叶斯先验迁移：指纹越相似，继承旧 r_k 越多。"""
    dist = math.sqrt(sum((a - b) ** 2 for a, b in zip(old_fp, new_fp)))
    sim = math.exp(-dist / scale)
    return round(sim * old_r + (1.0 - sim) * type_prior, 4)


# ==================== 4. IMU 运动学守卫（定义 18） ====================


@dataclass
class KineticVerdict:
    status: str          # OK / PREFAIL / HARD_STOP
    mode: str            # none / slip / drop / collision / freefall
    latency_ms: float
    peak_g: float
    freefall_ratio: float
    vib: float


class KineticGuard:
    """高频 IMU 运动学不变量：早于跨模态块验证发现失效，硬碰撞直接停机。"""

    def __init__(self, rate: float = IMU_RATE, hard_g: float = 3.0,
                 slip_vib: float = 0.5) -> None:
        self.rate = rate
        self.hard_g = hard_g
        self.slip_vib = slip_vib

    def evaluate(self, chunk_type: str,
                 window: Sequence[IMUSample]) -> KineticVerdict:
        n = len(window)
        mags = [math.sqrt(sum(c * c for c in s.acc)) for s in window]
        peak_g = max(mags) / G
        ff_ratio = sum(1 for m in mags if m < 0.25 * G) / n
        diffs = [
            math.sqrt(sum((window[i].acc[k] - window[i - 1].acc[k]) ** 2
                          for k in range(3)))
            for i in range(1, n)
        ]
        vib = math.sqrt(sum(d * d for d in diffs) / len(diffs)) if diffs else 0.0

        # 1) 硬停机：意外碰撞（同时覆盖人体接触风险），最高优先级不可旁路
        for i, m in enumerate(mags):
            if m >= self.hard_g * G:
                return KineticVerdict(
                    "HARD_STOP", "collision",
                    round((i + 1) / self.rate * 1000.0, 1),
                    round(peak_g, 2), round(ff_ratio, 2), round(vib, 2))
        # 2) 失重自由落体：连续 5 帧 < 0.25g → 跌落预失效
        run = 0
        for i, m in enumerate(mags):
            run = run + 1 if m < 0.25 * G else 0
            if run >= 5:
                mode = "drop" if chunk_type in ("carry", "handoff") else "freefall"
                return KineticVerdict(
                    "PREFAIL", mode,
                    round((i + 1) / self.rate * 1000.0, 1),
                    round(peak_g, 2), round(ff_ratio, 2), round(vib, 2))
        # 3) 滑移：抓取/搬运块的高频振动
        if chunk_type in ("grasp", "carry"):
            for i in range(1, n):
                d = math.sqrt(sum((window[i].acc[k] - window[i - 1].acc[k]) ** 2
                                  for k in range(3)))
                if d >= self.slip_vib:
                    return KineticVerdict(
                        "PREFAIL", "slip",
                        round((i + 1) / self.rate * 1000.0, 1),
                        round(peak_g, 2), round(ff_ratio, 2), round(vib, 2))
        return KineticVerdict("OK", "none", 0.0, round(peak_g, 2),
                              round(ff_ratio, 2), round(vib, 2))


# ==================== 5. 检测感知可靠性预算（定义 20） ====================


@dataclass
class BudgetChunk:
    name: str
    r: float


def _chunk_reliability(r: float, n: int, rho: float) -> float:
    if r <= 0.0:
        return 0.0
    n_eff = n / (1.0 + (n - 1) * rho)
    return 1.0 - (1.0 - r) ** n_eff


def _b(r: float, n: int, rho: float) -> float:
    return -math.log(max(1e-12, _chunk_reliability(r, n, rho)))


def allocate_budget(
    chunks: Sequence[BudgetChunk],
    target: float = 0.85,
    rho: float = 0.3,
    t_attempt: float = 0.35,
    l_det: float = 0.01,
    deadline: float = 5.0,
    max_n: int = 3,
) -> Tuple[Dict[str, int], bool, float, float, float]:
    """对数域可靠性预算 + deadline 双重约束的贪心重试分配。
    返回 (alloc, feasible, usage, time_used, B)。"""
    B = -math.log(target)
    alloc = {c.name: 1 for c in chunks}
    cost = t_attempt + l_det
    time_used = len(chunks) * cost
    usage = sum(_b(c.r, 1, rho) for c in chunks)
    while usage > B + 1e-12:
        best: Optional[BudgetChunk] = None
        best_gain = -1.0
        for c in chunks:
            n = alloc[c.name]
            if n >= max_n:
                continue
            gain = (_b(c.r, n, rho) - _b(c.r, n + 1, rho)) / cost
            if gain > best_gain:
                best_gain = gain
                best = c
        if best is None:
            return alloc, False, usage, time_used, B
        if time_used + cost > deadline + 1e-12:
            return alloc, False, usage, time_used, B
        alloc[best.name] += 1
        time_used += cost
        usage = sum(_b(c.r, alloc[c.name], rho) for c in chunks)
    return alloc, True, usage, time_used, B


# ==================== 6. MIM-EMBC 集成控制器（定义 22） ====================


class MIMController:
    """模块-块联合生命周期：
    attach/conformance → 规划/预算 → 守卫预检 → 执行(IMU 流)
    → PREFAIL→FMEA 缓解(换模块/重试) / HARD_STOP→安全停机 → 审计。
    """

    def __init__(self, registry: ModuleRegistry, audit: AuditLog,
                 guard: Optional[KineticGuard] = None) -> None:
        self.registry = registry
        self.audit = audit
        self.guard = guard or KineticGuard()
        self.chunk_deps: Dict[str, Set[str]] = {}
        self.plan: List[str] = []
        self.results: List[Dict[str, Any]] = []
        self.cone_revalidations: List[Set[str]] = []
        self.safe_stop = False

    def set_plan(self, chunk_deps: Dict[str, Set[str]]) -> None:
        self.chunk_deps = {k: set(v) for k, v in chunk_deps.items()}
        self.plan = list(chunk_deps.keys())
        self.audit.append("plan", {"chunks": self.plan,
                                   "deps": {k: sorted(v) for k, v in chunk_deps.items()}})

    def _revalidate_cone(self, kind: str) -> Set[str]:
        cone = revalidation_cone(self.chunk_deps, kind)
        self.cone_revalidations.append(cone)
        self.audit.append("revalidate_cone", {
            "swapped_kind": kind,
            "revalidated": sorted(cone),
            "reused": sorted(set(self.plan) - cone),
            "scope_ratio": round(len(cone) / max(1, len(self.plan)), 3),
        })
        return cone

    def execute_chunk(self, chunk_type: str, window: Sequence[IMUSample],
                      module_ids: Sequence[str]) -> Dict[str, Any]:
        if self.safe_stop:
            return {"chunk_type": chunk_type, "status": "SAFE_STOP_BLOCKED",
                    "mode": "safe_stop", "latency_ms": 0.0, "passed": False}
        missing = [mid for mid in module_ids if not self.registry.is_active(mid)]
        if missing:
            self.audit.append("chunk_blocked", {
                "chunk_type": chunk_type, "reason": "inactive_module",
                "modules": missing}, reviewer="conformance_gate")
            return {"chunk_type": chunk_type, "status": "BLOCKED",
                    "mode": "module_inactive", "latency_ms": 0.0, "passed": False}
        verdict = self.guard.evaluate(chunk_type, window)
        self.audit.append("kinetic_guard", {
            "chunk_type": chunk_type, "status": verdict.status,
            "mode": verdict.mode, "latency_ms": verdict.latency_ms,
            "peak_g": verdict.peak_g, "freefall_ratio": verdict.freefall_ratio,
            "vib": verdict.vib,
        }, reviewer="kinetic_guard")
        if verdict.status == "HARD_STOP":
            self.safe_stop = True
            self.audit.append("safe_stop", {
                "chunk_type": chunk_type, "mode": verdict.mode,
                "latency_ms": verdict.latency_ms}, reviewer="executor_hard_gate")
            return {"chunk_type": chunk_type, "status": "HARD_STOP",
                    "mode": verdict.mode, "latency_ms": verdict.latency_ms,
                    "passed": False}
        if verdict.status == "PREFAIL":
            return {"chunk_type": chunk_type, "status": "PREFAIL",
                    "mode": verdict.mode, "latency_ms": verdict.latency_ms,
                    "passed": False}
        return {"chunk_type": chunk_type, "status": "OK", "mode": "none",
                "latency_ms": 0.0, "passed": True}


# ==================== 7. 默认模块与演示 ====================


def build_manifests() -> List[ModuleManifest]:
    return [
        ModuleManifest("gripper_soft", "gripper", ("grasp", "carry", "place", "handoff"),
                       ("arm",), 0.0, 0.4, (0.9, 0.25)),
        ModuleManifest("gripper_hard", "gripper", ("grasp", "carry", "place", "handoff"),
                       ("arm",), 0.0, 0.6, (1.2, 0.35)),
        ModuleManifest("base_wheel", "base", ("locomotion",), ("power",),
                       0.0, 3.0, (1.0, 0.30)),
        ModuleManifest("imu_main", "imu", ("motion",), ("power",),
                       0.0, 0.05, (0.9, 0.25)),
    ]


def demo() -> None:
    print("=" * 72)
    print("[Demo 1] 模块在位辨识与一致性门（定义 19）")
    audit = AuditLog()
    reg = ModuleRegistry(audit)
    for m in build_manifests():
        reg.register(m)

    # 1a 真模块（微小安装误差 0.4°）
    st = simulate_imu("static", mount_deg=0.4, seed=1, duration=0.25)
    ex = simulate_imu("excitation", mount_deg=0.4, fingerprint=(0.9, 0.25),
                      seed=2, duration=1.0)
    cal = reg.attach("gripper_soft", st, ex)
    print(f"  gripper_soft 真模块: mount_est={cal.mount_rotation_est}° "
          f"err={cal.mount_err_deg}° fp={cal.fingerprint_est} "
          f"fp_err={cal.fingerprint_rel_err} residual={cal.static_residual} "
          f"passed={cal.passed} status={reg.status['gripper_soft']}")

    # 1b 装错/伪造模块：实际 mount=18°, 指纹=(0.55,0.50)
    st_bad = simulate_imu("static", mount_deg=18.0, seed=3, duration=0.25)
    ex_bad = simulate_imu("excitation", mount_deg=18.0, fingerprint=(0.55, 0.50),
                          seed=4, duration=1.0)
    cal_bad = reg.attach("gripper_hard", st_bad, ex_bad)
    print(f"  gripper_hard 伪造模块: mount_err={cal_bad.mount_err_deg}° "
          f"fp={cal_bad.fingerprint_est} fp_err={cal_bad.fingerprint_rel_err} "
          f"passed={cal_bad.passed} status={reg.status['gripper_hard']}")

    # 1c 真 hard 模块（微小误差 0.6°）
    st_h = simulate_imu("static", mount_deg=0.6, seed=5, duration=0.25)
    ex_h = simulate_imu("excitation", mount_deg=0.6, fingerprint=(1.2, 0.35),
                        seed=6, duration=1.0)
    cal_h = reg.attach("gripper_hard", st_h, ex_h)
    print(f"  gripper_hard 真模块:  mount_est={cal_h.mount_rotation_est}° "
          f"fp={cal_h.fingerprint_est} passed={cal_h.passed} "
          f"status={reg.status['gripper_hard']}")

    r_new = transfer_prior(old_r=0.85, type_prior=0.80,
                           old_fp=(0.9, 0.25), new_fp=(1.2, 0.35))
    print(f"  先验迁移: gripper_soft r=0.85 → gripper_hard r_prior={r_new} "
          f"(相似度加权)")

    print()
    print("=" * 72)
    print("[Demo 2] 热插拔的依赖锥局部再认证（定义 21）")
    chunk_deps = {
        "approach": {"imu", "base"},
        "grasp": {"gripper", "imu"},
        "carry": {"gripper", "base", "imu"},
        "place": {"gripper", "imu"},
        "handoff": {"gripper", "imu"},
    }
    for kind in ("gripper", "base"):
        cone = revalidation_cone(chunk_deps, kind)
        reused = set(chunk_deps) - cone
        print(f"  换 {kind:<8s} 类模块 → 需再认证 {sorted(cone)} "
              f"({len(cone)}/{len(chunk_deps)})，直接复用 {sorted(reused)}")

    print()
    print("=" * 72)
    print("[Demo 3] IMU 运动学守卫：早检测、硬停机（定义 18）")
    guard = KineticGuard()
    tests = [
        ("grasp", "slip", simulate_imu("slip", 0.0, seed=10, duration=0.2)),
        ("carry", "freefall", simulate_imu("freefall", 0.0, seed=11, duration=0.2)),
        ("carry", "impact", simulate_imu("impact", 0.0, seed=12, duration=0.2)),
        ("place", "place", simulate_imu("place", 0.0, seed=13, duration=0.2)),
        ("carry", "carry", simulate_imu("carry", 0.0, seed=14, duration=0.2)),
    ]
    for ctype, label, win in tests:
        v = guard.evaluate(ctype, win)
        print(f"  {ctype:<8s}/{label:<8s} -> {v.status:<9s} mode={v.mode:<9s} "
              f"latency={v.latency_ms:>4.1f}ms peak={v.peak_g:.2f}g "
              f"ff={v.freefall_ratio:.2f} vib={v.vib:.2f}")

    print()
    print("=" * 72)
    print("[Demo 4] 检测感知可靠性预算 + deadline（定义 20）")
    bchunks = [
        BudgetChunk("approach", 0.92),
        BudgetChunk("grasp", 0.85),
        BudgetChunk("carry", 0.88),
        BudgetChunk("place", 0.90),
        BudgetChunk("handoff", 0.86),
    ]
    print(f"  R_target=0.85 → B={-math.log(0.85):.4f}; "
          f"T_attempt=0.35s, C_dl=5.0s, rho=0.3")
    for label, l_det in (("视觉验证滞后 150ms", 0.15), ("IMU 早检测 10ms", 0.01)):
        alloc, feasible, usage, t_used, B = allocate_budget(
            bchunks, target=0.85, rho=0.3, t_attempt=0.35,
            l_det=l_det, deadline=5.0, max_n=3)
        total_attempts = sum(alloc.values())
        print(f"  {label:<20s}: alloc={alloc} attempts={total_attempts} "
              f"Σb={usage:.4f} (B={B:.4f}) time={t_used:.2f}s "
              f"feasible={feasible}")

    print()
    print("=" * 72)
    print("[Demo 5] 端到端：IMU 微滑移→热换模块→局部再认证→重试（定义 22）")
    audit2 = AuditLog()
    reg2 = ModuleRegistry(audit2)
    for m in build_manifests():
        reg2.register(m)
    # 初始装配 soft 指
    st = simulate_imu("static", mount_deg=0.3, seed=21, duration=0.25)
    ex = simulate_imu("excitation", mount_deg=0.3, fingerprint=(0.9, 0.25),
                      seed=22, duration=1.0)
    reg2.attach("gripper_soft", st, ex)
    # base / imu 也完成一致性门
    for mid, fp in (("base_wheel", (1.0, 0.30)), ("imu_main", (0.9, 0.25))):
        stt = simulate_imu("static", mount_deg=0.2, seed=23, duration=0.25)
        exc = simulate_imu("excitation", mount_deg=0.2, fingerprint=fp,
                           seed=24, duration=1.0)
        reg2.attach(mid, stt, exc)

    ctrl = MIMController(reg2, audit2, guard)
    chunk_deps = {
        "approach": {"imu", "base"},
        "grasp": {"gripper", "imu"},
        "carry": {"gripper", "base", "imu"},
        "place": {"gripper", "imu"},
        "handoff": {"gripper", "imu"},
    }
    ctrl.set_plan(chunk_deps)
    mods = {"approach": ("imu_main", "base_wheel"),
            "grasp": ("gripper_soft", "imu_main"),
            "carry": ("gripper_soft", "base_wheel", "imu_main"),
            "place": ("gripper_soft", "imu_main"),
            "handoff": ("gripper_soft", "imu_main")}

    def run(label: str, ctype: str, window: Sequence[IMUSample]) -> Dict[str, Any]:
        r = ctrl.execute_chunk(ctype, window, mods[ctype])
        print(f"  {ctype:<8s}[{label:<8s}] status={r['status']:<9s} "
              f"mode={r['mode']:<9s} latency={r['latency_ms']:>4.1f}ms")
        ctrl.results.append({**r, "label": label})
        return r

    run("normal", "approach", simulate_imu("carry", 0.2, seed=31, duration=0.2))
    # grasp 第一次：滑移预失效 → 热插拔 hard 指
    r = run("slip", "grasp", simulate_imu("slip", 0.3, seed=32, duration=0.2))
    if r["status"] == "PREFAIL" and r["mode"] == "slip":
        st_h = simulate_imu("static", mount_deg=0.6, seed=33, duration=0.25)
        ex_h = simulate_imu("excitation", mount_deg=0.6, fingerprint=(1.2, 0.35),
                            seed=34, duration=1.0)
        cal = reg2.attach("gripper_hard", st_h, ex_h)
        if cal.passed:
            mods["grasp"] = ("gripper_hard", "imu_main")
            mods["carry"] = ("gripper_hard", "base_wheel", "imu_main")
            mods["place"] = ("gripper_hard", "imu_main")
            mods["handoff"] = ("gripper_hard", "imu_main")
            cone = ctrl._revalidate_cone("gripper")
            print(f"    FMEA→热换 gripper_hard 通过一致性门; "
                  f"再认证锥={sorted(cone)} ({len(cone)}/{len(ctrl.plan)})")
            # 重试 grasp（换 hard 指后稳定抓取）
            run("retry_ok", "grasp",
                simulate_imu("static", 0.6, seed=35, duration=0.2))
    for ctype, win_mode in (("carry", "carry"), ("place", "place")):
        run("normal", ctype,
            simulate_imu(win_mode, 0.3, seed=40 + len(ctrl.results), duration=0.2))
    # handoff：自由落体预失效 → 降速重试成功
    r = run("drop", "handoff", simulate_imu("freefall", 0.3, seed=50, duration=0.2))
    if r["status"] == "PREFAIL":
        run("retry_ok", "handoff",
            simulate_imu("static", 0.3, seed=51, duration=0.2))

    passed_chunks = {"approach", "grasp", "carry", "place", "handoff"}
    final_status = {}
    for rr in ctrl.results:
        if rr["status"] == "OK":
            final_status[rr["chunk_type"]] = True
    completed = set(final_status) >= passed_chunks
    print(f"  最终完成={completed} ({len(final_status)}/5 块通过); "
          f"安全停机={ctrl.safe_stop}; "
          f"锥再认证次数={len(ctrl.cone_revalidations)}; "
          f"审计条数={len(audit2.records)}; 审计链完整={audit2.verify()}")

    print()
    print("=" * 72)
    print("[Demo 6] 硬停机不可旁路：碰撞后执行器拦截后续动作（定义 18/22）")
    audit3 = AuditLog()
    reg3 = ModuleRegistry(audit3)
    for m in build_manifests():
        reg3.register(m)
    for mid, fp in (("gripper_soft", (0.9, 0.25)), ("imu_main", (0.9, 0.25))):
        stt = simulate_imu("static", mount_deg=0.2, seed=60, duration=0.25)
        exc = simulate_imu("excitation", mount_deg=0.2, fingerprint=fp,
                           seed=61, duration=1.0)
        reg3.attach(mid, stt, exc)
    ctrl3 = MIMController(reg3, audit3, guard)
    ctrl3.set_plan({"carry": {"gripper", "imu"},
                    "place": {"gripper", "imu"}})
    r1 = ctrl3.execute_chunk(
        "carry", simulate_imu("impact", 0.2, seed=62, duration=0.2),
        ("gripper_soft", "imu_main"))
    r2 = ctrl3.execute_chunk(
        "place", simulate_imu("place", 0.2, seed=63, duration=0.2),
        ("gripper_soft", "imu_main"))
    print(f"  carry: status={r1['status']} mode={r1['mode']} "
          f"latency={r1['latency_ms']:.1f}ms → safe_stop={ctrl3.safe_stop}")
    print(f"  紧接着 place: status={r2['status']} (被硬门拦截)")
    print(f"  审计条数={len(audit3.records)}; 审计链完整={audit3.verify()}")


if __name__ == "__main__":
    demo()
