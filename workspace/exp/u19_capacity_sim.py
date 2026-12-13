#!/usr/bin/env python3
"""U19 capacity-accounting mechanism check (round 19).

NOT benchmark evidence.  Isolates two questions raised by this round's two
inspiration words (robot foundation models / edge computing):

ACB -- "anytime compute off the critical path".
    The official README (§6) records per-step latency *and its variability*
    as a credibility signal, so an adaptive scheme that blocks on a heavy
    inference step buys success at the cost of a latency spike.  Question:
    if deep (best-of-N + extra MBTO) compute is moved OFF the measured call
    and run as an anytime background job during the inter-call window, how
    much of the deep-tier success survives while returned latency stays at
    the fast/standard tier with low variance?

GTP -- "guarded transfer for a small edge foundation model".
    With >=200 official external datasets available for co-training, the
    edge model has finite capacity and external data can transfer
    negatively.  Question: does a one-sided lower-confidence-bound gate at
    capability-group granularity avoid the worst-axis regression that
    "include everything" incurs, and how many matched episodes does it need?

Both are declared generative models with a fixed seed; pure Python only.
"""
import json
import math
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED = 0


# --------------------------------------------------------------------------
# ACB: pipelined anytime compute
# --------------------------------------------------------------------------
# Tiers: 0 = early-exit head, 1 = full backbone (standard), 2 = deep
# (best-of-N + extended MBTO).  Latency in ms (declared, not measured).
LAT = {0: 45.0, 1: 95.0, 2: 210.0}
JIT = {0: 1.5, 1: 3.0, 2: 6.0}            # per-tier latency sd (ms)
# Per-critical-decision success probability given (effective tier, required tier).
# required tier 1: standard suffices; required tier 2: only deep suffices.
P_SUCC = {
    (0, 1): 0.72, (1, 1): 0.97, (2, 1): 0.97,
    (0, 2): 0.45, (1, 2): 0.72, (2, 2): 0.97,
}


def episode_acb(rng, policy, q=0.0, recall=0.85):
    """Return (success, [per-call latencies])."""
    T = 200                                     # get_action calls / episode
    ncrit = rng.choices([3, 4, 5, 6], weights=[.20, .35, .30, .15])[0]
    crit = set(rng.sample(range(T), ncrit))
    lat_tier = [0] * T                          # non-critical calls stay fast
    succ = 1.0
    for t in crit:
        req = 2 if rng.random() < 0.40 else 1   # what the decision needs
        if policy == "fast":
            eff, lt = 0, 0
        elif policy == "std":
            eff, lt = 1, 1
        elif policy == "deep_block":
            eff, lt = 2, 2
        elif policy == "adapt_block":
            eff = 2 if rng.random() < recall else 1
            lt = eff
        elif policy == "pipe":
            # std always suffices for required=1; deep quality is available at
            # required=2 only with prefetch hit probability q.  The deep job
            # runs OFF the measured call path, so returned latency is std.
            eff = 1 if req == 1 else (2 if rng.random() < q else 1)
            lt = 1
        elif policy == "oracle":
            eff, lt = req, req
        else:
            raise ValueError(policy)
        lat_tier[t] = lt
        succ *= P_SUCC[(eff, req)]
    lat = [LAT[lat_tier[t]] + rng.gauss(0.0, JIT[lat_tier[t]]) for t in range(T)]
    return (rng.random() < succ), lat


def stats(xs):
    n = len(xs)
    m = sum(xs) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))
    s = sorted(xs)
    p99 = s[min(n - 1, int(math.ceil(0.99 * n)) - 1)]
    return m, sd, p99


def run_acb():
    n_ep = 4000
    rows = {}
    rng = random.Random(SEED)
    for policy in ["fast", "std", "deep_block", "adapt_block", "oracle"]:
        wins = 0
        lat = []
        for _ in range(n_ep):
            ok, ls = episode_acb(rng, policy)
            wins += ok
            lat.extend(ls)
        m, sd, p99 = stats(lat)
        rows[policy] = {"success": wins / n_ep, "lat_mean": m,
                        "lat_sd": sd, "lat_cv": sd / m, "lat_p99": p99}
    # pipelined anytime: success vs prefetch hit rate q; latency flat at std.
    for q in [0.3, 0.5, 0.7, 0.9, 1.0]:
        wins = 0
        lat = []
        for _ in range(n_ep):
            ok, ls = episode_acb(rng, "pipe", q=q)
            wins += ok
            lat.extend(ls)
        m, sd, p99 = stats(lat)
        rows[f"pipe_q{q:.1f}"] = {"success": wins / n_ep, "lat_mean": m,
                                  "lat_sd": sd, "lat_cv": sd / m, "lat_p99": p99}
    return rows


# --------------------------------------------------------------------------
# GTP: guarded transfer selection
# --------------------------------------------------------------------------
# Six capability groups; true transfer effect in pp on the matched dev set.
TRUE_DELTA = {"insert": +6.0, "deform": +4.0, "articulated": -5.0,
              "long_horizon": +2.0, "tooluse": +1.0, "clean": +3.0}


def se_pp(n, p=0.5, rho=0.5):
    """SE (pp) of a paired success-rate difference with n matched episodes."""
    return 100.0 * math.sqrt(2.0 * (1.0 - rho) * p * (1.0 - p) / n)


def gate_included(delta_hat, se, z=1.2816):
    return (delta_hat - z * se) > 0.0


def run_gtp(n_ep=16000, n_eval=(100, 200, 400, 800), seeds=400):
    groups = list(TRUE_DELTA)
    out = {}

    # Policy-level comparison at a fixed eval size.
    n = 400
    se = se_pp(n)
    agg = {pol: {"mean_delta": 0.0, "worst_group": 0.0, "harmful": 0.0}
           for pol in ["all", "none", "lcb", "oracle"]}
    rng = random.Random(SEED)
    for _ in range(seeds):
        d_hat = {g: TRUE_DELTA[g] + rng.gauss(0, se) for g in groups}
        inc = {
            "all": set(groups),
            "none": set(),
            "lcb": {g for g in groups if gate_included(d_hat[g], se)},
            "oracle": {g for g in groups if TRUE_DELTA[g] > 0},
        }
        for pol, chosen in inc.items():
            eff = [TRUE_DELTA[g] for g in chosen] or [0.0]
            agg[pol]["mean_delta"] += sum(eff) / len(groups)
            agg[pol]["worst_group"] += min(eff)
            agg[pol]["harmful"] += int("articulated" in chosen)
    for pol in agg:
        for k in agg[pol]:
            agg[pol][k] /= seeds
    out["policy_table"] = agg

    # Power / false-include vs matched-episode budget (group granularity).
    rng = random.Random(SEED)
    sweep = {}
    for n in n_eval:
        se = se_pp(n)
        power = {g: 0 for g in groups}
        fpr = 0
        for _ in range(seeds):
            d_hat = {g: TRUE_DELTA[g] + rng.gauss(0, se) for g in groups}
            chosen = {g for g in groups if gate_included(d_hat[g], se)}
            for g in groups:
                if TRUE_DELTA[g] > 0 and g in chosen:
                    power[g] += 1
            if "articulated" in chosen:
                fpr += 1
        sweep[n] = {
            "se_pp": se,
            "power_pos": {g: power[g] / seeds for g in groups if TRUE_DELTA[g] > 0},
            "fpr_harmful": fpr / seeds,
        }
    out["n_sweep"] = sweep
    out["true_delta"] = TRUE_DELTA
    return out


def main():
    acb = run_acb()
    gtp = run_gtp()
    result = {"seed": SEED, "acb": acb, "gtp": gtp}
    (HERE / "u19_capacity_results.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False))

    lines = []
    lines.append("== ACB: anytime compute off the critical path (declared model) ==")
    lines.append(f"{'policy':<14}{'succ':>8}{'lat_mean':>10}{'lat_sd':>8}"
                 f"{'lat_cv':>8}{'lat_p99':>9}")
    for pol in ["fast", "std", "deep_block", "adapt_block", "oracle",
                "pipe_q0.3", "pipe_q0.5", "pipe_q0.7", "pipe_q0.9", "pipe_q1.0"]:
        r = acb[pol]
        lines.append(f"{pol:<14}{r['success']*100:7.1f}%{r['lat_mean']:9.1f}"
                     f"{r['lat_sd']:8.1f}{r['lat_cv']:8.2f}{r['lat_p99']:9.1f}")
    lines.append("")
    lines.append("== GTP: guarded transfer selection (6 capability groups, pp) ==")
    lines.append(f"true deltas: {gtp['true_delta']}")
    lines.append(f"{'policy':<8}{'mean_delta':>12}{'worst_group':>13}{'P(harm)':>10}")
    for pol in ["all", "none", "lcb", "oracle"]:
        r = gtp["policy_table"][pol]
        lines.append(f"{pol:<8}{r['mean_delta']:+11.2f}{r['worst_group']:+13.2f}"
                     f"{r['harmful']*100:9.1f}%")
    lines.append("")
    lines.append("LCB gate power / harmful-include vs matched-episode budget:")
    lines.append(f"{'n':>5}{'se_pp':>8}{'power+6':>10}{'power+4':>10}"
                 f"{'power+3':>10}{'FPR(-5)':>10}")
    for nstr, r in gtp["n_sweep"].items():
        p = r["power_pos"]
        lines.append(f"{nstr:>5}{r['se_pp']:8.2f}{p['insert']:10.2f}"
                     f"{p['deform']:10.2f}{p['clean']:10.2f}{r['fpr_harmful']:10.2f}")
    text = "\n".join(lines) + "\n"
    (HERE / "u19_capacity_results.txt").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
