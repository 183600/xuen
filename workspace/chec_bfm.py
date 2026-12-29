"""CHEC-BFM: Calibration-aware Hand-Eye Embodied Foundation Model prototype.

Self-contained synthetic self-check (numpy only):
  1. AX=XB hand-eye calibration with noise + outlier robustness.
  2. Calibration covariance propagation to task-space target uncertainty.
  3. Calibration-aware chunk horizon + active calibration trigger.
  4. Calibration-conditioned block encoding + rollback on failed verification.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Callable, Any
import numpy as np


# ==================== SE(3) utilities ====================

def skew(v: np.ndarray) -> np.ndarray:
    return np.array([[0.0, -v[2], v[1]],
                     [v[2], 0.0, -v[0]],
                     [-v[1], v[0], 0.0]])


def exp_so3(w: np.ndarray) -> np.ndarray:
    theta = float(np.linalg.norm(w))
    if theta < 1e-12:
        return np.eye(3)
    K = skew(w / theta)
    return np.eye(3) + np.sin(theta) * K + (1.0 - np.cos(theta)) * (K @ K)


def log_so3(R: np.ndarray) -> np.ndarray:
    tr = float(np.clip((np.trace(R) - 1.0) / 2.0, -1.0, 1.0))
    theta = float(np.arccos(tr))
    if theta < 1e-9:
        return np.array([R[2, 1] - R[1, 2],
                         R[0, 2] - R[2, 0],
                         R[1, 0] - R[0, 1]]) * 0.5
    w = np.array([R[2, 1] - R[1, 2],
                  R[0, 2] - R[2, 0],
                  R[1, 0] - R[0, 1]])
    return w * (theta / (2.0 * np.sin(theta)))


def exp_se3(xi: np.ndarray) -> np.ndarray:
    w, v = xi[:3], xi[3:]
    theta = float(np.linalg.norm(w))
    T = np.eye(4)
    if theta < 1e-12:
        T[:3, :3] = np.eye(3)
        T[:3, 3] = v
        return T
    K = skew(w / theta)
    R = exp_so3(w)
    V = np.eye(3) + (1.0 - np.cos(theta)) / theta * K + \
        (theta - np.sin(theta)) / theta * (K @ K)
    T[:3, :3] = R
    T[:3, 3] = V @ v
    return T


def make_T(R: np.ndarray, t: np.ndarray) -> np.ndarray:
    T = np.eye(4)
    T[:3, :3] = R
    T[:3, 3] = t
    return T


def inv_T(T: np.ndarray) -> np.ndarray:
    R = T[:3, :3]
    t = T[:3, 3]
    Ti = np.eye(4)
    Ti[:3, :3] = R.T
    Ti[:3, 3] = -R.T @ t
    return Ti


def project_so3(M: np.ndarray) -> np.ndarray:
    U, _, Vt = np.linalg.svd(M)
    R = U @ Vt
    if np.linalg.det(R) < 0:
        U[:, -1] *= -1.0
        R = U @ Vt
    return R


def random_se3(rng: np.random.Generator, rot_scale: float = 1.0,
               trans_scale: float = 1.0) -> np.ndarray:
    axis = rng.normal(size=3)
    axis = axis / (np.linalg.norm(axis) + 1e-12)
    angle = rng.uniform(-rot_scale, rot_scale)
    R = exp_so3(axis * angle)
    t = rng.uniform(-trans_scale, trans_scale, size=3)
    return make_T(R, t)


# ==================== 1. Robust Hand-Eye Calibration AX=XB ====================

class HandEyeCalibrator:
    """Solve A_i X = X B_i for X = T_ee_cam with IRLS Huber weighting."""

    def __init__(self, huber_delta: float = 0.02, irls_iters: int = 3):
        self.huber_delta = huber_delta
        self.irls_iters = irls_iters

    def _residuals(self, X: np.ndarray, As: List[np.ndarray],
                   Bs: List[np.ndarray]) -> Tuple[np.ndarray, np.ndarray]:
        rot_res, trans_res = [], []
        for A, B in zip(As, Bs):
            RA, tA = A[:3, :3], A[:3, 3]
            RB, tB = B[:3, :3], B[:3, 3]
            RX, tX = X[:3, :3], X[:3, 3]
            rot_res.append((RA @ RX - RX @ RB).reshape(-1))
            trans_res.append((RA - np.eye(3)) @ tX - (RX @ tB - tA))
        return rot_res, trans_res

    def _solve_weighted(self, As: List[np.ndarray], Bs: List[np.ndarray],
                        w: np.ndarray) -> np.ndarray:
        rows = []
        for A, B, wi in zip(As, Bs, w):
            RA, RB = A[:3, :3], B[:3, :3]
            M = np.kron(np.eye(3), RA) - np.kron(RB.T, np.eye(3))
            rows.append(np.sqrt(wi) * M)
        M = np.vstack(rows)
        _, _, Vt = np.linalg.svd(M)
        R_raw = Vt[-1].reshape(3, 3, order="F")
        if np.linalg.det(R_raw) < 0:
            R_raw = -R_raw
        RX = project_so3(R_raw)

        C_rows, d_rows = [], []
        for A, B, wi in zip(As, Bs, w):
            RA, tA = A[:3, :3], A[:3, 3]
            RB, tB = B[:3, :3], B[:3, 3]
            C_rows.append(np.sqrt(wi) * (RA - np.eye(3)))
            d_rows.append(np.sqrt(wi) * (RX @ tB - tA))
        tX = np.linalg.lstsq(np.vstack(C_rows), np.concatenate(d_rows),
                             rcond=None)[0]
        return make_T(RX, tX)

    def solve(self, As: List[np.ndarray], Bs: List[np.ndarray]) -> np.ndarray:
        m = len(As)
        w = np.ones(m)
        X = self._solve_weighted(As, Bs, w)
        for _ in range(self.irls_iters):
            rr, tr = self._residuals(X, As, Bs)
            e = np.array([np.linalg.norm(rr[i]) + 2.0 * np.linalg.norm(tr[i])
                          for i in range(m)])
            w = np.minimum(1.0, self.huber_delta / np.maximum(e, 1e-9))
            w = np.maximum(w, 1e-3)
            X = self._solve_weighted(As, Bs, w)
        return X


class CalibrationBelief:
    """Maintains X = T_ee_cam, 6x6 body-perturbation covariance, age."""

    def __init__(self, X: np.ndarray, noise_sigma: float = 0.01,
                 age: float = 0.0):
        self.X = X.copy()
        self.cov = np.eye(6) * (noise_sigma ** 2)
        self.age = age
        self.calibrator = HandEyeCalibrator()
        self.residual_norm = 0.0

    def _constraint_stack(self, X: np.ndarray, As: List[np.ndarray],
                          Bs: List[np.ndarray]) -> np.ndarray:
        out = []
        for A, B in zip(As, Bs):
            RA, tA = A[:3, :3], A[:3, 3]
            RB, tB = B[:3, :3], B[:3, 3]
            RX, tX = X[:3, :3], X[:3, 3]
            out.append((RA @ RX - RX @ RB).reshape(-1))
            out.append((RA - np.eye(3)) @ tX - (RX @ tB - tA))
        return np.concatenate(out)

    def estimate_covariance(self, As: List[np.ndarray], Bs: List[np.ndarray],
                            sigma_base: float = 0.003) -> np.ndarray:
        eps = 1e-6
        r0 = self._constraint_stack(self.X, As, Bs)
        J = np.zeros((r0.size, 6))
        for j in range(6):
            d = np.zeros(6)
            d[j] = eps
            Xp = self.X @ exp_se3(d)
            J[:, j] = (self._constraint_stack(Xp, As, Bs) - r0) / eps
        # Robust scale from MAD of residuals
        scale = float(np.median(np.abs(r0)) / 0.6745 + 1e-9)
        sigma2 = max(scale ** 2, sigma_base ** 2)
        H = J.T @ J + 1e-9 * np.eye(6)
        return sigma2 * np.linalg.pinv(H)

    def update(self, As: List[np.ndarray], Bs: List[np.ndarray],
               dt: float = 0.0) -> None:
        self.X = self.calibrator.solve(As, Bs)
        self.cov = self.estimate_covariance(As, Bs)
        r0 = self._constraint_stack(self.X, As, Bs)
        self.residual_norm = float(np.linalg.norm(r0) / max(1, len(As)))
        self.age = 0.0

    def drift(self, delta_xi: np.ndarray) -> None:
        """Inject left/body perturbation (e.g. camera bump, thermal drift)."""
        self.X = exp_se3(delta_xi) @ self.X
        self.age = 0.0

    def point_sigma(self, T_base_ee: np.ndarray,
                    p_cam: np.ndarray) -> float:
        T_base_cam = T_base_ee @ self.X
        R = T_base_cam[:3, :3]
        p = np.append(p_cam, 1.0)
        p_base = T_base_cam @ p
        J = np.hstack([-R @ skew(p_base[:3]), R])
        cov_p = J @ self.cov @ J.T
        return float(np.sqrt(max(0.0, np.trace(cov_p))))

    def point_error_after_drift(self, T_base_ee: np.ndarray,
                                p_cam: np.ndarray,
                                X_true: np.ndarray) -> float:
        p_est = (T_base_ee @ self.X) @ np.append(p_cam, 1.0)
        p_true = (T_base_ee @ X_true) @ np.append(p_cam, 1.0)
        return float(np.linalg.norm(p_est[:3] - p_true[:3]))


# ==================== 2. Synthetic hand-eye data generation ====================

def generate_hand_eye_data(rng: np.random.Generator, X_true: np.ndarray,
                           n_motions: int = 20,
                           rot_noise: float = 0.002,
                           trans_noise: float = 0.003,
                           outlier_frac: float = 0.0
                           ) -> Tuple[List[np.ndarray], List[np.ndarray],
                                      List[np.ndarray], List[np.ndarray]]:
    T_base_target = make_T(np.eye(3), np.array([0.4, 0.1, 0.2]))
    n_poses = n_motions + 1
    T_base_ees = [random_se3(rng, rot_scale=1.2, trans_scale=0.5)
                  for _ in range(n_poses)]
    T_cam_targets = [inv_T(X_true) @ inv_T(T_ee) @ T_base_target
                     for T_ee in T_base_ees]
    As, Bs = [], []
    for i in range(n_motions):
        A = inv_T(T_base_ees[i]) @ T_base_ees[i + 1]
        B = T_cam_targets[i] @ inv_T(T_cam_targets[i + 1])
        # add measurement noise on camera-relative motion B
        n_w = rng.normal(0.0, rot_noise, size=3)
        n_v = rng.normal(0.0, trans_noise, size=3)
        B = B @ exp_se3(np.concatenate([n_w, n_v]))
        if outlier_frac > 0 and rng.random() < outlier_frac:
            B = B @ random_se3(rng, rot_scale=0.8, trans_scale=0.4)
        As.append(A)
        Bs.append(B)
    return As, Bs, T_base_ees, T_cam_targets


def se3_error(X_est: np.ndarray, X_true: np.ndarray) -> Tuple[float, float]:
    dR = X_est[:3, :3].T @ X_true[:3, :3]
    rot_err = float(np.linalg.norm(log_so3(dR)))
    trans_err = float(np.linalg.norm(X_est[:3, 3] - X_true[:3, 3]))
    return rot_err, trans_err


# ==================== 3. Calibration-aware chunk controller ====================

@dataclass
class ChunkSpec:
    name: str
    chunk_type: str
    verify: Callable[[Dict[str, Any]], bool]
    tol: float                         # task-space tolerance (m)
    base_horizon: float = 0.4          # seconds
    critical: bool = True
    passed: bool = False
    retries: int = 0


@dataclass
class EncodedBlock:
    chunk_type: str
    calib_feat: np.ndarray
    code: np.ndarray


class CalibrationConditionedEncoder:
    """φ_θ(chunk_type, affect, instruction, calibration features)."""

    def __init__(self, dim: int = 8, seed: int = 0):
        self.dim = dim
        self.rng = np.random.default_rng(seed)
        self.proto: Dict[str, np.ndarray] = {}

    def calibration_features(self, belief: CalibrationBelief,
                             piece_sigma: float) -> np.ndarray:
        trans_std = float(np.sqrt(np.trace(belief.cov[3:, 3:])))
        rot_std = float(np.sqrt(np.trace(belief.cov[:3, :3])))
        return np.array([
            np.clip(piece_sigma / 0.05, 0.0, 2.0),
            np.clip(trans_std / 0.05, 0.0, 2.0),
            np.clip(rot_std / 0.1, 0.0, 2.0),
            np.clip(belief.age / 600.0, 0.0, 2.0),
        ])

    def encode(self, chunk_type: str, instruction: str, affect: str,
               calib_feat: np.ndarray) -> np.ndarray:
        if chunk_type not in self.proto:
            self.proto[chunk_type] = self.rng.normal(0, 0.5, size=self.dim)
        base = self.proto[chunk_type].copy()
        aff_off = {
            "calm": 0.0, "anxious": 0.1, "excited": 0.05, "fatigued": 0.0
        }.get(affect, 0.0)
        h = sum((i + 1) * ord(ch) for i, ch in enumerate(instruction)) % 997
        phase = h / 997.0 * 2.0 * np.pi
        instr = (0.05 + 0.05 * aff_off) * np.sin(
            np.linspace(phase, phase + 3.14159, self.dim))
        cal = np.zeros(self.dim)
        cal[:4] = calib_feat[:4] * 0.15
        return np.clip(base + instr + cal, -1.0, 1.0)

    @staticmethod
    def similarity(a: np.ndarray, b: np.ndarray) -> float:
        return float(np.dot(a, b) /
                     ((np.linalg.norm(a) * np.linalg.norm(b)) + 1e-8))


class CalibrationAwareChunkController:
    """Combines calibration belief, uncertainty-aware horizon and rollback."""

    def __init__(self, belief: CalibrationBelief, X_true: Optional[np.ndarray] = None,
                 base_threshold: float = 0.05, age_limit: float = 600.0,
                 uncertainty_gain: float = 0.8):
        self.belief = belief
        self.X_true = X_true if X_true is not None else belief.X
        self.base_threshold = base_threshold
        self.age_limit = age_limit
        self.uncertainty_gain = uncertainty_gain
        self.encoder = CalibrationConditionedEncoder()
        self.chunks: List[ChunkSpec] = []
        self.chunk_idx = 0
        self.param_bank: Dict[str, np.ndarray] = {}
        self.calibration_events = 0
        self.calibration_pairs: List[Tuple[np.ndarray, np.ndarray]] = []

    def plan(self, instruction: str, specs: List[Tuple[str, str, float, bool]],
             affect: str = "calm") -> List[ChunkSpec]:
        verifiers = {
            "approach": lambda w: w.get("target_in_reach", False),
            "grasp": lambda w: w.get("grip_force_ok", False),
            "carry": lambda w: w.get("object_at_goal", False),
            "place": lambda w: w.get("pose_and_force_ok", False),
            "handoff": lambda w: w.get("handoff_ok", False),
        }
        self.chunks = [
            ChunkSpec(name=f"chunk_{i}_{ctype}", chunk_type=ctype,
                      verify=verifiers.get(ctype, lambda w: True),
                      tol=tol, critical=crit)
            for i, (ctype, _desc, tol, crit) in enumerate(specs)
        ]
        for c in self.chunks:
            c.instruction = instruction  # type: ignore[attr-defined]
            c.affect = affect            # type: ignore[attr-defined]
        self.chunk_idx = 0
        return self.chunks

    def current_chunk(self) -> Optional[ChunkSpec]:
        if self.chunk_idx < len(self.chunks):
            return self.chunks[self.chunk_idx]
        return None

    def adaptive_horizon(self, chunk: ChunkSpec, piece_sigma: float) -> float:
        if piece_sigma <= 1e-9:
            return chunk.base_horizon
        ratio = piece_sigma / max(chunk.tol, 1e-6)
        return float(np.clip(chunk.base_horizon / (1.0 + self.uncertainty_gain * ratio),
                             0.05, chunk.base_horizon))

    def should_recalibrate(self, chunk: ChunkSpec, piece_sigma: float) -> Tuple[bool, str]:
        if not chunk.critical:
            return False, "noncritical"
        if piece_sigma > min(0.5 * chunk.tol, self.base_threshold):
            return True, "uncertainty"
        if self.belief.age > self.age_limit:
            return True, "age"
        if self.belief.residual_norm > 0.05:
            return True, "residual"
        return False, "ok"

    def collect_calibration_pairs(self, rng: np.random.Generator,
                                  n_motions: int = 12,
                                  noise: float = 0.002) -> None:
        As, Bs, _, _ = generate_hand_eye_data(
            rng, self.X_true, n_motions=n_motions,
            rot_noise=noise, trans_noise=noise)
        self.calibration_pairs.extend(zip(As, Bs))

    def active_calibrate(self, rng: np.random.Generator,
                         n_motions: int = 12) -> None:
        self.collect_calibration_pairs(rng, n_motions=n_motions)
        As = [p[0] for p in self.calibration_pairs]
        Bs = [p[1] for p in self.calibration_pairs]
        self.belief.update(As, Bs)
        self.calibration_events += 1

    def encode_current(self, chunk: ChunkSpec, piece_sigma: float) -> EncodedBlock:
        feat = self.encoder.calibration_features(self.belief, piece_sigma)
        code = self.encoder.encode(chunk.chunk_type,
                                   getattr(chunk, "instruction", ""),
                                   getattr(chunk, "affect", "calm"), feat)
        self.param_bank[chunk.chunk_type] = code
        return EncodedBlock(chunk.chunk_type, feat, code)

    def execute_chunk(self, chunk: ChunkSpec, T_base_ee: np.ndarray,
                      p_cam: np.ndarray, world: Dict[str, Any],
                      rng: np.random.Generator) -> Dict[str, Any]:
        sigma = self.belief.point_sigma(T_base_ee, p_cam)
        recal, reason = self.should_recalibrate(chunk, sigma)
        if recal:
            self.active_calibrate(rng)
            sigma = self.belief.point_sigma(T_base_ee, p_cam)
            reason = f"recalibrated({reason})"
        horizon = self.adaptive_horizon(chunk, sigma)
        enc = self.encode_current(chunk, sigma)
        ok = chunk.verify(world)
        if not ok and chunk.retries < 2:
            chunk.retries += 1
            # failed under uncertainty -> recalibrate then retry once
            if sigma > 0.25 * chunk.tol:
                self.active_calibrate(rng)
            else:
                ok = chunk.verify(world)
        if ok:
            chunk.passed = True
            self.chunk_idx += 1
            self.belief.age += 0.0
            self.calibration_pairs.clear()
        else:
            self.param_bank[chunk.chunk_type] = 0.5 * self.param_bank.get(
                chunk.chunk_type, enc.code)
        return {
            "chunk": chunk.name,
            "chunk_type": chunk.chunk_type,
            "piece_sigma": round(sigma, 4),
            "horizon": round(horizon, 3),
            "recalibration_reason": reason,
            "calibration_events": self.calibration_events,
            "passed": ok,
            "calib_feat": enc.calib_feat.round(3).tolist(),
        }


# ==================== 4. Self-check demos ====================

def demo_calibration(n_motions: int = 20, trials: int = 40) -> Dict[str, Any]:
    rng = np.random.default_rng(7)
    X_true = random_se3(rng, rot_scale=0.8, trans_scale=0.3)
    rot_errs, trans_errs = [], []
    for _ in range(trials):
        As, Bs, _, _ = generate_hand_eye_data(
            rng, X_true, n_motions=n_motions, rot_noise=0.002,
            trans_noise=0.003)
        X_est = HandEyeCalibrator().solve(As, Bs)
        re, te = se3_error(X_est, X_true)
        rot_errs.append(re)
        trans_errs.append(te)
    return {
        "rot_err_mean": round(float(np.mean(rot_errs)), 5),
        "trans_err_mean": round(float(np.mean(trans_errs)), 5),
        "trans_err_p95": round(float(np.percentile(trans_errs, 95)), 5),
    }


def demo_outlier(n_motions: int = 20, trials: int = 30) -> Dict[str, Any]:
    rng = np.random.default_rng(11)
    X_true = random_se3(rng, rot_scale=0.8, trans_scale=0.3)
    raw_ok, rob_ok = [], []
    for _ in range(trials):
        As, Bs, _, _ = generate_hand_eye_data(
            rng, X_true, n_motions=n_motions, rot_noise=0.002,
            trans_noise=0.003, outlier_frac=0.20)
        X_raw = HandEyeCalibrator(irls_iters=0).solve(As, Bs)
        X_rob = HandEyeCalibrator(huber_delta=0.02, irls_iters=3).solve(As, Bs)
        raw_ok.append(se3_error(X_raw, X_true)[1] < 0.05)
        rob_ok.append(se3_error(X_rob, X_true)[1] < 0.05)
    return {
        "raw_success_rate": round(float(np.mean(raw_ok)), 3),
        "robust_success_rate": round(float(np.mean(rob_ok)), 3),
    }


def demo_uncertainty(trials: int = 60) -> Dict[str, Any]:
    rng = np.random.default_rng(13)
    p_cam = np.array([0.25, -0.15, 0.75])
    pred, actual = [], []
    for _ in range(trials):
        X_true = random_se3(rng, rot_scale=0.8, trans_scale=0.3)
        T_base_ee = random_se3(rng, rot_scale=0.5, trans_scale=0.2)
        As, Bs, _, _ = generate_hand_eye_data(
            rng, X_true, n_motions=15, rot_noise=0.002, trans_noise=0.003)
        belief = CalibrationBelief(X_true)
        belief.update(As, Bs)
        pred.append(belief.point_sigma(T_base_ee, p_cam))
        actual.append(belief.point_error_after_drift(T_base_ee, p_cam, X_true))
    pred_a = np.array(pred)
    actual_a = np.array(actual)
    return {
        "pred_sigma_mean": round(float(pred_a.mean()), 5),
        "actual_err_mean": round(float(actual_a.mean()), 5),
        "corr": round(float(np.corrcoef(pred_a, actual_a)[0, 1]), 3),
        "coverage_2sigma": round(float(np.mean(actual_a <= 2.0 * pred_a)), 3),
    }


def demo_active_loop() -> Dict[str, Any]:
    rng = np.random.default_rng(17)
    X_true = random_se3(rng, rot_scale=0.8, trans_scale=0.3)
    belief = CalibrationBelief(X_true)
    belief.drift(np.array([0.0, 0.0, 0.12, 0.04, -0.03, 0.05]))
    T_base_ee = random_se3(rng, rot_scale=0.5, trans_scale=0.2)
    p_cam = np.array([0.25, -0.15, 0.75])
    sigma_before = belief.point_sigma(T_base_ee, p_cam)
    err_before = belief.point_error_after_drift(T_base_ee, p_cam, X_true)

    ctrl = CalibrationAwareChunkController(belief, X_true=X_true)
    ctrl.plan("把易碎杯子放到桌上", [
        ("approach", "reach target", 0.05, True),
        ("grasp", "grasp cup", 0.02, True),
        ("carry", "move to goal", 0.04, True),
        ("place", "place cup", 0.02, True),
    ], affect="anxious")
    world_seq = [
        {"target_in_reach": True},
        {"grip_force_ok": False},
        {"grip_force_ok": True},
        {"object_at_goal": True},
        {"pose_and_force_ok": True},
    ]
    rows = []
    for world in world_seq:
        if ctrl.current_chunk() is None:
            break
        chunk = ctrl.current_chunk()
        enc = ctrl.encode_current(chunk, ctrl.belief.point_sigma(T_base_ee, p_cam))
        out = ctrl.execute_chunk(chunk, T_base_ee, p_cam, world, rng)
        out["code_norm"] = round(float(np.linalg.norm(enc.code)), 3)
        rows.append(out)
    sigma_after = belief.point_sigma(T_base_ee, p_cam)
    err_after = belief.point_error_after_drift(T_base_ee, p_cam, X_true)
    return {
        "sigma_before": round(sigma_before, 4),
        "err_before": round(err_before, 4),
        "sigma_after": round(sigma_after, 4),
        "err_after": round(err_after, 4),
        "calibration_events": ctrl.calibration_events,
        "passed_chunks": sum(1 for r in rows if r["passed"]),
        "rows": rows,
    }


def demo_encoding() -> Dict[str, Any]:
    rng = np.random.default_rng(19)
    X_true = random_se3(rng, rot_scale=0.8, trans_scale=0.3)
    belief = CalibrationBelief(X_true)
    enc = CalibrationConditionedEncoder()
    feat_low = enc.calibration_features(belief, 0.005)
    feat_high = enc.calibration_features(belief, 0.080)
    c1 = enc.encode("grasp", "把杯子放桌上", "calm", feat_low)
    c2 = enc.encode("grasp", "把瓶子放架子", "calm", feat_low)
    c3 = enc.encode("place", "把杯子放桌上", "calm", feat_low)
    c4 = enc.encode("grasp", "把杯子放桌上", "calm", feat_high)
    return {
        "same_type_diff_instr": round(enc.similarity(c1, c2), 3),
        "diff_type_same_instr": round(enc.similarity(c1, c3), 3),
        "same_type_diff_calib": round(enc.similarity(c1, c4), 3),
    }


def main() -> None:
    print("=" * 72)
    print("[1] AX=XB hand-eye calibration (20 noisy motions x 40 trials)")
    print("   ", demo_calibration())
    print("[2] Robustness with 20% outlier motions (30 trials)")
    print("   ", demo_outlier())
    print("[3] Covariance propagation calibration (60 trials)")
    print("   ", demo_uncertainty())
    print("[4] Active calibration + rollback loop")
    res = demo_active_loop()
    print("    before drift: sigma=", res["sigma_before"],
          "err=", res["err_before"], "-> after: sigma=", res["sigma_after"],
          "err=", res["err_after"],
          "events=", res["calibration_events"],
          "passed=", res["passed_chunks"])
    for r in res["rows"]:
        print("   ", r)
    print("[5] Calibration-conditioned block encoding")
    print("   ", demo_encoding())
    print("=" * 72)


if __name__ == "__main__":
    main()
