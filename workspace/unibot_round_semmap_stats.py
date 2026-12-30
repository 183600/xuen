#!/usr/bin/env python3
"""Round 5 (semantic map / quadruped inspiration) evidence self-check.

Reads the workspace leaderboard + dataset metadata snapshots; prints:
  1. per-task headroom / spread and selected pilot tasks
  2. exploratory semantic-group means and task-model correlation check
  3. torso-pose motion ranges (table/world frame anchoring motivation)
  4. paired A/B MDE for pilot sample sizes
"""
import json
import math
import statistics

LB = "/home/runner/work/xuen/xuen/workspace/unibot_leaderboard_2026-12-30.json"
META = "/home/runner/work/xuen/xuen/workspace/unibot_dataset_meta_summary_2026-12-30.json"


def corr(a, b):
    ma, mb = statistics.mean(a), statistics.mean(b)
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    den = math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))
    return num / den if den else 0.0


def main():
    lb = json.load(open(LB))
    meta = json.load(open(META))
    tasks = lb["tasks"]
    models = lb["models"]
    by_task = {t: [] for t in tasks}
    for m in models:
        for tm in m["task_metrics"]:
            by_task[tm["task"]].append(tm["success_rate"])

    print("== 1. Task difficulty / headroom (8 models per task) ==")
    rows = []
    for t in tasks:
        rs = by_task[t]
        rows.append(
            (
                t,
                round(statistics.mean(rs), 2),
                round(max(rs), 2),
                round(max(rs) - statistics.mean(rs), 2),
                round(max(rs) - min(rs), 2),
            )
        )
    print("top headroom (task, mean, best, best-mean, spread):")
    for r in sorted(rows, key=lambda x: -x[3])[:12]:
        print(" ", r)
    print("lowest mean (task, mean, best, best-mean, spread):")
    for r in sorted(rows, key=lambda x: x[1])[:10]:
        print(" ", r)

    print("\n== 2. Exploratory semantic groups (manual, not ground truth) ==")
    groups = {
        "spatial_relation_arrangement": [
            "Color Arrangement",
            "Place Photo Frames",
            "Stack Cups",
            "Stack Bowls",
            "Paper Cup Stacking",
            "Clear Plates",
            "Fruit Basket Collection",
            "Fruit Sorting",
            "Conveyor Food Sorting",
            "Organize Stationery",
            "Organize Bookshelf",
            "Toolbox Storage",
            "Arrange Test Tubes",
            "Organize Tools",
        ],
        "insertion_articulation": [
            "Hang the Cup",
            "Plug Charger",
            "Plug In Ethernet",
            "Unlock",
            "Open Pill Bottle",
            "Zip Up",
            "Remove Pinned Note",
            "Syringe Water Transfer",
            "Disconnect Ethernet",
        ],
        "container_deformable_sequential": [
            "Pack the Doll",
            "Fold Towel",
            "Pack Bag",
            "Pack Phone",
            "Store Racket",
            "Store Earphones",
            "Pick Out Battery",
            "Organize Pencil Case",
            "Spell robot",
        ],
    }
    t2g = {t: g for g, ts in groups.items() for t in ts}
    for g, ts in groups.items():
        print(g, "mean_success=", round(statistics.mean([statistics.mean(by_task[t]) for t in ts]), 2))
    within, between = [], []
    for i, t1 in enumerate(tasks):
        for t2 in tasks[i + 1 :]:
            c = corr(by_task[t1], by_task[t2])
            (within if t2g[t1] == t2g[t2] else between).append(c)
    print(
        "cross-model task-success corr: within-group mean=%.3f (n=%d), between-group mean=%.3f (n=%d)"
        % (statistics.mean(within), len(within), statistics.mean(between), len(between))
    )
    print("interpretation: manual semantic groups are weak predictors; TSM must be learned/validated, not assumed.")

    print("\n== 3. Torso pose motion in official demos (table/world anchoring) ==")
    torso_rows = []
    ee_rows = []
    for t, rec in meta["tasks"].items():
        s = rec["stats"]["observation.state.state_torso"]
        trans_rng = max(s["max"][i] - s["min"][i] for i in range(3))
        rot_rng = max(s["max"][i] - s["min"][i] for i in range(3, 6))
        rot_mean_rng = statistics.mean(s["max"][i] - s["min"][i] for i in range(3, 6))
        torso_rows.append((t, trans_rng, rot_rng, rot_mean_rng))
        ee = rec["stats"]["observation.state.left_ee_pose_gripper_base"]
        ee_rows.append((t, max(ee["std"])))
    print("max torso translation range over all tasks (m): %.6f" % max(r[1] for r in torso_rows))
    print("max torso rotation range over all tasks (rad): %.6f" % max(r[2] for r in torso_rows))
    print("median per-axis torso rotation mean-range (rad): %.4f" % statistics.median(r[3] for r in torso_rows))
    print("top torso rotation range tasks (task, trans_range, rot_range, mean_axis_range):")
    for r in sorted(torso_rows, key=lambda x: -x[2])[:8]:
        print(" ", (r[0], round(r[1], 5), round(r[2], 3), round(r[3], 3)))
    print("median left-EE max std across tasks: %.4f" % statistics.median(r[1] for r in ee_rows))

    # correlation of torso rotation range with task mean success / headroom
    meta_mean = {r[0]: r[1] for r in rows}
    meta_head = {r[0]: r[3] for r in rows}
    tr = [r[2] for r in torso_rows]
    print(
        "corr(torso_rot_range, task_mean_success)= %.3f; corr(torso_rot_range, headroom)= %.3f"
        % (
            corr(tr, [meta_mean[r[0]] for r in torso_rows]),
            corr(tr, [meta_head[r[0]] for r in torso_rows]),
        )
    )

    print("\n== 4. Paired A/B MDE (normal approx, alpha=.05, power=.80) ==")
    z = 1.959964 + 0.841621
    p = 0.25
    for n in (30, 50, 100, 160, 320):
        vals = []
        for rho in (0.0, 0.4, 0.7):
            se = math.sqrt(2 * p * (1 - p) * (1 - rho) / n)
            vals.append(round(100 * z * se, 1))
        print("n=%d runs/arm: MDE pp at rho=0/0.4/0.7 -> %s" % (n, vals))
    print("interpretation: 3 tasks x 10 runs = 30 runs/arm cannot detect <~20pp; pilot needs repeats or progress/grounding metrics.")


if __name__ == "__main__":
    main()
