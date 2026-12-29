from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any
from collections import deque
import numpy as np

# ==================== 基础结构 ====================


@dataclass
class Landmark:
    name: str
    xy: np.ndarray
    map_sigma: float = 0.03


@dataclass
class ChunkSpec:
    name: str
    chunk_type: str
    delta: np.ndarray          # 仿真中的名义位移命令
    clearance: float           # 块级安全净空（米）
    verify_tol: float = 0.22   # 块末端验证容差


@dataclass
class EpisodeConfig:
    gap_sigma: float
    noise_sigma: float = 0.015
    q_pos: float = 0.004
    q_bias: float = 0.0015
    r_obs: float = 0.030
    prior_pos_sigma: float = 0.02
    prior_bias_sigma: float = 0.16
    map_sigma: float = 0.035


@dataclass
class EpisodeResult:
    method: str
    gap_sigma: float
    success: bool
    final_error: float
    max_chunk_error: float
    safety_violations: int
    observations: int
    steps: int
    bias_est_error: float
    verified_chunks: int


# ==================== 地图与任务 ====================

LANDMARKS = [
    Landmark("L0", np.array([0.5, 3.0]), 0.030),
    Landmark("L1", np.array([3.0, 3.6]), 0.045),
    Landmark("L2", np.array([5.8, 2.8]), 0.035),
    Landmark("L3", np.array([5.2, -1.2]), 0.050),
    Landmark("L4", np.array([2.4, -1.5]), 0.040),
    Landmark("L5", np.array([-1.0, 0.8]), 0.030),
    Landmark("L6", np.array([3.0, 0.2]), 0.060),
    Landmark("L7", np.array([7.0, 0.8]), 0.055),
]

CHUNKS = [
    ChunkSpec("chunk_0_approach", "approach", np.array([1.5, 0.2]), 0.34),
    ChunkSpec("chunk_1_align", "approach", np.array([0.8, 0.0]), 0.30),
    ChunkSpec("chunk_2_grasp", "grasp", np.array([0.5, 0.5]), 0.28),
    ChunkSpec("chunk_3_carry", "carry", np.array([1.5, 0.8]), 0.32),
    ChunkSpec("chunk_4_place", "place", np.array([0.6, -0.3]), 0.28),
    ChunkSpec("chunk_5_release", "place", np.array([0.4, 0.5]), 0.26),
]

NOMINAL_WAYPOINTS = [np.zeros(2)]
for _c in CHUNKS:
    NOMINAL_WAYPOINTS.append(NOMINAL_WAYPOINTS[-1] + _c.delta)
FINAL_TARGET = NOMINAL_WAYPOINTS[-1]


# ==================== 带偏差的 Ekf / 位姿图前端 ====================

def _ekf_predict(mu: np.ndarray, P: np.ndarray, cmd: np.ndarray,
                 cfg: EpisodeConfig) -> Tuple[np.ndarray, np.ndarray]:
    """状态 [x, y, b_x, b_y]，运动学：p' = p + cmd + b。"""
    F = np.eye(4)
    F[0, 2] = 1.0
    F[1, 3] = 1.0
    mu_new = mu + np.array([cmd[0] + mu[2], cmd[1] + mu[3], 0.0, 0.0])
    Q = np.diag([cfg.q_pos, cfg.q_pos, cfg.q_bias, cfg.q_bias])
    P_new = F @ P @ F.T + Q
    return mu_new, P_new


def _obs_cov(landmark: Landmark, pred_xy: np.ndarray, cfg: EpisodeConfig) -> np.ndarray:
    dist = float(np.linalg.norm(landmark.xy - pred_xy))
    var = cfg.r_obs ** 2 * (1.0 + (dist / 4.0) ** 2) + landmark.map_sigma ** 2
    return np.eye(2) * var


def _ekf_update(mu: np.ndarray, P: np.ndarray, landmark: Landmark,
                true_pose: np.ndarray, rng: np.random.Generator,
                cfg: EpisodeConfig, noise_override: Optional[float] = None
                ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    pred_xy = mu[:2]
    R = _obs_cov(landmark, pred_xy, cfg)
    if noise_override is not None:
        R = np.eye(2) * (noise_override ** 2)
    z_true = landmark.xy - true_pose
    z_noisy = z_true + rng.normal(0.0, np.sqrt(R[0, 0]), size=2)
    z_hat = landmark.xy - pred_xy
    H = np.zeros((2, 4))
    H[0, 0] = -1.0
    H[1, 1] = -1.0
    S = H @ P @ H.T + R
    K = P @ H.T @ np.linalg.inv(S)
    mu_new = mu + K @ (z_noisy - z_hat)
    P_new = (np.eye(4) - K @ H) @ P
    P_new = 0.5 * (P_new + P_new.T)
    return mu_new, P_new, z_noisy - z_hat


def _info_gain(mu: np.ndarray, P: np.ndarray, landmark: Landmark,
               cfg: EpisodeConfig) -> float:
    """观测该地标对状态协方差的期望迹缩减（主动 SLAM 的 D-最优近似）。"""
    H = np.zeros((2, 4))
    H[0, 0] = -1.0
    H[1, 1] = -1.0
    R = _obs_cov(landmark, mu[:2], cfg)
    S = H @ P @ H.T + R
    P_post = P - P @ H.T @ np.linalg.inv(S) @ H @ P
    return float(np.trace(P) - np.trace(P_post))


# ==================== 仿真到现实的残差 / 一致性校准 ====================

class ConformalResidual:
    """在线收集随机建模残差，给出经验分位数安全半径。"""

    def __init__(self, window: int = 24, quantile: float = 0.90):
        self.window = window
        self.quantile = quantile
        self.buf: deque = deque(maxlen=window)

    def push(self, residual_norm: float) -> None:
        self.buf.append(float(residual_norm))

    def radius(self) -> float:
        if len(self.buf) < 4:
            return 0.0
        return float(np.quantile(np.array(self.buf), self.quantile))

    def reset(self) -> None:
        self.buf.clear()


# ==================== 基线控制器与 SAGE-EMBC ====================

class BaseController:
    name = "base"

    def __init__(self, cfg: EpisodeConfig, rng: np.random.Generator):
        self.cfg = cfg
        self.rng = rng
        self.observations = 0
        self.steps = 0

    def before_chunk(self, chunk: ChunkSpec, true_pose: np.ndarray,
                     target: np.ndarray) -> np.ndarray:
        return chunk.delta.copy()

    def after_chunk(self, chunk: ChunkSpec, true_pose: np.ndarray,
                    target: np.ndarray) -> None:
        pass

    def bias_estimate(self) -> np.ndarray:
        return np.zeros(2)


class OpenLoopController(BaseController):
    """B1：无水位线/无 SLAM不确定性/无 sim2real 校准的端到端盲执行。"""
    name = "B1_open_loop"


class CovarianceOnlyController(BaseController):
    """B2：有 SLAM 位姿协方差但假设仿真无偏差，不估计也不补偿残差。"""
    name = "B2_cov_only"

    def __init__(self, cfg: EpisodeConfig, rng: np.random.Generator):
        super().__init__(cfg, rng)
        self.mu = np.array([0.0, 0.0, 0.0, 0.0])
        self.P = np.diag([cfg.prior_pos_sigma ** 2,
                          cfg.prior_pos_sigma ** 2, 0.0, 0.0])

    def before_chunk(self, chunk: ChunkSpec, true_pose: np.ndarray,
                     target: np.ndarray) -> np.ndarray:
        # 仅按名义命令执行；协方差用于触发观测，但不做偏差补偿/闭环位姿反馈
        self.last_cmd = chunk.delta.copy()
        return self.last_cmd

    def after_chunk(self, chunk: ChunkSpec, true_pose: np.ndarray,
                    target: np.ndarray) -> None:
        self.steps += 1
        self.mu, self.P = _ekf_predict(self.mu, self.P, self.last_cmd, self.cfg)
        # 协方差超阈值才观测；观测只能重置位置，无法纠正真实偏差
        if np.trace(self.P[:2, :2]) > 0.12 ** 2:
            lm = max(LANDMARKS, key=lambda l: _info_gain(self.mu, self.P, l, self.cfg))
            self.mu, self.P, _ = _ekf_update(self.mu, self.P, lm, true_pose, self.rng, self.cfg)
            self.observations += 1


class FixedCalibrationController(BaseController):
    """B3：每个块末固定观测最近地标并做 sim2real 偏差补偿，无主动信息增益。"""
    name = "B3_fixed_calib"

    def __init__(self, cfg: EpisodeConfig, rng: np.random.Generator):
        super().__init__(cfg, rng)
        self.mu = np.array([0.0, 0.0, 0.0, 0.0])
        self.P = np.diag([cfg.prior_pos_sigma ** 2,
                          cfg.prior_pos_sigma ** 2,
                          cfg.prior_bias_sigma ** 2,
                          cfg.prior_bias_sigma ** 2])

    def before_chunk(self, chunk: ChunkSpec, true_pose: np.ndarray,
                     target: np.ndarray) -> np.ndarray:
        self.last_cmd = (target - self.mu[:2]) - self.mu[2:4]
        return self.last_cmd

    def after_chunk(self, chunk: ChunkSpec, true_pose: np.ndarray,
                    target: np.ndarray) -> None:
        self.steps += 1
        self.mu, self.P = _ekf_predict(self.mu, self.P, self.last_cmd, self.cfg)
        lm = min(LANDMARKS, key=lambda l: np.linalg.norm(l.xy - true_pose))
        self.mu, self.P, _ = _ekf_update(self.mu, self.P, lm, true_pose, self.rng, self.cfg)
        self.observations += 1

    def bias_estimate(self) -> np.ndarray:
        return self.mu[2:4].copy()


class SAGEController(BaseController):
    """B4（本方案）：SLAM 不确定性 + 残差校准 + 主动重定位 + 望远镜式验证。"""
    name = "B4_SAGE"

    def __init__(self, cfg: EpisodeConfig, rng: np.random.Generator,
                 max_obs_per_chunk: int = 2):
        super().__init__(cfg, rng)
        self.mu = np.array([0.0, 0.0, 0.0, 0.0])
        self.P = np.diag([cfg.prior_pos_sigma ** 2,
                          cfg.prior_pos_sigma ** 2,
                          cfg.prior_bias_sigma ** 2,
                          cfg.prior_bias_sigma ** 2])
        self.max_obs_per_chunk = max_obs_per_chunk
        self.conformal = ConformalResidual()
        self.last_pred_error = 0.0

    def _budget(self, chunk: ChunkSpec) -> float:
        pose_sigma = float(np.sqrt(np.trace(self.P[:2, :2])))
        bias_sigma = float(np.sqrt(np.trace(self.P[2:4, 2:4])))
        return (2.0 * pose_sigma + 1.0 * bias_sigma
                + self.cfg.map_sigma + self.conformal.radius())

    def before_chunk(self, chunk: ChunkSpec, true_pose: np.ndarray,
                     target: np.ndarray) -> np.ndarray:
        # 块开始前若预测不确定性超过净空预算，先做主动重定位
        self._relocalize_until_safe(chunk, true_pose)
        self.last_cmd = (target - self.mu[:2]) - self.mu[2:4]
        return self.last_cmd

    def after_chunk(self, chunk: ChunkSpec, true_pose: np.ndarray,
                    target: np.ndarray) -> None:
        self.steps += 1
        self.mu, self.P = _ekf_predict(self.mu, self.P, self.last_cmd, self.cfg)
        self._relocalize_until_safe(chunk, true_pose)

    def _relocalize_until_safe(self, chunk: ChunkSpec, true_pose: np.ndarray) -> None:
        k = 0
        while k < self.max_obs_per_chunk and self._budget(chunk) > 0.92 * chunk.clearance:
            # 选信息增益最大且距离适中的地标（主动 SLAM）
            lm = max(LANDMARKS, key=lambda l: _info_gain(self.mu, self.P, l, self.cfg))
            before_trace = float(np.trace(self.P))
            self.mu, self.P, innovation = _ekf_update(
                self.mu, self.P, lm, true_pose, self.rng, self.cfg)
            after_trace = float(np.trace(self.P))
            self.conformal.push(float(np.linalg.norm(innovation)))
            self.observations += 1
            self.steps += 1
            k += 1
            if before_trace - after_trace < 1e-4:
                break

    def bias_estimate(self) -> np.ndarray:
        return self.mu[2:4].copy()


# ==================== 回合执行 ====================

def run_episode(method: str, cfg: EpisodeConfig, seed: int) -> EpisodeResult:
    rng = np.random.default_rng(seed)
    true_pose = np.zeros(2)
    bias_true = rng.normal(0.0, cfg.gap_sigma, size=2)

    if method == "B1_open_loop":
        ctrl: BaseController = OpenLoopController(cfg, rng)
    elif method == "B2_cov_only":
        ctrl = CovarianceOnlyController(cfg, rng)
    elif method == "B3_fixed_calib":
        ctrl = FixedCalibrationController(cfg, rng)
    elif method == "B4_SAGE":
        ctrl = SAGEController(cfg, rng)
    else:
        raise ValueError(method)

    violations = 0
    verified = 0
    max_error = 0.0
    for idx, chunk in enumerate(CHUNKS):
        nominal = NOMINAL_WAYPOINTS[idx + 1]
        cmd = ctrl.before_chunk(chunk, true_pose, nominal)
        true_pose = true_pose + cmd + bias_true + rng.normal(0.0, cfg.noise_sigma, size=2)
        ctrl.after_chunk(chunk, true_pose, nominal)

        err = float(np.linalg.norm(true_pose - nominal))
        max_error = max(max_error, err)
        if err > chunk.clearance:
            violations += 1
        if err <= chunk.verify_tol:
            verified += 1

    final_error = float(np.linalg.norm(true_pose - FINAL_TARGET))
    success = bool(final_error <= 0.22 and violations == 0 and verified == len(CHUNKS))
    bias_err = float(np.linalg.norm(ctrl.bias_estimate() - bias_true))
    return EpisodeResult(
        method=method,
        gap_sigma=cfg.gap_sigma,
        success=success,
        final_error=final_error,
        max_chunk_error=max_error,
        safety_violations=violations,
        observations=ctrl.observations,
        steps=ctrl.steps,
        bias_est_error=bias_err,
        verified_chunks=verified,
    )


# ==================== 实验网格与自检 ====================

def run_grid(n_seeds: int = 40) -> Dict[str, Any]:
    gap_levels = [0.02, 0.06, 0.12]
    methods = ["B1_open_loop", "B2_cov_only", "B3_fixed_calib", "B4_SAGE"]
    summary: Dict[str, Any] = {}
    for gap in gap_levels:
        cfg = EpisodeConfig(gap_sigma=gap)
        for m in methods:
            res = [run_episode(m, cfg, seed=1000 * int(gap * 100) + s)
                   for s in range(n_seeds)]
            summary[(m, gap)] = {
                "success": float(np.mean([r.success for r in res])),
                "final_err": float(np.mean([r.final_error for r in res])),
                "max_err": float(np.mean([r.max_chunk_error for r in res])),
                "viol": float(np.mean([r.safety_violations for r in res])),
                "obs": float(np.mean([r.observations for r in res])),
                "steps": float(np.mean([r.steps for r in res])),
                "bias_err": float(np.mean([r.bias_est_error for r in res])),
            }
    return summary


def demo() -> None:
    print("=" * 78)
    print("SAGE-EMBC 合成自检：SLAM 不确定性 + 仿真到现实残差校准 + 主动重定位")
    print("=" * 78)
    summary = run_grid(n_seeds=60)

    for gap in [0.02, 0.06, 0.12]:
        print(f"\n[Sim-to-Real gap sigma = {gap:.2f} m]")
        print(f"  {'method':<16s} {'success':>8s} {'final_err':>10s} "
              f"{'max_err':>8s} {'viol':>6s} {'obs':>6s} {'steps':>6s} {'bias_err':>9s}")
        for m in ["B1_open_loop", "B2_cov_only", "B3_fixed_calib", "B4_SAGE"]:
            d = summary[(m, gap)]
            print(f"  {m:<16s} {d['success']:8.3f} {d['final_err']:10.3f} "
                  f"{d['max_err']:8.3f} {d['viol']:6.2f} {d['obs']:6.2f} "
                  f"{d['steps']:6.2f} {d['bias_err']:9.3f}")

    print("\n--- 关键消融与机制自检 ---")
    cfg = EpisodeConfig(gap_sigma=0.06)
    base = [run_episode("B4_SAGE", cfg, 1000 + s) for s in range(30)]
    print(f"  SAGE 高偏差档成功率={np.mean([r.success for r in base]):.3f}, "
          f"平均重定位={np.mean([r.observations for r in base]):.2f}, "
          f"最大误差={np.mean([r.max_chunk_error for r in base]):.3f}")
    cfg_hi = EpisodeConfig(gap_sigma=0.12)
    full_hi = [run_episode("B4_SAGE", cfg_hi, 1000 + s) for s in range(30)]
    fixed_hi = [run_episode("B3_fixed_calib", cfg_hi, 1000 + s) for s in range(30)]
    print(f"  gap=0.12: SAGE obs={np.mean([r.observations for r in full_hi]):.2f} "
          f"vs 固定校准 obs={np.mean([r.observations for r in fixed_hi]):.2f}; "
          f"成功率 {np.mean([r.success for r in full_hi]):.3f} "
          f"vs {np.mean([r.success for r in fixed_hi]):.3f}")
    print("=" * 78)


if __name__ == "__main__":
    demo()
