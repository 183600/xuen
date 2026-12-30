#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KAIROS round (v1.5) stats: spatio-temporal failure economics, evaluation power,
and per-success cost tables. Reads the 2026-12-30 leaderboard snapshot."""
import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
Z_A = 1.959963984540054
Z_B = 0.8416212335729143


def n_per_arm(delta, p, rho, alpha=0.05, power=0.8):
    za = Z_A if abs(alpha - 0.05) < 1e-12 else abs(np.percentile(np.random.default_rng(0).normal(size=200000), 100*(1-alpha/2)))
    zb = Z_B if abs(power - 0.8) < 1e-12 else Z_B
    return 2.0 * (za + zb) ** 2 * p * (1 - p) * (1 - rho) / (delta ** 2)


def mde(n, p, rho, alpha=0.05, power=0.8):
    se = math.sqrt(2.0 * p * (1 - p) / n * (1 - rho))
    return (Z_A + Z_B) * se


def main():
    data = json.loads((HERE / "unibot_leaderboard_2026-12-30.json").read_text(encoding="utf-8"))
    tasks = data["tasks"]
    models = data["models"]
    p = np.array([[mt["success_rate"] for mt in m["task_metrics"]] for m in models]) / 100.0
    dur = np.array([[mt["avg_duration_sec"] for mt in m["task_metrics"]] for m in models])

    print("=== 1. PORTFOLIO HEADROOM ===")
    top1 = p[0].mean()
    oracle = p.max(axis=0).mean()
    task_means = p.mean(axis=0)
    print(f"top1={top1*100:.2f}% oracle_per_task={oracle*100:.2f}% headroom={(oracle-top1)*100:.2f}pp")
    print(f"headroom_per_task pp: min={(p.max(axis=0)-p[0]).min()*100:.1f} max={(p.max(axis=0)-p[0]).max()*100:.1f} median={np.median(p.max(axis=0)-p[0])*100:.1f}")
    print(f"task mean min={task_means.min()*100:.1f}% max={task_means.max()*100:.1f}%")
    # success share of top-5 tasks vs bottom 5
    order = np.argsort(task_means)[::-1]
    print("top-5 task mean", round(task_means[order[:5]].mean()*100,1), "bottom-5", round(task_means[order[-5:]].mean()*100,1))

    print("\n=== 2. EVALUATION POWER ECONOMICS ===")
    print("n per arm / total runs for alpha=.05 power=.8, p=0.28; ratio to 320 runs/condition")
    for dpp in (2, 3, 5, 8, 10):
        for rho in (0.0, 0.4, 0.7):
            n = n_per_arm(dpp / 100.0, 0.28, rho)
            print(f"delta={dpp:2d}pp rho={rho:.1f} n/arm={n:7.0f} total={2*n:7.0f} x_budget={2*n/320:5.2f}")
        print()
    print("MDE at 10 runs/task, pooled over k tasks (paired rho=.4, p=.28)")
    for k in (1, 2, 4, 8, 16, 32):
        n = 10 * k
        print(f"k={k:2d} n/arm={n:3d} MDE={mde(n, 0.28, 0.4)*100:5.1f}pp")
    print("MDE at official 320/arm for reference:", round(mde(320, 0.28, 0.4)*100, 1), "pp")

    print("\n=== 3. COST PER SUCCESS (illustrative) ===")
    t = 44.02
    print("success p | attempts/success | robot-sec/success | robot-min/success | $ at 14.34/h | $ at 90.98/h | succ/robot-hour(44s cap)")
    for pv in (0.205, 0.297, 0.5, 0.7, 0.9):
        att = 1 / pv
        secs = t / pv
        hourly = 3600 / t * pv
        print(f"{pv:7.3f} | {att:8.2f} | {secs:8.1f} | {secs/60:7.2f} | {secs/3600*14.34:7.2f} | {secs/3600*90.98:7.2f} | {hourly:7.1f}")
    print("100x reliability gap: benchmark best 0.297 vs deployment example 0.9999 -> attempts/success", round(1/0.297,2), "vs", round(1/0.9999,2))

    print("\n=== 4. TWIN / DATA ACCEPTANCE MULTIPLIERS ===")
    for acc in (0.30, 0.343, 0.60, 0.80):
        print(f"acceptance={acc:.3f} -> cost per accepted unit = raw_cost/{acc:.3f} = {1/acc:.2f}x raw")
    print("TabTabTab sim replay: 299/872 =", round(299/872*100, 1), "% ->", round(872/299, 2), "x raw per accepted")
    print("ReShoot pure-gen drop: 96.9 -> 77.0 =", round(96.9-77.0,1), "pp")
    print("A.13 paired rho=.7 reduces required n by factor", round(1-0.7,2), "; rho=.4 factor", round(1-0.4,2))

    print("\n=== 5. SERVING / GPU ECONOMICS (literature anchors) ===")
    print("TabTabTab: 8 G1 with 2xH20 policy + 1xH20 orchestrator each = 24 H20 -> 3 GPU/robot")
    print("XINFER ERC: 18/15/24 robots per GPU (VLA-2B/Wall-OSS-0.5/pi0.5) vs Robion 11/10/19")
    print("MotionServe: up to 96 robots on one H200; throughput +17.7-20.2% X-VLA; success +8.98pp at N=96 (X-VLA)")
    print("Agility illustrative RaaS $8,500/mo vs ownership; Robotics Ledger base $14.34/h, 1:1 minder $90.98/h")
    print("AGIBOT G2: 1730 tasks / 6 robots / 24h = 12 tasks/robot-hour; ~EUR0.55/task floor excluding integration/support")


if __name__ == "__main__":
    main()
