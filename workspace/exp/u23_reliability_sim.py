"""U23 pilot: reliability-calibrated visual localization toy (mechanism only).

Controlled probes (NOT a robot benchmark, NOT the leaderboard):
  (A) set-valued (Mondrian) conformal pose gate vs point estimate / naive sigma,
      under a heavy-tailed, heteroscedastic localization error.
  (B) confident-wrong under discrete symmetry: point + small sigma accepts a
      180-degree mode error; a set-valued estimate must abstain.
  (C) exchangeability break by an interferer: nominal conformal coverage
      collapses when the scene changes and the change is not detected;
      change-conditional calibration restores it only if detection is good.
  (D) tracking-error contact proxy ROC + contact as a free lateral sensor.
"""
import json
import numpy as np

RNG = np.random.default_rng(20261214)
OUT = "/home/runner/work/xuen/xuen/workspace/exp/u23_reliability_results.json"


def conformal_q(scores, alpha):
    scores = np.sort(np.asarray(scores))
    n = len(scores)
    if n == 0:
        return float("inf")
    k = int(np.ceil((n + 1) * (1 - alpha)))
    k = min(max(k, 1), n)
    return float(scores[k - 1])


def latent_scale(v):
    return 0.25 + 1.0 * (1.0 - v) ** 2


def sample_obs(n):
    # 80% inlier / 20% outlier mixture; v is a weak noisy proxy of the regime
    out = RNG.random(n) < 0.20
    eps = np.where(out, RNG.normal(0, 3.0, n), RNG.normal(0, 0.5, n))
    v = np.where(out, RNG.uniform(0.0, 0.5, n), RNG.uniform(0.4, 1.0, n))
    v = np.clip(v + RNG.normal(0, 0.08, n), 0.01, 1.0)
    return eps, latent_scale(v)


def _mondrian(sc, ec, st, alpha, nbins=4):
    edges = np.quantile(sc, np.linspace(0, 1, nbins + 1))
    def bid(s):
        return np.clip(np.searchsorted(edges, s, side="right") - 1, 0, nbins - 1)
    qb = []
    for b in range(nbins):
        m = bid(sc) == b
        qb.append(conformal_q(np.abs(ec[m]) / sc[m], alpha) if m.any() else np.inf)
    return np.array([qb[b] for b in bid(st)]) * st


def part_a():
    tau = 1.0
    ec, sc = sample_obs(6000)
    et, st = sample_obs(12000)
    rows = []
    for alpha in [0.05, 0.10, 0.20]:
        w = _mondrian(sc, ec, st, alpha)
        acc = w < tau
        rows.append({
            "alpha": alpha,
            "coverage": float(np.mean(np.abs(et) <= w)),
            "accept_rate": float(np.mean(acc)),
            "success_given_accept": float(np.mean(np.abs(et[acc]) < tau)) if acc.any() else 0.0,
            "confident_wrong_all": float(np.mean(acc & (np.abs(et) > tau))),
            "confident_wrong_given_accept": float(np.mean(np.abs(et[acc]) > tau)) if acc.any() else 0.0,
            "abstain_rate": float(np.mean(~acc)),
        })
    # naive 95% sigma gate (Gaussian assumption)
    sig_acc = 1.96 * st < tau
    naive = {
        "coverage": float(np.mean(np.abs(et) <= 1.96 * st)),
        "accept_rate": float(np.mean(sig_acc)),
        "success_given_accept": float(np.mean(np.abs(et[sig_acc]) < tau)) if sig_acc.any() else 0.0,
        "confident_wrong_all": float(np.mean(sig_acc & (np.abs(et) > tau))),
    }
    # gate + contact-search fallback for abstained samples (p_fb is an ASSUMPTION,
    # motivated by the POMDP insertion literature reporting ~95% with contact).
    alpha, p_fb = 0.10, 0.80
    w = _mondrian(sc, ec, st, alpha)
    acc = w < tau
    gated_succ = np.where(acc, np.abs(et) < tau, RNG.random(len(st)) < p_fb)
    return {
        "tau_mm": tau,
        "point_success": float(np.mean(np.abs(et) < tau)),
        "naive_sigma_gate": naive,
        "mondrian_conformal_sweep": rows,
        "conformal_gate_plus_contact_fallback_success_alpha0.1": float(np.mean(gated_succ)),
        "contact_fallback_p_success_assumption": p_fb,
    }


def part_b():
    n = 20000
    tau_deg, sigma_rep = 10.0, 5.0
    mode_true = RNG.integers(0, 2, n)          # 0 or pi (two-fold keyed symmetry)
    visible = RNG.random(n) < 0.5              # keying feature visible -> mode resolvable
    p_correct = np.where(visible, 0.95, 0.80)
    mode_hat = np.where(RNG.random(n) < p_correct, mode_true, 1 - mode_true)
    noise = np.abs(RNG.normal(0, sigma_rep, n))
    err = np.where(mode_hat == mode_true, noise, 180.0 - noise)
    # point + Gaussian sigma: always accepts (1.96*5 < 10)
    point_cw = float(np.mean(err > tau_deg))
    point_succ = float(np.mean(err < tau_deg))
    # set-valued: width=180 if the second mode cannot be ruled out
    set_width = np.where(visible, sigma_rep, 180.0)
    set_acc = set_width < tau_deg
    set_cw = float(np.mean(set_acc & (err > tau_deg)))
    # one disambiguating view for the abstained (hidden-mode) cases
    resolved = RNG.random(n) < 0.90
    err2 = np.where(visible, err, np.where(resolved, noise, err))
    active_acc = (visible | resolved) & (1.96 * sigma_rep < tau_deg)
    return {
        "tau_deg": tau_deg,
        "p_mode_correct_visible": 0.95,
        "p_mode_correct_hidden": 0.80,
        "point_confident_wrong": point_cw,
        "point_success": point_succ,
        "set_confident_wrong": set_cw,
        "set_accept_rate": float(np.mean(set_acc)),
        "set_abstain_rate": float(np.mean(~set_acc)),
        "one_reobserve_success": float(np.mean(active_acc & (err2 < tau_deg))),
    }


def part_c():
    alpha = 0.10
    n_cal, n_test = 6000, 20000
    eps_c, s_c = sample_obs(n_cal)
    q_static = conformal_q(np.abs(eps_c) / s_c, alpha)
    shift_c = np.where(RNG.random(n_cal) < 0.5, RNG.normal(0, 4.0, n_cal), 0.0)
    q_change = conformal_q(np.abs(eps_c + shift_c) / s_c, alpha)

    p_event = 0.25
    rows = []
    for stale_frac in [0.0, 0.25, 0.5, 0.75, 1.0]:
        eps, s = sample_obs(n_test)
        event = RNG.random(n_test) < p_event
        stale = event & (RNG.random(n_test) < stale_frac)
        shift = np.where(stale, RNG.normal(0, 4.0, n_test), 0.0)
        e = eps + shift
        detected = event & ~stale          # change detected iff not stale
        cov_static = float(np.mean(np.abs(e) <= q_static * s))
        q_use = np.where(detected, q_change, q_static)
        cov_aware = float(np.mean(np.abs(e) <= q_use * s))
        rows.append({
            "p_event": p_event,
            "stale_frac_of_events": stale_frac,
            "coverage_static": cov_static,
            "coverage_change_aware": cov_aware,
            "mean_width_static_mm": float(np.mean(q_static * s)),
            "mean_width_aware_mm": float(np.mean(q_use * s)),
            "q_static": q_static,
            "q_change": q_change,
        })
    return rows


def part_d():
    n = 30000
    contact = RNG.random(n) < 0.5
    tracking = np.where(contact, np.abs(RNG.normal(0.9, 0.5, n)),
                        np.abs(RNG.normal(0.0, 0.18, n)))
    order = np.argsort(tracking)
    ranks = np.empty(n)
    ranks[order] = np.arange(1, n + 1)
    n_pos = int(contact.sum())
    n_neg = n - n_pos
    auc = float((ranks[contact].sum() - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg))
    thr = 3 * 0.18
    tpr = float(np.mean(tracking[contact] > thr))
    fpr = float(np.mean(tracking[~contact] > thr))
    sig0, sig_probe, tau = 2.0, 1.2, 2.0
    from math import erf, sqrt
    succ = []
    for k in range(0, 4):
        prec = 1 / sig0 ** 2 + k / sig_probe ** 2
        sig = (1 / prec) ** 0.5
        succ.append(float(erf(tau / (sig * sqrt(2)))))
    return {
        "contact_auc": auc, "tpr_at_thr": tpr, "fpr_at_thr": fpr,
        "threshold": thr,
        "success_vs_n_contact_probes": succ,
        "sigma_prior_mm": sig0, "sigma_probe_mm": sig_probe,
    }


if __name__ == "__main__":
    res = {
        "note": "self-built mechanism toy; not robot/dataset/leaderboard",
        "seed": 20261214,
        "A_conformal_gate": part_a(),
        "B_symmetry_confident_wrong": part_b(),
        "C_exchangeability_break": part_c(),
        "D_contact_proxy": part_d(),
    }
    with open(OUT, "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res, indent=1))
