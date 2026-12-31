#!/usr/bin/env python3
"""DSM-CFV-SR (Round 6) deterministic proxy mechanism check.

Not a robot benchmark. Checks three mechanisms behind R6-CFV-SR:
  1) phase-conditioned data-scaling law + Lagrange data allocation;
  2) few-shot meta-adapted edge residual (in-distribution vs OOD negative transfer);
  3) conformalized grasp-quality ranking with abstention vs R5-style greedy ranking.
"""
import json
import math
import random

SEED = 20261231
rng = random.Random(SEED)


def phase_scaling_check():
    phases = ["APPROACH", "CONTACT", "STICK", "SLIP", "RELEASE"]
    p = [0.34, 0.26, 0.20, 0.10, 0.10]
    eps_inf = 0.02
    c = [0.9, 1.5, 2.0, 8.0, 1.2]
    alpha = [0.50, 0.50, 0.50, 0.35, 0.50]
    rows = []
    for N in (10**3, 10**4, 10**5, 10**6):
        # uniform allocation proportional to deployment frequency
        n_uniform = [max(1.0, N * pi) for pi in p]
        # Lagrange-optimal allocation for deployment-weighted error:
        # n_phi ∝ (p_phi*c_phi*alpha_phi)^(1/(1+alpha_phi))
        raw = [(p[i] * c[i] * alpha[i]) ** (1.0 / (1.0 + alpha[i])) for i in range(len(phases))]
        s = sum(raw)
        n_opt = [max(1.0, N * r / s) for r in raw]
        def err(n):
            return [eps_inf + c[i] * (n[i] ** (-alpha[i])) for i in range(len(phases))]
        eu, eo = err(n_uniform), err(n_opt)
        rows.append({
            "N": N,
            "uniform_mean_err": round(sum(p[i] * eu[i] for i in range(5)), 4),
            "optimal_mean_err": round(sum(p[i] * eo[i] for i in range(5)), 4),
            "uniform_slip_err": round(eu[3], 4),
            "optimal_slip_err": round(eo[3], 4),
            "uniform_slip_share": round(n_uniform[3] / N, 3),
            "optimal_slip_share": round(n_opt[3] / N, 3),
        })
    return rows


def few_shot_check():
    # Bayesian linear regression proxy for meta-initialized edge residual adaptation
    d = 16
    sigma_w = 1.0
    sigma_y = 0.35
    lam = sigma_y ** 2 / sigma_w ** 2
    # meta-training tasks have mean edge residual +1.0 -> learned meta prior
    mu_meta = [1.0] * d
    rows = []
    for label, shift in (("in_distribution", 1.0), ("ood_shift_0.0", 0.0)):
        for K in (1, 3, 5, 10):
            mse_scratch, mse_meta, mse_oracle = [], [], []
            for _ in range(120):
                w = [rng.gauss(shift, sigma_w) for _ in range(d)]
                X = [[rng.gauss(0.0, 1.0) for _ in range(d)] for _ in range(K)]
                y = [sum(X[k][j] * w[j] for j in range(d)) + rng.gauss(0.0, sigma_y)
                     for k in range(K)]
                def ridge(prior_mu):
                    r = [y[k] - sum(X[k][j] * prior_mu[j] for j in range(d)) for k in range(K)]
                    A = [[sum(X[i][j] * X[k][j] for j in range(d)) + (lam if i == k else 0.0)
                          for k in range(K)] for i in range(K)]
                    M = [row[:] + [r[i]] for i, row in enumerate(A)]
                    for col in range(K):
                        piv = max(range(col, K), key=lambda rr: abs(M[rr][col]))
                        M[col], M[piv] = M[piv], M[col]
                        pv = M[col][col]
                        for j in range(col, K + 1):
                            M[col][j] /= pv
                        for rr in range(K):
                            if rr != col:
                                f = M[rr][col]
                                for j in range(col, K + 1):
                                    M[rr][j] -= f * M[col][j]
                    z = [M[i][K] for i in range(K)]
                    w_hat = [prior_mu[j] + sum(X[k][j] * z[k] for k in range(K)) for j in range(d)]
                    return sum((w_hat[j] - w[j]) ** 2 for j in range(d)) / d
                mse_scratch.append(ridge([0.0] * d))
                mse_meta.append(ridge(mu_meta))
                mse_oracle.append(ridge([shift] * d))
            rows.append({
                "task": label, "K": K,
                "mse_scratch": round(sum(mse_scratch) / len(mse_scratch), 4),
                "mse_meta": round(sum(mse_meta) / len(mse_meta), 4),
                "mse_oracle": round(sum(mse_oracle) / len(mse_oracle), 4),
            })
    return rows


def conformal_ranking_check():
    # True grasp quality q in [0,1]; R5-style model has heavier contact-phase tail error.
    K = 32
    episodes = 600
    cal_episodes = 300
    r5_sigma, r6_sigma = 0.20, 0.10

    def residual(r, sigma):
        if r.random() < 0.15:
            return r.gauss(0.0, 2.5 * sigma)
        return r.gauss(0.0, sigma)

    # conformal calibration quantile of |residual| for R6 (split conformal)
    r_cal = random.Random(SEED + 7)
    cal = [abs(residual(r_cal, r6_sigma)) for _ in range(cal_episodes * K)]
    cal.sort()
    q_idx = min(len(cal) - 1, int(math.ceil(0.90 * (len(cal) + 1))) - 1)
    q_conf = cal[q_idx]

    # pre-generate identical evaluation episodes for all policies
    r_ep = random.Random(SEED + 11)
    episodes_data = []
    for _ in range(episodes):
        qs = [r_ep.betavariate(2.0, 2.0) for _ in range(K)]
        err5 = [residual(r_ep, r5_sigma) for _ in range(K)]
        err6 = [residual(r_ep, r6_sigma) for _ in range(K)]
        episodes_data.append((qs, err5, err6))

    def run(err_idx, use_conformal):
        r_fb = random.Random(SEED + 23)
        succ = fp = abstain = 0
        for qs, err5, err6 in episodes_data:
            err = err5 if err_idx == 5 else err6
            qhat = [qs[i] + err[i] for i in range(K)]
            order = sorted(range(K), key=lambda i: qhat[i], reverse=True)
            i_star = order[0]
            if use_conformal:
                lower = qhat[i_star] - q_conf
                margin = qhat[i_star] - qhat[order[1]]
                if lower < 0.5 or margin < 0.10 * q_conf:
                    abstain += 1
                    # fallback to R4 reactive scorer with success prob 0.78
                    if r_fb.random() < 0.78:
                        succ += 1
                    continue
            if qs[i_star] >= 0.5:
                succ += 1
            elif qhat[i_star] >= 0.5:
                fp += 1
        return {
            "success_rate": round(succ / episodes, 3),
            "false_positive_rate": round(fp / episodes, 3),
            "abstention_rate": round(abstain / episodes, 3),
        }

    return {
        "conformal_quantile_90": round(q_conf, 4),
        "r5_greedy": run(5, False),
        "r6_phase_model_greedy": run(6, False),
        "r6_conformal_abstain": run(6, True),
    }


if __name__ == "__main__":
    out = {
        "seed": SEED,
        "phase_scaling": phase_scaling_check(),
        "few_shot_meta": few_shot_check(),
        "conformal_ranking": conformal_ranking_check(),
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    with open("/home/runner/work/xuen/xuen/workspace/dsm_cfv_sr_r6_out.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
