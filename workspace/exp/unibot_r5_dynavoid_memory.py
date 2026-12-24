#!/usr/bin/env python3
"""Round-5 UniBot probe: dynamic-obstacle risk profile and memory ablations.

Inputs (local):
  - exp/unibot_states/*.npz (12 tasks; random/contig state segments)
  - rounds/unibot_r4_intel/{profile_summary.json,stats/*.json}
  - exp/r4_hier_mobile_results.json
Output:
  - exp/unibot_r5_dynavoid_memory_results.json
"""
import glob
import json
import os
from collections import defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FPS = 30.0
NPZ_GLOB = os.path.join(HERE, "unibot_states", "*.npz")
INTEL = os.path.join(ROOT, "rounds", "unibot_r4_intel")
OUT = os.path.join(HERE, "unibot_r5_dynavoid_memory_results.json")

STATE_KEYS = [
    "observation.state.left_ee_pose_gripper_base",
    "observation.state.right_ee_pose_gripper_base",
    "observation.state.left_gripper",
    "observation.state.right_gripper",
    "observation.state.left_arm",
    "observation.state.right_arm",
    "observation.state.waist_state_joint",
]


def q(a, p):
    return float(np.quantile(np.asarray(a, dtype=float), p)) if len(a) else 0.0


def collect_segments(min_len=60):
    segs = []
    for f in sorted(glob.glob(NPZ_GLOB)):
        task = os.path.basename(f)[:-4]
        d = np.load(f, allow_pickle=True)
        for key in ("random", "contig"):
            x = d[key].item()
            fi = np.asarray(x["frame_index"])
            breaks = np.where(np.diff(fi) != 1)[0] + 1
            loaded = {k: np.asarray(x[k]) for k in STATE_KEYS}
            for idx in np.split(np.arange(len(fi)), breaks):
                if len(idx) >= min_len:
                    seg = {k: v[idx] for k, v in loaded.items()}
                    seg["task"] = task
                    seg["source"] = key
                    segs.append(seg)
    return segs


def feature_matrix(seg):
    lee = seg["observation.state.left_ee_pose_gripper_base"]
    ree = seg["observation.state.right_ee_pose_gripper_base"]
    lg = seg["observation.state.left_gripper"].reshape(-1, 1)
    rg = seg["observation.state.right_gripper"].reshape(-1, 1)
    la = seg["observation.state.left_arm"]
    ra = seg["observation.state.right_arm"]
    w = seg["observation.state.waist_state_joint"]
    return np.concatenate([lee, ree, lg, rg, la, ra, w], axis=1)


def trajectory_risk(segs):
    inter, speed, disp30 = [], [], []
    for seg in segs:
        lee = seg["observation.state.left_ee_pose_gripper_base"][:, :3]
        ree = seg["observation.state.right_ee_pose_gripper_base"][:, :3]
        inter.extend(np.linalg.norm(lee - ree, axis=1).tolist())
        for p in (lee, ree):
            v = np.diff(p, axis=0) * FPS
            speed.extend(np.linalg.norm(v, axis=1).tolist())
            disp30.extend(np.linalg.norm(p[30:] - p[:-30], axis=1)[::30].tolist())
    inter = np.asarray(inter)
    speed = np.asarray(speed)
    disp30 = np.asarray(disp30)
    return {
        "segments": len(segs),
        "frames": int(len(inter)),
        "interarm_distance_m": {
            "min": round(float(inter.min()), 4),
            "p05": round(q(inter, 0.05), 4),
            "p50": round(q(inter, 0.50), 4),
            "p95": round(q(inter, 0.95), 4),
            "frac_lt_015": round(float(np.mean(inter < 0.15)), 4),
            "frac_lt_020": round(float(np.mean(inter < 0.20)), 4),
        },
        "ee_speed_mps": {
            "p50": round(q(speed, 0.50), 3),
            "p95": round(q(speed, 0.95), 3),
            "p99": round(q(speed, 0.99), 3),
            "max": round(float(speed.max()), 3),
        },
        "chunk30_displacement_m": {
            "p50": round(q(disp30, 0.50), 3),
            "p95": round(q(disp30, 0.95), 3),
            "p99": round(q(disp30, 0.99), 3),
            "max": round(float(disp30.max()), 3),
            "frac_gt_015": round(float(np.mean(disp30 > 0.15)), 4),
        },
    }


def reaction_budget():
    safe_buffer = 0.15
    rows = []
    for ta in (1, 4, 8, 30):
        latency_ms = ta / FPS * 1000.0
        for v in (0.25, 0.50, 1.00):
            travel = v * ta / FPS
            rows.append({
                "chunk_frames": ta,
                "latency_ms": round(latency_ms, 1),
                "obstacle_speed_mps": v,
                "obstacle_travel_m": round(travel, 3),
                "travel_over_015_buffer": round(travel / safe_buffer, 2),
                "fits_safe_buffer": bool(travel < safe_buffer),
            })
    return rows


def envelope_audit(segs):
    files = sorted(glob.glob(os.path.join(INTEL, "stats", "*.json")))
    keys = [
        "action.left_arm",
        "action.right_arm",
        "action.left_ee_pose_gripper_base",
        "action.right_ee_pose_gripper_base",
    ]
    env = {}
    for k in keys:
        los, his = [], []
        for f in files:
            st = json.load(open(f))
            if k in st:
                los.append(st[k]["q01"])
                his.append(st[k]["q99"])
        env[k] = (np.min(np.asarray(los), axis=0), np.max(np.asarray(his), axis=0))
    spaces = {
        "joint": [
            ("observation.state.left_arm", "action.left_arm"),
            ("observation.state.right_arm", "action.right_arm"),
        ],
        "ee": [
            ("observation.state.left_ee_pose_gripper_base", "action.left_ee_pose_gripper_base"),
            ("observation.state.right_ee_pose_gripper_base", "action.right_ee_pose_gripper_base"),
        ],
    }
    out = {}
    for space, pairs in spaces.items():
        hold_bad, zero_bad = [], []
        for seg in segs:
            for obs_key, act_key in pairs:
                state = seg[obs_key]
                lo, hi = env[act_key]
                hold_bad.append(float(np.mean(np.any((state < lo) | (state > hi), axis=1))))
                zero = np.zeros_like(state)
                zero_bad.append(float(np.mean(np.any((zero < lo) | (zero > hi), axis=1))))
        out[space] = {
            "hold_current_state_violation_rate": round(float(np.mean(hold_bad)), 4),
            "zero_action_violation_rate": round(float(np.mean(zero_bad)), 4),
        }
    return out


def memory_history_probe(segs):
    H = 30
    windows = (1, 5, 15, 30, 60)
    groups = [s for s in segs if len(s[STATE_KEYS[0]]) >= 90]
    results = []
    for win in windows:
        X, Y, g = [], [], []
        for gi, seg in enumerate(groups):
            F = feature_matrix(seg)
            n = len(F)
            lee = seg["observation.state.left_ee_pose_gripper_base"][:, :3]
            ree = seg["observation.state.right_ee_pose_gripper_base"][:, :3]
            for t in range(win, n - H - 1, 10):
                hist = F[t - win:t + 1:max(1, win // 4)]
                X.append(np.concatenate([F[t], F[t] - F[t - win], hist.reshape(-1)]))
                Y.append(np.concatenate([lee[t + H] - lee[t], ree[t + H] - ree[t]]))
                g.append(gi)
        X = np.asarray(X)
        Y = np.asarray(Y)
        g = np.asarray(g)
        rng = np.random.default_rng(0)
        ug = np.unique(g)
        rng.shuffle(ug)
        folds = np.array_split(ug, 5)
        errs, base = [], []
        for fold in folds:
            te = np.isin(g, fold)
            tr = ~te
            mu = X[tr].mean(0)
            sd = X[tr].std(0) + 1e-6
            Xt = (X[tr] - mu) / sd
            Xv = (X[te] - mu) / sd
            lam = 1e-2
            A = Xt.T @ Xt + lam * np.eye(Xt.shape[1])
            W = np.linalg.solve(A, Xt.T @ Y[tr])
            pred = Xv @ W
            errs.append(float(np.sqrt(np.mean((pred - Y[te]) ** 2))))
            base.append(float(np.sqrt(np.mean((Y[te] - Y[tr].mean(0)) ** 2))))
        results.append({
            "history_frames": win,
            "history_seconds": round(win / FPS, 3),
            "feature_dim": int(X.shape[1]),
            "samples": int(len(X)),
            "cv_rmse": round(float(np.mean(errs)), 4),
            "mean_baseline_rmse": round(float(np.mean(base)), 4),
        })
    return results


def episodic_retrieval_probe(segs):
    tasks = defaultdict(list)
    for s in segs:
        tasks[s["task"]].append(s)
    per_task = {}
    for task, ss in tasks.items():
        if len(ss) < 2:
            continue
        mse_ret, mse_mean, mse_zero = [], [], []
        for te in range(len(ss)):
            mem, memy = [], []
            for si, seg in enumerate(ss):
                if si == te:
                    continue
                F = feature_matrix(seg)
                n = len(F)
                lee = seg["observation.state.left_ee_pose_gripper_base"][:, :3]
                ree = seg["observation.state.right_ee_pose_gripper_base"][:, :3]
                for t in range(0, n - 30, 5):
                    mem.append(F[t])
                    memy.append(np.concatenate([lee[t + 30] - lee[t], ree[t + 30] - ree[t]]))
            if not mem:
                continue
            mem = np.asarray(mem)
            memy = np.asarray(memy)
            mu = mem.mean(0)
            sd = mem.std(0) + 1e-6
            memn = (mem - mu) / sd
            seg = ss[te]
            F = feature_matrix(seg)
            n = len(F)
            lee = seg["observation.state.left_ee_pose_gripper_base"][:, :3]
            ree = seg["observation.state.right_ee_pose_gripper_base"][:, :3]
            for t in range(0, n - 30, 10):
                qv = (F[t] - mu) / sd
                d = np.linalg.norm(memn - qv, axis=1)
                j = int(np.argmin(d))
                y = np.concatenate([lee[t + 30] - lee[t], ree[t + 30] - ree[t]])
                mse_ret.append(float(np.mean((memy[j] - y) ** 2)))
                mse_mean.append(float(np.mean((memy.mean(0) - y) ** 2)))
                mse_zero.append(float(np.mean(y ** 2)))
        if mse_ret:
            per_task[task] = {
                "queries": len(mse_ret),
                "retrieval_rmse": round(float(np.sqrt(np.mean(mse_ret))), 4),
                "mean_baseline_rmse": round(float(np.sqrt(np.mean(mse_mean))), 4),
                "zero_baseline_rmse": round(float(np.sqrt(np.mean(mse_zero))), 4),
            }
    agg = {
        "tasks": len(per_task),
        "retrieval_rmse": round(float(np.mean([v["retrieval_rmse"] for v in per_task.values()])), 4),
        "mean_baseline_rmse": round(float(np.mean([v["mean_baseline_rmse"] for v in per_task.values()])), 4),
        "zero_baseline_rmse": round(float(np.mean([v["zero_baseline_rmse"] for v in per_task.values()])), 4),
    }
    return {"aggregate": agg, "per_task": per_task}


def horizon_profile():
    prof = json.load(open(os.path.join(INTEL, "profile_summary.json")))
    hier = json.load(open(os.path.join(HERE, "r4_hier_mobile_results.json")))
    rows = hier["hierarchy"]
    return {
        "avg_episode_s": prof["avg_dur_s"],
        "chunk_decisions_at_ta30": {
            "min": round(prof["avg_dur_s"]["min"], 1),
            "median": round(prof["avg_dur_s"]["median"], 1),
            "max": round(prof["avg_dur_s"]["max"], 1),
        },
        "budget_180_over_max_avg": round(prof["avg_dur_s"]["budget_ratio_180_over_max_avg"], 2),
        "carry_median_max_s": round(max(r["carry_duration_median_s"] for r in rows), 2),
        "carry_p90_max_s": round(max(r["carry_duration_p90_s"] for r in rows), 2),
        "close_events_per_ep_max": round(max(r["close_events_per_episode_mean"] for r in rows), 2),
        "base_motion_summary": hier["corpus"]["summary"],
    }


def main():
    segs = collect_segments(60)
    out = {
        "meta": {
            "sources": [
                "exp/unibot_states/*.npz (12 tasks, random+contig)",
                "rounds/unibot_r4_intel/profile_summary.json + stats/*.json",
                "exp/r4_hier_mobile_results.json",
            ],
            "note": "Offline replay and synthetic budget projection; not robot evaluation.",
        },
        "trajectory_risk": trajectory_risk(segs),
        "reaction_budget": reaction_budget(),
        "envelope_audit": envelope_audit(segs),
        "memory_history_probe": memory_history_probe(segs),
        "episodic_retrieval_probe": episodic_retrieval_probe(segs),
        "horizon_profile": horizon_profile(),
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
