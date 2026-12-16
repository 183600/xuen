#!/usr/bin/env python3
"""U42 FleetWeave synthetic probe.

N isolated ports are served by a pool of stateless workers.  Counts are
synthetic method-validation only, not official benchmark results.
Compares independent per-port replicas, FIFO shared pools, and a fleet
contract/EDF pool with work stealing + optional-payload degradation.
"""
import heapq
import json
import math
import os
import random
import statistics

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "u42_fleetweave_sim_results.json")

PORTS = [1, 2, 3, 4, 8]
MODELS = {"retrieval": {"mu_ms": 25.0, "cv": 0.30},
          "vla": {"mu_ms": 120.0, "cv": 0.40}}
CHUNK_STEPS = 8
CONTROL_HZ = 30.0
PERIOD_MS = CHUNK_STEPS / CONTROL_HZ * 1000.0
STEPS = 24
TRIALS = 40
AUX_PROB = 0.5
AUX_MU_MS = 25.0
AUX_CV = 0.30
GUARD_MS = 15.0
URGENT_PROB = 0.25
URGENT_DEADLINE_MS = 180.0


def lognormal(rng, mu, cv):
    sigma = math.sqrt(math.log(1.0 + cv * cv))
    mu_log = math.log(mu) - 0.5 * sigma * sigma
    return rng.lognormvariate(mu_log, sigma)


def pct(xs, q):
    xs = sorted(xs)
    if not xs:
        return 0.0
    pos = (len(xs) - 1) * q
    lo, hi = int(math.floor(pos)), int(math.ceil(pos))
    return xs[lo] if lo == hi else xs[lo] * (hi - pos) + xs[hi] * (pos - lo)


def draw_work(seed, n_ports):
    rng = random.Random(seed)
    work, phases = [], []
    for p in range(n_ports):
        per_port = []
        for k in range(STEPS):
            base = lognormal(rng, MODELS["vla"]["mu_ms"], MODELS["vla"]["cv"])
            has_aux = rng.random() < AUX_PROB
            aux = lognormal(rng, AUX_MU_MS, AUX_CV) if has_aux else 0.0
            urgent = rng.random() < URGENT_PROB
            per_port.append((base, aux, has_aux, urgent))
        work.append(per_port)
        phases.append(rng.uniform(0.0, PERIOD_MS))
    return work, phases


def summarize(latencies, waits, hot, makespan, n_ports, topology, workers,
              degrade, aux_total, aux_kept, violations):
    hot_lat = [l for l, u in zip(latencies, hot) if u]
    return {
        "n_ports": n_ports, "topology": topology, "workers": workers,
        "degrade": degrade,
        "p50_ms": pct(latencies, 0.50), "p95_ms": pct(latencies, 0.95),
        "p99_ms": pct(latencies, 0.99), "max_ms": max(latencies),
        "hot_p95_ms": pct(hot_lat, 0.95), "hot_p99_ms": pct(hot_lat, 0.99),
        "hot_miss_rate": sum(1 for l in hot_lat if l > URGENT_DEADLINE_MS) / max(1, len(hot_lat)),
        "over_period_rate": sum(1 for x in latencies if x > PERIOD_MS) / len(latencies),
        "mean_wait_ms": statistics.mean(waits),
        "calls_per_s": len(latencies) / (makespan / 1000.0),
        "aux_kept_rate": round(aux_kept / aux_total, 3) if aux_total else 1.0,
        "session_violations": violations,
    }


def simulate(seed, n_ports, pattern, topology, c_workers, degrade=False):
    work, phases = draw_work(seed, n_ports)
    if pattern == "lockstep":
        phases = [0.0] * n_ports
    aux_total = sum(1 for p in range(n_ports) for k in range(STEPS) if work[p][k][2])

    if topology == "independent":
        latencies, waits, hot = [], [], []
        makespan = 0.0
        for p in range(n_ports):
            t = phases[p]
            for k in range(STEPS):
                base, aux, _, urgent = work[p][k]
                finish = t + base + aux
                latencies.append(finish - t)
                waits.append(0.0)
                hot.append(urgent)
                makespan = max(makespan, finish)
                if k + 1 < STEPS:
                    t = finish + PERIOD_MS
        return summarize(latencies, waits, hot, makespan, n_ports, topology,
                         c_workers, degrade, aux_total, aux_total, 0)

    events = []  # (time, kind 0=finish 1=arrival, seq, payload)
    seq = 0
    pending = []  # (port, k, arrival, base, aux, has_aux, urgent)
    free_workers = list(range(c_workers))
    latencies, waits, hot = [], [], []
    aux_kept, violations = 0, 0
    makespan = 0.0

    for p in range(n_ports):
        base, aux, has_aux, urgent = work[p][0]
        heapq.heappush(events, (phases[p], 1, seq, (p, 0, base, aux, has_aux, urgent)))
        seq += 1

    def deadline(req):
        return req[2] + (URGENT_DEADLINE_MS if req[6] else PERIOD_MS)

    def dispatch(now, wid):
        nonlocal seq, aux_kept, violations, makespan
        if not pending:
            heapq.heappush(free_workers, wid)
            return
        if topology in ("fleet_edf", "fleet_edf_deg"):
            pending.sort(key=lambda r: (deadline(r), r[2], r[0], r[1]))
        else:
            pending.sort(key=lambda r: (r[2], r[0], r[1]))
        p, k, arrival, base, aux, has_aux, urgent = pending.pop(0)
        keep_aux = has_aux
        if degrade and keep_aux:
            slack = deadline((p, k, arrival, base, aux, has_aux, urgent)) - now
            if urgent or pending or slack < GUARD_MS + AUX_MU_MS:
                keep_aux = False
        if keep_aux:
            aux_kept += 1
        finish = now + base + (aux if keep_aux else 0.0)
        latencies.append(finish - arrival)
        waits.append(now - arrival)
        hot.append(urgent)
        makespan = max(makespan, finish)
        if p < 0:
            violations += 1
        if k + 1 < STEPS:
            nb, na, nha, nu = work[p][k + 1]
            heapq.heappush(events, (finish + PERIOD_MS, 1, seq,
                                    (p, k + 1, nb, na, nha, nu)))
            seq += 1
        heapq.heappush(events, (finish, 0, seq, wid))
        seq += 1

    while events:
        t = events[0][0]
        while events and events[0][0] == t and events[0][1] == 0:
            _, _, _, wid = heapq.heappop(events)
            free_workers.append(wid)
        while pending and free_workers:
            dispatch(t, heapq.heappop(free_workers))
        while events and events[0][0] == t and events[0][1] == 1:
            _, _, _, (p, k, base, aux, has_aux, urgent) = heapq.heappop(events)
            pending.append((p, k, t, base, aux, has_aux, urgent))
        while pending and free_workers:
            dispatch(t, heapq.heappop(free_workers))

    return summarize(latencies, waits, hot, makespan, n_ports, topology,
                     c_workers, degrade, aux_total, aux_kept, violations)


def main():
    rows = []
    for n in PORTS:
        c_star = max(1, math.ceil(n * (MODELS["vla"]["mu_ms"] + AUX_PROB * AUX_MU_MS) / PERIOD_MS))
        for pattern in ("lockstep", "staggered"):
            specs = [
                ("independent", n, False),
                ("shared_fifo", 1, False),
                ("shared_fifo", min(n, c_star), False),
                ("fleet_edf", min(n, c_star), False),
                ("fleet_edf_deg", min(n, c_star), True),
            ]
            for topo, c, deg in specs:
                trials = []
                for i in range(TRIALS):
                    seed = 20261216 + 101 * i + 17 * n + (3 if pattern == "staggered" else 0)
                    r = simulate(seed, n, pattern, topo, c, deg)
                    r["degrade"] = deg
                    trials.append(r)
                keys = ("p50_ms", "p95_ms", "p99_ms", "max_ms", "hot_p95_ms",
                        "hot_p99_ms", "hot_miss_rate", "over_period_rate",
                        "mean_wait_ms", "calls_per_s", "aux_kept_rate")
                agg = {k: round(statistics.mean(t[k] for t in trials), 3) for k in keys}
                agg.update({
                    "n_ports": n, "pattern": pattern, "topology": topo,
                    "workers": c, "degrade": deg, "trials": TRIALS,
                    "session_violations_total": sum(t["session_violations"] for t in trials),
                })
                rows.append(agg)
    payload = {
        "probe": "U42 FleetWeave synthetic multi-port collaboration probe",
        "date": "2026-12-16",
        "params": {
            "ports": PORTS, "models": MODELS, "chunk_steps": CHUNK_STEPS,
            "control_hz": CONTROL_HZ, "period_ms": round(PERIOD_MS, 2),
            "steps_per_episode": STEPS, "trials": TRIALS,
            "aux_prob": AUX_PROB, "aux_mu_ms": AUX_MU_MS,
            "urgent_prob": URGENT_PROB, "urgent_deadline_ms": URGENT_DEADLINE_MS,
            "guard_ms": GUARD_MS,
            "note": "Synthetic; not official benchmark evidence. Latency includes wait.",
        },
        "rows": rows,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
