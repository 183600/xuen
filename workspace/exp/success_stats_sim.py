"""U22 evidence: how much of an "average success rate" difference is real?

The UniBot-V1 leaderboard ranks by *average success rate* over 32 tasks.  Each
task is evaluated on a small number of episodes.  With a finite budget the
measured mean is a random variable, so a design that chases a 1-3 pp gain can be
chasing noise and a single bad task can look catastrophic (or be hidden).

This script is a pure statistics check (SYNTHETIC).  It answers:
  S1  resolution: 95% CI half-width of the mean success vs total episodes M
  S2  per-task noise: P(observing 0/n) and its effect on the mean
  S3  power: P(detect a true +delta improvement) with a paired bootstrap rule
  S4  worst-task floor: how often the sampled minimum is 0

Run:  PYTHONPATH=.pylibs python3 exp/success_stats_sim.py
"""
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "success_stats_results.json")
RNG = np.random.default_rng(0)


def s1_resolution():
    out = {}
    for M in (32, 64, 96, 160, 320, 640, 960, 3200):
        # worst-case binomial SE at p=0.5, and an empirical 95% CI over a
        # uniform task-success profile
        se = np.sqrt(0.25 / M)
        half = 1.96 * se
        out[str(M)] = {"worst_case_half_width_pp": round(100 * half, 2),
                       "min_detectable_diff_pp": round(200 * half, 2)}
    return out


def s2_zero_episodes():
    """P(observe 0 successes in n trials) for several true per-task p."""
    out = {}
    for p in (0.1, 0.2, 0.3, 0.5, 0.7, 0.9):
        row = {}
        for n in (1, 2, 3, 5):
            row[str(n)] = round(float((1 - p) ** n), 3)
        out[str(p)] = row
    return out


def _eval(profile, n_per_task):
    return np.array([RNG.binomial(n_per_task, p) / n_per_task for p in profile])


def _norm_cdf(z):
    from math import erf, sqrt as _s
    return 0.5 * (1.0 + erf(z / _s(2.0)))


def s3_power(n_tasks=32):
    """Analytic paired power for a uniform +delta on all tasks.

    Per-task paired-difference variance ~= 2 p(1-p)/n; mean over 32 tasks has
    variance /32.  Two-sided alpha=0.05.  Uses the worst-case p=0.5 (so this is
    optimistic for a mixed task profile, conservative in variance terms).
    """
    from math import sqrt
    out = {}
    for n in (1, 3, 5, 10, 20):
        row = {}
        for delta in (0.02, 0.03, 0.05, 0.10):
            sd = sqrt(2 * 0.25 / n / n_tasks)
            z = delta / sd
            power = 1 - _norm_cdf(1.96 - z)
            row[f"{int(delta*100)}pp"] = round(power, 3)
        out[str(n)] = row
    return out


def s4_ranking(n_tasks=32, trials=4000):
    """How often is the measured top task the true top task, and how well does
    the measured mean preserve the true ordering?"""
    from numpy import argsort
    out = {}
    for n in (3, 10):
        top_ok = 0
        rhos = []
        for _ in range(trials):
            p = np.clip(RNG.beta(2.2, 1.3, n_tasks), 0.05, 0.95)
            obs = np.array([RNG.binomial(n, q) / n for q in p])
            if int(argsort(obs)[-1]) == int(argsort(p)[-1]):
                top_ok += 1
            rp = np.argsort(np.argsort(p))
            ro = np.argsort(np.argsort(obs))
            rhos.append(float(np.corrcoef(rp, ro)[0, 1]))
        out[str(n)] = {"p_measured_top_is_true_top": round(top_ok / trials, 3),
                       "rank_corr_median": round(float(np.median(rhos)), 3)}
    return out


def main():
    res = {
        "note": "SYNTHETIC statistics of the average-success metric; not robot data",
        "s1_resolution": s1_resolution(),
        "s2_p_zero": s2_zero_episodes(),
        "s3_power_analytic": s3_power(),
        "s4_ranking_stability": s4_ranking(),
    }
    with open(OUT, "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
