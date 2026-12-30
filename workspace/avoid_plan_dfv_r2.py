#!/usr/bin/env python3
"""DFV-AP (Round 2): Avoidance-Control & Path-Planning coupled DFV.

承接 DFV-SR（Round 1 的技术路线图 + 稀疏 MoFE + 持续学习），引入灵感词
「避障控制」与「路径规划」，把"会生成平滑流、会扩展容量"的系统升级为
"全局语义路径规划 + 局部 CBF 安全避障 + 同伦一致性门控"的分层闭环：

1. IncrementalSemanticPlanner : 深度拓扑栅格上的语义/间隙加权 A* 与路径简化
2. FlowLocalPolicy            : 路径跟踪的流式局部速度场（代理实现）
3. CBFSafetyFilter            : 离散时间 CBF 约束下的最小修正 QP（精确 2D 投影）
4. HomotopyGate               : 基于静态障碍射线穿越签名的规划-执行一致性门控
5. SafetyShieldedRouter       : 屏蔽不安全专家的稀疏路由实验
6. evaluate()                 : 四场景对比、消融、分辨率/安全裕度权衡与路由屏蔽

运行:
  PYTHONPATH=.pylibs python3 avoid_plan_dfv_r2.py
"""
from __future__ import annotations

import heapq
import math
import random
import time
from collections import deque
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

SEED = 20261230
WORLD = 12.0
DT = 0.1
V_MAX = 1.5
R_ROBOT = 0.16
GOAL_TOL = 0.35
MAX_STEPS = 240
SAFETY_MARGIN = 0.10
PERCEPTION_ERROR = 0.0
CBF_ALPHA = 0.45
PLAN_PAD = 0.12
FLOW_BETA = 0.72
LOOKAHEAD = 0.65
REPLAN_INTERVAL = 0.4
DEV_THRESH = 0.75
STALL_WINDOW = 18
STALL_DIST = 0.22


def norm2(x: float, y: float) -> float:
    return math.hypot(x, y)


def clip_speed(vx: float, vy: float, vmax: float) -> Tuple[float, float]:
    n = norm2(vx, vy)
    if n > vmax and n > 1e-12:
        return vx / n * vmax, vy / n * vmax
    return vx, vy


def circle_sdf(p: Tuple[float, float], ob: Dict) -> float:
    return norm2(p[0] - ob["cx"], p[1] - ob["cy"]) - ob["r"]


def box_sdf_normal(p: Tuple[float, float], ob: Dict) -> Tuple[float, float, float]:
    x0, y0, x1, y1 = ob["x0"], ob["y0"], ob["x1"], ob["y1"]
    px, py = p
    if px < x0:
        dx = x0 - px
        nx = -1.0
    elif px > x1:
        dx = px - x1
        nx = 1.0
    else:
        dx = 0.0
        nx = 0.0
    if py < y0:
        dy = y0 - py
        ny = -1.0
    elif py > y1:
        dy = py - y1
        ny = 1.0
    else:
        dy = 0.0
        ny = 0.0
    if dx > 0.0 or dy > 0.0:
        d = math.hypot(dx, dy)
        return d, (dx / d if d > 0 else 0.0) * (-1.0 if nx < 0 else 1.0), \
            (dy / d if d > 0 else 0.0) * (-1.0 if ny < 0 else 1.0)
    # inside the box: nearest face
    left, right = px - x0, x1 - px
    bottom, top = py - y0, y1 - py
    m = min(left, right, bottom, top)
    if m == left:
        return -left, -1.0, 0.0
    if m == right:
        return -right, 1.0, 0.0
    if m == bottom:
        return -bottom, 0.0, -1.0
    return -top, 0.0, 1.0


def obstacle_sdf_normal(p: Tuple[float, float], ob: Dict) -> Tuple[float, float, float]:
    if ob["type"] == "circle":
        dx = p[0] - ob["cx"]
        dy = p[1] - ob["cy"]
        d = math.hypot(dx, dy)
        if d < 1e-9:
            return -ob["r"], 1.0, 0.0
        return d - ob["r"], dx / d, dy / d
    return box_sdf_normal(p, ob)


def obstacle_pose_t(ob: Dict) -> Tuple[float, float, float]:
    if ob["type"] == "circle":
        return ob["cx"], ob["cy"], ob["r"]
    return 0.5 * (ob["x0"] + ob["x1"]), 0.5 * (ob["y0"] + ob["y1"]), 0.0


def semantic_risk(p: Tuple[float, float], zones: Sequence[Dict]) -> float:
    r = 0.0
    for z in zones:
        x0, y0, x1, y1 = z["x0"], z["y0"], z["x1"], z["y1"]
        px, py = p
        if x0 <= px <= x1 and y0 <= py <= y1:
            r = max(r, z["risk"])
            continue
        dx = max(x0 - px, 0.0, px - x1)
        dy = max(y0 - py, 0.0, py - y1)
        d = math.hypot(dx, dy)
        buf = z.get("buffer", 0.45)
        if d < buf:
            r = max(r, z["risk"] * (1.0 - d / buf))
    return r


# ---------------------------------------------------------------------------
# Scenario construction
# ---------------------------------------------------------------------------
def _add_random_circles(rng: random.Random, obstacles: List[Dict], n: int,
                        radii: Tuple[float, float], forbidden: List[Tuple],
                        attempts: int = 400) -> None:
    placed = []
    for _ in range(n):
        for _try in range(attempts):
            r = rng.uniform(*radii)
            cx = rng.uniform(0.6 + r, WORLD - 0.6 - r)
            cy = rng.uniform(0.6 + r, WORLD - 0.6 - r)
            ok = True
            for (fx, fy, fr) in forbidden:
                if norm2(cx - fx, cy - fy) < r + fr:
                    ok = False
                    break
            if ok:
                for o in placed:
                    if o["type"] == "circle" and norm2(cx - o["cx"], cy - o["cy"]) < r + o["r"] + 0.35:
                        ok = False
                        break
            if not ok:
                continue
            for b in obstacles:
                if b["type"] == "box":
                    if b["x0"] - r - 0.25 < cx < b["x1"] + r + 0.25 and b["y0"] - r - 0.25 < cy < b["y1"] + r + 0.25:
                        ok = False
                        break
            if ok:
                ob = dict(type="circle", cx=cx, cy=cy, r=r, vx=0.0, vy=0.0,
                          static=True, axis=None, lo=None, hi=None)
                obstacles.append(ob)
                placed.append(ob)
                break


def build_scenario(name: str, seed: int) -> Dict:
    rng = random.Random(seed * 7919 + 17)
    obstacles: List[Dict] = []
    zones: List[Dict] = []
    if name == "clutter":
        start, goal = (1.0, 1.0), (11.0, 1.5)
        # vertical wall with a gap far from the straight line
        obstacles.append(dict(type="box", x0=5.35, y0=-0.5, x1=5.65, y1=8.2, static=True))
        obstacles.append(dict(type="box", x0=5.35, y0=10.2, x1=5.65, y1=12.5, static=True))
        forbidden = [(start[0], start[1], 1.3), (goal[0], goal[1], 1.3),
                     (5.5, 9.2, 1.4)]
        _add_random_circles(rng, obstacles, 16, (0.32, 0.58), forbidden)
    elif name == "dynamic":
        start, goal = (1.0, 6.0), (11.0, 6.0)
        obstacles.append(dict(type="circle", cx=3.3, cy=3.4, r=0.45, vx=0.0, vy=0.0,
                              static=True, axis=None, lo=None, hi=None))
        obstacles.append(dict(type="circle", cx=8.4, cy=8.8, r=0.45, vx=0.0, vy=0.0,
                              static=True, axis=None, lo=None, hi=None))
        for i in range(8):
            r = rng.uniform(0.28, 0.46)
            cx = 2.0 + i * 1.05 + rng.uniform(-0.25, 0.25)
            cy = rng.uniform(2.6, 9.4)
            vy = rng.choice([-1.0, 1.0]) * rng.uniform(0.5, 0.95)
            obstacles.append(dict(type="circle", cx=cx, cy=cy, r=r, vx=0.0, vy=vy,
                                  static=False, axis="y", lo=2.1, hi=9.9))
    elif name == "semantic":
        start, goal = (1.0, 1.0), (11.0, 11.0)
        zones.append(dict(x0=4.0, y0=4.0, x1=8.0, y1=8.0, risk=1.0, buffer=0.55))
        obstacles.append(dict(type="circle", cx=2.5, cy=4.0, r=0.5, vx=0.0, vy=0.0,
                              static=True, axis=None, lo=None, hi=None))
        obstacles.append(dict(type="circle", cx=8.6, cy=3.0, r=0.45, vx=0.0, vy=0.0,
                              static=True, axis=None, lo=None, hi=None))
        forbidden = [(start[0], start[1], 1.2), (goal[0], goal[1], 1.2)]
        _add_random_circles(rng, obstacles, 6, (0.32, 0.55), forbidden)
    elif name == "blockage":
        start, goal = (1.0, 1.0), (11.0, 1.0)
        # two gates: near gate A (y in [2.2,3.2]) and far narrow gate B (y in [8.0,8.8])
        obstacles.append(dict(type="box", x0=5.35, y0=-0.5, x1=5.65, y1=2.2, static=True))
        obstacles.append(dict(type="box", x0=5.35, y0=3.2, x1=5.65, y1=8.0, static=True))
        obstacles.append(dict(type="box", x0=5.35, y0=8.8, x1=5.65, y1=12.5, static=True))
        # gate A gets closed by a sliding obstacle (stops at x=5.5 around t=2.0s)
        obstacles.append(dict(type="circle", cx=4.0, cy=2.7, r=0.42, vx=0.75, vy=0.0,
                              static=False, axis="x", lo=0.0, hi=12.0,
                              stop_x=5.5))
        forbidden = [(start[0], start[1], 1.2), (goal[0], goal[1], 1.2),
                     (4.0, 2.7, 1.1), (5.5, 2.7, 1.1), (5.5, 8.4, 1.2)]
        _add_random_circles(rng, obstacles, 4, (0.30, 0.48), forbidden)
    elif name == "mixed":
        start, goal = (1.0, 1.0), (11.0, 11.0)
        zones.append(dict(x0=5.0, y0=4.6, x1=7.4, y1=7.4, risk=0.9, buffer=0.45))
        forbidden = [(start[0], start[1], 1.2), (goal[0], goal[1], 1.2)]
        _add_random_circles(rng, obstacles, 8, (0.32, 0.55), forbidden)
        for i in range(5):
            r = rng.uniform(0.26, 0.40)
            cx = 2.2 + i * 1.85 + rng.uniform(-0.3, 0.3)
            cy = rng.uniform(2.5, 9.5)
            if rng.random() < 0.5:
                vx, vy, axis, lo, hi = 0.0, rng.choice([-1.0, 1.0]) * rng.uniform(0.45, 0.85), "y", 2.0, 10.0
            else:
                vx, vy, axis, lo, hi = rng.choice([-1.0, 1.0]) * rng.uniform(0.45, 0.85), 0.0, "x", 2.0, 10.0
            obstacles.append(dict(type="circle", cx=cx, cy=cy, r=r, vx=vx, vy=vy,
                                  static=False, axis=axis, lo=lo, hi=hi))
    else:
        raise ValueError(name)
    return dict(name=name, seed=seed, start=start, goal=goal,
                obstacles=obstacles, zones=zones)


# ---------------------------------------------------------------------------
# Global planning: semantic / clearance weighted A* on a voxel-projected grid
# ---------------------------------------------------------------------------
class SemanticGrid:
    def __init__(self, scenario: Dict, res: float, sem_weight: float = 6.0,
                 clear_weight: float = 0.8):
        self.res = res
        self.nx = int(round(WORLD / res))
        self.ny = int(round(WORLD / res))
        self.sem_weight = sem_weight
        self.clear_weight = clear_weight
        self.boxes = [o for o in scenario["obstacles"] if o["type"] == "box"]
        self.circles_static = [o for o in scenario["obstacles"]
                               if o["type"] == "circle" and o.get("static", True)]
        n = self.nx * self.ny
        self.blocked = [False] * n
        self.risk = [0.0] * n
        self.clear_pen = [0.0] * n
        zones = scenario["zones"]
        for j in range(self.ny):
            y = (j + 0.5) * res
            for i in range(self.nx):
                x = (i + 0.5) * res
                idx = j * self.nx + i
                self.risk[idx] = semantic_risk((x, y), zones)
                dmin = 1e9
                blocked = False
                for ob in self.boxes:
                    d, _, _ = box_sdf_normal((x, y), ob)
                    dmin = min(dmin, d)
                    if d <= R_ROBOT + PLAN_PAD:
                        blocked = True
                for ob in self.circles_static:
                    d = circle_sdf((x, y), ob)
                    dmin = min(dmin, d)
                    if d <= R_ROBOT + PLAN_PAD:
                        blocked = True
                self.blocked[idx] = blocked
                if not blocked:
                    free = max(0.0, dmin - R_ROBOT - PLAN_PAD)
                    self.clear_pen[idx] = max(0.0, 1.0 - free / 0.9)
        self.edge_scale_cache: Dict[int, float] = {}

    def cell_of(self, p: Tuple[float, float]) -> Tuple[int, int]:
        i = min(self.nx - 1, max(0, int(p[0] / self.res)))
        j = min(self.ny - 1, max(0, int(p[1] / self.res)))
        return i, j

    def center(self, i: int, j: int) -> Tuple[float, float]:
        return (i + 0.5) * self.res, (j + 0.5) * self.res

    def dynamic_blocked(self, dyn_obs: Sequence[Dict]) -> set:
        blocked = set()
        for ob in dyn_obs:
            if ob["type"] != "circle" or ob.get("static", True):
                continue
            cx, cy, r = ob["cx"], ob["cy"], ob["r"]
            rad = r + R_ROBOT + PLAN_PAD
            i0 = max(0, int((cx - rad) / self.res))
            i1 = min(self.nx - 1, int((cx + rad) / self.res))
            j0 = max(0, int((cy - rad) / self.res))
            j1 = min(self.ny - 1, int((cy + rad) / self.res))
            rr = rad * rad
            for j in range(j0, j1 + 1):
                for i in range(i0, i1 + 1):
                    x, y = self.center(i, j)
                    if (x - cx) ** 2 + (y - cy) ** 2 <= rr:
                        blocked.add(j * self.nx + i)
        return blocked

    def _nearest_free(self, p: Tuple[float, float], dyn_blocked: set) -> Optional[int]:
        i, j = self.cell_of(p)
        if not self.blocked[j * self.nx + i] and (j * self.nx + i) not in dyn_blocked:
            return j * self.nx + i
        for rad in range(1, 12):
            for dj in range(-rad, rad + 1):
                for di in range(-rad, rad + 1):
                    if max(abs(di), abs(dj)) != rad:
                        continue
                    ii, jj = i + di, j + dj
                    if 0 <= ii < self.nx and 0 <= jj < self.ny:
                        idx = jj * self.nx + ii
                        if not self.blocked[idx] and idx not in dyn_blocked:
                            return idx
        return None

    def plan(self, start: Tuple[float, float], goal: Tuple[float, float],
             dyn_obs: Sequence[Dict]) -> Optional[Tuple[List[Tuple[float, float]], int]]:
        dyn_blocked = self.dynamic_blocked(dyn_obs)
        s = self._nearest_free(start, dyn_blocked)
        g = self._nearest_free(goal, dyn_blocked)
        if s is None or g is None:
            return None
        si, sj = s % self.nx, s // self.nx
        gi, gj = g % self.nx, g // self.nx
        res = self.res
        nbrs = [(-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0),
                (-1, -1, math.sqrt(2)), (1, -1, math.sqrt(2)),
                (-1, 1, math.sqrt(2)), (1, 1, math.sqrt(2))]
        n = self.nx * self.ny
        gscore = [float("inf")] * n
        parent = [-1] * n
        gscore[s] = 0.0
        def hfun(i: int, j: int) -> float:
            return math.hypot(i - gi, j - gj) * res
        heap = [(hfun(si, sj), 0.0, s)]
        closed = bytearray(n)
        expanded = 0
        while heap:
            _, gs, cur = heapq.heappop(heap)
            if closed[cur]:
                continue
            closed[cur] = 1
            expanded += 1
            if cur == g:
                break
            ci, cj = cur % self.nx, cur // self.nx
            for di, dj, step in nbrs:
                ni, nj = ci + di, cj + dj
                if ni < 0 or ni >= self.nx or nj < 0 or nj >= self.ny:
                    continue
                nidx = nj * self.nx + ni
                if closed[nidx] or self.blocked[nidx] or nidx in dyn_blocked:
                    continue
                if di != 0 and dj != 0:
                    if self.blocked[cj * self.nx + ni] or (cj * self.nx + ni) in dyn_blocked:
                        continue
                    if self.blocked[nj * self.nx + ci] or (nj * self.nx + ci) in dyn_blocked:
                        continue
                mult = 1.0 + self.sem_weight * self.risk[nidx] + self.clear_weight * self.clear_pen[nidx]
                ng = gs + step * res * mult
                if ng < gscore[nidx] - 1e-12:
                    gscore[nidx] = ng
                    parent[nidx] = cur
                    heapq.heappush(heap, (ng + hfun(ni, nj), ng, nidx))
        if parent[g] == -1 and g != s:
            return None
        cells = []
        cur = g
        while cur != -1:
            cells.append(cur)
            if cur == s:
                break
            cur = parent[cur]
        cells.reverse()
        pts = [self.center(c % self.nx, c // self.nx) for c in cells]
        pts[0] = start
        pts[-1] = goal
        pts = self._simplify(pts, dyn_blocked)
        return pts, expanded

    def _simplify(self, pts: List[Tuple[float, float]], dyn_blocked: set) -> List[Tuple[float, float]]:
        if len(pts) <= 2:
            return pts
        out = [pts[0]]
        i = 0
        while i < len(pts) - 1:
            j = len(pts) - 1
            while j > i + 1 and not self._line_free(pts[i], pts[j], dyn_blocked):
                j -= 1
            out.append(pts[j])
            i = j
        return out

    def _line_free(self, a: Tuple[float, float], b: Tuple[float, float], dyn_blocked: set) -> bool:
        dist = norm2(b[0] - a[0], b[1] - a[1])
        steps = max(2, int(dist / (self.res * 0.34)))
        for k in range(steps + 1):
            t = k / steps
            x = a[0] + (b[0] - a[0]) * t
            y = a[1] + (b[1] - a[1]) * t
            i = min(self.nx - 1, max(0, int(x / self.res)))
            j = min(self.ny - 1, max(0, int(y / self.res)))
            idx = j * self.nx + i
            if self.blocked[idx] or idx in dyn_blocked:
                return False
        return True


# ---------------------------------------------------------------------------
# Geometry / planning helpers
# ---------------------------------------------------------------------------
def polyline_length(pts: Sequence[Tuple[float, float]]) -> float:
    return sum(norm2(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1])
               for i in range(len(pts) - 1))


def project_on_polyline(p: Tuple[float, float], pts: Sequence[Tuple[float, float]]):
    best = (float("inf"), 0, 0.0, 0.0)
    s_acc = 0.0
    for i in range(len(pts) - 1):
        ax, ay = pts[i]
        bx, by = pts[i + 1]
        vx, vy = bx - ax, by - ay
        L2 = vx * vx + vy * vy
        if L2 < 1e-12:
            t = 0.0
        else:
            t = ((p[0] - ax) * vx + (p[1] - ay) * vy) / L2
            t = min(1.0, max(0.0, t))
        qx, qy = ax + t * vx, ay + t * vy
        d = norm2(p[0] - qx, p[1] - qy)
        if d < best[0]:
            seg_len = math.sqrt(L2)
            best = (d, i, t, s_acc + t * seg_len)
        s_acc += math.sqrt(L2)
    return best


def point_at_arclength(pts: Sequence[Tuple[float, float]], s: float) -> Tuple[float, float]:
    if s <= 0:
        return pts[0]
    acc = 0.0
    for i in range(len(pts) - 1):
        seg = norm2(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1])
        if acc + seg >= s and seg > 1e-12:
            t = (s - acc) / seg
            return (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t,
                    pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t)
        acc += seg
    return pts[-1]


def ray_crossing(p: Tuple[float, float], q: Tuple[float, float],
                 c: Tuple[float, float]) -> int:
    ay = p[1] - c[1]
    by = q[1] - c[1]
    if (ay > 0) == (by > 0):
        return 0
    if abs(by - ay) < 1e-12:
        return 0
    t = ay / (ay - by)
    if t <= 0.0 or t >= 1.0:
        return 0
    x_int = p[0] + t * (q[0] - p[0]) - c[0]
    if x_int <= 0.0:
        return 0
    return 1 if by > ay else -1


def homotopy_signature(pts: Sequence[Tuple[float, float]],
                       anchors: Sequence[Tuple[float, float]]) -> List[int]:
    sig = [0] * len(anchors)
    for i in range(len(pts) - 1):
        for k, c in enumerate(anchors):
            sig[k] += ray_crossing(pts[i], pts[i + 1], c)
    return sig


# ---------------------------------------------------------------------------
# Local flow policy + CBF safety filter
# ---------------------------------------------------------------------------
def flow_local_policy(p: Tuple[float, float], v_prev: Tuple[float, float],
                      plan_pts: Optional[Sequence[Tuple[float, float]]],
                      goal: Tuple[float, float]) -> Tuple[float, float]:
    if plan_pts is None or len(plan_pts) < 2:
        target = goal
    else:
        _, seg_i, _, s = project_on_polyline(p, plan_pts)
        total = polyline_length(plan_pts)
        s_target = min(total, s + LOOKAHEAD)
        target = point_at_arclength(plan_pts, s_target)
    dx = target[0] - p[0]
    dy = target[1] - p[1]
    dist = norm2(dx, dy)
    gdist = norm2(goal[0] - p[0], goal[1] - p[1])
    if dist < 1e-9:
        vdx, vdy = 0.0, 0.0
        speed = 0.0
    else:
        speed = V_MAX * min(1.0, 0.35 + gdist / 1.2)
        vdx, vdy = dx / dist * speed, dy / dist * speed
    # rectified-flow surrogate: exponential smoothing of the velocity field
    vx = FLOW_BETA * vdx + (1.0 - FLOW_BETA) * v_prev[0]
    vy = FLOW_BETA * vdy + (1.0 - FLOW_BETA) * v_prev[1]
    return clip_speed(vx, vy, V_MAX)


def cbf_constraints(p: Tuple[float, float], obstacles: Sequence[Dict],
                    margin: float, alpha: float,
                    perception_error: float = 0.0) -> List[Tuple[float, float, float]]:
    cons = []
    for ob in obstacles:
        sdf, nx, ny = obstacle_sdf_normal(p, ob)
        # depth underestimation: believe obstacle is farther by perception_error
        h = (sdf + perception_error) - R_ROBOT - margin
        if h > 1.1:
            continue
        if ob["type"] == "circle" and not ob.get("static", True):
            vox, voy = ob["vx"], ob["vy"]
        else:
            vox, voy = 0.0, 0.0
        b = (nx * vox + ny * voy) - alpha * h / DT
        cons.append((nx, ny, b))
    return cons


def _project_constraints(v_nom: Tuple[float, float],
                         cons: Sequence[Tuple[float, float, float]],
                         vmax: float) -> Optional[Tuple[float, float]]:
    if not cons:
        return clip_speed(v_nom[0], v_nom[1], vmax)
    def ok(v):
        if v[0] * v[0] + v[1] * v[1] > (vmax + 1e-7) ** 2:
            return False
        for nx, ny, b in cons:
            if nx * v[0] + ny * v[1] < b - 1e-7:
                return False
        return True
    if ok(v_nom):
        return v_nom
    cands = []
    # projection onto each halfplane boundary
    for nx, ny, b in cons:
        val = nx * v_nom[0] + ny * v_nom[1]
        cands.append((v_nom[0] + (b - val) * nx, v_nom[1] + (b - val) * ny))
    # intersection of each pair of active halfplane boundaries
    for i in range(len(cons)):
        n1x, n1y, b1 = cons[i]
        for j in range(i + 1, len(cons)):
            n2x, n2y, b2 = cons[j]
            det = n1x * n2y - n1y * n2x
            if abs(det) < 1e-9:
                continue
            cands.append(((b1 * n2y - n1y * b2) / det,
                          (n1x * b2 - b1 * n2x) / det))
    # projection onto the speed disk
    nv = norm2(v_nom[0], v_nom[1])
    if nv > 1e-12:
        cands.append((v_nom[0] / nv * vmax, v_nom[1] / nv * vmax))
    else:
        cands.append((0.0, 0.0))
    # intersections of halfplane boundaries with speed disk
    for nx, ny, b in cons:
        if abs(b) > vmax + 1e-9:
            continue
        s = math.sqrt(max(0.0, vmax * vmax - b * b))
        px, py = -ny, nx
        cands.append((b * nx + s * px, b * ny + s * py))
        cands.append((b * nx - s * px, b * ny - s * py))
    best = None
    best_d = float("inf")
    for c in cands:
        if ok(c):
            d2 = (c[0] - v_nom[0]) ** 2 + (c[1] - v_nom[1]) ** 2
            if d2 < best_d:
                best_d = d2
                best = c
    if best is None:
        return None
    return best


def cbf_safety_filter(p: Tuple[float, float], v_nom: Tuple[float, float],
                      obstacles: Sequence[Dict], margin: float = SAFETY_MARGIN,
                      alpha: float = CBF_ALPHA,
                      perception_error: float = PERCEPTION_ERROR) -> Optional[Tuple[float, float]]:
    cons = cbf_constraints(p, obstacles, margin, alpha, perception_error)
    return _project_constraints(v_nom, cons, V_MAX)


# ---------------------------------------------------------------------------
# Simulation
# ---------------------------------------------------------------------------
def collision_free_at(p: Tuple[float, float], obstacles: Sequence[Dict]) -> bool:
    for ob in obstacles:
        sdf, _, _ = obstacle_sdf_normal(p, ob)
        if sdf <= R_ROBOT - 1e-9:
            return False
    return True


def min_clearance(p: Tuple[float, float], obstacles: Sequence[Dict]) -> float:
    return min(obstacle_sdf_normal(p, ob)[0] - R_ROBOT for ob in obstacles)


def advance_dynamic(obstacles: Sequence[Dict], dt: float) -> None:
    for ob in obstacles:
        if ob["type"] != "circle" or ob.get("static", True):
            continue
        if ob["axis"] == "y":
            if ob.get("stop_y") is not None:
                target = ob["stop_y"]
                if (ob["vy"] > 0 and ob["cy"] >= target) or (ob["vy"] < 0 and ob["cy"] <= target):
                    ob["cy"] = target
                    ob["vy"] = 0.0
                    continue
                if abs(ob["cy"] - target) <= abs(ob["vy"]) * dt:
                    ob["cy"] = target
                    ob["vy"] = 0.0
                    continue
            ob["cy"] += ob["vy"] * dt
            lo, hi = ob["lo"], ob["hi"]
            if ob["cy"] < lo:
                ob["cy"] = lo + (lo - ob["cy"])
                ob["vy"] = -ob["vy"]
            elif ob["cy"] > hi:
                ob["cy"] = hi - (ob["cy"] - hi)
                ob["vy"] = -ob["vy"]
        else:
            if ob.get("stop_x") is not None:
                target = ob["stop_x"]
                if (ob["vx"] > 0 and ob["cx"] >= target) or (ob["vx"] < 0 and ob["cx"] <= target):
                    ob["cx"] = target
                    ob["vx"] = 0.0
                    continue
                if abs(ob["cx"] - target) <= abs(ob["vx"]) * dt:
                    ob["cx"] = target
                    ob["vx"] = 0.0
                    continue
            ob["cx"] += ob["vx"] * dt
            lo, hi = ob["lo"], ob["hi"]
            if ob["cx"] < lo:
                ob["cx"] = lo + (lo - ob["cx"])
                ob["vx"] = -ob["vx"]
            elif ob["cx"] > hi:
                ob["cx"] = hi - (ob["cx"] - hi)
                ob["vx"] = -ob["vx"]


_GRID_CACHE: Dict[Tuple, SemanticGrid] = {}
_SCEN_CACHE: Dict[Tuple[str, int], Dict] = {}


def _get_scenario(name: str, seed: int) -> Dict:
    key = (name, seed)
    if key not in _SCEN_CACHE:
        _SCEN_CACHE[key] = build_scenario(name, seed)
    return _SCEN_CACHE[key]


def _get_grid(scenario: Dict, res: float, sem_weight: float) -> SemanticGrid:
    key = (scenario["name"], scenario["seed"], round(res, 4), round(sem_weight, 4))
    if key not in _GRID_CACHE:
        _GRID_CACHE[key] = SemanticGrid(scenario, res, sem_weight=sem_weight)
    return _GRID_CACHE[key]


def run_episode(scenario: Dict, mode: str, res: float = 0.2,
                sem_weight: float = 6.0, margin: float = SAFETY_MARGIN,
                perception_error: float = PERCEPTION_ERROR) -> Dict:
    rng = random.Random(scenario["seed"] * 131 + 7)
    obstacles = []
    for o in scenario["obstacles"]:
        oo = dict(o)
        if oo["type"] == "circle" and not oo.get("static", True):
            oo["base_cx"], oo["base_cy"] = oo["cx"], oo["cy"]
        obstacles.append(oo)
    start = tuple(scenario["start"])
    goal = tuple(scenario["goal"])
    zones = scenario["zones"]
    p = start
    v = (0.0, 0.0)
    effective_sem_weight = 0.0 if mode == "no_semantic" else sem_weight
    grid = _get_grid(scenario, res, effective_sem_weight)
    anchors = [(ob["cx"], ob["cy"]) for ob in obstacles
               if ob["type"] == "circle" and ob.get("static", True)]

    use_plan = mode not in ("reactive",)
    use_cbf = mode not in ("plan_only",)
    replan_mode = {
        "reactive": "none",
        "plan_only": "event",
        "proposed": "event",
        "no_replan": "once",
        "every_step": "every",
        "no_semantic": "event",
        "proposed_mixed_sem": "event",
    }[mode]

    plan_pts: Optional[List[Tuple[float, float]]] = None
    plan_ref_sig: Optional[List[int]] = None
    moved_sig = [0] * len(anchors)
    nodes_expanded = 0
    replans = 0
    last_replan_t = -1e9
    history = deque(maxlen=STALL_WINDOW)
    collision = False
    success = False
    infeasible_steps = 0
    safety_violation_steps = 0
    min_clear = 1e9
    risk_integral = 0.0
    path_len = 0.0
    accel_energy = 0.0
    steps_run = 0
    planner_time = 0.0
    cbf_time = 0.0
    prev_v = (0.0, 0.0)

    def do_plan():
        nonlocal plan_pts, plan_ref_sig, moved_sig, nodes_expanded, planner_time
        t0 = time.perf_counter()
        result = grid.plan(p, goal, obstacles)
        planner_time += time.perf_counter() - t0
        if result is None:
            return False
        pts, exp = result
        plan_pts = pts
        nodes_expanded += exp
        plan_ref_sig = homotopy_signature(plan_pts, anchors)
        moved_sig = [0] * len(anchors)
        return True

    if use_plan and replan_mode in ("event", "once", "every"):
        do_plan()

    max_steps = MAX_STEPS
    for step in range(max_steps):
        steps_run += 1
        # replan-trigger evaluation (event-triggered)
        if use_plan and replan_mode == "every" and step > 0:
            do_plan()
            replans += 1
            last_replan_t = step * DT
        elif use_plan and replan_mode == "event" and step > 0:
            trigger = False
            # (a) homotopy consistency gate
            if plan_pts is not None and plan_ref_sig is not None and anchors:
                d_now, seg_i, _, _ = project_on_polyline(p, plan_pts)
                rem = [p] + list(plan_pts[seg_i + 1:])
                rem_sig = homotopy_signature(rem, anchors)
                if [moved_sig[k] + rem_sig[k] for k in range(len(anchors))] != plan_ref_sig:
                    trigger = True
            # (b) tube deviation
            if plan_pts is not None:
                d_now, _, _, _ = project_on_polyline(p, plan_pts)
                if d_now > DEV_THRESH:
                    trigger = True
            # (c) upcoming path blocked by dynamic obstacle (0.4s prediction)
            if plan_pts is not None:
                _, seg_i, _, s_now = project_on_polyline(p, plan_pts)
                probe = [point_at_arclength(plan_pts, s_now + ds)
                         for ds in (0.4, 0.8, 1.2, 1.6)]
                for ob in obstacles:
                    if ob["type"] == "circle" and not ob.get("static", True):
                        px = ob["cx"] + ob["vx"] * 0.4
                        py = ob["cy"] + ob["vy"] * 0.4
                        rad = ob["r"] + R_ROBOT + margin + 0.12
                        for q in probe:
                            if norm2(q[0] - px, q[1] - py) < rad:
                                trigger = True
                                break
                    if trigger:
                        break
            # (d) progress stall
            if len(history) >= STALL_WINDOW:
                d_old = history[0]
                if norm2(p[0] - d_old[0], p[1] - d_old[1]) < STALL_DIST:
                    trigger = True
            if trigger and step * DT - last_replan_t >= REPLAN_INTERVAL:
                if do_plan():
                    replans += 1
                    last_replan_t = step * DT
        # nominal flow policy
        if mode == "reactive":
            v_nom = flow_local_policy(p, v, None, goal)
        else:
            v_nom = flow_local_policy(p, v, plan_pts, goal)
        # safety filter
        if use_cbf:
            t0 = time.perf_counter()
            v_cmd = cbf_safety_filter(p, v_nom, obstacles, margin=margin,
                                      perception_error=perception_error)
            cbf_time += time.perf_counter() - t0
            if v_cmd is None:
                infeasible_steps += 1
                v_cmd = (0.0, 0.0)
        else:
            v_cmd = v_nom
        nxt = (p[0] + v_cmd[0] * DT, p[1] + v_cmd[1] * DT)
        # integrate dynamic obstacles to t+dt
        advance_dynamic(obstacles, DT)
        # track homotopy of executed motion (static anchors)
        if use_plan:
            for k, c in enumerate(anchors):
                moved_sig[k] += ray_crossing(p, nxt, c)
        # measure risk along step
        mid = (0.5 * (p[0] + nxt[0]), 0.5 * (p[1] + nxt[1]))
        risk_integral += semantic_risk(mid, zones) * norm2(nxt[0] - p[0], nxt[1] - p[1])
        path_len += norm2(nxt[0] - p[0], nxt[1] - p[1])
        accel_energy += ((v_cmd[0] - prev_v[0]) ** 2 + (v_cmd[1] - prev_v[1]) ** 2)
        prev_v = v_cmd
        p = nxt
        v = v_cmd
        history.append(p)
        clr = min_clearance(p, obstacles)
        min_clear = min(min_clear, clr)
        if clr < -1e-9:
            collision = True
            break
        if clr < margin - 0.02:
            safety_violation_steps += 1
        if norm2(p[0] - goal[0], p[1] - goal[1]) <= GOAL_TOL:
            success = True
            break
    straight = max(1e-6, norm2(goal[0] - start[0], goal[1] - start[1]))
    return dict(
        mode=mode, scenario=scenario["name"], success=success,
        collision=collision, timeout=(not success and not collision),
        steps=steps_run, time_s=steps_run * DT,
        path_len=path_len, path_ratio=path_len / straight,
        risk=risk_integral, min_clear=min_clear,
        safety_violations=safety_violation_steps,
        infeasible=infeasible_steps, replans=replans,
        nodes=nodes_expanded,
        accel=accel_energy / max(1, steps_run),
        planner_ms=planner_time * 1000.0,
        cbf_ms=cbf_time * 1000.0,
    )


def aggregate(rows: Sequence[Dict]) -> Dict:
    n = len(rows)
    return dict(
        n=n,
        success=sum(r["success"] for r in rows) / n,
        collision=sum(r["collision"] for r in rows) / n,
        timeout=sum(r["timeout"] for r in rows) / n,
        time_s=sum(r["time_s"] for r in rows) / n,
        path_ratio=sum(r["path_ratio"] for r in rows) / n,
        risk=sum(r["risk"] for r in rows) / n,
        min_clear=min(r["min_clear"] for r in rows),
        safety_viol=sum(r["safety_violations"] for r in rows) / n,
        infeasible=sum(r["infeasible"] for r in rows) / n,
        replans=sum(r["replans"] for r in rows) / n,
        nodes=sum(r["nodes"] for r in rows) / n,
        accel=sum(r["accel"] for r in rows) / n,
        planner_ms=sum(r["planner_ms"] for r in rows) / n,
        cbf_ms=sum(r["cbf_ms"] for r in rows) / n,
        steps=sum(r["steps"] for r in rows) / n,
    )


# ---------------------------------------------------------------------------
# Shielded routing experiment (link to DFV-SR sparse MoFE)
# ---------------------------------------------------------------------------
def shielded_routing_eval(seed: int = SEED) -> Dict:
    rng = random.Random(seed + 99)
    n = 2000
    unsafe_unshielded = 0
    unsafe_shielded = 0
    fallbacks = 0
    for _ in range(n):
        # 6 expert maneuver proposals in 2D velocity space around a nearby obstacle
        h0 = rng.uniform(-0.05, 0.6)
        nx, ny = rng.uniform(-1, 1), rng.uniform(-1, 1)
        nb = math.hypot(nx, ny) + 1e-9
        nx, ny = nx / nb, ny / nb
        obstacle_vel = (rng.uniform(-0.8, 0.8), rng.uniform(-0.8, 0.8))
        experts = []
        for _k in range(6):
            ang = rng.uniform(-math.pi, math.pi)
            spd = rng.uniform(0.2, V_MAX)
            experts.append((spd * math.cos(ang), spd * math.sin(ang)))
        # router scores: preference + noise; top-k = 2
        scores = [rng.random() for _ in experts]
        top = sorted(range(len(experts)), key=lambda i: scores[i], reverse=True)[:2]
        # safety check for each selected expert (one-step CBF feasibility)
        def safe(vel):
            b = (nx * obstacle_vel[0] + ny * obstacle_vel[1]) - CBF_ALPHA * h0 / DT
            return nx * vel[0] + ny * vel[1] >= b - 1e-9
        unshielded_unsafe = any(not safe(experts[i]) for i in top)
        safe_top = [i for i in top if safe(experts[i])]
        if not safe_top:
            # shield falls back to a feasible braking/evasion action if possible
            fallback = [i for i in range(6) if safe(experts[i])]
            if fallback:
                safe_choice = fallback[0]
                shielded_unsafe = False
            else:
                fallbacks += 1
                shielded_unsafe = True
        else:
            shielded_unsafe = False
        unsafe_unshielded += int(unshielded_unsafe)
        unsafe_shielded += int(shielded_unsafe)
    return dict(n=n, unshielded_unsafe=unsafe_unshielded / n,
                shielded_unsafe=unsafe_shielded / n,
                no_feasible_expert=fallbacks / n)


# ---------------------------------------------------------------------------
# Main evaluation
# ---------------------------------------------------------------------------
def main() -> None:
    t_start = time.perf_counter()
    print("=" * 100)
    print("DFV-AP (Round 2): Avoidance-Control + Path-Planning coupled DFV (proxy simulation)")
    print("=" * 100)
    print(f"seed={SEED} | dt={DT}s | vmax={V_MAX}m/s | robot_r={R_ROBOT}m | "
          f"deadline(DFV-SR budget)=15ms | margin={SAFETY_MARGIN}m | alpha={CBF_ALPHA}")

    scenarios = ["clutter", "dynamic", "semantic", "blockage", "mixed"]
    seeds_per = 12
    modes = ["reactive", "plan_only", "no_replan", "no_semantic", "proposed", "every_step"]
    labels = {
        "reactive": "Reactive+CBF (no global plan)",
        "plan_only": "Global plan, no CBF",
        "no_replan": "Proposed w/o replanning",
        "no_semantic": "Proposed w/o semantic cost",
        "proposed": "DFV-AP Full (proposed)",
        "every_step": "DFV-AP replan every step",
    }
    all_rows: Dict[Tuple[str, str], List[Dict]] = {}
    for sc in scenarios:
        for mode in modes:
            rows = []
            for s in range(seeds_per):
                scenario = _get_scenario(sc, SEED + s)
                rows.append(run_episode(scenario, mode))
            all_rows[(sc, mode)] = rows

    print("\n[1] Scenario-level results (12 seeds/scenario, grid res=0.2m, sem_weight=6.0)")
    for sc in scenarios:
        print(f"\n  -- Scenario: {sc} --")
        hdr = (f"  {'Variant':34s} {'Succ':>6s} {'Coll':>6s} {'TO':>6s} {'Time':>6s} "
               f"{'Risk':>6s} {'MinClr':>7s} {'Replan':>6s} {'Nodes':>7s} {'Accel':>7s} {'Viol':>5s}")
        print(hdr)
        print("  " + "-" * (len(hdr) - 2))
        for mode in modes:
            a = aggregate(all_rows[(sc, mode)])
            print(f"  {labels[mode]:34s} {a['success']:6.2f} {a['collision']:6.2f} "
                  f"{a['timeout']:6.2f} {a['time_s']:6.1f}s {a['risk']:6.2f} "
                  f"{a['min_clear']:7.3f} {a['replans']:6.1f} {a['nodes']:7.0f} "
                  f"{a['accel']:7.3f} {a['safety_viol']:5.1f}")

    print("\n[2] Overall averages across 5 scenarios")
    hdr = (f"{'Variant':34s} {'Succ':>6s} {'Coll':>6s} {'TO':>6s} {'Risk':>6s} "
           f"{'Replan':>6s} {'Nodes':>7s} {'PlannerMs':>10s} {'CBFms/step':>11s} {'Viol':>5s}")
    print(hdr)
    print("-" * len(hdr))
    overall = {}
    for mode in modes:
        rows = []
        for sc in scenarios:
            rows.extend(all_rows[(sc, mode)])
        a = aggregate(rows)
        overall[mode] = a
        print(f"{labels[mode]:34s} {a['success']:6.2f} {a['collision']:6.2f} "
              f"{a['timeout']:6.2f} {a['risk']:6.2f} {a['replans']:6.1f} "
              f"{a['nodes']:7.0f} {a['planner_ms']:10.2f} {a['cbf_ms'] / max(1, sum(r['steps'] for r in rows) / len(rows)):11.3f} "
              f"{a['safety_viol']:5.1f}")

    # proposal relative to baselines
    p_full = overall["proposed"]
    p_rea = overall["reactive"]
    p_nocbf = overall["plan_only"]
    p_nore = overall["no_replan"]

    print("\n[3] Planning resolution trade-off (semantic scenario, 10 seeds)")
    for res in (0.30, 0.20, 0.15):
        rows = [run_episode(_get_scenario("semantic", SEED + s), "proposed", res=res)
                for s in range(10)]
        a = aggregate(rows)
        print(f"  res={res:4.2f}m  success={a['success']:.2f} coll={a['collision']:.2f} "
              f"TO={a['timeout']:.2f} risk={a['risk']:.2f} nodes={a['nodes']:.0f} "
              f"planner_ms={a['planner_ms']:.2f} minClr={a['min_clear']:.3f}")
    print("\n[3b] Safety-margin trade-off under depth error (dynamic scenario, 10 seeds, "
          "perception_error=0.06m)")
    for mrg in (0.00, 0.02, 0.06, 0.10, 0.20):
        rows = [run_episode(_get_scenario("dynamic", SEED + s), "proposed",
                            margin=mrg, perception_error=0.06)
                for s in range(10)]
        a = aggregate(rows)
        print(f"  margin={mrg:4.2f}m success={a['success']:.2f} coll={a['collision']:.2f} "
              f"TO={a['timeout']:.2f} minClr={a['min_clear']:.3f} viol={a['safety_viol']:.1f}")
    print("\n[3c] Safety-liveness trade-off in a narrow gate (blockage scenario, 10 seeds, "
          "perception_error=0.06m)")
    for mrg in (0.10, 0.20, 0.32):
        rows = [run_episode(_get_scenario("blockage", SEED + s), "proposed",
                            margin=mrg, perception_error=0.06)
                for s in range(10)]
        a = aggregate(rows)
        print(f"  margin={mrg:4.2f}m success={a['success']:.2f} coll={a['collision']:.2f} "
              f"TO={a['timeout']:.2f} minClr={a['min_clear']:.3f} viol={a['safety_viol']:.1f}")

    print("\n[4] Safety-shielded sparse routing (2000 synthetic proposals, top-k=2)")
    sr = shielded_routing_eval()
    print(f"  unsafe top-k selection, no shield : {sr['unshielded_unsafe']*100:5.1f}%")
    print(f"  unsafe selection, shielded router : {sr['shielded_unsafe']*100:5.1f}%")
    print(f"  no feasible expert found (brake)  : {sr['no_feasible_expert']*100:5.1f}%")

    print("\n[5] Complexity / latency accounting (proxy, includes Python overhead)")
    cbf_per_step_ms = sum(r["cbf_ms"] for r in all_rows[("mixed", "proposed")]) / \
        max(1, sum(r["steps"] for r in all_rows[("mixed", "proposed")]))
    plan_ms = sum(r["planner_ms"] for r in all_rows[("mixed", "proposed")]) / len(all_rows[("mixed", "proposed")])
    plan_calls = sum(r["replans"] + 1 for r in all_rows[("mixed", "proposed")]) / len(all_rows[("mixed", "proposed")])
    avg_time = sum(r["time_s"] for r in all_rows[("mixed", "proposed")]) / len(all_rows[("mixed", "proposed")])
    proposed_mixed = all_rows[("mixed", "proposed")]
    mean_steps = sum(r["steps"] for r in proposed_mixed) / len(proposed_mixed)
    plan_per_call = plan_ms / max(1.0, plan_calls)
    dfv_base = 11.42  # DFV-SR Round-1 final-state control latency (ms)
    print(f"  CBF-QP per step (mean, Python): {cbf_per_step_ms:.3f} ms")
    print(f"  event-triggered planner total/episode: {plan_ms:.2f} ms over {plan_calls:.1f} calls "
          f"= {plan_per_call:.2f} ms/call")
    print(f"  amortized planner {plan_ms / max(1.0, mean_steps):.3f} ms/step; "
          f"DFV-SR base {dfv_base:.2f}ms -> amortized control {dfv_base + cbf_per_step_ms + plan_ms / max(1.0, mean_steps):.2f}ms, "
          f"synchronous worst-case {dfv_base + cbf_per_step_ms + plan_per_call:.2f}ms (budget 15ms)")
    print(f"  replan-every-step planner total/episode: "
          f"{sum(r['planner_ms'] for r in all_rows[('mixed', 'every_step')]) / len(all_rows[('mixed', 'every_step')]):.2f} ms")
    print(f"  total nodes expanded/episode: proposed="
          f"{sum(r['nodes'] for r in all_rows[('mixed', 'proposed')]) / len(all_rows[('mixed', 'proposed')]):.0f}, "
          f"every-step={sum(r['nodes'] for r in all_rows[('mixed', 'every_step')]) / len(all_rows[('mixed', 'every_step')]):.0f}")

    print("\n[Key takeaways]")
    print(f"  - Full DFV-AP: success={p_full['success']:.2f}, collision={p_full['collision']:.2f}, "
          f"timeout={p_full['timeout']:.2f}, semantic risk={p_full['risk']:.2f}, "
          f"safety-margin violations={p_full['safety_viol']:.2f}")
    print(f"  - vs Reactive+CBF (no planning): success {p_rea['success']:.2f} -> {p_full['success']:.2f}"
          f" (local-minimum timeouts {p_rea['timeout']:.2f} -> {p_full['timeout']:.2f})")
    print(f"  - vs Plan-only w/o CBF: collision {p_nocbf['collision']:.2f} -> {p_full['collision']:.2f}")
    print(f"  - vs w/o replanning: success {p_nore['success']:.2f} -> {p_full['success']:.2f}")
    print(f"  - Event-triggered replanning nodes vs every-step: "
          f"{overall['proposed']['nodes']:.0f} vs {overall['every_step']['nodes']:.0f} "
          f"({overall['proposed']['nodes'] / max(1.0, overall['every_step']['nodes']) * 100:.1f}%)")
    print(f"  - Shielded routing cuts unsafe selections from {sr['unshielded_unsafe']*100:.1f}% "
          f"to {sr['shielded_unsafe']*100:.1f}%")
    print(f"  - Total script runtime: {time.perf_counter() - t_start:.1f}s")


if __name__ == "__main__":
    main()
