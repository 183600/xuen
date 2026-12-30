#!/usr/bin/env python3
"""MUF-LoRA (Round 9): Multi-sensor Uncertainty-aware Fusion + Low-Rank Flow
承接第 8 轮 Depth-Flow-Vocab (DFV)，引入灵感词 LoRA / 多传感器融合。

核心部件：
1. EvidentialFusion      : 深度/RGB/触觉/力觉证据质量融合 + 可靠性折扣
2. MultiSensorTopology   : 多模态占据拓扑图，修补深度相机透明/反射盲区
3. SensorLoRAFlow        : 冻结 DFV 流速场基座，传感器/任务低秩残差适配
4. OrthogonalLoRATrainer : 正交子空间约束的持续适配，抑制灾难性遗忘
5. ConsistencyLoRA       : 将多步 RK4 教师蒸馏为 1 步 LoRA 学生，降低延迟
6. MUFLoRAController     : 感知-证据融合-低秩流策略-安全回退闭环
"""

import heapq
import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import numpy as np

SEED = 20261230


def softmax(z: np.ndarray, axis: int = -1) -> np.ndarray:
    z = z - z.max(axis=axis, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=axis, keepdims=True)


def orthonormal_basis(rng: np.random.Generator, d: int, k: int) -> np.ndarray:
    q, _ = np.linalg.qr(rng.normal(size=(d, k)))
    return q[:, :k]


# ---------------------------------------------------------------------------
# Part A: 多传感器证据融合与盲区拓扑
# ---------------------------------------------------------------------------
@dataclass
class SensorFrame:
    depth: np.ndarray       # (H, W, 3) masses: occ, free, unknown
    trans_prob: np.ndarray  # (H, W) RGB 透明/反射材质概率
    tactile_prob: np.ndarray  # (H, W) contact likelihood if probed
    scene: np.ndarray       # ground truth (0 free, 1 opaque, 2 transparent/reflective)


class EvidentialFusion:
    """Dempster 证据组合 + 可靠性折扣。

    每个传感器的质量函数定义在帧 {O, F, Ω} 上，Ω 表示未知/无知。
    RGB 检测到透明材质时降低深度传感器的可靠性，避免把
    “深度缺失”误当作“自由空间”（DFV 的深度盲区根源）。
    """

    def __init__(self, conflict_tol: float = 0.92):
        self.conflict_tol = conflict_tol

    @staticmethod
    def _discount(mass: np.ndarray, r: np.ndarray) -> np.ndarray:
        r = np.clip(r, 0.0, 1.0)[..., None]
        out = mass * r
        out[..., 2] += 1.0 - r[..., 0]
        return out

    @staticmethod
    def _combine(m1: np.ndarray, m2: np.ndarray) -> np.ndarray:
        """Yager 冲突处理：矛盾证据质量转入未知 Ω，交由保守规划。"""
        o1, f1, u1 = m1[..., 0], m1[..., 1], m1[..., 2]
        o2, f2, u2 = m2[..., 0], m2[..., 1], m2[..., 2]
        conflict = o1 * f2 + f1 * o2
        occ = o1 * o2 + o1 * u2 + u1 * o2
        free = f1 * f2 + f1 * u2 + u1 * f2
        unk = u1 * u2 + conflict
        out = np.stack([occ, free, unk], axis=-1)
        return out / out.sum(axis=-1, keepdims=True)

    def fuse(self, frame: SensorFrame, tactile_seen: np.ndarray,
             tactile_contact: np.ndarray, mode: str = "evidential") -> np.ndarray:
        depth = frame.depth
        t = frame.trans_prob
        rgb = np.stack([0.05 + 0.01 * (1 - t),
                        0.12 + 0.03 * t,
                        0.83 - 0.04 * t], axis=-1)
        rgb = rgb / rgb.sum(axis=-1, keepdims=True)

        if mode == "depth_only":
            return depth.copy()

        if mode == "naive":
            base = (2.0 * depth + rgb) / 3.0
            tac = np.zeros_like(base)
            tac[..., 0] = 0.95 * tactile_contact
            tac[..., 1] = 0.95 * (1 - tactile_contact)
            tac[..., 2] = 1.0 - tac[..., 0] - tac[..., 1]
            w_tac = 2.0 * tactile_seen.astype(float)[..., None]
            out = (3.0 * base + tac * w_tac) / (3.0 + w_tac)
            return out / out.sum(axis=-1, keepdims=True)

        if mode == "evidential":
            r_depth = 1.0 - 0.92 * np.clip(t, 0.0, 1.0)
            r_rgb = 0.55 * np.ones_like(r_depth)
            depth_d = self._discount(depth, r_depth)
            rgb_d = self._discount(rgb, r_rgb)
            fused = self._combine(depth_d, rgb_d)

            tac = np.zeros_like(fused)
            tac[..., 0] = 0.96 * tactile_contact
            tac[..., 1] = 0.96 * (1 - tactile_contact)
            tac[..., 2] = 1.0 - tac[..., 0] - tac[..., 1]
            r_tac = np.where(tactile_seen, 0.97, 0.0)
            tac_d = self._discount(tac, r_tac)
            fused = self._combine(fused, tac_d)

            conflict = np.minimum(fused[..., 0], fused[..., 1]) * 2.0
            unreliable = conflict > self.conflict_tol
            if unreliable.any():
                fused[unreliable] = np.array([0.05, 0.05, 0.90])
            return fused

        raise ValueError(mode)


def make_scene(rng: np.random.Generator, n: int = 16,
               opaque_frac: float = 0.12, blind_frac: float = 0.025) -> np.ndarray:
    start, goal = (1, 1), (n - 2, n - 2)
    for _ in range(200):
        scene = np.zeros((n, n), dtype=int)
        mask_start = np.zeros((n, n), dtype=bool)
        mask_start[max(0, start[0] - 2):start[0] + 3,
                   max(0, start[1] - 2):start[1] + 3] = True
        mask_start[max(0, goal[0] - 1):goal[0] + 2,
                   max(0, goal[1] - 1):goal[1] + 2] = True
        free_cells = [(i, j) for i in range(n) for j in range(n)
                      if not mask_start[i, j]]
        rng.shuffle(free_cells)
        n_opaque = int(opaque_frac * n * n)
        n_blind = int(blind_frac * n * n)
        for i, j in free_cells[:n_opaque]:
            scene[i, j] = 1
        for i, j in free_cells[n_opaque:n_opaque + n_blind]:
            scene[i, j] = 2
        if reachable(scene, start, goal):
            return scene
    return scene


def reachable(scene: np.ndarray, start: Tuple[int, int], goal: Tuple[int, int]) -> bool:
    n = scene.shape[0]
    seen = {start}
    stack = [start]
    while stack:
        x, y = stack.pop()
        if (x, y) == goal:
            return True
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < n and 0 <= ny < n and (nx, ny) not in seen and scene[nx, ny] == 0:
                seen.add((nx, ny))
                stack.append((nx, ny))
    return False


def generate_sensors(scene: np.ndarray, rng: np.random.Generator) -> SensorFrame:
    n = scene.shape[0]
    depth = np.zeros((n, n, 3))
    trans_prob = np.zeros((n, n))
    tactile_prob = np.zeros((n, n))

    for i in range(n):
        for j in range(n):
            kind = scene[i, j]
            if kind == 1:  # opaque
                d_mass = np.array([0.92, 0.03, 0.05])
                t_prob = 0.06
                tactile_prob[i, j] = 0.98
            elif kind == 2:  # transparent / reflective depth dropout
                d_mass = np.array([0.10, 0.45, 0.45])
                t_prob = 0.86
                tactile_prob[i, j] = 0.96
            else:  # free
                d_mass = np.array([0.03, 0.93, 0.04])
                t_prob = 0.06
                tactile_prob[i, j] = 0.02
            d_mass = d_mass + rng.normal(0, 0.025, 3)
            d_mass = np.clip(d_mass, 0.01, None)
            depth[i, j] = d_mass / d_mass.sum()
            trans_prob[i, j] = float(np.clip(t_prob + rng.normal(0, 0.04), 0.0, 1.0))

    return SensorFrame(depth, trans_prob, tactile_prob, scene)


def dijkstra(cost: np.ndarray, start: Tuple[int, int],
             goal: Tuple[int, int]) -> Optional[List[Tuple[int, int]]]:
    n, m = cost.shape
    dist = np.full((n, m), np.inf)
    prev: Dict[Tuple[int, int], Tuple[int, int]] = {}
    dist[start] = 0.0
    pq = [(0.0, start)]
    while pq:
        d, (x, y) = heapq.heappop(pq)
        if d > dist[x, y] + 1e-12:
            continue
        if (x, y) == goal:
            path = [goal]
            while path[-1] != start:
                path.append(prev[path[-1]])
            return path[::-1]
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < n and 0 <= ny < m:
                nd = d + cost[nx, ny]
                if nd < dist[nx, ny] - 1e-12:
                    dist[nx, ny] = nd
                    prev[(nx, ny)] = (x, y)
                    heapq.heappush(pq, (nd, (nx, ny)))
    return None


def run_navigation_episode(scene: np.ndarray, frame: SensorFrame,
                           fusion: EvidentialFusion, mode: str,
                           rng: np.random.Generator, max_steps: int = 70) -> Dict:
    n = scene.shape[0]
    start, goal = (1, 1), (n - 2, n - 2)
    seen = np.zeros((n, n), dtype=bool)
    contact_obs = np.zeros((n, n))
    probed = np.zeros((n, n), dtype=bool)
    pos = start
    path_len = 0

    for step in range(max_steps):
        if pos == goal:
            return {"success": 1, "collision": 0, "blind_hit": 0, "steps": step, "path_len": path_len}
        # 触觉/力觉仅在近体邻域可测（半径 2），补全深度盲区
        x0, y0 = pos
        for i in range(max(0, x0 - 2), min(n, x0 + 3)):
            for j in range(max(0, y0 - 2), min(n, y0 + 3)):
                if not probed[i, j]:
                    probed[i, j] = True
                    contact_obs[i, j] = float(rng.random() < frame.tactile_prob[i, j])
                    seen[i, j] = True
        fused = fusion.fuse(frame, seen, contact_obs, mode=mode)
        p_occ, p_free, p_unk = fused[..., 0], fused[..., 1], fused[..., 2]

        if mode == "depth_only":
            cost = np.where(p_occ > 0.5, np.inf, 1.0)
        elif mode == "naive":
            cost = np.where(p_occ > 0.5, np.inf, 1.0)
            cost = np.where((p_occ <= 0.5) & (p_unk > 0.55), 3.5, cost)
        else:
            cost = np.where(p_occ > 0.5, np.inf, 1.0)
            cost = np.where((p_occ <= 0.5) & (p_unk > 0.32), 12.0, cost)
        cost[pos] = 1.0

        path = dijkstra(cost, pos, goal)
        if path is None or len(path) < 2:
            # 无可行路径时保守原地等待/回退
            break
        nxt = path[1]
        if not np.isfinite(cost[nxt]):
            break
        path_len += 1
        if scene[nxt] != 0:
            return {"success": 0, "collision": 1, "blind_hit": int(scene[nxt] == 2),
                    "steps": step + 1, "path_len": path_len}
        pos = nxt

    return {"success": 0, "collision": 0, "blind_hit": 0,
            "steps": max_steps, "path_len": path_len}


# ---------------------------------------------------------------------------
# Part B: 正交子空间 LoRA 持续适配
# ---------------------------------------------------------------------------
class OrthogonalLoRATrainer:
    """任务 k 的低秩适配器 A_k, B_k 只在正交补子空间更新。

    基座 W0 冻结；第 k 个任务新增 rank-s 适配器，A_k 投影到历史
    输入子空间 {S_j}_{j<k} 的正交补，从而 ΔW_k 在旧任务输入上近似为零。
    """

    def __init__(self, d: int, tasks: int, sub_rank: int, shared_lora: bool = False):
        self.d = d
        self.tasks = tasks
        self.sub_rank = sub_rank
        self.shared_lora = shared_lora
        self.total_rank = tasks * sub_rank
        self.adapters: List[Tuple[np.ndarray, np.ndarray]] = []
        self.history_basis: List[np.ndarray] = []

    def fit_task(self, X: np.ndarray, Y: np.ndarray, W0: np.ndarray,
                 task_idx: int, lr: float = 0.04, steps: int = 220,
                 lam: float = 1e-4) -> None:
        n, d = X.shape
        if self.shared_lora:
            self._fit_shared(X, Y, W0, lr, steps, lam)
            return

        if task_idx == 0:
            proj = np.eye(d)
            hist = np.zeros((d, 0))
        else:
            hist = self._history
            proj = np.eye(d) - hist @ hist.T

        rng = np.random.default_rng(SEED + 100 + task_idx)
        A = rng.normal(0, 0.20, size=(self.sub_rank, d)) @ proj
        B = rng.normal(0, 0.20, size=(d, self.sub_rank))
        prev = W0.copy()
        for A_old, B_old in self.adapters:
            prev = prev + B_old @ A_old
        for _ in range(steps):
            pred = (prev + B @ A) @ X.T
            R = pred - Y.T
            G = R @ X / n
            gB = G @ A.T
            gA = B.T @ G
            B -= lr * (gB + lam * B)
            A -= lr * ((gA @ proj) + lam * A)
        A = A @ proj
        q_new, _ = np.linalg.qr(np.concatenate([hist, A.T], axis=1))
        self._history = q_new[:, :hist.shape[1] + self.sub_rank]
        self.adapters.append((A, B))

    def _fit_shared(self, X, Y, W0, lr, steps, lam):
        n, d = X.shape
        r = self.total_rank
        rng = np.random.default_rng(SEED + 33 + len(self.adapters))
        if not self.adapters:
            A = rng.normal(0, 0.15, size=(r, d))
            B = rng.normal(0, 0.15, size=(d, r))
        else:
            A, B = self.adapters[0]
        for _ in range(steps):
            pred = (W0 + B @ A) @ X.T
            R = pred - Y.T
            G = R @ X / n
            gB = G @ A.T
            gA = B.T @ G
            B -= lr * (gB + lam * B)
            A -= lr * (gA + lam * A)
        self.adapters = [(A, B)]

    def predict_matrix(self, W0: np.ndarray) -> np.ndarray:
        W = W0.copy()
        for A, B in self.adapters:
            W = W + B @ A
        return W


def run_lora_benchmark(seed: int = SEED) -> Dict:
    rng = np.random.default_rng(seed + 7)
    d = 64
    tasks = 4
    sub = 2
    n_train, n_test = 120, 160
    W0 = rng.normal(0, 0.08, size=(d, d))

    data = []
    for k in range(tasks):
        U = orthonormal_basis(rng, d, sub)
        A_star = U.T
        B_star = rng.normal(0, 0.55, size=(d, sub))
        D_star = B_star @ A_star
        W_target = W0 + D_star
        Z = rng.normal(0, 1.0, size=(n_train, sub))
        X = Z @ U.T + rng.normal(0, 0.06, size=(n_train, d))
        Y = X @ W_target.T + rng.normal(0, 0.01, size=(n_train, d))
        Zt = rng.normal(0, 1.0, size=(n_test, sub))
        Xt = Zt @ U.T + rng.normal(0, 0.06, size=(n_test, d))
        Yt = Xt @ W_target.T + rng.normal(0, 0.01, size=(n_test, d))
        data.append((X, Y, Xt, Yt))

    def eval_tasks(W: np.ndarray, seen: List[int]) -> Dict[int, float]:
        return {k: float(np.mean((W @ data[k][2].T - data[k][3].T) ** 2))
                for k in seen}

    results = {}

    # Full fine-tuning
    W_full = W0.copy()
    full_hist = []
    for k in range(tasks):
        X, Y, _, _ = data[k]
        n = X.shape[0]
        for _ in range(220):
            R = W_full @ X.T - Y.T
            G = R @ X / n
            W_full -= 0.04 * (G + 1e-4 * (W_full - W0))
        full_hist.append(eval_tasks(W_full, list(range(k + 1))))
    results["full_ft"] = {
        "final_old_mse": float(np.mean([full_hist[-1][k] for k in range(tasks - 1)])),
        "final_new_mse": float(full_hist[-1][tasks - 1]),
        "params": float(d * d),
    }

    # Naive shared LoRA
    trainer_naive = OrthogonalLoRATrainer(d, tasks, sub, shared_lora=True)
    hist_naive = []
    for k in range(tasks):
        X, Y, _, _ = data[k]
        trainer_naive.fit_task(X, Y, W0, k)
        W = trainer_naive.predict_matrix(W0)
        hist_naive.append(eval_tasks(W, list(range(k + 1))))
    results["naive_lora"] = {
        "final_old_mse": float(np.mean([hist_naive[-1][k] for k in range(tasks - 1)])),
        "final_new_mse": float(hist_naive[-1][tasks - 1]),
        "params": float(2 * trainer_naive.total_rank * d),
    }

    # Orthogonal subspace LoRA
    trainer_ortho = OrthogonalLoRATrainer(d, tasks, sub, shared_lora=False)
    hist_ortho = []
    for k in range(tasks):
        X, Y, _, _ = data[k]
        trainer_ortho.fit_task(X, Y, W0, k)
        W = trainer_ortho.predict_matrix(W0)
        hist_ortho.append(eval_tasks(W, list(range(k + 1))))
    results["ortho_lora"] = {
        "final_old_mse": float(np.mean([hist_ortho[-1][k] for k in range(tasks - 1)])),
        "final_new_mse": float(hist_ortho[-1][tasks - 1]),
        "params": float(2 * trainer_ortho.total_rank * d),
    }

    # Initial/base error (new task without adaptation)
    init_new = []
    for k in range(tasks):
        Xt, Yt = data[k][2], data[k][3]
        init_new.append(float(np.mean((W0 @ Xt.T - Yt.T) ** 2)))
    results["base_new_mse"] = float(np.mean(init_new))
    results["forgetting_curve"] = {
        "full_ft": [float(np.mean([h[k] for k in range(i)])) if i else None
                    for i, h in enumerate(full_hist)],
        "naive_lora": [float(np.mean([h[k] for k in range(i)])) if i else None
                       for i, h in enumerate(hist_naive)],
        "ortho_lora": [float(np.mean([h[k] for k in range(i)])) if i else None
                       for i, h in enumerate(hist_ortho)],
    }
    return results


# ---------------------------------------------------------------------------
# Part C: 一致性 LoRA 蒸馏与延迟模型
# ---------------------------------------------------------------------------
class ConsistencyLoRA:
    """用低秩线性残差把多步 RK4 流教师蒸馏为 1 步学生。"""

    def __init__(self, state_dim: int, rank: int = 2):
        self.d = state_dim
        self.rank = rank
        self.P: Optional[np.ndarray] = None
        self.q: Optional[np.ndarray] = None

    def fit(self, X0: np.ndarray, X1: np.ndarray, lam: float = 1e-5) -> None:
        n, d = X0.shape
        Phi = np.concatenate([X0, np.ones((n, 1))], axis=1)
        W = np.linalg.solve(Phi.T @ Phi + lam * np.eye(d + 1), Phi.T @ X1)
        U, S, Vt = np.linalg.svd(W[:-1, :].T, full_matrices=False)
        r = min(self.rank, len(S))
        self.P = (U[:, :r] * S[:r]) @ Vt[:r, :]
        self.q = W[-1, :]

    def step(self, X0: np.ndarray) -> np.ndarray:
        return X0 @ self.P.T + self.q


def rk4_integrate(field, x0: np.ndarray, steps: int, dt: float = 1.0) -> np.ndarray:
    x = x0.copy()
    h = dt / steps
    for i in range(steps):
        t = i * h
        k1 = field(x, t)
        k2 = field(x + 0.5 * h * k1, t + 0.5 * h)
        k3 = field(x + 0.5 * h * k2, t + 0.5 * h)
        k4 = field(x + h * k3, t + h)
        x = x + (h / 6.0) * (k1 + 2 * k2 + 2 * k3 + k4)
    return x


def euler_integrate(field, x0: np.ndarray, steps: int = 1) -> np.ndarray:
    x = x0.copy()
    h = 1.0 / steps
    for i in range(steps):
        x = x + h * field(x, i * h)
    return x


def run_flow_benchmark(seed: int = SEED) -> Dict:
    rng = np.random.default_rng(seed + 11)
    d = 8
    alpha = 0.6
    n_ep = 300
    # 共享基座（近似 DFV 多任务预训练后的平均场）
    M0 = -0.15 * np.eye(d) + 0.12 * rng.normal(size=(d, d))
    u0 = rng.normal(size=d)
    # 任务特异残差（低秩）
    task_fields = []
    for k in range(4):
        r = 2
        B = rng.normal(0, 0.45, size=(d, r))
        A = rng.normal(0, 0.35, size=(r, d))
        dM = B @ A
        db = rng.normal(0, 0.35, size=d)
        du = rng.normal(0, 0.30, size=d)
        task_fields.append((dM, db, du))

    def make_ref(k):
        dM, db, du = task_fields[k]
        M = M0 + dM
        return lambda x, t: x @ M.T + db + alpha * np.cos(np.pi * t) * (u0 + du)

    def make_base():
        return lambda x, t: x @ M0.T + alpha * np.cos(np.pi * t) * u0

    def latency(evals: int, lora: bool) -> float:
        # 标定自第 8 轮 14.3ms@10 步 RK4；每网络前向 0.28ms，基础开销 1.5ms
        return 1.5 + 0.28 * evals + (0.35 if lora else 0.0)

    x0 = rng.normal(size=(n_ep, d))
    errs = {}
    for steps, label, method in [(10, "base_rk4_10", "rk4"), (5, "base_rk4_5", "rk4"),
                                  (2, "base_rk4_2", "rk4"), (1, "base_euler_1", "euler")]:
        total = 0.0
        for k in range(4):
            ref = rk4_integrate(make_ref(k), x0, 64)
            if method == "rk4":
                pred = rk4_integrate(make_base(), x0, steps)
            else:
                pred = euler_integrate(make_base(), x0, steps)
            total += float(np.mean(np.sum((pred - ref) ** 2, axis=1)))
        evals = steps * 4 if method == "rk4" else steps
        errs[label] = {"mse": total / 4, "latency_ms": latency(evals, False), "evals": evals}

    # 任务低秩 LoRA 适配：学习 Δv = ΔM_k x + Δb_k
    lora_errs = {}
    lora_euler_errs = []
    cons_errs = {}
    for k in range(4):
        dM, db, du = task_fields[k]
        # 用探针样本最小二乘拟合低秩残差
        Xs = rng.normal(size=(n_ep, d))
        Ts = rng.uniform(0, 1, size=n_ep)
        base_v = np.stack([x @ M0.T + alpha * np.cos(np.pi * t) * u0 for x, t in zip(Xs, Ts)])
        true_v = np.stack([x @ (M0 + dM).T + db + alpha * np.cos(np.pi * t) * (u0 + du)
                           for x, t in zip(Xs, Ts)])
        res_v = true_v - base_v
        Phi = np.concatenate([Xs, np.ones((n_ep, 1))], axis=1)
        W = np.linalg.solve(Phi.T @ Phi + 1e-4 * np.eye(d + 1), Phi.T @ res_v)
        U, S, Vt = np.linalg.svd(W[:-1, :].T, full_matrices=False)
        P = (U[:, :2] * S[:2]) @ Vt[:2, :]
        q = W[-1, :]
        lora_field = lambda x, t, P=P, q=q: (x @ M0.T + alpha * np.cos(np.pi * t) * u0
                                             + x @ P.T + q)
        ref = rk4_integrate(make_ref(k), x0, 64)
        pred_lora = rk4_integrate(lora_field, x0, 10)
        lora_errs[k] = float(np.mean(np.sum((pred_lora - ref) ** 2, axis=1)))
        pred_lora_euler = euler_integrate(lora_field, x0, 1)
        lora_euler_errs.append(float(np.mean(np.sum((pred_lora_euler - ref) ** 2, axis=1))))
        # 一致性 LoRA：从 LoRA 适配后的 10 步教师蒸馏 1 步端点映射
        teacher = rk4_integrate(lora_field, x0, 10)
        student = ConsistencyLoRA(d, rank=8)
        train_idx = rng.choice(n_ep, size=220, replace=False)
        test_mask = np.ones(n_ep, dtype=bool)
        test_mask[train_idx] = False
        student.fit(x0[train_idx], teacher[train_idx])
        pred_student = student.step(x0[test_mask])
        cons_errs[k] = float(np.mean(np.sum((pred_student - ref[test_mask]) ** 2, axis=1)))

    errs["lora_rk4_10"] = {"mse": float(np.mean(list(lora_errs.values()))),
                           "latency_ms": latency(40, True), "evals": 40}
    errs["lora_euler_1"] = {"mse": float(np.mean(lora_euler_errs)),
                            "latency_ms": latency(1, True), "evals": 1}
    errs["consistency_lora_1"] = {"mse": float(np.mean(list(cons_errs.values()))),
                                  "latency_ms": latency(1, True), "evals": 1}
    return errs


def main() -> None:
    print("=" * 78)
    print("MUF-LoRA (Round 9): Multi-sensor Fusion + LoRA on Depth-Flow-Vocab")
    print("=" * 78)

    rng = np.random.default_rng(SEED)
    fusion = EvidentialFusion()
    n_episodes = 120
    print("\n[Part A] 多传感器证据融合 vs 深度单向感知（16x16 网格, 120 场景）")
    print(f"{'Condition':<24}{'Success':>9}{'Collision':>11}{'AvgSteps':>10}{'BlindHit':>10}")
    print("-" * 64)
    for mode in ["depth_only", "naive", "evidential"]:
        succ, coll, steps, blind_hits = [], [], [], []
        for ep in range(n_episodes):
            scene = make_scene(rng)
            frame = generate_sensors(scene, rng)
            res = run_navigation_episode(scene, frame, fusion, mode, rng)
            succ.append(res["success"])
            coll.append(res["collision"])
            steps.append(res["steps"])
            blind_hits.append(res["blind_hit"])
        label = {"depth_only": "B1 DFV (depth only)",
                 "naive": "B2 Naive sensor concat",
                 "evidential": "B3 Evidential fusion"}[mode]
        print(f"{label:<24}{np.mean(succ):>9.3f}{np.mean(coll):>11.3f}"
              f"{np.mean(steps):>10.1f}{np.mean(blind_hits):>10.3f}")

    print("\n[Part B] 持续适配：全参数微调 vs 朴素 LoRA vs 正交子空间 LoRA")
    lora = run_lora_benchmark()
    print(f"{'Method':<20}{'OldTaskMSE':>12}{'NewTaskMSE':>12}{'Params':>10}{'Param%':>9}")
    print("-" * 63)
    full_params = lora["full_ft"]["params"]
    for key, label in [("full_ft", "Full fine-tune"),
                       ("naive_lora", "Naive shared LoRA"),
                       ("ortho_lora", "Orthogonal LoRA")]:
        r = lora[key]
        print(f"{label:<20}{r['final_old_mse']:>12.5f}{r['final_new_mse']:>12.5f}"
              f"{r['params']:>10.0f}{100*r['params']/full_params:>8.1f}%")
    print(f"Base W0 new-task MSE (no adapt): {lora['base_new_mse']:.5f}")

    print("\n[Part C] 流匹配步数-延迟-精度权衡与一致性 LoRA 蒸馏")
    flow = run_flow_benchmark()
    print(f"{'Variant':<24}{'EndpointMSE':>14}{'Latency(ms)':>13}{'NetEvals':>10}")
    print("-" * 61)
    order = ["base_rk4_10", "base_rk4_5", "base_rk4_2", "base_euler_1",
             "lora_rk4_10", "lora_euler_1", "consistency_lora_1"]
    names = {"base_rk4_10": "DFV base RK4 H=10",
             "base_rk4_5": "DFV base RK4 H=5",
             "base_rk4_2": "DFV base RK4 H=2",
             "base_euler_1": "DFV base Euler H=1",
             "lora_rk4_10": "LoRA-adapted RK4 H=10",
             "lora_euler_1": "LoRA-adapted Euler H=1",
             "consistency_lora_1": "Consistency-LoRA 1-step"}
    for key in order:
        r = flow[key]
        print(f"{names[key]:<24}{r['mse']:>14.5f}{r['latency_ms']:>13.2f}{r['evals']:>10d}")

    # 汇总 MUF-LoRA 相对 DFV 的关键增益
    base_err = flow["base_rk4_10"]["mse"]
    cons = flow["consistency_lora_1"]
    old_base = lora["base_new_mse"]
    print("\n[Summary]")
    print(f"  Blind-spot success: depth_only -> evidential 已由 Part A 给出")
    print(f"  Old-task MSE: full={lora['full_ft']['final_old_mse']:.5f}, "
          f"naive_lora={lora['naive_lora']['final_old_mse']:.5f}, "
          f"ortho_lora={lora['ortho_lora']['final_old_mse']:.5f}")
    print(f"  Flow endpoint MSE: base(H=10)={base_err:.5f} -> "
          f"consistency(H=1)={cons['mse']:.5f}, "
          f"latency {flow['base_rk4_10']['latency_ms']:.2f} -> {cons['latency_ms']:.2f} ms")
    print(f"  Parameter ratio: LoRA {100*lora['ortho_lora']['params']/full_params:.1f}% of full FT")


if __name__ == "__main__":
    main()
