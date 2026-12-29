#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""HARMONY-Stack v1.0 — Harmonic-Drive Elastic Proprioception + Interaction-UX Stack.

本轮灵感词：用户体验 / 谐波减速器。
机制链：
  谐波减速器弹性本体感知（指令-测量跟踪残差 → 接触力代理 + 谐波频带滑移检测）
  → 交互意图协议（yield / acknowledge / handover / re-anchor）
  → UX 感知动作块整形（平滑加速度、接触冻结、力上限）+ 校准自检。

说明：纯合成环境（2-D 桌面抓取-搬运-放置代理 + 谐波传动弹性/摩擦偏置模型），
      机制级自检，非真机结果。
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np

PHASE_CREDIT = {"approach": 10, "grasp": 30, "lift": 15, "transport": 20, "place": 25}
CONTACT_R = 0.25
GRASP_R = 0.18
LIFT_STEPS = 6

# ---- 谐波减速器/臂关节的合成参数（模型单位，机制自检用） ----
K_NOM = np.array([4.0, 4.0], dtype=float)        # 名义刚度（辨识/手册值）
K_TRUE = np.array([4.2, 3.4], dtype=float)       # 真实刚度（±20% 失配，诚实压力测试）
BIAS_TRUE = np.array([0.22, -0.16], dtype=float) # 重力/摩擦偏置（force 单位）
POS_NOISE = 0.015                                # 位置测量噪声
F_SAFE = 0.60                                    # 交互安全力上限
F_DROP = 0.90                                    # 超过则可能失手
SPIKE_RATE = 0.05                                # 单帧测量尖峰发生率
SPIKE_MAG = 0.90                                 # 尖峰等效 force
SLIP_GAIN = 1.2                                  # 滑移振动等效力幅值
SLIP_FREQ = 0.32                                 # 滑移振动频率 (cycles/step)
WORK_LIM = 3.4

PHASE_CREDIT_DICT = PHASE_CREDIT


def unit(v: np.ndarray) -> np.ndarray:
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-9 else np.zeros(2)


@dataclass
class Env:
    rng: np.random.Generator
    p_interact: float
    max_steps: int = 140
    obj: Optional[np.ndarray] = None
    goal: Optional[np.ndarray] = None
    grip: Optional[np.ndarray] = None
    cmd: Optional[np.ndarray] = None
    holding: bool = False
    raised_steps: int = 0
    t: int = 0
    score: float = 0.0
    done_ok: bool = False
    phase_credit: set = field(default_factory=set)

    # 交互状态
    active: bool = False
    kind: str = ""
    left: int = 0
    cooldown: int = 0
    x_h: Optional[np.ndarray] = None
    h_dir: Optional[np.ndarray] = None
    h_speed: float = 0.075
    move_obj_start: Optional[np.ndarray] = None
    move_obj_total: float = 0.0
    move_obj_steps: int = 0
    handover_released: bool = False

    # 滑移
    slip: float = 0.0
    slip_left: int = 0

    # 记录
    events: List[Tuple[int, str, float]] = field(default_factory=list)
    peak_force: float = 0.0
    max_slip: float = 0.0
    dropped: bool = False

    def reset(self) -> None:
        self.obj = self.rng.uniform(-2.5, 0.0, size=2)
        self.goal = self.rng.uniform(1.5, 2.8, size=2)
        self.grip = np.array([-3.0, -3.0])
        self.cmd = self.grip.copy()
        self.holding = False
        self.raised_steps = 0
        self.t = 0
        self.score = 0.0
        self.done_ok = False
        self.phase_credit = set()
        self.active = False
        self.kind = ""
        self.left = 0
        self.cooldown = 0
        self.x_h = None
        self.h_dir = None
        self.h_speed = 0.075
        self.move_obj_start = None
        self.move_obj_total = 0.0
        self.move_obj_steps = 0
        self.handover_released = False
        self.slip = 0.0
        self.slip_left = 0
        self.events = []
        self.peak_force = 0.0
        self.max_slip = 0.0
        self.dropped = False

    # ---------------- 观测 ----------------
    def observe(self) -> Dict[str, object]:
        vis = True
        obj_pos = self.grip.copy() if self.holding else self.obj
        spike = np.zeros(2)
        if self.rng.random() < SPIKE_RATE:
            ang = self.rng.uniform(0, 2 * math.pi)
            spike = SPIKE_MAG * np.array([math.cos(ang), math.sin(ang)])
        g_meas = self.grip + self.rng.normal(0, POS_NOISE, 2) + spike / K_TRUE
        if self.holding:
            open_base = 0.15
            if self.active and self.kind == "TAKE" and not self.handover_released:
                progress = 1.0 - max(0, self.left) / 5.0
                open_base = min(0.45, 0.15 + 0.35 * progress)
        else:
            open_base = 1.0
        return {
            "obj": (obj_pos.copy() if (vis and obj_pos is not None) else None),
            "goal": self.goal.copy(),
            "grip_meas": g_meas,
            "gripper_open": float(open_base + self.rng.normal(0, 0.03)),
            "t": self.t,
        }

    # ---------------- 扰动调度 ----------------
    def _start_interaction(self) -> None:
        u = self.rng.random()
        if self.holding:
            if u < 0.35:
                kind = "PUSH"
            elif u < 0.65:
                kind = "TAKE"
            elif u < 0.80:
                kind = "GUIDE"
            else:
                kind = "SLIP"
        else:
            if u < 0.40:
                kind = "PUSH"
            elif u < 0.70:
                kind = "MOVE_OBJ"
            else:
                kind = "GUIDE"
        self.kind = kind
        self.active = True
        self.handover_released = False
        if kind in ("PUSH", "TAKE", "GUIDE"):
            if kind == "GUIDE":
                target = self.goal if self.holding else self.obj
                d = unit(target - self.grip)
                ang = self.rng.normal(0, 0.20)
                c, s = math.cos(ang), math.sin(ang)
                d = np.array([c * d[0] - s * d[1], s * d[0] + c * d[1]])
                self.h_dir = d
                self.h_speed = 0.050
                self.left = int(self.rng.integers(4, 8))
                self.x_h = self.grip.copy()
                mag = 0.45
            elif kind == "PUSH":
                ang = self.rng.uniform(0, 2 * math.pi)
                self.h_dir = np.array([math.cos(ang), math.sin(ang)])
                self.h_speed = float(self.rng.uniform(0.040, 0.055))
                self.left = int(self.rng.integers(4, 8))
                self.x_h = self.grip.copy()
                mag = 0.60
            else:  # TAKE, holding
                ang = self.rng.uniform(0, 2 * math.pi)
                self.h_dir = np.array([math.cos(ang), math.sin(ang)])
                self.h_speed = 0.14
                self.left = 5
                self.x_h = self.grip.copy()
                mag = 0.70
            self.events.append((self.t, kind, mag))
        elif kind == "MOVE_OBJ":
            ang = self.rng.uniform(0, 2 * math.pi)
            self.h_dir = np.array([math.cos(ang), math.sin(ang)])
            self.move_obj_start = self.obj.copy()
            self.move_obj_total = float(self.rng.uniform(0.5, 0.9))
            self.move_obj_steps = 4
            self.left = 4
            self.events.append((self.t, kind, self.move_obj_total))
        else:  # SLIP
            self.slip = 0.15
            self.slip_left = 12
            self.left = 12
            self.events.append((self.t, "SLIP", 0.15))

    # ---------------- 单步物理 ----------------
    def step(self, target: np.ndarray, close: bool, speed: float) -> None:
        if self.done_ok or self.t >= self.max_steps:
            return
        speed = float(np.clip(speed, 0.0, 1.0))
        target = np.clip(target, -WORK_LIM, WORK_LIM)
        self.cmd = target.copy()

        if self.cooldown > 0:
            self.cooldown -= 1

        # 启动新交互
        if (not self.active) and self.cooldown <= 0 and self.rng.random() < self.p_interact:
            self._start_interaction()

        # 推进交互目标
        if self.active:
            if self.kind in ("PUSH", "TAKE", "GUIDE"):
                self.x_h = self.x_h + self.h_dir * self.h_speed
                self.left -= 1
            elif self.kind == "MOVE_OBJ":
                k = self.move_obj_steps - self.left
                self.obj = self.move_obj_start + self.h_dir * self.move_obj_total * (k + 1) / self.move_obj_steps
                self.left -= 1
            elif self.kind == "SLIP":
                self.slip_left -= 1
                self.left -= 1

        # 滑移振荡（stick-slip 高频力）
        osc = np.zeros(2)
        if self.holding and self.slip > 0.0:
            ph = 2 * math.pi * SLIP_FREQ * self.t
            osc = SLIP_GAIN * self.slip * np.array([math.sin(ph), math.cos(ph + 0.7)])

        # 谐波传动准静态弹性：g = (c*K_t + Kh*x_h + osc + bias)/(K_t + Kh)
        F_human = np.zeros(2)
        if self.active and self.kind in ("PUSH", "TAKE", "GUIDE") and self.x_h is not None:
            Kh = 6.0
            g = (self.cmd * K_TRUE + Kh * self.x_h + osc + BIAS_TRUE) / (K_TRUE + Kh)
            F_human = Kh * (self.x_h - g)
        else:
            g = self.cmd + (osc + BIAS_TRUE) / K_TRUE
        self.grip = np.clip(g, -WORK_LIM - 0.3, WORK_LIM + 0.3)
        fmag = float(np.linalg.norm(F_human))
        if self.active and self.kind in ("PUSH", "TAKE", "GUIDE"):
            self.peak_force = max(self.peak_force, fmag)

        # 过高交互力导致失手（仅握持时）
        if self.holding and self.active and self.kind in ("PUSH", "TAKE") and fmag > F_DROP:
            if self.rng.random() < 0.45:
                self.holding = False
                self.obj = self.grip + self.rng.normal(0, 0.25, size=2)
                self.dropped = True
                self.events.append((self.t, "DROP_FORCE", fmag))

        # 释放/交接
        released_now = False
        if self.holding and not close:
            released_now = True
            was_holding = True
        else:
            was_holding = False
        if was_holding:
            self.holding = False
            if self.active and self.kind == "TAKE":
                self.handover_released = True
                # 物体随人手移动（下面按 x_h 更新）
                if self.x_h is not None:
                    self.obj = self.x_h.copy()
            else:
                self.obj = self.grip.copy()
                if self.raised_steps >= LIFT_STEPS and float(np.linalg.norm(self.grip - self.goal)) < 0.35:
                    self.done_ok = True
                else:
                    self.events.append((self.t, "RELEASE_EARLY", 0.0))

        # 抓取尝试
        if (not self.holding) and close and (not self.active or self.kind in ("PUSH", "GUIDE")):
            d = float(np.linalg.norm(self.grip - self.obj))
            if d < CONTACT_R:
                p_succ = float(np.clip(0.95 - 0.40 * speed, 0.15, 0.95))
                if self.rng.random() < p_succ:
                    self.holding = True
                    self.raised_steps = 0
                else:
                    self.obj = self.obj + self.rng.normal(0, 0.08, size=2)
                    self.events.append((self.t, "GRASP_FAIL", speed))

        # 握持跟随
        if self.holding:
            if self.active and self.kind == "TAKE":
                self.obj = self.grip.copy()
            else:
                self.obj = self.grip.copy()
            self.raised_steps += 1

        # 人体交接中物体随人手
        if self.active and self.kind == "TAKE" and self.handover_released and self.x_h is not None:
            self.obj = self.x_h.copy()

        # 滑移动力学：停顿并重新夹紧（close & speed<=0.4）可衰减滑移
        if self.holding and self.slip > 0.0:
            self.max_slip = max(self.max_slip, self.slip)
            if close and speed <= 0.40:
                self.slip = max(0.0, self.slip * 0.40 - 0.05)
                if self.slip < 0.08:
                    self.slip = 0.0
                    if self.active and self.kind == "SLIP":
                        self.events.append((self.t, "SECURED", 0.0))
                        self.active = False
                        self.cooldown = 2
            else:
                self.slip += 0.12
                if self.slip >= 1.05:
                    self.holding = False
                    self.obj = self.grip + self.rng.normal(0, 0.20, size=2)
                    self.dropped = True
                    self.events.append((self.t, "DROPPED_SLIP", self.slip))
                    self.slip = 0.0
                    self.active = False
                    self.cooldown = 2

        # 交互结束
        if self.active and self.left <= 0:
            if self.kind == "TAKE":
                if self.holding:
                    # 人手强行取走
                    self.holding = False
                    self.dropped = True
                    if self.x_h is not None:
                        self.obj = self.x_h.copy()
                    self.events.append((self.t, "TAKE_FORCED", self.peak_force))
                elif self.handover_released and self.x_h is not None:
                    self.obj = self.x_h.copy()
                    self.events.append((self.t, "HANDOVER_OK", 0.0))
            if self.kind == "SLIP":
                self.slip = 0.0
            self.active = False
            self.kind = ""
            self.cooldown = 2

        # 计分（只增不减，步骤分制度）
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

        self.t += 1

    def _credit(self, ph: str) -> None:
        if ph not in self.phase_credit:
            self.phase_credit.add(ph)
            self.score += PHASE_CREDIT_DICT[ph]


# ================= 2. 校准自检 + 谐波弹性观测器 =================

@dataclass
class Calibration:
    bias: np.ndarray = field(default_factory=lambda: np.zeros(2))
    theta_contact: float = 0.35
    theta_slip: float = 0.80
    theta_hand: float = 0.50
    theta_high: float = 0.65


def calibrate(seed: int = 77, n_steps: int = 4000) -> Calibration:
    """离线自由空间校准：估计重力/摩擦偏置 b̂ 与接触/滑移阈值（MAD 稳健分位）。
    对应真实流程：用官方成功演示的自由空间段（无外部接触）估计偏置与噪声尺度。"""
    rng = np.random.default_rng(seed)
    cmd = np.array([-2.0, -1.0])
    raw_list = []
    for _ in range(n_steps):
        ang = rng.uniform(0, 2 * math.pi)
        cmd = np.clip(cmd + 0.10 * np.array([math.cos(ang), math.sin(ang)]), -WORK_LIM, WORK_LIM)
        g = cmd + (np.zeros(2) + BIAS_TRUE) / K_TRUE
        spike = np.zeros(2)
        if rng.random() < SPIKE_RATE:
            a = rng.uniform(0, 2 * math.pi)
            spike = SPIKE_MAG * np.array([math.cos(a), math.sin(a)])
        g_meas = g + rng.normal(0, POS_NOISE, 2) + spike / K_TRUE
        raw_list.append(K_NOM * (g_meas - cmd))
    raw = np.array(raw_list)
    bias = np.median(raw, axis=0)
    rho = raw - bias
    norms = np.linalg.norm(rho, axis=1)
    med = float(np.median(norms))
    mad = float(np.median(np.abs(norms - med))) * 1.4826
    theta_c = med + 5.0 * mad
    hp = rho[2:] - 2 * rho[1:-1] + rho[:-2]
    hp_n = np.linalg.norm(hp, axis=1)
    medhp = float(np.median(hp_n))
    madhp = float(np.median(np.abs(hp_n - medhp))) * 1.4826
    theta_s = medhp + 6.0 * madhp
    return Calibration(bias=bias, theta_contact=float(theta_c),
                       theta_slip=float(theta_s), theta_hand=float(theta_c) + 0.32,
                       theta_high=1.7 * float(theta_c))


@dataclass
class HarmonicObserver:
    cal: Calibration
    use_contact: bool = True
    use_spectrum: bool = True
    use_calib: bool = True
    last_cmd: Optional[np.ndarray] = None
    rho_hist: List[np.ndarray] = field(default_factory=list)
    norm_hist: List[float] = field(default_factory=list)
    hp_hist: List[float] = field(default_factory=list)
    ema: np.ndarray = field(default_factory=lambda: np.zeros(2))
    contact_active: bool = False
    contact_run: int = 0
    contact_dur: int = 0
    slip_latched: bool = False
    events: List[Tuple[int, str, float]] = field(default_factory=list)

    def reset(self, obs: Dict[str, object], t0: int = 0) -> None:
        bias_eff = self.cal.bias if self.use_calib else np.zeros(2)
        self.last_cmd = np.asarray(obs["grip_meas"], dtype=float) - bias_eff / K_NOM
        self.rho_hist = []
        self.norm_hist = []
        self.hp_hist = []
        self.ema = np.zeros(2)
        self.contact_active = False
        self.contact_run = 0
        self.contact_dur = 0
        self.slip_latched = False
        self.events = []

    def update(self, t: int, obs: Dict[str, object], last_cmd: np.ndarray) -> Dict[str, object]:
        self.last_cmd = last_cmd
        raw = K_NOM * (np.asarray(obs["grip_meas"], dtype=float) - last_cmd)
        bias_eff = self.cal.bias if self.use_calib else np.zeros(2)
        rho = raw - bias_eff
        self.ema = 0.5 * self.ema + 0.5 * rho

        contact_event = None
        rho_n = float(np.linalg.norm(rho))
        if self.use_contact:
            above = rho_n > self.cal.theta_contact
            coh = True
            if above and self.contact_run > 0 and self.rho_hist:
                prev = self.rho_hist[-1]
                pn = float(np.linalg.norm(prev))
                if rho_n > 1e-9 and pn > 1e-9:
                    coh = float(np.dot(rho / rho_n, prev / pn)) > 0.20
            if above and coh:
                self.contact_run += 1
            else:
                self.contact_run = 0
            if (not self.contact_active) and self.contact_run >= 2:
                self.contact_active = True
                self.contact_dur = 0
                contact_event = ("CONTACT", float(np.linalg.norm(self.ema)))
                self.events.append((t, "CONTACT", float(np.linalg.norm(self.ema))))
            if self.contact_active:
                self.contact_dur += 1
                if self.contact_run == 0 and float(np.linalg.norm(self.ema)) < 0.55 * self.cal.theta_contact:
                    self.contact_active = False
                    self.events.append((t, "CONTACT_END", 0.0))
        else:
            self.contact_active = False
            self.contact_run = 0

        slip_event = False
        rho_hist = self.rho_hist
        rho_hist.append(rho)
        if len(rho_hist) > 3:
            rho_hist.pop(0)
        self.norm_hist.append(rho_n)
        if len(self.norm_hist) > 8:
            self.norm_hist.pop(0)
        if len(rho_hist) == 3:
            hp = rho_hist[2] - 2 * rho_hist[1] + rho_hist[0]
            self.hp_hist.append(float(np.linalg.norm(hp)))
            if len(self.hp_hist) > 8:
                self.hp_hist.pop(0)
        if self.use_spectrum and len(self.hp_hist) >= 6:
            cnt = sum(1 for h in self.hp_hist[-8:] if h > self.cal.theta_slip)
            raw_cnt = sum(1 for h in self.norm_hist[-8:] if h > self.cal.theta_contact)
            if cnt >= 6 and raw_cnt >= 6 and not self.slip_latched:
                self.slip_latched = True
                slip_event = True
                self.events.append((t, "SLIP_DET", cnt))
            if cnt <= 2:
                self.slip_latched = False

        return {
            "force": self.ema.copy(),
            "contact": self.contact_active,
            "contact_dur": self.contact_dur,
            "slip": slip_event,
            "rho": rho.copy(),
            "rho_norm": rho_n,
        }


# ================= 3. 控制器 / UX 交互协议 =================

@dataclass
class Config:
    name: str = ""
    use_vision_recovery: bool = False   # PARD 视觉事件+相位验证/回滚
    use_contact: bool = False           # 谐波弹性接触感知
    use_spectrum: bool = False          # 谐波频带滑移检测
    use_compliance: bool = False        # yield 柔顺
    use_handover: bool = False          # UX: 人取物时松手交接
    use_ux_pause: bool = False          # UX: 接触时停止主任务动作（不与人对抗）
    use_smooth: bool = False            # UX: 动作块加速度整形
    use_calib: bool = True              # 自由空间偏置/阈值校准
    seed: int = 0


def run_episode(env: Env, cfg: Config, cal: Calibration) -> Dict[str, object]:
    obs = env.observe()
    obs_h = HarmonicObserver(cal, use_contact=cfg.use_contact,
                             use_spectrum=cfg.use_spectrum, use_calib=cfg.use_calib)
    obs_h.reset(obs)
    last_cmd = np.clip(obs_h.last_cmd.copy(), -WORK_LIM, WORK_LIM)

    phase = "approach"
    mode = "main"            # main / re_perceive / re_secure / handover
    mode_left = 0
    lift_left = -1
    blind_left = -1
    wait_cnt = 0
    anchor = obs["obj"].copy() if obs["obj"] is not None else np.zeros(2)
    anchor_pending = 0
    closed_run = 0
    occl_coast = 0
    cmd_traj: List[np.ndarray] = []
    prev_task_delta = np.zeros(2)

    while env.t < env.max_steps and not env.done_ok:
        # ---- 观测器（用上一时刻指令与当前测量估计弹性残差）----
        obs_est = obs_h.update(env.t, obs, last_cmd)
        if obs["obj"] is not None:
            obj_vis = np.asarray(obs["obj"], dtype=float)
        else:
            obj_vis = None

        # ---- 视觉事件（PARD）----
        if cfg.use_vision_recovery:
            if obj_vis is not None:
                jump = float(np.linalg.norm(obj_vis - anchor))
                anchor_pending = anchor_pending + 1 if jump > 0.55 else 0
                if anchor_pending >= 2:
                    obs_h.events.append((env.t, "OBJ_MOVED", jump))
                    anchor_pending = 0
                    if phase in ("grasp_wait", "lift", "transport"):
                        phase = "approach"
                        lift_left = -1
                        blind_left = -1
                anchor = 0.5 * anchor + 0.5 * obj_vis if jump <= 0.55 else obj_vis.copy()
            else:
                anchor_pending = 0
        else:
            if obj_vis is not None and phase == "approach":
                anchor = obj_vis.copy()

        holding_believed = float(obs["gripper_open"]) < 0.5

        # ---- 接触/滑移事件 → 恢复与 UX 协议 ----
        contact = bool(obs_est["contact"])
        force_est = np.asarray(obs_est["force"], dtype=float)
        f_mag = float(np.linalg.norm(force_est))
        rho_vec = np.asarray(obs_est["rho"], dtype=float)
        reflex = (cfg.use_compliance and (not contact)
                  and float(obs_est["rho_norm"]) > cal.theta_high)

        if obs_est["slip"] and holding_believed and cfg.use_spectrum:
            mode = "re_secure"
            mode_left = 4

        if cfg.use_handover and holding_believed:
            if phase in ("lift", "transport"):
                desired_h = unit(np.asarray(obs["goal"]) - np.asarray(obs["grip_meas"]))
            elif phase in ("approach", "grasp_wait") and obj_vis is not None:
                desired_h = unit(anchor - np.asarray(obs["grip_meas"]))
            else:
                desired_h = np.zeros(2)
            helpful_h = (float(np.dot(unit(force_est), desired_h)) > 0.45
                         if (desired_h[0] != 0 or desired_h[1] != 0) else False)
            partial_slip = float(obs["gripper_open"]) > 0.30
            if (partial_slip and (not obs_h.slip_latched) and (not helpful_h)
                    and mode != "handover"):
                mode = "handover"
                mode_left = 2

        # 非接触/非滑移模式下退出临时模式
        if mode == "re_secure":
            mode_left -= 1
            if mode_left <= 0:
                mode = "main"
        if mode == "handover":
            mode_left -= 1
            if mode_left <= 0:
                mode = "main"
                phase = "approach"
        if mode == "re_perceive":
            mode_left -= 1
            if mode_left <= 0 and obj_vis is not None:
                anchor = obj_vis.copy()
                mode = "main"

        # ---- 主链相位机 ----
        act = np.zeros(2)
        close = False
        speed = 1.0

        if mode == "re_secure":
            close = True
            speed = 0.30
            act = np.zeros(2)
        elif mode == "handover":
            close = False
            speed = 0.40
            phase = "approach"
            act = np.zeros(2)
        elif phase == "approach":
            if obj_vis is None:
                if occl_coast < 6:
                    occl_coast += 1
            else:
                occl_coast = 0
                d_obj = float(np.linalg.norm(np.asarray(obs["grip_meas"]) - anchor))
                step_cap = min(1.0, 0.8 * d_obj / 0.5) if d_obj > GRASP_R else 0.0
                if d_obj > GRASP_R:
                    act = (anchor - np.asarray(obs["grip_meas"])) / max(d_obj, 1e-6) * step_cap
                else:
                    close = True
                    act = np.zeros(2)
                    phase = "grasp_wait"
                    wait_cnt = 0
                    blind_left = 5
        elif phase == "grasp_wait":
            close = True
            wait_cnt += 1
            d_obj = float(np.linalg.norm(np.asarray(obs["grip_meas"]) - anchor))
            if d_obj > GRASP_R and (cfg.use_vision_recovery or not holding_believed):
                act = (anchor - np.asarray(obs["grip_meas"])) / max(d_obj, 1e-6) * min(1.0, d_obj / 0.5)
                speed = min(speed, 0.30)
            elif holding_believed:
                phase = "lift"
                lift_left = LIFT_STEPS
            elif not cfg.use_vision_recovery:
                blind_left -= 1
                if blind_left <= 0:
                    phase = "lift"
                    lift_left = LIFT_STEPS
            elif wait_cnt >= 8:
                phase = "approach"
        elif phase == "lift":
            close = True
            if cfg.use_vision_recovery and not holding_believed:
                phase = "approach"
            else:
                lift_left -= 1
                if lift_left <= 0:
                    phase = "transport"
        elif phase == "transport":
            close = True
            if cfg.use_vision_recovery and not holding_believed:
                phase = "approach"
            else:
                d_goal = float(np.linalg.norm(np.asarray(obs["grip_meas"]) - obs["goal"]))
                if d_goal < 0.24:
                    phase = "place"
                else:
                    act = (np.asarray(obs["goal"]) - np.asarray(obs["grip_meas"])) / max(d_goal, 1e-6)
                    if d_goal < 0.8:
                        speed = min(speed, 0.6)
        elif phase == "place":
            close = False
            if float(obs["gripper_open"]) > 0.5:
                d_goal = float(np.linalg.norm(np.asarray(obs["grip_meas"]) - obs["goal"]))
                phase = "done" if d_goal < 0.35 else "approach"
        else:
            act = np.zeros(2)

        # ---- 谐波柔顺 yield + UX 接触策略 ----
        yield_offset = np.zeros(2)
        if reflex and mode != "re_secure":
            # 单帧高残差的“脊髓反射”：先暂停任务并让力，避免第一帧把力放大
            act = np.zeros(2)
            yield_offset = 0.30 * np.clip(rho_vec, -0.7, 0.7)
        elif cfg.use_compliance and contact and mode not in ("re_secure",):
            yield_offset = 0.45 * np.clip(force_est, -0.9, 0.9)
            if cfg.use_ux_pause and mode != "handover":
                # 判断外力是否“有帮助”（指向当前子目标）→ 若是则吸收为引导，否则暂停主任务
                if phase == "approach" and obj_vis is not None:
                    desired = unit(anchor - np.asarray(obs["grip_meas"]))
                elif phase in ("lift", "transport", "place"):
                    desired = unit(np.asarray(obs["goal"]) - np.asarray(obs["grip_meas"]))
                else:
                    desired = np.zeros(2)
                helpful = float(np.dot(unit(force_est), desired)) > 0.30 if desired[0] != 0 or desired[1] != 0 else False
                if not helpful:
                    if obs_est["contact_dur"] <= 1 and holding_believed:
                        act = np.zeros(2)          # 握持时先“确认/让行”1 步，再恢复任务但降压
                    else:
                        speed = min(speed, 0.65)
                else:
                    speed = min(speed, 0.75)

        # ---- 生成目标命令 ----
        task_delta = act * 0.5 * speed
        if cfg.use_smooth:
            # 加速度/抖动整形仅作用于任务运动；yield 响应保留（安全优先）
            dd = task_delta - prev_task_delta
            ddn = float(np.linalg.norm(dd))
            if ddn > 0.22:
                task_delta = prev_task_delta + dd * (0.22 / ddn)
        prev_task_delta = task_delta.copy()
        delta = task_delta + yield_offset
        target = np.clip(last_cmd + delta, -WORK_LIM, WORK_LIM)
        cmd_traj.append(target.copy())

        env.step(target, close, speed)
        last_cmd = target.copy()
        obs = env.observe()

    # 抖动/平滑度
    if len(cmd_traj) >= 3:
        arr = np.array(cmd_traj)
        jerk = float(np.mean(np.linalg.norm(arr[2:] - 2 * arr[1:-1] + arr[:-2], axis=1)))
    else:
        jerk = 0.0

    return {
        "success": env.done_ok,
        "score": env.score,
        "steps": env.t,
        "peak_force": env.peak_force,
        "force_viol": float(env.peak_force > F_SAFE),
        "dropped": float(env.dropped),
        "jerk": jerk,
        "det_events": obs_h.events,
        "true_events": env.events,
    }


# ================= 4. 评测网格 + 检测指标 =================

def eval_config(cfg: Config, p: float, cal: Calibration, n_eps: int = 200) -> Dict[str, float]:
    rs = []
    for ep in range(n_eps):
        env = Env(rng=np.random.default_rng(20_000 + 131 * ep), p_interact=p)
        env.reset()
        rs.append(run_episode(env, cfg, cal))
    jerk = float(np.mean([r["jerk"] for r in rs]))
    return {
        "sr": float(np.mean([r["success"] for r in rs])),
        "score": float(np.mean([r["score"] for r in rs])),
        "steps": float(np.mean([r["steps"] for r in rs])),
        "peakF": float(np.mean([r["peak_force"] for r in rs])),
        "viol": float(np.mean([r["force_viol"] for r in rs])),
        "drop": float(np.mean([r["dropped"] for r in rs])),
        "jerk": jerk,
    }


def detection_metrics(cfg: Config, cal: Calibration, p: float = 0.15, n_eps: int = 60) -> Dict[str, float]:
    tp = fp = fn = 0
    slip_tp = slip_fn = slip_before_drop = 0
    n_slip = 0
    for ep in range(n_eps):
        env = Env(rng=np.random.default_rng(20_000 + 131 * ep), p_interact=p)
        env.reset()
        r = run_episode(env, cfg, cal)
        det = r["det_events"]
        true = r["true_events"]
        used = [False] * len(det)
        # 接触事件真值 = PUSH/GUIDE/TAKE 起点
        for (t, ty, _) in true:
            if ty not in ("PUSH", "GUIDE", "TAKE", "MOVE_OBJ"):
                continue
            ok = False
            for j, (t2, ty2, _) in enumerate(det):
                if (not used[j]) and ty2 == "CONTACT" and abs(t2 - t) <= 3:
                    used[j] = True
                    ok = True
                    break
            tp += ok
            fn += (not ok)
        # 滑移事件真值：检测须发生在滑移起点之后、掉落之前
        drop_ts_all = [tt for (tt, tyy, _) in true if tyy == "DROPPED_SLIP"]
        for (t, ty, _) in true:
            if ty != "SLIP":
                continue
            n_slip += 1
            drop_after = [tt for tt in drop_ts_all if tt >= t]
            t_dead = min(drop_after) if drop_after else t + 12
            det_ts = [t2 for (t2, ty2, _) in det
                      if ty2 == "SLIP_DET" and (t - 1) <= t2 <= t_dead]
            ok = bool(det_ts)
            slip_tp += ok
            slip_fn += (not ok)
            if ok and (not drop_after or min(det_ts) < t_dead):
                slip_before_drop += 1
        for j, (t2, ty2, _) in enumerate(det):
            if ty2 == "CONTACT" and not used[j]:
                fp += 1
    prec = tp / max(1, tp + fp)
    rec = tp / max(1, tp + fn)
    return {
        "P": prec, "R": rec,
        "slip_R": slip_tp / max(1, n_slip),
        "slip_prevent_R": slip_before_drop / max(1, n_slip),
        "n_slip": n_slip,
    }


def false_alarm_check(cal: Calibration, n_eps: int = 200) -> Dict[str, float]:
    """p=0 时无真实交互，统计误触发（校准 vs 未校准/出厂阈值错配）。"""
    cfg_cal = Config(use_contact=True, use_spectrum=True, use_compliance=True,
                     use_handover=True, use_ux_pause=True, use_smooth=True,
                     use_vision_recovery=True, use_calib=True)
    cfg_raw = Config(use_contact=True, use_spectrum=True, use_compliance=True,
                     use_handover=True, use_ux_pause=True, use_smooth=True,
                     use_vision_recovery=True, use_calib=True)
    bad_cal = Calibration(bias=np.zeros(2), theta_contact=0.15, theta_slip=0.40,
                          theta_hand=0.33)
    ev_cal = ev_raw = 0
    for ep in range(n_eps):
        env = Env(rng=np.random.default_rng(30_000 + 17 * ep), p_interact=0.0)
        env.reset()
        r = run_episode(env, cfg_cal, cal)
        ev_cal += sum(1 for (_, ty, _) in r["det_events"] if ty in ("CONTACT", "SLIP_DET"))
        env = Env(rng=np.random.default_rng(30_000 + 17 * ep), p_interact=0.0)
        env.reset()
        r2 = run_episode(env, cfg_raw, bad_cal)
        ev_raw += sum(1 for (_, ty, _) in r2["det_events"] if ty in ("CONTACT", "SLIP_DET"))
    return {"false_alarms_cal": ev_cal / n_eps, "false_alarms_factory": ev_raw / n_eps}


def main() -> None:
    print("=" * 84)
    print("[0] 自由空间校准自检（谐波传动弹性本体感知偏置/阈值辨识）")
    cal = calibrate()
    print(f"    估计偏置 b̂ = {np.round(cal.bias, 3)}（真值 {BIAS_TRUE}，K 失配 ±20% 下仍可辨识）")
    print(f"    接触阈值 θ_c = {cal.theta_contact:.3f}  滑移阈值 θ_s = {cal.theta_slip:.3f}  "
          f"交接阈值 θ_h = {cal.theta_hand:.3f}")
    fa = false_alarm_check(cal)
    print(f"    p=0 误触发/回合：校准后 {fa['false_alarms_cal']:.3f} vs 出厂失配阈值 {fa['false_alarms_factory']:.3f}")
    print()

    print("[1] 交互扰动率 × 配置（每格 200 回合；成功率/步骤分/力越界率/平均峰值力/抖动）")
    cfgs = [
        ("B1 端到端贪心(盲计时,刚性)", Config(name="B1")),
        ("B2 PARD 视觉事件+恢复(刚性)", Config(name="B2", use_vision_recovery=True)),
        ("B3 +谐波弹性感知+柔顺yield", Config(name="B3", use_vision_recovery=True,
                                             use_contact=True, use_spectrum=True,
                                             use_compliance=True, use_calib=True)),
        ("B4 HARMONY(+UX交接/暂停/平滑)", Config(name="B4", use_vision_recovery=True,
                                               use_contact=True, use_spectrum=True,
                                               use_compliance=True, use_handover=True,
                                               use_ux_pause=True, use_smooth=True,
                                               use_calib=True)),
    ]
    ps = (0.0, 0.05, 0.10)
    print("    " + f"{'配置':<30s}" + "".join(f"| p={p:<4.2f}                     " for p in ps))
    for name, cfg in cfgs:
        cells = []
        for p in ps:
            m = eval_config(cfg, p, cal)
            cells.append(f"{m['sr']:5.0%}/{m['score']:5.1f}/{m['viol']:4.0%}/{m['peakF']:.2f}/{m['jerk']:.3f}")
        print(f"    {name:<30s}" + "".join(f"| {c}   " for c in cells))
    print("    （格式：成功率/步骤分/力越界率/平均峰值接触力/平均抖动；满 100 分）")
    print()

    print("[2] 检测器质量（B4，p=0.15，60 回合，±3 步匹配；滑移以 drop 前检出为准）")
    dm = detection_metrics(cfgs[3][1], cal)
    print(f"    CONTACT P ≈ {dm['P']:.2f}  R ≈ {dm['R']:.2f}   "
          f"SLIP R ≈ {dm['slip_R']:.2f}  滑移在掉落前检出率 ≈ {dm['slip_prevent_R']:.2f}  (n_slip={dm['n_slip']})")
    print("=" * 84)


if __name__ == "__main__":
    main()
