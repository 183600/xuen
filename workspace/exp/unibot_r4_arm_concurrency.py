#!/usr/bin/env python3
"""Round-4 arm-dynamics + concurrent-serving analysis for UniBot.

Inputs (local, no network):
  - exp/unibot_states/*.npz  (12 tasks x 2 episodes: 'random' 1000 frames, 'contig' 800 frames)
  - rounds/unibot_r4_intel/profile_summary.json
Outputs:
  - exp/unibot_r4_arm_concurrency_results.json
"""
import glob
import json
import math
import os
import random
from collections import defaultdict

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPZ_DIR = os.path.join(ROOT, "exp", "unibot_states")
OUT = os.path.join(ROOT, "exp", "unibot_r4_arm_concurrency_results.json")
FPS = 30.0


def q(a, p):
    return float(np.quantile(np.asarray(a, dtype=float), p)) if len(a) else 0.0


def rms(a):
    a = np.asarray(a, dtype=float)
    return float(np.sqrt(np.mean(a * a))) if a.size else 0.0


def analyze_episode(d):
    out = {}
    for side in ("left", "right"):
        arm = np.asarray(d[f"observation.state.{side}_arm"], dtype=float)
        ee = np.asarray(d[f"observation.state.{side}_ee_pose_gripper_base"], dtype=float)
        grip = np.asarray(d[f"observation.state.{side}_gripper"], dtype=float).reshape(-1)
        a_ee = np.asarray(d[f"action.{side}_ee_pose_gripper_base"], dtype=float)
        a_grip = np.asarray(d[f"action.{side}_gripper"], dtype=float).reshape(-1)
        # per-frame finite differences -> per-second kinematics
        v = np.diff(arm, axis=0) * FPS
        acc = np.diff(v, axis=0) * FPS
        jerk = np.diff(acc, axis=0) * FPS
        speed = np.linalg.norm(v, axis=1)
        accn = np.linalg.norm(acc, axis=1)
        jerkn = np.linalg.norm(jerk, axis=1)
        # EE linear speed (xyz only)
        vee = np.diff(ee[:, :3], axis=0) * FPS
        speed_ee = np.linalg.norm(vee, axis=1)
        # action-state lag: action[t] vs state[t+k]
        lag_rmse = {}
        for k in range(0, 6):
            n = len(ee) - k
            lag_rmse[str(k)] = rms(a_ee[:n, :3] - ee[k:k + n, :3])
        # gripper transitions (threshold on change)
        dg = np.abs(np.diff(grip))
        grip_events = int(np.sum(dg > 0.05))
        out[side] = {
            "frames": int(len(arm)),
            "joint_speed_p50": q(speed, 0.5),
            "joint_speed_p90": q(speed, 0.9),
            "joint_speed_p99": q(speed, 0.99),
            "joint_acc_p99": q(accn, 0.99),
            "joint_jerk_p99": q(jerkn, 0.99),
            "ee_speed_p50": q(speed_ee, 0.5),
            "ee_speed_p99": q(speed_ee, 0.99),
            "gripper_range": float(grip.max() - grip.min()),
            "gripper_events": grip_events,
            "action_state_lag_rmse_xyz": lag_rmse,
            "action_gripper_vs_state_rmse": rms(a_grip - grip),
        }
        out[f"_{side}_speed"] = speed
        out[f"_{side}_grip"] = grip
        out[f"_{side}_a_ee"] = a_ee
        out[f"_{side}_a_grip"] = a_grip
        out[f"_{side}_ee"] = ee
    # dual-arm concurrency: active = speed > 0.05 rad/s (near-still threshold)
    sl = out.pop("_left_speed")
    sr = out.pop("_right_speed")
    n = min(len(sl), len(sr))
    sl, sr = sl[:n], sr[:n]
    act_l = sl > 0.05
    act_r = sr > 0.05
    out["dual_arm"] = {
        "both_active_frac": float(np.mean(act_l & act_r)),
        "left_only_frac": float(np.mean(act_l & ~act_r)),
        "right_only_frac": float(np.mean(~act_l & act_r)),
        "both_idle_frac": float(np.mean(~act_l & ~act_r)),
        "speed_corr": float(np.corrcoef(sl, sr)[0, 1]) if n > 2 and sl.std() > 0 and sr.std() > 0 else 0.0,
    }
    # chunk hold error: zero-order hold of action at chunk start vs true action
    hold = {}
    act_arrays = {side: (out.pop(f"_{side}_a_ee"), out.pop(f"_{side}_a_grip"))
                  for side in ("left", "right")}
    for ta in (1, 2, 4, 8, 16):
        errs_ee, errs_g = [], []
        for side in ("left", "right"):
            a_ee, a_g = act_arrays[side]
            idx = np.arange(0, len(a_ee), ta)
            rep = np.repeat(idx, ta)[:len(a_ee)]
            errs_ee.append(a_ee - a_ee[rep])
            errs_g.append(a_g - a_g[rep])
        hold[str(ta)] = {
            "ee_xyz_rmse": rms(np.concatenate([e[:, :3] for e in errs_ee], axis=0)),
            "ee_rpy_rmse": rms(np.concatenate([e[:, 3:] for e in errs_ee], axis=0)),
            "gripper_rmse": rms(np.concatenate(errs_g, axis=0)),
        }
    out["chunk_hold_error"] = hold
    # clean private arrays
    for k in list(out.keys()):
        if k.startswith("_"):
            out.pop(k)
    return out


def main():
    files = sorted(glob.glob(os.path.join(NPZ_DIR, "*.npz")))
    per_task = {}
    agg = defaultdict(list)
    for f in files:
        task = os.path.basename(f).replace("G1_Dex1_", "").replace(".npz", "")
        z = np.load(f, allow_pickle=True)
        eps = {}
        for variant in z.files:
            d = z[variant].item()
            r = analyze_episode(d)
            eps[variant] = r
            for side in ("left", "right"):
                for k in ("joint_speed_p50", "joint_speed_p90", "joint_speed_p99",
                          "joint_acc_p99", "joint_jerk_p99", "ee_speed_p99",
                          "gripper_range", "gripper_events"):
                    agg[f"{side}_{k}"].append(r[side][k])
            for k, v in r["dual_arm"].items():
                agg[f"dual_{k}"].append(v)
            for ta, v in r["chunk_hold_error"].items():
                for kk, vv in v.items():
                    agg[f"hold_ta{ta}_{kk}"].append(vv)
            for side in ("left", "right"):
                for lag, vv in r[side]["action_state_lag_rmse_xyz"].items():
                    agg[f"lag_{side}_{lag}"].append(vv)
        per_task[task] = eps

    summary = {}
    for k, vals in sorted(agg.items()):
        summary[k] = {
            "mean": float(np.mean(vals)),
            "median": float(np.median(vals)),
            "p90": q(vals, 0.9),
            "min": float(np.min(vals)),
            "max": float(np.max(vals)),
        }

    # ---- analytic concurrency capacity table ----
    capacity = {}
    for ta in (1, 2, 4, 8, 16):
        D = ta / FPS
        row = {"chunk_seconds": D, "calls_per_episode_180s": int(180.0 / D)}
        for n in (1, 2, 3, 4):
            row[f"N{n}"] = {
                "arrival_rate_hz": n / D,
                "max_serial_latency_ms": 1000.0 * D / n,
                "max_serial_latency_ms_if_phase_locked": 1000.0 * D,
            }
        capacity[str(ta)] = row

    # ---- simple deadline-aware batching simulation ----
    # Assumptions (explicit): service time for a batch of size b is
    # L(b) = base + per_extra*(b-1) ms; arrivals are uniform random phases over
    # the chunk period D; a batch is dispatched when either size==N or the
    # oldest request has waited `window` ms. Report per-request latency and
    # deadline miss (latency > D) over 2000 chunks per port.
    sim = {}
    rng = random.Random(20261224)
    for ta in (4, 8, 16):
        D_ms = 1000.0 * ta / FPS
        for n in (1, 2, 3, 4):
            for base, per_extra in ((80.0, 25.0), (150.0, 30.0)):
                for window in (0.0, 20.0, 40.0):
                    # generate arrival times for 2000 chunks per port
                    arrivals = []
                    for p in range(n):
                        t = rng.uniform(0, D_ms)
                        for _ in range(2000):
                            arrivals.append((t, p))
                            t += D_ms
                    arrivals.sort()
                    latencies = []
                    i = 0
                    while i < len(arrivals):
                        t0, _ = arrivals[i]
                        batch = [arrivals[i]]
                        j = i + 1
                        while j < len(arrivals) and len(batch) < n:
                            tj, _ = arrivals[j]
                            if tj - t0 <= window:
                                batch.append(arrivals[j]); j += 1
                            else:
                                break
                        b = len(batch)
                        service = base + per_extra * (b - 1)
                        # all requests in batch complete at t0 + service
                        for (ta_i, _) in batch:
                            latencies.append(t0 + service - ta_i)
                        i = j
                    lat = np.asarray(latencies)
                    sim[f"ta{ta}_N{n}_base{int(base)}_win{int(window)}"] = {
                        "p50_ms": float(np.quantile(lat, 0.5)),
                        "p95_ms": float(np.quantile(lat, 0.95)),
                        "p99_ms": float(np.quantile(lat, 0.99)),
                        "jitter_p95_minus_p50_ms": float(np.quantile(lat, 0.95) - np.quantile(lat, 0.5)),
                        "deadline_ms": D_ms,
                        "deadline_miss_rate": float(np.mean(lat > D_ms)),
                    }

    result = {
        "meta": {
            "tasks": len(files),
            "episodes_per_task": 2,
            "variants": ["random(1000 frames)", "contig(800 frames)"],
            "fps": FPS,
            "note": "npz files contain observation states + EE/gripper actions (no joint action arrays)",
        },
        "summary": summary,
        "capacity": capacity,
        "batching_sim": sim,
        "per_task": per_task,
    }
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=1)
    print("wrote", OUT)
    print("tasks", len(files))
    for k in ("left_joint_speed_p99", "right_joint_speed_p99", "left_joint_jerk_p99",
              "right_joint_jerk_p99", "dual_both_active_frac", "dual_both_idle_frac",
              "dual_speed_corr", "hold_ta1_ee_xyz_rmse", "hold_ta4_ee_xyz_rmse",
              "hold_ta8_ee_xyz_rmse", "hold_ta16_ee_xyz_rmse",
              "lag_left_0", "lag_left_1", "lag_right_0", "lag_right_1"):
        if k in summary:
            s = summary[k]
            print(f"{k}: mean={s['mean']:.4f} median={s['median']:.4f} p90={s['p90']:.4f} min={s['min']:.4f} max={s['max']:.4f}")


if __name__ == "__main__":
    main()
