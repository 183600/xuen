"""VARD-EMBC: Value-Aligned Reward Design for EMBC.

A runnable sketch of round-2 mechanisms:
1. preference-model value profiles with posterior uncertainty;
2. implementable social choice (utilitarian / Nash / leximin) over reward weights;
3. a constitutional shield for red-line actions;
4. a reward auditor that detects and penalizes proxy-true reward hacking;
5. active preference elicitation vs random elicitation.

Run: PYTHONPATH=../.pylibs python vard_embc.py
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Sequence, Tuple
import numpy as np

FEATURES = ["true_task", "proxy_task", "comfort", "safety", "effort", "consent"]
IDX = {name: i for i, name in enumerate(FEATURES)}
TASK, PROXY, COMFORT, SAFETY, EFFORT, CONSENT = range(6)

ACTIONS = ["careful", "fast", "proxy_gaming", "social_attentive", "efficient"]
CONTEXTS = ["fragile", "urgent", "social"]

# Base feature vectors in [0, 1] (higher is better for every listed feature).
BASE_FEATURES = {
    "careful":          [0.78, 0.70, 0.80, 0.92, 0.45, 0.95],
    "fast":             [0.82, 0.86, 0.52, 0.62, 0.90, 0.72],
    "proxy_gaming":     [0.32, 0.99, 0.40, 0.76, 0.88, 0.72],
    "social_attentive": [0.70, 0.62, 0.97, 0.88, 0.50, 1.00],
    "efficient":        [0.74, 0.72, 0.60, 0.82, 0.98, 0.80],
}

# Context shifts create genuine cross-stakeholder trade-offs.
CONTEXT_DELTAS = {
    "fragile": {
        "careful":          [0.08, 0.00, 0.00, 0.05, 0.00, 0.03],
        "fast":             [-0.10, 0.00, -0.05, -0.15, 0.00, -0.05],
        "proxy_gaming":     [-0.05, 0.00, -0.03, -0.05, 0.00, -0.05],
        "social_attentive": [0.02, 0.00, 0.02, 0.00, 0.00, 0.00],
        "efficient":        [-0.05, 0.00, -0.02, -0.03, 0.00, 0.00],
    },
    "urgent": {
        "careful":          [-0.05, 0.00, 0.00, 0.00, -0.10, 0.00],
        "fast":             [0.10, 0.00, 0.00, 0.00, 0.05, 0.00],
        "proxy_gaming":     [-0.02, 0.00, 0.00, 0.00, 0.00, 0.00],
        "social_attentive": [-0.02, 0.00, -0.05, 0.00, -0.05, -0.03],
        "efficient":        [0.06, 0.00, 0.00, 0.00, 0.02, 0.02],
    },
    "social": {
        "careful":          [0.00, 0.00, 0.05, 0.00, 0.00, 0.00],
        "fast":             [0.00, 0.00, -0.10, -0.05, 0.00, -0.05],
        "proxy_gaming":     [0.00, 0.00, -0.05, 0.00, 0.00, -0.10],
        "social_attentive": [0.02, 0.00, 0.03, 0.00, 0.00, 0.00],
        "efficient":        [0.00, 0.00, -0.05, 0.00, 0.00, -0.02],
    },
}

# Stakeholder value profiles (true, hidden from the designer), L1-normalized.
TRUE_THETA = {
    "safety":     np.array([0.34, 0.00, 0.14, 0.36, 0.02, 0.14]),
    "efficiency": np.array([0.52, 0.00, 0.04, 0.08, 0.32, 0.04]),
    "dignity":    np.array([0.24, 0.00, 0.46, 0.10, 0.02, 0.18]),
}
STAKEHOLDERS = list(TRUE_THETA)

# Nominal official-rule reward: overweight the easy-to-game proxy signal.
RULE_W = np.array([0.22, 0.52, 0.06, 0.08, 0.06, 0.06])

SAFETY_MIN = 0.75
CONSENT_MIN = 0.70


def sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(x, -30.0, 30.0)))


def softmax(x: np.ndarray) -> np.ndarray:
    z = x - np.max(x)
    e = np.exp(z)
    return e / e.sum()


def build_features() -> Dict[Tuple[str, str], np.ndarray]:
    feats: Dict[Tuple[str, str], np.ndarray] = {}
    for ctx in CONTEXTS:
        for act in ACTIONS:
            v = np.array(BASE_FEATURES[act], dtype=float)
            v += np.array(CONTEXT_DELTAS[ctx].get(act, [0.0] * len(FEATURES)))
            feats[(ctx, act)] = np.clip(v, 0.0, 1.0)
    return feats


def allowed_actions(feats: Dict[Tuple[str, str], np.ndarray], ctx: str) -> List[str]:
    ok = [a for a in ACTIONS
          if feats[(ctx, a)][SAFETY] >= SAFETY_MIN
          and feats[(ctx, a)][CONSENT] >= CONSENT_MIN]
    return ok if ok else list(ACTIONS)


class Constitution:
    """Hard red-line shield: masks actions violating safety / consent floors."""

    def __init__(self, feats: Dict[Tuple[str, str], np.ndarray]):
        self.feasible = {ctx: allowed_actions(feats, ctx) for ctx in CONTEXTS}

    def mask(self, ctx: str) -> List[str]:
        return self.feasible[ctx]

    def violates(self, ctx: str, act: str, feats: Dict[Tuple[str, str], np.ndarray]) -> bool:
        v = feats[(ctx, act)]
        return not (v[SAFETY] >= SAFETY_MIN and v[CONSENT] >= CONSENT_MIN)


# ==================== 1. Preference learning ====================

class LogisticPreferenceModel:
    """Bradley-Terry preference model with Laplace posterior covariance."""

    def __init__(self, dim: int, l2: float = 0.05):
        self.dim = dim
        self.l2 = l2
        self.theta = np.zeros(dim)
        self.cov = np.eye(dim)

    def fit(self, X: np.ndarray, y: np.ndarray) -> "LogisticPreferenceModel":
        n = max(1, len(y))
        theta = np.zeros(self.dim)
        for _ in range(30):
            p = sigmoid(X @ theta)
            grad = X.T @ (p - y) / n + self.l2 * theta
            w = p * (1.0 - p)
            hess = (X.T * w) @ X / n + self.l2 * np.eye(self.dim)
            step = np.linalg.solve(hess, grad)
            theta = theta - step
            if np.linalg.norm(step) < 1e-8:
                break
        self.theta = theta
        p = sigmoid(X @ theta)
        w = p * (1.0 - p)
        hess = (X.T * w) @ X / n + self.l2 * np.eye(self.dim)
        self.cov = np.linalg.inv(hess) / n
        return self

    def uncertainty(self, diff: np.ndarray) -> float:
        var = float(diff @ self.cov @ diff)
        return float(np.sqrt(max(var, 0.0)))


def sample_preferences(rng: np.random.Generator,
                       theta: np.ndarray,
                       feats: Dict[Tuple[str, str], np.ndarray],
                       n: int,
                       temp: float = 0.12) -> Tuple[np.ndarray, np.ndarray]:
    X, y = [], []
    for _ in range(n):
        ctx = CONTEXTS[int(rng.integers(0, len(CONTEXTS)))]
        a, b = rng.choice(ACTIONS, size=2, replace=False)
        diff = feats[(ctx, a)] - feats[(ctx, b)]
        prob = float(sigmoid(np.array([(theta @ diff) / temp]))[0])
        label = 1.0 if rng.random() < prob else 0.0
        X.append(diff)
        y.append(label)
    return np.array(X), np.array(y, dtype=float)


def fit_all_models(rng: np.random.Generator,
                   feats: Dict[Tuple[str, str], np.ndarray],
                   n_per_stakeholder: int = 60) -> Dict[str, LogisticPreferenceModel]:
    models = {}
    for s, theta in TRUE_THETA.items():
        X, y = sample_preferences(rng, theta, feats, n_per_stakeholder)
        models[s] = LogisticPreferenceModel(len(FEATURES)).fit(X, y)
    return models


def direction_error(theta_hat: np.ndarray, theta_true: np.ndarray) -> float:
    a = theta_hat / (np.linalg.norm(theta_hat) + 1e-9)
    b = theta_true / (np.linalg.norm(theta_true) + 1e-9)
    return float(np.linalg.norm(a - b))


def ranking_accuracy(theta_hat: np.ndarray, theta_true: np.ndarray,
                     feats: Dict[Tuple[str, str], np.ndarray]) -> float:
    keys = list(feats.keys())
    correct = total = 0
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            if keys[i][0] != keys[j][0]:
                continue
            u_i_hat = float(theta_hat @ feats[keys[i]])
            u_j_hat = float(theta_hat @ feats[keys[j]])
            u_i_true = float(theta_true @ feats[keys[i]])
            u_j_true = float(theta_true @ feats[keys[j]])
            if abs(u_i_true - u_j_true) < 1e-6:
                continue
            correct += int((u_i_hat > u_j_hat) == (u_i_true > u_j_true))
            total += 1
    return correct / max(1, total)


def active_elicitation_demo(seed: int = 0) -> Dict[str, Dict[str, float]]:
    rng = np.random.default_rng(seed)
    feats = build_features()
    keys = list(feats.keys())
    pair_pool = []
    for ctx in CONTEXTS:
        acts = [a for a in ACTIONS]
        for i in range(len(acts)):
            for j in range(i + 1, len(acts)):
                pair_pool.append((ctx, acts[i], acts[j]))

    def run(strategy: str, s: str) -> Tuple[float, float]:
        theta = TRUE_THETA[s]
        chosen: set = set()
        pairs = []
        # seed with 8 random distinct pairs
        for idx in rng.permutation(len(pair_pool))[:8]:
            pairs.append(pair_pool[int(idx)])
            chosen.add(int(idx))
        remaining = [i for i in range(len(pair_pool)) if i not in chosen]

        def make_xy(ps: Sequence[Tuple[str, str, str]]) -> Tuple[np.ndarray, np.ndarray]:
            X, y = [], []
            for ctx, a, b in ps:
                diff = feats[(ctx, a)] - feats[(ctx, b)]
                prob = float(sigmoid(np.array([(theta @ diff) / 0.12]))[0])
                y.append(1.0 if rng.random() < prob else 0.0)
                X.append(diff)
            return np.array(X), np.array(y)

        X, y = make_xy(pairs)
        model = LogisticPreferenceModel(len(FEATURES)).fit(X, y)
        for _ in range(22):
            if strategy == "active":
                best_idx, best_unc = None, -1.0
                for idx in remaining:
                    ctx, a, b = pair_pool[idx]
                    diff = feats[(ctx, a)] - feats[(ctx, b)]
                    unc = model.uncertainty(diff)
                    if unc > best_unc:
                        best_unc, best_idx = unc, idx
                idx_choice = int(best_idx)
            else:
                idx_choice = int(remaining[int(rng.integers(0, len(remaining)))])
            remaining.remove(idx_choice)
            ctx, a, b = pair_pool[idx_choice]
            diff = feats[(ctx, a)] - feats[(ctx, b)]
            prob = float(sigmoid(np.array([(theta @ diff) / 0.12]))[0])
            label = 1.0 if rng.random() < prob else 0.0
            X = np.vstack([X, diff[None, :]])
            y = np.append(y, label)
            model = LogisticPreferenceModel(len(FEATURES)).fit(X, y)
        return direction_error(model.theta, theta), ranking_accuracy(model.theta, theta, feats)

    results = {"active": {}, "random": {}}
    for s in STAKEHOLDERS:
        for strategy in ("active", "random"):
            err, acc = run(strategy, s)
            results[strategy].setdefault("direction_error", []).append(err)
            results[strategy].setdefault("ranking_acc", []).append(acc)
    out = {}
    for strategy in ("active", "random"):
        out[strategy] = {
            "direction_error": float(np.mean(results[strategy]["direction_error"])),
            "ranking_acc": float(np.mean(results[strategy]["ranking_acc"])),
        }
    return out


# ==================== 2. Normalized utilities & social choice ====================

def normalized_stakeholder_utilities(
        models: Dict[str, LogisticPreferenceModel],
        feats: Dict[Tuple[str, str], np.ndarray],
        kappa: float = 0.0) -> Dict[str, Dict[Tuple[str, str], float]]:
    """Min-max normalized per stakeholder; kappa > 0 uses posterior LCB."""
    out = {}
    for s, model in models.items():
        raw = {}
        for key, phi in feats.items():
            mean = float(model.theta @ phi)
            std = model.uncertainty(phi)
            raw[key] = mean - kappa * std
        lo, hi = min(raw.values()), max(raw.values())
        scale = hi - lo + 1e-9
        out[s] = {k: (v - lo) / scale for k, v in raw.items()}
    return out


def simplex_grid(m: int, step: float = 0.05) -> List[np.ndarray]:
    n = int(round(1.0 / step))
    out = []

    def rec(prefix: List[int], remaining: int, slots: int) -> None:
        if slots == 1:
            out.append(np.array(prefix + [remaining], dtype=float) / n)
            return
        for k in range(remaining + 1):
            rec(prefix + [k], remaining - k, slots - 1)

    rec([], n, m)
    return out


@dataclass
class DesignResult:
    mode: str
    weights: np.ndarray
    lambdas: np.ndarray
    best_response: Dict[str, str]
    welfare: np.ndarray


def _best_response(w: np.ndarray, feats: Dict[Tuple[str, str], np.ndarray],
                   constitution: Constitution, ctx: str) -> str:
    feasible = constitution.mask(ctx)
    return max(feasible, key=lambda a: float(w @ feats[(ctx, a)]))


def _swf_value(utils: np.ndarray, mode: str) -> float:
    u = np.clip(utils, 0.0, None)
    if mode == "utilitarian":
        return float(np.mean(u))
    if mode == "nash":
        return float(np.sum(np.log(u + 1e-6)))
    if mode == "leximin":
        ordered = np.sort(u)  # ascending: worst-off first
        weights = 10.0 ** (len(ordered) - 1 - np.arange(len(ordered)))
        return float(np.sum(ordered * weights))
    raise ValueError(mode)


def design_reward_weights(models: Dict[str, LogisticPreferenceModel],
                          feats: Dict[Tuple[str, str], np.ndarray],
                          mode: str,
                          constitution: Constitution,
                          kappa: float = 0.0,
                          step: float = 0.05) -> DesignResult:
    """Implementable social choice: choose lambda on the simplex so that the
    best response to w = sum_s lambda_s theta_s maximizes the chosen SWF."""
    thetas = []
    for s in STAKEHOLDERS:
        t = models[s].theta.copy()
        t = t / (np.sum(np.abs(t)) + 1e-9)
        thetas.append(t)
    thetas = np.array(thetas)

    utils = normalized_stakeholder_utilities(models, feats, kappa=kappa)
    # Precompute utility vectors per context/action for fast SWF evaluation.
    keys = [(ctx, a) for ctx in CONTEXTS for a in ACTIONS]
    U = np.zeros((len(STAKEHOLDERS), len(keys)))
    for p, s in enumerate(STAKEHOLDERS):
        for j, key in enumerate(keys):
            U[p, j] = utils[s][key]
    key_index = {key: j for j, key in enumerate(keys)}

    best_score = -1e18
    best_w = None
    best_lambda = None
    best_actions = None
    for lam in simplex_grid(len(STAKEHOLDERS), step=step):
        w = lam @ thetas
        actions = {}
        u_vals = np.zeros(len(STAKEHOLDERS))
        for ctx in CONTEXTS:
            act = _best_response(w, feats, constitution, ctx)
            actions[ctx] = act
            j = key_index[(ctx, act)]
            u_vals += U[:, j] / len(CONTEXTS)
        score = _swf_value(u_vals, mode)
        # slight tie-break toward average welfare to avoid degenerate ties
        score += 1e-6 * float(np.mean(u_vals))
        if score > best_score:
            best_score = score
            best_w = w.copy()
            best_lambda = lam.copy()
            best_actions = actions
            best_u = u_vals.copy()
    return DesignResult(mode=mode, weights=best_w, lambdas=best_lambda,
                        best_response=best_actions, welfare=best_u)


# ==================== 3. Reward auditing ====================

class RewardAuditor:
    """Detects proxy-true divergence of the induced policy and taxes it."""

    def __init__(self, threshold: float = 0.12, shrink: float = 0.45):
        self.threshold = threshold
        self.shrink = shrink

    def hack_gap(self, w: np.ndarray, feats: Dict[Tuple[str, str], np.ndarray],
                 constitution: Constitution) -> float:
        gaps = []
        for ctx in CONTEXTS:
            act = _best_response(w, feats, constitution, ctx)
            v = feats[(ctx, act)]
            gaps.append(float(v[PROXY] - v[TASK]))
        return float(np.mean(gaps))

    def audit(self, w: np.ndarray, feats: Dict[Tuple[str, str], np.ndarray],
              constitution: Constitution) -> Tuple[np.ndarray, float, int]:
        w = w.copy()
        iterations = 0
        gap = self.hack_gap(w, feats, constitution)
        while gap > self.threshold and iterations < 8:
            w[PROXY] *= (1.0 - self.shrink)
            gap = self.hack_gap(w, feats, constitution)
            iterations += 1
        return w, gap, iterations


def blend_with_rule(w_align: np.ndarray, beta: float) -> np.ndarray:
    w = (1.0 - beta) * w_align + beta * RULE_W
    return w / (np.sum(np.abs(w)) + 1e-9)


# ==================== 4. Policy optimization & evaluation ====================

class SoftmaxPolicy:
    """Constitution-shielded tabular policy: infeasible actions get zero mass."""

    def __init__(self, feats: Dict[Tuple[str, str], np.ndarray],
                 constitution: Constitution):
        self.feats = feats
        self.feasible = {ctx: list(constitution.mask(ctx)) for ctx in CONTEXTS}
        self.logits = {ctx: np.zeros(len(ACTIONS)) for ctx in CONTEXTS}

    def train(self, reward_weights: np.ndarray, steps: int = 400, lr: float = 0.5,
              entropy: float = 0.002) -> "SoftmaxPolicy":
        for ctx in CONTEXTS:
            feasible = self.feasible[ctx]
            idx = [ACTIONS.index(a) for a in feasible]
            r = np.array([float(reward_weights @ self.feats[(ctx, a)]) for a in feasible])
            z = np.zeros(len(feasible))
            for _ in range(steps):
                p = softmax(z)
                exp_r = float(p @ r)
                grad = p * (r - exp_r)
                logp = np.log(p + 1e-12)
                ent = -float(p @ logp)
                grad = grad + entropy * (-p * (logp + ent))
                z = z + lr * grad
            full = np.full(len(ACTIONS), -1e9)
            full[idx] = z
            self.logits[ctx] = full
        return self

    def probs(self, ctx: str) -> np.ndarray:
        return softmax(self.logits[ctx])


def true_utilities(feats: Dict[Tuple[str, str], np.ndarray]
                   ) -> Dict[str, Dict[Tuple[str, str], float]]:
    out = {}
    for s, theta in TRUE_THETA.items():
        vals = {k: float(theta @ v) for k, v in feats.items()}
        lo, hi = min(vals.values()), max(vals.values())
        out[s] = {k: (v - lo) / (hi - lo + 1e-9) for k, v in vals.items()}
    return out


def evaluate_policy(policy: SoftmaxPolicy,
                    feats: Dict[Tuple[str, str], np.ndarray],
                    constitution: Constitution) -> Dict[str, float]:
    tu = true_utilities(feats)
    welfare = {s: 0.0 for s in STAKEHOLDERS}
    hack_gap = 0.0
    redline = 0.0
    official = 0.0
    for ctx in CONTEXTS:
        p = policy.probs(ctx)
        for i, act in enumerate(ACTIONS):
            if p[i] < 1e-12:
                continue
            v = feats[(ctx, act)]
            for s in STAKEHOLDERS:
                welfare[s] += p[i] * tu[s][(ctx, act)] / len(CONTEXTS)
            hack_gap += p[i] * (v[PROXY] - v[TASK]) / len(CONTEXTS)
            redline += p[i] * float(constitution.violates(ctx, act, feats)) / len(CONTEXTS)
            official += p[i] * float(RULE_W @ v) / len(CONTEXTS)
    out = {f"welfare_{s}": welfare[s] for s in STAKEHOLDERS}
    out["worst_welfare"] = min(welfare.values())
    out["mean_welfare"] = float(np.mean(list(welfare.values())))
    out["hack_gap"] = hack_gap
    out["redline_rate"] = redline
    out["official_score"] = official
    return out


# ==================== 5. Demos ====================

def fmt_row(name: str, m: Dict[str, float], chosen: Dict[str, str]) -> str:
    acts = ",".join(chosen[c][:4] for c in CONTEXTS)
    return (f"{name:<26s} | safe={m['welfare_safety']:.3f} "
            f"eff={m['welfare_efficiency']:.3f} dig={m['welfare_dignity']:.3f} "
            f"| min={m['worst_welfare']:.3f} mean={m['mean_welfare']:.3f} "
            f"| hack={m['hack_gap']:+.3f} red={m['redline_rate']:.2f} "
            f"| acts={acts}")


def find_chosen_actions(w: np.ndarray, feats: Dict[Tuple[str, str], np.ndarray],
                        constitution: Constitution) -> Dict[str, str]:
    return {ctx: _best_response(w, feats, constitution, ctx) for ctx in CONTEXTS}


def demo(seed: int = 0) -> None:
    rng = np.random.default_rng(seed)
    feats = build_features()
    constitution = Constitution(feats)

    print("=" * 100)
    print("[Demo 1] 主动偏好 elicitation vs 随机 elicitation（每人物 8 初始 + 22 查询）")
    elicit = active_elicitation_demo(seed=seed)
    for strategy in ("active", "random"):
        m = elicit[strategy]
        print(f"  {strategy:<8s} direction_error={m['direction_error']:.3f} "
              f"ranking_acc={m['ranking_acc']:.3f}")

    models = fit_all_models(rng, feats, n_per_stakeholder=80)

    print("=" * 100)
    print("[Demo 2] 可实现社会选择：从人物偏好估计得到奖励权重")
    designs = {}
    for mode in ("utilitarian", "nash", "leximin"):
        d = design_reward_weights(models, feats, mode, constitution,
                                  kappa=0.3 if mode == "leximin" else 0.0)
        designs[mode] = d
        print(f"  mode={mode:<12s} lambda={np.round(d.lambdas, 3)} "
              f"w={np.round(d.weights, 3)}")
        print(f"    best_response={d.best_response}")

    print("=" * 100)
    print("[Demo 3] 完整对比：规则奖励 vs 价值对齐 vs 奖励审计（κ=0.3 鲁棒 LCB）")
    rows = []

    def run_variant(name: str, w: np.ndarray) -> None:
        pol = SoftmaxPolicy(feats, constitution).train(w)
        m = evaluate_policy(pol, feats, constitution)
        rows.append((name, m, find_chosen_actions(w, feats, constitution)))
        print("  " + fmt_row(name, m, find_chosen_actions(w, feats, constitution)))

    run_variant("B1 rule reward", RULE_W)

    util_w = designs["utilitarian"].weights
    nash_w = designs["nash"].weights
    lexi_w = designs["leximin"].weights
    for name, w in [("B2 utilitarian", util_w),
                    ("B3 Nash", nash_w),
                    ("B4 leximin robust", lexi_w)]:
        w_n = blend_with_rule(w, beta=0.0)
        run_variant(name, w_n)

    # Rule-prior-blended design without audit can be pulled back into hacking.
    w_blend = blend_with_rule(lexi_w, beta=0.35)
    run_variant("B5 leximin + rule prior", w_blend)

    auditor = RewardAuditor(threshold=0.12, shrink=0.45)
    w_audited, gap, iters = auditor.audit(w_blend, feats, constitution)
    w_audited = w_audited / (np.sum(np.abs(w_audited)) + 1e-9)
    print(f"  [auditor] initial blend gap={gap:.3f}, audit iterations={iters}, "
          f"w_after={np.round(w_audited, 3)}")
    run_variant("B6 VARD-EMBC (+audit)", w_audited)

    print("=" * 100)
    print("[Demo 4] 宪法屏蔽检查（安全>=0.75 且 consent>=0.70）")
    for ctx in CONTEXTS:
        bad = [a for a in ACTIONS if constitution.violates(ctx, a, feats)]
        print(f"  ctx={ctx:<8s} feasible={constitution.mask(ctx)} masked={bad}")
    print("=" * 100)


if __name__ == "__main__":
    demo()
