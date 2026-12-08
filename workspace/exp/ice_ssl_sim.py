#!/usr/bin/env python3
"""Round-10 synthetic mechanism checks for SC2M-15 (TEMPO-CUE-v9 / UniBot-V10-CGS).

NOT benchmark evidence.  Four isolated mechanism questions, one per inspiration word:

  Q1  创新点提炼 / ICE   : with sparse, proxy-only, context-dependent module effects,
                           does context-stratified conservative credit pruning beat
                           global-mean pruning (false-prune rate, worst-bucket utility)?
  Q2  自监督 / SLFM      : does a latent prediction residual detect a dynamics shift
                           earlier than a covariate-only drift statistic, and where is
                           its blind spot?
  Q3  能量 / CEC         : does a conformal-conservative energy bound reduce the rate of
                           "believed battery > 20% while the battery is actually dead"
                           relative to the previous round's RLS + flow correction?
  Q4  通用操作 / GOPS-SS : do boundary detection + the four-part admission test
                           (support / residual LCB / safety / energy) admit useful
                           primitives with an acceptable false-admission rate?

Run:  PYTHONPATH=<workspace>/.pylibs python3 workspace/exp/ice_ssl_sim.py
"""
import json
import math
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "ice_ssl_results.json")


# --------------------------------------------------------------------------------------
# Q1  innovation credit assignment (ICE)
# --------------------------------------------------------------------------------------
def q1_credit(seed=7, n_episodes=1500, n_min=30, delta=0.10):
    rng = np.random.default_rng(seed)
    buckets = ["sparse", "dense", "lowE"]
    modules = ["TOC", "MMP", "BAM", "FLOW"]
    base = {"sparse": 0.60, "dense": 0.90, "lowE": 0.50}
    delta_true = {
        ("TOC", "sparse"): 0.35, ("TOC", "dense"): 0.05, ("TOC", "lowE"): -0.20,
        ("MMP", "sparse"): 0.15, ("MMP", "dense"): 0.30, ("MMP", "lowE"): -0.10,
        ("BAM", "sparse"): -0.05, ("BAM", "dense"): -0.02, ("BAM", "lowE"): 0.40,
        ("FLOW", "sparse"): 0.10, ("FLOW", "dense"): 0.02, ("FLOW", "lowE"): -0.25,
    }
    proxy_bias = {
        ("TOC", "sparse"): 0.05, ("TOC", "dense"): 0.10, ("TOC", "lowE"): 0.25,
        ("MMP", "sparse"): 0.00, ("MMP", "dense"): 0.05, ("MMP", "lowE"): 0.15,
        ("BAM", "sparse"): 0.08, ("BAM", "dense"): 0.08, ("BAM", "lowE"): 0.00,
        ("FLOW", "sparse"): 0.05, ("FLOW", "dense"): 0.15, ("FLOW", "lowE"): 0.30,
    }
    bucket_p = np.array([0.35, 0.40, 0.25])
    rows = []
    for _ in range(n_episodes):
        c = buckets[int(rng.choice(len(buckets), p=bucket_p))]
        g = {m: int(rng.random() < 0.5) for m in modules}
        true = base[c] + sum(g[m] * delta_true[(m, c)] for m in modules)
        proxy = sum(g[m] * proxy_bias[(m, c)] for m in modules)
        y = true + proxy + rng.normal(0, 0.18)
        rows.append({"bucket": c, "g": g, "y": y, "true": true})

    def cell_stats(mask):
        ys = np.array([r["y"] for r in rows if mask])
        if len(ys) < 2:
            return None
        return len(ys), float(ys.mean()), float(ys.var(ddof=1))

    def dim_estimate(m, c):
        s1 = cell_stats(lambda r: r["bucket"] == c and r["g"][m] == 1)
        s0 = cell_stats(lambda r: r["bucket"] == c and r["g"][m] == 0)
        if s1 is None or s0 is None:
            return None
        n1, m1, v1 = s1
        n0, m0, v0 = s0
        n_eff = min(n1, n0)
        if n_eff < 4:
            return None
        dhat = m1 - m0
        v_pool = ((n1 - 1) * v1 + (n0 - 1) * v0) / max(n1 + n0 - 2, 1)
        se = math.sqrt(max(v_pool, 1e-12) * (1.0 / n1 + 1.0 / n0))
        z = 1.2816
        ucb_normal = dhat + z * se
        log_term = math.log(2.0 / delta)
        m_bound = max(abs(m1), abs(m0), 1e-6)
        ucb_eb = dhat + math.sqrt(2.0 * v_pool * log_term / n_eff) + 3.0 * m_bound * log_term / n_eff
        return {"dhat": dhat, "se": se, "n1": n1, "n0": n0, "ucb_normal": ucb_normal,
                "ucb_eb": ucb_eb, "support": n_eff}

    policies = {}
    policies["GateAll"] = set()
    pruned_global = set()
    for m in modules:
        est = dim_estimate(m, "__all__") if False else None
        ys1 = np.array([r["y"] for r in rows if r["g"][m] == 1])
        ys0 = np.array([r["y"] for r in rows if r["g"][m] == 0])
        if len(ys1) < n_min or len(ys0) < n_min:
            continue
        v_pool = ((len(ys1) - 1) * ys1.var(ddof=1) + (len(ys0) - 1) * ys0.var(ddof=1)) / \
            max(len(ys1) + len(ys0) - 2, 1)
        se = math.sqrt(max(v_pool, 1e-12) * (1.0 / len(ys1) + 1.0 / len(ys0)))
        if ys1.mean() - ys0.mean() + 1.2816 * se < 0:
            pruned_global.add(m)
    for m in modules:
        for c in buckets:
            policies.setdefault("GlobalPrune", set())
            if m in pruned_global:
                policies["GlobalPrune"].add((m, c))

    ice_normal, ice_eb = set(), set()
    for m in modules:
        for c in buckets:
            est = dim_estimate(m, c)
            if est is None or est["support"] < n_min:
                continue
            if est["ucb_normal"] < 0:
                ice_normal.add((m, c))
            if est["ucb_eb"] < 0:
                ice_eb.add((m, c))
    policies["ICE-normal"] = ice_normal
    policies["ICE-EB"] = ice_eb
    policies["Oracle"] = {(m, c) for (m, c), v in delta_true.items() if v < 0}

    def evaluate(pruned):
        per_bucket = {}
        for c in buckets:
            vals = []
            for _ in range(4000):
                m_on = [m for m in modules if (m, c) not in pruned and
                        (m in pruned_global if False else True)]
                vals.append(base[c] + sum(delta_true[(m, c)] for m in m_on))
            per_bucket[c] = float(np.mean(vals))
        mean_u = float(np.mean([per_bucket[c] for c in buckets]))
        weighted = float(sum(per_bucket[c] * p for c, p in zip(buckets, bucket_p)))
        false_prune = 0
        missed_harm = 0
        for m in modules:
            for c in buckets:
                pruned_here = (m, c) in pruned or (m in pruned_global and
                                                  (m, c) not in {(mm, cc) for mm, cc in policies.get("ICE-normal", set())})
                if pruned_here and delta_true[(m, c)] > 0:
                    false_prune += 1
                if (not pruned_here) and delta_true[(m, c)] < -0.05:
                    missed_harm += 1
        return {"mean_bucket_utility": mean_u, "weighted_utility": weighted,
                "worst_bucket_utility": min(per_bucket.values()),
                "per_bucket": per_bucket, "false_prune_pairs": false_prune,
                "missed_harm_pairs": missed_harm}

    out = {"n_episodes": n_episodes, "delta_true": {f"{m}|{c}": v for (m, c), v in delta_true.items()},
           "proxy_bias": {f"{m}|{c}": v for (m, c), v in proxy_bias.items()},
           "policies": {}}
    for name, pruned in policies.items():
        out["policies"][name] = evaluate(pruned)
        out["policies"][name]["pruned"] = sorted(
            [f"{m}|{c}" for (m, c) in pruned] if isinstance(next(iter(pruned), None), tuple)
            else sorted(pruned))
    resid = {}
    for m in modules:
        for c in buckets:
            est = dim_estimate(m, c)
            if est:
                resid[f"{m}|{c}"] = {k: (float(v) if isinstance(v, (int, float)) else v)
                                     for k, v in est.items()}
    out["cell_estimates"] = resid
    return out


# --------------------------------------------------------------------------------------
# Q2  self-supervised latent residual as an early-warning detector
# --------------------------------------------------------------------------------------
def _cusum(stream, center, h):
    s = 0.0
    for i, v in enumerate(stream):
        s = max(0.0, s + (abs(v) - center))
        if s > h:
            return i
    return None


def _sim_traj(rng, n, shift_type, t0):
    z = np.zeros(3)
    a = rng.normal(0, 0.5, size=(n, 3))
    zs = np.zeros((n, 3))
    A = 0.9
    c = np.array([0.1, -0.1, 0.05])
    for t in range(n):
        zs[t] = z
        if t >= t0 and shift_type in ("dyn", "both"):
            A_t, c_t = 1.05, c + np.array([0.25, -0.2, 0.1])
        else:
            A_t, c_t = A, c
        z = A_t * z + c_t + rng.normal(0, 0.05, size=3)
    z_obs = zs + rng.normal(0, 0.05, size=(n, 3))
    if shift_type in ("obs", "both"):
        z_obs[t0:] += np.array([0.35, -0.3, 0.2])
    return z_obs, a


def _fit_predictor(z_obs, a, n_fit):
    X = np.hstack([z_obs[:n_fit], a[:n_fit]])
    Y = z_obs[1:n_fit + 1]
    X1 = np.hstack([X, np.ones((len(X), 1))])
    lam = 1e-3
    reg = lam * np.eye(X1.shape[1])
    reg[-1, -1] = 0.0
    w = np.linalg.solve(X1.T @ X1 + reg, X1.T @ Y)
    return w


def q2_residual(seed=11, n=600, t0=250, n_fit=150, n_null=200, target_fpr=0.05):
    rng = np.random.default_rng(seed)
    null_max = {"cov": [], "res": [], "union": []}
    for _ in range(n_null):
        z_obs, a = _sim_traj(rng, n, "none", t0)
        w = _fit_predictor(z_obs, a, n_fit)
        X = np.hstack([z_obs, a, np.ones((n, 1))])
        pred = X @ w
        resid = np.linalg.norm(z_obs[1:] - pred[:-1], axis=1)
        cov = np.linalg.norm(np.diff(z_obs, axis=0), axis=1)
        null_max["cov"].append(float(cov.max()))
        null_max["res"].append(float(resid.max()))
        null_max["union"].append(float(max(cov.max(), resid.max())))
    h_cov = float(np.quantile(null_max["cov"], 1.0 - target_fpr))
    h_res = float(np.quantile(null_max["res"], 1.0 - target_fpr))
    h_union = float(np.quantile(null_max["union"], 1.0 - target_fpr))

    results = {}
    for shift_type in ["dyn", "obs", "both"]:
        delays = {"cov": [], "res": [], "union": []}
        misses = {"cov": 0, "res": 0, "union": 0}
        n_runs = 80
        for _ in range(n_runs):
            z_obs, a = _sim_traj(rng, n, shift_type, t0)
            w = _fit_predictor(z_obs, a, n_fit)
            X = np.hstack([z_obs, a, np.ones((n, 1))])
            pred = X @ w
            resid = np.linalg.norm(z_obs[1:] - pred[:-1], axis=1)
            cov = np.linalg.norm(np.diff(z_obs, axis=0), axis=1)
            i_cov = _cusum(cov, np.median(cov[:n_fit]), h_cov)
            i_res = _cusum(resid, np.median(resid[:n_fit]), h_res)
            i_un = min([i for i in (i_cov, i_res) if i is not None], default=None)
            for key, idx in (("cov", i_cov), ("res", i_res), ("union", i_un)):
                if idx is None:
                    misses[key] += 1
                else:
                    delays[key].append(max(0, idx - t0))
        results[shift_type] = {
            "detector": {k: {"median_delay_steps": float(np.median(v)) if v else None,
                             "mean_delay_steps": float(np.mean(v)) if v else None,
                             "miss_rate": misses[k] / n_runs,
                             "p90_delay_steps": float(np.quantile(v, 0.9)) if v else None}
                         for k, v in delays.items()}
        }
    return {"thresholds": {"cov": h_cov, "res": h_res, "union": h_union},
            "null_max_percentiles": {k: float(np.quantile(v, 1 - target_fpr)) for k, v in null_max.items()},
            "results": results, "n_null": n_null, "target_fpr": target_fpr}


# --------------------------------------------------------------------------------------
# Q3  conformal conservative energy bound vs RLS / RLS+flow
# --------------------------------------------------------------------------------------
def _energy_run(rng, method, horizon=3000, meter_every=10, drift_at=1500,
                k_mis=0.70, alpha=0.10, window=50):
    k_true = 1.0
    w = np.zeros(horizon)
    x = 0.0
    for t in range(horizon):
        x = 0.97 * x + rng.normal(0, 0.5)
        w[t] = abs(x) + 0.2
    k_sens = 0.15
    k_true_t = np.full(horizon, k_true)
    k_true_t[drift_at:] = 1.45
    p_true = k_true_t * w + k_sens + rng.normal(0, 0.02, size=horizon)
    p_true = np.maximum(p_true, 0.0)
    p_real = p_true.copy()
    idx = np.arange(0, horizon, meter_every)
    for i in idx:
        if rng.random() < 0.01:
            p_real[i] = p_real[i] * float(rng.uniform(1.4, 2.0))
    k_nom = k_mis * k_true
    p_nom = k_nom * w + k_sens
    meter_p = np.array([p_real[i] for i in idx])
    meter_w = np.array([w[i] for i in idx])
    e_cap = 100.0
    p_true_scale = float(np.mean(p_true)) / 0.35
    e_true_rem = e_cap - np.cumsum(p_true) / p_true_scale * (1.0 / 1000.0) * 10.0
    e_true_rem = e_cap - np.cumsum(p_true) / p_true_scale * 0.01
    work_target = float(np.sum(w) * 0.85)

    def integrate(p_hat):
        return e_cap - np.cumsum(p_hat) / p_true_scale * 0.01

    if method == "nominal":
        p_hat = p_nom.copy()
    elif method == "rls":
        p_hat = p_nom.copy()
        k = k_nom
        for j, i in enumerate(idx):
            if i == 0:
                continue
            err = meter_p[j] - float(np.mean(p_hat[max(0, i - meter_every):i]))
            p_est = max(float(np.mean(p_hat[max(0, i - meter_every):i])), 1e-6)
            k = k * (1.0 + 0.01 * err / p_est)
            p_hat[i:] = k * w[i:] + k_sens
    elif method == "rls_flow":
        p_hat = p_nom.copy()
        k = k_nom
        hist = []
        for j, i in enumerate(idx):
            if i == 0:
                continue
            err = meter_p[j] - float(np.mean(p_hat[max(0, i - meter_every):i]))
            p_est = max(float(np.mean(p_hat[max(0, i - meter_every):i])), 1e-6)
            k = k * (1.0 + 0.01 * err / p_est)
            hist.append(err)
            if len(hist) >= 3:
                e2 = hist[-1] - hist[-2]
                e3 = hist[-2] - hist[-3]
                trend = e2 / max(abs(e3), 1e-8)
                drift = trend / max(len(hist), 1)
                pred_err = hist[-1] + drift
                corr = 0.01 * abs(pred_err) / p_est * (1.0 if pred_err > 0 else -1.0)
                k = k + corr
            p_hat[i:] = k * w[i:] + k_sens
    elif method == "cec":
        X = np.stack([meter_w, np.ones_like(meter_w)], axis=1)
        lam = 1e-2
        reg = lam * np.eye(2)
        reg[1, 1] = 0.0
        beta = np.linalg.solve(X.T @ X + reg, X.T @ meter_p)
        p_hat_raw = beta[0] * w + beta[1]
        p_hat = p_hat_raw.copy()
        resid_hist = []
        for j, i in enumerate(idx):
            if i == 0:
                continue
            resid_hist.append(abs(meter_p[j] - float(beta[0] * meter_w[j] + beta[1])))
            if len(resid_hist) >= 10:
                q = float(np.quantile(resid_hist[-window:], 1.0 - alpha))
            else:
                q = float(np.quantile(resid_hist, 1.0 - alpha)) if resid_hist else 0.0
            p_hat[i:] = np.maximum(p_hat_raw[i:] + q / meter_every, 0.0)
    else:
        raise ValueError(method)

    e_bel = integrate(p_hat)
    e_true = e_cap - np.cumsum(p_true) / p_true_scale * 0.01
    f_joint = np.full(horizon, 1000.0)
    work = np.zeros(horizon)
    for t in range(horizon):
        frac = e_bel[t] / e_cap
        if frac < 0.05:
            rate = 0.30
        elif frac < 0.20:
            rate = 0.55
        else:
            rate = 1.0
        work[t] = w[t] * rate
    work_done = float(np.sum(work))
    completed = work_done >= work_target
    dead = np.where(e_true <= 0.0)[0]
    dead_idx = int(dead[0]) if len(dead) else horizon
    believed_ok_at_dead = False
    if len(dead):
        believed_ok_at_dead = bool(e_bel[dead_idx] / e_cap > 0.20)
    bias_end = float(e_bel[-1] - e_true[-1]) / e_cap
    return {"method": method, "completed": bool(completed),
            "battery_dead": bool(len(dead) > 0),
            "dangerous_belief": believed_ok_at_dead,
            "work_ratio": work_done / work_target,
            "bias_end": bias_end,
            "final_true_rem": float(e_true[-1]) / e_cap,
            "final_bel_rem": float(e_bel[-1]) / e_cap}


def q3_energy(seed=23, n_episodes=200):
    methods = ["nominal", "rls", "rls_flow", "cec"]
    out = {}
    for m in methods:
        runs = [_energy_run(np.random.default_rng(seed + 1000 * k), m) for k in range(n_episodes)]
        out[m] = {
            "completion_rate": float(np.mean([r["completed"] for r in runs])),
            "battery_dead_rate": float(np.mean([r["battery_dead"] for r in runs])),
            "dangerous_belief_rate": float(np.mean([r["dangerous_belief"] for r in runs])),
            "mean_bias_end": float(np.mean([r["bias_end"] for r in runs])),
            "p95_bias_end": float(np.quantile([r["bias_end"] for r in runs], 0.95)),
            "mean_work_ratio": float(np.mean([r["work_ratio"] for r in runs])),
        }
    return {"n_episodes": n_episodes, "methods": out}


# --------------------------------------------------------------------------------------
# Q4  GOPS-SS primitive induction and admission
# --------------------------------------------------------------------------------------
def q4_gops_ss(seed=31, n_traj=60, n_traj_held=40, seg_lo=30, seg_hi=80, n_min=5):
    rng = np.random.default_rng(seed)
    types = {0: "grasp", 1: "push", 2: "noise"}
    helpful = {0: True, 1: True, 2: False}
    emb = {0: np.array([1.0, 0.0, 0.0]), 1: np.array([0.0, 1.0, 0.0]), 2: np.array([0.2, 0.2, 0.2])}
    A = {0: np.array([[0.95, 0.05], [0.0, 0.9]]),
         1: np.array([[0.9, 0.0], [0.05, 0.95]]),
         2: np.array([[0.7, 0.1], [0.1, 0.7]])}
    c = {0: np.array([0.2, -0.1]), 1: np.array([-0.1, 0.2]), 2: np.array([0.0, 0.0])}

    def make_traj():
        segs = []
        t = 0
        while t < 400:
            L = int(rng.integers(seg_lo, seg_hi))
            ty = int(rng.choice([0, 1, 2], p=[0.4, 0.35, 0.25]))
            segs.append({"t0": t, "t1": t + L, "type": ty})
            t += L
        z = np.zeros(2)
        zt = np.zeros((400, 2))
        at = np.zeros((400, 3))
        for s in segs:
            for tt in range(s["t0"], min(s["t1"], 400)):
                zt[tt] = z
                at[tt] = emb[s["type"]] + rng.normal(0, 0.15, size=3)
                z = A[s["type"]] @ z + c[s["type"]] + rng.normal(0, 0.05, size=2)
        return segs, zt, at

    trajs = [make_traj() for _ in range(n_traj)]
    held = [make_traj() for _ in range(n_traj_held)]
    true_bounds = []
    for segs, _, _ in trajs:
        for s in segs[1:]:
            true_bounds.append(s["t0"])
    all_a = np.concatenate([a for _, _, a in trajs])
    mean_a = all_a.mean(axis=0)
    global_res = float(np.mean([np.sum((a - mean_a) ** 2) for _, _, a in trajs]))
    per_type = {}
    for ty in types:
        vals = []
        for segs, _, a in trajs:
            for s in segs:
                if s["type"] == ty:
                    vals.append(float(np.sum((a[s["t0"]:s["t1"]] - emb[ty]) ** 2)))
        per_type[ty] = float(np.mean(vals)) if vals else float("inf")

    boundaries = []
    for segs, _, a in trajs:
        diff = np.linalg.norm(np.diff(a, axis=0), axis=1)
        thr = float(np.quantile(diff, 0.90))
        idx = np.where(diff > thr)[0] + 1
        merged = []
        for i in idx:
            if not merged or i - merged[-1] > 3:
                merged.append(int(i))
        boundaries.extend(merged)
    tp = fp = fn = 0
    for b in boundaries:
        if any(abs(b - tb) <= 2 for tb in true_bounds):
            tp += 1
        else:
            fp += 1
    matched = set()
    for b in boundaries:
        cands = [tb for tb in true_bounds if abs(b - tb) <= 2]
        if cands:
            matched.add(min(cands, key=lambda x: abs(x - b)))
    fn = len(true_bounds) - len(matched)
    prec = tp / max(tp + fp, 1)
    rec = tp / max(tp + fn, 1)
    f1 = 2 * prec * rec / max(prec + rec, 1e-9)

    cand_types = []
    for segs, _, a in trajs:
        for s in segs:
            seg = a[s["t0"]:s["t1"]]
            if len(seg) < 5:
                continue
            mu = seg.mean(axis=0)
            ty = int(np.argmin([np.linalg.norm(mu - emb[k]) for k in types]))
            cand_types.append({"type": ty, "support": 1})
    counts = {}
    for cd in cand_types:
        counts[cd["type"]] = counts.get(cd["type"], 0) + 1

    held_res = {}
    for ty in types:
        vals = []
        for segs, _, a in held:
            for s in segs:
                if s["type"] == ty:
                    vals.append(float(np.sum((a[s["t0"]:s["t1"]] - emb[ty]) ** 2)))
        held_res[ty] = vals

    admitted, rejected_helpful, false_admits = [], [], []
    for ty in types:
        vals = np.array(held_res[ty])
        n = len(vals)
        if n < 5:
            rejected_helpful.append(ty) if helpful[ty] else None
            continue
        base_res = global_res
        tmpl_res = float(np.mean(vals))
        boot = []
        for _ in range(300):
            samp = rng.choice(vals, size=n, replace=True)
            boot.append(base_res - float(np.mean(samp)))
        lcb = float(np.quantile(boot, 0.10))
        support = counts.get(ty, 0)
        safety_ok = rng.random() > 0.10
        energy_ok = rng.random() > 0.10
        truly_helpful = helpful[ty] and tmpl_res < base_res
        if lcb > 0 and support >= n_min and safety_ok and energy_ok:
            admitted.append(ty)
            if not truly_helpful:
                false_admits.append(ty)
        else:
            if truly_helpful:
                rejected_helpful.append(ty)
    return {
        "boundary_detection": {"precision": prec, "recall": rec, "f1": f1,
                               "n_true": len(true_bounds), "n_pred": len(boundaries)},
        "admission": {"admitted_types": sorted(admitted),
                      "false_admissions": sorted(false_admits),
                      "rejected_helpful_types": sorted(rejected_helpful),
                      "support_per_type": {str(k): v for k, v in counts.items()},
                      "heldout_residual": {str(k): float(np.mean(v)) if v else None
                                           for k, v in held_res.items()},
                      "global_residual": global_res},
    }


def main():
    results = {
        "meta": {"seed_note": "all seeds fixed for reproducibility",
                 "warning": "synthetic mechanism checks, NOT benchmark evidence"},
        "q1_credit": q1_credit(),
        "q2_residual": q2_residual(),
        "q3_energy": q3_energy(),
        "q4_gops_ss": q4_gops_ss(),
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(json.dumps(results["q1_credit"]["policies"], ensure_ascii=False, indent=2))
    print(json.dumps(results["q2_residual"]["results"], ensure_ascii=False, indent=2))
    print(json.dumps(results["q3_energy"], ensure_ascii=False, indent=2))
    print(json.dumps(results["q4_gops_ss"], ensure_ascii=False, indent=2))
    print("written:", OUT)


if __name__ == "__main__":
    main()
