#!/usr/bin/env python3
"""LiteGeo-Metric v8: 轻量化 Geo-Flex-GNN + 评测指标体系
第 8 轮灵感循环产物（承接第 7 轮 Geo-Flex-GNN，灵感词：轻量化设计 / 评测指标）

核心改动：
1. 轻量化：稀疏图（top-k 邻接）+ 低秩 Flexor 层 + 几何感知知识蒸馏
2. 评测指标：Accuracy/CI、Macro-F1、ECE、Params、FLOPs、鲁棒性、
   跨任务偏移、成本-精度 Pareto 与自适应早退（metric-calibrated）
"""

from __future__ import annotations

import math
from typing import Dict, List, Optional, Tuple

import numpy as np

SEED = 20261230
F_DIM = 8
N_CLASSES = 5
TEMP = 1.5
ALPHA_HARD = 0.5
EPS = 1e-12


# ----------------------------------------------------------------------------
# 1. 合成几何图数据（模拟 Geo-Flex-GNN 的拓扑图 G=(V,E)）
# ----------------------------------------------------------------------------
def make_graphs(n_samples: int, rng: np.random.Generator,
                shift: bool = False) -> List[Dict]:
    graphs = []
    for _ in range(n_samples):
        N = int(rng.integers(10, 15))
        mu_c = rng.beta(2.0, 4.0, N)
        mu_w = rng.beta(4.0, 2.0, N)
        if shift:
            mu_c = np.clip(mu_c + rng.normal(0.0, 0.25, N), 0.0, 1.0)
            mu_w = np.clip(mu_w + rng.normal(0.0, 0.25, N), 0.0, 1.0)
        pts = rng.uniform(0.0, 1.0, size=(N, 2))
        ratio = mu_w / np.maximum(mu_c, 1e-3)
        narrow = (mu_w < 0.35).astype(float)
        bottleneck = ((mu_w < 0.25) & (mu_c > 0.35)).astype(float)
        X = np.stack([
            mu_c, mu_w, np.clip(ratio, 0.0, 5.0), narrow, bottleneck,
            pts[:, 0], pts[:, 1], (mu_c + mu_w) / 2.0,
        ], axis=1)
        # 全连接高斯核邻接（教师用）与 top-k 稀疏邻接（学生用）
        D = np.linalg.norm(pts[:, None, :] - pts[None, :, :], axis=-1)
        A_dense = np.exp(-(D ** 2) / (2 * 0.25 ** 2))
        A_dense = A_dense / (A_dense.max(axis=1, keepdims=True) + EPS)
        np.fill_diagonal(A_dense, 1.0)
        A_dense = A_dense / (A_dense.sum(axis=1, keepdims=True) + EPS)

        k = 2 if not shift else 1
        A_sparse = np.zeros_like(A_dense)
        for i in range(N):
            nn = np.argsort(D[i])[1:k + 1]
            A_sparse[i, nn] = 1.0
        A_sparse = np.maximum(A_sparse, A_sparse.T)
        np.fill_diagonal(A_sparse, 1.0)
        A_sparse = A_sparse / (A_sparse.sum(axis=1, keepdims=True) + EPS)

        graphs.append(dict(X=X, A_dense=A_dense, A_sparse=A_sparse, y=None))
    return graphs


def _hidden_label(X: np.ndarray, A: np.ndarray, rng: np.random.Generator,
                  W_proj: np.ndarray) -> int:
    # 隐标签：邻居聚合特征的二阶统计投影到 2D 后按角度分箱（均衡且强非线性，
    # 需 GNN 非线性才能拟合，单层线性早退分支只能覆盖易分样本）
    M = A @ X
    pool = np.concatenate([M.mean(0), (M ** 2).mean(0)])
    e = pool @ W_proj
    angle = math.atan2(e[1], e[0])
    return int(((angle + math.pi) / (2 * math.pi) * N_CLASSES) % N_CLASSES)


def standardize_graphs(train: List[Dict], others: List[List[Dict]]) -> None:
    allX = np.concatenate([g['X'] for g in train], axis=0)
    mu, sd = allX.mean(0), allX.std(0) + 1e-6
    for ds in [train] + others:
        for g in ds:
            g['X'] = (g['X'] - mu) / sd


def attach_labels(graphs: List[Dict], rng: np.random.Generator,
                  W_proj: np.ndarray, noise: float = 0.03) -> None:
    for g in graphs:
        y = _hidden_label(g['X'], g['A_dense'], rng, W_proj)
        if rng.random() < noise:
            y = int((y + int(rng.integers(1, N_CLASSES))) % N_CLASSES)
        g['y'] = y


# ----------------------------------------------------------------------------
# 2. 轻量化 GCN（可选低秩 Flexor 层）+ 手写反向传播
# ----------------------------------------------------------------------------
def softmax(z: np.ndarray) -> np.ndarray:
    z = z - z.max(axis=-1, keepdims=True)
    e = np.exp(z)
    return e / (e.sum(axis=-1, keepdims=True) + EPS)


class LiteGCN:
    def __init__(self, f_dim: int, hidden: int, n_classes: int,
                 low_rank: Optional[int] = None, seed: int = SEED):
        rng = np.random.default_rng(seed)
        self.f_dim, self.hidden, self.n_classes = f_dim, hidden, n_classes
        self.low_rank = low_rank
        init = np.sqrt(2.0 / f_dim)
        if low_rank is None:
            self.W1 = rng.normal(0, init, (f_dim, hidden))
            self.named = [('W1', self.W1)]
        else:
            self.U = rng.normal(0, init, (f_dim, low_rank))
            self.V = rng.normal(0, np.sqrt(2.0 / low_rank), (low_rank, hidden))
            self.named = [('U', self.U), ('V', self.V)]
        self.b1 = np.zeros(hidden)
        self.W2 = rng.normal(0, np.sqrt(2.0 / hidden), (hidden, n_classes))
        self.b2 = np.zeros(n_classes)
        self.named += [('b1', self.b1), ('W2', self.W2), ('b2', self.b2)]
        self._m = {n: np.zeros_like(p) for n, p in self.named}
        self._v = {n: np.zeros_like(p) for n, p in self.named}
        self._t = 0

    # 参数计数
    def n_params(self) -> int:
        if self.low_rank is None:
            p1 = self.f_dim * self.hidden
        else:
            p1 = self.f_dim * self.low_rank + self.low_rank * self.hidden
        return int(p1 + self.hidden + self.hidden * self.n_classes + self.n_classes)

    # 前向（缓存反向用）
    def forward(self, X: np.ndarray, A: np.ndarray, cache: bool = False):
        if self.low_rank is None:
            W1 = self.W1
        else:
            W1 = self.U @ self.V
        M = X @ W1
        Hpre = A @ M + self.b1
        H1 = np.maximum(Hpre, 0.0)
        z = H1.mean(axis=0)
        logits = z @ self.W2 + self.b2
        if cache:
            return logits, dict(X=X, A=A, M=M, Hpre=Hpre, H1=H1, z=z)
        return logits

    def loss_grad(self, X: np.ndarray, A: np.ndarray, y: int,
                  teacher_logits: Optional[np.ndarray] = None,
                  alpha_hard: float = 1.0) -> Tuple[float, Dict[str, np.ndarray]]:
        logits, c = self.forward(X, A, cache=True)
        p = softmax(logits)
        hard = -math.log(p[y] + EPS)
        dlogits = p - np.eye(self.n_classes)[y]
        if teacher_logits is not None:
            q = softmax(teacher_logits / TEMP)
            p_t = softmax(logits / TEMP)
            # T^2 * KL(q || p_t) 对 logits 的梯度
            dlogits = alpha_hard * dlogits + (1 - alpha_hard) * TEMP * (p_t - q)
            hard = (1 - alpha_hard) * hard - (1 - alpha_hard) * TEMP * np.sum(
                q * np.log((q + EPS) / (p_t + EPS)))

        dW2 = np.outer(c['z'], dlogits)
        db2 = dlogits
        dz = dlogits @ self.W2.T
        dH1 = np.tile(dz / X.shape[0], (X.shape[0], 1))
        dHpre = dH1 * (c['Hpre'] > 0)
        dW1 = X.T @ (c['A'].T @ dHpre)
        db1 = dHpre.sum(axis=0)
        grads = dict(W1=dW1, b1=db1, W2=dW2, b2=db2)
        if self.low_rank is not None:
            grads['U'] = dW1 @ self.V.T
            grads['V'] = self.U.T @ dW1
        return hard, grads

    def zero_grad(self) -> Dict[str, np.ndarray]:
        return {n: np.zeros_like(p) for n, p in self.named}

    def adam_step(self, grads: Dict[str, np.ndarray], lr: float = 0.01,
                  weight_decay: float = 0.0) -> None:
        self._t += 1
        for n, p in self.named:
            g = grads[n]
            self._m[n] = 0.9 * self._m[n] + 0.1 * g
            self._v[n] = 0.999 * self._v[n] + 0.001 * (g * g)
            mhat = self._m[n] / (1 - 0.9 ** self._t)
            vhat = self._v[n] / (1 - 0.999 ** self._t)
            p -= lr * (mhat / (np.sqrt(vhat) + 1e-8) + weight_decay * p)

    def predict_proba(self, X: np.ndarray, A: np.ndarray) -> np.ndarray:
        return softmax(self.forward(X, A))


class LinearProbe:
    """早退分支：池化原始节点特征 + 线性分类器（极低成本）。"""

    def __init__(self, f_dim: int, n_classes: int, seed: int = SEED):
        rng = np.random.default_rng(seed + 1)
        self.W = rng.normal(0, 0.1, (2 * f_dim, n_classes))
        self.b = np.zeros(n_classes)
        self.named = [('W', self.W), ('b', self.b)]
        self._m = {n: np.zeros_like(p) for n, p in self.named}
        self._v = {n: np.zeros_like(p) for n, p in self.named}
        self._t = 0

    @staticmethod
    def feat(X: np.ndarray, A: np.ndarray) -> np.ndarray:
        M = A @ X
        return np.concatenate([M.mean(0), M.max(0)])

    def n_params(self) -> int:
        return int(self.W.size + self.b.size)

    def predict_proba(self, X: np.ndarray, A: np.ndarray) -> np.ndarray:
        return softmax(self.feat(X, A) @ self.W + self.b)

    def train_sample(self, X: np.ndarray, A: np.ndarray, y: int,
                     teacher_logits: Optional[np.ndarray] = None,
                     alpha_hard: float = 1.0) -> float:
        f = self.feat(X, A)
        logits = f @ self.W + self.b
        p = softmax(logits)
        loss = -math.log(p[y] + EPS)
        dlogits = p - np.eye(N_CLASSES)[y]
        if teacher_logits is not None:
            q = softmax(teacher_logits / TEMP)
            p_t = softmax(logits / TEMP)
            dlogits = alpha_hard * dlogits + (1 - alpha_hard) * TEMP * (p_t - q)
            loss = alpha_hard * loss - (1 - alpha_hard) * TEMP * np.sum(
                q * np.log((q + EPS) / (p_t + EPS)))
        gW = np.outer(f, dlogits)
        gb = dlogits
        self._t += 1
        for (n, p_), g in zip(self.named, [gW, gb]):
            self._m[n] = 0.9 * self._m[n] + 0.1 * g
            self._v[n] = 0.999 * self._v[n] + 0.001 * (g * g)
            mhat = self._m[n] / (1 - 0.9 ** self._t)
            vhat = self._v[n] / (1 - 0.999 ** self._t)
            p_ -= 0.02 * mhat / (np.sqrt(vhat) + 1e-8)
        return loss


# ----------------------------------------------------------------------------
# 3. 训练 & 蒸馏
# ----------------------------------------------------------------------------
def train_model(model: LiteGCN, graphs: List[Dict], use_dense: bool,
                teacher_preds: Optional[List[np.ndarray]] = None,
                epochs: int = 45, lr: float = 0.02,
                weight_decay: float = 2e-3,
                mix_sparse: bool = False) -> None:
    rng = np.random.default_rng(SEED + 7)
    order = np.arange(len(graphs))
    for ep in range(epochs):
        rng.shuffle(order)
        for idx in order:
            g = graphs[idx]
            if use_dense and mix_sparse and rng.random() < 0.5:
                A = g['A_sparse']
            else:
                A = g['A_dense'] if use_dense else g['A_sparse']
            t_logits = teacher_preds[idx] if teacher_preds is not None else None
            _, grads = model.loss_grad(
                g['X'], A, g['y'], teacher_logits=t_logits,
                alpha_hard=ALPHA_HARD if t_logits is not None else 1.0)
            model.adam_step(grads, lr=lr, weight_decay=weight_decay)


def teacher_logits_for(teacher: LiteGCN, graphs: List[Dict],
                       use_dense: bool = True) -> List[np.ndarray]:
    return [teacher.forward(g['X'], g['A_dense'] if use_dense else g['A_sparse'])
            for g in graphs]


# ----------------------------------------------------------------------------
# 4. 评测指标
# ----------------------------------------------------------------------------
def expected_calibration_error(probs: np.ndarray, labels: np.ndarray,
                               n_bins: int = 10) -> float:
    conf = probs.max(axis=1)
    pred = probs.argmax(axis=1)
    correct = (pred == labels).astype(float)
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    for b in range(n_bins):
        m = (conf > bins[b]) & (conf <= bins[b + 1]) if b else (conf >= 0) & (conf <= bins[1])
        if m.sum() == 0:
            continue
        ece += (m.sum() / len(labels)) * abs(correct[m].mean() - conf[m].mean())
    return float(ece)


def macro_f1(preds: np.ndarray, labels: np.ndarray, k: int = N_CLASSES) -> float:
    f1s = []
    for c in range(k):
        tp = np.sum((preds == c) & (labels == c))
        fp = np.sum((preds == c) & (labels != c))
        fn = np.sum((preds != c) & (labels == c))
        f1 = 2 * tp / max(2 * tp + fp + fn, 1)
        f1s.append(f1)
    return float(np.mean(f1s))


def bootstrap_ci(correct: np.ndarray, n_boot: int = 1000,
                 seed: int = SEED) -> Tuple[float, float]:
    rng = np.random.default_rng(seed)
    n = len(correct)
    accs = rng.choice(correct, size=(n_boot, n), replace=True).mean(axis=1)
    return float(np.percentile(accs, 2.5)), float(np.percentile(accs, 97.5))


def paired_bootstrap_pvalue(correct_a: np.ndarray, correct_b: np.ndarray,
                            n_boot: int = 1000, seed: int = SEED) -> float:
    rng = np.random.default_rng(seed)
    diff = correct_a.astype(float) - correct_b.astype(float)
    n = len(diff)
    obs = diff.mean()
    boots = rng.choice(diff, size=(n_boot, n), replace=True).mean(axis=1)
    p = 2 * min(np.mean(boots <= 0), np.mean(boots >= 0))
    return float(min(1.0, max(p, 1.0 / n_boot))), float(obs)


def estimate_flops(model: LiteGCN, A: np.ndarray, X: np.ndarray) -> float:
    """单样本前向乘加量估计（稀疏/稠密邻接按非零边数计）。"""
    N = X.shape[0]
    E = float(np.count_nonzero(A))  # 含自环的边数
    if model.low_rank is None:
        f1 = 2 * N * model.f_dim * model.hidden
    else:
        r = model.low_rank
        f1 = 2 * N * model.f_dim * r + 2 * N * r * model.hidden
    mp = 2 * E * model.hidden
    bias = N * model.hidden
    pool = model.hidden
    head = 2 * model.hidden * model.n_classes + model.n_classes
    return float(f1 + mp + bias + pool + head)


def probe_flops(A: np.ndarray, f_dim: int) -> float:
    E = float(np.count_nonzero(A))
    return float(2 * E * f_dim + 4 * f_dim * f_dim + 2 * 2 * f_dim * N_CLASSES + N_CLASSES)


def eval_model(model, graphs: List[Dict], use_dense: bool,
               corrupt_edges_ratio: float = 0.0,
               seed: int = SEED) -> Dict:
    rng = np.random.default_rng(seed + 99)
    probs, labels, flops_list = [], [], []
    for g in graphs:
        A = g['A_dense'] if use_dense else g['A_sparse']
        if corrupt_edges_ratio > 0:
            A = A.copy()
            mask = rng.random(A.shape) < corrupt_edges_ratio
            A[mask] = 0.0
            row = A.sum(axis=1, keepdims=True)
            A = np.where(row > 0, A / np.maximum(row, EPS), np.eye(A.shape[0]))
        p = model.predict_proba(g['X'], A)
        probs.append(p)
        labels.append(g['y'])
        flops_list.append(estimate_flops(model, A, g['X']))
    probs = np.asarray(probs)
    labels = np.asarray(labels)
    preds = probs.argmax(axis=1)
    correct = preds == labels
    lo, hi = bootstrap_ci(correct.astype(float))
    return dict(
        acc=float(correct.mean()),
        ci=(lo, hi),
        f1=macro_f1(preds, labels),
        ece=expected_calibration_error(probs, labels),
        params=model.n_params(),
        flops=float(np.mean(flops_list)),
        probs=probs,
        preds=preds,
        correct=correct,
    )


# ----------------------------------------------------------------------------
# 5. 自适应早退（metric-guided calibration）
# ----------------------------------------------------------------------------
def calibrate_early_exit(probe: LinearProbe, student: LiteGCN, graphs: List[Dict],
                         tau_grid: Optional[np.ndarray] = None,
                         min_retention: float = 0.97) -> Tuple[float, Dict]:
    """在验证集上筛选阈值 τ：满足精度保留率约束下最小化平均 FLOPs。"""
    if tau_grid is None:
        tau_grid = np.linspace(0.45, 0.95, 26)
    # 预计算每条样本的两分支输出与成本
    p1s = [probe.predict_proba(g['X'], g['A_sparse']) for g in graphs]
    p2s = [softmax(student.forward(g['X'], g['A_sparse'])) for g in graphs]
    labels = np.array([g['y'] for g in graphs])
    full_acc = np.mean([p.argmax() == y for p, y in zip(p2s, labels)])
    c1 = float(np.mean([probe_flops(g['A_sparse'], F_DIM) for g in graphs]))
    c2 = float(np.mean([estimate_flops(student, g['A_sparse'], g['X'])
                        for g in graphs]))
    best = None
    for tau in tau_grid:
        correct, costs, use1 = [], [], []
        for p1, p2, y in zip(p1s, p2s, labels):
            if p1.max() >= tau:
                correct.append(p1.argmax() == y)
                costs.append(c1)
                use1.append(1.0)
            else:
                correct.append(p2.argmax() == y)
                costs.append(c2)
                use1.append(0.0)
        acc = float(np.mean(correct))
        retention = acc / max(full_acc, EPS)
        mean_cost = float(np.mean(costs))
        if retention >= min_retention:
            if best is None or mean_cost < best['cost']:
                best = dict(tau=float(tau), acc=acc, retention=retention,
                            cost=mean_cost, use1=float(np.mean(use1)))
    if best is None:
        best = dict(tau=1.0, acc=full_acc, retention=1.0, cost=c2, use1=0.0)
    return best['tau'], best


def eval_adaptive(probe: LinearProbe, student: LiteGCN, graphs: List[Dict],
                  tau: float) -> Dict:
    probs, labels, costs, use1 = [], [], [], []
    for g in graphs:
        p1 = probe.predict_proba(g['X'], g['A_sparse'])
        if p1.max() >= tau:
            probs.append(p1)
            costs.append(probe_flops(g['A_sparse'], F_DIM))
            use1.append(1.0)
        else:
            probs.append(softmax(student.forward(g['X'], g['A_sparse'])))
            costs.append(estimate_flops(student, g['A_sparse'], g['X']))
            use1.append(0.0)
        labels.append(g['y'])
    probs = np.asarray(probs)
    labels = np.asarray(labels)
    preds = probs.argmax(axis=1)
    correct = preds == labels
    lo, hi = bootstrap_ci(correct.astype(float))
    # 等效参数量：早退平均
    avg_params = float(np.mean(use1)) * probe.n_params() + \
        (1 - float(np.mean(use1))) * student.n_params()
    return dict(acc=float(correct.mean()), ci=(lo, hi),
                f1=macro_f1(preds, labels),
                ece=expected_calibration_error(probs, labels),
                params=avg_params, flops=float(np.mean(costs)),
                probs=probs, preds=preds, correct=correct,
                frac_fast=float(np.mean(use1)))


def pareto_hypervolume(points: List[Tuple[float, float]],
                       ref_cost: float = 1.0, ref_err: float = 1.0) -> float:
    """(cost_norm, error) 最小化目标的 2D 超体积（越大越好）。"""
    pts = sorted(points)
    hv, prev_err = 0.0, ref_err
    for cost, err in pts:
        if cost > ref_cost:
            continue
        if err < prev_err:
            hv += (ref_cost - cost) * (prev_err - err)
            prev_err = err
    return float(hv)


# ----------------------------------------------------------------------------
# 6. 主实验
# ----------------------------------------------------------------------------
def main() -> None:
    rng = np.random.default_rng(SEED)
    # 固定隐标签函数：2D 随机投影 + 角度分箱（5 类均衡非线性映射）
    W_proj = rng.normal(0, 1.0, (2 * F_DIM, 2))

    train = make_graphs(600, rng, shift=False)
    val = make_graphs(120, rng, shift=False)
    test = make_graphs(200, rng, shift=False)
    test_shift = make_graphs(200, rng, shift=True)
    standardize_graphs(train, [val, test, test_shift])
    for ds in (train, val, test, test_shift):
        attach_labels(ds, rng, W_proj)

    # 教师：Geo-Flex-GNN 全量版
    teacher = LiteGCN(F_DIM, hidden=32, n_classes=N_CLASSES, low_rank=None, seed=SEED)
    train_model(teacher, train, use_dense=True, epochs=60, lr=0.02, weight_decay=3e-3, mix_sparse=True)
    t_train = teacher_logits_for(teacher, train, use_dense=False)
    t_val = teacher_logits_for(teacher, val, use_dense=False)
    t_test = teacher_logits_for(teacher, test, use_dense=True)

    # 小模型（稀疏 + 低秩）
    scratch = LiteGCN(F_DIM, hidden=16, n_classes=N_CLASSES, low_rank=4, seed=SEED + 11)
    train_model(scratch, train, use_dense=False, teacher_preds=None, epochs=40, lr=0.02, weight_decay=3e-3)

    lite = LiteGCN(F_DIM, hidden=16, n_classes=N_CLASSES, low_rank=4, seed=SEED + 11)
    train_model(lite, train, use_dense=False, teacher_preds=t_train, epochs=40, lr=0.02, weight_decay=3e-3)

    probe = LinearProbe(F_DIM, N_CLASSES, seed=SEED + 21)
    p_rng = np.random.default_rng(SEED + 5)
    for ep in range(30):
        order = p_rng.permutation(len(train))
        for idx in order:
            g = train[idx]
            probe.train_sample(g['X'], g['A_sparse'], g['y'],
                               teacher_logits=t_train[idx], alpha_hard=ALPHA_HARD)

    tau, cal = calibrate_early_exit(probe, lite, val, min_retention=0.97)

    # 评估
    res = {}
    res['Teacher'] = eval_model(teacher, test, use_dense=True)
    res['Small-scratch'] = eval_model(scratch, test, use_dense=False)
    res['LiteGeo(distill)'] = eval_model(lite, test, use_dense=False)
    res['LiteGeo+EarlyExit'] = eval_adaptive(probe, lite, test, tau)

    # 偏移与鲁棒性
    shift_res = {k: eval_model(m, test_shift, use_dense=d)
                 for k, m, d in [('Teacher', teacher, True),
                                 ('Small-scratch', scratch, False),
                                 ('LiteGeo(distill)', lite, False)]}
    rob_res = {k: eval_model(m, test, use_dense=d, corrupt_edges_ratio=0.20)
               for k, m, d in [('Teacher', teacher, True),
                               ('Small-scratch', scratch, False),
                               ('LiteGeo(distill)', lite, False)]}

    # 统计检验：LiteGeo vs Small-scratch（配对 bootstrap）
    pval, obs_diff = paired_bootstrap_pvalue(
        res['LiteGeo(distill)']['correct'],
        res['Small-scratch']['correct'])

    # Pareto（归一化到教师成本，误差 = 1 - acc）
    t_cost = res['Teacher']['flops'] / res['Teacher']['flops']
    t_err = 1 - res['Teacher']['acc']
    points = []
    for name in ['Teacher', 'Small-scratch', 'LiteGeo(distill)', 'LiteGeo+EarlyExit']:
        c = res[name]['flops'] / res['Teacher']['flops']
        e = 1 - res[name]['acc']
        points.append((c, e))
    hv = pareto_hypervolume(points, ref_cost=1.0, ref_err=max(1 - res['Teacher']['acc'], 0.05) + 0.15)

    print("=" * 78)
    print("LiteGeo-Metric v8: 轻量化 Geo-Flex-GNN + 评测指标体系")
    print("=" * 78)
    hdr = (f"{'Model':<20}{'Acc':>7}{'95% CI':>17}{'F1':>7}"
           f"{'ECE':>7}{'Params':>9}{'FLOPs':>10}")
    print(hdr)
    print("-" * 78)
    for name in ['Teacher', 'Small-scratch', 'LiteGeo(distill)', 'LiteGeo+EarlyExit']:
        r = res[name]
        ci = f"[{r['ci'][0]:.3f},{r['ci'][1]:.3f}]"
        print(f"{name:<20}{r['acc']:>7.3f}{ci:>17}"
              f"{r['f1']:>7.3f}{r['ece']:>7.3f}{r['params']:>9.0f}{r['flops']:>10.0f}")
    print("-" * 78)
    print(f"Teacher 基准成本 FLOPs={res['Teacher']['flops']:.0f}, Params={res['Teacher']['params']}")
    for name in ['Small-scratch', 'LiteGeo(distill)', 'LiteGeo+EarlyExit']:
        r = res[name]
        print(f"  {name:<20} 压缩比(Params)={res['Teacher']['params']/r['params']:.2f}x  "
              f"压缩比(FLOPs)={res['Teacher']['flops']/r['flops']:.2f}x  "
              f"精度保留={r['acc']/res['Teacher']['acc']*100:.1f}%")
    print(f"\nEarlyExit 校准: tau={tau:.3f}, 快分支占比={cal['use1']:.3f}, "
          f"验证精度保留={cal['retention']:.3f}, 验证平均FLOPs={cal['cost']:.0f}")

    print("\n[跨任务偏移] (特征分布漂移 + 邻接 k 1/2):")
    for name in ['Teacher', 'Small-scratch', 'LiteGeo(distill)']:
        r = shift_res[name]
        print(f"  {name:<20} Acc={r['acc']:.3f}, ECE={r['ece']:.3f}, "
              f"掉点={res[name]['acc'] - r['acc']:+.3f}")

    print("\n[鲁棒性] (20% 边随机缺失):")
    for name in ['Teacher', 'Small-scratch', 'LiteGeo(distill)']:
        r = rob_res[name]
        print(f"  {name:<20} Acc={r['acc']:.3f}, ECE={r['ece']:.3f}, "
              f"掉点={res[name]['acc'] - r['acc']:+.3f}")

    print(f"\n[统计检验] LiteGeo(distill) vs Small-scratch: "
          f"ΔAcc={obs_diff:+.3f}, paired-bootstrap p={pval:.4f}")
    print(f"[Pareto] 归一化 (cost, error) 超体积 HV={hv:.4f}")
    for name, (c, e) in zip(['Teacher', 'Small-scratch', 'LiteGeo(distill)',
                             'LiteGeo+EarlyExit'], points):
        print(f"  {name:<20} cost={c:.3f}, error={e:.3f}")


if __name__ == "__main__":
    main()
