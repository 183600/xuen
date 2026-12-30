#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AIC-Stack v1.2 — Adaptive Interaction Control Stack (UniBot synthetic self-check).

本轮灵感词：自适应控制 / 交互设计。
底座：PARD-Stack v1.1（扰动事件检测 + 恢复子自动机 + 接触验证 + 稳定门控）。
新增两可插拔层：
  OAE (Online Adaptive Execution)：在线自校准检测阈值、门控增益、接触速度后验；
  IYR (Interaction-aware Yield/Resume)：把人为干扰当交互过程处理——检测到人 →
       停手/收臂/加宽支撑（让行）→ 清场后重验证再继续；在线估计“让行是否有效”，
       无效时退回短稳定而非无限期让行。
纯合成 2-D 代理，只证机制方向，不证真机幅度。
"""
from __future__ import annotations
import numpy as np
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

PHASE_CREDIT = {"approach": 10, "grasp": 30, "lift": 15, "transport": 20, "place": 25}
CONTACT_R = 0.25
LIFT_STEPS = 6
MAX_STEPS = 170
SPEED_LEVELS = (1.0, 0.7, 0.45, 0.25)


def nominal_p(v: float) -> float:
    return float(np.clip(0.97 - 0.34 * v, 0.12, 0.97))


class Env:
    def __init__(self, rng: np.random.Generator, p_disturb: float = 0.15,
                 p_human: float = 0.0, human_responsive: float = 1.0,
                 tilt_bias: float = 0.0, tilt_noise: float = 0.06,
                 diff_lo: float = 0.65, diff_hi: float = 1.45):
        self.rng = rng
        self.p_disturb = p_disturb
        self.p_human = p_human
        self.human_responsive = human_responsive
        self.tilt_bias = tilt_bias
        self.tilt_noise = tilt_noise
        self.difficulty = float(rng.uniform(diff_lo, diff_hi))
        self.obj = rng.uniform(-2.5, 0.0, size=2)
        self.goal = rng.uniform(1.5, 2.8, size=2)
        self.grip = np.array([-3.0, -3.0])
        self.holding = False
        self.raised_steps = 0
        self.tilt = 0.0
        self.fell = False
        self.occl = 0
        self.t = 0
        self.score = 0.0
        self.done_ok = False
        self.events: List[Tuple[int, str, float]] = []
        self.phase_credit = set()
        self.human_left = 0
        self.human_escalation = 1.0
        self.human_episodes = 0

    def observe(self) -> Dict[str, object]:
        vis = self.occl <= 0
        obj_pos = self.grip.copy() if self.holding else self.obj
        tilt_obs = float(np.clip(self.tilt + self.tilt_bias + self.rng.normal(0, self.tilt_noise), -0.3, 1.2))
        hint_p = 0.78 if self.human_left > 0 else 0.02
        return {
            "obj": (obj_pos.copy() if vis else None),
            "goal": self.goal.copy(),
            "grip": self.grip.copy(),
            "grip_meas_open": float(1.0 if not self.holding else 0.15) + self.rng.normal(0, 0.03),
            "tilt_obs": tilt_obs,
            "fell": self.fell,
            "occl": self.occl > 0,
            "human_hint": bool(self.rng.random() < hint_p),
        }

    def step(self, act: np.ndarray, speed: float, close: bool,
             brace: float = 1.0, yielded: bool = False) -> None:
        if self.done_ok or self.t >= MAX_STEPS or self.fell:
            return
        speed = float(np.clip(speed, 0.0, 1.0))
        if not yielded:
            self.grip = np.clip(self.grip + np.clip(act, -1, 1) * 0.5 * speed, -3.2, 3.2)

        if not self.holding:
            d = float(np.linalg.norm(self.grip - self.obj))
            if close and d < CONTACT_R:
                p_succ = float(np.clip(0.97 - 0.34 * speed * self.difficulty - 0.30 * self.tilt, 0.12, 0.97))
                if self.rng.random() < p_succ:
                    self.holding = True
                    self.raised_steps = 0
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

        # 非交互扰动：物体被碰移/遮挡/轻微环境碰撞（不含“人”）
        if self.rng.random() < self.p_disturb:
            u = self.rng.random()
            if u < 0.40:
                if self.holding:
                    if self.rng.random() < 0.50 + 0.40 * speed:
                        self.holding = False
                        self.obj = self.grip + self.rng.normal(0, 0.3, size=2)
                        self.events.append((self.t, "OBJ_KNOCK", 1.0))
                else:
                    delta = self.rng.normal(0, 1.2, size=2)
                    self.obj = self.obj + delta
                    self.events.append((self.t, "OBJ_MOVED", float(np.linalg.norm(delta))))
            elif u < 0.75:
                inc = float(self.rng.uniform(0.20, 0.45)) * brace
                self.tilt += inc
                self.events.append((self.t, "PUSH", inc))
            else:
                self.occl = 8
                self.events.append((self.t, "OCCL", 8.0))

        # 人为干扰 episode（“人为干扰”泛化维度）：成串推撞/移物
        if self.human_left <= 0 and self.p_human > 0 and self.rng.random() < self.p_human:
            self.human_left = int(self.rng.integers(8, 17))
            self.human_escalation = 1.0
            self.human_episodes += 1
            self.events.append((self.t, "HUMAN_START", 1.0))
        if self.human_left > 0:
            self.human_left -= 1
            if yielded:
                if self.rng.random() < 0.18 + 0.47 * self.human_responsive:
                    self.human_left = max(0, self.human_left - 1)
                if self.human_responsive > 0:
                    self.human_escalation *= 0.86
            else:
                self.human_escalation = min(1.8, self.human_escalation + 0.14)
            p_push = 0.62 - 0.25 * self.human_responsive * float(yielded)
            if self.rng.random() < p_push:
                inc = float(self.rng.uniform(0.20, 0.45)) * self.human_escalation * brace
                self.tilt += inc
                self.events.append((self.t, "PUSH", inc))
            if self.rng.random() < 0.30 and not self.holding:
                delta = self.rng.normal(0, 0.9, size=2) * (0.5 if yielded else 1.0)
                self.obj = self.obj + delta
                self.events.append((self.t, "OBJ_MOVED", float(np.linalg.norm(delta))))
        if (not self.fell) and self.tilt >= 1.0:
            self.fell = True
            if self.holding:
                self.holding = False
                self.obj = self.grip + self.rng.normal(0, 0.3, size=2)
            self.events.append((self.t, "FALL", self.tilt))

        decay = 0.075 if yielded else (0.06 if speed < 0.5 else 0.02)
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

    def _credit(self, ph: str) -> None:
        if ph not in self.phase_credit:
            self.phase_credit.add(ph)
            self.score += PHASE_CREDIT[ph]


class Detector:
    def __init__(self, adaptive: bool = False):
        self.adaptive = adaptive
        self.jump_thresh = 0.6
        self.tilt_on = 0.40
        self.tilt_off = 0.25
        self.anchor: Optional[np.ndarray] = None
        self.last_act = np.zeros(2)
        self.pending = 0
        self.tilt_ema = 0.0
        self.tilt_mu = 0.0
        self.tilt_var = 0.06 ** 2
        self.quiet_run = 0
        self.push_latch = False
        self.closed_run = 0
        self.events: List[Tuple[int, str, float]] = []

    def reset(self, obs: Dict[str, object]) -> None:
        self.anchor = obs["obj"].copy() if obs["obj"] is not None else np.zeros(2)
        self.last_act = np.zeros(2)
        self.pending = 0
        self.tilt_ema = float(obs["tilt_obs"])
        self.tilt_mu = float(obs["tilt_obs"])
        self.tilt_var = 0.06 ** 2
        self.quiet_run = 0
        self.push_latch = False
        self.closed_run = 0
        self.events = []

    def _adapt_threshold(self) -> None:
        if self.quiet_run >= 10 and self.tilt_ema < 0.20:
            self.tilt_mu = 0.95 * self.tilt_mu + 0.05 * self.tilt_ema
        self.tilt_on = float(np.clip(self.tilt_mu + 0.40, 0.25, 0.62))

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
        self.tilt_ema = 0.8 * self.tilt_ema + 0.2 * obs["tilt_obs"]
        if self.adaptive:
            self._adapt_threshold()
        if obs["tilt_obs"] > 0.9:
            out.append(("FALL", 1.0))
            self.events.append((t, "FALL", 1.0))
        elif (not self.push_latch) and self.tilt_ema > self.tilt_on:
            self.push_latch = True
            out.append(("PUSH", self.tilt_ema))
            self.events.append((t, "PUSH", self.tilt_ema))
        elif self.push_latch and self.tilt_ema < self.tilt_off:
            self.push_latch = False
        self.closed_run = self.closed_run + 1 if close_cmd else 0
        if self.closed_run >= 3 and obs["grip_meas_open"] > 0.7:
            out.append(("DROPPED", 1.0))
            self.events.append((t, "DROPPED", 1.0))
            self.closed_run = 0
        self.quiet_run = 0 if out else self.quiet_run + 1
        self.last_act = act
        return out


class SpeedAdapter:
    """在线接触速度选择：每档速度维护带名义先验的 Beta 后验，
    以“成功概率 + 速度偏好 - 时间成本 - 倾斜惩罚”择优。"""

    def __init__(self) -> None:
        self.alpha = {v: 10.0 * nominal_p(v) - 1.0 for v in SPEED_LEVELS}
        self.beta = {v: 10.0 * (1.0 - nominal_p(v)) - 1.0 for v in SPEED_LEVELS}

    def choose(self, tilt: float) -> float:
        best_v, best_u = SPEED_LEVELS[1], -1e9
        for v in SPEED_LEVELS:
            p = self.alpha[v] / (self.alpha[v] + self.beta[v])
            u = p + 0.05 * v - 0.15 / max(v, 0.2) - 0.15 * max(0.0, tilt - 0.2)
            if u > best_u:
                best_u, best_v = u, v
        return best_v

    def update(self, v: float, success: bool) -> None:
        key = min(SPEED_LEVELS, key=lambda x: abs(x - v))
        if success:
            self.alpha[key] += 1.0
        else:
            self.beta[key] += 1.0


@dataclass
class Config:
    use_adaptive: bool = False
    use_interaction: bool = False
    use_getup: bool = True
    adaptive_thresh: bool = True
    adaptive_speed: bool = True


def run_episode(env: Env, cfg: Config) -> Dict[str, object]:
    det = Detector(adaptive=cfg.use_adaptive and cfg.adaptive_thresh)
    obs = env.observe()
    det.reset(obs)
    phase = "approach"
    mode = "main"          # main / stabilize / yield / re_perceive
    mode_left = 0
    occl_coast = 0
    last_act = np.zeros(2)
    last_close = False
    speed_adapter = SpeedAdapter()
    hazard_ema = 0.02
    resp_ema = 0.5
    yield_events = 0
    yield_steps = 0
    yield_count = 0
    last_event_t = -99
    clear_needed = 3
    quiet = 0
    yield_len = 0

    while env.t < MAX_STEPS and not env.done_ok and not env.fell:
        evs = det.update(env.t, obs, last_act,
                         phase in ("grasp_wait", "lift", "transport") and last_close)
        types = {e[0] for e in evs}
        if obs["obj"] is not None:
            det.anchor = obs["obj"].copy()
        if evs:
            hazard_ema = 0.95 * hazard_ema + 0.05
            last_event_t = env.t
        else:
            hazard_ema = 0.95 * hazard_ema

        if env.fell:
            if cfg.use_getup:
                env.step(np.zeros(2), 0.0, False, 1.0, False)
                if env.rng.random() < 0.7:
                    env.fell = False
                    env.tilt = 0.15
                env.t += 12
                obs = env.observe()
                if env.fell or env.t >= MAX_STEPS:
                    break
                mode, mode_left = "stabilize", 6
                continue
            break
        if "FALL" in types and mode == "main":
            mode, mode_left = "stabilize", 6

        if cfg.use_interaction:
            # 交互检测：视觉 human_hint 或 4 步内成串 PUSH；单次扰动不当作“人”
            recent_push = sum(1 for (tt, ty, _) in env.events if ty == "PUSH" and env.t - tt <= 4)
            human_like = bool(obs["human_hint"]) or recent_push >= 2
            if mode == "yield":
                quiet = 0 if human_like else quiet + 1
                yield_events += 1 if human_like else 0
                yield_len += 1
                if quiet >= clear_needed or yield_len >= 15:
                    # 估计“让行是否有效”：短促结束=有效；被持续干扰拖到上限=无效
                    effective = 1.0 if yield_len <= 9 else (0.5 if yield_len <= 12 else 0.0)
                    resp_ema = float(np.clip(0.75 * resp_ema + 0.25 * effective, 0.0, 1.0))
                    clear_needed = int(np.clip(round(2 + 3 * (1.0 - resp_ema)), 2, 5))
                    mode = "main"
                    yield_len = 0
                    if not env.holding:
                        phase = "approach"
                    det.anchor = obs["obj"].copy() if obs["obj"] is not None else det.anchor
            elif human_like and mode in ("main", "stabilize"):
                allow_yield = (not cfg.use_adaptive) or resp_ema >= 0.40 or yield_count < 2
                if allow_yield:
                    mode, mode_left = "yield", 0
                    yield_count += 1
                    yield_events = 0
                    yield_len = 0
                    quiet = 0
                else:
                    mode, mode_left = "stabilize", 4
            elif mode == "main" and "OBJ_MOVED" in types:
                phase = "approach"
            elif mode == "main" and "DROPPED" in types:
                mode, mode_left = "re_perceive", 2
            if mode == "yield":
                yield_steps += 1
        else:
            if "PUSH" in types and mode == "main":
                mode, mode_left = "stabilize", 6
            elif ("OBJ_MOVED" in types or "DROPPED" in types) and mode == "main":
                phase = "approach"
                if "DROPPED" in types:
                    mode, mode_left = "re_perceive", 2

        if mode == "re_perceive":
            mode_left -= 1
            if mode_left <= 0 and obs["obj"] is not None:
                det.anchor = obs["obj"].copy()
                mode = "main"
            env.step(np.zeros(2), 0.0, False, 1.0, False)
            last_act = np.zeros(2)
            obs = env.observe()
            continue

        tilt_now = det.tilt_ema
        brace = 1.0
        speed = 1.0
        yielded = (mode == "yield")

        if mode == "yield":
            brace = 0.50
            speed = 0.0
        elif mode == "stabilize" or tilt_now > (det.tilt_mu + 0.22 if (cfg.use_adaptive and cfg.adaptive_thresh) else 0.22):
            brace = 0.65
            speed = 0.35 if (mode == "stabilize" or tilt_now > (det.tilt_mu + 0.40 if (cfg.use_adaptive and cfg.adaptive_thresh) else 0.40)) else 0.60

        act = np.zeros(2)
        close = last_close if mode in ("yield", "stabilize") else False
        holding_believed = obs["grip_meas_open"] < 0.5

        if mode == "stabilize":
            act = np.zeros(2)
            mode_left -= 1
            if mode_left <= 0:
                mode = "main"

        if mode == "yield":
            act = np.zeros(2)
            close = last_close
        elif phase == "approach":
            if obs["obj"] is None:
                if occl_coast < 6:
                    occl_coast += 1
                    act = det.last_act
            else:
                occl_coast = 0
                d_obj = float(np.linalg.norm(obs["grip"] - det.anchor))
                if d_obj < 0.7:
                    speed = min(speed, speed_adapter.choose(tilt_now) if (cfg.use_adaptive and cfg.adaptive_speed) else 0.70)
                step_cap = min(1.0, 0.8 * d_obj / 0.5) if d_obj > CONTACT_R else 0.0
                if d_obj > CONTACT_R:
                    act = (det.anchor - obs["grip"]) / max(d_obj, 1e-6) * step_cap
                else:
                    close = True
                    act = (det.anchor - obs["grip"]) / max(d_obj, 1e-6)
                    phase = "grasp_wait"
        elif phase == "grasp_wait":
            close = True
            d_obj = float(np.linalg.norm(obs["grip"] - det.anchor))
            if d_obj > CONTACT_R:
                act = (det.anchor - obs["grip"]) / max(d_obj, 1e-6)
                speed = min(speed, 0.3)
            else:
                speed = min(speed, speed_adapter.choose(tilt_now) if (cfg.use_adaptive and cfg.adaptive_speed) else 0.70)
                if holding_believed:
                    phase = "lift"
        elif phase == "lift":
            close = True
            if not holding_believed:
                phase = "approach"
            elif env.raised_steps >= LIFT_STEPS:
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
            if obs["grip_meas_open"] > 0.5:
                d_goal = float(np.linalg.norm(obs["grip"] - obs["goal"]))
                phase = "done" if d_goal < 0.35 else "approach"
        else:
            act = np.zeros(2)

        attempted = (phase in ("grasp_wait", "lift", "transport") and close
                     and not env.holding and cfg.use_adaptive and cfg.adaptive_speed and not yielded)
        t_before = env.t
        env.step(act, speed, close, brace, yielded)
        if attempted:
            fail = any(tt == t_before and ty == "GRASP_FAIL" for (tt, ty, _) in env.events)
            speed_adapter.update(speed, bool(env.holding and not fail))
        last_act = act
        last_close = close
        obs = env.observe()

    return {
        "success": env.done_ok, "score": env.score, "steps": env.t, "fell": env.fell,
        "yield_steps": yield_steps, "yield_count": yield_count, "resp_ema": resp_ema,
        "det_events": len(det.events), "true_events": len(env.events),
    }


def eval_cfg(cfg: Config, p_disturb: float, p_human: float, responsive: float = 1.0,
             bias: float = 0.0, diff_lo: float = 0.65, diff_hi: float = 1.45,
             n_eps: int = 400, seed0: int = 50_000) -> Dict[str, float]:
    rs = []
    for ep in range(n_eps):
        env = Env(rng=np.random.default_rng(seed0 + 131 * ep),
                  p_disturb=p_disturb, p_human=p_human, human_responsive=responsive,
                  tilt_bias=bias, tilt_noise=0.06, diff_lo=diff_lo, diff_hi=diff_hi)
        rs.append(run_episode(env, cfg))
    return {
        "sr": float(np.mean([r["success"] for r in rs])),
        "score": float(np.mean([r["score"] for r in rs])),
        "fall": float(np.mean([r["fell"] for r in rs])),
        "steps": float(np.mean([r["steps"] for r in rs])),
        "yield": float(np.mean([r["yield_steps"] for r in rs])),
        "resp": float(np.mean([r["resp_ema"] for r in rs])),
    }


def main() -> None:
    print("=" * 96)
    print("AIC-Stack v1.2 synthetic self-check (2-D proxy; mechanism direction only, 400 eps/cell)")
    print("=" * 96)
    cfgs = [
        ("B1 PARD-v1.1 fixed", Config(False, False)),
        ("B2 +OAE adaptive", Config(True, False)),
        ("B3 +IYR interaction", Config(False, True)),
        ("B4 AIC both", Config(True, True)),
    ]

    print("\n[1] 非交互扰动网格（无人类干扰；sr / score / fall / steps）")
    for name, cfg in cfgs[:2]:
        cells = []
        for p in (0.0, 0.15, 0.30):
            m = eval_cfg(cfg, p_disturb=p, p_human=0.0)
            cells.append(f"p={p:.2f}:{m['sr']:.0%}/{m['score']:.1f}/{m['fall']:.0%}/{m['steps']:.0f}")
        print(f"  {name:<22s} | " + " | ".join(cells))

    print("\n[2] 传感器漂移（tilt_bias 扫描，p_disturb=0.20, p_human=0；OAE 自校准阈值）")
    for bias in (-0.30, 0.0, 0.30):
        row = []
        for name, cfg in cfgs[:2]:
            m = eval_cfg(cfg, p_disturb=0.20, p_human=0.0, bias=bias)
            row.append(f"{name.split()[0]}:{m['sr']:.0%}/{m['score']:.1f}/{m['fall']:.0%}")
        print(f"  bias={bias:+.2f} | " + " | ".join(row))

    print("\n[3] 人为干扰（p_disturb=0, p_human=0.015；响应式 vs 非响应式人）")
    for resp in (1.0, 0.0):
        print(f"  human_responsive={resp:.1f}")
        for name, cfg in cfgs:
            m = eval_cfg(cfg, p_disturb=0.0, p_human=0.015, responsive=resp)
            print(f"    {name:<22s} sr={m['sr']:5.1%} score={m['score']:5.1f} "
                  f"fall={m['fall']:4.0%} steps={m['steps']:5.1f} yield={m['yield']:4.1f} resp_ema={m['resp']:.2f}")

    print("\n[4] 组合压力（p_disturb=0.20, p_human=0.010, 响应式人）")
    for name, cfg in cfgs:
        m = eval_cfg(cfg, p_disturb=0.20, p_human=0.010, responsive=1.0)
        print(f"  {name:<22s} sr={m['sr']:5.1%} score={m['score']:5.1f} "
              f"fall={m['fall']:4.0%} steps={m['steps']:5.1f} yield={m['yield']:4.1f}")

    print("\n[5] 负结果：单回合内估计‘人对让行的响应性’（p_human=0.06, 响应式人）")
    for name, cfg in cfgs[2:]:
        m = eval_cfg(cfg, p_disturb=0.0, p_human=0.06, responsive=1.0)
        print(f"  {name:<22s} sr={m['sr']:5.1%} score={m['score']:5.1f} "
              f"fall={m['fall']:4.0%} steps={m['steps']:5.1f} yield={m['yield']:4.1f} resp_ema={m['resp']:.2f}")
    print("=" * 96)


if __name__ == "__main__":
    main()
