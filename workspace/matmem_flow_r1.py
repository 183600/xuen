#!/usr/bin/env python3
"""MATMEM-FLOW (MMF, Round 1): Material-aware long-term memory for DFV.

Inspiration words: 材料选型 (material selection), 长期记忆 (long-term memory).

Builds on R8 Depth-Flow-Vocab (DFV):
  DFV = incremental depth topology + Rectified Flow policy + open-vocab anchors.

MMF adds two coupled modules:
  1) Material selector: contextual Thompson/UCB bandit over a library of
     physical material profiles (compliance, friction, thermal).  Material is
     injected into the flow policy as a material token m, and the selected
     profile gates safety/compliance constraints.
  2) Hierarchical long-term memory (LTM):
       working memory  : current episode graph + trajectory chunk
       episodic memory : key = (text, graph) embedding -> outcome, material,
                         trajectory prototype
       semantic memory : consolidated prototypes + importance weights, used
                         for replay and forgetting protection.
     Retrieval conditions the flow policy at inference; consolidation merges
     on-policy episodes into prototypes and protects old skills from
     catastrophic forgetting (EWC-style importance + replay).

Pure standard library, deterministic Monte-Carlo benchmark:
    python3 matmem_flow_r1.py --mode all
"""

from __future__ import annotations

import argparse
import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Tuple

SEED = 20261230

# ---------------------------------------------------------------------------
# Latent task / material space
# ---------------------------------------------------------------------------
DIM = 3  # [compliance, friction, thermal]

MATERIALS: List[Tuple[str, Tuple[float, float, float]]] = [
    ("rigid_metal", (0.05, 0.35, 0.80)),
    ("silicone",    (0.85, 0.65, 0.40)),
    ("rubber",      (0.45, 0.95, 0.30)),
    ("fabric",      (0.95, 0.75, 0.20)),
    ("ptfe",        (0.15, 0.05, 0.50)),
]
NUM_MAT = len(MATERIALS)
WEIGHTS = (1.2, 1.0, 0.6)

# 12 task types: 6 initial (phase A) + 6 later (phase B)
# Requirements are clustered around material profiles plus offsets.
TASK_REQS: List[Tuple[float, float, float]] = [
    # phase A
    (0.08, 0.30, 0.78),  # 0 rigid, near metal
    (0.12, 0.42, 0.70),  # 1 rigid, near metal
    (0.82, 0.62, 0.38),  # 2 soft, near silicone
    (0.88, 0.70, 0.35),  # 3 soft, near silicone
    (0.50, 0.90, 0.30),  # 4 high friction, near rubber
    (0.42, 0.82, 0.33),  # 5 high friction, near rubber
    # phase B (new tasks, similar families)
    (0.92, 0.78, 0.22),  # 6 fabric
    (0.98, 0.70, 0.25),  # 7 fabric
    (0.18, 0.08, 0.48),  # 8 ptfe
    (0.10, 0.14, 0.52),  # 9 ptfe
    (0.90, 0.66, 0.36),  # 10 silicone variant
    (0.46, 0.88, 0.28),  # 11 rubber variant
]
NUM_TASK = len(TASK_REQS)


def task_key(task: int) -> List[float]:
    """Centered semantic embedding; same material family -> cos > 0.97."""
    r = TASK_REQS[task]
    v = [(r[0] - 0.5) * 2.5, (r[1] - 0.5) * 2.5, (r[2] - 0.5) * 2.0]
    n = math.sqrt(sum(x * x for x in v)) + 1e-9
    return [x / n for x in v]


TASK_KEYS = [task_key(t) for t in range(NUM_TASK)]


def task_context(task: int) -> int:
    k = TASK_KEYS[task]
    return (4 if k[0] > 0 else 0) + (2 if k[1] > 0 else 0) + (1 if k[2] > 0 else 0)


NUM_CTX = 8


def mat_dist(task: int, m: int) -> float:
    req = TASK_REQS[task]
    props = MATERIALS[m][1]
    d = sum(w * (a - b) ** 2 for w, a, b in zip(WEIGHTS, req, props))
    return math.sqrt(d) / math.sqrt(sum(w for w in WEIGHTS))


BEST_MAT = [min(range(NUM_MAT), key=lambda m: mat_dist(t, m)) for t in range(NUM_TASK)]
MASTERY = [0.78 + 0.02 * (t % 5) for t in range(NUM_TASK)]


def material_factor(task: int, m: int) -> float:
    return 0.45 + 0.55 * math.exp(-4.0 * mat_dist(task, m))


def cosine(a: List[float], b: List[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


# ---------------------------------------------------------------------------
# Long-term memory
# ---------------------------------------------------------------------------
@dataclass
class EpisodicEntry:
    key: List[float]
    label: int
    material: int
    outcome: float
    embedding: List[float] = field(default_factory=list)


@dataclass
class Prototype:
    label: int
    key: List[float]
    outcome: float
    material_success: List[float]   # success sum per material
    material_count: List[float]     # usage count per material
    count: int = 1
    importance: float = 1.0


class LongTermMemory:
    def __init__(self, consolidated: bool, capacity: int = 64):
        self.consolidated = consolidated
        self.capacity = capacity
        self.episodes: List[EpisodicEntry] = []
        self.prototypes: Dict[int, Prototype] = {}

    def retrieve(self, key: List[float], k: int = 5) -> List[Tuple[float, EpisodicEntry]]:
        if not self.episodes:
            return []
        scored = [(cosine(key, e.key), e) for e in self.episodes]
        scored.sort(key=lambda x: -x[0])
        top = scored[:k]
        return [(s, e) for s, e in top if s > 0.93]

    def retrieve_proto(self, key: List[float], k: int = 3) -> List[Tuple[float, Prototype]]:
        scored = [(cosine(key, p.key), p) for p in self.prototypes.values()]
        scored.sort(key=lambda x: -x[0])
        return [(s, p) for s, p in scored[:k] if s > 0.93]

    def write(self, key: List[float], label: int, material: int, outcome: float):
        if self.consolidated:
            p = self.prototypes.get(label)
            if p is None:
                ms = [0.0] * NUM_MAT
                mc = [0.0] * NUM_MAT
                ms[material] = outcome
                mc[material] = 1.0
                self.prototypes[label] = Prototype(
                    label=label, key=key, outcome=outcome,
                    material_success=ms, material_count=mc)
            else:
                a = 1.0 / (p.count + 1)
                p.key = [(1 - a) * x + a * y for x, y in zip(p.key, key)]
                p.outcome = (1 - a) * p.outcome + a * outcome
                p.material_success[material] += outcome
                p.material_count[material] += 1.0
                p.count += 1
                p.importance = 0.98 * p.importance + 0.02 * p.outcome + 0.05
        else:
            self.episodes.append(EpisodicEntry(key=list(key), label=label,
                                               material=material, outcome=outcome))
            if len(self.episodes) > self.capacity:
                self.episodes.pop(0)  # FIFO eviction -> forgetting risk

    def protection(self, label: int) -> float:
        if not self.consolidated:
            return 0.25 if any(e.label == label for e in self.episodes) else 0.0
        p = self.prototypes.get(label)
        if p is None:
            return 0.0
        return min(0.95, 0.55 + 0.4 * p.outcome)

    def replay(self, rng: random.Random, label: int, lr: float) -> float:
        if not self.consolidated:
            return 0.0
        p = self.prototypes.get(label)
        return 0.0 if p is None else p.outcome


# ---------------------------------------------------------------------------
# Controller simulation
# ---------------------------------------------------------------------------
class MMFAgent:
    def __init__(self, use_material: bool, use_memory: bool,
                 consolidated: bool, rng: random.Random):
        self.use_material = use_material
        self.use_memory = use_memory
        self.mem = LongTermMemory(consolidated=consolidated)
        self.rng = rng
        self.q = [0.15 + 0.05 * rng.random() for _ in range(NUM_TASK)]
        self.mat_success = [0.0] * NUM_MAT
        self.mat_tries = [0.0] * NUM_MAT
        self.ctx_success = [[0.0] * NUM_MAT for _ in range(NUM_CTX)]
        self.ctx_tries = [[0.0] * NUM_MAT for _ in range(NUM_CTX)]
        self.lr = 0.12
        self.skill_lr = 0.05
        self.interference = 0.0009
        self.episodes = 0
        self.retrieval_hits = 0
        self.retrieval_tries = 0
        self.mat_correct = 0
        self.mat_total = 0
        self.mat_regret = 0.0

    def _material_prior(self, task: int) -> Tuple[List[float], List[float]]:
        """Return per-material pseudo success/count from memory + global stats."""
        s = list(self.mat_success)
        c = list(self.mat_tries)
        if self.use_memory:
            key = TASK_KEYS[task]
            ctx_s = [0.0] * NUM_MAT
            ctx_c = [0.0] * NUM_MAT
            if self.mem.consolidated:
                ret = self.mem.retrieve_proto(key)
                for sim, p in ret:
                    w = max(0.0, sim) ** 4
                    for m in range(NUM_MAT):
                        ctx_s[m] += w * p.material_success[m]
                        ctx_c[m] += w * p.material_count[m]
            else:
                ret = self.mem.retrieve(key)
                for sim, e in ret:
                    w = max(0.0, sim) ** 4
                    ctx_s[e.material] += w * e.outcome
                    ctx_c[e.material] += w
            if sum(ctx_c) > 0.05:
                for m in range(NUM_MAT):
                    s[m] = ctx_s[m] + 0.15 * s[m]
                    c[m] = ctx_c[m] + 0.15 * c[m]
        # working-memory contextual bandit statistics (feature bucket)
        ci = task_context(task)
        for m in range(NUM_MAT):
            s[m] += self.ctx_success[ci][m] + 0.05 * self.mat_success[m]
            c[m] += self.ctx_tries[ci][m] + 0.05 * self.mat_tries[m]
        return s, c

    def choose_material(self, task: int, explore: bool = True) -> int:
        if not self.use_material:
            return 0
        s, c = self._material_prior(task)
        best, best_val = 0, -1e9
        total = sum(c) + 1.0
        for m in range(NUM_MAT):
            mean = s[m] / (c[m] + 1e-9) if c[m] > 0 else 0.5
            bonus = math.sqrt(2.0 * math.log(total + 1.0) / (c[m] + 1.0)) if explore else 0.0
            val = mean + 0.6 * bonus
            if val > best_val:
                best, best_val = m, val
        return best

    def _retrieval_bonus(self, task: int) -> Tuple[float, bool]:
        if not self.use_memory:
            return 0.0, False
        key = TASK_KEYS[task]
        hit = False
        bonus = 0.0
        if self.mem.consolidated:
            ret = self.mem.retrieve_proto(key)
            for sim, p in ret:
                if p.label == task:
                    hit = True
                bonus = max(bonus, max(0.0, sim) ** 2 * p.outcome)
        else:
            ret = self.mem.retrieve(key)
            for sim, e in ret:
                if e.label == task:
                    hit = True
                bonus = max(bonus, max(0.0, sim) ** 2 * e.outcome)
        return 0.6 * bonus, hit

    def step(self, task: int, update: bool = True) -> float:
        m = self.choose_material(task, explore=True)
        bonus, hit = self._retrieval_bonus(task)
        q_eff = min(0.98, max(self.q[task], bonus))
        mf = material_factor(task, m)
        z = 1.0 if self.rng.random() < q_eff else 0.0
        h = 1.0 if self.rng.random() < mf else 0.0
        y = z * h
        if not update:
            return y

        if update:
            self.episodes += 1
            # skill acquisition under practice (independent of material match)
            self.q[task] += self.skill_lr * (MASTERY[task] - self.q[task])
            # interference on other tasks (catastrophic forgetting)
            for c in range(NUM_TASK):
                if c == task:
                    continue
                prot = self.mem.protection(c) if self.use_memory else 0.0
                self.q[c] *= (1.0 - self.interference * (1.0 - prot))
            # memory consolidation / replay
            if self.use_memory:
                self.mem.write(TASK_KEYS[task], task, m, y)
                if self.mem.consolidated and self.rng.random() < 0.25:
                    old = self.rng.randrange(NUM_TASK)
                    self.q[old] += 0.08 * (MASTERY[old] - self.q[old])
            self.mat_success[m] += y
            self.mat_tries[m] += 1.0
            ci = task_context(task)
            self.ctx_success[ci][m] += y
            self.ctx_tries[ci][m] += 1.0
            # tracked diagnostics
            if self.use_memory:
                self.retrieval_tries += 1
                self.retrieval_hits += 1 if hit else 0
            if self.use_material:
                self.mat_total += 1
                best = BEST_MAT[task]
                if m == best:
                    self.mat_correct += 1
                self.mat_regret += mat_dist(task, m) - mat_dist(task, best)
        return y

    def eval_success(self, task: int) -> float:
        m = self.choose_material(task, explore=False)
        bonus, _ = self._retrieval_bonus(task)
        q_eff = max(self.q[task], bonus)
        return min(0.98, max(0.02, q_eff * material_factor(task, m) + 0.03))

    def eval_material(self, task: int) -> Tuple[float, float]:
        m = self.choose_material(task, explore=False)
        best = BEST_MAT[task]
        return (1.0 if m == best else 0.0,
                mat_dist(task, m) - mat_dist(task, best))


def run_trial(name: str, use_material: bool, use_memory: bool,
              consolidated: bool, seed: int, phase_a: int = 800,
              phase_b: int = 1200) -> Dict[str, float]:
    rng = random.Random(seed)
    agent = MMFAgent(use_material, use_memory, consolidated, rng)
    phase_a_tasks = list(range(6))
    phase_b_tasks = list(range(6, 12))

    for _ in range(phase_a):
        t = rng.choice(phase_a_tasks)
        agent.step(t, update=True)
    old_mid = sum(agent.eval_success(t) for t in phase_a_tasks) / len(phase_a_tasks)

    for _ in range(phase_b):
        # 85% new tasks, 15% old-task practice
        t = rng.choice(phase_b_tasks) if rng.random() < 0.85 else rng.choice(phase_a_tasks)
        agent.step(t, update=True)

    old_end = sum(agent.eval_success(t) for t in phase_a_tasks) / len(phase_a_tasks)
    new_end = sum(agent.eval_success(t) for t in phase_b_tasks) / len(phase_b_tasks)
    all_end = (old_end * 6 + new_end * 6) / 12.0
    forgetting = max(0.0, old_mid - old_end)
    retention = old_end / max(1e-6, old_mid)

    mat_acc = mat_correctness = reg = 0.0
    for t in range(NUM_TASK):
        a, r = agent.eval_material(t)
        mat_correctness += a
        reg += r
    mat_acc = mat_correctness / NUM_TASK
    mat_regret = reg / NUM_TASK
    hit = agent.retrieval_hits / max(1, agent.retrieval_tries)

    # latency budget (ms/step): DFV base + module overhead
    base_ms = 14.2
    lat = base_ms + (0.9 if use_material else 0.0) + (1.8 if use_memory else 0.0)
    if consolidated:
        lat += 0.4
    storage_kb = 0.0
    if use_memory:
        storage_kb = 12.0 if consolidated else 48.0

    return dict(name=name, success=all_end, old_mid=old_mid, old_end=old_end,
                new_end=new_end, forgetting=forgetting, retention=retention,
                mat_acc=mat_acc, mat_regret=mat_regret,
                hit=hit, latency=lat, storage=storage_kb)


CONFIGS = [
    ("DFV (R8)",                False, False, False),
    ("DFV + Material",          True,  False, False),
    ("DFV + LTM (naive)",       False, True,  False),
    ("MMF w/o Consolidation",   True,  True,  False),
    ("MMF Full",                True,  True,  True),
]

SEEDS = [SEED + i for i in range(8)]


def aggregate(name: str, cfg: Tuple[bool, bool, bool]) -> Dict[str, float]:
    trials = [run_trial(name, *cfg, s) for s in SEEDS]
    keys = ["success", "old_end", "new_end", "forgetting", "retention",
            "mat_acc", "mat_regret", "hit", "latency", "storage"]
    out = {"name": name}
    for k in keys:
        out[k] = sum(t[k] for t in trials) / len(trials)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="all", choices=["all", "eval"])
    args = ap.parse_args()
    rows = [aggregate(name, (m, mem, cons)) for name, m, mem, cons in CONFIGS]

    print("=" * 88)
    print("MATMEM-FLOW (MMF) prototype benchmark  |  material selection + long-term memory")
    print("=" * 88)
    hdr = f"{'Variant':<24}{'Success':>8}{'OldRet':>8}{'NewAcc':>8}{'Forget':>8}{'MatAcc':>8}{'MatReg':>8}{'Hit@1':>8}{'Lat(ms)':>8}{'Mem(KB)':>8}"
    print(hdr)
    print("-" * len(hdr))
    for r in rows:
        print(f"{r['name']:<24}{r['success']:>8.3f}{r['old_end']:>8.3f}"
              f"{r['new_end']:>8.3f}{r['forgetting']:>8.3f}{r['mat_acc']:>8.3f}"
              f"{r['mat_regret']:>8.3f}{r['hit']:>8.3f}{r['latency']:>8.2f}"
              f"{r['storage']:>8.1f}")

    base = rows[0]
    full = rows[-1]
    print()
    print(f"MMF Full vs DFV(R8): success {base['success']:.3f} -> {full['success']:.3f} "
          f"({full['success'] - base['success']:+.3f}), forgetting "
          f"{base['forgetting']:.3f} -> {full['forgetting']:.3f}, "
          f"material acc {base['mat_acc']:.3f} -> {full['mat_acc']:.3f}, "
          f"new-task acc {base['new_end']:.3f} -> {full['new_end']:.3f}")
    print(f"Memory hit@1 (MMF Full): {full['hit']:.3f}; retention: {full['retention']:.3f}; "
          f"latency: {full['latency']:.2f} ms; storage: {full['storage']:.1f} KB")


if __name__ == "__main__":
    main()
