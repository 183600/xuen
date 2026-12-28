"""Round-6 toy sanity checks for UniBot research (NOT real-robot results).

Two parts:
  1) Data-quality / sampling simulation over the 32 UniBot-V1 task repos,
     using the publicly listed per-task episode counts (roughly 969..1533).
  2) A world-model critic gate simulation (risk detection + repair) with
     conformal false-veto control and latency accounting.
"""
import json
import math
from pathlib import Path

import numpy as np

RNG = np.random.default_rng(20261228)
OUT = Path(__file__).with_name("v06_wm_quality_sim_results.json")

# Episode counts visible on the HF collection snapshot (2026-12-28).
EPISODES = [
    1040, 1070, 1000, 1010, 1530, 970, 1030, 1050,
    1050, 1050, 1030, 1030, 1020, 1020, 1030, 979,
    1030, 1030, 1060, 1070, 1020, 982, 1050, 969,
    993, 1060, 1020, 1030, 1010, 1040, 1030, 979,
]


def part_a_data_quality():
    M = len(EPISODES)
    N = 200_000  # Monte-Carlo draws for expectations

    # Task-level quality mean varies by task; episodes are Beta around it,
    # plus a small fraction of corrupted teleop outliers.
    task_mean = RNG.beta(5.0, 4.0, size=M)  # ~0.35..0.85
    nu = 12.0
    n_ep = np.array(EPISODES, dtype=float)
    # approximate duration heterogeneity (seconds; mean ~18s from 169h/33276)
    ep_dur_mean = RNG.lognormal(mean=math.log(18.0), sigma=0.35, size=M)
    # Expected frames per task ~ n_ep * duration * 30fps; use proportions for sampling
    task_frames = n_ep * ep_dur_mean

    def task_stats(q_means, weights):
        weights = weights / weights.sum()
        return {
            "mean_quality": float(np.dot(weights, q_means)),
            "min_task_prob": float(weights.min() * 100),
            "max_min_ratio": float(weights.max() / weights.min()),
            "entropy_eff_tasks": float(np.exp(-np.sum(weights * np.log(weights + 1e-12)))),
        }

    # Approximate q distribution per task (mean task_mean[i], concentration nu)
    a = np.clip(task_mean * nu, 0.2, None)
    b = np.clip((1.0 - task_mean) * nu, 0.2, None)
    # expected quality, E[1/q] analytic for Beta(a,b): (a+b-1)/(a-1) if a>1
    e_q = a / (a + b)
    e_inv_q = np.where(a > 1.05, (a + b - 1.0) / np.maximum(a - 1.0, 1e-6), np.nan)
    # fallback to Monte Carlo for small a
    for i in range(M):
        if not np.isfinite(e_inv_q[i]):
            draw = RNG.beta(a[i], b[i], size=5000).clip(0.02, 1.0)
            e_inv_q[i] = float((1.0 / draw).mean())

    # Add ~4% corrupted episodes at quality ~0.1 (task-specific rate)
    corrupt_rate = 0.04
    e_q_mix = (1 - corrupt_rate) * e_q + corrupt_rate * 0.10
    e_inv_q_mix = (1 - corrupt_rate) * e_inv_q + corrupt_rate * (1.0 / 0.10)

    w_sample = task_frames / task_frames.sum()
    w_balanced = np.ones(M) / M
    # task-balanced, then within-task weighting by q^gamma:
    # for expectation over episodes of a task, E[q^(gamma+1)] / E[q^gamma]
    # approximate by moment matching: use e_q_mix^(gamma+1)/e_q_mix^gamma = e_q_mix
    # (for a pure q^gamma reweighting the selected mean quality rises; compute
    #  with actual draws for a few gammas)
    def weighted_quality(weights_task, gamma):
        # simulate draws of episodes per task from Beta(a,b) + corruption
        vals = []
        for i in range(M):
            d = RNG.beta(a[i], b[i], size=4000).clip(0.02, 1.0)
            if corrupt_rate > 0:
                mask = RNG.random(4000) < corrupt_rate
                d[mask] = 0.10
            w = d ** gamma
            vals.append((weights_task[i] * (w @ d) / w.sum(),
                         weights_task[i] * (w @ (1.0 / d)) / w.sum()))
        return float(sum(v[0] for v in vals)), float(sum(v[1] for v in vals))

    # A simpler rejection filter: drop bottom 10% within each task, then task-balance.
    kept_mean = []
    for i in range(M):
        d = RNG.beta(a[i], b[i], size=8000).clip(0.02, 1.0)
        mask = RNG.random(8000) < corrupt_rate
        d[mask] = 0.10
        thr = np.quantile(d, 0.10)
        kept = d[d >= thr]
        kept_mean.append(kept.mean())

    res_a = {
        "task_count": M,
        "episode_sum_from_snapshot": int(n_ep.sum()),
        "sample_proportional_frames": task_stats(e_q_mix, w_sample),
        "task_balanced": task_stats(e_q_mix, w_balanced),
        "task_balanced_drop_bottom10pct": {
            "mean_quality": float(np.mean(kept_mean)),
            "min_task_prob": float(100.0 / M),
            "max_min_ratio": 1.0,
            "entropy_eff_tasks": float(M),
        },
    }
    for gamma in (0.5, 1.0):
        mq, invq = weighted_quality(w_balanced, gamma)
        res_a[f"task_balanced_q^{gamma}"] = {
            "mean_quality": mq,
            "min_task_prob": float(100.0 / M),
            "max_min_ratio": 1.0,
            "entropy_eff_tasks": float(M),
            "noise_proxy_E_inv_q": invq,
        }

    # Stats merge mismatch: equal-task vs sample-proportional mean over tasks.
    # Toy task means ~ N(0, 0.5); report RMS mismatch in normalized units.
    mu_task = RNG.normal(0.0, 0.5, size=M)
    mu_eq = mu_task.mean()
    mu_sp = float(np.dot(w_sample, mu_task))
    mismatch = abs(mu_sp - mu_eq)
    res_a["stats_mismatch_toy"] = {
        "equal_task_mean": float(mu_eq),
        "sample_proportional_mean": float(mu_sp),
        "abs_mismatch": float(mismatch),
        "episode_count_ratio_max_min": float(n_ep.max() / n_ep.min()),
        "note": "toy normalized action units; real E20 must measure from meta/stats.json",
    }
    return res_a


def part_b_world_model_gate():
    N = 200_000
    p_good, p_risk = 0.75, 0.35  # success if no intervention
    p_rep_good, p_rep_risk = 0.70, 0.60  # success after repair action
    results = {}
    for auc_target in (0.70, 0.80, 0.85, 0.90, 0.95):
        # Gaussian score: good ~ N(0,1), risky ~ N(d',1). AUC=Phi(d'/sqrt(2))
        from math import sqrt
        dprime = sqrt(2.0) * {
            0.70: 0.524, 0.80: 0.842, 0.85: 1.036, 0.90: 1.282, 0.95: 1.645,
        }[auc_target]
        for r in (0.05, 0.10, 0.15, 0.25):
            n_risk = int(N * r)
            s_good = RNG.normal(0.0, 1.0, size=N - n_risk)
            s_risk = RNG.normal(dprime, 1.0, size=n_risk)
            # conformal-style threshold: veto 5% of good actions
            thr = np.quantile(s_good, 0.95)
            tpr = float((s_risk > thr).mean())
            fpr = 0.05
            trigger = r * tpr + (1 - r) * fpr
            # expected success with gate+repair vs baseline
            base = (1 - r) * p_good + r * p_risk
            with_gate = (
                (1 - r) * (fpr * p_rep_good + (1 - fpr) * p_good)
                + r * (tpr * p_rep_risk + (1 - tpr) * p_risk)
            )
            results[f"auc{auc_target}_r{r}"] = {
                "auc_target": auc_target,
                "risk_prevalence": r,
                "threshold_fpr_5pct_quantile": float(thr),
                "tpr": tpr,
                "trigger_rate": float(trigger),
                "baseline_success": float(base),
                "gated_success": float(with_gate),
                "net_gain": float(with_gate - base),
            }

    # Latency accounting: worst-case critic cost vs service budget (illustrative)
    latency_rows = []
    for L_service in (0.10, 0.12):
        for L_critic in (0.015, 0.030):
            for K in (2, 3):
                for trigger in (0.10, 0.20, 0.35):
                    worst = L_service + K * L_critic
                    exp = L_service + trigger * K * L_critic
                    latency_rows.append({
                        "L_service_s": L_service,
                        "L_critic_s": L_critic,
                        "K_candidates": K,
                        "trigger_rate": trigger,
                        "expected_s": exp,
                        "worst_case_when_triggered_s": worst,
                        "worst_under_200ms": worst <= 0.20,
                    })
    return {"gate": results, "latency": latency_rows}


if __name__ == "__main__":
    out = {
        "warning": "toy simulations only; not real-robot or official benchmark results",
        "data_quality": part_a_data_quality(),
        "world_model_gate": part_b_world_model_gate(),
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out["data_quality"], ensure_ascii=False, indent=2))
    print("wrote", OUT)
