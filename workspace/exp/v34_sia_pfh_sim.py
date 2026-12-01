"""Synthetic mechanism check for DVR-v34 (Independence Auditing + Prototype Falsification).

NOT benchmark evidence.  No real vehicles, no real sensors, no real users.
The generative model below is DECLARED, not fit to anything.

Questions isolated:

  Q1 (有效证据数): does N_eff = 1/(w^T R w) behave as an effective sample
      count -- M under independence, 1 under perfect correlation?

  Q2 (二阶统计幻觉): sensors can share a common *bias* b while their errors
      are pairwise uncorrelated (e_m = b + xi_m, xi independent).  A
      covariance-based auditor then reports N_eff ~ M, pairwise differences
      cancel b, and only an absolute/reference channel sees it.  How large is
      the blind spot as M grows?

  Q3 (验证税 / 靶向证伪): with n targeted trials and zero failures the
      one-sided (1-alpha) upper bound on failure probability is
      1 - alpha^(1/n) (rule of three).  Conversely, uniform nominal sampling
      almost never touches a rare common-mode fault: P(hit) = 1-(1-mu)^n.
      The certifiable epsilon and the minimum test count are reported, plus
      the uniform-vs-targeted sample-complexity gap.

  Q4 (独立性税): correlated errors inflate the combined variance by
      M/N_eff; the minimum detectable bias grows by sqrt(M/N_eff).  Report
      the tax and the number of extra independent channels needed.

Everything is stdlib-only and deterministic under SEED.
"""
import json
import math
import os
import random
import statistics

SEED = 20261201
HERE = os.path.dirname(os.path.abspath(__file__))
OUT_PATH = os.path.join(HERE, "v34_sia_pfh_results.json")


def neff_from_corr(M, rhos, weights=None):
    """N_eff = 1/(w^T R w) with equal weights w=1/M by default.

    rhos is the list of pairwise correlations; we build a symmetric matrix
    with those off-diagonals (order: (0,1),(0,2),...).  Caller supplies a
    consistent list for the simple parametrisations used below.
    """
    if weights is None:
        weights = [1.0 / M] * M
    R = [[0.0] * M for _ in range(M)]
    idx = 0
    for i in range(M):
        R[i][i] = 1.0
        for j in range(i + 1, M):
            R[i][j] = R[j][i] = rhos[idx]
            idx += 1
    quad = 0.0
    for i in range(M):
        for j in range(M):
            quad += weights[i] * weights[j] * R[i][j]
    return 1.0 / quad


# ---------------------------------------------------------------- Q1
def q1_shape(rng):
    rows = []
    for M in (2, 3, 4, 8):
        pairs = M * (M - 1) // 2
        for rho in (0.0, 0.3, 0.6, 0.9, 1.0):
            neff = neff_from_corr(M, [rho] * pairs)
            rows.append({"M": M, "rho": rho, "N_eff": round(neff, 4),
                         "N_eff_over_M": round(neff / M, 4)})
    return rows


# ---------------------------------------------------------------- Q2
def q2_second_order_blindspot(rng, M=4, bias=0.50, sigma=0.30, n=8000,
                              tau_abs=0.30):
    """e_m = bias + xi_m, xi_m ~ N(0,sigma).  Compare:
       - covariance auditor: does any |rho_hat| exceed a flag threshold?
       - pairwise differencing: mean of e_m - e_m'
       - absolute reference (0): mean of e_m
    """
    errs = [[bias + rng.gauss(0.0, sigma) for _ in range(n)] for _ in range(M)]
    means = [statistics.fmean(e) for e in errs]

    # sample covariance / correlation matrix
    def corr(a, b):
        ma, mb = statistics.fmean(a), statistics.fmean(b)
        sa = math.sqrt(sum((x - ma) ** 2 for x in a) / len(a))
        sb = math.sqrt(sum((x - mb) ** 2 for x in b) / len(b))
        cov = sum((a[i] - ma) * (b[i] - mb) for i in range(len(a))) / len(a)
        return cov / (sa * sb) if sa > 0 and sb > 0 else 0.0

    rhos = []
    for i in range(M):
        for j in range(i + 1, M):
            rhos.append(corr(errs[i], errs[j]))
    # turn into a valid PSD-ish matrix for N_eff by clipping
    rhos_c = [max(-1.0, min(1.0, r)) for r in rhos]
    neff_cov = neff_from_corr(M, rhos_c)

    # pairwise difference means: cancels the common bias
    diff_means = []
    for i in range(M):
        for j in range(i + 1, M):
            diff_means.append(statistics.fmean(
                [errs[i][t] - errs[j][t] for t in range(n)]))
    max_pair_diff = max(abs(x) for x in diff_means)

    # absolute reference sees the bias
    abs_err = statistics.fmean(means) - 0.0
    covariance_flags = max(abs(r) for r in rhos) > 0.30

    # detection rate over independent trials (fresh samples)
    def trial_detect(fn):
        hits = 0
        trials = 400
        for _ in range(trials):
            ee = [[bias + rng.gauss(0.0, sigma) for _ in range(400)]
                  for _ in range(M)]
            if fn(ee):
                hits += 1
        return hits / trials

    def cov_flags(ee):
        for i in range(M):
            for j in range(i + 1, M):
                if abs(corr(ee[i], ee[j])) > 0.30:
                    return True
        return False

    def abs_flags(ee):
        return abs(statistics.fmean(statistics.fmean(e) for e in ee)) > tau_abs

    det_cov = trial_detect(cov_flags)
    det_abs = trial_detect(abs_flags)

    # blind spot as a function of M: covariance still reports ~M, bias stays
    blind = []
    for m in (2, 4, 8, 16):
        ee = [[bias + rng.gauss(0.0, sigma) for _ in range(n)] for _ in range(m)]
        rr = []
        for i in range(m):
            for j in range(i + 1, m):
                rr.append(max(-1.0, min(1.0, corr(ee[i], ee[j]))))
        ne = neff_from_corr(m, rr) if rr else 1.0
        # bias is identical across all m: more modalities do not shrink it
        bias_after_fusion = statistics.fmean(statistics.fmean(e) for e in ee)
        blind.append({"M": m, "N_eff_reported": round(ne, 3),
                      "fused_bias_m": round(bias_after_fusion, 4)})

    return {
        "M": M, "true_common_bias_m": bias, "per_modality_sigma_m": sigma,
        "sample_offdiag_corr_abs_max": round(max(abs(r) for r in rhos), 4),
        "N_eff_reported_by_covariance": round(neff_cov, 4),
        "N_eff_over_M": round(neff_cov / M, 4),
        "max_pairwise_difference_mean_m": round(max_pair_diff, 4),
        "absolute_reference_error_m": round(abs_err, 4),
        "covariance_auditor_flags": covariance_flags,
        "detection_rate_covariance": round(det_cov, 4),
        "detection_rate_absolute_reference": round(det_abs, 4),
        "blindspot_vs_M": blind,
        "note": "pairwise differences cancel the shared bias, so triangulation "
                "among sensors is structurally blind; only an absolute or "
                "externally-calibrated reference sees it",
    }


# ---------------------------------------------------------------- Q3
def q3_validation_tax(rng):
    alpha = 0.05
    rows = []
    for eps in (0.10, 0.05, 0.01, 0.001):
        n_need = math.ceil(math.log(alpha) / math.log(1.0 - eps))
        rows.append({"epsilon": eps, "alpha": alpha,
                     "targeted_trials_needed": n_need})
    # uniform nominal sampling vs a rare common-mode fault of measure mu
    gap = []
    for mu in (1e-2, 1e-3, 1e-4):
        for n in (100, 299, 1000):
            p_hit = 1.0 - (1.0 - mu) ** n
            gap.append({"fault_measure_mu": mu, "trials": n,
                        "uniform_prob_hit": round(p_hit, 4),
                        "uniform_expected_hits": round(n * mu, 3)})
    # rule-of-three empirical check: all-pass frequency after n_need trials
    emp = []
    for eps in (0.10, 0.05, 0.01):
        n_need = math.ceil(math.log(alpha) / math.log(1.0 - eps))
        trials = 4000
        all_pass = 0
        for _ in range(trials):
            ok = True
            for _ in range(n_need):
                if rng.random() < eps:
                    ok = False
                    break
            if ok:
                all_pass += 1
        emp.append({"epsilon": eps, "n_need": n_need,
                    "empirical_all_pass_rate": round(all_pass / trials, 4),
                    "predicted_all_pass_rate_alpha": round(alpha, 4),
                    "interpretation": "if all n trials pass, certify failure "
                                      "prob < epsilon at confidence 1-alpha"})
    return {"targeted_bounds": rows, "uniform_sampling_gap": gap,
            "rule_of_three_check": emp,
            "note": "uniform sampling certifies an aggregate rate but almost "
                    "never exercises a rare common-mode fault; targeted "
                    "falsification is required to make the certificate mean "
                    "anything about that fault"}


# ---------------------------------------------------------------- Q4
def q4_independence_tax(rng):
    M = 4
    pairs = M * (M - 1) // 2
    rows = []
    for rho in (0.0, 0.3, 0.6, 0.9):
        neff = neff_from_corr(M, [rho] * pairs)
        tax = M / neff
        rows.append({
            "M": M, "rho": rho, "N_eff": round(neff, 4),
            "variance_inflation_M_over_Neff": round(tax, 4),
            "min_detectable_bias_inflation": round(math.sqrt(tax), 4),
            "extra_independent_channels_to_match_independent": round(M - neff, 3),
        })
    return {"rows": rows,
            "note": "correlated evidence costs variance M/N_eff; you either "
                    "add truly independent channels or widen the safety "
                    "margin -- an independence tax on top of the ethical tax"}


def main():
    rng = random.Random(SEED)
    results = {
        "seed": SEED,
        "model": "synthetic mechanism check, declared not fitted",
        "q1_effective_count": q1_shape(rng),
        "q2_second_order_blindspot": q2_second_order_blindspot(rng),
        "q3_validation_tax": q3_validation_tax(rng),
        "q4_independence_tax": q4_independence_tax(rng),
    }
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
