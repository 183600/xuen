#!/usr/bin/env python3
"""SelfReferee / VerifierDistill 机制玩具实验（合成数据，非真机）。

三个机制各自验证一个论断：
  A. 干预一致性蒸馏（ICVD）能否去掉 nuisance 伪相关；
  B. best-of-N 在不可靠裁判下是否 reward hacking，soft 选择能否缓解；
  C. 保形（conformal）选择性预测能否把 false-success 控制在 alpha 内。

运行：PYTHONPATH=../.pylibs python selfreferee_sim.py
"""
from __future__ import annotations

import json
import math
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "selfreferee_results.json")


def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-x))


def fit_logreg(X, y, l2=3e-2, steps=1500, lr=0.6):
    n, d = X.shape
    w = np.zeros(d)
    b = 0.0
    for _ in range(steps):
        p = sigmoid(X @ w + b)
        g = p - y
        w -= lr * (X.T @ g / n + l2 * w)
        b -= lr * float(g.mean())
    return w, b


def gen_correlated(n, p1, p0, rng, signal_sd=1.15):
    z = rng.integers(0, 2, n)
    nuisance = (rng.random(n) < np.where(z == 1, p1, p0)).astype(float)
    x = np.stack([z + rng.normal(0.0, signal_sd, n), nuisance], axis=1)
    return x, z


def accuracy(w, b, X, y):
    return float(((sigmoid(X @ w + b) >= 0.5).astype(int) == y).mean())


def part_a(rng, seed_trials=5):
    rows = []
    for _ in range(seed_trials):
        # natural train/test: nuisance correlated with label
        Xtr, ytr = gen_correlated(4000, 0.85, 0.15, rng)
        Xnat, ynat = gen_correlated(4000, 0.85, 0.15, rng)
        Xanti, yanti = gen_correlated(4000, 0.15, 0.85, rng)

        # naive: natural only
        wn, bn = fit_logreg(Xtr, ytr)
        # ICVD: half natural + half do(nuisance) randomized (label-independent)
        Xr, yr = gen_correlated(2000, 0.5, 0.5, rng)
        Xtr2 = np.concatenate([Xtr[:2000], Xr], axis=0)
        ytr2 = np.concatenate([ytr[:2000], yr], axis=0)
        # shuffle
        perm = rng.permutation(len(ytr2))
        wi, bi = fit_logreg(Xtr2[perm], ytr2[perm])

        rows.append(
            {
                "naive_nat": accuracy(wn, bn, Xnat, ynat),
                "naive_anti": accuracy(wn, bn, Xanti, yanti),
                "icvd_nat": accuracy(wi, bi, Xnat, ynat),
                "icvd_anti": accuracy(wi, bi, Xanti, yanti),
                "naive_nuisance_w": float(wn[1]),
                "icvd_nuisance_w": float(wi[1]),
            }
        )
    keys = rows[0].keys()
    return {k: float(np.mean([r[k] for r in rows])) for k in keys}


def best_of_n(N, mode, beta, trials, rng):
    """mode='independent'：误差与真值独立；mode='hackable'：裁判对 hack 候选系统性乐观。"""
    quality = rng.normal(0.0, 1.0, (trials, N))
    if mode == "independent":
        err = rng.normal(0.0, 1.0, (trials, N))
        true_r = quality
        proxy = quality + err + rng.normal(0.0, 0.2, (trials, N))
    else:
        hack = rng.random((trials, N)) < 0.10
        # hack 候选：真实价值低，但裁判给一个很高的固定分
        true_r = np.where(hack, -2.0, quality)
        proxy = np.where(hack, 2.5 + rng.normal(0.0, 0.1, (trials, N)), quality)
    if beta is None:
        idx = proxy.argmax(axis=1)
    else:
        logits = beta * proxy
        logits -= logits.max(axis=1, keepdims=True)
        p = np.exp(logits)
        p /= p.sum(axis=1, keepdims=True)
        idx = (p.cumsum(axis=1) > rng.random((trials, 1))).argmax(axis=1)
    sel_true = np.take_along_axis(true_r, idx[:, None], axis=1)[:, 0]
    sel_proxy = np.take_along_axis(proxy, idx[:, None], axis=1)[:, 0]
    return {
        "true": float(sel_true.mean()),
        "proxy": float(sel_proxy.mean()),
        "gap": float((sel_proxy - sel_true).mean()),
    }


def part_b(rng):
    trials = 20000
    ns = [1, 2, 4, 8, 16, 32]
    table = {}
    for mode in ["independent", "hackable"]:
        for beta in [None, 2.0, 0.5]:
            key = f"{mode}_beta{('hard' if beta is None else beta)}"
            table[key] = {f"N{n}": best_of_n(n, mode, beta, trials, rng) for n in ns}
    return table


def conformal_once(alpha, ncal, ntest, rng):
    ycal = (rng.random(ncal) < 0.30).astype(int)
    ytest = (rng.random(ntest) < 0.30).astype(int)

    def p_success(y):
        return sigmoid(2.6 * (2 * y - 1) + rng.normal(0.0, 1.4, len(y)))

    pcal = p_success(ycal)
    # predicted prob vector and nonconformity 1 - p(true)
    p_cal_true = np.where(ycal == 1, pcal, 1.0 - pcal)
    scores = 1.0 - p_cal_true
    k = min(ncal, math.ceil((ncal + 1) * (1.0 - alpha)))
    qhat = float(np.sort(scores)[k - 1])

    ptest = p_success(ytest)
    p_test_true = np.where(ytest == 1, ptest, 1.0 - ptest)
    covered = (1.0 - p_test_true) <= qhat

    # declare success iff prediction set is exactly {success}:
    # both classes 0 and 1 must be excluded except 1, i.e. 1-p1<=qhat and 1-p0>qhat
    declare_success = ((1.0 - ptest) <= qhat) & (((1.0 - ptest) > qhat) == False)
    # more explicit: score for class 1 is 1-p1; class 0 is 1-(1-p1)=p1
    score1 = 1.0 - ptest
    score0 = ptest
    set1 = score1 <= qhat
    set0 = score0 <= qhat
    declare = set1 & (~set0)
    false_success = float(((declare) & (ytest == 0)).sum() / max(1, declare.sum()))
    return {
        "alpha": alpha,
        "qhat": qhat,
        "coverage": float(covered.mean()),
        "declare_rate": float(declare.mean()),
        "false_success": false_success,
        "avg_set_size": float((set1.astype(int) + set0.astype(int)).mean()),
    }


def part_c(rng):
    return [conformal_once(a, 2000, 20000, rng) for a in [0.05, 0.10, 0.20]]


def main():
    rng = np.random.default_rng(7)
    out = {
        "part_a_intervention_nuisance": part_a(rng),
        "part_b_best_of_n": part_b(rng),
        "part_c_conformal": part_c(rng),
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
