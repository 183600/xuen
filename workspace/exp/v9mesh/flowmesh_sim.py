import json
import math
from pathlib import Path

import numpy as np

rng = np.random.default_rng(20261223)
OUT = Path(__file__).with_name("flowmesh_sim_results.json")
SIGMOID = lambda z: 1.0 / (1.0 + np.exp(-z))


def multi_machine_eval():
    M, P = 8, 4
    policies = [
        {"name": "p0_robust", "q": -0.80, "tau": 0.15},
        {"name": "p1_balanced", "q": -0.65, "tau": 0.25},
        {"name": "p2_fast", "q": -0.55, "tau": 0.20},
        {"name": "p3_specialist", "q": -1.25, "tau": 0.80},
    ]
    calib = rng.normal(0.0, 1.0, M)
    wear = rng.normal(0.0, 1.0, M)
    latency = rng.normal(0.0, 1.0, M)
    machine_effect = 0.55 * calib + 0.45 * wear + 0.25 * latency
    interaction = np.zeros((P, M))
    for pi, pol in enumerate(policies):
        interaction[pi] = rng.normal(0.0, pol["tau"], M)
    risk_logit = np.zeros((P, M))
    for pi, pol in enumerate(policies):
        risk_logit[pi] = pol["q"] + machine_effect + interaction[pi]
    risk_true = SIGMOID(risk_logit)
    n_ep = 500
    counts = rng.binomial(n_ep, risk_true)
    risk_hat = counts / n_ep

    grand = risk_hat.mean()
    row = risk_hat.mean(axis=1, keepdims=True)
    col = risk_hat.mean(axis=0, keepdims=True)
    ss_total = ((risk_hat - grand) ** 2).sum()
    ss_policy = ((row - grand) ** 2 * M).sum()
    ss_machine = ((col - grand) ** 2 * P).sum()
    ss_inter = ((risk_hat - row - col + grand) ** 2).sum()

    ranking_rows = []
    for pi, pol in enumerate(policies):
        r = risk_hat[pi]
        worst = np.sort(r)[-max(1, M // 4):]
        ranking_rows.append({
            "policy": pol["name"],
            "pooled_mean": float(r.mean()),
            "worst_quartile_cvar": float(worst.mean()),
            "max_machine_risk": float(r.max()),
            "between_machine_sd": float(r.std(ddof=1)),
        })
    ranked_mean = sorted(ranking_rows, key=lambda x: x["pooled_mean"])
    ranked_cvar = sorted(ranking_rows, key=lambda x: x["worst_quartile_cvar"])

    alpha = 0.10
    n_cal = 100
    n_test = 3000
    mu = risk_logit
    noise = lambda shape: rng.normal(0.0, 1.0, shape)
    calib_scores = mu[:, :, None] + noise((P, M, n_cal))
    test_scores = mu[:, :, None] + noise((P, M, n_test))

    pooled_q = float(np.quantile(calib_scores[:, :6, :].reshape(-1), 1 - alpha))
    naive_seen_cov = (test_scores[:, :6, :] <= pooled_q).mean(axis=2)
    naive_worst_seen = float(naive_seen_cov.min())
    naive_mean_seen = float(naive_seen_cov.mean())

    mondrian_q = np.quantile(calib_scores[:, :6, :], 1 - alpha, axis=2)
    mondrian_cov = (test_scores[:, :6, :] <= mondrian_q[:, :6, None]).mean(axis=2)
    mondrian_worst_seen = float(mondrian_cov.min())
    mondrian_mean_seen = float(mondrian_cov.mean())

    naive_unseen_cov = (test_scores[:, 6:, :] <= pooled_q).mean(axis=2)
    X_seen = np.zeros((P * 6, P + 3))
    y_seen = np.zeros(P * 6)
    x_unseen_base = np.column_stack([calib[6:], wear[6:], latency[6:]])
    X_unseen = np.zeros((P * 2, P + 3))
    for pi in range(P):
        for mi in range(6):
            row = pi * 6 + mi
            X_seen[row, pi] = 1.0
            X_seen[row, P:] = [calib[mi], wear[mi], latency[mi]]
            y_seen[row] = calib_scores[pi, mi].mean()
        for mi in range(2):
            row = pi * 2 + mi
            X_unseen[row, pi] = 1.0
            X_unseen[row, P:] = x_unseen_base[mi]
    coef, *_ = np.linalg.lstsq(X_seen, y_seen, rcond=None)
    pred_seen = X_seen @ coef
    residuals = []
    for pi in range(P):
        for mi in range(6):
            residuals.append(calib_scores[pi, mi] - pred_seen[pi * 6 + mi])
    residuals = np.concatenate(residuals)
    q_transport = float(np.quantile(np.abs(residuals), 1 - alpha))
    pred_unseen = X_unseen @ coef
    transported_cov = []
    for pi in range(P):
        pred = pred_unseen[pi * 2:(pi + 1) * 2]
        lower = pred[:, None] - q_transport
        upper = pred[:, None] + q_transport
        cov = ((test_scores[pi, 6:, :] >= lower) & (test_scores[pi, 6:, :] <= upper)).mean(axis=1)
        transported_cov.append(float(cov.min()))

    return {
        "risk_table": risk_hat.round(4).tolist(),
        "variance_shares": {
            "policy": float(ss_policy / ss_total),
            "machine": float(ss_machine / ss_total),
            "interaction": float(ss_inter / ss_total),
        },
        "ranking_by_pooled_mean": [x["policy"] for x in ranked_mean],
        "ranking_by_worst_quartile": [x["policy"] for x in ranked_cvar],
        "ranking_rows": ranking_rows,
        "conformal_alpha": alpha,
        "naive_pooled_conformal": {
            "mean_seen_coverage": naive_mean_seen,
            "worst_seen_coverage": naive_worst_seen,
        },
        "mondrian_per_machine": {
            "mean_seen_coverage": mondrian_mean_seen,
            "worst_seen_coverage": mondrian_worst_seen,
        },
        "unseen_machines": {
            "naive_pooled_worst_coverage": float(naive_unseen_cov.min()),
            "naive_pooled_mean_coverage": float(naive_unseen_cov.mean()),
            "covariate_transported_worst_coverage": min(transported_cov),
            "covariate_transported_mean_coverage": float(np.mean(transported_cov)),
        },
    }


def flow_geometry():
    def field(x, t, targets, weights, scale=0.05):
        d = x[:, None, :] - targets[None, :, :]
        logits = -((d ** 2).sum(axis=2)) / 0.35
        logits = logits - logits.max(axis=1, keepdims=True)
        w = np.exp(logits) * weights[None, :]
        w = w / np.maximum(w.sum(axis=1, keepdims=True), 1e-12)
        target = (w[:, :, None] * targets[None, :, :]).sum(axis=1)
        return (target - x) / (1.0 - t + scale), w

    def sample(targets, weights, K=24, N=10, noise_scale=1.0):
        x = rng.normal(0.0, noise_scale, (K, 2))
        xs = [x.copy()]
        curv = []
        divs = []
        for i in range(N):
            t = i / N
            v, w = field(x, t, targets, weights)
            v2, _ = field(x + 1e-3 * v, t + 1e-3, targets, weights)
            dt_vec = (v2 - v) / 1e-3
            speed = np.linalg.norm(v, axis=1, keepdims=True) + 1e-9
            normal = np.concatenate([-v[:, 1:2], v[:, 0:1]], axis=1) / speed
            curv.append(np.abs((dt_vec * normal).sum(axis=1)).mean())
            eps = 1e-3
            div = np.zeros(K)
            for j in range(2):
                e = np.zeros(2)
                e[j] = eps
                vp, _ = field(x + e, t, targets, weights)
                vm, _ = field(x - e, t, targets, weights)
                div += ((vp - vm)[:, j] / (2 * eps))
            divs.append(div.mean())
            x = x + v / N
            xs.append(x.copy())
        xs = np.stack(xs, axis=1)
        chord = xs[:, -1:, :] - xs[:, :1, :]
        chord_norm = np.linalg.norm(chord, axis=2, keepdims=True) + 1e-9
        rel = xs - xs[:, :1, :]
        proj = (rel * chord).sum(axis=2, keepdims=True) / (chord_norm ** 2)
        bend = np.linalg.norm(rel - proj * chord, axis=2).max(axis=1)
        endpoint_var = float(np.linalg.norm(xs[:, -1, :].var(axis=0)).sum())
        mid = xs.shape[1] // 2
        mid_dispersion = float(np.linalg.norm(xs[:, mid, :].var(axis=0)).sum())
        return {
            "endpoint_var": endpoint_var,
            "mid_dispersion": mid_dispersion,
            "mean_bend": float(bend.mean()),
            "mean_curvature": float(np.mean(curv)),
            "mean_divergence": float(np.mean(divs)),
            "path_length": float(np.linalg.norm(np.diff(xs, axis=1), axis=2).sum(axis=1).mean()),
        }

    nominal = np.array([[0.7, 0.0]])
    ambiguous = np.array([[-0.7, 0.55], [0.7, 0.55]])
    fault = np.array([[0.7, 0.9]])
    reps = 80
    out = {"nominal": [], "ambiguous": [], "fault": []}
    for _ in range(reps):
        out["nominal"].append(sample(nominal, np.array([1.0])))
        out["ambiguous"].append(sample(ambiguous, np.array([0.5, 0.5])))
        out["fault"].append(sample(fault, np.array([1.0])))

    keys = ["endpoint_var", "mid_dispersion", "mean_bend", "mean_curvature", "mean_divergence"]
    summary = {}
    for name, rows in out.items():
        summary[name] = {k: float(np.mean([r[k] for r in rows])) for k in keys}
    aucs = {}
    for key in keys:
        n_vals = np.array([r[key] for r in out["nominal"]])
        a_vals = np.array([r[key] for r in out["ambiguous"]])
        aucs[key] = float((a_vals[:, None] > n_vals[None, :]).mean())
    return {"summary": summary, "ambiguous_vs_nominal_auc": aucs}


def flow_time_budget():
    n = 4000
    risk = rng.beta(2.0, 2.0, n)
    r_hat = np.clip(risk + rng.normal(0.0, 0.08, n), 0.0, 1.0)

    def evaluate(N_vec, K_vec):
        success = []
        cost = []
        for i in range(n):
            N = int(N_vec[i])
            K = int(K_vec[i])
            base = risk[i]
            quality = base + rng.normal(0.0, 0.40 / math.sqrt(N / 4.0), K)
            success.append(float(quality.max() > 0.5))
            cost.append(N * K)
        return float(np.mean(success)), float(np.mean(cost))

    fixed = evaluate(np.full(n, 12), np.ones(n, dtype=int))
    low = evaluate(np.full(n, 8), np.ones(n, dtype=int))
    adaptive_N = np.clip(np.round(16 - 24 * np.abs(r_hat - 0.5)), 4, 16).astype(int)
    adaptive = evaluate(adaptive_N, np.ones(n, dtype=int))
    adaptive_k = np.where(np.abs(r_hat - 0.5) < 0.18, 2, 1)
    adaptive_bestof = evaluate(adaptive_N, adaptive_k)
    return {
        "fixed_N12_K1": {"success": fixed[0], "mean_flow_cost": fixed[1]},
        "fixed_N8_K1": {"success": low[0], "mean_flow_cost": low[1]},
        "risk_adaptive_N": {"success": adaptive[0], "mean_flow_cost": adaptive[1]},
        "risk_adaptive_bestofK": {"success": adaptive_bestof[0], "mean_flow_cost": adaptive_bestof[1]},
        "mean_steps_adaptive": float(adaptive_N.mean()),
        "mean_steps_fixed": 12.0,
    }


def main():
    result = {
        "seed": 20261223,
        "multi_machine": multi_machine_eval(),
        "flow_geometry": flow_geometry(),
        "flow_time_budget": flow_time_budget(),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
