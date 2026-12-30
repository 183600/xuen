#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Round-4 (v1.5) pure-stdlib sanity stats:
1) per-task augmentation priority from live leaderboard (headroom x model spread);
2) calibration math for MLLM augmentation gates (agreement bias -> accepted-set label noise).
No numpy dependency.
"""
import json
import math
import statistics as st
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "unibot_leaderboard_2026-12-30.json"


def pct(x):
    return round(100.0 * x, 2)


def ppv(sens, spec, bad_rate):
    """P(valid | accepted) when verifier accepts good with sens and bad with 1-spec.
    Here 'bad' = invalid augmentation, and a calibrated verifier should REJECT bad:
    sens = P(accept | valid), spec = P(reject | invalid).
    """
    num = sens * (1.0 - bad_rate)
    den = num + (1.0 - spec) * bad_rate
    return num / den if den else 0.0


def max_mix_for_noise(precision, max_invalid=0.02):
    """If augmented pool has validity=precision and we mix at fraction f,
    invalid fraction in training <= f*(1-precision) <= max_invalid."""
    if precision >= 1.0:
        return 1.0
    return min(1.0, max_invalid / (1.0 - precision))


def main():
    d = json.loads(DATA.read_text(encoding="utf-8"))
    tasks = d["tasks"]
    models = d["models"]
    ns = len(models)

    rows = []
    for ti, task in enumerate(tasks):
        xs = [m["task_metrics"][ti]["success_rate"] for m in models]
        mean = st.mean(xs)
        sd = st.pstdev(xs)
        rng = max(xs) - min(xs)
        # priority: high headroom (low mean) x disagreement (sd) x step/rank relevance
        prio = (100.0 - mean) * sd / 100.0
        best = max(xs)
        rows.append((prio, sd, rng, mean, best, task))
    rows.sort(reverse=True)
    print("AUGMENTATION_PRIORITY_TASKS (prio=(100-mean)*sd/100; headroom x model spread)")
    print("task | mean_success | sd | range | best | prio")
    for prio, sd, rng, mean, best, task in rows[:10]:
        print(f"{task} | {mean:.2f} | {sd:.2f} | {rng:.2f} | {best:.2f} | {prio:.2f}")
    print(f"ALL_TASKS mean_of_means={st.mean(rows[i][3] for i in range(len(rows))):.2f}")

    # model spread stats by task
    print(
        "TASK_SD min/median/max",
        round(min(r[1] for r in rows), 2),
        round(st.median([r[1] for r in rows]), 2),
        round(max(r[1] for r in rows), 2),
    )

    print("\nGATE_CALIBRATION (PPV of accepted augmented samples)")
    print("bad_rate = share of candidate augmentations that are invalid (label/contact/geometry broken)")
    print("raw MLLM verifier (agreement bias): sens=0.90, spec=0.50")
    print("calibrated gate (SGV + action replay + affordance): sens=0.95, spec=0.90")
    for b in (0.1, 0.2, 0.3, 0.5):
        raw = ppv(0.90, 0.50, b)
        cal = ppv(0.95, 0.90, b)
        print(
            f"bad={b:.1f} | raw_val={raw:.3f} noisy_in_accepted={1-raw:.3f} "
            f"| cal_val={cal:.3f} noisy_in_accepted={1-cal:.3f} "
            f"| f_max(raw)={max_mix_for_noise(raw):.2f} f_max(cal)={max_mix_for_noise(cal):.2f} (noise<=2%)"
        )

    # width of augmentation acceptance budget at 95% CI for acceptance rate
    print("\nACCEPTANCE_RATE_CI (Wilson, approximate) for pilot n=200")
    for k in (40, 60, 90, 120):
        n = 200
        z = 1.96
        ph = k / n
        den = 1 + z * z / n
        c = (ph + z * z / (2 * n)) / den
        hw = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / den
        print(f"accept={k}/{n}={pct(ph)}% CI=[{pct(c-hw)}%, {pct(c+hw)}%]")


if __name__ == "__main__":
    main()
