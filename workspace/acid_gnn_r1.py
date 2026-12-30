#!/usr/bin/env python3
"""ACID-GNN (Active Collection & Information-Driven Deep Geometric GNN)
Round 1 prototype: active data collection + deep ensemble regression over
geometry descriptors. Pure numpy; reproduces the validation tables in the
artifact section.

Core modules:
  - DeepEnsemble: bootstrap ensemble of MLPs -> predictive mean + epistemic
    uncertainty (deep learning).
  - ActiveDataCollector: acquisition = uncertainty x geometric novelty x
    representativeness / collection cost, plus batch diversity and an
    exploration floor (data collection).
"""
import time
import numpy as np

# ---------------------------------------------------------------------------
# Synthetic geometry-control benchmark
# ---------------------------------------------------------------------------
D = 10
N_CLUSTERS = 5
N_POOL = 1800
N_TEST = 900
N0 = 16
BUDGET = 144
BATCH = 8
K_ENS = 5
HIDDEN = 24
EPOCHS = 90
LR = 0.01
Y_NOISE = 0.12


def make_geometry_pool(rng, n, centers):
    cluster = rng.integers(0, N_CLUSTERS, n)
    x = centers[cluster] + rng.normal(0, 0.55, (n, D))
    return x, cluster


def f_true(x):
    return (
        1.6 * np.sin(1.2 * x[:, 0])
        + 0.9 * x[:, 1] * x[:, 2]
        - 0.6 * x[:, 3] ** 2
        + 0.8 * np.tanh(x[:, 4] - x[:, 5])
        + 0.5 * np.cos(1.7 * x[:, 6])
        + 0.4 * x[:, 7] * x[:, 8]
        - 0.35 * np.abs(x[:, 9])
        + 0.25 * np.sin(x[:, 0] * x[:, 2])
    )


def representativeness(X, k=15):
    """Kernel-free kNN density proxy: high inside dense geometry regions."""
    d2 = ((X[:, None, :] - X[None, :, :]) ** 2).sum(-1)
    np.fill_diagonal(d2, np.inf)
    dk = np.sqrt(np.partition(d2, kth=k, axis=1)[:, k])
    return np.exp(-dk / (np.median(dk) + 1e-9))


def normalized(v):
    v = np.asarray(v, dtype=float)
    return (v - v.min()) / (v.max() - v.min() + 1e-12)


def nearest_distance(X, X_selected):
    if len(X_selected) == 0:
        return np.ones(len(X)) * 1e3
    d2 = ((X[:, None, :] - X_selected[None, :, :]) ** 2).sum(-1)
    return np.sqrt(d2.min(1))


# ---------------------------------------------------------------------------
# Deep learning module: bootstrap deep ensemble of MLPs (manual backprop+Adam)
# ---------------------------------------------------------------------------
class MLP:
    def __init__(self, rng, d=D, h=HIDDEN, lr=LR):
        self.rng = rng
        self.lr = lr
        self.W1 = rng.normal(0, np.sqrt(2.0 / d), (d, h))
        self.b1 = np.zeros(h)
        self.W2 = rng.normal(0, np.sqrt(1.0 / h), (h, 1))
        self.b2 = np.zeros(1)
        self.params = [self.W1, self.b1, self.W2, self.b2]
        self.m = [np.zeros_like(p) for p in self.params]
        self.v = [np.zeros_like(p) for p in self.params]
        self.t = 0

    def forward(self, X):
        z1 = X @ self.W1 + self.b1
        a1 = np.tanh(z1)
        return (a1 @ self.W2 + self.b2).ravel(), a1

    def fit(self, X, y, epochs=EPOCHS, batch=32, wd=1e-4):
        n = len(X)
        for _ in range(epochs):
            idx = self.rng.permutation(n)
            for s in range(0, n, batch):
                b = idx[s:s + batch]
                xb, yb = X[b], y[b]
                pred, a1 = self.forward(xb)
                err = (pred - yb) / len(b)
                gW2 = a1.T @ err[:, None] + wd * self.W2
                gb2 = np.array([err.sum()])
                da1 = err[:, None] @ self.W2.T
                dz1 = da1 * (1 - a1 ** 2)
                gW1 = xb.T @ dz1 + wd * self.W1
                gb1 = dz1.sum(0)
                grads = [gW1, gb1, gW2, gb2]
                self.t += 1
                for i, (p, g) in enumerate(zip(self.params, grads)):
                    self.m[i] = 0.9 * self.m[i] + 0.1 * g
                    self.v[i] = 0.999 * self.v[i] + 0.001 * g * g
                    mh = self.m[i] / (1 - 0.9 ** self.t)
                    vh = self.v[i] / (1 - 0.999 ** self.t)
                    p -= self.lr * mh / (np.sqrt(vh) + 1e-8)
        return self

    def predict(self, X):
        return self.forward(X)[0]


class DeepEnsemble:
    """Bootstrap deep ensemble -> predictive mean + epistemic uncertainty."""
    def __init__(self, k=K_ENS, seed=0):
        self.k = k
        self.rngs = [np.random.default_rng(seed * 1000 + i) for i in range(k)]
        self.models = []

    def fit(self, X, y):
        self.models = []
        n = len(X)
        for rng in self.rngs:
            idx = rng.integers(0, n, n)  # bootstrap sample
            self.models.append(MLP(rng).fit(X[idx], y[idx]))
        return self

    def predict(self, X):
        preds = np.stack([m.predict(X) for m in self.models], axis=0)
        return preds.mean(0), preds.var(0)


# ---------------------------------------------------------------------------
# Data collection module: information-driven active acquisition
# ---------------------------------------------------------------------------
class ActiveDataCollector:
    """ACID acquisition: uncertainty x novelty x representativeness / cost."""
    def __init__(self, alpha=1.0, beta=0.5, rho=0.8, gamma=0.5,
                 explore_ratio=0.10):
        self.alpha, self.beta, self.rho, self.gamma = alpha, beta, rho, gamma
        self.explore_ratio = explore_ratio

    def score(self, X_cand, X_sel, unc, cost, rep):
        nov = nearest_distance(X_cand, X_sel)
        nov = np.clip(nov / (np.median(nov) + 1e-9), 0.0, 3.0)
        u = normalized(unc) + 0.02
        return ((u ** self.alpha) * ((nov + 0.02) ** self.beta)
                * (rep ** self.rho) / (cost ** self.gamma))

    def select(self, rng, X_cand, X_sel, unc, cost, rep, batch=BATCH,
               mode="acid"):
        chosen = []
        available = np.ones(len(X_cand), dtype=bool)
        n_explore = int(round(self.explore_ratio * batch)) if mode == "acid" else 0
        if n_explore > 0:
            avail_idx = np.where(available)[0]
            ex = rng.choice(avail_idx, size=min(n_explore, len(avail_idx)),
                            replace=False)
            chosen.extend(ex.tolist())
            available[ex] = False
        while len(chosen) < batch:
            if mode == "random":
                s = rng.random(len(X_cand))
            elif mode == "unc":
                s = normalized(unc) + 0.02
            elif mode == "nov":
                s = nearest_distance(X_cand, X_sel)
            else:  # acid
                cur_sel = (np.vstack([X_sel, X_cand[chosen]]) if chosen
                           else X_sel)
                s = self.score(X_cand, cur_sel, unc, cost, rep)
                if chosen:
                    d_last = nearest_distance(X_cand, X_cand[chosen])
                    div = np.clip(d_last / (np.median(d_last) + 1e-9), 0, 3)
                    s = s * (div ** 0.5)
            s = np.where(available, s, -1e9)
            i = int(np.argmax(s))
            if s[i] < -1e8:
                break
            chosen.append(i)
            available[i] = False
        return chosen


def run_method(mode, seed=7, collector=None):
    rng = np.random.default_rng(seed)
    centers = np.random.default_rng(20261229).normal(0, 1.25, (N_CLUSTERS, D))
    pool_x, pool_cluster = make_geometry_pool(
        np.random.default_rng(20261230), N_POOL, centers)
    test_x, _ = make_geometry_pool(
        np.random.default_rng(20261231), N_TEST, centers)
    y_pool_true = f_true(pool_x)
    y_test = f_true(test_x)
    cost = np.exp(np.random.default_rng(20261232).normal(0, 0.45, N_POOL))
    rep = representativeness(pool_x)
    collector = collector or ActiveDataCollector()

    selected = rng.choice(N_POOL, size=N0, replace=False).tolist()
    history = []
    for step in range(BUDGET // BATCH):
        X_tr = pool_x[selected]
        y_tr = y_pool_true[selected] + rng.normal(0, Y_NOISE, len(selected))
        ensemble = DeepEnsemble(seed=seed + step).fit(X_tr, y_tr)
        mean_t, unc_t = ensemble.predict(test_x)
        history.append((len(selected),
                        float(np.mean((mean_t - y_test) ** 2)),
                        float(np.mean(np.abs(mean_t - y_test)))))

        mask = np.ones(N_POOL, dtype=bool)
        mask[selected] = False
        cand_idx = np.where(mask)[0]
        _, unc_c = ensemble.predict(pool_x[cand_idx])
        chosen_local = collector.select(
            rng, pool_x[cand_idx], X_tr, unc_c, cost[cand_idx],
            rep[cand_idx], mode=mode)
        selected.extend(cand_idx[chosen_local].tolist())

    X_tr = pool_x[selected]
    y_tr = y_pool_true[selected] + rng.normal(0, Y_NOISE, len(selected))
    ensemble = DeepEnsemble(seed=seed + 99).fit(X_tr, y_tr)
    mean_t, unc_t = ensemble.predict(test_x)
    mse = float(np.mean((mean_t - y_test) ** 2))
    mae = float(np.mean(np.abs(mean_t - y_test)))
    corr = (float(np.corrcoef(unc_t, np.abs(mean_t - y_test))[0, 1])
            if unc_t.std() > 1e-12 else 0.0)
    cov = float(nearest_distance(test_x, X_tr).mean())
    history.append((len(selected), mse, mae))
    return {
        "history": history, "mse": mse, "mae": mae, "cal_corr": corr,
        "coverage": cov, "clusters": len(set(pool_cluster[selected].tolist())),
    }


def main():
    print("=" * 74)
    print("ACID-GNN v1 | active data collection + deep ensemble (Round 1)")
    print("=" * 74)
    t0 = time.time()
    seeds = [7, 13, 29]
    modes = ["random", "unc", "nov", "acid"]
    multi = {m: [run_method(m, s) for s in seeds] for m in modes}
    print(f"Main sweep done in {time.time() - t0:.1f}s")

    budgets = [h[0] for h in multi["random"][0]["history"]]
    print("\n[A] Test MSE vs. collected data budget (3-seed mean)")
    print("  N     " + "   ".join(f"{m:>8s}" for m in modes))
    for bi, n in enumerate(budgets):
        row = [np.mean([r["history"][bi][1] for r in multi[m]]) for m in modes]
        print(f"{n:4d}   " + "   ".join(f"{v:8.4f}" for v in row))

    print("\n[B] Final metrics at N=%d (3-seed mean)" % (N0 + BUDGET))
    print("  method   test_MSE   test_MAE   cal_corr   coverage_dist   clusters")
    for m in modes:
        rs = multi[m]
        print(f"  {m:6s}   {np.mean([r['mse'] for r in rs]):8.4f}   "
              f"{np.mean([r['mae'] for r in rs]):8.4f}   "
              f"{np.mean([r['cal_corr'] for r in rs]):8.4f}   "
              f"{np.mean([r['coverage'] for r in rs]):13.4f}   "
              f"{np.mean([r['clusters'] for r in rs]):8.2f}/5")

    target = 1.15 * np.mean([r["mse"] for r in multi["random"]])
    print(f"\n[C] Sample efficiency to reach test_MSE <= {target:.4f}")
    for m in modes:
        need = []
        for r in multi[m]:
            hit = next((n for n, mse, _ in r["history"] if mse <= target), None)
            need.append(hit if hit is not None else np.nan)
        print(f"  {m:6s}: N = {np.nanmean(need):6.1f}")

    print("\n[D] Mean test MSE over budget trajectory (AUC, lower is better)")
    for m in modes:
        aucs = [np.mean([h[1] for h in r["history"]]) for r in multi[m]]
        print(f"  {m:6s}: {np.mean(aucs):.4f}")

    # Ablations of ACID components (3-seed mean, final MSE / AUC)
    ablations = {
        "full": ActiveDataCollector(),
        "no_rep": ActiveDataCollector(rho=0.0),
        "no_nov": ActiveDataCollector(beta=0.0),
        "no_unc": ActiveDataCollector(alpha=0.0),
        "no_cost": ActiveDataCollector(gamma=0.0),
        "no_explore": ActiveDataCollector(explore_ratio=0.0),
    }
    print("\n[E] ACID ablations (3-seed mean final MSE / trajectory AUC)")
    for name, coll in ablations.items():
        rs = [run_method("acid", s, collector=coll) for s in seeds]
        final = np.mean([r["mse"] for r in rs])
        auc = np.mean([np.mean([h[1] for h in r["history"]]) for r in rs])
        print(f"  {name:11s}: final_MSE={final:.4f}   AUC={auc:.4f}")

    print(f"\nTotal wall time: {time.time() - t0:.1f}s")
    print("[DONE]")


if __name__ == "__main__":
    main()
