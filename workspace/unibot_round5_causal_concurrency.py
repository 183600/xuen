#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Round 5 (v1.5) self-check: causal attribution + concurrent timing feasibility.

Stdlib only. Reads the saved 2026-12-30 leaderboard JSON and runs two
explicitly-labelled synthetic mechanism checks. Outputs to stdout.
"""
import json
import math
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent


def mde_paired(p, n, rho, alpha=0.05, power=0.80):
    z_a = 1.959963984540054
    z_b = 0.8416212335729143
    se = math.sqrt(2.0 * p * (1.0 - p) * (1.0 - rho) / n)
    return (z_a + z_b) * se * 100.0


def main():
    data = json.loads((HERE / "unibot_leaderboard_2026-12-30.json").read_text(encoding="utf-8"))
    tasks = data["tasks"]
    models = data["models"]
    p = [[m["task_metrics"][t]["success_rate"] / 100.0 for t in range(len(tasks))] for m in models]
    dur = [[m["task_metrics"][t]["avg_duration_sec"] for t in range(len(tasks))] for m in models]

    flat = [v for row in p for v in row]
    pbar = sum(flat) / len(flat)
    print("LEADERBOARD_MEAN_SUCCESS", round(pbar, 4))

    print("\nPAIRED_MDE_PP (p=%.3f, alpha=.05, power=.80)" % pbar)
    for n in (10, 32, 160, 320, 1000):
        row = ["rho=%.1f %.1fpp" % (rho, mde_paired(pbar, n, rho)) for rho in (0.0, 0.4, 0.7)]
        print("n=%4d" % n, " | ".join(row))

    print("\nREQUIRED_N_FOR_TARGET_MDE (paired, rho=.4/.7, p=%.3f)" % pbar)
    for target in (0.05, 0.08, 0.10):
        ns = []
        for rho in (0.4, 0.7):
            z_a, z_b = 1.959963984540054, 0.8416212335729143
            n = ((z_a + z_b) / target) ** 2 * 2.0 * pbar * (1.0 - pbar) * (1.0 - rho)
            ns.append(math.ceil(n))
        print("MDE=%.0fpp -> n=%d (rho=.4), n=%d (rho=.7)" % (target * 100, ns[0], ns[1]))

    print("\nTASK_CONDITIONED_GAPS (top1 vs per-task oracle)")
    gaps = []
    for t, name in enumerate(tasks):
        best = max(range(len(models)), key=lambda i: p[i][t])
        gaps.append((p[best][t] - p[0][t], name, models[best]["model_name"], p[0][t] * 100, p[best][t] * 100))
    gaps.sort(reverse=True)
    print("oracle_mean", round(sum(max(p[i][t] for i in range(len(models))) for t in range(len(tasks))) / len(tasks) * 100, 2),
          "top1_mean", round(sum(p[0]) / len(tasks) * 100, 2))
    for g, name, best, top1, bestv in gaps[:6]:
        print("+%.1fpp %-28s top1=%.1f best(%s)=%.1f" % (g * 100, name, top1, best, bestv))

    print("\nDURATION_SLACK (official 180s cap)")
    fdur = [v for row in dur for v in row]
    mean_d = sum(fdur) / len(fdur)
    max_d = max(fdur)
    print("mean=%.2fs slack=%.2fs | max=%.2fs slack=%.2fs" % (mean_d, 180.0 - mean_d, max_d, 180.0 - max_d))

    print("\nCONCURRENCY_TIMING (chunk=16 steps @30Hz, illustrative)")
    c = 16.0 / 30.0
    for label, lat in (("TabTabTab-policy-1s", 1.0), ("S2Ctrl-9B-median-1.57s", 1.57), ("S2Ctrl-27B-median-3.44s", 3.44)):
        sync_cycle = c + lat
        async_cycle = max(c, lat)
        print("%-24s c=%.3fs sync_cycle=%.3fs async_cycle=%.3fs stall/chunk=%.3fs exec_frac_sync=%.2f exec_frac_async=%.2f" % (
            label, c, sync_cycle, async_cycle, max(0.0, lat - c), c / sync_cycle, c / async_cycle))

    # ------------------------------------------------------------------
    # Synthetic SCM: observational association vs do-intervention.
    # Structure: U (latent difficulty) -> S (non-causal observed context),
    # U -> P (perception), U -> G, P -> G (perception feeds grasp),
    # U -> C (control), failure iff P or G or C. S has no path to Y.
    # ------------------------------------------------------------------
    print("\nSYNTHETIC_SCM_OBS_VS_DO (200k episodes, labelled synthetic)")
    rng = random.Random(20261230)
    N = 200000
    counts = {k: [0, 0] for k in "SPGC"}  # [x&fail, x&success]
    fails = 0
    for _ in range(N):
        u = rng.random() < 0.5
        s = rng.random() < (0.10 + 0.70 * u)
        pp = rng.random() < (0.05 + 0.50 * u)
        g = rng.random() < min(1.0, 0.05 + 0.15 * u + 0.55 * pp)
        cctl = rng.random() < (0.02 + 0.05 * u)
        fail = pp or g or cctl
        if fail:
            fails += 1
        for k, x in (("S", s), ("P", pp), ("G", g), ("C", cctl)):
            if x:
                counts[k][0 if fail else 1] += 1
    succ = N - fails
    for k in "SPGC":
        obs = counts[k][0] / fails - counts[k][1] / succ
        print("%s obs_risk_diff=%.3f" % (k, obs))

    def succ_do(fix_p=None):
        n = 200000
        s = 0
        for _ in range(n):
            u = rng.random() < 0.5
            pp = fix_p if fix_p is not None else (rng.random() < (0.05 + 0.50 * u))
            g = rng.random() < min(1.0, 0.05 + 0.15 * u + 0.55 * pp)
            cctl = rng.random() < (0.02 + 0.05 * u)
            s += not (pp or g or cctl)
        return s / n

    base = succ_do()

    def succ_do_g(fix_g=None):
        n = 200000
        s = 0
        for _ in range(n):
            u = rng.random() < 0.5
            pp = rng.random() < (0.05 + 0.50 * u)
            g = fix_g if fix_g is not None else (rng.random() < min(1.0, 0.05 + 0.15 * u + 0.55 * pp))
            cctl = rng.random() < (0.02 + 0.05 * u)
            s += not (pp or g or cctl)
        return s / n

    def succ_do_c(fix_c=None):
        n = 200000
        s = 0
        for _ in range(n):
            u = rng.random() < 0.5
            pp = rng.random() < (0.05 + 0.50 * u)
            g = rng.random() < min(1.0, 0.05 + 0.15 * u + 0.55 * pp)
            cctl = fix_c if fix_c is not None else (rng.random() < (0.02 + 0.05 * u))
            s += not (pp or g or cctl)
        return s / n

    # do(S=0) does not touch U or downstream, so delta = 0 by construction.
    print("base_success=%.3f" % base)
    print("do(S=0) delta=+0.000 (S has no causal path; confounding only)")
    print("do(P=0) delta=%+.3f" % (succ_do(False) - base))
    print("do(G=0) delta=%+.3f" % (succ_do_g(False) - base))
    print("do(C=0) delta=%+.3f" % (succ_do_c(False) - base))

    # Finite-sample observational top-factor recovery.
    print("\nSYNTHETIC_SCM_FINITE_SAMPLE_TOP_FACTOR (3000 trials; true top=P)")
    for n in (10, 40, 160):
        tally = {k: 0 for k in "SPGC"}
        valid = 0
        for _ in range(3000):
            rows = []
            for _i in range(n):
                u = rng.random() < 0.5
                s = rng.random() < (0.10 + 0.70 * u)
                pp = rng.random() < (0.05 + 0.50 * u)
                g = rng.random() < min(1.0, 0.05 + 0.15 * u + 0.55 * pp)
                cctl = rng.random() < (0.02 + 0.05 * u)
                fail = pp or g or cctl
                rows.append((s, pp, g, cctl, fail))
            nf = sum(r[4] for r in rows)
            if nf == 0 or nf == n:
                continue
            valid += 1
            best, bv = None, -9.0
            for j, k in enumerate("SPGC"):
                xf = sum(r[j] for r in rows if r[4]) / nf
                xs = sum(r[j] for r in rows if not r[4]) / (n - nf)
                v = xf - xs
                if v > bv:
                    bv, best = v, k
            tally[best] += 1
        print("n=%3d" % n, " ".join("%s=%.3f" % (k, tally[k] / valid) for k in "SPGC"))


if __name__ == "__main__":
    main()
