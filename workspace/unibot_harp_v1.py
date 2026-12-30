#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""HARP-Stack v1.0 — Human-Aware Recovery Planner (UniBot-V1 synthetic self-check)

本轮灵感词：决策规划 / 人机协作。
在 PARD-Stack v1.1（事件化抗扰-恢复）之上新增：
  (1) 信念空间应急规划器：在恢复选项集上按期望步骤分（含值信息 VOI、时限）做决策；
  (2) 人类模式贝叶斯滤波 + 协作原语：从 human_cue/human_fast 推断
      coop / acc / adv，选择 offer(交接求助) / yield(让行) / protect(护身)。
纯合成 2-D 桌面环境，只做机制级自检，不是真机结果。
"""
from __future__ import annotations

import numpy as np
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

PHASE_CREDIT = {"approach": 10, "grasp": 30, "lift": 15, "transport": 20, "place": 25}
CONTACT_R = 0.25
LIFT_STEPS = 6
MODES = ("none", "coop", "acc", "adv")


# ============================================================================
# 1. 合成环境：2-D 桌面抓取-搬运-放置 + 人类干扰/协作代理
# ============================================================================

@dataclass
class Env:
    rng: np.random.Generator
    p_perturb: float = 0.15          # 基础非人类扰动率（干扰物/遮挡）
    p_human: float = 0.10            # 人类事件触发率
    human_mode: str = "none"         # none / coop / acc / adv
    max_steps: int = 70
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
    lost: bool = False               # 物体丢失/需帮助状态（合作人类据此 hover）
    human_active: int = 0
    human_cooldown: int = 0
    human_kind: str = ""
    human_helped: int = 0
    events: List[Tuple[int, str, float]] = field(default_factory=list)
    phase_credit: set = field(default_factory=set)

    def reset(self) -> None:
        self.obj = self.rng.uniform(-2.5, 0.0, size=2)
        self.goal = self.rng.uniform(1.5, 2.8, size=2)
        self.grip = np.array([-3.0, -3.0])
        self.holding = False
        self.raised_steps = 0
        self.tilt = 0.0
        self.fell = False
        self.occl = 0
        self.t = 0
        self.score = 0.0
        self.done_ok = False
        self.lost = False
        self.human_active = 0
        self.human_cooldown = 0
        self.human_kind = ""
        self.human_helped = 0
        self.events = []
        self.phase_credit = set()

    def observe(self) -> Dict[str, object]:
        vis = self.occl <= 0
        obj_pos = self.grip.copy() if self.holding else self.obj
        if self.human_kind == "help":
            cue0, fast0 = 0.55, 0.10
        elif self.human_kind == "reach":
            cue0, fast0 = 0.95, 0.15
        elif self.human_kind == "push":
            cue0, fast0 = 0.95, 0.90
        else:
            cue0, fast0 = 0.0, 0.0
        if self.human_active <= 0:
            cue0, fast0 = 0.0, 0.0
        return {
            "obj": (obj_pos.copy() if vis else None),
            "goal": self.goal.copy(),
            "grip": self.grip.copy(),
            "grip_meas_open": float(1.0 if not self.holding else 0.15) + self.rng.normal(0, 0.03),
            "tilt_obs": float(min(1.0, self.tilt + self.rng.normal(0, 0.06))),
            "fell": self.fell,
            "occl": self.occl > 0,
            "human_cue": float(np.clip(cue0 + self.rng.normal(0, 0.10), 0.0, 1.0)),
            "human_fast": float(np.clip(fast0 + self.rng.normal(0, 0.10), 0.0, 1.0)),
            "human_helped": self.human_helped,
        }

    def _drop(self) -> None:
        self.holding = False
        self.lost = True
        self.obj = self.grip + self.rng.normal(0, 0.3, size=2)

    def _fall(self) -> None:
        self.fell = True
        if self.holding:
            self._drop()
        self.events.append((self.t, "FALL", self.tilt))

    def _perturb(self, speed: float, style: str, protect: bool) -> None:
        # ---- 基础非人类扰动（干扰物/背景）----
        if self.rng.random() < self.p_perturb:
            u = self.rng.random()
            if u < 0.40:
                if self.holding:
                    if self.rng.random() < 0.5 + 0.4 * speed:
                        self._drop()
                        self.events.append((self.t, "OBJ_KNOCK", 1.0))
                else:
                    delta = self.rng.normal(0, 1.2, size=2)
                    self.obj = self.obj + delta
                    self.lost = True
                    self.events.append((self.t, "OBJ_MOVED", float(np.linalg.norm(delta))))
            elif u < 0.75:
                inc = self.rng.uniform(0.20, 0.45)
                if protect:
                    inc *= 0.65
                if style == "yield":
                    inc *= 0.45
                self.tilt += inc
                self.events.append((self.t, "PUSH", inc))
                if self.tilt >= 1.0:
                    self._fall()
            else:
                self.occl = 8
                self.events.append((self.t, "OCCL", 8.0))

        # ---- 人类代理 ----
        if self.human_mode == "coop":
            if style == "offer" and (not self.holding) and self.lost:
                self.obj = self.grip + self.rng.normal(0, 0.15, size=2)
                self.occl = 0
                self.lost = False
                self.human_helped += 1
                self.human_active = 0
                self.human_cooldown = 8
                self.events.append((self.t, "HUMAN_ASSIST", 1.0))
            elif self.human_active > 0:
                self.human_active -= 1
                if self.human_active == 0:
                    self.human_cooldown = 6
            elif self.human_cooldown > 0:
                self.human_cooldown -= 1
            elif self.lost and self.rng.random() < 0.35:
                self.human_active = 4
                self.human_kind = "help"
                self.events.append((self.t, "HUMAN_HELP_READY", 1.0))

        elif self.human_mode in ("acc", "adv"):
            if self.human_active > 0:
                if self.human_mode == "acc":
                    p_hit = 0.05 if (style == "yield" or speed < 0.35) else 0.40
                    if self.rng.random() < p_hit:
                        if self.holding:
                            self._drop()
                        else:
                            self.obj = self.obj + self.rng.normal(0, 1.0, size=2)
                            self.lost = True
                        self.events.append((self.t, "HUMAN_KNOCK", 1.0))
                        self.human_active = 0
                        self.human_cooldown = 8
                        return
                else:
                    inc = self.rng.uniform(0.15, 0.30)
                    if protect:
                        inc *= 0.65
                    self.tilt += inc
                    self.events.append((self.t, "HUMAN_PUSH", inc))
                    if self.tilt >= 1.0:
                        self._fall()
                self.human_active -= 1
                if self.human_active == 0:
                    self.human_cooldown = 8
            elif self.human_cooldown > 0:
                self.human_cooldown -= 1
            elif self.rng.random() < self.p_human:
                self.human_active = 5 if self.human_mode == "acc" else 3
                self.human_kind = "reach" if self.human_mode == "acc" else "push"
                self.events.append((self.t, "HUMAN_INTENT", 1.0))

    def step(self, act: np.ndarray, speed: float, close: bool,
             style: str = "normal", protect: bool = False, getup: bool = False) -> None:
        if self.done_ok or self.t >= self.max_steps:
            return
        if self.fell:
            if getup:
                self.t += 12
                if self.rng.random() < 0.7:
                    self.fell = False
                    self.tilt = 0.15
                else:
                    self.t = self.max_steps
            else:
                self.t = self.max_steps
            return

        speed = float(np.clip(speed, 0.0, 1.0))
        self.grip = np.clip(self.grip + np.clip(act, -1, 1) * 0.5 * speed, -3.2, 3.2)

        if not self.holding:
            d = float(np.linalg.norm(self.grip - self.obj))
            if close and d < CONTACT_R:
                p_succ = float(np.clip(0.95 - 0.40 * speed - 0.30 * self.tilt, 0.15, 0.95))
                if self.rng.random() < p_succ:
                    self.holding = True
                    self.raised_steps = 0
                    self.lost = False
                else:
                    self.obj = self.obj + self.rng.normal(0, 0.08, size=2)
                    self.lost = True
                    self.events.append((self.t, "GRASP_FAIL", speed))
        else:
            if self.raised_steps < LIFT_STEPS:
                self.raised_steps += 1
            if (not close) and self.raised_steps >= LIFT_STEPS:
                if float(np.linalg.norm(self.grip - self.goal)) < 0.35:
                    self.done_ok = True
                self.holding = False

        self.t += 1
        self._perturb(speed, style, protect)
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

    def _credit(self, ph: str) -> None:
        if ph not in self.phase_credit:
            self.phase_credit.add(ph)
            self.score += PHASE_CREDIT[ph]


# ============================================================================
# 2. 扰动检测器（与上一轮 PARD 同口径，接口扩展速度补偿）
# ============================================================================

@dataclass
class Detector:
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
        self.anchor = obs["obj"].copy() if obs["obj"] is not None else obs["grip"].copy()
        self.pending = 0
        self.tilt_ema = float(obs["tilt_obs"])
        self.push_latch = False
        self.closed_run = 0
        self.prev_occl = bool(obs["occl"])
        self.events = []

    def update(self, t: int, obs: Dict[str, object], last_act: np.ndarray,
               last_speed: float, last_close: bool) -> List[Tuple[str, float]]:
        out: List[Tuple[str, float]] = []
        if obs["obj"] is not None:
            expected = self.anchor + last_act * 0.5 * last_speed
            jump = float(np.linalg.norm(obs["obj"] - expected))
            if jump > self.jump_thresh:
                self.pending += 1
                if self.pending >= 2:
                    out.append(("OBJ_MOVED", jump))
                    self.events.append((t, "OBJ_MOVED", jump))
                    self.anchor = obs["obj"].copy()
                    self.pending = 0
            else:
                self.pending = 0
                self.anchor = 0.5 * self.anchor + 0.5 * obs["obj"]
        if obs["occl"] and not self.prev_occl:
            out.append(("OCCL", 1.0))
            self.events.append((t, "OCCL", 1.0))
        self.prev_occl = bool(obs["occl"])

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

        self.closed_run = self.closed_run + 1 if last_close else 0
        if self.closed_run >= 3 and float(obs["grip_meas_open"]) > 0.7:
            out.append(("DROPPED", 1.0))
            self.events.append((t, "DROPPED", 1.0))
            self.closed_run = 0
        return out


# ============================================================================
# 3. 接触质量验证器（沿用上轮 best-of-N，仅接触段采样）
# ============================================================================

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


SPEED_CHOICES = (1.0, 0.7, 0.45, 0.25)


def pick_contact_speed(tilt: float, verifier: Optional[Verifier]) -> float:
    if verifier is None or np.allclose(verifier.w, 0.0):
        return 1.0
    best_s, best_v = -1e9, 1.0
    for v in SPEED_CHOICES:
        s = -verifier.p_bad(Verifier.features(v, tilt))
        if s > best_s:
            best_s, best_v = s, v
    return best_v


# ============================================================================
# 4. 人类模式贝叶斯滤波（人机协作核心观测量）
# ============================================================================

class HumanBelief:
    def __init__(self) -> None:
        self.b = np.array([0.25, 0.25, 0.25, 0.25])  # none, coop, acc, adv

    @staticmethod
    def _level(cue: float) -> int:
        if cue > 0.75:
            return 2
        if cue > 0.35:
            return 1
        return 0

    def update(self, obs: Dict[str, object], evs: List[Tuple[str, float]],
               assist: bool) -> None:
        cue = float(obs["human_cue"])
        fast_hi = float(obs["human_fast"]) > 0.6
        lv = self._level(cue)
        types = {e[0] for e in evs}
        # 事件驱动更新：无 cue/无事件时人类可能只是空闲，不能逐帧当“无人”证据
        if lv > 0 or fast_hi or assist or types & {"PUSH", "FALL", "DROPPED", "OBJ_MOVED"}:
            # P(level | mode): none / coop / acc / adv
            table = np.array([
                [0.95, 0.04, 0.01],
                [0.30, 0.64, 0.06],
                [0.45, 0.05, 0.50],
                [0.40, 0.03, 0.57],
            ])
            like = table[:, lv].copy() if lv > 0 else np.ones(4)
            p_fast = np.array([0.03, 0.10, 0.15, 0.85])
            like *= p_fast if fast_hi else (1.0 - p_fast)
            if assist:
                like *= np.array([0.01, 20.0, 0.10, 0.10])
            if lv == 2 and "PUSH" in types:
                like *= np.array([0.2, 0.1, 0.4, 3.0])
            if lv >= 1 and ("DROPPED" in types or "OBJ_MOVED" in types):
                like *= np.array([0.4, 0.3, 2.5, 0.5])
            b = self.b * like
            b = 0.98 * b / max(b.sum(), 1e-12) + 0.02 * np.ones(4) / 4.0
            self.b = b / b.sum()
        else:
            self.b = 0.995 * self.b + 0.005 * np.ones(4) / 4.0


# ============================================================================
# 5. 信念空间应急规划器（近似 depth-1 + VOI + 时限约束）
# ============================================================================

OPTIONS: Dict[str, Dict[str, object]] = {
    "fast":       {"speed": 1.00, "style": "normal", "protect": False, "pause": False, "duration": 3, "offer": False},
    "safe":       {"speed": 0.45, "style": "normal", "protect": False, "pause": False, "duration": 3, "offer": False},
    "protect":    {"speed": 0.45, "style": "normal", "protect": True,  "pause": False, "duration": 4, "offer": False},
    "yield":      {"speed": 0.00, "style": "yield",  "protect": True,  "pause": True,  "duration": 3, "offer": False},
    "offer":      {"speed": 0.00, "style": "offer",  "protect": False, "pause": True,  "duration": 3, "offer": True},
    "reperceive": {"speed": 0.00, "style": "normal", "protect": True,  "pause": True,  "duration": 2, "offer": False},
}


def est_steps_to_finish(state: Dict[str, object], spd: float) -> float:
    s = 0.0
    phase = state["phase"]
    d_obj = state["d_obj"]
    d_goal = state["d_goal"]
    tilt = float(state["tilt"])
    p = float(np.clip(0.95 - 0.40 * spd - 0.30 * tilt, 0.15, 0.95))
    if phase in ("approach", "blind_close"):
        s += (2.0 if d_obj is None else d_obj / (0.5 * spd))
        s += 1.0 / max(p, 0.2) + LIFT_STEPS
        s += (2.0 if d_goal is None else d_goal / (0.5 * spd)) + 1.0
    elif phase == "grasp_wait":
        s += 1.0 / max(p, 0.2) + LIFT_STEPS
        s += (2.0 if d_goal is None else d_goal / (0.5 * spd)) + 1.0
    elif phase == "lift":
        s += LIFT_STEPS + (2.0 if d_goal is None else d_goal / (0.5 * spd)) + 1.0
    elif phase == "transport":
        s += (2.0 if d_goal is None else d_goal / (0.5 * spd)) + 1.0
    elif phase == "place":
        s += 2.0
    return s


class Planner:
    def __init__(self, use_human: bool = False) -> None:
        self.use_human = use_human

    def choose(self, state: Dict[str, object]) -> str:
        rem = float(state["rem_credit"])
        steps_left = float(state["steps_left"])
        tilt = float(state["tilt"])
        cue = float(np.clip(state["cue"], 0.0, 1.0))
        holding = bool(state["holding"])
        phase = state["phase"]
        d_obj = state["d_obj"]
        d_goal = state["d_goal"]
        stale = bool(state["stale"])
        need_help = bool(state["need_help"])
        cur_opt = state["cur_opt"]
        b = state["b"]

        if self.use_human and b is not None:
            w_none, w_coop, w_acc, w_adv = [float(x) for x in b]
        else:
            # 无人类模式信念：看到 cue 即按“干扰先验”处理，但没有协作原语
            w_none, w_coop, w_acc, w_adv = 0.0, 0.0, 0.5, 0.5

        best_name, best_u = "fast", -1e18
        for name, spec in OPTIONS.items():
            spd = float(spec["speed"])
            style = str(spec["style"])
            prot = bool(spec["protect"])
            pause = bool(spec["pause"])
            dur = float(spec["duration"])

            if name == "offer" and ((not self.use_human) or holding or not need_help):
                continue
            if name == "reperceive" and holding:
                continue

            if pause:
                prog = 0.0
            elif phase in ("approach", "grasp_wait", "blind_close"):
                if d_obj is None:
                    prog = 0.05 * rem * spd
                elif d_obj <= CONTACT_R:
                    p = float(np.clip(0.95 - 0.40 * spd - 0.30 * tilt, 0.15, 0.95))
                    prog = p * rem * 0.35
                else:
                    prog = min(1.0, 0.5 * spd / max(d_obj, 0.15)) * rem * 0.5
            elif phase == "lift":
                prog = spd * rem * 0.15
            elif phase == "transport":
                if holding and d_goal is not None and d_goal > 0.35:
                    prog = min(1.0, 0.5 * spd / max(d_goal, 0.15)) * rem * 0.5
                elif holding:
                    prog = rem * 0.4
                else:
                    prog = 0.0
            elif phase == "place":
                prog = rem * 0.5
            else:
                prog = 0.0

            if style == "yield":
                m_acc, m_adv = 0.15, 0.65
            elif prot:
                m_acc, m_adv = 0.90, 0.60
            else:
                m_acc, m_adv = 1.0, 1.0

            loss_acc = 45.0 if holding else 22.0
            loss_adv = 0.5 * rem + 20.0
            risk = cue * (0.40 * w_acc * m_acc * loss_acc
                          + 0.35 * w_adv * m_adv * loss_adv)
            tilt_pressure = float(np.clip((tilt - 0.35) / 0.65, 0.0, 1.0))
            tilt_cost = tilt_pressure * rem * (0.012 if spd < 0.5 else 0.10)

            coop_gain = 0.0
            if name == "offer":
                coop_gain = w_coop * 0.85 * rem * 0.65

            voi = 0.0
            if name == "reperceive" and stale and not holding:
                voi = 0.45 * rem

            est = est_steps_to_finish(state, max(spd, 0.25))
            deadline_pen = max(0.0, est - steps_left) * 25.0
            switch_pen = 1.5 if (cur_opt is not None and name != cur_opt) else 0.0

            u = dur * (prog - risk - tilt_cost) + coop_gain + voi - deadline_pen - switch_pen
            if u > best_u:
                best_u, best_name = u, name
        return best_name


# ============================================================================
# 6. 控制器：PARD 反应层 + HARP 规划/协作层
# ============================================================================

@dataclass
class Config:
    use_detector: bool = False
    use_verify: bool = False
    use_gate: bool = False
    use_getup: bool = False
    use_planner: bool = False
    use_human: bool = False
    name: str = ""


def rem_credit(phase: str) -> float:
    order = ["approach", "grasp_wait", "blind_close", "lift", "transport", "place", "done"]
    if phase == "approach":
        return 100.0
    if phase in ("grasp_wait", "blind_close", "lift"):
        return 90.0
    if phase == "transport":
        return 65.0
    if phase == "place":
        return 45.0
    return 0.0


def run_episode(env: Env, cfg: Config, verifier: Optional[Verifier] = None) -> Dict[str, object]:
    det = Detector()
    obs = env.observe()
    det.reset(obs)
    belief = HumanBelief()
    planner = Planner(use_human=cfg.use_human)

    phase = "approach"
    mode = "main"
    mode_left = 0
    blind_left = -1
    lift_left = -1
    occl_coast = 0
    last_act = np.zeros(2)
    last_speed = 0.0
    last_close = False
    opt: Optional[str] = None
    opt_left = 0
    prev_phase = phase
    need_help = False
    prev_assist = 0
    offer_cooldown = 0
    option_counts: Dict[str, int] = {k: 0 for k in OPTIONS}
    n_plans = 0

    while env.t < env.max_steps and not env.done_ok:
        if env.fell:
            if cfg.use_getup:
                env.step(np.zeros(2), 0.0, False, getup=True)
                obs = env.observe()
                if not env.fell:
                    mode, mode_left = "stabilize", 6
                    opt, opt_left = None, 0
                    last_act = np.zeros(2)
                    last_speed = 0.0
                    last_close = False
                    continue
                break
            else:
                break

        evs = det.update(env.t, obs, last_act, last_speed, last_close) if cfg.use_detector else []
        types = {e[0] for e in evs}
        assist = int(obs["human_helped"]) > prev_assist
        prev_assist = int(obs["human_helped"])
        if cfg.use_human:
            belief.update(obs, evs, assist)

        holding_believed = float(obs["grip_meas_open"]) < 0.5
        obj_vis = obs["obj"] is not None
        anchor = det.anchor if det.anchor is not None else obs["grip"]
        d_obj = float(np.linalg.norm(obs["grip"] - anchor)) if obj_vis else None
        d_goal = float(np.linalg.norm(obs["grip"] - obs["goal"]))
        tilt_now = det.tilt_ema if cfg.use_detector else float(obs["tilt_obs"])

        # 事件→恢复子图（反应层）
        if cfg.use_planner:
            if "OBJ_MOVED" in types or "DROPPED" in types:
                if phase in ("grasp_wait", "blind_close", "lift", "transport", "place"):
                    phase = "approach"
                    blind_left = -1
                    lift_left = -1
        elif cfg.use_detector:
            if "PUSH" in types and mode == "main":
                mode, mode_left = "stabilize", 6
            elif ("OBJ_MOVED" in types or "DROPPED" in types) and mode == "main":
                phase = "approach"
                blind_left = -1
                lift_left = -1
                if "DROPPED" in types:
                    mode, mode_left = "re_perceive", 2

        # need_help 信念（供协作原语 offer 使用）
        if holding_believed:
            need_help = False
        elif (bool(obs["occl"]) or bool(types & {"OBJ_MOVED", "DROPPED", "OCCL"})
              or (phase in ("grasp_wait", "blind_close") and last_close and not holding_believed)):
            need_help = True
        if obj_vis and not holding_believed:
            d_now = float(np.linalg.norm(obs["grip"] - obs["obj"]))
            if d_now < CONTACT_R * 1.5:
                need_help = False

        if offer_cooldown > 0:
            offer_cooldown -= 1

        pose_stale = (det.pending > 0) or (need_help and not holding_believed and not obj_vis)
        if cfg.use_planner:
            phase_changed = phase != prev_phase
            need_replan = (opt is None or opt_left <= 0 or bool(evs)
                           or phase_changed or assist)
            if float(obs["human_cue"]) > 0.45 and opt not in ("yield", "protect", "offer"):
                need_replan = True
            if need_replan and phase != "done":
                state = {
                    "phase": phase,
                    "holding": holding_believed,
                    "rem_credit": rem_credit(phase),
                    "steps_left": env.max_steps - env.t,
                    "tilt": tilt_now,
                    "cue": float(obs["human_cue"]),
                    "fast_obs": float(obs["human_fast"]),
                    "b": belief.b.copy(),
                    "stale": pose_stale,
                    "need_help": need_help and offer_cooldown == 0,
                    "d_obj": d_obj,
                    "d_goal": d_goal,
                    "cur_opt": opt,
                }
                opt = planner.choose(state)
                opt_left = int(OPTIONS[opt]["duration"])
                option_counts[opt] += 1
                n_plans += 1
                if opt == "offer":
                    offer_cooldown = 12
            prev_phase = phase

        # 选项执行参数
        speed = 1.0
        style = "normal"
        protect = False
        pause = False
        if cfg.use_planner and opt is not None:
            spec = OPTIONS[opt]
            speed = float(spec["speed"])
            style = str(spec["style"])
            protect = bool(spec["protect"])
            pause = bool(spec["pause"])
        else:
            if cfg.use_gate and (mode == "stabilize" or tilt_now > 0.22):
                protect = True
                speed = 0.35 if (mode == "stabilize" or tilt_now > 0.4) else 0.6
            elif mode == "stabilize":
                speed = 0.35
        if cfg.use_gate and tilt_now > 0.35 and not cfg.use_planner:
            protect = True

        # 反应层 re_perceive / 规划层 pause 选项
        if (not cfg.use_planner) and mode == "re_perceive":
            mode_left -= 1
            if mode_left <= 0 and obs["obj"] is not None:
                det.anchor = obs["obj"].copy()
                det.pending = 0
                mode = "main"
            env.step(np.zeros(2), 0.0, False, style="normal", protect=protect)
            last_act = np.zeros(2)
            last_speed = 0.0
            last_close = False
            obs = env.observe()
            continue

        act = np.zeros(2)
        close = False
        if not pause:
            if phase == "approach":
                if obs["obj"] is None:
                    if occl_coast < 6:
                        occl_coast += 1
                        act = last_act
                else:
                    occl_coast = 0
                    d_obj = float(np.linalg.norm(obs["grip"] - det.anchor))
                    if cfg.use_verify and d_obj < 0.6:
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
                anchor_use = det.anchor if obs["obj"] is not None else obs["grip"]
                d_obj2 = float(np.linalg.norm(obs["grip"] - anchor_use))
                if d_obj2 > CONTACT_R:
                    if obs["obj"] is not None:
                        act = (anchor_use - obs["grip"]) / max(d_obj2, 1e-6)
                        speed = min(speed, 0.3)
                elif phase == "grasp_wait":
                    if cfg.use_verify:
                        speed = min(speed, pick_contact_speed(tilt_now, verifier))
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
                    d_goal2 = float(np.linalg.norm(obs["grip"] - obs["goal"]))
                    if d_goal2 < 0.35:
                        phase = "place"
                    else:
                        act = (obs["goal"] - obs["grip"]) / max(d_goal2, 1e-6)
                        if d_goal2 < 0.8:
                            speed = min(speed, 0.6)
            elif phase == "place":
                close = False
                if float(obs["grip_meas_open"]) > 0.5:
                    d_goal2 = float(np.linalg.norm(obs["grip"] - obs["goal"]))
                    phase = "done" if d_goal2 < 0.35 else "approach"
        else:
            close = holding_believed if opt in ("yield", "reperceive") else False
            if opt == "offer":
                close = False

        if mode == "stabilize" and not cfg.use_planner:
            act = np.zeros(2)
            mode_left -= 1
            if mode_left <= 0:
                mode = "main"

        # 安全门控（低层反射，独立于规划器）
        if cfg.use_gate and not cfg.use_planner:
            if tilt_now > 0.35:
                protect = True
        elif cfg.use_gate and cfg.use_planner:
            if tilt_now > 0.35:
                protect = True
                speed = min(speed, 0.45)

        env.step(act, speed, close, style=style, protect=protect)
        if cfg.use_planner and opt is not None:
            opt_left -= 1
        last_act = act
        last_speed = speed if not pause else 0.0
        last_close = close
        obs = env.observe()
        if cfg.use_planner and opt == "reperceive" and obs["obj"] is not None:
            det.anchor = obs["obj"].copy()
            det.pending = 0

    return {
        "success": env.done_ok,
        "score": env.score,
        "steps": env.t,
        "fell": env.fell,
        "human_helped": env.human_helped,
        "option_counts": option_counts,
        "n_plans": n_plans,
        "final_belief": belief.b.copy(),
        "true_mode": env.human_mode,
        "det_events": det.events,
        "true_events": env.events,
    }


# ============================================================================
# 7. 接触质量验证器训练（只在接触段采样，避免生存偏差）
# ============================================================================

def train_verifier(p_perturb: float = 0.15, n_eps: int = 40, seed: int = 123) -> Verifier:
    X: List[np.ndarray] = []
    y: List[float] = []
    rng0 = np.random.default_rng(seed)
    for ep in range(n_eps):
        env = Env(rng=np.random.default_rng(1000 + ep), p_perturb=p_perturb,
                  human_mode="none", max_steps=70)
        env.reset()
        obs = env.observe()
        det = Detector()
        det.reset(obs)
        phase = "approach"
        blind_left = -1
        lift_left = -1
        last_act = np.zeros(2)
        last_speed = 0.0
        last_close = False
        while env.t < env.max_steps and not env.done_ok and not env.fell:
            evs = det.update(env.t, obs, last_act, last_speed, last_close)
            types = {e[0] for e in evs}
            if "OBJ_MOVED" in types or "DROPPED" in types:
                if phase in ("grasp_wait", "blind_close", "lift", "transport"):
                    phase = "approach"
            holding_believed = float(obs["grip_meas_open"]) < 0.5
            speed = float(rng0.choice(SPEED_CHOICES))
            act = np.zeros(2)
            close = False
            sampled = False
            if phase == "approach":
                d_obj = float(np.linalg.norm(obs["grip"] - det.anchor))
                step_cap = min(1.0, 0.8 * d_obj / 0.5) if d_obj > CONTACT_R else 0.0
                if d_obj > CONTACT_R:
                    act = (det.anchor - obs["grip"]) / max(d_obj, 1e-6) * step_cap
                else:
                    close = True
                    act = (det.anchor - obs["grip"]) / max(d_obj, 1e-6)
                    phase = "grasp_wait"
                    blind_left = 5
            elif phase in ("grasp_wait", "blind_close"):
                close = True
                d_obj = float(np.linalg.norm(obs["grip"] - det.anchor))
                if d_obj > CONTACT_R:
                    act = (det.anchor - obs["grip"]) / max(d_obj, 1e-6)
                    speed = min(speed, 0.3)
                else:
                    t0 = env.t
                    sampled = True
                    env.step(act, speed, close)
                    fail = any(ty == "GRASP_FAIL" and tt == t0 for (tt, ty, _) in env.events)
                    X.append(Verifier.features(speed, det.tilt_ema))
                    y.append(1.0 if fail else 0.0)
                    last_act, last_speed, last_close = act, speed, close
                    obs = env.observe()
                    continue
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
            else:
                close = False
                if float(obs["grip_meas_open"]) > 0.5:
                    d_goal = float(np.linalg.norm(obs["grip"] - obs["goal"]))
                    phase = "done" if d_goal < 0.35 else "approach"
            env.step(act, speed, close)
            last_act, last_speed, last_close = act, speed, close
            obs = env.observe()
    v = Verifier()
    if X:
        v.fit(np.array(X), np.array(y))
    return v


# ============================================================================
# 8. 实验网格
# ============================================================================

def eval_config(cfg: Config, p: float, mode_mix: str, verifier: Optional[Verifier],
                n_eps: int = 200) -> Dict[str, object]:
    rs = []
    for ep in range(n_eps):
        if mode_mix == "mix":
            mode = MODES[ep % 4]
        else:
            mode = mode_mix
        env = Env(rng=np.random.default_rng(10000 + 97 * ep),
                  p_perturb=p, human_mode=mode, max_steps=70)
        env.reset()
        rs.append(run_episode(env, cfg, verifier))
    out = {
        "sr": float(np.mean([r["success"] for r in rs])),
        "score": float(np.mean([r["score"] for r in rs])),
        "fall": float(np.mean([r["fell"] for r in rs])),
        "steps": float(np.mean([r["steps"] for r in rs])),
        "helped": float(np.mean([r["human_helped"] for r in rs])),
        "n_plans": float(np.mean([r["n_plans"] for r in rs])),
    }
    opt_sum = {k: float(np.mean([r["option_counts"][k] for r in rs])) for k in OPTIONS}
    out["opts"] = opt_sum
    # human mode inference accuracy on human-present episodes
    correct = []
    for r in rs:
        if r["true_mode"] != "none":
            pred = MODES[int(np.argmax(r["final_belief"]))]
            correct.append(float(pred == r["true_mode"]))
    out["infer_acc"] = float(np.mean(correct)) if correct else 0.0
    return out


def main() -> None:
    print("=" * 82)
    print("HARP-Stack v1.0 自检（纯合成 2-D 机制验证；非真机结果）")
    print("灵感词：决策规划 / 人机协作；基线：PARD-Stack v1.1")
    print("=" * 82)

    print("[0] 人类模式滤波先验/似然表（cue 三档：low<0.35 / mid / high>0.75）")
    print("    none: 低cue 0.95 / coop: 中cue 0.64 / acc: 高cue慢手 0.50 / adv: 高cue快手 0.57")
    print()

    print("[1] 接触质量验证器（40 回合带噪日志，仅接触段采样）")
    ver = train_verifier()
    print(f"    w = {np.round(ver.w, 3)}")
    print()

    cfgs = [
        ("C0 贪心盲计时", Config(name="C0")),
        ("C1 PARD v1.1 反应层", Config(name="C1", use_detector=True, use_verify=True,
                                    use_gate=True, use_getup=True)),
        ("C2 +信念空间规划(无人模式)", Config(name="C2", use_detector=True, use_verify=True,
                                         use_gate=True, use_getup=True, use_planner=True)),
        ("C3 HARP 完全体(+人模式/协作)", Config(name="C3", use_detector=True, use_verify=True,
                                          use_gate=True, use_getup=True, use_planner=True,
                                          use_human=True)),
    ]

    print("[2] 混合人类模式（none/coop/acc/adv 各 1/4）× 基础扰动率（每格 200 回合）")
    hdr = f"    {'配置':<28s}" + "".join(f"| p={p:<4.2f}                     " for p in (0.0, 0.15, 0.30))
    print(hdr)
    for name, cfg in cfgs:
        cells = []
        for p in (0.0, 0.15, 0.30):
            m = eval_config(cfg, p, "mix", ver)
            cells.append(f"{m['sr']:5.0%}/{m['score']:5.1f}/{m['fall']:4.0%}/{m['steps']:4.1f}")
        print(f"    {name:<28s}" + "".join(f"| {c}   " for c in cells))
    print("    （单元格：成功率 / 平均步骤分 / 跌倒率 / 平均步数；满分 100）")
    print()

    print("[2b] 零开销检验（p=0.00，human=none，100 回合/格）")
    for name, cfg in cfgs:
        m = eval_config(cfg, 0.0, "none", ver, n_eps=100)
        print(f"    {name:<28s} 成功率={m['sr']:4.0%}  步骤分={m['score']:5.1f}  "
              f"跌倒率={m['fall']:4.0%}  平均步数={m['steps']:4.1f}")
    print()

    print("[3] 人类类型分解（p=0.15，200 回合/格；C2 vs C3）")
    print(f"    {'模式':<8s} | {'C2 成功率/分数/帮助':<26s} | {'C3 成功率/分数/帮助':<26s} | C3推理准确")
    for mode in MODES:
        m2 = eval_config(cfgs[2][1], 0.15, mode, ver)
        m3 = eval_config(cfgs[3][1], 0.15, mode, ver)
        print(f"    {mode:<8s} | {m2['sr']:5.0%}/{m2['score']:5.1f}/{m2['helped']:4.2f}          | "
              f"{m3['sr']:5.0%}/{m3['score']:5.1f}/{m3['helped']:4.2f}          | {m3['infer_acc']:5.0%}")
    print()

    print("[4] C3 规划选项使用频次（p=0.15，mix）")
    m3mix = eval_config(cfgs[3][1], 0.15, "mix", ver)
    print("    " + "  ".join(f"{k}={v:.2f}" for k, v in m3mix["opts"].items()))
    print(f"    平均规划次数/回合 = {m3mix['n_plans']:.1f}，推理准确率 = {m3mix['infer_acc']:.0%}")
    print("=" * 82)


if __name__ == "__main__":
    main()
