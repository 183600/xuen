# ISG-DP-EMBC 产物：Isaac-Sim 锚定的扩散块控制器（方案 + 伪代码 + 实测自检）

> 承袭既有 EMBC 的事件自动机、动作块、延迟感知、情感/材料条件化框架；本轮将**条件扩散动作块生成**与 **Isaac Sim GPU 并行物理反事实验证**接入同一闭环。完整可运行参考实现位于 `/home/runner/work/xuen/xuen/workspace/isgdp_embc.py`（仅依赖 numpy），合成自检可用 `PYTHONPATH=.pylibs python isgdp_embc.py` 复现。

## 1. 核心方案概述

ISG-DP-EMBC 把一次决策拆成四个职责清晰、可分别验证的层：

1. **条件扩散提议层**：给定事件自动机块类型 $g_k$、指令嵌入 $e$、情感 $p$、材料 $m_k$、延迟特征 $L_t$，扩散策略生成 $M$ 个动作块候选 $a_{0:H-1}$；随机性保留多模态绕行/抓取/恢复策略。
2. **Isaac Sim 物理反事实层**：对候选块做批量物理 rollout（可叠加域随机化场景 $\xi$），计算碰撞、速度/关节限位、接触力、任务进度、平滑与能耗成本，输出可行集与排序。
3. **蒸馏 critic 摊销层**：离线用 Isaac Sim rollout 训练 $C_\phi(s,a)$ 并在校准集上做保形校准；在线仅对 top-$k$ 候选调真实仿真，把验证成本从 $M$ 降到 $k$。
4. **事件/延迟/安全执行层**：按事件自动机里程碑触发重规划；用延迟与 critic 不确定度裁剪可执行前缀 $h_k$；块末验证失败仅回滚当前块并触发恢复，失败样本回流仿真训练集。

关键思想：**扩散策略不承担物理正确性证明，仿真器不承担多模态生成，critic 不承担最终安全裁判**；三者通过「生成—验证—蒸馏—回流」形成可审计闭环。

## 2. Python 实现骨架（核心模块）

以下代码与 `isgdp_embc.py` 一致，MLP 的反向传播/Adam 细节见该文件。

```python
from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
import numpy as np

# ==================== 条件：情感与材料 ====================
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
    "soft_gripper":     Material("soft_gripper",     0.95,  0.05, 0.35, True),
    "hard_gripper":     Material("hard_gripper",     1.05, -0.02, 0.55, True),
    "magnetic_gripper": Material("magnetic_gripper", 1.00,  0.00, 0.30, False),  # FTO 硬过滤
}
AFFECTS = ["calm", "anxious", "excited", "fatigued"]
MAT_LIST = ["soft_gripper", "hard_gripper"]

def make_condition(affect: Affect, material: Material) -> np.ndarray:
    a = np.zeros(len(AFFECTS)); a[AFFECTS.index(affect.label)] = affect.confidence
    m = np.zeros(len(MAT_LIST)); m[MAT_LIST.index(material.name)] = 1.0
    return np.concatenate([a, m])
```

```python
# ==================== Isaac Sim 批量物理 rollout 代理 ====================
class MiniIsaacSim:
    """合成代理：2D 速度控制点质量 + 圆形障碍；接口对应 Isaac Lab vectorized env。
    真实实现中 rollout_batch 调用 Isaac Sim 的 parallel env：
      B = M 候选 × R 域随机化场景；返回每步状态、接触力、碰撞、限位与成本。
    """
    def __init__(self, dt=0.1, horizon=12, obstacle=(0.0, 0.0), radius=0.50,
                 goal=(1.20, 0.0), v_max=8.0, goal_tol=0.22):
        self.dt, self.horizon = dt, horizon
        self.obstacle = np.array(obstacle, dtype=float)
        self.radius = radius
        self.goal = np.array(goal, dtype=float)
        self.v_max = v_max
        self.goal_tol = goal_tol

    def rollout_batch(self, starts, actions, affect: Affect, material: Material):
        B, H, _ = actions.shape
        if starts.ndim == 1:
            starts = np.broadcast_to(starts[None, :], (B, 2)).copy()
        cap = self.v_max * affect.speed_cap * material.speed_scale
        margin_req = affect.margin_boost + material.margin_add
        v = np.clip(actions, -cap, cap)
        speed = np.linalg.norm(v, axis=-1)
        speed_excess = np.maximum(0.0, speed - cap)

        cur = starts.copy()
        min_clear = np.full(B, np.inf)
        coll_pen = np.zeros(B)
        p_next = np.empty((B, H, 2))
        for j in range(H):
            cur = cur + v[:, j] * self.dt
            p_next[:, j] = cur
            clear = np.linalg.norm(cur - self.obstacle[None, :], axis=1) - self.radius
            min_clear = np.minimum(min_clear, clear)
            coll_pen += np.maximum(0.0, margin_req - clear) ** 2

        goal_dist = np.linalg.norm(
            p_next[:, -1] - self.goal[None, :], axis=1)
        goal_dist = np.maximum(0.0, goal_dist - self.goal_tol)
        accel = np.diff(v, axis=1) / self.dt
        effort = np.sum(v ** 2, axis=(1, 2))
        smooth = np.sum(accel ** 2, axis=(1, 2))

        violation = (20.0 * goal_dist ** 2 + 200.0 * coll_pen
                     + 5.0 * np.sum(speed_excess ** 2, axis=1))
        cost = violation + 0.002 * effort + 0.0005 * smooth
        feasible = ((goal_dist <= 1e-6)
                    & (np.sum(speed_excess ** 2, axis=1) <= 1e-12)
                    & (min_clear >= margin_req - 1e-9))
        return {"cost": cost, "violation": violation, "feasible": feasible,
                "min_clearance": min_clear, "goal_dist": goal_dist,
                "max_speed": np.max(speed, axis=1), "end_pos": p_next[:, -1]}
```

```python
# ==================== 条件扩散块策略（DDPM + 3 层 tanh MLP） ====================
class TinyDiffusionPolicy:
    def __init__(self, horizon=12, action_dim=2, n_steps=20,
                 cond_dim=6, hidden=64, seed=0):
        self.H, self.d = horizon, action_dim
        self.D = horizon * action_dim
        self.T, self.cond_dim = n_steps, cond_dim
        betas = np.linspace(1e-4, 0.05, n_steps)
        self.betas = betas
        self.alphas = 1.0 - betas
        self.alpha_bars = np.cumprod(self.alphas)
        self.net = MLP([self.D + 8 + cond_dim, hidden, hidden, self.D],
                       seed=seed, lr=1.5e-3)   # 8 维时间正弦嵌入
        self.rng = np.random.default_rng(seed)
        self.x_mean = np.zeros(self.D)
        self.x_std = np.ones(self.D)

    def time_embed(self, n):
        n = np.asarray(n, dtype=float)[:, None] / self.T
        ang = n * np.array([1.0, 2.0, 4.0, 8.0])[None, :] * np.pi
        return np.concatenate([np.sin(ang), np.cos(ang)], axis=1)

    def _features(self, x, n, cond):
        return np.concatenate([x, self.time_embed(n), cond], axis=1)

    def fit(self, chunks, conds, steps=4000, batch_size=64, verbose=False):
        N = chunks.shape[0]
        X_raw = chunks.reshape(N, self.D)
        self.x_mean = X_raw.mean(axis=0)
        self.x_std = X_raw.std(axis=0) + 1e-6
        X = (X_raw - self.x_mean) / self.x_std
        for step in range(steps):
            idx = self.rng.integers(0, N, size=batch_size)
            x0, c = X[idx], conds[idx]
            n = self.rng.integers(1, self.T + 1, size=batch_size)
            eps = self.rng.normal(0, 1, size=x0.shape)
            ab = self.alpha_bars[n - 1][:, None]
            xt = np.sqrt(ab) * x0 + np.sqrt(1.0 - ab) * eps
            pred, hs, zs = self.net.forward(self._features(xt, n, c), cache=True)
            diff = pred - eps
            gW, gb = self.net.backward(2.0 * diff / diff.size, hs, zs)
            self.net.adam_step(gW, gb)
        return self

    def sample(self, cond, n_samples=1, generator=None):
        if generator is None:
            generator = self.rng
        c = np.broadcast_to(cond[None, :], (n_samples, self.cond_dim))
        x = generator.normal(0, 1, size=(n_samples, self.D))
        for n in range(self.T, 0, -1):
            eps = self.net.forward(self._features(x, np.full(n_samples, n), c))
            a, ab, b = self.alphas[n - 1], self.alpha_bars[n - 1], self.betas[n - 1]
            mean = (x - (b / np.sqrt(1.0 - ab)) * eps) / np.sqrt(a)
            x = mean + (np.sqrt(b) * generator.normal(0, 1, size=x.shape) if n > 1 else 0.0)
        x = x * self.x_std[None, :] + self.x_mean[None, :]
        return x.reshape(n_samples, self.H, self.d)
```

```python
# ==================== 蒸馏 SimCritic ====================
class SimCritic:
    def __init__(self, horizon=12, action_dim=2, cond_dim=6, seed=1):
        self.H, self.d, self.cond_dim = horizon, action_dim, cond_dim
        self.net = MLP([horizon * action_dim + cond_dim, 64, 64, 1],
                       seed=seed, lr=1.5e-3)
        self.mean, self.std = 0.0, 1.0

    def fit(self, actions, conds, costs, steps=800, batch_size=64, seed=1):
        rng = np.random.default_rng(seed)
        X = actions.reshape(actions.shape[0], -1)
        self.mean, self.std = float(np.mean(costs)), float(np.std(costs) + 1e-8)
        y = (costs - self.mean) / self.std
        for _ in range(steps):
            idx = rng.integers(0, len(X), size=batch_size)
            inp = np.concatenate([X[idx], conds[idx]], axis=1)
            pred, hs, zs = self.net.forward(inp, cache=True)
            diff = pred[:, 0] - y[idx]
            gW, gb = self.net.backward((2.0 * diff / diff.size)[:, None], hs, zs)
            self.net.adam_step(gW, gb)
        return float(np.mean(np.abs(self.predict(actions, conds) - costs)))

    def predict(self, actions, conds):
        single = actions.ndim == 2
        if single:
            actions, conds = actions[None], conds[None]
        inp = np.concatenate([actions.reshape(actions.shape[0], -1), conds], axis=1)
        out = self.net.forward(inp)[:, 0] * self.std + self.mean
        return out[0] if single else out
```

```python
# ==================== 物理验证 / critic 预筛的对比评估 ====================
def evaluate_policy(policy, sim, affect, material, n_episodes=200,
                    n_candidates=8, critic=None, critic_top_k=2,
                    start=(-1.2, 0.0), seed=0):
    rng = np.random.default_rng(seed)
    cond = make_condition(affect, material)
    starts = np.broadcast_to(np.array(start)[None, :], (n_episodes, 2)).copy()

    # (a) 无引导：每 episode 一个扩散样本
    chunks = policy.sample(cond, n_samples=n_episodes, generator=rng)
    out0 = sim.rollout_batch(starts, chunks, affect, material)

    # (b) 全量物理验证：每 episode M 个候选，全部送入 MiniIsaacSim
    all_chunks = policy.sample(cond, n_samples=n_episodes * n_candidates,
                               generator=rng).reshape(n_episodes, n_candidates,
                                                       sim.horizon, -1)
    flat = all_chunks.reshape(-1, sim.horizon, 2)
    out_all = sim.rollout_batch(np.repeat(starts, n_candidates, axis=0),
                                flat, affect, material)
    feas = out_all["feasible"].reshape(n_episodes, n_candidates)
    cost = out_all["cost"].reshape(n_episodes, n_candidates)
    best = np.argmin(np.where(feas, cost, cost + 1e6), axis=1)
    rows = np.arange(n_episodes)
    guided_feas = float(np.mean(feas[rows, best]))
    guided_cost = float(np.mean(cost[rows, best]))

    # (c) 蒸馏 critic 预筛 top-k，仅对 top-k 调真实 sim
    critic_feas = critic_cost = 0.0
    if critic is not None:
        flat_cond = np.repeat(cond[None, :], n_episodes * n_candidates, axis=0)
        pred = critic.predict(flat, flat_cond).reshape(n_episodes, n_candidates)
        top_idx = np.argsort(pred, axis=1)[:, :critic_top_k]
        sel = all_chunks[rows[:, None], top_idx].reshape(-1, sim.horizon, 2)
        out_c = sim.rollout_batch(np.repeat(starts, critic_top_k, axis=0),
                                  sel, affect, material)
        feas_c = out_c["feasible"].reshape(n_episodes, critic_top_k)
        cost_c = out_c["cost"].reshape(n_episodes, critic_top_k)
        best_c = np.argmin(np.where(feas_c, cost_c, cost_c + 1e6), axis=1)
        critic_feas = float(np.mean(feas_c[rows, best_c]))
        critic_cost = float(np.mean(cost_c[rows, best_c]))

    return {"unguided_feasible_rate": float(np.mean(out0["feasible"])),
            "unguided_cost": float(np.mean(out0["cost"])),
            "unguided_min_clearance": float(np.mean(out0["min_clearance"])),
            "guided_feasible_rate": guided_feas, "guided_cost": guided_cost,
            "guided_sim_calls": float(n_candidates),
            "critic_feasible_rate": critic_feas, "critic_cost": critic_cost,
            "critic_sim_calls": float(critic_top_k)}
```

```python
# ==================== 在 MIS/Isaac Sim 中落地时的调用骨架（伪代码） ====================
# from isaacsim import SimulationApp
# app = SimulationApp({"headless": True}); import omni.isaac.lab ...
# env = IsaacLabVectorizedEnv(task_cfg, num_envs=M * R, seed=...)
# env.set_domain_randomization(xi_sampler)  # 摩擦/质量/光照/相机/延迟
#
# def isgdp_decide(obs, chunk_spec, affect, level, L_feat):
#     cond = encode_condition(chunk_spec, obs.instruction, affect, material, L_feat)
#     cand = diffusion.sample(cond, n_samples=M)                # (M, H, d)
#     u = critic.predict(obs.state, cand)                       # U_alpha 预筛
#     top = top_k(cand, u, k=K)
#     if K < M:
#         verdict = isaac_lab.rollout_batch(top, xi_sampler, num_scenes=R)
#         a_star = argmin_feasible(verdict.cost, verdict.feasible)
#         if a_star is None:
#             return FALLBACK_HOLD_OR_RECOVERY(obs)
#     h = prefix_len(H, L_hat, L_verify, sigma_phi, K, dt)       # 定义 4
#     return a_star[:h]
```

## 3. 关键算法细节与推导

### (1) 条件扩散块训练与采样

- 数据采集：Isaac Sim 批量专家轨迹 + 失败恢复片段，按事件自动机切块；每块记录 $(g_k,e,p,m_k,L_t)$ 条件。训练时对延迟/物理参数做域随机化。
- 损失：$\mathcal{L}_{diff}=\mathbb{E}_{a_0,n,\epsilon}\|\epsilon-\epsilon_\theta(\sqrt{\bar\alpha_n}a_0+\sqrt{1-\bar\alpha_n}\epsilon,n,c_k)\|^2$；对每个维度做 $z$-score 归一化以稳定小数据训练。
- 采样：DDPM 反向 $T$ 步；也可用 DDIM/一致性蒸馏减少步数。情感通过条件嵌入 + 采样温度/CFG 尺度进入；材料通过条件嵌入 + 物理参数进入 `MiniIsaacSim`/Isaac Sim。

### (2) 物理引导与 best-of-$M$

对 $M$ 个候选 $C_i=C_{Sim}(a_i)$：

- 若单样本可行概率 $p_f$，则 $P(\exists i:a_i\in\mathcal{F})=1-(1-p_f)^M$。
- 成本单调：$\mathbb{E}[\min_{i\le M}C_i]\le\mathbb{E}[C_1]$；可行性过滤后再取最小只会更优。
- 相关候选下以有效样本量 $M_{eff}$ 替代 $M$（可通过候选间动作距离估计）。
- 若在去噪过程中使用 critic 引导，可提前让粒子向低成本方向移动；但为避免 critic 分布外误差导致假安全，最终仍由真实 Isaac Sim 验证 top-$k$。

### (3) SimCritic 蒸馏与保形校准

离线收集 $\mathcal{D}_{Sim}=\{(s,a,\xi,C_{Sim})\}$，训练回归 $C_\phi$。在独立校准集计算残差 $r_i=C_{Sim,i}-C_{\phi,i}$，取 $\hat q_{1-\alpha}$ 为 $(1-\alpha)$ 上分位数，构造 $U_\alpha(s,a)=C_\phi(s,a)+\hat q_{1-\alpha}$。在线仅对 critic 排序 top-$k$ 的真实验证；若 $U_\alpha\le\tau$ 且真实仿真确认，则记为通过；否则回退 HOLD/恢复。保形覆盖在交换性成立时为 $P(C_{Sim}\le U_\alpha)\ge1-\alpha$；分布漂移会按 $L_C W_1$ 退化，需要在线重校准。

### (4) 延迟/事件/情感/材料耦合

- 块边界仍由事件自动机里程碑触发；每次触发重新采样扩散块。
- 可执行前缀 $h_k=\mathrm{clip}(H_k-\lceil(\hat L_t+L_{verify})/\Delta t\rceil-\lceil\kappa\sigma_\phi/\Delta t\rceil,h_{min},H_k)$；延迟越大或 critic 越不确定，开环提交越短、重规划越频繁。
- 情感 $p$ 调整 `speed_cap`、`margin_boost`、风险预算 $\tau(p)$ 与碰撞/力权重；焦虑提高间隙与保守性，兴奋提高速度上限但不越过物理限位。
- 材料先经 FTO 硬过滤（`fto=0` 永远不进入扩散条件与验证），再按仿真/ critic 期望成本、切换成本、能耗选材；若切换重配置的延迟超过 deadline，则保持上一材料。

### (5) 失败回流与域随机化

- 每轮训练后，把验证器拒绝的块、HOLD/cancel 时刻状态、以及 Isaac Sim 中生成的恢复块加入 $\mathcal{D}_{Sim}$，形成仿真内 DAgger/困难负样本挖掘。
- 域随机化采样 $\xi$ 覆盖摩擦、质量、延迟、相机、光照、物体几何等；目标函数用定义 6 的分布鲁棒损失，压缩 $W_1(P_\Xi^{aug},P_{real})$。

## 4. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 | 备注 |
|------|-----------|-----------|------|
| 条件扩散采样（$M$ 候选） | $O(N_{denoise}\cdot M\cdot P_\theta)$ | $O(MHd)$ | 可用 DDIM 减步 |
| critic 预筛 | $O(M\cdot P_\phi)$ | $O(M)$ | 每步可只对子集做 |
| Isaac Sim 批量验证 | $O(B H C_{phys})/G$ | $O(BH|s|)$ | $B=kR$，GPU 并行 |
| 事件自动机 | $O(1)$ 均摊 | $O(|Q|+|C|)$ | 确定性迁移 |
| 材料 FTO 筛选 | $O(|\mathcal{M}|)$ | $O(1)$ | 硬过滤不可行材料 |
| 保形校准 | $O(N_{cal}\log N_{cal})$ 离线 | $O(N_{cal})$ | 排序分位数 |
| 失败回流训练 | $O(N_{sim}P_\theta)$ 每 K 轮 | $O(|D_{Sim}|)$ | 离线摊销 |
| 在线总延迟 | $T_{diff}(M,N)+T_{crit}(M)+T_{sim}(k,R)$ | — | 需 < 控制周期；否则降级 |

## 5. 实验设计（完整版）

- **平台**：Isaac Sim / Isaac Lab 批量环境 + ROS 2 bridge；机器人可选 G1、双 7-DOF 臂、灵巧手、RGB-D、关节/力传感器；真实端做硬件在环验证。
- **任务**：接触丰富抓取放置、杂乱堆叠、铰接物体操作、可变形物体搬运、双手交接、跨指令泛化任务。
- **域随机化因子**：摩擦 $[0.3,1.0]$、质量 $\pm20\%$、物体位姿/几何、接触刚度、光照、相机位姿、动作延迟（LAN/WiFi/Congested/Skew）。
- **对照**：B1 无验证条件扩散；B2 扩散 + 解析 IK/碰撞过滤；B3 扩散 + 学习价值 best-of-$N$；B4 模型预测控制；B5 ISG-DP-EMBC 完整版；B6 无物理验证器；B7 无蒸馏 critic（全量仿真）；B8 无域随机化/失败回流；B9 无情感/材料条件化。
- **指标**：任务成功率、物理违例率、验证器拒绝率、保形覆盖率/假阴性、Sim2Real 差距、真实仿真调用数、延迟 p50/p95、样本效率、恢复成功率、未见指令/场景泛化率、情感一致性偏差、材料切换/能耗、reward hacking 率。
- **协议**：5 seeds；仿真 1000 episodes/组合，真机 50–100 episodes/组合；配对检验、95% CI、效应量；留一延迟/物理参数/任务；所有结果同时报告源时间对齐后的块边界与延迟指标。
- **消融**：A1 无水印/事件等待；A2 无 best-of-$M$；A3 无 critic 预筛；A4 无保形校准；A5 无域随机化；A6 无失败回流；A7 无情感条件；A8 无材料/FTO；A9 无可执行前缀裁剪。

## 6. 合成自检结果（代码实测）

运行：

```bash
cd /home/runner/work/xuen/xuen/workspace
PYTHONPATH=.pylibs python isgdp_embc.py
```

实测输出（确定性种子）：

```text
[0] 场景: start=(-1.2,0) goal=(1.20,0.00) obstacle_r=0.5 H=12 dt=0.1
[1] 生成专家演示数据并训练条件扩散策略 ... (4000 steps)
[2] SimCritic 离线成本预测 MAE = 2.2937
[3] 对比评估（每个设置 200 episodes）...
  affect=calm      | unguided feas=0.955 cost=0.654 clear=0.346 | guided feas=1.000 cost=0.440 sim_calls=8 | critic feas=1.000 cost=0.540 sim_calls=2
  affect=anxious   | unguided feas=0.920 cost=0.803 clear=0.409 | guided feas=1.000 cost=0.492 sim_calls=8 | critic feas=1.000 cost=0.594 sim_calls=2
  affect=excited   | unguided feas=0.945 cost=0.704 clear=0.309 | guided feas=1.000 cost=0.421 sim_calls=8 | critic feas=1.000 cost=0.522 sim_calls=2
  affect=fatigued  | unguided feas=0.935 cost=1.358 clear=0.380 | guided feas=1.000 cost=0.462 sim_calls=8 | critic feas=1.000 cost=0.561 sim_calls=2
[4] 分离障碍 OOD 分布偏移测试（obstacle radius=0.60）...
  OOD r=0.60 | unguided feas=0.880 cost=1.288 | guided feas=1.000 cost=0.451 | critic feas=0.995 cost=0.549 sim_calls=2
```

结果解读：

1. **物理验证显著提升可行性并降成本**：分布内无引导可行率 0.920–0.955，8 候选物理验证后全部达到 1.000；平均成本下降（如 fatigued 1.358 → 0.462，降幅约 66%；calm 0.654 → 0.440，降幅约 33%）。
2. **OOD 场景收益更大**：障碍半径从 0.50 增至 0.60 时，无引导可行率降至 0.880、成本 1.288；物理验证后 1.000、成本 0.451，说明外部物理锚定能补救扩散先验的分布漂移。
3. **蒸馏 critic 有效摊销**：SimCritic 离线 MAE=2.294（成本尺度受碰撞项影响很大，但排序可用）；top-2 预筛把真实仿真调用从 8 降到 2（-75%），分布内可行率仍为 1.000，OOD 可行率 0.995、成本 0.549，接近全量验证的 0.451/1.000，但算力节省 75%。
4. **情感条件生效**：焦虑条件平均最小间隙 0.409 > 兴奋 0.309，说明情感通过 `margin_boost/speed_cap` 进入了扩散条件与物理验证，而非仅作为奖励项。
5. **可复现性**：全流程仅依赖 numpy，随机种子固定，运行约 2 秒。

## 7. 验证方法、消融与结论

- **验证命令**：`PYTHONPATH=.pylibs python isgdp_embc.py`；应输出上述四组对比与 OOD 结果。
- **消融建议**：将 `n_candidates=1` 对比 `n_candidates=8`（物理验证收益）；用 `critic=None` 对比 critic top-2（算力节省与性能损失）；将 `affect` 固定为 calm 对比不同人像（条件化有效性）；加入 `magnetic_gripper` 到候选池验证 FTO 硬过滤（应永不被选）。
- **局限**：这是 2D 合成代理，不能替代 Isaac Sim 真实接触/摩擦/柔性体与真实机器人验证；SimCritic 在 OOD 的排序误差和保形交换性必须用真实留出场景重新校准。
- **本轮结论一句话**：把扩散策略定位为多模态块提议器、把 Isaac Sim 定位为并行物理反事实验证器、再用可校准 critic 摊销在线仿真调用，并通过事件自动机、延迟前缀裁剪与情感/材料条件统一调度，才能让扩散块策略同时具备多样性、物理可执行性与可验证的 Sim2Real 迁移性。

**本轮最大风险（一句话）**：Isaac Sim 与真实硬件的接触/摩擦/延迟系统性偏差会让物理验证器与蒸馏 critic 同时把「仿真可行、现实不可行」的扩散块判为安全，而扩散策略又会在该偏差上过拟合，导致 Sim2Real 安全保证在接触丰富任务上悄然失效。
