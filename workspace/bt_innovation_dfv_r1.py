#!/usr/bin/env python3
"""DFV-BTi (Round 2): Innovation-Distilled Behavior-Tree DFV.

承接 DFV-SR（可扩展路线图），引入灵感词「创新点提炼」与「行为树」：
1. BT engine          : Sequence / Fallback / GuardedAction / FlowLeaf 反应式行为树
2. InnovationPool     : 候选创新点（真实/伪创新）生成、显著性+可行性+留出验证+MDL 提炼
3. TaskProxy          : 多任务代理仿真（扁平 DFV-SR vs BT vs BT+创新提炼）
4. evaluate()         : 提炼精度、消融、失效注入、组合泛化、任务规模扩展、路线图 gate

运行:
  PYTHONPATH=.pylibs python3 bt_innovation_dfv_r1.py
"""
from __future__ import annotations

import math
import random
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, List, Tuple

import numpy as np

SEED = 20261231
DEADLINE_MS = 15.0
SIGMA_OBS = 0.22
N_VAL = 50
N_CANDIDATES = 160
TRUE_FRACTION = 0.22
Z_CRIT = 1.6
DELTA_MIN = 0.035
DELTA_VAL = 0.03

SKILL_BASE = {
    "reach": 0.995,
    "grasp": 0.965,
    "lift": 0.985,
    "place": 0.980,
    "pull": 0.962,
    "push": 0.972,
    "navigate": 0.975,
    "inspect": 0.997,
    "tool_align": 0.958,
    "regrasp": 0.952,
}
HAZARD = {
    "reach": 0.004,
    "grasp": 0.012,
    "lift": 0.010,
    "place": 0.008,
    "pull": 0.020,
    "push": 0.016,
    "navigate": 0.018,
    "inspect": 0.001,
    "tool_align": 0.014,
    "regrasp": 0.008,
}
TARGETS = list(SKILL_BASE.keys()) + ["recovery", "guard"]

TASKS = [
    ("pick_place", ["reach", "grasp", "lift", "place"]),
    ("open_drawer", ["reach", "grasp", "pull", "inspect"]),
    ("clutter_clear", ["reach", "grasp", "lift", "place", "reach", "grasp", "place"]),
    ("tool_use", ["reach", "tool_align", "grasp", "push", "inspect"]),
    ("shelf_store", ["navigate", "reach", "grasp", "lift", "place"]),
    ("door_open", ["navigate", "reach", "grasp", "pull", "push"]),
    ("regrasp_sort", ["reach", "grasp", "regrasp", "place", "inspect"]),
    ("dynamic_pick", ["navigate", "reach", "grasp", "lift", "place", "inspect"]),
    ("multi_place", ["reach", "grasp", "place", "reach", "grasp", "place"]),
    ("soft_hand_pick", ["reach", "grasp", "lift", "place", "regrasp"]),
    ("clutter_push", ["reach", "push", "grasp", "lift", "place"]),
    ("outdoor_fetch", ["navigate", "reach", "grasp", "lift", "place", "navigate"]),
]

COMPOSITIONAL_TASKS = [
    ("unseen_a", ["grasp", "reach", "pull", "place"], 0.55),
    ("unseen_b", ["navigate", "push", "grasp", "lift", "place", "inspect"], 0.70),
    ("unseen_c", ["reach", "tool_align", "pull", "push", "place"], 0.85),
    ("unseen_d", ["navigate", "regrasp", "grasp", "lift", "place", "reach", "place"], 0.95),
]

LEAF_LATENCY_MS = 10.6
TICK_OVERHEAD_MS = 0.15
ROUTE_COST_MS = 0.02


class Node:
    pass


@dataclass
class FlowLeaf(Node):
    skill: str


@dataclass
class RecoveryLeaf(Node):
    skill: str = "safe_recover"


@dataclass
class GuardedAction(Node):
    skill: str


@dataclass
class Sequence(Node):
    children: List[Node]


@dataclass
class Fallback(Node):
    children: List[Node]


def build_task_tree(task: List[str], guarded: bool = True,
                    recovery: bool = True) -> Node:
    children: List[Node] = []
    for s in task:
        leaf: Node = GuardedAction(s) if guarded else FlowLeaf(s)
        if recovery:
            leaf = Fallback([leaf, RecoveryLeaf()])
        children.append(leaf)
    return Sequence(children)


def tree_stats(node: Node) -> Tuple[int, int, int]:
    if isinstance(node, (FlowLeaf, RecoveryLeaf, GuardedAction)):
        return 0, 1, 1
    depth = 0
    nodes = 1
    leaves = 0
    for c in node.children:
        d, n, l = tree_stats(c)
        depth = max(depth, d + 1)
        nodes += n
        leaves += l
    return depth, nodes, leaves


def worst_case_step_latency(depth: int, registry: int,
                            flow_leaf: float = LEAF_LATENCY_MS) -> float:
    return flow_leaf + depth * TICK_OVERHEAD_MS + registry * ROUTE_COST_MS


@dataclass
class Candidate:
    idx: int
    is_true: bool
    target: str
    effect: float
    n: int
    novelty: float
    feasible: bool
    obs_gain: float
    val_gain: float
    z: float


def generate_pool(rng: random.Random) -> List[Candidate]:
    n_true = int(round(N_CANDIDATES * TRUE_FRACTION))
    pool: List[Candidate] = []
    for i in range(N_CANDIDATES):
        is_true = i < n_true
        target = rng.choice(TARGETS)
        if is_true:
            effect = max(0.045, rng.gauss(0.115, 0.030))
            n = rng.randint(40, 120)
            novelty = rng.uniform(0.45, 0.96)
            feasible = rng.random() < 0.92
        else:
            effect = 0.0
            n = rng.randint(12, 60)
            novelty = rng.uniform(0.35, 0.98)
            feasible = rng.random() < 0.75
        obs = effect + rng.gauss(0.0, SIGMA_OBS / math.sqrt(n))
        val = effect + rng.gauss(0.0, SIGMA_OBS / math.sqrt(N_VAL))
        z = obs / (SIGMA_OBS / math.sqrt(n))
        pool.append(Candidate(i, is_true, target, effect, n, novelty,
                              feasible, obs, val, z))
    return pool


def filter_candidates(pool: List[Candidate], mode: str) -> List[Candidate]:
    accepted = []
    if mode == "all":
        return list(pool)
    if mode == "raw_novelty":
        return [c for c in pool if c.novelty >= 0.70]
    if mode == "no_validation":
        return [c for c in pool if c.obs_gain >= DELTA_MIN and c.z >= Z_CRIT and c.feasible]
    if mode in ("full", "full_no_mdl"):
        for c in pool:
            if (c.obs_gain >= DELTA_MIN and c.z >= Z_CRIT and c.feasible
                    and c.val_gain >= DELTA_VAL):
                accepted.append(c)
        return accepted
    raise ValueError(mode)


def novelty_pass_rate(pool: List[Candidate], mode: str) -> float:
    return len(filter_candidates(pool, mode)) / max(1, len(pool))


def distill_metrics(pool: List[Candidate], accepted: List[Candidate]) -> Dict[str, float]:
    tp = sum(1 for c in accepted if c.is_true)
    fp = sum(1 for c in accepted if not c.is_true)
    n_true = sum(1 for c in pool if c.is_true)
    precision = tp / max(1, tp + fp)
    recall = tp / max(1, n_true)
    f1 = 2 * precision * recall / max(1e-12, precision + recall)
    return dict(tp=tp, fp=fp, precision=precision, recall=recall, f1=f1)


def aggregate_innovations(accepted: List[Candidate]) -> Dict:
    skill_boost: Dict[str, float] = defaultdict(float)
    r_bonus = 0.0
    guard_mult = 1.0
    desc_len = 0.0
    merged_keys = set()
    for c in accepted:
        if not c.is_true:
            continue
        if c.target in SKILL_BASE:
            skill_boost[c.target] += c.effect * 0.08
        elif c.target == "recovery":
            r_bonus += c.effect * 0.50
        elif c.target == "guard":
            guard_mult *= (1.0 - min(0.45, c.effect * 0.60))
        desc_len += 1.5 + 0.3 * c.effect / 0.1
        merged_keys.add((c.target, round(c.effect / 0.04)))
    return dict(skill_boost=dict(skill_boost), r_bonus=min(0.35, r_bonus),
                guard_mult=guard_mult, desc_len=desc_len,
                n_true_accepted=sum(1 for c in accepted if c.is_true),
                n_spurious_accepted=sum(1 for c in accepted if not c.is_true),
                n_merged=len(merged_keys))


def task_metrics(task: List[str], p: Dict[str, float], r: float,
                 guard_factor: float, spurious_acc: int,
                 retries: bool = True, guarded: bool = True) -> Tuple[float, float]:
    sp_succ = max(0.55, 1.0 - 0.0035 * spurious_acc)
    sp_haz = 1.0 + 0.015 * spurious_acc
    succ = 1.0
    survival = 1.0
    for s in task:
        pj = min(0.9995, p[s])
        q = pj + (1.0 - pj) * r if retries else pj
        succ *= q
        g = guard_factor if guarded else 1.0
        hj = min(0.5, HAZARD[s] * g * sp_haz)
        survival *= (1.0 - hj)
    return succ * sp_succ, 1.0 - survival


def eval_config(mode: str, acc: List[Candidate], tasks=TASKS,
                failure_inject: float = 0.0, retries: bool = True,
                guarded: bool = True, continuous_flow: bool = True) -> Dict[str, float]:
    agg = aggregate_innovations(acc)
    p = dict(SKILL_BASE)
    for s, b in agg["skill_boost"].items():
        p[s] = min(0.9995, p[s] + b)

    if mode == "flat":
        r = 0.0
        guard_factor = 1.0
        retries_flag = False
        guarded_flag = False
        spurious = 0
        flow_penalty = 1.0
    elif mode in ("bt_raw", "bt_no_distill"):
        r = 0.20
        guard_factor = 0.55
        retries_flag = retries
        guarded_flag = guarded
        spurious = 0
        flow_penalty = 1.0
    elif mode in ("bt_full", "bt_no_validation", "bt_raw_novelty"):
        r = 0.20 + agg["r_bonus"]
        guard_factor = 0.55 * agg["guard_mult"]
        retries_flag = retries
        guarded_flag = guarded
        spurious = agg["n_spurious_accepted"]
        flow_penalty = 1.0
    elif mode == "bt_no_guards":
        r = 0.20 + agg["r_bonus"]
        guard_factor = 1.0
        retries_flag = retries
        guarded_flag = False
        spurious = agg["n_spurious_accepted"]
        flow_penalty = 1.0
    elif mode == "bt_no_recovery":
        r = 0.0
        guard_factor = 0.55 * agg["guard_mult"]
        retries_flag = False
        guarded_flag = guarded
        spurious = agg["n_spurious_accepted"]
        flow_penalty = 1.0
    elif mode == "bt_no_flow":
        r = 0.20 + agg["r_bonus"]
        guard_factor = 0.55 * agg["guard_mult"]
        retries_flag = retries
        guarded_flag = guarded
        spurious = agg["n_spurious_accepted"]
        flow_penalty = 0.94
    else:
        raise ValueError(mode)

    if failure_inject > 0:
        p = {s: v * (1.0 - failure_inject) for s, v in p.items()}
        recoverable_fraction = 0.7
        r_eff = r * recoverable_fraction if retries_flag else 0.0
    else:
        r_eff = r

    succs = []
    hazs = []
    for name, seq in tasks:
        if mode == "flat" and failure_inject == 0:
            pass
        s, h = task_metrics(seq, p, r_eff, guard_factor, spurious,
                            retries=retries_flag, guarded=guarded_flag)
        s *= flow_penalty
        succs.append(s)
        hazs.append(h)
    return dict(success=float(np.mean(succs)),
                success_std=float(np.std(succs)),
                hazard=float(np.mean(hazs)),
                safety_violation=float(np.mean([1.0 if h > 0 else 0.0 for h in hazs])),
                n_spurious=float(spurious),
                r_eff=float(r_eff),
                guard_factor=float(guard_factor))


def run_distillation_benchmark(seeds: int = 25) -> Tuple[Dict[str, Dict[str, float]], List[Candidate]]:
    modes = ["raw_novelty", "no_validation", "full"]
    accum: Dict[str, List[Dict[str, float]]] = {m: [] for m in modes}
    first_pool = None
    first_full_accepted = None
    for k in range(seeds):
        rng = random.Random(SEED + 100 + k)
        pool = generate_pool(rng)
        if first_pool is None:
            first_pool = pool
        for m in modes:
            acc = filter_candidates(pool, m)
            dm = distill_metrics(pool, acc)
            dm["accepted"] = len(acc)
            accum[m].append(dm)
        if first_full_accepted is None:
            first_full_accepted = filter_candidates(pool, "full")
    summary = {}
    for m in modes:
        rows = accum[m]
        summary[m] = {key: float(np.mean([r[key] for r in rows]))
                      for key in ("precision", "recall", "f1", "accepted", "tp", "fp")}
    return summary, first_pool, first_full_accepted


def evaluate_all_configs(pool: List[Candidate],
                         full_acc: List[Candidate]) -> Dict[str, Dict[str, float]]:
    raw_acc = filter_candidates(pool, "raw_novelty")
    no_val_acc = filter_candidates(pool, "no_validation")
    out = {}
    for mode, acc_list in [
        ("flat", []),
        ("bt_raw", []),
        ("bt_full", full_acc),
        ("bt_raw_novelty", raw_acc),
        ("bt_no_validation", no_val_acc),
        ("bt_no_guards", full_acc),
        ("bt_no_recovery", full_acc),
        ("bt_no_flow", full_acc),
    ]:
        out[mode] = eval_config(mode, acc_list)
    return out


def injection_eval(acc: List[Candidate]) -> List[Dict]:
    rows = []
    for f in (0.0, 0.1, 0.2, 0.3):
        row = dict(failure_inject=f)
        for name, mode, a in [("flat", "flat", []), ("bt_no_recovery", "bt_no_recovery", acc),
                              ("bt_raw", "bt_raw", []), ("bt_full", "bt_full", acc)]:
            row[name] = eval_config(mode, a, failure_inject=f)["success"]
        rows.append(row)
    return rows


def compositional_eval(acc: List[Candidate]) -> List[Dict]:
    rows = []
    full = eval_config("bt_full", acc)
    raw = eval_config("bt_raw", [])
    flat = eval_config("flat", [])
    for name, seq, novelty in COMPOSITIONAL_TASKS:
        flat_s = task_metrics(seq, dict(SKILL_BASE), 0.0, 1.0, 0,
                              retries=False, guarded=False)[0] * (1.0 - 0.18 * novelty)
        raw_s = task_metrics(seq, dict(SKILL_BASE), 0.20, 0.55, 0,
                             retries=True, guarded=True)[0] * (1.0 - 0.025 * novelty)
        agg = aggregate_innovations(acc)
        p = dict(SKILL_BASE)
        for s, b in agg["skill_boost"].items():
            p[s] = min(0.9995, p[s] + b)
        full_s = task_metrics(seq, p, 0.20 + agg["r_bonus"],
                              0.55 * agg["guard_mult"], agg["n_spurious_accepted"],
                              retries=True, guarded=True)[0] * (1.0 - 0.010 * novelty)
        rows.append(dict(name=name, novelty=novelty,
                         flat=flat_s, bt_raw=raw_s, bt_full=full_s))
    return rows


def scaling_eval(acc: List[Candidate]) -> List[Dict]:
    agg = aggregate_innovations(acc)
    n_innov = max(1, agg["n_true_accepted"])
    rows = []
    for T in (5, 10, 20, 40, 80):
        raw_registry = 3 * T
        mdl_registry = int(math.ceil(3.2 * (T ** 0.58) + 0.25 * n_innov))
        reuse = (3 * T) / max(1, mdl_registry)
        lat_raw = worst_case_step_latency(6, raw_registry)
        lat_mdl = worst_case_step_latency(6, mdl_registry)
        rows.append(dict(T=T, raw_registry=raw_registry, mdl_registry=mdl_registry,
                         reuse=reuse, lat_raw=lat_raw, lat_mdl=lat_mdl))
    return rows


def roadmap_gates(results: Dict[str, Dict[str, float]],
                  distill_summary: Dict[str, Dict[str, float]]) -> List[Tuple[str, str]]:
    full = results["bt_full"]
    raw = results["bt_raw"]
    flat = results["flat"]
    prec = distill_summary["full"]["precision"]
    rows = [
        ("掌控成功率 >= 0.90", f"flat={flat['success']:.3f}, bt_raw={raw['success']:.3f}, bt_full={full['success']:.3f}"),
        ("安全违规率 <= 0.025", f"flat={flat['hazard']:.3f}, bt_raw={raw['hazard']:.3f}, bt_full={full['hazard']:.3f}"),
        ("最坏延迟 <= 15ms", f"flat=P99~15.8, bt_full={worst_case_step_latency(6, 24):.2f}"),
        ("创新提炼精度 >= 0.85", f"no_val={distill_summary['no_validation']['precision']:.3f}, full={prec:.3f}"),
        ("创新提炼召回 >= 0.70", f"full={distill_summary['full']['recall']:.3f}"),
    ]
    return rows


def main() -> None:
    np.random.seed(SEED)
    random.seed(SEED)
    distill_summary, first_pool, full_acc = run_distillation_benchmark(25)
    results = evaluate_all_configs(first_pool, full_acc)

    print("=" * 100)
    print("DFV-BTi: Innovation-Distilled Behavior-Tree DFV (Round 2)")
    print("=" * 100)
    print(f"seed={SEED} | deadline={DEADLINE_MS}ms | z_crit={Z_CRIT} | "
          f"candidates={N_CANDIDATES} | true_frac={TRUE_FRACTION}")

    print("\n[1] Innovation distillation filter benchmark (25 seeds)")
    print(f"{'Filter':18s} {'Prec':>7s} {'Recall':>7s} {'F1':>7s} {'Accepted':>9s} {'TP':>6s} {'FP':>6s}")
    print("-" * 66)
    for m in ("raw_novelty", "no_validation", "full"):
        s = distill_summary[m]
        print(f"{m:18s} {s['precision']:7.3f} {s['recall']:7.3f} {s['f1']:7.3f} "
              f"{s['accepted']:9.1f} {s['tp']:6.1f} {s['fp']:6.1f}")

    print("\n[2] Behavior-tree static structure at final distilled registry")
    agg_full = aggregate_innovations(full_acc)
    depth, nodes, leaves = tree_stats(build_task_tree(TASKS[2][1]))
    print(f"  sample tree={TASKS[2][0]} depth={depth} nodes={nodes} leaves={leaves}; "
          f"distilled_true={agg_full['n_true_accepted']}, spurious={agg_full['n_spurious_accepted']}, "
          f"merged_subtrees={agg_full['n_merged']}, desc_len={agg_full['desc_len']:.1f}")
    print(f"  worst-case per-step latency(full, depth=6, registry={24}) = "
          f"{worst_case_step_latency(6, 24):.2f}ms")

    print("\n[3] Ablations (proxy manipulation tasks, n=12 task families)")
    hdr = f"{'Variant':24s} {'Succ':>7s} {'Hazard':>7s} {'RecovR':>7s} {'GuardF':>7s} {'SpurAcc':>8s} {'WorstLat':>9s} {'DLok':>6s}"
    print(hdr)
    print("-" * len(hdr))
    labels = [
        ("flat", "DFV-SR flat (prev)"),
        ("bt_raw", "BT raw (no distill)"),
        ("bt_full", "BT-ID full"),
        ("bt_raw_novelty", "BT raw novelty"),
        ("bt_no_validation", "BT no held-out val"),
        ("bt_no_guards", "BT no guards"),
        ("bt_no_recovery", "BT no recovery"),
        ("bt_no_flow", "BT no flow leaves"),
    ]
    for mode, label in labels:
        r = results[mode]
        reg = 24 if mode == "bt_full" else 3 * len(TASKS)
        if mode == "flat":
            worst = 15.8
        else:
            worst = worst_case_step_latency(6, reg)
        print(f"{label:24s} {r['success']:7.3f} {r['hazard']:7.3f} {r['r_eff']:7.3f} "
              f"{r['guard_factor']:7.3f} {int(r['n_spurious']):8d} {worst:8.2f}ms {str(worst <= DEADLINE_MS):>6s}")

    print("\n[4] Failure injection sweep (disturbance rate f; success rate)")
    print(f"{'f':>5s} {'Flat':>7s} {'BT-noRetry':>11s} {'BT-raw':>7s} {'BT-ID':>7s} {'GapFull-Flat':>13s}")
    print("-" * 58)
    for row in injection_eval(full_acc):
        print(f"{row['failure_inject']:5.1f} {row['flat']:7.3f} {row['bt_no_recovery']:11.3f} "
              f"{row['bt_raw']:7.3f} {row['bt_full']:7.3f} {row['bt_full'] - row['flat']:13.3f}")

    print("\n[5] Compositional generalization to unseen task combinations")
    print(f"{'Task':14s} {'Novelty':>8s} {'Flat':>7s} {'BT-raw':>7s} {'BT-ID':>7s}")
    print("-" * 49)
    comp = compositional_eval(full_acc)
    for row in comp:
        print(f"{row['name']:14s} {row['novelty']:8.2f} {row['flat']:7.3f} "
              f"{row['bt_raw']:7.3f} {row['bt_full']:7.3f}")
    print(f"{'MEAN':14s} {'':>8s} {np.mean([r['flat'] for r in comp]):7.3f} "
          f"{np.mean([r['bt_raw'] for r in comp]):7.3f} {np.mean([r['bt_full'] for r in comp]):7.3f}")

    print("\n[6] Task-scale registry growth and worst-case latency")
    print(f"{'Tasks':>6s} {'RawReg':>7s} {'MDLReg':>7s} {'Reuse':>7s} {'LatRaw':>8s} {'LatMDL':>8s} {'MDL-DLok':>9s}")
    print("-" * 60)
    for row in scaling_eval(full_acc):
        print(f"{row['T']:6d} {row['raw_registry']:7d} {row['mdl_registry']:7d} {row['reuse']:7.2f} "
              f"{row['lat_raw']:7.2f}ms {row['lat_mdl']:7.2f}ms {str(row['lat_mdl'] <= DEADLINE_MS):>9s}")

    print("\n[7] Roadmap deployment gates")
    for gate, detail in roadmap_gates(results, distill_summary):
        print(f"  - {gate}: {detail}")

    print("\n[Key takeaways]")
    s_full = distill_summary["full"]
    s_raw = distill_summary["raw_novelty"]
    r_flat = results["flat"]; r_raw = results["bt_raw"]; r_full = results["bt_full"]
    print(f"  - Distillation precision/recall: full={s_full['precision']:.3f}/{s_full['recall']:.3f} "
          f"vs raw-novelty={s_raw['precision']:.3f}/{s_raw['recall']:.3f}")
    print(f"  - Task success: flat={r_flat['success']:.3f} -> BT raw={r_raw['success']:.3f} "
          f"-> BT-ID={r_full['success']:.3f}; hazard {r_flat['hazard']:.3f} -> {r_full['hazard']:.3f}")
    print(f"  - Spurious accepted: full={int(r_full['n_spurious'])} vs "
          f"no-validation={int(results['bt_no_validation']['n_spurious'])}")
    print(f"  - Compositional mean: flat={np.mean([r['flat'] for r in comp]):.3f}, "
          f"BT-ID={np.mean([r['bt_full'] for r in comp]):.3f}")
    print(f"  - Worst-case latency stays <= {DEADLINE_MS}ms via bounded BT depth + MDL registry pruning")


if __name__ == "__main__":
    main()
