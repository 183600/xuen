#!/usr/bin/env python3
"""U20 toy mechanism check (NOT a benchmark, NOT robot evidence).

Inspiration words of the round: commonsense reasoning / balance control.

Context from the official interface (verified this round, S07R2 + S38):
  * `action.pivot` [7] is a SHARED action key the policy must emit in BOTH
    control spaces. The dataset feature names are
    (vx, vy, angle_z, pivot_3, pivot_4, pivot_5, height), i.e. a planar
    base/height channel. U18/U19 held it at zero ("zero interface *change*",
    but in fact "zero interface *use*").
  * This script checks two *design* claims only, with a declared generative
    model and hand-set constants:
      A. Reach/balance geometry: a fixed base loses a non-trivial fraction of
         targets that a small base placement recovers; comfort (manipulability)
         is recovered even more.
      B. Commonsense x balance complementarity: a quality-only selector, a
         reach-only (base) selector, a commonsense-invariant-only selector and
         the combined selector. We report success and failure-cause
         decomposition, plus a noisy-verifier (FPR) calibration sweep.
  The point is NOT a UniBot success rate. Constants are placeholders to be
  measured by E47/E48; this is a sanity bound for design.

Run: python3 exp/u20_common_balance_sim.py [--out <json>] [--n N]
"""
import argparse
import json
import math
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "u20_common_balance_sim_results.json")

# ---------------------------------------------------------------- constants
R_MIN, R_MAX = 0.20, 0.70          # comfortable arm reach band (m), placeholder
R_PEAK = 0.45                      # manipulability peak (m)
MU_COMFORT = 0.30                  # required manipulability for a "comfortable" reach
BASE_MOVE = 0.30                   # max base translation toward target in one settle (m)
TPR = 0.92                         # verifier true-positive rate (declared)
FPR_DEFAULT = 0.05                 # verifier false-positive rate (declared)


def manip(r):
    """Normalised manipulability on a radial reach, peaked at R_PEAK."""
    return np.maximum(0.0, 1.0 - ((np.asarray(r) - R_PEAK) / (0.25)) ** 2)


def reach_ok(d, moved):
    d = np.asarray(d)
    return (d - (BASE_MOVE if moved else 0.0)) <= R_MAX


def comfort_ok(d, moved):
    d = np.asarray(d)
    return manip(d - (BASE_MOVE if moved else 0.0)) >= MU_COMFORT


def part_a(rng, n=2_000_000):
    d = rng.uniform(0.30, 1.00, n)
    fixed_reach = reach_ok(d, False).mean()
    moved_reach = reach_ok(d, True).mean()
    fixed_comfort = comfort_ok(d, False).mean()
    moved_comfort = comfort_ok(d, True).mean()
    need_base = (~reach_ok(d, False)) & reach_ok(d, True)
    need_base_comfort = (~comfort_ok(d, False)) & comfort_ok(d, True)
    return {
        "n": int(n),
        "fixed_reach_rate": float(fixed_reach),
        "moved_reach_rate": float(moved_reach),
        "fixed_comfort_rate": float(fixed_comfort),
        "moved_comfort_rate": float(moved_comfort),
        "targets_base_rescues_from_unreachable": float(need_base.mean()),
        "targets_base_rescues_to_comfort": float(need_base_comfort.mean()),
        "mean_manip_fixed": float(manip(d).mean()),
        "mean_manip_moved": float(manip(np.maximum(R_MIN, d - BASE_MOVE)).mean()),
    }


def _sample_candidates(rng, n, k):
    z = rng.standard_normal((n, k))
    p = lambda a, b: 1.0 / (1.0 + np.exp(-(a + b * z)))
    inv = {
        "support": rng.random((n, k)) < p(0.40, 1.10),
        "stability": rng.random((n, k)) < p(0.20, 1.00),
        "affordance": rng.random((n, k)) < p(0.60, 1.20),
        "clearance": rng.random((n, k)) < p(1.00, 0.80),
    }
    quality = z + rng.standard_normal((n, k)) * 0.50
    d_target = rng.uniform(0.25, 0.95, (n, k))
    return z, inv, quality, d_target


def _predict(rng, truth, tpr=TPR, fpr=FPR_DEFAULT):
    """Noisy invariant verifier: TPR on true, FPR (false 'pass') on false."""
    u = rng.random(truth.shape)
    return np.where(truth, u < tpr, u < fpr)


def _all(inv, keys):
    out = np.ones_like(next(iter(inv.values())), dtype=bool)
    for k in keys:
        out &= inv[k]
    return out


def _select(quality, allowed):
    """Pick highest-quality candidate among allowed; fall back to best overall."""
    q = np.where(allowed, quality, -1e9)
    return np.argmax(q, axis=1)


def _success(inv, d, pick, moved):
    rows = np.arange(len(pick))
    ok = reach_ok(d[rows, pick], moved)
    for k in ("support", "stability", "affordance", "clearance"):
        ok &= inv[k][rows, pick]
    return ok


def part_b(rng, n=200_000, k=8, fpr=FPR_DEFAULT):
    z, inv, quality, d = _sample_candidates(rng, n, k)
    pred = {kk: _predict(rng, inv[kk], fpr=fpr) for kk in inv}
    keys = ("support", "stability", "affordance", "clearance")
    any_inv = np.zeros((n, k), dtype=bool)
    for kk in keys:
        any_inv |= inv[kk]
    pred_all = _all(pred, keys)
    true_all = _all(inv, keys)

    rows = np.arange(n)
    strategies = {}

    # S0: quality-only, fixed base
    pick = _select(quality, np.ones_like(quality, dtype=bool))
    strategies["S0_quality_fixed"] = _success(inv, d, pick, moved=False)

    # S1: reach/balance-only (base placement allowed), no commonsense filter
    pick = _select(quality, np.ones_like(quality, dtype=bool))
    strategies["S1_balance_only"] = _success(inv, d, pick, moved=True)

    # S2: commonsense-invariant-only, fixed base
    pick = _select(quality, pred_all)
    strategies["S2_commonsense_only"] = _success(inv, d, pick, moved=False)

    # S3: commonsense x balance (both)
    pick = _select(quality, pred_all)
    strategies["S3_full"] = _success(inv, d, pick, moved=True)

    res = {"n": int(n), "k": int(k), "tpr": TPR, "fpr": fpr}
    res["success"] = {name: float(ok.mean()) for name, ok in strategies.items()}

    # ---- failure decomposition of quality-only (fixed) ----
    pick0 = _select(quality, np.ones_like(quality, dtype=bool))
    reach_fail = ~reach_ok(d[rows, pick0], moved=False)
    cs_fail = ~_all({kk: inv[kk][rows, pick0] for kk in keys}, keys)
    both = reach_fail & cs_fail
    anyf = reach_fail | cs_fail
    res["quality_only_failure_decomp"] = {
        "reach_only_fail": float((reach_fail & ~cs_fail).mean()),
        "commonsense_only_fail": float((cs_fail & ~reach_fail).mean()),
        "both_fail": float(both.mean()),
        "any_fail": float(anyf.mean()),
        "fraction_of_failures_that_are_commonsense": float(
            (cs_fail & ~reach_fail).sum() / max(1, anyf.sum())),
        "fraction_of_failures_that_are_reach": float(
            (reach_fail & ~cs_fail).sum() / max(1, anyf.sum())),
    }

    # ---- verifier operating point ----
    # of the quality-only pick, how often is it truly feasible and what does
    # the verifier say?  false-block = truly feasible but predicted infeasible.
    truly = _all({kk: inv[kk][rows, pick0] for kk in keys}, keys)
    passed = pred_all[rows, pick0]
    res["verifier_on_quality_pick"] = {
        "true_feasible_rate": float(truly.mean()),
        "pred_pass_rate": float(passed.mean()),
        "false_block_rate": float((truly & ~passed).mean()),
        "false_accept_rate": float((~truly & passed).mean()),
        "episodes_with_no_pred_pass": float((~pred_all.any(axis=1)).mean()),
    }
    return res


def fpr_sweep(rng_factory, n=100_000, k=8):
    out = {}
    for fpr in (0.00, 0.05, 0.10, 0.20, 0.35):
        rng = rng_factory()
        r = part_b(rng, n=n, k=k, fpr=fpr)
        out[f"{fpr:.2f}"] = {
            "S3_full": r["success"]["S3_full"],
            "S2_commonsense_only": r["success"]["S2_commonsense_only"],
            "false_block_rate": r["verifier_on_quality_pick"]["false_block_rate"],
            "no_pred_pass": r["verifier_on_quality_pick"]["episodes_with_no_pred_pass"],
        }
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=200_000)
    ap.add_argument("--out", default=OUT)
    args = ap.parse_args()

    rng = np.random.default_rng(20261213)
    results = {
        "date": "2026-12-13",
        "purpose": "synthetic mechanism check; not benchmark evidence",
        "constants": {
            "R_MIN": R_MIN, "R_MAX": R_MAX, "R_PEAK": R_PEAK,
            "MU_COMFORT": MU_COMFORT, "BASE_MOVE": BASE_MOVE,
            "TPR": TPR, "FPR_DEFAULT": FPR_DEFAULT,
        },
        "A_reach_balance_geometry": part_a(np.random.default_rng(1)),
        "B_commonsense_x_balance": part_b(rng, n=args.n, k=8, fpr=FPR_DEFAULT),
        "C_fpr_sweep": fpr_sweep(lambda: np.random.default_rng(7), n=100_000),
    }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(json.dumps(results, indent=2, ensure_ascii=False))
    print(f"\n[write] {args.out}", file=__import__("sys").stderr)


if __name__ == "__main__":
    main()
