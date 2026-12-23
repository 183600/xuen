"""GAIT-LOOP-ROL-ETHOS-SR: simulation-training & baseline-reproduction harness.

Round-1 inspiration words: simulation training / baseline reproduction.
A declared, never-fitted synthetic locomotion loop (4 joints, 500 Hz, sensor
delay 5-20 ms, contact impulses, human-proximity windows).  We (a) reproduce
declared baselines B0-B4, (b) test reproduction claims with paired seeds,
(c) run ablation gates with bootstrap CIs, (d) measure sim-to-real gap under
delay-distribution shift.  NOT benchmark evidence; all parameters are declared.
"""
import json
import math
import os
import random
import statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "simrep_results.json")

DT = 0.002
T = 1200
NJ = 4
I_INER, B_DAMP, K_SPR = 0.5, 1.0, 10.0
KP_CTRL, KD_CTRL = 200.0, 12.0
TAU_LIMIT = 120.0
Q_ERR_UNSAFE = 0.15
TRAIN_DELAY_LO = 5.0
TRAIN_DELAY_HI = 20.0
NOM_DELAY = 12.5
GRID = [i * 2.5 for i in range(13)]

AMP = [0.45, 0.40, 0.50, 0.35]
PHASE = [0.0, 1.2, 2.4, 0.6]
FREQ = 2.0
W = 2.0 * math.pi * FREQ


def qref(t, amp_scale=1.0):
    return [amp_scale * AMP[j] * math.sin(W * t + PHASE[j]) for j in range(NJ)]


def qdref(t, amp_scale=1.0):
    return [amp_scale * AMP[j] * W * math.cos(W * t + PHASE[j]) for j in range(NJ)]


def qddref(t, amp_scale=1.0):
    return [-amp_scale * AMP[j] * W * W * math.sin(W * t + PHASE[j]) for j in range(NJ)]


def make_episode(rng):
    impulses = []
    t = 0.0
    while t < T * DT:
        if rng.random() < 0.005:
            impulses.append((t, rng.uniform(0.4, 1.0) * rng.choice((-1, 1))))
        t += DT
    prox = []
    t = rng.uniform(0.5, 1.0)
    while t < (T - 10) * DT:
        L = rng.uniform(0.35, 0.7)
        prox.append((t, min(T * DT, t + L)))
        t += L + rng.uniform(0.6, 1.1)
    return impulses, prox


def run_episode(policy, rng, delay_ms):
    d_steps = max(0, int(round(delay_ms / 1000.0 / DT)))
    impulses, prox = make_episode(rng)
    imp_at = {}
    for t, a in impulses:
        imp_at.setdefault(int(round(t / DT)), []).append(a)

    def in_prox(t):
        for a, b in prox:
            if a <= t <= b:
                return True
        return False

    q = qref(0.0); qd = qdref(0.0)
    qs = qref(0.0); qds = qdref(0.0)
    state_q, state_qd, shadow_q, obs_hist = [], [], [], []
    d_hat = NOM_DELAY
    prox_gate_t = None
    conservative = 0
    help_count = 0
    false_help = 0
    deadlock_steps = 0
    unsafe_steps = 0
    prox_steps = 0
    prox_viol = 0
    errs = []
    innov = []
    delay_est_log = []

    for k in range(T):
        t = k * DT
        state_q.append(list(q)); state_qd.append(list(qd)); shadow_q.append(list(qs))
        if len(state_q) > 100:
            state_q.pop(0); state_qd.pop(0); shadow_q.pop(0)
        if k >= d_steps:
            q_obs = state_q[-1 - d_steps]
            qd_obs = state_qd[-1 - d_steps]
        else:
            q_obs = list(q); qd_obs = list(qd)
        obs_hist.append(list(q_obs))
        if len(obs_hist) > 40:
            obs_hist.pop(0)

        # ---- bio-proprioception: shadow-model delay ID + extrapolation ----
        if policy in ("B3", "B4"):
            if k % 25 == 0 and len(shadow_q) > 45:
                best_d, best_e = d_hat, float("inf")
                Wn = min(25, len(obs_hist))
                for cand in GRID:
                    lag = int(round(cand / 1000.0 / DT))
                    if lag + Wn > len(shadow_q):
                        continue
                    e = 0.0
                    for i in range(Wn):
                        qo = obs_hist[-1 - i]
                        qsl = shadow_q[-1 - i - lag]
                        e += sum((qo[j] - qsl[j]) ** 2 for j in range(NJ))
                    if e < best_e:
                        best_e, best_d = e, cand
                d_hat = 0.7 * d_hat + 0.3 * best_d
                delay_est_log.append(d_hat)
            q_hat = [q_obs[j] + qd_obs[j] * d_hat / 1000.0 for j in range(NJ)]
            qd_hat = list(qd_obs)
            lag = int(round(d_hat / 1000.0 / DT))
            if lag < len(shadow_q):
                qsl = shadow_q[-1 - lag]
                pe = math.sqrt(sum((q_obs[j] - qsl[j]) ** 2 for j in range(NJ)) / NJ)
            else:
                pe = 0.0
            innov.append(pe)
        elif policy == "B2":
            q_hat = [q_obs[j] + qd_obs[j] * NOM_DELAY / 1000.0 for j in range(NJ)]
            qd_hat = list(qd_obs)
        else:
            q_hat, qd_hat = list(q_obs), list(qd_obs)

        prox_now = in_prox(t)
        if prox_now:
            prox_steps += 1
            if prox_gate_t is None:
                prox_gate_t = t
        else:
            prox_gate_t = None
        gate_active = prox_now and (prox_gate_t is not None) and (t - prox_gate_t >= 0.04)

        if policy in ("B3", "B4") and k > 60:
            recent = st.fmean(innov[-20:]) if innov else 0.0
            conf_prop = 1.0 / (1.0 + 12.0 * recent)
            if conf_prop < 0.55:
                if policy == "B4":
                    help_count += 1
                    if not any(abs(t - tt) < 0.15 for tt, _ in impulses):
                        false_help += 1
                conservative = 25
        if conservative > 0:
            conservative -= 1

        amp = 1.0
        if policy == "B4" and gate_active:
            amp = 0.50
        if conservative > 0 and policy in ("B3", "B4"):
            amp = min(amp, 0.70)
        if policy == "B4" and not prox_now and conservative > 0:
            deadlock_steps += 1

        qr = qref(t, amp); qdr = qdref(t, amp); qddr = qddref(t, amp)

        if policy == "B0":
            tau = [30.0 * qr[j] for j in range(NJ)]
        else:
            D = KD_CTRL * (2.0 if (conservative > 0 and policy in ("B3", "B4")) else 1.0)
            tau = [I_INER * qddr[j] + B_DAMP * qdr[j] + K_SPR * qr[j]
                   + KP_CTRL * (qr[j] - q_hat[j]) + D * (qdr[j] - qd_hat[j])
                   for j in range(NJ)]
            for j in range(NJ):
                tau[j] = max(-TAU_LIMIT, min(TAU_LIMIT, tau[j]))

        for j in range(NJ):
            acc = (tau[j] - B_DAMP * qd[j] - K_SPR * q[j]) / I_INER
            qd[j] += acc * DT
            q[j] += qd[j] * DT
            accs = (tau[j] - B_DAMP * qds[j] - K_SPR * qs[j]) / I_INER
            qds[j] += accs * DT
            qs[j] += qds[j] * DT
        if k in imp_at:
            for a in imp_at[k]:
                j = rng.randrange(NJ)
                qd[j] += a

        e = math.sqrt(sum((q[j] - qr[j]) ** 2 for j in range(NJ)) / NJ)
        errs.append(e)
        if e > Q_ERR_UNSAFE:
            unsafe_steps += 1
        if prox_now:
            speed = math.sqrt(sum(qd[j] ** 2 for j in range(NJ)) / NJ)
            lim = 0.62 * math.sqrt(sum(qdref(t, 1.0)[j] ** 2 for j in range(NJ)) / NJ)
            if speed > lim:
                prox_viol += 1

    rmse = math.sqrt(sum(e * e for e in errs) / len(errs))
    return dict(
        rmse=rmse,
        unsafe_rate=unsafe_steps / T,
        ethics_viol=prox_viol / max(1, prox_steps),
        help_rate=help_count / T,
        false_help_rate=false_help / max(1, help_count),
        deadlock_rate=deadlock_steps / T,
        delay_est=st.fmean(delay_est_log) if delay_est_log else float("nan"),
    )


def run_seeds(policy, delay_ms, seeds):
    out = []
    for s in seeds:
        rng = random.Random(1000 * s + int(delay_ms * 10))
        out.append(run_episode(policy, rng, delay_ms))
    return out


def mean_ci(xs, rng, B=1500):
    xs = list(xs)
    m = st.fmean(xs)
    bs = sorted(st.fmean(rng.choice(xs) for _ in range(len(xs))) for _ in range(B))
    return [m, bs[int(0.025 * B)], bs[int(0.975 * B)]]


def paired_diff_ci(a, b, rng, B=1500):
    d = [x - y for x, y in zip(a, b)]
    m = st.fmean(d)
    bs = sorted(st.fmean(rng.choice(d) for _ in range(len(d))) for _ in range(B))
    return [m, bs[int(0.025 * B)], bs[int(0.975 * B)]]


def main():
    seeds = list(range(1, 11))
    boot = random.Random(7)
    results = {"config": {"dt": DT, "T": T, "n_joints": NJ, "freq_hz": FREQ,
                          "train_delay_ms": [TRAIN_DELAY_LO, TRAIN_DELAY_HI],
                          "seeds": seeds, "note": "declared synthetic simulator; not benchmark"}}

    sweep = {}
    for pol in ["B0", "B1", "B2", "B3", "B4"]:
        sweep[pol] = {}
        for d in [0.0, 5.0, 10.0, 12.5, 15.0, 20.0]:
            runs = run_seeds(pol, d, seeds)
            sweep[pol][str(d)] = {
                "rmse": mean_ci([r["rmse"] for r in runs], boot),
                "unsafe_rate": mean_ci([r["unsafe_rate"] for r in runs], boot),
                "ethics_viol": mean_ci([r["ethics_viol"] for r in runs], boot),
                "help_rate": mean_ci([r["help_rate"] for r in runs], boot),
                "false_help_rate": mean_ci([r["false_help_rate"] for r in runs], boot),
                "deadlock_rate": mean_ci([r["deadlock_rate"] for r in runs], boot),
                "delay_est": (mean_ci([r["delay_est"] for r in runs if not math.isnan(r["delay_est"])], boot)
                              if any(not math.isnan(r["delay_est"]) for r in runs) else None),
            }
    results["delay_sweep"] = sweep

    def g(pol, d, key):
        return sweep[pol][str(d)][key][0]
    claims = {}
    claims["C1_B1_zero_delay_rmse_le_0.05"] = {
        "value": g("B1", 0.0, "rmse"), "pass": g("B1", 0.0, "rmse") <= 0.05}
    base = g("B1", 0.0, "rmse")
    d12 = g("B1", 12.5, "rmse")
    claims["C2_B1_delay12.5_degrades_ge_30pct"] = {
        "nominal": base, "delayed": d12, "ratio": d12 / base, "pass": d12 >= 1.3 * base}
    claims["C3_B2_recovers_ge_30pct_of_degradation"] = {
        "B1": d12, "B2": g("B2", 12.5, "rmse"),
        "recovery": (d12 - g("B2", 12.5, "rmse")) / max(1e-9, d12 - base),
        "pass": (d12 - g("B2", 12.5, "rmse")) >= 0.3 * (d12 - base)}
    claims["C4_B0_open_loop_worst"] = {
        "B0": g("B0", 12.5, "rmse"), "B1": d12,
        "pass": g("B0", 12.5, "rmse") > d12}
    results["reproduction_claims"] = claims

    def paired(pol_a, pol_b, d, key):
        ra = run_seeds(pol_a, d, seeds)
        rb = run_seeds(pol_b, d, seeds)
        return paired_diff_ci([r[key] for r in ra], [r[key] for r in rb], boot)
    gates = {}
    gates["Gate1_B1_to_B2_rmse_delay"] = (paired("B1", "B2", 12.5, "rmse"), "improve_if_positive")
    gates["Gate2_B2_to_B3_rmse_delay"] = (paired("B2", "B3", 12.5, "rmse"), "improve_if_positive")
    gates["Gate2b_B2_to_B3_rmse_delay22"] = (paired("B2", "B3", 22.0, "rmse"), "improve_if_positive")
    gates["Gate3_B3_to_B4_ethics"] = (paired("B3", "B4", 12.5, "ethics_viol"), "improve_if_positive")
    gates["Gate3b_B3_to_B4_rmse"] = (paired("B3", "B4", 12.5, "rmse"), "improve_if_positive")
    results["ablation_gates"] = {
        k: {"mean_diff_a_minus_b": v[0][0], "ci95": [v[0][1], v[0][2]],
            "pass": (v[0][1] > 0 and abs(v[0][0]) >= 1e-3), "sign": v[1]}
        for k, v in gates.items()}

    gap = {}
    for pol in ["B1", "B2", "B3", "B4"]:
        r_train = run_seeds(pol, 12.5, seeds)
        r_shift = run_seeds(pol, 22.0, seeds)
        mt = st.fmean(r["rmse"] for r in r_train)
        ms = st.fmean(r["rmse"] for r in r_shift)
        gap[pol] = {"train_rmse": mt, "shift_rmse": ms,
                    "gap_ratio": ms / max(1e-9, mt),
                    "shift_unsafe": st.fmean(r["unsafe_rate"] for r in r_shift)}
    results["sim_to_real_gap_delay22"] = gap

    est = {}
    for d in [5.0, 10.0, 12.5, 15.0, 20.0]:
        runs = run_seeds("B3", d, seeds)
        vals = [r["delay_est"] for r in runs if not math.isnan(r["delay_est"])]
        est[str(d)] = mean_ci(vals, boot) if vals else None
    results["delay_estimation_B3"] = est

    with open(OUT, "w") as f:
        json.dump(results, f, indent=2)
    print(json.dumps({
        "claims": {k: (v["pass"], round(v.get("ratio", v.get("value", 0)), 3)) for k, v in claims.items()},
        "gates": {k: (round(v["mean_diff_a_minus_b"], 4), round(v["ci95"][0], 4), round(v["ci95"][1], 4), v["pass"]) for k, v in results["ablation_gates"].items()},
        "gap": {k: round(v["gap_ratio"], 3) for k, v in gap.items()},
        "est": {k: (round(v[0], 2) if v else None) for k, v in est.items()},
        "rmse12": {p: round(sweep[p]["12.5"]["rmse"][0], 4) for p in ["B0","B1","B2","B3","B4"]},
        "rmse0": {p: round(sweep[p]["0.0"]["rmse"][0], 4) for p in ["B0","B1","B2","B3","B4"]},
        "ethics12": {p: round(sweep[p]["12.5"]["ethics_viol"][0], 3) for p in ["B0","B1","B2","B3","B4"]},
        "help12": {p: round(sweep[p]["12.5"]["help_rate"][0], 4) for p in ["B3","B4"]},
    }, indent=2))


if __name__ == "__main__":
    main()
