#!/usr/bin/env python3
"""CE-GeoFlex: Cloud-Edge Collaborative Deployment of Geo-Flex-GNN.

Round-2 artifact (inspiration: application deployment / cloud-edge collaboration).
A simulator that evaluates deployment-oriented cloud-edge collaboration:
  * edge: local partial-map planner + uncertainty detector + safety shield
  * cloud: global geometry route with dynamic-obstacle prediction
  * collaboration: uncertainty-triggered, budget-aware offloading; latency /
    staleness alignment; cached route reuse; graceful local fallback
Compared methods: edge-only, cloud-only, naive periodic, ablations, CE-GeoFlex,
and an oracle with full map and zero latency.
"""
import heapq
import json
import math
import random
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np

W = H = 15
T_MAX = 80
ACTIONS = [(-1, 0), (1, 0), (0, -1), (0, 1), (0, 0)]
MOVE_ACTIONS = [(-1, 0), (1, 0), (0, -1), (0, 1)]
START = (1, 1)
GOAL = (13, 13)
M = 4  # cloud/edge model classes


# ---------------------------------------------------------------------------
# Map / environment
# ---------------------------------------------------------------------------
def make_static(seed: int, variant: int = 0) -> np.ndarray:
    rng = random.Random(seed * 7919 + variant * 104729)
    grid = np.zeros((W, H), dtype=bool)
    # Two barriers dividing the arena into four quadrants with two doors each.
    doors_v = rng.sample([2, 3, 4, 10, 11, 12], 2)
    doors_h = rng.sample([2, 3, 4, 10, 11, 12], 2)
    for y in range(H):
        if y not in doors_v:
            grid[7, y] = True
    for x in range(W):
        if x not in doors_h:
            grid[x, 7] = True
    grid[START] = False
    grid[GOAL] = False
    return grid


def connected(grid: np.ndarray, start, goal) -> bool:
    q = deque([start])
    seen = {start}
    while q:
        x, y = q.popleft()
        if (x, y) == goal:
            return True
        for dx, dy in MOVE_ACTIONS:
            nx, ny = x + dx, y + dy
            if 0 <= nx < W and 0 <= ny < H and not grid[nx, ny] and (nx, ny) not in seen:
                seen.add((nx, ny))
                q.append((nx, ny))
    return False


def make_obstacles(static: np.ndarray, seed: int, K: int, horizon: int) -> List[List[Tuple[int, int]]]:
    """Precompute deterministic patrol trajectories (known to cloud)."""
    rng = random.Random(seed * 31 + K * 17)
    free = [(x, y) for x in range(W) for y in range(H)
            if not static[x, y] and (x, y) not in (START, GOAL)]
    trajs = []
    for _ in range(K):
        pos = rng.choice(free)
        d = rng.choice(MOVE_ACTIONS)
        traj = [pos]
        for _t in range(horizon + 5):
            cand = (pos[0] + d[0], pos[1] + d[1])
            ok = (0 <= cand[0] < W and 0 <= cand[1] < H
                  and not static[cand] and cand not in (START, GOAL))
            if not ok or rng.random() < 0.18:
                d = rng.choice(MOVE_ACTIONS)
                cand = (pos[0] + d[0], pos[1] + d[1])
                ok = (0 <= cand[0] < W and 0 <= cand[1] < H
                      and not static[cand] and cand not in (START, GOAL))
            if ok:
                pos = cand
            traj.append(pos)
        trajs.append(traj)
    return trajs


def obstacle_positions(trajs, t: int) -> List[Tuple[int, int]]:
    return [tr[min(t, len(tr) - 1)] for tr in trajs]


# ---------------------------------------------------------------------------
# Planning
# ---------------------------------------------------------------------------
def manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def astar(blocked: np.ndarray, start, goal) -> Optional[List[Tuple[int, int]]]:
    if start == goal:
        return [start]
    if blocked[start] and start != goal:
        # allow leaving a cell that became blocked
        pass
    if blocked[goal]:
        return None
    open_heap = [(manhattan(start, goal), 0.0, start)]
    g = {start: 0.0}
    parent = {start: None}
    closed = set()
    while open_heap:
        _, cost, u = heapq.heappop(open_heap)
        if u in closed:
            continue
        closed.add(u)
        if u == goal:
            path = []
            while u is not None:
                path.append(u)
                u = parent[u]
            return path[::-1]
        for dx, dy in MOVE_ACTIONS:
            v = (u[0] + dx, u[1] + dy)
            if not (0 <= v[0] < W and 0 <= v[1] < H):
                continue
            if blocked[v] and v != goal:
                continue
            ng = cost + 1.0
            if ng < g.get(v, 1e18):
                g[v] = ng
                parent[v] = u
                heapq.heappush(open_heap, (ng + manhattan(v, goal), ng, v))
    return None


def time_expanded_plan(static: np.ndarray, trajs, robot, t_now: int,
                       horizon: int = 18) -> List[Tuple[int, int]]:
    """Cloud global planner: avoids static + predicted moving obstacles."""
    start = robot
    best = (manhattan(start, GOAL), 0, start)
    open_heap = [(manhattan(start, GOAL), 0, 0, start)]
    best_g = {(start, 0): 0}
    parent = {}
    seen = set()
    end_state = None
    while open_heap:
        f, g, dt, u = heapq.heappop(open_heap)
        if (u, dt) in seen:
            continue
        seen.add((u, dt))
        if u == GOAL:
            end_state = (u, dt)
            break
        dgoal = manhattan(u, GOAL)
        if dgoal < best[0] or (dgoal == best[0] and dt > best[1]):
            best = (dgoal, dt, u)
        if dt >= horizon:
            continue
        t_next = t_now + dt + 1
        obs_now = set(obstacle_positions(trajs, t_next))
        for dx, dy in MOVE_ACTIONS + [(0, 0)]:
            v = (u[0] + dx, u[1] + dy)
            if not (0 <= v[0] < W and 0 <= v[1] < H):
                continue
            if static[v] or v in obs_now:
                continue
            key = (v, dt + 1)
            ng = g + 1
            if ng < best_g.get(key, 1e18):
                best_g[key] = ng
                parent[key] = (u, dt)
                heapq.heappush(open_heap, (ng + manhattan(v, GOAL), ng, dt + 1, v))
    if end_state is None:
        end_state = (best[2], best[1])
    # reconstruct
    path = []
    state = end_state
    while state in parent:
        path.append(state[0])
        state = parent[state]
    path.append(start)
    return path[::-1]


# ---------------------------------------------------------------------------
# Edge belief and safety shield
# ---------------------------------------------------------------------------
class EdgeBelief:
    def __init__(self, prior: Optional[np.ndarray] = None, obs_radius: int = 3):
        self.obs_radius = obs_radius
        if prior is None:
            self.known_occ = np.zeros((W, H), dtype=bool)
            self.known_mask = np.zeros((W, H), dtype=bool)
        else:
            self.known_occ = prior.copy()
            self.known_mask = np.ones((W, H), dtype=bool)
        self.dyn_time: Dict[Tuple[int, int], int] = {}

    def reveal(self, static: np.ndarray, trajs, t: int, pos):
        x, y = pos
        r = self.obs_radius
        for i in range(max(0, x - r), min(W, x + r + 1)):
            for j in range(max(0, y - r), min(H, y + r + 1)):
                self.known_occ[i, j] = bool(static[i, j])
                self.known_mask[i, j] = True
        # Dynamic obstacles within the edge sensing radius are observed now;
        # collision is checked at the next tick, so prediction matters.
        t_sense = t
        for ox, oy in obstacle_positions(trajs, t_sense):
            if max(abs(ox - x), abs(oy - y)) <= r:
                self.dyn_time[(ox, oy)] = t
        # expire stale dynamic memories
        for cell in list(self.dyn_time):
            if t - self.dyn_time[cell] > 2:
                del self.dyn_time[cell]

    def blocked_map(self, for_shield: bool = False) -> np.ndarray:
        b = np.zeros((W, H), dtype=bool)
        # Only cells actually observed as occupied block the local planner.
        b |= (self.known_occ & self.known_mask)
        for (x, y) in self.dyn_time:
            b[x, y] = True
        if for_shield:
            # conservative inflation around recently seen moving obstacles
            infl = b.copy()
            for (x, y) in self.dyn_time:
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < W and 0 <= ny < H:
                            infl[nx, ny] = True
            b = infl
        return b


def safe_action(pos, desired, static, trajs, t, belief: EdgeBelief,
                shield: bool, inflate: bool, target) -> Tuple[Tuple[int, int], bool]:
    """Apply one-step safety shield. Returns (next_pos, intervened)."""
    if not shield:
        nx, ny = desired
        if 0 <= nx < W and 0 <= ny < H and not static[nx, ny]:
            return desired, False
        return pos, True
    b = belief.blocked_map(for_shield=inflate)
    if desired != pos and not b[desired]:
        return desired, False
    # shield intervention: choose safe neighbor closest to target
    best = pos
    best_d = manhattan(pos, target)
    for dx, dy in MOVE_ACTIONS:
        v = (pos[0] + dx, pos[1] + dy)
        if not (0 <= v[0] < W and 0 <= v[1] < H) or b[v]:
            continue
        d = manhattan(v, target)
        if d < best_d:
            best_d = d
            best = v
    return best, True


# ---------------------------------------------------------------------------
# Agent controller
# ---------------------------------------------------------------------------
@dataclass
class NetConfig:
    latency: int = 2
    jitter: int = 0
    drop: float = 0.05
    refill_period: int = 15
    capacity: int = 4
    req_bytes: int = 64
    resp_bytes: int = 320


@dataclass
class EpisodeConfig:
    method: str = "ce_full"
    static: np.ndarray = None
    trajs: list = None
    prior: Optional[np.ndarray] = None
    net: NetConfig = field(default_factory=NetConfig)
    seed: int = 0
    tau: float = 0.45
    lookahead: int = 4
    periodic: int = 5


@dataclass
class EpisodeStats:
    success: bool = False
    collision: bool = False
    steps: int = T_MAX
    calls: int = 0
    bytes_sent: int = 0
    interventions: int = 0
    offload_ticks: int = 0
    latency_sum: float = 0.0
    latency_max: int = 0
    used_cloud_steps: int = 0
    stale_discard: int = 0
    shield_interventions: int = 0
    lat_list: List[int] = field(default_factory=list)


class CEController:
    def __init__(self, cfg: EpisodeConfig):
        self.cfg = cfg
        self.m = cfg.method
        self.rng = random.Random(cfg.seed * 1000003 + 7)
        self.belief = EdgeBelief(cfg.prior)
        self.pos = START
        self.cloud_route: Optional[List[Tuple[int, int]]] = None
        self.route_idx = 0
        self.route_time = -10**9
        self.inflight: List[dict] = []
        self.tokens = cfg.net.capacity
        self.last_refill = 0
        self.last_request_tick = -10**9
        self.calls = 0
        self.bytes_sent = 0
        self.latency_sum = 0.0
        self.latency_max = 0
        self.shield_interventions = 0
        self.stale_discard = 0
        self.used_cloud_steps = 0
        self.stuck = 0
        self.best_dist = 10**9
        self.blocked_ema = 0.0
        self.last_pos = START
        self.need_global = True
        self.offload_ticks = 0
        self.naive_action = None
        self.lat_list: List[int] = []

    def _issue_request(self, t, full_state=True):
        # queueing: arrival after latency + jitter
        lat = self.cfg.net.latency + self.rng.randint(0, self.cfg.net.jitter)
        plan = time_expanded_plan(self.cfg.static, self.cfg.trajs, self.pos, t, horizon=18)
        dropped = self.rng.random() < self.cfg.net.drop
        self.calls += 1
        self.bytes_sent += self.cfg.net.req_bytes + self.cfg.net.resp_bytes
        if not dropped:
            self.inflight.append({
                "req_time": t,
                "arrival": t + lat,
                "plan": plan,
                "lat": lat,
                "state": self.pos,
            })
        self.latency_sum += lat
        self.latency_max = max(self.latency_max, lat)
        self.lat_list.append(lat)
        self.last_request_tick = t

    def _arrive(self, t):
        keep = []
        for req in self.inflight:
            if req["arrival"] <= t:
                self._handle_response(req, t)
            else:
                keep.append(req)
        self.inflight = keep

    def _handle_response(self, req, t):
        plan = req["plan"]
        age = t - req["req_time"]
        if self.m in ("cloud_only",):
            # wait-and-execute: state has not changed while waiting
            if len(plan) >= 2:
                self.cloud_route = plan
                self.route_idx = 0
                self.route_time = t
            return
        if self.m == "periodic":
            # naive open-loop: reuse first action without state alignment
            if len(plan) >= 2:
                d = (plan[1][0] - plan[0][0], plan[1][1] - plan[0][1])
                self.naive_action = d
                self.route_time = t
            return
        # alignment / staleness gate (CE variants)
        if not plan:
            return
        # nearest point on delivered path to the current robot position
        dists = [manhattan(p, self.pos) for p in plan]
        i = int(np.argmin(dists))
        if dists[i] > 2:
            self.stale_discard += 1
            return
        self.cloud_route = plan
        self.route_idx = i
        self.route_time = t

    def _current_waypoint(self, t):
        if not self.cloud_route:
            return None
        # align current route index forward
        if self.route_idx >= len(self.cloud_route):
            return None
        # find nearest forward point within a window
        hi = min(len(self.cloud_route), self.route_idx + 6)
        best_i, best_d = self.route_idx, 10**9
        for i in range(self.route_idx, hi):
            d = manhattan(self.cloud_route[i], self.pos)
            if d < best_d:
                best_d, best_i = d, i
        if best_d > 3:
            self.cloud_route = None
            return None
        self.route_idx = best_i
        if self.route_idx >= len(self.cloud_route) - 1:
            return None
        j = min(len(self.cloud_route) - 1, self.route_idx + self.cfg.lookahead)
        return self.cloud_route[j]

    def _local_path_action(self, target, belief_for_shield=False):
        b = self.belief.blocked_map(for_shield=belief_for_shield)
        if target is None:
            target = GOAL
        path = astar(b, self.pos, target)
        if path is None or len(path) < 2:
            # fallback: greedy safe step toward target
            path = [self.pos, target]
        return path[1], path

    def _local_distance(self, target):
        b = self.belief.blocked_map(False)
        p = astar(b, self.pos, target)
        return len(p) - 1 if p else 999

    def act(self, t):
        cfg = self.cfg
        self.belief.reveal(cfg.static, cfg.trajs, t, self.pos)
        self._arrive(t)
        # token refill
        if cfg.net.refill_period > 0:
            elapsed = t - self.last_refill
            if elapsed >= cfg.net.refill_period:
                add = elapsed // cfg.net.refill_period
                self.tokens = min(cfg.net.capacity, self.tokens + add)
                self.last_refill += add * cfg.net.refill_period

        # method-specific routing / offloading
        action = (0, 0)
        desired = self.pos
        target = GOAL
        cloud_active = False

        if self.m == "oracle":
            plan = time_expanded_plan(cfg.static, cfg.trajs, self.pos, t, horizon=18)
            if len(plan) >= 2:
                desired = plan[1]
            else:
                desired = self.pos
            cloud_active = True
            self.used_cloud_steps += 1
        elif self.m == "cloud_only":
            # strictly synchronous: act only when a plan has just arrived
            if self.cloud_route is not None and len(self.cloud_route) >= 2:
                idx = 0
                # find current pos near start of route
                if manhattan(self.cloud_route[0], self.pos) <= 1:
                    desired = self.cloud_route[1]
                    self.cloud_route = self.cloud_route[1:]
                    cloud_active = True
                else:
                    self.cloud_route = None
            if not cloud_active and not self.inflight and (t - self.last_request_tick) >= 0:
                if self.tokens >= 1 or True:
                    self.tokens = max(0, self.tokens - 1)
                    self._issue_request(t)
            action = desired
        elif self.m == "periodic":
            if self.naive_action is not None:
                desired = (self.pos[0] + self.naive_action[0], self.pos[1] + self.naive_action[1])
                self.naive_action = None
                cloud_active = True
            else:
                b = self.belief.blocked_map(False)
                path = astar(b, self.pos, GOAL)
                if path and len(path) >= 2:
                    desired = path[1]
            if (t - self.last_request_tick) >= cfg.periodic and not self.inflight:
                self._issue_request(t)
        else:
            # CE variants: uncertainty-triggered offloading
            wp = self._current_waypoint(t)
            if wp is not None:
                target = wp
                cloud_active = True
                self.used_cloud_steps += 1
            # uncertainty score
            dyn_near = 0
            for (ox, oy) in self.belief.dyn_time:
                if manhattan((ox, oy), self.pos) <= 2:
                    dyn_near = 1
                    break
            need = 1.0 if (wp is None and (t - self.last_request_tick) >= 3) else 0.0
            u = min(1.0, 0.45 * min(self.stuck / 5.0, 1.0)
                    + 0.35 * self.blocked_ema
                    + 0.20 * dyn_near)
            u = max(u, 0.65 * need)
            # staleness-aware fallback: old cloud route is only trusted if aligned
            target_for_local = target
            bmap = self.belief.blocked_map(False)
            path = astar(bmap, self.pos, target_for_local)
            if path is None or len(path) < 2:
                desired = self.pos
            else:
                desired = path[1]

            should_offload = False
            if self.m == "ce_noshield":
                should_offload = u > cfg.tau
            elif self.m == "ce_nogate":
                should_offload = True  # no uncertainty gate; spends budget
            else:
                should_offload = u > cfg.tau
            cooldown = 4 if self.m != "ce_nogate" else 0
            if (should_offload and not self.inflight and self.tokens >= 1
                    and (t - self.last_request_tick) >= cooldown):
                self.tokens -= 1
                self._issue_request(t)
                self.offload_ticks += 1
            if not cloud_active:
                target = GOAL

        # safety shield
        shield = self.m not in ("ce_noshield",)
        inflate = self.m in ("ce_full", "ce_nogate")
        if self.m == "oracle":
            shield = False
        nxt, intervened = safe_action(self.pos, desired, cfg.static, cfg.trajs,
                                      t, self.belief, shield, inflate, target)
        if intervened:
            self.shield_interventions += 1
            self.blocked_ema = min(1.0, 0.7 * self.blocked_ema + 0.3)
        else:
            self.blocked_ema *= 0.9
        return nxt


def run_episode(cfg: EpisodeConfig) -> EpisodeStats:
    ctrl = CEController(cfg)
    stats = EpisodeStats()
    pos = START
    for t in range(T_MAX):
        nxt = ctrl.act(t)
        # collision check: executed move into true static or dynamic cell at tick t
        occ = set(obstacle_positions(cfg.trajs, t + 1))
        if nxt != pos and (nxt in occ or cfg.static[nxt]):
            stats.collision = True
            stats.success = False
            stats.steps = t + 1
            break
        # progress bookkeeping
        old_pos = pos
        pos = nxt
        ctrl.pos = pos
        if pos == old_pos:
            ctrl.stuck += 1
        else:
            d = manhattan(pos, GOAL)
            if d < ctrl.best_dist:
                ctrl.best_dist = d
                ctrl.stuck = 0
            else:
                ctrl.stuck = min(ctrl.stuck + 1, 12)
        if pos == GOAL:
            stats.success = True
            stats.steps = t + 1
            break
    stats.calls = ctrl.calls
    stats.bytes_sent = ctrl.bytes_sent
    stats.shield_interventions = ctrl.shield_interventions
    stats.latency_sum = ctrl.latency_sum
    stats.latency_max = ctrl.latency_max
    stats.used_cloud_steps = ctrl.used_cloud_steps
    stats.stale_discard = ctrl.stale_discard
    stats.offload_ticks = ctrl.offload_ticks
    stats.lat_list = list(ctrl.lat_list)
    if not stats.success and not stats.collision:
        stats.steps = T_MAX
    return stats


# ---------------------------------------------------------------------------
# Evaluation
# ---------------------------------------------------------------------------
METHODS = ["edge_only", "cloud_only", "periodic", "ce_noshield",
           "ce_nogate", "ce_full", "oracle"]
METHOD_NAMES = {
    "edge_only": "Edge-only",
    "cloud_only": "Cloud-only",
    "periodic": "Periodic naive",
    "ce_noshield": "CE w/o shield",
    "ce_nogate": "CE w/o gate",
    "ce_full": "CE-GeoFlex (full)",
    "oracle": "Oracle",
}

SCENARIOS = {
    "S0_clean": dict(latency=1, jitter=0, drop=0.00, refill_period=10, capacity=6, K=4, shift=False),
    "S1_high_latency": dict(latency=4, jitter=1, drop=0.05, refill_period=15, capacity=4, K=4, shift=False),
    "S2_lossy": dict(latency=2, jitter=0, drop=0.30, refill_period=15, capacity=4, K=4, shift=False),
    "S3_bandwidth": dict(latency=2, jitter=0, drop=0.05, refill_period=30, capacity=2, K=4, shift=False),
    "S4_shift": dict(latency=2, jitter=1, drop=0.05, refill_period=18, capacity=3, K=4, shift=True),
    "S5_clutter": dict(latency=2, jitter=0, drop=0.05, refill_period=15, capacity=4, K=8, shift=False),
}


def evaluate(episodes_per_scenario=20, seed0=100, methods=None, scenarios=None):
    methods = methods or METHODS
    scenarios = scenarios or list(SCENARIOS.keys())
    rows = {}
    raw = {}
    for sc_name in scenarios:
        sc = SCENARIOS[sc_name]
        raw[sc_name] = {}
        for m in methods:
            recs = []
            for k in range(episodes_per_scenario):
                seed = seed0 + k + 137 * sum(ord(ch) for ch in sc_name)
                static = make_static(seed, variant=0)
                # ensure connectivity; reshuffle if needed
                tries = 0
                while not connected(static, START, GOAL) and tries < 10:
                    seed += 1
                    static = make_static(seed, variant=0)
                    tries += 1
                trajs = make_obstacles(static, seed, sc["K"], T_MAX)
                prior = None
                if sc["shift"]:
                    # stale deployment prior: doors shifted (wrong wall map)
                    prior = make_static(seed, variant=1)
                net = NetConfig(latency=sc["latency"], jitter=sc["jitter"],
                                drop=sc["drop"], refill_period=sc["refill_period"],
                                capacity=sc["capacity"])
                cfg = EpisodeConfig(method=m, static=static, trajs=trajs,
                                    prior=prior, net=net, seed=seed)
                recs.append(run_episode(cfg))
            succ = np.mean([r.success for r in recs])
            coll = np.mean([r.collision for r in recs])
            steps = np.mean([r.steps for r in recs])
            calls = np.mean([r.calls for r in recs])
            kb = np.mean([r.bytes_sent for r in recs]) / 1024.0
            shield = np.mean([r.shield_interventions for r in recs])
            lat = np.mean([r.latency_sum / max(r.calls, 1) for r in recs])
            all_lat = [x for r in recs for x in r.lat_list]
            lat95 = float(np.percentile(all_lat, 95)) if all_lat else 0.0
            stale = np.mean([r.stale_discard for r in recs])
            rows[(sc_name, m)] = dict(succ=succ, coll=coll, steps=steps,
                                      calls=calls, kb=kb, shield=shield,
                                      lat=lat, lat95=lat95, stale=stale)
            raw[sc_name][m] = recs
    return rows, raw


def main():
    t0 = time.time()
    episodes = 25
    rows, _ = evaluate(episodes_per_scenario=episodes)
    out = []
    out.append("=" * 78)
    out.append(f"CE-GeoFlex deployment benchmark | episodes/scenario={episodes} | T={T_MAX}")
    out.append("=" * 78)
    header = (f"{'scenario':<16}{'method':<20}{'succ':>7}{'coll':>7}{'steps':>7}"
              f"{'calls':>7}{'KB':>7}{'RTT':>6}{'p95':>6}{'shield':>7}{'stale':>6}")
    for sc in SCENARIOS:
        out.append("-" * 78)
        out.append(f"[{sc}]")
        out.append(header)
        for m in METHODS:
            r = rows[(sc, m)]
            out.append(f"{'':<16}{METHOD_NAMES[m]:<20}{r['succ']:>7.3f}{r['coll']:>7.3f}"
                       f"{r['steps']:>7.1f}{r['calls']:>7.2f}{r['kb']:>7.2f}"
                       f"{r['lat']:>6.2f}{r['lat95']:>6.2f}{r['shield']:>7.2f}{r['stale']:>6.2f}")
    # aggregate over scenarios
    out.append("-" * 78)
    out.append("AGGREGATE (mean over scenarios)")
    out.append(f"{'method':<22}{'succ':>7}{'coll':>7}{'steps':>7}{'calls':>7}{'KB':>7}{'RTT':>6}{'p95':>6}")
    for m in METHODS:
        vals = [rows[(sc, m)] for sc in SCENARIOS]
        out.append(f"{METHOD_NAMES[m]:<22}"
                   f"{np.mean([v['succ'] for v in vals]):>7.3f}"
                   f"{np.mean([v['coll'] for v in vals]):>7.3f}"
                   f"{np.mean([v['steps'] for v in vals]):>7.1f}"
                   f"{np.mean([v['calls'] for v in vals]):>7.2f}"
                   f"{np.mean([v['kb'] for v in vals]):>7.2f}"
                   f"{np.mean([v['lat'] for v in vals]):>6.2f}"
                   f"{np.mean([v['lat95'] for v in vals]):>6.2f}")
    out.append("-" * 78)
    out.append(f"elapsed {time.time() - t0:.2f}s")
    text = "\n".join(out)
    print(text)
    with open("/home/runner/work/xuen/xuen/workspace/ce_geoflex_r2_out.txt", "w") as f:
        f.write(text + "\n")


if __name__ == "__main__":
    main()
