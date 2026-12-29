"""DVS-EMBC: Detection-guided Visual-Servoing Embodied Manipulation Behavior Controller.

A compact, self-contained simulation used to verify the round-3 idea:
  object detection (semantic/geometric measurement + uncertainty)
  + image-based visual servoing (IBVS) with Lyapunov contraction
  + a perception-servo certificate that gates chunk verification
  + active perception (LOOK/ASK/WAIT) and uncertainty-aware material selection
built on top of round-2 ACMS-IG-EMBC chunk decomposition / FTO material library.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import math
import numpy as np


# ----------------------------- material library (round 2 carry-over) --------
@dataclass
class Material:
    name: str
    kind: str
    energy: float
    risk: float
    fto: bool
    applies_to: set
    gain: float          # servo loop gain / dynamics adapter
    switch_cost: Dict[str, float] = field(default_factory=dict)

    def switch_cost_to(self, other: "Material") -> float:
        return 0.0 if other is None else self.switch_cost.get(other.name, 0.5)


def default_materials() -> Dict[str, Material]:
    return {
        "soft_gripper": Material("soft_gripper", "gripper", 0.40, 0.20, True,
                                 {"approach", "grasp", "place", "carry", "any"},
                                 0.65, {"hard_gripper": 0.8}),
        "hard_gripper": Material("hard_gripper", "gripper", 0.60, 0.40, True,
                                 {"approach", "grasp", "place", "carry", "any"},
                                 0.90, {"soft_gripper": 0.8}),
        "magnetic_gripper": Material("magnetic_gripper", "gripper", 0.30, 0.30, False,
                                     {"carry", "place"}, 1.00, {"soft_gripper": 0.6}),
        "low_impedance": Material("low_impedance", "impedance", 0.30, 0.20, True,
                                  {"approach", "grasp", "place", "any"}, 0.75, {}),
        "high_impedance": Material("high_impedance", "impedance", 0.50, 0.30, True,
                                   {"carry"}, 0.85, {}),
    }


@dataclass
class Affect:
    label: str = "calm"
    confidence: float = 0.8

    @property
    def margin_boost(self) -> float:
        return {"calm": 0.04, "anxious": 0.16, "excited": 0.07, "fatigued": 0.10}[self.label]

    @property
    def speed_cap(self) -> float:
        return {"calm": 0.35, "anxious": 0.20, "excited": 0.40, "fatigued": 0.26}[self.label]


# ----------------------------- detection front-end ---------------------------
@dataclass
class Detection:
    feature: Optional[np.ndarray]   # 2-D image feature (u, v)
    confidence: float               # detector confidence
    sigma: float                    # 1-sigma geometric uncertainty
    occlusion: float                # 0..1 occlusion score
    class_id: str = "object"


def detect(true_feature: np.ndarray, occlusion: float, rng: np.random.Generator,
           class_id: str = "object", outlier_rate: float = 0.30) -> Detection:
    """Noisy detector: miss / false outlier / Gaussian jitter, all keyed to occlusion."""
    p_miss = min(0.75, 0.05 + 0.85 * occlusion)
    if occlusion > 0.45 and rng.random() < p_miss:
        return Detection(None, max(0.0, 0.15 * (1.0 - occlusion)), 0.35, occlusion, class_id)
    sigma = 0.012 + 0.20 * occlusion
    noise = rng.normal(0.0, sigma, size=2)
    feat = true_feature + noise
    conf = float(np.clip(1.0 - 0.65 * occlusion - 2.0 * sigma, 0.0, 1.0))
    if rng.random() < outlier_rate * occlusion:                 # distractor / false positive
        feat = feat + rng.normal(0.0, 0.80, size=2)
        sigma = 0.35                                  # detector flags ambiguity
        conf *= 0.35
    return Detection(feat, conf, sigma, occlusion, class_id)


# ----------------------------- chunk + certificate ---------------------------
@dataclass
class Chunk:
    name: str
    chunk_type: str
    target: np.ndarray          # desired visual feature s*
    tol: float                  # visual tolerance epsilon
    max_steps: int = 40
    materials: List[Material] = field(default_factory=list)


@dataclass
class Certificate:
    ok: bool
    reason: str
    margin: float = 0.0


def servo_certificate(det: Detection, err_norm: float, lam: float,
                      tol: float, tau_conf: float = 0.55,
                      o_max: float = 0.50, kappa_max: float = 6.0) -> Certificate:
    """Perception-servo certificate: confidence, occlusion, conditioning, error."""
    if det.feature is None:
        return Certificate(False, "det_miss")
    if det.confidence < tau_conf:
        return Certificate(False, "low_conf", det.confidence)
    if det.occlusion > o_max:
        return Certificate(False, "occluded", 1.0 - det.occlusion)
    if not (0.2 <= lam <= 1.2):
        return Certificate(False, "ill_conditioned", lam)
    robust_err = err_norm + 1.2 * det.sigma
    if robust_err > tol:
        return Certificate(False, "error_too_large", tol - robust_err)
    return Certificate(True, "ok", tol - robust_err)


def select_material(chunk: Chunk, det: Detection, affect: Affect,
                    prev: Optional[Material], uncertainty_aware: bool) -> Material:
    """FTO-aware selection; DVS raises safety margin with detection uncertainty."""
    req = 0.30 + affect.margin_boost
    if uncertainty_aware:
        req += 0.5 * det.sigma + 0.2 * det.occlusion
    pool = [m for m in chunk.materials if m.fto] or [m for m in default_materials().values() if m.fto]
    best, best_cost = None, float("inf")
    for m in pool:
        if m.kind == "gripper" and chunk.chunk_type == "approach":
            continue
        margin = 0.95 - 0.25 * det.occlusion - 0.4 * m.risk - 0.5 * det.sigma
        if margin < req:
            continue
        sw = prev.switch_cost_to(m) if prev else 0.0
        cost = m.energy + 2.0 * m.risk * (1.0 - margin) + 0.5 * sw
        if cost < best_cost:
            best, best_cost = m, cost
    if best is None:
        best = min(pool, key=lambda m: m.risk)
    return best


# ----------------------------- episode runner --------------------------------
@dataclass
class Config:
    name: str
    use_detection: bool = True
    use_servo: bool = True
    certificate_gating: bool = True
    active_perception: bool = True
    uncertainty_aware: bool = True
    rollback: bool = True
    occlusion_rate: float = 0.08
    outlier_rate: float = 0.30


def run_episode(seed: int, cfg: Config, affect: Affect,
                mats: Dict[str, Material]) -> Dict[str, float]:
    rng = np.random.default_rng(seed)
    p_obj = np.array([0.35, -0.25])
    p_goal = np.array([-0.45, 0.40])
    chunks = [
        Chunk("c0_approach", "approach", p_obj, 0.12, 35,
              [mats["soft_gripper"], mats["hard_gripper"], mats["low_impedance"]]),
        Chunk("c1_grasp", "grasp", p_obj, 0.06, 30,
              [mats["soft_gripper"], mats["hard_gripper"], mats["low_impedance"]]),
        Chunk("c2_carry", "carry", p_goal, 0.10, 45,
              [mats["hard_gripper"], mats["high_impedance"], mats["soft_gripper"]]),
        Chunk("c3_place", "place", p_goal, 0.06, 30,
              [mats["soft_gripper"], mats["hard_gripper"], mats["low_impedance"]]),
    ]
    s_true = p_obj + np.array([0.65, 0.55])
    occlusion = 0.0
    occ_remaining = 0
    prev_mat: Optional[Material] = None
    steps_total = 0
    energy = 0.0
    switches = 0
    violations = 0
    boundary_errors: List[float] = []
    early_boundaries = 0
    boundary_count = 0
    cert_fail = 0
    cert_total = 0
    accept_good = 0
    accept_total = 0
    n_success = 0
    pb_phi = 0.0
    pb_sum = 0.0

    for ci, chunk in enumerate(chunks):
        target = chunk.target
        t_true_done: Optional[int] = None
        t_declared: Optional[int] = None
        done_ok = False
        passes = 0
        mat: Optional[Material] = None
        open_loop_action: Optional[np.ndarray] = None
        chunk_steps = 0
        fail_streak = 0

        for t in range(chunk.max_steps):
            steps_total += 1
            chunk_steps += 1
            # --- occlusion process ---
            if occ_remaining > 0:
                occ_remaining -= 1
                if occ_remaining == 0:
                    occlusion = 0.0
            elif rng.random() < cfg.occlusion_rate:
                occ_remaining = int(rng.integers(4, 10))
                occlusion = float(rng.uniform(0.45, 1.0))

            # --- detection ---
            if cfg.use_detection:
                det = detect(s_true, occlusion, rng, chunk.chunk_type, cfg.outlier_rate)
            else:
                det = Detection(s_true.copy(), 1.0, 0.0, 0.0, chunk.chunk_type)

            # --- material selection (per chunk, may be re-picked after rollback) ---
            if mat is None:
                mat = select_material(chunk, det, affect,
                                      prev_mat, cfg.uncertainty_aware)
                if prev_mat is not None and mat.name != prev_mat.name:
                    switches += 1
                prev_mat = mat
            energy += mat.energy * 0.02

            # --- true error / safety ---
            e_true = s_true - target
            e_true_norm = float(np.linalg.norm(e_true))
            if e_true_norm > 1.15:
                violations += 1
            if t_true_done is None and e_true_norm <= chunk.tol:
                t_true_done = t

            # --- visual servo control ---
            if not cfg.use_servo:
                # open-loop: single noisy detection fixes a one-shot motion
                if open_loop_action is None:
                    if det.feature is not None:
                        open_loop_action = det.feature - target
                    else:
                        open_loop_action = np.zeros(2)
                action = open_loop_action if t == 0 else np.zeros(2)
            else:
                if det.feature is None:
                    action = np.zeros(2)
                else:
                    e_hat = det.feature - target
                    gain = 0.65 * mat.gain
                    if cfg.uncertainty_aware:
                        gain *= 1.0 / (1.0 + 2.0 * det.sigma + det.occlusion)
                    speed = min(affect.speed_cap, 0.45)
                    if not cfg.certificate_gating:
                        gain = min(gain, 0.95)
                    action = np.clip(gain * e_hat, -speed, speed)

            # --- certificate gating + active perception ---
            cert = Certificate(True, "disabled", 1.0)
            if cfg.certificate_gating:
                if det.feature is not None:
                    lam = 0.65 * mat.gain
                    e_hat_norm = float(np.linalg.norm(det.feature - target))
                    cert = servo_certificate(det, e_hat_norm, lam, chunk.tol)
                else:
                    cert = Certificate(False, "det_miss")
                cert_total += 1
                if not cert.ok:
                    cert_fail += 1
                # active perception: LOOK instead of moving on low-quality detections
                if cfg.active_perception and cert.reason in ("det_miss", "low_conf", "occluded"):
                    action = np.zeros(2)
                    if occlusion > 0.0:
                        occlusion = occlusion * 0.10
                        occ_remaining = 0
                        det.occlusion = occlusion
                    det.sigma = max(0.008, det.sigma * 0.35)
            else:
                # naive: trust any detection, jumping on outliers (no gating)
                if det.feature is None:
                    action = np.zeros(2)

            # --- environment step: s <- s - action + process noise ---
            s_true = s_true - action + rng.normal(0.0, 0.004, size=2)

            # --- PBRS with visual-servo potential Phi = -||e|| ---
            phi_new = -float(np.linalg.norm(s_true - target))
            pb_sum += 0.95 * phi_new - pb_phi
            pb_phi = phi_new

            # --- chunk verification ---
            if cert.ok or not cfg.certificate_gating:
                if det.feature is not None and float(np.linalg.norm(det.feature - target)) <= chunk.tol:
                    passes += 1
                    accept_total += 1
                    if float(np.linalg.norm(s_true - target)) <= chunk.tol:
                        accept_good += 1
                else:
                    passes = 0
            else:
                passes = 0

            if cfg.certificate_gating and not cert.ok:
                fail_streak += 1
            else:
                fail_streak = 0

            # rollback: persistent certificate failure -> reset to chunk start
            if cfg.rollback and fail_streak >= 4 and not cfg.active_perception:
                # re-approach from a small retreat and retry
                s_true = target + (s_true - target) * 0.5 + rng.normal(0, 0.05, 2)
                fail_streak = 0
                passes = 0
                mat = None

            if passes >= 2:
                t_declared = t
                done_ok = float(np.linalg.norm(s_true - target)) <= max(chunk.tol * 1.5, 0.06)
                break

        if t_declared is not None:
            boundary_count += 1
            if t_true_done is not None:
                boundary_errors.append(max(0.0, float(t_declared - t_true_done)))
                if t_declared < t_true_done:
                    early_boundaries += 1
            else:
                boundary_errors.append(float(chunk_steps))
                early_boundaries += 1
            if done_ok:
                n_success += 1
        if t_true_done is not None and t_declared is None:
            boundary_count += 1
            boundary_errors.append(float(chunk_steps))

    return {
        "success_rate": n_success / len(chunks),
        "mean_steps": steps_total / len(chunks),
        "mean_boundary_err": float(np.mean(boundary_errors)) if boundary_errors else 0.0,
        "early_boundary_rate": early_boundaries / max(1, boundary_count),
        "violations": float(violations),
        "energy": energy,
        "switches": float(switches),
        "cert_fail_rate": cert_fail / max(1, cert_total),
        "accept_precision": accept_good / max(1, accept_total),
        "pbrs_return": pb_sum,
    }


def summarize(cfg: Config, seeds: range = range(5), n_ep: int = 40) -> Dict[str, float]:
    mats = default_materials()
    keys = ["success_rate", "mean_steps", "mean_boundary_err", "early_boundary_rate",
            "violations", "energy", "switches", "cert_fail_rate", "accept_precision",
            "pbrs_return"]
    agg = {k: [] for k in keys}
    affect_choices = ["calm", "anxious", "excited", "fatigued"]
    for seed in seeds:
        for ep in range(n_ep):
            aff = Affect(affect_choices[(seed + ep) % len(affect_choices)], 0.8)
            r = run_episode(seed * 1000 + ep, cfg, aff, mats)
            for k in keys:
                agg[k].append(r[k])
    return {k: float(np.mean(v)) for k, v in agg.items()}


def bench(regime: str, occ_rate: float, outlier_rate: float) -> None:
    specs = [
        ("B1 detection-only open-loop", dict(use_servo=False, certificate_gating=False,
            active_perception=False, uncertainty_aware=False, rollback=False)),
        ("B2 detection+servo naive", dict(use_servo=True, certificate_gating=False,
            active_perception=False, uncertainty_aware=False, rollback=False)),
        ("A1 DVS w/o active perception", dict(use_servo=True, certificate_gating=True,
            active_perception=False, uncertainty_aware=True, rollback=True)),
        ("A2 DVS w/o uncertainty-aware", dict(use_servo=True, certificate_gating=True,
            active_perception=True, uncertainty_aware=False, rollback=True)),
        ("B5 DVS-EMBC (full)", dict(use_servo=True, certificate_gating=True,
            active_perception=True, uncertainty_aware=True, rollback=True)),
    ]
    configs = [Config(name, occlusion_rate=occ_rate, outlier_rate=outlier_rate, **kw)
               for name, kw in specs]
    results = [(c.name, summarize(c)) for c in configs]
    cols = ["success_rate", "mean_steps", "mean_boundary_err", "early_boundary_rate",
            "violations", "energy", "switches", "cert_fail_rate", "accept_precision",
            "pbrs_return"]
    header = f"{'config':<32s}" + "".join(f"{c:>21s}" for c in cols)
    print("=" * len(header))
    print(f"[{regime}] DVS-EMBC synthetic benchmark "
          f"(5 seeds x 4 affects x 40 episodes, occ={occ_rate}, outlier={outlier_rate})")
    print("=" * len(header))
    print(header)
    print("-" * len(header))
    for name, r in results:
        print(f"{name:<32s}" + "".join(f"{r[c]:>17.3f}" for c in cols))
    print("=" * len(header))


def demo() -> None:
    bench("nominal", occ_rate=0.08, outlier_rate=0.30)
    bench("heavy-occlusion", occ_rate=0.22, outlier_rate=0.70)


if __name__ == "__main__":
    demo()
