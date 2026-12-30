#!/usr/bin/env python3
"""OGUE-DIM: Object-Generalized Usability-Evaluated DIM (Round 7).

Zero third-party dependencies. Run `python ogue_dim_v7.py` to reproduce the
object-generalization and usability-evaluation simulation results.

Core additions over Round-6 DIM-MW:
  1. Object-Generalized Likelihood (OGL): kernel regression over object
     descriptors + OOD confidence tempering of the Bayesian intent update.
  2. Object-Aware Intent Middleware (OAIM): messages carry object fingerprint
     and generalization confidence; fusion weights are confidence/reputation
     weighted.
  3. Usability-Aware Shared Autonomy (UASA): closed-loop usability proxy
     (effectiveness, efficiency, learnability, recovery, trust calibration,
     workload) feeds back into the sharing threshold, confirmation rate and
     task cost.
"""
from __future__ import annotations

import math
import random
import statistics
from dataclasses import dataclass
from typing import Dict, List, Sequence, Tuple

# ---------------------------------------------------------------------------
# Basic math helpers (pure Python)
# ---------------------------------------------------------------------------

def clip(x: float, lo: float, hi: float) -> float:
    return lo if x < lo else hi if x > hi else x


def normalize(v: Sequence[float], eps: float = 1e-12) -> List[float]:
    s = sum(max(0.0, x) for x in v)
    if s <= eps:
        return [1.0 / len(v)] * len(v)
    return [max(0.0, x) / s for x in v]


def entropy(p: Sequence[float]) -> float:
    return -sum(x * math.log(x + 1e-12) for x in p if x > 0.0)


def norm_entropy(p: Sequence[float]) -> float:
    return entropy(p) / max(1e-12, math.log(len(p)))


def gaussian_logpdf_diag(o: Sequence[float], mu: Sequence[float], sigma: float) -> float:
    d = len(o)
    var = sigma * sigma
    sq = 0.0
    for a, b in zip(o, mu):
        sq += (a - b) * (a - b)
    return -0.5 * (d * math.log(2.0 * math.pi * var) + sq / var)


def dist2(a: Sequence[float], b: Sequence[float]) -> float:
    return sum((x - y) * (x - y) for x, y in zip(a, b))


# ---------------------------------------------------------------------------
# Problem constants
# ---------------------------------------------------------------------------

K = 5
N_AGENTS = 3
INTENT_PRIOR_DEMO = [0.24, 0.18, 0.26, 0.17, 0.15]

# Intent prototypes in a 4-D observation feature space.
BASE_MEAN = [
    [1.0, 0.0, 0.2, 0.1],
    [0.0, 1.0, 0.1, 0.2],
    [-1.0, 0.2, 0.0, 0.3],
    [0.2, -1.0, 0.4, 0.0],
    [0.0, 0.0, -1.0, 0.8],
]

# How object attributes (3-D) modulate each observation dimension.
W_OBJ = [
    [1.53, -0.72, 0.54],
    [0.36, 1.62, -0.90],
    [-1.17, 0.63, 1.44],
    [0.72, -1.35, 0.45],
]

DEMO_OBJECTS = [
    [0.00, 0.00, 0.00],
    [1.00, 0.00, 0.00],
    [0.00, 1.00, 0.00],
    [0.00, 0.00, 1.00],
    [1.00, 1.00, 0.00],
    [1.00, 0.00, 1.00],
    [0.00, 1.00, 1.00],
    [0.50, 0.50, 0.50],
]

NOVEL_OBJECTS = [
    [0.20, 0.80, 0.20],  # interpolation, near convex hull
    [0.80, 0.20, 0.80],  # interpolation, near convex hull
    [0.30, 0.30, 0.70],  # interpolation
    [0.95, 0.95, 0.95],  # near-OOD corner
]


def mean_obs(phi: int, x: Sequence[float]) -> List[float]:
    base = BASE_MEAN[phi]
    out = []
    for row in W_OBJ:
        out.append(base[len(out)] + sum(w * xi for w, xi in zip(row, x)))
    return out


def sample_gaussian_vec(rng: random.Random, mu: Sequence[float], sigma: float) -> List[float]:
    return [m + rng.gauss(0.0, sigma) for m in mu]


# ---------------------------------------------------------------------------
# 1. Object-Generalized Likelihood (OGL)
# ---------------------------------------------------------------------------

class ObjectGeneralizedLikelihood:
    """Kernel-regression observation model over object descriptors.

    Demo data are collected per (intent, demo object).  Prediction for a new
    object x is a kernel-weighted mixture of demo-object means.  Out-of-
    distribution confidence kappa(x) tempers the belief update so the agent
    does not become overconfident when extrapolating to unfamiliar objects.
    """

    def __init__(
        self,
        demo_objects: Sequence[Sequence[float]],
        demo_obs: Dict[Tuple[int, int], List[List[float]]],
        bandwidth: float = 0.45,
        ood_tau: float = 0.55,
        sigma: float = 0.85,
        use_object_conditioning: bool = True,
        use_ood_tempering: bool = True,
    ):
        self.demo_objects = [list(x) for x in demo_objects]
        self.bandwidth = bandwidth
        self.ood_tau = ood_tau
        self.sigma = sigma
        self.use_object_conditioning = use_object_conditioning
        self.use_ood_tempering = use_ood_tempering
        self.obj_means: Dict[Tuple[int, int], List[float]] = {}
        self.global_means: List[List[float]] = []

        for phi in range(K):
            pooled: List[List[float]] = []
            for oi in range(len(self.demo_objects)):
                samples = demo_obs[(phi, oi)]
                pooled.extend(samples)
                d = len(samples[0])
                self.obj_means[(phi, oi)] = [
                    sum(s[j] for s in samples) / len(samples) for j in range(d)
                ]
            d = len(pooled[0])
            self.global_means.append(
                [sum(s[j] for s in pooled) / len(pooled) for j in range(d)]
            )

    def _kernel_weights(self, x: Sequence[float]) -> List[float]:
        if not self.use_object_conditioning:
            return [1.0 / len(self.demo_objects)] * len(self.demo_objects)
        d2 = [dist2(x, xk) for xk in self.demo_objects]
        m = min(d2)
        raw = [math.exp(-(v - m) / (2.0 * self.bandwidth ** 2)) for v in d2]
        return normalize(raw)

    def ood_confidence(self, x: Sequence[float]) -> float:
        if not self.use_ood_tempering:
            return 1.0
        d_min = min(math.sqrt(dist2(x, xk)) for xk in self.demo_objects)
        kappa = math.exp(-(d_min ** 2) / (2.0 * self.ood_tau ** 2))
        return clip(kappa, 0.08, 1.0)

    def mean(self, phi: int, x: Sequence[float]) -> List[float]:
        if not self.use_object_conditioning:
            return list(self.global_means[phi])
        ws = self._kernel_weights(x)
        out = [0.0] * len(self.global_means[phi])
        for w, oi in zip(ws, range(len(self.demo_objects))):
            mu = self.obj_means[(phi, oi)]
            for j in range(len(out)):
                out[j] += w * mu[j]
        return out

    def log_likelihood(self, obs: Sequence[float], phi: int, x: Sequence[float]) -> float:
        mu = self.mean(phi, x)
        return gaussian_logpdf_diag(obs, mu, self.sigma)

    def likelihood(self, obs: Sequence[float], phi: int, x: Sequence[float]) -> float:
        # Stabilised likelihood (subtract max inside caller via log-space).
        return math.exp(clip(self.log_likelihood(obs, phi, x), -60.0, 60.0))

    def log_likelihood_tempered(self, obs: Sequence[float], phi: int, x: Sequence[float]) -> float:
        kappa = self.ood_confidence(x)
        return kappa * self.log_likelihood(obs, phi, x)

    def update_belief(self, belief: Sequence[float], obs: Sequence[float], x: Sequence[float]) -> List[float]:
        kappa = self.ood_confidence(x)
        logp = []
        for phi in range(K):
            ll = self.log_likelihood(obs, phi, x)
            logp.append(math.log(max(belief[phi], 1e-12)) + kappa * ll)
        m = max(logp)
        return normalize([math.exp(v - m) for v in logp])


# ---------------------------------------------------------------------------
# 2. Object-Aware Intent Middleware (OAIM)
# ---------------------------------------------------------------------------

@dataclass
class IntentMessage:
    agent_id: int
    t: int
    belief: List[float]
    kappa: float
    conf: float
    reputation: float
    obj_id: str


class ObjectAwareIntentMiddleware:
    """Publish/subscribe bus with confidence- and reputation-weighted fusion."""

    def __init__(self, use_kappa_weighting: bool = True, ttl: float = 5.0):
        self.use_kappa_weighting = use_kappa_weighting
        self.ttl = ttl
        self.cache: Dict[int, IntentMessage] = {}

    def publish(self, msg: IntentMessage) -> None:
        self.cache[msg.agent_id] = msg

    def subscribe(self, agent_id: int, now: int) -> List[IntentMessage]:
        out = []
        for j, msg in self.cache.items():
            if j == agent_id:
                continue
            if now - msg.t <= self.ttl:
                out.append(msg)
        return out

    def fuse(self, local_msg: IntentMessage, peer_msgs: Sequence[IntentMessage]) -> Tuple[List[float], float]:
        msgs = [local_msg] + list(peer_msgs)
        weights = []
        for m in msgs:
            if self.use_kappa_weighting:
                w = m.kappa * m.conf * m.reputation
            else:
                w = 1.0
            weights.append(max(w, 1e-6))
        s = sum(weights)
        weights = [w / s for w in weights]
        logp = [0.0] * K
        for w, m in zip(weights, msgs):
            for phi in range(K):
                logp[phi] += w * math.log(max(m.belief[phi], 1e-12))
        mx = max(logp)
        fused = normalize([math.exp(v - mx) for v in logp])
        kappa_fused = sum(w * m.kappa for w, m in zip(weights, msgs))
        return fused, kappa_fused


# ---------------------------------------------------------------------------
# 3. Usability evaluation & Usability-Aware Shared Autonomy (UASA)
# ---------------------------------------------------------------------------

@dataclass
class UsabilityResult:
    effectiveness: float
    efficiency: float
    learnability: float
    recovery: float
    trust_calibration: float
    workload: float
    ui: float


USABILITY_WEIGHTS = {
    "E": 0.28,
    "F": 0.20,
    "L": 0.12,
    "R": 0.10,
    "T": 0.15,
    "W": 0.15,  # contributes (1 - workload)
}


def compute_usability(
    success_rate: float,
    intervention_rate: float,
    confirmation_rate: float,
    first_half_success: float,
    second_half_success: float,
    recovery_rate: float,
    trust: float,
    reliability: float,
    belief_entropy: float,
) -> UsabilityResult:
    E = clip(success_rate, 0.0, 1.0)
    F = clip(1.0 / (1.0 + 1.4 * intervention_rate + 0.6 * confirmation_rate + 0.35 * belief_entropy), 0.0, 1.0)
    L = clip(0.5 + (second_half_success - first_half_success), 0.0, 1.0)
    R = clip(recovery_rate, 0.0, 1.0)
    T = clip(1.0 - abs(trust - reliability), 0.0, 1.0)
    W = clip(0.52 * intervention_rate + 0.18 * confirmation_rate + 0.20 * belief_entropy, 0.0, 1.0)
    ui = 100.0 * clip(
        USABILITY_WEIGHTS["E"] * E
        + USABILITY_WEIGHTS["F"] * F
        + USABILITY_WEIGHTS["L"] * L
        + USABILITY_WEIGHTS["R"] * R
        + USABILITY_WEIGHTS["T"] * T
        + USABILITY_WEIGHTS["W"] * (1.0 - W),
        0.0, 1.0,
    )
    return UsabilityResult(E, F, L, R, T, W, ui)


class UsabilityAwareSharedAutonomy:
    """Closes the usability loop: telemetry -> threshold/cost/confirmation."""

    def __init__(self, base_tau: float = 0.80, gamma: float = 0.30,
                 eta_workload: float = 0.55, kappa_confirmation: float = 0.25,
                 use_usability: bool = True):
        self.base_tau = base_tau
        self.gamma = gamma
        self.eta_workload = eta_workload
        self.kappa_confirmation = kappa_confirmation
        self.use_usability = use_usability
        self.workload_hat = 0.35
        self.trust_hat = 0.70
        self.recent_interventions = 0.25
        self.recent_success = 0.70

    def observe(self, success: bool, intervened: bool, belief: Sequence[float]) -> None:
        lr = 0.18
        self.recent_success = (1 - lr) * self.recent_success + lr * (1.0 if success else 0.0)
        self.recent_interventions = (1 - lr) * self.recent_interventions + lr * (1.0 if intervened else 0.0)
        h = norm_entropy(belief)
        self.workload_hat = clip(
            0.52 * self.recent_interventions + 0.20 * h + 0.28 * (1.0 - self.recent_success),
            0.0, 1.0,
        )
        self.trust_hat = clip(
            0.90 * self.trust_hat + 0.10 * self.recent_success,
            0.0, 1.0,
        )

    def threshold(self, belief: Sequence[float]) -> float:
        h = norm_entropy(belief)
        tau = self.base_tau * (1.0 - self.gamma * h)
        if self.use_usability:
            # High predicted workload -> lower sharing gate -> more automation
            # offloading; very low trust -> raise gate to keep human in loop.
            tau *= 1.0 - self.eta_workload * max(0.0, self.workload_hat - 0.18)
            tau *= 1.0 + 0.18 * max(0.0, 0.55 - self.trust_hat)
        return clip(tau, 0.35, 0.95)

    def confirmation_rate(self) -> float:
        if not self.use_usability:
            return 0.0
        base = 0.03
        load_term = 0.38 * max(0.0, self.workload_hat - 0.18)
        trust_term = 0.20 * max(0.0, 0.60 - self.trust_hat)
        return clip(base + load_term + trust_term, 0.0, 0.45)

    def cost(self, base_cost: float, lambda_i: float, belief_i: Sequence[float],
             belief_j: Sequence[float], kappa: float) -> float:
        m = [0.5 * (a + b) for a, b in zip(belief_i, belief_j)]
        js = 0.5 * (
            sum(a * math.log((a + 1e-12) / (b + 1e-12)) for a, b in zip(belief_i, m))
            + sum(b * math.log((b + 1e-12) / (a + 1e-12)) for a, b in zip(belief_j, m))
        )
        cost = base_cost * (1.0 + lambda_i + 0.5 * js)
        if self.use_usability:
            cost *= 1.0 + 0.20 * self.workload_hat + 0.30 * (1.0 - kappa)
        return cost


# ---------------------------------------------------------------------------
# Simulation setup
# ---------------------------------------------------------------------------

def build_demo_data(rng: random.Random, n_per_pair: int = 10) -> Dict[Tuple[int, int], List[List[float]]]:
    data: Dict[Tuple[int, int], List[List[float]]] = {}
    for phi in range(K):
        for oi, x in enumerate(DEMO_OBJECTS):
            mu = mean_obs(phi, x)
            data[(phi, oi)] = [sample_gaussian_vec(rng, mu, 0.85) for _ in range(n_per_pair)]
    return data


def run_episode_inference(
    rng: random.Random,
    model: ObjectGeneralizedLikelihood,
    true_phi: int,
    x_true: Sequence[float],
    steps: int = 6,
    descriptor_noise: float = 0.08,
    use_middleware: bool = True,
    use_kappa_fusion: bool = True,
    reputation: Sequence[float] | None = None,
) -> Tuple[List[List[float]], List[float]]:
    """Run one multi-agent intent inference episode.

    Each agent has a noisy local object descriptor and independent observation
    noise.  Returns per-step fused beliefs and per-agent OOD confidences at
    the final step.
    """
    if reputation is None:
        reputation = [1.0] * N_AGENTS
    bus = ObjectAwareIntentMiddleware(use_kappa_weighting=use_kappa_fusion)
    true_mean = mean_obs(true_phi, x_true)
    beliefs = [[1.0 / K] * K for _ in range(N_AGENTS)]
    kappas = [1.0] * N_AGENTS
    history: List[List[float]] = []

    for t in range(steps):
        msgs = []
        for i in range(N_AGENTS):
            x_i = [clip(v + rng.gauss(0.0, descriptor_noise), 0.0, 1.0) for v in x_true]
            obs = sample_gaussian_vec(rng, true_mean, 1.0)
            kappa = model.ood_confidence(x_i)
            local = model.update_belief(beliefs[i], obs, x_i)
            conf = clip(1.0 - norm_entropy(local), 0.05, 1.0)
            msgs.append(IntentMessage(i, t, local, kappa, conf, reputation[i], "obj"))
        fused_all = []
        for i in range(N_AGENTS):
            if use_middleware:
                peers = bus.subscribe(i, t)
                fused, _ = bus.fuse(msgs[i], peers)
            else:
                fused = msgs[i].belief
            fused_all.append(fused)
        # Keep per-agent beliefs local (heterogeneous) for next step.
        beliefs = fused_all
        if use_middleware:
            for m in msgs:
                bus.publish(m)
        kappas = [m.kappa for m in msgs]
        # Report belief of agent 0 (all agents see fused peers; compare agent 0).
        history.append(list(beliefs[0]))
    return history, kappas


def evaluate_object_generalization(
    rng: random.Random,
    use_object_conditioning: bool,
    use_ood_tempering: bool,
    use_kappa_fusion: bool,
    objects: Sequence[Sequence[float]],
    reps: int = 30,
    steps: int = 6,
) -> Dict[str, float]:
    demo_data = build_demo_data(rng, n_per_pair=10)
    model = ObjectGeneralizedLikelihood(
        DEMO_OBJECTS,
        demo_data,
        use_object_conditioning=use_object_conditioning,
        use_ood_tempering=use_ood_tempering,
    )
    correct = 0
    total = 0
    conf_list: List[float] = []
    acc_list: List[float] = []
    kappas: List[float] = []
    entropy_list: List[float] = []
    kl_gap_list: List[float] = []

    for x in objects:
        for true_phi in range(K):
            for _ in range(reps):
                hist, kp = run_episode_inference(
                    rng, model, true_phi, x, steps=steps,
                    use_middleware=True, use_kappa_fusion=use_kappa_fusion,
                )
                b = hist[-1]
                pred = max(range(K), key=lambda j: b[j])
                ok = 1.0 if pred == true_phi else 0.0
                correct += int(ok)
                total += 1
                conf_list.append(max(b))
                acc_list.append(ok)
                kappas.append(statistics.mean(kp))
                entropy_list.append(norm_entropy(b))
                # Approximate KL to true one-hot (probability assigned to truth).
                kl_gap_list.append(-math.log(max(b[true_phi], 1e-12)))

    acc = correct / total
    mean_conf = statistics.mean(conf_list)
    ece = abs(mean_conf - acc)
    # Simple 10-bin ECE
    bins = {i: [] for i in range(10)}
    for c, a in zip(conf_list, acc_list):
        idx = min(9, int(c * 10))
        bins[idx].append((c, a))
    ece = 0.0
    for vals in bins.values():
        if vals:
            ece += len(vals) / len(conf_list) * abs(
                statistics.mean(v[0] for v in vals) - statistics.mean(v[1] for v in vals)
            )
    return {
        "accuracy": acc,
        "mean_conf": mean_conf,
        "ece": ece,
        "mean_kappa": statistics.mean(kappas),
        "mean_entropy": statistics.mean(entropy_list),
        "mean_kl_truth": statistics.mean(kl_gap_list),
    }


# ---------------------------------------------------------------------------
# Usability closed-loop simulation
# ---------------------------------------------------------------------------

def run_usability_episode(
    rng: random.Random,
    model: ObjectGeneralizedLikelihood,
    uasa: UsabilityAwareSharedAutonomy,
    true_phi: int,
    x_true: Sequence[float],
    steps: int = 18,
    use_usability: bool = True,
    use_middleware: bool = True,
    fatigue: float = 0.0,
) -> Dict[str, float]:
    bus = ObjectAwareIntentMiddleware(use_kappa_weighting=True)
    true_mean = mean_obs(true_phi, x_true)
    beliefs = [[1.0 / K] * K for _ in range(N_AGENTS)]

    trust = 0.65
    successes: List[float] = []
    interventions: List[float] = []
    confirmations: List[float] = []
    entropies: List[float] = []
    recovery_flags: List[float] = []
    prev_failure = False

    for t in range(steps):
        msgs = []
        for i in range(N_AGENTS):
            x_i = [clip(v + rng.gauss(0.0, 0.08), 0.0, 1.0) for v in x_true]
            obs = sample_gaussian_vec(rng, true_mean, 1.0)
            kappa = model.ood_confidence(x_i)
            local = model.update_belief(beliefs[i], obs, x_i)
            conf = clip(1.0 - norm_entropy(local), 0.05, 1.0)
            msgs.append(IntentMessage(i, t, local, kappa, conf, 1.0, "obj"))
        fused_list = []
        for i in range(N_AGENTS):
            peers = bus.subscribe(i, t) if use_middleware else []
            if use_middleware:
                fused, _ = bus.fuse(msgs[i], peers)
            else:
                fused = msgs[i].belief
            fused_list.append(fused)
        beliefs = fused_list
        if use_middleware:
            for m in msgs:
                bus.publish(m)

        b = beliefs[0]
        kappa = statistics.mean(m.kappa for m in msgs)
        h = norm_entropy(b)

        # Reliability proxy: posterior mass on the true intent, discounted by
        # object-generalization confidence.
        p_truth = b[true_phi]
        reliability = clip(kappa * (0.30 + 0.70 * p_truth), 0.0, 0.99)
        tau = uasa.threshold(b)
        p_success = clip(reliability * (1.0 - 0.55 * max(0.0, tau - reliability)) + 0.10, 0.0, 0.99)

        confirmation = uasa.confirmation_rate() if use_usability else 0.0
        # Upside of confirmation: catches intent mismatch, improves success.
        p_success = clip(p_success + 0.34 * confirmation * (1.0 - p_truth), 0.0, 0.995)

        # Human intervention: driven by misalignment, uncertainty and low trust.
        p_misalign = 1.0 - p_truth
        offload = 0.18 * max(0.0, uasa.base_tau - tau) if use_usability else 0.0
        p_intervene = clip(
            0.48 * p_misalign + 0.20 * h + 0.22 * (1.0 - trust)
            + fatigue * (0.30 + 0.20 * h) - 0.65 * confirmation - offload,
            0.0, 0.9,
        )
        intervened = rng.random() < p_intervene
        success = rng.random() < p_success
        if intervened:
            # Human intervention can rescue a would-be failure.
            success = success or (rng.random() < 0.80)

        successes.append(1.0 if success else 0.0)
        interventions.append(1.0 if intervened else 0.0)
        confirmations.append(confirmation)
        entropies.append(h)

        if prev_failure and success:
            recovery_flags.append(1.0)
        elif prev_failure:
            recovery_flags.append(0.0)
        prev_failure = not success

        # Trust update: calibrated, slow-moving, with transparency bonus.
        transparency = 0.6 * confirmation + 0.15 * (1.0 - h)
        trust = clip(
            trust + 0.10 * ((1.0 if success else 0.0) - 0.68) + 0.035 * transparency,
            0.0, 1.0,
        )
        uasa.observe(success, intervened, b)

    half = steps // 2
    first_half = statistics.mean(successes[:half])
    second_half = statistics.mean(successes[half:])
    success_rate = statistics.mean(successes)
    intervention_rate = statistics.mean(interventions)
    confirmation_rate = statistics.mean(confirmations)
    recovery_rate = statistics.mean(recovery_flags) if recovery_flags else success_rate
    mean_h = statistics.mean(entropies)
    mean_trust = trust
    u = compute_usability(
        success_rate, intervention_rate, confirmation_rate,
        first_half, second_half, recovery_rate, mean_trust,
        success_rate, mean_h,
    )
    return {
        "E": u.effectiveness,
        "F": u.efficiency,
        "L": u.learnability,
        "R": u.recovery,
        "T": u.trust_calibration,
        "W": u.workload,
        "UI": u.ui,
        "intervention_rate": intervention_rate,
        "confirmation_rate": confirmation_rate,
        "trust": mean_trust,
    }


def evaluate_usability(
    rng: random.Random,
    use_object_conditioning: bool,
    use_ood_tempering: bool,
    use_usability: bool,
    n_episodes_per_intent: int = 16,
    steps: int = 18,
) -> Dict[str, float]:
    demo_data = build_demo_data(rng, n_per_pair=10)
    model = ObjectGeneralizedLikelihood(
        DEMO_OBJECTS, demo_data,
        use_object_conditioning=use_object_conditioning,
        use_ood_tempering=use_ood_tempering,
    )
    uasa = UsabilityAwareSharedAutonomy(use_usability=use_usability)
    results = []
    for ep in range(n_episodes_per_intent * K):
        # 75% seen/demo objects, 25% novel objects
        if rng.random() < 0.75:
            x = DEMO_OBJECTS[rng.randrange(len(DEMO_OBJECTS))]
        else:
            x = NOVEL_OBJECTS[rng.randrange(len(NOVEL_OBJECTS))]
        true_phi = rng.randrange(K)
        # Reset adaptation state between episodes.
        uasa = UsabilityAwareSharedAutonomy(use_usability=use_usability)
        results.append(run_usability_episode(
            rng, model, uasa, true_phi, x, steps=steps,
            use_usability=use_usability, use_middleware=True,
        ))
    keys = ["E", "F", "L", "R", "T", "W", "UI", "intervention_rate",
            "confirmation_rate", "trust"]
    return {k: statistics.mean(r[k] for r in results) for k in keys}


def main() -> None:
    rng = random.Random(20261230)
    print("=" * 72)
    print("OGUE-DIM (Round 7): Object Generalization + Usability Evaluation")
    print("=" * 72)

    # --- Part A: object generalization --------------------------------------
    # Fit demo data once with one RNG stream, then evaluate variants.
    demo_data = build_demo_data(random.Random(99), n_per_pair=10)

    variants = {
        "DIM-MW (object-agnostic)": dict(
            use_object_conditioning=False, use_ood_tempering=False, use_kappa_fusion=False
        ),
        "OG-DIM (object-cond, no kappa)": dict(
            use_object_conditioning=True, use_ood_tempering=False, use_kappa_fusion=False
        ),
        "OGUE-DIM (full)": dict(
            use_object_conditioning=True, use_ood_tempering=True, use_kappa_fusion=True
        ),
    }

    print("\n[Part A] Intent inference accuracy on seen (demo) vs novel objects")
    print("-" * 72)
    print(f"{'variant':38s} {'seen':>7s} {'novel':>7s} {'gap':>7s} {'ECE':>7s} {'kappa':>7s}")
    table_a = {}
    for name, cfg in variants.items():
        seen = _eval_static(
            demo_data, cfg, DEMO_OBJECTS, seed=101, reps=24
        )
        novel = _eval_static(
            demo_data, cfg, NOVEL_OBJECTS, seed=202, reps=24
        )
        gap = seen["accuracy"] - novel["accuracy"]
        table_a[name] = (seen, novel, gap)
        print(
            f"{name:38s} {seen['accuracy']*100:6.1f}% {novel['accuracy']*100:6.1f}% "
            f"{gap*100:6.1f}% {novel['ece']:7.3f} {novel['mean_kappa']:7.3f}"
        )

    # --- Part B: usability evaluation -------------------------------------
    print("\n[Part B] Closed-loop usability evaluation (75% demo / 25% novel)")
    print("-" * 72)
    header = f"{'variant':34s} {'UI':>6s} {'E':>5s} {'F':>5s} {'L':>5s} {'R':>5s} {'T':>5s} {'W':>5s} {'intv':>5s}"
    print(header)
    table_b = {}
    systems = {
        "B1 DIM-MW (no OG, no UE)": dict(
            use_object_conditioning=False, use_ood_tempering=False, use_usability=False
        ),
        "B2 OG-DIM (OG only)": dict(
            use_object_conditioning=True, use_ood_tempering=True, use_usability=False
        ),
        "B3 U-DIM (UE only)": dict(
            use_object_conditioning=False, use_ood_tempering=False, use_usability=True
        ),
        "B4 OGUE-DIM (OG + UE)": dict(
            use_object_conditioning=True, use_ood_tempering=True, use_usability=True
        ),
    }
    for name, cfg in systems.items():
        r = _eval_usability_static(demo_data, cfg, seed=303)
        table_b[name] = r
        print(
            f"{name:34s} {r['UI']:6.1f} {r['E']:5.3f} {r['F']:5.3f} {r['L']:5.3f} "
            f"{r['R']:5.3f} {r['T']:5.3f} {r['W']:5.3f} {r['intervention_rate']:5.3f}"
        )

    print("\n[Part C] Fatigue / high-workload injection (fatigue = 0.30)")
    print("-" * 72)
    print(header)
    fatigue_table = {}
    for name in ["B2 OG-DIM (OG only)", "B4 OGUE-DIM (OG + UE)"]:
        r = _eval_usability_static(demo_data, systems[name], seed=404, fatigue=0.30)
        fatigue_table[name] = r
        print(
            f"{name:34s} {r['UI']:6.1f} {r['E']:5.3f} {r['F']:5.3f} {r['L']:5.3f} "
            f"{r['R']:5.3f} {r['T']:5.3f} {r['W']:5.3f} {r['intervention_rate']:5.3f}"
        )

    # --- Derived headline numbers -----------------------------------------
    seen_full, novel_full, gap_full = table_a["OGUE-DIM (full)"]
    seen_base, novel_base, gap_base = table_a["DIM-MW (object-agnostic)"]
    ug = table_a["OGUE-DIM (full)"]
    b1 = table_b["B1 DIM-MW (no OG, no UE)"]
    b4 = table_b["B4 OGUE-DIM (OG + UE)"]

    print("\n" + "=" * 72)
    print("Headline results")
    print("-" * 72)
    print(f"Novel-object intent accuracy : {novel_base['accuracy']*100:.1f}% -> {novel_full['accuracy']*100:.1f}% (+{(novel_full['accuracy']-novel_base['accuracy'])*100:.1f} pp)")
    print(f"Generalization gap (seen-novel): {gap_base*100:.1f} pp -> {gap_full*100:.1f} pp")
    print(f"Novel-object calibration ECE : {novel_base['ece']:.3f} -> {novel_full['ece']:.3f}")
    print(f"Usability Index (UI, 0-100)  : {b1['UI']:.1f} -> {b4['UI']:.1f} (+{b4['UI']-b1['UI']:.1f})")
    print(f"Workload W                   : {b1['W']:.3f} -> {b4['W']:.3f}")
    print(f"Intervention rate            : {b1['intervention_rate']:.3f} -> {b4['intervention_rate']:.3f}")
    print(f"Effectiveness E              : {b1['E']:.3f} -> {b4['E']:.3f}")
    print(f"Trust calibration T          : {b1['T']:.3f} -> {b4['T']:.3f}")
    print("=" * 72)


def _model_kwargs(cfg):
    return {
        "use_object_conditioning": cfg.get("use_object_conditioning", False),
        "use_ood_tempering": cfg.get("use_ood_tempering", False),
    }


def _eval_static(demo_data, cfg, objects, seed, reps=24, steps=6):
    rng = random.Random(seed)
    model = ObjectGeneralizedLikelihood(DEMO_OBJECTS, demo_data, **_model_kwargs(cfg))
    correct = 0
    total = 0
    conf_list = []
    acc_list = []
    kappas = []
    entropies = []
    kls = []
    for x in objects:
        for true_phi in range(K):
            for _ in range(reps):
                hist, kp = run_episode_inference(
                    rng, model, true_phi, x, steps=steps,
                    use_middleware=True,
                    use_kappa_fusion=cfg.get("use_kappa_fusion", False),
                )
                b = hist[-1]
                pred = max(range(K), key=lambda j: b[j])
                ok = 1.0 if pred == true_phi else 0.0
                correct += int(ok)
                total += 1
                conf_list.append(max(b))
                acc_list.append(ok)
                kappas.append(statistics.mean(kp))
                entropies.append(norm_entropy(b))
                kls.append(-math.log(max(b[true_phi], 1e-12)))
    acc = correct / total
    bins = {i: [] for i in range(10)}
    for c, a in zip(conf_list, acc_list):
        bins[min(9, int(c * 10))].append((c, a))
    ece = 0.0
    for vals in bins.values():
        if vals:
            ece += len(vals) / len(conf_list) * abs(
                statistics.mean(v[0] for v in vals) - statistics.mean(v[1] for v in vals)
            )
    return {
        "accuracy": acc,
        "mean_conf": statistics.mean(conf_list),
        "ece": ece,
        "mean_kappa": statistics.mean(kappas),
        "mean_entropy": statistics.mean(entropies),
        "mean_kl_truth": statistics.mean(kls),
    }


def _eval_usability_static(demo_data, cfg, seed, n_per_intent=16, steps=18, fatigue=0.0):
    rng = random.Random(seed)
    model = ObjectGeneralizedLikelihood(DEMO_OBJECTS, demo_data, **_model_kwargs(cfg))
    results = []
    for ep in range(n_per_intent * K):
        if rng.random() < 0.75:
            x = DEMO_OBJECTS[rng.randrange(len(DEMO_OBJECTS))]
        else:
            x = NOVEL_OBJECTS[rng.randrange(len(NOVEL_OBJECTS))]
        true_phi = rng.randrange(K)
        uasa = UsabilityAwareSharedAutonomy(use_usability=cfg["use_usability"])
        results.append(run_usability_episode(
            rng, model, uasa, true_phi, x, steps=steps,
            use_usability=cfg["use_usability"], use_middleware=True, fatigue=fatigue,
        ))
    keys = ["E", "F", "L", "R", "T", "W", "UI", "intervention_rate",
            "confirmation_rate", "trust"]
    return {k: statistics.mean(r[k] for r in results) for k in keys}


if __name__ == "__main__":
    main()
