#!/usr/bin/env python3
"""LLM-EMBC-AVD-TR: terrain-adaptive + real-time dual-arm transport simulator.

Stylized 2D sagittal simulation used only to validate qualitative trends:
  - terrain adaptation (elevation/slope/friction/softness belief, risk-adaptive speed & support margin,
    base-disturbance feedforward into dual-arm coupling controller)
  - real-time layered control (slow affect loop, 50 Hz nominal plan, 500 Hz CBF-like safety filter,
    anytime budget, stale-command guard, fallback)
All numbers are simulation outputs, not hardware measurements.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from typing import Dict

import numpy as np

G = 9.81
DT = 0.002
T_END = 18.0
N_STEPS = int(T_END / DT)
X_END = 8.5
N_MED = 10          # medium loop every 10 fast steps = 50 Hz
MED_DT = DT * N_MED


# ---------------- terrain world ----------------
def terrain_height(x):
    x = np.asarray(x, dtype=float)
    return (0.12 * np.sin(0.9 * x)
            + 0.05 * np.sin(2.4 * x + 0.5)
            + 0.08 * np.exp(-((x - 5.2) / 0.20) ** 2))


def terrain_slope(x):
    x = np.asarray(x, dtype=float)
    return (0.12 * 0.9 * np.cos(0.9 * x)
            + 0.05 * 2.4 * np.cos(2.4 * x + 0.5)
            - 0.08 * 2 * (x - 5.2) / (0.20 ** 2) * np.exp(-((x - 5.2) / 0.20) ** 2))


def terrain_curvature(x):
    x = np.asarray(x, dtype=float)
    return (0.12 * (0.9 ** 2) * np.sin(0.9 * x)
            + 0.05 * (2.4 ** 2) * np.sin(2.4 * x + 0.5))


def terrain_mu(x):
    x = np.asarray(x, dtype=float)
    return 0.85 - 0.70 * np.exp(-((x - 3.5) / 0.45) ** 2)


def terrain_kappa(x):
    x = np.asarray(x, dtype=float)
    return 1.0 - 0.65 * np.exp(-((x - 6.5) / 0.5) ** 2)


def terrain_rough(x):
    x = np.asarray(x, dtype=float)
    return np.abs(terrain_curvature(x)) + 0.15 * np.abs(terrain_slope(x))


@dataclass
class EnvParams:
    terrain_adapt: bool
    cbf_filter: bool
    slew_affect: bool
    anytime: bool
    affect_enabled: bool
    force_override: bool


METHODS: Dict[str, EnvParams] = {
    "AVD+ (baseline)": EnvParams(False, False, False, False, True, False),
    "Terrain-NoRT": EnvParams(True, True, False, False, True, False),
    "RT-NoTerrain": EnvParams(False, True, True, True, True, True),
    "Ours (TR-full)": EnvParams(True, True, True, True, True, True),
    "Abl-NoCBF": EnvParams(True, False, True, True, True, True),
    "Abl-NoAffect": EnvParams(True, True, True, True, False, True),
    "Abl-NoSlew": EnvParams(True, True, False, True, True, True),
}


def affect_raw(t):
    # sudden mood change at t=5s: calm -> anxious
    if t < 5.0:
        return {"label": "calm", "speed_scale": 0.70, "force_limit": 10.0}
    return {"label": "anxious", "speed_scale": 1.15, "force_limit": 16.0}


def run_episode(flags: EnvParams, seed: int = 0):
    rng = np.random.default_rng(seed)

    # state
    x = 0.0
    v = 0.0
    z = terrain_height(0.0) + 0.75
    vz = 0.0
    th = 0.0
    om = 0.0
    e = np.zeros(2)
    ed = np.zeros(2)

    # slow/affect state
    p_aff = {"speed_scale": 0.70, "force_limit": 10.0}
    last_a_nom = 0.0
    last_a_cmd = 0.0
    last_x_ddot = 0.0
    last_z_ddot = 0.0

    # logs
    e_hist = []
    margin_hist = []
    speed_hist = []
    force_imb_hist = []
    safety_viol = 0
    slip_events = 0
    med_miss = 0
    med_degraded = 0
    med_total = 0
    fast_miss = 0
    fast_total = 0
    infeasible = 0
    affect_rate_max = 0.0
    fell = False
    dropped = False
    min_margin = 1e9
    max_e = 0.0

    rng_t_med = np.random.default_rng(1000 + seed)
    rng_t_fast = np.random.default_rng(2000 + seed)
    rng_bel = np.random.default_rng(3000 + seed)

    for k in range(N_STEPS):
        t = k * DT

        # ---------------- medium loop: perception/planning ----------------
        if k % N_MED == 0:
            med_total += 1
            # synthetic execution time (ms)
            t_exec = 7.0 + rng_t_med.exponential(1.5)
            if rng_t_med.random() < 0.04:
                t_exec += rng_t_med.uniform(10.0, 25.0)

            # belief (delayed by ~60ms and noisy)
            xd = max(0.0, x - 0.06 * max(v, 0.0))
            if flags.terrain_adapt:
                slope_hat = float(terrain_slope(xd)) + rng_bel.normal(0, 0.01)
                mu_hat = max(0.10, float(terrain_mu(xd)) - 0.05 + rng_bel.normal(0, 0.01))
                kap_hat = float(terrain_kappa(xd))
                rough_hat = max(0.0, float(terrain_rough(xd)) + rng_bel.normal(0, 0.01))
                h_hat = float(terrain_height(xd)) + rng_bel.normal(0, 0.002)
            else:
                slope_hat = 0.0
                mu_hat = 0.55
                kap_hat = 1.0
                rough_hat = 0.0
                h_hat = 0.75

            risk = float(np.clip(
                0.8 * abs(slope_hat) + 1.2 * rough_hat
                + 1.5 * max(0.0, 0.70 - mu_hat)
                + 0.8 * (1.0 - kap_hat), 0.0, 2.0))
            speed_limit = float(np.clip(1.0 - 0.55 * risk, 0.28, 1.0))
            l_eff = float(np.clip(0.32 * (1.0 - 0.40 * risk), 0.09, 0.32))
            force_env = float(np.clip(20.0 * (1.0 - 0.25 * risk), 6.0, 20.0))

            # affect with optional slew rate + force override
            raw = affect_raw(t)
            if not flags.affect_enabled:
                raw = {"label": "neutral", "speed_scale": 0.85, "force_limit": 13.0}
            if flags.slew_affect:
                ds = np.clip(raw["speed_scale"] - p_aff["speed_scale"],
                             -0.60 * DT * N_MED, 0.60 * DT * N_MED)
                df = np.clip(raw["force_limit"] - p_aff["force_limit"],
                             -2.0 * DT * N_MED, 2.0 * DT * N_MED)
                p_aff["speed_scale"] += ds
                p_aff["force_limit"] += df
                affect_rate_max = max(affect_rate_max, abs(ds) / (DT * N_MED))
            else:
                old_ss = p_aff["speed_scale"]
                p_aff = dict(raw)
                affect_rate_max = max(affect_rate_max,
                                      abs(p_aff["speed_scale"] - old_ss) / (DT * N_MED))
            if flags.force_override:
                p_aff["force_limit"] = min(p_aff["force_limit"], force_env)

            v_des = 0.95 * p_aff["speed_scale"] * speed_limit
            slope_ff = float(np.arctan(slope_hat))
            a_ff = G * np.sin(slope_ff) if flags.terrain_adapt else 0.0
            a_nom = 4.0 * (v_des - v) + a_ff

            # anytime budget / deadline handling
            if flags.anytime:
                budget_ms = 14.0
                if t_exec > budget_ms:
                    med_degraded += 1
                    a_plan = last_a_nom  # conservative hold of previous plan
                else:
                    a_plan = a_nom
            else:
                if t_exec > 20.0:
                    med_miss += 1
                    a_plan = last_a_nom
                else:
                    a_plan = a_nom
            last_a_nom = a_plan

            # store medium-loop quantities used by fast loop
            cur = {
                "a_plan": a_plan, "slope_hat": slope_hat, "mu_hat": mu_hat,
                "l_eff": l_eff, "h_hat": h_hat, "risk": risk,
                "theta_ref": slope_ff if flags.terrain_adapt else 0.0,
                "force_limit": p_aff["force_limit"],
                "speed_scale": p_aff["speed_scale"],
            }

        # ---------------- fast loop: safety filter + dynamics ----------------
        fast_total += 1
        t_fast = 0.15 + rng_t_fast.exponential(0.05)
        if rng_t_fast.random() < 0.003:
            t_fast += rng_t_fast.uniform(1.0, 3.0)
        if t_fast > 2.0:
            fast_miss += 1
            a_cmd = last_a_cmd
        else:
            a_nom_now = cur["a_plan"]
            if flags.cbf_filter:
                a_max = min((G / max(z, 0.2)) * cur["l_eff"] * 0.85,
                            cur["mu_hat"] * G * 0.80, 3.0)
                if a_max < 0.05:
                    infeasible += 1
                    a_cmd = 0.0
                    med_degraded += 1 if flags.anytime else 0
                else:
                    a_cmd = float(np.clip(a_nom_now, -a_max, a_max))
            else:
                a_cmd = float(np.clip(a_nom_now, -3.0, 3.0))
            last_a_cmd = a_cmd

        # world actuals
        s_act = float(terrain_slope(x))
        mu_act = float(terrain_mu(x))
        rough_act = float(terrain_rough(x))
        curv_act = float(terrain_curvature(x))

        rough_acc = -0.35 * rough_act * (v ** 2) * np.sin(15.0 * x)
        a_act = a_cmd - G * np.sin(np.arctan(s_act)) + rough_acc - 0.10 * v

        # traction / slip
        traction_need = abs(a_cmd)
        if traction_need > mu_act * G * 0.95:
            slip_events += 1
            v *= 0.985
            a_act -= 0.3 * np.sign(a_cmd) * traction_need

        v = float(np.clip(v + a_act * DT, -0.5, 2.0))
        x = x + v * DT

        # vertical
        z_ref_act = (float(terrain_height(x)) + 0.75) if flags.terrain_adapt else 0.75
        d_vert = -0.5 * rough_act * (v ** 2) * np.sin(12.0 * x)
        z_ddot = -30.0 * (z - z_ref_act) - 8.0 * vz + d_vert
        vz += z_ddot * DT
        z += vz * DT

        # pitch
        th_ref = cur["theta_ref"]
        pitch_dist = (3.0 * (np.arctan(s_act) - th_ref) * min(v, 1.5)
                      + 0.8 * rough_act * min(v, 1.5) * np.sin(11.0 * x))
        om_dot = -25.0 * (th - th_ref) - 6.0 * om + pitch_dist
        om += om_dot * DT
        th += om * DT
        if abs(th) > 0.45:
            fell = True

        # safety margin and violation accounting
        zmp_margin = cur["l_eff"] - abs((z / G) * a_cmd)
        min_margin = min(min_margin, zmp_margin)
        margin_hist.append(zmp_margin)
        if zmp_margin < 0.0 or abs(a_cmd) > mu_act * G:
            safety_viol += 1

        # ---------------- dual-arm object coupling ----------------
        d_obj = np.array([1.5 * (-a_act - G * np.sin(th)),
                          0.8 * (-z_ddot + 0.5 * G * abs(th))])
        if flags.terrain_adapt:
            # real-time base-motion feedforward from IMU/encoders (imperfect cancellation)
            ff = 0.95 * np.array([a_act + G * np.sin(th),
                                  z_ddot - 0.5 * G * abs(th)])
            kp_o, kd_o = 70.0, 14.0
        else:
            ff = np.zeros(2)
            kp_o, kd_o = 25.0, 6.0
        u_arm = ff - kp_o * e - kd_o * ed
        a_force_max = cur["force_limit"] / 1.0  # m_obj = 1 kg
        un = np.linalg.norm(u_arm)
        if un > a_force_max:
            u_arm = u_arm * (a_force_max / un)
        ed = ed + (d_obj + u_arm) * DT
        e = e + ed * DT
        ce = float(np.linalg.norm(e))
        e_hist.append(ce)
        max_e = max(max_e, ce)
        if ce > 0.12:
            dropped = True

        # force split / imbalance (terrain-adaptive load redistribution)
        f_tot = 2.0 * float(np.linalg.norm(u_arm - d_obj))
        if flags.terrain_adapt:
            gamma = float(np.clip(0.5 + 0.10 * th + 0.02 * a_cmd, 0.35, 0.65))
        else:
            gamma = 0.5
        f_L, f_R = gamma * f_tot, (1.0 - gamma) * f_tot
        force_imb_hist.append(abs(f_L - f_R) / (f_L + f_R + 1e-6))

        speed_hist.append(v)
        last_x_ddot = a_act
        last_z_ddot = z_ddot

        if x >= X_END:
            break

    reached = x >= X_END - 0.25
    success = bool(reached and not fell and not dropped
                   and safety_viol == 0 and slip_events == 0)
    return {
        "success": success,
        "reached": bool(reached),
        "fell": bool(fell),
        "dropped": bool(dropped),
        "final_x": float(x),
        "completion_time": float((k + 1) * DT) if reached else float("nan"),
        "mean_speed": float(np.mean(speed_hist)),
        "coupling_rmse": float(np.sqrt(np.mean(np.square(e_hist)))),
        "coupling_max": float(max_e),
        "min_safety_margin": float(min_margin),
        "safety_violations": int(safety_viol),
        "slip_events": int(slip_events),
        "deadline_miss_rate": float(med_miss / max(med_total, 1)),
        "degraded_rate": float(med_degraded / max(med_total, 1)),
        "fast_miss_rate": float(fast_miss / max(fast_total, 1)),
        "infeasible_rate": float(infeasible / max(med_total, 1)),
        "force_imbalance_mean": float(np.mean(force_imb_hist)),
        "affect_rate_max": float(affect_rate_max),
    }


def main():
    n_mc = 12
    summary = {}
    for name, flags in METHODS.items():
        runs = [run_episode(flags, seed=s) for s in range(n_mc)]
        agg = {}
        for key in runs[0]:
            vals = np.array([r[key] for r in runs], dtype=float)
            if key in ("fell", "dropped", "success", "reached"):
                agg[key] = float(np.mean(vals))
            elif key == "completion_time":
                finite = vals[np.isfinite(vals)]
                agg[key + "_mean"] = float(np.mean(finite)) if len(finite) else float("nan")
                agg[key + "_success_rate"] = float(len(finite) / len(vals))
            else:
                agg[key + "_mean"] = float(np.mean(vals))
        summary[name] = agg
        print(f"\n=== {name} ===")
        for k2, v2 in agg.items():
            print(f"  {k2}: {v2:.4f}" if isinstance(v2, float) else f"  {k2}: {v2}")
    with open("/home/runner/work/xuen/xuen/workspace/exp/terrain_rt_results.json",
              "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
