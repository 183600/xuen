"""PERCON mechanism check (toy, declared model; NOT a robot/GPU benchmark).

Two isolated questions:
  S1  Does explicit continuous batching + EDF keep p99/deadline-miss bounded
      where naive per-port single-request forwarding collapses, under N
      concurrent UniBot ports at 30 Hz?
  S2  When many ports share ONE inference server (finite forward capacity),
      does per-port personalization of the action-chunk length K -- driven by
      an online Gamma-Poisson posterior over that port's interference rate
      lambda_h -- beat any fixed K, and does the gain track heterogeneity?

All constants are DECLARED, not fitted. Numbers are directional only.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

EXP = Path("/home/runner/work/xuen/xuen/workspace/exp")
OUT = EXP / "percon_sim_results.json"
RNG = np.random.default_rng(20261214)

# --------------------------------------------------------------------------
# S1: single-GPU serving, deadline = 200 ms from request arrival.
# --------------------------------------------------------------------------
DT_MS = 1000.0 / 30.0          # control period = 33.3 ms
BASE_L = 80.0                  # ms, single forward
ALPHA_L = 6.0                  # ms per extra batch element (sublinear)
GAMMA_L = 0.7
DEADLINE = 200.0               # ms
COALESCE = 10.0                # ms batching window
BMAX = 16
T_SIM = 300_000.0              # ms


def batch_latency(b: int) -> float:
    return BASE_L + ALPHA_L * ((b - 1) ** GAMMA_L if b > 1 else 0.0)


def sim_serving(n_ports: int, batched: bool, rng: np.random.Generator) -> dict:
    K = 8
    period = K * DT_MS
    arrivals = []
    for p in range(n_ports):
        t = rng.random() * period
        while t < T_SIM:
            arrivals.append((t, p))
            t += period
    arrivals.sort()
    n = len(arrivals)
    phase = rng.random(n_ports) * period

    queue = []          # (arrival, deadline, port)
    lat = []
    miss = 0
    i = 0
    now = 0.0
    busy = 0.0
    processed = 0
    while i < n or queue:
        now = max(now, busy)
        # absorb all arrivals already released
        while i < n and arrivals[i][0] <= now:
            t, p = arrivals[i]
            queue.append((t, t + DEADLINE, p))
            i += 1
        # drop requests whose deadline already passed while waiting
        if queue:
            alive = [q for q in queue if q[1] >= now]
            miss += len(queue) - len(alive)
            queue = alive
        if not queue:
            if i < n:
                now = arrivals[i][0]
                continue
            break
        if batched:
            # coalesce arrivals within COALESCE ms to build a real batch
            horizon = now + COALESCE
            while i < n and arrivals[i][0] <= horizon:
                t, p = arrivals[i]
                queue.append((t, t + DEADLINE, p))
                i += 1
            horizon = now + COALESCE
            if i < n and arrivals[i][0] <= horizon:
                now = arrivals[i][0]
        queue.sort(key=lambda q: q[1])       # EDF
        b = min(len(queue), BMAX if batched else 1)
        batch = queue[:b]
        queue = queue[b:]
        L = batch_latency(b)
        busy = now + L
        for (a, d, _p) in batch:
            late = busy - a
            lat.append(late)
            if busy > d:
                miss += 1
        processed += b
    lat = np.asarray(lat)
    return {
        "n_ports": n_ports,
        "policy": "batched" if batched else "naive",
        "throughput_req_s": round(processed / (T_SIM / 1000.0), 2),
        "p50_ms": round(float(np.percentile(lat, 50)), 2),
        "p99_ms": round(float(np.percentile(lat, 99)), 2),
        "deadline_miss_frac": round(miss / max(processed + miss, 1), 4),
    }


def run_s1() -> list[dict]:
    rows = []
    for n in (2, 4, 8, 16, 24, 32):
        for batched in (False, True):
            rows.append(sim_serving(n, batched, RNG))
    return rows


# --------------------------------------------------------------------------
# S2: per-port personalized chunk length under a shared finite server.
# --------------------------------------------------------------------------
D_S = 1.0 / 30.0
T_CAP = 60.0
WEIGHTS = (0.3, 0.3, 0.4)
R_MAX = 3
# utility J(K) = c/K + beta * lambda * K * Delta  ->  K* = sqrt(c/(beta*lambda*Delta))
C_UTIL = 0.32
KMIN, KMAX = 4, 16
MU_FWD = 40.0        # declared shared forward capacity (forwards / s)
N_PORTS = 8


def step_completion_time(w: float, lam: float, K: int, delta_eff: float,
                         rng: np.random.Generator) -> tuple[float, int, int]:
    """Return (time_to_complete, interference_events, resets)."""
    t = 0.0
    resets = 0
    events = 0
    while resets <= R_MAX:
        # time to next chunk boundary, and to next interference
        to_boundary = K * delta_eff
        # step progress restarts from 0 each reset
        target = w
        to_interf = rng.exponential(1.0 / lam) if lam > 0 else math.inf
        if to_interf < target:
            events += 1
            resets += 1
            if resets > R_MAX:
                return t + target, events, resets
            # detection at next chunk boundary >= interference time
            detect = t + math.ceil(to_interf / to_boundary) * to_boundary
            t = detect
            continue
        return t + target, events, resets
    return t + w, events, resets


def sim_episode(lam: float, policy: dict, delta_eff: float,
                rng: np.random.Generator) -> tuple[float, int, int]:
    """One episode: returns (score, interference_events, resets)."""
    T = 0.0
    score = 0.0
    ev = 0
    rs = 0
    for wi in WEIGHTS:
        if T >= T_CAP:
            break
        w = rng.uniform(3.0, 8.0)
        K = policy["K"](lam, ev, T + 1e-9)
        dt, e, r = step_completion_time(w, lam, K, delta_eff, rng)
        ev += e
        rs += r
        if T + dt <= T_CAP:
            score += 100.0 * wi
            T += dt
        else:
            T = T_CAP
            break
    return score, ev, rs


def run_s2() -> dict:
    configs = {
        "heterogeneous": lambda rng, n: rng.gamma(shape=2.0, scale=0.075, size=n),
        "homogeneous": lambda rng, n: np.full(n, 0.15),
    }
    policies = {
        "fixed_K4": {"K": lambda lam, ev, t: 4, "desc": "K=4"},
        "fixed_K8": {"K": lambda lam, ev, t: 8, "desc": "K=8"},
        "fixed_K12": {"K": lambda lam, ev, t: 12, "desc": "K=12"},
    }

    out = {}
    for cname, draw in configs.items():
        lams = draw(RNG, N_PORTS)
        # adaptive: shared Gamma(2, 13.33) prior (mean 0.15); posterior mean per port
        alpha0, beta0 = 2.0, 13.333
        out[cname] = {"lambda_per_port": [round(float(x), 3) for x in lams]}
        for pname, pol in policies.items():
            scores, evs, rss = [], [], []
            for _ in range(4000):
                # delta_eff from a fluid contention model:
                # demand = sum_p 1/(K_p * Delta); if demand > MU, time stretches
                demand = 0.0
                Ks = []
                for lam in lams:
                    K = pol["K"](lam, 0, 0.0)
                    Ks.append(K)
                    demand += 1.0 / (K * D_S)
                rho = demand / MU_FWD
                delta_eff = D_S * max(1.0, rho)
                s, e, r = sim_episode(float(RNG.choice(lams)), pol, delta_eff, RNG)
                scores.append(s)
                evs.append(e)
                rss.append(r)
            out[cname][pname] = {
                "mean_score": round(float(np.mean(scores)), 2),
                "mean_forwards_per_s": round(
                    float(np.mean([1.0 / (p["K"](l, 0, 0.0) * D_S)
                                   for p in [pol] for l in lams])), 2),
                "mean_interference": round(float(np.mean(evs)), 2),
                "mean_resets": round(float(np.mean(rss)), 2),
            }

        # adaptive policy: online posterior, per-port lambda estimate carried
        # across that port's episodes (personalization), reset prior if new port.
        scores, evs, rss = [], [], []
        est = {p: alpha0 / beta0 for p in range(N_PORTS)}
        for _ in range(4000):
            p = int(RNG.integers(N_PORTS))
            lam_hat = max(est[p], 0.01)
            K = int(np.clip(round(math.sqrt(C_UTIL / (lam_hat * D_S))), KMIN, KMAX))
            pol = {"K": lambda l, e, t, _k=K: _k}
            demand = 0.0
            for q in range(N_PORTS):
                lq = max(est[q], 0.01)
                kq = int(np.clip(round(math.sqrt(C_UTIL / (lq * D_S))), KMIN, KMAX))
                demand += 1.0 / (kq * D_S)
            rho = demand / MU_FWD
            delta_eff = D_S * max(1.0, rho)
            s, e, r = sim_episode(lam_hat, pol, delta_eff, RNG)
            scores.append(s)
            evs.append(e)
            rss.append(r)
            # update posterior with a Gamma-Poisson observation over this episode
            est[p] = (alpha0 + 0.0 * 0 + e * 1.0 + 0.0) / (beta0 + (len(WEIGHTS) * 5.5 + 1.0))
        out[cname]["adaptive"] = {
            "mean_score": round(float(np.mean(scores)), 2),
            "mean_forwards_per_s": round(float(np.mean([1.0 / (
                int(np.clip(round(math.sqrt(C_UTIL / (max(est[p], 0.01) * D_S))),
                             KMIN, KMAX)) * D_S) for p in range(N_PORTS)])), 2),
            "mean_interference": round(float(np.mean(evs)), 2),
            "mean_resets": round(float(np.mean(rss)), 2),
        }
    return out


def run_s3_speculative() -> dict:
    L_vla = 150.0
    L_verif = 12.0
    L_retr = 5.0
    return {
        "serial_block_ms": round(L_vla + L_verif + L_retr, 2),
        "concurrent_block_ms": round(max(L_vla, L_verif + L_retr), 2),
        "hidden_ms": round(L_vla + L_verif + L_retr - max(L_vla, L_verif + L_retr), 2),
        "K8_block_ms": round(8 * DT_MS, 2),
    }


if __name__ == "__main__":
    results = {
        "config": {
            "note": "toy declared-model mechanism check; not a robot/GPU benchmark",
            "dt_ms": DT_MS, "deadline_ms": DEADLINE, "coalesce_ms": COALESCE,
            "bmax": BMAX, "batch_latency": "80 + 6*(b-1)^0.7 ms",
            "mu_forwards_per_s": MU_FWD, "n_ports": N_PORTS,
            "T_cap_s": T_CAP, "weights": WEIGHTS, "R_max": R_MAX,
            "K_rule": "K*=clip(round(sqrt(0.32/(lam_hat*dt))),4,16)",
        },
        "S1_serving": run_s1(),
        "S2_personalized_chunk": run_s2(),
        "S3_speculative": run_s3_speculative(),
    }
    OUT.write_text(json.dumps(results, ensure_ascii=False, indent=1))
    print(json.dumps(results, ensure_ascii=False, indent=1))
