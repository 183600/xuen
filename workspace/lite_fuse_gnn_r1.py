#!/usr/bin/env python3
"""LiteFuse-GNN (Round 1): lightweight structure + technology fusion on Geo-Flex-GNN.

Builds on R7 Geo-Flex-GNN and R6 DIM-MW.
Inspiration words: lightweight structure, technology fusion.

The experiment is a self-contained synthetic benchmark:
  - heterogeneous modalities: geometric graph G, intent belief b(phi),
    morphology soft/hard ratio sigma, task context
  - top-k sparse graph + low-rank skeleton + energy-gated modality fusion
  - knowledge distillation from a dense Geo-Flex teacher + budget-aware early exit
"""

from __future__ import annotations

import math
from typing import Dict, List, Optional, Sequence, Set, Tuple

import numpy as np

SEED = 20261230
N_CLASSES = 5
RUN_HIST = 6
RUN_TASK = 3
N_INTENT = 4
K_SPARSE = 2
LOW_RANK = 4
FUSE_DIM = 8

EPS = 1e-12


# ----------------------------------------------------------------------------
# basic utilities
# ----------------------------------------------------------------------------
def softmax(z: np.ndarray, axis: int = -1) -> np.ndarray:
    z = z - z.max(axis=axis, keepdims=True)
    e = np.exp(z)
    return e / np.maximum(e.sum(axis=axis, keepdims=True), EPS)


def onehot(y: np.ndarray, n: int = N_CLASSES) -> np.ndarray:
    out = np.zeros((len(y), n))
    out[np.arange(len(y)), y] = 1.0
    return out


def macro_f1(y_true: np.ndarray, y_pred: np.ndarray, n: int = N_CLASSES) -> float:
    f1s = []
    for c in range(n):
        tp = np.sum((y_true == c) & (y_pred == c))
        fp = np.sum((y_true != c) & (y_pred == c))
        fn = np.sum((y_true == c) & (y_pred != c))
        denom = 2 * tp + fp + fn
        f1s.append(0.0 if denom == 0 else 2 * tp / denom)
    return float(np.mean(f1s))


def ece(probs: np.ndarray, labels: np.ndarray, n_bins: int = 10) -> float:
    conf = probs.max(axis=1)
    pred = probs.argmax(axis=1)
    correct = (pred == labels).astype(float)
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    out = 0.0
    for i in range(n_bins):
        m = (conf > bins[i]) & (conf <= bins[i + 1] + (1e-9 if i == n_bins - 1 else 0))
        if np.any(m):
            out += m.mean() * abs(correct[m].mean() - conf[m].mean())
    return float(out)


def bootstrap_ci(correct: np.ndarray, rng: np.random.Generator,
                 n_boot: int = 1000) -> Tuple[float, float]:
    n = len(correct)
    idx = rng.integers(0, n, size=(n_boot, n))
    acc = correct[idx].mean(axis=1)
    return float(np.percentile(acc, 2.5)), float(np.percentile(acc, 97.5))


def paired_bootstrap_p(c1: np.ndarray, c2: np.ndarray,
                       rng: np.random.Generator, n_boot: int = 2000) -> float:
    d = c1.astype(float) - c2.astype(float)
    n = len(d)
    idx = rng.integers(0, n, size=(n_boot, n))
    means = d[idx].mean(axis=1)
    if np.mean(means) >= 0:
        return float(np.mean(means <= 0))
    return float(np.mean(means >= 0))


def hypervolume(costs: np.ndarray, errors: np.ndarray,
                ref: Tuple[float, float] = (1.0, 1.0)) -> float:
    """2D minimization hypervolume relative to reference point."""
    pts = sorted(zip(costs, errors), key=lambda x: x[0])
    hv = 0.0
    best_e = ref[1]
    for i, (c, e) in enumerate(pts):
        if c >= ref[0] or e >= ref[1]:
            continue
        if e < best_e:
            next_c = ref[0]
            for c2, _ in pts[i + 1:]:
                if c2 > c:
                    next_c = c2
                    break
            hv += (next_c - c) * (ref[1] - e)
            best_e = e
    return float(hv)


# ----------------------------------------------------------------------------
# synthetic multimodal geometric control benchmark
# ----------------------------------------------------------------------------
def make_raw_split(n: int, rng: np.random.Generator, shift: bool = False) -> List[Dict]:
    records = []
    for _ in range(n):
        N = int(rng.integers(10, 17))
        easy = bool(rng.random() < 0.58)
        mu_c = rng.beta(2.0, 4.0, N)
        mu_w = rng.beta(4.0, 2.0, N)
        if shift:
            mu_c = np.clip(mu_c + rng.normal(0.16, 0.12, N), 0.0, 1.0)
            mu_w = np.clip(mu_w - rng.normal(0.12, 0.12, N), 0.0, 1.0)
        pos = rng.uniform(0.0, 1.0, size=(N, 2))
        ratio = np.clip(mu_w / np.maximum(mu_c, 1e-3), 0.0, 5.0)
        narrow = (mu_w < 0.35).astype(float)
        bottleneck = ((mu_w < 0.25) & (mu_c > 0.35)).astype(float)
        X = np.stack([
            mu_c, mu_w, ratio, narrow, bottleneck,
            pos[:, 0], pos[:, 1], (mu_c + mu_w) / 2.0,
        ], axis=1).astype(np.float64)

        D = np.linalg.norm(pos[:, None, :] - pos[None, :, :], axis=-1)
        A_dense = np.exp(-(D ** 2) / (2 * 0.30 ** 2))
        np.fill_diagonal(A_dense, 1.0)
        A_dense /= np.maximum(A_dense.sum(axis=1, keepdims=True), EPS)

        A_sparse = np.zeros_like(A_dense)
        for i in range(N):
            nn = np.argsort(D[i])[1:K_SPARSE + 1]
            A_sparse[i, nn] = 1.0
        A_sparse = np.maximum(A_sparse, A_sparse.T)
        np.fill_diagonal(A_sparse, 1.0)
        A_sparse /= np.maximum(A_sparse.sum(axis=1, keepdims=True), EPS)

        geo_stat = float((A_dense @ ratio).mean())

        k_int = int(rng.integers(0, N_INTENT))
        noise = 0.10 if easy else 0.55
        if shift:
            noise = min(0.85, noise + 0.15)
        prior = rng.dirichlet([0.6] * N_INTENT)
        b = (1.0 - noise) * np.eye(N_INTENT)[k_int] + noise * prior
        b = b / b.sum()

        if easy:
            sigma = float(rng.choice([0.05, 0.95]) + rng.normal(0.0, 0.03))
        else:
            sigma = float(rng.beta(2.0, 2.0))
        if shift:
            sigma = float(np.clip(sigma + 0.12 + rng.normal(0.0, 0.06), 0.0, 1.0))
        sigma = float(np.clip(sigma, 0.0, 1.0))

        task = int(rng.integers(0, RUN_TASK))
        records.append(dict(
            X=X, A_dense=A_dense, A_sparse=A_sparse, b=b, sigma=sigma,
            task=task, geo_stat=geo_stat, easy=easy,
        ))
    return records


def assign_labels(records: List[Dict], thresholds: np.ndarray) -> None:
    for r in records:
        geo_cue = int(np.digitize(r['geo_stat'], thresholds))
        geo_cue = min(max(geo_cue, 0), 4)
        intent_cue = int(np.argmax(r['b'])) % N_CLASSES
        soft_cue = min(2, int(r['sigma'] * 3.0))
        r['y'] = int((geo_cue + intent_cue + soft_cue) % N_CLASSES)


# ----------------------------------------------------------------------------
# fixed lightweight structure: PCA skeleton + random low-rank tendons
# ----------------------------------------------------------------------------
class LightStructure:
    def __init__(self, rng: np.random.Generator):
        # filled after seeing train node features
        self.W_skel = None  # 8 x LOW_RANK
        # low-rank modality tendons to FUSE_DIM
        self.tendon = {}
        for name, din, rank in (
            ('geo', 4 * LOW_RANK, 2),
            ('intent', N_INTENT, 2),
            ('morph', 2, 1),
            ('task', RUN_TASK, 1),
        ):
            U = rng.normal(0.0, 1.0 / math.sqrt(max(din, 1)), size=(din, rank))
            V = rng.normal(0.0, 1.0 / math.sqrt(rank), size=(rank, FUSE_DIM))
            self.tendon[name] = (U, V)

    def fit_skeleton(self, node_features: np.ndarray) -> None:
        Xc = node_features - node_features.mean(axis=0, keepdims=True)
        cov = Xc.T @ Xc / max(len(Xc), 1)
        vals, vecs = np.linalg.eigh(cov)
        order = np.argsort(vals)[::-1][:LOW_RANK]
        self.W_skel = vecs[:, order].astype(np.float64)

    @staticmethod
    def _project(vec: np.ndarray, UV: Tuple[np.ndarray, np.ndarray]) -> np.ndarray:
        U, V = UV
        return (vec @ U) @ V

    def _adapt(self, name: str, vec: np.ndarray) -> np.ndarray:
        e = self._project(vec, self.tendon[name])
        return e / max(np.linalg.norm(e), EPS)

    def n_params(self) -> int:
        p = self.W_skel.size if self.W_skel is not None else 0
        for U, V in self.tendon.values():
            p += U.size + V.size
        return int(p)


# ----------------------------------------------------------------------------
# feature extraction: teacher (dense) vs student (sparse+low-rank+fusion)
# ----------------------------------------------------------------------------
def _apply_edge_drop(A: np.ndarray, p: float, rng: Optional[np.random.Generator]) -> np.ndarray:
    if p <= 0.0 or rng is None:
        return A
    mask = rng.random(A.shape) >= p
    A2 = A * mask
    np.fill_diagonal(A2, 1.0)
    return A2 / np.maximum(A2.sum(axis=1, keepdims=True), EPS)


def _task_onehot(task: int) -> np.ndarray:
    v = np.zeros(RUN_TASK)
    v[task] = 1.0
    return v


def extract_features(records: List[Dict], mode: str, struct: LightStructure,
                     drop: Optional[Set[str]] = None, edge_drop: float = 0.0,
                     rng: Optional[np.random.Generator] = None
                     ) -> Tuple[np.ndarray, float]:
    drop = drop or set()
    feats, costs = [], []

    for r in records:
        X = r['X']
        N = len(X)
        sigma = r['sigma'] if 'morph' not in drop else 0.0
        b = r['b'] if 'intent' not in drop else np.zeros_like(r['b'])
        task = r['task'] if 'task' not in drop else -1
        tvec = _task_onehot(task) if task >= 0 else np.zeros(RUN_TASK)

        if mode == 'teacher':
            A = _apply_edge_drop(r['A_dense'], edge_drop, rng)
            H1 = A @ X
            H2 = A @ H1
            blocks = [
                X.mean(0), H1.mean(0), H2.mean(0),
                H1.std(0), H1.max(0), H1.min(0),
            ]
            g = np.concatenate(blocks)
            f = np.concatenate([g, b, [sigma], tvec])
            # MACs: distance N^2*4, A@X twice N^2*8*2, six pools, MLP
            cost = N * N * 4 + 2 * N * N * 8 + N * 8 * 6
            cost += 56 * 64 + 64 * N_CLASSES
        elif mode in ('student', 'cheap'):
            A = _apply_edge_drop(r['A_sparse'], edge_drop, rng)
            Z0 = X @ struct.W_skel
            if mode == 'student':
                Z1 = A @ Z0
                Z2 = A @ Z1
                g = np.concatenate([Z0.mean(0), Z1.mean(0), Z2.mean(0), Z1.std(0)])
                if 'geo' in drop:
                    g = np.zeros_like(g)
                e_g = struct._adapt('geo', g)
                e_i = struct._adapt('intent', b)
                e_m = struct._adapt('morph', np.array([sigma, sigma ** 2]))
                e_t = struct._adapt('task', tvec)

                w = np.array([1.0 - 0.35 * sigma, 1.0, 0.35 + 0.75 * sigma, 0.55])
                if 'geo' in drop:
                    e_g = np.zeros(FUSE_DIM)
                if 'intent' in drop:
                    e_i = np.zeros(FUSE_DIM)
                if 'morph' in drop:
                    e_m = np.zeros(FUSE_DIM)
                if 'task' in drop:
                    e_t = np.zeros(FUSE_DIM)
                gates = softmax(w / 0.5)
                e_all = np.stack([e_g, e_i, e_m, e_t], axis=0)
                f = (gates[:, None] * e_all).sum(axis=0)

                cost = N * N * 2 + N * 8 * LOW_RANK
                cost += N * K_SPARSE * LOW_RANK * 2 + N * LOW_RANK * 4
                cost += (4 * LOW_RANK) * FUSE_DIM
                cost += N_INTENT * FUSE_DIM + 2 * FUSE_DIM + RUN_TASK * FUSE_DIM
                cost += 4 * FUSE_DIM + FUSE_DIM * 24 + 24 * N_CLASSES
            else:
                g0 = Z0.mean(0)
                g = np.concatenate([g0, b, [sigma], tvec])
                f = g
                cost = N * N * 2 + N * 8 * LOW_RANK + N * LOW_RANK * 2
                cost += 12 * N_CLASSES
        else:
            raise ValueError(mode)

        feats.append(f)
        costs.append(cost)

    return np.asarray(feats), float(np.mean(costs))


# ----------------------------------------------------------------------------
# small MLP with manual backprop + Adam
# ----------------------------------------------------------------------------
class SmallMLP:
    def __init__(self, din: int, hidden: int, dout: int, rng: np.random.Generator):
        s1 = math.sqrt(2.0 / din)
        s2 = math.sqrt(2.0 / max(hidden, 1))
        if hidden > 0:
            self.W1 = rng.normal(0, s1, (din, hidden))
            self.b1 = np.zeros(hidden)
            self.W2 = rng.normal(0, s2, (hidden, dout))
        else:
            self.W1 = None
            self.b1 = None
            self.W2 = rng.normal(0, math.sqrt(1.0 / din), (din, dout))
        self.b2 = np.zeros(dout)
        self.params = self._collect()
        self.m = [np.zeros_like(p) for p in self.params]
        self.v = [np.zeros_like(p) for p in self.params]
        self.t = 0

    def _collect(self) -> List[np.ndarray]:
        if self.W1 is None:
            return [self.W2, self.b2]
        return [self.W1, self.b1, self.W2, self.b2]

    def _scatter(self, params: List[np.ndarray]) -> None:
        self.params = params
        i = 0
        if self.W1 is not None:
            self.W1, self.b1 = params[0], params[1]
            i = 2
        self.W2, self.b2 = params[i], params[i + 1]

    def n_params(self) -> int:
        return int(sum(p.size for p in self.params))

    def forward(self, X: np.ndarray) -> Tuple[np.ndarray, Optional[np.ndarray]]:
        if self.W1 is None:
            return X @ self.W2 + self.b2, None
        z1 = X @ self.W1 + self.b1
        a = np.tanh(z1)
        return a @ self.W2 + self.b2, a

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        logits, _ = self.forward(X)
        return softmax(logits, axis=1)

    def step(self, X: np.ndarray, Y: np.ndarray, lr: float, wd: float = 1e-4) -> float:
        n = len(X)
        logits, a = self.forward(X)
        p = softmax(logits, axis=1)
        loss = float(-np.mean(np.sum(Y * np.log(np.maximum(p, EPS)), axis=1)))
        g_out = (p - Y) / n
        grads = []
        if self.W1 is None:
            gW2 = X.T @ g_out
            gb2 = g_out.sum(0)
            grads = [gW2 + wd * self.W2, gb2]
        else:
            gW2 = a.T @ g_out
            gb2 = g_out.sum(0)
            ga = g_out @ self.W2.T
            gz = ga * (1.0 - a ** 2)
            gW1 = X.T @ gz
            gb1 = gz.sum(0)
            grads = [gW1 + wd * self.W1, gb1, gW2 + wd * self.W2, gb2]
        self.t += 1
        beta1, beta2 = 0.9, 0.999
        new_params = []
        for i, (p, g) in enumerate(zip(self.params, grads)):
            self.m[i] = beta1 * self.m[i] + (1 - beta1) * g
            self.v[i] = beta2 * self.v[i] + (1 - beta2) * (g ** 2)
            mhat = self.m[i] / (1 - beta1 ** self.t)
            vhat = self.v[i] / (1 - beta2 ** self.t)
            new_params.append(p - lr * mhat / (np.sqrt(vhat) + 1e-8))
        self._scatter(new_params)
        return loss


def train_model(X: np.ndarray, targets: np.ndarray, hidden: int,
                rng: np.random.Generator, epochs: int = 220,
                batch: int = 128, lr: float = 0.01) -> SmallMLP:
    model = SmallMLP(X.shape[1], hidden, N_CLASSES, rng)
    n = len(X)
    for ep in range(epochs):
        perm = rng.permutation(n)
        cur_lr = lr * (0.5 ** (ep / max(epochs, 1)))
        for start in range(0, n, batch):
            idx = perm[start:start + batch]
            model.step(X[idx], targets[idx], cur_lr)
    return model


def evaluate(model: SmallMLP, X: np.ndarray, y: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    probs = model.predict_proba(X)
    return probs, probs.argmax(axis=1)


# ----------------------------------------------------------------------------
# main experiment
# ----------------------------------------------------------------------------
def main() -> None:
    rng = np.random.default_rng(SEED)
    print("=" * 78)
    print("LiteFuse-GNN (Round 1): lightweight structure + technology fusion")
    print("=" * 78)

    train_raw = make_raw_split(3200, rng)
    val_raw = make_raw_split(900, rng)
    test_raw = make_raw_split(1500, rng)
    shift_raw = make_raw_split(1200, rng, shift=True)

    all_nodes = np.concatenate([r['X'] for r in train_raw], axis=0)
    struct = LightStructure(rng)
    struct.fit_skeleton(all_nodes)

    geo_stats = np.array([r['geo_stat'] for r in train_raw])
    thresholds = np.quantile(geo_stats, [0.2, 0.4, 0.6, 0.8])
    for split in (train_raw, val_raw, test_raw, shift_raw):
        assign_labels(split, thresholds)

    y_train = np.array([r['y'] for r in train_raw])
    y_val = np.array([r['y'] for r in val_raw])
    y_test = np.array([r['y'] for r in test_raw])
    y_shift = np.array([r['y'] for r in shift_raw])

    Xtr_t, c_tr_t = extract_features(train_raw, 'teacher', struct)
    Xva_t, c_va_t = extract_features(val_raw, 'teacher', struct)
    Xte_t, c_te_t = extract_features(test_raw, 'teacher', struct)
    Xsh_t, c_sh_t = extract_features(shift_raw, 'teacher', struct)

    Xtr_s, c_tr_s = extract_features(train_raw, 'student', struct)
    Xva_s, c_va_s = extract_features(val_raw, 'student', struct)
    Xte_s, c_te_s = extract_features(test_raw, 'student', struct)
    Xsh_s, c_sh_s = extract_features(shift_raw, 'student', struct)

    Xtr_c, c_tr_c = extract_features(train_raw, 'cheap', struct)
    Xva_c, c_va_c = extract_features(val_raw, 'cheap', struct)
    Xte_c, c_te_c = extract_features(test_raw, 'cheap', struct)
    Xsh_c, c_sh_c = extract_features(shift_raw, 'cheap', struct)

    Ytr = onehot(y_train)

    teacher = train_model(Xtr_t, Ytr, hidden=64, rng=rng, epochs=260, lr=0.008)
    p_teacher_train = teacher.predict_proba(Xtr_t)

    # knowledge distillation: soft targets from dense teacher
    T = 2.0
    beta = 0.55
    soft_target = softmax(np.log(np.maximum(p_teacher_train, EPS)) / T)
    mix_target = (1 - beta) * Ytr + beta * soft_target
    student = train_model(Xtr_s, mix_target, hidden=24, rng=rng, epochs=300, lr=0.012)
    scratch = train_model(Xtr_s, Ytr, hidden=24, rng=rng, epochs=300, lr=0.012)
    cheap = train_model(Xtr_c, Ytr, hidden=0, rng=rng, epochs=220, lr=0.02)

    # ---------------- main table ----------------
    rows = []
    preds_store = {}
    for name, model, Xte, Xva, Xsh, cost in (
        ('Geo-Flex Teacher (dense)', teacher, Xte_t, Xva_t, Xsh_t, c_te_t),
        ('LiteFuse (distill)', student, Xte_s, Xva_s, Xsh_s, c_te_s),
        ('LiteFuse (scratch)', scratch, Xte_s, Xva_s, Xsh_s, c_te_s),
        ('LiteFuse+EarlyExit', None, Xte_s, Xva_s, Xsh_s, c_te_s),
    ):
        if model is None:
            continue
        probs, pred = evaluate(model, Xte, y_test)
        preds_store[name] = pred
        acc = float((pred == y_test).mean())
        lo, hi = bootstrap_ci((pred == y_test).astype(float), np.random.default_rng(SEED + 1))
        params = model.n_params() + (struct.n_params() if 'LiteFuse' in name else 0)
        rows.append(dict(name=name, acc=acc, ci=(lo, hi),
                         f1=macro_f1(y_test, pred), ece=ece(probs, y_test),
                         params=params, flops=cost))
    params_teacher = rows[0]['params']
    flops_teacher = rows[0]['flops']

    print("\n[1] Main comparison (test n=%d)" % len(y_test))
    print(f"{'Model':<26}{'Acc':>8}{'95% CI':>17}{'F1':>8}{'ECE':>8}{'Params':>9}{'FLOPs':>9}")
    print("-" * 85)
    for r in rows:
        ci = f"[{r['ci'][0]:.3f},{r['ci'][1]:.3f}]"
        print(f"{r['name']:<26}{r['acc']:>8.3f}{ci:>17}{r['f1']:>8.3f}"
              f"{r['ece']:>8.3f}{r['params']:>9d}{r['flops']:>9.0f}")
    print("-" * 85)
    for r in rows[1:]:
        print(f"  {r['name']:<22} params={params_teacher / r['params']:.2f}x smaller, "
              f"FLOPs={flops_teacher / r['flops']:.2f}x fewer, "
              f"acc retention={r['acc'] / rows[0]['acc'] * 100:.1f}%")

    # ---------------- distil vs scratch significance ----------------
    c_stu = (preds_store['LiteFuse (distill)'] == y_test).astype(float)
    c_scr = (preds_store['LiteFuse (scratch)'] == y_test).astype(float)
    pval = paired_bootstrap_p(c_stu, c_scr, np.random.default_rng(SEED + 2))
    print(f"\n[2] Distillation test: distill-scratch ΔAcc={c_stu.mean() - c_scr.mean():+.3f}, "
          f"paired-bootstrap p={pval:.4f}")

    # ---------------- modality fusion ablation ----------------
    print("\n[3] Technology fusion ablation (drop one modality at inference)")
    abl_rows = []
    for drop_name in ('geo', 'intent', 'morph', 'task'):
        Xa, _ = extract_features(test_raw, 'student', struct, drop={drop_name})
        probs_a, pred_a = evaluate(student, Xa, y_test)
        acc_a = float((pred_a == y_test).mean())
        abl_rows.append(acc_a)
        print(f"  drop {drop_name:<7}: Acc={acc_a:.3f}  ΔAcc={acc_a - rows[1]['acc']:+.3f}")
    Xfull, _ = extract_features(test_raw, 'student', struct, drop=set())
    pfull, pred_full = evaluate(student, Xfull, y_test)
    print(f"  full fusion : Acc={float((pred_full == y_test).mean()):.3f}")

    # ---------------- robustness: 20% edge dropout ----------------
    print("\n[4] Robustness under 20% edge dropout")
    rob_rng = np.random.default_rng(SEED + 3)
    Xte_t_rob, _ = extract_features(test_raw, 'teacher', struct, edge_drop=0.2, rng=rob_rng)
    Xte_s_rob, _ = extract_features(test_raw, 'student', struct, edge_drop=0.2, rng=rob_rng)
    _, pred_t_rob = evaluate(teacher, Xte_t_rob, y_test)
    _, pred_s_rob = evaluate(student, Xte_s_rob, y_test)
    acc_t_rob = float((pred_t_rob == y_test).mean())
    acc_s_rob = float((pred_s_rob == y_test).mean())
    print(f"  Teacher           Acc={acc_t_rob:.3f}  Δ={acc_t_rob - rows[0]['acc']:+.3f}")
    print(f"  LiteFuse(distill) Acc={acc_s_rob:.3f}  Δ={acc_s_rob - rows[1]['acc']:+.3f}")

    # ---------------- cross-task shift ----------------
    print("\n[5] Cross-task distribution shift")
    probs_ts, pred_ts = evaluate(teacher, Xsh_t, y_shift)
    probs_ss, pred_ss = evaluate(student, Xsh_s, y_shift)
    acc_ts = float((pred_ts == y_shift).mean())
    acc_ss = float((pred_ss == y_shift).mean())
    print(f"  Teacher           Acc={acc_ts:.3f}  ECE={ece(probs_ts, y_shift):.3f}  "
          f"ΔAcc={acc_ts - rows[0]['acc']:+.3f}")
    print(f"  LiteFuse(distill) Acc={acc_ss:.3f}  ECE={ece(probs_ss, y_shift):.3f}  "
          f"ΔAcc={acc_ss - rows[1]['acc']:+.3f}")

    # ---------------- budget-aware early exit ----------------
    p_cheap_val = cheap.predict_proba(Xva_c)
    conf_val = p_cheap_val.max(axis=1)
    pred_val_cheap = p_cheap_val.argmax(axis=1)
    p_full_val = student.predict_proba(Xva_s)
    acc_full_val = float((p_full_val.argmax(axis=1) == y_val).mean())
    best = None
    for tau in np.linspace(0.50, 0.999, 120):
        m = conf_val >= tau
        cov = m.mean()
        err_exit = float((pred_val_cheap[m] != y_val[m]).mean()) if m.any() else 0.0
        # hypothetical val accuracy if nonexited use full model
        acc_mix = float((np.where(m, pred_val_cheap, p_full_val.argmax(axis=1)) == y_val).mean())
        if err_exit <= 0.02 and cov >= 0.25:
            score = cov - 5.0 * max(0.0, acc_full_val - acc_mix)
            if best is None or score > best[0]:
                best = (score, tau, cov, err_exit)
    if best is None:
        tau = 0.95
        best = (0.0, tau, 0.0, 0.0)
    _, tau, cov_val, err_val = best

    p_cheap_test = cheap.predict_proba(Xte_c)
    conf_test = p_cheap_test.max(axis=1)
    pred_cheap_test = p_cheap_test.argmax(axis=1)
    exit_mask = conf_test >= tau
    pred_ee = np.where(exit_mask, pred_cheap_test, pred_full)
    acc_ee = float((pred_ee == y_test).mean())
    cov = float(exit_mask.mean())
    err_exit_test = float((pred_cheap_test[exit_mask] != y_test[exit_mask]).mean()) if exit_mask.any() else 0.0
    cost_ee = cov * c_te_c + (1 - cov) * c_te_s
    params_ee = struct.n_params() + cheap.n_params() + student.n_params()
    probs_ee = np.where(exit_mask[:, None], p_cheap_test, p_full)
    rows.append(dict(name='LiteFuse+EarlyExit', acc=acc_ee, ci=(acc_ee, acc_ee),
                     f1=macro_f1(y_test, pred_ee), ece=ece(probs_ee, y_test),
                     params=params_ee, flops=cost_ee))
    print("\n[6] Budget-aware early exit")
    print(f"  calibrated tau={tau:.3f}, val coverage={cov_val:.3f}, val exit err={err_val:.3f}")
    print(f"  test: Acc={acc_ee:.3f}, coverage={cov:.3f}, exit-err={err_exit_test:.3f}, "
          f"avg FLOPs={cost_ee:.0f} (vs full {c_te_s:.0f}, "
          f"{c_te_s / max(cost_ee, 1):.2f}x speedup)")

    # ---------------- Pareto ----------------
    print("\n[7] Cost-accuracy Pareto (normalized cost = FLOPs/teacher)")
    pts = []
    for r in rows:
        cost = r['flops'] / flops_teacher
        err = 1.0 - r['acc']
        pts.append((cost, err, r['name']))
        print(f"  {r['name']:<26} cost={cost:.3f} error={err:.3f}")
    hv = hypervolume(np.array([p[0] for p in pts]), np.array([p[1] for p in pts]))
    print(f"  hypervolume (ref=[1,1]) = {hv:.4f}")

    # ---------------- structure summary ----------------
    print("\n[8] Structural budget accounting")
    print(f"  sparse k={K_SPARSE} (top-k of dense graph edges), low-rank r={LOW_RANK}, "
          f"fusion dim={FUSE_DIM}")
    print(f"  teacher params={rows[0]['params']}, student params={rows[1]['params']}, "
          f"adapter/skeleton params={struct.n_params()}")
    print(f"  teacher graph edges per node ~N={np.mean([len(r['X']) for r in test_raw]):.1f}, "
          f"student edges <= {K_SPARSE + 1 + K_SPARSE} (sym top-k + self)")

    print("\nDONE")


if __name__ == '__main__':
    main()
