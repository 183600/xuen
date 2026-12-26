#!/usr/bin/env python3
"""Toy Monte-Carlo sanity check for FR-DQ-DHAS (illustrative only).

Tests:
 (A) delay-robust fall detection: single-frame stale-frame trigger vs
     delayed-compensated N_fall confirmation (false-fall vs detection latency)
 (B) data-quality gate: unqualified recovery policy risk vs Q_min availability
 (C) recovery ladder: bounded attempts vs unbounded retry
"""
import json
import numpy as np

rng = np.random.default_rng(20261226)

# ---------------- (A) fall detection ----------------
T = 400                      # cycles per episode
tau = 3                      # delay in cycles
N_eps = 4000
roll_limit = 0.45            # rad
h_fall = 0.25
# true roll: stable small noise + transient gusts + occasional true falls
false_single = 0
false_confirmed = 0
true_fall_single_lat = []
true_fall_conf_lat = []
det_single = 0
det_conf = 0
N_cases = N_eps
for ep in range(N_cases):
    is_true_fall = ep % 2 == 0
    roll = np.zeros(T + tau)
    h = np.full(T + tau, 0.55)
    fall_t = T - 80 if is_true_fall else -1
    for t in range(T + tau):
        roll[t] = 0.02 * rng.standard_normal()
        if is_true_fall and t >= fall_t:
            # smooth tip-over over ~12 cycles
            roll[t] += min(1.1, 0.12 * (t - fall_t + 1))
            h[t] -= min(0.35, 0.03 * (t - fall_t + 1))
        elif not is_true_fall and 50 < t < 52:
            # transient gust (stale-frame hazard), recovers by t+5
            roll[t] += 0.55
    # observed = true state delayed by tau cycles + noise
    obs_roll = np.roll(roll, tau) + 0.03 * rng.standard_normal(T + tau)
    obs_h = np.roll(h, tau) + 0.01 * rng.standard_normal(T + tau)
    pred_roll = roll  # ideal delay-compensated predictor for toy

    single_trig = False
    conf_run = 0
    conf_trig_t = None
    first_single_t = None
    first_pred_t = None
    for t in range(T + tau):
        pred_fall = (obs_roll[t] > roll_limit) or (obs_h[t] < h_fall)
        # single-frame detector on raw stale observation, latches
        if pred_fall and not single_trig:
            single_trig = True
            first_single_t = t
        # delay-compensated confirmation
        comp_fall = (pred_roll[t] > roll_limit) or (h[t] < h_fall)
        if comp_fall:
            conf_run += 1
            if conf_run >= 4:
                if conf_trig_t is None:
                    conf_trig_t = t
                break
        else:
            conf_run = 0
    if not is_true_fall and first_single_t is not None:
        false_single += 1
    if not is_true_fall and conf_trig_t is not None and conf_trig_t < T:
        false_confirmed += 1
    if is_true_fall:
        if first_single_t is not None:
            det_single += 1
            true_fall_single_lat.append(max(0, first_single_t - (fall_t - tau)))
        if conf_trig_t is not None:
            det_conf += 1
            true_fall_conf_lat.append(max(0, conf_trig_t - (fall_t - tau)))

# ---------------- (B) data-quality gate ----------------
# synthetic policies with latent true safety (in-distribution) and
# contamination/drift hazard that certificate detects imperfectly.
N_pol = 2000
N_exec = 80
Q_min = 0.70
res = {}
for label, q_policy in [("ungated", "none"), ("strict_Qmin", Q_min)]:
    unsafe_rate_eps = []
    avail = 0
    unsafe = 0
    for p in range(N_pol):
        # true quality/latent safety correlated with data quality
        true_q = rng.uniform(0.3, 1.0)
        q_hat = np.clip(true_q + rng.normal(0, 0.08), 0, 1)
        drift = rng.random() < 0.05
        base_unsafe = (1.0 - true_q) * 0.25
        if drift:
            base_unsafe = min(0.9, base_unsafe + 0.35)
        admitted = True
        if label == "strict_Qmin":
            admitted = (q_hat >= Q_min) and not drift
        if admitted:
            avail += 1
            # success/unsafe over attempts
            unsafe_prob = base_unsafe
            n_u = rng.binomial(N_exec, unsafe_prob)
            unsafe += n_u
    res[label] = {
        "admitted_frac": avail / N_pol,
        "unsafe_per_attempt": unsafe / max(1, avail * N_exec),
    }

# threshold sweep
sweep = []
for qm in [0.3, 0.5, 0.6, 0.7, 0.8, 0.9]:
    avail = unsafe = total = 0
    for p in range(N_pol):
        true_q = rng.uniform(0.3, 1.0)
        q_hat = np.clip(true_q + rng.normal(0, 0.08), 0, 1)
        drift = rng.random() < 0.05
        if q_hat >= qm and not drift:
            avail += 1
            base_unsafe = (1.0 - true_q) * 0.25
            if drift:
                base_unsafe = min(0.9, base_unsafe + 0.35)
            unsafe += rng.binomial(N_exec, base_unsafe)
            total += N_exec
    sweep.append({"Q_min": qm, "admitted_frac": avail / N_pol,
                  "unsafe_per_attempt": unsafe / max(1, total)})

# ---------------- (C) recovery ladder ----------------
# K=3 levels, per-level success prob, bounded vs unbounded retry
K = 3
succ = [0.35, 0.40, 0.30]
cost_per_try = [1.0, 2.0, 3.0]
cap = [1, 2, 2]
N_rec = 5000
bounded_ok = bounded_att = bounded_cost = 0
unb_ok = unb_att = unb_cost = 0
for _ in range(N_rec):
    # bounded ladder
    ok = False
    att = 0
    cost = 0.0
    for k in range(K):
        for _ in range(cap[k]):
            att += 1
            cost += cost_per_try[k]
            if rng.random() < succ[k]:
                ok = True
                break
        if ok:
            break
    bounded_ok += ok
    bounded_att += att
    bounded_cost += cost
    # unbounded flailing: up to 50 tries round-robin
    ok2 = False
    att2 = 0
    cost2 = 0.0
    for attempt in range(50):
        k = attempt % K
        att2 += 1
        cost2 += cost_per_try[k]
        if rng.random() < succ[k]:
            ok2 = True
            break
    unb_ok += ok2
    unb_att += att2
    unb_cost += cost2

out = {
    "fall_detection": {
        "episodes": N_cases,
        "false_fall_single_frame_rate": false_single / (N_cases / 2),
        "false_fall_confirmed_rate": false_confirmed / (N_cases / 2),
        "true_fall_detect_rate_single": det_single / (N_cases / 2),
        "true_fall_detect_rate_confirmed": det_conf / (N_cases / 2),
        "mean_detect_latency_cycles_single": float(np.mean(true_fall_single_lat)) if true_fall_single_lat else None,
        "mean_detect_latency_cycles_confirmed": float(np.mean(true_fall_conf_lat)) if true_fall_conf_lat else None,
    },
    "data_quality_gate": res,
    "qmin_sweep": sweep,
    "recovery_ladder": {
        "bounded": {"success_rate": bounded_ok / N_rec,
                    "mean_attempts": bounded_att / N_rec,
                    "mean_cost": bounded_cost / N_rec},
        "unbounded": {"success_rate": unb_ok / N_rec,
                      "mean_attempts": unb_att / N_rec,
                      "mean_cost": unb_cost / N_rec},
    },
}
print(json.dumps(out, indent=2, ensure_ascii=False))
path = "/home/runner/work/xuen/xuen/workspace/exp/frdq_sim_results.json"
with open(path, "w") as f:
    json.dump(out, f, indent=2, ensure_ascii=False)
