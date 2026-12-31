#!/usr/bin/env python3
"""DFV-DB (Data-Business Coupled Flow, Round 1).

Builds on DFV-R (perception-flow-anchoring + industry-academia-research-use
four-loop) and adds two inspiration words:
  (1) Data acquisition (数据采集): value-of-information (VoI) driven active
      data collection over a skill taxonomy -- marginal success gain x reuse
      horizon / acquisition cost -- plus a coverage floor for long-tail skills.
  (2) Business model (商业模式): outcome-based RaaS pricing, unit economics,
      data-asset accounting and a revenue-funded data flywheel that couples
      acquisition budget to realized contribution margin.

Pure stdlib, deterministic. Run:
  python3 dfv_db_r1.py --mode all --episodes 2000 --seed 20261230
"""
from __future__ import annotations
import argparse
import math
import random
from typing import Dict, List, Tuple

SEED = 20261230
K = 12  # skill taxonomy regions

# Task taxonomy: demand weight (Zipf-like), revenue / task, difficulty,
# initial competence. Regions 9-11 are long-tail skills.
def taxonomy() -> List[Dict[str, float]]:
    skills = []
    q0s = [0.86, 0.82, 0.78, 0.74, 0.70, 0.64, 0.58, 0.52,
           0.44, 0.34, 0.28, 0.22]
    revs = [6.0, 6.2, 6.5, 6.8, 7.0, 7.4, 7.8, 8.2, 8.8, 9.6, 10.5, 11.5]
    diffs = [40, 55, 70, 90, 110, 140, 170, 210, 260, 320, 400, 500]
    raw_w = [1.0 / (i + 1.3) ** 1.05 for i in range(K)]
    tot = sum(raw_w)
    for i in range(K):
        skills.append(dict(
            name=f"S{i:02d}",
            w=raw_w[i] / tot,
            rev=revs[i],
            diff=float(diffs[i]),
            q0=q0s[i],
        ))
    return skills


SKILLS = taxonomy()

# per-sample acquisition cost (labeling + human intervention + bandwidth)
C_SAMPLE = 1.0
Q_MAX = 0.97
# amortized future tasks over which a newly acquired sample creates value
REUSE_HORIZON = 600.0
# coverage / tail-exploration bonus weight
LAMBDA_COV = 10.0

# unit-economics constants (normalized currency units)
C_COMPUTE = 0.50
C_INTERV = 3.00   # human takeover cost per failed task
C_INFRA = 0.20
EPISODES_DEFAULT = 2000
CAPEX = 5000.0    # one-time fleet deployment capex
TASKS_PER_DAY = 200.0


def success_prob(skill: Dict[str, float], n: float) -> float:
    """Competence model: concave saturating improvement with data count n."""
    return min(Q_MAX, skill["q0"] + (1 - skill["q0"]) * (1 - math.exp(-n / skill["diff"])))


def marginal_gain(skill: Dict[str, float], n: float) -> float:
    p = success_prob(skill, n)
    if p >= Q_MAX:
        return 0.0
    return (1 - skill["q0"]) * math.exp(-n / skill["diff"]) / skill["diff"]


def weighted_success(counts: List[float], skills=SKILLS) -> float:
    return sum(s["w"] * success_prob(s, n) for s, n in zip(skills, counts))


def tail_success(counts: List[float], skills=SKILLS, k: int = 3) -> float:
    ps = sorted(success_prob(s, n) for s, n in zip(skills, counts))
    return sum(ps[:k]) / k


def coverage_entropy(counts: List[float]) -> float:
    tot = sum(counts)
    if tot <= 0:
        return 0.0
    ent = 0.0
    for c in counts:
        if c > 0:
            pr = c / tot
            ent -= pr * math.log(pr)
    return ent / math.log(len(counts))


def acquire(strategy: str, budget: int, seed: int,
            skills=SKILLS) -> List[float]:
    """Allocate `budget` samples across skill regions by strategy."""
    rng = random.Random(seed)
    n = [0.0] * len(skills)
    for _ in range(budget):
        if strategy == "random":
            k = rng.randrange(len(skills))
        elif strategy == "uncertainty":
            # pure information-gain / ensemble-disagreement proxy
            k = max(range(len(skills)), key=lambda i: 1.0 - success_prob(skills[i], n[i]))
        elif strategy == "business_only":
            # chase highest revenue x demand, ignore novelty / long tail
            k = max(range(len(skills)), key=lambda i: skills[i]["w"] * skills[i]["rev"])
        elif strategy == "coverage":
            k = min(range(len(skills)), key=lambda i: n[i])
        elif strategy == "dual":
            best, best_s = 0, -1e18
            for i, s in enumerate(skills):
                dg = marginal_gain(s, n[i])
                info_val = s["w"] * dg * REUSE_HORIZON * s["rev"]
                cov_bonus = LAMBDA_COV * (1.0 - success_prob(s, n[i])) / math.sqrt(n[i] + 1.0)
                score = info_val + cov_bonus - C_SAMPLE
                if score > best_s:
                    best, best_s = i, score
            k = best
        else:
            raise ValueError(strategy)
        n[k] += 1.0
    return n


def eval_strategies(budget: int, seed: int) -> List[Tuple[str, List[float], float, float, float]]:
    rows = []
    for strat in ("random", "uncertainty", "business_only", "coverage", "dual"):
        counts = acquire(strat, budget, seed)
        rows.append((strat, counts, weighted_success(counts),
                     tail_success(counts), coverage_entropy(counts)))
    return rows


def samples_to_target(target: float, strategy: str, seed: int,
                      cap: int = 2000) -> int:
    """First sample count at which weighted success >= target."""
    for b in range(1, cap + 1):
        counts = acquire(strategy, b, seed)
        if weighted_success(counts) >= target:
            return b
    return cap


def unit_economics(s: float) -> Dict[str, Dict[str, float]]:
    """Per-episode margins for four pricing models at success rate s."""
    exp_cost = C_COMPUTE + C_INFRA + C_INTERV * (1.0 - s)
    models = {
        "subscription": dict(rev=5.0, margin=5.0 - exp_cost),
        "per_task": dict(rev=6.0, margin=6.0 - exp_cost),
        "outcome_raas": dict(rev=10.0 * s, margin=10.0 * s - exp_cost),
        "hybrid_data": dict(rev=4.0 + 6.0 * s,
                            margin=4.0 + 6.0 * s - exp_cost - 0.5),
    }
    for m in models.values():
        m["payback_days"] = CAPEX / max(1e-6, m["margin"] * TASKS_PER_DAY)
        m["customer_cost_per_task"] = m["rev"] / max(1e-6, s)
    return models


def flywheel(rounds: int, per_round_budget: int, seed: int) -> List[Dict[str, float]]:
    """Revenue-funded dual flywheel: each round allocates budget, updates
    success, reports margin under outcome-based RaaS."""
    counts = [0.0] * len(SKILLS)
    rows = []
    s0 = weighted_success(counts)
    rows.append(dict(round=0, samples=0, succ=s0,
                     tail=tail_success(counts),
                     margin=unit_economics(s0)["outcome_raas"]["margin"]))
    total = 0
    for r in range(1, rounds + 1):
        # dual allocation of new samples, warm-started from current counts
        n = list(counts)
        rng = random.Random(seed + r)
        for _ in range(per_round_budget):
            best, best_s = 0, -1e18
            for i, sk in enumerate(SKILLS):
                dg = marginal_gain(sk, n[i])
                score = (sk["w"] * dg * REUSE_HORIZON * sk["rev"]
                         + LAMBDA_COV * (1.0 - success_prob(sk, n[i])) / math.sqrt(n[i] + 1.0)
                         - C_SAMPLE)
                if score > best_s:
                    best, best_s = i, score
            n[best] += 1.0
        counts = n
        total += per_round_budget
        s = weighted_success(counts)
        rows.append(dict(round=r, samples=total, succ=s,
                         tail=tail_success(counts),
                         margin=unit_economics(s)["outcome_raas"]["margin"]))
    return rows


def budget_sweep(seed: int, episodes: int) -> List[Tuple[int, float, float, float]]:
    """Net value of dual acquisition vs budget curve (find interior optimum)."""
    base_s = weighted_success([0.0] * len(SKILLS))
    base_m = unit_economics(base_s)["outcome_raas"]["margin"]
    rows = []
    for b in (0, 60, 120, 240, 480, 960, 1920, 3840, 7680):
        if b == 0:
            s = base_s
        else:
            s = weighted_success(acquire("dual", b, seed))
        margin = unit_economics(s)["outcome_raas"]["margin"]
        net = (margin - base_m) * episodes - b * C_SAMPLE
        rows.append((b, s, margin, net))
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="all")
    ap.add_argument("--episodes", type=int, default=EPISODES_DEFAULT)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--budget", type=int, default=600)
    args = ap.parse_args()
    seed, budget = args.seed, args.budget

    print(f"# DFV-DB synthetic eval | episodes={args.episodes} seed={seed} budget={budget}")
    print("# tax: weighted success / tail success / coverage entropy per acquisition strategy")
    print("strategy | weighted_succ | tail_succ | coverage_entropy | samples_to_0.80")
    for strat, counts, ws, ts, ce in eval_strategies(budget, seed):
        st = samples_to_target(0.80, strat, seed) if strat != "business_only" else 2000
        print(f"{strat} | {ws:.3f} | {ts:.3f} | {ce:.3f} | {st}")

    # business model comparison at several success levels
    print("\n# unit economics: success | subscription_net | per_task_net | outcome_raas_net | hybrid_net | payback_days(outcome)")
    for s in (0.42, 0.63, 0.76, 0.86):
        m = unit_economics(s)
        print(f"{s:.2f} | {m['subscription']['margin']:.2f} | {m['per_task']['margin']:.2f} | "
              f"{m['outcome_raas']['margin']:.2f} | {m['hybrid_data']['margin']:.2f} | "
              f"{m['outcome_raas']['payback_days']:.1f}")

    # flywheel progression
    print("\n# data flywheel (dual acquisition, 60 samples/round), outcome-based RaaS:")
    print("round | samples | succ | tail_succ | margin_per_task")
    for row in flywheel(6, 60, seed):
        print(f"{row['round']} | {row['samples']} | {row['succ']:.3f} | "
              f"{row['tail']:.3f} | {row['margin']:.2f}")

    # budget / net-value sweep
    print("\n# budget sweep: budget | succ | outcome_margin | net_value_vs_no_data")
    for b, s, mg, net in budget_sweep(seed, args.episodes):
        print(f"{b} | {s:.3f} | {mg:.2f} | {net:.1f}")

    # coverage-weight (fairness) sweep: tradeoff between weighted and tail success
    print("\n# lambda_cov sweep: lambda_cov | weighted_succ | tail_succ | coverage_entropy")
    global LAMBDA_COV
    saved_cov = LAMBDA_COV
    for lc in (0.0, 4.0, 10.0, 25.0, 60.0):
        LAMBDA_COV = lc
        counts = acquire("dual", budget, seed)
        print(f"{lc:.0f} | {weighted_success(counts):.3f} | {tail_success(counts):.3f} | "
              f"{coverage_entropy(counts):.3f}")
    LAMBDA_COV = saved_cov

    # acquisition cost sensitivity: threshold where marginal sample pays back
    print("\n# marginal breakeven: sample cost | succ@budget | margin | net")
    for c in (0.2, 0.5, 1.0, 2.0, 4.0, 8.0, 16.0):
        global C_SAMPLE
        old = C_SAMPLE
        C_SAMPLE = c
        counts = acquire("dual", budget, seed)
        s = weighted_success(counts)
        mg = unit_economics(s)["outcome_raas"]["margin"]
        base_m = unit_economics(weighted_success([0.0] * len(SKILLS)))["outcome_raas"]["margin"]
        net = (mg - base_m) * args.episodes - budget * c
        print(f"{c:.1f} | {s:.3f} | {mg:.2f} | {net:.1f}")
        C_SAMPLE = old


if __name__ == "__main__":
    main()
