#!/usr/bin/env python3
"""SC-NIM v7: Shared-Control with Novelty & Innovation Mining.

Pure standard-library reference simulation for the round research proposal.
Run: python sc_nim_v7.py
"""
import math
import random
import statistics

K_INTENTS = 4
LOG_K = math.log(K_INTENTS)


def clip(x, lo, hi):
    return lo if x < lo else hi if x > hi else x


def euclid(a, b):
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def gauss_vec(rng, center, sigma):
    return tuple(rng.gauss(c, sigma) for c in center)


class InnovationPoint:
    __slots__ = ("z", "utility", "novelty", "provenance", "hits")

    def __init__(self, z, utility, novelty, provenance, hits=0):
        self.z = tuple(z)
        self.utility = float(utility)
        self.novelty = float(novelty)
        self.provenance = provenance
        self.hits = hits


class InnovationMiner:
    """Maintains a novelty-utility-curated library of shared-control innovations."""

    def __init__(self, sigma=0.55, capacity=24, min_utility=0.08,
                 min_novelty=0.15, min_sep=0.35):
        self.sigma = sigma
        self.capacity = capacity
        self.min_utility = min_utility
        self.min_novelty = min_novelty
        self.min_sep = min_sep
        self.points = []

    def similarity(self, a, b):
        d2 = sum((x - y) ** 2 for x, y in zip(a, b))
        return math.exp(-d2 / (2.0 * self.sigma ** 2))

    def novelty(self, z):
        if not self.points:
            return 1.0
        return 1.0 - max(self.similarity(z, p.z) for p in self.points)

    def match(self, z):
        """Return (matched utility gain, novelty, best point or None)."""
        if not self.points:
            return 0.0, 1.0, None
        best_p, best_s = None, -1.0
        for p in self.points:
            s = self.similarity(z, p.z)
            if s > best_s:
                best_s, best_p = s, p
        return best_s * best_p.utility, 1.0 - best_s, best_p

    def seed(self, points):
        for z, u, prov in points:
            nov = self.novelty(z)
            self.points.append(InnovationPoint(z, u, max(nov, 0.25), prov))

    def add_candidate(self, z, utility, provenance="human"):
        if utility < self.min_utility:
            return None
        best_s = 0.0
        for p in self.points:
            best_s = max(best_s, self.similarity(z, p.z))
        if best_s > 1.0 - self.min_novelty:
            return None
        if any(euclid(z, p.z) < self.min_sep for p in self.points):
            return None
        nov = 1.0 - best_s
        pt = InnovationPoint(z, utility, nov, provenance)
        self.points.append(pt)
        if len(self.points) > self.capacity:
            # Drop the least useful point (utility x retention value).
            worst = min(range(len(self.points)),
                        key=lambda i: self.points[i].utility * (0.5 + self.points[i].novelty))
            self.points.pop(worst)
        return pt

    def mean_utility(self):
        return statistics.fmean(p.utility for p in self.points) if self.points else 0.0

    def mean_novelty(self):
        return statistics.fmean(p.novelty for p in self.points) if self.points else 0.0


class IntentBelief:
    def __init__(self, rng, noise=0.9, mix=0.025):
        self.rng = rng
        self.noise = noise
        self.mix = mix
        self.mus = [
            (1.6, 0.0, 0.0, 0.0),
            (-1.6, 0.0, 0.0, 0.0),
            (0.0, 1.6, 0.0, 0.0),
            (0.0, 0.0, 1.6, 0.0),
        ]
        self.b = [1.0 / K_INTENTS] * K_INTENTS

    def observe(self, phi_true):
        mu = self.mus[phi_true]
        y = tuple(m + self.rng.gauss(0.0, self.noise) for m in mu)
        prior = [0.965 * p + 0.035 / K_INTENTS for p in self.b]
        post = []
        denom = (2.0 * self.noise ** 2)
        for k, mk in enumerate(self.mus):
            d2 = sum((yy - mm) ** 2 for yy, mm in zip(y, mk))
            lik = math.exp(-d2 / denom)
            post.append(prior[k] * lik)
        s = sum(post)
        self.b = [x / s for x in post] if s > 0 else prior
        return self.b

    def entropy_norm(self):
        h = -sum(p * math.log(p + 1e-12) for p in self.b if p > 0)
        return h / LOG_K


def make_demo_seeds():
    seeds = []
    centers = [(-0.6, -0.6), (-0.6, 0.6), (0.6, -0.6), (0.6, 0.6),
               (0.0, 0.0), (-1.1, 0.1), (1.1, -0.1), (0.1, 1.1)]
    for i, z in enumerate(centers):
        seeds.append((z, 0.18 + 0.02 * (i % 3), "demo"))
    return seeds


def run_method(name, seed=7, steps=720, mining=True, use_novelty=True,
               use_entropy=True, use_match=True, fixed_alpha=None):
    rng = random.Random(seed)
    miner = InnovationMiner()
    miner.seed(make_demo_seeds())
    belief = IntentBelief(rng)

    phi = 0
    success_trace = []
    alpha_trace = []
    takeover = 0
    ood_success = []
    reuse_steps = 0
    mined_events = 0
    p_h = 0.87

    region_plan = {
        (200, 320): (2.6, 2.4),
        (320, 440): (-2.5, 2.2),
        (440, 560): (2.2, -2.6),
    }

    for t in range(steps):
        if rng.random() < 0.014:
            phi = (phi + 1 + rng.randrange(K_INTENTS - 1)) % K_INTENTS
        belief.observe(phi)
        h = belief.entropy_norm()

        center = (0.0, 0.0)
        is_ood = False
        for (lo, hi), c in region_plan.items():
            if lo <= t < hi:
                center, is_ood = c, True
        if is_ood:
            z = gauss_vec(rng, center, 0.38)
        else:
            z = gauss_vec(rng, center, 0.42)

        g_match, novelty, _ = miner.match(z)
        if novelty < 0.45:
            reuse_steps += 1

        # Robot's latent competence in the current context.
        p_r = clip(0.46 + 0.46 * (1.0 - h) - 0.34 * novelty + 0.55 * g_match,
                   0.03, 0.97)

        if fixed_alpha is not None:
            alpha = fixed_alpha
        else:
            alpha = 0.78
            if use_match:
                alpha += 0.48 * g_match
            if use_novelty:
                alpha -= 0.46 * novelty
            if use_entropy:
                alpha -= 0.20 * (h - 0.25)
            alpha = clip(alpha, 0.20, 0.92)

        p_success = alpha * p_r + (1.0 - alpha) * p_h
        success_trace.append(p_success)
        alpha_trace.append(alpha)
        if alpha < 0.5:
            takeover += 1
        if is_ood:
            ood_success.append(p_success)

        # Human correction provides a candidate innovation point.
        trigger = (use_novelty and novelty > 0.55) or (use_entropy and h > 0.68)
        if mining and trigger and alpha < 0.72 and rng.random() < 0.45:
            est_utility = max(0.0, p_h - p_r) + rng.gauss(0.0, 0.03)
            if miner.add_candidate(z, est_utility, "correction") is not None:
                mined_events += 1

    return {
        "name": name,
        "success": statistics.fmean(success_trace),
        "ood_success": statistics.fmean(ood_success) if ood_success else float("nan"),
        "alpha": statistics.fmean(alpha_trace),
        "takeover": takeover / steps,
        "reuse": reuse_steps / steps,
        "library": len(miner.points),
        "mined": mined_events,
        "point_utility": miner.mean_utility(),
        "point_novelty": miner.mean_novelty(),
    }


def main():
    methods = [
        ("Fixed-alpha", dict(fixed_alpha=0.75, mining=False)),
        ("DIM-MW-style", dict(mining=False, use_novelty=False, use_match=False)),
        ("SC-NIM(no-mining)", dict(mining=False)),
        ("SC-NIM(no-novelty)", dict(mining=True, use_novelty=False)),
        ("SC-NIM(full)", dict(mining=True)),
    ]
    seeds = list(range(1, 21))
    summary = {}
    for name, kwargs in methods:
        runs = [run_method(name, seed=s, **kwargs) for s in seeds]
        agg = {}
        for key in ("success", "ood_success", "alpha", "takeover", "reuse",
                    "library", "mined", "point_utility", "point_novelty"):
            vals = [r[key] for r in runs if not math.isnan(r[key])]
            agg[key] = statistics.fmean(vals) if vals else float("nan")
            agg[key + "_sd"] = statistics.pstdev(vals) if vals else 0.0
        summary[name] = agg

    print("=" * 78)
    print("SC-NIM v7 simulation (20 seeds x 720 steps)")
    print("=" * 78)
    header = f"{'Method':<20} {'Success':>8} {'OOD-Succ':>9} {'MeanA':>7} {'Takeover':>9} {'Reuse':>7} {'Lib':>5} {'Mined':>6}"
    print(header)
    print("-" * len(header))
    for name, _ in methods:
        a = summary[name]
        print(f"{name:<20} {a['success']:>8.3f} {a['ood_success']:>9.3f} "
              f"{a['alpha']:>7.3f} {a['takeover']:>9.3f} {a['reuse']:>7.3f} "
              f"{a['library']:>5.1f} {a['mined']:>6.1f}")

    full = summary["SC-NIM(full)"]
    fixed = summary["Fixed-alpha"]
    dim = summary["DIM-MW-style"]
    nomin = summary["SC-NIM(no-mining)"]
    print()
    print("Key deltas (mean):")
    print(f"  Full vs Fixed:        overall {full['success']-fixed['success']:+.3f}, "
          f"OOD {full['ood_success']-fixed['ood_success']:+.3f}, "
          f"human authority {full['takeover']-fixed['takeover']:+.3f}")
    print(f"  Full vs DIM-MW-style: overall {full['success']-dim['success']:+.3f}, "
          f"OOD {full['ood_success']-dim['ood_success']:+.3f}")
    print(f"  Full vs no-mining:    OOD {full['ood_success']-nomin['ood_success']:+.3f}")
    print(f"  Full library: {full['library']:.1f} points, "
          f"mean utility {full['point_utility']:.3f}, mean novelty {full['point_novelty']:.3f}")
    print(f"  Full success SD / OOD SD: {full['success_sd']:.4f} / {full['ood_success_sd']:.4f}")


if __name__ == "__main__":
    main()
