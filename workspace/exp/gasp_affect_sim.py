"""Toy Monte-Carlo sanity check for GASP-OP gripper affect reflex.

This is NOT a robot experiment. It is a 1-DOF contact/slip model used only to
check whether closed-loop slip feedback and human-tug yield are worth testing.
"""
import json
import math
import random

rng = random.Random(0)
N = 20000
dt = 0.01
steps = 100
g_eff = 9.8 * 1.5
F_MAX = 25.0          # normal force per finger at u=1
F_DAMAGE = 22.0       # per-finger normal force above which object is damaged
SLIP_DROP = 0.015     # 1.5 cm slip => task failure

def draw_trial():
    m = rng.uniform(0.15, 1.2)
    mu = rng.uniform(0.15, 0.65)
    req = m * g_eff / (2.0 * mu)
    return m, mu, req

def simulate(policy, human=False, tug=False):
    m, mu, req = draw_trial()
    if human and tug:
        tug_start, tug_end, tug_mult = 55, 80, 1.8
    else:
        tug_start, tug_end, tug_mult = 10**9, 10**9, 1.0
    u = 0.50 if policy == "open_loop" else 0.35
    vs = 0.0
    disp = 0.0
    max_force = 0.0
    damaged = False
    yielded = False
    human_detected = human and tug and (rng.random() < 0.90)
    for t in range(steps):
        req_t = req * (tug_mult if tug_start <= t < tug_end else 1.0)
        F = F_MAX * u
        max_force = max(max_force, F)
        if F > F_DAMAGE:
            damaged = True
        if policy == "affect_closed_loop_yield" and human_detected and t >= tug_start:
            yielded = True
            u = max(0.15, u - 0.20)
            F = F_MAX * u
            if t >= tug_end + 5:
                u = min(0.95, u + 0.06)
                F = F_MAX * u
        elif policy != "open_loop":
            slip_hat = vs + rng.gauss(0.0, 0.004)
            du = (0.09 + 0.6 * min(slip_hat, 0.08)) if slip_hat > 0.004 else 0.0
            if F >= F_DAMAGE * 0.98:
                du = min(du, 0.0)
            u = min(max(u + du, 0.0), F_DAMAGE / F_MAX)
        F = F_MAX * u
        if F < req_t:
            a_slip = (req_t - F) / max(m, 0.05)
            vs += a_slip * dt
        else:
            vs = max(0.0, vs - 4.0 * dt)
        disp += vs * dt
        if disp > SLIP_DROP:
            break
    dropped = (disp > SLIP_DROP) and (not yielded)
    if yielded:
        success = (not damaged) and (rng.random() < 0.85)
    else:
        success = (not dropped) and (not damaged)
    return dict(success=success, dropped=dropped, damaged=damaged,
                yielded=yielded, max_force=max_force)

def summarize(rows):
    n = len(rows)
    return {
        "n": n,
        "success_rate": round(100.0 * sum(r["success"] for r in rows) / n, 2),
        "drop_rate": round(100.0 * sum(r["dropped"] for r in rows) / n, 2),
        "damage_rate": round(100.0 * sum(r["damaged"] for r in rows) / n, 2),
        "mean_peak_force_N": round(sum(r["max_force"] for r in rows) / n, 2),
        "yield_rate": round(100.0 * sum(r["yielded"] for r in rows) / n, 2),
    }

res = {}
for pol in ("open_loop", "affect_closed_loop"):
    rows = [simulate(pol) for _ in range(N)]
    res[f"nominal_{pol}"] = summarize(rows)

res["tug_hold"] = summarize([simulate("affect_closed_loop", human=True, tug=True) for _ in range(N)])
res["tug_yield"] = summarize([simulate("affect_closed_loop_yield", human=True, tug=True) for _ in range(N)])

print(json.dumps(res, indent=2))
with open("/home/runner/work/xuen/xuen/workspace/exp/grasp_affect_results.json", "w") as f:
    json.dump(res, f, indent=2)
