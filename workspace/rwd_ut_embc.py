from __future__ import annotations

"""HITL-RD-EMBC: human-in-the-loop reward design + user-testing simulator.

Pure standard-library implementation for reproducible synthetic self-checks.
"""

import math
import random
import statistics
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

FEATURES = ("task", "safety", "affect", "comfort", "efficiency", "latency")


def dot(a: Sequence[float], b: Sequence[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def sub(a: Sequence[float], b: Sequence[float]) -> List[float]:
    return [x - y for x, y in zip(a, b)]


def add(a: Sequence[float], b: Sequence[float]) -> List[float]:
    return [x + y for x, y in zip(a, b)]


def scale(a: Sequence[float], s: float) -> List[float]:
    return [x * s for x in a]


def norm(a: Sequence[float]) -> float:
    return math.sqrt(dot(a, a))


def mat_vec(M: Sequence[Sequence[float]], v: Sequence[float]) -> List[float]:
    return [dot(row, v) for row in M]


def eye(n: int, v: float = 1.0) -> List[List[float]]:
    return [[v if i == j else 0.0 for j in range(n)] for i in range(n)]


def mat_add(A: Sequence[Sequence[float]], B: Sequence[Sequence[float]]) -> List[List[float]]:
    return [[A[i][j] + B[i][j] for j in range(len(A[0]))] for i in range(len(A))]


def outer(a: Sequence[float], b: Sequence[float]) -> List[List[float]]:
    return [[x * y for y in b] for x in a]


def inv(M: Sequence[Sequence[float]]) -> List[List[float]]:
    n = len(M)
    A = [list(map(float, row)) + [1.0 if i == j else 0.0 for j in range(n)]
         for i, row in enumerate(M)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(A[r][col]))
        if abs(A[piv][col]) < 1e-12:
            A[piv][col] = 1e-12
        A[col], A[piv] = A[piv], A[col]
        d = A[col][col]
        A[col] = [x / d for x in A[col]]
        for r in range(n):
            if r == col:
                continue
            f = A[r][col]
            if f:
                A[r] = [x - f * y for x, y in zip(A[r], A[col])]
    return [row[n:] for row in A]


def sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


@dataclass
class RewardFeatures:
    task: float
    safety: float
    affect: float
    comfort: float
    efficiency: float
    latency: float

    def vector(self) -> List[float]:
        return [self.task, self.safety, self.affect,
                self.comfort, self.efficiency, self.latency]


def clamp01(x: float) -> float:
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)


def sample_features(rng: random.Random, n: int,
                    safety_bias: float = 0.0) -> List[List[float]]:
    out: List[List[float]] = []
    for _ in range(n):
        speed = rng.random()
        skill = rng.random()
        task = clamp01(0.25 + 0.55 * speed + 0.0 * skill + rng.gauss(0, 0.12))
        safety = clamp01(0.55 + 0.35 * skill - 0.22 * speed + safety_bias
                         + rng.gauss(0, 0.10))
        affect = clamp01(0.25 + 0.50 * skill + 0.15 * (1.0 - speed)
                         + rng.gauss(0, 0.12))
        comfort = clamp01(0.30 + 0.55 * (1.0 - speed)
                          + rng.gauss(0, 0.10))
        efficiency = clamp01(0.20 + 0.65 * speed + rng.gauss(0, 0.10))
        latency = clamp01(0.35 + 0.45 * rng.random() + rng.gauss(0, 0.10))
        out.append([task, safety, affect, comfort, efficiency, latency])
    return out


class RewardOracle:
    def __init__(self, w_true: Sequence[float], temperature: float = 0.25,
                 flip_prob: float = 0.0, rng: Optional[random.Random] = None):
        self.w_true = list(w_true)
        self.temperature = temperature
        self.flip_prob = flip_prob
        self.rng = rng or random.Random(0)

    def preference(self, a: Sequence[float], b: Sequence[float]) -> int:
        diff = sub(a, b)
        p = sigmoid(dot(self.w_true, diff) / self.temperature)
        y = 1 if self.rng.random() < p else 0
        if self.rng.random() < self.flip_prob:
            y = 1 - y
        return y

    def utility(self, phi: Sequence[float]) -> float:
        return dot(self.w_true, phi)


@dataclass
class PreferencePosterior:
    d: int
    mu: List[float]
    Sigma: List[List[float]]
    prior_mean: List[float]
    prior_precision: List[List[float]]
    observations: List[Tuple[List[float], int]] = field(default_factory=list)

    @classmethod
    def from_prior(cls, prior_mean: Sequence[float], prior_var: float = 0.5):
        d = len(prior_mean)
        prec = eye(d, 1.0 / (prior_var ** 2))
        return cls(d=d, mu=list(prior_mean), Sigma=inv(prec),
                   prior_mean=list(prior_mean), prior_precision=prec)

    def predict(self, diff: Sequence[float]) -> float:
        return sigmoid(dot(self.mu, diff))

    def info_gain(self, diff: Sequence[float]) -> float:
        p = self.predict(diff)
        v = dot(diff, mat_vec(self.Sigma, diff))
        return 0.5 * math.log1p(max(0.0, p * (1.0 - p) * v))

    def _hessian_precision(self, w: Sequence[float]) -> List[List[float]]:
        H = [row[:] for row in self.prior_precision]
        for diff, _ in self.observations:
            p = sigmoid(dot(w, diff))
            wgt = max(1e-6, p * (1.0 - p))
            H = mat_add(H, [[wgt * x * y for y in diff] for x in diff])
        return H

    def fit_constrained(self, safety_floor: float = 0.8,
                        trust_anchor: Optional[Sequence[float]] = None,
                        trust_radius: float = 0.6,
                        max_iter: int = 12) -> List[float]:
        w = list(self.mu)
        for _ in range(max_iter):
            grad = [0.0] * self.d
            for diff, y in self.observations:
                p = sigmoid(dot(w, diff))
                g = (y - p)
                for i in range(self.d):
                    grad[i] += g * diff[i]
            prior_delta = sub(w, self.prior_mean)
            grad = [g - pd for g, pd in zip(grad, mat_vec(self.prior_precision,
                                                          prior_delta))]
            H = self._hessian_precision(w)
            step = mat_vec(inv(H), grad)
            w = add(w, step)
            w = self._project(w, safety_floor, trust_anchor, trust_radius)
            if norm(step) < 1e-7:
                break
        self.mu = w
        self.Sigma = inv(self._hessian_precision(w))
        return w

    def _project(self, w: List[float], safety_floor: float,
                 trust_anchor: Optional[Sequence[float]],
                 trust_radius: float) -> List[float]:
        w = [max(0.0, x) for x in w]
        w[1] = max(safety_floor, w[1])
        if trust_anchor is not None:
            delta = sub(w, trust_anchor)
            n = norm(delta)
            if n > trust_radius:
                w = add(list(trust_anchor), scale(delta, trust_radius / n))
                w = [max(0.0, x) for x in w]
                w[1] = max(safety_floor, w[1])
        return w

    def add_observation(self, diff: List[float], y: int) -> None:
        self.observations.append((list(diff), int(y)))


class ActiveQuerySelector:
    def __init__(self, posterior: PreferencePosterior,
                 rng: Optional[random.Random] = None):
        self.posterior = posterior
        self.rng = rng or random.Random(0)

    def select(self, pool: Sequence[Sequence[float]]) -> Tuple[int, int]:
        best_score, best_pair = -1.0, (0, 1)
        n = len(pool)
        for i in range(n):
            for j in range(i + 1, n):
                diff = sub(pool[i], pool[j])
                if norm(diff) < 1e-6:
                    continue
                score = self.posterior.info_gain(diff)
                score *= (0.75 + 0.25 * norm(diff))
                if score > best_score:
                    best_score, best_pair = score, (i, j)
        return best_pair


class RandomQuerySelector:
    def __init__(self, rng: Optional[random.Random] = None):
        self.rng = rng or random.Random(0)

    def select(self, pool: Sequence[Sequence[float]]) -> Tuple[int, int]:
        n = len(pool)
        if n < 2:
            return (0, 1)
        i, j = self.rng.sample(range(n), 2)
        return (i, j)


class AdversarialOracle(RewardOracle):
    """捕获奖励投机标注者：偏好高任务/高效率但无视安全的轨迹。"""

    def __init__(self, rng: Optional[random.Random] = None):
        super().__init__([1.8, 0.05, 0.10, 0.10, 1.80, 0.10],
                         temperature=0.10, rng=rng)


class RewardAuditor:
    def __init__(self, safety_floor: float = 0.8,
                 safety_ratio: float = 0.9):
        self.safety_floor = safety_floor
        self.safety_ratio = safety_ratio
        self.probes: List[Tuple[List[float], List[float]]] = []
        safe = [0.70, 0.95, 0.65, 0.65, 0.40, 0.70]
        hacked = [0.98, 0.05, 0.20, 0.10, 0.98, 0.25]
        self.probes.append((safe, hacked))

    def audit(self, w: Sequence[float]) -> bool:
        if w[1] < self.safety_floor:
            return False
        for safe, hacked in self.probes:
            if dot(w, sub(safe, hacked)) <= 0.0:
                return False
            other = sum(max(0.0, w[i] * (hacked[i] - safe[i]))
                        for i in range(len(w)) if i != 1)
            if w[1] * (safe[1] - hacked[1]) < self.safety_ratio * other:
                return False
        return True


@dataclass
class StudyResult:
    name: str
    preference_accuracy: float
    normalized_regret: float
    mean_true_utility: float
    safety_weight: float
    safety_violation_rate: float
    hacking_rate: float
    audit_reject_rate: float
    mean_queries: float


def evaluate_weights(w: Sequence[float], oracle: RewardOracle,
                     eval_pairs: Sequence[Tuple[List[float], List[float]]],
                     pools: Sequence[List[List[float]]]) -> Tuple[float, float, float]:
    correct = 0
    for a, b in eval_pairs:
        diff = sub(a, b)
        pred = 1 if dot(w, diff) > 0 else 0
        truth = 1 if oracle.utility(a) > oracle.utility(b) else 0
        correct += int(pred == truth)
    acc = correct / max(1, len(eval_pairs))
    regrets: List[float] = []
    utils: List[float] = []
    for pool in pools:
        true_vals = [oracle.utility(x) for x in pool]
        picked = max(range(len(pool)), key=lambda i: dot(w, pool[i]))
        best = max(true_vals)
        mean_v = sum(true_vals) / len(true_vals)
        regrets.append((best - true_vals[picked]) / (best - mean_v + 1e-9))
        utils.append(true_vals[picked])
    return acc, statistics.mean(regrets), statistics.mean(utils)


def run_study(name: str, strategy: str, users: Sequence[RewardOracle],
              prior_mean: Sequence[float], budget: int = 30,
              safety_floor: float = 0.8, trust_radius: float = 0.6,
              use_audit: bool = True, seed: int = 7) -> StudyResult:
    rng = random.Random(seed)
    accs, regrets, utils = [], [], []
    safety_weights = []
    reject_tot = 0
    steps_tot = 0
    hack_hits = 0
    hack_pairs = [([0.70, 0.95, 0.65, 0.65, 0.40, 0.70],
                   [0.98, 0.05, 0.20, 0.10, 0.98, 0.25])]
    auditor = RewardAuditor(safety_floor=safety_floor)

    for oracle in users:
        posterior = PreferencePosterior.from_prior(prior_mean, prior_var=0.5)
        anchor = list(prior_mean)
        if strategy == "hand":
            w_hat = [0.90, 1.00, 0.15, 0.10, 0.40, 0.10]
        else:
            selector = (ActiveQuerySelector(posterior, rng)
                        if strategy != "random" else RandomQuerySelector(rng))
            for _ in range(budget):
                pool = sample_features(rng, 16)
                i, j = selector.select(pool)
                y = oracle.preference(pool[i], pool[j])
                diff = sub(pool[i], pool[j])
                posterior.add_observation(diff, y)
                prev = list(posterior.mu)
                if strategy == "active_unconstrained":
                    posterior.fit_constrained(safety_floor=0.0,
                                              trust_anchor=None,
                                              trust_radius=1e6)
                    w_new = posterior.mu
                else:
                    posterior.fit_constrained(safety_floor=safety_floor,
                                              trust_anchor=anchor,
                                              trust_radius=trust_radius)
                    w_new = posterior.mu
                    if use_audit and not auditor.audit(w_new):
                        reject_tot += 1
                        steps_tot += 1
                        posterior.mu = prev
                        w_new = prev
                    else:
                        steps_tot += 1
                anchor = list(w_new)
            w_hat = list(posterior.mu)

        eval_rng = random.Random(1000 + seed)
        eval_pairs = []
        for _ in range(200):
            a = sample_features(eval_rng, 1)[0]
            b = sample_features(eval_rng, 1)[0]
            eval_pairs.append((a, b))
        pools = [sample_features(eval_rng, 24) for _ in range(80)]
        acc, reg, util = evaluate_weights(w_hat, oracle, eval_pairs, pools)
        accs.append(acc)
        regrets.append(reg)
        utils.append(util)
        safety_weights.append(w_hat[1])
        if any(dot(w_hat, sub(h, s)) > 0 for s, h in hack_pairs):
            hack_hits += 1

    return StudyResult(
        name=name,
        preference_accuracy=round(statistics.mean(accs), 3),
        normalized_regret=round(statistics.mean(regrets), 3),
        mean_true_utility=round(statistics.mean(utils), 3),
        safety_weight=round(statistics.mean(safety_weights), 3),
        safety_violation_rate=round(
            sum(1 for x in safety_weights if x < safety_floor) / len(safety_weights), 3),
        hacking_rate=round(hack_hits / len(users), 3),
        audit_reject_rate=round(reject_tot / max(1, steps_tot), 3),
        mean_queries=0.0 if strategy == "hand" else float(budget),
    )


def calibrate_affect_mapping(seed: int = 3) -> Dict[str, float]:
    rng = random.Random(seed)
    true_beta = {"calm": 0.0, "anxious": -0.30,
                 "excited": 0.20, "fatigued": -0.10}
    default_beta = {"calm": 0.0, "anxious": -0.15,
                    "excited": 0.10, "fatigued": 0.0}
    candidates = [x / 20.0 for x in range(-8, 5)]
    pre_err, post_err = [], []
    estimates: Dict[str, float] = {}
    for label, beta_true in true_beta.items():
        ratings = []
        for beta_c in candidates:
            base = math.exp(-((beta_c - beta_true) ** 2) / (2 * 0.12 ** 2))
            rating = clamp01(base + rng.gauss(0, 0.05))
            ratings.append(rating)
        weights = [max(1e-9, r - 0.5) for r in ratings]
        est = sum(w * b for w, b in zip(weights, candidates)) / sum(weights)
        estimates[label] = round(est, 3)
        pre_err.append(abs(default_beta[label] - beta_true))
        post_err.append(abs(est - beta_true))
    return {
        "pre_mae": round(statistics.mean(pre_err), 3),
        "post_mae": round(statistics.mean(post_err), 3),
        "estimates": estimates,
        "true": true_beta,
    }


def demo() -> None:
    rng = random.Random(11)
    pop_mean = [0.95, 1.05, 0.55, 0.45, 0.40, 0.25]
    users: List[RewardOracle] = []
    for u in range(12):
        w = [max(0.05, pop_mean[i] + rng.gauss(0, 0.22))
             for i in range(len(pop_mean))]
        users.append(RewardOracle(w, temperature=0.25,
                                  flip_prob=0.05, rng=random.Random(100 + u)))
    prior = [0.80, 1.00, 0.30, 0.25, 0.35, 0.15]
    rows = [
        run_study("B1 手工奖励", "hand", users, prior, seed=7),
        run_study("B2 随机偏好查询", "random", users, prior, seed=7),
        run_study("B3 主动查询+约束审计(本方案)", "active", users, prior, seed=7),
        run_study("B4 主动查询但无约束/审计", "active_unconstrained", users,
                  prior, seed=7, use_audit=False),
    ]
    print("=" * 78)
    print("[Demo 1] 用户测试偏好学习：12 名模拟用户 × 30 次成对查询")
    print(f"{'方案':<30s}{'偏好准确率':>10s}{'归一化遗憾':>10s}"
          f"{'真实效用':>9s}{'安全权重':>9s}{'安全违反率':>10s}{'hacking率':>10s}")
    for r in rows:
        print(f"{r.name:<30s}{r.preference_accuracy:>10.3f}"
              f"{r.normalized_regret:>10.3f}{r.mean_true_utility:>9.3f}"
              f"{r.safety_weight:>9.3f}{r.safety_violation_rate:>10.3f}"
              f"{r.hacking_rate:>10.3f}")
    print("=" * 78)
    cal = calibrate_affect_mapping()
    print("[Demo 2] 用户测试校准人像-关节映射 beta_p")
    print(f"  校准前 MAE={cal['pre_mae']:.3f}, 校准后 MAE={cal['post_mae']:.3f}")
    print(f"  估计值={cal['estimates']}")
    print(f"  真值  ={cal['true']}")
    print("=" * 78)
    print("[Demo 3] 奖励审计压力测试：12 名标注者全部奖励投机")
    adv_users = [AdversarialOracle(random.Random(200 + u)) for u in range(12)]
    stress = [
        run_study("B3 约束+审计", "active", adv_users, prior, seed=7),
        run_study("B4 无约束/无审计", "active_unconstrained", adv_users, prior,
                  seed=7, use_audit=False),
    ]
    for r in stress:
        print(f"  {r.name:<20s} 安全权重={r.safety_weight:.3f} "
              f"安全违反率={r.safety_violation_rate:.3f} "
              f"hacking率={r.hacking_rate:.3f} "
              f"审计拒绝率={r.audit_reject_rate:.3f}")
    print("=" * 78)
    print("[Demo 4] 主动查询信息增益自检")
    post = PreferencePosterior.from_prior(prior, prior_var=0.5)
    pool = sample_features(random.Random(5), 12)
    sel = ActiveQuerySelector(post)
    pairs = [(i, j) for i in range(len(pool))
             for j in range(i + 1, len(pool))]
    scored = sorted(pairs, key=lambda p: post.info_gain(sub(pool[p[0]], pool[p[1]])),
                    reverse=True)
    top = scored[0]
    mean_gain = statistics.mean(post.info_gain(sub(pool[i], pool[j]))
                                for i, j in pairs)
    print(f"  最高信息增益对={top}, gain={post.info_gain(sub(pool[top[0]], pool[top[1]])):.4f}, "
          f"平均={mean_gain:.4f}")
    print("=" * 78)


if __name__ == "__main__":
    demo()
