"""HC-VLM-EMBC: Hand-eye Calibration-aware Multimodal-LLM Embodied Controller.

Runnable prototype for the idea:
  - SE(3) hand-eye calibration AX=XB (Gauss-Newton on the Lie group)
  - Fisher-information covariance and observability diagnostics
  - Calibration-uncertainty propagation through MLLM 2D+depth grounding
  - CUSUM drift detection + robust (Huber-IRLS) online calibration update
  - Active calibration pose selection (D-optimal) vs random selection
  - Calibration-aware action gating experiment against static baselines
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np


# ============================================================
# 1. SE(3) Lie-group utilities (right perturbation convention)
# ============================================================

def skew(w: np.ndarray) -> np.ndarray:
    return np.array([[0.0, -w[2], w[1]],
                     [w[2], 0.0, -w[0]],
                     [-w[1], w[0], 0.0]])


def so3_exp(w: np.ndarray) -> np.ndarray:
    theta = float(np.linalg.norm(w))
    W = skew(w)
    if theta < 1e-9:
        return np.eye(3) + W + 0.5 * W @ W
    K = W / theta
    return np.eye(3) + np.sin(theta) * K + (1.0 - np.cos(theta)) * (K @ K)


def so3_log(R: np.ndarray) -> np.ndarray:
    cos_t = np.clip((np.trace(R) - 1.0) / 2.0, -1.0, 1.0)
    theta = float(np.arccos(cos_t))
    if theta < 1e-9:
        return 0.5 * np.array([R[2, 1] - R[1, 2],
                               R[0, 2] - R[2, 0],
                               R[1, 0] - R[0, 1]])
    if abs(np.pi - theta) < 1e-6:
        A = (R + np.eye(3)) / 2.0
        axis = np.sqrt(np.clip(np.diag(A), 0.0, None))
        idx = int(np.argmax(axis))
        if axis[idx] > 1e-9:
            axis = A[:, idx] / axis[idx]
        axis = axis / (np.linalg.norm(axis) + 1e-12)
        return theta * axis
    W = (R - R.T) / (2.0 * np.sin(theta))
    return theta * np.array([W[2, 1], W[0, 2], W[1, 0]])


def se3_exp(xi: np.ndarray) -> np.ndarray:
    """xi = [omega(3), v(3)] -> 4x4 homogeneous transform."""
    w, v = xi[:3], xi[3:]
    theta = float(np.linalg.norm(w))
    W = skew(w)
    if theta < 1e-9:
        R = np.eye(3) + W + 0.5 * W @ W
        V = np.eye(3) + 0.5 * W + (1.0 / 6.0) * W @ W
    else:
        K = W / theta
        R = np.eye(3) + np.sin(theta) * K + (1.0 - np.cos(theta)) * (K @ K)
        V = (np.eye(3) + ((1.0 - np.cos(theta)) / theta) * K
             + ((theta - np.sin(theta)) / theta) * (K @ K))
    T = np.eye(4)
    T[:3, :3] = R
    T[:3, 3] = V @ v
    return T


def se3_log(T: np.ndarray) -> np.ndarray:
    R, t = T[:3, :3], T[:3, 3]
    w = so3_log(R)
    theta = float(np.linalg.norm(w))
    W = skew(w)
    if theta < 1e-9:
        V_inv = np.eye(3) - 0.5 * W + (1.0 / 12.0) * W @ W
    else:
        K = W / theta
        half = (1.0 / theta) * (1.0 / np.tan(theta / 2.0)) if abs(theta - np.pi) > 1e-4 else 0.0
        V_inv = np.eye(3) - 0.5 * W + (1.0 - half) * (K @ K)
    return np.concatenate([w, V_inv @ t])


def inv(T: np.ndarray) -> np.ndarray:
    R = T[:3, :3]
    out = np.eye(4)
    out[:3, :3] = R.T
    out[:3, 3] = -R.T @ T[:3, 3]
    return out


def compose(*Ts: np.ndarray) -> np.ndarray:
    out = np.eye(4)
    for T in Ts:
        out = out @ T
    return out


def transform_points(T: np.ndarray, P: np.ndarray) -> np.ndarray:
    P = np.atleast_2d(P)
    return (T[:3, :3] @ P.T).T + T[:3, 3]


def random_se3(rng: np.random.Generator,
               rot_scale: float = 0.6,
               trans_scale: float = 0.35) -> np.ndarray:
    w = rng.normal(0.0, rot_scale / np.sqrt(3.0), 3)
    t = rng.normal(0.0, trans_scale / np.sqrt(3.0), 3)
    T = np.eye(4)
    T[:3, :3] = so3_exp(w)
    T[:3, 3] = t
    return T


def pose_errors(X_est: np.ndarray, X_true: np.ndarray) -> Tuple[float, float]:
    delta = se3_log(compose(inv(X_true), X_est))
    rot_deg = float(np.degrees(np.linalg.norm(delta[:3])))
    trans_mm = float(1000.0 * np.linalg.norm(delta[3:]))
    return rot_deg, trans_mm


# ============================================================
# 2. AX=XB calibration: Gauss-Newton + Fisher information
# ============================================================

def axxb_residuals(X: np.ndarray,
                   pairs: Sequence[Tuple[np.ndarray, np.ndarray]]) -> np.ndarray:
    res = []
    for A, B in pairs:
        err = compose(compose(A, X), inv(compose(X, B)))
        res.append(se3_log(err))
    return np.concatenate(res) if res else np.zeros(0)


def axxb_jacobian(X: np.ndarray,
                  pairs: Sequence[Tuple[np.ndarray, np.ndarray]],
                  eps: float = 1e-6) -> np.ndarray:
    r0 = axxb_residuals(X, pairs)
    J = np.zeros((r0.size, 6))
    for j in range(6):
        d = np.zeros(6)
        d[j] = eps
        rj = axxb_residuals(compose(X, se3_exp(d)), pairs)
        J[:, j] = (rj - r0) / eps
    return J


def calibrate_axxb(pairs: Sequence[Tuple[np.ndarray, np.ndarray]],
                   X0: np.ndarray,
                   sigma_obs: float = 0.003,
                   huber_delta: Optional[float] = None,
                   iters: int = 25) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Gauss-Newton (optionally Huber-IRLS) on SE(3).

    Returns X_hat, Sigma_X (6x6 right-perturbation covariance), J.
    """
    X = X0.copy()
    for _ in range(iters):
        r = axxb_residuals(X, pairs)
        J = axxb_jacobian(X, pairs)
        if huber_delta is None:
            w = np.ones(len(pairs))
        else:
            norms = np.linalg.norm(r.reshape(-1, 6), axis=1)
            w = np.minimum(1.0, huber_delta / np.maximum(norms, 1e-12))
        W = np.repeat(w, 6)
        H = J.T @ (W[:, None] * J) + 1e-9 * np.eye(6)
        g = J.T @ (W * r)
        delta = -np.linalg.solve(H, g)
        X = compose(X, se3_exp(delta))
        if np.linalg.norm(delta) < 1e-10:
            break
    r = axxb_residuals(X, pairs)
    J = axxb_jacobian(X, pairs)
    if huber_delta is not None:
        norms = np.linalg.norm(r.reshape(-1, 6), axis=1)
        w = np.minimum(1.0, huber_delta / np.maximum(norms, 1e-12))
        W = np.repeat(w, 6)
    else:
        W = np.ones(len(r))
    info = (J.T @ (W[:, None] * J)) / (sigma_obs ** 2)
    Sigma = np.linalg.inv(info + 1e-12 * np.eye(6))
    return X, Sigma, J


def observability(J: np.ndarray) -> Dict[str, float]:
    s = np.linalg.svd(J, compute_uv=False)
    return {
        "rank": int(np.sum(s > 1e-6 * max(1.0, s[0]))),
        "sigma_min": float(s[-1]),
        "sigma_max": float(s[0]),
        "condition": float(s[0] / max(s[-1], 1e-12)),
    }


def make_pairs(poses: Sequence[np.ndarray], X_gt: np.ndarray,
               rng: np.random.Generator, sigma_obs: float = 0.003,
               outlier_frac: float = 0.0,
               outlier_scale: float = 15.0,
               n_pairs: Optional[int] = None) -> List[Tuple[np.ndarray, np.ndarray]]:
    """Generate relative-motion pairs A_ij = T_j^{-1} T_i, B_ij = X^{-1} A X + noise."""
    all_pairs = []
    n = len(poses)
    i = 0
    j = 1
    while len(all_pairs) < (n_pairs if n_pairs is not None else n - 1):
        if j >= n:
            break
        A = compose(inv(poses[j]), poses[i])
        B_true = compose(compose(inv(X_gt), A), X_gt)
        B = compose(B_true, se3_exp(rng.normal(0.0, sigma_obs, 6)))
        if outlier_frac > 0.0 and rng.random() < outlier_frac:
            B = compose(B, se3_exp(rng.normal(0.0, outlier_scale * sigma_obs, 6)))
        all_pairs.append((A, B))
        i += 1
        j += 1
        if j >= n:
            i += 1
            j = i + 1
    return all_pairs


# ============================================================
# 3. Calibration-aware MLLM grounding uncertainty propagation
# ============================================================

def pixel_to_ray(u: np.ndarray, K: np.ndarray) -> np.ndarray:
    return inv_se3_ray = np.linalg.inv(K) @ np.array([u[0], u[1], 1.0])


@dataclass
class GroundingResult:
    p_hat: np.ndarray
    Sigma: np.ndarray
    J_cal: np.ndarray
    radius95: float
    observed_pixel: np.ndarray
    observed_depth: float


def project_target(P_base: np.ndarray, T_ee: np.ndarray, X_true: np.ndarray,
                   K: np.ndarray, rng: np.random.Generator,
                   sigma_px: float = 1.5,
                   sigma_depth: float = 0.004) -> Tuple[np.ndarray, float]:
    C = compose(T_ee, X_true)
    p_cam = transform_points(inv(C), P_base)[0]
    u = K @ (p_cam / p_cam[2])
    u_obs = u[:2] + rng.normal(0.0, sigma_px, 2)
    d_obs = p_cam[2] + rng.normal(0.0, sigma_depth)
    return u_obs, float(d_obs)


def lift_grounding(u_obs: np.ndarray, d_obs: float, T_ee: np.ndarray,
                   X: np.ndarray, Sigma_X: np.ndarray, K: np.ndarray,
                   sigma_px: float = 1.5, sigma_depth: float = 0.004
                   ) -> GroundingResult:
    """Lift MLLM 2D pixel + depth to base-frame 3D belief and propagate covariance."""
    ray = np.linalg.inv(K) @ np.array([u_obs[0], u_obs[1], 1.0])
    p_cam = d_obs * ray
    T_cam = compose(T_ee, X)

    def p_from_X(Xp: np.ndarray) -> np.ndarray:
        return transform_points(compose(T_ee, Xp), p_cam)[0]

    def p_from_u_d(u: np.ndarray, d: float) -> np.ndarray:
        r = np.linalg.inv(K) @ np.array([u[0], u[1], 1.0])
        return transform_points(T_cam, d * r)[0]

    p_hat = p_from_X(X)
    eps = 1e-6
    J_cal = np.zeros((3, 6))
    for j in range(6):
        d = np.zeros(6)
        d[j] = eps
        J_cal[:, j] = (p_from_X(compose(X, se3_exp(d))) - p_hat) / eps
    J_px = np.zeros((3, 2))
    for j in range(2):
        du = np.zeros(2)
        du[j] = eps
        J_px[:, j] = (p_from_u_d(u_obs + du, d_obs) - p_hat) / eps
    J_d = (p_from_u_d(u_obs, d_obs + eps) - p_hat) / eps
    Sigma = (J_cal @ Sigma_X @ J_cal.T
             + sigma_px ** 2 * (J_px @ J_px.T)
             + sigma_depth ** 2 * np.outer(J_d, J_d))
    eig = np.linalg.eigvalsh(Sigma)
    radius95 = float(np.sqrt(max(eig[-1], 1e-16) * 7.815))  # chi2_3(0.95)=7.815
    return GroundingResult(p_hat, Sigma, J_cal, radius95, u_obs.copy(), d_obs)


# ============================================================
# 4. Drift detection (CUSUM) + robust online calibration
# ============================================================

class CalibrationBelief:
    def __init__(self, X: np.ndarray, Sigma: np.ndarray,
                 sigma_obs: float = 0.003,
                 cusum_k: float = 1.5, cusum_h: float = 7.0):
        self.X = X.copy()
        self.Sigma = Sigma.copy()
        self.sigma_obs = sigma_obs
        self.cusum = 0.0
        self.cusum_k = cusum_k
        self.cusum_h = cusum_h
        self.buffer: List[Tuple[np.ndarray, np.ndarray]] = []
        self.last_alarm_step: Optional[int] = None
        self.step_idx = 0

    def innovation(self, A: np.ndarray, B: np.ndarray) -> np.ndarray:
        return se3_log(compose(compose(A, self.X), inv(compose(self.X, B))))

    def observe(self, A: np.ndarray, B: np.ndarray,
                window: int = 12, huber_delta: float = 4.0
                ) -> Tuple[bool, float]:
        """Return (alarm, standardized innovation)."""
        self.step_idx += 1
        e = self.innovation(A, B)
        s_norm = float(np.linalg.norm(e) / (self.sigma_obs * np.sqrt(6.0)))
        self.cusum = max(0.0, self.cusum + s_norm - self.cusum_k)
        self.buffer.append((A, B))
        if len(self.buffer) > window:
            self.buffer.pop(0)
        alarm = self.cusum > self.cusum_h
        if alarm:
            self.recalibrate(huber_delta=huber_delta)
            self.cusum = 0.0
            self.last_alarm_step = self.step_idx
        return alarm, s_norm

    def recalibrate(self, huber_delta: Optional[float] = 4.0,
                    iters: int = 15) -> None:
        if len(self.buffer) < 4:
            return
        X_new, S_new, _ = calibrate_axxb(
            self.buffer, self.X, self.sigma_obs,
            huber_delta=huber_delta, iters=iters)
        self.X = X_new
        self.Sigma = S_new


# ============================================================
# 5. Active calibration pose selection (D-optimal)
# ============================================================

def pair_info_matrix(A: np.ndarray, X: np.ndarray,
                     sigma_obs: float = 0.003) -> np.ndarray:
    B = compose(compose(inv(X), A), X)
    J = axxb_jacobian(X, [(A, B)])
    return (J.T @ J) / (sigma_obs ** 2)


def select_active_poses(X: np.ndarray, Sigma: np.ndarray,
                        candidate_poses: Sequence[np.ndarray],
                        reference_pose: np.ndarray,
                        n_select: int = 6,
                        sigma_obs: float = 0.003) -> np.ndarray:
    """Greedy D-optimal pose selection for eye-in-hand hand-eye calibration."""
    prior_info = np.linalg.inv(Sigma)
    info = prior_info.copy()
    chosen: List[int] = []
    available = list(range(len(candidate_poses)))
    for _ in range(n_select):
        best_idx, best_score = None, -np.inf
        for idx in available:
            A = compose(inv(candidate_poses[idx]), reference_pose)
            F = pair_info_matrix(A, X, sigma_obs)
            score = np.linalg.slogdet(info + F)[1]
            if score > best_score:
                best_score, best_idx = score, idx
        chosen.append(best_idx)
        available.remove(best_idx)
        A = compose(inv(candidate_poses[best_idx]), reference_pose)
        info += pair_info_matrix(A, X, sigma_obs)
    return np.array(chosen, dtype=int)


# ============================================================
# 6. Experiments
# ============================================================

def build_scene(seed: int = 7) -> Dict[str, object]:
    rng = np.random.default_rng(seed)
    X_gt = np.eye(4)
    X_gt[:3, :3] = so3_exp(np.array([0.10, -0.18, 0.35]))
    X_gt[:3, 3] = np.array([0.055, -0.030, 0.090])
    poses = [random_se3(rng, rot_scale=0.9, trans_scale=0.5) for _ in range(60)]
    K = np.array([[620.0, 0.0, 320.0],
                  [0.0, 620.0, 240.0],
                  [0.0, 0.0, 1.0]])
    return {"rng": rng, "X_gt": X_gt, "poses": poses, "K": K}


def exp_calibration_and_drift(seed: int = 7) -> Dict[str, float]:
    scene = build_scene(seed)
    rng: np.random.Generator = scene["rng"]
    X_gt: np.ndarray = scene["X_gt"]
    poses: List[np.ndarray] = scene["poses"]

    # initial calibration with 10 pairs and small prior error
    init_pairs = make_pairs(poses[:12], X_gt, rng, sigma_obs=0.003, n_pairs=10)
    X0 = compose(X_gt, se3_exp(np.array([0.08, -0.05, 0.06, 0.03, -0.02, 0.02])))
    X_hat, Sigma, J = calibrate_axxb(init_pairs, X0, sigma_obs=0.003)
    rot0, trans0 = pose_errors(X_hat, X_gt)
    obs_general = observability(J)

    # degenerate motion: pure translations + single-axis rotations
    deg_pairs = []
    for i in range(12):
        A = np.eye(4)
        A[:3, 3] = rng.normal(0.0, 0.1, 3)
        A[:3, :3] = so3_exp(np.array([0.0, 0.0, rng.uniform(-0.5, 0.5)]))
        B = compose(compose(inv(X_gt), A), X_gt)
        B = compose(B, se3_exp(rng.normal(0.0, 0.003, 6)))
        deg_pairs.append((A, B))
    _, Sigma_deg, J_deg = calibrate_axxb(deg_pairs, X0, sigma_obs=0.003)
    obs_degenerate = observability(J_deg)

    # online drift stream: drift injected at step 40, 6% outliers
    drift = se3_exp(np.array([0.035, -0.025, 0.020, 0.018, 0.012, -0.010]))
    X_true_drift = compose(X_gt, drift)
    stream_pairs = make_pairs(poses[12:], X_true_drift, rng,
                              sigma_obs=0.003, outlier_frac=0.06,
                              outlier_scale=12.0, n_pairs=90)
    # static baseline keeps X_hat from initial calibration
    static_errors = []
    for k, (A, B) in enumerate(stream_pairs):
        if k % 10 == 0:
            static_errors.append(pose_errors(X_hat, X_true_drift))

    belief = CalibrationBelief(X_hat, Sigma, sigma_obs=0.003)
    online_errors = []
    alarms = []
    for k, (A, B) in enumerate(stream_pairs):
        alarm, _ = belief.observe(A, B, window=12, huber_delta=4.0)
        if alarm:
            alarms.append(k)
        if k % 10 == 0:
            online_errors.append(pose_errors(belief.X, X_true_drift))
    # final refinement on window after full stream
    belief.observe(*stream_pairs[-1])

    return {
        "init_rot_deg": rot0,
        "init_trans_mm": trans0,
        "general_rank": obs_general["rank"],
        "general_cond": obs_general["condition"],
        "degenerate_rank": obs_degenerate["rank"],
        "degenerate_cond": obs_degenerate["condition"],
        "static_rot_deg_final": static_errors[-1][0],
        "static_trans_mm_final": static_errors[-1][1],
        "online_rot_deg_final": online_errors[-1][0],
        "online_trans_mm_final": online_errors[-1][1],
        "n_alarms": len(alarms),
        "first_alarm_step": alarms[0] if alarms else -1,
        "sigma_trace_mm2": float(np.trace(Sigma[3:, 3:]) * 1e6),
        "online_sigma_trace_mm2": float(np.trace(belief.Sigma[3:, 3:]) * 1e6),
    }


def exp_active_calibration(seed: int = 11, n_trials: int = 40) -> Dict[str, float]:
    results = {}
    for mode in ("active", "random"):
        traces_active_t = []
        traces_random_t = []
        for trial in range(n_trials):
            rng = np.random.default_rng(seed + trial)
            X_gt = np.eye(4)
            X_gt[:3, :3] = so3_exp(np.array([0.10, -0.18, 0.35]))
            X_gt[:3, 3] = np.array([0.055, -0.030, 0.090])
            ref = random_se3(rng, rot_scale=0.6, trans_scale=0.3)
            cand = [random_se3(rng, rot_scale=0.9, trans_scale=0.4) for _ in range(24)]
            prior_cov = np.diag([0.25 ** 2] * 3 + [0.12 ** 2] * 3)
            X0 = compose(X_gt, se3_exp(rng.normal(0.0, 0.02, 6)))
            if mode == "active":
                idx = select_active_poses(X0, prior_cov, cand, ref, n_select=6)
            else:
                idx = rng.choice(len(cand), size=6, replace=False)
            info = np.linalg.inv(prior_cov)
            traces = []
            for k in idx:
                A = compose(inv(cand[k]), ref)
                info = info + pair_info_matrix(A, X0)
                traces.append(float(np.trace(np.linalg.inv(info)[3:, 3:]) * 1e6))
            if mode == "active":
                traces_active_t.append(traces)
            else:
                traces_random_t.append(traces)
        arr = np.array(traces_active_t if mode == "active" else traces_random_t)
        results[mode] = arr
    return {
        "active_final_trace_mm2": float(results["active"][:, -1].mean()),
        "random_final_trace_mm2": float(results["random"][:, -1].mean()),
        "active_improvement_pct": float(
            (1.0 - results["active"][:, -1].mean()
             / results["random"][:, -1].mean()) * 100.0),
        "active_trace_curve": results["active"].mean(axis=0).tolist(),
        "random_trace_curve": results["random"].mean(axis=0).tolist(),
    }


def exp_grounding_and_gating(seed: int = 23, n_steps: int = 240,
                             tol: float = 0.015) -> Dict[str, object]:
    scene = build_scene(seed)
    rng: np.random.Generator = scene["rng"]
    X_gt: np.ndarray = scene["X_gt"]
    poses: List[np.ndarray] = scene["poses"]
    K: np.ndarray = scene["K"]

    init_pairs = make_pairs(poses[:12], X_gt, rng, sigma_obs=0.003, n_pairs=10)
    X0 = compose(X_gt, se3_exp(np.array([0.06, -0.04, 0.05, 0.02, -0.02, 0.015])))
    X_hat, Sigma_init, _ = calibrate_axxb(init_pairs, X0, sigma_obs=0.003)
    belief = CalibrationBelief(X_hat, Sigma_init, sigma_obs=0.003)

    drift = se3_exp(np.array([0.030, -0.020, 0.018, 0.015, 0.010, -0.008]))
    drift_step = 60
    X_true = X_gt.copy()

    # targets near workspace
    P_targets = []
    for _ in range(n_steps):
        P_targets.append(np.array([rng.uniform(-0.35, 0.35),
                                   rng.uniform(-0.30, 0.30),
                                   rng.uniform(0.20, 0.65)]))

    records = {"B0_naive": [], "B1_static_gate": [], "B2_ours": []}
    triggers = 0
    unsafe_B0 = unsafe_B1 = 0
    accept_B0 = accept_B1 = accept_B2 = success_B0 = success_B1 = success_B2 = 0
    pos_err_B0, pos_err_B1, pos_err_B2 = [], [], []

    for t in range(n_steps):
        if t == drift_step:
            X_true = compose(X_gt, drift)
        T_ee = poses[t % len(poses)]
        P_t = P_targets[t]

        # calibration observation stream (motion pair + occasional outlier)
        if t > 0:
            T_prev = poses[(t - 1) % len(poses)]
            A = compose(inv(T_ee), T_prev)
            B_true = compose(compose(inv(X_true), A), X_true)
            B = compose(B_true, se3_exp(rng.normal(0.0, 0.003, 6)))
            if rng.random() < 0.05:
                B = compose(B, se3_exp(rng.normal(0.0, 0.04, 6)))
            alarm, _ = belief.observe(A, B, window=12, huber_delta=4.0)

        u_obs, d_obs = project_target(P_t, T_ee, X_true, K, rng,
                                      sigma_px=1.5, sigma_depth=0.004)
        # Ground truth pixel is d_obs noise; we know true 3D for evaluation
        # B0: naive nominal extrinsic, always execute
        g0 = lift_grounding(u_obs, d_obs, T_ee, X_hat, Sigma_init, K)
        e0 = float(np.linalg.norm(g0.p_hat - P_t))
        pos_err_B0.append(e0)
        accept_B0 += 1
        ok0 = e0 <= tol
        success_B0 += int(ok0)
        unsafe_B0 += int(not ok0)

        # B1: static calibrated X_hat + static covariance, no drift tracking/gating-update
        p1 = lift_grounding(u_obs, d_obs, T_ee, X_hat, Sigma_init, K)
        e1 = float(np.linalg.norm(p1.p_hat - P_t))
        pos_err_B1.append(e1)
        gate1 = p1.radius95 <= tol
        if gate1:
            accept_B1 += 1
            success_B1 += int(e1 <= tol)
            unsafe_B1 += int(e1 > tol)

        # B2 (ours): belief propagation + CUSUM + robust update + active recalibration
        g2 = lift_grounding(u_obs, d_obs, T_ee, belief.X, belief.Sigma, K)
        e2 = float(np.linalg.norm(g2.p_hat - P_t))
        pos_err_B2.append(e2)
        # If not confident enough, actively acquire informative motions and refine
        if g2.radius95 > tol:
            triggers += 1
            # active acquisition: pick 4 informative candidates from local pool
            candidates = [poses[(t + j) % len(poses)] for j in range(1, 13)]
            idx = select_active_poses(belief.X, belief.Sigma, candidates,
                                      T_ee, n_select=4, sigma_obs=0.003)
            for k in idx:
                T_new = candidates[int(k)]
                A = compose(inv(T_new), T_ee)
                B_true = compose(compose(inv(X_true), A), X_true)
                B = compose(B_true, se3_exp(rng.normal(0.0, 0.003, 6)))
                belief.buffer.append((A, B))
                if len(belief.buffer) > 12:
                    belief.buffer.pop(0)
            belief.recalibrate(huber_delta=4.0)
            g2 = lift_grounding(u_obs, d_obs, T_ee, belief.X, belief.Sigma, K)
            e2 = float(np.linalg.norm(g2.p_hat - P_t))
            pos_err_B2[-1] = e2
        gate2 = g2.radius95 <= tol
        if gate2:
            accept_B2 += 1
            success_B2 += int(e2 <= tol)

    return {
        "n_steps": n_steps,
        "tol_mm": tol * 1000,
        "B0_rmse_mm": float(np.sqrt(np.mean(np.square(pos_err_B0))) * 1000),
        "B1_rmse_mm": float(np.sqrt(np.mean(np.square(pos_err_B1))) * 1000),
        "B2_rmse_mm": float(np.sqrt(np.mean(np.square(pos_err_B2))) * 1000),
        "B0_success_rate": success_B0 / max(1, accept_B0),
        "B1_accept_rate": accept_B1 / n_steps,
        "B1_success_rate_given_accept": success_B1 / max(1, accept_B1),
        "B1_unsafe_accept_rate": unsafe_B1 / max(1, accept_B1),
        "B2_accept_rate": accept_B2 / n_steps,
        "B2_success_rate_given_accept": success_B2 / max(1, accept_B2),
        "B2_unsafe_accept_rate": (accept_B2 - success_B2) / max(1, accept_B2),
        "B2_recalibration_triggers": triggers,
        "B2_recalibrate_rate": triggers / n_steps,
        "B1_fail_by_step": int(sum(1 for e in pos_err_B1 if e > tol)),
        "B0_fail": int(sum(1 for e in pos_err_B0 if e > tol)),
    }


def exp_gating_sweep(seed: int = 31) -> Dict[str, object]:
    """Sweep drift magnitude to show when static gating fails and ours recovers."""
    out = {}
    for label, rot_scale, trans_scale in [("no_drift", 0.0, 0.0),
                                          ("small", 0.012, 0.006),
                                          ("medium", 0.030, 0.015),
                                          ("large", 0.060, 0.030)]:
        scene = build_scene(seed)
        rng: np.random.Generator = scene["rng"]
        X_gt: np.ndarray = scene["X_gt"]
        poses: List[np.ndarray] = scene["poses"]
        K: np.ndarray = scene["K"]
        init_pairs = make_pairs(poses[:12], X_gt, rng, sigma_obs=0.003, n_pairs=10)
        X0 = compose(X_gt, se3_exp(np.array([0.06, -0.04, 0.05, 0.02, -0.02, 0.015])))
        X_hat, Sigma_init, _ = calibrate_axxb(init_pairs, X0, sigma_obs=0.003)
        belief = CalibrationBelief(X_hat, Sigma_init, sigma_obs=0.003)
        drift = se3_exp(np.array([rot_scale, -0.7 * rot_scale, 0.5 * rot_scale,
                                  trans_scale, 0.6 * trans_scale, -0.5 * trans_scale]))
        X_true = compose(X_gt, drift)
        tol = 0.015
        n = 160
        unsafe_b1 = unsafe_b2 = acc_b1 = acc_b2 = succ_b1 = succ_b2 = 0
        for t in range(n):
            T_ee = poses[t % len(poses)]
            P_t = np.array([rng.uniform(-0.35, 0.35),
                            rng.uniform(-0.30, 0.30),
                            rng.uniform(0.20, 0.65)])
            if t > 0:
                T_prev = poses[(t - 1) % len(poses)]
                A = compose(inv(T_ee), T_prev)
                B_true = compose(compose(inv(X_true), A), X_true)
                B = compose(B_true, se3_exp(rng.normal(0.0, 0.003, 6)))
                if rng.random() < 0.05:
                    B = compose(B, se3_exp(rng.normal(0.0, 0.04, 6)))
                belief.observe(A, B, window=12, huber_delta=4.0)
            u_obs, d_obs = project_target(P_t, T_ee, X_true, K, rng)
            g1 = lift_grounding(u_obs, d_obs, T_ee, X_hat, Sigma_init, K)
            e1 = float(np.linalg.norm(g1.p_hat - P_t))
            if g1.radius95 <= tol:
                acc_b1 += 1
                succ_b1 += int(e1 <= tol)
                unsafe_b1 += int(e1 > tol)
            g2 = lift_grounding(u_obs, d_obs, T_ee, belief.X, belief.Sigma, K)
            if g2.radius95 > tol:
                candidates = [poses[(t + j) % len(poses)] for j in range(1, 13)]
                idx = select_active_poses(belief.X, belief.Sigma, candidates,
                                          T_ee, n_select=4, sigma_obs=0.003)
                for k in idx:
                    T_new = candidates[int(k)]
                    A = compose(inv(T_new), T_ee)
                    B_true = compose(compose(inv(X_true), A), X_true)
                    B = compose(B_true, se3_exp(rng.normal(0.0, 0.003, 6)))
                    belief.buffer.append((A, B))
                    if len(belief.buffer) > 12:
                        belief.buffer.pop(0)
                belief.recalibrate(huber_delta=4.0)
                g2 = lift_grounding(u_obs, d_obs, T_ee, belief.X, belief.Sigma, K)
            e2 = float(np.linalg.norm(g2.p_hat - P_t))
            if g2.radius95 <= tol:
                acc_b2 += 1
                succ_b2 += int(e2 <= tol)
                unsafe_b2 += int(e2 > tol)
        out[label] = {
            "B1_accept_rate": acc_b1 / n,
            "B1_unsafe_accept_rate": unsafe_b1 / max(1, acc_b1),
            "B1_success_given_accept": succ_b1 / max(1, acc_b1),
            "B2_accept_rate": acc_b2 / n,
            "B2_unsafe_accept_rate": unsafe_b2 / max(1, acc_b2),
            "B2_success_given_accept": succ_b2 / max(1, acc_b2),
            "final_rot_err_deg": pose_errors(belief.X, X_true)[0],
            "final_trans_err_mm": pose_errors(belief.X, X_true)[1],
        }
    return out


def run_all() -> None:
    np.set_printoptions(precision=4, suppress=True)
    print("=" * 74)
    print("[Exp 1] 手眼标定 AX=XB + 可观测性 + 漂移在线鲁棒更新")
    r1 = exp_calibration_and_drift()
    for k, v in r1.items():
        print(f"  {k}: {v:.4f}" if isinstance(v, float) else f"  {k}: {v}")
    print()
    print("=" * 74)
    print("[Exp 2] 主动标定位姿选择（D-optimal）vs 随机位姿")
    r2 = exp_active_calibration()
    print(f"  active final trace : {r2['active_final_trace_mm2']:.2f} mm^2")
    print(f"  random final trace : {r2['random_final_trace_mm2']:.2f} mm^2")
    print(f"  improvement        : {r2['active_improvement_pct']:.1f}%")
    print(f"  active curve       : {[round(x, 1) for x in r2['active_trace_curve']]}")
    print(f"  random curve       : {[round(x, 1) for x in r2['random_trace_curve']]}")
    print()
    print("=" * 74)
    print("[Exp 3] MLLM 2D+深度接地的不确定度传播 + 漂移下动作门控")
    r3 = exp_grounding_and_gating()
    for k, v in r3.items():
        print(f"  {k}: {v:.4f}" if isinstance(v, float) else f"  {k}: {v}")
    print()
    print("=" * 74)
    print("[Exp 4] 漂移幅度扫描（静态门控 vs 本文在线信念门控）")
    r4 = exp_gating_sweep()
    for label, d in r4.items():
        print(f"  {label:8s} | B1 acc={d['B1_accept_rate']:.2f} "
              f"unsafe={d['B1_unsafe_accept_rate']:.2f} "
              f"succ={d['B1_success_given_accept']:.2f} || "
              f"B2 acc={d['B2_accept_rate']:.2f} "
              f"unsafe={d['B2_unsafe_accept_rate']:.2f} "
              f"succ={d['B2_success_given_accept']:.2f} || "
              f"err={d['final_rot_err_deg']:.2f}deg/"
              f"{d['final_trans_err_mm']:.1f}mm")


if __name__ == "__main__":
    run_all()
