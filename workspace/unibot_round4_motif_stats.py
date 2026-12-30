#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Round-4 (v1.5) MOTIF self-check: actuator-grounded generalization.

Inputs (all 2026-12-30 local snapshots):
  - unibot_leaderboard_2026-12-30.json      (8 models x 32 tasks)
  - unibot_motor_offset_summary_2026-12-30.json (command-minus-reached audit)
Outputs: /tmp/opencode/round4_motif_stats.out
Pure stdlib.
"""
import json, math, random, statistics as st
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = Path("/tmp/opencode/round4_motif_stats.out")
Z975 = 1.959963984540054
Z80 = 0.8416212335729143


def rank(v):
    order = sorted(range(len(v)), key=lambda i: -v[i])
    r = [0] * len(v)
    for pos, i in enumerate(order):
        r[i] = pos + 1
    return r


def spearman(a, b):
    ra, rb = rank(a), rank(b)
    ma, mb = st.mean(ra), st.mean(rb)
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    den = math.sqrt(sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb))
    return num / den if den else 0.0


def pearson(x, y):
    mx, my = st.mean(x), st.mean(y)
    num = sum((a - mx) * (b - my) for a, b in zip(x, y))
    den = math.sqrt(sum((a - mx) ** 2 for a in x) * sum((b - my) ** 2 for b in y))
    return num / den if den else 0.0


def mde_pp(p, n_per_arm, rho):
    return 100.0 * (Z975 + Z80) * math.sqrt(2.0 * p * (1.0 - p) * (1.0 - rho) / n_per_arm)


def main():
    L = json.loads((HERE / "unibot_leaderboard_2026-12-30.json").read_text(encoding="utf-8"))
    O = json.loads((HERE / "unibot_motor_offset_summary_2026-12-30.json").read_text(encoding="utf-8"))
    tasks, models = L["tasks"], L["models"]
    names = [m["model_name"] for m in models]
    S = [[m["task_metrics"][i]["success_rate"] for i in range(len(tasks))] for m in models]
    lines = []
    lines.append("=== [1] Leaderboard generalization reliability (8 models x 32 tasks) ===")
    def means(idx):
        return [sum(row[i] for i in idx) / len(idx) for row in S]
    def top(idx):
        mm = means(idx)
        return names[max(range(len(names)), key=lambda i: mm[i])], mm
    full = means(range(len(tasks)))
    # leave-one-task-out
    flips = 0
    loto_rhos = []
    for k in range(len(tasks)):
        idx = [i for i in range(len(tasks)) if i != k]
        tname, mm = top(idx)
        flips += (tname != names[0])
        loto_rhos.append(spearman(full, mm))
    lines.append(f"LOTO Top1 flips: {flips}/32; LOTO rank rho mean={st.mean(loto_rhos):.3f} min={min(loto_rhos):.3f}")
    # split-half
    m_odd = means(range(1, len(tasks), 2))
    m_even = means(range(0, len(tasks), 2))
    lines.append(f"odd/even 16-task split: odd_top={names[max(range(8), key=lambda i: m_odd[i])]}, "
                 f"even_top={names[max(range(8), key=lambda i: m_even[i])]}, rank_rho={spearman(m_odd, m_even):.3f}")
    rng = random.Random(20261230)
    same = 0
    rhos = []
    for _ in range(2000):
        perm = list(range(len(tasks)))
        rng.shuffle(perm)
        a = means(perm[:16]); b = means(perm[16:])
        ta = names[max(range(8), key=lambda i: a[i])]
        tb = names[max(range(8), key=lambda i: b[i])]
        same += (ta == tb)
        rhos.append(spearman(a, b))
    rhos.sort()
    lines.append(f"2000 random 16/16 splits: same Top1={same/2000:.3f}; rank rho mean={st.mean(rhos):.3f} "
                 f"p10={rhos[200]:.3f} p90={rhos[1800]:.3f}")
    pair = [spearman(S[i], S[j]) for i in range(8) for j in range(i + 1, 8)]
    lines.append(f"cross-model task-profile rho: mean={st.mean(pair):.3f} min={min(pair):.3f} max={max(pair):.3f}")
    # per-axis pooled MDE if each task contributes 2 runs per axis
    lines.append("")
    lines.append("=== [2] Axis-resolved MDE at official 10 runs/task (2 runs/axis) ===")
    lines.append("Assume pooled over all 32 tasks -> n=64 runs per model per axis; p=0.25 (observed mean 26.8pp):")
    for n in (64, 320):
        vals = [mde_pp(0.25, n, rho) for rho in (0.0, 0.4, 0.7)]
        lines.append(f"n={n:3d}/model: MDE(rho=0/0.4/0.7) = {vals[0]:.1f} / {vals[1]:.1f} / {vals[2]:.1f} pp")
    lines.append("Per-task per-axis n=2 -> raw axis success in {0,0.5,1}; not usable for per-task ranking without pooling/shrinkage.")

    rows = O["tasks"]
    lines.append("")
    lines.append("=== [3] Command-minus-reached offset audit (32 tasks, sampled rows) ===")
    valid = [r for r in rows if r.get("arm_res_l2_rad") is not None]
    lines.append(f"tasks with samples={len(valid)}/32; total rows={sum(r['rows'] for r in rows)}")
    for key, label in [
        ("arm_res_l2_rad", "arm residual L2 (rad)"),
        ("slow_arm_res_l2_rad", "slow-frame arm residual L2 (rad)"),
        ("gripper_res_sum", "gripper residual sum"),
        ("ee_pos_res_mm", "EE pos residual (mm)"),
        ("median_joint_speed_rad_per_frame", "median joint speed (rad/frame)"),
    ]:
        xs = [r[key] for r in valid if r.get(key) is not None]
        ys = [r["success_mean"] for r in valid if r.get(key) is not None]
        lines.append(f"{label:38s}: mean={st.mean(xs):.4f} min={min(xs):.4f} max={max(xs):.4f} r(success)={pearson(xs, ys):+.3f}")
    lines.append("Highest gripper residual tasks (task, residual, mean success):")
    for r in sorted(valid, key=lambda r: -r["gripper_res_sum"])[:6]:
        lines.append(f"  {r['task']:24s} {r['gripper_res_sum']:.3f}  {r['success_mean']:.1f}%")
    lines.append("Lowest gripper residual tasks:")
    for r in sorted(valid, key=lambda r: r["gripper_res_sum"])[:6]:
        lines.append(f"  {r['task']:24s} {r['gripper_res_sum']:.3f}  {r['success_mean']:.1f}%")
    lines.append("")
    lines.append("=== [4] Session / motor-state exposure (claims are bounds, not measured) ===")
    mean_dur = st.mean(m["task_metrics"][i]["avg_duration_sec"] for m in models for i in range(len(tasks)))
    total_h = mean_dur * 32 * 10 / 3600.0
    lines.append(f"320-run task time at all-model mean {mean_dur:.2f}s: {total_h:.2f} h; > 2h pack runtime -> >=2 packs or recharge")
    lines.append("If unlogged drift across a 4h session is 2pp (7% of 29.7pp), it exceeds Top1-Top2=1.2pp.")
    lines.append("Public G1 QDD specs (v1.3 sources): pack 46.8V rated / 39V cutoff -> cutoff voltage is 83.3% of rated;")
    lines.append("ideal PMSM torque-speed envelope scales with bus voltage, so SoC/thermal state is a non-trivial hidden axis.")
    lines.append("No torque/current/BMS in official 43-dim obs or 32-dataset schema; own lowstate has q,dq,tau_est,temp,vol.")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
