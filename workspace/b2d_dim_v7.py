#!/usr/bin/env python3
"""B2D-DIM: Benchmark-to-Deployment DIM-MW.

Zero third-party dependencies. Run `python b2d_dim_v7.py` to reproduce the
benchmark-to-deployment simulation results.
"""
from __future__ import annotations

import math
import random
import statistics
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

K = 5
N_AGENTS = 3
INTENT_PRIOR_DEMO = [0.30, 0.25, 0.20, 0.15, 0.10]
INTENT_RANK = [-1.0, -0.5, 0.0, 0.5, 1.0]


def clip(x: float, lo: float, hi: float) -> float:
    return lo if x < lo else hi if x > hi else x


def normalize(v: Sequence[float]) -> List[float]:
    s = sum(v)
    if s <= 1e-12:
        return [1.0 / len(v)] * len(v)
    return [x / s for x in v]


def entropy(p: Sequence[float]) -> float:
    return -sum(x * math.log(x + 1e-12) for x in p if x > 0)


def js_divergence(p: Sequence[float], q: Sequence[float]) -> float:
    m = [0.5 * (a + b) for a, b in zip(p, q)]
    return 0.5 * (
        sum(a * math.log((a + 1e-12) / (b + 1e-12)) for a, b in zip(p, m))
        + sum(b * math.log((b + 1e-12) / (a + 1e-12)) for a, b in zip(q, m))
    )


def temper_prior(prior: Sequence[float], temp: float) -> List[float]:
    if temp <= 1e-6:
        return normalize(prior)
    return normalize([max(x, 1e-12) ** (1.0 / temp) for x in prior])


@dataclass
class Scenario:
    name: str
    family: str
    stage: str
    shift: float
    loss: float
    ambiguity: float
    adversarial: float
    human: bool = True


def real_prior(shift: float) -> List[float]:
    return normalize([p * math.exp(1.6 * shift * z) for p, z in zip(INTENT_PRIOR_DEMO, INTENT_RANK)])


def build_benchmark(seed: int = 7) -> List[Scenario]:
    rng = random.Random(seed)
    families = ["handover", "co_carry", "shared_workspace", "dynamic_obstacle"]
    stages = ["sim", "digital_twin", "shadow", "field"]
    levels = [
        ("low", 0.15, 0.05, 0.15, 0.05),
        ("medium", 0.50, 0.15, 0.45, 0.15),
        ("high", 0.90, 0.30, 0.75, 0.30),
    ]
    scenarios: List[Scenario] = []
    for ti, (name, sh, lo, am, ad) in enumerate(levels):
        for fi, fam in enumerate(families):
            jitter = rng.uniform(-0.03, 0.03)
            scenarios.append(
                Scenario(
                    name=f"{name}-{fam}",
                    family=fam,
                    stage=stages[(ti + fi) % len(stages)],
                    shift=clip(sh + jitter, 0.0, 1.0),
                    loss=clip(lo + rng.uniform(-0.02, 0.02), 0.0, 1.0),
                    ambiguity=clip(am + rng.uniform(-0.03, 0.03), 0.0, 1.0),
                    adversarial=clip(ad + jitter, 0.0, 1.0),
                )
            )
    return scenarios


class DeploymentCalibrator:
    """Online mixture-prior calibration and drift estimation."""

    def __init__(self, alpha0: float = 0.05, kappa: float = 18.0):
        self.alpha0 = alpha0
        self.kappa = kappa
        self.alpha = alpha0
        self.online_counts = [1.0] * K
        self.episodes = 0

    def empirical(self) -> List[float]:
        return normalize(self.online_counts)

    def current_prior(self) -> List[float]:
        q = self.empirical()
        mixed = [(1.0 - self.alpha) * d + self.alpha * o
                 for d, o in zip(INTENT_PRIOR_DEMO, q)]
        return temper_prior(mixed, 1.0 + 1.2 * self.alpha)

    def observe_episode(self, inferred_dist: Sequence[float]) -> None:
        self.episodes += 1
        for k in range(K):
            self.online_counts[k] += float(inferred_dist[k])
        q = self.empirical()
        l1 = 0.5 * sum(abs(a - b) for a, b in zip(q, INTENT_PRIOR_DEMO))
        logit0 = math.log(max(self.alpha0, 1e-4) / (1.0 - self.alpha0 + 1e-4))
        self.alpha = 1.0 / (1.0 + math.exp(-(logit0 + self.kappa * (l1 - 0.08))))
        self.alpha = clip(self.alpha, 0.02, 0.95)


@dataclass
class MethodConfig:
    name: str
    use_prior: bool = True
    use_calibration: bool = True
    robust_fusion: bool = True
    use_gate: bool = True
    reactive: bool = False


@dataclass
class EpisodeResult:
    method: str
    scenario: str
    level: str
    success: int
    accuracy: float
    early_accuracy: float
    lead_time: float
    cost: float
    latency_ms: float
    bandwidth_kbps: float
    safety_violation: int
    fallback: float
    conflict: float
    entropy_final: float
    ece: float


class B2DDIM:
    def __init__(self, cfg: MethodConfig):
        self.cfg = cfg
        self.calibrator = DeploymentCalibrator()

    def local_posterior(self, prior: Sequence[float], obs_idx: int,
                        p_match: float, prev: Sequence[float]) -> List[float]:
        likelihood = [
            p_match if k == obs_idx else (1.0 - p_match) / (K - 1)
            for k in range(K)
        ]
        return normalize([a * b for a, b in zip(prev, likelihood)])

    def fuse_peer_beliefs(self, local: Sequence[float],
                          peers: List[Sequence[float]],
                          rep: List[float]) -> List[float]:
        if not peers:
            return local
        if self.cfg.robust_fusion:
            per_class = []
            for k in range(K):
                vals = sorted([local[k]] + [p[k] for p in peers])
                if len(vals) >= 3:
                    vals = vals[1:-1]
                per_class.append(statistics.mean(vals))
            return normalize(per_class)
        logs = [math.log(max(x, 1e-12)) for x in local]
        for j, p in enumerate(peers):
            w = rep[j] if j < len(rep) else 1.0
            for k in range(K):
                logs[k] += w * math.log(max(p[k], 1e-12))
        return normalize([math.exp(x) for x in logs])

    def run_episode(self, sc: Scenario, rng: random.Random,
                    episode_idx: int, rep_state: List[float]) -> EpisodeResult:
        p_true = real_prior(sc.shift)
        u = rng.random()
        acc_cdf = 0.0
        true_intent = K - 1
        for k, p in enumerate(p_true):
            acc_cdf += p
            if u <= acc_cdf:
                true_intent = k
                break

        if self.cfg.reactive:
            prior = [1.0 / K] * K
        elif self.cfg.use_calibration:
            prior = self.calibrator.current_prior()
        else:
            prior = list(INTENT_PRIOR_DEMO)

        beliefs = [list(prior) for _ in range(N_AGENTS)]
        weak_belief = [1.0 / K] * K
        confidence_time = None
        p_match_base = 0.72 - 0.30 * sc.ambiguity - 0.10 * sc.shift
        p_match = clip(p_match_base, 0.30, 0.95)
        obs_counts = [0] * K
        fb_steps = 0
        safety_count = 0
        latency_samples: List[float] = []
        bws: List[float] = []
        conflicts: List[float] = []
        entropies: List[float] = []
        t_req = rng.randint(12, 40)
        lead = 0.0
        early_acc = 0.0

        for t in range(60):
            new_beliefs: List[List[float]] = []
            for i in range(N_AGENTS):
                if rng.random() < p_match:
                    obs = true_intent
                else:
                    obs = rng.randrange(K)
                obs_counts[obs] += 1
                pm = p_match if i == 0 else clip(p_match - 0.03 * i, 0.25, 0.95)
                b = self.local_posterior(prior, obs, pm, beliefs[i])
                if i == 0:
                    weak_belief = self.local_posterior(weak_belief, obs, pm, weak_belief)
                new_beliefs.append(b)
            beliefs = new_beliefs

            sent = []
            for j in range(N_AGENTS):
                dropped = rng.random() < sc.loss
                if dropped:
                    continue
                bj = beliefs[j]
                if j > 0 and rng.random() < sc.adversarial:
                    wrong = (true_intent + rng.randint(1, K - 1)) % K
                    spoof = [0.05 / (K - 1)] * K
                    spoof[wrong] = 0.95
                    bj = spoof
                sent.append(bj)

            fused = []
            for i in range(N_AGENTS):
                peers = [p for j, p in enumerate(sent) if j != i]
                rep = [rep_state[j] for j in range(N_AGENTS) if j != i and j < len(rep_state)]
                b = self.fuse_peer_beliefs(beliefs[i], peers, rep)
                fused.append(b)
            beliefs = fused

            drift = 0.5 * sum(abs(a - b) for a, b in zip(prior, INTENT_PRIOR_DEMO))
            mean_h = statistics.mean(entropy(b) for b in beliefs)
            conflict = statistics.mean(
                js_divergence(beliefs[0], beliefs[j]) for j in range(1, N_AGENTS)
            )
            risk = 0.35 * drift + 0.25 * conflict + 0.15 * sc.loss + 0.30 * sc.adversarial + 0.18 * (mean_h / math.log(K))
            fallback = self.cfg.use_gate and risk > 0.28
            if fallback:
                fb_steps += 1
                conflict *= 0.60
            safety_step = 0.0005 + 0.0018 * sc.ambiguity + 0.0018 * sc.adversarial + 0.0012 * sc.loss
            if self.cfg.reactive:
                safety_step += 0.0015
            if fallback:
                safety_step *= 0.15
            if rng.random() < safety_step:
                safety_count += 1

            if t == 7:
                b0 = beliefs[0]
                a_ok = 1 if max(range(K), key=lambda k: b0[k]) == true_intent else 0
                early_acc = 0.5 * a_ok + 0.5 * float(b0[true_intent])
            if confidence_time is None:
                best = max(range(K), key=lambda k: beliefs[0][k])
                if best == true_intent and max(beliefs[0]) > 0.72:
                    confidence_time = t
            entropies.append(statistics.mean(entropy(b) for b in beliefs))
            conflicts.append(conflict)
            latency_samples.append(11.0 + 3.0 * self.cfg.use_prior + 2.0 * sc.loss
                                   + (3.5 if fallback else 0.0) + rng.random())
            bws.append((N_AGENTS * K * 8 * (12 if not self.cfg.reactive else 0))
                       / 1000.0 * (1.1 - 0.25 * sc.loss))

        final_b = beliefs[0]
        obs_dist = normalize(weak_belief)
        arg_ok = 1 if max(range(K), key=lambda k: final_b[k]) == true_intent else 0
        soft = float(final_b[true_intent])
        acc = 0.5 * arg_ok + 0.5 * soft
        if confidence_time is not None:
            lead = max(0.0, min(10.0, t_req - confidence_time))
        if self.cfg.reactive:
            lead = 0.0

        pool = 0.95 if not self.cfg.reactive else 0.62
        conflict_mean = statistics.mean(conflicts)
        h_final = statistics.mean(entropies[-5:])
        drift_pen = sc.shift * (0.08 if (self.cfg.use_calibration and not self.cfg.reactive) else 0.34)
        adv_pen = sc.adversarial * (0.10 if self.cfg.robust_fusion else 0.30)
        loss_pen = sc.loss * (0.12 if self.cfg.use_gate else 0.22)
        amb_pen = sc.ambiguity * 0.16
        safety_rate = safety_count / 60.0
        p_complete = clip(
            0.16 + 0.62 * acc + 0.20 * pool - drift_pen - adv_pen - loss_pen
            - amb_pen - 0.18 * conflict_mean - 1.5 * safety_rate,
            0.02, 0.98,
        )
        task_success = 1 if rng.random() < p_complete else 0
        success = 1 if (task_success and safety_count == 0) else 0
        cost = 1.0 + 0.45 * (1.0 - acc) + 0.35 * conflict_mean + 0.18 * (1.0 - pool)
        cost += 0.10 * (fb_steps / 60.0) + 0.08 * sc.shift
        latency_p99 = max(latency_samples) + 2.0
        bw_mean = statistics.mean(bws)
        calib_gap = abs(max(final_b) - (1.0 if arg_ok else 0.0))

        if self.cfg.use_calibration:
            self.calibrator.observe_episode(obs_dist)

        return EpisodeResult(
            method=self.cfg.name, scenario=sc.name, level=sc.name.split("-")[0],
            success=success, accuracy=acc, early_accuracy=early_acc, lead_time=lead, cost=cost,
            latency_ms=latency_p99, bandwidth_kbps=bw_mean,
            safety_violation=safety_count, fallback=fb_steps / 60.0,
            conflict=conflict_mean, entropy_final=h_final, ece=calib_gap,
        )

def aggregate(results: List[EpisodeResult]) -> Dict[str, float]:
    n = len(results)
    return {
        "completion": sum(r.success for r in results) / n,
        "accuracy": statistics.mean(r.accuracy for r in results),
        "early_accuracy": statistics.mean(r.early_accuracy for r in results),
        "lead_time": statistics.mean(r.lead_time for r in results),
        "cost": statistics.mean(r.cost for r in results),
        "latency_ms": statistics.mean(r.latency_ms for r in results),
        "bandwidth_kbps": statistics.mean(r.bandwidth_kbps for r in results),
        "safety_per_1k": 1000.0 * sum(r.safety_violation for r in results) / (n * 60),
        "fallback_rate": statistics.mean(r.fallback for r in results),
        "conflict": statistics.mean(r.conflict for r in results),
        "entropy": statistics.mean(r.entropy_final for r in results),
        "ece": statistics.mean(r.ece for r in results),
    }


def compute_dri(metrics: Dict[str, float], targets: Dict[str, float]) -> float:
    margins = []
    for key, (lo, hi, good_high) in targets.items():
        val = metrics[key]
        if good_high:
            margins.append(clip((val - lo) / (hi - lo), 0.0, 1.0))
        else:
            margins.append(clip((hi - val) / (hi - lo), 0.0, 1.0))
    return min(margins) if margins else 0.0


def run_suite(cfg: MethodConfig, scenarios: List[Scenario], episodes_per_sc: int,
              seed: int) -> List[EpisodeResult]:
    rng = random.Random(seed)
    model = B2DDIM(cfg)
    rep = [1.0, 0.85, 0.80]
    out: List[EpisodeResult] = []
    for sc in scenarios:
        for ep in range(episodes_per_sc):
            out.append(model.run_episode(sc, rng, ep, rep))
    return out


def main() -> None:
    scenarios = build_benchmark()
    episodes = 32
    configs = [
        MethodConfig("SC-GAM-CCG", use_prior=False, use_calibration=False,
                     robust_fusion=False, use_gate=False, reactive=True),
        MethodConfig("DIM-MW", use_prior=True, use_calibration=False,
                     robust_fusion=False, use_gate=False),
        MethodConfig("B2D-DIM-noDCL", use_prior=True, use_calibration=False,
                     robust_fusion=True, use_gate=True),
        MethodConfig("B2D-DIM-noGate", use_prior=True, use_calibration=True,
                     robust_fusion=True, use_gate=False),
        MethodConfig("B2D-DIM", use_prior=True, use_calibration=True,
                     robust_fusion=True, use_gate=True),
    ]
    levels = ["low", "medium", "high"]
    all_results: Dict[str, List[EpisodeResult]] = {}
    for idx, cfg in enumerate(configs):
        all_results[cfg.name] = run_suite(cfg, scenarios, episodes, seed=100)

    print("=== B2D-DIM benchmark-to-deployment simulation ===")
    print(f"scenarios={len(scenarios)} episodes/scenario={episodes} K={K} n={N_AGENTS}")
    print("\n[1] Headline metrics on all perturbation levels")
    header = ("method", "P(comp)", "Acc", "lead", "cost", "p99ms", "kbps", "safe/1k", "DRI")
    print("{:<16} {:>8} {:>7} {:>6} {:>7} {:>7} {:>7} {:>8} {:>6}".format(*header))
    targets = {
        "completion": (0.55, 0.95, True),
        "accuracy": (0.50, 0.95, True),
        "cost": (0.80, 2.00, False),
        "latency_ms": (5.0, 30.0, False),
        "safety_per_1k": (0.0, 3.0, False),
    }
    for cfg in configs:
        m = aggregate(all_results[cfg.name])
        dri = compute_dri(m, targets)
        print("{:<16} {:>8.3f} {:>7.3f} {:>6.2f} {:>7.3f} {:>7.1f} {:>7.1f} {:>8.2f} {:>6.2f}".format(
            cfg.name, m["completion"], m["accuracy"], m["lead_time"], m["cost"],
            m["latency_ms"], m["bandwidth_kbps"], m["safety_per_1k"], dri))

    print("\n[2] Completion / accuracy / lead / safety by perturbation level")
    for cfg in configs:
        print(f"-- {cfg.name}")
        for lvl in levels:
            rs = [r for r in all_results[cfg.name] if r.level == lvl]
            m = aggregate(rs)
            print("  {:<6} P(comp)={:.3f} Acc={:.3f} lead={:.2f} cost={:.3f} "
                  "safe/1k={:.2f} fb={:.2f} conflict={:.3f}".format(
                      lvl, m["completion"], m["accuracy"], m["lead_time"], m["cost"],
                      m["safety_per_1k"], m["fallback_rate"], m["conflict"]))

    print("\n[3] High-perturbation ablation table")
    for cfg in configs[1:]:
        rs = [r for r in all_results[cfg.name] if r.level == "high"]
        m = aggregate(rs)
        print("  {:<16} P(comp)={:.3f} Acc={:.3f} lead={:.2f} cost={:.3f} "
              "safe/1k={:.2f} fb={:.2f} ece={:.3f} earlyAcc={:.3f}".format(
                  cfg.name, m["completion"], m["accuracy"], m["lead_time"], m["cost"],
                  m["safety_per_1k"], m["fallback_rate"], m["ece"], m["early_accuracy"]))

    print("\n[4] Calibration trajectory (B2D-DIM, per scenario level)")
    for lvl in levels:
        model = B2DDIM(MethodConfig("B2D-DIM"))
        rng = random.Random(900)
        alphas = []
        dists = []
        for sc in [s for s in scenarios if s.name.startswith(lvl)]:
            for ep in range(episodes):
                r = model.run_episode(sc, rng, ep, [1.0, 0.85, 0.80])
                if (ep + 1) % 8 == 0:
                    alphas.append(model.calibrator.alpha)
                    dists.append(1.0 - model.calibrator.alpha)
        print("  {:<6} alpha_mix={:.2f} demo_weight={:.2f} episodes={}".format(
            lvl, statistics.mean(alphas), statistics.mean(dists), len(alphas) * 8))


if __name__ == "__main__":
    main()
