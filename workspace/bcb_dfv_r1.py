#!/usr/bin/env python3
"""BCB-DFV (Round 1): Behavior-Cloning x Evaluation-Benchmark DFV.

Inspiration words: behavior cloning (行为克隆) + evaluation benchmark (评测基准).

Adds three modules on top of DFV-R/DFV-SR:
  1. FrozenBenchmark: pre-registered stratified closed-loop benchmark with
     fixed weights, frozen seeds, per-stratum Wilson intervals and a
     weighted+tail confidence lower bound (LCB) gate.
  2. ShiftAwareBCFlow: behavior-cloning loss with covariate-shift coverage
     tracking, flow-matching anchor regularization and failure-stratified
     DAgger-style active data acquisition on DEV seeds only.
  3. BenchmarkAudit: shadow-test split, selection-bias / winner's-curse
     simulation, contamination audit and benchmark-to-deployment gap.

All computations are deterministic proxies (pure stdlib). Run:
  python3 bcb_dfv_r1.py --mode all --seed 20261230
"""
from __future__ import annotations

import argparse
import math
import random
from typing import Dict, List, Tuple

SEED = 20261230
Z95 = 1.959963984540054

# name, weight, covariate-shift severity rho, horizon T, difficulty A,
# tail flag, per-stratum gate target tau
STRATA: List[Tuple[str, float, float, int, float, bool, float]] = [
    ("nominal_short",     0.20, 0.20,  6, 0.55, False, 0.90),
    ("nominal_long",      0.15, 0.30, 10, 0.68, False, 0.88),
    ("dynamic_obstacle",  0.15, 0.45, 10, 0.80, False, 0.86),
    ("occlusion",         0.12, 0.58, 12, 0.90, False, 0.84),
    ("deformable",        0.10, 0.68, 12, 0.98, False, 0.82),
    ("cross_embodiment",  0.12, 0.82, 12, 1.06, True,  0.79),
    ("tail_semantic",     0.10, 0.92, 14, 1.12, True,  0.76),
    ("contact_rich",      0.06, 1.02, 14, 1.20, True,  0.73),
]
S = len(STRATA)
WEIGHTS = [s[1] for s in STRATA]
RHOS = [s[2] for s in STRATA]
HORIZONS = [s[3] for s in STRATA]
AS = [s[4] for s in STRATA]
IS_TAIL = [s[5] for s in STRATA]
TAUS = [s[6] for s in STRATA]
TAIL_IDX = [i for i, t in enumerate(IS_TAIL) if t]
TAIL_W = sum(WEIGHTS[i] for i in TAIL_IDX)
BENCH_W = 0.75  # 0.75 weighted success + 0.25 tail-weighted success


def bench_coeffs() -> List[float]:
    c = [BENCH_W * w for w in WEIGHTS]
    for i in TAIL_IDX:
        c[i] += (1.0 - BENCH_W) * WEIGHTS[i] / TAIL_W
    return c


COEFF = bench_coeffs()


# ---------------------------------------------------------------------------
# BC error / closed-loop success proxy model
# ---------------------------------------------------------------------------
def per_step_errors(n: List[int], on: List[int], a_mult: float = 1.0,
                    kappa: float = 0.12, alpha: float = 0.70,
                    n0: float = 40.0, eps_min: float = 0.003,
                    c_shift: float = 1.80, beta_on: float = 0.035) -> List[float]:
    """Effective per-step BC error per stratum.

    n_s   : total demos in stratum s (expert + corrective)
    on_s  : on-policy corrective (DAgger) demos in stratum s
    kappa : cross-stratum transfer factor from the shared DFV trunk
    beta_on: coverage decay of the covariate-shift multiplier
    """
    total = sum(n)
    errs = []
    for i in range(S):
        eff = n[i] + kappa * max(0, total - n[i]) + n0
        base = eps_min + a_mult * AS[i] / (eff ** alpha)
        shift = 1.0 + c_shift * RHOS[i] / (1.0 + beta_on * on[i])
        errs.append(base * shift)
    return errs


def success_from_errors(errs: List[float]) -> List[float]:
    return [max(0.02, min(0.995, math.exp(-HORIZONS[i] * errs[i])))
            for i in range(S)]


def offline_mse(n: List[int], a_mult: float = 1.0) -> float:
    """Action MSE on the expert state distribution (no covariate shift)."""
    total = sum(n)
    total_mse = 0.0
    for i in range(S):
        eff = n[i] + 0.12 * max(0, total - n[i]) + 40.0
        base = 0.003 + a_mult * AS[i] / (eff ** 0.70)
        total_mse += WEIGHTS[i] * base
    return total_mse


def weighted(p: List[float]) -> float:
    return sum(w * x for w, x in zip(WEIGHTS, p))


def tail_weighted(p: List[float]) -> float:
    return sum(WEIGHTS[i] * p[i] for i in TAIL_IDX) / TAIL_W


def bench_score(p: List[float]) -> float:
    return sum(c * x for c, x in zip(COEFF, p))


# ---------------------------------------------------------------------------
# 1. Frozen stratified benchmark + confidence bounds + allocation
# ---------------------------------------------------------------------------
def wilson(k: int, n: int, z: float = Z95) -> Tuple[float, float]:
    if n == 0:
        return 0.0, 1.0
    p = k / n
    den = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, centre - half), min(1.0, centre + half)


def stratified_ci(phat: List[float], n: List[int],
                  coeff: List[float] | None = None
                  ) -> Tuple[float, float, float, float]:
    if coeff is None:
        coeff = COEFF
    est = sum(c * p for c, p in zip(coeff, phat))
    var = sum((c * c) * p * (1.0 - p) / max(ns, 1)
              for c, p, ns in zip(coeff, phat, n))
    se = math.sqrt(max(var, 1e-12))
    return est, max(0.0, est - Z95 * se), min(1.0, est + Z95 * se), se


def tail_ci(phat: List[float], n: List[int]
            ) -> Tuple[float, float, float, float]:
    coeff = [WEIGHTS[i] / TAIL_W if i in TAIL_IDX else 0.0
             for i in range(S)]
    return stratified_ci(phat, n, coeff)


def binom_count(n: int, p: float, rng: random.Random) -> int:
    return sum(1 for _ in range(n) if rng.random() < p)


def neyman_alloc(N: int, true_p: List[float], seed: int = SEED) -> List[int]:
    rng = random.Random(seed)
    pilot = 40
    n = [pilot] * S
    p_hat = []
    for s in range(S):
        k = binom_count(pilot, true_p[s], rng)
        p_hat.append((k + 1.0) / (pilot + 2.0))
    var = [w * math.sqrt(max(p * (1.0 - p), 1e-4))
           for w, p in zip(WEIGHTS, p_hat)]
    tot = sum(var)
    rem = N - sum(n)
    for s in range(S):
        n[s] += int(round(rem * var[s] / tot))
    while sum(n) < N:
        n[max(range(S), key=lambda i: var[i])] += 1
    while sum(n) > N:
        s = max(range(S), key=lambda i: n[i])
        n[s] -= 1
    return n


def active_alloc(N: int, true_p: List[float], seed: int = SEED) -> List[int]:
    """Sequential Neyman allocation for the fixed benchmark contrast."""
    rng = random.Random(seed)
    n = [0] * S
    k = [0] * S
    for s in range(S):
        n[s] = 1
        k[s] = 1 if rng.random() < true_p[s] else 0
    for _ in range(N - S):
        best_s, best_gain = 0, -1.0
        for s in range(S):
            phat = (k[s] + 1.0) / (n[s] + 2.0)
            gain = (COEFF[s] ** 2) * phat * (1.0 - phat) / (
                n[s] * (n[s] + 1.0))
            if gain > best_gain:
                best_gain, best_s = gain, s
        n[best_s] += 1
        if rng.random() < true_p[best_s]:
            k[best_s] += 1
    return n


def eval_allocation(strategy: str, N: int, true_p: List[float],
                    reps: int = 200, seed: int = SEED) -> Dict[str, float]:
    rng = random.Random(seed)
    true_b = bench_score(true_p)
    errs, widths, covers = [], [], []
    for r in range(reps):
        if strategy == "uniform":
            n = [N // S] * S
        elif strategy == "proportional":
            n = [max(1, int(round(N * w))) for w in WEIGHTS]
            while sum(n) < N:
                n[WEIGHTS.index(max(WEIGHTS))] += 1
            while sum(n) > N:
                n[n.index(max(n))] -= 1
        elif strategy == "neyman":
            n = neyman_alloc(N, true_p, seed=seed + 17 * r)
        elif strategy == "active":
            n = active_alloc(N, true_p, seed=seed + 31 * r)
        else:
            raise ValueError(strategy)
        phat = []
        for s in range(S):
            k = binom_count(n[s], true_p[s], rng)
            phat.append(k / n[s] if n[s] else 0.0)
        est, lo, hi, _ = stratified_ci(phat, n)
        errs.append(abs(est - true_b))
        widths.append(hi - lo)
        covers.append(1.0 if lo <= true_b <= hi else 0.0)
    return dict(strategy=strategy,
                mean_abs_err=sum(errs) / reps,
                mean_width=sum(widths) / reps,
                coverage=sum(covers) / reps)


def required_samples(se_target: float, true_p: List[float]) -> Dict[str, float]:
    var_u = S * sum((c * c) * p * (1.0 - p)
                    for c, p in zip(COEFF, true_p))
    var_p = sum((c * c) * p * (1.0 - p) / w
                for c, p, w in zip(COEFF, true_p, WEIGHTS))
    var_n = (sum(abs(c) * math.sqrt(p * (1.0 - p))
                 for c, p in zip(COEFF, true_p))) ** 2
    return dict(uniform=var_u / se_target ** 2,
                proportional=var_p / se_target ** 2,
                neyman=var_n / se_target ** 2)


# ---------------------------------------------------------------------------
# 2. Shift-aware BC + failure-stratified DAgger data loop
# ---------------------------------------------------------------------------
def allocate_uniform(budget: int) -> List[int]:
    base, rem = divmod(budget, S)
    return [base + (1 if i < rem else 0) for i in range(S)]


def allocate_failure_stratified(n: List[int], on: List[int],
                                budget: int, a_mult: float,
                                n_dev: int = 50,
                                seed: int = SEED) -> List[int]:
    """Use DEV-seed benchmark outcomes (never official test seeds)."""
    rng = random.Random(seed)
    true_p = success_from_errors(per_step_errors(n, on, a_mult))
    priority = []
    for s in range(S):
        k = binom_count(n_dev, true_p[s], rng)
        phat = k / n_dev
        lo, hi = wilson(k, n_dev)
        deficit = max(0.0, TAUS[s] - lo)
        se = (hi - lo) / (2.0 * Z95)
        # exploration term keeps tail strata from starvation
        priority.append(COEFF[s] * (deficit + 0.35 * se + 0.008))
    tot = sum(priority)
    raw = [budget * p / tot for p in priority]
    alloc = [max(1, int(math.floor(x))) for x in raw]
    while sum(alloc) < budget:
        need = [raw[i] - alloc[i] for i in range(S)]
        alloc[max(range(S), key=lambda i: need[i])] += 1
    while sum(alloc) > budget:
        s = max(range(S), key=lambda i: alloc[i])
        if alloc[s] > 1:
            alloc[s] -= 1
        else:
            break
    return alloc


def run_data_loop(strategy: str, rounds: int = 8, budget: int = 200,
                  a_mult: float = 0.90, seed: int = SEED
                  ) -> Tuple[List[int], List[int], List[Dict[str, float]]]:
    n = [0] * S
    on = [0] * S
    history: List[Dict[str, float]] = []
    for r in range(rounds):
        if strategy == "offline_bc":
            alloc = allocate_uniform(budget)
            for s in range(S):
                n[s] += alloc[s]  # expert-distribution only, no on-policy data
        elif strategy == "uniform_dagger":
            alloc = allocate_uniform(budget)
            for s in range(S):
                n[s] += alloc[s]
                on[s] += alloc[s]
        elif strategy == "active_bcb":
            alloc = allocate_failure_stratified(
                n, on, budget, a_mult, seed=seed + 101 * r)
            for s in range(S):
                n[s] += alloc[s]
                on[s] += alloc[s]
        else:
            raise ValueError(strategy)
        p = success_from_errors(per_step_errors(n, on, a_mult=a_mult))
        history.append(dict(
            round=r + 1,
            weighted=weighted(p),
            tail=tail_weighted(p),
            bench=bench_score(p),
            offline_mse=offline_mse(n, a_mult=a_mult),
            alloc=";".join(str(x) for x in alloc),
        ))
    return n, on, history


def evaluate_policy(n: List[int], on: List[int], a_mult: float,
                    n_test: int = 3000, seed: int = SEED) -> Dict[str, float]:
    true_p = success_from_errors(per_step_errors(n, on, a_mult=a_mult))
    rng = random.Random(seed)
    phat, ns = [], []
    for s in range(S):
        k = binom_count(n_test, true_p[s], rng)
        phat.append(k / n_test)
        ns.append(n_test)
    est, lo, hi, se = stratified_ci(phat, ns)
    t_est, t_lo, t_hi, t_se = tail_ci(phat, ns)
    per_lcb = []
    for s in range(S):
        k = int(round(phat[s] * n_test))
        per_lcb.append(wilson(k, n_test)[0])
    return dict(
        true_weighted=weighted(true_p),
        true_tail=tail_weighted(true_p),
        true_bench=bench_score(true_p),
        est_bench=est,
        lcb_bench=lo,
        ucb_bench=hi,
        se_bench=se,
        est_tail=t_est,
        lcb_tail=t_lo,
        ucb_tail=t_hi,
        true_per_stratum=true_p,
        per_stratum_lcb=per_lcb,
        gate_pass=1 if (lo >= 0.80 and t_lo >= 0.72) else 0,
        offline_mse=offline_mse(n, a_mult=a_mult),
    )


# ---------------------------------------------------------------------------
# 3. Benchmark gaming / winner's curse / shadow-test audit
# ---------------------------------------------------------------------------
def selection_bias_sim(m_candidates: int, reps: int = 3000,
                       mu: float = 0.78, sigma_q: float = 0.035,
                       sigma_eval: float = 0.020,
                       target: float = 0.80,
                       seed: int = SEED) -> Dict[str, float]:
    """Pick the best of m candidates on a visible benchmark, then re-test on
    fresh hidden seeds (or require a confirmatory LCB gate)."""
    rng = random.Random(seed + 13 * m_candidates)
    vis, hid, gap, vis_pass, hid_pass = [], [], [], [], []
    n_conf = 2000
    conf_pass = []
    for _ in range(reps):
        qs = [rng.gauss(mu, sigma_q) for _ in range(m_candidates)]
        ys = [q + rng.gauss(0.0, sigma_eval) for q in qs]
        j = max(range(m_candidates), key=lambda i: ys[i])
        y_best, q_best = ys[j], qs[j]
        y_hidden = q_best + rng.gauss(0.0, sigma_eval)
        vis.append(y_best)
        hid.append(y_hidden)
        gap.append(y_best - y_hidden)
        vis_pass.append(1.0 if y_best >= target else 0.0)
        hid_pass.append(1.0 if y_hidden >= target else 0.0)
        k = binom_count(n_conf, max(0.0, min(1.0, q_best)), rng)
        lo, _ = wilson(k, n_conf)
        conf_pass.append(1.0 if lo >= target else 0.0)
    return dict(
        m=m_candidates,
        visible=sum(vis) / reps,
        hidden=sum(hid) / reps,
        gap=sum(gap) / reps,
        visible_pass=sum(vis_pass) / reps,
        hidden_pass=sum(hid_pass) / reps,
        confirm_pass=sum(conf_pass) / reps,
    )


def optional_stopping_sim(q: float = 0.80, batch: int = 100,
                          max_batches: int = 20, reps: int = 4000,
                          target: float = 0.80,
                          seed: int = SEED) -> Dict[str, float]:
    """Naive optional stopping on a visible benchmark vs fixed-N test."""
    rng = random.Random(seed)
    naive_looks, naive_pass = [], 0
    fixed_pass = 0
    for _ in range(reps):
        k = 0
        n = 0
        hit = 0
        for b in range(max_batches):
            k += binom_count(batch, q, rng)
            n += batch
            phat = k / n
            if phat >= target:
                hit = 1
                naive_looks.append(b + 1)
                break
        naive_pass += hit
        # pre-registered fixed N = 2000 with Wilson LCB gate
        k2 = binom_count(2000, q, rng)
        lo, _ = wilson(k2, 2000)
        fixed_pass += 1 if lo >= target else 0
    return dict(
        true_q=q,
        naive_pass=naive_pass / reps,
        mean_looks=(sum(naive_looks) / len(naive_looks)
                    if naive_looks else float(max_batches)),
        fixed_lcb_pass=fixed_pass / reps,
    )


# ---------------------------------------------------------------------------
# Printing / main
# ---------------------------------------------------------------------------
def fmt(x: float, nd: int = 3) -> str:
    return f"{x:.{nd}f}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="all")
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args()
    seed = args.seed

    # Reference DFV-R success (used to build the frozen benchmark)
    ref_n = [160] * S
    ref_on = [80] * S
    ref_p = success_from_errors(per_step_errors(
        ref_n, ref_on, a_mult=0.85))

    print(f"# BCB-DFV synthetic eval | seed={seed} | "
          f"bench=0.75*weighted+0.25*tail")
    print()
    print("# [1] Frozen stratified benchmark (reference DFV-R policy)")
    print("stratum | weight | shift_rho | true_success | wilson95_lo | "
          "wilson95_hi | gate_tau")
    for i, (name, w, rho, _T, _A, _tail, tau) in enumerate(STRATA):
        n_tmp, p_tmp = 3000, ref_p[i]
        k = int(round(n_tmp * p_tmp))
        lo, hi = wilson(k, n_tmp)
        print(f"{name} | {w:.2f} | {rho:.2f} | {p_tmp:.3f} | "
              f"{lo:.3f} | {hi:.3f} | {tau:.2f}")

    print()
    print("# [2] Allocation strategies for the benchmark contrast "
          "(N=1200, reps=200)")
    print("strategy | mean_abs_err | mean_ci_width | coverage95")
    for strat in ("uniform", "proportional", "neyman", "active"):
        res = eval_allocation(strat, 1200, ref_p, reps=200, seed=seed)
        print(f"{strat} | {res['mean_abs_err']:.4f} | "
              f"{res['mean_width']:.4f} | {res['coverage']:.3f}")
    ns_req = required_samples(0.015, ref_p)
    print(f"# analytic N for SE(bench)=0.015: "
          f"uniform={ns_req['uniform']:.0f} "
          f"proportional={ns_req['proportional']:.0f} "
          f"neyman={ns_req['neyman']:.0f}")

    print()
    print("# [3] Behavior-cloning data loop (8 rounds x 200 demos = 1600)")
    results: Dict[str, Dict[str, float]] = {}
    histories: Dict[str, List[Dict[str, float]]] = {}

    # DFV-R fixed reference state
    dfv = evaluate_policy(ref_n, ref_on, a_mult=0.85, n_test=3000,
                          seed=seed + 7)
    dfv.update(n_total=sum(ref_n), alloc="fixed 160/80 per stratum")
    results["DFV-R (fixed, R8 ext)"] = dfv

    for label, strategy, a_mult in [
        ("BC-Offline (no DAgger)", "offline_bc", 0.90),
        ("DAgger-Uniform", "uniform_dagger", 0.90),
        ("BCB-DFV (active)", "active_bcb", 0.90),
        ("BCB-DFV w/o anchor", "active_bcb", 1.00),
    ]:
        n, on, hist = run_data_loop(strategy, rounds=8, budget=200,
                                    a_mult=a_mult, seed=seed)
        ev = evaluate_policy(n, on, a_mult=a_mult, n_test=3000,
                             seed=seed + 7)
        ev.update(n_total=sum(n), alloc=";".join(str(x) for x in n),
                  final_alloc=hist[-1]["alloc"])
        results[label] = ev
        histories[label] = hist

    print("policy | weighted_S | tail_S | bench | bench_LCB | tail_LCB | "
          "offline_MSE | gate | demos")
    for label, ev in results.items():
        print(f"{label} | {ev['true_weighted']:.3f} | "
              f"{ev['true_tail']:.3f} | {ev['true_bench']:.3f} | "
              f"{ev['lcb_bench']:.3f} | {ev['lcb_tail']:.3f} | "
              f"{ev['offline_mse']:.4f} | "
              f"{ev['gate_pass']} | {ev['n_total']}")

    print()
    print("# [4] Learning curves (true weighted / tail / bench by round)")
    print("round | BC-offline bench | DAgger-uniform bench | "
          "BCB-active bench | BCB-active tail | BCB-active alloc")
    for r in range(8):
        offline_b = histories["BC-Offline (no DAgger)"][r]["bench"]
        uniform_b = histories["DAgger-Uniform"][r]["bench"]
        active = histories["BCB-DFV (active)"][r]
        print(f"{r + 1} | {offline_b:.3f} | {uniform_b:.3f} | "
              f"{active['bench']:.3f} | {active['tail']:.3f} | "
              f"{active['alloc']}")

    print()
    print("# [5] Benchmark gaming / winner's curse (mu=0.78, target=0.80)")
    print("m_candidates | visible_score | hidden_score | gap | "
          "visible_pass | hidden_pass | confirm_LCB_pass")
    for m in (1, 4, 16, 64, 256):
        res = selection_bias_sim(m, reps=3000, seed=seed)
        print(f"{m} | {res['visible']:.3f} | {res['hidden']:.3f} | "
              f"{res['gap']:+.3f} | {res['visible_pass']:.3f} | "
              f"{res['hidden_pass']:.3f} | {res['confirm_pass']:.3f}")

    print()
    print("# [6] Optional stopping on visible benchmark (true q=0.80)")
    for q in (0.78, 0.80, 0.82):
        osr = optional_stopping_sim(q=q, reps=4000, seed=seed)
        print(f"q={q:.2f} | naive_any_look_pass="
              f"{osr['naive_pass']:.3f} | mean_looks="
              f"{osr['mean_looks']:.1f} | fixed_N_LCB_pass="
              f"{osr['fixed_lcb_pass']:.3f}")

    print()
    print("# [7] Benchmark-deployment gap audit for the data-loop policies")
    print("policy | visible_est | hidden_true | gap(visible-hidden) | "
          "95CI_width")
    for label, ev in results.items():
        gap = ev["est_bench"] - ev["true_bench"]
        width = ev["ucb_bench"] - ev["lcb_bench"]
        print(f"{label} | {ev['est_bench']:.3f} | "
              f"{ev['true_bench']:.3f} | {gap:+.4f} | {width:.4f}")


if __name__ == "__main__":
    main()
