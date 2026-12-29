"""TMPC-EMBC 核心原型：迁移学习 + 延迟补偿/管状鲁棒 MPC + 分块承诺。

运行: python tmpc_embc.py
仅依赖 numpy，自检结果用于本轮产物区。
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import numpy as np


# ==================== 1. 域可迁移残差动力学 ====================

FEATURES = ("v", "tanh_v", "sin_p", "a", "bias")


def residual_features(x: np.ndarray, a: float) -> np.ndarray:
    p, v = x
    return np.array([v, np.tanh(v), np.sin(p), a, 1.0])


def nominal_step(x: np.ndarray, a: float, dt: float = 0.1) -> np.ndarray:
    p, v = x
    return np.array([p + dt * v, v + dt * a])


def residual_step(x: np.ndarray, a: float, theta: np.ndarray,
                  dt: float = 0.1) -> float:
    r = residual_features(x, a) @ theta
    return float(dt * r)


@dataclass
class DomainParams:
    name: str
    theta: np.ndarray  # residual_features 的线性系数
    noise: float = 0.01


def make_domains() -> Dict[str, DomainParams]:
    # 特征: [v, tanh(v), sin(p), a, bias]
    return {
        "nominal": DomainParams("nominal", np.array([-0.30, -0.10, 0.00, 0.00, 0.00])),
        "heavy":   DomainParams("heavy",   np.array([-0.55, -0.20, 0.05, -0.05, -0.08])),
        "slippery": DomainParams("slippery", np.array([-0.15, -0.05, -0.04, 0.0, 0.06])),
        # 目标域：与源域参数有偏移，用于检验迁移/负迁移门控
        "target_near": DomainParams("target_near", np.array([-0.40, -0.14, 0.02, -0.02, -0.03])),
        "target_far":  DomainParams("target_far",  np.array([-0.05,  0.25, 0.30,  0.20, 0.45])),
    }


def env_step(x: np.ndarray, a: float, dom: DomainParams,
             rng: Optional[np.random.Generator] = None) -> np.ndarray:
    p, v = x
    x_nom = nominal_step(x, a)
    r = residual_features(x, a) @ dom.theta
    x_next = x_nom + np.array([0.0, 0.1 * r])
    if rng is not None and dom.noise > 0:
        x_next = x_next + rng.normal(0.0, dom.noise, size=2)
    return x_next


def collect_traj(dom: DomainParams, n: int, seed: int,
                 rng: Optional[np.random.Generator] = None) -> Tuple[np.ndarray, np.ndarray]:
    """收集 (x_t, a_t) -> 下一时刻 x 的残差标签 y = (x_next_v - x_nom_v)/dt。"""
    rng = rng or np.random.default_rng(seed)
    xs, ys = [], []
    x = np.array([rng.uniform(-0.8, 0.8), rng.uniform(-0.5, 0.5)])
    for _ in range(n):
        a = float(rng.uniform(-1.0, 1.0))
        x_next = env_step(x, a, dom, rng=rng)
        y = (x_next[1] - nominal_step(x, a)[1]) / 0.1
        xs.append((x.copy(), a))
        ys.append(y)
        x = x_next
    X = np.array([residual_features(x, a) for x, a in xs])
    return X, np.array(ys)


def ridge_fit(X: np.ndarray, y: np.ndarray,
              prior: Optional[np.ndarray] = None,
              prior_weight: float = 0.0, lam: float = 1e-2) -> np.ndarray:
    d = X.shape[1]
    prior = np.zeros(d) if prior is None else prior
    A = X.T @ X + lam * np.eye(d) + prior_weight * np.eye(d)
    b = X.T @ y + prior_weight * prior
    return np.linalg.solve(A, b)


def transfer_predict(X: np.ndarray, y: np.ndarray,
                     source_theta: np.ndarray,
                     prior_weight: float = 5.0,
                     gate: bool = True,
                     holdout: float = 0.3) -> Tuple[np.ndarray, str]:
    """带负迁移门控的岭回归迁移。

    - 若启用门控：用留出少量目标样本比较「迁移先验」与「零先验」的验证误差；
      迁移更差时回退到零先验（scratch），避免负迁移。
    """
    n = len(y)
    n_val = max(1, int(round(n * holdout))) if gate else 0
    n_tr = n - n_val
    X_tr, y_tr = X[:n_tr], y[:n_tr]
    theta_transfer = ridge_fit(X_tr, y_tr, prior=source_theta,
                               prior_weight=prior_weight, lam=1e-2)
    theta_scratch = ridge_fit(X_tr, y_tr, prior=None,
                              prior_weight=0.0, lam=1e-2)
    if not gate or n_val == 0:
        return theta_transfer, "transfer"
    X_val, y_val = X[n_tr:], y[n_tr:]
    err_t = float(np.mean((X_val @ theta_transfer - y_val) ** 2))
    err_s = float(np.mean((X_val @ theta_scratch - y_val) ** 2))
    if err_t <= err_s * 1.02:
        return theta_transfer, "transfer"
    return theta_scratch, "fallback_scratch"


def demo_transfer() -> Dict[str, Dict[str, float]]:
    rng = np.random.default_rng(7)
    domains = make_domains()
    src_names = ["nominal", "heavy", "slippery"]
    src_X, src_y = [], []
    for i, name in enumerate(src_names):
        X, y = collect_traj(domains[name], 300, seed=100 + i, rng=rng)
        src_X.append(X)
        src_y.append(y)
    X_src = np.vstack(src_X)
    y_src = np.concatenate([y * len(X) for X, y in zip(src_X, src_y)]) if False else np.concatenate(
        [collect_traj(domains[n], 300, seed=100 + i, rng=np.random.default_rng(100 + i))[1]
         for i, n in enumerate(src_names)])
    # 重新按同样种子读取，保证 X/y 对齐
    src_X, src_y = [], []
    for i, name in enumerate(src_names):
        X, y = collect_traj(domains[name], 300, seed=100 + i, rng=np.random.default_rng(100 + i))
        src_X.append(X)
        src_y.append(y)
    X_src = np.vstack(src_X)
    y_src = np.concatenate(src_y)
    # 源域共享先验（等权拼接）
    theta_source = ridge_fit(X_src, y_src, lam=0.5)

    results: Dict[str, Dict[str, float]] = {}
    for target in ("target_near", "target_far"):
        X_te, y_te = collect_traj(domains[target], 400, seed=777,
                                  rng=np.random.default_rng(777))
        for n_shot in (8, 20):
            X_s, y_s = collect_traj(domains[target], n_shot, seed=55 + n_shot,
                                    rng=np.random.default_rng(55 + n_shot))
            mse = {}
            # 源域直接迁移（不微调）
            mse["source_only"] = float(np.mean((X_te @ theta_source - y_te) ** 2))
            # scratch：仅少量目标数据
            th_s = ridge_fit(X_s, y_s, lam=1e-2)
            mse["scratch"] = float(np.mean((X_te @ th_s - y_te) ** 2))
            # 带门控的迁移
            th_t, mode = transfer_predict(X_s, y_s, theta_source,
                                          prior_weight=5.0, gate=True)
            mse["transfer_gated"] = float(np.mean((X_te @ th_t - y_te) ** 2))
            mse["gate_mode"] = 1.0 if mode == "transfer" else 0.0
            # oracle：目标域大样本拟合
            th_o = ridge_fit(*collect_traj(domains[target], 1500, seed=999,
                                           rng=np.random.default_rng(999)), lam=1e-2)
            mse["oracle"] = float(np.mean((X_te @ th_o - y_te) ** 2))
            results[f"{target}_shot{n_shot}"] = mse
    return results


# ==================== 2. 延迟补偿 / 管状 MPC ====================

@dataclass
class MPCConfig:
    horizon: int = 10
    dt: float = 0.1
    a_max: float = 1.0
    p_max: float = 1.2
    q_p: float = 4.0
    q_v: float = 0.5
    r_a: float = 0.08
    delay_steps: int = 2
    tube_margin: float = 0.0
    commit_steps: int = 2  # 块承诺步数（chunk 执行段），1 表示逐步重规划


@dataclass
class EpStat:
    cost: float
    violations: int
    steps: int
    success: bool
    final_p: float


def linearize(model, x: np.ndarray, a0: float = 0.0,
              eps: float = 1e-4) -> Tuple[np.ndarray, np.ndarray]:
    """数值线性化 f(x,a)（残差模型）得到 A_lin, B_lin。"""
    f0 = model(x, a0)
    A = np.zeros((2, 2))
    for j in range(2):
        dx = np.zeros(2)
        dx[j] = eps
        A[:, j] = (model(x + dx, a0) - f0) / eps
    B = (model(x, a0 + eps) - f0) / eps
    return A, B


class DelayAwareMPC:
    """线性化 MPC + 延迟预测器 + 管状收缩约束。"""

    def __init__(self, dom: DomainParams, theta_model: np.ndarray,
                 cfg: MPCConfig, naive: bool = False,
                 delay_compensation: bool = True):
        self.dom = dom
        self.theta = theta_model
        self.cfg = cfg
        self.naive = naive
        self.delay_compensation = delay_compensation
        self.goal = np.array([1.0, 0.0])
        self.history_x: List[np.ndarray] = []
        self.history_a: List[float] = []
        self.pending_actions: List[float] = []

    def model(self, x: np.ndarray, a: float) -> np.ndarray:
        return nominal_step(x, a, self.cfg.dt) + np.array(
            [0.0, self.cfg.dt * (residual_features(x, a) @ self.theta)])

    def estimate_state(self) -> np.ndarray:
        """用延迟观测 + 已执行动作前推（Smith 预测器）。"""
        d = self.cfg.delay_steps
        if self.naive or not self.delay_compensation:
            return self.history_x[-d].copy()
        # 找到观测 x_{t-d} 对应的动作历史：history_a 存的是那之后已执行动作
        x = self.history_x[-d].copy()
        for a in self.history_a[-d:]:
            x = self.model(x, a)
        return x

    def _lqr_action(self, x: np.ndarray) -> float:
        cfg = self.cfg
        A, B = linearize(self.model, x)
        # 终端代价与阶段代价，对位置/速度/控制加权
        Q = np.diag([cfg.q_p, cfg.q_v])
        R = cfg.r_a
        # 扩展状态含目标偏差，LQR 具体不定点，简化为沿当前误差做有限时域梯度
        # 这里直接用二次型代价对动作序列进行闭式定点迭代（简单、可复现）
        N = cfg.horizon
        u = np.zeros(N)
        x_ref = self.goal.copy()
        p_bound = cfg.p_max - cfg.tube_margin
        u_bound = cfg.a_max * (1.0 - 0.15 * cfg.tube_margin)
        for _ in range(12):
            # 前向 rollout 及灵敏度 d x_{k+1}/d u_j
            xs = [x.copy()]
            du = np.zeros((2, N))
            for k in range(N):
                xk = xs[-1]
                # 线性化参考动作 0 的局部模型
                A_k, B_k = linearize(self.model, xk, a0=0.0)
                x_next = self.model(xk, u[k])
                # 更新灵敏度
                du = A_k @ du
                du[:, k] += B_k
                xs.append(x_next)
            # 代价梯度
            grad = np.zeros(N)
            for k in range(N):
                err = xs[k + 1] - x_ref
                grad += 2.0 * (Q @ err) @ du[:, k]
                grad[k] += 2.0 * R * u[k]
            # 简单梯度步 + 投影
            step = 0.08
            u = np.clip(u - step * grad, -u_bound, u_bound)
            # 管状位置约束投影（将预测位置压入安全域）
            for _ in range(2):
                xk = x
                for k in range(N):
                    xk = self.model(xk, u[k])
                    if xk[0] > p_bound:
                        u[k] = max(-u_bound, u[k] - 0.25 * (xk[0] - p_bound))
                    elif xk[0] < -p_bound:
                        u[k] = min(u_bound, u[k] + 0.25 * (-p_bound - xk[0]))
        return float(u[0])

    def run(self, episode_len: int, seed: int,
            rng: Optional[np.random.Generator] = None) -> EpStat:
        cfg = self.cfg
        rng = rng or np.random.default_rng(seed)
        x = np.array([0.0, 0.0])
        obs_queue = [x.copy() for _ in range(cfg.delay_steps)]
        self.history_x = []
        self.history_a = []
        cost = 0.0
        violations = 0
        success = False
        u_plan_cache: List[float] = []
        k_since_plan = 0
        for t in range(episode_len):
            # 观测延迟：history_x stores received observations; at time t
            # we see state from t - delay. Maintain delayed observation buffer.
            self.history_x.append(obs_queue[0].copy())
            obs_queue = obs_queue[1:] + [x.copy()]
            # actions applied so far recorded for predictor
            if not u_plan_cache or k_since_plan >= cfg.commit_steps:
                x_est = self.estimate_state()
                a = self._lqr_action(x_est)
                # 分块承诺：在模型上向前滚动生成 k 步动作并缓存
                u_plan_cache = [a]
                x_tmp = x_est
                for _ in range(cfg.commit_steps - 1):
                    a_next = self._lqr_action(x_tmp)
                    u_plan_cache.append(a_next)
                    x_tmp = self.model(x_tmp, a_next)
                a = u_plan_cache[0]
                k_since_plan = 0
            else:
                a = u_plan_cache[k_since_plan]
            k_since_plan += 1
            # apply action with bound
            a = float(np.clip(a, -cfg.a_max, cfg.a_max))
            x_prev = x.copy()
            x = env_step(x, a, self.dom, rng=rng)
            self.history_a.append(a)
            # stage cost (use current true p, target p=1)
            err = x - self.goal
            cost += cfg.q_p * err[0] ** 2 + cfg.q_v * err[1] ** 2 + cfg.r_a * a ** 2
            if abs(x[0]) > cfg.p_max:
                violations += 1
            if abs(x[0] - self.goal[0]) < 0.06 and abs(x[1]) < 0.12:
                success = True
        return EpStat(cost=cost, violations=violations, steps=episode_len,
                      success=success, final_p=float(x[0]))


def demo_mpc() -> Dict[str, Dict[str, float]]:
    domains = make_domains()
    rng_fit = np.random.default_rng(21)
    X_src, y_src = [], []
    for name in ("nominal", "heavy", "slippery"):
        X, y = collect_traj(domains[name], 300, seed=300,
                            rng=np.random.default_rng(300))
        X_src.append(X)
        y_src.append(y)
    # 用目标域数据拟合模型（模拟部署时已适配）
    theta_model = ridge_fit(np.vstack(X_src), np.concatenate(y_src), lam=0.5)

    configs = {
        "naive_delay2": dict(naive=True, delay_compensation=False, tube_margin=0.0),
        "delay_comp": dict(naive=False, delay_compensation=True, tube_margin=0.0),
        "delay_comp_tube": dict(naive=False, delay_compensation=True, tube_margin=0.25),
    }
    stats: Dict[str, Dict[str, float]] = {}
    for name in ("target_near",):
        dom = domains[name]
        for cname, kw in configs.items():
            ep_stats = []
            for seed in range(5):
                cfg = MPCConfig(delay_steps=2, commit_steps=1, **kw)
                ctrl = DelayAwareMPC(dom, theta_model, cfg)
                ep_stats.append(ctrl.run(45, seed=seed,
                                         rng=np.random.default_rng(1000 + seed)))
            stats[f"{name}/{cname}"] = {
                "cost": float(np.mean([s.cost for s in ep_stats])),
                "violations": float(np.sum([s.violations for s in ep_stats])),
                "success_rate": float(np.mean([s.success for s in ep_stats])),
                "final_p": float(np.mean([s.final_p for s in ep_stats])),
            }

    # chunk commit 长度权衡
    for k in (1, 2, 4):
        ep_stats = []
        for seed in range(5):
            cfg = MPCConfig(delay_steps=2, commit_steps=k, tube_margin=0.25)
            ctrl = DelayAwareMPC(domains["target_near"], theta_model, cfg)
            ep_stats.append(ctrl.run(45, seed=seed,
                                     rng=np.random.default_rng(2000 + seed)))
        stats[f"target_near/chunk{k}"] = {
            "cost": float(np.mean([s.cost for s in ep_stats])),
            "violations": float(np.sum([s.violations for s in ep_stats])),
            "success_rate": float(np.mean([s.success for s in ep_stats])),
            "final_p": float(np.mean([s.final_p for s in ep_stats])),
        }
    return stats


def main() -> None:
    print("=" * 72)
    print("[TMPC-EMBC] 自检 1：跨域残差动力学迁移（预测 MSE，越低越好）")
    tr = demo_transfer()
    for key, m in tr.items():
        print(f"  {key:18s} source_only={m['source_only']:.4f} "
              f"scratch={m['scratch']:.4f} transfer_gated={m['transfer_gated']:.4f} "
              f"oracle={m['oracle']:.4f} gate={'trans' if m['gate_mode'] else 'scratch'}")
    print("=" * 72)
    print("[TMPC-EMBC] 自检 2：延迟补偿/管状 MPC 与分块承诺（目标域 target_near）")
    mp = demo_mpc()
    for key, m in mp.items():
        print(f"  {key:32s} cost={m['cost']:.3f} viol={m['violations']:.0f} "
              f"succ={m['success_rate']:.2f} final_p={m['final_p']:.3f}")
    print("=" * 72)


if __name__ == "__main__":
    main()
