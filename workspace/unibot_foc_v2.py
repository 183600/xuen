#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""FOC-BLDC / Interlingua Stack v2 (UniBot-V1 合成机制自检)

本轮灵感词：无刷电机 / 多语言支持。
在 PARD-Stack v1.1（扰动事件+恢复子自动机+稳定门控）上叠加：
  (1) 无传感器伺服残差观测器（仿 BLDC back-EMF/扰动观测器）：只用位置可观测量，
      离线辨识伺服增益 + 齿槽周期基线（Fourier 基）；残差 -> 负载/阻塞/冲击事件；
  (2) 电子换相表（用物理事件谓词替代时间/百分位相位边界）：负载步进确认抓取、
      失载确认掉落/松爪、阻塞暂停进度；
  (3) FOC 式三通道解耦：任务通道（EE 运动）/ 稳定通道（pivot 门控）/ 接触通道
      （负载自适应夹持力 + 执行器包络限速）；
  (4) 多语言中间语规范化（reset 时一次解析并缓存 + 置信回退）：任意语言/改写
      -> 规范 (skill, object, target) 槽位，抵抗指令表面形式漂移。
说明：纯合成 2-D 桌面代理，仅验证机制方向，非真机结果。
"""
from __future__ import annotations
import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import numpy as np

PHASE_CREDIT = {"approach": 10, "grasp": 30, "lift": 15, "transport": 20, "place": 25}
CONTACT_R = 0.25
LIFT_STEPS = 5
MAX_STEPS = 240
ALPHA = 0.80
LOAD_ATT = 0.70
V_SAT = 0.50
G_SAG = np.array([0.0, -0.065])
COG_FREQS = (3.0, 4.0, 5.0)
COG_AMP = np.array([[0.030, 0.022, 0.015],
                    [0.024, 0.028, 0.016]])
COG_PHASE = np.array([[0.3, 1.1, 2.0],
                      [0.9, 0.2, 1.7]])
R_ON = 0.040      # 负载 / 阻塞残差阈值
R_HI = 0.11       # 瞬态冲击阈值
R_LOW = 0.025     # 卸载滞回阈值


def cog(x: np.ndarray) -> np.ndarray:
    out = np.zeros(2)
    for j in range(2):
        for i, f in enumerate(COG_FREQS):
            out[j] += COG_AMP[j, i] * math.sin(f * x[j] + COG_PHASE[j, i])
    return out


def servo_free(x: np.ndarray, u: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    dx = ALPHA * (u - x)
    n = float(np.linalg.norm(dx))
    if n > V_SAT:
        dx = dx / n * V_SAT
    return x + dx + cog(x) + rng.normal(0.0, 0.006, size=2)


# ---------------- 指令与多语言解析（机制级：词典规范器 / 表面路由器） ----------------
TRAIN = {
    +1: ["put the cup on the blue tray.", "place the cup on the blue tray."],
    -1: ["put the cup on the red tray.", "place the cup on the red tray."],
}
HELDOUT = {
    +1: ["move the cup to the blue tray.", "put the mug on the blue plate.",
         "把杯子放到蓝色托盘上。", "把杯子放在蓝色的盘子里。",
         "pon la taza en la bandeja azul.", "coloca la taza sobre la bandeja azul.",
         "mets la tasse sur le plateau bleu.", "place la tasse sur le plateau bleu.",
         "stelle die Tasse auf das blaue Tablett.", "setze die Tasse auf das blaue Tablett."],
    -1: ["move the cup to the red tray.", "put the mug on the red plate.",
         "把杯子放到红色托盘上。", "把杯子放在红色的盘子里。",
         "pon la taza en la bandeja roja.", "coloca la taza sobre la bandeja roja.",
         "mets la tasse sur le plateau rouge.", "place la tasse sur le plateau rouge.",
         "stelle die Tasse auf das rote Tablett.", "setze die Tasse auf das rote Tablett."],
}
BLUE_KW = ("blue", "azul", "bleu", "blau", "蓝")
RED_KW = ("red", "rojo", "rouge", "rot", "红")
SURFACE = {s: side for side, arr in TRAIN.items() for s in arr}


def parse_instruction(s: str, mode: str) -> Tuple[int, float]:
    """返回 (target_side ∈ {+1,-1}, confidence)。"""
    low = s.lower()
    if mode == "surface":
        if s in SURFACE:
            return SURFACE[s], 1.0
        return +1, 0.0
    has_blue = any(k in low for k in BLUE_KW)
    has_red = any(k in low for k in RED_KW)
    if has_blue and not has_red:
        return +1, 1.0
    if has_red and not has_blue:
        return -1, 1.0
    return +1, 0.0


def goal_of(side: int) -> np.ndarray:
    return np.array([2.2, 1.7 * side])


# ---------------- 环境（2-D 桌面抓取->搬运->放置 + 伺服/齿槽/负载动力学） ----------------
@dataclass
class Env:
    rng: np.random.Generator
    p_perturb: float = 0.0
    lang_shift: float = 0.0
    max_steps: int = MAX_STEPS
    # state
    x: np.ndarray = field(default_factory=lambda: np.zeros(2))
    obj: np.ndarray = field(default_factory=lambda: np.zeros(2))
    goal: np.ndarray = field(default_factory=lambda: np.zeros(2))
    holding: bool = False
    raised_steps: int = 0
    tilt: float = 0.0
    fell: bool = False
    occl: int = 0
    stall_left: int = 0
    t: int = 0
    score: float = 0.0
    done_ok: bool = False
    push_scale: float = 1.0
    instr: str = ""
    true_side: int = 1
    bias_grip: float = 0.0
    events: List[Tuple[int, str, float]] = field(default_factory=list)
    true_grasp_t: int = -1
    true_release_t: int = -1
    phase_credit: set = field(default_factory=set)

    def reset(self) -> None:
        rng = self.rng
        self.x = np.array([-3.0, -2.5]) + rng.normal(0, 0.15, size=2)
        self.true_side = +1 if rng.random() < 0.5 else -1
        self.goal = goal_of(self.true_side)
        self.obj = rng.uniform([-2.5, -1.2], [-0.2, 1.2])
        self.holding = False
        self.raised_steps = 0
        self.tilt = 0.0
        self.fell = False
        self.occl = 0
        self.stall_left = 0
        self.t = 0
        self.score = 0.0
        self.done_ok = False
        self.push_scale = 1.0
        self.events = []
        self.true_grasp_t = -1
        self.true_release_t = -1
        self.phase_credit = set()
        # 夹爪测量标定偏置：30% 回合落入错配档（对标 found34 审计的标定失效）
        if rng.random() < 0.30:
            self.bias_grip = 0.5 * (1.0 if rng.random() < 0.5 else -1.0)
        else:
            self.bias_grip = float(rng.normal(0.0, 0.04))
        if rng.random() < self.lang_shift:
            self.instr = str(rng.choice(HELDOUT[self.true_side]))
        else:
            self.instr = str(rng.choice(TRAIN[self.true_side]))

    def observe(self) -> Dict[str, object]:
        vis = self.occl <= 0
        true_open = 1.0 if not self.holding else 0.15
        ee_obs = self.x + self.rng.normal(0.0, 0.005, size=2)
        obj_obs = None if not vis else (self.obj + self.rng.normal(0.0, 0.008, size=2))
        return {
            "obj": obj_obs,
            "ee": ee_obs,
            "grip_open": float(true_open + self.bias_grip + self.rng.normal(0.0, 0.015)),
            "tilt_obs": float(min(1.05, self.tilt + self.rng.normal(0.0, 0.05))),
            "fell": self.fell,
            "occl": self.occl > 0,
            "language": self.instr,
        }

    def step(self, act: np.ndarray, speed: float, close: bool,
             grip_force: float = 0.5, getup: bool = False) -> None:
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
        # 目标位置命令 -> 一阶伺服 + 饱和 + 齿槽 + 负载重力下垂
        act_c = np.clip(act, -1.0, 1.0)
        u = self.x + act_c * 0.5 * speed
        stalled_now = self.stall_left > 0
        if stalled_now:
            self.stall_left -= 1
            dx = np.zeros(2)
            # 顶住障碍时继续加力 -> 手中物体打滑脱落的真实风险
            if self.holding and float(np.linalg.norm(act_c)) > 0.2 and self.rng.random() < 0.18:
                self.holding = False
                self.obj = self.x + self.rng.normal(0.0, 0.10, size=2)
                self.events.append((self.t, "OBJ_KNOCK", 1.0))
        else:
            alpha_eff = ALPHA / (1.0 + LOAD_ATT * (1.0 if self.holding else 0.0))
            dx = alpha_eff * (u - self.x)
            n = float(np.linalg.norm(dx))
            if n > V_SAT:
                dx = dx / n * V_SAT
            dx = dx + cog(self.x)
            if self.holding:
                dx = dx + G_SAG
            dx = dx + self.rng.normal(0.0, 0.006, size=2)
        self.x = self.x + dx

        if self.holding:
            self.obj = self.x.copy()

        # ---- 抓取 / 放置逻辑（env 真值） ----
        if not self.holding:
            d = float(np.linalg.norm(self.x - self.obj))
            if close and d < CONTACT_R:
                p_succ = float(np.clip(0.95 - 0.40 * speed - 0.30 * self.tilt, 0.15, 0.95))
                if self.rng.random() < p_succ:
                    self.holding = True
                    self.raised_steps = 0
                    if self.true_grasp_t < 0:
                        self.true_grasp_t = self.t
                    self.events.append((self.t, "GRASP_OK", self.x.copy().tolist()))
                else:
                    self.obj = self.obj + self.rng.normal(0.0, 0.08, size=2)
                    self.events.append((self.t, "GRASP_FAIL", speed))
            # 物体若未被夹住且被碰撞后位于夹爪附近 + close 也可被再次抓住
        else:
            if not stalled_now:
                self.raised_steps += 1
            if (not close) and self.raised_steps >= LIFT_STEPS:
                if float(np.linalg.norm(self.x - self.goal)) < 0.40:
                    self.done_ok = True
                self.holding = False
                if self.true_release_t < 0:
                    self.true_release_t = self.t
                self.events.append((self.t, "RELEASE", float(np.linalg.norm(self.x - self.goal))))
        self.t += 1

        # ---- 扰动过程（干扰物 / 人为推撞 / 遮挡 / 外部阻塞） ----
        if self.rng.random() < self.p_perturb:
            u_p = self.rng.random()
            if u_p < 0.35:  # 干扰物：撞移目标或撞脱手中物
                if self.holding:
                    p_drop = float(np.clip(0.55 + 0.35 * speed - 0.40 * grip_force, 0.05, 0.95))
                    if self.rng.random() < p_drop:
                        self.holding = False
                        self.obj = self.x + self.rng.normal(0.0, 0.18, size=2)
                        self.events.append((self.t, "OBJ_KNOCK", 1.0))
                else:
                    delta = self.rng.normal(0.0, 0.45, size=2)
                    self.obj = self.obj + delta
                    self.events.append((self.t, "OBJ_MOVED", float(np.linalg.norm(delta))))
            elif u_p < 0.60:  # 人为推撞 -> 倾斜/跌倒
                inc = self.rng.uniform(0.20, 0.45) * self.push_scale
                self.tilt += inc
                self.events.append((self.t, "PUSH", inc))
                if self.tilt >= 1.0:
                    self.fell = True
                    if self.holding:
                        self.holding = False
                        self.obj = self.x + self.rng.normal(0.0, 0.18, size=2)
                    self.events.append((self.t, "FALL", self.tilt))
            elif u_p < 0.80:  # 视觉遮挡
                if self.occl <= 0:
                    self.events.append((self.t, "OCCL", 8.0))
                self.occl = 8
            else:  # 外部障碍阻塞：4 步内执行器被卡住
                self.stall_left = 4
                self.events.append((self.t, "STALL", 4.0))

        # ---- 倾斜衰减 ----
        self.tilt = max(0.0, self.tilt - (0.06 if speed < 0.5 else 0.02))
        if self.occl > 0:
            self.occl -= 1
        if self.fell:
            self.t += (self.max_steps - self.t)

        # ---- 步骤分 ----
        ref = self.x if self.holding else self.obj
        if float(np.linalg.norm(self.x - ref)) < CONTACT_R:
            self._credit("approach")
        if self.holding:
            self._credit("grasp")
        if self.holding and self.raised_steps >= LIFT_STEPS:
            self._credit("lift")
        if self.holding and float(np.linalg.norm(self.x - self.goal)) < 0.40:
            self._credit("transport")
        if self.done_ok:
            self._credit("place")

    def _credit(self, ph: str) -> None:
        if ph not in self.phase_credit:
            self.phase_credit.add(ph)
            self.score += PHASE_CREDIT[ph]


# ---------------- 伺服残差观测器（无传感器：只用关节/EE 位置观测） ----------------
def _feats(x: np.ndarray, u: np.ndarray, fourier: bool) -> np.ndarray:
    e = u - x
    if not fourier:
        return np.array([1.0, e[0], e[1]])
    f = [1.0, e[0], e[1]]
    for j in range(2):
        for k in range(2, 7):
            f.append(math.sin(k * x[j]))
            f.append(math.cos(k * x[j]))
    return np.array(f)


@dataclass
class ObserverModel:
    W: np.ndarray
    fourier: bool
    sigma: float

    @staticmethod
    def fit(records: List[Tuple[np.ndarray, np.ndarray, np.ndarray]], fourier: bool) -> "ObserverModel":
        X = np.array([_feats(x, u, fourier) for (x, u, _) in records])
        Y = np.array([xn - x for (x, _, xn) in records])
        W, *_ = np.linalg.lstsq(X, Y, rcond=None)
        pred = X @ W
        res = np.linalg.norm(Y - pred, axis=1)
        return ObserverModel(W=W, fourier=fourier, sigma=float(np.std(res)))

    def predict(self, x: np.ndarray, u: np.ndarray) -> np.ndarray:
        return self.W.T @ _feats(x, u, self.fourier)


def collect_calibration(rng: np.random.Generator, n: int = 900) -> List[Tuple[np.ndarray, np.ndarray, np.ndarray]]:
    rec = []
    x = np.array([-1.0, 0.5])
    for _ in range(n):
        e = rng.normal(0.0, 0.35, size=2)
        ne = float(np.linalg.norm(e))
        if ne > 0.5:
            e = e / ne * 0.5
        u = x + e
        x_next = servo_free(x, u, rng)
        x_prev_obs = x + rng.normal(0.0, 0.005, size=2)
        x_next_obs = x_next + rng.normal(0.0, 0.005, size=2)
        rec.append((x_prev_obs, u, x_next_obs))
        x = x_next
        if abs(x[0]) > 3.2 or abs(x[1]) > 3.2:
            x = rng.uniform(-2.0, 2.0, size=2)
    return rec


class ResidualObserver:
    """一步预测残差 -> 负载 / 阻塞 / 释放事件（无需力矩/电流传感器）。"""

    def __init__(self, model: ObserverModel):
        self.model = model
        self.reset()

    def reset(self) -> None:
        self.prev_x: Optional[np.ndarray] = None
        self.stall_run = 0
        self.load_run = 0
        self.unload_run = 0
        self.load_present = False
        self.stall_now = False
        self.rn = 0.0
        self.events: List[str] = []

    def update(self, x_obs: np.ndarray, u_prev: Optional[np.ndarray]) -> Dict[str, object]:
        self.events = []
        if self.prev_x is None or u_prev is None:
            self.prev_x = x_obs.copy()
            return {"load": self.load_present, "stall": False, "events": [], "rn": 0.0}
        pred = self.model.predict(self.prev_x, u_prev)
        d = x_obs - self.prev_x
        r = d - pred
        rn = float(np.linalg.norm(r))
        pred_n = float(np.linalg.norm(pred))
        d_n = float(np.linalg.norm(d))
        # (a) 阻塞：有运动指令且预测位移显著，但实际几乎没动，残差大
        if pred_n > 0.10 and d_n < 0.03 and rn > R_ON:
            self.stall_run += 1
        else:
            self.stall_run = 0
        self.stall_now = self.stall_run >= 2
        if self.stall_now and "STALL" not in self.events:
            self.events.append("STALL")
        # (b) 负载：持续残差 > 阈值（冻结阻塞期间的负载状态）
        if self.stall_now:
            pass
        elif rn > R_ON:
            self.load_run += 1
            self.unload_run = 0
        else:
            self.load_run = 0
            if rn < R_LOW:
                self.unload_run += 1
            else:
                self.unload_run = 0
        if (not self.load_present) and self.load_run >= 2:
            self.load_present = True
            self.events.append("LOAD")
        if self.load_present and self.unload_run >= 2:
            self.load_present = False
            self.events.append("LOAD_LOST")
        self.prev_x = x_obs.copy()
        self.rn = rn
        return {"load": self.load_present, "stall": self.stall_now,
                "events": list(self.events), "rn": rn}


# ---------------- 视觉/倾斜/夹爪事件检测器（第 1 轮 PARD 基线） ----------------
@dataclass
class VisionDetector:
    jump_thresh: float = 0.6
    tilt_on: float = 0.40
    tilt_off: float = 0.25
    anchor: Optional[np.ndarray] = None
    pending: int = 0
    tilt_ema: float = 0.0
    push_latch: bool = False
    closed_run: int = 0
    prev_occl: bool = False
    events: List[Tuple[int, str, float]] = field(default_factory=list)

    def reset(self, obs: Dict[str, object]) -> None:
        self.anchor = obs["obj"].copy() if obs["obj"] is not None else None
        self.pending = 0
        self.tilt_ema = float(obs["tilt_obs"])
        self.push_latch = False
        self.closed_run = 0
        self.prev_occl = False
        self.events = []

    def update(self, t: int, obs: Dict[str, object], last_act: np.ndarray,
               close_cmd: bool) -> List[str]:
        out: List[str] = []
        if obs["obj"] is not None:
            if self.anchor is None:
                self.anchor = obs["obj"].copy()
            expected = self.anchor + last_act * 0.5
            jump = float(np.linalg.norm(obs["obj"] - expected))
            self.pending = self.pending + 1 if jump > self.jump_thresh else 0
            if self.pending >= 2:
                out.append("OBJ_MOVED")
                self.events.append((t, "OBJ_MOVED", jump))
                self.anchor = obs["obj"].copy()
                self.pending = 0
            else:
                self.anchor = 0.5 * self.anchor + 0.5 * obs["obj"]
        if obs["occl"] and not self.prev_occl:
            out.append("OCCL")
            self.events.append((t, "OCCL", 1.0))
        self.prev_occl = bool(obs["occl"])
        self.tilt_ema = 0.8 * self.tilt_ema + 0.2 * float(obs["tilt_obs"])
        if float(obs["tilt_obs"]) > 0.90 or obs["fell"]:
            if "FALL" not in out:
                out.append("FALL")
                self.events.append((t, "FALL", 1.0))
        elif (not self.push_latch) and self.tilt_ema > self.tilt_on:
            self.push_latch = True
            out.append("PUSH")
            self.events.append((t, "PUSH", self.tilt_ema))
        elif self.push_latch and self.tilt_ema < self.tilt_off:
            self.push_latch = False
        self.closed_run = self.closed_run + 1 if close_cmd else 0
        if self.closed_run >= 3 and float(obs["grip_open"]) > 0.7:
            out.append("DROPPED")
            self.events.append((t, "DROPPED", 1.0))
            self.closed_run = 0
        return out


# ---------------- 控制器（PARD v1.1 + 本轮四机制开关） ----------------
@dataclass
class Config:
    name: str = ""
    residual: bool = False
    commutation: bool = False
    foc: bool = False
    lang_mode: str = "surface"
    fourier: bool = True


def run_episode(env: Env, cfg: Config, model: ObserverModel) -> Dict[str, object]:
    obs = env.observe()
    vdet = VisionDetector()
    vdet.reset(obs)
    robs = ResidualObserver(model)
    parsed_side, conf = parse_instruction(str(obs["language"]), cfg.lang_mode)
    parse_calls = 1
    goal_est = goal_of(parsed_side) if conf >= 0.5 else goal_of(+1)
    goal_est_use = goal_est

    phase = "approach"
    mode = "main"
    mode_left = 0
    blind_left = 5
    lift_left = LIFT_STEPS
    lift_progress = 0
    dwell = 0
    occl_coast = 0
    last_act = np.zeros(2)
    last_u: Optional[np.ndarray] = None
    det_events: List[Tuple[int, str, float]] = []
    det_load_t = -1
    det_loss_t = -1
    backoff_act = np.zeros(2)
    grip_force = 0.5 if not cfg.foc else 0.55
    prev_hold_est = False

    while env.t < env.max_steps and not env.done_ok:
        obs = env.observe()
        if env.fell:
            env.step(np.zeros(2), 0.0, False, getup=True)
            if env.fell:
                break
            # 起身成功：重置检测器与相位（已失物）
            vdet.reset(env.observe())
            robs.reset()
            phase = "approach"
            mode = "main"
            occl_coast = 0
            last_act = np.zeros(2)
            last_u = None
            continue

        # 残差观测器（使用上一步命令与当前观测）
        if cfg.residual:
            rinfo = robs.update(obs["ee"], last_u)
            load_est = bool(rinfo["load"])
            res_events = set(rinfo["events"])
        else:
            rinfo = {"load": False, "stall": False, "events": [], "rn": 0.0}
            load_est = False
            res_events = set()

        norm_events = vdet.update(env.t, obs, last_act,
                                  phase in ("grasp_wait", "lift", "transport", "place"))
        close_cmd_pre = phase in ("grasp_wait", "lift", "transport")
        # 视觉事件记录
        for e in norm_events:
            det_events.append((env.t, e, 1.0))
        if "OCCL" in norm_events:
            det_events.append((env.t, "OCCL", 1.0))
        # 残差事件导出（STALL / 载入丢失->DROPPED）
        for e in res_events:
            if e == "STALL":
                det_events.append((env.t, "STALL", 1.0))
            if e == "LOAD_LOST":
                det_events.append((env.t, "DROPPED", 1.0))
        if cfg.residual and "LOAD" in res_events and det_load_t < 0:
            det_load_t = env.t
        if cfg.residual and "LOAD_LOST" in res_events and det_loss_t < 0:
            det_loss_t = env.t

        if phase == "grasp_wait" or phase == "approach":
            vdet.anchor = obs["obj"].copy() if obs["obj"] is not None else vdet.anchor
        events = set(norm_events) | res_events

        # ---- 恢复子自动机 ----
        if "PUSH" in events and mode == "main":
            mode, mode_left = "stabilize", 5
        if cfg.residual and "STALL" in events and mode == "main":
            mode, mode_left = "backoff", 2
            backoff_act = -last_act * 0.15
        if mode == "main" and phase not in ("approach",) and (
                "OBJ_MOVED" in events or "DROPPED" in events or "LOAD_LOST" in res_events):
            phase = "approach"
            blind_left = 5
            lift_left = LIFT_STEPS
            lift_progress = 0
            dwell = 0
            mode, mode_left = "re_perceive", 2
        elif mode == "main" and "OBJ_MOVED" in events and phase == "approach":
            # 目标被移走：重新锚定
            if obs["obj"] is not None:
                vdet.anchor = obs["obj"].copy()
        if mode == "main" and cfg.residual and phase == "lift":
            if "LOAD_LOST" in res_events:
                phase = "approach"
                blind_left = 5
                lift_left = LIFT_STEPS
                lift_progress = 0

        tilt_now = vdet.tilt_ema
        speed = 1.0
        # ---- 稳定门控（pivot，第 1 轮继承；所有配置共有） ----
        if mode == "stabilize" or tilt_now > 0.22:
            env.push_scale = 0.65
            speed = 0.35 if (mode == "stabilize" or tilt_now > 0.40) else 0.6
        else:
            env.push_scale = 1.0
        if mode == "stabilize":
            speed = min(speed, 0.35)

        # ---- FOC 接触通道：负载自适应夹持力 + 执行器包络限速 ----
        if cfg.foc:
            if load_est or float(rinfo["rn"]) > R_HI:
                grip_force = 0.95
                speed = min(speed, 0.90)
            else:
                grip_force = 0.55
        else:
            grip_force = 0.5

        act = np.zeros(2)
        close = False
        if mode == "re_perceive":
            mode_left -= 1
            if mode_left <= 0:
                if obs["obj"] is not None:
                    vdet.anchor = obs["obj"].copy()
                mode = "main"
            env.step(act, 0.0, False, grip_force=grip_force)
            last_act = np.zeros(2)
            last_u = None
            continue
        if mode == "stabilize":
            mode_left -= 1
            close = phase in ("grasp_wait", "lift", "transport")
            if mode_left <= 0:
                mode = "main"
            env.step(act, speed, close, grip_force=grip_force)
            last_act = np.zeros(2)
            last_u = env.x.copy()
            continue
        if mode == "backoff":
            mode_left -= 1
            close = phase in ("grasp_wait", "lift", "transport")
            act = backoff_act
            if mode_left <= 0:
                mode = "main"
            last_target = env.x + np.clip(act, -1, 1) * 0.5 * speed
            env.step(act, speed, close, grip_force=grip_force)
            last_act = act.copy()
            last_u = last_target
            continue

        # ---- 主链相位机 / 换相表 ----
        dwell += 1
        if phase == "approach":
            if obs["obj"] is None:
                if occl_coast < 6:
                    occl_coast += 1
                    act = last_act
                speed = min(speed, 0.5)
            else:
                occl_coast = 0
                target = vdet.anchor if vdet.anchor is not None else obs["obj"]
                d_obj = float(np.linalg.norm(obs["ee"] - target))
                if d_obj > CONTACT_R:
                    step_cap = min(1.0, 0.8 * d_obj / 0.5)
                    act = (target - obs["ee"]) / max(d_obj, 1e-6) * step_cap
                else:
                    close = True
                    act = (target - obs["ee"]) / max(d_obj, 1e-6)
                    phase = "grasp_wait"
                    blind_left = 5
                    dwell = 0
                    speed = min(speed, 0.55)
        elif phase == "grasp_wait":
            close = True
            speed = min(speed, 0.55)
            target = vdet.anchor if vdet.anchor is not None else obs["ee"]
            d_obj = float(np.linalg.norm(obs["ee"] - target))
            if d_obj > CONTACT_R and obs["obj"] is not None:
                act = (target - obs["ee"]) / max(d_obj, 1e-6)
                speed = min(speed, 0.3)
            if cfg.commutation and cfg.residual:
                # 物理谓词：负载步进确认抓取（换相表）
                if load_est:
                    phase = "lift"
                    lift_progress = 0
                    dwell = 0
                elif dwell > 8:
                    phase = "approach"
                    dwell = 0
            else:
                grip_belief = (float(obs["grip_open"]) < 0.5) or (cfg.residual and load_est)
                blind_left -= 1
                if grip_belief:
                    phase = "lift"
                    lift_left = LIFT_STEPS
                    lift_progress = 0
                    dwell = 0
                elif blind_left <= 0:
                    phase = "approach"
                    dwell = 0
        elif phase == "lift":
            close = True
            if cfg.commutation and cfg.residual:
                if not load_est:
                    phase = "approach"
                    dwell = 0
                    lift_progress = 0
                else:
                    if not bool(rinfo["stall"]):
                        lift_progress += 1
                    if lift_progress >= LIFT_STEPS:
                        phase = "transport"
                        dwell = 0
            elif cfg.residual:
                # 残差接触验证：有负载则稳步抬升，无负载给短暂宽限后重试
                if load_est:
                    if not bool(rinfo["stall"]):
                        lift_progress += 1
                    if lift_progress >= LIFT_STEPS:
                        phase = "transport"
                        dwell = 0
                else:
                    lift_left -= 1
                    if lift_left <= 0:
                        phase = "approach"
                        dwell = 0
                        lift_progress = 0
            else:
                lift_left -= 1
                grip_belief = float(obs["grip_open"]) < 0.5
                if not grip_belief:
                    phase = "approach"
                    dwell = 0
                elif lift_left <= 0:
                    phase = "transport"
                    dwell = 0
        elif phase == "transport":
            close = True
            if cfg.commutation and cfg.residual and not load_est:
                phase = "approach"
                dwell = 0
            else:
                if (not cfg.commutation) and cfg.residual and not load_est:
                    phase = "approach"
                    dwell = 0
                else:
                    grip_belief = float(obs["grip_open"]) < 0.5
                    if (not cfg.residual) and (not grip_belief):
                        phase = "approach"
                        dwell = 0
                    else:
                        d_goal = float(np.linalg.norm(obs["ee"] - goal_est_use))
                        if d_goal < 0.25:
                            phase = "place"
                            dwell = 0
                        else:
                            act = (goal_est_use - obs["ee"]) / max(d_goal, 1e-6)
                            if d_goal < 0.8:
                                speed = min(speed, 0.8)
        elif phase == "place":
            close = False
            speed = min(speed, 0.5)
            d_goal = float(np.linalg.norm(obs["ee"] - goal_est_use))
            if d_goal > 0.06:
                act = (goal_est_use - obs["ee"]) / max(d_goal, 1e-6)
            if cfg.commutation and cfg.residual:
                if not load_est:
                    phase = "done" if d_goal < 0.40 else "approach"
                    dwell = 0
                elif dwell > 8:
                    phase = "approach"
                    dwell = 0
            else:
                grip_open = float(obs["grip_open"])
                if grip_open > 0.5:
                    phase = "done" if d_goal < 0.40 else "approach"
                    dwell = 0
                elif dwell > 8:
                    # 夹爪读数标定损坏时的兜底：若残余负载已消失则按已松爪处理
                    if cfg.residual and not load_est:
                        phase = "done" if d_goal < 0.40 else "approach"
                    else:
                        phase = "approach"
                    dwell = 0
        else:  # done
            close = False
            act = np.zeros(2)

        # 全局 watchdog：相位停滞过久 -> 重感知
        if phase != "done" and dwell > 55:
            phase = "approach"
            mode, mode_left = "re_perceive", 2
            dwell = 0
            lift_progress = 0

        last_target = env.x + np.clip(act, -1, 1) * 0.5 * speed
        env.step(act, speed, close, grip_force=grip_force)
        last_act = act.copy()
        last_u = last_target

    # 回合在放置成功瞬间结束：补两帧静止观测，让残差观测器确认卸载（待机边界）
    if cfg.residual and env.done_ok and det_loss_t < 0:
        for k in range(3):
            xo = env.observe()["ee"]
            rinfo2 = robs.update(xo, last_u if k == 0 else env.x)
            if "LOAD_LOST" in rinfo2["events"] and det_loss_t < 0:
                det_loss_t = env.t + k
    return {
        "success": env.done_ok,
        "score": env.score,
        "steps": env.t,
        "fell": env.fell,
        "det_events": det_events,
        "true_events": env.events,
        "true_grasp_t": env.true_grasp_t,
        "true_release_t": env.true_release_t,
        "det_load_t": det_load_t,
        "det_loss_t": det_loss_t,
        "parse_calls": parse_calls,
        "parsed_side": parsed_side,
        "true_side": env.true_side,
    }


# ---------------- 评估工具 ----------------
def eval_config(cfg: Config, model: ObserverModel, p: float, lang_shift: float = 0.0,
                n_eps: int = 200, seed: int = 10_000) -> Dict[str, float]:
    rs = []
    for ep in range(n_eps):
        env = Env(rng=np.random.default_rng(seed + 97 * ep),
                  p_perturb=p, lang_shift=lang_shift)
        env.reset()
        rs.append(run_episode(env, cfg, model))
    return {
        "sr": float(np.mean([r["success"] for r in rs])),
        "score": float(np.mean([r["score"] for r in rs])),
        "fall": float(np.mean([r["fell"] for r in rs])),
        "steps": float(np.mean([r["steps"] for r in rs])),
        "parse_ok": float(np.mean([r["parsed_side"] == r["true_side"] for r in rs])),
        "parse_calls": float(np.mean([r["parse_calls"] for r in rs])),
        "rs": rs,
    }


def free_motion_fp(model: ObserverModel, n_steps: int = 6000, seed: int = 777) -> Tuple[float, float]:
    """自由运动、无负载/接触时的残差超阈率与误报 LOAD 次数（每千步）。"""
    rng = np.random.default_rng(seed)
    x = np.array([-1.0, 0.5])
    robs = ResidualObserver(model)
    last_u = None
    exceed = 0
    false_load_transitions = 0
    prev_load = False
    for _ in range(n_steps):
        x_obs = x + rng.normal(0.0, 0.005, size=2)
        rinfo = robs.update(x_obs, last_u)
        if float(rinfo["rn"]) > R_ON:
            exceed += 1
        if bool(rinfo["load"]) and not prev_load:
            false_load_transitions += 1
        prev_load = bool(rinfo["load"])
        e = rng.normal(0.0, 0.35, size=2)
        ne = float(np.linalg.norm(e))
        if ne > 0.5:
            e = e / ne * 0.5
        u = x + e
        last_u = u
        x = servo_free(x, u, rng)
        if abs(x[0]) > 3.2 or abs(x[1]) > 3.2:
            x = rng.uniform(-2.0, 2.0, size=2)
    return exceed / n_steps * 1000.0, false_load_transitions / n_steps * 1000.0


def detection_metrics(cfg: Config, model: ObserverModel, p: float = 0.30,
                      n_eps: int = 100) -> Tuple[float, float]:
    mapping = {
        "OBJ_MOVED": {"OBJ_MOVED"},
        "OBJ_KNOCK": {"OBJ_KNOCK", "OBJ_MOVED", "DROPPED"},
        "PUSH": {"PUSH"},
        "FALL": {"FALL"},
        "OCCL": {"OCCL"},
        "STALL": {"STALL"},
    }

    def burst(events: List[Tuple[int, str, float]]) -> List[Tuple[int, str, float]]:
        out = []
        for (t, ty, v) in events:
            if ty in ("PUSH", "OCCL", "STALL") and out and out[-1][1] == ty and t - out[-1][0] <= 6:
                continue
            out.append((t, ty, v))
        return out

    tp = fp = fn = 0
    for ep in range(n_eps):
        env = Env(rng=np.random.default_rng(20_000 + 97 * ep), p_perturb=p)
        env.reset()
        r = run_episode(env, cfg, model)
        det_ev = [(t, ty, v) for (t, ty, v) in r["det_events"] if ty in
                  {"OBJ_MOVED", "OBJ_KNOCK", "DROPPED", "PUSH", "FALL", "OCCL", "STALL"}]
        # 去除重复 OCCL/STALL/LOAD_LOST 导出
        truth = burst([(t, ty, v) for (t, ty, v) in r["true_events"]
                       if ty in mapping])
        used = [False] * len(det_ev)
        for (t, ty, _) in truth:
            ok = False
            for j, (t2, ty2, _) in enumerate(det_ev):
                if (not used[j]) and ty in mapping.get(ty2, set()) and abs(t2 - t) <= 3:
                    used[j] = True
                    ok = True
                    break
            tp += ok
            fn += (not ok)
        fp += (len(det_ev) - sum(used))
    return tp / max(1, tp + fp), tp / max(1, tp + fn)


def commutation_boundary_error(cfg: Config, model: ObserverModel, p: float = 0.15,
                               n_eps: int = 120) -> Dict[str, float]:
    """对比相位边界标签：轨迹百分位切分 vs 残差事件换相（对齐 found34 审计 #4）。"""
    pct_err = []
    res_err = []
    for ep in range(n_eps):
        env = Env(rng=np.random.default_rng(30_000 + 97 * ep), p_perturb=p, lang_shift=0.0)
        env.reset()
        r = run_episode(env, cfg, model)
        if (not r["success"]) or r["true_grasp_t"] < 0 or r["true_release_t"] < 0:
            continue
        T = max(1, r["steps"])
        g_pct = int(round(T / 3.0))
        r_pct = int(round(2.0 * T / 3.0))
        pct_err.append(abs(g_pct - r["true_grasp_t"]) + abs(r_pct - r["true_release_t"]))
        if r["det_load_t"] >= 0 and r["det_loss_t"] >= 0:
            res_err.append(abs(r["det_load_t"] - r["true_grasp_t"])
                           + abs(r["det_loss_t"] - r["true_release_t"]))
    return {
        "pct_err": float(np.mean(pct_err)) if pct_err else float("nan"),
        "res_err": float(np.mean(res_err)) if res_err else float("nan"),
        "n": len(pct_err),
    }


def main() -> None:
    print("=" * 80)
    print("[0] 离线标定：伺服残差观测器（线性 α 模型 vs +Fourier 齿槽基线）")
    calib = collect_calibration(np.random.default_rng(123))
    m_lin = ObserverModel.fit(calib, fourier=False)
    m_fou = ObserverModel.fit(calib, fourier=True)
    print(f"    标定残差 RMS：线性={m_lin.sigma:.4f}   +Fourier齿槽基线={m_fou.sigma:.4f}")
    fp_lin, fl_lin = free_motion_fp(m_lin)
    fp_fou, fl_fou = free_motion_fp(m_fou)
    print(f"    自由运动误报（每千步）：残差超阈 线性={fp_lin:.1f} / Fourier={fp_fou:.1f}；"
          f"误报 LOAD 线性={fl_lin:.1f} / Fourier={fl_fou:.1f}")
    print()

    print("[1] 相位边界标签误差（100% 成功回合；轨迹百分位切分 vs 残差事件换相）")
    # 用 B2 的控件跑相位边界误差
    cfg_b2 = Config("B2", residual=True, commutation=True, foc=False)
    be = commutation_boundary_error(cfg_b2, m_fou, p=0.0)
    print(f"    n={be['n']} 回合：百分位切分边界误差≈{be['pct_err']:.1f} 步；"
          f"残差换相边界误差≈{be['res_err']:.1f} 步")
    print()

    print("[2] 扰动率 × 配置（每格 200 回合；成功率 / 平均步骤分 / 跌倒率）")
    cfgs = [
        Config("B0 PARD-v1.1(视觉检测+夹爪验证)", residual=False, commutation=False, foc=False),
        Config("B1 +伺服残差观测器", residual=True, commutation=False, foc=False),
        Config("B2 +电子换相表", residual=True, commutation=True, foc=False),
        Config("B3 +FOC三通道解耦", residual=True, commutation=True, foc=True),
    ]
    print("    " + f"{'配置':<32s}" + "".join(f"| p={p:<4.2f}         " for p in (0.0, 0.15, 0.30)))
    for cfg in cfgs:
        cells = []
        for p in (0.0, 0.15, 0.30):
            m = eval_config(cfg, m_fou, p)
            cells.append(f"{m['sr']:5.0%}/{m['score']:5.1f}/{m['fall']:4.0%}")
        print(f"    {cfg.name:<32s}" + "".join(f"| {c}     " for c in cells))
    print("    （步骤分满 100；所有配置含第 1 轮稳定门控与起身宏）")
    print()

    print("[3] 扰动检测质量（p=0.20，150 回合，±3 步一对一匹配）")
    for name, cfg in [("B0 视觉+夹爪+倾斜", cfgs[0]), ("B2 +残差事件", cfgs[2])]:
        prec, rec = detection_metrics(cfg, m_fou, p=0.20, n_eps=150)
        print(f"    {name:<20s} P≈{prec:.2f}  R≈{rec:.2f}")
    print()

    print("[4] 多语言指令漂移（p=0.10，200 回合；表面路由器 vs 中间语规范化器）")
    print("    " + f"{'解析器':<16s}" + "".join(f"| shift={q:<4.2f}             " for q in (0.0, 0.5, 1.0)))
    for mode, label in [("surface", "表面精确路由器"), ("canonical", "多语言中间语规范器")]:
        cfg_l = Config(f"B3+{mode}", residual=True, commutation=True, foc=True, lang_mode=mode)
        cells = []
        for q in (0.0, 0.5, 1.0):
            m = eval_config(cfg_l, m_fou, p=0.10, lang_shift=q)
            cells.append(f"{m['sr']:5.0%}/{m['parse_ok']:4.0%}/c={m['parse_calls']:.0f}")
        print(f"    {label:<16s}" + "".join(f"| {c}      " for c in cells))
    print("    （格式：成功率/解析正确率/reset 解析调用次数；语言在回合内静态，解析仅 reset 一次并缓存）")
    print("=" * 80)


if __name__ == "__main__":
    main()
