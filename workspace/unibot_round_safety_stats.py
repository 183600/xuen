#!/usr/bin/env python3
"""Round-4/v1.5 safety-and-fine-tuning statistics from local 2026-12-30 snapshots."""
import json
import math
import statistics as st
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = Path("/tmp/opencode/round_safety_stats.out")


def load(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def mde_pp(p, n, rho=0.0, alpha=0.05, power=0.80):
    z = 1.959963984540054 if alpha == 0.05 else 1.959963984540054
    zb = 0.8416212335729143 if power == 0.80 else 0.8416212335729143
    se = math.sqrt(2.0 * p * (1.0 - p) / n * (1.0 - rho))
    return (z + zb) * se * 100.0


def upper_zero_events(n, alpha=0.05):
    return 1.0 - alpha ** (1.0 / n)


def main():
    lines = []
    def emit(s=""):
        lines.append(s)

    lb = load("unibot_leaderboard_2026-12-30.json")
    audit = load("unibot_schema_audit_2026-12-30.json")
    pose = load("unibot_pose_sample_summary_2026-12-30.json")
    motor = load("unibot_motor_offset_summary_2026-12-30.json")

    emit("== A. Leaderboard headroom / task heterogeneity ==")
    models = lb["models"]
    tasks = lb["tasks"]
    S = [[tm["success_rate"] for tm in m["task_metrics"]] for m in models]
    flat = [x for row in S for x in row]
    emit(f"cells={len(flat)} mean={st.mean(flat):.2f}% max={max(flat):.2f}% min={min(flat):.2f}%")
    emit(f"cells<20%={sum(x < 20 for x in flat)/len(flat)*100:.1f}% cells<30%={sum(x < 30 for x in flat)/len(flat)*100:.1f}%")
    by_task = {t: [] for t in tasks}
    for m in models:
        for tm in m["task_metrics"]:
            by_task[tm["task"]].append(tm["success_rate"])
    means = {t: st.mean(v) for t, v in by_task.items()}
    spreads = {t: max(v) - min(v) for t, v in by_task.items()}
    emit(f"task mean success range={min(means.values()):.1f}%..{max(means.values()):.1f}%; spread mean={st.mean(spreads.values()):.1f}pp range={min(spreads.values()):.1f}..{max(spreads.values()):.1f}pp")
    ranked = sorted(tasks, key=lambda t: means[t] + spreads[t], reverse=True)
    emit("top priority by mean+spread:")
    for t in ranked[:8]:
        emit(f"  {t}: mean={means[t]:.1f}% spread={spreads[t]:.1f}pp")
    low = sorted(tasks, key=lambda t: means[t])[:8]
    emit("lowest mean tasks:")
    for t in low:
        emit(f"  {t}: mean={means[t]:.1f}% spread={spreads[t]:.1f}pp")

    emit("\n== B. Observation/action schema gap ==")
    emit(f"dataset state dims={audit['dataset_state_dims']}, action dims={audit['dataset_action_dims']}")
    emit(f"deployment state catalog={audit['deployment_obs_state_dims_catalog']}, joint action dims={audit['deployment_action_dims_joint_catalog']}, ee action dims={audit['deployment_action_dims_ee_catalog']}")
    emit(f"deployment image keys={audit['deployment_obs_image_keys']}")
    fields = [f for f in audit["state_fields"]]
    forbidden = [k for k in ["torque", "current", "temperature", "tactile", "force", "velocity", "vlat"] if any(k in f.lower() for f in fields)]
    emit(f"dataset state fields containing torque/current/temperature/tactile/force/velocity={forbidden}")
    emit("notes=" + audit["notes"])
    emit(f"derived duplicates={audit['duplicate_or_derived_state_dims']}")
    emit(f"base-torso transform max={audit['base_torso_transform_check']['max_mm']}mm")

    emit("\n== C. Empirical demo envelope / action-state timing ==")
    agg = pose["aggregate"]
    vq = agg["speed_quantiles"]
    emit(f"EE speed m/s quantiles(5/25/50/75/95)={[round(x,3) for x in vq]} max={agg['speed_max']:.3f}")
    emit(f"static<0.02={agg['static_frac_lt_0.02']*100:.1f}% slow<0.05={agg['slow_frac_lt_0.05']*100:.1f}% fast>0.2={agg['fast_frac_gt_0.2']*100:.1f}%")
    emit(f"gripper quantiles={[round(x,3) for x in agg['gripper_quantiles']]}")
    emit(f"near-wraparound frac={agg['near_pi_channel_frac']*100:.3f}% wrap_jumps={agg['wrap_jumps']}")
    emit(f"pose bins occupied={agg['pose_bins_occupied']} top10={agg['pose_bins_top10_frac']*100:.1f}% effective bins={agg['pose_bins_perplexity']:.1f}")
    emit("action-state lag:")
    for k, v in agg["action_state_lag"].items():
        emit(f"  lag={k}: pose_pos={v['pos_med_mm']:.2f}mm rot={v['rot_med_deg']:.2f}deg joint_L2={v['joint_L2_med']:.4f}rad")
    pt = pose["tasks"]
    for key in ["action_state_pos_mm", "static_frac", "slow_frac", "fast_frac", "median_speed", "median_grip"]:
        vals = [v[key] for v in pt.values() if key in v]
        emit(f"task-level {key}: min={min(vals):.3f} mean={st.mean(vals):.3f} max={max(vals):.3f}")
    mt = motor["tasks"]
    for key in ["arm_res_mae_rad", "arm_res_l2_rad", "arm_res_l2_p95_rad", "ee_pos_res_mm", "gripper_res_sum", "gripper_res_p95", "slow_frame_frac", "median_joint_speed_rad_per_frame"]:
        vals = [v[key] for v in mt if key in v]
        emit(f"motor {key}: min={min(vals):.4f} mean={st.mean(vals):.4f} max={max(vals):.4f}")

    emit("\n== D. Certification sample-size / power ==")
    for n in [10, 20, 30, 60, 100, 320]:
        emit(f"n={n:3d} zero-event one-sided 95% upper bound on event rate={upper_zero_events(n)*100:.2f}%")
    emit("per-task 10 runs/arm MDE (p=0.25):")
    for rho in [0.0, 0.1, 0.4, 0.7]:
        emit(f"  rho={rho}: MDE={mde_pp(0.25, 10, rho):.1f}pp")
    emit("32-task pooled 320 runs/arm MDE (p=0.25):")
    for rho in [0.0, 0.1, 0.4, 0.7]:
        emit(f"  rho={rho}: MDE={mde_pp(0.25, 320, rho):.1f}pp")
    emit("safe-abort success delta = q * (P(fail|trigger) + r_retry - 1); break-even P(fail|trigger)=1-r_retry:")
    for r in [0.0, 0.5, 0.8, 0.95, 1.0]:
        emit(f"  r_retry={r:.2f} -> break-even failure prob={1-r:.2f}")
    emit("example if q=0.05 and trigger precision f=0.8, r=0.6 => delta success = %.2fpp" % (0.05 * (0.8 + 0.6 - 1.0) * 100))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    text = "\n".join(lines)
    OUT.write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
