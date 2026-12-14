#!/usr/bin/env python3
"""U23 [toy] simulation: communication-latency aware chunking + multi-port portfolio.

SELF-BUILT TOY MODEL. It does not touch the real evaluator, dataset, or
leaderboard. It only checks that the mechanisms proposed for U22 behave as
the derivations claim. Every number is [toy].

A. chunked PD control of a second-order plant under delay L (in control steps).
   Controller gain is detuned with the *effective* delay D = L + (K-1)/2.
   Wall-clock to settle = settle_steps * DT * (1 + L/K): a large delay makes
   each executed step cost a latency tax L/K; a large chunk K amortises it but
   increases D and settling time. We report the K* that minimises wall-clock.
B. action-statistics discontinuity when K changes: hard vs blended switch.
C. multi-port compute allocation under a per-port p99 latency contract:
   equal vs score-weighted water-filling (with an abandon-low-value option).
D. shared compute pool vs reserved slots: p99-p50 jitter as ports grow.
Run: python exp/u23_latency_portfolio_sim.py > exp/u23_latency_portfolio_results.json
"""
import json
import math
import random

DT = 1.0 / 30.0
SEED = 20261214


# ---------------------------------------------------------------- part A
def settle(K, L, w0=6.0, cd=0.6, zeta=0.9, horizon=900, x0=1.0,
           tol=0.05, vtol=0.2, blow=3.0):
    D = L + (K - 1) / 2.0
    wn = w0 / (1.0 + cd * D)
    kp, kd = wn * wn, 2.0 * zeta * wn
    x, v = x0, 0.0
    xh = [x0] * (L + 1)
    vh = [0.0] * (L + 1)
    t = 0
    while t < horizon:
        u = 0.0 if t < L else (-kp * xh[t - L] - kd * vh[t - L])
        for _ in range(K):
            v += DT * u
            x += DT * v
            xh.append(x)
            vh.append(v)
            t += 1
            if abs(x) > blow:
                return None
            if abs(x) < tol and abs(v) < vtol:
                return t
            if t >= horizon:
                break
    return None


def wall_steps(K, L, horizon_steps, t_cap_s):
    n = settle(K, L)
    if n is None:
        return None
    wall = n * (1.0 + L / K)          # in control-step units
    return {"settle": n, "wall_steps": round(wall, 1),
            "wall_s": round(wall * DT, 3),
            "ok_6s": int(wall * DT <= 6.0), "ok_10s": int(wall * DT <= 10.0)}


def eval_A():
    out = {"calibration": {}, "optimal_K": {}, "heavytail": {}}
    for L in (0, 3, 6, 10, 16, 24):
        row = {}
        for K in (1, 2, 4, 8, 16, 32):
            r = wall_steps(K, L, None, None)
            row[K] = r
        out["calibration"][L] = row
        best = min((r["wall_steps"], K) for K, r in row.items() if r)
        out["optimal_K"][L] = {"K": best[1], "wall_s": row[best[1]]["wall_s"]}
    # heavy-tailed measured latency: fixed K=8 vs delay-adaptive table
    rng = random.Random(SEED)
    T_CAP = 6.0
    fixed = {"ok": 0, "n": 0, "fail": 0}
    adaptive = {"ok": 0, "n": 0, "fail": 0, "Ks": {}}
    lat = []
    for _ in range(1200):
        L = int(max(0, min(24, round(rng.lognormvariate(math.log(4.0), 0.8)))))
        lat.append(L)
        rf = wall_steps(8, L, None, T_CAP)
        fixed["n"] += 1
        if rf and rf["wall_s"] <= T_CAP:
            fixed["ok"] += 1
        else:
            fixed["fail"] += 1
        # pick K with best wall time (the controller may measure L)
        cand = [(wall_steps(K, L, None, T_CAP), K) for K in (1, 2, 4, 8, 16, 32)]
        cand = [(r["wall_steps"], K, r) for r, K in cand if r]
        if not cand:
            adaptive["fail"] += 1
            adaptive["n"] += 1
            continue
        _, Kbest, rbest = min(cand)
        adaptive["n"] += 1
        adaptive["Ks"][Kbest] = adaptive["Ks"].get(Kbest, 0) + 1
        if rbest["wall_s"] <= T_CAP:
            adaptive["ok"] += 1
        else:
            adaptive["fail"] += 1
    lat.sort()
    out["heavytail"] = {
        "L_median": lat[len(lat) // 2], "L_p99": lat[int(0.99 * len(lat)) - 1],
        "T_cap_s": T_CAP,
        "fixed_K8_success": round(fixed["ok"] / fixed["n"], 3),
        "adaptive_success": round(adaptive["ok"] / adaptive["n"], 3),
        "adaptive_K_hist": adaptive["Ks"],
    }
    return out


# ---------------------------------------------------------------- part B
def eval_B():
    """Returned-velocity discontinuity when K changes between blocks.
    Reference stream (stationary policy) sets mu+3sd; anomaly if jump > thr."""
    rng = random.Random(SEED + 1)
    ref = []
    for _ in range(4000):
        v = rng.gauss(0.0, 0.4)
        d = rng.gauss(0.0, 0.05)
        ref.append(abs(v + d - v))
        ref.append(abs(d))
    mu = sum(ref) / len(ref)
    sd = (sum((r - mu) ** 2 for r in ref) / len(ref)) ** 0.5
    thr = mu + 3.0 * sd

    def switch(hard, n=4000):
        anom = 0
        for _ in range(n):
            v_old = rng.gauss(0.0, 0.4)
            v_new = -v_old * rng.uniform(0.2, 1.2)
            jump = abs(v_new - v_old) if hard else abs(v_new - v_old) / 3.0
            if jump > thr:
                anom += 1
        return anom / n
    return {"thr": round(thr, 4),
            "hard_switch_anom_rate": round(switch(True), 3),
            "blended_switch_anom_rate": round(switch(False), 3)}


# ---------------------------------------------------------------- part C
def eval_C():
    rng = random.Random(SEED + 2)
    weights = [1.0, 0.9, 0.7, 0.5, 0.35, 0.25, 0.2, 0.15]
    P = len(weights)
    B = 12.0                     # scarce total compute -> some ports cannot be served
    gamma = 1.3
    unit = 0.08
    L_MAX = 0.20
    share_min = unit * math.log(100.0) / L_MAX   # p99(Exp) <= L_MAX
    blocks = 1500

    def util(s):
        return 1.0 - math.exp(-gamma * s)

    def p99_val(share):
        vals = sorted(rng.expovariate(share) * unit for _ in range(blocks))
        return vals[int(0.99 * len(vals)) - 1]

    def score(shares):
        tot = 0.0
        for w, s in zip(weights, shares):
            if s <= 0:
                continue
            pv = p99_val(s)
            safe = 1.0 if pv <= L_MAX else max(0.0, 1.0 - (pv - L_MAX) / L_MAX)
            tot += w * util(s) * safe
        return tot

    def waterfill(Btot, wsub, smin):
        def total(mu):
            return sum(max(smin, (math.log(w * gamma) - math.log(mu)) / gamma)
                       for w in wsub)
        lo, hi = 1e-6, 1e9
        for _ in range(300):
            mid = math.sqrt(lo * hi)
            if total(mid) > Btot:
                lo = mid
            else:
                hi = mid
        mu = math.sqrt(lo * hi)
        return [max(smin, (math.log(w * gamma) - math.log(mu)) / gamma)
                for w in wsub]

    equal = [B / P] * P
    best = (-1.0, None, None, None)
    for k in range(1, P + 1):
        if k * share_min > B:
            break
        sub = sorted(range(P), key=lambda i: -weights[i])[:k]
        sh = waterfill(B, [weights[i] for i in sub], share_min)
        full = [0.0] * P
        for i, s in zip(sub, sh):
            full[i] = s
        sc = score(full)
        if sc > best[0]:
            best = (sc, full, sub, k)
    eq_s = score(equal)
    return {
        "weights": weights, "B": B, "L_max_s": L_MAX,
        "share_min_for_p99": round(share_min, 3),
        "equal_all_served": {"shares": [round(x, 3) for x in equal],
                             "score": round(eq_s, 3),
                             "p99_at_equal": round(p99_val(B / P), 3)},
        "serve_best_subset": {"k_served": best[3],
                              "served_ports": best[2],
                              "shares": [round(x, 3) for x in best[1]],
                              "score": round(best[0], 3),
                              "gain_rel": round((best[0] - eq_s) / max(eq_s, 1e-9), 4)},
    }


# ---------------------------------------------------------------- part D
def eval_D():
    rng = random.Random(SEED + 3)
    out = {}
    for P in (2, 4, 8, 16):
        shared, reserved = [], []
        for _ in range(6000):
            d = [rng.expovariate(1.0) for _ in range(P)]
            order = list(range(P))
            rng.shuffle(order)
            acc = 0.0
            wait = {}
            for i in order:
                wait[i] = acc
                acc += d[i]
            shared.append(max(wait[i] + d[i] for i in range(P)) * 0.08)
            reserved.append((1.0 + 0.10 * rng.random()) * 0.08)

        def stats(a):
            a = sorted(a)
            p50 = a[len(a) // 2]
            p99 = a[int(0.99 * len(a)) - 1]
            return {"p50": round(p50, 4), "p99": round(p99, 4),
                    "jitter": round(p99 - p50, 4)}
        out[P] = {"shared_pool": stats(shared),
                  "reserved_slot": stats(reserved)}
    return out


if __name__ == "__main__":
    res = {
        "note": "[toy] self-built; not the evaluator/dataset/leaderboard",
        "seed": SEED, "DT_s": DT,
        "A_chunking": eval_A(),
        "B_action_stats": eval_B(),
        "C_portfolio": eval_C(),
        "D_jitter": eval_D(),
    }
    print(json.dumps(res, indent=2, ensure_ascii=False))
