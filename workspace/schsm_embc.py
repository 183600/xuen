from __future__ import annotations

"""SC-HSM-EMBC: Shared-Control Hybrid State-Machine Embodied Multi-modal
Behavioral Controller (round-1 inspiration: state machine + shared control).

Core mechanisms
  1. Product hybrid state machine: task milestone FSM x safety/authority FSM
     with hysteresis, minimum dwell, priority guards and recovery path.
  2. Affect/latency-conditioned authority arbitration: alpha in [0, 1] is the
     robot's share; command = (1-alpha) u_human + alpha u_robot.
  3. Safety override: minimal-authority CBF filter (circular obstacle) that
     projects the blended command and reports the smallest authority increase
     needed to restore the barrier constraint.
  4. Comparative 2D shared-navigation benchmark and self-tests.
"""

import math
import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

import numpy as np


# ---------------------------------------------------------------------------
# Affect and signals
# ---------------------------------------------------------------------------

@dataclass
class Affect:
    label: str = "calm"
    confidence: float = 0.8

    @property
    def margin_boost(self) -> float:
        return {"calm": 0.05, "anxious": 0.18,
                "excited": 0.08, "fatigued": 0.12}[self.label]

    @property
    def speed_cap(self) -> float:
        return {"calm": 1.0, "anxious": 0.55,
                "excited": 1.1, "fatigued": 0.70}[self.label]

    @property
    def assist_bias(self) -> float:
        # Anxious/fatigued users receive more robot assistance; excited gets slightly more manual control.
        return {"calm": 0.00, "anxious": 0.12,
                "excited": -0.04, "fatigued": 0.08}[self.label]


@dataclass
class Signals:
    risk: float                 # observed risk in [0, 1]
    confidence: float           # policy/observation confidence in [0, 1]
    age: float                  # observation age in seconds
    progress: float = 0.0       # task progress in [0, 1]
    safety_violation: bool = False
    human_override: bool = False
    human_active: bool = True
    validation_ok: bool = True
    task_done: bool = False


# ---------------------------------------------------------------------------
# Hybrid state machine (task x safety/authority)
# ---------------------------------------------------------------------------

class Mode(str, Enum):
    AUTONOMOUS = "A"
    SHARED = "S"
    HUMAN = "H"
    HOLD = "HOLD"
    RECOVER = "REC"


TASK_STAGES = ["approach", "traverse", "place", "done"]
TASK_EVENTS = {
    ("approach", "reach_mid"): "traverse",
    ("traverse", "reach_far"): "place",
    ("place", "goal_ok"): "done",
}


class HybridStateMachine:
    """Product FSM: mode transitions have safety > human > progress priority.

    Hysteresis (risk_hi > risk_lo, conf_hi > conf_lo) plus minimum dwell times
    suppress chattering/Zeno switching. HOLD always has a RECOVER exit when the
    violation clears and validation passes, avoiding deadlock.
    """

    def __init__(self, risk_hi: float = 0.45, risk_lo: float = 0.20,
                 conf_hi: float = 0.70, conf_lo: float = 0.45,
                 dwell_auto: float = 0.25, dwell_hold: float = 0.10,
                 dwell_recover: float = 0.20, dwell_human: float = 0.10,
                 stale_limit: float = 0.60, age_soft: float = 0.25,
                 t: float = 0.0):
        self.risk_hi = risk_hi
        self.risk_lo = risk_lo
        self.conf_hi = conf_hi
        self.conf_lo = conf_lo
        self.dwell_auto = dwell_auto
        self.dwell_hold = dwell_hold
        self.dwell_recover = dwell_recover
        self.dwell_human = dwell_human
        self.stale_limit = stale_limit
        self.age_soft = age_soft

        self.t = t
        self.mode = Mode.SHARED
        self.entry_time = t
        self.stage = "approach"
        self.stage_history = ["approach"]
        self.mode_history: List[Tuple[float, Mode]] = [(t, self.mode)]
        self.switch_times: List[float] = []
        self.reason = "init"

    def dwell(self, t: float) -> float:
        return t - self.entry_time

    def _set_mode(self, new: Mode, t: float, reason: str) -> None:
        if new != self.mode:
            if self.switch_times:
                gap = t - self.switch_times[-1]
            else:
                gap = math.inf
            self.mode = new
            self.entry_time = t
            self.reason = reason
            self.mode_history.append((t, new))
            self.switch_times.append(t)
            self._last_gap = gap
        else:
            self.reason = reason

    def task_step(self, event: str) -> str:
        key = (self.stage, event)
        if key in TASK_EVENTS:
            self.stage = TASK_EVENTS[key]
            self.stage_history.append(self.stage)
        return self.stage

    def update(self, sig: Signals, dt: float, t: Optional[float] = None) -> Mode:
        self.t = self.t + dt if t is None else t
        t = self.t
        dw = self.dwell(t)
        m = self.mode
        r, c, age = sig.risk, sig.confidence, sig.age

        # Priority 1: hard safety / estop / stale guard forces HOLD.
        if sig.safety_violation or age > self.stale_limit:
            self._set_mode(Mode.HOLD, t, "safety_or_stale")
            return self.mode

        # Priority 2: explicit human override.
        if sig.human_override:
            self._set_mode(Mode.HUMAN, t, "human_override")
            return self.mode

        if m == Mode.HOLD:
            if dw >= self.dwell_hold and not sig.safety_violation \
                    and age <= self.stale_limit and sig.validation_ok:
                self._set_mode(Mode.RECOVER, t, "hold_clear")
        elif m == Mode.RECOVER:
            if dw >= self.dwell_recover and sig.validation_ok \
                    and not sig.safety_violation and r < self.risk_hi:
                self._set_mode(Mode.SHARED, t, "revalidated")
        elif m == Mode.HUMAN:
            if dw >= self.dwell_human and not sig.human_override \
                    and r < self.risk_lo:
                self._set_mode(Mode.SHARED, t, "human_released")
        elif m == Mode.AUTONOMOUS:
            if r >= self.risk_hi or c <= self.conf_lo or age > self.age_soft \
                    or sig.human_active:
                self._set_mode(Mode.SHARED, t, "risk_uncertainty_or_human")
        elif m == Mode.SHARED:
            if r <= self.risk_lo and c >= self.conf_hi \
                    and age <= self.age_soft and not sig.human_active \
                    and dw >= self.dwell_auto:
                self._set_mode(Mode.AUTONOMOUS, t, "confident_idle")
        return self.mode

    def rapid_switches(self, threshold: float = 0.10) -> int:
        if len(self.switch_times) < 2:
            return 0
        return sum(1 for a, b in zip(self.switch_times[:-1],
                                     self.switch_times[1:])
                   if (b - a) < threshold)


class NaiveThresholdSwitcher:
    """Ablation: hysteresis-free threshold switching (can chatter)."""

    def __init__(self, threshold: float = 0.35,
                 conf_threshold: float = 0.50):
        self.threshold = threshold
        self.conf_threshold = conf_threshold
        self.mode = Mode.SHARED
        self.switch_times: List[float] = []
        self.t = 0.0

    def update(self, sig: Signals, dt: float, t: Optional[float] = None) -> Mode:
        self.t = self.t + dt if t is None else t
        prev = self.mode
        if sig.safety_violation or sig.age > 0.60:
            new = Mode.HOLD
        elif sig.human_override:
            new = Mode.HUMAN
        elif self.mode == Mode.HOLD:
            new = Mode.RECOVER if not sig.safety_violation else Mode.HOLD
        elif self.mode == Mode.RECOVER:
            new = Mode.SHARED
        elif self.mode == Mode.HUMAN:
            new = Mode.SHARED if not sig.human_override else Mode.HUMAN
        elif sig.risk >= self.threshold or sig.confidence <= self.conf_threshold \
                or sig.human_active:
            new = Mode.SHARED
        else:
            new = Mode.AUTONOMOUS
        self.mode = new
        if new != prev:
            self.switch_times.append(self.t)
        return self.mode

    def rapid_switches(self, threshold: float = 0.10) -> int:
        if len(self.switch_times) < 2:
            return 0
        return sum(1 for a, b in zip(self.switch_times[:-1],
                                     self.switch_times[1:])
                   if (b - a) < threshold)


# ---------------------------------------------------------------------------
# Authority arbitration
# ---------------------------------------------------------------------------

@dataclass
class ArbitrationConfig:
    kappa0: float = 0.55
    k_conf: float = 0.45
    k_risk: float = 0.75
    k_stale: float = 0.40
    k_prog: float = 0.15
    k_aff: float = 1.0
    conf_ref: float = 0.60
    risk_ref: float = 0.20
    stale_scale: float = 0.40
    rate_up: float = 1.20      # authority may increase slowly
    rate_down: float = 6.00    # authority is removed quickly for safety
    auto_floor: float = 0.85
    shared_min: float = 0.10
    shared_max: float = 0.85
    recover_cap: float = 0.25


class Arbitrator:
    def __init__(self, cfg: Optional[ArbitrationConfig] = None):
        self.cfg = cfg or ArbitrationConfig()

    def target(self, sig: Signals, affect: Affect, mode: Mode) -> float:
        if mode in (Mode.HUMAN, Mode.HOLD):
            return 0.0
        c = self.cfg
        stale = min(1.0, max(0.0, sig.age) / max(1e-9, c.stale_scale))
        raw = (c.kappa0
               + c.k_conf * (sig.confidence - c.conf_ref)
               + c.k_risk * (sig.risk - c.risk_ref)
               - c.k_stale * stale
               + c.k_prog * sig.progress
               + c.k_aff * affect.assist_bias)
        if mode == Mode.AUTONOMOUS:
            raw = max(raw, c.auto_floor)
        elif mode == Mode.SHARED:
            raw = min(c.shared_max, max(c.shared_min, raw))
        elif mode == Mode.RECOVER:
            raw = min(c.recover_cap, max(0.0, raw))
        return float(np.clip(raw, 0.0, 1.0))

    def step(self, alpha: float, target: float, dt: float) -> float:
        c = self.cfg
        if target < alpha:
            delta = -min(alpha - target, c.rate_down * dt)
        else:
            delta = min(target - alpha, c.rate_up * dt)
        return float(np.clip(alpha + delta, 0.0, 1.0))


# ---------------------------------------------------------------------------
# Safety filter (circular obstacle CBF) with minimal authority override
# ---------------------------------------------------------------------------

@dataclass
class CircularObstacle:
    center: np.ndarray
    radius: float

    def margin(self, p: np.ndarray) -> float:
        return float(np.linalg.norm(p - self.center) - self.radius)

    def h_and_grad(self, p: np.ndarray) -> Tuple[float, np.ndarray]:
        d = p - self.center
        dist = float(np.linalg.norm(d))
        if dist < 1e-12:
            return 0.0, np.zeros_like(d)
        return dist - self.radius, d / dist


class CbfSafetyFilter:
    def __init__(self, gamma: float = 3.0, vmax: float = 1.2):
        self.gamma = gamma
        self.vmax = vmax

    def _clip_norm(self, u: np.ndarray) -> np.ndarray:
        n = float(np.linalg.norm(u))
        if n > self.vmax and n > 1e-12:
            return u * (self.vmax / n)
        return u

    def constraint(self, p: np.ndarray, obs: CircularObstacle) -> Tuple[np.ndarray, float, float]:
        h, grad = obs.h_and_grad(p)
        return grad, -self.gamma * h, h

    def project(self, u: np.ndarray, p: np.ndarray,
                obs: CircularObstacle) -> np.ndarray:
        """Project u onto CBF half-space a.u >= b and speed ball."""
        out = u.astype(float).copy()
        for _ in range(6):
            a, b, _ = self.constraint(p, obs)
            slack = float(a @ out - b)
            if slack < -1e-12:
                out = out + (-slack) / (float(a @ a) + 1e-12) * a
            out_clipped = self._clip_norm(out)
            a, b, _ = self.constraint(p, obs)
            if float(a @ out_clipped - b) >= -1e-9:
                return out_clipped
            out = out_clipped
        return out

    def minimal_safe_alpha(self, p: np.ndarray, obs: CircularObstacle,
                           u_h: np.ndarray, u_r: np.ndarray,
                           alpha: float) -> Tuple[float, bool, np.ndarray]:
        """Smallest alpha' >= alpha whose linear blend satisfies the CBF."""
        a, b, h = self.constraint(p, obs)
        u_b = (1.0 - alpha) * u_h + alpha * u_r
        if float(a @ u_b - b) >= -1e-12:
            return alpha, False, u_b
        denom = float(a @ (u_r - u_h))
        if denom > 1e-9:
            req = (b - float(a @ u_h)) / denom
            req = float(np.clip(req, alpha, 1.0))
        else:
            req = 1.0  # robot cannot improve the barrier; external braking needed
        u_req = (1.0 - req) * u_h + req * u_r
        return req, req > alpha + 1e-9, u_req


# ---------------------------------------------------------------------------
# Integrated shared controller
# ---------------------------------------------------------------------------

class SharedController:
    def __init__(self, affect: Affect, obstacle: CircularObstacle,
                 use_fsm: bool = True, use_cbf: bool = True,
                 use_arbitration: bool = True, fixed_alpha: float = 1.0,
                 hysteresis: bool = True, vmax: float = 1.2):
        self.affect = affect
        self.obstacle = obstacle
        self.use_fsm = use_fsm
        self.use_cbf = use_cbf
        self.use_arbitration = use_arbitration
        self.fixed_alpha = fixed_alpha
        self.hysteresis = hysteresis
        self.filter = CbfSafetyFilter(gamma=3.0, vmax=vmax)
        self.arb = Arbitrator()
        if use_fsm:
            if hysteresis:
                self.fsm: Any = HybridStateMachine()
            else:
                self.fsm = NaiveThresholdSwitcher()
        else:
            self.fsm = None
        self.alpha = 1.0 if fixed_alpha >= 0.999 else fixed_alpha
        self.mode = Mode.AUTONOMOUS
        self.override_count = 0
        self.alpha_sum = 0.0
        self.alpha_steps = 0

    def step(self, p: np.ndarray, u_h: np.ndarray, u_r: np.ndarray,
             sig: Signals, dt: float) -> Dict[str, Any]:
        if self.use_fsm:
            self.mode = self.fsm.update(sig, dt)
        else:
            self.mode = Mode.AUTONOMOUS

        if self.use_arbitration:
            target = self.arb.target(sig, self.affect, self.mode)
            self.alpha = self.arb.step(self.alpha, target, dt)
        else:
            self.alpha = float(self.fixed_alpha)

        alpha_eff = self.alpha
        override = False
        if self.use_cbf:
            alpha_eff, override, _ = self.filter.minimal_safe_alpha(
                p, self.obstacle, u_h, u_r, self.alpha)
            if override:
                self.override_count += 1
            u = (1.0 - alpha_eff) * u_h + alpha_eff * u_r
            u = self.filter.project(u, p, self.obstacle)
        else:
            u = (1.0 - alpha_eff) * u_h + alpha_eff * u_r
            n = float(np.linalg.norm(u))
            if n > self.filter.vmax and n > 1e-12:
                u = u * (self.filter.vmax / n)

        self.alpha_sum += alpha_eff
        self.alpha_steps += 1
        return {
            "u": u, "alpha": alpha_eff, "alpha_cmd": self.alpha,
            "mode": self.mode, "override": override,
        }


# ---------------------------------------------------------------------------
# 2D shared-navigation simulation
# ---------------------------------------------------------------------------

@dataclass
class EpisodeConfig:
    side: int = 1
    affect: Affect = field(default_factory=Affect)
    latency: float = 0.04
    seed: int = 0


def _unit(v: np.ndarray) -> np.ndarray:
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-12 else np.zeros_like(v)


def robot_policy(p: np.ndarray, goal: np.ndarray,
                 obs: CircularObstacle, default_side: float = 1.0,
                 vmax: float = 1.0) -> np.ndarray:
    """Goal attraction + current-lateral side preference + obstacle repulsion."""
    side = 1.0 if p[1] >= 0.0 else -1.0
    if abs(float(p[1])) < 0.03:
        side = default_side
    u = 0.95 * _unit(goal - p)
    if 0.12 < p[0] < 0.88:
        u[1] += 0.18 * side
    dvec = p - obs.center
    dist = float(np.linalg.norm(dvec))
    influence = obs.radius + 0.30
    if dist < influence and dist > 1e-9:
        push = (influence - dist) / max(1e-9, influence - obs.radius)
        radial = dvec / dist
        u += 3.2 * push * radial
        tang = np.array([-radial[1], radial[0]])
        # choose tangent on the side already occupied (or the default side)
        if tang[1] * side < 0:
            tang = -tang
        u += 1.4 * push * tang
    n = float(np.linalg.norm(u))
    return u * min(1.0, vmax / (n + 1e-12))


def human_policy(p: np.ndarray, goal: np.ndarray, obs: CircularObstacle,
                 side: int, noise_rng: random.Random,
                 lure: bool, override: bool = False,
                 vmax: float = 0.95) -> np.ndarray:
    if lure:
        aim = obs.center
        gain = 1.4
    elif override:
        # Manual takeover: user drives straight to goal, often cutting the obstacle.
        aim = goal
        gain = 1.2
    else:
        if p[0] < 0.55:
            aim = np.array([0.50, 0.35 * side])
        else:
            aim = goal
        gain = 1.0
    u = gain * 1.1 * _unit(aim - p)
    u += np.array([noise_rng.gauss(0.0, 0.10),
                  noise_rng.gauss(0.0, 0.10)])
    n = float(np.linalg.norm(u))
    if n > vmax:
        u = u * (vmax / n)
    return u


def run_episode(scheme: str, cfg: EpisodeConfig,
                goal: Optional[np.ndarray] = None,
                dt: float = 0.05, max_steps: int = 180) -> Dict[str, float]:
    goal = np.array([1.0, 0.0]) if goal is None else goal
    start = np.array([0.0, 0.0])
    obs = CircularObstacle(center=np.array([0.5, 0.0]), radius=0.13)
    rng = random.Random(cfg.seed)
    noise_rng = random.Random(cfg.seed + 999)

    # Scheme definitions
    if scheme == "B1_autonomous":
        ctrl = SharedController(cfg.affect, obs, use_fsm=False,
                                use_cbf=True, use_arbitration=False,
                                fixed_alpha=1.0)
    elif scheme == "B2_human":
        ctrl = SharedController(cfg.affect, obs, use_fsm=False,
                                use_cbf=False, use_arbitration=False,
                                fixed_alpha=0.0)
    elif scheme == "B3_fixed_blend":
        ctrl = SharedController(cfg.affect, obs, use_fsm=False,
                                use_cbf=False, use_arbitration=False,
                                fixed_alpha=0.5)
    elif scheme == "B4_arb_no_fsm":
        ctrl = SharedController(cfg.affect, obs, use_fsm=False,
                                use_cbf=False, use_arbitration=True,
                                fixed_alpha=0.5)
    elif scheme == "B5_arb_fsm_no_cbf":
        ctrl = SharedController(cfg.affect, obs, use_fsm=True,
                                use_cbf=False, use_arbitration=True,
                                fixed_alpha=0.5, hysteresis=True)
    elif scheme == "B6_full_sc_hsm":
        ctrl = SharedController(cfg.affect, obs, use_fsm=True,
                                use_cbf=True, use_arbitration=True,
                                fixed_alpha=0.5, hysteresis=True)
    else:
        raise ValueError(scheme)

    p = start.copy()
    collision = False
    success = False
    align_errors: List[float] = []
    saturated = 0
    lure_active = 0
    idle_left = 0
    override_left = 0
    steps = 0
    min_margin = 999.0

    for k in range(max_steps):
        steps = k + 1
        dist_goal = float(np.linalg.norm(goal - p))
        if dist_goal < 0.12:
            success = True
            break
        margin = obs.margin(p)
        min_margin = min(min_margin, margin)
        if margin <= 0.0:
            collision = True
            break

        # Occasional human idle windows and distraction/lure near the obstacle.
        if idle_left > 0:
            idle_left -= 1
        elif rng.random() < 0.015:
            idle_left = 18
        human_active = idle_left == 0
        if not human_active:
            lure_active = 0
            override_left = 0
        if lure_active > 0:
            lure_active -= 1
        elif human_active and 0.18 < p[0] < 0.78 and rng.random() < 0.012:
            lure_active = 6
        lure = lure_active > 0
        if override_left > 0:
            override_left -= 1
        elif human_active and 0.22 < p[0] < 0.70 and rng.random() < 0.018:
            override_left = 6
        human_override = override_left > 0

        u_r = robot_policy(p, goal, obs, default_side=1.0, vmax=1.0)
        if human_active:
            u_h = human_policy(p, goal, obs, cfg.side, noise_rng, lure,
                               override=human_override)
        else:
            u_h = np.zeros(2)

        d_surface = max(0.0, margin)
        risk_true = float(np.clip(1.0 - d_surface / 0.30, 0.0, 1.0))
        risk_obs = float(np.clip(
            risk_true + 0.8 * cfg.latency + rng.gauss(0.0, 0.035), 0.0, 1.0))
        conf_obs = float(np.clip(
            0.90 - 0.45 * cfg.latency - 0.25 * risk_true
            + rng.gauss(0.0, 0.03), 0.0, 1.0))
        age = max(0.0, cfg.latency * (1.0 + 0.25 * math.sin(2.0 * k * dt)))
        progress = float(np.clip(p[0] / 1.0, 0.0, 1.0))
        sig = Signals(risk=risk_obs, confidence=conf_obs, age=age,
                      progress=progress, human_active=human_active,
                      human_override=human_override)

        out = ctrl.step(p, u_h, u_r, sig, dt)
        u = out["u"]
        p = p + u * dt

        if 0.12 < p[0] < 0.88:
            y_ref = cfg.side * 0.35 * math.exp(-((p[0] - 0.5) / 0.25) ** 2)
            align_errors.append(abs(float(p[1]) - y_ref))
        if float(np.linalg.norm(u)) > ctrl.filter.vmax - 1e-6:
            saturated += 1
        # out-of-bounds safety
        if abs(p[1]) > 0.85 or p[0] < -0.1:
            collision = True
            break

    switch_count = len(ctrl.fsm.switch_times) if ctrl.fsm is not None else 0
    rapid = (ctrl.fsm.rapid_switches() if ctrl.fsm is not None
             and hasattr(ctrl.fsm, "rapid_switches") else 0)
    return {
        "success": float(success and not collision),
        "collision": float(collision),
        "timeout": float(not success and not collision),
        "align_err": float(np.mean(align_errors)) if align_errors else 0.0,
        "mode_switches": float(switch_count),
        "rapid_switches": float(rapid),
        "override_steps": float(ctrl.override_count),
        "mean_alpha": float(ctrl.alpha_sum / max(1, ctrl.alpha_steps)),
        "steps": float(steps),
        "min_margin": float(min_margin),
        "saturated_frac": float(saturated / max(1, steps)),
        "final_dist": float(np.linalg.norm(goal - p)),
    }


SCHEMES = [
    "B1_autonomous",
    "B2_human",
    "B3_fixed_blend",
    "B4_arb_no_fsm",
    "B5_arb_fsm_no_cbf",
    "B6_full_sc_hsm",
]


def run_benchmark(n_episodes: int = 120, latency: float = 0.04,
                  affect_label: str = "calm",
                  seed_base: int = 1000) -> Dict[str, Dict[str, float]]:
    out: Dict[str, Dict[str, float]] = {}
    for scheme in SCHEMES:
        rows = []
        for i in range(n_episodes):
            side = 1 if i % 2 == 0 else -1
            cfg = EpisodeConfig(side=side, affect=Affect(affect_label),
                                latency=latency, seed=seed_base + i)
            rows.append(run_episode(scheme, cfg))
        keys = rows[0].keys()
        out[scheme] = {k: float(np.mean([r[k] for r in rows])) for k in keys}
    return out


# ---------------------------------------------------------------------------
# Self-tests
# ---------------------------------------------------------------------------

def test_state_machine() -> List[str]:
    fsm = HybridStateMachine()
    log = [fsm.mode.value]
    dt = 0.05
    # 1) active human, low risk -> cooperative SHARED
    for _ in range(4):
        fsm.update(Signals(risk=0.1, confidence=0.9, age=0.02,
                           human_active=True), dt)
    log.append(fsm.mode.value)
    # 2) human idle, low risk, dwell -> AUTONOMOUS
    for _ in range(10):
        fsm.update(Signals(risk=0.1, confidence=0.9, age=0.02,
                           human_active=False), dt)
    log.append(fsm.mode.value)
    # 3) human resumes -> back to SHARED immediately
    fsm.update(Signals(risk=0.1, confidence=0.9, age=0.02,
                       human_active=True), dt)
    log.append(fsm.mode.value)
    # 4) explicit override -> HUMAN
    fsm.update(Signals(risk=0.1, confidence=0.9, age=0.02,
                       human_override=True), dt)
    log.append(fsm.mode.value)
    # 5) override released, risk low -> SHARED after dwell
    for _ in range(5):
        fsm.update(Signals(risk=0.1, confidence=0.9, age=0.02,
                           human_active=True), dt)
    log.append(fsm.mode.value)
    # 6) safety violation -> HOLD; short dwell after clear stays HOLD
    fsm.update(Signals(risk=0.5, confidence=0.5, age=0.02,
                       safety_violation=True), dt)
    log.append(fsm.mode.value)
    fsm.update(Signals(risk=0.2, confidence=0.8, age=0.02), dt)
    log.append(fsm.mode.value)
    # 7) HOLD -> RECOVER after hold dwell
    for _ in range(3):
        fsm.update(Signals(risk=0.15, confidence=0.85, age=0.02), dt)
    log.append(fsm.mode.value)
    # 8) RECOVER -> SHARED after reconfirmation dwell
    for _ in range(6):
        fsm.update(Signals(risk=0.15, confidence=0.85, age=0.02), dt)
    log.append(fsm.mode.value)
    return log


def test_hysteresis_chatter(steps: int = 400, seed: int = 11) -> Dict[str, float]:
    """Compare hysteresis-free threshold switching vs hybrid FSM under noise."""
    rng = random.Random(seed)
    naive = NaiveThresholdSwitcher(threshold=0.35, conf_threshold=0.50)
    hybrid = HybridStateMachine()
    dt = 0.05
    for k in range(steps):
        r = 0.35 + 0.10 * math.sin(2.0 * math.pi * k / 120.0) \
            + rng.gauss(0.0, 0.05)
        r = float(np.clip(r, 0.0, 1.0))
        sig = Signals(risk=r, confidence=0.90, age=0.02,
                      human_active=False)
        naive.update(sig, dt)
        hybrid.update(sig, dt)
    return {
        "naive_switches": float(len(naive.switch_times)),
        "naive_rapid": float(naive.rapid_switches()),
        "hysteresis_switches": float(len(hybrid.switch_times)),
        "hysteresis_rapid": float(hybrid.rapid_switches()),
    }


def test_minimal_intervention() -> Dict[str, float]:
    obstacle = CircularObstacle(center=np.array([1.0, 0.0]), radius=0.15)
    f = CbfSafetyFilter(gamma=2.0, vmax=5.0)
    # point outside surface: h = 0.05, gamma = 2 -> u_rad <= 0.10
    p = np.array([0.80, 0.0])
    h0, grad = obstacle.h_and_grad(p)
    u_h = np.array([1.0, 0.0])
    u_r = np.array([-0.5, 0.0])
    alpha = 0.2
    a = grad
    b = -f.gamma * h0
    raw_req = (b - float(a @ u_h)) / float(a @ (u_r - u_h))
    req = float(np.clip(raw_req, alpha, 1.0))
    alpha_safe, override, _ = f.minimal_safe_alpha(p, obstacle, u_h, u_r, alpha)
    u_eff = (1.0 - alpha_safe) * u_h + alpha_safe * u_r
    u_proj = f.project(u_eff, p, obstacle)
    slack = float(a @ u_proj - b)
    return {
        "h0": h0, "b": b, "req_alpha": req,
        "alpha_raw": alpha, "alpha_safe": alpha_safe,
        "override": float(override), "cbf_slack_after": slack,
        "u_x": float(u_proj[0]),
    }


def authority_table() -> List[Dict[str, float]]:
    arb = Arbitrator()
    rows = []
    for label in ["calm", "anxious", "excited", "fatigued"]:
        for lat_name, age in [("LAN", 0.005), ("WiFi", 0.04), ("Congested", 0.15)]:
            sig = Signals(risk=0.30, confidence=0.72, age=age, progress=0.4)
            tgt = arb.target(sig, Affect(label), Mode.SHARED)
            rows.append({"affect": label, "latency": lat_name,
                         "alpha_target": round(tgt, 3)})
    return rows


def joint_space_shared_command(q_dot_h: np.ndarray, q_dot_r: np.ndarray,
                               alpha: float) -> np.ndarray:
    """Affine shared-control blend in joint-velocity space (feeds the QP)."""
    return (1.0 - alpha) * q_dot_h + alpha * q_dot_r


def main() -> None:
    print("=" * 72)
    print("[1] Hybrid state machine trace")
    seq = test_state_machine()
    print("  modes:", " -> ".join(seq))
    print("  expected checkpoints: S -> A -> S -> H -> S -> HOLD -> HOLD "
          "-> REC -> S")

    print("=" * 72)
    print("[2] Hysteresis/dwell chatter suppression (noisy risk near threshold)")
    ch = test_hysteresis_chatter()
    print("  naive: switches={naive_switches:.0f}, rapid(<0.1s)={naive_rapid:.0f}; "
          "hysteresis: switches={hysteresis_switches:.0f}, "
          "rapid={hysteresis_rapid:.0f}".format(**ch))

    print("=" * 72)
    print("[3] CBF minimal-intervention authority override")
    mi = test_minimal_intervention()
    print("  " + ", ".join(f"{k}={v:.3f}" for k, v in mi.items()))

    print("=" * 72)
    print("[4] Authority target under affect x latency (risk=0.30, conf=0.72)")
    rows = authority_table()
    header = f"{'affect':<10}" + "".join(f"{r:>12}" for r in ["LAN", "WiFi", "Congested"])
    print("  " + header)
    for label in ["calm", "anxious", "excited", "fatigued"]:
        vals = [r["alpha_target"] for r in rows if r["affect"] == label]
        print(f"  {label:<10}" + "".join(f"{v:>12.3f}" for v in vals))

    print("=" * 72)
    print("[5] 2D shared-navigation benchmark (120 episodes, WiFi latency=40ms)")
    bench = run_benchmark()
    keys = ["success", "collision", "align_err", "mode_switches",
            "rapid_switches", "override_steps", "mean_alpha", "steps"]
    print("  " + f"{'scheme':<20}" + "".join(f"{k:>12}" for k in keys))
    for name, r in bench.items():
        print("  " + f"{name:<20}" + "".join(f"{r[k]:>12.3f}" for k in keys))

    print("=" * 72)
    print("[6] Latency sweep for B6_full_sc_hsm (60 episodes each)")
    for lat_name, age in [("LAN", 0.005), ("WiFi", 0.04), ("Congested", 0.15)]:
        rows_lat = []
        for i in range(60):
            cfg = EpisodeConfig(side=1 if i % 2 == 0 else -1,
                                affect=Affect("calm"), latency=age,
                                seed=5000 + i)
            rows_lat.append(run_episode("B6_full_sc_hsm", cfg))
        agg = {k: float(np.mean([r[k] for r in rows_lat]))
               for k in ("success", "collision", "align_err", "mean_alpha",
                         "mode_switches")}
        print(f"  {lat_name:<10} " + " ".join(
            f"{k}={v:.3f}" for k, v in agg.items()))

    print("=" * 72)
    print("[7] Affect sweep for B6 (60 episodes each, WiFi)")
    for label in ["calm", "anxious", "excited", "fatigued"]:
        rows_aff = []
        for i in range(60):
            cfg = EpisodeConfig(side=1 if i % 2 == 0 else -1,
                                affect=Affect(label, 0.8), latency=0.04,
                                seed=7000 + i)
            rows_aff.append(run_episode("B6_full_sc_hsm", cfg))
        agg = {k: float(np.mean([r[k] for r in rows_aff]))
               for k in ("success", "collision", "align_err", "mean_alpha")}
        print(f"  {label:<10} " + " ".join(
            f"{k}={v:.3f}" for k, v in agg.items()))

    qh = np.array([0.1, -0.2, 0.3])
    qr = np.array([0.8, 0.4, -0.1])
    blended = joint_space_shared_command(qh, qr, alpha=0.7)
    print("=" * 72)
    print("[8] Joint-space blend test alpha=0.7:", np.round(blended, 3).tolist())
    print("=" * 72)


if __name__ == "__main__":
    main()
