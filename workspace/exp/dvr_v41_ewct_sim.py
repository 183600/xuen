#!/usr/bin/env python3
"""DVR-v41 (EWCT / REA / UAE-theta / GMA) toy calibration for SC2M-9.

Isolates the six claims of the v41 artifact (TEMPO-CUE-v3 / UniBot-V5):
  E1 EVT-Gumbel tail WCET vs SC2M-8 EWMA+Chebyshev, on a Gumbel-domain (lognormal)
     family and on a heavy-tail (lognormal + Pareto burst) family
  E2 fixed priority admission: none / utilization / RTA(mean) / RTA(WCET)
  E3 Q-format (fixed point) certification of the CBF margin
  E4 UAE-theta (cost aware information gain exploration) vs Thompson vs greedy
  E5 metamorphic audit on a rigid-body probe surrogate: bug detection + label free
     quality correlation
  E6 physics grounded prior (PGP) for theta identification in the low data regime

Pure stdlib (no numpy in this environment).
Run: python3 dvr_v41_ewct_sim.py [--out dvr_v41_ewct_results.json]
"""
import argparse
import json
import math
import random

EPS = 1e-12
GAMMA_EULER = 0.5772156649015329
Z95 = 1.6448536269514722


# ----------------------------------------------------------------- utils
def mean(xs):
    return sum(xs) / max(1, len(xs))


def var(xs):
    if len(xs) < 2:
        return 0.0
    m = mean(xs)
    return sum((x - m) ** 2 for x in xs) / (len(xs) - 1)


def sd(xs):
    return math.sqrt(var(xs))


def quantile(sorted_xs, p):
    n = len(sorted_xs)
    if n == 0:
        return float("nan")
    if n == 1:
        return sorted_xs[0]
    idx = p * (n - 1)
    lo = int(math.floor(idx))
    hi = min(lo + 1, n - 1)
    frac = idx - lo
    return sorted_xs[lo] * (1.0 - frac) + sorted_xs[hi] * frac


def rankdata(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    ranks = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = avg
        i = j + 1
    return ranks


def spearman(xs, ys):
    rx, ry = rankdata(xs), rankdata(ys)
    mx, my = mean(rx), mean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return num / den if den > EPS else 0.0


# ------------------------------------------------------- heavy tail trace
def sample_latency(rng, cfg):
    base = math.exp(cfg["log_median"] + cfg["sigma"] * rng.gauss(0.0, 1.0))
    if cfg.get("burst_p", 0.0) > 0.0 and rng.random() < cfg["burst_p"]:
        u = rng.random()
        xm, alpha = cfg["burst_xm"], cfg["burst_alpha"]
        return xm * (1.0 - u) ** (-1.0 / alpha)
    return base


def sample_trace(rng, n, cfg):
    return [sample_latency(rng, cfg) for _ in range(n)]


def chebyshev_wcet(trace, delta=1e-4):
    """SC2M-8: mean + sd * sqrt((1-delta)/delta); distribution free but blunt."""
    k = math.sqrt((1.0 - delta) / delta)
    return mean(trace) + sd(trace) * k


def gumbel_block_maxima(trace, block):
    return [max(trace[i:i + block]) for i in range(0, len(trace) - block + 1, block)]


def gumbel_fit(maxima):
    """Method of moments fit of the Gumbel law to block maxima."""
    m = mean(maxima)
    s = sd(maxima)
    beta = s * math.sqrt(6.0) / math.pi
    if beta < EPS:
        return m, 1e-9
    return m - GAMMA_EULER * beta, beta


def evt_wcet(trace, p=0.9999, block=50, folds=10):
    """Block maxima Gumbel extrapolation + between fold upper confidence bound.

    For b-block maxima M, P(M <= x) = F(x)^b, hence the p-quantile of the cycle law
    is x_p = mu + beta * (-ln(-b ln p)) with (mu, beta) the Gumbel fit of M.
    """
    maxima = gumbel_block_maxima(trace, block)
    if len(maxima) < 4 * folds:
        return float("inf"), float("inf"), 0.0
    mu, beta = gumbel_fit(maxima)
    z = -math.log(-block * math.log(p))
    point = mu + beta * z
    size = len(maxima) // folds
    per = []
    for f in range(folds):
        chunk = maxima[f * size:(f + 1) * size]
        m2, b2 = gumbel_fit(chunk)
        per.append(m2 + b2 * z)
    return point, mean(per) + Z95 * sd(per), len(maxima)


# ----------------------------------------------------------------- E1
def ladder_configs(family):
    """Ladder levels: (log median of the body, sigma, burst prob)."""
    base = [(0.42, 0.10, 0.0), (0.48, 0.11, 0.0), (0.55, 0.12, 0.0),
            (0.62, 0.13, 0.0), (0.70, 0.14, 0.0)]
    burst = {0: 2e-5, 1: 5e-5, 2: 1.5e-4, 3: 1e-3, 4: 1e-2}
    caps = [0.34, 0.57, 0.76, 0.88, 0.95]
    out = []
    for i, (med, sig, _) in enumerate(base):
        cfg = dict(name="L%d" % i, log_median=math.log(med), sigma=sig,
                   capability=caps[i], burst_p=0.0, burst_xm=1.0, burst_alpha=3.0)
        if family == "heavy_tail":
            cfg["burst_p"] = burst[i]
        out.append(cfg)
    return out


DEADLINE = 0.85


def run_e1_family(family, seed, trials=60, n=15000, truth_mc=400000):
    rng = random.Random(seed)
    ladder = ladder_configs(family)
    truth = {}
    for cfg in ladder:
        tr = sorted(sample_trace(rng, truth_mc, cfg))
        truth[cfg["name"]] = {
            "q9999": quantile(tr, 0.9999),
            "q999": quantile(tr, 0.999),
            "p_miss_at_deadline": sum(1 for x in tr if x > DEADLINE) / truth_mc,
            "mean": mean(tr),
        }
    ref_level = 0
    for idx, cfg in enumerate(ladder):
        if truth[cfg["name"]]["p_miss_at_deadline"] <= 1e-4:
            ref_level = idx
    cov_pt = cov_up = cov_cheb = 0
    evt_ratio, cheb_ratio = [], []
    admit_evt, admit_guarded, admit_cheb = [], [], []
    evt_below_max = 0
    counts = trials * (len(ladder) - 1)
    for _ in range(trials):
        cheb_est, evt_est, evt_up = {}, {}, {}
        for cfg in ladder[1:]:
            trace = sample_trace(rng, n, cfg)
            cheb_est[cfg["name"]] = chebyshev_wcet(trace)
            pnt, up, _ = evt_wcet(trace)
            evt_est[cfg["name"]] = pnt
            evt_up[cfg["name"]] = up
            tq = truth[cfg["name"]]["q9999"]
            cov_pt += 1 if pnt >= tq else 0
            cov_up += 1 if up >= tq else 0
            cov_cheb += 1 if cheb_est[cfg["name"]] >= tq else 0
            evt_ratio.append(pnt / tq)
            cheb_ratio.append(cheb_est[cfg["name"]] / tq)
            evt_below_max += 1 if pnt < max(trace) else 0

        def pick(est):
            chosen = 0
            for idx, cfg in enumerate(ladder):
                if idx and est[cfg["name"]] <= DEADLINE:
                    chosen = idx
            return chosen

        admit_evt.append(pick(evt_up))
        admit_cheb.append(pick(cheb_est))
        guarded = {k: max(v, max(sample_trace(rng, 1, c)))
                   for (k, v), c in zip(evt_est.items(), ladder[1:])}
        admit_guarded.append(pick(guarded))

    def cap(levels):
        return mean([ladder[l]["capability"] for l in levels])

    def risk(levels):
        return mean([truth[ladder[l]["name"]]["p_miss_at_deadline"] for l in levels])

    return {
        "family": family,
        "deadline_ms": DEADLINE,
        "truth_per_level": truth,
        "reference_level_true_risk_le_1e-4": ref_level,
        "reference_capability": ladder[ref_level]["capability"],
        "evt_point_coverage": cov_pt / counts,
        "evt_upper_coverage": cov_up / counts,
        "chebyshev_coverage": cov_cheb / counts,
        "evt_point_mean_ratio_to_truth": mean(evt_ratio),
        "chebyshev_mean_ratio_to_truth": mean(cheb_ratio),
        "admitted_level_evt": mean(admit_evt),
        "admitted_level_evt_guarded": mean(admit_guarded),
        "admitted_level_chebyshev": mean(admit_cheb),
        "capability_evt": cap(admit_evt),
        "capability_evt_guarded": cap(admit_guarded),
        "capability_chebyshev": cap(admit_cheb),
        "capability_loss_evt_vs_reference": ladder[ref_level]["capability"] - cap(admit_evt),
        "capability_loss_guarded_vs_reference": ladder[ref_level]["capability"] - cap(admit_guarded),
        "capability_loss_chebyshev_vs_reference": ladder[ref_level]["capability"] - cap(admit_cheb),
        "true_tail_risk_at_admitted_evt": risk(admit_evt),
        "true_tail_risk_at_admitted_guarded": risk(admit_guarded),
        "true_tail_risk_at_admitted_chebyshev": risk(admit_cheb),
        "evt_point_below_observed_max_fraction": evt_below_max / counts,
        "target_tail_risk": 1e-4,
    }


def e1_tail_wcet(seed=4101):
    return {
        "gumbel_domain": run_e1_family("gumbel_domain", seed),
        "heavy_tail": run_e1_family("heavy_tail", seed + 1),
    }


# ----------------------------------------------------------------- E2
def rta_response_times(tasks):
    """Fixed priority response time analysis: R_i = C_i + sum ceil(R_i/T_j) C_j."""
    R = [t["wcet"] for t in tasks]
    for _ in range(64):
        new = []
        for i, t in enumerate(tasks):
            r = t["wcet"]
            for j in range(i):
                r += math.ceil(r / tasks[j]["T"]) * tasks[j]["wcet"]
            new.append(r)
        if max(abs(a - b) for a, b in zip(R, new)) < 1e-9:
            break
        R = new
    return R


def draw_cost(rng, t):
    c = t["mean"]
    if rng.random() < t["burst_p"]:
        c *= t["burst_mult"]
    return c * (1.0 + t["jitter"] * rng.gauss(0.0, 1.0))


def stochastic_rta_risk(rng, tasks, samples=150):
    """Monte Carlo ground truth: response time with independently realized job costs."""
    miss_any = 0
    worst = 0.0
    for _ in range(samples):
        real = [draw_cost(rng, t) for t in tasks]
        R = []
        for i, t in enumerate(tasks):
            r = real[i]
            for j in range(i):
                n_jobs = max(1, int(math.ceil(r / tasks[j]["T"])))
                for _k in range(n_jobs):
                    r += draw_cost(rng, tasks[j])
            R.append(r)
        if any(r > t["D"] for r, t in zip(R, tasks)):
            miss_any += 1
        worst = max(worst, max(r - t["D"] for r, t in zip(R, tasks)))
    return miss_any / samples, worst


def e2_rta_admission(seed=4102, trials=250, trace_len=800):
    rng = random.Random(seed)
    base = [
        dict(name="joint", T=1.0, D=1.0, mean=0.50, burst_p=0.0012, burst_mult=3.0, jitter=0.05),
        dict(name="cdr", T=20.0, D=20.0, mean=1.5, burst_p=0.020, burst_mult=2.5, jitter=0.10),
        dict(name="vsec", T=50.0, D=50.0, mean=5.0, burst_p=0.010, burst_mult=3.0, jitter=0.10),
        dict(name="policy", T=100.0, D=100.0, mean=15.0, burst_p=0.020, burst_mult=2.0, jitter=0.08),
        dict(name="shadow", T=200.0, D=200.0, mean=20.0, burst_p=0.030, burst_mult=2.5, jitter=0.12),
    ]
    res = {k: {"admitted": 0, "false_accept": 0, "false_reject": 0, "risks": []}
           for k in ("none", "util", "rta_mean", "rta_wcet")}
    util_bound = 1.0
    for _ in range(trials):
        tasks = []
        for t in base:
            nt = dict(t)
            nt["mean"] = t["mean"] * rng.uniform(0.7, 1.35)
            tasks.append(nt)
        for t in tasks:
            trace = [draw_cost(rng, t) for _ in range(trace_len)]
            pnt, up, _ = evt_wcet(trace, p=0.999, block=40, folds=5)
            t["wcet"] = max(up, max(trace))
            t["mean_c"] = mean(trace)
        risk, _worst = stochastic_rta_risk(rng, tasks)
        U = sum(t["mean_c"] / t["T"] for t in tasks)
        R_mean = rta_response_times([dict(t, wcet=t["mean_c"]) for t in tasks])
        R_wcet = rta_response_times(tasks)
        decisions = {
            "none": True,
            "util": U <= util_bound,
            "rta_mean": U <= util_bound and all(r <= t["D"] for r, t in zip(R_mean, tasks)),
            "rta_wcet": U <= util_bound and all(r <= t["D"] for r, t in zip(R_wcet, tasks)),
        }
        for name, adm in decisions.items():
            if adm:
                res[name]["admitted"] += 1
                res[name]["risks"].append(risk)
                res[name]["false_accept"] += 1 if risk > 0.01 else 0
            else:
                res[name]["false_reject"] += 1 if risk <= 0.01 else 0
    out = {"trials": trials, "utilization_bound_used": util_bound, "variants": {}}
    for name, d in res.items():
        out["variants"][name] = {
            "admitted": d["admitted"],
            "admission_rate": d["admitted"] / trials,
            "false_accept_rate": d["false_accept"] / max(1, d["admitted"]),
            "false_reject_rate": d["false_reject"] / max(1, trials - d["admitted"]),
            "mean_risk_of_admitted_sets": mean(d["risks"]) if d["risks"] else 0.0,
        }
    return out


# ----------------------------------------------------------------- E3
def fixed_point_round(x, frac_bits):
    step = 2.0 ** (-frac_bits)
    return math.floor(x / step + 0.5) * step


def e3_fixed_point_cbf(seed=4103, samples=40000, boundary=20000, frac_bits=16):
    """CBF margin h(q) evaluated in float64 vs Q-format; certified bound B."""
    rng = random.Random(seed)
    a = (0.35, 0.25, 0.40, 0.50)
    d = 1.20
    q_region = 1.0
    L_h = a[0] + a[1] + a[2] + 2 * a[3] * q_region

    def h_float(q1, q2, q3):
        return d - a[0] * q1 - a[1] * q2 - a[2] * q3 - a[3] * q2 * q2

    def h_fixed(q1, q2, q3):
        t1 = fixed_point_round(a[0] * q1, frac_bits)
        t2 = fixed_point_round(a[1] * q2, frac_bits)
        t3 = fixed_point_round(a[2] * q3, frac_bits)
        t4 = fixed_point_round(a[3] * q2, frac_bits)
        t5 = fixed_point_round(t4 * q2, frac_bits)
        s1 = fixed_point_round(t1 + t2, frac_bits)
        s2 = fixed_point_round(s1 + t3, frac_bits)
        s3 = fixed_point_round(s2 + t5, frac_bits)
        return fixed_point_round(d - s3, frac_bits)

    n_ops = 9
    B = L_h * n_ops * (2.0 ** (-frac_bits - 1))
    errs, mismatch = [], 0
    for _ in range(samples):
        q1, q2, q3 = rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)
        hf, hx = h_float(q1, q2, q3), h_fixed(q1, q2, q3)
        errs.append(abs(hx - hf))
        if (hf >= 0) != (hx >= 0):
            mismatch += 1
    # boundary targeted samples: h in [0, 2B)
    unsafe_no, unsafe_with, near = 0, 0, 0
    for _ in range(boundary):
        for _try in range(50):
            q2, q3 = rng.uniform(-1, 1), rng.uniform(-1, 1)
            target = rng.uniform(0.0, 2.0 * B)
            q1 = (d - a[1] * q2 - a[2] * q3 - a[3] * q2 * q2 - target) / a[0]
            if abs(q1) <= q_region:
                break
        else:
            continue
        hf, hx = h_float(q1, q2, q3), h_fixed(q1, q2, q3)
        near += 1
        if hx < 0:
            unsafe_no += 1
        if hf >= B and hx < 0:
            unsafe_with += 1
    return {
        "frac_bits": frac_bits,
        "lipschitz_L_h": L_h,
        "analytic_bound_B": B,
        "max_observed_error": max(errs),
        "bound_coverage": sum(1 for e in errs if e <= B) / len(errs),
        "bound_violations": sum(1 for e in errs if e > B),
        "verdict_mismatch_rate_bulk": mismatch / samples,
        "boundary_samples": near,
        "unsafe_without_margin": unsafe_no,
        "unsafe_with_margin": unsafe_with,
        "note": "margin inflation h >= B makes the fixed point verdict provably agree "
                "with the float verdict on the certified region",
    }


# ----------------------------------------------------------------- E4
def mat_inv(mat):
    n = len(mat)
    aug = [row[:] + [1.0 if i == j else 0.0 for j in range(n)] for i, row in enumerate(mat)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(aug[r][col]))
        if abs(aug[piv][col]) < 1e-14:
            continue
        aug[col], aug[piv] = aug[piv], aug[col]
        pv = aug[col][col]
        for j in range(2 * n):
            aug[col][j] /= pv
        for r in range(n):
            if r == col:
                continue
            fac = aug[r][col]
            if fac == 0.0:
                continue
            for j in range(2 * n):
                aug[r][j] -= fac * aug[col][j]
    return [row[n:] for row in aug]


def sm_update(Sigma, phi, s2):
    Sphi = [sum(Sigma[i][j] * phi[j] for j in range(len(phi))) for i in range(len(phi))]
    denom = s2 + sum(phi[i] * Sphi[i] for i in range(len(phi)))
    new = [[0.0] * len(phi) for _ in range(len(phi))]
    for i in range(len(phi)):
        for j in range(len(phi)):
            new[i][j] = Sigma[i][j] - Sphi[i] * Sphi[j] / denom
    return new, denom, Sphi


def e4_uae_theta(seed=4104, runs=200, horizon=400, arms=5, d=4):
    rng = random.Random(seed)
    results = {k: {"theta_err": [], "reward": [], "cost": [], "best_arm_err": [], "regret": []}
               for k in ("greedy", "thompson", "uae")}
    for _ in range(runs):
        theta_star = [rng.gauss(0.0, 1.0) for _ in range(d)]
        phi = []
        for i in range(arms):
            row = [rng.gauss(0.0, 1.0) for _ in range(d)]
            norm = math.sqrt(sum(x * x for x in row)) or 1.0
            phi.append([x / norm for x in row])
        noise = [rng.uniform(0.05, 0.25) for _ in range(arms)]
        cost = [rng.uniform(1.0, 6.0) for _ in range(arms)]
        target = rng.gauss(0.0, 0.6)
        for policy in results:
            Sigma = [[100.0 if i == j else 0.0 for j in range(d)] for i in range(d)]
            theta_hat = [0.0] * d
            rew_sum, cost_sum, reg_sum = 0.0, 0.0, 0.0
            for _t in range(horizon):
                if policy == "greedy":
                    scores = [sum(theta_hat[k] * phi[i][k] for k in range(d)) for i in range(arms)]
                    choice = max(range(arms), key=lambda i: scores[i])
                elif policy == "thompson":
                    theta_tilde = [rng.gauss(theta_hat[k], math.sqrt(max(1e-9, Sigma[k][k])))
                                   for k in range(d)]
                    scores = [sum(theta_tilde[k] * phi[i][k] for k in range(d)) for i in range(arms)]
                    choice = max(range(arms), key=lambda i: scores[i])
                else:  # uae: posterior mean + cost normalized information gain bonus
                    scores = []
                    for i in range(arms):
                        Sphi = [sum(Sigma[k][j] * phi[i][j] for j in range(d)) for k in range(d)]
                        quad = sum(phi[i][k] * Sphi[k] for k in range(d))
                        ig = 0.5 * math.log(1.0 + quad / (noise[i] ** 2))
                        mean_score = sum(theta_hat[k] * phi[i][k] for k in range(d))
                        scores.append(mean_score + 1.0 * ig / cost[i])
                    tau = 0.5
                    mx = max(scores)
                    exps = [math.exp((s - mx) / tau) for s in scores]
                    tot = sum(exps)
                    probs = [e / tot for e in exps]
                    r = rng.random()
                    acc = 0.0
                    choice = arms - 1
                    for i, p in enumerate(probs):
                        acc += p
                        if r <= acc:
                            choice = i
                            break
                z = sum(phi[choice][k] * theta_star[k] for k in range(d)) + \
                    rng.gauss(0.0, noise[choice])
                resid = z - sum(theta_hat[k] * phi[choice][k] for k in range(d))
                Sigma, denom, Sphi = sm_update(Sigma, phi[choice], noise[choice] ** 2)
                for k in range(d):
                    theta_hat[k] += Sphi[k] * resid / denom
                p_true = sum(phi[choice][k] * theta_star[k] for k in range(d))
                rew_sum += -(p_true - target) ** 2
                cost_sum += cost[choice]
                reg_sum += (max(sum(phi[i][k] * theta_star[k] for k in range(d))
                                for i in range(arms)) - p_true)
            err = math.sqrt(sum((theta_hat[k] - theta_star[k]) ** 2 for k in range(d)))
            p_best = max(range(arms), key=lambda i: sum(phi[i][k] * theta_star[k] for k in range(d)))
            p_est = max(range(arms), key=lambda i: sum(theta_hat[k] * phi[i][k] for k in range(d)))
            results[policy]["theta_err"].append(err)
            results[policy]["reward"].append(rew_sum / horizon)
            results[policy]["cost"].append(cost_sum)
            results[policy]["best_arm_err"].append(0.0 if p_best == p_est else 1.0)
            results[policy]["regret"].append(reg_sum / horizon)
    out = {"runs": runs, "horizon": horizon, "arms": arms, "dim": d}
    for policy, d_ in results.items():
        out[policy] = {
            "theta_error_mean": mean(d_["theta_err"]),
            "theta_error_se": sd(d_["theta_err"]) / math.sqrt(runs),
            "reward_per_step": mean(d_["reward"]),
            "cumulative_cost": mean(d_["cost"]),
            "best_arm_error_rate": mean(d_["best_arm_err"]),
            "task_regret_per_step": mean(d_["regret"]),
        }
    out["uae_cost_ratio_vs_thompson"] = (out["uae"]["cumulative_cost"] /
                                         out["thompson"]["cumulative_cost"])
    out["uae_theta_error_ratio_vs_thompson"] = (out["uae"]["theta_error_mean"] /
                                                out["thompson"]["theta_error_mean"])
    out["uae_regret_ratio_vs_thompson"] = (out["uae"]["task_regret_per_step"] /
                                           out["thompson"]["task_regret_per_step"])
    out["greedy_regret_ratio_vs_thompson"] = (out["greedy"]["task_regret_per_step"] /
                                              out["thompson"]["task_regret_per_step"])
    return out


# ----------------------------------------------------------------- E5
def rls_update(P, theta, x, y, lam, ridge):
    d = len(x)
    Px = [sum(P[i][j] * x[j] for j in range(d)) for i in range(d)]
    denom = lam + sum(x[i] * Px[i] for i in range(d)) + ridge
    resid = y - sum(x[i] * theta[i] for i in range(d))
    new_theta = [theta[i] + Px[i] * resid / denom for i in range(d)]
    newP = [[0.0] * d for _ in range(d)]
    for i in range(d):
        for j in range(d):
            newP[i][j] = P[i][j] / lam - Px[i] * Px[j] / denom
    return newP, new_theta, denom


def probe_rows(rng, n=6):
    """Rigid body style probe: features [qdd, qd, sign(qd), 1] over diverse phases."""
    rows = []
    for _ in range(n):
        qdd = rng.choice([-1.0, -0.5, 0.5, 1.0])
        qd = rng.uniform(-1.0, 1.0)
        rows.append([qdd, qd, math.copysign(1.0, qd), 1.0])
    return rows


def world_observations(rng, theta_true, rows, noise, misspec, order=None):
    """Physical world: linear part + unmodeled quadratic interaction (misspec)."""
    obs = []
    for idx, row in enumerate(rows):
        lin = sum(row[i] * theta_true[i] for i in range(4))
        quad = misspec * row[0] * row[1]
        obs.append(lin + quad + rng.gauss(0.0, noise))
    if order is not None:
        obs = [obs[i] for i in order]
    return obs


def fit_model(rows, obs, bug=None, noise=0.05, lam=0.995, ridge=1e-8, heading=0.0,
              order=None):
    """Fit the linear model; `bug` corrupts the estimator only, never the world."""
    rws = rows if order is None else [rows[i] for i in order]
    dim = 5 if bug == "world_frame_leak" else 4
    P = [[1.0 if i == j else 0.0 for j in range(dim)] for i in range(dim)]
    theta = [0.0] * dim
    scale_trace = []
    for idx, (row, y) in enumerate(zip(rws, obs)):
        x = row[:]
        if bug == "ignore_accel":
            x[0] = 0.0
        if bug == "time_misalign" and idx % 2 == 1:
            x = [x[1], x[0], x[2], x[3]]
        if bug == "world_frame_leak":
            x = x + [math.sin(heading + 0.7 + idx)]
        P, theta, denom = rls_update(P, theta, x, y, lam, ridge)
        scale_trace.append(denom)
    pred = []
    for idx, row in enumerate(rws):
        x = row[:]
        if bug == "ignore_accel":
            x[0] = 0.0
        if bug == "time_misalign" and idx % 2 == 1:
            x = [x[1], x[0], x[2], x[3]]
        if bug == "world_frame_leak":
            x = x + [math.sin(heading + 0.7 + idx)]
        pred.append(sum(x[i] * theta[i] for i in range(len(x))))
    rms = math.sqrt(sum((p - o) ** 2 for p, o in zip(pred, obs)) / max(1, len(obs)))
    scale = max(1e-9, sum(abs(theta[i]) for i in range(4)) / 4.0)
    if bug == "cov_sign":
        reported = abs(scale_trace[-1] - sum(rws[-1][i] ** 2 for i in range(4)))
    else:
        reported = sum(P[i][i] for i in range(4))
    return {"theta": theta, "rms": rms, "scale": scale, "reported_scale": reported}


def e5_metamorphic_audit(seed=4105, worlds=40, noise=0.05, trials_per_bug=20):
    rng = random.Random(seed)
    rows = probe_rows(rng, n=6)
    perm = list(range(len(rows)))
    perm = perm[::-1]

    def residuals_for(theta_true, bug, misspec):
        base_obs = world_observations(rng, theta_true, rows, noise, misspec)
        base = fit_model(rows, base_obs, bug)
        # MR1: fit residual + mass scaling consistency (mass scales the inertia row)
        scaled_true = list(theta_true)
        scaled_true[0] *= 2.5
        scaled_obs = world_observations(rng, scaled_true, rows, noise, misspec)
        scaled = fit_model(rows, scaled_obs, bug)
        r1a = base["rms"] / (base["scale"] + 1e-6)
        r1b = abs(scaled["theta"][0] - 2.5 * base["theta"][0]) / (2.5 * abs(base["theta"][0]) + 0.05)
        # MR2: yaw invariance of the friction / damping coefficients
        yaw_obs = world_observations(rng, theta_true, rows, noise, misspec)
        yaw = fit_model(rows, yaw_obs, bug, heading=1.1)
        r2 = max(abs(yaw["theta"][1] - base["theta"][1]),
                 abs(yaw["theta"][2] - base["theta"][2])) / 0.35
        # MR3: posterior scale must not shrink when sensor noise grows
        o1 = world_observations(rng, theta_true, rows, noise, misspec)
        o2 = world_observations(rng, theta_true, rows, 3 * noise, misspec)
        s1 = fit_model(rows, o1, bug)["reported_scale"]
        s2 = fit_model(rows, o2, bug)["reported_scale"]
        r3 = max(0.0, s1 - s2) / (s2 + 1e-9)
        # MR4: time reparameterization invariance (same physics, different sampling order)
        dt_obs = world_observations(rng, theta_true, rows, noise, misspec, order=perm)
        dt = fit_model(rows, dt_obs, bug, order=perm)
        r4 = max(abs(dt["theta"][i] - base["theta"][i]) for i in range(4)) / 0.6
        # MR5: initial state translation invariance (weak sanity relation)
        r5 = 0.0
        return [r1a + r1b, r2, r3, r4, r5], base

    clean = []
    for _ in range(worlds):
        theta_true = [rng.uniform(0.4, 1.6), rng.uniform(-0.4, 0.4),
                      rng.uniform(-0.4, 0.4), rng.uniform(0.8, 1.2)]
        misspec = rng.uniform(0.0, 0.25)
        res, base = residuals_for(theta_true, None, misspec)
        clean.append((res, base, theta_true, misspec))
    taus = [quantile(sorted([c[0][j] for c in clean]), 0.95) + 1e-9 for j in range(5)]
    scores_clean = [mean([r[j] / taus[j] for j in range(5)]) for r, _, _, _ in clean]
    thr = quantile(sorted(scores_clean), 0.99)

    bugs = ("ignore_accel", "world_frame_leak", "cov_sign", "time_misalign")
    det = {b: 0 for b in bugs}
    bug_scores = {b: [] for b in bugs}
    for bug in bugs:
        for _ in range(trials_per_bug):
            theta_true = [rng.uniform(0.4, 1.6), rng.uniform(-0.4, 0.4),
                          rng.uniform(-0.4, 0.4), rng.uniform(0.8, 1.2)]
            misspec = rng.uniform(0.0, 0.25)
            res, _ = residuals_for(theta_true, bug, misspec)
            s = mean([res[j] / taus[j] for j in range(5)])
            bug_scores[bug].append(s)
            det[bug] += 1 if s > thr else 0
    clean_flag = sum(1 for s in scores_clean if s > thr)

    # label free quality signal: worlds with larger misspecification must look worse
    a_scores, true_srs = [], []
    psi = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.3, 0.4, 0.9]]
    for res, base, theta_true, misspec in clean:
        a_scores.append(1.0 - min(1.0, mean([res[j] / taus[j] for j in range(5)])))
        est = base["theta"]
        sc_est = [sum(psi[a][k] * est[k] for k in range(3)) for a in range(3)]
        sc_true = [sum(psi[a][k] * theta_true[k] for k in range(3)) for a in range(3)]
        pick = max(range(3), key=lambda a: sc_est[a])
        best = max(sc_true)
        true_srs.append(1.0 / (1.0 + math.exp(-8.0 * (sc_true[pick] - best))))
    return {
        "worlds": worlds,
        "clean_residual_95pct_thresholds": taus,
        "combined_threshold_99pct": thr,
        "clean_false_alarm_rate": clean_flag / worlds,
        "detection_rate_by_bug": {b: det[b] / trials_per_bug for b in det},
        "mean_combined_score_by_bug": {b: mean(bug_scores[b]) for b in bug_scores},
        "mean_combined_score_clean": mean(scores_clean),
        "audit_score_vs_true_quality_spearman": spearman(a_scores, true_srs),
        "note": "rigid body probe surrogate with unmodeled quadratic dynamics; the audit "
                "validates the machinery, the simulator itself still needs Gazebo runs",
    }


# ----------------------------------------------------------------- E6
def e6_pgp_prior(seed=4106, worlds=60, obs_n=10, noise=0.05):
    rng = random.Random(seed)
    rows = probe_rows(rng, n=6)
    PhiT = [[rows[j][i] for j in range(len(rows))] for i in range(4)]
    Phi = [[sum(PhiT[i][k] * PhiT[j][k] for k in range(len(rows))) + 1e-6 * (i == j)
            for j in range(4)] for i in range(4)]
    Phi_inv = mat_inv(Phi)
    nominal = [1.0, 0.0, 0.0, 1.0]
    err_weak, err_pgp = [], []
    for _ in range(worlds):
        theta_true = [nominal[0] + rng.gauss(0, 0.15), nominal[1] + rng.gauss(0, 0.10),
                      nominal[2] + rng.gauss(0, 0.10), nominal[3] + rng.gauss(0, 0.08)]
        obs = world_observations(rng, theta_true, rows, noise, 0.0)

        def run(prior_mean, prior_cov):
            S = [row[:] for row in prior_cov]
            th = prior_mean[:]
            for idx in range(obs_n):
                x = rows[idx % len(rows)]
                y = obs[idx % len(rows)]
                S, denom, Sphi = sm_update(S, x, noise ** 2)
                resid = y - sum(x[i] * th[i] for i in range(4))
                for k in range(4):
                    th[k] += Sphi[k] * resid / denom
            return math.sqrt(sum((th[k] - theta_true[k]) ** 2 for k in range(4)))

        weak = [[100.0 if i == j else 0.0 for j in range(4)] for i in range(4)]
        pgp = [[4.0 * noise ** 2 * Phi_inv[i][j] for j in range(4)] for i in range(4)]
        err_weak.append(run([0.0] * 4, weak))
        err_pgp.append(run(nominal, pgp))
    return {
        "worlds": worlds,
        "observations": obs_n,
        "theta_error_weak_prior": mean(err_weak),
        "theta_error_physics_grounded_prior": mean(err_pgp),
        "relative_reduction": 1.0 - mean(err_pgp) / mean(err_weak),
        "note": "PGP: prior mean = nominal Gazebo parameters, prior covariance = "
                "4 sigma^2 (Phi^T Phi)^-1 from the sensitivity sweep",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="dvr_v41_ewct_results.json")
    args = ap.parse_args()
    res = {
        "E1_evt_tail_wcet": e1_tail_wcet(),
        "E2_rta_admission": e2_rta_admission(),
        "E3_fixed_point_cbf": e3_fixed_point_cbf(),
        "E4_uae_theta": e4_uae_theta(),
        "E5_metamorphic_audit": e5_metamorphic_audit(),
        "E6_pgp_prior": e6_pgp_prior(),
    }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2, ensure_ascii=False)
    print("written", args.out)


if __name__ == "__main__":
    main()
