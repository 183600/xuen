#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Round-4 (v1.5) grasp-stage decomposition / power helper.

Input: unibot_leaderboard_2026-12-30.json (for baseline task success levels).
Output: /tmp/opencode/round4_grasp_power.out
"""
import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
OUT = Path("/tmp/opencode/round4_grasp_power.out")


def mde(pp, n, rho=0.0, alpha=0.05, power=0.80):
    z = 1.959963984540054 if alpha == 0.05 else 1.96
    zb = 0.8416212335729143 if power == 0.80 else 0.84
    se = math.sqrt(2.0 * pp * (1.0 - pp) / n * (1.0 - rho))
    return (z + zb) * se * 100.0


def main():
    data = json.loads((HERE / "unibot_leaderboard_2026-12-30.json").read_text(encoding="utf-8"))
    models = data["models"]
    p = np.array([[mt["success_rate"] for mt in m["task_metrics"]] for m in models]) / 100.0
    top1 = p[0]
    mean_pp = float(p.mean())

    lines = []
    lines.append("BASELINE")
    lines.append(f"top1_mean={top1.mean()*100:.2f}% all8_mean={mean_pp*100:.2f}%")
    lines.append("")
    lines.append("GRASP_STAGE_DECOMPOSITION: full_success = grasp_success * conditional_rest")
    lines.append("If full p=0.30 and grasp-stage success g, conditional rest r=p/g.")
    lines.append("To gain +5pp full task, need delta_g = 0.05/r = 0.05*g/0.30.")
    lines.append("grasp_success g | conditional_rest r | needed delta_g for +5pp | full p after +5pp")
    for g in (0.50, 0.60, 0.70, 0.80, 0.85, 0.90):
        pfull = 0.30
        r = pfull / g
        need = 0.05 / r
        lines.append(f"{g:.2f} | {r:.3f} | {need*100:.1f}pp | {pfull*100+5:.1f}%")
    lines.append("")
    lines.append("MDE at n paired units (alpha=.05, power=.80)")
    lines.append("metric p | n=30 rho=0 | n=30 rho=.4 | n=30 rho=.7 | n=100 rho=0 | n=320 rho=0 | n=320 rho=.4 | n=320 rho=.7")
    for pp in (0.30, 0.50, 0.70):
        vals = [
            mde(pp, 30, 0.0), mde(pp, 30, 0.4), mde(pp, 30, 0.7),
            mde(pp, 100, 0.0), mde(pp, 320, 0.0), mde(pp, 320, 0.4), mde(pp, 320, 0.7),
        ]
        lines.append(f"{pp:.2f} | " + " | ".join(f"{v:.1f}pp" for v in vals))
    lines.append("")
    lines.append("TOP1 PER-TASK SUCCESS DISTRIBUTION")
    lines.append("min=%.1f p25=%.1f p50=%.1f p75=%.1f max=%.1f" % (
        top1.min()*100, np.percentile(top1, 25)*100, np.median(top1)*100,
        np.percentile(top1, 75)*100, top1.max()*100))
    lines.append("tasks below 25%%: %d/32; below 30%%: %d/32" % (
        int((top1 < 0.25).sum()), int((top1 < 0.30).sum())))
    lines.append("")
    lines.append("MICRO-METRIC POWER: per-task 10 runs, 3 pilot tasks = 30 paired runs")
    lines.append("Detectable grasp-stage delta at g=0.70, rho=0.4: %.1fpp" % mde(0.70, 30, 0.4))
    lines.append("Detectable full-task delta at p=0.30, rho=0.4: %.1fpp" % mde(0.30, 30, 0.4))
    text = "\n".join(lines)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
