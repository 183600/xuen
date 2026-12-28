#!/usr/bin/env python3
"""Synthetic sanity check for GFA-FedDHAS 3.0 (DynaTherm-FM / DTFM).

Compares:
  - B0: random-shooting dynamics planner (2.9 ANCC style, warm start omitted)
  - B1: pure action-chunk prior ("foundation model" surrogate), no dynamics shield
  - B2: FM prior + best-of-N dynamics verification + safety shield
  - B3: DTFM = FM prior + dynamics-guided refinement + online residual + shield
  - Oracle: model-based expert with true building parameters
Plus a small sample-efficiency test of hybrid physics+residual dynamics vs
black-box linear dynamics on a shifted target building.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Dict, List, Tuple

import numpy as np

M = 4
DT = 5.0 / 60.0  # 5 minutes in hours
T_MAX = 27.5
T_MIN = 15.0
HORIZON = 48
K = 8


def laplacian() -> np.ndarray:
    A = np.zeros((M, M))
    for i in range(M - 1):
        A[i, i + 1] = A[i + 1, i] = 1.0
    D = np.diag(A.sum(axis=1))
    return D - A


L = laplacian()


@dataclass
class Building:
    alpha: np.ndarray  # ambient coupling (1/h)
    beta: float        # neighbor coupling (1/h)
    gamma: np.ndarray  # actuator gain (degC / h per unit action)


def sample_building(rng: np.random.Generator, shift: bool = False) -> Building:
    if shift:
        alpha = rng.uniform(0.32, 0.45, M)     # more leaky / sunnier
        gamma = rng.uniform(1.35, 1.75, M)     # weaker actuators
        beta = rng.uniform(0.20, 0.35)
    else:
        alpha = rng.uniform(0.20, 0.34, M)
        gamma = rng.uniform(1.85, 2.40, M)
        beta = rng.uniform(0.10, 0.24)
    return Building(alpha, float(beta), gamma)


def step_true(b: Building, T: np.ndarray, a: np.ndarray, T_amb: float, q: np.ndarray) -> np.ndarray:
    dT = -b.alpha * (T - T_amb) - b.beta * (L @ T) + b.gamma * a + q
    return T + DT * dT


def expert_action(b: Building, T: np.ndarray, target: np.ndarray, T_amb: float,
                  q: np.ndarray, n_steps: float = 6.0) -> np.ndarray:
    want = (target - T) / (n_steps * DT)
    known = -b.alpha * (T - T_amb) - b.beta * (L @ T) + q
    a = (want - known) / b.gamma
    return np.clip(a, -1.0, 1.0)


def fm_features(T: np.ndarray, target: np.ndarray, T_amb: float) -> np.ndarray:
    return np.concatenate([T, target, [T_amb, 1.0]])


def expert_chunk(b: Building, T: np.ndarray, target: np.ndarray, T_amb: float,
                 q: np.ndarray) -> np.ndarray:
    chunk = []
    x = T.copy()
    for _ in range(K):
        a = expert_action(b, x, target, T_amb, q)
        chunk.append(a)
        x = step_true(b, x, a, T_amb, q)
    return np.stack(chunk)


def make_dataset(rng: np.random.Generator, n_buildings: int, steps_per_building: int):
    X, Y = [], []
    for _ in range(n_buildings):
        b = sample_building(rng)
        T = rng.uniform(19.0, 25.5, M)
        target = rng.uniform(21.0, 23.5, M)
        T_amb = float(rng.uniform(23.5, 28.5))
        q = np.zeros(M)
        for _ in range(steps_per_building):
            X.append(fm_features(T, target, T_amb))
            Y.append(expert_chunk(b, T, target, T_amb, q).reshape(-1))
            a = expert_action(b, T, target, T_amb, q)
            T = step_true(b, T, a, T_amb, q)
            T = np.clip(T, 17.0, 26.5)
            if _ % 12 == 11:
                T = rng.uniform(19.0, 25.5, M)
    return np.asarray(X), np.asarray(Y)


@dataclass
class FMPrior:
    W: np.ndarray

    @classmethod
    def fit(cls, X: np.ndarray, Y: np.ndarray, lam: float = 1e-1) -> "FMPrior":
        Xb = np.hstack([X, np.ones((len(X), 1))])
        A = Xb.T @ Xb + lam * np.eye(Xb.shape[1])
        W = np.linalg.solve(A, Xb.T @ Y)
        return cls(W)

    def chunk(self, T, target, T_amb) -> np.ndarray:
        x = np.concatenate([fm_features(T, target, T_amb), [1.0]])
        return np.clip((x @ self.W).reshape(K, M), -1.0, 1.0)


class HybridDynamics:
    """Hybrid RC + online per-zone residual bias, parameters identified on a short log."""
    def __init__(self, alpha, beta, gamma, bias=None):
        self.alpha = np.asarray(alpha, float)
        self.beta = float(beta)
        self.gamma = np.asarray(gamma, float)
        self.bias = np.zeros(M) if bias is None else np.asarray(bias, float).copy()

    @classmethod
    def identify(cls, transitions: List[Tuple[np.ndarray, np.ndarray, float, np.ndarray]]) -> "HybridDynamics":
        """Fit shared-structure RC model: alpha_m, gamma_m, shared beta, per-zone bias."""
        rows, ys = [], []
        for T, a, T_amb, T_next in transitions:
            Lx = L @ T
            for m in range(M):
                row = np.zeros(3 * M + 1)
                row[m] = -(T[m] - T_amb)
                row[M + m] = a[m]
                row[2 * M] = -Lx[m]
                row[2 * M + 1 - 1 + 1 - 1] = 1.0  # placeholder overwritten below
                rows.append(row)
                ys.append((T_next[m] - T[m]) / DT)
        # include per-zone bias columns explicitly
        rows, ys = [], []
        n_param = 3 * M + M  # alpha(M), gamma(M), beta(1), bias(M)
        for T, a, T_amb, T_next in transitions:
            Lx = L @ T
            for m in range(M):
                row = np.zeros(n_param)
                row[m] = -(T[m] - T_amb)
                row[M + m] = a[m]
                row[2 * M] = -Lx[m]
                row[3 * M + m] = 1.0
                rows.append(row)
                ys.append((T_next[m] - T[m]) / DT)
        A = np.asarray(rows)
        y = np.asarray(ys)
        reg = 1e-4 * np.eye(n_param)
        reg[:2 * M, :2 * M] += 1e-4 * np.eye(2 * M)
        w = np.linalg.solve(A.T @ A + reg, A.T @ y)
        alpha = np.maximum(0.0, w[:M])
        gamma = np.maximum(0.05, w[M:2 * M])
        beta = max(0.0, float(w[2 * M]))
        bias = w[3 * M:4 * M]
        return cls(alpha, beta, gamma, bias)

    def step(self, T, a, T_amb) -> np.ndarray:
        dT = -self.alpha * (T - T_amb) - self.beta * (L @ T) + self.gamma * a + self.bias
        return T + DT * dT

    def update_bias(self, T, a, T_amb, T_next) -> None:
        pred = self.step(T, a, T_amb)
        self.bias = 0.9 * self.bias + 0.1 * (T_next - pred) / DT

    def roll(self, T, chunk, T_amb):
        xs = [T.copy()]
        x = T.copy()
        for a in chunk:
            x = self.step(x, a, T_amb)
            xs.append(x.copy())
        return np.stack(xs)


def cost_of(states: np.ndarray, actions: np.ndarray, target: np.ndarray,
            w_e: float = 0.03, w_safe: float = 50.0) -> float:
    comfort = float(np.mean((states[1:] - target) ** 2))
    energy = float(np.mean(actions ** 2))
    viol = float(np.sum(np.maximum(0.0, states[1:] - T_MAX) ** 2) +
                 np.sum(np.maximum(0.0, T_MIN - states[1:]) ** 2))
    smooth = float(np.mean(np.diff(actions, axis=0) ** 2)) if len(actions) > 1 else 0.0
    return comfort + w_e * energy + 0.01 * smooth + w_safe * viol


def safety_filter(model: HybridDynamics, T, a, T_amb):
    a = np.clip(a, -1.0, 1.0).copy()
    base = T + DT * (-model.alpha * (T - T_amb) - model.beta * (L @ T) + model.bias)
    # upper bound from T_MAX (linear in a)
    hi = (T_MAX - 0.05 - base) / (DT * model.gamma)
    lo = (T_MIN + 0.05 - base) / (DT * model.gamma)
    return np.clip(a, lo, hi)


def finite_diff_guidance(model: HybridDynamics, T, chunk, target, T_amb,
                         prior, lam_prior: float = 0.15, lr: float = 0.08,
                         steps: int = 4) -> np.ndarray:
    """Deterministic dynamics-guided refinement (projected gradient on chunk)."""
    a = chunk.copy()
    eps = 1e-4
    for _ in range(steps):
        base_cost = cost_of(model.roll(T, a, T_amb), a, target)
        grad = np.zeros_like(a)
        for k in range(K):
            for m in range(M):
                a2 = a.copy(); a2[k, m] += eps
                c2 = cost_of(model.roll(T, a2, T_amb), a2, target)
                grad[k, m] = (c2 - base_cost) / eps
        grad += 2 * lam_prior * (a - prior)
        a = np.clip(a - lr * grad, -1.0, 1.0)
    return a


def run_episode(kind: str, b: Building, model: HybridDynamics, fm: FMPrior,
                rng: np.random.Generator, T0, target, T_amb, q):
    T = T0.copy()
    actions = []
    states = [T.copy()]
    n_s = 24
    for t in range(HORIZON):
        if kind == "oracle":
            a = expert_action(b, T, target, T_amb, q)
        elif kind == "fm_only":
            chunk = fm.chunk(T, target, T_amb)
            a = chunk[0]
        elif kind == "random":
            cands = rng.uniform(-1, 1, size=(n_s, K, M))
            best, bc = None, float("inf")
            for c in cands:
                st = model.roll(T, c, T_amb)
                cc = cost_of(st, c, target)
                if cc < bc:
                    bc, best = cc, c
            a = safety_filter(model, T, best[0], T_amb)
        elif kind == "fm_bestofn":
            mean = fm.chunk(T, target, T_amb)
            cands = [mean] + [np.clip(mean + rng.normal(0, 0.2, mean.shape), -1, 1)
                              for _ in range(n_s - 1)]
            best, bc = None, float("inf")
            for c in cands:
                st = model.roll(T, c, T_amb)
                cc = cost_of(st, c, target)
                if cc < bc:
                    bc, best = cc, c
            a = safety_filter(model, T, best[0], T_amb)
        elif kind == "dtfm":
            mean = fm.chunk(T, target, T_amb)
            cands = [mean] + [np.clip(mean + rng.normal(0, 0.15, mean.shape), -1, 1)
                              for _ in range(n_s - 1)]
            best, bc = None, float("inf")
            for c in cands:
                st = model.roll(T, c, T_amb)
                cc = cost_of(st, c, target)
                if cc < bc:
                    bc, best = cc, c
            refined = finite_diff_guidance(model, T, best, target, T_amb,
                                           prior=mean, lam_prior=0.1,
                                           lr=0.05, steps=2)
            a = safety_filter(model, T, refined[0], T_amb)
        else:
            raise ValueError(kind)
        a = np.clip(a, -1.0, 1.0)
        T_next = step_true(b, T, a, T_amb, q)
        model.update_bias(T, a, T_amb, T_next)
        actions.append(a)
        T = T_next
        states.append(T.copy())
    st = np.asarray(states)
    act = np.asarray(actions)
    comfort_err = float(np.mean(np.abs(st[1:] - target)))
    final_err = float(np.mean(np.abs(st[-1] - target)))
    viol = int(np.sum(np.any(st[1:] > T_MAX, axis=1)))
    energy = float(np.mean(np.abs(act)))
    jerk = float(np.mean(np.abs(np.diff(act, axis=0))))
    return dict(comfort_err=comfort_err, final_err=final_err, violation_steps=viol,
                energy=energy, jerk=jerk)


def sample_efficiency(rng: np.random.Generator):
    b = sample_building(rng, shift=True)
    # test set
    def gen(n):
        Ts = rng.uniform(19, 26, (n, M))
        As = rng.uniform(-1, 1, (n, M))
        Tamb = rng.uniform(23.5, 28.5, n)
        Tns = np.stack([step_true(b, Ts[i], As[i], Tamb[i], np.zeros(M))
                        for i in range(n)])
        return Ts, As, Tamb, Tns

    Ts_te, As_te, Ta_te, Tn_te = gen(400)
    out = {}
    for n in [4, 8, 16, 32, 64]:
        Ts, As, Ta, Tn = gen(n)
        # black-box linear per-zone regression + shared? per-zone
        preds_bb = np.zeros_like(Tn_te)
        for m in range(M):
            X = np.column_stack([Ts, As, Ta, np.ones(n)])
            lam = 0.05
            w = np.linalg.solve(X.T @ X + lam * np.eye(X.shape[1]), X.T @ Tn[:, m])
            Xte = np.column_stack([Ts_te, As_te, Ta_te, np.ones(len(Ts_te))])
            preds_bb[:, m] = Xte @ w
        # hybrid physical model
        trans = [(Ts[i], As[i], float(Ta[i]), Tn[i]) for i in range(n)]
        hy = HybridDynamics.identify(trans)
        preds_hy = np.stack([hy.step(Ts_te[i], As_te[i], float(Ta_te[i]))
                             for i in range(len(Ts_te))])
        out[n] = dict(
            blackbox_rmse=float(np.sqrt(np.mean((preds_bb - Tn_te) ** 2))),
            hybrid_rmse=float(np.sqrt(np.mean((preds_hy - Tn_te) ** 2))),
        )
    return out


def main():
    rng = np.random.default_rng(7)
    X, Y = make_dataset(rng, n_buildings=24, steps_per_building=32)
    fm = FMPrior.fit(X, Y, lam=0.3)

    b_source = sample_building(rng, shift=False)
    b_target = sample_building(rng, shift=True)
    # short commissioning log on target building for hybrid ID
    trans = []
    T = rng.uniform(20, 25, M)
    for _ in range(40):
        a = rng.uniform(-0.8, 0.8, M)
        Tamb = float(rng.uniform(29, 34))
        Tn = step_true(b_target, T, a, Tamb, np.zeros(M))
        trans.append((T.copy(), a.copy(), Tamb, Tn.copy()))
        T = np.clip(Tn, 18, 26.5)
    model = HybridDynamics.identify(trans)

    methods = ["random", "fm_only", "fm_bestofn", "dtfm", "oracle"]
    n_ep = 30
    per = {m: [] for m in methods}
    for ep in range(n_ep):
        T0 = rng.uniform(19.0, 25.5, M)
        target = rng.uniform(21.0, 23.0, M)
        T_amb = float(rng.uniform(23.5, 28.5))
        q = np.zeros(M)
        for m in methods:
            per[m].append(run_episode(m, b_target, model, fm,
                                      np.random.default_rng(1000 + ep), T0, target, T_amb, q))
    summary = {}
    for m in methods:
        summary[m] = {k: float(np.mean([r[k] for r in per[m]]))
                      for k in per[m][0]}
    # fm prior transfer error on source vs target (one-step chunk error vs expert)
    errs = {}
    for name, b in [("source", b_source), ("target", b_target)]:
        e = []
        for _ in range(50):
            T = rng.uniform(19.5, 25.5, M)
            target = rng.uniform(21.0, 23.0, M)
            Tamb = float(rng.uniform(23.5, 28.5))
            q = np.zeros(M)
            e.append(np.mean(np.abs(fm.chunk(T, target, Tamb) -
                                    expert_chunk(b, T, target, Tamb, q))))
        errs[name] = float(np.mean(e))

    result = dict(
        fm_chunk_mae=errs,
        control=summary,
        sample_efficiency=sample_efficiency(np.random.default_rng(11)),
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))
    with open("/home/runner/work/xuen/xuen/workspace/exp/dtfm_sim_results.json", "w") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
