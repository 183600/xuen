#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Round-4 (v1.5) self-check for POSE-MIX / EPAL.

Inputs (all retrieved 2026-12-30, pure stdlib):
  - unibot_leaderboard_2026-12-30.json         (8 models x 32 tasks)
  - unibot_dataset_meta_summary_2026-12-30.json (32 HF dataset info/stats)
  - unibot_pose_sample_summary_2026-12-30.json  (3x100 frame windows/task)

Outputs:
  1) task/frame/episode mixture audit (natural vs test-uniform prior)
  2) end-effector pose metadata audit (rpy wrap, base/torso frame gap,
     camera/torso motion, action-state semantics, sampled phase/pose occupancy)
  3) leaderboard correlations and grouped spread analysis
  4) mixture utility / data-utilization exchange-rate and MDE tables
  5) pose-reprojection sensitivity for twin filtering
"""
import json
import math
import statistics as st
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEADERBOARD = HERE / "unibot_leaderboard_2026-12-30.json"
META = HERE / "unibot_dataset_meta_summary_2026-12-30.json"
SAMPLES = HERE / "unibot_pose_sample_summary_2026-12-30.json"
OUT_TXT = Path("/tmp/opencode/round4_pose_mix_stats.out")
OUT_JSON = Path("/tmp/opencode/round4_pose_mix_stats.json")

Z_975 = 1.959963984540054
Z_80 = 0.8416212335729143

POSE_KEYS = [
    ("obs_left_base", "observation.state.left_ee_pose_gripper_base"),
    ("obs_right_base", "observation.state.right_ee_pose_gripper_base"),
    ("obs_left_torso", "observation.state.left_ee_pose_gripper_torso"),
    ("obs_right_torso", "observation.state.right_ee_pose_gripper_torso"),
    ("act_left_base", "action.left_ee_pose_gripper_base"),
    ("act_right_base", "action.right_ee_pose_gripper_base"),
    ("act_left_torso", "action.left_ee_pose_gripper_torso"),
    ("act_right_torso", "action.right_ee_pose_gripper_torso"),
]


def wrap_pi(a):
    while a > math.pi:
        a -= 2.0 * math.pi
    while a < -math.pi:
        a += 2.0 * math.pi
    return a


def corr_ci(r, n):
    if abs(r) >= 0.9999:
        return r, r
    z = 0.5 * math.log((1 + r) / (1 - r))
    se = 1.0 / math.sqrt(max(1, n - 3))
    return math.tanh(z - Z_975 * se), math.tanh(z + Z_975 * se)


def pearson(a, b):
    ma, mb = st.mean(a), st.mean(b)
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    den = math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))
    return num / den if den else 0.0


def spearman(a, b):
    def rank(x):
        order = sorted(range(len(x)), key=lambda i: (x[i], i))
        r = [0.0] * len(x)
        for j, i in enumerate(order):
            r[i] = j + 1
        return r
    return pearson(rank(a), rank(b))


def mde_pp(p, n, rho):
    return 100.0 * (Z_975 + Z_80) * math.sqrt(2.0 * p * (1.0 - p) * (1.0 - rho) / n)


def required_n(p, delta, rho):
    return math.ceil(2.0 * p * (1.0 - p) * (1.0 - rho) * ((Z_975 + Z_80) / delta) ** 2)


def main():
    lb = json.loads(LEADERBOARD.read_text(encoding="utf-8"))
    meta = json.loads(META.read_text(encoding="utf-8"))["tasks"]
    samples = json.loads(SAMPLES.read_text(encoding="utf-8"))
    tasks = lb["tasks"]
    models = lb["models"]
    n_tasks = len(tasks)
    out = []
    data = {}

    def emit(s=""):
        out.append(s)
        print(s)

    emit("=" * 86)
    emit("UNIBOT ROUND-4 (v1.5) POSE-MIX / EPAL SELF-CHECK")
    emit("data retrieved 2026-12-30: leaderboard 8x32; HF 32 dataset meta; 32x300 sampled frames")
    emit("=" * 86)

    # ---------- build task rows ----------
    rows = []
    for ti, task in enumerate(tasks):
        m = meta[task]
        stats = m["stats"]
        frames = m["total_frames"]
        eps = m["total_episodes"]
        dur = frames / eps / m["fps"]
        succ = [mod["task_metrics"][ti]["success_rate"] for mod in models]
        lead_dur = st.mean(mod["task_metrics"][ti]["avg_duration_sec"] for mod in models)
        # rpy wrap count: orientation channels with range > pi
        wrap_entries = []
        for label, key in POSE_KEYS:
            d = stats.get(key)
            if not d:
                continue
            for j in range(3, 6):
                rng = d["max"][j] - d["min"][j]
                if rng > math.pi:
                    wrap_entries.append((label, "rpy"[j - 3], rng))
        # base-torso mean frame gap (left/right)
        gaps = []
        for side in ("left", "right"):
            b = stats[f"observation.state.{side}_ee_pose_gripper_base"]
            t = stats[f"observation.state.{side}_ee_pose_gripper_torso"]
            pos_mm = math.dist(b["mean"][:3], t["mean"][:3]) * 1000.0
            rot_deg = math.degrees(math.sqrt(sum(
                wrap_pi(b["mean"][j] - t["mean"][j]) ** 2 for j in range(3, 6)
            )))
            gaps.append((pos_mm, rot_deg))
        d435 = stats["observation.state.state_d435"]
        torso = stats["observation.state.state_torso"]
        act_std_ratio = []
        for side in ("left", "right"):
            a = stats[f"action.{side}_ee_pose_gripper_base"]
            o = stats[f"observation.state.{side}_ee_pose_gripper_base"]
            act_std_ratio.append(st.mean(
                a["std"][i] / o["std"][i] if o["std"][i] > 1e-12 else 1.0
                for i in range(6)
            ))
        ss = samples["tasks"].get(task, {})
        rows.append({
            "task": task,
            "frames": frames,
            "episodes": eps,
            "avg_episode_s": dur,
            "leaderboard_avg_s": lead_dur,
            "mean_success": st.mean(succ),
            "model_sd": st.pstdev(succ),
            "best_success": max(succ),
            "wrap_entries": wrap_entries,
            "gap_pos_mm": max(g[0] for g in gaps),
            "gap_rot_deg": max(g[1] for g in gaps),
            "d435_pos_mm": max(d435["max"][i] - d435["min"][i] for i in range(3)) * 1000.0,
            "d435_rot_deg": math.degrees(max(d435["max"][i] - d435["min"][i] for i in range(3, 6))),
            "torso_rot_deg": math.degrees(max(torso["max"][i] - torso["min"][i] for i in range(3, 6))),
            "act_state_std_ratio": st.mean(act_std_ratio),
            "sample": ss,
        })

    # ---------- 1. mixture audit ----------
    total_frames = sum(r["frames"] for r in rows)
    total_eps = sum(r["episodes"] for r in rows)
    total_hours = total_frames / 30.0 / 3600.0
    q = 1.0 / n_tasks
    emit("\n[1] DATASET MIXTURE AUDIT (natural frame-uniform loader vs uniform-task test)")
    emit(f"total frames={total_frames:,} | episodes={total_eps:,} | avg episode={total_frames/total_eps/30:.2f}s | single-view hours={total_hours:.1f}h")
    ratios = []
    for r in rows:
        r["frame_share"] = r["frames"] / total_frames
        r["ep_share"] = r["episodes"] / total_eps
        r["frame_ratio_to_uniform"] = r["frame_share"] / q
        r["ep_ratio_to_uniform"] = r["ep_share"] / q
        ratios.append(r["frame_ratio_to_uniform"])
    for name, vals in (("frame", [r["frames"] for r in rows]), ("episode", [r["episodes"] for r in rows])):
        tot = sum(vals)
        p = [v / tot for v in vals]
        kl = sum(q * math.log(q / pi) for pi in p)
        ent = -sum(pi * math.log(pi) for pi in p)
        emit(f"  {name:7s} mixture: share ratio min/max={min(p)/q:.2f}x/{max(p)/q:.2f}x; "
             f"KL(q||p)={kl:.4f} nats; perplexity={math.exp(ent):.2f}/{n_tasks}; "
             f"1/Simpson={1/sum(x*x for x in p):.2f}")
    emit("  shrinkage p_eps=(1-eps)*q + eps*p_natural; weight w=q/p_eps:")
    shrink = {}
    for eps in (0.0, 0.25, 0.5, 1.0):
        p = [r["frames"] / total_frames for r in rows]
        mix = [(1.0 - eps) * q + eps * pi for pi in p]
        w = [q / mi for mi in mix]
        shrink[str(eps)] = {"weight_min": min(w), "weight_max": max(w),
                            "max_task_prob_over_uniform": max(mix) / q}
        emit(f"    eps={eps:4.2f}: w_min/max={min(w):.2f}/{max(w):.2f}; "
             f"max task prob={max(mix)/q:.2f}x uniform")
    emit("  top/bottom frame-share tasks:")
    for r in sorted(rows, key=lambda r: r["frame_share"], reverse=True)[:4] + \
             sorted(rows, key=lambda r: r["frame_share"])[:4]:
        emit(f"    {r['task']:26s} frames={r['frames']:7d} share={100*r['frame_share']:5.2f}% "
             f"ratio={r['frame_ratio_to_uniform']:.2f}x ep={r['episodes']:4d} "
             f"dur={r['avg_episode_s']:4.1f}s succ={r['mean_success']:5.2f} sd={r['model_sd']:4.1f}")
    under = [r for r in rows if r["frame_ratio_to_uniform"] < 0.75]
    mid = [r for r in rows if 0.75 <= r["frame_ratio_to_uniform"] <= 1.25]
    over = [r for r in rows if r["frame_ratio_to_uniform"] > 1.25]
    for label, grp in (("under<0.75x", under), ("mid", mid), ("over>1.25x", over)):
        emit(f"  {label:11s} n={len(grp):2d} mean_task_success={st.mean(r['mean_success'] for r in grp):5.2f} "
             f"mean_model_sd={st.mean(r['model_sd'] for r in grp):4.2f}")
    data["mixture"] = {
        "total_frames": total_frames, "total_episodes": total_eps, "total_hours": total_hours,
        "frame_ratio_min": min(ratios), "frame_ratio_max": max(ratios),
        "episode_ratio_min": min(r["ep_ratio_to_uniform"] for r in rows),
        "episode_ratio_max": max(r["ep_ratio_to_uniform"] for r in rows),
        "shrink": shrink,
        "groups": {k: {"n": len(g), "mean_success": st.mean(r["mean_success"] for r in g),
                       "mean_sd": st.mean(r["model_sd"] for r in g)}
                   for k, g in (("under", under), ("mid", mid), ("over", over))},
    }

    # ---------- 2. pose metadata audit ----------
    emit("\n[2] END-EFFECTOR POSE / FRAME AUDIT (official 32 dataset metadata; + sampled frames)")
    wrap_tasks = [r for r in rows if r["wrap_entries"]]
    n_wrap_channels = sum(len(r["wrap_entries"]) for r in rows)
    max_wrap = max((e[2] for r in rows for e in r["wrap_entries"]), default=0.0)
    emit(f"  rpy range > pi: {len(wrap_tasks)}/{n_tasks} tasks; {n_wrap_channels} task-channel entries "
         f"(of {n_tasks*len(POSE_KEYS)*3}); max range={max_wrap:.3f} rad (~2pi={2*math.pi:.3f})")
    top_wrap = sorted(rows, key=lambda r: len(r["wrap_entries"]), reverse=True)[:5]
    for r in top_wrap:
        emit(f"    {r['task']:26s} wrap_entries={len(r['wrap_entries']):2d} max={max(e[2] for e in r['wrap_entries']):.2f} rad")
    emit(f"  base-vs-torso mean EE frame gap: median {st.median(r['gap_pos_mm'] for r in rows):.1f} mm / "
         f"{st.median(r['gap_rot_deg'] for r in rows):.1f} deg; max {max(r['gap_pos_mm'] for r in rows):.1f} mm / "
         f"{max(r['gap_rot_deg'] for r in rows):.1f} deg")
    emit(f"  state_d435 pose range within task: median {st.median(r['d435_pos_mm'] for r in rows):.1f} mm / "
         f"{st.median(r['d435_rot_deg'] for r in rows):.1f} deg; max {max(r['d435_pos_mm'] for r in rows):.1f} mm / "
         f"{max(r['d435_rot_deg'] for r in rows):.1f} deg")
    emit(f"  torso rotation range within task: median {st.median(r['torso_rot_deg'] for r in rows):.1f} deg; "
         f"max {max(r['torso_rot_deg'] for r in rows):.1f} deg")
    emit(f"  action/state EE std ratio: median {st.median(r['act_state_std_ratio'] for r in rows):.3f}; "
         f"range {min(r['act_state_std_ratio'] for r in rows):.3f}-{max(r['act_state_std_ratio'] for r in rows):.3f}")
    valid_all_one = True
    for r in rows:
        v = meta[r["task"]]["stats"]["observation.state.recomputed_ee_valid"]
        if not (v["min"][0] == 1 and v["max"][0] == 1):
            valid_all_one = False
    emit(f"  recomputed_ee_valid stats all 1 across 32 tasks: {valid_all_one}")
    agg = samples["aggregate"]
    emit(f"  sampled frames={agg['frames']} (3x100/task; consecutive pairs={agg['consecutive_pairs']}):")
    emit(f"    EE speed m/s median={agg['speed_median']:.3f} p90={agg['speed_quantiles'][-1]:.3f} max={agg['speed_max']:.2f}; "
         f"frames <0.02m/s={100*agg['static_frac_lt_0.02']:.1f}% <0.05={100*agg['slow_frac_lt_0.05']:.1f}% >0.20={100*agg['fast_frac_gt_0.2']:.1f}%")
    emit(f"    gripper state (0 close..5.5 open) quantiles={[round(x,2) for x in agg['gripper_quantiles']]}")
    emit(f"    EE 5cm pose bins: occupied={agg['pose_bins_occupied']}; top10% bins hold "
         f"{100*agg['pose_bins_top10_frac']:.1f}% frames, top20% {100*agg['pose_bins_top20_frac']:.1f}%; "
         f"perplexity={agg['pose_bins_perplexity']:.1f}; 1/Simpson={agg['pose_bins_inv_simpson']:.1f}")
    emit(f"    near +/-pi orientation channels={100*agg['near_pi_channel_frac']:.2f}%; "
         f"within-window wrap jumps >0.9pi={agg['wrap_jumps']}")
    lag = agg["action_state_lag"]
    emit("    action[t] vs state[t+lag] (left EE base, sampled consecutive frames):")
    emit("      lag(frames) | pos_med_mm | rot_med_deg | joint_L2_med")
    for l in ("0", "1", "2", "3", "4", "5"):
        d = lag[l]
        emit(f"      {l:>10s} | {d['pos_med_mm']:10.2f} | {d['rot_med_deg']:11.2f} | {d['joint_L2_med']:.4f}")
    static_vals = [r["sample"]["static_frac"] for r in rows if r.get("sample")]
    emit(f"    per-task static(<0.02m/s) frac: min={min(static_vals):.3f} median={st.median(static_vals):.3f} max={max(static_vals):.3f}")

    # ---------- 3. correlations ----------
    emit("\n[3] LEADERBOARD CORRELATIONS (n=32 tasks, exploratory; 95% CI = Fisher z)")
    features = [
        ("frames", [r["frames"] for r in rows]),
        ("episodes", [r["episodes"] for r in rows]),
        ("avg_episode_s", [r["avg_episode_s"] for r in rows]),
        ("wrap_entries", [len(r["wrap_entries"]) for r in rows]),
        ("gap_pos_mm", [r["gap_pos_mm"] for r in rows]),
        ("gap_rot_deg", [r["gap_rot_deg"] for r in rows]),
        ("d435_pos_mm", [r["d435_pos_mm"] for r in rows]),
        ("torso_rot_deg", [r["torso_rot_deg"] for r in rows]),
        ("act_state_std_ratio", [r["act_state_std_ratio"] for r in rows]),
        ("static_frac", [r["sample"]["static_frac"] for r in rows]),
        ("fast_frac", [r["sample"]["fast_frac"] for r in rows]),
        ("act_state_pos_mm", [r["sample"]["action_state_pos_mm"] for r in rows]),
    ]
    corr_table = []
    for name, a in features:
        for target, key in (("mean_success", "mean_success"), ("model_sd", "model_sd")):
            b = [r[key] for r in rows]
            r = pearson(a, b)
            lo, hi = corr_ci(r, n_tasks)
            corr_table.append({"feature": name, "target": target, "pearson": r,
                               "ci": [lo, hi], "spearman": spearman(a, b)})
            if target == "mean_success" or abs(r) > 0.3:
                emit(f"  {name:20s} vs {target:12s}: r={r:+.3f} CI[{lo:+.2f},{hi:+.2f}] "
                     f"rho={spearman(a, b):+.3f}")
    emit(f"  leaderboard avg_duration_sec vs dataset episode_s: r={pearson([r['leaderboard_avg_s'] for r in rows],[r['avg_episode_s'] for r in rows]):+.3f}")

    # ---------- 4. mixture utility / MDE ----------
    emit("\n[4] MIXTURE UTILITY / EXCHANGE-RATE AND MDE MATH")
    emit("  effective info N_eff = N_real + eta*N_twin; lambda = twin sample share")
    emit("  lambda | eff_twin_share eta=.125(8:1) | eta=.25 | eta=.50 | eta=1.0")
    util = []
    for lam in (0.0, 0.1, 0.25, 0.5, 0.75):
        vals = []
        for eta in (0.125, 0.25, 0.5, 1.0):
            eff = eta * lam / ((1.0 - lam) + eta * lam)
            vals.append(eff)
        util.append({"lambda": lam, "eff_twin_share": vals})
        emit(f"  {lam:6.2f} | " + " | ".join(f"{100*v:5.1f}%" for v in vals))
    emit("  paired binary MDE (pp), alpha=.05 two-sided, power=.80, p=.25:")
    emit("  n/arm (tasks x runs) | rho=0.0 | rho=0.4 | rho=0.7")
    mde_tbl = []
    for n, label in ((30, "30 (3x10)"), (80, "80 (8x10)"), (160, "160 (16x10)"), (320, "320 (32x10)"), (640, "640 (64x10)")):
        vals = [mde_pp(0.25, n, rho) for rho in (0.0, 0.4, 0.7)]
        mde_tbl.append({"n": n, "mde": vals})
        emit(f"  {label:18s} | {vals[0]:6.1f} | {vals[1]:6.1f} | {vals[2]:6.1f}")
    emit("  required paired n/arm (p=.25) for target delta:")
    req = []
    for delta in (0.03, 0.05, 0.08, 0.10):
        vals = [required_n(0.25, delta, rho) for rho in (0.0, 0.4, 0.7)]
        req.append({"delta": delta, "n": vals})
        emit(f"    delta={100*delta:4.0f}pp | rho=0: {vals[0]:4d} | rho=.4: {vals[1]:4d} | rho=.7: {vals[2]:4d}")

    # ---------- 5. projection sensitivity ----------
    emit("\n[5] POSE-ANCHORED TWIN REPROJECTION SENSITIVITY (illustrative; f=320px ~90deg HFOV)")
    emit("  depth | 5mm | 10mm | 20mm (pixel shift) ; rot err on 10cm gripper: 2deg/5deg/10deg")
    proj = []
    for z in (0.4, 0.6, 0.8):
        px = [320.0 * e / 1000.0 / z for e in (5, 10, 20)]
        rot_mm = [2 * math.pi * 0.10 * (d / 360.0) * 1000 for d in (2, 5, 10)]
        rot_px = [320.0 * (v / 1000.0) / z for v in rot_mm]
        proj.append({"z": z, "trans_px": px, "rot_mm": rot_mm, "rot_px": rot_px})
        emit(f"  z={z:.1f}m | " + " | ".join(f"{v:4.1f}" for v in px) +
             " px | rot mm=" + "/".join(f"{v:.1f}" for v in rot_mm) +
             " px=" + "/".join(f"{v:.1f}" for v in rot_px))

    data.update({"rows": rows, "correlations": corr_table, "utilization": util,
                 "mde": mde_tbl, "required_n": req, "projection": proj,
                 "samples_aggregate": agg})
    OUT_TXT.parent.mkdir(parents=True, exist_ok=True)
    OUT_TXT.write_text("\n".join(out) + "\n", encoding="utf-8")
    OUT_JSON.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nwrote {OUT_TXT} and {OUT_JSON}")


if __name__ == "__main__":
    main()
