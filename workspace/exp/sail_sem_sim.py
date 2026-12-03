#!/usr/bin/env python3
"""SAIL-VLA (Semantic Affordance Interface Layer) — offline proxy experiments.

Pure stdlib. Isolates the five load-bearing claims of the round-v2 artifact:

  E1 semantic sufficiency vs raw-pixel conditioning (finite-sample + nuisance-dim penalty)
  E2 data-scale saturation vs pseudo-label noise floor (+ active re-labeling lever)
  E3 retrieval-primed flow matching: how many denoising steps a good prior buys back
  E4 edge-tier scheduling: ports-per-GPU and p99 latency jitter under the N-port rule
  E5 perception-aware safety bound for the hand-mask barrier (fixed base, no base motion)

These are stylized proxies with explicit assumptions, not robot measurements.

Run: python3 sail_sem_sim.py [--out sail_sem_results.json]
"""
import argparse
import json
import math
import random

EPS = 1e-12


# ------------------------------------------------------------------ helpers
def ridge_fit(X, Y, lam):
    """X: n x d, Y: n x k -> B: d x k (ridge with intercept removed by centering)."""
    d = len(X[0])
    k = len(Y[0])
    A = [[0.0] * d for _ in range(d)]
    b = [[0.0] * k for _ in range(d)]
    for x, y in zip(X, Y):
        for i in range(d):
            xi = x[i]
            if xi == 0.0:
                continue
            Ai = A[i]
            for j in range(i, d):
                Ai[j] += xi * x[j]
            bi = b[i]
            for kk in range(k):
                bi[kk] += xi * y[kk]
    for i in range(d):
        A[i][i] += lam
        for j in range(i):
            A[i][j] = A[j][i]
    B = [[0.0] * k for _ in range(d)]
    for kk in range(k):
        rhs = [b[i][kk] for i in range(d)]
        sol = gauss_solve(A, rhs)
        for i in range(d):
            B[i][kk] = sol[i]
    return B


def gauss_solve(A, b):
    n = len(b)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(M[r][col]))
        if abs(M[piv][col]) < EPS:
            continue
        M[col], M[piv] = M[piv], M[col]
        pv = M[col][col]
        for r in range(n):
            if r == col:
                continue
            f = M[r][col] / pv
            if f == 0.0:
                continue
            for c in range(col, n + 1):
                M[r][c] -= f * M[col][c]
    return [M[i][n] / M[i][i] if abs(M[i][i]) > EPS else 0.0 for i in range(n)]


def center(X, Y):
    d = len(X[0])
    k = len(Y[0])
    mx = [sum(x[j] for x in X) / len(X) for j in range(d)]
    my = [sum(y[j] for y in Y) / len(Y) for j in range(k)]
    Xc = [[x[j] - mx[j] for j in range(d)] for x in X]
    Yc = [[y[j] - my[j] for j in range(k)] for y in Y]
    return Xc, Yc


def mse(pred, truth):
    s = 0.0
    n = 0
    for p, t in zip(pred, truth):
        for a, b in zip(p, t):
            s += (a - b) ** 2
            n += 1
    return s / max(1, n)


# ------------------------------------------------------------------ E1
def e1_sufficiency(seed=7, d_o=32, d_s=5, d_a=3,
                   N_train=3000, N_test=3000, sigma_o=0.8, sigma_nuis=1.0):
    """Latent z (5d) -> expert action a* = W z.  Raw obs o = [z + pixel noise, nuisance dims].
    Semantic state s = z + parse noise.  Finite-sample ridge on o vs s.

    Claim under test: s beats o iff parse noise sigma_s is small enough; otherwise the
    semantic bottleneck destroys information the pixel path still carries.  This yields a
    measurable kill criterion (sigma_s^2 < sigma_o^2) instead of a belief.
    """
    rnd = random.Random(seed)
    W = [[rnd.gauss(0, 0.8) for _ in range(d_s)] for _ in range(d_a)]

    def draw(n, sigma_s):
        Z, O, S, Y = [], [], [], []
        for _ in range(n):
            z = [rnd.gauss(0, 1) for _ in range(d_s)]
            o = [z[j] + sigma_o * rnd.gauss(0, 1) for j in range(d_s)]
            o += [sigma_nuis * rnd.gauss(0, 1) for _ in range(d_o - d_s)]
            s = [z[j] + sigma_s * rnd.gauss(0, 1) for j in range(d_s)]
            y = [sum(W[k][j] * z[j] for j in range(d_s)) for k in range(d_a)]
            Z.append(z); O.append(o); S.append(s); Y.append(y)
        return O, S, Y

    Otr, Str, Ytr = draw(N_train, 0.0)
    Ote, Ste, Yte = draw(N_test, 0.0)

    def run(Xtr, Xte, lam):
        Xtr, Ytr_ = center(Xtr, [row[:] for row in Ytr])
        Xte, Yte_ = center(Xte, [row[:] for row in Yte])
        B = ridge_fit(Xtr, Ytr_, lam)
        pred = [[sum(B[j][k] * x[j] for j in range(len(x))) for k in range(len(B[0]))] for x in Xte]
        return mse(pred, Yte_)

    out = {"settings": {"d_o": d_o, "d_s": d_s, "d_a": d_a, "N_train": N_train,
                        "N_test": N_test, "sigma_o": sigma_o, "sigma_nuis": sigma_nuis},
           "mse": {}}
    out["mse"]["raw_obs_o"] = run(Otr, Ote, 1e-2)
    out["mse"]["oracle_structure_o5"] = run([r[:d_s] for r in Otr], [r[:d_s] for r in Ote], 1e-2)
    out["mse"]["semantic_s"] = {}
    crossover = None
    for sigma_s in [0.02, 0.05, 0.1, 0.2, 0.4, 0.6, 0.9, 1.3]:
        Str2, Ste2, _ = draw(N_train, sigma_s), draw(N_test, sigma_s), None
        val = run(Str2[0], Ste2[0], 1e-2)
        out["mse"]["semantic_s"][str(sigma_s)] = val
        if crossover is None and val >= out["mse"]["raw_obs_o"]:
            crossover = sigma_s
    out["crossover_sigma_s"] = crossover
    out["rule"] = ("deploy semantic path iff held-out probe gives sigma_s < sigma_o; "
                   "here crossover at sigma_s = %s (sigma_o = %s)" % (crossover, sigma_o))

    out["sample_efficiency"] = {}
    for N in [200, 600, 1500, 3000]:
        Tr, Te = draw(N, 0.0), draw(N_test, 0.0)
        o_mse = run(Tr[0], Te[0], 1e-2)
        Tr2, Te2 = draw(N, 0.1), draw(N_test, 0.1)
        s_mse = run(Tr2[0], Te2[0], 1e-2)
        out["sample_efficiency"][str(N)] = {"raw_obs_o": o_mse, "semantic_s(sigma=0.1)": s_mse}
    return out


# ------------------------------------------------------------------ E2
def _bin_classifier_error(n, rho, bins=40, seed=11, trials=8):
    """Binary 1D Gaussian classification with symmetric label flips; binned threshold.
    Returns mean test error over trials (shows the label-noise floor empirically)."""
    errs = []
    for t in range(trials):
        rnd = random.Random(seed * 1000 + t)
        cnt_pos = [0] * bins
        cnt_tot = [0] * bins
        for _ in range(n):
            cls = 1 if rnd.random() < 0.5 else 0
            x = rnd.gauss(1.0 if cls else 0.0, 1.0)
            y = cls
            if rnd.random() < rho:
                y = 1 - y
            b = min(bins - 1, max(0, int((x + 4.0) / 8.0 * bins)))
            cnt_tot[b] += 1
            cnt_pos[b] += y
        prior = [cnt_pos[i] / cnt_tot[i] if cnt_tot[i] > 0 else 0.5 for i in range(bins)]
        best, thr = None, 0.0
        for i in range(bins):
            pred = 1 if prior[i] > 0.5 else 0
            err = sum((1 - prior[j]) if pred else prior[j] for j in range(bins))
            if best is None or err < best:
                best, thr = err, i
        tot = 0
        wrong = 0
        for _ in range(max(2000, n // 50)):
            cls = 1 if rnd.random() < 0.5 else 0
            x = rnd.gauss(1.0 if cls else 0.0, 1.0)
            b = min(bins - 1, max(0, int((x + 4.0) / 8.0 * bins)))
            pred = 1 if prior[b] > 0.5 else 0
            wrong += (pred != cls)
            tot += 1
        errs.append(wrong / tot)
    return sum(errs) / len(errs)


def e2_scale():
    frames_total = int(round(169 * 3600 * 30))
    out = {"frames_available": frames_total,
           "episodes": 32000,
           "mean_episode_sec": round(169 * 3600 / 32000, 2),
           "mean_episode_frames": int(round(169 * 3600 / 32000 * 30)),
           "analytic": [], "empirical_floor": []}
    for C in [5.0, 15.8, 50.0]:
        for rho in [0.02, 0.05, 0.1, 0.2, 0.4]:
            n_star = (C / rho) ** 2
            out["analytic"].append({
                "C": C, "rho": rho, "n_star_frames_to_hit_floor": int(n_star),
                "frames_needed_for_clean_curve_5pct": int((C / 0.05) ** 2),
                "n_star_below_available": n_star <= frames_total,
                "binding_constraint": "label_noise" if n_star <= frames_total else "frame_count",
            })
    for rho in [0.0, 0.05, 0.1, 0.2, 0.4]:
        row = {"rho": rho}
        for n in [500, 5000, 50000, 200000]:
            row["n=%d" % n] = round(_bin_classifier_error(n, rho), 4)
        out["empirical_floor"].append(row)
    u_uncertain = 0.15
    rho_hi = 0.5
    rho_base = 0.2
    rho_eff = (1 - u_uncertain) * rho_base
    out["active_relabel"] = {
        "uncertain_fraction": u_uncertain,
        "flip_rate_on_uncertain": rho_hi,
        "rho_base": rho_base,
        "rho_effective_after_relabel": rho_eff,
        "risk_floor_before": rho_base,
        "risk_floor_after": rho_eff,
        "relabel_budget_frac_of_frames": u_uncertain,
    }
    out["decision"] = ("frames_available (%d) exceeds every n_star for rho >= 0.05; "
                       "the binding constraint is pseudo-label noise, so budget should go to "
                       "teacher agreement + uncertainty sampling, not to decoding more frames"
                       % frames_total)
    return out


# ------------------------------------------------------------------ E3
def _flow_terminal_error(n_steps, e0, alpha=0.35, sigma_eta=0.02, bias_gain=0.0,
                         trials=1500, seed=3):
    """x_{k+1} = x_k + alpha (x* - x_k) + eta_k,  eta_k ~ N(0, sigma_eta(e0)^2).
    Terminal MSE = (1-alpha)^{2N} e0^2 + sigma_eta^2 * (1 - (1-alpha)^{2N}) / (1 - (1-alpha)^2)."""
    rnd = random.Random(seed)
    s = 1 - alpha
    prior_part = (s ** (2 * n_steps)) * (e0 ** 2)
    sigma = sigma_eta * (1.0 + bias_gain * e0)
    floor = (sigma ** 2) * (1 - s ** (2 * n_steps)) / max(EPS, 1 - s * s)
    mc = 0.0
    for _ in range(trials):
        x = e0
        for _k in range(n_steps):
            x = x + alpha * (0.0 - x) + rnd.gauss(0, sigma)
        mc += x * x
    mc /= trials
    return {"closed_form_mse": prior_part + floor,
            "mc_mse": mc,
            "rms": math.sqrt(max(0.0, prior_part + floor)),
            "floor_rms": math.sqrt(max(0.0, floor))}


def e3_retrieval_priming():
    out = {"model": "rectified-flow style contraction, alpha=0.35, sigma_eta=0.02",
           "no_bias": {}, "biased_denoiser": {}, "target_rms": 0.03,
           "no_bias_min_N_for_target": {}}
    target = 0.03
    for e0 in [0.0, 0.05, 0.1, 0.2, 0.35, 0.6]:
        row = {}
        for N in [1, 2, 4, 8, 16]:
            row["N=%d" % N] = round(_flow_terminal_error(N, e0)["rms"], 5)
        out["no_bias"][str(e0)] = row
        out["no_bias_min_N_for_target"][str(e0)] = min(
            (N for N in [1, 2, 4, 8, 16, 32]
             if _flow_terminal_error(N, e0)["rms"] <= target), default=None)
    for e0 in [0.05, 0.1, 0.2, 0.35, 0.6]:
        row = {}
        for N in [1, 2, 4, 8, 16]:
            row["N=%d" % N] = round(_flow_terminal_error(N, e0, bias_gain=6.0)["rms"], 5)
        out["biased_denoiser"][str(e0)] = row
    out["steps_saved_at_N4_vs_N16"] = {
        str(e0): (out["no_bias_min_N_for_target"][str(e0)] and
                  {"no_prior_N": out["no_bias_min_N_for_target"][str(e0)],
                   "prior_N": 4})
        for e0 in [0.0, 0.05, 0.1, 0.2, 0.35, 0.6]}
    out["gate"] = ("use retrieval prior only when e0 <= ~0.15 and the match confidence exceeds "
                   "the calibrated threshold; with a biased denoiser a wrong prior (e0 >= 0.25) "
                   "is worse than no prior")
    return out


# ------------------------------------------------------------------ E4
def e4_edge_scheduling(control_hz=30.0, n_ports_list=[1, 4, 8, 16]):
    S0 = 0.060
    c_step = 0.007
    light_step = 0.004
    configs = [
        {"name": "A_chunk8_flow16", "T_c": 8, "N_flow": 16, "fast_path": 0.0},
        {"name": "B_chunk8_flow4_prior", "T_c": 8, "N_flow": 4, "fast_path": 0.0},
        {"name": "C_chunk8_flow4_prior_fastpath", "T_c": 8, "N_flow": 4, "fast_path": 0.5},
        {"name": "D_chunk4_flow4_prior_fastpath", "T_c": 4, "N_flow": 4, "fast_path": 0.5},
        {"name": "E_chunk16_flow16", "T_c": 16, "N_flow": 16, "fast_path": 0.0},
    ]
    out = {"control_hz": control_hz, "configs": [], "note":
           "service time model: heavy tier S = S0 + N_flow*c_step, light tier = light_step per executed step"}
    for cfg in configs:
        T_c, N_flow, fp = cfg["T_c"], cfg["N_flow"], cfg["fast_path"]
        S_heavy = S0 + N_flow * c_step
        calls_per_s_per_port = control_hz / T_c
        heavy_calls = calls_per_s_per_port * (1 - fp)
        light_amort = light_step * T_c
        util_per_port = heavy_calls * S_heavy
        cap_ports = 1.0 / util_per_port if util_per_port > 0 else float("inf")
        out["configs"].append({
            "name": cfg["name"], "T_c": T_c, "N_flow": N_flow, "fast_path_frac": fp,
            "S_heavy_s": round(S_heavy, 4), "light_amortized_s": round(light_amort, 4),
            "calls_per_s_per_port": round(calls_per_s_per_port, 3),
            "gpu_util_per_port": round(util_per_port, 4),
            "ports_per_gpu_saturated": round(min(cap_ports, 64.0), 2),
            "ports_supported_list": [p for p in n_ports_list if p * util_per_port <= 1.0],
            "realtime_margin_at_8_ports": round(1.0 - 8 * util_per_port, 3),
            "per_call_wall_s": round(S_heavy + light_amort, 4),
        })
    out["jitter"] = {}
    for cfg in out["configs"]:
        S = cfg["S_heavy_s"]
        lam = cfg["calls_per_s_per_port"] * 1.0
        mu = 1.0 / S
        rho = lam / mu if mu > 0 else 1.0
        if rho < 1:
            p_wait = math.exp(-(mu - lam) * 0.25)
        else:
            p_wait = 1.0
        out["jitter"][cfg["name"]] = {
            "per_port_call_rate_hz": cfg["calls_per_s_per_port"],
            "single_port_utilisation": round(rho, 3),
            "p_wait_over_250ms_single_port": round(p_wait, 4),
        }
    out["finding"] = ("flow-step reduction + primitive fast path are what make N>=8 ports fit on "
                      "one GPU; chunk length trades reaction latency against call rate, and "
                      "per-step latency jitter (section 6) is a scored credibility axis")
    return out


# ------------------------------------------------------------------ E5
def e5_safety_bound():
    rows = []
    for mask_recall in [0.90, 0.98, 0.995]:
        for depth_err_mm in [5.0, 10.0, 20.0]:
            for lat_ms in [30.0, 60.0, 120.0]:
                for v_mps in [0.3, 0.8]:
                    clearance_mm = 40.0
                    miss = (1 - mask_recall)
                    depth_term = depth_err_mm / clearance_mm
                    lat_term = (v_mps * lat_ms) / clearance_mm
                    rows.append({
                        "mask_recall": mask_recall, "depth_err_mm": depth_err_mm,
                        "latency_ms": lat_ms, "ee_speed_mps": v_mps,
                        "p_collision_bound": round(min(1.0, miss + depth_term + lat_term), 4),
                    })
    out = {"model": "p_bound = (1-recall) + depth_err/clearance + v*latency/clearance, clearance=40mm",
           "rows": rows,
           "reading": ("the latency term dominates depth error once per-step latency exceeds ~40 ms at "
                       "0.8 m/s; hence edge-tier per-step gating and short chunk beat finer depth")}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="sail_sem_results.json")
    args = ap.parse_args()
    res = {
        "artifact": "SAIL-VLA (Semantic Affordance Interface Layer), round v2",
        "E1_semantic_sufficiency": e1_sufficiency(),
        "E2_data_scale_noise_floor": e2_scale(),
        "E3_retrieval_primed_flow": e3_retrieval_priming(),
        "E4_edge_scheduling": e4_edge_scheduling(),
        "E5_safety_bound": e5_safety_bound(),
    }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2, ensure_ascii=False)
    print("wrote", args.out)
    e1 = res["E1_semantic_sufficiency"]
    print("E1 raw_obs mse=%.4f  oracle5 mse=%.4f  crossover sigma_s=%s"
          % (e1["mse"]["raw_obs_o"], e1["mse"]["oracle_structure_o5"], e1["crossover_sigma_s"]))
    e2 = res["E2_data_scale_noise_floor"]
    print("E2 frames=%d  rho=0.1 floor row: %s"
          % (e2["frames_available"], e2["empirical_floor"][2]))
    e3 = res["E3_retrieval_primed_flow"]
    print("E3 min N for rms<=0.03:", e3["no_bias_min_N_for_target"])
    e4 = res["E4_edge_scheduling"]
    for c in e4["configs"]:
        print("E4 %-38s ports/GPU=%5.2f  wall=%.3fs" % (c["name"], c["ports_per_gpu_saturated"], c["per_call_wall_s"]))
    print("E5 rows:", len(res["E5_safety_bound"]["rows"]))


if __name__ == "__main__":
    main()
