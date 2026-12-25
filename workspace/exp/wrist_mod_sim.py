#!/usr/bin/env python3
"""Synthetic mechanism check for iteration-6 ideas: W1 wrist-camera local evidence
and M1 modular single-model gating.

NOT robot data and NOT benchmark evidence.  It is a declared-assumption simulation
to check qualitative mechanisms and expose failure modes before any real experiment:
  A. view reliability: head-only / naive wrist-only / reliability-gated multi-view;
  B. calibrated finish-line guard: false intervention vs near-miss rescue;
  C. on-demand wrist branch activation (modular compute budget proxy).

All numbers are explicit assumptions.  See artifact section for interpretation.
"""
import json, math
from pathlib import Path
import numpy as np

OUT = Path(__file__).resolve().parent / "wrist_mod_sim_results.json"
RNG_SEED = 20261225
N = 24000
TAU = 0.45
AXES = 5


def sigmoid(z):
    return 1.0 / (1.0 + np.exp(-np.clip(z, -40, 40)))


def fit_logreg(X, y, l2=1e-3, steps=400, lr=0.25):
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=float)
    mu = X.mean(axis=0)
    sd = X.std(axis=0) + 1e-8
    Xs = (X - mu) / sd
    Xs = np.column_stack([np.ones(len(Xs)), Xs])
    w = np.zeros(Xs.shape[1])
    for _ in range(steps):
        p = sigmoid(Xs @ w)
        grad = Xs.T @ (p - y) / len(y) + l2 * w
        grad[0] -= l2 * w[0]  # do not penalize intercept
        w -= lr * grad
    def pred(Xn):
        Xn = np.asarray(Xn, dtype=float)
        Z = (Xn - mu) / sd
        Z = np.column_stack([np.ones(len(Z)), Z])
        return sigmoid(Z @ w)
    return pred


def auroc(y, s):
    y = np.asarray(y)
    s = np.asarray(s)
    order = np.argsort(s, kind="mergesort")
    ranks = np.empty(len(s), dtype=float)
    ranks[order] = np.arange(1, len(s) + 1)
    # average ties
    _, inv, counts = np.unique(s, return_inverse=True, return_counts=True)
    csum = np.cumsum(counts)
    start = csum - counts
    avg_rank = (start + 1 + csum) / 2.0
    ranks = avg_rank[inv]
    n1 = y.sum()
    n0 = len(y) - n1
    if n1 == 0 or n0 == 0:
        return float("nan")
    return (ranks[y == 1].sum() - n1 * (n1 + 1) / 2.0) / (n1 * n0)


def ece(y, p, bins=10):
    y = np.asarray(y)
    p = np.asarray(p)
    edges = np.linspace(0, 1, bins + 1)
    e = 0.0
    rows = []
    for i in range(bins):
        m = (p >= edges[i]) & (p < edges[i + 1] if i < bins - 1 else p <= 1.0)
        if m.sum() == 0:
            continue
        conf = p[m].mean()
        acc = y[m].mean()
        e += m.mean() * abs(acc - conf)
        rows.append((round(float(conf), 3), round(float(acc), 3), int(m.sum())))
    return float(e), rows


def make_data(rng, n):
    # 5 generalization-like regimes with increasing occlusion / wrist invalidity
    axis = rng.integers(0, AXES, size=n)
    p_occ_h = np.array([0.20, 0.28, 0.35, 0.43, 0.50])[axis]
    p_inv_w = np.array([0.20, 0.27, 0.34, 0.41, 0.48])[axis]
    cal_sd = np.array([0.20, 0.25, 0.30, 0.36, 0.42])[axis]

    # latent residual alignment error; true postcondition = |x| < TAU
    x = rng.normal(0.0, 1.0, size=n)
    y = (np.abs(x) < TAU).astype(int)

    valid_h = (rng.random(n) > p_occ_h).astype(float)
    valid_w = (rng.random(n) > p_inv_w).astype(float)
    bias = rng.normal(0.0, cal_sd)

    m_h = x + np.where(valid_h > 0.5, rng.normal(0, 0.45, n), rng.normal(0, 1.35, n))
    m_w = x + bias + np.where(valid_w > 0.5, rng.normal(0, 0.32, n), rng.normal(0, 1.45, n))

    # observable reliability cues (noisy indicators, not ground-truth validity)
    q_h = np.clip(0.80 * valid_h + 0.20 * (1 - valid_h) + rng.normal(0, 0.16, n), 0, 1)
    q_w = np.clip(0.80 * valid_w + 0.20 * (1 - valid_w) + rng.normal(0, 0.16, n), 0, 1)
    agree = np.exp(-np.abs(m_h - m_w) / 0.9)

    # reliability-weighted fusion (gate weights ~ reliability^2 / noise^2)
    w_h = (q_h ** 2) / (0.45 ** 2)
    w_w = (q_w ** 2) / (0.32 ** 2)
    m_g = (w_h * m_h + w_w * m_w) / (w_h + w_w + 1e-9)
    q_g = np.maximum(q_h, q_w)

    # on-demand wrist activation: when head is unreliable or near decision boundary
    use_w = (q_h < 0.55).astype(float)
    w_h2 = (q_h ** 2) / (0.45 ** 2)
    w_w2 = use_w * (q_w ** 2) / (0.32 ** 2)
    m_mod = (w_h2 * m_h + w_w2 * m_w) / (w_h2 + w_w2 + 1e-9)
    q_mod = np.maximum(q_h, use_w * q_w)

    # optional active verify for uncertain cases: extra wrist look, bias reduced, noise lower
    p_uncertain = (q_mod < 0.62) | (np.abs(m_mod) < 0.55)
    extra_valid = (rng.random(n) > np.minimum(0.75, p_inv_w * 0.6)).astype(float)
    m_v = x + 0.45 * bias + np.where(extra_valid > 0.5, rng.normal(0, 0.20, n), rng.normal(0, 1.0, n))
    w_v = (0.75 * extra_valid + 0.25 * (1 - extra_valid)) * p_uncertain
    w_m = (q_mod ** 2) / (0.42 ** 2)
    m_ver = (w_m * m_mod + w_v * m_v) / (w_m + w_v + 1e-9)
    q_ver = np.maximum(q_mod, 0.75 * p_uncertain * extra_valid)

    return dict(axis=axis, x=x, y=y, valid_h=valid_h, valid_w=valid_w,
                m_h=m_h, m_w=m_w, m_g=m_g, m_mod=m_mod, m_ver=m_ver,
                q_h=q_h, q_w=q_w, q_g=q_g, q_mod=q_mod, q_ver=q_ver,
                agree=agree, use_w=use_w, p_uncertain=p_uncertain, m_v=m_v, extra_valid=extra_valid)


def features(d, method):
    if method == "head_only":
        return np.column_stack([np.abs(d["m_h"]), d["q_h"], np.abs(d["m_h"]) * d["q_h"]])
    if method == "wrist_naive":
        return np.column_stack([np.abs(d["m_w"])])
    if method == "wrist_gated":
        return np.column_stack([np.abs(d["m_w"]), d["q_w"], np.abs(d["m_w"]) * d["q_w"]])
    if method == "multi_fixed":
        mf = 0.5 * (d["m_h"] + d["m_w"])
        return np.column_stack([np.abs(mf), np.abs(d["m_h"]), np.abs(d["m_w"])])
    if method == "multi_gated":
        return np.column_stack([np.abs(d["m_g"]), np.abs(d["m_h"]), np.abs(d["m_w"]),
                                d["q_h"], d["q_w"], d["q_h"] * d["q_w"], d["agree"]])
    if method == "modular_gated":
        return np.column_stack([np.abs(d["m_mod"]), np.abs(d["m_h"]) * (1 - d["use_w"]),
                                np.abs(d["m_w"]) * d["use_w"], d["q_mod"], d["use_w"]])
    if method == "proposed_verify":
        return np.column_stack([np.abs(d["m_ver"]), np.abs(d["m_mod"]), np.abs(d["m_v"]) * d["p_uncertain"],
                                d["q_ver"], d["p_uncertain"], d["use_w"], d["agree"]])
    raise ValueError(method)


def choose_threshold(p, y, max_false_intervention=0.05):
    # accept-finish if p >= t.  false intervention = P(p < t | y=1)
    ys = y == 1
    cand = np.unique(np.quantile(p[ys], np.linspace(0.0, max_false_intervention, 101)))
    best = None
    for t in cand:
        fi = (p[ys] < t).mean()
        if fi <= max_false_intervention + 1e-9:
            # maximize near-miss recall on train
            rec = (p[y == 0] < t).mean() if (y == 0).any() else 0.0
            if best is None or rec > best[0]:
                best = (rec, float(t), float(fi))
    if best is None:
        t = float(p[ys].min())
        return t
    return best[1]


def evaluate_method(d, tr, te, method, max_fi=0.04, rescue=0.65, damage=0.50):
    Xtr = features(d, method)[tr]
    Xte = features(d, method)[te]
    pred = fit_logreg(Xtr, d["y"][tr])
    p_tr = pred(Xtr)
    p_te = pred(Xte)
    y_te = d["y"][te]
    t = choose_threshold(p_tr, d["y"][tr], max_fi)
    accept = p_te >= t
    fi = float((~accept)[y_te == 1].mean()) if (y_te == 1).any() else 0.0
    false_completion = float(accept[y_te == 0].mean()) if (y_te == 0).any() else 0.0
    # near-miss region: false but close to target (progress high, not success)
    x_te = d["x"][te]
    near = (y_te == 0) & (np.abs(x_te) < 1.15)
    near_detect = float((~accept)[near].mean()) if near.any() else 0.0
    rescued = near_detect * near.sum() * rescue / len(y_te)
    lost = fi * (y_te == 1).sum() * damage / len(y_te)
    base = float(y_te.mean())
    final = base + rescued - lost
    e, rows = ece(y_te, p_te)
    return {
        "auroc": round(float(auroc(y_te, p_te)), 4),
        "brier": round(float(np.mean((p_te - y_te) ** 2)), 4),
        "ece": round(e, 4),
        "threshold": round(t, 4),
        "false_intervention": round(fi, 4),
        "false_completion": round(false_completion, 4),
        "near_miss_recall": round(near_detect, 4),
        "base_success": round(base, 4),
        "rescued_success_gain": round(rescued, 4),
        "false_intervention_loss": round(lost, 4),
        "final_success": round(final, 4),
    }, rows


def main():
    rng = np.random.default_rng(RNG_SEED)
    d = make_data(rng, N)
    # stratified train/test by axis
    tr = np.zeros(N, dtype=bool)
    te = np.zeros(N, dtype=bool)
    for a in range(AXES):
        idx = np.where(d["axis"] == a)[0]
        rng.shuffle(idx)
        cut = int(0.6 * len(idx))
        tr[idx[:cut]] = True
        te[idx[cut:]] = True

    methods = ["head_only", "wrist_naive", "wrist_gated", "multi_fixed",
               "multi_gated", "modular_gated", "proposed_verify"]
    results = {}
    all_rows = {}
    for m in methods:
        res, rows = evaluate_method(d, tr, te, m)
        results[m] = res
        all_rows[m] = rows

    # per-axis AUROC for selected methods (shows where wrist evidence helps)
    per_axis_auroc = {}
    for m in ["head_only", "wrist_gated", "multi_gated", "modular_gated", "proposed_verify"]:
        pred = fit_logreg(features(d, m)[tr], d["y"][tr])
        p_te = pred(features(d, m)[te])
        per_axis_auroc[m] = {}
        for a in range(AXES):
            msk = te & (d["axis"] == a)
            per_axis_auroc[m][str(a)] = round(float(auroc(d["y"][msk], p_te[d["axis"][te] == a])), 4)

    # view-stratified diagnostics on the test split
    axis_stats = {}
    for a in range(AXES):
        msk = te & (d["axis"] == a)
        # raw usefulness of wrist vs head conditional on validity
        axis_stats[int(a)] = {
            "n": int(msk.sum()),
            "head_valid_rate": round(float(d["valid_h"][msk].mean()), 3),
            "wrist_valid_rate": round(float(d["valid_w"][msk].mean()), 3),
            "head_mae": round(float(np.mean(np.abs(d["m_h"][msk] - d["x"][msk]))), 3),
            "wrist_mae": round(float(np.mean(np.abs(d["m_w"][msk] - d["x"][msk]))), 3),
            "wrist_mae_valid": round(float(np.mean(np.abs(d["m_w"][msk][d["valid_w"][msk] > 0.5] - d["x"][msk][d["valid_w"][msk] > 0.5]))), 3) if (d["valid_w"][msk] > 0.5).any() else None,
            "wrist_mae_invalid": round(float(np.mean(np.abs(d["m_w"][msk][d["valid_w"][msk] < 0.5] - d["x"][msk][d["valid_w"][msk] < 0.5]))), 3) if (d["valid_w"][msk] < 0.5).any() else None,
        }

    # compute / activation proxy
    activation = {
        "wrist_trigger_rate": round(float(d["use_w"].mean()), 4),
        "verify_trigger_rate": round(float(d["p_uncertain"].mean()), 4),
        "joint_wrist_or_verify": round(float(((d["use_w"] > 0.5) | d["p_uncertain"]).mean()), 4),
        "head_valid_rate": round(float(d["valid_h"].mean()), 4),
        "wrist_valid_rate": round(float(d["valid_w"].mean()), 4),
    }

    # simple p99 budget example (explicit assumptions, ms per chunk boundary)
    # head encode always; wrist branch only when use_w; F1 token on posture-change only;
    # calibrated guard always; ledger always; safety projection always.
    rng2 = np.random.default_rng(7)
    n_chunks = 20000
    base_ms = 22.0 + rng2.normal(0, 3.0, n_chunks)
    wrist_ms = np.where(d["use_w"][:n_chunks] > 0.5, 7.0 + rng2.normal(0, 2.0, n_chunks), 0.0)
    posture_ms = np.where(rng2.random(n_chunks) < 0.25, 4.0 + rng2.normal(0, 1.5, n_chunks), 0.0)
    guard_ms = 1.5 + rng2.normal(0, 0.4, n_chunks)
    ledger_ms = 2.0 + rng2.normal(0, 0.6, n_chunks)
    budget = {
        "gated_p50_ms": round(float(np.percentile(base_ms + wrist_ms + posture_ms + guard_ms + ledger_ms, 50)), 2),
        "gated_p99_ms": round(float(np.percentile(base_ms + wrist_ms + posture_ms + guard_ms + ledger_ms, 99)), 2),
        "always_on_wrist_p99_ms": round(float(np.percentile(base_ms + 7.0 + posture_ms + guard_ms + ledger_ms, 99)), 2),
        "gated_mean_ms": round(float((base_ms + wrist_ms + posture_ms + guard_ms + ledger_ms).mean()), 2),
        "always_on_wrist_mean_ms": round(float((base_ms + 7.0 + posture_ms + guard_ms + ledger_ms).mean()), 2),
    }

    out = {
        "meta": {
            "seed": RNG_SEED, "n": N, "tau": TAU,
            "note": "synthetic declared-assumption simulation; not robot or benchmark evidence",
            "assumptions": {
                "head_noise_valid": 0.45, "head_noise_occluded": 1.35,
                "wrist_noise_valid": 0.32, "wrist_noise_invalid": 1.45,
                "calibration_bias_sd_by_axis": [0.20, 0.25, 0.30, 0.36, 0.42],
                "head_occlusion_rate_by_axis": [0.20, 0.28, 0.35, 0.43, 0.50],
                "wrist_invalid_rate_by_axis": [0.20, 0.27, 0.34, 0.41, 0.48],
                "rescue_prob_given_detected_near_miss": 0.65,
                "damage_prob_given_false_intervention": 0.50,
                "max_false_intervention_constraint": 0.04,
                "wrist_trigger_rule": "q_h<0.55 (head reliability gate)",
                "verify_trigger_rule": "q_mod<0.62 or |m_mod|<0.55",
            },
        },
        "methods": results,
        "calibration_bins": all_rows,
        "per_axis_auroc": per_axis_auroc,
        "axis_stats": axis_stats,
        "activation": activation,
        "budget_proxy_ms": budget,
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2)[:6000])


if __name__ == "__main__":
    main()
