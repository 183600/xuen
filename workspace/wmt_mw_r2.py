#!/usr/bin/env python3
"""WMT-MW (Round 2): World-Model-guided Tool-calling Middleware.

Zero third-party dependencies. Run: python3 wmt_mw_r2.py
"""
import math
import random

# ----------------------------- problem setup -----------------------------
K = 5
N_AGENTS = 4
GOAL_R = 3.0
GOALS = [(GOAL_R * math.cos(2 * math.pi * k / K),
          GOAL_R * math.sin(2 * math.pi * k / K)) for k in range(K)]
DEMO_PRIOR = [0.40, 0.25, 0.15, 0.12, 0.08]
SIGMA_PASSIVE = 2.4
SIGMA_PROBE = 0.16
DT = 0.12
HORIZON = 70
SPEED = 0.85
SUCCESS_R = 0.40
COLLISION_R = 0.45
BUDGET = 4
PEER_AVOID_R = 0.68

# tool catalogue: (cost, success_prob)
TOOLS = {
    "probe":  {"cost": 2, "p": 0.92},
    "wm":     {"cost": 1, "p": 0.93},
    "alloc":  {"cost": 2, "p": 0.90},
    "mem":    {"cost": 1, "p": 0.88},
    "verify": {"cost": 1, "p": 0.92},
}


def wrap(a):
    while a > math.pi:
        a -= 2 * math.pi
    while a < -math.pi:
        a += 2 * math.pi
    return a


def gauss(rng, mu, sigma):
    return rng.gauss(mu, sigma)


def norm_lik(theta, mu, sigma):
    d = wrap(theta - mu)
    return math.exp(-0.5 * (d / sigma) ** 2)


def normalize(v):
    s = sum(v)
    if s <= 1e-15:
        return [1.0 / len(v)] * len(v)
    return [x / s for x in v]


def entropy(b):
    return -sum(x * math.log(x + 1e-12) for x in b if x > 0)


def js_div(b1, b2):
    m = [0.5 * (a + b) for a, b in zip(b1, b2)]
    e1 = entropy(b1)
    e2 = entropy(b2)
    em = entropy(m)
    return 0.5 * ((em - e1) + (em - e2))  # placeholder replaced below


def js(b1, b2):
    def kl(a, m):
        return sum(x * math.log((x + 1e-12) / (y + 1e-12))
                   for x, y in zip(a, m))
    m = [0.5 * (a + b) for a, b in zip(b1, b2)]
    return 0.5 * kl(b1, m) + 0.5 * kl(b2, m)


def goal_direction(pos, k):
    gx, gy = GOALS[k]
    return math.atan2(gy - pos[1], gx - pos[0])


class WorldModel:
    """Intent-conditioned constant-velocity latent rollout ensemble.

    The model predicts each peer's future position under every hypothesized
    intent, then mixes them with the belief b.  Mixing variance is the
    epistemic uncertainty used by the tool-calling policy.
    """

    def __init__(self, horizon=4, residual=0.04):
        self.horizon = horizon
        self.residual = residual  # online-estimated dynamics residual
        self.err_sq = residual ** 2

    def update_residual(self, pred, actual):
        e = (pred[0] - actual[0]) ** 2 + (pred[1] - actual[1]) ** 2
        self.err_sq = 0.98 * self.err_sq + 0.02 * e

    @property
    def dynamics_uncertainty(self):
        return math.sqrt(max(self.err_sq, 1e-9))

    def predict_mixture(self, pos, b, speed=SPEED):
        """Return (mean_traj[h], epistemic_var[h]) for h=1..horizon."""
        trajs = []
        for k in range(len(b)):
            gx, gy = GOALS[k]
            dx, dy = gx - pos[0], gy - pos[1]
            d = math.hypot(dx, dy) + 1e-9
            vx, vy = speed * dx / d, speed * dy / d
            traj = []
            for h in range(1, self.horizon + 1):
                traj.append((pos[0] + vx * DT * h, pos[1] + vy * DT * h))
            trajs.append(traj)
        mean, var = [], []
        for h in range(self.horizon):
            mx = sum(b[k] * trajs[k][h][0] for k in range(len(b)))
            my = sum(b[k] * trajs[k][h][1] for k in range(len(b)))
            v = sum(b[k] * ((trajs[k][h][0] - mx) ** 2 +
                            (trajs[k][h][1] - my) ** 2)
                    for k in range(len(b)))
            mean.append((mx, my))
            var.append(v)
        return mean, var


def passive_obs(rng, true_intent, pos):
    # noisy heading observation of a peer's motion direction
    true_dir = goal_direction(pos, true_intent)
    return wrap(true_dir + gauss(rng, 0.0, SIGMA_PASSIVE))


def probe_obs(rng, true_intent, pos):
    true_dir = goal_direction(pos, true_intent)
    return wrap(true_dir + gauss(rng, 0.0, SIGMA_PROBE))


def bayes_update(b, y, pos, sigma):
    post = []
    for k in range(K):
        lik = norm_lik(y, goal_direction(pos, k), sigma)
        post.append(b[k] * lik)
    return normalize(post)


def expected_entropy_after_probe(b, pos, sigma=SIGMA_PROBE, n_grid=25):
    """Approximate E[H(b')] for the probe observation via a grid over y."""
    # grid around hypotheses weighted by student mixture
    grid = [(-math.pi + 2 * math.pi * i / n_grid) for i in range(n_grid)]
    eh = 0.0
    for y in grid:
        post = bayes_update(b, y, pos, sigma)
        # mixture density under current belief
        p = sum(b[k] * norm_lik(y, goal_direction(pos, k), sigma)
                for k in range(K)) / n_grid
        eh += p * entropy(post)
    return eh


def intent_key(i, b):
    avg = [0.0] * K
    for j in range(N_AGENTS):
        if j == i:
            continue
        for k in range(K):
            avg[k] += b[i][j][k]
    return max(range(K), key=lambda k: avg[k])


class Variant:
    def __init__(self, name):
        self.name = name


def run_episode(seed, mode="wmt"):
    """mode: wmt | dim_mw | fixed | no_demo | no_cache"""
    rng = random.Random(seed)
    remaining = list(range(K))
    true_intents = []
    for _ in range(N_AGENTS):
        w = [DEMO_PRIOR[k] for k in remaining]
        pick = rng.choices(remaining, weights=w)[0]
        true_intents.append(pick)
        remaining.remove(pick)
    # start around a ring with random phase so paths cross in the middle
    phase = rng.uniform(0, 2 * math.pi)
    pos = []
    for i in range(N_AGENTS):
        a = phase + 2 * math.pi * i / N_AGENTS + rng.uniform(-0.15, 0.15)
        r = 1.25 + rng.uniform(-0.1, 0.1)
        pos.append([r * math.cos(a), r * math.sin(a)])
    vel = [[0.0, 0.0] for _ in range(N_AGENTS)]
    reached = [False] * N_AGENTS

    # beliefs: b[i][j] = belief of agent i about agent j's intent
    prior = [1.0 / K] * K if mode == "no_demo" else DEMO_PRIOR[:]
    b = [[prior[:] for _ in range(N_AGENTS)] for _ in range(N_AGENTS)]
    for i in range(N_AGENTS):
        b[i][i] = [1.0 if k == true_intents[i] else 0.0 for k in range(K)]

    wm = WorldModel()
    # learned tool reliability Beta(1,1) (shared middleware statistics)
    rel = {t: [2.0, 2.0] for t in TOOLS}
    # intent-conditioned tool cache: key=(tool, intent_hat) -> remaining ttl
    cache = {}
    # shared allocator priority active for a few steps
    alloc_ttl = 0
    alloc_priority = list(range(N_AGENTS))
    last_hold = [-99] * N_AGENTS

    total_calls = 0
    collisions = 0
    finished_step = None
    tool_log = []
    cache_hits = 0
    early_H = 0.0
    tool_counts = {t: 0 for t in TOOLS}

    for step in range(HORIZON):
        if alloc_ttl > 0:
            alloc_ttl -= 1

        # ---- passive observations + middleware belief fusion ----
        # passive sensing is intermittent (every 3rd tick); cold-start relies
        # on the demo prior and on active probe tool calls.
        if step % 3 == 0:
            obs_updates = {}
            for j in range(N_AGENTS):
                obs_updates[j] = passive_obs(rng, true_intents[j], pos[j])
            new_b = [[None] * N_AGENTS for _ in range(N_AGENTS)]
            for i in range(N_AGENTS):
                for j in range(N_AGENTS):
                    if i == j:
                        new_b[i][j] = b[i][j]
                    else:
                        new_b[i][j] = bayes_update(b[i][j], obs_updates[j],
                                                   pos[j], SIGMA_PASSIVE)
            for j in range(N_AGENTS):
                fused = [0.0] * K
                for k in range(K):
                    ss = 0.0
                    for i in range(N_AGENTS):
                        if i != j:
                            ss += math.log(new_b[i][j][k] + 1e-12)
                    fused[k] = math.exp(ss)
                fused = normalize(fused)
                for i in range(N_AGENTS):
                    if i != j:
                        new_b[i][j] = fused
            b = new_b
        if step == 5:
            early_H = sum(entropy(b[0][j]) for j in range(1, N_AGENTS)) / (N_AGENTS - 1)

        # ---- world model predictions & risk ----
        risk = [0.0] * N_AGENTS
        uncertainty = [0.0] * N_AGENTS
        for i in range(N_AGENTS):
            # own predicted trajectory toward own goal
            own_dir = goal_direction(pos[i], true_intents[i])
            own_traj = []
            for h in range(1, wm.horizon + 1):
                own_traj.append((pos[i][0] + math.cos(own_dir) * SPEED * DT * h,
                                 pos[i][1] + math.sin(own_dir) * SPEED * DT * h))
            max_risk = 0.0
            max_u = 0.0
            for j in range(N_AGENTS):
                if i == j:
                    continue
                bi = b[i][j]
                mean, var = wm.predict_mixture(pos[j], bi)
                for h in range(wm.horizon):
                    d = math.hypot(own_traj[h][0] - mean[h][0],
                                   own_traj[h][1] - mean[h][1])
                    # risk high when predicted distance is small; epistemic
                    # spreading reduces confidence in the avoidance decision
                    r = math.exp(-(d / 0.9) ** 2)
                    max_risk = max(max_risk, r)
                    max_u = max(max_u, var[h])
            risk[i] = max_risk
            uncertainty[i] = max_u + wm.dynamics_uncertainty

        if False:
            print(step, "risk", [round(x,2) for x in risk], "u", [round(x,2) for x in uncertainty])
        # ---- tool-calling policy (per agent, shared middleware cache) ----
        decisions = [None] * N_AGENTS
        used_budget = 0
        for i in range(N_AGENTS if mode != "dim_mw" else 0):
            if reached[i]:
                decisions[i] = []
                continue
            budget = BUDGET
            chosen = []
            candidates = {}
            # score each tool with world-model predicted value-of-information
            for j in range(N_AGENTS):
                if j == i:
                    continue
                bi = b[i][j]
                H = entropy(bi)
                # value of probing peer j: expected entropy reduction
                eh = expected_entropy_after_probe(bi, pos[j])
                voi = max(0.0, H - eh)
                # risk-weighted: uncertainty matters when predicted conflict
                candidates[("probe", j)] = (voi * (1.0 + 2.0 * risk[i])
                                            - 0.35 * TOOLS["probe"]["cost"])
            candidates[("wm", None)] = (risk[i] * (1.0 + 0.6 * uncertainty[i])
                                        - 0.30 * TOOLS["wm"]["cost"])
            conflict = sum(1 for j in range(N_AGENTS)
                           if j != i and math.hypot(pos[i][0] - pos[j][0],
                                                    pos[i][1] - pos[j][1]) < 1.7)
            candidates[("alloc", None)] = (0.45 * conflict /
                                           max(1, N_AGENTS - 1)
                                           * (1.0 - 0.25 * entropy(
                                               next(b[i][j] for j in range(N_AGENTS)
                                                    if j != i)))
                                           - 0.32 * TOOLS["alloc"]["cost"])
            candidates[("mem", None)] = (0.32 + 0.25 * (1.0 - risk[i])
                                         - 0.34 * TOOLS["mem"]["cost"])
            candidates[("verify", None)] = (risk[i] * (1.0 - risk[i]) * 1.6
                                            + 0.25 * risk[i]
                                            - 0.36 * TOOLS["verify"]["cost"])

            # intent-conditioned cache lookup (middleware result reuse)
            for (tool, arg), sc in candidates.items():
                if mode in ("wmt", "fixed", "no_demo", "no_cache"):
                    if mode != "no_cache":
                        ik = None
                        if tool in ("wm", "mem", "alloc", "verify"):
                            key = (i, tool, intent_key(i, b))
                            if cache.get(key, 0) > 0:
                                candidates[(tool, arg)] = sc + 0.30  # cached bonus
            # deterministic greedy by score, tie-break stable
            ordered = sorted(candidates.items(), key=lambda kv: -kv[1])
            for (tool, arg), sc in ordered:
                info = TOOLS[tool]
                cached = False
                if mode != "no_cache" and tool in ("wm", "mem", "alloc", "verify"):
                    key = (i, tool, intent_key(i, b))
                    if cache.get(key, 0) > 0:
                        cached = True
                if cached:
                    if cache.get(key, 0) > 0:
                        cache[key] -= 1
                    if len(chosen) >= 3:
                        continue
                    cache_hits += 1
                    chosen.append((tool, arg, True, True))
                    continue
                if sc <= 0.0 and mode != "fixed":
                    continue
                if info["cost"] > budget:
                    continue
                budget -= info["cost"]
                used_budget += info["cost"]
                chosen.append((tool, arg, False, False))
            decisions[i] = chosen

        # Fixed baseline ignores scores: static priority order, spend budget
        if mode == "fixed":
            for i in range(N_AGENTS):
                if reached[i]:
                    continue
                budget = BUDGET
                chosen = []
                for tool, arg in [("probe", (i + 1) % N_AGENTS),
                                  ("wm", None), ("alloc", None),
                                  ("mem", None), ("verify", None)]:
                    if TOOLS[tool]["cost"] <= budget:
                        budget -= TOOLS[tool]["cost"]
                        used_budget += TOOLS[tool]["cost"]
                        chosen.append((tool, arg, False, False))
                decisions[i] = chosen

        # ---- execute tools ----
        boosts = [0.0] * N_AGENTS
        hold = [False] * N_AGENTS
        avoidance = [None] * N_AGENTS
        for i in range(N_AGENTS):
            if mode == "dim_mw" or mode == "no_tools":
                decisions[i] = []
            for tool, arg, cached, _ in decisions[i]:
                ok = True
                if not cached:
                    total_calls += 1
                    tool_counts[tool] += 1
                    ok = rng.random() < TOOLS[tool]["p"]
                    if ok:
                        rel[tool][0] += 1
                    else:
                        rel[tool][1] += 1
                if ok:
                    if tool == "probe" and not cached:
                        j = arg
                        y = probe_obs(rng, true_intents[j], pos[j])
                        nb = bayes_update(b[i][j], y, pos[j], SIGMA_PROBE)
                        b[i][j] = nb
                        for i2 in range(N_AGENTS):
                            if i2 not in (i, j):
                                b[i2][j] = nb
                    elif tool == "wm":
                        avoidance[i] = True
                    elif tool == "alloc":
                        alloc_ttl = 3
                        alloc_priority = [i] + [
                            q for q in range(N_AGENTS) if q != i]
                    elif tool == "mem":
                        boosts[i] = 3
                    elif tool == "verify":
                        if risk[i] > 0.35 and step - last_hold[i] >= 3:
                            hold[i] = True
                            last_hold[i] = step
                if (ok and not cached and mode != "no_cache"
                        and tool in ("wm", "mem", "alloc", "verify")):
                    cache[(i, tool, intent_key(i, b))] = 4
        tool_log.append(used_budget)

        # ---- integrate dynamics ----
        new_pos = []
        for i in range(N_AGENTS):
            if reached[i]:
                new_pos.append(pos[i][:])
                continue
            gx, gy = GOALS[true_intents[i]]
            dx, dy = gx - pos[i][0], gy - pos[i][1]
            d = math.hypot(dx, dy) + 1e-9
            ux, uy = dx / d, dy / d

            # world-model lookahead gives an avoidance vector away from the
            # predicted closest peer position
            if avoidance[i]:
                best = None
                for j in range(N_AGENTS):
                    if j == i:
                        continue
                    mean, _ = wm.predict_mixture(pos[j], b[i][j])
                    for h in range(wm.horizon):
                        dd = math.hypot(pos[i][0] + ux * SPEED * DT * (h + 1)
                                        - mean[h][0],
                                        pos[i][1] + uy * SPEED * DT * (h + 1)
                                        - mean[h][1])
                        if best is None or dd < best[0]:
                            best = (dd, mean[h])
                if best is not None and best[0] < 1.2:
                    ax = pos[i][0] - best[1][0]
                    ay = pos[i][1] - best[1][1]
                    an = math.hypot(ax, ay) + 1e-9
                    ux = 0.55 * ux + 0.75 * ax / an
                    uy = 0.55 * uy + 0.75 * ay / an
                    n = math.hypot(ux, uy) + 1e-9
                    ux, uy = ux / n, uy / n

            # reactive peer avoidance (all variants have this base safety)
            if not hold[i]:
                for j in range(N_AGENTS):
                    if j == i:
                        continue
                    ddx = pos[i][0] - pos[j][0]
                    ddy = pos[i][1] - pos[j][1]
                    dd = math.hypot(ddx, ddy) + 1e-9
                    if dd < PEER_AVOID_R:
                        w = (PEER_AVOID_R - dd) / PEER_AVOID_R
                        ux += 0.8 * w * ddx / dd
                        uy += 0.8 * w * ddy / dd
                n = math.hypot(ux, uy) + 1e-9
                ux, uy = ux / n, uy / n

            # allocator priority: lower-priority agent yields near peers
            speed_i = SPEED
            if alloc_ttl > 0 and not hold[i]:
                rank = alloc_priority.index(i) if i in alloc_priority else 0
                near = any(j != i and math.hypot(pos[i][0] - pos[j][0],
                                                 pos[i][1] - pos[j][1]) < 1.1
                           for j in range(N_AGENTS))
                if near and rank < (len(alloc_priority) - 1):
                    speed_i *= 0.35
            if boosts[i] > 0:
                boosts[i] -= 1
                speed_i *= 1.18
            if hold[i]:
                speed_i = 0.0

            vx, vy = ux * speed_i, uy * speed_i
            nx = pos[i][0] + vx * DT + gauss(rng, 0, 0.008)
            ny = pos[i][1] + vy * DT + gauss(rng, 0, 0.008)
            vel[i] = [vx, vy]
            wm.update_residual((pos[i][0] + vx * DT, pos[i][1] + vy * DT),
                               (nx, ny))
            new_pos.append([nx, ny])

        # collision check (only among agents not yet arrived; finished stay put)
        collided = False
        for i in range(N_AGENTS):
            for j in range(i + 1, N_AGENTS):
                if math.hypot(new_pos[i][0] - new_pos[j][0],
                              new_pos[i][1] - new_pos[j][1]) < COLLISION_R:
                    collided = True
        pos = new_pos
        if collided:
            collisions += 1
            break

        for i in range(N_AGENTS):
            if not reached[i]:
                gx, gy = GOALS[true_intents[i]]
                if math.hypot(pos[i][0] - gx, pos[i][1] - gy) < SUCCESS_R:
                    reached[i] = True
        if all(reached):
            finished_step = step + 1
            break

    if False:
        pass
    success = all(reached) and collisions == 0
    final_entropy = sum(entropy(b[0][j]) for j in range(1, N_AGENTS)) / max(1, N_AGENTS - 1)
    return {
        "success": 1.0 if success else 0.0,
        "collisions": collisions,
        "steps": finished_step if finished_step is not None else HORIZON,
        "calls": total_calls,
        "budget": sum(tool_log) / max(1, len(tool_log)),
        "H": final_entropy,
        "cache_hits": cache_hits,
        "early_H": early_H,
        "tool_counts": tool_counts,
        "rel": {t: rel[t][0] / (rel[t][0] + rel[t][1]) for t in TOOLS},
    }


def evaluate(mode, seeds=20):
    rows = [run_episode(s, mode) for s in range(seeds)]
    n = len(rows)
    return {
        "mode": mode,
        "success": sum(r["success"] for r in rows) / n,
        "collisions": sum(r["collisions"] for r in rows) / n,
        "steps": sum(r["steps"] for r in rows) / n,
        "calls": sum(r["calls"] for r in rows) / n,
        "budget": sum(r["budget"] for r in rows) / n,
        "H": sum(r["H"] for r in rows) / n,
        "cache_hits": sum(r["cache_hits"] for r in rows) / n,
        "early_H": sum(r["early_H"] for r in rows) / n,
        "tool_counts": {t: sum(r["tool_counts"][t] for r in rows) / n
                        for t in TOOLS},
    }


if __name__ == "__main__":
    modes = ["wmt", "dim_mw", "fixed", "no_demo", "no_cache"]
    print(f"{'mode':<10}{'success':>9}{'collisions':>12}{'steps':>8}"
          f"{'calls':>8}{'budget':>8}{'H5':>8}{'cache':>8}")
    for m in modes:
        r = evaluate(m, seeds=20)
        print(f"{r['mode']:<10}{r['success']:>9.2f}{r['collisions']:>12.2f}"
              f"{r['steps']:>8.1f}{r['calls']:>8.1f}{r['budget']:>8.1f}"
              f"{r['early_H']:>8.2f}{r['cache_hits']:>8.1f}  {r['tool_counts']}")
