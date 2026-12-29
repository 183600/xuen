#!/usr/bin/env python3
"""CARE-EMBC: Compliant Admittance & Reachability-safe End-effector control
with trust-calibrated human collaboration, built on the ERIM-EMBC chunk
lifecycle (budget / FMEA / ethics / hash-chain audit) from round 4.
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

Vec = Tuple[float, float]


def vadd(a: Vec, b: Vec) -> Vec:
    return (a[0] + b[0], a[1] + b[1])


def vsub(a: Vec, b: Vec) -> Vec:
    return (a[0] - b[0], a[1] - b[1])


def vmul(a: Vec, s: float) -> Vec:
    return (a[0] * s, a[1] * s)


def vdot(a: Vec, b: Vec) -> float:
    return a[0] * b[0] + a[1] * b[1]


def vnorm(a: Vec) -> float:
    return math.hypot(a[0], a[1])


def vclip(a: Vec, max_norm: float) -> Vec:
    n = vnorm(a)
    if n <= max_norm or n < 1e-12:
        return a
    return vmul(a, max_norm / n)


def clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


# ==================== 0. 承袭第 4 轮：哈希链审计 ====================


class AuditLog:
    def __init__(self) -> None:
        self.records: List[Dict[str, Any]] = []
        self.hashes: List[str] = []

    def append(self, event: str, payload: Dict[str, Any],
               reviewer: str = "system") -> str:
        rec = {"idx": len(self.records), "event": event,
               "payload": payload, "reviewer": reviewer,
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

    def count(self, event: str) -> int:
        return sum(1 for r in self.records if r["event"] == event)


# ==================== 1. 末端执行器：两连杆平面臂 + 任务空间控制 ====================


class TwoLinkArm:
    """平面两连杆臂（解析 FK/Jacobian）；速度层积分，用于验证 DLS/零空间/奇异规避。"""

    def __init__(self, l1: float = 1.0, l2: float = 1.0,
                 q: Vec = (0.6, 1.2)) -> None:
        self.l1 = l1
        self.l2 = l2
        self.q: Vec = q
        self.q_min: Vec = (-2.8, 0.08)
        self.q_max: Vec = (2.8, 2.9)
        self.qd_max: Vec = (2.2, 2.2)

    def fk(self, q: Optional[Vec] = None) -> Vec:
        q1, q2 = self.q if q is None else q
        x = self.l1 * math.cos(q1) + self.l2 * math.cos(q1 + q2)
        y = self.l1 * math.sin(q1) + self.l2 * math.sin(q1 + q2)
        return (x, y)

    def jacobian(self, q: Optional[Vec] = None) -> Tuple[Tuple[float, float], Tuple[float, float]]:
        q1, q2 = self.q if q is None else q
        s1, c1 = math.sin(q1), math.cos(q1)
        s12, c12 = math.sin(q1 + q2), math.cos(q1 + q2)
        return ((-self.l1 * s1 - self.l2 * s12, -self.l2 * s12),
                (self.l1 * c1 + self.l2 * c12, self.l2 * c12))

    def manipulability(self, q: Optional[Vec] = None) -> float:
        q1, q2 = self.q if q is None else q
        return abs(self.l1 * self.l2 * math.sin(q2))

    def damping(self, q: Optional[Vec] = None) -> float:
        m = self.manipulability(q)
        return 0.03 + 0.25 * max(0.0, 1.0 - m / 0.35)

    def clamp_joint_velocity(self, qd: Vec) -> Vec:
        qd = (clamp(qd[0], -self.qd_max[0], self.qd_max[0]),
              clamp(qd[1], -self.qd_max[1], self.qd_max[1]))
        out = list(qd)
        for i in range(2):
            if self.q[i] <= self.q_min[i] + 1e-3 and out[i] < 0:
                out[i] = 0.0
            if self.q[i] >= self.q_max[i] - 1e-3 and out[i] > 0:
                out[i] = 0.0
        return (out[0], out[1])

    def integrate(self, qd: Vec, dt: float) -> None:
        self.q = (clamp(self.q[0] + qd[0] * dt, self.q_min[0], self.q_max[0]),
                  clamp(self.q[1] + qd[1] * dt, self.q_min[1], self.q_max[1]))


def matmul(A: Tuple[Tuple[float, float], Tuple[float, float]],
           B: Tuple[Tuple[float, float], Tuple[float, float]]
           ) -> Tuple[Tuple[float, float], Tuple[float, float]]:
    return ((A[0][0] * B[0][0] + A[0][1] * B[1][0],
             A[0][0] * B[0][1] + A[0][1] * B[1][1]),
            (A[1][0] * B[0][0] + A[1][1] * B[1][0],
             A[1][0] * B[0][1] + A[1][1] * B[1][1]))


def matvec(A: Tuple[Tuple[float, float], Tuple[float, float]], v: Vec) -> Vec:
    return (A[0][0] * v[0] + A[0][1] * v[1],
            A[1][0] * v[0] + A[1][1] * v[1])


def dls_pinv(J: Tuple[Tuple[float, float], Tuple[float, float]], lam: float
             ) -> Tuple[Tuple[float, float], Tuple[float, float]]:
    a, b = J[0]
    c, d = J[1]
    m00 = a * a + b * b + lam * lam
    m01 = a * c + b * d
    m11 = c * c + d * d + lam * lam
    det = m00 * m11 - m01 * m01
    inv00, inv01 = m11 / det, -m01 / det
    inv10, inv11 = -m01 / det, m00 / det
    return ((a * inv00 + c * inv10, a * inv01 + c * inv11),
            (b * inv00 + d * inv10, b * inv01 + d * inv11))


# ==================== 2. 人机协作：分离监控 / 信任校准 / 导纳 / 抓取力 ====================


@dataclass
class HumanState:
    p: Vec = (2.0, 1.0)
    v: Vec = (0.0, 0.0)
    radius: float = 0.30
    hand_p: Vec = (2.0, 1.0)
    hand_v: Vec = (0.0, 0.0)
    ready: bool = False
    consent: bool = True
    grip_confirmed: bool = False
    sigma_v: float = 0.15


@dataclass
class SafetyAssessment:
    min_distance: float
    required_separation: float
    scale: float
    stop: bool


class SeparationMonitor:
    """速度-分离监控（ISO/TS 15066 风格）：预测可达集 + 需求分离 + 速度缩放。"""

    def __init__(self, robot_radius: float = 0.25, margin: float = 0.08,
                 t_react: float = 0.15, t_brake: float = 0.25,
                 horizon: float = 0.8, steps: int = 16,
                 warn_gap: float = 0.6) -> None:
        self.robot_radius = robot_radius
        self.margin = margin
        self.t_react = t_react
        self.t_brake = t_brake
        self.horizon = horizon
        self.steps = steps
        self.warn_gap = warn_gap

    def assess(self, p_e: Vec, v_e: Vec, human: HumanState) -> SafetyAssessment:
        d_min = float("inf")
        for i in range(self.steps + 1):
            t = self.horizon * i / self.steps
            pe = vadd(p_e, vmul(v_e, t))
            ph = vadd(human.p, vmul(human.v, t))
            d_surface = (vnorm(vsub(pe, ph))
                         - self.robot_radius - human.radius
                         - human.sigma_v * t)
            d_min = min(d_min, d_surface)
        v_rel = vnorm(vsub(v_e, human.v))
        s_req = v_rel * (self.t_react + self.t_brake) + self.margin
        if d_min <= s_req:
            return SafetyAssessment(d_min, s_req, 0.0, True)
        d_warn = s_req + self.warn_gap
        scale = clamp((d_min - s_req) / max(1e-9, d_warn - s_req), 0.0, 1.0)
        return SafetyAssessment(d_min, s_req, scale, False)


@dataclass
class TrustDecision:
    trust: float
    competence: float
    error: float
    regime: str
    alpha: float
    explain_required: bool
    verify_required: bool


class TrustCalibrator:
    """信任-能力校准：over-trust 触发解释+复核，under-trust 触发共享与证据展示。"""

    def __init__(self, trust: float = 0.50, competence: float = 0.60,
                 eta_t: float = 0.20, eta_c: float = 0.25,
                 eps: float = 0.12) -> None:
        self.trust = trust
        self.competence = competence
        self.eta_t = eta_t
        self.eta_c = eta_c
        self.eps = eps

    def update_competence(self, success: float) -> None:
        self.competence = clamp(
            self.competence + self.eta_c * (success - self.competence), 0.0, 1.0)

    def update_trust(self, signal: float) -> None:
        self.trust = clamp(
            self.trust + self.eta_t * (signal - self.trust), 0.0, 1.0)

    def decide(self) -> TrustDecision:
        err = self.trust - self.competence
        if err > self.eps:
            return TrustDecision(self.trust, self.competence, err, "over_trust",
                                 alpha=0.20, explain_required=True,
                                 verify_required=True)
        if err < -self.eps:
            return TrustDecision(self.trust, self.competence, err, "under_trust",
                                 alpha=0.45, explain_required=True,
                                 verify_required=False)
        return TrustDecision(self.trust, self.competence, err, "calibrated",
                             alpha=0.15, explain_required=False,
                             verify_required=False)


class PassivityBoundedAdmittance:
    """任务空间导纳：M v̇ + D v + K x = F_human，并用能量罐强制 E ≤ E0 + ∫F·v dt。"""

    def __init__(self, M: float = 0.6, D: float = 5.0, K: float = 3.0,
                 E0: float = 0.15) -> None:
        self.M = M
        self.D = D
        self.K = K
        self.E0 = E0
        self.x: Vec = (0.0, 0.0)
        self.v: Vec = (0.0, 0.0)
        self.work_in = 0.0
        self.tank = E0
        self.clamps = 0
        self.min_tank = E0

    def reset(self) -> None:
        self.x = (0.0, 0.0)
        self.v = (0.0, 0.0)
        self.work_in = 0.0
        self.tank = self.E0
        self.min_tank = self.E0

    def update(self, F_ext: Vec, dt: float) -> Vec:
        self.work_in += vdot(F_ext, self.v) * dt
        ax = (F_ext[0] - self.D * self.v[0] - self.K * self.x[0]) / self.M
        ay = (F_ext[1] - self.D * self.v[1] - self.K * self.x[1]) / self.M
        v_new = (self.v[0] + ax * dt, self.v[1] + ay * dt)
        x_new = (self.x[0] + v_new[0] * dt, self.x[1] + v_new[1] * dt)
        E_new = 0.5 * self.M * vdot(v_new, v_new) + 0.5 * self.K * vdot(x_new, x_new)
        allowed = max(0.0, self.E0 + self.work_in)
        if E_new > allowed + 1e-12 and E_new > 1e-12:
            factor = math.sqrt(allowed / E_new)
            v_new = vmul(v_new, factor)
            x_new = vmul(x_new, factor)
            self.clamps += 1
            E_new = 0.5 * self.M * vdot(v_new, v_new) + 0.5 * self.K * vdot(x_new, x_new)
        self.v, self.x = v_new, x_new
        self.tank = self.E0 + self.work_in - E_new
        self.min_tank = min(self.min_tank, self.tank)
        return self.v


class GraspForceController:
    """抓取力闭环：f_min ≤ f ≤ f_max，需求 f_req = safety·|F_t|/μ，滑移检测。"""

    def __init__(self, f_min: float = 2.0, f_max: float = 12.0,
                 mu: float = 0.6, rate: float = 60.0,
                 safety: float = 1.5) -> None:
        self.f_min = f_min
        self.f_max = f_max
        self.mu = mu
        self.rate = rate
        self.safety = safety
        self.f_cmd = f_min
        self.f_est = f_min
        self.slip_events = 0
        self.overgrip_events = 0

    def required_force(self, tangential_load: float) -> float:
        return self.safety * abs(tangential_load) / max(self.mu, 1e-6)

    def command_for_load(self, tangential_load: float) -> float:
        f_req = self.required_force(tangential_load)
        self.f_cmd = clamp(f_req, self.f_min, self.f_max)
        return f_req

    def step(self, dt: float) -> float:
        delta = clamp(self.f_cmd - self.f_est, -self.rate * dt, self.rate * dt)
        self.f_est = clamp(self.f_est + delta, 0.0, self.f_max)
        return self.f_est

    def is_slipping(self, tangential_load: float) -> bool:
        return abs(tangential_load) > self.mu * self.f_est + 1e-9

    def fragile_cap(self, fragile: bool) -> float:
        old = self.f_max
        self.f_max = min(old, 6.0) if fragile else old
        return self.f_max


class HandoverFSM:
    """交接协议：APPROACH → PRESENT → WAIT_RECEIPT → RELEASE → VERIFY → DONE / ABORT。"""

    def __init__(self, audit: AuditLog, reach_r: float = 0.18,
                 timeout_steps: int = 150) -> None:
        self.audit = audit
        self.reach_r = reach_r
        self.timeout_steps = timeout_steps
        self.phase = "APPROACH"
        self.t = 0
        self.phase_t = 0
        self.peak_force = 0.0
        self.human_ready_step: Optional[int] = None
        self.release_step: Optional[int] = None

    def visible_to_human(self) -> bool:
        return self.phase in ("PRESENT", "WAIT_RECEIPT")

    def _goto(self, phase: str, extra: Optional[Dict[str, Any]] = None) -> None:
        self.phase = phase
        self.phase_t = 0
        payload = {"phase": phase}
        if extra:
            payload.update(extra)
        if phase == "ABORT":
            self.audit.append("handover_abort", payload)
        else:
            self.audit.append("handover_phase", payload)

    def step(self, ee: Vec, human: HumanState, present_pose: Vec,
             f_grasp: float, safety_scale: float) -> Tuple[str, bool]:
        self.t += 1
        self.phase_t += 1
        release = False
        if self.phase == "APPROACH":
            if vnorm(vsub(ee, present_pose)) < 0.10 and safety_scale > 0.0:
                self._goto("PRESENT")
        elif self.phase == "PRESENT":
            hand_near = vnorm(vsub(human.hand_p, ee)) < self.reach_r
            hand_slow = vnorm(human.hand_v) < 0.35
            if hand_near and hand_slow and human.ready and human.consent:
                self.human_ready_step = self.t
                self._goto("WAIT_RECEIPT")
            elif self.phase_t > self.timeout_steps:
                self._goto("ABORT", {"reason": "no_human_ready"})
        elif self.phase == "WAIT_RECEIPT":
            self.peak_force = max(self.peak_force, abs(f_grasp))
            if human.grip_confirmed and safety_scale > 0.2:
                self.release_step = self.t
                release = True
                self._goto("RELEASE", {"grasp_force": round(f_grasp, 3)})
            elif self.phase_t > self.timeout_steps:
                self._goto("ABORT", {"reason": "no_receipt"})
        elif self.phase == "RELEASE":
            if vnorm(vsub(human.hand_p, ee)) > 0.25:
                self._goto("VERIFY")
        elif self.phase == "VERIFY":
            if vnorm(vsub(human.hand_p, ee)) > 0.45 and f_grasp <= 0.5:
                self._goto("DONE")
        return self.phase, release


# ==================== 3. CARE-EMBC 集成控制器 ====================


class CAREEMBC:
    def __init__(self, arm: Optional[TwoLinkArm] = None,
                 trust: Optional[TrustCalibrator] = None,
                 audit: Optional[AuditLog] = None) -> None:
        self.arm = arm or TwoLinkArm()
        self.audit = audit or AuditLog()
        self.sep = SeparationMonitor()
        self.adm = PassivityBoundedAdmittance()
        self.grasp = GraspForceController()
        self.trust = trust or TrustCalibrator()
        self.v_nom = 0.45
        self.K_x = 2.6
        self.k_null = 0.5
        self.q_post: Vec = (0.75, 1.35)
        self.peak_contact_force = 0.0
        self.force_limit = 20.0
        self.last_ee: Vec = self.arm.fk()
        self.dt = 0.02
        self.control_ticks = 0

    def step(self, target: Vec, human: HumanState,
             v_policy: Vec = (0.0, 0.0), F_ext: Vec = (0.0, 0.0),
             tangential_load: float = 0.0,
             release: bool = False) -> Dict[str, Any]:
        self.control_ticks += 1
        dt = self.dt
        p = self.arm.fk()
        e = vsub(target, p)
        v_cmd0 = vclip(vadd(v_policy, vmul(e, self.K_x)), self.v_nom)
        safety = self.sep.assess(p, v_cmd0, human)

        self.peak_contact_force = max(self.peak_contact_force, vnorm(F_ext))
        td = self.trust.decide()
        self.adm.update(F_ext, dt)
        v_h = self.adm.v

        f_req = self.grasp.command_for_load(tangential_load)
        f_req_uncapped = f_req
        if release:
            self.grasp.f_cmd = 0.0
        f_g = self.grasp.step(dt)
        if not release and f_req > self.grasp.f_max + 1e-9:
            self.audit.append("grasp_escalate", {
                "required": round(f_req, 3), "max": self.grasp.f_max,
                "reason": "fragile_or_force_limit"})
        slip = self.grasp.is_slipping(tangential_load) and not release
        if slip:
            self.grasp.slip_events += 1
            self.grasp.f_cmd = clamp(f_req, self.grasp.f_min, self.grasp.f_max)
            self.audit.append("fmea_mitigation", {
                "mode": "slip", "action": "increase_grasp_force",
                "f_cmd": round(self.grasp.f_cmd, 3)})

        v_task = vadd(vmul(v_cmd0, 1.0 - td.alpha), vmul(v_h, td.alpha))
        if td.regime == "over_trust":
            v_task = vmul(v_task, 0.8)
        if safety.stop:
            v_task = (0.0, 0.0)
        else:
            v_task = vmul(v_task, safety.scale)

        if vnorm(v_task) < 1e-9:
            qd: Vec = (0.0, 0.0)
        else:
            J = self.arm.jacobian()
            lam = self.arm.damping()
            Jpinv = dls_pinv(J, lam)
            qd_task = matvec(Jpinv, v_task)
            N = ((1.0 - (Jpinv[0][0] * J[0][0] + Jpinv[0][1] * J[1][0]),
                  -(Jpinv[0][0] * J[0][1] + Jpinv[0][1] * J[1][1])),
                 (-(Jpinv[1][0] * J[0][0] + Jpinv[1][1] * J[1][0]),
                  1.0 - (Jpinv[1][0] * J[0][1] + Jpinv[1][1] * J[1][1])))
            q_null = vsub(self.q_post, self.arm.q)
            qd_null = vmul(q_null, self.k_null)
            qd = self.arm.clamp_joint_velocity(
                vadd(qd_task, matvec(N, qd_null)))
        self.arm.integrate(qd, dt)
        ee_new = self.arm.fk()
        self.last_ee = ee_new

        if safety.stop:
            self.audit.append("protective_stop", {
                "min_distance": round(safety.min_distance, 4),
                "required": round(safety.required_separation, 4),
                "human_radius": human.radius})
        if self.peak_contact_force > self.force_limit:
            self.audit.append("force_limit_exceeded", {
                "peak_force": round(self.peak_contact_force, 3)})

        return {
            "ee": ee_new,
            "v_task": v_task,
            "qd": qd,
            "safety_scale": safety.scale,
            "stop": safety.stop,
            "min_distance": safety.min_distance,
            "required_separation": safety.required_separation,
            "alpha": td.alpha,
            "trust_regime": td.regime,
            "explain_required": td.explain_required,
            "verify_required": td.verify_required,
            "f_grasp": f_g,
            "f_req": f_req_uncapped,
            "slip": slip,
            "manipulability": self.arm.manipulability(),
            "tank": self.adm.tank,
            "clamps": self.adm.clamps,
            "contact_force": vnorm(F_ext),
        }


# ==================== 4. 演示与自检 ====================


def demo_end_effector() -> None:
    print("=" * 72)
    print("[Demo 1] 末端执行器控制：任务空间导纳 + DLS 零空间 + 奇异规避")
    ctrl = CAREEMBC(TwoLinkArm(q=(0.4, 1.4)))
    human = HumanState(p=(3.0, 3.0), v=(0.0, 0.0))
    target = (0.9, 1.1)
    max_qd = 0.0
    for _ in range(160):
        info = ctrl.step(target, human)
        max_qd = max(max_qd, vnorm(info["qd"]))
        if math.hypot(info["ee"][0] - target[0],
                      info["ee"][1] - target[1]) < 0.03:
            break
    err = math.hypot(info["ee"][0] - target[0], info["ee"][1] - target[1])
    print(f"  target={target} ee=({info['ee'][0]:.3f},{info['ee'][1]:.3f}) "
          f"err={err:.3f} max||qd||={max_qd:.3f} "
          f"manip={info['manipulability']:.3f} joint_limits_ok="
          f"{all(ctrl.arm.q_min[i] <= ctrl.arm.q[i] <= ctrl.arm.q_max[i] for i in range(2))}")

    ctrl_near = CAREEMBC(TwoLinkArm(q=(0.9, 0.11)))
    target_sing = (1.98, 0.15)
    max_qd_s = 0.0
    min_manip = 9.9
    for _ in range(80):
        info = ctrl_near.step(target_sing, human)
        max_qd_s = max(max_qd_s, vnorm(info["qd"]))
        min_manip = min(min_manip, info["manipulability"])
    print(f"  近奇异: min_manip={min_manip:.3f} max||qd||={max_qd_s:.3f} "
          f"(qd bounded by limits)")


def demo_safety() -> None:
    print("=" * 72)
    print("[Demo 2] 人机分离监控：预测可达集 → 降速 → 保护性停止")
    target = (1.2, 1.0)
    human = HumanState(p=(2.6, 1.0), v=(-0.30, 0.0), radius=0.30,
                       sigma_v=0.15)
    ctrl = CAREEMBC(TwoLinkArm(q=(0.6, 1.2)))
    min_gap = 9.9
    stop_step = None
    scale_min = 1.0
    for step in range(160):
        info = ctrl.step(target, human)
        human.p = vadd(human.p, vmul(human.v, ctrl.dt))
        gap = vnorm(vsub(info["ee"], human.p)) - 0.25 - human.radius
        min_gap = min(min_gap, gap)
        scale_min = min(scale_min, info["safety_scale"])
        if info["stop"] and stop_step is None:
            stop_step = step
    # Baseline: 相同场景，但无分离监控（直接速度控制）
    arm_b = TwoLinkArm(q=(0.6, 1.2))
    hp = (2.6, 1.0)
    min_gap_b = 9.9
    for _ in range(160):
        p = arm_b.fk()
        v = vclip(vmul(vsub(target, p), 2.6), 0.45)
        J = arm_b.jacobian()
        qd = arm_b.clamp_joint_velocity(matvec(dls_pinv(J, 0.03), v))
        arm_b.integrate(qd, 0.02)
        hp = (hp[0] - 0.30 * 0.02, hp[1])
        min_gap_b = min(min_gap_b, vnorm(vsub(arm_b.fk(), hp)) - 0.25 - 0.30)
    print(f"  CARE: min_surface_gap={min_gap:.3f} min_scale={scale_min:.3f} "
          f"first_stop_step={stop_step} stop_events={ctrl.audit.count('protective_stop')}")
    print(f"  无分离监控基线: min_surface_gap={min_gap_b:.3f} "
          f"(collision={min_gap_b < 0})")


def demo_handover() -> None:
    print("=" * 72)
    print("[Demo 3] 人机交接协议：目标呈现 → 就绪检测 → 释放 → 验证")
    ctrl = CAREEMBC(TwoLinkArm(q=(0.6, 1.2)))
    fsm = HandoverFSM(ctrl.audit)
    present_pose = (0.85, 0.95)
    human = HumanState(p=(2.55, 1.0), v=(0.0, 0.0),
                       hand_p=(1.8, 1.0), hand_v=(0.0, 0.0),
                       ready=False, consent=True, grip_confirmed=False,
                       radius=0.30)
    released = False
    done_step = None
    for step in range(400):
        if fsm.phase in ("PRESENT", "WAIT_RECEIPT"):
            human.ready = True
            goal_hand = ctrl.last_ee if not human.grip_confirmed else human.hand_p
            d = vsub(goal_hand, human.hand_p)
            n = vnorm(d)
            if n > 0.03:
                speed = min(0.5, 2.5 * n)
                human.hand_v = vmul(d, speed / n)
                human.hand_p = vadd(human.hand_p,
                                    vmul(human.hand_v, ctrl.dt))
            else:
                human.hand_v = (0.0, 0.0)
            if (fsm.phase == "WAIT_RECEIPT"
                    and vnorm(vsub(human.hand_p, ctrl.last_ee)) < 0.09
                    and vnorm(human.hand_v) < 0.25):
                human.grip_confirmed = True
        elif fsm.phase in ("RELEASE", "VERIFY"):
            human.ready = False
            human.grip_confirmed = True
            human.hand_v = (0.45, 0.0)
            human.hand_p = vadd(human.hand_p, vmul(human.hand_v, ctrl.dt))
        else:
            human.hand_v = (0.0, 0.0)
        human.p = (human.hand_p[0] + 0.75, human.hand_p[1])
        human.v = human.hand_v
        phase, rel = fsm.step(ctrl.last_ee, human, present_pose,
                              ctrl.grasp.f_est, 1.0)
        if rel:
            released = True
        release_cmd = released and fsm.phase in ("RELEASE", "VERIFY", "DONE")
        if fsm.phase in ("APPROACH", "PRESENT", "WAIT_RECEIPT"):
            target = present_pose
        else:
            target = ctrl.last_ee
        info = ctrl.step(target, human,
                         tangential_load=(1.2 if fsm.phase in ("PRESENT", "WAIT_RECEIPT") else 0.0),
                         release=release_cmd)
        if fsm.phase == "DONE" and done_step is None:
            done_step = step
            break
    print(f"  final_phase={fsm.phase} done_step={done_step} "
          f"human_ready_step={fsm.human_ready_step} release_step={fsm.release_step}")
    print(f"  peak_grasp_force={fsm.peak_force:.3f} "
          f"phases_logged={ctrl.audit.count('handover_phase')} "
          f"aborts={ctrl.audit.count('handover_abort')} "
          f"audit_ok={ctrl.audit.verify()}")


def demo_admittance() -> None:
    print("=" * 72)
    print("[Demo 4] 共操作导纳 + 能量罐被动性")
    adm = PassivityBoundedAdmittance()
    max_v = 0.0
    for step in range(300):
        if step < 60:
            F = (8.0, 0.0)
        elif step < 120:
            F = (-6.0, 0.0)
        else:
            F = (0.0, 0.0)
        v = adm.update(F, 0.02)
        max_v = max(max_v, vnorm(v))
    print(f"  max||v_human||={max_v:.3f} min_tank={adm.min_tank:.4f} "
          f"clamps={adm.clamps} final_x=({adm.x[0]:.3f},{adm.x[1]:.3f})")


def demo_trust_and_grasp() -> None:
    print("=" * 72)
    print("[Demo 5] 信任校准 + 抓取力/FMEA 滑移缓解")
    tc = TrustCalibrator()
    print(f"  init trust={tc.trust:.2f} comp={tc.competence:.2f} "
          f"regime={tc.decide().regime}")
    tc.update_competence(0.0)
    tc.update_competence(0.0)
    tc.update_trust(1.0)
    d = tc.decide()
    print(f"  连续失败但用户持续批准 → trust={d.trust:.3f} comp={d.competence:.3f} "
          f"err={d.error:+.3f} regime={d.regime} explain={d.explain_required} "
          f"verify={d.verify_required} alpha={d.alpha:.2f}")
    for _ in range(4):
        tc.update_competence(1.0)
        tc.update_trust(0.65)
    d = tc.decide()
    print(f"  初步恢复（信任滞后）→ trust={d.trust:.3f} comp={d.competence:.3f} "
          f"err={d.error:+.3f} regime={d.regime} alpha={d.alpha:.2f}")
    for _ in range(10):
        tc.update_competence(1.0)
        tc.update_trust(0.95)
    d = tc.decide()
    print(f"  校准收敛 → trust={d.trust:.3f} comp={d.competence:.3f} "
          f"err={d.error:+.3f} regime={d.regime} alpha={d.alpha:.2f}")

    g = GraspForceController(f_min=2.0, f_max=12.0, mu=0.6)
    slip_steps = 0
    load = 3.0
    for step in range(60):
        g.command_for_load(load)
        g.step(0.02)
        if g.is_slipping(load):
            slip_steps += 1
            g.f_cmd = clamp(g.required_force(load), g.f_min, g.f_max)
    print(f"  滑移→提力: 需求(load=3)={g.required_force(3.0):.2f} "
          f"final_f={g.f_est:.2f} slip_steps={slip_steps} "
          f"resolved_after_ramp={not g.is_slipping(3.0)}")
    gf = GraspForceController(f_min=2.0, f_max=12.0, mu=0.6)
    gf.fragile_cap(True)
    print(f"  易碎物 f_max={gf.f_max} 需求(load=2.5)={gf.required_force(2.5):.2f} "
          f"escalate={gf.required_force(2.5) > gf.f_max}")


def demo_full_episode() -> None:
    print("=" * 72)
    print("[Demo 6] 集成回合：人体闯入→保护停止→撤离恢复 + 抓取滑移 + 审计")
    ctrl = CAREEMBC(TwoLinkArm(q=(0.65, 1.25)))
    human = HumanState(p=(2.2, 1.2), v=(-0.35, 0.0), radius=0.30,
                       sigma_v=0.15)
    target = (1.0, 1.15)
    scales = []
    stop_steps = []
    min_gap = 9.9
    for step in range(220):
        if step < 70:
            human.v = (-0.35, 0.0)
        elif step < 110:
            human.v = (0.0, 0.0)
        else:
            human.v = (0.35, 0.0)
        human.p = vadd(human.p, vmul(human.v, ctrl.dt))
        load = 3.0 if 30 <= step < 90 else 1.0
        info = ctrl.step(target, human, tangential_load=load)
        scales.append(round(info["safety_scale"], 2))
        if info["stop"]:
            stop_steps.append(step)
        gap = vnorm(vsub(info["ee"], human.p)) - 0.25 - human.radius
        min_gap = min(min_gap, gap)
    err = vnorm(vsub(info["ee"], target))
    print(f"  final_ee=({info['ee'][0]:.3f},{info['ee'][1]:.3f}) err={err:.3f} "
          f"min_gap={min_gap:.3f} stops={len(stop_steps)} "
          f"first_stop={stop_steps[0] if stop_steps else None} "
          f"last_stop={stop_steps[-1] if stop_steps else None}")
    print(f"  safety_scale(每20步)={scales[::20]}")
    print(f"  slips={ctrl.grasp.slip_events} audit_records={len(ctrl.audit.records)} "
          f"fmea_events={ctrl.audit.count('fmea_mitigation')} "
          f"audit_ok={ctrl.audit.verify()}")


def main() -> None:
    demo_end_effector()
    demo_safety()
    demo_handover()
    demo_admittance()
    demo_trust_and_grasp()
    demo_full_episode()


if __name__ == "__main__":
    main()
