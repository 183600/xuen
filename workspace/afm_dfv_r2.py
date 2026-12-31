#!/usr/bin/env python3
"""AFM-DFV (Round 2): Anytime Flow-Metric DFV.

Deterministic synthetic benchmark for the two new ingredients of round 2:
  (1) Latency-aware flow inference: budget-conditioned consistency flow +
      deadline scheduler (LDS) with deadline-miss chance constraint.
  (2) Four-layer metric system (HMS): system latency -> control quality ->
      calibration/generalisation -> latency-quality efficiency, with paired
      bootstrap CI, ECE calibration and weight-sensitivity (Kendall tau).

Pure stdlib; run: python3 afm_dfv_r2.py --mode all
"""
from __future__ import annotations
import argparse, math, random
from typing import Dict, List, Sequence, Tuple

SEED = 20261230
METHODS = ["DFV-R_N10", "Cons1", "AFM_fixed4", "AFM_fixed10", "AFM_adaptive"]
DEADLINES = [6.0, 8.0, 10.0, 16.7, 25.0, 33.0]
TAUS = [1, 2, 4, 8, 10, 16]


def q_base(diff: float) -> float:
    return 0.88 - 0.40 * diff


def true_prob(method: str, n: int, diff: float) -> float:
    qb = max(0.05, q_base(diff))
    if method == "DFV-R_N10":
        n_eff = 10 if n is None else n
        return qb * (1.0 - 0.34 * math.exp(-(n_eff - 1) / 2.2))
    if method == "Cons1":
        return qb * 0.94
    # AFM budget-conditioned consistency flow: 1-step = Cons1, refines to qb
    return qb * (1.0 - 0.06 * math.exp(-(n - 1) / 1.4))


def latency_params(method: str, n: int) -> Tuple[float, float]:
    """Return (a, b) with latency_base = a + 0.2*(V/500) + b*n (ms)."""
    if method == "DFV-R_N10":
        return 1.2, 1.30
    return 1.0, 1.05


def sample_latency(base_a: float, b: float, n: int, V: float, z: float,
                   spike_u: float, sigma: float, spike_prob: float,
                   spike_mult: float) -> float:
    base = base_a + 0.2 * (V / 500.0) + b * n
    mult = math.exp(sigma * z + math.log(spike_mult) * (1.0 if spike_u < spike_prob else 0.0))
    return base * mult


class Episodes:
    def __init__(self, n: int, seed: int):
        rng = random.Random(seed)
        self.diff: List[float] = []
        self.V: List[float] = []
        self.u: List[float] = []
        self.z: List[float] = []
        self.sp: List[float] = []
        for _ in range(n):
            if rng.random() < 0.5:
                d = rng.uniform(0.0, 0.40)
            else:
                d = rng.uniform(0.60, 1.00)
            self.diff.append(d)
            self.V.append(rng.uniform(100.0, 500.0))
            self.u.append(rng.random())
            self.z.append(rng.gauss(0.0, 1.0))
            self.sp.append(rng.random())

    def __len__(self) -> int:
        return len(self.diff)


def choose_adaptive_n(D: float, V: float, margin: float = 0.90,
                      sigma: float = 0.10, spike_prob: float = 0.04,
                      spike_mult: float = 1.35) -> int:
    """Deadline-aware scheduler: largest budget whose conservative p95 latency fits.

    p95 quantile of the mixture: if spikes are rarer than 5%, p95 lies in the
    non-spike lognormal region; otherwise the spike branch participates.
    """
    a, b = latency_params("AFM_adaptive", 1)
    if spike_prob < 0.05:
        cons = math.exp(sigma * 1.645)
    else:
        cons = math.exp(sigma * 1.645) * spike_mult
    eff_D = D * margin
    for n in sorted(TAUS, reverse=True):
        pred = (a + 0.2 * (V / 500.0) + b * n) * cons
        if pred <= eff_D:
            return n
    return 1


def eval_policy(ep: Episodes, method: str, fixed_n: int | None, D: float,
                sigma: float = 0.10, spike_prob: float = 0.04,
                spike_mult: float = 1.35, adaptive: bool = False):
    lat: List[float] = []
    succ: List[bool] = []
    miss: List[bool] = []
    dcsr: List[bool] = []
    ns: List[int] = []
    for i in range(len(ep)):
        if adaptive:
            n = choose_adaptive_n(D, ep.V[i], sigma=sigma,
                                  spike_prob=spike_prob, spike_mult=spike_mult)
        else:
            n = fixed_n if fixed_n is not None else 10
        a, b = latency_params(method, n)
        L = sample_latency(a, b, n, ep.V[i], ep.z[i], ep.sp[i], sigma, spike_prob, spike_mult)
        p = true_prob(method, n, ep.diff[i])
        s = ep.u[i] < p
        m = L > D
        lat.append(L); succ.append(s); miss.append(m); dcsr.append(s and not m); ns.append(n)
    return lat, succ, miss, dcsr, ns


def pct(xs: Sequence[float], q: float) -> float:
    ys = sorted(xs)
    k = (len(ys) - 1) * q
    lo = int(math.floor(k)); hi = int(math.ceil(k))
    if lo == hi:
        return ys[lo]
    return ys[lo] * (hi - k) + ys[hi] * (k - lo)


def summarize(lat, succ, miss, dcsr, ns) -> Dict[str, float]:
    n = len(lat)
    return {
        "mean": sum(lat) / n,
        "p50": pct(lat, 0.50),
        "p95": pct(lat, 0.95),
        "p99": pct(lat, 0.99),
        "miss": sum(miss) / n,
        "succ": sum(succ) / n,
        "dcsr": sum(dcsr) / n,
        "meanN": sum(ns) / n,
    }


def lqc_auc(ep: Episodes, method: str, fixed_n: int | None,
            adaptive: bool = False, grid: Sequence[float] = None) -> float:
    """Latency-Quality Curve AUC: area under deadline-constrained success vs D."""
    if grid is None:
        grid = [3.0, 5.0, 7.0, 10.0, 13.0, 16.7, 20.0, 25.0, 33.0, 45.0]
    vals = []
    for D in grid:
        _, _, _, dcsr, _ = eval_policy(ep, method, fixed_n, D, adaptive=adaptive)
        vals.append(sum(dcsr) / len(dcsr))
    area = 0.0
    for i in range(len(grid) - 1):
        area += 0.5 * (vals[i] + vals[i + 1]) * (grid[i + 1] - grid[i])
    return area / (grid[-1] - grid[0])


def bootstrap_ci(a: Sequence[bool], b: Sequence[bool], reps: int = 400,
                 alpha: float = 0.05, seed: int = 7) -> Tuple[float, float, float]:
    """Paired bootstrap CI for mean(a)-mean(b)."""
    rng = random.Random(seed)
    n = len(a)
    diffs = [1.0 * a[i] - 1.0 * b[i] for i in range(n)]
    point = sum(diffs) / n
    boots = []
    for _ in range(reps):
        s = 0.0
        for _ in range(n):
            s += diffs[rng.randrange(n)]
        boots.append(s / n)
    boots.sort()
    lo = boots[int((alpha / 2) * (reps - 1))]
    hi = boots[int((1 - alpha / 2) * (reps - 1))]
    return point, lo, hi


def ece_benchmark(ep_cal: Episodes, ep_test: Episodes, nbins: int = 12):
    """Show raw overconfident confidences vs bin-calibrated confidences."""
    def collect(ep, calibrator):
        confs, labels = [], []
        for i in range(len(ep)):
            n = 10
            p_true = true_prob("AFM_fixed10", n, ep.diff[i])
            p_hat = min(1.0, max(0.0, p_true + 0.08))
            y = 1.0 if ep.u[i] < p_true else 0.0
            if calibrator is not None:
                b = min(nbins - 1, int(p_hat * nbins))
                p_hat = calibrator[b]
            confs.append(p_hat); labels.append(y)
        return confs, labels

    def ece(confs, labels):
        bins = [[] for _ in range(nbins)]
        for c, y in zip(confs, labels):
            bins[min(nbins - 1, int(c * nbins))].append((c, y))
        tot = len(confs); err = 0.0
        for b in bins:
            if not b:
                continue
            avg_c = sum(c for c, _ in b) / len(b)
            avg_y = sum(y for _, y in b) / len(b)
            err += (len(b) / tot) * abs(avg_c - avg_y)
        return err

    raw_c, raw_l = collect(ep_cal, None)
    # bin-wise calibration on calibration split
    bins = [[0.0, 0] for _ in range(nbins)]
    for c, y in zip(raw_c, raw_l):
        bi = min(nbins - 1, int(c * nbins))
        bins[bi][0] += y; bins[bi][1] += 1
    calib = []
    for s, cnt in bins:
        calib.append((s + 1.0) / (cnt + 2.0))
    test_raw_c, test_raw_l = collect(ep_test, None)
    test_cal_c, test_cal_l = collect(ep_test, calib)
    return ece(test_raw_c, test_raw_l), ece(test_cal_c, test_cal_l), calib


def rank_reversal(ep: Episodes, D_show: float = 16.7):
    """Two configs where mean latency ranking contradicts p99/DCSR ranking."""
    cfgs = [
        ("A_low_mean_heavy_tail", dict(method="AFM_fixed4", fixed_n=4, sigma=0.35,
                                        spike_prob=0.25, spike_mult=2.2, adaptive=False)),
        ("B_stable", dict(method="AFM_fixed4", fixed_n=4, sigma=0.10,
                          spike_prob=0.02, spike_mult=1.3, adaptive=False)),
    ]
    out = []
    for name, kw in cfgs:
        lat, succ, miss, dcsr, ns = eval_policy(ep, kw["method"], kw["fixed_n"],
                                                D_show, sigma=kw["sigma"],
                                                spike_prob=kw["spike_prob"],
                                                spike_mult=kw["spike_mult"],
                                                adaptive=kw["adaptive"])
        s = summarize(lat, succ, miss, dcsr, ns)
        out.append((name, s))
    return out


def composite_sensitivity(results: Dict[str, Dict[str, float]], seed: int = 11,
                          trials: int = 80):
    """Composite score weight perturbation and Kendall tau stability."""
    names = list(results.keys())
    n = len(names)
    base_w = {"dcsr": 0.45, "succ": 0.25, "lat": 0.20, "miss": 0.10}
    max_lat = 33.0
    def score(r, w):
        return (w["dcsr"] * r["dcsr"] + w["succ"] * r["succ"]
                + w["lat"] * max(0.0, 1.0 - r["p99"] / max_lat)
                + w["miss"] * (1.0 - r["miss"]))

    def ranks(sc):
        order = sorted(range(n), key=lambda i: sc[i])
        rk = [0] * n
        for pos, i in enumerate(order):
            rk[i] = pos
        return rk

    base_sc = [score(results[nm], base_w) for nm in names]
    base_rk = ranks(base_sc)
    rng = random.Random(seed)
    taus = []
    for _ in range(trials):
        w = {k: v * rng.uniform(0.8, 1.2) for k, v in base_w.items()}
        sc = [score(results[nm], w) for nm in names]
        rk = ranks(sc)
        d2 = sum((base_rk[i] - rk[i]) ** 2 for i in range(n))
        tau = 1.0 - 6.0 * d2 / (n * (n * n - 1))
        taus.append(tau)
    return base_sc, sum(taus) / len(taus), min(taus)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="all")
    ap.add_argument("--episodes", type=int, default=12000)
    args = ap.parse_args()
    ep = Episodes(args.episodes, SEED)
    ep_cal = Episodes(20000, SEED + 1)
    ep_test = Episodes(20000, SEED + 2)

    print("== AFM-DFV Round-2 deterministic synthetic benchmark ==")
    print(f"Seed={SEED}, episodes={len(ep)}, deadlines={DEADLINES} ms")

    print("\n[A] Latency-quality tradeoff at fixed deadline D=16.7ms (60Hz)")
    rows = {}
    configs = [
        ("DFV-R N=10 (R1)", "DFV-R_N10", 10, False),
        ("Consistency 1-step", "Cons1", 1, False),
        ("AFM fixed N=4", "AFM_fixed4", 4, False),
        ("AFM fixed N=10", "AFM_fixed10", 10, False),
        ("AFM adaptive (LDS)", "AFM_adaptive", None, True),
    ]
    print(f"{'method':24s} {'succ':>7s} {'DCSR':>7s} {'mean':>7s} {'p50':>7s} "
          f"{'p95':>7s} {'p99':>7s} {'miss':>7s} {'meanN':>6s}")
    for label, meth, fn, ad in configs:
        lat, succ, miss, dcsr, ns = eval_policy(ep, meth, fn, 16.7, adaptive=ad)
        s = summarize(lat, succ, miss, dcsr, ns)
        rows[label] = s
        print(f"{label:24s} {s['succ']:7.4f} {s['dcsr']:7.4f} {s['mean']:7.2f} "
              f"{s['p50']:7.2f} {s['p95']:7.2f} {s['p99']:7.2f} {s['miss']:7.4f} {s['meanN']:6.2f}")

    print("\n[B] Deadline sweep: DCSR @ deadline (ms)")
    hdr = "  ".join(f"{D:5.1f}" for D in DEADLINES)
    print(f"{'method':24s} {hdr}   LQC_AUC")
    auc_rows = {}
    for label, meth, fn, ad in configs:
        cs = []
        for D in DEADLINES:
            _, succ, miss, dcsr, ns = eval_policy(ep, meth, fn, D, adaptive=ad)
            cs.append(sum(dcsr) / len(dcsr))
        auc = lqc_auc(ep, meth, fn, adaptive=ad)
        auc_rows[label] = (cs, auc)
        print(f"{label:24s} " + "  ".join(f"{c:5.3f}" for c in cs) + f"   {auc:6.4f}")

    print("\n[C] Step-budget tradeoff for AFM fixed budget N (D=33ms / 60Hz=16.7ms)")
    for N in TAUS:
        lat, succ, miss, dcsr, ns = eval_policy(ep, "AFM_adaptive", N, 16.7)
        s = summarize(lat, succ, miss, dcsr, ns)
        print(f"  N={N:2d}: success={s['succ']:.4f} DCSR16.7={s['dcsr']:.4f} "
              f"p99={s['p99']:.2f}ms miss={s['miss']:.4f}")

    print("\n[D] Metric-system validation: mean latency can reverse p99/DCSR ranking")
    for name, s in rank_reversal(ep):
        print(f"  {name:24s} mean={s['mean']:.2f} p99={s['p99']:.2f} "
              f"miss={s['miss']:.3f} DCSR={s['dcsr']:.3f}")

    print("\n[E] Calibration: raw vs bin-calibrated confidence (ECE)")
    raw_ece, cal_ece, cal_tab = ece_benchmark(ep_cal, ep_test)
    print(f"  raw ECE (overconfident +0.08) = {raw_ece:.4f}")
    print(f"  calibrated ECE                = {cal_ece:.4f}")

    print("\n[F] Paired bootstrap 95% CI on DCSR@16.7ms vs DFV-R N=10")
    base_lat, base_succ, base_miss, base_dcsr, _ = eval_policy(ep, "DFV-R_N10", 10, 16.7)
    for label, meth, fn, ad in configs[1:]:
        _, succ, miss, dcsr, ns = eval_policy(ep, meth, fn, 16.7, adaptive=ad)
        pt, lo, hi = bootstrap_ci(dcsr, base_dcsr)
        print(f"  {label:24s} delta={pt:+.4f} CI95=[{lo:+.4f},{hi:+.4f}]")

    print("\n[G] Composite-score weight sensitivity (uniform +/-20%, 80 draws)")
    eval_rows = {label: rows[label] for label, _, _, _ in configs}
    sc, mean_tau, min_tau = composite_sensitivity(eval_rows)
    for label, s in zip(eval_rows.keys(), sc):
        print(f"  {label:24s} composite={s:.4f}")
    print(f"  Kendall tau vs base weights: mean={mean_tau:.3f} min={min_tau:.3f}")

    print("\nKey conclusion: budget-conditioned consistency flow + deadline-aware")
    print("scheduling keeps DCSR high while cutting p99 latency; the 4-layer metric")
    print("system (p50/p95/p99, DCSR/LQC-AUC, calibration, CI+weight sensitivity)")
    print("exposes heavy-tail regressions hidden by mean latency.")


if __name__ == "__main__":
    main()
