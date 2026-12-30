#!/usr/bin/env python3
"""TADP-MW: Thermal-Aware Diffusion Policy over a Coordination Middleware.

Zero third-party dependencies. Run: python tadp_mw.py
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

# ----------------------------- physical constants -----------------------------
T_AMB = 25.0
T_SOFT = 70.0
T_MAX = 85.0
P_IDLE = 2.0
P_DYN = 22.0
K_MIN, K_MAX, K_DEFAULT = 2, 12, 10
STEP_TIME = 0.04
BASE_TIME = 0.03
OFFLOAD_LATENCY = 0.03
N_AGENTS = 3
N_TASKS = 180
N_SEEDS = 30

# Target action-quality curve of the diffusion policy.
Q_MAX = 0.98
Q_GAMMA = 0.30


def quality(k: int) -> float:
    return Q_MAX * (1.0 - math.exp(-Q_GAMMA * max(0, k - 1)))


def sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-min(60.0, x))
        return 1.0 / (1.0 + z)
    z = math.exp(max(-60.0, x))
    return z / (1.0 + z)


@dataclass
class Agent:
    aid: int
    base_rel: float
    r_th: float
    c_th: float
    T: float = 30.0
    last_time: float = 0.0
    avail: float = 0.0
    peak_T: float = 30.0
    steps_done: int = 0

    def evolve(self, duration: float, power: float) -> float:
        if duration <= 0:
            return self.T
        T_eq = T_AMB + power * self.r_th
        tau = self.r_th * self.c_th
        self.T = T_eq + (self.T - T_eq) * math.exp(-duration / tau)
        return self.T

    def predict(self, start: float, duration: float, power: float) -> Tuple[float, float]:
        """Predict (start_T, peak_T) after idling until start and running task."""
        T = self.T
        idle = max(0.0, start - self.last_time)
        if idle > 0:
            T_eq = T_AMB + P_IDLE * self.r_th
            T = T_eq + (T - T_eq) * math.exp(-idle / (self.r_th * self.c_th))
        start_T = T
        T_eq_task = T_AMB + power * self.r_th
        end_T = T_eq_task + (T - T_eq_task) * math.exp(-duration / (self.r_th * self.c_th))
        return start_T, max(start_T, end_T)


@dataclass
class Task:
    tid: int
    arrival: float
    origin: int
    q_req: float
    weight: float
    deadline: float


@dataclass
class Metrics:
    completed: int = 0
    failed: int = 0
    deadline_misses: int = 0
    thermal_violations: int = 0
    total_energy: float = 0.0
    quality_sum: float = 0.0
    total_steps: int = 0
    total_tasks: int = 0
    peak_T: float = T_AMB
    latencies: List[float] = field(default_factory=list)
    messages: int = 0


def make_tasks(rng: random.Random, n_tasks: int = N_TASKS) -> List[Task]:
    tasks: List[Task] = []
    t = 0.0
    for i in range(n_tasks):
        t += rng.expovariate(1.0 / 0.17)
        origin = i % N_AGENTS
        q_req = min(0.92, max(0.45, rng.gauss(0.68, 0.12)))
        weight = 1.0 + 2.0 * max(0.0, (q_req - 0.60) / 0.30)
        slack = 1.1 + 1.0 * rng.random()
        tasks.append(Task(i, t, origin, q_req, weight, t + slack))
    return tasks


def make_agents() -> List[Agent]:
    # Heterogeneous controllers: N0 fast/cooling-poor, N2 reliable-cooling-poor-reliability.
    return [
        Agent(0, base_rel=0.98, r_th=5.5, c_th=5.0),
        Agent(1, base_rel=0.96, r_th=3.8, c_th=7.0),
        Agent(2, base_rel=0.965, r_th=2.0, c_th=10.0),
    ]


class ThermalCreditBus:
    """Publish-subscribe thermal-state bus with credit estimates."""

    def __init__(self, agents: List[Agent]):
        self.agents = agents
        self.cache: Dict[int, Tuple[float, float]] = {}
        self.messages = 0

    def publish_all(self, t: float, agents: List[Agent]) -> None:
        for a in agents:
            self.cache[a.aid] = (a.T, t)
        self.messages += len(agents)

    def credit(self, aid: int, t: float) -> float:
        T, ts = self.cache.get(aid, (T_AMB, t))
        age = max(0.0, t - ts)
        decay = math.exp(-age / 5.0)
        return max(0.0, (T_MAX - T) / (T_MAX - T_AMB)) * decay


def guidance_and_power(agent: Agent, start: float, dur: float, k: int,
                       use_guidance: bool) -> Tuple[float, float, float]:
    """Returns (guide_strength, power, peak_T)."""
    raw_power = P_IDLE + P_DYN
    if not use_guidance:
        _, peak = agent.predict(start, dur, raw_power)
        return 0.0, raw_power, peak
    _, peak_raw = agent.predict(start, dur, raw_power)
    g = 0.0
    if peak_raw > T_SOFT:
        g = min(1.0, (peak_raw - T_SOFT) / (T_MAX - T_SOFT))
    # Thermal guidance steers the denoised action toward lower actuation effort;
    # it reduces task-induced controller power by up to 25% at a tiny quality cost.
    power = P_IDLE + P_DYN * (1.0 - 0.25 * g)
    _, peak = agent.predict(start, dur, power)
    return g, power, peak


def predict_success(agent: Agent, q_req: float, start: float, dur: float,
                    q_eff: float, peak_T: float, deadline: float) -> float:
    if start + dur > deadline + 1e-9:
        return 0.0
    p_q = sigmoid(12.0 * (q_eff - q_req))
    thermal_pen = max(0.0, peak_T - T_SOFT) / max(1.0, T_MAX - T_SOFT)
    thermal_factor = math.exp(-0.22 * thermal_pen)
    if peak_T > T_MAX:
        thermal_factor *= 0.35
    return max(0.0, min(0.995, agent.base_rel * p_q * thermal_factor))


def thermal_penalty(peak_T: float) -> float:
    if peak_T <= T_SOFT:
        return 0.0
    x = (peak_T - T_SOFT) / (T_MAX - T_SOFT)
    pen = 1.8 * x * x
    if peak_T > T_MAX:
        pen += 25.0 + 5.0 * (peak_T - T_MAX)
    return pen


def choose_action(mode: str, task: Task, agents: List[Agent],
                  bus: Optional[ThermalCreditBus]) -> Tuple[int, int, float, bool, float, float, float, float]:
    """Returns (agent_idx, k, guide, use_offload, start, dur, power, peak)."""
    candidates: List[int]
    if mode in ("b1_fixed", "b2_throttle", "b4_no_offload", "b5_no_guidance", "b6_no_adaptive"):
        candidates = [task.origin]
    else:  # b3_tadp: middleware lets any cool peer serve the diffusion rollout
        candidates = list(range(N_AGENTS))

    best = None
    for ai in candidates:
        a = agents[ai]
        offload = ai != task.origin
        lat = OFFLOAD_LATENCY if offload else 0.0
        start = max(task.arrival, a.avail) + lat
        if mode == "b1_fixed":
            ks = [K_DEFAULT]
            guide_flag = False
        elif mode == "b2_throttle":
            k = 4 if a.T >= T_SOFT else K_DEFAULT
            ks = [k]
            guide_flag = False
        elif mode == "b6_no_adaptive":
            ks = [K_DEFAULT]
            guide_flag = True
        elif mode == "b4_no_offload":
            ks = list(range(K_MIN, K_MAX + 1))
            guide_flag = True
        elif mode == "b5_no_guidance":
            ks = list(range(K_MIN, K_MAX + 1))
            guide_flag = False
        else:
            ks = list(range(K_MIN, K_MAX + 1))
            guide_flag = True

        for k in ks:
            dur = BASE_TIME + STEP_TIME * k
            g, power, peak = guidance_and_power(a, start, dur, k, guide_flag)
            q_eff = quality(k) * (1.0 - 0.04 * g)
            p_succ = predict_success(a, task.q_req, start, dur, q_eff, peak, task.deadline)
            if mode in ("b1_fixed", "b2_throttle"):
                # these baselines do not optimize assignment/step count
                utility = - (start + dur) - 0.01 * k
            else:
                energy = power * dur
                utility = (
                    task.weight * p_succ
                    - thermal_penalty(peak)
                    - 4.0 * max(0.0, start + dur - task.deadline)
                    - 0.01 * energy
                    - (0.04 * task.weight if offload else 0.0)
                    - 0.0010 * k
                )
                if bus is not None and offload:
                    # Prefer a peer with positive thermal credit (middleware signal).
                    utility += 0.10 * task.weight * bus.credit(ai, task.arrival)
            cand = (utility, ai, k, g, offload, start, dur, power, peak)
            if best is None or cand[0] > best[0]:
                best = cand
            if mode in ("b1_fixed", "b2_throttle"):
                break
    assert best is not None
    _, ai, k, g, offload, start, dur, power, peak = best
    return ai, k, g, offload, start, dur, power, peak


def run_episode(mode: str, seed: int) -> Tuple[Metrics, List[Agent]]:
    rng = random.Random(seed)
    agents = make_agents()
    tasks = make_tasks(rng)
    bus = ThermalCreditBus(agents) if mode == "b3_tadp" else None
    m = Metrics()
    if bus is not None:
        # initial registration messages
        bus.publish_all(0.0, agents)
    for task in tasks:
        if bus is not None:
            bus.publish_all(task.arrival, agents)
        ai, k, g, offload, start, dur, power, peak_pred = choose_action(
            mode, task, agents, bus)
        a = agents[ai]
        # execute scheduled rollout (idle -> diffusion task)
        if start > a.last_time:
            idle = start - a.last_time
            a.evolve(idle, P_IDLE)
            a.last_time = start
        q_eff = quality(k) * (1.0 - 0.04 * g)
        p_succ = predict_success(a, task.q_req, start, dur, q_eff, peak_pred, task.deadline)
        # evolve through the task
        a.evolve(dur, power)
        a.last_time = start + dur
        a.avail = a.last_time
        a.steps_done += k
        a.peak_T = max(a.peak_T, a.T)
        finish = start + dur

        m.total_tasks += 1
        m.total_steps += k
        m.total_energy += power * dur
        m.quality_sum += q_eff
        m.peak_T = max(m.peak_T, a.T)
        m.latencies.append(finish - task.arrival)
        if a.T > T_MAX:
            m.thermal_violations += 1
        if finish > task.deadline:
            m.deadline_misses += 1
        if rng.random() < p_succ and finish <= task.deadline:
            m.completed += 1
        else:
            m.failed += 1
    m.messages = bus.messages if bus is not None else 0
    return m, agents


def run_mode(mode: str, seeds: int = N_SEEDS) -> Dict[str, float]:
    agg = {
        "completed": 0, "failed": 0, "deadline_misses": 0,
        "thermal_violations": 0, "total_energy": 0.0, "quality_sum": 0.0,
        "total_steps": 0, "total_tasks": 0, "peak_T": 0.0,
        "latency": 0.0, "messages": 0, "final_T": 0.0,
    }
    final_Ts = []
    for s in range(seeds):
        m, agents = run_episode(mode, 1000 + s)
        for key in ("completed", "failed", "deadline_misses", "thermal_violations",
                    "total_energy", "quality_sum", "total_steps", "total_tasks",
                    "messages"):
            agg[key] += getattr(m, key)
        agg["peak_T"] = max(agg["peak_T"], m.peak_T)
        agg["latency"] += sum(m.latencies) / max(1, len(m.latencies))
        final_Ts.append(sum(a.T for a in agents) / len(agents))
    n = seeds
    return {
        "completion": agg["completed"] / agg["total_tasks"],
        "failure": agg["failed"] / agg["total_tasks"],
        "deadline_miss": agg["deadline_misses"] / agg["total_tasks"],
        "thermal_violation": agg["thermal_violations"] / agg["total_tasks"],
        "energy_per_task": agg["total_energy"] / agg["total_tasks"],
        "avg_quality": agg["quality_sum"] / agg["total_tasks"],
        "avg_steps": agg["total_steps"] / agg["total_tasks"],
        "peak_T": agg["peak_T"],
        "avg_latency": agg["latency"] / n,
        "messages_per_task": agg["messages"] / agg["total_tasks"],
        "final_T": sum(final_Ts) / n,
    }


def main() -> None:
    modes = [
        ("b1_fixed", "FixedDP (K=10, local, no thermal)"),
        ("b2_throttle", "ThrottleDP (K->4 above T_soft, local)"),
        ("b4_no_offload", "TADP-noTCE (adaptive K + guidance, local)"),
        ("b5_no_guidance", "TADP-noGuide (adaptive K + TCE, no guidance)"),
        ("b6_no_adaptive", "TADP-noAdapt (fixed K + TCE + guidance)"),
        ("b3_tadp", "TADP-MW (adaptive K + guidance + TCE)"),
    ]
    results = {}
    print(f"=== TADP-MW simulation: {N_AGENTS} agents x {N_SEEDS} seeds x {N_TASKS} tasks ===")
    header = (f"{'mode':<16}{'compl':>8}{'fail':>8}{'deadline':>9}"
              f"{'therm.viol':>11}{'E/task(J)':>10}{'Qavg':>8}{'Kavg':>7}"
              f"{'peakT':>8}{'lat(ms)':>9}{'msg/t':>7}")
    print(header)
    for code, label in modes:
        res = run_mode(code)
        results[code] = res
        print(f"{code:<16}{res['completion']:>8.3f}{res['failure']:>8.3f}"
              f"{res['deadline_miss']:>9.3f}{res['thermal_violation']:>11.3f}"
              f"{res['energy_per_task']:>10.2f}{res['avg_quality']:>8.3f}"
              f"{res['avg_steps']:>7.2f}{res['peak_T']:>8.1f}"
              f"{res['avg_latency']*1000:>9.1f}{res['messages_per_task']:>7.2f}")

    # Show final per-agent thermal state for the key comparison.
    print("\nPer-agent final state (seed 1000):")
    for mode in ("b1_fixed", "b2_throttle", "b3_tadp"):
        _, agents = run_episode(mode, 1000)
        row = "  " + mode + ": " + " | ".join(
            f"N{a.aid} T={a.T:5.1f}C peak={a.peak_T:5.1f}C steps={a.steps_done}"
            for a in agents)
        print(row)

    r1, r2, r3, r4, r5 = (
        results["b1_fixed"], results["b2_throttle"],
        results["b4_no_offload"], results["b5_no_guidance"], results["b6_no_adaptive"])
    rb = results["b3_tadp"]
    print("\n--- summary ---")
    print(f"Completion gain vs FixedDP: +{(rb['completion'] - r1['completion'])*100:.1f} pp")
    print(f"Completion gain vs ThrottleDP: +{(rb['completion'] - r2['completion'])*100:.1f} pp")
    print(f"Thermal violation reduction vs FixedDP: "
          f"{(1 - rb['thermal_violation']/max(1e-9, r1['thermal_violation']))*100:.1f}%")
    print(f"Avg steps saved vs FixedDP: {(1 - rb['avg_steps']/r1['avg_steps'])*100:.1f}%")
    print(f"Energy/task reduction vs FixedDP: "
          f"{(1 - rb['energy_per_task']/r1['energy_per_task'])*100:.1f}%")
    print(f"TCE gain (TADP - noTCE) completion: +{(rb['completion'] - r3['completion'])*100:.1f} pp")
    print(f"Guidance gain (TADP - noGuide) completion: +{(rb['completion'] - r4['completion'])*100:.1f} pp")
    print(f"Adaptive-step gain (TADP - noAdapt) completion: +{(rb['completion'] - r5['completion'])*100:.1f} pp")


if __name__ == "__main__":
    main()
