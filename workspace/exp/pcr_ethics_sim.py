#!/usr/bin/env python3
"""U19 PCR-ETHICS toy mechanism check (stdlib only, NOT a benchmark).

Inspiration words of the round: point-cloud registration (PCR), ethics review.
This script only tests whether two design claims are internally coherent and
where their boundaries are. It produces no success-rate evidence for UniBot.

  E1  geometry-conditioned safety envelope: fixed vs uncertainty-adaptive
      margin when registration covariance is well/under/over calibrated.
  E2  conformal safety margin: global quantile vs texture-stratified buckets
      on a mixture of easy (textured) and hard (textureless/reflective) objects.
  E3  symmetry-aware multi-hypothesis registration vs naive unimodal snap,
      for k-fold symmetric objects with a distinguishing feature.

Run: python3 pcr_ethics_sim.py [--out pcr_ethics_sim_results.json]
"""
import argparse
import json
import math
import random

EPS = 1e-12
Z = 1.6448536269514722  # one-sided 95%


def mean(xs):
    return sum(xs) / max(1, len(xs))


def quantile_sorted(xs, p):
    n = len(xs)
    if n == 0:
        return float("nan")
    if n == 1:
        return xs[0]
    idx = p * (n - 1)
    lo = int(math.floor(idx))
    hi = min(lo + 1, n - 1)
    return xs[lo] * (1 - (idx - lo)) + xs[hi] * (idx - lo)


def quantile(xs, p):
    return quantile_sorted(sorted(xs), p)


# ------------------------------------------------------------------ E1
def sample_episode(rng, hard_p=0.20, s_easy=0.006, s_hard=0.026):
    """Signed lateral registration error (m) and the object's texture class."""
    hard = rng.random() < hard_p
    s = s_hard if hard else s_easy
    # Student-t-like heavy tail via a variance mixture (registration outright
    # failures are rare but non-negligible).
    scale = s * (1.0 if rng.random() > 0.03 else 3.0)
    return rng.gauss(0.0, scale), hard, s


def success_prob(m):
    """A larger standoff margin costs reachability; toy monotone law."""
    return math.exp(-m / 0.14)


def e1_envelope(trials=40000, seed=7):
    rng = random.Random(seed)
    d_safe = 0.0  # everything measured relative to the required safe clearance
    policies = {
        "fixed_20mm": lambda sig_hat: 0.020,
        "fixed_60mm": lambda sig_hat: 0.060,
        "adaptive_2sigma": lambda sig_hat: 2.0 * sig_hat,
        "adaptive_2.5sigma": lambda sig_hat: 2.5 * sig_hat,
    }
    # sigma-hat calibration regimes: multiplier rho applied to the true sigma
    regimes = {"well_calibrated": 1.0, "under_confident": 0.5, "over_confident": 2.0}
    out = {}
    for rname, rho in regimes.items():
        cond = {p: {"viol": 0, "succ": 0.0, "mean_m": 0.0} for p in policies}
        cond["oracle_2sigma"] = {"viol": 0, "succ": 0.0, "mean_m": 0.0}
        for _ in range(trials):
            delta, _hard, s_true = sample_episode(rng)
            sig_hat = rho * s_true * math.exp(rng.gauss(0.0, 0.25))
            for name, pol in policies.items():
                m = pol(sig_hat)
                viol = 1 if abs(delta) > m else 0
                cond[name]["viol"] += viol
                cond[name]["succ"] += success_prob(m)
                cond[name]["mean_m"] += m
            m = 2.0 * s_true  # oracle knows the true episode sigma
            cond["oracle_2sigma"]["viol"] += 1 if abs(delta) > m else 0
            cond["oracle_2sigma"]["succ"] += success_prob(m)
            cond["oracle_2sigma"]["mean_m"] += m
        for name in cond:
            cond[name]["violation_rate"] = cond[name]["viol"] / trials
            cond[name]["mean_success"] = cond[name]["succ"] / trials
            cond[name]["mean_margin_mm"] = 1000.0 * cond[name]["mean_m"] / trials
        out[rname] = cond
    return out


# ------------------------------------------------------------------ E2
def e2_conformal(trials=40000, cal=8000, alpha=0.10, seed=11):
    rng = random.Random(seed)
    calib = []
    for _ in range(cal):
        delta, hard, _ = sample_episode(rng)
        calib.append((abs(delta), hard))
    test = []
    for _ in range(trials):
        delta, hard, _ = sample_episode(rng)
        test.append((abs(delta), hard))

    q = 1.0 - alpha
    # split conformal quantile: ceil((n+1)(1-alpha))/n index, clipped
    def conf_q(scores):
        ss = sorted(scores)
        n = len(ss)
        rank = min(n - 1, int(math.ceil((n + 1) * q)) - 1)
        return ss[max(0, rank)]

    global_m = conf_q([s for s, _ in calib])
    easy_m = conf_q([s for s, h in calib if not h])
    hard_m = conf_q([s for s, h in calib if h])

    def cover(mask, m):
        sel = [s for s, h in test if mask(h)]
        return (sum(1 for s in sel if s <= m) / len(sel), len(sel), m)

    # joint coverage of the stratified rule
    strat_cover = []
    for s, h in test:
        m = hard_m if h else easy_m
        strat_cover.append(s <= m)
    return {
        "alpha": alpha,
        "global_margin_mm": 1000 * global_m,
        "easy_margin_mm": 1000 * easy_m,
        "hard_margin_mm": 1000 * hard_m,
        "coverage_global_on_easy": cover(lambda h: not h, global_m)[0],
        "coverage_global_on_hard": cover(lambda h: h, global_m)[0],
        "coverage_strat_on_easy": cover(lambda h: not h, easy_m)[0],
        "coverage_strat_on_hard": cover(lambda h: h, hard_m)[0],
        "coverage_strat_overall": mean([1.0 if c else 0.0 for c in strat_cover]),
        "n_hard_test": cover(lambda h: h, global_m)[1],
        "conservatism_easy_mm": 1000 * (global_m - easy_m),
    }


# ------------------------------------------------------------------ E3
def e3_symmetry(trials=40000, seed=23):
    rng = random.Random(seed)
    out = {}
    for k in (1, 2, 4):
        for p_feat in (0.55, 0.75):
            naive_ok = mh_ok = 0
            naive_err = mh_err = 0.0
            for _ in range(trials):
                true_mode = rng.randrange(k)
                # naive unimodal registration snaps to a uniformly random
                # symmetry-equivalent mode (the dominant ICP basin).
                naive_pick = rng.randrange(k)
                naive_ok += naive_pick == true_mode
                # rotation error in units of symmetry step (1 if wrong)
                naive_err += 1.0 if naive_pick != true_mode else 0.0
                # multi-hypothesis: verify each of the k candidates with a
                # distinguishing feature; if the feature is visible, the
                # correct mode is selected, else fall back to random.
                if rng.random() < p_feat:
                    mh_pick = true_mode
                else:
                    mh_pick = rng.randrange(k)
                mh_ok += mh_pick == true_mode
                mh_err += 1.0 if mh_pick != true_mode else 0.0
            out[f"k={k},p_feat={p_feat}"] = {
                "naive_correct": naive_ok / trials,
                "multi_hypothesis_correct": mh_ok / trials,
                "naive_mean_mode_error": naive_err / trials,
                "multi_hypothesis_mean_mode_error": mh_err / trials,
            }
    # aggregate over k=4, p_feat=0.75 for the headline
    key = "k=4,p_feat=0.75"
    out["headline"] = out[key]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="pcr_ethics_sim_results.json")
    args = ap.parse_args()
    res = {
        "note": "toy mechanism check only; no UniBot success-rate claim",
        "E1_envelope": e1_envelope(),
        "E2_conformal": e2_conformal(),
        "E3_symmetry": e3_symmetry(),
    }
    with open(args.out, "w") as f:
        json.dump(res, f, indent=2, ensure_ascii=False)
    # compact stdout
    print(json.dumps({k: (v if k == "note" else "see " + args.out)
                      for k, v in res.items()}, ensure_ascii=False))
    e1 = res["E1_envelope"]
    for r in e1:
        print(r, {p: (round(e1[r][p]["violation_rate"], 4),
                      round(e1[r][p]["mean_success"], 4),
                      round(e1[r][p]["mean_margin_mm"], 1)) for p in e1[r]})
    print("E2", res["E2_conformal"])
    print("E3", res["E3_symmetry"]["headline"])


if __name__ == "__main__":
    main()
