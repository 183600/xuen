#!/usr/bin/env python3
"""CaP-FTC: Contingency-Aware Planning with Fault-Tolerant Control.

Prototype for the inspiration loop (decision planning + fault-tolerant control),
extending the geometric graph / soft-hard gate idea of Geo-Flex-GNN.

The script builds a 2-D geometric graph with a narrow shortcut and a wider
recovery corridor, then compares:
  B1  nominal A* + PD control (no fault handling)
  B2  reactive FTC (fault observer + multi-mode CBF, nominal route)
  B3  contingency-aware planning only (no observer/CBF)
  B4  CaP-FTC (contingency reserve + observer + multi-mode CBF + trigger replan)
Seeded Monte-Carlo results are printed as a markdown table.
"""

import heapq
import math
import random
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import numpy as np

WORLD = 10.0
ROBOT_R = 0.25
START = np.array([1.0, 1.0])
GOAL = np.array([9.0, 9.0])
# Vertical wall x in [4.4, 4.6], with a narrow gap y in (4.1, 4.9)
# and a wide recovery corridor y < 2.5.
OBSTACLES = [
    (4.4, 2.5, 0.2, 1.6),
    (4.4, 4.9, 0.2, 5.1),
]
GRID_RES = 0.25
MAX_STEPS = 230
SPEED = 0.10          # nominal displacement per step
GOAL_TOL = 0.35
FAULT_DELTA = 0.45    # worst-case one-step deviation used by reserve planning
RHO_MIN = 0.10        # required recovery reserve
MODE_NAMES = ["nominal", "actuator", "sensor", "combined"]
GAINS = np.array([1.0, 0.45, 1.0, 0.45])
SIGMAS = np.array([0.025, 0.025, 0.30, 0.30])


def point_rect_distance(p: np.ndarray, rect: Tuple[float, float, float, float]) -> float:
    x, y, w, h = rect
    cx = min(max(p[0], x), x + w)
    cy = min(max(p[1], y), y + h)
    return float(math.hypot(p[0] - cx, p[1] - cy))


def clearance(p: np.ndarray) -> float:
    d = min(point_rect_distance(p, r) for r in OBSTACLES)
    d = min(d, p[0], WORLD - p[0], p[1], WORLD - p[1])
    return d - ROBOT_R


def clearance_grid_points() -> Tuple[np.ndarray, np.ndarray]:
    xs = np.arange(0.0, WORLD + 1e-9, GRID_RES)
    ys = np.arange(0.0, WORLD + 1e-9, GRID_RES)
    return xs, ys


def build_graph() -> Tuple[Dict[Tuple[int, int], np.ndarray], List[Tuple], Dict]:
    xs, ys = clearance_grid_points()
    nodes: Dict[Tuple[int, int], np.ndarray] = {}
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            p = np.array([x, y])
            if clearance(p) > 0.02:
                nodes[(i, j)] = p
    edges = []
    steps = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
    for (i, j), p in nodes.items():
        for di, dj in steps:
            q = (i + di, j + dj)
            if q not in nodes or (q < (i, j)):
                continue
            p2 = nodes[q]
            d = float(np.linalg.norm(p2 - p))
            # reject an edge if its midpoint or endpoints are unsafe
            ok = True
            for t in (0.0, 0.25, 0.5, 0.75, 1.0):
                if clearance(p + t * (p2 - p)) <= 0.02:
                    ok = False
                    break
            if ok:
                edges.append(((i, j), q, d))
    return nodes, edges, {"xs": xs, "ys": ys}


def astar(nodes, edges, start, goal, node_ok=None) -> List[np.ndarray]:
    adj = {k: [] for k in nodes}
    for a, b, d in edges:
        if node_ok is not None and not (node_ok(a) and node_ok(b)):
            continue
        adj[a].append((b, d))
        adj[b].append((a, d))

    def nearest(p):
        best, bd = None, 1e9
        for k, q in nodes.items():
            if node_ok is not None and not node_ok(k):
                continue
            dd = float(np.linalg.norm(q - p))
            if dd < bd:
                best, bd = k, dd
        return best

    s, g = nearest(start), nearest(goal)
    pq = [(0.0, s)]
    dist = {s: 0.0}
    parent = {}
    while pq:
        f, u = heapq.heappop(pq)
        if u == g:
            break
        for v, w in adj[u]:
            nd = dist[u] + w
            if nd < dist.get(v, 1e18):
                dist[v] = nd
                parent[v] = u
                heapq.heappush(pq, (nd + float(np.linalg.norm(nodes[v] - nodes[g])), v))
    if g not in dist:
        return []
    path = []
    cur = g
    while cur != s:
        path.append(nodes[cur])
        cur = parent[cur]
    path.append(nodes[s])
    path.reverse()
    # prepend exact start, append exact goal
    out = [start.copy()]
    for p in path:
        if np.linalg.norm(p - out[-1]) > 1e-6:
            out.append(p)
    out.append(goal.copy())
    return out


class Path:
    def __init__(self, pts: List[np.ndarray]):
        self.pts = pts

    @property
    def length(self) -> float:
        return float(sum(np.linalg.norm(self.pts[i + 1] - self.pts[i])
                         for i in range(len(self.pts) - 1)))


class HMMFaultObserver:
    def __init__(self, p_switch: float = 0.02):
        self.p = np.array([0.9, 0.05, 0.03, 0.02])
        self.p_switch = p_switch

    def update(self, y: np.ndarray, x_hat: np.ndarray, u: np.ndarray) -> np.ndarray:
        # transition: stay in mode, or jump to another
        T = np.eye(4) * (1.0 - self.p_switch) + self.p_switch / 4.0
        prior = T.T @ self.p
        lik = np.zeros(4)
        for h in range(4):
            pred = x_hat + GAINS[h] * u
            r = y - pred
            sig = SIGMAS[h]
            lik[h] = math.exp(-0.5 * float(r @ r) / (sig * sig)) / (2 * math.pi * sig * sig)
        post = prior * lik
        if post.sum() < 1e-300:
            post = prior
        self.p = post / post.sum()
        return self.p

    def entropy(self) -> float:
        p = np.clip(self.p, 1e-12, 1.0)
        return float(-np.sum(p * np.log(p)))


def safe_project(x_est: np.ndarray, u: np.ndarray, margin: float) -> Tuple[np.ndarray, bool]:
    """Multi-mode CBF-style one-step safety filter (simple geometric shield)."""
    if clearance(x_est + u) >= margin:
        return u, False
    # Try scaling down and then moving away from nearest obstacle / wall.
    for scale in (0.5, 0.25, 0.0):
        v = u * scale
        if clearance(x_est + v) >= margin:
            return v, True
    # gradient of clearance by finite differences
    eps = 0.05
    grad = np.zeros(2)
    for k in range(2):
        e = np.zeros(2); e[k] = eps
        grad[k] = (clearance(x_est + e) - clearance(x_est - e)) / (2 * eps)
    v = np.array([0.0, 0.0]) if np.linalg.norm(grad) < 1e-9 else grad / np.linalg.norm(grad) * SPEED
    if clearance(x_est + v) < margin:
        v = -np.array([0.0, 0.0])
    return v, True


def inject_fault(rng: np.random.Generator, t: int, fault_start: int, fault_mode: int) -> int:
    if t >= fault_start:
        return fault_mode
    return 0


def simulate(path: Path, method: str, seed: int, fault_mode: int, fault_start: int,
             replan_fn=None):
    rng = np.random.default_rng(seed)
    path_pts = [p.copy() for p in path.pts]
    x = START.copy()
    x_hat = START.copy()
    observer = HMMFaultObserver() if method in ("FTC", "CaP-FTC") else None
    idx = 1
    max_idx = len(path_pts) - 1
    collided = False
    success = False
    cbf_events = 0
    replans = 0
    recovery_time = None
    replanned = False
    true_mode = 0
    bias = np.zeros(2)
    # random fault bias direction for actuator/combined
    theta = rng.uniform(0, 2 * np.pi)
    bias_dir = np.array([math.cos(theta), math.sin(theta)])
    for t in range(MAX_STEPS):
        true_mode = inject_fault(rng, t, fault_start, fault_mode)
        if true_mode in (1, 3):
            bias = 0.035 * bias_dir
        else:
            bias = np.zeros(2)
        # measurement model
        if true_mode in (2, 3):
            y = x + rng.normal(0.0, 0.25, size=2)
            if rng.random() < 0.25:  # sensor dropout / stale sample
                y = x_hat.copy()
        else:
            y = x + rng.normal(0.0, 0.012, size=2)

        # choose target waypoint
        while idx < max_idx and np.linalg.norm(path_pts[idx] - x_hat) < 0.28:
            idx += 1
        target = path_pts[min(idx, max_idx)]
        dvec = target - x_hat
        dist = float(np.linalg.norm(dvec))
        if dist < 1e-6:
            u_cmd = np.zeros(2)
        else:
            u_cmd = dvec / dist * SPEED

        # method-specific control
        if method in ("Nominal",):
            # no observer: uses measurement directly, no safety filter
            x_hat = y.copy()
        elif method == "CaP-plan":
            # uses measurement directly, no observer/CBF
            x_hat = y.copy()
        else:
            # observer-based estimate
            p = observer.update(y, x_hat, u_cmd)
            bar_gain = float(np.dot(p, GAINS))
            # innovation-corrected estimate
            x_hat = x_hat + bar_gain * u_cmd
            # correction of position estimate from observation
            corr = np.clip(y - x_hat, -0.15, 0.15)
            x_hat = x_hat + 0.35 * corr

        # trigger-based receding-horizon replanning for CaP-FTC
        if method == "CaP-FTC" and replan_fn is not None and not replanned:
            if true_mode != 0 and float(np.max(observer.p)) > 0.7:
                new_pts = replan_fn(x_hat)
                if new_pts:
                    path_pts = new_pts
                    idx = 1
                    max_idx = len(path_pts) - 1
                    replans += 1
                replanned = True

        # fault compensation for FTC methods before safety filter
        if method in ("FTC", "CaP-FTC"):
            p = observer.p
            bar_gain = max(float(np.dot(p, GAINS)), 0.35)
            # increase command to compensate actuator degradation detected by posterior
            comp = min(1.0 / bar_gain, 2.0)
            u_nom = np.clip(u_cmd * comp, -SPEED * 2.0, SPEED * 2.0)
            # mode-conditioned uncertainty margin (multi-mode CBF: worst likely mode)
            uncertainty = float(np.dot(p, np.array([0.04, 0.23, 0.32, 0.50])))
            margin = 0.02 + uncertainty
            u_safe, intervened = safe_project(x_hat, u_nom, margin)
            if intervened:
                cbf_events += 1
            u = u_safe
        else:
            u = u_cmd

        # true dynamics: actuator fault scales command and adds lateral bias
        g = GAINS[true_mode]
        x = x + g * u + bias + rng.normal(0.0, 0.004, size=2)
        # re-observe state after step; sensor fault adds noise (already handled next loop)

        # collision check
        if clearance(x) < 0.0:
            collided = True
            break
        # goal check
        if np.linalg.norm(x - GOAL) <= GOAL_TOL:
            success = True
            break
        # recovery time: first step where observer confidently detects a fault
        if method in ("FTC", "CaP-FTC") and true_mode != 0 and recovery_time is None:
            if float(np.max(observer.p)) > 0.7:
                recovery_time = t - fault_start + 1

    if not success and not collided:
        # evaluate if close enough at timeout
        pass
    return dict(
        success=success,
        collision=collided,
        steps=t + 1,
        cbf_events=cbf_events,
        replans=replans,
        recovery_time=recovery_time,
    )


def main():
    random.seed(0)
    np.random.seed(0)
    nodes, edges, meta = build_graph()
    nominal = Path(astar(nodes, edges, START, GOAL))
    # contingency reserve: clearance must survive worst-case fault deviation
    def safe_node(k):
        p = nodes[k]
        rho = clearance(p) - FAULT_DELTA
        return rho >= RHO_MIN
    contingency = Path(astar(nodes, edges, START, GOAL, node_ok=safe_node))
    print(f"[graph] nodes={len(nodes)} edges={len(edges)}")
    print(f"[path] nominal length={nominal.length:.2f}  contingency length={contingency.length:.2f}")
    print(f"[path] nominal uses narrow gap: {any(abs(p[1]-4.5)<0.2 and 4.2<p[0]<4.8 for p in nominal.pts)}")
    print(f"[path] contingency uses wide corridor: {any(p[1]<2.5 and 4.0<p[0]<5.0 for p in contingency.pts)}")

    methods = {
        "Nominal": nominal,
        "FTC": nominal,
        "CaP-plan": contingency,
        "CaP-FTC": contingency,
    }
    fault_modes = [0, 1, 2, 3]
    fault_probs = [0.15, 0.30, 0.25, 0.30]  # no fault, actuator, sensor, combined
    n_episodes = 400
    results = {}
    for name, path in methods.items():
        rng = np.random.default_rng(123 + len(name))
        stats = {k: [] for k in ("success", "collision", "steps", "cbf_events", "recovery_time", "replans")}
        by_fault = {fm: [] for fm in fault_modes}
        for ep in range(n_episodes):
            fm = int(rng.choice(fault_modes, p=fault_probs))
            # inject around the time the nominal route enters the gap.
            fs = int(rng.integers(18, 55)) if fm != 0 else MAX_STEPS + 1
            replan_fn = None
            if name == "CaP-FTC":
                replan_fn = lambda pos: astar(nodes, edges, pos, GOAL, node_ok=safe_node)
            out = simulate(path, name, seed=1000 + ep, fault_mode=fm, fault_start=fs,
                           replan_fn=replan_fn)
            stats["success"].append(out["success"])
            by_fault[fm].append(out["success"])
            stats["collision"].append(out["collision"])
            stats["steps"].append(out["steps"])
            stats["cbf_events"].append(out["cbf_events"])
            stats["replans"].append(out["replans"])
            if out["recovery_time"] is not None:
                stats["recovery_time"].append(out["recovery_time"])
        sr = float(np.mean(stats["success"]))
        cr = float(np.mean(stats["collision"]))
        steps = float(np.mean([s for s, ok in zip(stats["steps"], stats["success"]) if ok] or stats["steps"]))
        rec = float(np.mean(stats["recovery_time"])) if stats["recovery_time"] else float("nan")
        cbf = float(np.mean(stats["cbf_events"]))
        replans_avg = float(np.mean(stats["replans"]))
        results[name] = (sr, cr, steps, cbf, rec, replans_avg, by_fault)
    print("\n| method | success | collision | mean steps(success) | CBF interventions | replans | recovery time |")
    print("|---|---:|---:|---:|---:|---:|---:|")
    for k, v in results.items():
        print(f"| {k} | {v[0]*100:.1f}% | {v[1]*100:.1f}% | {v[2]:.1f} | {v[3]:.2f} | {v[5]:.2f} | {v[4]:.2f} |")
    print("\nSuccess by fault mode (nominal / actuator / sensor / combined):")
    print("| method | no fault | actuator | sensor | combined |")
    print("|---|---:|---:|---:|---:|")
    for k, v in results.items():
        bf = v[6]
        cells = [f"{np.mean(bf[fm])*100:.1f}%" if bf[fm] else "-" for fm in fault_modes]
        print(f"| {k} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main()
