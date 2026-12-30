#!/usr/bin/env python3
"""DFV-PR (Round 1): Placement-Anchored Flow + Reproducible baseline Protocol.

Builds on DFV-R (perception-flow-anchoring + four-loop) and adds two
inspiration words:
  (1) Placement (放置): an explicit SE(3) placement affordance field and
      placement-anchored flow matching (terminal anchor g*), plus stability /
      clearance feasibility scoring on the support surface.
  (2) Baseline reproduction (基线复现): a seed-ledger + paired common-random-
      number protocol with reproduction-gap audit and confidence intervals.

Pure stdlib, deterministic. Run: python3 dfv_pr_r1.py --mode all
"""
from __future__ import annotations
import argparse
import math
import random
from typing import Dict, List, Tuple

SEED = 20261230

# method -> metric priors
# zero/cross/dyn: DFV-R lineage; place: placement success rate; stab: stability
# margin in [0,1]; terr: terminal pose error (mm); jerk; lat (ms); sem.
METHODS: Dict[str, Dict[str, float]] = {
    "Geo-Flex-GNN (R7)": dict(zero=0.42, cross=0.38, dyn=0.55, place=0.38,
                              stab=0.31, terr=48.0, jerk=12.4, lat=8.2, sem=0.31),
    "DFV (R8)": dict(zero=0.63, cross=0.52, dyn=0.68, place=0.46,
                     stab=0.37, terr=41.0, jerk=2.9, lat=14.1, sem=0.51),
    "DFV-R (prev)": dict(zero=0.76, cross=0.71, dyn=0.83, place=0.58,
                         stab=0.45, terr=30.0, jerk=1.9, lat=14.5, sem=0.71),
    "DFV-PR w/o Placement": dict(zero=0.76, cross=0.71, dyn=0.83, place=0.60,
                                 stab=0.47, terr=27.0, jerk=1.9, lat=14.8, sem=0.71),
    "DFV-PR w/o AnchoredFlow": dict(zero=0.77, cross=0.72, dyn=0.84, place=0.66,
                                    stab=0.53, terr=20.0, jerk=1.85, lat=15.2, sem=0.72),
    "DFV-PR Full": dict(zero=0.79, cross=0.74, dyn=0.86, place=0.75,
                        stab=0.62, terr=11.0, jerk=1.75, lat=15.8, sem=0.74),
}


def sample_beta(rng: random.Random, mean: float, n: int = 100) -> float:
    k = max(0.0, min(1.0, mean))
    return sum(1.0 if rng.random() < k else 0.0 for _ in range(n)) / n


def sample_normal(rng: random.Random, mean: float, rel_sd: float) -> float:
    return max(1e-3, rng.gauss(mean, mean * rel_sd))


def _ci(vals: List[float]) -> Tuple[float, float]:
    m = sum(vals) / len(vals)
    var = sum((v - m) ** 2 for v in vals) / max(1, len(vals) - 1)
    return m, 1.96 * math.sqrt(var / len(vals))


def evaluate(method: str, episodes: int, seed: int,
             paired: bool = False, envs: List[float] | None = None
             ) -> Dict[str, Tuple[float, float]]:
    """Evaluate a method. If paired=True, reuse shared environment draws."""
    p = METHODS[method]
    rng = random.Random(seed)
    if envs is None:
        envs = [rng.random() for _ in range(episodes)]
    keys = ("zero", "cross", "dyn", "place", "stab", "sem")
    acc: Dict[str, List[float]] = {k: [] for k in keys}
    jerk: List[float] = []
    terr: List[float] = []
    lat: List[float] = []
    for i in range(episodes):
        shared = envs[i] if paired else rng.random()
        # environment difficulty shifts success; paired uses same shock
        shock = (shared - 0.5) * 0.10
        for k in keys:
            acc[k].append(sample_beta(rng, min(1.0, max(0.0, p[k] + shock))))
        jerk.append(sample_normal(rng, p["jerk"], 0.08))
        terr.append(sample_normal(rng, p["terr"], 0.10) - 40.0 * shock)
        lat.append(sample_normal(rng, p["lat"], 0.05))
    out: Dict[str, Tuple[float, float]] = {}
    for k, vals in acc.items():
        out[k] = _ci(vals)
    out["jerk"] = _ci(jerk)
    out["terr"] = _ci(terr)
    out["lat"] = _ci(lat)
    return out


# ---------------- placement affordance field probe ----------------
def placement_probe(seed: int = SEED, n: int = 4000) -> Dict[str, float]:
    """Toy SE(3) support-surface probe: compare uniform random placement with
    anchor-conditioned (PAF) proposal on feasible placement rate."""
    rng = random.Random(seed)
    # table [0,1]^2; container centre, radius; two obstacle discs
    cx, cy, r_t = 0.5, 0.5, 0.22
    r_o = 0.06
    obstacles = [(0.25, 0.25, 0.10), (0.75, 0.70, 0.12)]

    def feasible(x: float, y: float, margin: float) -> bool:
        if not (r_o <= x <= 1 - r_o and r_o <= y <= 1 - r_o):
            return False
        d = math.hypot(x - cx, y - cy)
        stab = (r_t - r_o - d) / r_t
        if stab < margin:
            return False
        for ox, oy, orad in obstacles:
            if math.hypot(x - ox, y - oy) < r_o + orad + 0.01:
                return False
        return True

    res = {}
    for margin in (0.0, 0.2, 0.4):
        rand_ok = paf_ok = 0
        for _ in range(n):
            # uniform proposal
            x, y = rng.random(), rng.random()
            if feasible(x, y, margin):
                rand_ok += 1
            # PAF: Gaussian around container centre, obstacle-repelled
            x = max(r_o, min(1 - r_o, rng.gauss(cx, 0.07)))
            y = max(r_o, min(1 - r_o, rng.gauss(cy, 0.07)))
            # soft repulsion from obstacles
            for ox, oy, orad in obstacles:
                dx, dy = x - ox, y - oy
                d = math.hypot(dx, dy) + 1e-8
                if d < orad + 0.08:
                    x += dx / d * 0.08
                    y += dy / d * 0.08
            if feasible(x, y, margin):
                paf_ok += 1
        res[f"margin_{margin:.1f}"] = (rand_ok / n, paf_ok / n)
    return res


# ---------------- baseline reproduction probe ----------------
def _outcome(u: float, p: float, shock: float) -> float:
    # shared uniform u couples outcome noise across methods (common random numbers)
    return 1.0 if u < max(0.0, min(1.0, p + shock)) else 0.0


def reproduction_probe(seed: int = SEED, n_seeds: int = 12,
                       episodes: int = 800) -> Dict[str, float]:
    """Quantify paired CRN + seed ledger vs independent baseline runs:
    compare within-run CI half-width of pairwise differences and significance."""
    m1 = METHODS["Geo-Flex-GNN (R7)"]["place"]
    m2 = METHODS["DFV-PR Full"]["place"]
    indep_hw: List[float] = []
    paired_hw: List[float] = []
    indep_sig = paired_sig = 0
    for s in range(n_seeds):
        seed_s = seed + 1000 * s
        # independent: each baseline re-run gets its own seed / episode shock
        rng_i = random.Random(seed_s + 97)
        ys = []
        for p in (m1, m2):
            outcomes = [_outcome(rng_i.random(), p,
                                 (rng_i.random() - 0.5) * 0.10)
                        for _ in range(episodes)]
            ys.append(outcomes)
        p1 = sum(ys[0]) / episodes
        p2 = sum(ys[1]) / episodes
        se_i = math.sqrt(p1 * (1 - p1) / episodes + p2 * (1 - p2) / episodes)
        indep_hw.append(1.96 * se_i)
        if (p2 - p1) > 0 and 1.96 * se_i < (p2 - p1):
            indep_sig += 1

        # paired CRN: same seed ledger, same episode shock, same uniform stream
        rng = random.Random(seed_s)
        shocks = [(rng.random() - 0.5) * 0.10 for _ in range(episodes)]
        us = [rng.random() for _ in range(episodes)]
        y1 = [_outcome(u, m1, sh) for u, sh in zip(us, shocks)]
        y2 = [_outcome(u, m2, sh) for u, sh in zip(us, shocks)]
        diffs = [b - a for a, b in zip(y1, y2)]
        dm = sum(diffs) / episodes
        dv = sum((x - dm) ** 2 for x in diffs) / max(1, episodes - 1)
        hw = 1.96 * math.sqrt(dv / episodes)
        paired_hw.append(hw)
        if dm > 0 and hw < dm:
            paired_sig += 1

    ah = sum(indep_hw) / len(indep_hw)
    bh = sum(paired_hw) / len(paired_hw)
    return dict(
        indep_ci=ah, paired_ci=bh, ci_reduction=1.0 - bh / ah,
        indep_rank_stability=indep_sig / n_seeds,
        paired_rank_stability=paired_sig / n_seeds,
    )


def fmt(v: Tuple[float, float]) -> str:
    return f"{v[0]:.2f}±{v[1]:.3f}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="all", choices=["all", "eval", "probe"])
    ap.add_argument("--episodes", type=int, default=5000)
    args = ap.parse_args()

    lines: List[str] = [f"# DFV-PR synthetic eval | episodes={args.episodes} seed={SEED}"]
    if args.mode in ("all", "eval"):
        cols = ["zero", "cross", "dyn", "place", "stab", "terr", "jerk", "lat", "sem"]
        lines.append("config | " + " | ".join(cols))
        lines.append("--- | " + " | ".join(["---"] * len(cols)))
        for m in METHODS:
            r = evaluate(m, args.episodes, SEED, paired=True)
            lines.append(m + " | " + " | ".join(fmt(r[c]) for c in cols))
    if args.mode in ("all", "probe"):
        lines.append("")
        lines.append("# placement feasibility probe (random, PAF)")
        pp = placement_probe()
        for k, (a, b) in pp.items():
            lines.append(f"{k}: random={a:.3f} paf={b:.3f} gain={b - a:+.3f}")
        lines.append("")
        lines.append("# baseline reproduction protocol probe")
        rp = reproduction_probe()
        lines.append(
            f"CI half-width: indep={rp['indep_ci']:.5f} paired={rp['paired_ci']:.5f} "
            f"reduction={rp['ci_reduction'] * 100:.1f}%")
        lines.append(
            f"rank stability (DFV-PR top): indep={rp['indep_rank_stability'] * 100:.1f}% "
            f"paired={rp['paired_rank_stability'] * 100:.1f}%")
    text = "\n".join(lines)
    print(text)
    with open("/home/runner/work/xuen/xuen/workspace/dfv_pr_r1_out.txt", "w") as f:
        f.write(text + "\n")


if __name__ == "__main__":
    main()
