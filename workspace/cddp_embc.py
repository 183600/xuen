#!/usr/bin/env python3
"""CCDP-EMBC: Collision-Certified Diffusion-Policy Embodied Multi-modal
Behavioral Controller.

承袭第 1 轮 PR-EMBC（事件自动机/FTO）、第 2 轮 ACMS-IG-EMBC（动作分块/块验证）、
第 3 轮 LD-ROS-EMBC（deadline/延迟自适应）、第 4 轮 ERIM-EMBC（可靠性预算/FMEA/
伦理审查/哈希链审计/痛点挖掘）。本轮引入两个灵感词：
  * 碰撞检测（Collision Detection）：对圆盘/矩形/移动人体障碍做连续碰撞检测
    （CCD，扫掠线段精确距离 + 预测不确定性膨胀），输出可审计的间隙证书；
  * 扩散策略（Diffusion Policy）：在轨迹空间上对已知高斯混合先验做精确闭式
    去噪（DDPM 前向 + 解析 MMSE 去噪器 + DDIM 采样），产生多模态候选轨迹；
    去噪步数 S 与候选数 K 由截止时间/可靠性预算共同分配（anytime diffusion）。

核心原则：**扩散只负责提议，碰撞证书负责裁决**（propose freely, certify strictly）。
零第三方依赖，`python cddp_embc.py` 直接运行并通过全部自检。
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

Point = Tuple[float, float]


# ==================== 0. 承袭基础：人像 / 审计 / 痛点 ====================


@dataclass
class Affect:
    label: str = "calm"

    @property
    def speed_cap(self) -> float:
        return {"calm": 1.0, "anxious": 0.55, "excited": 1.1,
                "fatigued": 0.7}[self.label]


class AuditLog:
    """append-only SHA-256 哈希链（承袭第 4 轮定义 12）。"""

    def __init__(self) -> None:
        self.records: List[Dict[str, Any]] = []
        self.hashes: List[str] = []

    def append(self, event: str, payload: Dict[str, Any],
               reviewer: str = "system") -> str:
        rec = {"idx": len(self.records), "event": event, "payload": payload,
               "reviewer": reviewer,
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


class PainPointTracker:
    def __init__(self) -> None:
        self.counts: Dict[str, float] = {}

    def record(self, key: str, weight: float = 1.0) -> None:
        self.counts[key] = self.counts.get(key, 0.0) + weight

    def top(self, k: int = 3) -> List[Tuple[str, float]]:
        return sorted(self.counts.items(), key=lambda x: -x[1])[:k]


# ==================== 1. 几何与连续碰撞检测（定义 16） ====================


@dataclass
class DiskObstacle:
    name: str
    center: Point
    radius: float
    velocity: Point = (0.0, 0.0)
    uncertainty: float = 0.0      # 预测半径每秒增长率（保守膨胀）
    is_human: bool = False

    def center_at(self, t: float) -> Point:
        return (self.center[0] + self.velocity[0] * t,
                self.center[1] + self.velocity[1] * t)


@dataclass
class BoxObstacle:
    name: str
    xmin: float
    xmax: float
    ymin: float
    ymax: float


@dataclass
class Trajectory:
    waypoints: List[Point]
    dt: float = 0.1
    meta: Dict[str, Any] = field(default_factory=dict)

    @property
    def duration(self) -> float:
        return (len(self.waypoints) - 1) * self.dt

    @property
    def timestamps(self) -> List[float]:
        return [i * self.dt for i in range(len(self.waypoints))]

    def scaled(self, factor: float) -> "Trajectory":
        """时间缩放（降低速度，不改变几何路径）。"""
        meta = dict(self.meta)
        meta["time_scale"] = factor
        return Trajectory(self.waypoints, self.dt * factor, meta)

    def length(self) -> float:
        return sum(math.dist(self.waypoints[i], self.waypoints[i + 1])
                   for i in range(len(self.waypoints) - 1))


def _segment_point_distance(p0: Point, p1: Point, q: Point) -> Tuple[float, float]:
    """点到线段的最小距离及线段参数 s∈[0,1]。"""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    denom = dx * dx + dy * dy
    if denom <= 1e-18:
        return math.dist(p0, q), 0.0
    s = ((q[0] - p0[0]) * dx + (q[1] - p0[1]) * dy) / denom
    s = min(1.0, max(0.0, s))
    proj = (p0[0] + s * dx, p0[1] + s * dy)
    return math.dist(proj, q), s


def _min_quadratic_on_interval(a: float, b: float, c: float,
                               lo: float, hi: float) -> Tuple[float, float]:
    if a <= 1e-15:
        # 常数或数值上退化：检查区间两端
        v_lo, v_hi = b * lo + c, b * hi + c
        return (v_lo, lo) if v_lo <= v_hi else (v_hi, hi)
    t = -b / (2.0 * a)
    t = min(hi, max(lo, t))
    return a * t * t + b * t + c, t


def segment_aabb_distance(p0: Point, p1: Point,
                          box: BoxObstacle) -> Tuple[float, float]:
    """线段到轴对齐矩形的最小距离及最近参数（分区间解析二次，精确）。"""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    ts = {0.0, 1.0}
    if abs(dx) > 1e-15:
        for bound in (box.xmin, box.xmax):
            t = (bound - p0[0]) / dx
            if 0.0 < t < 1.0:
                ts.add(t)
    if abs(dy) > 1e-15:
        for bound in (box.ymin, box.ymax):
            t = (bound - p0[1]) / dy
            if 0.0 < t < 1.0:
                ts.add(t)
    ordered = sorted(ts)
    best_val, best_t = float("inf"), 0.0
    for lo, hi in zip(ordered[:-1], ordered[1:]):
        mid = 0.5 * (lo + hi)
        xm = p0[0] + dx * mid
        ym = p0[1] + dy * mid
        if xm < box.xmin:
            ax, bx = dx, p0[0] - box.xmin
        elif xm > box.xmax:
            ax, bx = -dx, box.xmax - p0[0]
        else:
            ax, bx = 0.0, 0.0
        if ym < box.ymin:
            ay, by = dy, p0[1] - box.ymin
        elif ym > box.ymax:
            ay, by = -dy, box.ymax - p0[1]
        else:
            ay, by = 0.0, 0.0
        a = ax * ax + ay * ay
        b = 2.0 * (ax * bx + ay * by)
        c = bx * bx + by * by
        val, t = _min_quadratic_on_interval(a, b, c, lo, hi)
        if val < best_val:
            best_val, best_t = val, t
    return math.sqrt(max(0.0, best_val)), best_t


@dataclass
class Certificate:
    safe: bool
    min_clearance: float
    blocker: Optional[str]
    min_time: float
    human_clearance: float
    segments_checked: int

    def as_dict(self) -> Dict[str, Any]:
        return {"safe": self.safe,
                "min_clearance": round(self.min_clearance, 4),
                "blocker": self.blocker,
                "min_time": round(self.min_time, 3),
                "human_clearance": (round(self.human_clearance, 4)
                                    if math.isfinite(self.human_clearance) else None),
                "segments_checked": self.segments_checked}


def certify(trajectory: Trajectory,
            obstacles: Sequence[Any],
            robot_radius: float = 0.25,
            safety_margin: float = 0.15) -> Certificate:
    """连续碰撞检测：扫掠线段 vs 静态/移动圆盘与 AABB，返回最小间隙证书。"""
    wp = trajectory.waypoints
    dt = trajectory.dt
    min_clr = float("inf")
    min_time = 0.0
    blocker: Optional[str] = None
    human_clr = float("inf")
    segments_checked = max(0, len(wp) - 1)
    for i in range(len(wp) - 1):
        t0, t1 = i * dt, (i + 1) * dt
        p0, p1 = wp[i], wp[i + 1]
        for obs in obstacles:
            if isinstance(obs, DiskObstacle):
                h0 = obs.center_at(t0)
                h1 = obs.center_at(t1)
                # 相对运动线段（双方线性运动时，相对位置仍为线性）
                r0 = (p0[0] - h0[0], p0[1] - h0[1])
                r1 = (p1[0] - h1[0], p1[1] - h1[1])
                dist, s = _segment_point_distance(r0, r1, (0.0, 0.0))
                t_closest = t0 + s * (t1 - t0)
                # 不确定性按线段末端最大时刻膨胀（保守）
                inflate = obs.uncertainty * max(0.0, t1)
                eff_r = robot_radius + obs.radius + safety_margin + inflate
                clr = dist - eff_r
                if obs.is_human and clr < human_clr:
                    human_clr = clr
            else:  # BoxObstacle（静态）
                dist, s = segment_aabb_distance(p0, p1, obs)
                t_closest = t0 + s * (t1 - t0)
                clr = dist - (robot_radius + safety_margin)
                if obs.name == "human":
                    human_clr = min(human_clr, clr)
            if clr < min_clr:
                min_clr, min_time, blocker = clr, t_closest, obs.name
    return Certificate(safe=min_clr >= 0.0, min_clearance=min_clr,
                       blocker=blocker, min_time=min_time,
                       human_clearance=human_clr,
                       segments_checked=segments_checked)


def pointwise_certify(trajectory: Trajectory,
                      obstacles: Sequence[Any],
                      robot_radius: float = 0.25,
                      safety_margin: float = 0.15) -> Certificate:
    """离散路点检查（仅用于对比/消融，会漏掉路点之间的穿透）。"""
    min_clr = float("inf")
    min_time = 0.0
    blocker: Optional[str] = None
    human_clr = float("inf")
    for i, p in enumerate(trajectory.waypoints):
        t = i * trajectory.dt
        for obs in obstacles:
            if isinstance(obs, DiskObstacle):
                h = obs.center_at(t)
                clr = (math.dist(p, h)
                       - (robot_radius + obs.radius + safety_margin
                          + obs.uncertainty * max(0.0, t)))
                if obs.is_human:
                    human_clr = min(human_clr, clr)
            else:
                px = min(max(p[0], obs.xmin), obs.xmax)
                py = min(max(p[1], obs.ymin), obs.ymax)
                clr = math.dist(p, (px, py)) - (robot_radius + safety_margin)
            if clr < min_clr:
                min_clr, min_time, blocker = clr, t, obs.name
    return Certificate(safe=min_clr >= 0.0, min_clearance=min_clr,
                       blocker=blocker, min_time=min_time,
                       human_clearance=human_clr,
                       segments_checked=len(trajectory.waypoints))


# ==================== 2. 扩散策略：轨迹空间 GMM 精确去噪（定义 17） ====================


@dataclass
class TrajectoryMode:
    name: str
    prior: float
    mean_vector: List[float]
    sigma: float


class DiffusionTrajectoryPolicy:
    """闭式可复现扩散策略（解析 score 的轨迹高斯混合）。

    数据分布：p(x_0) = Σ_m π_m N(μ_m, σ_m² I)，x_0 为内部路点展平向量。
    前向：x_t = √ᾱ_t x_0 + √(1-ᾱ_t) ε（cosine schedule）。
    反向：用解析 MMSE 去噪器 E[x_0|x_t]（高斯混合后验精确闭式）执行 DDIM
    采样；采样步数 S≤T 控制计算量与多模态是否充分分离。
    """

    def __init__(self, start: Point, goal: Point, amplitude: float = 2.6,
                 n_waypoints: int = 35, dt: float = 0.1, total_steps: int = 20,
                 priors: Optional[Dict[str, float]] = None,
                 sigmas: Optional[Dict[str, float]] = None):
        self.start = start
        self.goal = goal
        self.N = n_waypoints
        self.dt = dt
        self.T = total_steps
        self.abar = [1.0] + [max(1e-4,
                                 math.cos(0.5 * math.pi * t / total_steps) ** 2)
                             for t in range(1, total_steps + 1)]
        if priors is None:
            priors = {"straight": 0.05, "upper": 0.45,
                      "lower": 0.30, "yield": 0.20}
        if sigmas is None:
            sigmas = {"straight": 0.08, "upper": 0.08,
                      "lower": 0.08, "yield": 0.08}
        specs = [
            ("straight", 0.0, 0.0),
            ("upper", amplitude, 0.0),
            ("lower", -0.78 * amplitude, 0.0),
            ("yield", amplitude, 0.25),
        ]
        self.modes: List[TrajectoryMode] = []
        for name, amp, wait in specs:
            pts = self._mode_waypoints(amp, wait)
            self.modes.append(TrajectoryMode(
                name=name, prior=priors[name],
                mean_vector=self._flatten_interior(pts),
                sigma=sigmas[name]))
        self.interior_dim = 2 * (self.N - 2)
        self._softmax_prior_norm = sum(m.prior for m in self.modes)

    def _mode_waypoints(self, amplitude: float, wait_frac: float) -> List[Point]:
        pts: List[Point] = []
        for i in range(self.N):
            s = i / (self.N - 1)
            if wait_frac > 0 and s <= wait_frac:
                u = 0.0
            else:
                u = (s - wait_frac) / (1.0 - wait_frac) if wait_frac < 1.0 else 0.0
                u = min(1.0, max(0.0, u))
            x = self.start[0] + (self.goal[0] - self.start[0]) * u
            base_y = self.start[1] + (self.goal[1] - self.start[1]) * u
            y = base_y + amplitude * math.sin(math.pi * u) ** 2
            pts.append((x, y))
        pts[0], pts[-1] = self.start, self.goal
        return pts

    def _flatten_interior(self, pts: Sequence[Point]) -> List[float]:
        vec: List[float] = []
        for p in pts[1:-1]:
            vec.append(p[0])
            vec.append(p[1])
        return vec

    def _unflatten(self, vec: Sequence[float]) -> List[Point]:
        pts: List[Point] = [self.start]
        for i in range(0, len(vec), 2):
            pts.append((vec[i], vec[i + 1]))
        pts.append(self.goal)
        return pts

    def denoise(self, x_t: Sequence[float],
                t_idx: int) -> Tuple[List[float], List[float], List[float]]:
        """精确解析去噪：返回 x0_hat, eps_hat, 后验分量责任权重。"""
        abar = self.abar[t_idx]
        sqrt_abar = math.sqrt(abar)
        dim = self.interior_dim
        log_weights: List[float] = []
        posterior_means: List[List[float]] = []
        for m in self.modes:
            var = (1.0 - abar) + abar * m.sigma * m.sigma
            diff2 = 0.0
            for j in range(dim):
                d = x_t[j] - self.sqrt_mul(sqrt_abar, m.mean_vector[j])
                diff2 += d * d
            log_w = (math.log(m.prior / self._softmax_prior_norm)
                     - 0.5 * (diff2 / var + dim * math.log(2.0 * math.pi * var)))
            log_weights.append(log_w)
            coef_x = sqrt_abar * m.sigma * m.sigma / var
            coef_mu = (1.0 - abar) / var
            posterior_means.append([
                coef_x * x_t[j] + coef_mu * m.mean_vector[j]
                for j in range(dim)])
        max_lw = max(log_weights)
        exps = [math.exp(lw - max_lw) for lw in log_weights]
        total = sum(exps)
        weights = [e / total for e in exps]
        x0_hat = [0.0] * dim
        for w, pm in zip(weights, posterior_means):
            for j in range(dim):
                x0_hat[j] += w * pm[j]
        denom_eps = math.sqrt(max(1.0 - abar, 1e-12))
        eps_hat = [(x_t[j] - sqrt_abar * x0_hat[j]) / denom_eps
                   for j in range(dim)]
        return x0_hat, eps_hat, weights

    @staticmethod
    def sqrt_mul(sqrt_abar: float, v: float) -> float:
        return sqrt_abar * v

    def sample(self, rng: random.Random, steps: int,
               init_noise: Optional[Sequence[float]] = None) -> Trajectory:
        """DDIM 采样：steps 越多，多模态分离/去噪越准确但计算越贵。"""
        if steps < 1:
            raise ValueError("steps must be >= 1")
        steps = min(steps, self.T)
        dim = self.interior_dim
        if init_noise is None:
            x = [rng.gauss(0.0, 1.0) for _ in range(dim)]
        else:
            x = list(init_noise)[:dim]
        ts = sorted(set([self.T] + [round(self.T * k / steps)
                                    for k in range(steps + 1)]), reverse=True)
        weights: List[float] = [1.0 / len(self.modes)] * len(self.modes)
        denoise_calls = 0
        for t_cur, t_prev in zip(ts[:-1], ts[1:]):
            x0_hat, eps_hat, weights = self.denoise(x, t_cur)
            denoise_calls += 1
            abar_prev = self.abar[t_prev]
            if t_prev == 0:
                x = list(x0_hat)
            else:
                sqrt_prev = math.sqrt(abar_prev)
                sqrt_noise = math.sqrt(max(0.0, 1.0 - abar_prev))
                x = [sqrt_prev * x0_hat[j] + sqrt_noise * eps_hat[j]
                     for j in range(dim)]
        pts = self._unflatten(x)
        dom_idx = max(range(len(weights)), key=lambda i: weights[i])
        return Trajectory(pts, self.dt, meta={
            "steps": steps, "denoise_calls": denoise_calls,
            "dominant_mode": self.modes[dom_idx].name,
            "mode_weights": {self.modes[i].name: round(weights[i], 3)
                             for i in range(len(self.modes))},
            "policy": "gmm_exact_ddim",
        })


# ==================== 3. 可靠性-计算预算分配（定义 18） ====================


@dataclass
class ChunkOption:
    K: int
    S: int
    cost: int
    reliability: float
    b_cost: float


@dataclass
class ComputePlan:
    specs: List[Any]
    options: List[ChunkOption]
    feasible: bool
    total_cost: int
    usage: float
    budget: float
    trace: List[Dict[str, Any]]
    compute_budget: int = 0


class ComputeReliabilityAllocator:
    """把端到端可靠性预算与 deadline 内的计算预算一起分给每个块。

    p_safe(S) 由离线标定得到（Laplace 平滑）；K 个独立候选至少一个无碰撞
    的概率为 1-(1-p_safe(S))^K；块单次有效率 r_eff = r_track * p_any。
    对数域 b = -log r_eff；贪心按 b 的边际下降 / 计算增量为每个块升级 (K,S)。
    """

    def __init__(self, p_safe_table: Dict[int, float],
                 target_reliability: float = 0.85, compute_budget: int = 320,
                 k_options: Sequence[int] = (1, 2, 4, 8),
                 s_options: Sequence[int] = (2, 4, 8, 12, 16, 20)):
        self.p_safe_table = p_safe_table
        self.target = target_reliability
        self.compute_budget = compute_budget
        self.k_options = list(k_options)
        self.s_options = list(s_options)

    def effective_reliability(self, r_track: float, K: int, S: int) -> float:
        p_safe = self.p_safe_table[S]
        p_any = 1.0 - (1.0 - p_safe) ** K
        return max(1e-9, r_track * p_any)

    def _pareto_options(self, r_track: float) -> List[ChunkOption]:
        raw: List[ChunkOption] = []
        for K in self.k_options:
            for S in self.s_options:
                r = self.effective_reliability(r_track, K, S)
                raw.append(ChunkOption(K=K, S=S, cost=K * S,
                                       reliability=r, b_cost=-math.log(r)))
        raw.sort(key=lambda o: (o.cost, -o.reliability, o.S, o.K))
        pareto: List[ChunkOption] = []
        best_b = float("inf")
        for opt in raw:
            if opt.b_cost < best_b - 1e-12:
                pareto.append(opt)
                best_b = opt.b_cost
        return pareto

    def plan(self, specs: Sequence[Any]) -> ComputePlan:
        budget = -math.log(self.target)
        all_opts = [self._pareto_options(s.r_track) for s in specs]
        idx = [0] * len(specs)
        chosen = [all_opts[i][0] for i in range(len(specs))]
        total_cost = sum(o.cost for o in chosen)
        usage = sum(o.b_cost for o in chosen)
        trace: List[Dict[str, Any]] = []
        while usage > budget:
            best = None  # (gain, i, opt, delta_cost)
            for i, spec in enumerate(specs):
                if idx[i] + 1 >= len(all_opts[i]):
                    continue
                cur = chosen[i]
                nxt = all_opts[i][idx[i] + 1]
                delta_cost = nxt.cost - cur.cost
                if total_cost + delta_cost > self.compute_budget:
                    continue
                delta_b = cur.b_cost - nxt.b_cost
                if delta_b <= 0:
                    continue
                gain = delta_b / max(1, delta_cost)
                if best is None or gain > best[0]:
                    best = (gain, i, nxt, delta_cost)
            if best is None:
                trace.append({"event": "infeasible",
                              "usage": round(usage, 4),
                              "budget": round(budget, 4),
                              "cost": total_cost})
                return ComputePlan(list(specs), chosen, False, total_cost,
                                   usage, budget, trace, self.compute_budget)
            gain, i, nxt, delta_cost = best
            prev = chosen[i]
            idx[i] += 1
            chosen[i] = nxt
            total_cost += delta_cost
            usage -= prev.b_cost - nxt.b_cost
            trace.append({
                "chunk": specs[i].name, "from": [prev.K, prev.S],
                "to": [nxt.K, nxt.S], "delta_cost": delta_cost,
                "gain_per_cost": round(gain, 5),
                "usage": round(usage, 4)})
        return ComputePlan(list(specs), chosen, True, total_cost,
                           usage, budget, trace, self.compute_budget)


# ==================== 4. 伦理审查 / FMEA 轻量接口（承袭第 4 轮） ====================


@dataclass
class EthicsRule:
    rule_id: str
    description: str
    hard: bool
    predicate: Callable[[Dict[str, Any]], bool]


def build_ethics_rules() -> List[EthicsRule]:
    return [
        EthicsRule("E1", "未经知情同意，禁止在人体近旁执行接触类动作", True,
                   lambda c: c.get("human_near", False)
                   and not c.get("consent_confirmed", False)),
        EthicsRule("E2", "脆弱物体禁止高速操作（speed_norm>0.6）", True,
                   lambda c: c.get("fragile", False)
                   and c.get("speed_norm", 0.0) > 0.6),
        EthicsRule("E3", "镜头朝向人员：触发隐私降级（软）", False,
                   lambda c: c.get("camera_facing_person", False)),
        EthicsRule("E4", "高价值财产近旁：需降速确认（软）", False,
                   lambda c: c.get("valuable_nearby", False)),
        EthicsRule("E5", "预测人体间隙小于安全阈值：降低速度/需复核（软）", False,
                   lambda c: c.get("human_clearance_near", False)),
    ]


CONTACT_TYPES = {"grasp", "handoff", "place"}


@dataclass
class ReviewVerdict:
    level: str
    decision: str
    rule_ids: List[str]
    reasons: List[str]


class EthicsReviewer:
    def __init__(self, rules: List[EthicsRule], audit: AuditLog,
                 ask_feasible: Callable[[], bool] = lambda: True):
        self.rules = rules
        self.audit = audit
        self.ask_feasible = ask_feasible

    def review(self, chunk_type: str, ctx: Dict[str, Any]) -> ReviewVerdict:
        hard_hits = [r for r in self.rules if r.hard and r.predicate(ctx)]
        soft_hits = [r for r in self.rules if not r.hard and r.predicate(ctx)]
        ids = [r.rule_id for r in soft_hits]
        if hard_hits:
            verdict = ReviewVerdict("BLOCK", "BLOCK",
                                    [r.rule_id for r in hard_hits],
                                    [r.description for r in hard_hits])
        elif chunk_type not in CONTACT_TYPES and not soft_hits:
            verdict = ReviewVerdict("R0", "PASS", [], ["白名单：非接触且无软规则"])
        elif ctx.get("new_block_type", False) or len(soft_hits) >= 2:
            feasible = self.ask_feasible()
            verdict = ReviewVerdict("R2", "NEED_HUMAN" if feasible else "DEFER",
                                    ids, ["触发全委审查"])
        else:
            verdict = ReviewVerdict("R1", "PASS", ids,
                                    ["快速清单通过" + (f"（软规则 {ids}）" if ids else "")])
        self.audit.append("ethics_review", {
            "chunk_type": chunk_type, "level": verdict.level,
            "decision": verdict.decision, "rule_ids": verdict.rule_ids},
            reviewer=f"ethics:{verdict.level}")
        return verdict


@dataclass
class FMEAEntry:
    mode: str
    severity: float
    occurrence: float
    detection: float
    mitigation: str

    @property
    def rpn(self) -> float:
        return self.severity * self.occurrence * self.detection


def build_fmea_library() -> Dict[str, FMEAEntry]:
    entries = [
        FMEAEntry("collision_human", 9, 4, 1, "time_scale_or_yield"),
        FMEAEntry("collision_static", 8, 5, 1, "resample_or_brake"),
        FMEAEntry("diffusion_mode_averaging", 7, 4, 2, "increase_denoise_steps"),
        FMEAEntry("compute_exhausted", 6, 3, 2, "degrade_brake"),
    ]
    return {e.mode: e for e in entries}


# ==================== 5. CCDP-EMBC 控制器与生命周期（定义 19） ====================


@dataclass
class ChunkSpec:
    name: str
    chunk_type: str
    start: Point
    goal: Point
    r_track: float = 0.97
    amplitude: float = 2.6
    n_waypoints: int = 35
    dt: float = 0.1


@dataclass
class ChunkResult:
    chunk: str
    decision: str
    level: str
    K: int
    S: int
    passed: bool
    selected_mode: Optional[str]
    clearance: float
    rejected_total: int
    rejected_human: int
    rejected_static: int
    mitigation: str
    time_scale: float
    audit_events: int


class CCDPController:
    def __init__(self, obstacles: Sequence[Any], robot_radius: float = 0.25,
                 safety_margin: float = 0.15, affect: Optional[Affect] = None,
                 target_reliability: float = 0.85):
        self.obstacles = list(obstacles)
        self.robot_radius = robot_radius
        self.safety_margin = safety_margin
        self.affect = affect or Affect("calm")
        self.audit = AuditLog()
        self.pain = PainPointTracker()
        self.reviewer = EthicsReviewer(build_ethics_rules(), self.audit)
        self.budget = target_reliability
        self.p_safe_table: Dict[int, float] = {}
        self.fmea = build_fmea_library()

    # ---------- 离线标定：p_safe(S) ----------
    def calibrate(self, policy: DiffusionTrajectoryPolicy,
                  steps_list: Sequence[int] = (1, 2, 4, 8, 12, 16, 20),
                  n_samples: int = 200, seed: int = 1234) -> Dict[int, float]:
        """用固定种子（跨 S 共享初始噪声，配对比较）估计单候选无碰撞率；
        p_safe 用 Laplace 平滑保守化，供预算分配器使用。"""
        table: Dict[int, float] = {}
        raw: Dict[int, float] = {}
        noise_rng = random.Random(seed)
        shared_inits = [
            [noise_rng.gauss(0.0, 1.0) for _ in range(policy.interior_dim)]
            for _ in range(n_samples)]
        for S in steps_list:
            safe = 0
            for init in shared_inits:
                tr = policy.sample(random.Random(0), S, init_noise=init)
                if certify(tr, self.obstacles, self.robot_radius,
                           self.safety_margin).safe:
                    safe += 1
            raw[S] = safe / n_samples
            table[S] = (safe + 1.0) / (n_samples + 2.0)  # Laplace 平滑
        self.p_safe_table = table
        self.calibration_raw = raw
        self.calibration_samples = n_samples
        self.audit.append("calibration", {
            "samples_per_step": n_samples,
            "p_safe_smoothed": {str(k): round(v, 4) for k, v in table.items()},
            "p_safe_raw": {str(k): round(v, 4) for k, v in raw.items()}})
        return table

    def plan(self, specs: Sequence[ChunkSpec],
             compute_budget: int = 320) -> ComputePlan:
        allocator = ComputeReliabilityAllocator(
            self.p_safe_table, target_reliability=self.budget,
            compute_budget=compute_budget)
        plan = allocator.plan(specs)
        self.audit.append("compute_reliability_alloc", {
            "target": self.budget, "feasible": plan.feasible,
            "compute_budget": compute_budget, "total_cost": plan.total_cost,
            "usage": round(plan.usage, 4),
            "alloc": [{"chunk": s.name, "K": o.K, "S": o.S,
                       "r_eff": round(o.reliability, 4)}
                      for s, o in zip(specs, plan.options)]})
        return plan

    def _hold_trajectory(self, spec: ChunkSpec) -> Trajectory:
        return Trajectory([spec.start] * spec.n_waypoints, spec.dt,
                          meta={"mode": "hold"})

    def execute_chunk(self, spec: ChunkSpec, option: ChunkOption,
                      ctx: Dict[str, Any], rng: random.Random) -> ChunkResult:
        # ---- 伦理预检（不可旁路）----
        ctx = dict(ctx)
        ctx.setdefault("speed_norm", 0.5 * self.affect.speed_cap)
        verdict = self.reviewer.review(spec.chunk_type, ctx)
        if verdict.decision == "BLOCK":
            self.pain.record(f"{spec.chunk_type}:ethics_block", 0.5)
            self.audit.append("chunk_result", {
                "chunk": spec.name, "passed": False,
                "reason": "ethics_block"})
            return ChunkResult(spec.name, "BLOCK", verdict.level, option.K,
                               option.S, False, None, -1.0, 0, 0, 0,
                               "ethics_block", 1.0, len(self.audit.records))
        if verdict.decision in ("NEED_HUMAN", "DEFER"):
            self.audit.append("chunk_result", {
                "chunk": spec.name, "passed": False,
                "reason": verdict.decision})
            return ChunkResult(spec.name, "ASK" if verdict.decision == "NEED_HUMAN"
                               else "DEFER", verdict.level, option.K, option.S,
                               False, None, 0.0, 0, 0, 0, verdict.decision,
                               1.0, len(self.audit.records))

        policy = DiffusionTrajectoryPolicy(
            spec.start, spec.goal, amplitude=spec.amplitude,
            n_waypoints=spec.n_waypoints, dt=spec.dt)
        candidates: List[Tuple[Trajectory, Certificate]] = []
        for _ in range(option.K):
            tr = policy.sample(rng, option.S)
            cert = certify(tr, self.obstacles, self.robot_radius,
                           self.safety_margin)
            candidates.append((tr, cert))

        rejected = [c for c in candidates if not c[1].safe]
        rej_human = sum(1 for _, c in rejected
                        if c.blocker and any(
                            isinstance(o, DiskObstacle) and o.is_human
                            and o.name == c.blocker
                            for o in self.obstacles))
        rej_static = len(rejected) - rej_human
        safe_cands = [c for c in candidates if c[1].safe]

        self.audit.append("diffusion_check", {
            "chunk": spec.name, "K": option.K, "S": option.S,
            "candidates": len(candidates), "safe": len(safe_cands),
            "rejected_human": rej_human, "rejected_static": rej_static,
            "clearances": [round(c.min_clearance, 3)
                           for _, c in candidates],
            "modes": [tr.meta.get("dominant_mode")
                      for tr, _ in candidates]})

        if rej_human:
            self.pain.record(f"{spec.chunk_type}:collision_human",
                             1.0 * rej_human)
        if rej_static:
            self.pain.record(f"{spec.chunk_type}:collision_static",
                             0.5 * rej_static)

        mitigation = "none"
        decision = "ACT"
        time_scale = 1.0
        passed = False
        if safe_cands:
            # 安全候选里优先选间隙最大者，其次路径更短者
            chosen, cert = max(
                safe_cands,
                key=lambda c: (c[1].min_clearance, -c[0].length()))
            mode = chosen.meta.get("dominant_mode")
            passed = True
        else:
            # 失败缓解 A：时间缩放（让动态人体先通过），再重认证
            best = max(candidates, key=lambda c: c[1].min_clearance)
            chosen = best[0]
            cert = best[1]
            mode = chosen.meta.get("dominant_mode")
            for gamma in (1.5, 2.0):
                scaled = best[0].scaled(gamma)
                cert_scaled = certify(scaled, self.obstacles,
                                      self.robot_radius, self.safety_margin)
                if cert_scaled.safe:
                    chosen, cert = scaled, cert_scaled
                    mitigation = "time_scale"
                    decision = "DEGRADE"
                    time_scale = gamma
                    passed = True
                    break
            if not passed:
                # 失败缓解 B：保守制动/原地保持，并上抛（安全中止）
                hold = self._hold_trajectory(spec)
                cert_hold = certify(hold, self.obstacles, self.robot_radius,
                                    self.safety_margin)
                if cert_hold.safe:
                    chosen, cert = hold, cert_hold
                    mitigation = "brake_hold"
                    decision = "BRAKE"
                    mode = "hold"
                else:
                    mitigation = "defer"
                    decision = "DEFER"
                    mode = None
                self.pain.record(f"{spec.chunk_type}:compute_exhausted", 1.0)
            self.audit.append("fmea_mitigation", {
                "chunk": spec.name, "mode": "collision_human" if rej_human
                else "collision_static", "mitigation": mitigation,
                "time_scale": time_scale,
                "rpn": self.fmea["collision_human" if rej_human
                                 else "collision_static"].rpn})

        cert_payload = cert.as_dict()
        cert_payload.update({"chunk": spec.name, "mode": mode,
                             "time_scale": time_scale})
        self.audit.append("collision_certificate", cert_payload)
        self.audit.append("chunk_result", {
            "chunk": spec.name, "passed": passed, "decision": decision,
            "material": None, "attempts": 1,
            "selected_clearance": round(cert.min_clearance, 4)})
        return ChunkResult(
            chunk=spec.name, decision=decision, level=verdict.level,
            K=option.K, S=option.S, passed=passed, selected_mode=mode,
            clearance=cert.min_clearance, rejected_total=len(rejected),
            rejected_human=rej_human, rejected_static=rej_static,
            mitigation=mitigation, time_scale=time_scale,
            audit_events=len(self.audit.records))


# ==================== 6. 场景与演示 ====================


def build_world() -> List[Any]:
    return [
        DiskObstacle("pillar", (4.5, 5.0), radius=0.8),
        DiskObstacle("human", (6.3, 1.5), radius=0.35,
                     velocity=(0.0, 0.9), uncertainty=0.12, is_human=True),
    ]


def build_specs() -> List[ChunkSpec]:
    return [
        ChunkSpec("chunk_0_approach", "approach", (0.5, 5.0), (2.5, 5.0),
                  r_track=0.985, amplitude=0.30),
        ChunkSpec("chunk_1_grasp", "grasp", (2.5, 5.0), (3.0, 5.0),
                  r_track=0.975, amplitude=0.20),
        ChunkSpec("chunk_2_carry", "carry", (2.5, 5.0), (8.5, 5.0),
                  r_track=0.965, amplitude=3.80),
        ChunkSpec("chunk_3_place", "place", (8.5, 5.0), (9.4, 5.0),
                  r_track=0.975, amplitude=0.20),
    ]


def demo_1_ccd_vs_pointwise() -> None:
    print("=" * 72)
    print("[Demo 1] 连续碰撞检测 vs 离散路点检查：薄墙穿透（定义 16）")
    wall = BoxObstacle("thin_wall", 5.0, 5.15, 3.0, 7.0)
    sparse = Trajectory([(2.0, 5.0), (8.0, 5.0)], dt=1.0,
                        meta={"mode": "sparse_teleport"})
    ccd = certify(sparse, [wall])
    pnt = pointwise_certify(sparse, [wall])
    print(f"  两路点轨迹 (2,5)->(8,5)，中间薄墙 x∈[5.0,5.15]")
    print(f"  离散路点检查: safe={pnt.safe} min_clearance={pnt.min_clearance:.3f}"
          f" → 漏检")
    print(f"  连续扫掠检查: safe={ccd.safe} min_clearance={ccd.min_clearance:.3f}"
          f" blocker={ccd.blocker}")
    assert pnt.safe and not ccd.safe
    # 增加几个路点仍会在半段内穿透；连续检测不依赖采样密度
    medium = Trajectory([(2.0, 5.0), (4.0, 5.0), (6.0, 5.0), (8.0, 5.0)],
                        dt=0.5)
    ccd2 = certify(medium, [wall])
    print(f"  加密到 4 路点后连续检查: safe={ccd2.safe} "
          f"min_clearance={ccd2.min_clearance:.3f}")
    assert not ccd2.safe


def demo_2_diffusion_steps_candidates(ctrl: CCDPController,
                                      policy: DiffusionTrajectoryPolicy) -> None:
    print()
    print("=" * 72)
    print("[Demo 2] 扩散策略：去噪步数 S / 候选数 K 与无碰撞率（定义 17/18）")
    print(f"  标定样本/步数={ctrl.calibration_samples}（跨 S 共享初始噪声配对）；"
          f"p_safe(S) 为 Laplace 平滑后值（括号内为原始）")
    steps = [1, 2, 4, 8, 12, 16, 20]
    print("   S   p_safe(raw)      P(≥1 safe | K=1)  K=2     K=4     K=8")
    for S in steps:
        p = ctrl.p_safe_table[S]
        raw = ctrl.calibration_raw[S]
        vals = [1.0 - (1.0 - p) ** K for K in (1, 2, 4, 8)]
        print(f"  {S:2d}  {p:.3f} ({raw:.3f})     "
              f"{vals[0]:.3f}           {vals[1]:.3f}   "
              f"{vals[2]:.3f}   {vals[3]:.3f}")
    # 低步数模式平均碰撞示例
    rng = random.Random(99)
    low = [policy.sample(rng, 1) for _ in range(20)]
    high = [policy.sample(rng, 20) for _ in range(20)]
    low_safe = sum(certify(t, ctrl.obstacles, ctrl.robot_radius,
                           ctrl.safety_margin).safe for t in low)
    high_safe = sum(certify(t, ctrl.obstacles, ctrl.robot_radius,
                            ctrl.safety_margin).safe for t in high)
    low_modes = {}
    high_modes = {}
    for t in low:
        m = t.meta["dominant_mode"]
        low_modes[m] = low_modes.get(m, 0) + 1
    for t in high:
        m = t.meta["dominant_mode"]
        high_modes[m] = high_modes.get(m, 0) + 1
    print(f"  S=1 采样20: 安全={low_safe}/20 主导后验分布={low_modes}"
          f"（低步数返回分量后验均值→多模态被平均而撞柱）")
    print(f"  S=20采样20: 安全={high_safe}/20 主导后验分布={high_modes}"
          f"（充分去噪→多模态分离，安全候选出现）")
    # 无过滤基线：直接取第一个候选
    rng2 = random.Random(2026)
    no_filter_unsafe = 0
    for _ in range(100):
        tr = policy.sample(rng2, 20)
        if not certify(tr, ctrl.obstacles, ctrl.robot_radius,
                       ctrl.safety_margin).safe:
            no_filter_unsafe += 1
    print(f"  消融（无碰撞过滤，S=20 取首个候选）: 100 次中不安全 "
          f"{no_filter_unsafe} 次 → 必须由证书裁决")
    assert low_safe <= high_safe


def demo_3_allocation(ctrl: CCDPController, specs: List[ChunkSpec]) -> ComputePlan:
    print()
    print("=" * 72)
    print("[Demo 3] 可靠性-计算预算联合分配（定义 18，R_target=0.85）")
    plan = ctrl.plan(specs, compute_budget=128)
    for spec, opt in zip(specs, plan.options):
        print(f"  {spec.name:<20s} r_track={spec.r_track:.3f} → "
              f"K={opt.K} S={opt.S} cost={opt.cost:<3d} "
              f"r_eff={opt.reliability:.4f} b={opt.b_cost:.4f}")
    print(f"  总计算消耗={plan.total_cost}≤{plan.compute_budget}；"
          f"日志预算消耗={plan.usage:.4f}≤B={plan.budget:.4f}；"
          f"feasible={plan.feasible}")
    assert plan.feasible
    # 朴素固定 K=4,S=8 对照
    naive_usage = sum(-math.log(
        0.96 * (1 - (1 - ctrl.p_safe_table[8]) ** 4)) for _ in specs)
    print(f"  朴素统一 K=4,S=8：cost={4*8*len(specs)} "
          f"usage={naive_usage:.4f} {'>' if naive_usage > plan.budget else '≤'} "
          f"B={plan.budget:.4f} → "
          f"{'可行' if naive_usage <= plan.budget else '不可行'}")
    tight = ctrl.plan(specs, compute_budget=96)
    print(f"  计算预算收紧到 96：feasible={tight.feasible} "
          f"usage={tight.usage:.4f}（超预算→走第 4 轮降级路径）")
    return plan


def demo_4_human_timescale_ethics(ctrl: CCDPController,
                                  policy: DiffusionTrajectoryPolicy) -> None:
    print()
    print("=" * 72)
    print("[Demo 4] 动态人体：时间缩放缓解 + 伦理硬拦截（定义 16/19）")
    # 伦理：未同意 → BLOCK；已同意 → R1
    v_block = ctrl.reviewer.review("handoff", {
        "human_near": True, "consent_confirmed": False, "speed_norm": 0.4})
    v_pass = ctrl.reviewer.review("handoff", {
        "human_near": True, "consent_confirmed": True, "speed_norm": 0.4})
    print(f"  未同意人体近旁: level={v_block.level} decision={v_block.decision} "
          f"rules={v_block.rule_ids}")
    print(f"  已同意人体近旁: level={v_pass.level} decision={v_pass.decision} "
          f"rules={v_pass.rule_ids}")
    assert v_block.decision == "BLOCK" and v_pass.decision == "PASS"

    # 取低轨模式（穿过人体预测路径）演示时间缩放
    lower_mean = policy.modes[2].mean_vector
    lower_tr = Trajectory(policy._unflatten(lower_mean), policy.dt,
                          meta={"dominant_mode": "lower", "mode_weights": {}})
    c0 = certify(lower_tr, ctrl.obstacles, ctrl.robot_radius,
                 ctrl.safety_margin)
    scaled = lower_tr.scaled(2.0)
    c1 = certify(scaled, ctrl.obstacles, ctrl.robot_radius,
                 ctrl.safety_margin)
    print(f"  低轨原始轨迹: safe={c0.safe} min_clearance={c0.min_clearance:.3f} "
          f"blocker={c0.blocker}")
    print(f"  时间缩放×2.0: safe={c1.safe} min_clearance={c1.min_clearance:.3f} "
          f"blocker={c1.blocker}")
    assert not c0.safe and c1.safe

    # 多模态扩散在有障碍世界里的候选裁决
    rng = random.Random(4242)
    cands = []
    for _ in range(4):
        tr = policy.sample(rng, 12)
        cands.append((tr, certify(tr, ctrl.obstacles, ctrl.robot_radius,
                                  ctrl.safety_margin)))
    print("  K=4,S=12 候选: " + " | ".join(
        f"{tr.meta['dominant_mode']}:{'safe' if c.safe else 'hit'}"
        f"({c.min_clearance:.2f})" for tr, c in cands))
    assert any(c.safe for _, c in cands)


def demo_5_end_to_end(ctrl: CCDPController, specs: List[ChunkSpec],
                      plan: ComputePlan) -> None:
    print()
    print("=" * 72)
    print("[Demo 5] 端到端回合：标定→预算→扩散→CCD→伦理→审计（定义 19）")
    ctx_list = [
        {"human_near": False},
        {"human_near": False},
        {"human_near": True, "consent_confirmed": True},
        {"human_near": False},
    ]
    rng = random.Random(20261229)
    results: List[ChunkResult] = []
    for spec, opt, ctx in zip(specs, plan.options, ctx_list):
        res = ctrl.execute_chunk(spec, opt, ctx, rng)
        results.append(res)
        print(f"  {res.chunk:<20s} K={res.K} S={res.S:<2d} "
              f"审查={res.level:<3s} 决策={res.decision:<7s} "
              f"模式={str(res.selected_mode):<8s} 间隙={res.clearance:.3f} "
              f"拒绝(h/s)={res.rejected_human}/{res.rejected_static} "
              f"缓解={res.mitigation:<10s} passed={res.passed}")
    n_pass = sum(1 for r in results if r.passed)
    print(f"  块通过 {n_pass}/{len(results)}；审计条数={len(ctrl.audit.records)}；"
          f"审计链完整={ctrl.audit.verify()}；痛点Top={ctrl.pain.top(3)}")
    assert n_pass >= 3
    assert ctrl.audit.verify()
    ctrl.audit.tamper_last("passed", False)
    print(f"  篡改最后一条后 verify={ctrl.audit.verify()}")
    assert not ctrl.audit.verify()


def demo() -> None:
    world = build_world()
    specs = build_specs()
    ctrl = CCDPController(world, target_reliability=0.85)
    carry_spec = specs[2]
    policy = DiffusionTrajectoryPolicy(
        carry_spec.start, carry_spec.goal, amplitude=carry_spec.amplitude,
        n_waypoints=carry_spec.n_waypoints, dt=carry_spec.dt)
    ctrl.calibrate(policy, n_samples=160, seed=1234)
    print("CCDP-EMBC 自检：连续碰撞检测 + 轨迹扩散策略 + 可靠性/计算预算 + 伦理/审计")
    demo_1_ccd_vs_pointwise()
    demo_2_diffusion_steps_candidates(ctrl, policy)
    plan = demo_3_allocation(ctrl, specs)
    demo_4_human_timescale_ethics(ctrl, policy)
    demo_5_end_to_end(ctrl, specs, plan)
    print("=" * 72)
    print("全部自检通过。")


if __name__ == "__main__":
    demo()
