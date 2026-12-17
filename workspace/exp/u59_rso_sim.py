"""Synthetic mechanism check for U59 I578 (RobustSkeletonOptimizer).
NOT benchmark evidence: toy chain-step graphs with synthetic anchor gains.

Compares three structural anchor policies under a fixed anchor budget:
  uniform  : anchors placed at evenly spaced stages (no structure knowledge)
  nominal  : choose anchors maximizing expected weighted score under w_hat
  robust   : max-min over a weight-scenario set around w_hat
Evaluated under true weights (truth) and under worst-case weight perturbations
(weight misspecification proxy).
"""
import json, random, statistics

random.seed(20261217)
K = 5
N_TASKS = 300
N_ANCHORS = 2
DELTA_W = 0.35
DELTA_EVAL = 0.70
N_EVAL = 25

def norm(w):
    s = sum(w)
    return [x / s for x in w]

def score(w, succ):
    reach, val = 1.0, 0.0
    for k in range(K):
        val += w[k] * reach * succ[k]
        reach *= succ[k]
    return val

def scenarios(w_hat, delta):
    out = [w_hat[:], [1.0 / K] * K]
    for i in range(K):
        for e in ([1.0 if j == i else 0.0 for j in range(K)],
                  [1.0 / K] * K):
            out.append(norm([(1 - delta) * w_hat[j] + delta * e[j] for j in range(K)]))
    return out

def make_task():
    p = [random.uniform(0.15, 0.65) for _ in range(K)]
    # anchor on stage k multiplies failure by (1-g_k); heterogeneous gains
    g = [random.uniform(0.25, 0.75) for _ in range(K)]
    truth = norm([random.gammavariate(2.0, 1.0) for _ in range(K)])
    w_hat = norm([max(0.05, truth[j] + random.gauss(0, 0.20)) for j in range(K)])
    return p, g, truth, w_hat

def succ_of(sel, p, g):
    return [1.0 - p[k] * (1.0 - g[k] * (1 if k in sel else 0)) for k in range(K)]

import itertools
subsets = list(itertools.combinations(range(K), N_ANCHORS))

def best_for(p, g, w):
    return max(subsets, key=lambda sel: score(w, succ_of(sel, p, g)))

def best_robust(p, g, S):
    return max(subsets, key=lambda sel: min(score(w, succ_of(sel, p, g)) for w in S))

def even_sel():
    # evenly spaced anchor placement (deterministic)
    if N_ANCHORS == 1:
        return (K // 2,)
    step = K / N_ANCHORS
    return tuple(int(round((i + 0.5) * step)) % K for i in range(N_ANCHORS))

acc = {m: {"truth": [], "worst": [], "mean_eval": []} for m in ("uniform", "nominal", "robust")}
even = even_sel()
for _ in range(N_TASKS):
    p, g, truth, w_hat = make_task()
    S = scenarios(w_hat, DELTA_W)
    sels = {"uniform": even, "nominal": best_for(p, g, w_hat), "robust": best_robust(p, g, S)}
    # eval weights: truth + random perturbations
    evalw = [truth]
    for _ in range(N_EVAL):
        target = random.randrange(K + 1)
        e = [1.0 / K] * K if target == K else [1.0 if j == target else 0.0 for j in range(K)]
        a = random.uniform(0.0, DELTA_EVAL)
        evalw.append(norm([(1 - a) * truth[j] + a * e[j] for j in range(K)]))
    for name, sel in sels.items():
        succ = succ_of(sel, p, g)
        vals = [score(w, succ) for w in evalw]
        acc[name]["truth"].append(vals[0])
        acc[name]["worst"].append(min(vals))
        acc[name]["mean_eval"].append(statistics.mean(vals))

out = {"meta": {"purpose": "synthetic mechanism check, NOT benchmark evidence",
                "K": K, "anchors_per_task": N_ANCHORS, "n_tasks": N_TASKS,
                "train_delta_L1": DELTA_W, "eval_delta_L1": DELTA_EVAL,
                "n_eval_weights_per_task": N_EVAL + 1,
                "even_placement": even,
                "model": "chain of K stages, failure propagates (reach_k), anchor on k cuts failure by g_k",
                "metric_note": "weighted step-success fraction (0-1 scale)"},
       "summary": {}}
for name in ("uniform", "nominal", "robust"):
    out["summary"][name] = {
        "mean_under_true_weights": round(statistics.mean(acc[name]["truth"]), 4),
        "mean_over_eval_perturbations": round(statistics.mean(acc[name]["mean_eval"]), 4),
        "mean_of_per_task_worst_case": round(statistics.mean(acc[name]["worst"]), 4),
    }
out["deltas_vs_nominal"] = {
    "robust": {
        "true_weights": round(statistics.mean(acc["robust"]["truth"]) - statistics.mean(acc["nominal"]["truth"]), 4),
        "worst_case": round(statistics.mean(acc["robust"]["worst"]) - statistics.mean(acc["nominal"]["worst"]), 4),
    },
    "uniform": {
        "true_weights": round(statistics.mean(acc["uniform"]["truth"]) - statistics.mean(acc["nominal"]["truth"]), 4),
        "worst_case": round(statistics.mean(acc["uniform"]["worst"]) - statistics.mean(acc["nominal"]["worst"]), 4),
    },
}
print(json.dumps(out, ensure_ascii=False, indent=2))
