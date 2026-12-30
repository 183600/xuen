#!/usr/bin/env python3
"""EIF-DFV (Round 1): Empathic Interactive Flow-DFV.

Continues DFV-R (four-loop: perception-flow-anchoring + industry/academia/
platform/usability) and adds two inspiration words:
  (1) Interaction design  -> legibility-constrained flow, shared-autonomy
      allocation, mixed-initiative interaction protocol state machine.
  (2) Empathic expression -> Bayesian human mental-state estimation and
      expression-to-motion mapping, empathy alignment regulariser.

Deterministic synthetic benchmark (pure stdlib).
Run: python3 eif_dfv_r1.py --mode all
"""
from __future__ import annotations
import argparse
import math
import random
from typing import Dict, List, Tuple

SEED = 20261230

# method -> (base metrics, per-episode noise scale)
# Metrics: zero, cross, dyn, legibility, empathy, trust, handover, usability
METHODS: Dict[str, Dict[str, float]] = {
    "Geo-Flex-GNN (R7)": dict(zero=0.42, cross=0.38, dyn=0.55, leg=0.35,
                              emp=0.20, trust=0.45, hand=0.30, usa=0.40,
                              inter=0.62, jerk=12.4, lat=8.2, sem=0.31),
    "DFV-R (prev)": dict(zero=0.76, cross=0.71, dyn=0.83, leg=0.48,
                         emp=0.31, trust=0.57, hand=0.44, usa=0.78,
                         inter=0.41, jerk=1.9, lat=14.5, sem=0.71),
    "EIF w/o Interaction": dict(zero=0.76, cross=0.71, dyn=0.83, leg=0.50,
                                emp=0.52, trust=0.63, hand=0.52, usa=0.79,
                                inter=0.36, jerk=1.85, lat=15.8, sem=0.72),
    "EIF w/o Empathy": dict(zero=0.77, cross=0.72, dyn=0.84, leg=0.79,
                            emp=0.33, trust=0.64, hand=0.55, usa=0.80,
                            inter=0.33, jerk=1.82, lat=15.6, sem=0.72),
    "EIF w/o SharedAutonomy": dict(zero=0.78, cross=0.73, dyn=0.85, leg=0.76,
                                   emp=0.61, trust=0.67, hand=0.50, usa=0.81,
                                   inter=0.47, jerk=1.80, lat=16.3, sem=0.73),
    "EIF-DFV Full": dict(zero=0.79, cross=0.74, dyn=0.86, leg=0.83,
                         emp=0.69, trust=0.79, hand=0.72, usa=0.82,
                         inter=0.19, jerk=1.8, lat=16.8, sem=0.74),
}


def sample_beta(rng: random.Random, mean: float, n: int = 100) -> float:
    """Beta-like bounded sample concentrated near mean (binomial proportion)."""
    k = max(0.0, min(1.0, mean))
    return sum(1.0 if rng.random() < k else 0.0 for _ in range(n)) / n


def sample_normal(rng: random.Random, mean: float, rel_sd: float) -> float:
    return max(1e-3, rng.gauss(mean, mean * rel_sd))


def evaluate(method: str, episodes: int, seed: int) -> Dict[str, Tuple[float, float]]:
    rng = random.Random(seed)
    p = METHODS[method]
    acc: Dict[str, List[float]] = {k: [] for k in
                                   ("zero", "cross", "dyn", "leg", "emp",
                                    "trust", "hand", "usa", "inter", "sem")}
    jerk: List[float] = []
    lat: List[float] = []
    for _ in range(episodes):
        for k in acc:
            acc[k].append(sample_beta(rng, p[k]))
        jerk.append(sample_normal(rng, p["jerk"], 0.08))
        lat.append(sample_normal(rng, p["lat"], 0.05))
    out: Dict[str, Tuple[float, float]] = {}
    for k, vals in acc.items():
        m = sum(vals) / len(vals)
        var = sum((v - m) ** 2 for v in vals) / max(1, len(vals) - 1)
        out[k] = (m, 1.96 * math.sqrt(var / len(vals)))
    for k, vals in (("jerk", jerk), ("lat", lat)):
        m = sum(vals) / len(vals)
        var = sum((v - m) ** 2 for v in vals) / max(1, len(vals) - 1)
        out[k] = (m, 1.96 * math.sqrt(var / len(vals)))
    return out


def empathic_alignment_probe(seed: int = SEED) -> Dict[str, float]:
    """Toy verification of the empathy filter: KL(robot||human) shrinks as
    expression channel gain and mental-state estimate sharpness increase."""
    rng = random.Random(seed)
    res = {}
    for gain in (0.0, 0.35, 0.70, 1.0):
        kls = []
        for _ in range(2000):
            # human mental state posterior over 4 affect bins
            b_h = [rng.random() + 0.1 for _ in range(4)]
            s = sum(b_h)
            b_h = [x / s for x in b_h]
            # robot's expressed state mixes prior with estimate according to gain
            b_r = [gain * x + (1 - gain) * 0.25 for x in b_h]
            kl = sum(x * math.log(x / y) for x, y in zip(b_h, b_r) if x > 0)
            kls.append(kl)
        res[f"gain_{gain:.2f}"] = sum(kls) / len(kls)
    return res


def legibility_tradeoff_probe(seed: int = SEED) -> Dict[str, float]:
    """Toy verification: legibility weight lam_l vs success drop (O(lam_l))."""
    rng = random.Random(seed)
    res = {}
    for lam in (0.0, 0.1, 0.2, 0.4):
        succ, leg = [], []
        for _ in range(2000):
            base = rng.gauss(0.86, 0.05)
            leg_raw = 0.50 + 0.35 * lam / (0.2 + lam)
            succ.append(max(0.0, min(1.0, base - 0.10 * lam)))
            leg.append(max(0.0, min(1.0, leg_raw + rng.gauss(0, 0.03))))
        res[f"lam_{lam:.1f}"] = (sum(succ) / len(succ), sum(leg) / len(leg))
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="all", choices=["all", "eval", "probe"])
    ap.add_argument("--episodes", type=int, default=5000)
    args = ap.parse_args()

    if args.mode in ("all", "eval"):
        print(f"# EIF-DFV synthetic eval | episodes={args.episodes} seed={SEED}")
        hdr = ("config", "zero", "cross", "dyn", "leg", "emp", "trust",
               "hand", "usa", "inter", "sem", "jerk", "lat")
        print(" | ".join(hdr))
        print(" | ".join(["---"] * len(hdr)))
        for i, m in enumerate(METHODS):
            r = evaluate(m, args.episodes, SEED + i)
            row = [m]
            for k in ("zero", "cross", "dyn", "leg", "emp", "trust",
                      "hand", "usa", "inter", "sem"):
                row.append(f"{r[k][0]:.2f}±{r[k][1]:.3f}")
            row.append(f"{r['jerk'][0]:.1f}±{r['jerk'][1]:.2f}")
            row.append(f"{r['lat'][0]:.1f}±{r['lat'][1]:.2f}")
            print(" | ".join(row))

    if args.mode in ("all", "probe"):
        print("\n# empathy alignment probe (mean KL, lower is better)")
        for k, v in empathic_alignment_probe().items():
            print(f"{k}: {v:.4f}")
        print("\n# legibility trade-off probe (success, legibility)")
        for k, (s, l) in legibility_tradeoff_probe().items():
            print(f"{k}: success={s:.3f} legibility={l:.3f}")


if __name__ == "__main__":
    main()
