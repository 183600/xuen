#!/usr/bin/env python3
"""v7 synthetic design check for 通用机器人 / 迁移学习.

ONLY a local synthetic power/gate calculation. It does NOT estimate UniBot
success rates. The only empirical anchor is the TabTabTab third-party statement
(F6 in workspace/research.md, 2026-12-24): ~20 eps can swing ~15 score points
by luck, and ~100 eps are needed to have confidence in resolving a ~12-point gap.
We treat that as an order-of-magnitude anchor to derive a per-episode SD and
then compare unpaired vs scenario-paired negative-transfer gate power.
"""
import json
from pathlib import Path

import numpy as np

OUT = Path(__file__).with_suffix("").with_name("v7_transfer_gate_sim_results.json")
rng = np.random.default_rng(20261224)

# --- Part A: order-of-magnitude variance anchor -------------------------------
# If SE(mean at n=20) ~= 15 points (the "20 eps luck swing" anchor),
# then sigma_episode ~= 15 * sqrt(20).
sigma_ep = 15.0 * np.sqrt(20.0)  # ~67.08 score points

def normal_ci_diff(n, sigma, rho=0.0):
    """95% CI half-width for a difference of means, per-arm n episodes.
    rho = correlation between the two arms' paired episode outcomes.
    """
    sd_single = sigma * np.sqrt(1.0 - rho)  # residual sd of one arm under pairing
    se_diff = sd_single * np.sqrt(2.0 / n)
    return 1.96 * se_diff, se_diff

def two_sided_power(delta, se, alpha=0.05):
    z_crit = 1.959963984540054
    z = abs(delta) / se
    # normal approximation, two-sided
    from scipy.stats import norm
    return float(1.0 - norm.cdf(z_crit - z) + norm.cdf(-z_crit - z))

ci_table = []
for n in (10, 20, 50, 100, 200, 320):
    row = {"n_per_arm": n}
    for label, rho in (("unpaired_rho0", 0.0), ("paired_rho0.8", 0.8), ("paired_rho0.95", 0.95)):
        half, se = normal_ci_diff(n, sigma_ep, rho)
        row[label] = {
            "diff_se": round(float(se), 2),
            "ci95_half_width": round(float(half), 2),
            "power_delta12": round(two_sided_power(12.0, se), 3),
            "power_delta5": round(two_sided_power(5.0, se), 3),
            "power_delta2": round(two_sided_power(2.0, se), 3),
        }
    ci_table.append(row)

# --- Part B: negative-transfer detection power -------------------------------
# True negative transfer = -3 score points (illustrative design threshold).
# Cluster = m tasks sharing a low-overlap capability tag.
neg = -3.0
gate_table = []
for rho in (0.8, 0.95):
    sd_diff = sigma_ep * np.sqrt(2.0 * (1.0 - rho))
    for n in (10, 20, 50, 100, 200):
        per_task_se = sd_diff / np.sqrt(n)
        row = {
            "rho": rho,
            "n_per_task": n,
            "per_task_se": round(float(per_task_se), 2),
            "per_task_power": round(two_sided_power(neg, per_task_se), 3),
            "power_cluster_m4": round(two_sided_power(neg, per_task_se / np.sqrt(4)), 3),
            "power_cluster_m8": round(two_sided_power(neg, per_task_se / np.sqrt(8)), 3),
        }
        gate_table.append(row)

# --- Part C: synthetic transfer topology (illustrative, not UniBot) ----------
# 32 synthetic tasks, 6 shared latent capabilities. Task i is described by
# z_i in {0,1}^6 (multi-hot, ~2 active capabilities). A shared adapter's gain
# is larger when the target task shares capabilities with source tasks; a naive
# pooled model also suffers a mismatch penalty proportional to distance from
# the source centroid. We only illustrate why capability-conditioned gating and
# leave-cluster-out evaluation are needed.
n_tasks, n_caps = 32, 6
z = np.zeros((n_tasks, n_caps), dtype=int)
for i in range(n_tasks):
    k = rng.choice([1, 2, 2, 3])
    z[i, rng.choice(n_caps, size=k, replace=False)] = 1
cap_freq = z.sum(axis=0)
centroid = z.mean(axis=0)
overlap_with_sources = z @ centroid / np.maximum(z.sum(axis=1), 1)
distance = np.abs(z - centroid).sum(axis=1) / n_caps

# Illustrative deterministic response model (scores in 0..100):
# baseline task-only (limited per-task data) is ~40; shared gain grows with
# capability overlap; naive pooled applies the shared gain everywhere minus a
# mismatch penalty. Capability-gated adapter only transfers where overlap >=
# 0.34 and otherwise falls back to the task-only/conservative policy.
base = 40.0 + rng.normal(0.0, 2.0, size=n_tasks)
shared_gain = 22.0 * overlap_with_sources
naive_penalty = 15.0 * distance
gate_threshold = 0.34
gated_gain = np.where(overlap_with_sources >= gate_threshold, shared_gain, 0.0)
task_only = base.copy()
naive_pooled = base + shared_gain - naive_penalty
gated = base + gated_gain

def summarize(name, scores):
    return {
        "name": name,
        "mean_score": round(float(scores.mean()), 2),
        "worst_task_delta_vs_task_only": round(float((scores - task_only).min()), 2),
        "n_tasks_drop_gt_2": int(np.sum(scores - task_only < -2.0)),
        "n_tasks_gain_gt_2": int(np.sum(scores - task_only > 2.0)),
    }

synthetic = {
    "note": "purely synthetic illustrative topology; NOT UniBot measurements",
    "task_capability_matrix": z.tolist(),
    "capability_frequencies": cap_freq.tolist(),
    "strategies": [
        summarize("task_only_limited_data", task_only),
        summarize("naive_pooled_all_tasks", naive_pooled),
        summarize("capability_gated_shared", gated),
    ],
    "gated_threshold": gate_threshold,
}

result = {
    "date": "2026-12-24",
    "disclaimer": "synthetic design check only; not an estimate of UniBot performance",
    "anchor": {
        "statement": "F6 TabTabTab third-party: ~20 eps luck swing ~15 pts; ~100 eps to resolve ~12 pts",
        "sigma_episode_derived": round(float(sigma_ep), 2),
    },
    "part_a_ci_and_power": ci_table,
    "part_b_negative_transfer_gate": gate_table,
    "part_c_synthetic_transfer_topology": synthetic,
}
OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"wrote {OUT}")
print(json.dumps({
    "sigma_episode_derived": round(float(sigma_ep), 2),
    "n10_unpaired_diff_se": ci_table[0]["unpaired_rho0"]["diff_se"],
    "n100_unpaired_power_delta12": ci_table[3]["unpaired_rho0"]["power_delta12"],
    "n100_paired08_power_delta12": ci_table[3]["paired_rho0.8"]["power_delta12"],
    "n100_paired095_power_delta5": ci_table[3]["paired_rho0.95"]["power_delta5"],
    "neg3_paired08_n100_per_task_power": gate_table[3]["per_task_power"],
    "neg3_paired08_n100_cluster_m4_power": gate_table[3]["power_cluster_m4"],
    "neg3_paired095_n100_per_task_power": gate_table[8]["per_task_power"],
    "neg3_paired095_n100_cluster_m4_power": gate_table[8]["power_cluster_m4"],
    "synthetic_strategies": synthetic["strategies"],
}, ensure_ascii=False, indent=2))
