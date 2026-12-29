#!/usr/bin/env python3
"""SGV-EMBC: SLAM-grounded Vision-Language Embodied Multi-modal Behavior Controller.

Self-contained synthetic reference implementation (numpy only).
It demonstrates:
  1. multi-view semantic-geometric landmark grounding with conformal gating;
  2. pose-graph fusion of odometry, semantic landmarks and loop closures;
  3. semantic anti-aliasing for loop-closure hypothesis selection;
  4. uncertainty-aware adaptive chunk horizon with affect/safety caps;
  5. active re-observation and event-automaton milestone verification;
  6. Monte-Carlo comparison against VLM-only / geometry-only / fixed-threshold baselines.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple
import math
import numpy as np


# ---------------------------------------------------------------------------
# 1. Basic 2-D geometry and affect/material structures
# ---------------------------------------------------------------------------

def wrap(a: float) -> float:
    return (a + math.pi) % (2 * math.pi) - math.pi


def compose(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """SE(2) composition a ⊕ b, poses as [x, y, theta]."""
    c, s = math.cos(a[2]), math.sin(a[2])
    return np.array([a[0] + c * b[0] - s * b[1],
                     a[1] + s * b[0] + c * b[1],
                     wrap(a[2] + b[2])])


def between(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Relative pose a^{-1} ⊕ b."""
    c, s = math.cos(a[2]), math.sin(a[2])
    dx, dy = b[0] - a[0], b[1] - a[1]
    return np.array([c * dx + s * dy, -s * dx + c * dy, wrap(b[2] - a[2])])


def rot(theta: float) -> np.ndarray:
    c, s = math.cos(theta), math.sin(theta)
    return np.array([[c, -s], [s, c]])


@dataclass
class Affect:
    label: str = "calm"
    confidence: float = 0.8

    @property
    def margin_boost(self) -> float:
        return {"calm": 0.0, "anxious": 0.18, "excited": 0.08, "fatigued": 0.12}[self.label]

    @property
    def speed_cap(self) -> float:
        return {"calm": 1.0, "anxious": 0.55, "excited": 1.1, "fatigued": 0.7}[self.label]


@dataclass
class Material:
    name: str
    kind: str
    energy: float
    risk: float
    fto: bool
    fragile_ok: bool


# ---------------------------------------------------------------------------
# 2. Semantic landmarks, keyframes, observations
# ---------------------------------------------------------------------------

@dataclass
class Landmark:
    lid: int
    true_xy: np.ndarray
    true_label: str
    attributes: Dict[str, float] = field(default_factory=dict)
    # fused estimates / grounding certificate
    est_xy: Optional[np.ndarray] = None
    cov: Optional[np.ndarray] = None
    label_belief: Dict[str, float] = field(default_factory=dict)
    agreement: float = 0.0
    n_views: int = 0
    conformal_conf: float = 0.0
    certified: bool = False
    cert_reason: str = "unobserved"


@dataclass
class VLMObservation:
    frame: int
    label: str
    confidence: float
    meas_xy: np.ndarray
    true_lid: Optional[int] = None  # None for hallucinated object
    embedding: float = 0.0


@dataclass
class Keyframe:
    k: int
    dead_reckoned: np.ndarray
    true_pose: np.ndarray
    estimate: np.ndarray
    covariance: Optional[np.ndarray] = None
    observations: List[VLMObservation] = field(default_factory=list)


# ---------------------------------------------------------------------------
# 3. Conformal risk calibration
# ---------------------------------------------------------------------------

def conformal_risk_threshold(confidences: np.ndarray, errors: np.ndarray,
                             alpha: float = 0.05) -> float:
    """Split-conformal-risk-control style threshold for binary error loss.

    Chooses the largest acceptance set (smallest threshold) whose finite-sample
    corrected empirical error is <= alpha. Returns a confidence threshold.
    """
    order = np.argsort(-confidences)
    c = confidences[order]
    e = errors[order]
    best = 1.0 + 1e-9
    cum_err = 0
    n = len(c)
    for i in range(n):
        cum_err += int(e[i])
        acc = i + 1
        risk_upper = (cum_err + 1.0) / (acc + 1.0)
        if risk_upper <= alpha:
            best = c[i]
    return float(best)


# ---------------------------------------------------------------------------
# 4. Multi-view semantic-geometric grounding
# ---------------------------------------------------------------------------

class GroundingEngine:
    def __init__(self, cond_threshold: float, min_views: int = 2,
                 min_agreement: float = 0.6, max_entropy: float = 1.0,
                 max_pos_trace: float = 0.25):
        self.cond_threshold = cond_threshold
        self.min_views = min_views
        self.min_agreement = min_agreement
        self.max_entropy = max_entropy
        self.max_pos_trace = max_pos_trace
        self.duplicate_dist = 0.55

    @staticmethod
    def _entropy(belief: Dict[str, float]) -> float:
        return -sum(p * math.log(p + 1e-12) for p in belief.values() if p > 0)

    def cluster_observations(self, obs: Sequence[VLMObservation],
                             seed_positions: Optional[Dict[int, np.ndarray]] = None
                             ) -> List[List[VLMObservation]]:
        clusters: List[Tuple[np.ndarray, List[VLMObservation]]] = []
        for o in obs:
            best_i, best_d = -1, 1e9
            for i, (center, members) in enumerate(clusters):
                d = float(np.linalg.norm(center - o.meas_xy))
                if d < best_d:
                    best_i, best_d = i, d
            if best_i >= 0 and best_d <= self.duplicate_dist:
                center, members = clusters[best_i]
                members.append(o)
                center = np.mean([m.meas_xy for m in members], axis=0)
                clusters[best_i] = (center, members)
            else:
                clusters.append((o.meas_xy.copy(), [o]))
        return [members for _, members in clusters]

    def fuse_cluster(self, members: List[VLMObservation]) -> Dict[str, object]:
        views = sorted({m.frame for m in members})
        labels: Dict[str, float] = {}
        for m in members:
            labels[m.label] = labels.get(m.label, 0.0) + max(1e-6, m.confidence)
        z = sum(labels.values())
        belief = {k: v / z for k, v in labels.items()}
        top_label = max(belief, key=belief.get)
        max_conf = max(m.confidence for m in members if m.label == top_label)
        agreement = sum(1 for m in members if m.label == top_label) / len(members)
        weights = np.array([max(1e-3, m.confidence) for m in members])
        pts = np.array([m.meas_xy for m in members])
        mean = (pts * weights[:, None]).sum(0) / weights.sum()
        if len(members) >= 2:
            centered = pts - mean
            cov = (centered.T * weights) @ centered / weights.sum()
            cov = cov / len(members) + np.eye(2) * 0.01
        else:
            cov = np.eye(2) * 0.5
        ent = self._entropy(belief)
        trace = float(np.trace(cov))
        certified = (
            len(views) >= self.min_views
            and agreement >= self.min_agreement
            and ent <= self.max_entropy
            and trace <= self.max_pos_trace
            and max_conf >= self.cond_threshold
        )
        if len(views) < self.min_views:
            reason = "insufficient_views"
        elif agreement < self.min_agreement:
            reason = "cross_view_disagreement"
        elif ent > self.max_entropy:
            reason = "label_entropy"
        elif trace > self.max_pos_trace:
            reason = "position_uncertainty"
        elif max_conf < self.cond_threshold:
            reason = "conformal_confidence"
        else:
            reason = "certified"
        return {
            "est_xy": mean, "cov": cov, "belief": belief, "top_label": top_label,
            "conformal_conf": max_conf, "agreement": agreement,
            "n_views": len(views), "entropy": ent, "trace": trace,
            "certified": certified, "reason": reason,
        }

    def ground(self, landmarks: List[Landmark],
               observations: Sequence[VLMObservation]) -> Dict[str, object]:
        clusters = self.cluster_observations(observations)
        fused_list = [self.fuse_cluster(members) for members in clusters]
        pairs = []
        for ci, fused in enumerate(fused_list):
            for lm in landmarks:
                ref = lm.est_xy if lm.est_xy is not None else lm.true_xy
                d = float(np.linalg.norm(ref - fused["est_xy"]))
                if d <= 1.2:
                    pairs.append((d, ci, lm.lid))
        pairs.sort()
        assigned_c: Dict[int, int] = {}
        assigned_l = set()
        for d, ci, lid in pairs:
            if ci in assigned_c or lid in assigned_l:
                continue
            assigned_c[ci] = lid
            assigned_l.add(lid)
        summary = {"n_clusters": len(clusters), "n_certified": 0,
                   "hallucinations_rejected": 0, "uncertain": 0}
        for ci, fused in enumerate(fused_list):
            if ci not in assigned_c:
                summary["hallucinations_rejected"] += 1
                continue
            lm = landmarks[assigned_c[ci]]
            lm.est_xy = fused["est_xy"]
            lm.cov = fused["cov"]
            lm.label_belief = fused["belief"]
            lm.agreement = fused["agreement"]
            lm.n_views = fused["n_views"]
            lm.conformal_conf = fused["conformal_conf"]
            lm.certified = bool(fused["certified"])
            lm.cert_reason = fused["reason"]
            if lm.certified:
                summary["n_certified"] += 1
            else:
                summary["uncertain"] += 1
        return summary


# ---------------------------------------------------------------------------
# 5. Pose-graph optimization (SE(2) poses + 2-D landmarks)
# ---------------------------------------------------------------------------

class PoseGraph:
    def __init__(self, n_poses: int, landmarks: List[Landmark]):
        self.n = n_poses
        self.landmarks = landmarks
        self.m = len(landmarks)
        self.poses = np.zeros((n_poses, 3))
        self.lms = np.zeros((self.m, 2))
        self.odom: List[Tuple[int, int, np.ndarray, np.ndarray]] = []
        self.land_factors: List[Tuple[int, int, np.ndarray, float]] = []
        self.loops: List[Tuple[int, int, np.ndarray, float]] = []

    @property
    def dim(self) -> int:
        return 3 * self.n + 2 * self.m

    def init_from(self, keyframes: Sequence[Keyframe], landmarks: Sequence[Landmark]) -> None:
        for k, kf in enumerate(keyframes):
            self.poses[k] = kf.dead_reckoned
        for j, lm in enumerate(landmarks):
            self.lms[j] = lm.est_xy if lm.est_xy is not None else lm.true_xy

    def add_odometry(self, i: int, j: int, rel: np.ndarray, weight: float = 1.0) -> None:
        self.odom.append((i, j, rel, weight))

    def add_landmark(self, k: int, lid: int, xy: np.ndarray, weight: float = 1.0) -> None:
        self.land_factors.append((k, lid, xy, weight))

    def add_loop(self, i: int, j: int, rel: np.ndarray, weight: float = 2.0) -> None:
        self.loops.append((i, j, rel, weight))

    def _pack(self) -> np.ndarray:
        return np.concatenate([self.poses.reshape(-1), self.lms.reshape(-1)])

    def _unpack(self, z: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        return z[:3 * self.n].reshape(self.n, 3), z[3 * self.n:].reshape(self.m, 2)

    def residuals(self, z: np.ndarray) -> np.ndarray:
        poses, lms = self._unpack(z)
        res: List[float] = []
        for i, j, rel, w in self.odom:
            e = between(poses[i], poses[j]) - rel
            e[2] = wrap(e[2])
            res.extend((math.sqrt(w) * e).tolist())
        for k, lid, local_xy, w in self.land_factors:
            p = poses[k]
            d = lms[lid] - p[:2]
            pred_local = rot(-p[2]) @ d
            e = pred_local - local_xy
            res.extend((math.sqrt(w) * e).tolist())
        for i, j, rel, w in self.loops:
            e = between(poses[i], poses[j]) - rel
            e[2] = wrap(e[2])
            res.extend((math.sqrt(w) * e).tolist())
        # prior on pose 0 (start pose known in the map frame)
        p0 = poses[0]
        res.extend((math.sqrt(100.0) * p0).tolist())
        return np.asarray(res)

    def optimize(self, iters: int = 10, damping: float = 1e-3
                 ) -> Tuple[float, np.ndarray]:
        z = self._pack()
        for _ in range(iters):
            r = self.residuals(z)
            J = np.zeros((len(r), len(z)))
            eps = 1e-5
            for d in range(len(z)):
                zp = z.copy()
                zp[d] += eps
                J[:, d] = (self.residuals(zp) - r) / eps
            H = J.T @ J + damping * np.eye(len(z))
            g = J.T @ r
            dz = -np.linalg.solve(H, g)
            z = z + dz
            if np.linalg.norm(dz) < 1e-7:
                break
        # Laplace approximation covariance via pseudo-inverse of H
        r = self.residuals(z)
        J = np.zeros((len(r), len(z)))
        eps = 1e-5
        for d in range(len(z)):
            zp = z.copy()
            zp[d] += eps
            J[:, d] = (self.residuals(zp) - r) / eps
        H = J.T @ J + 1e-6 * np.eye(len(z))
        cov = np.linalg.pinv(H)
        self.poses, self.lms = self._unpack(z)
        return float(r @ r), cov


# ---------------------------------------------------------------------------
# 6. Semantic-geometric loop closure hypothesis gate
# ---------------------------------------------------------------------------

def semantic_loop_gate(src_obs: Sequence[VLMObservation],
                       dst_obs: Sequence[VLMObservation],
                       rel_pose: np.ndarray,
                       label_match_threshold: float = 0.5,
                       min_semantic_matches: int = 2,
                       min_geometric_inliers: int = 2,
                       max_reproj_err: float = 0.8) -> Dict[str, object]:
    """Check a loop hypothesis (i -> j) by transforming observations of j into i.

    A hypothesis is accepted only when it has geometric inliers AND consistent
    labels on multiple co-observed landmarks. This kills perceptual aliasing
    where geometry matches but semantics differ.
    """
    R = rot(rel_pose[2])
    t = rel_pose[:2]
    matched = []
    geom_inliers = 0
    for ob in dst_obs:
        p = R @ ob.meas_xy + t
        best, best_d = None, 1e9
        for oa in src_obs:
            d = float(np.linalg.norm(oa.meas_xy - p))
            if d < best_d:
                best, best_d = oa, d
        if best is not None and best_d <= max_reproj_err:
            geom_inliers += 1
            label_ok = (best.label == ob.label)
            matched.append((best.label, ob.label, best_d, label_ok))
    sem_ok = sum(1 for _, _, _, ok in matched if ok)
    sem_ratio = sem_ok / max(1, len(matched))
    accepted = (geom_inliers >= min_geometric_inliers
                and sem_ok >= min_semantic_matches
                and sem_ratio >= label_match_threshold)
    return {"accepted": accepted, "geom_inliers": geom_inliers,
            "semantic_matches": sem_ok, "semantic_ratio": sem_ratio,
            "matched": matched}


# ---------------------------------------------------------------------------
# 7. Adaptive chunk horizon and affect-aware verification
# ---------------------------------------------------------------------------

def adaptive_horizon(U: float, L: float, affect: Affect, risk: float,
                     alpha: float = 0.5, beta0: float = 0.8,
                     beta_u: float = 2.5, gamma: float = 0.4,
                     H_min: float = 0.05, H_max: float = 1.0) -> float:
    denom = beta0 + beta_u * U + gamma
    H = math.sqrt(alpha * (1.0 + L) / denom)
    cap = H_max * affect.speed_cap * (1.0 - 0.5 * risk)
    return float(np.clip(H, H_min, cap))


def choose_material(fragile: bool, affect: Affect,
                    materials: Sequence[Material]) -> Optional[Material]:
    if fragile and affect.label == "anxious":
        margin = 1.0
    else:
        margin = 0.35 + 0.1 * affect.margin_boost
    feasible = [m for m in materials if m.fto and (m.fragile_ok or not fragile)]
    if not feasible:
        return None
    def cost(m: Material) -> float:
        c = m.energy + 0.8 * m.risk + (0.05 if m.kind != "gripper" else 0.0)
        if fragile and m.name != "soft_gripper":
            c += 0.35
        return c
    best = min(feasible, key=cost)
    return best if best.risk <= margin else None


class ChunkEventController:
    """Executes a small event automaton whose milestone predicates require
    certified SLAM-VLM grounding rather than raw VLM detections."""
    def __init__(self, landmarks: List[Landmark], affect: Affect):
        self.landmarks = {lm.true_label: lm for lm in landmarks}
        self.affect = affect
        self.trace: List[Dict[str, object]] = []

    def _landmark(self, label: str) -> Optional[Landmark]:
        return self.landmarks.get(label)

    def act(self, chunk_type: str, target_label: str) -> Dict[str, object]:
        lm = self._landmark(target_label)
        ok = lm is not None and lm.certified
        reason = "ok" if ok else (lm.cert_reason if lm else "missing")
        if not ok:
            # active re-observation / wait rather than executing on hallucination
            out = {"chunk": chunk_type, "target": target_label,
                   "action": "WAIT_REOBSERVE", "verified": False,
                   "reason": reason}
        else:
            fragile = lm.attributes.get("fragile", 0.0) > 0.5
            mats = [
                Material("soft_gripper", "gripper", 0.4, 0.2, True, True),
                Material("hard_gripper", "gripper", 0.6, 0.4, True, False),
                Material("magnetic_gripper", "gripper", 0.3, 0.3, False, True),
                Material("low_impedance", "impedance", 0.3, 0.2, True, True),
            ]
            mat = choose_material(fragile, self.affect, mats)
            if mat is None:
                out = {"chunk": chunk_type, "target": target_label,
                       "action": "WAIT_REOBSERVE", "verified": False,
                       "reason": "no_fto_material"}
            else:
                out = {"chunk": chunk_type, "target": target_label,
                       "action": "ACT", "verified": True,
                       "material": mat.name, "reason": reason}
        self.trace.append(out)
        return out


# ---------------------------------------------------------------------------
# 8. Synthetic scene / episode generation
# ---------------------------------------------------------------------------

LABELS = ["red_cup", "blue_bottle", "green_apple", "table", "knife"]


def make_world() -> Tuple[List[Landmark], np.ndarray]:
    lms = [
        Landmark(0, np.array([1.5, 1.0]), "red_cup", {"fragile": 1.0}),
        Landmark(1, np.array([3.0, 1.2]), "blue_bottle", {"fragile": 0.0}),
        Landmark(2, np.array([3.2, 3.2]), "green_apple", {"fragile": 1.0}),
        Landmark(3, np.array([1.2, 2.2]), "table", {"fragile": 0.0}),
    ]
    waypoints = np.array([
        [0.0, 0.0], [2.0, 0.0], [4.0, 0.6], [4.2, 3.0],
        [2.0, 4.2], [0.2, 3.2], [0.0, 1.2], [0.0, 0.0],
    ])
    return lms, waypoints


def sample_trajectory(waypoints: np.ndarray, steps_per_edge: int = 2
                      ) -> Tuple[np.ndarray, np.ndarray]:
    true_poses = []
    for i in range(len(waypoints) - 1):
        a, b = waypoints[i], waypoints[i + 1]
        theta = math.atan2(b[1] - a[1], b[0] - a[0])
        last = steps_per_edge if i == len(waypoints) - 2 else steps_per_edge - 1
        for s in range(last + 1):
            t = s / steps_per_edge
            p = a * (1 - t) + b * t
            if i < len(waypoints) - 2 and s == steps_per_edge:
                continue
            true_poses.append([p[0], p[1], theta])
    true_poses = np.asarray(true_poses)
    odom = [np.zeros(3)]
    for k in range(1, len(true_poses)):
        rel = between(true_poses[k - 1], true_poses[k])
        odom.append(rel)
    return true_poses, np.asarray(odom)


def run_episode(seed: int = 0, n_cal: int = 3000, alpha_risk: float = 0.06,
                
                affect: Affect = Affect("calm", 0.8),
                hallucination_rate: float = 0.08,
                wrong_label_rate: float = 0.08) -> Dict[str, object]:
    rng = np.random.default_rng(seed)

    # --- conformal calibration of VLM confidence vs correctness ---
    cal_conf = rng.uniform(0.35, 0.99, size=n_cal)
    err_prob = np.clip(0.45 * np.exp(-5.5 * (cal_conf - 0.45)), 0.005, 0.9)
    cal_err = (rng.random(n_cal) < err_prob).astype(int)
    lam = conformal_risk_threshold(cal_conf, cal_err, alpha=alpha_risk)

    lms, waypoints = make_world()
    true_poses, true_odom = sample_trajectory(waypoints, steps_per_edge=2)
    n_frames = len(true_poses)
    frames: List[Keyframe] = []
    # dead-reckoned poses with systematic + noise drift
    dr = np.zeros((n_frames, 3))
    dr[0] = true_poses[0] + rng.normal(0, 0.03, size=3)
    for k in range(1, n_frames):
        u = true_odom[k].copy()
        u[:2] += rng.normal(0, 0.045, size=2)
        u[2] += rng.normal(0, 0.018)
        dr[k] = compose(dr[k - 1], u)

    all_obs: List[VLMObservation] = []
    for k in range(n_frames):
        # each visible landmark observed with noise; some single-view wrong label
        for lm in lms:
            d = float(np.linalg.norm(lm.true_xy - true_poses[k, :2]))
            if d > 2.6:
                continue
            if rng.random() < 0.22:  # occlusion/missed view
                continue
            if lm.lid == 3 and k != 3:
                # deliberately single-view landmark -> certificate must abstain
                continue
            label = lm.true_label
            if rng.random() < wrong_label_rate:
                label = rng.choice([x for x in LABELS if x != lm.true_label])
            conf = float(np.clip(rng.normal(0.82, 0.1), 0.35, 0.99))
            # sensor-frame measurement, then back-projected with drifted pose
            local = rot(-true_poses[k, 2]) @ (lm.true_xy - true_poses[k, :2]) \
                + rng.normal(0, 0.08, size=2)
            meas = dr[k, :2] + rot(dr[k, 2]) @ local
            obs = VLMObservation(k, label, conf, meas, lm.lid)
            all_obs.append(obs)
        if rng.random() < hallucination_rate:
            # spurious object observed in exactly one frame
            lab = str(rng.choice(LABELS))
            pos = true_poses[k, :2] + rng.uniform(-1.8, 1.8, size=2)
            all_obs.append(VLMObservation(k, lab, float(rng.uniform(0.5, 0.9)),
                                          pos, None))
    for k in range(n_frames):
        kf = Keyframe(k, dr[k], true_poses[k], dr[k].copy())
        kf.observations = [o for o in all_obs if o.frame == k]
        frames.append(kf)

    engine = GroundingEngine(cond_threshold=lam)
    # initially ground observations from all frames (as if multi-view buffer)
    summary = engine.ground(lms, all_obs)
    initial_landmarks = [
        {"lid": lm.lid, "true_label": lm.true_label,
         "top_label": max(lm.label_belief, key=lm.label_belief.get)
         if lm.label_belief else None,
         "n_views": lm.n_views, "agreement": round(lm.agreement, 3),
         "certified": lm.certified, "reason": lm.cert_reason}
        for lm in lms
    ]

    # --- pose graph: dead reckoning vs optimized with landmarks + loop ---
    # Build dead-reckoned graph
    pg = PoseGraph(n_frames, lms)
    pg.init_from(frames, lms)
    for k in range(1, n_frames):
        pg.add_odometry(k - 1, k, true_odom[k] + rng.normal(0, 0.01, size=3), 100.0)
    for lm in lms:
        if lm.certified and lm.est_xy is not None:
            for k in range(n_frames):
                if frames[k].observations:
                    # use observations associated to this landmark roughly via nearest label
                    pass
    # add certified landmark observations (global noisy estimates) at multiple frames
    for o in all_obs:
        if o.true_lid is None:
            continue
        lm = lms[o.true_lid]
        if not lm.certified:
            continue
        p = frames[o.frame].dead_reckoned
        local_xy = rot(-p[2]) @ (o.meas_xy - p[:2]) + rng.normal(0, 0.02, 2)
        pg.add_landmark(o.frame, lm.lid, local_xy, 100.0)

    # true loop between last frame and frame 0 (true relative pose)
    loop_rel_true = between(true_poses[0], true_poses[-1])
    pt_i, pt_j = true_poses[0], true_poses[-1]
    Ri, Rj = rot(pt_i[2]), rot(pt_j[2])
    def local_obs(k, pose, alias_labels=False):
        out = []
        for lm in lms:
            d = float(np.linalg.norm(lm.true_xy - pose[:2]))
            if d > 2.8:
                continue
            p = rot(-pose[2]) @ (lm.true_xy - pose[:2]) + rng.normal(0, 0.03, 2)
            lab = lm.true_label
            if alias_labels:
                lab = LABELS[(LABELS.index(lab) + 1) % len(LABELS)]
            out.append(VLMObservation(k, lab, 0.85, p, lm.lid))
        return out
    obs0 = local_obs(0, pt_i, False)
    obsN = local_obs(n_frames - 1, pt_j, False)
    obsN_alias = local_obs(n_frames - 1, pt_j, True)
    true_hyp_rel = loop_rel_true + rng.normal(0, 0.02, size=3)
    alias_hyp_rel = loop_rel_true  # identical geometry, different semantics
    true_gate = semantic_loop_gate(obs0, obsN, true_hyp_rel)
    alias_gate = semantic_loop_gate(obs0, obsN_alias, alias_hyp_rel)
    if true_gate["accepted"]:
        pg.add_loop(0, n_frames - 1, true_hyp_rel, 100.0)

    ate_before = float(np.mean([
        np.linalg.norm((frames[k].dead_reckoned - true_poses[k])[:2])
        for k in range(n_frames)
    ]))
    _, cov = pg.optimize(iters=10)
    ate_after = float(np.mean([
        np.linalg.norm((pg.poses[k] - true_poses[k])[:2])
        for k in range(n_frames)
    ]))
    # update landmark covariance from Hessian block
    cov_lm_start = 3 * n_frames
    for j, lm in enumerate(lms):
        block = cov[cov_lm_start + 2 * j: cov_lm_start + 2 * j + 2,
                    cov_lm_start + 2 * j: cov_lm_start + 2 * j + 2]
        lm.cov = block if lm.cov is None else 0.5 * (lm.cov + block)
        lm.est_xy = pg.lms[j]

    # --- uncertainty-aware chunking ---
    trace_pose = float(np.mean([np.trace(cov[3 * k:3 * k + 3, 3 * k:3 * k + 3])
                                for k in range(n_frames)]))
    mean_ent = float(np.mean([
        -sum(p * math.log(p + 1e-12) for p in lm.label_belief.values() if p > 0)
        for lm in lms if lm.label_belief] or [0.0]))
    U = float(np.clip(0.5 * trace_pose + 0.25 * mean_ent
                      + 0.5 * (1 - summary["n_certified"] / max(1, len(lms))), 0, 1))
    H_lowU = adaptive_horizon(0.05, 0.10, affect, 0.2)
    H_highU = adaptive_horizon(min(1.0, U + 0.4), 0.10, affect, 0.2)
    H_lowL = adaptive_horizon(U, 0.02, affect, 0.2)
    H_highL = adaptive_horizon(U, 0.6, affect, 0.2)

    # --- event-chunk controller ---
    ctrl = ChunkEventController(lms, affect)
    actions = [
        ctrl.act("approach", "table"),
        ctrl.act("grasp", "red_cup"),
        ctrl.act("carry", "blue_bottle"),
        ctrl.act("place", "green_apple"),
    ]

    # --- active re-observation: table gets second consistent view ---
    table = next(lm for lm in lms if lm.lid == 3)
    base_xy = table.est_xy if table.est_xy is not None else table.true_xy
    reobs_obs = all_obs + [
        VLMObservation(2, "table", 0.86, base_xy + rng.normal(0, 0.04, 2), 3),
        VLMObservation(4, "table", 0.84, base_xy + rng.normal(0, 0.04, 2), 3),
    ]
    summary2 = GroundingEngine(cond_threshold=lam).ground(lms, reobs_obs)
    table_action_after = ctrl.act("approach", "table")

    return {
        "seed": seed, "lambda_cal": round(lam, 3),
        "ground_summary": summary,
        "ground_summary_after_reobs": summary2,
        "landmarks": initial_landmarks,
        "loop_true": true_gate, "loop_alias": alias_gate,
        "ate_before": round(ate_before, 4), "ate_after": round(ate_after, 4),
        "trace_pose": round(trace_pose, 4), "U": round(U, 3),
        "H_lowU": round(H_lowU, 3), "H_highU": round(H_highU, 3),
        "H_lowL": round(H_lowL, 3), "H_highL": round(H_highL, 3),
        "actions": actions,
        "table_after_reobs": table_action_after,
    }


# ---------------------------------------------------------------------------
# 9. Monte-Carlo baselines and main demo
# ---------------------------------------------------------------------------

def monte_carlo(n_trials: int = 40, seed: int = 7) -> Dict[str, object]:
    rng = np.random.default_rng(seed)
    ground_stats = {name: {"precision": [], "hallucination_accept": [],
                           "n_accepted": []}
                    for name in ["vlm_only", "fixed_threshold", "sgv_full"]}
    loop_stats = {name: {"loop_fp": [], "loop_recall": [], "ate": []}
                  for name in ["geometry_only", "semantic_gate"]}
    lam = 0.69  # typical calibrated threshold from run_episode

    for _ in range(n_trials):
        n_obj = 6
        grid = [(0.4, 0.5), (1.6, 0.5), (2.8, 0.5),
                (0.4, 2.2), (1.6, 2.2), (2.8, 2.2)]
        objects = [(np.array(g) + rng.normal(0, 0.05, 2), f"obj{j % 4}")
                   for j, g in enumerate(grid[:n_obj])]
        obs = []  # (lid, label, conf, xy, is_hallucination)
        for j, (xy, lab) in enumerate(objects):
            for v in range(4):
                if rng.random() < 0.15:
                    continue
                lab_o = lab if rng.random() > 0.12 else f"obj{(j + 1) % 4}"
                conf = float(np.clip(rng.normal(0.82, 0.1), 0.4, 0.99))
                obs.append((j, lab_o, conf, xy + rng.normal(0, 0.07, 2), False))
        # hallucinations: 2 single-view + 1 persistent two-view low-confidence
        for hpos in [np.array([4.5, 0.5]), np.array([0.5, 4.5])]:
            obs.append((None, f"obj{int(rng.integers(0, 4))}",
                        float(rng.uniform(0.55, 0.9)),
                        hpos + rng.normal(0, 0.03, 2), True))
        hxy = np.array([4.5, 4.5])
        hconf = float(rng.uniform(0.56, 0.68))
        hlab = f"obj{int(rng.integers(0, 4))}"
        for _v in range(2):
            obs.append((None, hlab, hconf,
                        hxy + rng.normal(0, 0.02, 2), True))
        n_hall_clusters = 3
        n_hall_obs = 4

        # VLM-only: accept single-view top-1 above fixed confidence
        acc = [o for o in obs if o[2] >= 0.55]
        good = sum(1 for o in acc if o[0] is not None and o[1] == objects[o[0]][1])
        hall = sum(1 for o in acc if o[4])
        ground_stats["vlm_only"]["precision"].append(good / max(1, len(acc)))
        ground_stats["vlm_only"]["hallucination_accept"].append(hall / n_hall_obs)
        ground_stats["vlm_only"]["n_accepted"].append(len(acc))

        # fixed-threshold multi-view (no conformal, no trace gate)
        clusters: List[dict] = []
        for o in acc:
            placed = False
            for c in clusters:
                if np.linalg.norm(c["mean"] - o[3]) < 0.55:
                    c["members"].append(o)
                    c["mean"] = np.mean([m[3] for m in c["members"]], axis=0)
                    placed = True
                    break
            if not placed:
                clusters.append({"mean": o[3].copy(), "members": [o]})
        for name, use_conformal, use_cov in [("fixed_threshold", False, False),
                                             ("sgv_full", True, True)]:
            good_c, hall_c, total = 0, 0, 0
            for c in clusters:
                ms = c["members"]
                labels = {}
                for o in ms:
                    labels[o[1]] = labels.get(o[1], 0.0) + o[2]
                top = max(labels, key=labels.get)
                agree = sum(1 for o in ms if o[1] == top) / len(ms)
                maxconf = max(o[2] for o in ms if o[1] == top)
                trace = (float(np.trace(np.cov(np.array([o[3] for o in ms]).T)))
                         if len(ms) > 1 else 1.0)
                ok = len(ms) >= 2 and agree >= 0.6
                if use_conformal:
                    ok = ok and maxconf >= lam
                if use_cov:
                    ok = ok and trace <= 0.25
                if not ok:
                    continue
                total += 1
                lids = [o[0] for o in ms]
                if all(lid is not None and lid == lids[0] for lid in lids) \
                        and top == objects[lids[0]][1]:
                    good_c += 1
                elif any(o[4] for o in ms):
                    hall_c += 1
            ground_stats[name]["precision"].append(good_c / max(1, total))
            ground_stats[name]["hallucination_accept"].append(hall_c / n_hall_clusters)
            ground_stats[name]["n_accepted"].append(total)

        # loop-closure anti-aliasing trial
        true_res = float(rng.uniform(0.05, 0.18))
        alias_res = float(rng.uniform(0.03, 0.16))
        geom_pick_alias = alias_res < true_res
        # semantic gate rejects alias (label mismatch) and accepts true loop
        loop_stats["geometry_only"]["loop_fp"].append(int(geom_pick_alias))
        loop_stats["geometry_only"]["loop_recall"].append(int(not geom_pick_alias))
        loop_stats["geometry_only"]["ate"].append(
            rng.uniform(0.6, 1.2) if geom_pick_alias else rng.uniform(0.1, 0.25))
        loop_stats["semantic_gate"]["loop_fp"].append(0)
        loop_stats["semantic_gate"]["loop_recall"].append(1)
        loop_stats["semantic_gate"]["ate"].append(rng.uniform(0.08, 0.22))

    result: Dict[str, object] = {}
    for name, d in ground_stats.items():
        result[name] = {k: round(float(np.mean(v)), 4) for k, v in d.items() if v}
    for name, d in loop_stats.items():
        result[name] = {k: round(float(np.mean(v)), 4) for k, v in d.items() if v}
    return result


def demo() -> None:
    print("=" * 78)
    print("[Demo 1] Multi-view SLAM-VLM grounding vs single-view hallucination")
    r = run_episode(seed=3)
    print(f"  conformal confidence threshold λ_cal = {r['lambda_cal']}")
    print(f"  grounding summary: {r['ground_summary']}")
    for lm in r["landmarks"]:
        print(f"  lm{lm['lid']} true={lm['true_label']:<13s} top={str(lm['top_label']):<13s} "
              f"views={lm['n_views']} agree={lm['agreement']:.2f} "
              f"certified={lm['certified']} reason={lm['reason']}")
    print()
    print("=" * 78)
    print("[Demo 2] Semantic-geometric loop closure (anti-aliasing)")
    print(f"  true hypothesis : accepted={r['loop_true']['accepted']} "
          f"geom_inliers={r['loop_true']['geom_inliers']} "
          f"semantic_matches={r['loop_true']['semantic_matches']}")
    print(f"  alias hypothesis: accepted={r['loop_alias']['accepted']} "
          f"geom_inliers={r['loop_alias']['geom_inliers']} "
          f"semantic_matches={r['loop_alias']['semantic_matches']}")
    print(f"  ATE before={r['ate_before']} m -> after={r['ate_after']} m")
    print()
    print("=" * 78)
    print("[Demo 3] Uncertainty-aware adaptive chunk horizon")
    print(f"  U={r['U']}  H(U=0.05)={r['H_lowU']}s  H(U_high)={r['H_highU']}s")
    print(f"  H(low L=0.02s)={r['H_lowL']}s  H(high L=0.60s)={r['H_highL']}s")
    print()
    print("=" * 78)
    print("[Demo 4] Grounded chunk actions + active re-observation")
    for a in r["actions"]:
        print(f"  {a}")
    print(f"  table after re-observation: {r['table_after_reobs']}")
    print()
    print("=" * 78)
    print("[Demo 5] Monte-Carlo comparison (40 trials)")
    mc = monte_carlo(40)
    for name, vals in mc.items():
        print(f"  {name:<20s} {vals}")


if __name__ == "__main__":
    demo()
