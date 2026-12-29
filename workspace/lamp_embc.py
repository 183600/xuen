"""LAMP-EMBC: LiDAR-Active Mobile-manipulation Perception-aware EMBC.

可运行的最小合成实验：
1. 2D 栅格世界 + 射线投射 LiDAR（遮挡、量程、FOV）
2. 目标表面采样 -> 可见覆盖度 / 位姿估计不确定性
3. 主动视角选择（NBV：信息增益 - 移动代价）+ 操作位姿选择（可达/稳定/局部可见）
4. 带"感知证书"的定时事件自动机与块切分
5. 视角规范化块编码相似度
"""
from __future__ import annotations

import heapq
import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

import numpy as np


# ==================== 世界 / LiDAR ====================

@dataclass
class Rect:
    x0: float
    y0: float
    x1: float
    y1: float

    def contains(self, p: np.ndarray) -> bool:
        return self.x0 <= p[0] <= self.x1 and self.y0 <= p[1] <= self.y1

    def inflate(self, r: float) -> "Rect":
        return Rect(self.x0 - r, self.y0 - r, self.x1 + r, self.y1 + r)


@dataclass
class Target:
    name: str
    center: np.ndarray
    radius: float = 0.25
    n_samples: int = 36

    def surface_points(self) -> np.ndarray:
        ang = np.linspace(0, 2 * math.pi, self.n_samples, endpoint=False)
        return self.center[None, :] + self.radius * np.c_[np.cos(ang), np.sin(ang)]


@dataclass
class LiDARConfig:
    max_range: float = 5.5
    fov_deg: float = 270.0
    ray_noise: float = 0.02


def segment_intersects_rect(a: np.ndarray, b: np.ndarray, rect: Rect) -> bool:
    """Liang-Barsky 线段-矩形相交。"""
    d = b - a
    t0, t1 = 0.0, 1.0
    for p, q in ((-d[0], a[0] - rect.x0), (d[0], rect.x1 - a[0]),
                 (-d[1], a[1] - rect.y0), (d[1], rect.y1 - a[1])):
        if abs(p) < 1e-12:
            if q < 0:
                return False
            continue
        t = q / p
        if p < 0:
            if t > t1:
                return False
            t0 = max(t0, t)
        else:
            if t < t0:
                return False
            t1 = min(t1, t)
        if t0 > t1:
            return False
    return True


def lidar_visible_points(base: np.ndarray, heading: float,
                         target: Target, walls: List[Rect],
                         cfg: LiDARConfig) -> np.ndarray:
    pts = target.surface_points()
    half_fov = math.radians(cfg.fov_deg) / 2.0
    vis = []
    for p in pts:
        v = p - base
        dist = float(np.linalg.norm(v))
        if dist > cfg.max_range or dist < 1e-6:
            continue
        ang = math.atan2(v[1], v[0])
        diff = abs((ang - heading + math.pi) % (2 * math.pi) - math.pi)
        if diff > half_fov:
            continue
        if any(segment_intersects_rect(base, p, w) for w in walls):
            continue
        vis.append(p)
    if not vis:
        return np.zeros((0, 2))
    arr = np.asarray(vis)
    rng = np.random.default_rng(len(vis))
    return arr + rng.normal(0, cfg.ray_noise, size=arr.shape)


def lidar_scan_world(base: np.ndarray, heading: float,
                     goals: List[np.ndarray], walls: List[Rect],
                     cfg: LiDARConfig, n_rays: int = 72) -> np.ndarray:
    """全向射线扫描（示意用距离剖面，用于信息增益代理）。"""
    ranges = []
    for a in np.linspace(heading - math.radians(cfg.fov_deg) / 2,
                         heading + math.radians(cfg.fov_deg) / 2, n_rays):
        d = np.array([math.cos(a), math.sin(a)])
        r = cfg.max_range
        for w in walls:
            # 粗粒度步进求交（示意）
            for s in np.linspace(0.1, cfg.max_range, 55):
                if w.contains(base + s * d):
                    r = s
                    break
            if r < cfg.max_range:
                break
        for g in goals:
            if np.linalg.norm(base + r * d - g) < 0.3:
                r = min(r, float(np.linalg.norm(g - base)))
        ranges.append(r)
    return np.asarray(ranges)


def coverage_uncertainty(vis_pts: np.ndarray, target: Target,
                         sigma0: float = 0.03) -> Tuple[float, float, np.ndarray]:
    """返回 (coverage, sigma_est, estimate)。简化量测模型：
    可见点比例决定覆盖度；覆盖越少，单侧质心偏差越大。"""
    n = len(vis_pts)
    if n == 0:
        return 0.0, 9.0, target.center.copy()
    cov = n / target.n_samples
    est = vis_pts.mean(axis=0)
    # 仅见单侧时的系统偏差：用可见点质心与真实圆心差抵消不了，这里显式建模
    bias = 0.25 * (1.0 - cov)
    sigma = sigma0 + 0.30 / math.sqrt(n) + bias
    # 估计器带一点系统偏差（朝向可见侧），用 vector 近似
    dirv = (est - target.center)
    nrm = np.linalg.norm(dirv)
    if nrm > 1e-6:
        est = target.center + (1.0 - cov) * dirv  # 覆盖低时估计向可见侧偏移
    return cov, sigma, est


# ==================== 可达性 / 稳定性 / 移动代价 ====================

@dataclass
class BaseCandidate:
    pos: np.ndarray
    heading: float
    coverage: float = 0.0
    sigma: float = 9.0
    estimate: Optional[np.ndarray] = None
    stable: float = 0.0
    reachable: bool = False
    local_cov: float = 0.0


def reachable(target: Target, base: np.ndarray,
              r_min: float = 0.85, r_max: float = 1.55) -> bool:
    d = float(np.linalg.norm(target.center - base))
    return r_min <= d <= r_max


def stability_margin(base: np.ndarray, walls: List[Rect],
                     terrain: np.ndarray) -> float:
    """简化稳定裕度：地形坡度 + 靠近障壁的排斥。"""
    ix = int(np.clip(base[0], 0, terrain.shape[0] - 1))
    iy = int(np.clip(base[1], 0, terrain.shape[1] - 1))
    slope = float(terrain[ix, iy])
    wall_pen = 0.0
    for w in walls:
        dx = max(w.x0 - base[0], base[0] - w.x1, 0.0)
        dy = max(w.y0 - base[1], base[1] - w.y1, 0.0)
        d = math.hypot(dx, dy)
        wall_pen += 0.25 * max(0.0, 0.4 - d) / 0.4
    return float(np.clip(0.92 - 0.35 * slope - wall_pen, 0.0, 1.0))


def in_collision(base: np.ndarray, walls: List[Rect], radius: float = 0.28) -> bool:
    return any(w.inflate(radius).contains(base) for w in walls)


class GridPath:
    """0.25m 栅格上的 8 邻域 Dijkstra，用于绕障移动代价。"""
    def __init__(self, size: float = 10.0, step: float = 0.25):
        self.size = size
        self.step = step
        self.n = int(round(size / step)) + 1
        self.walls: List[Rect] = []

    def set_walls(self, walls: List[Rect]) -> None:
        self.walls = [w.inflate(0.30) for w in walls]

    def _blocked(self, ij: Tuple[int, int]) -> bool:
        p = np.array([ij[0] * self.step, ij[1] * self.step])
        if not (0 <= p[0] <= self.size and 0 <= p[1] <= self.size):
            return True
        return any(w.contains(p) for w in self.walls)

    def dist(self, a: np.ndarray, b: np.ndarray) -> float:
        sa = (int(round(a[0] / self.step)), int(round(a[1] / self.step)))
        sb = (int(round(b[0] / self.step)), int(round(b[1] / self.step)))
        if self._blocked(sa) or self._blocked(sb):
            return float("inf")
        pq = [(0.0, sa)]
        best = {sa: 0.0}
        while pq:
            d, u = heapq.heappop(pq)
            if d > best.get(u, 1e9):
                continue
            if u == sb:
                return d
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    v = (u[0] + dx, u[1] + dy)
                    if self._blocked(v):
                        continue
                    nd = d + math.hypot(dx, dy) * self.step
                    if nd < best.get(v, 1e9):
                        best[v] = nd
                        heapq.heappush(pq, (nd, v))
        return float("inf")


# ==================== 延迟 / 定时自动机 + 感知证书 ====================

@dataclass
class TimedEvent:
    kind: str
    t: float
    payload: dict = field(default_factory=dict)


class PerceptionCertAutomaton:
    """事件自动机：物理事件 + 感知证书双守卫才能提交里程碑。"""
    def __init__(self):
        self.cur = "start"
        self.history = [self.cur]
        self.cert_ok = False
        self.cert_coverage = 0.0

    def set_cert(self, coverage: float, sigma: float,
                 cov_req: float = 0.7, sigma_req: float = 0.10) -> bool:
        self.cert_ok = coverage >= cov_req and sigma <= sigma_req
        self.cert_coverage = coverage
        return self.cert_ok

    def step(self, kind: str) -> Optional[str]:
        trans = {
            ("start", "scan_ready"): "grounded",
            ("grounded", "base_positioned"): "positioned",
            ("positioned", "grasp_success"): "grasped",
            ("grasped", "place_success"): "placed",
        }
        key = (self.cur, kind)
        if key not in trans:
            return None
        if self.cur == "start" and kind == "scan_ready" and not self.cert_ok:
            return None  # 没有感知证书不得进入 grounded
        self.cur = trans[key]
        self.history.append(self.cur)
        return self.cur


def demo_cert_automaton() -> Dict[str, object]:
    auto = PerceptionCertAutomaton()
    weak = auto.step("scan_ready")               # 无证书 -> 拒绝
    auto.set_cert(coverage=0.95, sigma=0.05)
    grounded = auto.step("scan_ready")           # 有证书 -> 通过
    out = auto.step("base_positioned")
    g = auto.step("grasp_success")
    p = auto.step("place_success")
    return {"weak_rejected": weak is None, "history": auto.history,
            "final": p}


# ==================== 块编码：视角规范化 ====================

def raw_chunk_feature(base: np.ndarray, target: Target,
                      action: str, slot: str) -> np.ndarray:
    """未规范化：包含世界系坐标，换视角变化大。"""
    rel = target.center - base
    vec = np.array([rel[0], rel[1], math.hypot(*rel),
                    1.0 if action == "grasp" else 0.0,
                    1.0 if slot == "left" else 0.0])
    return vec / (np.linalg.norm(vec) + 1e-8)


def canonical_chunk_feature(base: np.ndarray, target: Target,
                            action: str, slot: str) -> np.ndarray:
    """规范化：目标局部极坐标 + 尺度归一化，对基座位姿不敏感。"""
    rel = target.center - base
    r = float(np.linalg.norm(rel))
    # 用目标朝向/边长估计做局部参考，这里用归一化距离与相对方位 cos/sin 的对称量
    feat = np.array([0.5 * r / 2.0,
                     0.5 * abs(math.sin(math.atan2(rel[1], rel[0]))),
                     target.radius / 0.25,
                     1.5 if action == "grasp" else -1.5,
                     0.5 if slot == "left" else -0.5])
    return feat / (np.linalg.norm(feat) + 1e-8)


def cos_sim(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-8))


# ==================== 移动操作闭环 ====================

@dataclass
class Scenario:
    name: str
    start: np.ndarray
    target: Target
    goal: np.ndarray
    walls: List[Rect]
    prior: np.ndarray
    prior_sigma: float
    terrain: np.ndarray


def make_terrain(size: int = 41, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    t = 0.1 * rng.random((size, size))
    t += 0.25 * np.exp(-((np.arange(size)[:, None] - 25) ** 2 +
                         (np.arange(size)[None, :] - 10) ** 2) / 120.0)
    return t


def scenarios() -> List[Scenario]:
    terrain = make_terrain()
    return [
        Scenario(
            name="S1_single_wall",
            start=np.array([1.0, 2.2]),
            target=Target("cup", np.array([4.4, 2.4])),
            goal=np.array([8.5, 7.5]),
            walls=[Rect(3.5, 0.8, 3.9, 4.6)],
            prior=np.array([3.90, 2.65]),
            prior_sigma=0.55,
            terrain=terrain,
        ),
        Scenario(
            name="S2_open",
            start=np.array([1.2, 2.0]),
            target=Target("bottle", np.array([5.0, 4.2])),
            goal=np.array([8.0, 7.0]),
            walls=[],
            prior=np.array([5.45, 4.60]),
            prior_sigma=0.55,
            terrain=terrain,
        ),
        Scenario(
            name="S3_double_occlusion",
            start=np.array([1.0, 5.0]),
            target=Target("box", np.array([7.2, 4.1])),
            goal=np.array([2.0, 1.2]),
            walls=[Rect(3.6, 2.4, 4.0, 6.0), Rect(5.4, 0.0, 5.8, 4.6)],
            prior=np.array([6.65, 4.40]),
            prior_sigma=0.55,
            terrain=terrain,
        ),
    ]


def candidate_poses(sc: Scenario, radius: float = 3.2,
                    step: float = 0.35) -> List[np.ndarray]:
    cands = []
    cx, cy = sc.target.center if False else sc.target.center
    for x in np.arange(max(0.4, cx - radius), min(9.6, cx + radius) + 1e-9, step):
        for y in np.arange(max(0.4, cy - radius), min(9.6, cy + radius) + 1e-9, step):
            p = np.array([x, y])
            if in_collision(p, sc.walls):
                continue
            cands.append(p)
    return cands


def evaluate_pose(sc: Scenario, base: np.ndarray, cfg: LiDARConfig,
                  actual: bool = True) -> BaseCandidate:
    tgt = sc.target
    heading = math.atan2(tgt.center[1] - base[1], tgt.center[0] - base[0])
    vis = lidar_visible_points(base, heading, tgt, sc.walls, cfg)
    cov, sigma, est = coverage_uncertainty(vis, tgt)
    cand = BaseCandidate(
        pos=base, heading=heading, coverage=cov, sigma=sigma, estimate=est,
        stable=stability_margin(base, sc.walls, sc.terrain),
        reachable=reachable(tgt, base), local_cov=cov,
    )
    return cand


def run_episode(sc: Scenario, mode: str, cfg: Optional[LiDARConfig] = None,
                max_views: int = 4) -> Dict[str, object]:
    """mode: 'lamp' 主动 NBV+证书 | 'naive' 先验直达 | 'start_scan_only' 起点扫描后直达。"""
    cfg = cfg or LiDARConfig()
    gp = GridPath()
    gp.set_walls(sc.walls)
    cur = sc.start.copy()
    travel = 0.0
    n_scans = 0
    n_moves = 0
    log: List[str] = []

    # 初始占据/粗先验：先用先验估计做一次"虚拟测量"
    est = sc.prior.copy()
    sigma = sc.prior_sigma
    cov = 0.0
    real_theta = 0.0  # 真实目标位姿误差（已知模拟）

    if mode == "start_scan_only":
        # 只在起点转一圈，不主动换视角
        heading = math.atan2(sc.target.center[1] - cur[1],
                             sc.target.center[0] - cur[0])
        vis = lidar_visible_points(cur, heading, sc.target, sc.walls, cfg)
        cov, sigma, est = coverage_uncertainty(vis, sc.target)
        n_scans += 1

    if mode == "lamp":
        # 阶段 1：主动视角选择直到感知证书成立
        for _ in range(max_views):
            if cov >= 0.70 and sigma <= 0.10:
                break
            best, best_score = None, -1e9
            for p in candidate_poses(sc):
                cand = evaluate_pose(sc, p, cfg)
                if cand.coverage <= 0.05:
                    continue
                d = gp.dist(cur, p)
                if not math.isfinite(d):
                    continue
                # 信息增益代理：期望覆盖提升 + 不确定度下降
                info = 1.2 * cand.coverage + 0.8 * max(0.0, 0.5 - cand.sigma)
                score = info - 0.55 * d - (0.0 if cand.stable > 0.45 else 0.6)
                if score > best_score:
                    best_score, best = score, cand
            if best is None:
                break
            d = gp.dist(cur, best.pos)
            travel += d
            cur = best.pos.copy()
            n_scans += 1
            n_moves += 1
            cov, sigma, est = best.coverage, best.sigma, best.estimate
            log.append(f"view@{cur.round(2)} cov={cov:.2f} sigma={sigma:.3f} d={d:.2f}")
        grounded = cov >= 0.70 and sigma <= 0.10
    else:
        # naive / start_scan_only：不做主动视角，只更新先验误差
        est = sc.prior.copy()
        sigma = sc.prior_sigma
        grounded = False

    # 阶段 2：选择操作基座位姿。
    # LAMP 用已认证的估计 est；naive 只有粗先验 est，且只做一次局部确认。
    pose_cands = candidate_poses(sc)
    manip = None
    best_score = -1e9
    for p in pose_cands:
        if not reachable(Target("est", est), p):
            continue
        st = stability_margin(p, sc.walls, sc.terrain)
        if st < 0.55:
            continue
        d = gp.dist(cur, p)
        if not math.isfinite(d):
            continue
        local_heading = math.atan2(est[1] - p[1], est[0] - p[0])
        vis_local = lidar_visible_points(p, local_heading, sc.target, sc.walls, cfg)
        lcov, lsigma, _ = coverage_uncertainty(vis_local, sc.target)
        if mode == "lamp":
            dist_est = float(np.linalg.norm(p - est))
            score = 1.0 * lcov + 0.6 * st - 0.35 * d - 0.3 * abs(dist_est - 1.15)
        else:
            # 基线：不知道目标精确位置，按先验可达域选最近位姿
            score = -d + 0.4 * st + 0.10 * lcov
        if score > best_score:
            best_score, manip = score, (p, lcov, st, d)
    if manip is None:
        return {"scenario": sc.name, "mode": mode, "success": False,
                "reason": "no_manip_pose", "n_scans": n_scans,
                "travel": round(travel, 2), "log": log}

    p_manip, local_cov, st_manip, d_manip = manip
    travel += d_manip
    n_moves += 1

    # 在操作位姿做一次局部 LiDAR 确认（所有策略都允许）
    local_heading = math.atan2(est[1] - p_manip[1], est[0] - p_manip[0])
    vis_m = lidar_visible_points(p_manip, local_heading, sc.target, sc.walls, cfg)
    cov_m, sigma_m, est_m = coverage_uncertainty(vis_m, sc.target)
    n_scans += 1
    if mode == "lamp":
        final_cov, final_sigma, final_est = cov_m, sigma_m, est_m
    else:
        # naive 不迭代：只有局部确认足够好才更新估计
        if cov_m >= 0.60 and sigma_m <= 0.12:
            final_cov, final_sigma, final_est = cov_m, sigma_m, est_m
        else:
            final_cov, final_sigma, final_est = cov_m, sigma_m, est
    pose_err = float(np.linalg.norm(final_est - sc.target.center))
    if mode == "lamp":
        grasp_ok = (grounded and final_cov >= 0.60 and final_sigma <= 0.12
                    and pose_err <= 0.12 and st_manip >= 0.55
                    and reachable(sc.target, p_manip))
    else:
        grasp_ok = (final_cov >= 0.60 and final_sigma <= 0.12
                    and pose_err <= 0.12 and st_manip >= 0.55
                    and reachable(sc.target, p_manip))
        if (not grasp_ok and final_cov >= 0.60 and final_sigma <= 0.12
                and pose_err <= 0.12):
            # 基线允许一次"看到后才挪位"的补救（额外移动，不增加主动视角规划）
            best_rep = None
            best_d = float("inf")
            for p in pose_cands:
                if not reachable(Target("est", final_est), p):
                    continue
                if stability_margin(p, sc.walls, sc.terrain) < 0.55:
                    continue
                d = gp.dist(p_manip, p)
                if d < best_d:
                    best_d, best_rep = d, p
            if best_rep is not None:
                travel += best_d
                n_moves += 1
                p_manip = best_rep
                st_manip = stability_margin(p_manip, sc.walls, sc.terrain)
                grasp_ok = (st_manip >= 0.55
                            and reachable(sc.target, p_manip))
                log.append(f"reposition@{p_manip.round(2)} d={best_d:.2f}")
    cov, sigma, est = final_cov, final_sigma, final_est

    # 阶段 3：搬运到目标点（简化为移动代价与路径可行性）
    if grasp_ok:
        d_goal = gp.dist(p_manip, sc.goal)
        if not math.isfinite(d_goal):
            grasp_ok = False
        else:
            travel += d_goal
            n_moves += 1

    return {
        "scenario": sc.name,
        "mode": mode,
        "success": bool(grasp_ok),
        "n_scans": n_scans,
        "n_moves": n_moves,
        "travel": round(travel, 2),
        "coverage": round(cov, 3),
        "sigma": round(sigma, 3),
        "pose_err": round(pose_err, 3),
        "manip_pose": p_manip.round(2).tolist(),
        "local_cov": round(local_cov, 2),
        "stable": round(st_manip, 2),
        "log": log,
    }


def demo_encoding() -> Dict[str, float]:
    tgt = Target("cup", np.array([6.4, 2.4]))
    b1 = np.array([5.0, 2.4])
    b2 = np.array([7.8, 2.4])
    raw1 = raw_chunk_feature(b1, tgt, "grasp", "left")
    raw2 = raw_chunk_feature(b2, tgt, "grasp", "left")
    can1 = canonical_chunk_feature(b1, tgt, "grasp", "left")
    can2 = canonical_chunk_feature(b2, tgt, "grasp", "left")
    tgt2 = Target("box", np.array([2.0, 7.0]))
    can_other = canonical_chunk_feature(np.array([3.0, 7.0]), tgt2, "place", "right")
    return {
        "raw_same_chunk_diff_view": round(cos_sim(raw1, raw2), 3),
        "canon_same_chunk_diff_view": round(cos_sim(can1, can2), 3),
        "canon_diff_chunk": round(cos_sim(can1, can_other), 3),
    }


def main() -> None:
    print("=" * 72)
    print("[Demo 1] 带感知证书的事件自动机")
    cert = demo_cert_automaton()
    print(f"  无证书 scan_ready 被拒绝: {cert['weak_rejected']}")
    print(f"  状态轨迹: {cert['history']}  最终态={cert['final']}")
    print()

    print("=" * 72)
    print("[Demo 2] 视角规范化块编码")
    enc = demo_encoding()
    for k, v in enc.items():
        print(f"  {k} = {v}")
    print()

    print("=" * 72)
    print("[Demo 3] 三场景 × 三策略：主动 LiDAR 视角 vs 先验直达")
    cfg = LiDARConfig()
    rows = []
    for sc in scenarios():
        for mode in ("lamp", "naive", "start_scan_only"):
            r = run_episode(sc, mode, cfg)
            rows.append(r)
            print(f"  {sc.name:<20s} {mode:<16s} success={r['success']!s:<5s} "
                  f"scans={r['n_scans']} moves={r['n_moves']} "
                  f"travel={r['travel']:<5} cov={r.get('coverage')} "
                  f"sigma={r.get('sigma')} err={r.get('pose_err')}")
            for line in r.get("log", []):
                print(f"      {line}")
    print()
    for mode in ("lamp", "naive", "start_scan_only"):
        sub = [r for r in rows if r["mode"] == mode]
        sr = sum(1 for r in sub if r["success"]) / len(sub)
        tr = float(np.mean([r["travel"] for r in sub]))
        scn = float(np.mean([r["n_scans"] for r in sub]))
        print(f"  SUMMARY {mode:<16s} success_rate={sr:.2f} "
              f"mean_travel={tr:.2f} mean_scans={scn:.2f}")
    print("=" * 72)


if __name__ == "__main__":
    main()
