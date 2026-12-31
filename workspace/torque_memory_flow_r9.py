#!/usr/bin/env python3
"""Torque-Memory-Flow (TMF): 力矩空间流匹配 + 情景力矩记忆检索 + 置信度自适应阻抗
第 9 轮灵感循环产物（灵感词：力矩控制 / 记忆检索），承接第 8 轮 Depth-Flow-Vocab (DFV)。

核心模块：
1. TorqueDynamics          : 2-DOF 非线性关节动力学（含未建模负载/摩擦偏置）
2. FlowVelocityNet         : 轻量 numpy MLP 速度场网络（流匹配训练）
3. RectifiedFlowPolicy     : 力矩/运动学位形 Rectified Flow 策略（ODE 推理，支持热启动）
4. EpisodicTorqueMemory    : 情景力矩记忆库（surprise 门控写入 + 正/负记忆检索）
5. TorqueMemoryFlowController : 端到端 TMF 控制器（检索初始化流 + 自适应阻抗）
6. evaluate()              : 与 DFV(R8) / TMF 消融的仿真对照实验

运行：
    PYTHONPATH=../.pylibs python torque_memory_flow_r9.py --mode eval
"""

import argparse
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np

# ----------------------------------------------------------------------------
# 0. 全局超参数
# ----------------------------------------------------------------------------
DOF = 2
H = 10                      # 预测/执行力矩基元时间点数
T_HORIZON = 0.8             # 基元持续时间 (s)
DT_SIM = 0.01               # 物理仿真步长 (s)
TORQUE_LIMIT = np.array([30.0, 20.0])
TORQUE_SCALE = 1.0          # 流匹配归一化尺度（默认，训练时用数据 std 覆盖）
TORQUE_SLEW = 250.0         # 执行器力矩变化率上限 (N·m/s)
INERTIA = np.array([0.5, 0.3])
DAMPING = np.array([0.15, 0.12])
GRAVITY = np.array([1.5, 0.8])
Z_DIM = 7                   # [q0(2), qd0(2), target(2), load(1)]


# ----------------------------------------------------------------------------
# 1. 机器人动力学与解析专家
# ----------------------------------------------------------------------------
class TorqueDynamics:
    """独立关节 2-DOF 动力学: I qdd + b qd + c sin(q) = tau + bias + ext."""

    def __init__(self, inertia=INERTIA, damping=DAMPING, gravity=GRAVITY):
        self.I = np.asarray(inertia, dtype=float)
        self.b = np.asarray(damping, dtype=float)
        self.c = np.asarray(gravity, dtype=float)

    def accel(self, q, qd, tau, load=1.0, bias=None, ext=None):
        tau_eff = np.asarray(tau, dtype=float)
        if bias is not None:
            tau_eff = tau_eff + bias
        if ext is not None:
            tau_eff = tau_eff + ext
        return (tau_eff - self.b * qd - self.c * np.sin(q) * load) / self.I

    def step(self, q, qd, tau, dt, load=1.0, bias=None, ext=None):
        qdd = self.accel(q, qd, tau, load, bias, ext)
        qd_next = qd + qdd * dt
        q_next = q + qd_next * dt
        return q_next, qd_next


def _smooth_coeffs(q0, qd0, target, T):
    """cubic 轨迹满足 q(0)=q0, qd(0)=qd0, q(T)=target, qd(T)=0."""
    a0 = q0
    a1 = qd0
    a3 = 2.0 * (q0 - target + 0.5 * qd0 * T) / (T ** 3)
    a2 = -(qd0 + 3.0 * a3 * T * T) / (2.0 * T)
    return a0, a1, a2, a3


def expert_torque(z: np.ndarray, dyn: TorqueDynamics, H: int = H,
                  T: float = T_HORIZON) -> np.ndarray:
    """解析计算力矩专家 -> 力矩基元 (H, DOF)."""
    q0, qd0, target, load = z[0:2], z[2:4], z[4:6], z[6]
    ts = np.linspace(0.0, T, H)
    out = np.zeros((H, DOF))
    for j in range(DOF):
        a0, a1, a2, a3 = _smooth_coeffs(q0[j], qd0[j], target[j], T)
        q = a0 + a1 * ts + a2 * ts ** 2 + a3 * ts ** 3
        qd = a1 + 2 * a2 * ts + 3 * a3 * ts ** 2
        qdd = 2 * a2 + 6 * a3 * ts
        tau = dyn.I[j] * qdd + dyn.b[j] * qd + dyn.c[j] * np.sin(q) * load
        out[:, j] = np.clip(tau, -TORQUE_LIMIT[j], TORQUE_LIMIT[j])
    return out


def expert_joint_traj(z: np.ndarray, H: int = H, T: float = T_HORIZON):
    """专家关节轨迹 (H, DOF) 供运动学流基线使用."""
    q0, qd0, target = z[0:2], z[2:4], z[4:6]
    ts = np.linspace(0.0, T, H)
    out = np.zeros((H, DOF))
    for j in range(DOF):
        a0, a1, a2, a3 = _smooth_coeffs(q0[j], qd0[j], target[j], T)
        out[:, j] = a0 + a1 * ts + a2 * ts ** 2 + a3 * ts ** 3
    return out


def sample_context(rng, target=None, n=1):
    q0 = rng.normal(0.0, 0.10, size=(n, 2))
    qd0 = rng.normal(0.0, 0.08, size=(n, 2))
    if target is None:
        tgt = rng.uniform(-0.80, 0.80, size=(n, 2))
    else:
        tgt = np.tile(np.asarray(target, dtype=float), (n, 1))
        tgt = tgt + rng.normal(0.0, 0.03, size=(n, 2))
    load = rng.uniform(0.80, 1.20, size=(n, 1))
    return np.concatenate([q0, qd0, tgt, load], axis=1)


# ----------------------------------------------------------------------------
# 2. 轻量 numpy 速度场网络 (MLP + Adam)
# ----------------------------------------------------------------------------
class FlowVelocityNet:
    """2 隐层 MLP，SiLU 激活，手动反向传播。输入 [x; s; cond]."""

    def __init__(self, d_in: int, d_out: int, hidden: int = 96, seed: int = 0,
                 lr: float = 2e-3):
        rng = np.random.default_rng(seed)
        self.W1 = rng.normal(0, np.sqrt(2.0 / d_in), (d_in, hidden))
        self.b1 = np.zeros(hidden)
        self.W2 = rng.normal(0, np.sqrt(2.0 / hidden), (hidden, hidden))
        self.b2 = np.zeros(hidden)
        self.W3 = rng.normal(0, np.sqrt(2.0 / hidden), (hidden, d_out)) * 0.1
        self.b3 = np.zeros(d_out)
        self.lr = lr
        self.d_in = d_in
        self.d_out = d_out
        self._m = None
        self._v = None
        self._t = 0

    @staticmethod
    def _silu(x):
        sig = 1.0 / (1.0 + np.exp(-np.clip(x, -30, 30)))
        return x * sig, sig

    def forward(self, x, cache=False):
        h1, s1 = self._silu(x @ self.W1 + self.b1)
        h2, s2 = self._silu(h1 @ self.W2 + self.b2)
        y = h2 @ self.W3 + self.b3
        if cache:
            return y, (x, h1, s1, h2, s2)
        return y

    def backward_update(self, y_pred, y_true, cache):
        x, h1, s1, h2, s2 = cache
        B, D = y_true.shape
        dy = 2.0 * (y_pred - y_true) / (B * D)
        gW3 = h2.T @ dy
        gb3 = dy.sum(0)
        dh2 = dy @ self.W3.T
        dh2_pre = dh2 * (s2 + h2 * s2 * (1 - s2))
        gW2 = h1.T @ dh2_pre
        gb2 = dh2_pre.sum(0)
        dh1 = dh2_pre @ self.W2.T
        dh1_pre = dh1 * (s1 + h1 * s1 * (1 - s1))
        gW1 = x.T @ dh1_pre
        gb1 = dh1_pre.sum(0)
        grads = [gW1, gb1, gW2, gb2, gW3, gb3]
        params = [self.W1, self.b1, self.W2, self.b2, self.W3, self.b3]
        self._t += 1
        if self._m is None:
            self._m = [np.zeros_like(p) for p in params]
            self._v = [np.zeros_like(p) for p in params]
        b1, b2, eps = 0.9, 0.999, 1e-8
        for i, (p, g) in enumerate(zip(params, grads)):
            self._m[i] = b1 * self._m[i] + (1 - b1) * g
            self._v[i] = b2 * self._v[i] + (1 - b2) * (g * g)
            mhat = self._m[i] / (1 - b1 ** self._t)
            vhat = self._v[i] / (1 - b2 ** self._t)
            p -= self.lr * mhat / (np.sqrt(vhat) + eps)


# ----------------------------------------------------------------------------
# 3. Rectified Flow 策略
# ----------------------------------------------------------------------------
class RectifiedFlowPolicy:
    """在归一化空间学习条件速度场 v_theta(x_s, s, z)，x_s=(1-s)x_0+s x_1."""

    def __init__(self, dim_x: int, dim_z: int = Z_DIM, hidden: int = 96,
                 seed: int = 0, scale: float = TORQUE_SCALE):
        self.dim_x = dim_x
        self.dim_z = dim_z
        self.scale = scale
        self.net = FlowVelocityNet(dim_x + 1 + dim_z, dim_x, hidden=hidden,
                                   seed=seed, lr=2e-3)
        self.nfe = 0

    def train(self, x1_data: np.ndarray, z_data: np.ndarray, epochs: int = 600,
              batch: int = 512, seed: int = 1, verbose: bool = False):
        rng = np.random.default_rng(seed)
        N = x1_data.shape[0]
        norm_x1 = x1_data / self.scale
        for ep in range(epochs):
            idx = rng.integers(0, N, size=batch)
            x1 = norm_x1[idx]
            z = z_data[idx]
            x0 = rng.standard_normal((batch, self.dim_x))
            s = rng.uniform(0.0, 1.0, size=(batch, 1))
            xs = (1.0 - s) * x0 + s * x1
            target_v = x1 - x0
            inp = np.concatenate([xs, s, z], axis=1)
            pred_v, cache = self.net.forward(inp, cache=True)
            # 余弦学习率
            if ep % 100 == 0 and ep > 0:
                self.net.lr *= 0.7
            self.net.backward_update(pred_v, target_v, cache)
            if verbose and (ep + 1) % 200 == 0:
                mse = float(np.mean((pred_v - target_v) ** 2))
                print(f"  [flow] epoch {ep+1}/{epochs} loss={mse:.4f}")
        self.net.lr = 2e-3

    def _vel(self, x, s, z):
        # x: (B, dim_x), s: (B,1), z: (B, dim_z)
        inp = np.concatenate([x, s, z], axis=1)
        self.nfe += x.shape[0]
        return self.net.forward(inp)

    def sample(self, z: np.ndarray, steps: int = 10, method: str = "rk4",
               init: Optional[np.ndarray] = None, s0: float = 0.0,
               rng: Optional[np.random.Generator] = None) -> np.ndarray:
        """ODE 积分；init/s0 支持记忆热启动（从 s0 继续到 1）."""
        rng = rng or np.random.default_rng()
        z = np.atleast_2d(z)
        B = z.shape[0]
        if init is None:
            x = rng.standard_normal((B, self.dim_x))
        else:
            x = np.asarray(init, dtype=float) / self.scale
        if s0 >= 1.0:
            return x * self.scale
        ds = (1.0 - s0) / max(steps, 1)
        s = np.full((B, 1), s0)
        for i in range(steps):
            if method == "euler":
                x = x + ds * self._vel(x, s, z)
            else:  # rk4
                k1 = self._vel(x, s, z)
                k2 = self._vel(x + 0.5 * ds * k1, s + 0.5 * ds, z)
                k3 = self._vel(x + 0.5 * ds * k2, s + 0.5 * ds, z)
                k4 = self._vel(x + ds * k3, s + ds, z)
                x = x + (ds / 6.0) * (k1 + 2 * k2 + 2 * k3 + k4)
            s = s + ds
        return x * self.scale


# ----------------------------------------------------------------------------
# 4. 情景力矩记忆库
# ----------------------------------------------------------------------------
@dataclass
class MemoryEntry:
    key: np.ndarray
    tau: np.ndarray            # (H, DOF)
    success: bool
    caution: bool
    surprise: float
    weight: float = 1.0


class EpisodicTorqueMemory:
    """检索 + surprise 门控写入 + 正/负记忆分离."""

    def __init__(self, sigma_r: float = 0.5, capacity: int = 64,
                 surprise_thresh: float = 0.25, tau_scale: float = TORQUE_SCALE):
        self.sigma_r = sigma_r
        self.capacity = capacity
        self.surprise_thresh = surprise_thresh
        self.tau_scale = tau_scale
        self.entries: List[MemoryEntry] = []
        self.write_count = 0
        self.reject_count = 0

    def _sim(self, z, keys):
        d2 = np.sum((keys - z[None, :]) ** 2, axis=1)
        return np.exp(-d2 / (2.0 * self.sigma_r ** 2))

    def retrieve(self, z: np.ndarray, k: int = 3):
        """返回 (融合力矩先验, 检索置信度 rho, 负记忆警示 caution)."""
        if not self.entries:
            return None, 0.0, 0.0
        keys = np.stack([e.key for e in self.entries])
        sims = self._sim(z, keys)
        pos_idx = [i for i, e in enumerate(self.entries) if not e.caution]
        neg_idx = [i for i, e in enumerate(self.entries) if e.caution]
        rho, prior = 0.0, None
        if pos_idx:
            ps = sims[pos_idx]
            order = np.argsort(-ps)[:k]
            sel = [pos_idx[i] for i in order if ps[i] > 0.05]
            if sel:
                w = np.array([sims[i] * self.entries[i].weight for i in sel])
                w = w / (w.sum() + 1e-8)
                prior = sum(wi * self.entries[i].tau for wi, i in zip(w, sel))
                rho = float(np.max(sims[sel]))
        caution = 0.0
        if neg_idx:
            caution = float(np.max(sims[neg_idx]))
        return prior, rho, caution

    def write(self, z, tau, success, surprise, gated: bool = True,
              negative: bool = True):
        is_negative = (not success)
        if is_negative and not negative:
            return
        if gated and surprise < self.surprise_thresh and not is_negative:
            self.reject_count += 1
            return
        if is_negative and not gated:
            # 无门控消融：失败也当作正样本写入（会污染）
            e = MemoryEntry(key=z.copy(), tau=tau.copy(), success=False,
                            caution=False, surprise=surprise, weight=0.5)
        else:
            e = MemoryEntry(key=z.copy(), tau=tau.copy(), success=success,
                            caution=is_negative, surprise=surprise, weight=1.0)
        self.entries.append(e)
        self.write_count += 1
        if len(self.entries) > self.capacity:
            # 保留高 surprise 与正样本
            self.entries.sort(key=lambda x: (x.success, x.surprise), reverse=True)
            self.entries = self.entries[:self.capacity]


# ----------------------------------------------------------------------------
# 5. 控制器与仿真执行
# ----------------------------------------------------------------------------
@dataclass
class MethodConfig:
    name: str
    use_torque_flow: bool = True
    use_memory: bool = False
    surprise_gated: bool = True
    adaptive_impedance: bool = False
    negative_memory: bool = True
    fixed_sigma: float = 0.5
    sigma_min: float = 0.15
    sigma_max: float = 0.85
    ode_steps: int = 10
    warm_steps: int = 2


class TorqueMemoryFlowController:
    def __init__(self, dyn: TorqueDynamics, torque_policy: Optional[RectifiedFlowPolicy],
                 kin_policy: Optional[RectifiedFlowPolicy], cfg: MethodConfig,
                 seed: int = 0):
        self.dyn = dyn
        self.torque_policy = torque_policy
        self.kin_policy = kin_policy
        self.cfg = cfg
        self.rng = np.random.default_rng(seed)
        self.memory = EpisodicTorqueMemory() if cfg.use_memory else None
        self.last_meta: Dict = {}

    def _sigma(self, rho, caution):
        c = self.cfg
        if not c.adaptive_impedance:
            return c.fixed_sigma
        sigma = c.sigma_min + (c.sigma_max - c.sigma_min) * rho
        if caution > 0.3:
            sigma *= max(0.1, 1.0 - 0.8 * caution)
        return float(np.clip(sigma, c.sigma_min, c.sigma_max))

    def plan(self, z: np.ndarray):
        c = self.cfg
        if not c.use_torque_flow:
            # B1: DFV 风格运动学流 + PID 跟踪
            q_traj = self.kin_policy.sample(z, steps=c.ode_steps, method="rk4",
                                            rng=self.rng)[0].reshape(H, DOF)
            self.last_meta = {"steps": c.ode_steps, "nfe": c.ode_steps * 4,
                              "rho": 0.0, "caution": 0.0, "sigma": 0.0,
                              "warm": False, "q_traj": q_traj}
            return None, q_traj
        prior, rho, caution = (None, 0.0, 0.0)
        if self.memory is not None:
            prior, rho, caution = self.memory.retrieve(z)
        sigma = self._sigma(rho, caution)
        if prior is not None and rho > 0.15:
            s0 = 0.55 + 0.25 * rho
            steps = c.warm_steps
            # 噪声与检索先验在线性路径 s0 处融合
            prior_flat = prior.reshape(1, -1)
            noise = (self.rng.standard_normal(prior_flat.shape)
                     * self.torque_policy.scale)
            x_init = (1 - s0) * noise + s0 * prior_flat
            tau = self.torque_policy.sample(z, steps=steps, method="rk4",
                                            init=x_init, s0=s0, rng=self.rng)[0]
            tau = tau.reshape(H, DOF)
            warm = True
            nfe = steps * 4
        else:
            tau = self.torque_policy.sample(z, steps=c.ode_steps, method="rk4",
                                            rng=self.rng)[0].reshape(H, DOF)
            warm = False
            nfe = c.ode_steps * 4
        self.last_meta = {"steps": c.warm_steps if warm else c.ode_steps,
                          "nfe": nfe, "rho": float(rho), "caution": float(caution),
                          "sigma": sigma, "warm": warm, "prior": prior}
        return tau, None

    def execute(self, z: np.ndarray, tau_plan: Optional[np.ndarray],
                q_traj: Optional[np.ndarray], bias: np.ndarray,
                ext_fn=None, adapt_memory: bool = True):
        target = z[4:6]
        load = z[6]
        q = z[0:2].copy()
        qd = z[2:4].copy()
        n_sub = int(round(T_HORIZON / DT_SIM))
        tau_hist = np.zeros((n_sub, DOF))
        q_hist = np.zeros((n_sub + 1, DOF))
        q_hist[0] = q
        n_plan = tau_plan.shape[0] if tau_plan is not None else q_traj.shape[0]
        # 平滑参考轨迹（cubic, 无负载/偏置信息）用于反馈镇定
        ref_q = np.zeros((n_sub, DOF))
        ref_qd = np.zeros((n_sub, DOF))
        if tau_plan is not None:
            t_grid = np.arange(n_sub) * DT_SIM
            for j in range(DOF):
                a0, a1, a2, a3 = _smooth_coeffs(z[j], z[2 + j], target[j], T_HORIZON)
                ref_q[:, j] = a0 + a1 * t_grid + a2 * t_grid ** 2 + a3 * t_grid ** 3
                ref_qd[:, j] = a1 + 2 * a2 * t_grid + 3 * a3 * t_grid ** 2
        sigma = self.last_meta.get("sigma", 0.5)
        rho = self.last_meta.get("rho", 0.0)
        caution = self.last_meta.get("caution", 0.0)
        kp, kd = 45.0, 8.0
        if self.cfg.adaptive_impedance:
            # 低置信 -> 高刚度保守位置控制；高置信/正记忆 -> 柔顺力矩前馈
            kp = 120.0 - (120.0 - 45.0) * rho
            if caution > 0.3:
                kp = kp + caution * (140.0 - kp)
            kp = float(np.clip(kp, 30.0, 140.0))
            kd = 8.0 + 0.12 * (kp - 45.0)
        nfe = self.last_meta.get("nfe", 0)
        for k in range(n_sub):
            frac = k / max(n_sub - 1, 1)
            idx_f = frac * (n_plan - 1)
            i0 = int(np.floor(idx_f))
            i1 = min(i0 + 1, n_plan - 1)
            a = idx_f - i0
            if tau_plan is not None:
                tau_ff = (1 - a) * tau_plan[i0] + a * tau_plan[i1]
                u_pid = kp * (ref_q[k] - q) + kd * (ref_qd[k] - qd)
                tau = (1 - sigma) * u_pid + sigma * tau_ff
            else:
                q_des = (1 - a) * q_traj[i0] + a * q_traj[i1]
                tau = kp * (q_des - q) - kd * qd
            tau = np.clip(tau, -TORQUE_LIMIT, TORQUE_LIMIT)
            tau_hist[k] = tau
            ext = ext_fn(k * DT_SIM) if ext_fn is not None else None
            qd = qd + self.dyn.accel(q, qd, tau, load, bias, ext) * DT_SIM
            q = q + qd * DT_SIM
            q_hist[k + 1] = q
        final_err = float(np.linalg.norm(q - target))
        success = bool(np.isfinite(final_err) and final_err < 0.12)
        frac_sat = float(np.mean(np.abs(tau_hist) >= 0.999 * TORQUE_LIMIT))
        if frac_sat > 0.10:
            success = False
        # 力矩平滑度：二阶差分均值
        dd = np.abs(np.diff(tau_hist, n=2, axis=0)) if n_sub > 2 else np.zeros((1, 2))
        jerk = float(np.mean(dd))
        return {"q_hist": q_hist, "tau_hist": tau_hist, "final_err": final_err,
                "success": success, "jerk": jerk, "frac_sat": frac_sat,
                "nfe": nfe}

    def learn_from_episode(self, z, result, cfg: MethodConfig):
        if self.memory is None:
            return
        tau_hist = result["tau_hist"]
        # 将执行力矩重采样到 H 点，作为"已校正力矩记忆"
        idx = np.linspace(0, tau_hist.shape[0] - 1, H).astype(int)
        tau_realized = tau_hist[idx]
        prior = self.last_meta.get("prior", None)
        tau_plan = self.last_meta.get("tau_plan", None)
        if prior is not None:
            ref = np.asarray(prior).reshape(H, DOF)
        elif tau_plan is not None:
            ref = np.asarray(tau_plan).reshape(H, DOF)
        else:
            ref = tau_realized
        tau_scale = self.torque_policy.scale if self.torque_policy is not None else TORQUE_SCALE
        surprise = float(np.linalg.norm(tau_realized - ref) /
                         (np.linalg.norm(ref) + tau_scale))
        gated = cfg.surprise_gated
        negative = cfg.negative_memory
        if cfg.use_memory:
            self.memory.write(z, tau_realized, result["success"], surprise,
                              gated=gated, negative=negative)


# ----------------------------------------------------------------------------
# 6. 训练与评测
# ----------------------------------------------------------------------------
def build_models(seed: int = 0, train_epochs: int = 600):
    dyn = TorqueDynamics()
    rng = np.random.default_rng(seed)
    z_train = sample_context(rng, n=260)
    tau_data = np.stack([expert_torque(z, dyn) for z in z_train])      # (N,H,2)
    q_data = np.stack([expert_joint_traj(z) for z in z_train])         # (N,H,2)
    print(f"[data] train contexts={len(z_train)}, tau dim={tau_data[0].size}")
    t0 = time.time()
    tau_flat = tau_data.reshape(len(z_train), -1)
    q_flat = q_data.reshape(len(z_train), -1)
    tau_scale = float(np.std(tau_flat)) + 1e-6
    q_scale = float(np.std(q_flat)) + 1e-6
    print(f"[norm] tau_scale={tau_scale:.3f}, q_scale={q_scale:.3f}")
    torque_policy = RectifiedFlowPolicy(H * DOF, seed=seed + 1, scale=tau_scale)
    torque_policy.train(tau_flat, z_train,
                        epochs=train_epochs, seed=seed + 11)
    kin_policy = RectifiedFlowPolicy(H * DOF, seed=seed + 2, scale=q_scale)
    kin_policy.train(q_flat, z_train,
                     epochs=train_epochs, seed=seed + 22)
    print(f"[train] done in {time.time()-t0:.1f}s")
    return dyn, torque_policy, kin_policy


def method_suite() -> List[MethodConfig]:
    return [
        MethodConfig("DFV(R8) kin-flow+PID", use_torque_flow=False,
                     use_memory=False, adaptive_impedance=False,
                     fixed_sigma=0.3),
        MethodConfig("TMF w/o Memory", use_torque_flow=True,
                     use_memory=False, adaptive_impedance=False,
                     fixed_sigma=0.5),
        MethodConfig("TMF w/o SurpriseGate", use_torque_flow=True,
                     use_memory=True, surprise_gated=False,
                     adaptive_impedance=False, fixed_sigma=0.5),
        MethodConfig("TMF w/o AdaptiveImp", use_torque_flow=True,
                     use_memory=True, surprise_gated=True,
                     adaptive_impedance=False, fixed_sigma=0.5),
        MethodConfig("TMF Full", use_torque_flow=True,
                     use_memory=True, surprise_gated=True,
                     adaptive_impedance=True, fixed_sigma=0.5),
    ]


def evaluate(dyn, torque_policy, kin_policy, n_episodes: int = 14,
             verbose: bool = True):
    # 5 个 held-out 任务（目标在训练分布之外）+ 未建模动力学偏置
    tasks = [
        {"target": np.array([0.95, 0.60]), "bias": np.array([2.0, -1.0])},
        {"target": np.array([0.85, -0.75]), "bias": np.array([-1.5, 1.5])},
        {"target": np.array([-0.90, 0.80]), "bias": np.array([5.5, 1.5])},
        {"target": np.array([-0.80, -0.85]), "bias": np.array([1.2, -6.0])},
        {"target": np.array([0.70, 0.90]), "bias": np.array([3.0, 3.0])},
    ]
    results = {}
    for cfg in method_suite():
        all_success, all_err, all_jerk, all_nfe = [], [], [], []
        mem_hits, writes = [], []
        task_sr = []
        t_start = time.time()
        for ti, task in enumerate(tasks):
            ctrl = TorqueMemoryFlowController(
                dyn, torque_policy, kin_policy, cfg, seed=100 + ti)
            rng = np.random.default_rng(1000 + ti)
            succ_task = []
            for ep in range(n_episodes):
                z = sample_context(rng, target=task["target"], n=1)[0]
                # 每回合轻微时变外扰（均为未建模动力学）
                pulse_dir = rng.normal(0, 1, size=DOF)
                pulse_t = rng.uniform(0.1, 0.6)
                amp = 0.6

                def ext_fn(t, pd=pulse_dir, pt=pulse_t, a=amp):
                    return a * pd * np.exp(-((t - pt) / 0.08) ** 2)

                tau_plan, q_traj = ctrl.plan(z)
                ctrl.last_meta["tau_plan"] = tau_plan
                res = ctrl.execute(z, tau_plan, q_traj, task["bias"],
                                   ext_fn=ext_fn)
                ctrl.learn_from_episode(z, res, cfg)
                all_success.append(res["success"])
                all_err.append(res["final_err"])
                dd = np.abs(np.diff(res["tau_hist"], n=2, axis=0))
                t_center = (np.arange(len(dd)) + 1) * DT_SIM
                nominal_mask = np.abs(t_center - pulse_t) > 0.15
                all_jerk.append(float(np.mean(dd[nominal_mask])) if nominal_mask.any()
                                else res["jerk"])
                all_nfe.append(res["nfe"])
                if cfg.use_memory:
                    mem_hits.append(ctrl.last_meta.get("rho", 0.0))
                succ_task.append(res["success"])
            task_sr.append(float(np.mean(succ_task)))
            if cfg.use_memory:
                writes.append(ctrl.memory.write_count)
        results[cfg.name] = {
            "success": float(np.mean(all_success)),
            "err": float(np.mean(all_err)),
            "jerk": float(np.mean(all_jerk)),
            "nfe": float(np.mean(all_nfe)),
            "mem_hit": float(np.mean(mem_hits)) if mem_hits else 0.0,
            "writes": float(np.mean(writes)) if writes else 0.0,
            "task_sr": task_sr,
            "wall": time.time() - t_start,
        }
        if verbose:
            r = results[cfg.name]
            print(f"{cfg.name:24s} | succ={r['success']:.2f} "
                  f"err={r['err']:.3f} jerk={r['jerk']:.2f} "
                  f"NFE={r['nfe']:.0f} mem_hit={r['mem_hit']:.2f} "
                  f"writes={r['writes']:.1f} wall={r['wall']:.1f}s")
    return results


def demo_retrieval_effect(dyn, torque_policy):
    """展示单任务上记忆检索随回合的误差下降与 NFE 降低."""
    cfg = MethodConfig("TMF Full", use_torque_flow=True, use_memory=True,
                       surprise_gated=True, adaptive_impedance=True)
    ctrl = TorqueMemoryFlowController(dyn, torque_policy, None, cfg, seed=7)
    task = {"target": np.array([-0.90, 0.80]), "bias": np.array([5.5, 1.5])}
    rng = np.random.default_rng(77 + 2)
    errs, nfes = [], []
    for ep in range(10):
        z = sample_context(rng, target=task["target"], n=1)[0]
        tau_plan, q_traj = ctrl.plan(z)
        ctrl.last_meta["tau_plan"] = tau_plan
        res = ctrl.execute(z, tau_plan, q_traj, task["bias"])
        ctrl.learn_from_episode(z, res, cfg)
        errs.append(res["final_err"])
        nfes.append(res["nfe"])
    return errs, nfes


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", default="eval", choices=["eval", "demo"])
    parser.add_argument("--epochs", type=int, default=600)
    parser.add_argument("--episodes", type=int, default=14)
    args = parser.parse_args()
    dyn, torque_policy, kin_policy = build_models(train_epochs=args.epochs)
    if args.mode in ("eval", "demo"):
        print("\n=== 对照实验 (5 held-out tasks x %d episodes) ===" % args.episodes)
        results = evaluate(dyn, torque_policy, kin_policy,
                           n_episodes=args.episodes)
        print("\nPer-task success:")
        for name, r in results.items():
            print(f"  {name:24s}: " +
                  " ".join(f"{v:.2f}" for v in r["task_sr"]))
    if args.mode == "demo":
        errs, nfes = demo_retrieval_effect(dyn, torque_policy)
        print("\n=== 单任务记忆检索曲线 ===")
        print("final_err:", " ".join(f"{e:.3f}" for e in errs))
        print("NFE      :", " ".join(str(n) for n in nfes))


if __name__ == "__main__":
    main()
