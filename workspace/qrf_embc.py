from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional, Any
import numpy as np

# ============================================================
# 0. 动力学与跌倒恢复环境（平面倒立摆/起身代理模型）
# ============================================================
M, L, G, I_INERTIA, C_DAMP = 1.0, 1.0, 9.81, 1.0, 0.1
U_MAX = 12.0
DT = 0.02
T_HORIZON = 8.0
STEPS = int(T_HORIZON / DT)
E_TOP = M * G * L

PHASES = ("brace", "swing", "stand")


def recovery_features(theta: float, omega: float) -> np.ndarray:
    """观测特征向量 x(s)：角度/角速度/能量缺口及其交叉项。"""
    energy = 0.5 * I_INERTIA * omega ** 2 + M * G * L * np.cos(theta)
    de = E_TOP - energy
    return np.array([
        np.sin(theta), np.cos(theta), omega,
        np.sin(theta) * omega, np.cos(theta) * omega,
        de, de * omega, 1.0,
    ], dtype=float)


def phase_index(theta: float, omega: float) -> int:
    """由跌倒恢复自动机粗粒度离散出的阶段：
    0=BRACE（高速冲击制动） 1=SWING（能量整形起身） 2=STAND（捕获域稳定）。"""
    if abs(theta) < 0.55:
        return 2
    if abs(omega) > 3.0:
        return 0
    return 1


def expert_torque(theta: float, omega: float) -> float:
    """解析专家策略：能量整形 + 捕获域 PD + 启动踢动。"""
    energy = 0.5 * I_INERTIA * omega ** 2 + M * G * L * np.cos(theta)
    de = E_TOP - energy
    if abs(theta) < 0.55:
        u = -40.0 * theta - 9.0 * omega
    else:
        u = 0.8 * de * omega
        if abs(omega) < 0.05 and de > 0.1:
            u += 8.0 * np.sign(np.sin(theta) + 1e-3)
    return float(np.clip(u, -U_MAX, U_MAX))


@dataclass
class FallRecoveryAutomaton:
    """跌倒恢复事件自动机（带看门狗与 SAFE_LIE 降级）。"""
    states: Tuple[str, ...] = (
        "NOMINAL", "FALL_DETECTED", "BRACE", "SWING", "STAND",
        "RECOVERED", "SAFE_LIE", "FAILED",
    )
    state: str = "NOMINAL"
    timer: float = 0.0
    hold_timer: float = 0.0
    history: List[str] = field(default_factory=lambda: ["NOMINAL"])

    def _go(self, nxt: str) -> str:
        self.state = nxt
        self.timer = 0.0
        self.history.append(nxt)
        return nxt

    def reset(self) -> None:
        self.state = "NOMINAL"
        self.timer = 0.0
        self.hold_timer = 0.0
        self.history = ["NOMINAL"]

    def step(self, theta: float, omega: float, dt: float = DT,
             error_bound: float = 0.0, thresholds: Optional[Dict[str, float]] = None) -> str:
        thresholds = thresholds or {"brace": 35.0, "swing": 15.0, "stand": 8.0}
        self.timer += dt
        s = self.state
        if s == "NOMINAL":
            if abs(theta) > 0.55:
                return self._go("FALL_DETECTED")
        elif s == "FALL_DETECTED":
            if abs(omega) > 3.0:
                return self._go("BRACE")
            return self._go("SWING")
        elif s == "BRACE":
            if error_bound > thresholds["brace"]:
                return self._go("SAFE_LIE")
            if abs(omega) <= 3.0:
                return self._go("SWING")
            if self.timer > 2.0:
                return self._go("SAFE_LIE")
        elif s == "SWING":
            if error_bound > thresholds["swing"]:
                return self._go("SAFE_LIE")
            if abs(theta) < 0.55:
                return self._go("STAND")
            if self.timer > 5.0:
                return self._go("FAILED")
        elif s == "STAND":
            if error_bound > thresholds["stand"]:
                return self._go("SAFE_LIE")
            if abs(theta) < 0.25 and abs(omega) < 1.5:
                self.hold_timer += dt
                if self.hold_timer >= 0.4:
                    return self._go("RECOVERED")
            else:
                self.hold_timer = 0.0
            if abs(theta) > 0.9 or self.timer > 3.0:
                return self._go("FAILED")
        return s


# ============================================================
# 1. 策略网络：共享随机特征 trunk + 三阶段头（可拟合专家）
# ============================================================
class RecoveryPolicy:
    def __init__(self, dim: int = 8, hidden: int = 64, seed: int = 1):
        self.dim, self.hidden = dim, hidden
        rng = np.random.default_rng(seed)
        self.W1 = rng.normal(0, 1.0 / np.sqrt(dim), size=(hidden, dim))
        self.b1 = rng.normal(0, 0.5, size=(hidden,))
        self.W2 = np.zeros((len(PHASES), hidden), dtype=float)
        self.n_params = hidden * dim + hidden * len(PHASES)

    def features(self, theta: np.ndarray, omega: np.ndarray) -> np.ndarray:
        theta = np.atleast_1d(np.asarray(theta, dtype=float))
        omega = np.atleast_1d(np.asarray(omega, dtype=float))
        energy = 0.5 * I_INERTIA * omega ** 2 + M * G * L * np.cos(theta)
        de = E_TOP - energy
        cols = [
            np.sin(theta), np.cos(theta), omega,
            np.sin(theta) * omega, np.cos(theta) * omega,
            de, de * omega, np.ones_like(theta),
        ]
        return np.stack(cols, axis=-1)

    def phases(self, theta: np.ndarray, omega: np.ndarray) -> np.ndarray:
        theta = np.atleast_1d(np.asarray(theta, dtype=float))
        omega = np.atleast_1d(np.asarray(omega, dtype=float))
        p = np.ones_like(theta, dtype=int)
        p[np.abs(omega) > 3.0] = 0
        p[np.abs(theta) < 0.55] = 2
        return p

    def forward(self, theta, omega, W1=None, W2=None) -> np.ndarray:
        X = self.features(theta, omega)
        W1 = self.W1 if W1 is None else W1
        W2 = self.W2 if W2 is None else W2
        H = np.tanh(X @ W1.T + self.b1)
        p = self.phases(theta, omega)
        # 按 phase 选择头
        U = np.zeros(len(H), dtype=float)
        for k in range(len(PHASES)):
            mask = p == k
            if np.any(mask):
                U[mask] = H[mask] @ W2[k]
        return np.clip(U, -U_MAX, U_MAX)

    def fit_expert(self, seed: int = 0, n_traj: int = 30, ridge: float = 1e-2) -> None:
        """从专家轨迹收集 (s, u, phase)，岭回归拟合三阶段头。"""
        rng = np.random.default_rng(seed)
        Xs, Ps, Ys = [], [], []
        for _ in range(n_traj):
            th = rng.uniform(1.2, np.pi)
            om = rng.normal(0, 0.6)
            hold = 0
            for _k in range(STEPS):
                Xs.append(recovery_features(th, om))
                Ps.append(phase_index(th, om))
                Ys.append(expert_torque(th, om))
                u = expert_torque(th, om)
                om_dot = (G / L) * np.sin(th) + u / I_INERTIA - (C_DAMP / I_INERTIA) * om
                om += om_dot * DT
                th += om * DT
                th = (th + np.pi) % (2 * np.pi) - np.pi
                if abs(th) < 0.25 and abs(om) < 1.5:
                    hold += 1
                    if hold * DT >= 0.4:
                        break
                else:
                    hold = 0
                if abs(om) > 15:
                    break
        X = np.asarray(Xs)
        P = np.asarray(Ps)
        Y = np.asarray(Ys)
        Phi = np.tanh(X @ self.W1.T + self.b1)
        for k in range(len(PHASES)):
            mask = P == k
            if not np.any(mask):
                continue
            A, y = Phi[mask], Y[mask]
            self.W2[k] = np.linalg.solve(A.T @ A + ridge * np.eye(self.hidden), A.T @ y)
        self.param_groups = {
            "trunk": (self.W1, self.n_params - self.hidden * len(PHASES)),
            **{ph: (self.W2[k:k + 1], self.hidden) for k, ph in enumerate(PHASES)},
        }


# ============================================================
# 2. 模型量化：逐输出通道对称量化 + 敏感度引导混合精度
# ============================================================
def quantize_row(W: np.ndarray, bits: int) -> np.ndarray:
    """逐输出通道对称 uniform 量化：step = max|row| / (2^{b-1}-1)。"""
    if bits >= 16:
        return np.asarray(W, dtype=float).copy()
    arr = np.asarray(W, dtype=float)
    was1 = arr.ndim == 1
    A = arr.reshape(1, -1) if was1 else arr.copy()
    qmax = 2 ** (bits - 1) - 1
    out = np.empty_like(A)
    for i in range(A.shape[0]):
        row = A[i]
        mx = float(np.max(np.abs(row)))
        if mx < 1e-12:
            out[i] = row
            continue
        step = mx / qmax
        out[i] = np.round(row / step).clip(-qmax, qmax) * step
    return out.reshape(arr.shape)


def quantized_weights(policy: RecoveryPolicy, bits_cfg: Dict[str, int]
                      ) -> Tuple[np.ndarray, np.ndarray]:
    W1 = policy.W1 if bits_cfg.get("trunk", 16) >= 16 else quantize_row(policy.W1, bits_cfg["trunk"])
    W2 = policy.W2.copy()
    for k, ph in enumerate(PHASES):
        b = bits_cfg.get(ph, 16)
        if b < 16:
            W2[k] = quantize_row(policy.W2[k], b)
    return W1, W2


def quantization_error_by_phase(policy: RecoveryPolicy, bits_cfg: Dict[str, int],
                                n_calib: int = 400, seed: int = 11
                                ) -> Dict[str, Dict[str, float]]:
    """校准集上的量化动作误差（max / p95 / mean），用于安全监控与敏感度。"""
    rng = np.random.default_rng(seed)
    th = rng.uniform(0.0, np.pi, size=n_calib) * rng.choice([-1, 1], size=n_calib)
    om = rng.normal(0, 1.2, size=n_calib)
    # 加密捕获域附近样本
    th[:80] = rng.uniform(-0.5, 0.5, size=80)
    om[:80] = rng.normal(0, 1.0, size=80)
    u_fp = policy.forward(th, om)
    W1q, W2q = quantized_weights(policy, bits_cfg)
    u_q = policy.forward(th, om, W1q, W2q)
    err = np.abs(u_q - u_fp)
    p = policy.phases(th, om)
    out = {}
    for k, ph in enumerate(PHASES):
        m = p == k
        if not np.any(m):
            out[ph] = {"max": 0.0, "p95": 0.0, "mean": 0.0}
            continue
        out[ph] = {
            "max": float(np.max(err[m])),
            "p95": float(np.percentile(err[m], 95)),
            "mean": float(np.mean(err[m])),
        }
    return out


# ============================================================
# 3. 批量仿真：跌倒类型、恢复率、安全降级与阶段失败代价
# ============================================================
FALL_TYPES = ("slip", "trip", "push")


def _sample_falls(rng: np.random.Generator, n: int, fall_type: str
                  ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    if fall_type == "slip":
        th = rng.uniform(1.2, np.pi, size=n)
        om = rng.normal(0, 2.2, size=n)
        p_amp = 0.0
    elif fall_type == "trip":
        th = rng.uniform(1.4, 2.3, size=n)
        om = rng.normal(0.8, 1.4, size=n)
        p_amp = 2.5
    elif fall_type == "push":
        th = rng.uniform(1.6, np.pi, size=n)
        om = rng.normal(0, 1.0, size=n)
        p_amp = 4.0
    else:
        raise ValueError(fall_type)
    return th, om, np.full(n, p_amp)


def simulate_recovery(policy: RecoveryPolicy, bits_cfg: Optional[Dict[str, int]] = None,
                      n: int = 120, seed: int = 0, fall_type: str = "slip",
                      fallback: bool = False,
                      thresholds: Optional[Dict[str, float]] = None,
                      use_error_bound: bool = True,
                      force_safe_lie: bool = False) -> Dict[str, Any]:
    """批量仿真 n 个跌倒恢复回合。返回恢复率、安全降级率、时间与风险。"""
    thresholds = thresholds or {"brace": 35.0, "swing": 15.0, "stand": 8.0}
    bits_cfg = bits_cfg or {g: 16 for g in ("trunk",) + PHASES}
    rng = np.random.default_rng(seed)
    th, om, p_amp = _sample_falls(rng, n, fall_type)

    W1q, W2q = quantized_weights(policy, bits_cfg)
    e_by_phase = quantization_error_by_phase(policy, bits_cfg)
    e_bound = np.array([e_by_phase[ph]["p95"] for ph in PHASES], dtype=float)
    # 若关闭误差界监控，仅依赖超时判定
    if not use_error_bound:
        e_bound = np.zeros_like(e_bound)

    status = np.zeros(n, dtype=int)      # 0=running, 1=recovered, 2=safe_lie, 3=failed
    safe_mode = np.full(n, force_safe_lie, dtype=bool)
    hold = np.zeros(n, dtype=float)
    t_rec = np.full(n, T_HORIZON, dtype=float)
    last_phase = np.zeros(n, dtype=int)
    max_omega = np.zeros(n, dtype=float)
    peak_u = np.zeros(n, dtype=float)
    push_steps = (50, 100, 150)

    for k in range(STEPS):
        active = status == 0
        if not np.any(active):
            break
        p = policy.phases(th, om)
        last_phase[active] = p[active]
        u = policy.forward(th, om, W1q, W2q)
        if fallback:
            thr = np.array([thresholds["brace"], thresholds["swing"], thresholds["stand"]])
            trigger = e_bound[p] > thr[p]
            # 看门狗：高风险角速度或超时未恢复 -> SAFE_LIE
            watchdog = ((k * DT > 3.0) & (np.abs(om) > 4.5)) | \
                       ((k * DT > 4.5) & ~((np.abs(th) < 0.2) & (np.abs(om) < 1.3)))
            safe_mode |= active & (trigger | watchdog)
            # 安全降级：保护性阻尼制动/软着陆，不再尝试起身
            u = np.where(safe_mode, np.clip(-12.0 * om, -U_MAX, U_MAX), u)
        # 外部冲击（推倒/滑倒扰动）
        if p_amp[0] > 0 and k in push_steps:
            u = u + rng.normal(0, p_amp)
        u = np.clip(u + rng.normal(0.0, 2.2, size=n), -U_MAX, U_MAX)
        peak_u[active] = np.maximum(peak_u[active], np.abs(u[active]))
        om_dot = (G / L) * np.sin(th) + u / I_INERTIA - (C_DAMP / I_INERTIA) * om
        om = om + om_dot * DT
        th = (th + om * DT + np.pi) % (2 * np.pi) - np.pi
        max_omega[active] = np.maximum(max_omega[active], np.abs(om[active]))
        # 成功判据：进入捕获域并保持 0.4s
        in_cap = (np.abs(th) < 0.18) & (np.abs(om) < 1.2)
        hold = np.where(in_cap, hold + DT, 0.0)
        rec = active & (hold >= 0.6)
        status[rec] = 1
        t_rec[rec] = k * DT
        # 失控/超时判据
        crashed = active & (np.abs(om) > 20.0)
        over = active & (k * DT > 5.5)
        fail = (crashed | over) & (status == 0)
        not_safe = np.logical_not(safe_mode)
        status[fail & safe_mode] = 2
        status[fail & not_safe] = 3
    # 未结束回合
    not_safe = np.logical_not(safe_mode)
    status[(status == 0) & safe_mode] = 2
    status[(status == 0) & not_safe] = 3

    recovered = status == 1
    safe_lie = status == 2
    failed = status == 3
    # 风险：未恢复且未安全降级的失败（按最后阶段加权），安全降级计较低剩余风险
    phase_harm = np.array([3.0, 1.5, 2.0])
    risk = float(np.mean(np.where(failed, phase_harm[last_phase],
                                  np.where(safe_lie, 0.25, 0.0))))
    return {
        "n": n, "fall_type": fall_type,
        "recovery_rate": float(np.mean(recovered)),
        "safe_lie_rate": float(np.mean(safe_lie)),
        "failed_rate": float(np.mean(failed)),
        "safe_outcome_rate": float(np.mean(recovered | safe_lie)),
        "mean_time": float(np.mean(t_rec[recovered])) if np.any(recovered) else float(T_HORIZON),
        "max_omega_p95": float(np.percentile(max_omega, 95)),
        "peak_torque_p95": float(np.percentile(peak_u, 95)),
        "risk": risk,
        "e_bound": {ph: float(e_bound[k]) for k, ph in enumerate(PHASES)},
    }


def evaluate_all(policy: RecoveryPolicy, bits_cfg: Dict[str, int],
                 n: int = 80, seed: int = 1000, fallback: bool = False) -> Dict[str, Any]:
    rows = [simulate_recovery(policy, bits_cfg, n=n, seed=seed + 17 * i,
                              fall_type=ft, fallback=fallback)
            for i, ft in enumerate(FALL_TYPES)]
    agg = {
        "recovery_rate": float(np.mean([r["recovery_rate"] for r in rows])),
        "safe_lie_rate": float(np.mean([r["safe_lie_rate"] for r in rows])),
        "failed_rate": float(np.mean([r["failed_rate"] for r in rows])),
        "safe_outcome_rate": float(np.mean([r["safe_outcome_rate"] for r in rows])),
        "mean_time": float(np.mean([r["mean_time"] for r in rows])),
        "risk": float(np.mean([r["risk"] for r in rows])),
    }
    agg["per_fall_type"] = {r["fall_type"]: {k: round(v, 4) for k, v in r.items()
                                              if isinstance(v, (int, float))} for r in rows}
    return agg


# ============================================================
# 4. 敏感度引导的混合精度位分配（bit budget）
# ============================================================
BIT_OPTIONS = (2, 3, 4, 6, 8, 16)
BUDGET_OPTS = (2, 3, 4, 6, 8)
GROUP_COSTS = ("trunk", "brace", "swing", "stand")
# 参数规模（bit 预算权重）
GROUP_SIZES = {"trunk": 64 * 8, "brace": 64, "swing": 64, "stand": 64}


def error_sensitivity_curves(policy: RecoveryPolicy, n_calib: int = 600, seed: int = 11
                             ) -> Dict[str, Dict[int, float]]:
    """每组单独量化到 b bit 时的校准动作 RMSE（开环敏感度曲线）。"""
    rng = np.random.default_rng(seed)
    th = rng.uniform(-np.pi, np.pi, size=n_calib)
    om = rng.normal(0, 1.2, size=n_calib)
    th[:n_calib // 4] = rng.uniform(-0.9, 0.9, size=n_calib // 4)
    om[:n_calib // 4] = rng.normal(0, 1.5, size=n_calib // 4)
    u_fp = policy.forward(th, om)
    curves: Dict[str, Dict[int, float]] = {}
    for g in GROUP_COSTS:
        curves[g] = {}
        for b in BUDGET_OPTS:
            cfg = {x: 16 for x in ("trunk",) + PHASES}
            cfg[g] = b
            W1q, W2q = quantized_weights(policy, cfg)
            err = policy.forward(th, om, W1q, W2q) - u_fp
            curves[g][b] = float(np.sqrt(np.mean(err ** 2)))
    return curves


def recovery_sensitivity_curves(policy: RecoveryPolicy, n: int = 30, seed: int = 55
                                ) -> Dict[str, Dict[int, Tuple[float, float]]]:
    """每组单独量化到 b bit 时的闭环 (恢复成功率, 风险)。"""
    curves: Dict[str, Dict[int, Tuple[float, float]]] = {}
    for g in GROUP_COSTS:
        curves[g] = {}
        for b in BUDGET_OPTS:
            cfg = {x: 16 for x in ("trunk",) + PHASES}
            cfg[g] = b
            r = evaluate_all(policy, cfg, n=n, seed=seed, fallback=False)
            curves[g][b] = (r["recovery_rate"], r["risk"])
    return curves


def allocate_bits_closed_loop(policy: RecoveryPolicy, mean_bit_budget: float,
                              err_curves: Dict[str, Dict[int, float]],
                              rec_curves: Dict[str, Dict[int, Tuple[float, float]]],
                              rec_success_tol: float = 0.80,
                              calib_n: int = 30, calib_seed: int = 55
                              ) -> Dict[str, Any]:
    """闭环风险感知位分配：
    1) 单组闭环敏感度确定每组的恢复安全下限（成功 >= tol）；
    2) 若预算不足以覆盖下限 -> 判定不可靠，建议 SAFE_LIE；
    3) 剩余预算按开环 RMSE 贪心升级，且升级后闭环风险不得变差。"""
    total_params = sum(GROUP_SIZES.values())
    budget = int(mean_bit_budget * total_params)

    def cfg_cost(cfg: Dict[str, int]) -> int:
        return sum(GROUP_SIZES[g] * cfg[g] for g in GROUP_COSTS)

    def cfg_recovery(cfg: Dict[str, int]) -> Tuple[float, float]:
        r = evaluate_all(policy, cfg, n=calib_n, seed=calib_seed, fallback=False)
        return r["recovery_rate"], r["risk"]

    # 1) 单组恢复安全下限
    min_cfg: Dict[str, int] = {}
    for g in GROUP_COSTS:
        chosen = BUDGET_OPTS[-1]
        for b in BUDGET_OPTS:
            if rec_curves[g][b][0] >= rec_success_tol:
                chosen = b
                break
        min_cfg[g] = chosen
    if cfg_cost(min_cfg) > budget:
        return {"feasible": False, "cfg": min_cfg, "min_cfg": min_cfg,
                "avg_bits": cfg_cost(min_cfg) / total_params,
                "proactive_safe_lie": True}

    cfg = dict(min_cfg)
    cur_cost = cfg_cost(cfg)
    cur_rec, cur_risk = cfg_recovery(cfg)
    # 2) 剩余预算贪心升级：优先开环 RMSE 降幅/bit，且闭环不退化
    while True:
        best = None
        for g in GROUP_COSTS:
            cur_b = cfg[g]
            idx = BUDGET_OPTS.index(cur_b)
            for nxt in BUDGET_OPTS[idx + 1:]:
                dcost = GROUP_SIZES[g] * (nxt - cur_b)
                if cur_cost + dcost > budget:
                    continue
                err_gain = err_curves[g][cur_b] - err_curves[g][nxt]
                score = err_gain / max(1, dcost)
                if best is None or score > best[0]:
                    best = (score, g, nxt, dcost)
        if best is None or best[0] <= 0:
            break
        _, g, nxt, dcost = best
        trial = dict(cfg)
        trial[g] = nxt
        r_trial, risk_trial = cfg_recovery(trial)
        if r_trial + 1e-9 < cur_rec or risk_trial > cur_risk + 1e-9:
            # 该升级在闭环中退化；不再考虑该组（预算可闲置或留给其他组）
            err_curves[g][cfg[g]] = err_curves[g][nxt]
            continue
        cfg, cur_cost, cur_rec, cur_risk = trial, cur_cost + dcost, r_trial, risk_trial
    return {"feasible": True, "cfg": cfg, "avg_bits": cur_cost / total_params,
            "min_cfg": min_cfg, "calib_recovery": cur_rec, "calib_risk": cur_risk,
            "proactive_safe_lie": False}


# ============================================================
# 5. 主实验与自检
# ============================================================
def demo() -> None:
    print("=" * 78)
    print("[1] 策略拟合与 FP32 基线（自动机 + 专家拟合 MLP 策略）")
    policy = RecoveryPolicy()
    policy.fit_expert(seed=0, n_traj=30)
    fp_cfg = {g: 16 for g in ("trunk",) + PHASES}
    fp = evaluate_all(policy, fp_cfg, n=80, seed=1000, fallback=False)
    print(f"  FP32: recovery={fp['recovery_rate']:.3f} safe_lie={fp['safe_lie_rate']:.3f} "
          f"failed={fp['failed_rate']:.3f} time={fp['mean_time']:.3f}s risk={fp['risk']:.3f}")
    a = FallRecoveryAutomaton()
    th, om = 2.8, 1.2
    for _ in range(200):
        st = a.step(th, om, error_bound=0.0)
        u = expert_torque(th, om)
        om_dot = (G / L) * np.sin(th) + u / I_INERTIA - (C_DAMP / I_INERTIA) * om
        om += om_dot * DT
        th = (th + om * DT + np.pi) % (2 * np.pi) - np.pi
        if st in ("RECOVERED", "SAFE_LIE", "FAILED"):
            break
    print(f"  自动机示例轨迹: {a.history}")

    print("=" * 78)
    print("[2] 均匀量化（PTQ）：bit-width 扫描 vs 恢复成功率/安全结果")
    for b in (2, 3, 4, 6, 8, 16):
        cfg = {g: b for g in ("trunk",) + PHASES}
        r = evaluate_all(policy, cfg, n=60, seed=1000, fallback=False)
        rf = evaluate_all(policy, cfg, n=60, seed=1000, fallback=True)
        print(f"  uniform INT{b:<2d}: rec={r['recovery_rate']:.3f} fail={r['failed_rate']:.3f} "
              f"time={r['mean_time']:.3f}s risk={r['risk']:.3f} | +fb safe_outcome={rf['safe_outcome_rate']:.3f} "
              f"risk={rf['risk']:.3f}")
    err_curves = error_sensitivity_curves(policy)
    rec_curves = recovery_sensitivity_curves(policy)
    print("  单组量化校准动作 RMSE / 闭环恢复率（其余组 FP32）:")
    for g in GROUP_COSTS:
        s1 = " ".join(f"b{b}={err_curves[g][b]:.2f}" for b in BUDGET_OPTS)
        s2 = " ".join(f"b{b}={rec_curves[g][b][0]:.2f}" for b in BUDGET_OPTS)
        print(f"    {g:5s}: RMSE[{s1}]  rec[{s2}]")

    print("=" * 78)
    print("[3] 闭环敏感度引导混合精度 vs 同预算均匀量化（留出种子 4242）")
    for mean_budget in (2.5, 3.0, 4.0):
        alloc = allocate_bits_closed_loop(policy, mean_budget, err_curves, rec_curves)
        cfg = alloc["cfg"]
        if alloc["proactive_safe_lie"]:
            r_safe = simulate_recovery(policy, cfg, n=90, seed=4242, fall_type="slip",
                                       fallback=True, force_safe_lie=True)
            print(f"  budget={mean_budget:.1f} -> 不可行（最小可靠配置 {alloc['min_cfg']} "
                  f"需 {alloc['avg_bits']:.2f} bits/param > 预算）→ 主动 SAFE_LIE")
            print(f"    proactive safe_lie: safe_outcome={r_safe['safe_outcome_rate']:.3f} "
                  f"risk={r_safe['risk']:.3f}")
            continue
        avg_bits = alloc["avg_bits"]
        res_no_fb = evaluate_all(policy, cfg, n=90, seed=4242, fallback=False)
        res_fb = evaluate_all(policy, cfg, n=90, seed=4242, fallback=True)
        ub = int(round(mean_budget))
        ub_cfg = {g: ub for g in ("trunk",) + PHASES}
        uni = evaluate_all(policy, ub_cfg, n=90, seed=4242, fallback=False)
        uni_fb = evaluate_all(policy, ub_cfg, n=90, seed=4242, fallback=True)
        print(f"  budget={mean_budget:.1f} -> mixed {cfg} avg_bits={avg_bits:.2f} "
              f"(min_cfg={alloc['min_cfg']})")
        print(f"    mixed no-fb: rec={res_no_fb['recovery_rate']:.3f} fail={res_no_fb['failed_rate']:.3f} "
              f"time={res_no_fb['mean_time']:.3f}s risk={res_no_fb['risk']:.3f}")
        print(f"    mixed +fb : rec={res_fb['recovery_rate']:.3f} safe={res_fb['safe_lie_rate']:.3f} "
              f"safe_outcome={res_fb['safe_outcome_rate']:.3f} risk={res_fb['risk']:.3f}")
        print(f"    uni INT{ub} no-fb: rec={uni['recovery_rate']:.3f} fail={uni['failed_rate']:.3f} "
              f"time={uni['mean_time']:.3f}s risk={uni['risk']:.3f} | +fb safe_outcome={uni_fb['safe_outcome_rate']:.3f} "
              f"risk={uni_fb['risk']:.3f}")

    print("=" * 78)
    print("[4] 安全监控误差界与按跌倒类型分解（混合精度 vs 均匀 INT3，预算 3 bit）")
    cfg_mix = {"trunk": 3, "brace": 2, "swing": 2, "stand": 3}
    cfg_u3 = {g: 3 for g in ("trunk",) + PHASES}
    for name, cfg in (("FP32", fp_cfg), ("mixed2.82", cfg_mix), ("INT3", cfg_u3)):
        e = quantization_error_by_phase(policy, cfg)
        print(f"  p95 动作误差 {name:10s}: " +
              ", ".join(f"{ph}={e[ph]['p95']:.2f}" for ph in PHASES))
    for name, cfg, fb in (("mixed+fb", cfg_mix, True), ("INT3+fb", cfg_u3, True),
                          ("mixed no-fb", cfg_mix, False), ("INT3 no-fb", cfg_u3, False)):
        res = evaluate_all(policy, cfg, n=60, seed=909, fallback=fb)
        detail = " ".join(f"{ft}:{res['per_fall_type'][ft]['recovery_rate']:.2f}/"
                          f"{res['per_fall_type'][ft]['safe_outcome_rate']:.2f}"
                          for ft in FALL_TYPES)
        print(f"  {name:12s} rec={res['recovery_rate']:.3f} safe_outcome={res['safe_outcome_rate']:.3f} "
              f"risk={res['risk']:.3f} | rec/safe by type: {detail}")
    print("=" * 78)


if __name__ == "__main__":
    demo()
