"""SIMCAL-EMBC: 仿真训练 × 传感器标定 的校准感知具身控制器（自检脚本）"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import numpy as np

# ==================== 1. 标定状态与传感器模型 ====================

@dataclass
class CalibrationSpec:
    """传感器标定向量 θ = [dx, dy, Δt]：外参平移偏差(米)与时间偏移(秒)。"""
    extrinsic: np.ndarray = field(default_factory=lambda: np.zeros(2))
    time_offset: float = 0.0
    noise_std: float = 0.010

    def vector(self) -> np.ndarray:
        return np.array([self.extrinsic[0], self.extrinsic[1], self.time_offset], dtype=float)

    @staticmethod
    def from_vector(v: np.ndarray, noise_std: float = 0.010) -> "CalibrationSpec":
        return CalibrationSpec(np.array([v[0], v[1]], dtype=float), float(v[2]), noise_std)


class CameraSensorModel:
    """h(x, θ) = x + extrinsic + v · time_offset + ε，时间偏移与速度耦合。"""

    def __init__(self, noise_std: float = 0.010):
        self.noise_std = noise_std

    def observe(self, true_pos: np.ndarray, velocity: np.ndarray,
                theta: CalibrationSpec, rng: np.random.Generator) -> np.ndarray:
        offset = theta.extrinsic + velocity * theta.time_offset
        return true_pos + offset + rng.normal(0.0, self.noise_std, size=2)

    def residual(self, observed: np.ndarray, true_pos: np.ndarray) -> np.ndarray:
        return observed - true_pos


# ==================== 2. 在线标定估计器（KF + 漂移门控） ====================

class SensorCalibrationKF:
    """对 θ=[dx,dy,Δt] 做线性卡尔曼更新：r = H(velocity)·θ + ε。

    P 的后验协方差直接给出标定不确定度，用于安全边际与块长膨胀。
    """
    def __init__(self, prior_mu: Optional[np.ndarray] = None,
                 prior_cov: Optional[np.ndarray] = None,
                 noise_std: float = 0.010,
                 mahalanobis_gate: float = 9.0,
                 p_inflate: float = 25.0):
        self.mu = np.zeros(3) if prior_mu is None else np.asarray(prior_mu, float).copy()
        self.P = np.diag([1e-4, 1e-4, 1e-6]) if prior_cov is None else np.asarray(prior_cov, float).copy()
        self.R = np.eye(2) * (noise_std ** 2)
        self.gate = mahalanobis_gate
        self.p_inflate = p_inflate
        self.last_innovation_z2 = 0.0
        self.drift_events = 0
        self.updates = 0

    @staticmethod
    def _H(velocity: np.ndarray) -> np.ndarray:
        return np.array([[1.0, 0.0, velocity[0]],
                         [0.0, 1.0, velocity[1]]])

    def predict_cov(self, velocity: np.ndarray) -> np.ndarray:
        H = self._H(velocity)
        return H @ self.P @ H.T

    def innovation_z2(self, velocity: np.ndarray, residual: np.ndarray) -> float:
        H = self._H(velocity)
        innov = residual - H @ self.mu
        S = H @ self.P @ H.T + self.R
        return float(innov @ np.linalg.solve(S, innov))

    def update(self, velocity: np.ndarray, residual: np.ndarray,
               allow_inflate: bool = True) -> bool:
        """返回是否检测到标定漂移（触发重标定）。"""
        H = self._H(velocity)
        z2 = self.innovation_z2(velocity, residual)
        self.last_innovation_z2 = z2
        drift = False
        if z2 > self.gate and allow_inflate:
            self.P = self.P * self.p_inflate
            self.drift_events += 1
            drift = True
        S = H @ self.P @ H.T + self.R
        K = self.P @ H.T @ np.linalg.inv(S)
        self.mu = self.mu + K @ (residual - H @ self.mu)
        self.P = (np.eye(3) - K @ H) @ self.P
        self.P = 0.5 * (self.P + self.P.T)
        self.updates += 1
        return drift

    def uncertainty(self, speed_ref: float) -> float:
        """空间+时间标定不确定度 u_cal = σ_xy + v·σ_t。"""
        sigma_xy = float(np.sqrt(max(1e-12, np.trace(self.P[:2, :2]))))
        sigma_t = float(np.sqrt(max(1e-12, self.P[2, 2])))
        return sigma_xy + speed_ref * sigma_t

    def expected_info_gain(self, velocity: np.ndarray) -> float:
        H = self._H(velocity)
        S = H @ self.P @ H.T + self.R
        K = self.P @ H.T @ np.linalg.inv(S)
        P_new = (np.eye(3) - K @ H) @ self.P
        det_old = max(1e-18, np.linalg.det(self.P))
        det_new = max(1e-18, np.linalg.det(P_new))
        return float(max(0.0, 0.5 * np.log(det_old / det_new)))

    def spec(self, noise_std: float = 0.010) -> CalibrationSpec:
        return CalibrationSpec.from_vector(self.mu, noise_std)


# ==================== 3. 标定不确定度 -> 安全边际/块长/选材 ====================

@dataclass
class Affect:
    label: str = "calm"
    confidence: float = 0.8

    @property
    def margin_boost(self) -> float:
        return {"calm": 0.05, "anxious": 0.18, "excited": 0.08, "fatigued": 0.12}[self.label]

    @property
    def speed_cap(self) -> float:
        return {"calm": 1.0, "anxious": 0.55, "excited": 1.1, "fatigued": 0.7}[self.label]


def calibration_margin(u_cal: float, affect: Affect,
                       margin_base: float = 0.15,
                       kappa_cal: float = 0.60) -> float:
    """margin_req(p, u_cal) = margin_base + margin_boost(p) + κ·u_cal。"""
    return margin_base + affect.margin_boost + kappa_cal * u_cal


def calibration_aware_horizon(u_cal: float, latency: float = 0.05,
                              affect: Optional[Affect] = None,
                              alpha: float = 0.04, beta: float = 0.25,
                              h_min: float = 0.05, h_max: float = 0.6) -> float:
    """H* = sqrt(α(1+L)/β) 裁剪整定；高标定不确定度时压缩块长。"""
    affect = affect or Affect()
    H = float(np.sqrt(alpha * (1.0 + latency) / beta))
    cap = h_max * affect.speed_cap * (1.0 - 0.5 * min(1.0, u_cal))
    return float(np.clip(H, h_min, max(h_min, cap)))


def calibration_aware_speed(margin: float, v_max: float = 1.2,
                            c_margin: float = 1.2, v_min: float = 0.1) -> float:
    return float(v_max * np.clip(1.0 - c_margin * margin, v_min, 1.0))


# ==================== 4. 仿真训练：标定域随机化与 Sim2Real 界 ====================

class SimulationCalibrationRandomizer:
    """在仿真训练中随机化 θ，并对训练策略做校准条件化。

    采样范围: 外参 ∈ [-ext_range, ext_range]^2，时间偏移 ∈ [-dt_range, dt_range]。
    """
    def __init__(self, ext_range: float = 0.10, dt_range: float = 0.06,
                 noise_range: Tuple[float, float] = (0.005, 0.02)):
        self.ext_range = ext_range
        self.dt_range = dt_range
        self.noise_range = noise_range

    def sample(self, rng: np.random.Generator) -> CalibrationSpec:
        ext = rng.uniform(-self.ext_range, self.ext_range, size=2)
        dt = float(rng.uniform(-self.dt_range, self.dt_range))
        noise = float(rng.uniform(*self.noise_range))
        return CalibrationSpec(ext, dt, noise)

    def prior_cov(self) -> np.ndarray:
        """与均匀随机化匹配的保守先验协方差（区间半宽²/3）。"""
        v_ext = (self.ext_range ** 2) / 3.0
        v_dt = (self.dt_range ** 2) / 3.0
        return np.diag([v_ext, v_ext, v_dt])


def sim2real_gap_bound(lipschitz: float, theta_sim: np.ndarray,
                       theta_real: np.ndarray) -> float:
    """|J_sim - J_real| ≤ L·||θ_sim - θ_real||（一阶 Lipschitz 上界）。"""
    return float(lipschitz * np.linalg.norm(theta_sim - theta_real))


# ==================== 5. 主动标定决策 ====================

@dataclass
class CalibrationDecision:
    kind: str          # CALIBRATE / ACT / WAIT / HOLD
    utility: float = 0.0
    info_gain: float = 0.0
    margin_req: float = 0.0
    u_cal: float = 0.0


class ActiveCalibrationPolicy:
    """按信息增益/时间成本决定是否主动标定；不确定度过高时强制归位。"""
    def __init__(self, affect: Affect, probe_cost: float = 0.06,
                 u_cal_thresh: float = 0.18, info_weight: float = 4.0,
                 margin_base: float = 0.15, kappa_cal: float = 0.60,
                 v_probe: float = 0.6):
        self.affect = affect
        self.probe_cost = probe_cost
        self.u_cal_thresh = u_cal_thresh
        self.info_weight = info_weight
        self.margin_base = margin_base
        self.kappa_cal = kappa_cal
        self.v_probe = v_probe

    def evaluate(self, kf: SensorCalibrationKF,
                 speed_ref: float = 0.6) -> CalibrationDecision:
        u_cal = kf.uncertainty(speed_ref)
        margin = calibration_margin(u_cal, self.affect,
                                    self.margin_base, self.kappa_cal)
        info = kf.expected_info_gain(np.array([self.v_probe, 0.0]))
        cal_utility = self.info_weight * info / max(1e-3, self.probe_cost) * 0.05
        if u_cal > self.u_cal_thresh:
            return CalibrationDecision("CALIBRATE", cal_utility, info, margin, u_cal)
        if u_cal > 0.5 * self.u_cal_thresh and cal_utility > 0.25:
            return CalibrationDecision("CALIBRATE", cal_utility, info, margin, u_cal)
        if margin > 0.95:
            return CalibrationDecision("HOLD", cal_utility, info, margin, u_cal)
        return CalibrationDecision("ACT", cal_utility, info, margin, u_cal)


# ==================== 6. 合成自检 ====================

def demo_calibration_convergence() -> None:
    print("=" * 72)
    print("[Demo 1] 在线标定：KF 从 0 先验收敛到真实外参+时间偏移")
    rng = np.random.default_rng(7)
    theta_true = CalibrationSpec(np.array([0.12, -0.08]), 0.080)
    sensor = CameraSensorModel(noise_std=0.010)
    kf = SensorCalibrationKF(prior_mu=np.zeros(3),
                             prior_cov=np.diag([0.05, 0.05, 0.01]),
                             noise_std=0.010)
    u0 = kf.uncertainty(0.6)
    for k in range(30):
        v = rng.uniform(-0.6, 0.6, size=2)
        true_pos = np.zeros(2)
        z = sensor.observe(true_pos, v, theta_true, rng)
        r = sensor.residual(z, true_pos)
        kf.update(v, r)
    err = np.abs(kf.mu - theta_true.vector())
    u1 = kf.uncertainty(0.6)
    print(f"  true θ = {np.round(theta_true.vector(), 4)}")
    print(f"  est  θ = {np.round(kf.mu, 4)}  |err| = {np.round(err, 4)}")
    print(f"  u_cal: {u0:.3f} -> {u1:.3f} (30 次观测)")
    print(f"  drift_events = {kf.drift_events}")


def demo_uncertainty_propagation() -> None:
    print("=" * 72)
    print("[Demo 2] 标定不确定度 -> 安全边际/块长/速度挡位")
    affect = Affect("anxious", 0.8)
    rows = []
    for name, P in [("未标定", np.diag([0.05, 0.05, 0.01])),
                    ("部分标定", np.diag([0.005, 0.005, 0.002])),
                    ("已标定", np.diag([0.0002, 0.0002, 0.00005]))]:
        kf = SensorCalibrationKF(prior_cov=P)
        u = kf.uncertainty(0.6)
        m = calibration_margin(u, affect)
        H = calibration_aware_horizon(u, 0.05, affect)
        v = calibration_aware_speed(m)
        rows.append((name, u, m, H, v))
    print(f"  {'阶段':<8s} {'u_cal':>7s} {'margin':>8s} {'H*(s)':>7s} {'v_max(m/s)':>11s}")
    for name, u, m, H, v in rows:
        print(f"  {name:<8s} {u:7.3f} {m:8.3f} {H:7.3f} {v:11.3f}")


def demo_active_calibration_under_drift() -> None:
    print("=" * 72)
    print("[Demo 3] 标定漂移检测与主动重标定")
    rng = np.random.default_rng(11)
    sensor = CameraSensorModel(noise_std=0.010)
    kf = SensorCalibrationKF(prior_mu=np.array([0.12, -0.08, 0.08]),
                             prior_cov=np.diag([1e-4, 1e-4, 1e-6]),
                             noise_std=0.010)
    policy = ActiveCalibrationPolicy(Affect("calm", 0.8))
    # 稳态标定
    for _ in range(10):
        v = rng.uniform(-0.5, 0.5, size=2)
        z = sensor.observe(np.zeros(2), v,
                           CalibrationSpec(np.array([0.12, -0.08]), 0.08), rng)
        kf.update(v, z)
    d_before = policy.evaluate(kf)
    # 突发漂移：外参 +0.09m、时间偏移 +0.05s
    theta_drift = CalibrationSpec(np.array([0.21, -0.03]), 0.13)
    drift_steps = 0
    for k in range(12):
        v = rng.uniform(-0.6, 0.6, size=2)
        z = sensor.observe(np.zeros(2), v, theta_drift, rng)
        if kf.update(v, z):
            drift_steps += 1
        d = policy.evaluate(kf)
    err_after = np.abs(kf.mu - theta_drift.vector())
    print(f"  漂移前决策={d_before.kind} u_cal={d_before.u_cal:.3f}")
    print(f"  检测到漂移次数={drift_steps}，共触发 {kf.drift_events} 次协方差膨胀")
    print(f"  重标定后 |θ_err|={np.round(err_after, 4)}，最终决策={d.kind} u_cal={d.u_cal:.3f}")


def run_episode_calibrated(theta_true: CalibrationSpec, regime: str,
                           rng: np.random.Generator,
                           n_probes: int = 4, probe_time: float = 0.02,
                           distance: float = 1.0, deadline: float = 1.40,
                           v_max: float = 1.2, e_tol: float = 0.095) -> Dict[str, float]:
    sensor = CameraSensorModel(noise_std=0.010)
    affect = Affect("calm", 0.8)
    policy = ActiveCalibrationPolicy(affect)
    if regime == "nominal":
        kf = SensorCalibrationKF(prior_mu=np.zeros(3),
                                 prior_cov=np.diag([1e-4, 1e-4, 1e-6]),
                                 noise_std=0.010)
        online = False
    elif regime == "DR":
        rnd = SimulationCalibrationRandomizer(ext_range=0.18, dt_range=0.12)
        kf = SensorCalibrationKF(prior_mu=np.zeros(3),
                                 prior_cov=rnd.prior_cov(),
                                 noise_std=0.010)
        online = False
    elif regime == "DR+online":
        rnd = SimulationCalibrationRandomizer(ext_range=0.18, dt_range=0.12)
        kf = SensorCalibrationKF(prior_mu=np.zeros(3),
                                 prior_cov=rnd.prior_cov(),
                                 noise_std=0.010)
        online = True
    elif regime == "nominal+online":
        kf = SensorCalibrationKF(prior_mu=np.zeros(3),
                                 prior_cov=np.diag([1e-4, 1e-4, 1e-6]),
                                 noise_std=0.010)
        online = True
    elif regime == "oracle":
        kf = SensorCalibrationKF(prior_mu=theta_true.vector(),
                                 prior_cov=np.diag([1e-6, 1e-6, 1e-8]),
                                 noise_std=0.010)
        online = False
    else:
        raise ValueError(regime)

    elapsed = 0.0
    if online:
        for _ in range(n_probes):
            v_probe = rng.uniform(-0.8, 0.8, size=2)
            z = sensor.observe(np.zeros(2), v_probe, theta_true, rng)
            kf.update(v_probe, z)
            elapsed += probe_time
    u = kf.uncertainty(0.6)
    margin = calibration_margin(u, affect)
    v = calibration_aware_speed(margin, v_max)
    travel_time = distance / max(v, 1e-6)
    elapsed += travel_time
    dt_err = abs(theta_true.time_offset - kf.mu[2])
    ext_err = float(np.linalg.norm(theta_true.extrinsic - kf.mu[:2]))
    actual_error = ext_err + v * dt_err + 0.5 * sensor.noise_std
    safety_ok = actual_error <= e_tol
    deadline_ok = elapsed <= deadline
    return {
        "success": float(safety_ok and deadline_ok),
        "safety_ok": float(safety_ok),
        "deadline_ok": float(deadline_ok),
        "actual_error": actual_error,
        "elapsed": elapsed,
        "u_cal": u,
        "margin": margin,
        "speed": v,
        "ext_err": ext_err,
        "dt_err": dt_err,
    }


def demo_sim2real_benchmark() -> None:
    print("=" * 72)
    print("[Demo 4] 仿真训练 × 在线标定：跨标定偏移的 Sim2Real 成功率")
    rng = np.random.default_rng(123)
    regimes = ["nominal", "DR", "nominal+online", "DR+online", "oracle"]
    n_episodes = 300
    shifts = [0.0, 0.04, 0.08, 0.12]
    results = {r: {s: [] for s in shifts} for r in regimes}
    for s in shifts:
        for ep in range(n_episodes):
            # 真实标定偏移：外参方向随机，幅度 s；时间偏移与幅度成比例
            ang = rng.uniform(0, 2 * np.pi)
            ext = np.array([np.cos(ang), np.sin(ang)]) * s
            dt = rng.uniform(-1.0, 1.0) * (0.5 * s)
            theta = CalibrationSpec(ext, float(dt))
            for r in regimes:
                res = run_episode_calibrated(theta, r, rng)
                results[r][s].append(res)
    header = "  regime          " + "".join([f"  s={s:.2f}" for s in shifts])
    print(header)
    for r in regimes:
        line = f"  {r:<16s}"
        for s in shifts:
            arr = results[r][s]
            line += f"  {np.mean([x['success'] for x in arr]):.3f}"
        print(line)
    print("\n  分解指标 (s=0.08):")
    for r in regimes:
        arr = results[r][0.08]
        print(f"  {r:<16s} safety_ok={np.mean([x['safety_ok'] for x in arr]):.3f} "
              f"deadline_ok={np.mean([x['deadline_ok'] for x in arr]):.3f} "
              f"err={np.mean([x['actual_error'] for x in arr]):.3f} "
              f"elapsed={np.mean([x['elapsed'] for x in arr]):.2f}s")


def demo_theoretical_bound() -> None:
    print("=" * 72)
    print("[Demo 5] Sim2Real 一阶 Lipschitz 界与随机化覆盖")
    gap = np.array([0.0, 0.04, 0.08, 0.12, 0.20])
    old = SimulationCalibrationRandomizer(ext_range=0.04, dt_range=0.02)
    new = SimulationCalibrationRandomizer(ext_range=0.12, dt_range=0.08)
    L = 0.6
    print("  shift(m)  gap_bound   nominal_cov   randomized_cov")
    for g in gap:
        theta_sim = np.zeros(3)
        theta_real = np.array([g, 0.0, -0.5 * g])
        print(f"  {g:8.2f}  {sim2real_gap_bound(L, theta_sim, theta_real):9.3f}"
              f"  {np.trace(old.prior_cov()):11.4f}"
              f"  {np.trace(new.prior_cov()):14.4f}")


if __name__ == "__main__":
    demo_calibration_convergence()
    demo_uncertainty_propagation()
    demo_active_calibration_under_drift()
    demo_sim2real_benchmark()
    demo_theoretical_bound()
