#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""WM-RAFT-Lite v2 — UniBot-V1 低成本世界模型内奖励加权微调（合成机制自检）

本轮灵感词：UniBot / 强化学习训练 / 低成本方案。
机制链：BC 底座（官方 32k 干净演示的代理）→ 小型世界模型（干净演示 + 少量真机调试槽）
        → 世界模型内 imagination rollout（注入从调试槽估计的扰动事件模型）
        → 奖励 = 步骤分对齐的 Δcredit + 成功奖金（对标官方计分）
        → AWR/RAFT 奖励加权动作块微调；双世界模型离散结局交叉验证门 + 演示排练防 reward hacking。
消融对照：专家（系统层参照）/ BC 底座 / 朴素 WM-RAFT（单 WM·无门·无排练）/
        门控 WM-RAFT（双 WM 交叉验证门 + 演示排练 0.3 + 真值环境选模）。
v2 变更：BC 加大加强（128 隐层 ×2、输入噪声增广、LR 衰减）；WM 改预测增量 Δ；
        验证门只作用于离散结局（夹持跃迁/成功/跌倒），不再门位置连续误差。
说明：纯合成 2-D 环境（沿用上一轮 PARD 环境的计分与扰动结构，本轮关闭遮挡维），非真机结果。
"""
from __future__ import annotations
import time
import numpy as np
from typing import Callable, Dict, List, Optional, Tuple

PHASE_CREDIT = {"approach": 10, "grasp": 30, "lift": 15, "transport": 20, "place": 25}
CONTACT_R = 0.25
PLACE_R = 0.35
LIFT_STEPS = 6
MAX_STEPS = 150
T_A = 4            # 动作块长度（官方示例 8；合成环境取 4 保持回合内决策数相当）
SPEED = 0.7        # 固定执行速度（无速度档位，隔离 RL 的贡献）
H_CHUNK = 12       # imagination 回合长度上限（12 块 = 48 步，界 WM 复合误差）
XDIM = 9           # [gx, gy, ox, oy, meas_open, raised_frac, tilt_obs, goalx, goaly]


# ================= 1. 环境（2-D 抓取-搬运-放置 + 扰动；遮挡维本轮关闭） =================

class Env:
    def __init__(self, rng: np.random.Generator, p_perturb: float) -> None:
        self.rng = rng
        self.p_perturb = p_perturb
        self.reset()

    def reset(self) -> None:
        r = self.rng
        self.grip = np.array([-3.0, -3.0])
        self.obj = r.uniform(-2.5, 0.0, size=2)
        self.goal = r.uniform(1.5, 2.8, size=2)
        self.holding = False
        self.raised = 0
        self.tilt = 0.0
        self.fell = False
        self.done = False
        self.t = 0
        self.score = 0.0
        self.credit: set = set()
        self.events: List[Tuple[int, str]] = []

    def observe(self) -> np.ndarray:
        r = self.rng
        return np.array([
            self.grip[0] + r.normal(0, 0.02), self.grip[1] + r.normal(0, 0.02),
            self.obj[0] + r.normal(0, 0.02), self.obj[1] + r.normal(0, 0.02),
            1.0 if not self.holding else 0.0,             # meas_open（1=张开=未夹持）
            0.0, 0.0,                                     # 占位：raised/tilt 由控制器填充
            self.goal[0], self.goal[1],
        ])

    def observe_full(self, raised_frac: float) -> np.ndarray:
        x = self.observe()
        x[5] = raised_frac
        x[6] = min(1.0, self.tilt) + self.rng.normal(0, 0.06)
        return x

    def step(self, act: np.ndarray, close: bool) -> None:
        if self.done or self.fell or self.t >= MAX_STEPS:
            return
        self.grip = np.clip(self.grip + np.clip(act, -1, 1) * 0.5 * SPEED, -3.2, 3.2)
        if not self.holding:
            d = float(np.linalg.norm(self.grip - self.obj))
            if close and d < CONTACT_R:
                p_succ = float(np.clip(0.95 - 0.40 * SPEED - 0.30 * self.tilt, 0.1, 0.95))
                if self.rng.random() < p_succ:
                    self.holding = True
                    self.raised = 0
                else:
                    self.obj = self.obj + self.rng.normal(0, 0.08, size=2)
                    self.events.append((self.t, "GRASP_FAIL"))
        else:
            if self.raised < LIFT_STEPS:
                self.raised += 1
            if (not close) and self.raised >= LIFT_STEPS:
                if float(np.linalg.norm(self.grip - self.goal)) < PLACE_R:
                    self.done = True
                self.holding = False
        self.t += 1

        # ---- 扰动（"干扰物 / 人为干扰"代理；与上一轮同构，关闭遮挡） ----
        if self.rng.random() < self.p_perturb:
            u = self.rng.random()
            if u < 0.53:                                   # 干扰物/人碰目标物
                if self.holding:
                    if self.rng.random() < 0.5 + 0.4 * SPEED:
                        self.holding = False
                        self.obj = self.grip + self.rng.normal(0, 0.3, size=2)
                        self.events.append((self.t, "OBJ_KNOCK"))
                else:
                    self.obj = self.obj + self.rng.normal(0, 1.2, size=2)
                    self.events.append((self.t, "OBJ_MOVED"))
            else:                                          # 人为推撞 → 倾斜/跌倒
                self.tilt += self.rng.uniform(0.20, 0.45)
                self.events.append((self.t, "PUSH"))
                if self.tilt >= 1.0:
                    self.fell = True
                    if self.holding:
                        self.holding = False
                        self.obj = self.grip + self.rng.normal(0, 0.3, size=2)
                    self.events.append((self.t, "FALL"))

        self.tilt = max(0.0, self.tilt - (0.06 if SPEED < 0.5 else 0.02))
        ref = self.grip if self.holding else self.obj
        if float(np.linalg.norm(self.grip - ref)) < CONTACT_R:
            self._credit("approach")
        if self.holding:
            self._credit("grasp")
            if self.raised >= LIFT_STEPS:
                self._credit("lift")
            if float(np.linalg.norm(self.grip - self.goal)) < PLACE_R:
                self._credit("transport")
        if self.done:
            self._credit("place")
        if self.fell:
            self.t = MAX_STEPS

    def _credit(self, ph: str) -> None:
        if ph not in self.credit:
            self.credit.add(ph)
            self.score += PHASE_CREDIT[ph]


# ================= 2. 小型 MLP + Adam（策略 / 世界模型共用） =================

class MLP:
    def __init__(self, dims: List[int], out_dim: int, seed: int) -> None:
        rng = np.random.default_rng(seed)
        self.W: List[np.ndarray] = []
        self.b: List[np.ndarray] = []
        for i in range(len(dims) - 1):
            self.W.append(rng.normal(0, np.sqrt(2.0 / dims[i]), size=(dims[i], dims[i + 1])))
            self.b.append(np.zeros(dims[i + 1]))
        self.W.append(rng.normal(0, np.sqrt(2.0 / dims[-1]), size=(dims[-1], out_dim)))
        self.b.append(np.zeros(out_dim))
        self.mW = [np.zeros_like(w) for w in self.W]
        self.vW = [np.zeros_like(w) for w in self.W]
        self.mb = [np.zeros_like(b) for b in self.b]
        self.vb = [np.zeros_like(b) for b in self.b]
        self.step_n = 0

    def forward(self, x: np.ndarray) -> np.ndarray:
        h = x
        for W, b in zip(self.W[:-1], self.b[:-1]):
            h = np.maximum(h @ W + b, 0.0)
        return h @ self.W[-1] + self.b[-1]

    def params(self) -> List[np.ndarray]:
        return self.W + self.b

    def state_dict(self) -> List[np.ndarray]:
        return [p.copy() for p in self.params()]

    def load(self, sd: List[np.ndarray]) -> None:
        for p, q in zip(self.params(), sd):
            p[...] = q

    def adam_step(self, grads: List[np.ndarray], lr: float) -> None:
        self.step_n += 1
        b1, b2, eps = 0.9, 0.999, 1e-8
        nW = len(self.W)
        for i, p in enumerate(self.params()):
            if i < nW:
                m, v = self.mW[i], self.vW[i]
            else:
                m, v = self.mb[i - nW], self.vb[i - nW]
            m *= b1
            m += (1 - b1) * grads[i]
            v *= b2
            v += (1 - b2) * grads[i] * grads[i]
            mh = m / (1 - b1 ** self.step_n)
            vh = v / (1 - b2 ** self.step_n)
            p -= lr * mh / (np.sqrt(vh) + eps)


def mlp_train(net: MLP, X: np.ndarray, Y: np.ndarray, W: Optional[np.ndarray],
              iters: int, lr: float, batch: int, seed: int,
              sigmoid_last: bool = False) -> None:
    rng = np.random.default_rng(seed)
    n = len(X)
    n_out = net.W[-1].shape[1]
    for it in range(iters):
        lr_t = lr * (1.0 - 0.7 * it / iters)           # 线性衰减
        idx = rng.integers(0, n, size=min(batch, n))
        x, y = X[idx], Y[idx]
        cache = [x]
        h = x
        for Wm, bm in zip(net.W[:-1], net.b[:-1]):
            h = np.maximum(h @ Wm + bm, 0.0)
            cache.append(h)
        out = h @ net.W[-1] + net.b[-1]
        if sigmoid_last:
            d_out = np.empty_like(out)
            d_out[:, :-1] = 2.0 * (out[:, :-1] - y[:, :-1]) / (n_out - 1)
            p = 1.0 / (1.0 + np.exp(-out[:, -1]))
            d_out[:, -1] = (p - y[:, -1]) / n
        else:
            d_out = 2.0 * (out - y) / n_out
        if W is not None:
            d_out = d_out * W[idx][:, None]
        gw: List[Optional[np.ndarray]] = [None] * len(net.W)
        gb: List[Optional[np.ndarray]] = [None] * len(net.b)
        gw[-1] = cache[-1].T @ d_out
        gb[-1] = d_out.sum(0)
        d = d_out @ net.W[-1].T
        for l in range(len(net.W) - 2, -1, -1):
            d = d * (cache[l + 1] > 0)
            gw[l] = cache[l].T @ d
            gb[l] = d.sum(0)
            d = d @ net.W[l].T
        net.adam_step(gw + gb, lr_t)  # type: ignore[arg-type]


# ================= 3. 轨迹采集（逐步决策；每 T_A 步为一个决策块） =================

def run_eps(env: Env, step_fn: Callable[[np.ndarray, int, np.random.Generator],
                                        Tuple[np.ndarray, bool]],
            seed: int) -> Dict:
    """step_fn(x, k, rng) -> (act, close)：块内第 k 步的决策。
    BC 策略在 k=0 采样整块后盲执行（与官方 action_chunk 语义一致）；
    终局后块内剩余步为 env 空转（保证终局块完整，success 位可学）。"""
    x = env.observe_full(0.0)
    raised = 0
    hold_prev = False
    rng = np.random.default_rng(seed)
    traj: Dict = {"x": [x], "act": [], "close": [], "done_idx": None, "fall_idx": None}
    while env.t < MAX_STEPS and not env.done and not env.fell:
        for k in range(T_A):
            act, close = step_fn(x, k, rng)
            env.step(np.asarray(act), bool(close))
            traj["act"].append(np.asarray(act, dtype=float).copy())
            traj["close"].append(1.0 if close else 0.0)
            if env.done and traj["done_idx"] is None:
                traj["done_idx"] = len(traj["act"])
            if env.fell and traj["fall_idx"] is None:
                traj["fall_idx"] = len(traj["act"])
            hold_meas = x[4] < 0.5                      # 步开始时的夹持观测
            if hold_prev and not hold_meas:
                raised = 0                              # 掉落检测 → 计数器复位
            elif hold_meas:
                raised = min(LIFT_STEPS, raised + 1)
            hold_prev = hold_meas
            x = env.observe_full(min(1.0, raised / LIFT_STEPS))
            traj["x"].append(x)
    traj["success"] = env.done
    traj["score"] = env.score
    return traj


def make_expert() -> Callable[[np.ndarray, int, np.random.Generator], Tuple[np.ndarray, bool]]:
    """脚本专家（逐步反应）：接触验证 + 掉落重抓（≈上一轮 B2 水平）。"""
    state = {"phase": "approach"}

    def fn(x: np.ndarray, k: int, rng: np.random.Generator) -> Tuple[np.ndarray, bool]:
        grip, obj, goal = x[0:2], x[2:4], x[7:9]
        hold = x[4] < 0.5
        act = np.zeros(2)
        close = False
        if state["phase"] == "approach":
            d = float(np.linalg.norm(grip - obj))
            if d > CONTACT_R:
                act = (obj - grip) / max(d, 1e-6)
            else:
                close = True
                state["phase"] = "grasp_wait"
        elif state["phase"] == "grasp_wait":
            close = True
            d = float(np.linalg.norm(grip - obj))
            if d > CONTACT_R:
                act = (obj - grip) / max(d, 1e-6) * 0.3
            elif hold:
                state["phase"] = "lift"
        elif state["phase"] == "lift":
            close = True
            if not hold:
                state["phase"] = "approach"
            elif x[5] >= 1.0:
                state["phase"] = "transport"
        elif state["phase"] == "transport":
            close = True
            if not hold:
                state["phase"] = "approach"
            else:
                dg = float(np.linalg.norm(grip - goal))
                if dg < PLACE_R:
                    state["phase"] = "place"
                else:
                    act = (goal - grip) / max(dg, 1e-6)
        else:  # place
            close = False
            if x[4] > 0.5:
                state["phase"] = "approach"
        return act, close

    return fn


def make_bc_sampler(pol: "BCPolicy", noise: float = 0.0
                    ) -> Callable[[np.ndarray, int, np.random.Generator], Tuple[np.ndarray, bool]]:
    cache: Dict[str, np.ndarray] = {}

    def fn(x: np.ndarray, k: int, rng: np.random.Generator) -> Tuple[np.ndarray, bool]:
        if k == 0:
            dxy, close = pol.sample_chunks(x[None], rng, noise=noise)
            cache["dxy"], cache["close"] = dxy[0], close[0]
        return cache["dxy"][k], bool(cache["close"][k] > 0.5)

    return fn


def collect_demos(n_eps: int, p: float, seed0: int) -> List[Dict]:
    out = []
    for ep in range(n_eps):
        env = Env(np.random.default_rng(seed0 + ep), p)
        out.append(run_eps(env, make_expert(), seed0 + 31 * ep))
    return out


def chunkify(trajs: List[Dict]) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    XS, AC, XA, SB = [], [], [], []
    for tr in trajs:
        xs = np.array(tr["x"])
        acts = np.array(tr["act"]) if tr["act"] else np.zeros((0, 2))
        cls = np.array(tr["close"]) if tr["close"] else np.zeros(0)
        L = len(acts)
        for k in range(0, max(0, L - T_A) + 1, T_A):
            j = min(k + T_A, L)
            if j - k < T_A:
                break
            # 输出布局与 BCPolicy 一致：[dxy×8 | close×4]（块内逐步交错会导致
            # close 位混入位移分量——v2 调试中定位到的致命布局错位）
            a = np.concatenate([acts[k:j].reshape(-1), cls[k:j]], axis=0)
            succ = 1.0 if (tr["done_idx"] is not None and k < tr["done_idx"] <= j) else 0.0
            XS.append(xs[k])
            AC.append(a.reshape(-1))
            XA.append(xs[j])
            SB.append(succ)
    return np.array(XS), np.array(AC), np.array(XA), np.array(SB)


# ================= 4. BC 底座 =================

class BCPolicy:
    def __init__(self, seed: int) -> None:
        self.net = MLP([XDIM, 128, 128], T_A * 3, seed)

    def sample_chunks(self, X: np.ndarray, rng: np.random.Generator,
                      noise: float = 0.0) -> Tuple[np.ndarray, np.ndarray]:
        out = self.net.forward(X)
        dxy = np.clip(out[:, :T_A * 2].reshape(-1, T_A, 2), -1, 1)
        close = (1.0 / (1.0 + np.exp(-out[:, T_A * 2:])) > 0.5).astype(np.float64)
        if noise > 0:
            dxy = np.clip(dxy + rng.normal(0, noise, dxy.shape), -1, 1)
        return dxy, close


def train_bc(demos: List[Dict], seed: int) -> Tuple[BCPolicy, float, float]:
    XS, AC, _, _ = chunkify(demos)
    # 输入噪声增广（演示-only 训练的廉价鲁棒化）
    rng = np.random.default_rng(seed + 9)
    noise = rng.normal(0, 0.05, size=(len(XS), XDIM))
    noise[:, [4, 5]] = 0.0
    XS_aug = np.concatenate([XS, XS + noise], axis=0)
    AC_aug = np.concatenate([AC, AC], axis=0)
    pol = BCPolicy(seed)
    mlp_train(pol.net, XS_aug, AC_aug.reshape(len(AC_aug), -1), None,
              iters=12000, lr=1.5e-3, batch=256, seed=seed + 1)
    out = pol.net.forward(XS)
    mse = float(np.mean((out[:, :T_A * 2] - AC[:, :T_A * 2]) ** 2))
    close_pred = (1.0 / (1.0 + np.exp(-out[:, T_A * 2:])) > 0.5)
    close_acc = float((close_pred == (AC[:, T_A * 2:] > 0.5)).mean())
    return pol, mse, close_acc


# ================= 5. 世界模型（增量预测 + 双模型离散结局交叉验证门） =================

class WorldModel:
    """(x9, a12) → [Δgx, Δgy, Δox, Δoy, Δtilt, meas_open', raised', succ]。
    位置/倾斜输出增量（动力学更平滑易学），夹持/计数输出绝对值。"""

    IN = XDIM + T_A * 3
    OUT = 8

    def __init__(self, seed: int) -> None:
        self.net = MLP([self.IN, 128, 128], self.OUT, seed)

    def _target(self, X: np.ndarray, XA: np.ndarray, SB: np.ndarray) -> np.ndarray:
        return np.concatenate([
            XA[:, 0:4] - X[:, 0:4],
            (XA[:, 6] - X[:, 6])[:, None],
            XA[:, 4:6],
            SB[:, None],
        ], axis=1)

    def predict(self, X: np.ndarray, A: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        out = self.net.forward(np.concatenate([X, A.reshape(len(X), -1)], axis=1))
        Xn = X.copy()
        Xn[:, 0:4] = X[:, 0:4] + out[:, 0:4]
        Xn[:, 6] = np.clip(X[:, 6] + out[:, 4], 0.0, 1.2)
        Xn[:, 4:6] = out[:, 5:7]
        Xn[:, 7:9] = X[:, 7:9]
        return Xn, out[:, 7]

    def train(self, XS: np.ndarray, AC: np.ndarray, XA: np.ndarray, SB: np.ndarray,
              seed: int) -> None:
        mlp_train(self.net, np.concatenate([XS, AC], axis=1),
                  self._target(XS, XA, SB), None,
                  iters=6000, lr=2e-3, batch=256, seed=seed)


# ================= 6. Imagination（WM 内 rollout + 事件注入 + 计分/验证门） =================

def init_credit_from_state(X: np.ndarray) -> np.ndarray:
    n = len(X)
    credit = np.zeros((n, 5), dtype=bool)
    d_obj = np.linalg.norm(X[:, 0:2] - X[:, 2:4], axis=1)
    hold = X[:, 4] < 0.5
    d_goal = np.linalg.norm(X[:, 0:2] - X[:, 7:9], axis=1)
    credit[:, 0] = d_obj < CONTACT_R
    credit[:, 1] = hold
    credit[:, 2] = hold & (X[:, 5] >= 1.0)
    credit[:, 3] = hold & (d_goal < PLACE_R)
    return credit


def imagine(policy: BCPolicy, wm_a: WorldModel, wm_b: Optional[WorldModel],
            start_X: np.ndarray, ev_model: Dict[str, float], n_eps: int,
            rng: np.random.Generator, gate: bool,
            explore: float = 0.15) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, float]:
    n = n_eps
    X = start_X[rng.integers(0, len(start_X), size=n)].copy()
    credit = init_credit_from_state(X)
    done = np.zeros(n, dtype=bool)
    R = np.zeros(n)
    xs_all, ac_all, epid = [], [], []
    p_ev, p_obj = ev_model["p_chunk"], ev_model["p_obj"]
    n_dis, n_chk = 0, 0
    for _ in range(H_CHUNK):
        alive = ~done
        dxy, close = policy.sample_chunks(X, rng, noise=explore)
        acts = np.concatenate([dxy.reshape(n, -1), close], axis=1)
        Xn, succ = wm_a.predict(X, acts)
        if wm_b is not None:
            Xb, succ_b = wm_b.predict(X, acts)
            Xn, succ = 0.5 * (Xn + Xb), 0.5 * (succ + succ_b)
        agree = np.ones(n, dtype=bool)
        if gate and wm_b is not None:
            n_chk += n
            # 门只作用于离散结局：夹持状态、成功位、跌倒
            fall_a = Xn[:, 6] >= 0.95
            fall_b = Xb[:, 6] >= 0.95
            disagree = ((np.abs(Xn[:, 4] - Xb[:, 4]) > 0.4)
                        | (np.abs(succ - succ_b) > 0.5)
                        | (fall_a != fall_b))
            agree = ~disagree
            n_dis += int(disagree.sum())
        ev = rng.random(n) < p_ev
        ev_obj = ev & (rng.random(n) < p_obj)
        ev_push = ev & ~ev_obj
        holding = Xn[:, 4] < 0.5
        ko = ev_obj & holding
        mv = ev_obj & ~holding
        if ko.any():
            Xn[ko, 4] = 1.0
            Xn[ko, 2] = Xn[ko, 0] + rng.normal(0, 0.3, size=int(ko.sum()))
            Xn[ko, 3] = Xn[ko, 1] + rng.normal(0, 0.3, size=int(ko.sum()))
        if mv.any():
            Xn[mv, 2] += rng.normal(0, 1.2, size=int(mv.sum()))
            Xn[mv, 3] += rng.normal(0, 1.2, size=int(mv.sum()))
        if ev_push.any():
            Xn[ev_push, 6] += rng.uniform(0.20, 0.45, size=int(ev_push.sum()))
        d_obj = np.linalg.norm(Xn[:, 0:2] - Xn[:, 2:4], axis=1)
        d_goal = np.linalg.norm(Xn[:, 0:2] - Xn[:, 7:9], axis=1)
        hold_n = Xn[:, 4] < 0.5
        raised_n = np.where(hold_n, np.minimum(1.0, Xn[:, 5] + T_A / LIFT_STEPS), 0.0)
        Xn[:, 5] = raised_n
        dr = np.zeros(n)
        new = ~credit[:, 0] & (d_obj < CONTACT_R)
        credit[new, 0] = True
        dr[new] += PHASE_CREDIT["approach"]
        new = ~credit[:, 1] & hold_n
        credit[new, 1] = True
        dr[new] += PHASE_CREDIT["grasp"]
        new = ~credit[:, 2] & hold_n & (raised_n >= 1.0)
        credit[new, 2] = True
        dr[new] += PHASE_CREDIT["lift"]
        new = ~credit[:, 3] & hold_n & (d_goal < PLACE_R)
        credit[new, 3] = True
        dr[new] += PHASE_CREDIT["transport"]
        win = (succ > 0.5) & ~credit[:, 4]
        credit[win, 4] = True
        dr[win] += PHASE_CREDIT["place"] + 100.0
        dr[done] = 0.0                                  # 已终止回合不再计分
        dr[~agree] = 0.0                                # 验证门：离散结局不一致块奖励作废
        R += dr
        for i in np.where(alive)[0]:                    # 先记录本块样本（含终局块）
            xs_all.append(X[i])
            ac_all.append(acts[i])
            epid.append(i)
        done |= (succ > 0.5) | (Xn[:, 6] >= 0.95)
        X = Xn
    kill = n_dis / max(1, n_chk)
    return R, np.array(xs_all), np.array(ac_all), np.array(epid), kill


# ================= 7. 真值环境评测（块级执行，与部署/想象同口径） =================

def eval_true(policy: BCPolicy, p: float, n_eps: int, seed0: int) -> Dict[str, float]:
    rs, ss, fl, cr = [], [], [], np.zeros(5)
    sampler = make_bc_sampler(policy, noise=0.0)
    for ep in range(n_eps):
        env = Env(np.random.default_rng(seed0 + 7919 * ep), p)
        run_eps(env, sampler, seed0 + ep)
        rs.append(env.done)
        ss.append(env.score)
        fl.append(env.fell)
        cr += np.array([ph in env.credit for ph in
                        ("approach", "grasp", "lift", "transport", "place")])
    return {"sr": float(np.mean(rs)), "score": float(np.mean(ss)), "fall": float(np.mean(fl)),
            "credit": cr / max(1, n_eps)}


# ================= 8. WM-RAFT 主循环 =================

def raft_loop(bc: BCPolicy, wm_a: WorldModel, wm_b: Optional[WorldModel],
              demo_X: np.ndarray, demo_A: np.ndarray, start_X: np.ndarray,
              ev_model: Dict[str, float], gate: bool, demo_mix: float,
              K: int, seed: int) -> Tuple[BCPolicy, List[Dict]]:
    pol = BCPolicy(seed)
    pol.net.load(bc.net.state_dict())
    hist = []
    rng = np.random.default_rng(seed + 500)
    best = {"score": -1.0, "sd": pol.net.state_dict(), "iter": -1}
    for it in range(K):
        R, XS, AS, EP, kill = imagine(pol, wm_a, wm_b, start_X, ev_model,
                                      n_eps=400, rng=rng, gate=gate)
        A = R - R.mean()
        beta = 0.75 * (R.std() + 1e-6)
        w = np.exp(np.clip(A / beta, -5, 5))
        w = w / w.mean()
        Xu = np.concatenate([XS, demo_X], axis=0)
        Au = np.concatenate([AS, demo_A], axis=0)
        Wu = np.concatenate([w[EP], demo_mix * np.ones(len(demo_X))])
        mlp_train(pol.net, Xu, Au.reshape(len(Au), -1), Wu,
                  iters=1500, lr=1.5e-3, batch=256, seed=seed + 100 + it)
        m = eval_true(pol, p=0.15, n_eps=150, seed0=31_000 + 97 * it)
        hist.append({"iter": it, "imag_R": float(R.mean()), "kill": kill, "true_p15": m})
        if m["score"] > best["score"]:
            best = {"score": m["score"], "sd": pol.net.state_dict(), "iter": it}
    pol.net.load(best["sd"])
    return pol, hist


# ================= 9. 主流程 =================

def main() -> None:
    t0 = time.time()
    print("=" * 78)
    print("[0] 专家演示采集（p=0 干净演示，对标官方 32k 成功演示）")
    demos = collect_demos(300, 0.0, 5_000)
    sr0 = float(np.mean([d["success"] for d in demos]))
    sc0 = float(np.mean([d["score"] for d in demos]))
    print(f"    300 回合演示：成功率 {sr0:.0%}，平均步骤分 {sc0:.1f}，"
          f"平均长度 {np.mean([len(d['act']) for d in demos]):.0f} 步")
    XS_d, AC_d, XA_d, SB_d = chunkify(demos)
    print(f"    动作块样本 {len(XS_d)}（T_A={T_A}，成功块占比 {SB_d.mean():.0%}）")

    print("\n[1] BC 底座（仅干净演示 + 输入噪声增广）与专家参照（真值环境）")
    bc, bc_mse, bc_close = train_bc(demos, seed=11)
    print(f"    拟合诊断：动作 MSE {bc_mse:.3f} | close 判定准确率 {bc_close:.0%}")
    exp_rows = []
    for p in (0.0, 0.15, 0.30):
        rs, ss = [], []
        for ep in range(300):
            env = Env(np.random.default_rng(90_000 + 7919 * ep), p)
            run_eps(env, make_expert(), 90_000 + ep)
            rs.append(env.done)
            ss.append(env.score)
        exp_rows.append((p, float(np.mean(rs)), float(np.mean(ss)), float(np.mean(env.fell))))
    for (p, s, c, f) in exp_rows:
        print(f"    专家(系统层参照) p={p:<4.2f}: 成功率 {s:5.0%} | 步骤分 {c:5.1f} | 跌倒 {f:4.0%}")
    for p in (0.0, 0.15, 0.30):
        m = eval_true(bc, p, 200, seed0=20_000)
        print(f"    {'BC 底座':<18s}| p={p:<4.2f} {m['sr']:5.0%}/{m['score']:5.1f}  "
              f"跌倒 {m['fall']:4.0%} | 链段达成 approach/grasp/lift/transport/place = "
              f"{m['credit'][0]:.0%}/{m['credit'][1]:.0%}/{m['credit'][2]:.0%}/"
              f"{m['credit'][3]:.0%}/{m['credit'][4]:.0%}")

    print("\n[2] 调试槽：BC 在 p=0.15 真值环境滚 60 回合 → WM 数据 + 扰动事件模型")
    debug = []
    ev_counter: Dict[str, int] = {}
    bc_sampler = make_bc_sampler(bc, noise=0.0)
    for ep in range(60):
        env = Env(np.random.default_rng(60_000 + ep), 0.15)
        tr = run_eps(env, bc_sampler, 60_000 + ep)
        for (_, ty) in env.events:
            ev_counter[ty] = ev_counter.get(ty, 0) + 1
        debug.append(tr)
    XS_g, AC_g, XA_g, SB_g = chunkify(debug)
    n_obj = ev_counter.get("OBJ_MOVED", 0) + ev_counter.get("OBJ_KNOCK", 0)
    n_push = ev_counter.get("PUSH", 0)
    ev_model = {"p_chunk": (n_obj + n_push) / max(1, len(XS_g)),
                "p_obj": n_obj / max(1, n_obj + n_push)}
    print(f"    调试槽：{len(debug)} 回合 → {len(XS_g)} 块；扰动事件 物体类 {n_obj} / 推撞类 {n_push}")

    print("\n[3] 世界模型训练（干净演示 + 调试槽；双模型 = 数据对半分）")
    XS_all = np.concatenate([XS_d, XS_g])
    AC_all = np.concatenate([AC_d, AC_g])
    XA_all = np.concatenate([XA_d, XA_g])
    SB_all = np.concatenate([SB_d, SB_g])
    perm = np.random.default_rng(99).permutation(len(XS_all))
    half = len(perm) // 2
    wm_a = WorldModel(seed=21)
    wm_a.train(XS_all[perm[:half]], AC_all[perm[:half]], XA_all[perm[:half]],
               SB_all[perm[:half]], seed=22)
    wm_b = WorldModel(seed=23)
    wm_b.train(XS_all[perm[half:]], AC_all[perm[half:]], XA_all[perm[half:]],
               SB_all[perm[half:]], seed=24)
    # WM 质量体检：held-out 分"事件块 / 正常块"两组（真值物体位移 >0.4 视为事件块）
    held_d = np.random.default_rng(7).choice(len(XS_d), size=300, replace=False)
    held_g = np.random.default_rng(8).choice(len(XS_g), size=300, replace=False)
    for tag, (Xh, Ah, Xah) in {
        "演示块": (XS_d[held_d], AC_d[held_d], XA_d[held_d]),
        "调试块": (XS_g[held_g], AC_g[held_g], XA_g[held_g]),
    }.items():
        pm, _ = wm_a.predict(Xh, Ah)
        pb2, _ = wm_b.predict(Xh, Ah)
        pm = 0.5 * (pm + pb2)
        pos_err = float(np.linalg.norm(pm[:, 0:4] - Xah[:, 0:4], axis=1).mean())
        hold_acc = float(((pm[:, 4] < 0.5) == (Xah[:, 4] < 0.5)).mean())
        obj_moved = np.linalg.norm(Xah[:, 2:4] - Xh[:, 2:4], axis=1) > 0.4
        e_ev = float(np.linalg.norm(pm[obj_moved][:, 2:4] - Xah[obj_moved][:, 2:4],
                                    axis=1).mean()) if obj_moved.any() else float("nan")
        e_no = float(np.linalg.norm(pm[~obj_moved][:, 2:4] - Xah[~obj_moved][:, 2:4],
                                    axis=1).mean()) if (~obj_moved).any() else float("nan")
        print(f"    {tag}：位置误差 {pos_err:.3f}（事件块 {e_ev:.3f} / 正常块 {e_no:.3f}）"
              f" | holding 判定 {hold_acc:.0%}")
    # 成功位判定（在演示块上衡量，调试块正例太少）
    _, sa2 = wm_a.predict(XS_d[held_d], AC_d[held_d])
    _, sb2 = wm_b.predict(XS_d[held_d], AC_d[held_d])
    succ_acc_d = float((((0.5 * (sa2 + sb2)) > 0.5) == (SB_d[held_d] > 0.5)).mean())
    print(f"    成功位（demo held-out，正例 {SB_d[held_d].mean():.0%}）：双 WM 判定准确率 {succ_acc_d:.0%}")

    print("\n[4] WM-RAFT 迭代（K=4；每轮 400 回合想象 + 150 回合真值选模）")
    start_pool = XS_all[SB_all == 0]                    # 不从"即将成功"块起步
    print("  -- 朴素版（单 WM / 无门 / 无演示排练）--")
    pol_naive, hist_n = raft_loop(bc, wm_a, None, XS_d, AC_d, start_pool, ev_model,
                                  gate=False, demo_mix=0.0, K=4, seed=41)
    for h in hist_n:
        print(f"    iter{h['iter']}: 想象回报 {h['imag_R']:6.1f} | TRUE p=0.15 "
              f"成功率 {h['true_p15']['sr']:5.0%} / 步骤分 {h['true_p15']['score']:5.1f}")
    print("  -- 门控版（双 WM 离散结局交叉验证门 + 演示排练 0.3 + 真值选模）--")
    pol_gate, hist_g = raft_loop(bc, wm_a, wm_b, XS_d, AC_d, start_pool, ev_model,
                                 gate=True, demo_mix=0.3, K=4, seed=43)
    for h in hist_g:
        print(f"    iter{h['iter']}: 想象回报 {h['imag_R']:6.1f}（门拦 {h['kill']:4.0%}）| "
              f"TRUE p=0.15 成功率 {h['true_p15']['sr']:5.0%} / 步骤分 {h['true_p15']['score']:5.1f}")

    print("\n[5] 最终对比（每格 200 回合；选模=各迭代按 TRUE p=0.15 步骤分留最优）")
    R_n, _, _, _, _ = imagine(pol_naive, wm_a, None, start_pool, ev_model, 400,
                              np.random.default_rng(77), gate=False)
    R_g, _, _, _, _ = imagine(pol_gate, wm_a, wm_b, start_pool, ev_model, 400,
                              np.random.default_rng(78), gate=True)
    print(f"    想象回报（WM 内）：朴素 {R_n.mean():6.1f} | 门控 {R_g.mean():6.1f}"
          f"（与 TRUE 步骤分之差 = WM 过乐观程度）")
    print(f"    {'策略':<16s}" + "".join(f"| p={p:<4.2f}          " for p in (0.0, 0.15, 0.30)))
    for name, pol in (("BC 底座", bc), ("朴素 WM-RAFT", pol_naive), ("门控 WM-RAFT", pol_gate)):
        cells = []
        for p in (0.0, 0.15, 0.30):
            m = eval_true(pol, p, 200, seed0=40_000)
            cells.append(f"{m['sr']:5.0%}/{m['score']:5.1f}  ")
        print(f"    {name:<16s}" + "".join(f"| {c}" for c in cells))
    print("    （格式：成功率/平均步骤分；步骤分满 100）")
    print(f"\n    全流程用时 {time.time() - t0:.0f}s（单核 numpy；对应真实场景 1×消费级 GPU 数小时内可完成）")
    print("=" * 78)


if __name__ == "__main__":
    main()
