#!/usr/bin/env python3
"""RT-FT-EMBC: real-time force-tactile embodied multi-modal behavioural controller.

Round-5 artifact. It extends the ERIM-EMBC block lifecycle with a two-timescale
contract: slow chunk planning (20 Hz) + hard-real-time force/tactile reflex
(1 kHz), timestamped force freshness, force-gated verification, and a
force-conditioned reliability posterior.
"""
from __future__ import annotations

import math
import random
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class RTTask:
    name: str
    wcet: float
    period: float
    deadline: float
    priority: int


def response_time_analysis(tasks: List[RTTask]) -> Tuple[bool, Dict[str, float], float]:
    ordered = sorted(tasks, key=lambda t: t.priority)
    response: Dict[str, float] = {}
    ok = True
    for i, ti in enumerate(ordered):
        r = ti.wcet
        converged = False
        for _ in range(10000):
            if r > ti.deadline + 1e-12:
                ok = False
                converged = True
                break
            r_next = ti.wcet + sum(
                math.ceil(r / hj.period) * hj.wcet for hj in ordered[:i]
            )
            if abs(r_next - r) < 1e-12:
                r = r_next
                converged = True
                break
            r = r_next
        if not converged:
            ok = False
        response[ti.name] = r
    util = sum(t.wcet / t.period for t in tasks)
    return ok, response, util


def default_tasks() -> List[RTTask]:
    return [
        RTTask("L0_force_reflex", wcet=0.00015, period=0.001, deadline=0.001, priority=1),
        RTTask("L1_impedance_servo", wcet=0.00040, period=0.002, deadline=0.002, priority=2),
        RTTask("L2_chunk_planner", wcet=0.00600, period=0.050, deadline=0.050, priority=3),
        RTTask("L3_audit_mining", wcet=0.02000, period=0.100, deadline=0.100, priority=4),
    ]


@dataclass
class AdmissionResult:
    feasible: bool
    mode: str
    response: Dict[str, float]
    utilization: float
    dropped: List[str]
    notes: List[str]


def admit_tasks(tasks: List[RTTask]) -> AdmissionResult:
    essential = {"L0_force_reflex", "L1_impedance_servo"}
    ok, resp, util = response_time_analysis(tasks)
    if ok:
        return AdmissionResult(True, "FULL", resp, util, [], ["all tasks schedulable"])
    kept = [t for t in tasks if t.name in essential or t.name == "L2_chunk_planner"]
    dropped = [t.name for t in tasks if t not in kept]
    ok2, resp2, util2 = response_time_analysis(kept)
    if ok2:
        return AdmissionResult(True, "DEGRADED_SHED_L3", resp2, util2, dropped,
                               ["shed audit/mining to background; RT set schedulable"])
    relaxed = []
    for t in kept:
        if t.name == "L2_chunk_planner":
            relaxed.append(RTTask(t.name, t.wcet, t.period * 2.0, t.deadline * 2.0, t.priority))
        else:
            relaxed.append(t)
    ok3, resp3, util3 = response_time_analysis(relaxed)
    if ok3:
        return AdmissionResult(True, "DEGRADED_COARSEN_L2", resp3, util3, dropped,
                               ["coarsen planner to 10 Hz; RT set schedulable"])
    ok4, resp4, util4 = response_time_analysis([t for t in kept if t.name in essential])
    if ok4:
        return AdmissionResult(True, "FAILSAFE_HOLD_ONLY", resp4, util4,
                               dropped + ["L2_chunk_planner"],
                               ["only force reflex + servo admitted; planner frozen"])
    return AdmissionResult(False, "UNSCHEDULABLE", resp4 if 'resp4' in locals() else {},
                           util4 if 'util4' in locals() else util, dropped, ["essential set failed RTA"])


@dataclass
class ForceFrame:
    t: float
    fn: float
    ft: float
    slip: float


@dataclass
class ForceContract:
    chunk_type: str
    f_target: float
    f_hard: float
    allow_contact: bool = True
    slip_threshold: float = 0.5
    max_sensor_age: float = 0.020
    time_to_drop: float = 0.030
    boost: float = 4.5
    fail_safe_margin: float = 2.5
    max_force_rate: float = 500.0
    servo_period: float = 0.002


def make_contract(chunk_type: str, fragile: bool = False,
                  human_near: bool = False, consent: bool = False) -> ForceContract:
    targets = {"approach": 0.0, "grasp": 5.0, "carry": 5.0,
               "place": 3.5, "handoff": 2.5}
    if human_near and not consent:
        return ForceContract(chunk_type, 0.0, 0.0, allow_contact=False)
    if fragile:
        hard = 6.0
    elif human_near:
        hard = 8.0
    else:
        hard = 10.0
    target = min(targets.get(chunk_type, 4.0), hard)
    return ForceContract(chunk_type, target, hard)


class ForceSafetyInterlock:
    def __init__(self, contract: ForceContract):
        self.contract = contract
        self.clamps = 0
        self.violations = 0

    def filter_command(self, fn_cmd: float, actual_fn: float) -> float:
        if not self.contract.allow_contact:
            if fn_cmd > 0.0:
                self.clamps += 1
            fn_cmd = 0.0
        if fn_cmd > self.contract.f_hard:
            self.clamps += 1
            fn_cmd = self.contract.f_hard
        fn_cmd = max(0.0, fn_cmd)
        if actual_fn > self.contract.f_hard + 1e-6:
            self.violations += 1
        return fn_cmd


@dataclass
class ForceEstimate:
    fresh: bool
    age: float
    fn: float
    ft: float
    slip: float
    slip_event: bool
    d_slip: float = 0.0


class ForcePipeline:
    def __init__(self, alpha: float = 0.3, slip_threshold: float = 0.5,
                 max_age: float = 0.020):
        self.alpha = alpha
        self.slip_threshold = slip_threshold
        self.max_age = max_age
        self.fn: Optional[float] = None
        self.ft: Optional[float] = None
        self.slip: Optional[float] = None
        self.last_slip: float = 0.0
        self.stale_events = 0
        self.fresh_events = 0

    def update(self, frame: ForceFrame, now: float) -> ForceEstimate:
        age = now - frame.t
        if age > self.max_age or age < -1e-9:
            self.stale_events += 1
            return ForceEstimate(False, age, self.fn or 0.0, self.ft or 0.0,
                                 self.slip or 0.0, False, 0.0)
        self.fresh_events += 1
        a = self.alpha
        self.fn = frame.fn if self.fn is None else (1 - a) * self.fn + a * frame.fn
        self.ft = frame.ft if self.ft is None else (1 - a) * self.ft + a * frame.ft
        prev = self.slip if self.slip is not None else frame.slip
        self.slip = frame.slip if self.slip is None else (1 - a) * self.slip + a * frame.slip
        d_slip = (self.slip - prev) / max(now - getattr(self, "_prev_now", now), 1e-9)
        self._prev_now = now
        event = self.slip >= self.slip_threshold
        return ForceEstimate(True, age, self.fn, self.ft, self.slip, event, d_slip)


class ForceServo:
    def __init__(self, contract: ForceContract):
        self.c = contract
        self.fn = min(contract.f_target, contract.f_hard) if contract.allow_contact else 0.0

    def step(self, est: ForceEstimate, motion_active: bool) -> Tuple[float, str, bool]:
        c = self.c
        cmd = c.f_target
        action = "track"
        if not c.allow_contact:
            return 0.0, "contact_blocked", False
        if not est.fresh:
            cmd = min(c.f_hard, c.f_target + c.fail_safe_margin)
            return cmd, "fail_safe_hold", False
        if est.slip_event:
            cmd = min(c.f_hard, c.f_target + c.boost)
            if cmd >= c.f_hard - 1e-9:
                return cmd, "boost_at_hard_limit_stop", False
            return cmd, "reflex_boost", motion_active
        return cmd, action, motion_active


def _clip(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def simulate_grasp(policy: str = "rt_ft", bump: float = 2.2,
                   latency_spike: bool = False, noise: float = 0.03,
                   seed: int = 0, duration: float = 0.25,
                   fragile: bool = False) -> Dict[str, Any]:
    rng = random.Random(seed)
    dt = 0.001
    weight = 2.94
    mu = 0.70
    m_eff = 0.05
    drop_disp = 0.010
    t_bump = 0.050
    contract = make_contract("grasp", fragile=fragile)
    interlock = ForceSafetyInterlock(contract)
    pipeline_max_age = 10.0 if policy in ("rt_no_fresh", "best_effort") else contract.max_sensor_age
    pipeline = ForcePipeline(max_age=pipeline_max_age,
                             slip_threshold=contract.slip_threshold)
    servo = ForceServo(contract)

    fn_true = servo.fn
    slip_vel = 0.0
    slip_disp = 0.0
    dropped = False
    motion_active = True
    peak_force = fn_true
    detect_latency: Optional[float] = None
    stale_time: Optional[float] = None
    fail_safe_engaged = False
    reflex_time: Optional[float] = None
    actions: List[str] = []
    pending: List[Tuple[float, ForceFrame]] = []
    est = ForceEstimate(True, 0.0, fn_true, weight + bump, 0.0, False, 0.0)

    def latency_at(t: float) -> float:
        if policy == "open_loop":
            return 0.004 if not latency_spike else 0.035
        if policy == "best_effort":
            base = 0.004
            if t >= t_bump:
                base += 0.035 * (0.6 + 0.4 * rng.random())
            return base
        if latency_spike and 0.040 <= t <= 0.095:
            return 0.035
        return 0.004

    for step in range(int(duration / dt)):
        now = step * dt
        load = weight
        if motion_active and now >= t_bump:
            load += 1.0
        if now >= t_bump:
            load += bump
        capacity = mu * fn_true
        ratio = load / max(capacity, 1e-9)
        slip_score = _clip((ratio - 0.90) / 0.10, 0.0, 1.0)
        if slip_vel > 0.05:
            slip_score = max(slip_score, 0.8)
        fn_meas = fn_true + rng.gauss(0.0, noise)
        ft_meas = load + rng.gauss(0.0, noise)
        slip_meas = _clip(slip_score + rng.gauss(0.0, noise), 0.0, 1.0)
        frame = ForceFrame(now, fn_meas, ft_meas, slip_meas)
        deliver_at = now + latency_at(now)
        pending.append((deliver_at, frame))

        ready = []
        rest = []
        for d_at, fr in pending:
            if d_at <= now + 1e-12:
                ready.append(fr)
            else:
                rest.append((d_at, fr))
        pending = rest
        for fr in ready:
            est = pipeline.update(fr, now)
        if est.age > contract.max_sensor_age and stale_time is None:
            stale_time = now
        if not est.fresh:
            if policy == "rt_ft" and stale_time is None:
                stale_time = now
            if policy == "rt_ft":
                motion_active = False
                fail_safe_engaged = True

        if policy == "open_loop":
            cmd = contract.f_target
            action = "open_loop"
            new_motion = motion_active
        else:
            cmd, action, new_motion = servo.step(est, motion_active)
            if action == "fail_safe_hold":
                fail_safe_engaged = True
            if not new_motion:
                motion_active = False
        cmd = interlock.filter_command(cmd, fn_true)
        if action not in ("track", "open_loop") and (not actions or actions[-1] != action):
            actions.append(action)
        if policy != "open_loop" and est.fresh and est.slip_event and detect_latency is None and now >= t_bump:
            detect_latency = now - t_bump
            reflex_time = now - t_bump
        if action in ("reflex_boost", "boost_at_hard_limit_stop") and now >= t_bump:
            if reflex_time is None:
                reflex_time = now - t_bump

        if not dropped:
            if load > capacity:
                slip_vel += ((load - capacity) / m_eff) * dt
            else:
                slip_vel = max(0.0, slip_vel - 1.5 * dt)
            slip_disp += slip_vel * dt
            if slip_disp > drop_disp:
                dropped = True

        delta = _clip(cmd - fn_true, -contract.max_force_rate * dt,
                      contract.max_force_rate * dt)
        fn_true += delta
        peak_force = max(peak_force, fn_true)
        if fn_true > contract.f_hard + 1e-6:
            interlock.violations += 1

    return {
        "policy": policy,
        "dropped": dropped,
        "peak_force": round(peak_force, 3),
        "hard_violations": interlock.violations,
        "clamps": interlock.clamps,
        "detect_latency_ms": None if detect_latency is None else round(detect_latency * 1000, 2),
        "reflex_ms": None if reflex_time is None else round(reflex_time * 1000, 2),
        "stale_ms": None if stale_time is None else round(stale_time * 1000, 2),
        "fail_safe": fail_safe_engaged,
        "actions": actions,
        "slip_disp_mm": round(slip_disp * 1000, 2),
    }


class ForceReliabilityTracker:
    def __init__(self, alpha: float = 8.5, beta: float = 1.5):
        self.alpha = alpha
        self.beta = beta
        self.n = 0

    def update(self, success: bool, weight: float = 1.0) -> None:
        if success:
            self.alpha += weight
        else:
            self.beta += weight
        self.n += 1

    @property
    def mean(self) -> float:
        return self.alpha / (self.alpha + self.beta)

    @property
    def std(self) -> float:
        a, b = self.alpha, self.beta
        return math.sqrt(a * b / ((a + b) ** 2 * (a + b + 1)))


def demo() -> None:
    print("=" * 72)
    print("[Demo 1] Two-timescale task set: fixed-priority RTA + admission (实时性)")
    tasks = default_tasks()
    ok, resp, util = response_time_analysis(tasks)
    print(f"  default util={util:.3f} sched={ok}")
    for t in tasks:
        print(f"    {t.name:<20s} C={t.wcet*1e3:6.2f}ms T={t.period*1e3:6.1f}ms "
              f"R={resp[t.name]*1e3:6.2f}ms D={t.deadline*1e3:5.1f}ms")
    overloaded = default_tasks() + [RTTask("L3_llm_background", 0.060, 0.050, 0.050, 5)]
    dec = admit_tasks(overloaded)
    print(f"  overloaded -> feasible={dec.feasible} mode={dec.mode} "
          f"util={dec.utilization:.3f} dropped={dec.dropped}")
    assert ok and dec.feasible and dec.mode.startswith("DEGRADED")

    print()
    print("=" * 72)
    print("[Demo 2] Force contract + hard interlock (力觉安全 / 伦理)")
    normal = make_contract("grasp")
    fragile = make_contract("grasp", fragile=True)
    human_no_consent = make_contract("grasp", human_near=True, consent=False)
    human_ok = make_contract("grasp", human_near=True, consent=True)
    il_n = ForceSafetyInterlock(normal)
    il_f = ForceSafetyInterlock(fragile)
    il_h = ForceSafetyInterlock(human_no_consent)
    il_ok = ForceSafetyInterlock(human_ok)
    cmd_n = il_n.filter_command(8.5, 5.0)
    cmd_f = il_f.filter_command(8.5, 5.0)
    cmd_h = il_h.filter_command(5.0, 0.0)
    cmd_ok = il_ok.filter_command(6.0, 5.0)
    print(f"  normal: target={normal.f_target} hard={normal.f_hard} cmd 8.5 -> {cmd_n}")
    print(f"  fragile: target={fragile.f_target} hard={fragile.f_hard} cmd 8.5 -> {cmd_f}")
    print(f"  human(no consent): allow={human_no_consent.allow_contact} cmd 5.0 -> {cmd_h}")
    print(f"  human(consent): hard={human_ok.f_hard} cmd 6.0 -> {cmd_ok}")
    assert cmd_n == 8.5 and cmd_f == 6.0 and cmd_h == 0.0 and cmd_ok == 6.0

    print()
    print("=" * 72)
    print("[Demo 3] Force reflex under latency: nominal vs stale vs fail-safe")
    for label, policy, spike in [
        ("open-loop no force", "open_loop", False),
        ("force reflex, 4ms latency", "rt_ft", False),
        ("force reflex, 35ms stale, no freshness", "rt_no_fresh", True),
        ("force reflex + freshness fail-safe", "rt_ft", True),
    ]:
        r = simulate_grasp(policy=policy, bump=2.2, latency_spike=spike,
                           seed=1)
        print(f"  {label:<42s} dropped={str(r['dropped']):<5s} "
              f"detect={r['detect_latency_ms']}ms reflex={r['reflex_ms']}ms "
              f"stale={r['stale_ms']}ms fail_safe={r['fail_safe']} "
              f"peak={r['peak_force']}N slip={r['slip_disp_mm']}mm")
    assert not simulate_grasp("rt_ft", 2.2, False, seed=1)["dropped"]
    assert simulate_grasp("open_loop", 2.2, False, seed=1)["dropped"]
    assert not simulate_grasp("rt_ft", 2.2, True, seed=1)["dropped"]

    print()
    print("=" * 72)
    print("[Demo 4] Monte-Carlo: latency spikes + force disturbances (5 policies)")
    policies = ["open_loop", "best_effort", "rt_no_fresh", "rt_ft"]
    N = 120
    for pol in policies:
        drops = 0
        lat = []
        stale = 0
        fs = 0
        peak_max = 0.0
        viol = 0
        for s in range(N):
            bump = 2.2 if s % 3 else 2.7
            spike = (s % 5) in (0, 1)
            r = simulate_grasp(policy=pol, bump=bump, latency_spike=spike,
                               seed=1000 + s)
            drops += int(r["dropped"])
            if r["detect_latency_ms"] is not None:
                lat.append(r["detect_latency_ms"])
            stale += int(r["stale_ms"] is not None)
            fs += int(r["fail_safe"])
            peak_max = max(peak_max, r["peak_force"])
            viol += r["hard_violations"]
        lat.sort()
        p95 = lat[min(len(lat) - 1, int(0.95 * len(lat)))] if lat else None
        print(f"  {pol:<13s} drop={drops/N:5.1%} p95_detect={p95}ms "
              f"stale={stale/N:4.0%} fail_safe={fs/N:4.0%} "
              f"peak_max={peak_max:.2f}N hard_viol={viol}")
    assert simulate_grasp("rt_ft", 2.2, True, seed=1000)["hard_violations"] == 0

    print()
    print("=" * 72)
    print("[Demo 5] Force-conditioned reliability posterior + budget headroom")
    tracker = ForceReliabilityTracker()
    total_dropped = 0
    for s in range(200):
        bump = 2.1 if s % 3 else 2.5
        r = simulate_grasp("rt_ft", bump=bump, latency_spike=(s % 5 == 0),
                           seed=5000 + s)
        total_dropped += int(r["dropped"])
        tracker.update(not r["dropped"])
    target = 0.85
    B = -math.log(target)
    r_prior = 0.85
    r_hat = tracker.mean
    usage_prior = 5 * -math.log(r_prior)
    usage_hat = 5 * -math.log(r_hat)
    print(f"  n={tracker.n} dropped={total_dropped} posterior r_hat={r_hat:.4f} "
          f"±{tracker.std:.4f}")
    print(f"  B=-log(0.85)={B:.4f}; 5-chunk single-attempt usage: "
          f"prior={usage_prior:.4f} -> force-conditioned={usage_hat:.4f}")
    print(f"  feasible-with-one-attempt: prior={usage_prior <= B} -> "
          f"force-conditioned={usage_hat <= B}")
    assert r_hat > 0.9

    print("=" * 72)
    print("ALL SELF-CHECKS PASSED")


if __name__ == "__main__":
    demo()
