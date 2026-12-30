#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LARQ/TEMPO-RECALL mechanism sanity check (v1.5).

NOT a real-robot result. It only makes the latency/staleness trade-off and
retrieval-call budget explicit so that A.20/A.21 have falsifiable gates.

Outputs:
  1) latency feasibility & observation-age trade-off under lognormal latency
  2) scheduler comparison: sync / naive-async / stale-aware / padded fallback
  3) retrieval call-budget arithmetic for per-step vs per-subtask vs per-event
"""
from __future__ import annotations
import math

DT = 1.0 / 30.0          # 30 Hz control (matching official G1 data)
EPS_STALL = 0.01         # target tail stall probability


def lognormal_from_p50_p99(p50_ms: float, p99_ms: float, n: int = 200000, seed: int = 0):
    import random
    sigma = (math.log(p99_ms) - math.log(p50_ms)) / 2.326347874  # z_0.99
    mu = math.log(p50_ms)
    rng = random.Random(seed)
    return [rng.lognormvariate(mu, sigma) for _ in range(n)]


def mean(xs):
    return sum(xs) / len(xs)


def quantile(xs, q):
    s = sorted(xs)
    i = min(len(s) - 1, max(0, int(math.ceil(q * len(s))) - 1))
    return s[i]


def scenario_table():
    scenarios = [
        ("fast_edge", 60.0, 200.0),
        ("typical", 250.0, 900.0),
        ("tabtabtab_like", 800.0, 1500.0),
    ]
    print("== 1. latency feasibility (dt=33.3ms; lognormal fitted to P50/P99) ==")
    print("H  H*dt(ms)  scenario         P50(ms) P99(ms)  q99<=Hdt?  "
          "lead=q99  P(stall)  meanAge(ms)  p95Age(ms)  E[stall](ms)")
    for H in (8, 16, 24, 32):
        cycle = H * DT * 1000.0
        for name, p50, p99 in scenarios:
            xs = lognormal_from_p50_p99(p50, p99, n=50000, seed=1)
            q99 = quantile(xs, 0.99)
            feasible = q99 <= cycle
            lead = min(q99, cycle)  # request as late as possible under 1% tail
            stall = [max(0.0, x - lead) for x in xs]
            age = [max(lead, x) for x in xs]
            print(f"{H:>2} {cycle:>9.1f}  {name:<14} {p50:>7.1f} {p99:>7.1f}  "
                  f"{str(feasible):<9} {lead:>8.1f} {sum(v>0 for v in stall)/len(xs):>8.3f} "
                  f"{mean(age):>10.1f} {quantile(age,0.95):>10.1f} {mean(stall):>11.2f}")


def scheduler_table():
    print("\n== 2. scheduler comparison (H=16, dt=33.3ms, typical P50=250/P99=900ms) ==")
    H = 16
    cycle = H * DT * 1000.0
    xs = lognormal_from_p50_p99(250.0, 900.0, n=50000, seed=2)
    modes = [
        ("sync_wait_each_boundary", 0.0, 0.0),
        ("naive_async_at_chunk_start", cycle, 0.0),
        ("stale_aware_lead=350ms", 350.0, 0.0),
        ("stale_aware_lead=350ms+pad4", 350.0, 4 * DT * 1000.0),
        ("stale_aware_lead=500ms+pad4", 500.0, 4 * DT * 1000.0),
    ]
    print(f"{'mode':<34} {'stall_rate':>10} {'mean_stall(ms)':>15} "
          f"{'meanAge(ms)':>12} {'p95Age(ms)':>11} {'mean_cycle(ms)':>15}")
    for name, lead, pad in modes:
        if name == "sync_wait_each_boundary":
            ages = xs[:]
            stalls = xs[:]
            cyc = [cycle + x for x in xs]
        else:
            stalls = [max(0.0, x - lead - pad) for x in xs]
            ages = [max(lead, x) for x in xs]
            cyc = [cycle + s for s in stalls]
        print(f"{name:<34} {sum(s>0 for s in stalls)/len(xs):>10.3f} "
              f"{mean(stalls):>15.2f} {mean(ages):>12.1f} "
              f"{quantile(ages,0.95):>11.1f} {mean(cyc):>15.1f}")


def retrieval_budget():
    print("\n== 3. retrieval call budget (mean task duration 44.38s, 30Hz) ==")
    dur = 44.38
    steps = dur * 30
    print(f"steps per episode @30Hz ≈ {steps:.0f}; "
          f"180s timeout steps ≈ {180*30:.0f}")
    calls = [
        ("per_control_step", steps),
        ("per_subtask_(8/ep)", 8),
        ("per_event_(2/ep)", 2),
        ("task_start_once", 1),
    ]
    for name, n in calls:
        for lat in (20.0, 60.0, 300.0, 1000.0):
            total = n * lat / 1000.0
            print(f"{name:<22} calls={n:>7.1f} lat={lat:>6.1f}ms "
                  f"total={total:7.2f}s  share_of_44s={total/dur*100:6.1f}%  "
                  f"fits_180s={total < 180}")
        print()


if __name__ == "__main__":
    scenario_table()
    scheduler_table()
    retrieval_budget()
