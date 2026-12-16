#!/usr/bin/env python3
"""U42 E-P3-3: multi-port deployment simulation (stdlib only)."""
import heapq
import json
import math
import os
import random
from statistics import mean

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "u42_portmesh_sim_results.json")

N_PORTS = [1, 2, 3, 4, 8]
MODELS = {"retrieval": {"mu_ms": 25.0, "cv": 0.30},
          "vla": {"mu_ms": 120.0, "cv": 0.40}}
CHUNK_STEPS = 8
CONTROL_HZ = 30.0
PERIOD_MS = CHUNK_STEPS / CONTROL_HZ * 1000.0
STEPS = 24
GAMMA = 0.05
TRIALS = 40


def lognormal_ms(rng, n, mu_ms, cv):
    sigma = math.sqrt(math.log(1.0 + cv * cv))
    mu_log = math.log(mu_ms) - 0.5 * sigma * sigma
    return [rng.lognormvariate(mu_log, sigma) for _ in range(n)]


def pct(values, q):
    xs = sorted(values)
    if not xs:
        return 0.0
    pos = (len(xs) - 1) * q
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return xs[lo]
    return xs[lo] * (hi - pos) + xs[hi] * (pos - lo)


def simulate(n, model, topology, pattern, seed):
    rng = random.Random(seed)
    mu = MODELS[model]["mu_ms"]
    cv = MODELS[model]["cv"]
    n_calls = n * STEPS
    services = lognormal_ms(rng, n_calls, mu, cv)
    if topology.startswith("shared"):
        c = int(topology.split("_C")[1])
        inflate = 1.0 + GAMMA * max(c - 1, 0)
        services = [s * inflate for s in services]
    else:
        c = n

    if pattern == "lockstep":
        phases = [0.0] * n
    else:
        phases = [rng.uniform(0.0, PERIOD_MS) for _ in range(n)]

    call_heap = []
    for p in range(n):
        heapq.heappush(call_heap, (phases[p], p, 0, services[p]))
    service_idx = n
    free_servers = [0.0] * c
    heapq.heapify(free_servers)

    latencies = []
    waits = []
    finish_by_port = [[] for _ in range(n)]
    start_by_port = [phases[p] for p in range(n)]
    makespan = 0.0

    while call_heap:
        arrival, p, k, service = heapq.heappop(call_heap)
        if topology.startswith("shared"):
            earliest = free_servers[0]
            start = max(arrival, earliest)
            heapq.heapreplace(free_servers, start + service)
            wait = start - arrival
        else:
            start = arrival
            wait = 0.0
        finish = start + service
        latencies.append(finish - arrival)
        waits.append(wait)
        finish_by_port[p].append(finish)
        makespan = max(makespan, finish)
        if k + 1 < STEPS:
            next_arrival = finish + PERIOD_MS
            heapq.heappush(call_heap, (next_arrival, p, k + 1, services[service_idx]))
            service_idx += 1

    per_port_makespan = [max(f) - start_by_port[p] for p, f in enumerate(finish_by_port) if f]
    return {
        "n_ports": n,
        "model": model,
        "topology": topology,
        "pattern": pattern,
        "p50_ms": pct(latencies, 0.50),
        "p95_ms": pct(latencies, 0.95),
        "p99_ms": pct(latencies, 0.99),
        "max_ms": max(latencies),
        "mean_wait_ms": mean(waits),
        "max_wait_ms": max(waits),
        "over_period_rate": sum(1 for x in latencies if x > PERIOD_MS) / len(latencies),
        "calls_per_s": n * STEPS / (makespan / 1000.0),
        "mean_port_episode_s": mean(per_port_makespan) / 1000.0,
        "memory_units": n if topology == "independent" else 1,
        "parallelism": c,
    }


def reliability():
    rows = []
    for q_call in (0.001, 0.005, 0.01):
        for n in (1, 3, 4, 8):
            p_port = 1.0 - (1.0 - q_call) ** STEPS
            p_any = 1.0 - (1.0 - p_port) ** n
            rows.append({
                "failure_prob_per_call": q_call,
                "n_ports": n,
                "per_port_episode_failure_prob": round(p_port, 4),
                "at_least_one_port_failure_prob": round(p_any, 4),
                "lost_calls_if_downtime_0.2s": round(200.0 / PERIOD_MS, 2),
                "lost_calls_if_downtime_2s": round(2000.0 / PERIOD_MS, 2),
                "lost_calls_if_downtime_10s": round(10000.0 / PERIOD_MS, 2),
            })
    return rows


def main():
    results = []
    for model in MODELS:
        for n in N_PORTS:
            for pattern in ("lockstep", "staggered"):
                for topology in ("independent",) + tuple(f"shared_C{c}" for c in (1, 2, 4)):
                    if topology.startswith("shared") and int(topology.split("_C")[1]) > n:
                        continue
                    trials = [simulate(n, model, topology, pattern, seed=20261216 + 97 * i)
                              for i in range(TRIALS)]
                    keys = ("p50_ms", "p95_ms", "p99_ms", "max_ms", "mean_wait_ms",
                            "max_wait_ms", "over_period_rate", "calls_per_s",
                            "mean_port_episode_s")
                    agg = {k: round(mean(t[k] for t in trials), 3) for k in keys}
                    base = trials[0]
                    agg.update({
                        "n_ports": n, "model": model, "topology": topology,
                        "pattern": pattern, "memory_units": base["memory_units"],
                        "parallelism": base["parallelism"], "trials": TRIALS,
                    })
                    results.append(agg)

    payload = {
        "probe": "U42 PortMesh queueing / failover simulation",
        "date": "2026-12-16",
        "params": {
            "ports": N_PORTS, "models": MODELS, "chunk_steps": CHUNK_STEPS,
            "control_hz": CONTROL_HZ, "period_ms": round(PERIOD_MS, 2),
            "steps_per_episode": STEPS, "trials": TRIALS,
            "shared_concurrency_penalty_gamma": GAMMA,
            "note": "Synthetic method-validation; not an official benchmark result.",
        },
        "queueing": results,
        "reliability": reliability(),
        "sizing_rule": {
            "formula": "C* ~= ceil(N * mu / period), then validate p99 with contention",
            "vla_example": {"N": 4, "mu_ms": 120, "period_ms": round(PERIOD_MS, 1),
                            "naive_C": math.ceil(4 * 120 / PERIOD_MS)},
            "retrieval_example": {"N": 8, "mu_ms": 25, "period_ms": round(PERIOD_MS, 1),
                                  "naive_C": math.ceil(8 * 25 / PERIOD_MS)},
        },
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
