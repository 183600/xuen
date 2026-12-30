#!/usr/bin/env python3
"""Round 4 (memory / proprioception) sanity statistics for UniBot.

Inputs (all retrieved 2026-12-30, workspace copies):
  workspace/unibot_leaderboard_2026-12-30.json
  workspace/unibot_dataset_meta_summary_2026-12-30.json
  workspace/unibot_motor_offset_summary_2026-12-30.json
  workspace/unibot_pose_sample_summary_2026-12-30.json

Outputs descriptive statistics only; no claim of causal effect.
"""
import json
import math
import statistics
from pathlib import Path

WS = Path("/home/runner/work/xuen/xuen/workspace")


def q(xs, p):
    xs = sorted(xs)
    if not xs:
        return float("nan")
    if len(xs) == 1:
        return xs[0]
    k = (len(xs) - 1) * p
    lo, hi = math.floor(k), math.ceil(k)
    if lo == hi:
        return xs[lo]
    return xs[lo] * (hi - k) + xs[hi] * (k - lo)


def mde(p, n, rho, alpha=0.05, power=0.80):
    """Normal-approx paired two-proportion MDE (pp), n episodes per arm."""
    z_a = 1.959963984540054
    z_b = 0.8416212335729143
    se = math.sqrt(max(0.0, 2.0 * p * (1.0 - p) * (1.0 - rho) / n))
    return (z_a + z_b) * se * 100.0


def required_n(p, delta_pp, rho, alpha=0.05, power=0.80):
    z_a = 1.959963984540054
    z_b = 0.8416212335729143
    d = delta_pp / 100.0
    var = 2.0 * p * (1.0 - p) * (1.0 - rho)
    return math.ceil(((z_a + z_b) ** 2) * var / (d ** 2))


def main():
    lb = json.loads((WS / "unibot_leaderboard_2026-12-30.json").read_text())
    meta = json.loads((WS / "unibot_dataset_meta_summary_2026-12-30.json").read_text())["tasks"]
    motor = {r["task"]: r for r in json.loads((WS / "unibot_motor_offset_summary_2026-12-30.json").read_text())["tasks"]}
    pose = json.loads((WS / "unibot_pose_sample_summary_2026-12-30.json").read_text())["tasks"]

    # 1) Official leaderboard durations / rollout horizon
    cells = []
    for m in lb["models"]:
        for t in m["task_metrics"]:
            cells.append(t)
    durs = [c["avg_duration_sec"] for c in cells]
    succ = [c["success_rate"] for c in cells]
    print("== leaderboard cells ==")
    print(f"n_cells={len(cells)} models={len(lb['models'])} tasks={len(lb['tasks'])}")
    print(f"duration_s mean={statistics.mean(durs):.2f} p50={q(durs,.5):.2f} "
          f"p90={q(durs,.9):.2f} min={min(durs):.2f} max={max(durs):.2f}")
    print(f"ticks@30Hz p50={q(durs,.5)*30:.0f} p90={q(durs,.9)*30:.0f} max={max(durs)*30:.0f}; "
          f"180s cap={180*30} ticks")
    # Pearson correlation duration vs success
    mx, my = statistics.mean(durs), statistics.mean(succ)
    num = sum((x - mx) * (y - my) for x, y in zip(durs, succ))
    den = math.sqrt(sum((x - mx) ** 2 for x in durs) * sum((y - my) ** 2 for y in succ))
    print(f"pearson(duration, success)={num/den if den else float('nan'):.4f}")
    print("frame-stack coverage at 30fps:")
    for k in (4, 8, 16, 64):
        span = (k - 1) / 30.0
        print(f"  {k:2d} frames span={span:.3f}s; p50 rollout/span={q(durs,.5)/span:.1f}x "
              f"p90 rollout/span={q(durs,.9)/span:.1f}x")
    print("replan calls at 30Hz if action_chunk_size=8/16:")
    for k in (8, 16):
        call_s = k / 30.0
        print(f"  chunk={k:2d} ({call_s:.3f}s) p50 calls={q(durs,.5)/call_s:.1f} p90={q(durs,.9)/call_s:.1f}")

    # 2) Dataset scale / episode length
    eps = [v["total_episodes"] for v in meta.values()]
    frames = [v["total_frames"] for v in meta.values()]
    ep_len_frames = [v["total_frames"] / v["total_episodes"] for v in meta.values()]
    ep_len_s = [x / 30.0 for x in ep_len_frames]
    print("\n== dataset metadata summary ==")
    print(f"tasks={len(meta)} episodes={sum(eps)} frames={sum(frames)} "
          f"hours@30fps={sum(frames)/30/3600:.2f}")
    print(f"episodes/task median={q(eps,.5):.0f} min={min(eps)} max={max(eps)}")
    print(f"episode_len_s p10={q(ep_len_s,.1):.2f} p50={q(ep_len_s,.5):.2f} "
          f"p90={q(ep_len_s,.9):.2f} max={max(ep_len_s):.2f}")
    print(f"episode_len_frames p50={q(ep_len_frames,.5):.1f}; "
          f"ratio rollout_p50/dataset_ep_p50={q(durs,.5)/q(ep_len_s,.5):.2f}x")

    # 3) Action-state residual baseline from sampled rows
    print("\n== sampled action-state residual baselines (MAD-like priors only) ==")
    for key in ("arm_res_mae_rad", "arm_res_l2_rad", "ee_pos_res_mm",
                "gripper_res_sum", "slow_frame_frac", "median_joint_speed_rad_per_frame"):
        vals = [r[key] for r in motor.values() if key in r]
        if vals:
            print(f"{key:34s} p50={q(vals,.5):.4f} p10={q(vals,.1):.4f} "
                  f"p90={q(vals,.9):.4f} min={min(vals):.4f} max={max(vals):.4f}")
    for key in ("action_state_pos_mm", "action_state_rot_deg", "wrap_jumps", "static_frac", "slow_frac", "fast_frac"):
        vals = [r[key] for r in pose.values() if key in r]
        if vals:
            print(f"pose.{key:27s} p50={q(vals,.5):.4f} p10={q(vals,.1):.4f} "
                  f"p90={q(vals,.9):.4f} min={min(vals):.4f} max={max(vals):.4f}")
    print("tasks with wrap_jumps>0:", sum(1 for r in pose.values() if r.get("wrap_jumps", 0) > 0))

    # 4) Paired MDE / power for slices
    print("\n== paired MDE (pp), alpha=.05 power=.80 ==")
    nums = (10, 30, 50, 100, 320)
    print("p     n   rho=0  rho=.4 rho=.7")
    for p in (0.265, 0.30):
        for n in nums:
            print(f"{p:.3f} {n:4d} " + " ".join(f"{mde(p,n,r):6.2f}" for r in (0.0, 0.4, 0.7)))
    print("\nrequired n per arm for delta=5pp / 10pp:")
    for p in (0.265, 0.30):
        for rho in (0.0, 0.4, 0.7):
            print(f"p={p:.3f} rho={rho:.1f}: 5pp n={required_n(p,5,rho)}  10pp n={required_n(p,10,rho)}")
    print("\nA single-task test channel (10 episodes/arm) can only detect ~>40pp paired "
          "at rho=.4; use 3-task x multi-run or event-level metrics for early go/no-go.")


if __name__ == "__main__":
    main()
