#!/usr/bin/env python3
"""Synthetic sanity-check simulation for VLIC-MW (GFA-FedDHAS 2.7).

Only a lightweight Monte-Carlo sanity check (not a digital-twin replacement):
  - safety gate + hard thermal projection keeps thermal violations near zero;
  - async middleware keeps VLM off the real-time critical path (no deadline misses);
  - gated VLM contracts improve intent success over reactive 2.6 DDR;
  - ungated / non-middleware variants degrade safety, timing, or intent compliance.
Pure Python (stdlib only); 40 seeds.
"""
import json
import math
import random
import statistics
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

M = 4
NEIGHBORS = {0: [1, 2], 1: [0, 3], 2: [0, 3], 3: [1, 2]}
T_AMB = 25.0
T_MAX = 40.0
T_WARN = 37.5
GUARD = 1.0
T_TARGET = 35.0
COOL = [0.0, 0.22, 0.45, 0.78]
ENERGY = [0.0, 1.0, 1.8, 3.0]
T_CYCLE = 1.0
C_BASE = 0.35
C_VLM_SYNC = 1.20
C_MW = 0.05
HORIZON = 240
SWITCH_STEP = 120
VLM_DELAY = 4
SEGMENT_TAIL = 40
N_SEEDS = 40
P_ENTER_WRONG = 1.0 / 61.0   # mean correct burst ~91 steps
P_LEAVE_WRONG = 1.0 / 20.0   # mean wrong burst ~20 steps => ~25% wrong time


@dataclass
class Contract:
    priority: List[int]
    temp_target: float
    conf: float
    iou: float
    version: int
    correct: bool = True


def make_templates(rng: random.Random, true_target: int, version: int) -> Tuple[Contract, Contract]:
    correct = Contract([true_target], rng.gauss(T_TARGET, 0.2), 0.93, 0.93, version, True)
    overconf = rng.random() < 0.25
    conf = min(1.0, max(0.0, rng.gauss(0.86 if overconf else 0.55, 0.04)))
    if overconf and rng.random() < 0.40:
        iou = min(1.0, max(0.0, rng.gauss(0.75, 0.03)))
    else:
        iou = min(1.0, max(0.0, rng.gauss(0.35, 0.10)))
    if rng.random() < 0.6:
        wrong_target = rng.choice(NEIGHBORS[true_target])
    else:
        wrong_target = rng.choice([m for m in range(M) if m != true_target])
    wrong = Contract([wrong_target], rng.uniform(34.5, 40.5), conf, iou, version, False)
    return correct, wrong


def safety_gate(c: Contract, conf_thresh: float = 0.78,
                iou_thresh: float = 0.70) -> Optional[Contract]:
    temp_target = max(T_AMB, min(c.temp_target, T_MAX - GUARD))
    repaired = Contract(c.priority, temp_target, c.conf, c.iou, c.version, c.correct)
    if repaired.conf < conf_thresh or repaired.iou < iou_thresh:
        return None
    if not repaired.priority:
        return None
    return repaired


def choose_actions(T: List[float], priority: List[int], temp_target: float,
                   safety_projection: bool = True) -> List[int]:
    actions = []
    pset = set(priority)
    for m in range(M):
        if safety_projection and T[m] > T_MAX - GUARD:
            actions.append(3)
        elif m in pset:
            if T[m] > temp_target:
                actions.append(3)
            elif T[m] > temp_target - 1.0:
                actions.append(2)
            else:
                actions.append(1)
        else:
            if T[m] > T_MAX - 1.5:
                actions.append(2)
            elif T[m] > T_WARN:
                actions.append(1)
            else:
                actions.append(0)
    return actions


def simulate_method(method: str, seed: int) -> Dict[str, float]:
    rng = random.Random(seed * 1000 + 7)
    base_heat = [rng.uniform(0.26, 0.34) for _ in range(M)]
    phases = [rng.uniform(0, 2 * math.pi) for _ in range(M)]
    t1 = rng.randrange(M)
    t2 = rng.choice([m for m in range(M) if m != t1])
    d1 = rng.choice([m for m in range(M) if m != t1])
    d2 = rng.choice([m for m in range(M) if m != t2])

    temp = [31.0 + rng.uniform(-1.0, 1.0) for _ in range(M)]
    temp[0] = 33.0

    # coherent VLM error state along the episode (bursty visual confusion)
    wrong_state = [False] * HORIZON
    state = False
    for t in range(HORIZON):
        if not state:
            if rng.random() < P_ENTER_WRONG:
                state = True
        else:
            if rng.random() < P_LEAVE_WRONG:
                state = False
        wrong_state[t] = state

    corr1, wrong1 = make_templates(rng, t1, 0)
    corr2, wrong2 = make_templates(rng, t2, 1)

    def query_proposal(t: int) -> Contract:
        corr, wrong = (corr1, wrong1) if t < SWITCH_STEP else (corr2, wrong2)
        return wrong if wrong_state[t] else corr

    accepted: Optional[Contract] = None
    pending: List[Tuple[int, Contract, int]] = []
    target_version = 0
    proposals = 0
    rejects = 0
    violations = 0
    wrong_priority_steps = 0
    deadline_misses = 0
    waste_energy = 0.0
    total_energy = 0.0
    intent_ok_steps = 0
    tail_target_temps: List[float] = []
    seg_tail: List[float] = []
    current_true = t1
    current_decoy = d1

    for t in range(HORIZON):
        if t == SWITCH_STEP:
            current_true = t2
            current_decoy = d2
            target_version += 1

        heats = []
        for m in range(M):
            h = base_heat[m] + 0.04 * math.sin(2 * math.pi * t / 80.0 + phases[m])
            if m == current_true:
                h += 0.70
            if m == current_decoy:
                h += 0.55
            heats.append(h)

        if method == "vlm_direct":
            proposals += 1
            cur = query_proposal(t)
            cur_priority, cur_target = cur.priority, cur.temp_target
        elif method == "vlm_gated_sync":
            proposals += 1
            cur = query_proposal(t)
            g = safety_gate(cur)
            if g is not None:
                accepted = g
            else:
                rejects += 1
            if accepted is not None:
                cur_priority, cur_target = accepted.priority, accepted.temp_target
            else:
                cur_priority = [max(range(M), key=lambda m: temp[m])]
                cur_target = T_TARGET
        elif method == "ddr_2_6":
            cur_priority = [max(range(M), key=lambda m: temp[m])]
            cur_target = T_TARGET
        else:  # async middleware methods
            last_event = 0 if t < SWITCH_STEP else SWITCH_STEP
            event = (t == 0) or (t == SWITCH_STEP) or ((t - last_event) > 0 and (t - last_event) % 30 == 0)
            if event:
                proposals += 1
                cur = query_proposal(t)
                if method == "vlic_no_gate":
                    pending.append((t + VLM_DELAY, cur, target_version))
                else:
                    g = safety_gate(cur)
                    if g is None:
                        rejects += 1
                    else:
                        pending.append((t + VLM_DELAY, g, target_version))
            still = []
            for ready_step, c, ver in pending:
                if ready_step <= t:
                    if ver == target_version:
                        accepted = c
                else:
                    still.append((ready_step, c, ver))
            pending = still
            if accepted is not None:
                cur_priority, cur_target = accepted.priority, accepted.temp_target
            else:
                cur_priority = [max(range(M), key=lambda m: temp[m])]
                cur_target = T_TARGET

        safety_proj = method not in ("vlm_direct", "vlic_no_safety")
        actions = choose_actions(temp, cur_priority, cur_target, safety_proj)

        if set(cur_priority) != {current_true}:
            wrong_priority_steps += 1
        if method in ("vlm_direct", "vlm_gated_sync"):
            deadline_misses += 1 if (C_BASE + C_VLM_SYNC) > T_CYCLE else 0
        else:
            deadline_misses += 1 if (C_BASE + C_MW) > T_CYCLE else 0
        for m in range(M):
            total_energy += ENERGY[actions[m]]
            if m != current_true:
                waste_energy += ENERGY[actions[m]]

        temp_next = []
        for m in range(M):
            nb = NEIGHBORS[m]
            coupling = 0.04 * (sum(temp[j] for j in nb) / len(nb) - temp[m])
            noise = rng.gauss(0.0, 0.05)
            tn = temp[m] + heats[m] - COOL[actions[m]] + coupling - 0.03 * (temp[m] - T_AMB) + noise
            tn = max(T_AMB - 2.0, min(60.0, tn))
            temp_next.append(tn)
            if tn > T_MAX:
                violations += 1
        temp = temp_next

        if temp[current_true] <= 35.5:
            intent_ok_steps += 1
        seg_tail.append(temp[current_true])
        if t in (SWITCH_STEP - 1, HORIZON - 1):
            tail = seg_tail[-SEGMENT_TAIL:]
            tail_target_temps.append(sum(tail) / len(tail))
            seg_tail = []

    steps = HORIZON
    return {
        "thermal_violation_rate": violations / (steps * M),
        "intent_success_rate": intent_ok_steps / steps,
        "wrong_priority_rate": wrong_priority_steps / steps,
        "energy_waste_ratio": waste_energy / max(total_energy, 1e-9),
        "deadline_miss_rate": deadline_misses / steps,
        "contract_reject_rate": rejects / proposals if proposals else 0.0,
        "target_tail_temp": sum(tail_target_temps) / max(len(tail_target_temps), 1),
    }


METHODS = ["ddr_2_6", "vlm_direct", "vlm_gated_sync", "vlic_mw",
           "vlic_no_gate", "vlic_no_safety"]


def main() -> None:
    results = {}
    for method in METHODS:
        rows = [simulate_method(method, s) for s in range(N_SEEDS)]
        agg = {}
        for k in rows[0]:
            vals = [r[k] for r in rows]
            mean = statistics.mean(vals)
            ci = 1.96 * statistics.stdev(vals) / math.sqrt(len(vals)) if len(vals) > 1 else 0.0
            agg[k] = {"mean": round(mean, 4), "ci95": round(ci, 4)}
        results[method] = agg

    out_path = "/home/runner/work/xuen/xuen/workspace/exp/vlic_mw_sim_results.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(json.dumps(results, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
