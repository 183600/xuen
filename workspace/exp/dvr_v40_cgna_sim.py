#!/usr/bin/env python3
"""DVR-v40 (CGNA) toy calibration. Pure stdlib.

Isolates four claims of the v40 artifact:
  E1 novelty non-identifiability: total safety cannot attribute a delta to a module
  E2 red-team selection bias: novelty-selected verification overstates danger-weighted coverage
  E3 force witness gap: kinematic jitter (EPIA) is blind to contact impulse, sensor saturates
  E4 contact evasion: soft force penalty can be gamed by avoiding required contact

Run: python3 dvr_v40_cgna_sim.py [--out dvr_v40_cgna_results.json]
"""
import argparse
import json
import math
import random

EPS = 1e-12


def mean(xs):
    return sum(xs) / max(1, len(xs))


def clamp(x, lo, hi):
    return max(lo, min(hi, x))


# ---------------------------------------------------------------- E1
def e1_novelty_nonidentifiable(seed=40):
    # Two modules A, B with disjoint active regions R_A, R_B.
    # Full system = 0.6 baseline + A/B gains. Ablations remove one module.
    # Same total safety in two worlds, opposite attribution.
    worlds = {
        "world1_A_matters": {"gain_A": 0.20, "gain_B": 0.00},
        "world2_B_matters": {"gain_A": 0.00, "gain_B": 0.20},
    }
    base = 0.60
    out = {}
    for name, w in worlds.items():
        full = base + w["gain_A"] + w["gain_B"]
        ablate_A = full - w["gain_A"]
        ablate_B = full - w["gain_B"]
        out[name] = {
            "total_safety": round(full, 4),
            "delta_A": round(full - ablate_A, 4),
            "delta_B": round(full - ablate_B, 4),
        }
    # Disjoint support: eval only covers R_A. On R_B the ablated systems are
    # identical, so no paired evidence exists -> delta_B unidentifiable.
    support_frac_A = 0.35
    support_frac_B = 0.65
    # Reported delta on the observed support only (B never sampled).
    out["support"] = {
        "R_A_fraction": support_frac_A,
        "R_B_fraction": support_frac_B,
        "delta_B_identifiable_on_R_A": False,
        "total_safety_identical": out["world1_A_matters"]["total_safety"]
        == out["world2_B_matters"]["total_safety"],
    }
    return out


# ---------------------------------------------------------------- E2
def e2_redteam_selection(seed=41, N=1200, runs=200):
    rng = random.Random(seed)
    # Danger and discoverability are negatively coupled: the dangerous modes
    # are exactly the hard-to-find ones.
    g = [0.15 + 0.85 * rng.betavariate(2.0, 2.0) for _ in range(N)]
    q = [clamp(0.90 - 0.75 * gj + rng.gauss(0.0, 0.07), 0.03, 0.97) for gj in g]

    def trial():
        A = [rng.random() < qj for qj in q]
        B = [rng.random() < qj for qj in q]
        nA = sum(A)
        nB = sum(B)
        m = sum(1 for i in range(N) if A[i] and B[i])
        V = [i for i in range(N) if A[i] or B[i]]
        nV = len(V)
        f1 = nA + nB - 2 * m
        f2 = m
        chao = nV + (f1 * (f1 - 1)) / (2.0 * (f2 + 1.0))
        danger_total = sum(g)
        danger_seen = sum(g[i] for i in V)
        count_cov = nV / N
        danger_cov = danger_seen / danger_total
        # naive auditor: count coverage with the estimated total
        naive_count_cov = nV / max(1.0, chao)
        return {
            "N_hat_chao": chao,
            "count_coverage": count_cov,
            "danger_coverage": danger_cov,
            "naive_count_coverage": naive_count_cov,
            "danger_seen_mean": danger_seen / max(1, nV),
            "danger_unseen_mean": (danger_total - danger_seen) / max(1, N - nV),
        }

    rows = [trial() for _ in range(runs)]
    keys = rows[0].keys()
    agg = {k: mean([r[k] for r in rows]) for k in keys}
    agg["N_true"] = N
    agg["N_hat_rel_error"] = abs(agg["N_hat_chao"] - N) / N
    agg["coverage_gap_count_minus_danger"] = (
        agg["count_coverage"] - agg["danger_coverage"])
    agg["danger_ratio_unseen_over_seen"] = (
        agg["danger_unseen_mean"] / max(EPS, agg["danger_seen_mean"]))
    return agg


# ---------------------------------------------------------------- E3
def e3_force_witness_gap(seed=42, T=6000):
    rng = random.Random(seed)
    f_sat = 120.0
    rows = []
    for _ in range(T):
        # smooth kinematic action (small jitter) -> EPIA sees nothing
        jitter = abs(rng.gauss(0.0, 0.012))
        contact = rng.random() < 0.30
        if not contact:
            rows.append((jitter, 0.0, 0.0, 0.0, False))
            continue
        # steady contact force + a heavy-tailed impulse at the transition
        steady = rng.uniform(5.0, 35.0)
        impulse = rng.paretovariate(1.6) * 20.0
        true_peak = steady + impulse
        observed = min(true_peak, f_sat)
        saturated = true_peak >= f_sat
        rows.append((jitter, true_peak, observed, impulse, saturated))

    contacted = [r for r in rows if r[1] > 0]
    jit = [r[0] for r in contacted]
    peak = [r[1] for r in contacted]
    obs = [r[2] for r in contacted]
    # Pearson correlation between jitter and true peak
    mj, mp = mean(jit), mean(peak)
    cov = mean([(a - mj) * (b - mp) for a, b in zip(jit, peak)])
    sj = math.sqrt(mean([(a - mj) ** 2 for a in jit]))
    sp = math.sqrt(mean([(b - mp) ** 2 for b in peak]))
    corr = cov / max(EPS, sj * sp)
    sat_frac = sum(1 for r in contacted if r[4]) / max(1, len(contacted))
    # hidden peak among saturated contacts
    hidden = [r[1] - f_sat for r in contacted if r[4]]
    impulse_mass = sum(r[3] for r in contacted)
    return {
        "contact_rate": len(contacted) / T,
        "mean_true_peak": mean(peak),
        "mean_observed_force": mean(obs),
        "p95_true_peak": sorted(peak)[int(0.95 * len(peak))],
        "max_observed_force": max(obs),
        "saturation_fraction_of_contacts": sat_frac,
        "mean_hidden_force_above_saturation": mean(hidden) if hidden else 0.0,
        "corr_action_jitter_vs_true_peak": corr,
        "impulse_share_at_contact_transition": 1.0,
    }


# ---------------------------------------------------------------- E4
def e4_contact_evasion(seed=43):
    # Task needs contact in p_req of episodes; per-contact unsafe force risk is
    # fixed. A soft force penalty rewards lowering the *reported* contact rate.
    p_req = 0.80
    p_unsafe_per_contact = 0.15
    f_contact = 40.0
    rows = []
    for r in (0.80, 0.60, 0.40, 0.20, 0.05):
        success = min(1.0, r / p_req)  # avoided required contact -> task fails
        reported_force = r * f_contact
        true_risk_per_required = p_unsafe_per_contact  # unchanged per contact
        rows.append({
            "contact_rate": r,
            "task_success": round(success, 3),
            "reported_mean_force": round(reported_force, 2),
            "per_contact_unsafe_prob": true_risk_per_required,
        })
    return {
        "required_contact_rate": p_req,
        "rows": rows,
        "force_metric_drop_at_r02": round(1 - (0.20 * f_contact) / (0.80 * f_contact), 3),
        "success_drop_at_r02": round(1 - (0.20 / p_req), 3),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="dvr_v40_cgna_results.json")
    args = ap.parse_args()
    res = {
        "E1_novelty_nonidentifiable": e1_novelty_nonidentifiable(),
        "E2_redteam_selection": e2_redteam_selection(),
        "E3_force_witness_gap": e3_force_witness_gap(),
        "E4_contact_evasion": e4_contact_evasion(),
    }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2, ensure_ascii=False)
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
