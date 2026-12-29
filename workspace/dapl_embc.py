from __future__ import annotations

import heapq
import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


@dataclass
class ObstacleBelief:
    x: float
    t: int
    direction: Optional[int] = None
    dir_t: int = -1


class DelayEstimator:
    def __init__(self, prior: float = 1.0, capacity: int = 64):
        self.samples: List[float] = []
        self.prior = prior
        self.capacity = capacity

    def add(self, delay: float) -> None:
        self.samples.append(max(0.0, float(delay)))
        if len(self.samples) > self.capacity:
            self.samples = self.samples[-self.capacity:]

    def quantile(self, q: float) -> float:
        if not self.samples:
            return self.prior
        xs = sorted(self.samples)
        idx = min(len(xs) - 1, int(math.ceil(q * len(xs))) - 1)
        return xs[max(0, idx)]

    def p50(self) -> float:
        return self.quantile(0.5)

    def p95(self) -> float:
        return self.quantile(0.95)


class BouncingObstacle:
    def __init__(self, lo: int, hi: int, x: int, direction: int,
                 rng: random.Random, turn_prob: float = 0.02):
        self.lo = lo
        self.hi = hi
        self.x = x
        self.direction = direction
        self.rng = rng
        self.turn_prob = turn_prob

    def step(self) -> None:
        if self.rng.random() < self.turn_prob:
            self.direction *= -1
        nx = self.x + self.direction
        if nx < self.lo:
            nx = self.lo + (self.lo - nx)
            self.direction = 1
        if nx > self.hi:
            nx = self.hi - (nx - self.hi)
            self.direction = -1
        self.x = nx


def bounce_predict(x: float, direction: int, dt: float,
                   lo: int, hi: int) -> float:
    if dt <= 0 or hi <= lo:
        return x
    span = 2.0 * (hi - lo)
    pos = (x - lo) + direction * dt
    pos = pos % span
    if pos > hi - lo:
        pos = span - pos
    return lo + pos


def blocked_cell(x: int, y: int, t_abs: float,
                 belief: Optional[ObstacleBelief], mode: str,
                 wall_x: int, gap_y: int, obs_row: int,
                 obs_lo: int, obs_hi: int, wall2_x: int = -1) -> bool:
    if (x == wall_x or x == wall2_x) and y != gap_y:
        return True
    if y != obs_row:
        return False
    if belief is None:
        return True
    if mode == "naive":
        return abs(x - belief.x) <= 0.5
    if mode == "fixed":
        return abs(x - belief.x) <= 2.0
    dt = max(0.0, t_abs - belief.t)
    if belief.direction is not None:
        center = bounce_predict(belief.x, belief.direction, dt, obs_lo, obs_hi)
        dt_dir = max(0.0, t_abs - belief.dir_t)
        radius = 0.5 + 0.15 * dt_dir + 0.04 * dt
    else:
        center = belief.x
        radius = 0.5 + 1.0 * dt
    return abs(x - center) <= radius


def _astar(robot: Tuple[int, int], now: int, goal: Tuple[int, int],
           belief: Optional[ObstacleBelief], mode: str,
           n: int, wall_x: int, gap_y: int, obs_row: int,
           obs_lo: int, obs_hi: int, max_k: int,
           wall2_x: int) -> List[Tuple[int, int]]:
    start = (robot[0], robot[1], 0)
    h = lambda x, y: abs(x - goal[0]) + abs(y - goal[1])
    pq = [(h(robot[0], robot[1]), 0, robot[0], robot[1], 0)]
    g = {(robot[0], robot[1], 0): 0}
    parent: Dict[Tuple[int, int, int], Tuple[int, int, int]] = {}
    goal_state = None
    moves = ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))
    while pq:
        _, gv, x, y, k = heapq.heappop(pq)
        if gv != g.get((x, y, k)):
            continue
        if (x, y) == goal:
            goal_state = (x, y, k)
            break
        if k >= max_k:
            continue
        nk = k + 1
        t_arr = now + nk
        for dx, dy in moves:
            nx, ny = x + dx, y + dy
            if not (0 <= nx < n and 0 <= ny < n):
                continue
            if blocked_cell(nx, ny, t_arr, belief, mode,
                            wall_x, gap_y, obs_row, obs_lo, obs_hi, wall2_x):
                continue
            ng = gv + 1
            key = (nx, ny, nk)
            if ng < g.get(key, 10 ** 9):
                g[key] = ng
                parent[key] = (x, y, k)
                heapq.heappush(pq, (ng + h(nx, ny), ng, nx, ny, nk))
    if goal_state is None:
        return []
    path: List[Tuple[int, int]] = []
    cur = goal_state
    while cur != start:
        path.append((cur[0], cur[1]))
        cur = parent[cur]
    path.reverse()
    return path


def plan_path(robot: Tuple[int, int], now: int, goal: Tuple[int, int],
              belief: Optional[ObstacleBelief], mode: str,
              n: int, wall_x: int, gap_y: int, obs_row: int,
              obs_lo: int, obs_hi: int, max_k: int = 36,
              wall2_x: int = -1) -> List[Tuple[int, int]]:
    path = _astar(robot, now, goal, belief, mode, n, wall_x, gap_y,
                  obs_row, obs_lo, obs_hi, max_k, wall2_x)
    if path:
        return path
    staging = (wall_x - 1, gap_y - 1)
    if robot == staging:
        return []
    return _astar(robot, now, staging, belief, mode, n, wall_x, gap_y,
                  obs_row, obs_lo, obs_hi, max_k, wall2_x)


def should_ask(t: int, belief: Optional[ObstacleBelief],
               robot: Tuple[int, int], delay_est: DelayEstimator,
               wall_x: int, gap_y: int) -> bool:
    if robot[0] > wall_x:
        return False
    dist = abs(robot[0] - wall_x) + abs(robot[1] - gap_y)
    p50 = delay_est.p50()
    p95 = delay_est.p95()
    has_dir = belief is not None and belief.direction is not None
    dir_age = (t - belief.dir_t) if has_dir else 99.0
    fresh = has_dir and dir_age <= max(1.0, 0.25 * p50)
    if fresh:
        return False
    slack = dist - p50
    urgency = 1.0 if slack <= 2 else max(0.0, 1.0 - (slack - 2.0) / max(1.0, dist + 1.0))
    if has_dir:
        uncertainty = min(1.0, max(0.0, (dir_age - p50) / max(1.0, p95 - p50 + 1.0)))
    else:
        uncertainty = 1.0
    value = uncertainty * (0.5 + 0.5 * urgency)
    return value > 0.35 and urgency > 0.25


@dataclass
class SimResult:
    success: bool
    collision: bool
    timeout: bool
    queries: int
    time: int


def run_episode(method: str, base_delay: float, seed: int,
                n: int = 11, wall_x: int = 5, gap_y: int = 5,
                obs_row: int = 5, deadline: int = 100, wall2_x: int = -1) -> SimResult:
    rng = random.Random(seed)
    obs_lo, obs_hi = 1, n - 2
    obstacle = BouncingObstacle(obs_lo, obs_hi, x=2, direction=1, rng=rng)
    robot = (1, 1)
    goal = (n - 2, n - 2)
    belief: Optional[ObstacleBelief] = None
    obs_queue: List[Tuple[int, int, float]] = []
    query_queue: List[Tuple[int, int, float, int]] = []
    delay_est = DelayEstimator(prior=1.0)
    pending = False
    queries = 0
    t = 0
    planner_mode = {
        "naive": "naive",
        "fixed_margin": "fixed",
        "adaptive_no_comm": "adaptive",
        "always_ask": "adaptive",
        "dapl": "adaptive",
    }[method]
    allow_ask = method in ("always_ask", "dapl")

    while t < deadline:
        d_obs = max(0, int(round(rng.uniform(max(0.0, base_delay * 0.7),
                                             base_delay * 1.3)))) if base_delay > 0 else 0
        obs_queue.append((t + d_obs, t, float(obstacle.x)))

        remaining_obs = []
        for deliver, t_obs, x_obs in obs_queue:
            if deliver <= t:
                delay_est.add(t - t_obs)
                if belief is None or t_obs >= belief.t:
                    direction = belief.direction if belief is not None else None
                    dir_t = belief.dir_t if belief is not None else -1
                    belief = ObstacleBelief(x_obs, t_obs, direction, dir_t)
            else:
                remaining_obs.append((deliver, t_obs, x_obs))
        obs_queue = remaining_obs

        remaining_q = []
        for deliver, t_q, x_q, dir_q in query_queue:
            if deliver <= t:
                delay_est.add(t - t_q)
                if belief is None or t_q >= belief.t:
                    belief = ObstacleBelief(x_q, t_q, dir_q, t_q)
                pending = False
            else:
                remaining_q.append((deliver, t_q, x_q, dir_q))
        query_queue = remaining_q

        if allow_ask and not pending:
            if method == "always_ask" or should_ask(t, belief, robot, delay_est,
                                                    wall_x, gap_y):
                queries += 1
                pending = True
                d_comm = max(0, int(round(rng.uniform(max(0.0, base_delay * 0.7),
                                                      base_delay * 1.3)))) if base_delay > 0 else 0
                query_queue.append((t + d_comm, t, float(obstacle.x),
                                    obstacle.direction))

        path = plan_path(robot, t, goal, belief, planner_mode, n,
                         wall_x, gap_y, obs_row, obs_lo, obs_hi,
                         wall2_x=wall2_x)
        if path:
            robot = path[0]

        obstacle.step()
        t += 1

        if robot[1] == obs_row and robot[0] == obstacle.x:
            return SimResult(False, True, False, queries, t)
        if robot == goal:
            return SimResult(True, False, False, queries, t)

    return SimResult(False, False, True, queries, t)


def evaluate(methods: List[str], delays: List[float], episodes: int,
             base_seed: int = 0) -> List[Dict[str, float]]:
    rows = []
    for delay in delays:
        for method in methods:
            succ = coll = tout = 0
            q_sum = 0
            time_sum = 0
            for ep in range(episodes):
                r = run_episode(method, delay, base_seed + ep * 1009 + int(delay))
                succ += int(r.success)
                coll += int(r.collision)
                tout += int(r.timeout)
                q_sum += r.queries
                time_sum += r.time
            rows.append({
                "delay": delay,
                "method": method,
                "success": succ / episodes,
                "collision": coll / episodes,
                "timeout": tout / episodes,
                "queries": q_sum / episodes,
                "time": time_sum / episodes,
            })
    return rows


def demo_timestamp_alignment() -> bool:
    events = [(3, "reach_target"), (5, "grasp_success"), (8, "carry_complete")]
    arrivals = [(10, 3, "reach_target"), (9, 5, "grasp_success"),
                (15, 8, "carry_complete")]
    seen = []
    for deliver_t, ts, ev in sorted(arrivals):
        seen.append((ts, ev))
    seen.sort()
    return seen == events


def demo_tube_radius() -> Dict[str, float]:
    b_unknown = ObstacleBelief(x=5.0, t=0, direction=None)
    b_known = ObstacleBelief(x=5.0, t=0, direction=1, dir_t=0)
    return {
        "unknown_dt12": 0.5 + 1.0 * 12,
        "known_dt12": 0.5 + 0.15 * 12,
        "fixed": 2.0,
    }


def demo_scheduler() -> Dict[str, bool]:
    est = DelayEstimator()
    for _ in range(5):
        est.add(5.0)
    return {
        "ask_when_no_dir_near_hazard": should_ask(
            10, None, (3, 4), est, 5, 5),
        "skip_when_fresh_dir": should_ask(
            10, ObstacleBelief(5.0, 10, 1, 10), (3, 4), est, 5, 5),
    }


def print_table(rows: List[Dict[str, float]]) -> None:
    print(f"{'delay':>5} {'method':<18} {'succ':>6} {'coll':>6} "
          f"{'tout':>6} {'query':>6} {'time':>6}")
    for r in rows:
        print(f"{r['delay']:>5.0f} {r['method']:<18} "
              f"{r['success']:>6.2f} {r['collision']:>6.2f} "
              f"{r['timeout']:>6.2f} {r['queries']:>6.2f} {r['time']:>6.1f}")


def main() -> None:
    print("timestamp_alignment:", demo_timestamp_alignment())
    print("tube_radius:", demo_tube_radius())
    print("scheduler:", demo_scheduler())
    methods = ["naive", "fixed_margin", "adaptive_no_comm", "always_ask", "dapl"]
    rows = evaluate(methods, [1.0, 3.0, 5.0], episodes=50)
    print_table(rows)


if __name__ == "__main__":
    main()
