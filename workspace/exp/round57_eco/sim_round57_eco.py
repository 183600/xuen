#!/usr/bin/env python3
"""Round 57 toy mechanism checks (stdlib only, fixed seeds).

These are mechanism checks for the proposed Energy-per-Success / RCCA logic,
NOT robot benchmarks. They validate the algebra and the qualitative decision
rule, not any real VLA on UniBot.
"""
import json
import math
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "res_round57_eco.json")


def eps_curve():
    """Prop 57 check: EPS = E/s; eco saves 30% energy but may drop success."""
    rows = []
    E0, s0 = 1.0, 0.95
    save = 0.30
    E1 = E0 * (1.0 - save)
    for drop in [0.0, 0.01, 0.02, 0.03, 0.04, 0.05, 0.08, 0.10]:
        s1 = s0 - drop
        eps0 = E0 / s0
        eps1 = E1 / s1
        rows.append({
            "success_drop_abs": drop,
            "rel_success_drop": drop / s0,
            "eps_base": eps0,
            "eps_eco": eps1,
            "eps_ratio": eps1 / eps0,
            "improves": eps1 < eps0,
        })
    # exact condition: drop/s0 < 1 - E1/E0 = save
    threshold_drop = s0 * save
    return {"base": {"E": E0, "s": s0}, "eco_energy_saving": save,
            "analytic_improve_iff_drop_lt": threshold_drop, "rows": rows}


def rcca_toy(seed=20261217, episodes=30000, horizon=40):
    """Toy RCCA: allocate full/eco compute under latent phase risk.

    Latent state r in {0: low-risk, 1: high-risk} follows a sticky chain.
    Observed risk score = r + Gaussian(0, sigma). RCCA uses eco when score < tau.
    Full: E=1.0, fail=0.002/step; eco: E=0.65, fail=0.004 low, 0.08 high.
    Episode terminates on first failure; score is 1 per completed episode.
    """
    rng = random.Random(seed)
    # precompute many episodes for each of several policies and noise levels
    p_stay = {"low": 0.90, "high": 0.85}
    p_start_high = 0.25
    p_fail = {
        "full": {"low": 0.002, "high": 0.002},
        "eco": {"low": 0.002, "high": 0.060},
    }
    energy = {"full": 1.0, "eco": 0.65}
    latency = {"full": 100.0, "eco": 70.0}

    def run_policy(mode, sigma=0.20, tau=0.5):
        successes = 0
        total_energy = 0.0
        total_calls = 0
        eco_calls = 0
        total_latency = 0.0
        for _ in range(episodes):
            high = rng.random() < p_start_high
            alive = True
            for t in range(horizon):
                if t > 0:
                    if high:
                        high = rng.random() < p_stay["high"]
                    else:
                        high = not (rng.random() < p_stay["low"])
                state = "high" if high else "low"
                if mode == "full":
                    m = "full"
                elif mode == "eco":
                    m = "eco"
                elif mode == "oracle":
                    m = "eco" if state == "low" else "full"
                else:  # rcca
                    score = (1.0 if high else 0.0) + rng.gauss(0.0, sigma)
                    m = "eco" if score < tau else "full"
                total_energy += energy[m]
                total_latency += latency[m]
                total_calls += 1
                if m == "eco":
                    eco_calls += 1
                if rng.random() < p_fail[m][state]:
                    alive = False
                    break
            if alive:
                successes += 1
        success_rate = successes / episodes
        mean_energy = total_energy / episodes
        eps = mean_energy / success_rate if success_rate > 0 else float("inf")
        return {
            "success_rate": success_rate,
            "mean_energy_per_attempt": mean_energy,
            "energy_per_success": eps,
            "mean_latency_ms": total_latency / total_calls,
            "eco_call_fraction": eco_calls / total_calls,
            "mean_calls": total_calls / episodes,
        }

    base = run_policy("full")
    fixed_eco = run_policy("eco")
    oracle = run_policy("oracle")
    # calibrate tau on a held-out grid to minimize EPS with success >= base - 0.01
    cal = []
    for tau in [0.10, 0.20, 0.30, 0.40, 0.50, 0.60, 0.70, 0.80, 0.90]:
        r = run_policy("rcca", sigma=0.20, tau=tau)
        cal.append({"tau": tau, **r})
    feasible = [c for c in cal if c["success_rate"] >= base["success_rate"] - 0.01]
    chosen = min(feasible, key=lambda c: c["energy_per_success"]) if feasible else None
    rcca = run_policy("rcca", sigma=0.20, tau=chosen["tau"]) if chosen else None
    # noise sensitivity
    noise_rows = []
    if chosen:
        for sigma in [0.0, 0.15, 0.35, 0.60, 1.0]:
            r = run_policy("rcca", sigma=sigma, tau=chosen["tau"])
            noise_rows.append({"sigma": sigma, **r})
    return {
        "policies": {"full": base, "fixed_eco": fixed_eco, "oracle": oracle,
                     "rcca_calibrated": rcca},
        "tau_grid": cal,
        "noise_sensitivity": noise_rows,
        "chosen_tau": chosen["tau"] if chosen else None,
    }


def main():
    out = {
        "note": "Toy mechanism checks only; not robot benchmarks and not UniBot results.",
        "eps_threshold": eps_curve(),
        "rcca_toy": rcca_toy(),
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps({
        "eps_analytic_threshold": out["eps_threshold"]["analytic_improve_iff_drop_lt"],
        "policies": {k: {
            "success_rate": round(v["success_rate"], 4),
            "mean_energy": round(v["mean_energy_per_attempt"], 4),
            "eps": round(v["energy_per_success"], 4),
            "eco_frac": round(v["eco_call_fraction"], 3),
            "mean_latency_ms": round(v["mean_latency_ms"], 1),
        } for k, v in out["rcca_toy"]["policies"].items() if v},
        "chosen_tau": out["rcca_toy"]["chosen_tau"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
