#!/usr/bin/env python3
"""ISG-DP-EMBC 轻量合成参考实现（仅依赖 numpy）。

核心演示：
1. 条件扩散策略生成 2D 避障动作块（多模态：上绕/下绕）；
2. MiniIsaacSim 以并行批次对候选块做物理 rollout 与成本评估；
3. 物理引导扩散采样（best-of-M + 可行性/成本筛选）提升安全与成功率；
4. 蒸馏 SimCritic 预筛候选，减少真实仿真调用；
5. 情感/材料条件改变安全边际与速度上限，并由仿真器统一校验。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
import numpy as np


# ==================== 基础条件 ====================

@dataclass
class Affect:
    label: str = "calm"
    confidence: float = 0.8

    @property
    def speed_cap(self) -> float:
        return {"calm": 1.0, "anxious": 0.65, "excited": 1.05, "fatigued": 0.8}[self.label]

    @property
    def margin_boost(self) -> float:
        return {"calm": 0.10, "anxious": 0.22, "excited": 0.05, "fatigued": 0.16}[self.label]


@dataclass
class Material:
    name: str
    speed_scale: float
    margin_add: float
    energy: float
    fto: bool


MATERIALS = {
    "soft_gripper": Material("soft_gripper", 0.95, 0.05, 0.35, True),
    "hard_gripper": Material("hard_gripper", 1.05, -0.02, 0.55, True),
    "magnetic_gripper": Material("magnetic_gripper", 1.00, 0.00, 0.30, False),
}
AFFECTS = ["calm", "anxious", "excited", "fatigued"]
MAT_LIST = ["soft_gripper", "hard_gripper"]


# ==================== MiniIsaacSim：并行物理 rollout ====================

class MiniIsaacSim:
    """2D 速度控制点质量 + 圆形障碍的批量仿真代理。

    真实系统替换为 Isaac Sim / Isaac Lab 的 vectorized rollout：
    - 批量环境数 B = 候选块数 M × 域随机化场景数 R；
    - 观测/动作/接触力/关节限位由 Isaac Sim 物理步给出；
    - 这里保留与接口一致的 cost/feasible 契约用于合成自检。
    """

    def __init__(self, dt: float = 0.1, horizon: int = 12,
                 obstacle: Tuple[float, float] = (0.0, 0.0),
                 radius: float = 0.50,
                 goal: Tuple[float, float] = (1.20, 0.0),
                 v_max: float = 8.0, goal_tol: float = 0.22):
        self.dt = dt
        self.horizon = horizon
        self.obstacle = np.array(obstacle, dtype=float)
        self.radius = radius
        self.goal = np.array(goal, dtype=float)
        self.v_max = v_max
        self.goal_tol = goal_tol

    def rollout_batch(self, starts: np.ndarray, actions: np.ndarray,
                      affect: Affect, material: Material) -> Dict[str, np.ndarray]:
        """starts: (B,2)；actions: (B,H,2)，对应每个时刻的速度指令。"""
        B, H, _ = actions.shape
        if starts.ndim == 1:
            starts = np.broadcast_to(starts[None, :], (B, 2)).copy()
        p = starts[:, None, :].copy()  # (B,1,2)
        cap = self.v_max * affect.speed_cap * material.speed_scale
        margin_req = affect.margin_boost + material.margin_add

        v = np.clip(actions, -cap, cap)
        speed = np.linalg.norm(v, axis=-1)  # (B,H)
        speed_excess = np.maximum(0.0, speed - cap)

        # 逐步位置与障碍间隙
        p_next = np.empty((B, H, 2), dtype=float)
        cur = starts.copy()
        min_clear = np.full(B, np.inf)
        coll_pen = np.zeros(B)
        for j in range(H):
            cur = cur + v[:, j] * self.dt
            p_next[:, j] = cur
            clear = np.linalg.norm(cur - self.obstacle[None, :], axis=1) - self.radius
            min_clear = np.minimum(min_clear, clear)
            clear_deficit = np.maximum(0.0, margin_req - clear)
            coll_pen += clear_deficit ** 2

        end_clear = np.linalg.norm(p_next, axis=-1) - self.radius
        goal_dist = np.linalg.norm(p_next - self.goal[None, None, :], axis=-1)[:, -1]
        goal_dist = np.maximum(0.0, goal_dist - self.goal_tol)
        accel = np.diff(v, axis=1) / self.dt if H > 1 else np.zeros((B, H, 2))
        effort = np.sum(v ** 2, axis=(1, 2))
        smooth = np.sum(accel ** 2, axis=(1, 2))

        violation = (20.0 * goal_dist ** 2
                     + 200.0 * coll_pen
                     + 5.0 * np.sum(speed_excess ** 2, axis=1))
        cost = violation + 0.002 * effort + 0.0005 * smooth
        feasible = (goal_dist <= 1e-6) & (np.sum(speed_excess ** 2, axis=1) <= 1e-12) \
                   & (min_clear >= margin_req - 1e-9)
        return {
            "cost": cost,
            "violation": violation,
            "feasible": feasible,
            "min_clearance": min_clear,
            "goal_dist": goal_dist,
            "max_speed": np.max(speed, axis=1),
            "end_pos": p_next[:, -1],
        }


# ==================== 小型 numpy MLP ====================

class MLP:
    def __init__(self, sizes: List[int], seed: int = 0, lr: float = 1e-3):
        rng = np.random.default_rng(seed)
        self.sizes = sizes
        self.W = [rng.normal(0, np.sqrt(2.0 / sizes[i]), (sizes[i], sizes[i + 1]))
                  for i in range(len(sizes) - 1)]
        self.b = [np.zeros(sizes[i + 1]) for i in range(len(sizes) - 1)]
        self.lr = lr
        self.m_w = [np.zeros_like(w) for w in self.W]
        self.v_w = [np.zeros_like(w) for w in self.W]
        self.m_b = [np.zeros_like(b) for b in self.b]
        self.v_b = [np.zeros_like(b) for b in self.b]
        self.t = 0

    def forward(self, x: np.ndarray, cache: bool = False):
        hs = [x]
        zs = []
        for i in range(len(self.W) - 1):
            z = hs[-1] @ self.W[i] + self.b[i]
            zs.append(z)
            hs.append(np.tanh(z))
        out = hs[-1] @ self.W[-1] + self.b[-1]
        if cache:
            return out, hs, zs
        return out

    def backward(self, grad_out: np.ndarray, hs: List[np.ndarray], zs: List[np.ndarray]):
        gW = [None] * len(self.W)
        gb = [None] * len(self.b)
        g = grad_out
        for i in range(len(self.W) - 1, -1, -1):
            gW[i] = hs[i].T @ g
            gb[i] = np.sum(g, axis=0)
            if i > 0:
                g = (g @ self.W[i].T) * (1.0 - hs[i] ** 2)
        return gW, gb

    def adam_step(self, gW, gb, beta1=0.9, beta2=0.999, eps=1e-8):
        self.t += 1
        for i in range(len(self.W)):
            self.m_w[i] = beta1 * self.m_w[i] + (1 - beta1) * gW[i]
            self.v_w[i] = beta2 * self.v_w[i] + (1 - beta2) * (gW[i] ** 2)
            self.m_b[i] = beta1 * self.m_b[i] + (1 - beta1) * gb[i]
            self.v_b[i] = beta2 * self.v_b[i] + (1 - beta2) * (gb[i] ** 2)
            mhat_w = self.m_w[i] / (1 - beta1 ** self.t)
            vhat_w = self.v_w[i] / (1 - beta2 ** self.t)
            mhat_b = self.m_b[i] / (1 - beta1 ** self.t)
            vhat_b = self.v_b[i] / (1 - beta2 ** self.t)
            self.W[i] -= self.lr * mhat_w / (np.sqrt(vhat_w) + eps)
            self.b[i] -= self.lr * mhat_b / (np.sqrt(vhat_b) + eps)


# ==================== 条件扩散策略 ====================

class TinyDiffusionPolicy:
    """条件 DDPM 动作块策略：x = flatten(action_chunk) ∈ R^(H*2)。"""

    def __init__(self, horizon: int = 12, action_dim: int = 2,
                 n_steps: int = 20, cond_dim: int = 6,
                 hidden: int = 64, seed: int = 0):
        self.H = horizon
        self.d = action_dim
        self.D = horizon * action_dim
        self.T = n_steps
        self.cond_dim = cond_dim
        self.time_dim = 8
        betas = np.linspace(1e-4, 0.05, n_steps)
        self.betas = betas
        self.alphas = 1.0 - betas
        self.alpha_bars = np.cumprod(self.alphas)
        in_dim = self.D + self.time_dim + cond_dim
        self.net = MLP([in_dim, hidden, hidden, self.D], seed=seed, lr=1.5e-3)
        self.rng = np.random.default_rng(seed)
        self.x_mean = np.zeros(self.D)
        self.x_std = np.ones(self.D)

    def time_embed(self, n: np.ndarray) -> np.ndarray:
        n = np.asarray(n, dtype=float)[:, None] / self.T
        freqs = np.array([1.0, 2.0, 4.0, 8.0])[None, :]
        ang = n * freqs * np.pi
        return np.concatenate([np.sin(ang), np.cos(ang)], axis=1)

    def _features(self, x: np.ndarray, n: np.ndarray, cond: np.ndarray) -> np.ndarray:
        te = self.time_embed(n)
        return np.concatenate([x, te, cond], axis=1)

    def fit(self, chunks: np.ndarray, conds: np.ndarray,
            steps: int = 1500, batch_size: int = 64, verbose: bool = False):
        N = chunks.shape[0]
        X_raw = chunks.reshape(N, self.D)
        self.x_mean = X_raw.mean(axis=0)
        self.x_std = X_raw.std(axis=0) + 1e-6
        X = (X_raw - self.x_mean) / self.x_std
        for step in range(steps):
            idx = self.rng.integers(0, N, size=batch_size)
            x0 = X[idx]
            c = conds[idx]
            n = self.rng.integers(1, self.T + 1, size=batch_size)
            eps = self.rng.normal(0, 1, size=x0.shape)
            ab = self.alpha_bars[n - 1][:, None]
            xt = np.sqrt(ab) * x0 + np.sqrt(1.0 - ab) * eps
            inp = self._features(xt, n, c)
            pred, hs, zs = self.net.forward(inp, cache=True)
            diff = pred - eps
            loss = np.mean(diff ** 2)
            grad = 2.0 * diff / diff.size
            gW, gb = self.net.backward(grad, hs, zs)
            self.net.adam_step(gW, gb)
            if verbose and (step + 1) % 500 == 0:
                print(f"  diffusion step {step+1}: mse={loss:.4f}")
        return self

    def sample(self, cond: np.ndarray, n_samples: int = 1,
               generator: Optional[np.random.Generator] = None) -> np.ndarray:
        if generator is None:
            generator = self.rng
        c = np.broadcast_to(cond[None, :], (n_samples, self.cond_dim))
        x = generator.normal(0, 1, size=(n_samples, self.D))
        for n in range(self.T, 0, -1):
            nn = np.full(n_samples, n)
            inp = self._features(x, nn, c)
            eps = self.net.forward(inp)
            a = self.alphas[n - 1]
            ab = self.alpha_bars[n - 1]
            mean = (x - (self.betas[n - 1] / np.sqrt(1.0 - ab)) * eps) / np.sqrt(a)
            if n > 1:
                z = generator.normal(0, 1, size=x.shape)
                x = mean + np.sqrt(self.betas[n - 1]) * z
            else:
                x = mean
        x = x * self.x_std[None, :] + self.x_mean[None, :]
        return x.reshape(n_samples, self.H, self.d)


# ==================== 条件编码 ====================

def make_condition(affect: Affect, material: Material) -> np.ndarray:
    a = np.zeros(len(AFFECTS))
    a[AFFECTS.index(affect.label)] = affect.confidence
    m = np.zeros(len(MAT_LIST))
    m[MAT_LIST.index(material.name)] = 1.0
    return np.concatenate([a, m])


# ==================== 合成演示数据 ====================

def _bezier_chunk(side: int, height: float, horizon: int, dt: float,
                  start: Tuple[float, float] = (-1.2, 0.0),
                  goal: Tuple[float, float] = (1.2, 0.0),
                  noise: float = 0.0, rng: Optional[np.random.Generator] = None) -> np.ndarray:
    t = np.linspace(0.0, 1.0, horizon + 1)
    p0 = np.array(start, dtype=float)
    p2 = np.array(goal, dtype=float)
    p1 = np.array([0.0, side * height], dtype=float)
    pts = ((1 - t) ** 2)[:, None] * p0 + (2 * (1 - t) * t)[:, None] * p1 + (t ** 2)[:, None] * p2
    if noise > 0 and rng is not None:
        pts = pts + rng.normal(0, noise, size=pts.shape)
    vel = np.diff(pts, axis=0) / dt
    return vel


def build_dataset(n: int = 600, seed: int = 0) -> Tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    sim = MiniIsaacSim()
    chunks_pop, conds_pop = [], []
    for _ in range(n):
        aff = Affect(AFFECTS[rng.integers(0, len(AFFECTS))], 0.8)
        mat = MATERIALS[MAT_LIST[rng.integers(0, len(MAT_LIST))]]
        side = 1 if rng.random() < 0.5 else -1
        margin = aff.margin_boost + mat.margin_add
        height = 2.0 * (sim.radius + margin + 0.28) + rng.normal(0, 0.06)
        vel = _bezier_chunk(side, height, sim.horizon, sim.dt,
                            noise=0.02, rng=rng)
        out = sim.rollout_batch(np.array([[-1.2, 0.0]]), vel[None, :, :], aff, mat)
        if not out["feasible"][0]:
            # 生成数据尽量保持在可行域内（真实系统由专家/规划器提供）
            height *= 1.15
            vel = _bezier_chunk(side, height, sim.horizon, sim.dt,
                                noise=0.01, rng=rng)
        chunks_pop.append(vel)
        conds_pop.append(make_condition(aff, mat))
    return np.array(chunks_pop, dtype=float), np.array(conds_pop, dtype=float)


# ==================== 蒸馏 SimCritic ====================

class SimCritic:
    """从 Isaac Sim 并行 rollout 数据集蒸馏成本预测器（小 MLP）。"""

    def __init__(self, horizon: int = 12, action_dim: int = 2,
                 cond_dim: int = 6, seed: int = 1):
        self.H = horizon
        self.d = action_dim
        self.cond_dim = cond_dim
        self.net = MLP([horizon * action_dim + cond_dim, 64, 64, 1],
                       seed=seed, lr=1.5e-3)
        self.mean = 0.0
        self.std = 1.0

    def fit(self, actions: np.ndarray, conds: np.ndarray, costs: np.ndarray,
            steps: int = 800, batch_size: int = 64, seed: int = 1):
        rng = np.random.default_rng(seed)
        X = actions.reshape(actions.shape[0], -1)
        self.mean = float(np.mean(costs))
        self.std = float(np.std(costs) + 1e-8)
        y = (costs - self.mean) / self.std
        for _ in range(steps):
            idx = rng.integers(0, len(X), size=batch_size)
            inp = np.concatenate([X[idx], conds[idx]], axis=1)
            pred, hs, zs = self.net.forward(inp, cache=True)
            diff = pred[:, 0] - y[idx]
            grad = (2.0 * diff / diff.size)[:, None]
            gW, gb = self.net.backward(grad, hs, zs)
            self.net.adam_step(gW, gb)
        pred = self.predict(actions, conds)
        mae = float(np.mean(np.abs(pred - costs)))
        return mae

    def predict(self, actions: np.ndarray, conds: np.ndarray) -> np.ndarray:
        single = actions.ndim == 2
        if single:
            actions = actions[None, :, :]
            conds = conds[None, :]
        X = actions.reshape(actions.shape[0], -1)
        inp = np.concatenate([X, conds], axis=1)
        out = self.net.forward(inp)[:, 0] * self.std + self.mean
        return out[0] if single else out


# ==================== 对比采样与验证 ====================

def evaluate_policy(policy: TinyDiffusionPolicy, sim: MiniIsaacSim,
                    affect: Affect, material: Material,
                    n_episodes: int = 200, n_candidates: int = 8,
                    critic: Optional[SimCritic] = None,
                    critic_top_k: int = 2,
                    start: Tuple[float, float] = (-1.2, 0.0),
                    seed: int = 0) -> Dict[str, float]:
    rng = np.random.default_rng(seed)
    cond = make_condition(affect, material)
    starts = np.broadcast_to(np.array(start)[None, :], (n_episodes, 2)).copy()

    # 1) 无引导：每条 episode 单个样本
    chunks = policy.sample(cond, n_samples=n_episodes, generator=rng)
    out0 = sim.rollout_batch(starts, chunks, affect, material)

    # 2) 全量物理验证：每条 episode M 个候选，全部送入 MiniIsaacSim
    all_chunks = policy.sample(cond, n_samples=n_episodes * n_candidates,
                               generator=rng).reshape(n_episodes, n_candidates, sim.horizon, -1)
    # rollout_batch 接受 (B,H,2)，这里逐候选展平 B = n_episodes*n_candidates
    flat = all_chunks.reshape(-1, sim.horizon, 2)
    flat_starts = np.repeat(starts, n_candidates, axis=0)
    out_all = sim.rollout_batch(flat_starts, flat, affect, material)
    feas_all = out_all["feasible"].reshape(n_episodes, n_candidates)
    cost_all = out_all["cost"].reshape(n_episodes, n_candidates)
    # 可行则取最低成本；不可行取成本最低作为 fallback
    score = np.where(feas_all, cost_all, cost_all + 1e6)
    best_idx = np.argmin(score, axis=1)
    rows = np.arange(n_episodes)
    guided_feas = float(np.mean(feas_all[rows, best_idx]))
    guided_cost = float(np.mean(cost_all[rows, best_idx]))

    # 3) 蒸馏 critic 预筛：先从 M 中按 critic 成本选 top-k，再真实验证
    critic_sim_calls = 0.0
    critic_feas = 0.0
    critic_cost = 0.0
    if critic is not None:
        flat_conds = np.repeat(cond[None, :], n_episodes * n_candidates, axis=0)
        pred_cost = critic.predict(flat.reshape(n_episodes * n_candidates, sim.horizon, 2),
                                   flat_conds)
        pred_cost = pred_cost.reshape(n_episodes, n_candidates)
        top_idx = np.argsort(pred_cost, axis=1)[:, :critic_top_k]
        # 只对 top-k 调真实 sim
        sel_chunks = all_chunks[rows[:, None], top_idx]  # (N,k,H,2)
        sel_flat = sel_chunks.reshape(-1, sim.horizon, 2)
        sel_starts = np.repeat(starts, critic_top_k, axis=0)
        out_c = sim.rollout_batch(sel_starts, sel_flat, affect, material)
        feas_c = out_c["feasible"].reshape(n_episodes, critic_top_k)
        cost_c = out_c["cost"].reshape(n_episodes, critic_top_k)
        score_c = np.where(feas_c, cost_c, cost_c + 1e6)
        best_c = np.argmin(score_c, axis=1)
        critic_feas = float(np.mean(feas_c[rows, best_c]))
        critic_cost = float(np.mean(cost_c[rows, best_c]))
        critic_sim_calls = float(critic_top_k)

    return {
        "unguided_feasible_rate": float(np.mean(out0["feasible"])),
        "unguided_cost": float(np.mean(out0["cost"])),
        "unguided_min_clearance": float(np.mean(out0["min_clearance"])),
        "guided_feasible_rate": guided_feas,
        "guided_cost": guided_cost,
        "guided_sim_calls": float(n_candidates),
        "critic_feasible_rate": critic_feas,
        "critic_cost": critic_cost,
        "critic_sim_calls": critic_sim_calls,
    }


def demo(verbose: bool = True) -> Dict[str, object]:
    print("=" * 72)
    print("ISG-DP-EMBC 合成自检：条件扩散块策略 + Isaac-Sim 物理反实验证")
    print("=" * 72)
    sim = MiniIsaacSim()
    print(f"[0] 场景: start=(-1.2,0) goal=({sim.goal[0]:.2f},{sim.goal[1]:.2f}) "
          f"obstacle_r={sim.radius} H={sim.horizon} dt={sim.dt}")

    print("[1] 生成专家演示数据并训练条件扩散策略 ...")
    chunks, conds = build_dataset(n=600, seed=0)
    policy = TinyDiffusionPolicy(horizon=sim.horizon, action_dim=2,
                                 n_steps=20, cond_dim=6, hidden=64, seed=0)
    policy.fit(chunks, conds, steps=4000, batch_size=64, verbose=verbose)

    print("[2] 离线采集 Isaac Sim 并行 rollout，训练 SimCritic ...")
    rng = np.random.default_rng(42)
    # 用随机候选 + 专家扰动覆盖更广成本区间
    n_crit = 1200
    aff_s = [Affect(AFFECTS[rng.integers(0, 4)], 0.8) for _ in range(n_crit)]
    mat_s = [MATERIALS[MAT_LIST[rng.integers(0, 2)]] for _ in range(n_crit)]
    c_actions = []
    c_conds = []
    c_costs = []
    for aff, mat in zip(aff_s, mat_s):
        cond = make_condition(aff, mat)
        cand = policy.sample(cond, n_samples=4, generator=rng)  # (4,H,2)
        # 叠加上下扰动，人为覆盖不可行区域
        cand = cand + rng.normal(0, 0.6, size=cand.shape)
        out = sim.rollout_batch(np.tile(np.array([[-1.2, 0.0]]), (4, 1)),
                                cand, aff, mat)
        c_actions.append(cand)
        c_conds.append(np.tile(cond, (4, 1)))
        c_costs.append(out["cost"])
    c_actions = np.concatenate(c_actions, axis=0)
    c_conds = np.concatenate(c_conds, axis=0)
    c_costs = np.concatenate(c_costs, axis=0)
    critic = SimCritic(horizon=sim.horizon, action_dim=2, cond_dim=6, seed=1)
    mae = critic.fit(c_actions, c_conds, c_costs, steps=800, seed=1)
    print(f"    SimCritic 离线成本预测 MAE = {mae:.4f}")

    print("[3] 对比评估（每个设置 200 episodes）...")
    rows = []
    for label, aff in [("calm", Affect("calm", 0.8)),
                       ("anxious", Affect("anxious", 0.8)),
                       ("excited", Affect("excited", 0.8)),
                       ("fatigued", Affect("fatigued", 0.8))]:
        mat = MATERIALS["soft_gripper"]
        res = evaluate_policy(policy, sim, aff, mat, n_episodes=200,
                              n_candidates=8, critic=critic, critic_top_k=2, seed=7)
        res["affect"] = label
        rows.append(res)
        print(f"  affect={label:9s} | unguided feas={res['unguided_feasible_rate']:.3f} "
              f"cost={res['unguided_cost']:.3f} clear={res['unguided_min_clearance']:.3f} "
              f"| guided feas={res['guided_feasible_rate']:.3f} "
              f"cost={res['guided_cost']:.3f} sim_calls={res['guided_sim_calls']:.0f} "
              f"| critic feas={res['critic_feasible_rate']:.3f} "
              f"cost={res['critic_cost']:.3f} sim_calls={res['critic_sim_calls']:.0f}")

    print("[4] 分离障碍 OOD 分布偏移测试（obstacle radius=0.60）...")
    sim_ood = MiniIsaacSim(radius=0.60)
    aff = Affect("calm", 0.8)
    mat = MATERIALS["soft_gripper"]
    res_ood = evaluate_policy(policy, sim_ood, aff, mat, n_episodes=200,
                              n_candidates=8, critic=critic, critic_top_k=2, seed=11)
    print(f"  OOD r=0.60 | unguided feas={res_ood['unguided_feasible_rate']:.3f} "
          f"cost={res_ood['unguided_cost']:.3f} "
          f"| guided feas={res_ood['guided_feasible_rate']:.3f} cost={res_ood['guided_cost']:.3f} "
          f"| critic feas={res_ood['critic_feasible_rate']:.3f} "
          f"cost={res_ood['critic_cost']:.3f} sim_calls={res_ood['critic_sim_calls']:.0f}")

    print("=" * 72)
    return {"nominal_rows": rows, "ood": res_ood, "critic_mae": mae}


if __name__ == "__main__":
    demo(verbose=True)
