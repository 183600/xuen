"""Synthetic mechanism check for DVR-v34 (Contribution Falsifiability & Embodiment Closure, CFEC).

NOT benchmark evidence.  No real users, no real robots, no real papers.
The generative models below are DECLARED, not fit to anything.

Questions isolated:

  Q1 (具身迁移裕度): does the Lipschitz transfer bound
      m_real >= m_sim - L * eps_tr
      actually hold on synthetic paired trials, and does the gate
      "certify only if m_sim > L * eps_tr" control the real-world
      safety-margin violation rate?  Compare with a naive arm that
      certifies without subtracting the transfer tax.

  Q2 (新颖性双重计数): k near-duplicate claims of the same effect,
      equicorrelated with rho.  If they are averaged as if independent,
      the naive CI sigma/sqrt(k) undercovers.  Does the effective-count
      correction k_eff = k / (1 + (k-1) rho) restore 95% coverage?

Everything is stdlib-only and deterministic under SEED.
"""
import json
import math
import os
import random
import statistics

SEED = 20261201


def half_normal(rng, sigma):
    return abs(rng.gauss(0.0, sigma))


def q95(xs):
    ys = sorted(xs)
    i = min(len(ys) - 1, int(round(0.95 * (len(ys) - 1))))
    return ys[i]


def experiment_transfer(n=200000, L=1.3, sigma_m=0.10, mu_m=0.50, sigma_tr=0.15):
    rng = random.Random(SEED + 1)
    # ETA estimates the sim->real action discrepancy upper bound from trials.
    eps_hat = q95([half_normal(rng, sigma_tr) for _ in range(20000)])
    cert_naive = 0
    cert_gated = 0
    viol_naive = 0
    viol_gated = 0
    bound_holds = 0
    margin_sim_all = []
    margin_real_all = []
    for _ in range(n):
        m_sim = rng.gauss(mu_m, sigma_m)
        beta = half_normal(rng, sigma_tr)          # realised discrepancy
        m_real = m_sim - L * beta + rng.gauss(0.0, 0.005)
        m_bound = m_sim - L * eps_hat              # declared transfer certificate
        margin_sim_all.append(m_sim)
        margin_real_all.append(m_real)
        if m_real >= m_bound:
            bound_holds += 1
        # naive: publish the sim margin as if it transfers for free
        cert_naive += 1
        if m_real < 0:
            viol_naive += 1
        # gated: require a positive certified margin AFTER the transfer tax
        if m_sim > L * eps_hat:
            cert_gated += 1
            if m_real < 0:
                viol_gated += 1
    return {
        "n": n,
        "L": L,
        "eps_tr_hat_q95": round(eps_hat, 4),
        "transfer_tax_T_tr": round(L * eps_hat, 4),
        "mean_sim_margin": round(statistics.fmean(margin_sim_all), 4),
        "mean_real_margin": round(statistics.fmean(margin_real_all), 4),
        "systematic_shrink_sim_to_real": round(
            statistics.fmean(margin_sim_all) - statistics.fmean(margin_real_all), 4),
        "declared_bound_holds_rate": round(bound_holds / n, 4),
        "naive_cert_rate": round(cert_naive / n, 4),
        "naive_violation_rate": round(viol_naive / n, 4),
        "gated_cert_rate": round(cert_gated / n, 4),
        "gated_violation_rate": round(viol_gated / max(cert_gated, 1), 4),
    }


def experiment_dedup(k=5, sigma=1.0, trials=200000):
    out = []
    for rho in (0.0, 0.5, 0.8, 0.95):
        rng = random.Random(SEED + 100 + int(rho * 100))
        k_eff = k / (1.0 + (k - 1) * rho)
        cover_naive = 0
        cover_corr = 0
        naive_widths = []
        corr_widths = []
        for _ in range(trials):
            common = rng.gauss(0.0, sigma)
            xs = [math.sqrt(rho) * common
                  + math.sqrt(1.0 - rho) * rng.gauss(0.0, sigma)
                  for _ in range(k)]
            mean = statistics.fmean(xs)
            hw_naive = 1.96 * sigma / math.sqrt(k)
            hw_corr = 1.96 * sigma / math.sqrt(k_eff)
            naive_widths.append(hw_naive)
            corr_widths.append(hw_corr)
            if abs(mean) <= hw_naive:
                cover_naive += 1
            if abs(mean) <= hw_corr:
                cover_corr += 1
        out.append({
            "rho": rho,
            "k": k,
            "k_eff": round(k_eff, 4),
            "evidence_inflation_k_over_keff": round(k / k_eff, 4),
            "coverage_naive_95": round(cover_naive / trials, 4),
            "coverage_corrected_95": round(cover_corr / trials, 4),
        })
    return out


def main():
    results = {
        "seed": SEED,
        "note": "synthetic mechanism check only; declared generative models, not benchmark evidence",
        "Q1_transfer": experiment_transfer(),
        "Q2_dedup": experiment_dedup(),
    }
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "v34_cfec_results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
