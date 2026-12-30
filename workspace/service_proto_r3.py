#!/usr/bin/env python3
"""Round 3 toy prototype: service-capacity / latency mock for UniBot remote inference.

This is a synthetic discrete-event prototype used to compare scheduling policies
before measuring real latencies in P1/P4. All timing parameters are assumptions,
not official numbers. Replace them with measured values in P1 (mock/load test)
and P4 (debug slot) and re-run.

Model:
  * N robots each request an action chunk every chunk_interval seconds.
  * A fresh plan serves q = plan_horizon / chunk_size consecutive requests;
    the other q-1 requests are cache hits (fixed small latency).
  * A phase transition forces the next request to be fresh and resets the plan.
  * Fresh plans queue for W workers (GPUs); each fresh inference takes a
    lognormal service time with mean service_mean and cv service_cv.
  * Cache-hit requests bypass the queue.
  * Metrics: fraction of fresh requests, mean/p95 fresh latency, utilization,
    and fraction of fresh requests exceeding a latency target.

Assumptions are deliberately simple; the goal is relative service-design
insight and a reusable harness, not a performance claim about the contest.
"""
from __future__ import annotations

import heapq
import math
import random
from dataclasses import dataclass, field
from typing import List


@dataclass
class Config:
    n_robots: int = 8
    episode_seconds: float = 180.0
    chunk_freq_hz: float = 30.0
    chunk_size: int = 16
    plan_horizon: int = 32
    phase_rate_per_robot: float = 8.0 / 180.0  # ~8 phase switches per episode
    n_workers: int = 8
    service_mean: float = 1.0
    service_cv: float = 0.30
    cache_hit_latency: float = 0.05
    latency_target: float = 1.5
    replications: int = 40
    seed: int = 7
    start_delay: float = 0.0


@dataclass
class Stats:
    n_requests: int = 0
    n_fresh: int = 0
    fresh_latencies: List[float] = field(default_factory=list)
    all_latencies: List[float] = field(default_factory=list)
    busy_time: float = 0.0


def lognormal_params(mean: float, cv: float):
    sigma = math.sqrt(math.log(1.0 + cv * cv))
    mu = math.log(mean) - 0.5 * sigma * sigma
    return mu, sigma


def simulate_once(cfg: Config, rng: random.Random) -> Stats:
    if cfg.plan_horizon % cfg.chunk_size != 0:
        raise ValueError("plan_horizon must be a multiple of chunk_size")
    q = cfg.plan_horizon // cfg.chunk_size
    interval = cfg.chunk_size / cfg.chunk_freq_hz
    mu, sigma = lognormal_params(cfg.service_mean, cfg.service_cv)

    stats = Stats()
    # Each worker has a free-at time; choose worker with smallest free-at.
    worker_free = [0.0] * cfg.n_workers
    # Per-robot next request time, remaining cached chunks in current plan.
    next_req = [cfg.start_delay for _ in range(cfg.n_robots)]
    cached_left = [0] * cfg.n_robots
    # Pre-generate Poisson phase-transition events per robot.
    phase_events = []
    for r in range(cfg.n_robots):
        t = 0.0
        while True:
            t += rng.expovariate(cfg.phase_rate_per_robot) if cfg.phase_rate_per_robot > 0 else float("inf")
            if t >= cfg.episode_seconds:
                break
            phase_events.append((t, r))
    phase_events.sort()
    # We only need whether a phase event happened since last request; track
    # next phase index and a per-robot forced flag.
    forced = [False] * cfg.n_robots
    pi = 0

    while True:
        # advance phase events up to next request time
        # find earliest request before episode end
        t_next = min(
            (next_req[r] for r in range(cfg.n_robots) if next_req[r] <= cfg.episode_seconds),
            default=None,
        )
        if t_next is None:
            break
        # process forced phase transitions with time <= t_next
        while pi < len(phase_events) and phase_events[pi][0] <= t_next:
            _, r = phase_events[pi]
            forced[r] = True
            pi += 1
        # process all robots whose next request is at t_next (round-robin order not critical)
        for r in range(cfg.n_robots):
            if next_req[r] != t_next:
                continue
            stats.n_requests += 1
            need_fresh = forced[r] or cached_left[r] <= 0
            if need_fresh:
                stats.n_fresh += 1
                # pick least-loaded worker; if busy, wait in its queue
                w = min(range(cfg.n_workers), key=lambda i: worker_free[i])
                start = max(t_next, worker_free[w])
                service = rng.lognormvariate(mu, sigma)
                end = start + service
                worker_free[w] = end
                latency = end - t_next
                stats.fresh_latencies.append(latency)
                stats.all_latencies.append(latency)
                stats.busy_time += service
                cached_left[r] = q - 1
                forced[r] = False
            else:
                stats.all_latencies.append(cfg.cache_hit_latency)
                cached_left[r] -= 1
            next_req[r] += interval
    return stats


def pct(values: List[float], p: float) -> float:
    if not values:
        return float("nan")
    s = sorted(values)
    k = min(len(s) - 1, max(0, int(math.ceil(p / 100.0 * len(s))) - 1))
    return s[k]


def run_config(name: str, cfg: Config) -> None:
    rng = random.Random(cfg.seed)
    fresh_lat: List[float] = []
    all_lat: List[float] = []
    n_req = n_fresh = 0
    busy = 0.0
    total_time = 0.0
    for _ in range(cfg.replications):
        st = simulate_once(cfg, rng)
        fresh_lat.extend(st.fresh_latencies)
        all_lat.extend(st.all_latencies)
        n_req += st.n_requests
        n_fresh += st.n_fresh
        busy += st.busy_time
        total_time += cfg.episode_seconds
    util = busy / (total_time * cfg.n_workers) if cfg.n_workers else float("nan")
    over = sum(1 for x in fresh_lat if x > cfg.latency_target) / max(1, len(fresh_lat))
    print(
        f"{name:28s} | fresh_frac={n_fresh / max(1, n_req):5.2f} "
        f"| util={util:5.2f} "
        f"| fresh_p50={pct(fresh_lat, 50):5.2f}s "
        f"| fresh_p95={pct(fresh_lat, 95):8.2f}s "
        f"| fresh_max={max(fresh_lat) if fresh_lat else float('nan'):8.2f}s "
        f"| >{cfg.latency_target:.1f}s={over * 100:5.1f}%"
    )


def main() -> None:
    base = Config()
    print("Toy service-capacity prototype (synthetic parameters; replace with P1/P4 measurements)")
    print(
        f"assumptions: N={base.n_robots}, episode={base.episode_seconds:.0f}s, "
        f"chunk={base.chunk_size}@{base.chunk_freq_hz:.0f}Hz "
        f"(interval={base.chunk_size / base.chunk_freq_hz:.3f}s), "
        f"service~LogN(mean={base.service_mean}s, cv={base.service_cv}), "
        f"phase_rate={base.phase_rate_per_robot:.3f}/s/robot"
    )
    print("latency target = %.1fs; percentiles over %d independent episodes per row" % (base.latency_target, base.replications))
    print("-" * 150)
    configs = [
        ("H32,W8,no-phase", Config(plan_horizon=32, phase_rate_per_robot=0.0, n_workers=8)),
        ("H32,W8,phase=8/ep", Config(plan_horizon=32, phase_rate_per_robot=8 / 180, n_workers=8)),
        ("H48,W8,no-phase", Config(plan_horizon=48, phase_rate_per_robot=0.0, n_workers=8)),
        ("H48,W8,phase=8/ep", Config(plan_horizon=48, phase_rate_per_robot=8 / 180, n_workers=8)),
        ("H48,W4,phase=8/ep", Config(plan_horizon=48, phase_rate_per_robot=8 / 180, n_workers=4)),
        ("H32,W12,phase=8/ep", Config(plan_horizon=32, phase_rate_per_robot=8 / 180, n_workers=12)),
        ("H48,W8,phase=20/ep", Config(plan_horizon=48, phase_rate_per_robot=20 / 180, n_workers=8)),
    ]
    for name, cfg in configs:
        run_config(name, cfg)
    print("-" * 150)
    print("Interpretation: H=plan horizon; W=worker (GPU) slots. "
          "Caching raises the effective plan horizon without extra training. "
          "Fresh replanning on every phase can invalidate the capacity saving.")
    print("Note: this ignores batching, async prefetch, network jitter, and "
          "controller starvation; add them in P1 before drawing quantitative conclusions.")


if __name__ == "__main__":
    main()
