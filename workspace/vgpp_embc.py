from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Callable
import heapq
import math
import numpy as np


# ==================== 基础几何与规划 ====================

@dataclass
class CircleObstacle:
    x: float
    y: float
    r: float

    def clearance(self, x: float, y: float) -> float:
        return math.hypot(x - self.x, y - self.y) - self.r


@dataclass
class BoxObstacle:
    x0: float
    y0: float
    x1: float
    y1: float

    def clearance(self, x: float, y: float) -> float:
        dx = max(self.x0 - x, 0.0, x - self.x1)
        dy = max(self.y0 - y, 0.0, y - self.y1)
        if dx == 0.0 and dy == 0.0:
            return -min(x - self.x0, self.x1 - x, y - self.y0, self.y1 - y)
        return math.hypot(dx, dy)


@dataclass
class Affect:
    label: str = "calm"
    confidence: float = 0.8

    @property
    def speed_cap(self) -> float:
        return {"calm": 1.0, "anxious": 0.55, "excited": 1.1, "fatigued": 0.70}[self.label]

    @property
    def margin_boost(self) -> float:
        return {"calm": 0.02, "anxious": 0.10, "excited": 0.04, "fatigued": 0.08}[self.label]


@dataclass
class VLAProposal:
    waypoint: Tuple[float, float]
    confidence: float
    action_chunk: Tuple[float, float]
    source: str = "vla"


@dataclass
class PlanResult:
    feasible: bool
    path: List[Tuple[float, float]] = field(default_factory=list)
    cost: float = float("inf")
    min_clearance: float = -float("inf")
    reason: str = ""


class GridPlanner:
    """2D A* + clearance-aware cost. 代表经典路径规划器（几何/运动学约束）。"""

    def __init__(self, obstacles: List, res: float = 0.025,
                 bounds: Tuple[float, float, float, float] = (0.0, 1.0, 0.0, 1.0)):
        self.obstacles = obstacles
        self.res = res
        self.x0, self.x1, self.y0, self.y1 = bounds
        self.nx = int(round((self.x1 - self.x0) / res)) + 1
        self.ny = int(round((self.y1 - self.y0) / res)) + 1

    def clearance(self, x: float, y: float) -> float:
        d = min(x - self.x0, self.x1 - x, y - self.y0, self.y1 - y)
        for ob in self.obstacles:
            d = min(d, ob.clearance(x, y))
        return d

    def to_idx(self, x: float, y: float) -> Tuple[int, int]:
        return (int(round((x - self.x0) / self.res)),
                int(round((y - self.y0) / self.res)))

    def to_xy(self, i: int, j: int) -> Tuple[float, float]:
        return (self.x0 + i * self.res, self.y0 + j * self.res)

    def _nearest_free(self, x: float, y: float, margin: float) -> Optional[Tuple[int, int]]:
        i0, j0 = self.to_idx(x, y)
        best, best_d = None, 1e9
        for di in range(-4, 5):
            for dj in range(-4, 5):
                i, j = i0 + di, j0 + dj
                if not (0 <= i < self.nx and 0 <= j < self.ny):
                    continue
                px, py = self.to_xy(i, j)
                if self.clearance(px, py) >= margin:
                    d = (px - x) ** 2 + (py - y) ** 2
                    if d < best_d:
                        best, best_d = (i, j), d
        return best

    def plan(self, start: Tuple[float, float], goal: Tuple[float, float],
             margin: float = 0.03) -> PlanResult:
        if self.clearance(*start) < 0.5 * margin:
            s = self._nearest_free(*start, margin)
        else:
            s = self.to_idx(*start)
        if self.clearance(*goal) < margin:
            g = self._nearest_free(*goal, margin)
            if g is None:
                return PlanResult(False, reason="goal_blocked")
        else:
            g = self.to_idx(*goal)
        if s is None:
            return PlanResult(False, reason="start_blocked")
        grid_free = {}
        def free(i: int, j: int) -> bool:
            key = (i, j)
            if key not in grid_free:
                px, py = self.to_xy(i, j)
                grid_free[key] = self.clearance(px, py) >= margin
            return grid_free[key]
        if not free(*s) or not free(*g):
            return PlanResult(False, reason="no_free_cell")
        def h(a, b):
            ax, ay = self.to_xy(*a)
            bx, by = self.to_xy(*b)
            return math.hypot(ax - bx, ay - by)
        frontier = [(h(s, g), 0.0, s)]
        came = {s: None}
        gcost = {s: 0.0}
        moves = [(-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0),
                 (-1, -1, math.sqrt(2)), (-1, 1, math.sqrt(2)),
                 (1, -1, math.sqrt(2)), (1, 1, math.sqrt(2))]
        found = False
        while frontier:
            _, gc, cur = heapq.heappop(frontier)
            if cur == g:
                found = True
                break
            if gc > gcost.get(cur, 1e18) + 1e-12:
                continue
            cx, cy = self.to_xy(*cur)
            for di, dj, w in moves:
                ni, nj = cur[0] + di, cur[1] + dj
                if not (0 <= ni < self.nx and 0 <= nj < self.ny):
                    continue
                if not free(ni, nj):
                    continue
                nx_, ny_ = self.to_xy(ni, nj)
                c = self.clearance(nx_, ny_)
                # 靠近障碍物增加代价，使路径远离障碍
                penalty = 0.6 / (c + 0.02)
                ng = gc + w * self.res * (1.0 + penalty)
                if ng < gcost.get((ni, nj), 1e18):
                    gcost[(ni, nj)] = ng
                    came[(ni, nj)] = cur
                    heapq.heappush(frontier, (ng + h((ni, nj), g), ng, (ni, nj)))
        if not found:
            return PlanResult(False, reason="no_path")
        path = []
        cur = g
        while cur is not None:
            path.append(self.to_xy(*cur))
            cur = came[cur]
        path.reverse()
        # 用真实起终点替换网格端点，并做简单的直线可见性平滑
        path[0] = start
        path[-1] = goal
        path = self._shortcut(path, margin)
        min_cl = min(self.clearance(px, py) for px, py in path)
        length = sum(math.hypot(path[k + 1][0] - path[k][0],
                                path[k + 1][1] - path[k][1])
                     for k in range(len(path) - 1))
        return PlanResult(True, path, length, min_cl, "ok")

    def _segment_free(self, a, b, margin: float, samples: int = 20) -> bool:
        for k in range(samples + 1):
            t = k / samples
            x = a[0] + t * (b[0] - a[0])
            y = a[1] + t * (b[1] - a[1])
            if self.clearance(x, y) < margin:
                return False
        return True

    def _shortcut(self, path, margin: float):
        if len(path) <= 2:
            return path
        out = [path[0]]
        i = 0
        while i < len(path) - 1:
            j = len(path) - 1
            while j > i + 1 and not self._segment_free(path[i], path[j], margin):
                j -= 1
            out.append(path[j])
            i = j
        return out


# ==================== VLA 语义提议器（模拟） ====================

SEMANTIC_TARGETS = {
    "杯子": (0.86, 0.86, "shelf"),
    "瓶子": (0.16, 0.84, "rack"),
    "工具": (0.84, 0.18, "bench"),
}

class SimVLA:
    """模拟 VLA：指令 + 观测 -> 语义 waypoint + 动作块 + 置信度。

    用噪声和偶发'语义幻觉'模拟真实 VLA 的空间不精确与不可行提议。
    """
    def __init__(self, rng: np.random.Generator, noise: float = 0.11,
                 hallu_prob: float = 0.35, obs_center: Tuple[float, float] = (0.5, 0.5)):
        self.rng = rng
        self.noise = noise
        self.hallu_prob = hallu_prob
        self.obs_center = obs_center

    def propose(self, instruction: str, obs: Optional[Tuple[float, float]] = None,
                k: int = 8) -> List[VLAProposal]:
        target = None
        for key, (tx, ty, _) in SEMANTIC_TARGETS.items():
            if key in instruction:
                target = (tx, ty)
                break
        if target is None:
            target = (0.86, 0.86)
        out = []
        for idx in range(k):
            if idx == 0:
                wp = target
                conf = 0.92
            else:
                wp = (float(np.clip(target[0] + self.rng.normal(0, self.noise), 0, 1)),
                      float(np.clip(target[1] + self.rng.normal(0, self.noise), 0, 1)))
                conf = float(np.clip(0.9 * math.exp(-0.5 * ((wp[0] - target[0]) ** 2 +
                                                             (wp[1] - target[1]) ** 2) / (self.noise ** 2)) +
                                     0.05 * self.rng.random(), 0.01, 0.99))
            # 偶发空间幻觉：把 waypoint 投到障碍物内部/后方
            if self.rng.random() < self.hallu_prob:
                wp = (self.rng.uniform(0.35, 0.65), self.rng.uniform(0.45, 0.70))
                conf = float(self.rng.uniform(0.35, 0.95))
                src = "hallucinated"
            else:
                src = "grounded"
            ang = math.atan2(wp[1] - self.obs_center[1], wp[0] - self.obs_center[0])
            out.append(VLAProposal(wp, conf, (math.cos(ang), math.sin(ang)), src))
        # 按置信度排序，模拟 VLA 先验解码
        out.sort(key=lambda p: -p.confidence)
        return out


# ==================== 耦合选择：可行性反向修正 ====================

@dataclass
class SelectionResult:
    proposal: Optional[VLAProposal]
    plan: Optional[PlanResult]
    score: float
    rejected: int
    repaired: bool


class FeasibilityAwareDecoder:
    """在 VLA 候选中用路径规划器做可行性过滤与打分（语义-几何耦合解码）。"""

    def __init__(self, planner: GridPlanner, lambda_geo: float = 2.0,
                 lambda_risk: float = 1.5, repair: bool = True,
                 rerank: bool = True):
        self.planner = planner
        self.lambda_geo = lambda_geo
        self.lambda_risk = lambda_risk
        self.repair = repair
        self.rerank = rerank

    def decode(self, proposals: List[VLAProposal], start: Tuple[float, float],
               margin: float) -> SelectionResult:
        candidates = proposals
        if not self.rerank:
            candidates = proposals[:1]
        best: Optional[Tuple[float, VLAProposal, PlanResult]] = None
        rejected = 0
        for p in candidates:
            plan = self.planner.plan(start, p.waypoint, margin=margin)
            if not plan.feasible and self.repair:
                # 修复：把不可行 waypoint 投影到最近可行域，再复规划
                free = self.planner._nearest_free(p.waypoint[0], p.waypoint[1], margin)
                if free is not None:
                    rwp = self.planner.to_xy(*free)
                    plan2 = self.planner.plan(start, rwp, margin=margin)
                    if plan2.feasible:
                        plan = plan2
                        p = VLAProposal(rwp, p.confidence * 0.85, p.action_chunk, "repaired")
            if not plan.feasible:
                rejected += 1
                continue
            # 语义置信度 + 几何可行性/路径代价 - 风险(低净空)
            clearance_risk = max(0.0, margin + 0.08 - plan.min_clearance)
            score = (math.log(p.confidence + 1e-6)
                     - self.lambda_geo * plan.cost
                     - self.lambda_risk * clearance_risk)
            repaired = (p.source == "repaired")
            if best is None or score > best[0]:
                best = (score, p, plan)
        if best is None:
            return SelectionResult(None, None, -float("inf"), rejected, False)
        return SelectionResult(best[1], best[2], best[0], rejected,
                               best[1].source == "repaired")


# ==================== 事件自动机 + 分块执行 ====================

class PathAutomaton:
    """将路径执行切分为可验证块：approach -> transit_k -> final。"""

    def __init__(self, n_segments: int = 4):
        self.n_segments = n_segments
        self.milestones = [f"transit_{i}" for i in range(n_segments)] + ["done"]

    def decompose(self, path: List[Tuple[float, float]]) -> List[Dict]:
        if not path or len(path) < 2:
            return []
        # 按弧长均匀切块，模拟自动机里程碑之间的块
        cum = [0.0]
        for i in range(1, len(path)):
            cum.append(cum[-1] + math.hypot(path[i][0] - path[i - 1][0],
                                            path[i][1] - path[i - 1][1]))
        total = cum[-1]
        if total < 1e-9:
            return []
        chunks = []
        n = self.n_segments
        for k in range(n):
            s_arc = total * k / n
            e_arc = total * (k + 1) / n
            pts = []
            # 插入分界点
            for j in range(len(path)):
                if s_arc - 1e-9 <= cum[j] <= e_arc + 1e-9:
                    pts.append(path[j])
            if not pts:
                pts = [self._interp(path, cum, s_arc), self._interp(path, cum, e_arc)]
            else:
                pts = [self._interp(path, cum, s_arc)] + pts + [self._interp(path, cum, e_arc)]
            length = e_arc - s_arc
            chunks.append({
                "name": f"chunk_{k}",
                "milestone": self.milestones[k],
                "pts": pts,
                "length": length,
            })
        return chunks

    @staticmethod
    def _interp(path, cum, arc):
        for j in range(1, len(path)):
            if cum[j] >= arc - 1e-12:
                denom = max(cum[j] - cum[j - 1], 1e-12)
                t = (arc - cum[j - 1]) / denom
                t = min(1.0, max(0.0, t))
                return (path[j - 1][0] + t * (path[j][0] - path[j - 1][0]),
                        path[j - 1][1] + t * (path[j][1] - path[j - 1][1]))
        return path[-1]


def execute_path(planner: GridPlanner, path: List[Tuple[float, float]],
                 affect: Affect, latency: float = 0.02,
                 chunk_horizon: float = 0.25) -> Dict:
    """沿路径执行块，检查碰撞/净空/deadline。速度与安全边际受情感调制。"""
    if not path or len(path) < 2:
        return {"success": False, "collision": False, "min_clearance": 0.0,
                "deadline_violations": 1, "n_chunks": 0, "duration": 0.0}
    margin = 0.03 + affect.margin_boost
    # 沿路径密集采样检测碰撞
    dense = []
    for i in range(len(path) - 1):
        a, b = path[i], path[i + 1]
        steps = max(2, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.01))
        for s in range(steps):
            t = s / steps
            dense.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
    dense.append(path[-1])
    min_cl = min(planner.clearance(px, py) for px, py in dense)
    collision = min_cl < 0.0
    # 块分解与执行时间
    chunks = PathAutomaton(4).decompose(path)
    speed = 1.0 * affect.speed_cap
    duration = 0.0
    deadline_viol = 0
    for c in chunks:
        nominal = c["length"] / max(speed, 1e-6)
        # deadline 包含延迟观测+指令的往返与安全 slack
        deadline = nominal + latency * 2.0 + 0.05
        arrival = duration + nominal + latency
        if arrival > deadline + 1e-9:
            deadline_viol += 1
        duration += nominal
    return {
        "success": (not collision) and min_cl >= margin * 0.5,
        "collision": collision,
        "min_clearance": min_cl,
        "deadline_violations": deadline_viol,
        "n_chunks": len(chunks),
        "duration": duration,
    }


# ==================== 对比实验 ====================

def make_obstacles():
    return [
        CircleObstacle(0.45, 0.52, 0.15),
        CircleObstacle(0.72, 0.30, 0.11),
        BoxObstacle(0.55, 0.62, 0.60, 0.95),
    ]


def run_episode(method: str, instruction: str, affect: Affect,
                seed: int, noise: float = 0.11, hallu_prob: float = 0.35,
                latency: float = 0.02) -> Dict:
    rng = np.random.default_rng(seed)
    obstacles = make_obstacles()
    planner = GridPlanner(obstacles, res=0.025)
    start = (0.12, 0.10)
    vla = SimVLA(rng, noise=noise, hallu_prob=hallu_prob,
                 obs_center=((0.4, 0.4)))
    margin = 0.03 + affect.margin_boost
    K = 8
    proposals = vla.propose(instruction, k=K)
    result = {"method": method, "affect": affect.label, "seed": seed,
              "vla_queries": 1, "rejected": 0, "repaired": False}

    if method == "pure_vla":
        # 只取 VLA 最高置信度 waypoint，忽略障碍直接执行
        wp = proposals[0].waypoint
        path = [start, wp]
        ex = execute_path(planner, path, affect, latency)
        result.update({"success": ex["success"] and math.hypot(
            wp[0] - 0.86, wp[1] - 0.86) < 0.12,
            "collision": ex["collision"], "path_length": math.hypot(
                wp[0] - start[0], wp[1] - start[1]),
            "min_clearance": ex["min_clearance"],
            "deadline_violations": ex["deadline_violations"],
            "n_chunks": ex["n_chunks"]})
        return result

    if method == "planner_oracle":
        # 直接使用真实语义目标，不经过 VLA（理想化上界）
        obs = None
        for key, (tx, ty, _) in SEMANTIC_TARGETS.items():
            if key in instruction:
                obs = (tx, ty)
                break
        plan = planner.plan(start, obs, margin=margin)
        ex = execute_path(planner, plan.path, affect, latency) if plan.feasible else {
            "success": False, "collision": False, "min_clearance": 0.0,
            "deadline_violations": 1, "n_chunks": 0}
        result.update({"success": plan.feasible and ex["success"],
                       "collision": ex["collision"],
                       "path_length": plan.cost if plan.feasible else float("inf"),
                       "min_clearance": ex["min_clearance"],
                       "deadline_violations": ex["deadline_violations"],
                       "n_chunks": ex["n_chunks"]})
        return result

    repair = method != "vgpp_no_repair"
    rerank = method != "vgpp_no_rerank"
    dec = FeasibilityAwareDecoder(planner, repair=repair, rerank=rerank)
    sel = dec.decode(proposals, start, margin=margin)
    result["rejected"] = sel.rejected
    result["repaired"] = sel.repaired
    result["vla_queries"] = 1
    if sel.plan is None:
        result.update({"success": False, "collision": False,
                       "path_length": float("inf"), "min_clearance": 0.0,
                       "deadline_violations": 1, "n_chunks": 0})
        return result
    plan = sel.plan
    ex = execute_path(planner, plan.path, affect, latency)
    # 验证是否到达语义目标区域（而非仅到达幻觉 waypoint）
    wp = sel.proposal.waypoint
    target = None
    for key, (tx, ty, _) in SEMANTIC_TARGETS.items():
        if key in instruction:
            target = (tx, ty)
            break
    reached_semantic = target is not None and math.hypot(wp[0] - target[0],
                                                         wp[1] - target[1]) < 0.15
    result.update({
        "success": ex["success"] and reached_semantic,
        "collision": ex["collision"],
        "path_length": plan.cost,
        "min_clearance": ex["min_clearance"],
        "deadline_violations": ex["deadline_violations"],
        "n_chunks": ex["n_chunks"],
    })
    return result


def summarize(rows: List[Dict]) -> Dict:
    n = len(rows)
    succ = sum(r["success"] for r in rows) / n
    coll = sum(r["collision"] for r in rows) / n
    lens = [r["path_length"] for r in rows if r["success"] and math.isfinite(r["path_length"])]
    avg_len = float(np.mean(lens)) if lens else float("nan")
    avg_cl = float(np.mean([r["min_clearance"] for r in rows if r["success"]])) if any(r["success"] for r in rows) else float("nan")
    dl = sum(r["deadline_violations"] for r in rows) / n
    return {"success_rate": round(succ, 3), "collision_rate": round(coll, 3),
            "avg_success_path_len": round(avg_len, 3) if math.isfinite(avg_len) else None,
            "avg_success_min_clearance": round(avg_cl, 3) if math.isfinite(avg_cl) else None,
            "avg_deadline_violations": round(dl, 2)}


def demo():
    print("=" * 78)
    print("VGPP-EMBC: VLA 语义提议 + 路径规划几何验证 的耦合控制")
    print("=" * 78)
    rng = np.random.default_rng(0)
    obstacles = make_obstacles()
    planner = GridPlanner(obstacles, res=0.025)
    start = (0.12, 0.10)
    instruction = "把红色杯子搬到B点"
    vla = SimVLA(rng, noise=0.11, hallu_prob=0.35, obs_center=(0.4, 0.4))
    proposals = vla.propose(instruction, k=8)
    print("[1] VLA 候选 waypoint（按置信度，部分为空间幻觉）")
    for i, p in enumerate(proposals[:5]):
        feas = planner.clearance(*p.waypoint) >= 0.03
        print(f"  #{i} wp=({p.waypoint[0]:.2f},{p.waypoint[1]:.2f}) "
              f"conf={p.confidence:.2f} src={p.source:<12s} geom_feasible={feas}")

    dec = FeasibilityAwareDecoder(planner, repair=True, rerank=True)
    sel = dec.decode(proposals, start, margin=0.05)
    print("\n[2] 可行性反向修正后的选择")
    print(f"  selected wp={sel.proposal.waypoint} src={sel.proposal.source} "
          f"rejected={sel.rejected} repaired={sel.repaired} "
          f"path_cost={sel.plan.cost:.3f} min_clearance={sel.plan.min_clearance:.3f}")

    chunks = PathAutomaton(4).decompose(sel.plan.path)
    print("\n[3] 事件自动机分块")
    for c in chunks:
        print(f"  {c['name']} milestone={c['milestone']:<10s} "
              f"length={c['length']:.3f} n_pts={len(c['pts'])}")

    print("\n[4] 对比实验：30 seeds × 指令「把红色杯子搬到B点」")
    methods = ["pure_vla", "planner_oracle", "vgpp_no_rerank",
               "vgpp_no_repair", "vgpp_embc"]
    rows_by_method = {m: [] for m in methods}
    for m in methods:
        for seed in range(30):
            rows_by_method[m].append(run_episode(m, instruction,
                                                 Affect("calm", 0.8), seed))
    print(f"  {'method':<18s} {'succ':>6s} {'coll':>6s} {'len':>7s} "
          f"{'clear':>7s} {'deadline':>9s}")
    for m in methods:
        s = summarize(rows_by_method[m])
        print(f"  {m:<18s} {s['success_rate']:>6.3f} {s['collision_rate']:>6.3f} "
              f"{str(s['avg_success_path_len']):>7s} "
              f"{str(s['avg_success_min_clearance']):>7s} "
              f"{s['avg_deadline_violations']:>9.2f}")

    print("\n[5] 跨人像与延迟档位的 VGPP-EMBC 消融")
    affects = ["calm", "anxious", "excited", "fatigued"]
    latencies = {"LAN": 0.02, "WiFi": 0.12, "Congested": 0.80, "Skew": 0.82}
    for lbl, lat in latencies.items():
        rows = []
        for af in affects:
            for seed in range(20):
                rows.append(run_episode("vgpp_embc", instruction,
                                        Affect(af, 0.8), seed, latency=lat))
        s = summarize(rows)
        print(f"  {lbl:<10s} success={s['success_rate']:.3f} "
              f"collision={s['collision_rate']:.3f} "
              f"deadline_viol={s['avg_deadline_violations']:.2f}")

    print("\n[6] 不同指令的语义泛化（同一 VLA+规划器，不同目标）")
    for ins in ["把红色杯子搬到B点", "把蓝色瓶子放到架子", "把工具放到工作台"]:
        succ = []
        for seed in range(20):
            succ.append(run_episode("vgpp_embc", ins, Affect("calm", 0.8), seed)["success"])
        print(f"  {ins:<14s} success={np.mean(succ):.3f}")

    print("\n[7] 延迟-观测过期导致的重规划/安全守卫触发统计")
    # 模拟执行中观测年龄 > 阈值时触发 hold/replan 的次数
    for lbl, lat in latencies.items():
        stale = 0
        total = 0
        for seed in range(20):
            r = np.random.default_rng(seed)
            # 路径由规划器给出后，按块执行；每块反馈年龄随延迟增大
            for _ in PathAutomaton(4).decompose(sel.plan.path):
                total += 1
                age = float(np.clip(r.normal(lat, lat * 0.3), 0, None))
                if age > max(0.25, lat * 1.5):
                    stale += 1
        print(f"  {lbl:<10s} stale_guard_rate={stale / max(1, total):.3f}")
    print("=" * 78)


if __name__ == "__main__":
    demo()
