#!/usr/bin/env python3
"""U42 E-P3-2: baseline reproduction radius and anchor ladder.

Inputs are workspace-frozen artifacts:
  - r16_leaderboard_stats.json (cached snapshot, retrieved=2026-11-04)
  - r16_task_profile.json
  - tasks_v2_all.json

The script does not claim fresh leaderboard data; today's leaderboard page is
still Coming Soon. It computes what a reproduced baseline can resolve.
"""
import json
import math
from statistics import mean, pstdev

BASE = "/home/runner/work/xuen/xuen/workspace/exp"
OUT = f"{BASE}/u42_repro_radius_results.json"

with open(f"{BASE}/r16_leaderboard_stats.json", encoding="utf-8") as f:
    lb = json.load(f)
with open(f"{BASE}/r16_task_profile.json", encoding="utf-8") as f:
    prof = json.load(f)
with open(f"{BASE}/tasks_v2_all.json", encoding="utf-8") as f:
    tasks = json.load(f)


def ci_half_width(n_tasks, episodes, p, z=1.959963984540054):
    se = math.sqrt(max(p * (1.0 - p), 1e-12) / (episodes * n_tasks))
    return z * se * 100.0


def paired_ratio(episodes, p, rho, z=1.959963984540054):
    se = math.sqrt(max(p * (1.0 - p), 1e-12) / (episodes * 32))
    unpaired = z * math.sqrt(2.0) * se * 100.0
    paired = z * math.sqrt(2.0 * (1.0 - rho)) * se * 100.0
    return {"rho": rho, "paired_95ci_half_width": round(paired, 3),
            "unpaired_95ci_half_width": round(unpaired, 3)}


task_rows = []
for t in lb["per_task"]:
    slug = t["slug"]
    w = tasks[slug]["score_steps"]
    vals = [s["score"] for s in w]
    task_rows.append({
        "task_id": t["id"], "slug": slug, "difficulty": t["difficulty"],
        "weights": vals, "n_steps": len(vals),
        "partial_before_last": sum(vals[:-1]),
        "last_share": vals[-1] / 100.0,
        "cached_model_mean": t["mean"], "cached_model_max": t["max"],
        "cached_spread": t["spread"],
        "cached_success_to_step_a": t["a"], "cached_success_to_step_b": t["b"],
        "cached_fit_r2": t["r2"],
    })

per_task_means = [r["cached_model_mean"] for r in task_rows]
spreads = [r["cached_spread"] for r in task_rows]
sd_task_means = pstdev(per_task_means)
unpaired_task_ci = 1.959963984540054 * sd_task_means / math.sqrt(len(task_rows))

first_steps = [r["weights"][0] for r in task_rows]
partials = [r["partial_before_last"] for r in task_rows]
last_shares = [r["last_share"] for r in task_rows]

anchor_ladder = [
    {"rung": "A0_zero_action", "score": 0.0, "source": "example_policy all-zero chunk"},
    {"rung": "A1_grab_only_partial_credit", "score": round(mean(partials), 3),
     "source": "task JSON score_steps, assumes milestone partial credit"},
    {"rung": "A2_first_milestone_only", "score": round(mean(first_steps), 3),
     "source": "task JSON score_steps, first milestone only"},
    {"rung": "A3_cached_leaderboard_per_task_mean", "score": round(mean(per_task_means), 3),
     "source": "r16 cached snapshot (2026-11-04), 8 models x 32 tasks"},
    {"rung": "A4_cached_best_model_avg_success_pct", "score": lb["models"][0]["avg_success_rate"],
     "source": "r16 cached snapshot, best model avg success (not step score)"},
    {"rung": "A5_cached_oracle_per_task_routing", "score": lb["per_task_fit_summary"]["oracle_per_task_routing_avg"],
     "source": "r16 cached snapshot, per-task best-model routing (upper reference)"},
]

mde = []
for p in (0.2, 0.3, 0.5):
    row = {"baseline_success_p": p}
    for e in (5, 10, 20, 50):
        row[f"E{e}_95ci_half_width_pct"] = round(ci_half_width(32, e, p), 3)
    for rho in (0.0, 0.5, 0.9, 0.99):
        row[f"paired_rho{rho}"] = paired_ratio(10, p, rho)
    mde.append(row)

payload = {
    "probe": "U42 baseline reproduction radius / anchor ladder",
    "date": "2026-12-16",
    "provenance": {
        "leaderboard": "r16_leaderboard_stats.json, retrieved field=2026-11-04; NOT a fresh 2026-12-16 online result",
        "task_json": "tasks_v2_all.json, 32 tasks, workspace freeze",
        "online_check_today": "leaderboard.html and runs.html still show Coming Soon (webfetch 2026-12-16)",
        "note": "Numeric radii below are statistical models over cached data, not official variance estimates.",
    },
    "task_stats": {
        "n_tasks": len(task_rows),
        "mean_first_step": round(mean(first_steps), 3),
        "mean_partial_before_last": round(mean(partials), 3),
        "mean_last_share": round(mean(last_shares), 4),
        "min_partial_before_last": min(partials),
        "max_partial_before_last": max(partials),
        "sd_of_cached_per_task_means": round(sd_task_means, 3),
        "unpaired_task_sampling_95ci_half_width_points": round(unpaired_task_ci, 3),
        "mean_cached_spread_across_models": round(mean(spreads), 3),
        "cached_model_level_fit": lb["model_level_fit"],
        "cached_corr_steps_vs_success": lb["corr_steps_vs_success"],
    },
    "anchor_ladder": anchor_ladder,
    "minimum_detectable_effect_model": mde,
    "receipt": {
        "resolution_warning": "If E=5 evaluation episodes per task and p=0.25, the 95% CI on a 32-task average success is about +/-6.7 points.",
        "pairing_rule": "Paired episodes with rho=0.9 shrink the CI by roughly 3.2x versus unpaired at the same E.",
        "task_heterogeneity": "Cached per-task spreads are large; unpaired cross-task comparisons under 6 points are not credible.",
    },
    "tasks": task_rows,
}

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(payload, f, ensure_ascii=False, indent=2)
print(json.dumps({k: payload[k] for k in ("task_stats", "anchor_ladder", "minimum_detectable_effect_model", "receipt")}, ensure_ascii=False, indent=2))
