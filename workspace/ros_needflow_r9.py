#!/usr/bin/env python3
"""ROS-NeedFlow (RNF): 需求洞察驱动的 ROS 原生流匹配控制 (第 9 轮).

承接第 8 轮 Depth-Flow-Vocab (DFV)，引入灵感词「机器人操作系统」与「需求洞察」：
1. NeedInsightEngine       : 从弱指令/上下文/交互纠正中贝叶斯推断潜在需求
2. NeedDecisionPolicy      : 基于价值信息的主动澄清 (VOI) 与需求条件样式
3. ConditionalRectifiedFlow: 需求后验条件化 Rectified Flow，直路径 ODE 生成样式
4. A* clearance planner    : 需求条件样式 -> 安全间隙-速度-末端精度权衡路径
5. RosTimingModel          : 轻量 ROS 2 语义模拟 (QoS/事件触发/截止期/带宽)
6. NeedAwareController     : 需求-流策略-安全回退的端到端闭环
7. evaluate()              : 多基线 / 消融 / 延迟-带宽-需求满足评测

运行:
  PYTHONPATH=.pylibs python ros_needflow_r9.py
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import heapq
import math
import numpy as np

SEED = 20261230
DT = 0.01
MAX_SECONDS = 8.0
MAX_STEPS = int(MAX_SECONDS / DT)
BASE_SPEED = 0.40

PROFILES = ("SAFE", "FAST", "PRECISE")
IDEAL_VEC = np.array([
    [0.65, 0.22, 0.55],
    [1.25, 0.07, 0.85],
    [0.80, 0.12, 0.18],
], dtype=float)
DEFAULT_STYLE = np.array([0.92, 0.11, 0.50], dtype=float)
STYLE_SCALE = np.array([0.35, 0.09, 0.30], dtype=float)

FAST_BUDGET = 3.15
SAFE_CLEARANCE = 0.15
PRECISE_TERM_SPEED = 0.09
ARRIVAL_RADIUS = 0.02
CONTACT_TOL = 0.005

QUERY_DELAY = 0.15
QUERY_ACC = 0.80
INITIAL_ACC = 0.45
CORRECTION_ACC = 0.85

GRID_N = 41
GRID = np.linspace(0.0, 1.0, GRID_N)
GRID_STEP = 1.0 / (GRID_N - 1)


def sample_cue(true_idx: int, acc: float, rng: np.random.Generator) -> int:
    if rng.random() < acc:
        return true_idx
    other = [i for i in range(3) if i != true_idx]
    return int(other[int(rng.integers(0, len(other)))])


def style_cost(profile_idx: int, style: np.ndarray) -> float:
    diff = (np.asarray(style, dtype=float) - IDEAL_VEC[profile_idx]) / STYLE_SCALE
    return float(np.dot(diff, diff))


@dataclass
class MapSpec:
    start: np.ndarray
    goal: np.ndarray
    obstacles: List[Tuple[np.ndarray, float]]
    side_hint: float


def make_map(rng: np.random.Generator) -> MapSpec:
    start = np.array([0.10, 0.10]) + rng.uniform(-0.015, 0.015, 2)
    goal = np.array([0.90, 0.90]) + rng.uniform(-0.015, 0.015, 2)
    d = goal - start
    L = float(np.linalg.norm(d))
    u = d / L
    n = np.array([-u[1], u[0]])
    side = float(rng.choice([-1.0, 1.0]))
    center = 0.5 * (start + goal) + n * side * rng.uniform(0.025, 0.055)
    r1 = float(rng.uniform(0.085, 0.105))
    c2 = (0.5 * (start + goal)
          - n * side * rng.uniform(0.22, 0.30)
          + u * rng.uniform(-0.10, 0.10))
    r2 = float(rng.uniform(0.05, 0.075))
    return MapSpec(start=start, goal=goal,
                   obstacles=[(center, r1), (c2, r2)], side_hint=side)


def clearance_grid(mp: MapSpec) -> np.ndarray:
    X, Y = np.meshgrid(GRID, GRID, indexing="ij")
    pts = np.stack([X, Y], axis=-1)
    clr = np.full((GRID_N, GRID_N), 1e9)
    for c, r in mp.obstacles:
        clr = np.minimum(clr, np.linalg.norm(pts - c, axis=-1) - r)
    return clr


def plan_path(mp: MapSpec, style: np.ndarray, clr_grid: np.ndarray,
              start: Optional[np.ndarray] = None) -> np.ndarray:
    start_pt = mp.start if start is None else np.asarray(start, dtype=float)
    goal_pt = mp.goal

    def to_idx(pt: np.ndarray) -> Tuple[int, int]:
        return (int(round(pt[0] * (GRID_N - 1))),
                int(round(pt[1] * (GRID_N - 1))))

    s = to_idx(start_pt)
    g = to_idx(goal_pt)
    desired = float(style[1])
    blocked = clr_grid <= 0.02
    blocked[s] = False
    blocked[g] = False

    def heur(a: Tuple[int, int], b: Tuple[int, int]) -> float:
        dx = abs(a[0] - b[0])
        dy = abs(a[1] - b[1])
        return (max(dx, dy) + (math.sqrt(2.0) - 1.0) * min(dx, dy)) * GRID_STEP

    dirs = [(-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0),
            (-1, -1, math.sqrt(2.0)), (-1, 1, math.sqrt(2.0)),
            (1, -1, math.sqrt(2.0)), (1, 1, math.sqrt(2.0))]
    openh = [(heur(s, g), 0.0, s)]
    gscore = {s: 0.0}
    came: Dict[Tuple[int, int], Tuple[int, int]] = {}
    found = False
    while openh:
        _, gc, u = heapq.heappop(openh)
        if gc > gscore.get(u, 1e18) + 1e-12:
            continue
        if u == g:
            found = True
            break
        for dx, dy, dl in dirs:
            vx, vy = u[0] + dx, u[1] + dy
            if not (0 <= vx < GRID_N and 0 <= vy < GRID_N):
                continue
            v = (vx, vy)
            if blocked[v]:
                continue
            if dx != 0 and dy != 0:
                if blocked[(u[0] + dx, u[1])] or blocked[(u[0], u[1] + dy)]:
                    continue
            clr = clr_grid[v]
            pen = 0.0
            if clr < desired:
                pen = 45.0 * ((desired - clr) / max(desired, 0.03)) ** 2
            ng = gc + dl * GRID_STEP * (1.0 + pen)
            if ng < gscore.get(v, 1e18) - 1e-12:
                gscore[v] = ng
                came[v] = u
                heapq.heappush(openh, (ng + heur(v, g), ng, v))
    if not found:
        return np.array([start_pt, goal_pt])
    path = [g]
    u = g
    while u != s:
        u = came[u]
        path.append(u)
    path.reverse()
    pts = [start_pt] + [np.array([GRID[i], GRID[j]]) for i, j in path] + [goal_pt]
    out: List[np.ndarray] = []
    for pt in pts:
        if not out or float(np.linalg.norm(pt - out[-1])) > 1e-9:
            out.append(pt)
    return np.array(out)


@dataclass
class NeedInsightEngine:
    p: np.ndarray = field(default_factory=lambda: np.ones(3) / 3.0)
    n_updates: int = 0

    def update(self, cue_idx: int, acc: float) -> None:
        lik = np.full(3, (1.0 - acc) / 2.0)
        lik[cue_idx] = acc
        self.p = self.p * lik
        self.p = self.p / max(self.p.sum(), 1e-12)
        self.n_updates += 1

    def entropy(self) -> float:
        p = np.clip(self.p, 1e-12, 1.0)
        return float(-np.sum(p * np.log(p)))

    def kl_since(self, q: np.ndarray) -> float:
        p = np.clip(self.p, 1e-12, 1.0)
        q = np.clip(q, 1e-12, 1.0)
        return float(np.sum(p * np.log(p / q)))


def cost_matrix() -> np.ndarray:
    actions = np.vstack([IDEAL_VEC, DEFAULT_STYLE[None, :]])
    C = np.zeros((3, len(actions)))
    for i in range(3):
        for j in range(len(actions)):
            C[i, j] = style_cost(i, actions[j])
    return C


COST_MATRIX = cost_matrix()


def expected_bayes_cost(p: np.ndarray) -> float:
    return float(np.min(p @ COST_MATRIX))


def value_of_information(p: np.ndarray, query_acc: float = QUERY_ACC) -> float:
    base = expected_bayes_cost(p)
    exp_after = 0.0
    for o in range(3):
        lik = np.full(3, (1.0 - query_acc) / 2.0)
        lik[o] = query_acc
        po = float(np.dot(p, lik))
        if po < 1e-12:
            continue
        p_new = p * lik / po
        exp_after += po * expected_bayes_cost(p_new)
    return base - exp_after


class NeedDecisionPolicy:
    def __init__(self, query_cost: float = 0.45, entropy_thresh: float = 0.60,
                 max_queries: int = 2, cooldown: float = 0.12):
        self.query_cost = query_cost
        self.entropy_thresh = entropy_thresh
        self.max_queries = max_queries
        self.cooldown = cooldown

    def should_query(self, p: np.ndarray, n_queries: int, last_query: float,
                     now: float) -> bool:
        if n_queries >= self.max_queries:
            return False
        if now - last_query < self.cooldown:
            return False
        ent = float(-np.sum(np.clip(p, 1e-12, 1) * np.log(np.clip(p, 1e-12, 1))))
        if ent < self.entropy_thresh:
            return False
        return value_of_information(p) > self.query_cost


class ConditionalRectifiedFlow:
    def __init__(self, noise_std: float = 0.01, sharpness: float = 2.5):
        self.Y = IDEAL_VEC.copy()
        self.sigma = noise_std
        self.beta = sharpness

    def target(self, posterior: np.ndarray) -> np.ndarray:
        w = np.power(np.clip(posterior, 1e-9, None), self.beta)
        w = w / w.sum()
        return w @ self.Y

    def velocity(self, x: np.ndarray, t: float, mu: np.ndarray) -> np.ndarray:
        denom = 1.0 - t + t * self.sigma
        return mu + (self.sigma - 1.0) * (x - t * mu) / max(denom, 1e-12)

    def sample(self, posterior: np.ndarray, x0: np.ndarray,
               steps: int = 10, method: str = "rk4") -> np.ndarray:
        mu = self.target(posterior)
        x = np.asarray(x0, dtype=float).copy()
        if steps <= 1 or method == "euler1":
            return x + self.velocity(x, 0.0, mu)
        h = 1.0 / steps
        for i in range(steps):
            t = i * h
            if method == "rk4":
                k1 = self.velocity(x, t, mu)
                k2 = self.velocity(x + 0.5 * h * k1, t + 0.5 * h, mu)
                k3 = self.velocity(x + 0.5 * h * k2, t + 0.5 * h, mu)
                k4 = self.velocity(x + h * k3, t + h, mu)
                x = x + (h / 6.0) * (k1 + 2 * k2 + 2 * k3 + k4)
            else:
                x = x + h * self.velocity(x, t, mu)
        return x


@dataclass
class Episodes:
    map: MapSpec
    true_idx: int
    cue0: int
    query_cue: int
    clr_grid: np.ndarray


def build_episodes(n: int = 80) -> List[Episodes]:
    rng_map = np.random.default_rng(SEED)
    rng_need = np.random.default_rng(SEED + 1)
    eps: List[Episodes] = []
    for _ in range(n):
        mp = make_map(rng_map)
        true_idx = int(rng_need.integers(0, 3))
        cue0 = sample_cue(true_idx, INITIAL_ACC, rng_need)
        query_cue = sample_cue(true_idx, QUERY_ACC, rng_need)
        eps.append(Episodes(mp, true_idx, cue0, query_cue, clearance_grid(mp)))
    return eps


@dataclass
class RolloutResult:
    arrived: bool
    collision: bool
    arrival_time: float
    terminal_speed: float
    min_clearance: float
    queries: int
    explained_events: int
    trajectory: np.ndarray


def satisfies(profile_idx: int, res: RolloutResult) -> bool:
    if not res.arrived or res.collision:
        return False
    if profile_idx == 0:
        return (res.min_clearance >= SAFE_CLEARANCE
                and res.arrival_time <= MAX_SECONDS - 0.5)
    if profile_idx == 1:
        return res.arrival_time <= FAST_BUDGET
    return (res.terminal_speed <= PRECISE_TERM_SPEED
            and res.arrival_time <= MAX_SECONDS - 0.5)


def run_rollout(ep: Episodes, cfg: Dict, flow: ConditionalRectifiedFlow,
                rng: np.random.Generator) -> Tuple[RolloutResult, List[float]]:
    mp = ep.map
    true_idx = ep.true_idx
    need_on = cfg["need"]
    clarify_on = cfg["clarify"]
    policy = NeedDecisionPolicy()
    est = NeedInsightEngine()
    style = DEFAULT_STYLE.copy()
    events: List[float] = []
    queries = 0
    freeze_until = 0.0
    last_query = -10.0
    last_correction = -10.0
    x0 = rng.normal(size=3)

    if need_on:
        est.update(ep.cue0, INITIAL_ACC)
        events.append(0.0)
        if clarify_on and policy.should_query(est.p, queries, last_query, 0.0):
            queries += 1
            last_query = 0.0
            freeze_until = QUERY_DELAY
            est.update(ep.query_cue, QUERY_ACC)
            events.append(QUERY_DELAY)
        style = flow.sample(est.p, x0, steps=10, method="rk4")

    p = mp.start.copy()
    vel = np.zeros(2)
    path = plan_path(mp, style, ep.clr_grid)
    wp_idx = 1
    min_clr = float("inf")
    arrived = False
    collision = False
    arrival_time = MAX_SECONDS
    terminal_speed = 0.0
    traj: List[np.ndarray] = []

    for step in range(MAX_STEPS):
        t = step * DT
        if arrived or collision:
            break
        if need_on and clarify_on and t >= freeze_until - 1e-12:
            if policy.should_query(est.p, queries, last_query, t):
                queries += 1
                last_query = t
                freeze_until = t + QUERY_DELAY
                if queries == 1:
                    cue = ep.query_cue
                else:
                    cue = sample_cue(true_idx, QUERY_ACC, rng)
                est.update(cue, QUERY_ACC)
                events.append(t + QUERY_DELAY)
                style = flow.sample(est.p, x0, steps=10, method="rk4")
                path = plan_path(mp, style, ep.clr_grid, start=p)
                wp_idx = 1
        if t < freeze_until - 1e-12:
            traj.append(p.copy())
            continue

        if need_on:
            misalign = style_cost(true_idx, style)
            if (misalign > 0.5 and t - last_correction > 0.15
                    and rng.random() < 0.45 * DT):
                cue = sample_cue(true_idx, CORRECTION_ACC, rng)
                est.update(cue, CORRECTION_ACC)
                events.append(t)
                last_correction = t
                style = flow.sample(est.p, x0, steps=10, method="rk4")
                path = plan_path(mp, style, ep.clr_grid, start=p)
                wp_idx = 1

        while wp_idx < len(path) - 1 and float(np.linalg.norm(path[wp_idx] - p)) <= 0.015:
            wp_idx += 1
        target = path[wp_idx]
        to_target = target - p
        d_t = float(np.linalg.norm(to_target))
        vdir = to_target / d_t if d_t > 1e-9 else np.zeros(2)
        dist_goal = float(np.linalg.norm(mp.goal - p))
        base = BASE_SPEED * float(style[0])
        term_cap = 0.262 * float(style[2])
        v_mag = min(base, term_cap + (base - term_cap) * min(1.0, dist_goal / 0.18))
        v_mag = min(v_mag, dist_goal / DT)
        v_des = vdir * v_mag
        vel = vel + 0.35 * (v_des - vel)
        p = p + vel * DT
        traj.append(p.copy())

        clr = min(float(np.linalg.norm(p - c)) - r for c, r in mp.obstacles)
        min_clr = min(min_clr, clr)
        if clr < -CONTACT_TOL:
            collision = True
            break
        dist_goal = float(np.linalg.norm(mp.goal - p))
        if dist_goal <= ARRIVAL_RADIUS:
            arrived = True
            arrival_time = t + DT
            terminal_speed = float(np.linalg.norm(vel))
            break

    res = RolloutResult(
        arrived=arrived,
        collision=collision,
        arrival_time=arrival_time,
        terminal_speed=terminal_speed,
        min_clearance=min_clr if min_clr != float("inf") else -1.0,
        queries=queries,
        explained_events=len(events),
        trajectory=np.array(traj) if traj else np.zeros((1, 2)),
    )
    return res, events


def ros_timing_metrics(events: List[float], duration: float, cfg: Dict,
                       rng: np.random.Generator) -> Dict[str, float]:
    event_on = cfg["event"]
    anytime = cfg["anytime"]
    deadline_ms = 25.0
    transport_ms = 1.5
    clutter_prob = 0.30

    if event_on:
        topo_kbps = 0.9 * 30.0
        plan_hz = max(1.0, len(events) / max(duration, 1e-3))
        plan_kbps = plan_hz * 192.0 / 1024.0
        need_kbps = max(1.0, len(events) / max(duration, 1e-3)) * 96.0 / 1024.0
    else:
        topo_kbps = 6.0 * 30.0
        plan_kbps = 30.0 * 192.0 / 1024.0
        need_kbps = 30.0 * 96.0 / 1024.0
    control_kbps = 100.0 * 32.0 / 1024.0
    bandwidth_kbps = topo_kbps + plan_kbps + need_kbps + control_kbps

    latencies = []
    misses = 0
    for te in events:
        if event_on:
            sched = te
        else:
            T = 1.0 / 30.0
            sched = math.ceil(te / T - 1e-9) * T
        wait_ms = max(0.0, sched - te) * 1000.0
        clutter = rng.random() < clutter_prob
        est_full = 12.0 + (12.0 if clutter else 0.0)
        remaining_ms = deadline_ms - wait_ms
        use_fast = anytime and (est_full + transport_ms > remaining_ms)
        if use_fast:
            solve_ms = 2.2 + abs(float(rng.normal(0.0, 0.4)))
        else:
            jitter = float(rng.normal(0.0, 2.0))
            spike = float(rng.uniform(5.0, 15.0)) if clutter else 0.0
            solve_ms = max(3.0, 12.0 + jitter + spike)
        lat = wait_ms + solve_ms + transport_ms
        latencies.append(lat)
        if lat > deadline_ms:
            misses += 1
    return {
        "bandwidth_kbps": bandwidth_kbps,
        "mean_latency_ms": float(np.mean(latencies)) if latencies else 0.0,
        "deadline_miss_rate": misses / max(1, len(latencies)),
        "n_events": len(latencies),
    }


def evaluate_variant(episodes: List[Episodes], cfg: Dict,
                     flow: ConditionalRectifiedFlow) -> Dict:
    n_succ = 0
    n_task = 0
    queries = 0
    latency_rows = []
    miss_rows = []
    kbps_rows = []
    by_profile = [0, 0, 0]
    by_profile_n = [0, 0, 0]
    for i, ep in enumerate(episodes):
        rng = np.random.default_rng(SEED + 7919 * (i + 1))
        res, events = run_rollout(ep, cfg, flow, rng)
        sat = satisfies(ep.true_idx, res)
        n_succ += int(sat)
        by_profile[ep.true_idx] += int(sat)
        by_profile_n[ep.true_idx] += 1
        n_task += int(res.arrived and not res.collision)
        queries += res.queries
        duration = res.arrival_time if res.arrived else MAX_SECONDS
        if cfg["need"]:
            timing_events = events
        elif cfg["event"]:
            timing_events = [0.0] + [0.5 * k for k in range(1, int(duration / 0.5) + 1)]
        else:
            timing_events = [k / 30.0 for k in range(int(duration * 30) + 1)]
        tm = ros_timing_metrics(timing_events, max(duration, 0.5), cfg, rng)
        latency_rows.append(tm["mean_latency_ms"])
        miss_rows.append(tm["deadline_miss_rate"])
        kbps_rows.append(tm["bandwidth_kbps"])
    n = len(episodes)
    return {
        "need_sat": n_succ / n,
        "task_succ": n_task / n,
        "queries": queries / n,
        "latency_ms": float(np.mean(latency_rows)),
        "miss_rate": float(np.mean(miss_rows)),
        "bandwidth_kbps": float(np.mean(kbps_rows)),
        "by_profile": [by_profile[k] / max(1, by_profile_n[k]) for k in range(3)],
    }


def evaluate(flow: ConditionalRectifiedFlow,
             episodes: List[Episodes]) -> List[Tuple[str, Dict]]:
    variants = [
        ("B1 DFV-R8 naive ROS", {"need": False, "clarify": False, "event": False, "anytime": False}),
        ("B2 ROS-only (no need)", {"need": False, "clarify": False, "event": True, "anytime": True}),
        ("B3 NIE periodic (no clarify)", {"need": True, "clarify": False, "event": False, "anytime": False}),
        ("B4 RNF w/o clarify", {"need": True, "clarify": False, "event": True, "anytime": True}),
        ("B5 RNF w/o anytime", {"need": True, "clarify": True, "event": True, "anytime": False}),
        ("B6 RNF full", {"need": True, "clarify": True, "event": True, "anytime": True}),
    ]
    return [(name, evaluate_variant(episodes, cfg, flow)) for name, cfg in variants]


def evaluate_oracle(episodes: List[Episodes],
                    flow: ConditionalRectifiedFlow) -> Dict:
    n_succ = 0
    n_task = 0
    by_profile = [0, 0, 0]
    by_profile_n = [0, 0, 0]
    for ep in episodes:
        style = flow.sample(np.eye(3)[ep.true_idx], np.zeros(3), steps=10)
        p = ep.map.start.copy()
        vel = np.zeros(2)
        path = plan_path(ep.map, style, ep.clr_grid)
        wp_idx = 1
        min_clr = float("inf")
        arrived = False
        collision = False
        arrival_time = MAX_SECONDS
        terminal_speed = 0.0
        for step in range(MAX_STEPS):
            t = step * DT
            while wp_idx < len(path) - 1 and float(np.linalg.norm(path[wp_idx] - p)) <= 0.015:
                wp_idx += 1
            target = path[wp_idx]
            to_target = target - p
            d_t = float(np.linalg.norm(to_target))
            vdir = to_target / d_t if d_t > 1e-9 else np.zeros(2)
            dist_goal = float(np.linalg.norm(ep.map.goal - p))
            base = BASE_SPEED * float(style[0])
            term_cap = 0.262 * float(style[2])
            v_mag = min(base, term_cap + (base - term_cap) * min(1.0, dist_goal / 0.18))
            v_mag = min(v_mag, dist_goal / DT)
            vel = vel + 0.35 * (vdir * v_mag - vel)
            p = p + vel * DT
            clr = min(float(np.linalg.norm(p - c)) - r for c, r in ep.map.obstacles)
            min_clr = min(min_clr, clr)
            if clr < -CONTACT_TOL:
                collision = True
                break
            if float(np.linalg.norm(ep.map.goal - p)) <= ARRIVAL_RADIUS:
                arrived = True
                arrival_time = t + DT
                terminal_speed = float(np.linalg.norm(vel))
                break
        res = RolloutResult(arrived, collision, arrival_time, terminal_speed,
                            min_clr, 0, 0, np.zeros((1, 2)))
        sat = satisfies(ep.true_idx, res)
        n_succ += int(sat)
        by_profile[ep.true_idx] += int(sat)
        by_profile_n[ep.true_idx] += 1
        n_task += int(arrived and not collision)
    n = len(episodes)
    return {
        "need_sat": n_succ / n,
        "task_succ": n_task / n,
        "by_profile": [by_profile[k] / max(1, by_profile_n[k]) for k in range(3)],
    }


def main() -> None:
    flow = ConditionalRectifiedFlow()
    episodes = build_episodes(80)
    oracle = evaluate_oracle(episodes, flow)
    rows = evaluate(flow, episodes)
    print("=" * 78)
    print("ROS-NeedFlow (RNF, Round 9): Need-Insight x ROS Event-Triggered Flow")
    print("=" * 78)
    print(f"Episodes: {len(episodes)} | Profiles: {PROFILES} | Horizon: {MAX_SECONDS}s @100Hz")
    print()
    print(f"{'Variant':32s} {'NeedSat':>8s} {'TaskSucc':>9s} {'Clarify':>8s} "
          f"{'Latency':>8s} {'Miss%':>7s} {'KB/s':>8s}")
    print("-" * 78)
    print(f"{'Known-need oracle':32s} {oracle['need_sat']:8.3f} "
          f"{oracle['task_succ']:9.3f} {'-':>8s} {'-':>8s} {'-':>7s} {'-':>8s}")
    for name, r in rows:
        print(f"{name:32s} {r['need_sat']:8.3f} {r['task_succ']:9.3f} "
              f"{r['queries']:8.2f} {r['latency_ms']:8.2f} "
              f"{100*r['miss_rate']:7.2f} {r['bandwidth_kbps']:8.2f}")
    print()
    print(f"{'Per-profile satisfaction':32s} {'SAFE':>8s} {'FAST':>8s} {'PRECISE':>8s}")
    print("-" * 60)
    print(f"{'Known-need oracle':32s} " + " ".join(f"{x:8.3f}" for x in oracle["by_profile"]))
    for name, r in rows:
        print(f"{name:32s} " + " ".join(f"{x:8.3f}" for x in r["by_profile"]))
    print()
    print("[Flow solver diagnostics]")
    p = np.array([0.6, 0.25, 0.15])
    x0 = np.array([0.7, -0.4, 0.2])
    s_rk4 = flow.sample(p, x0, steps=10, method="rk4")
    s_e1 = flow.sample(p, x0, steps=1, method="euler1")
    print(f"  RK4(H=10) vs Euler1 endpoint max|diff| = {np.max(np.abs(s_rk4-s_e1)):.2e}")
    print(f"  target style (posterior {np.round(p,2)}) = {np.round(flow.target(p),3)}")
    print(f"  model latency: RK4(H=10)=12ms, 1-step fallback=2.2ms (transport 1.5ms)")


if __name__ == "__main__":
    main()
