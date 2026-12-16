#!/usr/bin/env python3
"""U42 E-P3-1: baseline reproduction audit on the public leaderboard matrix.

The leaderboard_data.json endpoint was readable through webfetch on 2026-12-16
and returned the same model-level numbers as the workspace copy
(r16_leaderboard_data.json, first fetched 2026-11-04). The HTML leaderboard
still says Coming Soon. This audit is arithmetic on that frozen matrix.
"""
import json
import math
import os
import random
from collections import Counter
from statistics import mean, median, pstdev

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "u42_baseline_audit_results.json")
LB = json.load(open(os.path.join(HERE, "r16_leaderboard_data.json"), encoding="utf-8"))
TASKS = json.load(open(os.path.join(HERE, "tasks_v2_all.json"), encoding="utf-8"))

name_to_tid = {
    "Hang the Cup": "hang_the_cup", "Fruit Basket Collection": "fruit_basket_collection",
    "Pack the Doll": "pack_the_doll", "Fruit Sorting": "sort_fruit",
    "Disconnect Ethernet": "disconnect_ethernet", "Color Arrangement": "color_arrangement",
    "Place Photo Frames": "place_photo_frames", "Organize Bookshelf": "organize_bookshelf",
    "Toolbox Storage": "toolbox_storage", "Plug Charger": "plug_charger",
    "Pick Out Battery": "pick_out_battery", "Unlock": "unlock",
    "Arrange Test Tubes": "organize_test_cube", "Open Pill Bottle": "open_pill_bottle",
    "Organize Tools": "organize_tools", "Fold Towel": "fold_towel",
    "Organize Stationery": "organize_stationery", "Pack Bag": "pack_bag",
    "Zip Up": "zip_up", "Paper Cup Stacking": "paper_cup_stacking",
    "Clear Plates": "clear_plates", "Spell robot": "spell_robot",
    "Store Racket": "store_racket", "Conveyor Food Sorting": "sort_food_conveyor",
    "Stack Cups": "stack_cups", "Plug In Ethernet": "plug_in_ethernet",
    "Stack Bowls": "stack_bowls_three", "Store Earphones": "store_earphones",
    "Pack Phone": "pack_iphone", "Remove Pinned Note": "remove_pinned_note",
    "Organize Pencil Case": "pencil_case", "Syringe Water Transfer": "syring_water",
}

models = LB["models"]
task_names = LB["tasks"]


def pct(xs, q):
    xs = sorted(xs)
    pos = (len(xs) - 1) * q
    lo, hi = int(math.floor(pos)), int(math.ceil(pos))
    return xs[lo] if lo == hi else xs[lo] * (hi - pos) + xs[hi] * (pos - lo)


succ = {m["model_name"]: {x["task"]: x["success_rate"] for x in m["task_metrics"]} for m in models}
step = {m["model_name"]: {x["task"]: x["step_score"] for x in m["task_metrics"]} for m in models}

rows = []
implied_failure_credit = []
naive_partial = []
for m in models:
    for x in m["task_metrics"]:
        tid = name_to_tid[x["task"]]
        w = [s["score"] for s in TASKS[tid]["score_steps"]]
        s = x["success_rate"] / 100.0
        st = x["step_score"] / 100.0
        f = (st - s) / (1.0 - s) if s < 1.0 else 1.0
        f = max(0.0, min(1.0, f))
        implied_failure_credit.append(f)
        naive_partial.append(sum(w[:-1]) / 100.0)
        rows.append({
            "model": m["model_name"], "task": x["task"], "task_id": tid,
            "success": x["success_rate"], "step": x["step_score"],
            "weights": w, "n_steps": len(w),
            "naive_partial_before_last": sum(w[:-1]),
            "implied_failure_credit_pct": round(100.0 * f, 3),
        })

# model-level fit on the 8 averages (narrow range: reported only as a warning)
xs = [m["avg_success_rate"] for m in models]
ys = [m["avg_step_score"] for m in models]
mx, my = mean(xs), mean(ys)
b1 = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
b0 = my - b1 * mx
r2 = 1 - sum((y - (b0 + b1 * x)) ** 2 for x, y in zip(xs, ys)) / sum((y - my) ** 2 for y in ys)

# cell-level fit on all 256 cells: the primary calibration
cxs = [r["success"] / 100.0 for r in rows]
cys = [r["step"] / 100.0 for r in rows]
cmx, cmy = mean(cxs), mean(cys)
cb1 = sum((x - cmx) * (y - cmy) for x, y in zip(cxs, cys)) / sum((x - cmx) ** 2 for x in cxs)
cb0 = cmy - cb1 * cmx
cpred = [cb0 + cb1 * x for x in cxs]
cr2 = 1 - sum((y - p) ** 2 for y, p in zip(cys, cpred)) / sum((y - cmy) ** 2 for y in cys)
crmse = math.sqrt(sum((y - p) ** 2 for y, p in zip(cys, cpred)) / len(cys))

# per-task slope (8 points each), to show task dependence is small
task_slopes = []
for task in task_names:
    pts = [(succ[m["model_name"]][task] / 100.0, step[m["model_name"]][task] / 100.0) for m in models]
    tx = [p[0] for p in pts]
    ty = [p[1] for p in pts]
    tmx, tmy = mean(tx), mean(ty)
    den = sum((x - tmx) ** 2 for x in tx)
    task_slopes.append(sum((x - tmx) * (y - tmy) for x, y in zip(tx, ty)) / den if den else 0.0)

# top residual cells for the cell-level fit
residuals = sorted(
    ({"model": r["model"], "task": r["task"], "success": r["success"], "step": r["step"],
      "predicted_step": round((cb0 + cb1 * r["success"] / 100.0) * 100, 3),
      "residual_pts": round(r["step"] - (cb0 + cb1 * r["success"] / 100.0) * 100, 3)}
     for r in rows),
    key=lambda z: -abs(z["residual_pts"]),
)[:8]

# paired task bootstrap for model differences (task-sampling only)
rng = random.Random(20261216)
models_sorted = [m["model_name"] for m in sorted(models, key=lambda z: -z["avg_step_score"])]
top, second, bottom = models_sorted[0], models_sorted[1], models_sorted[-1]


def paired_diff(a, b):
    return [step[a][t] - step[b][t] for t in task_names]


def boot_ci(diffs, reps=20000, q=0.975):
    n = len(diffs)
    means = [sum(diffs[rng.randrange(n)] for _ in range(n)) / n for _ in range(reps)]
    means.sort()
    return {
        "mean": round(mean(diffs), 3),
        "ci_low": round(means[int((1 - q) * reps)], 3),
        "ci_high": round(means[int(q * reps) - 1], 3),
        "sd": round(pstdev(diffs), 3),
    }


pair_tests = {}
for a, b in [(top, second), (top, bottom), (second, bottom)]:
    pair_tests[f"{a}_minus_{b}"] = boot_ci(paired_diff(a, b))

# bootstrap rank stability on step score, resampling tasks
rank_top1 = Counter()
rank_top3 = Counter()
rank_samples = 4000
for _ in range(rank_samples):
    sample = [task_names[rng.randrange(len(task_names))] for _ in task_names]
    scores = []
    for m in models:
        scores.append((sum(step[m["model_name"]][t] for t in sample), m["model_name"]))
    scores.sort(reverse=True)
    rank_top1[scores[0][1]] += 1
    for _, name in scores[:3]:
        rank_top3[name] += 1

# anchor ladders in each unit
per_task_success_mean = [mean(succ[m["model_name"]][t] for m in models) for t in task_names]
per_task_step_mean = [mean(step[m["model_name"]][t] for m in models) for t in task_names]
oracle_success = mean(max(succ[m["model_name"]][t] for m in models) for t in task_names)
oracle_step = mean(max(step[m["model_name"]][t] for m in models) for t in task_names)

anchor = {
    "success_ladder_pct": {
        "A0_zero_action": 0.0,
        "A3_cached_per_task_mean": round(mean(per_task_success_mean), 3),
        "A4_best_single_model": max(xs),
        "A5_oracle_task_routing": round(oracle_success, 3),
    },
    "step_ladder_points": {
        "A0_zero_action": 0.0,
        "A1_naive_grab_only": round(mean([sum([s['score'] for s in TASKS[t]['score_steps']][:-1]) for t in TASKS]), 3),
        "A2_naive_first_milestone": round(mean([TASKS[t]['score_steps'][0]['score'] for t in TASKS]), 3),
        "A3_cached_per_task_mean": round(mean(per_task_step_mean), 3),
        "A4_best_single_model": max(ys),
        "A5_oracle_task_routing": round(oracle_step, 3),
    },
}

# episode-noise MDE model at the observed ~25% success
def binom_ci(episodes, p, tasks=32, z=1.959963984540054):
    return z * math.sqrt(max(p * (1 - p), 1e-12) / (episodes * tasks)) * 100.0

episode_mde = {f"E{e}": round(binom_ci(e, 0.25), 3) for e in (5, 10, 20, 50)}

payload = {
    "probe": "U42 baseline reproduction audit",
    "date": "2026-12-16",
    "provenance": {
        "leaderboard_data_endpoint": "https://unibot.unitree.com/leaderboard_data.json (webfetch 2026-12-16, live JSON)",
        "workspace_copy": "r16_leaderboard_data.json (first fetched 2026-11-04; model-level values identical to today's webfetch)",
        "html_status": "leaderboard.html and runs.html still show Coming Soon (webfetch 2026-12-16)",
        "task_source": "tasks_v2_all.json (32 tasks, workspace freeze)",
    },
    "matrix": {"n_models": len(models), "n_tasks": len(task_names), "cells": len(rows)},
    "cell_level_fit": {
        "formula": f"step = {cb0:.4f} + {cb1:.4f} * success",
        "intercept": round(cb0, 5), "slope": round(cb1, 4),
        "r2": round(cr2, 5), "rmse_pts": round(crmse * 100, 3), "n": len(rows),
        "success_range_pct": [round(100 * min(cxs), 2), round(100 * max(cxs), 2)],
        "step_range_pct": [round(100 * min(cys), 2), round(100 * max(cys), 2)],
        "note": "Primary fit. Nearly collinear with success; does not identify a real partial-credit function.",
    },
    "model_level_fit": {"formula": f"step = {b0:.3f} + {b1:.3f} * success",
                        "intercept": round(b0, 3), "slope": round(b1, 3), "r2": round(r2, 4),
                        "note": "8 aggregate points over a narrow 25-30% success range; the intercept is not identified. Do not use for calibration."},
    "per_task_slope": {"min": round(min(task_slopes), 3), "median": round(median(task_slopes), 3),
                       "max": round(max(task_slopes), 3), "n_tasks": len(task_slopes)},
    "top_cell_residuals_pts": residuals,
    "implied_failure_credit_pct": {
        "mean": round(100 * mean(implied_failure_credit), 3),
        "median": round(100 * median(implied_failure_credit), 3),
        "p10": round(100 * pct(implied_failure_credit, 0.10), 3),
        "p90": round(100 * pct(implied_failure_credit, 0.90), 3),
        "naive_partial_before_last_mean_pct": round(100 * mean(naive_partial), 3),
        "naive_over_implied_ratio": round(mean(naive_partial) / mean(implied_failure_credit), 3),
        "note": "Under success=100 and uniform failure credit, f=(step-success)/(1-success). The nominal rubric implies ~60% failure credit; the matrix implies ~12%.",
    },
    "paired_task_bootstrap_step_score": pair_tests,
    "rank_stability_step_score": {
        "samples": rank_samples,
        "top1_prob": {k: round(v / rank_samples, 4) for k, v in rank_top1.most_common()},
        "top3_prob": {k: round(v / rank_samples, 4) for k, v in rank_top3.most_common()},
    },
    "anchor_ladder": anchor,
    "episode_noise_95ci_half_width_pct": {
        "assumption": "32 tasks, binomial success p=0.25, E evaluation episodes per task",
        "values": episode_mde,
    },
    "rows": rows,
}

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(payload, f, ensure_ascii=False, indent=2)
print(json.dumps({k: payload[k] for k in (
    "matrix", "cell_level_fit", "model_level_fit", "per_task_slope",
    "top_cell_residuals_pts", "implied_failure_credit_pct",
    "paired_task_bootstrap_step_score", "rank_stability_step_score",
    "anchor_ladder", "episode_noise_95ci_half_width_pct")}, ensure_ascii=False, indent=2))
