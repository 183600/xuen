#!/usr/bin/env python3
"""U22 (技术融合 / 语义建图) toy checks.

NOT competition evidence. Two deliberately small, transparent models:

  A. evidence fusion + conflict-gated active re-observation for step verification
  B. identity-binding error and its effect on step credit

Outputs exp/u22sm_semmap_results.json.  Pure stdlib; fixed seeds.
"""
import json
import math
import random

SEED = 20261214


def logit(p):
    p = min(max(p, 1e-6), 1 - 1e-6)
    return math.log(p / (1 - p))


def sigmoid(x):
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


def clip(x, lo, hi):
    return min(max(x, lo), hi)


# ---------------------------------------------------------------- part A
# Three weak sources + one expensive scan source. A source emits a log-odds
# around +/- a_j with Gaussian jitter; sign is correct unless the source is
# mis-calibrated by probability p_flip.
SOURCES = [
    ("geometry", 0.9, 0.8),
    ("semantics", 1.1, 0.9),
    ("proprio", 0.6, 1.0),
]
SCAN = ("scan", 2.2, 0.4)


def sample_source(rng, y, a, jitter, p_flip):
    sign = (1 if y == 1 else -1)
    if rng.random() < p_flip:
        sign = -sign
    return sign * a + rng.gauss(0.0, jitter)


def run_fusion(rng, y, use_fusion, use_scan, conflict_tau, step_weight,
               scan_budget, mode="fusion"):
    obs = [sample_source(rng, y, a, j, 0.06) for _, a, j in SOURCES]
    if mode == "single_scan":
        # B1: one geometric source; scan only when it is individually unsure
        z = obs[0]
        unsure = abs(z) < 0.55
        scanned = False
        if use_scan and unsure and step_weight >= 0.3 and scan_budget > 0:
            z += 1.4 * sample_source(rng, y, SCAN[1], SCAN[2], 0.02)
            scanned = True
            scan_budget -= 1
        decision = 1 if z > 0 else 0
        return decision, scanned, abs(obs[0]), scan_budget
    if use_fusion:
        # reliability weights from the toy betas; conflict = spread of signed
        # log-odds (a cheap proxy for pairwise disagreement)
        w = [1.0, 1.0, 0.7]
        z = sum(wi * oi for wi, oi in zip(w, obs))
        kappa = max(obs) - min(obs)
        scanned = False
        if use_scan and kappa > conflict_tau and step_weight >= 0.3 and scan_budget > 0:
            obs_scan = sample_source(rng, y, SCAN[1], SCAN[2], 0.02)
            z += 1.4 * obs_scan
            scanned = True
            scan_budget -= 1
        # conflict without a scan -> unknown; treat as "held" (do not redo)
        unknown = (kappa > conflict_tau) and (not scanned)
        if unknown:
            decision = 1  # conservative: do not trigger re-entry
        else:
            decision = 1 if z > 0 else 0
        return decision, scanned, kappa, scan_budget
    # baseline: geometry only, no conflict handling, no scan
    decision = 1 if obs[0] > 0 else 0
    return decision, False, 0.0, scan_budget


def part_a(trials=40000, mu=0.5, conflict_tau=2.0, pi_r=0.7):
    rng = random.Random(SEED)
    out = {}
    systems = [
        ("B0_geometry_only", False, False, "baseline"),
        ("B1_geometry_scan", False, True, "single_scan"),
        ("M1_fusion_abstain", True, False, "fusion"),
        ("M2_fusion_scan", True, True, "fusion"),
    ]
    for name, use_fusion, use_scan, mode in systems:
        tp = fp = fn = tn = 0
        scans = 0
        for _ in range(trials):
            # y=1 -> step is held; y=0 -> human undid it (prob mu)
            y = 0 if rng.random() < mu else 1
            d, sc, _k, _ = run_fusion(rng, y, use_fusion, use_scan,
                                      conflict_tau, 0.4, 10**9, mode)
            scans += int(sc)
            if y == 1 and d == 1:
                tp += 1
            elif y == 1 and d == 0:
                fn += 1
            elif y == 0 and d == 1:
                fp += 1
            else:
                tn += 1
        n = trials
        # credit: held+held keeps w; held->redo succeeds w*pi_r;
        # undone+undone redo w*pi_r; undone+held keeps an invalid credit -> 0
        seen = tp + fn + fp + tn
        macro_credit = (tp + pi_r * (fn + tn)) / seen
        out[name] = {
            "accuracy": (tp + tn) / seen,
            "false_held_given_undone": fp / max(fp + tn, 1),
            "false_undone_given_held": fn / max(tp + fn, 1),
            "scan_rate": scans / seen,
            "expected_credit_fraction": macro_credit,
        }
    return out


# ---------------------------------------------------------------- part B
def part_b():
    """Identity binding: verifier reads the wrong instance with prob 1-p_id.

    If bound to the wrong object, its verdict is independent of the target and
    equals the distractor's state with prior pi_in (prob the distractor sits in
    the target region). A map with persistent IDs raises p_id; conflict gating
    converts low-identity evidence to `unknown` (kept, not redone).
    """
    pi_in = 0.10
    q = 0.95           # predicate read accuracy given correct binding
    pi_r = 0.70
    rows = []
    for p_id in [0.50, 0.70, 0.80, 0.90, 0.95, 0.98]:
        for mu in [0.2, 0.5, 0.8]:
            # y=held with prob 1-mu, undone with prob mu
            ph = 1 - mu
            # false held: target undone but verifier says held
            fh = mu * (p_id * (1 - q) + (1 - p_id) * pi_in)
            # false undone: target held but verifier says undone
            fd = ph * (p_id * (1 - q) + (1 - p_id) * (1 - pi_in))
            keep = ph * (1 - fd) + pi_r * (ph * fd + mu * (1 - fh))
            rows.append({
                "p_id": p_id, "mu": mu,
                "false_held": fh, "false_undone": fd,
                "expected_credit": keep,
            })
    return {"pi_in": pi_in, "q": q, "pi_r": pi_r, "rows": rows}


# ---------------------------------------------------------------- part C
def part_c():
    """Active mapping: scan iff expected info gain * step value > scan cost.

    Subgraph entropy H0 (bits) shrinks with each scan by factor rho; scan
    costs tau seconds out of an episode budget B. Report the fraction of the
    episode spent scanning for several H0 and whether it is worth it under a
    value-per-bit V.
    """
    B = 16.0
    tau = 0.30                 # seconds per scan
    rho = 0.45                 # residual entropy fraction after a scan
    points_per_s = 3200.0 / (32 * 16.3)   # ~6.13 score/s (task-average pace)
    v_bit = 5.0                # score units per bit of task-relevant entropy
    c_scan = tau * points_per_s
    h_star = c_scan / ((1 - rho) * v_bit)
    rows = []
    for H0 in [0.2, 0.5, 1.0, 2.0, 4.0]:
        gain = H0 * (1 - rho)
        worth = gain * v_bit > c_scan
        rows.append({
            "H0_bits": H0, "first_scan_gain_bits": gain,
            "gain_points": gain * v_bit, "scan_cost_points": c_scan,
            "worth_first_scan": worth,
            "scan_time_frac_if_once": tau / B,
        })
    return {"budget_s": B, "scan_cost_s": tau, "retained_entropy": rho,
            "points_per_s": points_per_s, "value_per_bit": v_bit,
            "scan_cost_points": c_scan, "break_even_entropy_bits": h_star,
            "rows": rows}


def main():
    res = {
        "meta": {
            "seed": SEED,
            "kind": "toy",
            "note": "NOT competition evidence; transparent toy models only",
        },
        "partA_fusion": {
            "mu": 0.5, "conflict_tau": 2.0, "pi_r": 0.7,
            "systems": part_a(),
        },
        "partA_mu_sweep": {
            str(mu): {k: v["expected_credit_fraction"]
                      for k, v in part_a(mu=mu).items()}
            for mu in [0.2, 0.5, 0.8]
        },
        "partB_identity": part_b(),
        "partC_active_mapping": part_c(),
    }
    with open("exp/u22sm_semmap_results.json", "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
