#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PARD-Stack v1.1 — Perturbation-Aware Recovery-Driven Stack（UniBot-V1 合成自检）

本轮灵感词：跌倒恢复 / 抗干扰 / 人形机器人。
机制链：扰动检测（只用观测）→ 恢复子自动机（re-perceive / re-grasp / stabilize / get-up）
        + 人形姿态稳定门控（pivot/lower_body 姿态调制）+ best-of-N 速度候选 + 接触质量验证器。
说明：纯合成环境（2-D 桌面抓取-搬运-放置代理），机制级自检，非真机结果。
"""
from __future__ import annotations
import numpy as np
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

PHASE_CREDIT = {"approach": 10, "grasp": 30, "lift": 15, "transport": 20, "place": 25}
CONTACT_R = 0.25          # 接触半径
LIFT_STEPS = 6

# ================= 1. 简化任务仿真（对标 UniBot-V1 桌面任务主链） =================

@dataclass
class Env:
    rng: np.random.Generator
    p_perturb: float                 # 每步发生任一扰动事件的概率
    max_steps: int = 150
    obj: Optional[np.ndarray] = None
    goal: Optional[np.ndarray] = None
    grip: Optional[np.ndarray] = None
    holding: bool = False
    raised_steps: int = 0
    tilt: float = 0.0                # 不稳定代理（现实中来自 lower_body[15] / 视觉流）
    fell: bool = False
    occl: int = 0
    t: int = 0
    score: float = 0.0
    done_ok: bool = False
    push_scale: float = 1.0          # 稳定门控加宽站姿后 <1（pivot 姿态调制）
    events: List[Tuple[int, str, float]] = field(default_factory=list)
    phase_credit: set = field(default_factory=set)

    def reset(self) -> None:
        self.obj = self.rng.uniform(-2.5, 0.0, size=2)
        self.goal = self.rng.uniform(1.5, 2.8, size=2)
        self.grip = np.array([-3.0, -3.0])
        self.holding = False; self.raised_steps = 0
        self.tilt = 0.0; self.fell = False; self.occl = 0
        self.t = 0; self.score = 0.0; self.done_ok = False
        self.push_scale = 1.0; self.events = []; self.phase_credit = set()

    def observe(self) -> Dict[str, object]:
        vis = self.occl <= 0
        obj_pos = self.grip.copy() if self.holding else self.obj
        return {
            "obj": (obj_pos.copy() if vis else None),
            "goal": self.goal.copy(),
            "grip": self.grip.copy(),
            "grip_meas_open": float(1.0 if not self.holding else 0.15) + self.rng.normal(0, 0.03),
            "tilt_obs": float(min(1.0, self.tilt + self.rng.normal(0, 0.06))),
            "fell": self.fell,
            "occl": self.occl > 0,
        }

    def step(self, act: np.ndarray, speed: float, close: bool, getup: bool = False) -> None:
        if self.done_ok or self.t >= self.max_steps:
            return
        if self.fell:
            if getup:                      # 起身宏：成功率 0.7，耗时 12 步
                if self.rng.random() < 0.7:
                    self.fell = False; self.tilt = 0.15
                self.t += 12
            else:
                self.t = self.max_steps    # 无跌倒恢复 → 回合立即终止（失败）
            return
        speed = float(np.clip(speed, 0.0, 1.0))
        self.grip = np.clip(self.grip + np.clip(act, -1, 1) * 0.5 * speed, -3.2, 3.2)

        # ---- 主链推进 ----
        if not self.holding:
            d = float(np.linalg.norm(self.grip - self.obj))
            if close and d < CONTACT_R:
                p_succ = float(np.clip(0.95 - 0.40 * speed - 0.30 * self.tilt, 0.15, 0.95))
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

        # ---- 扰动过程（“干扰物 / 人为干扰”泛化维度的机制代理）----
        if self.rng.random() < self.p_perturb:
            u = self.rng.random()
            if u < 0.40:                                    # 干扰物/人碰目标物
                if self.holding:
                    if self.rng.random() < 0.5 + 0.4 * speed:   # 握持越快越易被撞脱
                        self.holding = False
                        self.obj = self.grip + self.rng.normal(0, 0.3, size=2)
                        self.events.append((self.t, "OBJ_KNOCK", 1.0))
                else:
                    delta = self.rng.normal(0, 1.2, size=2)
                    self.obj = self.obj + delta
                    self.events.append((self.t, "OBJ_MOVED", float(np.linalg.norm(delta))))
            elif u < 0.75:                                  # 人为推撞 → 倾斜/跌倒
                inc = self.rng.uniform(0.20, 0.45) * self.push_scale
                self.tilt += inc
                self.events.append((self.t, "PUSH", inc))
                if self.tilt >= 1.0:
                    self.fell = True
                    if self.holding:
                        self.holding = False
                        self.obj = self.grip + self.rng.normal(0, 0.3, size=2)
                    self.events.append((self.t, "FALL", self.tilt))
            else:                                           # 视觉遮挡
                self.occl = 8
                self.events.append((self.t, "OCCL", 8.0))

        # ---- 内生动力学与计分 ----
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

# ================= 2. 扰动检测器（只用观测，不用真值） =================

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
    events: List[Tuple[int, str, float]] = field(default_factory=list)

    def reset(self, obs: Dict[str, object]) -> None:
        self.anchor = obs["obj"].copy() if obs["obj"] is not None else np.zeros(2)
        self.last_act = np.zeros(2); self.pending = 0
        self.tilt_ema = float(obs["tilt_obs"]); self.push_latch = False
        self.closed_run = 0; self.events = []

    def update(self, t: int, obs: Dict[str, object], act: np.ndarray,
               close_cmd: bool) -> List[Tuple[str, float]]:
        out: List[Tuple[str, float]] = []
        if obs["obj"] is not None:                    # (a) 目标位移：两帧确认 + 速度外推
            expected = self.anchor + self.last_act * 0.5
            jump = float(np.linalg.norm(obs["obj"] - expected))
            self.pending = self.pending + 1 if jump > self.jump_thresh else 0
            if self.pending >= 2:
                out.append(("OBJ_MOVED", jump)); self.events.append((t, "OBJ_MOVED", jump))
                self.anchor = obs["obj"].copy(); self.pending = 0
            else:
                self.anchor = 0.5 * self.anchor + 0.5 * obs["obj"]
        if obs["occl"]:                               # (b) 遮挡起始
            out.append(("OCCL", 1.0)); self.events.append((t, "OCCL", 1.0))
        self.tilt_ema = 0.8 * self.tilt_ema + 0.2 * obs["tilt_obs"]   # (c) 推撞/跌倒
        if obs["tilt_obs"] > 0.9:
            out.append(("FALL", 1.0)); self.events.append((t, "FALL", 1.0))
        elif (not self.push_latch) and self.tilt_ema > self.tilt_on:
            self.push_latch = True
            out.append(("PUSH", self.tilt_ema)); self.events.append((t, "PUSH", self.tilt_ema))
        elif self.push_latch and self.tilt_ema < self.tilt_off:
            self.push_latch = False
        self.closed_run = self.closed_run + 1 if close_cmd else 0     # (d) 掉落：cmd 闭合但 meas 开
        if self.closed_run >= 3 and obs["grip_meas_open"] > 0.7:
            out.append(("DROPPED", 1.0)); self.events.append((t, "DROPPED", 1.0))
            self.closed_run = 0
        self.last_act = act
        return out

# ================= 3. 接触质量验证器（从带噪日志拟合 GRASP_FAIL 概率） =================

class Verifier:
    """只建模接触段失败概率 P(GRASP_FAIL | speed, tilt)；非接触段不使用（避免存活偏差）。"""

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
    """best-of-N：接触段对候选速度档位按 -P(GRASP_FAIL) 择优。"""
    if verifier is None or np.allclose(verifier.w, 0.0):
        return 1.0
    best_s, best_v = -1e9, 1.0
    for v in SPEED_CHOICES:
        f = Verifier.features(v, tilt)
        s = -verifier.p_bad(f)
        if s > best_s:
            best_s, best_v = s, v
    return best_v

# ================= 4. PARD 控制器（显式相位机 + 恢复子自动机 + 门控） =================

@dataclass
class Config:
    use_detector: bool = False
    use_verify: bool = False
    use_gate: bool = False
    use_getup: bool = False
    seed: int = 0

def run_episode(env: Env, cfg: Config, verifier: Optional[Verifier] = None) -> Dict[str, object]:
    det = Detector()
    obs = env.observe(); det.reset(obs)
    phase = "approach"          # approach / grasp_wait / lift / transport / place / done
    mode = "main"               # main / re_perceive / stabilize
    mode_left = 0
    blind_left = -1
    lift_left = -1
    occl_coast = 0
    last_act = np.zeros(2)
    while env.t < env.max_steps and not env.done_ok and not env.fell:
        evs = det.update(env.t, obs, last_act,
                         phase in ("grasp_wait", "lift", "transport")) if cfg.use_detector else []
        types = {e[0] for e in evs}
        if obs["obj"] is not None:
            det.anchor = obs["obj"].copy()

        # ---- 恢复子自动机（事件驱动转移，仅回滚受影响链段）----
        if cfg.use_detector:
            if "FALL" in types:
                if cfg.use_getup:
                    env.step(np.zeros(2), 0.0, False, True)   # 起身宏（12 步，p=0.7）
                    obs = env.observe()
                    if env.fell:
                        break
                    mode, mode_left = "stabilize", 6          # 起身后先稳一拍
                    continue
                break                                         # 无跌倒恢复：失败终止
            if "PUSH" in types and mode == "main":
                mode, mode_left = "stabilize", 6
            elif ("OBJ_MOVED" in types or "DROPPED" in types) and mode == "main":
                phase = "approach"
                blind_left = -1; lift_left = -1
                if "DROPPED" in types:
                    mode, mode_left = "re_perceive", 2

        tilt_now = det.tilt_ema if cfg.use_detector else float(obs["tilt_obs"])

        # ---- 姿态稳定门控（人形 pivot/lower_body 通道）----
        speed = 1.0
        if cfg.use_gate and (mode == "stabilize" or tilt_now > 0.22):
            env.push_scale = 0.65                             # 加宽支撑、放低重心
            speed = 0.35 if (mode == "stabilize" or tilt_now > 0.4) else 0.6
        elif mode == "stabilize":
            speed = 0.35

        act = np.zeros(2)
        close = False
        holding_believed = obs["grip_meas_open"] < 0.5

        if mode == "re_perceive":            # 停 2 步重新锚定目标
            mode_left -= 1
            if mode_left <= 0 and obs["obj"] is not None:
                det.anchor = obs["obj"].copy()
                mode = "main"
            env.step(np.zeros(2), 0.0, False)
            last_act = np.zeros(2)
            obs = env.observe()
            continue

        # ---- 主链相位机 ----
        if phase == "approach":
            if obs["obj"] is None:           # 遮挡：沿上一速度滑行 ≤6 步，然后暂停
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
            if d_obj > CONTACT_R:            # 过冲/目标被碰移 → 微调回接触半径
                if obs["obj"] is not None:
                    act = (det.anchor - obs["grip"]) / max(d_obj, 1e-6)
                    speed = min(speed, 0.3)
            elif phase == "grasp_wait":
                if cfg.use_verify:
                    speed = min(speed, pick_contact_speed(tilt_now, verifier))
                if holding_believed:
                    phase = "lift"; lift_left = LIFT_STEPS
            else:                            # 盲计时（found34 pre-fix 教训）
                blind_left -= 1
                if blind_left <= 0:
                    phase = "lift"; lift_left = LIFT_STEPS
        elif phase == "lift":
            close = True
            lift_left -= 1
            if cfg.use_detector and not holding_believed:
                phase = "approach"           # 接触验证失败 → 重抓
            elif lift_left <= 0:
                phase = "transport"
        elif phase == "transport":
            close = True
            if cfg.use_detector and not holding_believed:
                phase = "approach"           # 搬运中掉落 → 回滚到重抓
            else:
                d_goal = float(np.linalg.norm(obs["grip"] - obs["goal"]))
                if d_goal < 0.35:
                    phase = "place"
                else:
                    act = (obs["goal"] - obs["grip"]) / max(d_goal, 1e-6)
                    if d_goal < 0.8:
                        speed = min(speed, 0.6)
        elif phase == "place":
            close = False                    # 松爪（env 判定是否 done）
            if obs["grip_meas_open"] > 0.5:  # 已松开
                d_goal = float(np.linalg.norm(obs["grip"] - obs["goal"]))
                phase = "done" if d_goal < 0.35 else "approach"   # 放偏 → 重来
        else:                                # done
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
        "det_events": det.events,
        "true_events": env.events,
    }

# ================= 5. 接触质量验证器训练（只在接触段采样，避免存活偏差） =================

def train_verifier(p_perturb: float = 0.2, n_eps: int = 40, seed: int = 123) -> Verifier:
    X: List[np.ndarray] = []
    y: List[float] = []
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
                    t0 = env.t           # GRASP_FAIL 记录在 t 自增前
                    env.step(act, speed, close)
                    fail = any(ty == "GRASP_FAIL" and tt == t0 for (tt, ty, _) in env.events)
                    X.append(Verifier.features(speed, det.tilt_ema))
                    y.append(1.0 if fail else 0.0)
                    last_act = act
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

# ================= 6. 实验网格 + 检测器指标 =================

def eval_config(cfg: Config, p: float, verifier: Optional[Verifier], n_eps: int = 200) -> Dict[str, float]:
    rs = []
    for ep in range(n_eps):
        env = Env(rng=np.random.default_rng(10_000 + 97 * ep), p_perturb=p)
        env.reset()
        rs.append(run_episode(env, cfg, verifier))
    return {
        "sr": float(np.mean([r["success"] for r in rs])),
        "score": float(np.mean([r["score"] for r in rs])),
        "fall": float(np.mean([r["fell"] for r in rs])),
        "steps": float(np.mean([r["steps"] for r in rs])),
    }

def detection_metrics(verifier: Optional[Verifier], p: float = 0.30, n_eps: int = 50) -> Tuple[float, float]:
    """检测事件与真值事件按类型映射后在 ±3 步窗口内一对一匹配。
    PUSH/OCCL 真值事件先做“爆发合并”（≤6 步内同型连续事件视为一次），与检测器的
    去抖（latch）口径对齐，否则召回被系统性低估。"""
    mapping = {"OBJ_MOVED": {"OBJ_MOVED", "OBJ_KNOCK"}, "DROPPED": {"OBJ_KNOCK"},
               "PUSH": {"PUSH"}, "FALL": {"FALL"}, "OCCL": {"OCCL"}}

    def burst(events: List[Tuple[int, str, float]]) -> List[Tuple[int, str, float]]:
        out: List[Tuple[int, str, float]] = []
        for (t, ty, v) in events:
            if ty in ("PUSH", "OCCL") and out and out[-1][1] == ty and t - out[-1][0] <= 6:
                continue
            out.append((t, ty, v))
        return out

    tp = fp = fn = 0
    for ep in range(n_eps):
        env = Env(rng=np.random.default_rng(10_000 + 97 * ep), p_perturb=p)
        env.reset()
        r = run_episode(env, Config(use_detector=True, use_verify=True,
                                    use_gate=True, use_getup=True), verifier)
        det_ev = r["det_events"]; true_ev = burst(r["true_events"])
        used = [False] * len(det_ev)
        for (t, ty, _) in true_ev:
            ok = False
            for j, (t2, ty2, _) in enumerate(det_ev):
                if (not used[j]) and ty2 in mapping and ty in mapping[ty2] and abs(t2 - t) <= 3:
                    used[j] = True; ok = True
                    break
            tp += ok
            fn += (not ok)
        fp += (len(det_ev) - sum(used))
    prec = tp / max(1, tp + fp)
    rec = tp / max(1, tp + fn)
    return prec, rec

def main() -> None:
    print("=" * 78)
    print("[0] 校准自检（found34 审计教训：命令域/阈值错配 → 监督器失效）")
    cmds = np.concatenate([np.random.default_rng(0).normal(1.4, 0.35, 300),
                           np.random.default_rng(1).normal(4.1, 0.35, 300)])
    supplied = 0.5
    lo, hi = np.percentile(cmds, [30, 70])
    tm = (lo + hi) / 2
    print(f"    观测命令域 p30/p70 = {lo:.2f}/{hi:.2f}，2-means 阈值 ≈ {tm:.2f}，"
          f"出厂阈值 = {supplied:.2f} → 判定『监督器疑似失效』: {tm > supplied * 3}")
    print()

    print("[1] 接触质量验证器训练（40 回合带噪日志，仅接触段采样；特征=[1,speed,tilt,speed*tilt]）")
    ver = train_verifier()
    print(f"    w = {np.round(ver.w, 3)}  → speed 系数为正 = 接触段越快越易失手")
    print()

    print("[2] 扰动率 × 配置（每格 200 回合；成功率 / 平均步骤分 / 跌倒率）")
    cfgs = [
        ("B1 端到端贪心(盲计时,无检测)", Config()),
        ("B2 +检测+恢复子自动机", Config(use_detector=True)),
        ("B3 +接触质量 best-of-4", Config(use_detector=True, use_verify=True)),
        ("B4 +稳定门控+跌倒恢复(PARD)", Config(use_detector=True, use_verify=True,
                                               use_gate=True, use_getup=True)),
    ]
    print("    " + f"{'配置':<28s}" + "".join(f"| p={p:<4.2f}         " for p in (0.0, 0.15, 0.30)))
    for name, cfg in cfgs:
        cells = []
        for p in (0.0, 0.15, 0.30):
            m = eval_config(cfg, p, ver)
            cells.append(f"{m['sr']:5.0%}/{m['score']:5.1f}/{m['fall']:4.0%}")
        print(f"    {name:<28s}" + "".join(f"| {c}     " for c in cells))
    print("    （步骤分满 100；B1 无跌倒恢复 → 跌倒即失败终止）")
    print()

    print("[3] 扰动检测器质量（B4，p=0.30，50 回合，±3 步窗口一对一匹配）")
    prec, rec = detection_metrics(ver)
    print(f"    P ≈ {prec:.2f}   R ≈ {rec:.2f}")
    print("=" * 78)

if __name__ == "__main__":
    main()
