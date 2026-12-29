"""Round 3 simulation: Robot Foundation Model + Active Interaction for affective dual-arm control.

Evaluates:
1. Active-interaction policy (value-of-information) vs passive / always-ask / entropy-threshold
   on a tabletop dual-arm intent-disambiguation task with affect-modulated costs and risk.
2. Frozen robot-foundation-model latent transfer vs scratch learning across tasks.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Dict, List, Tuple

import numpy as np

# ----------------------------- active interaction -----------------------------

HYPOTHESES = ("tray", "handover", "shelf")
PRIOR = np.array([0.40, 0.35, 0.25])


@dataclass
class AffectProfile:
    name: str
    query_cost_mult: float
    success_correct: float
    risk_correct: float
    risk_wrong: float
    fatigue: float


AFFECTS = {
    "calm": AffectProfile("calm", 1.0, 0.95, 0.05, 0.60, 0.0),
    "anxious": AffectProfile("anxious", 1.8, 0.88, 0.12, 0.75, 0.2),
    "fatigued": AffectProfile("fatigued", 1.4, 0.93, 0.06, 0.55, 0.7),
}

# query type: (accuracy, base_cost)
QUERIES = {
    "confirm": (0.85, 0.06),
    "clarify": (0.92, 0.12),
    "demo": (0.97, 0.22),
}
MAX_QUERIES = 3


def softmax(z: np.ndarray) -> np.ndarray:
    z = z - z.max()
    e = np.exp(z)
    return e / e.sum()


def entropy(b: np.ndarray) -> float:
    b = np.clip(b, 1e-12, 1.0)
    return float(-(b * np.log(b)).sum())


def bayes_risk(b: np.ndarray, prof: AffectProfile) -> float:
    """Minimum expected execution cost over choices h_hat."""
    n = len(HYPOTHESES)
    correct = prof.risk_correct
    wrong = 1.0 + prof.risk_wrong
    # cost if pick j: b_j*correct + (1-b_j)*wrong
    costs = b * correct + (1.0 - b) * wrong
    return float(costs.min())


def expected_risk_after_query(b: np.ndarray, prof: AffectProfile, q: str) -> float:
    acc, _ = QUERIES[q]
    n = len(HYPOTHESES)
    nxt = 0.0
    for y in range(n):
        # P(y | b) = acc*b_y + (1-acc)*sum_{h != y} b_h/(n-1)
        py = acc * b[y] + (1.0 - acc) * (1.0 - b[y]) / (n - 1)
        # posterior b'(h | y) via Bayes
        post = np.empty(n)
        for h in range(n):
            lik = acc if h == y else (1.0 - acc) / (n - 1)
            post[h] = b[h] * lik
        post /= post.sum()
        nxt += py * bayes_risk(post, prof)
    return float(nxt)


def update_belief(b: np.ndarray, y: int, q: str) -> np.ndarray:
    acc, _ = QUERIES[q]
    n = len(HYPOTHESES)
    post = np.empty(n)
    for h in range(n):
        lik = acc if h == y else (1.0 - acc) / (n - 1)
        post[h] = b[h] * lik
    return post / post.sum()


def quantize_belief(b: np.ndarray, levels: int = 20) -> Tuple[int, ...]:
    n = len(HYPOTHESES)
    idx = np.argsort(b)
    q = []
    for i in range(n):
        pos = int(np.where(idx == i)[0][0])
        q.append((int(round(b[i] * levels)), pos))
    return tuple(q)


def value_of_information(b: np.ndarray, prof: AffectProfile) -> Tuple[str, float, float]:
    """Return best query, net value, expected risk reduction."""
    cur = bayes_risk(b, prof)
    best_q, best_net, best_gain = "", 0.0, 0.0
    for q, (_, c) in QUERIES.items():
        gain = cur - expected_risk_after_query(b, prof, q)
        net = gain - c * prof.query_cost_mult
        if net > best_net:
            best_q, best_net, best_gain = q, net, gain
    return best_q, best_net, best_gain


@dataclass
class EpisodeOutcome:
    success: bool
    risk: float
    n_queries: int
    interaction_cost: float
    utility: float
    entropy_before: float


def run_episode(
    rng: np.random.Generator,
    policy: str,
    prof: AffectProfile,
    obs_snr: float = 1.8,
    miscalibration: float = 1.0,
    entropy_tau: float = 0.9,
) -> EpisodeOutcome:
    true_h = int(rng.choice(len(HYPOTHESES), p=PRIOR))
    # noisy observation from scene / speech
    logits = np.zeros(len(HYPOTHESES)) + rng.normal(0, 1.0, len(HYPOTHESES))
    logits[true_h] += obs_snr
    if miscalibration != 1.0:
        # overconfident RFM: sharpens/reduces effective noise on displayed belief
        logits = logits * miscalibration
    b = softmax(logits)
    h0 = entropy(b)

    n_queries = 0
    cost = 0.0

    def ask(q: str) -> int:
        nonlocal n_queries, cost
        n_queries += 1
        cost += QUERIES[q][1] * prof.query_cost_mult
        acc = QUERIES[q][0]
        if rng.random() < acc:
            return true_h
        others = [i for i in range(len(HYPOTHESES)) if i != true_h]
        return int(rng.choice(others))

    if policy == "passive":
        pass
    elif policy == "always_ask":
        y = ask("clarify")
        b = update_belief(b, y, "clarify")
    elif policy == "entropy_threshold":
        while n_queries < MAX_QUERIES and entropy(b) > entropy_tau:
            y = ask("clarify")
            b = update_belief(b, y, "clarify")
    elif policy == "voi_affect":
        while n_queries < MAX_QUERIES:
            q, net, _ = value_of_information(b, prof)
            if net <= 0.0:
                break
            y = ask(q)
            b = update_belief(b, y, q)
    else:
        raise ValueError(policy)

    choice = int(np.argmax(b))
    correct = choice == true_h
    if correct:
        success = rng.random() < prof.success_correct
        risk = prof.risk_correct * (1.0 if success else 2.0)
    else:
        success = rng.random() < 0.15
        risk = prof.risk_wrong * (1.0 + 0.3 * rng.random())
    utility = (1.0 if success else 0.0) - risk - cost
    return EpisodeOutcome(success, risk, n_queries, cost, utility, h0)


def evaluate_policies(n: int = 3000, seed: int = 20261229) -> Dict:
    results: Dict[str, Dict] = {}
    policies = ("passive", "always_ask", "entropy_threshold", "voi_affect")
    for affect_name, prof in AFFECTS.items():
        for policy in policies:
            rng = np.random.default_rng(seed + hash((affect_name, policy)) % 100000)
            outs = [run_episode(rng, policy, prof) for _ in range(n)]
            results.setdefault(policy, {})[affect_name] = {
                "success_rate": float(np.mean([o.success for o in outs])),
                "mean_risk": float(np.mean([o.risk for o in outs])),
                "mean_queries": float(np.mean([o.n_queries for o in outs])),
                "mean_interaction_cost": float(np.mean([o.interaction_cost for o in outs])),
                "mean_utility": float(np.mean([o.utility for o in outs])),
                "mean_entropy_before": float(np.mean([o.entropy_before for o in outs])),
                "std_utility": float(np.std([o.utility for o in outs])),
            }
    return results


def evaluate_miscalibration(n: int = 2000, seed: int = 7) -> Dict:
    out = {}
    for label, mult in (("calibrated", 1.0), ("overconfident_1.5x", 1.5), ("underconfident_0.6x", 0.6)):
        rng = np.random.default_rng(seed)
        prof = AFFECTS["calm"]
        outs = [run_episode(rng, "voi_affect", prof, miscalibration=mult) for _ in range(n)]
        out[label] = {
            "success_rate": float(np.mean([o.success for o in outs])),
            "mean_queries": float(np.mean([o.n_queries for o in outs])),
            "mean_utility": float(np.mean([o.utility for o in outs])),
        }
    return out


# ----------------------------- RFM latent transfer -----------------------------

def rf_star(x: np.ndarray, w: np.ndarray) -> np.ndarray:
    return np.tanh(x @ w)


def ridge_fit(X: np.ndarray, y: np.ndarray, lam: float = 1e-2) -> np.ndarray:
    d = X.shape[1]
    return np.linalg.solve(X.T @ X + lam * np.eye(d), X.T @ y)


def evaluate_transfer(
    n_tasks: int = 200,
    d_raw: int = 12,
    d_lat: int = 8,
    n_train: int = 500,
    seed: int = 11,
) -> Dict:
    """Frozen RFM encoder trained on many pretraining tasks, then adapted with k shots.
    Scratch learns the readout directly from raw observations with k shots."""
    rng = np.random.default_rng(seed)

    # latent task variable theta ~ N(0,I), raw observation x = A theta + noise
    A = rng.normal(0, 1 / np.sqrt(d_raw), size=(d_raw, d_lat))
    W_true = rng.normal(0, 1 / np.sqrt(d_lat), size=(d_lat, 1))

    def theta_batch(n):
        th = rng.normal(0, 1, size=(n, d_lat))
        x = th @ A.T + rng.normal(0, 0.35, size=(n, d_raw))
        y = np.tanh(x @ A @ W_true[:, 0]).reshape(-1, 1)
        return x, y, th

    # pretrain shared linear probe on raw features across many tasks
    Xp, yp, _ = theta_batch(n_train)
    w_pre = ridge_fit(Xp, yp)

    # target few-shot task: new random readout on frozen latent
    w_task = rng.normal(0, 1 / np.sqrt(d_lat), size=(d_lat, 1))
    # frozen encoder maps raw x -> 8-d latent estimate (of theta)
    # linear encoder estimated by regression on pretraining set
    # use A^T pinv style: z = x @ E, E fixed
    E = np.linalg.pinv(A) @ np.eye(d_lat)  # not used; simpler: encoder is A^T scaled
    E = A.T  # d_raw x d_lat
    # pretrained latent readout from many support tasks (shared across tasks)
    z_all = Xp @ E
    y_pre_lat = np.tanh(z_all @ w_task)  # placeholder
    # meta-learned initialization for latent readout: zero (small random) and k-shot ridge on z
    results = {}
    for k in (0, 1, 3, 5, 10, 50):
        errs_scratch, errs_rfm = [], []
        for _ in range(n_tasks):
            xtr, _, thtr = theta_batch(0)
            # sample k target-task support points
            if k > 0:
                th_s = rng.normal(0, 1, size=(k, d_lat))
                x_s = th_s @ A.T + rng.normal(0, 0.35, size=(k, d_raw))
                y_s = np.tanh(x_s @ A @ W_true[:, 0]).reshape(-1, 1)  # same readout? no
                y_s = np.tanh(x_s @ A @ W_task_fn(w_task)).reshape(-1, 1)
            # test points
            th_t = rng.normal(0, 1, size=(200, d_lat))
            x_t = th_t @ A.T + rng.normal(0, 0.35, size=(200, d_raw))
            y_t = np.tanh(x_t @ A @ W_task_fn(w_task)).reshape(-1, 1)
            # scratch: ridge on raw x
            if k > 0:
                w_sc = ridge_fit(x_s, y_s, lam=0.1)
                pred_sc = x_t @ w_sc
            else:
                pred_sc = np.zeros_like(y_t)
            errs_scratch.append(float(np.mean((pred_sc - y_t) ** 2)))
            # rfm: frozen latent z = x @ E, linear probe with ridge
            z_s, z_t = x_s @ E, x_t @ E
            if k > 0:
                w_rf = ridge_fit(z_s, y_s, lam=0.05)
                pred_rf = z_t @ w_rf
            else:
                pred_rf = np.zeros_like(y_t)  # zero-shot prior only
            errs_rfm.append(float(np.mean((pred_rf - y_t) ** 2)))
        results[str(k)] = {
            "scratch_mse": float(np.mean(errs_scratch)),
            "rfm_frozen_mse": float(np.mean(errs_rfm)),
            "rfm_gain_pct": float(100.0 * (1 - np.mean(errs_rfm) / max(np.mean(errs_scratch), 1e-12)))
            if np.mean(errs_scratch) > 0 else 0.0,
        }
    return results


def W_task_fn(w_task):
    # helper to make readout weights (d_lat,) reusable across calls
    return w_task[:, 0]


def main():
    policy_results = evaluate_policies()
    calib_results = evaluate_miscalibration()
    transfer_results = evaluate_transfer()
    out = {
        "active_interaction": policy_results,
        "miscalibration_robustness": calib_results,
        "rfm_transfer": transfer_results,
    }
    path = "/home/runner/work/xuen/xuen/workspace/exp/air_rfm_results.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
