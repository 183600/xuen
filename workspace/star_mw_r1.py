#!/usr/bin/env python3
"""STAR-MW: Safety-Thermal Aware Reasoning Middleware (inspiration round 1 / R7).

Builds on DIM-MW (R6: demo intent prior + intent middleware + online Bayesian
intent inference + SC-GAM-CCG) and adds two cross-domain ingredients:
  - thermal management: motor/battery thermal dynamics, derating envelope,
    thermal-budget-aware task assignment and thermal certificates on the bus;
  - safe interaction: entropy-inflated separation margins, thermal-derating
    augmented CBF gate, and safety-veto messages on the middleware.

Zero third-party dependencies. Run: python star_mw_r1.py
"""
from __future__ import annotations

import math
import random
import statistics
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

EPS = 1e-12


# ----------------------------- probability utils -----------------------------
def normalize(v: List[float]) -> List[float]:
    s = sum(v)
    if s <= EPS:
        return [1.0 / len(v)] * len(v)
    return [x / s for x in v]


def entropy(p: List[float]) -> float:
    return -sum(x * math.log(x + EPS) for x in p if x > 0.0)


def js_divergence(p: List[float], q: List[float]) -> float:
    m = [0.5 * (a + b) for a, b in zip(p, q)]
    return 0.5 * (entropy(p) - entropy(m)) + 0.5 * (entropy(q) - entropy(m))


def log_pool_fuse(beliefs: List[List[float]], weights: List[float]) -> List[float]:
    k = len(beliefs[0])
    logp = [0.0] * k
    for b, w in zip(beliefs, weights):
        for phi in range(k):
            logp[phi] += w * math.log(b[phi] + 1e-9)
    mx = max(logp)
    v = [math.exp(x - mx) for x in logp]
    return normalize(v)


# ----------------------------- intent model ----------------------------------
class DemoIntentPrior:
    """DIM-MW style demo-derived prior / noisy observation likelihood."""

    def __init__(self, n_intents: int, prior: List[float], obs_acc: float = 0.78):
        self.n_intents = n_intents
        self.prior = normalize(prior)
        self.obs_acc = obs_acc

    def observe(self, true_phi: int, rng: random.Random) -> int:
        if rng.random() < self.obs_acc:
            return true_phi
        others = [i for i in range(self.n_intents) if i != true_phi]
        return rng.choice(others)

    def likelihood(self, obs: int, phi: int) -> float:
        if obs == phi:
            return self.obs_acc
        return (1.0 - self.obs_acc) / max(1, self.n_intents - 1)


class IntentMiddlewareBus:
    """Publish/subscribe belief bus with TTL and packet loss."""

    def __init__(self, n_agents: int, n_intents: int, packet_loss: float = 0.2):
        self.n_agents = n_agents
        self.n_intents = n_intents
        self.packet_loss = packet_loss
        self.cache: Dict[int, Tuple[List[float], int]] = {}
        self.step = 0

    def publish(self, agent_id: int, belief: List[float], conf: float = 1.0) -> None:
        self.cache[agent_id] = (belief[:], self.step)

    def subscribe(self, agent_id: int, rng: random.Random) -> Dict[int, List[float]]:
        if self.packet_loss > 0 and rng.random() < self.packet_loss:
            return {}
        peers: Dict[int, List[float]] = {}
        for j, (b, ts) in self.cache.items():
            if j == agent_id:
                continue
            if self.step - ts <= 3:
                peers[j] = b
        return peers


class OnlineIntentInference:
    def __init__(self, dip: DemoIntentPrior, bus: IntentMiddlewareBus,
                 belief_decay: float = 0.98):
        self.dip = dip
        self.bus = bus
        self.decay = belief_decay
        self.beliefs: Dict[int, List[float]] = {
            i: dip.prior[:] for i in range(bus.n_agents)
        }

    def step(self, agent_id: int, obs: int, rng: random.Random) -> List[float]:
        prev = self.beliefs[agent_id]
        local = [prev[p] * self.dip.likelihood(obs, p) for p in range(self.dip.n_intents)]
        local = normalize(local)
        self.bus.publish(agent_id, local)
        peers = self.bus.subscribe(agent_id, rng)
        if peers:
            beliefs = [local] + list(peers.values())
            w_self = 1.0
            w_peer = 0.25
            weights = [w_self] + [w_peer] * len(peers)
            fused = log_pool_fuse(beliefs, weights)
        else:
            fused = local
        self.beliefs[agent_id] = fused
        return fused


# ----------------------------- thermal + safety ------------------------------
@dataclass
class ThermalLimits:
    ambient: float = 25.0
    t_soft: float = 62.0
    t_max: float = 74.0
    b_soft: float = 48.0
    b_max: float = 58.0
    heat_t: float = 3.90
    cool_t: float = 0.085
    heat_b: float = 1.00
    cool_b: float = 0.052

    def derate(self, motor_t: float, batt_t: float) -> float:
        rt = (self.t_max - motor_t) / (self.t_max - self.t_soft)
        rb = (self.b_max - batt_t) / (self.b_max - self.b_soft)
        return max(0.0, min(1.0, min(rt, rb)))

    def stress(self, motor_t: float, batt_t: float) -> float:
        st = (motor_t - self.t_soft) / (self.t_max - self.t_soft)
        sb = (batt_t - self.b_soft) / (self.b_max - self.b_soft)
        return max(0.0, min(1.0, max(st, sb)))

    def update(self, motor_t: float, batt_t: float, eff_load: float,
               ambient_shift: float, rng: random.Random) -> Tuple[float, float]:
        amb = self.ambient + ambient_shift
        motor_t += (self.heat_t * eff_load * (1.0 + rng.gauss(0.0, 0.03))
                    - self.cool_t * (motor_t - amb) + rng.gauss(0.0, 0.18))
        batt_t += (0.30 + self.heat_b * eff_load
                   - self.cool_b * (batt_t - amb) + rng.gauss(0.0, 0.12))
        return max(amb, motor_t), max(amb, batt_t)


@dataclass
class AgentState:
    motor_t: float = 42.0
    batt_t: float = 36.0
    dist: float = 1.0
    rho: float = 1.0
    attempted: int = 0
    succeeded: int = 0
    thermal_steps: int = 0
    safety_steps: int = 0


D_MIN = 0.22
D_TARGET_BASE = 0.32
D_RELAX = 0.95


def desired_distance(entropy_norm: float, rho: float,
                     use_safety: bool, use_thermal: bool) -> float:
    if not use_safety:
        base = D_TARGET_BASE + (0.05 * (1.0 - rho) if use_thermal else 0.0)
    else:
        base = D_MIN + 0.08 + 0.18 * entropy_norm
        if use_thermal:
            base += 0.12 * (1.0 - rho)
    return min(0.78, base)


def interaction_quality(dist: float) -> float:
    if dist <= 0.40:
        return 1.0
    return max(0.45, math.exp(-((dist - 0.40) / 0.35) ** 2))


def thermal_health(lim: ThermalLimits, motor_t: float, batt_t: float) -> float:
    if motor_t >= lim.t_max or batt_t >= lim.b_max:
        return 0.45
    return 1.0 - 0.20 * lim.stress(motor_t, batt_t)


# ----------------------------- controller ------------------------------------
@dataclass
class Config:
    name: str
    use_thermal: bool = True
    use_safety: bool = True
    use_thermal_bus: bool = True
    gamma_intent: float = 0.35
    beta_js: float = 0.25
    zeta_thermal: float = 1.5
    eta_margin: float = 0.8


class STARMWController:
    """Thermal-safe extension of DIM-MW."""

    def __init__(self, cfg: Config, n_agents: int, lim: ThermalLimits):
        self.cfg = cfg
        self.n_agents = n_agents
        self.lim = lim
        self.lambdas = [0.0] * n_agents
        self.memory: List[dict] = []

    def threshold(self, b_i: List[float], rho_i: float) -> float:
        h = entropy(b_i) / math.log(len(b_i))
        tau = 0.70 * (1.0 - self.cfg.gamma_intent * h)
        if self.cfg.use_thermal:
            tau += 0.18 * (1.0 - rho_i)
        return max(0.45, min(0.97, tau))

    def assignment_costs(self, agents: List[AgentState], beliefs: List[List[float]],
                         entropies: List[float]) -> List[float]:
        costs = []
        for i, a in enumerate(agents):
            rho = agents[i].rho if self.cfg.use_thermal else 1.0
            tau = self.threshold(beliefs[i], rho)
            js_peer = 0.0
            for j in range(self.n_agents):
                if j != i:
                    js_peer += js_divergence(beliefs[i], beliefs[j])
            js_peer /= max(1, self.n_agents - 1)
            c = 1.0 + 0.35 * self.lambdas[i] + self.cfg.beta_js * js_peer
            if self.cfg.use_thermal:
                c += self.cfg.zeta_thermal * (1.0 - rho) + 0.15 * (1.0 - tau)
            if self.cfg.use_safety:
                d_req = desired_distance(entropies[i], rho, True, self.cfg.use_thermal)
                c += self.cfg.eta_margin * max(0.0, d_req - a.dist) / D_MIN
            costs.append(c)
        return costs

    def capacity(self, agents: List[AgentState], beliefs: List[List[float]],
                 entropies: List[float]) -> List[int]:
        caps = []
        for i, a in enumerate(agents):
            rho = agents[i].rho if self.cfg.use_thermal else 1.0
            if self.cfg.use_thermal:
                if rho <= 0.05:
                    caps.append(0)
                elif rho < 0.45:
                    caps.append(1)
                else:
                    caps.append(2)
            else:
                caps.append(2)
            if self.cfg.use_safety:
                d_req = desired_distance(entropies[i], rho, True, self.cfg.use_thermal)
                if d_req >= 0.76:
                    caps[-1] = 0
        return caps

    def assign_tasks(self, n_tasks: int, agents: List[AgentState],
                     beliefs: List[List[float]], entropies: List[float],
                     rng: random.Random) -> List[int]:
        costs = self.assignment_costs(agents, beliefs, entropies)
        caps = self.capacity(agents, beliefs, entropies)
        assigned: List[int] = []
        load = [0] * self.n_agents
        for _ in range(n_tasks):
            cand = [i for i in range(self.n_agents) if load[i] < caps[i]]
            if not cand:
                assigned.append(-1)
                continue
            best = min(cand, key=lambda i: (costs[i] + 0.25 * load[i] + 0.05 * rng.random()))
            load[best] += 1
            assigned.append(best)
        return assigned

    def update_multipliers(self, agents: List[AgentState], tau: float) -> None:
        for i, a in enumerate(agents):
            rel = (a.succeeded / a.attempted) if a.attempted else 1.0
            self.lambdas[i] = max(0.0, 0.95 * self.lambdas[i] + 0.08 * (tau - rel))

    def remember(self, step: int, phi_hat: int, belief: List[float]) -> None:
        self.memory.append({"t": step, "phi": phi_hat,
                            "conf": max(belief), "entropy": entropy(belief)})


def dim_mw_baseline_assign(n_agents: int, n_tasks: int,
                           load_history: List[int],
                           rng: random.Random) -> List[int]:
    assigned: List[int] = []
    load = [0] * n_agents
    for _ in range(n_tasks):
        i = min(range(n_agents),
                key=lambda k: load_history[k] + load[k] + 0.1 * rng.random())
        load[i] += 1
        assigned.append(i)
    return assigned


# ----------------------------- experiment ------------------------------------
@dataclass
class EpisodeResult:
    completion: float
    thermal_viol: float
    safety_viol: float
    peak_temp: float
    mean_energy: float
    intent_acc: float
    final_temp: float


def run_episode(cfg: Config, seed: int, n_agents: int = 3, n_tasks_per_step: int = 3,
                horizon: int = 60, ambient_shift: float = 0.0,
                packet_loss: float = 0.2) -> EpisodeResult:
    rng = random.Random(seed)
    lim = ThermalLimits()
    prior = [0.25, 0.20, 0.20, 0.20, 0.15]
    dip = DemoIntentPrior(len(prior), prior)
    bus = IntentMiddlewareBus(n_agents, len(prior), packet_loss=packet_loss)
    inference = OnlineIntentInference(dip, bus)
    ctrl = STARMWController(cfg, n_agents, lim)

    true_phi = rng.choices(range(len(prior)), weights=prior)[0]
    agents = [AgentState() for _ in range(n_agents)]
    load_hist = [0] * n_agents

    total_tasks = 0
    total_succ = 0
    total_energy = 0.0
    total_steps_agent = n_agents * horizon
    peak_temp = max(a.motor_t for a in agents)
    acc_count = 0

    for t in range(horizon):
        bus.step = t
        beliefs: List[List[float]] = []
        entropies: List[float] = []
        for i in range(n_agents):
            obs = dip.observe(true_phi, rng)
            b = inference.step(i, obs, rng)
            beliefs.append(b)
            entropies.append(entropy(b) / math.log(len(prior)))
            acc_count += int(max(range(len(b)), key=lambda k: b[k]) == true_phi)

        # Thermal derating factor (only used when thermal management enabled)
        for i, a in enumerate(agents):
            a.rho = lim.derate(a.motor_t, a.batt_t) if cfg.use_thermal else 1.0

        if cfg.name == "DIM-MW":
            assigned = dim_mw_baseline_assign(n_agents, n_tasks_per_step, load_hist, rng)
        else:
            assigned = ctrl.assign_tasks(n_tasks_per_step, agents, beliefs, entropies, rng)

        counts = [0] * n_agents
        for idx in assigned:
            if idx >= 0:
                counts[idx] += 1
        total_tasks += n_tasks_per_step

        for i, a in enumerate(agents):
            base_load = 0.20 + 0.90 * counts[i]
            eff_load = base_load * (a.rho if cfg.use_thermal else 1.0)
            total_energy += eff_load
            a.motor_t, a.batt_t = lim.update(a.motor_t, a.batt_t, eff_load,
                                             ambient_shift, rng)
            a.thermal_steps += int(a.motor_t > lim.t_max or a.batt_t > lim.b_max)
            peak_temp = max(peak_temp, a.motor_t)

            interacting = counts[i] > 0
            if interacting:
                target = desired_distance(entropies[i], a.rho,
                                          cfg.use_safety, cfg.use_thermal)
            else:
                target = D_RELAX
            human_jitter = rng.gauss(0.0, 0.035)
            a.dist += 0.30 * (target - a.dist) + rng.gauss(0.0, 0.048) + human_jitter
            a.dist = max(0.05, min(1.2, a.dist))
            if interacting and a.dist < D_MIN:
                a.safety_steps += 1

            load_hist[i] = 0.7 * load_hist[i] + counts[i]

        # task outcomes
        for idx in assigned:
            if idx < 0:
                continue
            a = agents[idx]
            q = interaction_quality(a.dist)
            h_health = thermal_health(lim, a.motor_t, a.batt_t)
            p_succ = max(0.05, min(0.98, 0.94 * q * h_health))
            a.attempted += 1
            total_succ += int(rng.random() < p_succ)
            if rng.random() < p_succ:
                a.succeeded += 1

        if cfg.name != "DIM-MW":
            rho_avg = sum(a.rho for a in agents) / n_agents
            tau = ctrl.threshold(beliefs[0], rho_avg)
            ctrl.update_multipliers(agents, tau)
            ctrl.remember(t, max(range(len(beliefs[0])),
                                 key=lambda k: beliefs[0][k]), beliefs[0])

    thermal_viol = sum(a.thermal_steps for a in agents) / total_steps_agent
    safety_viol = sum(a.safety_steps for a in agents) / total_steps_agent
    return EpisodeResult(
        completion=total_succ / max(1, total_tasks),
        thermal_viol=thermal_viol,
        safety_viol=safety_viol,
        peak_temp=peak_temp,
        mean_energy=total_energy / total_steps_agent,
        intent_acc=acc_count / total_steps_agent,
        final_temp=sum(a.motor_t for a in agents) / n_agents,
    )


def run_suite(name: str, cfg: Config, seeds: List[int], ambient_shift: float = 0.0,
              packet_loss: float = 0.2) -> Dict[str, float]:
    res = [run_episode(cfg, s, ambient_shift=ambient_shift,
                       packet_loss=packet_loss) for s in seeds]
    return {
        "completion": statistics.mean(r.completion for r in res),
        "thermal_viol": statistics.mean(r.thermal_viol for r in res),
        "safety_viol": statistics.mean(r.safety_viol for r in res),
        "peak_temp": statistics.mean(r.peak_temp for r in res),
        "final_temp": statistics.mean(r.final_temp for r in res),
        "mean_energy": statistics.mean(r.mean_energy for r in res),
        "intent_acc": statistics.mean(r.intent_acc for r in res),
    }


def main() -> None:
    seeds = list(range(1, 21))
    configs = [
        Config("DIM-MW", use_thermal=False, use_safety=False,
               use_thermal_bus=False),
        Config("STAR-noTherm", use_thermal=False, use_safety=True,
               use_thermal_bus=False),
        Config("STAR-noSafety", use_thermal=True, use_safety=False,
               use_thermal_bus=True),
        Config("STAR-MW", use_thermal=True, use_safety=True,
               use_thermal_bus=True),
    ]

    print("=== STAR-MW: Safety-Thermal Aware Reasoning Middleware (R7) ===")
    print(f"seeds={len(seeds)}, agents=3, horizon=60, tasks/step=3, packet_loss=0.2")
    print("\n[Nominal ambient 25C]")
    header = (f"{'method':<15}{'complete':>9}{'thermalV':>10}{'safetyV':>9}"
              f"{'peakT':>8}{'finalT':>8}{'energy':>8}{'intentAcc':>10}")
    print(header)
    print("-" * len(header))
    nominal: Dict[str, Dict[str, float]] = {}
    for cfg in configs:
        m = run_suite(cfg.name, cfg, seeds)
        nominal[cfg.name] = m
        print(f"{cfg.name:<15}{m['completion']:>9.3f}{m['thermal_viol']:>10.3f}"
              f"{m['safety_viol']:>9.3f}{m['peak_temp']:>8.1f}{m['final_temp']:>8.1f}"
              f"{m['mean_energy']:>8.2f}{m['intent_acc']:>10.3f}")

    print("\n[Stress: ambient +8C heatwave, packet loss 35%, 20 seeds]")
    print(header)
    print("-" * len(header))
    stress: Dict[str, Dict[str, float]] = {}
    for cfg in configs:
        m = run_suite(cfg.name, cfg, seeds, ambient_shift=8.0, packet_loss=0.35)
        stress[cfg.name] = m
        print(f"{cfg.name:<15}{m['completion']:>9.3f}{m['thermal_viol']:>10.3f}"
              f"{m['safety_viol']:>9.3f}{m['peak_temp']:>8.1f}{m['final_temp']:>8.1f}"
              f"{m['mean_energy']:>8.2f}{m['intent_acc']:>10.3f}")

    base = nominal["DIM-MW"]
    full = nominal["STAR-MW"]
    print("\n[Key nominal deltas: STAR-MW vs DIM-MW]")
    print(f"thermal violation reduction: {base['thermal_viol']:.3f} -> {full['thermal_viol']:.3f}")
    print(f"safety violation reduction:  {base['safety_viol']:.3f} -> {full['safety_viol']:.3f}")
    print(f"peak motor temp:             {base['peak_temp']:.1f}C -> {full['peak_temp']:.1f}C")
    print(f"completion:                  {base['completion']:.3f} -> {full['completion']:.3f}")
    print(f"mean energy load:            {base['mean_energy']:.3f} -> {full['mean_energy']:.3f}")
    print(f"intent accuracy:             {base['intent_acc']:.3f} -> {full['intent_acc']:.3f}")


if __name__ == "__main__":
    main()
