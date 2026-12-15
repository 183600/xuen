#!/usr/bin/env python3
"""U37 ImpMap probe: residual dynamics for virtual impedance shell on cached G1_Dex1 slices."""
import glob
import json
import os

import numpy as np

STATES = os.path.join(os.path.dirname(__file__), "unibot_states")
OUT = os.path.join(os.path.dirname(__file__), "u37_impmap_probe_results.json")


def transitions(g, thr=0.5):
    return np.where(np.abs(np.diff(g)) > thr)[0]


def hit_rate(signal, events, half=3):
    if len(events) == 0 or len(signal) == 0 or np.std(signal) < 1e-12:
        return None
    thr = np.percentile(signal, 95)
    return float(np.mean([
        signal[max(0, i - half):min(len(signal), i + half + 1)].max() >= thr
        for i in events
    ]))


def analyze(d):
    a = d["action.left_ee_pose_gripper_base"].astype(float)[:, :3]
    s = d["observation.state.left_ee_pose_gripper_base"].astype(float)[:, :3]
    e = s - a
    en = np.linalg.norm(e, axis=1)
    de = np.linalg.norm(np.diff(e, axis=0, prepend=e[:1]), axis=1)
    da = np.diff(a, axis=0, prepend=a[:1])
    speed = np.linalg.norm(da, axis=1)
    corr_speed = float(np.corrcoef(en, speed)[0, 1]) if np.std(en) > 1e-12 and np.std(speed) > 1e-12 else 0.0
    centered = en - en.mean()
    ac1 = float(np.dot(centered[:-1], centered[1:]) / max(np.dot(centered, centered), 1e-12))
    beta = 0.1
    em = np.zeros(3)
    hp = np.zeros_like(en)
    for t in range(len(en)):
        em = (1 - beta) * em + beta * e[t]
        hp[t] = np.linalg.norm(e[t] - em)
    ev = transitions(d["action.left_gripper"].astype(float).ravel())
    return {
        "frames": int(len(a)),
        "raw_resid_median_mm": round(float(np.median(en)) * 1000, 2),
        "raw_resid_p95_mm": round(float(np.percentile(en, 95)) * 1000, 2),
        "speed_corr": round(corr_speed, 3),
        "resid_ac1": round(ac1, 3),
        "gripper_events": int(len(ev)),
        "hit_raw": hit_rate(en, ev),
        "hit_diff": hit_rate(de, ev),
        "hit_hp": hit_rate(hp, ev),
    }


def main():
    rows = {}
    for path in sorted(glob.glob(os.path.join(STATES, "*.npz"))):
        name = os.path.basename(path).replace("G1_Dex1_", "").replace(".npz", "")
        z = np.load(path, allow_pickle=True)
        rows[name] = {split: analyze(z[split].item()) for split in ("contig", "random")}
    flat = [r for row in rows.values() for r in row.values()]
    summary = {
        "n_windows": len(flat),
        "raw_resid_median_mm_mean": round(float(np.mean([r["raw_resid_median_mm"] for r in flat])), 2),
        "raw_resid_p95_mm_mean": round(float(np.mean([r["raw_resid_p95_mm"] for r in flat])), 2),
        "speed_corr_mean": round(float(np.mean([r["speed_corr"] for r in flat])), 3),
        "resid_ac1_mean": round(float(np.mean([r["resid_ac1"] for r in flat])), 3),
        "hit_raw_mean": round(float(np.nanmean([r["hit_raw"] for r in flat if r["hit_raw"] is not None])), 3),
        "hit_diff_mean": round(float(np.nanmean([r["hit_diff"] for r in flat if r["hit_diff"] is not None])), 3),
        "hit_hp_mean": round(float(np.nanmean([r["hit_hp"] for r in flat if r["hit_hp"] is not None])), 3),
        "n_windows_with_gripper_events": sum(1 for r in flat if r["gripper_events"] > 0),
    }
    out = {
        "provenance": {
            "input": "workspace/exp/unibot_states/*.npz",
            "note": "cached 800/1000-frame G1_Dex1 teleop slices; left EE position only; no failure labels; descriptive feasibility probe only",
            "fps_assumed": 30,
        },
        "summary": summary,
        "tasks": rows,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
