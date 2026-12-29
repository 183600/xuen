#!/usr/bin/env python3
"""DRTC-EMBC demo: 深度残差动力学 + 鲁棒神经 CBF + 块兼容预测 + 实时 anytime 调度.

自包含，仅依赖 numpy（工作区 .pylibs 提供）。
运行: PYTHONPATH=/home/runner/work/xuen/xuen/workspace/.pylibs python drtc_embc.py
"""
from __future__ import annotations
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import numpy as np


# ==================== 0. 极简 MLP（numpy，Adam） ====================
class MLP:
    def __init__(self, n_in: int, n_hidden: int, n_out: int, seed: int = 0):
        rng = np.random.default_rng(seed)
        self.W1 = rng.normal(0, np.sqrt(2.0 / n_in), (n_in, n_hidden))
        self.b1 = np.zeros(n_hidden)
        self.W2 = rng.normal(0, np.sqrt(2.0 / n_hidden), (n_hidden, n_out))
        self.b2 = np.zeros(n_out)
        self.params = ["W1", "b1", "W2", "b2"]
        self._m = {k: np.zeros_like(getattr(self, k)) for k in self.params}
        self._v = {k: np.zeros_like(getattr(self, k)) for k in self.params}
        self._t = 0

    def forward(self, X: np.ndarray) -> Tuple[np.ndarray, tuple]:
        A1 = np.tanh(X @ self.W1 + self.b1)
        Y = A1 @ self.W2 + self.b2
        return Y, (X, A1)

    def backward(self, dY: np.ndarray, cache: tuple) -> Dict[str, np.ndarray]:
        X, A1 = cache
        grads = {}
        grads["W2"] = A1.T @ dY
        grads["b2"] = dY.sum(0)
        dA1 = dY @ self.W2.T
        dZ1 = dA1 * (1.0 - A1 ** 2)
        grads["W1"] = X.T @ dZ1
        grads["b1"] = dZ1.sum(0)
        return grads

    def adam(self, grads: Dict[str, np.ndarray], lr: float = 1e-2) -> None:
        self._t += 1
        b1, b2, eps = 0.9, 0.999, 1e-8
        for k in self.params:
            g = grads[k]
            self._m[k] = b1 * self._m[k] + (1 - b1) * g
            self._v[k] = b2 * self._v[k] + (1 - b2) * (g ** 2)
            mhat = self._m[k] / (1 - b1 ** self._t)
            vhat = self._v[k] / (1 - b2 ** self._t)
            setattr(self, k, getattr(self, k) - lr * mhat / (np.sqrt(vhat) + eps))

    def n_params(self) -> int:
        return sum(getattr(self, k).size for k in self.params)


def train_regressor(model: MLP, X: np.ndarray, Y: np.ndarray,
                    epochs: int = 800, lr: float = 1e-2) -> float:
    n = len(X)
    for ep in range(epochs):
        pred, cache = model.forward(X)
        err = pred - Y
        loss = float(np.mean(err ** 2))
        grads = model.backward(2.0 * err / (n * Y.shape[1]), cache)
        model.adam(grads, lr=lr * (0.5 if ep > epochs // 2 else 1.0))
    return loss


def train_classifier(model: MLP, X: np.ndarray, Y: np.ndarray,
                     epochs: int = 800, lr: float = 2e-2) -> None:
    n = len(X)
    for ep in range(epochs):
        logits, cache = model.forward(X)
        p = 1.0 / (1.0 + np.exp(-np.clip(logits, -20, 20)))
        dlogits = (p - Y.reshape(-1, 1)) / n
        grads = model.backward(dlogits, cache)
        model.adam(grads, lr=lr * (0.5 if ep > epochs // 2 else 1.0))


# ==================== 1. 深度残差动力学（集成 + 不确定性） ====================
class ResidualDynamicsEnsemble:
    """学习 f_true(s,a) = f_nom(s,a) + Δf_θ(s,a)，用集成方差估计模型误差上界。"""

    def __init__(self, n_models: int = 5, seed: int = 0):
        self.models = [MLP(3, 24, 1, seed=seed + i) for i in range(n_models)]
        self.eps_bound = 0.0

    @staticmethod
    def true_residual(S: np.ndarray, A: np.ndarray) -> np.ndarray:
        v = S[:, 1]
        return (-0.40 * v - 0.15 * v * np.abs(v) + 0.60 * np.sin(2.0 * S[:, 0]))[:, None]

    def train(self, X: np.ndarray, Y: np.ndarray) -> None:
        for m in self.models:
            train_regressor(m, X, Y, epochs=600, lr=1.5e-2)

    def predict(self, X: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        preds = np.stack([m.forward(X)[0] for m in self.models], axis=0)
        return preds.mean(0), preds.std(0)

    def calibrate(self, X_val: np.ndarray, Y_val: np.ndarray) -> float:
        mean, std = self.predict(X_val)
        err = np.abs(mean - Y_val).reshape(-1)
        self.eps_bound = float(np.quantile(err + 0.5 * std.reshape(-1), 0.98))
        return self.eps_bound


# ==================== 2. 鲁棒神经 CBF 安全滤波器（实时 QP 解析解） ====================
class RobustCBFFilter:
    """离散时间二阶 CBF：x∈[x_min,x_max]，v 由加速度积分；按模型误差 ε 收紧约束。

    一步屏障: h(x_{t+1}) >= (1-γ) h(x_t)。解析得到加速度的 [a_lo, a_hi]。
    若约束不可行，退回制动 fallback（标记 infeasible）。
    """

    def __init__(self, x_min=-1.0, x_max=0.6, gamma=0.05, a_max=3.0):
        self.x_min, self.x_max = x_min, x_max
        self.gamma = gamma
        self.a_max = a_max

    def bounds(self, x: float, v: float, dt: float,
               f_hat: float, eps: float) -> Tuple[float, float]:
        # 上屏障 x_max: a <= γ(x_max-x)/dt² - v/dt - f_hat - eps
        a_hi = self.gamma * (self.x_max - x) / dt ** 2 - v / dt - f_hat - eps
        # 下屏障 x_min: a >= -γ(x-x_min)/dt² - v/dt - f_hat + eps
        a_lo = -self.gamma * (x - self.x_min) / dt ** 2 - v / dt - f_hat + eps
        return max(-self.a_max, a_lo), min(self.a_max, a_hi)

    def filter(self, a_nom: float, x: float, v: float, dt: float,
               f_hat: float, eps: float) -> Tuple[float, bool]:
        a_lo, a_hi = self.bounds(x, v, dt, f_hat, eps)
        if a_lo > a_hi:
            # 不可行：尽力制动并交回 fallback
            return float(np.clip(-2.0 * v, -self.a_max, self.a_max)), False
        a = float(np.clip(a_nom, a_lo, a_hi))
        return a, True


def simulate_tracking(use_filter: bool, use_learned: bool, latency: int,
                      ens: ResidualDynamicsEnsemble, seed: int = 0,
                      T: int = 600, dt: float = 0.02,
                      delay_aware: bool = False) -> Dict[str, float]:
    """PD 跟踪正弦目标；latency=动作延迟步数；统计安全违反与跟踪误差。

    delay_aware=True 时，用学习残差模型把状态前推 latency 步（施加在途动作）
    再在预测态上做鲁棒 CBF，从而补偿执行延迟。
    """
    filt = RobustCBFFilter()
    x, v = 0.0, 0.0
    a_hist = [0.0] * (latency + 1)
    violations, infeasible = 0, 0
    track_err = []
    for t in range(T):
        target = 0.90 * np.sin(2 * np.pi * 0.25 * t * dt)
        a_nom = 10.0 * (target - x) - 4.0 * v
        if use_filter:
            if use_learned:
                if delay_aware and latency > 0:
                    xp, vp = x, v
                    for ap in a_hist[-latency:]:
                        fh_arr, _ = ens.predict(np.array([[xp, vp, ap]]))
                        fh = float(fh_arr[0, 0])
                        vp = vp + dt * (ap + fh)
                        xp = xp + dt * vp
                    xq, vq = xp, vp
                    fh_arr, _ = ens.predict(np.array([[xq, vq, a_nom]]))
                    f_hat = float(fh_arr[0, 0])
                    eps = ens.eps_bound * (latency + 1)
                    a_safe, ok = filt.filter(a_nom, xq, vq, dt, f_hat, eps)
                else:
                    f_hat_arr, _ = ens.predict(np.array([[x, v, a_nom]]))
                    f_hat = float(f_hat_arr[0, 0])
                    a_safe, ok = filt.filter(a_nom, x, v, dt, f_hat, ens.eps_bound)
            else:
                a_safe, ok = filt.filter(a_nom, x, v, dt, 0.0, 0.0)
            if not ok:
                infeasible += 1
            a_apply = a_safe
        else:
            a_apply = float(np.clip(a_nom, -3.0, 3.0))
        if latency > 0:
            a_hist.append(a_apply)
            a_actual = a_hist[-1 - latency]
        else:
            a_actual = a_apply
        f_true = float(ResidualDynamicsEnsemble.true_residual(
            np.array([[x, v]]), np.array([[a_actual]]))[0, 0])
        v = v + dt * (a_actual + f_true)
        x = x + dt * v
        if x < filt.x_min - 1e-6 or x > filt.x_max + 1e-6:
            violations += 1
        track_err.append(abs(target - x))
    return {
        "violations": violations,
        "infeasible": infeasible,
        "track_rmse": float(np.sqrt(np.mean(np.square(track_err)))),
    }


# ==================== 3. 块兼容预测网络 + 选材 ====================
@dataclass
class Material:
    name: str
    energy: float
    risk: float
    switch_cost: float
    fto: bool = True


class ChunkCompatibilityNet:
    """κ_ψ(s, c, m) -> 预测下一块验证通过的兼容概率。"""

    def __init__(self, seed: int = 0):
        self.net = MLP(6, 16, 1, seed=seed)
        self.acc = 0.0

    @staticmethod
    def features(state_quality: float, material: Material,
                 residual_unc: float, latency_margin: float) -> np.ndarray:
        return np.array([state_quality, material.energy, material.risk,
                         material.switch_cost, residual_unc, latency_margin])

    @staticmethod
    def true_score(F: np.ndarray) -> np.ndarray:
        q, en, rk, sw, unc, mg = F.T
        return (1.2 * q - 0.3 * en - 0.5 * rk - 0.3 * sw - 1.0 * unc + 1.0 * mg
                + 10.0 * (en - 0.4) * (q - 0.6) - 0.15)

    @staticmethod
    def label_fn(F: np.ndarray, rng: np.random.Generator) -> np.ndarray:
        return (ChunkCompatibilityNet.true_score(F)
                + rng.normal(0, 0.15, len(F)) > 0).astype(float)

    def train(self, X: np.ndarray, Y: np.ndarray) -> None:
        train_classifier(self.net, X, Y, epochs=900)
        p = (self.net.forward(X)[0].reshape(-1) > 0).astype(float)
        self.acc = float(np.mean(p == Y))

    def prob(self, x: np.ndarray) -> float:
        logit = float(self.net.forward(x.reshape(1, -1))[0][0, 0])
        return float(1.0 / (1.0 + np.exp(-np.clip(logit, -20, 20))))


def material_selection_experiment(seed: int = 0) -> Dict[str, float]:
    rng = np.random.default_rng(seed)
    mats = [
        Material("soft_gripper", 0.4, 0.2, 0.0),
        Material("hard_gripper", 0.6, 0.4, 0.5),
        Material("magnetic_gripper", 0.3, 0.3, 0.4, fto=False),
        Material("low_impedance", 0.3, 0.2, 0.3),
        Material("high_impedance", 0.5, 0.3, 0.2),
    ]
    n = 2000
    qualities = rng.uniform(0.2, 1.0, n)
    mat_idx = rng.integers(0, len(mats), n)
    F = np.stack([
        qualities,
        np.array([mats[i].energy for i in mat_idx]),
        np.array([mats[i].risk for i in mat_idx]),
        np.array([mats[i].switch_cost for i in mat_idx]),
        rng.uniform(0.0, 0.5, n),
        rng.uniform(0.2, 1.0, n),
    ], axis=1)
    Y = ChunkCompatibilityNet.label_fn(F, rng)
    split = int(0.8 * n)
    net = ChunkCompatibilityNet(seed=seed)
    net.train(F[:split], Y[:split])
    test_acc = float(np.mean((net.net.forward(F[split:])[0].reshape(-1) > 0) == Y[split:]))

    def choose(mode: str, q: float, unc: float, margin: float) -> str:
        pool = [m for m in mats if m.fto]
        best, best_cost = None, float("inf")
        for m in pool:
            cost = m.energy + 2.0 * m.risk + 0.5 * m.switch_cost
            if mode == "kappa":
                feat = ChunkCompatibilityNet.features(q, m, unc, margin)
                cost += 10.0 * (1.0 - net.prob(feat))
            if cost < best_cost:
                best, best_cost = m, cost
        return best.name

    chosen_base = np.array([choose("base", q, u, mg) for q, u, mg in
                            zip(qualities[split:], F[split:, 4], F[split:, 5])])
    chosen_k = np.array([choose("kappa", q, u, mg) for q, u, mg in
                         zip(qualities[split:], F[split:, 4], F[split:, 5])])
    name_to_m = {m.name: m for m in mats}

    def compat(names: np.ndarray) -> float:
        Fm = np.stack([
            qualities[split:],
            np.array([name_to_m[n].energy for n in names]),
            np.array([name_to_m[n].risk for n in names]),
            np.array([name_to_m[n].switch_cost for n in names]),
            F[split:, 4], F[split:, 5],
        ], axis=1)
        # 用无噪声的真实兼容评分评估选材的期望兼容率
        return float(np.mean(ChunkCompatibilityNet.true_score(Fm) > 0))

    return {
        "compat_net_test_acc": round(test_acc, 3),
        "compat_rate_base": round(compat(chosen_base), 3),
        "compat_rate_kappa": round(compat(chosen_k), 3),
        "switched_low": int(np.sum(chosen_k == "low_impedance")),
        "chose_fto": float(all(name_to_m[n].fto for n in chosen_k)),
    }


# ==================== 4. anytime 调度 + 截止期回退 ====================
@dataclass
class LatencyProfile:
    mean_ms: float = 2.0
    jitter_ms: float = 3.0
    spike_prob: float = 0.08
    spike_ms: float = 18.0


def simulate_deadline(budget_ms: float, profile: LatencyProfile,
                      n: int = 4000, seed: int = 0) -> Dict[str, float]:
    rng = np.random.default_rng(seed)
    base = rng.lognormal(np.log(max(profile.mean_ms, 1e-3)), 0.45, n)
    spikes = rng.random(n) < profile.spike_prob
    lat = base + spikes * profile.spike_ms
    lat = np.ceil(lat)  # 保守上取整
    miss = lat > budget_ms
    # 截止期未命中：若回退到上一已认证动作，仍满足安全；否则动作陈旧
    return {
        "p50_ms": float(np.median(lat)),
        "p99_ms": float(np.quantile(lat, 0.99)),
        "deadline_miss_rate": float(miss.mean()),
        "fallback_rate": float(miss.mean()),
    }


# ==================== 5. 教师-学生实时蒸馏 ====================
def distill_experiment(seed: int = 0) -> Dict[str, float]:
    rng = np.random.default_rng(seed)
    X = rng.uniform(-1, 1, (2000, 4))
    teacher = MLP(4, 64, 2, seed=seed)
    # 合成教师策略：非线性 + 高频分量，迫使大网络
    trueW = rng.normal(0, 1.5, (4, 2))
    Yt = np.tanh(X @ trueW) + 0.4 * np.sin(3 * X[:, :1]) @ np.array([[1.0, -1.0]]) \
        + 0.3 * np.cos(5 * X[:, 1:2]) @ np.array([[-1.0, 1.0]])
    train_regressor(teacher, X, Yt, epochs=800, lr=1e-2)
    teacher_pred = teacher.forward(X)[0]
    student = MLP(4, 8, 2, seed=seed + 10)
    train_regressor(student, X, teacher_pred, epochs=900, lr=1.5e-2)
    stud_pred = student.forward(X)[0]
    mse = float(np.mean((stud_pred - teacher_pred) ** 2))
    # 轻量延迟基准（同进程重复前向）
    t0 = time.perf_counter()
    for _ in range(200):
        teacher.forward(X[:256])
    t_teacher = (time.perf_counter() - t0) / 200 * 1000
    t0 = time.perf_counter()
    for _ in range(200):
        student.forward(X[:256])
    t_student = (time.perf_counter() - t0) / 200 * 1000
    return {
        "teacher_params": teacher.n_params(),
        "student_params": student.n_params(),
        "distill_mse": round(mse, 4),
        "teacher_ms": round(t_teacher, 4),
        "student_ms": round(t_student, 4),
        "speedup": round(t_teacher / max(t_student, 1e-9), 2),
    }


# ==================== 6. 主实验 ====================
def main() -> None:
    print("=" * 78)
    print("DRTC-EMBC 演示：深度残差动力学 + 鲁棒神经 CBF + 块兼容 + 实时调度")
    print("=" * 78)

    # --- 6.1 残差动力学学习 ---
    rng = np.random.default_rng(7)
    N = 600
    S = rng.uniform([-1.0, -1.5], [1.0, 1.5], (N, 2))
    A = rng.uniform(-3.0, 3.0, (N, 1))
    X = np.concatenate([S, A], axis=1)
    Y = ResidualDynamicsEnsemble.true_residual(S, A)
    split = int(0.8 * N)
    ens = ResidualDynamicsEnsemble(n_models=5, seed=1)
    ens.train(X[:split], Y[:split])
    eps = ens.calibrate(X[split:], Y[split:])
    mean_val, std_val = ens.predict(X[split:])
    rmse = float(np.sqrt(np.mean((mean_val - Y[split:]) ** 2)))
    print(f"[残差动力学] 集成=5, val_RMSE={rmse:.4f}, 校准误差上界 ε={eps:.4f}")

    # --- 6.2 鲁棒 CBF 与延迟 ---
    print("[安全滤波] PD 跟踪 + 障碍边界 x∈[-1,0.6]，dt=0.02s")
    rows = [
        ("无滤波", False, False, 0, False),
        ("名义CBF(无学习)", True, False, 0, False),
        ("学习残差+CBF", True, True, 0, False),
        ("学习残差+CBF+2步延迟(朴素)", True, True, 2, False),
        ("延迟感知鲁棒CBF(2步)", True, True, 2, True),
    ]
    for name, use_f, use_l, lat, aware in rows:
        res = simulate_tracking(use_f, use_l, lat, ens, seed=3, delay_aware=aware)
        print(f"  {name:<28s} violations={res['violations']:<4d} "
              f"infeasible={res['infeasible']:<4d} track_rmse={res['track_rmse']:.3f}")

    # --- 6.3 块兼容网络与选材 ---
    mat_res = material_selection_experiment(seed=5)
    print(f"[块兼容+选材] 兼容网test_acc={mat_res['compat_net_test_acc']}, "
          f"基础选材兼容率={mat_res['compat_rate_base']}, "
          f"κ感知选材兼容率={mat_res['compat_rate_kappa']}, "
          f"κ切换低阻抗次数={mat_res['switched_low']}, "
          f"全FTO={mat_res['chose_fto']}")

    # --- 6.4 实时调度 ---
    prof = LatencyProfile(mean_ms=2.0, jitter_ms=3.0, spike_prob=0.08, spike_ms=18.0)
    for budget in (5.0, 10.0):
        r = simulate_deadline(budget, prof, seed=9)
        print(f"[实时调度] 预算={budget:.0f}ms p50={r['p50_ms']:.1f}ms "
              f"p99={r['p99_ms']:.1f}ms miss_rate={r['deadline_miss_rate']:.3f} "
              f"(回退率={r['fallback_rate']:.3f})")

    # --- 6.5 蒸馏 ---
    d = distill_experiment(seed=11)
    print(f"[实时蒸馏] 教师参数={d['teacher_params']} 学生参数={d['student_params']} "
          f"MSE={d['distill_mse']} 教师={d['teacher_ms']:.3f}ms "
          f"学生={d['student_ms']:.3f}ms 加速={d['speedup']}x")
    print("=" * 78)


if __name__ == "__main__":
    main()
