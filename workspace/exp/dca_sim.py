#!/usr/bin/env python3
"""DCA 覆盖图谱机制检验（合成生成模型；非基准证据）。

问题：
  1) 当演示数量 N 与「接触起始覆盖 C_on」解耦时，谁更能预测成功率？
  2) 自由空间覆盖 C_free 是否提供增量解释力？
  3) 固定新增预算下，按低覆盖 rollout 状态定向补采是否优于随机补采？

机制（声明式，非拟合）：策略在接触起始/自由空间的误差随「到最近演示状态
的 kNN 距离」指数增长；成功率 = exp(-d_on/L_on) * exp(-d_free/L_free)。
演示在 easy 区域密集、在 precision-critical 区域稀疏，且 N 与目标覆盖
通过随机 frac_target/spread 解耦。高维状态使覆盖不饱和。

注意：检验的是「覆盖估计器 + 定向补采机制」，不是证明 arXiv:2612.05635
经验律在 UniBot 上成立。
"""
import json, math, random, statistics
import numpy as np

DIM = 6
TASKS = 32
EPS_ON = 1.0
EPS_FREE = 1.4
L_ON = 0.55
L_FREE = 1.4
SEED = 20261215
TRIALS = 160


def gauss_vec(rng, center, scale):
    return [center[d] + rng.gauss(0, scale) for d in range(DIM)]


def knn_dists(Q, P, k=1):
    Q = np.asarray(Q, float)
    P = np.asarray(P, float)
    if len(P) == 0:
        return np.full(len(Q), 1e9)
    D = np.linalg.norm(Q[:, None, :] - P[None, :, :], axis=2)
    return np.partition(D, k - 1, axis=1)[:, k - 1]


def make_task(t):
    rng = random.Random(1000 + t)
    mu_on = tuple(rng.gauss(0, 1.8) for _ in range(DIM))
    spread_on = rng.uniform(0.45, 0.95)
    N = rng.randint(60, 560)
    frac_target = rng.uniform(0.03, 0.22)
    demos = []
    for _ in range(N):
        if rng.random() < frac_target:
            demos.append(gauss_vec(rng, mu_on, spread_on))
        else:
            demos.append(gauss_vec(rng, (0.0,) * DIM, 0.55))
    return {"task": t, "N": N, "frac_target": frac_target,
            "mu_on": mu_on, "spread_on": spread_on, "demos": np.array(demos)}


def evaluate(task, rng, trials=TRIALS):
    on = np.array([gauss_vec(rng, task["mu_on"], task["spread_on"] * 0.7) for _ in range(trials)])
    free = np.array([gauss_vec(rng, (0.0,) * DIM, 0.55) for _ in range(trials)])
    d_on = knn_dists(on, task["demos"])
    d_free = knn_dists(free, task["demos"])
    con = float((d_on <= EPS_ON).mean())
    cfree = float((d_free <= EPS_FREE).mean())
    s = np.exp(-d_on / L_ON) * np.exp(-d_free / L_FREE)
    return con, cfree, float(s.mean()), float(np.log(np.maximum(s, 1e-12)).mean())


def r2_single(rows, col, target):
    xs = np.array([r[col] for r in rows], float)
    ys = np.array([r[target] for r in rows], float)
    X = np.hstack([np.ones((len(xs), 1)), xs[:, None]])
    beta = np.linalg.lstsq(X, ys, rcond=None)[0]
    pred = X @ beta
    ss_res = float(((ys - pred) ** 2).sum())
    ss_tot = float(((ys - ys.mean()) ** 2).sum())
    return max(1 - ss_res / ss_tot, 0.0)


def r2_multi(rows, cols, target):
    X = np.array([[r[c] for c in cols] for r in rows], float)
    y = np.array([r[target] for r in rows], float)
    X1 = np.hstack([np.ones((len(X), 1)), X])
    beta = np.linalg.lstsq(X1, y, rcond=None)[0]
    pred = X1 @ beta
    ss_res = float(((y - pred) ** 2).sum())
    ss_tot = float(((y - y.mean()) ** 2).sum())
    return max(1 - ss_res / ss_tot, 0.0)


def acquire(task, budget, rng, seeds, mode):
    demos = task["demos"].copy()
    added = []
    for _ in range(budget):
        if mode == "random":
            z = [rng.uniform(-3.0, 3.0) for _ in range(DIM)]
        else:
            cur = np.vstack([demos] + ([np.array(added)] if added else []))
            gaps = knn_dists(np.asarray(seeds), cur)
            z0 = seeds[int(np.argmax(gaps))]
            z = [z0[d] + rng.gauss(0, 0.25) for d in range(DIM)]
        added.append(z)
    return np.vstack([demos] + [np.array(added)])


rows = []
rng = random.Random(SEED)
for t in range(TASKS):
    task = make_task(t)
    con, cfree, succ, lsucc = evaluate(task, rng)
    rows.append({"task": t, "N": task["N"], "frac_target": task["frac_target"],
                 "C_on": con, "C_free": cfree, "success": succ, "log_success": lsucc})

y = [r["success"] for r in rows]
print("mean success", round(statistics.mean(y), 4), "range", (round(min(y), 4), round(max(y), 4)))
print("mean C_on", round(statistics.mean(r["C_on"] for r in rows), 4),
      "range", (round(min(r["C_on"] for r in rows), 4), round(max(r["C_on"] for r in rows), 4)))
print("mean C_free", round(statistics.mean(r["C_free"] for r in rows), 4),
      "corr(N,C_on)", round(statistics.correlation([r["N"] for r in rows], [r["C_on"] for r in rows]), 3))

summary = {"single_r2_success": {}, "multi_r2_success": {}, "single_r2_log": {}}
for col in ["N", "frac_target", "C_on", "C_free"]:
    summary["single_r2_success"][col] = round(r2_single(rows, col, "success"), 4)
    summary["single_r2_log"][col] = round(r2_single(rows, col, "log_success"), 4)
    print(f"R2 success ~ {col:12s}", summary["single_r2_success"][col],
          " | R2 log ~", summary["single_r2_log"][col])
for cols in [["N"], ["N", "C_free"], ["C_on"], ["C_on", "C_free"],
             ["N", "C_on"], ["N", "C_free", "C_on"]]:
    v = round(r2_multi(rows, cols, "success"), 4)
    summary["multi_r2_success"]["+".join(cols)] = v
    print("R2 success ~", "+".join(cols), v)

repair = {}
rng2 = random.Random(99)
for b in [25, 50, 100]:
    gains = {"random": [], "dca": []}
    for r in rows:
        task = make_task(r["task"])
        seeds = [gauss_vec(rng2, task["mu_on"], task["spread_on"] * 0.7) for _ in range(120)]
        q = np.array([gauss_vec(rng2, task["mu_on"], task["spread_on"] * 0.7) for _ in range(200)])
        base = float((knn_dists(q, task["demos"]) <= EPS_ON).mean())
        for mode in ["random", "dca"]:
            d2 = acquire(task, b, random.Random(10000 + r["task"] + b), seeds, mode)
            c = float((knn_dists(q, d2) <= EPS_ON).mean())
            gains[mode].append(c - base)
    repair[b] = {f"{m}_mean_gain": round(statistics.mean(gains[m]), 4) for m in gains}
    print("budget", b, repair[b])

out = {
    "note": "synthetic mechanism check for DCA estimator; not empirical evidence for UniBot",
    "tasks": TASKS, "dim": DIM,
    "summary": {
        "mean_success": round(statistics.mean(y), 4),
        "mean_C_on": round(statistics.mean(r["C_on"] for r in rows), 4),
        "mean_C_free": round(statistics.mean(r["C_free"] for r in rows), 4),
        "corr_N_C_on": round(statistics.correlation([r["N"] for r in rows], [r["C_on"] for r in rows]), 4),
        **summary,
        "repair": repair,
    },
    "rows": rows,
}
with open("dca_sim_results.json", "w") as f:
    json.dump(out, f, indent=2)
print("wrote dca_sim_results.json")
