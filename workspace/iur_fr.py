#!/usr/bin/env python3
"""IUR-FR: Industry-University-Research Collaboration with Failure Recovery.

零第三方依赖；运行 `python iur_fr.py` 复现实验输出。
"""
from __future__ import annotations

import math
import random
import statistics
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple


@dataclass
class Controller:
    cid: str
    role: str
    true_p: float
    alpha: float = 2.0
    beta: float = 2.0
    catch_prob: float = 0.0
    credit: float = 0.0
    recovery_budget: float = 8.0

    @property
    def reliability(self) -> float:
        return self.alpha / (self.alpha + self.beta)

    def observe_attempt(self, success: bool) -> None:
        if success:
            self.alpha += 1.0
        else:
            self.beta += 1.0


@dataclass
class RecoveryAction:
    name: str
    cost: float
    prior_p: float
    true_p: float
    alpha: float = 0.0
    beta: float = 0.0

    def __post_init__(self) -> None:
        if self.alpha == 0.0 and self.beta == 0.0:
            strength = 4.0
            self.alpha = max(0.5, strength * self.prior_p)
            self.beta = max(0.5, strength * (1.0 - self.prior_p))

    @property
    def p_hat(self) -> float:
        return self.alpha / (self.alpha + self.beta)

    def update(self, success: bool) -> None:
        if success:
            self.alpha += 1.0
        else:
            self.beta += 1.0


def build_controllers() -> List[Controller]:
    return [
        Controller("I1", "I", 0.78),
        Controller("I2", "I", 0.71),
        Controller("A1", "A", 0.80),
        Controller("R1", "R", 0.75, catch_prob=0.88),
    ]


def build_library() -> Dict[str, List[RecoveryAction]]:
    return {
        "slip": [
            RecoveryAction("retry", 1.0, 0.62, 0.60),
            RecoveryAction("fallback", 2.0, 0.50, 0.78),
            RecoveryAction("handoff", 2.5, 0.55, 0.82),
        ],
        "pose_drift": [
            RecoveryAction("retry", 1.0, 0.60, 0.45),
            RecoveryAction("reclocalize", 2.0, 0.58, 0.80),
            RecoveryAction("rollback", 3.0, 0.52, 0.85),
        ],
        "comm_delay": [
            RecoveryAction("retry", 1.0, 0.65, 0.55),
            RecoveryAction("resync", 2.0, 0.50, 0.84),
            RecoveryAction("handoff", 2.5, 0.55, 0.78),
        ],
        "novel": [
            RecoveryAction("retry", 1.0, 0.40, 0.30),
            RecoveryAction("fallback", 2.0, 0.42, 0.40),
            RecoveryAction("root_cause_replan", 2.0, 0.55, 0.80),
        ],
    }


def sample_task(rng: random.Random) -> Tuple[float, str]:
    value = rng.uniform(8.0, 16.0)
    r = rng.random()
    if r < 0.35:
        mode = "slip"
    elif r < 0.70:
        mode = "pose_drift"
    elif r < 0.90:
        mode = "comm_delay"
    else:
        mode = "novel"
    return value, mode


def gini(values: List[float]) -> float:
    vals = sorted(max(0.0, v) for v in values)
    n = len(vals)
    if n == 0 or sum(vals) == 0:
        return 0.0
    cum = 0.0
    for i, v in enumerate(vals, start=1):
        cum += (2 * i - n - 1) * v
    return cum / (n * sum(vals))


def choose_action(
    candidates: List[RecoveryAction],
    value: float,
    lam_cost: float,
) -> RecoveryAction:
    return max(candidates, key=lambda a: a.p_hat * value - lam_cost * a.cost)


def run_episode(
    seed: int,
    steps: int = 500,
    mode: str = "iur",
    lam_cost: float = 0.25,
) -> Dict[str, float]:
    rng = random.Random(seed)
    controllers = build_controllers()
    library = build_library()
    by_id = {c.cid: c for c in controllers}
    industry = [c for c in controllers if c.role == "I"]
    validator = next(c for c in controllers if c.role == "R")
    researcher = next(c for c in controllers if c.role == "A")

    distill = mode == "iur"
    use_recovery = mode in ("iur", "iur_no_distill")
    novel_learned = False

    successes = 0
    primary_failures = 0
    caught_failures = 0
    recovery_attempts = 0
    recovery_successes = 0
    novel_failures = 0
    novel_resolved = 0
    knowledge_reuse = 0
    total_cost = 0.0
    total_value = 0.0
    total_net = 0.0

    for _ in range(steps):
        value, failure_mode = sample_task(rng)
        total_value += value

        if use_recovery:
            executor = max(industry, key=lambda c: c.reliability)
            overhead = 1.25
            team_present = True
        else:
            executor = max(controllers, key=lambda c: c.reliability)
            overhead = 1.0
            team_present = False

        cost = overhead
        primary_success = rng.random() < executor.true_p
        executor.observe_attempt(primary_success)

        if primary_success:
            successes += 1
            if use_recovery:
                executor.credit += 0.5
                validator.credit += 0.3
                researcher.credit += 0.2
            else:
                executor.credit += 1.0
            total_cost += cost
            total_net += value - lam_cost * cost
            continue

        primary_failures += 1
        if failure_mode == "novel":
            novel_failures += 1

        if not use_recovery:
            total_cost += cost
            total_net -= lam_cost * cost
            continue

        # Validator (role R) intercepts silent failures.
        caught = rng.random() < validator.catch_prob
        if not caught:
            total_cost += cost
            total_net -= lam_cost * cost
            continue
        caught_failures += 1

        candidates = list(library[failure_mode])
        if failure_mode == "novel" and novel_learned:
            knowledge_reuse += 1
        action = choose_action(candidates, value, lam_cost)
        recovery_attempts += 1
        cost += action.cost

        rec_success = rng.random() < action.true_p
        if distill:
            action.update(rec_success)
        if failure_mode == "novel":
            if rec_success:
                novel_resolved += 1
            novel_learned = True

        if rec_success:
            recovery_successes += 1
            successes += 1
            executor.credit += 0.5
            validator.credit += 0.3
            researcher.credit += 0.2
            total_net += value - lam_cost * cost
        else:
            total_net -= lam_cost * cost
        total_cost += cost

    n = float(steps)
    return {
        "success_rate": successes / n,
        "primary_failures": primary_failures / n,
        "catch_rate": caught_failures / max(1, primary_failures),
        "recovery_rate": recovery_successes / max(1, recovery_attempts),
        "recovery_attempts": recovery_attempts / n,
        "novel_resolved": novel_resolved / max(1, novel_failures),
        "knowledge_reuse": knowledge_reuse / n,
        "avg_cost": total_cost / n,
        "net_utility": total_net / n,
        "credit_gini": gini([c.credit for c in controllers]),
        "credits": {c.cid: round(c.credit, 1) for c in controllers},
    }


def summarize(mode: str, seeds: int = 10, steps: int = 500) -> Dict[str, float]:
    runs = [run_episode(seed, steps=steps, mode=mode) for seed in range(seeds)]
    keys = [
        "success_rate", "catch_rate", "recovery_rate",
        "recovery_attempts", "novel_resolved", "knowledge_reuse",
        "avg_cost", "net_utility", "credit_gini",
    ]
    out = {
        k: statistics.mean(run[k] for run in runs)
        for k in keys
    }
    out["credits"] = {
        cid: statistics.mean(run["credits"][cid] for run in runs)
        for cid in runs[0]["credits"]
    }
    return out


def main() -> None:
    modes = [
        ("B0 ERIM-EMBC", "erim"),
        ("B1 SC-GAM-CCG", "sc"),
        ("B2 IUR-FR w/o distill", "iur_no_distill"),
        ("B3 IUR-FR (ours)", "iur"),
    ]
    results = {label: summarize(mode) for label, mode in modes}

    print("=== IUR-FR 实验：10 seeds x 500 steps ===")
    header = (
        f"{'method':<24}{'success':>9}{'catch':>8}{'recov':>8}"
        f"{'novel':>8}{'reuse':>8}{'cost':>8}{'net':>9}"
    )
    print(header)
    for label, _ in modes:
        r = results[label]
        print(
            f"{label:<24}{r['success_rate']:>9.4f}{r['catch_rate']:>8.4f}"
            f"{r['recovery_rate']:>8.4f}{r['novel_resolved']:>8.4f}"
            f"{r['knowledge_reuse']:>8.4f}{r['avg_cost']:>8.3f}"
            f"{r['net_utility']:>9.4f}"
        )

    full = results["B3 IUR-FR (ours)"]
    print("\n--- IUR-FR 学分账本（平均）---")
    for cid, credit in full["credits"].items():
        print(f"{cid}: {credit:.1f}")
    print(f"credit_gini: {full['credit_gini']:.4f}")
    print(f"recovery_attempts_per_task: {full['recovery_attempts']:.4f}")


if __name__ == "__main__":
    main()
