#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.5 MATTER×FIELD self-check (stdlib only).

Inputs (all local snapshots dated 2026-12-30):
  - unibot_leaderboard_2026-12-30.json
  - unibot_dataset_meta_summary_2026-12-30.json
  - unibot_pose_sample_summary_2026-12-30.json
  - unibot_motor_offset_summary_2026-12-30.json

The material labels below are a transparent, hand-authored PROXY taxonomy
built from task names and expected object interaction; they are NOT ground
truth measured material properties. Results are descriptive and intended to
prioritise a material-stratified test matrix, not to claim causality.
"""
import json
import math
import random
import statistics as st
from pathlib import Path

WS = Path("/home/runner/work/xuen/xuen/workspace")
OUT = Path("/tmp/opencode/matter_field_stats.out")
Z975 = 1.959963984540054
Z80 = 0.8416212335729143

# Task -> material/interaction hazard tags (proxy; multi-label allowed).
# axes: transparent, specular, deformable, fragile, slip, insertion
TAGS = {
    "Hang the Cup":                 ["slip", "insertion"],
    "Fruit Basket Collection":      ["deformable", "fragile"],
    "Pack the Doll":                ["deformable"],
    "Fruit Sorting":                ["deformable", "fragile"],
    "Disconnect Ethernet":          ["slip", "insertion"],
    "Color Arrangement":            [],
    "Place Photo Frames":           ["transparent", "specular", "fragile", "insertion"],
    "Organize Bookshelf":           ["deformable"],
    "Toolbox Storage":              ["specular", "slip", "insertion"],
    "Plug Charger":                 ["specular", "slip", "insertion"],
    "Pick Out Battery":             ["specular", "slip"],
    "Unlock":                       ["specular", "slip", "insertion"],
    "Arrange Test Tubes":           ["transparent", "fragile", "slip", "insertion"],
    "Open Pill Bottle":             ["slip", "insertion"],
    "Organize Tools":               ["specular", "slip"],
    "Fold Towel":                   ["deformable"],
    "Organize Stationery":          ["deformable", "insertion"],
    "Pack Bag":                     ["deformable", "insertion"],
    "Zip Up":                       ["deformable", "slip", "insertion"],
    "Paper Cup Stacking":           ["deformable", "slip"],
    "Clear Plates":                 ["transparent", "specular", "fragile", "slip"],
    "Spell robot":                  ["insertion"],
    "Store Racket":                 ["slip", "insertion"],
    "Conveyor Food Sorting":        ["deformable", "fragile"],
    "Stack Cups":                   ["slip"],
    "Plug In Ethernet":             ["slip", "insertion"],
    "Stack Bowls":                  ["specular", "fragile", "slip"],
    "Store Earphones":              ["specular", "slip", "insertion"],
    "Pack Phone":                   ["transparent", "specular", "slip", "insertion"],
    "Remove Pinned Note":           ["deformable", "insertion"],
    "Organize Pencil Case":         ["deformable", "insertion"],
    "Syringe Water Transfer":       ["transparent", "fragile", "slip", "insertion"],
}
AXES = ["transparent", "specular", "deformable", "fragile", "slip", "insertion"]


def mean(xs):
    return sum(xs) / len(xs) if xs else float("nan")


def bootstrap_diff(a, b, rng, n_boot=5000):
    """Difference in means (a - b) with task-level bootstrap CI."""
    diffs = []
    for _ in range(n_boot):
        aa = [rng.choice(a) for _ in a]
        bb = [rng.choice(b) for _ in b]
        diffs.append(mean(aa) - mean(bb))
    diffs.sort()
    lo = diffs[int(0.025 * (len(diffs) - 1))]
    hi = diffs[int(0.975 * (len(diffs) - 1))]
    return mean(a) - mean(b), lo, hi


def pearson(x, y):
    mx, my = mean(x), mean(y)
    num = sum((a - mx) * (b - my) for a, b in zip(x, y))
    den = math.sqrt(sum((a - mx) ** 2 for a in x) * sum((b - my) ** 2 for b in y))
    return num / den if den else float("nan")


def paired_mde_pp(p, n_per_arm, rho):
    return 100.0 * (Z975 + Z80) * math.sqrt(2.0 * p * (1.0 - p) * (1.0 - rho) / n_per_arm)


def main():
    lines = []
    def P(s=""):
        lines.append(s)
        print(s)

    L = json.loads((WS / "unibot_leaderboard_2026-12-30.json").read_text(encoding="utf-8"))
    D = json.loads((WS / "unibot_dataset_meta_summary_2026-12-30.json").read_text(encoding="utf-8"))
    P0 = json.loads((WS / "unibot_pose_sample_summary_2026-12-30.json").read_text(encoding="utf-8"))
    M = json.loads((WS / "unibot_motor_offset_summary_2026-12-30.json").read_text(encoding="utf-8"))
    tasks = L["tasks"]
    models = L["models"]
    names = [m["model_name"] for m in models]
    # task -> mean success across models; model -> task vector
    S = [[m["task_metrics"][i]["success_rate"] for i in range(len(tasks))] for m in models]
    avg_success = {t: mean([S[mi][ti] for mi in range(len(models))])
                   for ti, t in enumerate(tasks)}
    model_spread = {t: max(S[mi][ti] for mi in range(len(models))) -
                       min(S[mi][ti] for mi in range(len(models)))
                    for ti, t in enumerate(tasks)}

    P("=== [1] Material proxy labels across 32 tasks ===")
    P(f"tasks indexed: {len(tasks)}; models: {len(models)}")
    for ax in AXES:
        tagged = [t for t in tasks if ax in TAGS.get(t, [])]
        P(f"{ax:12s} n={len(tagged):2d}: {', '.join(tagged)}")
    P("")
    P("Tasks with no proxy tag: " + ", ".join(t for t in tasks if not TAGS.get(t, [])))

    P("\n=== [2] Task-level success by material proxy axis (descriptive) ===")
    P("Mean over 8 models of per-task success_rate. Bootstrap CI is over 32 task units,")
    P("so it reflects task sampling, NOT run-level uncertainty; labels are hand-authored proxies.")
    rng = random.Random(20261230)
    for ax in AXES:
        inside = [avg_success[t] for t in tasks if ax in TAGS.get(t, [])]
        outside = [avg_success[t] for t in tasks if ax not in TAGS.get(t, [])]
        if not inside or not outside:
            continue
        d, lo, hi = bootstrap_diff(inside, outside, rng)
        P(f"{ax:12s} n_in={len(inside):2d} mean_in={mean(inside):5.2f}% "
          f"mean_out={mean(outside):5.2f}% diff={d:+6.2f}pp "
          f"95%CI[{lo:+6.2f},{hi:+6.2f}]")
    # composite hazard count
    comp = {t: len(TAGS.get(t, [])) for t in tasks}
    xs = [comp[t] for t in tasks]
    ys = [avg_success[t] for t in tasks]
    P(f"\nComposite hazard-count vs task mean success: Pearson r={pearson(xs, ys):+.3f} "
      f"(n=32 task-level; descriptive only)")
    P("Lowest 8 tasks by mean success (task | success | tags):")
    for t in sorted(tasks, key=lambda x: avg_success[x])[:8]:
        P(f"  {t:25s} {avg_success[t]:5.2f}%  {','.join(TAGS.get(t, [])) or '-'}")
    P("Highest 8 tasks by mean success (task | success | tags):")
    for t in sorted(tasks, key=lambda x: -avg_success[x])[:8]:
        P(f"  {t:25s} {avg_success[t]:5.2f}%  {','.join(TAGS.get(t, [])) or '-'}")

    P("\n=== [3] Material proxy vs dataset dynamics proxies ===")
    dyn = []
    pose = P0["tasks"]
    motor = {r["task"]: r for r in M["tasks"]}
    meta = D["tasks"]
    for t in tasks:
        if t not in pose or t not in motor or t not in meta:
            continue
        # gripper range proxy from dataset stats (max-min of left gripper)
        gst = meta[t]["stats"].get("observation.state.left_gripper") or {}
        gr = (gst.get("max", [0])[0] - gst.get("min", [0])[0]) if gst else float("nan")
        pt = pose[t]
        dyn.append({
            "task": t,
            "hazard_n": len(TAGS.get(t, [])),
            "success": avg_success[t],
            "median_speed": pt.get("median_speed"),
            "static_frac": pt.get("static_frac"),
            "action_state_pos_mm": pt.get("action_state_pos_mm"),
            "gripper_res": motor[t].get("gripper_res_sum"),
            "arm_res": motor[t].get("arm_res_l2_rad"),
            "ee_pos_res_mm": motor[t].get("ee_pos_res_mm"),
            "episodes": meta[t].get("total_episodes"),
            "gripper_range": gr,
        })
    P(f"tasks with all summaries: {len(dyn)}/32")
    for key in ["median_speed", "static_frac", "action_state_pos_mm", "gripper_res",
                "arm_res", "ee_pos_res_mm", "episodes", "gripper_range"]:
        vals = [(r[key], r["hazard_n"]) for r in dyn if r.get(key) is not None]
        if len(vals) < 5:
            continue
        xs = [v for v, _ in vals]
        ys = [h for _, h in vals]
        P(f"{key:22s} mean={mean(xs):10.3f} r(hazard_count)={pearson(xs, ys):+.3f} "
          f"range=[{min(xs):.3f},{max(xs):.3f}]")

    P("\n=== [4] Power / sample-size implication for material-stratified A/B ===")
    P("Paired binary MDE, alpha=.05, power=.80, p=.26 (near current top-1), rho=0 / .4 / .7:")
    strata_n = {ax: sum(1 for t in tasks if ax in TAGS.get(t, [])) for ax in AXES}
    for ax in AXES:
        nt = strata_n[ax]
        for runs_per_task in (10, 30):
            n = nt * runs_per_task
            vals = [paired_mde_pp(0.26, n, rho) for rho in (0.0, 0.4, 0.7)]
            P(f"  {ax:12s} tasks={nt:2d} runs/task={runs_per_task:2d} n={n:3d}: "
              + " / ".join(f"{v:5.1f}pp" for v in vals))
    P("Full 32-task, 10 runs/task (n=320): "
      + " / ".join(f"{paired_mde_pp(0.26, 320, rho):5.1f}pp" for rho in (0.0, 0.4, 0.7)))

    P("\n=== [5] FIELD gate checklist (what a submission release must record) ===")
    gates = [
        ("G0 schema", "metadata fields complete; obs keys/shape/dtype match evaluator; token in metadata+meta.token"),
        ("G0 contract", "run_server + run_client two-terminal pass; no ACTION REJECTED; reset isolates state"),
        ("G1 replay", "public-data replay yields finite actions; control_space joint/ee matches action keys"),
        ("G2 service", "N consecutive ports; Approach 1 or isolated shared backend; p50/p99 + jitter recorded"),
        ("G2 safety", "NaN/out-of-range/NaN-rate/anomaly detector + fallback action; no episode hang"),
        ("G3 paired", "single-task test-channel paired A/B per mechanism; declared MDE; CI excludes 0"),
        ("G4 field", "32-task dry-run / canary; material-stratified report; rollback release hash + trigger recorded"),
    ]
    for g, text in gates:
        P(f"  {g:12s} {text}")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    P(f"\nSaved -> {OUT}")


if __name__ == "__main__":
    main()
