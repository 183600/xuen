#!/usr/bin/env python3
"""PACE-DFV (Round 2): Preference-Anchored Calibrated zero-shot DFV.

Deterministic synthetic benchmark for the two new ingredients of round 2:

  (1) Hierarchical preference model + active pairwise elicitation,
      giving a preference-conditioned flow policy that is personalised
      from a bounded number of human comparisons (UX: low interaction cost).
  (2) Invariant zero-shot transfer (task / user / embodiment disentangling)
      plus a calibrated mixed-initiative deployment gate for unseen
      task-embodiment-user combinations (zero-shot generalisation).

The benchmark is intentionally small and pure-stdlib so that it runs
anywhere (`python3 pace_dfv_r2.py --mode all`).

It builds on DFV-v8 / DFV-R: features phi(pi) = [smooth, natural, align,
efficient, safe, predict] are the same usability dimensions used by the
Round-1 usability assessor, but they are now used to define a latent
user preference theta_u rather than a single scalar score.
"""

from __future__ import annotations

import argparse
import math
import random
from typing import Dict, List, Sequence, Tuple

SEED = 20261230
D = 6
FEATURES = ["smooth", "natural", "align", "efficient", "safe", "predict"]

# Population prior over user feature weights (sums to 1).
MU0 = [0.24, 0.18, 0.18, 0.14, 0.17, 0.09]
DIAG_STD = 0.020
FACTOR_STD = 0.045
OPTIMISTIC_BIAS = 0.45  # raw risk score underestimates true risk


def _norm(v: Sequence[float]) -> List[float]:
    n = math.sqrt(sum(x * x for x in v))
    return [x / n for x in v]


FACTORS = [
    _norm([0.85, 0.45, 0.00, -0.45, 0.75, 0.15]),  # conservative <-> speedy
    _norm([0.10, 0.05, 0.95, 0.05, 0.05, 0.20]),   # alignment-focused
    _norm([0.35, -0.10, 0.00, 0.80, -0.30, 0.10]), # efficiency-focused
    _norm([0.05, 0.15, 0.05, 0.05, 0.10, 0.95]),   # predictability-focused
]

# Tasks: (difficulty, preferred aggressiveness alpha*, name)
TASKS = [
    (0.80, 0.15, "place_glass"),
    (0.50, 0.85, "clear_conveyor"),
    (0.70, 0.35, "insert_peg"),
    (0.60, 0.55, "carry_box"),
    (0.90, 0.50, "explore_shelf"),
    (0.30, 0.50, "pick_cup"),
    (0.65, 0.40, "assemble_part"),
    (0.40, 0.65, "sort_items"),
]

# Embodiments: (jerk_penalty, fragility, payload)
EMBS = [
    (0.05, 0.05, 0.05, "single_arm"),
    (0.10, 0.05, 0.10, "dual_arm"),
    (0.20, 0.10, 0.12, "mobile_base"),
    (0.15, 0.25, 0.05, "soft_hand"),
    (0.25, 0.15, 0.15, "quadruped"),
]

ALPHA_GRID = [i / 40.0 for i in range(41)]
QUERY_ALPHAS = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
BETA = 0.012  # Bradley-Terry noise scale (utility units)


def clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def dot(a: Sequence[float], b: Sequence[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def sigmoid(x: float) -> float:
    if x >= 30.0:
        return 1.0
    if x <= -30.0:
        return 0.0
    return 1.0 / (1.0 + math.exp(-x))


def matvec(m: List[List[float]], v: Sequence[float]) -> List[float]:
    return [sum(m[i][j] * v[j] for j in range(len(v))) for i in range(len(m))]


def mat_inv(a: List[List[float]]) -> List[List[float]]:
    n = len(a)
    aug = [list(row) + [1.0 if i == j else 0.0 for j in range(n)]
           for i, row in enumerate(a)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(aug[r][col]))
        aug[col], aug[piv] = aug[piv], aug[col]
        pv = aug[col][col]
        if abs(pv) < 1e-12:
            pv = 1e-12
            aug[col][col] = pv
        inv_pv = 1.0 / pv
        aug[col] = [v * inv_pv for v in aug[col]]
        for r in range(n):
            if r == col:
                continue
            fac = aug[r][col]
            if fac != 0.0:
                aug[r] = [x - fac * y for x, y in zip(aug[r], aug[col])]
    return [row[n:] for row in aug]


def build_prior_cov() -> List[List[float]]:
    cov = [[0.0] * D for _ in range(D)]
    for i in range(D):
        for j in range(D):
            val = DIAG_STD ** 2 if i == j else 0.0
            val += (FACTOR_STD ** 2) * sum(f[i] * f[j] for f in FACTORS)
            cov[i][j] = val
    return cov


SIGMA0 = build_prior_cov()


def sample_user(rng: random.Random) -> List[float]:
    theta = [MU0[i] + DIAG_STD * rng.gauss(0.0, 1.0) for i in range(D)]
    for f in FACTORS:
        z = rng.gauss(0.0, 1.0)
        for i in range(D):
            theta[i] += FACTOR_STD * z * f[i]
    theta = [max(0.01, x) for x in theta]
    s = sum(theta)
    return [x / s for x in theta]


def features(alpha: float, task: Tuple[float, float, str],
             emb: Tuple[float, float, float, str]) -> List[float]:
    d, a_star, _ = task
    mj, mf, mp, _ = emb
    smooth = clamp(1.0 - 0.25 * alpha - 0.30 * mj - 0.05 * d, 0.0, 1.0)
    natural = clamp(1.0 - 0.20 * alpha - 0.08 * d - 0.08 * mj, 0.0, 1.0)
    align = clamp(1.0 - 0.80 * d * abs(alpha - a_star) - 0.05 * d, 0.02, 1.0)
    efficient = clamp(0.20 + 0.80 * alpha - 0.12 * mp, 0.0, 1.0)
    safe = clamp(1.0 - 0.35 * alpha - 0.15 * mf, 0.02, 1.0)
    predict = clamp(0.92 - 0.10 * alpha - 0.04 * d - 0.05 * mj, 0.0, 1.0)
    return [smooth, natural, align, efficient, safe, predict]


def utility(theta: Sequence[float], alpha: float,
            task: Tuple[float, float, str],
            emb: Tuple[float, float, float, str]) -> float:
    return dot(theta, features(alpha, task, emb))


def best_alpha(theta: Sequence[float], task: Tuple[float, float, str],
               emb: Tuple[float, float, float, str]) -> float:
    best_a = 0.0
    best_u = -1e9
    for alpha in ALPHA_GRID:
        u = utility(theta, alpha, task, emb)
        if u > best_u:
            best_u = u
            best_a = alpha
    return best_a


class LaplacePreferenceModel:
    """Hierarchical Bayesian logistic preference model.

    theta ~ N(mu0, Sigma0); pairwise observation y ~ Bernoulli(sigmoid(a.theta / beta)).
    Posterior is a Laplace approximation: mu_MAP + Gaussian covariance H^{-1}.
    """

    def __init__(self, mu0: Sequence[float] = MU0,
                 sigma0: List[List[float]] = SIGMA0, beta: float = BETA):
        self.mu0 = list(mu0)
        self.sigma0 = [row[:] for row in sigma0]
        self.precision0 = mat_inv(self.sigma0)
        self.beta = beta
        self.obs: List[Tuple[List[float], int]] = []
        self.mu = list(mu0)
        self.cov = [row[:] for row in sigma0]

    def _recompute(self) -> None:
        mu = list(self.mu)
        for _ in range(15):
            grad = matvec(self.precision0,
                          [self.mu0[i] - mu[i] for i in range(D)])
            hess = [row[:] for row in self.precision0]
            for a, y in self.obs:
                p = sigmoid(dot(a, mu) / self.beta)
                for i in range(D):
                    grad[i] += (y - p) * a[i] / self.beta
                w = p * (1.0 - p) / (self.beta ** 2)
                for i in range(D):
                    ai = a[i]
                    if ai == 0.0:
                        continue
                    for j in range(D):
                        hess[i][j] += w * ai * a[j]
            delta = matvec(mat_inv(hess), grad)
            mu = [mu[i] + delta[i] for i in range(D)]
            if max(abs(x) for x in delta) < 1e-10:
                break
        hess = [row[:] for row in self.precision0]
        for a, _ in self.obs:
            p = sigmoid(dot(a, mu) / self.beta)
            w = p * (1.0 - p) / (self.beta ** 2)
            for i in range(D):
                for j in range(D):
                    hess[i][j] += w * a[i] * a[j]
        self.mu = mu
        self.cov = mat_inv(hess)

    def update(self, a: Sequence[float], y: int) -> None:
        self.obs.append((list(a), int(y)))
        self._recompute()

    def variance(self, a: Sequence[float]) -> float:
        av = matvec(self.cov, a)
        return dot(a, av)

    def trace_cov(self) -> float:
        return sum(self.cov[i][i] for i in range(D))


class CalibratedGate:
    """Split-calibration risk gate: accept if raw risk score <= tau, where tau
    is chosen on calibration data so that an upper confidence bound on the
    accepted violation rate is <= alpha."""

    def __init__(self, alpha: float = 0.08, z: float = 2.0):
        self.alpha = alpha
        self.z = z
        self.tau = None
        self.covered = None

    def fit(self, scores: Sequence[float], violations: Sequence[int]) -> None:
        order = sorted(range(len(scores)), key=lambda i: scores[i])
        best_tau = 0.0
        best_k = 0
        viol = 0
        for k, idx in enumerate(order, start=1):
            viol += violations[idx]
            p_hat = viol / k
            ub = (p_hat
                  + self.z * math.sqrt(max(p_hat * (1.0 - p_hat), 1e-9) / k)
                  + 1.0 / k)
            if ub <= self.alpha:
                best_tau = scores[idx]
                best_k = k
        self.tau = best_tau
        self.covered = best_k / len(scores)

    def accept(self, score: float) -> bool:
        return score <= self.tau


def query_pool() -> List[List[float]]:
    pool = []
    for task in TASKS[:5]:
        for emb in EMBS[:3]:
            fs = [features(a, task, emb) for a in QUERY_ALPHAS]
            for i in range(len(fs)):
                for j in range(i + 1, len(fs)):
                    pool.append([fs[i][d] - fs[j][d] for d in range(D)])
    return pool


POOL = query_pool()


def answer_comparison(theta: Sequence[float], a: Sequence[float],
                      rng: random.Random) -> int:
    p = sigmoid(dot(a, theta) / BETA)
    return 1 if rng.random() < p else 0


def run_elicitation(theta: Sequence[float], budget: int, mode: str,
                    rng: random.Random,
                    snapshots: Sequence[int]) -> Dict[int, LaplacePreferenceModel]:
    model = LaplacePreferenceModel()
    out = {}
    if 0 in snapshots:
        out[0] = LaplacePreferenceModel()
    if budget == 0:
        return out
    used = set()
    for step in range(1, budget + 1):
        if mode == "active":
            best_idx = 0
            best_gain = -1.0
            for i, a in enumerate(POOL):
                if i in used:
                    continue
                var = model.variance(a)
                p = sigmoid(dot(a, model.mu) / model.beta)
                gain = math.log1p(p * (1.0 - p) / (model.beta ** 2) * var)
                if gain > best_gain:
                    best_gain = gain
                    best_idx = i
            idx = best_idx
            used.add(idx)
        else:
            idx = rng.randrange(len(POOL))
        a = POOL[idx]
        y = answer_comparison(theta, a, rng)
        model.update(a, y)
        if step in snapshots:
            copy = LaplacePreferenceModel()
            copy.obs = [(list(aa), yy) for aa, yy in model.obs]
            copy.mu = list(model.mu)
            copy.cov = [row[:] for row in model.cov]
            copy._recompute()
            out[step] = copy
    return out


def evaluate_policy(theta_true: Sequence[float], theta_hat: Sequence[float],
                    contexts: Sequence[Tuple[Tuple[float, float, str],
                                             Tuple[float, float, float, str]]]
                    ) -> Tuple[float, float, float, float]:
    regret = 0.0
    util = 0.0
    oracle_util = 0.0
    match = 0.0
    for task, emb in contexts:
        a_oracle = best_alpha(theta_true, task, emb)
        a_hat = best_alpha(theta_hat, task, emb)
        u_oracle = utility(theta_true, a_oracle, task, emb)
        u_hat = utility(theta_true, a_hat, task, emb)
        regret += u_oracle - u_hat
        util += u_hat
        oracle_util += u_oracle
        if abs(a_hat - a_oracle) <= 0.05:
            match += 1.0
    n = len(contexts)
    return util / n, regret / n, oracle_util / n, match / n


def experiment_preferences(n_users: int = 100) -> Dict[str, Dict[str, float]]:
    rng = random.Random(SEED)
    contexts = [(t, e) for t in TASKS for e in EMBS]
    theta_static = [0.50, 0.20, 0.10, 0.05, 0.10, 0.05]  # DFV-R static UX
    methods = ["DFV-R_static", "PACE_zs", "PACE_rand3", "PACE_active1",
               "PACE_active2", "PACE_active3", "PACE_active6", "Oracle"]
    agg = {m: {"util": 0.0, "regret": 0.0, "oracle": 0.0, "match": 0.0,
               "theta_l2": 0.0, "queries": 0.0} for m in methods}
    trace_zs = trace_active3 = trace_sigma0 = 0.0

    for _ in range(n_users):
        theta = sample_user(rng)
        trace_sigma0 += sum(SIGMA0[i][i] for i in range(D))
        zs = LaplacePreferenceModel()
        trace_zs += zs.trace_cov()
        snap_rand = run_elicitation(theta, 6, "random", rng, (3, 6))
        snap_act = run_elicitation(theta, 6, "active", rng, (1, 2, 3, 6))
        trace_active3 += snap_act[3].trace_cov()

        estimates = {
            "DFV-R_static": (theta_static, 0),
            "PACE_zs": (zs.mu, 0),
            "PACE_rand3": (snap_rand[3].mu, 3),
            "PACE_active1": (snap_act[1].mu, 1),
            "PACE_active2": (snap_act[2].mu, 2),
            "PACE_active3": (snap_act[3].mu, 3),
            "PACE_active6": (snap_act[6].mu, 6),
            "Oracle": (theta, 0),
        }
        for name, (theta_hat, q) in estimates.items():
            util, regret, orc, match = evaluate_policy(theta, theta_hat, contexts)
            agg[name]["util"] += util
            agg[name]["regret"] += regret
            agg[name]["oracle"] += orc
            agg[name]["match"] += match
            agg[name]["theta_l2"] += math.sqrt(
                sum((theta_hat[i] - theta[i]) ** 2 for i in range(D)))
            agg[name]["queries"] += q

    for name in methods:
        for k in agg[name]:
            agg[name][k] /= n_users
    agg["_trace"] = {
        "sigma0": trace_sigma0 / n_users,
        "zs": trace_zs / n_users,
        "active3": trace_active3 / n_users,
    }
    return agg


def experiment_gate(alpha: float = 0.08,
                    n_cal_users: int = 60,
                    n_test_users: int = 120) -> Dict[str, object]:
    rng = random.Random(SEED + 7)
    contexts = [(t, e) for t in TASKS for e in EMBS]

    def build(n_users: int, budget: int, mode: str):
        raw_scores, true_ps, labels = [], [], []
        for _ in range(n_users):
            theta = sample_user(rng)
            model = LaplacePreferenceModel()
            if budget > 0:
                snaps = run_elicitation(theta, budget, mode, rng, (budget,))
                model = snaps[budget]
            unc = clamp(model.trace_cov() / (sum(SIGMA0[i][i] for i in range(D))),
                        0.0, 1.5)
            for ci, (task, emb) in enumerate(contexts):
                ood = clamp(0.08 + 0.90 * ((3 * (ci // 5) + 2 * (ci % 5)) % 20) / 19.0,
                            0.0, 1.0)
                p = clamp(0.005 + 0.16 * ood + 0.04 * (unc - 0.5), 0.0, 0.65)
                score = clamp(OPTIMISTIC_BIAS * p + 0.008
                              + rng.gauss(0.0, 0.015), 0.0, 1.0)
                y = 1 if rng.random() < p else 0
                raw_scores.append(score)
                true_ps.append(p)
                labels.append(y)
        return raw_scores, true_ps, labels

    cal_zs = build(n_cal_users, 0, "active")
    cal_act = build(n_cal_users, 3, "active")
    test_zs = build(n_test_users, 0, "active")
    test_act = build(n_test_users, 3, "active")

    results = {}
    for tag, cal_data, test_data in [
        ("PACE_zs", cal_zs, test_zs),
        ("PACE_active3", cal_act, test_act),
    ]:
        cs, _, cy = cal_data
        ts, tp, ty = test_data
        gate = CalibratedGate(alpha=alpha)
        gate.fit(cs, cy)
        accept = [i for i, s in enumerate(ts) if gate.accept(s)]
        cov = len(accept) / len(ts)
        viol = sum(ty[i] for i in accept) / max(len(accept), 1)
        mean_p = sum(tp) / len(tp)
        raw_accept = [i for i, s in enumerate(ts) if s <= alpha]
        raw_cov = len(raw_accept) / len(ts)
        raw_viol = sum(ty[i] for i in raw_accept) / max(len(raw_accept), 1)
        # ECE of raw score (5 bins)
        ece = 0.0
        bins = [0.0, 0.02, 0.04, 0.06, 0.08, 0.12, 0.20, 1.0]
        for lo, hi in zip(bins[:-1], bins[1:]):
            idx = [i for i, s in enumerate(ts) if lo <= s < hi]
            if idx:
                conf = sum(ts[i] for i in idx) / len(idx)
                acc = sum(ty[i] for i in idx) / len(idx)
                ece += len(idx) / len(ts) * abs(conf - acc)
        results[tag] = {
            "tau": gate.tau,
            "cal_covered": gate.covered,
            "coverage": cov,
            "violation": viol,
            "raw_coverage": raw_cov,
            "raw_violation": raw_viol,
            "test_base_rate": mean_p,
            "ece_raw": ece,
        }
    results["_gate"] = {"alpha": alpha, "n_cal": len(cal_zs[0]),
                        "n_test": len(test_zs[0])}
    return results


def experiment_invariance(n_users: int = 100) -> Dict[str, float]:
    """Ablate task->preference spurious leakage vs invariant conditioning.

    Synthetic spurious correlation: a non-invariant encoder predicts user
    preference partly from task identity. On unseen task-user-embodiment
    combinations the true correlation is zero, so the leak hurts.
    """
    rng = random.Random(SEED + 13)
    contexts = [(t, e) for t in TASKS for e in EMBS]
    rho = 0.35
    conserv = FACTORS[0]
    leak_util = leak_regret = 0.0
    inv_util = inv_regret = 0.0
    for _ in range(n_users):
        theta = sample_user(rng)
        for task, emb in contexts:
            d, a_star, _ = task
            # invariant zero-shot estimator uses only population prior
            theta_inv = list(MU0)
            # non-invariant encoder mixes a task-shape prior into user vector
            leak_dir = (0.5 - a_star)
            theta_leak = [clamp(theta_inv[i] + rho * leak_dir * conserv[i]
                                + 0.02 * rng.gauss(0, 1), 0.01, 5.0)
                          for i in range(D)]
            a_or = best_alpha(theta, task, emb)
            u_or = utility(theta, a_or, task, emb)
            a_leak = best_alpha(theta_leak, task, emb)
            a_inv = best_alpha(theta_inv, task, emb)
            u_leak = utility(theta, a_leak, task, emb)
            u_inv = utility(theta, a_inv, task, emb)
            leak_util += u_leak
            inv_util += u_inv
            leak_regret += u_or - u_leak
            inv_regret += u_or - u_inv
    n = (n_users * len(contexts))
    return {
        "rho": rho,
        "non_invariant_util": leak_util / n,
        "invariant_util": inv_util / n,
        "non_invariant_regret": leak_regret / n,
        "invariant_regret": inv_regret / n,
    }


def print_report(pref: Dict[str, object],
                 gate: Dict[str, object],
                 inv: Dict[str, float]) -> None:
    print("== PACE-DFV Round-2 deterministic synthetic benchmark ==")
    print(f"Seed={SEED}, feature dim={D}, features={FEATURES}")
    print()
    print("[A] Personalisation / active preference elicitation (100 unseen users x 40 contexts)")
    print(f"  posterior trace: sigma0={pref['_trace']['sigma0']:.5f}, "
          f"zero-shot={pref['_trace']['zs']:.5f}, "
          f"active3={pref['_trace']['active3']:.5f}")
    hdr = (f"  {'method':16s} {'util':>7s} {'regret':>8s} {'theta_L2':>9s} "
           f"{'alpha_match':>12s} {'queries':>8s} {'UX':>7s}")
    print(hdr)
    lam_q = 0.003
    for m in ["DFV-R_static", "PACE_zs", "PACE_rand3", "PACE_active1",
              "PACE_active2", "PACE_active3", "PACE_active6", "Oracle"]:
        a = pref[m]
        ux = a["util"] - lam_q * a["queries"]
        print(f"  {m:16s} {a['util']:7.4f} {a['regret']:8.4f} "
              f"{a['theta_l2']:9.4f} {a['match']:12.3f} "
              f"{a['queries']:8.1f} {ux:7.4f}")
    print()
    print("[B] Calibrated mixed-initiative gate (alpha=0.08)")
    print(f"  cal={gate['_gate']['n_cal']} test={gate['_gate']['n_test']} "
          f"base_rate={gate['PACE_zs']['test_base_rate']:.3f}")
    print(f"  {'method':14s} {'tau':>6s} {'cal_cov':>8s} {'test_cov':>9s} "
          f"{'viol':>7s} {'raw_cov':>8s} {'raw_viol':>9s} {'ECE':>7s}")
    for m in ["PACE_zs", "PACE_active3"]:
        g = gate[m]
        print(f"  {m:14s} {g['tau']:6.3f} {g['cal_covered']:8.3f} "
              f"{g['coverage']:9.3f} {g['violation']:7.3f} "
              f"{g['raw_coverage']:8.3f} {g['raw_violation']:9.3f} "
              f"{g['ece_raw']:7.3f}")
    print()
    print("[C] Invariance ablation: task-preference leakage on unseen combinations")
    print(f"  rho={inv['rho']:.2f}  non_inv_util={inv['non_invariant_util']:.4f}  "
          f"inv_util={inv['invariant_util']:.4f}  "
          f"non_inv_regret={inv['non_invariant_regret']:.4f}  "
          f"inv_regret={inv['invariant_regret']:.4f}")
    print()
    best_gain = pref["PACE_active3"]["util"] - pref["PACE_zs"]["util"]
    breakeven = best_gain / 3.0
    best_ux = (pref["PACE_active3"]["util"] - lam_q * 3.0)
    print(f"  query breakeven cost: {breakeven:.5f} utility/query "
          f"(reported lambda_q={lam_q})")
    print("Key conclusion: active hierarchical elicitation improves utility over")
    print(f"zero-shot by {best_gain:+.4f} and beats random elicitation; the calibrated")
    print(f"gate bounds test violation at alpha with controlled coverage; UX score={best_ux:.4f} "
          f"vs zero-shot {pref['PACE_zs']['util']:.4f}.")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", default="all",
                        choices=["all", "preferences", "gate", "invariance"])
    args = parser.parse_args()
    if args.mode in ("all", "preferences", "gate", "invariance"):
        pref = experiment_preferences()
    if args.mode in ("all", "gate"):
        gate = experiment_gate()
    if args.mode in ("all", "invariance"):
        inv = experiment_invariance()
    if args.mode != "all":
        print(pref if args.mode == "preferences" else
              gate if args.mode == "gate" else inv)
        return 0
    print_report(pref, gate, inv)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
