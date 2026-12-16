#!/usr/bin/env python3
"""U42 E-P3-4: moving-target / dynamic-obstacle mechanism check.

NOT benchmark evidence and NOT a physics simulator. It isolates one question:
when a human script moves the target (official human_1 / human_4 notes) and the
hand itself enters the workspace, do (a) a velocity-obstacle safety shield,
(b) yield-and-resume, and (c) a post-success guard beat open-loop and naive
reactive chasing?

World (2-D, declared, not fit):
  robot = double-integrator point (EE); human hand = moving disc;
  object = point moved by the human; grasp = EE within R_GRASP for HOLD steps.
Scripts (seeded, one per trial):
  S1 pre-grasp push, S2 mid-grasp push, S3 post-success undo,
  S4 take-away-and-return.
Policies:
  P0 open-loop  : aim at the initial object pose forever.
  P1 reactive   : re-aim at the current object; stop after first placement.
  P2 guarded    : P1 + velocity-obstacle shield + yield/re-grasp, no guard.
  P3 guard+redo : P2 + redo one post-success undo (terminal-state hedge).
Metrics: success at T_END, collision with hand, min hand distance, time.
"""
import json
import math
import os
import random
import statistics as st

DT = 1.0 / 30.0
T_END = 12.0
R_ROBOT = 0.02
R_HAND = 0.06
D_MIN = 0.05
A_MAX = 3.0
V_MAX = 1.0
KP = 12.0
KD = 6.0
R_GRASP = 0.035
R_GOAL = 0.04
HOLD_STEPS = 6
O0 = (0.45, 0.10)
GOAL = (0.40, -0.18)


def norm(v):
    return math.hypot(v[0], v[1])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def add(a, b):
    return (a[0] + b[0], a[1] + b[1])


def mul(a, s):
    return (a[0] * s, a[1] * s)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1]


def make_script(rng):
    kind = rng.choice(["S1", "S2", "S3", "S4"])
    if kind == "S3":
        return kind, None, None            # triggered after the first placement
    t0 = rng.uniform(1.0, 2.6)
    ang = rng.uniform(0, 2 * math.pi)
    mag = rng.uniform(0.10, 0.22)
    delta = (mag * math.cos(ang), mag * math.sin(ang))
    if kind == "S4":
        delta = (0.0, rng.uniform(0.28, 0.42))
    return kind, t0, delta


def hand_at(t0, delta, t):
    if t0 is None:
        return None, None
    dur = 0.5
    start = add(O0, (0.0, 0.30))
    end = add(O0, delta)
    if t0 <= t <= t0 + dur:
        s = (t - t0) / dur
        return add(mul(start, 1 - s), mul(end, s)), mul(sub(end, start), 1 / dur)
    if t0 + dur < t <= t0 + dur + 0.5:
        s = (t - (t0 + dur)) / 0.5
        back = add(end, (0.0, 0.30))
        return add(mul(end, 1 - s), mul(back, s)), mul(sub(back, end), 1 / 0.5)
    return None, None


def story_object(kind, t0, delta, t):
    if t0 is None:
        return O0
    if kind == "S4":
        if t < t0:
            return O0
        if t < t0 + 0.5:
            return add(O0, mul(delta, (t - t0) / 0.5))
        if t < t0 + 2.2:
            return add(O0, delta)
        return add(O0, mul(delta, 1 - min(1.0, (t - (t0 + 2.2)) / 0.6)))
    if t < t0:
        return O0
    if t < t0 + 0.5:
        return add(O0, mul(delta, (t - t0) / 0.5))
    return add(O0, delta)


def shield(u, p, v, hand):
    if hand is None:
        return u, False
    d = sub(p, hand)
    dist = norm(d)
    if dist < 1e-9:
        return (0.0, 0.0), True
    n = (d[0] / dist, d[1] / dist)
    h = dist - (R_ROBOT + R_HAND + D_MIN)
    closing = max(0.0, -dot(v, n))
    gamma = 0.35
    lhs = 0.5 * DT * DT * dot(n, u)
    rhs = -(1 - gamma) * h + closing * DT - 0.5 * closing * closing / A_MAX
    if lhs >= rhs:
        return u, False
    a = mul(n, 0.5 * DT * DT)
    lam = (rhs - dot(a, u)) / max(dot(a, a), 1e-12)
    u2 = add(u, mul(a, max(lam, 0.0)))
    u2 = (max(-A_MAX, min(A_MAX, u2[0])), max(-A_MAX, min(A_MAX, u2[1])))
    return u2, True


def run_trial(policy, seed):
    rng = random.Random(seed)
    kind, t0, delta = make_script(rng)
    guard = policy == "P3"
    guarded = policy in ("P2", "P3")
    p, v = (0.05, 0.0), (0.0, 0.0)
    obj = O0
    grasped = False
    placed_once = False
    repaired = False
    held = 0
    t = 0.0
    first_success = None
    collision = False
    min_hand = float("inf")
    regrasps = 0
    shields = 0
    undo_t0 = None
    undo_delta = (rng.uniform(-0.18, 0.18), rng.uniform(0.10, 0.20))
    while t < T_END:
        hand, _ = hand_at(t0, delta, t)
        script_obj = story_object(kind, t0, delta, t)
        # object pose
        if grasped:
            pass                              # follows the EE below
        elif undo_t0 is not None and t >= undo_t0 and not repaired:
            obj = add(GOAL, mul(undo_delta, min(1.0, (t - undo_t0) / 0.5)))
        elif not placed_once:
            obj = script_obj
        else:
            obj = GOAL
        # yield / grasp break when the hand is next to the object
        hand_near_obj = hand is not None and norm(sub(obj, hand)) < R_HAND + 0.10
        if grasped and hand_near_obj:
            grasped = False                   # both naive and guarded release;
            held = 0                          # the guarded one shields and resumes
        # target choice
        if policy == "P0":
            target = GOAL if grasped else O0
        elif not placed_once:
            target = GOAL if grasped else obj
        elif guard and undo_t0 is not None and t >= undo_t0 and not repaired:
            target = GOAL if grasped else obj
        else:
            target = p                        # stop after placement
        slow = guarded and hand is not None and norm(sub(target, hand)) < 0.22 and not grasped
        u = (KP * (target[0] - p[0]) - KD * v[0], KP * (target[1] - p[1]) - KD * v[1])
        u = mul(u, 0.35 if slow else 1.0)
        um = norm(u)
        if um > A_MAX:
            u = mul(u, A_MAX / um)
        filtered = False
        if guarded:
            u, filtered = shield(u, p, v, hand)
        v = add(v, mul(u, DT))
        vm = norm(v)
        if vm > V_MAX:
            v = mul(v, V_MAX / vm)
        p = add(p, mul(v, DT))
        t += DT
        shields += int(filtered)
        if hand is not None:
            dh = norm(sub(p, hand))
            min_hand = min(min_hand, dh)
            if dh < R_ROBOT + R_HAND:
                collision = True
        # grasp / carry / release
        allow_grasp = (not placed_once) or (
            guard and undo_t0 is not None and t >= undo_t0 + 0.5 and not repaired
        )
        if allow_grasp and not grasped and norm(sub(p, obj)) <= R_GRASP:
            held += 1
            if held >= HOLD_STEPS:
                grasped = True
                held = 0
                regrasps += 1
        elif not grasped:
            held = 0
        if grasped:
            obj = p
            if norm(sub(p, GOAL)) <= R_GOAL:
                grasped = False
                if not placed_once:
                    placed_once = True
                    first_success = t
                    if kind == "S3":
                        undo_t0 = t + 0.6
                else:
                    repaired = True
    final = placed_once and norm(sub(obj, GOAL)) <= R_GOAL
    if undo_t0 is not None and t >= undo_t0 and not repaired:
        final = False
    return {
        "policy": policy, "seed": seed, "script": kind,
        "success": bool(final), "collision": bool(collision),
        "min_hand": None if min_hand == float("inf") else min_hand,
        "time_to_success": first_success, "regrasps": regrasps,
        "shield_rate": shields / max(1, int(t / DT)),
    }


def summarize(rows, policy):
    sub = [r for r in rows if r["policy"] == policy]
    mh = [r["min_hand"] for r in sub if r["min_hand"] is not None]
    ts = [r["time_to_success"] for r in sub if r["time_to_success"] is not None]
    return {
        "policy": policy, "n": len(sub),
        "success": round(st.mean(r["success"] for r in sub), 4),
        "collision": round(st.mean(r["collision"] for r in sub), 4),
        "min_hand_mean": round(st.mean(mh), 4) if mh else None,
        "success_by_script": {
            k: round(st.mean(r["success"] for r in sub if r["script"] == k), 4)
            for k in ("S1", "S2", "S3", "S4")},
        "time_mean_success": round(st.mean(ts), 3) if ts else None,
        "regrasps_mean": round(st.mean(r["regrasps"] for r in sub), 3),
        "shield_rate": round(st.mean(r["shield_rate"] for r in sub), 4),
    }


def main():
    rows = [run_trial(p, s) for p in ("P0", "P1", "P2", "P3") for s in range(200)]
    summary = [summarize(rows, p) for p in ("P0", "P1", "P2", "P3")]
    out = {
        "probe": "U42 DynaGuard mechanism check (synthetic; not benchmark evidence)",
        "date": "2026-12-16",
        "config": {
            "dt": DT, "T_end": T_END, "a_max": A_MAX, "v_max": V_MAX,
            "r_robot": R_ROBOT, "r_hand": R_HAND, "d_min": D_MIN,
            "grasp_radius": R_GRASP, "goal_radius": R_GOAL,
            "object_start": O0, "goal": GOAL,
            "scripts": ["S1_pre_grasp", "S2_mid_grasp", "S3_post_success",
                        "S4_take_away_return"],
            "note": "success is judged on the terminal state; S3 stresses the "
                    "terminal-vs-event semantics left open by the rules (F42). "
                    "P3 is a hedge, not a claim; under event semantics P3 = P2.",
        },
        "summary": summary, "rows": rows,
    }
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "u42_dynavoid_results.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
