#!/usr/bin/env python3
"""Toy simulation for LEAN round (data-scale active sampling + cost-aware
cascade). Pure stdlib, deterministic. Results saved to lean_sim_results.json."""
import json, math, random, statistics

def gauss(rng, mu, sigma=1.0):
    return rng.gauss(mu, sigma)

def survival_norm(th):
    return 0.5 * math.erfc(th / math.sqrt(2.0))

# ---------- Experiment A: active vs random acquisition ----------
# nominal N(0,1), OOD N(4,1), prior 0.1; boundary estimate = midpoint of
# running class means. Metric: threshold error |th-2.0| and FPR at 95% TPR.
def run_acquisition(seeds=30):
    budgets = [5, 10, 20, 40, 80]
    res = {"budgets": budgets, "random": [], "active": []}
    for mode in ("random", "active"):
        for B in budgets:
            errs = []
            for s in range(seeds):
                rng = random.Random(1000 * s + B + (0 if mode == "random" else 7))
                nom_s = [gauss(rng, 0.0)]
                ood_s = [gauss(rng, 4.0)]
                n = 2
                while n < B:
                    if mode == "random":
                        label = 1 if rng.random() < 0.1 else 0
                        x = gauss(rng, 4.0 if label else 0.0)
                    else:
                        # max-uncertainty point from a 32-point mixed pool
                        pool = []
                        for _ in range(32):
                            lab = 1 if rng.random() < 0.1 else 0
                            pool.append((gauss(rng, 4.0 if lab else 0.0), lab))
                        m0 = sum(nom_s) / len(nom_s)
                        m1 = sum(ood_s) / len(ood_s)
                        mid = (m0 + m1) / 2.0
                        # posterior-ish uncertainty: closest to midpoint
                        x, label = min(pool, key=lambda p: abs(p[0] - mid))
                    (ood_s if label else nom_s).append(x)
                    n += 1
                th = (sum(nom_s) / len(nom_s) + sum(ood_s) / len(ood_s)) / 2.0
                errs.append(abs(th - 2.0))
            res[mode].append({
                "budget": B,
                "boundary_err_mean": round(statistics.mean(errs), 3),
                "boundary_err_median": round(statistics.median(errs), 3),
            })
    return res

# ---------- Experiment B: two-stage cascade cost vs error ----------
# nominal N(0,1), OOD N(1.6,1), prior 0.1 (Bayes boundary ~2.17).
# L0 (cost 1) predicts OOD iff x > 2.17 (calibrated cheap model), but
# escalates to L1 (cost 10, gold) when x in [lo, hi].
def run_cascade(seeds=30):
    rng = random.Random(42)
    test = [(gauss(rng, 0.0 if rng.random() < 0.9 else 1.6),
             0 if rng.random() < 0.9 else 1) for _ in range(20000)]
    # fix labels independently of x draws: re-draw properly
    rng = random.Random(42)
    test = []
    for _ in range(20000):
        lab = 1 if rng.random() < 0.1 else 0
        test.append((gauss(rng, 1.6 if lab else 0.0), lab))
    tau = 2.171
    taus = [(-1.0, 2.0), (-0.5, 2.5), (0.0, 2.8), (0.5, 3.2), (1.0, 3.8), (1.5, 99.0)]
    rows = []
    for lo, hi in taus:
        esc_n = 0
        wrong = 0
        for x, lab in test:
            if lo <= x <= hi:
                esc_n += 1
                pred = 1 if x > tau else 0       # L1 gold
            else:
                pred = 1 if x > 2.6 else 0       # L0 cheap threshold
            if pred != lab:
                wrong += 1
        rows.append({
            "tau_low": lo, "tau_high": hi,
            "escalation_rate": round(esc_n / len(test), 4),
            "expected_cost": round(1.0 + 9.0 * esc_n / len(test), 3),
            "error_rate": round(wrong / len(test), 4),
        })
    return {"rows": rows, "always_L1_cost": 10.0,
            "always_L0_error": round(sum(1 for x, l in test
                if (1 if x > 2.6 else 0) != l) / len(test), 4)}

if __name__ == "__main__":
    out = {"acquisition": run_acquisition(), "cascade": run_cascade()}
    path = "/home/runner/work/xuen/xuen/workspace/exp/lean_sim_results.json"
    with open(path, "w") as f:
        json.dump(out, f, indent=2)
    print(json.dumps(out, indent=2))
