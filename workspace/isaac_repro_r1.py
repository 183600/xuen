#!/usr/bin/env python3
"""IsaacRepro-R1: Isaac Sim contract + reproducible baseline reproduction
for the Round-7 Geo-Flex-GNN claims.

The script has two parts:
1. Static/behavioral audit of geo_flex_gnn_v7.py (does its implementation
   actually exercise geometry, collisions, similarity and GNN features?).
2. A frozen benchmark contract with matched-seed paired rollouts, a contact
   backend (high-fidelity proxy for the Isaac Sim task contract), an analytic
   proxy backend, baseline ladder B0/B1/B2, corrected Geo-Flex-R and ablations.
"""

import hashlib
import heapq
import itertools
import json
import math
import os
import sys
from collections import Counter

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

RES = 0.1
W = H = 10.0
NX = int(round(W / RES))
NY = int(round(H / RES))
DT = 0.1
MAX_TIME = 30.0
N_SEEDS = 30
N_BOOT = 2000
RHO_ERROR = 0.85
CALIBRATION_EPS = 0.08

TASKS = [
    dict(
        name="open",
        start=(1.0, 1.0),
        goal=(9.0, 9.0),
        obstacles=[(2.5, 2.0, 4.0, 3.5), (5.0, 5.5, 7.0, 7.0)],
    ),
    dict(
        name="single_gap",
        start=(1.0, 5.0),
        goal=(9.0, 5.0),
        obstacles=[(4.8, 0.0, 5.2, 2.0), (4.8, 3.0, 5.2, 10.0)],
    ),
    dict(
        name="slalom",
        start=(1.0, 1.0),
        goal=(9.0, 8.0),
        obstacles=[(3.5, 0.0, 3.9, 7.0), (6.1, 3.0, 6.5, 10.0)],
    ),
    dict(
        name="double_gap",
        start=(1.0, 1.0),
        goal=(9.0, 9.0),
        obstacles=[
            (4.8, 0.0, 5.2, 2.0),
            (4.8, 2.6, 5.2, 6.0),
            (4.8, 8.0, 5.2, 10.0),
        ],
    ),
    dict(
        name="clutter",
        start=(0.8, 5.0),
        goal=(9.2, 5.0),
        obstacles=[
            (2.0, 1.0, 3.2, 4.2),
            (2.0, 5.8, 3.2, 9.0),
            (4.4, 2.5, 5.2, 7.5),
            (6.4, 0.8, 7.6, 4.0),
            (6.4, 6.0, 7.6, 9.2),
        ],
    ),
]


def make_robots():
    robots = []
    for i in range(10):
        robots.append(
            dict(
                id=i,
                r=0.08 + 0.12 * i / 9.0,
                speed=1.20 + 0.60 * ((i * 7) % 10) / 9.0,
                friction=0.45 + 0.40 * ((i * 3) % 10) / 9.0,
                lag=0.05 + 0.15 * ((i * 5) % 10) / 9.0,
                mass=0.80 + 1.20 * ((i * 9) % 10) / 9.0,
            )
        )
    return robots


ROBOTS = make_robots()


def task_distance_field(task):
    xs = (np.arange(NX) + 0.5) * RES
    ys = (np.arange(NY) + 0.5) * RES
    X, Y = np.meshgrid(xs, ys)
    D = np.minimum.reduce([X, W - X, Y, H - Y])
    for x0, y0, x1, y1 in task["obstacles"]:
        dx = np.maximum.reduce([x0 - X, np.zeros_like(X), X - x1])
        dy = np.maximum.reduce([y0 - Y, np.zeros_like(X), Y - y1])
        D = np.minimum(D, np.hypot(dx, dy))
    return D


def point_clearance(x, y, task):
    d = min(x, W - x, y, H - y)
    for x0, y0, x1, y1 in task["obstacles"]:
        dx = max(x0 - x, 0.0, x - x1)
        dy = max(y0 - y, 0.0, y - y1)
        d = min(d, math.hypot(dx, dy))
    return d


DIST_FIELDS = [task_distance_field(t) for t in TASKS]


def astar(task_idx, start, goal, margin):
    D = DIST_FIELDS[task_idx]
    ox, oy = start
    gx, gy = goal
    sx = int(np.clip(ox / RES, 0, NX - 1))
    sy = int(np.clip(oy / RES, 0, NY - 1))
    tx = int(np.clip(gx / RES, 0, NX - 1))
    ty = int(np.clip(gy / RES, 0, NY - 1))
    passable = D > margin
    if not passable[sy, sx] or not passable[ty, tx]:
        return None
    moves = [
        (-1, 0, 1.0),
        (1, 0, 1.0),
        (0, -1, 1.0),
        (0, 1, 1.0),
        (-1, -1, math.sqrt(2.0)),
        (-1, 1, math.sqrt(2.0)),
        (1, -1, math.sqrt(2.0)),
        (1, 1, math.sqrt(2.0)),
    ]
    open_heap = [(0.0, 0.0, sx, sy)]
    gscore = {(sx, sy): 0.0}
    came = {}
    closed = set()
    while open_heap:
        f, g, x, y = heapq.heappop(open_heap)
        if (x, y) in closed:
            continue
        if (x, y) == (tx, ty):
            cells = [(x, y)]
            while (x, y) in came:
                x, y = came[(x, y)]
                cells.append((x, y))
            cells.reverse()
            pts = [(float(start[0]), float(start[1]))]
            for cx, cy in cells:
                p = ((cx + 0.5) * RES, (cy + 0.5) * RES)
                if np.hypot(p[0] - pts[-1][0], p[1] - pts[-1][1]) > 1e-9:
                    pts.append(p)
            if np.hypot(goal[0] - pts[-1][0], goal[1] - pts[-1][1]) > 1e-9:
                pts.append((float(goal[0]), float(goal[1])))
            return pts
        closed.add((x, y))
        for dx, dy, cost in moves:
            nx, ny = x + dx, y + dy
            if not (0 <= nx < NX and 0 <= ny < NY):
                continue
            if not passable[ny, nx]:
                continue
            if dx != 0 and dy != 0 and not (passable[y, nx] and passable[ny, x]):
                continue
            ng = g + cost
            if ng < gscore.get((nx, ny), float("inf")):
                gscore[(nx, ny)] = ng
                came[(nx, ny)] = (x, y)
                h = math.hypot(nx - tx, ny - ty)
                heapq.heappush(open_heap, (ng + h, ng, nx, ny))
    return None


_PLAN_CACHE = {}


def get_plan(task_idx, robot_idx, sigma, extra):
    robot = ROBOTS[robot_idx]
    key = (task_idx, robot_idx, round(sigma, 4), round(extra, 4))
    if key in _PLAN_CACHE:
        return _PLAN_CACHE[key]
    r_eff = robot["r"] * (1.0 - 0.25 * sigma)
    margin = r_eff + extra
    path = astar(task_idx, TASKS[task_idx]["start"], TASKS[task_idx]["goal"], margin)
    length = 0.0
    if path is not None:
        for a, b in zip(path[:-1], path[1:]):
            length += math.hypot(b[0] - a[0], b[1] - a[1])
    info = dict(path=path, length=length, sigma=sigma, extra=extra, margin=margin)
    _PLAN_CACHE[key] = info
    return info


def path_min_clearance(task_idx, robot_idx, sigma, path):
    if path is None:
        return -1.0
    task = TASKS[task_idx]
    r_eff = ROBOTS[robot_idx]["r"] * (1.0 - 0.25 * sigma)
    cmin = float("inf")
    for a, b in zip(path[:-1], path[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(math.ceil(L / 0.05)))
        for k in range(n):
            t = k / n
            x = a[0] + t * (b[0] - a[0])
            y = a[1] + t * (b[1] - a[1])
            cmin = min(cmin, point_clearance(x, y, task))
    cmin = min(cmin, point_clearance(path[-1][0], path[-1][1], task))
    return cmin - r_eff


def noise_amplitude(robot, sigma):
    return 0.010 * (1.0 + 0.8 * (1.0 - robot["friction"])) * (1.0 + 0.25 * sigma)


def proxy_success(task_idx, robot_idx, sigma, path):
    if path is None:
        return 0.0
    robot = ROBOTS[robot_idx]
    cmin = path_min_clearance(task_idx, robot_idx, sigma, path)
    if cmin <= 0.0:
        return 0.0
    sigma_axis = noise_amplitude(robot, sigma) / math.sqrt(1.0 - RHO_ERROR ** 2)
    p_single = math.exp(-(cmin ** 2) / (2.0 * sigma_axis ** 2))
    length = 0.0
    for a, b in zip(path[:-1], path[1:]):
        length += math.hypot(b[0] - a[0], b[1] - a[1])
    speed = robot["speed"] * (1.0 - 0.20 * sigma)
    n_eff = max(1.0, length * speed / 1.5)
    p_coll = 1.0 - (1.0 - p_single) ** n_eff
    p_timeout = 0.0
    if length / max(speed, 1e-6) > MAX_TIME * 0.8:
        p_timeout = 1.0
    return max(0.0, min(1.0, (1.0 - p_coll) * (1.0 - p_timeout)))


def execute(task_idx, robot_idx, plan, seed):
    task = TASKS[task_idx]
    robot = ROBOTS[robot_idx]
    path = plan["path"]
    if path is None:
        return dict(success=0, collision=0, timeout=1, time=MAX_TIME, length=0.0)
    sigma = plan["sigma"]
    r_eff = robot["r"] * (1.0 - 0.25 * sigma)
    speed = robot["speed"] * (1.0 - 0.20 * sigma)
    amp = noise_amplitude(robot, sigma)
    rng = np.random.default_rng(seed)
    max_steps = int(MAX_TIME / DT)
    noise = rng.normal(0.0, amp, size=(max_steps, 2))
    step = speed * DT
    ix, iy = float(path[0][0]), float(path[0][1])
    px, py = ix, iy
    ex, ey = 0.0, 0.0
    wp = 1
    steps = 0
    length = 0.0
    gx, gy = float(task["goal"][0]), float(task["goal"][1])
    obstacles = task["obstacles"]
    collided = False
    while steps < max_steps:
        if math.hypot(px - gx, py - gy) < 0.16:
            break
        if wp >= len(path):
            break
        tx, ty = float(path[wp][0]), float(path[wp][1])
        vx, vy = tx - ix, ty - iy
        dist = math.hypot(vx, vy)
        if dist <= step:
            ix, iy = tx, ty
            wp += 1
        else:
            scale = step / dist
            ix += vx * scale
            iy += vy * scale
        ex = RHO_ERROR * ex + float(noise[steps, 0])
        ey = RHO_ERROR * ey + float(noise[steps, 1])
        prev_x, prev_y = px, py
        px = ix + ex
        py = iy + ey
        steps += 1
        length += math.hypot(px - prev_x, py - prev_y)
        d = min(px, W - px, py, H - py)
        for x0, y0, x1, y1 in obstacles:
            dx = x0 - px if px < x0 else (px - x1 if px > x1 else 0.0)
            dy = y0 - py if py < y0 else (py - y1 if py > y1 else 0.0)
            if dx > 0.0 or dy > 0.0:
                dd = math.hypot(dx, dy)
                if dd < d:
                    d = dd
            elif d > 0.0:
                d = 0.0
        if d < r_eff:
            collided = True
            break
    reached = math.hypot(px - gx, py - gy) < 0.16
    success = int((not collided) and reached)
    timeout = int((not collided) and (not reached))
    return dict(
        success=success,
        collision=int(collided),
        timeout=timeout,
        time=steps * DT,
        length=length,
    )


def sig(task_idx, robot_idx):
    task = TASKS[task_idx]
    robot = ROBOTS[robot_idx]
    D = DIST_FIELDS[task_idx]
    occ = sum((x1 - x0) * (y1 - y0) for x0, y0, x1, y1 in task["obstacles"]) / (W * H)
    free = D[D > 0.0]
    max_clear = float(np.percentile(free, 95)) if free.size else 0.0
    return np.array(
        [
            robot["r"] / 0.20,
            (robot["friction"] - 0.45) / 0.40,
            (robot["speed"] - 1.2) / 0.6,
            occ,
            max_clear / 5.0,
        ],
        dtype=float,
    )


def choose_innovation(task_idx, robot_idx, candidates):
    best = None
    best_score = -1e9
    for sigma, extra in candidates:
        plan = get_plan(task_idx, robot_idx, sigma, extra)
        if plan["path"] is None:
            continue
        score = proxy_success(task_idx, robot_idx, sigma, plan["path"])
        tie = -0.001 * plan["length"]
        total = score + tie
        if total > best_score:
            best_score = total
            best = plan
    if best is None:
        return get_plan(task_idx, robot_idx, candidates[0][0], candidates[0][1])
    return best


def source_pilot_prior():
    source_robots = list(range(5))
    sigmas = [0.0, 0.15, 0.30]
    extras = [0.02, 0.04, 0.06, 0.08, 0.10]
    pilot_seeds = [900 + k for k in range(5)]
    best_cells = []
    for task_idx in range(len(TASKS)):
        for robot_idx in source_robots:
            best = None
            best_value = -1.0
            for sigma in sigmas:
                for extra in extras:
                    plan = get_plan(task_idx, robot_idx, sigma, extra)
                    successes = []
                    times = []
                    for seed in pilot_seeds:
                        r = execute(task_idx, robot_idx, plan, seed)
                        successes.append(r["success"])
                        times.append(r["time"])
                    val = float(np.mean(successes)) - 0.002 * float(np.mean(times))
                    if val > best_value:
                        best_value = val
                        best = (sigma, extra, float(np.mean(successes)))
            best_cells.append(
                dict(
                    task_idx=task_idx,
                    robot_idx=robot_idx,
                    sigma=best[0],
                    extra=best[1],
                    pilot_success=best[2],
                    signature=sig(task_idx, robot_idx),
                )
            )
    return best_cells


def transfer_prior(source_cells, task_idx, robot_idx):
    target_sig = sig(task_idx, robot_idx)
    weights = []
    for c in source_cells:
        delta = target_sig - c["signature"]
        weights.append(math.exp(-float(np.dot(delta, delta)) / 0.35))
    w = np.asarray(weights)
    if w.sum() <= 1e-12:
        w = np.ones_like(w)
    w = w / w.sum()
    sigmas = np.array([c["sigma"] for c in source_cells])
    extras = np.array([c["extra"] for c in source_cells])
    sigma_prior = float(np.dot(w, sigmas))
    extra_prior = float(np.dot(w, extras))
    return sigma_prior, extra_prior


def make_plans(source_cells):
    plans = {}
    for task_idx in range(len(TASKS)):
        for robot_idx in range(len(ROBOTS)):
            sigma_prior, extra_prior = transfer_prior(source_cells, task_idx, robot_idx)
            extras = np.clip(
                [extra_prior - 0.03, extra_prior, extra_prior + 0.03], 0.015, 0.12
            )
            straight = [
                TASKS[task_idx]["start"],
                TASKS[task_idx]["goal"],
            ]
            plans[("B0_straight", task_idx, robot_idx)] = dict(
                path=straight,
                length=float(
                    math.hypot(
                        straight[1][0] - straight[0][0],
                        straight[1][1] - straight[0][1],
                    )
                ),
                sigma=0.0,
                extra=0.0,
                margin=0.0,
            )
            plans[("B1_AStar_rigid", task_idx, robot_idx)] = get_plan(
                task_idx, robot_idx, 0.0, 0.04
            )
            plans[("B2_AStar_conservative", task_idx, robot_idx)] = get_plan(
                task_idx, robot_idx, 0.0, 0.10
            )
            plans[("T_GeoFlexR", task_idx, robot_idx)] = choose_innovation(
                task_idx,
                robot_idx,
                [(sigma_prior, float(e)) for e in extras],
            )
            plans[("A_no_soft", task_idx, robot_idx)] = choose_innovation(
                task_idx,
                robot_idx,
                [(0.0, float(e)) for e in extras],
            )
            plans[("A_no_innov", task_idx, robot_idx)] = get_plan(
                task_idx, robot_idx, sigma_prior, extra_prior
            )
            plans[("A_no_transfer", task_idx, robot_idx)] = choose_innovation(
                task_idx,
                robot_idx,
                [(0.30, float(e)) for e in extras],
            )
    return plans


METHODS = [
    "B0_straight",
    "B1_AStar_rigid",
    "B2_AStar_conservative",
    "T_GeoFlexR",
    "A_no_soft",
    "A_no_innov",
    "A_no_transfer",
]


def run_benchmark(source_cells, plans):
    results = {}
    for method in METHODS:
        rows = []
        for task_idx in range(len(TASKS)):
            for robot_idx in range(len(ROBOTS)):
                plan = plans[(method, task_idx, robot_idx)]
                for seed_offset in range(N_SEEDS):
                    seed = 100000 + 1000 * task_idx + 100 * robot_idx + seed_offset
                    r = execute(task_idx, robot_idx, plan, seed)
                    rows.append(
                        dict(
                            method=method,
                            task=task_idx,
                            robot=robot_idx,
                            seed=seed_offset,
                            success=r["success"],
                            collision=r["collision"],
                            timeout=r["timeout"],
                            time=r["time"],
                            length=r["length"],
                            proxy=proxy_success(
                                task_idx, robot_idx, plan["sigma"], plan["path"]
                            ),
                        )
                    )
        results[method] = rows
    return results


def paired_stats(a, b):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    d = a - b
    mean = float(d.mean())
    rng = np.random.default_rng(2026)
    idx = rng.integers(0, len(d), size=(N_BOOT, len(d)))
    boots = d[idx].mean(axis=1)
    lo, hi = np.percentile(boots, [2.5, 97.5])
    b01 = int(np.sum((a == 1) & (b == 0)))
    b10 = int(np.sum((a == 0) & (b == 1)))
    n = b01 + b10
    if n == 0:
        p = 1.0
    else:
        k = min(b01, b10)
        log_terms = []
        base = -n * math.log(2.0)
        for i in range(0, k + 1):
            log_terms.append(
                math.lgamma(n + 1)
                - math.lgamma(i + 1)
                - math.lgamma(n - i + 1)
                + base
            )
        m = max(log_terms)
        tail = math.exp(m) * sum(math.exp(v - m) for v in log_terms)
        p = min(1.0, 2.0 * tail)
    return mean, float(lo), float(hi), float(p), b01, b10


def holm(pvals):
    items = sorted(enumerate(pvals), key=lambda kv: kv[1])
    m = len(items)
    adjusted = [0.0] * m
    running = 0.0
    for rank, (idx, p) in enumerate(items):
        val = min(1.0, (m - rank) * p)
        running = max(running, val)
        adjusted[idx] = running
    return adjusted


def audit_r7():
    import geo_flex_gnn_v7 as r7

    scene1 = dict(
        width=10.0,
        height=10.0,
        obstacles=[dict(x=3, y=2, w=1, h=2), dict(x=6, y=5, w=2, h=1)],
    )
    scene2 = dict(
        width=10.0,
        height=10.0,
        obstacles=[dict(x=1, y=1, w=1, h=1), dict(x=8, y=8, w=1, h=1)],
    )
    robot = dict(home=(1.0, 1.0), goal=(9.0, 9.0))
    builder = r7.GeometryGraphBuilder(resolution=0.5)
    G1 = builder.build(robot, scene1)
    G2 = builder.build(robot, scene2)
    repeat_nodes = [len(G1.V)]
    repeat_pools = []
    for _ in range(2):
        G_rep = builder.build(robot, scene1)
        repeat_nodes.append(len(G_rep.V))
        m_rep = r7.InnovationMiner()
        m_rep.mine(G_rep, builder.empirical_distribution(G_rep))
        repeat_pools.append(len(m_rep.innovation_pool))
    xi1 = builder.empirical_distribution(G1)
    xi2 = builder.empirical_distribution(G2)

    mu_c_unique = sorted(set(v["mu_c"] for v in G1.V))
    mu_w_unique = sorted(set(v["mu_w"] for v in G1.V))
    collision_values = [
        builder._is_collision_free(G1.V[i], G1.V[j], scene1)
        for i, j in itertools.islice(
            itertools.combinations(range(len(G1.V)), 2), 0, 20
        )
    ]
    similarity = r7.geometric_similarity(xi1, xi2)

    np.random.seed(42)
    out1 = r7.FlexorGNN(sigma=0.15).forward(G1)
    saved_feats = [v["feature"] for v in G1.V]
    for v in G1.V:
        v["feature"] = np.zeros_like(v["feature"])
    np.random.seed(42)
    out2 = r7.FlexorGNN(sigma=0.15).forward(G1)
    for v, f in zip(G1.V, saved_feats):
        v["feature"] = f
    gnn_ignores_features = bool(np.allclose(out1, out2))

    miner = r7.InnovationMiner()
    miner.mine(G1, xi1)
    score_hist = Counter(round(float(item[1]), 2) for item in miner.innovation_pool)
    return dict(
        n_nodes_G1=len(G1.V),
        n_nodes_repeat=repeat_nodes,
        innovation_pool_repeat=repeat_pools,
        mu_c_values=mu_c_unique,
        mu_w_values=mu_w_unique,
        all_edges_collision_free=all(collision_values),
        cross_scene_similarity=float(similarity),
        gnn_ignores_node_features=gnn_ignores_features,
        innovation_pool=len(miner.innovation_pool),
        innovation_score_hist=dict(score_hist),
    )


def main():
    manifest = dict(
        tasks=[t["name"] for t in TASKS],
        robots=[{k: round(float(v), 6) for k, v in r.items()} for r in ROBOTS],
        res=RES,
        dt=DT,
        max_time=MAX_TIME,
        n_seeds=N_SEEDS,
        rho_error=RHO_ERROR,
        backend="contact_proxy_v1 (Isaac Sim contract-compatible fallback)",
    )
    manifest_hash = hashlib.sha256(
        json.dumps(manifest, sort_keys=True).encode("utf-8")
    ).hexdigest()[:16]

    print("=" * 78)
    print("IsaacRepro-R1: 基线复现审计 + Isaac Sim 契约化基准")
    print("=" * 78)
    print(f"Manifest hash: {manifest_hash}")
    print(f"Backend: {manifest['backend']}")
    print(f"Tasks={len(TASKS)}  Robots={len(ROBOTS)}  Seeds={N_SEEDS}  Episodes/method={len(TASKS)*len(ROBOTS)*N_SEEDS}")
    print()

    audit = audit_r7()
    print("[A] R7 Geo-Flex-GNN 实现审计 (geo_flex_gnn_v7.py)")
    print(f"  G1 nodes={audit['n_nodes_G1']}  repeat_builds={audit['n_nodes_repeat']}")
    print(f"  mu_c unique values={audit['mu_c_values']}  mu_w unique values={audit['mu_w_values']}")
    print(f"  sampled edges all collision-free={audit['all_edges_collision_free']}")
    print(f"  cross-scene geometric similarity={audit['cross_scene_similarity']:.3f}")
    print(f"  FlexorGNN ignores node features={audit['gnn_ignores_node_features']}")
    print(f"  innovation pool={audit['innovation_pool']}  score histogram={audit['innovation_score_hist']}")
    print()

    source_cells = source_pilot_prior()
    plans = make_plans(source_cells)
    results = run_benchmark(source_cells, plans)

    baseline = results["B1_AStar_rigid"]
    base_succ = np.array([r["success"] for r in baseline])

    print("[B] 主基线复现结果 (matched seeds; paired vs B1_AStar_rigid)")
    header = (
        f"{'Method':<24}{'Success':>8}{'Collision':>10}{'Timeout':>8}"
        f"{'Time(s)':>8}{'Len(m)':>8}{'Delta':>8}{'95% CI':>18}{'p_McNemar':>10}"
    )
    print(header)
    print("-" * len(header))
    summary = {}
    pvals = []
    for method in METHODS:
        rows = results[method]
        succ = np.array([r["success"] for r in rows])
        coll = np.array([r["collision"] for r in rows])
        tout = np.array([r["timeout"] for r in rows])
        times = np.array([r["time"] for r in rows])
        success_lengths = [r["length"] for r in rows if r["success"] == 1]
        mean_len = float(np.mean(success_lengths)) if success_lengths else 0.0
        if method != "B1_AStar_rigid":
            mean, lo, hi, p, b01, b10 = paired_stats(succ, base_succ)
            summary[method] = dict(
                success=float(succ.mean()),
                collision=float(coll.mean()),
                timeout=float(tout.mean()),
                time=float(times.mean()),
                length=mean_len,
                delta=mean,
                ci_lo=lo,
                ci_hi=hi,
                p=p,
                b01=b01,
                b10=b10,
            )
            pvals.append(p)
            p_field = f"{p:>10.4g}"
            ci_field = f"[{lo:+.3f},{hi:+.3f}]"
            delta_field = f"{mean:+.3f}"
        else:
            summary[method] = dict(
                success=float(succ.mean()),
                collision=float(coll.mean()),
                timeout=float(tout.mean()),
                time=float(times.mean()),
                length=mean_len,
                delta=0.0,
                ci_lo=0.0,
                ci_hi=0.0,
                p=1.0,
            )
            delta_field = "  0.000"
            ci_field = "      [0,0]      "
            p_field = f"{1.0:>10.4g}"
        print(
            f"{method:<24}{succ.mean():>8.3f}{coll.mean():>10.3f}{tout.mean():>8.3f}"
            f"{times.mean():>8.2f}{mean_len:>8.2f}{delta_field:>8}{ci_field:>18}{p_field:>10}"
        )
    adjusted = holm(pvals)
    print()
    print("Holm-adjusted p (vs B1):")
    for method, p_adj in zip([m for m in METHODS if m != "B1_AStar_rigid"], adjusted):
        print(f"  {method:<24} p_holm={p_adj:.4g}")

    print()
    print("[C] 分任务成功率")
    task_header = f"{'Method':<24}" + "".join(f"{t['name']:>12}" for t in TASKS)
    print(task_header)
    for method in METHODS:
        vals = []
        for task_idx in range(len(TASKS)):
            rows = [r for r in results[method] if r["task"] == task_idx]
            vals.append(float(np.mean([r["success"] for r in rows])))
        print(f"{method:<24}" + "".join(f"{v:>12.3f}" for v in vals))

    print()
    print("[D] 代理后端 vs 接触后端 sim-to-sim 校准")
    xs, ys = [], []
    for method in METHODS:
        rows = results[method]
        for task_idx in range(len(TASKS)):
            for robot_idx in range(len(ROBOTS)):
                cell = [
                    r
                    for r in rows
                    if r["task"] == task_idx and r["robot"] == robot_idx
                ]
                xs.append(float(np.mean([r["proxy"] for r in cell])))
                ys.append(float(np.mean([r["success"] for r in cell])))
    xs = np.asarray(xs)
    ys = np.asarray(ys)
    n_cells = len(xs)
    train_mask = (np.arange(n_cells) % 2) == 0
    test_mask = ~train_mask
    A = np.vstack([np.ones(train_mask.sum()), xs[train_mask]]).T
    coef, *_ = np.linalg.lstsq(A, ys[train_mask], rcond=None)
    pred = np.clip(coef[0] + coef[1] * xs[test_mask], 0.0, 1.0)
    mae_raw = float(np.mean(np.abs(xs[test_mask] - ys[test_mask])))
    mae_cal = float(np.mean(np.abs(pred - ys[test_mask])))
    gate = "PASS" if mae_cal <= CALIBRATION_EPS else "FAIL"
    print(f"  cells={n_cells}, split={int(train_mask.sum())}/{int(test_mask.sum())}")
    print(f"  raw proxy MAE={mae_raw:.4f}  calibrated MAE={mae_cal:.4f}  gate(eps={CALIBRATION_EPS})={gate}")
    print(f"  linear calibration: y = {coef[0]:+.4f} + {coef[1]:.4f} * proxy")

    digest_rows = []
    for method in METHODS:
        digest_rows.append(
            [r["success"] for r in results[method]]
            + [r["collision"] for r in results[method]]
        )
    digest = hashlib.sha256(
        np.asarray(digest_rows, dtype=np.int64).tobytes()
    ).hexdigest()[:16]
    print()
    print(f"[E] Result digest: {digest}")
    print("=" * 78)
    print("最大风险：本地无 Isaac Sim GPU 运行时，接触后端只是契约兼容代理；")
    print("若 sim-to-sim 校准闸门在真实 Isaac Sim 上失败，所有代理结论必须作废。")

    out_path = os.path.join(HERE, "isaac_repro_r1_out.txt")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(f"manifest_hash={manifest_hash}\n")
        f.write(f"result_digest={digest}\n")
        f.write(json.dumps(audit, ensure_ascii=False) + "\n")
        f.write(json.dumps(summary, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
