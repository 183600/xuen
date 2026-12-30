#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Round 4 quick statistics: force/contact observability & user-test power (stdlib only)."""
import json
import math
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent


def norm_cdf(z):
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def z_alpha_power(alpha=0.05, power=0.80, two_sided=True):
    # bisection inverse normal for 1-alpha/2 and power
    def inv(p):
        lo, hi = -8.0, 8.0
        for _ in range(100):
            mid = (lo + hi) / 2
            if norm_cdf(mid) < p:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2
    return inv(1 - alpha / (2 if two_sided else 1)), inv(power)


def mde_two_prop(p, n_per_arm, alpha=0.05, power=0.80):
    za, zb = z_alpha_power(alpha, power)
    return (za + zb) * math.sqrt(2 * p * (1 - p) / n_per_arm)


def n_two_prop(p, delta, alpha=0.05, power=0.80):
    za, zb = z_alpha_power(alpha, power)
    return 2 * (za + zb) ** 2 * p * (1 - p) / (delta ** 2)


def main():
    d = json.loads((HERE / "unibot_leaderboard_2026-12-30.json").read_text(encoding="utf-8"))
    tasks = d["tasks"]
    models = d["models"]
    P = [[mt["success_rate"] for mt in m["task_metrics"]] for m in models]

    # Hand-labelled candidate contact-rich tasks (transparent, not a ground-truth label).
    contact = {
        "Plug In Ethernet": "precision insertion + cable/contact",
        "Plug Charger": "precision insertion + alignment",
        "Unlock": "key/rotation + force modulation",
        "Zip Up": "zipper/deformable + pull force",
        "Syringe Water Transfer": "plunger/fluid + force control",
        "Open Pill Bottle": "twist/pull + contact",
        "Hang the Cup": "hook/insertion + carry",
        "Stack Bowls": "contact/collision + nesting",
        "Fold Towel": "deformable + force",
    }
    print("CONTACT_RICH_CANDIDATES")
    for t, why in contact.items():
        i = tasks.index(t)
        col = [P[j][i] for j in range(len(models))]
        print(f"{t:24s} mean={statistics.mean(col):5.1f} max={max(col):5.1f} min={min(col):5.1f} spread={max(col)-min(col):5.1f} | {why}")

    idx = [tasks.index(t) for t in contact]
    contact_vals = [P[j][i] for j in range(len(models)) for i in idx]
    rest_idx = [i for i in range(len(tasks)) if i not in idx]
    rest_vals = [P[j][i] for j in range(len(models)) for i in rest_idx]
    print("\nCONTACT_VS_REST_TASK_LEVEL (model x task unit descriptive)")
    print("contact mean", round(statistics.mean(contact_vals), 2),
          "rest mean", round(statistics.mean(rest_vals), 2),
          "diff", round(statistics.mean(contact_vals) - statistics.mean(rest_vals), 2))

    # Official dataset metadata summary: check which observation keys exist.
    meta_path = HERE / "unibot_dataset_meta_summary_2026-12-30.json"
    if meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        key_sets = {}
        for tname, tinfo in meta.get("tasks", {}).items():
            for k in tinfo.get("stats", {}):
                key_sets[k] = key_sets.get(k, 0) + 1
        print("\nDATASET_STATS_KEYS (number of 32 tasks where key appears)")
        for k in sorted(key_sets):
            print(f"{key_sets[k]:2d}/32 {k}")
        print("direct force/tactile/torque keys:",
              [k for k in sorted(key_sets) if any(w in k.lower() for w in ("force", "tact", "torque", "current", "wrench", "pressure"))])

    print("\nUSER_TEST_CLUSTERED_MDE_BINARY (p=0.50, ICC rho, K trials/user, unpaired approx)")
    print("N K rho n_eff/arm MDE_pp")
    for N, K, rho in [(8, 5, 0.2), (8, 10, 0.2), (12, 10, 0.2), (12, 20, 0.3), (16, 10, 0.2), (24, 10, 0.2), (24, 20, 0.3), (30, 10, 0.2)]:
        deff = 1 + (K - 1) * rho
        n_eff = N * K / deff
        mde = mde_two_prop(0.5, n_eff)
        print(f"{N:2d} {K:2d} {rho:.1f} {n_eff:6.1f} {mde*100:5.1f}")

    print("\nUSER_TEST_PAIRED_CONTINUOUS_MDE (7-point TLX-like, SD_diff=1.0, alpha=.05, power=.80)")
    za, zb = z_alpha_power(0.05, 0.80)
    for N in [8, 12, 16, 24, 30]:
        mde = (za + zb) * 1.0 / math.sqrt(N)
        print(f"N={N:2d} MDE={mde:4.2f} scale points")

    print("\nPAIRED_REAL_TRIAL_MDE (single task, discordant rate q=0.20, two-sided alpha=.05, power=.80)")
    for n in [20, 40, 60, 100, 160]:
        # conservative normal approx: MDE = (za+zb)*sqrt(q/n), q = p10+p01 at null/alt around effect
        mde = (za + zb) * math.sqrt(0.20 / n)
        print(f"n_pairs={n:3d} MDE={mde*100:4.1f}pp")

    print("\nCHUNK_REACTION_DISTANCE (EE speed v, chunk T_a at 30Hz, obs only every T_a steps)")
    for v in [0.05, 0.10, 0.20]:
        for ta in [1, 2, 4, 8, 16]:
            t = ta / 30.0
            print(f"v={v:.2f}m/s Ta={ta:2d} dt={t*1000:5.0f}ms overshoot={v*t*1000:5.1f}mm")


if __name__ == "__main__":
    main()
