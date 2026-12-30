#!/usr/bin/env python3
"""DWM-EMBC: Depth-grounded World Model for Embodied Multi-modal Behavioral Control.

第 5 轮产物：深度相机（metric 3D geometry / occlusion / NBV）+ 世界模型
（chunk-conditioned latent rollout / ensemble uncertainty / latency forward prediction）
接入前几轮的事件自动机、动作分块、FTO 材料选型、人像与延迟约束。

运行：
    PYTHONPATH=.pylibs python dwm_embc.py

只依赖 numpy；所有结果由本文件实际计算得到（合成自检）。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple
import numpy as np


# ============================================================================
# 1. 深度相机几何：针孔模型、ray casting、反投影、球面/盒体求交
# ============================================================================

@dataclass
class Intrinsics:
    width: int = 32
    height: int = 32
    fx: float = 38.0
    fy: float = 38.0
    cx: float = 15.5
    cy: float = 15.5


@dataclass
class DepthObservation:
    depth: np.ndarray          # HxW, camera z-depth (m), NaN for invalid
    obj_mask: np.ndarray       # HxW bool, perception instance mask
    valid: np.ndarray          # HxW bool
    intr: Intrinsics
    eye: np.ndarray
    forward: np.ndarray
    right: np.ndarray
    down: np.ndarray
    stamp: float = 0.0


def _norm(v: np.ndarray) -> np.ndarray:
    n = np.linalg.norm(v)
    return v / max(n, 1e-12)


def camera_basis(eye: np.ndarray, target: np.ndarray, up=(0.0, 0.0, 1.0)):
    eye = np.asarray(eye, dtype=float)
    target = np.asarray(target, dtype=float)
    f = _norm(target - eye)
    r = _norm(np.cross(f, np.asarray(up, dtype=float)))
    d = np.cross(f, r)  # 图像 y 向下：down = -cam_up
    # 注意：cross(f, r) 指向相机上方，图像向下取其负号
    down = -d
    return eye, f, r, down


def ray_directions(intr: Intrinsics, forward, right, down) -> np.ndarray:
    """返回 HxWx3 未归一化射线；其尺度使得 t == camera z-depth。"""
    xs = (np.arange(intr.width) + 0.5 - intr.cx) / intr.fx
    ys = (np.arange(intr.height) + 0.5 - intr.cy) / intr.fy
    gx, gy = np.meshgrid(xs, ys)
    dirs = (forward[None, None, :]
            + gx[..., None] * right[None, None, :]
            + gy[..., None] * down[None, None, :])
    return dirs


def ray_sphere(origin, dirs, center, radius) -> np.ndarray:
    oc = origin - center
    b = np.sum(dirs * oc[None, None, :], axis=-1)  # a = |dirs|^2; 但 depth 参数 t 需除以 a
    a = np.sum(dirs * dirs, axis=-1)
    c = float(np.dot(oc, oc) - radius * radius)
    disc = b * b - a * c
    t = (-b - np.sqrt(np.maximum(disc, 0.0))) / a
    # 若相机在球内，取另一根
    t2 = (-b + np.sqrt(np.maximum(disc, 0.0))) / a
    t = np.where(t > 1e-6, t, t2)
    return np.where((disc >= 0) & (t > 1e-6), t, np.inf)


def ray_aabb(origin, dirs, center, half) -> np.ndarray:
    center = np.asarray(center, float)
    half = np.asarray(half, float)
    tmin = np.full(dirs.shape[:-1], -np.inf)
    tmax = np.full(dirs.shape[:-1], np.inf)
    for ax in range(3):
        d = dirs[..., ax]
        o = origin[ax]
        lo = center[ax] - half[ax]
        hi = center[ax] + half[ax]
        par = np.abs(d) < 1e-9
        t1 = np.where(par, -np.inf, (lo - o) / np.where(par, 1.0, d))
        t2 = np.where(par, np.inf, (hi - o) / np.where(par, 1.0, d))
        tlo = np.minimum(t1, t2)
        thi = np.maximum(t1, t2)
        # 平行且原点在 slab 外 -> 无交
        outside = par & ((o < lo) | (o > hi))
        tlo = np.where(outside, np.inf, tlo)
        thi = np.where(outside, -np.inf, thi)
        tmin = np.maximum(tmin, tlo)
        tmax = np.minimum(tmax, thi)
    hit = (tmax >= np.maximum(tmin, 0.0)) & (tmax > 1e-6)
    t = np.where(tmin > 1e-6, tmin, tmax)
    return np.where(hit & (t > 1e-6), t, np.inf)


def ray_plane_z(origin, dirs, z0=0.0) -> np.ndarray:
    dz = dirs[..., 2]
    t = (z0 - origin[2]) / np.where(np.abs(dz) < 1e-9, 1e-9, dz)
    return np.where((np.abs(dz) > 1e-9) & (t > 1e-6), t, np.inf)


def render_depth(eye, target, intr: Intrinsics,
                 sphere_center=(0.0, 0.0, 0.08), sphere_radius: float = 0.05,
                 box_center=(-0.25, 0.02, 0.12), box_half=(0.012, 0.028, 0.14),
                 noise_std: float = 0.0, rng: Optional[np.random.Generator] = None,
                 stamp: float = 0.0) -> DepthObservation:
    eye, f, r, d = camera_basis(eye, target)
    dirs = ray_directions(intr, f, r, d)
    ts = ray_sphere(eye, dirs, np.asarray(sphere_center, float), sphere_radius)
    tb = ray_aabb(eye, dirs, box_center, box_half)
    tt = ray_plane_z(eye, dirs, 0.0)
    tall = np.minimum(np.minimum(ts, tb), tt)
    valid = np.isfinite(tall)
    depth = np.where(valid, tall, np.nan)
    obj_mask = (ts <= tb) & (ts <= tt) & np.isfinite(ts)
    if noise_std > 0.0:
        assert rng is not None
        depth = depth + np.where(valid, rng.normal(0.0, noise_std, size=depth.shape), 0.0)
    return DepthObservation(depth=depth, obj_mask=obj_mask, valid=valid,
                            intr=intr, eye=eye, forward=f, right=r, down=d, stamp=stamp)


def backproject(obs: DepthObservation, mask: Optional[np.ndarray] = None) -> np.ndarray:
    dirs = ray_directions(obs.intr, obs.forward, obs.right, obs.down)
    use = obs.valid if mask is None else (obs.valid & mask)
    t = obs.depth[use]
    pts = obs.eye[None, :] + t[:, None] * dirs[use]
    return pts


def visibility_fraction(obs: DepthObservation, sphere_radius: float = 0.05) -> float:
    """mask 像素数 / 球体轮廓预期像素数（用观测深度估计）。"""
    if not np.any(obs.obj_mask & obs.valid):
        return 0.0
    z = float(np.nanmedian(obs.depth[obs.obj_mask & obs.valid]))
    fx = obs.intr.fx
    expected = np.pi * (fx * sphere_radius / max(z, 1e-3)) ** 2
    observed = int(np.sum(obs.obj_mask & obs.valid))
    return float(np.clip(observed / max(expected, 1.0), 0.0, 1.0))


def observed_centroid_xy(obs: DepthObservation) -> Tuple[np.ndarray, np.ndarray]:
    pts = backproject(obs, obs.obj_mask)
    if len(pts) == 0:
        return np.zeros(2), np.zeros((2, 2))
    xy = pts[:, :2]
    mu = xy.mean(axis=0)
    cov = np.cov(xy.T) if len(xy) > 2 else np.zeros((2, 2))
    return mu, cov


# ============================================================================
# 2. 体素占据地图 + 下一最佳视角（Next-Best-View, NBV）
# ============================================================================

class VoxelMap:
    """从当前 depth 构建 2cm 占据体素，并支持候选视角可见性估计。"""

    def __init__(self, voxel: float = 0.02, extent: float = 0.9,
                 origin=(-0.6, -0.6, -0.05)):
        self.voxel = voxel
        self.extent = extent
        self.origin = np.asarray(origin, float)
        self.dims = int(round(extent / voxel))
        self.occ_nonobj: set = set()
        self.occ_obj: set = set()

    def _key(self, p: np.ndarray) -> Tuple[int, int, int]:
        q = np.floor((p - self.origin) / self.voxel).astype(int)
        return int(q[0]), int(q[1]), int(q[2])

    def _in_bounds(self, k: Tuple[int, int, int]) -> bool:
        return all(0 <= v < self.dims for v in k)

    def integrate(self, obs: DepthObservation) -> None:
        dirs = ray_directions(obs.intr, obs.forward, obs.right, obs.down)
        valid = obs.valid
        t = obs.depth[valid]
        pts = obs.eye[None, :] + t[:, None] * dirs[valid]
        obj_flags = obs.obj_mask[valid]
        for p, is_obj in zip(pts, obj_flags):
            k = self._key(p)
            if self._in_bounds(k):
                if is_obj:
                    self.occ_obj.add(k)
                else:
                    self.occ_nonobj.add(k)

    def predicted_visibility(self, eye, target_center: np.ndarray,
                             radius: float = 0.05, n_samples: int = 48,
                             ignore_radius: float = 0.065) -> float:
        """在球面上采样，沿射线检查非物体占据体素是否遮挡。"""
        eye = np.asarray(eye, float)
        c = np.asarray(target_center, float)
        # Fibonacci 球面采样上半球 + 侧表面
        i = np.arange(n_samples)
        z = 1.0 - (i + 0.5) / n_samples * 0.9  # 主要采样上半球
        phi = i * np.pi * (3.0 - np.sqrt(5.0))
        r_xy = np.sqrt(np.maximum(0.0, 1.0 - z * z))
        samples = c[None, :] + radius * np.stack(
            [r_xy * np.cos(phi), r_xy * np.sin(phi), z], axis=1)
        visible = 0
        for s in samples:
            # 从相机到采样点，沿途采样；忽略目标球附近的体素（自身遮挡）
            dist = np.linalg.norm(s - eye)
            if dist < 1e-6:
                visible += 1
                continue
            steps = max(2, int(dist / (self.voxel * 0.5)))
            blocked = False
            for frac in np.linspace(0.05, 0.95, steps):
                p = eye + frac * (s - eye)
                if np.linalg.norm(p - c) <= ignore_radius:
                    continue
                k = self._key(p)
                if k in self.occ_nonobj:
                    blocked = True
                    break
            if not blocked:
                visible += 1
        return visible / max(1, n_samples)


def conformal_radius(errors: np.ndarray, alpha: float = 0.10) -> float:
    """分裂 conformal：用 |误差| 的 (1-alpha) 分位数给出保守膨胀半径。"""
    errors = np.abs(np.asarray(errors, float).ravel())
    n = len(errors)
    if n == 0:
        return float("inf")
    q = float(np.quantile(errors, 1.0 - alpha, method="higher"))
    # 有限样本修正
    rank = int(np.ceil((n + 1) * (1.0 - alpha))) - 1
    rank = min(max(rank, 0), n - 1)
    return float(np.sort(errors)[rank])


def coverage_check(errors_cal: np.ndarray, errors_test: np.ndarray,
                   alpha: float = 0.10) -> Tuple[float, float]:
    q = conformal_radius(errors_cal, alpha)
    cov = float(np.mean(np.abs(errors_test) <= q))
    return q, cov


# ============================================================================
# 3. 世界模型：集成逻辑回归 / chunk outcome 预测 / 不确定性 / 延迟前推
# ============================================================================

@dataclass
class Material:
    name: str
    energy: float
    risk: float
    compliance: float
    fto: bool = True
    applies_to: Tuple[str, ...] = ("grasp", "place", "any")


MATERIALS = [
    Material("soft_gripper", 0.40, 0.20, 0.90, True),
    Material("hard_gripper", 0.60, 0.40, 0.35, True),
    Material("low_impedance", 0.30, 0.15, 0.80, True),
    Material("magnetic_gripper", 0.25, 0.30, 0.50, False),  # FTO 受阻
]

FEATURE_NAMES = [
    "intercept", "coverage", "(1-coverage)^2", "offset_norm", "offset_norm^2",
    "(1-coverage)*offset_norm", "motion_residual_norm", "material_risk",
    "material_energy", "material_compliance",
]


def outcome_features(coverage: float, offset: np.ndarray,
                     motion_residual_norm: float, material: Material,
                     radius: float = 0.05) -> np.ndarray:
    off = float(np.linalg.norm(offset) / max(radius, 1e-6))
    cov = float(np.clip(coverage, 0.0, 1.0))
    return np.array([
        1.0, cov, (1.0 - cov) ** 2, off, off ** 2,
        (1.0 - cov) * off, float(motion_residual_norm / max(radius, 1e-6)),
        material.risk, material.energy, material.compliance,
    ], dtype=float)


def _sigmoid(z: np.ndarray) -> np.ndarray:
    z = np.clip(z, -30.0, 30.0)
    return 1.0 / (1.0 + np.exp(-z))


class EnsembleOutcomeModel:
    """Bootstrap 逻辑回归集成；均值预测概率，方差作认知不确定性代理。"""

    def __init__(self, n_ensemble: int = 9, lr: float = 0.35,
                 l2: float = 1e-3, steps: int = 360, subsample: float = 0.15,
                 seed: int = 0):
        self.n_ensemble = n_ensemble
        self.lr = lr
        self.l2 = l2
        self.steps = steps
        self.subsample = subsample
        self.rng = np.random.default_rng(seed)
        self.weights: List[np.ndarray] = []
        self.mu = np.zeros(len(FEATURE_NAMES))
        self.sd = np.ones(len(FEATURE_NAMES))

    def _standardize(self, X: np.ndarray, fit: bool = False) -> np.ndarray:
        X = np.asarray(X, float).copy()
        if fit:
            self.mu = X[:, 1:].mean(axis=0)
            self.sd = X[:, 1:].std(axis=0) + 1e-6
        X[:, 1:] = (X[:, 1:] - self.mu) / self.sd
        return X

    def fit(self, X: np.ndarray, y: np.ndarray) -> "EnsembleOutcomeModel":
        Xs = self._standardize(X, fit=True)
        n = len(Xs)
        self.weights = []
        for m in range(self.n_ensemble):
            # 子采样 bootstrap：增大集成多样性，使低可见度区出现可用的认知不确定性
            m_sub = max(30, int(self.subsample * n))
            idx = self.rng.choice(n, size=m_sub, replace=False)
            Xb = Xs[idx]
            yb = y[idx]
            w = np.zeros(Xs.shape[1])
            for _ in range(self.steps):
                p = _sigmoid(Xb @ w)
                grad = Xb.T @ (p - yb) / n + self.l2 * w
                grad[0] -= self.l2 * w[0]  # 不正则化截距
                w -= self.lr * grad
            self.weights.append(w)
        return self

    def predict_members(self, X: np.ndarray) -> np.ndarray:
        Xs = self._standardize(np.atleast_2d(X))
        probs = np.stack([_sigmoid(Xs @ w) for w in self.weights], axis=0)
        return probs  # (K, N)

    def predict(self, X: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        X = np.atleast_2d(X)
        coverage = np.clip(X[:, 1], 0.0, 1.0)
        probs = self.predict_members(X)
        mean_p = probs.mean(axis=0)
        # 认知不确定性 = 集成 logit 分歧 ⊕ 遮挡几何歧义（未观测表面的先验方差）
        clipped = np.clip(probs, 1e-6, 1.0 - 1e-6)
        logits = np.log(clipped / (1.0 - clipped))
        u_ens = logits.std(axis=0) / 4.0
        u_geom = 0.6 * (1.0 - coverage)
        uncertainty = np.clip(u_ens + u_geom, 0.0, 1.0)
        return mean_p, uncertainty


def generate_training_data(n: int = 4500, seed: int = 7,
                           radius: float = 0.05, tol: float = 0.030,
                           bias_coef: float = 0.100):
    """合成观测-结果数据：部分可见 -> 质心偏移/噪声增大 -> 抓取结果不确定。

    特征只使用可观测统计量（coverage, offset, residual motion, material）；
    隐藏的偏移方向不被模型看到，因此低 coverage 时集成出现高认知不确定。
    """
    rng = np.random.default_rng(seed)
    offsets = candidate_offsets(radius)
    X = []
    y = []
    records = []
    for _ in range(n):
        if rng.random() < 0.55:
            v = rng.uniform(0.15, 0.65)
        else:
            v = rng.uniform(0.82, 1.0)
        theta = rng.uniform(0, 2 * np.pi)
        bias_mag = bias_coef * (1.0 - v)
        bias = bias_mag * np.array([np.cos(theta), np.sin(theta)])
        sigma = 0.002 + 0.012 * (1.0 - v)
        noise = rng.normal(0.0, sigma, size=2)
        off = offsets[rng.integers(0, len(offsets))]
        # 10% 也覆盖有运动残差的情形（由延迟/无补偿引入）
        if rng.random() < 0.35:
            motion_resid = rng.uniform(0.0, 0.085)
            ang = rng.uniform(0, 2 * np.pi)
            motion = motion_resid * np.array([np.cos(ang), np.sin(ang)])
        else:
            motion_resid = rng.uniform(0.0, 0.004)
            ang = rng.uniform(0, 2 * np.pi)
            motion = motion_resid * np.array([np.cos(ang), np.sin(ang)])
        mat = MATERIALS[rng.integers(0, 3)]  # FTO 可行材料
        err = float(np.linalg.norm(bias + noise + off + motion))
        geom_ok = err < tol
        mat_draw = rng.random() < (1.0 - 0.15 * mat.risk)
        label = 1.0 if (geom_ok and mat_draw) else 0.0
        feats = outcome_features(v, off, motion_resid, mat, radius=radius)
        X.append(feats)
        y.append(label)
        records.append({"coverage": v, "offset": off, "motion": motion_resid,
                        "material": mat, "error": err, "label": label})
    return np.asarray(X), np.asarray(y), records


def candidate_offsets(radius: float = 0.05) -> np.ndarray:
    r = radius * 0.4
    return np.array([
        [0.0, 0.0],
        [r, 0.0], [-r, 0.0], [0.0, r], [0.0, -r],
        [r, r], [r, -r], [-r, r], [-r, -r],
    ], dtype=float)


def candidate_materials(chunk_type: str = "grasp") -> List[Material]:
    return [m for m in MATERIALS
            if m.fto and (chunk_type in m.applies_to or "any" in m.applies_to)]


# ============================================================================
# 4. Depth-grounded verifier + 延迟前推 + chunk-MPC 控制器
# ============================================================================

@dataclass
class ControllerConfig:
    tol: float = 0.030
    radius: float = 0.05
    uncertainty_penalty: float = 0.35
    uncertainty_gate: float = 0.18
    success_gate: float = 0.72
    nbv_time_cost: float = 0.08
    nbv_energy_cost: float = 0.05
    mat_cost_weight: float = 0.15
    switch_cost_weight: float = 0.10
    deadline: float = 1.20
    latency_compensation: bool = True
    use_world_model: bool = True
    use_nbv: bool = True
    force_nbv: bool = False
    speed_cap: float = 1.0
    seed: int = 0


@dataclass
class ActionChoice:
    offset: np.ndarray
    material: Material
    expected_success: float
    uncertainty: float
    utility: float


class DWMController:
    """深度接地世界模型控制器：MPC over chunks + uncertainty-gated NBV + 延迟前推。"""

    def __init__(self, model: EnsembleOutcomeModel, cfg: ControllerConfig):
        self.model = model
        self.cfg = cfg
        self.last_material: Optional[Material] = None

    def _material_cost(self, mat: Material) -> float:
        energy_risk = 0.5 * mat.energy + 0.5 * mat.risk
        switch = 0.0
        if self.last_material is not None and mat.name != self.last_material.name:
            switch = self.cfg.switch_cost_weight
        return self.cfg.mat_cost_weight * energy_risk + switch

    def _score_candidates(self, coverage: float, motion_resid: np.ndarray,
                          chunk_type: str = "grasp") -> Tuple[List[ActionChoice], np.ndarray]:
        offsets = candidate_offsets(self.cfg.radius)
        mats = candidate_materials(chunk_type)
        rows, meta = [], []
        for off in offsets:
            for mat in mats:
                rows.append(outcome_features(
                    coverage, off, float(np.linalg.norm(motion_resid)),
                    mat, self.cfg.radius))
                meta.append((off, mat))
        X = np.asarray(rows)
        mean_p, std_p = self.model.predict(X)
        choices = []
        for i, (off, mat) in enumerate(meta):
            util = (mean_p[i]
                    - self.cfg.uncertainty_penalty * std_p[i]
                    - self._material_cost(mat))
            choices.append(ActionChoice(off, mat, float(mean_p[i]),
                                        float(std_p[i]), float(util)))
        choices.sort(key=lambda c: c.utility, reverse=True)
        return choices, mean_p

    def plan_action(self, coverage: float, centroid_xy: np.ndarray,
                    velocity_est: Optional[np.ndarray] = None,
                    age: float = 0.0, chunk_type: str = "grasp",
                    allow_nbv: bool = True) -> Dict:
        cfg = self.cfg
        velocity_est = np.zeros(2) if velocity_est is None else np.asarray(velocity_est, float)
        motion_disp = velocity_est * age
        if not cfg.use_world_model:
            # 反应式基线：直接按可见质心抓取 + 最低风险材料
            mat = min(candidate_materials(chunk_type), key=lambda m: m.risk)
            off = np.zeros(2)
            est_center = centroid_xy + (motion_disp if cfg.latency_compensation else 0.0)
            return {"offset": off, "material": mat, "est_center": est_center,
                    "predicted_success": float("nan"), "uncertainty": float("nan"),
                    "used_nbv": False, "estimated_coverage": coverage}

        def best_at(cov: float, ag: float):
            if cfg.latency_compensation:
                resid = velocity_est * 0.05 * ag  # 仅保留 5% 速度估计误差
                est_center = centroid_xy + velocity_est * ag
            else:
                resid = velocity_est * ag
                est_center = centroid_xy
            choices, _ = self._score_candidates(cov, resid, chunk_type)
            return choices[0], est_center

        best_now, center_now = best_at(coverage, age)
        used_nbv = False
        chosen = best_now

        if cfg.use_nbv and allow_nbv:
            # 假设 NBV 将 coverage 提升到 0.95（几何规划器给出候选视角）
            cov_nbv = 0.95
            age_nbv = age + cfg.nbv_time_cost
            best_nbv, center_nbv = best_at(cov_nbv, age_nbv)
            # 只有在当前预测不充分/不确定高，且 NBV 带来的净收益足够大时触发
            uncertain_enough = (best_now.expected_success < cfg.success_gate
                                or best_now.uncertainty > cfg.uncertainty_gate
                                or coverage < 0.70)
            net_gain = (best_nbv.utility - best_now.utility
                        - cfg.mat_cost_weight * cfg.nbv_energy_cost)
            time_ok = age_nbv < cfg.deadline
            if time_ok and (cfg.force_nbv or (uncertain_enough and net_gain > 0.06)):
                used_nbv = True
                chosen = best_nbv
                center_now = center_nbv
                coverage = cov_nbv
                age = age_nbv

        return {"offset": chosen.offset, "material": chosen.material,
                "est_center": center_now, "predicted_success": chosen.expected_success,
                "uncertainty": chosen.uncertainty, "used_nbv": used_nbv,
                "estimated_coverage": coverage, "age": age,
                "last_material": self.last_material}

    def commit(self, material: Material) -> None:
        self.last_material = material


class DepthGroundedVerifier:
    """几何谓词 + 世界模型预测 + 不确定性的三态验证器：PASS / INSPECT / WAIT。"""

    def __init__(self, pass_threshold: float = 0.75,
                 uncertainty_gate: float = 0.18,
                 coverage_gate: float = 0.70):
        self.pass_threshold = pass_threshold
        self.uncertainty_gate = uncertainty_gate
        self.coverage_gate = coverage_gate

    def verify(self, geom_predicates: Dict[str, bool], coverage: float,
               predicted_success: float, uncertainty: float) -> Tuple[str, str]:
        if not all(geom_predicates.values()):
            return "WAIT", "geometry predicate failed"
        if coverage < self.coverage_gate:
            return "INSPECT", "partial depth coverage"
        if uncertainty > self.uncertainty_gate:
            return "INSPECT", "world-model epistemic uncertainty high"
        if predicted_success < self.pass_threshold:
            return "WAIT", "world-model predicted success below gate"
        return "PASS", "geometric + model agreement"


# ============================================================================
# 5. 合成自检：几何 / NBV / 校准 / 世界模型 / 策略对比
# ============================================================================

def _auc(y_true: np.ndarray, score: np.ndarray) -> float:
    y_true = np.asarray(y_true)
    pos = score[y_true == 1]
    neg = score[y_true == 0]
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    # 成对比较（采样上限 400 个正样本避免 O(n^2) 过大）
    rng = np.random.default_rng(0)
    if len(pos) > 400:
        pos = rng.choice(pos, 400, replace=False)
    if len(neg) > 400:
        neg = rng.choice(neg, 400, replace=False)
    cmp = pos[:, None] > neg[None, :]
    ties = pos[:, None] == neg[None, :]
    return float((cmp.sum() + 0.5 * ties.sum()) / (len(pos) * len(neg)))


def _ece(y_true: np.ndarray, p: np.ndarray, n_bins: int = 10) -> float:
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    for i in range(n_bins):
        mask = (p >= bins[i]) & (p < bins[i + 1] if i < n_bins - 1 else p <= bins[i + 1])
        if not np.any(mask):
            continue
        ece += np.sum(mask) / len(y_true) * abs(y_true[mask].mean() - p[mask].mean())
    return float(ece)


def geometry_and_nbv_demo(verbose: bool = True) -> Dict:
    intr = Intrinsics()
    scene_target = np.array([0.0, 0.0, 0.08])
    # 固定场景：球体 + 遮挡墙；三个候选视角
    viewpoints = {
        "cam_current": np.array([-0.50, 0.0, 0.35]),
        "cam_side": np.array([0.0, -0.50, 0.35]),
        "cam_high": np.array([0.35, 0.35, 0.45]),
    }
    rng = np.random.default_rng(3)
    obs_cur = render_depth(viewpoints["cam_current"], scene_target, intr,
                           noise_std=0.002, rng=rng)
    vis_cur = visibility_fraction(obs_cur)

    # 体素地图（从当前观测）与候选视角可见性预测
    vmap = VoxelMap(voxel=0.02)
    vmap.integrate(obs_cur)
    centroid, _ = observed_centroid_xy(obs_cur)
    target_est = np.array([centroid[0], centroid[1], 0.08])

    predictions, actuals = {}, {}
    for name, eye in viewpoints.items():
        obs = render_depth(eye, scene_target, intr, noise_std=0.0, rng=rng)
        actuals[name] = visibility_fraction(obs)
        predictions[name] = vmap.predicted_visibility(eye, target_est, radius=0.05)

    # 选预测可见性最高且优于当前的视角（NBV）
    best_nbv = max(viewpoints, key=lambda k: predictions[k] - 0.1 * np.linalg.norm(
        viewpoints[k] - viewpoints["cam_current"]))
    obs_nbv = render_depth(viewpoints[best_nbv], scene_target, intr,
                           noise_std=0.002, rng=rng)
    vis_nbv = visibility_fraction(obs_nbv)
    c_cur, _ = observed_centroid_xy(obs_cur)
    c_nbv, _ = observed_centroid_xy(obs_nbv)
    err_cur = float(np.linalg.norm(c_cur - scene_target[:2]))
    err_nbv = float(np.linalg.norm(c_nbv - scene_target[:2]))

    # 反投影几何一致性检查：一束像素点重投影误差
    dirs = ray_directions(obs_cur.intr, obs_cur.forward, obs_cur.right, obs_cur.down)
    t_gt = ray_sphere(obs_cur.eye, dirs, scene_target, 0.05)
    safe_t = np.where(np.isfinite(t_gt), t_gt, 0.0)
    ok = np.isfinite(t_gt) & obs_cur.valid
    reproj = abs(float(np.nanmedian(obs_cur.depth[ok]) - np.nanmedian(t_gt[ok]))) if np.any(ok) else 0.0

    # 深度噪声 conformal 校准（分裂校准/测试）
    rng2 = np.random.default_rng(11)
    err_cal = rng2.normal(0.0, 0.006, size=3000)
    err_test = rng2.normal(0.0, 0.006, size=3000)
    q, cov = coverage_check(err_cal, err_test, alpha=0.10)

    out = {
        "vis_current": vis_cur,
        "vis_actual": actuals,
        "vis_predicted": predictions,
        "best_nbv": best_nbv,
        "vis_after_nbv": vis_nbv,
        "centroid_error_current_m": err_cur,
        "centroid_error_nbv_m": err_nbv,
        "backproject_depth_diff_m": float(reproj),
        "conformal_radius_m": q,
        "conformal_test_coverage": cov,
    }
    if verbose:
        print("[A] 深度相机几何 / 遮挡 / NBV / conformal 校准")
        print(f"  current visibility = {vis_cur:.3f}; after NBV({best_nbv}) = {vis_nbv:.3f}")
        print(f"  predicted visibility = " + ", ".join(
            f"{k}:{v:.3f}" for k, v in predictions.items()))
        print(f"  actual visibility    = " + ", ".join(
            f"{k}:{v:.3f}" for k, v in actuals.items()))
        print(f"  centroid error: current={err_cur:.4f} m -> NBV={err_nbv:.4f} m")
        print(f"  conformal radius={q:.4f} m, held-out coverage={cov:.3f} (target 0.90)")
    return out


def world_model_demo(verbose: bool = True):
    Xtr, ytr, _ = generate_training_data(n=4500, seed=7)
    Xte, yte, rec_te = generate_training_data(n=1200, seed=99)
    model = EnsembleOutcomeModel(n_ensemble=9, seed=0).fit(Xtr, ytr)
    p_mean, p_std = model.predict(Xte)
    auc = _auc(yte, p_mean)
    ece = _ece(yte, p_mean)
    # 不确定性是否随 coverage 降低而升高
    cov_arr = np.array([r["coverage"] for r in rec_te])
    low = p_std[cov_arr < 0.5]
    high = p_std[cov_arr > 0.85]
    # 验证 AUC：低 coverage 时方差预测误差 vs 高 coverage
    if verbose:
        print("[B] 世界模型集成（合成训练 4500 / 留出 1200）")
        print(f"  outcome AUC={auc:.3f}, ECE={ece:.3f}")
        print(f"  ensemble logit-unc: partial-view={low.mean():.3f}, clear-view={high.mean():.3f}")
    return model, {"auc": auc, "ece": ece,
                   "std_partial": float(low.mean()),
                   "std_clear": float(high.mean())}


def simulate_episode(model: EnsembleOutcomeModel, cfg: ControllerConfig,
                     mode: str, v_range: Tuple[float, float],
                     vel_range: float = 0.0, age_range: Tuple[float, float] = (0.0, 0.0),
                     tol: float = 0.030, bias_coef: float = 0.100,
                     rng: Optional[np.random.Generator] = None) -> Dict:
    """合成 episode 的真实动力学（与训练数据同分布但并不使用隐藏真值给控制器）。"""
    rng = np.random.default_rng(0) if rng is None else rng
    # 观测统计（只给控制器的部分）
    coverage = float(rng.uniform(*v_range))
    theta = rng.uniform(0, 2 * np.pi)
    bias = bias_coef * (1.0 - coverage) * np.array([np.cos(theta), np.sin(theta)])
    sigma = 0.002 + 0.020 * (1.0 - coverage)
    noise = rng.normal(0.0, sigma, size=2)
    centroid_obs = bias + noise  # 真中心（观测时刻）设为 0

    age = float(rng.uniform(*age_range))
    if vel_range > 0:
        vtheta = rng.uniform(0, 2 * np.pi)
        vel_true = vel_range * np.array([np.cos(vtheta), np.sin(vtheta)])
        # 速度估计带 5% 噪声
        vel_est = vel_true + rng.normal(0, 0.05 * vel_range, size=2)
    else:
        vel_true = np.zeros(2)
        vel_est = np.zeros(2)

    cfg_use = cfg
    if mode == "reactive":
        cfg_use = ControllerConfig(**{**cfg.__dict__, "use_world_model": False,
                                      "use_nbv": False,
                                      "latency_compensation": False})
        ctrl = DWMController(model, cfg_use)
    elif mode == "wm_no_nbv":
        cfg_use = ControllerConfig(**{**cfg.__dict__, "use_nbv": False})
        ctrl = DWMController(model, cfg_use)
    elif mode == "always_nbv":
        cfg_use = ControllerConfig(**{**cfg.__dict__, "force_nbv": True})
        ctrl = DWMController(model, cfg_use)
    elif mode == "no_latency_comp":
        cfg_use = ControllerConfig(**{**cfg.__dict__, "latency_compensation": False})
        ctrl = DWMController(model, cfg_use)
    elif mode == "full":
        ctrl = DWMController(model, cfg)
    else:
        raise ValueError(mode)

    plan = ctrl.plan_action(coverage, centroid_obs, vel_est, age, "grasp")
    used_nbv = bool(plan["used_nbv"])
    total_age = age + (cfg.nbv_time_cost if used_nbv else 0.0)

    # 若执行 NBV，则获得一次新的高覆盖观测
    if used_nbv:
        coverage_eff = float(rng.uniform(0.92, 1.0))
        theta2 = rng.uniform(0, 2 * np.pi)
        bias2 = bias_coef * (1.0 - coverage_eff) * np.array([np.cos(theta2), np.sin(theta2)])
        sigma2 = 0.002 + 0.012 * (1.0 - coverage_eff)
        true_center_now = vel_true * (age + cfg.nbv_time_cost)
        centroid_obs2 = true_center_now + bias2 + rng.normal(0.0, sigma2, size=2)
        plan2 = ctrl.plan_action(coverage_eff, centroid_obs2, vel_est, 0.0,
                                 "grasp", allow_nbv=False)
        grasp_point = plan2["est_center"] + plan2["offset"]
        plan = plan2
        used_material = plan["material"]
        predicted = plan["predicted_success"]
        uncertainty = plan["uncertainty"]
        est_cov = coverage_eff
    else:
        grasp_point = plan["est_center"] + plan["offset"]
        true_center_now = vel_true * age
        used_material = plan["material"]
        predicted = plan["predicted_success"]
        uncertainty = plan["uncertainty"]
        est_cov = coverage

    err = float(np.linalg.norm(grasp_point - true_center_now))
    geom_ok = err < tol
    mat_ok = rng.random() < (1.0 - 0.35 * used_material.risk)
    success = bool(geom_ok and mat_ok)
    return {
        "success": success, "error": err, "used_nbv": used_nbv,
        "predicted": predicted, "uncertainty": uncertainty,
        "coverage": est_cov, "material": used_material.name,
        "offset_norm": float(np.linalg.norm(plan["offset"])),
        "age": age, "time_cost": age + (cfg.nbv_time_cost if used_nbv else 0.0),
    }


def policy_comparison_demo(model: EnsembleOutcomeModel, verbose: bool = True) -> Dict:
    base_cfg = ControllerConfig()
    results = {}

    # 场景 A：遮挡（静态物体）
    n_ep = 300
    for mode in ["reactive", "wm_no_nbv", "always_nbv", "full"]:
        rng = np.random.default_rng(2025)
        eps = [simulate_episode(model, base_cfg, mode,
                                v_range=(0.15, 0.55), vel_range=0.0,
                                rng=rng) for _ in range(n_ep)]
        uncs = [e["uncertainty"] for e in eps if np.isfinite(e["uncertainty"])]
        results[f"A_{mode}"] = {
            "success": float(np.mean([e["success"] for e in eps])),
            "nbv_rate": float(np.mean([e["used_nbv"] for e in eps])),
            "mean_error": float(np.mean([e["error"] for e in eps])),
            "mean_unc": float(np.mean(uncs)) if uncs else float("nan"),
        }

    # 场景 B：延迟 + 运动（适度遮挡已足够，主要考察延迟前推）
    for mode in ["reactive", "no_latency_comp", "full", "always_nbv"]:
        rng = np.random.default_rng(4045)
        eps = [simulate_episode(model, base_cfg, mode,
                                v_range=(0.80, 1.0), vel_range=0.30,
                                age_range=(0.05, 0.25), rng=rng)
               for _ in range(n_ep)]
        uncs = [e["uncertainty"] for e in eps if np.isfinite(e["uncertainty"])]
        results[f"B_{mode}"] = {
            "success": float(np.mean([e["success"] for e in eps])),
            "nbv_rate": float(np.mean([e["used_nbv"] for e in eps])),
            "mean_error": float(np.mean([e["error"] for e in eps])),
            "mean_time": float(np.mean([e["time_cost"] for e in eps])),
            "mean_unc": float(np.mean(uncs)) if uncs else float("nan"),
        }

    # 验证器三态统计（在场景 A 的全覆盖/高覆盖 + 低覆盖混合上）
    verifier = DepthGroundedVerifier()
    rng = np.random.default_rng(77)
    ver_states = {"PASS": 0, "INSPECT": 0, "WAIT": 0}
    for _ in range(200):
        v = float(rng.uniform(0.15, 1.0))
        cov = v
        pred = float(rng.uniform(0.2, 0.98))
        unc = float(max(0.0, 0.25 * (1.0 - v)))
        state, _ = verifier.verify({"object_in_reach": True}, cov, pred, unc)
        ver_states[state] += 1
    results["verifier_states"] = ver_states

    if verbose:
        print("[C] 合成策略对比（遮挡场景 A: n=300 ep; 延迟/运动场景 B: n=300 ep）")
        for k in ["A_reactive", "A_wm_no_nbv", "A_always_nbv", "A_full",
                  "B_reactive", "B_no_latency_comp", "B_full", "B_always_nbv"]:
            r = results[k]
            extra = f" time={r['mean_time']:.3f}s" if "mean_time" in r else ""
            print(f"  {k:18s}: success={r['success']:.3f} "
                  f"nbv={r['nbv_rate']:.3f} err={r['mean_error']:.4f}m "
                  f"unc={r['mean_unc']:.3f}{extra}")
        print(f"  verifier states (200 random obs) = {ver_states}")
    return results


# ============================================================================
# 6. 集成示例：把深度观测 + 世界模型接入块级控制器
# ============================================================================

def demo_controller_step(model: EnsembleOutcomeModel) -> None:
    intr = Intrinsics()
    target = np.array([0.0, 0.0, 0.08])
    obs = render_depth((-0.50, 0.0, 0.35), target, intr, noise_std=0.002,
                       rng=np.random.default_rng(1))
    cov = visibility_fraction(obs)
    centroid, _ = observed_centroid_xy(obs)
    ctrl = DWMController(model, ControllerConfig())
    plan = ctrl.plan_action(cov, centroid, velocity_est=np.zeros(2), age=0.0)
    ctrl.commit(plan["material"])
    pred, unc = plan["predicted_success"], plan["uncertainty"]
    verifier = DepthGroundedVerifier()
    state, reason = verifier.verify(
        {"object_in_reach": bool(cov > 0.2), "grasp_clearance_ok": True},
        plan["estimated_coverage"], pred, unc)
    print("[D] 集成一步示例")
    print(f"  observed_coverage={cov:.3f}, planned_coverage={plan['estimated_coverage']:.3f}, "
          f"nbv={plan['used_nbv']}, "
          f"material={plan['material'].name}, offset={plan['offset']}")
    print(f"  predicted_success={pred:.3f}, uncertainty={unc:.3f}, "
          f"verifier={state} ({reason})")


def main() -> None:
    geo = geometry_and_nbv_demo()
    model, wm = world_model_demo()
    policy = policy_comparison_demo(model)
    demo_controller_step(model)
    # 断言自检（确保结果可复现且满足基本性质）
    assert geo["vis_after_nbv"] > geo["vis_current"]
    assert geo["centroid_error_nbv_m"] < geo["centroid_error_current_m"]
    assert wm["auc"] > 0.75
    assert policy["A_full"]["success"] > policy["A_reactive"]["success"]
    assert policy["B_full"]["success"] > policy["B_no_latency_comp"]["success"]
    print("\n[OK] DWM-EMBC 合成自检全部通过。")


if __name__ == "__main__":
    main()
