#!/usr/bin/env python3
"""U43 (round 7) offline probe on cached UniBot G1_Dex1 demonstration rows.

Reads exp/duo_rows_cache/*.json (first 3000 rows/task via datasets-server),
computes LfD-relevant statistics:
  - action -> state temporal lead per arm / gripper
  - pause (quasi-static) frame fraction and run lengths
  - gripper close-event counts, timing, and contact-window speed ratio
  - per-task dominant arm (division of labor)
Writes exp/round43/res_round43.json.  No network needed.
"""
import glob
import json
import os
from collections import OrderedDict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "..", "duo_rows_cache")
TASKS = ["HangCup", "ArrangePlates", "ArrangeTestTubes", "ColorArrangement",
         "ConveyorSorting", "DisconnectEthernet", "FoldTowel", "FruitCollection",
         "OrganizeBookshelf", "PlugCharger", "PlugInEthernet", "PourOutMedicine",
         "SyringeWaterTransfer", "Unlock", "ZipUp"]
LAGS = 6


def load(ds):
    files = sorted(glob.glob(os.path.join(CACHE, f"{ds}_*.json")),
                   key=lambda p: int(p.rsplit("_", 1)[1][:-5]))
    rows = []
    for f in files:
        d = json.load(open(f))
        rows.extend(r["row"] for r in d["rows"])
    eps = OrderedDict()
    for r in rows:
        eps.setdefault(r["episode_index"], []).append(r)
    return eps


def best_lag(a, s):
    d = [np.linalg.norm(a[:len(a) - k] - s[k:], axis=1).mean()
         for k in range(LAGS) if len(a) > k]
    return int(np.argmin(d)), [float(x) for x in d]


def close_open(g, lo_f=0.25, hi_f=0.60):
    gmin, gmax = float(g.min()), float(g.max())
    if gmax - gmin < 0.5:
        return [], []
    lo = gmin + lo_f * (gmax - gmin)
    hi = gmin + hi_f * (gmax - gmin)
    close, open_, st = [], [], "o"
    for i, v in enumerate(g):
        if st == "o" and v < lo:
            st, _ = "c", close.append(i)
        elif st == "c" and v > hi:
            st, _ = "o", open_.append(i)
    return close, open_


def main():
    tasks_out = {}
    lag_hist = np.zeros(LAGS)
    lag_pool = np.zeros(LAGS)
    lag_n = 0
    grip_lag = {"1": 0, "2": 0}
    ee_lag_l = np.zeros(LAGS); ee_lag_r = np.zeros(LAGS)
    all_pause = []
    total_ep = total_frames = 0
    for ds in TASKS:
        eps = load(ds)
        lag_l, lag_r = [], []
        pause_pct, ev_cnt, ratio_v, arm_l, arm_r = [], [], [], [], []
        ee_lag_hist = np.zeros(LAGS)
        close_fracs = []
        for ep in eps.values():
            total_frames += len(ep)
            if len(ep) < 60:
                continue
            al = np.array([r["action.left_arm"] for r in ep])
            sl = np.array([r["observation.state.left_arm"] for r in ep])
            ar = np.array([r["action.right_arm"] for r in ep])
            sr = np.array([r["observation.state.right_arm"] for r in ep])
            kl, dl = best_lag(al, sl)
            kr, _ = best_lag(ar, sr)
            lag_l.append(kl)
            lag_r.append(kr)
            lag_hist[kl] += 1
            for k in range(LAGS):
                lag_pool[k] += dl[k]
            lag_n += 1
            # EE-pose lead per arm
            ae_l = np.array([r["action.left_ee_pose_gripper_base"] for r in ep])
            se_l = np.array([r["observation.state.left_ee_pose_gripper_base"] for r in ep])
            ae_r = np.array([r["action.right_ee_pose_gripper_base"] for r in ep])
            se_r = np.array([r["observation.state.right_ee_pose_gripper_base"] for r in ep])
            eel = best_lag(ae_l, se_l)[0]
            eer = best_lag(ae_r, se_r)[0]
            ee_lag_l[eel] += 1; ee_lag_r[eer] += 1
            # gripper lag (episodes with gripper motion)
            ag = np.array([r["action.left_gripper"] for r in ep])
            sg = np.array([r["observation.state.left_gripper"] for r in ep])
            if np.ptp(sg) >= 0.5:
                dg = [np.abs(ag[:len(ag) - k] - sg[k:]).mean() for k in range(3)]
                kk = int(np.argmin(dg))
                grip_lag[str(kk)] = grip_lag.get(str(kk), 0) + 1
            # EE speed of dominant arm per episode
            PL = np.array([r["observation.state.left_ee_pose_gripper_base"][:3] for r in ep])
            PR = np.array([r["observation.state.right_ee_pose_gripper_base"][:3] for r in ep])
            GL = np.array([r["observation.state.left_gripper"] for r in ep])
            GR = np.array([r["observation.state.right_gripper"] for r in ep])
            vL = np.linalg.norm(np.diff(PL, axis=0), axis=1)
            vR = np.linalg.norm(np.diff(PR, axis=0), axis=1)
            arm_l.append(vL.mean())
            arm_r.append(vR.mean())
            use_r = vR.mean() >= vL.mean()
            v, g = (vR, GR) if use_r else (vL, GL)
            p = v < 0.001  # <30 mm/s at 30 fps
            pause_pct.append(p.mean())
            all_pause.append(p.mean())
            cl, op = close_open(g)
            ev_cnt.append(len(cl))
            for c in cl:
                close_fracs.append(c / max(len(ep) - 1, 1))
            n = len(v)
            mask = np.zeros(n, bool)
            for i, c in enumerate(cl):
                o = op[i] if i < len(op) and op[i] > c else min(n, c + 30)
                mask[max(0, c - 2):min(n, o + 2)] = True
            if mask.sum() > 3 and (~mask).sum() > 3:
                ratio_v.append(v[mask].mean() / max(v[~mask].mean(), 1e-9))
        total_ep += len(eps)
        dom = "R" if np.mean(arm_r) > np.mean(arm_l) * 1.15 else (
            "L" if np.mean(arm_l) > np.mean(arm_r) * 1.15 else "LR")
        tasks_out[ds] = {
            "median_close_frac": float(np.median(close_fracs)) if close_fracs else None,
            "episodes_cached": len(eps),
            "frames_cached": int(sum(len(v) for v in eps.values())),
            "median_best_lag_left": float(np.median(lag_l)),
            "median_best_lag_right": float(np.median(lag_r)),
            "pause_frac": float(np.mean(pause_pct)),
            "close_events_per_ep": float(np.mean(ev_cnt)),
            "contact_free_speed_ratio": (float(np.mean(ratio_v)) if ratio_v else None),
            "dominant_arm": dom,
        }
    out = {
        "scope": {"tasks": len(TASKS), "episodes": total_ep, "frames": total_frames,
                  "note": "first 3000 rows/task from datasets-server (15 of 32 tasks cached)"},
        "action_lead": {
            "arm_lag_hist": lag_hist.tolist(),
            "mean_residual_by_lag": (lag_pool / max(lag_n, 1)).round(4).tolist(),
            "frac_best_lag_3": float(lag_hist[3] / max(lag_n, 1)),
            "frac_best_lag_in_2_3": float((lag_hist[2] + lag_hist[3]) / max(lag_n, 1)),
            "gripper_best_lag_hist": grip_lag,
            "ee_lag_hist_left": ee_lag_l.tolist(),
            "ee_lag_hist_right": ee_lag_r.tolist(),
        },
        "pause": {
            "pooled_pause_frac": float(np.mean(all_pause)),
            "note": "dominant-arm EE speed < 0.001 m/frame (=30mm/s @30fps), ep>=60 frames",
        },
        "per_task": tasks_out,
    }
    with open(os.path.join(HERE, "res_round43.json"), "w") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    print(json.dumps({k: out[k] for k in ("scope", "action_lead", "pause")}, indent=1))


if __name__ == "__main__":
    main()
