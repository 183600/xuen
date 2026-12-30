#!/usr/bin/env python3
"""TL-CoSLAM: Trust-Loop Collaborative SLAM (可信闭环协同 SLAM)

灵感词：多机器人协作 / 同步定位与建图
纯标准库实现，零第三方依赖。

核心模块：
  1. TrustField           跨机器人信任场（Beta 证据 + 指数衰减）
  2. PoseGraphOptimizer   信任加权 + Cauchy 鲁棒核的 SE(2) 位姿图优化
  3. LoopClosureManager   闭环候选筛选、马氏门限与信任更新
  4. TrustAwareAllocator  不确定性/成本引导的协同探索分配
  5. simulate_scenario + run_experiment  多机器人仿真对比
"""
from __future__ import annotations

import math
import random
import statistics
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


# ==================== 0. 基础几何 ====================

def wrap_angle(a: float) -> float:
    return (a + math.pi) % (2.0 * math.pi) - math.pi


@dataclass
class Pose:
    x: float
    y: float
    th: float

    def copy(self) -> "Pose":
        return Pose(self.x, self.y, self.th)


def relative_pose(a: Pose, b: Pose) -> Pose:
    """b 在 a 坐标系下的相对位姿。"""
    c, s = math.cos(a.th), math.sin(a.th)
    dx, dy = b.x - a.x, b.y - a.y
    return Pose(
        c * dx + s * dy,
        -s * dx + c * dy,
        wrap_angle(b.th - a.th),
    )


def compose_pose(a: Pose, rel: Pose) -> Pose:
    """a 叠加相对位姿 rel，得到世界坐标位姿。"""
    c, s = math.cos(a.th), math.sin(a.th)
    return Pose(
        a.x + c * rel.x - s * rel.y,
        a.y + s * rel.x + c * rel.y,
        wrap_angle(a.th + rel.th),
    )


def pose_error(a: Pose, b: Pose) -> Tuple[float, float, float]:
    """位姿差（切空间近似）：[dx, dy, dtheta]。"""
    return (a.x - b.x, a.y - b.y, wrap_angle(a.th - b.th))


# ==================== 1. 信任场 ====================

class TrustField:
    """有向信任场 T[i][j]：机器人 i 对来源机器人 j 的信任度。

    使用带指数遗忘的 Beta 证据计数：
        a_ij <- rho * a_ij + success
        b_ij <- rho * b_ij + failure
        T_ij = a_ij / (a_ij + b_ij)
    rho < 1 使信任可跟随非平稳故障/恢复。
    """

    def __init__(self, robots: List[str], rho: float = 0.88, prior: float = 1.0):
        self.robots = robots
        self.rho = rho
        self.alpha: Dict[Tuple[str, str], float] = {}
        self.beta: Dict[Tuple[str, str], float] = {}
        for i in robots:
            for j in robots:
                if i != j:
                    self.alpha[(i, j)] = prior
                    self.beta[(i, j)] = prior

    def trust(self, i: str, j: str) -> float:
        a = self.alpha.get((i, j), 1.0)
        b = self.beta.get((i, j), 1.0)
        return a / (a + b)

    def update(self, i: str, j: str, success: bool) -> float:
        if i == j:
            return 1.0
        a = self.rho * self.alpha.get((i, j), 1.0) + (1.0 if success else 0.0)
        b = self.rho * self.beta.get((i, j), 1.0) + (0.0 if success else 1.0)
        self.alpha[(i, j)] = a
        self.beta[(i, j)] = b
        return a / (a + b)


# ==================== 2. 位姿图优化 ====================

@dataclass
class Factor:
    """位姿图因子：a,b 为全局位姿索引；b=-1 表示单边先验。"""
    a: int
    b: int
    measurement: Pose
    info: Tuple[float, float, float] = (16.0, 16.0, 100.0)
    weight: float = 1.0
    robust: bool = False
    cauchy_c: float = 2.0


class PoseGraphOptimizer:
    """高斯-牛顿（LM 阻尼）SE(2) 位姿图优化。

    残差：r = relative(x_a, x_b) - z（角度 wrap）。
    鲁棒闭环使用 Cauchy 权重 w * 1 / (1 + ||r||_Omega^2 / c^2)。
    """

    def __init__(self, poses: List[Pose], factors: List[Factor]):
        self.poses = [p.copy() for p in poses]
        self.factors = factors
        self._odom_info = (1.0 / (0.10 ** 2), 1.0 / (0.10 ** 2), 1.0 / (0.03 ** 2))
        self._anchor_info = (1.0 / (0.02 ** 2), 1.0 / (0.02 ** 2), 1.0 / (0.01 ** 2))

    # -- 残差与解析雅可比 --
    @staticmethod
    def _residual_and_jacobians(xa: Pose, xb: Pose, z: Pose):
        rx, ry = xb.x - xa.x, xb.y - xa.y
        c, s = math.cos(xa.th), math.sin(xa.th)
        u = c * rx + s * ry
        v = -s * rx + c * ry
        e = (u - z.x, v - z.y, wrap_angle(xb.th - xa.th - z.th))
        # d e / d x_a (3x3)
        ja = (
            (-c, -s, v),
            (s, -c, -u),
            (0.0, 0.0, -1.0),
        )
        # d e / d x_b (3x3)
        jb = (
            (c, s, 0.0),
            (-s, c, 0.0),
            (0.0, 0.0, 1.0),
        )
        return e, ja, jb

    @staticmethod
    def _solve_linear(H: List[List[float]], rhs: List[float]) -> List[float]:
        """稠密高斯消元（部分主元）。"""
        n = len(rhs)
        A = [row[:] + [rhs[i]] for i, row in enumerate(H)]
        for col in range(n):
            piv = max(range(col, n), key=lambda r: abs(A[r][col]))
            if abs(A[piv][col]) < 1e-12:
                continue
            if piv != col:
                A[col], A[piv] = A[piv], A[col]
            pv = A[col][col]
            inv = 1.0 / pv
            for j in range(col, n + 1):
                A[col][j] *= inv
            for r in range(n):
                if r == col:
                    continue
                f = A[r][col]
                if f == 0.0:
                    continue
                rowc, rowr = A[col], A[r]
                for j in range(col, n + 1):
                    rowr[j] -= f * rowc[j]
        return [A[i][n] for i in range(n)]

    def _build_normal_equations(self):
        n = len(self.poses)
        dim = 3 * n
        H = [[0.0] * dim for _ in range(dim)]
        g = [0.0] * dim
        for f in self.factors:
            xa = self.poses[f.a]
            if f.b < 0:
                info = self._anchor_info
                e = (xa.x - f.measurement.x,
                     xa.y - f.measurement.y,
                     wrap_angle(xa.th - f.measurement.th))
                j = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
                # 单边因子
                for m in range(3):
                    w = f.weight * info[m]
                    if w == 0.0:
                        continue
                    for p in range(3):
                        gp = f.a * 3 + p
                        g[gp] += w * j[m][p] * e[m]
                        for q in range(3):
                            gq = f.a * 3 + q
                            H[gp][gq] += w * j[m][p] * j[m][q]
                continue

            xb = self.poses[f.b]
            e, ja, jb = self._residual_and_jacobians(xa, xb, f.measurement)
            info = f.info
            # 鲁棒权重（IRLS Cauchy）
            w_scale = 1.0
            if f.robust:
                s = sum(info[m] * e[m] * e[m] for m in range(3))
                w_scale = 1.0 / (1.0 + s / (f.cauchy_c ** 2))
            w_total = f.weight * w_scale
            if w_total <= 1e-9:
                continue
            ia, ib = f.a * 3, f.b * 3
            for m in range(3):
                w = w_total * info[m]
                if w == 0.0:
                    continue
                em = e[m]
                jam, jbm = ja[m], jb[m]
                for p in range(3):
                    gp = ia + p
                    g[gp] += w * jam[p] * em
                    for q in range(3):
                        gq = ia + q
                        H[gp][gq] += w * jam[p] * jam[q]
                        H[gp][ib + q] += w * jam[p] * jbm[q]
                        H[ib + q][gp] += w * jbm[q] * jam[p]
                    g[ib + p] += w * jbm[p] * em
                    for q in range(3):
                        H[ib + p][ib + q] += w * jbm[p] * jbm[q]
        return H, g

    def optimize(self, iterations: int = 8, damping: float = 1e-3) -> List[Pose]:
        for _ in range(iterations):
            H, g = self._build_normal_equations()
            dim = len(g)
            for i in range(dim):
                H[i][i] += damping * max(1.0, H[i][i])
            delta = self._solve_linear(H, [-v for v in g])
            max_step = 0.0
            for idx in range(len(self.poses)):
                p = self.poses[idx]
                dx, dy, dth = delta[3 * idx], delta[3 * idx + 1], delta[3 * idx + 2]
                p.x += dx
                p.y += dy
                p.th = wrap_angle(p.th + dth)
                max_step = max(max_step, abs(dx), abs(dy), abs(dth))
            if max_step < 1e-5:
                break
        return self.poses


# ==================== 3. 闭环管理与信任更新 ====================

@dataclass
class LoopCandidate:
    cid: str
    src_robot: str      # 提出闭环的一方（被信任对象）
    tgt_robot: str      # 接受闭环的一方
    src_kf: int
    tgt_kf: int
    rel_pose: Pose      # src_kf 在 tgt_kf 系下的测量（或反之，统一即可）
    s_desc: float
    s_geo: float
    is_true: bool


@dataclass
class LoopStats:
    accepted_true: int = 0
    accepted_false: int = 0
    rejected_true: int = 0
    rejected_false: int = 0

    @property
    def accepted(self) -> int:
        return self.accepted_true + self.accepted_false

    @property
    def precision(self) -> float:
        return self.accepted_true / self.accepted if self.accepted else 1.0

    @property
    def false_accept_rate(self) -> float:
        total_false = self.accepted_false + self.rejected_false
        return self.accepted_false / total_false if total_false else 0.0

    @property
    def true_accept_rate(self) -> float:
        total_true = self.accepted_true + self.rejected_true
        return self.accepted_true / total_true if total_true else 0.0


class LoopClosureManager:
    def __init__(
        self,
        trust: TrustField,
        tau_desc: float = 0.62,
        tau_geo: float = 0.55,
        tau_trust: float = 0.42,
        chi2_gate: float = 100.0,
        use_trust: bool = True,
        use_gate: bool = True,
        use_robust: bool = True,
    ):
        self.trust = trust
        self.tau_desc = tau_desc
        self.tau_geo = tau_geo
        self.tau_trust = tau_trust
        self.chi2_gate = chi2_gate
        self.use_trust = use_trust
        self.use_gate = use_gate
        self.use_robust = use_robust
        self.stats = LoopStats()

    def _mahalanobis(self, xa: Pose, xb: Pose, z: Pose) -> float:
        # 当前估计给出的相对位姿 vs 候选测量
        r = relative_pose(xa, xb)
        dx, dy = r.x - z.x, r.y - z.y
        dth = wrap_angle(r.th - z.th)
        sigma_xy, sigma_th = 0.35, 0.12
        return (dx / sigma_xy) ** 2 + (dy / sigma_xy) ** 2 + (dth / sigma_th) ** 2

    def process(
        self,
        candidates: List[LoopCandidate],
        pose_index: Dict[Tuple[str, int], int],
        poses: List[Pose],
    ) -> List[Factor]:
        factors: List[Factor] = []
        for c in candidates:
            ia = pose_index[(c.tgt_robot, c.tgt_kf)]
            ib = pose_index[(c.src_robot, c.src_kf)]
            # 测量方向：src 在 tgt 系下 -> 用 tgt 到 src 的 relative 残差
            # 这里 rel_pose 定义为 src 相对 tgt，因此残差项 b=src, a=tgt
            maha = self._mahalanobis(poses[ia], poses[ib], c.rel_pose)
            t_score = self.trust.trust(c.tgt_robot, c.src_robot) if self.use_trust else 1.0

            quality_ok = c.s_desc >= self.tau_desc and c.s_geo >= self.tau_geo
            accept = quality_ok
            if self.use_gate and maha > self.chi2_gate:
                accept = False
            if self.use_trust and t_score < self.tau_trust:
                accept = False

            if self.use_trust:
                # 只对“通过描述子/几何质量检查”的候选做信任证据更新：
                # 质量检查失败 -> 来源不可信证据；通过但被信任门限拒绝 -> 不给证据（避免级联误杀）
                if not quality_ok:
                    self.trust.update(c.tgt_robot, c.src_robot, False)
                elif accept:
                    self.trust.update(c.tgt_robot, c.src_robot, True)
                elif maha > self.chi2_gate:
                    self.trust.update(c.tgt_robot, c.src_robot, False)

            if accept:
                if c.is_true:
                    self.stats.accepted_true += 1
                else:
                    self.stats.accepted_false += 1
                w = t_score * c.s_geo * c.s_desc if self.use_trust else 1.0
                factors.append(Factor(
                    a=ia, b=ib, measurement=c.rel_pose,
                    info=(1.0 / (0.14 ** 2), 1.0 / (0.14 ** 2), 1.0 / (0.06 ** 2)),
                    weight=max(0.05, w),
                    robust=self.use_robust,
                    cauchy_c=3.0,
                ))
            else:
                if c.is_true:
                    self.stats.rejected_true += 1
                else:
                    self.stats.rejected_false += 1
        return factors


# ==================== 4. 不确定性/成本引导分配 ====================

@dataclass
class Frontier:
    fid: str
    x: float
    y: float
    info_gain: float
    cost: float
    requires_robot: Optional[str] = None  # 需要与某机器人共享观测


class TrustAwareAllocator:
    """贪心分配（子模覆盖的 1-1/e 近似）：

        max sum_{f in A} [ ΔH(f) - lam * cost(f) ]
        s.t. 每个 frontier 至多一次；每机器人任务数 <= budget；
             需要共享观测时，对目标机器人信任 >= tau_trust。
    """

    def __init__(self, trust: TrustField, tau_trust: float = 0.42, lam: float = 0.25):
        self.trust = trust
        self.tau_trust = tau_trust
        self.lam = lam

    def assign(
        self,
        robots: List[str],
        robot_pos: Dict[str, Tuple[float, float]],
        frontiers: List[Frontier],
        budget: Dict[str, int],
        use_trust: bool = True,
    ) -> Dict[str, List[Frontier]]:
        remaining = {r: budget.get(r, 1) for r in robots}
        assignments: Dict[str, List[Frontier]] = {r: [] for r in robots}
        taken = set()
        pairs = []
        for f in frontiers:
            for r in robots:
                # 目标机器人必须是请求共享观测的机器人
                if f.requires_robot is not None:
                    if r != f.requires_robot:
                        continue
                    # 其余机器人对该机器人的信任门槛（由调用方聚合）
                    if use_trust and not all(
                        self.trust.trust(other, r) >= self.tau_trust
                        for other in robots if other != r
                    ):
                        continue
                rx, ry = robot_pos[r]
                travel = math.hypot(f.x - rx, f.y - ry)
                score = f.info_gain - self.lam * (f.cost + travel)
                if score > 0:
                    pairs.append((score, f.fid, r, f))
        pairs.sort(key=lambda z: (-z[0], z[1], z[2]))
        for score, fid, r, f in pairs:
            if fid in taken or remaining[r] <= 0:
                continue
            taken.add(fid)
            remaining[r] -= 1
            assignments[r].append(f)
        return assignments


# ==================== 5. 仿真与实验 ====================

def _gauss(rng: random.Random, sigma: float) -> float:
    return rng.gauss(0.0, sigma)


def _make_truth_paths(num_robots: int = 3, num_kf: int = 6,
                      radius: float = 3.0, center: Tuple[float, float] = (4.0, 4.0)):
    paths: List[List[Pose]] = []
    for r in range(num_robots):
        phase = 2.0 * math.pi * (r * 2) / 8.0
        traj = []
        for k in range(num_kf):
            ang = phase + 2.0 * math.pi * k / 8.0
            x = center[0] + radius * math.cos(ang) + 0.15 * r
            y = center[1] + radius * math.sin(ang) - 0.10 * r
            # 朝向沿切线
            th = wrap_angle(ang + math.pi / 2.0)
            traj.append(Pose(x, y, th))
        paths.append(traj)
    return paths


def simulate_scenario(seed: int):
    rng = random.Random(seed)
    robot_ids = ["R0", "R1", "R2"]
    faulty = "R2"
    truth = _make_truth_paths(num_robots=len(robot_ids), num_kf=6)
    n_kf = len(truth[0])

    # 里程计：真值相对位姿 + 噪声 + 轻微系统偏置（导致漂移）
    odom: Dict[Tuple[str, int], Pose] = {}
    for r_idx, rid in enumerate(robot_ids):
        bias_th = [0.045, -0.035, 0.02][r_idx]
        bias_xy = [0.05, -0.04, 0.03][r_idx]
        for k in range(n_kf - 1):
            z_true = relative_pose(truth[r_idx][k], truth[r_idx][k + 1])
            odom[(rid, k)] = Pose(
                z_true.x + bias_xy + _gauss(rng, 0.05),
                z_true.y - bias_xy * 0.5 + _gauss(rng, 0.05),
                wrap_angle(z_true.th + bias_th + _gauss(rng, 0.01)),
            )

    # 初始位姿：由里程计链式积分得到（起点已知）
    init_poses: List[Pose] = []
    pose_index: Dict[Tuple[str, int], int] = {}
    start_poses: List[Pose] = []
    for r_idx, rid in enumerate(robot_ids):
        start = truth[r_idx][0].copy()
        start_poses.append(start)
        cur = start.copy()
        for k in range(n_kf):
            pose_index[(rid, k)] = len(init_poses)
            init_poses.append(cur.copy())
            if k < n_kf - 1:
                cur = compose_pose(cur, odom[(rid, k)])

    # 构造闭环候选：近距离关键帧对为真闭环，故障机器人注入虚假闭环；
    # 同时可信机器人也会主动向故障机器人提出反向闭环（信任是有向的）。
    # 约定：src 为提出闭环的机器人，tgt 为接收方；rel_pose 为 src 在 tgt 系下位姿。
    candidates: List[LoopCandidate] = []
    cid = 0
    for i in range(len(robot_ids)):
        for j in range(i + 1, len(robot_ids)):
            for ki in range(n_kf):
                for kj in range(n_kf):
                    pi, pj = truth[i][ki], truth[j][kj]
                    dist = math.hypot(pi.x - pj.x, pi.y - pj.y)
                    if dist > 2.35:
                        continue
                    s_desc = rng.uniform(0.80, 0.99)
                    s_geo = rng.uniform(0.75, 0.99)

                    involves_faulty = (robot_ids[i] == faulty or robot_ids[j] == faulty)
                    reverse_trusted = involves_faulty and rng.random() < 0.5
                    if reverse_trusted:
                        # 可信机器人 (i) 向故障机器人 (j) 提出闭环：src=i, tgt=j
                        src_r, tgt_r = robot_ids[i], robot_ids[j]
                        src_k, tgt_k = ki, kj
                        z = relative_pose(truth[j][kj], truth[i][ki])
                        s_desc = rng.uniform(0.82, 0.99)
                        s_geo = rng.uniform(0.78, 0.99)
                        z = Pose(z.x + _gauss(rng, 0.05), z.y + _gauss(rng, 0.05),
                                 wrap_angle(z.th + _gauss(rng, 0.015)))
                        is_true = True
                    else:
                        # 正常方向：src=j, tgt=i
                        src_r, tgt_r = robot_ids[j], robot_ids[i]
                        src_k, tgt_k = kj, ki
                        z = relative_pose(truth[i][ki], truth[j][kj])
                        z = Pose(z.x + _gauss(rng, 0.05), z.y + _gauss(rng, 0.05),
                                 wrap_angle(z.th + _gauss(rng, 0.015)))
                        is_true = True
                        if robot_ids[j] == faulty:
                            # 故障注入：一部分明显错误，一部分隐蔽错误（感知别名）
                            blatant = rng.random() < 0.6
                            if blatant:
                                z = Pose(z.x + rng.choice([-1, 1]) * rng.uniform(2.2, 3.5),
                                         z.y + rng.choice([-1, 1]) * rng.uniform(1.5, 2.8),
                                         wrap_angle(z.th + rng.uniform(0.8, 1.5)))
                                s_geo = rng.uniform(0.10, 0.38)
                                s_desc = rng.uniform(0.65, 0.90)
                            else:
                                z = Pose(z.x + rng.choice([-1, 1]) * rng.uniform(1.0, 1.5),
                                         z.y + rng.choice([-1, 1]) * rng.uniform(0.7, 1.1),
                                         wrap_angle(z.th + rng.uniform(0.35, 0.55)))
                                s_geo = rng.uniform(0.68, 0.88)
                                s_desc = rng.uniform(0.75, 0.95)
                            is_true = False
                    candidates.append(LoopCandidate(
                        cid=f"L{cid}", src_robot=src_r, tgt_robot=tgt_r,
                        src_kf=src_k, tgt_kf=tgt_k, rel_pose=z,
                        s_desc=s_desc, s_geo=s_geo, is_true=is_true,
                    ))
                    cid += 1
    # 再注入若干故障机器人的纯虚假闭环（错配/幻觉）
    faulty_idx = robot_ids.index(faulty)
    for i in range(len(robot_ids)):
        if i == faulty_idx:
            continue
        for _ in range(4):
            ki = rng.randrange(n_kf)
            kj = rng.randrange(n_kf)
            z_true = relative_pose(truth[i][ki], truth[faulty_idx][kj])
            z_false = Pose(z_true.x + rng.uniform(1.5, 3.0) * rng.choice([-1, 1]),
                           z_true.y + rng.uniform(1.0, 2.2) * rng.choice([-1, 1]),
                           wrap_angle(z_true.th + rng.uniform(0.5, 1.2)))
            candidates.append(LoopCandidate(
                cid=f"L{cid}", src_robot=faulty, tgt_robot=robot_ids[i],
                src_kf=kj, tgt_kf=ki, rel_pose=z_false,
                s_desc=rng.uniform(0.70, 0.92), s_geo=rng.uniform(0.12, 0.40),
                is_true=False,
            ))
            cid += 1
        # 额外隐蔽错配（高几何内点、但相对位姿偏移），用于测试信任场的非平凡作用
        for _ in range(4):
            ki = rng.randrange(n_kf)
            kj = rng.randrange(n_kf)
            z_true = relative_pose(truth[i][ki], truth[faulty_idx][kj])
            z_false = Pose(z_true.x + rng.uniform(1.0, 1.5) * rng.choice([-1, 1]),
                           z_true.y + rng.uniform(0.7, 1.1) * rng.choice([-1, 1]),
                           wrap_angle(z_true.th + rng.uniform(0.35, 0.55)))
            candidates.append(LoopCandidate(
                cid=f"L{cid}", src_robot=faulty, tgt_robot=robot_ids[i],
                src_kf=kj, tgt_kf=ki, rel_pose=z_false,
                s_desc=rng.uniform(0.75, 0.95), s_geo=rng.uniform(0.70, 0.90),
                is_true=False,
            ))
            cid += 1
    # 打乱顺序（模拟在线到达），但保证每个故障对先出现少量明显错误
    blatant = [c for c in candidates if c.src_robot == faulty and c.s_geo < 0.45]
    others = [c for c in candidates if not (c.src_robot == faulty and c.s_geo < 0.45)]
    rng.shuffle(others)
    rng.shuffle(blatant)
    ordered = blatant[:6] + others

    # 构造基础里程计因子 + 先验因子
    base_factors: List[Factor] = []
    for r_idx, rid in enumerate(robot_ids):
        for k in range(n_kf - 1):
            ia = pose_index[(rid, k)]
            ib = pose_index[(rid, k + 1)]
            base_factors.append(Factor(
                a=ia, b=ib, measurement=odom[(rid, k)],
                info=(1.0 / (0.10 ** 2), 1.0 / (0.10 ** 2), 1.0 / (0.03 ** 2)),
                weight=1.0, robust=False,
            ))
        base_factors.append(Factor(
            a=pose_index[(rid, 0)], b=-1, measurement=start_poses[r_idx].copy(),
            info=(1.0 / (0.02 ** 2), 1.0 / (0.02 ** 2), 1.0 / (0.01 ** 2)),
            weight=1.0,
        ))

    methods = {}
    method_configs = {
        "B0_no_loop": dict(use_trust=False, use_gate=False, use_robust=False, accept_loops=False),
        "B1_naive": dict(use_trust=False, use_gate=False, use_robust=False, accept_loops=True),
        "B2_robust_no_trust": dict(use_trust=False, use_gate=True, use_robust=True, accept_loops=True),
        "B3_TL_CoSLAM": dict(use_trust=True, use_gate=True, use_robust=True, accept_loops=True),
    }

    for name, cfg in method_configs.items():
        trust = TrustField(robot_ids)
        mgr = LoopClosureManager(
            trust, use_trust=cfg["use_trust"], use_gate=cfg["use_gate"],
            use_robust=cfg["use_robust"],
        )
        poses = [p.copy() for p in init_poses]
        factors = list(base_factors)
        if cfg["accept_loops"]:
            # 注意：在真实系统中应在线交替进行；这里先分类再优化一次作为演示
            loop_factors = mgr.process(ordered, pose_index, poses)
            factors.extend(loop_factors)
        opt = PoseGraphOptimizer(poses, factors)
        final_poses = opt.optimize(iterations=10, damping=1e-3)

        # ATE：所有关键帧位置 RMSE（起点已由先验锚定）
        sq_err = []
        for r_idx, rid in enumerate(robot_ids):
            for k in range(n_kf):
                est = final_poses[pose_index[(rid, k)]]
                gt = truth[r_idx][k]
                sq_err.append((est.x - gt.x) ** 2 + (est.y - gt.y) ** 2)
        ate = math.sqrt(sum(sq_err) / len(sq_err))
        methods[name] = {
            "ate": ate,
            "stats": mgr.stats,
            "trust_obj": trust,
            "trust": {
                "R0->R1": trust.trust("R0", "R1"),
                "R1->R0": trust.trust("R1", "R0"),
                "R0->R2": trust.trust("R0", "R2"),
                "R2->R0": trust.trust("R2", "R0"),
                "R1->R2": trust.trust("R1", "R2"),
                "R2->R1": trust.trust("R2", "R1"),
            },
            "final_poses": final_poses,
        }

    # 协同探索分配演示（用最终信任场）
    trust_final = methods["B3_TL_CoSLAM"]["trust_obj"]
    rng_a = random.Random(seed + 999)
    frontiers = []
    for idx in range(10):
        frontiers.append(Frontier(
            fid=f"F{idx}", x=rng_a.uniform(0.5, 7.5), y=rng_a.uniform(0.5, 7.5),
            info_gain=rng_a.uniform(1.0, 5.0), cost=rng_a.uniform(0.2, 2.0),
            requires_robot="R2" if idx in (3, 7) else None,
        ))
    robot_pos = {"R0": (1.0, 1.0), "R1": (7.0, 1.0), "R2": (4.0, 7.0)}
    alloc = TrustAwareAllocator(trust_final, tau_trust=0.42, lam=0.25)
    assign_trust = alloc.assign(robot_ids, robot_pos, frontiers,
                                {"R0": 3, "R1": 3, "R2": 2}, use_trust=True)
    assign_untrust = alloc.assign(robot_ids, robot_pos, frontiers,
                                  {"R0": 3, "R1": 3, "R2": 2}, use_trust=False)
    gain_trust = sum(f.info_gain for fs in assign_trust.values() for f in fs)
    gain_untrust = sum(f.info_gain for fs in assign_untrust.values() for f in fs)

    return {
        "methods": methods,
        "allocation": {
            "trust_gain": gain_trust,
            "untrust_gain": gain_untrust,
            "trust_counts": {r: len(fs) for r, fs in assign_trust.items()},
            "untrust_counts": {r: len(fs) for r, fs in assign_untrust.items()},
        },
    }


def run_experiment(seeds: int = 10):
    print("=" * 72)
    print("[TL-CoSLAM] 多机器人协作 + 同步定位与建图 · 可信闭环协同 SLAM")
    print("=" * 72)
    agg = {
        "B0_no_loop": {"ate": [], "prec": [], "far": [], "tar": []},
        "B1_naive": {"ate": [], "prec": [], "far": [], "tar": []},
        "B2_robust_no_trust": {"ate": [], "prec": [], "far": [], "tar": []},
        "B3_TL_CoSLAM": {"ate": [], "prec": [], "far": [], "tar": []},
    }
    alloc_gain = {"trust": [], "untrust": []}
    last = None
    for seed in range(seeds):
        res = simulate_scenario(seed)
        last = res
        for name, info in res["methods"].items():
            agg[name]["ate"].append(info["ate"])
            st = info["stats"]
            agg[name]["prec"].append(st.precision)
            agg[name]["far"].append(st.false_accept_rate)
            agg[name]["tar"].append(st.true_accept_rate)
        alloc_gain["trust"].append(res["allocation"]["trust_gain"])
        alloc_gain["untrust"].append(res["allocation"]["untrust_gain"])

    print(f"\n[实验] {seeds} 个随机种子，3 台机器人 × 6 关键帧；故障机器人=R2")
    print(f"{'方法':<24}{'ATE(m)↓':>10}{'闭环精度↑':>12}{'误接受率↓':>12}{'真闭环接受率':>14}")
    print("-" * 72)
    for name in ["B0_no_loop", "B1_naive", "B2_robust_no_trust", "B3_TL_CoSLAM"]:
        a = agg[name]
        print(f"{name:<24}{statistics.mean(a['ate']):>10.3f}"
              f"{statistics.mean(a['prec']):>12.3f}"
              f"{statistics.mean(a['far']):>12.3f}"
              f"{statistics.mean(a['tar']):>14.3f}")

    print("\n[B3 信任场最终值（最后一轮）]")
    for k, v in last["methods"]["B3_TL_CoSLAM"]["trust"].items():
        print(f"  {k}: {v:.3f}")
    print("\n[信任感知分配 vs 非信任分配（平均信息增益）]")
    print(f"  trust-aware   = {statistics.mean(alloc_gain['trust']):.3f}")
    print(f"  trust-unaware = {statistics.mean(alloc_gain['untrust']):.3f}")

    # 理论一致性检查
    tf = TrustField(["A", "B"])
    for _ in range(5):
        tf.update("A", "B", True)
    t1 = tf.trust("A", "B")
    assert 0.5 < t1 <= 1.0
    for _ in range(10):
        tf.update("A", "B", False)
    t2 = tf.trust("A", "B")
    assert t2 < t1
    print(f"\n[一致性] 连续成功后 T={t1:.3f}；连续失败后 T={t2:.3f}（单调下降）✓")
    return agg, last


if __name__ == "__main__":
    run_experiment(10)
    print("\n" + "=" * 72)
    print("[风险] 本轮最大风险：信任场在故障机器人恢复/短期共谋时可能过度隔离，")
    print("        且信任更新依赖闭环验证门限，门限失配会造成误杀或漏放。")
    print("=" * 72)
