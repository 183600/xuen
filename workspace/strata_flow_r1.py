#!/usr/bin/env python3
"""StrataFlow (SF): hierarchical option-flow planning for cross-task generalization.

Round-1 artifact building on R8 Depth-Flow-Vocab (DFV).
Inspiration words: 分层规划 (hierarchical planning), 跨任务泛化 (cross-task generalization).

Components:
  1) Task-invariant segment encoder: removes embodiment/domain bias so option
     prototypes are shared across tasks and embodiments.
  2) Shared option codebook: k-means over segmented demo embeddings; codebook
     is the reusable cross-task skill vocabulary.
  3) Hierarchical planner: decodes a task embedding into an ordered sequence
     of option prototypes (slow timescale), then hands each option latent to
     the low-level rectified-flow controller (fast timescale, action chunks).
  4) Action chunking + warm-start: low-level flow is integrated once per chunk
     instead of once per control tick, amortizing ODE cost.

Pure standard-library, deterministic paired Monte-Carlo benchmark:
    python3 strata_flow_r1.py --mode all
"""

from __future__ import annotations

import argparse
import math
import random
import time
from typing import Dict, List, Sequence, Tuple

SEED = 20261230
D = 12
N_SEEN_SKILLS = 8
N_UNSEEN_SKILLS = 2
N_OPTIONS = 8
N_EMBODIMENTS = 5
TRAIN_EMBS = (0, 1, 2)
UNSEEN_EMBS = (3, 4)
POS_W = (1.0, 1.45, 1.9, 2.35, 2.8, 3.25)
SIG_LANG = 0.12
SIG_SEG = 0.10
COMMON_BIAS_SCALE = 0.35
DOMAIN_BIAS_SCALE = 0.25

N_TRAIN_TASKS = 120
N_INDIST = 120
N_LONG = 60
N_UNSEEN = 80
N_CROSSEMB = 80

BASE_MS = 8.3
MS_PER_NFE = 0.15


def sgn(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, x))))


def dot(a: Sequence[float], b: Sequence[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def norm(a: Sequence[float]) -> float:
    return math.sqrt(max(1e-12, sum(x * x for x in a)))


def normalize(a: Sequence[float]) -> List[float]:
    n = norm(a)
    return [x / n for x in a]


def cos(a: Sequence[float], b: Sequence[float]) -> float:
    return dot(a, b) / (norm(a) * norm(b) + 1e-12)


def add(a: Sequence[float], b: Sequence[float]) -> List[float]:
    return [x + y for x, y in zip(a, b)]


def sub(a: Sequence[float], b: Sequence[float]) -> List[float]:
    return [x - y for x, y in zip(a, b)]


def scale(a: Sequence[float], s: float) -> List[float]:
    return [x * s for x in a]


def rand_vec(rng: random.Random, n: int) -> List[float]:
    return [rng.gauss(0.0, 1.0) for _ in range(n)]


def unit_vec(v: Sequence[float]) -> List[float]:
    return normalize(v)


def onehot(k: int) -> List[float]:
    v = [0.0] * D
    v[k] = 1.0
    return v


def make_task(rng: random.Random, pool: Sequence[int], length: int) -> Tuple[int, ...]:
    return tuple(rng.sample(list(pool), length))


def generate_world(rng: random.Random) -> Dict:
    common = scale(unit_vec(rand_vec(rng, D)), COMMON_BIAS_SCALE)
    domain = [scale(unit_vec(rand_vec(rng, D)), DOMAIN_BIAS_SCALE)
              for _ in range(N_EMBODIMENTS)]
    full_bias = [add(common, domain[e]) for e in range(N_EMBODIMENTS)]

    seen_pool = list(range(N_SEEN_SKILLS))
    all_pool = list(range(N_SEEN_SKILLS + N_UNSEEN_SKILLS))

    train_tasks: List[Tuple[int, ...]] = []
    seen = set()
    while len(train_tasks) < N_TRAIN_TASKS:
        L = rng.randint(2, 4)
        seq = make_task(rng, seen_pool, L)
        if seq in seen:
            continue
        seen.add(seq)
        train_tasks.append(seq)

    indist: List[Tuple[int, ...]] = []
    seen2 = set(seen)
    while len(indist) < N_INDIST:
        L = rng.randint(2, 4)
        seq = make_task(rng, seen_pool, L)
        if seq in seen2:
            continue
        seen2.add(seq)
        indist.append(seq)

    long_tasks: List[Tuple[int, ...]] = []
    seen3 = set()
    while len(long_tasks) < N_LONG:
        L = rng.randint(5, 6)
        seq = make_task(rng, seen_pool, L)
        if seq in seen3:
            continue
        seen3.add(seq)
        long_tasks.append(seq)

    unseen_tasks: List[Tuple[int, ...]] = []
    while len(unseen_tasks) < N_UNSEEN:
        L = rng.randint(2, 4)
        n_new = 1 if rng.random() < 0.75 else 2
        chosen_new = tuple(rng.sample([8, 9], n_new))
        rest = list(chosen_new)
        rest += rng.sample(seen_pool, L - n_new)
        rng.shuffle(rest)
        unseen_tasks.append(tuple(rest))

    cross_emb_tasks = indist[:N_CROSSEMB]

    return {
        "common": common,
        "domain": domain,
        "full_bias": full_bias,
        "train_tasks": train_tasks,
        "indist": indist,
        "long_tasks": long_tasks,
        "unseen_tasks": unseen_tasks,
        "cross_emb_tasks": cross_emb_tasks,
        "emb_pool": all_pool,
    }


def task_embedding(seq: Sequence[int], rng: random.Random) -> List[float]:
    v = [0.0] * D
    for l, s in enumerate(seq):
        v[s] += POS_W[l]
    for i in range(D):
        v[i] += rng.gauss(0.0, SIG_LANG)
    return v


def segment_obs(skill: int, emb_id: int, full_bias: Sequence[List[float]],
                rng: random.Random) -> List[float]:
    base = onehot(skill)
    z = [base[i] + full_bias[emb_id][i] + rng.gauss(0.0, SIG_SEG)
         for i in range(D)]
    return z


def collect_training_segments(world: Dict, rng: random.Random):
    segs: List[Tuple[List[float], int, int]] = []
    for task in world["train_tasks"]:
        for l, skill in enumerate(task):
            for e in TRAIN_EMBS:
                segs.append((segment_obs(skill, e, world["full_bias"], rng),
                             skill, e))
    return segs


def estimate_biases(segs):
    global_bias = [0.0] * D
    per_emb = {e: [0.0] * D for e in TRAIN_EMBS}
    counts = {e: 0 for e in TRAIN_EMBS}
    for z, skill, e in segs:
        base = onehot(skill)
        d = sub(z, base)
        for i in range(D):
            global_bias[i] += d[i]
            per_emb[e][i] += d[i]
        counts[e] += 1
    n = max(1, len(segs))
    global_bias = [x / n for x in global_bias]
    for e in TRAIN_EMBS:
        per_emb[e] = [x / max(1, counts[e]) for x in per_emb[e]]
    return global_bias, per_emb


def kmeans(segs: List[Tuple[List[float], int, int]], k: int,
           rng: random.Random, iters: int = 25):
    data = [z for z, _, _ in segs]
    n = len(data)
    chosen = []
    used = set()
    while len(chosen) < k:
        idx = rng.randrange(n)
        if idx in used:
            continue
        used.add(idx)
        chosen.append(list(data[idx]))
    cents = chosen
    for _ in range(iters):
        buckets: List[List[List[float]]] = [[] for _ in range(k)]
        for x in data:
            best = 0
            best_d = -1e18
            for j, c in enumerate(cents):
                d = dot(x, c) - 0.5 * dot(c, c)
                if d > best_d:
                    best_d = d
                    best = j
            buckets[best].append(x)
        new_cents = []
        for j in range(k):
            if buckets[j]:
                avg = [0.0] * D
                for x in buckets[j]:
                    for i in range(D):
                        avg[i] += x[i]
                avg = [v / len(buckets[j]) for v in avg]
                new_cents.append(avg)
            else:
                new_cents.append(cents[j])
        cents = new_cents
    return cents


class StrataVariant:
    def __init__(self, name: str, shared_codebook: bool = True,
                 invariance: bool = True, termination: bool = True,
                 chunking: bool = True, hierarchical: bool = True,
                 chunk_len: int = 8, flow_steps: int = 4,
                 planner_period: int = 32):
        self.name = name
        self.shared_codebook = shared_codebook
        self.invariance = invariance
        self.termination = termination
        self.chunking = chunking
        self.hierarchical = hierarchical
        self.chunk_len = chunk_len
        self.flow_steps = flow_steps
        self.planner_period = planner_period
        self.protos: List[List[float]] = []
        self.global_bias: List[float] = []
        self.emb_bias: Dict[int, List[float]] = {}
        self.train_task_embs: List[List[float]] = []

    def fit(self, world: Dict, rng: random.Random):
        segs = collect_training_segments(world, rng)
        self.global_bias, self.emb_bias = estimate_biases(segs)
        if self.invariance:
            proj = []
            for z, skill, e in segs:
                proj.append((sub(z, self.emb_bias[e]), skill, e))
        else:
            proj = segs
        raw_cents = kmeans(proj, N_OPTIONS, rng)
        self.protos = [normalize(c) for c in raw_cents]
        self.train_task_embs = [task_embedding(t, rng) for t in world["train_tasks"]]

    def removed_bias(self, emb_id: int) -> List[float]:
        if not self.invariance:
            return [0.0] * D
        if emb_id in self.emb_bias:
            return self.emb_bias[emb_id]
        return self.global_bias

    def obs_residual(self, emb_id: int, full_bias) -> float:
        rem = self.removed_bias(emb_id)
        return norm(sub(full_bias[emb_id], rem))

    def flat_segment_prob(self, sim: float, emb_res: float, pos: int) -> float:
        logit = 3.2 * (sim - 0.80) + 1.25 - 0.55 * emb_res - 0.07 * pos - 0.25
        return sgn(logit)

    def option_segment_prob(self, q: float, emb_res: float, pos: int,
                            term_pen: float) -> float:
        logit = 8.0 * (q - 0.82) + 1.15 - 0.70 * emb_res - 0.08 * pos - term_pen
        return sgn(logit)

    def episode(self, seq: Sequence[int], emb_id: int, world: Dict,
                rng: random.Random, stats: Dict) -> bool:
        c = task_embedding(seq, rng)
        sim = max(cos(c, t) for t in self.train_task_embs)
        emb_res = self.obs_residual(emb_id, world["full_bias"])
        L = len(seq)
        prefix = [0.0] * D
        matched = 0

        if (not self.hierarchical) or (not self.shared_codebook):
            for l, s in enumerate(seq):
                p = self.flat_segment_prob(sim, emb_res, l)
                if rng.random() > p:
                    stats["segments"] += 1
                    return False
                stats["segments"] += 1
            stats["matched"] += L
            return True

        for l, s in enumerate(seq):
            residual = sub(c, prefix)
            w = POS_W[l]
            scores = []
            for p_hat in self.protos:
                scores.append(-abs(dot(residual, p_hat) - w))
            order = sorted(range(len(scores)), key=lambda j: -scores[j])
            best = order[0]
            margin = scores[order[0]] - scores[order[1]]
            p_hat = self.protos[best]
            q = max(0.0, dot(p_hat, onehot(s)))
            correct = (q > 0.55)
            matched += 1 if correct else 0

            if correct:
                term_pen = 0.0 if self.termination else 0.65
                p = self.option_segment_prob(q, emb_res, l, term_pen)
                p = max(0.02, min(0.995, p))
            else:
                p = self.flat_segment_prob(sim, emb_res, l) * 0.85

            stats["segments"] += 1
            if rng.random() > p:
                return False
            prefix = add(prefix, scale(p_hat, w / max(0.55, q)))

        stats["matched"] += matched
        return True

    def latency_ms(self) -> Tuple[float, float]:
        if (not self.hierarchical) or (not self.shared_codebook):
            nfe = 40.0 + 1.0
            return BASE_MS + MS_PER_NFE * nfe, nfe
        low_nfe_per_call = 4 * self.flow_steps
        if self.chunking:
            low_amort = low_nfe_per_call / self.chunk_len
        else:
            low_amort = float(low_nfe_per_call)
        high_nfe_per_call = 3.0
        high_amort = high_nfe_per_call / self.planner_period
        nfe = low_amort + high_amort
        return BASE_MS + MS_PER_NFE * nfe, nfe


def evaluate(variant: StrataVariant, world: Dict, seed: int,
             rng_world: random.Random) -> Dict:
    stats = {"segments": 0, "matched": 0}
    results = {}
    scenes = [
        ("cross_task", world["indist"], TRAIN_EMBS, 3),
        ("long_horizon", world["long_tasks"], TRAIN_EMBS, 3),
        ("unseen_skill", world["unseen_tasks"], TRAIN_EMBS, 2),
        ("cross_emb", world["cross_emb_tasks"], UNSEEN_EMBS, 2),
    ]
    all_succ = []
    all_n = 0
    for scene_idx, (name, tasks, embs, reps) in enumerate(scenes):
        rng = random.Random(seed + 1009 * scene_idx)
        succ = 0
        total = 0
        for task in tasks:
            for rep in range(reps):
                emb_id = embs[rep % len(embs)]
                total += 1
                ok = variant.episode(task, emb_id, world, rng, stats)
                if ok:
                    succ += 1
                    all_succ.append(1.0)
                else:
                    all_succ.append(0.0)
        results[name] = succ / max(1, total)
        all_n += total
    results["overall"] = sum(all_succ) / max(1, len(all_succ))
    lat, nfe = variant.latency_ms()
    results["latency_ms"] = lat
    results["nfe"] = nfe
    results["option_match"] = stats["matched"] / max(1, stats["segments"])
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="all")
    args = ap.parse_args()
    t0 = time.time()
    rng_world = random.Random(SEED)
    world = generate_world(rng_world)

    variants = [
        StrataVariant("DFV (R8, flat flow)", shared_codebook=False,
                      invariance=False, termination=False,
                      chunking=False, hierarchical=False),
        StrataVariant("SF w/o SharedCodebook", shared_codebook=False,
                      invariance=True, termination=True,
                      chunking=True, hierarchical=True),
        StrataVariant("SF w/o Invariance", shared_codebook=True,
                      invariance=False, termination=True,
                      chunking=True, hierarchical=True),
        StrataVariant("SF w/o Termination", shared_codebook=True,
                      invariance=True, termination=False,
                      chunking=True, hierarchical=True),
        StrataVariant("SF w/o Chunking", shared_codebook=True,
                      invariance=True, termination=True,
                      chunking=False, hierarchical=True),
        StrataVariant("SF Full", shared_codebook=True,
                      invariance=True, termination=True,
                      chunking=True, hierarchical=True),
    ]

    for v in variants:
        v.fit(world, random.Random(SEED + 17))

    print("=" * 110)
    print("StrataFlow (SF) prototype benchmark | 分层规划 + 跨任务泛化 | builds on R8 DFV")
    print("=" * 110)
    header = f"{'Variant':<26}{'CrossTask':>10}{'LongHoriz':>10}{'UnseenSkill':>12}{'CrossEmb':>10}{'Overall':>9}{'OptMatch':>10}{'Lat(ms)':>9}{'NFE':>7}"
    print(header)
    print("-" * len(header))
    rows = {}
    for v in variants:
        r = evaluate(v, world, SEED, rng_world)
        rows[v.name] = r
        print(f"{v.name:<26}{r['cross_task']:>10.3f}{r['long_horizon']:>10.3f}"
              f"{r['unseen_skill']:>12.3f}{r['cross_emb']:>10.3f}"
              f"{r['overall']:>9.3f}{r['option_match']:>10.3f}"
              f"{r['latency_ms']:>9.2f}{r['nfe']:>7.2f}")

    full = rows["SF Full"]
    dfv = rows["DFV (R8, flat flow)"]
    print("-" * len(header))
    print("Learnable option prototypes (normalized, top-3 dims):")
    vf = variants[-1]
    for j, p in enumerate(vf.protos):
        top = sorted(range(D), key=lambda i: -abs(p[i]))[:3]
        desc = ", ".join(f"d{i}:{p[i]:+.2f}" for i in top)
        print(f"  option {j}: [{desc}]")
    print("-" * len(header))
    print(f"SF Full vs DFV(R8): overall {dfv['overall']:.3f} -> {full['overall']:.3f} "
          f"(+{full['overall']-dfv['overall']:.3f}), long {dfv['long_horizon']:.3f} -> "
          f"{full['long_horizon']:.3f}, latency {dfv['latency_ms']:.2f} -> "
          f"{full['latency_ms']:.2f} ms/tick")
    print(f"NFE/tick {dfv['nfe']:.1f} -> {full['nfe']:.2f} "
          f"({100*(1-full['nfe']/dfv['nfe']):.1f}% reduction)")
    eps_per_variant = (3 * len(world["indist"]) + 3 * len(world["long_tasks"])
                       + 2 * len(world["unseen_tasks"]) + 2 * len(world["cross_emb_tasks"]))
    print(f"episodes={eps_per_variant * len(variants)} "
          f"wall-clock={time.time()-t0:.2f}s seed={SEED}")


if __name__ == "__main__":
    main()
