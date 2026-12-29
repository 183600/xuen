#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PARD-STREAM/ROS v1 — chunk-boundary streaming runtime self-check (synthetic).

Inspiration: streaming TTS (unit/prosody split, overlap-add, boundary-safe fade)
+ ROS2 (typed QoS contracts, lifecycle isolation, deadline telemetry).
Synthetic 2-D tabletop proxy only; mechanism-level sanity check.
"""
from __future__ import annotations
import numpy as np
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

PHASE_CREDIT = {"approach": 10, "grasp": 30, "lift": 15, "transport": 20, "place": 25}
CONTACT_R = 0.25
LIFT_STEPS = 6

# ---------------- environment ----------------
@dataclass
class Env:
    rng: np.random.Generator
    p_perturb: float
    max_steps: int = 220
    obj: Optional[np.ndarray] = None
    goal: Optional[np.ndarray] = None
    grip: Optional[np.ndarray] = None
    holding: bool = False
    raised_steps: int = 0
    tilt: float = 0.0
    fell: bool = False
    occl: int = 0
    t: int = 0
    score: float = 0.0
    done_ok: bool = False
    push_scale: float = 1.0
    phase_credit: set = field(default_factory=set)
    true_events: List[Tuple[int, str, float]] = field(default_factory=list)

    def reset(self) -> None:
        self.obj = self.rng.uniform(-2.5, 0.0, size=2)
        self.goal = self.rng.uniform(1.5, 2.8, size=2)
        self.grip = np.array([-3.0, -3.0])
        self.holding = False; self.raised_steps = 0
        self.tilt = 0.0; self.fell = False; self.occl = 0
        self.t = 0; self.score = 0.0; self.done_ok = False
        self.push_scale = 1.0; self.phase_credit = set(); self.true_events = []

    def observe(self) -> Dict[str, object]:
        vis = self.occl <= 0
        obj_pos = self.grip.copy() if self.holding else self.obj
        return {
            "obj": (obj_pos.copy() if vis else None),
            "goal": self.goal.copy(),
            "grip": self.grip.copy(),
            "grip_meas_open": float(1.0 if not self.holding else 0.15) + self.rng.normal(0, 0.03),
            "tilt_obs": float(min(1.2, self.tilt + self.rng.normal(0, 0.06))),
            "fell": self.fell,
            "occl": self.occl > 0,
            "holding": self.holding,
        }

    def _credit(self, ph: str) -> None:
        if ph not in self.phase_credit:
            self.phase_credit.add(ph)
            self.score += PHASE_CREDIT[ph]

    def _perturb(self) -> None:
        if self.rng.random() >= self.p_perturb:
            return
        u = self.rng.random()
        if u < 0.42:  # target knocked / moved
            if self.holding:
                if self.rng.random() < 0.5:
                    self.holding = False
                    self.obj = self.grip + self.rng.normal(0, 0.3, size=2)
                    self.true_events.append((self.t, "OBJ_KNOCK", 1.0))
            else:
                delta = self.rng.normal(0, 1.2, size=2)
                self.obj = self.obj + delta
                self.true_events.append((self.t, "OBJ_MOVED", float(np.linalg.norm(delta))))
        elif u < 0.78:  # push / tilt
            inc = self.rng.uniform(0.20, 0.45) * self.push_scale
            self.tilt += inc
            self.true_events.append((self.t, "PUSH", inc))
            if self.tilt >= 1.0 and not self.fell:
                self.fell = True
                if self.holding:
                    self.holding = False
                    self.obj = self.grip + self.rng.normal(0, 0.3, size=2)
                self.true_events.append((self.t, "FALL", self.tilt))
        else:  # occlusion burst
            self.occl = max(self.occl, 6)
            self.true_events.append((self.t, "OCCL", 6.0))

    def step(self, act: np.ndarray, speed: float, close: bool, getup: bool = False) -> None:
        if self.done_ok or self.t >= self.max_steps:
            return
        if self.fell:
            if getup:
                if self.rng.random() < 0.7:
                    self.fell = False; self.tilt = 0.15
                self.t += 12
            else:
                self.t = self.max_steps
            return
        speed = float(np.clip(speed, 0.0, 1.0))
        self.grip = np.clip(self.grip + np.clip(act, -1, 1) * 0.5 * speed, -3.5, 3.5)
        if not self.holding:
            d = float(np.linalg.norm(self.grip - self.obj))
            if close and d < CONTACT_R:
                p_succ = float(np.clip(0.95 - 0.40 * speed - 0.30 * self.tilt, 0.15, 0.95))
                if self.rng.random() < p_succ:
                    self.holding = True; self.raised_steps = 0
                else:
                    self.obj = self.obj + self.rng.normal(0, 0.08, size=2)
                    self.true_events.append((self.t, "GRASP_FAIL", speed))
        else:
            if self.raised_steps < LIFT_STEPS:
                self.raised_steps += 1
            if (not close) and self.raised_steps >= LIFT_STEPS:
                if float(np.linalg.norm(self.grip - self.goal)) < 0.35:
                    self.done_ok = True
                self.holding = False
        self.t += 1
        self._perturb()
        # natural tilt decay
        self.tilt = max(0.0, self.tilt - (0.06 if speed < 0.5 else 0.02))
        if self.occl > 0:
            self.occl -= 1
        ref = self.grip if self.holding else self.obj
        if float(np.linalg.norm(self.grip - ref)) < CONTACT_R:
            self._credit("approach")
        if self.holding:
            self._credit("grasp")
        if self.holding and self.raised_steps >= LIFT_STEPS:
            self._credit("lift")
        if self.holding and float(np.linalg.norm(self.grip - self.goal)) < 0.35:
            self._credit("transport")
        if self.done_ok:
            self._credit("place")

    def wait(self, n: int) -> None:
        """Idle ticks while waiting for an action chunk response."""
        for _ in range(n):
            if self.t >= self.max_steps or self.done_ok:
                return
            if self.fell:
                return
            self.t += 1
            self._perturb()
            self.tilt = max(0.0, self.tilt - 0.03)
            if self.occl > 0:
                self.occl -= 1


# ---------------- detector at chunk boundary ----------------
@dataclass
class Detector:
    jump_thresh: float = 0.6
    tilt_on: float = 0.40
    tilt_off: float = 0.25
    anchor: Optional[np.ndarray] = None
    last_expected: Optional[np.ndarray] = None
    pending: int = 0
    tilt_ema: float = 0.0
    push_latch: bool = False
    last_close: bool = False
    events: List[Tuple[int, str, float]] = field(default_factory=list)

    def reset(self, obs: Dict[str, object]) -> None:
        self.anchor = obs["obj"].copy() if obs["obj"] is not None else obs["grip"].copy()
        self.last_expected = None; self.pending = 0
        self.tilt_ema = float(obs["tilt_obs"]); self.push_latch = False
        self.last_close = False; self.events = []

    def update(self, t: int, env_t: int, obs: Dict[str, object], close_issued: bool) -> List[str]:
        out: List[str] = []
        if obs["obj"] is not None:
            if self.anchor is None:
                self.anchor = obs["obj"].copy()
            jump = float(np.linalg.norm(obs["obj"] - self.anchor))
            if jump > self.jump_thresh:
                out.append("OBJ_MOVED")
                self.events.append((t, "OBJ_MOVED", jump))
            self.anchor = 0.5 * self.anchor + 0.5 * obs["obj"]
        if obs["occl"]:
            out.append("OCCL"); self.events.append((t, "OCCL", 1.0))
        self.tilt_ema = 0.6 * self.tilt_ema + 0.4 * float(obs["tilt_obs"])
        if obs["tilt_obs"] > 0.9 or obs["fell"]:
            out.append("FALL"); self.events.append((t, "FALL", 1.0))
        elif (not self.push_latch) and self.tilt_ema > self.tilt_on:
            self.push_latch = True
            out.append("PUSH"); self.events.append((t, "PUSH", self.tilt_ema))
        elif self.push_latch and self.tilt_ema < self.tilt_off:
            self.push_latch = False
        if close_issued and obs["grip_meas_open"] > 0.7:
            out.append("DROPPED"); self.events.append((t, "DROPPED", 1.0))
        self.last_close = close_issued
        return out


# ---------------- controller chunk synthesis ----------------
@dataclass
class ChunkConfig:
    T_a: int = 8
    latency: float = 1.0          # mean response latency in control ticks
    use_recovery: bool = True
    use_prosody: bool = True
    use_safe_tail: bool = True
    use_overlap: bool = True
    use_getup: bool = True
    tail: int = 2
    cross: int = 2
    p_event_loss: float = 0.0     # best-effort event channel loss
    seed: int = 0

@dataclass
class ChunkPlan:
    acts: np.ndarray        # (T_a, 2)
    speeds: np.ndarray      # (T_a,)
    closes: np.ndarray      # (T_a,) bool
    getup: bool = False
    push_scale: float = 1.0

class Runtime:
    def __init__(self, obs, cfg: ChunkConfig, rng: np.random.Generator):
        self.cfg = cfg; self.rng = rng
        self.det = Detector(); self.det.reset(obs)
        self.last_act = np.zeros(2)
        self.phase = "approach"     # approach / grasp / lift / transport / place / done
        self.stabilize_left = 0
        self.prev_chunk: Optional[ChunkPlan] = None
        self.last_speed = 1.0
        self.last_close = False
        self.getup_pending = False
        self.raised = 0
        self.events_seen: List[Tuple[int, str]] = []

    def _plan(self, obs: Dict[str, object], t: int) -> ChunkPlan:
        cfg = self.cfg
        T = cfg.T_a
        acts = np.zeros((T, 2)); speeds = np.ones(T); closes = np.zeros(T, dtype=bool)
        # boundary detection (only at get_action time!)
        evs: List[str] = []
        if cfg.use_recovery:
            evs = self.det.update(t, t, obs, self.last_close)
            if cfg.p_event_loss > 0:
                evs = [e for e in evs if self.rng.random() >= cfg.p_event_loss]
        if "FALL" in evs and cfg.use_getup and obs.get("fell", False):
            self.getup_pending = True
            return ChunkPlan(acts, np.zeros(T), closes, getup=True)
        if "PUSH" in evs and cfg.use_prosody:
            self.stabilize_left = max(self.stabilize_left, 1)
        if ("OBJ_MOVED" in evs or "DROPPED" in evs) and cfg.use_recovery:
            self.phase = "approach"
        # belief repair on contact validation (from PARD v1)
        actual_holding = bool(obs.get("holding", obs["grip_meas_open"] < 0.5))
        if cfg.use_recovery:
            if not actual_holding and self.phase in ("grasp", "lift", "transport", "place"):
                self.phase = "approach"
            elif actual_holding and self.phase in ("approach", "grasp"):
                self.phase = "lift"; self.raised = 0

        # prosody (low-rate style) at chunk boundary
        tilt = self.det.tilt_ema if cfg.use_recovery else float(obs["tilt_obs"])
        speed = 1.0; push_scale = 1.0
        if cfg.use_prosody and self.stabilize_left > 0:
            push_scale = 0.65
            speed = 0.55
            self.stabilize_left -= 1
        elif cfg.use_prosody and tilt > 0.30:
            push_scale = 0.72
            speed = 0.60 if tilt > 0.50 else 0.80

        # internal open-loop belief simulation
        prev_anchor = (self.prev_chunk.acts[-1] if self.prev_chunk is not None
                       and len(self.prev_chunk.acts) else self.last_act.copy())
        b_grip = obs["grip"].copy()
        b_obj = obs["obj"].copy() if obs["obj"] is not None else self.det.anchor.copy()
        b_goal = obs["goal"].copy()
        b_holding = bool(obs["holding"]) if "holding" in obs else (obs["grip_meas_open"] < 0.5)
        # observe() includes holding in this simulator; in real use grip_meas_open
        b_raised = self.raised
        phase = self.phase
        occl = bool(obs["occl"])
        for j in range(T):
            a = np.zeros(2); close = False
            if occl:
                if j < 4 and np.linalg.norm(self.last_act) > 1e-6:
                    a = self.last_act.copy()
            elif phase == "approach":
                d = float(np.linalg.norm(b_grip - b_obj))
                if d > CONTACT_R:
                    step_cap = min(1.0, 0.8 * d / 0.5)
                    a = (b_obj - b_grip) / max(d, 1e-6) * step_cap
                else:
                    close = True; phase = "grasp"
            elif phase == "grasp":
                close = True
                d = float(np.linalg.norm(b_grip - b_obj))
                if d > CONTACT_R:
                    a = (b_obj - b_grip) / max(d, 1e-6)
                else:
                    b_holding = True  # open-loop assumption
                    phase = "lift"; b_raised = 0
            elif phase == "lift":
                close = True
                b_raised += 1
                if b_raised >= LIFT_STEPS:
                    phase = "transport"
            elif phase == "transport":
                close = True
                d = float(np.linalg.norm(b_grip - b_goal))
                if d < 0.35:
                    phase = "place"
                else:
                    a = (b_goal - b_grip) / max(d, 1e-6)
                    if d < 0.8:
                        speed = min(speed, 0.6)
            elif phase == "place":
                close = False
                d = float(np.linalg.norm(b_grip - b_goal))
                if d < 0.35:
                    phase = "done"
                else:
                    phase = "approach"
            else:
                pass
            sp = speed
            # shaping applied before belief update so plan matches execution
            if cfg.use_safe_tail and T > 1 and j >= T - cfg.tail:
                alpha = (T - j) / (cfg.tail + 1.0)
                a = a * alpha
                sp = sp * max(0.35, alpha)
            if cfg.use_overlap and (not evs) and j < min(cfg.cross, T):
                # cosine-gated overlap-add: smooth only when old/new directions agree,
                # never average across a direction reversal / event boundary
                na = float(np.linalg.norm(a)); npv = float(np.linalg.norm(prev_anchor))
                if na > 1e-6 and npv > 1e-6 and float(np.dot(a, prev_anchor)) / (na * npv) > 0.5:
                    beta = (j + 1.0) / (cfg.cross + 1.0)
                    a = (1.0 - beta) * prev_anchor + beta * a
                prev_anchor = a
            acts[j] = a; closes[j] = close; speeds[j] = sp
            b_grip = np.clip(b_grip + np.clip(a, -1, 1) * 0.5 * sp, -3.5, 3.5)
        self.phase = phase
        self.raised = b_raised
        self.last_close = bool(closes[-1])
        self.last_speed = speed
        return ChunkPlan(acts, speeds, closes, push_scale=push_scale)

    def choose_latency(self) -> int:
        L = self.rng.normal(self.cfg.latency, 0.35)
        return int(max(0, np.ceil(L)))


def run_episode(env: Env, cfg: ChunkConfig, seed: int = 0) -> Dict[str, object]:
    rng = np.random.default_rng(seed + 777)
    env.reset()
    obs = env.observe()
    rt = Runtime(obs, cfg, rng)
    prev_a = np.zeros(2)
    jerks: List[float] = []
    boundary_jerks: List[float] = []
    stale_steps = 0
    req_count = 0
    while env.t < env.max_steps and not env.done_ok:
        if env.fell:
            # only at get_action boundary; runtime may request getup
            if cfg.use_getup and cfg.use_recovery:
                env.step(np.zeros(2), 0.0, False, getup=True)
                if env.fell:
                    break
                rt.det.tilt_ema = 0.15
                obs = env.observe()
                continue
            else:
                break
        # network/latency wait before chunk
        L = rt.choose_latency()
        env.wait(L)
        req_count += 1
        obs = env.observe()
        if env.done_ok or env.t >= env.max_steps:
            break
        plan = rt._plan(obs, env.t)
        if plan.getup:
            env.step(np.zeros(2), 0.0, False, getup=True)
            if env.fell:
                break
            obs = env.observe()
            continue
        env.push_scale = plan.push_scale
        # execute chunk open-loop (evaluator)
        for j in range(cfg.T_a):
            if env.t >= env.max_steps or env.done_ok:
                break
            if env.fell:
                # remaining chunk is wasted; next get_action decides
                break
            a = plan.acts[j]
            jerk = float(np.linalg.norm(a - prev_a))
            jerks.append(jerk)
            if j == 0:
                boundary_jerks.append(jerk)
            prev_a = a
            env.step(a, float(plan.speeds[j]), bool(plan.closes[j]))
            # count stale execution after a true perturbation inside chunk
            if env.true_events and env.true_events[-1][0] == env.t - 1 and env.true_events[-1][1] in ("OBJ_MOVED", "PUSH", "FALL", "OBJ_KNOCK"):
                stale_steps += (cfg.T_a - 1 - j)
        rt.prev_chunk = plan
        rt.last_act = plan.acts[-1] if len(plan.acts) else np.zeros(2)
    return {
        "success": env.done_ok,
        "score": env.score,
        "steps": env.t,
        "fell": env.fell,
        "jerk_mean": float(np.mean(jerks)) if jerks else 0.0,
        "jerk_p99": float(np.percentile(jerks, 99)) if jerks else 0.0,
        "jerk_boundary": float(np.mean(boundary_jerks)) if boundary_jerks else 0.0,
        "stale_steps": stale_steps,
        "requests": req_count,
        "det_events": rt.det.events,
    }


def eval_cfg(cfg: ChunkConfig, p: float, n_eps: int = 200) -> Dict[str, float]:
    rs = []
    for ep in range(n_eps):
        env = Env(rng=np.random.default_rng(10_000 + 97 * ep), p_perturb=p)
        rs.append(run_episode(env, cfg, seed=ep))
    return {
        "sr": float(np.mean([r["success"] for r in rs])),
        "score": float(np.mean([r["score"] for r in rs])),
        "fell": float(np.mean([r["fell"] for r in rs])),
        "steps": float(np.mean([r["steps"] for r in rs])),
        "jerk": float(np.mean([r["jerk_mean"] for r in rs])),
        "jb": float(np.mean([r["jerk_boundary"] for r in rs])),
        "stale": float(np.mean([r["stale_steps"] for r in rs])),
        "reqs": float(np.mean([r["requests"] for r in rs])),
    }


def main() -> None:
    print("=" * 96)
    print("[PARD-STREAM/ROS v1] chunked tabletop proxy; evaluator executes returned T_a chunk open-loop")
    print("=" * 96)

    print("[1] chunk size x request latency sweep (SR / score; 200 eps each; prosody recovery on)")
    print(f"{'latency(ticks)':<16s}" + "".join(f"| p=0.15 T={T:<2d}   " for T in (1, 2, 4, 8)))
    for lat in (0.0, 0.3, 0.6, 1.0):
        cells = []
        for T in (1, 2, 4, 8):
            cfg = ChunkConfig(T_a=T, latency=lat, use_recovery=True, use_prosody=True,
                              use_safe_tail=False, use_overlap=False, use_getup=True)
            m = eval_cfg(cfg, 0.15, n_eps=200)
            cells.append(f"{m['sr']:4.0%}/{m['score']:5.1f}")
        print(f"{lat:<16.1f}" + "".join(f"| {c:<14s} " for c in cells))
    print("  -> in this proxy larger T_a wins because 1 request latency is paid per chunk;")
    print("     naive 'small chunks = more reactive' is false when latency is not negligible.")

    print()
    print("[2] T_a=8, latency=0.3: ablations (SR / score / fall / boundary-jerk / steps)")
    cfgs = [
        ("A naive chunk-boundary recovery", dict(use_recovery=True, use_prosody=False,
                                                  use_safe_tail=False, use_overlap=False, use_getup=True)),
        ("B + prosody split (speed/stance)", dict(use_recovery=True, use_prosody=True,
                                                  use_safe_tail=False, use_overlap=False, use_getup=True)),
        ("C + cosine-gated overlap-add", dict(use_recovery=True, use_prosody=True,
                                              use_safe_tail=False, use_overlap=True, use_getup=True)),
        ("D + safe tail (rejected)", dict(use_recovery=True, use_prosody=True,
                                          use_safe_tail=True, use_overlap=True, use_getup=True)),
        ("E no recovery (chunk-only)", dict(use_recovery=False, use_prosody=False,
                                            use_safe_tail=False, use_overlap=False, use_getup=False)),
    ]
    print(f"{'config':<34s}" + "".join(f"| p={p:<4.2f} SR/score/fall/jb/steps     " for p in (0.0, 0.15, 0.30)))
    for name, d in cfgs:
        cfg = ChunkConfig(T_a=8, latency=0.3, **d)
        cells = []
        for p in (0.0, 0.15, 0.30):
            m = eval_cfg(cfg, p, n_eps=200)
            cells.append(f"{m['sr']:4.0%}/{m['score']:5.1f}/{m['fell']:4.0%}/{m['jb']:.2f}/{m['steps']:5.1f}")
        print(f"{name:<34s}" + "".join(f"| {c:<29s}" for c in cells))
    print("=" * 96)

if __name__ == "__main__":
    main()
