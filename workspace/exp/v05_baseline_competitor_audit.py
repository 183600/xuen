import json
import math
import statistics
from pathlib import Path

leaderboard = [
    {"rank": 1, "team": "DexHacker", "model": "MolmoAct2", "success": 29.7, "step": 39.0},
    {"rank": 2, "team": "Generalist Robotics", "model": "WALL-OSS-0.5", "success": 28.5, "step": 38.9},
    {"rank": 3, "team": "World Model Lab", "model": "DreamZero", "success": 27.9, "step": 37.9},
    {"rank": 4, "team": "VLAGO", "model": "spirit-v1.5", "success": 25.9, "step": 34.4},
    {"rank": 5, "team": "Embodied AI Institute", "model": "DM0", "success": 23.5, "step": 31.7},
    {"rank": 6, "team": "RoboReasoner", "model": "pi0.5", "success": 22.8, "step": 30.6},
    {"rank": 7, "team": "xembody", "model": "GigaBrain-0", "success": 22.6, "step": 29.5},
    {"rank": 8, "team": "Humanoid Dynamics", "model": "GR00T-N1.5", "success": 20.5, "step": 28.1},
]

runs_partial = [
    {"model": "spirit-v1.5", "task": "Arrange Test Tubes", "success": 30.6, "step": 40.7},
    {"model": "GigaBrain-0", "task": "Organize Pencil Case", "success": 12.9, "step": 16.9},
    {"model": "DreamZero", "task": "Store Earphones", "success": 28.5, "step": 38.7},
    {"model": "DM0", "task": "Clear Plates", "success": 24.5, "step": 33.0},
    {"model": "spirit-v1.5", "task": "Spell robot", "success": 14.4, "step": 19.1},
    {"model": "spirit-v1.5", "task": "Fold Towel", "success": 21.6, "step": 28.7},
    {"model": "pi0.5", "task": "Stack Cups", "success": 19.9, "step": 26.7},
    {"model": "WALL-OSS-0.5", "task": "Pack the Doll", "success": 25.8, "step": 35.2},
]


def pearson(xs, ys):
    mx, my = statistics.mean(xs), statistics.mean(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den = math.sqrt(sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys))
    return num / den if den else float("nan")


def ranks(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    for pos, i in enumerate(order, 1):
        r[i] = float(pos)
    return r


def spearman(xs, ys):
    return pearson(ranks(xs), ranks(ys))


ratios = [row["step"] / row["success"] for row in leaderboard]
xs = [row["success"] for row in leaderboard]
ys = [row["step"] for row in leaderboard]
top3 = leaderboard[:3]
top3_spread_success = max(r["success"] for r in top3) - min(r["success"] for r in top3)
top3_spread_step = max(r["step"] for r in top3) - min(r["step"] for r in top3)

overlap = ["spirit-v1.5", "DM0", "pi0.5", "GigaBrain-0"]
unibot_success = [25.9, 23.5, 22.8, 22.6]
robochallenge_specialist = [51.0, 62.0, 42.67, 51.67]
unibot_rank = ranks(unibot_success)
rc_rank = ranks(robochallenge_specialist)
rho_overlap = spearman(unibot_success, robochallenge_specialist)

controlled_gap = 60.5 - 43.0
dreamzero_gap = 60.5 - 33.4

chunk_period_s = 1.0
wla_latency_ms = [95, 135]
results = {
    "leaderboard_stats": {
        "n": len(leaderboard),
        "top3_success_spread_pp": round(top3_spread_success, 2),
        "top3_step_spread": round(top3_spread_step, 1),
        "all_teams_success_range_pp": round(max(xs) - min(xs), 2),
        "step_success_ratio": {
            "mean": round(statistics.mean(ratios), 4),
            "std": round(statistics.pstdev(ratios), 4),
            "min": round(min(ratios), 4),
            "max": round(max(ratios), 4),
        },
        "pearson_success_step": round(pearson(xs, ys), 4),
    },
    "runs_partial_stats": {
        "n": len(runs_partial),
        "pearson_success_step": round(pearson([r["success"] for r in runs_partial],
                                              [r["step"] for r in runs_partial]), 4),
        "mean_step_success_ratio": round(statistics.mean(r["step"] / r["success"] for r in runs_partial), 4),
    },
    "cross_benchmark_transfer": {
        "models": overlap,
        "unibot_success": unibot_success,
        "unibot_rank_ascending": unibot_rank,
        "robochallenge_table30_specialist_success": robochallenge_specialist,
        "robochallenge_rank_ascending": rc_rank,
        "spearman_rho": round(rho_overlap, 4),
        "caveat": "GigaBrain-0 (UniBot) vs GigaBrain-0.1 (Table30); aggregated versions differ",
    },
    "controlled_ft_gap_reference": {
        "wall_oss_0_5_vs_pi0_5_progress_pp": round(controlled_gap, 1),
        "wall_oss_0_5_vs_dreamzero_progress_pp": round(dreamzero_gap, 1),
        "top3_unibot_spread_over_wall_pi_gap": round(top3_spread_success / controlled_gap, 4),
        "interpretation": "cross-benchmark reference only; not a causal base-model effect",
    },
    "serving_budget": {
        "chunk_period_s": chunk_period_s,
        "wla_observed_demo_latency_ms": wla_latency_ms,
        "utilization_single_gpu_shared": {
            str(n): {
                "rho_mean": round(n * (statistics.mean(wla_latency_ms) / 1000.0) / chunk_period_s, 3),
                "p99_safe_threshold_ms_sync": round(chunk_period_s / n * 1000.0, 1),
            }
            for n in (1, 2, 3, 4, 6)
        },
        "competitor_ref_latency_ms": {
            "pi0.5_droid_rtx4090": 76.1,
            "pi0.5_h100": 44.2,
            "molmoact2_base_h100_single_call_blog": 180.0,
            "dreamzero_h100_chunk": 3000.0,
            "dreamzero_gb200_chunk": 600.0,
        },
    },
}

out = Path(__file__).with_name("v05_baseline_competitor_audit_results.json")
out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(results, ensure_ascii=False, indent=2))
