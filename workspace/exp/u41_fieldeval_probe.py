import json
import math
import os

import numpy as np

BASE = os.path.dirname(os.path.abspath(__file__))
TASKS_JSON = os.path.join(BASE, "u41_score_matrix_results.json")
OUT = os.path.join(BASE, "u41_fieldeval_probe_results.json")

BASE_P = {"Easy": 0.55, "Medium": 0.35, "Hard": 0.22}
LAST_FACTOR = 0.65


def main():
    data = json.load(open(TASKS_JSON, encoding="utf-8"))
    tasks = data["tasks"]
    rows = []
    for t in tasks:
        scores = t["scores"]
        n = len(scores)
        p = []
        for j, w in enumerate(scores):
            base = BASE_P[t["difficulty"]]
            p_j = base * (LAST_FACTOR if j == n - 1 else 1.0)
            p.append(min(max(p_j, 0.01), 0.99))
        mean = sum(w / 100.0 * pj for w, pj in zip(scores, p))
        var = sum((w / 100.0) ** 2 * pj * (1 - pj) for w, pj in zip(scores, p))
        rows.append({
            "task_id": t["task_id"], "difficulty": t["difficulty"],
            "weights": scores, "p": [round(x, 4) for x in p],
            "mean": mean, "var": var,
        })
    T = len(rows)
    mu_t = np.array([r["mean"] for r in rows])
    var_t = np.array([r["var"] for r in rows])
    between_var = float(np.var(mu_t))
    within_var = float(np.mean(var_t))

    def se_uniform(N):
        n = N / T
        return float(math.sqrt(within_var / (T * n)))

    def se_neyman(N):
        w = np.sqrt(var_t)
        n_t = N * w / w.sum()
        return float(math.sqrt(float(np.sum((var_t / n_t) / (T * T)))))

    budgets = {}
    for N in [32, 64, 128, 256]:
        budgets[str(N)] = {
            "uniform_se": se_uniform(N),
            "neyman_se": se_neyman(N),
            "se_ratio_neyman_over_uniform": se_neyman(N) / se_uniform(N),
            "uniform_ci95_halfwidth": 1.96 * se_uniform(N),
            "neyman_ci95_halfwidth": 1.96 * se_neyman(N),
        }

    target_se = {}
    for target in [0.05, 0.03, 0.02]:
        lo, hi = 1, 100000
        for _ in range(60):
            mid = (lo + hi) / 2
            if se_neyman(mid) > target:
                lo = mid
            else:
                hi = mid
        neyman_n = math.ceil(hi)
        lo, hi = 1, 100000
        for _ in range(60):
            mid = (lo + hi) / 2
            if se_uniform(mid) > target:
                lo = mid
            else:
                hi = mid
        uniform_n = math.ceil(hi)
        target_se[str(target)] = {
            "uniform_episodes": uniform_n,
            "neyman_episodes": neyman_n,
            "savings_fraction": 1 - neyman_n / uniform_n,
        }

    paired = {}
    for rho in [0.3, 0.5, 0.7]:
        paired[str(rho)] = {
            "episodes_per_arm_ratio_vs_unpaired": 1 - rho,
            "total_episodes_ratio_vs_unpaired": 1 - rho,
        }

    results = {
        "note": "Illustrative decision-only model using real task score weights; success probabilities and correlations are assumptions, not benchmark measurements.",
        "task_stats": {
            "n_tasks": T,
            "mean_task_score": float(np.mean(mu_t)),
            "between_task_variance": between_var,
            "within_task_variance": within_var,
            "between_share": between_var / (between_var + within_var),
        },
        "budgets": budgets,
        "episodes_for_target_se": target_se,
        "paired_design_variance_ratio": paired,
        "tasks": rows,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: v for k, v in results.items() if k != "tasks"}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
