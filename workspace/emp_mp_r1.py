"""EMP-MP: Empathic Motion Planning Middleware (round-1 toy simulator).

Zero-dependency 2D kinematic simulation of a robot and a human passing in a
narrow corridor. A latent human state (calm / rushed / hesitant) determines
preferred clearance, speed and startle sensitivity. The robot only receives a
noisy inferred state + confidence and plans with receding-horizon sampling.

Methods:
  risk       : predictive risk-only baseline (affect-blind)
  fixed      : always-conservative yield baseline (over-expressive)
  emp        : full EMP-MP with confidence-gated empathic expression
  emp_nogate : EMP-MP without confidence gating (misinference ablation)

Run: python3 emp_mp_r1.py
"""

import math
import random

DT = 0.1
MAX_STEPS = 300
ROBOT_START = (0.8, 1.25)
ROBOT_GOAL = (9.2, 1.25)
HUMAN_START = (9.2, 1.95)
HUMAN_GOAL = (0.8, 1.95)
Y_MIN, Y_MAX = 0.25, 2.95
ROBOT_LANE = 1.25
HUMAN_LANE = 1.95
COLLISION_D = 0.62
GOAL_R = 0.28

MODES = {
    "calm":     dict(v=0.55, pref_clear=0.85, startle=0.45, patience=0.75),
    "rushed":   dict(v=0.88, pref_clear=0.78, startle=0.55, patience=0.20),
    "hesitant": dict(v=0.40, pref_clear=1.35, startle=0.85, patience=0.55),
}

def clip(x, lo, hi):
    return lo if x < lo else hi if x > hi else x

def dist(a, b):
    return math.hypot(a[0]-b[0], a[1]-b[1])

def infer_mode(rng, true_mode, accuracy=0.74):
    others = [m for m in MODES if m != true_mode]
    if rng.random() < accuracy:
        return true_mode, rng.uniform(0.68, 0.96)
    return rng.choice(others), rng.uniform(0.45, 0.85)

def human_velocity(h, r, r_v, true_mode):
    p = MODES[true_mode]
    tx, ty = HUMAN_GOAL
    dx, dy = tx - h[0], ty - h[1]
    n = math.hypot(dx, dy) or 1.0
    ux, uy = dx/n, dy/n
    # lane keeping
    uy += 0.35 * (HUMAN_LANE - h[1])
    n2 = math.hypot(ux, uy) or 1.0
    ux, uy = ux/n2, uy/n2
    speed = p["v"]
    d = dist(h, r)
    robot_speed = math.hypot(*r_v)
    # robot yields if slow, shifted to its right/low lane, or retreating
    yield_sig = robot_speed < 0.45 or r[1] < 0.85 or r_v[0] < -0.05
    if d < 1.9:
        if yield_sig:
            # move slightly away laterally, keep or slightly raise speed
            if h[1] < Y_MAX - 0.35 and d < 1.3:
                uy += 0.20 * (1 if h[1] >= r[1] else -1)
        else:
            if d < 1.0:
                speed *= 0.25 if d < 0.85 else 0.55
            if true_mode == "rushed" and d < 1.05:
                speed = p["v"] * 0.80
            if d < 1.25:
                uy += 0.35 * (1 if h[1] >= r[1] else -1)
        n3 = math.hypot(ux, uy) or 1.0
        ux, uy = ux/n3, uy/n3
    return (ux*speed, uy*speed)

def step_human(h, hv, dt):
    nh = (h[0] + hv[0]*dt, h[1] + hv[1]*dt)
    nh = (clip(nh[0], 0.0, 10.0), clip(nh[1], Y_MIN, Y_MAX))
    if dist(nh, HUMAN_GOAL) < GOAL_R:
        return HUMAN_GOAL, (0.0, 0.0)
    return nh, hv

def human_comfort_tick(d, rel_speed, r_v, r, true_mode):
    p = MODES[true_mode]
    c = 1.0
    pref = p["pref_clear"]
    robot_speed = math.hypot(*r_v)
    yield_sig = robot_speed < 0.45 or r[1] < 0.85
    if d < pref:
        c -= 0.55 * (pref - d) / pref
    if d < 0.72:
        c -= 0.5 * (0.72 - d) / 0.72
    if rel_speed > 0.75 and d < 1.25:
        c -= 0.35 * p["startle"] * min(1.0, (rel_speed - 0.75) / 0.7)
    if true_mode == "rushed" and 1.9 <= d < 2.8 and robot_speed < 0.35 and r[1] < 0.9:
        c -= 0.45
    if true_mode == "rushed" and d < 2.2 and robot_speed < 0.35 and r[1] >= 0.9:
        c -= 0.30
    if true_mode == "hesitant" and d < 2.0 and robot_speed > 0.85:
        c -= 0.35
    if true_mode == "calm" and d < 2.8 and robot_speed < 0.35 and r[1] < 0.65:
        c -= 0.30
    if yield_sig and d < 2.0:
        c += 0.05
    return clip(c, 0.0, 1.0)

def candidate_velocities(r_vel):
    vxs = (-0.2, 0.0, 0.25, 0.5, 0.75, 1.0, 1.2)
    vys = (-0.6, -0.4, -0.2, 0.0, 0.2, 0.4, 0.6)
    out = []
    for vx in vxs:
        for vy in vys:
            if math.hypot(vx, vy) <= 1.28:
                out.append((vx, vy))
    return out

def map_mode_for_robot(method, true_mode, rng):
    inferred, conf = infer_mode(rng, true_mode)
    if method in ("emp", "emp_nogate"):
        if method == "emp" and conf < 0.70:
            return "neutral", conf
        return inferred, conf
    return None, conf

def rollout_robot(r, h, hv, cand, horizon=8):
    traj_r, traj_h = [], []
    rp, hp = r, h
    vx, vy = cand
    for _ in range(horizon):
        rp = (rp[0] + vx*DT, rp[1] + vy*DT)
        hp = (hp[0] + hv[0]*DT, hp[1] + hv[1]*DT)
        traj_r.append(rp); traj_h.append(hp)
    md = min(dist(rp, hp) for rp, hp in zip(traj_r, traj_h))
    return traj_r, traj_h, md

def plan_robot(r, r_prev_v, h, hv, method, true_mode, inferred, prev_v):
    p = MODES[true_mode]
    d_now = dist(r, h)
    # --- determine state / parameters for method ---
    if method == "risk":
        target_vx = None; target_y = None
        margin = 0.78; w_speed = 0.0; w_lat = 0.0; w_smooth = 0.25
        progress_w = 1.35
    elif method == "fixed":
        if d_now < 3.2:
            target_vx = 0.20; target_y = 0.55; margin = 1.18
        else:
            target_vx = 0.65; target_y = ROBOT_LANE; margin = 1.0
        w_speed = 1.2; w_lat = 0.8; w_smooth = 0.5; progress_w = 0.55
    else:
        mode = inferred if inferred is not None else "neutral"
        if mode == "hesitant":
            margin = 1.20
            if d_now < 2.6:
                target_vx = 0.20; target_y = 0.45
            else:
                target_vx = 0.80; target_y = 1.10
            w_speed = 1.2; w_lat = 0.9; w_smooth = 0.8; progress_w = 0.8
        elif mode == "rushed":
            margin = 0.82
            if d_now < 1.9:
                target_vx = 0.10; target_y = 0.45
            else:
                target_vx = 1.05; target_y = ROBOT_LANE
            w_speed = 1.1; w_lat = 0.7; w_smooth = 0.35; progress_w = 1.15
        elif mode == "calm":
            margin = 0.86
            target_vx = 0.62 if d_now < 2.5 else 0.72
            target_y = 0.95 if d_now < 1.8 else 1.15
            w_speed = 0.5; w_lat = 0.4; w_smooth = 0.4; progress_w = 1.0
        else:  # neutral / gated low-confidence: conservative width without over-acting
            margin = 1.05
            if d_now < 2.3:
                target_vx = 0.45; target_y = 0.72
            else:
                target_vx = 0.65; target_y = 1.10
            w_speed = 0.55; w_lat = 0.5; w_smooth = 0.5; progress_w = 0.95

    best_cost = 1e18; best_v = (0.0, 0.0)
    for cand in candidate_velocities(prev_v):
        vx, vy = cand
        if r[1] + vy*DT*8 < Y_MIN or r[1] + vy*DT*8 > Y_MAX:
            continue
        traj_r, traj_h, md = rollout_robot(r, h, hv, cand)
        cost = 0.0
        # progress (guarded: projected end distance to goal)
        end = traj_r[-1]
        cost += progress_w * math.hypot(end[0]-ROBOT_GOAL[0], end[1]-ROBOT_GOAL[1])
        # lane stability
        cost += 0.08 * abs(end[1] - ROBOT_LANE)
        # safety / clearance along rollout
        for i, (rp, hp) in enumerate(zip(traj_r, traj_h)):
            dd = dist(rp, hp)
            if dd < margin:
                cost += 45.0 * (margin - dd) ** 2 * (1.0 + 0.15*i)
            if dd < COLLISION_D:
                cost += 2000.0 + 500.0 * (COLLISION_D - dd)
        # bounds
        if end[1] < Y_MIN or end[1] > Y_MAX:
            cost += 100.0
        # empathic target terms
        if target_vx is not None:
            cost += w_speed * (vx - target_vx) ** 2
        if target_y is not None:
            cost += w_lat * (end[1] - target_y) ** 2
        # smoothness relative to previous commanded velocity
        cost += w_smooth * ((vx - prev_v[0]) ** 2 + (vy - prev_v[1]) ** 2)
        if cost < best_cost:
            best_cost = cost; best_v = cand
    return best_v

def run_episode(method, true_mode, seed):
    rng = random.Random(seed)
    inferred, conf = map_mode_for_robot(method, true_mode, rng)
    r = ROBOT_START
    h = HUMAN_START
    hv = (-0.0, 0.0)
    prev_v = (0.0, 0.0)
    r_v = (0.0, 0.0)
    comfort_vals = []
    viol = 0
    min_clear = 1e9
    collided = False
    steps = 0
    t_robot = MAX_STEPS * DT
    robot_done = False
    human_done = False
    for t in range(MAX_STEPS):
        steps = t
        d = dist(r, h)
        min_clear = min(min_clear, d)
        if d < COLLISION_D:
            collided = True
            break
        if not human_done:
            hv = human_velocity(h, r, r_v, true_mode)
            h, hv = step_human(h, hv, DT)
            if dist(h, HUMAN_GOAL) < 0.05:
                human_done = True
        if not robot_done:
            r_v = plan_robot(r, r_v, h, hv, method, true_mode, inferred, prev_v)
            nr = (clip(r[0] + r_v[0]*DT, 0.0, 10.0), clip(r[1] + r_v[1]*DT, Y_MIN, Y_MAX))
            r = nr
            prev_v = r_v
            if dist(r, ROBOT_GOAL) < GOAL_R:
                robot_done = True
                r_v = (0.0, 0.0)
                t_robot = (t + 1) * DT
        else:
            r_v = (0.0, 0.0)
        d2 = dist(r, h)
        min_clear = min(min_clear, d2)
        rel = math.hypot(r_v[0]-hv[0], r_v[1]-hv[1])
        comfort_vals.append(human_comfort_tick(d2, rel, r_v, r, true_mode))
        if d2 < MODES[true_mode]["pref_clear"]:
            viol += 1
        if d2 < COLLISION_D:
            collided = True
            break
        if robot_done and human_done:
            steps = t + 1
            break
    if collided:
        success = False
    else:
        success = robot_done and human_done
    comfort = sum(comfort_vals)/len(comfort_vals) if comfort_vals else 0.0
    time_s = steps * DT
    n_steps = max(len(comfort_vals), 1)
    return dict(success=success, collision=collided, time=time_s,
                robot_time=t_robot, comfort=comfort, violation=viol/n_steps,
                min_clear=min_clear, steps=steps)

def evaluate(method, n=200, seed0=1000):
    agg = {}
    all_res = []
    for mode in MODES:
        res = [run_episode(method, mode, seed0 + i*17 + sum(ord(c) for c in mode)) for i in range(n)]
        all_res.extend(res)
        agg[mode] = summarize(res)
    agg["ALL"] = summarize(all_res)
    return agg

def summarize(res):
    n = len(res)
    succ = sum(1 for x in res if x["success"]) / n
    coll = sum(1 for x in res if x["collision"]) / n
    comfort = sum(x["comfort"] for x in res) / n
    time = sum(x["time"] for x in res) / n
    rtime = sum(x["robot_time"] for x in res) / n
    minc = sum(x["min_clear"] for x in res) / n
    viol = sum(x["violation"] for x in res) / n
    return dict(success=succ, collision=coll, comfort=comfort, time=time, robot_time=rtime, min_clear=minc, violation=viol)

if __name__ == "__main__":
    methods = ["risk", "fixed", "emp", "emp_nogate"]
    labels = {
        "risk": "B1 Risk-only (predictive planner)",
        "fixed": "B2 Fixed conservative yield",
        "emp": "B3 EMP-MP (confidence-gated)",
        "emp_nogate": "B4 EMP-MP without gating",
    }
    for m in methods:
        a = evaluate(m)
        print("==", labels[m], f"[{m}]")
        for k, v in a.items():
            print(
                f"{k:9s} succ={v['success']:.3f} coll={v['collision']:.3f} "
                f"comfort={v['comfort']:.3f} viol={v['violation']:.3f} "
                f"time={v['time']:.2f} rtime={v['robot_time']:.2f} "
                f"minc={v['min_clear']:.2f}"
            )
