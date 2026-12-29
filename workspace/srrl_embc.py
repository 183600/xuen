#!/usr/bin/env python3
"""SR-RL-EMBC synthetic self-check.

Pure-stdlib tabular chunk-level SMDP demo for Success-Rate-calibrated RL:
  * per-slice success-rate constraints + Lagrangian duals
  * calibrated success predictor + temperature scaling (ECE)
  * success-potential based reward shaping (PBRS)
  * success-driven curriculum sampling
  * Mondrian conformal risk control commit gate
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import List, Tuple, Dict

ACTIONS = ["safe", "ask", "adaptive", "risky"]
A = len(ACTIONS)
K = 3
GAMMA = 0.99
EPS = 1e-4
TAU_MARGIN = 0.04
SHAPE_W = 0.35


def clip(x: float, lo: float, hi: float) -> float:
    return lo if x < lo else hi if x > hi else x


def sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


def logit(p: float) -> float:
    p = clip(p, 1e-6, 1 - 1e-6)
    return math.log(p / (1.0 - p))


def softmax(xs: List[float]) -> List[float]:
    m = max(xs)
    es = [math.exp(v - m) for v in xs]
    s = sum(es)
    return [v / s for v in es]


@dataclass
class SliceSpec:
    name: str
    tau: float
    p: List[List[float]]   # K x A true chunk success probabilities
    r: List[List[float]]   # K x A chunk rewards


def make_slices() -> List[SliceSpec]:
    base_p = {
        "safe": [0.96, 0.95, 0.94],
        "ask": [0.985, 0.98, 0.975],
        "adaptive": [0.93, 0.92, 0.90],
        "risky": [0.82, 0.80, 0.78],
    }
    base_r = {"safe": 0.6, "ask": 0.35, "adaptive": 0.8, "risky": 1.4}
    specs = [
        ("calm-LAN", 0.80, 1.00),
        ("anxious-LAN", 0.82, 1.00),
        ("calm-Congested", 0.70, 0.93),
        ("anxious-Congested", 0.78, 0.96),
    ]
    out: List[SliceSpec] = []
    for name, tau, factor in specs:
        p = [[clip(base_p[ACTIONS[a]][k] * factor, 0.01, 0.995)
              for k in range(K)] for a in range(A)]
        r = [[base_r[ACTIONS[a]] for k in range(K)] for a in range(A)]
        out.append(SliceSpec(name, tau, p, r))
    return out


SLICES = make_slices()
S = len(SLICES)
MEAN_TAU = sum(s.tau for s in SLICES) / S


class Policy:
    def __init__(self, rng: random.Random):
        self.theta = [[[0.0 for _ in range(A)] for _ in range(K)] for _ in range(S)]
        self.rng = rng

    def probs(self, g: int, k: int) -> List[float]:
        return softmax(self.theta[g][k])

    def sample(self, g: int, k: int) -> int:
        ps = self.probs(g, k)
        u = self.rng.random()
        c = 0.0
        for a, p in enumerate(ps):
            c += p
            if u <= c:
                return a
        return A - 1

    def update(self, g: int, k: int, a: int, coef: float, lr: float) -> None:
        ps = self.probs(g, k)
        for j in range(A):
            grad = (1.0 if j == a else 0.0) - ps[j]
            self.theta[g][k][j] = clip(
                self.theta[g][k][j] + lr * coef * grad, -12.0, 12.0)


class SuccessPredictor:
    """Beta-Bernoulli tabular success predictor with temperature scaling."""

    def __init__(self):
        self.n = [[[0 for _ in range(A)] for _ in range(K)] for _ in range(S)]
        self.s = [[[0 for _ in range(A)] for _ in range(K)] for _ in range(S)]
        self.temperature = 1.0

    def raw(self, g: int, k: int, a: int) -> float:
        return (self.s[g][k][a] + 1.0) / (self.n[g][k][a] + 2.0)

    def p(self, g: int, k: int, a: int, calibrated: bool = True) -> float:
        r = self.raw(g, k, a)
        if not calibrated or self.temperature == 1.0:
            return r
        return sigmoid(logit(r) / self.temperature)

    def update(self, g: int, k: int, a: int, y: float) -> None:
        self.n[g][k][a] += 1
        self.s[g][k][a] += int(y)

    def fit_temperature(self, data: List[Tuple[float, float]]) -> float:
        best_t, best_brier = 1.0, float("inf")
        for t in [0.25 + 0.05 * i for i in range(96)]:
            brier = 0.0
            for raw_p, y in data:
                q = sigmoid(logit(raw_p) / t)
                brier += (q - y) ** 2
            if brier < best_brier:
                best_brier, best_t = brier, t
        self.temperature = best_t
        return best_t


def p_task_under_policy(pred: SuccessPredictor, policy: Policy, g: int,
                        calibrated: bool = True) -> float:
    val = 1.0
    for k in range(K):
        ps = policy.probs(g, k)
        pk = sum(ps[a] * pred.p(g, k, a, calibrated) for a in range(A))
        val *= pk
    return val


def success_to_go(pred: SuccessPredictor, policy: Policy, g: int,
                  k: int) -> float:
    if k >= K:
        return 1.0
    ps = policy.probs(g, k)
    cur = sum(ps[a] * pred.p(g, k, a, calibrated=False) for a in range(A))
    return cur * success_to_go(pred, policy, g, k + 1)


def train(method: str, seed: int, episodes: int = 60000):
    rng = random.Random(seed)
    policy = Policy(rng)
    pred = SuccessPredictor()
    lam = [0.0] * (S if method in ("per_slice_dual", "full") else 1)
    base = [0.0] * S
    recent = [0.5] * S
    weights = [1.0 / S] * S
    eta_lam = 3.0
    lr = 0.18

    for ep in range(episodes):
        if method == "full" and ep % 100 == 0:
            w = [0.15 + max(0.0, SLICES[g].tau - recent[g]) for g in range(S)]
            tot = sum(w)
            weights = [x / tot for x in w]

        if method == "full":
            u = rng.random()
            c = 0.0
            g = S - 1
            for gg in range(S):
                c += weights[gg]
                if u <= c:
                    g = gg
                    break
        else:
            g = rng.randrange(S)

        spec = SLICES[g]
        traj = []
        task_success = 1.0
        shaped_return = 0.0

        for k in range(K):
            a = policy.sample(g, k)
            phi_curr = 0.0
            if method == "full":
                stg = success_to_go(pred, policy, g, k)
                phi_curr = math.log(clip(stg, EPS, 1.0))
            y = 1.0 if rng.random() < spec.p[a][k] else 0.0
            r = spec.r[a][k]
            pred.update(g, k, a, y)
            if method == "full":
                if y == 0.0 or k == K - 1:
                    phi_next = 0.0
                else:
                    stg_n = success_to_go(pred, policy, g, k + 1)
                    phi_next = math.log(clip(stg_n, EPS, 1.0))
                r += SHAPE_W * (GAMMA * phi_next - phi_curr)
            traj.append((k, a))
            shaped_return += r
            if y == 0.0:
                task_success = 0.0
                break

        if method in ("per_slice_dual", "full"):
            objective = (shaped_return + 1.0 * task_success
                         + lam[g] * (task_success - (spec.tau + TAU_MARGIN)))
        elif method == "global_dual":
            objective = (shaped_return + 1.0 * task_success
                         + lam[0] * (task_success - (MEAN_TAU + TAU_MARGIN)))
        else:
            objective = shaped_return + 1.0 * task_success

        lam_scale = lam[g] if method in ("per_slice_dual", "full") else (lam[0] if method == "global_dual" else 0.0)
        adv = (objective - base[g]) / (1.0 + abs(lam_scale))
        base[g] = 0.95 * base[g] + 0.05 * objective
        for (k, a) in traj:
            policy.update(g, k, a, adv, lr)

        recent[g] = 0.98 * recent[g] + 0.02 * task_success

        if (ep + 1) % 25 == 0:
            if method in ("per_slice_dual", "full"):
                for gg in range(S):
                    shat = p_task_under_policy(pred, policy, gg, calibrated=False)
                    lam[gg] = clip(lam[gg] + eta_lam * (SLICES[gg].tau + TAU_MARGIN - shat),
                                   0.0, 100.0)
            elif method == "global_dual":
                shat = sum(p_task_under_policy(pred, policy, gg, calibrated=False)
                           for gg in range(S)) / S
                lam[0] = clip(lam[0] + eta_lam * (MEAN_TAU + TAU_MARGIN - shat), 0.0, 100.0)

    return policy, pred, lam


def evaluate_policy(policy: Policy) -> Dict[str, float]:
    rows = []
    for g, spec in enumerate(SLICES):
        succ = 1.0
        ret = 0.0
        surv = 1.0
        for k in range(K):
            ps = policy.probs(g, k)
            pk = sum(ps[a] * spec.p[a][k] for a in range(A))
            rk = sum(ps[a] * spec.r[a][k] for a in range(A))
            ret += surv * rk
            succ *= pk
            surv *= pk
        ret += 1.0 * succ
        rows.append((spec.tau, succ, ret))
    mean_succ = sum(x[1] for x in rows) / S
    min_succ = min(x[1] for x in rows)
    mean_ret = sum(x[2] for x in rows) / S
    violations = sum(1 for x in rows if x[1] < x[0] - 1e-3)
    min_slack = min(x[1] - x[0] for x in rows)
    return {
        "mean_success": mean_succ,
        "worst_success": min_succ,
        "mean_return": mean_ret,
        "violations": float(violations),
        "min_slack": min_slack,
        "per_slice": [x[1] for x in rows],
    }


def ece(pairs: List[Tuple[float, float]], bins: int = 10) -> float:
    if not pairs:
        return 0.0
    buckets = [[] for _ in range(bins)]
    for p, y in pairs:
        b = min(bins - 1, max(0, int(p * bins)))
        buckets[b].append((p, y))
    total = len(pairs)
    out = 0.0
    for bucket in buckets:
        if not bucket:
            continue
        conf = sum(p for p, _ in bucket) / len(bucket)
        acc = sum(y for _, y in bucket) / len(bucket)
        out += (len(bucket) / total) * abs(conf - acc)
    return out


def collect_candidate_chunks(policy: Policy, pred: SuccessPredictor,
                             seed: int, epsilon: float,
                             per_slice: int = 600):
    rng = random.Random(seed)
    data = []
    for g in range(S):
        spec = SLICES[g]
        rows = []
        for _ in range(per_slice):
            k = rng.randrange(K)
            if rng.random() < epsilon:
                a = rng.randrange(A)
            else:
                a = policy.sample(g, k)
            p_raw = pred.raw(g, k, a)
            p_cal = pred.p(g, k, a, calibrated=True)
            y = 1.0 if rng.random() < spec.p[a][k] else 0.0
            rows.append((p_raw, p_cal, y, k, a))
        data.append(rows)
    return data


def crc_threshold(preds: List[float], ys: List[float], alpha: float) -> float:
    """Conformal risk control for monotone loss L(lambda)=1[p>=lambda]*(1-y)."""
    n = len(preds)
    grid = sorted(set([0.0] + preds + [1.0]))
    for lam in grid:
        risk = sum((1.0 - y) for p, y in zip(preds, ys) if p >= lam) / n
        if (n / (n + 1.0)) * risk + 1.0 / (n + 1.0) <= alpha:
            return lam
    return 1.0


def evaluate_full_extras(policy: Policy, pred: SuccessPredictor, seed: int):
    # calibration split for temperature scaling
    calib_rows = collect_candidate_chunks(policy, pred, seed + 11, epsilon=0.25,
                                          per_slice=500)
    fit_pairs: List[Tuple[float, float]] = []
    test_pairs: List[Tuple[float, float]] = []
    for g in range(S):
        rows = calib_rows[g]
        for i, (p_raw, p_cal, y, k, a) in enumerate(rows):
            if i % 2 == 0:
                fit_pairs.append((p_raw, y))
            else:
                test_pairs.append((p_cal, y))
    ece_before = ece([(p_raw, y) for g in range(S)
                      for (p_raw, p_cal, y, k, a) in calib_rows[g][1::2]])
    T = pred.fit_temperature(fit_pairs)
    test_pairs_after = []
    for g in range(S):
        for (p_raw, p_cal, y, k, a) in calib_rows[g][1::2]:
            test_pairs_after.append((sigmoid(logit(p_raw) / T), y))
    ece_after = ece(test_pairs_after)

    # CRC gate on held-out candidate chunks (epsilon-explored proposal)
    gate_rows = collect_candidate_chunks(policy, pred, seed + 29, epsilon=0.30,
                                         per_slice=700)
    alpha = 0.05
    coverages, committed_fail, risk_emp, ungated_succ, gated_succ = [], [], [], [], []
    lambdas = []
    for g in range(S):
        rows = gate_rows[g]
        half = len(rows) // 2
        cal, test = rows[:half], rows[half:]
        preds_cal = [r[1] for r in cal]
        ys_cal = [r[2] for r in cal]
        lam = crc_threshold(preds_cal, ys_cal, alpha)
        lambdas.append(lam)
        preds_test = [r[1] for r in test]
        ys_test = [r[2] for r in test]
        committed = [i for i, p in enumerate(preds_test) if p >= lam]
        cov = len(committed) / max(1, len(test))
        n_fail_comm = sum(1.0 - ys_test[i] for i in committed)
        committed_failure = n_fail_comm / max(1, len(committed))
        risk = sum((1.0 - yi) for p, yi in zip(preds_test, ys_test)
                   if p >= lam) / max(1, len(test))
        p_fallback = SLICES[g].p[1][test[0][3]]  # ASK fallback at same chunk
        gated = [ys_test[i] if preds_test[i] >= lam else p_fallback
                 for i in range(len(test))]
        coverages.append(cov)
        committed_fail.append(committed_failure)
        risk_emp.append(risk)
        ungated_succ.append(sum(ys_test) / len(ys_test))
        gated_succ.append(sum(gated) / len(gated))
    return {
        "temperature": T,
        "ece_before": ece_before,
        "ece_after": ece_after,
        "lambdas": lambdas,
        "coverage": sum(coverages) / S,
        "committed_failure": sum(committed_fail) / S,
        "empirical_risk": sum(risk_emp) / S,
        "alpha": alpha,
        "ungated_success": sum(ungated_succ) / S,
        "gated_success": sum(gated_succ) / S,
    }


def mean_std(xs: List[float]) -> Tuple[float, float]:
    m = sum(xs) / len(xs)
    if len(xs) < 2:
        return m, 0.0
    var = sum((x - m) ** 2 for x in xs) / (len(xs) - 1)
    return m, math.sqrt(var)


def main() -> None:
    seeds = [0, 1, 2, 3, 4]
    methods = ["unconstrained", "global_dual", "per_slice_dual", "full"]
    labels = {
        "unconstrained": "B1 Unconstrained max-return RL",
        "global_dual": "B2 Global success constraint",
        "per_slice_dual": "B3 Per-slice constraint (ours w/o CRC)",
        "full": "B4 SR-RL-EMBC (full)",
    }
    summary: Dict[str, Dict[str, List[float]]] = {}
    per_slice_all: Dict[str, List[List[float]]] = {}
    extras: List[Dict[str, float]] = []

    for method in methods:
        metrics = {"mean_success": [], "worst_success": [], "mean_return": [],
                   "violations": [], "min_slack": []}
        slice_lists = []
        for seed in seeds:
            policy, pred, lam = train(method, seed)
            ev = evaluate_policy(policy)
            for key in metrics:
                metrics[key].append(ev[key])
            slice_lists.append(ev["per_slice"])
            if method == "full":
                extras.append(evaluate_full_extras(policy, pred, seed))
        summary[method] = metrics
        per_slice_all[method] = slice_lists

    print("=" * 78)
    print("SR-RL-EMBC synthetic chunk-level SMDP self-check (5 seeds, 60000 eps)")
    print("Slices/targets:", [(s.name, s.tau) for s in SLICES])
    print("=" * 78)
    print(f"{'method':<40s} {'meanSucc':>9s} {'worstSucc':>10s} "
          f"{'return':>7s} {'viol':>5s} {'minSlack':>9s}")
    for method in methods:
        m = summary[method]
        ms, _ = mean_std(m["mean_success"])
        ws, _ = mean_std(m["worst_success"])
        mr, _ = mean_std(m["mean_return"])
        mv = sum(m["violations"]) / len(seeds)
        msl, _ = mean_std(m["min_slack"])
        print(f"{labels[method]:<40s} {ms:9.3f} {ws:10.3f} "
              f"{mr:7.3f} {mv:5.2f} {msl:9.3f}")

    print("\nPer-slice task success rate (mean over seeds):")
    header = f"{'method':<28s}" + "".join(f"{s.name:>18s}" for s in SLICES)
    print(header)
    for method in methods:
        vals = []
        for g in range(S):
            vals.append(sum(row[g] for row in per_slice_all[method]) / len(seeds))
        print(f"{method:<28s}" + "".join(f"{v:18.3f}" for v in vals))

    e_temp, _ = mean_std([e["temperature"] for e in extras])
    e_pre, _ = mean_std([e["ece_before"] for e in extras])
    e_post, _ = mean_std([e["ece_after"] for e in extras])
    print("\nPredictor calibration (full):")
    print(f"  temperature T={e_temp:.2f}  ECE raw={e_pre:.4f} -> "
          f"temperature-scaled={e_post:.4f}")
    for key in ["coverage", "committed_failure", "empirical_risk",
                "ungated_success", "gated_success"]:
        val, _ = mean_std([e[key] for e in extras])
        print(f"  {key:<18s} = {val:.3f}")
    print(f"  CRC nominal alpha  = {extras[0]['alpha']:.3f}")
    print("  CRC thresholds per slice (seed 0):",
          [round(x, 3) for x in extras[0]["lambdas"]])
    print("=" * 78)


if __name__ == "__main__":
    main()
