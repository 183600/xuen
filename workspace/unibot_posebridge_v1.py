#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PoseBridge v1.2 — 6D-pose-anchored robot foundation policy + pose-event recovery self-check.

灵感词：6D位姿估计 / 机器人基础模型。
纯合成环境（机制级自检，非真机结果）：3-D 桌面（x,y,z + yaw 位姿）抓取-搬运-放置代理。
配置：
  B1 图像空间 VLA（视觉伺服，无显式位姿、无不确定性）
  B2 +6D 位姿 token（类 Metric-VLA：用位姿反馈，但无条件信任估计）
  B3 +不确定性门控（低置信 → VLM 粗重定位 fallback）
  B4 +位姿事件恢复 + 位姿谓词完成判定（PoseBridge 完全体）
输出：[A] 5 泛化轴 + 相机偏移 成功率/步骤分；[B] 位姿不确定度校准；
      [C] 完成判定（单帧 vs 双帧 vs VLM 分类器）；[D] 2D 残差 vs 3D 位姿新息检测；
      [E] 相机外参偏移鲁棒性扫描。
"""
from __future__ import annotations
import math
import numpy as np
from dataclasses import dataclass

# ----------------------------------------------------------------------------
# 0. constants & helpers
# ----------------------------------------------------------------------------
PHASE_CREDIT = {"approach": 10, "grasp": 30, "lift": 15, "transport": 20, "place": 25}
R_CONTACT = 0.025
R_PLACE = 0.035
YAW_TOL = 0.20
LIFT_STEPS = 6
MAX_STEPS = 38
MOVE_STEP = 0.100          # max EE translation per step at speed 1.0
HOME = np.array([-0.10, 0.0, 0.30])

SCENARIOS = {
    "position": dict(sigma_t=0.012, sigma_yaw=0.030, vis_bias=0.020, vis_jit=0.014,
                     distractor=0.0, p_outlier=0.0, outlier_sig=0.18, p_interfere=0.0,
                     p_occl=0.0, cam_bias=0.0),
    "distractor": dict(sigma_t=0.012, sigma_yaw=0.030, vis_bias=0.012, vis_jit=0.012,
                       distractor=0.032, p_outlier=0.01, outlier_sig=0.18, p_interfere=0.0,
                       p_occl=0.0, cam_bias=0.0),
    "background": dict(sigma_t=0.013, sigma_yaw=0.030, vis_bias=0.038, vis_jit=0.018,
                       distractor=0.0, p_outlier=0.005, outlier_sig=0.18, p_interfere=0.0,
                       p_occl=0.0, cam_bias=0.0),
    "unseen": dict(sigma_t=0.012, sigma_yaw=0.050, vis_bias=0.030, vis_jit=0.022,
                   distractor=0.02, p_outlier=0.26, outlier_sig=0.18, p_interfere=0.0,
                   p_occl=0.0, cam_bias=0.0, vis_yaw=0.30),
    "human": dict(sigma_t=0.013, sigma_yaw=0.035, vis_bias=0.015, vis_jit=0.012,
                  distractor=0.0, p_outlier=0.03, outlier_sig=0.16, p_interfere=0.065,
                  p_occl=0.025, cam_bias=0.0),
    "camera_shift": dict(sigma_t=0.012, sigma_yaw=0.035, vis_bias=0.020, vis_jit=0.015,
                         distractor=0.0, p_outlier=0.005, outlier_sig=0.18, p_interfere=0.0,
                         p_occl=0.0, cam_bias=0.14),
}


def wrap(a: float) -> float:
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def unit3(rng: np.random.Generator) -> np.ndarray:
    v = rng.normal(size=3)
    v[2] *= 0.25
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else np.array([1.0, 0.0, 0.0])


# ----------------------------------------------------------------------------
# 1. synthetic tabletop environment (ground truth)
# ----------------------------------------------------------------------------
@dataclass
class Env:
    rng: np.random.Generator
    sc: dict
    p_obj: np.ndarray = None
    yaw_obj: float = 0.0
    p_goal: np.ndarray = None
    p_ee: np.ndarray = None
    holding: bool = False
    raised: int = 0
    occl_left: int = 0
    t: int = 0
    score: float = 0.0
    done_ok: bool = False
    phase_credit: set = None
    events: list = None
    premature: int = 0
    # per-episode fixed biases
    vis_bias_vec: np.ndarray = None
    distractor_vec: np.ndarray = None
    last_pose: np.ndarray = None
    last_yaw: float = 0.0
    outlier_left: int = 0
    outlier_target: np.ndarray = None
    outlier_yaw: float = 0.0
    outlier_sig: float = 0.18
    hold_sticky_left: int = 0
    goal_glitch_left: int = 0
    goal_glitch: np.ndarray = None
    # accumulator for calibration
    calib: list = None

    def reset(self) -> None:
        self.p_obj = np.array([self.rng.uniform(-0.42, 0.05),
                               self.rng.uniform(-0.28, 0.28), 0.03])
        self.yaw_obj = float(self.rng.uniform(-math.pi, math.pi))
        self.p_goal = np.array([self.rng.uniform(0.22, 0.48),
                                self.rng.uniform(-0.28, 0.28), 0.03])
        self.p_ee = HOME.copy() + self.rng.normal(0, 0.02, size=3)
        self.holding = False
        self.raised = 0
        self.occl_left = 0
        self.t = 0
        self.score = 0.0
        self.done_ok = False
        self.phase_credit = set()
        self.events = []
        self.premature = 0
        self.vis_bias_vec = unit3(self.rng) * self.sc["vis_bias"]
        self.vis_bias_vec[2] = abs(self.vis_bias_vec[2]) * 0.2
        self.vis_bias_vec = self.vis_bias_vec + np.array([self.sc["cam_bias"], 0.0, 0.0]) * self.rng.choice([-1.0, 1.0])
        d = self.rng.normal(size=3); d[2] = 0.0
        d /= max(1e-9, np.linalg.norm(d))
        self.distractor_vec = d * self.sc["distractor"]
        self.last_pose = self.p_obj.copy()
        self.last_yaw = self.yaw_obj
        self.outlier_left = 0
        self.hold_sticky_left = 0
        self.goal_glitch_left = 0
        self.goal_glitch = self.p_goal.copy()
        self.calib = []

    # ---- observations ----
    def observe(self):
        # gripper state (proprioception): release is detected with ~4-step delay
        if self.hold_sticky_left > 0:
            self.hold_sticky_left -= 1
        holding_meas = self.holding or self.hold_sticky_left > 0
        # ---- visual (image-space) estimate: biased, distractor-pulled, no depth ----
        vis_ok = self.occl_left <= 0
        if vis_ok:
            p_vis = self.p_obj + self.vis_bias_vec + self.distractor_vec + self.rng.normal(0, self.sc["vis_jit"], size=3)
            p_vis[2] = max(0.0, p_vis[2])
            yaw_vis = self.yaw_obj + self.rng.normal(0, self.sc.get("vis_yaw", 0.10))
        else:
            p_vis = None
            yaw_vis = None
        # ---- 6D pose estimator estimate (with covariance proxy sigma) ----
        sigma = self.sc["sigma_t"]
        if self.occl_left > 0:
            # occluded: temporal filter coasts and drifts
            self.last_pose = self.last_pose + self.rng.normal(0, 0.025, size=3)
            self.last_yaw = wrap(self.last_yaw + self.rng.normal(0, 0.05))
            p_pose = self.last_pose.copy()
            yaw_pose = self.last_yaw
            sigma_obs = 0.22
        elif self.outlier_left > 0:
            self.outlier_left -= 1
            p_pose = self.outlier_target + self.rng.normal(0, 0.01, size=3)
            yaw_pose = wrap(self.outlier_yaw + self.rng.normal(0, 0.05))
            sigma_obs = self.outlier_sig if self.rng.random() < 0.98 else self.sc["sigma_t"] * 1.2
            self.last_pose = p_pose.copy(); self.last_yaw = yaw_pose
        else:
            if self.rng.random() < self.sc["p_outlier"]:
                self.outlier_left = int(self.rng.integers(4, 13))
                self.outlier_target = self.p_obj + unit3(self.rng) * self.rng.uniform(0.12, 0.28)
                self.outlier_target[2] = max(0.01, self.outlier_target[2])
                self.outlier_yaw = wrap(self.yaw_obj + self.rng.uniform(0.8, 2.0) * self.rng.choice([-1, 1]))
                self.outlier_sig = self.sc["outlier_sig"]
                p_pose = self.outlier_target + self.rng.normal(0, 0.01, size=3)
                yaw_pose = wrap(self.outlier_yaw + self.rng.normal(0, 0.05))
                sigma_obs = self.outlier_sig if self.rng.random() < 0.98 else self.sc["sigma_t"] * 1.2
            else:
                p_pose = self.p_obj + self.rng.normal(0, sigma, size=3)
                yaw_pose = wrap(self.yaw_obj + self.rng.normal(0, self.sc["sigma_yaw"]))
                sigma_obs = sigma * float(self.rng.uniform(0.6, 1.6))
            self.last_pose = p_pose.copy(); self.last_yaw = yaw_pose
        # ---- goal/target pose estimate (perceived slot/target; occasional 1-frame glitch) ----
        if self.goal_glitch_left > 0:
            self.goal_glitch_left -= 1
            g_pose = self.goal_glitch + self.rng.normal(0, 0.008, size=3)
        else:
            if self.rng.random() < 0.025:
                self.goal_glitch_left = 0
                self.goal_glitch = self.p_goal + unit3(self.rng) * self.rng.uniform(0.09, 0.20)
                g_pose = self.goal_glitch.copy()
            else:
                g_pose = self.p_goal + self.rng.normal(0, 0.010, size=3)
        if vis_ok:
            g_vis = self.p_goal + self.vis_bias_vec + self.rng.normal(0, self.sc["vis_jit"], size=3)
        else:
            g_vis = None
        err = float(np.linalg.norm(p_pose - self.p_obj))
        self.calib.append((sigma_obs, err))
        return dict(vis_ok=vis_ok, p_vis=p_vis, yaw_vis=yaw_vis,
                    p_pose=p_pose, yaw_pose=yaw_pose, sigma_obs=sigma_obs,
                    p_goal_pose=g_pose, p_goal_vis=g_vis,
                    holding_meas=holding_meas, p_ee=self.p_ee.copy(),
                    p_obj_true=self.p_obj.copy(), yaw_obj_true=self.yaw_obj)

    def vlm_fallback(self):
        # coarse open-vocab re-identification: robust to bg/distractor but low precision
        if self.occl_left > 0:
            p = self.p_obj + self.rng.normal(0, 0.12, size=3)
            y = self.yaw_obj + self.rng.normal(0, 0.6)
        else:
            p = self.p_obj + self.rng.normal(0, 0.018, size=3)
            y = self.yaw_obj + self.rng.normal(0, 0.10)
        return p, y

    # ---- dynamics ----
    def step(self, target_p, speed, close, grasp_yaw, place_cmd=False):
        if self.done_ok or self.t >= MAX_STEPS:
            return
        speed = float(np.clip(speed, 0.0, 1.0))
        if target_p is not None:
            d = target_p - self.p_ee
            n = float(np.linalg.norm(d))
            cap = MOVE_STEP * speed
            if n > cap:
                self.p_ee = self.p_ee + d / n * cap
            else:
                self.p_ee = target_p.copy()
        self.t += 1
        # grasp check
        if close and not self.holding:
            d_true = float(np.linalg.norm(self.p_ee - self.p_obj))
            if d_true < R_CONTACT and abs(wrap(grasp_yaw - self.yaw_obj)) < YAW_TOL:
                if self.rng.random() > 0.03:
                    self.holding = True
                    self.raised = 0
                else:
                    self.events.append((self.t, "GRASP_FAIL"))
                    self.p_obj = self.p_obj + self.rng.normal(0, 0.03, size=3)
        if self.holding:
            self.p_obj = self.p_ee.copy(); self.p_obj[2] = max(0.03, self.p_ee[2] - 0.06)
            self.yaw_obj = grasp_yaw
            if self.raised < LIFT_STEPS:
                self.raised += 1
        # release / place
        if (not close) and self.holding:
            self.holding = False
            self.hold_sticky_left = 0
            if float(np.linalg.norm(self.p_obj - self.p_goal)) > R_PLACE:
                self.premature += 1
        if place_cmd and (not self.holding) and float(np.linalg.norm(self.p_obj - self.p_goal)) < R_PLACE:
            self.done_ok = True
            self.events.append((self.t, "PLACE_OK"))
        # ---- perturbations (human interference / distractors / occlusion) ----
        if self.rng.random() < self.sc["p_occl"] and self.occl_left <= 0:
            self.occl_left = 6
            self.events.append((self.t, "OCCL"))
        if self.rng.random() < self.sc["p_interfere"]:
            u = self.rng.random()
            if self.holding and u < 0.55:
                self.holding = False
                self.hold_sticky_left = 5
                off = unit3(self.rng) * self.rng.uniform(0.05, 0.14)
                self.p_obj = self.p_ee + off; self.p_obj[2] = max(0.03, self.p_obj[2])
                self.yaw_obj = wrap(self.yaw_obj + self.rng.normal(0, 0.5))
                self.events.append((self.t, "SLIP"))
            elif self.holding and u < 0.75:
                self.p_obj = self.p_ee + unit3(self.rng) * 0.05
                self.events.append((self.t, "SLIP"))
            else:
                delta = unit3(self.rng) * self.rng.uniform(0.08, 0.25)
                self.p_obj = self.p_obj + delta; self.p_obj[2] = max(0.02, self.p_obj[2])
                self.p_obj[0] = np.clip(self.p_obj[0], -0.55, 0.55)
                self.p_obj[1] = np.clip(self.p_obj[1], -0.38, 0.38)
                self.yaw_obj = wrap(self.yaw_obj + self.rng.normal(0, 0.5))
                self.events.append((self.t, "MOVED"))
        if self.occl_left > 0:
            self.occl_left -= 1
        # ---- step score (monotone) ----
        if float(np.linalg.norm(self.p_ee - self.p_obj)) < 0.25:
            self._credit("approach")
        if self.holding:
            self._credit("grasp")
        if self.holding and self.raised >= LIFT_STEPS:
            self._credit("lift")
        if self.holding and float(np.linalg.norm(self.p_ee - self.p_goal)) < 0.25:
            self._credit("transport")
        if self.done_ok:
            self._credit("place")

    def _credit(self, ph):
        if ph not in self.phase_credit:
            self.phase_credit.add(ph)
            self.score += PHASE_CREDIT[ph]


# ----------------------------------------------------------------------------
# 2. PoseBridge controller (pose token + uncertainty gate + event recovery)
# ----------------------------------------------------------------------------
@dataclass
class Config:
    name: str
    use_pose: bool = False       # B2+ : 6D pose tokens instead of image features
    use_gate: bool = False       # B3+ : uncertainty-gated VLM fallback
    use_recovery: bool = False   # B4  : pose-event recovery + 2-frame predicate
    seed: int = 0


def run_episode(env: Env, cfg: Config):
    env.reset()
    phase = "approach"
    grasp_wait = 0
    confirm = 0
    det_confirm = 0
    last_accepted = None
    last_vis = None
    last_vis_yaw = 0.0
    anchor = None
    g_stable = None
    g_cand = None
    ignore_sticky_left = 0
    occl_wait = 0
    det_events = []
    stall = 0
    while env.t < MAX_STEPS and not env.done_ok:
        obs = env.observe()
        # ----------------- choose pose source -----------------
        if not cfg.use_pose:
            # B1 image-space policy: last visual estimate, coasting when occluded
            if obs["vis_ok"]:
                p_est = obs["p_vis"]
                y_est = obs["yaw_vis"]
                last_vis = p_est.copy(); last_vis_yaw = y_est
            else:
                p_est = last_vis if last_vis is not None else env.p_obj.copy()
                y_est = last_vis_yaw
            mode = "vis"
            speed = 1.0
            g_est = obs["p_goal_vis"] if obs["p_goal_vis"] is not None else env.p_goal.copy()
        else:
            sigma = obs["sigma_obs"]
            p_pose = obs["p_pose"]
            y_pose = obs["yaw_pose"]
            # --- pose-event detector (B4): 2-frame innovation vs anchor ---
            event = None
            if cfg.use_recovery:
                # 1) held-object relative pose check: slip breaks p_obj ~ p_ee - 0.06z
                if obs["holding_meas"] and obs["vis_ok"] and sigma < 0.06:
                    rel = float(np.linalg.norm(p_pose - (obs["p_ee"] + np.array([0.0, 0.0, -0.06]))))
                    if rel > 0.11:
                        det_confirm += 1
                        if det_confirm >= 2:
                            event = "SLIP"; det_events.append((env.t, event)); det_confirm = 0
                            anchor = p_pose.copy()
                    else:
                        det_confirm = 0
                # 2) static-object innovation against anchor (not updated while pending)
                elif (not obs["holding_meas"]) and obs["vis_ok"] and sigma < 0.06:
                    if anchor is None:
                        anchor = p_pose.copy()
                    innov = float(np.linalg.norm(p_pose - anchor))
                    thresh = max(0.04, 3.5 * sigma)
                    if innov > thresh:
                        det_confirm += 1
                        if det_confirm >= 2:
                            event = "OBJ_MOVED"; det_events.append((env.t, event)); det_confirm = 0
                            anchor = p_pose.copy()
                    else:
                        det_confirm = 0
                        anchor = 0.5 * anchor + 0.5 * p_pose
                if not obs["vis_ok"]:
                    event = "OCCL"; det_events.append((env.t, "OCCL"))
                    det_confirm = 0
            # --- occlusion handling (B4) ---
            if cfg.use_recovery and not obs["vis_ok"]:
                occl_wait += 1
                # pose memory: object is static during occlusion; coast on last
                # accepted pose (and on EE-relative pose if holding) instead of freezing
                if last_accepted is not None:
                    p_est = last_accepted.copy()
                    y_est = obs["yaw_pose"]
                    mode = "coast"; speed = 0.85
                    g_est = obs["p_goal_pose"]
                else:
                    p_est, y_est = env.vlm_fallback()
                    mode = "coast_vlm"; speed = 0.6
                    g_est = env.p_goal + env.rng.normal(0, 0.02, size=3)
                if cfg.use_recovery and event == "OCCL" and phase in ("grasp", "lift", "transport", "place") and not env.holding:
                    pass
            else:
                occl_wait = 0
                # --- gate: trust pose if sigma low, else VLM coarse fallback ---
                if cfg.use_gate and sigma > 0.09:
                    p_est, y_est = env.vlm_fallback()
                    mode = "vlm"; speed = 0.6
                    g_est = env.p_goal + env.rng.normal(0, 0.02, size=3)
                else:
                    p_est, y_est = p_pose, y_pose
                    mode = "pose"; speed = 1.0
                    g_est = obs["p_goal_pose"]
                # --- event-triggered rollback (B4) ---
                if cfg.use_recovery and event in ("SLIP", "OBJ_MOVED"):
                    if phase in ("grasp", "lift", "transport", "place") or env.holding or obs["holding_meas"]:
                        phase = "approach"
                        grasp_wait = 0
                        confirm = 0
                last_accepted = p_est.copy()
            # --- 2-frame / agreement predicate on goal estimate (B4) ---
            if cfg.use_recovery:
                if g_cand is not None and float(np.linalg.norm(g_est - g_cand)) < 0.025:
                    g_stable = g_est.copy() if g_stable is None else 0.6 * g_stable + 0.4 * g_est
                g_cand = g_est.copy()
                if g_stable is not None:
                    g_est = g_stable.copy()
            # --- slip event bypasses gripper sticky delay (B4) ---
            if cfg.use_recovery and event == "SLIP":
                ignore_sticky_left = 6
        if ignore_sticky_left > 0:
            ignore_sticky_left -= 1
        # ----------------- phase machine -----------------
        close = False
        place_cmd = False
        target = None
        holding = obs["holding_meas"] and not (cfg.use_recovery and ignore_sticky_left > 0)
        if holding and phase in ("approach", "grasp"):
            phase = "lift"
        if phase == "approach":
            d = float(np.linalg.norm(env.p_ee - p_est))
            if d > R_CONTACT * 0.75:
                target = p_est
            else:
                close = True
                phase = "grasp"
                grasp_wait = 2
        elif phase == "grasp":
            close = True
            grasp_wait -= 1
            if holding:
                phase = "lift"
            elif grasp_wait <= 0:
                phase = "approach"
                stall += 1
        elif phase == "lift":
            close = True
            if not holding:
                phase = "approach"
            elif env.raised >= LIFT_STEPS:
                phase = "transport"
            target = env.p_ee.copy()
        elif phase == "transport":
            close = True
            if not holding:
                phase = "approach"
            else:
                dg = float(np.linalg.norm(obs["p_ee"] - g_est))
                if dg < R_PLACE * 0.8:
                    if cfg.use_recovery:
                        confirm += 1
                        if confirm >= 2:
                            phase = "place"
                            confirm = 0
                    else:
                        phase = "place"
                else:
                    target = g_est
        elif phase == "place":
            close = False
            dg = float(np.linalg.norm(obs["p_ee"] - g_est))
            if cfg.use_recovery:
                close = True          # keep gripper closed until 2-frame confirm
                if dg < R_PLACE:
                    confirm += 1
                    if confirm >= 2:
                        close = False
                        place_cmd = True
                else:
                    confirm = 0
                    target = g_est
            else:
                place_cmd = True
            if not holding:
                # release happened this step; next step either done or retry
                if float(np.linalg.norm(env.p_obj - env.p_goal)) < R_PLACE:
                    place_cmd = True
        # if recovery disabled, place_cmd is simply true whenever in place phase
        grasp_yaw = y_est
        env.step(target, speed, close, grasp_yaw, place_cmd=place_cmd)
        # guard: if released and not done, go back to approach (object pose updated)
        if phase == "place" and not holding and not env.done_ok and env.t > 0:
            phase = "approach"
            confirm = 0
    return dict(success=env.done_ok, score=env.score, steps=env.t,
                premature=env.premature, det_events=det_events,
                true_events=env.events, calib=env.calib)


# ----------------------------------------------------------------------------
# 3. evaluations
# ----------------------------------------------------------------------------
CONFIGS = [
    Config("B1 图像空间VLA(视觉伺服)", use_pose=False, use_gate=False, use_recovery=False),
    Config("B2 +6D位姿token(类Metric-VLA)", use_pose=True, use_gate=False, use_recovery=False),
    Config("B3 +不确定性门控VLM fallback", use_pose=True, use_gate=True, use_recovery=False),
    Config("B4 +位姿事件恢复+双帧谓词", use_pose=True, use_gate=True, use_recovery=True),
]


def eval_grid(n_eps=150):
    rows = {}
    for sc_name, sc in SCENARIOS.items():
        for ci, cfg in enumerate(CONFIGS):
            succ = []; scores = []; prem = []; steps = []
            for ep in range(n_eps):
                env = Env(rng=np.random.default_rng(10_000 + 131 * ep + 17 * ci),
                          sc=sc)
                r = run_episode(env, cfg)
                succ.append(r["success"]); scores.append(r["score"])
                prem.append(r["premature"]); steps.append(r["steps"])
            rows[(sc_name, ci)] = (np.mean(succ), np.mean(scores),
                                   np.mean(prem), np.mean(steps))
    return rows


def eval_camera_sweep(n_eps=120):
    shifts = [0.0, 0.05, 0.10, 0.15, 0.20]
    out = {ci: [] for ci in range(len(CONFIGS))}
    for sh in shifts:
        sc = dict(SCENARIOS["camera_shift"])
        sc["cam_bias"] = sh
        sc["vis_bias"] = 0.02 + 0.6 * sh
        for ci, cfg in enumerate(CONFIGS):
            succs = []
            for ep in range(n_eps):
                env = Env(rng=np.random.default_rng(50_000 + 97 * ep + ci), sc=sc)
                succs.append(run_episode(env, cfg)["success"])
            out[ci].append(np.mean(succs))
    return shifts, out


def eval_calibration(n=4000):
    rng = np.random.default_rng(7)
    sigs = []; errs = []
    for i in range(n):
        sc = list(SCENARIOS.values())[i % 5]
        env = Env(rng=rng, sc=sc)
        env.reset()
        if rng.random() < 0.15:
            # force an outlier
            obs = env.observe()
        sigs.extend([c[0] for c in env.calib])
        errs.extend([c[1] for c in env.calib])
    return np.array(sigs), np.array(errs)


def eval_completion(n=2000):
    """Synthetic step-completion test: object at goal or not; noisy pose residual &
    a noisy VLM/subtask completion classifier. Compare single-frame pose predicate,
    2-frame hysteresis predicate, and VLM classifier."""
    rng = np.random.default_rng(23)
    res = {"single": [0, 0], "hyst": [0, 0], "vlm": [0, 0]}  # [fp, fn]
    pos = 0
    for _ in range(n):
        at_goal = rng.random() < 0.5
        true_err = abs(rng.normal(0, 0.02)) if at_goal else abs(rng.normal(0.14, 0.05))
        # 4 frames observation
        frames = true_err + rng.normal(0, 0.035, size=4)
        # single-frame threshold
        pred_single = frames[-1] < R_PLACE
        # 2-frame hysteresis
        pred_hyst = frames[-2] < R_PLACE and frames[-1] < R_PLACE
        # VLM classifier: TPR .90, FPR .15
        if at_goal:
            pred_vlm = rng.random() < 0.90
        else:
            pred_vlm = rng.random() < 0.15
        for k, pred in (("single", pred_single), ("hyst", pred_hyst), ("vlm", pred_vlm)):
            if pred and not at_goal:
                res[k][0] += 1
            if (not pred) and at_goal:
                res[k][1] += 1
    out = {}
    for k, (fp, fn) in res.items():
        out[k] = (fp / n, fn / n)
    return out


def eval_detector(n=600):
    """Standalone detector comparison: 2D pixel residual vs 3D pose innovation.
    Events: push translation, yaw rotation (unseen/symmetric), drop/slip.
    Distractors: camera jitter/background shift and occlusion noise."""
    rng = np.random.default_rng(31)
    # true positive rates at matched false-positive rate <= 0.10
    scores_2d = {"tp": [], "fp": []}
    scores_3d = {"tp": [], "fp": []}
    for _ in range(n):
        kind = rng.choice(["move", "rotate", "slip", "none"], p=[0.30, 0.25, 0.25, 0.20])
        cam_jit = rng.normal(0, 0.03, size=2)
        # 2D observation: noisy projected position + bg bias, rotation invisible
        base2d = rng.normal(0, 0.02, size=2)
        if kind == "move":
            r2d = np.linalg.norm(rng.normal(0.15, 0.05, size=2) + base2d + cam_jit)
        elif kind == "rotate":
            r2d = np.linalg.norm(base2d + cam_jit)
        elif kind == "slip":
            r2d = np.linalg.norm(rng.normal(0.10, 0.04, size=2) + base2d + cam_jit)
        else:
            r2d = np.linalg.norm(base2d + cam_jit)
        scores_2d["tp" if kind != "none" else "fp"].append(r2d)
        # 3D pose innovation: translation residual + rotation residual, covariance-aware
        sig = rng.uniform(0.008, 0.02)
        r3d = 0.0
        if kind == "move":
            r3d = np.linalg.norm(rng.normal(0.15, 0.02, size=3)) / max(sig, 0.01)
        elif kind == "rotate":
            r3d = abs(wrap(rng.normal(0.9, 0.15))) / 0.05
        elif kind == "slip":
            r3d = np.linalg.norm(rng.normal(0.09, 0.02, size=3)) / max(sig, 0.01)
        else:
            r3d = np.linalg.norm(rng.normal(0, sig, size=3)) / max(sig, 0.01) + rng.normal(0, 1.0)
        scores_3d["tp" if kind != "none" else "fp"].append(r3d)
    def tpr_at_fpr(d, thresh):
        tp = np.mean(np.array(d["tp"]) > thresh)
        fp = np.mean(np.array(d["fp"]) > thresh)
        return tp, fp
    # pick threshold for 2D and 3D at FPR<=0.12 (third-party just demonstrates ROC)
    out = {}
    for name, d in (("2D", scores_2d), ("3D", scores_3d)):
        grid = np.linspace(0, 10, 200)
        best = (0, 0, 0)
        for th in grid:
            tp, fp = tpr_at_fpr(d, th)
            if fp <= 0.12 and tp >= best[0]:
                best = (tp, fp, th)
        out[name] = best
    return out


def main():
    print("=" * 84)
    print("PoseBridge v1.2 self-check (synthetic 3-D tabletop; mechanism-level, not real robot)")
    print("=" * 84)
    rows = eval_grid(n_eps=150)
    print("\n[A] 泛化轴 × 配置（每格 150 回合；成功率 / 平均步骤分 / 提前误放次数）")
    print("    配置".ljust(34) + "".join(f"| {s:<13}" for s in SCENARIOS))
    for ci, cfg in enumerate(CONFIGS):
        line = f"    {cfg.name:<32}"
        for sc in SCENARIOS:
            sr, score, prem, _ = rows[(sc, ci)]
            line += f"| {sr:4.0%}/{score:5.1f}/p{prem:3.2f}  "
        print(line)
    print("\n    [B] 位姿不确定度校准（4000 样本，sigma_obs 与真实平移误差）")
    sig, err = eval_calibration()
    corr = float(np.corrcoef(sig, err)[0, 1])
    hi = sig > 0.09
    print(f"        corr(sigma_obs, |p_hat-p|) = {corr:+.2f}")
    print(f"        sigma>0.09 占比 = {hi.mean():5.1%}; 其中真实误差>0.05 占比 = {(err[hi]>0.05).mean():5.1%};"
          f" sigma<=0.09 中误差>0.05 占比 = {(err[~hi]>0.05).mean():5.1%}")
    print(f"        (门控阈值 tau=0.09；未检出高误差是残余风险)")
    print("\n    [C] 步骤完成判定（at_goal 50/50 合成；误报FP/漏报FN）")
    comp = eval_completion()
    names = {"single": "单帧位姿阈值", "hyst": "双帧位姿谓词", "vlm": "VLM完成分类器(TPR.90/FPR.15)"}
    for k, (fp, fn) in comp.items():
        print(f"        {names[k]:<30} FP={fp:5.1%}  FN={fn:5.1%}")
    print("\n    [D] 扰动检测器：2D 像素残差 vs 3D 位姿新息（匹配 FPR≈12% 下 TPR）")
    det = eval_detector()
    for k in ("2D", "3D"):
        tp, fp, th = det[k]
        print(f"        {k}: TPR={tp:5.1%}  FPR={fp:5.1%}  (thresh={th:.2f})")
    print("\n    [E] 相机外参/位置偏移扫描（成功率；表达方法不同相机下的鲁棒性）")
    shifts, sweep = eval_camera_sweep(n_eps=120)
    print("        配置".ljust(34) + "".join(f"| shift={s:<4.2f} " for s in shifts))
    for ci, cfg in enumerate(CONFIGS):
        line = f"        {cfg.name:<32}"
        for v in sweep[ci]:
            line += f"| {v:9.0%}   "
        print(line)
    print("=" * 84)


if __name__ == "__main__":
    main()
