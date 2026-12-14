#!/usr/bin/env python3
"""U24 offline checks: (A) benchmark-as-instrument measurement floor on the
public leaderboard table; (B) concurrency/serving capacity + parallel-proposal
consensus mechanism checks.

A is computed from exp/unibot_leaderboard_20261102.json (the cached public
leaderboard table; same 8 generalist / 0 specialist / 32 tasks as U23).
B is a synthetic mechanism check, NOT benchmark evidence.

Run: python exp/u24_conc_usab_sim.py
"""
import json
import math
import os
import random
import statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
LEADER = os.path.join(HERE, "unibot_leaderboard_20261102.json")
OUT = os.path.join(HERE, "u24_conc_usab_results.json")


# ---------------------------------------------------------------- A: ruler
def measurement():
    d = json.load(open(LEADER, encoding="utf-8"))
    tasks = d["tasks"]
    names = [m["model_name"] for m in d["models"]]
    nm, nt = len(names), len(tasks)
    SR = {m["model_name"]: {t["task"]: t["success_rate"] for t in m["task_metrics"]}
          for m in d["models"]}
    SS = {m["model_name"]: {t["task"]: t["step_score"] for t in m["task_metrics"]}
          for m in d["models"]}

    # step score vs success: ratio, rank identity, per-cell proportionality resid
    ratio = {n: st.mean(SS[n][t] / SR[n][t] for t in tasks) for n in names}
    rank_s = sorted(names, key=lambda n: -st.mean(SR[n][t] for t in tasks))
    rank_k = sorted(names, key=lambda n: -st.mean(SS[n][t] for t in tasks))
    # per-model exact fit ss = a*sr (through origin), report max residual
    fit = {}
    for n in names:
        xs = [SR[n][t] for t in tasks]
        ys = [SS[n][t] for t in tasks]
        a = sum(x * y for x, y in zip(xs, ys)) / sum(x * x for x in xs)
        fit[n] = dict(a=round(a, 4),
                      max_abs_resid=round(max(abs(y - a * x) for x, y in zip(xs, ys)), 4))

    # two-way additive decomposition (model / task / residual interaction)
    Y = [[SR[n][t] for t in tasks] for n in names]
    grand = sum(sum(r) for r in Y) / (nm * nt)
    rm = [sum(r) / nt for r in Y]
    cm = [sum(Y[m][t] for m in range(nm)) / nm for t in range(nt)]
    sst = sum((Y[m][t] - grand) ** 2 for m in range(nm) for t in range(nt))
    ssm = nt * sum((v - grand) ** 2 for v in rm)
    sstask = nm * sum((v - grand) ** 2 for v in cm)
    ssr = sst - ssm - sstask

    # paired-difference noise across model pairs (task as unit)
    pair_sd = []
    for i in range(nm):
        for j in range(i + 1, nm):
            diff = [SR[names[i]][t] - SR[names[j]][t] for t in tasks]
            pair_sd.append(st.stdev(diff))
    med_sd = st.median(pair_sd)
    se = med_sd / math.sqrt(nt)
    mde80 = 2.8 * se
    mde95 = 1.96 * se

    # power: paired tasks needed to detect delta at 80% power for a given diff-SD
    def n_needed(delta, sd):
        return math.ceil((2.8 * sd / delta) ** 2)
    power = {f"delta={d}pp": n_needed(d, med_sd) for d in (1.0, 1.5, 2.0, 2.6, 3.5)}
    max_sd_for_32 = 1.5 * math.sqrt(nt) / 2.8

    # bootstrap over tasks: rank-1 probability, top1-top2 gap CI
    rng = random.Random(20261214)
    B = 8000
    first = 0
    gap = []
    allgap = {t: sorted((SR[n][t] for n in names), reverse=True) for t in tasks}
    mean = {n: st.mean(SR[n][t] for t in tasks) for n in names}
    top2 = sorted(names, key=lambda n: -mean[n])[:2]
    for _ in range(B):
        idx = [rng.randrange(nt) for _ in range(nt)]
        mm = {n: st.mean(SR[n][tasks[i]] for i in idx) for n in names}
        if max(mm, key=mm.get) == top2[0]:
            first += 1
        gap.append(mm[top2[0]] - mm[top2[1]])
    gap.sort()

    # per-task winner margin (is the per-task "best teacher" separable?)
    margins = [allgap[t][0] - allgap[t][1] for t in tasks]
    frac = {f"<{x}pp": round(sum(g < x for g in margins) / nt, 3) for x in (1, 2, 3, 5)}
    winner_counts = {n: 0 for n in names}
    for t in tasks:
        best = max(names, key=lambda n: SR[n][t])
        winner_counts[best] += 1

    # pairwise task correlation (are models redundant or complementary?)
    def corr(a, b):
        xa = [SR[a][t] for t in tasks]
        xb = [SR[b][t] for t in tasks]
        ma, mb = st.mean(xa), st.mean(xb)
        sa = math.sqrt(sum((v - ma) ** 2 for v in xa))
        sb = math.sqrt(sum((v - mb) ** 2 for v in xb))
        return sum((u - ma) * (v - mb) for u, v in zip(xa, xb)) / (sa * sb)
    pc = [corr(a, b) for i, a in enumerate(names) for b in names[i + 1:]]

    return dict(
        n_models=nm, n_tasks=nt, n_cells=nm * nt, specialist=len(d.get("specialist", [])),
        step_over_success_ratio={k: round(v, 3) for k, v in ratio.items()},
        rank_identical_success_vs_step=(rank_s == rank_k),
        through_origin_fit=fit,
        variance_decomp_pct=dict(model=round(100 * ssm / sst, 1),
                                 task=round(100 * sstask / sst, 1),
                                 interaction=round(100 * ssr / sst, 1)),
        pairwise_task_corr=dict(mean=round(st.mean(pc), 3),
                                min=round(min(pc), 3), max=round(max(pc), 3)),
        paired_diff_sd_median_pp=round(med_sd, 2),
        mde80_pp=round(mde80, 2), mde95_pp=round(mde95, 2),
        tasks_needed_80pct=[power, f"max diff-SD for delta=1.5pp over 32 tasks: {max_sd_for_32:.2f}pp"],
        rank_stability=dict(p_top1=round(first / B, 3), top2=top2,
                            gap_ci95=[round(gap[int(.025 * B)], 2),
                                      round(gap[int(.975 * B)], 2)]),
        per_task_top1_top2_margin=dict(mean=round(st.mean(margins), 2),
                                       max=round(max(margins), 2), frac=margin_frac(margins, nt)),
        task_winners=winner_counts,
    )


def margin_frac(margins, nt):
    return {f"<{x}pp": round(sum(g < x for g in margins) / nt, 3) for x in (1, 2, 3, 5)}


# ------------------------------------------- B: serving capacity + consensus
def serving_capacity(period_ms=100.0, base_ms=18.0, per_fwd_ms=2.2,
                     batch_cap=8, slo_ms=150.0, port_grid=(1, 2, 4, 8, 12, 16, 24, 32)):
    """Analytic M/D/1-ish: N ports each query every `period_ms`; each query
    costs `steps*k` model forwards. Batching up to batch_cap makes per-forward
    cost amortised by a factor eff(B) = B**0.7 (GPU-like sublinearity).
    Service time L = base + per_fwd*(steps*k)*eff_factor. rho=N*L/period/B_eff.
    p99 ~ L/(1-rho). Synthetic, illustrative only."""
    configs = {
        "native_4x4_steps_k1": (16, 1),
        "distill_2step_k1": (2, 1),
        "distill_1step_k1": (1, 1),
        "distill_1step_k3": (1, 3),
        "distill_2step_k3": (2, 3),
    }
    out = {}
    for name, (steps, k) in configs.items():
        rows = []
        for N in port_grid:
            B = max(1, min(N, batch_cap))
            eff = B ** 0.7                      # forward cost per request / B
            work = steps * k
            L = base_ms + per_fwd_ms * work * eff
            rho = N * L / period_ms / B
            rho = min(rho, 1.5)
            p99 = L / (1 - rho) if rho < 1 else float("inf")
            rows.append(dict(N=N, batch=B, service_ms=round(L, 1), rho=round(rho, 3),
                             p99_ms=(None if p99 == float("inf") else round(p99, 1)),
                             ok=(p99 <= slo_ms)))
        feas = [r["N"] for r in rows if r["ok"]]
        out[name] = dict(steps=steps, k=k,
                         max_ports_slo=(max(feas) if feas else 0),
                         capacity_vs_native=round(((steps * k) ** -1) / (1.0 / 16), 2),
                         rows=rows)
    return dict(period_ms=period_ms, slo_ms=slo_ms, batch_cap=batch_cap,
                note="analytic scaling model; magnitudes illustrative", configs=out)


def consensus(sigma=0.02, eps=0.10, outlier=0.15, K=(1, 2, 3, 5, 9), trials=20000,
              seed=7):
    """Committed action error under 3 selectors when each proposal is
    sigma-noise plus an eps-fraction gross outlier (heavy tail). Scalar proxy;
    medoid in >=1D behaves like a robust centre."""
    rng = random.Random(seed)
    out = {}
    for k in K:
        e_mean, e_med, e_single, out_rate = [], [], [], []
        for _ in range(trials):
            draws = []
            for _ in range(k):
                v = rng.gauss(0, sigma)
                if rng.random() < eps:
                    # gross error: sign-random large jump (stale chunk / bad seed)
                    v += rng.choice((-1, 1)) * outlier * (1 + abs(rng.gauss(0, 0.5)))
                draws.append(v)
            m = sum(draws) / k
            med = st.median(draws)
            e_mean.append(abs(m))
            e_med.append(abs(med))
            e_single.append(abs(draws[0]))
            out_rate.append((abs(m) > 3 * sigma, abs(med) > 3 * sigma))
        out[k] = dict(
            single_mse=round(st.mean(x * x for x in e_single), 6),
            mean_mse=round(st.mean(x * x for x in e_mean), 6),
            medoid_mse=round(st.mean(x * x for x in e_med), 6),
            mean_outlier_rate=round(st.mean(o[0] for o in out_rate), 3),
            medoid_outlier_rate=round(st.mean(o[1] for o in out_rate), 3),
        )
    base = out[1]["single_mse"]
    for k in out:
        out[k]["mean_var_reduction_vs_1"] = round(base / out[k]["mean_mse"], 2) if out[k]["mean_mse"] else None
        out[k]["medoid_var_reduction_vs_1"] = round(base / out[k]["medoid_mse"], 2) if out[k]["medoid_mse"] else None
    return dict(sigma=sigma, eps_contamination=eps, outlier_scale=outlier, results=out)


def main():
    res = {"note": "A from cached public leaderboard table; B synthetic mechanism check",
           "measurement": measurement(),
           "serving_capacity": serving_capacity(),
           "consensus": consensus()}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    print("\nwrote", OUT)


if __name__ == "__main__":
    main()
