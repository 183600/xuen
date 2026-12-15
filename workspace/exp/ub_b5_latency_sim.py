"""U-B5 toy mechanism check: latency jitter as a *temporal* disturbance.

灵感词: 抗干扰.

B-level mechanism check, NOT a robot result.  Remote VLA inference has variable
latency (Sys0.5 reports ~845 ms median), so a chunk is always stale by roughly
the round-trip time.  Question: (a) does asynchronous prefetch (SmolVLA APM style)
remove command under-runs, (b) does it reduce the staleness of the executed
action, and (c) does a *local* fast feedback layer (Smith-predictor / balance
reflex) recover the error that a stale remote chunk cannot?

1-D toy plant (velocity command + external disturbance):
    p_dot = u + d(t),   goal fixed,  u saturated to |u| <= VMAX
A remote chunk is H steps of a goal-directed constant velocity computed from the
observation at *request* time.  Executor plays one step per control tick; if the
buffer is empty it holds the last command (an under-run).

Policies:
  sync        request when empty; block (under-run) until the chunk arrives
  async       prefetch when the remaining chunk is shorter than predicted latency
  async_local async + local proportional feedback to the known goal
              (the "last-mile" layer that absorbs staleness + disturbance)
"""
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "ub_b5_latency_results.json")

DT = 1.0 / 30.0
T = 12.0
N = int(T / DT)
VMAX = 0.5
KP_REMOTE = 2.5              # remote chunk gain
H = 8                        # chunk length (steps) ~ 0.27 s
LAT_MED = 0.45               # median RTT (s)
LAT_SIGMA = 0.45             # lognormal sigma
LAT_CLIP = (0.05, 1.2)
K_LOCAL = 4.0                # local feedback gain (async_local)
DIST_RATE = 0.02             # probability per step of a disturbance kick
DIST_MAG = 0.35              # kick size (m/s)
SEEDS = range(40)


def run(policy, seed):
    rng = np.random.default_rng(7000 + seed)
    p = 0.0
    u_last = 0.0
    goal = 1.0
    # chunk buffer: list of remaining actions for the active chunk
    buf = []
    pending = []             # (arrival_step, list_of_actions)
    lat_ewma = LAT_MED
    req_steps = []
    underrun = 0
    err_sq = 0.0
    jerk = 0.0
    prev_u = 0.0
    n_requests = 0

    def latency():
        return float(np.clip(rng.lognormal(np.log(LAT_MED), LAT_SIGMA), *LAT_CLIP))

    def make_chunk(p_obs, h=H):
        v = float(np.clip(KP_REMOTE * (goal - p_obs), -VMAX, VMAX))
        return [v] * h

    for k in range(N):
        # deliver pending chunks
        arrived = [c for a, c in pending if a <= k]
        pending = [(a, c) for a, c in pending if a > k]
        if arrived:
            buf = arrived[-1]          # newest delivered chunk
        # prefetch / request logic
        if policy == "sync":
            if not buf and not pending:
                lat = latency()
                pending.append((k + max(1, int(round(lat / DT))), make_chunk(p)))
                req_steps.append(k)
        else:
            pred = lat_ewma
            remaining = len(buf)
            if remaining <= int(round(pred / DT)) + 1 and not pending:
                lat = latency()
                lat_ewma = 0.7 * lat_ewma + 0.3 * lat
                h = H if policy in ("async", "async_local") else max(H, int(round(lat / DT)) + 1)
                pending.append((k + max(1, int(round(lat / DT))), make_chunk(p, h)))
                req_steps.append(k)
                n_requests += 1
        # execute
        if buf:
            u = buf.pop(0)
        else:
            u = u_last
            underrun += 1
        if policy in ("async_local", "async_adapt_local"):
            u = float(np.clip(u + K_LOCAL * (goal - p), -VMAX, VMAX))
        u = float(np.clip(u, -VMAX, VMAX))
        # external disturbance (temporal/physical jitter the stale chunk cannot see)
        d = DIST_MAG / DT if rng.random() < DIST_RATE else 0.0
        p += (u + d) * DT
        err_sq += (p - goal) ** 2
        jerk += abs(u - prev_u)
        prev_u = u
        u_last = u

    return {
        "underrun_frac": underrun / N,
        "rms_error": float(np.sqrt(err_sq / N)),
        "final_error": abs(p - goal),
        "mean_jerk": jerk / N,
        "requests": n_requests,
    }


def main():
    rows = {}
    for pol in ("sync", "async", "async_local", "async_adapt", "async_adapt_local"):
        rs = [run(pol, s) for s in SEEDS]
        rows[pol] = {
            "underrun_frac": float(np.mean([r["underrun_frac"] for r in rs])),
            "rms_error": float(np.mean([r["rms_error"] for r in rs])),
            "final_error": float(np.mean([r["final_error"] for r in rs])),
            "mean_jerk": float(np.mean([r["mean_jerk"] for r in rs])),
            "requests": float(np.mean([r["requests"] for r in rs])),
        }
    payload = {
        "assumptions": {
            "dt": DT, "N": N, "vmax": VMAX, "chunk_h": H, "lat_median": LAT_MED,
            "lat_sigma": LAT_SIGMA, "k_local": K_LOCAL,
            "dist_rate": DIST_RATE, "dist_mag": DIST_MAG, "seeds": len(list(SEEDS)),
        },
        "results": rows,
        "note": "toy mechanism check; not a robot result",
    }
    with open(OUT, "w") as f:
        json.dump(payload, f, indent=2)
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
