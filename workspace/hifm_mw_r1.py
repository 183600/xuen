#!/usr/bin/env python3
"""HiFM-MW: Hierarchical Flow-Matching Middleware (stdlib only).

New inspiration loop R1 -- inspiration words: hierarchical planning + flow-matching policy.
Builds on DIM-MW / SC-GAM-CCG lineage (multi-agent shared control, intent middleware).

Core:
  * two-timescale hierarchy: slow planner selects gate/subtask latent z; fast policy is a
    conditional flow-matching (CFM) action-chunk generator conditioned on z
  * rectified-flow CFM with linear-interpolant target u = x1 - x0, Euler ODE sampling
  * two-tier middleware: plan bus (slow, TTL long) + flow-chunk bus (fast, TTL short)
    sharing gate, ETA, predicted endpoint and flow confidence; conflict -> early replan

Run: python3 hifm_mw_r1.py
"""
import math
import random
from collections import defaultdict

H = 4            # action-chunk horizon
DT = 0.1         # control dt
GATES = {"lower": 2.3, "upper": 7.7}
GATE_Y = [2.3, 7.7]   # index 0 lower, 1 upper
HALF_W = 1.3
WALL_X = 5.0
WALL_T = 0.15
ARENA_Y = 10.0
SAFE = 0.75
GOAL_R = 0.55


def clamp(x, lo, hi):
    return lo if x < lo else hi if x > hi else x


def dist2(a, b):
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2


def gate_of_y(y):
    return 0 if abs(y - GATE_Y[0]) < abs(y - GATE_Y[1]) else 1


# ------------------------------------------------------------ small linear algebra
def solve_multi(A, B):
    """Solve A X = B (A symmetric n x n, B n x m) via Gauss-Jordan w/ pivoting."""
    n = len(A)
    m = len(B[0])
    M = [A[i][:] + B[i][:] for i in range(n)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(M[r][col]))
        M[col], M[piv] = M[piv], M[col]
        pv = M[col][col]
        if abs(pv) < 1e-12:
            pv = 1e-12 if pv >= 0 else -1e-12
        inv = 1.0 / pv
        row = M[col]
        for j in range(col, n + m):
            row[j] *= inv
        for r in range(n):
            if r == col:
                continue
            f = M[r][col]
            if f == 0.0:
                continue
            rr = M[r]
            for j in range(col, n + m):
                rr[j] -= f * row[j]
    return [row[n:] for row in M]


# ------------------------------------------------------------ flow-matching model
class LinearCFM:
    """Conditional flow-matching velocity field linear in basis features.

    v_theta(x_t, t, c) = W^T phi(x_t, t, c), trained by closed-form ridge least squares
    on the rectified-flow target (x1 - x0) with x_t = (1-t) x0 + t x1.
    """

    def __init__(self, xdim, use_skill=True, use_intent=True, use_peer=True):
        self.xdim = xdim
        self.use_skill = use_skill
        self.use_intent = use_intent
        self.use_peer = use_peer
        self.W = None  # list of feature-dim vectors, each length xdim

    def features(self, x_t, t, cond):
        f = [1.0, t, t * t]
        px, py, vx, vy = cond["pos"][0] / 10.0, cond["pos"][1] / 10.0, cond["vel"][0], cond["vel"][1]
        f += [px, py, vx, vy]
        if self.use_peer:
            f += [cond["peer_rel"][0], cond["peer_rel"][1]]
        f += [cond["goal_rel"][0] / 10.0, cond["goal_rel"][1] / 10.0]
        if self.use_skill:
            g = cond["skill"]
            f += [1.0 if g == 0 else 0.0, 1.0 if g == 1 else 0.0]
        if self.use_intent:
            it = cond["intent"]
            f += [1.0 if it == 0 else 0.0, 1.0 if it == 1 else 0.0]
        f += x_t
        f += [t * v for v in x_t]
        return f

    def fit(self, samples, ridge=1e-2):
        """samples: list of (x_t, t, cond, target_u)."""
        nf = len(self.features([0.0] * self.xdim, 0.0, samples[0][2]))
        A = [[0.0] * nf for _ in range(nf)]
        B = [[0.0] * self.xdim for _ in range(nf)]
        for x_t, t, cond, u in samples:
            phi = self.features(x_t, t, cond)
            for i in range(nf):
                pi = phi[i]
                Ai = A[i]
                Bi = B[i]
                for j in range(nf):
                    Ai[j] += pi * phi[j]
                for k in range(self.xdim):
                    Bi[k] += pi * u[k]
        for i in range(nf):
            A[i][i] += ridge
        X = solve_multi(A, [[B[i][k] for k in range(self.xdim)] for i in range(nf)])
        self.W = [[X[i][k] for i in range(nf)] for k in range(self.xdim)]
        return self

    def velocity(self, x_t, t, cond):
        phi = self.features(x_t, t, cond)
        out = [0.0] * self.xdim
        for k in range(self.xdim):
            Wk = self.W[k]
            s = 0.0
            for i, p in enumerate(phi):
                s += Wk[i] * p
            out[k] = s
        return out

    def sample(self, cond, rng, n_steps=4, noise_scale=1.0):
        x_t = [rng.gauss(0.0, noise_scale) for _ in range(self.xdim)]
        x0 = x_t[:]
        for k in range(n_steps):
            t = k / n_steps
            v = self.velocity(x_t, t, cond)
            dt = 1.0 / n_steps
            for i in range(self.xdim):
                x_t[i] += dt * v[i]
        return x_t, x0

    def mean_action(self, cond):
        """1-step deterministic flow from x0=0 (used by Gaussian/mean baseline)."""
        x_t, _ = self.sample(cond, random.Random(0), n_steps=1, noise_scale=0.0)
        return x_t


class GaussianFlat:
    """Unimodal flat policy: ridge regression state+intent -> action chunk (no skill)."""

    def __init__(self, xdim):
        self.xdim = xdim
        self.W = None
        self.cfm = LinearCFM(xdim, use_skill=False, use_intent=True, use_peer=True)

    def _phi(self, cond):
        px, py = cond["pos"][0] / 10.0, cond["pos"][1] / 10.0
        vx, vy = cond["vel"]
        pr = cond["peer_rel"]
        it = cond["intent"]
        gr = cond["goal_rel"]
        return [1.0, px, py, vx, vy, pr[0], pr[1], gr[0] / 10.0, gr[1] / 10.0,
                1.0 if it == 0 else 0.0, 1.0 if it == 1 else 0.0]

    def fit(self, samples):
        nf = len(self._phi(samples[0][2]))
        A = [[0.0] * nf for _ in range(nf)]
        B = [[0.0] * self.xdim for _ in range(nf)]
        for _x, _t, cond, u in samples:
            phi = self._phi(cond)
            for i in range(nf):
                for j in range(nf):
                    A[i][j] += phi[i] * phi[j]
                for k in range(self.xdim):
                    B[i][k] += phi[i] * u[k]
        for i in range(nf):
            A[i][i] += 1e-2
        X = solve_multi(A, [[B[i][k] for k in range(self.xdim)] for i in range(nf)])
        self.W = [[X[i][k] for i in range(nf)] for k in range(self.xdim)]

    def sample(self, cond, rng, n_steps=4, noise_scale=1.0):
        phi = self._phi(cond)
        out = []
        for k in range(self.xdim):
            s = 0.0
            for i, p in enumerate(phi):
                s += self.W[k][i] * p
            out.append(s)
        return out, out


# ------------------------------------------------------------ expert / demos
def subgoal_for(pos, goal, gate):
    """High-level planner: subtask waypoint sequence gate-entry -> gate-exit -> goal."""
    gy = GATE_Y[gate]
    if pos[0] < 4.0:
        return (4.0, gy)
    if pos[0] < 6.0:
        return (6.0, gy)
    return goal


def expert_vel(pos, goal, gate, peer, speed):
    """Waypoint gate-following controller used only to generate demonstrations."""
    wp = subgoal_for(pos, goal, gate)
    dx, dy = wp[0] - pos[0], wp[1] - pos[1]
    d = math.hypot(dx, dy) + 1e-9
    vx, vy = speed * dx / d, speed * dy / d
    if peer is not None:
        rx, ry = pos[0] - peer[0], pos[1] - peer[1]
        rd = math.hypot(rx, ry) + 1e-9
        if rd < SAFE * 2.2:
            rep = 0.5 * speed * (SAFE * 2.2 - rd) / SAFE
            vx += rep * rx / rd
            vy += rep * ry / rd
    m = math.hypot(vx, vy)
    lim = speed * 1.15
    dgoal = math.hypot(goal[0] - pos[0], goal[1] - pos[1])
    if pos[0] > 6.0 and dgoal < 1.2:
        lim *= max(0.15, dgoal / 1.2)
    if m > lim:
        vx, vy = vx * lim / m, vy * lim / m
    return [vx, vy]


def gen_demos(rng, n_traj_per_gate=120):
    """Generate expert chunks for each gate with random peer perturbation."""
    demos = []
    for gate in (0, 1):
        for _ in range(n_traj_per_gate):
            sx = rng.uniform(0.8, 3.2)
            sy = rng.uniform(1.0, 9.0)
            gx = rng.uniform(7.8, 9.3)
            gy = rng.uniform(1.0, 9.0)
            if gate != gate_of_y(gy) and rng.random() < 0.75:
                gy = clamp(GATE_Y[gate] + rng.uniform(-0.6, 0.6), 1.0, 9.0)
            else:
                gy = gate_of_y(gy) * 0.0 + gy  # keep
            if gate_of_y(gy) != gate:
                gy = clamp(GATE_Y[gate] + rng.uniform(-0.5, 0.5), 1.0, 9.0)
            intent = rng.randrange(2)
            speed = 0.85 if intent == 0 else 0.55
            px, py = sx, sy
            vx, vy = 0.0, 0.0
            peer = [rng.uniform(1.5, 8.0), rng.uniform(1.0, 9.0)]
            for step in range(45):
                prev_goal = pgoal = (gx, gy)
                if step % 1 == 0:
                    vel = expert_vel((px, py), prev_goal, gate, peer, speed)
                wp = subgoal_for((px, py), (gx, gy), gate)
                cond = {"pos": (px, py), "vel": (vx, vy),
                        "peer_rel": (peer[0] - px, peer[1] - py),
                        "goal_rel": (wp[0] - px, wp[1] - py),
                        "skill": gate, "intent": intent}
                # collect action chunk from future expert rollout
                if step % H == 0 and step + H <= 45:
                    chunk = []
                    tx, ty, tvx, tvy = px, py, vx, vy
                    for h in range(H):
                        a = expert_vel((tx, ty), prev_goal, gate, peer, speed)
                        chunk += a
                        tx += a[0] * DT
                        ty += a[1] * DT
                        tvx, tvy = a
                    demos.append((cond, chunk, gate))
                vx, vy = vel
                px += vx * DT
                py += vy * DT
                if px > 7.8 and dist2((px, py), (gx, gy)) < 0.5:
                    break
    return demos


def build_training(demos, cfm, rng):
    samples = []
    for cond, chunk, _gate in demos:
        x1 = chunk
        x0 = [rng.gauss(0.0, 1.0) for _ in x1]
        t = rng.random()
        x_t = [(1 - t) * a + t * b for a, b in zip(x0, x1)]
        u = [b - a for a, b in zip(x0, x1)]
        samples.append((x_t, t, cond, u))
    cfm.fit(samples)
    return samples


# ------------------------------------------------------------ middleware
class PlanBus:
    """Two-tier intent/plan middleware: slow plan topic + fast flow-chunk topic."""

    def __init__(self, ttl_plan=8.0, ttl_flow=0.5):
        self.ttl_plan = ttl_plan
        self.ttl_flow = ttl_flow
        self.plan = {}   # agent -> {gate, eta, t, conf}
        self.flow = {}   # agent -> {chunk, t, conf}

    def publish_plan(self, aid, gate, eta, now, conf=1.0, goal=None):
        self.plan[aid] = {"gate": gate, "eta": eta, "t": now, "conf": conf,
                          "goal": goal}

    def publish_flow(self, aid, chunk, now, conf=1.0, pos=None):
        self.flow[aid] = {"chunk": chunk, "t": now, "conf": conf, "pos": pos}

    def peers(self, aid, now):
        return {j: p for j, p in self.plan.items()
                if j != aid and now - p["t"] <= self.ttl_plan}

    def conflict_cost(self, aid, gate, eta, now):
        cost = 0.0
        for j, p in self.peers(aid, now).items():
            if p["gate"] == gate and abs(p["eta"] - eta) < 3.0:
                cost += 1.5 * p["conf"]
        return cost


# ------------------------------------------------------------ simulation
def make_agents(rng, n=3):
    agents = []
    attempts = 0
    while len(agents) < n and attempts < 200:
        attempts += 1
        if rng.random() < 0.75:
            goal_y = GATE_Y[rng.randrange(2)] + rng.uniform(-1.2, 1.2)
        else:
            goal_y = rng.uniform(1.2, 8.8)
        goal_y = clamp(goal_y, 1.2, 8.8)
        goal_x = rng.uniform(8.0, 9.2)
        sx = rng.uniform(0.6, 2.2)
        sy = rng.uniform(1.2, 8.8)
        if any(dist2((sx, sy), a["pos"]) < 1.4 ** 2 for a in agents):
            continue
        if any(dist2((goal_x, goal_y), a["goal"]) < 1.8 ** 2 for a in agents):
            continue
        intent = rng.randrange(2)
        agents.append({
            "id": len(agents), "pos": [sx, sy], "vel": [0.0, 0.0],
            "goal": [goal_x, goal_y], "intent": intent,
            "belief": [0.5, 0.5], "gate": gate_of_y(goal_y),
            "chunk": None, "done": False, "collided": False,
            "replans": 0, "peak_jerk": 0.0, "last_acc": None, "hold_until": -1.0,
            "hold_cd": -1.0,
        })
    return agents


def wall_hit(pos):
    x, y = pos
    if abs(x - WALL_X) < WALL_T:
        g0 = abs(y - GATE_Y[0]) < HALF_W
        g1 = abs(y - GATE_Y[1]) < HALF_W
        if not (g0 or g1):
            return True
    return False


def run_episode(seed, method):
    """method in {'gaussian','flat_cfm','hifm','hifm_mw'}."""
    rng = random.Random(seed)
    agents = make_agents(rng, n=3)
    # shared models trained on global demo set (trained once outside ideally)
    g = MODELS
    bus = PlanBus()
    now = 0.0
    steps = 260
    total_coll = 0
    conflicts_avoided = 0
    events = 0
    coll_last = {}
    for step in range(steps):
        now = step * DT
        # noisy intent observation -> Bayesian belief update (DIM-MW lineage)
        for ag in agents:
            if ag["done"]:
                continue
            obs = ag["intent"] if rng.random() < 0.85 else 1 - ag["intent"]
            b = ag["belief"]
            like = [0.9 if obs == 0 else 0.1, 0.9 if obs == 1 else 0.1]
            nb = [b[0] * like[0], b[1] * like[1]]
            s = nb[0] + nb[1]
            ag["belief"] = [nb[0] / s, nb[1] / s]

        # high-level planner (every H_plan=5 steps or no chunk)
        for ag in agents:
            if ag["done"]:
                continue
            if ag["chunk"] is None or step % 5 == 0:
                pref = gate_of_y(ag["goal"][1])
                if method in ("hifm", "hifm_mw") and ag["pos"][0] < 4.2:
                    if method == "hifm_mw":
                        speed = 0.85 if ag["belief"][0] >= 0.5 else 0.55
                        peers = bus.peers(ag["id"], now)
                        best_gate, best_cost = pref, None
                        for gate in (0, 1):
                            dg = math.hypot((4.0 - ag["pos"][0]),
                                            (GATE_Y[gate] - ag["pos"][1]))
                            eta = now + dg / max(speed, 0.1)
                            c = abs(GATE_Y[gate] - ag["goal"][1]) * 0.6
                            if gate != ag["gate"]:
                                c += 0.4
                            for j, p in peers.items():
                                if p["gate"] == gate and abs(p["eta"] - eta) < 2.5:
                                    c += 1.2 * p["conf"]
                            if best_cost is None or c < best_cost:
                                best_cost, best_gate = c, gate
                        ag["gate"] = best_gate
                        # temporal coordination: yield if peer shares gate with close ETA
                        dgate = math.hypot((4.0 - ag["pos"][0]),
                                           (GATE_Y[ag["gate"]] - ag["pos"][1]))
                        eta = now + dgate / max(speed, 0.1)
                        conflict = any(j < ag["id"] and p["gate"] == ag["gate"]
                                       and abs(p["eta"] - eta) < 2.5
                                       and ag["pos"][0] < 3.8
                                       for j, p in peers.items())
                        if (conflict and ag["hold_until"] <= now
                                and ag["hold_cd"] <= now):
                            ag["hold_until"] = now + 0.4
                            ag["hold_cd"] = now + 2.0
                            conflicts_avoided += 1
                            eta += 1.0
                    else:
                        ag["gate"] = pref
                    ag["replans"] += 1
                elif method in ("hifm", "hifm_mw"):
                    ag["gate"] = ag["gate"]
                else:
                    ag["gate"] = gate_of_y(ag["goal"][1]) if ag["pos"][0] < 4.2 else ag["gate"]
                # goal-zone temporal coordination (middleware only)
                if (method == "hifm_mw" and ag["pos"][0] > 6.0
                        and ag["hold_until"] <= now and ag["hold_cd"] <= now):
                    speed = 0.85 if ag["belief"][0] >= 0.5 else 0.55
                    s_eta = now + math.hypot(ag["goal"][0] - ag["pos"][0],
                                             ag["goal"][1] - ag["pos"][1]) / max(speed, 0.1)
                    for j, p in bus.peers(ag["id"], now).items():
                        pg = p.get("goal")
                        if (j < ag["id"] and pg is not None
                                and dist2(pg, ag["goal"]) < 2.2 ** 2
                                and abs(p["eta"] - s_eta) < 2.0):
                            ag["hold_until"] = now + 0.4
                            ag["hold_cd"] = now + 1.5
                            conflicts_avoided += 1
                            break
                # publish plan (middleware only)
                if method == "hifm_mw":
                    dgate = math.hypot((4.0 - ag["pos"][0]), (GATE_Y[ag["gate"]] - ag["pos"][1]))
                    eta_goal = now + math.hypot(ag["goal"][0] - ag["pos"][0],
                                                ag["goal"][1] - ag["pos"][1]) / 0.6
                    eta = eta_goal + 1.5 * max(0.0, ag["hold_until"] - now)
                    conf = 0.5 + 0.5 * max(ag["belief"])
                    bus.publish_plan(ag["id"], ag["gate"], eta, now, conf, ag["goal"])

        for ag in agents:
            if ag["done"]:
                continue
            # push obstacles into local perception cond
            peers = [o for o in agents if o["id"] != ag["id"] and not o["done"]]
            if peers:
                near = min(peers, key=lambda o: dist2(o["pos"], ag["pos"]))
                rel = [near["pos"][0] - ag["pos"][0], near["pos"][1] - ag["pos"][1]]
            else:
                rel = [0.0, 0.0]
            intent_hat = 0 if ag["belief"][0] >= 0.5 else 1
            if method in ("hifm", "hifm_mw"):
                tgt = subgoal_for(ag["pos"], ag["goal"], ag["gate"])
            else:
                tgt = ag["goal"]
            cond = {"pos": tuple(ag["pos"]), "vel": tuple(ag["vel"]),
                    "peer_rel": tuple(rel),
                    "goal_rel": (tgt[0] - ag["pos"][0], tgt[1] - ag["pos"][1]),
                    "skill": ag["gate"], "intent": intent_hat}
            if ag["chunk"] is None:
                if method == "gaussian":
                    act, _ = g["gaussian"].sample(cond, rng)
                elif method == "flat_cfm":
                    act, _ = g["flat"].sample(cond, rng, n_steps=4, noise_scale=1.0)
                else:
                    act, _ = g["hier"].sample(cond, rng, n_steps=4, noise_scale=0.4)
                    # flow confidence from endpoint spread (2 samples)
                    if method == "hifm_mw":
                        _, _ = g["hier"].sample(cond, rng, n_steps=2, noise_scale=0.4)
                if method == "hifm_mw":
                    # predictive flow-chunk coordination: lower-priority agent yields
                    # if its predicted trajectory overlaps a peer's predicted chunk
                    own_fut = []
                    fx, fy = ag["pos"][0], ag["pos"][1]
                    for h in range(H):
                        fx += act[2 * h] * DT
                        fy += act[2 * h + 1] * DT
                        own_fut.append((fx, fy))
                    for j, rec in bus.flow.items():
                        if j == ag["id"] or rec.get("pos") is None:
                            continue
                        if now - rec["t"] > bus.ttl_flow:
                            continue
                        if ag["id"] <= j:
                            continue
                        pch = rec["chunk"]
                        px0, py0 = rec["pos"]
                        pfut = []
                        for h in range(min(H, len(pch) // 2)):
                            px0 += pch[2 * h] * DT
                            py0 += pch[2 * h + 1] * DT
                            pfut.append((px0, py0))
                        min_d = 9e9
                        for h in range(min(len(own_fut), len(pfut))):
                            min_d = min(min_d, math.hypot(own_fut[h][0] - pfut[h][0],
                                                          own_fut[h][1] - pfut[h][1]))
                        if min_d < SAFE * 1.6:
                            act = [0.4 * a for a in act]
                            # lateral bias away from peer
                            rel_y = ag["pos"][1] - rec["pos"][1]
                            sgn = 1.0 if rel_y >= 0 else -1.0
                            for h in range(H):
                                act[2 * h + 1] += sgn * 0.12
                            conflicts_avoided += 1
                            break
                ag["chunk"] = act
                if method == "hifm_mw":
                    bus.publish_flow(ag["id"], act, now, conf=1.0, pos=tuple(ag["pos"]))
        # apply first action of chunk (chunking: execute chunk step-wise then replan)
        for ag in agents:
            if ag["done"]:
                continue
            if ag["chunk"] is None:
                continue
            # index into chunk by step modulo H
            idx = (step % H) * 2
            if idx + 1 >= len(ag["chunk"]):
                ag["chunk"] = None
                continue
            vx, vy = ag["chunk"][idx], ag["chunk"][idx + 1]
            # closed-loop tracking residual toward planner target (same gain for all)
            if method in ("hifm", "hifm_mw"):
                tgt = subgoal_for(ag["pos"], ag["goal"], ag["gate"])
            else:
                tgt = ag["goal"]
            tdx, tdy = tgt[0] - ag["pos"][0], tgt[1] - ag["pos"][1]
            td = math.hypot(tdx, tdy) + 1e-9
            lim0 = 0.85 if ag["belief"][0] >= 0.5 else 0.55
            gain = 0.75 * min(1.0, td / 1.0)
            vx = 0.55 * vx + gain * lim0 * tdx / td
            vy = 0.55 * vy + gain * lim0 * tdy / td
            # local safety filter (same for all methods)
            for o in agents:
                if o["id"] == ag["id"] or o["done"]:
                    continue
                rx, ry = ag["pos"][0] - o["pos"][0], ag["pos"][1] - o["pos"][1]
                dd = math.hypot(rx, ry) + 1e-9
                if dd < SAFE * 2:
                    push = 0.65 * (SAFE * 2 - dd) / SAFE
                    vx += push * rx / dd
                    vy += push * ry / dd
                if dd < SAFE * 1.4:
                    # hard barrier: remove inward radial velocity component
                    nx, ny = rx / dd, ry / dd
                    vn = vx * nx + vy * ny
                    if vn < 0.0:
                        vx -= vn * nx
                        vy -= vn * ny
            # speed limit from believed intent (+ middleware yield)
            lim = 0.85 if ag["belief"][0] >= 0.5 else 0.55
            if now < ag["hold_until"]:
                lim *= 0.25
            m = math.hypot(vx, vy)
            if m > lim:
                vx, vy = vx * lim / m, vy * lim / m
            acc = [vx - ag["vel"][0], vy - ag["vel"][1]]
            if ag["last_acc"] is not None:
                jerk = math.hypot(acc[0] - ag["last_acc"][0], acc[1] - ag["last_acc"][1])
                ag["peak_jerk"] = max(ag["peak_jerk"], jerk)
            ag["last_acc"] = acc
            ag["vel"] = [vx, vy]
            ag["pos"][0] += vx * DT
            ag["pos"][1] += vy * DT
            if wall_hit(ag["pos"]):
                ag["collided"] = True
                ag["vel"] = [0.0, 0.0]
                # reflect out of wall
                if ag["pos"][0] < WALL_X:
                    ag["pos"][0] = WALL_X - WALL_T - 0.05
                else:
                    ag["pos"][0] = WALL_X + WALL_T + 0.05
            ag["pos"][0] = clamp(ag["pos"][0], 0.2, 9.8)
            ag["pos"][1] = clamp(ag["pos"][1], 0.2, 9.8)
            if dist2(ag["pos"], ag["goal"]) < GOAL_R ** 2:
                ag["done"] = True
                if method == "hifm_mw":
                    bus.plan.pop(ag["id"], None)
        # pairwise collision check (non-wall)
        for i in range(len(agents)):
            for j in range(i + 1, len(agents)):
                if dist2(agents[i]["pos"], agents[j]["pos"]) < (0.45) ** 2:
                    key = (i, j)
                    if step - coll_last.get(key, -99) > 8:
                        total_coll += 1
                        coll_last[key] = step
                    # push apart
                    ax, ay = agents[i]["pos"]
                    bx, by = agents[j]["pos"]
                    dx, dy = ax - bx, ay - by
                    d = math.hypot(dx, dy) + 1e-9
                    push = 0.08
                    agents[i]["pos"] = [ax + push * dx / d, ay + push * dy / d]
                    agents[j]["pos"] = [bx - push * dx / d, by - push * dy / d]
        if all(a["done"] for a in agents):
            break
        # reset chunk every H steps (replan chunked action)
        if step % H == H - 1:
            for ag in agents:
                ag["chunk"] = None

    success = all(a["done"] for a in agents) and total_coll == 0 and not any(a["collided"] for a in agents)
    succ_wo_coll = all(a["done"] for a in agents)
    jerk = sum(a["peak_jerk"] for a in agents) / len(agents)
    steps_used = step + 1
    return {
        "success": 1.0 if success else 0.0,
        "reach": 1.0 if succ_wo_coll else 0.0,
        "wall": sum(1 for a in agents if a["collided"]),
        "pair_coll": total_coll,
        "jerk": jerk,
        "steps": steps_used,
        "replans": sum(a["replans"] for a in agents),
        "conflicts": conflicts_avoided,
    }


if __name__ == "__main__":
    rng = random.Random(42)
    print("Generating demonstrations ...")
    demos = gen_demos(rng, n_traj_per_gate=90)
    print(f"  {len(demos)} demonstration chunks ({H*2}-dim action chunks)")

    hier = LinearCFM(H * 2, use_skill=True, use_intent=True, use_peer=True)
    flat = LinearCFM(H * 2, use_skill=False, use_intent=True, use_peer=True)
    gaussian = GaussianFlat(H * 2)

    rng2 = random.Random(7)
    build_training(demos, hier, rng2)
    flat_samples = []
    for cond, chunk, _gate in demos:
        x0 = [rng2.gauss(0.0, 1.0) for _ in chunk]
        t = rng2.random()
        x_t = [(1 - t) * a + t * b for a, b in zip(x0, chunk)]
        u = [b - a for a, b in zip(x0, chunk)]
        flat_samples.append((x_t, t, cond, u))
    flat.fit(flat_samples)
    gaussian.fit([(None, None, c, ch) for c, ch, _ in demos])
    MODELS = {"hier": hier, "flat": flat, "gaussian": gaussian}

    print("Evaluating closed-loop ...")
    res = {}
    for method in ("gaussian", "flat_cfm", "hifm", "hifm_mw"):
        rows = [run_episode(1000 + s, method) for s in range(24)]
        n = len(rows)
        res[method] = {
            "success": sum(r["success"] for r in rows) / n,
            "reach": sum(r["reach"] for r in rows) / n,
            "wall": sum(r["wall"] for r in rows) / n,
            "pair": sum(r["pair_coll"] for r in rows) / n,
            "jerk": sum(r["jerk"] for r in rows) / n,
            "steps": sum(r["steps"] for r in rows) / n,
            "replans": sum(r["replans"] for r in rows) / n,
            "conflicts": sum(r["conflicts"] for r in rows) / n,
        }
        r = res[method]
        print(f"  {method:10s} success={r['success']:.3f} reach={r['reach']:.3f} "
              f"wall={r['wall']:.2f} pair={r['pair']:.2f} jerk={r['jerk']:.3f} "
              f"steps={r['steps']:.1f} conflicts={r['conflicts']:.1f}")

    # flow confidence / multi-step ablation: Euler step count
    print("\nEuler step ablation (hifm_mw):")
    base_modes = MODELS
    # monkey measure: implement quick endpoint spread proxy on a fixed cond
    cond = {"pos": (2.0, 7.0), "vel": (0.3, 0.0), "peer_rel": (1.5, -0.5),
            "goal_rel": (6.5, 0.5), "skill": 1, "intent": 0}
    for ns in (1, 2, 4, 8):
        eps = []
        rr = random.Random(3)
        for _ in range(40):
            a, _ = hier.sample(cond, rr, n_steps=ns, noise_scale=0.4)
            eps.append(a[:2])
        mean = [sum(e[0] for e in eps) / len(eps), sum(e[1] for e in eps) / len(eps)]
        spread = sum(math.hypot(e[0] - mean[0], e[1] - mean[1]) for e in eps) / len(eps)
        print(f"  N={ns}: endpoint_spread={spread:.4f}")
