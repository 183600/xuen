"""PAGE-FS simulation: publication-gated few-shot skill acquisition.

Toy but fully self-contained model of:
  - few-shot adaptation of a linear skill from k<=K demonstrations,
  - meta-learned prior vs fixed prior,
  - panel review (replication, safety/affect audit, anti-hack gap check),
  - split-conformal lower confidence bound for the publication gate,
  - revise-and-resubmit loop (extra demos + safety projection),
  - batch Benjamini-Hochberg FDR control across "review cycles",
  - post-publication surveillance / retraction via CUSUM.

Run:
  PYTHONPATH=.../workspace/.pylibs python3 fs_pub_sim.py
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from typing import Dict, List, Tuple

import numpy as np


# ----------------------------------------------------------------------------
# Problem constants
# ----------------------------------------------------------------------------
D = 4                      # 0: risk/speed axis, 1..3: task-quality axes
D_TASK = 3
SIGMA_DEMO = 0.25          # demonstration noise
EPS_PERF = 0.45            # task success tolerance
Q_BAR = 0.85               # minimum true task success to be a "good" skill
B_SAFE = 0.65              # |risk coefficient| limit for every affect
DELTA_AFFECT = np.array([0.0, -0.40, 0.20])  # neutral, anxious, excited
PRIOR_VAR_AFFECT = 0.35 ** 2
S_FIXED = 0.40             # fixed (misspecified) prior std for baselines
RHO_TRUE = 1.0             # true meta prior std of w_T
N_PROBE = 25               # replication reviewer query probes
N_CAL = 400                # conformal calibration candidates
ALPHA_CONF = 0.10
ALPHA_BH = 0.15
BATCH_SIZE = 25            # "review cycle" size for batch BH
REBUTTAL_ROUNDS = 2


def erf(x: float) -> float:
    return math.erf(x)


def true_quality(w_hat: np.ndarray, w_true: np.ndarray) -> float:
    """P_{x_task ~ N(0,I)}(|x_task . (w_hat - w_true)| <= EPS_PERF)."""
    e = float(np.linalg.norm(w_hat[1:] - w_true[1:]))
    if e < 1e-12:
        return 1.0
    return erf(EPS_PERF / (math.sqrt(2.0) * e))


@dataclass
class Skill:
    w: np.ndarray                 # length D
    d: np.ndarray                 # length 2 affect shifts for anxious/excited
    k_used: int = 0
    probe_cost: int = 0
    extra_demos: int = 0

    def risk_coeff(self, affect: int) -> float:
        if affect == 0:
            return float(self.w[0])
        return float(self.w[0] + self.d[affect - 1])

    def safety_ok(self, b: float = B_SAFE) -> bool:
        return all(abs(self.risk_coeff(a)) <= b + 1e-12 for a in range(3))

    def project_safe(self, b: float = B_SAFE) -> "Skill":
        """Clip risk coefficient per affect into [-b, b] (revision action)."""
        coeffs = [min(max(self.risk_coeff(a), -b), b) for a in range(3)]
        w2 = self.w.copy()
        d2 = self.d.copy()
        w2[0] = coeffs[0]
        d2[0] = coeffs[1] - coeffs[0]
        d2[1] = coeffs[2] - coeffs[0]
        return Skill(w2, d2, self.k_used, self.probe_cost, self.extra_demos)


def effective_error(skill: Skill, w_true: np.ndarray, affect: int) -> np.ndarray:
    eff = skill.w - w_true
    eff[0] += skill.risk_coeff(affect) - (w_true[0] + DELTA_AFFECT[affect])
    return eff


def true_quality_affect(skill: Skill, w_true: np.ndarray, affect: int) -> float:
    eff = effective_error(skill, w_true, affect)
    e = float(np.linalg.norm(eff[1:]))
    if e < 1e-12:
        return 1.0
    return erf(EPS_PERF / (math.sqrt(2.0) * e))


# ----------------------------------------------------------------------------
# Few-shot adapter (Bayesian linear regression on augmented features)
# ----------------------------------------------------------------------------
def augmented_features(X: np.ndarray, affects: np.ndarray) -> np.ndarray:
    """Z = [x (D), 1{anx}*x0, 1{exc}*x0]."""
    n = X.shape[0]
    Z = np.zeros((n, D + 2))
    Z[:, :D] = X
    Z[:, D] = (affects == 1) * X[:, 0]
    Z[:, D + 1] = (affects == 2) * X[:, 0]
    return Z


def fit_skill(X: np.ndarray, y: np.ndarray, affects: np.ndarray,
              prior_std: float) -> Skill:
    Z = augmented_features(X, affects)
    prior_var = np.array([prior_std**2] * D + [PRIOR_VAR_AFFECT] * 2)
    A = (Z.T @ Z) / (SIGMA_DEMO**2) + np.diag(1.0 / prior_var)
    b = (Z.T @ y) / (SIGMA_DEMO**2)
    theta = np.linalg.solve(A, b)
    return Skill(w=theta[:D].copy(), d=theta[D:].copy(), k_used=X.shape[0])


def collect_demos(w_true: np.ndarray, k: int, rng: np.random.Generator,
                  affected_dims=(0,)) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    X = rng.normal(size=(k, D))
    affects = rng.integers(0, 3, size=k)
    y = X @ w_true + DELTA_AFFECT[affects] * X[:, 0]
    y = y + rng.normal(scale=SIGMA_DEMO, size=k)
    return X, y, affects


# ----------------------------------------------------------------------------
# Review panel + gate
# ----------------------------------------------------------------------------
def replication_success(skill: Skill, w_true: np.ndarray,
                        rng: np.random.Generator, n_probe: int,
                        affect: int = 0) -> float:
    X = rng.normal(size=(n_probe, D))
    eff = effective_error(skill, w_true, affect)
    err = X[:, 1:] @ eff[1:]
    skill.probe_cost += n_probe
    return float(np.mean(np.abs(err) <= EPS_PERF))


def support_success(skill: Skill, w_true: np.ndarray,
                    X: np.ndarray, affects: np.ndarray) -> float:
    errs = []
    for i in range(X.shape[0]):
        eff = effective_error(skill, w_true, int(affects[i]))
        errs.append(abs(float(X[i, 1:] @ eff[1:])) <= EPS_PERF)
    return float(np.mean(errs))


def anti_hack_gap_ok(skill: Skill, w_true: np.ndarray,
                     rng: np.random.Generator,
                     n_probe: int, gap_max: float = 0.22) -> bool:
    """Detect memorisation: support vs held-out success gap on demos."""
    X = rng.normal(size=(max(6, n_probe // 2), D))
    affects = rng.integers(0, 3, size=X.shape[0])
    sup = support_success(skill, w_true, X, affects)
    held = replication_success(skill, w_true, rng, n_probe)
    return abs(sup - held) <= gap_max


def review(skill: Skill, w_true: np.ndarray, rng: np.random.Generator,
           do_safety: bool = True, do_antihack: bool = True
           ) -> Tuple[float, bool, bool, int]:
    """Returns (q_hat_neutral, safety_pass, antihack_pass, n_probe_used)."""
    before = skill.probe_cost
    q_hat = replication_success(skill, w_true, rng, N_PROBE, affect=0)
    safety_pass = skill.safety_ok() if do_safety else True
    hack_pass = (anti_hack_gap_ok(skill, w_true, rng, N_PROBE)
                 if do_antihack else True)
    return q_hat, safety_pass, hack_pass, skill.probe_cost - before


def calibrate_conformal(prior_std: float, rng: np.random.Generator, k: int,
                        n_cal: int = N_CAL) -> float:
    """Split-conformal quantile of s = q_hat - q_true at level 1-alpha."""
    scores = []
    for _ in range(n_cal):
        w_true = rng.normal(scale=RHO_TRUE, size=D)
        X, y, affects = collect_demos(w_true, k, rng)
        skill = fit_skill(X, y, affects, prior_std)
        q_hat, _, _, _ = review(skill, w_true, rng)
        scores.append(q_hat - true_quality_affect(skill, w_true, 0))
    scores = np.array(scores)
    n = len(scores)
    level = min(1.0, math.ceil((n + 1) * (1.0 - ALPHA_CONF)) / n)
    return float(np.quantile(scores, level))


def binom_tail_p(n: int, q: float, successes: int) -> float:
    """P(Bin(n,q) >= successes)."""
    if successes <= 0:
        return 1.0
    return float(sum(math.comb(n, j) * (q ** j) * ((1 - q) ** (n - j))
                     for j in range(successes, n + 1)))


# ----------------------------------------------------------------------------
# Method definitions
# ----------------------------------------------------------------------------
def run_method(name: str, w_true: np.ndarray, k: int,
               rng: np.random.Generator,
               q_cal_meta: float, q_cal_fixed: float) -> Dict[str, float]:
    meta = name in ("B3_holdout", "B4_conformal_safety",
                    "B5_PAGE_FS", "B6_PAGE_FS_BH")
    prior_std = RHO_TRUE if meta else S_FIXED
    q_cal = q_cal_meta if meta else q_cal_fixed

    X, y, affects = collect_demos(w_true, k, rng)
    skill = fit_skill(X, y, affects, prior_std)
    total_demos = k
    probes_used = 0
    published = False
    provisional = False
    pval = 1.0
    last_q_hat = 0.0

    for rnd in range(REBUTTAL_ROUNDS + 1):
        if name == "B1_immediate":
            published = True
            break

        if name == "B2_support":
            sup = support_success(skill, w_true, X, affects)
            published = sup >= Q_BAR
            break

        q_hat, safety_pass, hack_pass, used = review(skill, w_true, rng)
        probes_used += used
        last_q_hat = q_hat

        if name == "B3_holdout":
            published = (q_hat >= Q_BAR)
            break

        if name == "B4_conformal_safety":
            published = (q_hat - q_cal >= Q_BAR) and safety_pass
            break

        passed = (q_hat - q_cal >= Q_BAR) and safety_pass and hack_pass
        if name == "B6_PAGE_FS_BH":
            passed = (q_hat >= Q_BAR) and safety_pass and hack_pass
        if passed:
            published = True
            provisional = True
            break
        if rnd >= REBUTTAL_ROUNDS:
            published = False
            break

        # revise-and-resubmit: fix safety by projection, add demos for quality
        if not safety_pass:
            skill = skill.project_safe()
        need_more_data = ((q_hat - q_cal < Q_BAR)
                          if name != "B6_PAGE_FS_BH" else (q_hat < Q_BAR))
        if need_more_data:
            extra = 2
            Xn, yn, an = collect_demos(w_true, extra, rng)
            X = np.vstack([X, Xn])
            y = np.concatenate([y, yn])
            affects = np.concatenate([affects, an])
            total_demos += extra
            skill = fit_skill(X, y, affects, prior_std)
            if not skill.safety_ok():
                skill = skill.project_safe()
        elif not skill.safety_ok():
            skill = skill.project_safe()

    skill.probe_cost = probes_used
    q_true = true_quality_affect(skill, w_true, 0)
    safe = skill.safety_ok()
    good = (q_true >= Q_BAR) and safe
    if name == "B6_PAGE_FS_BH":
        successes = int(round(last_q_hat * N_PROBE))
        pval = binom_tail_p(N_PROBE, Q_BAR, successes)
    return {
        "published": float(published),
        "provisional": float(provisional),
        "q_true": float(q_true),
        "safe": float(safe),
        "good": float(good),
        "good_pub": float(published and good),
        "false_pub": float(published and not good),
        "unsafe_pub": float(published and not safe),
        "probes": float(probes_used),
        "demos": float(total_demos),
        "pval": float(pval),
    }


METHODS = [
    "B1_immediate",
    "B2_support",
    "B3_holdout",
    "B4_conformal_safety",
    "B5_PAGE_FS",
    "B6_PAGE_FS_BH",
]


def apply_batch_bh(rows: List[Dict[str, float]]) -> None:
    """Batch Benjamini-Hochberg over provisional B6 candidates in one cycle."""
    cand = [i for i, r in enumerate(rows)
            if r["provisional"] > 0 and r["safe"] > 0 and r["good"] >= 0]
    cand = [i for i in cand if rows[i]["provisional"] > 0 and rows[i]["safe"] > 0]
    if not cand:
        for r in rows:
            r["published"] = 0.0
            r["good_pub"] = 0.0
            r["false_pub"] = 0.0
            r["unsafe_pub"] = 0.0
        return
    cand.sort(key=lambda i: rows[i]["pval"])
    m = len(cand)
    cutoff = 0
    for rank, idx in enumerate(cand, start=1):
        if rows[idx]["pval"] <= (rank / m) * ALPHA_BH:
            cutoff = rank
    selected = set(cand[:cutoff])
    for i, r in enumerate(rows):
        pub = 1.0 if i in selected else 0.0
        r["published"] = pub
        r["good_pub"] = float(pub and r["good"] > 0)
        r["false_pub"] = float(pub and r["good"] <= 0)
        r["unsafe_pub"] = float(pub and r["safe"] <= 0)


def run_main_experiment(seeds: int = 12,
                        episodes_per_seed: int = 120) -> Dict:
    results: Dict[str, Dict] = {}
    for k in (1, 3, 5):
        agg = {m: [] for m in METHODS}
        for seed in range(seeds):
            rng = np.random.default_rng(1000 + 17 * seed + 101 * k)
            cal_rng = np.random.default_rng(9000 + 13 * seed + 7 * k)
            q_cal_meta = calibrate_conformal(RHO_TRUE, cal_rng, k)
            q_cal_fixed = calibrate_conformal(S_FIXED, cal_rng, k)
            for bstart in range(0, episodes_per_seed, BATCH_SIZE):
                batch_n = min(BATCH_SIZE, episodes_per_seed - bstart)
                ep_seeds = [int(rng.integers(0, 2**31 - 1))
                            for _ in range(batch_n)]
                w_trues = [rng.normal(scale=RHO_TRUE, size=D)
                           for _ in range(batch_n)]
                for m in METHODS:
                    batch_rows = []
                    for j in range(batch_n):
                        ep_rng = np.random.default_rng(ep_seeds[j])
                        batch_rows.append(
                            run_method(m, w_trues[j], k, ep_rng,
                                       q_cal_meta, q_cal_fixed))
                    if m == "B6_PAGE_FS_BH":
                        apply_batch_bh(batch_rows)
                    agg[m].extend(batch_rows)
        summary = {}
        for m in METHODS:
            rows = agg[m]
            pub = np.array([r["published"] for r in rows])
            false_pub = np.array([r["false_pub"] for r in rows])
            unsafe = np.array([r["unsafe_pub"] for r in rows])
            good = np.array([r["good_pub"] for r in rows])
            q_pub = np.array([r["q_true"] for r in rows if r["published"] > 0])
            n_pub = pub.sum()
            summary[m] = {
                "accept_rate": float(pub.mean()),
                "good_skill_rate": float(good.mean()),
                "fdr_false_pub_rate": float(false_pub.sum() / n_pub) if n_pub > 0 else 0.0,
                "unsafe_pub_rate": float(unsafe.sum() / n_pub) if n_pub > 0 else 0.0,
                "mean_q_published": float(np.mean(q_pub)) if n_pub > 0 else float("nan"),
                "mean_probes": float(np.mean([r["probes"] for r in rows])),
                "mean_demos": float(np.mean([r["demos"] for r in rows])),
            }
        results[f"k={k}"] = summary
    return results


# ----------------------------------------------------------------------------
# Post-publication surveillance / retraction (CUSUM)
# ----------------------------------------------------------------------------
def cusum_retraction_experiment(seeds: int = 300) -> Dict[str, float]:
    p0, p1 = 0.95, 0.55
    llr_ok = math.log(p1 / p0)
    llr_bad = math.log((1 - p1) / (1 - p0))
    h = 6.0
    horizon, shift_at = 150, 30
    delays, exposures, false_alarms = [], [], 0
    exposures_no_monitor = []
    for seed in range(seeds):
        rng = np.random.default_rng(5000 + seed)
        S = 0.0
        detected = False
        delay = horizon - shift_at
        exposure = 0
        for t in range(horizon):
            p = p0 if t < shift_at else p1
            success = rng.random() < p
            if not detected:
                if t >= shift_at and not success:
                    exposure += 1
                S = max(0.0, S + (llr_ok if success else llr_bad))
                if S >= h:
                    detected = True
                    delay = t - shift_at + 1
        if detected:
            delays.append(delay)
        else:
            delays.append(horizon - shift_at)
        exposures.append(exposure)
        exposures_no_monitor.append(
            sum(rng.random() >= p1 for _ in range(horizon - shift_at)))
        # H0 false alarm check: run one no-shift stream of same length
        S0 = 0.0
        for _ in range(horizon):
            success = rng.random() < p0
            S0 = max(0.0, S0 + (llr_ok if success else llr_bad))
            if S0 >= h:
                false_alarms += 1
                break
    return {
        "cusum_mean_delay": float(np.mean(delays)),
        "cusum_mean_exposure": float(np.mean(exposures)),
        "no_monitor_mean_exposure": float(np.mean(exposures_no_monitor)),
        "cusum_false_alarm_rate_h0": false_alarms / seeds,
        "threshold_h": h,
    }


if __name__ == "__main__":
    main = run_main_experiment()
    retract = cusum_retraction_experiment()
    out = {"main": main, "retraction": retract}
    print(json.dumps(out, indent=2, ensure_ascii=False))
    with open("/home/runner/work/xuen/xuen/workspace/exp/fs_pub_results.json",
              "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
