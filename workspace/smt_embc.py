from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional
import itertools
import numpy as np


# ==================== 1. 任务空间：指令 × 块类型 × 人像 × 材料 × 延迟 ====================

@dataclass(frozen=True)
class TaskSpec:
    instruction: str
    chunk_type: str
    affect: str
    latency: str

    def code(self) -> str:
        return f"{self.instruction}|{self.chunk_type}|{self.affect}|{self.latency}"


# ==================== 2. Scaling Law: L(N) = L_inf + A * N^{-alpha} ====================

@dataclass
class ScalingLaw:
    L_inf: float
    A: float
    alpha: float
    r2: float = 0.0

    def predict(self, n):
        n = np.asarray(n, dtype=float)
        return self.L_inf + self.A * np.power(np.maximum(n, 1e-9), -self.alpha)

    def inverse(self, target: float) -> float:
        if target <= self.L_inf:
            return float("inf")
        return float((self.A / max(target - self.L_inf, 1e-12)) ** (1.0 / self.alpha))


def fit_scaling_law(ns: np.ndarray, losses: np.ndarray,
                    alpha_grid: Optional[np.ndarray] = None) -> ScalingLaw:
    """网格搜索 alpha；对每个 alpha 闭式最小二乘拟合 (L_inf, A >= 0)。"""
    ns = np.asarray(ns, dtype=float)
    losses = np.asarray(losses, dtype=float)
    if alpha_grid is None:
        alpha_grid = np.linspace(0.05, 1.0, 191)
    best = None
    ss_tot = float(np.sum((losses - losses.mean()) ** 2)) + 1e-12
    for alpha in alpha_grid:
        x = np.power(ns, -alpha)
        X = np.stack([np.ones_like(x), x], axis=1)
        coef, *_ = np.linalg.lstsq(X, losses, rcond=None)
        linf, A = float(coef[0]), float(coef[1])
        if A < 0 or linf < 0:
            continue
        sse = float(np.sum((losses - X @ coef) ** 2))
        if best is None or sse < best[0]:
            best = (sse, linf, A, float(alpha))
    if best is None:
        raise RuntimeError("scaling law fit failed")
    sse, linf, A, alpha = best
    return ScalingLaw(linf, A, alpha, 1.0 - sse / ss_tot)


# ==================== 3. 数据预算分配：水填充 + 迁移矩阵 ====================

def water_fill(weights: np.ndarray, a: np.ndarray, alpha: np.ndarray,
               budget: float, floor: float = 0.0) -> np.ndarray:
    """min sum_i w_i a_i n_i^{-alpha_i} s.t. sum n_i = budget, n_i >= floor。
    KKT: n_i = (w_i a_i alpha_i / lambda)^{1/(1+alpha_i)}；二分求 lambda。
    """
    w = np.asarray(weights, dtype=float)
    a = np.asarray(a, dtype=float)
    al = np.asarray(alpha, dtype=float)
    s = np.power(w * a * al, 1.0 / (1.0 + al))
    lo, hi = 1e-12, 1e12
    for _ in range(200):
        mid = np.sqrt(lo * hi)
        n = floor + s * np.power(mid, -1.0 / (1.0 + al))
        if n.sum() > budget:
            lo = mid
        else:
            hi = mid
    n = floor + s * np.power(hi, -1.0 / (1.0 + al))
    return n


def transfer_effective_data(n: np.ndarray, W: np.ndarray) -> np.ndarray:
    """N_eff = (I + W) n；W_ij 为任务 i 从任务 j 数据获得的迁移系数。"""
    W = np.asarray(W, dtype=float).copy()
    np.fill_diagonal(W, 0.0)
    return np.asarray(n, dtype=float) + W @ np.asarray(n, dtype=float)


def transfer_aware_allocation(weights: np.ndarray, a: np.ndarray,
                              alpha: np.ndarray, W: np.ndarray,
                              budget: float) -> np.ndarray:
    """对称正向迁移 M=I+W 下的 KKT 闭式分配（二分 lambda）。
    M v = lambda * 1 (v_i = w_i a_i alpha_i N_eff_i^{-alpha_i-1})，
    故 N_eff_i = (w_i a_i alpha_i / (lambda [M^{-1}1]_i))^{1/(1+alpha_i)}，n = M^{-1}N_eff。
    """
    w = np.asarray(weights, dtype=float)
    a = np.asarray(a, dtype=float)
    al = np.asarray(alpha, dtype=float)
    W = np.asarray(W, dtype=float).copy()
    np.fill_diagonal(W, 0.0)
    M = np.eye(len(w)) + W
    Minv = np.linalg.inv(M)
    v = Minv @ np.ones(len(w))
    if np.any(v <= 0):
        raise ValueError("M must be cooperative / positive stable")
    c = w * a * al
    lo, hi = 1e-12, 1e12
    for _ in range(200):
        mid = np.sqrt(lo * hi)
        Neff = np.power(c / (mid * v), 1.0 / (1.0 + al))
        n = Minv @ Neff
        if n.sum() > budget:
            lo = mid
        else:
            hi = mid
    Neff = np.power(c / (hi * v), 1.0 / (1.0 + al))
    n = Minv @ Neff
    return n


# ==================== 4. 容量分配：共享主干 + 低秩 adapter ====================

def optimal_adapter_rank(n, b, c, gamma: float = 1.0) -> np.ndarray:
    """L_i 中容量项 b_i r_i / n_i + c_i r_i^{-gamma} => r_i* = (gamma c_i n_i / b_i)^{1/(1+gamma)}。"""
    n = np.asarray(n, dtype=float)
    b = np.asarray(b, dtype=float)
    c = np.asarray(c, dtype=float)
    return np.power(gamma * c * n / np.maximum(b, 1e-12), 1.0 / (1.0 + gamma))


# ==================== 5. 多任务线性模型：独立 / 池化 / 共享+adapter / 冲突分组 ====================

def ridge_solve(X: np.ndarray, y: np.ndarray, lam: float) -> np.ndarray:
    d = X.shape[1]
    return np.linalg.solve(X.T @ X + lam * np.eye(d), X.T @ y)


def make_multitask_data(task_weights: List[np.ndarray], ns: List[int],
                        noise: float = 0.05, seed: int = 0):
    rng = np.random.default_rng(seed)
    d = task_weights[0].shape[0]
    data = []
    for w, n in zip(task_weights, ns):
        X = rng.normal(0, 1, size=(n, d))
        y = X @ w + rng.normal(0, noise, size=n)
        data.append((X, y))
    return data


def eval_loss(w: np.ndarray, X: np.ndarray, y: np.ndarray) -> float:
    return float(np.mean((X @ w - y) ** 2))


def train_independent(data, lam=1.0):
    return [ridge_solve(X, y, lam) for X, y in data]


def train_pooled(data, lam=1.0):
    X = np.concatenate([x for x, _ in data], axis=0)
    y = np.concatenate([y for _, y in data], axis=0)
    w = ridge_solve(X, y, lam)
    return [w.copy() for _ in data]


def train_shared_adapter_on_group(data, idxs, lam_shared=0.5, lam_adapter=5.0):
    """在给定任务子集上联合岭回归：每任务参数 = w_shared + v_i。"""
    T = len(idxs)
    d = data[0][0].shape[1]
    rows, ys = [], []
    for local_i, global_i in enumerate(idxs):
        X, y = data[global_i]
        n = X.shape[0]
        A = np.zeros((n, (T + 1) * d))
        A[:, :d] = X
        A[:, (local_i + 1) * d:(local_i + 2) * d] = X
        rows.append(A)
        ys.append(y)
    A = np.concatenate(rows, axis=0)
    y = np.concatenate(ys, axis=0)
    reg = np.zeros((T + 1) * d)
    reg[:d] = lam_shared
    reg[d:] = lam_adapter
    theta = np.linalg.solve(A.T @ A + np.diag(reg), A.T @ y)
    w_shared = theta[:d]
    return [w_shared + theta[(local_i + 1) * d:(local_i + 2) * d]
            for local_i in range(T)], w_shared


def gradient_conflict_matrix(data) -> np.ndarray:
    """用 w=0 处的经验梯度余弦估计任务相似/冲突矩阵。"""
    grads = []
    for X, y in data:
        grads.append(-(X.T @ y) / len(y))
    G = np.stack(grads, axis=0)
    norms = np.linalg.norm(G, axis=1, keepdims=True) + 1e-12
    Gn = G / norms
    return Gn @ Gn.T


def cluster_by_conflict(C: np.ndarray, threshold: float = 0.2) -> List[List[int]]:
    """按梯度余弦完全链接聚类：与簇内所有成员余弦都 > threshold 才合并，否则隔离。"""
    groups = [[0]]
    for i in range(1, len(C)):
        placed = False
        for grp in groups:
            if min(C[i, j] for j in grp) > threshold:
                grp.append(i)
                placed = True
                break
        if not placed:
            groups.append([i])
    return groups


def pcgrad_project_gradients(G: np.ndarray) -> np.ndarray:
    """对每行任务梯度做 PCGrad 冲突投影：与任意其他任务梯度负内积时投影消去冲突分量。"""
    Gp = np.array(G, dtype=float, copy=True)
    T = G.shape[0]
    for i in range(T):
        for j in range(T):
            if i == j:
                continue
            dot = float(np.dot(Gp[i], G[j]))
            if dot < 0:
                Gp[i] -= dot / (float(np.dot(G[j], G[j])) + 1e-12) * G[j]
    return Gp


# ==================== 6. 覆盖度与主动数据采集 ====================

def coverage_overlap(counts: np.ndarray, measure: np.ndarray) -> float:
    """Bhattacharyya 重合度：数据份额与部署分布份额的 sqrt 内积，越接近 1 越无偏。"""
    total = counts.sum()
    if total <= 0:
        return 0.0
    p = counts / total
    q = measure / measure.sum()
    return float(np.sum(np.sqrt(np.maximum(p * q, 0.0))))


def active_acquire(counts: np.ndarray, measure: np.ndarray, a: np.ndarray,
                   alpha: np.ndarray, n_batches: int = 12,
                   batch_size: int = 8) -> Tuple[np.ndarray, List[int]]:
    """贪心最大化「边际 scaling 收益 × 部署欠采样缺口」。"""
    counts = counts.astype(float).copy()
    picked = []
    for _ in range(n_batches):
        total = counts.sum()
        shortfall = np.maximum(measure * total - counts, 0.0)
        gain = a * alpha * np.power(np.maximum(counts, 1.0), -alpha - 1.0)
        score = gain * (0.2 + shortfall / (measure * total + 1e-9))
        idx = int(np.argmax(score))
        counts[idx] += batch_size
        picked.append(idx)
    return counts, picked


# ==================== 7. 集成：把 EMBC 块写成任务描述 ====================

@dataclass
class SMTController:
    tasks: List[TaskSpec] = field(default_factory=list)
    scaling: Optional[ScalingLaw] = None
    adapter_ranks: Dict[str, int] = field(default_factory=dict)

    def describe(self, instruction: str, chunk_type: str,
                 affect: str, latency: str) -> TaskSpec:
        spec = TaskSpec(instruction, chunk_type, affect, latency)
        self.tasks.append(spec)
        return spec

    def rank_for(self, n_samples: int, b: float = 1.0, c: float = 1.0) -> int:
        r = float(optimal_adapter_rank(np.array([n_samples]), np.array([b]),
                                       np.array([c]))[0])
        return int(max(1, np.ceil(r)))

    def required_data(self, target_loss: float) -> float:
        if self.scaling is None:
            return float("nan")
        return self.scaling.inverse(target_loss)


# ==================== 8. 合成自检 ====================

def run_self_check():
    rng = np.random.default_rng(7)
    print("=" * 72)
    print("[Check 1] Scaling law 拟合（合成 6 档数据规模，带 1% 观测噪声）")
    L_inf, A, alpha = 0.08, 1.20, 0.42
    ns_grid = np.array([100, 300, 1000, 3000, 10000, 30000], dtype=float)
    clean = L_inf + A * ns_grid ** (-alpha)
    obs = clean + rng.normal(0, 0.01 * clean.max(), size=len(ns_grid))
    law = fit_scaling_law(ns_grid, obs)
    print(f"  true  = L_inf={L_inf:.3f}, A={A:.3f}, alpha={alpha:.3f}")
    print(f"  fit   = L_inf={law.L_inf:.3f}, A={law.A:.3f}, alpha={law.alpha:.3f}, R2={law.r2:.5f}")
    print(f"  pred@1e4={law.predict(10000):.4f}, pred@1e5={law.predict(100000):.4f}")
    print(f"  N_req(loss<=0.12)={law.inverse(0.12):.0f}")

    print("=" * 72)
    print("[Check 2] 数据预算分配：均匀 vs 水填充 vs 迁移感知水填充")
    T = 6
    weights = np.array([0.35, 0.20, 0.15, 0.12, 0.10, 0.08])
    a_true = np.array([1.6, 1.3, 1.0, 0.9, 0.8, 2.0])
    al_true = np.array([0.45, 0.40, 0.38, 0.42, 0.35, 0.50])
    budget = 12000.0
    n_uniform = np.full(T, budget / T)
    n_water = water_fill(weights, a_true, al_true, budget, floor=50.0)
    W = np.array([
        [0.0, 0.12, 0.12, 0.03, 0.03, 0.03],
        [0.12, 0.0, 0.12, 0.03, 0.03, 0.03],
        [0.12, 0.12, 0.0, 0.03, 0.03, 0.03],
        [0.03, 0.03, 0.03, 0.0, 0.12, 0.12],
        [0.03, 0.03, 0.03, 0.12, 0.0, 0.12],
        [0.03, 0.03, 0.03, 0.12, 0.12, 0.0],
    ])
    n_transfer = transfer_aware_allocation(weights, a_true, al_true, W, budget)

    def objective(n):
        Neff = transfer_effective_data(n, W)
        return float(np.sum(weights * a_true * Neff ** (-al_true)))

    for name, n in [("uniform", n_uniform), ("water_fill", n_water),
                    ("transfer_aware", n_transfer)]:
        print(f"  {name:<15s} loss={objective(n):.4f} n={np.round(n,0).astype(int).tolist()}")
    gain = (objective(n_uniform) - objective(n_transfer)) / objective(n_uniform) * 100
    print(f"  transfer-aware vs uniform objective reduction: {gain:.2f}%")

    print("=" * 72)
    print("[Check 3] Adapter 容量 r_i* 随数据规模次线性增长")
    for n in [100, 1000, 10000, 100000]:
        r = optimal_adapter_rank(np.array([n]), np.array([1.0]), np.array([1.0]))[0]
        print(f"  n={n:<6d} -> r*={r:.2f}")

    print("=" * 72)
    print("[Check 4] 多任务迁移/负迁移：独立 / 池化 / 共享+adapter / 冲突分组")
    d = 8
    # 两簇正交子空间：簇内共享强，簇间权重正交
    e = np.eye(d)
    cluster_dirs = [e[0], e[2]]
    spec_dirs = [[e[1], e[5], e[6]], [e[3], e[4], e[7]]]
    task_weights = []
    for c_idx, cvec in enumerate(cluster_dirs):
        for svec in spec_dirs[c_idx]:
            w = 0.8 * cvec + 0.45 * svec
            task_weights.append(w / np.linalg.norm(w))
    data = make_multitask_data(task_weights, [40] * 6, noise=0.03, seed=3)
    test = make_multitask_data(task_weights, [2000] * 6, noise=0.0, seed=4)
    ind = train_independent(data, lam=2.0)
    pool = train_pooled(data, lam=0.5)
    sa, _ = train_shared_adapter_on_group(data, list(range(6)),
                                          lam_shared=0.2, lam_adapter=2.0)
    C = gradient_conflict_matrix(data)
    groups = cluster_by_conflict(C, threshold=0.2)
    grouped_params: Dict[int, np.ndarray] = {}
    for grp in groups:
        params, _ = train_shared_adapter_on_group(data, grp,
                                                  lam_shared=0.2, lam_adapter=2.0)
        for gi, p in zip(grp, params):
            grouped_params[gi] = p
    grp = [grouped_params[i] for i in range(6)]

    def mean_loss(params):
        return float(np.mean([eval_loss(w, X, y) for w, (X, y) in zip(params, test)]))

    print(f"  梯度冲突矩阵余弦(截断): {np.round(C, 2).tolist()}")
    print(f"  自动分组: {groups}")
    print(f"  independent     test_mse={mean_loss(ind):.4f}")
    print(f"  pooled          test_mse={mean_loss(pool):.4f}  <- 负迁移")
    print(f"  shared+adapter  test_mse={mean_loss(sa):.4f}")
    print(f"  conflict-grouped test_mse={mean_loss(grp):.4f}")

    print("=" * 72)
    print("[Check 5] PCGrad 投影：冲突梯度下保留下行方向")
    g1 = np.array([1.0, 0.0, 0.0])
    g2 = np.array([-0.8, 0.6, 0.0])
    G = np.stack([g1, g2])
    Gp = pcgrad_project_gradients(G)
    raw_cos = float(g1 @ g2 / (np.linalg.norm(g1) * np.linalg.norm(g2)))
    avg_raw = G.mean(axis=0)
    avg_pc = Gp.mean(axis=0)
    print(f"  raw cosine={raw_cos:.3f}")
    print(f"  naive avg norm={np.linalg.norm(avg_raw):.4f}, pcgrad avg norm={np.linalg.norm(avg_pc):.4f}")
    print(f"  pairwise dot: raw={float(g1 @ g2):.3f} -> projected={float(Gp[0] @ Gp[1]):.3f}")

    print("=" * 72)
    print("[Check 6] 组合任务覆盖 + 主动采集（4 指令 × 4 人像 × 4 延迟 = 64 组合）")
    instructions = ["pick", "place", "handoff", "assembly"]
    affects = ["calm", "anxious", "excited", "fatigued"]
    latencies = ["LAN", "WiFi", "Congested", "Skew"]
    combos = list(itertools.product(instructions, affects, latencies))
    n_comb = len(combos)
    measure = np.array([
        1.0 / (1.0 + 0.3 * affects.index(a)) / (1.0 + 0.4 * latencies.index(l))
        for _, a, l in combos
    ])
    measure = measure / measure.sum()
    counts = np.random.default_rng(5).poisson(5, size=n_comb).astype(float)
    a_all = np.full(n_comb, 1.0)
    al_all = np.full(n_comb, 0.4)
    before = coverage_overlap(counts, measure)
    counts2, picked = active_acquire(counts, measure, a_all, al_all,
                                     n_batches=24, batch_size=4)
    after = coverage_overlap(counts2, measure)
    print(f"  Bhattacharyya coverage: before={before:.4f} -> after={after:.4f}")
    print(f"  picked top-3: {[combos[i] for i in picked[:3]]}")

    print("=" * 72)
    print("[Check 7] EMBC 控制器接口：块/人像/延迟 -> 任务描述 + adapter rank")
    ctrl = SMTController(scaling=law)
    spec = ctrl.describe("把易碎杯子交接给老人", "handoff", "anxious", "Congested")
    print(f"  task={spec.code()}")
    print(f"  r*(n=500)={ctrl.rank_for(500)}, r*(n=8000)={ctrl.rank_for(8000)}")
    print(f"  required_data(loss<=0.12)={ctrl.required_data(0.12):.0f}")
    print("=" * 72)


if __name__ == "__main__":
    run_self_check()
