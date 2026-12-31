#!/usr/bin/env python3
"""BCSR-DFV (Round 1): Benchmark-Calibrated Success-Rate Flow for DFV-R.

Inspiration words: benchmarking (基准测试) + success rate (成功率).

Adds three modules on top of DFV-R:
  1. StratifiedSuccessBenchmark: frozen multi-stratum protocol, stratified
     weighted success estimator, Wilson CI, Neyman/active sample allocation,
     and a standardized benchmark score (weighted + tail strata).
  2. SuccessCalibrator: reliability-diagram calibration (histogram binning)
     of the learned success head, with ECE / Brier diagnostics.
  3. SuccessGatedFlowSelector: generates K flow candidates, scores each with
     calibrated success predictor, selects by lower-confidence-bound-gated
     success probability; plus benchmark-driven curriculum allocation.

Pure stdlib, deterministic. Run:
  python3 dfv_bcsr_r1.py --mode all --seed 20261230
"""
from __future__ import annotations

import argparse
import math
import random
from typing import Dict, List, Tuple

SEED = 20261230
Z95 = 1.959963984540054

# ---------------------------------------------------------------------------
# Stratified benchmark suite: 8 strata = 4 difficulty/dynamics regimes + tail
# columns: name, task weight, DFV-R true success prob, curriculum scale
# ---------------------------------------------------------------------------
STRATA = [
    ("easy_static",        0.20, 0.90,  50.0),
    ("easy_dynamic",       0.15, 0.80,  70.0),
    ("nominal_static",     0.20, 0.84,  90.0),
    ("nominal_dynamic",    0.15, 0.72, 110.0),
    ("hard_static",        0.12, 0.68, 140.0),
    ("hard_dynamic",       0.08, 0.56, 180.0),
    ("tail_semantic",      0.06, 0.50, 220.0),
    ("cross_embodiment",   0.04, 0.46, 260.0),
]
S = len(STRATA)
WEIGHTS = [s[1] for s in STRATA]
P_DFVR = [s[2] for s in STRATA]
TAIL_IDX = [5, 6, 7]
# benchmark score mixes overall weighted success and the 3 tail strata
BENCH_W = 0.70


def weighted_score(p: List[float]) -> float:
    return sum(w * x for w, x in zip(WEIGHTS, p))


def tail_score(p: List[float]) -> float:
    return sum(p[i] for i in TAIL_IDX) / len(TAIL_IDX)


def bench_score(p: List[float]) -> float:
    return BENCH_W * weighted_score(p) + (1 - BENCH_W) * tail_score(p)


# linear benchmark coefficients c_s such that bench_score = sum c_s p_s
def bench_coeffs() -> List[float]:
    c = [BENCH_W * w for w in WEIGHTS]
    for i in TAIL_IDX:
        c[i] += (1 - BENCH_W) / len(TAIL_IDX)
    return c


def wilson_interval(k: int, n: int, z: float = Z95) -> Tuple[float, float]:
    if n == 0:
        return 0.0, 1.0
    p = k / n
    den = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, centre - half), min(1.0, centre + half)


def stratified_ci(p_hat: List[float], n: List[float], z: float = Z95,
                  coeffs: List[float] | None = None) -> Tuple[float, float, float]:
    """CI for a linear contrast sum_s coeff_s * p_hat_s with coeff sum=1."""
    if coeffs is None:
        coeffs = WEIGHTS
    est = sum(c * p for c, p in zip(coeffs, p_hat))
    var = sum((c * c) * p * (1 - p) / max(n_s, 1)
              for c, p, n_s in zip(coeffs, p_hat, n))
    se = math.sqrt(max(var, 1e-12))
    return est, max(0.0, est - z * se), min(1.0, est + z * se), se


# ---------------------------------------------------------------------------
# 1. Sample allocation strategies for the stratified benchmark
# ---------------------------------------------------------------------------
def neyman_pilot_alloc(N: int, p: List[float], pilot: int = 60,
                       seed: int = SEED) -> List[int]:
    rng = random.Random(seed)
    n = [pilot] * S
    if sum(n) >= N:
        return [max(1, N // S)] * S
    p_hat = [0.5] * S
    for s in range(S):
        # pilot estimate with mild prior toward true difficulty
        k = sum(1 for _ in range(pilot) if rng.random() < p[s])
        p_hat[s] = (k + 1.0) / (pilot + 2.0)
    var = [w * math.sqrt(max(ph * (1 - ph), 1e-4))
           for w, ph in zip(WEIGHTS, p_hat)]
    tot = sum(var)
    rem = N - sum(n)
    for s in range(S):
        n[s] += int(round(rem * var[s] / tot))
    # fix rounding differences
    while sum(n) < N:
        n[max(range(S), key=lambda i: var[i])] += 1
    while sum(n) > N:
        s = max(range(S), key=lambda i: n[i])
        n[s] -= 1
    return n


def active_alloc(N: int, p: List[float], seed: int = SEED) -> List[int]:
    """Sequential Neyman: each trial goes to the stratum with largest
    marginal variance reduction for the benchmark contrast."""
    rng = random.Random(seed)
    coeff = bench_coeffs()
    n = [0] * S
    k = [0] * S
    # deterministic warm start: one trial each
    for s in range(S):
        n[s] = 1
        k[s] = 1 if rng.random() < p[s] else 0
    for _ in range(N - S):
        best_s, best_gain = 0, -1.0
        for s in range(S):
            phat = (k[s] + 1.0) / (n[s] + 2.0)
            # marginal reduction of Var(c_s phat_s) from n_s -> n_s+1
            gain = (coeff[s] ** 2) * phat * (1 - phat) / (n[s] * (n[s] + 1.0))
            if gain > best_gain:
                best_gain, best_s = gain, s
        s = best_s
        n[s] += 1
        if rng.random() < p[s]:
            k[s] += 1
    return n


def eval_allocation(strategy: str, N: int, reps: int = 200,
                    seed: int = SEED) -> Dict[str, float]:
    rng = random.Random(seed)
    coeff = bench_coeffs()
    true_b = sum(c * p for c, p in zip(coeff, P_DFVR))
    errs, widths, covers = [], [], []
    for r in range(reps):
        if strategy == "uniform":
            n = [N // S] * S
        elif strategy == "proportional":
            n = [max(1, int(round(N * w))) for w in WEIGHTS]
            while sum(n) < N:
                n[WEIGHTS.index(max(WEIGHTS))] += 1
            while sum(n) > N:
                n[n.index(max(n))] -= 1
        elif strategy == "neyman":
            n = neyman_pilot_alloc(N, P_DFVR, seed=seed + 17 * r)
        elif strategy == "active":
            n = active_alloc(N, P_DFVR, seed=seed + 31 * r)
        else:
            raise ValueError(strategy)
        p_hat = []
        for s in range(S):
            k = sum(1 for _ in range(n[s]) if rng.random() < P_DFVR[s])
            p_hat.append(k / n[s] if n[s] else 0.0)
        est, lo, hi, _ = stratified_ci(p_hat, [float(x) for x in n], coeffs=coeff)
        errs.append(abs(est - true_b))
        widths.append(hi - lo)
        covers.append(1.0 if lo <= true_b <= hi else 0.0)
    return dict(
        strategy=strategy,
        mean_abs_err=sum(errs) / reps,
        mean_width=sum(widths) / reps,
        coverage=sum(covers) / reps,
    )


def required_samples(se_target: float = 0.02) -> Dict[str, float]:
    """Analytic N for each allocation at a target standard error."""
    p = P_DFVR
    coeff = bench_coeffs()
    var_uniform = S * sum((c * c) * x * (1 - x) for c, x in zip(coeff, p))
    var_prop = sum((c * c) * x * (1 - x) / w for c, x, w in zip(coeff, p, WEIGHTS))
    var_neyman = (sum(abs(c) * math.sqrt(x * (1 - x)) for c, x in zip(coeff, p))) ** 2
    return dict(
        uniform=var_uniform / (se_target ** 2),
        proportional=var_prop / (se_target ** 2),
        neyman=var_neyman / (se_target ** 2),
    )


# ---------------------------------------------------------------------------
# 2. Success-probability calibration (histogram binning / reliability)
# ---------------------------------------------------------------------------
BINS = 10


def clip01(x: float) -> float:
    return max(0.0, min(1.0, x))


def gen_success_predictions(n: int, seed: int) -> Tuple[List[float], List[int], List[int]]:
    """Simulate a miscalibrated success head on stratified episodes."""
    rng = random.Random(seed)
    conf, y, strata = [], [], []
    for _ in range(n):
        u = rng.random()
        acc = 0.0
        s = S - 1
        for i, w in enumerate(WEIGHTS):
            acc += w
            if u <= acc:
                s = i
                break
        true_p = P_DFVR[s]
        outcome = 1 if rng.random() < true_p else 0
        # overconfident, compressed head (systematic miscalibration)
        raw = clip01(0.30 + 0.66 * true_p + rng.gauss(0.0, 0.07))
        conf.append(raw)
        y.append(outcome)
        strata.append(s)
    return conf, y, strata


def ece_brier(conf: List[float], y: List[int], bins: int = BINS) -> Tuple[float, float]:
    n = len(y)
    if n == 0:
        return 0.0, 0.0
    ece = 0.0
    brier = sum((c - t) ** 2 for c, t in zip(conf, y)) / n
    for b in range(bins):
        lo, hi = b / bins, (b + 1) / bins
        idx = [i for i, c in enumerate(conf) if lo <= c < hi or (b == bins - 1 and c == 1.0)]
        if not idx:
            continue
        avg_c = sum(conf[i] for i in idx) / len(idx)
        avg_y = sum(y[i] for i in idx) / len(idx)
        ece += len(idx) / n * abs(avg_c - avg_y)
    return ece, brier


def fit_histogram_calibrator(conf: List[float], y: List[int],
                             bins: int = BINS) -> List[float]:
    rates = []
    for b in range(bins):
        lo, hi = b / bins, (b + 1) / bins
        idx = [i for i, c in enumerate(conf) if lo <= c < hi or (b == bins - 1 and c == 1.0)]
        k = sum(y[i] for i in idx)
        # Laplace smoothing toward bin midpoint
        mid = (lo + hi) / 2
        rates.append((k + 5.0 * mid) / (len(idx) + 5.0))
    return rates


def apply_histogram_calibrator(conf: List[float], rates: List[float],
                               bins: int = BINS) -> List[float]:
    out = []
    for c in conf:
        b = min(bins - 1, int(c * bins))
        out.append(rates[b])
    return out


# ---------------------------------------------------------------------------
# 3. Success-gated flow candidate selection (Best-of-K with noisy head)
# ---------------------------------------------------------------------------
def eval_gated_selection(K: int, sigma_head: float, episodes: int = 20000,
                         seed: int = SEED) -> Dict[str, float]:
    """Each episode has K flow candidates with heterogeneous true success
    probabilities; the head sees noisy estimates. Compare single candidate,
    random choice, greedy predicted-success choice, and oracle."""
    rng = random.Random(seed)
    succ_single = succ_random = succ_greedy = succ_oracle = 0.0
    for _ in range(episodes):
        u = rng.random()
        acc, s = 0.0, S - 1
        for i, w in enumerate(WEIGHTS):
            acc += w
            if u <= acc:
                s = i
                break
        p_base = P_DFVR[s]
        # heterogeneous candidate quality (flow samples / exploration)
        qs = [clip01(p_base + 0.22 * rng.gauss(0.0, 1.0)) for _ in range(K)]
        scores = [clip01(q + rng.gauss(0.0, sigma_head)) for q in qs]
        succ_single += qs[0]
        jr = rng.randrange(K)
        succ_random += qs[jr]
        jg = max(range(K), key=lambda i: scores[i])
        succ_greedy += qs[jg]
        jo = max(range(K), key=lambda i: qs[i])
        succ_oracle += qs[jo]
    return dict(
        K=K, sigma=sigma_head,
        single=succ_single / episodes,
        random=succ_random / episodes,
        greedy=succ_greedy / episodes,
        oracle=succ_oracle / episodes,
    )


# ---------------------------------------------------------------------------
# 4. Benchmark-driven curriculum (success-band practice allocation)
# ---------------------------------------------------------------------------
CURRICULUM_SCALE = [s[3] for s in STRATA]


def p_after(p0: float, n: float, scale: float) -> float:
    return p0 + (1 - p0) * (1 - math.exp(-n / scale))


def eval_curriculum(budget: int = 800) -> List[Dict[str, float]]:
    rows = []
    for strat in ("uniform", "benchmark_greedy", "success_band"):
        n = [0.0] * S
        for _ in range(budget):
            if strat == "uniform":
                s = min(range(S), key=lambda i: n[i])
            elif strat == "benchmark_greedy":
                coeff = bench_coeffs()
                gains = []
                for i in range(S):
                    p = p_after(P_DFVR[i], n[i], CURRICULUM_SCALE[i])
                    dp = (1 - P_DFVR[i]) * math.exp(-n[i] / CURRICULUM_SCALE[i]) / CURRICULUM_SCALE[i]
                    gains.append(coeff[i] * dp)
                s = max(range(S), key=lambda i: gains[i])
            else:  # target success band around 0.65-0.80 (learnability)
                def score(i: int) -> float:
                    p = p_after(P_DFVR[i], n[i], CURRICULUM_SCALE[i])
                    d = abs(p - 0.72)
                    return -d + 0.05 * WEIGHTS[i]
                s = max(range(S), key=score)
            n[s] += 1.0
        p = [p_after(P_DFVR[i], n[i], CURRICULUM_SCALE[i]) for i in range(S)]
        rows.append(dict(
            strategy=strat,
            weighted=weighted_score(p),
            tail=tail_score(p),
            bench=bench_score(p),
            allocation="/".join(f"{int(x)}" for x in n),
        ))
    return rows


# ---------------------------------------------------------------------------
# 5. Failure taxonomy decomposition
# ---------------------------------------------------------------------------
FAIL_CATS = ["perception", "flow_semantic", "control_id", "morph_usability"]
# conditional failure distribution per stratum (rows sum to 1)
FAIL_DIST = [
    [0.55, 0.20, 0.15, 0.10],
    [0.50, 0.22, 0.18, 0.10],
    [0.40, 0.32, 0.18, 0.10],
    [0.38, 0.34, 0.18, 0.10],
    [0.32, 0.38, 0.18, 0.12],
    [0.25, 0.48, 0.15, 0.12],
    [0.15, 0.60, 0.10, 0.15],
    [0.10, 0.35, 0.10, 0.45],
]


def failure_decomposition(episodes: int = 2000, seed: int = SEED) -> Dict[str, object]:
    """Uniform-per-stratum evaluation then naive pooling vs stratum-weighted
    re-estimation (with a noisy failure classifier)."""
    rng = random.Random(seed)
    true_mass = [0.0] * len(FAIL_CATS)
    pooled_mass = [0.0] * len(FAIL_CATS)
    weighted_mass = [0.0] * len(FAIL_CATS)
    fail_rate = sum(w * (1 - p) for w, p in zip(WEIGHTS, P_DFVR))
    for s in range(S):
        f_share = min(1.0, 4.0 * (1 - P_DFVR[s]))
        for j, pr in enumerate(FAIL_DIST[s]):
            true_mass[j] += WEIGHTS[s] * (1 - P_DFVR[s]) * pr
        for _ in range(episodes):
            if rng.random() >= P_DFVR[s]:
                cat_u = rng.random()
                acc, cat = 0.0, 0
                for j, pr in enumerate(FAIL_DIST[s]):
                    acc += pr
                    if cat_u <= acc:
                        cat = j
                        break
                pred = cat if rng.random() < 0.85 else rng.randrange(len(FAIL_CATS))
                pooled_mass[pred] += 1.0
                weighted_mass[pred] += WEIGHTS[s]
    true_share = [x / max(sum(true_mass), 1e-9) for x in true_mass]
    iso_share = [x / max(sum(weighted_mass), 1e-9) for x in weighted_mass]
    naive_share = [x / max(sum(pooled_mass), 1e-9) for x in pooled_mass]
    return dict(
        true=true_share, iso=iso_share, naive=naive_share,
        fail_rate=fail_rate,
        l1_naive=sum(abs(a - b) for a, b in zip(naive_share, true_share)),
        l1_iso=sum(abs(a - b) for a, b in zip(iso_share, true_share)),
    )


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------
POLICIES = {
    "Geo-Flex-GNN (R7)": [0.62, 0.48, 0.55, 0.40, 0.38, 0.26, 0.22, 0.20],
    "DFV w/o Flow":      [0.68, 0.56, 0.62, 0.48, 0.45, 0.35, 0.30, 0.28],
    "DFV-R (R8 ext)":    P_DFVR,
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="all", choices=["all", "bench", "calib", "gate", "curr", "tax"])
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--N", type=int, default=1200)
    ap.add_argument("--reps", type=int, default=200)
    args = ap.parse_args()
    out: List[str] = []
    out.append(f"# BCSR-DFV synthetic eval | seed={args.seed} N={args.N} reps={args.reps}")
    out.append(f"# benchmark score = {BENCH_W:.2f}*weighted + {1-BENCH_W:.2f}*tail")
    out.append("")

    if args.mode in ("all", "bench"):
        out.append("# [1] stratified success-rate estimation (DFV-R true success by stratum)")
        out.append("stratum | weight | true_p | wilson95_lo | wilson95_hi")
        for s in range(S):
            n = 1000
            rng = random.Random(args.seed + s)
            k = sum(1 for _ in range(n) if rng.random() < P_DFVR[s])
            lo, hi = wilson_interval(k, n)
            out.append(f"{STRATA[s][0]} | {WEIGHTS[s]:.2f} | {P_DFVR[s]:.3f} | {lo:.3f} | {hi:.3f}")
        out.append("")
        out.append("# allocation strategy | mean_abs_err | mean_ci_width | coverage95")
        for strat in ("uniform", "proportional", "neyman", "active"):
            r = eval_allocation(strat, args.N, reps=args.reps, seed=args.seed)
            out.append(f"{strat} | {r['mean_abs_err']:.4f} | {r['mean_width']:.4f} | {r['coverage']:.3f}")
        req = required_samples(0.02)
        out.append("")
        out.append("# analytic samples for SE(bench)=0.02: "
                   f"uniform={req['uniform']:.0f} proportional={req['proportional']:.0f} "
                   f"neyman={req['neyman']:.0f}")
        out.append("")

    if args.mode in ("all", "calib"):
        conf_c, y_c, _ = gen_success_predictions(4000, args.seed + 1)
        conf_t, y_t, _ = gen_success_predictions(20000, args.seed + 2)
        ece0, br0 = ece_brier(conf_t, y_t)
        rates = fit_histogram_calibrator(conf_c, y_c)
        conf_cal = apply_histogram_calibrator(conf_t, rates)
        ece1, br1 = ece_brier(conf_cal, y_t)
        out.append("# [2] success-head calibration (cal=4000, test=20000)")
        out.append("metric | before | after")
        out.append(f"ECE | {ece0:.4f} | {ece1:.4f}")
        out.append(f"Brier | {br0:.4f} | {br1:.4f}")
        out.append("reliability_bin | mean_conf | empirical_success | count")
        for b in range(BINS):
            lo, hi = b / BINS, (b + 1) / BINS
            idx = [i for i, c in enumerate(conf_t) if lo <= c < hi or (b == BINS - 1 and c == 1.0)]
            if idx:
                out.append(f"{b:02d} | {sum(conf_t[i] for i in idx)/len(idx):.3f} | "
                           f"{sum(y_t[i] for i in idx)/len(idx):.3f} | {len(idx)}")
        out.append("")

    if args.mode in ("all", "gate"):
        out.append("# [3] success-gated flow candidate selection (K sweep, sigma_head=0.08)")
        out.append("K | single | random | greedy_success_head | oracle | greedy_gain")
        for K in (1, 2, 4, 8):
            r = eval_gated_selection(K, 0.08, episodes=20000, seed=args.seed)
            out.append(f"{K} | {r['single']:.3f} | {r['random']:.3f} | {r['greedy']:.3f} | "
                       f"{r['oracle']:.3f} | {r['greedy']-r['single']:+.3f}")
        out.append("")
        out.append("# head-noise sweep (K=4): sigma_head | greedy | oracle | regret")
        for sig in (0.0, 0.04, 0.08, 0.16, 0.30):
            r = eval_gated_selection(4, sig, episodes=20000, seed=args.seed)
            out.append(f"{sig:.2f} | {r['greedy']:.3f} | {r['oracle']:.3f} | "
                       f"{r['oracle']-r['greedy']:.3f}")
        out.append("")

    if args.mode in ("all", "curr"):
        out.append("# [4] benchmark-driven curriculum (budget=800 practice trials)")
        out.append("strategy | weighted_success | tail_success | bench_score | allocation")
        for r in eval_curriculum(800):
            out.append(f"{r['strategy']} | {r['weighted']:.3f} | {r['tail']:.3f} | "
                       f"{r['bench']:.3f} | {r['allocation']}")
        out.append("")

    if args.mode in ("all", "tax"):
        out.append("# [5] failure taxonomy decomposition (DFV-R)")
        fd = failure_decomposition(episodes=4000, seed=args.seed)
        out.append("category | true_share | naive_est | stratified_est")
        for j, name in enumerate(FAIL_CATS):
            out.append(f"{name} | {fd['true'][j]:.3f} | {fd['naive'][j]:.3f} | {fd['iso'][j]:.3f}")
        out.append(f"L1_error_naive={fd['l1_naive']:.4f} L1_error_stratified={fd['l1_iso']:.4f}")
        out.append("")

    if args.mode == "all":
        out.append("# [6] policy comparison on the frozen benchmark (analytic true rates)")
        out.append("policy | weighted_success | tail_success | bench_score")
        for name, p in POLICIES.items():
            out.append(f"{name} | {weighted_score(p):.3f} | {tail_score(p):.3f} | {bench_score(p):.3f}")
        out.append("")

    text = "\n".join(out)
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
