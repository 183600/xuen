from __future__ import annotations

"""IGR-EMBC: intent-grounded, real-world-generalized chunk controller.

Lightweight CPU simulation accompanying the round-4 research note.
It combines:
  1. Bayesian intent tracking over structured intents;
  2. deadline- and value-of-information-gated clarification;
  3. intent-conditioned chunk plans and verifiers;
  4. invariant feature gating across randomized training domains;
  5. split-conformal residual intervals and an OOD support gate;
  6. trust-region residual adaptation from verified chunk outcomes.
"""

from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Sequence, Tuple
import math

import numpy as np


# ---------------------------------------------------------------------------
# 1. Intent belief and clarification
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Intent:
    goal: str
    target: str
    constraint: str = "none"


def normalize(dist: Dict[Intent, float]) -> Dict[Intent, float]:
    total = sum(max(0.0, v) for v in dist.values())
    if total <= 0.0:
        return {k: 1.0 / max(1, len(dist)) for k in dist}
    return {k: max(0.0, v) / total for k, v in dist.items()}


def entropy(dist: Dict[Intent, float]) -> float:
    return -sum(p * math.log(p + 1e-12) for p in dist.values() if p > 0.0)


class IntentTracker:
    def __init__(self, priors: Dict[Intent, float]):
        self.belief: Dict[Intent, float] = normalize(dict(priors))
        self.history: List[Dict[Intent, float]] = [dict(self.belief)]

    def update(self, likelihood: Dict[Intent, float]) -> None:
        updated = {
            intent: self.belief[intent] * max(0.0, likelihood.get(intent, 1.0))
            for intent in self.belief
        }
        self.belief = normalize(updated)
        self.history.append(dict(self.belief))

    def entropy(self) -> float:
        return entropy(self.belief)

    def ranked(self) -> List[Tuple[Intent, float]]:
        return sorted(self.belief.items(), key=lambda kv: (-kv[1], kv[0].goal, kv[0].target))

    def top(self) -> Tuple[Intent, float]:
        return self.ranked()[0]

    def margin(self) -> float:
        ranking = self.ranked()
        if len(ranking) < 2:
            return ranking[0][1]
        return ranking[0][1] - ranking[1][1]

    def query_voi(
        self,
        attribute: str,
        answers: Sequence[str],
        likelihood_fn: Callable[[Intent, str], float],
    ) -> float:
        current = self.entropy()
        expected_posterior = 0.0
        for answer in answers:
            likelihood = {i: likelihood_fn(i, answer) for i in self.belief}
            evidence = sum(self.belief[i] * likelihood[i] for i in self.belief)
            if evidence <= 0.0:
                continue
            posterior = normalize(
                {i: self.belief[i] * likelihood[i] / evidence for i in self.belief}
            )
            expected_posterior += evidence * entropy(posterior)
        return max(0.0, current - expected_posterior)


def language_likelihood(intent: Intent) -> float:
    goal_weights = {"deliver": 0.90, "place": 0.10}
    return goal_weights.get(intent.goal, 0.01)


def gaze_likelihood(intent: Intent, observed_target: str, reliability: float = 0.95) -> float:
    return reliability if intent.target == observed_target else 1.0 - reliability


def build_intent_prior(targets: Sequence[str] = ("cup", "bottle")) -> Dict[Intent, float]:
    intents = [Intent(goal, target) for goal in ("deliver", "place") for target in targets]
    return {intent: 1.0 / len(intents) for intent in intents}


class ClarificationPlanner:
    def __init__(
        self,
        conf_act: float = 0.80,
        ask_cost: float = 0.10,
        irreversible_goals: Sequence[str] = ("deliver", "place"),
    ):
        self.conf_act = conf_act
        self.ask_cost = ask_cost
        self.irreversible_goals = tuple(irreversible_goals)

    @staticmethod
    def ask_feasible(
        latency_cmd: float,
        latency_human_p95: float,
        latency_obs: float,
        deadline: float,
        now: float = 0.0,
    ) -> bool:
        return latency_cmd + latency_human_p95 + latency_obs <= deadline - now

    def decide(
        self,
        tracker: IntentTracker,
        deadline: float,
        now: float = 0.0,
        latency: Tuple[float, float, float] = (0.08, 1.20, 0.05),
    ) -> Tuple[str, object, Dict[str, object]]:
        top_intent, top_prob = tracker.top()
        entropy_now = tracker.entropy()
        info: Dict[str, object] = {
            "entropy": round(entropy_now, 3),
            "margin": round(tracker.margin(), 3),
        }
        if top_prob >= self.conf_act:
            return "ACT", top_intent, info

        voi_target = tracker.query_voi(
            "target", ("cup", "bottle"), lambda i, a: gaze_likelihood(i, a, 0.95)
        )
        voi_goal = tracker.query_voi(
            "goal", ("deliver", "place"), lambda i, a: 0.95 if i.goal == a else 0.05
        )
        if voi_target >= voi_goal:
            attribute, voi = "target", voi_target
        else:
            attribute, voi = "goal", voi_goal
        feasible = self.ask_feasible(*latency, deadline, now)
        info.update({"voi": round(voi, 3), "attr": attribute, "feasible": feasible})

        if top_intent.goal in self.irreversible_goals:
            if feasible and voi > self.ask_cost:
                return "ASK", (attribute, voi), info
            if not feasible:
                return "DEFER", top_intent, info
        return "ACT", top_intent, info


# ---------------------------------------------------------------------------
# 2. Intent-conditioned chunk plans and verifiers
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ChunkPlan:
    intent: Intent
    chunks: Tuple[str, ...]
    final_verifier: str

    def verify(self, world: Dict[str, object]) -> bool:
        return bool(world.get(self.final_verifier, False))


def plan_for_intent(intent: Intent) -> ChunkPlan:
    if intent.goal == "deliver":
        return ChunkPlan(intent, ("approach", "grasp", "carry", "handoff"), "handoff_ok")
    if intent.goal == "place":
        return ChunkPlan(intent, ("approach", "grasp", "carry", "place"), "pose_and_force_ok")
    return ChunkPlan(intent, ("approach", "inspect"), "target_in_reach")


# ---------------------------------------------------------------------------
# 3. Domain-randomized simulation and invariant force prediction
# ---------------------------------------------------------------------------

FEATURE_NAMES = (
    "grip_soft",
    "grip_firm",
    "grip_suction",
    "fragile",
    "mass",
    "friction",
    "slope",
    "color_bias",
    "camera_gain",
)


DOMAIN_CONFIGS: Dict[str, Dict[str, object]] = {
    "nominal": dict(mass=(0.1, 0.6), friction=(0.6, 0.9), slope=(0.0, 10.0), noise=0.06, colork=2.0, gaink=1.5, ccol=0.03),
    "visual_shift": dict(mass=(0.1, 0.6), friction=(0.6, 0.9), slope=(0.0, 10.0), noise=0.07, colork=-2.0, gaink=-1.5, ccol=0.03),
    "heavy_train": dict(mass=(0.4, 1.3), friction=(0.4, 0.8), slope=(0.0, 15.0), noise=0.07, colork=0.3, gaink=0.2, ccol=0.05),
    "combined_shift": dict(mass=(0.6, 1.4), friction=(0.35, 0.7), slope=(0.0, 15.0), noise=0.08, colork=-1.2, gaink=-0.8, ccol=0.05),
    "ood": dict(mass=(1.7, 2.3), friction=(0.15, 0.35), slope=(0.0, 20.0), noise=0.08, colork=-0.8, gaink=-0.5, ccol=0.05),
}


def true_grip_force(mass: float, friction: float, fragile: float, slope: float, grip_mode: float) -> float:
    return 4.0 + 6.0 * mass + 3.0 * (1.0 - friction) + 2.0 * fragile + 0.5 * slope - 0.5 * grip_mode


def generate_domain(name: str, n: int, seed: int) -> Tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    cfg = DOMAIN_CONFIGS[name]
    mass = rng.uniform(*cfg["mass"], n)
    friction = rng.uniform(*cfg["friction"], n)
    slope = rng.uniform(*cfg["slope"], n)
    fragile = rng.integers(0, 2, n).astype(float)
    grip_mode = rng.integers(0, 3, n).astype(float)
    color_bias = cfg["colork"] * (mass - np.mean(cfg["mass"])) + rng.normal(0.0, cfg["ccol"], n)
    camera_gain = cfg["gaink"] * (friction - np.mean(cfg["friction"])) + rng.normal(0.0, cfg["ccol"], n)
    features = np.column_stack(
        [
            (grip_mode == 0).astype(float),
            (grip_mode == 1).astype(float),
            (grip_mode == 2).astype(float),
            fragile,
            mass,
            friction,
            slope,
            color_bias,
            camera_gain,
        ]
    )
    labels = np.array(
        [
            true_grip_force(mass[i], friction[i], fragile[i], slope[i], grip_mode[i])
            for i in range(n)
        ]
    )
    labels = labels + rng.normal(0.0, cfg["noise"], n)
    return features, labels


def _ridge_fit(
    features: np.ndarray,
    labels: np.ndarray,
    lam: float = 0.05,
    indices: Optional[Sequence[int]] = None,
) -> Dict[str, object]:
    idx = list(range(features.shape[1])) if indices is None else list(indices)
    subset = features[:, idx]
    mean = subset.mean(axis=0)
    scale = subset.std(axis=0) + 1e-9
    z = (subset - mean) / scale
    intercept = float(labels.mean())
    weights = np.linalg.solve(
        z.T @ z + lam * np.eye(len(idx)), z.T @ (labels - intercept)
    )
    return {"intercept": intercept, "weights": weights, "mean": mean, "scale": scale, "indices": idx}


def _predict(model: Dict[str, object], features: np.ndarray) -> np.ndarray:
    idx = list(model["indices"])
    z = (features[:, idx] - model["mean"]) / model["scale"]
    return float(model["intercept"]) + z @ model["weights"]


class InvariantForceModel:
    """Single-domain baseline vs multi-domain stable-feature model."""

    def __init__(self, lam: float = 0.05, min_effect: float = 0.15, stability_ratio: float = 0.5):
        self.lam = lam
        self.min_effect = min_effect
        self.stability_ratio = stability_ratio
        self.indices: List[int] = []
        self.model: Optional[Dict[str, object]] = None
        self.mu_all: Optional[np.ndarray] = None
        self.sd_all: Optional[np.ndarray] = None
        self.support_threshold: float = float("inf")
        self.conformal_q: float = float("inf")
        self.bias: float = 0.0

    def fit(self, datasets: Sequence[Tuple[np.ndarray, np.ndarray]]) -> "InvariantForceModel":
        per_domain_weights = []
        for features, labels in datasets:
            mean = features.mean(axis=0)
            scale = features.std(axis=0) + 1e-9
            z = (features - mean) / scale
            intercept = float(labels.mean())
            weights = np.linalg.solve(
                z.T @ z + self.lam * np.eye(z.shape[1]), z.T @ (labels - intercept)
            )
            per_domain_weights.append(weights)
        stacked = np.vstack(per_domain_weights)
        mean_w = stacked.mean(axis=0)
        std_w = stacked.std(axis=0)
        self.indices = [
            j
            for j in range(len(mean_w))
            if abs(mean_w[j]) > self.min_effect
            and std_w[j] < self.stability_ratio * abs(mean_w[j])
        ]
        if not self.indices:
            self.indices = list(range(stacked.shape[1]))
        all_features = np.vstack([d[0] for d in datasets])
        all_labels = np.concatenate([d[1] for d in datasets])
        self.model = _ridge_fit(all_features, all_labels, self.lam, self.indices)
        self.mu_all = all_features.mean(axis=0)
        self.sd_all = all_features.std(axis=0) + 1e-9
        return self

    def predict(self, features: np.ndarray) -> np.ndarray:
        return _predict(self.model, features) + self.bias

    def raw_predict(self, features: np.ndarray) -> np.ndarray:
        return _predict(self.model, features)

    def support_score(self, features: np.ndarray) -> np.ndarray:
        z = (features[:, self.indices] - self.mu_all[self.indices]) / self.sd_all[self.indices]
        return np.sqrt(np.mean(z ** 2, axis=1))

    def calibrate(
        self,
        features: np.ndarray,
        labels: np.ndarray,
        alpha: float = 0.10,
        ood_quantile: float = 0.99,
    ) -> None:
        residuals = np.abs(self.raw_predict(features) - labels)
        self.conformal_q = split_conformal_quantile(residuals, alpha)
        support_scores = self.support_score(features)
        self.support_threshold = float(np.quantile(support_scores, ood_quantile))

    def is_supported(self, features: np.ndarray) -> np.ndarray:
        return self.support_score(features) <= self.support_threshold

    def update_bias(self, features: np.ndarray, observed_label: float, step: float = 0.2, huber: float = 1.0) -> None:
        residual = float(observed_label - self.raw_predict(features.reshape(1, -1))[0])
        residual = float(np.clip(residual, -huber, huber))
        self.bias = (1.0 - step) * self.bias + step * residual


def split_conformal_quantile(abs_residuals: np.ndarray, alpha: float) -> float:
    n = len(abs_residuals)
    rank = min(n, int(math.ceil((n + 1) * (1.0 - alpha))))
    return float(np.sort(abs_residuals)[max(1, rank) - 1])


# ---------------------------------------------------------------------------
# 4. End-to-end evaluation helpers
# ---------------------------------------------------------------------------

def evaluate_intent_clarification(n_episodes: int = 500, seed: int = 0) -> Dict[str, float]:
    rng = np.random.default_rng(seed)
    greedy_wrong = 0
    ours_wrong = 0
    asks = 0
    defers = 0
    prior = build_intent_prior()

    for ep in range(n_episodes):
        true_target = "cup" if ep % 2 == 0 else "bottle"
        true_intent = Intent("deliver", true_target)
        has_gaze = bool(rng.random() < 0.60)
        observed_target: Optional[str] = None
        if has_gaze:
            observed_target = true_target if rng.random() < 0.95 else (
                "bottle" if true_target == "cup" else "cup"
            )

        baseline = IntentTracker(prior)
        baseline.update({i: language_likelihood(i) for i in baseline.belief})
        if has_gaze:
            baseline.update({i: gaze_likelihood(i, observed_target, 0.95) for i in baseline.belief})
        baseline_intent, _ = baseline.top()
        if baseline_intent.target != true_target:
            greedy_wrong += 1

        tracker = IntentTracker(prior)
        tracker.update({i: language_likelihood(i) for i in tracker.belief})
        if has_gaze:
            tracker.update({i: gaze_likelihood(i, observed_target, 0.95) for i in tracker.belief})
        planner = ClarificationPlanner()
        action, payload, _ = planner.decide(tracker, deadline=3.0)
        if action == "ASK":
            asks += 1
            attribute = payload[0]
            if attribute == "target":
                tracker.update({i: (0.99 if i.target == true_target else 0.01) for i in tracker.belief})
            else:
                tracker.update({i: (0.99 if i.goal == true_intent.goal else 0.01) for i in tracker.belief})
            action, payload, _ = planner.decide(tracker, deadline=3.0)
        if action == "DEFER":
            defers += 1
        elif action == "ACT":
            chosen = payload
            if chosen.target != true_target or chosen.goal != true_intent.goal:
                ours_wrong += 1

    return {
        "greedy_wrong_rate": greedy_wrong / n_episodes,
        "ours_wrong_rate": ours_wrong / n_episodes,
        "ask_rate": asks / n_episodes,
        "defer_rate": defers / n_episodes,
    }


def evaluate_domain_shift() -> Dict[str, object]:
    train = [
        generate_domain("nominal", 150, 0),
        generate_domain("visual_shift", 150, 1),
        generate_domain("heavy_train", 150, 2),
    ]
    calibration = generate_domain("combined_shift", 120, 3)
    combined = generate_domain("combined_shift", 400, 4)
    ood = generate_domain("ood", 200, 5)
    nominal = train[0]

    baseline = _ridge_fit(*nominal, lam=0.05)
    ours = InvariantForceModel().fit(train)
    ours.calibrate(*calibration, alpha=0.10, ood_quantile=0.99)

    results: Dict[str, object] = {
        "selected_features": [FEATURE_NAMES[j] for j in ours.indices],
        "conformal_q": ours.conformal_q,
        "support_threshold": ours.support_threshold,
        "mae": {},
        "coverage": {},
        "ood_abstain": {},
        "accepted_mae": {},
    }
    for name, (features, labels) in (
        ("nominal", nominal),
        ("visual_shift", train[1]),
        ("heavy_train", train[2]),
        ("combined_shift", combined),
        ("ood", ood),
    ):
        base_pred = _predict(baseline, features)
        our_pred = ours.raw_predict(features)
        residual = np.abs(our_pred - labels)
        supported = ours.is_supported(features)
        results["mae"][name] = {
            "baseline": float(np.mean(np.abs(base_pred - labels))),
            "ours": float(np.mean(residual)),
        }
        results["coverage"][name] = float(np.mean(residual <= ours.conformal_q))
        results["ood_abstain"][name] = float(np.mean(~supported))
        accepted = residual[supported]
        results["accepted_mae"][name] = float(np.mean(accepted)) if len(accepted) else None

    features_cal, labels_cal = calibration
    source_residual = np.abs(ours.raw_predict(features_cal) - labels_cal)
    results["source_calibration_coverage"] = float(np.mean(source_residual <= ours.conformal_q))

    features_a, labels_a = generate_domain("combined_shift", 80, 7)
    labels_a = labels_a + 0.8
    errors_adapt: List[float] = []
    for i in range(len(features_a)):
        pred = ours.predict(features_a[i : i + 1])[0]
        errors_adapt.append(abs(pred - labels_a[i]))
        ours.update_bias(features_a[i], float(labels_a[i]))
    raw_errors = np.abs(ours.raw_predict(features_a) - labels_a)
    results["adaptation"] = {
        "raw_mae": float(np.mean(raw_errors)),
        "first10_mae": float(np.mean(errors_adapt[:10])),
        "last10_mae": float(np.mean(errors_adapt[-10:])),
        "final_bias": float(ours.bias),
    }
    return results


def evaluate_intent_conditioned_verifier() -> Dict[str, bool]:
    world = {"handoff_ok": True, "pose_and_force_ok": False}
    deliver_plan = plan_for_intent(Intent("deliver", "cup"))
    place_plan = plan_for_intent(Intent("place", "cup"))
    return {
        "deliver_passes": deliver_plan.verify(world),
        "place_fails": not place_plan.verify(world),
        "deliver_chunks": list(deliver_plan.chunks),
        "place_chunks": list(place_plan.chunks),
    }


def demo() -> None:
    print("=" * 78)
    print("[Demo 1] 意图信念 + 澄清时机")
    intent_stats = evaluate_intent_clarification()
    print(f"  贪心直接执行错误意图率 = {intent_stats['greedy_wrong_rate']:.3f}")
    print(f"  IGR-EMBC 错误意图率     = {intent_stats['ours_wrong_rate']:.3f}")
    print(f"  澄清询问率 = {intent_stats['ask_rate']:.3f}, 延迟不可行推迟率 = {intent_stats['defer_rate']:.3f}")
    tracker = IntentTracker(build_intent_prior())
    tracker.update({i: language_likelihood(i) for i in tracker.belief})
    planner = ClarificationPlanner()
    for deadline in (3.0, 1.0):
        action, payload, info = planner.decide(tracker, deadline=deadline)
        print(f"  deadline={deadline:.1f}s -> {action}{payload if action == 'ASK' else ''} info={info}")
    print()

    print("=" * 78)
    print("[Demo 2] 同一事件轨迹、不同意图的验证谓词")
    verifier = evaluate_intent_conditioned_verifier()
    print(f"  deliver 块序列 {verifier['deliver_chunks']} -> passes={verifier['deliver_passes']}")
    print(f"  place   块序列 {verifier['place_chunks']} -> fails_as_expected={verifier['place_fails']}")
    print()

    print("=" * 78)
    print("[Demo 3] 多域不变特征门控 + 共形区间 + OOD 支持门")
    stats = evaluate_domain_shift()
    print(f"  选中不变特征: {stats['selected_features']}")
    print(f"  conformal_q={stats['conformal_q']:.3f}, support_threshold={stats['support_threshold']:.3f}")
    for name in ("nominal", "visual_shift", "heavy_train", "combined_shift", "ood"):
        mae = stats["mae"][name]
        print(
            f"  {name:<15s} MAE base={mae['baseline']:.3f} ours={mae['ours']:.3f} "
            f"coverage={stats['coverage'][name]:.3f} OOD_abstain={stats['ood_abstain'][name]:.3f} "
            f"accepted_MAE={stats['accepted_mae'][name]}"
        )
    print(f"  源校准覆盖率 = {stats['source_calibration_coverage']:.3f}")
    print()

    print("=" * 78)
    print("[Demo 4] 真机验证后的有界在线残差适配")
    adapt = stats["adaptation"]
    print(f"  未适配 MAE = {adapt['raw_mae']:.3f}")
    print(f"  前 10 块 MAE = {adapt['first10_mae']:.3f} -> 后 10 块 MAE = {adapt['last10_mae']:.3f}")
    print(f"  最终残差偏置估计 = {adapt['final_bias']:.3f}")
    print("=" * 78)


if __name__ == "__main__":
    demo()
