"""CCMR-EMBC: Collision-Certified Multi-Robot Embodied Behavioral Controller.

Self-contained stdlib-only reference implementation + synthetic self-checks:
  1. exact continuous collision detection between two piecewise-linear disk
     trajectories (relative-motion quadratic minimization),
  2. latency/affect-inflated spatio-temporal collision certificates (STCC),
  3. prioritized conflict resolution with start-time yielding,
  4. wait-for deadlock cycle detection and preemption,
  5. greedy auction task allocation with FTO material filtering vs. exhaustive
     assignment on random instances,
  6. Monte-Carlo crossing scenarios comparing independent execution vs. CCMR.
"""

from __future__ import annotations

import itertools
import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

Point = Tuple[float, float]

AFFECT_MARGIN = {"calm": 0.05, "anxious": 0.18, "excited": 0.08, "fatigued": 0.12}
AFFECT_SPEED = {"calm": 1.0, "anxious": 0.55, "excited": 1.1, "fatigued": 0.7}


def uncertainty(latency: float, v_max: float = 1.5, a_max: float = 2.0) -> float:
    """u_pred(L) = min(0.5, v_max*L + 0.5*a_max*L^2): reachable deviation tube."""
    return min(0.5, v_max * latency + 0.5 * a_max * latency * latency)


def required_margin(affect: str, latency: float, kappa: float = 0.5) -> float:
    return AFFECT_MARGIN.get(affect, 0.05) + kappa * uncertainty(latency)


def seg_seg_distance(p0: Point, p1: Point, q0: Point, q1: Point) -> float:
    """Minimum Euclidean distance between two 2-D line segments."""
    def pt_seg(p: Point, a: Point, b: Point) -> float:
        ax, ay = a
        bx, by = b
        px, py = p
        dx, dy = bx - ax, by - ay
        denom = dx * dx + dy * dy
        if denom <= 1e-12:
            return math.hypot(px - ax, py - ay)
        u = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / denom))
        return math.hypot(px - (ax + u * dx), py - (ay + u * dy))

    def orient(a: Point, b: Point, c: Point) -> float:
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    o1, o2 = orient(p0, p1, q0), orient(p0, p1, q1)
    o3, o4 = orient(q0, q1, p0), orient(q0, q1, p1)
    if (o1 * o2 < 0.0) and (o3 * o4 < 0.0):
        return 0.0
    return min(pt_seg(p0, q0, q1), pt_seg(p1, q0, q1),
               pt_seg(q0, p0, p1), pt_seg(q1, p0, p1))


@dataclass
class RobotSpec:
    rid: str
    radius: float = 0.4
    speed: float = 1.0
    affect: str = "calm"
    latency: float = 0.02
    capability: frozenset = frozenset({"grasp", "carry", "place"})
    deadline: float = 30.0


@dataclass
class Trajectory:
    rid: str
    path: List[Point]
    speed: float
    radius: float = 0.4
    affect: str = "calm"
    latency: float = 0.02
    start_time: float = 0.0
    priority: float = 1.0
    deadline: float = 30.0
    segments: List[Tuple[float, float, Point, Point]] = field(default_factory=list)

    def __post_init__(self) -> None:
        self._rebuild()

    def _rebuild(self) -> None:
        segs: List[Tuple[float, float, Point, Point]] = []
        t = self.start_time
        if len(self.path) == 1:
            segs.append((t, t + 1e-9, self.path[0], self.path[0]))
        for a, b in zip(self.path, self.path[1:]):
            d = math.hypot(b[0] - a[0], b[1] - a[1])
            dur = d / max(self.speed, 1e-9)
            segs.append((t, t + dur, a, b))
            t += dur
        self.segments = segs

    @property
    def start(self) -> float:
        return self.segments[0][0]

    @property
    def end(self) -> float:
        return self.segments[-1][1]

    @property
    def length(self) -> float:
        return sum(math.hypot(b[0] - a[0], b[1] - a[1])
                   for a, b in zip(self.path, self.path[1:]))

    def delay(self, dt: float) -> "Trajectory":
        if dt <= 0.0:
            return self
        return Trajectory(self.rid, self.path, self.speed, self.radius,
                          self.affect, self.latency, self.start_time + dt,
                          self.priority, self.deadline)

    def position(self, t: float) -> Point:
        if t <= self.segments[0][0]:
            return self.segments[0][2]
        if t >= self.segments[-1][1]:
            return self.segments[-1][3]
        for ta, tb, pa, pb in self.segments:
            if ta <= t <= tb:
                if tb - ta <= 1e-12:
                    return pa
                u = (t - ta) / (tb - ta)
                return (pa[0] + u * (pb[0] - pa[0]),
                        pa[1] + u * (pb[1] - pa[1]))
        return self.segments[-1][3]


def pair_clearance(a: Trajectory, b: Trajectory,
                   inflate: bool = True) -> Tuple[float, float, float]:
    """Returns (certified_clearance, witness_time, raw_surface_clearance).

    Exact minimization over every overlapping pair of linear segments:
    relative position r(s)=r0+vr*s is quadratic in s, so the closest approach
    on the overlap interval has a closed form. Raw clearance subtracts only
    the two physical radii; certified clearance additionally subtracts the
    latency uncertainty tubes and affect margins (sound conservative bound).
    """
    eps_a = uncertainty(a.latency) if inflate else 0.0
    eps_b = uncertainty(b.latency) if inflate else 0.0
    mar_a = required_margin(a.affect, a.latency) if inflate else 0.0
    mar_b = required_margin(b.affect, b.latency) if inflate else 0.0
    extra = eps_a + eps_b + mar_a + mar_b

    best_cert = float("inf")
    best_raw = float("inf")
    best_t = 0.0
    for ta0, ta1, pa0, pa1 in a.segments:
        for tb0, tb1, pb0, pb1 in b.segments:
            lo, hi = max(ta0, tb0), min(ta1, tb1)
            if lo > hi:
                continue
            da = max(ta1 - ta0, 1e-12)
            db = max(tb1 - tb0, 1e-12)
            vax, vay = (pa1[0] - pa0[0]) / da, (pa1[1] - pa0[1]) / da
            vbx, vby = (pb1[0] - pb0[0]) / db, (pb1[1] - pb0[1]) / db
            # positions at lo
            ua = (lo - ta0) / da
            ub = (lo - tb0) / db
            ax = pa0[0] + ua * (pa1[0] - pa0[0])
            ay = pa0[1] + ua * (pa1[1] - pa0[1])
            bx = pb0[0] + ub * (pb1[0] - pb0[0])
            by = pb0[1] + ub * (pb1[1] - pb0[1])
            rx, ry = ax - bx, ay - by
            vx, vy = vax - vbx, vay - vby
            span = hi - lo
            vv = vx * vx + vy * vy
            if vv > 1e-15:
                s = max(0.0, min(span, -(rx * vx + ry * vy) / vv))
            else:
                s = 0.0
            dist = math.hypot(rx + vx * s, ry + vy * s)
            tstar = lo + s
            raw = dist - (a.radius + b.radius)
            cert = raw - extra
            if cert < best_cert:
                best_cert, best_t = cert, tstar
            if raw < best_raw:
                best_raw = raw
    return best_cert, best_t, best_raw


@dataclass
class Certificate:
    a: str
    b: str
    certified_clearance: float
    raw_clearance: float
    witness_time: float

    @property
    def safe(self) -> bool:
        return self.certified_clearance >= 0.0


class CollisionDetector:
    def __init__(self, inflate: bool = True):
        self.inflate = inflate
        self.checks = 0

    def check(self, a: Trajectory, b: Trajectory) -> Certificate:
        self.checks += 1
        cert, t, raw = pair_clearance(a, b, inflate=self.inflate)
        return Certificate(a.rid, b.rid, cert, raw, t)

    def conflict_graph(self, trajs: Sequence[Trajectory]) -> Dict[str, List[Certificate]]:
        edges: Dict[str, List[Certificate]] = {tr.rid: [] for tr in trajs}
        for a, b in itertools.combinations(trajs, 2):
            c = self.check(a, b)
            if not c.safe:
                edges[a.rid].append(c)
                edges[b.rid].append(c)
        return edges


class Coordinator:
    """Prioritized spacetime coordination: higher priority plans first; lower
    priority robots yield by delaying their chunk start until the STCC against
    all already-certified robots is valid for the whole overlap."""

    def __init__(self, inflate: bool = True, delay_step: float = 0.1,
                 max_delay: float = 60.0):
        self.detector = CollisionDetector(inflate=inflate)
        self.delay_step = delay_step
        self.max_delay = max_delay
        self.delays: Dict[str, float] = {}
        self.conflicts_seen = 0

    def coordinate(self, trajs: Sequence[Trajectory]) -> List[Trajectory]:
        order = sorted(trajs, key=lambda t: (-t.priority, t.rid))
        accepted: List[Trajectory] = []
        self.delays = {}
        for tr in order:
            cur = tr
            waited = 0.0
            while waited <= self.max_delay:
                conflict = False
                for prev in accepted:
                    c = self.detector.check(cur, prev)
                    if not c.safe:
                        conflict = True
                        self.conflicts_seen += 1
                        break
                if not conflict:
                    break
                cur = cur.delay(self.delay_step)
                waited += self.delay_step
            self.delays[tr.rid] = waited
            accepted.append(cur)
        accepted.sort(key=lambda t: t.rid)
        return accepted


# ------------------- deadlock detection / resolution -------------------

def detect_cycle(wait_for: Dict[str, List[str]]) -> Optional[List[str]]:
    """Return a cycle in the wait-for graph (i waits for j), or None."""
    WHITE, GRAY, BLACK = 0, 1, 2
    color = {n: WHITE for n in wait_for}
    stack: List[str] = []

    def dfs(u: str) -> Optional[List[str]]:
        color[u] = GRAY
        stack.append(u)
        for v in wait_for.get(u, []):
            color.setdefault(v, WHITE)
            if color[v] == GRAY:
                idx = stack.index(v)
                return stack[idx:] + [v]
            if color[v] == WHITE:
                cyc = dfs(v)
                if cyc:
                    return cyc
        stack.pop()
        color[u] = BLACK
        return None

    for n in list(wait_for):
        if color.get(n, WHITE) == WHITE:
            cyc = dfs(n)
            if cyc:
                return cyc
    return None


class DeadlockResolver:
    """Naive hold-and-wait can deadlock; detect cycle and preempt the lowest
    priority robot in the cycle (release its held resources, replay after)."""

    def __init__(self):
        self.preemptions = 0
        self.detected_cycles = 0

    def resolve(self, wait_for: Dict[str, List[str]],
                priorities: Dict[str, float]) -> Tuple[bool, Optional[str], List[str]]:
        cyc = detect_cycle(wait_for)
        if not cyc:
            return False, None, []
        self.detected_cycles += 1
        nodes = list(dict.fromkeys(cyc))
        victim = min(nodes, key=lambda n: (priorities.get(n, 1.0), n))
        self.preemptions += 1
        return True, victim, nodes


def simulate_resource_acquire(order_a: List[str], order_b: List[str],
                              resolver: Optional[DeadlockResolver] = None) -> Dict[str, str]:
    """Two robots acquire resources sequentially and hold them until completion.
    Conflicting acquisition orders create a wait-for cycle (classic deadlock);
    with a resolver, the lowest-priority robot is preempted, releases its held
    resources, and replays after the other completes."""
    pending = {"A": list(order_a), "B": list(order_b)}
    held = {"A": set(), "B": set()}
    done = {"A": False, "B": False}
    status = {"outcome": "running", "victim": "-", "cycle": "-"}
    priorities = {"A": 2.0, "B": 1.0}
    preempt_used = False

    def step(me: str, other: str) -> bool:
        if done[me] or not pending[me]:
            return False
        res = pending[me][0]
        if str(res).startswith("WAIT_"):
            return False
        if res in held[other]:
            return False
        held[me].add(res)
        pending[me].pop(0)
        if not pending[me]:
            done[me] = True
            status.setdefault("completion_order", "")
            status["completion_order"] += me
            held[me].clear()
        return True

    for _ in range(32):
        _release_wait_markers(pending, held, done)
        if done["A"] and done["B"]:
            status["outcome"] = "completed"
            return status
        progressed = False
        progressed |= step("A", "B")
        progressed |= step("B", "A")
        if progressed:
            continue
        if done["A"] or done["B"]:
            continue
        wait = {}
        if pending["A"] and pending["A"][0] in held["B"]:
            wait["A"] = ["B"]
        if pending["B"] and pending["B"][0] in held["A"]:
            wait["B"] = ["A"]
        if resolver is not None and len(wait) == 2 and not preempt_used:
            blocked, victim, nodes = resolver.resolve(wait, priorities)
            if blocked:
                preempt_used = True
                status["victim"] = victim
                status["cycle"] = "->".join(nodes)
                other = "B" if victim == "A" else "A"
                pending[victim] = list(order_a if victim == "A" else order_b)
                held[victim].clear()
                # victim waits while the other finishes, then replays (backoff)
                pending[victim] = [f"WAIT_{other}"] + pending[victim]
                continue
        if wait:
            status["outcome"] = "deadlock"
            status["cycle"] = "->".join(list(wait) + [list(wait)[0]])
            return status
        return status
    return status


def _release_wait_markers(pending: Dict[str, List[str]], held: Dict[str, set],
                          done: Dict[str, bool]) -> None:
    for me in ("A", "B"):
        while pending[me] and str(pending[me][0]).startswith("WAIT_"):
            other = pending[me][0].split("_", 1)[1]
            if done[other]:
                pending[me].pop(0)
            else:
                break


# ------------------- task allocation with FTO filtering -------------------

@dataclass
class Task:
    tid: str
    pos: Point
    need: str
    materials: List[Tuple[str, bool]]  # (name, fto)
    deadline: float = 40.0


def _route_time(start: Point, tasks: List[Task], speed: float) -> float:
    t = 0.0
    cur = start
    for task in tasks:
        t += math.hypot(task.pos[0] - cur[0], task.pos[1] - cur[1]) / speed
        cur = task.pos
    return t


def _insertion_cost(base: Point, route: List[Task], task: Task,
                    speed: float) -> float:
    """Best marginal route time of inserting a task anywhere in the route."""
    seq = [base] + [t.pos for t in route] + [base]
    best = float("inf")
    for i in range(len(route) + 1):
        prev = base if i == 0 else route[i - 1].pos
        nxt = base if i == len(route) else route[i].pos
        old = math.hypot(nxt[0] - prev[0], nxt[1] - prev[1]) / speed
        new = (math.hypot(task.pos[0] - prev[0], task.pos[1] - prev[1])
               + math.hypot(nxt[0] - task.pos[0], nxt[1] - task.pos[1])) / speed
        best = min(best, new - old)
    return best


def greedy_auction(robots: List[RobotSpec], tasks: List[Task],
                   positions: Dict[str, Point]) -> Tuple[Dict[str, List[Task]], List[str]]:
    """FTO-filtered sequential auction. Hard-to-place tasks (fewer capable
    robots) are auctioned first; each robot is scored by the resulting team
    makespan (load-balanced marginal insertion), not just local route cost."""
    loads: Dict[str, List[Task]] = {r.rid: [] for r in robots}
    rejected: List[str] = []
    valid = []
    for task in tasks:
        if not any(fto for _, fto in task.materials):
            rejected.append(task.tid)  # FTO hard constraint
        else:
            valid.append(task)

    def route_mk(r: RobotSpec) -> float:
        return _route_time(positions[r.rid],
                           _nearest_order(positions[r.rid], loads[r.rid]),
                           r.speed)

    n_cap = {t.tid: sum(1 for r in robots if t.need in r.capability) for t in valid}
    ordered = sorted(valid, key=lambda t: (n_cap[t.tid],
                                           -math.hypot(*t.pos)))
    for task in ordered:
        best = None
        for r in robots:
            if task.need not in r.capability:
                continue
            base_time = _route_time(positions[r.rid],
                                    _nearest_order(positions[r.rid], loads[r.rid]),
                                    r.speed)
            delta = _insertion_cost(positions[r.rid], loads[r.rid], task, r.speed)
            new_time = base_time + delta
            others = [route_mk(x) for x in robots if x.rid != r.rid]
            score = max([new_time] + others)
            if best is None or score < best[0]:
                best = (score, r.rid)
        if best is None:
            rejected.append(task.tid)
        else:
            loads[best[1]].append(task)
    return loads, rejected


def optimal_assignment(robots: List[RobotSpec], tasks: List[Task],
                       positions: Dict[str, Point]) -> Tuple[float, List[str]]:
    """Exhaustive assignment over 2 robots using nearest-needed order per robot
    as route proxy; returns optimal makespan and rejected task ids."""
    def route_cost(r: RobotSpec, ts: List[Task]) -> float:
        return _route_time(positions[r.rid], _nearest_order(positions[r.rid], ts),
                           r.speed)

    rejected = [t.tid for t in tasks if not any(fto for _, fto in t.materials)]
    valid = [t for t in tasks if any(fto for _, fto in t.materials)]
    best_makespan = float("inf")
    n = len(valid)
    for mask in range(1 << n):
        loads = {r.rid: [] for r in robots}
        feasible = True
        for i, task in enumerate(valid):
            rid = robots[(mask >> i) & 1].rid
            r = robots[robots.index(next(x for x in robots if x.rid == rid))]
            if task.need not in r.capability:
                feasible = False
                break
            loads[rid].append(task)
        if not feasible:
            continue
        makespan = max(route_cost(r, loads[r.rid]) for r in robots)
        best_makespan = min(best_makespan, makespan)
    return best_makespan, rejected


# ------------------- synthetic experiments -------------------

def make_crossing_robots(latency: float = 0.02) -> List[Trajectory]:
    # All pass through (5, 0) at t = 5.0 if started at 0.
    return [
        Trajectory("R0", [(0.0, 0.0), (10.0, 0.0)], speed=1.0, radius=0.4,
                   affect="calm", latency=latency, priority=1.0, deadline=12.0),
        Trajectory("R1", [(5.0, -5.0), (5.0, 5.0)], speed=1.0, radius=0.4,
                   affect="anxious", latency=latency, priority=2.0, deadline=11.0),
    ]


def experiment_crossing() -> Dict[str, float]:
    base = make_crossing_robots(0.02)
    naive = base
    raw_naive, _, _ = pair_clearance(naive[0], naive[1], inflate=False)
    c = Coordinator(inflate=True)
    planned = c.coordinate(base)
    certs = [c.detector.check(a, b)
             for a, b in itertools.combinations(planned, 2)]
    # fixed-margin baseline: resolves using physical radii only
    c_fixed = Coordinator(inflate=False)
    planned_fixed = c_fixed.coordinate(base)
    eval_fixed = [pair_clearance(a, b, inflate=True)
                  for a, b in itertools.combinations(planned_fixed, 2)]
    return {
        "naive_raw_clearance": round(raw_naive, 3),
        "naive_physical_collision": float(raw_naive < 0),
        "ccmr_delays": round(sum(c.delays.values()), 3),
        "ccmr_makespan": round(max(t.end for t in planned), 3),
        "ccmr_min_cert": round(min(x.certified_clearance for x in certs), 3),
        "ccmr_physical_collisions": float(min(x.raw_clearance for x in certs) < 0),
        "fixed_margin_delay": round(sum(c_fixed.delays.values()), 3),
        "fixed_margin_true_cert": round(min(x[0] for x in eval_fixed), 3),
        "fixed_margin_unsafe": float(min(x[0] for x in eval_fixed) < 0),
    }


def experiment_latency_sweep() -> List[Dict[str, float]]:
    rows = []
    for L in (0.02, 0.12, 0.30):
        base = make_crossing_robots(L)
        ours = Coordinator(inflate=True)
        planned = ours.coordinate(base)
        cert_ours = [pair_clearance(a, b, inflate=True)
                     for a, b in itertools.combinations(planned, 2)]
        fixed = Coordinator(inflate=False)
        planned_fixed = fixed.coordinate(base)
        # evaluate fixed-margin plan under the *true* latency-inflated detector
        eval_fixed = [pair_clearance(a, b, inflate=True)
                      for a, b in itertools.combinations(planned_fixed, 2)]
        rows.append({
            "L": L,
            "u_pred": round(uncertainty(L), 3),
            "margin_anxious": round(required_margin("anxious", L), 3),
            "ours_delay": round(sum(ours.delays.values()), 3),
            "ours_cert": round(min(x[0] for x in cert_ours), 3),
            "fixed_delay": round(sum(fixed.delays.values()), 3),
            "fixed_true_cert": round(min(x[0] for x in eval_fixed), 3),
            "fixed_unsafe": int(min(x[0] for x in eval_fixed) < 0),
        })
    return rows


def experiment_deadlock() -> Dict[str, object]:
    naive = simulate_resource_acquire(["W", "J"], ["J", "W"], resolver=None)
    ours = simulate_resource_acquire(["W", "J"], ["J", "W"],
                                     resolver=DeadlockResolver())
    return {"naive": naive, "ours": ours}


def _random_task_set(rng: random.Random, n: int = 6) -> List[Task]:
    mats = [("soft_gripper", True), ("hard_gripper", True),
            ("magnetic_gripper", False), ("low_impedance", True)]
    needs = ["grasp", "carry", "place"]
    tasks = []
    for i in range(n):
        allowed = rng.sample(mats, k=rng.randint(1, 2))
        tasks.append(Task(f"T{i}", (rng.uniform(0, 10), rng.uniform(0, 10)),
                          rng.choice(needs), allowed))
    # force one FTO-blocked-only task in half of the instances
    if rng.random() < 0.5:
        tasks.append(Task(f"T{n}", (rng.uniform(0, 10), rng.uniform(0, 10)),
                          "grasp", [("magnetic_gripper", False)]))
    return tasks


def _nearest_order(start: Point, tasks: List[Task]) -> List[Task]:
    rem = list(tasks)
    out = []
    cur = start
    while rem:
        nxt = min(rem, key=lambda t: math.hypot(t.pos[0] - cur[0], t.pos[1] - cur[1]))
        out.append(nxt)
        rem.remove(nxt)
        cur = nxt.pos
    return out


def experiment_allocation(n_trials: int = 100) -> Dict[str, float]:
    rng = random.Random(7)
    robots = [
        RobotSpec("R0", speed=1.0, capability=frozenset({"grasp", "carry", "place"})),
        RobotSpec("R1", speed=1.0, capability=frozenset({"grasp", "place"})),
    ]
    positions = {"R0": (0.0, 0.0), "R1": (10.0, 0.0)}
    ratios, rejected_total, blocked_feasible = [], 0, 0
    for _ in range(n_trials):
        tasks = _random_task_set(rng)
        loads, rejected = greedy_auction(robots, tasks, positions)
        greedy_mk = max(_route_time(positions[r.rid],
                                    _nearest_order(positions[r.rid], loads[r.rid]),
                                    r.speed)
                        for r in robots)
        opt_mk, opt_rej = optimal_assignment(robots, tasks, positions)
        if opt_mk < float("inf"):
            ratios.append(greedy_mk / opt_mk)
        rejected_total += len(rejected)
        blocked_feasible += sum(1 for r in rejected if any(
            t.tid == r and not any(f for _, f in t.materials) for t in tasks))
    return {
        "n_trials": n_trials,
        "mean_greedy_over_opt": round(sum(ratios) / max(1, len(ratios)), 4),
        "max_ratio": round(max(ratios) if ratios else 0.0, 4),
        "fto_rejected_tasks": rejected_total,
        "fto_blocked_share": round(blocked_feasible / max(1, rejected_total), 3)
        if rejected_total else 0.0,
    }


def _random_crossing_scenario(rng: random.Random, n_robots: int) -> List[Trajectory]:
    affects = list(AFFECT_MARGIN)
    latencies = [0.02, 0.12, 0.30]
    # separated rays (72 deg apart) avoid near-parallel same-direction chasing
    base_angles = [0.0, 2 * math.pi / 5, 4 * math.pi / 5, 6 * math.pi / 5, 8 * math.pi / 5]
    chosen = rng.sample(base_angles, k=n_robots)
    trajs = []
    for i, ang in enumerate(chosen):
        ang += rng.uniform(-0.25, 0.25)
        d = rng.uniform(4.0, 6.0)
        sx, sy = -d * math.cos(ang), -d * math.sin(ang)
        ex, ey = d * math.cos(ang), d * math.sin(ang)
        speed = rng.uniform(0.8, 1.3)
        latency = rng.choice(latencies)
        affect = rng.choice(affects)
        st = rng.uniform(0.0, 0.6)
        prio = AFFECT_SPEED[affect] / (1.0 + latency)
        trajs.append(Trajectory(f"R{i}", [(sx, sy), (0.0, 0.0), (ex, ey)],
                                speed=speed, radius=rng.uniform(0.35, 0.5),
                                affect=affect, latency=latency, start_time=st,
                                priority=prio, deadline=40.0))
    return trajs


def experiment_montecarlo(n_trials: int = 200, seed: int = 11) -> Dict[str, float]:
    rng = random.Random(seed)
    naive_collisions = naive_success = 0
    ccmr_collisions = ccmr_success = 0
    fixed_collisions = fixed_unsafe = 0
    delays, overheads, makespans = [], [], []
    for _ in range(n_trials):
        n = rng.choice([2, 2, 3, 4])
        trajs = _random_crossing_scenario(rng, n)
        # B1: independent, no coordination
        bad = False
        for a, b in itertools.combinations(trajs, 2):
            _, _, raw = pair_clearance(a, b, inflate=False)
            if raw < 0:
                bad = True
                break
        naive_collisions += int(bad)
        naive_success += int(not bad)
        naive_mk = max(t.end for t in trajs)
        # B2: fixed physical margin only (no latency/affect inflation)
        c_fixed = Coordinator(inflate=False)
        planned_fixed = c_fixed.coordinate(trajs)
        certs_fixed = [pair_clearance(a, b, inflate=True)
                       for a, b in itertools.combinations(planned_fixed, 2)]
        fixed_unsafe += int(any(c[0] < 0 for c in certs_fixed))
        fixed_collisions += int(any(c[2] < 0 for c in certs_fixed))
        # Ours: CCMR with inflated STCC
        c = Coordinator(inflate=True)
        planned = c.coordinate(trajs)
        certs = [pair_clearance(a, b, inflate=True)
                 for a, b in itertools.combinations(planned, 2)]
        coll = any(x[2] < 0 for x in certs)
        cert_violation = any(x[0] < 0 for x in certs)
        ccmr_collisions += int(coll)
        # success = no physical collision and no certificate violation
        ccmr_success += int((not coll) and (not cert_violation))
        delays.append(sum(c.delays.values()))
        mk = max(t.end for t in planned)
        makespans.append(mk)
        overheads.append(mk - naive_mk)
    return {
        "n_trials": n_trials,
        "naive_collision_rate": round(naive_collisions / n_trials, 3),
        "naive_success_rate": round(naive_success / n_trials, 3),
        "fixed_margin_unsafe_rate": round(fixed_unsafe / n_trials, 3),
        "fixed_margin_physical_collision_rate": round(fixed_collisions / n_trials, 3),
        "ccmr_collision_rate": round(ccmr_collisions / n_trials, 3),
        "ccmr_success_rate": round(ccmr_success / n_trials, 3),
        "ccmr_mean_delay": round(sum(delays) / n_trials, 3),
        "ccmr_mean_makespan_overhead": round(sum(overheads) / n_trials, 3),
    }


def experiment_uncertainty_tube() -> List[Tuple[float, float, float, float]]:
    out = []
    for L in (0.0, 0.02, 0.12, 0.30, 0.80):
        out.append((L, round(uncertainty(L), 3),
                    round(required_margin("anxious", L), 3),
                    round(required_margin("calm", L), 3)))
    return out


def main() -> None:
    print("=" * 78)
    print("CCMR-EMBC synthetic self-check")
    print("=" * 78)
    print("\n[1] Latency/affect uncertainty tube")
    for L, u, ma, mc in experiment_uncertainty_tube():
        print(f"  L={L:4.2f}s  u_pred={u:.3f}  margin(anxious)={ma:.3f}  margin(calm)={mc:.3f}")

    print("\n[2] Crossing intersection: naive vs CCMR vs fixed-margin")
    cr = experiment_crossing()
    for k, v in cr.items():
        print(f"  {k:32s} = {v}")

    print("\n[3] Latency sweep on crossing (fixed-margin plan evaluated under true tube)")
    for row in experiment_latency_sweep():
        print("  " + "  ".join(f"{k}={v}" for k, v in row.items()))

    print("\n[4] Resource wait-for deadlock detection/resolution")
    dl = experiment_deadlock()
    print(f"  naive: {dl['naive']}")
    print(f"  ours : {dl['ours']}")

    print("\n[5] Greedy FTO-aware auction vs exhaustive assignment")
    alloc = experiment_allocation(100)
    for k, v in alloc.items():
        print(f"  {k:28s} = {v}")

    print("\n[6] Monte-Carlo crossing scenarios (2-4 robots, random latency)")
    mc = experiment_montecarlo(200)
    for k, v in mc.items():
        print(f"  {k:40s} = {v}")
    print("=" * 78)

    assert cr["naive_physical_collision"] == 1.0
    assert cr["ccmr_physical_collisions"] == 0.0
    assert cr["ccmr_min_cert"] >= 0.0
    assert cr["fixed_margin_unsafe"] == 1.0
    assert dl["naive"]["outcome"] == "deadlock"
    assert dl["ours"]["outcome"] == "completed"
    assert alloc["mean_greedy_over_opt"] < 1.3
    assert mc["naive_collision_rate"] > 0.5
    assert mc["ccmr_collision_rate"] == 0.0
    assert mc["ccmr_success_rate"] == 1.0


if __name__ == "__main__":
    main()
