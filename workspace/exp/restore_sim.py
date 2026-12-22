#!/usr/bin/env python3
"""RESTORE recovery-loop sanity simulation.

This is a parameterized Monte Carlo used only to generate directional
hypotheses for the UniBot-V1 proposal. It is NOT a real-robot result and
must be calibrated in the digital twin / debug channel before use.

Run:
    PYTHONPATH=.pylibs python3 exp/restore_sim.py
"""
import json
import os
import time

import numpy as np

B = 180.0          # episode budget (s)
C = 0.17           # speculative chunk wall-clock (s)
K = 10             # milestones / subtasks
D = 8.0            # nominal active time per milestone (s)
LAM = 0.25         # failure probability per milestone
H = 1 - (1 - LAM) ** (C / D)
R_REC = 0.70       # recovery option success probability
C_REC = 3.0        # recovery wall-clock cost (s)
MAX_ATTEMPTS = 3
REC_BUDGET = 0.30 * B
FA_HARM = 0.10

PROFILES = {
    "B0 no-recovery": dict(recall=0.0, fa_m=0.00, delay=0.0),
    "B1 aggressive": dict(recall=0.98, fa_m=0.30, delay=0.2),
    "B2 uncalibrated": dict(recall=0.90, fa_m=0.10, delay=0.5),
    "B3 calibrated": dict(recall=0.90, fa_m=0.05, delay=0.5),
    "B4 conservative": dict(recall=0.70, fa_m=0.01, delay=1.0),
    "B5 oracle": dict(recall=1.00, fa_m=0.00, delay=0.0),
}


def run(profile, n_ep=20000, c_rec=C_REC, fa_harm=FA_HARM, spec=False, seed=0):
    rng = np.random.default_rng(seed)
    rec_cost = 1.2 if spec else c_rec
    delay = profile["delay"] * (0.4 if spec else 1.0)
    fa_chunk = 1 - (1 - profile["fa_m"]) ** (C / D)
    succ = 0
    timeouts = 0
    rec_attempts = 0
    rec_time = 0.0
    total_time = 0.0
    for _ in range(n_ep):
        t = 0.0
        milestone = 0
        prog = 0.0
        failed = False
        attempts = 0
        rtime = 0.0
        while milestone < K:
            if t >= B:
                break
            if rng.random() < fa_chunk:
                t += rec_cost
                rtime += rec_cost
                attempts += 1
                if rng.random() < fa_harm:
                    prog = 0.0
                    if rng.random() < 0.15:
                        failed = True
                        break
                if t >= B or rtime > REC_BUDGET:
                    break
                continue
            if rng.random() < H:
                if rng.random() > profile["recall"]:
                    failed = True
                    break
                t += delay + rec_cost
                rtime += delay + rec_cost
                attempts += 1
                if t >= B or rtime > REC_BUDGET:
                    break
                if rng.random() < R_REC:
                    continue
                ok = False
                for _a in range(MAX_ATTEMPTS - 1):
                    t += rec_cost
                    rtime += rec_cost
                    attempts += 1
                    if t >= B or rtime > REC_BUDGET:
                        break
                    if rng.random() < R_REC:
                        ok = True
                        break
                if not ok:
                    failed = True
                    break
                continue
            t += C
            prog += C
            if prog >= D:
                milestone += 1
                prog = 0.0
        total_time += min(t, B)
        if milestone >= K and not failed:
            succ += 1
        elif t >= B:
            timeouts += 1
        rec_attempts += attempts
        rec_time += rtime
    return dict(
        success=succ / n_ep,
        timeout=timeouts / n_ep,
        mean_time=total_time / n_ep,
        mean_rec_attempts=rec_attempts / n_ep,
        mean_rec_time=rec_time / n_ep,
    )


def main():
    t0 = time.time()
    out = {"params": dict(B=B, C=C, K=K, D=D, LAM=LAM, R_REC=R_REC,
                          C_REC=C_REC, MAX_ATTEMPTS=MAX_ATTEMPTS,
                          REC_BUDGET=REC_BUDGET, FA_HARM=FA_HARM),
           "main": {}, "sweep": []}
    for name, p in PROFILES.items():
        out["main"][name] = run(p, seed=1)
        if name in ("B1 aggressive", "B3 calibrated", "B5 oracle"):
            out["main"][name]["with_spec_recovery"] = run(p, spec=True, seed=2)["success"]
        print(name, out["main"][name])

    for c_rec in (2.0, 5.0, 8.0):
        for fa_harm in (0.05, 0.30, 0.60):
            vals = {k: run(p, n_ep=4000, c_rec=c_rec, fa_harm=fa_harm, seed=7)
                    for k, p in PROFILES.items()
                    if k in ("B1 aggressive", "B3 calibrated", "B5 oracle")}
            row = dict(c_rec=c_rec, fa_harm=fa_harm,
                       **{k: v["success"] for k, v in vals.items()})
            out["sweep"].append(row)
            print(c_rec, fa_harm, row)

    adaptive = []
    for row in out["sweep"]:
        if row["c_rec"] <= 2.0 and row["fa_harm"] < 0.45:
            adaptive.append(row["B1 aggressive"])
        else:
            adaptive.append(row["B3 calibrated"])
    out["adaptive_rule_mean"] = float(np.mean(adaptive))
    out["fixed_calibrated_mean"] = float(np.mean([r["B3 calibrated"] for r in out["sweep"]]))
    out["fixed_aggressive_mean"] = float(np.mean([r["B1 aggressive"] for r in out["sweep"]]))
    out["elapsed_s"] = time.time() - t0
    print("means", out["adaptive_rule_mean"], out["fixed_calibrated_mean"],
          out["fixed_aggressive_mean"], "elapsed", out["elapsed_s"])

    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "restore_results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
