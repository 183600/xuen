#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
import math
from pathlib import Path

import numpy as np


HERE = Path(__file__).resolve().parent


def phi(z):
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def main():
    data = json.loads((HERE / "unibot_leaderboard_2026-12-30.json").read_text(encoding="utf-8"))
    tasks = data["tasks"]
    models = data["models"]
    p = np.array(
        [[mt["success_rate"] for mt in m["task_metrics"]] for m in models],
        dtype=float,
    ) / 100.0
    step = np.array(
        [[mt["step_score"] for mt in m["task_metrics"]] for m in models],
        dtype=float,
    )
    dur = np.array(
        [[mt["avg_duration_sec"] for mt in m["task_metrics"]] for m in models],
        dtype=float,
    )

    print("LEADERBOARD")
    for i, m in enumerate(models):
        print(
            i + 1,
            m["model_name"],
            m["user_name"],
            round(m["avg_success_rate"], 1),
            round(m["avg_step_score"], 1),
            round(m["avg_duration_sec"], 2),
        )

    print("\nSTEP_SCORE_VS_SUCCESS")
    x = p.reshape(-1)
    y = step.reshape(-1) / 100.0
    a = np.vstack([np.ones_like(x), x]).T
    coef = np.linalg.lstsq(a, y, rcond=None)[0]
    pred = a @ coef
    r2 = 1.0 - ((y - pred) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    resid = (y - pred) * 100.0
    ratio = step[p > 0] / (p[p > 0] * 100.0)
    print("step_points = %.3f + %.4f * success_pct, R2=%.4f" % (coef[0] * 100.0, coef[1], r2))
    print("residual_pct_points min/max", round(resid.min(), 2), round(resid.max(), 2))
    print("P/S ratio min/max", round(ratio.min(), 3), round(ratio.max(), 3))

    print("\nDURATION")
    print(
        "mean/min/max/p50/p90",
        round(dur.mean(), 2),
        round(dur.min(), 2),
        round(dur.max(), 2),
        round(np.median(dur), 2),
        round(np.percentile(dur, 90), 2),
    )
    print("corr(duration, success)", round(float(np.corrcoef(dur.reshape(-1), x)[0, 1]), 4))

    def unpaired(i, j):
        d = p[i].mean() - p[j].mean()
        pa = p[i].mean()
        pb = p[j].mean()
        se = math.sqrt(pa * (1 - pa) / 320.0 + pb * (1 - pb) / 320.0)
        lo = d - 1.96 * se
        hi = d + 1.96 * se
        return d * 100.0, lo * 100.0, hi * 100.0, phi(d / se)

    print("\nPAIRWISE_UNPAIRED_320_RUNS")
    for i in range(1, 8):
        d, lo, hi, prob = unpaired(0, i)
        print(
            "top1-top%d diff=%.2f CI=[%.2f, %.2f] P(>0)=%.2f" % (i + 1, d, lo, hi, prob)
        )
    for i, j in [(1, 2), (2, 3), (0, 3), (0, 4), (3, 4)]:
        d, lo, hi, prob = unpaired(i, j)
        print(
            "top%d-top%d diff=%.2f CI=[%.2f, %.2f] P(>0)=%.2f"
            % (i + 1, j + 1, d, lo, hi, prob)
        )

    rng = np.random.default_rng(20261230)
    n_sim = 20000
    succ = (rng.random((n_sim, 8, 32, 10)) < p[None, :, :, None]).mean(axis=(2, 3)) * 100.0
    win = np.bincount(succ.argmax(axis=1), minlength=8) / n_sim
    print("\nRANK1_PROB_20K_SIM_10RUNS_PER_TASK")
    for i, m in enumerate(models):
        print(i + 1, m["model_name"], round(win[i] * 100.0, 2))

    s = (rng.random((50000, 32)) < p[0][None, :]).mean(axis=1) * 100.0
    print(
        "\nTOP1_32_RUN_SIM mean/CI",
        round(float(s.mean()), 2),
        np.round(np.percentile(s, [2.5, 97.5]), 2),
    )
    print(
        "TOP1_BEATS_TOP2_TASKS",
        int((p[0] > p[1]).sum()),
        int((p[0] < p[1]).sum()),
        int((p[0] == p[1]).sum()),
    )

    print("\nVARIANCE_DECOMPOSITION")
    grand = p.mean()
    pbar_t = p.mean(axis=0)
    pbar_m = p.mean(axis=1)
    ss_t = 8 * ((pbar_t - grand) ** 2).sum()
    ss_m = 32 * ((pbar_m - grand) ** 2).sum()
    ss_tot = ((p - grand) ** 2).sum()
    ss_int = ss_tot - ss_t - ss_m
    print(
        "task/model/interaction",
        round(ss_t / ss_tot * 100.0, 1),
        round(ss_m / ss_tot * 100.0, 1),
        round(ss_int / ss_tot * 100.0, 1),
    )
    print(
        "ORACLE_PER_TASK_MAX",
        round(float(np.max(p, axis=0).mean() * 100.0), 2),
        "TOP1",
        round(float(p[0].mean() * 100.0), 2),
        "GAP",
        round(float((np.max(p, axis=0).mean() - p[0].mean()) * 100.0), 2),
    )

    cs = [np.corrcoef(p[i], p[k])[0, 1] for i in range(8) for k in range(i + 1, 8)]
    print("\nCROSS_MODEL_TASK_CORR mean/min/max", round(float(np.mean(cs)), 3), round(float(min(cs)), 3), round(float(max(cs)), 3))

    print("\nMDE_80POWER_ALPHA05")
    for pp in (0.265, 0.30):
        for rho in (0.0, 0.1, 0.4, 0.7):
            se = math.sqrt(2.0 * pp * (1.0 - pp) / 320.0 * (1.0 - rho))
            mde = (1.96 + 0.84) * se * 100.0
            print("p=%.3f rho=%.1f mde=%.1fpp" % (pp, rho, mde))

    tm = p.mean(axis=0) * 100.0
    print("\nTASK_MEANS_LOW")
    for i in np.argsort(tm)[:8]:
        print(tasks[i], round(float(tm[i]), 1))
    print("TASK_MEANS_HIGH")
    for i in np.argsort(tm)[-8:]:
        print(tasks[i], round(float(tm[i]), 1))
    print("TOP1_LOW")
    for i in np.argsort(p[0])[:5]:
        print(tasks[i], round(float(p[0, i] * 100.0), 1))
    print("TOP1_HIGH")
    for i in np.argsort(p[0])[-5:][::-1]:
        print(tasks[i], round(float(p[0, i] * 100.0), 1))

    ph = 0.316
    n = 32
    z = 1.96
    den = 1.0 + z * z / n
    center = (ph + z * z / (2 * n)) / den
    half = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / den
    print("\nTABTABTAB_32RUN_WILSON", round((center - half) * 100.0, 1), round((center + half) * 100.0, 1))
    print("TABTABTAB_32RUN_NORMAL", round((ph - 1.96 * math.sqrt(ph * (1 - ph) / n)) * 100.0, 1), round((ph + 1.96 * math.sqrt(ph * (1 - ph) / n)) * 100.0, 1))


if __name__ == "__main__":
    main()
