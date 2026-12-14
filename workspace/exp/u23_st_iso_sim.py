#!/usr/bin/env python3
"""U23 toy: spatiotemporal prediction x state isolation.

Experiment A (space-time):
  A 2-D target moves in smooth transport segments separated by abrupt
  "contact / mode" boundaries (velocity changes discontinuously, position is
  continuous).  We predict the position h blocks ahead from the last
  observation and score the search radius needed to contain the truth.
    - stale : zero-order hold (v23: last seen position)
    - cv    : constant-velocity extrapolation through everything
    - gated : constant velocity only up to the *predicted* next boundary time
              (supplied by the compiled step DAG / contact-phase prior), then
              hold.  The predicted boundary has timing noise.
  The claim under test is narrow: CV buys accuracy on smooth horizons, and
  phase-gating removes its boundary overshoot.  It is not a claim about
  foreseeing an unobserved human move.

Experiment B (state isolation):
  A 6-step weighted task under one corrupted instance track.  v23 flips a
  single global verifier to `unknown`; v24 confines the contradiction to the
  affected object (quarantine).  A second factor is snapshot isolation for
  the event-time arbiter: live mutable log (torn reads) vs immutable
  versioned snapshot.  Common random numbers are used across policies.
"""
import json
import math
import random
import statistics

T_CAP = 160.0


# ---------------------------------------------------------------- experiment A
def gen_traj(rng, T=600):
    pos = [0.0, 0.0]
    vel = [rng.uniform(-1, 1), rng.uniform(-1, 1)]
    traj, bnd = [], []
    while len(traj) < T:
        L = rng.randint(16, 40)
        for _ in range(L):
            if len(traj) >= T:
                break
            vel[0] += rng.gauss(0, 0.01)
            vel[1] += rng.gauss(0, 0.01)
            pos[0] += vel[0] * 0.08
            pos[1] += vel[1] * 0.08
            traj.append((pos[0], pos[1], vel[0] * 0.08, vel[1] * 0.08))
        bnd.append(len(traj) - 1)  # abrupt mode boundary here
        ang = rng.uniform(0, 2 * math.pi)
        mag = rng.uniform(0.4, 1.2)
        vel = [mag * math.cos(ang), mag * math.sin(ang)]
    return traj, bnd


def make_bhat(rng, bnd):
    # predicted boundary time = true time + timing noise (DAG phase prior)
    return [b + rng.gauss(0, 2.0) for b in bnd]


def pred(traj, bhat, t, h, mode):
    x, y, vx, vy = traj[t]
    if mode == "stale":
        return x, y
    if mode == "cv":
        return x + vx * h, y + vy * h
    # gated: cap horizon at the predicted next boundary
    nxt = [b for b in bhat if b > t]
    if nxt:
        heff = max(0.0, min(h, nxt[0] - t))
    else:
        heff = h
    return x + vx * heff, y + vy * heff


def exp_a(n=900, horizons=(1, 2, 4, 8)):
    rng = random.Random(20261214)
    modes = ("stale", "cv", "gated")
    err = {m: {h: [] for h in horizons} for m in modes}
    err_b = {m: {h: [] for h in horizons} for m in modes}
    err_n = {m: {h: [] for h in horizons} for m in modes}
    for _ in range(n):
        traj, bnd = gen_traj(rng)
        bhat = make_bhat(rng, bnd)
        T = len(traj) - max(horizons) - 1
        for _t in range(T):
            t = rng.randrange(T)
            for h in horizons:
                crosses = any(t < b <= t + h for b in bnd)
                tx, ty, _, _ = traj[t + h]
                for m in modes:
                    px, py = pred(traj, bhat, t, h, m)
                    e = math.hypot(px - tx, py - ty)
                    err[m][h].append(e)
                    (err_b if crosses else err_n)[m][h].append(e)
    out = {}
    for m in modes:
        out[m] = {}
        for h in horizons:
            r = sorted(err[m][h])
            out[m][h] = {
                "rmse": round(math.sqrt(statistics.fmean(e * e for e in err[m][h])), 4),
                "r90": round(r[int(0.90 * (len(r) - 1))], 4),
                "rmse_smooth": round(math.sqrt(statistics.fmean(
                    e * e for e in err_n[m][h])), 4),
                "rmse_crossing": round(math.sqrt(statistics.fmean(
                    e * e for e in err_b[m][h])), 4),
            }
    return out


# ---------------------------------------------------------------- experiment B
def exp_b(episodes=4000):
    rng = random.Random(424242)
    K = 6
    weights = [5, 8, 12, 15, 20, 40]
    objs = [0, 1, 2, 3, 0, 1]
    data = []
    for _ in range(episodes):
        o_star = rng.randrange(4)
        ts = rng.uniform(5, 90)
        dur = rng.uniform(6, 24)
        durs = [rng.uniform(9, 22) for _ in range(K)]
        u_ok = [rng.random() for _ in range(K)]
        u_re = [rng.random() for _ in range(K)]
        u_torn = [rng.random() for _ in range(K)]
        data.append((o_star, ts, ts + dur, durs, u_ok, u_re, u_torn))

    def run(policy, snapshots):
        score = spurious = 0.0
        lost = torn = 0.0
        for (o_star, ts, tend, durs, u_ok, u_re, u_torn) in data:
            t = 0.0
            for i in range(K):
                if t >= T_CAP:
                    break
                dur_i = durs[i]
                p = 0.86
                blocked = (t + dur_i > ts and t < tend) and (
                    policy == "global" or objs[i] == o_star)
                if blocked:
                    lost += max(0.0, min(t + dur_i, tend) - max(t, ts))
                    pr = 0.70 if policy == "global" else 0.35
                    if u_re[i] < pr:
                        spurious += 1
                        t += 6.0 if policy == "global" else 4.0
                        p -= 0.10 if policy == "global" else 0.05
                    t = max(t, tend)
                    p = min(p, 0.72)
                if not snapshots and u_torn[i] < 0.08:
                    torn += 1
                    t += 4.0
                    p -= 0.05
                t += dur_i
                if t <= T_CAP and u_ok[i] < p:
                    score += weights[i]
        return {
            "mean_score": round(score / episodes, 3),
            "spurious_reentries_per_episode": round(spurious / episodes, 3),
            "time_lost_per_episode": round(lost / episodes, 2),
            "torn_decisions_per_episode": round(torn / episodes, 3),
        }

    return {
        "v23_global_live": run("global", False),
        "v23_global_snapshot": run("global", True),
        "v24_quarantine_live": run("quarantine", False),
        "v24_quarantine_snapshot": run("quarantine", True),
    }


if __name__ == "__main__":
    res = {"experiment_a_space_time": exp_a(),
           "experiment_b_state_isolation": exp_b()}
    with open("exp/u23_st_iso_results.json", "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print(json.dumps(res, ensure_ascii=False, indent=2))
