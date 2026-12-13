#!/usr/bin/env python3
"""U20 toy mechanism check (stdlib only, NOT a benchmark, NOT robot evidence).

Inspiration words of the round: iterative validation / model quantization.

This script checks two *design* claims of U20 only, and bounds their risk:

  A. Sequential gate statistics.  Compare three ways to decide a gate
     "treatment gain >= delta" against a *known* baseline rate:
       - FIXED : pre-register n from a one-sample power calc, test once
       - SPRT  : anytime-valid Bernoulli likelihood-ratio test (Ville bound)
       - NAIVE : re-test every m episodes with a fixed alpha (no spending)
     We report type-I error, power, mean episodes, and undecided/truncation.
     The point is *not* a UniBot success rate; it is the operating
     characteristics that decide whether the validation loop is honest.

  B. Quantization precision floor.  A deliberately simple error-propagation
     model from relative depth noise (a proxy for INT8 / mixed / FP16) to
     object-pose translation error to 3-D place error.  We compute, per
     observable-overlap n_eff, the *break-even* relative depth error delta*
     at which P(place error > 20 mm) = 5%, and the exceedance probability of
     three illustrative quantization configs.  Constants are stated and are
     placeholders to be measured by E47; no VLA was quantized here.

Run: python3 exp/u20_iterverify_quant_sim.py [--out <json>]
"""
import argparse
import json
import math
import random


# --------------------------------------------------------------------------
# small normal helpers (stdlib only)
# --------------------------------------------------------------------------
def norm_cdf(z):
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def norm_ppf(p):
    lo, hi = -12.0, 12.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if norm_cdf(mid) < p:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def chi3_sf(x):
    """P(chi-square with 3 dof > x) for x >= 0 (closed form)."""
    if x <= 0.0:
        return 1.0
    s = math.sqrt(x / 2.0)
    return math.erfc(s) + math.sqrt(2.0 * x / math.pi) * math.exp(-x / 2.0)


# --------------------------------------------------------------------------
# A. sequential gate operating characteristics
# --------------------------------------------------------------------------
def fixed_n_size(c, delta, alpha, power):
    """One-sample one-sided test of H0: p=c, target power at p=c+delta."""
    p1 = c + delta
    z_a = norm_ppf(1.0 - alpha)
    z_b = norm_ppf(power)
    num = z_a * math.sqrt(c * (1.0 - c)) + z_b * math.sqrt(p1 * (1.0 - p1))
    return int(math.ceil((num / delta) ** 2))


def simulate_fixed(c, delta, alpha, n, truth, trials, rng):
    zc = norm_ppf(1.0 - alpha)
    se = math.sqrt(c * (1.0 - c) / n)
    thr = c + zc * se
    rej = 0
    for _ in range(trials):
        k = sum(1 for _ in range(n) if rng.random() < truth)
        if k / n > thr:
            rej += 1
    return rej / trials


def simulate_sprt(c, delta, alpha, beta, truth, trials, rng, cap=400):
    p0 = c
    p1 = c + delta
    a = math.log((1.0 - beta) / alpha)   # accept H1 above this
    b = math.log(beta / (1.0 - alpha))   # accept H0 below this
    l1 = math.log(p1 / p0)
    l0 = math.log((1.0 - p1) / (1.0 - p0))
    hit1 = hit0 = trunc = 0
    total_n = 0
    for _ in range(trials):
        llr = 0.0
        n = 0
        while n < cap:
            n += 1
            x = 1 if rng.random() < truth else 0
            llr += l1 if x else l0
            if llr >= a:
                hit1 += 1
                break
            if llr <= b:
                hit0 += 1
                break
        else:
            trunc += 1
        total_n += n
    return {
        "type1_or_power": hit1 / trials,
        "accept_h0": hit0 / trials,
        "truncated": trunc / trials,
        "mean_n": total_n / trials,
    }


def simulate_naive(c, delta, alpha, n, step, truth, trials, rng, cap=400):
    """Re-test with fixed alpha every `step` episodes; stop on first reject."""
    zc = norm_ppf(1.0 - alpha)
    n_max = min(n, cap)
    rej = 0
    total_n = 0
    for _ in range(trials):
        k = 0
        t = 0
        rejected = False
        while t < n_max:
            t += 1
            if rng.random() < truth:
                k += 1
            if t % step == 0:
                se = math.sqrt(c * (1.0 - c) / t)
                if (k / t - c) / se > zc:
                    rejected = True
                    break
        total_n += t
        rej += 1 if rejected else 0
    return {"type1_or_power": rej / trials, "mean_n": total_n / trials}


def part_a(rng, trials=20000):
    c = 0.60
    alpha = 0.10            # matches "90% Wilson lower bound > 0"
    beta = 0.20
    delta = 0.08            # design effect: an 8 pp gate (2x the 4 pp ask)
    n_fixed = fixed_n_size(c, delta, alpha, 1.0 - beta)
    truths = [0.0, 0.04, 0.08, 0.12]
    out = {
        "design": {"baseline_c": c, "delta_design": delta,
                   "alpha": alpha, "beta": beta, "fixed_n": n_fixed},
        "fixed": {}, "sprt": {}, "naive_step10": {},
    }
    for t in truths:
        key = f"{t:.2f}"
        out["fixed"][key] = {"type1_or_power": simulate_fixed(
            c, delta, alpha, n_fixed, c + t, trials, rng)}
        out["sprt"][key] = simulate_sprt(
            c, delta, alpha, beta, c + t, trials, rng)
        out["naive_step10"][key] = simulate_naive(
            c, delta, alpha, n_fixed, 10, c + t, trials, rng)
    return out


# --------------------------------------------------------------------------
# B. quantization -> pose -> place error (toy budget model)
# --------------------------------------------------------------------------
def place_exceed(rng_mm, delta_rel, n_eff, s_prior=4.0, s_cal=2.0,
                 s_ctrl=3.0, budget=20.0):
    """P(||place error||_2 > budget mm) under an isotropic 3-D error model."""
    s_point = rng_mm * delta_rel                 # mm, along-ray depth error
    s_T = math.sqrt(s_point ** 2 / n_eff + s_prior ** 2)
    s_place = math.sqrt(s_T ** 2 + s_cal ** 2 + s_ctrl ** 2)
    return chi3_sf((budget / s_place) ** 2), s_place


def break_even_delta(n_eff, rng_mm, s_prior=4.0, s_cal=2.0, s_ctrl=3.0,
                     budget=20.0, p=0.05):
    # largest delta_rel with P(exceed) <= p  <=>  sigma_place <= budget/k
    # solve chi3_sf((budget/s_place)^2) = p  for s_place, then delta.
    lo, hi = 0.05, budget
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if chi3_sf((budget / mid) ** 2) > p:   # sf is increasing in sigma
            hi = mid
        else:
            lo = mid
    s_place_max = 0.5 * (lo + hi)
    inner = s_place_max ** 2 - (s_prior ** 2 + s_cal ** 2 + s_ctrl ** 2)
    if inner <= 0:
        return 0.0, s_place_max
    s_point_max = math.sqrt(inner * n_eff)
    return s_point_max / rng_mm, s_place_max


def part_b():
    rng_mm = 700.0                     # working range 0.70 m
    n_effs = [4, 9, 16, 25, 49, 100, 225]
    configs = {                        # illustrative relative depth noise
        "INT8_all_2p5": 0.025,
        "W8A16_geo_0p8": 0.008,
        "FP16_geo_0p3": 0.003,
    }
    rows = []
    for n in n_effs:
        d_star, s_max = break_even_delta(n, rng_mm)
        row = {"n_eff": n, "delta_star_pct": round(100.0 * d_star, 3),
               "sigma_place_at_star_mm": round(s_max, 3)}
        for name, d in configs.items():
            pe, sp = place_exceed(rng_mm, d, n)
            row[name] = {"exceed_pct": round(100.0 * pe, 3),
                         "sigma_place_mm": round(sp, 3)}
        rows.append(row)
    return {
        "assumptions": {
            "range_mm": rng_mm, "sigma_prior_mm": 4.0, "sigma_cal_mm": 2.0,
            "sigma_ctrl_mm": 3.0, "place_budget_mm": 20.0,
            "note": ("toy isotropic model; constants are placeholders to be "
                     "measured by E47, not measured VLA values"),
        },
        "delta_rel_configs": configs,
        "rows": rows,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="exp/u20_iterverify_quant_sim_results.json")
    args = ap.parse_args()
    rng = random.Random(20261213)
    out = {
        "note": ("toy mechanism check only; no UniBot success-rate or "
                 "real-quantization claim"),
        "A_sequential_gate": part_a(rng),
        "B_quant_precision_floor": part_b(),
    }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
