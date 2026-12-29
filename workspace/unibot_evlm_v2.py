#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EVLM-Guard v0.1 — 事件触发式 VLM 语义确认 + 人为干扰前兆门控 + 回放注入标定
本轮灵感词：原型验证 / 视觉语言模型 / 面部表情识别。
承袭 PARD-Stack v1.1（相位机+恢复子自动机+稳定门控+起身宏+best-of-N），
本轮新增四机制：
  (1) L1/L2 两级事件检测：L1 几何候选（高召回低精度）→ 昂贵恢复动作先挂起，
      异步"语义确认器"（模拟 VLM：延迟 4 步、真事件确认率 0.88、误报拒绝率 0.85）
      通过后才回滚；便宜且安全的响应（PUSH→stabilize、HUMAN_NEAR→预稳定、
      FALL→getup、OCCL→coast、DROPPED→夹爪硬信号）旁路确认直接执行。
  (2) 人为干扰前兆门控：人手可见（YOLO/MediaPipe 级检测）即预稳定（push_scale=0.65、
      限速），并在人手仍在工作区时推迟回滚重抓（wait_hand）。
  (3) RIR 回放注入标定：无扰动专家轨迹 + 注入扰动（OBJ_SHIFT/OCCL/HAND）→
      在重放流上扫 jump_thresh 选 F1 最优，替代手工阈值（原型验证思想）。
  (4) 表情信息量审计：比较"表情紧张度"与"人手距离"对未来接触事件的 AUC，
      实证检验"面部表情识别"在人为干扰维度的真实信息增量。
环境为纯合成 2-D 桌面（机制级自检，非真机结果）。修复上轮门控 push_scale 粘性瑕疵
（v1.1 中门控一旦激活不再复位，本轮每步显式复位重判）。
"""
from __future__ import annotations
import numpy as np
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

PHASE_CREDIT = {"approach": 10, "grasp": 30, "lift": 15, "transport": 20, "place": 25}
CONTACT_R = 0.25
LIFT_STEPS = 6
HAND_APPROACH = 6          # 人手从出现到接触的接近期（前兆窗口）
SPEED_CHOICES = (1.0, 0.7, 0.45, 0.25)
HAND_TOUCH_KINDS = ("PUSH", "OBJ_KNOCK", "HAND_OBJ_MOVED")
OBJ_MOVE_KINDS = ("OBJ_MOVED", "OBJ_KNOCK", "HAND_OBJ_MOVED")   # 物体位移类真值全集

# ================= 1. 环境承袭 v1.1 + 人手 agent + 表情观测 =================

@dataclass
class Env:
    rng: np.random.Generator
    p_perturb: float
    max_steps: int = 150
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
    hand: Optional[np.ndarray] = None
    hand_target: str = "obj"          # 'obj' / 'robot'
    hand_t: int = 0
    events: List[Tuple[int, str, float]] = field(default_factory=list)
    phase_credit: set = field(default_factory=set)

    def reset(self) -> None:
        self.obj = self.rng.uniform(-2.5, 0.0, size=2)
        self.goal = self.rng.uniform(1.5, 2.8, size=2)
        self.grip = np.array([-3.0, -3.0])
        self.holding = False; self.raised_steps = 0
        self.tilt = 0.0; self.fell = False; self.occl = 0
        self.t = 0; self.score = 0.0; self.done_ok = False
        self.push_scale = 1.0
        self.hand = None; self.hand_target = "obj"; self.hand_t = 0
        self.events = []; self.phase_credit = set()

    def _hand_start(self, tgt_pos: np.ndarray) -> np.ndarray:
        d = tgt_pos - np.array([0.0, 3.5])
        return tgt_pos + d / max(np.linalg.norm(d), 1e-6) * 2.0

    def observe(self) -> Dict[str, object]:
        vis = self.occl <= 0
        obj_pos = self.grip.copy() if self.holding else self.obj
        if self.hand is not None:                       # 表情紧张度：与人手接近进度相关但高噪
            prog = 1.0 - self.hand_t / HAND_APPROACH
            tension = float(np.clip(0.25 + 0.55 * prog + self.rng.normal(0, 0.35), 0, 1))
        else:
            tension = float(np.clip(0.10 + self.rng.normal(0, 0.20), 0, 1))
        return {
            "obj": (obj_pos.copy() if vis else None),
            "goal": self.goal.copy(),
            "grip": self.grip.copy(),
            "grip_meas_open": float(1.0 if not self.holding else 0.15) + self.rng.normal(0, 0.03),
            "tilt_obs": float(min(1.0, self.tilt + self.rng.normal(0, 0.06))),
            "fell": self.fell,
            "occl": self.occl > 0,
            "hand": (self.hand.copy() if self.hand is not None else None),
            "tension": tension,
        }

    def _hand_contact(self, speed: float) -> None:
        if self.hand_target == "obj":
            if self.holding:
                if self.rng.random() < 0.5 + 0.4 * speed:   # 握持越快越易被撞脱
                    self.holding = False
                    self.obj = self.grip + self.rng.normal(0, 0.3, size=2)
                    self.events.append((self.t, "OBJ_KNOCK", 1.0))
            else:
                delta = self.rng.normal(0, 0.8, size=2)
                self.obj = self.obj + delta
                self.events.append((self.t, "HAND_OBJ_MOVED", float(np.linalg.norm(delta))))
        else:
            inc = self.rng.uniform(0.20, 0.45) * self.push_scale
            self.tilt += inc
            self.events.append((self.t, "PUSH", inc))
            if self.tilt >= 1.0:
                self.fell = True
                if self.holding:
                    self.holding = False
                    self.obj = self.grip + self.rng.normal(0, 0.3, size=2)
                self.events.append((self.t, "FALL", self.tilt))
        self.hand = None                              # 接触后撤手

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
        self.grip = np.clip(self.grip + np.clip(act, -1, 1) * 0.5 * speed, -3.2, 3.2)

        if not self.holding:
            d = float(np.linalg.norm(self.grip - self.obj))
            if close and d < CONTACT_R:
                p_succ = float(np.clip(0.95 - 0.40 * speed - 0.30 * self.tilt, 0.15, 0.95))
                # 人手压在物体旁时抓取成功率减半（与手"抢"物体）
                if (self.hand is not None and self.hand_target == "obj"
                        and float(np.linalg.norm(self.hand - self.obj)) < 0.5):
                    p_succ *= 0.5
                if self.rng.random() < p_succ:
                    self.holding = True; self.raised_steps = 0
                else:
                    self.obj = self.obj + self.rng.normal(0, 0.08, size=2)
                    self.events.append((self.t, "GRASP_FAIL", speed))
        else:
            if self.raised_steps < LIFT_STEPS:
                self.raised_steps += 1
            if (not close) and self.raised_steps >= LIFT_STEPS:
                if float(np.linalg.norm(self.grip - self.goal)) < 0.35:
                    self.done_ok = True
                self.holding = False
        self.t += 1

        # ---- 扰动过程：30% 干扰物 / 15% 遮挡 / 55% 人为干扰（显式人手 agent）----
        if self.rng.random() < self.p_perturb:
            u = self.rng.random()
            if u < 0.30:
                if self.holding:
                    if self.rng.random() < 0.5 + 0.4 * speed:
                        self.holding = False
                        self.obj = self.grip + self.rng.normal(0, 0.3, size=2)
                        self.events.append((self.t, "OBJ_KNOCK", 1.0))
                else:
                    delta = self.rng.normal(0, 1.2, size=2)
                    self.obj = self.obj + delta
                    self.events.append((self.t, "OBJ_MOVED", float(np.linalg.norm(delta))))
            elif u < 0.45:
                self.occl = 8
                self.events.append((self.t, "OCCL", 8.0))
            elif self.hand is None:                    # 人手事件（55%）：出现→4 步接近→接触
                tgt = "robot" if self.rng.random() < 0.6 else "obj"
                anchor = self.grip if tgt == "robot" else self.obj
                self.hand = self._hand_start(anchor)
                self.hand_target = tgt; self.hand_t = HAND_APPROACH
                self.events.append((self.t, "HAND_APPEAR", 0.0))

        if self.hand is not None:                      # 人手推进（前兆窗口：位置线性逼近）
            self.hand_t -= 1
            tgt_pos = self.grip if self.hand_target == "robot" else self.obj
            self.hand = tgt_pos + (self.hand - tgt_pos) * (self.hand_t / HAND_APPROACH)
            if self.hand_t <= 0:
                self._hand_contact(speed)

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
        if self.fell:
            self.t = self.max_steps

    def _credit(self, ph: str) -> None:
        if ph not in self.phase_credit:
            self.phase_credit.add(ph)
            self.score += PHASE_CREDIT[ph]

# ================= 2. L1 几何检测器（承袭 v1.1 + 人手通道） =================

@dataclass
class Detector:
    jump_thresh: float = 0.6
    tilt_on: float = 0.40
    tilt_off: float = 0.25
    anchor: Optional[np.ndarray] = None
    last_act: np.ndarray = field(default_factory=lambda: np.zeros(2))
    pending: int = 0
    tilt_ema: float = 0.0
    push_latch: bool = False
    closed_run: int = 0
    hand_latch: bool = False
    events: List[Tuple[int, str, float]] = field(default_factory=list)

    def reset(self, obs: Dict[str, object]) -> None:
        self.anchor = obs["obj"].copy() if obs["obj"] is not None else np.zeros(2)
        self.last_act = np.zeros(2); self.pending = 0
        self.tilt_ema = float(obs["tilt_obs"]); self.push_latch = False
        self.closed_run = 0; self.hand_latch = False; self.events = []

    def update(self, t: int, obs: Dict[str, object], act: np.ndarray,
               close_cmd: bool) -> List[Tuple[str, float]]:
        out: List[Tuple[str, float]] = []
        if obs["obj"] is not None:
            # 单帧触发（保完备性：干扰物"一掌扫飞"是单帧瞬移，两帧确认会结构性漏检，
            # 本轮自检 [4] 实测 R=0.05）；误报交由 L2 语义确认过滤（快/准解耦）。
            expected = self.anchor + self.last_act * 0.5
            jump = float(np.linalg.norm(obs["obj"] - expected))
            if jump > self.jump_thresh:
                out.append(("OBJ_MOVED", jump)); self.events.append((t, "OBJ_MOVED", jump))
                self.anchor = obs["obj"].copy()
            else:
                self.anchor = 0.5 * self.anchor + 0.5 * obs["obj"]
        if obs["occl"]:
            out.append(("OCCL", 1.0)); self.events.append((t, "OCCL", 1.0))
        self.tilt_ema = 0.8 * self.tilt_ema + 0.2 * obs["tilt_obs"]
        if obs["tilt_obs"] > 0.9:
            out.append(("FALL", 1.0)); self.events.append((t, "FALL", 1.0))
        elif (not self.push_latch) and self.tilt_ema > self.tilt_on:
            self.push_latch = True
            out.append(("PUSH", self.tilt_ema)); self.events.append((t, "PUSH", self.tilt_ema))
        elif self.push_latch and self.tilt_ema < self.tilt_off:
            self.push_latch = False
        self.closed_run = self.closed_run + 1 if close_cmd else 0
        if self.closed_run >= 3 and obs["grip_meas_open"] > 0.7:
            out.append(("DROPPED", 1.0)); self.events.append((t, "DROPPED", 1.0))
            self.closed_run = 0
        if obs.get("hand") is not None:                # (e) 人手前兆：可见即候选（硬信号）
            if not self.hand_latch:
                self.hand_latch = True
                out.append(("HUMAN_NEAR", 1.0)); self.events.append((t, "HUMAN_NEAR", 1.0))
        else:
            self.hand_latch = False
        self.last_act = act
        return out

# ================= 3. L2 语义确认器（模拟 VLM：延迟/准确率外生给定） =================

class SemanticConfirmer:
    """只确认『昂贵恢复』（OBJ_MOVED→回滚重抓）；模拟 VLM 单帧/双帧判定：
    真事件确认率 acc_tp，L1 误报拒绝率 acc_fp_reject，固有延迟 delay 步（异步，不阻塞主环）。"""

    def __init__(self, rng: np.random.Generator, delay: int = 4,
                 acc_tp: float = 0.88, acc_fp_reject: float = 0.85) -> None:
        self.rng = rng; self.delay = delay
        self.acc_tp = acc_tp; self.acc_fp_reject = acc_fp_reject
        self.queue: List[Tuple[int, int]] = []

    def submit(self, t: int) -> None:
        self.queue.append((t + self.delay, t))

    def poll(self, t_now: int, env: Env) -> Tuple[bool, int]:
        """返回 (verdict, t_trigger)：事件语义时刻 = 触发时刻，确认只决定是否执行。"""
        if not self.queue:
            return False, t_now
        _, t_trig = self.queue.pop(0)
        is_true = any(t_trig - 2 <= tt <= t_trig + 2 and ty in OBJ_MOVE_KINDS
                      for (tt, ty, _) in env.events)
        if is_true:
            return bool(self.rng.random() < self.acc_tp), t_trig
        return bool(self.rng.random() >= self.acc_fp_reject), t_trig

# ================= 4. 接触质量验证器（承袭 v1.1） =================

class Verifier:
    def __init__(self) -> None:
        self.w = np.zeros(4)

    @staticmethod
    def features(speed: float, tilt: float) -> np.ndarray:
        return np.array([1.0, speed, tilt, speed * tilt])

    def fit(self, X: np.ndarray, y: np.ndarray, iters: int = 500, lr: float = 0.3) -> None:
        for _ in range(iters):
            p = 1.0 / (1.0 + np.exp(-X @ self.w))
            self.w -= lr * (X.T @ (p - y)) / max(1, len(y))

    def p_bad(self, f: np.ndarray) -> float:
        return float(1.0 / (1.0 + np.exp(-self.w @ f)))

def pick_contact_speed(tilt: float, verifier: Optional[Verifier]) -> float:
    if verifier is None or np.allclose(verifier.w, 0.0):
        return 1.0
    best_s, best_v = -1e9, 1.0
    for v in SPEED_CHOICES:
        s = -verifier.p_bad(Verifier.features(v, tilt))
        if s > best_s:
            best_s, best_v = s, v
    return best_v

# ================= 5. 控制器（相位机 + 分层恢复路由 + 前兆门控） =================

@dataclass
class Config:
    use_detector: bool = False
    use_gate: bool = False        # tilt 稳定门控（v1.1）
    use_precursor: bool = False   # 本轮：人手前兆预稳定 + wait_hand
    use_confirm: bool = False     # 本轮：L2 语义确认（昂贵恢复）
    use_getup: bool = False
    use_verify: bool = False
    jump_thresh: float = 0.6      # 手工默认（C2b 起用 RIR 标定值替换）

def run_episode(env: Env, cfg: Config, verifier: Optional[Verifier] = None,
                confirm_rng: Optional[np.random.Generator] = None) -> Dict[str, object]:
    det = Detector(jump_thresh=cfg.jump_thresh)
    obs = env.observe(); det.reset(obs)
    phase = "approach"; mode = "main"; mode_left = 0
    blind_left = -1; lift_left = -1; occl_coast = 0
    last_act = np.zeros(2)
    roll_anchor: List[Tuple[int, Optional[bool]]] = []   # (t, None=L1直滚 / True=确认滚 / False=拒绝)
    roll_hard = 0
    vlm_calls = 0
    conf = SemanticConfirmer(confirm_rng) if cfg.use_confirm else None

    while env.t < env.max_steps and not env.done_ok and not env.fell:
        evs = det.update(env.t, obs, last_act,
                         phase in ("grasp_wait", "lift", "transport")) if cfg.use_detector else []
        types = {e[0] for e in evs}
        if obs["obj"] is not None:
            det.anchor = obs["obj"].copy()
        hand_seen = cfg.use_detector and obs.get("hand") is not None

        # ---- FALL：安全关键，旁路一切确认 ----
        if cfg.use_detector and "FALL" in types:
            if cfg.use_getup:
                env.step(np.zeros(2), 0.0, False, True)
                obs = env.observe()
                if env.fell:
                    break
                mode, mode_left = "stabilize", 6
                continue
            break

        # ---- 事件 → 恢复路由（按恢复动作成本分层）----
        if cfg.use_detector:
            if "PUSH" in types and mode == "main":          # 便宜：直接 stabilize
                mode, mode_left = "stabilize", 6
            if "OBJ_MOVED" in types and mode == "main":     # 昂贵：回滚前先语义确认
                if cfg.use_confirm:
                    conf.submit(env.t); vlm_calls += 1
                    mode, mode_left = "hold", conf.delay
                else:
                    phase = "approach"; blind_left = -1; lift_left = -1
                    roll_anchor.append((env.t, None))
            if "DROPPED" in types and mode == "main":       # 硬信号（夹爪指令∧测量）：直滚
                phase = "approach"; blind_left = -1; lift_left = -1
                mode, mode_left = "re_perceive", 2
                roll_hard += 1

        # ---- hold / wait_hand 推进 ----
        if mode == "hold":
            mode_left -= 1
            if mode_left <= 0:
                verdict, t_trig = conf.poll(env.t, env)
                if verdict and cfg.use_precursor and hand_seen:
                    mode, mode_left = "wait_hand", 10_000   # 人还在工作区：推迟回滚
                elif verdict:
                    phase = "approach"; blind_left = -1; lift_left = -1
                    roll_anchor.append((t_trig, True)); mode = "main"
                else:
                    roll_anchor.append((t_trig, False)); mode = "main"  # 拒绝，不回滚
        elif mode == "wait_hand" and obs.get("hand") is None:
            phase = "approach"; blind_left = -1; lift_left = -1
            roll_anchor.append((env.t, True)); mode = "main"

        tilt_now = det.tilt_ema if cfg.use_detector else float(obs["tilt_obs"])

        # ---- 门控（每步显式复位重判，修复 v1.1 粘性瑕疵）----
        gate_on = cfg.use_gate and (mode == "stabilize" or tilt_now > 0.22)
        pre_on = cfg.use_precursor and hand_seen
        env.push_scale = 0.65 if (gate_on or pre_on) else 1.0
        speed = 1.0
        if mode in ("hold", "wait_hand"):
            speed = 0.35
        elif mode == "stabilize":
            speed = 0.35
        elif gate_on:
            speed = 0.35 if (mode == "stabilize" or tilt_now > 0.4) else 0.6
        if pre_on:
            speed = min(speed, 0.6)

        act = np.zeros(2); close = False
        holding_believed = obs["grip_meas_open"] < 0.5

        if mode == "re_perceive":
            mode_left -= 1
            if mode_left <= 0 and obs["obj"] is not None:
                det.anchor = obs["obj"].copy(); mode = "main"
            env.step(np.zeros(2), 0.0, False)
            last_act = np.zeros(2); obs = env.observe()
            continue

        # ---- 主链相位机（承袭 v1.1）----
        if phase == "approach":
            if obs["obj"] is None:
                if occl_coast < 6:
                    occl_coast += 1
                    act = det.last_act
            else:
                occl_coast = 0
                d_obj = float(np.linalg.norm(obs["grip"] - det.anchor))
                near = d_obj < 0.6
                if cfg.use_verify and near:
                    speed = min(speed, pick_contact_speed(tilt_now, verifier))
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
                if cfg.use_verify:
                    speed = min(speed, pick_contact_speed(tilt_now, verifier))
                if holding_believed:
                    phase = "lift"; lift_left = LIFT_STEPS
            else:
                blind_left -= 1
                if blind_left <= 0:
                    phase = "lift"; lift_left = LIFT_STEPS
        elif phase == "lift":
            close = True
            lift_left -= 1
            if cfg.use_detector and not holding_believed:
                phase = "approach"; roll_hard += 1
            elif lift_left <= 0:
                phase = "transport"
        elif phase == "transport":
            close = True
            if cfg.use_detector and not holding_believed:
                phase = "approach"; roll_hard += 1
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
            if obs["grip_meas_open"] > 0.5:
                d_goal = float(np.linalg.norm(obs["grip"] - obs["goal"]))
                phase = "done" if d_goal < 0.35 else "approach"

        if mode == "stabilize":
            act = np.zeros(2)
            mode_left -= 1
            if mode_left <= 0:
                mode = "main"

        env.step(act, speed, close)
        last_act = act
        obs = env.observe()

    # 确认后事件流：旁路事件 + 确认通过的 OBJ_MOVED（记触发时刻）
    conf_events = [e for e in det.events if e[1] != "OBJ_MOVED"]
    conf_events += [(t, "OBJ_MOVED", 1.0) for (t, v) in roll_anchor if v is True]
    return {
        "success": env.done_ok, "score": env.score, "steps": env.t, "fell": env.fell,
        "det_events": det.events, "conf_events": sorted(conf_events),
        "roll_anchor": roll_anchor, "roll_hard": roll_hard, "vlm_calls": vlm_calls,
    }

# ================= 6. RIR 回放注入标定（原型验证层） =================

def blind_rollout_snapshots(seed: int) -> List[Tuple[Optional[np.ndarray], bool, np.ndarray]]:
    """无扰动环境盲策略（直线接近→闭合→搬运→放置），录制每步 (obj可见位, occl, grip)。"""
    env = Env(rng=np.random.default_rng(5000 + seed), p_perturb=0.0)
    env.reset()
    obs = env.observe()
    snaps: List[Tuple[Optional[np.ndarray], bool, np.ndarray]] = []
    phase = "approach"; lift_left = -1
    while env.t < env.max_steps and not env.done_ok:
        snaps.append((None if obs["obj"] is None else obs["obj"].copy(),
                      bool(obs["occl"]), obs["grip"].copy()))
        act = np.zeros(2); close = False
        tgt = obs["obj"] if obs["obj"] is not None else obs["grip"]
        d = float(np.linalg.norm(obs["grip"] - tgt))
        if phase == "approach":
            if d > CONTACT_R:
                act = (tgt - obs["grip"]) / max(d, 1e-6) * min(1.0, 0.8 * d / 0.5)
            else:
                phase = "grasp"; close = True
                act = (tgt - obs["grip"]) / max(d, 1e-6)
        elif phase == "grasp":
            close = True
            if obs["grip_meas_open"] < 0.5:
                phase = "carry"; lift_left = LIFT_STEPS
            elif d > CONTACT_R:
                act = (tgt - obs["grip"]) / max(d, 1e-6)
        elif phase == "carry":
            close = True; lift_left -= 1
            d_goal = float(np.linalg.norm(obs["grip"] - obs["goal"]))
            if lift_left <= 0 and d_goal > 0.35:
                act = (obs["goal"] - obs["grip"]) / max(d_goal, 1e-6)
            elif lift_left <= 0:
                phase = "place"
        else:
            close = False
        env.step(act, 0.7, close)
        obs = env.observe()
    return snaps

def make_replay(n_eps: int = 30, seed: int = 777):
    """无扰动专家轨迹 + 注入扰动（OBJ_SHIFT / OCCL / HAND），产出重放流与注入事件标签。"""
    rng = np.random.default_rng(seed)
    streams: List[Dict[str, List]] = []
    labels: List[List[Tuple[int, str]]] = []
    for ep in range(n_eps):
        snaps = blind_rollout_snapshots(ep)
        T = len(snaps)
        obj_seq = [(p.copy() if p is not None else None) for (p, _, _) in snaps]
        occl_seq = [o for (_, o, _) in snaps]
        hand_seq: List[Optional[np.ndarray]] = [None] * T
        evs: List[Tuple[int, str]] = []
        n_inj = int(rng.integers(3, 7))
        cand = np.arange(20, max(21, T - 15))
        times = sorted(rng.choice(cand, size=min(n_inj, len(cand)), replace=False))
        kinds = ["SHIFT", "OCCL", "HAND"]
        for i, ti in enumerate(times):
            kind = kinds[i % 3]
            if kind == "SHIFT":
                d = rng.normal(0, 0.9, 2)
                n = float(np.linalg.norm(d))
                d = d / n * 0.7 if n < 0.5 else d
                for t in range(ti, T):
                    if obj_seq[t] is not None:
                        obj_seq[t] = obj_seq[t] + d
                evs.append((int(ti), "SHIFT"))
            elif kind == "OCCL":
                for t in range(ti, min(ti + 8, T)):
                    occl_seq[t] = True; obj_seq[t] = None
                evs.append((int(ti), "OCCL"))
            else:
                tgt = obj_seq[ti]
                if tgt is None:
                    continue
                d = tgt - np.array([0.0, 3.5]); start = tgt + d / np.linalg.norm(d) * 2.0
                for k in range(HAND_APPROACH):
                    if ti + k < T:
                        hand_seq[ti + k] = start + (tgt - start) * (k + 1) / HAND_APPROACH
                mv = rng.normal(0, 0.7, 2)
                for t in range(ti + HAND_APPROACH, T):
                    if obj_seq[t] is not None:
                        obj_seq[t] = obj_seq[t] + mv
                evs.append((int(ti + HAND_APPROACH), "HAND"))
        streams.append({"obj": obj_seq, "occl": occl_seq, "hand": hand_seq})
        labels.append(evs)
    return streams, labels

def replay_pr(streams, labels, jump_thresh: float) -> Tuple[float, float]:
    """在重放流上运行 L1，返回 OBJ_MOVED 通道的 P/R（±3 步匹配 SHIFT/HAND）。"""
    tp = fp = fn = 0
    for stream, evs in zip(streams, labels):
        det = Detector(jump_thresh=jump_thresh)
        det.reset({"obj": stream["obj"][0], "tilt_obs": 0.0})
        trig: List[int] = []
        T = len(stream["obj"])
        for t in range(T):
            obs = {"obj": stream["obj"][t], "occl": stream["occl"][t], "tilt_obs": 0.0,
                   "grip_meas_open": 1.0, "hand": stream["hand"][t], "grip": np.zeros(2),
                   "goal": np.zeros(2), "fell": False}
            found = det.update(t, obs, np.zeros(2), False)
            if any(ty == "OBJ_MOVED" for ty, _ in found):
                trig.append(t)
        true_ts = [t for (t, ty) in evs if ty in ("SHIFT", "HAND")]
        used = [False] * len(trig)
        for tt in true_ts:
            ok = False
            for j, t2 in enumerate(trig):
                if not used[j] and abs(t2 - tt) <= 3:
                    used[j] = True; ok = True; break
            tp += ok; fn += (not ok)
        fp += (len(trig) - sum(used))
    prec = tp / max(1, tp + fp)
    rec = tp / max(1, tp + fn)
    return prec, rec

def calibrate_jump(streams, labels, cands=(0.35, 0.5, 0.6, 0.75, 0.9)):
    rows = []
    best_th, best_f1 = 0.6, -1.0
    for th in cands:
        p, r = replay_pr(streams, labels, th)
        f1 = 2 * p * r / max(1e-9, p + r)
        rows.append((th, p, r, f1))
        if f1 > best_f1:
            best_th, best_f1 = th, f1
    return best_th, rows

# ================= 7. 在线评测 / 检测指标 / AUC 审计 =================

def eval_config(cfg: Config, p: float, verifier: Optional[Verifier], n_eps: int = 200
                ) -> Dict[str, float]:
    rs = []
    for ep in range(n_eps):
        env = Env(rng=np.random.default_rng(10_000 + 97 * ep), p_perturb=p)
        env.reset()
        rs.append(run_episode(env, cfg, verifier,
                              np.random.default_rng(90_000 + ep)))
    false_roll = 0
    for r in rs:
        for (t, verdict) in r["roll_anchor"]:
            if verdict is False:
                continue
            hit = any(abs(tt - t) <= 3 and ty in HAND_TOUCH_KINDS
                      for (tt, ty, _) in [])
    # 误报对照需真值，改在下方单独函数统计
    return {
        "sr": float(np.mean([r["success"] for r in rs])),
        "score": float(np.mean([r["score"] for r in rs])),
        "fall": float(np.mean([r["fell"] for r in rs])),
        "steps": float(np.mean([r["steps"] for r in rs])),
        "anchor_rolls": float(np.mean([len(r["roll_anchor"]) for r in rs])),
        "hard_rolls": float(np.mean([r["roll_hard"] for r in rs])),
        "vlm_calls": float(np.mean([r["vlm_calls"] for r in rs])),
        "_rs": rs,
    }

def strip(rs):
    return {k: v for k, v in rs.items() if k != "_rs"}

def anchor_false_rate(rs: List[Dict[str, object]], envs_events: List[list]) -> float:
    """锚点回滚中 ±3 步内无对应真值事件的比例（L1 直滚与 L2 确认滚统一口径）。"""
    bad = tot = 0
    for r, events in zip(rs, envs_events):
        for (t, verdict) in r["roll_anchor"]:
            if verdict is False:
                continue                      # 被拒绝未回滚，不计入
            tot += 1
            if not any(abs(tt - t) <= 3 and ty in OBJ_MOVE_KINDS for (tt, ty, _) in events):
                bad += 1
    return bad / max(1, tot)

def detection_pr(cfg: Config, verifier: Optional[Verifier], p: float = 0.30, n_eps: int = 50,
                 use_conf: bool = False) -> Tuple[float, float]:
    mapping = {"OBJ_MOVED": {"OBJ_MOVED", "OBJ_KNOCK", "HAND_OBJ_MOVED"},
               "DROPPED": {"OBJ_KNOCK"},
               "HUMAN_NEAR": {None}}          # 特殊：窗口前向匹配手致接触
    mapping["PUSH"] = {"PUSH"}; mapping["FALL"] = {"FALL"}; mapping["OCCL"] = {"OCCL"}

    def burst(events):
        out = []
        for (t, ty, v) in events:
            if ty in ("PUSH", "OCCL") and out and out[-1][1] == ty and t - out[-1][0] <= 6:
                continue
            out.append((t, ty, v))
        return out

    tp = fp = fn = 0
    for ep in range(n_eps):
        env = Env(rng=np.random.default_rng(10_000 + 97 * ep), p_perturb=p)
        env.reset()
        r = run_episode(env, cfg, verifier, np.random.default_rng(90_000 + ep))
        det_ev = r["conf_events"] if use_conf else r["det_events"]
        true_ev = burst([(t, ty, v) for (t, ty, v) in env.events])
        hand_touch_ts = [t for (t, ty, _) in env.events if ty in HAND_TOUCH_KINDS]
        used = [False] * len(det_ev)
        for (t, ty, _) in true_ev:
            ok = False
            for j, (t2, ty2, _) in enumerate(det_ev):
                if used[j] or ty2 not in mapping:
                    continue
                if ty2 == "HUMAN_NEAR":
                    hit = any(0 <= tc - t2 <= HAND_APPROACH + 2 for tc in hand_touch_ts)
                else:
                    hit = ty in mapping[ty2] and abs(t2 - t) <= 3
                if hit:
                    used[j] = True; ok = True; break
            tp += ok; fn += (not ok)
        fp += (len(det_ev) - sum(used))
    return tp / max(1, tp + fp), tp / max(1, tp + fn)

def channel_pr_obj(cfg: Config, verifier: Optional[Verifier], p: float = 0.30,
                   n_eps: int = 50, use_conf: bool = False) -> Tuple[float, float]:
    """OBJ_MOVED 通道单独的 P/R（语义确认器只作用于该通道，须与其余通道分开计）。"""
    tp = fp = fn = 0
    for ep in range(n_eps):
        env = Env(rng=np.random.default_rng(10_000 + 97 * ep), p_perturb=p)
        env.reset()
        r = run_episode(env, cfg, verifier, np.random.default_rng(90_000 + ep))
        det_ev = r["conf_events"] if use_conf else r["det_events"]
        trig = [t for (t, ty, _) in det_ev if ty == "OBJ_MOVED"]
        true_ts = [t for (t, ty, _) in env.events if ty in OBJ_MOVE_KINDS]
        used = [False] * len(trig)
        for tt in true_ts:
            ok = False
            for j, t2 in enumerate(trig):
                if not used[j] and abs(t2 - tt) <= 3:
                    used[j] = True; ok = True; break
            tp += ok; fn += (not ok)
        fp += (len(trig) - sum(used))
    return tp / max(1, tp + fp), tp / max(1, tp + fn)

def mann_whitney_auc(pos: np.ndarray, neg: np.ndarray) -> float:
    s = np.concatenate([pos, neg])
    lab = np.concatenate([np.ones(len(pos)), np.zeros(len(neg))])
    order = np.argsort(s, kind="mergesort")
    s_s, l_s = s[order], lab[order]
    ranks = np.empty(len(s)); i = 0; r = 1.0
    while i < len(s):
        j = i
        while j + 1 < len(s) and s_s[j + 1] == s_s[i]:
            j += 1
        ranks[i:j + 1] = (r + r + (j - i)) / 2.0
        r += (j - i + 1); i = j + 1
    n1 = float(lab.sum()); n0 = float(len(lab) - n1)
    return float((ranks[l_s == 1].sum() - n1 * (n1 + 1) / 2.0) / max(1e-9, n1 * n0))

def expression_audit(cfg: Config, verifier: Optional[Verifier], p: float = 0.30,
                     n_eps: int = 60) -> Dict[str, float]:
    """表情紧张度 vs 人手距离：对未来 3 步内手致接触的判别 AUC（仅人手可见步；
    距离特征用采集时刻的物体/夹爪位置，不用回合末快照）。"""
    tens_pos: List[float] = []; tens_neg: List[float] = []
    dist_pos: List[float] = []; dist_neg: List[float] = []
    for ep in range(n_eps):
        env = Env(rng=np.random.default_rng(20_000 + 131 * ep), p_perturb=p)
        env.reset()
        obs = env.observe()
        det = Detector(); det.reset(obs)
        last_act = np.zeros(2)
        traj = []
        while env.t < env.max_steps and not env.done_ok and not env.fell:
            det.update(env.t, obs, last_act, True)
            if obs["obj"] is not None:
                det.anchor = obs["obj"].copy()
            traj.append((None if obs.get("hand") is None else obs["hand"].copy(),
                         float(obs["tension"]), env.t,
                         None if obs["obj"] is None else obs["obj"].copy(),
                         obs["grip"].copy()))
            env.step(np.zeros(2), 0.6, False)
            last_act = np.zeros(2)
            obs = env.observe()
        touch_ts = [t for (t, ty, _) in env.events if ty in HAND_TOUCH_KINDS]
        for (hand, tens, t, obj_then, grip_then) in traj:
            label = any(0 <= c - t <= 3 for c in touch_ts)
            if hand is not None:
                ref_o = obj_then if obj_then is not None else grip_then
                dmin = min(float(np.linalg.norm(hand - ref_o)),
                           float(np.linalg.norm(hand - grip_then)))
                (dist_pos if label else dist_neg).append(-dmin)
                (tens_pos if label else tens_neg).append(tens)
    return {
        "auc_tension": mann_whitney_auc(np.array(tens_pos), np.array(tens_neg)),
        "auc_hand_dist": mann_whitney_auc(np.array(dist_pos), np.array(dist_neg)),
        "n_pos": len(tens_pos), "n_neg": len(tens_neg),
    }

# ================= 8. 验证器训练（承袭 v1.1，仅接触段采样） =================

def train_verifier(p_perturb: float = 0.2, n_eps: int = 40, seed: int = 123) -> Verifier:
    X: List[np.ndarray] = []; y: List[float] = []
    rng0 = np.random.default_rng(seed)
    for ep in range(n_eps):
        env = Env(rng=np.random.default_rng(1000 + ep), p_perturb=p_perturb)
        env.reset()
        obs = env.observe()
        det = Detector(); det.reset(obs)
        phase = "approach"; blind_left = -1; lift_left = -1
        last_act = np.zeros(2)
        while env.t < env.max_steps and not env.done_ok and not env.fell:
            det.update(env.t, obs, last_act,
                       phase in ("grasp_wait", "blind_close", "lift", "transport"))
            if obs["obj"] is not None:
                det.anchor = obs["obj"].copy()
            holding_believed = obs["grip_meas_open"] < 0.5
            speed = float(rng0.choice(SPEED_CHOICES))
            act = np.zeros(2); close = False
            if phase == "approach":
                d_obj = float(np.linalg.norm(obs["grip"] - det.anchor))
                step_cap = min(1.0, 0.8 * d_obj / 0.5) if d_obj > CONTACT_R else 0.0
                if d_obj > CONTACT_R:
                    act = (det.anchor - obs["grip"]) / max(d_obj, 1e-6) * step_cap
                else:
                    close = True
                    act = (det.anchor - obs["grip"]) / max(d_obj, 1e-6)
                    phase = "grasp_wait"; blind_left = 5
            elif phase in ("grasp_wait", "blind_close"):
                close = True
                d_obj = float(np.linalg.norm(obs["grip"] - det.anchor))
                if d_obj > CONTACT_R:
                    act = (det.anchor - obs["grip"]) / max(d_obj, 1e-6)
                    speed = min(speed, 0.3)
                elif holding_believed or (phase == "blind_close" and blind_left <= 0):
                    phase = "lift"; lift_left = LIFT_STEPS
                else:
                    blind_left -= 1
                    t0 = env.t
                    env.step(act, speed, close)
                    fail = any(ty == "GRASP_FAIL" and tt == t0 for (tt, ty, _) in env.events)
                    X.append(Verifier.features(speed, det.tilt_ema))
                    y.append(1.0 if fail else 0.0)
                    last_act = act
                    obs = env.observe()
                    continue
            elif phase == "lift":
                close = True; lift_left -= 1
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
            else:
                close = False
                if obs["grip_meas_open"] > 0.5:
                    d_goal = float(np.linalg.norm(obs["grip"] - obs["goal"]))
                    phase = "done" if d_goal < 0.35 else "approach"
            env.step(act, speed, close)
            last_act = act
            obs = env.observe()
    v = Verifier()
    if X:
        v.fit(np.array(X), np.array(y))
    return v

# ================= 9. 主流程 =================

def main() -> None:
    print("=" * 78)
    print("[0] RIR 回放注入标定（原型验证层：无扰动专家轨迹 + 扰动注入 → 扫阈值选 F1）")
    streams, labels = make_replay()
    best_th, rows = calibrate_jump(streams, labels)
    for (th, p, r, f1) in rows:
        mark = "  ← RIR 最优" if th == best_th else ("  ← 手工默认" if th == 0.6 else "")
        print(f"    jump_thresh={th:.2f}  重放流 P={p:.2f}  R={r:.2f}  F1={f1:.2f}{mark}")
    print(f"    → 在线评测采用 jump_thresh = {best_th:.2f}")
    print()

    print("[1] 接触质量验证器训练（承袭 v1.1，仅接触段采样）")
    ver = train_verifier()
    print(f"    w = {np.round(ver.w, 3)}")
    print()

    cfg_b = Config(use_detector=True, use_gate=True, use_getup=True, use_verify=True)
    cfg_c = Config(**{**cfg_b.__dict__, "jump_thresh": best_th})
    cfg_d = Config(**{**cfg_c.__dict__, "use_confirm": True})
    cfg_e = Config(**{**cfg_d.__dict__, "use_precursor": True})
    cfgs = [
        ("C1 端到端贪心(盲)", Config()),
        ("C2 L1完全体(手工阈0.6)", cfg_b),
        ("C3 L1+RIR标定阈", cfg_c),
        ("C4 +L2语义确认(VLM)", cfg_d),
        ("C5 +前兆门控+wait_hand", cfg_e),
    ]
    print("[2] 扰动率 × 配置（每格 200 回合；成功率/步骤分/跌倒率）")
    hdr = f"    {'配置':<24s}" + "".join(f"| p={p:<4.2f}       " for p in (0.0, 0.15, 0.30))
    print(hdr)
    store = {}
    for name, cfg in cfgs:
        cells = []
        for p in (0.0, 0.15, 0.30):
            m = eval_config(cfg, p, ver)
            store[(name, p)] = m
            cells.append(f"{m['sr']:5.0%}/{m['score']:5.1f}/{m['fall']:4.0%}")
        print(f"    {name:<24s}" + "".join(f"| {c}    " for c in cells))
    print("    （步骤分满 100；C1 跌倒即失败终止）")
    print()

    print("[3] 锚点回滚质量（p=0.30，200 回合；误回滚率 = ±3 步无真值的回滚占比）")
    for name, cfg in cfgs[2:]:
        m = store[(name, 0.30)]
        envs = []
        for ep in range(200):
            env = Env(rng=np.random.default_rng(10_000 + 97 * ep), p_perturb=0.30)
            env.reset()
            run_episode(env, cfg, ver, np.random.default_rng(90_000 + ep))
            envs.append(env.events)
        fr = anchor_false_rate(m["_rs"], envs)
        print(f"    {name:<24s} 锚点回滚/回合={m['anchor_rolls']:.2f}  "
              f"误回滚率={fr:.2f}  VLM调用/回合={store[(name, 0.30)]['vlm_calls']:.2f}")
    print()

    print("[4] 事件检测 P/R（p=0.30，50 回合，±3 步窗口；HUMAN_NEAR 前向匹配）")
    for label, cfg_i, uc in (("L1-only (C3 配置)", cfg_c, False),
                             ("L1+L2确认 (C4 配置)", cfg_d, True)):
        p_, r_ = detection_pr(cfg_i, ver, use_conf=uc)
        po, ro = channel_pr_obj(cfg_i, ver, use_conf=uc)
        print(f"    {label:<22s} 全事件 P={p_:.2f} R={r_:.2f} | OBJ_MOVED通道 P={po:.2f} R={ro:.2f}")
    print()

    print("[4b] L2 确认的消融（手工阈 0.6 高误报态）：无确认 vs 有确认（p=0.30）")
    cfg_c2h = Config(use_detector=True, use_gate=True, use_getup=True, use_verify=True)
    cfg_c2h2 = Config(**{**cfg_c2h.__dict__, "use_confirm": True})
    a = eval_config(cfg_c2h, 0.30, ver); b = eval_config(cfg_c2h2, 0.30, ver)
    print(f"    手工阈+无L2:  {a['sr']:5.0%}/{a['score']:5.1f}   手工阈+L2:  {b['sr']:5.0%}/{b['score']:5.1f}")
    print()

    print("[5] 表情信息量审计（未来3步内手致接触；仅人手可见步）")
    aud = expression_audit(cfg_e, ver)
    print(f"    AUC(表情紧张度→接触) = {aud['auc_tension']:.2f}   "
          f"AUC(人手距离→接触) = {aud['auc_hand_dist']:.2f}   "
          f"(pos={aud['n_pos']}, neg={aud['n_neg']})")
    print("=" * 78)

if __name__ == "__main__":
    main()
