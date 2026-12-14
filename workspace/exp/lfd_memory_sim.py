"""Toy 2D validation for 'Demonstration Memory' (retrieval-augmented LfD).

Question: if expert demos never contain interference, can the *demo corpus itself*
supply a valid recovery action after the object is moved, provided we retrieve in
an object-relative (quotient) frame rather than forward a parametric policy?

This is a controlled toy, NOT a robot benchmark. It isolates two mechanisms:
  (1) quotient invariance: key = eef - object (removes absolute object position)
  (2) nonparametric coverage: k-NN over a large ensemble covers perturbed states

Expert policy is deliberately nonlinear (a mode switch near the object), so a
linear behaviour-cloning baseline cannot fit it; this is where retrieval wins.
"""
import json
import numpy as np
from scipy.spatial import cKDTree

rng = np.random.default_rng(0)
DT = 0.15
R_NEAR = 0.35
KAPPA = 0.8
STOP = 0.02
T_MAX = 45


def expert_action(r):
    """r = eef - object (relative vector). Nonlinear mode switch near object."""
    base = -np.clip(r, -1.0, 1.0)
    near = (np.linalg.norm(r) < R_NEAR).astype(float)
    n = np.linalg.norm(base) + 1e-8
    rot = np.stack([-base[..., 1], base[..., 0]], axis=-1) / n[..., None]
    return base + near[..., None] * KAPPA * np.minimum(n, 1.0)[..., None] * rot


def rollout(o, e0, rng_):
    e = e0.copy()
    frames = []
    for _ in range(T_MAX):
        r = e - o
        if np.linalg.norm(r) < STOP:
            break
        a = expert_action(r)
        frames.append((e.copy(), o.copy(), a.copy()))
        e = e + DT * a
    return frames


def build_corpus(n_ep):
    # natural variation: BOTH object and initial eef are random -> the ensemble
    # (not a single demo) spans the state distribution an interference can reach
    frames = []
    for _ in range(n_ep):
        o = rng.uniform(-1, 1, 2)
        e0 = rng.uniform(-1, 1, 2)
        frames.extend(rollout(o, e0, rng))
    E = np.array([f[0] for f in frames])
    O = np.array([f[1] for f in frames])
    A = np.array([f[2] for f in frames])
    return E, O, A


def fit_linear(X, A):
    X1 = np.concatenate([X, np.ones((len(X), 1))], axis=1)
    W, *_ = np.linalg.lstsq(X1, A, rcond=None)
    return W


def lin_pred(W, X):
    X1 = np.concatenate([X, np.ones((len(X), 1))], axis=1)
    return X1 @ W


def knn_action(tree, keys, A, q, k):
    d, idx = tree.query(q, k=min(k, len(A)))
    if np.isscalar(d):
        d, idx = np.array([d]), np.array([idx])
    w = 1.0 / (d + 1e-6)
    w = w / w.sum()
    return (A[idx] * w[:, None]).sum(axis=0), d[0]


def eval_queries(tree_rel, QKEY, A, qlist, delta):
    """object moved by delta (in a random direction); true action must retarget."""
    out = {"retr": [], "lin_rel": [], "lin_abs": [], "abs_retr": [], "stale": [],
           "nn_dist": [], "outside": []}
    return out


def run():
    results = {"config": {"dt": DT, "r_near": R_NEAR, "kappa": KAPPA,
                          "t_max": T_MAX, "note": "toy 2D; not a robot benchmark"}}
    deltas = [0.0, 0.05, 0.1, 0.2, 0.4]
    n_ep_grid = [50, 200, 1000, 5000]
    n_q = 400
    rows = []
    for n_ep in n_ep_grid:
        E, O, A = build_corpus(n_ep)
        # object-relative quotient key and absolute key
        Qr = E - O
        tree_r = cKDTree(Qr)
        tree_abs = cKDTree(E)
        W_rel = fit_linear(Qr, A)
        # absolute BC has no object info: features are eef only (inconsistent labels)
        W_abs = fit_linear(E, A)
        for delta in deltas:
            # sample query states from the demo distribution
            qi = rng.integers(0, len(E), n_q)
            e_q = E[qi].copy()
            o_q = O[qi].copy()
            # interference: move object by delta in random direction
            ang = rng.uniform(0, 2 * np.pi, n_q)
            o2 = o_q + delta * np.stack([np.cos(ang), np.sin(ang)], axis=1)
            r_new = e_q - o2
            a_true = expert_action(r_new)
            a_old = expert_action(e_q - o_q)

            a_retr = np.array([knn_action(tree_r, Qr, A, r, 5)[0] for r in r_new])
            a_absretr = np.array([knn_action(tree_abs, E, A, e, 5)[0] for e in e_q])
            a_linrel = lin_pred(W_rel, r_new)
            a_linabs = lin_pred(W_abs, e_q)
            # stale: keep acting on the pre-interference (wrong) target
            a_stale = a_old

            # coverage: fraction of perturbed relative keys within tau of corpus
            tau = 0.15
            dd, _ = tree_r.query(r_new)
            outside = float(np.mean(dd > tau))
            nn_dist = float(np.mean(dd))

            def err(a):
                return float(np.mean(np.linalg.norm(a - a_true, axis=1)))

            rows.append({
                "n_ep": n_ep, "n_frames": int(len(A)), "delta": delta,
                "err_retrieval": err(a_retr),
                "err_lin_relative": err(a_linrel),
                "err_lin_absolute": err(a_linabs),
                "err_abs_retrieval": err(a_absretr),
                "err_stale": err(a_stale),
                "mean_nn_dist": nn_dist, "frac_outside_tau": outside,
            })
            print(rows[-1], flush=True)
    results["rows"] = rows

    # coverage scaling: mean NN dist vs N at delta=0.2 (already in rows)
    # fit exponent of mean_nn_dist ~ N^-alpha for delta=0.2
    import math
    sub = [r for r in rows if r["delta"] == 0.2]
    xs = [math.log(r["n_frames"]) for r in sub]
    ys = [math.log(r["mean_nn_dist"]) for r in sub]
    xm, ym = sum(xs) / len(xs), sum(ys) / len(ys)
    slope = sum((x - xm) * (y - ym) for x, y in zip(xs, ys)) / sum((x - xm) ** 2 for x in xs)
    results["coverage_exponent_alpha_delta0.2"] = -slope
    json.dump(results, open("lfd_memory_results.json", "w"), indent=1)
    print("alpha(delta=0.2) =", -slope)


if __name__ == "__main__":
    run()
