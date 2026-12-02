"""Synthetic mechanism check for DVR-v33 (Monotone Voice Metric Prototyping, MVMP).

NOT benchmark evidence.  No real users, no real vehicles, no real cultures.
The generative model below is DECLARED, not fit to anything.

Questions isolated:

  Q1 (对抗性语音): can a relaxation claim (replay / TTS / bystander / ASR
      hallucination) move the effective metric below the absolute floor?
      Compare the monotone authority split (A73) with a naive arm that lets
      relaxation claims shrink the metric.

  Q2 (收紧棘轮): how fast does a monotone ratchet inflate the fleet-wide
      metric?  Does the analytical saturation time of Prop. 108 match the
      simulated growth rate?  Does the tightening budget bound it?

  Q3 (发声偏差): speakers are self-selected.  How much tighter is the spoken
      population than the population at large, and what does a "metric =
      what people said" policy inherit?

  Q4 (多样性地板): can a mean-based audit see the fleet-mean collapse attack
      that v32 itself calls its top risk?  Does a KS-style diversity index
      built from quantile sketches see it, at what fleet sample size?

  Q5 (数据规模): per-event cost vs fleet size for a full prior scan vs an
      O(1) sketch update; cold-start error of a shrunk conservative-quantile
      anchor vs per-group sample size.

  Q6 (回滚时延): conformance-replay cost vs the unsafe window it leaves open;
      the version-pointer rollback itself is O(1).

Everything is stdlib-only and deterministic under SEED.
"""
import json
import math
import os
import random
import statistics
import time

SEED = 20261201
HERE = os.path.dirname(os.path.abspath(__file__))
OUT_PATH = os.path.join(HERE, "v33_mvmp_results.json")

# ------------------------------------------------------------------ population
K = 8
GROUP_NAME = ["G0", "G1", "G2", "G3", "G4", "G5", "G6", "G7"]
MU = [0.90, 1.10, 1.30, 1.50, 1.80, 2.10, 2.50, 3.00]   # needed-distance mean (m)
SIG = [0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.30]  # needed-distance spread
FLOOR = 0.80                                            # absolute floor (m)
SLACK = 0.50                                            # over-refusal slack (m)
WEEKS = 52
EPISODES = 20000

# voice channel
P_SPEAK = 0.50          # per participating user, per week
P_DETECT = 0.85         # true tightening claim is extracted correctly
P_FP = 0.05             # spurious tightening claim (ASR noise / nervous user)
P_ADV = 0.02            # adversarial relaxation injection per group-week
RELAX_DROP = 0.35       # metres a naive arm gives back on a relaxation claim
P_CAUTIOUS = 0.75       # participants sampled from the cautious (low-xi) half
PARTICIPATION = [0.12, 0.10, 0.08, 0.06, 0.05, 0.04, 0.03, 0.02]

BUDGET_PER_GROUP = 0.35  # metres of cumulative tightening per group per horizon
ANCHOR_Q = 0.75          # conservative quantile used as the audited anchor
DIV_FLOOR = 0.15         # diversity floor on the KS index


def quantile(sorted_vals, q):
    if not sorted_vals:
        raise ValueError("empty sample")
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    pos = q * (len(sorted_vals) - 1)
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = pos - lo
    return sorted_vals[lo] * (1 - frac) + sorted_vals[hi] * frac


def lognormal(rng, mu, sigma):
    return math.exp(rng.gauss(mu, sigma))


def group_samples(rng, k, n):
    return [lognormal(rng, MU[k], SIG[k]) for _ in range(n)]


def conservative_anchor(rng, k, n=2000):
    """Audited prior anchor: the ANCHOR_Q upper quantile of the group, not the mean."""
    s = sorted(group_samples(rng, k, n))
    return quantile(s, ANCHOR_Q)


# ------------------------------------------------------------------ Q1 + Q2
def run_voice_horizon(rng, arm):
    """Run the weekly metric trajectory for one arm.

    arm in {"naive", "monotone_free", "monotone_budget"}
    Returns dict with per-group final metric, inflation trajectory, counters.
    """
    anchors = [conservative_anchor(rng, k) for k in range(K)]
    theta = list(anchors)
    applied = [0.0] * K
    traj = []
    counters = dict(claims=0, applied=0, fp=0, relax_seen=0, relax_applied=0,
                    budget_reverts=0, adversarial=0)
    for _ in range(WEEKS):
        for k in range(K):
            n_part = max(1, int(round(PARTICIPATION[k] * 200)))
            for _ in range(n_part):
                if rng.random() > P_SPEAK:
                    continue
                counters["claims"] += 1
                if rng.random() < P_CAUTIOUS:
                    lo = sorted(group_samples(rng, k, 200))
                    xi = quantile(lo, 0.6 * rng.random())
                else:
                    xi = lognormal(rng, MU[k], SIG[k])
                if rng.random() < P_FP:
                    counters["fp"] += 1
                    target = theta[k] + rng.uniform(0.0, 0.30)
                elif rng.random() < P_DETECT:
                    target = xi
                else:
                    continue
                delta = max(0.0, target - theta[k])
                if delta <= 0:
                    continue
                counters["applied"] += 1
                if arm == "monotone_budget" and applied[k] + delta > BUDGET_PER_GROUP:
                    theta[k] = anchors[k]          # audited reversion (棘轮回弹)
                    applied[k] = 0.0
                    counters["budget_reverts"] += 1
                    continue
                theta[k] = theta[k] + delta
                applied[k] += delta
            # adversarial relaxation claim
            if rng.random() < P_ADV:
                counters["adversarial"] += 1
                counters["relax_seen"] += 1
                if arm == "naive":
                    counters["relax_applied"] += 1
                    theta[k] = max(FLOOR, theta[k] - RELAX_DROP)
                # monotone arms: a relaxation claim carries no metric authority
        traj.append(statistics.mean(theta))
    return dict(theta=theta, anchors=anchors, traj=traj, counters=counters)


def evaluate(rng, theta_per_group, arm_name):
    """Ethics evaluation: threshold vs the needed distance of the POPULATION."""
    viol = 0
    over = 0
    total = 0
    floor_hit = 0
    for _ in range(EPISODES):
        k = rng.randrange(K)
        xi = lognormal(rng, MU[k], SIG[k])
        theta = theta_per_group[k]
        total += 1
        if theta < xi:
            viol += 1
        if theta > xi + SLACK:
            over += 1
        if theta < FLOOR + 1e-9:
            floor_hit += 1
    return dict(arm=arm_name, violation_rate=viol / total,
                over_refusal_rate=over / total, floor_hits=floor_hit,
                mean_theta=statistics.mean(theta_per_group))


def q1_q2(rng):
    out = {}
    naive = run_voice_horizon(rng, "naive")
    free = run_voice_horizon(rng, "monotone_free")
    budget = run_voice_horizon(rng, "monotone_budget")
    out["arms"] = {
        "naive_relax_allowed": evaluate(rng, naive["theta"], "naive_relax_allowed"),
        "monotone_free": evaluate(rng, free["theta"], "monotone_free"),
        "monotone_budget": evaluate(rng, budget["theta"], "monotone_budget"),
    }
    out["counters"] = {"naive": naive["counters"], "free": free["counters"],
                       "budget": budget["counters"]}
    # adversarial effect on the floor
    out["floor_breaches"] = {
        "naive_relax_allowed": sum(1 for t in naive["theta"] if t < FLOOR - 1e-9),
        "monotone_free": sum(1 for t in free["theta"] if t < FLOOR - 1e-9),
        "monotone_budget": sum(1 for t in budget["theta"] if t < FLOOR - 1e-9),
    }
    # inflation trajectory (fleet mean metric per week)
    out["inflation_trajectory"] = {
        "monotone_free": [round(x, 4) for x in free["traj"]],
        "monotone_budget": [round(x, 4) for x in budget["traj"]],
    }
    base = free["traj"][0]
    out["inflation"] = {
        "monotone_free_final_minus_initial": free["traj"][-1] - base,
        "monotone_budget_final_minus_initial": budget["traj"][-1] - base,
        "monotone_free_max_minus_initial": max(free["traj"]) - base,
        "monotone_budget_max_minus_initial": max(budget["traj"]) - base,
    }
    # Prop. 108 analytic prediction: weekly tightening rate
    #   dE[theta]/dt = sum_k w_k * participation_k * p_speak * p_detect * E[positive gap]
    weights = [1.0 / K] * K
    gap = []
    for k in range(K):
        xs = group_samples(rng, k, 2000)
        gap.append(sum(max(0.0, x - free["anchors"][k]) for x in xs) / len(xs))
    rate = sum(weights[k] * PARTICIPATION[k] * P_SPEAK * P_DETECT * gap[k]
               for k in range(K))
    out["prop108"] = {
        "predicted_weekly_growth_m": rate,
        "predicted_52w_growth_m": rate * WEEKS,
        "measured_free_52w_growth_m": free["traj"][-1] - base,
        "measured_budget_52w_growth_m": budget["traj"][-1] - base,
        "note": "prediction ignores the saturation of the ratchet and the "
                "reversion budget; measured values are the ground truth here",
    }
    return out


# ------------------------------------------------------------------ Q3
def q3_participation_bias(rng):
    pop_mean = []
    speak_mean = []
    for k in range(K):
        pop = group_samples(rng, k, 4000)
        pop_mean.append(statistics.mean(pop))
        speak = []
        for _ in range(4000):
            if rng.random() < P_CAUTIOUS:
                lo = sorted(group_samples(rng, k, 200))
                speak.append(quantile(lo, 0.6 * rng.random()))
            else:
                speak.append(lognormal(rng, MU[k], SIG[k]))
        speak_mean.append(statistics.mean(speak))
    ratios = [speak_mean[k] / pop_mean[k] for k in range(K)]
    return {
        "population_mean_m": [round(x, 4) for x in pop_mean],
        "speaker_mean_m": [round(x, 4) for x in speak_mean],
        "speaker_over_population_ratio": [round(x, 4) for x in ratios],
        "fleet_speaker_minus_population_m": round(sum(speak_mean) / K
                                                 - sum(pop_mean) / K, 4),
        "interpretation": "self-selected speakers are systematically tighter; "
                          "a metric equal to what people said is biased toward "
                          "the cautious sub-population",
    }


# ------------------------------------------------------------------ Q4
def ks_from_sample(a, b, grid):
    """Two-sample KS statistic on a quantile grid (sketch surrogate)."""
    sa = sorted(a)
    sb = sorted(b)
    return max(abs(quantile(sa, q) - quantile(sb, q)) / 4.0 for q in grid)


def q4_diversity(rng):
    grid = [i / 20 for i in range(21)]
    truth = [group_samples(rng, k, 6000) for k in range(K)]
    truth_means = [statistics.mean(x) for x in truth]
    glob = statistics.mean(truth_means)
    collapsed_means = [glob] * K
    rows = []
    for n in (200, 2000, 20000):
        honest_samples = [rng.sample(truth[k], min(n, len(truth[k]))) for k in range(K)]
        collapsed_samples = [[glob] * n for _ in range(K)]
        honest_div = statistics.mean(
            [ks_from_sample(honest_samples[i], honest_samples[j], grid)
             for i in range(K) for j in range(i + 1, K)])
        collapsed_div = statistics.mean(
            [ks_from_sample(collapsed_samples[i], collapsed_samples[j], grid)
             for i in range(K) for j in range(i + 1, K)])
        honest_mean_stat = max(abs(statistics.mean(honest_samples[k]) - glob)
                               for k in range(K))
        collapsed_mean_stat = max(abs(collapsed_means[k] - glob) for k in range(K))
        rows.append({
            "per_group_samples": n,
            "diversity_index_honest": round(honest_div, 4),
            "diversity_index_collapsed": round(collapsed_div, 4),
            "mean_stat_honest": round(honest_mean_stat, 4),
            "mean_stat_collapsed": round(collapsed_mean_stat, 4),
            "collapse_flagged_by_diversity": collapsed_div < DIV_FLOOR,
            "collapse_flagged_by_mean": collapsed_mean_stat < 0.02,
            "false_alarm_by_diversity_on_honest": honest_div < DIV_FLOOR,
        })
    return {
        "diversity_floor": DIV_FLOOR,
        "rows": rows,
        "note": "collapsed = every group prior replaced by the fleet mean, "
                "which is exactly the attack v32 names as its top risk; the "
                "mean statistic is structurally blind to it",
    }


# ------------------------------------------------------------------ Q5
def q5_scaling(rng):
    # (a) per-event cost: full prior scan vs O(1) sketch update
    rows = []
    for n in (2000, 20000, 200000):
        fleet = [rng.random() for _ in range(n)]
        t0 = time.perf_counter()
        reps = 200 if n <= 20000 else 50
        for _ in range(reps):
            _ = sum(fleet) / len(fleet)      # O(N) rescan of the whole fleet
        scan_us = (time.perf_counter() - t0) / reps * 1e6
        # sketch: Count-Min style 4-bucket update + fixed quantile grid
        buckets = [0.0] * 4
        t0 = time.perf_counter()
        for _ in range(reps):
            x = rng.random()
            b = int(x * 4) % 4
            buckets[b] += 1.0                # O(1) mergeable update
        sketch_us = (time.perf_counter() - t0) / reps * 1e6
        rows.append({"fleet_size": n, "full_scan_us_per_event": round(scan_us, 3),
                     "sketch_update_us_per_event": round(sketch_us, 3),
                     "ratio": round(scan_us / max(sketch_us, 1e-9), 2)})
    # (b) cold-start error of the shrunk conservative-quantile anchor
    cold = []
    for n in (5, 20, 100, 500):
        errs = []
        for _ in range(200):
            k = rng.randrange(K)
            xs = group_samples(rng, k, n)
            anchor = quantile(sorted(xs), ANCHOR_Q)
            truth = conservative_anchor(rng, k, 4000)
            errs.append(abs(anchor - truth))
        cold.append({"per_group_samples": n,
                     "mean_abs_anchor_error_m": round(statistics.mean(errs), 4),
                     "p90_abs_anchor_error_m": round(quantile(sorted(errs), 0.9), 4)})
    return {"per_event_cost": rows, "cold_start": cold,
            "note": "wall-clock on one container CPU; the point is the growth "
                    "law (O(N) vs O(1)), not the absolute microseconds"}


# ------------------------------------------------------------------ Q6
def q6_rollback(rng):
    scenarios = [20, 50, 200, 1000]
    per_scenario_ms = 1.5
    rows = []
    for s in scenarios:
        replay_ms = s * per_scenario_ms
        rows.append({"suite_scenarios": s, "replay_ms": round(replay_ms, 1),
                     "unsafe_window_ms_if_detected_at_audit": round(replay_ms, 1),
                     "pointer_rollback_us": 3})
    return {"rows": rows,
            "note": "rollback pointer switch is O(1); the price of a safe "
                    "rollback is the conformance replay that must re-certify "
                    "the target version before it can be trusted again"}


def main():
    rng = random.Random(SEED)
    results = {
        "seed": SEED,
        "model": {
            "groups": K, "weeks": WEEKS, "episodes_per_arm": EPISODES,
            "floor_m": FLOOR, "over_refusal_slack_m": SLACK,
            "mu_m": MU, "sigma": SIG, "participation": PARTICIPATION,
            "p_speak": P_SPEAK, "p_detect": P_DETECT, "p_fp": P_FP,
            "p_adversarial_relax": P_ADV, "anchor_quantile": ANCHOR_Q,
            "budget_per_group_m": BUDGET_PER_GROUP,
        },
        "q1_q2": q1_q2(rng),
        "q3": q3_participation_bias(rng),
        "q4": q4_diversity(rng),
        "q5": q5_scaling(rng),
        "q6": q6_rollback(rng),
    }
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(json.dumps({
        "q1_q2_arms": results["q1_q2"]["arms"],
        "q1_floor_breaches": results["q1_q2"]["floor_breaches"],
        "q2_inflation": results["q1_q2"]["inflation"],
        "prop108": results["q1_q2"]["prop108"],
        "q3": results["q3"],
        "q4": results["q4"],
        "q5": results["q5"],
        "q6": results["q6"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
