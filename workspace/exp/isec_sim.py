#!/usr/bin/env python3
"""IS-DTSEC-PA toy verification:
1) Belief-inflated gate vs naive gate under estimation noise / overconfidence.
2) NEES / chi-square covariance calibration + conformal rescaling under sensor-model mismatch.
3) Belief uncertainty propagation shrink / empty rate of W_p^{belief}.
Pure stdlib, deterministic seed.
"""
import json
import math
import random
import statistics

random.seed(20261225)

def norm_cdf(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))

# ---------- 1) 1D stance-margin gate ----------
L = 0.12          # support half width
M0 = 0.01         # required static margin
SAFE = L - M0     # true safe boundary on |x|
KAPPA = 2.0       # one-sided ~2.3%
N = 200000
MU, SIG_PROC = 0.06, 0.025  # near-edge stance sway distribution

def run_gate(n, mu, sig_proc, sig_est, reported_sig, kappa=KAPPA, use_robust=True):
    acc = 0
    unsafe_pass = 0
    unsafe_total = 0
    for _ in range(n):
        x_true = random.gauss(mu, sig_proc)
        e = random.gauss(0.0, sig_est)
        x_hat = x_true + e
        true_unsafe = abs(x_true) > SAFE
        if true_unsafe:
            unsafe_total += 1
        if use_robust:
            ok = abs(x_hat) <= SAFE - kappa * reported_sig
        else:
            ok = abs(x_hat) <= SAFE
        if ok:
            acc += 1
            if true_unsafe:
                unsafe_pass += 1
    return {
        "accept_rate": round(acc / n, 4),
        "unsafe_rate": round(unsafe_total / n, 4),
        "unsafe_pass_rate": round(unsafe_pass / n, 4),
        "unsafe_accept_rate": round(unsafe_pass / max(acc, 1), 4),
    }

gate_cases = {}
for sig in [0.005, 0.01, 0.02]:
    gate_cases[f"nominal_sig{sig}"] = {
        "naive": run_gate(N, MU, SIG_PROC, sig, sig, use_robust=False),
        "robust": run_gate(N, MU, SIG_PROC, sig, sig, use_robust=True),
    }
# overconfident: actual estimation noise 0.02 (variance x4), reported 0.01
gate_cases["overconfident_actual0.02_rep0.01"] = {
    "naive": run_gate(N, MU, SIG_PROC, 0.02, 0.01, use_robust=False),
    "robust_uncalibrated": run_gate(N, MU, SIG_PROC, 0.02, 0.01, use_robust=True),
    "robust_Gest_inflated_x4": run_gate(N, MU, SIG_PROC, 0.02, 0.02, use_robust=True),
    "abstain_after_Gest": {"accept_rate": 0.0, "unsafe_pass_rate": 0.0},
}
# degraded actual 0.05, reported 0.01: after calibration/NEES detection -> inflate to 0.02 still overconfident -> f62 abstain
gate_cases["degraded_actual0.05_rep0.01"] = {
    "naive": run_gate(N, MU, SIG_PROC, 0.05, 0.01, use_robust=False),
    "robust_uncalibrated": run_gate(N, MU, SIG_PROC, 0.05, 0.01, use_robust=True),
    "robust_Gest_inflated_x25": run_gate(N, MU, SIG_PROC, 0.05, 0.05, use_robust=True),
    "abstain_after_Gest": {"accept_rate": 0.0, "unsafe_pass_rate": 0.0},
}

# ---------- 2) NEES calibration / conformal rescale ----------
D = 3
CHI2_95_D3 = 7.814727903251179  # scipy-free known value (chi2 df=3, 0.95)

def sample_err_scaled(sig_true, sig_rep, d=D):
    # isotropic for clarity
    z = [random.gauss(0, 1) for _ in range(d)]
    e = [sig_true * zi for zi in z]
    nees = sum((ei / sig_rep) ** 2 for ei in e)
    return nees

def coverage_for(sig_true, sig_rep, n=20000):
    cov = 0
    nees_sum = 0.0
    for _ in range(n):
        m = sample_err_scaled(sig_true, sig_rep)
        nees_sum += m
        if m <= CHI2_95_D3:
            cov += 1
    return round(cov / n, 4), round(nees_sum / n, 3)

def conformal_gamma(sig_true, sig_rep, n_cal=500, alpha=0.05):
    rs = [sample_err_scaled(sig_true, sig_rep) for _ in range(n_cal)]
    rs.sort()
    idx = min(n_cal - 1, int(math.ceil((1 - alpha) * (n_cal + 1))) - 1)
    gamma = rs[idx] / CHI2_95_D3
    return gamma

nees_cases = {}
for label, st, sr in [("calibrated", 0.02, 0.02),
                      ("overconfident_2x", 0.02, 0.01),
                      ("overconfident_4x", 0.02, 0.005),
                      ("conservative_2x", 0.02, 0.04)]:
    cov, mean_nees = coverage_for(st, sr)
    nees_cases[label] = {"coverage_95": cov, "mean_NEES": mean_nees}

# conformal rescaling for overconfident_2x on fresh test set
gamma = conformal_gamma(0.02, 0.01)
cov_rescaled, nees_rescaled = coverage_for(0.02, 0.01 * math.sqrt(gamma))
nees_cases["overconfident_2x_after_conformal"] = {
    "gamma": round(gamma, 3),
    "coverage_95": cov_rescaled,
    "mean_NEES": nees_rescaled,
}

# Isaac Sim sensor-model mismatch: sim-threshold fitted under no drift, real error has bias+scale drift
drift_cases = {}
for label, bias, scale in [("sim_matched", 0.0, 1.0),
                           ("mismatch_bias0.01", 0.01, 1.0),
                           ("mismatch_scale1.5x", 0.0, 1.5),
                           ("mismatch_bias0.01_scale1.5x", 0.01, 1.5)]:
    cov = 0
    n = 20000
    for _ in range(n):
        z = [random.gauss(0, 1) for _ in range(D)]
        e = [bias + scale * 0.02 * zi for zi in z]
        nees = sum((ei / 0.02) ** 2 for ei in e)
        if nees <= CHI2_95_D3:
            cov += 1
    drift_cases[label] = {"coverage_95": round(cov / n, 4)}

# ---------- 3) belief uncertainty propagation / window shrink ----------
KAPPA_W = 1.96
HORIZON = 10          # 10 Hz -> 1 s
SIG0 = 0.01
SEED_N = 20000
w_l = KAPPA_W * SIG0
rng_offset = lambda: random.uniform(0.0, 0.06)

window_cases = {}
for q in [0.0, 1e-4, 5e-4, 1e-3, 2e-3]:
    lengths = []
    empty = 0
    for _ in range(SEED_N):
        r = rng_offset()
        # initial window may tolerate offset r
        last_valid = -1
        for t in range(1, HORIZON + 1):
            sig_t = math.sqrt(SIG0 ** 2 + q * t)
            if r + KAPPA_W * sig_t <= SAFE:
                last_valid = t
        if last_valid < 0:
            empty += 1
            lengths.append(0)
        else:
            lengths.append(last_valid)
    window_cases[f"q={q}"] = {
        "mean_window_steps": round(statistics.mean(lengths), 2),
        "empty_rate": round(empty / SEED_N, 4),
        "p10_window_steps": sorted(lengths)[int(0.1 * SEED_N)],
    }

results = {
    "meta": {
        "support_half_width": L, "margin": M0, "safe_boundary": SAFE,
        "kappa_gate": KAPPA, "kappa_window": KAPPA_W,
        "stance_offset_mean": MU, "stance_sway_sigma": SIG_PROC,
        "trials": N, "seed": 20261225,
    },
    "gate": gate_cases,
    "nees": nees_cases,
    "sim_real_mismatch": drift_cases,
    "window": window_cases,
}
with open("/home/runner/work/xuen/xuen/workspace/exp/isec_results.json", "w") as f:
    json.dump(results, f, indent=2)
print(json.dumps(results, indent=2))
