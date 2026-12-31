#!/usr/bin/env python3
"""ANFM Round-1 deterministic synthetic benchmark.

ANFM = Autonomous Navigation Flow Matching:
  (A) goal-conditioned multimodal flow-matching policy (fork disambiguation)
  (B) barrier / conformal safety gating under moving obstacles
  (C) receding-horizon replanning over long-horizon corridors

All numbers come from deterministic synthetic surrogates (pure stdlib),
intended to falsify structural claims, not to claim real-robot results.

Run:
  python3 anfm_r1.py --mode all
"""

from __future__ import annotations

import argparse
import math
import random
from typing import Dict, List, Sequence, Tuple

SEED = 20261230


def clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def mean(xs: Sequence[float]) -> float:
    return sum(xs) / max(1, len(xs))


def norm(x: float, y: float) -> float:
    return math.hypot(x, y)


def quantile(xs: Sequence[float], q: float) -> float:
    ys = sorted(xs)
    if not ys:
        return 0.0
    idx = clamp(q * (len(ys) - 1), 0.0, len(ys) - 1)
    lo = int(math.floor(idx))
    hi = int(math.ceil(idx))
    if lo == hi:
        return ys[lo]
    w = idx - lo
    return ys[lo] * (1.0 - w) + ys[hi] * w


# ---------------------------------------------------------------------------
# A. Multimodal fork: flow matching vs MSE / Gaussian BC
# ---------------------------------------------------------------------------
class MixtureFlow2D:
    """Exact linear-interpolation CFM velocity field for a 2-D Gaussian mixture.

    Target p1 = sum_k pi_k N(mu_k, sigma^2 I); source p0 = N(0, I).
    x_t = (1-t) x_0 + t x_1 has closed-form conditional velocity
      E[x1 - x0 | x_t, k] = mu_k + ((t sigma^2 - (1-t))/s_k^2)(x_t - t mu_k),
      s_k^2 = (1-t)^2 + t^2 sigma^2,
    weighted by component responsibility.
    """

    def __init__(self, means: Sequence[Tuple[float, float]], sigma: float = 0.06,
                 weights: Sequence[float] | None = None):
        self.means = list(means)
        self.sigma = sigma
        n = len(self.means)
        self.weights = list(weights) if weights is not None else [1.0 / n] * n

    def _log_component(self, x: Tuple[float, float], mean: Tuple[float, float],
                       s2: float) -> float:
        dx = x[0] - mean[0]
        dy = x[1] - mean[1]
        return -0.5 * (dx * dx + dy * dy) / s2 - math.log(s2)

    def velocity(self, x: Tuple[float, float], t: float) -> Tuple[float, float]:
        s2 = (1.0 - t) ** 2 + (t * self.sigma) ** 2
        logps = []
        for w, mu in zip(self.weights, self.means):
            mean_t = (t * mu[0], t * mu[1])
            logps.append(math.log(w) + self._log_component(x, mean_t, s2))
        m = max(logps)
        exps = [math.exp(z - m) for z in logps]
        z = sum(exps)
        resp = [e / z for e in exps]

        coef = (t * self.sigma ** 2 - (1.0 - t)) / s2
        vx = vy = 0.0
        for r, mu in zip(resp, self.means):
            mx, my = t * mu[0], t * mu[1]
            ux = mu[0] + coef * (x[0] - mx)
            uy = mu[1] + coef * (x[1] - my)
            vx += r * ux
            vy += r * uy
        return vx, vy

    def sample(self, rng: random.Random, nfe: int = 10) -> Tuple[float, float]:
        x = (rng.gauss(0.0, 1.0), rng.gauss(0.0, 1.0))
        dt = 1.0 / nfe
        for step in range(nfe):
            t = step * dt
            vx, vy = self.velocity(x, t)
            x = (x[0] + dt * vx, x[1] + dt * vy)
        return x


def seg_point_dist(a: Tuple[float, float], b: Tuple[float, float],
                   o: Tuple[float, float]) -> float:
    ax, ay = a
    bx, by = b
    ox, oy = o
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    if L2 < 1e-12:
        return norm(ax - ox, ay - oy)
    u = clamp(((ox - ax) * dx + (oy - ay) * dy) / L2, 0.0, 1.0)
    px, py = ax + u * dx, ay + u * dy
    return norm(px - ox, py - oy)


def path_is_safe(start: Tuple[float, float], wp: Tuple[float, float],
                 goal: Tuple[float, float], obstacle=(0.0, 0.0),
                 radius: float = 0.32) -> bool:
    c1 = seg_point_dist(start, wp, obstacle)
    c2 = seg_point_dist(wp, goal, obstacle)
    return min(c1, c2) > radius


def run_fork(n: int = 600, nfe: int = 10, seed: int = SEED) -> Dict[str, float]:
    rng = random.Random(seed * 17 + 1)
    start = (-0.8, 0.0)
    goal = (0.8, 0.0)
    mu_pos = (0.0, 0.55)
    mu_neg = (0.0, -0.55)
    flow = MixtureFlow2D([mu_pos, mu_neg], sigma=0.055)
    # Gaussian BC on the marginal: mean 0, total std = sqrt(0.55^2 + 0.055^2)
    g_sigma = math.hypot(0.55, 0.055)

    succ = {"flow": 0, "mse": 0, "gaussian_bc": 0}
    coll = {"flow": 0, "mse": 0, "gaussian_bc": 0}
    side_counts = {"flow_pos": 0, "flow_neg": 0,
                   "gauss_pos": 0, "gauss_neg": 0}
    for _ in range(n):
        wp_flow = flow.sample(rng, nfe=nfe)
        ok = path_is_safe(start, wp_flow, goal)
        succ["flow"] += int(ok)
        coll["flow"] += int(not ok)
        side_counts["flow_pos" if wp_flow[1] >= 0 else "flow_neg"] += 1

        wp_mse = (0.0, 0.0)
        ok_mse = path_is_safe(start, wp_mse, goal)
        succ["mse"] += int(ok_mse)
        coll["mse"] += int(not ok_mse)

        wp_g = (rng.gauss(0.0, 0.055), rng.gauss(0.0, g_sigma))
        ok_g = path_is_safe(start, wp_g, goal)
        succ["gaussian_bc"] += int(ok_g)
        coll["gaussian_bc"] += int(not ok_g)
        side_counts["gauss_pos" if wp_g[1] >= 0 else "gauss_neg"] += 1

    return {
        "flow_success": succ["flow"] / n,
        "mse_success": succ["mse"] / n,
        "gaussian_success": succ["gaussian_bc"] / n,
        "flow_collision": coll["flow"] / n,
        "gaussian_collision": coll["gaussian_bc"] / n,
        "flow_mode_balance": min(side_counts["flow_pos"], side_counts["flow_neg"]) / n,
        "flow_pos_frac": side_counts["flow_pos"] / n,
    }


# ---------------------------------------------------------------------------
# B. Dynamic obstacle corridor: conformal safety margin + barrier/replan
# ---------------------------------------------------------------------------
DT = 0.1
SPEED = 1.2
ROBOT_R = 0.12
OBS_R = 0.30
COLLISION_DIST = ROBOT_R + OBS_R
Y_LO, Y_HI = 0.6, 5.4


def obs_position(obs: Dict[str, float], t: float) -> Tuple[float, float]:
    lo, hi = Y_LO + obs["r"], Y_HI - obs["r"]
    span = hi - lo
    period = 2.0 * span / abs(obs["vy"])
    phase = (obs["y0"] - lo + obs["vy"] * t) % (2.0 * span)
    if phase <= span:
        y = lo + phase
    else:
        y = hi - (phase - span)
    return obs["x"], y


def make_corridor_scenario(rng: random.Random) -> Dict:
    start = (0.8, 3.0 + rng.uniform(-0.35, 0.35))
    goal = (9.2, 3.0 + rng.uniform(-0.45, 0.45))
    obstacles = []
    for i, x in enumerate((4.2 + rng.uniform(-0.25, 0.25),
                           6.7 + rng.uniform(-0.25, 0.25))):
        vy = rng.choice([-1.0, 1.0]) * rng.uniform(0.65, 1.05)
        obstacles.append({
            "x": x, "y0": rng.uniform(Y_LO + OBS_R, Y_HI - OBS_R),
            "vy": vy, "r": OBS_R,
        })
    return {"start": start, "goal": goal, "obstacles": obstacles}


def nominal_velocity(p: Tuple[float, float], goal: Tuple[float, float]) -> Tuple[float, float]:
    dx, dy = goal[0] - p[0], goal[1] - p[1]
    d = norm(dx, dy)
    if d < 1e-6:
        return 0.0, 0.0
    return SPEED * dx / d, SPEED * dy / d


def predict_min_clearance(p: Tuple[float, float], v: Tuple[float, float],
                          obstacles: List[Dict[str, float]], now: float,
                          horizon: float = 1.6, steps: int = 16) -> float:
    best = 1e9
    for k in range(1, steps + 1):
        t = k * DT
        if t > horizon + 1e-9:
            break
        px = p[0] + v[0] * t
        py = p[1] + v[1] * t
        for obs in obstacles:
            ox, oy = obs_position(obs, now + t)
            c = norm(px - ox, py - oy) - COLLISION_DIST
            if c < best:
                best = c
    return best


def rotate(vx: float, vy: float, angle: float) -> Tuple[float, float]:
    c, s = math.cos(angle), math.sin(angle)
    return vx * c - vy * s, vx * s + vy * c


def best_avoid_velocity(p: Tuple[float, float], goal: Tuple[float, float],
                        obstacles: List[Dict[str, float]], now: float,
                        margin: float, candidate_mode: bool = False) -> Tuple[float, float]:
    vx, vy = nominal_velocity(p, goal)
    if norm(vx, vy) < 1e-6:
        return 0.0, 0.0
    if not candidate_mode:
        # greedy: push perpendicular away from the closest predicted obstacle
        best_obs = None
        best_t = 0.0
        best_c = 1e9
        for obs in obstacles:
            for k in range(1, 10):
                t = k * DT
                ox, oy = obs_position(obs, now + t)
                px, py = p[0] + vx * t, p[1] + vy * t
                c = norm(px - ox, py - oy) - COLLISION_DIST
                if c < best_c:
                    best_c, best_obs, best_t = c, obs, t
        if best_c >= margin:
            return vx, vy
        ox, oy = obs_position(best_obs, now + best_t) if best_obs else (p[0], p[1])
        px, py = p[0] + vx * best_t, p[1] + vy * best_t
        rx, ry = px - ox, py - oy
        rn = norm(rx, ry)
        if rn < 1e-6:
            rx, ry, rn = -vy, vx, norm(vx, vy)
        # away vector, blend with goal direction
        ax, ay = rx / rn, ry / rn
        speed = norm(vx, vy)
        return 0.35 * vx + 0.65 * speed * ax, 0.35 * vy + 0.65 * speed * ay

    # candidate MPC: choose least-deviating velocity that keeps margin
    base_angle = math.atan2(vy, vx)
    best_v = (0.0, 0.0)
    best_score = -1e9
    for mag in (1.0, 0.75, 0.5, 0.3):
        for deg in (0, 20, -20, 40, -40, 65, -65, 90, -90):
            ang = base_angle + math.radians(deg)
            cvx = mag * SPEED * math.cos(ang)
            cvy = mag * SPEED * math.sin(ang)
            c_pred = predict_min_clearance(p, (cvx, cvy), obstacles, now)
            safe = c_pred - margin >= 0.0
            # progress + low deviation; heavily penalize unsafe
            prog = (cvx * math.cos(base_angle) + cvy * math.sin(base_angle)) / SPEED
            dev = abs(deg) / 90.0
            score = prog - 0.25 * dev + (10.0 if safe else 0.0) + min(c_pred - margin, 0.5)
            if score > best_score:
                best_score = score
                best_v = (cvx, cvy)
    return best_v


def simulate_corridor(strategy: str, scenario: Dict, rng: random.Random,
                      margin: float, max_steps: int = 140) -> Dict[str, float]:
    p = scenario["start"]
    goal = scenario["goal"]
    obstacles = scenario["obstacles"]
    t = 0.0
    succ = False
    collided = False
    time_to_goal = 0.0
    dv_sum = 0.0
    prev_v = (0.0, 0.0)
    for step in range(max_steps):
        v_nom = nominal_velocity(p, goal)
        if strategy == "unguarded":
            v = v_nom
        elif strategy == "fixed":
            v = best_avoid_velocity(p, goal, obstacles, t, margin, candidate_mode=False)
        elif strategy == "adaptive":
            v = best_avoid_velocity(p, goal, obstacles, t, margin, candidate_mode=True)
        elif strategy == "full":
            v = best_avoid_velocity(p, goal, obstacles, t, margin, candidate_mode=True)
            # extra barrier projection on post-step state: if a small step is unsafe,
            # fall back to pure repulsion from the nearest obstacle.
            c_now = predict_min_clearance(p, v, obstacles, t)
            if c_now - margin < 0.0:
                v = best_avoid_velocity(p, goal, obstacles, t, margin + 0.08,
                                        candidate_mode=False)
        else:
            raise ValueError(strategy)

        # flow sampling / execution perturbation
        nvx = v[0] + rng.gauss(0.0, 0.055)
        nvy = v[1] + rng.gauss(0.0, 0.055)
        d = norm(nvx, nvy)
        if d > 1.4:
            nvx, nvy = 1.4 * nvx / d, 1.4 * nvy / d
        p = (p[0] + nvx * DT, p[1] + nvy * DT)
        t += DT
        dv_sum += norm(nvx - prev_v[0], nvy - prev_v[1])
        prev_v = (nvx, nvy)

        # collision against true obstacle positions
        for obs in obstacles:
            ox, oy = obs_position(obs, t)
            if norm(p[0] - ox, p[1] - oy) < COLLISION_DIST:
                collided = True
                break
        if collided:
            break
        if norm(goal[0] - p[0], goal[1] - p[1]) < 0.25:
            succ = True
            time_to_goal = t
            break

    return {
        "success": float(succ),
        "collision": float(collided),
        "time": time_to_goal if succ else max_steps * DT,
        "dv": dv_sum / max(1, step + 1),
    }


def calibrate_margin(margin_alpha: float = 0.10) -> float:
    rng = random.Random(SEED * 31 + 5)
    scores = []
    for _ in range(120):
        sc = make_corridor_scenario(rng)
        p = sc["start"]
        goal = sc["goal"]
        obs = sc["obstacles"]
        v = nominal_velocity(p, goal)
        pred = predict_min_clearance(p, v, obs, 0.0)
        # actual clearance if following nominal velocity with execution noise
        actual = 1e9
        px, py = p
        for step in range(16):
            nvx = v[0] + rng.gauss(0.0, 0.055)
            nvy = v[1] + rng.gauss(0.0, 0.055)
            px += nvx * DT
            py += nvy * DT
            tt = (step + 1) * DT
            for ob in obs:
                ox, oy = obs_position(ob, tt)
                actual = min(actual, norm(px - ox, py - oy) - COLLISION_DIST)
        scores.append(pred - actual)
    return quantile(scores, 1.0 - margin_alpha)


def run_corridor(n: int = 300, seed: int = SEED) -> Dict[str, float]:
    rng = random.Random(seed * 23 + 7)
    scenarios = [make_corridor_scenario(rng) for _ in range(n)]
    q = calibrate_margin(0.10)
    configs = {
        "unguarded": 0.0,
        "fixed_inflation": 0.35,
        "conformal_adaptive": q,
        "anfm_full": q,
    }
    out = {"conformal_q": q}
    for label, margin in configs.items():
        strat = {"fixed_inflation": "fixed", "conformal_adaptive": "adaptive",
                 "anfm_full": "full"}.get(label, label)
        rs = random.Random(seed * 41 + 13)
        res = [simulate_corridor(strat, sc, rs, margin) for sc in scenarios]
        out[label] = {
            "success": mean([r["success"] for r in res]),
            "collision": mean([r["collision"] for r in res]),
            "time": mean([r["time"] for r in res]),
            "dv": mean([r["dv"] for r in res]),
        }
    return out


# ---------------------------------------------------------------------------
# C. Long-horizon staircase corridor: open-loop vs receding-horizon replanning
# ---------------------------------------------------------------------------
def staircase_waypoints(turns: int) -> List[Tuple[float, float]]:
    pts = [(0.0, 0.0)]
    x, y = 0.0, 0.0
    for i in range(turns):
        if i % 2 == 0:
            y += 4.0
        else:
            x += 4.0
        pts.append((x, y))
    return pts


def point_polyline_dist(p: Tuple[float, float],
                        pts: Sequence[Tuple[float, float]]) -> float:
    best = 1e9
    for a, b in zip(pts[:-1], pts[1:]):
        best = min(best, seg_point_dist(a, b, p))
    return best


def project_on_polyline(p: Tuple[float, float],
                        pts: Sequence[Tuple[float, float]]) -> float:
    """Return arclength of closest projection of p onto polyline pts."""
    best_d = 1e9
    best_s = 0.0
    acc = 0.0
    for a, b in zip(pts[:-1], pts[1:]):
        ax, ay = a
        bx, by = b
        dx, dy = bx - ax, by - ay
        L2 = dx * dx + dy * dy
        L = math.sqrt(L2)
        u = clamp(((p[0] - ax) * dx + (p[1] - ay) * dy) / max(L2, 1e-12), 0.0, 1.0)
        qx, qy = ax + u * dx, ay + u * dy
        d = norm(p[0] - qx, p[1] - qy)
        if d < best_d:
            best_d = d
            best_s = acc + u * L
        acc += L
    return best_s


def point_at_arclength(pts: Sequence[Tuple[float, float]], s: float) -> Tuple[float, float]:
    acc = 0.0
    for a, b in zip(pts[:-1], pts[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        if s <= acc + L or (b == pts[-1] and s <= acc + L + 1e-9):
            u = clamp((s - acc) / max(L, 1e-12), 0.0, 1.0)
            return a[0] + u * dx, a[1] + u * dy
        acc += L
    return pts[-1]


def simulate_long_horizon(turns: int, replan: bool, rng: random.Random,
                          sigma: float = 0.055, lookahead: float = 1.2,
                          corr: float = 0.55, max_time_scale: float = 1.8) -> bool:
    pts = staircase_waypoints(turns)
    path_len = 4.0 * turns
    max_steps = int(max_time_scale * path_len / (SPEED * DT))
    p = pts[0]
    plan_p = pts[0]
    for step in range(max_steps):
        cond = p if replan else plan_p
        s_cond = project_on_polyline(cond, pts)
        target = point_at_arclength(pts, min(s_cond + lookahead, path_len))
        dx, dy = target[0] - cond[0], target[1] - cond[1]
        d = norm(dx, dy)
        if d < 1e-6:
            vx, vy = 0.0, 0.0
        else:
            vx, vy = SPEED * dx / d, SPEED * dy / d
        plan_p = (plan_p[0] + vx * DT, plan_p[1] + vy * DT)
        p = (p[0] + vx * DT + rng.gauss(0.0, sigma),
             p[1] + vy * DT + rng.gauss(0.0, sigma))
        if point_polyline_dist(p, pts) > corr:
            return False
        s_now = project_on_polyline(p, pts)
        if s_now >= path_len - 0.25:
            return True
    return False


def run_long_horizon(n: int = 300, seed: int = SEED) -> Dict[str, Dict[str, float]]:
    out = {}
    for turns in (1, 2, 3, 4):
        res = {"open_loop": [], "replan": []}
        for trial in range(n):
            rng = random.Random(seed * 53 + turns * 10007 + trial)
            res["open_loop"].append(simulate_long_horizon(turns, False, rng))
            rng = random.Random(seed * 53 + turns * 10007 + trial)
            res["replan"].append(simulate_long_horizon(turns, True, rng))
        out[str(turns)] = {
            "open_loop": mean([float(x) for x in res["open_loop"]]),
            "replan": mean([float(x) for x in res["replan"]]),
        }
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", default="all", choices=["all", "a", "b", "c"])
    args = parser.parse_args()

    print("== ANFM (Autonomous Navigation Flow Matching) Round-1 benchmark ==")
    print(f"Seed={SEED}")
    if args.mode in ("all", "a"):
        a = run_fork()
        print("\n[A] Multimodal fork: waypoint mode selection (600 trials, obstacle r=0.32)")
        print(f"    flow-matching policy : success={a['flow_success']:.3f} "
              f"collision={a['flow_collision']:.3f} "
              f"mode_pos={a['flow_pos_frac']:.2f} mode_min={a['flow_mode_balance']:.2f}")
        print(f"    Gaussian BC (marginal): success={a['gaussian_success']:.3f} "
              f"collision={a['gaussian_collision']:.3f}")
        print(f"    MSE regression (mean) : success={a['mse_success']:.3f}")
    if args.mode in ("all", "b"):
        b = run_corridor()
        print(f"\n[B] Dynamic obstacle corridor (300 trials, conformal alpha=0.10, q={b['conformal_q']:.3f})")
        print("    strategy                 succ   coll   time(s)  dv/step")
        labels = ["unguarded", "fixed_inflation", "conformal_adaptive", "anfm_full"]
        for lab in labels:
            r = b[lab]
            print(f"    {lab:<23} {r['success']:.3f}  {r['collision']:.3f}  "
                  f"{r['time']:6.2f}   {r['dv']:.3f}")
        print(f"    conformal q = {b['conformal_q']:.3f}")
    if args.mode in ("all", "c"):
        c = run_long_horizon()
        print("\n[C] Long-horizon staircase corridor (300 trials/level, pos_noise=0.055, lookahead=1.2m)")
        print("    turns   open_loop_succ   replan_succ")
        for turns in ("1", "2", "3", "4"):
            print(f"    {turns:>5}   {c[turns]['open_loop']:.3f}            "
                  f"{c[turns]['replan']:.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
