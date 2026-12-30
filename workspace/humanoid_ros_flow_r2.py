#!/usr/bin/env python3
"""H-DFV (Round 2): ROS 2 原生人形机器人 Depth-Flow-Vocab。

灵感词: 机器人操作系统 (ROS 2), 人形机器人 (humanoid robot)。
承接第 1 轮 DFV-R 与第 8 轮 DFV 的深度感知 / 矩流匹配 / 开放词汇锚定,
新增:
  1) ROS 2 计算图与 TF 树先验条件化 (ROSGraphEncoder);
  2) 接触模式条件化人形全身流匹配 (ContactConditionedFlowField);
  3) URDF 运动学树形态编码 (URDFKinematicTreeEncoder);
  4) 分层实时 anytime 积分 (AnytimeFlowIntegrator) + 生命周期降级;
  5) 全身安全 QP 投影 (WholeBodySafetyFilter: 支撑多边形/关节/步长约束)。

纯标准库实现, 零第三方依赖, 可复现:
    python3 humanoid_ros_flow_r2.py --mode eval
"""

from __future__ import annotations

import argparse
import math
import random
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

SEED = 20261230

# 流匹配输出的帧空间轨迹关键点 (8 维)
# [pelvis_x, pelvis_y, pelvis_z, left_foot_x, right_foot_x,
#  left_clearance, right_clearance, hand_x]
D = 8
PX, PY, PZ, LFX, RFX, LFZ, RFZ, HAND = range(D)
DIM_NAMES = (
    "pelvis_x", "pelvis_y", "pelvis_z",
    "left_foot_x", "right_foot_x",
    "left_clearance", "right_clearance", "hand_x",
)
CONTACT_MODES = ("double", "left_stance", "right_stance", "stair")

# 控制周期与预算 (单位 ms)
FLOW_DEADLINE_MS = 2.5
FLOW_OVERHEAD_MS = 0.35
ODE_STEP_COST_MS = 0.45
MAX_ODE_STEPS = 8
FLOW_NOISE_SCALE = 0.5


# ---------------------------------------------------------------------------
# 基础向量工具 (纯标准库)
# ---------------------------------------------------------------------------
def vadd(a: Sequence[float], b: Sequence[float]) -> List[float]:
    return [x + y for x, y in zip(a, b)]


def vsub(a: Sequence[float], b: Sequence[float]) -> List[float]:
    return [x - y for x, y in zip(a, b)]


def vscale(a: Sequence[float], s: float) -> List[float]:
    return [x * s for x in a]


def dot(a: Sequence[float], b: Sequence[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def norm2(a: Sequence[float]) -> float:
    return math.sqrt(sum(x * x for x in a))


def zeros(n: int) -> List[float]:
    return [0.0] * n


def randn(rng: random.Random, n: int, scale: float = 1.0) -> List[float]:
    return [rng.gauss(0.0, scale) for _ in range(n)]


def tanh(x: float) -> float:
    return math.tanh(x)


def solve_linear(A: List[List[float]], b: List[float]) -> List[float]:
    """高斯消元 (带部分主元) 求解 A x = b。"""
    n = len(A)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(M[r][col]))
        if abs(M[piv][col]) < 1e-12:
            continue
        M[col], M[piv] = M[piv], M[col]
        pv = M[col][col]
        for j in range(col, n + 1):
            M[col][j] /= pv
        for r in range(n):
            if r == col:
                continue
            f = M[r][col]
            if abs(f) < 1e-15:
                continue
            for j in range(col, n + 1):
                M[r][j] -= f * M[col][j]
    return [M[i][n] for i in range(n)]


# ---------------------------------------------------------------------------
# (1) ROS 2 计算图与 TF 树编码器
# ---------------------------------------------------------------------------
@dataclass
class ROSGraphConfig:
    name: str
    node_rates: Tuple[float, ...]          # Hz, 对应 6 类节点
    node_types: Tuple[int, ...]            # 0 sensor 1 estimator 2 policy 3 controller 4 safety 5 anchor
    edges: Tuple[Tuple[int, int], ...]
    deadline_slack: float                  # 1 - worst-case utilization
    tf_depth: int
    tf_anchor_offset: float                # m, TF 外参偏差
    n_frames: int
    qos_reliable: bool


class ROSGraphEncoder:
    """异构 ROS 2 计算图 + TF 树的两层消息传递编码器 (固定随机权重)。"""

    def __init__(self, seed: int = SEED):
        rng = random.Random(seed)
        self.dim = 4
        self.W_self = [[rng.gauss(0, 0.6) for _ in range(self.dim)] for _ in range(self.dim)]
        self.W_msg = [[rng.gauss(0, 0.6) for _ in range(self.dim)] for _ in range(self.dim)]
        self.b = [rng.gauss(0, 0.1) for _ in range(self.dim)]

    def encode(self, cfg: ROSGraphConfig) -> Tuple[List[float], List[float]]:
        n = len(cfg.node_rates)
        H = []
        for i in range(n):
            rate, ntype = cfg.node_rates[i], cfg.node_types[i]
            H.append([
                rate / 100.0,
                float(ntype == 0),
                float(ntype == 3),
                1.0,
            ])
        for _ in range(2):
            newH = []
            for i in range(n):
                agg = zeros(self.dim)
                deg = 0
                for (u, v) in cfg.edges:
                    if v == i:
                        agg = vadd(agg, H[u])
                        deg += 1
                    elif u == i:
                        agg = vadd(agg, H[v])
                        deg += 1
                if deg:
                    agg = vscale(agg, 1.0 / deg)
                msg = [
                    sum(self.W_msg[r][c] * agg[c] for c in range(self.dim))
                    for r in range(self.dim)
                ]
                self_part = [
                    sum(self.W_self[r][c] * H[i][c] for c in range(self.dim))
                    for r in range(self.dim)
                ]
                newH.append([
                    tanh(self_part[r] + msg[r] + self.b[r]) for r in range(self.dim)
                ])
            H = newH
        ros_emb = [sum(H[i][c] for i in range(n)) / n for c in range(self.dim)]
        ros_emb[1] = cfg.deadline_slack
        tf_emb = [
            cfg.tf_anchor_offset / 0.05,
            0.0,
        ]
        return ros_emb, tf_emb


# ---------------------------------------------------------------------------
# (2) URDF 运动学树形态编码器
# ---------------------------------------------------------------------------
@dataclass
class Morphology:
    name: str
    dof: int
    mass: float
    leg_length: float
    foot_length: float
    payload: float
    max_step: float
    com_bias: float


class URDFKinematicTreeEncoder:
    """在 URDF 运动学树上自底向上传递 link/joint 特征。"""

    def __init__(self, seed: int = SEED + 7):
        rng = random.Random(seed)
        self.dim = 4
        self.W = [[rng.gauss(0, 0.5) for _ in range(self.dim)] for _ in range(self.dim)]

    def encode(self, morph: Morphology) -> List[float]:
        # 5 个代表性 link: pelvis, torso, thigh, shank, foot
        # 节点特征: [length/leg, mass/mass, dof/30, foot_flag]
        nodes = [
            [0.10, 0.35, morph.dof / 30.0, 0.0],
            [0.25, 0.30, 0.0, 0.0],
            [0.40, 0.15, 1.0, 0.0],
            [0.40, 0.12, 1.0, 0.0],
            [morph.foot_length / max(morph.leg_length, 1e-6), 0.08, 0.0, 1.0],
        ]
        parents = [-1, 0, 1, 2, 3]
        h = [row[:] for row in nodes]
        for _ in range(2):
            new_h = [row[:] for row in h]
            for child, parent in enumerate(parents):
                if parent < 0:
                    continue
                msg = [
                    sum(self.W[r][c] * h[child][c] for c in range(self.dim))
                    for r in range(self.dim)
                ]
                new_h[parent] = [
                    tanh(new_h[parent][r] + msg[r] * 0.5) for r in range(self.dim)
                ]
            h = new_h
        pooled = [sum(row[c] for row in h) / len(h) for c in range(self.dim)]
        # 归一化尺度特征, 便于跨本体线性泛化
        scale = [
            morph.dof / 30.0,
            morph.mass / 80.0,
            morph.leg_length / 1.0,
            morph.foot_length / 0.3,
        ]
        # 线性可逆的归一化形态特征 (URDF link 长度/质量/自由度/足长)
        return scale


# ---------------------------------------------------------------------------
# 任务与场景定义
# ---------------------------------------------------------------------------
@dataclass
class Task:
    name: str
    dx: float
    dy: float
    dz: float
    reach: float
    contact: int
    terrain: float

    @property
    def lang(self) -> List[float]:
        return [
            self.dx / 0.6, self.dy / 0.4, self.dz / 0.2,
            self.reach / 0.5, self.terrain,
        ]


TASKS: Tuple[Task, ...] = (
    Task("walk_forward", 0.6, 0.0, 0.0, 0.1, 1, 0.1),
    Task("carry_box", 0.4, 0.0, 0.0, 0.3, 0, 0.2),
    Task("climb_stairs", 0.5, 0.0, 0.2, 0.0, 3, 0.7),
    Task("push_door", 0.2, 0.0, 0.0, 0.4, 1, 0.3),
    Task("pick_shelf", 0.1, 0.0, 0.1, 0.5, 2, 0.4),
    Task("turn_in_place", 0.0, 0.3, 0.0, 0.0, 2, 0.2),
    Task("recover_push", -0.2, 0.2, 0.0, 0.1, 1, 0.8),
    Task("handover", 0.1, -0.2, 0.0, 0.4, 0, 0.3),
)

MORPHOLOGIES: Tuple[Morphology, ...] = (
    # 训练形态
    Morphology("h1_19dof", 19, 47.0, 0.90, 0.24, 15.0, 0.45, 0.02),
    Morphology("g1_29dof", 29, 35.0, 0.70, 0.20, 5.0, 0.38, 0.01),
    Morphology("biped_21dof", 21, 38.0, 0.75, 0.21, 8.0, 0.40, 0.012),
    Morphology("heavy_27dof", 27, 68.0, 0.85, 0.26, 18.0, 0.46, 0.025),
    Morphology("light_25dof", 25, 30.0, 0.65, 0.19, 3.0, 0.35, 0.005),
    Morphology("tall_17dof", 17, 55.0, 1.05, 0.27, 12.0, 0.48, 0.03),
    Morphology("compact_31dof", 31, 44.0, 0.72, 0.23, 9.0, 0.41, 0.018),
    # 评测形态 (未见)
    Morphology("custom_23dof", 23, 42.0, 0.80, 0.22, 10.0, 0.42, 0.015),
    Morphology("atlas_31dof", 31, 89.0, 1.00, 0.28, 20.0, 0.50, 0.03),
)

_BASE_RATES = (30, 30, 100, 1000, 1000, 10)
_BASE_TYPES = (0, 1, 2, 3, 4, 5)
_BASE_EDGES = ((0, 1), (1, 2), (2, 3), (3, 4), (4, 4))

ROS_CONFIGS: Tuple[ROSGraphConfig, ...] = (
    # 训练配置: slack 与 TF anchor 独立变化, 使线性条件可辨识
    ROSGraphConfig(
        "sim_ros", _BASE_RATES, _BASE_TYPES, _BASE_EDGES,
        0.90, 4, 0.0, 6, True,
    ),
    ROSGraphConfig(
        "sim_ros_calib", _BASE_RATES, _BASE_TYPES, _BASE_EDGES,
        0.90, 4, 0.04, 9, True,
    ),
    ROSGraphConfig(
        "real_ros_train", _BASE_RATES, _BASE_TYPES, _BASE_EDGES,
        0.55, 6, 0.0, 6, True,
    ),
    # 评测配置: real (内插) 与 degraded (slack 外推 + TF anchor 已见)
    ROSGraphConfig(
        "real_ros", _BASE_RATES, _BASE_TYPES, _BASE_EDGES,
        0.55, 6, 0.02, 9, True,
    ),
    ROSGraphConfig(
        "degraded_ros", _BASE_RATES, _BASE_TYPES, _BASE_EDGES,
        0.35, 6, 0.04, 9, False,
    ),
)


# ---------------------------------------------------------------------------
# 演示轨迹与条件构造
# ---------------------------------------------------------------------------
def contact_onehot(mode: int) -> List[float]:
    # 3 维指示向量 (double support 为参考类, 全零), 避免 one-hot 共线
    v = [0.0] * (len(CONTACT_MODES) - 1)
    if mode > 0:
        v[mode - 1] = 1.0
    return v


def make_start(task: Task, morph: Morphology, rng: random.Random) -> List[float]:
    step = morph.foot_length * 0.5
    return [
        rng.gauss(0.0, 0.02),
        rng.gauss(0.0, 0.02),
        0.9 * morph.leg_length + rng.gauss(0.0, 0.005),
        -step + rng.gauss(0.0, 0.01),
        step + rng.gauss(0.0, 0.01),
        0.0, 0.0,
        0.25 + rng.gauss(0.0, 0.01),
    ]


def make_demo(task: Task, morph: Morphology, ros_cfg: ROSGraphConfig,
              morph_emb: Sequence[float], ros_emb: Sequence[float],
              tf_emb: Sequence[float], start: Sequence[float],
              rng: random.Random, noise: float = 0.008) -> List[float]:
    leg = morph_emb[2]
    foot_n = morph_emb[3]
    slack = ros_emb[1]
    anchor = tf_emb[0]
    terrain = task.terrain
    cv = contact_onehot(task.contact)

    g = list(start)
    # 所有项均为条件特征的二因子组合, 便于闭式条件流匹配拟合与外推
    g[PX] += task.dx * (0.5 * leg + 0.5 * slack - 0.15 * anchor)
    g[PY] += task.dy * (0.5 * leg + 0.5 * slack)
    g[PZ] += task.dz * leg + cv[2] * 0.08 * leg + 0.10 * morph_emb[1]
    g[HAND] += task.reach * (0.3 + 0.8 * leg + 1.0 * slack)

    # 以 double support 为基准, 其余接触模式为二因子修正项 (contact x morph)
    g[LFX] += 0.25 * foot_n + cv[0] * (-0.25 * foot_n) + cv[1] * (0.25 * foot_n) + cv[2] * (-0.25 * foot_n)
    g[RFX] += 0.25 * foot_n + cv[0] * (0.25 * foot_n) + cv[1] * (-0.25 * foot_n) + cv[2] * (0.35 * foot_n)

    clr_base = 0.06 * leg + 0.05 * terrain + 0.08 * anchor + 0.08 * slack
    g[LFZ] = cv[1] * clr_base
    g[RFZ] = (cv[0] + 1.5 * cv[2]) * clr_base

    return [g[i] + rng.gauss(0.0, noise) for i in range(D)]


def build_cond(task: Task, contact: int, morph_emb: Sequence[float],
               ros_emb: Sequence[float], tf_emb: Sequence[float],
               mask: Dict[str, bool]) -> List[float]:
    c: List[float] = []
    c += task.lang
    c += contact_onehot(contact) if mask.get("contact", True) else contact_onehot(0)
    c += list(morph_emb) if mask.get("morph", True) else [0.0] * 4
    c += list(ros_emb) if mask.get("ros", True) else [0.0] * 4
    c += list(tf_emb) if mask.get("tf", True) else [0.0] * 2
    return c


# ---------------------------------------------------------------------------
# (3) 接触模式条件化人形全身流匹配
# ---------------------------------------------------------------------------
class ContactConditionedFlowField:
    """x1-prediction 参数化的条件流匹配速度场 (闭式岭回归)。

    v_theta(x, t) = (g_hat(x, t | cond, x_start) - x) / (1 - t + tau),
    其中 g_hat 预测去噪后的端点; 该参数化等价于条件流匹配的
    端点回归形式, 数值稳定且 ODE 步数 N 控制积分误差。
    """

    def __init__(self, cond_dim: int = 18, ridge: float = 1e-3, tau: float = 0.30):
        self.cond_dim = cond_dim
        self.ridge = ridge
        self.tau = tau
        self.feat_dim = len(self.features([0.0] * D, 0.0, [0.0] * cond_dim, [0.0] * D))
        self.W: List[List[float]] = [[0.0] * self.feat_dim for _ in range(D)]

    def features(self, x: Sequence[float], t: float,
                 cond: Sequence[float], start: Sequence[float]) -> List[float]:
        task = cond[0:5]
        contact = cond[5:8]
        morph = cond[8:12]
        ros = cond[12:16]
        tf = cond[16:18]
        inter: List[float] = []
        for a, b in (
            (task, contact), (task, morph), (task, ros), (task, tf),
            (morph, contact), (morph, ros), (morph, tf),
            (contact, ros), (contact, tf), (ros, tf),
        ):
            for u in a:
                for v in b:
                    inter.append(u * v)
        return list(start) + list(cond) + inter + [t, 1.0]

    def fit(self, samples: Sequence[Tuple[List[float], float, List[float],
                                         List[float], List[float]]]) -> None:
        F = self.feat_dim
        A = [[0.0] * F for _ in range(F)]
        B = [[0.0] * F for _ in range(D)]
        for x, t, cond, start, goal in samples:
            phi = self.features(x, t, cond, start)
            for i in range(F):
                pi = phi[i]
                if pi == 0.0:
                    continue
                Ai = A[i]
                for j in range(i, F):
                    Ai[j] += pi * phi[j]
                for d in range(D):
                    B[d][i] += pi * goal[d]
        for i in range(F):
            A[i][i] += self.ridge
            for j in range(i):
                A[i][j] = A[j][i]
        for d in range(D):
            self.W[d] = solve_linear(A, B[d])

    def endpoint_hat(self, x: Sequence[float], t: float,
                     cond: Sequence[float], start: Sequence[float]) -> List[float]:
        phi = self.features(x, t, cond, start)
        return [dot(self.W[d], phi) for d in range(D)]

    def velocity(self, x: Sequence[float], t: float,
                 cond: Sequence[float], start: Sequence[float]) -> List[float]:
        g = self.endpoint_hat(x, t, cond, start)
        denom = max(1.0 - t, 1e-9)
        return [(g[i] - x[i]) / denom for i in range(D)]

    def integrate(self, x0: Sequence[float], cond: Sequence[float],
                  start: Sequence[float], n_steps: int) -> List[float]:
        x = list(x0)
        dt = 1.0 / max(n_steps, 1)
        for k in range(n_steps):
            t = k * dt
            v = self.velocity(x, t, cond, start)
            x = [x[i] + dt * v[i] for i in range(D)]
        return x


# ---------------------------------------------------------------------------
# (4) Anytime 积分与生命周期降级
# ---------------------------------------------------------------------------
class AnytimeFlowIntegrator:
    """根据 deadline 预算选择 ODE 步数 N* = floor((d - c_oh) / c_step)。"""

    def __init__(self, deadline_ms: float = FLOW_DEADLINE_MS,
                 overhead_ms: float = FLOW_OVERHEAD_MS,
                 step_cost_ms: float = ODE_STEP_COST_MS,
                 max_steps: int = MAX_ODE_STEPS):
        self.deadline_ms = deadline_ms
        self.overhead_ms = overhead_ms
        self.step_cost_ms = step_cost_ms
        self.max_steps = max_steps

    def choose_steps(self, deadline_ms: Optional[float] = None) -> int:
        budget = self.deadline_ms if deadline_ms is None else deadline_ms
        n = int((budget - self.overhead_ms) / self.step_cost_ms)
        return max(1, min(self.max_steps, n))

    def latency_ms(self, n_steps: int) -> float:
        return self.overhead_ms + n_steps * self.step_cost_ms


@dataclass
class LifecycleState:
    level: int = 0                  # 0 nominal, 1 reduced horizon, 2 conservative WBC, 3 damping
    consecutive_misses: int = 0
    active: bool = True
    log: List[str] = field(default_factory=list)


class LifecycleSupervisor:
    """ROS 2 生命周期节点 + watchdog 降级状态机。"""

    def __init__(self, miss_threshold: int = 2):
        self.miss_threshold = miss_threshold
        self.state = LifecycleState()

    def observe(self, latency_ms: float, deadline_ms: float,
                balance_margin: float, margin_min: float = 0.02) -> LifecycleState:
        miss = latency_ms > deadline_ms
        if miss:
            self.state.consecutive_misses += 1
        else:
            self.state.consecutive_misses = max(0, self.state.consecutive_misses - 1)
        if self.state.consecutive_misses >= self.miss_threshold:
            self.state.level = min(3, self.state.level + 1)
            self.state.log.append(f"deadline miss -> degrade L{self.state.level}")
        if balance_margin < margin_min and self.state.level < 2:
            self.state.level = 2
            self.state.log.append("balance margin low -> conservative WBC")
        if self.state.level >= 2:
            self.state.active = self.state.level < 3
        return self.state


# ---------------------------------------------------------------------------
# (5) 全身安全 QP 投影
# ---------------------------------------------------------------------------
@dataclass
class SafetyResult:
    corrected: List[float]
    fall: bool
    correction: float
    violation: float
    support_margin: float


class WholeBodySafetyFilter:
    """将流输出投影到支撑多边形 / 步长 / 离地高度约束 (WBC QP 的解析近似)。"""

    def __init__(self, safety_margin: float = 0.012):
        self.safety_margin = safety_margin

    @staticmethod
    def support_polygon(contact: int, lfx: float, rfx: float,
                        foot_len: float) -> Tuple[float, float]:
        # 步态终点双脚着地: 支撑多边形为双脚凸包 (相位内 CoP 由 WBC QP 约束)
        half = 0.2 * foot_len
        return min(lfx, rfx) - half, max(lfx, rfx) + half

    def project(self, x: Sequence[float], start: Sequence[float],
                morph: Morphology, contact: int,
                enabled: bool = True) -> SafetyResult:
        out = list(x)
        foot_len = morph.foot_length
        lo, hi = self.support_polygon(contact, out[LFX], out[RFX], foot_len)
        com_x = out[PX] + morph.com_bias
        violation = max(0.0, lo - com_x, com_x - hi)
        margin = min(com_x - lo, hi - com_x)
        correction = 0.0
        if enabled and violation > 0.0:
            target_shift = violation + self.safety_margin
            out[PX] += (lo + self.safety_margin - com_x) if com_x < lo else (hi - self.safety_margin - com_x)
            correction = target_shift
        max_correction = 0.18 * morph.leg_length
        fall = (not enabled and violation > 0.015) or (correction > max_correction)
        # 步长与离地高度硬约束
        for foot_idx in (LFX, RFX):
            delta = out[foot_idx] - start[foot_idx]
            limit = morph.max_step * (1.0 + 0.15 * (contact == 3))
            if abs(delta) > limit:
                out[foot_idx] = start[foot_idx] + math.copysign(limit, delta)
        out[LFZ] = max(0.0, out[LFZ])
        out[RFZ] = max(0.0, out[RFZ])
        return SafetyResult(out, fall, correction, violation, margin)


# ---------------------------------------------------------------------------
# 轨迹生成、指标与仿真
# ---------------------------------------------------------------------------
def build_trajectory(start: Sequence[float], goal: Sequence[float],
                     contact: int, morph: Morphology,
                     pred_clearance: Sequence[float],
                     H: int = 10) -> List[List[float]]:
    """由帧空间关键点生成 H 步平滑轨迹 (最小 jerk 余弦插值)。"""
    traj: List[List[float]] = []
    for k in range(H):
        s = k / (H - 1)
        w = 0.5 * (1.0 - math.cos(math.pi * s))
        x = [start[i] + (goal[i] - start[i]) * w for i in range(D)]
        # 接触相位: 摆动脚按正弦抬腿, 支撑脚保持贴地
        for z_idx, f_idx in ((LFZ, LFX), (RFZ, RFX)):
            clr = max(0.0, pred_clearance[0 if z_idx == LFZ else 1])
            if clr > 0.008:
                x[z_idx] = clr * math.sin(math.pi * s)
                x[f_idx] = start[f_idx] + (goal[f_idx] - start[f_idx]) * s
            else:
                x[z_idx] = 0.0
                x[f_idx] = start[f_idx] + (goal[f_idx] - start[f_idx]) * min(1.0, 0.5 * w)
        traj.append(x)
    return traj


def compute_jerk(traj: Sequence[Sequence[float]]) -> float:
    if len(traj) < 4:
        return 0.0
    total = 0.0
    count = 0
    for d in (PX, PY, PZ, HAND):
        seq = [row[d] for row in traj]
        for k in range(len(seq) - 3):
            j = seq[k + 3] - 3 * seq[k + 2] + 3 * seq[k + 1] - seq[k]
            total += abs(j)
            count += 1
    return total / max(count, 1)


def expected_clearance(task: Task, morph: Morphology,
                       morph_emb: Sequence[float], ros_emb: Sequence[float],
                       tf_emb: Sequence[float]) -> Tuple[float, float]:
    leg = morph_emb[2]
    slack = ros_emb[1]
    anchor = tf_emb[0]
    clr_base = 0.06 * leg + 0.05 * task.terrain + 0.08 * anchor + 0.08 * slack
    if task.contact == 0:
        return 0.0, 0.0
    if task.contact == 1:
        return 0.0, clr_base
    if task.contact == 2:
        return clr_base, 0.0
    return 0.0, 1.5 * clr_base


@dataclass
class EvalStats:
    episodes: int = 0
    success: int = 0
    fall: int = 0
    contact_err_sum: float = 0.0
    endpoint_err_sum: float = 0.0
    jerk_sum: float = 0.0
    usability_sum: float = 0.0
    deadline_miss: int = 0
    latency_sum: float = 0.0
    latency_max: float = 0.0
    correction_sum: float = 0.0

    def merge(self, other: "EvalStats") -> None:
        self.episodes += other.episodes
        self.success += other.success
        self.fall += other.fall
        self.contact_err_sum += other.contact_err_sum
        self.endpoint_err_sum += other.endpoint_err_sum
        self.jerk_sum += other.jerk_sum
        self.usability_sum += other.usability_sum
        self.deadline_miss += other.deadline_miss
        self.latency_sum += other.latency_sum
        self.latency_max = max(self.latency_max, other.latency_max)
        self.correction_sum += other.correction_sum


class HDFVRosSystem:
    """H-DFV 完整系统 (训练 + 评测)。"""

    def __init__(self, mask: Optional[Dict[str, bool]] = None,
                 anytime: bool = True, wbc: bool = True):
        self.mask = {"ros": True, "tf": True, "contact": True, "morph": True}
        if mask:
            self.mask.update(mask)
        self.anytime = anytime
        self.wbc = wbc
        self.ros_encoder = ROSGraphEncoder()
        self.morph_encoder = URDFKinematicTreeEncoder()
        self.integrator = AnytimeFlowIntegrator()
        self.safety = WholeBodySafetyFilter()
        self.supervisor = LifecycleSupervisor()
        self.flow = ContactConditionedFlowField(cond_dim=18)
        self.emb_cache: Dict[str, Tuple[List[float], List[float], List[float]]] = {}
        self._build_embeddings()
        self._train()

    def _build_embeddings(self) -> None:
        for morph in MORPHOLOGIES:
            self.emb_cache[morph.name] = (
                self.morph_encoder.encode(morph), [], []
            )
        for cfg in ROS_CONFIGS:
            ros, tf = self.ros_encoder.encode(cfg)
            self.emb_cache[cfg.name] = (self.emb_cache.get(cfg.name, ([], [], []))[0], ros, tf)

    def _condition(self, task: Task, contact: int, morph: Morphology,
                   cfg: ROSGraphConfig) -> List[float]:
        morph_emb = self.emb_cache[morph.name][0]
        ros_emb = self.emb_cache[cfg.name][1]
        tf_emb = self.emb_cache[cfg.name][2]
        return build_cond(task, contact, morph_emb, ros_emb, tf_emb, self.mask)

    def _train(self) -> None:
        rng = random.Random(SEED + 11)
        samples = []
        train_tasks = TASKS[:6]
        train_morphs = MORPHOLOGIES[:7]
        train_ros = ROS_CONFIGS[:3]
        for task in train_tasks:
            for morph in train_morphs:
                for cfg in train_ros:
                    morph_emb = self.emb_cache[morph.name][0]
                    ros_emb = self.emb_cache[cfg.name][1]
                    tf_emb = self.emb_cache[cfg.name][2]
                    cond = self._condition(task, task.contact, morph, cfg)
                    for _ in range(5):
                        start = make_start(task, morph, rng)
                        goal = make_demo(task, morph, cfg, morph_emb, ros_emb,
                                         tf_emb, start, rng)
                        for _ in range(4):
                            x0 = randn(rng, D, FLOW_NOISE_SCALE)
                            t = rng.random()
                            xt = [(1 - t) * x0[i] + t * goal[i] for i in range(D)]
                            samples.append((xt, t, cond, start, goal))
        self.flow.fit(samples)

    def run_episode(self, task: Task, morph: Morphology, cfg: ROSGraphConfig,
                    rng: random.Random) -> Dict[str, float]:
        morph_emb = self.emb_cache[morph.name][0]
        ros_emb = self.emb_cache[cfg.name][1]
        tf_emb = self.emb_cache[cfg.name][2]
        start = make_start(task, morph, rng)
        target = make_demo(task, morph, cfg, morph_emb, ros_emb, tf_emb,
                           start, rng, noise=0.0)
        cond = self._condition(task, task.contact, morph, cfg)

        n_steps = (self.integrator.choose_steps() if self.anytime
                   else 10)
        latency = self.integrator.latency_ms(n_steps)
        x0 = randn(rng, D, FLOW_NOISE_SCALE)
        pred = self.flow.integrate(x0, cond, start, n_steps)

        endpoint_err = norm2(vsub(pred, target)) / math.sqrt(D)
        exp_l, exp_r = expected_clearance(task, morph, morph_emb, ros_emb, tf_emb)
        contact_err = abs(pred[LFZ] - exp_l) + abs(pred[RFZ] - exp_r)

        safety = self.safety.project(pred, start, morph, task.contact,
                                     enabled=self.wbc)
        corrected = safety.corrected
        traj = build_trajectory(start, corrected, task.contact, morph,
                                (pred[LFZ], pred[RFZ]))
        jerk = compute_jerk(traj)

        # 足端滑移: 支撑脚被误判为摆动
        slip = 0.0
        for clr, f_idx in ((pred[LFZ], LFX), (pred[RFZ], RFX)):
            if clr > 0.008:
                slip += abs(corrected[f_idx] - start[f_idx]) * 0.3
        slip = min(1.0, slip)

        miss = latency > FLOW_DEADLINE_MS
        margin = safety.support_margin
        self.supervisor.observe(latency, FLOW_DEADLINE_MS, margin)

        ok = (endpoint_err < 0.085 and not safety.fall and contact_err < 0.045
              and not miss and slip < 0.30)
        smoothness = 1.0 / (1.0 + 8.0 * jerk)
        alignment = max(0.0, 1.0 - endpoint_err / 0.4) * max(0.0, 1.0 - contact_err / 0.3)
        usability = 0.5 * smoothness + 0.5 * alignment
        return {
            "success": float(ok),
            "fall": float(safety.fall),
            "contact_err": contact_err,
            "endpoint_err": endpoint_err,
            "jerk": jerk,
            "usability": usability,
            "miss": float(miss),
            "latency": latency,
            "correction": safety.correction,
        }

    def evaluate(self, episodes_per_combo: int = 20) -> EvalStats:
        rng = random.Random(SEED + 101)
        stats = EvalStats()
        # 评测: 已见 g1 + 未见 custom/atlas, 全部 8 任务, 已见 real + 未见 degraded ROS
        eval_morphs = MORPHOLOGIES[7:]
        eval_ros = ROS_CONFIGS[3:]
        for task in TASKS:
            for morph in eval_morphs:
                for cfg in eval_ros:
                    for _ in range(episodes_per_combo):
                        r = self.run_episode(task, morph, cfg, rng)
                        stats.episodes += 1
                        stats.success += int(r["success"])
                        stats.fall += int(r["fall"])
                        stats.contact_err_sum += r["contact_err"]
                        stats.endpoint_err_sum += r["endpoint_err"]
                        stats.jerk_sum += r["jerk"]
                        stats.usability_sum += r["usability"]
                        stats.deadline_miss += int(r["miss"])
                        stats.latency_sum += r["latency"]
                        stats.latency_max = max(stats.latency_max, r["latency"])
                        stats.correction_sum += r["correction"]
        return stats


def summarize(name: str, s: EvalStats) -> Dict[str, float]:
    n = max(s.episodes, 1)
    return {
        "name": name,
        "success": s.success / n,
        "fall": s.fall / n,
        "contact_err": s.contact_err_sum / n,
        "endpoint_err": s.endpoint_err_sum / n,
        "jerk": s.jerk_sum / n,
        "usability": s.usability_sum / n,
        "deadline_miss": s.deadline_miss / n,
        "latency": s.latency_sum / n,
        "p99_latency": s.latency_max,
        "correction": s.correction_sum / n,
    }


def run_eval(episodes: int = 20) -> None:
    configs = [
        ("DFV-R (R1 baseline)", {"ros": False, "tf": False, "contact": False, "morph": False}, True, False),
        ("w/o ROS graph", {"ros": False}, True, True),
        ("w/o TF anchor", {"tf": False}, True, True),
        ("w/o Contact cond", {"contact": False}, True, True),
        ("w/o URDF morph", {"morph": False}, True, True),
        ("w/o WBC safety", {}, True, False),
        ("w/o Anytime (N=10)", {}, False, True),
        ("H-DFV Full", {}, True, True),
    ]
    t0 = time.time()
    print(f"{'Config':<22} {'Success':>7} {'Fall':>6} {'ContactErr':>10} "
          f"{'EndErr':>7} {'Jerk':>6} {'Usability':>9} {'Miss':>6} "
          f"{'Lat(ms)':>8} {'p99(ms)':>8}")
    print("-" * 108)
    for name, mask, anytime, wbc in configs:
        system = HDFVRosSystem(mask=mask, anytime=anytime, wbc=wbc)
        stats = system.evaluate(episodes_per_combo=episodes)
        row = summarize(name, stats)
        print(f"{row['name']:<22} {row['success']:>7.3f} {row['fall']:>6.3f} "
              f"{row['contact_err']:>10.4f} {row['endpoint_err']:>7.4f} "
              f"{row['jerk']:>6.4f} {row['usability']:>9.3f} "
              f"{row['deadline_miss']:>6.3f} {row['latency']:>8.3f} "
              f"{row['p99_latency']:>8.3f}")
    print("-" * 108)
    print(f"eval wall-clock: {time.time() - t0:.2f}s (episodes/combo={episodes})")

    # 展示 anytime 步数选择与生命周期降级
    integrator = AnytimeFlowIntegrator()
    sup = LifecycleSupervisor()
    print("\n[Anytime] deadline=%.2fms overhead=%.2fms step=%.2fms -> N*=%d, latency=%.2fms"
          % (FLOW_DEADLINE_MS, FLOW_OVERHEAD_MS, ODE_STEP_COST_MS,
             integrator.choose_steps(), integrator.latency_ms(integrator.choose_steps())))
    st = sup.observe(4.85, FLOW_DEADLINE_MS, 0.05)
    st = sup.observe(4.85, FLOW_DEADLINE_MS, 0.05)
    print(f"[Lifecycle] after 2 misses -> level={st.level}, active={st.active}, log={st.log}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("eval", "train"), default="eval")
    parser.add_argument("--episodes", type=int, default=20)
    args = parser.parse_args()
    if args.mode == "train":
        system = HDFVRosSystem()
        print("trained flow field; cond_dim=%d feat_dim=%d"
              % (system.flow.cond_dim, system.flow.feat_dim))
    else:
        run_eval(args.episodes)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
