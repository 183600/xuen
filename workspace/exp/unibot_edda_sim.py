#!/usr/bin/env python3
"""Synthetic sanity check for the Evaluation-Driven Data Acquisition (EDDA) loop.

Part A: checkpoint selection under a budget of real-robot episodes.
  - uniform: uniform strata, independent episodes per model
  - stratified: strata sampled by hidden eval weights, independent episodes
  - paired_full: same scene seeds across models, equal budget per model
  - paired_seq: paired two-stage screening + finalist refinement
Part B: targeted data collection under covariate shift across 32 tasks x 5 axes.

All numbers are synthetic; they test the statistical protocol, NOT the G1 policy.
"""
import json
import math
import random
from pathlib import Path
from statistics import NormalDist

SEED = 42
NORM = NormalDist()


def make_world(seed=SEED):
    rng = random.Random(seed)
    axis_w = [0.30, 0.25, 0.15, 0.20, 0.10]
    n_tasks, n_axes, n_models = 32, 5, 6
    S = n_tasks * n_axes
    task_w_raw = [math.exp(rng.gauss(0, 0.35)) for _ in range(n_tasks)]
    tsum = sum(task_w_raw)
    w = [(task_w_raw[t] / tsum) * axis_w[a] for t in range(n_tasks) for a in range(n_axes)]
    wsum = sum(w)
    w = [x / wsum for x in w]
    # Synthetic policy landscape loosely aligned with a <30% leaderboard prior.
    base = [rng.gauss(-1.70, 0.45) for _ in range(S)]
    skill = [0.0, 0.12, 0.25, 0.38, 0.52, 0.44]
    spec = [
        [0, 0, 0, 0, 0],
        [0.10, -0.05, 0, 0.15, -0.10],
        [0.15, 0.05, 0, 0.20, -0.05],
        [0.20, 0.10, 0, 0.25, 0.00],
        [0.30, 0.20, 0.05, 0.35, 0.10],
        [0.25, 0.15, 0.15, 0.30, -0.35],
    ]
    logit = [[base[s] + skill[m] + spec[m][s % n_axes] for s in range(S)]
             for m in range(n_models)]
    p_true = [[1.0 / (1.0 + math.exp(-x)) for x in logit[m]] for m in range(n_models)]
    true_score = [sum(w[s] * p_true[m][s] for s in range(S)) for m in range(n_models)]
    thresh = [[NORM.inv_cdf(p_true[m][s]) for s in range(S)] for m in range(n_models)]
    return {
        "S": S, "M": n_models, "w": w, "p_true": p_true,
        "true_score": true_score,
        "best": max(range(n_models), key=lambda m: true_score[m]),
        "thresh": thresh, "rng": random.Random(seed + 1),
    }


def sample_stratum(w, rng):
    r = rng.random()
    c = 0.0
    for s, x in enumerate(w):
        c += x
        if r <= c:
            return s
    return len(w) - 1


def run_selection(method, B, world, trials=600, rho=0.65):
    rng = random.Random(SEED + 1000 + sum(ord(c) for c in method) * 17 + B)
    w, M, thresh = world["w"], world["M"], world["thresh"]
    a = math.sqrt(rho)
    b = math.sqrt(1.0 - rho)

    def paired_ys(s):
        zc = rng.gauss(0, 1)
        return [1 if (a * zc + b * rng.gauss(0, 1)) < thresh[m][s] else 0
                for m in range(M)]

    def indep_y(m, s):
        zc = rng.gauss(0, 1)
        return 1 if (a * zc + b * rng.gauss(0, 1)) < thresh[m][s] else 0

    counts = [0] * M
    regrets = []
    for _ in range(trials):
        if method == "uniform":
            n = B // M
            est = [sum(indep_y(m, rng.randrange(len(w))) for _ in range(n)) / n
                   for m in range(M)]
            pick = max(range(M), key=lambda m: est[m])
        elif method == "stratified":
            n = B // M
            s_list = [sample_stratum(w, rng) for _ in range(n)]
            est = [sum(indep_y(m, s) for s in s_list) / n for m in range(M)]
            pick = max(range(M), key=lambda m: est[m])
        elif method == "paired_full":
            n = B // M
            est = [0.0] * M
            for _ in range(n):
                ys = paired_ys(sample_stratum(w, rng))
                for m in range(M):
                    est[m] += ys[m]
            est = [x / n for x in est]
            pick = max(range(M), key=lambda m: est[m])
        elif method == "paired_seq":
            B1 = B // 2
            n1 = B1 // M
            est = [0.0] * M
            for _ in range(n1):
                ys = paired_ys(sample_stratum(w, rng))
                for m in range(M):
                    est[m] += ys[m]
            est = [x / n1 for x in est]
            final = sorted(range(M), key=lambda m: est[m], reverse=True)[:3]
            B2 = B - B1
            n2 = B2 // len(final)
            est2 = {m: 0.0 for m in final}
            for _ in range(n2):
                ys = paired_ys(sample_stratum(w, rng))
                for m in final:
                    est2[m] += ys[m]
            mix = {m: (est[m] * n1 + est2[m]) / (n1 + n2) for m in final}
            pick = max(final, key=lambda m: mix[m])
        else:
            raise ValueError(method)
        counts[pick] += 1
        regrets.append(world["true_score"][world["best"]] - world["true_score"][pick])

    return {
        "p_correct": round(counts[world["best"]] / trials, 4),
        "expected_regret": round(sum(regrets) / trials, 5),
        "selection_dist": {str(i): round(c / trials, 4) for i, c in enumerate(counts) if c},
    }


def make_collection_world(seed=SEED + 5):
    rng = random.Random(seed)
    axis_w = [0.30, 0.25, 0.15, 0.20, 0.10]
    task_w = [rng.uniform(0.7, 1.3) for _ in range(32)]
    tw = sum(task_w)
    w = [(task_w[t] / tw) * axis_w[a] for t in range(32) for a in range(5)]
    ws = sum(w)
    w = [x / ws for x in w]
    n0 = [0.0] * 160
    for t in range(32):
        for a in range(5):
            s = t * 5 + a
            n0[s] = 960 * rng.uniform(0.8, 1.2) if a == 0 else 10 * rng.uniform(0.5, 1.5)
    base_risk = [0.55, 0.75, 0.55, 0.85, 0.95]
    nscale = [40.0, 120.0, 40.0, 250.0, 400.0]
    gamma = 0.65
    return {"w": w, "n0": n0, "base_risk": base_risk,
            "nscale": nscale, "gamma": gamma, "rng": rng}


def risk_s(cw, s, n):
    a = s % 5
    return cw["base_risk"][a] / (1.0 + n / cw["nscale"][a]) ** cw["gamma"]


def run_collection(method, N, cw):
    rng = random.Random(SEED + 2000 + sum(ord(c) for c in method) * 17 + N)
    n = cw["n0"][:]
    w = cw["w"]
    if method == "uniform_clean":
        p = [0.96 if s % 5 == 0 else 0.01 for s in range(160)]
        for _ in range(N):
            n[rng.choices(range(160), weights=p)[0]] += 1
    elif method == "uniform_axes":
        for _ in range(N):
            n[rng.randrange(160)] += 1
    elif method == "active":
        for _ in range(N):
            best, bestv = 0, -1.0
            for s in range(160):
                v = w[s] * (risk_s(cw, s, n[s]) - risk_s(cw, s, n[s] + 1.0))
                if v > bestv:
                    bestv, best = v, s
            n[best] += 1
    else:
        raise ValueError(method)
    risk = sum(w[s] * risk_s(cw, s, n[s]) for s in range(160))
    return {"expected_success": round(1.0 - risk, 4), "risk": round(risk, 4)}


def main():
    world = make_world()
    col = make_collection_world()
    out = {
        "note": "Synthetic sanity check only; not a G1 policy result.",
        "selection_world": {
            "true_scores": [round(x, 4) for x in world["true_score"]],
            "best_model": world["best"],
            "rho_scene_correlation": 0.65,
        },
        "selection": {},
        "collection": {
            "initial": run_collection("uniform_clean", 0, col),
            "runs": {},
        },
    }
    for B in [240, 480, 960, 1920]:
        out["selection"][str(B)] = {}
        for m in ["uniform", "stratified", "paired_full", "paired_seq"]:
            out["selection"][str(B)][m] = run_selection(m, B, world, trials=600)
    for N in [200, 500, 1000, 2000]:
        out["collection"]["runs"][str(N)] = {
            m: run_collection(m, N, col)
            for m in ["uniform_clean", "uniform_axes", "active"]
        }
    path = Path(__file__).with_name("unibot_edda_results.json")
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2))
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
