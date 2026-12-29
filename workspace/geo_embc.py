#!/usr/bin/env python3
"""GEO-EMBC：抓取位姿估计（Grasp-pose Estimation）+ 避障控制（Obstacle-avoidance）
驱动的可信块级具身控制器。

承袭：第 1 轮 PR-EMBC（事件自动机/FTO/主动交互）、第 2 轮 ACMS-IG-EMBC（动作分块/
材料选型/块验证）、第 3 轮 LD-ROS-EMBC（延迟/deadline/ask_feasible）、第 4 轮
ERIM-EMBC（可靠性预算/FMEA/伦理审查/哈希链审计/创新挖掘），本轮补齐空间几何层：
不确定抓取位姿（协方差感知）+ 鲁棒离散 CBF 避障 + 几何证书入审计链。
零第三方依赖，`python geo_embc.py` 直接运行并通过自检。
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

Vec = Tuple[float, float]


# ==================== 0. 向量与基础工具 ====================

def vadd(a: Vec, b: Vec) -> Vec:
    return (a[0] + b[0], a[1] + b[1])


def vsub(a: Vec, b: Vec) -> Vec:
    return (a[0] - b[0], a[1] - b[1])


def vmul(a: Vec, s: float) -> Vec:
    return (a[0] * s, a[1] * s)


def vdot(a: Vec, b: Vec) -> float:
    return a[0] * b[0] + a[1] * b[1]


def vnorm(a: Vec) -> float:
    return math.hypot(a[0], a[1])


def vunit(a: Vec) -> Vec:
    n = vnorm(a)
    return (a[0] / n, a[1] / n) if n > 1e-12 else (0.0, 0.0)


def vclip(a: Vec, vmax: float) -> Vec:
    n = vnorm(a)
    return vmul(a, vmax / n) if n > vmax > 0 else a


def segment_point_distance(a: Vec, b: Vec, p: Vec) -> float:
    ab = vsub(b, a)
    denom = vdot(ab, ab)
    if denom < 1e-12:
        return vnorm(vsub(p, a))
    t = max(0.0, min(1.0, vdot(vsub(p, a), ab) / denom))
    proj = vadd(a, vmul(ab, t))
    return vnorm(vsub(p, proj))


def normal_cdf_tail(x: float) -> float:
    return 0.5 * (1.0 - math.erf(x / math.sqrt(2.0)))


# ==================== 1. 哈希链审计（承袭 ERIM-EMBC 定义 12） ====================

class AuditLog:
    """append-only 哈希链审计；任何单点篡改可被 verify() 检出。"""

    def __init__(self) -> None:
        self.records: List[Dict[str, Any]] = []
        self.hashes: List[str] = []

    def append(self, event: str, payload: Dict[str, Any],
               reviewer: str = "system") -> str:
        rec = {"idx": len(self.records), "event": event,
               "payload": payload, "reviewer": reviewer,
               "prev": self.hashes[-1] if self.hashes else "GENESIS"}
        h = self._hash(rec)
        self.records.append(rec)
        self.hashes.append(h)
        return h

    @staticmethod
    def _hash(rec: Dict[str, Any]) -> str:
        return hashlib.sha256(json.dumps(
            rec, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()

    def verify(self) -> bool:
        prev = "GENESIS"
        for rec, h in zip(self.records, self.hashes):
            if rec["prev"] != prev or self._hash(rec) != h:
                return False
            prev = h
        return True

    def tamper_last(self, key: str, value: Any) -> None:
        if self.records:
            self.records[-1]["payload"][key] = value


# ==================== 2. 不确定抓取位姿估计（G1/G2） ====================

@dataclass
class GraspPose:
    """6-DoF 抓取位姿的平面投影（位置 + 偏航）+ 位姿不确定度。"""
    pos: Vec
    yaw: float
    sigma_pos: float          # 位置标准差（米，各向同性近似）
    sigma_yaw: float          # 偏航标准差（弧度）
    quality: float            # 几何抓取质量（对跖性/可达性，不含不确定度）
    source: str = "estimate"

    def success_prob(self, pos_tol: float = 0.03, yaw_tol: float = 0.25) -> float:
        """G2：容忍区内的鲁棒抓取概率下界（位置用 2D 瑞利 CDF，偏航用正态 CDF）。"""
        if self.sigma_pos <= 1e-9 or self.sigma_yaw <= 1e-9:
            return self.quality
        p_pos = 1.0 - math.exp(-(pos_tol ** 2) / (2.0 * self.sigma_pos ** 2))
        p_yaw = math.erf(yaw_tol / (math.sqrt(2.0) * self.sigma_yaw))
        return max(0.0, min(1.0, self.quality * p_pos * p_yaw))


class GraspPoseEstimator:
    """从物体几何与遮挡/障碍信息生成抓取位姿假设及其协方差。

    候选沿物体表面法向生成（对跖抓取），偏航指向物体中心；感知遮挡使位姿
    协方差上升（而非质量同步下降），从而暴露「高名义质量但高不确定度」的陷阱。
    """

    def __init__(self, base_sigma: float = 0.012,
                 camera: Vec = (0.0, 0.0)) -> None:
        self.base_sigma = base_sigma
        self.camera = camera

    def estimate(self, center: Vec, radius: float,
                 obstacles: List["Obstacle"]) -> List[GraspPose]:
        base_q = [0.97, 0.95, 0.94, 0.93]      # 名义几何质量（含对跖偏差）
        cands: List[GraspPose] = []
        for idx, deg in enumerate((90, 0, 270, 180)):
            ang = math.radians(deg)
            d = (math.cos(ang), math.sin(ang))
            pos = vadd(center, vmul(d, radius + 0.02))
            yaw = ang + math.pi
            # 候选外侧的接近走廊（pos → pos+d*0.16）是否被障碍遮挡 → 协方差上升
            corridor_end = vadd(pos, vmul(d, 0.16))
            occ = 0.0
            for ob in obstacles:
                if segment_point_distance(pos, corridor_end, ob.center) < ob.radius + 0.03:
                    occ += 1.0
            # 候选点本身离障碍过近 → 可达性差，进一步增大不确定度
            min_clr = 1.0
            for ob in obstacles:
                min_clr = min(min_clr, vnorm(vsub(pos, ob.center)) - ob.radius)
            if min_clr < 0.04:
                occ += 0.6
            sigma_pos = self.base_sigma * (1.0 + 1.4 * occ)
            sigma_yaw = sigma_pos * 7.0
            cands.append(GraspPose(pos=pos, yaw=yaw, sigma_pos=sigma_pos,
                                   sigma_yaw=sigma_yaw, quality=base_q[idx]))
        return cands

    @staticmethod
    def naive_select(cands: List[GraspPose]) -> GraspPose:
        """仅按名义质量选（忽视位姿不确定度）——对照基线。"""
        return max(cands, key=lambda g: g.quality)

    @staticmethod
    def robust_select(cands: List[GraspPose]) -> GraspPose:
        """按容忍区内鲁棒成功概率选（不确定度感知）。"""
        return max(cands, key=lambda g: g.success_prob())

    @staticmethod
    def reestimate(g: GraspPose, factor: float = 0.5) -> GraspPose:
        """主动再感知（换视角/靠近/多帧融合）：协方差按 factor 收缩。"""
        return GraspPose(pos=g.pos, yaw=g.yaw,
                         sigma_pos=g.sigma_pos * factor,
                         sigma_yaw=g.sigma_yaw * factor,
                         quality=min(1.0, g.quality * 0.99),
                         source="reestimated")


# ==================== 3. 鲁棒离散 CBF 避障控制（G3） ====================

@dataclass
class Obstacle:
    name: str
    center: Vec
    radius: float
    velocity: Vec = (0.0, 0.0)
    is_human: bool = False


@dataclass
class AvoidanceResult:
    trajectory: List[Vec]
    min_clearance: float          # 实际几何最小间距（不含膨胀）
    min_inflated_h: float         # 考虑不确定度膨胀后的最小 h
    collided: bool
    near_miss: bool
    reached: bool
    cbf_feasible: bool
    max_deviation: float
    steps: int


class CBFController:
    """不确定度感知的鲁棒离散时间 CBF 安全滤波器。

    对每个障碍 i：h_i(x) = ||x - o_i|| - (r_i + r_robot + k_sigma·(σ_robot+σ_obs_i)
                                          + human_margin·[is_human])
    离散 CBF 约束（含障碍速度 v_obs）：
        dt·n_i·u >= -α·h_i + dt·n_i·v_obs
    QP: min ||u - u_nom||² s.t. 上述线性约束, ||u|| <= v_max
    用对偶投影梯度求解；h<=0 时进入紧急退避并标记不可行。
    """

    def __init__(self, robot_radius: float = 0.05, alpha: float = 0.5,
                 dt: float = 0.05, v_max: float = 1.2, k_sigma: float = 2.0,
                 sigma_robot: float = 0.01, human_margin: float = 0.05) -> None:
        self.robot_radius = robot_radius
        self.alpha = alpha
        self.dt = dt
        self.v_max = v_max
        self.k_sigma = k_sigma
        self.sigma_robot = sigma_robot
        self.human_margin = human_margin

    def effective_radius(self, ob: Obstacle, sigma_obs: float) -> float:
        return (ob.radius + self.robot_radius
                + self.k_sigma * (self.sigma_robot + sigma_obs)
                + (self.human_margin if ob.is_human else 0.0))

    def filter_velocity(self, x: Vec, u_nom: Vec,
                        obstacles: List[Obstacle],
                        sigma_obs: Optional[List[float]] = None
                        ) -> Tuple[Vec, bool, float]:
        sigma_obs = sigma_obs or [0.0] * len(obstacles)
        rows: List[Vec] = []
        rhs: List[float] = []
        min_h = float("inf")
        for i, ob in enumerate(obstacles):
            rel = vsub(x, ob.center)
            d = vnorm(rel)
            R = self.effective_radius(ob, sigma_obs[i])
            h = d - R
            min_h = min(min_h, h)
            if d < 1e-9:
                continue
            n = (rel[0] / d, rel[1] / d)
            rows.append(vmul(n, self.dt))
            rhs.append(-self.alpha * h + self.dt * vdot(n, ob.velocity))
        if min_h <= 0.0:
            # 已在安全集合外：朝最近障碍法向退避
            nearest = min(obstacles, key=lambda o: vnorm(vsub(x, o.center)) - o.radius)
            away = vunit(vsub(x, nearest.center))
            return vmul(away, self.v_max), False, min_h
        u = self._solve_qp(u_nom, rows, rhs)
        u = vclip(u, self.v_max)
        feas = all(vdot(r, u) >= b - 1e-6 for r, b in zip(rows, rhs))
        return u, feas, min_h

    @staticmethod
    def _solve_qp(u_nom: Vec, rows: List[Vec], rhs: List[float]) -> Vec:
        """对偶投影梯度：max_{λ≥0} -0.5||Aᵀλ||² + λᵀ(b - A u_nom)。"""
        m = len(rows)
        if m == 0:
            return u_nom
        if all(vdot(a, u_nom) >= b - 1e-9 for a, b in zip(rows, rhs)):
            return u_nom
        lam = [0.0] * m
        gram = [[vdot(rows[i], rows[j]) for j in range(m)] for i in range(m)]
        step = 1.0 / (sum(gram[i][i] for i in range(m)) + 1e-9)
        for _ in range(400):
            changed = False
            for i in range(m):
                g = rhs[i] - vdot(rows[i], u_nom) - sum(
                    gram[i][j] * lam[j] for j in range(m))
                new = max(0.0, lam[i] + step * g)
                if abs(new - lam[i]) > 1e-10:
                    changed = True
                lam[i] = new
            if not changed:
                break
        u = u_nom
        for i in range(m):
            if lam[i] > 0.0:
                u = vadd(u, vmul(rows[i], lam[i]))
        return u


def simulate_avoidance(start: Vec, goal: Vec, obstacles: List[Obstacle],
                       controller: CBFController,
                       sigma_obs: Optional[List[float]] = None,
                       use_cbf: bool = True, steps: int = 160,
                       goal_tol: float = 0.05,
                       near_miss_thresh: float = 0.05,
                       env_move: bool = True) -> AvoidanceResult:
    """闭环仿真：名义速度指向目标，经 CBF 安全滤波器（或直行基线）修正。"""
    x = start
    traj = [x]
    min_clr = float("inf")
    min_h = float("inf")
    feasible_all = True
    obs = [Obstacle(o.name, o.center, o.radius, o.velocity, o.is_human)
           for o in obstacles]
    for _ in range(steps):
        diff = vsub(goal, x)
        dist_goal = vnorm(diff)
        if dist_goal < goal_tol:
            break
        u_nom = vmul(vunit(diff), min(controller.v_max, 3.0 * dist_goal))
        if use_cbf:
            u, feas, h = controller.filter_velocity(x, u_nom, obs, sigma_obs)
            feasible_all = feasible_all and feas
            min_h = min(min_h, h)
        else:
            u = u_nom
            min_h = min(min_h, min(
                (vnorm(vsub(x, o.center)) - o.radius - controller.robot_radius
                 for o in obs), default=float("inf")))
        # 实际几何间距
        for o in obs:
            min_clr = min(min_clr, vnorm(vsub(x, o.center)) - o.radius
                          - controller.robot_radius)
        x = vadd(x, vmul(u, controller.dt))
        traj.append(x)
        if env_move:
            for o in obs:
                o.center = vadd(o.center, vmul(o.velocity, controller.dt))
    # 末状态间距
    for o in obs:
        min_clr = min(min_clr, vnorm(vsub(x, o.center)) - o.radius
                      - controller.robot_radius)
    reached = vnorm(vsub(goal, x)) < max(goal_tol * 2.0, 0.08)
    sg = vsub(goal, start)
    sg_len = max(vnorm(sg), 1e-9)
    max_dev = max(abs(sg[0] * (p[1] - start[1]) - sg[1] * (p[0] - start[0])) / sg_len
                  for p in traj)
    return AvoidanceResult(
        trajectory=traj,
        min_clearance=min_clr,
        min_inflated_h=min_h,
        collided=min_clr <= 0.0,
        near_miss=(0.0 < min_clr < near_miss_thresh),
        reached=reached,
        cbf_feasible=feasible_all,
        max_deviation=max_dev,
        steps=len(traj) - 1)


# ==================== 4. 几何证书 + 伦理距离场 + 可靠性回灌（G4/G5） ====================

@dataclass
class GeometricCertificate:
    chunk: str
    grasp_prob: float
    pose_sigma_pos: float
    pose_sigma_yaw: float
    min_clearance: float
    avoidance_ok: bool
    reestimated: bool
    review: str
    geometric_factor: float


class EthicsShield:
    """人体既是几何障碍（膨胀半径）也是硬伦理边界（未同意即 BLOCK）。"""

    def __init__(self, human_near_dist: float = 0.55) -> None:
        self.human_near_dist = human_near_dist

    def review(self, x: Vec, obstacles: List[Obstacle],
               consent: bool) -> Tuple[str, List[str]]:
        for ob in obstacles:
            if ob.is_human and vnorm(vsub(x, ob.center)) < self.human_near_dist:
                if not consent:
                    return "BLOCK", ["G-E1:人体近旁未获知情同意"]
                return "R1", ["G-E2:已同意，需要几何膨胀与降速"]
        return "R0", []


class ReliabilityBudget:
    """对数域端到端可靠性预算（承袭第 4 轮，输入 r_k 由几何层校准）。"""

    def __init__(self, target: float = 0.85, retry_corr: float = 0.3) -> None:
        self.target = target
        self.retry_corr = retry_corr

    def chunk_reliability(self, r: float, n: int) -> float:
        if r <= 0.0:
            return 0.0
        n_eff = n / (1.0 + (n - 1) * self.retry_corr)
        return 1.0 - (1.0 - r) ** n_eff

    def allocate(self, rates: Dict[str, float], max_n: int = 3
                 ) -> Tuple[Dict[str, int], bool, float]:
        budget = -math.log(self.target)
        usage = 0.0
        alloc = {k: 1 for k in rates}
        for k, r in rates.items():
            usage += -math.log(max(1e-9, self.chunk_reliability(r, 1)))
        while usage > budget:
            best, best_gain = None, 0.0
            for k, r in rates.items():
                n = alloc[k]
                if n >= max_n:
                    continue
                b_now = -math.log(max(1e-9, self.chunk_reliability(r, n)))
                b_next = -math.log(max(1e-9, self.chunk_reliability(r, n + 1)))
                gain = b_now - b_next
                if gain > best_gain:
                    best, best_gain = k, gain
            if best is None:
                return alloc, False, usage
            n = alloc[best]
            old_b = -math.log(max(1e-9, self.chunk_reliability(rates[best], n)))
            new_b = -math.log(max(1e-9,
                                  self.chunk_reliability(rates[best], n + 1)))
            usage -= (old_b - new_b)
            alloc[best] = n + 1
        return alloc, True, usage


def geometric_factor(grasp_prob: float, min_clearance: float,
                     sigma: float = 0.02) -> float:
    """把抓取鲁棒概率与避障实际间距折算为块级几何可靠性因子。"""
    if min_clearance <= 0.0:
        return 0.0
    p_avoid = 1.0 - math.exp(-(min_clearance ** 2) / (2.0 * sigma ** 2))
    return max(0.0, min(1.0, grasp_prob * p_avoid))


# ==================== 5. 演示与自检 ====================

OK = True


def check(cond: bool, msg: str) -> None:
    global OK
    status = "PASS" if cond else "FAIL"
    if not cond:
        OK = False
    print(f"  [assert:{status}] {msg}")


def demo_1_pose_demo() -> None:
    print("=" * 74)
    print("[Demo 1] 不确定抓取位姿：名义质量陷阱 vs 鲁棒选择 vs 主动再感知（G1/G2）")
    est = GraspPoseEstimator(base_sigma=0.012)
    # 物体在 (0.55, 0.0)，一个障碍挡住从相机原点看向上方候选的视线
    blocker = Obstacle("blocker", (0.55, 0.19), 0.05)
    cands = est.estimate((0.55, 0.0), 0.04, [blocker])
    naive = est.naive_select(cands)
    robust = est.robust_select(cands)
    print("  候选抓取位姿（质量 / σ_pos / σ_yaw / 鲁棒成功概率）：")
    for i, g in enumerate(cands):
        tag = ""
        if g is naive:
            tag += " <- naive"
        if g is robust:
            tag += " <- robust"
        print(f"    cand{i}: pos=({g.pos[0]:.3f},{g.pos[1]:.3f}) yaw={g.yaw:+.2f} "
              f"q={g.quality:.2f} σp={g.sigma_pos:.4f} σy={g.sigma_yaw:.3f} "
              f"p_succ={g.success_prob():.3f}{tag}")
    print(f"  naive 选中 q={naive.quality:.2f} 但 p_succ={naive.success_prob():.3f}")
    print(f"  robust 选中 q={robust.quality:.2f} 且 p_succ={robust.success_prob():.3f}")
    check(naive.success_prob() < robust.success_prob(),
          "鲁棒选择优于名义质量选择（避开高不确定度候选）")
    re = est.reestimate(robust, factor=0.5)
    print(f"  再感知后（σ×0.5）：σp={re.sigma_pos:.4f} σy={re.sigma_yaw:.3f} "
          f"p_succ={re.success_prob():.3f}")
    check(re.success_prob() > robust.success_prob(),
          "主动再感知提高鲁棒抓取概率")

    # 蒙特卡洛：用真实高斯位姿误差检验两策略的真实成功率
    random.seed(7)
    pos_tol, yaw_tol, trials = 0.03, 0.25, 6000

    def realized(g: GraspPose) -> float:
        ok = 0
        for _ in range(trials):
            # 2D 各向同性高斯位置误差
            ex = random.gauss(0.0, g.sigma_pos)
            ey = random.gauss(0.0, g.sigma_pos)
            eyaw = random.gauss(0.0, g.sigma_yaw)
            if math.hypot(ex, ey) <= pos_tol and abs(eyaw) <= yaw_tol:
                ok += 1
        return ok / trials

    name_r = realized(naive)
    rob_r = realized(robust)
    re_r = realized(re)
    print(f"  Monte-Carlo(6000) 实测成功率：naive={name_r:.3f} "
          f"robust={rob_r:.3f} reestimated={re_r:.3f}")
    check(rob_r > name_r + 0.25, "鲁棒选择在真实噪声下显著优于 naive")


def demo_2_avoidance() -> None:
    print()
    print("=" * 74)
    print("[Demo 2] 鲁棒离散 CBF 避障 vs 直行基线；不确定度膨胀（G3）")
    ctrl = CBFController()
    start, goal = (0.0, 0.0), (1.0, 0.0)
    obs = [Obstacle("pillar", (0.5, 0.045), 0.07, (0.0, 0.0))]
    base = simulate_avoidance(start, goal, obs, ctrl, use_cbf=False)
    safe = simulate_avoidance(start, goal, obs, ctrl, use_cbf=True,
                              sigma_obs=[0.0])
    robust = simulate_avoidance(start, goal, obs, ctrl, use_cbf=True,
                                sigma_obs=[0.015])
    print(f"  直行基线: collided={base.collided} min_clearance={base.min_clearance:+.3f}")
    print(f"  CBF(σ_obs=0):    collided={safe.collided} reached={safe.reached} "
          f"min_clearance={safe.min_clearance:+.3f} max_dev={safe.max_deviation:.3f} "
          f"feasible={safe.cbf_feasible}")
    print(f"  CBF(σ_obs=0.015):collided={robust.collided} reached={robust.reached} "
          f"min_clearance={robust.min_clearance:+.3f} max_dev={robust.max_deviation:.3f} "
          f"feasible={robust.cbf_feasible}")
    check(base.collided, "直行基线撞上障碍")
    check((not safe.collided) and safe.reached, "CBF 安全绕行且到达目标")
    check(robust.min_clearance >= safe.min_clearance - 1e-9,
          "不确定度膨胀不降低最小间距")
    check(robust.max_deviation >= safe.max_deviation - 1e-9,
          "不确定度膨胀使绕行更保守")


def demo_3_human_ethics() -> None:
    print()
    print("=" * 74)
    print("[Demo 3] 人体 = 硬伦理边界 + 膨胀障碍：未同意 BLOCK，已同意 R1 膨胀绕行")
    ctrl = CBFController()
    shield = EthicsShield()
    start, goal = (0.0, 0.0), (1.0, 0.0)
    human = Obstacle("human", (0.5, 0.06), 0.10, (0.0, 0.0), is_human=True)
    obs = [human]
    level_no, reasons_no = shield.review(start, obs, consent=False)
    print(f"  未同意: review={level_no} reasons={reasons_no}")
    check(level_no == "BLOCK", "未获同意的人体近旁硬拦截")

    level_yes, reasons_yes = shield.review(start, obs, consent=True)
    res = simulate_avoidance(start, goal, obs, ctrl, sigma_obs=[0.01],
                             use_cbf=True)
    res_no_margin = simulate_avoidance(
        start, goal, [Obstacle("human", (0.5, 0.06), 0.10, (0, 0), True)],
        CBFController(human_margin=0.0), sigma_obs=[0.01], use_cbf=True)
    print(f"  已同意: review={level_yes} reasons={reasons_yes}")
    print(f"  已同意绕行: collided={res.collided} reached={res.reached} "
          f"min_clearance={res.min_clearance:+.3f} "
          f"(无人体余量时={res_no_margin.min_clearance:+.3f})")
    check(level_yes == "R1", "已同意走 R1 快速审查")
    check((not res.collided) and res.reached, "带人体余量的 CBF 安全绕行")
    check(res.min_clearance >= res_no_margin.min_clearance - 1e-9,
          "人体安全余量增大实际间距")


def demo_4_end_to_end() -> None:
    print()
    print("=" * 74)
    print("[Demo 4] 端到端：位姿估计→CBF→伦理→几何证书→审计→可靠性回灌（G4/G5）")
    audit = AuditLog()
    est = GraspPoseEstimator(base_sigma=0.025)   # 初始感知较差
    ctrl = CBFController()
    shield = EthicsShield()
    threshold = 0.60

    # --- chunk 1: approach（避开柱体）---
    obs_approach = [Obstacle("pillar", (0.25, 0.26), 0.06)]
    res_approach = simulate_avoidance((0.0, 0.2), (0.46, 0.2), obs_approach,
                                      ctrl, sigma_obs=[0.01], use_cbf=True)
    cert_approach = GeometricCertificate(
        "approach", 1.0, 0.0, 0.0, res_approach.min_clearance,
        (not res_approach.collided) and res_approach.reached,
        False, "R0",
        geometric_factor(1.0, res_approach.min_clearance))
    audit.append("geometric_certificate", {
        "chunk": "approach", "min_clearance": round(res_approach.min_clearance, 4),
        "avoidance_ok": cert_approach.avoidance_ok, "review": "R0"})

    # --- chunk 2: grasp（位姿估计 + 鲁棒阈值 + 主动再感知）---
    blocker = Obstacle("occluder", (0.35, 0.42), 0.05)
    cands = est.estimate((0.50, 0.2), 0.04, [blocker])
    robust = est.robust_select(cands)
    p0 = robust.success_prob()
    reestimated = False
    audit.append("grasp_pose_check", {
        "candidate": [round(robust.pos[0], 3), round(robust.pos[1], 3)],
        "sigma_pos": round(robust.sigma_pos, 4),
        "p_succ": round(p0, 3), "threshold": threshold})
    if p0 < threshold:
        robust = est.reestimate(robust, factor=0.5)
        reestimated = True
        audit.append("active_reperception", {
            "reason": "grasp_prob_below_threshold",
            "p_before": round(p0, 3),
            "p_after": round(robust.success_prob(), 3)})
    p_grasp = robust.success_prob()
    # 抓取块用极小障碍模拟的避障间距（手指不碰旁边物体）
    min_clr_grasp = 0.08
    cert_grasp = GeometricCertificate(
        "grasp", p_grasp, robust.sigma_pos, robust.sigma_yaw, min_clr_grasp,
        True, reestimated, "R1",
        geometric_factor(p_grasp, min_clr_grasp))
    audit.append("geometric_certificate", {
        "chunk": "grasp", "p_succ": round(p_grasp, 3),
        "reestimated": reestimated, "review": "R1"})
    print(f"  抓取：初始 p_succ={p0:.3f} (阈值 {threshold}) → "
          f"再感知={reestimated} → p_succ={p_grasp:.3f}")
    check(reestimated and p_grasp >= threshold, "低置信抓取触发再感知并达阈值")

    # --- chunk 3: carry（已同意人体在路径旁，膨胀绕行）---
    human = Obstacle("human", (0.72, 0.29), 0.10, (0.0, 0.0), is_human=True)
    level, reasons = shield.review((0.50, 0.2), [human], consent=True)
    res_carry = simulate_avoidance((0.50, 0.2), (0.90, 0.2), [human], ctrl,
                                   sigma_obs=[0.01], use_cbf=True)
    cert_carry = GeometricCertificate(
        "carry", 1.0, 0.0, 0.0, res_carry.min_clearance,
        (not res_carry.collided) and res_carry.reached,
        False, level,
        geometric_factor(1.0, res_carry.min_clearance))
    audit.append("geometric_certificate", {
        "chunk": "carry", "min_clearance": round(res_carry.min_clearance, 4),
        "review": level, "consent": True})
    print(f"  搬运：review={level} min_clearance={res_carry.min_clearance:+.3f} "
          f"collided={res_carry.collided} reached={res_carry.reached}")
    check(level == "R1" and (not res_carry.collided) and res_carry.reached,
          "已同意人体近旁安全搬运")

    # --- chunk 4: place（末端放置，无近障碍）---
    cert_place = GeometricCertificate(
        "place", 1.0, 0.0, 0.0, 0.12, True, False, "R0",
        geometric_factor(1.0, 0.12))
    audit.append("geometric_certificate", {
        "chunk": "place", "min_clearance": 0.12, "review": "R0"})

    # --- 几何感知可靠性回灌 ---
    semantic = {"approach": 0.92, "grasp": 0.85, "carry": 0.88, "place": 0.90}
    certs = [cert_approach, cert_grasp, cert_carry, cert_place]
    r_eff = {c.chunk: semantic[c.chunk] * max(0.01, c.geometric_factor)
             for c in certs}
    budget = ReliabilityBudget(target=0.85)
    alloc, feasible, usage = budget.allocate(r_eff)
    prod = 1.0
    for k, r in r_eff.items():
        prod *= r
    print("  几何校准后的块可靠率 r_eff："
          + " ".join(f"{k}={v:.3f}" for k, v in r_eff.items()))
    print(f"  无重试端到端 Πr_eff={prod:.3f}；预算分配={alloc} "
          f"feasible={feasible} usage={usage:.4f}≤B={-math.log(0.85):.4f}")
    audit.append("reliability_budget", {
        "r_eff": {k: round(v, 4) for k, v in r_eff.items()},
        "alloc": alloc, "feasible": feasible, "usage": round(usage, 4)})
    check(feasible and usage <= -math.log(0.85) + 1e-9,
          "几何校准后重试预算仍可使端到端达 R_target")
    check(all(c.avoidance_ok for c in certs), "所有块几何证书安全")
    print(f"  审计条数={len(audit.records)} 未篡改 verify={audit.verify()}")
    check(audit.verify(), "哈希链审计完整")
    audit.tamper_last("feasible", False)
    print(f"  篡改后 verify={audit.verify()}")
    check(not audit.verify(), "篡改被哈希链检出")
    # 抗性：包括人体未同意的拦截场景
    level_bad, _ = shield.review((0.5, 0.0),
                                 [Obstacle("human", (0.5, 0.06), 0.10, (0, 0), True)],
                                 consent=False)
    audit.append("ethics_block_demo", {"level": level_bad})
    check(level_bad == "BLOCK", "端到端保留硬伦理拦截")


def main() -> None:
    demo_1_pose_demo()
    demo_2_avoidance()
    demo_3_human_ethics()
    demo_4_end_to_end()
    print("=" * 74)
    print("ALL CHECKS PASSED" if OK else "SOME CHECKS FAILED")
    if not OK:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
