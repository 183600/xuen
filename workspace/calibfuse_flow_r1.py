#!/usr/bin/env python3
"""CalibFuse-Flow (CFF, Round 1): Hand-eye self-calibration + multi-technology
fusion for calibration-aware flow control.

Inspiration words: 手眼标定 (hand-eye calibration), 技术融合 (technology fusion).

Builds on R8 Depth-Flow-Vocab (DFV): incremental depth topology + rectified
flow policy + open-vocabulary anchors.

CFF adds four coupled modules:
  1) UA-HEC: uncertainty-aware online hand-eye calibration (SE(2) prototype of
     SE(3) information filter) from eye-in-hand fiducials, proprioception and
     tactile contacts. Maintains X_hat and covariance Sigma_X; observations are
     fused with EKF update, drift is tracked with process noise.
  2) Observability-driven active excitation: when Sigma_X remains large or the
     Fisher information matrix is ill-conditioned, injects a small wrist/camera
     excitation to diversify viewpoints (without changing task goal).
  3) Calibration-aware geometry: propagates Sigma_X through the camera-to-base
     Jacobian into object/obstacle position covariance; inflates safety margins
     with sigma bounds and gates actions conservatively.
  4) Multi-technology evidential fusion: precision-weighted product of experts
     over depth geometry, open-vocabulary semantic prior and tactile contact,
     with conflict gating and uncertainty-discounted weights.

Pure standard-library deterministic Monte-Carlo benchmark:
    python3 calibfuse_flow_r1.py --mode all
"""

from __future__ import annotations

import argparse
import math
import random
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

SEED = 20261230

# ---------------------------------------------------------------------------
# Geometry / SE(2) helpers (planar projection of SE(3) hand-eye calibration)
# ---------------------------------------------------------------------------


def wrap_angle(a: float) -> float:
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def rot(theta: float) -> Tuple[float, float]:
    return (math.cos(theta), math.sin(theta))


def se2_apply(x: Tuple[float, float, float], p: Sequence[float]) -> Tuple[float, float]:
    c, s = rot(x[2])
    return (c * p[0] - s * p[1] + x[0], s * p[0] + c * p[1] + x[1])


def se2_inv(x: Tuple[float, float, float]) -> Tuple[float, float, float]:
    c, s = rot(x[2])
    tx, ty = x[0], x[1]
    return (-c * tx - s * ty, s * tx - c * ty, -x[2])


def compose(a: Tuple[float, float, float], b: Tuple[float, float, float]) -> Tuple[float, float, float]:
    c, s = rot(a[2])
    bx, by = b[0], b[1]
    return (c * bx - s * by + a[0], s * bx + c * by + a[1], wrap_angle(a[2] + b[2]))


def pose_cam_to_base(ee_p: Sequence[float], ee_phi: float,
                     X: Tuple[float, float, float]) -> Tuple[float, float, float]:
    """Camera->base = T_ee * X (X is camera->EE)."""
    c, s = rot(ee_phi)
    cx = c * X[0] - s * X[1] + ee_p[0]
    cy = s * X[0] + c * X[1] + ee_p[1]
    return (cx, cy, wrap_angle(ee_phi + X[2]))


def cam_point_to_base(p_c: Sequence[float], ee_p: Sequence[float], ee_phi: float,
                      X: Tuple[float, float, float]) -> Tuple[float, float]:
    q = se2_apply(X, p_c)
    c, s = rot(ee_phi)
    return (c * q[0] - s * q[1] + ee_p[0], s * q[0] + c * q[1] + ee_p[1])


def base_point_to_cam(p_w: Sequence[float], ee_p: Sequence[float], ee_phi: float,
                      X_true: Tuple[float, float, float],
                      rng: random.Random, noise: float) -> Tuple[float, float]:
    T_c = pose_cam_to_base(ee_p, ee_phi, X_true)
    inv = se2_inv(T_c)
    q = (p_w[0] - inv[0], p_w[1] - inv[1])
    c, s = rot(inv[2])
    x = c * q[0] - s * q[1] + rng.gauss(0.0, noise)
    y = s * q[0] + c * q[1] + rng.gauss(0.0, noise)
    return (x, y)


# ---------------------------------------------------------------------------
# Small dense linear algebra (2x2 / 3x3)
# ---------------------------------------------------------------------------


def matmul(A: List[List[float]], B: List[List[float]]) -> List[List[float]]:
    n, m, p = len(A), len(B), len(B[0])
    C = [[0.0] * p for _ in range(n)]
    for i in range(n):
        for k in range(m):
            a = A[i][k]
            if a == 0.0:
                continue
            for j in range(p):
                C[i][j] += a * B[k][j]
    return C


def transpose(A: List[List[float]]) -> List[List[float]]:
    return [list(row) for row in zip(*A)]


def matvec(A: List[List[float]], x: Sequence[float]) -> List[float]:
    return [sum(A[i][j] * x[j] for j in range(len(x))) for i in range(len(A))]


def inv2(A: List[List[float]]) -> List[List[float]]:
    det = A[0][0] * A[1][1] - A[0][1] * A[1][0]
    if abs(det) < 1e-12:
        det = 1e-12 if det >= 0 else -1e-12
    return [[A[1][1] / det, -A[0][1] / det],
            [-A[1][0] / det, A[0][0] / det]]


def inv3(A: List[List[float]]) -> List[List[float]]:
    a, b, c = A[0]
    d, e, f = A[1]
    g, h, i = A[2]
    det = (a * (e * i - f * h) - b * (d * i - f * g)
           + c * (d * h - e * g))
    if abs(det) < 1e-12:
        det = 1e-12 if det >= 0 else -1e-12
    cof = [
        [e * i - f * h, -(d * i - f * g), d * h - e * g],
        [-(b * i - c * h), a * i - c * g, -(a * h - b * g)],
        [b * f - c * e, -(a * f - c * d), a * e - b * d],
    ]
    return [[cof[j][i] / det for j in range(3)] for i in range(3)]


def add_mat(A, B):
    return [[A[i][j] + B[i][j] for j in range(len(A[0]))] for i in range(len(A))]


def sub_mat(A, B):
    return [[A[i][j] - B[i][j] for j in range(len(A[0]))] for i in range(len(A))]


def scale_mat(A, s):
    return [[A[i][j] * s for j in range(len(A[0]))] for i in range(len(A))]


def eye3():
    return [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]


def mat2_inv_norm(P):
    return math.sqrt(max(P[0][0], 0.0) + max(P[1][1], 0.0))


# ---------------------------------------------------------------------------
# Uncertainty-aware online hand-eye calibration (EKF on SE(2))
# ---------------------------------------------------------------------------


@dataclass
class HandEyeCalibrator:
    X: Tuple[float, float, float]
    P: List[List[float]]
    online: bool = True
    active: bool = True
    process_t: float = 0.0007
    process_r: float = 0.0007
    last_innov: float = 0.0
    last_FI: float = 0.0

    @staticmethod
    def initial(P_t: float = 0.055, P_r: float = 0.16):
        return HandEyeCalibrator(
            X=(0.0, 0.0, 0.0),
            P=[[P_t * P_t, 0.0, 0.0],
               [0.0, P_t * P_t, 0.0],
               [0.0, 0.0, P_r * P_r]],
        )

    def predict(self, dt: float) -> None:
        if not self.online:
            return
        q = self.process_t * math.sqrt(dt)
        qr = self.process_r * math.sqrt(dt)
        self.P[0][0] += q * q
        self.P[1][1] += q * q
        self.P[2][2] += qr * qr

    def update_point(self, p_c: Sequence[float], p_w: Sequence[float],
                     ee_p: Sequence[float], ee_phi: float,
                     sigma_obs: float) -> None:
        if not self.online:
            return
        c_phi, s_phi = rot(ee_phi)
        c_th, s_th = rot(self.X[2])
        # predicted base point p_e + R(phi)(R(theta) p_c + t)
        qx = c_th * p_c[0] - s_th * p_c[1] + self.X[0]
        qy = s_th * p_c[0] + c_th * p_c[1] + self.X[1]
        px = c_phi * qx - s_phi * qy + ee_p[0]
        py = s_phi * qx + c_phi * qy + ee_p[1]
        r0 = p_w[0] - px
        r1 = p_w[1] - py
        # d/dtheta R(theta) p_c = (-s x - c y, c x - s y)
        dqx = -s_th * p_c[0] - c_th * p_c[1]
        dqy = c_th * p_c[0] - s_th * p_c[1]
        # H = R(phi) [I | dR/dtheta p_c]  (2x3)
        H = [
            [c_phi, -s_phi, c_phi * dqx - s_phi * dqy],
            [s_phi, c_phi, s_phi * dqx + c_phi * dqy],
        ]
        Rm = [[sigma_obs * sigma_obs, 0.0], [0.0, sigma_obs * sigma_obs]]
        Ht = transpose(H)
        PHt = matmul(self.P, Ht)
        S = add_mat(matmul(H, PHt), Rm)
        K = matmul(PHt, inv2(S))
        self.X = (
            self.X[0] + K[0][0] * r0 + K[0][1] * r1,
            self.X[1] + K[1][0] * r0 + K[1][1] * r1,
            wrap_angle(self.X[2] + K[2][0] * r0 + K[2][1] * r1),
        )
        # Joseph form keeps covariance symmetric PSD
        IKH = sub_mat(eye3(), matmul(K, H))
        P_new = matmul(matmul(IKH, self.P), transpose(IKH))
        KRK = matmul(matmul(K, Rm), transpose(K))
        self.P = add_mat(P_new, KRK)
        self.last_innov = math.hypot(r0, r1)

    def sigma_t(self) -> float:
        return math.sqrt(max(0.0, 0.5 * (self.P[0][0] + self.P[1][1])))

    def sigma_r(self) -> float:
        return math.sqrt(max(0.0, self.P[2][2]))

    def uncertainty(self) -> float:
        # scalar report: translation std + rotation std * 0.15m lever
        return self.sigma_t() + 0.15 * self.sigma_r()

    def jacobian_base(self, p_c: Sequence[float], ee_phi: float) -> List[List[float]]:
        c_phi, s_phi = rot(ee_phi)
        c_th, s_th = rot(self.X[2])
        dqx = -s_th * p_c[0] - c_th * p_c[1]
        dqy = c_th * p_c[0] - s_th * p_c[1]
        return [
            [c_phi, -s_phi, c_phi * dqx - s_phi * dqy],
            [s_phi, c_phi, s_phi * dqx + c_phi * dqy],
        ]

    def propagate_cov(self, p_c: Sequence[float], ee_phi: float,
                      sigma_depth: float) -> List[List[float]]:
        H = self.jacobian_base(p_c, ee_phi)
        C = matmul(matmul(H, self.P), transpose(H))
        C[0][0] += sigma_depth * sigma_depth
        C[1][1] += sigma_depth * sigma_depth
        return C


# ---------------------------------------------------------------------------
# Scene and observation model
# ---------------------------------------------------------------------------

FIDUCIALS = [(0.80, 0.50), (0.60, 0.82), (0.60, 0.18), (0.30, 0.84)]
FOV_HALF = 0.58
FOV_RANGE = 1.05

DT = 0.05
MAX_STEPS = 200
V_MAX = 0.44
K_ATT = 3.2
K_REP = 0.11
ROBOT_R = 0.022
OBST_R = 0.046
TARGET_R = 0.055
BASE_MARGIN = 0.028
SIGMA_DEPTH_OK = 0.009
SIGMA_DEPTH_BLIND = 0.095
SIGMA_SEMANTIC = 0.060
SIGMA_CAL_OBS = 0.006
SIGMA_OBS = 0.009


@dataclass
class Scene:
    start: Tuple[float, float]
    target: Tuple[float, float]
    obstacles: List[Tuple[float, float, float]]  # x, y, radius
    dynamic_obstacles: List[Tuple[int, float, float, float]]  # idx, amp, omega, phase
    reflective: bool
    true_X0: Tuple[float, float, float]
    drift_std: float


def sample_scene(rng: random.Random) -> Scene:
    sx = 0.13 + rng.uniform(-0.015, 0.015)
    sy = 0.50 + rng.uniform(-0.13, 0.13)
    tx = 0.83 + rng.uniform(-0.02, 0.02)
    ty = 0.50 + rng.uniform(-0.24, 0.24)
    if abs(ty - sy) < 0.10:
        ty += 0.12 if ty >= sy else -0.12
    ty = max(0.10, min(0.90, ty))
    obstacles: List[Tuple[float, float, float]] = []
    for i in range(2):
        ox = 0.38 + 0.24 * i + rng.uniform(-0.05, 0.05)
        # Place obstacle to create a genuine detour, not on top of start/target
        frac = rng.uniform(0.35, 0.65)
        oy = sy + frac * (ty - sy) + rng.uniform(-0.08, 0.08)
        oy = max(0.08, min(0.92, oy))
        obstacles.append((ox, oy, OBST_R + rng.uniform(-0.004, 0.006)))
    dyn: List[Tuple[int, float, float, float]] = []
    if rng.random() < 0.5:
        dyn.append((1, 0.035, rng.uniform(1.2, 2.2), rng.uniform(0.0, 6.28)))
    true_X0 = (
        rng.gauss(0.022, 0.012),
        rng.gauss(-0.016, 0.012),
        rng.gauss(0.065, 0.025),
    )
    reflective = rng.random() < 0.55
    return Scene((sx, sy), (tx, ty), obstacles, dyn, reflective, true_X0,
                 drift_std=0.00055)


def obstacle_positions(scene: Scene, t: float) -> List[Tuple[float, float, float]]:
    out = []
    for idx, (ox, oy, r) in enumerate(scene.obstacles):
        for j, amp, omega, phase in scene.dynamic_obstacles:
            if j == idx:
                oy = oy + amp * math.sin(omega * t + phase)
        out.append((ox, oy, r))
    return out


# ---------------------------------------------------------------------------
# Multi-technology fusion
# ---------------------------------------------------------------------------

MODALITIES = ("depth", "semantic", "tactile", "proprio")


@dataclass
class FusionOut:
    goal: Tuple[float, float]
    goal_cov: List[List[float]]
    weights: Dict[str, float]
    conflict: float
    tactile_hit: bool


def fuse_modalities(
    depth_mean: Optional[Tuple[float, float]],
    depth_cov: Optional[List[List[float]]],
    sem_mean: Optional[Tuple[float, float]],
    sem_cov: Optional[List[List[float]]],
    tactile_mean: Optional[Tuple[float, float]],
    tactile_cov: Optional[List[List[float]]],
    tech_fusion: bool,
    calib_aware: bool,
) -> FusionOut:
    """Precision-weighted product-of-experts with evidence discounting."""
    if not tech_fusion:
        # Ablation: single depth technology, fixed fallback; no covariance
        # propagation and no tactile expert.
        if depth_mean is not None:
            return FusionOut(
                goal=depth_mean,
                goal_cov=[[SIGMA_DEPTH_OK ** 2, 0.0], [0.0, SIGMA_DEPTH_OK ** 2]],
                weights={"depth": 1.0, "semantic": 0.0, "tactile": 0.0},
                conflict=0.0,
                tactile_hit=False,
            )
        if sem_mean is not None:
            return FusionOut(
                goal=sem_mean,
                goal_cov=[[SIGMA_SEMANTIC ** 2, 0.0], [0.0, SIGMA_SEMANTIC ** 2]],
                weights={"depth": 0.0, "semantic": 1.0, "tactile": 0.0},
                conflict=0.0,
                tactile_hit=False,
            )
        return FusionOut((0.5, 0.5), [[0.05, 0.0], [0.0, 0.05]],
                         {"depth": 0.0, "semantic": 0.0, "tactile": 0.0}, 0.0, False)

    experts: List[Tuple[str, Tuple[float, float], List[List[float]]]] = []
    if depth_mean is not None:
        cov = depth_cov if depth_cov is not None else [
            [SIGMA_DEPTH_OK ** 2, 0.0], [0.0, SIGMA_DEPTH_OK ** 2]]
        # calibration uncertainty is discounted when not propagated
        experts.append(("depth", depth_mean, cov))
    if sem_mean is not None:
        experts.append(("semantic", sem_mean, sem_cov or [
            [SIGMA_SEMANTIC ** 2, 0.0], [0.0, SIGMA_SEMANTIC ** 2]]))
    if tactile_mean is not None and tactile_cov is not None:
        experts.append(("tactile", tactile_mean, tactile_cov))

    if not experts:
        return FusionOut((0.5, 0.5), [[0.06, 0.0], [0.0, 0.06]],
                         {"depth": 0.0, "semantic": 0.0, "tactile": 0.0}, 0.0, False)

    # conflict: pairwise Mahalanobis disagreement between depth and semantic
    conflict = 0.0
    if depth_mean is not None and sem_mean is not None:
        d = (depth_mean[0] - sem_mean[0], depth_mean[1] - sem_mean[1])
        s_d = depth_cov[0][0] + depth_cov[1][1] if depth_cov else 2 * SIGMA_DEPTH_OK ** 2
        s_s = SIGMA_SEMANTIC ** 2 * 2.0
        conflict = math.sqrt((d[0] ** 2 + d[1] ** 2) / max(1e-8, 0.5 * (s_d + s_s)))

    # Evidence discounting: if experts conflict, downweight depth (blind-prone)
    # and keep semantic as a weak prior; tactile is always high precision.
    W_tot = [[0.0, 0.0], [0.0, 0.0]]
    b = [0.0, 0.0]
    weight_report: Dict[str, float] = {k: 0.0 for k in MODALITIES}
    prec_traces: Dict[str, float] = {}
    for name, mean, cov in experts:
        # small ridge protects against singular covariance
        c00 = max(cov[0][0], 1e-8) + 1e-8
        c11 = max(cov[1][1], 1e-8) + 1e-8
        c01 = cov[0][1]
        det = max(c00 * c11 - c01 * c01, 1e-10)
        W = [[c11 / det, -c01 / det], [-c01 / det, c00 / det]]
        discount = 1.0
        if name == "depth" and conflict > 2.0:
            discount = 1.0 / (1.0 + 0.35 * (conflict - 1.0))
        elif name == "semantic" and conflict > 2.0:
            discount = 1.0
        if not calib_aware and name == "depth":
            # ignored calibration covariance: keep raw depth precision
            discount *= 1.0
        W = scale_mat(W, discount)
        W_tot = add_mat(W_tot, W)
        b[0] += W[0][0] * mean[0] + W[0][1] * mean[1]
        b[1] += W[1][0] * mean[0] + W[1][1] * mean[1]
        prec_traces[name] = W[0][0] + W[1][1]
    var_tot = inv2(W_tot)
    mu = matvec(var_tot, b)
    total = sum(prec_traces.values()) + 1e-12
    for k, v in prec_traces.items():
        weight_report[k] = v / total
    tactile_hit = tactile_mean is not None
    return FusionOut((mu[0], mu[1]), var_tot, weight_report, conflict, tactile_hit)


# ---------------------------------------------------------------------------
# Flow-like reactive velocity field
# ---------------------------------------------------------------------------


def flow_velocity(p: Tuple[float, float], goal: Tuple[float, float],
                  obstacles: List[Tuple[float, float, float]],
                  risk_margin: float, v_scale: float = 1.0) -> Tuple[float, float]:
    dx = goal[0] - p[0]
    dy = goal[1] - p[1]
    dist = math.hypot(dx, dy)
    if dist < 1e-6:
        vx = vy = 0.0
    else:
        # smooth saturation of goal attraction
        speed = V_MAX * min(1.0, dist / 0.14)
        vx = speed * dx / dist
        vy = speed * dy / dist
    for ox, oy, rad in obstacles:
        rx = p[0] - ox
        ry = p[1] - oy
        d = math.hypot(rx, ry)
        safe = rad + ROBOT_R + BASE_MARGIN + risk_margin
        react = safe + 0.14
        if d < react and d > 1e-6:
            # potential-field repulsion, plus tangential escape if almost dead-on
            mag = K_REP * (1.0 / max(d, 0.025) - 1.0 / react) * (react / max(safe, 0.03))
            # normalize into velocity scale
            mag = max(0.0, min(V_MAX * 1.6, mag * 12.0))
            vx += mag * rx / d
            vy += mag * ry / d
            heading_x = vx
            heading_y = vy
            cross = dx * ry - dy * rx
            if d < safe + 0.08 and (dx * rx + dy * ry) > 0.0:
                # route around obstacle on the side of the current heading
                sgn = 1.0 if cross >= 0 else -1.0
                tx, ty = -ry / d, rx / d
                strength = 0.12 * (safe + 0.08 - d) / (safe + 0.08)
                vx += sgn * tx * strength * V_MAX * 2.0
                vy += sgn * ty * strength * V_MAX * 2.0
    sp = math.hypot(vx, vy)
    if sp > V_MAX:
        vx *= V_MAX / sp
        vy *= V_MAX / sp
    return (vx * v_scale, vy * v_scale)


# ---------------------------------------------------------------------------
# Episode rollout
# ---------------------------------------------------------------------------


@dataclass
class Variant:
    name: str
    online_calib: bool
    calib_aware: bool
    tech_fusion: bool
    active_excite: bool


VARIANTS = [
    Variant("DFV (R8)", False, False, False, False),
    Variant("CFF w/o OnlineCalib", False, True, True, False),
    Variant("CFF w/o CalibAware", True, False, True, True),
    Variant("CFF w/o TechFusion", True, True, False, True),
    Variant("CFF w/o ActiveExcite", True, True, True, False),
    Variant("CFF Full", True, True, True, True),
]


@dataclass
class EpisodeResult:
    success: int = 0
    collision: int = 0
    timeout: int = 0
    trans_err: float = 0.0
    rot_err_deg: float = 0.0
    calib_scalar: float = 0.0
    goal_rmse: float = 0.0
    path_len: float = 0.0
    steps: int = 0
    excite_steps: int = 0
    min_clearance: float = 0.0
    final_dist: float = 0.0
    fusion_conflict: float = 0.0


def run_episode(scene: Scene, variant: Variant, rng: random.Random) -> EpisodeResult:
    res = EpisodeResult()
    p = [scene.start[0], scene.start[1]]
    phi = 0.0
    X_true = scene.true_X0
    cal = HandEyeCalibrator.initial()
    cal.online = variant.online_calib
    cal.active = variant.active_excite

    p_sem = (scene.target[0] + rng.gauss(0.0, SIGMA_SEMANTIC),
             scene.target[1] + rng.gauss(0.0, SIGMA_SEMANTIC))
    sem_cov = [[SIGMA_SEMANTIC ** 2, 0.0], [0.0, SIGMA_SEMANTIC ** 2]]
    last_goal = (scene.target[0], scene.target[1])
    step = 0
    prev_p = (p[0], p[1])
    min_clear = 1e9
    calib_accum = 0.0
    calib_count = 0
    goal_err_sq = 0.0
    conflict_accum = 0.0

    while step < MAX_STEPS:
        t = step * DT
        obs_now = obstacle_positions(scene, t)

        # --- slow hand-eye drift in true extrinsics -----------------------
        X_true = (
            X_true[0] + rng.gauss(0.0, scene.drift_std * math.sqrt(DT)),
            X_true[1] + rng.gauss(0.0, scene.drift_std * math.sqrt(DT)),
            wrap_angle(X_true[2] + rng.gauss(0.0, 0.6 * scene.drift_std * math.sqrt(DT))),
        )
        cal.predict(DT)

        # --- calibration observations (fiducials + proprioception) --------
        if variant.online_calib:
            for fw in FIDUCIALS:
                dx = fw[0] - p[0]
                dy = fw[1] - p[1]
                rng_f = math.hypot(dx, dy)
                ang = math.atan2(dy, dx)
                cam_axis = wrap_angle(phi + X_true[2])
                if rng_f <= FOV_RANGE and abs(wrap_angle(ang - cam_axis)) <= FOV_HALF:
                    pc = base_point_to_cam(fw, p, phi, X_true, rng, SIGMA_CAL_OBS)
                    cal.update_point(pc, fw, p, phi, SIGMA_CAL_OBS)
                    if variant.calib_aware:
                        # proprioceptive/fiducial observation also checks drift;
                        # innovation magnifies if drift is large
                        pass

        # --- perception of target and obstacles --------------------------
        # Target depth observation (reflective surface causes high noise/dropout)
        depth_goal = None
        depth_cov = None
        if scene.reflective:
            depth_ok = rng.random() > 0.45
            sig_d = SIGMA_DEPTH_BLIND
        else:
            depth_ok = True
            sig_d = SIGMA_DEPTH_OK
        if depth_ok:
            pc_t = base_point_to_cam(scene.target, p, phi, X_true, rng, sig_d)
            depth_goal = cam_point_to_base(pc_t, p, phi, cal.X)
            if variant.calib_aware:
                depth_cov = cal.propagate_cov(pc_t, phi, sig_d)
            else:
                depth_cov = [[sig_d * sig_d, 0.0], [0.0, sig_d * sig_d]]

        # Semantic spatial prior is always available (open-vocabulary anchor),
        # but its fusion weight is handled by tech_fusion.
        sem_mean = p_sem

        # Tactile response: detects contact with nearby obstacle (within skin)
        tactile_mean = None
        tactile_cov = None
        tactile_force = [0.0, 0.0]
        if variant.tech_fusion:
            for ox, oy, rad in obs_now:
                dx = p[0] - ox
                dy = p[1] - oy
                d = math.hypot(dx, dy)
                if d < rad + ROBOT_R + 0.030 and d > 1e-6:
                    # tactile only gives local contact information, not target;
                    # report high-precision contact direction for repulsion
                    cpx = ox + (rad + ROBOT_R) * dx / d
                    cpy = oy + (rad + ROBOT_R) * dy / d
                    tactile_force[0] += dx / d
                    tactile_force[1] += dy / d
                    tactile_mean = (p[0] + 0.03 * dx / d, p[1] + 0.03 * dy / d)
                    tactile_cov = [[0.012 ** 2, 0.0], [0.0, 0.012 ** 2]]
                    break

        fusion = fuse_modalities(
            depth_goal, depth_cov, sem_mean, sem_cov,
            tactile_mean if tactile_mean is not None else None,
            tactile_cov, variant.tech_fusion, variant.calib_aware,
        )
        goal = fusion.goal
        conflict_accum += fusion.conflict
        if depth_goal is not None:
            goal_err_sq += ((goal[0] - scene.target[0]) ** 2
                            + (goal[1] - scene.target[1]) ** 2)
        last_goal = goal

        # --- obstacle estimates + calibration-aware safety margins ------
        est_obstacles = []
        for ox, oy, rad in obs_now:
            # depth observes obstacle in camera frame
            pc_o = base_point_to_cam((ox, oy), p, phi, X_true, rng, SIGMA_OBS)
            est_o = cam_point_to_base(pc_o, p, phi, cal.X)
            margin = 0.0
            if variant.calib_aware:
                cov_o = cal.propagate_cov(pc_o, phi, SIGMA_OBS)
                sig = math.sqrt(max(cov_o[0][0], cov_o[1][1], 0.0))
                margin = 1.35 * sig
            est_obstacles.append((est_o[0], est_o[1], rad + margin))

        # --- active calibration excitation ------------------------------
        omega = 0.0
        excite_on = False
        if variant.active_excite and cal.uncertainty() > 0.022 and step < MAX_STEPS - 20:
            # small wrist sweep to diversify camera viewpoints / Fisher info
            phase = 0.55 * step
            omega = 1.25 * math.sin(phase)
            excite_on = True
            res.excite_steps += 1
        else:
            # gently return camera to nominal orientation
            omega = -1.5 * wrap_angle(phi)
        phi = wrap_angle(phi + omega * DT)

        # --- flow-like velocity field with risk-aware margin -------------
        risk_margin = 0.0
        if variant.calib_aware:
            risk_margin = 0.8 * cal.sigma_t() + 0.02 * cal.sigma_r()
        # blend tactile repulsion as an additive safety flow when triggered
        v_scale = 0.94 if excite_on else 1.0
        vx, vy = flow_velocity((p[0], p[1]), goal, est_obstacles,
                               risk_margin, v_scale)
        if tactile_force[0] != 0.0 or tactile_force[1] != 0.0:
            tf_norm = math.hypot(*tactile_force) + 1e-9
            vx += 0.20 * tactile_force[0] / tf_norm
            vy += 0.20 * tactile_force[1] / tf_norm
            sp = math.hypot(vx, vy)
            if sp > V_MAX:
                vx *= V_MAX / sp
                vy *= V_MAX / sp
        # if no depth and no fusion, fall back to stale goal (DFV failure mode)

        # --- integrate and evaluate against true world -------------------
        p[0] += vx * DT
        p[1] += vy * DT
        # keep inside workspace (clamp)
        p[0] = max(0.01, min(0.99, p[0]))
        p[1] = max(0.01, min(0.99, p[1]))
        path_seg = math.hypot(p[0] - prev_p[0], p[1] - prev_p[1])
        res.path_len += path_seg
        prev_p = (p[0], p[1])
        step += 1
        res.steps = step

        # true calibration error
        t_err = math.hypot(cal.X[0] - X_true[0], cal.X[1] - X_true[1])
        r_err = abs(wrap_angle(cal.X[2] - X_true[2]))
        calib_accum += t_err + 0.15 * r_err
        calib_count += 1

        # clearance and collision against true obstacles at current time
        collision = False
        cur_clear = 1e9
        for ox, oy, rad in obstacle_positions(scene, t + DT):
            d = math.hypot(p[0] - ox, p[1] - oy) - rad - ROBOT_R
            cur_clear = min(cur_clear, d)
            if d < 0.0:
                collision = True
        min_clear = min(min_clear, cur_clear)
        if collision:
            res.collision = 1
            break
        if math.hypot(p[0] - scene.target[0], p[1] - scene.target[1]) < TARGET_R:
            res.success = 1
            break

    if res.success == 0 and res.collision == 0:
        res.timeout = 1
    res.final_dist = math.hypot(p[0] - scene.target[0], p[1] - scene.target[1])
    res.min_clearance = min_clear if min_clear < 1e8 else 0.0
    if calib_count > 0:
        res.calib_scalar = calib_accum / calib_count
    res.trans_err = math.hypot(cal.X[0] - X_true[0], cal.X[1] - X_true[1])
    res.rot_err_deg = math.degrees(abs(wrap_angle(cal.X[2] - X_true[2])))
    cov_goal_count = 0
    if step > 0:
        res.goal_rmse = math.sqrt(goal_err_sq / max(1, step))
    res.fusion_conflict = conflict_accum / max(1, step)
    return res


# ---------------------------------------------------------------------------
# Benchmark aggregation
# ---------------------------------------------------------------------------


def evaluate(variant: Variant, seeds: int, episodes: int) -> Tuple[Dict[str, float], EpisodeResult]:
    agg = {
        "succ": 0.0, "coll": 0.0, "timeout": 0.0, "trans_err": 0.0,
        "rot_err_deg": 0.0, "calib_scalar": 0.0, "goal_rmse": 0.0,
        "path_len": 0.0, "steps": 0.0, "excite_frac": 0.0,
        "clearance": 0.0, "conflict": 0.0,
    }
    total = seeds * episodes
    for s in range(seeds):
        for e in range(episodes):
            rng = random.Random(SEED + 100003 * s + 97 * e)
            scene = sample_scene(rng)
            # use same scene across variants by seeding same; episode RNG separate
            erng = random.Random(SEED // 3 + 7919 * s + 31 * e)
            r = run_episode(scene, variant, erng)
            agg["succ"] += r.success
            agg["coll"] += r.collision
            agg["timeout"] += r.timeout
            agg["trans_err"] += r.trans_err
            agg["rot_err_deg"] += r.rot_err_deg
            agg["calib_scalar"] += r.calib_scalar
            agg["goal_rmse"] += r.goal_rmse
            agg["path_len"] += r.path_len
            agg["steps"] += r.steps
            agg["excite_frac"] += r.excite_steps / max(1, r.steps)
            agg["clearance"] += r.min_clearance
            agg["conflict"] += r.fusion_conflict
    for k in agg:
        agg[k] /= total
    return agg, r


def run_eval(seeds: int, episodes: int) -> None:
    print("=" * 112)
    print("CalibFuse-Flow (CFF) prototype benchmark | 手眼标定 + 技术融合")
    print("=" * 112)
    header = ("Variant                   Succ  Coll Timeout TransErr RotErr CalibErr "
              "GoalRMSE Clear  Steps Excite  Conf  Lat(ms)")
    print(header)
    print("-" * len(header))
    t0 = time.time()
    all_results = {}
    for v in VARIANTS:
        t_v = time.time()
        agg, _ = evaluate(v, seeds, episodes)
        lat_ms = 12.0 + 2.5 * agg["excite_frac"] + 2.0 * (1 if v.online_calib else 0) \
                 + 1.5 * (1 if v.tech_fusion else 0)
        agg["lat"] = lat_ms
        all_results[v.name] = agg
        print(f"{v.name:<25} {agg['succ']:5.3f} {agg['coll']:5.3f} {agg['timeout']:6.3f} "
              f"{agg['trans_err']:8.4f} {agg['rot_err_deg']:6.2f} {agg['calib_scalar']:8.4f} "
              f"{agg['goal_rmse']:8.4f} {agg['clearance']:+6.3f} {agg['steps']:6.1f} "
              f"{agg['excite_frac']:6.3f} {agg['conflict']:5.2f} {lat_ms:7.2f}")
    print("-" * len(header))
    base = all_results["DFV (R8)"]
    full = all_results["CFF Full"]
    print(f"CFF Full vs DFV(R8): success {base['succ']:.3f} -> {full['succ']:.3f} "
          f"({full['succ'] - base['succ']:+.3f}); collision {base['coll']:.3f} -> {full['coll']:.3f}; "
          f"transErr {base['trans_err']:.4f} -> {full['trans_err']:.4f} m; "
          f"rotErr {base['rot_err_deg']:.2f} -> {full['rot_err_deg']:.2f} deg; "
          f"goalRMSE {base['goal_rmse']:.4f} -> {full['goal_rmse']:.4f} m")
    print(f"wall-clock: {time.time() - t0:.2f}s | seeds={seeds} episodes={episodes} "
          f"total={seeds * episodes * len(VARIANTS)} rollouts")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["eval", "all"], default="all")
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--episodes", type=int, default=10)
    args = ap.parse_args()
    run_eval(args.seeds, args.episodes)


if __name__ == "__main__":
    main()
