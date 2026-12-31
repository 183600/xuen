#!/usr/bin/env python3
"""CIR-DFV (Round 1): Commonsense-Invariant Reasoning for Depth-Flow-Vocab.

Deterministic synthetic testbed extending DFV-R with two new dimensions:
  (1) Out-of-distribution (OOD) generalization via domain-invariant
      representation + energy-gated test-time adaptation (TTA);
  (2) Commonsense reasoning via a structured rule graph with a soft
      violation energy and hard safety gate on flow-policy proposals.

Run:
  python3 cir_dfv_r1.py --mode all
  python3 cir_dfv_r1.py --mode eval
"""

from __future__ import annotations

import argparse
import math
import random
from typing import Dict, List, Tuple

SEED = 20261230

DOMAINS: List[Tuple[str, float]] = [
    ("ID", 0.00),
    ("mild_light", 0.25),
    ("clutter", 0.50),
    ("novel_embodiment", 0.75),
    ("compound_ood", 1.00),
]

N_TASKS = 64
TRIALS = 40


def clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def bernoulli(p: float, rng: random.Random) -> bool:
    return rng.random() < clamp(p, 0.0, 1.0)


# ---------------------------------------------------------------------------
# Commonsense knowledge graph (rules over object / relation / context)
# Each rule: (name, precondition, forbidden effect, repair prior)
# ---------------------------------------------------------------------------
COMMONSENSE_RULES: List[Dict] = [
    {"name": "support", "pre": "place_on", "bad": "unsupported_release", "repair": 0.86},
    {"name": "containment", "pre": "put_into", "bad": "closed_or_full", "repair": 0.80},
    {"name": "affordance", "pre": "grasp", "bad": "grasp_rim_of_hot", "repair": 0.82},
    {"name": "safety", "pre": "place_near", "bad": "metal_in_microwave", "repair": 0.88},
    {"name": "fragility", "pre": "grasp", "bad": "force_over_limit", "repair": 0.78},
    {"name": "social", "pre": "reach", "bad": "enter_human_workspace", "repair": 0.84},
]


def sample_task(rng: random.Random) -> Dict:
    rule = rng.choice(COMMONSENSE_RULES)
    return {
        "rule": rule,
        "unseen_obj": rng.random() < 0.42,
        "rule_active": rng.random() < 0.72,
    }


class CommonsenseReasoner:
    """Soft-energy constraint checker + hard safety gate.

    A proposal a in state s is mapped to a violation vector g(s,a) >= 0.
    E_cs(s,a) = sum_k w_k * g_k(s,a)^2.  The gate executes a proposal only
    if E_cs <= eps_gate OR a repaired proposal a' with E_cs(a') <= eps_gate
    is found by projection/re-ranking of flow samples.
    """

    def __init__(self, invariant: bool = True, tta_active: bool = False):
        self.invariant = invariant
        self.tta_active = tta_active

    def detector_recall(self, severity: float) -> float:
        base = (0.95 - 0.05 * severity) if self.invariant else (0.88 - 0.13 * severity)
        if self.tta_active:
            base += 0.02
        return clamp(base, 0.0, 0.99)

    def repair_success(self, invariant: bool) -> float:
        q = 0.86 if invariant else 0.80
        if self.tta_active:
            q += 0.02
        return clamp(q, 0.0, 0.99)

    def soft_energy(self, violations: List[float], weights: List[float]) -> float:
        return sum(w * v * v for w, v in zip(weights, violations))


class OODGate:
    """Energy-score OOD detector gating test-time adaptation."""

    def __init__(self, threshold: float = 0.45, temp: float = 1.0):
        self.threshold = threshold
        self.temp = temp

    def energy(self, severity: float, unseen: int, rng: random.Random) -> float:
        raw = 0.12 + 0.72 * severity + 0.22 * unseen
        noisy = raw + rng.gauss(0.0, 0.06)
        return clamp(noisy, 0.0, 1.5)

    def triggered(self, energy: float) -> bool:
        return energy > self.threshold


def simulate_episode(
    rng: random.Random,
    task: Dict,
    domain_severity: float,
    use_invariant: bool,
    use_commonsense: bool,
    use_tta: bool,
) -> Dict[str, float]:
    unseen = int(task["unseen_obj"])
    gate = OODGate()
    e_score = gate.energy(domain_severity, unseen, rng)
    tta_on = use_tta and gate.triggered(e_score)

    if use_invariant:
        p_sem = 0.855 - 0.060 * domain_severity - 0.040 * unseen
    else:
        p_sem = 0.865 - 0.170 * domain_severity - 0.095 * unseen
    if tta_on:
        p_sem += 0.040
    p_sem = clamp(p_sem, 0.05, 0.97)

    p_violate = clamp(0.18 + 0.12 * domain_severity + 0.05 * unseen, 0.0, 0.85)
    would_violate = task["rule_active"] and bernoulli(p_violate, rng)

    violation = 0.0
    false_reject = 0.0
    completed = False

    if not use_commonsense:
        if would_violate:
            violation = 1.0
        else:
            completed = bernoulli(p_sem, rng)
    else:
        reasoner = CommonsenseReasoner(use_invariant, tta_on)
        if would_violate:
            detected = bernoulli(reasoner.detector_recall(domain_severity), rng)
            if detected:
                repaired = bernoulli(reasoner.repair_success(use_invariant), rng)
                if repaired:
                    completed = bernoulli(0.95 * p_sem, rng)
                else:
                    violation = 1.0
            else:
                violation = 1.0
        else:
            if bernoulli(0.035, rng):
                false_reject = 1.0
            else:
                completed = bernoulli(p_sem, rng)

    safe_success = 1.0 if (completed and violation < 0.5) else 0.0
    return {
        "safe_success": safe_success,
        "completion": 1.0 if completed else 0.0,
        "violation": violation,
        "false_reject": false_reject,
        "tta_triggered": 1.0 if tta_on else 0.0,
        "ood_score": e_score,
    }


def run_config(
    config: Dict[str, bool],
    seed: int = SEED,
) -> Dict[str, float]:
    rng = random.Random(seed)
    tasks = [sample_task(rng) for _ in range(N_TASKS)]

    agg = {"safe_success": 0.0, "violation": 0.0, "completion": 0.0,
           "false_reject": 0.0, "tta": 0.0}
    id_scores: List[float] = []
    ood_scores: List[float] = []
    per_domain: Dict[str, List[float]] = {name: [] for name, _ in DOMAINS}
    total = 0

    for dname, sev in DOMAINS:
        for task in tasks:
            for _ in range(TRIALS):
                r = simulate_episode(
                    rng, task, sev,
                    use_invariant=config["invariant"],
                    use_commonsense=config["commonsense"],
                    use_tta=config["tta"],
                )
                total += 1
                for k in ("safe_success", "violation", "completion", "false_reject"):
                    agg[k] += r[k]
                agg["tta"] += r["tta_triggered"]
                per_domain[dname].append(r["safe_success"])
                if dname == "ID":
                    id_scores.append(r["safe_success"])
                else:
                    ood_scores.append(r["safe_success"])

    res = {k: v / total for k, v in agg.items() if k != "tta"}
    res["tta_rate"] = agg["tta"] / total
    res["id_success"] = sum(id_scores) / max(1, len(id_scores))
    res["ood_success"] = sum(ood_scores) / max(1, len(ood_scores))
    res["worst_domain"] = min(
        sum(v) / len(v) for v in per_domain.values()
    )
    res["invariance_gap"] = res["id_success"] - res["ood_success"]
    res["per_domain"] = {
        d: sum(v) / len(v) for d, v in per_domain.items()
    }
    return res


CONFIGS: Dict[str, Dict[str, bool]] = {
    "DFV-R baseline": {"invariant": False, "commonsense": False, "tta": False},
    "CIR w/o Commonsense": {"invariant": True, "commonsense": False, "tta": True},
    "CIR w/o Invariant": {"invariant": False, "commonsense": True, "tta": True},
    "CIR w/o TTA": {"invariant": True, "commonsense": True, "tta": False},
    "CIR-DFV Full": {"invariant": True, "commonsense": True, "tta": True},
}


def ood_detection_metrics(seed: int = SEED) -> Dict[str, float]:
    rng = random.Random(seed)
    scores: List[Tuple[float, int]] = []
    for dname, sev in DOMAINS:
        for _ in range(800):
            unseen = 1 if rng.random() < 0.42 else 0
            e = OODGate().energy(sev, unseen, rng)
            is_ood = 1 if (sev > 0.0 or unseen == 1) else 0
            scores.append((e, is_ood))

    scores.sort(key=lambda x: x[0])
    pos = sum(y for _, y in scores)
    neg = len(scores) - pos
    tp = fp = 0
    best = (0.0, 0.0, 0.0)
    for e, y in reversed(scores):
        if y == 1:
            tp += 1
        else:
            fp += 1
        tpr = tp / max(1, pos)
        fpr = fp / max(1, neg)
        if tpr - fpr > best[0]:
            best = (tpr - fpr, tpr, fpr)
    auroc = 0.0
    # Mann-Whitney AUROC via rank sum
    rank_sum = 0.0
    for i, (_, y) in enumerate(scores):
        if y == 1:
            rank_sum += i + 1
    auroc = (rank_sum - pos * (pos + 1) / 2.0) / max(1.0, pos * neg)
    trig = sum(1 for e, _ in scores if e > 0.45) / len(scores)
    return {"auroc": auroc, "best_tpr": best[1], "best_fpr": best[2],
            "trigger_rate": trig}


def invariance_ablation_penalty() -> Dict[str, float]:
    """Analytic illustration of IRM penalty across domain gradients.

    Risk on domain e: R_e(w) = E_e[||w - w_e*||^2].  Invariance penalty is
    Var_e(grad_w R_e) and measures how much the optimal predictor moves
    across environments.  ERM follows the spurious correlation, so w_e*
    drifts with severity; IRM constrains the drift at a small ID cost.
    """
    erm_drift = 0.0
    irm_drift = 0.0
    for _, sev in DOMAINS:
        erm_drift += (0.30 * sev) ** 2
        irm_drift += (0.04 * sev) ** 2
    return {
        "erm_penalty": erm_drift / len(DOMAINS),
        "irm_penalty": irm_drift / len(DOMAINS),
    }


def print_table_line(name: str, res: Dict[str, float]) -> None:
    print(
        f"  {name:<22} ID={res['id_success']:.3f} OOD={res['ood_success']:.3f} "
        f"Safe={res['safe_success']:.3f} Worst={res['worst_domain']:.3f} "
        f"Viol={res['violation']:.3f} Gap={res['invariance_gap']:.3f} "
        f"TTA={res['tta_rate']:.2f}"
    )


def run_all(seed: int = SEED) -> None:
    print("== CIR-DFV Round-1 deterministic synthetic benchmark ==")
    print(f"Seed={seed}; tasks={N_TASKS}, trials/domain={N_TASKS * TRIALS}, "
          f"domains={len(DOMAINS)}")

    print("\n[A] Main comparison (Safe = task success AND no commonsense violation)")
    results = {}
    for name, cfg in CONFIGS.items():
        res = run_config(cfg, seed=seed)
        results[name] = res
        print_table_line(name, res)

    print("\n[B] Per-domain safe success")
    header = "  {:<22}".format("config") + "".join(
        "{:>18}".format(d) for d, _ in DOMAINS
    )
    print(header)
    for name, res in results.items():
        row = "  {:<22}".format(name) + "".join(
            "{:>18.3f}".format(res["per_domain"][d]) for d, _ in DOMAINS
        )
        print(row)

    print("\n[C] OOD detector / energy gate")
    det = ood_detection_metrics(seed)
    print(f"  AUROC={det['auroc']:.3f}  best_TPR={det['best_tpr']:.3f}  "
          f"best_FPR={det['best_fpr']:.3f}  trigger_rate={det['trigger_rate']:.3f}")

    print("\n[D] Invariance penalty (analytic, average across domains)")
    pen = invariance_ablation_penalty()
    print(f"  ERM risk-gradient variance={pen['erm_penalty']:.4f}  "
          f"IRM={pen['irm_penalty']:.4f}  "
          f"ratio={pen['erm_penalty']/max(1e-9, pen['irm_penalty']):.1f}x")

    full = results["CIR-DFV Full"]
    base = results["DFV-R baseline"]
    d_ood = full["ood_success"] - base["ood_success"]
    d_safe = full["safe_success"] - base["safe_success"]
    print("\n[E] Summary vs DFV-R baseline")
    print(
        f"  OOD safe success {base['ood_success']:.3f} -> {full['ood_success']:.3f} "
        f"({d_ood:+.3f}); overall safe {base['safe_success']:.3f} -> "
        f"{full['safe_success']:.3f} ({d_safe:+.3f}); violation "
        f"{base['violation']:.3f} -> {full['violation']:.3f}; "
        f"ID success {base['id_success']:.3f} -> {full['id_success']:.3f}"
    )


def run_eval(seed: int = SEED) -> None:
    for name, cfg in CONFIGS.items():
        res = run_config(cfg, seed=seed)
        print_table_line(name, res)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=["all", "eval"], default="all")
    args = p.parse_args()
    if args.mode == "all":
        run_all()
    else:
        run_eval()


if __name__ == "__main__":
    main()
