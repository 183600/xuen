"""LLM-EMBC-MGM mobile-manipulation / general-platform simulation.

Compares:
  - fixed_only: fixed-base platform (no mobile base, placement fixed at origin)
  - nav_then_manip: greedy navigate-then-manipulate (ignores stability/collision)
  - mgm: mobile-general-platform planner (stability/collision/reach aware placement)
  - mgm_no_stability: ablation removing the stability cone constraint

Platforms:
  P1 fixed dual-arm, P2 wheeled mobile dual-arm, P3 torso-mobile dual-arm.
"""
from __future__ import annotations
from dataclasses import dataclass, replace
from typing import List, Tuple, Optional
import json
import numpy as np


@dataclass
class Platform:
    name: str
    movable: bool
    reach: float
    shoulder_z: float
    support: Tuple[float, float]      # half extents of support polygon (x,y)
    com_shift: float                 # CoM shifts toward reach target by this fraction of d
    capacity: float
    base_radius: float
    max_speed: float


@dataclass
class Task:
    target: np.ndarray               # (x,y,z)
    mass: float
    obstacles: np.ndarray            # (K,3) obstacle centers (x,y,r)
    affect: str = "neutral"


PLATFORMS = {
    "P1_fixed": Platform("P1_fixed", False, 1.20, 0.42, (0.34, 0.32), 0.15, 4.0, 0.30, 0.0),
    "P2_wheeled": Platform("P2_wheeled", True, 0.90, 0.45, (0.26, 0.22), 0.38, 5.0, 0.34, 0.12),
    "P3_torso": Platform("P3_torso", True, 1.10, 0.58, (0.18, 0.16), 0.52, 8.0, 0.32, 0.09),
}

# affect -> required stability margin multiplier (anxious more conservative)
AFFECT_MARGIN = {"neutral": 1.0, "anxious": 1.4, "fatigued": 1.2, "calm": 1.0, "excited": 1.3}


def min_margin(task: Task) -> float:
    return 0.05 * AFFECT_MARGIN.get(task.affect, 1.0)


def eval_grid(p: Platform, task: Task, grid: np.ndarray, b_start: np.ndarray,
              use_stability: bool = True) -> Tuple[Optional[np.ndarray], dict]:
    """Vectorised evaluation of all base placements in grid (N,2)."""
    t = task.target
    dxy = t[:2][None, :] - grid                       # (N,2)
    d = np.linalg.norm(dxy, axis=1)                   # horizontal distance
    shoulder = np.column_stack([grid, np.full(len(grid), p.shoulder_z)])
    dist3 = np.linalg.norm(t[None, :] - shoulder, axis=1)
    reach_ok = (dist3 <= p.reach) & (dist3 >= 0.15)
    cap_ok = task.mass <= p.capacity

    if len(task.obstacles) > 0:
        occ = task.obstacles[:, :2][None, :, :]       # (1,K,2)
        obs_r = task.obstacles[:, 2][None, :]         # (1,K)
        dist_obs = np.linalg.norm(grid[:, None, :] - occ, axis=2)  # (N,K)
        base_free = np.all(dist_obs > (p.base_radius + obs_r), axis=1)
        # arm sweep segment base->target vs obstacles
        arm_free = np.ones(len(grid), dtype=bool)
        for k in range(len(task.obstacles)):
            o = task.obstacles[k, :2]
            orad = task.obstacles[k, 2]
            ab = t[:2][None, :] - grid
            ap = o[None, :] - grid
            ab2 = np.sum(ab * ab, axis=1) + 1e-9
            tt = np.clip(np.sum(ap * ab, axis=1) / ab2, 0.0, 1.0)
            proj = grid + tt[:, None] * ab
            arm_free &= np.linalg.norm(o[None, :] - proj, axis=1) > (orad + 0.06)
        free_ok = base_free & arm_free
    else:
        free_ok = np.ones(len(grid), dtype=bool)

    # CoM shifts toward the reach target
    unit = dxy / (d[:, None] + 1e-9)
    com_shift = p.com_shift * d[:, None] * unit
    margin = np.minimum(p.support[0] - np.abs(com_shift[:, 0]),
                        p.support[1] - np.abs(com_shift[:, 1]))
    margin = np.minimum(margin, p.support[0] * 0.5)
    req = min_margin(task)
    stab_ok = (margin >= req) if use_stability else np.ones(len(grid), dtype=bool)

    feasible = reach_ok & cap_ok & free_ok & stab_ok
    if not np.any(feasible):
        return None, {"reason": "no_feasible", "reach_ok": bool(reach_ok.any()),
                      "free_ok": bool(free_ok.any()), "stab_ok": bool(stab_ok.any()),
                      "cap_ok": cap_ok}
    travel = np.linalg.norm(grid - b_start[None, :], axis=1)
    cost = (1.0 * travel + 0.8 * (dist3 / p.reach)
            + 0.6 * np.maximum(0.0, req - margin) / max(req, 1e-6)
            + 0.4 * (1.0 - margin / max(np.max(p.support), 1e-6)))
    cost = np.where(feasible, cost, np.inf)
    idx = int(np.argmin(cost))
    return grid[idx], {"margin": float(margin[idx]), "travel": float(travel[idx]),
                       "reach_ok": bool(reach_ok[idx]), "free_ok": bool(free_ok[idx]),
                       "stab_ok": bool(stab_ok[idx]), "cap_ok": bool(cap_ok),
                       "reason": "ok", "cost": float(cost[idx])}


def make_grid(lim: float, step: float) -> np.ndarray:
    xs = np.arange(-lim, lim + 1e-9, step)
    gx, gy = np.meshgrid(xs, xs, indexing="ij")
    return np.column_stack([gx.ravel(), gy.ravel()])


def nav_then_manip(p: Platform, task: Task, b_start: np.ndarray) -> Tuple[Optional[np.ndarray], dict]:
    """Greedy: move straight toward target until just inside reach; ignore stability."""
    t = task.target
    direction = t[:2] - b_start
    dist = np.linalg.norm(direction)
    unit = direction / (dist + 1e-9)
    # base placement that puts shoulder at distance reach*0.9 from target
    stand_off = np.sqrt(max(p.reach ** 2 - (t[2] - p.shoulder_z) ** 2, 0.0)) * 0.9
    if not p.movable:
        b = b_start.copy()
    else:
        if dist <= stand_off:
            b = b_start.copy()
        else:
            b = t[:2] - unit * stand_off
    shoulder = np.array([b[0], b[1], p.shoulder_z])
    dist3 = float(np.linalg.norm(t - shoulder))
    d = float(np.linalg.norm(t[:2] - b))
    reach_ok = (dist3 <= p.reach) and (dist3 >= 0.15) and (task.mass <= p.capacity)
    # collision + stability are NOT checked by this baseline
    unit_bt = (t[:2] - b) / (d + 1e-9)
    shift = p.com_shift * d * unit_bt
    margin = float(min(p.support[0] - abs(shift[0]), p.support[1] - abs(shift[1])))
    coll = False
    if len(task.obstacles) > 0:
        for o in task.obstacles:
            if np.linalg.norm(b - o[:2]) <= p.base_radius + o[2]:
                coll = True
            ab = t[:2] - b
            ap = o[:2] - b
            tt = float(np.clip(np.dot(ap, ab) / (np.dot(ab, ab) + 1e-9), 0, 1))
            if np.linalg.norm(o[:2] - (b + tt * ab)) <= o[2] + 0.06:
                coll = True
    stab_ok = margin >= min_margin(task)
    success = bool(reach_ok and not coll and stab_ok)
    return b, {"success": success, "reach_ok": bool(reach_ok),
               "collision": bool(coll), "stab_ok": bool(stab_ok),
               "margin": margin, "travel": float(np.linalg.norm(b - b_start))}


def run(n_tasks: int = 80, seed: int = 0) -> dict:
    rng = np.random.default_rng(seed)
    grid = make_grid(2.5, 0.12)
    methods = ["fixed_only", "nav_then_manip", "mgm", "mgm_no_stability"]
    platforms = list(PLATFORMS.values())
    results = {}
    details = {}

    tasks: List[Task] = []
    for i in range(n_tasks):
        # targets cover near and far workspace
        r = rng.uniform(0.4, 2.6)
        ang = rng.uniform(0, 2 * np.pi)
        target = np.array([r * np.cos(ang), r * np.sin(ang), rng.uniform(0.15, 1.25)])
        mass = float(rng.uniform(0.5, 6.0))
        # 1-2 obstacles between origin and target, offset laterally
        k = rng.integers(0, 3)
        obs = []
        for _ in range(k):
            f = rng.uniform(0.25, 0.85)
            lateral = rng.normal(0, 0.35)
            pxy = target[:2] * f
            perp = np.array([-target[1], target[0]]) / (np.linalg.norm(target[:2]) + 1e-9)
            pxy = pxy + perp * lateral
            obs.append([pxy[0], pxy[1], rng.uniform(0.10, 0.25)])
        obs_arr = np.array(obs) if obs else np.zeros((0, 3))
        affect = rng.choice(["neutral", "anxious", "fatigued", "excited"])
        tasks.append(Task(target=target, mass=mass, obstacles=obs_arr, affect=affect))

    for p in platforms:
        for m in methods:
            succ, travels, margins, stab_viol, colls, reach_fail = [], [], [], 0, 0, 0
            for task in tasks:
                b_start = np.zeros(2)
                placement_grid = grid if p.movable else np.zeros((1, 2))
                if m == "fixed_only":
                    b, info = eval_grid(p, task, np.zeros((1, 2)), b_start, use_stability=True)
                    ok = b is not None
                    if ok:
                        succ.append(1); travels.append(0.0); margins.append(info["margin"])
                    else:
                        succ.append(0)
                        if not info.get("reach_ok", False):
                            reach_fail += 1
                elif m == "nav_then_manip":
                    b, info = nav_then_manip(p, task, b_start)
                    succ.append(1 if info["success"] else 0)
                    if info["success"]:
                        travels.append(info["travel"]); margins.append(info["margin"])
                    else:
                        if info["collision"]:
                            colls += 1
                        if not info["stab_ok"]:
                            stab_viol += 1
                        if not info["reach_ok"]:
                            reach_fail += 1
                elif m == "mgm":
                    b, info = eval_grid(p, task, placement_grid, b_start,
                                        use_stability=True)
                    ok = b is not None
                    succ.append(1 if ok else 0)
                    if ok:
                        travels.append(info["travel"]); margins.append(info["margin"])
                    else:
                        if not info.get("reach_ok", False):
                            reach_fail += 1
                else:  # mgm_no_stability
                    b, info = eval_grid(p, task, placement_grid, b_start,
                                        use_stability=False)
                    ok = b is not None
                    if ok and info["margin"] >= min_margin(task):
                        succ.append(1); travels.append(info["travel"]); margins.append(info["margin"])
                    elif ok:
                        # selected placement violates stability cone -> failure
                        succ.append(0); stab_viol += 1
                    else:
                        succ.append(0)
                        if not info.get("reach_ok", False):
                            reach_fail += 1

            n = len(tasks)
            key = f"{p.name}|{m}"
            results[key] = {
                "success_rate": float(np.mean(succ)) if succ else 0.0,
                "avg_travel": float(np.mean(travels)) if travels else 0.0,
                "avg_margin": float(np.mean(margins)) if margins else 0.0,
                "stability_violations": int(stab_viol),
                "collisions": int(colls),
                "reach_failures": int(reach_fail),
                "n_tasks": n,
            }
    return {"results": results, "seed": seed, "n_tasks": n_tasks}


if __name__ == "__main__":
    out = run()
    print(f"seed={out['seed']} n_tasks={out['n_tasks']}")
    hdr = f"{'platform|method':34s} {'succ':>6s} {'travel':>7s} {'margin':>7s} {'stabV':>5s} {'coll':>5s} {'reachF':>6s}"
    print(hdr)
    print("-" * len(hdr))
    for k, v in out["results"].items():
        print(f"{k:34s} {v['success_rate']:6.3f} {v['avg_travel']:7.3f} "
              f"{v['avg_margin']:7.3f} {v['stability_violations']:5d} "
              f"{v['collisions']:5d} {v['reach_failures']:6d}")
    with open("/home/runner/work/xuen/xuen/workspace/exp/mgm_results.json", "w") as f:
        json.dump(out, f, indent=2)
