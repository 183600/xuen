#!/usr/bin/env python3
"""DualWeave (Round 1): dual-arm + multi-robot coordination.

Inspiration words: 双臂协调 (dual-arm coordination), 多机器人协作 (multi-robot collaboration).

Builds on the Geo-Flex-GNN (R7) / DIM-MW (R6) line of work with a two-layer
coordination decomposition:
  * Outer layer (inter-robot): delay-compensated consensus with robust trust
    weights over a dynamic coordination graph, plus capacity-proportional
    wrench sharing.
  * Inner layer (intra-robot dual arm): a wrench-consistent projected-gradient
    allocator (WCA) enforcing shared-payload preload while respecting each
    arm's force capacity.

Pure standard library (math/random) so every number is reproducible.
"""

from __future__ import annotations

import math
import random
from typing import Dict, List, Tuple

SEED = 20261230
DT = 0.05
STEPS = 220
N_ROBOTS = 3
MASS = 3.0
INERTIA = 0.6
F_MAX = 1.0
F_PRELOAD = 0.22
SLIP_THRESHOLD = 0.70 * 2.0 * F_PRELOAD

# Two contact points per robot, expressed in payload body frame.
CONTACTS = [
    [(-0.40, 0.15), (-0.40, -0.15)],
    [(0.40, 0.15), (0.40, -0.15)],
    [(0.00, 0.40), (0.00, -0.40)],
]

CONDITIONS = {
    "nominal": dict(delay=0, bias=None, arm_fault=None),
    "comm_delay": dict(delay=6, bias=None, arm_fault=None),
    "sensor_bias": dict(delay=2, bias=0, arm_fault=None),
    "arm_fault": dict(delay=2, bias=None, arm_fault=1),
}

METHODS = {
    "B1_local": dict(comm="local", alloc="naive", share="fixed", trust=False, comp=False),
    "B2_leader": dict(comm="leader", alloc="wca", share="fixed", trust=False, comp=False),
    "B3_consensus": dict(comm="consensus", alloc="wca", share="capacity", trust=False, comp=True),
    "B4_no_cap": dict(comm="consensus", alloc="wca", share="fixed", trust=True, comp=True),
    "B5_dualweave": dict(comm="consensus", alloc="wca", share="capacity", trust=True, comp=True),
}


def rot(theta: float, x: float, y: float) -> Tuple[float, float]:
    c, s = math.cos(theta), math.sin(theta)
    return (c * x - s * y, s * x + c * y)


def norm2(v: Tuple[float, float]) -> float:
    return math.hypot(v[0], v[1])


def ref_trajectory(k: int) -> Dict[str, float]:
    """Smooth reference pose + velocity from s=0 to s=1."""
    def pose(s: float) -> Tuple[float, float, float]:
        s = max(0.0, min(1.0, s))
        x = 4.0 * (3 * s * s - 2 * s ** 3)
        bump = math.sin(math.pi * s)
        y = 0.65 * math.sin(2 * math.pi * s) * bump
        th = 0.14 * math.sin(2 * math.pi * s) * bump
        return x, y, th

    s = k / (STEPS - 1)
    dt_s = 1.0 / (STEPS - 1)
    x, y, th = pose(s)
    x2, y2, th2 = pose(min(1.0, s + dt_s))
    x0, y0, th0 = pose(max(0.0, s - dt_s))
    ds = min(1.0, s + dt_s) - max(0.0, s - dt_s)
    if ds < 1e-9:
        vx = vy = om = 0.0
    else:
        vx = (x2 - x0) / ds * dt_s / DT
        vy = (y2 - y0) / ds * dt_s / DT
        om = (th2 - th0) / ds * dt_s / DT
    return dict(x=x, y=y, th=th, vx=vx, vy=vy, om=om)


class Payload:
    def __init__(self) -> None:
        self.x = 0.0
        self.y = 0.0
        self.th = 0.0
        self.vx = 0.0
        self.vy = 0.0
        self.om = 0.0

    def step(self, wrench: Tuple[float, float, float], noise: Tuple[float, float, float]) -> None:
        fx, fy, mz = wrench
        fx += noise[0]
        fy += noise[1]
        mz += noise[2]
        ax, ay, alpha = fx / MASS, fy / MASS, mz / INERTIA
        self.vx = (self.vx + ax * DT) * 0.998
        self.vy = (self.vy + ay * DT) * 0.998
        self.om = (self.om + alpha * DT) * 0.995
        self.x += self.vx * DT
        self.y += self.vy * DT
        self.th += self.om * DT


def wrench_matrix(contact_world: Tuple[float, float]) -> Tuple[List[List[float]], List[List[float]]]:
    rx, ry = contact_world
    return ([1.0, 0.0], [0.0, 1.0]), [-ry, rx]


class WrenchAllocator:
    """Projected gradient allocator for a dual-arm robot.

    Solves:
      min_f  0.5 * sum_i |f_i|^2 / c_i
             + lambda_w/2 * || A(theta) f - w_des ||^2
             + rho/2 * sum_i [f_pre - <f_i, inward_i>]_+^2
             + mu/2 * || f - f_prev ||^2
      s.t.   |f_i| <= c_i
    """

    def __init__(self, knee: float = 0.22) -> None:
        self.knee = knee  # notch experiment parameter kept simple

    def allocate(self, theta: float, caps: List[float], w_des: Tuple[float, float, float],
                 f_prev: List[List[float]], naive: bool, iters: int = 14) -> List[List[float]]:
        contacts = CONTACTS_KEEP[self.robot_id]  # type: ignore[name-defined]
        world = [rot(theta, bx, by) for bx, by in contacts]
        A = []
        inward = []
        for (rx, ry) in world:
            A.append(([1.0, 0.0], [0.0, 1.0], [-ry, rx]))
            rn = math.hypot(rx, ry) + 1e-9
            inward.append((-rx / rn, -ry / rn))

        f = [[f_prev[0][0], f_prev[0][1]], [f_prev[1][0], f_prev[1][1]]]

        # Fused wrench target may be split 50/50 across this robot's two arms.
        lam = 2.0
        rho = 0.0 if naive else 1.8
        mu = 0.0 if naive else 0.03
        force_reg = 0.0 if naive else 0.015
        lr = 0.055

        for _ in range(iters):
            # net wrench from current forces
            wx = f[0][0] + f[1][0]
            wy = f[0][1] + f[1][1]
            wz = (A[0][2][0] * f[0][0] + A[0][2][1] * f[0][1]
                  + A[1][2][0] * f[1][0] + A[1][2][1] * f[1][1])
            ex, ey, ez = wx - w_des[0], wy - w_des[1], wz - w_des[2]
            for i in range(2):
                fx, fy = f[i]
                gx = force_reg * fx / max(caps[i], 1e-3)
                gy = force_reg * fy / max(caps[i], 1e-3)
                # wrench term A_i^T * err
                gx += lam * ex
                gy += lam * ey
                gx += lam * A[i][2][0] * ez
                gy += lam * A[i][2][1] * ez
                # smoothness
                gx += mu * (fx - f_prev[i][0])
                gy += mu * (fy - f_prev[i][1])
                # preload penalty
                if rho > 0.0:
                    n = fx * inward[i][0] + fy * inward[i][1]
                    short = F_PRELOAD - n
                    if short > 0.0:
                        gx += -rho * short * inward[i][0]
                        gy += -rho * short * inward[i][1]
                fx -= lr * gx
                fy -= lr * gy
                mag = math.hypot(fx, fy)
                cap = max(caps[i], 0.0)
                if mag > cap and mag > 1e-12:
                    fx *= cap / mag
                    fy *= cap / mag
                f[i][0], f[i][1] = fx, fy
        return f


# Allocator instances are given a robot id dynamically to avoid per-call state.
class RobotAllocator(WrenchAllocator):
    def __init__(self, robot_id: int, naive: bool) -> None:
        super().__init__()
        self.robot_id = robot_id
        self.naive = naive

    def allocate_for(self, theta: float, caps: List[float], w_des: Tuple[float, float, float],
                     f_prev: List[List[float]]) -> List[List[float]]:
        contacts = CONTACTS[self.robot_id]
        world = [rot(theta, bx, by) for bx, by in contacts]
        A = []
        inward = []
        for (rx, ry) in world:
            A.append(([1.0, 0.0], [0.0, 1.0], [-ry, rx]))
            rn = math.hypot(rx, ry) + 1e-9
            inward.append((-rx / rn, -ry / rn))
        f = [[f_prev[0][0], f_prev[0][1]], [f_prev[1][0], f_prev[1][1]]]
        naive = self.naive
        lam = 2.0
        rho = 0.0 if naive else 1.8
        mu = 0.0 if naive else 0.03
        force_reg = 0.0 if naive else 0.015
        lr = 0.055
        for _ in range(14):
            wx = f[0][0] + f[1][0]
            wy = f[0][1] + f[1][1]
            wz = (A[0][2][0] * f[0][0] + A[0][2][1] * f[0][1]
                  + A[1][2][0] * f[1][0] + A[1][2][1] * f[1][1])
            ex, ey, ez = wx - w_des[0], wy - w_des[1], wz - w_des[2]
            for i in range(2):
                fx, fy = f[i]
                gx = force_reg * fx / max(caps[i], 1e-3) + lam * ex + lam * A[i][2][0] * ez
                gy = force_reg * fy / max(caps[i], 1e-3) + lam * ey + lam * A[i][2][1] * ez
                gx += mu * (fx - f_prev[i][0])
                gy += mu * (fy - f_prev[i][1])
                if rho > 0.0:
                    n = fx * inward[i][0] + fy * inward[i][1]
                    short = F_PRELOAD - n
                    if short > 0.0:
                        gx += -rho * short * inward[i][0]
                        gy += -rho * short * inward[i][1]
                fx -= lr * gx
                fy -= lr * gy
                mag = math.hypot(fx, fy)
                cap = max(caps[i], 0.0)
                if mag > cap and mag > 1e-12:
                    fx *= cap / mag
                    fy *= cap / mag
                f[i][0], f[i][1] = fx, fy
        return f


def simulate(method: str, condition: str, rng: random.Random) -> Dict[str, float]:
    cfg_m = METHODS[method]
    cfg_c = CONDITIONS[condition]
    delay = cfg_c["delay"]
    bias_robot = cfg_c["bias"]
    fault_robot = cfg_c["arm_fault"]

    payload = Payload()
    # local robot state
    caps_true = [[F_MAX, F_MAX] for _ in range(N_ROBOTS)]
    caps_local = [[F_MAX, F_MAX] for _ in range(N_ROBOTS)]  # what each robot believes
    f_prev = [[[0.0, 0.0], [0.0, 0.0]] for _ in range(N_ROBOTS)]
    allocators = [RobotAllocator(r, naive=(cfg_m["alloc"] == "naive")) for r in range(N_ROBOTS)]

    # estimate state per robot
    est = [[0.0, 0.0, 0.0] for _ in range(N_ROBOTS)]
    vest = [[0.0, 0.0, 0.0] for _ in range(N_ROBOTS)]
    prev_meas = None
    last_meas = [[0.0, 0.0, 0.0] for _ in range(N_ROBOTS)]

    # communication buffers: sent[r][k] = message tuple
    sent: List[Dict[int, Dict[str, object]]] = [dict() for _ in range(N_ROBOTS)]
    belief = [[list(est[r]) for _ in range(N_ROBOTS)] for r in range(N_ROBOTS)]
    logw = [[0.0 for _ in range(N_ROBOTS)] for _ in range(N_ROBOTS)]
    caps_seen = [[F_MAX * 2 for _ in range(N_ROBOTS)] for _ in range(N_ROBOTS)]

    pos_err_sq = 0.0
    slip_steps = 0
    total_robot_steps = 0
    msgs = 0
    diverged = False
    goal = (4.0, 0.0)

    for k in range(STEPS):
        t = k * DT
        if fault_robot is not None and 60 <= k < 150:
            caps_true[fault_robot] = [0.20, 0.20]
        elif fault_robot is not None:
            caps_true[fault_robot] = [F_MAX, F_MAX]
        for r in range(N_ROBOTS):
            caps_local[r] = list(caps_true[r])

        ref = ref_trajectory(k)

        # --- local sensing ---
        meas = []
        for r in range(N_ROBOTS):
            mp = [payload.x + rng.gauss(0, 0.012),
                  payload.y + rng.gauss(0, 0.012),
                  payload.th + rng.gauss(0, 0.006)]
            if bias_robot is not None and r == bias_robot and k >= 40:
                mp[0] += 0.55
                mp[1] += 0.25
                mp[2] += 0.22
            meas.append(mp)
            # velocity estimate from measurement difference
            if prev_meas is not None:
                dv = [(mp[i] - prev_meas[r][i]) / DT for i in range(3)]
                vest[r][0] = 0.7 * vest[r][0] + 0.3 * dv[0]
                vest[r][1] = 0.7 * vest[r][1] + 0.3 * dv[1]
                vest[r][2] = 0.7 * vest[r][2] + 0.3 * dv[2]
            last_meas[r] = mp
        prev_meas = [list(m) for m in meas]

        # --- send messages (broadcast) ---
        for r in range(N_ROBOTS):
            msg = {
                "p": list(meas[r]),
                "v": list(vest[r]),
                "caps": list(caps_local[r]),
                "stamp": k,
            }
            sent[r][k] = msg
            if cfg_m["comm"] != "local":
                msgs += N_ROBOTS - 1

        # --- receive delayed messages ---
        def deliver(r: int, j: int, k: int):
            msg_k = k - delay
            if msg_k < 0:
                return None
            msg = sent[j].get(msg_k)
            return msg

        # --- perception / fusion ---
        fused: List[List[float]] = []
        for r in range(N_ROBOTS):
            if cfg_m["comm"] == "local":
                fused.append(list(meas[r]))
                continue
            # update knowledge about capacities from delayed messages
            for j in range(N_ROBOTS):
                if j == r:
                    caps_seen[r][j] = sum(caps_local[r])
                else:
                    msg = deliver(r, j, k)
                    if msg is not None:
                        caps_seen[r][j] = sum(msg["caps"])
            if cfg_m["comm"] == "leader":
                if r == 0:
                    fused.append(list(meas[0]))
                else:
                    msg = deliver(r, 0, k)
                    fused.append(list(msg["p"]) if msg is not None else list(meas[r]))
                continue
            # consensus updates
            belief[r][r] = list(meas[r])
            for j in range(N_ROBOTS):
                if j == r:
                    continue
                msg = deliver(r, j, k)
                if msg is None:
                    continue
                p = list(msg["p"])
                if cfg_m["comp"]:
                    p = [p[i] + msg["v"][i] * delay * DT for i in range(3)]
                belief[r][j] = p
            if cfg_m["trust"]:
                # Robust trust: sender j is downweighted if it disagrees with
                # the majority of currently held beliefs (pairwise agreement).
                eta = 0.18
                sigma_t = 0.18
                for j in range(N_ROBOTS):
                    dsum = 0.0
                    for l in range(N_ROBOTS):
                        if l == j:
                            continue
                        bj, bl = belief[r][j], belief[r][l]
                        d = math.sqrt((bj[0] - bl[0]) ** 2 + (bj[1] - bl[1]) ** 2
                                      + (0.5 * (bj[2] - bl[2])) ** 2)
                        dsum += d
                    dmean = dsum / (N_ROBOTS - 1)
                    score = -0.5 * (dmean / sigma_t) ** 2
                    logw[r][j] = (1 - eta) * logw[r][j] + eta * score
                mx = max(logw[r])
                ws = [math.exp(x - mx) for x in logw[r]]
                sw = sum(ws)
                ws = [x / sw for x in ws]
            else:
                ws = [1.0 / N_ROBOTS] * N_ROBOTS
            fp = [0.0, 0.0, 0.0]
            for j in range(N_ROBOTS):
                for i in range(3):
                    fp[i] += ws[j] * belief[r][j][i]
            fused.append(fp)

        # --- wrench demand and capacity shares ---
        total_force = [0.0, 0.0, 0.0]
        for r in range(N_ROBOTS):
            p = fused[r]
            # PD wrench on object
            kp, kd = 4.0, 2.8
            kth, kdth = 6.0, 3.0
            wx = MASS * (kp * (ref["x"] - p[0]) + kd * (ref["vx"] - vest[r][0]))
            wy = MASS * (kp * (ref["y"] - p[1]) + kd * (ref["vy"] - vest[r][1]))
            wz = INERTIA * (kth * (ref["th"] - p[2]) + kdth * (ref["om"] - vest[r][2]))
            total_force = [wx, wy, wz]  # each robot computes its own estimate

            if cfg_m["share"] == "fixed":
                share = 1.0 / N_ROBOTS
            else:
                caps_est = caps_seen[r]
                # own capacity is known locally, others delayed
                caps_est = [sum(caps_local[r])] + [
                    caps_est[j] if j != r else sum(caps_local[r]) for j in range(N_ROBOTS)
                ]
                # rebuild properly: index j
                caps_vec = []
                for j in range(N_ROBOTS):
                    if j == r:
                        caps_vec.append(sum(caps_local[r]))
                    else:
                        caps_vec.append(caps_seen[r][j])
                denom = sum(caps_vec) + 1e-9
                share = caps_vec[r] / denom
                share = max(0.05, min(0.85, share))

            w_local = (share * wx, share * wy, share * wz)
            f = allocators[r].allocate_for(p[2], caps_local[r], w_local, f_prev[r])
            f_prev[r] = f

            # --- apply to payload and measure preload/slip ---
            # transform local arm forces into world wrench on payload
            world_contacts = [rot(payload.th, bx, by) for bx, by in CONTACTS[r]]
            for i in range(2):
                fx, fy = f[i]
                rx, ry = world_contacts[i]
                wx += 0.0  # keep flake quiet
                # accumulate below
                pass
            # accumulate wrench from all arms
            # (we do it after all robots allocate to avoid redoing loops)
            allocators[r]._last_world = world_contacts  # type: ignore[attr-defined]

        # --- combine all arms into net payload wrench + slip check ---
        net = [0.0, 0.0, 0.0]
        for r in range(N_ROBOTS):
            world_contacts = allocators[r]._last_world  # type: ignore[attr-defined]
            preload = 0.0
            for i in range(2):
                fx, fy = f_prev[r][i]
                rx, ry = world_contacts[i]
                net[0] += fx
                net[1] += fy
                net[2] += rx * fy - ry * fx
                rn = math.hypot(rx, ry) + 1e-9
                nx, ny = -rx / rn, -ry / rn
                preload += fx * nx + fy * ny
            total_robot_steps += 1
            if preload < SLIP_THRESHOLD:
                slip_steps += 1

        # global disturbance noise
        dnoise = (rng.gauss(0, 0.18), rng.gauss(0, 0.18), rng.gauss(0, 0.06))
        payload.step((net[0], net[1], net[2]), dnoise)

        # tracking error wrt reference
        pos_err_sq += (payload.x - ref["x"]) ** 2 + (payload.y - ref["y"]) ** 2
        if abs(payload.x) > 20 or abs(payload.y) > 20 or not math.isfinite(payload.x + payload.y):
            diverged = True
            break

        # cleanup old messages to bound memory
        if (k - delay - 2) in sent[0]:
            for r in range(N_ROBOTS):
                sent[r].pop(k - delay - 2, None)

    final_err = math.hypot(payload.x - goal[0], payload.y - goal[1])
    slip_frac = slip_steps / max(total_robot_steps, 1)
    completed = (not diverged) and final_err < 0.35 and abs(payload.th) < 0.35
    safe = slip_frac < 0.20
    success = 1.0 if (completed and safe) else 0.0
    return {
        "success": success,
        "completed": 1.0 if completed else 0.0,
        "final_err": final_err,
        "rmse": math.sqrt(pos_err_sq / max(k + 1, 1)),
        "slip_frac": slip_frac,
        "msgs": msgs / max(k + 1, 1),
    }


def main() -> None:
    episodes = 30
    print(f"DualWeave synthetic evaluation: {episodes} episodes x {STEPS} steps, seed={SEED}")
    for cond in CONDITIONS:
        print(f"\n=== condition: {cond} ===")
        header = f"{'method':<14} {'Succ%':>6} {'Comp%':>6} {'RMSE':>7} {'Slip%':>7} {'Msg/step':>8}"
        print(header)
        for m in METHODS:
            agg = {"success": 0.0, "completed": 0.0, "final_err": 0.0,
                   "rmse": 0.0, "slip_frac": 0.0, "msgs": 0.0}
            for e in range(episodes):
                rng = random.Random(SEED + 1000 * e + 17 * len(cond) + len(m))
                res = simulate(m, cond, rng)
                for key in agg:
                    agg[key] += res[key]
            for key in agg:
                agg[key] /= episodes
            print(f"{m:<14} {100*agg['success']:6.1f} {100*agg['completed']:6.1f} "
                  f"{agg['rmse']:7.3f} {100*agg['slip_frac']:7.1f} {agg['msgs']:8.2f}")


if __name__ == "__main__":
    main()
