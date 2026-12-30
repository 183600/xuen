#!/usr/bin/env python3
"""DAG-MW: Depth-Affordance Generalized Middleware (round 1, zero third-party deps).

Cross-object generalization + depth camera:
  DFD  : object-agnostic depth geometry descriptor (SE(3)/symmetry invariant)
  GPM  : generalized pose memory keyed by descriptor, symmetry-aware ADD-S retrieval
  DSM  : depth-aware shared-control threshold (coverage / occlusion uncertainty)
  CGM  : cross-object cost guidance with novelty penalty + JS intention penalty
  MW   : middleware belief/descriptor fusion (reliability-weighted log-linear pool)

Run: python dag_mw_r1.py
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Sequence, Tuple

N_AGENTS = 3
N_MODES = 4
DESC_DIM = 4
DEMO_EPISODES = 60


def clip(x: float, lo: float, hi: float) -> float:
    return lo if x < lo else hi if x > hi else x


def normalize(v: Sequence[float]) -> List[float]:
    s = sum(v)
    if s <= 1e-12:
        return [1.0 / len(v)] * len(v)
    return [x / s for x in v]


def entropy(p: Sequence[float]) -> float:
    return -sum(x * math.log(x + 1e-12) for x in p if x > 0.0)


def js_divergence(p: Sequence[float], q: Sequence[float]) -> float:
    m = [0.5 * (a + b) for a, b in zip(p, q)]
    kl = lambda a, b: sum(x * math.log((x + 1e-12) / (y + 1e-12))
                          for x, y in zip(a, b))
    return 0.5 * (kl(p, m) + kl(q, m))


def dist(a: Sequence[float], b: Sequence[float]) -> float:
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


# --------------------------------------------------------------------------
# Geometry prototypes: each affordance mode has a canonical local descriptor.
# Cross-object generalization = transfer across objects sharing local geometry
# even when global shape/style differs.
# --------------------------------------------------------------------------
MODE_PROTOS = [
    [0.85, 0.10, 0.65, 0.20],  # top-grasp: flat support, moderate curvature
    [0.20, 0.75, 0.30, 0.80],  # side-grasp: strong normal variation, tall
    [0.50, 0.45, 0.20, 0.25],  # push: low height, low lateral spread
    [0.65, 0.30, 0.80, 0.55],  # handover: mixed curvature + large span
]

# Objects: style vector = global shape/style; novelty objects use a style
# direction not present in demo memory (but share local affordance modes).
OBJECTS = [
    # (name, style, symmetry_branches, novel, dominant_mode)
    ("mug",    [0.9, 0.2, 0.1, 0.3], 4, False, 0),
    ("bottle", [0.1, 0.8, 0.2, 0.5], 4, False, 1),
    ("box",    [0.3, 0.2, 0.9, 0.1], 4, False, 2),
    ("bowl",   [0.2, 0.4, 0.2, 0.9], 2, False, 3),
    ("novel_cup",    [-0.7, 0.5, 0.2, 0.4], 4, True, -1),
    ("novel_jar",    [0.2, -0.8, 0.6, -0.1], 4, True, -1),
    ("novel_bracket",[-0.5, -0.4, 0.7, 0.6], 2, True, -1),
    ("novel_handle", [0.4, 0.6, -0.7, 0.3], 2, True, -1),
]


@dataclass
class Memory:
    desc: List[float]
    mode: int
    pose: float          # 1-D toy relative pose (radians)
    sym: int
    object_id: str


@dataclass
class Config:
    name: str
    use_descriptor: bool = True
    use_symmetry: bool = True
    use_depth_unc: bool = True


def observe_depth(rng: random.Random, coverage: float):
    """Return partial-view visibility statistics of a depth camera."""
    visible = clip(coverage, 0.15, 1.0)
    missing = 1.0 - visible
    density = clip(visible * rng.uniform(0.85, 1.15), 0.1, 1.0)
    return visible, missing, density


def local_obs(rng: random.Random, obj, mode: int, cov: float,
              cfg: Config) -> Tuple[List[float], float]:
    """PDG camera observation -> descriptor + local relative-pose estimate."""
    style = obj[1]
    # descriptor = local geometry (mode proto) + object style + depth noise
    noise_scale = 0.16 / math.sqrt(max(cov, 0.15))
    desc = [MODE_PROTOS[mode][d] + 0.28 * style[d]
            + rng.gauss(0.0, noise_scale) for d in range(DESC_DIM)]
    # local pose residual error grows when the depth view is partial
    pose_err = 0.14 / math.sqrt(max(cov, 0.15)) + abs(rng.gauss(0.0, 0.04))
    if not cfg.use_symmetry and obj[2] > 1:
        # symmetry branch ambiguity (e.g., C4 mug handle): wrong branch vote
        if rng.random() < 0.55:
            pose_err += rng.uniform(0.25, 0.60)
    return desc, pose_err


def belief_from_desc(desc: Sequence[float], temp: float = 0.22) -> List[float]:
    logits = []
    for p in MODE_PROTOS:
        d2 = sum((a - b) ** 2 for a, b in zip(desc, p))
        logits.append(-d2 / (2.0 * temp * temp))
    m = max(logits)
    w = [math.exp(l - m) for l in logits]
    return normalize(w)


def fuse_beliefs(beliefs: Sequence[Sequence[float]], weights: Sequence[float]) -> List[float]:
    logits = [0.0] * N_MODES
    for b, w in zip(beliefs, weights):
        for k in range(N_MODES):
            logits[k] += w * math.log(b[k] + 1e-9)
    m = max(logits)
    return normalize([math.exp(l - m) for l in logits])


def retrieve_memory(desc: List[float], memory: Sequence[Memory], tau: float = 0.55):
    best, best_d = None, 1e9
    for mem in memory:
        d = dist(desc, mem.desc)
        if d < best_d:
            best, best_d = mem, d
    hit = best is not None and best_d < tau
    return best, best_d, hit


def build_demo_memory(rng: random.Random) -> List[Memory]:
    mem: List[Memory] = []
    for _ in range(DEMO_EPISODES):
        obj = rng.choice([o for o in OBJECTS if not o[3]])
        mode = obj[4]
        desc = [MODE_PROTOS[mode][d] + 0.28 * obj[1][d]
                + rng.gauss(0.0, 0.10) for d in range(DESC_DIM)]
        mem.append(Memory(desc, mode, rng.uniform(0.0, 0.1), obj[2], obj[0]))
    return mem


def depth_uncertainty(covs: Sequence[float]) -> float:
    """Partial-view uncertainty: mean missing surface + worst-view deficit."""
    mean_miss = 1.0 - sum(covs) / len(covs)
    worst_miss = 1.0 - min(covs)
    return clip(mean_miss + 0.35 * worst_miss, 0.0, 1.0)


def run_episode(rng: random.Random, cfg: Config, memory: Sequence[Memory],
                novel_only: bool = False) -> Dict[str, float]:
    pool = [o for o in OBJECTS if (o[3] if novel_only else True)]
    obj = rng.choice(pool)
    mode = obj[4] if obj[4] >= 0 else rng.randrange(N_MODES)
    occlusion = rng.uniform(0.0, 0.45)
    dropout = 0.35 if rng.random() < 0.20 else 0.0
    coverage_base = clip(1.0 - occlusion - dropout + rng.gauss(0.0, 0.05), 0.18, 1.0)

    descs, pose_errs, covs = [], [], []
    for _ in range(N_AGENTS):
        cov, _, _ = observe_depth(rng, coverage_base + rng.gauss(0.0, 0.08))
        desc, pe = local_obs(rng, obj, mode, cov, cfg)
        descs.append(desc)
        pose_errs.append(pe)
        covs.append(cov)

    # --- middleware: reliability-weighted descriptor / belief fusion ---
    reliab = [clip(c * (1.0 - 0.4 * e), 0.05, 1.0) for c, e in zip(covs, pose_errs)]
    wsum = sum(reliab)
    weights = [r / wsum for r in reliab]
    fused_desc = [sum(w * d[k] for w, d in zip(weights, descs))
                  for k in range(DESC_DIM)]

    if cfg.use_descriptor:
        local_beliefs = [belief_from_desc(d) for d in descs]
    else:
        # no cross-object descriptor: fall back to object-ID prior
        same = [m for m in memory if m.object_id == obj[0]]
        if same:
            counts = [0.0] * N_MODES
            for m in same:
                counts[m.mode] += 1.0
            base = normalize([c + 0.4 for c in counts])
            local_beliefs = [normalize([max(1e-3, base[k] + rng.gauss(0.0, 0.06))
                                         for k in range(N_MODES)]) for _ in range(N_AGENTS)]
        else:
            local_beliefs = [normalize([max(1e-3, 1.0 + rng.gauss(0.0, 0.05))
                                         for _ in range(N_MODES)]) for _ in range(N_AGENTS)]
    b_fused = fuse_beliefs(local_beliefs, weights)
    H = entropy(b_fused)
    mode_hat = max(range(N_MODES), key=lambda k: b_fused[k])
    mode_ok = (mode_hat == mode)

    # --- generalized pose memory retrieval ---
    if cfg.use_descriptor:
        mem, md, hit = retrieve_memory(fused_desc, memory)
        novelty = clip(md, 0.0, 1.5)
        if hit:
            # memory provides a pose prior, correcting symmetry branch
            pose_prior_correction = 0.06 if cfg.use_symmetry else 0.0
        else:
            pose_prior_correction = 0.0
    else:
        # object-ID keying: unseen objects have no memory entry
        same = [m for m in memory if m.object_id == obj[0]]
        hit = bool(same)
        novelty = 0.0 if hit else 1.0
        pose_prior_correction = 0.04 if hit else 0.0

    # --- depth-aware shared-control threshold ---
    U = depth_uncertainty(covs)
    tau_base = 0.85
    tau = tau_base * (1.0 - 0.35 * H)
    if cfg.use_depth_unc:
        # partial depth view -> lower threshold -> more agents share views
        tau = tau * (1.0 - 0.55 * U)
    tau = clip(tau, 0.20, 0.95)

    # select shared controllers (reliability >= tau)
    shared = [i for i, r in enumerate(reliab) if r >= tau]
    if not shared:
        shared = [max(range(N_AGENTS), key=lambda i: reliab[i])]
    shared_ratio = len(shared) / N_AGENTS

    # multi-view fused coverage (camera views complete each other's occlusion)
    miss = 1.0
    for i in shared:
        miss *= (1.0 - covs[i])
    coverage_eff = 1.0 - miss

    # pooled pose error: reliability-weighted average of shared estimates
    sw = sum(reliab[i] for i in shared)
    pose_err = sum(reliab[i] * pose_errs[i] for i in shared) / max(sw, 1e-9)
    pose_err = max(0.0, pose_err - pose_prior_correction)
    if cfg.use_descriptor and not hit:
        pose_err += 0.10
    if not cfg.use_descriptor and not hit:
        pose_err += 0.25  # no memory prior for unseen object

    # cross-object cost guidance with JS + novelty penalty
    cost = 1.0
    for i in range(N_AGENTS):
        for j in range(i + 1, N_AGENTS):
            cost += 0.15 * js_divergence(local_beliefs[i], local_beliefs[j])
    cost += 0.20 * novelty + 0.25 * pose_err + 0.30 * (0.0 if mode_ok else 1.0)
    cost += 0.30 * max(0.0, 0.72 - coverage_eff)

    success = 1.0 if (pose_err < 0.25 and mode_ok and coverage_eff >= 0.72) else 0.0
    add_s = 1.0 if pose_err < 0.20 else 0.0
    return {
        "success": success,
        "add_s": add_s,
        "mode_acc": 1.0 if mode_ok else 0.0,
        "hit": 1.0 if hit else 0.0,
        "pose_err": pose_err,
        "H": H,
        "tau": tau,
        "shared": shared_ratio,
        "coverage": coverage_eff,
        "cost": cost,
        "novelty": novelty,
    }


def evaluate(cfg: Config, seeds: int = 20, episodes: int = 160) -> Dict[str, float]:
    keys = ["success", "add_s", "mode_acc", "hit", "pose_err", "H", "tau", "shared", "coverage", "cost", "novelty"]
    agg = {k: 0.0 for k in keys}
    agg_novel = {k: 0.0 for k in keys}
    total = total_n = 0
    for s in range(seeds):
        rng = random.Random(1000 + s)
        memory = build_demo_memory(rng)
        for ep in range(episodes):
            r = run_episode(rng, cfg, memory)
            for k in keys:
                agg[k] += r[k]
            total += 1
        for ep in range(episodes // 2):
            r = run_episode(rng, cfg, memory, novel_only=True)
            for k in keys:
                agg_novel[k] += r[k]
            total_n += 1
    out = {k: agg[k] / total for k in keys}
    out_n = {k: agg_novel[k] / total_n for k in keys}
    out.update({f"novel_{k}": v for k, v in out_n.items()})
    return out


def main() -> None:
    variants = [
        Config("B1 SC-GAM-CCG (object-ID, no depth-unc, no sym)",
               use_descriptor=False, use_symmetry=False, use_depth_unc=False),
        Config("B2 DAG-MW (full)", True, True, True),
        Config("B3 DAG-MW w/o cross-object descriptor", False, True, True),
        Config("B4 DAG-MW w/o depth-uncertainty tau", True, True, False),
        Config("B5 DAG-MW w/o symmetry-aware memory", True, False, True),
    ]
    print("=" * 78)
    print("DAG-MW: Depth-Affordance Generalized Middleware — simulation")
    print("=" * 78)
    hdr = f"{'variant':46s} {'succ':>5s} {'novSucc':>7s} {'ADD-S':>6s} {'mode':>5s} {'hit':>5s} {'tau':>5s} {'share':>5s} {'cost':>5s}"
    print(hdr)
    results = {}
    for cfg in variants:
        r = evaluate(cfg)
        results[cfg.name] = r
        print(f"{cfg.name:46s} {r['success']:5.2f} {r['novel_success']:7.2f} "
              f"{r['add_s']:6.2f} {r['mode_acc']:5.2f} {r['hit']:5.2f} "
              f"{r['tau']:5.3f} {r['shared']:5.2f} {r['cost']:5.2f}")

    full = results["B2 DAG-MW (full)"]
    no_desc = results["B3 DAG-MW w/o cross-object descriptor"]
    no_du = results["B4 DAG-MW w/o depth-uncertainty tau"]
    no_sym = results["B5 DAG-MW w/o symmetry-aware memory"]
    b1 = results["B1 SC-GAM-CCG (object-ID, no depth-unc, no sym)"]
    print("\nKey deltas (full vs ablations):")
    print(f"  novel-object success: full {full['novel_success']:.2f} vs no-desc {no_desc['novel_success']:.2f} vs B1 {b1['novel_success']:.2f}")
    print(f"  overall success:      full {full['success']:.2f} vs no-depth-unc {no_du['success']:.2f} vs no-sym {no_sym['success']:.2f}")
    print(f"  pose error:           full {full['pose_err']:.3f} vs no-depth-unc {no_du['pose_err']:.3f} vs no-sym {no_sym['pose_err']:.3f} vs B1 {b1['pose_err']:.3f}")
    print(f"  cost J:               full {full['cost']:.2f} vs no-desc {no_desc['cost']:.2f} vs B1 {b1['cost']:.2f}")

    print("\nSingle episode trace (seed 1000):")
    rng = random.Random(1000)
    memory = build_demo_memory(rng)
    for ep in range(3):
        r = run_episode(rng, Config("trace"), memory)
        print(f"  ep{ep}: succ={r['success']:.0f} ADD-S={r['add_s']:.0f} "
              f"mode_acc={r['mode_acc']:.0f} hit={r['hit']:.0f} "
              f"pose_err={r['pose_err']:.3f} H={r['H']:.2f} "
              f"tau={r['tau']:.3f} share={r['shared']:.2f} cost={r['cost']:.2f}")


if __name__ == "__main__":
    main()
