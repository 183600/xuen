#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PARD-Stack v2.0 — Belief-State Prognostic Maintenance Stack（UniBot-V1 合成自检）

本轮灵感词：状态估计 / 预测性维护。
机制链：因子化信念状态估计（对象位姿 + 夹爪滑移/健康 + 人形平衡）
        → 健康指标 HI 与剩余可用寿命 RUL 预测
        → 预测性维护调度（预防性重抓 / 稳定 / 重感知 / 健康感知限速）
说明：纯合成环境（2-D 桌面抓取-搬运-放置代理），在 v1.1 基础上加入
      观测噪声与连续滑移退化过程；仅作机制级自检，非真机结果。
"""
from __future__ import annotations
import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import numpy as np

PHASE_CREDIT = {"approach": 10, "grasp": 30, "lift": 15, "transport": 20, "place": 25}
CONTACT_R = 0.25
LIFT_STEPS = 6
SLIP_FAIL = 1.0
GRASP_BASE_OPEN = 0.15
GRASP_SLIP_GAIN = 0.55


def norm_cdf(z: float) -> float:
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


@dataclass
class EnvV2:
    rng: np.random.Generator
    p_perturb: float
    max_steps: int = 150
    vision_noise: float = 0.05
    slip_scale: float = 1.0
    obj: Optional[np.ndarray] = None
    goal: Optional[np.ndarray] = None
    grip: Optional[np.ndarray] = None
    holding: bool = False
    raised_steps: int = 0
    slip: float = 0.0
    tilt: float = 0.0
    fell: bool = False
    occl: int = 0
    t: int = 0
    score: float = 0.0
    done_ok: bool = False
    push_scale: float = 1.0
    events: List[Tuple[int, str, float]] = field(default_factory=list)
    phase_credit: set = field(default_factory=set)

    def reset(self) -> None:
        self.obj = self.rng.uniform(-2.5, 0.0, size=2)
        self.goal = self.rng.uniform(1.5, 2.8, size=2)
        self.grip = np.array([-3.0, -3.0])
        self.holding = False
        self.raised_steps = 0
        self.slip = 0.0
        self.tilt = 0.0
        self.fell = False
        self.occl = 0
        self.t = 0
        self.score = 0.0
        self.done_ok = False
        self.push_scale = 1.0
        self.events = []
        self.phase_credit = set()

    def observe(self) -> Dict[str, object]:
        vis = self.occl <= 0
        obj_pos = self.grip.copy() if self.holding else self.obj
        z_obj = None
        if vis:
            z_obj = obj_pos + self.rng.normal(0.0, self.vision_noise, size=2)
        if self.holding:
            meas_open = GRASP_BASE_OPEN + GRASP_SLIP_GAIN * self.slip + self.rng.normal(0.0, 0.03)
        else:
            meas_open = 1.0 + self.rng.normal(0.0, 0.03)
        return {
            "obj": z_obj,
            "goal": self.goal.copy(),
            "grip": self.grip.copy(),
            "grip_meas_open": float(meas_open),
            "tilt_obs": float(min(1.0, max(0.0, self.tilt + self.rng.normal(0.0, 0.06)))),
            "fell": self.fell,
            "occl": self.occl > 0,
        }

    def step(self, act: np.ndarray, speed: float, close: bool,
             getup: bool = False, maint: Optional[str] = None) -> None:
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
        speed = float(np.clip(speed, 0.0, 1.0))

        if maint == "regrasp" and self.holding:
            self.slip = max(0.0, self.slip - 0.34)
        else:
            self.grip = np.clip(self.grip + np.clip(act, -1, 1) * 0.5 * speed, -3.2, 3.2)

        if not self.holding:
            d = float(np.linalg.norm(self.grip - self.obj))
            if close and d < CONTACT_R and maint is None:
                p_succ = float(np.clip(0.95 - 0.40 * speed - 0.30 * self.tilt, 0.15, 0.95))
                if self.rng.random() < p_succ:
                    self.holding = True
                    self.raised_steps = 0
                    self.slip = 0.0
                else:
                    self.obj = self.obj + self.rng.normal(0.0, 0.08, size=2)
                    self.events.append((self.t, "GRASP_FAIL", speed))
        else:
            if self.raised_steps < LIFT_STEPS:
                self.raised_steps += 1
            if not (maint == "regrasp"):
                base = 0.0015 + 0.012 * speed + 0.008 * max(self.tilt, 0.0)
                self.slip += self.slip_scale * base
            if (not close) and self.raised_steps >= LIFT_STEPS:
                if float(np.linalg.norm(self.grip - self.goal)) < 0.35:
                    self.done_ok = True
                self.holding = False
                self.slip = 0.0
        self.t += 1

        if self.rng.random() < self.p_perturb:
            u = self.rng.random()
            if u < 0.40:
                if self.holding:
                    inc = self.rng.uniform(0.18, 0.38) * (0.7 + 0.6 * speed)
                    self.slip += inc
                    self.events.append((self.t, "OBJ_KNOCK", float(inc)))
                    if self.slip >= SLIP_FAIL:
                        self.holding = False
                        self.slip = 0.0
                        self.obj = self.grip + self.rng.normal(0.0, 0.3, size=2)
                        self.events.append((self.t, "SLIP_DROP", 1.0))
                else:
                    delta = self.rng.normal(0.0, 1.2, size=2)
                    self.obj = self.obj + delta
                    self.events.append((self.t, "OBJ_MOVED", float(np.linalg.norm(delta))))
            elif u < 0.75:
                inc = self.rng.uniform(0.20, 0.45) * self.push_scale
                self.tilt += inc
                self.events.append((self.t, "PUSH", inc))
                if self.tilt >= 1.0:
                    self.fell = True
                    if self.holding:
                        self.holding = False
                        self.slip = 0.0
                        self.obj = self.grip + self.rng.normal(0.0, 0.3, size=2)
                    self.events.append((self.t, "FALL", self.tilt))
            else:
                self.occl = 8
                self.events.append((self.t, "OCCL", 8.0))

        if self.holding and self.slip >= SLIP_FAIL:
            self.holding = False
            self.slip = 0.0
            self.obj = self.grip + self.rng.normal(0.0, 0.3, size=2)
            self.events.append((self.t, "SLIP_DROP", 1.0))

        self.tilt = max(0.0, self.tilt - (0.06 if speed < 0.5 else 0.02))
        if self.occl > 0:
            self.occl -= 1
        if self.holding:
            self._credit("approach")
            self._credit("grasp")
            if self.raised_steps >= LIFT_STEPS:
                self._credit("lift")
            if float(np.linalg.norm(self.grip - self.goal)) < 0.35:
                self._credit("transport")
        else:
            if self.obj is not None and float(np.linalg.norm(self.grip - self.obj)) < CONTACT_R:
                self._credit("approach")
        if self.done_ok:
            self._credit("place")
        if self.fell:
            self.t = self.max_steps

    def _credit(self, ph: str) -> None:
        if ph not in self.phase_credit:
            self.phase_credit.add(ph)
            self.score += PHASE_CREDIT[ph]


# ================= 2. 状态估计器 =================

class PoseBelief:
    """对象位姿的线性高斯信念（2-D 位置，噪声观测 + 遮挡预测 + 机动检测）。"""

    def __init__(self, vision_noise: float = 0.05) -> None:
        self.R = (vision_noise ** 2) * np.eye(2)
        self.mu = np.zeros(2)
        self.P = np.eye(2) * 0.25
        self.prev_grip: Optional[np.ndarray] = None
        self.outlier_run = 0
        self.moved_event = False

    def reset(self, z: Optional[np.ndarray], grip: np.ndarray) -> None:
        self.mu = z.copy() if z is not None else np.zeros(2)
        self.P = self.R.copy() if z is not None else np.eye(2) * 1.0
        self.prev_grip = grip.copy()
        self.outlier_run = 0
        self.moved_event = False

    def predict(self, grip: np.ndarray, holding_est: bool) -> None:
        if self.prev_grip is not None and holding_est:
            self.mu = self.mu + (grip - self.prev_grip)
            self.P = self.P + (0.02 ** 2) * np.eye(2)
        else:
            self.P = self.P + (0.04 ** 2) * np.eye(2)
        self.prev_grip = grip.copy()

    def update(self, z: Optional[np.ndarray]) -> None:
        self.moved_event = False
        if z is None:
            return
        nu = z - self.mu
        S = self.P + self.R
        nis = float(nu @ np.linalg.solve(S, nu))
        if nis > 11.34:
            self.moved_event = True
            self.mu = z.copy()
            self.P = self.R * 1.5
            self.outlier_run = 0
        else:
            self.outlier_run = 0
            K = self.P @ np.linalg.inv(S)
            self.mu = self.mu + K @ nu
            self.P = (np.eye(2) - K) @ self.P

    def uncertainty(self) -> float:
        return float(np.trace(self.P))


class GraspFilter:
    """夹爪接触模式 + 连续滑移的贝叶斯估计（观测：夹爪开口 + 指令/速度）。"""

    def __init__(self, sigma_open: float = 0.03) -> None:
        self.sigma = sigma_open
        self.R_s = (sigma_open / GRASP_SLIP_GAIN) ** 2
        self.reset()

    def reset(self) -> None:
        self.held_prob = 0.0
        self.s = 0.0
        self.r = 0.0
        self.P = np.diag([0.05 ** 2, 0.02 ** 2])
        self.was_held = False
        self.drop_event = False

    @staticmethod
    def base_drift(speed: float, tilt: float) -> float:
        return 0.0015 + 0.012 * speed + 0.008 * max(tilt, 0.0)

    def update(self, open_meas: float, speed: float, tilt_est: float,
               close_cmd: bool) -> None:
        self.drop_event = False
        mu_held = GRASP_BASE_OPEN + GRASP_SLIP_GAIN * self.s
        ll_held = math.exp(-0.5 * ((open_meas - mu_held) / self.sigma) ** 2)
        ll_free = math.exp(-0.5 * ((open_meas - 1.0) / self.sigma) ** 2)
        prior_held = min(0.999, max(0.001, 0.995 * self.held_prob + 0.0025))
        denom = prior_held * ll_held + (1.0 - prior_held) * ll_free
        post_held = (prior_held * ll_held / denom) if denom > 1e-300 else prior_held
        new_held = post_held > 0.5

        if self.was_held and not new_held:
            self.drop_event = True
        if new_held and not self.was_held:
            self.s = float(np.clip((open_meas - GRASP_BASE_OPEN) / GRASP_SLIP_GAIN, 0.0, 1.0))
            self.r = 0.0
            self.P = np.diag([0.08 ** 2, 0.03 ** 2])

        self.held_prob = post_held
        self.was_held = new_held

        if new_held:
            b = self.base_drift(speed, tilt_est)
            F = np.array([[1.0, 1.0], [0.0, 1.0]])
            Q = np.diag([0.004 ** 2, 0.004 ** 2])
            s_pred = self.s + self.r + b
            r_pred = self.r
            P_pred = F @ self.P @ F.T + Q
            s_obs = float(np.clip((open_meas - GRASP_BASE_OPEN) / GRASP_SLIP_GAIN, 0.0, 1.3))
            S = P_pred[0, 0] + self.R_s
            K = P_pred[:, 0] / S
            err = s_obs - s_pred
            self.s = float(np.clip(s_pred + K[0] * err, 0.0, 1.5))
            self.r = float(np.clip(r_pred + K[1] * err, -0.05, 0.15))
            self.P = (np.eye(2) - np.outer(K, np.array([1.0, 0.0]))) @ P_pred
        else:
            self.s = 0.0
            self.r = 0.0
            self.P = np.diag([0.02 ** 2, 0.01 ** 2])

    @property
    def holding_est(self) -> bool:
        return self.held_prob > 0.5

    def predict_fail(self, horizon: int, speed: float, tilt_est: float,
                     oracle_slip: Optional[float] = None) -> Tuple[float, float, float]:
        s = self.s if oracle_slip is None else oracle_slip
        b = self.base_drift(speed, tilt_est)
        drift = max(0.0, b + self.r)
        if s >= 0.995:
            rul = 0.0
        elif drift <= 1e-6:
            rul = 1e6
        else:
            rul = max(0.0, (SLIP_FAIL - s) / drift)
        sigma_s = math.sqrt(max(self.P[0, 0], 1e-6)) + 0.01 * math.sqrt(horizon)
        z = (s + drift * horizon - SLIP_FAIL) / max(sigma_s, 1e-3)
        p_fail = norm_cdf(z)
        return p_fail, rul, s

    def health(self) -> float:
        return float(max(0.0, 1.0 - self.s))


class TiltFilter:
    """人形平衡倾斜代理的卡尔曼估计（含变化率），用于 RUL / 跌倒风险预测。"""

    def __init__(self) -> None:
        self.x = np.zeros(2)
        self.P = np.diag([0.05 ** 2, 0.02 ** 2])

    def reset(self, tilt_obs: float) -> None:
        self.x = np.array([tilt_obs, 0.0])
        self.P = np.diag([0.05 ** 2, 0.02 ** 2])

    def update(self, tilt_obs: float, speed: float) -> None:
        decay = 0.06 if speed < 0.5 else 0.02
        F = np.array([[1.0, 1.0], [0.0, 0.7]])
        Q = np.diag([0.006 ** 2, 0.03 ** 2])
        x_pred = np.array([self.x[0] + self.x[1] - decay, 0.7 * self.x[1]])
        P_pred = F @ self.P @ F.T + Q
        S = P_pred[0, 0] + 0.06 ** 2
        K = P_pred[:, 0] / S
        err = tilt_obs - x_pred[0]
        self.x = x_pred + K * err
        self.x[0] = float(min(1.2, max(0.0, self.x[0])))
        self.x[1] = float(np.clip(self.x[1], -0.3, 0.6))
        self.P = (np.eye(2) - np.outer(K, np.array([1.0, 0.0]))) @ P_pred

    @property
    def tilt_est(self) -> float:
        return float(self.x[0])

    @property
    def rate_est(self) -> float:
        return float(self.x[1])

    def predict_fall(self, horizon: int, oracle_tilt: Optional[float] = None) -> Tuple[float, float]:
        tau = self.x[0] if oracle_tilt is None else oracle_tilt
        rate = max(0.0, self.x[1])
        if tau >= 0.995:
            rul = 0.0
        elif rate <= 1e-6:
            rul = 1e6
        else:
            rul = max(0.0, (1.0 - tau) / rate)
        sigma = math.sqrt(max(self.P[0, 0], 1e-6)) + 0.06 * math.sqrt(horizon)
        p_fall = norm_cdf((tau + rate * horizon - 1.0) / max(sigma, 1e-3))
        return p_fall, rul

    def health(self) -> float:
        return float(max(0.0, 1.0 - self.x[0]))


# ================= 3. 反应式基线（PARD v1.1 逻辑，适配 v2 环境） =================

@dataclass
class ReactiveConfig:
    use_detector: bool = True
    use_gate: bool = True
    use_getup: bool = True
    use_verifier: bool = False


class DetectorV1:
    def __init__(self) -> None:
        self.jump_thresh = 0.6
        self.tilt_on = 0.40
        self.tilt_off = 0.25
        self.anchor: Optional[np.ndarray] = None
        self.last_act = np.zeros(2)
        self.pending = 0
        self.tilt_ema = 0.0
        self.push_latch = False
        self.closed_run = 0
        self.events: List[Tuple[int, str, float]] = []

    def reset(self, obs: Dict[str, object]) -> None:
        self.anchor = obs["obj"].copy() if obs["obj"] is not None else np.zeros(2)
        self.last_act = np.zeros(2)
        self.pending = 0
        self.tilt_ema = float(obs["tilt_obs"])
        self.push_latch = False
        self.closed_run = 0
        self.events = []

    def update(self, t: int, obs: Dict[str, object], act: np.ndarray,
               close_cmd: bool) -> List[Tuple[str, float]]:
        out: List[Tuple[str, float]] = []
        if obs["obj"] is not None:
            expected = self.anchor + self.last_act * 0.5
            jump = float(np.linalg.norm(obs["obj"] - expected))
            self.pending = self.pending + 1 if jump > self.jump_thresh else 0
            if self.pending >= 2:
                out.append(("OBJ_MOVED", jump))
                self.events.append((t, "OBJ_MOVED", jump))
                self.anchor = obs["obj"].copy()
                self.pending = 0
            else:
                self.anchor = 0.5 * self.anchor + 0.5 * obs["obj"]
        if obs["occl"]:
            out.append(("OCCL", 1.0))
            self.events.append((t, "OCCL", 1.0))
        self.tilt_ema = 0.8 * self.tilt_ema + 0.2 * float(obs["tilt_obs"])
        if float(obs["tilt_obs"]) > 0.9:
            out.append(("FALL", 1.0))
            self.events.append((t, "FALL", 1.0))
        elif (not self.push_latch) and self.tilt_ema > self.tilt_on:
            self.push_latch = True
            out.append(("PUSH", self.tilt_ema))
            self.events.append((t, "PUSH", self.tilt_ema))
        elif self.push_latch and self.tilt_ema < self.tilt_off:
            self.push_latch = False
        self.closed_run = self.closed_run + 1 if close_cmd else 0
        if self.closed_run >= 3 and float(obs["grip_meas_open"]) > 0.7:
            out.append(("DROPPED", 1.0))
            self.events.append((t, "DROPPED", 1.0))
            self.closed_run = 0
        self.last_act = act
        return out


def run_reactive(env: EnvV2, cfg: ReactiveConfig) -> Dict[str, object]:
    det = DetectorV1()
    obs = env.observe()
    det.reset(obs)
    phase = "approach"
    mode = "main"
    mode_left = 0
    blind_left = -1
    lift_left = -1
    occl_coast = 0
    last_act = np.zeros(2)
    regrasp_count = 0
    stabilize_count = 0
    while env.t < env.max_steps and not env.done_ok and not env.fell:
        evs = det.update(env.t, obs, last_act,
                         phase in ("grasp_wait", "lift", "transport")) if cfg.use_detector else []
        types = {e[0] for e in evs}
        if obs["obj"] is not None:
            det.anchor = obs["obj"].copy()
        if cfg.use_detector:
            if "FALL" in types:
                if cfg.use_getup:
                    env.step(np.zeros(2), 0.0, False, True)
                    obs = env.observe()
                    if env.fell:
                        break
                    mode, mode_left = "stabilize", 6
                    stabilize_count += 1
                    continue
                break
            if "PUSH" in types and mode == "main":
                mode, mode_left = "stabilize", 6
                stabilize_count += 1
            elif ("OBJ_MOVED" in types or "DROPPED" in types) and mode == "main":
                phase = "approach"
                blind_left = -1
                lift_left = -1
                if "DROPPED" in types:
                    mode, mode_left = "re_perceive", 2
                    regrasp_count += 1
        tilt_now = det.tilt_ema if cfg.use_detector else float(obs["tilt_obs"])
        speed = 1.0
        if cfg.use_gate and (mode == "stabilize" or tilt_now > 0.22):
            env.push_scale = 0.65
            speed = 0.35 if (mode == "stabilize" or tilt_now > 0.4) else 0.6
        elif mode == "stabilize":
            speed = 0.35
        else:
            env.push_scale = 1.0
        act = np.zeros(2)
        close = False
        holding_believed = float(obs["grip_meas_open"]) < 0.5
        if mode == "re_perceive":
            mode_left -= 1
            if mode_left <= 0 and obs["obj"] is not None:
                det.anchor = obs["obj"].copy()
                mode = "main"
            env.step(np.zeros(2), 0.0, False)
            last_act = np.zeros(2)
            obs = env.observe()
            continue
        if phase == "approach":
            if obs["obj"] is None:
                if occl_coast < 6:
                    occl_coast += 1
                    act = det.last_act
            else:
                occl_coast = 0
                d_obj = float(np.linalg.norm(obs["grip"] - det.anchor))
                step_cap = min(1.0, 0.8 * d_obj / 0.5) if d_obj > CONTACT_R else 0.0
                if d_obj > CONTACT_R:
                    act = (det.anchor - obs["grip"]) / max(d_obj, 1e-6) * step_cap
                else:
                    close = True
                    act = (det.anchor - obs["grip"]) / max(d_obj, 1e-6)
                    phase = "grasp_wait" if cfg.use_detector else "blind_close"
                    blind_left = 5
        elif phase in ("grasp_wait", "blind_close"):
            close = True
            d_obj = float(np.linalg.norm(obs["grip"] - (det.anchor if obs["obj"] is not None
                                                        else obs["grip"])))
            if d_obj > CONTACT_R:
                if obs["obj"] is not None:
                    act = (det.anchor - obs["grip"]) / max(d_obj, 1e-6)
                    speed = min(speed, 0.3)
            elif phase == "grasp_wait":
                if holding_believed:
                    phase = "lift"
                    lift_left = LIFT_STEPS
            else:
                blind_left -= 1
                if blind_left <= 0:
                    phase = "lift"
                    lift_left = LIFT_STEPS
        elif phase == "lift":
            close = True
            lift_left -= 1
            if cfg.use_detector and not holding_believed:
                phase = "approach"
            elif lift_left <= 0:
                phase = "transport"
        elif phase == "transport":
            close = True
            if cfg.use_detector and not holding_believed:
                phase = "approach"
            else:
                d_goal = float(np.linalg.norm(obs["grip"] - obs["goal"]))
                if d_goal < 0.35:
                    phase = "place"
                else:
                    act = (obs["goal"] - obs["grip"]) / max(d_goal, 1e-6)
                    if d_goal < 0.8:
                        speed = min(speed, 0.6)
        elif phase == "place":
            close = False
            if float(obs["grip_meas_open"]) > 0.5:
                d_goal = float(np.linalg.norm(obs["grip"] - obs["goal"]))
                phase = "done" if d_goal < 0.35 else "approach"
        else:
            act = np.zeros(2)
        if mode == "stabilize":
            act = np.zeros(2)
            mode_left -= 1
            if mode_left <= 0:
                mode = "main"
        env.step(act, speed, close)
        last_act = act
        obs = env.observe()
    return {
        "success": env.done_ok,
        "score": env.score,
        "steps": env.t,
        "fell": env.fell,
        "regrasp": regrasp_count,
        "stabilize": stabilize_count,
        "reperceive": 0,
    }


# ================= 4. 信念状态 + 预测性维护控制器 =================

@dataclass
class BeliefConfig:
    predictive: bool = False
    oracle: bool = False
    use_getup: bool = True
    use_gate: bool = True
    p_alert_g: float = 0.35
    horizon_g: int = 8
    p_alert_b: float = 0.30
    horizon_b: int = 5
    tilt_alert: float = 0.30
    min_slip_trigger: float = 0.5
    mission_aware: bool = True
    regrasp_steps: int = 3
    stabilize_steps: int = 5
    online_log: bool = False


def run_belief(env: EnvV2, cfg: BeliefConfig) -> Dict[str, object]:
    obs = env.observe()
    pose = PoseBelief(env.vision_noise)
    pose.reset(obs["obj"], obs["grip"])
    grasp = GraspFilter()
    tiltf = TiltFilter()
    tiltf.reset(float(obs["tilt_obs"]))
    tiltf.update(float(obs["tilt_obs"]), 0.0)

    phase = "approach"
    mode = "main"
    mode_left = 0
    lift_left = -1
    maint_kind: Optional[str] = None
    maint_left = 0
    cooldown_g = 0
    cooldown_b = 0
    occl_coast = 0
    last_act = np.zeros(2)
    last_speed = 0.0
    last_close = False
    first_iter = True
    regrasp_count = 0
    prevent_regrasp = 0
    recover_regrasp = 0
    stabilize_count = 0
    prevent_stabilize = 0
    recover_stabilize = 0
    reperceive_count = 0
    logs: List[Dict[str, float]] = []

    while env.t < env.max_steps and not env.done_ok and not env.fell:
        if not first_iter:
            pose.predict(obs["grip"], grasp.holding_est)
            pose.update(obs["obj"])
            grasp.update(float(obs["grip_meas_open"]), last_speed,
                         tiltf.tilt_est, last_close)
            tiltf.update(float(obs["tilt_obs"]), last_speed)
        else:
            first_iter = False
            pose.update(obs["obj"])
            grasp.update(float(obs["grip_meas_open"]), 0.0,
                         tiltf.tilt_est, False)

        oracle_slip = env.slip if cfg.oracle else None
        oracle_tilt = env.tilt if cfg.oracle else None
        p_fail_g, rul_g, slip_est = grasp.predict_fail(
            cfg.horizon_g, last_speed, tiltf.tilt_est, oracle_slip)
        p_fall_b, rul_b = tiltf.predict_fall(cfg.horizon_b, oracle_tilt)

        if cfg.online_log:
            logs.append({
                "t": float(env.t),
                "obs_obj": obs["obj"].copy() if obs["obj"] is not None else None,
                "est_obj": pose.mu.copy(),
                "true_obj": (env.grip if env.holding else env.obj).copy(),
                "cov_trace": pose.uncertainty(),
                "slip_true": float(env.slip) if env.holding else 0.0,
                "slip_est": float(slip_est),
                "held_true": bool(env.holding),
                "held_est": bool(grasp.holding_est),
                "tilt_true": float(env.tilt),
                "tilt_est": float(tiltf.tilt_est),
                "p_fail_g": float(p_fail_g),
                "p_fall_b": float(p_fall_b),
                "rul_g": float(min(rul_g, 999.0)),
                "rul_b": float(min(rul_b, 999.0)),
            })

        if obs["fell"]:
            if cfg.use_getup:
                env.step(np.zeros(2), 0.0, False, True)
                obs = env.observe()
                if env.fell:
                    break
                pose.reset(obs["obj"], obs["grip"])
                grasp.reset()
                tiltf.reset(float(obs["tilt_obs"]))
                mode, mode_left = "stabilize", 6
                stabilize_count += 1
                last_act = np.zeros(2)
                last_speed = 0.0
                last_close = False
                first_iter = False
                continue
            break

        if mode == "main" and maint_left <= 0:
            if grasp.drop_event or (phase in ("lift", "transport") and not grasp.holding_est):
                phase = "approach"
                lift_left = -1
                mode, mode_left = "re_perceive", 2
                regrasp_count += 1
                recover_regrasp += 1
            elif pose.moved_event and not grasp.holding_est and phase in ("approach", "grasp_wait"):
                phase = "approach"
            if cfg.use_gate and not cfg.predictive and tiltf.tilt_est > 0.40:
                mode, mode_left = "stabilize", 6
                stabilize_count += 1
                recover_stabilize += 1

        if mode == "main" and maint_left <= 0 and cfg.predictive:
            d_goal_now = float(np.linalg.norm(obs["grip"] - obs["goal"]))
            mission_steps = d_goal_now / (0.5 * max(last_speed, 0.2)) + 4.0
            if phase == "lift":
                mission_steps += max(0, lift_left)
            mission_ok = (not cfg.mission_aware) or (rul_g < mission_steps + 2.0)
            trigger_regrasp = (grasp.holding_est and phase in ("lift", "transport")
                               and p_fail_g > cfg.p_alert_g
                               and slip_est >= cfg.min_slip_trigger
                               and mission_ok and cooldown_g <= 0)
            if trigger_regrasp:
                maint_kind, maint_left = "regrasp", cfg.regrasp_steps
                regrasp_count += 1
                prevent_regrasp += 1
                cooldown_g = 4
                mode = "main"
            elif ((p_fall_b > cfg.p_alert_b or tiltf.tilt_est > cfg.tilt_alert)
                  and cooldown_b <= 0 and mode != "stabilize"):
                mode, mode_left = "stabilize", cfg.stabilize_steps
                stabilize_count += 1
                prevent_stabilize += 1
                cooldown_b = 3

        if cooldown_g > 0:
            cooldown_g -= 1
        if cooldown_b > 0:
            cooldown_b -= 1

        speed = 1.0
        env.push_scale = 1.0
        if mode == "stabilize":
            speed = 0.35
            env.push_scale = 0.65
        elif cfg.use_gate and cfg.predictive:
            if p_fall_b > 0.5 * cfg.p_alert_b or tiltf.tilt_est > 0.25:
                speed = min(speed, 0.6)
                env.push_scale = 0.8
            if grasp.holding_est and p_fail_g > 0.15:
                speed = min(speed, 0.5)
            if obs["obj"] is None and pose.uncertainty() > 0.02:
                speed = min(speed, 0.4)
        elif cfg.use_gate and not cfg.predictive:
            if tiltf.tilt_est > 0.22:
                env.push_scale = 0.65
                speed = 0.6
        if maint_left > 0:
            speed = 0.0

        if mode == "re_perceive":
            mode_left -= 1
            env.step(np.zeros(2), 0.0, False)
            last_act = np.zeros(2)
            last_speed = 0.0
            last_close = False
            obs = env.observe()
            if mode_left <= 0:
                if obs["obj"] is not None:
                    pose.reset(obs["obj"], obs["grip"])
                phase = "approach"
                mode = "main"
            continue

        if maint_left > 0:
            kind = maint_kind
            env.step(np.zeros(2), 0.0, kind == "regrasp", maint=kind)
            last_act = np.zeros(2)
            last_speed = 0.0
            last_close = kind == "regrasp"
            maint_left -= 1
            if maint_left <= 0:
                maint_kind = None
            obs = env.observe()
            continue

        act = np.zeros(2)
        close = False
        holding_believed = grasp.holding_est
        obj_anchor = pose.mu

        if phase == "approach":
            if obs["obj"] is None:
                if occl_coast < 6:
                    occl_coast += 1
                    act = last_act
            else:
                occl_coast = 0
                d_obj = float(np.linalg.norm(obs["grip"] - obj_anchor))
                step_cap = min(1.0, 0.8 * d_obj / 0.5) if d_obj > CONTACT_R else 0.0
                if d_obj > CONTACT_R:
                    act = (obj_anchor - obs["grip"]) / max(d_obj, 1e-6) * step_cap
                else:
                    close = True
                    act = (obj_anchor - obs["grip"]) / max(d_obj, 1e-6)
                    phase = "grasp_wait"
                    lift_left = -1
        elif phase == "grasp_wait":
            close = True
            d_obj = float(np.linalg.norm(obs["grip"] - obj_anchor))
            if d_obj > CONTACT_R:
                act = (obj_anchor - obs["grip"]) / max(d_obj, 1e-6)
                speed = min(speed, 0.3)
            elif holding_believed:
                phase = "lift"
                lift_left = LIFT_STEPS
        elif phase == "lift":
            close = True
            lift_left -= 1
            if not holding_believed:
                phase = "approach"
            elif lift_left <= 0:
                phase = "transport"
        elif phase == "transport":
            close = True
            if not holding_believed:
                phase = "approach"
            else:
                d_goal = float(np.linalg.norm(obs["grip"] - obs["goal"]))
                if d_goal < 0.35:
                    phase = "place"
                else:
                    act = (obs["goal"] - obs["grip"]) / max(d_goal, 1e-6)
                    if d_goal < 0.8:
                        speed = min(speed, 0.6)
        elif phase == "place":
            close = False
            if float(obs["grip_meas_open"]) > 0.5:
                d_goal = float(np.linalg.norm(obs["grip"] - obs["goal"]))
                phase = "done" if d_goal < 0.35 else "approach"
        else:
            act = np.zeros(2)

        if mode == "stabilize":
            act = np.zeros(2)
            mode_left -= 1
            if mode_left <= 0:
                mode = "main"

        env.step(act, speed, close)
        last_act = act
        last_speed = speed
        last_close = close
        obs = env.observe()

    result = {
        "success": env.done_ok,
        "score": env.score,
        "steps": env.t,
        "fell": env.fell,
        "regrasp": regrasp_count,
        "prevent_regrasp": prevent_regrasp,
        "recover_regrasp": recover_regrasp,
        "stabilize": stabilize_count,
        "prevent_stabilize": prevent_stabilize,
        "recover_stabilize": recover_stabilize,
        "reperceive": reperceive_count,
        "true_events": env.events,
    }
    if cfg.online_log:
        result["logs"] = logs
    return result


# ================= 5. 评估与指标 =================

def eval_config(kind: str, p: float, n_eps: int = 200) -> Dict[str, float]:
    rows = []
    for ep in range(n_eps):
        env = EnvV2(rng=np.random.default_rng(10_000 + 97 * ep), p_perturb=p)
        env.reset()
        if kind == "B1":
            res = run_reactive(env, ReactiveConfig(use_detector=False, use_gate=False,
                                                   use_getup=False))
        elif kind == "B4":
            res = run_reactive(env, ReactiveConfig(use_detector=True, use_gate=True,
                                                   use_getup=True))
        elif kind == "B5":
            res = run_belief(env, BeliefConfig(predictive=False))
        elif kind == "B6":
            res = run_belief(env, BeliefConfig(predictive=True))
        elif kind == "B6o":
            res = run_belief(env, BeliefConfig(predictive=True, oracle=True))
        else:
            raise ValueError(kind)
        rows.append(res)
    return {
        "sr": float(np.mean([r["success"] for r in rows])),
        "score": float(np.mean([r["score"] for r in rows])),
        "fall": float(np.mean([r["fell"] for r in rows])),
        "steps": float(np.mean([r["steps"] for r in rows])),
        "regrasp": float(np.mean([r["regrasp"] for r in rows])),
        "stabilize": float(np.mean([r["stabilize"] for r in rows])),
        "reperceive": float(np.mean([r["reperceive"] for r in rows])),
        "prevent_regrasp": float(np.mean([r.get("prevent_regrasp", 0) for r in rows])),
        "prevent_stabilize": float(np.mean([r.get("prevent_stabilize", 0) for r in rows])),
        "recover_regrasp": float(np.mean([r.get("recover_regrasp", 0) for r in rows])),
        "recover_stabilize": float(np.mean([r.get("recover_stabilize", 0) for r in rows])),
    }


def evaluation_metrics_estimator(p: float = 0.30, n_eps: int = 80) -> Dict[str, float]:
    obj_err_raw: List[float] = []
    obj_err_filt: List[float] = []
    obj_err_occ: List[float] = []
    cover_obj: List[float] = []
    slip_err: List[float] = []
    tilt_err: List[float] = []
    for ep in range(n_eps):
        env = EnvV2(rng=np.random.default_rng(20_000 + 131 * ep), p_perturb=p)
        env.reset()
        res = run_belief(env, BeliefConfig(predictive=False, online_log=True))
        logs = res["logs"]
        for rec in logs:
            if rec["obs_obj"] is not None:
                raw = float(np.linalg.norm(rec["obs_obj"] - rec["true_obj"]))
                filt = float(np.linalg.norm(rec["est_obj"] - rec["true_obj"]))
                obj_err_raw.append(raw)
                obj_err_filt.append(filt)
            else:
                obj_err_occ.append(float(np.linalg.norm(rec["est_obj"] - rec["true_obj"])))
            if rec["held_true"] and rec["held_est"]:
                slip_err.append(abs(rec["slip_est"] - rec["slip_true"]))
            tilt_err.append(abs(rec["tilt_est"] - rec["tilt_true"]))
        if logs:
            pass
    return {
        "obj_rmse_raw": float(np.sqrt(np.mean(np.square(obj_err_raw)))) if obj_err_raw else 0.0,
        "obj_rmse_filt": float(np.sqrt(np.mean(np.square(obj_err_filt)))) if obj_err_filt else 0.0,
        "obj_rmse_occ": float(np.sqrt(np.mean(np.square(obj_err_occ)))) if obj_err_occ else 0.0,
        "slip_mae": float(np.mean(slip_err)) if slip_err else 0.0,
        "tilt_mae": float(np.mean(tilt_err)) if tilt_err else 0.0,
        "n_vis": len(obj_err_raw),
        "n_occ": len(obj_err_occ),
    }


def prognostic_metrics(p: float = 0.30, n_eps: int = 80,
                       horizon: int = 8, thr: float = 0.5) -> Dict[str, object]:
    """在无预防性维护的 B5 上评估滑移预测：lead time / Brier / 可靠性分箱。"""
    pairs: List[Tuple[float, float]] = []
    lead_times: List[float] = []
    drops = 0
    for ep in range(n_eps):
        env = EnvV2(rng=np.random.default_rng(20_000 + 131 * ep), p_perturb=p)
        env.reset()
        res = run_belief(env, BeliefConfig(predictive=False, online_log=True))
        logs = res["logs"]
        drop_ts = [t for (t, ty, _) in res["true_events"] if ty == "SLIP_DROP"]
        drops += len(drop_ts)
        for rec in logs:
            if not rec["held_true"]:
                continue
            t = int(rec["t"])
            pred = float(rec["p_fail_g"])
            truth = 1.0 if any(t < dt <= t + horizon for dt in drop_ts) else 0.0
            pairs.append((pred, truth))
        for dt in drop_ts:
            pre = [int(rec["t"]) for rec in logs
                   if rec["held_true"] and dt - horizon <= int(rec["t"]) < dt
                   and rec["p_fail_g"] > thr]
            if pre:
                lead_times.append(float(dt - min(pre)))
    arr = np.array(pairs) if pairs else np.zeros((0, 2))
    bins = []
    for lo, hi in [(0.0, 0.05), (0.05, 0.35), (0.35, 0.65), (0.65, 0.95), (0.95, 1.01)]:
        if len(arr):
            mask = (arr[:, 0] >= lo) & (arr[:, 0] < hi)
            if mask.any():
                bins.append((lo, hi, int(mask.sum()),
                             float(arr[mask, 0].mean()), float(arr[mask, 1].mean())))
    return {
        "brier": float(np.mean((arr[:, 0] - arr[:, 1]) ** 2)) if len(arr) else 0.0,
        "lead_median": float(np.median(lead_times)) if lead_times else 0.0,
        "n_drops": drops,
        "n_steps": int(len(arr)),
        "bins": bins,
    }


def main() -> None:
    print("=" * 90)
    print("PARD-Stack v2.0 自检：状态估计 + 预测性维护（v2 环境：观测噪声 + 连续滑移退化）")
    print("=" * 90)
    print("\n[1] 状态估计精度（B5，p=0.30，80 回合；对象位置 RMSE / 滑移与倾斜 MAE）")
    em = evaluation_metrics_estimator()
    print(f"    对象位置 RMSE：原始观测 {em['obj_rmse_raw']:.3f} → 滤波估计 {em['obj_rmse_filt']:.3f}"
          f"（可见步 n={em['n_vis']}；遮挡步 n={em['n_occ']} RMSE {em['obj_rmse_occ']:.3f}）")
    print(f"    夹爪滑移 MAE = {em['slip_mae']:.3f}；倾斜代理 MAE = {em['tilt_mae']:.3f}")
    print("\n[2] 预测性维护的滑移预测质量（B5 无预防性维护，p=0.30，80 回合，horizon=8）")
    pm = prognostic_metrics()
    print(f"    Brier = {pm['brier']:.3f}；中位预警提前量 = {pm['lead_median']:.1f} 步；"
          f"滑移掉落总数 = {int(pm['n_drops'])}；持握步 n={pm['n_steps']}")
    print("    可靠性分箱 (预测区间 → n / 平均预测 / 实际 8 步内掉落率)：")
    for lo, hi, cnt, pred_mean, obs_mean in pm["bins"]:
        print(f"      [{lo:.2f},{hi:.2f}) → n={cnt:4d} / pred={pred_mean:.2f} / obs={obs_mean:.2f}")
    print("\n[3] 扰动率 × 配置（每格 200 回合；成功率 / 平均步骤分 / 跌倒率 / 维护次数[重抓,稳定]）")
    cfgs = [
        ("B1 贪心(无检测/无恢复)", "B1"),
        ("B4 反应式 PARD v1.1", "B4"),
        ("B5 +状态估计(反应式)", "B5"),
        ("B6 +预测性维护(完整)", "B6"),
        ("B6o +真实健康(oracle上界)", "B6o"),
    ]
    print("    " + f"{'配置':<28s}" + "".join(f"| p={p:<4.2f}                                     " for p in (0.0, 0.15, 0.30)))
    for name, kind in cfgs:
        cells = []
        for p in (0.0, 0.15, 0.30):
            m = eval_config(kind, p)
            cells.append(f"{m['sr']:5.0%}/{m['score']:5.1f}/{m['fall']:4.0%}/"
                         f"[{m['regrasp']:.1f},{m['stabilize']:.1f}]")
        print(f"    {name:<28s}" + "".join(f"| {c:<40s}" for c in cells))
    print("    （维护次数为总重抓/总稳定；B6 的预防性/恢复性拆分见 [4]）")
    print("\n[4] B6 预防性维护 vs 反应式恢复（每回合平均次数，p=0.30，200 回合）")
    m6 = eval_config("B6", 0.30)
    print(f"    预防性重抓 = {m6['prevent_regrasp']:.2f}；恢复性重抓 = {m6['recover_regrasp']:.2f}；"
          f"预防性稳定 = {m6['prevent_stabilize']:.2f}；恢复性稳定 = {m6['recover_stabilize']:.2f}")
    print("=" * 90)


if __name__ == "__main__":
    main()
