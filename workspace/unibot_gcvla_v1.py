#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""GC-VLA v1 (Gap-Calibrated VLA Stack) — Round 2 mechanism-level self-check.

本轮灵感词：仿真到现实 / 视觉语言动作模型。
在 2-D 桌面抓取-搬运-放置代理上，检验三个机制方向（非 VLA 表征学习结果）：
  [A] 用少量真实回放做系统辨识（action gain / contact gap），把"宽域随机化"收缩为
      "估计中心 + 残差随机化"。
  [B] 仿真中训练失败探针（drop/jump/occl/chunk-uncertainty），真实标定集做函数型共形
      阈值校准，对比"仿真原始阈值"在真实分布漂移下的误报/漏报。
  [C] chunk 同步执行（每 T_a 步才拿到新观测）下：sim-to-real 校准 + 校准后的探针 + 恢复
      对比盲 chunk 策略；并扫描 T_a 验证 "延迟摊薄 vs 盲区暴露" 的权衡。
"""
from __future__ import annotations

import numpy as np
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

PHASE_NAMES = ("approach", "grasp", "lift", "transport", "place")
CREDIT = {"approach": 10, "grasp": 30, "lift": 15, "transport": 20, "place": 25}
CONTACT_R = 0.25
LIFT_STEPS = 4
MAX_STEPS = 180
SHIFT = 0.25


def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-x))


# =====================================================================
# 1. 真实（部署）环境：与仿真共享结构，但存在 gain / contact_gap 偏差
# =====================================================================
@dataclass
class RealEnv:
    rng: np.random.Generator
    p_perturb: float
    gain: float = 0.78          # 真机动作增益（仿真假设 1.0）
    contact_gap: float = 0.16   # 真机接触失手基线（仿真 0.0）
    max_steps: int = MAX_STEPS
    grip: np.ndarray = None
    obj: np.ndarray = None
    goal: np.ndarray = None
    holding: bool = False
    raised: int = 0
    occl: int = 0
    t: int = 0
    score: float = 0.0
    done_ok: bool = False
    attempted: bool = False
    credits: set = field(default_factory=set)
    events: List[Tuple[int, str, float]] = field(default_factory=list)

    def reset(self) -> None:
        self.grip = np.array([-3.0, -3.0])
        self.obj = self.rng.uniform(-2.5, 0.0, size=2)
        self.goal = self.rng.uniform(1.5, 2.8, size=2)
        self.holding = False
        self.raised = 0
        self.occl = 0
        self.t = 0
        self.score = 0.0
        self.done_ok = False
        self.attempted = False
        self.credits = set()
        self.events = []

    def observe(self) -> Dict[str, object]:
        vis = self.occl <= 0
        pos = self.grip.copy() if self.holding else self.obj.copy()
        return {
            "obj": pos if vis else None,
            "goal": self.goal.copy(),
            "grip": self.grip.copy(),
            "grip_open": (0.15 if self.holding else 1.0) + float(self.rng.normal(0, 0.04)),
            "occl": self.occl > 0,
        }

    def step(self, act: np.ndarray, speed: float, close: bool, new_chunk: bool = False) -> None:
        if self.done_ok or self.t >= self.max_steps:
            return
        if new_chunk:
            self.attempted = False
        speed = float(np.clip(speed, 0.0, 1.0))
        self.grip = np.clip(self.grip + np.clip(act, -1, 1) * 0.5 * speed * self.gain,
                            -3.2, 3.2)

        # ---- 抓取尝试：每个 close 段每 chunk 只尝试一次 ----
        if (not self.holding) and close:
            d = float(np.linalg.norm(self.grip - self.obj))
            if d < CONTACT_R and not self.attempted:
                self.attempted = True
                p_succ = float(np.clip(0.95 - 0.40 * speed - self.contact_gap, 0.10, 0.95))
                if self.rng.random() < p_succ:
                    self.holding = True
                    self.raised = 0
                else:
                    self.obj = self.obj + self.rng.normal(0, 0.08, size=2)
                    self.events.append((self.t, "GRASP_FAIL", speed))
        else:
            self.attempted = False

        # ---- 搬运/抬升/放置 ----
        if self.holding:
            self.raised += 1
            if (not close) and self.raised >= LIFT_STEPS:
                if float(np.linalg.norm(self.grip - self.goal)) < 0.35:
                    self.done_ok = True
                self.holding = False
                self.raised = 0

        self.t += 1

        # ---- 扰动过程（泛化维度：干扰物/人为干扰的机制代理）----
        if self.rng.random() < self.p_perturb:
            u = self.rng.random()
            if u < 0.50:  # 干扰物碰目标/握持物
                if self.holding:
                    if self.rng.random() < 0.45 + 0.30 * speed:
                        self.holding = False
                        self.raised = 0
                        self.obj = self.grip + self.rng.normal(0, 0.3, size=2)
                        self.events.append((self.t, "OBJ_KNOCK", 1.0))
                else:
                    delta = self.rng.normal(0, 1.0, size=2)
                    self.obj = self.obj + delta
                    self.events.append((self.t, "OBJ_MOVED", float(np.linalg.norm(delta))))
            else:         # 视觉遮挡
                self.occl = 5
                self.events.append((self.t, "OCCL", 5.0))

        if self.occl > 0:
            self.occl -= 1

        # ---- 步骤分（对标官方 partial completion）----
        ref = self.grip if self.holding else self.obj
        if float(np.linalg.norm(self.grip - ref)) < CONTACT_R:
            self._credit("approach")
        if self.holding:
            self._credit("grasp")
        if self.holding and self.raised >= LIFT_STEPS:
            self._credit("lift")
        if self.holding and float(np.linalg.norm(self.grip - self.goal)) < 0.35:
            self._credit("transport")
        if self.done_ok:
            self._credit("place")

    def _credit(self, ph: str) -> None:
        if ph not in self.credits:
            self.credits.add(ph)
            self.score += CREDIT[ph]


# =====================================================================
# 2. Chunk 级 VLA 控制器 + 探针/恢复
# =====================================================================
@dataclass
class Probe:
    w: Optional[np.ndarray] = None

    @staticmethod
    def features(phase: str, obs: Dict[str, object], prev_obj: Optional[np.ndarray],
                 uncert: float, last_close: bool = False) -> np.ndarray:
        grip_open = float(obs["grip_open"])
        drop = 1.0 if (last_close and grip_open > 0.7
                       and phase in ("grasp", "lift", "transport", "place")) else 0.0
        occl = 1.0 if obs["obj"] is None else 0.0
        jump = 0.0
        if obs["obj"] is not None and prev_obj is not None and grip_open > 0.5:
            jump = float(min(1.0, np.linalg.norm(obs["obj"] - prev_obj)))
        return np.array([1.0, drop, jump, occl, float(uncert)])

    def score(self, f: np.ndarray) -> float:
        if self.w is None:
            return 0.0
        return float(sigmoid(self.w @ f))


@dataclass
class Policy:
    """chunk-synchronous policy; 只有 chunk 边界看到新 obs。"""
    probe: Probe
    threshold: float
    chunk: int
    use_probe: bool = False
    calibrated: bool = False
    gain_hat: float = 1.0
    gap_hat: float = 0.0
    phase: str = "approach"
    prev_obj: Optional[np.ndarray] = None
    last_close: bool = False
    calls: int = 0
    alarms: int = 0

    def reset(self) -> None:
        self.phase = "approach"
        self.prev_obj = None
        self.last_close = False
        self.calls = 0
        self.alarms = 0

    def contact_speed(self) -> float:
        if not self.calibrated:
            return 0.80
        return 0.25 if self.gap_hat > 0.05 else 0.80

    def _plan_toward(self, start: np.ndarray, target: np.ndarray, speed: float,
                     close: bool) -> List[Tuple[np.ndarray, float, bool]]:
        """开环规划一个 chunk：目标固定为 chunk 起点快照，不依赖 chunk 内新观测。"""
        plan = []
        pos = start.copy()
        gain_assumed = self.gain_hat if self.calibrated else 1.0
        for _ in range(self.chunk):
            d = float(np.linalg.norm(target - pos))
            if d > CONTACT_R:
                step_cap = min(1.0, 0.8 * d / 0.5)
                act = (target - pos) / max(d, 1e-6) * step_cap
            else:
                act = np.zeros(2)
            plan.append((act, speed, close))
            pos = pos + act * 0.5 * speed * gain_assumed
        return plan

    def act(self, obs: Dict[str, object], rng: np.random.Generator,
            shift_uncert: float = 0.0) -> List[Tuple[np.ndarray, float, bool]]:
        self.calls += 1
        is_contact = self.phase in ("grasp", "place")
        uncert = abs(float(rng.normal(0.18 + 0.30 * is_contact + shift_uncert, 0.10)))
        f = Probe.features(self.phase, obs, self.prev_obj, uncert, self.last_close)
        s = self.probe.score(f) if self.use_probe else 0.0
        alarm = self.use_probe and (s > self.threshold)
        if alarm:
            self.alarms += 1

        grip_open = float(obs["grip_open"])
        holding_believed = grip_open < 0.5

        cur_obj = None if obs["obj"] is None else np.array(obs["obj"])

        # ---- 恢复子自动机（仅 chunk 边界；触发时该 chunk 用于张开/重感知/保持）----
        if alarm:
            if obs["obj"] is None:
                # 遮挡：保持当前阶段与夹爪，不因遮挡报警而丢/放物
                keep_close = holding_believed and self.phase in ("grasp", "lift", "transport", "place")
                self.prev_obj = cur_obj
                self.last_close = keep_close
                return [(np.zeros(2), 0.25 if keep_close else 0.0, keep_close)
                        for _ in range(self.chunk)]
            if (not holding_believed) and self.phase in ("grasp", "lift", "transport", "place"):
                self.phase = "approach"          # drop / grasp fail -> 张嘴重抓
                self.prev_obj = cur_obj
                self.last_close = False
                return [(np.zeros(2), 0.0, False) for _ in range(self.chunk)]
            if f[2] > 0.4:
                self.phase = "approach"          # 目标被移 -> 重定位
                self.prev_obj = cur_obj
                self.last_close = False
                return [(np.zeros(2), 0.0, False) for _ in range(self.chunk)]
            # 其余（高不确定度/误报）：保守停一拍，阶段与握持保持
            keep_close = holding_believed and self.phase in ("grasp", "lift", "transport")
            self.prev_obj = cur_obj
            self.last_close = keep_close
            return [(np.zeros(2), 0.25 if keep_close else 0.0, keep_close)
                    for _ in range(self.chunk)]

        # ---- 正常主链 ----
        if self.phase == "approach":
            if obs["obj"] is None:
                plan = [(np.zeros(2), 0.0, False) for _ in range(self.chunk)]
                self.last_close = False
            else:
                d = float(np.linalg.norm(obs["grip"] - obs["obj"]))
                if d < CONTACT_R:
                    self.phase = "grasp"
                    plan = [(np.zeros(2), self.contact_speed(), True) for _ in range(self.chunk)]
                    self.last_close = True
                else:
                    plan = self._plan_toward(obs["grip"], obs["obj"], 0.85, False)
                    self.last_close = False
        elif self.phase == "grasp":
            plan = [(np.zeros(2), self.contact_speed(), True) for _ in range(self.chunk)]
            self.last_close = True
        elif self.phase == "lift":
            plan = [(np.zeros(2), 0.35, True) for _ in range(self.chunk)]
            self.last_close = True
        elif self.phase == "transport":
            if obs["obj"] is None:
                plan = [(np.zeros(2), 0.35, True) for _ in range(self.chunk)]
            else:
                plan = self._plan_toward(obs["grip"], obs["goal"], 0.70, True)
            self.last_close = True
        elif self.phase == "place":
            plan = [(np.zeros(2), 0.25, False) for _ in range(self.chunk)]
            self.last_close = False
        else:  # done：盲策略自报完成后不再重试（found34 pre-fix 模式）
            plan = [(np.zeros(2), 0.0, False) for _ in range(self.chunk)]
            self.last_close = False

        self.prev_obj = cur_obj
        return plan

    def update_phase(self, env: RealEnv, obs: Dict[str, object]) -> None:
        """盲推进（无探针/探针未报警时同一逻辑）；探针报警已在 act 内重置。"""
        if self.phase == "approach":
            if env.done_ok:
                return
            if obs["obj"] is not None and float(np.linalg.norm(obs["grip"] - obs["obj"])) < CONTACT_R:
                self.phase = "grasp"
        elif self.phase == "grasp":
            self.phase = "lift"
        elif self.phase == "lift":
            self.phase = "transport"
        elif self.phase == "transport":
            if float(np.linalg.norm(obs["grip"] - obs["goal"])) < 0.35:
                self.phase = "place"
        elif self.phase == "place":
            if env.done_ok:
                return
            if float(np.linalg.norm(obs["grip"] - obs["goal"])) < 0.35:
                self.phase = "done"      # 松开后自报完成；不验证是否真放进目标
            else:
                self.phase = "approach"


# =====================================================================
# 3. 系统辨识（真实回放数据）
# =====================================================================
def sysid_gain(n_eps: int, seed: int = 0, n_steps: int = 30,
               gain_true: float = 0.78) -> float:
    rng = np.random.default_rng(seed)
    num = den = 0.0
    for _ in range(n_eps):
        for _ in range(n_steps):
            a = rng.uniform(-1, 1, size=2)
            speed = rng.uniform(0.2, 0.9)
            delta = a * 0.5 * speed * gain_true + rng.normal(0, 0.025, size=2)
            num += float(delta @ (a * 0.5 * speed))
            den += float((a * 0.5 * speed) @ (a * 0.5 * speed)) + 1e-12
    return float(np.clip(num / max(den, 1e-12), 0.2, 2.0))


def sysid_gap(n_attempts: int, seed: int = 0, gap_true: float = 0.16,
              speed: float = 0.80) -> float:
    rng = np.random.default_rng(seed)
    p_true = float(np.clip(0.95 - 0.40 * speed - gap_true, 0.10, 0.95))
    succ = rng.random(n_attempts) < p_true
    p_hat = float(succ.mean()) if n_attempts else 0.5
    return float(np.clip(0.95 - 0.40 * speed - p_hat, -0.4, 0.8))


# =====================================================================
# 4. 探针训练（仿真中带标签）与共形阈值
# =====================================================================
def _hidden_failure(phase, last_close, obs, prev_obj, env_holding) -> bool:
    grip_open = float(obs["grip_open"])
    if last_close and grip_open > 0.7 and phase in ("grasp", "lift", "transport", "place"):
        return True
    if obs["obj"] is None:
        return True
    if obs["obj"] is not None and prev_obj is not None and grip_open > 0.5:
        if float(np.linalg.norm(obs["obj"] - prev_obj)) > 0.4:
            return True
    if phase in ("lift", "transport", "place") and not env_holding:
        return True
    return False


def _sim_uncert(rng, phase, shift):
    is_contact = phase in ("grasp", "place")
    return abs(float(rng.normal(0.18 + 0.30 * is_contact + shift, 0.10)))


def collect_probe_data(n_eps: int = 80, p: float = 0.20, seed: int = 7):
    X: List[np.ndarray] = []
    y: List[float] = []
    for ep in range(n_eps):
        env = RealEnv(rng=np.random.default_rng(seed + ep), p_perturb=p,
                      gain=1.0, contact_gap=0.0)
        env.reset()
        pol = Policy(probe=Probe(), threshold=9.0, chunk=8, use_probe=False,
                     calibrated=True, gain_hat=1.0, gap_hat=0.0)
        pol.reset()
        rng = np.random.default_rng(seed * 100 + ep)
        obs = env.observe()
        prev_obj = None
        while env.t < env.max_steps and not env.done_ok:
            uncert = _sim_uncert(rng, pol.phase, 0.0)
            f = Probe.features(pol.phase, obs, prev_obj, uncert, pol.last_close)
            hidden = _hidden_failure(pol.phase, pol.last_close, obs, prev_obj, env.holding)
            # 仿真中可无成本地给"未来失败风险"打软标签：高 chunk 不确定度更易失败
            risk = 1.0 if hidden else (1.0 if rng.random() < sigmoid(9.0 * (uncert - 0.35)) else 0.0)
            X.append(f)
            y.append(risk)
            cur_obj = None if obs["obj"] is None else np.array(obs["obj"])
            plan = pol.act(obs, rng)
            for i, (a, sp, cl) in enumerate(plan):
                if env.t >= env.max_steps or env.done_ok:
                    break
                env.step(a, sp, cl, new_chunk=(i == 0))
            obs = env.observe()
            prev_obj = cur_obj
            pol.update_phase(env, obs)
    return np.array(X), np.array(y)


def fit_probe(X: np.ndarray, y: np.ndarray, iters: int = 1200, lr: float = 0.5,
              reg: float = 0.02) -> Probe:
    w = np.zeros(X.shape[1])
    for _ in range(iters):
        p = sigmoid(X @ w)
        grad = X.T @ (p - y) / max(1, len(y)) + reg * w
        w -= lr * grad
    return Probe(w=w)


def conformal_threshold(max_scores: np.ndarray, alpha: float = 0.05) -> float:
    m = len(max_scores)
    k = int(np.ceil((1.0 - alpha) * (m + 1)))
    k = min(max(k, 1), m)
    return float(np.sort(max_scores)[k - 1])


def rollouts_scores(env_seed: int, p: float, probe: Probe, n_eps: int,
                    gain: float, gap: float, shift_uncert: float,
                    chunk: int = 8):
    """收集真实侧边界 score / 隐藏失败标签 / 每条轨迹最大 score。"""
    scores: List[float] = []
    labels: List[float] = []
    max_scores: List[float] = []
    clean_max: List[float] = []
    success: List[bool] = []
    for ep in range(n_eps):
        env = RealEnv(rng=np.random.default_rng(env_seed + ep), p_perturb=p,
                      gain=gain, contact_gap=gap)
        env.reset()
        pol = Policy(probe=probe, threshold=9.0, chunk=chunk, use_probe=False,
                     calibrated=True, gain_hat=gain, gap_hat=gap)
        pol.reset()
        rng = np.random.default_rng(env_seed * 1000 + ep)
        obs = env.observe()
        prev_obj = None
        ep_max = 0.0
        ep_clean_max = 0.0
        while env.t < env.max_steps and not env.done_ok:
            uncert = abs(float(rng.normal(0.18 + 0.30 * (pol.phase in ("grasp", "place"))
                                          + shift_uncert, 0.10)))
            f = Probe.features(pol.phase, obs, prev_obj, uncert, pol.last_close)
            sc = probe.score(f)
            # 真实侧"需要恢复"的弱标签：仅由可观测的失配信号定义（用于评估检出率）
            lab = _hidden_failure(pol.phase, pol.last_close, obs, prev_obj, env.holding)
            scores.append(sc)
            labels.append(1.0 if lab else 0.0)
            ep_max = max(ep_max, sc)
            if not lab:
                ep_clean_max = max(ep_clean_max, sc)
            cur_obj = None if obs["obj"] is None else np.array(obs["obj"])
            plan = pol.act(obs, rng, shift_uncert=shift_uncert)
            for i, (a, sp, cl) in enumerate(plan):
                if env.t >= env.max_steps or env.done_ok:
                    break
                env.step(a, sp, cl, new_chunk=(i == 0))
            obs = env.observe()
            prev_obj = cur_obj
            pol.update_phase(env, obs)
        max_scores.append(ep_max)
        clean_max.append(ep_clean_max)
        success.append(env.done_ok)
    return (np.array(scores), np.array(labels), np.array(max_scores),
            np.array(clean_max), np.array(success))


# =====================================================================
# 5. 闭环评测
# =====================================================================
def run_episode(env: RealEnv, pol: Policy, rng: np.random.Generator,
                shift_uncert: float = 0.0):
    env.reset()
    pol.reset()
    obs = env.observe()
    while env.t < env.max_steps and not env.done_ok:
        plan = pol.act(obs, rng, shift_uncert=shift_uncert)
        for i, (a, sp, cl) in enumerate(plan):
            if env.t >= env.max_steps or env.done_ok:
                break
            env.step(a, sp, cl, new_chunk=(i == 0))
        obs = env.observe()
        pol.update_phase(env, obs)
    return {
        "success": env.done_ok,
        "score": env.score,
        "steps": env.t,
        "calls": pol.calls,
        "alarms": pol.alarms,
        "wall": env.t + 2.0 * pol.calls,
    }


def eval_config(cfg: Dict[str, object], probe: Probe, threshold: float,
                p: float, n_eps: int = 150, shift: float = 0.5):
    rs = []
    for ep in range(n_eps):
        env = RealEnv(rng=np.random.default_rng(20_000 + ep),
                      p_perturb=p, gain=0.78, contact_gap=0.16)
        pol = Policy(probe=probe, threshold=threshold,
                     chunk=int(cfg.get("chunk", 8)),
                     use_probe=bool(cfg.get("use_probe", False)),
                     calibrated=bool(cfg.get("calibrated", False)),
                     gain_hat=float(cfg.get("gain_hat", 1.0)),
                     gap_hat=float(cfg.get("gap_hat", 0.0)))
        rs.append(run_episode(env, pol, np.random.default_rng(30_000 + ep),
                              shift_uncert=SHIFT))
    return {
        "sr": float(np.mean([r["success"] for r in rs])),
        "score": float(np.mean([r["score"] for r in rs])),
        "calls": float(np.mean([r["calls"] for r in rs])),
        "wall": float(np.mean([r["wall"] for r in rs])),
        "alarms": float(np.mean([r["alarms"] for r in rs])),
    }


def main() -> None:
    print("=" * 78)
    print("[A] 系统辨识 vs 宽域随机化（真实侧：gain=0.78, contact_gap=0.16）")
    for n in (0, 1, 2, 5, 10):
        errs = [abs(sysid_gain(n, seed=s) - 0.78) for s in range(60)]
        errs = errs if n else [abs(1.0 - 0.78)] * 60
        print(f"    gain 辨识: {n:2d} 条真实回放 -> 平均 |ĝ-g| = {np.mean(errs):.3f}")
    for n in (0, 10, 20, 40):
        errs = [abs(sysid_gap(n, seed=s) - 0.16) for s in range(60)]
        errs = errs if n else [0.16] * 60
        print(f"    gap  辨识: {n:2d} 次真实抓取 -> 平均 |ĝap-gap| = {np.mean(errs):.3f}")
    g_hat = float(np.mean([sysid_gain(5, seed=s) for s in range(20)]))
    gap_hat = float(np.mean([sysid_gap(40, seed=s) for s in range(20)]))
    print(f"    用于闭环的估计: gain_hat={g_hat:.3f}, gap_hat={gap_hat:.3f}")
    print()

    print(f"[B] 仿真训练探针 + 共形阈值校准（真实分布带 shift_uncert={SHIFT:.2f}）")
    X, y = collect_probe_data()
    probe = fit_probe(X, y)
    print(f"    探针标签正例率={y.mean():.2f}，权重 [1, drop, jump, occl, uncert] = {np.round(probe.w, 3)}")
    _, _, _, sim_clean, sim_ok = rollouts_scores(100_000, p=0.0, probe=probe, n_eps=60,
                                            gain=1.0, gap=0.0, shift_uncert=0.0)
    q_sim = conformal_threshold(sim_clean[sim_ok], alpha=0.05)
    _, _, _, real_clean, real_ok = rollouts_scores(110_000, p=0.0, probe=probe, n_eps=40,
                                              gain=0.78, gap=0.16, shift_uncert=SHIFT)
    q_real = conformal_threshold(real_clean[real_ok], alpha=0.05)
    print(f"    无失败边界标定(成功轨迹负标签边界最大分): sim n={sim_ok.sum()}/{len(sim_ok)} q_sim={q_sim:.3f}; "
          f"real n={real_ok.sum()}/{len(real_ok)} q_real={q_real:.3f}")
    sc_nom, lab_nom, max_nom, clean_nom, ok_nom = rollouts_scores(
        120_000, p=0.0, probe=probe, n_eps=50, gain=0.78, gap=0.16, shift_uncert=SHIFT)
    sc_per, lab_per, max_per, clean_per, ok_per = rollouts_scores(
        130_000, p=0.10, probe=probe, n_eps=50, gain=0.78, gap=0.16, shift_uncert=SHIFT)
    for tag, q in (("sim原始阈值", q_sim), ("real共形阈值", q_real)):
        fpr_traj = float(np.mean(clean_nom[ok_nom] > q)) if ok_nom.any() else 0.0
        fpr_ev = float(np.mean(sc_nom[lab_nom < 0.5] > q)) if np.any(lab_nom < 0.5) else 0.0
        det = float(np.mean(sc_per[lab_per > 0.5] > q)) if np.any(lab_per > 0.5) else 0.0
        print(f"    {tag}: 名义成功轨迹干净边界误报率={fpr_traj:.1%} / 名义边界误报率={fpr_ev:.1%} / "
              f"扰动失败边界检出率={det:.1%}")
    print()

    print(f"[C] 闭环：chunk 同步执行 (T_a=8)，真实 gain=0.78 / contact_gap=0.16，shift_uncert={SHIFT:.2f}")
    cfgs = [
        ("C0 仿真VLA(盲chunk,无探针/恢复)", dict(chunk=8)),
        ("C1 +系统辨识校准(gain/接触速度)", dict(chunk=8, calibrated=True,
                                                gain_hat=g_hat, gap_hat=gap_hat)),
        ("C2 +仿真原始阈值探针+恢复", dict(chunk=8, calibrated=True, gain_hat=g_hat,
                                          gap_hat=gap_hat, use_probe=True)),
        ("C3 +共形校准阈值探针+恢复(GC-VLA)", dict(chunk=8, calibrated=True,
                                                 gain_hat=g_hat, gap_hat=gap_hat,
                                                 use_probe=True)),
    ]
    p_grid = (0.0, 0.05, 0.10)
    print("    " + f"{'配置':<34s}" + "".join(f"| p={p:<4.2f} 成功/步骤分/调用/墙钟    " for p in p_grid))
    for name, cfg in cfgs:
        th = q_sim if name.startswith("C2") else q_real
        cells = []
        for p in p_grid:
            m = eval_config(cfg, probe, th, p=p, n_eps=120, shift=SHIFT)
            cells.append(f"{m['sr']:4.0%}/{m['score']:5.1f}/{m['calls']:4.1f}/{m['wall']:5.1f}")
        print(f"    {name:<34s}" + "".join(f"| {c}  " for c in cells))
    print("    （p 为每控制步发生任一扰动的概率；C2/C3 探针相同，仅阈值来源不同）")
    print()

    print("[D] chunk 长度扫描（C3 校准后配置，p=0.05）：延迟摊薄 vs 盲区暴露")
    print(f"    {'T_a':>4s} | 成功率 | 步骤分 | 调用数 | 墙钟")
    for chunk in (1, 2, 4, 8):
        cfg = dict(chunk=chunk, calibrated=True, gain_hat=g_hat, gap_hat=gap_hat,
                   use_probe=True)
        m = eval_config(cfg, probe, q_real, p=0.05, n_eps=120, shift=SHIFT)
        print(f"    {chunk:4d} | {m['sr']:6.0%} | {m['score']:6.1f} | {m['calls']:6.1f} | {m['wall']:5.1f}")
    print("=" * 78)


if __name__ == "__main__":
    main()
