#!/usr/bin/env python3
"""Geo-LoRA-Acq (Round 1): parameter-efficient adaptation + active data collection
for cross-task geometric control.

Builds on Geo-Flex-GNN (R7):
- shared geometric backbone f_{theta0} is frozen (GNN encoder distilled to a
  tanh geometric feature map in this synthetic benchmark);
- per-robot/task adaptation is a low-rank adapter (LoRA) on the geometry
  encoder weights, theta = theta0 + (alpha/r) * B A;
- data collection is an active acquisition loop driven by ensemble epistemic
  uncertainty, with an optional D-optimal geometric leverage term for coverage;
  the limited labelling budget is spent on hard / rare collision-geometry
  regimes where the frozen backbone is most wrong.
"""

import time
import numpy as np
from typing import Dict, List, Tuple

D = 10
H = 14
N_REGIMES = 5
REGIME_SCALE = np.array([0.35, 0.50, 0.80, 1.20, 1.60])
REGIME_DIFFICULTY = np.array([0.15, 0.30, 0.55, 0.80, 1.00])
TEST_WEIGHTS = np.array([0.0, 0.0, 0.10, 0.40, 0.50])
POOL_WEIGHTS = np.array([0.15, 0.20, 0.20, 0.25, 0.20])
LABEL_NOISE = 0.06


class World:
    def __init__(self, seed: int):
        rng = np.random.default_rng(seed)
        self.rng = rng
        self.W_base = rng.normal(0, 1.0 / np.sqrt(D), size=(D, H))
        self.w2_base = rng.normal(0, 1.0 / np.sqrt(H), size=(H,))
        self.regime_means = rng.normal(0, 0.6, size=(N_REGIMES, D))
        # target robot geometry shift: low-rank (rank 2) perturbation
        U = rng.normal(0, 1.0, size=(D, 2))
        V = rng.normal(0, 1.0, size=(2, H))
        self.dW = 0.55 * (U @ V) / np.sqrt(D)
        self.W_target = self.W_base + self.dW

    def sample_x(self, regime: int, n: int, rng) -> np.ndarray:
        return self.regime_means[regime] + REGIME_SCALE[regime] * rng.normal(size=(n, D))

    def sample_mixture(self, weights, n, rng):
        regimes = rng.choice(N_REGIMES, size=n, p=weights)
        xs = np.empty((n, D))
        for r in range(N_REGIMES):
            idx = np.where(regimes == r)[0]
            if len(idx):
                xs[idx] = self.sample_x(r, len(idx), rng)
        return xs

    def y_base(self, x):
        return np.tanh(x @ self.W_base) @ self.w2_base

    def y_target(self, x, noise=0.0, rng=None):
        y = np.tanh(x @ self.W_target) @ self.w2_base
        if noise and rng is not None:
            y = y + noise * rng.normal(size=y.shape)
        return y


class Model:
    """f(x)=tanh(x @ W_eff) @ w2, W_eff=W0 + scale*B@A (LoRA) or full W."""

    def __init__(self, W0, w2, mode="lora", rank=2, seed=0):
        self.W0 = W0.copy()
        self.w2 = w2.copy()
        self.mode = mode
        self.rank = rank
        self.scale = 1.0
        rng = np.random.default_rng(seed)
        if mode == "lora":
            self.A = rng.normal(0, 0.15, size=(rank, H))
            self.B = np.zeros((D, rank))
            self.params = {"B": self.B, "A": self.A}
        elif mode == "full":
            self.W = W0.copy() + rng.normal(0, 0.01, size=(D, H))
            self.w2 = w2.copy()
            self.params = {"W": self.W, "w2": self.w2}
        elif mode == "frozen":
            self.params = {}
        else:
            raise ValueError(mode)
        self.m = {k: np.zeros_like(v) for k, v in self.params.items()}
        self.v = {k: np.zeros_like(v) for k, v in self.params.items()}
        self.t = 0

    def effective_W(self):
        if self.mode == "lora":
            return self.W0 + self.scale * (self.params["B"] @ self.params["A"])
        if self.mode == "full":
            return self.params["W"]
        return self.W0

    def forward(self, X):
        return np.tanh(X @ self.effective_W()) @ self.w2

    def loss_grad(self, X, y, wd=1e-4):
        W_eff = self.effective_W()
        Z = X @ W_eff
        T = np.tanh(Z)
        pred = T @ self.w2
        err = pred - y
        n = len(X)
        loss = float(np.mean(err ** 2))
        d_pred = (2.0 / n) * err
        grads = {}
        if self.mode == "lora":
            dW = X.T @ ((d_pred[:, None] * self.w2[None, :]) * (1.0 - T ** 2))
            grads["B"] = self.scale * dW @ self.params["A"].T + wd * self.params["B"]
            grads["A"] = self.scale * self.params["B"].T @ dW + wd * self.params["A"]
        elif self.mode == "full":
            dW = X.T @ ((d_pred[:, None] * self.w2[None, :]) * (1.0 - T ** 2))
            dw2 = T.T @ d_pred
            grads["W"] = dW + wd * self.params["W"]
            grads["w2"] = dw2 + wd * self.params["w2"]
        return loss, grads

    def step(self, grads, lr=0.03, beta1=0.9, beta2=0.999, eps=1e-8):
        self.t += 1
        for k, g in grads.items():
            self.m[k] = beta1 * self.m[k] + (1 - beta1) * g
            self.v[k] = beta2 * self.v[k] + (1 - beta2) * (g ** 2)
            mh = self.m[k] / (1 - beta1 ** self.t)
            vh = self.v[k] / (1 - beta2 ** self.t)
            self.params[k] -= lr * mh / (np.sqrt(vh) + eps)

    def fit(self, X, y, iters=250, lr=0.03, wd=1e-4):
        for _ in range(iters):
            if self.mode == "frozen":
                break
            _, g = self.loss_grad(X, y, wd=wd)
            self.step(g, lr=lr)
        return self


def features(X: np.ndarray, W0: np.ndarray) -> np.ndarray:
    T = np.tanh(X @ W0)
    F = np.concatenate([X / np.sqrt(D), T / np.sqrt(H)], axis=1)
    return F


def ensemble_uncertainty(X_cand, X_lab, y_lab, W0, w2, mode, rank, k=4, base_seed=0):
    preds = []
    n = len(X_lab)
    rng = np.random.default_rng(base_seed)
    for e in range(k):
        idx = rng.integers(0, n, size=n)
        m = Model(W0, w2, mode=mode, rank=rank, seed=base_seed + 101 * e + 7)
        m.fit(X_lab[idx], y_lab[idx], iters=180, lr=0.035)
        preds.append(m.forward(X_cand))
    P = np.stack(preds, axis=0)
    return np.var(P, axis=0)


def acquire(X_pool, X_lab, y_lab, W0, w2, mode, rank, batch, beta, rng, used):
    unc = ensemble_uncertainty(X_pool, X_lab, y_lab, W0, w2, mode, rank, base_seed=int(rng.integers(1e6)))
    F = features(X_pool, W0)
    # normalize features for stable leverage
    F = F / (np.linalg.norm(F, axis=0, keepdims=True) + 1e-8)
    # initial inverse covariance from already selected points
    if used.sum() > 0:
        Fs = F[used]
        M = np.eye(F.shape[1]) + Fs.T @ Fs
    else:
        M = np.eye(F.shape[1])
    Minv = np.linalg.inv(M)
    chosen = []

    def rank01(v):
        order = np.argsort(np.argsort(v))
        return order / max(len(v) - 1, 1)

    u = rank01(unc)
    for _ in range(batch):
        lev = np.einsum("ij,jk,ik->i", F, Minv, F)
        lv = rank01(lev)
        score = u * (1.0 + beta * lv)
        score[used] = -np.inf
        score[chosen] = -np.inf
        i = int(np.argmax(score))
        chosen.append(i)
        f = F[i].reshape(-1, 1)
        Minv = Minv - (Minv @ f @ f.T @ Minv) / (1.0 + (f.T @ Minv @ f).item())
        u[i] = -np.inf
    return np.array(chosen)


def run_method(world, method, rank, total_budget, batch, beta, seed):
    rng = np.random.default_rng(seed + 999)
    if method == "Frozen":
        mode = "frozen"
    elif method.startswith("FullFT"):
        mode = "full"
    else:
        mode = "lora"

    X_pool = world.sample_mixture(POOL_WEIGHTS, 800, rng)
    y_pool_clean = world.y_target(X_pool)
    y_pool = y_pool_clean + LABEL_NOISE * rng.normal(size=len(X_pool))

    X_test = world.sample_mixture(TEST_WEIGHTS, 1200, rng)
    y_test = world.y_target(X_test)

    used = np.zeros(len(X_pool), dtype=bool)
    # bootstrap initial random batch
    init_idx = rng.choice(len(X_pool), size=batch, replace=False)
    used[init_idx] = True
    X_lab = X_pool[used].copy()
    y_lab = y_pool[used].copy()
    curve = {}
    selected_total = used.copy()

    while len(X_lab) < total_budget:
        if method.endswith("Random") or method == "Frozen":
            avail = np.where(~used)[0]
            idx = rng.choice(avail, size=min(batch, len(avail)), replace=False)
        else:
            idx = acquire(X_pool, X_lab, y_lab, world.W_base, world.w2_base,
                          mode, rank, min(batch, total_budget - len(X_lab)),
                          beta, rng, used)
        used[idx] = True
        selected_total[idx] = True
        X_lab = X_pool[used].copy()
        y_lab = y_pool[used].copy()
        # evaluation at intermediate budgets
        if len(X_lab) in (20, 40, 80, total_budget) and len(X_lab) not in curve:
            m_tmp = Model(world.W_base, world.w2_base, mode=mode, rank=rank, seed=seed)
            m_tmp.fit(X_lab, y_lab, iters=260, lr=0.035)
            curve[len(X_lab)] = float(np.mean((m_tmp.forward(X_test) - y_test) ** 2))

    model = Model(world.W_base, world.w2_base, mode=mode, rank=rank, seed=seed)
    model.fit(X_lab, y_lab, iters=320, lr=0.035)
    pred = model.forward(X_test)
    mse = float(np.mean((pred - y_test) ** 2))
    hard = REGIME_DIFFICULTY > 0.5
    # regime-wise error is averaged over test points from hard regimes (weights sample them)
    n_params = sum(v.size for v in model.params.values())
    return {
        "mse": mse,
        "curve": curve,
        "n_params": n_params,
        "n_labels": total_budget,
    }


def main():
    t0 = time.time()
    seeds = [0, 1, 2, 3, 4]
    total_budget = 80
    batch = 10
    beta = 0.0
    rank = 2

    methods = [
        ("B1 Frozen backbone", "Frozen", 0),
        ("B2 Full FT + Random", "FullFTRandom", 0),
        ("B3 Full FT + Active", "FullFTActive", 0),
        ("B4 LoRA + Random", "LoRARandom", rank),
        ("B5 LoRA + Active (ours)", "LoRAActive", rank),
    ]

    print("=" * 78)
    print("Geo-LoRA-Acq Simulation (Round 1) | rank=%d, budget=%d, beta=%.2f, 5 seeds"
          % (rank, total_budget, beta))
    print("=" * 78)
    print("%-28s %14s %16s %12s %10s" % ("Method", "Test MSE", "MSE@budget40", "Params", "Param%"))
    print("-" * 78)
    summary = {}
    for label, method, r in methods:
        mses, hard40s, params = [], [], []
        for s in seeds:
            world = World(seed=s)
            res = run_method(world, method, r, total_budget, batch, beta, seed=s)
            mses.append(res["mse"])
            hard40s.append(res["curve"].get(40, np.nan))
            params.append(res["n_params"])
        m = float(np.mean(mses)); sd = float(np.std(mses))
        h40 = float(np.nanmean(hard40s))
        p = int(np.mean(params))
        pref = 100.0 * p / (D * H + H) if p else 0.0
        print("%-28s %8.4f ± %.4f %16.4f %12d %9.1f%%" % (label, m, sd, h40, p, pref))
        summary[method] = (m, sd, h40, p)

    # Label-efficiency curve for B2/B4/B5
    print("\nLabel efficiency (test MSE vs #labels, mean over 5 seeds):")
    budgets = [20, 40, 80]
    print("%-28s %10s %10s %10s" % ("Method", "N=20", "N=40", "N=80"))
    curves = {}
    for label, method, r in [("B2 Full FT + Random", "FullFTRandom", 0),
                             ("B3 Full FT + Active", "FullFTActive", 0),
                             ("B4 LoRA + Random", "LoRARandom", rank),
                             ("B5 LoRA + Active (ours)", "LoRAActive", rank)]:
        vals = {b: [] for b in budgets}
        for s in seeds:
            world = World(seed=s)
            # run at max budget for curve
            res = run_method(world, method, r, total_budget, batch, beta, seed=s)
            for b in budgets:
                if b in res["curve"]:
                    vals[b].append(res["curve"][b])
        row = [np.mean(vals[b]) if vals[b] else np.nan for b in budgets]
        curves[method] = row
        print("%-28s %10.4f %10.4f %10.4f" % (label, row[0], row[1], row[2]))

    # Rank ablation for LoRA active
    print("\nRank ablation (LoRA + Active, test MSE, 5 seeds):")
    for r in [1, 2, 4, 8]:
        vals = []
        for s in seeds:
            world = World(seed=s)
            vals.append(run_method(world, "LoRAActive", r, total_budget, batch, beta, s)["mse"])
        p = r * (D + H)
        print("  rank=%d  params=%3d  MSE=%.4f ± %.4f" % (r, p, float(np.mean(vals)), float(np.std(vals))))

    # Acquisition beta ablation
    print("\nAcquisition beta ablation (LoRA + Active, test MSE, 5 seeds):")
    for b in [0.0, 0.25, 0.5, 1.0]:
        vals = []
        for s in seeds:
            world = World(seed=s)
            vals.append(run_method(world, "LoRAActive", rank, total_budget, batch, b, s)["mse"])
        print("  beta=%.2f  MSE=%.4f ± %.4f" % (b, float(np.mean(vals)), float(np.std(vals))))

    # Regime-wise error for B1, B2, B5 (seed average)
    print("\nPer-regime MSE (mean over 5 seeds):")
    regimes = range(N_REGIMES)
    print("%-28s " % "Method" + " ".join("R%d   " % r for r in regimes))
    for label, method, r in [("B1 Frozen backbone", "Frozen", 0),
                             ("B2 Full FT + Random", "FullFTRandom", 0),
                             ("B5 LoRA + Active (ours)", "LoRAActive", rank)]:
        row = []
        for reg in regimes:
            vals = []
            for s in seeds:
                world = World(seed=s)
                rng = np.random.default_rng(s + 123)
                if method == "Frozen":
                    mode = "frozen"
                elif method == "FullFTRandom":
                    mode = "full"
                else:
                    mode = "lora"
                X_pool = world.sample_mixture(POOL_WEIGHTS, 800, rng)
                y_pool = world.y_target(X_pool) + LABEL_NOISE * rng.normal(size=len(X_pool))
                used = np.zeros(len(X_pool), dtype=bool)
                init = rng.choice(len(X_pool), size=batch, replace=False)
                used[init] = True
                X_lab, y_lab = X_pool[used], y_pool[used]
                while len(X_lab) < total_budget:
                    if method.endswith("Random") or method == "Frozen":
                        avail = np.where(~used)[0]
                        idx = rng.choice(avail, size=batch, replace=False)
                    else:
                        idx = acquire(X_pool, X_lab, y_lab, world.W_base, world.w2_base,
                                      mode, r, batch, beta, rng, used)
                    used[idx] = True
                    X_lab, y_lab = X_pool[used], y_pool[used]
                m = Model(world.W_base, world.w2_base, mode=mode, rank=r, seed=s)
                m.fit(X_lab, y_lab, iters=320, lr=0.035)
                Xr = world.sample_x(reg, 200, rng)
                vals.append(float(np.mean((m.forward(Xr) - world.y_target(Xr)) ** 2)))
            row.append(float(np.mean(vals)))
        print("%-28s " % label + " ".join("%.3f" % v for v in row))

    print("\nElapsed: %.2fs" % (time.time() - t0))


if __name__ == "__main__":
    main()
