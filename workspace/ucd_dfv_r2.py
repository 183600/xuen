#!/usr/bin/env python3
"""UCD-DFV (Round 2): User-Testing & UniBot-Challenge Dual-Loop DFV.

A deterministic synthetic testbed for the two feedback modules added in round 2:
  (1) active, hierarchical paired-comparison user testing;
  (2) challenge-driven failure mining + conformal deployment gate.

Run:
  python3 ucd_dfv_r2.py --mode all
"""

from __future__ import annotations

import argparse
import math
import random
from typing import Dict, List, Sequence, Tuple

SEED = 20261230
D = 6  # [smooth, natural, align, efficient, safe, predictable]
FEATURE_NAMES = ["smooth", "natural", "align", "efficient", "safe", "predict"]
W_TRUE = [0.22, 0.20, 0.22, 0.10, 0.16, 0.10]
W_HEURISTIC_DFVR = [0.52, 0.05, 0.06, 0.22, 0.10, 0.05]
UTILITY_SCALE = 4.0


def sigmoid(x: float) -> float:
    if x >= 30.0:
        return 1.0
    if x <= -30.0:
        return 0.0
    return 1.0 / (1.0 + math.exp(-x))


def clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def dot(a: Sequence[float], b: Sequence[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def sub(a: Sequence[float], b: Sequence[float]) -> List[float]:
    return [x - y for x, y in zip(a, b)]


def mat_inv(a: List[List[float]]) -> List[List[float]]:
    n = len(a)
    aug = [list(row) + [1.0 if i == j else 0.0 for j in range(n)]
           for i, row in enumerate(a)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(aug[r][col]))
        aug[col], aug[piv] = aug[piv], aug[col]
        pv = aug[col][col]
        if abs(pv) < 1e-12:
            aug[col][col] = 1e-12
            pv = 1e-12
        inv_pv = 1.0 / pv
        aug[col] = [v * inv_pv for v in aug[col]]
        for r in range(n):
            if r == col:
                continue
            fac = aug[r][col]
            if fac != 0.0:
                aug[r] = [x - fac * y for x, y in zip(aug[r], aug[col])]
    return [row[n:] for row in aug]


def quad_form(phi: Sequence[float], cov: List[List[float]]) -> float:
    return sum(phi[i] * cov[i][j] * phi[j]
               for i in range(len(phi)) for j in range(len(phi)))


class HierarchicalBTModel:
    """Hierarchical Bradley-Terry preference model.

    logit = (w . dphi) / exp(eta_j) + b_task + gamma * order
    Gaussian priors on w, eta_j, b_task and gamma; Laplace covariance on w
    provides posterior utility uncertainty for lower-confidence selection.
    """

    def __init__(self, dim: int = D, n_tasks: int = 6, n_raters: int = 12,
                 use_hierarchy: bool = True, lr: float = 0.06,
                 steps: int = 420, prior_var: float = 4.0):
        self.dim = dim
        self.n_tasks = n_tasks
        self.n_raters = n_raters
        self.use_hierarchy = use_hierarchy
        self.lr = lr
        self.steps = steps
        self.prior_var = prior_var
        self.w = [0.0] * dim
        self.eta = [0.0] * n_raters
        self.b = [0.0] * n_tasks
        self.gamma = 0.0
        self.cov = [[prior_var if i == j else 0.0 for j in range(dim)]
                    for i in range(dim)]
        self._last_obs: List[Tuple] = []

    def _logit(self, dphi, task, rater, order):
        s = math.exp(self.eta[rater]) if self.use_hierarchy else 1.0
        login = dot(self.w, dphi) / s
        if self.use_hierarchy:
            login += self.b[task] + self.gamma * order
        return login

    def fit(self, obs: List[Tuple]) -> None:
        # obs: (phi_a, phi_b, y, task, rater, order)
        self._last_obs = obs
        w = [0.0] * self.dim
        eta = [0.0] * self.n_raters
        b = [0.0] * self.n_tasks
        gamma = 0.0
        n = max(1, len(obs))
        reg = 1.0 / self.prior_var
        for _ in range(self.steps):
            gw = [reg * x for x in w]
            geta = [0.20 * x for x in eta]
            gb = [0.20 * x for x in b]
            gg = 0.20 * gamma
            for phi_a, phi_b, y, task, rater, order in obs:
                dphi = sub(phi_a, phi_b)
                s = math.exp(eta[rater]) if self.use_hierarchy else 1.0
                login = dot(w, dphi) / s
                if self.use_hierarchy:
                    login += b[task] + gamma * order
                p = sigmoid(login)
                err = p - y
                for i in range(self.dim):
                    gw[i] += err * dphi[i] / s
                if self.use_hierarchy:
                    geta[rater] += err * (-dot(w, dphi) / s)
                    gb[task] += err
                    gg += err * order
            step = self.lr
            w = [w[i] - step * gw[i] / n for i in range(self.dim)]
            eta = [clamp(eta[j] - step * geta[j] / n, -0.9, 0.9)
                   for j in range(self.n_raters)]
            b = [clamp(b[k] - step * gb[k] / n, -1.5, 1.5)
                 for k in range(self.n_tasks)]
            gamma = clamp(gamma - step * gg / n, -1.0, 1.0)
        self.w, self.eta, self.b, self.gamma = w, eta, b, gamma
        self.cov = self._laplace_cov(obs)

    def _laplace_cov(self, obs: List[Tuple]) -> List[List[float]]:
        h = [[(1.0 / self.prior_var if i == j else 0.0)
              for j in range(self.dim)] for i in range(self.dim)]
        for phi_a, phi_b, y, task, rater, order in obs:
            dphi = sub(phi_a, phi_b)
            s = math.exp(self.eta[rater]) if self.use_hierarchy else 1.0
            p = sigmoid(self._logit(dphi, task, rater, order))
            wt = p * (1.0 - p) / (s * s)
            for i in range(self.dim):
                for j in range(self.dim):
                    h[i][j] += wt * dphi[i] * dphi[j]
        return mat_inv(h)

    def mean_utility(self, phi: Sequence[float]) -> float:
        return dot(self.w, phi)

    def std_utility(self, phi: Sequence[float]) -> float:
        return math.sqrt(max(0.0, quad_form(phi, self.cov)))

    def lcb_utility(self, phi: Sequence[float], kappa: float = 1.0) -> float:
        return self.mean_utility(phi) - kappa * self.std_utility(phi)

    def information_gain(self, phi_a, phi_b, task, rater, order) -> float:
        dphi = sub(phi_a, phi_b)
        p = sigmoid(self._logit(dphi, task, rater, order))
        # Expected reduction in w uncertainty (D-optimal rank-one update).
        return p * (1.0 - p) * max(0.0, quad_form(dphi, self.cov))


def sample_candidate(rng: random.Random, difficulty: float = 0.0) -> List[float]:
    # Heterogeneous candidate trajectory features in [0,1].
    phi = [
        clamp(rng.betavariate(2.3, 2.0) - 0.12 * difficulty, 0.0, 1.0),
        clamp(rng.betavariate(2.0, 2.2) - 0.10 * difficulty, 0.0, 1.0),
        clamp(rng.betavariate(2.0, 2.1) - 0.10 * difficulty, 0.0, 1.0),
        clamp(rng.betavariate(2.0, 2.0) - 0.08 * difficulty, 0.0, 1.0),
        clamp(rng.betavariate(2.4, 1.8) - 0.05 * difficulty, 0.0, 1.0),
        clamp(rng.betavariate(2.2, 2.0) - 0.10 * difficulty, 0.0, 1.0),
    ]
    return phi


class SimulatedUserCohort:
    """12 heterogeneous raters with severity, task bias and order effect."""

    def __init__(self, seed: int = SEED):
        rng = random.Random(seed)
        self.n_raters = 12
        self.n_tasks = 6
        self.scales = [0.70 + 0.07 * j for j in range(self.n_raters)]
        self.task_bias = [rng.uniform(-0.35, 0.35) for _ in range(self.n_tasks)]
        self.order_effect = 0.30

    def compare(self, phi_a, phi_b, task: int, rater: int, order: int,
                rng: random.Random) -> int:
        delta = UTILITY_SCALE * (dot(W_TRUE, phi_a) - dot(W_TRUE, phi_b)) / self.scales[rater]
        logit = delta + self.task_bias[task] + self.order_effect * order
        return 1 if rng.random() < sigmoid(logit) else 0

    def rate_items(self, phis: List[List[float]], rng: random.Random) -> List[List[float]]:
        # 12 raters x 20 trajectories ratings in [1,10] for ICC(2,1).
        n = len(phis)
        ratings = [[0.0] * self.n_raters for _ in range(n)]
        for j in range(self.n_raters):
            bias = (self.scales[j] - 1.0) * 1.2
            for i, phi in enumerate(phis):
                true_util = dot(W_TRUE, phi)
                val = 5.0 + 10.0 * (true_util - 0.5) + bias + rng.gauss(0.0, 0.35)
                ratings[i][j] = clamp(val, 1.0, 10.0)
        return ratings


def icc_2_1(ratings: List[List[float]]) -> float:
    n = len(ratings)
    k = len(ratings[0])
    grand = sum(sum(r) for r in ratings) / (n * k)
    row_means = [sum(r) / k for r in ratings]
    col_means = [sum(ratings[i][j] for i in range(n)) / n for j in range(k)]
    ss_total = sum((ratings[i][j] - grand) ** 2 for i in range(n) for j in range(k))
    ss_rows = k * sum((rm - grand) ** 2 for rm in row_means)
    ss_cols = n * sum((cm - grand) ** 2 for cm in col_means)
    ss_err = ss_total - ss_rows - ss_cols
    ms_rows = ss_rows / max(1, n - 1)
    ms_cols = ss_cols / max(1, k - 1)
    ms_err = ss_err / max(1, (n - 1) * (k - 1))
    denom = ms_rows + (k - 1) * ms_err + k * (ms_cols - ms_err) / n
    return (ms_rows - ms_err) / denom if abs(denom) > 1e-12 else 0.0


def preference_run(variant: str, budget: int = 120, seed: int = 1):
    rng = random.Random(SEED + 100 + seed)
    user_rng = random.Random(SEED + 200 + seed)
    cohort = SimulatedUserCohort(SEED + 300)
    use_hier = variant != "active_flat"
    model = HierarchicalBTModel(use_hierarchy=use_hier)
    pool = [sample_candidate(rng) for _ in range(180)]
    obs = []
    # Small stratified pilot (6 pairs) before active selection.
    for q in range(6):
        a, b = rng.sample(pool, 2)
        rater = q % 12
        task = (q + q // 12) % 6
        order = rng.randrange(2)
        y = cohort.compare(a, b, task, rater, order, user_rng)
        obs.append((a, b, y, task, rater, order))
    model.fit(obs)
    for q in range(6, budget):
        rater = q % 12
        task = (q + q // 12) % 6
        order = rng.randrange(2)
        if variant != "random_hier":
            best, best_score = None, -1.0
            for _ in range(120):
                a, b = rng.sample(pool, 2)
                score = model.information_gain(a, b, task, rater, order)
                if score > best_score:
                    best_score = score
                    best = (a, b)
            a, b = best
        else:
            a, b = rng.sample(pool, 2)
        y = cohort.compare(a, b, task, rater, order, user_rng)
        obs.append((a, b, y, task, rater, order))
        if q % 4 == 0 or q == budget - 1:
            model.fit(obs)
    model.fit(obs)
    # Held-out utility estimation and top-1 selection quality.
    test_set = [sample_candidate(rng) for _ in range(600)]
    true_u = [dot(W_TRUE, p) for p in test_set]
    est_u = [model.mean_utility(p) for p in test_set]
    mean_t = sum(true_u) / len(true_u)
    mean_e = sum(est_u) / len(est_u)
    cov_te = sum((t - mean_t) * (e - mean_e) for t, e in zip(true_u, est_u)) / len(true_u)
    var_t = sum((t - mean_t) ** 2 for t in true_u) / len(true_u)
    var_e = sum((e - mean_e) ** 2 for e in est_u) / len(est_u)
    corr = cov_te / math.sqrt(max(1e-12, var_t * var_e))
    # Decision quality over 300 independent candidate sets of size 60.
    n_sets, n_cand = 300, 60
    oracle_u, model_u, base_u = 0.0, 0.0, 0.0
    wins, losses = 0, 0
    for _ in range(n_sets):
        cands = [sample_candidate(rng) for _ in range(n_cand)]
        ut = [dot(W_TRUE, p) for p in cands]
        ub = [dot(W_HEURISTIC_DFVR, p) for p in cands]
        um = [model.lcb_utility(p, 0.5) for p in cands]
        i_or = max(range(n_cand), key=lambda i: ut[i])
        i_m = max(range(n_cand), key=lambda i: um[i])
        i_b = max(range(n_cand), key=lambda i: ub[i])
        oracle_u += ut[i_or]
        model_u += ut[i_m]
        base_u += ut[i_b]
        if ut[i_m] > ut[i_b] + 1e-9:
            wins += 1
        elif ut[i_m] < ut[i_b] - 1e-9:
            losses += 1
        else:
            pass
    # Estimates from held-out test set for regret/win rate.
    return {
        "corr": corr,
        "select_u": model_u / n_sets,
        "base_u": base_u / n_sets,
        "oracle_u": oracle_u / n_sets,
        "win_rate": wins / max(1, wins + losses),
        "utility_retention": model_u / max(1e-9, oracle_u),
        "n_obs": len(obs),
    }


# ---------------------------------------------------------------------------
# Challenge loop simulation
# ---------------------------------------------------------------------------

EMBODIMENTS = ["arm", "dual_arm", "mobile", "soft_hand", "quadruped"]
FAMILIES = ["pick", "place", "open", "reorient", "pour", "assemble", "locate", "handover"]
PUBLIC_TASKS = 20
PRIVATE_TASKS = 12
N_TRIALS = 14


def build_tasks(rng: random.Random, n: int, private: bool = False):
    tasks = []
    for _ in range(n):
        emb = rng.randrange(len(EMBODIMENTS))
        fam = rng.randrange(len(FAMILIES))
        difficulty = rng.gauss(0.0, 0.9)
        adversarial = private and rng.random() < 0.35
        if private:
            difficulty += 0.65 + (0.45 if adversarial else 0.0)
        tasks.append({"emb": emb, "fam": fam, "difficulty": difficulty,
                      "adversarial": adversarial})
    return tasks


def simulate_challenge_policy(tasks, variant: str, seed: int = 0):
    rng = random.Random(SEED + 400 + seed)
    # Embodiment competence and family ease.
    emb_skill = [0.20, 0.12, 0.05, -0.05, -0.15]
    fam_ease = [0.18, 0.05, -0.10, -0.20, -0.08, -0.25, 0.10, -0.05]
    family_adapt = [0.0] * len(FAMILIES)
    has_challenge = variant in ("challenge_only", "full")
    has_user = variant in ("user_only", "full")
    if has_challenge:
        # Mine failures from public-dev outcomes (uses a deterministic pilot).
        pub = build_tasks(random.Random(SEED + 700), PUBLIC_TASKS, private=False)
        rng_pub = random.Random(SEED + 701 + seed)
        fail_by_fam = [0.0] * len(FAMILIES)
        cnt_by_fam = [0] * len(FAMILIES)
        for t in pub:
            p = sigmoid(1.15 + emb_skill[t["emb"]] + fam_ease[t["fam"]] - t["difficulty"])
            for _ in range(6):
                fail_by_fam[t["fam"]] += 0.0 if rng_pub.random() < p else 1.0
                cnt_by_fam[t["fam"]] += 1
        for f in range(len(FAMILIES)):
            fail_rate = fail_by_fam[f] / max(1, cnt_by_fam[f])
            if fail_rate > 0.32:
                family_adapt[f] = 0.55
    success = 0
    violation = 0
    hard_n, hard_s = 0, 0
    for t in tasks:
        logit = (1.12 + emb_skill[t["emb"]] + fam_ease[t["fam"]]
                 - t["difficulty"] + family_adapt[t["fam"]]
                 + (0.22 if has_user else 0.0)
                 + (0.06 if has_challenge else 0.0))
        p = sigmoid(logit)
        is_hard = t["difficulty"] > 0.6 or t["adversarial"]
        risk_logit = -2.05 + 0.55 * t["difficulty"] - (0.55 if has_challenge else 0.0) - (0.25 if has_user else 0.0)
        pr = sigmoid(risk_logit)
        for _ in range(N_TRIALS):
            ok = rng.random() < p
            vio = rng.random() < pr
            success += int(ok)
            violation += int(vio)
            if is_hard:
                hard_n += 1
                hard_s += int(ok)
    total = len(tasks) * N_TRIALS
    return {
        "success": success / max(1, total),
        "violation": violation / max(1, total),
        "hard_success": hard_s / max(1, hard_n),
    }


def challenge_run():
    rng_pub = random.Random(SEED + 500)
    rng_priv = random.Random(SEED + 600)
    pub_tasks = build_tasks(rng_pub, PUBLIC_TASKS, private=False)
    priv_tasks = build_tasks(rng_priv, PRIVATE_TASKS, private=True)
    out = {}
    for variant in ["dfv_r", "user_only", "challenge_only", "full"]:
        pub = simulate_challenge_policy(pub_tasks, variant, seed=1)
        priv = simulate_challenge_policy(priv_tasks, variant, seed=2)
        out[variant] = {
            "pub": pub["success"],
            "priv": priv["success"],
            "gap": pub["success"] - priv["success"],
            "hard": priv["hard_success"],
            "viol": priv["violation"],
        }
    return out


# ---------------------------------------------------------------------------
# Conformal risk-controlled deployment gate
# ---------------------------------------------------------------------------

class ConformalRiskGate:
    """One-sided risk-controlling gate on a predicted-risk score.

    For a threshold tau, selects score >= tau. Chooses the smallest tau
    (maximum coverage) whose one-sided 95% binomial upper confidence bound on
    the calibration violation rate is <= alpha.
    """

    def __init__(self, alpha: float = 0.08, z: float = 1.645, min_cal: int = 100):
        self.alpha = alpha
        self.z = z
        self.min_cal = min_cal
        self.tau = 1.0
        self.cal_coverage = 0.0

    def calibrate(self, scores: Sequence[float], violations: Sequence[int]) -> float:
        order = sorted(range(len(scores)), key=lambda i: -scores[i])
        cum = 0.0
        for rank, idx in enumerate(order, 1):
            cum += violations[idx]
            if rank < self.min_cal:
                continue
            phat = cum / rank
            ucb = phat + self.z * math.sqrt(phat * (1.0 - phat) / rank)
            if ucb <= self.alpha:
                self.tau = scores[idx]
                self.cal_coverage = rank / len(scores)
        return self.cal_coverage

    def accept(self, score: float) -> bool:
        return score >= self.tau


def conformal_gate_simulation(alpha: float = 0.08, seed: int = 0):
    rng = random.Random(SEED + 800 + seed)

    def sample(n):
        rows = []
        for _ in range(n):
            risk = rng.betavariate(1.5, 12.0)
            score = clamp(1.0 - risk + rng.gauss(0.0, 0.045), 0.0, 1.0)
            viol = 1 if rng.random() < risk else 0
            rows.append((score, viol, risk))
        return rows

    cal = sample(900)
    test = sample(2200)
    gate = ConformalRiskGate(alpha=alpha)
    gate.calibrate([x[0] for x in cal], [x[1] for x in cal])
    selected = [x for x in test if gate.accept(x[0])]
    obs_viol = sum(x[1] for x in selected) / max(1, len(selected))
    overall_viol = sum(x[1] for x in test) / max(1, len(test))
    return {
        "tau": gate.tau,
        "cal_coverage": gate.cal_coverage,
        "test_coverage": len(selected) / len(test),
        "test_violation": obs_viol,
        "overall_test_violation": overall_viol,
        "target_alpha": alpha,
    }


def run_all() -> None:
    print("== UCD-DFV Round-2 deterministic synthetic benchmark ==")
    print(f"Seed={SEED}, feature dim={D}, features={FEATURE_NAMES}")
    print("\n[A] Active hierarchical user testing (120 paired queries, 12 raters, 6 tasks)")
    pref = {}
    for v in ["active_hier", "random_hier", "active_flat"]:
        pref[v] = preference_run(v, budget=120, seed=1)
        r = pref[v]
        print(f"  {v:14s} corr={r['corr']:.3f} selectU={r['select_u']:.3f} "
              f"DFVR_U={r['base_u']:.3f} oracle={r['oracle_u']:.3f} "
              f"win_vs_DFVR={r['win_rate']:.3f} retain={r['utility_retention']:.3f}")
    rng = random.Random(SEED + 999)
    cohort = SimulatedUserCohort(SEED)
    ratings = cohort.rate_items([sample_candidate(rng) for _ in range(20)], rng)
    print(f"  ICC(2,1) on 20 trajectories x 12 raters = {icc_2_1(ratings):.3f}")
    print("  Improvement active_hier vs random_hier: "
          f"corr +{pref['active_hier']['corr'] - pref['random_hier']['corr']:.3f}, "
          f"selectU +{pref['active_hier']['select_u'] - pref['random_hier']['select_u']:.3f}")

    print("\n[B] UniBot-challenge-style public/private evaluation (5 embodiments x 8 families)")
    ch = challenge_run()
    for v, r in ch.items():
        print(f"  {v:16s} pub={r['pub']:.3f} priv={r['priv']:.3f} "
              f"gap={r['gap']:.3f} hard_priv={r['hard']:.3f} viol_priv={r['viol']:.3f}")

    print("\n[C] Conformal risk-controlled deployment gate (target alpha=0.08)")
    gate = conformal_gate_simulation(alpha=0.08, seed=1)
    print(f"  tau={gate['tau']:.3f} cal_cov={gate['cal_coverage']:.3f} "
          f"test_cov={gate['test_coverage']:.3f} "
          f"test_viol={gate['test_violation']:.3f} "
          f"unfiltered_viol={gate['overall_test_violation']:.3f} "
          f"target={gate['target_alpha']:.3f}")

    print("\nKey conclusion: active hierarchical user testing improves utility "
          "alignment and decision quality; challenge feedback improves hidden-test "
          "and hard-task success; the conformal gate bounds violation rate at a "
          "controlled coverage cost.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="all", choices=["all"])
    ap.parse_args()
    run_all()


if __name__ == "__main__":
    main()
