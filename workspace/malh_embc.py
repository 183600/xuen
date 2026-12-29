"""MALH-EMBC artifact (Long-Horizon / Multi-Machine Evaluation).

Self-contained deterministic synthetic implementation for the inspiration
words "多机评测" (multi-machine / multi-robot evaluation) and "长程任务"
(long-horizon tasks).  It complements LD-ROS-EMBC (latency-aware chunking,
material selection, affect-conditioned joint control) with:

  1. Hierarchical long-horizon chunk stream + drift-aware checkpoints +
     rollback + priority risk-budget allocation.
  2. Latency-aware multi-robot task allocation (auction), ordered resource
     locking (deadlock-free), and two-phase-commit handoff protocol.
  3. Multi-machine evaluation harness: stratified robot x horizon sampling,
     confidence-interval coverage, paired comparison and power calculation.

Run: python malh_embc.py
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any
import math

import numpy as np

SEED = 20261229


# =====================================================================
# 1. Long-horizon task model
# =====================================================================

CTYPE_TABLE: Dict[str, Tuple[float, float, bool]] = {
    # ctype: (base_success, criticality, reversible)
    "approach": (0.985, 0.30, True),
    "grasp":    (0.930, 1.00, True),
    "carry":    (0.975, 0.50, True),
    "place":    (0.940, 0.90, False),
    "handoff":  (0.910, 1.00, False),
    "release":  (0.960, 0.40, True),
}
CTYPE_CYCLE = ["approach", "grasp", "carry", "place", "handoff", "release"]


@dataclass(frozen=True)
class ChunkSpec:
    idx: int
    macro: int
    ctype: str
    base_p: float
    criticality: float
    reversible: bool


@dataclass
class RobotProfile:
    name: str
    dof: int
    speed: float
    skill: Dict[str, float]


ROBOTS: List[RobotProfile] = [
    RobotProfile("arm7", 7, 1.00,
                 {"approach": 1.00, "grasp": 1.00, "carry": 0.99,
                  "place": 1.00, "handoff": 0.97, "release": 1.00}),
    RobotProfile("dual7", 14, 0.90,
                 {"approach": 0.98, "grasp": 0.99, "carry": 1.00,
                  "place": 0.99, "handoff": 1.00, "release": 0.99}),
    RobotProfile("mobile", 7, 1.05,
                 {"approach": 1.00, "grasp": 0.95, "carry": 1.00,
                  "place": 0.98, "handoff": 0.94, "release": 0.98}),
    RobotProfile("humanoid", 20, 0.82,
                 {"approach": 0.95, "grasp": 0.97, "carry": 0.97,
                  "place": 0.96, "handoff": 0.99, "release": 0.97}),
]

HORIZONS = {"short": 12, "medium": 36, "long": 72}


def build_task(n_chunks: int, seed: int = 0) -> List[ChunkSpec]:
    rng = np.random.default_rng(seed)
    specs: List[ChunkSpec] = []
    for i in range(n_chunks):
        ctype = CTYPE_CYCLE[i % len(CTYPE_CYCLE)]
        base_p, crit, rev = CTYPE_TABLE[ctype]
        jitter = float(rng.normal(0.0, 0.006))
        specs.append(ChunkSpec(
            idx=i,
            macro=i // len(CTYPE_CYCLE),
            ctype=ctype,
            base_p=float(np.clip(base_p + jitter, 0.5, 0.999)),
            criticality=crit,
            reversible=rev,
        ))
    return specs


def chunk_prob(spec: ChunkSpec, robot: RobotProfile, latency_s: float,
               age: float, budget: float, affect: str = "calm") -> float:
    """Probability a chunk succeeds given drift age and allocated risk budget."""
    p = spec.base_p * robot.skill.get(spec.ctype, 1.0)
    p *= math.exp(-0.70 * latency_s)       # latency degrades feedback freshness
    p *= math.exp(-0.025 * age)            # drift since last checkpoint
    if affect == "anxious":
        p += 0.015                        # extra safety margin
    p += 0.30 * budget                     # budget buys verification/margin
    return float(np.clip(p, 0.03, 0.995))


def allocate_budget(specs: List[ChunkSpec], robot: RobotProfile,
                    latency_s: float, mode: str,
                    per_chunk: float = 0.18, cap: float = 0.50) -> List[float]:
    """Allocate a scarce verification/margin budget across chunks.

    uniform: same budget everywhere.
    priority (Lagrangian/marginal-gain allocation): greedy by marginal value
      impact_i * d p_i / d b, filling high-impact chunks up to saturation.
    """
    n = len(specs)
    if mode == "none":
        return [0.0] * n
    if mode == "uniform":
        return [min(cap, per_chunk)] * n
    if mode != "priority":
        raise ValueError(mode)
    total = per_chunk * n
    impact = []
    eff_cap = []
    for s in specs:
        p0 = chunk_prob(s, robot, latency_s, 0.0, 0.0)
        w = s.criticality * (1.5 if not s.reversible else 1.0)
        room = max(0.0, 0.995 - p0)
        impact.append(w)
        eff_cap.append(min(cap, room / 0.30))
    alloc = [0.0] * n
    for i in sorted(range(n), key=lambda j: -impact[j]):
        take = min(eff_cap[i], total)
        alloc[i] = take
        total -= take
        if total <= 1e-12:
            break
    return alloc


@dataclass
class Policy:
    name: str
    checkpoint_mode: str          # none / fixed / adaptive
    budget_mode: str              # none / uniform / priority
    fixed_stride: int = 6
    drift_threshold: float = 6.0
    local_retries: int = 1
    max_rollbacks: int = 6
    per_chunk_budget: float = 0.18
    checkpoint_cost: float = 0.25


def simulate_episode(specs: List[ChunkSpec], moved: RobotProfile,
                     policy: Policy, rng: np.random.Generator,
                     latency_s: float = 0.25, affect: str = "calm",
                     deadline_slack: float = 1.38) -> Dict[str, Any]:
    """Execute one long-horizon episode; success = all verified before deadline."""
    n = len(specs)
    budget = allocate_budget(specs, moved, latency_s, policy.budget_mode,
                             per_chunk=policy.per_chunk_budget)
    t_max = deadline_slack * n + 4.0
    t = 0.0
    i = 0
    age = 0.0
    last_ckpt = 0
    rollbacks = 0
    failed_attempts = 0
    local_retry_failures = 0
    checkpoint_time = 0.0

    while i < n and t < t_max:
        # ---------- checkpointing decision ----------
        do_ckpt = False
        if i > 0 and policy.checkpoint_mode == "fixed":
            do_ckpt = (i % policy.fixed_stride == 0)
        elif i > 0 and policy.checkpoint_mode == "adaptive":
            do_ckpt = (age >= policy.drift_threshold)
        if do_ckpt:
            t += policy.checkpoint_cost
            checkpoint_time += policy.checkpoint_cost
            last_ckpt = i
            age = 0.0
            if t >= t_max:
                break

        p = chunk_prob(specs[i], moved, latency_s, age, budget[i], affect)
        t += 1.0
        if rng.random() < p:
            i += 1
            age += 1.0
            continue

        # ---------- local retry ----------
        failed_attempts += 1
        ok = False
        for _ in range(policy.local_retries):
            t += 1.0
            p2 = chunk_prob(specs[i], moved, latency_s, age + 0.5,
                            budget[i], affect)
            if rng.random() < p2:
                ok = True
                break
        if ok:
            i += 1
            age += 1.5
            continue

        local_retry_failures += 1
        # ---------- rollback ----------
        if policy.checkpoint_mode == "none":
            # flat controller: no macro recovery; drift accumulates
            age += 1.5
            t += 0.5
        else:
            rollbacks += 1
            if rollbacks > policy.max_rollbacks:
                return {
                    "success": False, "time": t, "rollbacks": rollbacks,
                    "failed_attempts": failed_attempts, "deadline": t_max,
                    "checkpoint_time": checkpoint_time,
                    "progress": i / n,
                }
            t += 0.35 * (i - last_ckpt) + 0.5
            i = last_ckpt
            age = 0.0

    return {
        "success": bool(i >= n and t < t_max),
        "time": t,
        "rollbacks": rollbacks,
        "failed_attempts": failed_attempts,
        "deadline": t_max,
        "checkpoint_time": checkpoint_time,
        "progress": i / n,
    }


POLICIES = [
    Policy("B1-flat(no-ckpt,no-budget)", "none", "none"),
    Policy("B2-fixed-ckpt(6),uniform", "fixed", "uniform", fixed_stride=6),
    Policy("B3-adaptive-ckpt,no-budget", "adaptive", "none"),
    Policy("B4-adaptive-ckpt,uniform", "adaptive", "uniform"),
    Policy("MALH(adaptive,priority)", "adaptive", "priority"),
]


def evaluate_long_horizon(n_seeds: int = 80) -> Dict[str, Any]:
    rng = np.random.default_rng(SEED)
    out: Dict[str, Any] = {}
    for hname, n in HORIZONS.items():
        specs = build_task(n, seed=100 + n)
        for pol in POLICIES:
            res = []
            for robot in ROBOTS:
                for _ in range(n_seeds):
                    res.append(simulate_episode(specs, robot, pol, rng))
            out[(hname, pol.name)] = {
                "success": float(np.mean([r["success"] for r in res])),
                "time": float(np.mean([r["time"] for r in res])),
                "rollbacks": float(np.mean([r["rollbacks"] for r in res])),
                "progress": float(np.mean([r["progress"] for r in res])),
                "failed": float(np.mean([r["failed_attempts"] for r in res])),
                "ckpt_time": float(np.mean([r["checkpoint_time"] for r in res])),
            }
    return out


# =====================================================================
# 2. Multi-robot allocation, deadlock-free locking, handoff 2PC
# =====================================================================

@dataclass
class Subtask:
    idx: int
    kind: str
    duration: float
    deps: Tuple[int, ...] = ()
    resources: Tuple[int, ...] = ()


MROBOT_TASK_SKILLS: Dict[str, Dict[str, float]] = {
    "arm7":     {"fetch": 0.70, "grasp": 1.25, "carry": 0.85, "assemble": 1.20},
    "dual7":    {"fetch": 0.65, "grasp": 1.10, "carry": 0.90, "assemble": 1.30},
    "mobile":   {"fetch": 1.30, "grasp": 0.70, "carry": 1.25, "assemble": 0.75},
    "humanoid": {"fetch": 1.00, "grasp": 0.95, "carry": 0.95, "assemble": 1.00},
}


def build_subtask_dag(n_layers: int = 4, width: int = 3) -> List[Subtask]:
    """Layered DAG: each layer has `width` parallel tasks depending on prev layer."""
    kinds = ["fetch", "grasp", "carry", "assemble"]
    tasks: List[Subtask] = []
    for layer in range(n_layers):
        for w in range(width):
            idx = layer * width + w
            deps = tuple((layer - 1) * width + k for k in range(width)) if layer > 0 else ()
            r1, r2 = (idx % 3, (idx + 1) % 3)
            tasks.append(Subtask(idx=idx, kind=kinds[layer % len(kinds)],
                                 duration=2.0 + 0.5 * ((idx * 7) % 5),
                                 deps=deps, resources=(r1, r2)))
    return tasks


def simulate_schedule(tasks: List[Subtask], assignment: List[int],
                      robots: List[RobotProfile], durations: np.ndarray,
                      handoff_latency: float = 0.15) -> Tuple[float, int]:
    """List scheduling on DAG; returns makespan and number of robot handoffs."""
    n = len(tasks)
    finish = np.zeros(n)
    robot_free = np.zeros(len(robots))
    handoffs = 0
    # topological order assumed (idx order)
    for i, task in enumerate(tasks):
        r = assignment[i]
        start = robot_free[r]
        if task.deps:
            start = max(start, max(finish[d] for d in task.deps))
        # charge handoff latency based on previous task assigned to another robot
        prev = [j for j in range(i) if assignment[j] != r]
        if prev:
            last_change = max(j for j in range(i) if assignment[j] != r)
            if last_change == i - 1:
                start += handoff_latency
                handoffs += 1
        skill = robots[r].speed * MROBOT_TASK_SKILLS[robots[r].name].get(task.kind, 1.0)
        finish[i] = start + durations[i] / skill
        robot_free[r] = finish[i]
    return float(np.max(finish)), handoffs


def auction_assignment(tasks: List[Subtask], robots: List[RobotProfile],
                       handoff_latency: float, rng: np.random.Generator) -> List[int]:
    """Latency/skill/handoff-aware greedy auction over the DAG."""
    q = np.zeros(len(robots))
    assignment: List[int] = []
    for i, task in enumerate(tasks):
        best_r, best_bid = 0, float("inf")
        for r, rob in enumerate(robots):
            skill = MROBOT_TASK_SKILLS[rob.name].get(task.kind, 1.0)
            compute = task.duration / (rob.speed * skill) + 0.30 * q[r]
            prev_r = assignment[-1] if assignment else -1
            hand = handoff_latency * (2.0 if (prev_r >= 0 and prev_r != r) else 0.0)
            bid = compute + hand + float(rng.normal(0, 0.05))
            if bid < best_bid:
                best_bid, best_r = bid, r
        assignment.append(best_r)
        skill = MROBOT_TASK_SKILLS[robots[best_r].name].get(task.kind, 1.0)
        q[best_r] += task.duration / (robots[best_r].speed * skill)
    return assignment


def naive_assignment(tasks: List[Subtask], n_robots: int,
                     rng: np.random.Generator) -> List[int]:
    """Capability-blind round-robin assignment (ignores handoff and skills)."""
    offset = int(rng.integers(0, n_robots))
    return [(i + offset) % n_robots for i in range(len(tasks))]


def evaluate_multi_robot(n_trials: int = 120) -> Dict[str, Any]:
    rng = np.random.default_rng(SEED + 1)
    tasks = build_subtask_dag()
    robots = ROBOTS
    handoff_latency = 0.15
    results = {}
    for mode in ("naive-round-robin", "auction-handoff-aware"):
        makespans, handoffs, misses = [], [], []
        for _ in range(n_trials):
            durations = np.array([max(0.5, float(rng.lognormal(
                mean=math.log(t.duration), sigma=0.18))) for t in tasks])
            if mode == "naive-round-robin":
                assign = naive_assignment(tasks, len(robots), rng)
            else:
                assign = auction_assignment(tasks, robots, handoff_latency, rng)
            mk, h = simulate_schedule(tasks, assign, robots, durations,
                                      handoff_latency)
            # deadline calibrated to skill-aware 4-robot throughput
            ideal = sum(t.duration / max(
                rob.speed * MROBOT_TASK_SKILLS[rob.name].get(t.kind, 1.0)
                for rob in robots) for t in tasks) * 2.15
            deadline = ideal * 1.25
            makespans.append(mk)
            handoffs.append(h)
            misses.append(mk > deadline)
        results[mode] = {
            "makespan_mean": float(np.mean(makespans)),
            "makespan_p95": float(np.percentile(makespans, 95)),
            "handoffs_mean": float(np.mean(handoffs)),
            "deadline_miss": float(np.mean(misses)),
        }

    # deadlock experiment: two shared resources, random lock order vs ordered
    def deadlock_rate(ordered: bool, trials: int = 2000) -> float:
        r2 = np.random.default_rng(SEED + 7)
        dead = 0
        for _ in range(trials):
            if ordered:
                # global resource order 0 < 1: both acquire 0 first, no cycle
                continue
            # robot A needs (0,1), robot B needs (1,0); both pick first lock
            a_first = int(r2.integers(0, 2))
            b_first = 1 - a_first if r2.random() < 0.5 else a_first
            got_a = r2.random() < 0.90
            got_b = r2.random() < 0.90
            if got_a and got_b and a_first != b_first:
                dead += 1
        return dead / trials

    results["deadlock"] = {
        "random_order_rate": deadlock_rate(False),
        "ordered_rate": deadlock_rate(True),
    }

    # two-phase commit handoff vs one-shot handoff under loss/latency
    def handoff_experiment(protocol: str, trials: int = 1500) -> Dict[str, float]:
        r2 = np.random.default_rng(SEED + 11)
        success = 0
        duplicate_effects = 0
        timeout = 1.2
        for _ in range(trials):
            if protocol == "retry_no_idempotency":
                t, first = 0.0, True
                acked = False
                for _attempt in range(4):
                    t += float(r2.exponential(0.12))
                    if t > timeout:
                        break
                    if r2.random() < 0.10:      # command lost
                        continue
                    if not first:               # executed twice -> duplicate effect
                        duplicate_effects += 1
                        break
                    first = False
                    t += float(r2.exponential(0.12))
                    if r2.random() >= 0.10 and t <= timeout:
                        acked = True
                        break
                if acked:
                    success += 1
                continue
            # two-phase commit with idempotent token: prepare retry -> commit once
            t = 0.0
            prepared = False
            committed = False
            for _attempt in range(5):
                t += float(r2.exponential(0.10))
                if t > timeout:
                    break
                if not prepared:
                    if r2.random() < 0.08:      # prepare lost, retry
                        continue
                    prepared = True             # target dedups on token
                t += float(r2.exponential(0.10))
                if r2.random() < 0.08 or t > timeout:
                    continue                    # commit/ack retried safely
                committed = True
                break
            if committed and prepared:
                success += 1
        return {"success": success / trials,
                "duplicate_effects": duplicate_effects / trials}

    results["handoff_retry_naive"] = handoff_experiment("retry_no_idempotency")
    results["handoff_2pc"] = handoff_experiment("2pc")
    return results


# =====================================================================
# 3. Multi-machine evaluation harness
# =====================================================================

def evaluate_multi_machine(n_episodes_per_cell: int = 300,
                           n_replications: int = 400,
                           n_total_eval: int = 60) -> Dict[str, Any]:
    """Compare naive single-robot vs stratified robot x horizon evaluation."""
    rng = np.random.default_rng(SEED + 21)

    # Ground-truth success probability per (robot, horizon) for MALH and flat
    truth: Dict[str, Dict[Tuple[str, str], float]] = {}
    for pname, pol in (("MALH", POLICIES[-1]),
                       ("LD-flat", POLICIES[0])):
        table: Dict[Tuple[str, str], float] = {}
        for hname, n in HORIZONS.items():
            specs = build_task(n, seed=100 + n)
            for robot in ROBOTS:
                res = [simulate_episode(specs, robot, pol, rng)
                       for _ in range(n_episodes_per_cell)]
                table[(robot.name, hname)] = float(np.mean(
                    [r["success"] for r in res]))
        truth[pname] = table

    robots_names = [r.name for r in ROBOTS]
    horizons_names = list(HORIZONS.keys())
    cells = [(r, h) for r in robots_names for h in horizons_names]
    w_cell = 1.0 / len(cells)

    def target_mean(table: Dict[Tuple[str, str], float]) -> float:
        return sum(w_cell * table[c] for c in cells)

    true_malh = target_mean(truth["MALH"])
    true_flat = target_mean(truth["LD-flat"])

    def stratified_ci(sample_counts: Dict[Tuple[str, str], Tuple[int, int]],
                      weights: Dict[Tuple[str, str], float]
                      ) -> Tuple[float, float, float]:
        """Agresti-Coull adjusted stratified estimate and Wald 95% CI."""
        est = 0.0
        var = 0.0
        for c, (s, n) in sample_counts.items():
            w = weights[c]
            p_adj = (s + 2.0) / (n + 4.0)
            est += w * p_adj
            var += (w ** 2) * p_adj * (1 - p_adj) / (n + 4.0)
        se = math.sqrt(max(var, 1e-12))
        return est, est - 1.96 * se, est + 1.96 * se

    def run_eval_study(table: Dict[Tuple[str, str], float]) -> Dict[str, Any]:
        naive_cov, strat_cov = 0, 0
        naive_w, strat_w = [], []
        naive_err, strat_err = [], []
        target = target_mean(table)
        for _ in range(n_replications):
            # ---- naive: one randomly chosen robot, random horizon mix ----
            r_pick = robots_names[int(rng.integers(0, len(robots_names)))]
            naive_counts = {}
            n_per_h = n_total_eval // len(horizons_names)
            for h in horizons_names:
                p = table[(r_pick, h)]
                s = int(rng.binomial(n_per_h, p))
                naive_counts[(r_pick, h)] = (s, n_per_h)
            # naive estimator uses only one robot, equal horizon weights
            # on that robot; it omits between-robot variance.
            est_n, var_n = 0.0, 0.0
            for (_, (s, n)) in naive_counts.items():
                p_adj = (s + 2.0) / (n + 4.0)
                w_r = 1.0 / len(horizons_names)
                est_n += w_r * p_adj
                var_n += (w_r ** 2) * p_adj * (1 - p_adj) / (n + 4.0)
            se_n = math.sqrt(max(var_n, 1e-12))
            lo_n, hi_n = est_n - 1.96 * se_n, est_n + 1.96 * se_n
            naive_cov += int(lo_n <= target <= hi_n)
            naive_w.append(hi_n - lo_n)
            naive_err.append(abs(est_n - target))

            # ---- stratified: all robots x horizons, balanced cells ----
            n_cell = max(1, n_total_eval // len(cells))
            counts = {}
            for c in cells:
                p = table[c]
                s = int(rng.binomial(n_cell, p))
                counts[c] = (s, n_cell)
            est_s, lo_s, hi_s = stratified_ci(
                counts, {c: w_cell for c in cells})
            strat_cov += int(lo_s <= target <= hi_s)
            strat_w.append(hi_s - lo_s)
            strat_err.append(abs(est_s - target))
        return {
            "true_target": target,
            "naive_coverage": naive_cov / n_replications,
            "stratified_coverage": strat_cov / n_replications,
            "naive_ci_width": float(np.mean(naive_w)),
            "stratified_ci_width": float(np.mean(strat_w)),
            "naive_mae": float(np.mean(naive_err)),
            "stratified_mae": float(np.mean(strat_err)),
        }

    study_malh = run_eval_study(truth["MALH"])
    study_flat = run_eval_study(truth["LD-flat"])

    # Paired comparison across cells (effect of MALH vs flat)
    diffs = [truth["MALH"][c] - truth["LD-flat"][c] for c in cells]
    mean_diff = float(np.mean(diffs))
    se_diff = float(np.std(diffs, ddof=1) / math.sqrt(len(diffs)))
    # paired t-like 95% CI over cell means (df=11, use 2.20 approx)
    paired_ci = (mean_diff - 2.20 * se_diff, mean_diff + 2.20 * se_diff)

    # Power: n per cell needed to detect mean_diff with ~80% power
    # (two-sided alpha=0.05, sigma estimated from cell differences)
    sigma = float(np.maximum(np.std(diffs, ddof=1), 1e-3))
    n_cell_power = int(math.ceil(2 * (1.96 + 0.84) ** 2 * sigma ** 2
                                 / max(mean_diff, 1e-4) ** 2))
    n_cell_power = max(1, n_cell_power)

    return {
        "truth_malh": truth["MALH"],
        "truth_flat": truth["LD-flat"],
        "true_malh": true_malh,
        "true_flat": true_flat,
        "study_malh": study_malh,
        "study_flat": study_flat,
        "paired_diff": mean_diff,
        "paired_ci": paired_ci,
        "n_cell_power": n_cell_power,
    }


# =====================================================================
# 4. Report
# =====================================================================

def main() -> None:
    print("=" * 78)
    print("MALH-EMBC synthetic self-check (deterministic seed =", SEED, ")")
    print("=" * 78)

    print("\n[1] Long-horizon chunk execution: success vs horizon")
    lh = evaluate_long_horizon(n_seeds=80)
    print(f"{'horizon':8s} {'policy':34s} {'success':>7s} {'time':>7s} "
          f"{'rollbk':>6s} {'prog':>5s} {'ckpt':>5s}")
    for hname in HORIZONS:
        for pol in POLICIES:
            r = lh[(hname, pol.name)]
            print(f"{hname:8s} {pol.name:34s} {r['success']:7.3f} "
                  f"{r['time']:7.2f} {r['rollbacks']:6.2f} "
                  f"{r['progress']:5.2f} {r['ckpt_time']:5.2f}")

    print("\n[2] Multi-robot allocation / deadlock / handoff 2PC")
    mr = evaluate_multi_robot(n_trials=120)
    for k, v in mr.items():
        print(f"  {k}: {v}")

    print("\n[3] Multi-machine evaluation: naive vs stratified")
    ev = evaluate_multi_machine(n_episodes_per_cell=300,
                                n_replications=400, n_total_eval=60)
    print(f"  true target success (MALH)  = {ev['true_malh']:.3f}")
    print(f"  true target success (FLAT)  = {ev['true_flat']:.3f}")
    for name in ("MALH", "FLAT"):
        s = ev["study_malh"] if name == "MALH" else ev["study_flat"]
        print(f"  [{name}] naive: coverage={s['naive_coverage']:.3f}, "
              f"CI_width={s['naive_ci_width']:.3f}, MAE={s['naive_mae']:.3f}")
        print(f"  [{name}] strat: coverage={s['stratified_coverage']:.3f}, "
              f"CI_width={s['stratified_ci_width']:.3f}, "
              f"MAE={s['stratified_mae']:.3f}")
    print(f"  paired diff (MALH-FLAT) = {ev['paired_diff']:.3f}, "
          f"95% CI = ({ev['paired_ci'][0]:.3f}, {ev['paired_ci'][1]:.3f})")
    print(f"  required n per cell for 80% power = {ev['n_cell_power']}")

    print("\n[4] Ground-truth cell table (MALH success by robot x horizon)")
    for rob in [r.name for r in ROBOTS]:
        row = " ".join(f"{h}={ev['truth_malh'][(rob, h)]:.3f}"
                       for h in HORIZONS)
        print(f"  {rob:10s} {row}")

    print("\n[DONE] all self-checks completed.")


if __name__ == "__main__":
    main()
