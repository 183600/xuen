#!/usr/bin/env python3
"""VLA-MP-EMBC 最小可运行骨架。

核心：语义提案（VLA）与运动规划（MP）的双向耦合
  - VLA 产出带约束标签的软 waypoint 先验 + 多样本（引导流匹配代理）
  - 摊销可行性评论家筛选 + 自由度投影（可行性引导）
  - 运动规划器产出带证书（间隙/动力学/同伦类）的轨迹
  - 证书回传触发修复/重规划，安全管 + anytime 预算约束
本文件为可复现合成替代：二维栅格世界 + 合成 VLA + 对话式 A* 规划器。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import heapq
import math
import numpy as np

# ==================== 世界与几何 ====================


@dataclass
class World:
    width: float = 10.0
    height: float = 10.0
    # 矩形障碍 (x0, y0, x1, y1)
    rects: List[Tuple[float, float, float, float]] = field(default_factory=list)
    # 圆障碍 (cx, cy, r)
    circles: List[Tuple[float, float, float]] = field(default_factory=list)

    def clearance(self, p: np.ndarray) -> float:
        x, y = float(p[0]), float(p[1])
        d = min(x, self.width - x, y, self.height - y)
        for x0, y0, x1, y1 in self.rects:
            dx = max(x0 - x, 0.0, x - x1)
            dy = max(y0 - y, 0.0, y - y1)
            d = min(d, math.hypot(dx, dy))
        for cx, cy, r in self.circles:
            d = min(d, math.hypot(x - cx, y - cy) - r)
        return float(d)

    def seg_min_clearance(self, a: np.ndarray, b: np.ndarray,
                          step: float = 0.04) -> float:
        n = max(2, int(np.linalg.norm(b - a) / step) + 1)
        ts = np.linspace(0.0, 1.0, n)
        return float(min(self.clearance(a + t * (b - a)) for t in ts))

    def clear_gradient(self, p: np.ndarray, eps: float = 0.02) -> np.ndarray:
        g = np.zeros(2)
        for i in range(2):
            e = np.zeros(2)
            e[i] = eps
            g[i] = (self.clearance(p + e) - self.clearance(p - e)) / (2 * eps)
        n = np.linalg.norm(g)
        return g / n if n > 1e-9 else g


def build_world() -> World:
    # 墙 x∈[4.75,5.25], y∈[3,9]：底部宽通道(y<3)，顶部窄通道(y>9, 宽1.0)
    # 额外圆柱增加杂乱度
    return World(
        rects=[(4.75, 3.0, 5.25, 9.0)],
        circles=[(7.6, 7.2, 0.55)],
    )


# ==================== VLA 语义提案 ====================


@dataclass
class Proposal:
    instruction: str
    waypoint: np.ndarray            # 语义 waypoint（软先验）
    side: str                       # "top" / "bottom" 约束标签（来自语言理解）
    logprob: float = 0.0            # 语义置信度
    constraint: str = "keep_side"   # 约束流形标签
    project_iters: int = 0


class VLAStub:
    """合成 VLA：语言 + 人像 -> 语义 waypoint + 约束标签 + 多样本提案。"""

    GAP_CENTER = {"top": np.array([5.0, 9.5]), "bottom": np.array([5.0, 1.5])}

    def parse_side(self, instruction: str) -> str:
        if any(k in instruction for k in ("上", "顶部", "货架", "top", "shelf")):
            return "top"
        if any(k in instruction for k in ("下", "底", "地", "bottom")):
            return "bottom"
        return "top"

    def propose(self, instruction: str, rng: np.random.Generator,
                noise: float = 0.6) -> Proposal:
        side = self.parse_side(instruction)
        w = self.GAP_CENTER[side] + rng.normal(0.0, noise, size=2)
        return Proposal(instruction=instruction, waypoint=w, side=side,
                        logprob=-0.5 * float(np.sum((w - self.GAP_CENTER[side]) ** 2)))

    def sample_many(self, instruction: str, rng: np.random.Generator,
                    k: int = 4, noise: float = 0.6) -> List[Proposal]:
        """模拟流匹配多样本（去噪轨道的多个候选）。"""
        return [self.propose(instruction, rng, noise) for _ in range(k)]


# ==================== 摊销可行性评论家 + 可行性引导 ====================


class FeasibilityCritic:
    """廉价代理：用间隙与到语义通道距离近似规划可行性。"""

    def __init__(self, world: World, r_safe: float = 0.25):
        self.world = world
        self.r_safe = r_safe

    def score(self, prop: Proposal) -> float:
        c = self.world.clearance(prop.waypoint)
        gap = VLAStub.GAP_CENTER[prop.side]
        return min(c, self.r_safe) - 0.15 * float(np.linalg.norm(prop.waypoint - gap))

    def select(self, props: List[Proposal]) -> Proposal:
        return max(props, key=self.score)

    def guide(self, prop: Proposal, max_iters: int = 40,
              lr: float = 0.35) -> Proposal:
        """引导式投影：把 waypoint 推向可行流形（模拟 classifier guidance）。"""
        w = prop.waypoint.copy()
        gap = VLAStub.GAP_CENTER[prop.side]
        it = 0
        for it in range(1, max_iters + 1):
            if self.world.clearance(w) >= self.r_safe:
                break
            g = self.world.clear_gradient(w)
            # 可行性梯度为主，语义通道先验为辅
            w = w + lr * g + 0.15 * lr * (gap - w)
            w = np.clip(w, 0.2, 9.8)
        prop.waypoint = w
        prop.project_iters = it
        return prop


# ==================== 运动规划器（对话式 A*，带证书） ====================


@dataclass
class Certificate:
    feasible: bool
    min_clearance: float
    homotopy: Optional[str]
    expansions: int
    budget_met: bool
    reason: str = ""


class GridPlanner:
    def __init__(self, world: World, res: float = 0.25, r_safe: float = 0.25):
        self.world = world
        self.res = res
        self.r_safe = r_safe
        self.nx = int(round(world.width / res)) + 1
        self.ny = int(round(world.height / res)) + 1
        self._clear = np.full((self.nx, self.ny), -1.0)
        for i in range(self.nx):
            for j in range(self.ny):
                self._clear[i, j] = world.clearance(
                    np.array([i * res, j * res]))

    def _idx(self, p: np.ndarray) -> Tuple[int, int]:
        return (int(round(p[0] / self.res)), int(round(p[1] / self.res)))

    def _pt(self, idx: Tuple[int, int]) -> np.ndarray:
        return np.array([idx[0] * self.res, idx[1] * self.res])

    def _free(self, idx: Tuple[int, int]) -> bool:
        i, j = idx
        if not (0 <= i < self.nx and 0 <= j < self.ny):
            return False
        return self._clear[i, j] >= self.r_safe - 1e-9

    @staticmethod
    def _side_ok(idx: Tuple[int, int], side: Optional[str],
                 res: float) -> bool:
        if side is None:
            return True
        x = idx[0] * res
        if not (4.5 <= x <= 5.5):
            return True
        y = idx[1] * res
        return y >= 9.0 if side == "top" else y <= 3.0

    def plan(self, start: np.ndarray, goal: np.ndarray,
             side: Optional[str] = None, budget: int = 700,
             prior: Optional[np.ndarray] = None,
             w_prior: float = 0.35, w_h: float = 1.7) -> Tuple[Optional[List[np.ndarray]], Certificate]:
        s = self._idx(start)
        g = self._idx(goal)
        if not self._free(s) or not self._free(g):
            return None, Certificate(False, -1.0, None, 0, True,
                                     "start/goal infeasible")
        if not self._side_ok(g, side, self.res):
            return None, Certificate(False, -1.0, None, 0, True,
                                     "goal violates side constraint")

        def h(idx: Tuple[int, int]) -> float:
            p = self._pt(idx)
            hh = float(np.linalg.norm(p - goal))
            if prior is not None:
                hh += w_prior * float(np.linalg.norm(p - prior))
            return hh

        openq = [(w_h * h(s), 0.0, s)]
        gscore = {s: 0.0}
        parent: Dict[Tuple[int, int], Tuple[int, int]] = {}
        expansions = 0
        found = False
        nbrs = [(-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0),
                (-1, -1, math.sqrt(2)), (-1, 1, math.sqrt(2)),
                (1, -1, math.sqrt(2)), (1, 1, math.sqrt(2))]
        while openq and expansions < budget:
            _, gc, cur = heapq.heappop(openq)
            if gc > gscore.get(cur, 1e18) + 1e-9:
                continue
            expansions += 1
            if cur == g:
                found = True
                break
            for di, dj, step in nbrs:
                nb = (cur[0] + di, cur[1] + dj)
                if not self._free(nb) or not self._side_ok(nb, side, self.res):
                    continue
                if self.world.seg_min_clearance(
                        self._pt(cur), self._pt(nb), step=0.05) < self.r_safe - 1e-6:
                    continue
                ng = gc + step * self.res
                if ng < gscore.get(nb, 1e18) - 1e-9:
                    gscore[nb] = ng
                    parent[nb] = cur
                    heapq.heappush(openq, (ng + w_h * h(nb), ng, nb))

        if not found:
            reason = "budget exhausted" if expansions >= budget else "no path"
            return None, Certificate(False, -1.0, None, expansions,
                                     expansions < budget, reason)
        path_idx = [g]
        while path_idx[-1] != s:
            path_idx.append(parent[path_idx[-1]])
        path_idx.reverse()
        path = [self._pt(i) for i in path_idx]
        min_c = min(self.world.seg_min_clearance(path[k], path[k + 1])
                    for k in range(len(path) - 1))
        homo = self._homotopy_class(path)
        return path, Certificate(min_c >= self.r_safe - 1e-6, min_c, homo,
                                 expansions, True, "ok")

    @staticmethod
    def _homotopy_class(path: List[np.ndarray]) -> Optional[str]:
        for p in path:
            if 4.75 <= p[0] <= 5.25:
                return "top" if p[1] > 6.0 else "bottom"
        return None


# ==================== 基线与耦合控制器 ====================


def path_metrics(world: World, path: List[np.ndarray],
                 goal: np.ndarray, side: str,
                 tol: float = 0.4) -> Dict[str, float]:
    if path is None or len(path) < 2:
        return {"reached": 0.0, "min_clearance": float("nan"),
                "collision": 0.0, "semantic": 0.0, "success": 0.0}
    min_c = min(world.seg_min_clearance(path[k], path[k + 1])
                for k in range(len(path) - 1))
    reached = float(np.linalg.norm(path[-1] - goal) <= tol)
    homo = GridPlanner._homotopy_class(path)
    semantic = float(homo == side)
    collision = float(min_c < 0.0)
    success = float(reached > 0.5 and collision == 0.0 and semantic > 0.5)
    return {"reached": reached, "min_clearance": min_c,
            "collision": collision, "semantic": semantic, "success": success}


def baseline_pure_vla(world: World, prop: Proposal, start: np.ndarray,
                      goal: np.ndarray) -> List[np.ndarray]:
    return [start, prop.waypoint, goal]


def baseline_planner_only(planner: GridPlanner, start: np.ndarray,
                          goal: np.ndarray, budget: int):
    path, cert = planner.plan(start, goal, side=None, budget=budget)
    return path, {"path": path, "cert": cert, "semantic_side": "bottom"}


def baseline_naive_cascade(planner: GridPlanner, prop: Proposal,
                           start: np.ndarray, goal: np.ndarray,
                           budget: int):
    # 硬把 VLA waypoint 当必经点：先去 waypoint 再去 goal（不投影、不修复）
    p1, c1 = planner.plan(start, prop.waypoint, side=None, budget=budget // 2)
    if p1 is None:
        return None, {"expansions": c1.expansions, "budget_met": c1.budget_met,
                      "certified": 0.0, "repairs": 0}
    p2, c2 = planner.plan(prop.waypoint, goal, side=None,
                          budget=max(1, budget - c1.expansions))
    if p2 is None:
        return None, {"expansions": c1.expansions + c2.expansions,
                      "budget_met": c2.budget_met, "certified": 0.0, "repairs": 0}
    return p1 + p2[1:], {"expansions": c1.expansions + c2.expansions,
                         "budget_met": c1.budget_met and c2.budget_met,
                         "certified": 1.0, "repairs": 0}


class VLAMPController:
    """VLA-MP-EMBC：多样本引导 + 评论家筛选 + 证书规划 + 修复回路。"""

    def __init__(self, world: World, r_safe: float = 0.25):
        self.world = world
        self.r_safe = r_safe
        self.critic = FeasibilityCritic(world, r_safe)
        self.planner = GridPlanner(world, r_safe=r_safe)

    def run(self, instruction: str, start: np.ndarray, goal: np.ndarray,
            rng: np.random.Generator, noise: float, budget: int,
            k: int = 4) -> Tuple[Optional[List[np.ndarray]], Dict]:
        vla = VLAStub()
        props = vla.sample_many(instruction, rng, k=k, noise=noise)
        best = self.critic.select(props)              # 摊销评论家筛选
        self.critic.guide(best)                       # 可行性引导投影
        repairs = 0
        path, cert = self.planner.plan(
            start, goal, side=best.side, budget=budget, prior=best.waypoint)
        if cert.budget_met and path is None:
            # 修复回路：以语义通道中心为目标重试，缩小先验权重
            repairs += 1
            center = VLAStub.GAP_CENTER[best.side]
            path, cert = self.planner.plan(
                start, goal, side=best.side, budget=budget, prior=center,
                w_prior=0.1)
        return path, {
            "cert": cert,
            "project_iters": best.project_iters,
            "repairs": repairs,
            "certified": float(path is not None and cert.feasible),
            "budget_met": cert.budget_met,
            "expansions": cert.expansions,
            "semantic_side": best.side,
        }


# ==================== 合成评测 ====================


def evaluate(n_episodes: int = 120, seed: int = 0) -> None:
    world = build_world()
    planner = GridPlanner(world, r_safe=0.25)
    start = np.array([1.0, 5.0])
    goal = np.array([9.0, 5.0])
    instructions = ["从顶部货架取易碎杯", "走底部通道搬运"]
    methods = ["B1_pure_vla", "B2_planner_only", "B3_naive_cascade", "B5_ours"]
    agg = {m: {k: [] for k in
               ["success", "collision", "semantic", "reached",
                "certified", "expansions", "budget_met", "project_iters"]}
           for m in methods}

    rng = np.random.default_rng(seed)
    noff = 2
    for ep in range(n_episodes):
        instr = instructions[ep % len(instructions)]
        side = VLAStub().parse_side(instr)
        # 两档噪声 × 两档延迟预算
        noise = 0.6 if ep % 2 == 0 else 0.9
        latency = 0.15 if (ep // noff) % 2 == 0 else 0.75
        budget = int(700 * (1.0 - 0.45 * latency))
        ep_rng = np.random.default_rng(seed * 100003 + ep)

        # B1 pure VLA
        prop = VLAStub().propose(instr, ep_rng, noise=noise)
        p = baseline_pure_vla(world, prop, start, goal)
        m = path_metrics(world, p, goal, side)
        for kk in ("success", "collision", "semantic", "reached"):
            agg["B1_pure_vla"][kk].append(m[kk])
        agg["B1_pure_vla"]["certified"].append(0.0)
        agg["B1_pure_vla"]["expansions"].append(0.0)
        agg["B1_pure_vla"]["budget_met"].append(1.0)
        agg["B1_pure_vla"]["project_iters"].append(0.0)

        # B2 planner only
        p, info = baseline_planner_only(planner, start, goal, budget)
        m = path_metrics(world, p, goal, side)
        for kk in ("success", "collision", "semantic", "reached"):
            agg["B2_planner_only"][kk].append(m[kk])
        agg["B2_planner_only"]["certified"].append(1.0 if p is not None else 0.0)
        agg["B2_planner_only"]["expansions"].append(info["cert"].expansions)
        agg["B2_planner_only"]["budget_met"].append(
            float(info["cert"].budget_met))
        agg["B2_planner_only"]["project_iters"].append(0.0)

        # B3 naive cascade
        prop3 = VLAStub().propose(instr, ep_rng, noise=noise)
        p, info = baseline_naive_cascade(planner, prop3, start, goal, budget)
        m = path_metrics(world, p, goal, side)
        for kk in ("success", "collision", "semantic", "reached"):
            agg["B3_naive_cascade"][kk].append(m[kk])
        agg["B3_naive_cascade"]["certified"].append(info["certified"])
        agg["B3_naive_cascade"]["expansions"].append(info["expansions"])
        agg["B3_naive_cascade"]["budget_met"].append(float(info["budget_met"]))
        agg["B3_naive_cascade"]["project_iters"].append(0.0)

        # B5 ours
        ctrl = VLAMPController(world)
        p, info = ctrl.run(instr, start, goal,
                           np.random.default_rng(seed * 7 + ep),
                           noise=noise, budget=budget)
        m = path_metrics(world, p, goal, info["semantic_side"])
        for kk in ("success", "collision", "semantic", "reached"):
            agg["B5_ours"][kk].append(m[kk])
        agg["B5_ours"]["certified"].append(info["certified"])
        agg["B5_ours"]["expansions"].append(info["expansions"])
        agg["B5_ours"]["budget_met"].append(float(info["budget_met"]))
        agg["B5_ours"]["project_iters"].append(info["project_iters"])

    print(f"{'method':<20s} {'succ':>6s} {'coll':>6s} {'sem':>6s} "
          f"{'cert':>6s} {'exp':>7s} {'budget':>7s} {'proj':>6s}")
    for mname in methods:
        a = agg[mname]
        n = len(a["success"])
        print(f"{mname:<20s} "
              f"{100*np.mean(a['success']):5.1f}% "
              f"{100*np.mean(a['collision']):5.1f}% "
              f"{100*np.mean(a['semantic']):5.1f}% "
              f"{100*np.mean(a['certified']):5.1f}% "
              f"{np.mean(a['expansions']):7.1f} "
              f"{100*np.mean(a['budget_met']):6.1f}% "
              f"{np.mean(a['project_iters']):6.1f}")
    print(f"episodes={n_episodes}, r_safe=0.25, top gap width=1.0, "
          f"noise in {{0.6,0.9}}, latency in {{0.15,0.75}}")



def guidance_stats(n: int = 120, seed: int = 0) -> None:
    """统计评论家筛选与引导投影的效果（单样本 vs 4 样本筛选 vs 引导后）。"""
    world = build_world()
    critic = FeasibilityCritic(world, r_safe=0.25)
    vla = VLAStub()
    rng = np.random.default_rng(seed)
    raw_ok, sel_ok, guided_ok = [], [], []
    iters, disp = [], []
    for ep in range(n):
        instr = ["从顶部货架取易碎杯", "走底部通道搬运"][ep % 2]
        noise = 0.6 if ep % 2 == 0 else 0.9
        p1 = vla.propose(instr, rng, noise=noise)
        raw_ok.append(world.clearance(p1.waypoint) >= 0.25)
        props = vla.sample_many(instr, rng, k=4, noise=noise)
        best = critic.select(props)
        sel_ok.append(world.clearance(best.waypoint) >= 0.25)
        w0 = best.waypoint.copy()
        critic.guide(best)
        guided_ok.append(world.clearance(best.waypoint) >= 0.25)
        iters.append(best.project_iters)
        disp.append(float(np.linalg.norm(best.waypoint - w0)))
    print(f"  raw feasibility        = {100*np.mean(raw_ok):5.1f}%")
    print(f"  after critic select(4) = {100*np.mean(sel_ok):5.1f}%")
    print(f"  after guided projection= {100*np.mean(guided_ok):5.1f}%")
    print(f"  mean proj iters={np.mean(iters):.2f}, mean displacement={np.mean(disp):.2f}")

def demo_certificate() -> None:
    """展示证书与同伦类：语义约束 top -> 规划器只能走顶部窄通道。"""
    world = build_world()
    planner = GridPlanner(world, r_safe=0.25)
    start, goal = np.array([1.0, 5.0]), np.array([9.0, 5.0])
    for side in (None, "top", "bottom"):
        path, cert = planner.plan(start, goal, side=side, budget=700)
        L = (sum(np.linalg.norm(path[k + 1] - path[k])
                 for k in range(len(path) - 1)) if path else float("nan"))
        print(f"  side={str(side):<6s} feasible={cert.feasible} "
              f"homotopy={str(cert.homotopy):<6s} min_clr={cert.min_clearance:.3f} "
              f"len={L:.2f} expansions={cert.expansions}")


if __name__ == "__main__":
    print("=" * 78)
    print("[Demo 1] 规划证书与同伦类（无语义约束 vs 顶部约束 vs 底部约束）")
    demo_certificate()
    print("=" * 78)
    print("[Demo 3] 评论家筛选 + 可行性引导投影统计")
    guidance_stats()
    print("=" * 78)
    print("[Demo 2] 四方法合成评测（语义+物理+证书+预算）")
    evaluate()
    print("=" * 78)
