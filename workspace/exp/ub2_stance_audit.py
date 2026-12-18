#!/usr/bin/env python3
"""UB2 preliminary audit: how static/narrow is the bipedal stance in official UniBot-V1 states?

Source: cached official HF datasets-server rows in exp/unibot_states/*.npz
(12 G1_Dex1_* tasks; 1,000 shuffled + 800 contiguous rows/task; fetched 2026-11-04).
Only observation.state.lower_body [15] and arm states are used. No labels.
"""
from __future__ import annotations
import glob, json, os
from pathlib import Path
import numpy as np

EXP = Path("/home/runner/work/xuen/xuen/workspace/exp")
DAT = EXP / "unibot_states"
OUT = EXP / "ub2_stance_audit_results.json"


def pca_effdim(x: np.ndarray) -> tuple[float, list[float]]:
    x = x - x.mean(0)
    ev = np.linalg.eigvalsh(np.cov(x, rowvar=False))
    ev = np.maximum(ev[::-1], 0.0)
    eff = float(ev.sum() ** 2 / (np.sum(ev ** 2) + 1e-30))
    cum = (np.cumsum(ev) / (ev.sum() + 1e-30)).tolist()
    return eff, cum


def main() -> None:
    files = sorted(DAT.glob("*.npz"))
    per_task, all_lb, task_ids = {}, [], []
    ep_mean_std, ep_within_std, ep_lb_range, ep_arm_range = [], [], [], []
    ratio_by_task = []

    for f in files:
        task = f.stem
        z = np.load(f, allow_pickle=True)
        r, c = z["random"].item(), z["contig"].item()
        lb_r = r["observation.state.lower_body"]
        lb_c = c["observation.state.lower_body"]
        lb = np.concatenate([lb_r, lb_c], 0)
        all_lb.append(lb)
        task_ids += [task] * len(lb)

        eff, cum = pca_effdim(lb)

        fi = c["frame_index"]
        ok = fi[1:] == fi[:-1] + 1
        dlb = np.linalg.norm(np.diff(lb_c, axis=0), axis=1)[ok]
        arm = np.concatenate(
            [c["observation.state.left_arm"], c["observation.state.right_arm"]], 1
        )
        darm = np.linalg.norm(np.diff(arm, axis=0), axis=1)[ok]
        med_lb = float(np.median(dlb))
        med_arm = float(np.median(darm))
        ratio = med_lb / (med_arm + 1e-12)
        ratio_by_task.append(ratio)

        # episode-level pose means / within-episode spread on shuffled rows
        ei = r["episode_index"]
        for e in np.unique(ei):
            m = ei == e
            if m.sum() >= 5:
                ep_mean_std.append(lb_r[m].mean(0))
                ep_within_std.append(lb_r[m].std(0))
            if m.sum() >= 20:
                a = np.concatenate(
                    [r["observation.state.left_arm"][m], r["observation.state.right_arm"][m]], 1
                )
                ep_lb_range.append(float(np.mean(np.ptp(lb_r[m], axis=0))))
                ep_arm_range.append(float(np.mean(np.ptp(a, axis=0))))

        per_task[task] = {
            "n_rows": int(len(lb)),
            "contig_frames": int(len(fi)),
            "pca_eff_dim_lower_body": round(eff, 3),
            "pca_cum_var_top3": round(cum[2], 3),
            "median_lb_speed_rad_per_frame": med_lb,
            "median_arm_speed_rad_per_frame": med_arm,
            "lb_over_arm_speed_ratio": round(ratio, 4),
        }

    LB = np.concatenate(all_lb, 0)
    task_ids = np.asarray(task_ids)
    eff_global, cum_global = pca_effdim(LB)

    # task-label explained variance (R^2), per dimension averaged and multivariate trace
    grand = LB.mean(0)
    ss_tot = ((LB - grand) ** 2).sum(0)
    ss_bet = np.zeros(LB.shape[1])
    for t in np.unique(task_ids):
        m = task_ids == t
        ss_bet += m.sum() * (LB[m].mean(0) - grand) ** 2
    task_r2 = ss_bet / ss_tot

    ep_mean_std = np.stack(ep_mean_std)
    ep_within_std = np.stack(ep_within_std)
    ep_ratio = ep_mean_std.std(0) / (ep_within_std.mean(0) + 1e-12)

    out = {
        "source": "exp/unibot_states/*.npz (official unitreerobotics/G1_Dex1_* rows, HF datasets-server, fetched 2026-11-04)",
        "protocol": "12 tasks x (1,000 shuffled + 800 contiguous frames); observations only",
        "aggregate": {
            "n_tasks": len(files),
            "n_frames": int(len(LB)),
            "pca_eff_dim_range": [
                round(min(v["pca_eff_dim_lower_body"] for v in per_task.values()), 3),
                round(max(v["pca_eff_dim_lower_body"] for v in per_task.values()), 3),
            ],
            "pca_eff_dim_median": round(
                float(np.median([v["pca_eff_dim_lower_body"] for v in per_task.values()])), 3
            ),
            "global_standardized_pca_eff_dim": round(eff_global, 3),
            "global_cum_var_top3_top5": [round(cum_global[2], 3), round(cum_global[4], 3)],
            "median_lb_over_arm_speed_ratio_range": [
                round(min(ratio_by_task), 4),
                round(max(ratio_by_task), 4),
            ],
            "median_lb_over_arm_speed_ratio_median": round(float(np.median(ratio_by_task)), 4),
            "mean_episode_lb_range_rad": round(float(np.mean(ep_lb_range)), 5),
            "mean_episode_arm_range_rad": round(float(np.mean(ep_arm_range)), 3),
            "episode_lb_over_arm_range_ratio": round(
                float(np.mean(ep_lb_range)) / float(np.mean(ep_arm_range)), 4
            ),
            "task_label_r2_mean": round(float(task_r2.mean()), 3),
            "task_label_r2_trace": round(float(ss_bet.sum() / ss_tot.sum()), 3),
            "episode_mean_over_within_std_median": round(float(np.median(ep_ratio)), 2),
            "n_episodes_for_pose_stats": int(len(ep_mean_std)),
        },
        "per_task": per_task,
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2))
    print(json.dumps(out["aggregate"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
