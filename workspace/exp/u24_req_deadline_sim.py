#!/usr/bin/env python3
"""U24 [toy]: requirement-aware deadline scheduling under communication latency.

SELF-BUILT TOY MODEL. Not the evaluator/dataset/leaderboard. Only the ordering
of policies and the sign of effects are meaningful.

Correct cost semantics: a policy that chooses to VERIFY a completed step must
pay the verification cost even when the step was not undone (the agent cannot
know). This is what makes "verify every step" wasteful and creates room for a
requirement-aware scheduler that spends verification/retry budget on high-weight
steps (the last step carries ~40% of the score in the official scoring_points).

Policies
  one_shot       : attempt each step once, no verify, no retry
  always_verify  : verify every completed step, retry up to R_MAX
  deadline_aware : verify/retry only when marginal expected credit per second
                   >= shadow price = (remaining attainable score)/(remaining time)
                   with a calibration multiplier `gate`.
"""
import json
import math
import random

SEED = 20261215
M_COUNTS = {2: 11, 3: 14, 4: 5, 5: 2}
PI_V = 0.90
MU = 0.18
R_MAX = 2
N_EPISODES = 8000


def sample_task(rng):
    m = rng.choices(list(M_COUNTS), weights=list(M_COUNTS.values()))[0]
    f_last = min(0.6, max(0.25, rng.gauss(0.398, 0.08)))
    rest = (1.0 - f_last) / (m - 1)
    w = [rest] * (m - 1) + [f_last]
    pi0 = [min(0.6, max(0.10, rng.betavariate(3, 6))) for _ in range(m - 1)]
    pi0.append(min(0.5, max(0.05, rng.betavariate(2, 8))))
    dur = [rng.uniform(2.5, 7.5) for _ in range(m)]
    return m, w, pi0, dur


def sample_latency(rng, median):
    return min(2.0, max(0.02, rng.lognormvariate(math.log(median), 0.7)))


def shadow(W_rem, t_rem):
    return W_rem / max(t_rem, 1e-6)


def run_episode(rng, policy, T_cap, L_median, gate=1.0):
    m, w, pi0, dur = sample_task(rng)
    L = sample_latency(rng, L_median)
    tau = [d + L for d in dur]
    c_v = 0.20 + L
    t = 0.0
    credited = [False] * m
    n_verify = n_retry = retry_last = 0

    for i in range(m):
        if t + tau[i] > T_cap:
            break
        W_rem = sum(w[j] * pi0[j] for j in range(i, m))

        # decide verification (paid on every completed attempt, whether undone or not)
        if policy == "always_verify":
            do_verify = True
        elif policy == "deadline_aware":
            do_verify = (w[i] * MU * PI_V / c_v) >= gate * shadow(W_rem, T_cap - t)
        else:
            do_verify = False

        # first attempt
        t += tau[i]
        if rng.random() >= pi0[i]:
            credited[i] = False
            detected = True                     # failure is observable
        else:
            credited[i] = True
            undone = rng.random() < MU
            if do_verify and t + c_v <= T_cap:
                t += c_v
                n_verify += 1
                if undone and rng.random() < PI_V:
                    credited[i] = False
                    detected = True             # detected undo -> retry
                else:
                    detected = False            # verified ok, or silent undo
            else:
                if undone:
                    credited[i] = False
                detected = False

        # retry loop (only after a known failure / detected undo)
        attempts = 0
        while detected and attempts < R_MAX:
            if t + tau[i] > T_cap:
                break
            if policy == "one_shot":
                break
            if policy == "deadline_aware":
                W_rem_r = sum(w[j] * pi0[j] for j in range(i, m))
                gain_r = (w[i] * pi0[i]) / tau[i]
                if gain_r < gate * shadow(W_rem_r, T_cap - t):
                    break
            t += tau[i]
            attempts += 1
            n_retry += 1
            if i == m - 1:
                retry_last += 1
            if rng.random() < pi0[i]:
                credited[i] = True
                detected = False
                break
    score = sum(w[i] for i in range(m) if credited[i])
    return score, t, n_verify, n_retry, retry_last, credited[-1]


def run_config(T_cap, L_median, gate=1.0, n=N_EPISODES):
    out = {"T_cap_s": T_cap, "L_median_s": L_median, "gate": gate, "policies": {}}
    base = None
    for policy in ("one_shot", "always_verify", "deadline_aware"):
        rng = random.Random(SEED + int(T_cap * 10) + int(L_median * 100) + hash(policy) % 997)
        sc, tm, ve, re_, rl, lc = [], [], [], [], [], []
        for _ in range(n):
            s, t, nv, nr, rlast, lastcred = run_episode(rng, policy, T_cap, L_median, gate)
            sc.append(s)
            tm.append(t)
            ve.append(nv)
            re_.append(nr)
            rl.append(rlast)
            lc.append(1.0 if lastcred else 0.0)
        mean = sum(sc) / n
        if base is None:
            base = mean
        out["policies"][policy] = {
            "mean_score": round(mean, 4),
            "gain_rel_vs_one_shot": round((mean - base) / max(base, 1e-9), 4),
            "mean_wall_s": round(sum(tm) / n, 2),
            "mean_verify": round(sum(ve) / n, 2),
            "mean_retry": round(sum(re_) / n, 2),
            "retry_share_on_last": round(sum(rl) / max(sum(re_), 1), 3),
            "last_step_credit_rate": round(sum(lc) / n, 3),
        }
    return out


def main():
    results = {
        "note": "[toy] self-built requirement/deadline simulation; not evaluator/dataset/leaderboard",
        "seed": SEED,
        "params": {"m_counts": M_COUNTS, "pi_v": PI_V, "mu_undo": MU,
                   "R_max": R_MAX, "n_episodes": N_EPISODES,
                   "last_step_weight_mean": 0.398,
                   "verify_cost_s": "0.20 + L"},
        "gate_sweep_T10": [],
        "configs": [],
    }
    # calibrate the shadow-price gate at the tightest deadline
    for gate in (0.5, 0.75, 1.0, 1.5, 2.0):
        results["gate_sweep_T10"].append(run_config(10.0, 0.05, gate=gate))
    for T_cap in (10.0, 16.3, 60.0):
        for L_median in (0.05, 0.30):
            results["configs"].append(run_config(T_cap, L_median, gate=1.0))
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
