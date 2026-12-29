#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DG-MPC v2.0 — Detection-Grounded Model Predictive Control synthetic self-check.

Inspiration words: Model Predictive Control / Object Detection.
Builds on the UniBot PARD-Stack v1.1 synthetic 2-D tabletop proxy:
  - drifting conveyor-like target (1-step detector delay) + inertia-limited gripper
  - noisy / dropout / occluded object detector (no oracle access for DG-MPC)
  - constant-velocity Kalman tracker with confidence-scaled measurement covariance
  - receding-horizon speed-sequence MPC with uncertainty-aware grasp margin
  - baselines: reactive phase machine (oracle / raw detector / tracker)
"""
from __future__ import annotations
import numpy as np
from dataclasses import dataclass
from typing import List, Optional, Tuple, Dict
from itertools import product

CONTACT_R = 0.35
LIFT_STEPS = 6
PHASE_CREDIT = {"approach": 10, "grasp": 30, "lift": 15, "transport": 20, "place": 25}
SPEED_LEVELS = (0.25, 0.45, 0.70, 1.00)
MPC_H = 3
GRASP_R = 0.68 * CONTACT_R


class Env:
    def __init__(self, rng: np.random.Generator, p_perturb: float,
                 det_noise: float = 0.09, p_miss: float = 0.15,
                 obj_speed: float = 0.07, max_steps: int = 95,
                 det_delay: int = 1):
        self.rng = rng
        self.p_perturb = p_perturb
        self.det_noise = det_noise
        self.p_miss = p_miss
        self.obj_speed = obj_speed
        self.max_steps = max_steps
        self.det_delay = det_delay

    def reset(self) -> None:
        r = self.rng
        self.obj = r.uniform(-2.2, -0.6, size=2)
        ang = r.uniform(0, 2 * np.pi)
        self.obj_vel = self.obj_speed * np.array([np.cos(ang), np.sin(ang)])
        self.goal = r.uniform(1.4, 2.6, size=2)
        self.grip = np.array([-2.9, r.uniform(-0.4, 0.4)])
        self.grip_vel = np.zeros(2)
        self.holding = False
        self.raised_steps = 0
        self.tilt = 0.0
        self.fell = False
        self.occl = 0
        self.t = 0
        self.score = 0.0
        self.done_ok = False
        self.push_scale = 1.0
        self.events: List[Tuple[int, str, float]] = []
        self.phase_credit = set()
        self.last_speed = 0.0
        src0 = self.obj.copy()
        self._det_hist: List[np.ndarray] = [src0.copy() for _ in range(self.det_delay)]

    def detect(self) -> Tuple[Optional[np.ndarray], float]:
        cur = self.grip.copy() if self.holding else self.obj.copy()
        self._det_hist.append(cur)
        src = self._det_hist[max(0, len(self._det_hist) - 1 - self.det_delay)]
        if self.occl > 0 or self.rng.random() < self.p_miss:
            return None, 0.0
        noise = self.rng.normal(0, self.det_noise, size=2)
        if self.rng.random() < 0.05:  # clutter / distractor false positive
            noise = noise + self.rng.normal(0, 1.1, size=2)
        y = src + noise
        conf = float(np.clip(0.92 - 0.55 * np.linalg.norm(noise)
                             / max(self.det_noise, 1e-6) / 3.0
                             + self.rng.normal(0, 0.04), 0.08, 0.99))
        return y, conf

    def observe_proprio(self) -> Dict[str, object]:
        open_meas = (0.15 if self.holding else 1.0) + self.rng.normal(0, 0.03)
        tilt_meas = float(np.clip(self.tilt + self.rng.normal(0, 0.05), 0, 1.2))
        return {"grip": self.grip.copy(), "grip_vel": self.grip_vel.copy(),
                "open": float(open_meas), "tilt": tilt_meas, "fell": self.fell}

    def step(self, u: np.ndarray, close: bool, getup: bool = False) -> None:
        if self.done_ok or self.t >= self.max_steps:
            return
        if self.fell:
            if getup:
                if self.rng.random() < 0.7:
                    self.fell = False
                    self.tilt = 0.15
                self.t += 12
            else:
                self.t = self.max_steps
            return

        u = np.clip(np.asarray(u, dtype=float), -1, 1)
        desired_vel = u * 0.62
        self.grip_vel = 0.55 * self.grip_vel + 0.45 * desired_vel
        speed = float(np.linalg.norm(self.grip_vel))
        self.last_speed = speed
        self.grip = np.clip(self.grip + self.grip_vel, -3.2, 3.2)

        if not self.holding:
            d = float(np.linalg.norm(self.grip - self.obj))
            if close and d < CONTACT_R:
                align = float(np.clip(1.25 - 1.30 * (d / CONTACT_R) ** 2, 0.05, 1.0))
                p_succ = float(np.clip((0.96 - 0.38 * speed - 0.25 * self.tilt)
                                       * align, 0.06, 0.96))
                if self.rng.random() < p_succ:
                    self.holding = True
                    self.raised_steps = 0
                else:
                    self.obj = self.obj + self.rng.normal(0, 0.10, size=2)
                    self.events.append((self.t, "GRASP_FAIL", speed))
            elif close and d < CONTACT_R + 0.18:
                self.obj = self.obj + _unit(self.obj - self.grip) * 0.03
                self.events.append((self.t, "GRASP_EARLY", d))
        else:
            self.obj = self.grip.copy()
            if self.raised_steps < LIFT_STEPS:
                self.raised_steps += 1
            if (not close) and self.raised_steps >= LIFT_STEPS:
                if float(np.linalg.norm(self.grip - self.goal)) < 0.35:
                    self.done_ok = True
                self.holding = False
                self.obj_vel = self.rng.normal(0, 0.02, size=2)
        self.t += 1

        if not self.holding:
            self.obj = self.obj + self.obj_vel
            for k in range(2):
                if self.obj[k] < -2.6:
                    self.obj[k] = -2.6 + (-2.6 - self.obj[k])
                    self.obj_vel[k] = -self.obj_vel[k]
                elif self.obj[k] > 0.4:
                    self.obj[k] = 0.4 - (self.obj[k] - 0.4)
                    self.obj_vel[k] = -self.obj_vel[k]
            self.obj_vel = self.obj_vel + self.rng.normal(0, 0.002, 2)

        if self.rng.random() < self.p_perturb:
            x = self.rng.random()
            if x < 0.35:
                if self.holding:
                    if self.rng.random() < 0.5 + 0.4 * speed:
                        self.holding = False
                        self.obj = self.grip + self.rng.normal(0, 0.3, size=2)
                        self.obj_vel = self.rng.normal(0, 0.03, size=2)
                        self.events.append((self.t, "OBJ_KNOCK", 1.0))
                else:
                    self.obj_vel = self.obj_vel + self.rng.normal(0, 0.04, size=2)
                    self.events.append((self.t, "OBJ_MOVED", 1.0))
            elif x < 0.70:
                inc = self.rng.uniform(0.20, 0.45) * self.push_scale
                self.tilt += inc
                self.events.append((self.t, "PUSH", inc))
                if self.tilt >= 1.0:
                    self.fell = True
                    self.events.append((self.t, "FALL", self.tilt))
                    if self.holding:
                        self.holding = False
                        self.obj = self.grip + self.rng.normal(0, 0.3, size=2)
                        self.obj_vel = self.rng.normal(0, 0.03, size=2)
            else:
                self.occl = 8
                self.events.append((self.t, "OCCL", 8.0))

        decay = 0.06 if speed < 0.5 else 0.02
        self.tilt = max(0.0, self.tilt - decay)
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
        if self.fell:
            self.t = self.max_steps

    def _credit(self, ph: str) -> None:
        if ph not in self.phase_credit:
            self.phase_credit.add(ph)
            self.score += PHASE_CREDIT[ph]


class Tracker:
    def __init__(self, init_pos: np.ndarray, latency: int = 1, r0: float = 0.10):
        self.x = np.array([init_pos[0], init_pos[1], 0.0, 0.0], float)
        self.P = np.diag([0.05, 0.05, 0.04, 0.04])
        self.F = np.array([[1, 0, 1, 0], [0, 1, 0, 1],
                           [0, 0, 1, 0], [0, 0, 0, 1]], float)
        self.H = np.array([[1, 0, 0, 0], [0, 1, 0, 0]], float)
        self.Qbase = np.diag([0.0015, 0.0015, 0.006, 0.006])
        self.r0 = r0
        self.latency = latency
        self.t_state = 0
        self.miss = 0
        self.last_conf = 0.0
        self.last_reject = False
        self.n_reject = 0

    def _predict(self, P: np.ndarray, x: np.ndarray, mult: float = 1.0):
        return self.F @ x, self.F @ P @ self.F.T + self.Qbase * mult

    def _update(self, y: np.ndarray, conf: float) -> bool:
        R = (self.r0 / max(conf, 0.08)) ** 2 * np.eye(2)
        innov = np.asarray(y) - self.H @ self.x
        S = self.H @ self.P @ self.H.T + R
        maha = float(innov @ np.linalg.inv(S) @ innov)
        if maha > 13.8 and self.miss < 3:  # chi2_2 ~99.9% innovation gate
            self.last_reject = True
            self.n_reject += 1
            return False
        K = self.P @ self.H.T @ np.linalg.inv(S)
        self.x = self.x + K @ innov
        self.P = (np.eye(4) - K @ self.H) @ self.P
        self.P = 0.5 * (self.P + self.P.T)
        self.miss = 0
        self.last_conf = conf
        return True

    def step(self, t_cur: int, y: Optional[np.ndarray], conf: float):
        """Assimilate delayed measurement at t_cur-latency, output current belief."""
        target_t = t_cur - self.latency
        while self.t_state < target_t:
            mult = 1.0 + 1.2 * self.miss
            self.x, self.P = self._predict(self.P, self.x, mult)
            self.t_state += 1
        if y is not None and target_t >= 0:
            self._update(y, conf)
        self.last_reject = False
        if y is None:
            self.miss += 1
            self.last_conf = 0.0
        # predict forward from measurement time to current time
        x_out, P_out = self.x.copy(), self.P.copy()
        for _ in range(max(0, t_cur - self.t_state)):
            mult = 1.0 + 0.5 * self.miss
            x_out, P_out = self._predict(P_out, x_out, mult)
        pos = x_out[:2].copy()
        vel = x_out[2:].copy()
        unc = float(np.sqrt(max(0.0, P_out[0, 0] + P_out[1, 1])))
        return pos, vel, unc

    def pos(self) -> np.ndarray:
        return self.x[:2].copy()

    def vel(self) -> np.ndarray:
        return self.x[2:].copy()

    def unc(self) -> float:
        return float(np.sqrt(max(0.0, self.P[0, 0] + self.P[1, 1])))


@dataclass
class Config:
    perception: str = "oracle"     # oracle / raw / tracker
    planner: str = "reactive"      # reactive / mpc
    use_uq: bool = True
    use_getup: bool = True
    horizon: int = MPC_H


def _unit(v: np.ndarray) -> np.ndarray:
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-9 else np.zeros_like(v)


def _grasp_fail_prob(speed: float, tilt: float, unc: float = 0.0) -> float:
    p_s = 0.96 - 0.38 * speed - 0.25 * tilt
    p_s -= 0.35 * max(0.0, unc - 0.45)
    return float(np.clip(1.0 - p_s, 0.04, 0.96))


class DGMpcPlanner:
    """Discrete speed-sequence receding-horizon MPC (inertia-aware)."""

    def __init__(self, horizon: int = MPC_H, use_uq: bool = True):
        self.H = horizon
        self.use_uq = use_uq
        self.seqs = np.array(list(product(SPEED_LEVELS, repeat=horizon)), float)

    def plan_approach(self, grip: np.ndarray, gvel: np.ndarray,
                      obj_p: np.ndarray, obj_v: np.ndarray,
                      tilt: float, unc: float) -> float:
        H = self.H
        N = len(self.seqs)
        gp = np.tile(grip, (N, 1))
        gv = np.tile(gvel, (N, 1))
        op = np.tile(obj_p, (N, 1))
        ov = np.tile(obj_v, (N, 1))
        total = np.zeros(N)
        done = np.zeros(N, dtype=bool)
        for j in range(H):
            dirs = op - gp
            norms = np.linalg.norm(dirs, axis=1, keepdims=True)
            dirs = np.where(norms > 1e-9, dirs / np.maximum(norms, 1e-9), 0.0)
            desired = dirs * (self.seqs[:, j][:, None] * 0.62)
            gv_new = 0.55 * gv + 0.45 * desired
            gp_new = gp + gv_new
            op_new = op + ov
            d_new = np.linalg.norm(gp_new - op_new, axis=1)
            speed_now = np.linalg.norm(gv_new, axis=1)
            fail = np.array([_grasp_fail_prob(float(v), tilt,
                                              unc if self.use_uq else 0.0)
                             for v in speed_now])
            cost_contact = 1.5 * j + 24.0 * fail + 3.0 * (d_new / CONTACT_R)
            cost_free = d_new + 1.5 * (H - j) + 0.25 * speed_now
            if self.use_uq:
                excess = max(0.0, unc - 0.45)
                cost_contact = cost_contact + 4.0 * excess * speed_now
                cost_free = cost_free + 2.0 * (excess ** 2)
            hit = (d_new < GRASP_R) & (~done)
            total += np.where(hit, cost_contact, np.where(~done, cost_free, 0.0))
            done = done | hit
            gp, gv, op = gp_new, gv_new, op_new
        i = int(np.argmin(total))
        return float(self.seqs[i, 0])

    def plan_transport(self, grip: np.ndarray, gvel: np.ndarray,
                       goal: np.ndarray, tilt: float, unc: float) -> float:
        H = self.H
        N = len(self.seqs)
        gp = np.tile(grip, (N, 1))
        gv = np.tile(gvel, (N, 1))
        tilt_v = np.full(N, tilt)
        total = np.zeros(N)
        for j in range(H):
            dirs = goal - gp
            norms = np.linalg.norm(dirs, axis=1, keepdims=True)
            dirs = np.where(norms > 1e-9, dirs / np.maximum(norms, 1e-9), 0.0)
            desired = dirs * (self.seqs[:, j][:, None] * 0.62)
            gv = 0.55 * gv + 0.45 * desired
            gp = gp + gv
            speed_now = np.linalg.norm(gv, axis=1)
            decay = np.where(speed_now < 0.5, 0.06, 0.02)
            tilt_v = np.maximum(0.0, tilt_v - decay)
            risk = 0.18 * (speed_now ** 2) \
                   + 2.0 * np.maximum(0.0, tilt_v - 0.25) ** 2 \
                   + 0.5 * speed_now * np.maximum(0.0, tilt_v - 0.15)
            total += risk + 1.8
        total += np.linalg.norm(gp - goal, axis=1)
        i = int(np.argmin(total))
        return float(self.seqs[i, 0])


def run_episode(env: Env, cfg: Config) -> Dict[str, object]:
    env.reset()
    meas, conf = env.detect()
    if meas is None:
        meas = env.obj.copy()
        conf = 0.3
    tracker = Tracker(meas, latency=env.det_delay)
    planner = DGMpcPlanner(cfg.horizon, cfg.use_uq)
    obj_est = meas.copy()
    obj_vel = np.zeros(2)
    unc = 0.0

    phase = "approach"
    lift_left = LIFT_STEPS
    stabilize_left = 0
    last_raw: Optional[np.ndarray] = None
    last_raw_v = np.zeros(2)
    n_mpc_calls = 0

    while env.t < env.max_steps and not env.done_ok and not env.fell:
        prop = env.observe_proprio()
        grip = prop["grip"]
        gvel = prop["grip_vel"]
        tilt_obs = float(prop["tilt"])
        holding_believed = prop["open"] < 0.5

        meas, conf = env.detect()
        if cfg.perception == "oracle":
            obj_est = env.obj.copy()
            obj_vel = env.obj_vel.copy()
            unc = 0.0
        else:
            t_cur = env.t
            tpos, tvel, tunc = tracker.step(t_cur, meas, conf)
            if meas is not None:
                prev = last_raw if last_raw is not None else meas
                last_raw_v = 0.6 * last_raw_v + 0.4 * (meas - prev)
                last_raw = meas.copy()
            if cfg.perception == "raw":
                if last_raw is not None:
                    obj_est = last_raw.copy()
                    obj_vel = last_raw_v.copy()
                else:
                    obj_est = env.obj.copy()
                    obj_vel = np.zeros(2)
                unc = 0.16
            else:
                obj_est = tpos
                obj_vel = tvel
                unc = tunc

        if prop["fell"]:
            if cfg.use_getup:
                env.step(np.zeros(2), False, getup=True)
                prop = env.observe_proprio()
                if env.fell:
                    break
                stabilize_left = 4
                phase = "approach"
                continue
            break

        tilt_ema = tilt_obs if cfg.perception == "oracle" else 0.7 * tilt_obs + 0.3 * env.tilt
        speed_cap = 1.0
        if stabilize_left > 0 or tilt_ema > 0.45:
            env.push_scale = 0.65
            speed_cap = 0.35 if (stabilize_left > 0 or tilt_ema > 0.55) else 0.6
        else:
            env.push_scale = 1.0

        if holding_believed:
            if phase == "approach":
                phase = "lift"
                lift_left = LIFT_STEPS
            if phase == "lift":
                lift_left -= 1
                if lift_left <= 0:
                    phase = "transport"
        else:
            if phase in ("lift", "transport", "place"):
                phase = "approach"

        close = False
        if cfg.planner == "reactive":
            if phase == "approach":
                d = float(np.linalg.norm(grip - obj_est))
                if d > CONTACT_R:
                    speed = min(speed_cap, max(0.25, min(1.0, d / 0.6)))
                    u = _unit(obj_est - grip) * speed
                else:
                    u = _unit(obj_est - grip) * 0.2
                    close = True
            elif phase == "lift":
                close = True
                u = np.zeros(2)
            elif phase == "transport":
                close = True
                d = float(np.linalg.norm(grip - env.goal))
                if d > 0.30:
                    u = _unit(env.goal - grip) * speed_cap
                else:
                    phase = "place"
                    u = np.zeros(2)
            else:
                close = False
                u = _unit(env.goal - grip) * min(0.5, speed_cap)
        else:  # DG-MPC
            if phase == "approach":
                if cfg.use_uq and unc > 1.20:
                    u = _unit(obj_est - grip) * min(speed_cap, 0.45)
                    close = False
                else:
                    n_mpc_calls += 1
                    speed = planner.plan_approach(grip, gvel, obj_est, obj_vel,
                                                  tilt_ema, unc)
                    speed = min(speed, speed_cap)
                    d = float(np.linalg.norm(grip - obj_est))
                    excess = max(0.0, unc - 0.45)
                    margin = min(0.5 * excess, 0.10) if cfg.use_uq else 0.0
                    if d < GRASP_R - margin and (not cfg.use_uq or unc < 0.80):
                        close = True
                        u = _unit(obj_est - grip) * min(speed, 0.25)
                    else:
                        u = _unit(obj_est - grip) * speed
            elif phase == "lift":
                close = True
                u = np.zeros(2)
            elif phase == "transport":
                close = True
                n_mpc_calls += 1
                speed = planner.plan_transport(grip, gvel, env.goal,
                                               tilt_ema, unc)
                speed = min(speed, speed_cap)
                d = float(np.linalg.norm(grip - env.goal))
                if d < 0.28:
                    phase = "place"
                    u = np.zeros(2)
                else:
                    u = _unit(env.goal - grip) * speed
            else:
                close = False
                d = float(np.linalg.norm(grip - env.goal))
                if d > 0.26:
                    u = _unit(env.goal - grip) * min(0.35, speed_cap)
                else:
                    u = np.zeros(2)

        if stabilize_left > 0:
            u = np.zeros(2)
            stabilize_left -= 1
            if phase == "approach":
                close = False

        env.step(u, close)

    return {"success": env.done_ok, "score": env.score, "fell": env.fell,
            "steps": env.t, "mpc_calls": n_mpc_calls,
            "tracker_rejects": tracker.n_reject}


def eval_config(cfg: Config, p: float, n_eps: int = 160,
                det_noise: float = 0.09, p_miss: float = 0.15,
                seed0: int = 20_000) -> Dict[str, float]:
    rows = []
    for ep in range(n_eps):
        env = Env(np.random.default_rng(seed0 + 131 * ep), p,
                  det_noise=det_noise, p_miss=p_miss)
        rows.append(run_episode(env, cfg))
    return {"sr": float(np.mean([r["success"] for r in rows])),
            "score": float(np.mean([r["score"] for r in rows])),
            "fall": float(np.mean([r["fell"] for r in rows])),
            "steps": float(np.mean([r["steps"] for r in rows]))}


def perception_diag(det_noise: float = 0.09, p_miss: float = 0.15,
                    n_eps: int = 30, T: int = 70) -> Dict[str, float]:
    raw_err, trk_err = [], []
    rejects = 0
    for ep in range(n_eps):
        env = Env(np.random.default_rng(7000 + 37 * ep), 0.0,
                  det_noise=det_noise, p_miss=p_miss)
        env.reset()
        m, c = env.detect()
        tr = Tracker(m if m is not None else env.obj.copy(), latency=env.det_delay)
        raw = m
        for t in range(T):
            env.step(np.zeros(2), False)
            m, c = env.detect()
            if m is not None:
                raw = m.copy()
            pos, _, _ = tr.step(t + 1, m, c)
            rejects += tr.n_reject
            if raw is not None:
                raw_err.append(float(np.linalg.norm(raw - env.obj)))
            trk_err.append(float(np.linalg.norm(pos - env.obj)))
    rmse = lambda x: float(np.sqrt(np.mean(np.square(x))))
    return {"raw_rmse": rmse(raw_err), "trk_rmse": rmse(trk_err),
            "rejects_per_ep": rejects / max(1, n_eps)}


def main() -> None:
    print("=" * 92)
    print("DG-MPC v2.0 synthetic self-check | drifting target + inertia + noisy detector (delay=1)")
    print("=" * 92)
    d0 = perception_diag(0.09, 0.15)
    d1 = perception_diag(0.22, 0.30)
    print(f"[perception] 1-step delay, 5% clutter | default: raw RMSE={d0['raw_rmse']:.3f} "
          f"tracker RMSE={d0['trk_rmse']:.3f}")
    print(f"             high-noise (sigma=0.22, miss=0.30): raw RMSE={d1['raw_rmse']:.3f} "
          f"tracker RMSE={d1['trk_rmse']:.3f}")
    print()
    cfgs = [
        ("B0 Oracle + reactive", Config(perception="oracle", planner="reactive")),
        ("B1 RawDet + reactive", Config(perception="raw", planner="reactive")),
        ("B2 Tracker + reactive", Config(perception="tracker", planner="reactive")),
        ("B3 DG-MPC (tracker+MPC+UQ)", Config(perception="tracker", planner="mpc", use_uq=True)),
        ("B4 DG-MPC w/o UQ margin", Config(perception="tracker", planner="mpc", use_uq=False)),
    ]
    print(f"{'config':<30s}" + "".join(f"| p={p:<4.2f} (SR/score/fall/steps) " for p in (0.0, 0.15, 0.30)))
    for name, cfg in cfgs:
        cells = []
        for p in (0.0, 0.15, 0.30):
            m = eval_config(cfg, p)
            cells.append(f"{m['sr']:4.0%}/{m['score']:5.1f}/{m['fall']:3.0%}/{m['steps']:4.1f} ")
        print(f"{name:<30s}" + "".join(f"| {c}" for c in cells))
    print()
    print("[robustness] high detector noise sigma=0.22, miss=0.30, p_perturb=0.15 (160 eps)")
    cfgs_rob = [
        ("RawDet + reactive", Config(perception="raw", planner="reactive")),
        ("Tracker + reactive", Config(perception="tracker", planner="reactive")),
        ("DG-MPC full", Config(perception="tracker", planner="mpc", use_uq=True)),
    ]
    for name, cfg in cfgs_rob:
        m = eval_config(cfg, 0.15, det_noise=0.22, p_miss=0.30)
        print(f"  {name:<24s} SR={m['sr']:.0%}  score={m['score']:.1f}  fall={m['fall']:.0%}  steps={m['steps']:.1f}")
    print()
    print("[horizon ablation] tracker+MPC+UQ at p=0.15 (120 eps)")
    for H in (1, 2, 3):
        cfg = Config(perception="tracker", planner="mpc", use_uq=True, horizon=H)
        m = eval_config(cfg, 0.15, n_eps=120)
        print(f"  H={H}: SR={m['sr']:.0%}  score={m['score']:.1f}  steps={m['steps']:.1f}")
    print("=" * 92)


if __name__ == "__main__":
    main()
