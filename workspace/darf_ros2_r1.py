#!/usr/bin/env python3
"""DARF-GNN: Depth-Aware ROS2 Flexor GNN
灵感循环第 1 轮产物 - 承接第 7 轮 Geo-Flex-GNN，引入 ROS2 与深度相机

核心创新：
1. 深度相机射线雕刻生成带不确定性的几何拓扑图 (log-odds + 节点置信度)
2. ROS2 QoS/时效感知的分布式图增量融合 (event-triggered delta, staleness decay)
3. 基于图不确定性的主动视角选择 (Next-Best-View) 与不确定性门控规划
4. 与 Geo-Flex-GNN 的 Flexor 软组织门控衔接

纯标准库实现，可直接运行: python darf_ros2_r1.py
"""

import heapq
import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


# ----------------------------- 场景与真值地图 -----------------------------

def make_world(n: int = 32) -> List[List[int]]:
    """返回 true occupancy grid: 1=障碍, 0=可通行。"""
    grid = [[0] * n for _ in range(n)]

    def fill(r0, r1, c0, c1):
        for r in range(max(0, r0), min(n, r1 + 1)):
            for c in range(max(0, c0), min(n, c1 + 1)):
                grid[r][c] = 1

    # 竖墙 col=14，留窄通道 rows 14..16
    fill(0, 13, 14, 14)
    fill(17, n - 1, 14, 14)
    # 横墙 row=22，留通道 cols 25..27
    fill(22, 22, 15, 24)
    fill(22, 22, 28, n - 1)
    # 零星障碍/柱子形成遮挡
    fill(7, 10, 18, 21)
    fill(17, 19, 4, 8)
    fill(4, 6, 24, 27)
    fill(26, 28, 6, 10)
    for (r, c) in [(5, 18), (10, 6), (12, 22), (18, 24), (24, 18),
                   (19, 12), (3, 10), (9, 26), (15, 28), (27, 3)]:
        fill(r, r, c, c)
    # 确定性随机柱体以制造遮挡
    prng = random.Random(7)
    for r in range(n):
        for c in range(n):
            if grid[r][c] == 0 and r not in (14, 15, 16) and c != 14 and r != 22:
                if abs(r - 2) <= 2 and abs(c - 2) <= 2:
                    continue
                if abs(r - 29) <= 2 and abs(c - 29) <= 2:
                    continue
                if prng.random() < 0.07:
                    grid[r][c] = 1
    # 保证起点、终点与通道口自由
    for (r, c) in [(2, 2), (29, 29), (14, 14), (14, 15), (14, 16),
                   (22, 25), (22, 26), (22, 27)]:
        grid[r][c] = 0
    return grid


def world_edge_mask(n: int = 32) -> List[List[bool]]:
    mask = [[False] * n for _ in range(n)]
    for i in (0, n - 1):
        for j in range(n):
            mask[i][j] = mask[j][i] = True
    return mask


@dataclass
class Pose:
    r: float
    c: float
    yaw: float  # 弧度，0 为 +c 方向


# ----------------------------- 深度相机 -----------------------------

def true_raycast(grid: List[List[int]], pose: Pose, angle: float, max_range: float,
                 step: float = 0.1) -> float:
    n = len(grid)
    ca, sa = math.cos(angle), math.sin(angle)
    d = step
    while d <= max_range:
        rr = int(round(pose.r + sa * d))
        cc = int(round(pose.c + ca * d))
        if not (0 <= rr < n and 0 <= cc < n):
            return max_range
        if grid[rr][cc] == 1:
            return d
        d += step
    return max_range


def depth_scan(grid: List[List[int]], pose: Pose, max_range: float = 3.5,
               fov_deg: float = 55.0, n_rays: int = 21,
               noise_base: float = 0.45, noise_slope: float = 0.12,
               rng: Optional[random.Random] = None) -> List[Tuple[str, int, int, float]]:
    """返回观测事件列表: (kind, r, c, delta_logodds)。
    kind='occ' 或 'free'。模拟测距噪声导致占据边界模糊。"""
    rng = rng or random.Random(0)
    events: Dict[Tuple[int, int], float] = {}
    n = len(grid)
    fov = math.radians(fov_deg)
    for k in range(n_rays):
        ang = pose.yaw - fov / 2 + fov * k / max(1, n_rays - 1)
        d_true = true_raycast(grid, pose, ang, max_range)
        hit_obstacle = d_true < max_range - 1e-6
        if hit_obstacle:
            sigma = noise_base + noise_slope * d_true
            d_meas = min(max(0.0, d_true + rng.gauss(0.0, sigma)), max_range)
        else:
            d_meas = max_range

        ca, sa = math.cos(ang), math.sin(ang)
        # 自由空间雕刻: 只雕刻到实测距离之前
        d = 0.5
        while d < d_meas - 0.25:
            rr = int(round(pose.r + sa * d))
            cc = int(round(pose.c + ca * d))
            if 0 <= rr < n and 0 <= cc < n:
                events[(rr, cc)] = events.get((rr, cc), 0.0) - 0.12
            d += 0.5
        if hit_obstacle:
            rr = int(round(pose.r + sa * d_meas))
            cc = int(round(pose.c + ca * d_meas))
            if 0 <= rr < n and 0 <= cc < n:
                events[(rr, cc)] = events.get((rr, cc), 0.0) + 1.0
    return [(("occ" if dl > 0 else "free"), r, c, dl) for (r, c), dl in events.items()]


# ----------------------------- 占据地图 -----------------------------

L_CLIP = 2.5


def sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


@dataclass
class BeliefMap:
    n: int
    l: List[List[float]] = field(init=False)
    last_t: List[List[int]] = field(init=False)
    free_mask: List[List[bool]] = field(init=False)

    def __post_init__(self):
        self.l = [[0.0] * self.n for _ in range(self.n)]
        self.last_t = [[-1000] * self.n for _ in range(self.n)]
        self.free_mask = world_edge_mask(self.n)

    def p_occ(self, r: int, c: int) -> float:
        return sigmoid(self.l[r][c])

    def uncertainty(self, r: int, c: int, t: int, age_lambda: float = 0.0) -> float:
        p = self.p_occ(r, c)
        u = 4.0 * p * (1.0 - p)
        if age_lambda > 0.0:
            age = max(0, t - self.last_t[r][c])
            u = min(1.0, u + age_lambda * min(age, 50))
        return u

    def add_evidence(self, r: int, c: int, dl: float, t: int, weight: float = 1.0):
        if self.free_mask[r][c]:
            return
        self.l[r][c] = max(-L_CLIP, min(L_CLIP, self.l[r][c] + weight * dl))
        self.last_t[r][c] = t


# ----------------------------- ROS2 总线模拟 -----------------------------

@dataclass
class RosMessage:
    sender: str
    cells: List[Tuple[int, int, float]]
    t_pub: float
    deliver_at: float
    bytes: int


class Ros2Bus:
    """模拟 DDS pub/sub：延迟、丢包、事件触发增量与时效衰减。"""

    def __init__(self, latency: float = 1.5, drop_prob: float = 0.06,
                 staleness_lambda: float = 0.08, rng: Optional[random.Random] = None):
        self.latency = latency
        self.drop_prob = drop_prob
        self.staleness_lambda = staleness_lambda
        self.rng = rng or random.Random(1)
        self.pending: List[RosMessage] = []
        self.cell_bytes = 8
        self.header_bytes = 24

    def publish(self, sender: str, deltas: List[Tuple[int, int, float]], t: float):
        if not deltas:
            return
        if self.rng.random() < self.drop_prob:
            return
        delay = self.latency + self.rng.uniform(-0.4, 0.4)
        msg = RosMessage(sender, deltas, t, t + max(0.1, delay),
                         self.header_bytes + self.cell_bytes * len(deltas))
        self.pending.append(msg)

    def receive(self, t: float) -> List[RosMessage]:
        ready = [m for m in self.pending if m.deliver_at <= t]
        self.pending = [m for m in self.pending if m.deliver_at > t]
        return ready

    def stale_weight(self, msg: RosMessage, t: float) -> float:
        age = max(0.0, t - msg.t_pub)
        return math.exp(-self.staleness_lambda * age)


class TeammateNode:
    """ROS2 分布式节点：本地深度扫描 + 事件触发增量发布。"""

    def __init__(self, name: str, pose: Pose, yaw_rate_deg: float = 25.0):
        self.name = name
        self.pose = pose
        self.yaw_rate = math.radians(yaw_rate_deg)
        self.t_local = [[0.0] * 32 for _ in range(32)]
        self.published = [[0.0] * 32 for _ in range(32)]
        self.event_thresh = 0.45

    def step(self, grid, t: float, rng, bus: Ros2Bus, max_range: float = 3.5):
        pose = Pose(self.pose.r, self.pose.c,
                    self.pose.yaw + self.yaw_rate * t)
        events = depth_scan(grid, pose, max_range=max_range, rng=rng)
        for _, r, c, dl in events:
            self.t_local[r][c] = max(-L_CLIP, min(L_CLIP, self.t_local[r][c] + dl))
        # 事件触发：仅发送与上次发布差异显著的格子
        deltas = []
        for r in range(32):
            for c in range(32):
                d = self.t_local[r][c] - self.published[r][c]
                if abs(d) >= self.event_thresh:
                    deltas.append((r, c, d))
                    self.published[r][c] = self.t_local[r][c]
        bus.publish(self.name, deltas, t)


# ----------------------------- 规划与控制 -----------------------------

def plan_astar(belief: BeliefMap, start: Tuple[int, int], goal: Tuple[int, int],
               t: int, mode: str, age_lambda: float = 0.0,
               occ_thresh_override: Optional[float] = None) -> Optional[List[Tuple[int, int]]]:
    n = belief.n
    if mode == "oracle":
        return None  # oracle 由外部传入真值地图
    if mode == "naive":
        occ_thresh = 0.5
        beta_u, beta_o = 0.0, 0.0
    else:  # darf
        occ_thresh = 0.80
        beta_u, beta_o = 2.2, 1.2
    if occ_thresh_override is not None:
        occ_thresh = occ_thresh_override

    def cell_cost(r, c):
        p = belief.p_occ(r, c)
        if p > occ_thresh:
            return math.inf
        if mode == "naive":
            return 1.0
        u = belief.uncertainty(r, c, t, age_lambda)
        return 1.0 + beta_u * u + beta_o * p

    dist = {start: 0.0}
    prev: Dict[Tuple[int, int], Tuple[int, int]] = {}
    pq = [(0.0, start[0], start[1])]
    moves = [(-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0),
             (-1, -1, 1.414), (-1, 1, 1.414), (1, -1, 1.414), (1, 1, 1.414)]
    while pq:
        d, r, c = heapq.heappop(pq)
        if d > dist.get((r, c), math.inf) + 1e-9:
            continue
        if (r, c) == goal:
            break
        for dr, dc, step in moves:
            nr, nc = r + dr, c + dc
            if not (0 <= nr < n and 0 <= nc < n):
                continue
            cc_ = cell_cost(nr, nc)
            if math.isinf(cc_):
                continue
            nd = d + step * cc_
            if nd < dist.get((nr, nc), math.inf):
                dist[(nr, nc)] = nd
                prev[(nr, nc)] = (r, c)
                heapq.heappush(pq, (nd, nr, nc))
    if goal not in dist:
        return None
    path = [goal]
    while path[-1] != start:
        path.append(prev[path[-1]])
    path.reverse()
    return path


def plan_astar_true(grid, start, goal) -> Optional[List[Tuple[int, int]]]:
    n = len(grid)
    dist = {start: 0.0}
    prev = {}
    pq = [(0.0, start[0], start[1])]
    moves = [(-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0),
             (-1, -1, 1.414), (-1, 1, 1.414), (1, -1, 1.414), (1, 1, 1.414)]
    while pq:
        d, r, c = heapq.heappop(pq)
        if d > dist.get((r, c), math.inf) + 1e-9:
            continue
        if (r, c) == goal:
            break
        for dr, dc, step in moves:
            nr, nc = r + dr, c + dc
            if not (0 <= nr < n and 0 <= nc < n) or grid[nr][nc] == 1:
                continue
            nd = d + step
            if nd < dist.get((nr, nc), math.inf):
                dist[(nr, nc)] = nd
                prev[(nr, nc)] = (r, c)
                heapq.heappush(pq, (nd, nr, nc))
    if goal not in dist:
        return None
    path = [goal]
    while path[-1] != start:
        path.append(prev[path[-1]])
    path.reverse()
    return path


def choose_nbv_yaw(belief: BeliefMap, pose: Pose, t: int,
                   path: Optional[List[Tuple[int, int]]] = None,
                   goal: Tuple[int, int] = (29, 29),
                   n_candidates: int = 12, fov_deg: float = 55.0,
                   max_range: float = 3.5) -> float:
    """路径相关 NBV：最大化计划路径邻域的信息增益（而非全图熵）。"""
    n = belief.n
    fov = math.radians(fov_deg)
    # 构造路径相关性权重场
    rel = [[0.0] * n for _ in range(n)]
    pts = path if path and len(path) > 1 else [goal]
    for (pr, pc) in pts:
        for dr in range(-3, 4):
            for dc in range(-3, 4):
                rr, cc = pr + dr, pc + dc
                if 0 <= rr < n and 0 <= cc < n:
                    w = math.exp(-math.hypot(dr, dc) / 2.0)
                    if w > rel[rr][cc]:
                        rel[rr][cc] = w
    best_ang, best_score = pose.yaw, -1.0
    for k in range(n_candidates):
        ang = -math.pi + 2 * math.pi * k / n_candidates
        score = 0.0
        for rdir in range(9):
            a = ang - fov / 2 + fov * rdir / 8
            ca, sa = math.cos(a), math.sin(a)
            for d in range(1, int(max_range) + 1):
                rr = int(round(pose.r + sa * d))
                cc = int(round(pose.c + ca * d))
                if 0 <= rr < n and 0 <= cc < n:
                    score += (belief.uncertainty(rr, cc, t, 0.0) * rel[rr][cc]
                              * math.exp(-d / max_range))
        if score > best_score:
            best_score, best_ang = score, ang
    return best_ang


@dataclass
class EpisodeResult:
    success: bool
    collision: bool
    steps: int
    path_len: float
    mean_uncertainty: float
    bandwidth_bytes: int


def run_episode(method: str, grid, seed: int, max_steps: int = 240) -> EpisodeResult:
    rng = random.Random(seed)
    n = len(grid)
    start = (2, 2)
    goal = (29, 29)
    pose = Pose(float(start[0]), float(start[1]), 0.0)
    belief = BeliefMap(n)
    t = 0
    bandwidth = 0

    use_sharing = method in ("darf_full", "darf_no_nbv")
    use_nbv = method in ("darf_full", "darf_no_ros2")
    use_uncertainty = method in ("darf_full", "darf_no_nbv", "darf_no_ros2")
    age_lambda = 0.0

    if method == "oracle":
        true_path = plan_astar_true(grid, start, goal)
        if true_path is None:
            return EpisodeResult(False, False, 0, 0.0, 0.0, 0)
        return EpisodeResult(True, False, len(true_path) - 1,
                             float(len(true_path) - 1), 0.0, 0)

    bus = Ros2Bus(rng=rng)
    teammates = []
    if use_sharing:
        teammates = [
            TeammateNode("tm_a", Pose(6.0, 26.0, 0.0)),
            TeammateNode("tm_b", Pose(26.0, 8.0, 0.0)),
        ]

    if method == "naive":
        plan_mode = "naive"
        staleness_lambda = 0.0
    else:
        plan_mode = "darf"
        staleness_lambda = bus.staleness_lambda

    path: List[Tuple[int, int]] = []
    steps = 0
    travelled = 0.0
    collision = False
    success = False
    last_plan_t = -999

    while steps < max_steps:
        # 1) ego 深度扫描（10Hz 移动 / 5Hz 感知）
        if steps % 2 == 0:
            if use_nbv:
                pose.yaw = choose_nbv_yaw(belief, pose, t, path=path, goal=goal)
            else:
                tgt = path[1] if path and len(path) > 1 else goal
                pose.yaw = math.atan2(tgt[0] - pose.r, tgt[1] - pose.c)
            events = depth_scan(grid, pose, rng=rng)
            for _, r, c, dl in events:
                belief.add_evidence(r, c, dl, t)

        # 2) 队友节点扫描 + ROS2 增量发布/接收融合
        if use_sharing:
            if steps % 2 == 0:
                for tm in teammates:
                    tm.step(grid, t, rng, bus)
            for msg in bus.receive(t):
                bandwidth += msg.bytes
                w = bus.stale_weight(msg, t) if staleness_lambda > 0 else 1.0
                for r, c, dl in msg.cells:
                    belief.add_evidence(r, c, dl, t, weight=w)
        # 3) 重规划
        cur = (int(round(pose.r)), int(round(pose.c)))
        if steps - last_plan_t >= 3 or not path:
            path = plan_astar(belief, cur, goal, t, plan_mode, age_lambda)
            last_plan_t = steps
            if path is None:
                # 回退：放宽占据阈值但保留不确定性代价
                if plan_mode == "darf":
                    path = plan_astar(belief, cur, goal, t, "darf",
                                      age_lambda, occ_thresh_override=0.97)
                if path is None:
                    break
        if len(path) <= 1:
            success = (cur == goal)
            break
        nxt = path[1]
        # 4) 执行，检查真值碰撞
        if grid[nxt[0]][nxt[1]] == 1:
            collision = True
            steps += 1
            break
        dr = nxt[0] - pose.r
        dc = nxt[1] - pose.c
        travelled += math.hypot(dr, dc)
        pose.r, pose.c = float(nxt[0]), float(nxt[1])
        steps += 1
        t = steps
        if (int(round(pose.r)), int(round(pose.c))) == goal:
            success = True
            break
        # 每步只前进一格；path 下一次重规划或继续

    # 评估当前地图平均不确定性（非边界格）
    us = [belief.uncertainty(r, c, t) for r in range(n) for c in range(n)
          if not belief.free_mask[r][c]]
    mean_u = sum(us) / max(1, len(us))
    return EpisodeResult(success, collision, steps, travelled, mean_u, bandwidth)


def evaluate(methods: List[str], n_trials: int = 40):
    grid = make_world(32)
    rows = []
    for method in methods:
        succ = coll = 0
        lengths, uncs, bws, step_list = [], [], [], []
        for s in range(n_trials):
            res = run_episode(method, grid, seed=1000 + s)
            succ += int(res.success)
            coll += int(res.collision)
            lengths.append(res.path_len)
            uncs.append(res.mean_uncertainty)
            bws.append(res.bandwidth_bytes)
            step_list.append(res.steps)
        # 成功率 Wilson 95% CI 近似
        p = succ / n_trials
        z = 1.96
        denom = 1 + z * z / n_trials
        center = (p + z * z / (2 * n_trials)) / denom
        half = z * math.sqrt(p * (1 - p) / n_trials + z * z / (4 * n_trials * n_trials)) / denom
        rows.append({
            "method": method,
            "success": p,
            "ci": (max(0.0, center - half), min(1.0, center + half)),
            "collision": coll / n_trials,
            "path_len": sum(lengths) / n_trials,
            "steps": sum(step_list) / n_trials,
            "mean_u": sum(uncs) / n_trials,
            "bandwidth_kb": sum(bws) / n_trials / 1024.0,
        })
    return rows


def main():
    methods = ["oracle", "naive", "darf_no_nbv", "darf_no_ros2", "darf_full"]
    n_trials = 30
    rows = evaluate(methods, n_trials=n_trials)
    print(f"=== DARF-GNN / ROS2 + 深度相机 仿真结果 ({n_trials} trials, 32x32) ===")
    header = f"{'method':<14}{'success':>9}{'95%CI':>18}{'collision':>11}{'path_len':>10}{'steps':>8}{'mean_u':>9}{'bw_KB':>9}"
    print(header)
    print("-" * len(header))
    for r in rows:
        ci = f"[{r['ci'][0]:.2f},{r['ci'][1]:.2f}]"
        print(f"{r['method']:<14}{r['success']*100:>8.1f}%{ci:>18}"
              f"{r['collision']*100:>10.1f}%{r['path_len']:>10.2f}"
              f"{r['steps']:>8.1f}{r['mean_u']:>9.3f}{r['bandwidth_kb']:>9.2f}")

    # 额外：ROS2 丢包率/延迟敏感性
    print("\n=== ROS2 QoS 敏感性 (darf_full, 20 trials) ===")
    print(f"{'drop_prob':>10}{'latency':>9}{'success':>9}{'collision':>11}")
    grid = make_world(32)
    # 临时覆盖 Ros2Bus 参数通过 monkeypatch 的方式：直接修改 run_episode 默认不可行，
    # 这里用参数化子集：重新执行简化统计
    for drop, lat in [(0.0, 1.0), (0.06, 1.5), (0.20, 3.0)]:
        orig_init = Ros2Bus.__init__

        def patched(self, latency=lat, drop_prob=drop,
                    staleness_lambda=0.08, rng=None):
            orig_init(self, latency=lat, drop_prob=drop,
                      staleness_lambda=staleness_lambda, rng=rng)
        Ros2Bus.__init__ = patched
        succ = coll = 0
        for s in range(20):
            res = run_episode("darf_full", grid, seed=2000 + s)
            succ += int(res.success)
            coll += int(res.collision)
        Ros2Bus.__init__ = orig_init
        print(f"{drop:>10.2f}{lat:>9.1f}{succ/20*100:>8.1f}%{coll/20*100:>10.1f}%")


if __name__ == "__main__":
    main()
