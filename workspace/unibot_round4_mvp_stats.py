#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Round-4 (v1.5) pure-stdlib self-check for SLICE / MVP positioning.

Input : unibot_leaderboard_2026-12-30.json (8 models x 32 tasks)
Outputs:
  1) wedge score W_t = (100 - mean_success_t) * across_model_sd_t / 100
  2) MDE / required sample-size tables for paired/unpaired binary success
  3) full 32-task x 10-run evaluation wall-clock from reported durations
  4) clustering sensitivity (effective sample size penalty)
  5) positioning target summary
No third-party dependency.
"""
import json
import math
import statistics as st
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "unibot_leaderboard_2026-12-30.json"

Z_975 = 1.959963984540054
Z_80 = 0.8416212335729143


def mde_pp(p, n, rho):
    """Two-sided alpha=.05, power=.80, paired binary outcomes, n/arm."""
    return 100.0 * (Z_975 + Z_80) * math.sqrt(
        2.0 * p * (1.0 - p) * (1.0 - rho) / n
    )


def required_n(p, delta, rho):
    return 2.0 * p * (1.0 - p) * (1.0 - rho) * (
        (Z_975 + Z_80) / delta
    ) ** 2


def main():
    d = json.loads(DATA.read_text(encoding="utf-8"))
    tasks = d["tasks"]
    models = d["models"]
    n_models = len(models)

    rows = []
    for ti, task in enumerate(tasks):
        xs = [m["task_metrics"][ti]["success_rate"] for m in models]
        mean = st.mean(xs)
        sd = st.pstdev(xs)
        best = max(xs)
        worst = min(xs)
        rows.append(
            {
                "task": task,
                "mean": mean,
                "sd": sd,
                "best": best,
                "worst": worst,
                "range": best - worst,
                "headroom_best": 100.0 - best,
                "oracle_gap": best - mean,
                "wedge": (100.0 - mean) * sd / 100.0,
            }
        )
    rows_wedge = sorted(rows, key=lambda r: r["wedge"], reverse=True)
    rows_mean = sorted(rows, key=lambda r: r["mean"])

    print("=" * 78)
    print("UNIBOT ROUND-4 MVP/POSITIONING SELF-CHECK (data: 8 models x 32 tasks)")
    print("=" * 78)
    print(f"tasks={len(tasks)} models={n_models} cells={len(tasks) * n_models}")
    mean_of_means = st.mean(r["mean"] for r in rows)
    mean_best = st.mean(r["best"] for r in rows)
    mean_sd = st.mean(r["sd"] for r in rows)
    print(
        f"overall mean_of_task_means={mean_of_means:.2f}% | "
        f"mean_best={mean_best:.2f}% | mean_headroom_best={100 - mean_best:.2f}pp"
    )
    print(
        f"per-task across-model sd: min={min(r['sd'] for r in rows):.2f} "
        f"median={st.median([r['sd'] for r in rows]):.2f} "
        f"max={max(r['sd'] for r in rows):.2f}"
    )

    print("\n[1] WEDGE SCORE  W_t = (100-mean_t)*sd_t/100  (top 12)")
    print(
        "task | mean | sd | best | worst | range | headroom_best | "
        "oracle_gap(best-mean) | W_t"
    )
    for r in rows_wedge[:12]:
        print(
            f"{r['task']} | {r['mean']:.2f} | {r['sd']:.2f} | "
            f"{r['best']:.2f} | {r['worst']:.2f} | {r['range']:.2f} | "
            f"{r['headroom_best']:.2f} | {r['oracle_gap']:.2f} | "
            f"{r['wedge']:.2f}"
        )

    print("\n[1b] Lowest-mean tasks (universal difficulty)")
    for r in rows_mean[:8]:
        print(
            f"{r['task']} | mean={r['mean']:.2f} best={r['best']:.2f} "
            f"sd={r['sd']:.2f} W={r['wedge']:.2f}"
        )

    print("\n[2] MDE (pp) p=0.25, alpha=.05 two-sided, power=.80, paired binary")
    print("n/arm | rho=0.0 | rho=0.4 | rho=0.7")
    for n in (10, 30, 80, 160, 320, 640):
        vals = [mde_pp(0.25, n, rho) for rho in (0.0, 0.4, 0.7)]
        print(f"{n:5d} | {vals[0]:7.1f} | {vals[1]:7.1f} | {vals[2]:7.1f}")

    print("\n[3] Required paired n/arm (p=0.25) for target delta")
    print("delta(pp) | rho=0.0 | rho=0.4 | rho=0.7 | rho=0.8 | rho=0.9")
    for delta in (0.05, 0.08, 0.10):
        vals = [
            math.ceil(required_n(0.25, delta, rho))
            for rho in (0.0, 0.4, 0.7, 0.8, 0.9)
        ]
        print(
            f"{delta * 100:8.0f} | {vals[0]:7d} | {vals[1]:7d} | "
            f"{vals[2]:7d} | {vals[3]:7d} | {vals[4]:7d}"
        )

    print("\n[4] Full evaluation wall-clock (32 tasks x 10 runs = 320 runs/model)")
    secs = []
    for m in models:
        s = sum(tm["avg_duration_sec"] for tm in m["task_metrics"]) * 10.0
        secs.append(s)
        print(
            f"{m['model_name']:16s} avg_run={m['avg_duration_sec']:5.2f}s "
            f"total={s / 3600:5.2f}h serial  {s / 3600 / 8:4.2f}h @8 robots"
        )
    print(
        f"mean total={st.mean(secs) / 3600:.2f}h serial "
        f"({st.mean(secs) / 3600 / 8:.2f}h @8 robots); "
        f"min={min(secs) / 3600:.2f}h max={max(secs) / 3600:.2f}h"
    )

    print("\n[5] Clustering sensitivity (arXiv:2612.41997 reports n_eff 1.5-3.4x smaller)")
    print("scenario: nominal 320 runs/arm (full 32x10 submission)")
    for factor in (1.0, 1.5, 3.4):
        n_eff = 320.0 / factor
        print(
            f"effective-n factor {factor:.1f}x -> n_eff={n_eff:5.1f} | "
            f"MDE unpaired(rho=0)={mde_pp(0.25, n_eff, 0.0):5.1f}pp | "
            f"MDE paired(rho=.7)={mde_pp(0.25, n_eff, 0.7):5.1f}pp"
        )

    print("\n[6] Positioning target")
    top = max(m["avg_success_rate"] for m in models)
    print(f"current #1={top:.2f}% | verified #1 target >= {top + 5.3:.2f}% "
          f"(+5.3pp = MDE at n=320, rho=.7, p=.25)")
    print(f"mean leaderboard model={st.mean(m['avg_success_rate'] for m in models):.2f}%")
    print("NOTE: unpaired official comparison at n=320 has MDE~9.6pp; "
          "5pp-level claims require paired replay or clustered-aware design.")


if __name__ == "__main__":
    main()
