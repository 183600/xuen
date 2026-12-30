#!/usr/bin/env python3
"""Round-4 (任务规划 / 深度学习) evidence checks for UniBot v1.5.

Inputs (all in workspace/, retrieved 2026-12-30):
  - unibot_leaderboard_2026-12-30.json
  - unibot_dataset_meta_summary_2026-12-30.json
  - unibot_pose_sample_summary_2026-12-30.json
  - unibot_motor_offset_summary_2026-12-30.json
Outputs to stdout:
  1) task-level horizon/difficulty correlations
  2) verification-gate synthetic mechanism check
"""
import json
import math
import statistics
from pathlib import Path

W = Path(__file__).resolve().parent


def pearson(x, y):
    n = len(x)
    mx, my = sum(x) / n, sum(y) / n
    sx = math.sqrt(sum((a - mx) ** 2 for a in x))
    sy = math.sqrt(sum((b - my) ** 2 for b in y))
    if sx == 0 or sy == 0:
        return float("nan")
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / (sx * sy)


def rank(v):
    idx = sorted(range(len(v)), key=lambda i: v[i])
    r = [0.0] * len(v)
    i = 0
    while i < len(v):
        j = i
        while j + 1 < len(v) and v[idx[j + 1]] == v[idx[i]]:
            j += 1
        avg = (i + j) / 2 + 1
        for k in range(i, j + 1):
            r[idx[k]] = avg
        i = j + 1
    return r


def spearman(x, y):
    return pearson(rank(x), rank(y))


def main():
    lb = json.loads((W / "unibot_leaderboard_2026-12-30.json").read_text())
    tasks = lb["tasks"]
    models = lb["models"]
    meta = json.loads((W / "unibot_dataset_meta_summary_2026-12-30.json").read_text())["tasks"]
    pose = json.loads((W / "unibot_pose_sample_summary_2026-12-30.json").read_text())["tasks"]
    motor = {r["task"]: r for r in json.loads((W / "unibot_motor_offset_summary_2026-12-30.json").read_text())["tasks"]}

    by_task = {t: [] for t in tasks}
    dur_task = {t: [] for t in tasks}
    for m in models:
        for tm in m["task_metrics"]:
            by_task[tm["task"]].append(tm["success_rate"])
            dur_task[tm["task"]].append(tm["avg_duration_sec"])

    rows = []
    for t in tasks:
        mt, pt, mo = meta[t], pose[t], motor[t]
        ep_len_s = mt["total_frames"] / mt["total_episodes"] / mt["fps"]
        rows.append(
            dict(
                task=t,
                mean_succ=statistics.fmean(by_task[t]),
                max_succ=max(by_task[t]),
                std_succ=statistics.pstdev(by_task[t]),
                mean_dur=statistics.fmean(dur_task[t]),
                episodes=mt["total_episodes"],
                ep_len_s=ep_len_s,
                static_frac=pt["static_frac"],
                slow_frac=pt["slow_frac"],
                median_speed=pt["median_speed"],
                act_state_pos_mm=pt["action_state_pos_mm"],
                arm_res_mae=mo["arm_res_mae_rad"],
                arm_res_l2=mo["arm_res_l2_rad"],
                slow_frame_frac=mo["slow_frame_frac"],
                gripper_res=mo["gripper_res_sum"],
                ee_pos_res=mo["ee_pos_res_mm"],
            )
        )

    ys = [r["mean_succ"] for r in rows]
    keys = [
        "ep_len_s",
        "episodes",
        "static_frac",
        "slow_frac",
        "median_speed",
        "act_state_pos_mm",
        "arm_res_mae",
        "arm_res_l2",
        "slow_frame_frac",
        "gripper_res",
        "ee_pos_res",
        "mean_dur",
        "std_succ",
    ]
    print("== 1. Task-level correlations with mean success across 8 models (n=32) ==")
    for k in keys:
        xs = [r[k] for r in rows]
        print(f"{k:20s} Pearson={pearson(xs, ys):+.3f}  Spearman={spearman(xs, ys):+.3f}")

    ep = [r["ep_len_s"] for r in rows]
    print(
        f"\nDemo horizon: min={min(ep):.1f}s max={max(ep):.1f}s "
        f"median={statistics.median(ep):.1f}s; 180s / median = {180/statistics.median(ep):.1f}x"
    )
    print(
        f"Episodes/task: min={min(r['episodes'] for r in rows)} "
        f"max={max(r['episodes'] for r in rows)}; "
        f"total episodes={sum(r['episodes'] for r in rows)}; "
        f"total demos hours={sum(r['episodes']*r['ep_len_s'] for r in rows)/3600:.1f}h"
    )
    print(
        f"Model spread per task (std of 8 success rates): "
        f"median={statistics.median(r['std_succ'] for r in rows):.1f}pp, "
        f"max={max(r['std_succ'] for r in rows):.1f}pp"
    )
    print(
        "Hardest 5 by mean success: "
        + ", ".join(f"{r['task']}({r['mean_succ']:.1f}%)" for r in sorted(rows, key=lambda r: r["mean_succ"])[:5])
    )
    print(
        "Easiest 5 by mean success: "
        + ", ".join(f"{r['task']}({r['mean_succ']:.1f}%)" for r in sorted(rows, key=lambda r: -r["mean_succ"])[:5])
    )

    print("\n== 2. Verification-gate mechanism check (synthetic, illustrative) ==")
    print("Model: K independent subgoals, per-attempt success p, verifier sensitivity se (catch failure),")
    print("specificity sp (confirm success). Unlimited retries on declared failure; missed failure = doomed.")
    print("Advance prob per subgoal = p*sp / (p*sp + (1-p)*(1-se)); task success = advance_prob**K")
    print("Expected attempts/subgoal = 1/(p*sp + (1-p)*se); expected time = K*attempts*t_sub.")
    print()

    for K in (3, 5):
        for p in (0.6, 0.75):
            base = p ** K
            print(f"K={K}, p={p:.2f}, open-loop task success={base:.3f}")
            for se, sp in ((0.7, 0.9), (0.8, 0.95), (0.9, 0.95), (0.95, 0.98), (0.6, 0.95)):
                adv = (p * sp) / (p * sp + (1 - p) * (1 - se))
                succ = adv ** K
                att = 1 / (p * sp + (1 - p) * se)
                t_est = K * att * 10.0  # assume 10s/subgoal
                print(
                    f"  se={se:.2f} sp={sp:.2f}: task_success={succ:.3f} "
                    f"({'%+.1fpp' % ((succ - base) * 100)}) attempts/sub={att:.2f} "
                    f"time@10s/sub={t_est:.1f}s"
                )
            print()

    print("== 3. Naive time-as-progress failure check ==")
    print("If a critic is trained only on successful demos with label=t/T, a stalled rollout at fraction f")
    print("still receives progress ~f and cannot distinguish stall from slow progress; false-advance risk")
    print("must be bounded by counterfactual/negative data and asymmetric thresholds (see A.20/A.21).")


if __name__ == "__main__":
    main()
