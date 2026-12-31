"""CAAC-CFV-SR (Round 5) synthetic simulation.

Active causal data collection + unified latent action-space coverage.
Pure numpy; no real robot claim -- a controlled synthetic test of the protocol.
"""
import json
import math
import numpy as np
from scipy.spatial import cKDTree

D = 3
LATENT_BOUNDS = np.array([[-1.5, 1.5], [-1.5, 1.5], [0.0, 1.0]])
MODE_CENTERS = np.array([[0.15, 0.10, 0.20], [-0.55, 0.55, 0.50], [0.60, -0.60, 0.65]])
MODE_SIGMA = 0.28
Q_WEIGHTS = np.array([0.70, 0.20, 0.10])
Q_SIGMAS = np.array([0.36, 0.26, 0.20])

EMBODIMENTS = [
    dict(name="single_arm", lo=[-1.0, -1.0, 0.0], hi=[1.0, 1.0, 0.80]),
    dict(name="dual_arm",   lo=[-1.3, -0.9, 0.0], hi=[1.3, 0.9, 1.00]),
    dict(name="mobile",     lo=[-1.4, -1.4, 0.0], hi=[1.4, 1.4, 0.40]),
    dict(name="soft_hand",  lo=[-0.8, -0.8, 0.0], hi=[0.8, 0.8, 1.00]),
    dict(name="quadruped",  lo=[-1.4, -1.0, 0.0], hi=[1.4, 1.0, 0.55]),
]
for i, e in enumerate(EMBODIMENTS):
    rng = np.random.default_rng(100 + i)
    q, _ = np.linalg.qr(rng.normal(size=(D, D)))
    e["R"] = q
    e["scale"] = rng.uniform(0.8, 1.4)
    e["b"] = rng.uniform(-0.4, 0.4, size=D)

RBF_CENTERS = np.random.default_rng(7).uniform(
    low=[-1.5, -1.5, 0.0], high=[1.5, 1.5, 1.0], size=(14, D))


def in_feasible(e, z):
    z = np.atleast_2d(z)
    lo = np.array(e["lo"]) - 1e-9
    hi = np.array(e["hi"]) + 1e-9
    return np.all((z >= lo) & (z <= hi), axis=1)


def sample_feasible(e, n, rng):
    z = rng.uniform(np.array(e["lo"]), np.array(e["hi"]), size=(n * 2, D))
    z = z[in_feasible(e, z)]
    while len(z) < n:
        extra = rng.uniform(np.array(e["lo"]), np.array(e["hi"]), size=(n, D))
        z = np.concatenate([z, extra[in_feasible(e, extra)]])
    return z[:n]


def sample_relevance(e, n, rng):
    """q_e(z): 3-component mixture truncated to feasible action set."""
    out = []
    rare = []
    while len(out) < n:
        k = rng.choice(3, size=n * 2, p=Q_WEIGHTS)
        pts = MODE_CENTERS[k] + rng.normal(scale=Q_SIGMAS[k, None], size=(len(k), D))
        pts[:, 2] = np.clip(pts[:, 2], 0.0, 1.0)
        mask = in_feasible(e, pts)
        for p, kk in zip(pts[mask], k[mask]):
            if len(out) < n:
                out.append(p)
                rare.append(kk == 2)
    return np.array(out), np.array(rare)


def true_success(z):
    z = np.atleast_2d(z)
    d2 = ((z[:, None, :] - MODE_CENTERS[None, :, :]) ** 2).sum(-1)
    g = np.exp(-d2 / (2 * MODE_SIGMA ** 2)).max(axis=1)
    return 1.0 / (1.0 + np.exp(-6.0 * (g - 0.35)))


def features(z):
    z = np.atleast_2d(z)
    x, y, f = z[:, 0], z[:, 1], z[:, 2]
    lin = np.stack([np.ones(len(z)), x, y, f, x * y, x * f, y * f], axis=1)
    d2 = ((z[:, None, :] - RBF_CENTERS[None, :, :]) ** 2).sum(-1)
    rbf = np.exp(-d2 / (2 * 0.55 ** 2))
    return np.concatenate([lin, rbf], axis=1)


class BayesianCausalModel:
    """Diagonal-Gaussian posterior over success/causal-response weights."""
    def __init__(self, dim, prior_prec=1.0, noise=0.10):
        self.dim = dim
        self.lam = prior_prec
        self.s2 = noise ** 2
        self.prec = prior_prec * np.eye(dim)
        self.rhs = np.zeros(dim)

    def update(self, X, y):
        # X: [n, dim], y: [n]
        self.prec = self.lam * np.eye(self.dim) + X.T @ X / self.s2
        self.rhs = X.T @ y / self.s2
        self.cov = np.linalg.inv(self.prec)
        self.mean = self.cov @ self.rhs

    def predict_mean(self, X):
        return X @ self.mean

    def std(self, X):
        return np.sqrt(np.maximum(1e-12, np.einsum("ij,jk,ik->i", X, self.cov, X)))


def prepare_world(rng):
    world = []
    for e in EMBODIMENTS:
        grid, rare = sample_relevance(e, 450, rng)
        cand_q, _ = sample_relevance(e, 450, rng)
        cand_u = sample_feasible(e, 150, rng)
        cand = np.concatenate([cand_q, cand_u], axis=0)
        world.append(dict(
            e=e, grid=grid, rare=rare, cand=cand,
            grid_phi=features(grid), cand_phi=features(cand),
            tree=cKDTree(grid),
        ))
    return world


def run_method(method, budget, seed, world, radius=0.24, alpha=0.70, beta=0.30):
    rng = np.random.default_rng(seed)
    n_e = len(world)
    collected = [[] for _ in range(n_e)]
    ys = [[] for _ in range(n_e)]
    covered = [np.zeros(len(w["grid"]), dtype=bool) for w in world]
    models = [BayesianCausalModel(features(np.zeros((1, D))).shape[1]) for _ in world]
    for m in models:
        m.update(np.zeros((0, features(np.zeros((1, D))).shape[1])), np.zeros(0))

    # Precompute coverage-mask matrices (candidate -> grid samples within radius).
    masks = []
    for w in world:
        tree = cKDTree(w["grid"])
        masks.append(tree.query_ball_point(w["cand"], radius))

    # Passive demonstration pool: central/biased coverage (old R4 collection style).
    demo_pools = []
    if method == "R4_passive_demo":
        for i, w in enumerate(world):
            c = MODE_CENTERS[0]
            pts = c + rng.normal(scale=0.22, size=(budget * 8, D))
            pts[:, 2] = np.clip(pts[:, 2], 0.0, 1.0)
            pts = pts[in_feasible(w["e"], pts)]
            demo_pools.append(pts[:budget])

    for step in range(budget):
        if method == "R4_passive_demo":
            choices = [rng.integers(0, len(pp)) for pp in demo_pools]
            # sample one random pool member for each embodiment? No: choose one on a global schedule.
            e_idx = step % n_e
            pool = demo_pools[e_idx]
            if len(pool) == 0:
                z = sample_feasible(world[e_idx]["e"], 1, rng)[0]
            else:
                z = pool[step % len(pool)]
            chosen = (e_idx, z)
        else:
            # Compute per-candidate acquisition terms, then normalize globally.
            all_scores = []
            for i, w in enumerate(world):
                cg = np.zeros(len(w["cand"]))
                uncov = (~covered[i]).astype(float)
                for ci, idxs in enumerate(masks[i]):
                    if idxs:
                        cg[ci] = uncov[idxs].sum() / len(w["grid"])
                unc = models[i].std(w["cand_phi"])
                if collected[i]:
                    dmin = cKDTree(np.array(collected[i])).query(w["cand"])[0]
                    dup = dmin < 0.025
                    cg = np.where(dup, -1e9, cg)
                    unc = np.where(dup, -1e9, unc)
                all_scores.append((cg, unc))
            max_cg = max(max(float(np.max(cg)) for cg, _ in all_scores), 1e-9)
            max_unc = max(max(float(np.max(unc)) for _, unc in all_scores), 1e-9)
            best_score = -1e18
            chosen = None
            for i, w in enumerate(world):
                cg, unc = all_scores[i]
                if method == "random_uniform":
                    score = rng.random(len(w["cand"]))
                elif method == "coverage_only":
                    score = cg
                elif method == "uncertainty_only":
                    score = unc
                else:
                    score = alpha * cg / max_cg + beta * unc / max_unc
                idx = int(np.argmax(score))
                if score[idx] > best_score:
                    best_score = score[idx]
                    chosen = (i, w["cand"][idx])
        i, z = chosen
        y = float(np.clip(true_success(z)[0] + rng.normal(scale=0.03), 0.0, 1.0))
        collected[i].append(z)
        ys[i].append(y)
        # update coverage
        for idxs in masks[i]:
            pass
        dist, _ = cKDTree(np.array(collected[i])).query(world[i]["grid"])
        covered[i] = dist <= radius
        # update posterior
        X = features(np.array(collected[i]))
        models[i].update(X, np.array(ys[i]))

    # evaluate
    covs, rares, uncs, succs, maes = [], [], [], [], []
    for i, w in enumerate(world):
        covs.append(covered[i].mean())
        if w["rare"].any():
            rares.append(covered[i][w["rare"]].mean())
        grid_phi = w["grid_phi"]
        uncs.append(float(models[i].std(grid_phi).mean()))
        test, _ = sample_relevance(w["e"], 350, rng)
        phi_test = features(test)
        pred = models[i].predict_mean(phi_test)
        true = true_success(test)
        maes.append(float(np.mean(np.abs(pred - true))))
        # conservative best-action selection over feasible candidate pool
        cand_phi = w["cand_phi"]
        lcb = models[i].predict_mean(cand_phi) - 0.5 * models[i].std(cand_phi)
        z_star = w["cand"][int(np.argmax(lcb))]
        succs.append(float(true_success(z_star)[0]))
    return dict(
        coverage=float(np.mean(covs)),
        rare_coverage=float(np.mean(rares)) if rares else float("nan"),
        uncertainty=float(np.mean(uncs)),
        model_mae=float(np.mean(maes)),
        deploy_success=float(np.mean(succs)),
        per_emb_cov=covs,
    )


def transfer_test(budget, seed, world):
    """Leave-out embodiment transfer: unified latent action adapter vs native coords."""
    rng = np.random.default_rng(seed)
    # Collect full-active data on embodiments 0..3; hold out 4.
    res = run_method("R5_full", budget, seed, world)
    # Reconstruct collected data deterministically is awkward; recollect with a light copy.
    # Use direct active collection helper:
    n_e = len(world)
    collected_latent = [[] for _ in range(n_e)]
    collected_native = [[] for _ in range(n_e)]
    ys = [[] for _ in range(n_e)]
    covered = [np.zeros(len(w["grid"]), dtype=bool) for w in world]
    phi_dim = features(np.zeros((1, D))).shape[1]
    models = [BayesianCausalModel(phi_dim) for _ in world]
    for m in models:
        m.update(np.zeros((0, phi_dim)), np.zeros(0))
    masks = []
    for w in world:
        tree = cKDTree(w["grid"])
        masks.append(tree.query_ball_point(w["cand"], 0.24))
    for step in range(budget):
        best = (-1e18, None)
        for i, w in enumerate(world):
            uncov = (~covered[i]).astype(float)
            cg = np.array([uncov[idxs].sum() / len(w["grid"]) if idxs else 0.0 for idxs in masks[i]])
            unc = models[i].std(w["cand_phi"])
            score = 0.70 * cg / (cg.max() + 1e-9) + 0.30 * unc / (unc.max() + 1e-9)
            if collected_latent[i]:
                dmin = cKDTree(np.array(collected_latent[i])).query(w["cand"])[0]
                score = np.where(dmin < 0.025, -1e9, score)
            j = int(np.argmax(score))
            if score[j] > best[0]:
                best = (score[j], (i, w["cand"][j]))
        i, z = best[1]
        y = float(np.clip(true_success(z)[0] + rng.normal(scale=0.03), 0.0, 1.0))
        collected_latent[i].append(z)
        e = world[i]["e"]
        a = e["scale"] * (e["R"] @ z) + e["b"]
        collected_native[i].append(a)
        ys[i].append(y)
        covered[i] = cKDTree(np.array(collected_latent[i])).query(world[i]["grid"])[0] <= 0.24
        models[i].update(features(np.array(collected_latent[i])), np.array(ys[i]))

    # shared model with adapter: train on latent features of e=0..3, test on held-out e=4 latent
    X_lat = np.concatenate([features(np.array(collected_latent[i])) for i in range(4)])
    y_all = np.concatenate([np.array(ys[i]) for i in range(4)])
    adapter_model = BayesianCausalModel(phi_dim)
    adapter_model.update(X_lat, y_all)
    # without adapter: native coords, shared features; held-out actions live in its own native frame.
    def native_features(a):
        return features(a)
    X_nat = np.concatenate([native_features(np.array(collected_native[i])) for i in range(4)])
    native_model = BayesianCausalModel(phi_dim)
    native_model.update(X_nat, y_all)

    held = world[4]
    test, _ = sample_relevance(held["e"], 400, rng)
    # with adapter: predict in latent directly
    z_a = test[int(np.argmax(adapter_model.predict_mean(features(test))))]
    s_adapter = float(true_success(z_a)[0])
    # without adapter: model scores native coordinates a; map a back through inverse adapter for truth
    e = held["e"]
    A = test * e["scale"] @ e["R"].T + e["b"]  # z -> native
    pred_nat = native_model.predict_mean(native_features(A))
    a_star = A[int(np.argmax(pred_nat))]
    z_back = e["R"].T @ ((a_star - e["b"]) / e["scale"])
    s_native = float(true_success(z_back)[0])
    return dict(adapter_transfer=s_adapter, native_transfer=s_native)


def main():
    methods = ["R5_full", "coverage_only", "uncertainty_only", "random_uniform", "R4_passive_demo"]
    seeds = [0, 1, 2, 3, 4]
    budget = 150
    results = {m: {"coverage": [], "rare_coverage": [], "uncertainty": [], "model_mae": [], "deploy_success": []}
               for m in methods}
    for seed in seeds:
        world = prepare_world(np.random.default_rng(2026 + seed))
        for m in methods:
            r = run_method(m, budget, 1000 + seed, world)
            for k in results[m]:
                results[m][k].append(r[k])
    out = {}
    for m in methods:
        out[m] = {k: {"mean": float(np.mean(v)), "std": float(np.std(v))}
                  for k, v in results[m].items()}

    trans = []
    for seed in seeds:
        world = prepare_world(np.random.default_rng(2026 + seed))
        trans.append(transfer_test(budget, 2000 + seed, world))
    out["transfer"] = {
        "adapter": {"mean": float(np.mean([t["adapter_transfer"] for t in trans])),
                    "std": float(np.std([t["adapter_transfer"] for t in trans]))},
        "native": {"mean": float(np.mean([t["native_transfer"] for t in trans])),
                   "std": float(np.std([t["native_transfer"] for t in trans]))},
    }

    # budget curve for R5_full vs random vs passive
    curve = {}
    for b in [50, 100, 150, 200]:
        curve[str(b)] = {}
        for m in ["R5_full", "random_uniform", "R4_passive_demo"]:
            vals = []
            for seed in seeds[:3]:
                world = prepare_world(np.random.default_rng(2026 + seed))
                r = run_method(m, b, 3000 + seed, world)
                vals.append(r["coverage"])
            curve[str(b)][m] = float(np.mean(vals))
    out["budget_curve"] = curve

    with open("/home/runner/work/xuen/xuen/workspace/caac_cfv_sr_r5_out.json", "w") as f:
        json.dump(out, f, indent=2)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
