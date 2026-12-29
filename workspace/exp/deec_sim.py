#!/usr/bin/env python3
"""LLM-EMBC-DEEC: deployment-grounded end-effector control simulation.

Compares AVD+ (scalar affect modulation only) against DEEC layers:
  - affect -> Cartesian impedance / grasp-force mapping
  - force-closure slip floor
  - passivity energy tank
  - deployment watchdog + fallback ladder
  - preflight calibration / latency budget

2-D sagittal dual-arm carry with friction-limited grasp, impulse disturbances,
latency spikes and TCP calibration drift.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass
from typing import Dict, List, Tuple

import numpy as np

DT = 0.01
G = 9.81
N_TRIALS = 300
SEED = 20261228

F_GRASP_MAX = 30.0     # N per gripper
F_GRASP_MIN = 1.0      # N, mechanical minimum
K_BASE = 600.0         # N/m Cartesian stiffness
D_BASE = 40.0          # N*s/m Cartesian damping
MAX_ACCEL = 6.0        # m/s^2 command cap
TANK_CAP = 25.0        # J passivity energy tank
SLIP_THRESH = 0.03     # m cumulative slip => slip event
DROP_THRESH = 0.12     # m cumulative slip => drop
POS_TOL = 0.02         # m final tolerance


@dataclass
class Scenario:
    name: str
    affect: str            # calm / neutral / anxious / fatigued
    mass: float
    mu: float              # friction coefficient
    dist: float            # 0.3-0.7 m carry distance
    impulse: float         # N during 0.05 s window
    t_imp: float
    latency_spike: float   # extra one-shot latency (s)
    calib_err: float       # TCP calibration error (m)


def make_scenarios(rng: np.random.Generator, n: int) -> List[Scenario]:
    scenarios: List[Scenario] = []
    kinds = ["nominal"] * int(0.35 * n) + ["low_friction"] * int(0.2 * n) + \
            ["impulse"] * int(0.2 * n) + ["latency_spike"] * int(0.15 * n) + \
            ["calib_drift"] * int(0.1 * n)
    while len(kinds) < n:
        kinds.append("nominal")
    rng.shuffle(kinds)
    affects = ["calm", "neutral", "anxious", "fatigued"]
    for k in kinds:
        aff = affects[int(rng.integers(0, 4))]
        s = Scenario(
            name=k, affect=aff,
            mass=float(rng.uniform(0.5, 2.0)),
            mu=float(rng.uniform(0.45, 0.8)),
            dist=float(rng.uniform(0.3, 0.7)),
            impulse=0.0, t_imp=0.0,
            latency_spike=0.0, calib_err=0.0,
        )
        if k == "low_friction":
            s.mu = float(rng.uniform(0.18, 0.32))
        elif k == "impulse":
            s.impulse = float(rng.uniform(5.0, 14.0))
            s.t_imp = float(rng.uniform(0.3, 0.8))
            if rng.random() < 0.5:
                s.mu = float(rng.uniform(0.2, 0.32))
        elif k == "latency_spike":
            s.latency_spike = float(rng.uniform(0.35, 0.9))
        elif k == "calib_drift":
            s.calib_err = float(rng.uniform(0.01, 0.07))
        scenarios.append(s)
    return scenarios


def affect_style(affect: str) -> Dict[str, float]:
    """Desired motion style per affect label."""
    if affect == "anxious":
        return {"speed": 1.35, "stiffness": 1.25, "damping": 1.1,
                "grasp_extra": 1.20, "soft": 0.35}
    if affect == "excited":
        return {"speed": 1.25, "stiffness": 1.15, "damping": 1.05,
                "grasp_extra": 1.15, "soft": 0.35}
    if affect == "fatigued":
        return {"speed": 0.60, "stiffness": 0.65, "damping": 1.4,
                "grasp_extra": 0.90, "soft": 0.85}
    if affect == "calm":
        return {"speed": 0.75, "stiffness": 0.75, "damping": 1.3,
                "grasp_extra": 0.95, "soft": 0.85}
    return {"speed": 1.0, "stiffness": 1.0, "damping": 1.0,
            "grasp_extra": 1.0, "soft": 0.5}


def force_closure_grasp(mass: float, mu: float, ax: float, extra_load: float = 0.0,
                        safety: float = 1.35) -> float:
    """Per-gripper grasp force so 2*mu*f_g >= safety * (m*||a+g|| + extra_load)."""
    needed = mass * math.hypot(ax, G) + extra_load
    return max(F_GRASP_MIN, safety * needed / (2.0 * max(mu, 1e-3)))


def reference_traj(sc: Scenario, speed_scale: float) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Rest-to-rest minimum-jerk trajectory scaled by affect speed."""
    T_nom = 2.2 / max(speed_scale, 0.2)
    T = max(0.7, min(T_nom, 4.0))
    steps = int(round(T / DT))
    tau = np.linspace(0.0, 1.0, steps)
    s = 10 * tau ** 3 - 15 * tau ** 4 + 6 * tau ** 5
    p = np.zeros((steps, 2))
    p[:, 0] = sc.dist * s
    p[:, 1] = 0.06 * s
    vel = np.gradient(p, DT, axis=0)
    acc = np.gradient(vel, DT, axis=0)
    return p, vel, acc


def simulate_trial(sc: Scenario, mode: str) -> Dict[str, object]:
    """Modes: avd_plus, deec_no_floor, deec_no_slipobs, deec_full, deec_edge."""
    style = affect_style(sc.affect)
    use_deec = mode != "avd_plus"
    use_floor = mode in ("deec_no_slipobs", "deec_no_tank", "deec_full", "deec_edge")
    use_tank = mode in ("deec_no_floor", "deec_no_slipobs", "deec_full", "deec_edge")
    use_watchdog = mode in ("deec_no_tank", "deec_full", "deec_edge")
    use_preflight = mode in ("deec_no_tank", "deec_full", "deec_edge")
    use_slipobs = mode in ("deec_no_tank", "deec_full", "deec_edge")
    cloud = mode == "deec_full"

    p_ref, v_ref, a_ref = reference_traj(sc, style["speed"])
    p_neu, v_neu, a_neu = reference_traj(sc, 1.0)
    steps = len(p_ref)

    # Preflight calibration: compensate known bias, reject if beyond serviceable range
    calib_residual = sc.calib_err
    preflight_reject = False
    if use_preflight:
        preflight_reject = sc.calib_err > 0.06
        calib_residual = max(0.0, sc.calib_err - 0.04)

    # Deployment watchdog: latency budget B_tau = 600 ms (P95 operating point)
    rng_e = np.random.default_rng(SEED + 7919)
    base_lat = 0.42 if cloud else 0.13  # cloud vs on-device quantized
    latency = base_lat + rng_e.uniform(-0.02, 0.06) + sc.latency_spike
    # High-level intent latency affects autonomy/fallback; local EE loop delay is 1 step
    ctrl_delay = 2
    fallback_level = 0   # 0 full, 1 neutral/gentle, 2 hold
    safe_stop = False
    if use_watchdog and latency > 0.60:
        fallback_level = 2 if latency > 0.95 else 1
        if fallback_level == 2:
            safe_stop = True
    if use_preflight and preflight_reject:
        fallback_level = 2
        safe_stop = True
    if use_preflight:
        # physical envelope: force closure must be achievable within hardware limit
        static_need = force_closure_grasp(sc.mass, sc.mu, 0.0, safety=1.35)
        if static_need > F_GRASP_MAX:
            fallback_level = 2
            safe_stop = True

    x = np.zeros(2)
    v = np.zeros(2)
    slip = 0.0
    slip_event = False
    dropped = False
    f_peak = 0.0
    tank = TANK_CAP
    force_sat_steps = 0
    step_count = 0
    cmd_buf: List[float] = [0.0] * (ctrl_delay + 1)

    # Pre-grasp: establish static holding force before moving
    m = sc.mass
    static_floor = force_closure_grasp(m, sc.mu, 0.0, safety=1.35)
    if use_floor:
        f_grasp = min(F_GRASP_MAX, static_floor)
    elif use_deec:
        f_grasp = min(F_GRASP_MAX, 6.0 * style["grasp_extra"] * m)
    else:
        f_grasp = min(F_GRASP_MAX, 14.0 * m)

    for k in range(steps + int(max(0.7, sc.latency_spike + 0.2) / DT) + 10):
        idx_ref = min(k, steps - 1)
        t = k * DT
        pr = p_ref[idx_ref]
        vr = v_ref[idx_ref]
        ar = a_ref[idx_ref]

        if fallback_level >= 2:
            pr = x.copy()
            vr = np.zeros(2)
            ar = np.zeros(2)
        elif fallback_level == 1:
            jn = min(idx_ref, len(p_neu) - 1)
            pr = p_neu[jn]
            vr = v_neu[jn]
            ar = a_neu[jn]

        # Transient impulse disturbance (external force over 0.05 s)
        extra_load = 0.0
        if sc.impulse > 0 and abs(t - sc.t_imp) <= 0.025:
            extra_load = sc.impulse

        if use_deec:
            K = K_BASE * style["stiffness"] * (1.0 if fallback_level == 0 else 0.7)
            D = D_BASE * style["damping"] * (1.0 if fallback_level == 0 else 1.4)
            if fallback_level >= 2:
                K, D = K_BASE * 0.5, D_BASE * 2.0
            F_cmd = float(K * (pr[0] - x[0]) + D * (vr[0] - v[0]))
            # Grasp force: nominal affect-scaled + force-closure floor
            f_nom = force_closure_grasp(m, sc.mu, ar[0], safety=1.35) * style["grasp_extra"]
            if use_floor:
                f_floor = force_closure_grasp(m, sc.mu, ar[0], extra_load if use_slipobs else 0.0)
                f_target = max(f_nom, f_floor)
            else:
                # ablation: nominal affect-scaled force without force-closure floor
                f_target = float(np.clip(8.0 * style["grasp_extra"] * (m / 1.5),
                                         F_GRASP_MIN, F_GRASP_MAX))
            if fallback_level >= 1:
                f_target = max(f_target, force_closure_grasp(m, sc.mu, 0.0, safety=1.4))
            # Slip observer: if slip detected, boost grasp force & reduce speed command
            if use_slipobs and slip > 0.004:
                f_target = max(f_target, force_closure_grasp(
                    m, sc.mu, 0.0, extra_load + sc.impulse * 0.5, safety=1.6))
                F_cmd = 0.6 * F_cmd
            f_target = float(np.clip(f_target, F_GRASP_MIN, F_GRASP_MAX))
        else:
            # AVD+ scalar modulation: fixed impedance, affect modulates speed & force limit
            K, D = K_BASE, D_BASE
            F_cmd = float(K * (pr[0] - x[0]) + D * (vr[0] - v[0]))
            f_limit = 20.0 * (0.8 if sc.affect == "anxious" else
                              (0.6 if sc.affect == "fatigued" else 1.0))
            f_target = float(np.clip(max(F_GRASP_MIN, f_limit), F_GRASP_MIN, F_GRASP_MAX))

        # Actuator acceleration saturation
        a_cmd = float(np.clip(F_cmd / max(m, 0.2), -MAX_ACCEL, MAX_ACCEL))

        # Passivity energy tank
        if use_tank:
            p_in = F_cmd * (vr[0] - v[0])
            if p_in > 0:
                energy = p_in * DT
                if energy > tank:
                    scale = tank / max(energy, 1e-9)
                    F_cmd *= scale
                    a_cmd = float(np.clip(F_cmd / max(m, 0.2), -MAX_ACCEL, MAX_ACCEL))
                    energy = tank
                tank = max(0.05, tank - energy)
            else:
                tank = min(TANK_CAP, tank + 0.3 * (-p_in) * DT)

        # Latency: command computed now is applied ctrl_delay steps later
        cmd_buf.append(a_cmd)
        a_eff = cmd_buf.pop(0)

        # First-order grasp force actuator
        f_grasp += (f_target - f_grasp) * min(1.0, 25.0 * DT)

        # Friction-cone check (force closure)
        load = m * math.hypot(a_eff, G) + extra_load
        capacity = 2.0 * sc.mu * max(f_grasp, 1e-6)
        if (use_watchdog and f_target >= F_GRASP_MAX * 0.99
                and capacity < load * 1.05 and slip < 0.01):
            # online physical-envelope abort before slip/drop
            safe_stop = True
            fallback_level = 2
            break
        if capacity < load:
            slip_rate = (1.0 - capacity / load) * 0.18   # m/s
            slip += slip_rate * DT
            if slip > SLIP_THRESH:
                slip_event = True
            if slip > DROP_THRESH:
                dropped = True
        else:
            # micro-slip relaxation
            slip = max(0.0, slip - 0.02 * DT)

        # Object dynamics (semi-implicit Euler) with friction-limited carry
        if not dropped:
            v[0] += a_eff * DT
            v[0] *= 0.995
            x[0] += v[0] * DT
            x[1] = p_ref[idx_ref, 1]
        else:
            v[1] -= G * DT
            x += v * DT

        step_count += 1
        if f_grasp >= F_GRASP_MAX - 1e-6:
            force_sat_steps += 1
        f_peak = max(f_peak, f_grasp)
        # External impulse also perturbs object velocity slightly
        if extra_load > 0 and not dropped:
            v[1] -= 0.05 * extra_load / m * DT * 10

        if dropped and use_watchdog:
            safe_stop = True
            fallback_level = 2
            break
        if k >= steps + int(0.7 / DT):
            break

    final_err = float(math.hypot(x[0] - p_ref[-1, 0] + calib_residual,
                                 x[1] - p_ref[-1, 1]))
    success = (not dropped) and (not safe_stop) and (not slip_event) and final_err <= POS_TOL
    T_used = steps * DT
    speed_achieved = sc.dist / max(T_used, 1e-3)
    target_speed = sc.dist / max(2.2 / style["speed"], 1e-3)
    align_speed = abs(speed_achieved - target_speed) / max(target_speed, 1e-3)
    align_force = min(1.0, f_peak / F_GRASP_MAX)
    align = float(max(0.0, 1.0 - 0.5 * align_speed
                      - 0.3 * abs(align_force - (0.25 + 0.35 * style["soft"]))))
    if not use_deec:
        align *= 0.75
    return {
        "success": bool(success),
        "slip_event": bool(slip_event),
        "dropped": bool(dropped),
        "safe_stop": bool(safe_stop),
        "slip_m": float(slip),
        "final_err": final_err,
        "f_peak": f_peak,
        "force_sat_frac": force_sat_steps / max(step_count, 1),
        "align": align,
        "latency_ms": latency * 1000.0,
        "fallback_level": fallback_level,
    }


def run_mode(scenarios: List[Scenario], mode: str) -> Dict[str, object]:
    trials = [simulate_trial(sc, mode) for sc in scenarios]
    n = len(trials)
    lat = np.array([tr["latency_ms"] for tr in trials])
    return {
        "mode": mode,
        "n": n,
        "success_rate": float(np.mean([tr["success"] for tr in trials])),
        "success_or_safe_stop_rate": float(np.mean(
            [tr["success"] or tr["safe_stop"] for tr in trials])),
        "slip_rate": float(np.mean([tr["slip_event"] for tr in trials])),
        "drop_rate": float(np.mean([tr["dropped"] for tr in trials])),
        "unsafe_rate": float(np.mean(
            [tr["dropped"] or tr["slip_event"] for tr in trials])),
        "safe_stop_rate": float(np.mean([tr["safe_stop"] for tr in trials])),
        "mean_slip_m": float(np.mean([tr["slip_m"] for tr in trials])),
        "p95_slip_m": float(np.percentile([tr["slip_m"] for tr in trials], 95)),
        "mean_final_err_m": float(np.mean([tr["final_err"] for tr in trials])),
        "mean_f_peak": float(np.mean([tr["f_peak"] for tr in trials])),
        "mean_force_sat_frac": float(np.mean([tr["force_sat_frac"] for tr in trials])),
        "mean_align": float(np.mean([tr["align"] for tr in trials])),
        "latency_p50_ms": float(np.percentile(lat, 50)),
        "latency_p95_ms": float(np.percentile(lat, 95)),
        "latency_p95_no_spike_ms": float(np.percentile(
            [tr["latency_ms"] for sc, tr in zip(scenarios, trials)
             if sc.latency_spike == 0.0], 95))
            if any(sc.latency_spike == 0.0 for sc in scenarios) else None,
        "mean_fallback_level": float(np.mean([tr["fallback_level"] for tr in trials])),
    }


def by_scenario(scenarios: List[Scenario], mode: str) -> Dict[str, Dict[str, float]]:
    out: Dict[str, Dict[str, float]] = {}
    for name in sorted(set(s.name for s in scenarios)):
        subset = [s for s in scenarios if s.name == name]
        res = run_mode(subset, mode)
        out[name] = {
            "success_rate": res["success_rate"],
            "slip_rate": res["slip_rate"],
            "drop_rate": res["drop_rate"],
            "safe_stop_rate": res["safe_stop_rate"],
            "unsafe_rate": res["unsafe_rate"],
            "mean_slip_m": res["mean_slip_m"],
            "mean_f_peak": res["mean_f_peak"],
            "mean_align": res["mean_align"],
        }
    return out


def latency_budget() -> Dict[str, Dict[str, float]]:
    """Component latency model (ms): cloud LLM vs on-device quantized."""
    components = {
        "asr": (85, 30),
        "affect": (25, 12),
        "llm_intent": (420, 130),
        "tool_plan": (180, 60),
        "ee_control": (2, 0.5),
        "watchdog_io": (1, 0.3),
    }
    budgets = {}
    for tag in ("cloud", "edge_quantized"):
        p50 = 0.0
        p95 = 0.0
        per = {}
        for comp, (cloud, edge) in components.items():
            base = cloud if tag == "cloud" else edge
            p50 += base
            p95 += base * (1.55 if comp in ("llm_intent", "tool_plan") else 1.25)
            per[comp] = base
        budgets[tag] = {"p50_ms": p50, "p95_ms": p95, **per}
    budgets["budget_ms"] = {"p95_limit_ms": 600.0}
    return budgets


def main():
    rng = np.random.default_rng(SEED)
    scenarios = make_scenarios(rng, N_TRIALS)
    modes = ["avd_plus", "deec_no_floor", "deec_no_slipobs", "deec_no_tank",
             "deec_full", "deec_edge"]
    summary = {m: run_mode(scenarios, m) for m in modes}
    per_scenario = {m: by_scenario(scenarios, m) for m in modes}
    results = {
        "seed": SEED,
        "n_trials": N_TRIALS,
        "scenario_counts": {k: sum(1 for s in scenarios if s.name == k)
                            for k in sorted(set(s.name for s in scenarios))},
        "summary": summary,
        "per_scenario": per_scenario,
        "latency_budget": latency_budget(),
    }
    out_path = "/home/runner/work/xuen/xuen/workspace/exp/deec_results.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
