from __future__ import annotations

"""ST-LoRA-EMBC: Spatio-Temporal Reasoning + Low-Rank Adaptation for Embodied
Multi-modal Behavioral Control.

本轮灵感词：时空推理 / LoRA。
在 LD-ROS-EMBC（第 3 轮）与情感-关节空间控制（第 4 轮）之上新增：
  1. 时空场景图（STSG）与 Signal Temporal Logic（STL）鲁棒语义；
  2. 延迟感知预测管（prediction tube）驱动的鲁棒 STL 块验证；
  3. 组合式低秩适配（Compositional LoRA）：任务 / 人像 / 延迟 / 时空四类适配器；
  4. 风险-复杂度驱动的 LoRA 秩预算分配与谱范数信赖域安全约束；
  5. 合成实验：鲁棒 STL 安全提交率、跨组合泛化、秩预算与信赖域验证。
"""

import math
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np


# ============================================================================
# Part 1. Signal Temporal Logic (STL) 鲁棒语义
# ============================================================================

class Formula:
    def eval_trace(self, signals: Dict[str, np.ndarray], dt: float) -> np.ndarray:
        raise NotImplementedError

    def depth(self) -> int:
        return 1

    def operators(self) -> int:
        return 1


@dataclass
class Atom(Formula):
    name: str

    def eval_trace(self, signals: Dict[str, np.ndarray], dt: float) -> np.ndarray:
        if self.name not in signals:
            raise KeyError(f"missing atom signal: {self.name}")
        return np.asarray(signals[self.name], dtype=float)


@dataclass
class And(Formula):
    children: List[Formula]

    def eval_trace(self, signals, dt):
        vals = [c.eval_trace(signals, dt) for c in self.children]
        return np.min(np.stack(vals, axis=0), axis=0)

    def depth(self):
        return 1 + max(c.depth() for c in self.children)

    def operators(self):
        return 1 + sum(c.operators() for c in self.children)


@dataclass
class Or(Formula):
    children: List[Formula]

    def eval_trace(self, signals, dt):
        vals = [c.eval_trace(signals, dt) for c in self.children]
        return np.max(np.stack(vals, axis=0), axis=0)

    def depth(self):
        return 1 + max(c.depth() for c in self.children)

    def operators(self):
        return 1 + sum(c.operators() for c in self.children)


@dataclass
class Not(Formula):
    child: Formula

    def eval_trace(self, signals, dt):
        return -self.child.eval_trace(signals, dt)

    def depth(self):
        return 1 + self.child.depth()

    def operators(self):
        return 1 + self.child.operators()


def _window_reduce(x: np.ndarray, lo: float, hi: float, dt: float, kind: str) -> np.ndarray:
    T = len(x)
    i0 = int(round(lo / dt))
    i1 = int(round(hi / dt))
    out = np.empty(T, dtype=float)
    for i in range(T):
        a = min(T - 1, i + i0)
        b = min(T - 1, i + i1)
        if b < a:
            out[i] = -np.inf
        elif kind == "min":
            out[i] = float(np.min(x[a:b + 1]))
        else:
            out[i] = float(np.max(x[a:b + 1]))
    return out


@dataclass
class Always(Formula):
    lo: float
    hi: float
    child: Formula

    def eval_trace(self, signals, dt):
        return _window_reduce(self.child.eval_trace(signals, dt), self.lo, self.hi, dt, "min")

    def depth(self):
        return 1 + self.child.depth()

    def operators(self):
        return 1 + self.child.operators()


@dataclass
class Eventually(Formula):
    lo: float
    hi: float
    child: Formula

    def eval_trace(self, signals, dt):
        return _window_reduce(self.child.eval_trace(signals, dt), self.lo, self.hi, dt, "max")

    def depth(self):
        return 1 + self.child.depth()

    def operators(self):
        return 1 + self.child.operators()


def stl_robustness(formula: Formula, signals: Dict[str, np.ndarray], dt: float) -> float:
    """在轨迹起点 t=0 评估 STL 鲁棒度；>=0 表示满足。"""
    return float(formula.eval_trace(signals, dt)[0])


# ============================================================================
# Part 2. 时空场景图 + 延迟预测管 + 鲁棒 STL 块验证
# ============================================================================

@dataclass
class STSG:
    """带源时间戳的时空场景图快照（节点状态 + 预测）。"""
    t_obs: float
    hand_pos: np.ndarray
    hand_vel: np.ndarray
    human_pos: np.ndarray
    human_vel: np.ndarray
    target_pos: np.ndarray
    target_vel: np.ndarray = field(default_factory=lambda: np.zeros(2))
    radius_human: float = 0.12


def predict_trajectory(stsg: STSG, tau: np.ndarray, latency: float,
                       human_accel: Optional[np.ndarray] = None) -> Dict[str, np.ndarray]:
    """在源时间 t_obs 观测，于延迟 latency 后开始执行，预测 tau∈[0,H]。

    human_accel 仅用于生成“真值轨迹”作对照；预测器自身使用常速度模型。
    """
    look = latency + tau  # 从观测时刻到执行时刻的总前瞻
    if human_accel is None:
        human = stsg.human_pos[None, :] + stsg.human_vel[None, :] * look[:, None]
    else:
        human = (stsg.human_pos[None, :] + stsg.human_vel[None, :] * look[:, None]
                 + 0.5 * human_accel[None, :] * (look[:, None] ** 2))
    return {"human": human, "look": look}


def build_prediction_signals(hand: np.ndarray, human: np.ndarray,
                             target: np.ndarray, safe_dist: float,
                             uncertainty: Optional[np.ndarray] = None,
                             reach_tol: float = 0.08) -> Dict[str, np.ndarray]:
    """从预测轨迹构造原子谓词鲁棒信号（正值=安全/满足）。

    uncertainty: 每个时刻人类位置的误差半径（鲁棒管半径）。
    """
    if uncertainty is None:
        uncertainty = np.zeros(len(hand))
    dist_human = np.linalg.norm(hand - human, axis=1)
    dist_target = np.linalg.norm(hand - target[None, :], axis=1)
    return {
        "clear_human": dist_human - uncertainty - safe_dist,
        "near_target": reach_tol - dist_target,
        "human_moved": dist_human - safe_dist,  # 供特征使用：无膨胀距离边际
    }


def chunk_stl_formula(horizon: float) -> Formula:
    """块级 STL 规格：整个块内远离人类，且在块结束前到达目标。"""
    return And([
        Always(0.0, horizon, Atom("clear_human")),
        Eventually(0.0, horizon, Atom("near_target")),
    ])


def tube_radius(look: np.ndarray, sigma0: float = 0.02,
                c_v: float = 0.05, a_bound: float = 1.2) -> np.ndarray:
    """延迟预测管半径 r(Δ)=σ0 + c_v·Δ + 0.5·a_bound·Δ²。"""
    return sigma0 + c_v * look + 0.5 * a_bound * (look ** 2)


@dataclass
class SafetyTrial:
    latency: float
    horizon: float
    naive_commit: bool
    point_commit: bool
    robust_commit: bool
    true_safe: bool
    point_robustness: float
    robust_robustness: float
    true_robustness: float
    st_features: np.ndarray


def simulate_safety_trial(rng: np.random.Generator, latency: float,
                          horizon: float = 0.6, safe_dist: float = 0.18,
                          a_max: float = 0.8, dt: float = 0.05,
                          reach_tol: float = 0.08) -> SafetyTrial:
    start = np.array([-0.40, 0.0])
    target = np.array([0.40, 0.0])
    tau = np.arange(0.0, horizon + 1e-9, dt)
    hand = start[None, :] + (target - start)[None, :] * (tau[:, None] / horizon)

    side = 1.0 if rng.random() < 0.5 else -1.0
    y0 = side * rng.uniform(0.22, 0.48)
    obs_pos = np.array([rng.uniform(-0.25, 0.25), y0])
    # 朝路径横向漂移 + 少量纵向漂移
    obs_vel = np.array([rng.uniform(-0.10, 0.10), -side * rng.uniform(0.05, 0.45)])
    theta = rng.uniform(0.0, 2.0 * math.pi)
    a_mag = rng.uniform(0.0, a_max)
    accel = np.array([math.cos(theta), math.sin(theta)]) * a_mag

    stsg = STSG(t_obs=-latency, hand_pos=start, hand_vel=(target - start) / horizon,
                human_pos=obs_pos, human_vel=obs_vel, target_pos=target)
    pred = predict_trajectory(stsg, tau, latency)["human"]
    look = latency + tau
    true = predict_trajectory(stsg, tau, latency, human_accel=accel)["human"]

    # 点评测（无不确定性膨胀）
    point_sig = build_prediction_signals(hand, pred, target, safe_dist, None, reach_tol)
    point_formula = chunk_stl_formula(horizon)
    point_rho = stl_robustness(point_formula, point_sig, dt)

    # 鲁棒管评测（不确定性膨胀 + 目标可达余量）
    rad = tube_radius(look)
    robust_sig = build_prediction_signals(hand, pred, target, safe_dist, rad, reach_tol)
    robust_formula = chunk_stl_formula(horizon)
    robust_rho = stl_robustness(robust_formula, robust_sig, dt)

    # 真值评测
    true_sig = build_prediction_signals(hand, true, target, safe_dist, None, reach_tol)
    true_rho = stl_robustness(chunk_stl_formula(horizon), true_sig, dt)

    # 朴素同步假设：用观测时刻人类位置直接判断 goal 处安全
    naive_commit = bool(np.linalg.norm(target - obs_pos) >= safe_dist)

    # 时空推理特征（送给 LoRA 的 s 向量，均在 [0,1]）
    min_clear = float(np.min(np.linalg.norm(hand - pred, axis=1)))
    clearance_norm = float(np.clip((min_clear - safe_dist) / 0.25, -1.0, 1.0))
    st_feat = np.array([
        float(np.clip(robust_rho / 0.2, -1.0, 1.0) * 0.5 + 0.5),        # 鲁棒边际
        float(np.clip(1.0 - latency / 0.8, 0.0, 1.0)),                   # 时间余量
        float(np.clip(np.linalg.norm(obs_vel) / 0.6, 0.0, 1.0)),         # 人类速度
        float(np.clip(rad[-1] / 0.5, 0.0, 1.0)),                         # 不确定性
        float(np.clip((clearance_norm + 1.0) * 0.5, 0.0, 1.0)),          # 空间净空
    ])
    return SafetyTrial(
        latency=latency, horizon=horizon, naive_commit=naive_commit,
        point_commit=bool(point_rho >= 0.0), robust_commit=bool(robust_rho >= 0.0),
        true_safe=bool(true_rho >= 0.0), point_robustness=point_rho,
        robust_robustness=robust_rho, true_robustness=true_rho, st_features=st_feat,
    )


def summarize_safety(trials: Sequence[SafetyTrial]) -> Dict[str, float]:
    n = len(trials)
    out: Dict[str, float] = {}
    for name, key in (("naive", "naive_commit"), ("point", "point_commit"),
                      ("robust", "robust_commit")):
        commits = [t for t in trials if getattr(t, key)]
        unsafe = sum(1 for t in commits if not t.true_safe)
        safe_ok = sum(1 for t in commits if t.true_safe)
        false_rej = sum(1 for t in trials if (not getattr(t, key)) and t.true_safe)
        n_true_safe = sum(1 for t in trials if t.true_safe)
        out[f"{name}_commit_rate"] = len(commits) / n
        out[f"{name}_unsafe_commit_rate"] = unsafe / max(1, len(commits))
        out[f"{name}_safe_task_success"] = safe_ok / n
        out[f"{name}_false_reject_rate"] = false_rej / max(1, n_true_safe)
        out[f"{name}_precision"] = safe_ok / max(1, len(commits))
    out["true_safe_rate"] = sum(1 for t in trials if t.true_safe) / n
    return out


# ============================================================================
# Part 3. 组合式 LoRA 策略
# ============================================================================

@dataclass
class LoRAAdapter:
    """低秩适配 Δ = (alpha/r) B A；B 零初始化，A 随机初始化。"""
    d_in: int
    d_out: int
    rank: int
    rng: np.random.Generator
    alpha: Optional[float] = None
    A: np.ndarray = field(init=False)
    B: np.ndarray = field(init=False)
    A_m: np.ndarray = field(init=False)
    A_v: np.ndarray = field(init=False)
    B_m: np.ndarray = field(init=False)
    B_v: np.ndarray = field(init=False)
    t: int = field(default=0, init=False)

    def __post_init__(self):
        self.alpha = float(self.rank if self.alpha is None else self.alpha)
        self.A = self.rng.normal(0.0, 0.15, size=(self.rank, self.d_in))
        self.B = np.zeros((self.d_out, self.rank))
        self.A_m = np.zeros_like(self.A)
        self.A_v = np.zeros_like(self.A)
        self.B_m = np.zeros_like(self.B)
        self.B_v = np.zeros_like(self.B)

    @property
    def scale(self) -> float:
        return self.alpha / max(1, self.rank)

    def delta(self) -> np.ndarray:
        return self.scale * (self.B @ self.A)

    def forward(self, f: np.ndarray, gate: float = 1.0) -> np.ndarray:
        return gate * self.scale * (self.B @ (self.A @ f))

    def backward(self, f: np.ndarray, g_out: np.ndarray, gate: float = 1.0) -> None:
        sc = gate * self.scale
        Af = self.A @ f
        gB = sc * np.outer(g_out, Af)
        gA = sc * np.outer(self.B.T @ g_out, f)
        self.t += 1
        self.B, self.B_m, self.B_v = _adam(self.B, gB, self.B_m, self.B_v, self.t)
        self.A, self.A_m, self.A_v = _adam(self.A, gA, self.A_m, self.A_v, self.t)

    def num_params(self) -> int:
        return int(self.A.size + self.B.size)


def _adam(p: np.ndarray, g: np.ndarray, m: np.ndarray, v: np.ndarray, t: int,
          lr: float = 0.01, b1: float = 0.9, b2: float = 0.999,
          eps: float = 1e-8, wd: float = 1e-5) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    g = g + wd * p
    m = b1 * m + (1.0 - b1) * g
    v = b2 * v + (1.0 - b2) * (g * g)
    mhat = m / (1.0 - b1 ** t)
    vhat = v / (1.0 - b2 ** t)
    p = p - lr * mhat / (np.sqrt(vhat) + eps)
    return p, m, v


class STLoRAPolicy:
    """组合式低秩策略：
       W_eff(z) = W0 + Δ_task[t] + Δ_affect[a] + Δ_latency[l] + Σ_j s_j Δ_st[j]
    支持秩预算、谱范数信赖域投影与各消融模式。"""

    def __init__(self, d_feat: int, d_out: int, rng: np.random.Generator,
                 tasks: Sequence[str], affects: Sequence[str],
                 latencies: Sequence[str], n_st: int = 5,
                 task_ranks: Optional[Dict[str, int]] = None,
                 affect_rank: int = 2, latency_rank: int = 2, st_rank: int = 1,
                 use_task: bool = True, use_affect: bool = True,
                 use_latency: bool = True, use_st: bool = True,
                 per_cell_seen: Optional[set] = None,
                 flat_rank: int = 0, W0: Optional[np.ndarray] = None,
                 trust_eps: Optional[float] = None):
        self.d_feat = d_feat
        self.d_out = d_out
        self.rng = rng
        self.W0 = (rng.normal(0, 0.2, (d_out, d_feat)) if W0 is None else W0.copy())
        self.use_task, self.use_affect = use_task, use_affect
        self.use_latency, self.use_st = use_latency, use_st
        self.trust_eps = trust_eps
        self.per_cell_seen = per_cell_seen if per_cell_seen is not None else None
        self.flat_rank = flat_rank
        self.task_ranks = task_ranks or {}
        self.task_adapters: Dict[Tuple[str, ...], LoRAAdapter] = {}
        self.affect_adapters: Dict[Tuple[str, ...], LoRAAdapter] = {}
        self.latency_adapters: Dict[Tuple[str, ...], LoRAAdapter] = {}
        self.st_adapters: List[LoRAAdapter] = []
        self.flat_adapter: Optional[LoRAAdapter] = None

        if flat_rank > 0:
            self.flat_adapter = LoRAAdapter(d_feat, d_out, flat_rank, rng)
        else:
            if use_task:
                if self.per_cell_seen is not None:
                    for cell in sorted(self.per_cell_seen):
                        self.task_adapters[("cell",) + cell] = LoRAAdapter(
                            d_feat, d_out, 2, rng)
                else:
                    for t in tasks:
                        r = int(self.task_ranks.get(t, 2))
                        self.task_adapters[(t,)] = LoRAAdapter(d_feat, d_out, r, rng)
            if use_affect:
                for a in affects:
                    self.affect_adapters[(a,)] = LoRAAdapter(d_feat, d_out, affect_rank, rng)
            if use_latency:
                for l in latencies:
                    self.latency_adapters[(l,)] = LoRAAdapter(d_feat, d_out, latency_rank, rng)
            if use_st:
                for j in range(n_st):
                    self.st_adapters.append(LoRAAdapter(d_feat, d_out, st_rank, rng))

    def _active(self, task: str, affect: str, latency: str,
                st: np.ndarray) -> List[Tuple[LoRAAdapter, float]]:
        items: List[Tuple[LoRAAdapter, float]] = []
        if self.flat_adapter is not None:
            items.append((self.flat_adapter, 1.0))
            return items
        if self.per_cell_seen is not None:
            key = ("cell", task, affect, latency)
            if key in self.task_adapters:
                items.append((self.task_adapters[key], 1.0))
            return items
        if self.use_task and (task,) in self.task_adapters:
            items.append((self.task_adapters[(task,)], 1.0))
        if self.use_affect and (affect,) in self.affect_adapters:
            items.append((self.affect_adapters[(affect,)], 1.0))
        if self.use_latency and (latency,) in self.latency_adapters:
            items.append((self.latency_adapters[(latency,)], 1.0))
        if self.use_st:
            for j, ad in enumerate(self.st_adapters):
                items.append((ad, float(st[j])))
        return items

    def predict(self, f: np.ndarray, task: str, affect: str, latency: str,
                st: np.ndarray) -> np.ndarray:
        y = self.W0 @ f
        for ad, gate in self._active(task, affect, latency, st):
            y = y + ad.forward(f, gate)
        return y

    def train_step(self, f: np.ndarray, y: np.ndarray, task: str, affect: str,
                   latency: str, st: np.ndarray, lr: float = 0.01) -> float:
        y_hat = self.predict(f, task, affect, latency, st)
        err = y_hat - y
        loss = 0.5 * float(np.dot(err, err))
        for ad, gate in self._active(task, affect, latency, st):
            ad.backward(f, err, gate)
        return loss

    def project_trust_region(self) -> None:
        if self.trust_eps is None:
            return
        for ad in self._all_adapters():
            d = ad.delta()
            sn = spectral_norm(d)
            if sn > self.trust_eps and sn > 0:
                ad.B *= (self.trust_eps / sn)

    def _all_adapters(self) -> List[LoRAAdapter]:
        out = list(self.task_adapters.values()) + list(self.affect_adapters.values())
        out += list(self.latency_adapters.values()) + self.st_adapters
        if self.flat_adapter is not None:
            out.append(self.flat_adapter)
        return out

    def num_params(self) -> int:
        return int(self.W0.size + sum(ad.num_params() for ad in self._all_adapters()))

    def max_adapter_spectral_norm(self) -> float:
        sns = [spectral_norm(ad.delta()) for ad in self._all_adapters()]
        return float(max(sns)) if sns else 0.0


def spectral_norm(M: np.ndarray, iters: int = 30) -> float:
    if M.size == 0:
        return 0.0
    x = np.ones(M.shape[1])
    x = x / np.linalg.norm(x)
    for _ in range(iters):
        y = M @ x
        ny = np.linalg.norm(y)
        if ny < 1e-12:
            return 0.0
        x = M.T @ y
        nx = np.linalg.norm(x)
        if nx < 1e-12:
            return 0.0
        x = x / nx
    return float(np.linalg.norm(M @ x))


# ============================================================================
# Part 4. 合成多因子任务与 LoRA 泛化实验
# ============================================================================

TASKS = ["approach", "grasp", "carry", "place", "handoff", "release"]
AFFECTS = ["calm", "anxious", "excited", "fatigued"]
LATENCIES = ["LAN", "WiFi", "Congested", "Skew"]
D_TASK, D_AFF, D_LAT, D_ST = 8, 4, 4, 5
D_RAW = D_TASK + D_AFF + D_LAT + D_ST  # 21
D_FEAT = 48
D_OUT = 4
SAFE_LATENCY_RISK = {
    "LAN": 0.05, "WiFi": 0.20, "Congested": 0.85, "Skew": 0.90,
}


def task_embeddings(rng: np.random.Generator) -> Dict[str, np.ndarray]:
    emb = {}
    for i, t in enumerate(TASKS):
        v = np.zeros(D_TASK)
        v[i] = 1.0
        emb[t] = v
    return emb


def stl_task_complexity() -> Dict[str, float]:
    """由块 STL 规格的深度/算子数与延迟敏感度导出复杂度（用于秩预算）。"""
    formulas = {
        "approach": And([Always(0, 0.6, Atom("clear_human")),
                         Eventually(0, 0.6, Atom("near_target"))]),
        "grasp": And([Always(0, 0.5, Atom("clear_human")),
                      Always(0, 0.5, Atom("clear_human")),
                      Eventually(0, 0.5, Atom("near_target"))]),
        "carry": Always(0, 0.8, Atom("clear_human")),
        "place": And([Eventually(0, 0.7, Atom("near_target")),
                      Always(0, 0.7, Atom("clear_human"))]),
        "handoff": And([And([Always(0, 0.6, Atom("clear_human")),
                             Eventually(0, 0.6, Atom("near_target"))]),
                        Eventually(0, 0.6, Atom("near_target"))]),
        "release": Always(0, 0.3, Atom("clear_human")),
    }
    raw = {t: f.operators() * 0.6 + f.depth() * 0.4 for t, f in formulas.items()}
    lo, hi = min(raw.values()), max(raw.values())
    return {t: (raw[t] - lo) / max(1e-9, hi - lo) for t in raw}


def make_ground_truth(rng: np.random.Generator):
    W0 = rng.normal(0.0, 0.25, size=(D_OUT, D_FEAT))
    W_rand = rng.normal(0.0, 1.0 / math.sqrt(D_RAW), size=(D_RAW, D_FEAT))

    def low_rank(rank: int, scale: float) -> np.ndarray:
        B = rng.normal(0.0, scale / math.sqrt(max(1, rank)), size=(D_OUT, rank))
        A = rng.normal(0.0, 1.0 / math.sqrt(D_FEAT), size=(rank, D_FEAT))
        return B @ A

    complexity = stl_task_complexity()
    # 复杂度高的任务真实秩=2，低的真实秩=1
    task_delta = {t: low_rank(2 if complexity[t] > 0.55 else 1, 0.55) for t in TASKS}
    aff_delta = {a: low_rank(2, 0.40) for a in AFFECTS}
    lat_delta = {l: low_rank(2, 0.35) for l in LATENCIES}
    st_delta = [low_rank(1, 0.55) for _ in range(D_ST)]

    def phi(task_emb: np.ndarray, aff_oh: np.ndarray, lat_oh: np.ndarray,
            st: np.ndarray) -> np.ndarray:
        raw = np.concatenate([task_emb, aff_oh, lat_oh, st])
        return np.tanh(raw @ W_rand)

    def target(f: np.ndarray, task: str, affect: str, latency: str,
               st: np.ndarray) -> np.ndarray:
        W = (W0 + task_delta[task] + aff_delta[affect] + lat_delta[latency])
        for j in range(D_ST):
            W = W + float(st[j]) * st_delta[j]
        return W @ f

    return {
        "W0": W0, "W_rand": W_rand, "task_delta": task_delta,
        "aff_delta": aff_delta, "lat_delta": lat_delta, "st_delta": st_delta,
        "phi": phi, "target": target, "complexity": complexity,
    }


def encode_context(gt: Dict[str, Any], task: str, affect: str, latency: str,
                   st: np.ndarray) -> np.ndarray:
    task_emb = np.zeros(D_TASK)
    task_emb[TASKS.index(task)] = 1.0
    aff_oh = np.zeros(D_AFF)
    aff_oh[AFFECTS.index(affect)] = 1.0
    lat_oh = np.zeros(D_LAT)
    lat_oh[LATENCIES.index(latency)] = 1.0
    return gt["phi"](task_emb, aff_oh, lat_oh, st)


def seen_cells() -> set:
    cells = set()
    for i, t in enumerate(TASKS):
        for a, aff in enumerate(AFFECTS):
            for l, lat in enumerate(LATENCIES):
                if (i + a + l) % 5 != 0:
                    cells.add((t, aff, lat))
    return cells


def unseen_cells() -> set:
    all_cells = {(t, a, l) for t in TASKS for a in AFFECTS for l in LATENCIES}
    return all_cells - seen_cells()


def sample_training_data(gt: Dict[str, Any], rng: np.random.Generator,
                         n: int, allowed_cells: Optional[set] = None,
                         st_low: float = 0.0, st_high: float = 1.0):
    cells = sorted(seen_cells()) if allowed_cells is None else sorted(allowed_cells)
    data = []
    for _ in range(n):
        task, affect, latency = cells[rng.integers(len(cells))]
        st = rng.uniform(st_low, st_high, size=D_ST)
        f = encode_context(gt, task, affect, latency, st)
        y = gt["target"](f, task, affect, latency, st)
        data.append((f, y, task, affect, latency, st))
    return data


def eval_policy(policy: STLoRAPolicy, gt: Dict[str, Any], rng: np.random.Generator,
                n: int, cells: Sequence[Tuple[str, str, str]],
                st_low: float = 0.0, st_high: float = 1.0) -> Dict[str, float]:
    se = 0.0
    for _ in range(n):
        task, affect, latency = cells[rng.integers(len(cells))]
        st = rng.uniform(st_low, st_high, size=D_ST)
        f = encode_context(gt, task, affect, latency, st)
        y = gt["target"](f, task, affect, latency, st)
        y_hat = policy.predict(f, task, affect, latency, st)
        se += float(np.sum((y_hat - y) ** 2))
    return {"mse": se / n}


def train_policy(policy: STLoRAPolicy, gt: Dict[str, Any], rng: np.random.Generator,
                 n_steps: int = 12000, batch: int = 32, lr: float = 0.01,
                 st_low: float = 0.0, st_high: float = 1.0,
                 project_every: int = 50) -> None:
    cells = sorted(seen_cells())
    for step in range(n_steps):
        for _ in range(batch):
            task, affect, latency = cells[rng.integers(len(cells))]
            st = rng.uniform(st_low, st_high, size=D_ST)
            f = encode_context(gt, task, affect, latency, st)
            y = gt["target"](f, task, affect, latency, st)
            policy.train_step(f, y, task, affect, latency, st, lr=lr)
        if policy.trust_eps is not None and step % project_every == 0:
            policy.project_trust_region()


def run_lora_experiment(seed: int = 0) -> Dict[str, Any]:
    rng = np.random.default_rng(seed)
    gt = make_ground_truth(rng)
    seen = sorted(seen_cells())
    unseen = sorted(unseen_cells())
    complexity = gt["complexity"]
    task_ranks = {t: (2 if complexity[t] > 0.55 else 1) for t in TASKS}

    common = dict(d_feat=D_FEAT, d_out=D_OUT, tasks=TASKS, affects=AFFECTS,
                  latencies=LATENCIES, n_st=5)

    variants: Dict[str, STLoRAPolicy] = {}
    # 1) 仅共享基座
    variants["base_only"] = STLoRAPolicy(
        rng=np.random.default_rng(seed + 1), use_task=False, use_affect=False,
        use_latency=False, use_st=False, W0=gt["W0"], **common)
    # 2) 扁平 LoRA（不按上下文门控）
    variants["flat_lora"] = STLoRAPolicy(
        rng=np.random.default_rng(seed + 2), flat_rank=8, W0=gt["W0"], **common)
    # 3) 逐单元适配（仅训练中出现的组合；未见组合回退基座）
    variants["per_cell"] = STLoRAPolicy(
        rng=np.random.default_rng(seed + 3), per_cell_seen=set(seen),
        W0=gt["W0"], **common)
    # 4) 组合 LoRA（任务+人像+延迟，无时空适配）
    variants["comp_no_st"] = STLoRAPolicy(
        rng=np.random.default_rng(seed + 4), task_ranks=task_ranks,
        use_st=False, W0=gt["W0"], **common)
    # 5) 完整 ST-LoRA（任务+人像+延迟+时空门控适配）
    variants["st_lora"] = STLoRAPolicy(
        rng=np.random.default_rng(seed + 5), task_ranks=task_ranks,
        use_st=True, W0=gt["W0"], **common)

    results: Dict[str, Any] = {}
    for name, policy in variants.items():
        if name != "base_only":
            train_rng = np.random.default_rng(seed + 100 + abs(hash(name)) % 97)
            train_policy(policy, gt, train_rng, n_steps=8000, batch=24, lr=0.006)
        eval_rng = np.random.default_rng(seed + 200)
        res = {
            "params": policy.num_params(),
            "seen": eval_policy(policy, gt, eval_rng, 400, seen)["mse"],
            "unseen_combo": eval_policy(policy, gt, eval_rng, 400, unseen)["mse"],
            "ood_st": eval_policy(policy, gt, eval_rng, 400, seen,
                                  st_low=0.6, st_high=1.0)["mse"],
        }
        results[name] = res

    # 分解误差：高复杂度 vs 低复杂度任务
    high_tasks = [t for t in TASKS if complexity[t] > 0.55]
    low_tasks = [t for t in TASKS if complexity[t] <= 0.55]
    hi_cells = [c for c in seen if c[0] in high_tasks]
    lo_cells = [c for c in seen if c[0] in low_tasks]
    eval_rng = np.random.default_rng(seed + 300)
    for name in ("st_lora", "comp_no_st"):
        results[name]["mse_high_complexity"] = eval_policy(
            variants[name], gt, eval_rng, 400, hi_cells)["mse"]
        results[name]["mse_low_complexity"] = eval_policy(
            variants[name], gt, eval_rng, 400, lo_cells)["mse"]

    return {"gt": gt, "variants": variants, "results": results,
            "complexity": complexity, "task_ranks": task_ranks}


# ============================================================================
# Part 5. 秩预算与信赖域验证
# ============================================================================

def rank_budget_experiment(gt: Dict[str, Any], seed: int = 0) -> Dict[str, Any]:
    """同参数预算下：均匀秩 vs 复杂度自适应秩分配。"""
    rng = np.random.default_rng(seed)
    complexity = gt["complexity"]
    seen = sorted(seen_cells())
    common = dict(d_feat=D_FEAT, d_out=D_OUT, tasks=TASKS, affects=AFFECTS,
                  latencies=LATENCIES, n_st=5, use_st=True, W0=gt["W0"])
    configs = {
        "uniform_r1": {t: 1 for t in TASKS},
        "uniform_r2": {t: 2 for t in TASKS},
        "adaptive": {t: (2 if complexity[t] > 0.55 else 1) for t in TASKS},
    }
    out: Dict[str, Any] = {}
    for i, (name, ranks) in enumerate(configs.items()):
        pol = STLoRAPolicy(rng=np.random.default_rng(seed + 10 + i),
                           task_ranks=ranks, **common)
        train_rng = np.random.default_rng(seed + 50 + i)
        train_policy(pol, gt, train_rng, n_steps=6000, batch=24, lr=0.006)
        eval_rng = np.random.default_rng(seed + 90 + i)
        out[name] = {
            "params": pol.num_params(),
            "seen_mse": eval_policy(pol, gt, eval_rng, 300, seen)["mse"],
        }
    return out


def trust_region_experiment(gt: Dict[str, Any], seed: int = 0) -> Dict[str, float]:
    """信赖域投影 vs 无投影：谱范数界与输出扰动实测界。"""
    seen = sorted(seen_cells())
    common = dict(d_feat=D_FEAT, d_out=D_OUT, tasks=TASKS, affects=AFFECTS,
                  latencies=LATENCIES, n_st=5, W0=gt["W0"])
    eps = 0.6
    pol_free = STLoRAPolicy(rng=np.random.default_rng(seed + 1),
                            task_ranks={t: 2 for t in TASKS}, **common)
    pol_bounded = STLoRAPolicy(rng=np.random.default_rng(seed + 2),
                               task_ranks={t: 2 for t in TASKS},
                               trust_eps=eps, **common)
    train_policy(pol_free, gt, np.random.default_rng(seed + 3),
                 n_steps=3000, batch=24, lr=0.006, project_every=10**9)
    train_policy(pol_bounded, gt, np.random.default_rng(seed + 4),
                 n_steps=3000, batch=24, lr=0.006, project_every=25)
    pol_bounded.project_trust_region()

    eval_rng = np.random.default_rng(seed + 5)
    max_ratio = 0.0
    max_bound = 0.0
    for _ in range(500):
        t, a, l = seen[eval_rng.integers(len(seen))]
        st = eval_rng.uniform(0, 1, size=D_ST)
        f = encode_context(gt, t, a, l, st)
        base_y = pol_bounded.W0 @ f
        y = pol_bounded.predict(f, t, a, l, st)
        ratio = float(np.linalg.norm(y - base_y) / (np.linalg.norm(f) + 1e-9))
        max_ratio = max(max_ratio, ratio)
    # 各适配器输出的 Lipschitz 上界：sum_g gate * ||ΔW_g||_2
    for ad in pol_bounded._all_adapters():
        max_bound = max(max_bound, spectral_norm(ad.delta()))

    eval_rng2 = np.random.default_rng(seed + 6)
    return {
        "epsilon": eps,
        "free_max_spectral_norm": pol_free.max_adapter_spectral_norm(),
        "bounded_max_spectral_norm": pol_bounded.max_adapter_spectral_norm(),
        "bounded_max_output_ratio": max_ratio,
        "bound_ratio_ok": float(max_ratio <= max_bound + 1e-6),
        "free_seen_mse": eval_policy(pol_free, gt, eval_rng2, 300, seen)["mse"],
        "bounded_seen_mse": eval_policy(pol_bounded, gt, eval_rng2, 300, seen)["mse"],
    }


# ============================================================================
# Demo / 自检
# ============================================================================

def print_safety_table(by_latency: Dict[str, Dict[str, float]]) -> None:
    print("[实验 A] 时空推理 + 延迟预测管：STL 块验证安全性")
    print(f"{'latency':<11}{'method':<8}{'commit':>8}{'unsafe%':>9}"
          f"{'success':>9}{'falseRej':>10}{'precision':>11}")
    for lat, res in by_latency.items():
        for m in ("naive", "point", "robust"):
            print(f"{lat:<11}{m:<8}{res[m+'_commit_rate']:>8.2f}"
                  f"{100*res[m+'_unsafe_commit_rate']:>9.1f}"
                  f"{res[m+'_safe_task_success']:>9.3f}"
                  f"{res[m+'_false_reject_rate']:>10.3f}"
                  f"{res[m+'_precision']:>11.3f}")
    print()


def print_lora_table(results: Dict[str, Dict[str, float]]) -> None:
    print("[实验 B] 组合式 LoRA 泛化（MSE 越低越好；params 含冻结基座）")
    print(f"{'variant':<14}{'params':>8}{'seen':>10}{'unseenCombo':>13}"
          f"{'oodST':>10}")
    for name, r in results.items():
        print(f"{name:<14}{r['params']:>8}{r['seen']:>10.4f}"
              f"{r['unseen_combo']:>13.4f}{r['ood_st']:>10.4f}")
    print()


def demo() -> None:
    print("=" * 78)
    print("ST-LoRA-EMBC 合成自检")
    print("=" * 78)

    # ---- 实验 A：STL 鲁棒块验证（4 档延迟 × 400 trials）----
    by_latency: Dict[str, Dict[str, float]] = {}
    for i, lat in enumerate(["LAN", "WiFi", "Congested", "Skew"]):
        L = {"LAN": 0.02, "WiFi": 0.12, "Congested": 0.5, "Skew": 0.55}[lat]
        rng = np.random.default_rng(1000 + i)
        trials = [simulate_safety_trial(rng, L) for _ in range(400)]
        by_latency[lat] = summarize_safety(trials)
    print_safety_table(by_latency)

    # 时空特征是否确实携带风险信息：按 true_safe 分组比较
    rng = np.random.default_rng(1010)
    tr = [simulate_safety_trial(rng, 0.5) for _ in range(400)]
    safe_feats = np.stack([t.st_features for t in tr if t.true_safe])
    unsafe_feats = np.stack([t.st_features for t in tr if not t.true_safe])
    print(f"  ST 特征均值(safe vs unsafe): "
          f"{np.round(safe_feats.mean(0), 2)} vs {np.round(unsafe_feats.mean(0), 2)}")
    print()

    # ---- 实验 B：组合 LoRA 泛化 ----
    lora = run_lora_experiment(seed=7)
    print_lora_table(lora["results"])
    print(f"  任务复杂度(STL operators): "
          f"{ {k: round(v, 2) for k, v in lora['complexity'].items()} }")
    print()

    # ---- 实验 C：秩预算 ----
    rank_res = rank_budget_experiment(lora["gt"], seed=11)
    print("[实验 C] 秩预算：均匀秩 vs 复杂度自适应秩分配")
    print(f"{'config':<14}{'params':>8}{'seenMSE':>10}")
    for name, r in rank_res.items():
        print(f"{name:<14}{r['params']:>8}{r['seen_mse']:>10.4f}")
    print()

    # ---- 实验 D：信赖域 ----
    tr_res = trust_region_experiment(lora["gt"], seed=13)
    print("[实验 D] LoRA 谱范数信赖域安全约束")
    for k, v in tr_res.items():
        print(f"  {k}: {v if isinstance(v, float) else v}")
    print()
    print("=" * 78)


if __name__ == "__main__":
    demo()
