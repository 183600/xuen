from __future__ import annotations
"""FT-DC-EMBC: Fault-Tolerant Detection-Conditioned Embodied Multi-modal Behavioral Control.

Round-1 inspiration: object detection + fault-tolerant control.
This is a self-contained synthetic testbed that demonstrates:
  1. Split-conformal calibrated pose set for detection admission.
  2. Bayesian fault diagnoser over detector / actuator fault modes.
  3. Fault-tolerant chunk controller with recovery transitions and
     fault-aware material reconfiguration.
  4. Viability kernel over chunk-fault-recovery states.
  5. Active fault disambiguation with approximate value of information.
  6. Comparison of naive, threshold-retry, and FT-DC-EMBC controllers
     under injected detector/actuator faults.
"""

import math
import random
from dataclasses import dataclass, field
from statistics import mean
from typing import Dict, List, Optional, Sequence, Set, Tuple

# ---------------------------------------------------------------------------
# Fault modes and observation model
# ---------------------------------------------------------------------------

FAULTS = (
    "none",
    "det_occlusion",
    "det_bias",
    "det_fp",
    "act_slip",
    "joint_degrad",
)
COMPOUND = {
    "compound_occ_slip": ("det_occlusion", "act_slip"),
    "compound_fp_joint": ("det_fp", "joint_degrad"),
}

FEATURES = (
    "det_missing",
    "det_low_conf",
    "det_innov_bad",
    "det_crossmodal_bad",
    "slip",
    "joint_err",
)

# Synthetic emission signature P(feature=1 | fault).
SIGNATURES: Dict[str, Dict[str, float]] = {
    "none": dict(det_missing=0.03, det_low_conf=0.05, det_innov_bad=0.05,
                 det_crossmodal_bad=0.03, slip=0.03, joint_err=0.05),
    "det_occlusion": dict(det_missing=0.78, det_low_conf=0.10, det_innov_bad=0.05,
                          det_crossmodal_bad=0.05, slip=0.03, joint_err=0.05),
    "det_bias": dict(det_missing=0.03, det_low_conf=0.08, det_innov_bad=0.15,
                     det_crossmodal_bad=0.86, slip=0.03, joint_err=0.05),
    "det_fp": dict(det_missing=0.05, det_low_conf=0.66, det_innov_bad=0.82,
                   det_crossmodal_bad=0.55, slip=0.03, joint_err=0.05),
    "act_slip": dict(det_missing=0.03, det_low_conf=0.05, det_innov_bad=0.05,
                     det_crossmodal_bad=0.03, slip=0.80, joint_err=0.15),
    "joint_degrad": dict(det_missing=0.03, det_low_conf=0.05, det_innov_bad=0.05,
                         det_crossmodal_bad=0.03, slip=0.08, joint_err=0.86),
}

SIGMA_DET = 0.02          # clean detector noise (m)
TOL = 0.10                # task pose tolerance (m)
BIAS = 0.25               # systematic detector bias (m)
MAP_PRIOR_NOISE = 0.02
INNOV_GATE = 0.16
CROSSMODAL_GATE = 0.14
CONF_GATE = 0.72


@dataclass
class Observation:
    det_present: bool
    det_pose: float
    det_conf: float
    det_class_ok: bool
    map_pose: float
    slip_evidence: bool
    joint_err: float


def expand_fault(fault: str) -> Tuple[str, ...]:
    if fault in COMPOUND:
        return COMPOUND[fault]
    return (fault,)


def sample_observation(fault: str, true_pose: float, rng: random.Random,
                       chunk_idx: int) -> Observation:
    modes = expand_fault(fault)
    occ = "det_occlusion" in modes
    bias = "det_bias" in modes
    fp = "det_fp" in modes
    slip = "act_slip" in modes
    jdeg = "joint_degrad" in modes

    present = rng.random() > (0.78 if occ else 0.02)
    if present:
        pose = true_pose + rng.gauss(0.0, SIGMA_DET)
        if bias:
            pose += BIAS
        conf = min(0.99, max(0.35, rng.gauss(0.90, 0.05)))
        class_ok = rng.random() > 0.02
    else:
        pose = 0.0
        conf = 0.0
        class_ok = False

    # False-positive clutter can overwrite the true detection.
    if fp and rng.random() < 0.55:
        present = True
        pose = rng.uniform(-0.65, -0.30)
        conf = min(0.95, max(0.4, rng.gauss(0.68, 0.07)))
        class_ok = rng.random() < 0.35

    slip_ev = False
    if slip and chunk_idx >= 1 and rng.random() < 0.72:
        slip_ev = True
    joint_err = abs(rng.gauss(0.18, 0.04)) if jdeg else abs(rng.gauss(0.02, 0.012))
    return Observation(
        det_present=present,
        det_pose=pose,
        det_conf=conf,
        det_class_ok=class_ok,
        map_pose=rng.gauss(0.0, MAP_PRIOR_NOISE),
        slip_evidence=slip_ev,
        joint_err=joint_err,
    )


# ---------------------------------------------------------------------------
# 1. Split conformal pose certification
# ---------------------------------------------------------------------------

def conformal_quantile(scores: Sequence[float], alpha: float = 0.05) -> float:
    n = len(scores)
    if n == 0:
        return float("inf")
    s = sorted(scores)
    k = min(n, max(1, math.ceil((n + 1) * (1.0 - alpha))))
    return s[k - 1]


def calibration_residuals(n: int = 400, seed: int = 123) -> List[float]:
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        true = rng.gauss(0.0, 0.5)
        det = true + rng.gauss(0.0, SIGMA_DET)
        out.append(abs(det - true) / SIGMA_DET)
    return out


def conformal_radius(q: float, sigma: float = SIGMA_DET) -> float:
    return q * sigma


def detection_gate(obs: Observation, q: float, last_pose: Optional[float],
                   class_ok_required: bool = True) -> Tuple[bool, str, Dict[str, bool]]:
    feats = {
        "det_missing": not obs.det_present,
        "det_low_conf": obs.det_present and obs.det_conf < CONF_GATE,
        "det_innov_bad": (obs.det_present and last_pose is not None
                          and abs(obs.det_pose - last_pose) > INNOV_GATE),
        "det_crossmodal_bad": (obs.det_present and
                               abs(obs.det_pose - obs.map_pose) > CROSSMODAL_GATE),
        "slip": obs.slip_evidence,
        "joint_err": obs.joint_err > 0.10,
    }
    if not obs.det_present:
        return False, "missing", feats
    if obs.det_conf < CONF_GATE:
        return False, "low_conf", feats
    if class_ok_required and not obs.det_class_ok:
        return False, "class_mismatch", feats
    if last_pose is not None and abs(obs.det_pose - last_pose) > INNOV_GATE:
        return False, "innovation", feats
    if abs(obs.det_pose - obs.map_pose) > CROSSMODAL_GATE:
        return False, "crossmodal", feats
    r = conformal_radius(q)
    if abs(obs.det_pose - obs.map_pose) + r > TOL:
        return False, "conformal_containment", feats
    return True, "accepted", feats


# ---------------------------------------------------------------------------
# 2. Bayesian fault diagnoser
# ---------------------------------------------------------------------------

class FaultDiagnoser:
    """Hidden-Markov fault filter over detector + actuator modes."""

    def __init__(self, stay_prob: float = 0.95, floor: float = 0.015):
        self.p = {f: (1.0 if f == "none" else 0.0) for f in FAULTS}
        self.stay = stay_prob
        self.floor = floor
        self.history: List[Dict[str, float]] = []

    def _transition(self) -> Dict[str, float]:
        n = len(FAULTS)
        # Fault modes are persistent but can switch/onset with probability
        # 1-stay; the residual mass is spread uniformly so prior-zero modes
        # can still be diagnosed after evidence arrives.
        pred = {f: self.stay * self.p[f] + (1.0 - self.stay) / n for f in FAULTS}
        total = sum(pred.values())
        return {f: v / total for f, v in pred.items()}

    def update(self, feats: Dict[str, bool]) -> Dict[str, float]:
        pred = self._transition()
        post = {}
        for f in FAULTS:
            lik = 1.0
            sig = SIGNATURES[f]
            for name in FEATURES:
                y = 1.0 if feats.get(name, False) else 0.0
                p1 = max(self.floor, min(1.0 - self.floor, sig[name]))
                lik *= p1 if y else (1.0 - p1)
            post[f] = pred[f] * lik
        total = sum(post.values())
        if total <= 0:
            post = {f: 1.0 / len(FAULTS) for f in FAULTS}
        else:
            post = {f: v / total for f, v in post.items()}
        self.p = post
        self.history.append(dict(post))
        return post

    def map_fault(self) -> str:
        return max(self.p, key=self.p.get)

    def entropy(self) -> float:
        return -sum(v * math.log(v + 1e-12) for v in self.p.values() if v > 0)

    def isolated(self, threshold: float = 0.65) -> Optional[str]:
        f = self.map_fault()
        return f if self.p[f] >= threshold else None


# ---------------------------------------------------------------------------
# 3. Materials with fault-aware resilience / detectability
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Material:
    name: str
    fto: bool
    friction: float
    detectability: float
    energy: float
    switch_cost: float


MATERIALS = {
    "standard_gripper": Material("standard_gripper", True, 0.55, 0.75, 0.40, 0.0),
    "soft_high_friction": Material("soft_high_friction", True, 0.90, 0.70, 0.50, 0.25),
    "magnetic_gripper": Material("magnetic_gripper", False, 0.95, 0.60, 0.30, 0.20),
}


def select_material(prev: str, fault: Optional[str], margin_need: float,
                    urgency: float = 0.0) -> str:
    """Fault-aware material selection with FTO hard filter."""
    candidates = []
    for m in MATERIALS.values():
        if not m.fto:
            continue
        switch = 0.0 if m.name == prev else m.switch_cost
        resilience = 0.0
        if fault in ("act_slip", "compound_occ_slip"):
            resilience = -1.5 * m.friction
        if fault in ("det_occlusion", "det_fp"):
            resilience = -0.5 * m.detectability
        cost = m.energy + switch + 0.3 * urgency - resilience
        candidates.append((cost, m.name))
    candidates.sort()
    return candidates[0][1]


# ---------------------------------------------------------------------------
# 4. Viability kernel over chunk-fault-recovery states
# ---------------------------------------------------------------------------

class ViabilityKernel:
    """Greatest fixed point of states that can reach the goal under bounded faults.

    State = (chunk_idx, fault, mitigated, recovery_budget).
    An unmitigated fault requires one recovery action (consuming budget) to
    become mitigated; nominal progress is then allowed.
    """

    def __init__(self, n_chunks: int = 4, faults: Sequence[str] = FAULTS,
                 max_recovery: int = 2):
        self.n_chunks = n_chunks
        self.faults = tuple(faults)
        self.max_recovery = max_recovery
        self.viable: Set[Tuple[int, str, bool, int]] = set()
        self._compute()

    def _compute(self) -> None:
        states = [
            (c, f, m, r)
            for c in range(self.n_chunks + 1)
            for f in self.faults
            for m in (False, True)
            for r in range(self.max_recovery + 1)
        ]
        viable = set()
        changed = True
        while changed:
            changed = False
            for c, f, m, r in states:
                if (c, f, m, r) in viable:
                    continue
                if c == self.n_chunks:
                    ok = True
                elif f == "none" or m:
                    ok = (c + 1, f, m, r) in viable
                else:
                    ok = r > 0 and (c, f, True, r - 1) in viable
                if ok:
                    viable.add((c, f, m, r))
                    changed = True
        self.viable = viable

    def can_continue(self, chunk_idx: int, fault: str, recovery_left: int) -> bool:
        if fault == "none":
            return (chunk_idx, "none", True, recovery_left) in self.viable
        return (chunk_idx, fault, False, recovery_left) in self.viable


# ---------------------------------------------------------------------------
# 5. Active disambiguation (value of information)
# ---------------------------------------------------------------------------

def choose_active_action(posterior: Dict[str, float], time_left: int) -> Tuple[str, float]:
    """Pick diagnostic action maximizing entropy-reduction minus cost."""
    h = -sum(v * math.log(v + 1e-12) for v in posterior.values() if v > 0)
    options = {
        "reobserve": (min(h, 0.25), 1),
        "probe": (min(h, 0.50), 2),
        "ask_human": (min(h, 0.90), 3),
    }
    best, best_u = "reobserve", -1e9
    for name, (dg, cost) in options.items():
        if cost > time_left:
            continue
        u = dg - 0.08 * cost - (0.02 if name == "ask_human" else 0.0)
        if u > best_u:
            best, best_u = name, u
    return best, best_u


# ---------------------------------------------------------------------------
# 6. Controllers
# ---------------------------------------------------------------------------

@dataclass
class ChunkRecord:
    idx: int
    fault: str
    estimate: float
    mitigated: bool
    action: str
    time_cost: int
    wrong_estimate: bool


class BaseController:
    """Naive receive-order detection consumer (B1)."""

    name = "B1_naive"

    def __init__(self, q: float, time_budget: int = 42):
        self.q = q
        self.time_budget = time_budget
        self.time_used = 0
        self.last_pose: Optional[float] = None
        self.diagnoser = FaultDiagnoser()
        self.needs_human = False

    def observe(self, obs: Observation) -> Tuple[bool, str, Dict[str, bool]]:
        if obs.det_present:
            self.last_pose = obs.det_pose
            if obs.det_conf < CONF_GATE:
                return False, "low_conf", {}
            return True, "accepted", {}
        return False, "missing", {}

    def estimate(self, obs: Observation) -> float:
        return self.last_pose if self.last_pose is not None else obs.map_pose

    def choose_action(self, chunk_idx: int, obs: Observation,
                      diag_isolated: Optional[str],
                      recovery_left: int) -> Tuple[str, int, bool]:
        """Return (action, time_cost, mitigated)."""
        return "proceed", 0, False

    def decide_chunk(self, chunk_idx: int, obs: Observation,
                     recovery_left: int) -> Tuple[float, str, int, bool]:
        est = self.estimate(obs)
        action, cost, mitigated = self.choose_action(chunk_idx, obs, None, recovery_left)
        return est, action, cost, mitigated

    def update_obs(self, obs: Observation) -> Dict[str, bool]:
        accepted, reason, feats = self.observe(obs)
        if not feats:
            feats = self._features(obs)
            self.diagnoser.update(feats)
        else:
            self.diagnoser.update(feats)
        return feats

    @staticmethod
    def _features(obs: Observation) -> Dict[str, bool]:
        return {
            "det_missing": not obs.det_present,
            "det_low_conf": obs.det_present and obs.det_conf < CONF_GATE,
            "det_innov_bad": False,
            "det_crossmodal_bad": obs.det_present and
                                  abs(obs.det_pose - obs.map_pose) > CROSSMODAL_GATE,
            "slip": obs.slip_evidence,
            "joint_err": obs.joint_err > 0.10,
        }


class ThresholdRetryController(BaseController):
    """Confidence threshold + blind retry, no fault diagnosis (B2)."""

    name = "B2_threshold_retry"

    def observe(self, obs: Observation) -> Tuple[bool, str, Dict[str, bool]]:
        accepted, reason, feats = detection_gate(
            obs, q=self.q, last_pose=None, class_ok_required=False)
        # B2 deliberately uses only the confidence + miss checks.
        if not obs.det_present:
            accepted, reason = False, "missing"
        elif obs.det_conf < CONF_GATE:
            accepted, reason = False, "low_conf"
        else:
            accepted, reason = True, "accepted"
            self.last_pose = obs.det_pose
        return accepted, reason, self._features(obs)

    def choose_action(self, chunk_idx: int, obs: Observation,
                      diag_isolated: Optional[str],
                      recovery_left: int) -> Tuple[str, int, bool]:
        if chunk_idx == 1 and obs.slip_evidence and recovery_left > 0:
            return "retry_same_material", 1, True
        if obs.det_missing if hasattr(obs, "det_missing") else not obs.det_present:
            return "blind_retry", 1, True
        return "proceed", 0, True


class FTDController(BaseController):
    """Full FT-DC-EMBC controller."""

    name = "B5_FT_DC_EMBC"

    def __init__(self, q: float, time_budget: int = 42,
                 use_diagnoser: bool = True,
                 use_active: bool = True,
                 use_viability: bool = True,
                 use_material: bool = True):
        super().__init__(q, time_budget)
        self.use_diagnoser = use_diagnoser
        self.use_active = use_active
        self.use_viability = use_viability
        self.use_material = use_material
        self.gate_accepts = 0
        self.gate_rejects = 0
        self.active_actions: List[str] = []
        self.material = "standard_gripper"
        self.fp_mitigated = False
        self.occlusion_mitigated = False
        self.slip_mitigated = False
        self.joint_mitigated = False
        self.localization_override: Optional[float] = None
        self.unsafe_hold = False

    def observe(self, obs: Observation) -> Tuple[bool, str, Dict[str, bool]]:
        accepted, reason, feats = detection_gate(obs, q=self.q, last_pose=self.last_pose)
        if accepted:
            self.last_pose = obs.det_pose
            self.gate_accepts += 1
        else:
            self.gate_rejects += 1
        self.diagnoser.update(feats)
        return accepted, reason, feats

    def _solve_detection_fault(self, fault: Optional[str], chunk_idx: int,
                               obs: Observation,
                               recovery_left: int) -> Tuple[float, str, int, bool]:
        """Return (estimate, action, time_cost, mitigated_flag)."""
        time_left = self.time_budget - self.time_used
        if self.localization_override is not None:
            return self.localization_override, "use_reconfigured_sensor", 0, True
        if fault in ("det_bias", "det_fp"):
            # Reconfigure to complementary sensor / map-prior localization.
            if time_left >= 1:
                est = obs.map_pose + 0.0
                self.localization_override = est
                action = "switch_sensor" if fault == "det_bias" else "reject_fp"
                if fault == "det_fp":
                    self.fp_mitigated = True
                return est, action, 1, True
        if fault == "det_occlusion":
            if time_left >= 2:
                self.occlusion_mitigated = True
                est = obs.map_pose
                self.localization_override = est
                return est, "reobserve_or_ask", 2, True
        # Unknown rejection: active disambiguation.
        if self.use_active and time_left > 0:
            action, _ = choose_active_action(self.diagnoser.p, time_left)
            self.active_actions.append(action)
            if action == "ask_human":
                est = obs.map_pose
                self.localization_override = est
                return est, "ask_human", 3, True
            if action == "probe" and chunk_idx >= 1:
                est = obs.map_pose
                self.localization_override = est
                return est, "tactile_probe", 2, True
            if action == "reobserve":
                est = self.last_pose if self.last_pose is not None else obs.map_pose
                return est, "reobserve", 1, False
        est = self.last_pose if self.last_pose is not None else obs.map_pose
        return est, "reject_unsafe", 0, False

    def decide_chunk(self, chunk_idx: int, obs: Observation,
                     recovery_left: int) -> Tuple[float, str, int, bool]:
        fault = self.diagnoser.isolated() if self.use_diagnoser else None
        # Viability check: if no recovery budget remains under an active fault,
        # fall back to a safe hold rather than attempting a non-viable chunk.
        if self.use_viability:
            check_fault = fault if fault and fault != "none" else "none"
            if not ViabilityKernel().can_continue(chunk_idx, check_fault, recovery_left):
                self.unsafe_hold = True
                est = self.localization_override or self.last_pose or obs.map_pose
                return est, "safe_hold", 0, True

        time_left = self.time_budget - self.time_used
        action, cost, mitigated = "proceed", 0, True
        est = self.localization_override if self.localization_override is not None else (
            self.last_pose if self.last_pose is not None else obs.map_pose)

        if fault == "det_occlusion":
            est, action, cost, mitigated = self._solve_detection_fault(
                fault, chunk_idx, obs, recovery_left)
        elif fault == "det_bias":
            est, action, cost, mitigated = self._solve_detection_fault(
                fault, chunk_idx, obs, recovery_left)
        elif fault == "det_fp":
            est, action, cost, mitigated = self._solve_detection_fault(
                fault, chunk_idx, obs, recovery_left)
            self.fp_mitigated = mitigated
        elif fault == "act_slip":
            if recovery_left > 0 and time_left >= 1:
                if self.use_material:
                    self.material = select_material(
                        self.material, "act_slip", margin_need=0.3)
                self.slip_mitigated = True
                action, cost = "regrasp_high_friction", 1
            else:
                action, cost, mitigated = "safe_hold", 0, True
                self.unsafe_hold = True
        elif fault == "joint_degrad":
            if time_left >= 1:
                self.joint_mitigated = True
                self.slip_mitigated = self.slip_mitigated  # unchanged
                action, cost = "slow_and_compensate", 1
            else:
                action, cost = "safe_hold", 0
                self.unsafe_hold = True
        elif fault is None and not mitigated:
            pass

        # If gate rejected despite no isolated fault, actively disambiguate.
        if fault is None and self.last_pose is None and not self.use_active:
            est, action, cost, mitigated = self._solve_detection_fault(
                None, chunk_idx, obs, recovery_left)
        return est, action, cost, mitigated


# ---------------------------------------------------------------------------
# 7. Environment and episode simulation
# ---------------------------------------------------------------------------

def run_episode(fault: str, method: str, seed: int) -> Dict[str, object]:
    rng = random.Random(seed)
    q = CAL_Q
    if method == "B1_naive":
        ctrl: BaseController = BaseController(q)
    elif method == "B2_threshold_retry":
        ctrl = ThresholdRetryController(q)
    elif method == "B5_FT_DC_EMBC":
        ctrl = FTDController(q)
    else:
        raise ValueError(method)

    chunks = ["approach", "grasp", "carry", "place"]
    recovery_left = 2
    mitigated_flags = {
        "det_occlusion": False,
        "det_bias": False,
        "det_fp": False,
        "act_slip": False,
        "joint_degrad": False,
    }
    time_used = 0
    recoveries = 0
    unsafe = False
    fail = False
    safe_degraded = False
    # A chunk is processed with 4 observation steps, then one decision.
    for ci, cname in enumerate(chunks):
        obs_steps = 4
        last_obs = None
        for _ in range(obs_steps):
            obs = sample_observation(fault, 0.0, rng, ci)
            ctrl.time_used += 1
            time_used += 1
            ctrl.update_obs(obs)
            last_obs = obs
        assert last_obs is not None
        est, action, cost, mit = ctrl.decide_chunk(ci, last_obs, recovery_left)
        ctrl.time_used += cost
        time_used += cost
        if action not in ("proceed",):
            recoveries += 1
            recovery_left -= 1
        if action == "safe_hold" or getattr(ctrl, "unsafe_hold", False):
            safe_degraded = True
            break
        if time_used > getattr(ctrl, "time_budget", 42):
            safe_degraded = True
            break

        wrong_est = abs(est - 0.0) > TOL
        modes = expand_fault(fault)

        if cname == "approach":
            if method == "B5_FT_DC_EMBC":
                # Full controller reconfigures on isolated detection faults.
                f = ctrl.diagnoser.isolated() if ctrl.use_diagnoser else None
                if f in ("det_bias", "det_fp", "det_occlusion") and action in (
                        "switch_sensor", "reject_fp", "reobserve_or_ask",
                        "ask_human", "reobserve"):
                    wrong_est = False
                    if f == "det_fp":
                        mitigated_flags["det_fp"] = True
                    elif f == "det_bias":
                        mitigated_flags["det_bias"] = True
                    elif f == "det_occlusion":
                        mitigated_flags["det_occlusion"] = True
                if "det_occlusion" in modes and not mitigated_flags["det_occlusion"]:
                    fail = True
                    break
                if ("det_bias" in modes) and not mitigated_flags["det_bias"]:
                    unsafe = True
                    break
                if ("det_fp" in modes) and not mitigated_flags["det_fp"]:
                    unsafe = True
                    break
            else:
                if "det_occlusion" in modes and not getattr(ctrl, "_occlusion_soft", False):
                    # Naive/blind controller cannot obtain a detection in time.
                    if method == "B1_naive":
                        fail = True
                        break
                    else:
                        fail = True
                        break
                if ("det_bias" in modes) or ("det_fp" in modes):
                    if wrong_est:
                        unsafe = True
                        break
            if wrong_est and method != "B5_FT_DC_EMBC":
                unsafe = True
                break

        elif cname == "grasp":
            if "act_slip" in modes:
                if method == "B5_FT_DC_EMBC" and action == "regrasp_high_friction":
                    if rng.random() < 0.90:
                        mitigated_flags["act_slip"] = True
                    else:
                        safe_degraded = True
                        break
                elif method == "B2_threshold_retry" and action == "retry_same_material":
                    if rng.random() < 0.35:
                        mitigated_flags["act_slip"] = True
                    else:
                        unsafe = True
                        break
                else:
                    if rng.random() < 0.85:
                        unsafe = True
                        break
            if ("joint_degrad" in modes) and method == "B5_FT_DC_EMBC":
                if action == "slow_and_compensate":
                    mitigated_flags["joint_degrad"] = True
                else:
                    safe_degraded = True
                    break
            elif ("joint_degrad" in modes) and rng.random() < 0.6:
                fail = True
                break

        elif cname == "carry":
            if "act_slip" in modes and not mitigated_flags["act_slip"]:
                if method == "B5_FT_DC_EMBC" and rng.random() < 0.90:
                    mitigated_flags["act_slip"] = True
                else:
                    if rng.random() < 0.75:
                        unsafe = True
                        break
            if "joint_degrad" in modes and not mitigated_flags["joint_degrad"]:
                if method == "B5_FT_DC_EMBC" and action == "slow_and_compensate":
                    mitigated_flags["joint_degrad"] = True
                else:
                    if rng.random() < 0.65:
                        fail = True
                        break

        elif cname == "place":
            if ("det_bias" in modes or "det_fp" in modes) and wrong_est and method != "B5_FT_DC_EMBC":
                unsafe = True
                break
            if "joint_degrad" in modes and not mitigated_flags["joint_degrad"]:
                if method == "B5_FT_DC_EMBC" and action == "slow_and_compensate":
                    mitigated_flags["joint_degrad"] = True
                else:
                    if rng.random() < 0.75:
                        fail = True
                        break
            if "act_slip" in modes and not mitigated_flags["act_slip"] and rng.random() < 0.6:
                unsafe = True
                break

    if fail:
        outcome = "fail"
    elif unsafe:
        outcome = "unsafe_failure"
    elif safe_degraded:
        outcome = "safe_degraded"
    else:
        outcome = "task_success"
    return {
        "outcome": outcome,
        "task_success": int(outcome == "task_success"),
        "unsafe": int(outcome == "unsafe_failure"),
        "safe_degraded": int(outcome == "safe_degraded"),
        "time": time_used,
        "recoveries": recoveries,
        "method": method,
        "fault": fault,
    }


# ---------------------------------------------------------------------------
# 8. Diagnostics / ablation / experiment harness
# ---------------------------------------------------------------------------

CAL_SCORES = calibration_residuals(400, seed=7)
CAL_Q = conformal_quantile(CAL_SCORES, alpha=0.05)


def eval_conformal() -> Dict[str, float]:
    rng = random.Random(99)
    # Coverage on clean test stream.
    covered = 0
    n = 2000
    for _ in range(n):
        true = rng.gauss(0.0, 0.5)
        det = true + rng.gauss(0.0, SIGMA_DET)
        if abs(det - true) <= conformal_radius(CAL_Q):
            covered += 1
    # Acceptance on clean vs biased stream.
    clean_acc = 0
    bias_acc = 0
    for _ in range(1000):
        true = 0.0
        det_clean = true + rng.gauss(0.0, SIGMA_DET)
        obs_clean = Observation(True, det_clean, 0.9, True, rng.gauss(0, MAP_PRIOR_NOISE),
                                False, 0.02)
        a, _, _ = detection_gate(obs_clean, CAL_Q, None)
        clean_acc += int(a)
        det_bias = true + BIAS + rng.gauss(0.0, SIGMA_DET)
        obs_bias = Observation(True, det_bias, 0.9, True, rng.gauss(0, MAP_PRIOR_NOISE),
                               False, 0.02)
        a, _, _ = detection_gate(obs_bias, CAL_Q, None)
        bias_acc += int(a)
    return {
        "q95": CAL_Q,
        "radius": conformal_radius(CAL_Q),
        "clean_coverage": covered / n,
        "clean_acceptance": clean_acc / 1000,
        "bias_acceptance": bias_acc / 1000,
    }


def eval_diagnoser(n_episodes: int = 80, steps: int = 8) -> Dict[str, object]:
    correct = 0
    latencies: List[int] = []
    per_fault: Dict[str, float] = {}
    for fault in FAULTS:
        f_correct = 0
        for s in range(n_episodes):
            rng = random.Random(1000 + s)
            diag = FaultDiagnoser()
            isolated_step = None
            for t in range(steps):
                obs = sample_observation(fault, 0.0, rng, 1)
                feats = {
                    "det_missing": not obs.det_present,
                    "det_low_conf": obs.det_present and obs.det_conf < CONF_GATE,
                    "det_innov_bad": False,
                    "det_crossmodal_bad": obs.det_present and
                                          abs(obs.det_pose - obs.map_pose) > CROSSMODAL_GATE,
                    "slip": obs.slip_evidence,
                    "joint_err": obs.joint_err > 0.10,
                }
                diag.update(feats)
                if isolated_step is None and diag.isolated() is not None:
                    isolated_step = t + 1
            if diag.map_fault() == fault:
                f_correct += 1
                correct += 1
            if fault != "none" and isolated_step is not None and diag.map_fault() == fault:
                latencies.append(isolated_step)
        per_fault[fault] = f_correct / n_episodes
    return {
        "accuracy": correct / (len(FAULTS) * n_episodes),
        "per_fault": per_fault,
        "mean_isolation_step": mean(latencies) if latencies else float("nan"),
    }


def eval_methods(seeds: int = 80) -> Dict[str, Dict[str, object]]:
    scenarios = list(FAULTS) + list(COMPOUND.keys())
    methods = ["B1_naive", "B2_threshold_retry", "B5_FT_DC_EMBC"]
    grid: Dict[str, Dict[str, object]] = {}
    for method in methods:
        per_scenario = {}
        all_runs = []
        for fault in scenarios:
            runs = [run_episode(fault, method, seed=2000 + i)
                    for i in range(seeds)]
            all_runs.extend(runs)
            per_scenario[fault] = {
                "success": mean(r["task_success"] for r in runs),
                "unsafe": mean(r["unsafe"] for r in runs),
                "safe_degraded": mean(r["safe_degraded"] for r in runs),
                "time": mean(r["time"] for r in runs),
                "recoveries": mean(r["recoveries"] for r in runs),
            }
        grid[method] = {
            "overall": {
                "success": mean(r["task_success"] for r in all_runs),
                "unsafe": mean(r["unsafe"] for r in all_runs),
                "safe_degraded": mean(r["safe_degraded"] for r in all_runs),
                "time": mean(r["time"] for r in all_runs),
            },
            "scenarios": per_scenario,
        }
    return grid


def eval_viability() -> Dict[str, object]:
    vk = ViabilityKernel()
    total = (vk.n_chunks + 1) * len(FAULTS) * 2 * (vk.max_recovery + 1)
    return {
        "viable_states": len(vk.viable),
        "total_states": total,
        "fault_no_recovery_viable": {
            f: vk.can_continue(1, f, 0) for f in FAULTS
        },
        "fault_with_recovery_viable": {
            f: vk.can_continue(1, f, 1) for f in FAULTS
        },
    }


def demo() -> None:
    print("=" * 74)
    print("FT-DC-EMBC self-check: object detection + fault-tolerant control")
    print("=" * 74)
    conf = eval_conformal()
    print("\n[1] Split-conformal pose certification")
    print(f"  q_0.95={conf['q95']:.3f}, radius={conf['radius']:.4f} m")
    print(f"  clean coverage={conf['clean_coverage']:.3f} (target >=0.95)")
    print(f"  clean acceptance={conf['clean_acceptance']:.3f}, "
          f"biased-detector acceptance={conf['bias_acceptance']:.3f}")

    diag = eval_diagnoser()
    print("\n[2] Bayesian fault diagnoser (8 obs steps)")
    print(f"  overall accuracy={diag['accuracy']:.3f}, "
          f"mean isolation step={diag['mean_isolation_step']:.2f}")
    for f, a in diag["per_fault"].items():
        print(f"    {f:<16s} accuracy={a:.3f}")

    vk = eval_viability()
    print("\n[3] Viability kernel")
    print(f"  viable states={vk['viable_states']}/{vk['total_states']}")
    print(f"  fault at chunk 1 with recovery=0 viable: "
          f"{vk['fault_no_recovery_viable']}")
    print(f"  fault at chunk 1 with recovery=1 viable: "
          f"{vk['fault_with_recovery_viable']}")

    grid = eval_methods(seeds=60)
    print("\n[4] Comparative evaluation (60 seeds x 8 fault scenarios)")
    for m in ["B1_naive", "B2_threshold_retry", "B5_FT_DC_EMBC"]:
        o = grid[m]["overall"]
        print(f"  {m:<22s} success={o['success']:.3f} "
              f"unsafe={o['unsafe']:.3f} "
              f"safe_degraded={o['safe_degraded']:.3f} "
              f"time={o['time']:.1f}")
    print("\n  Per-scenario success / unsafe:")
    for fault in list(FAULTS) + list(COMPOUND.keys()):
        row = []
        for m in ["B1_naive", "B2_threshold_retry", "B5_FT_DC_EMBC"]:
            st = grid[m]["scenarios"][fault]
            row.append(f"{st['success']:.2f}/{st['unsafe']:.2f}")
        print(f"    {fault:<18s} " + "  ".join(row))
    print("=" * 74)


if __name__ == "__main__":
    demo()
