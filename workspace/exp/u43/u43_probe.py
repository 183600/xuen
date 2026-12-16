#!/usr/bin/env python3
"""U43 stylized probes: quantization sensitivity, latency budget, weak-label/active annotation.

These are deliberately small, CPU-only, reproducible simulations. They do NOT
claim to measure the real policy; they test the *structure* of the arguments:
  1. per-channel vs per-tensor INT8 and head-vs-backbone sensitivity,
  2. how per-call latency L interacts with action_chunk_size T_a,
  3. how free/weak phase labels + a few active human verifications trade off.

Run:  PYTHONPATH=workspace/.pylibs python3 exp/u43/u43_probe.py
"""
import json
import os
import numpy as np

RNG = np.random.default_rng(20261216)
OUT = os.path.dirname(os.path.abspath(__file__))


# ----------------------------------------------------------------------------
# 1. Quantization sensitivity: a low-rank action head, per-tensor vs per-channel
# ----------------------------------------------------------------------------
def make_head(F=256, T=32, D=7, rank=16, seed=0):
    r = np.random.default_rng(seed)
    U = r.standard_normal((F, rank)) / np.sqrt(rank)
    V = r.standard_normal((rank, T * D))
    # smooth temporal basis so neighbouring timesteps are correlated
    t = np.linspace(0, np.pi, T)[:, None]
    smooth = np.sin(t * (1 + np.arange(D))[None, :])
    W = U @ V
    W = W / (W.std() + 1e-9)
    # give the endgame (last 20% of timesteps) a slightly larger action scale
    scale = np.ones(T * D)
    end = int(T * 0.8)
    scale[end * D:] *= 1.4
    W = W * scale[None, :]
    return W, smooth


def q_sym(W, bits, per_channel):
    qmax = 2 ** (bits - 1) - 1
    if per_channel:
        s = np.abs(W).max(axis=0, keepdims=True) / qmax
    else:
        s = np.abs(W).max() / qmax
    s = np.where(s == 0, 1.0, s)
    return np.clip(np.round(W / s), -qmax - 1, qmax) * s


def q_act(x, bits):
    qmax = 2 ** (bits - 1) - 1
    s = np.abs(x).max(axis=1, keepdims=True) / qmax
    s = np.where(s == 0, 1.0, s)
    return np.clip(np.round(x / s), -qmax - 1, qmax) * s


def weighted_err(y, yh, T, D, endgame_weight=3.0):
    e = ((yh - y) ** 2).mean()
    base = (y ** 2).mean()
    # endpoint = last timestep
    ep = ((yh[:, -D:] - y[:, -D:]) ** 2).mean() / (y[:, -D:] ** 2).mean()
    # endgame-weighted per-timestep error
    w = np.ones(T)
    w[int(T * 0.8):] = endgame_weight
    w = np.repeat(w, D)[None, :]
    ew = ((yh - y) ** 2 * w).sum() / (y ** 2 * w).sum()
    return float(np.sqrt(e / base)), float(np.sqrt(ep)), float(np.sqrt(ew))


def quant_experiment(seeds=range(12)):
    rows = {}
    for seed in seeds:
        W, _ = make_head(seed=seed)
        r = np.random.default_rng(1000 + seed)
        x = r.standard_normal((256, W.shape[0]))
        y = x @ W
        configs = {
            "fp32":                 (x, W),
            "head_int8_pertensor":  (x, q_sym(W, 8, False)),
            "head_int8_perchan":    (x, q_sym(W, 8, True)),
            "head_int4_perchan":    (x, q_sym(W, 4, True)),
            "backbone_int8_only":   (q_act(x, 8), W),
            "mixed_backbone8_head8": (q_act(x, 8), q_sym(W, 8, True)),
            "mixed_backbone8_head_fp16": (q_act(x, 8), W),
        }
        for name, (xx, WW) in configs.items():
            yh = xx @ WW
            rel, ep, ew = weighted_err(y, yh, 32, 7)
            rows.setdefault(name, []).append((rel, ep, ew))
    out = {}
    for name, v in rows.items():
        a = np.array(v)
        out[name] = {"rel_mean": a[:, 0].mean(), "rel_std": a[:, 0].std(),
                     "endpoint_mean": a[:, 1].mean(), "endgame_weighted_mean": a[:, 2].mean()}
    return out


# ----------------------------------------------------------------------------
# 2. Latency budget: cycle = T_a/30 + L, effective replanning frequency
# ----------------------------------------------------------------------------
def latency_table():
    rows = []
    for Ta in [4, 8, 16, 32]:
        for L in [10, 20, 30, 60, 120]:
            exec_ms = Ta / 30.0 * 1000.0
            cycle = exec_ms + L
            rows.append({
                "Ta": Ta, "L_ms": L, "exec_ms": round(exec_ms, 1),
                "cycle_ms": round(cycle, 1),
                "replan_hz": round(1000.0 / cycle, 3),
                "duty_pct": round(100.0 * exec_ms / cycle, 1),
            })
    return rows


# ----------------------------------------------------------------------------
# 3. Weak labels + active verification for a binary phase label
# ----------------------------------------------------------------------------
def sigmoid(z):
    return 1.0 / (1.0 + np.exp(-z))


def auc_pr(scores, y):
    order = np.argsort(-scores)
    y = y[order]
    tp = np.cumsum(y)
    fp = np.cumsum(1 - y)
    prec = tp / np.maximum(tp + fp, 1)
    rec = tp / max(y.sum(), 1)
    # average precision
    ap = 0.0
    prev_r = 0.0
    for p, rr in zip(prec, rec):
        ap += p * (rr - prev_r)
        prev_r = rr
    return float(ap)


def ridge_fit(X, y, lam=1.0):
    Xb = np.c_[np.ones(len(X)), X]
    A = Xb.T @ Xb + lam * np.eye(Xb.shape[1])
    return np.linalg.solve(A, Xb.T @ y)


def ridge_score(w, X):
    return np.c_[np.ones(len(X)), X] @ w


def weak_source(y, tpr, tnr, coverage, rng):
    """Return labels in {0,1} or abstain (-1)."""
    n = len(y)
    lab = np.full(n, -1, dtype=int)
    cover = rng.random(n) < coverage
    flip = np.where(y == 1, rng.random(n) > tpr, rng.random(n) > tnr)
    lab[cover] = np.where(flip[cover], 1 - y[cover], y[cover])
    return lab


def _ann_scenario(mu_scale, bias_frac, bias_flip, seeds):
    res = {}
    for seed in seeds:
        r = np.random.default_rng(500 + seed)
        d, n_tr, n_te = 64, 2000, 800
        mu = r.standard_normal(d)
        def sample(n):
            y = (r.random(n) < 0.30).astype(int)
            X = r.standard_normal((n, d)) + y[:, None] * mu * mu_scale
            return X, y
        Xtr, ytr = sample(n_tr)
        Xte, yte = sample(n_te)
        proj = r.standard_normal(d)
        subgroup = (Xtr @ proj > np.quantile(Xtr @ proj, 1 - bias_frac)) if bias_frac else np.zeros(n_tr, bool)
        srcs = [weak_source(ytr, tpr=0.80, tnr=0.90, coverage=0.60, rng=r) for _ in range(4)]
        if bias_frac:
            for s in srcs:
                flip = subgroup & (r.random(n_tr) < bias_flip)
                s[flip] = 1 - s[flip]
        wts = np.array([1.6, 1.0, 1.3, 0.5])
        vote = np.zeros(n_tr); vsum = np.zeros(n_tr)
        for s, w in zip(srcs, wts):
            m = s >= 0; vote[m] += w * s[m]; vsum[m] += w
        fused = np.where(vsum > 0, vote / np.maximum(vsum, 1e-9), 0.5)
        w = ridge_fit(Xtr, fused, lam=2.0)
        res.setdefault("weak", []).append(auc_pr(ridge_score(w, Xte), yte))
        for k in [10, 25, 50, 100, 200]:
            for mode in ["random", "active"]:
                aps = []
                for rep in range(2):
                    rr = np.random.default_rng(9000 + seed * 7 + rep)
                    y_soft = fused.copy()
                    if mode == "random":
                        idx = rr.choice(n_tr, size=k, replace=False)
                    else:
                        sc = ridge_score(w, Xtr)
                        idx = np.argsort(np.abs(sc - 0.5))[:k]
                    y_soft[idx] = ytr[idx]
                    w2 = ridge_fit(Xtr, y_soft, lam=2.0)
                    aps.append(auc_pr(ridge_score(w2, Xte), yte))
                res.setdefault((k, mode), []).append(np.mean(aps))
    out = {("-".join(map(str, k)) if isinstance(k, tuple) else k): float(np.mean(v)) for k, v in res.items()}
    out["coverage"] = [float((s >= 0).mean()) for s in srcs]
    return out


def annotation_experiment(seeds=range(12)):
    return {
        "symmetric_noise": _ann_scenario(0.50, 0.0, 0.0, seeds),
        "systematic_bias": _ann_scenario(0.40, 0.25, 0.55, seeds),
    }


if __name__ == "__main__":
    q = quant_experiment()
    lat = latency_table()
    ann = annotation_experiment()
    result = {"quantization": q, "latency": lat, "annotation": ann}
    with open(os.path.join(OUT, "u43_results.json"), "w") as f:
        json.dump(result, f, indent=2)
    print(json.dumps({"quantization": q, "annotation": ann}, indent=2))
    print("\nlatency highlights:")
    for row in lat:
        if row["L_ms"] in (10, 60) and row["Ta"] in (8, 32):
            print(row)
