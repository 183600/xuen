"""CUPOLA synthetic mechanism check (words: user testing / continual learning).

Declared generative model, NOT a human-subject or hardware experiment.
It verifies three mathematical/statistical points of the round-20 artifact:

1) UTGate calibration (definition 524): one-sided Clopper-Pearson lower bound
   with n=40, delta=0.85, alpha=0.05; pass probability as a function of true
   user success probability; effect of repeated peeking (n=20 then n=40);
   underpowered worst stratum (n=4) example.
2) Continual learning forgetting mechanism (definitions 525-526): sequential
   conflicting linear tasks; compare naive fine-tuning, EWC, replay, and
   CUPOLA (EWC + replay + worst-task forgetting gate).
3) Feedback poisoning on continuous self-report scores: sample mean,
   median and 25% trimmed mean under contaminated reports.

All constants are declared in the script; outputs are synthetic rates only.
"""
import json
import math
import os

import numpy as np
from scipy.stats import beta as beta_dist

OUT = os.path.join(os.path.dirname(__file__), "cupola_results.json")
rng = np.random.default_rng(20261225)


# ---------- 1. UTGate statistical calibration ----------
def cp_lower(k, n, alpha=0.05):
    if k <= 0:
        return 0.0
    if k >= n:
        return alpha ** (1.0 / n)
    return float(beta_dist.ppf(alpha, k, n - k + 1))


def cp_upper(k, n, alpha=0.05):
    if k >= n:
        return 1.0
    if k <= 0:
        return 1.0 - alpha ** (1.0 / n)
    return float(beta_dist.ppf(1.0 - alpha, k + 1, n - k))


DELTA, N, ALPHA = 0.85, 40, 0.05
K_STAR = next(k for k in range(N + 1) if cp_lower(k, N, ALPHA) >= DELTA)
P_GRID = [0.70, 0.75, 0.80, 0.85, 0.90, 0.92, 0.95]
NSIM = 200000

draws_cache = {p: rng.binomial(N, p, NSIM) for p in P_GRID}
fixed_pass = {f"{p:.2f}": round(float(np.mean(draws_cache[p] >= K_STAR)), 5)
              for p in P_GRID}

# repeated peeking: first look at n=20, continue to n=40 if not accepted
N1 = 20
K_STAR1 = next(k for k in range(N1 + 1) if cp_lower(k, N1, ALPHA) >= DELTA)
d1 = {p: rng.binomial(N1, p, NSIM) for p in P_GRID}
d2 = {p: rng.binomial(N1, p, NSIM) for p in P_GRID}
peek_pass = {f"{p:.2f}": round(float(np.mean(
    (d1[p] >= K_STAR1) | (d1[p] + d2[p] >= K_STAR))), 5) for p in P_GRID}

# coverage of one-sided lower bound and two-sided 95% interval at p=0.80
draws_080 = draws_cache[0.80]
uniq, cnts = np.unique(draws_080, return_counts=True)
lower_cover = sum(c for k, c in zip(uniq, cnts)
                  if cp_lower(int(k), N, ALPHA) <= 0.80)
twoside_cover = sum(c for k, c in zip(uniq, cnts)
                    if cp_lower(int(k), N, 0.025) <= 0.80 <= cp_upper(int(k), N, 0.025))
n_total = int(len(draws_080))

# power at true p=0.92 for increasing n
power_by_n = {}
for n in [40, 60, 80, 100, 120]:
    ks = next(k for k in range(n + 1) if cp_lower(k, n, ALPHA) >= DELTA)
    power_by_n[str(n)] = {
        "required_successes": int(ks),
        "power_at_p0.92": round(float(np.mean(rng.binomial(n, 0.92, 100000) >= ks)), 4),
    }

# underpowered stratum example: n1=36 p=.92, n2=4 p=.60, overall n=40
y1 = rng.binomial(36, 0.92, 30000)
y2 = rng.binomial(4, 0.60, 30000)
overall_pass = float(np.mean(y1 + y2 >= K_STAR))
stratum_max_lcb = cp_lower(4, 4, ALPHA)
# required n_s_min to reach 0.77 at all-success under alpha=0.05
n_s_min = next(n for n in range(1, 40) if cp_lower(n, n, ALPHA) >= DELTA - 0.08)

utgate = {
    "delta": DELTA, "n": N, "alpha": ALPHA, "k_star": int(K_STAR),
    "fixed_pass_prob": fixed_pass,
    "peek_pass_prob_n20_then_n40": peek_pass,
    "one_sided_lower_coverage_p0.80": round(lower_cover / n_total, 4),
    "two_sided_95_interval_coverage_p0.80": round(twoside_cover / n_total, 4),
    "power_by_n_at_p0.92": power_by_n,
    "strata_example": {
        "n1": 36, "p1": 0.92, "n2": 4, "p2": 0.60,
        "overall_only_pass_prob": round(overall_pass, 4),
        "worst_stratum_n4_max_lcb_all_success": round(stratum_max_lcb, 4),
        "worst_stratum_n4_can_pass_floor_0.77": bool(stratum_max_lcb >= DELTA - 0.08),
        "min_stratum_n_for_floor_0.77": int(n_s_min),
    },
}


# ---------- 2. Continual learning synthetic mechanism ----------
def make_tasks(K=6, d=12, n_train=180, n_test=400, seed=7):
    r = np.random.default_rng(seed)
    shared = r.normal(0, 1.0, size=d)
    tasks = []
    for _ in range(K):
        theta = 0.75 * shared + r.normal(0, 0.55, size=d)
        A = r.normal(0, 1.0 / math.sqrt(d), size=(n_train + n_test, d))
        b = A @ theta + r.normal(0, 0.03, size=n_train + n_test)
        tasks.append({"Xtr": A[:n_train], "ytr": b[:n_train],
                      "Xte": A[n_train:], "yte": b[n_train:]})
    return tasks


TASKS = make_tasks()


def task_loss(theta, task):
    return float(np.mean((task["Xte"] @ theta - task["yte"]) ** 2))


def train_sequence(mode, tasks, epochs=800, lr=0.01, ewc_lambda=0.3,
                   replay_per_task=48, forget_tol=0.15, seed=0):
    r = np.random.default_rng(100 + seed)
    d = tasks[0]["Xtr"].shape[1]
    theta = np.zeros(d)
    anchor_fisher = np.zeros(d)
    anchor_theta = theta.copy()
    own_best = []
    rollbacks = 0
    for k, task in enumerate(tasks):
        theta_before = theta.copy()
        Xs, ys = [task["Xtr"]], [task["ytr"]]
        if mode in ("replay", "cupola"):
            for j in range(k):
                Xj, yj = tasks[j]["Xtr"], tasks[j]["ytr"]
                idx = r.choice(len(Xj), size=min(replay_per_task, len(Xj)), replace=False)
                Xs.append(Xj[idx]); ys.append(yj[idx])
        X = np.vstack(Xs); y = np.concatenate(ys)
        cand = theta_before.copy()
        n = len(X)
        for _ in range(epochs):
            g = (2.0 / n) * (X.T @ (X @ cand - y))
            if mode in ("ewc", "cupola") and k > 0:
                g = g + ewc_lambda * (anchor_fisher * (cand - anchor_theta))
            cand -= lr * np.clip(g, -5.0, 5.0)
        if mode == "cupola" and k > 0:
            before = [task_loss(theta_before, tasks[j]) for j in range(k)]
            after = [task_loss(cand, tasks[j]) for j in range(k)]
            if max(a - b for a, b in zip(after, before)) > forget_tol:
                rollbacks += 1
                cand = theta_before.copy()
        theta = cand
        resid = task["Xtr"] @ theta - task["ytr"]
        g = (2.0 / len(task["Xtr"])) * task["Xtr"] * resid[:, None]
        F = np.mean(g ** 2, axis=0) + 1e-8
        F = F / (np.mean(F) + 1e-12)
        anchor_fisher = 0.9 * anchor_fisher + F
        anchor_theta = theta.copy()
        own_best.append(task_loss(theta, task))
    final = [task_loss(theta, t) for t in tasks]
    forget = [max(final[k] - own_best[k], 0.0) for k in range(len(tasks))]
    return {
        "final_mean_loss": round(float(np.mean(final)), 4),
        "final_per_task": [round(float(x), 4) for x in final],
        "own_best_mean": round(float(np.mean(own_best)), 4),
        "mean_forgetting": round(float(np.mean(forget)), 4),
        "worst_task_forgetting": round(float(np.max(forget)), 4),
        "rollbacks": int(rollbacks),
    }


continual = {
    "naive": train_sequence("naive", TASKS),
    "ewc_lambda0.3": train_sequence("ewc", TASKS),
    "replay48": train_sequence("replay", TASKS),
    "cupola_ewc0.3_replay48_gate0.15":
        train_sequence("cupola", TASKS),
    "cupola_no_replay_high_lr_stress":
        train_sequence("cupola", TASKS, lr=0.05, ewc_lambda=0.0,
                       replay_per_task=0, forget_tol=0.10),
}


# ---------- 3. Feedback poisoning on continuous self-report ----------
def poison_scores(mu=0.70, sd=0.12, n=60, alpha=0.2, nsim=20000,
                  trim_frac=0.25):
    n_bad = int(round(alpha * n))
    n_good = n - n_bad
    good = np.clip(rng.normal(mu, sd, size=(nsim, n_good)), 0.0, 1.0)
    bad = np.ones((nsim, n_bad))
    x = np.concatenate([good, bad], axis=1)
    s = np.sort(x, axis=1)
    t = int(math.floor(trim_frac * n))
    return {
        "alpha": alpha,
        "mean": round(float(x.mean(axis=1).mean()), 4),
        "median": round(float(np.median(x, axis=1).mean()), 4),
        "trim25": round(float(s[:, t:n - t].mean(axis=1).mean()), 4),
    }


poison = [poison_scores(alpha=a) for a in [0.0, 0.1, 0.2, 0.3, 0.45]]

results = {"utgate": utgate, "continual": continual, "poison_selfreport": poison}
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2, ensure_ascii=False)
print(json.dumps(results, indent=2, ensure_ascii=False))
