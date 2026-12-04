"""Synthetic mechanism check for UB-P-GLR (UB-B18 round 1: leaderboard / whole-body control / 3D perception).

NOT benchmark evidence.  Isolates one question:
  Can a whole-body skill leaderboard that fuses offline / simulated / real duel
  evidence keep its false-discovery rate (FDR of "declare a challenger better
  than the reference") under control when the channels are NOT independent
  (same-source logs / distribution shift), and can it spend fewer real-robot
  duel episodes than the naive proxy leaderboard?

Generative model (declared, not fit):
  - K candidates.  One true champion; the gap g2 to the runner-up is drawn from
    {0.02 (15%), 0.06 (25%), 0.15 (60%)}; lower ranks are farther apart.
    Candidate 0 is a random candidate and is used as the fixed reference r.
  - Benchmark scene set S with per-scene difficulty d_s ~ N(0, sigma_d^2).
    EVERY candidate is evaluated on the SAME scene set (common random numbers),
    so cross-candidate contrasts cancel d_s (paired design).
  - Channel off : observational proxy,
        lambda_hat_off_k = lambda_k + beta * (v_k - mean(v)) + rho_s * eta_k
                          + sqrt(1-rho_s^2) * eps_k,  sd(eta)=sd(eps)=SE_off
    v_k = perception dependence of candidate k (offline dataset has a different
    occlusion composition -> compositional bias); eta_k is a shock shared with
    the sim channel (same-source logs) -> cross-channel dependence.
  - Channel sim : n_sim episodes on simulated scenes; estimate + rho_s * eta_k.
  - Channel real: n_real episodes on real scenes, unbiased.
  - Regimes    : clean / same_source / shift.

Truth for challenger k vs reference r=0:  H0_k : lambda_k <= lambda_0 (one-sided).
"""
import json
import math
import os
import random
import statistics

# --------------------------------------------------------------------------
# statistics helpers (pure python)
# --------------------------------------------------------------------------
def norm_sf(z):
    return 0.5 * math.erfc(z / math.sqrt(2.0))


def norm_cdf(z):
    return 0.5 * math.erfc(-z / math.sqrt(2.0))


def _betacf(a, b, x):
    MAXIT, EPS, FPMIN = 300, 3e-14, 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < FPMIN:
        d = FPMIN
    d = 1.0 / d
    h = d
    for m in range(1, MAXIT + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN:
            d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN:
            c = FPMIN
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN:
            d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN:
            c = FPMIN
        d = 1.0 / d
        de = d * c
        h *= de
        if abs(de - 1.0) < EPS:
            break
    return h


def _betai(a, b, x):
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    bt = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
                   + a * math.log(x) + b * math.log(1.0 - x))
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def t_sf(t, df):
    """One-sided upper tail P(T > t) for Student-t with df degrees of freedom."""
    if df <= 0:
        return 1.0
    x = df / (df + t * t)
    tail = 0.5 * _betai(df / 2.0, 0.5, x)
    return tail if t > 0 else 1.0 - tail


def paired_p(diffs):
    """One-sided paired t-test for mean(diff) > 0.  Returns (mean, t, p)."""
    n = len(diffs)
    m = sum(diffs) / n
    var = sum((d - m) ** 2 for d in diffs) / (n - 1) if n > 1 else 0.0
    if var <= 0.0:
        if m > 0:
            return m, float("inf"), 0.0
        if m < 0:
            return m, float("-inf"), 1.0
        return m, 0.0, 0.5
    se = math.sqrt(var / n)
    t = m / se
    return m, t, t_sf(t, n - 1)


def bh(pvals, alpha):
    """Benjamini-Hochberg.  Returns the set of rejected indices."""
    m = len(pvals)
    order = sorted(range(m), key=lambda i: pvals[i])
    k_max = 0
    for rank, i in enumerate(order, start=1):
        if pvals[i] <= alpha * rank / m:
            k_max = rank
    return set(order[:k_max])


def pearson(xs, ys):
    n = len(xs)
    if n < 3:
        return 0.0
    mx, my = sum(xs) / n, sum(ys) / n
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    if sxx <= 0 or syy <= 0:
        return 0.0
    return sxy / math.sqrt(sxx * syy)


# --------------------------------------------------------------------------
# generative model
# --------------------------------------------------------------------------
K = 8
ALPHA = 0.20
SE_OFF = 0.03
N_SIM = 400
N_REAL = 24
TOP_R = 4
SIGMA_D = 0.18
W_OFF, W_SIM, W_REAL = 0.4, 0.7, 1.0
CH_PAIRS = ((0, 1), (0, 2), (1, 2))


def make_lambdas(rng):
    """One champion, runner-up gap g2, lower ranks spaced out."""
    g2 = rng.choice([0.02, 0.06, 0.15]) if rng.random() < 0.15 else \
        (0.06 if rng.random() < 0.25 / 0.85 else 0.15)
    top = 0.80
    vals = [top, top - g2]
    step = 0.10
    while len(vals) < K:
        vals.append(max(0.08, vals[-1] - step * rng.uniform(0.7, 1.3)))
        step += 0.02
    rng.shuffle(vals)
    return vals


def episode_matrix(rng, lambdas, n, diff_bias=0.0, sigma_d=SIGMA_D):
    """Evaluate every candidate on the same n scenes (common random numbers)."""
    out = []
    for _ in range(n):
        d = rng.gauss(0.0, sigma_d) + diff_bias
        row = []
        for lam in lambdas:
            p = min(1.0, max(0.0, lam + d))
            row.append(1 if rng.random() < p else 0)
        out.append(row)
    return out


def channel_estimate(matrix, ref):
    """Paired contrast of each candidate against the reference."""
    means, ps, ses = [], [], []
    for k in range(K):
        diffs = [row[k] - row[ref] for row in matrix]
        m, t, p = paired_p(diffs)
        var = sum((d - m) ** 2 for d in diffs) / (len(diffs) - 1)
        means.append(m)
        ps.append(p)
        ses.append(math.sqrt(var / len(diffs)))
    return means, ps, ses


def trial(rng, regime, cfg):
    """One leaderboard refresh round: ground truth + three channels."""
    lambdas = make_lambdas(rng)
    v = [rng.uniform(0.0, 1.0) for _ in range(K)]
    vbar = sum(v) / K
    ref = 0

    beta, rho_s, sim_bias_frac, sim_diff_bias = cfg[regime]
    eta = [rng.gauss(0.0, SE_OFF) for _ in range(K)]
    off_hat, off_p, off_se = [], [], []
    for k in range(K):
        bias = beta * (v[k] - vbar)
        shock = rho_s * eta[k]
        eps = math.sqrt(max(0.0, 1.0 - rho_s ** 2)) * rng.gauss(0.0, SE_OFF)
        est = lambdas[k] + bias + shock + eps
        off_hat.append(est)
        # nominal SE of the off-channel contrast (independent-error assumption)
        se = SE_OFF * math.sqrt(2.0)
        off_se.append(se)
        z = (est - off_hat[ref]) / se if k != ref else 0.0
        off_p.append(norm_sf(z) if k != ref else 0.5)

    sim_mat = episode_matrix(rng, lambdas, N_SIM, diff_bias=sim_diff_bias)
    sim_hat, sim_p, sim_se = channel_estimate(sim_mat, ref)
    for k in range(K):
        sim_hat[k] += sim_bias_frac * beta * (v[k] - vbar) + rho_s * eta[k]
        if k != ref:
            z = (sim_hat[k] - sim_hat[ref]) / (sim_se[k] + sim_se[ref])
            sim_p[k] = norm_sf(z)

    real_mat = episode_matrix(rng, lambdas, N_REAL)
    real_hat, real_p, real_se = channel_estimate(real_mat, ref)

    truth = {
        "lambdas": lambdas,
        "ref": ref,
        "null": [k != ref and lambdas[k] <= lambdas[ref] for k in range(K)],
        "argmax": max(range(K), key=lambda k: lambdas[k]),
    }
    data = {
        "off_hat": off_hat, "off_p": off_p, "off_se": off_se,
        "sim_hat": sim_hat, "sim_p": sim_p, "sim_se": sim_se,
        "real_hat": real_hat, "real_p": real_p, "real_se": real_se,
        "sim_mat": sim_mat, "real_mat": real_mat,
    }
    return truth, data


# --------------------------------------------------------------------------
# decision rules
# --------------------------------------------------------------------------
def combine_brown(zs, rho):
    """Brown-style combination with an estimated correlation matrix."""
    w = [W_OFF, W_SIM, W_REAL]
    num = sum(wi * zi for wi, zi in zip(w, zs))
    var = sum(wi * wi for wi in w)
    for (i, j), rij in rho.items():
        var += 2.0 * w[i] * w[j] * rij
    var = max(var, 1e-9)
    return num / math.sqrt(var)


def shrunk_rho(buffer, kappa=5.0):
    """Online dependence tracker: shrunk Pearson correlation per channel pair."""
    rho = {}
    for (i, j) in CH_PAIRS:
        xs = [row[i] for row in buffer]
        ys = [row[j] for row in buffer]
        r = pearson(xs, ys) if len(buffer) >= 10 else 0.0
        shrink = len(buffer) / (len(buffer) + kappa)
        rho[(i, j)] = max(-0.95, min(0.95, r * shrink))
    return rho


def rule_proxy(truth, data, state):
    """R0: rank by the offline proxy only, no testing, no real duels."""
    k = max(range(K), key=lambda i: data["off_hat"][i])
    return {"disc": set(), "champ": k, "real_episodes": 0}


def rule_b17(truth, data, state):
    """R1: UB-B17-Iter1 cross-layer consistency (95% CI excludes 0 in both
    off and sim, same sign), no multiplicity control, no real channel."""
    disc = set()
    for k in range(K):
        if k == truth["ref"]:
            continue
        zoff = (data["off_hat"][k] - data["off_hat"][truth["ref"]]) / data["off_se"][k]
        zsim = (data["sim_hat"][k] - data["sim_hat"][truth["ref"]]) / \
            (data["sim_se"][k] + data["sim_se"][truth["ref"]])
        if zoff > 1.96 and zsim > 1.96:
            disc.add(k)
    comb = {k: (data["off_hat"][k] + data["sim_hat"][k]) / 2.0 for k in range(K)}
    champ = max(list(disc) + [truth["ref"]], key=lambda k: comb[k])
    return {"disc": disc, "champ": champ, "real_episodes": 0}


def rule_b17_real(truth, data, state):
    """R2: R1 + real channel confirmation for the promoted set."""
    prelim = rule_b17(truth, data, state)
    disc = set()
    episodes = 0
    for k in prelim["disc"]:
        episodes += N_REAL
        zreal = (data["real_hat"][k] - data["real_hat"][truth["ref"]]) / \
            (data["real_se"][k] + data["real_se"][truth["ref"]])
        if zreal > 1.96:
            disc.add(k)
    comb = {k: (data["off_hat"][k] + data["sim_hat"][k] + data["real_hat"][k]) / 3.0
            for k in range(K)}
    champ = max(list(disc) + [truth["ref"]], key=lambda k: comb[k])
    return {"disc": disc, "champ": champ, "real_episodes": episodes}


def _filtered(data):
    """Pre-filter (data-driven): top-r challengers by the sim channel."""
    order = sorted((k for k in range(K)), key=lambda k: data["sim_hat"][k],
                   reverse=True)
    return set(order[:TOP_R])


def rule_iu(truth, data, state):
    """R3: intersection-union fusion (valid under arbitrary dependence),
    Bonferroni over the challenger family, real channel for the pre-filter."""
    ref = truth["ref"]
    filt = _filtered(data)
    disc = set()
    episodes = 0
    thr = ALPHA / (K - 1)
    for k in sorted(filt):
        if k == ref:
            continue
        episodes += N_REAL
        ps = [data["off_p"][k], data["sim_p"][k], data["real_p"][k]]
        if all(p <= thr for p in ps):
            disc.add(k)
    comb = {k: (W_OFF * data["off_hat"][k] + W_SIM * data["sim_hat"][k]
                + W_REAL * data["real_hat"][k]) for k in range(K)}
    champ = max(list(disc) + [ref], key=lambda k: comb[k])
    return {"disc": disc, "champ": champ, "real_episodes": episodes}


def _brown_rule(truth, data, state, product=False):
    ref = truth["ref"]
    filt = _filtered(data)
    ps = [1.0] * K
    zbuf = []
    comb = {k: 0.0 for k in range(K)}
    episodes = 0
    for k in sorted(filt):
        if k == ref:
            continue
        episodes += N_REAL
        zoff = (data["off_hat"][k] - data["off_hat"][ref]) / data["off_se"][k]
        zsim = (data["sim_hat"][k] - data["sim_hat"][ref]) / \
            (data["sim_se"][k] + data["sim_se"][ref])
        zreal = (data["real_hat"][k] - data["real_hat"][ref]) / \
            (data["real_se"][k] + data["real_se"][ref])
        zs = [zoff, zsim, zreal]
        zbuf.append(zs)
        if product:
            pv = [max(data["off_p"][k], 1e-12), max(data["sim_p"][k], 1e-12),
                  max(data["real_p"][k], 1e-12)]
            e = 1.0 / (pv[0] * pv[1] * pv[2])
            ps[k] = min(1.0, 1.0 / max(e, 1.0 / 1e12))
        else:
            rho = shrunk_rho(state["buffer"])
            zc = combine_brown(zs, rho)
            ps[k] = norm_sf(zc)
        comb[k] = W_OFF * data["off_hat"][k] + W_SIM * data["sim_hat"][k] \
            + W_REAL * data["real_hat"][k]
    state["buffer"].extend(zbuf)
    if len(state["buffer"]) > 200:
        state["buffer"] = state["buffer"][-200:]
    disc = set(k for k in bh(ps, ALPHA) if k != ref)
    champ = max(list(disc) + [ref], key=lambda k: comb[k] if comb[k] != 0.0
                else data["sim_hat"][k])
    return {"disc": disc, "champ": champ, "real_episodes": episodes}


def rule_dalf(truth, data, state):
    """R4: proposed Dependence-Aware Leaderboard Fusion (Brown + online rho
    estimate + BH), with a conservative IU fallback while the dependence
    estimate is still warming up."""
    if len(state["buffer"]) < 30:
        return rule_iu(truth, data, state)
    return _brown_rule(truth, data, state, product=False)


def rule_prod(truth, data, state):
    """R5: e-value product + e-BH (valid ONLY under conditional independence)."""
    return _brown_rule(truth, data, state, product=True)


RULES = [
    ("proxy", rule_proxy),
    ("b17_consistency", rule_b17),
    ("b17_plus_real", rule_b17_real),
    ("iu_fusion", rule_iu),
    ("dalf_brown_bh", rule_dalf),
    ("prod_evalue_ebh", rule_prod),
]


def run_regime(regime, cfg, trials=600, seed=17):
    out = {}
    for name, fn in RULES:
        state = {"buffer": []}
        fdp, disc_count, champ_ok, episodes, disc_true = [], [], [], [], []
        for t in range(trials):
            rng = random.Random(seed * 1000003 + t * 97 + hash(regime) % 1000)
            truth, data = trial(rng, regime, cfg)
            res = fn(truth, data, state)
            nulls = truth["null"]
            d = res["disc"]
            false = sum(1 for k in d if nulls[k])
            fdp.append(false / len(d) if d else 0.0)
            disc_count.append(len(d))
            disc_true.append(len(d) - false)
            champ_ok.append(1.0 if res["champ"] == truth["argmax"] else 0.0)
            episodes.append(res["real_episodes"])
        out[name] = {
            "fdr_mean": statistics.fmean(fdp),
            "fdp_mean": statistics.fmean(fdp),
            "disc_rate": statistics.fmean([1 if c > 0 else 0 for c in disc_count]),
            "discoveries_per_trial": statistics.fmean(disc_count),
            "true_discoveries_per_trial": statistics.fmean(disc_true),
            "champion_accuracy": statistics.fmean(champ_ok),
            "real_episodes_per_trial": statistics.fmean(episodes),
        }
    return out


def rank_inversion(cfg, trials=600, seed=23):
    """Kendall-style agreement between the sim-channel ranking and the
    real-channel ranking (both evaluated on the same candidates)."""
    inv, taus = [], []
    for t in range(trials):
        rng = random.Random(seed * 7919 + t)
        truth, data = trial(rng, "clean", cfg)
        sim_order = sorted(range(K), key=lambda k: data["sim_hat"][k])
        real_order = sorted(range(K), key=lambda k: data["real_hat"][k])
        concordant = discordant = 0
        for i in range(K):
            for j in range(i + 1, K):
                s = sim_order.index(i) - sim_order.index(j)
                r = real_order.index(i) - real_order.index(j)
                if s * r > 0:
                    concordant += 1
                elif s * r < 0:
                    discordant += 1
        tot = concordant + discordant
        tau = (concordant - discordant) / tot if tot else 1.0
        taus.append(tau)
        inv.append(1.0 if tau < 0 else 0.0)
    return {"kendall_tau_mean": statistics.fmean(taus),
            "rank_inversion_rate": statistics.fmean(inv)}


def paired_vs_unpaired(gap=0.12, n_list=(20, 40, 80, 160, 320), trials=400,
                       seed=31):
    """Power of detecting a true gap under the paired (common random numbers)
    benchmark design vs an unpaired design (independent scenes per candidate)."""
    paired_power, unpaired_power = {}, {}
    for n in n_list:
        pw, uw = [], []
        for t in range(trials):
            rng = random.Random(seed * 131 + n * 17 + t)
            d = rng.gauss(0.0, SIGMA_D)
            lam_a, lam_b = 0.5 + gap / 2.0, 0.5 - gap / 2.0
            diffs = []
            for _ in range(n):
                pa = min(1.0, max(0.0, lam_a + d))
                pb = min(1.0, max(0.0, lam_b + d))
                diffs.append((1 if rng.random() < pa else 0)
                             - (1 if rng.random() < pb else 0))
            _, _, p = paired_p(diffs)
            pw.append(1.0 if p <= 0.05 else 0.0)
            # unpaired: independent scenes, independent Bernoulli samples
            sa = sum(1 for _ in range(n)
                     if rng.random() < min(1.0, max(0.0, lam_a + rng.gauss(0.0, SIGMA_D))))
            sb = sum(1 for _ in range(n)
                     if rng.random() < min(1.0, max(0.0, lam_b + rng.gauss(0.0, SIGMA_D))))
            pa2, pb2 = sa / n, sb / n
            se = math.sqrt(max(1e-12, pa2 * (1 - pa2) / n + pb2 * (1 - pb2) / n))
            z = (pa2 - pb2) / se
            uw.append(1.0 if norm_sf(z) <= 0.05 else 0.0)
        paired_power[n] = statistics.fmean(pw)
        unpaired_power[n] = statistics.fmean(uw)
    return {"gap": gap, "paired_power": paired_power,
            "unpaired_power": unpaired_power}


def main():
    cfg = {
        "clean":       (0.00, 0.0, 0.0, 0.00),
        "same_source": (0.05, 0.8, 1.0, 0.02),
        "shift":       (0.10, 0.2, 0.2, 0.05),
    }
    results = {
        "config": {
            "K": K, "alpha": ALPHA, "SE_OFF": SE_OFF, "N_SIM": N_SIM,
            "N_REAL": N_REAL, "TOP_R": TOP_R, "sigma_d": SIGMA_D,
            "weights": {"off": W_OFF, "sim": W_SIM, "real": W_REAL},
            "regimes": {k: {"beta": v[0], "rho_shared": v[1],
                            "sim_bias_frac": v[2], "sim_diff_bias": v[3]}
                        for k, v in cfg.items()},
            "trials_per_cell": 600,
        },
        "leaderboard": {regime: run_regime(regime, cfg) for regime in cfg},
        "rank_inversion_clean": rank_inversion(cfg),
        "paired_vs_unpaired": paired_vs_unpaired(),
    }
    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "glr_results.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2, sort_keys=True)

    for regime, cells in results["leaderboard"].items():
        print(f"\n=== regime: {regime} ===")
        hdr = f"{'rule':<20}{'FDR':>8}{'disc/trial':>12}{'trueDisc':>10}" \
              f"{'champAcc':>10}{'realEp':>9}"
        print(hdr)
        for name, c in cells.items():
            print(f"{name:<20}{c['fdr_mean']:>8.3f}"
                  f"{c['discoveries_per_trial']:>12.2f}"
                  f"{c['true_discoveries_per_trial']:>10.2f}"
                  f"{c['champion_accuracy']:>10.3f}"
                  f"{c['real_episodes_per_trial']:>9.1f}")
    print("\nrank inversion (clean):", results["rank_inversion_clean"])
    print("paired vs unpaired power:",
          json.dumps(results["paired_vs_unpaired"], indent=1))
    print("\nwrote", out_path)


if __name__ == "__main__":
    main()
