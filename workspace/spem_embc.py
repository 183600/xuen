"""SimPose-EMBC: Virtual-Simulation x 6-DoF Pose-Estimation Embodied Controller.

Self-contained synthetic prototype (numpy + stdlib only).

Pipeline
--------
1. SE(3) pose belief with right-perturbation EKF-style fusion (translation +
   rotation covariance, 6-DoF).
2. Active viewpoint selection by expected information gain per capture cost.
3. Virtual-simulation chunk verifier: Monte-Carlo rollouts of a candidate
   chunk under sampled pose errors and randomized contact physics produce a
   finite-sample certificate (success / safety probability).
4. Online sim-to-real calibration: failures that contradict high simulated
   confidence inflate the planning covariance (unmodeled pose bias / slip).
5. Pose-grounded pose-sensitive material selection (FTO hard constraint),
   chunk rollback on verification failure, and pose-gated event milestones.
6. Comparative benchmark: nominal / high-occlusion / sim-to-real-gap, across
   5 controller variants and multiple seeds.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import math
import numpy as np


# ==================== 1. SE(3) utilities ====================

def skew(v: np.ndarray) -> np.ndarray:
    x, y, z = float(v[0]), float(v[1]), float(v[2])
    return np.array([[0.0, -z, y], [z, 0.0, -x], [-y, x, 0.0]])


def so3_exp(w: np.ndarray) -> np.ndarray:
    th = float(np.linalg.norm(w))
    if th < 1e-12:
        return np.eye(3) + skew(w)
    K = skew(w / th)
    return np.eye(3) + math.sin(th) * K + (1.0 - math.cos(th)) * (K @ K)


def so3_log(R: np.ndarray) -> np.ndarray:
    c = float(np.clip((np.trace(R) - 1.0) / 2.0, -1.0, 1.0))
    th = math.acos(c)
    if th < 1e-8:
        return 0.5 * np.array([R[2, 1] - R[1, 2],
                               R[0, 2] - R[2, 0],
                               R[1, 0] - R[0, 1]])
    if math.pi - th < 1e-4:
        vals, vecs = np.linalg.eig(R + np.eye(3))
        axis = np.real(vecs[:, int(np.argmax(vals))])
        axis = axis / (np.linalg.norm(axis) + 1e-12)
        return th * axis
    W = (th / (2.0 * math.sin(th))) * (R - R.T)
    return np.array([W[2, 1], W[0, 2], W[1, 0]])


@dataclass
class Pose:
    R: np.ndarray = field(default_factory=lambda: np.eye(3))
    t: np.ndarray = field(default_factory=lambda: np.zeros(3))

    def compose(self, other: "Pose") -> "Pose":
        return Pose(self.R @ other.R, self.R @ other.t + self.t)

    def inverse(self) -> "Pose":
        Rt = self.R.T
        return Pose(Rt, -Rt @ self.t)


def se3_exp(delta: np.ndarray) -> Pose:
    dt, dw = delta[:3], delta[3:]
    return Pose(so3_exp(dw), np.asarray(dt, dtype=float))


def se3_log(T: Pose) -> np.ndarray:
    return np.concatenate([T.t, so3_log(T.R)])


def pose_errors(T_hat: Pose, T_true: Pose) -> Tuple[float, float]:
    """Return (translation error in m, rotation error in rad)."""
    e = se3_log(T_hat.inverse().compose(T_true))
    return float(np.linalg.norm(e[:3])), float(np.linalg.norm(e[3:]))


def random_pose(rng: np.random.Generator) -> Pose:
    ang = rng.normal(0.0, 0.25, size=3)
    t = rng.uniform([0.35, -0.20, 0.05], [0.65, 0.20, 0.25])
    return Pose(so3_exp(ang), t)


# ==================== 2. Pose belief ====================

def diag6(trans_std: float, rot_std: float) -> np.ndarray:
    return np.diag([trans_std ** 2] * 3 + [rot_std ** 2] * 3)


def _chol_psd(cov: np.ndarray) -> np.ndarray:
    cov = 0.5 * (cov + cov.T)
    vals, vecs = np.linalg.eigh(cov)
    vals = np.clip(vals, 1e-12, None)
    return vecs @ np.diag(np.sqrt(vals)) @ vecs.T


class PoseBelief:
    """Gaussian belief on SE(3) in right-perturbation tangent coordinates."""

    def __init__(self, T: Pose, cov: np.ndarray):
        self.T = Pose(T.R.copy(), T.t.copy())
        self.cov = 0.5 * (cov + cov.T)

    def clone(self) -> "PoseBelief":
        return PoseBelief(self.T, self.cov.copy())

    def posterior_cov(self, meas_cov: np.ndarray) -> np.ndarray:
        P_inv = np.linalg.inv(self.cov)
        R_inv = np.linalg.inv(meas_cov)
        P_new = np.linalg.inv(P_inv + R_inv)
        return 0.5 * (P_new + P_new.T)

    def update(self, meas: Pose, meas_cov: np.ndarray) -> None:
        r = se3_log(self.T.inverse().compose(meas))
        S = self.cov + meas_cov
        K = self.cov @ np.linalg.inv(S)
        delta = K @ r
        self.T = self.T.compose(se3_exp(delta))
        I = np.eye(6)
        A = I - K
        self.cov = A @ self.cov @ A.T + K @ meas_cov @ K.T
        self.cov = 0.5 * (self.cov + self.cov.T)

    def sample_entries(self, rng: np.random.Generator, n: int,
                       extra_cov: Optional[np.ndarray] = None) -> np.ndarray:
        cov = self.cov if extra_cov is None else self.cov + extra_cov
        L = _chol_psd(cov)
        return rng.standard_normal((n, 6)) @ L.T


# ==================== 3. Viewpoints / active perception ====================

@dataclass
class Viewpoint:
    name: str
    trans_std: float
    rot_std: float
    cost: float

    def meas_cov(self, noise_scale: float = 1.0) -> np.ndarray:
        return diag6(self.trans_std * noise_scale, self.rot_std * noise_scale)


VIEWPOINTS = [
    Viewpoint("front", 0.010, 0.050, 1.0),
    Viewpoint("side", 0.013, 0.065, 1.0),
    Viewpoint("top", 0.0075, 0.050, 1.8),
    Viewpoint("wrist", 0.0055, 0.035, 2.5),
    Viewpoint("far", 0.024, 0.120, 0.4),
]


def logdet(cov: np.ndarray) -> float:
    sign, val = np.linalg.slogdet(cov)
    return float(val) if sign > 0 else -1e18


def expected_information_gain(belief: PoseBelief, vp: Viewpoint,
                              noise_scale: float) -> float:
    P = belief.cov
    P_post = belief.posterior_cov(vp.meas_cov(noise_scale))
    return 0.5 * (logdet(P) - logdet(P_post))


def choose_active_view(belief: PoseBelief, available: List[Viewpoint],
                       noise_scale: float, lam_cost: float = 0.12,
                       min_gain: float = 0.35,
                       extra_cov: Optional[np.ndarray] = None) -> Optional[Viewpoint]:
    P = belief.cov if extra_cov is None else belief.cov + extra_cov
    best, best_util = None, min_gain
    for vp in available:
        P_post = belief.posterior_cov(vp.meas_cov(noise_scale))
        ig = 0.5 * (logdet(P) - logdet(P_post))
        util = ig - lam_cost * vp.cost
        if util > best_util:
            best, best_util = vp, util
    return best


# ==================== 4. Materials ====================

@dataclass
class Material:
    name: str
    kind: str
    energy: float
    risk: float
    pos_tol: float
    rot_tol: float
    slip: float
    fto: bool
    switch_cost: Dict[str, float] = field(default_factory=dict)

    def switch_cost_to(self, other: Optional["Material"]) -> float:
        if other is None:
            return 0.0
        return self.switch_cost.get(other.name, 0.4)


def build_materials() -> Dict[str, Material]:
    return {
        "soft_gripper": Material(
            "soft_gripper", "gripper", energy=0.40, risk=0.15,
            pos_tol=0.030, rot_tol=0.25, slip=0.12, fto=True,
            switch_cost={"hard_gripper": 0.8, "low_impedance": 0.3}),
        "hard_gripper": Material(
            "hard_gripper", "gripper", energy=0.55, risk=0.30,
            pos_tol=0.016, rot_tol=0.12, slip=0.02, fto=True,
            switch_cost={"soft_gripper": 0.8, "low_impedance": 0.5}),
        "low_impedance": Material(
            "low_impedance", "impedance", energy=0.35, risk=0.20,
            pos_tol=0.024, rot_tol=0.20, slip=0.06, fto=True,
            switch_cost={"soft_gripper": 0.3, "hard_gripper": 0.5}),
        "magnetic_gripper": Material(
            "magnetic_gripper", "gripper", energy=0.30, risk=0.10,
            pos_tol=0.020, rot_tol=0.15, slip=0.005, fto=False,
            switch_cost={"soft_gripper": 0.6, "hard_gripper": 0.4}),
        "high_impedance": Material(
            "high_impedance", "impedance", energy=0.50, risk=0.25,
            pos_tol=0.014, rot_tol=0.11, slip=0.015, fto=True,
            switch_cost={"low_impedance": 0.4}),
    }


# ==================== 5. Virtual simulation / certificates ====================

@dataclass
class ChunkSpec:
    name: str            # reach / grasp / place
    pos_tol: Optional[float] = None
    rot_tol: Optional[float] = None
    slip_factor: float = 0.0
    uses_material: bool = False


CHUNKS = [
    ChunkSpec("reach", pos_tol=0.050, rot_tol=0.50),
    ChunkSpec("grasp", slip_factor=1.0, uses_material=True),
    ChunkSpec("place", pos_tol=0.022, rot_tol=0.16, slip_factor=0.5,
              uses_material=True),
]

SAFE_POS = 0.045
SAFE_ROT = 0.35


def _maxwell_cdf_3d(x: float) -> float:
    """P(||N(0, I_3)||^2 <= x) = chi2_3 CDF = erf(sqrt(x/2)) - sqrt(2x/pi) e^{-x/2}."""
    if x <= 0:
        return 0.0
    return math.erf(math.sqrt(x / 2.0)) - math.sqrt(2.0 * x / math.pi) * math.exp(-x / 2.0)


def analytic_success_prob(belief: PoseBelief, chunk: ChunkSpec,
                          mat: Optional[Material]) -> float:
    """Closed-form Gaussian (isotropic luxury approximation) baseline."""
    cov = belief.cov
    var_t = float(np.mean(np.diag(cov)[:3]))
    var_r = float(np.mean(np.diag(cov)[3:]))
    if chunk.uses_material:
        pos_tol, rot_tol = mat.pos_tol, mat.rot_tol
        slip = mat.slip * chunk.slip_factor
    else:
        pos_tol, rot_tol, slip = chunk.pos_tol, chunk.rot_tol, 0.0
    p_pos = _maxwell_cdf_3d(pos_tol ** 2 / max(var_t, 1e-12))
    p_rot = _maxwell_cdf_3d(rot_tol ** 2 / max(var_r, 1e-12))
    return float(np.clip(p_pos * p_rot * (1.0 - slip), 0.0, 1.0))


@dataclass
class SimCertificate:
    p_success: float
    p_safe: float          # probability of no safety violation
    n_rollouts: int
    p_lcb: float           # Hoeffding lower confidence bound on p_success

    def accepted(self, min_success: float = 0.62,
                 min_safe: float = 0.97) -> bool:
        return self.p_lcb >= min_success and self.p_safe >= min_safe


def simulate_chunk(chunk: ChunkSpec, mat: Optional[Material],
                   belief: PoseBelief, n: int, rng: np.random.Generator,
                   extra_cov: Optional[np.ndarray] = None,
                   slip_scale: float = 1.0,
                   alpha: float = 0.05) -> SimCertificate:
    """Monte-Carlo virtual-simulation rollouts for a candidate chunk."""
    eps = belief.sample_entries(rng, n, extra_cov=extra_cov)
    pos_err = np.linalg.norm(eps[:, :3], axis=1)
    rot_err = np.linalg.norm(eps[:, 3:], axis=1)
    if chunk.uses_material:
        pos_tol, rot_tol = mat.pos_tol, mat.rot_tol
        slip = mat.slip * chunk.slip_factor * slip_scale
    else:
        pos_tol, rot_tol = chunk.pos_tol, chunk.rot_tol
        slip = 0.0
    in_tol = (pos_err <= pos_tol) & (rot_err <= rot_tol)
    if slip > 0.0:
        held = rng.random(n) >= slip
        success = in_tol & held
    else:
        success = in_tol
    # Safety violation: gross misalignment while approaching a fragile object.
    unsafe = (pos_err > SAFE_POS) | (rot_err > SAFE_ROT)
    p_succ = float(np.mean(success))
    p_safe = float(np.mean(~unsafe))
    # Hoeffding: P(p_true < p_hat - eps) <= alpha, eps=sqrt(log(1/alpha)/(2n))
    eps_hoeff = math.sqrt(math.log(1.0 / alpha) / (2.0 * n))
    p_lcb = float(np.clip(p_succ - eps_hoeff, 0.0, 1.0))
    return SimCertificate(p_succ, p_safe, n, p_lcb)


# ==================== 6. Controller ====================

@dataclass
class ControllerConfig:
    name: str
    active_view: bool
    use_simulation: bool
    calibrate: bool = False
    max_views: int = 2
    n_sim_rollouts: int = 96
    min_success: float = 0.62
    min_safe: float = 0.97
    extra_assumed_noise: bool = False


@dataclass
class EpisodeResult:
    success: bool
    safety_violation: bool
    views_used: int
    chunks_passed: int
    final_pos_err: float
    final_rot_err: float
    materials_used: List[str]
    sim_rollouts: int
    certificates_rejected: int


class SimPoseController:
    def __init__(self, cfg: ControllerConfig, rng: np.random.Generator):
        self.cfg = cfg
        self.rng = rng
        self.materials = build_materials()
        self.last_material: Optional[Material] = None
        # Online calibration state: unmodeled translation/rotation error (std).
        self.gap_std_t = 0.0
        self.gap_std_r = 0.0
        self.calib_history: List[float] = []

    # ----- belief acquisition -----

    def acquire_belief(self, T_true: Pose, scenario: "Scenario",
                       prior: Pose) -> Tuple[PoseBelief, int]:
        belief = PoseBelief(prior, diag6(0.040, 0.25))
        available = list(VIEWPOINTS)
        views = 0
        if self.cfg.active_view:
            while views < self.cfg.max_views:
                extra = self.extra_cov() if self.cfg.calibrate else None
                vp = choose_active_view(belief, available, scenario.noise_scale,
                                        extra_cov=extra)
                if vp is None:
                    break
                belief.update(self._observe(T_true, vp, scenario),
                              vp.meas_cov(scenario.noise_scale))
                available.remove(vp)
                views += 1
        else:
            vp = VIEWPOINTS[0]  # fixed single "front" view
            belief.update(self._observe(T_true, vp, scenario),
                          vp.meas_cov(scenario.noise_scale))
            views = 1
        return belief, views

    def _observe(self, T_true: Pose, vp: Viewpoint,
                 scenario: "Scenario") -> Pose:
        noise = self.rng.normal(0.0, 1.0, size=6)
        noise[:3] *= vp.trans_std * scenario.noise_scale
        noise[3:] *= vp.rot_std * scenario.noise_scale
        # Systematic unmodeled extrinsic bias (sim-to-real gap).
        noise[:3] += scenario.pose_bias_t
        noise[3:] += scenario.pose_bias_r
        return T_true.compose(se3_exp(noise))

    def extra_cov(self) -> np.ndarray:
        return diag6(self.gap_std_t, self.gap_std_r)

    # ----- material selection -----

    def select_material(self, chunk: ChunkSpec, belief: PoseBelief,
                        certs: Dict[str, SimCertificate]) -> Tuple[Material, SimCertificate]:
        candidates = []
        for mat in self.materials.values():
            if not mat.fto:
                continue  # FTO hard constraint
            if self.cfg.use_simulation:
                cert = certs[mat.name]
                p = cert.p_success
            else:
                p = analytic_success_prob(belief, chunk, mat)
                cert = SimCertificate(p, 1.0, 0, p)
            sw = mat.switch_cost_to(self.last_material)
            utility = (p - 0.08 * mat.energy - 0.05 * mat.risk
                       - 0.03 * sw)
            if chunk.uses_material:
                candidates.append((utility, p, mat, cert))
            else:
                # material only affects slip on place; still choose by utility
                candidates.append((utility, p, mat, cert))
        candidates.sort(key=lambda x: x[0], reverse=True)
        if self.cfg.use_simulation:
            for util, p, mat, cert in candidates:
                if cert.accepted(self.cfg.min_success, self.cfg.min_safe):
                    return mat, cert
            # No certified material: choose highest-success fallback.
            candidates.sort(key=lambda x: x[1], reverse=True)
            return candidates[0][2], candidates[0][3]
        return candidates[0][2], candidates[0][3]

    # ----- full chunk decision -----

    def plan_chunk(self, chunk: ChunkSpec, T_true: Pose, scenario: "Scenario",
                   prior: Pose
                   ) -> Tuple[PoseBelief, Material, SimCertificate, int, int, int, bool]:
        belief, views = self.acquire_belief(T_true, scenario, prior)
        rejected = 0
        total_rollouts = 0
        certified = True
        while True:
            certs: Dict[str, SimCertificate] = {}
            total_rollouts = 0
            if self.cfg.use_simulation:
                extra = self.extra_cov() if self.cfg.calibrate else None
                for name, mat in self.materials.items():
                    if not mat.fto:
                        continue
                    c = simulate_chunk(chunk, mat, belief,
                                       self.cfg.n_sim_rollouts, self.rng,
                                       extra_cov=extra)
                    certs[name] = c
                    total_rollouts += self.cfg.n_sim_rollouts
            mat, cert = self.select_material(chunk, belief, certs)
            certified = (not self.cfg.use_simulation) or cert.accepted(
                self.cfg.min_success, self.cfg.min_safe)
            # If simulation rejects the best option, refine pose with another
            # active view before deciding to hold.
            if not certified:
                rejected += 1
                if self.cfg.active_view and views < self.cfg.max_views:
                    available = list(VIEWPOINTS)
                    extra = self.extra_cov() if self.cfg.calibrate else None
                    vp = choose_active_view(belief, available,
                                            scenario.noise_scale,
                                            extra_cov=extra)
                    if vp is not None:
                        belief.update(self._observe(T_true, vp, scenario),
                                      vp.meas_cov(scenario.noise_scale))
                        views += 1
                        continue
            break
        return belief, mat, cert, views, rejected, total_rollouts, certified

    def execute_chunk(self, chunk: ChunkSpec, mat: Material,
                      e_pos: float, e_rot: float,
                      scenario: "Scenario") -> Tuple[bool, bool]:
        """Real execution. Returns (success, safety_violation)."""
        if chunk.uses_material:
            pos_tol, rot_tol = mat.pos_tol, mat.rot_tol
            slip = mat.slip * chunk.slip_factor + scenario.extra_slip
        else:
            pos_tol, rot_tol = chunk.pos_tol, chunk.rot_tol
            slip = scenario.extra_slip * chunk.slip_factor
        within = (e_pos <= pos_tol) and (e_rot <= rot_tol)
        held = self.rng.random() >= slip
        success = within and held
        unsafe = (e_pos > SAFE_POS) or (e_rot > SAFE_ROT)
        return success, unsafe

    def calibrate(self, cert: SimCertificate, success: bool) -> None:
        if not self.cfg.calibrate:
            return
        surprise = max(0.0, cert.p_success - (1.0 if success else 0.0))
        if not success:
            # Inflate unmodeled error std; bounded for stability.
            self.gap_std_t = min(0.030, self.gap_std_t + 0.0030)
            self.gap_std_r = min(0.160, self.gap_std_r + 0.018)
        else:
            self.gap_std_t *= 0.85
            self.gap_std_r *= 0.85
        self.calib_history.append(surprise)

    # ----- episode -----

    def run_episode(self, scenario: "Scenario") -> EpisodeResult:
        T_true = random_pose(self.rng)
        prior = T_true.compose(se3_exp(self.rng.normal(
            0.0, 1.0, size=6) * np.concatenate([[0.035] * 3, [0.20] * 3])))
        views_total = 0
        sim_rollouts = 0
        rejected_total = 0
        chunks_passed = 0
        safety = False
        mats: List[str] = []
        for chunk in CHUNKS:
            belief, mat, cert, views, rejected, rollouts, certified = self.plan_chunk(
                chunk, T_true, scenario, prior)
            views_total += views
            rejected_total += rejected
            sim_rollouts += rollouts
            e_pos, e_rot = pose_errors(belief.T, T_true)
            if not certified:
                ok, unsafe = False, False  # uncertified chunk held safely
            else:
                ok, unsafe = self.execute_chunk(chunk, mat, e_pos, e_rot, scenario)
            self.calibrate(cert, ok)
            self.last_material = mat
            mats.append(mat.name)
            if unsafe:
                safety = True
            if ok:
                chunks_passed += 1
            else:
                # rollback current chunk only; one retry with fresh belief
                belief, mat, cert, views2, rejected2, rollouts2, certified2 = self.plan_chunk(
                    chunk, T_true, scenario, belief.T)
                views_total += views2
                rejected_total += rejected2
                sim_rollouts += rollouts2
                e_pos, e_rot = pose_errors(belief.T, T_true)
                if not certified2:
                    ok2, unsafe2 = False, False
                else:
                    ok2, unsafe2 = self.execute_chunk(chunk, mat, e_pos, e_rot,
                                                     scenario)
                self.calibrate(cert, ok2)
                self.last_material = mat
                if unsafe2:
                    safety = True
                if ok2:
                    chunks_passed += 1
                else:
                    break
        final_pos, final_rot = pose_errors(belief.T, T_true)
        success = chunks_passed == len(CHUNKS)
        return EpisodeResult(success, safety, views_total, chunks_passed,
                             final_pos, final_rot, mats, sim_rollouts,
                             rejected_total)


# ==================== 7. Scenarios & experiment ====================

@dataclass
class Scenario:
    name: str
    noise_scale: float = 1.0
    extra_slip: float = 0.0
    pose_bias_t: np.ndarray = field(default_factory=lambda: np.zeros(3))
    pose_bias_r: np.ndarray = field(default_factory=lambda: np.zeros(3))
    fragile: bool = True


def build_scenarios() -> List[Scenario]:
    return [
        Scenario("nominal"),
        Scenario("high_occlusion", noise_scale=2.2),
        Scenario("sim_real_gap", extra_slip=0.04,
                 pose_bias_t=np.array([0.020, 0.006, 0.0]),
                 pose_bias_r=np.array([0.075, 0.0, 0.0])),
    ]


CONFIGS = [
    ControllerConfig("B1_greedy_pose", active_view=False, use_simulation=False),
    ControllerConfig("B2_sim_fixed_view", active_view=False, use_simulation=True),
    ControllerConfig("B3_active_no_sim", active_view=True, use_simulation=False),
    ControllerConfig("B4_simpose_uncal", active_view=True, use_simulation=True,
                     calibrate=False),
    ControllerConfig("B5_simpose_full", active_view=True, use_simulation=True,
                     calibrate=True),
]


def run_benchmark(n_episodes: int = 20, stream_len: int = 8,
                  eval_tail: int = 4, base_seed: int = 0) -> None:
    scenarios = build_scenarios()
    header = (f"{'method':<22s} {'scenario':<15s} {'success':>7s} "
              f"{'95CI':>6s} {'unsafe':>7s} {'views':>6s} {'posErr':>8s} "
              f"{'rotErr':>8s} {'rollouts':>9s} {'reject':>6s}")
    print(header)
    print("-" * len(header))
    for sc in scenarios:
        for cfg in CONFIGS:
            succ, unsafe, views, pos, rot, rollouts, rejects = [], [], [], [], [], [], []
            for ep in range(n_episodes):
                ci = CONFIGS.index(cfg)
                si = scenarios.index(sc)
                rng = np.random.default_rng(base_seed + 1000 * ep
                                            + 17 * ci + 7 * si)
                ctrl = SimPoseController(cfg, rng)
                # Deployment stream: calibration persists across episodes;
                # measure the last eval_tail episodes after adaptation.
                tail = []
                for k in range(stream_len):
                    res = ctrl.run_episode(sc)
                    if k >= stream_len - eval_tail:
                        tail.append(res)
                for res in tail:
                    succ.append(float(res.success))
                    unsafe.append(float(res.safety_violation))
                    views.append(res.views_used)
                    pos.append(res.final_pos_err)
                    rot.append(res.final_rot_err)
                    rollouts.append(res.sim_rollouts)
                    rejects.append(res.certificates_rejected)
            n = len(succ)
            ci95 = 1.96 * float(np.std(succ)) / math.sqrt(max(1, n))
            print(f"{cfg.name:<22s} {sc.name:<15s} "
                  f"{np.mean(succ):7.3f} {ci95:6.3f} {np.mean(unsafe):7.3f} "
                  f"{np.mean(views):6.2f} {np.mean(pos):8.4f} "
                  f"{np.mean(rot):8.4f} {np.mean(rollouts):9.1f} "
                  f"{np.mean(rejects):6.2f}")
        print("-" * len(header))


def calibration_curve(n_seeds: int = 20, stream_len: int = 8) -> None:
    """Show online sim-to-real calibration learning on the gap scenario."""
    scen = build_scenarios()[2]
    cfg = CONFIGS[-1]
    per_ep = [[] for _ in range(stream_len)]
    gap_t = []
    for s in range(n_seeds):
        rng = np.random.default_rng(9000 + s)
        ctrl = SimPoseController(cfg, rng)
        for k in range(stream_len):
            res = ctrl.run_episode(scen)
            per_ep[k].append(float(res.success))
        gap_t.append(ctrl.gap_std_t)
    print("B5 sim_real_gap learning curve (success per episode index):")
    print("  " + " ".join(f"e{k}:{np.mean(v):.2f}" for k, v in enumerate(per_ep)))
    print(f"  converged gap_std_t = {np.mean(gap_t):.4f} m")


def demo() -> None:
    print("=" * 78)
    print("SimPose-EMBC demo: SE(3) belief + active view + virtual-sim certificate")
    print("=" * 78)
    rng = np.random.default_rng(7)
    sc = Scenario("nominal")
    T_true = random_pose(rng)
    prior = T_true.compose(se3_exp(rng.normal(0, 1, 6)
                                   * np.array([0.035] * 3 + [0.20] * 3)))
    for cfg in (CONFIGS[0], CONFIGS[4]):
        ctrl = SimPoseController(cfg, np.random.default_rng(11))
        belief, views = ctrl.acquire_belief(T_true, sc, prior)
        e_pos, e_rot = pose_errors(belief.T, T_true)
        certs = {}
        for name, mat in ctrl.materials.items():
            if mat.fto:
                certs[name] = simulate_chunk(CHUNKS[1], mat, belief, 128,
                                             np.random.default_rng(3))
        mat, cert = ctrl.select_material(CHUNKS[1], belief, certs)
        print(f"[{cfg.name}] views={views} err=({e_pos:.4f}m,{e_rot:.4f}rad) "
              f"selected={mat.name} p_sim={cert.p_success:.3f} "
              f"p_lcb={cert.p_lcb:.3f}")
    print("FTO filter: ",
          [n for n in build_materials() if not build_materials()[n].fto],
          "excluded from selection")
    print("-" * 78)
    run_benchmark()
    calibration_curve()


if __name__ == "__main__":
    demo()
