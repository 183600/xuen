#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Round-4 (v1.5) CARE-layer sanity stats (stdlib only).

Checks:
1) Official dataset feature inventory: what signals exist for compliance/FTC.
2) Contact-critical task subset headroom on the live leaderboard.
3) Single-task paired A/B power for n=10..60 pairs (not pooling 32 tasks).
4) Expected net-success gain of fault recovery vs false interventions.
5) Recovery time budget under the 180 s cap.
"""
import json
import math
import statistics as st
from pathlib import Path
from statistics import NormalDist

HERE = Path(__file__).resolve().parent
LB = HERE / "unibot_leaderboard_2026-12-30.json"
META = HERE / "unibot_dataset_meta_summary_2026-12-30.json"
ND = NormalDist()


def load_tasks(path):
    d = json.loads(path.read_text(encoding="utf-8"))
    tasks = d["tasks"]
    models = d["models"]
    rows = {}
    for ti, name in enumerate(tasks):
        vals = [m["task_metrics"][ti]["success_rate"] for m in models]
        durs = [m["task_metrics"][ti]["avg_duration_sec"] for m in models]
        rows[name] = {
            "mean": st.mean(vals),
            "sd": st.pstdev(vals),
            "best": max(vals),
            "range": max(vals) - min(vals),
            "dur": st.mean(durs),
        }
    return tasks, rows


def paired_mde(p, rho, n, alpha=0.05, power=0.80):
    z_a = ND.inv_cdf(1 - alpha / 2)
    z_b = ND.inv_cdf(power)
    se = math.sqrt(2 * p * (1 - p) * (1 - rho) / n)
    return (z_a + z_b) * se


def paired_power(p, rho, delta, n, alpha=0.05):
    se = math.sqrt(2 * p * (1 - p) * (1 - rho) / n)
    z = ND.inv_cdf(1 - alpha / 2)
    return 1 - ND.cdf((z * se - delta) / se) + ND.cdf((-z * se - delta) / se)


def main():
    out = []
    out.append("=== CARE-stats v1.5 (stdlib) ===")

    # 1) Dataset signals
    meta = json.loads(META.read_text(encoding="utf-8"))
    feats = set()
    for t in meta["tasks"].values():
        feats.update(t["stats"].keys())
    feats = sorted(feats)
    out.append("\n[1] Official dataset metadata features (union across 32 tasks)")
    for f in feats:
        out.append(f"    {f}")
    low = " ".join(feats).lower()
    for key in ("torque", "force", "wrench", "current", "compliance", "stiffness"):
        out.append(f"    feature-name contains '{key}': {key in low}")
    out.append(f"    total tasks in metadata: {len(meta['tasks'])}")

    # 2) Contact-critical subset
    tasks, rows = load_tasks(LB)
    groups = {
        "insertion_connector": ["Plug Charger", "Plug In Ethernet", "Disconnect Ethernet"],
        "articulation_open": ["Unlock", "Open Pill Bottle", "Zip Up"],
        "hanging_stacking": ["Hang the Cup", "Stack Cups", "Stack Bowls", "Paper Cup Stacking"],
        "deformable_liquid": ["Fold Towel", "Syringe Water Transfer"],
        "precision_extract": ["Pick Out Battery", "Remove Pinned Note"],
    }
    selected = [t for ts in groups.values() for t in ts]
    out.append("\n[2] Contact-critical subset (pre-specified by mechanics, not post-hoc)")
    out.append("group | n | mean_success | best_model_mean | mean_sd")
    for g, ts in groups.items():
        ms = [rows[t]["mean"] for t in ts]
        out.append(f"{g} | {len(ts)} | {st.mean(ms):.2f} | {st.mean([rows[t]['best'] for t in ts]):.2f} | {st.mean([rows[t]['sd'] for t in ts]):.2f}")
    sel_mean = st.mean(rows[t]["mean"] for t in selected)
    rest = [t for t in tasks if t not in selected]
    rest_mean = st.mean(rows[t]["mean"] for t in rest)
    out.append(f"selected n={len(selected)} mean={sel_mean:.2f}%; rest n={len(rest)} mean={rest_mean:.2f}%; gap={rest_mean-sel_mean:.2f}pp")
    out.append("lowest-mean contact-critical tasks:")
    for t in sorted(selected, key=lambda x: rows[x]["mean"]):
        r = rows[t]
        out.append(f"    {t} | mean={r['mean']:.2f} sd={r['sd']:.2f} best={r['best']:.2f} range={r['range']:.2f} dur={r['dur']:.1f}s")

    # 3) Paired A/B power on a single task
    out.append("\n[3] Single-task paired A/B MDE (two-sided alpha=.05, power=.80)")
    out.append("p=0.24 (contact subset mean); MDE in pp; rho = paired correlation")
    out.append("n_pairs | rho=0.0 | rho=0.4 | rho=0.7")
    for n in (10, 20, 40, 60, 100):
        out.append(f"{n:>7} | " + " | ".join(f"{100*paired_mde(0.24, r, n):.1f}" for r in (0.0, 0.4, 0.7)))
    out.append("power to detect +10pp / +15pp at p=.24, rho=.4:")
    for n in (10, 20, 40, 60, 100):
        out.append(f"    n={n:>3}: +10pp={paired_power(0.24,0.4,0.10,n):.2f}, +15pp={paired_power(0.24,0.4,0.15,n):.2f}")

    # 4) Net success gain
    out.append("\n[4] Expected net success gain (pp): (1-p)*q*r - p*f*l")
    p = 0.24
    out.append("p=0.24; q=failure-detection recall; r=recovery success after correct alarm;")
    out.append("f=false-intervention rate on successful episodes; l=success lost per false intervention (assume 0.5)")
    out.append("q*r | f=0.05 | f=0.10 | f=0.20")
    for qr in (0.10, 0.20, 0.30, 0.40, 0.50):
        cells = []
        for f in (0.05, 0.10, 0.20):
            gain = (1 - p) * qr - p * f * 0.5
            cells.append(f"{100*gain:+.1f}")
        out.append(f"{qr:.2f} | " + " | ".join(cells))
    out.append("break-even q*r at f=0/0.05/0.10/0.20:")
    for f in (0.0, 0.05, 0.10, 0.20):
        out.append(f"    f={f:.2f}: q*r >= {(p*f*0.5)/(1-p):.3f}")

    # 5) Time budget
    out.append("\n[5] Time budget under 180s (mean task duration from leaderboard as proxy)")
    out.append("task | mean_dur | naive_fit_180s | 2 retries fit? | 3 retries fit?")
    for t in sorted(selected, key=lambda x: rows[x]["dur"]):
        d = rows[t]["dur"]
        out.append(f"{t} | {d:.1f}s | {180/d:.2f}x | {'yes' if 3*d <= 180 else 'no'} | {'yes' if 4*d <= 180 else 'no'}")

    text = "\n".join(out)
    print(text)
    outp = Path("/tmp/opencode/care_stats.out")
    outp.parent.mkdir(parents=True, exist_ok=True)
    outp.write_text(text + "\n", encoding="utf-8")
    print(f"\n[saved] {outp}")


if __name__ == "__main__":
    main()
