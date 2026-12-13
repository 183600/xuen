"""U22 evidence: does "energy" have any causal path to "success" on UniBot-V1?

Two experiments, each explicit about what it is and is NOT.

E1 (DATA-GROUNDED proxy).  From the cached public UniBot-V1 G1 demonstrations
(rows cached under ./duo_rows_cache and ./r16_rows_cache) we compute a
dimensionless *thermal-load proxy* per task from the servo tracking error

        e[t] = q_cmd[t-lag] - q[t]          (PD command error ~ joint torque)

and the episode duration.  The proxy is

        L_task = E_t[ sum_{14 arm joints} e_j(t)^2 ]      (copper loss shape)

which is proportional to Joule heating *up to the (unknown) motor stiffness*.
It is a RELATIVE, per-task ranking, not watts.  We also record the fraction of
frames in "loaded hold" and the wrist-joint share of the load, because the G1
wrist pitch is the documented thermal bottleneck.

E2 (SYNTHETIC mechanism + break-even).  We drive the two-node winding/housing
thermal model of a quasi-direct-drive actuator (parameters from the published
2026 G1 study: R_wh=0.828 K/W, R_ha=1.44 K/W, C_w=15.9 J/K, C_h=146 J/K,
continuous = 1/3 peak) with a per-episode heat load h = P/P_cont and duration D.
A joint derates as its winding approaches the limit; an episode fails when the
required torque exceeds the derated available torque.  We compare three
execution policies over a horizon of B back-to-back episodes:

    baseline   : (h, D) as measured
    heat-aware : torque x0.80  (=> h x0.64), duration x1.25 (path-preserving
                 time scaling; the task path is unchanged, the timing is not)
    bimanual   : split load across both arms (h x0.5) when the task permits
                 (we assume a task-independent fraction f_b of episodes)

Numbers from E2 are properties of the STATED MODEL, not robot data.  The point
is the break-even structure: heat shaping only helps when the evaluation horizon
is long enough for thermal debt to accumulate.

Run:  PYTHONPATH=.pylibs python3 exp/energy_success_sim.py
"""
import glob
import json
import os
import re
import statistics as st

import numpy as np

from contact_phase_sim import load_rows, episodes, col, identify_servo

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "energy_success_results.json")
FPS = 30.0

# ---- actuator / thermal constants (published G1 study, fan on) --------------
B_COPPER = 0.4          # W/(N*m)^2, nominal G1 arm copper-loss coefficient
MJUCO_LIMIT = 5.0       # N*m, G1 wrist-pitch MJCF limit (bottleneck)
CONT_RATIO = 1.0 / 3.0  # continuous = 1/3 peak
PEAK_RATIO = 1.0 / CONT_RATIO
TAU_PEAK = MJUCO_LIMIT
TAU_CONT = TAU_PEAK * CONT_RATIO
P_CONT = B_COPPER * TAU_CONT ** 2
R_WH, R_HA = 0.828, 1.44   # K/W
C_W, C_H = 15.9, 146.0     # J/K
T_AMB = 25.0
DT_LIM = P_CONT * (R_WH + R_HA)       # winding rise at continuous steady state
DERATE_FRAC = 0.85                    # start derating at 85% of limit

ARM_KEYS = ("action.left_arm", "observation.state.left_arm",
            "action.right_arm", "observation.state.right_arm")
WRIST_IDX = (4, 5, 6)


# --------------------------------------------------------------- E1: load proxy
def task_load(task):
    rows = load_rows(task)
    eps = episodes(rows)
    recs = []
    for ei, frames in eps:
        if len(frames) < 20:
            continue
        qa = col(frames, "observation.state.left_arm", 7)
        qc = col(frames, "action.left_arm", 7)
        ra = col(frames, "observation.state.right_arm", 7)
        rc = col(frames, "action.right_arm", 7)
        gl = col(frames, "observation.state.left_gripper", 1)
        gr = col(frames, "observation.state.right_gripper", 1)
        if any(x is None for x in (qa, qc, ra, rc)):
            continue
        # same-frame command error, both arms concatenated
        e = np.concatenate([qc - qa, rc - ra], axis=1)      # (T,14)
        load = float(np.mean(np.sum(e ** 2, axis=1)))
        wrist = float(np.mean(np.sum(e[:, list(WRIST_IDX) + [7 + i for i in WRIST_IDX]] ** 2,
                                    axis=1)))
        # loaded-hold fraction: both grippers closed, low command motion
        v = np.mean(np.abs(np.diff(np.concatenate([qc, rc], axis=1), axis=0)), axis=1)
        thr = np.quantile(v, 0.25) if v.size else 0.0
        if gl is not None and gr is not None:
            closed = (gl[:, 0] < 1.5) & (gr[:, 0] < 1.5)
            hold = float(np.mean(closed[1:] & (v < thr)))
        else:
            hold = float("nan")
        dur = len(frames) / FPS
        recs.append({"episode": int(ei), "dur_s": dur, "load": load,
                     "wrist": wrist, "hold_frac": hold})
    return recs


def run_e1(tasks):
    per_task = {}
    pooled_load = []
    for t in tasks:
        recs = task_load(t)
        if not recs:
            continue
        loads = np.array([r["load"] for r in recs])
        wrists = np.array([r["wrist"] for r in recs])
        durs = np.array([r["dur_s"] for r in recs])
        holds = np.array([r["hold_frac"] for r in recs if not np.isnan(r["hold_frac"])])
        pooled_load += loads.tolist()
        per_task[t] = {
            "episodes": len(recs),
            "dur_med_s": round(float(np.median(durs)), 2),
            "dur_max_s": round(float(np.max(durs)), 2),
            "load_med": float(np.median(loads)),
            "wrist_med": float(np.median(wrists)),
            "hold_frac_med": round(float(np.median(holds)), 3) if holds.size else None,
        }
    L0 = float(np.median(pooled_load)) if pooled_load else 1.0
    for t, d in per_task.items():
        d["load_ratio"] = round(d["load_med"] / L0, 3)
        d["wrist_ratio"] = round(d["wrist_med"] / L0, 3)
        # map: median task -> 1.5x continuous power; this is the one modelling knob
        d["h_power"] = round(1.5 * d["load_ratio"], 3)
    # rank by total heat debt per episode: power x duration
    for t, d in per_task.items():
        d["heat_debt"] = round(d["h_power"] * d["dur_med_s"], 2)
    order = sorted(per_task, key=lambda t: per_task[t]["heat_debt"], reverse=True)
    return {"L0": L0, "per_task": per_task, "rank_by_heat_debt": order}


# ------------------------------------------------- E2: two-node thermal sim
def integrate_episode(Tw, Th, P, D, dt=1.0 / FPS):
    n = max(1, int(round(D / dt)))
    for _ in range(n):
        qwh = (Tw - Th) / R_WH
        qha = (Th - T_AMB) / R_HA
        dTw = (P - qwh) / C_W
        dTh = (qwh - qha) / C_H
        Tw += dTw * dt
        Th += dTh * dt
    return Tw, Th


def cooldown(Tw, Th, D, dt=1.0 / FPS):
    return integrate_episode(Tw, Th, 0.0, D, dt)


def available_ratio(Tw):
    """Available torque in CONTINUOUS-torque units.

    Cold: peak = PEAK_RATIO (3x).  At the continuous steady-state limit
    (Tw = Ta + dT_LIM): exactly 1x.  Above it: derates to 0 at 2x the limit.
    """
    x = (Tw - T_AMB) / DT_LIM          # 0 cold, 1 at continuous limit
    return max(0.0, min(PEAK_RATIO, PEAK_RATIO - (PEAK_RATIO - 1.0) * x))


def run_horizon(specs, B, cooldown_s=2.0, dt=1.0 / FPS):
    """specs: list of (h, D, name).  Cycles through them for B episodes."""
    Tw = Th = T_AMB
    succ = 0
    energy = 0.0
    n_succ = 0
    fails = 0
    for i in range(B):
        h, D, _ = specs[i % len(specs)]
        rho = available_ratio(Tw)          # available torque (continuous units)
        req = np.sqrt(max(h, 1e-9))        # required torque (continuous units)
        P = h * P_CONT
        if req <= rho:
            succ += 1
            n_succ += 1
        else:
            fails += 1
            D = D + cooldown_s            # failed episode -> extra rest
        energy += (P + 135.0) * D         # rest power + copper loss (W*s)
        Tw, Th = integrate_episode(Tw, Th, P, D, dt)
        Tw, Th = cooldown(Tw, Th, cooldown_s, dt)
    return {"success_rate": succ / B, "fails": fails,
            "kwh": energy / 3.6e6,
            "joule_per_success": (energy / n_succ) if n_succ else None}


def run_horizon_policy(h, D, B, slow_penalty=0.0, cooldown_s=2.0,
                       dt=1.0 / FPS):
    """Baseline policy on one repeating episode (no shaping)."""
    Tw = Th = T_AMB
    exp_succ = 0.0
    energy = 0.0
    n_succ = 0.0
    for _ in range(B):
        rho = available_ratio(Tw)
        req = np.sqrt(max(h, 1e-9))
        P = h * P_CONT
        ok = req <= rho
        p = (1.0 - slow_penalty) if ok else 0.0
        exp_succ += p
        n_succ += p
        dur = D + (0.0 if ok else cooldown_s)
        energy += (P + 135.0) * dur
        Tw, Th = integrate_episode(Tw, Th, P, dur, dt)
        Tw, Th = cooldown(Tw, Th, cooldown_s, dt)
    return {"exp_success_rate": exp_succ / B,
            "kwh": energy / 3.6e6,
            "joule_per_success": (energy / n_succ) if n_succ > 0 else None}


def time_to_first_failure(h, D, maxB=500, cooldown_s=2.0, dt=1.0 / FPS):
    Tw = Th = T_AMB
    req = np.sqrt(max(h, 1e-9))
    for i in range(1, maxB + 1):
        if req > available_ratio(Tw):
            return i
        P = h * P_CONT
        Tw, Th = integrate_episode(Tw, Th, P, D, dt)
        Tw, Th = cooldown(Tw, Th, cooldown_s, dt)
    return None


def run_e2(e1):
    per = e1["per_task"]
    tasks = e1["rank_by_heat_debt"]

    # (a) scale-free phase map: episodes-to-first-thermal-failure for (h, D).
    #     h <= 1.0 never derates below continuous; slow_penalty is irrelevant here.
    phase = {}
    for h in (0.7, 0.9, 1.0, 1.1, 1.3, 1.5, 2.0):
        for D in (10.0, 20.0, 40.0):
            bf = time_to_first_failure(h, D)
            phase[f"h{h}_D{int(D)}"] = {
                "episodes_to_first_failure": bf,
                "thermal_debt": bf is not None,
            }

    # (b) horizon sweep in a HEAVY regime (h=1.5, D=25s): with a 3% per-episode
    #     cost for conservative execution, baseline wins short, heat-aware wins
    #     long.  This is the break-even that must be measured, not assumed.
    heavy = {}
    for B in (5, 10, 20, 40, 100, 300):
        base = run_horizon_policy(1.5, 25.0, B, slow_penalty=0.0)
        # heat-aware: torque x0.8 (h x0.64), duration x1.25, 3% slow cost
        heat = _heat_aware(1.5, 25.0, B)
        bimb = _bimanual(1.5, 25.0, B)
        heavy[str(B)] = {"base": round(base["exp_success_rate"], 3),
                         "heat_aware": round(heat, 3),
                         "bimanual": round(bimb, 3)}

    # (c) LIGHT regime (h=0.7): no thermal debt -> energy shaping is pure cost
    light = {}
    for B in (10, 100):
        base = run_horizon_policy(0.7, 25.0, B, slow_penalty=0.0)
        heat = _heat_aware(0.7, 25.0, B)
        light[str(B)] = {"base": round(base["exp_success_rate"], 3),
                         "heat_aware": round(heat, 3)}

    # (d) full task cycle under a sweep of the (unknown) load->power scale s,
    #     i.e. h_task = s * load_ratio.  slow_penalty fixed at 3%.
    scale_sweep = {}
    for s in (0.7, 1.0, 1.3, 1.6, 2.0):
        out = {}
        for mode in ("baseline", "heat_aware", "bimanual"):
            exp_succ = 0.0
            energy = 0.0
            n = 0.0
            Tw = Th = T_AMB
            for _ in range(100):
                for t in tasks:
                    d = per[t]
                    h = s * d["load_ratio"]
                    D = max(d["dur_med_s"], 1.0)
                    if mode == "baseline":
                        hh, DD, pen = h, D, 0.0
                    elif mode == "heat_aware":
                        hh, DD, pen = h * 0.64, D * 1.25, 0.03
                    else:
                        hh = h * (0.5 if d["load_ratio"] >= 1.0 else 1.0)
                        DD, pen = D, 0.01
                    rho = available_ratio(Tw)
                    req = np.sqrt(max(hh, 1e-9))
                    P = hh * P_CONT
                    ok = req <= rho
                    p = (1.0 - pen) if ok else 0.0
                    exp_succ += p
                    n += p
                    dur = DD + (0.0 if ok else 2.0)
                    energy += (P + 135.0) * dur
                    Tw, Th = integrate_episode(Tw, Th, P, dur)
                    Tw, Th = cooldown(Tw, Th, 2.0)
            out[mode] = {"exp_success": round(exp_succ / (100 * len(tasks)), 3),
                         "kwh": round(energy / 3.6e6, 2),
                         "joule_per_success": (round(energy / n, 1) if n else None)}
        scale_sweep[str(s)] = out

    return {"phase_map": phase, "heavy_h1.5_D25": heavy,
            "light_h0.7_D25": light, "scale_sweep_s": scale_sweep,
            "assumptions": {
                "load_to_power_scale": "h_task = s * load_ratio (s swept)",
                "heat_aware": "torque x0.80 (h x0.64), duration x1.25, 3% slow cost",
                "bimanual": "load_ratio>=1.0 tasks splittable, 1% cost",
                "cooldown_s": 2.0,
                "peak_wrist_torque_Nm": TAU_PEAK,
                "continuous_ratio": CONT_RATIO,
            }}


def _heat_aware(h, D, B, slow_penalty=0.03):
    Tw = Th = T_AMB
    exp_succ = 0.0
    hh, DD = h * 0.64, D * 1.25
    for _ in range(B):
        req = np.sqrt(max(hh, 1e-9))
        ok = req <= available_ratio(Tw)
        exp_succ += (1.0 - slow_penalty) if ok else 0.0
        dur = DD + (0.0 if ok else 2.0)
        Tw, Th = integrate_episode(Tw, Th, hh * P_CONT, dur)
        Tw, Th = cooldown(Tw, Th, 2.0)
    return exp_succ / B


def _bimanual(h, D, B, pen=0.01):
    Tw = Th = T_AMB
    exp_succ = 0.0
    hh = h * 0.5
    for _ in range(B):
        req = np.sqrt(max(hh, 1e-9))
        ok = req <= available_ratio(Tw)
        exp_succ += (1.0 - pen) if ok else 0.0
        dur = D + (0.0 if ok else 2.0)
        Tw, Th = integrate_episode(Tw, Th, hh * P_CONT, dur)
        Tw, Th = cooldown(Tw, Th, 2.0)
    return exp_succ / B


def main():
    tasks = set()
    for cache in ("duo_rows_cache", "r16_rows_cache"):
        for p in glob.glob(os.path.join(HERE, cache, "*.json")):
            m = re.match(r"(.+)_(\d+)\.json$", os.path.basename(p))
            if m:
                tasks.add(m.group(1))
    e1 = run_e1(sorted(tasks))
    e2 = run_e2(e1)
    res = {
        "note": ("E1 relative data-grounded thermal-load proxy; "
                 "E2 synthetic two-node thermal/de-rating mechanism check"),
        "actuator": {"b_copper": B_COPPER, "wrist_peak_Nm": TAU_PEAK,
                     "continuous_ratio": CONT_RATIO,
                     "P_cont_W": round(P_CONT, 3),
                     "dT_limit_K": round(DT_LIM, 3),
                     "tau_winding_s": round(C_W * R_WH, 2)},
        "e1_thermal_load": e1,
        "e2_policy_model": e2,
    }
    with open(OUT, "w") as f:
        json.dump(res, f, indent=1, ensure_ascii=False)
    print(json.dumps(res, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
