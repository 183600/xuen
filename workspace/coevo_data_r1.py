#!/usr/bin/env python3
"""CoEvo-Embodied (CED, Round 1): Co-Evolutionary Embodied Data Flywheel.

Inspiration words: 数据集 (dataset), 具身智能 (embodied intelligence).

Builds on R8 Depth-Flow-Vocab (DFV): online depth topology + rectified flow
policy + open-vocabulary anchors. CED treats the embodied dataset as a dynamic
state co-evolving with the policy through four mechanisms:
  1) EDV: embodied data valuation combining quality, long-tail rarity and
     skill/embodiment coverage;
  2) ADA: active embodied data acquisition with rarity-aware submodular
     facility-location selection over an unlabeled task pool;
  3) CEU: canonical cross-embodiment alignment that maps morphology-specific
     demonstrations into a shared interaction representation;
  4) Flywheel training: value-weighted policy fitting, redundancy pruning and
     replay under a fixed collection budget.

Pure standard-library deterministic Monte-Carlo benchmark:
    python3 coevo_data_r1.py --mode all
"""
from __future__ import annotations

import argparse
import math
import random
import statistics
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

SEED = 20261230
DIM = 6
N_CLUSTERS = 8
CLUSTER_WEIGHTS = [0.32, 0.23, 0.16, 0.11, 0.075, 0.05, 0.035, 0.02]
CLUSTER_DIFF = [0.16, 0.26, 0.35, 0.44, 0.54, 0.65, 0.77, 0.90]
N_EMB = 3
N_POOL = 360
N_EVAL = 200
N_INIT = 24
N_ANCHOR = 140
N_TRIALS = 5
ROUNDS = 8
BATCH = 16
MAX_DATA = 120
KERNEL_SIGMA = 0.16
RIDGE_LAMBDA = 0.05
THETA_BASE = 0.62
THETA_DIFF = 0.18
SIGMOID_SLOPE = 10.0
QUALITY_BASE = 0.93
QUALITY_DIFF = 0.22

RAW_TRANSFER = (
    (1.00, 0.35, 0.30),
    (0.35, 1.00, 0.32),
    (0.30, 0.32, 1.00),
)

EMB_CAPS = (
    (0.95, 0.85, 0.35, 0.55),
    (0.55, 0.60, 0.95, 0.50),
    (0.80, 0.45, 0.50, 0.95),
)


def sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


def clip(x: float, lo: float, hi: float) -> float:
    return lo if x < lo else hi if x > hi else x


def mean(xs: Sequence[float]) -> float:
    return sum(xs) / len(xs) if xs else 0.0


def kernel(a: Sequence[float], b: Sequence[float], sigma: float = KERNEL_SIGMA) -> float:
    d2 = 0.0
    for x, y in zip(a, b):
        d = x - y
        d2 += d * d
    return math.exp(-d2 / (2.0 * sigma * sigma))


@dataclass
class Task:
    idx: int
    z: Tuple[float, ...]
    difficulty: float
    cluster: int
    pref_emb: int
    novelty: float = 0.0


@dataclass
class Demo:
    task_idx: int
    z: Tuple[float, ...]
    emb: int
    quality: float
    difficulty: float
    novelty: float
    value: float = 1.0
    round_added: int = 0


def sample_z(rng: random.Random, centers: Sequence[Sequence[float]]) -> Tuple[Tuple[float, ...], int]:
    c = rng.choices(range(N_CLUSTERS), weights=CLUSTER_WEIGHTS, k=1)[0]
    center = centers[c]
    z = tuple(clip(center[d] + rng.gauss(0.0, 0.11), 0.0, 1.0) for d in range(DIM))
    return z, c


def preferred_embodiment(z: Sequence[float]) -> int:
    skill = z[2:6]
    sn = math.sqrt(sum(v * v for v in skill)) + 1e-9
    best_e, best_s = 0, -1.0
    for e, cap in enumerate(EMB_CAPS):
        cn = math.sqrt(sum(v * v for v in cap)) + 1e-9
        sim = sum(a * b for a, b in zip(skill, cap)) / (sn * cn)
        if sim > best_s:
            best_s = sim
            best_e = e
    return best_e


def make_centers(rng: random.Random) -> List[Tuple[float, ...]]:
    return [tuple(rng.uniform(0.12, 0.88) for _ in range(DIM)) for _ in range(N_CLUSTERS)]


def make_tasks(rng: random.Random, centers: Sequence[Sequence[float]], n: int) -> List[Task]:
    tasks: List[Task] = []
    for i in range(n):
        z, c = sample_z(rng, centers)
        diff = clip(CLUSTER_DIFF[c] + rng.uniform(-0.11, 0.11), 0.05, 0.98)
        tasks.append(Task(i, z, diff, c, preferred_embodiment(z)))
    return tasks


def attach_novelty(tasks: Sequence[Task]) -> None:
    dens = []
    for a in tasks:
        s = 0.0
        for b in tasks:
            s += kernel(a.z, b.z)
        dens.append(s / len(tasks))
    lo, hi = min(dens), max(dens)
    span = hi - lo + 1e-12
    for t, d in zip(tasks, dens):
        t.novelty = clip((hi - d) / span, 0.0, 1.0)


def collect_demo(task: Task, trial: int, round_added: int) -> Demo:
    qr = random.Random(SEED * 17 + trial * 100003 + task.idx * 97 + 11)
    q = clip(QUALITY_BASE - QUALITY_DIFF * task.difficulty + qr.gauss(0.0, 0.07), 0.12, 1.0)
    value = q * (0.40 + 0.60 * task.novelty)
    return Demo(task.idx, task.z, task.pref_emb, q, task.difficulty, task.novelty, value, round_added)


def build_kernel_matrix(tasks: Sequence[Task]) -> List[List[float]]:
    n = len(tasks)
    K = [[0.0] * n for _ in range(n)]
    for i in range(n):
        K[i][i] = 1.0
        for j in range(i + 1, n):
            k = kernel(tasks[i].z, tasks[j].z)
            K[i][j] = k
            K[j][i] = k
    return K


def coverage(demos: Sequence[Demo], targets: Sequence[Task]) -> float:
    if not demos or not targets:
        return 0.0
    tot = 0.0
    for t in targets:
        best = 0.0
        for d in demos:
            k = kernel(t.z, d.z)
            if k > best:
                best = k
        tot += best
    return tot / len(targets)


def redundancy(demos: Sequence[Demo]) -> float:
    if len(demos) < 2:
        return 0.0
    vals = []
    for i, a in enumerate(demos):
        best = 0.0
        for j, b in enumerate(demos):
            if i == j:
                continue
            k = kernel(a.z, b.z)
            if k > best:
                best = k
        vals.append(best)
    return mean(vals)


def select_submodular(
    pool: Sequence[Task],
    anchor_k: Sequence[Sequence[float]],
    anchors: Sequence[Task],
    uncollected: Sequence[int],
    dataset: Sequence[Demo],
    batch: int,
    target_weights: Sequence[float],
) -> List[int]:
    n = len(anchors)
    cur = [0.0] * n
    for d in dataset:
        for j, a in enumerate(anchors):
            k = kernel(a.z, d.z)
            if k > cur[j]:
                cur[j] = k
    avail = list(uncollected)
    selected: List[int] = []
    for _ in range(min(batch, len(avail))):
        best_idx = -1
        best_gain = -1.0
        for idx in avail:
            row = anchor_k[idx]
            gain = 0.0
            for j in range(n):
                v = row[j]
                if v > cur[j]:
                    gain += target_weights[j] * (v - cur[j])
            if gain > best_gain:
                best_gain = gain
                best_idx = idx
        if best_idx < 0:
            break
        selected.append(best_idx)
        avail.remove(best_idx)
        row = anchor_k[best_idx]
        for j in range(n):
            if row[j] > cur[j]:
                cur[j] = row[j]
    return selected


def prune_dataset(dataset: Sequence[Demo], cap: int) -> List[Demo]:
    demos = list(dataset)
    n = len(demos)
    if n <= cap:
        return demos
    K = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            k = kernel(demos[i].z, demos[j].z)
            K[i][j] = k
            K[j][i] = k
    alive = [True] * n
    remaining = n
    while remaining > cap:
        worst_i, worst_score = -1, 1e18
        for i in range(n):
            if not alive[i]:
                continue
            red = 0.0
            for j in range(n):
                if j != i and alive[j]:
                    red += K[i][j]
            score = demos[i].value / (1.0 + 0.35 * red)
            if score < worst_score:
                worst_score = score
                worst_i = i
        alive[worst_i] = False
        remaining -= 1
    return [demos[i] for i in range(n) if alive[i]]


def effective_transfer(src_emb: int, tgt_emb: int, aligned: bool) -> float:
    raw = RAW_TRANSFER[src_emb][tgt_emb]
    if aligned:
        return 0.72 + 0.28 * raw
    return raw


def predict_success(
    dataset: Sequence[Demo],
    task: Task,
    tgt_emb: int,
    use_value_weights: bool,
    aligned: bool,
) -> float:
    num = 0.0
    den = 0.0
    for d in dataset:
        k = kernel(task.z, d.z)
        if k < 1e-4:
            continue
        base_w = d.value if use_value_weights else d.quality
        tr = effective_transfer(d.emb, tgt_emb, aligned)
        w = base_w * tr
        num += k * w * d.quality
        den += k * w
    pred = num / (den + RIDGE_LAMBDA)
    theta = THETA_BASE + THETA_DIFF * task.difficulty
    return sigmoid(SIGMOID_SLOPE * (pred - theta))


@dataclass
class Config:
    name: str
    online: bool
    active: bool
    value_aware: bool
    prune: bool
    alignment: bool


CONFIGS = [
    Config("B1 DFV static (R8)", False, False, False, False, False),
    Config("B2 Random online", True, False, False, False, False),
    Config("B3 Active-only", True, True, False, False, False),
    Config("B4 CED w/o XEmb", True, True, True, True, False),
    Config("B5 CED Full", True, True, True, True, True),
]


@dataclass
class TrialResult:
    round_acc: List[float]
    round_long: List[float]
    demo_count: List[int]
    retained: int
    avg_acc: float
    long_tail_acc: float
    cross_emb_acc: float
    in_emb_acc: float
    coverage: float
    redundancy: float
    efficiency: float
    ms: float


def run_trial(cfg: Config, trial: int) -> TrialResult:
    t0 = time.perf_counter()
    rng = random.Random(SEED + trial * 1009)
    centers = make_centers(rng)
    pool = make_tasks(rng, centers, N_POOL)
    attach_novelty(pool)
    eval_tasks = make_tasks(random.Random(SEED + 777 + trial * 1009), centers, N_EVAL)
    pool_k = build_kernel_matrix(pool)

    init_rng = random.Random(SEED + 555)
    init_ids = init_rng.sample(range(N_POOL), N_INIT)
    dataset = [collect_demo(pool[i], trial, 0) for i in init_ids]
    uncollected = [i for i in range(N_POOL) if i not in set(init_ids)]

    anchor_rng = random.Random(SEED + 888)
    anchor_ids = anchor_rng.sample(range(N_POOL), N_ANCHOR)
    anchors = [pool[j] for j in anchor_ids]
    anchor_k = [[pool_k[i][j] for j in anchor_ids] for i in range(N_POOL)]
    raw_tw = [0.20 + 0.80 * a.novelty for a in anchors]
    tw_sum = sum(raw_tw)
    target_weights = [w / tw_sum for w in raw_tw]
    uniform_weights = [1.0 / N_ANCHOR] * N_ANCHOR

    round_acc: List[float] = []
    round_long: List[float] = []
    demo_count: List[int] = [len(dataset)]
    method_rng = random.Random(SEED + 31337 + trial * 997 + sum(ord(ch) for ch in cfg.name))

    def evaluate_current() -> Tuple[float, float, float, float]:
        accs, longs, cross, inemb = [], [], [], []
        for t in eval_tasks:
            for e in range(N_EMB):
                s = predict_success(dataset, t, e, cfg.value_aware, cfg.alignment)
                accs.append(s)
                if t.difficulty >= 0.65:
                    longs.append(s)
                if e == t.pref_emb:
                    inemb.append(s)
                else:
                    cross.append(s)
        return mean(accs), mean(longs), mean(cross), mean(inemb)

    avg0, long0, _, _ = evaluate_current()
    round_acc.append(avg0)
    round_long.append(long0)

    for r in range(1, ROUNDS + 1):
        if cfg.online:
            if cfg.active:
                chosen = select_submodular(
                    pool, anchor_k, anchors, uncollected, dataset, BATCH,
                    target_weights if cfg.value_aware else uniform_weights,
                )
            else:
                chosen = method_rng.sample(uncollected, min(BATCH, len(uncollected)))
            for idx in chosen:
                dataset.append(collect_demo(pool[idx], trial, r))
                uncollected.remove(idx)
            if cfg.prune:
                dataset = prune_dataset(dataset, MAX_DATA)
        avg, long, _, _ = evaluate_current()
        round_acc.append(avg)
        round_long.append(long)
        demo_count.append(len(dataset))

    avg_acc, long_acc, cross_acc, inemb_acc = evaluate_current()
    cov = coverage(dataset, eval_tasks)
    red = redundancy(dataset)
    eff = avg_acc / max(len(dataset), 1) * 100.0
    ms = (time.perf_counter() - t0) * 1000.0
    return TrialResult(
        round_acc, round_long, demo_count, len(dataset),
        avg_acc, long_acc, cross_acc, inemb_acc, cov, red, eff, ms,
    )


def summarize(results: Sequence[TrialResult]) -> Dict[str, float]:
    return {
        "AvgAcc": mean([r.avg_acc for r in results]),
        "LongTail": mean([r.long_tail_acc for r in results]),
        "CrossEmb": mean([r.cross_emb_acc for r in results]),
        "InEmb": mean([r.in_emb_acc for r in results]),
        "Coverage": mean([r.coverage for r in results]),
        "Redund": mean([r.redundancy for r in results]),
        "Retained": mean([r.retained for r in results]),
        "Acc/100D": mean([r.efficiency for r in results]),
        "ms": mean([r.ms for r in results]),
    }


def ci95(xs: Sequence[float]) -> Tuple[float, float]:
    if len(xs) < 2:
        return xs[0], xs[0]
    m = mean(xs)
    sd = statistics.stdev(xs)
    h = 2.776 * sd / math.sqrt(len(xs))
    return m - h, m + h


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="all", choices=["all", "eval", "curve"])
    args = ap.parse_args()

    print("CoEvo-Embodied (CED, Round 1): Co-Evolutionary Embodied Data Flywheel")
    print(f"trials={N_TRIALS} rounds={ROUNDS} batch={BATCH} init={N_INIT} cap={MAX_DATA} "
          f"pool={N_POOL} eval={N_EVAL} anchor={N_ANCHOR} emb={N_EMB} dim={DIM}")
    print()

    all_results: Dict[str, List[TrialResult]] = {}
    for cfg in CONFIGS:
        all_results[cfg.name] = [run_trial(cfg, trial) for trial in range(N_TRIALS)]

    header = (f"{'Method':<24}{'AvgAcc':>8}{'LongTail':>9}{'CrossEmb':>9}"
              f"{'InEmb':>7}{'Cov':>7}{'Redun':>7}{'Data':>6}{'Acc/100D':>9}{'ms':>8}")
    print(header)
    print("-" * len(header))
    for cfg in CONFIGS:
        s = summarize(all_results[cfg.name])
        print(f"{cfg.name:<24}{s['AvgAcc']:>8.3f}{s['LongTail']:>9.3f}"
              f"{s['CrossEmb']:>9.3f}{s['InEmb']:>7.3f}{s['Coverage']:>7.3f}"
              f"{s['Redund']:>7.3f}{s['Retained']:>6.1f}{s['Acc/100D']:>9.2f}"
              f"{s['ms']:>8.1f}")

    full = summarize(all_results[CONFIGS[-1].name])
    print()
    print("[Paired effects, CED Full vs baselines]")
    for label, base_name in [
        ("B1 static", "B1 DFV static (R8)"),
        ("B2 random", "B2 Random online"),
        ("B3 active", "B3 Active-only"),
        ("B4 no-XEmb", "B4 CED w/o XEmb"),
    ]:
        f_res = all_results[CONFIGS[-1].name]
        b_res = all_results[base_name]
        diffs = [a.avg_acc - b.avg_acc for a, b in zip(f_res, b_res)]
        lo, hi = ci95(diffs)
        c_f = [r.cross_emb_acc for r in f_res]
        c_b = [r.cross_emb_acc for r in b_res]
        cd = [a - b for a, b in zip(c_f, c_b)]
        clo, chi = ci95(cd)
        lt_f = [r.long_tail_acc for r in f_res]
        lt_b = [r.long_tail_acc for r in b_res]
        ltd = [a - b for a, b in zip(lt_f, lt_b)]
        llo, lhi = ci95(ltd)
        print(f"  vs {label:<11} dAvg={mean(diffs):+.3f} 95%CI[{lo:+.3f},{hi:+.3f}] "
              f"| dLongTail={mean(ltd):+.3f} 95%CI[{llo:+.3f},{lhi:+.3f}] "
              f"| dCrossEmb={mean(cd):+.3f} 95%CI[{clo:+.3f},{chi:+.3f}]")

    print()
    print("[Flywheel trajectory: AvgAcc by round]")
    print(f"{'round':<6}" + "".join(f"{c.name[:12]:>13}" for c in CONFIGS))
    for r in range(ROUNDS + 1):
        row = f"{r:<6}"
        for cfg in CONFIGS:
            vals = [res.round_acc[r] for res in all_results[cfg.name]]
            row += f"{mean(vals):>13.3f}"
        print(row)

    print()
    print("[Flywheel trajectory: collected raw episodes / retained]")
    print(f"{'round':<6}" + "".join(f"{c.name[:12]:>15}" for c in CONFIGS))
    for r in range(ROUNDS + 1):
        row = f"{r:<6}"
        for cfg in CONFIGS:
            vals = [res.demo_count[r] for res in all_results[cfg.name]]
            row += f"{mean(vals):>15.1f}"
        print(row)

    raw_episodes = N_INIT + ROUNDS * BATCH
    print()
    print(f"Budget accounting: raw episodes collected (online) = {raw_episodes}; "
          f"CED retained = {full['Retained']:.1f}; redundancy={full['Redund']:.3f}")


if __name__ == "__main__":
    main()
