#!/usr/bin/env python3
"""PARP-VLA (Rapid Prototyping + Patent Landscape) deterministic proxy simulation."""
import math
import random
import statistics

SEED = 20261230
F = 12
FEATURES = [
    "compact_act", "compliant_grip", "wrist_vision", "force_torque", "torso_dof",
    "shared_policy", "event_trigger", "sim_transfer", "safety_shield",
    "edge_compute", "modular_battery", "teleop_override",
]
TRUE_W = [0.85, 0.70, 0.45, 0.60, 0.35, 0.80, 0.30, 0.55, 0.40, 0.25, 0.15, -0.20]
PRIOR_W = [0.70, 0.45, 0.55, 0.30, 0.25, 0.55, 0.20, 0.65, 0.20, 0.20, 0.10, 0.05]

# fidelity ladder: (noise sd, cost in person-days, label)
FIDELITY = [
    (0.16, 0.5, "L0-analytic"),
    (0.10, 1.5, "L1-surrogate"),
    (0.05, 4.0, "L2-sim"),
    (0.025, 12.0, "L3-hardware"),
]
TARGET = 0.75
Z = 1.0


def sigmoid(x):
    return 1.0 / (1.0 + math.exp(-x))


def true_success(f):
    dot = sum(w * x for w, x in zip(TRUE_W, f))
    return sigmoid(1.8 * (dot - 2.0))


def prior_success(f):
    dot = sum(w * x for w, x in zip(PRIOR_W, f))
    return sigmoid(1.5 * (dot - 1.8))


def build_universe(rng):
    candidates = []
    for _ in range(48):
        p = 0.25 + 0.30 * rng.random()
        f = [1 if rng.random() < p else 0 for _ in range(F)]
        if sum(f) < 3:
            f[rng.randrange(F)] = 1
        candidates.append(f)
    # 18 patent claims, each a conjunction of 4-5 features
    patents = []
    for j in range(18):
        req = set(rng.sample(range(F), rng.choice([4, 5])))
        strength = rng.uniform(0.6, 1.0)
        patents.append((req, strength))
    # prior-art prototypes for novelty estimation
    prior_art = []
    for _ in range(10):
        prior_art.append([1 if rng.random() < 0.65 else 0 for _ in range(F)])
    return candidates, patents, prior_art


def fto_risk(f, patents):
    risk = 0.0
    for req, strength in patents:
        if req.issubset({i for i, v in enumerate(f) if v}):
            risk = max(risk, strength)
    return risk


def novelty(f, prior_art):
    best = 0.0
    for a in prior_art:
        inter = sum(1 for i in range(F) if f[i] and a[i])
        union = sum(1 for i in range(F) if f[i] or a[i])
        best = max(best, inter / union if union else 0.0)
    return 1.0 - best


def posterior(mu0, var0, obs):
    prec = 1.0 / var0
    num = mu0 * prec
    for y, var_n in obs:
        num += y / var_n
        prec += 1.0 / var_n
    return num / prec, 1.0 / prec


def decide(mu, sd, target=TARGET):
    if mu - Z * sd >= target:
        return "accept"
    if mu + Z * sd < target - 0.10:
        return "reject"
    return "undecided"


class Budget:
    def __init__(self, max_cost=72.0):
        self.time = 0.0
        self.max_cost = max_cost
        self.tests = 0
        self.spent = 0.0

    def can(self, cost):
        return self.spent + cost <= self.max_cost


def run_method(name, candidates, patents, prior_art, rng, max_cost=36.0):
    mu0 = [prior_success(f) for f in candidates]
    var0 = 0.18 ** 2
    sig = [max(-0.30, min(0.30, rng.gauss(0, 0.16))) for _ in candidates]
    mu = [m + s for m, s in zip(mu0, sig)]
    obs = [[] for _ in candidates]
    tested_level = [0 for _ in candidates]
    budget = Budget(max_cost)
    deployed_idx = None
    deploy_risk = 0.0
    deploy_nov = 0.0
    deployed_success = 0.0
    baselines = ("B1 Full-Fidelity Sequential", "B2 Prototype Ladder",
                 "B3 Patent Filter + Full Fidelity", "B4 Random Ladder")
    patent_aware = ("w/o Patent Landscape" not in name) and not (name.startswith("B1") or name.startswith("B2") or name.startswith("B4"))
    use_ladder = ("w/o Ladder" not in name) and name not in ("B1 Full-Fidelity Sequential", "B3 Patent Filter + Full Fidelity")
    active = ("w/o Active" not in name) and name not in baselines
    white_bonus = 0.0 if "w/o White" in name else 0.20

    def safe_ok(i):
        return (not patent_aware) or fto_risk(candidates[i], patents) <= 0.30

    if name == "B4 Random Ladder":
        order = list(range(len(candidates)))
        rng.shuffle(order)
    else:
        order = sorted(range(len(candidates)), key=lambda i: mu[i], reverse=True)

    def test(i, level):
        nonlocal deployed_idx, deploy_risk, deploy_nov, deployed_success
        sd_n, cost, _ = FIDELITY[level]
        if not budget.can(cost) or budget.spent + cost > max_cost:
            return False
        y = true_success(candidates[i]) + rng.gauss(0, sd_n)
        obs[i].append((y, sd_n ** 2))
        budget.spent += cost
        budget.time += cost
        budget.tests += 1
        tested_level[i] = level + 1
        mu[i], var = posterior(mu0[i] + sig[i], var0, obs[i])
        sd = math.sqrt(var)
        d = decide(mu[i], sd)
        if d == "accept" and safe_ok(i):
            deployed_idx = i
            deploy_risk = fto_risk(candidates[i], patents)
            deploy_nov = novelty(candidates[i], prior_art)
            deployed_success = true_success(candidates[i])
        return True

    if active:
        # sequential active selection over (candidate, fidelity)
        while budget.spent < max_cost and deployed_idx is None:
            best = None
            best_score = -1e9
            for i in range(len(candidates)):
                if obs[i] and decide(mu[i], math.sqrt(posterior(mu0[i] + sig[i], var0, obs[i])[1])) != "undecided":
                    continue
                if not safe_ok(i):
                    continue
                sd = math.sqrt(posterior(mu0[i] + sig[i], var0, obs[i])[1])
                lvl = 0
                if use_ladder:
                    lvl = min(tested_level[i], 3)
                else:
                    lvl = 2
                sd_n, cost, _ = FIDELITY[lvl]
                ei = max(0.0, mu[i] + 0.7 * sd - TARGET)
                score = (ei + 0.05) / (cost ** 0.55)
                score += white_bonus * novelty(candidates[i], prior_art)
                if patent_aware:
                    score -= 1.2 * fto_risk(candidates[i], patents)
                if obs[i]:
                    score -= 0.03 * len(obs[i])
                if score > best_score:
                    best_score = score
                    best = (i, lvl)
            if best is None:
                break
            i, lvl = best
            if not budget.can(FIDELITY[lvl][1]):
                # fall back to cheapest feasible test if any
                feasible = [l for l in range(4) if budget.can(FIDELITY[l][1])]
                if not feasible:
                    break
                lvl = feasible[0]
            if not test(i, lvl):
                break
    else:
        for i in order:
            if deployed_idx is not None or budget.spent >= max_cost:
                break
            if name == "B1 Full-Fidelity Sequential":
                test(i, 3)
            elif name == "B3 Patent Filter + Full Fidelity":
                if safe_ok(i):
                    test(i, 3)
            else:
                lvl = 0
                while lvl < 4 and deployed_idx is None and budget.spent < max_cost:
                    test(i, lvl)
                    if deployed_idx is not None:
                        break
                    sd = math.sqrt(posterior(mu0[i] + sig[i], var0, obs[i])[1])
                    if decide(mu[i], sd) != "undecided":
                        break
                    lvl += 1

    if deployed_idx is None:
        # forced best safe candidate (deployment failure / fallback)
        pool = [i for i in range(len(candidates)) if safe_ok(i)] or list(range(len(candidates)))
        idx = max(pool, key=lambda i: mu[i])
        deployed_idx = idx
        deploy_risk = fto_risk(candidates[idx], patents)
        deploy_nov = novelty(candidates[idx], prior_art)
        deployed_success = true_success(candidates[idx])
        fallback = 1
    else:
        fallback = 0

    # patent filing / defensive publication count for white-space prototypes
    filings = 0
    for i in range(len(candidates)):
        sd = math.sqrt(posterior(mu0[i] + sig[i], var0, obs[i])[1])
        if mu[i] - sd >= 0.80 and novelty(candidates[i], prior_art) >= 0.40 and fto_risk(candidates[i], patents) <= 0.10:
            filings += 1
    return dict(
        name=name,
        success=deployed_success,
        days=budget.time,
        tests=budget.tests,
        risk=deploy_risk,
        novelty=deploy_nov,
        filings=filings,
        fallback=fallback,
    )


def main():
    rng = random.Random(SEED)
    candidates, patents, prior_art = build_universe(rng)
    methods = [
        "B1 Full-Fidelity Sequential",
        "B2 Prototype Ladder",
        "B3 Patent Filter + Full Fidelity",
        "B4 Random Ladder",
        "PARP w/o Patent Landscape",
        "PARP w/o Ladder (L2 only)",
        "PARP w/o Active Selection",
        "PARP w/o White-space Bonus",
        "B5 PARP-VLA Full (proposed)",
    ]
    seeds = 16
    rows = []
    for m in methods:
        runs = []
        for s in range(seeds):
            r = random.Random(SEED + 101 * s)
            runs.append(run_method(m, candidates, patents, prior_art, r))
        agg = {
            "name": m,
            "success": statistics.mean(x["success"] for x in runs),
            "days": statistics.mean(x["days"] for x in runs),
            "tests": statistics.mean(x["tests"] for x in runs),
            "risk": statistics.mean(x["risk"] for x in runs),
            "novelty": statistics.mean(x["novelty"] for x in runs),
            "filings": statistics.mean(x["filings"] for x in runs),
            "fallback": sum(x["fallback"] for x in runs),
        }
        rows.append(agg)

    print("=" * 108)
    print("PARP-VLA: Patent-Aware Rapid Prototyping for VLA deployment")
    print(f"deterministic proxy simulation | seed={SEED} | {seeds} deployment seeds | 48 candidates, 18 patent claims, 12 features")
    print("=" * 108)
    print(f"{'Method':<36}{'Succ':>7}{'Days':>8}{'Tests':>7}{'FTOrisk':>9}{'Novelty':>9}{'Filings':>8}{'Fallback':>9}")
    print("-" * 108)
    for r in rows:
        print(f"{r['name']:<36}{r['success']:>7.3f}{r['days']:>8.2f}{r['tests']:>7.2f}"
              f"{r['risk']:>9.3f}{r['novelty']:>9.3f}{r['filings']:>8.2f}{r['fallback']:>9d}")

    full = next(r for r in rows if "Full (proposed)" in r["name"])
    b1 = next(r for r in rows if r["name"].startswith("B1"))
    b2 = next(r for r in rows if r["name"].startswith("B2"))
    print("\n[Key deltas vs B1 Full-Fidelity Sequential]")
    print(f"  Success:  {b1['success']:.3f} -> {full['success']:.3f}  ({full['success'] - b1['success']:+.3f})")
    print(f"  Days:     {b1['days']:.2f} -> {full['days']:.2f}  ({(full['days'] / max(b1['days'], 1e-9)):.2f}x)")
    print(f"  FTO risk: {b1['risk']:.3f} -> {full['risk']:.3f}  ({full['risk'] - b1['risk']:+.3f})")
    print(f"  Novelty:  {b1['novelty']:.3f} -> {full['novelty']:.3f}  ({full['novelty'] - b1['novelty']:+.3f})")

    print("\n[Key deltas vs B2 Prototype Ladder]")
    print(f"  Success:  {b2['success']:.3f} -> {full['success']:.3f}  ({full['success'] - b2['success']:+.3f})")
    print(f"  Days:     {b2['days']:.2f} -> {full['days']:.2f}  ({(full['days'] / max(b2['days'], 1e-9)):.2f}x)")
    print(f"  FTO risk: {b2['risk']:.3f} -> {full['risk']:.3f}  ({full['risk'] - b2['risk']:+.3f})")

    # bottom 5 candidate feature summary for the deployed prototype under Full
    best_rng = random.Random(SEED)
    best = run_method("B5 PARP-VLA Full (proposed)", candidates, patents, prior_art, best_rng)
    print("\n[Filing/white-space summary]")
    print(f"  White-space filings discovered per deployment: {full['filings']:.2f}")
    print(f"  Deployed success={best['success']:.3f}, FTO risk={best['risk']:.3f}, novelty={best['novelty']:.3f}, cost={best['days']:.2f} days")


if __name__ == "__main__":
    main()
