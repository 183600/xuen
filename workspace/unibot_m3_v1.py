#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""M3-PARD v1 — Modular Multimodal Fusion + PARD-Stack (UniBot-V1 synthetic self-check)

本轮灵感词：模块化设计 / 多模态融合。
四段自检（全部为合成环境 / 机制级验证，非真机结果）：
  [1] 融合层：早期拼接 vs 固定晚融合 vs 可靠性门控融合（缺失/噪声/偏置/遮挡）
  [2] 事件检测微基准：单模态阈值/EMA vs 跨模态一致性检测（噪声+干扰物下）
  [3] 端到端：单体早期融合 vs 模块化固定融合+PARD vs 全量 M3（门控融合+跨模态检测）
  [4] 模块化多任务：32 任务共享底座 vs 每任务独立头 vs 共享底座+低秩任务模块
"""
from __future__ import annotations
import numpy as np
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

PHASE_CREDIT = {"approach": 10, "grasp": 30, "lift": 15, "transport": 20, "place": 25}
CONTACT_R = 0.25
LIFT_STEPS = 6


# ================= 1. 融合层估计误差（线性高斯机制模型） =================
def fusion_benchmark(seed: int = 0, n_seq: int = 400, T: int = 5) -> None:
    rng = np.random.default_rng(seed)
    base_sig = {"V": 0.08, "P": 0.04, "L": 0.20}
    mods = "VPL"

    # 早期拼接：在干净数据上训练的固定线性融合（缺少可用性 mask / 可靠性）
    S_tr = rng.normal(0, 1, size=(4000, 2))
    X_tr = np.concatenate([S_tr + rng.normal(0, base_sig[m], size=(4000, 2)) for m in mods], axis=1)
    W_concat = np.linalg.solve(X_tr.T @ X_tr + 1e-3 * np.eye(6), X_tr.T @ S_tr)

    conds = [
        ("clean", {}, set(), {}),
        ("V_missing", {}, {"V"}, {}),
        ("V_noise_x5", {"V": 5.0}, set(), {}),
        ("P_noise_x5", {"P": 5.0}, set(), {}),
        ("V_bias", {"V": 2.0}, set(), {"V": np.array([0.8, -0.6])}),
        ("V_missing+P_noise", {"P": 4.0}, {"V"}, {}),
    ]
    print("[1] 融合层 MSE（序列长 T=5；每格 400 条；低=好）")
    print(f"    {'条件':<20s}{'early_concat':>14s}{'fixed_avg':>12s}{'reliability_gated':>20s}{'oracle_var':>12s}")
    for name, scale, missing, bias in conds:
        errs = {k: [] for k in ["concat", "eq", "gated", "oracle"]}
        for _ in range(n_seq):
            s = rng.normal(0, 1, size=(1, 2))
            obs = {}
            for m in mods:
                sig = base_sig[m] * scale.get(m, 1.0)
                obs[m] = s + rng.normal(0, sig, size=(T, 2)) + bias.get(m, 0.0)
            feat = np.concatenate([obs[m] if m not in missing else np.zeros((T, 2)) for m in mods], axis=1)
            errs["concat"].append(np.mean(((feat @ W_concat).mean(0) - s[0]) ** 2))
            avail = [m for m in mods if m not in missing]
            means = {m: obs[m].mean(0) for m in avail}
            if avail:
                eq = np.mean([means[m] for m in avail], axis=0)
                med = np.median(np.stack([means[m] for m in avail]), axis=0)
                w = {}
                for m in avail:
                    r2 = max(float(np.mean((obs[m] - med) ** 2)), 1e-4)
                    w[m] = 1.0 / r2
                wsum = sum(w.values())
                gated = sum(w[m] * means[m] for m in avail) / wsum
                w2 = {m: 1.0 / ((base_sig[m] * scale.get(m, 1.0)) ** 2) for m in avail}
                ws = sum(w2.values())
                oracle = sum(w2[m] * means[m] for m in avail) / ws
            else:
                eq = gated = oracle = np.zeros(2)
            errs["eq"].append(np.mean((eq - s[0]) ** 2))
            errs["gated"].append(np.mean((gated - s[0]) ** 2))
            errs["oracle"].append(np.mean((oracle - s[0]) ** 2))
        print(f"    {name:<20s}{np.mean(errs['concat']):14.4f}{np.mean(errs['eq']):12.4f}"
              f"{np.mean(errs['gated']):20.4f}{np.mean(errs['oracle']):12.4f}")
    print()


# ================= 2. 事件检测器（单模态 vs 跨模态一致性） =================
@dataclass
class Detector:
    mode: str = "single"
    anchor: np.ndarray = field(default_factory=lambda: np.zeros(2))
    last_act: np.ndarray = field(default_factory=lambda: np.zeros(2))
    pending: int = 0
    tilt_ema: float = 0.0
    push_latch: bool = False
    closed_run: int = 0
    events: List[Tuple[int, str, float]] = field(default_factory=list)
    prev_occl: bool = False
    cusum: float = 0.0
    vis_var: float = 0.10 ** 2
    miss_run: int = 0

    def reset(self, obs: Dict[str, object]) -> None:
        self.anchor = obs["vis"].copy() if obs["vis"] is not None else obs["grip"].copy()
        self.last_act = np.zeros(2)
        self.pending = 0
        self.tilt_ema = float(obs["tilt"])
        self.push_latch = False
        self.closed_run = 0
        self.events = []
        self.prev_occl = False
        self.cusum = 0.0
        self.vis_var = 0.10 ** 2
        self.miss_run = 0

    def update(self, t: int, obs: Dict[str, object], act: np.ndarray,
               close_cmd: bool, holding_believed: bool) -> List[Tuple[str, float]]:
        out: List[Tuple[str, float]] = []
        vis = obs["vis"]
        grip = obs["grip"]
        grip_open = obs["grip_open"]
        tilt = float(obs["tilt"])

        if self.mode == "single":
            if vis is not None:
                expected = self.anchor + self.last_act * 0.5
                jump = float(np.linalg.norm(vis - expected))
                self.pending = self.pending + 1 if jump > 0.6 else 0
                if self.pending >= 2:
                    out.append(("OBJ_MOVED", jump)); self.events.append((t, "OBJ_MOVED", jump))
                    self.anchor = vis.copy(); self.pending = 0
                else:
                    self.anchor = 0.5 * self.anchor + 0.5 * vis
            if obs["occl"] and not self.prev_occl:
                out.append(("OCCL", 1.0)); self.events.append((t, "OCCL", 1.0))
            self.prev_occl = bool(obs["occl"])
            self.tilt_ema = 0.8 * self.tilt_ema + 0.2 * tilt
            if tilt > 0.9:
                out.append(("FALL", 1.0)); self.events.append((t, "FALL", 1.0))
            elif (not self.push_latch) and self.tilt_ema > 0.40:
                self.push_latch = True
                out.append(("PUSH", self.tilt_ema)); self.events.append((t, "PUSH", self.tilt_ema))
            elif self.push_latch and self.tilt_ema < 0.25:
                self.push_latch = False
        else:
            if vis is None:
                self.miss_run += 1
                self.pending = 0
            else:
                self.miss_run = 0
                if holding_believed:
                    jump = float(np.linalg.norm(vis - grip))
                    if jump > 0.8 and grip_open > 0.7:
                        out.append(("DROPPED", jump)); self.events.append((t, "DROPPED", jump))
                        self.anchor = vis.copy()
                    elif jump > max(0.45, 3.0 * np.sqrt(self.vis_var)):
                        self.pending += 1
                        if self.pending >= 2:
                            out.append(("OBJ_MOVED", jump)); self.events.append((t, "OBJ_MOVED", jump))
                            self.anchor = vis.copy(); self.pending = 0
                    else:
                        self.pending = 0
                    self.vis_var = 0.92 * self.vis_var + 0.08 * min(jump, 0.5) ** 2
                else:
                    jump = float(np.linalg.norm(vis - self.anchor))
                    scale = max(np.sqrt(self.vis_var), 0.10)
                    th = max(0.45, 2.5 * scale)
                    if jump > th:
                        self.pending += 1
                    else:
                        self.pending = 0
                        self.anchor = 0.6 * self.anchor + 0.4 * vis
                    if self.pending >= 2:
                        out.append(("OBJ_MOVED", jump)); self.events.append((t, "OBJ_MOVED", jump))
                        self.anchor = vis.copy(); self.pending = 0
                    self.vis_var = 0.92 * self.vis_var + 0.08 * min(jump, 0.5) ** 2
            if obs["occl"] and not self.prev_occl:
                out.append(("OCCL", 1.0)); self.events.append((t, "OCCL", 1.0))
            self.prev_occl = bool(obs["occl"])
            # tilt CUSUM：短促推撞的一阶变化检测，替代慢 EMA
            self.cusum = max(0.0, self.cusum + (tilt - 0.28) - 0.10)
            if tilt > 0.9:
                out.append(("FALL", 1.0)); self.events.append((t, "FALL", 1.0))
            if (not self.push_latch) and (self.cusum > 0.55 or tilt > 0.55):
                self.push_latch = True
                v = max(tilt, self.cusum)
                out.append(("PUSH", v)); self.events.append((t, "PUSH", v))
            if self.push_latch and tilt < 0.22 and self.cusum < 0.15:
                self.push_latch = False; self.cusum = 0.0
            self.tilt_ema = 0.85 * self.tilt_ema + 0.15 * tilt

        self.closed_run = self.closed_run + 1 if close_cmd else 0
        if self.closed_run >= 3 and grip_open > 0.7:
            out.append(("DROPPED", 1.0)); self.events.append((t, "DROPPED", 1.0))
            self.closed_run = 0
        self.last_act = act
        return out


def _event_stream(rng: np.random.Generator, mode: str, steps: int = 140,
                  vis_noise: float = 0.20, distractor_p: float = 0.08,
                  holding: bool = False, draw_holder: List[float] = None
                  ) -> Tuple[List[Tuple[int, str, float]], List[Tuple[int, str, float]]]:
    obj = rng.uniform(-2, 2, size=2)
    grip = rng.uniform(-2, 2, size=2)
    tilt = 0.0
    occl = 0
    det = Detector(mode)

    def observe() -> Dict[str, object]:
        true_obj = grip.copy() if holding else obj.copy()
        vis = true_obj + rng.normal(0, vis_noise, size=2)
        if rng.random() < distractor_p:
            vis = vis + rng.normal(0, 1.2, size=2)
        if occl > 0:
            vis = None
        return {
            "vis": vis,
            "grip": grip + rng.normal(0, 0.02, size=2),
            "grip_open": float((0.15 if holding else 1.0) + rng.normal(0, 0.03)),
            "tilt": float(min(1.0, max(0.0, tilt + rng.normal(0, 0.05)))),
            "occl": occl > 0,
        }

    det.reset(observe())
    true_ev: List[Tuple[int, str, float]] = []
    det_ev: List[Tuple[int, str, float]] = []
    cooldown = 0
    theta = rng.uniform(0, 2 * np.pi)
    speed = rng.uniform(0.3, 0.8)
    for t in range(steps):
        if cooldown <= 0 and rng.random() < 0.055:
            et = str(rng.choice(["OBJ_MOVED", "PUSH", "OCCL"]))
            if et == "OBJ_MOVED" and not holding:
                delta = rng.normal(0, 1.3, size=2)
                obj = obj + delta
                true_ev.append((t, "OBJ_MOVED", float(np.linalg.norm(delta))))
                cooldown = 14
            elif et == "PUSH":
                inc = rng.uniform(0.45, 0.65)
                tilt += inc
                true_ev.append((t, "PUSH", inc))
                cooldown = 14
            elif et == "OCCL":
                occl = 8
                true_ev.append((t, "OCCL", 8.0))
                cooldown = 14
        cooldown -= 1
        obs = observe()
        theta += 0.12
        act = np.array([np.cos(theta), np.sin(theta)]) * speed
        if rng.random() < 0.1:
            act = -act
        evs = det.update(t, obs, act, False, bool(obs["grip_open"] < 0.5))
        det_ev.extend([(t, ty, v) for (ty, v) in evs])
        grip = np.clip(grip + act * 0.5, -3.2, 3.2)
        if holding:
            obj = grip.copy()
        tilt = max(0.0, tilt - 0.06)
        if occl > 0:
            occl -= 1
    return true_ev, det_ev


def detection_benchmark(n_eps: int = 100) -> None:
    mapping = {"OBJ_MOVED": {"OBJ_MOVED", "OBJ_KNOCK"}, "DROPPED": {"OBJ_KNOCK"},
               "PUSH": {"PUSH"}, "FALL": {"FALL"}, "OCCL": {"OCCL"}}
    print("[2] 事件检测微基准（140 步/回合，100 回合；单模态阈值/EMA vs 跨模态一致性）")
    print(f"    {'条件':<28s}{'检测器':<12s}{'P':>6s}{'R':>6s}{'F1':>6s}{'mean_delay':>12s}")
    for cname, vn, dp in [("clean (σv=0.10)", 0.10, 0.03), ("noisy (σv=0.20, cls=0.08)", 0.20, 0.08)]:
        for mode in ["single", "crossmodal"]:
            tp = fp = fn = 0
            delays: List[int] = []
            for ep in range(n_eps):
                rng = np.random.default_rng(500 + ep)
                holding = bool(rng.random() < 0.5)
                tru, det = _event_stream(rng, mode, steps=140, vis_noise=vn,
                                         distractor_p=dp, holding=holding)
                used = [False] * len(det)
                for t, ty, _ in tru:
                    best = None; bd = 999
                    for j, (t2, ty2, _) in enumerate(det):
                        if (not used[j]) and ty2 in mapping and ty in mapping[ty2] and abs(t2 - t) <= 4:
                            if abs(t2 - t) < bd:
                                bd = abs(t2 - t); best = j
                    if best is not None:
                        used[best] = True; tp += 1; delays.append(bd)
                    else:
                        fn += 1
                fp += len(det) - sum(used)
            P = tp / max(1, tp + fp); R = tp / max(1, tp + fn)
            F1 = 2 * P * R / max(1e-9, P + R)
            print(f"    {cname:<28s}{mode:<12s}{P:6.2f}{R:6.2f}{F1:6.2f}{np.mean(delays) if delays else 0:12.2f}")
    print()


# ================= 3. 端到端合成桌面任务（含多模态观测与恢复） =================
@dataclass
class Env:
    rng: np.random.Generator
    p_perturb: float
    scenario: str = "base"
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
    events: List[Tuple[int, str, float]] = field(default_factory=list)
    phase_credit: set = field(default_factory=set)
    vis_noise: float = 0.10
    distractor_p: float = 0.0
    occl_len: int = 8
    push_w: float = 0.35
    occl_w: float = 0.25
    obj_knock_w: float = 0.40
    vis_outlier: Optional[np.ndarray] = None

    def reset(self) -> None:
        if self.scenario == "pos_shift":
            self.obj = self.rng.uniform(-2.9, 0.4, size=2)
        else:
            self.obj = self.rng.uniform(-2.5, 0.0, size=2)
        self.goal = self.rng.uniform(1.5, 2.8, size=2)
        self.grip = np.array([-3.0, -3.0])
        self.holding = False; self.raised_steps = 0
        self.tilt = 0.0; self.fell = False; self.occl = 0
        self.t = 0; self.score = 0.0; self.done_ok = False
        self.push_scale = 1.0; self.events = []; self.phase_credit = set()
        self.vis_noise = 0.10; self.distractor_p = 0.0; self.occl_len = 8
        self.push_w, self.occl_w, self.obj_knock_w = 0.35, 0.25, 0.40
        if self.scenario == "occluder":
            self.occl_len = 12; self.occl_w = 0.45; self.push_w = 0.25; self.obj_knock_w = 0.30
        elif self.scenario == "background":
            self.vis_noise = 0.20; self.distractor_p = 0.10
        elif self.scenario == "unseen":
            self.vis_noise = 0.30; self.distractor_p = 0.18
        elif self.scenario == "human":
            self.push_w = 0.60; self.occl_w = 0.20; self.obj_knock_w = 0.20
        self.vis_outlier = None

    def observe(self) -> Dict[str, object]:
        vis_ok = self.occl <= 0
        true_obj = self.grip.copy() if self.holding else self.obj.copy()
        outlier = None
        if self.distractor_p > 0 and self.rng.random() < self.distractor_p:
            outlier = self.rng.normal(0, 0.9, size=2)
            if self.rng.random() < 0.5:
                self.vis_outlier = outlier
        if self.vis_outlier is not None:
            outlier = self.vis_outlier
            if self.rng.random() < 0.55:
                self.vis_outlier = None
        vis = true_obj + self.rng.normal(0, self.vis_noise, size=2)
        if outlier is not None:
            vis = vis + outlier
        return {
            "vis": (vis if vis_ok else None),
            "goal": self.goal.copy(),
            "grip": self.grip.copy() + self.rng.normal(0, 0.02, size=2),
            "grip_open": float((1.0 if not self.holding else 0.15) + self.rng.normal(0, 0.03)),
            "tilt": float(min(1.0, self.tilt + self.rng.normal(0, 0.05))),
            "occl": self.occl > 0,
        }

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
        if self.rng.random() < self.p_perturb:
            u = self.rng.random()
            p_push = self.push_w
            p_occl = self.push_w + self.occl_w
            if u < self.obj_knock_w:
                if self.holding:
                    if self.rng.random() < 0.5 + 0.4 * speed:
                        self.holding = False
                        self.obj = self.grip + self.rng.normal(0, 0.3, size=2)
                        self.events.append((self.t, "OBJ_KNOCK", 1.0))
                else:
                    delta = self.rng.normal(0, 1.2, size=2)
                    self.obj = self.obj + delta
                    self.events.append((self.t, "OBJ_MOVED", float(np.linalg.norm(delta))))
            elif u < p_occl:
                inc = self.rng.uniform(0.20, 0.45) * self.push_scale
                self.tilt += inc
                self.events.append((self.t, "PUSH", inc))
                if self.tilt >= 1.0:
                    self.fell = True
                    if self.holding:
                        self.holding = False
                        self.obj = self.grip + self.rng.normal(0, 0.3, size=2)
                    self.events.append((self.t, "FALL", self.tilt))
            else:
                if self.occl <= 0:
                    self.events.append((self.t, "OCCL", float(self.occl_len)))
                self.occl = self.occl_len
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


class Estimator:
    """融合模块：concat / fixed（模块分离+固定晚融合）/ gated（可靠性门控）。"""
    def __init__(self, mode: str = "concat") -> None:
        self.mode = mode
        self.est: Optional[np.ndarray] = None
        self.anchor: Optional[np.ndarray] = None
        self.var_v = 0.10 ** 2
        self.var_a = 0.05 ** 2
        self.pending = 0
        self.miss_run = 0

    def reset(self, obs: Dict[str, object]) -> None:
        v = obs["vis"]
        self.est = v.copy() if v is not None else obs["grip"].copy()
        self.anchor = self.est.copy()
        self.var_v = 0.10 ** 2; self.var_a = 0.05 ** 2
        self.pending = 0; self.miss_run = 0

    def reanchor(self, obs: Dict[str, object]) -> None:
        v = obs["vis"]
        if v is not None:
            self.est = v.copy(); self.anchor = v.copy()
            self.var_v = 0.10 ** 2; self.pending = 0

    def update(self, obs: Dict[str, object], last_act: np.ndarray,
               holding_believed: bool) -> np.ndarray:
        vis = obs["vis"]; grip = obs["grip"]
        if self.mode == "concat":
            if vis is not None:
                self.est = vis.copy() if self.est is None else 0.5 * self.est + 0.5 * vis
                self.anchor = self.est.copy()
            elif self.est is None:
                self.est = grip.copy()
            return self.est
        if self.mode == "fixed":
            if holding_believed:
                self.est = (0.55 * grip + 0.45 * vis) if vis is not None else grip.copy()
            else:
                self.est = (0.55 * vis + 0.45 * self.anchor) if vis is not None else self.anchor.copy()
            self.anchor = 0.7 * self.anchor + 0.3 * self.est
            return self.est
        # gated
        if holding_believed:
            self.est = grip.copy(); self.anchor = grip.copy(); self.var_a = 0.02 ** 2
            if vis is not None:
                r2 = float(np.mean((vis - grip) ** 2))
                self.var_v = 0.9 * self.var_v + 0.1 * min(r2, 1.0)
            self.miss_run = 0
            return self.est
        if vis is None:
            self.var_a = min(self.var_a + 0.12 ** 2, 0.6 ** 2)
            self.pending = 0; self.miss_run += 1
            self.est = self.anchor.copy()
            return self.est
        self.miss_run = 0
        r = vis - self.anchor
        r2 = float(np.mean(r ** 2))
        scale = np.sqrt(self.var_v + self.var_a)
        if np.linalg.norm(r) > 3.0 * max(scale, 0.12):
            self.pending += 1
            if self.pending < 2:
                self.var_a = min(self.var_a + 0.005 ** 2, 0.3 ** 2)
                self.est = self.anchor.copy()
                return self.est
            self.pending = 0
            self.anchor = vis.copy(); self.est = vis.copy()
            self.var_v = min(self.var_v * 1.5, 0.6 ** 2); self.var_a = 0.08 ** 2
            return self.est
        self.pending = 0
        self.var_v = 0.9 * self.var_v + 0.1 * min(r2, 0.5 ** 2)
        wv = 1.0 / max(self.var_v, 1e-4)
        wa = 1.0 / max(self.var_a, 1e-4)
        self.est = (wv * vis + wa * self.anchor) / (wv + wa)
        self.anchor = self.est.copy()
        self.var_a = max(1.0 / (wv + wa), 1e-4) + 0.06 ** 2
        return self.est


@dataclass
class Config:
    estimator: str = "concat"
    use_detector: bool = False
    detector: str = "single"
    use_gate: bool = False
    use_getup: bool = False


def run_episode(env: Env, cfg: Config) -> Dict[str, object]:
    est = Estimator(cfg.estimator)
    det = Detector(cfg.detector)
    obs = env.observe()
    est.reset(obs); det.reset(obs)
    phase = "approach"; mode = "main"; mode_left = 0
    blind_left = -1; lift_left = -1; occl_coast = 0
    last_act = np.zeros(2)
    while env.t < env.max_steps and not env.done_ok and not env.fell:
        holding_believed = obs["grip_open"] < 0.5
        est_pos = est.update(obs, last_act, holding_believed)
        evs = det.update(env.t, obs, last_act,
                         phase in ("grasp_wait", "lift", "transport"),
                         holding_believed) if cfg.use_detector else []
        types = {e[0] for e in evs}
        if cfg.use_detector:
            if "FALL" in types:
                if cfg.use_getup:
                    env.step(np.zeros(2), 0.0, False, True)
                    obs = env.observe()
                    if env.fell:
                        break
                    mode, mode_left = "stabilize", 6
                    continue
                break
            if "PUSH" in types and mode == "main":
                mode, mode_left = "stabilize", 6
            elif ("OBJ_MOVED" in types or "DROPPED" in types) and mode == "main":
                phase = "approach"; blind_left = -1; lift_left = -1
                if "DROPPED" in types:
                    mode, mode_left = "re_perceive", 2
                est.reanchor(obs)
                if obs["vis"] is not None:
                    det.anchor = obs["vis"].copy()
        tilt_now = det.tilt_ema if cfg.use_detector else float(obs["tilt"])
        if cfg.use_detector and cfg.detector == "crossmodal":
            tilt_now = max(det.tilt_ema, float(obs["tilt"]) * 0.5)
        speed = 1.0
        if cfg.use_gate and (mode == "stabilize" or tilt_now > 0.22):
            env.push_scale = 0.65
            speed = 0.35 if (mode == "stabilize" or tilt_now > 0.4) else 0.6
        elif mode == "stabilize":
            speed = 0.35
        act = np.zeros(2); close = False
        if mode == "re_perceive":
            mode_left -= 1
            if mode_left <= 0 and obs["vis"] is not None:
                est.reanchor(obs); det.anchor = obs["vis"].copy(); mode = "main"
            env.step(np.zeros(2), 0.0, False)
            last_act = np.zeros(2); obs = env.observe()
            continue
        if phase == "approach":
            if obs["vis"] is None and est.mode == "concat":
                if occl_coast < 6:
                    occl_coast += 1; act = det.last_act
            else:
                occl_coast = 0
                d_obj = float(np.linalg.norm(obs["grip"] - est.est))
                if d_obj > CONTACT_R:
                    step_cap = min(1.0, 0.8 * d_obj / 0.5)
                    act = (est.est - obs["grip"]) / max(d_obj, 1e-6) * step_cap
                else:
                    close = True
                    act = (est.est - obs["grip"]) / max(d_obj, 1e-6)
                    phase = "grasp_wait" if cfg.use_detector else "blind_close"
                    blind_left = 5
        elif phase in ("grasp_wait", "blind_close"):
            close = True
            target = est.est
            d_obj = float(np.linalg.norm(obs["grip"] - target))
            if d_obj > CONTACT_R:
                act = (target - obs["grip"]) / max(d_obj, 1e-6)
                speed = min(speed, 0.3)
            elif phase == "grasp_wait":
                if holding_believed:
                    phase = "lift"; lift_left = LIFT_STEPS
            else:
                blind_left -= 1
                if blind_left <= 0:
                    phase = "lift"; lift_left = LIFT_STEPS
        elif phase == "lift":
            close = True; lift_left -= 1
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
            if obs["grip_open"] > 0.5:
                d_goal = float(np.linalg.norm(obs["grip"] - obs["goal"]))
                phase = "done" if d_goal < 0.35 else "approach"
        else:
            act = np.zeros(2)
        if mode == "stabilize":
            act = np.zeros(2); mode_left -= 1
            if mode_left <= 0:
                mode = "main"
        env.step(act, speed, close)
        last_act = act; obs = env.observe()
    return {"success": env.done_ok, "score": env.score, "steps": env.t,
            "fell": env.fell, "det_events": det.events, "true_events": env.events}


def eval_config(cfg: Config, p: float, n_eps: int = 200, scenario: str = "base",
                seed_base: int = 10_000) -> Dict[str, float]:
    rs = []
    for ep in range(n_eps):
        env = Env(rng=np.random.default_rng(seed_base + 97 * ep),
                  p_perturb=p, scenario=scenario)
        env.reset()
        rs.append(run_episode(env, cfg))
    return {"sr": float(np.mean([r["success"] for r in rs])),
            "score": float(np.mean([r["score"] for r in rs])),
            "fall": float(np.mean([r["fell"] for r in rs])),
            "steps": float(np.mean([r["steps"] for r in rs]))}


# ================= 4. 32 任务模块化多任务回归（共享底座 + 低秩任务模块） =================
def multitask_benchmark(seed: int = 1) -> None:
    rng = np.random.default_rng(seed)
    K, d, r, n_tr, n_te = 32, 24, 4, 40, 400
    w0 = rng.normal(0, 0.5, size=d)
    U_true, _ = np.linalg.qr(rng.normal(0, 1, size=(d, r)))
    alpha = rng.normal(0, 0.7, size=(K, r))
    delta = rng.normal(0, 0.04, size=(K, d))
    W = w0[None, :] + alpha @ U_true.T + delta
    Xtr = [rng.normal(0, 1, size=(n_tr, d)) for _ in range(K)]
    Xte = [rng.normal(0, 1, size=(n_te, d)) for _ in range(K)]
    Ytr = [Xtr[k] @ W[k] + rng.normal(0, 0.2, size=n_tr) for k in range(K)]
    Yte = [Xte[k] @ W[k] + rng.normal(0, 0.2, size=n_te) for k in range(K)]

    def ridge(X: np.ndarray, y: np.ndarray, lam: float = 1.0) -> np.ndarray:
        return np.linalg.solve(X.T @ X + lam * np.eye(X.shape[1]), X.T @ y)

    def mse(Wl: List[np.ndarray]) -> Tuple[float, float, float]:
        ms = [float(np.mean((Xte[k] @ Wl[k] - Yte[k]) ** 2)) for k in range(K)]
        return float(np.mean(ms)), float(np.percentile(ms, 90)), float(np.max(ms))

    Xall = np.concatenate(Xtr, axis=0); Yall = np.concatenate(Ytr)
    w_shared = ridge(Xall, Yall)
    w_task = [ridge(Xtr[k], Ytr[k]) for k in range(K)]
    w_mean = np.mean(w_task, axis=0)
    D = np.stack([w_task[k] - w_mean for k in range(K)], axis=0)
    _, _, Vt = np.linalg.svd(D, full_matrices=False)
    U = Vt[:r].T
    P = d + K * r
    A = np.zeros((P, P)); b = np.zeros(P)
    for k in range(K):
        X = Xtr[k]; Z = X @ U; idx = d + k * r
        Xk = np.zeros((n_tr, P)); Xk[:, :d] = X; Xk[:, idx:idx + r] = Z
        A += Xk.T @ Xk; b += Xk.T @ Ytr[k]
    theta = np.linalg.solve(A + np.eye(P), b)
    wb = theta[:d]
    al = theta[d:].reshape(K, r)
    W_ad = [wb + U @ al[k] for k in range(K)]

    sh = mse([w_shared] * K)
    pt = mse(w_task)
    ad = mse(W_ad)
    print("[4] 32 任务模块化回归（d=24, n_train=40/任务, rank=4；MSE 低=好）")
    print(f"    {'模型':<26s}{'mean MSE':>10s}{'P90 MSE':>10s}{'worst MSE':>10s}{'总参数':>9s}{'单步激活':>9s}")
    print(f"    {'共享底座（单头）':<26s}{sh[0]:10.4f}{sh[1]:10.4f}{sh[2]:10.4f}{d:9d}{d:9d}")
    print(f"    {'每任务独立头':<26s}{pt[0]:10.4f}{pt[1]:10.4f}{pt[2]:10.4f}{K * d:9d}{d:9d}")
    print(f"    {'共享底座+低秩任务模块':<26s}{ad[0]:10.4f}{ad[1]:10.4f}{ad[2]:10.4f}"
          f"{d + d * r + K * r:9d}{d + d * r + r:9d}")
    print()


def main() -> None:
    fusion_benchmark()
    detection_benchmark()
    cfgs = [
        ("C1 单体早期拼接（盲计时无恢复）", Config(estimator="concat")),
        ("C2 模块化固定融合+PARD(单模态)", Config(estimator="fixed", use_detector=True,
                                        detector="single", use_gate=True, use_getup=True)),
        ("C3a 固定融合+跨模态检测", Config(estimator="fixed", use_detector=True,
                                        detector="crossmodal", use_gate=True, use_getup=True)),
        ("C3b 门控融合+单模态检测", Config(estimator="gated", use_detector=True,
                                        detector="single", use_gate=True, use_getup=True)),
        ("C3 全量 M3（门控融合+跨模态检测）", Config(estimator="gated", use_detector=True,
                                         detector="crossmodal", use_gate=True, use_getup=True)),
    ]
    print("[3] 端到端合成桌面任务（每格 200 回合；输出 成功率/平均步骤分/跌倒率；满 100）")
    print("    " + f"{'配置':<30s}" + "".join(f"| p={p:<4.2f}              " for p in (0.0, 0.15, 0.30)))
    for name, cfg in cfgs:
        cells = []
        for p in (0.0, 0.15, 0.30):
            m = eval_config(cfg, p)
            cells.append(f"{m['sr']:5.0%}/{m['score']:5.1f}/{m['fall']:4.0%}")
        print(f"    {name:<30s}" + "".join(f"| {c}         " for c in cells))
    print()
    print("[3b] 五类泛化代理场景（p=0.20，150 回合；输出 成功率/步骤分）")
    print(f"    {'场景':<12s}{'C1 单体':>16s}{'C3 全量M3':>18s}")
    for sc in ["base", "pos_shift", "occluder", "background", "unseen", "human"]:
        vals = []
        for _, cfg in (cfgs[0], cfgs[-1]):
            rs = []
            for ep in range(150):
                env = Env(rng=np.random.default_rng(20_000 + 97 * ep),
                          p_perturb=0.20, scenario=sc)
                env.reset()
                rs.append(run_episode(env, cfg))
            vals.append((np.mean([r["success"] for r in rs]),
                         np.mean([r["score"] for r in rs])))
        print(f"    {sc:<12s}{vals[0][0]:16.0%}/{vals[0][1]:4.1f}"
              f"{vals[1][0]:18.0%}/{vals[1][1]:4.1f}")
    print()
    multitask_benchmark()


if __name__ == "__main__":
    main()
