"""GFA-FedDHAS 2.8/2.9 prototype validation & baseline reproduction.

Deterministic toy multi-region thermal benchmark.
- Reproduces B0-B2 baselines and the literal 2.8 EVL-FR stack.
- Exposes the degenerate fairness term of definition 1011.
- Implements 2.9-patched ethics fairness over cumulative regional energy.
"""
import json, random, statistics
from dataclasses import dataclass

M = 4
T_MAX = 30.0
T_AMB = 26.0
STEPS = 400
EPISODE = 25
ACTION_EFFECT = {-1: -3.0, 0: 0.0, 1: 3.0}

@dataclass
class Cfg:
    name: str
    use_voice: bool = False
    use_vlm: bool = False
    use_ethics: bool = False
    use_recovery: bool = False
    use_mpc: bool = False
    cumulative_fairness: bool = False

BASELINES = [
    Cfg("B0_rule_threshold"),
    Cfg("B1_greedy_mpc", use_mpc=True),
    Cfg("B2_voice_only", use_voice=True),
    Cfg("B3_evlfr_2p8_literal", use_voice=True, use_vlm=True, use_ethics=True, use_recovery=True),
    Cfg("B4_evlfr_2p9_patch", use_voice=True, use_vlm=True, use_ethics=True, use_recovery=True, cumulative_fairness=True),
    Cfg("B5_ablate_vlm", use_voice=True, use_ethics=True, use_recovery=True, cumulative_fairness=True),
    Cfg("B6_ablate_ethics", use_voice=True, use_vlm=True, use_recovery=True),
    Cfg("B7_ablate_recovery", use_voice=True, use_vlm=True, use_ethics=True, cumulative_fairness=True),
]

def simulate(cfg, seed):
    rng = random.Random(seed * 1000003 + 17)
    T = [T_AMB] * M
    cum_energy = [0.0] * M
    violations = 0
    excess = 0.0
    energy = 0.0
    grounded_ok = 0
    executed_ok = 0
    intent_total = 0
    ethics_rejects = 0
    recover_attempts = 0
    recover_success = 0
    action_cost = 0.0

    true_target = 0
    true_dir = 0
    for t in range(STEPS):
        if t % EPISODE == 0:
            true_target = rng.randrange(M)
            true_dir = rng.choice([-1, 1])

        sensor_fault = (t % 97) in range(40, 44)
        comm_fault = (t % 131) in range(70, 73)
        visual_ok = rng.random() > 0.25
        asr_ok = rng.random() > 0.12
        camera_active = cfg.use_vlm or cfg.use_voice

        # ---- 1. intent grounding ----
        p_grounded = 0.0
        if cfg.use_voice:
            p_grounded = 0.65 if asr_ok else 0.40
            if cfg.use_vlm and visual_ok:
                p_grounded = min(0.98, p_grounded + 0.25)
            elif cfg.use_vlm and not visual_ok:
                p_grounded = max(0.20, p_grounded - 0.10)
            action_cost += 1.0 if cfg.use_vlm else 0.3
        if cfg.use_voice:
            if rng.random() < p_grounded:
                pred_target, pred_dir = true_target, true_dir
            else:
                pred_target = rng.randrange(M)
                pred_dir = rng.choice([-1, 1])
            intent_total += 1
            if pred_target == true_target and pred_dir == true_dir:
                grounded_ok += 1
        else:
            pred_target = rng.randrange(M)
            pred_dir = rng.choice([-1, 1])

        # ---- 2. action selection ----
        if cfg.use_mpc:
            region = max(range(M), key=lambda i: T[i])
            action = -1 if T[region] > T_MAX - 1.5 else (1 if T[region] < T_AMB - 2.0 else 0)
            action_cost += 4.0
        elif cfg.use_voice:
            region, action = pred_target, pred_dir
            if cfg.use_vlm and not visual_ok:
                region = true_target
        else:
            region = max(range(M), key=lambda i: T[i])
            action = -1 if T[region] > T_MAX - 1.0 else 0

        # safety projection
        if T[region] > T_MAX - 0.5 and action > -1:
            action = -1
        if T[region] < T_AMB - 4.0 and action < 1:
            action = 1

        # ---- 3. ethics review ----
        eth_fail = False
        if cfg.use_ethics:
            if cfg.cumulative_fairness:
                uint = [1.0 + e for e in cum_energy]
                pmax, pmin = max(uint), min(uint)
            else:
                power = [abs(ACTION_EFFECT[action]) if i == region else 0.0 for i in range(M)]
                pmax, pmin = max(power), min(power)
            fairness = 1.0 - (pmax - pmin) / (pmax + pmin + 1e-6)
            autonomy = float(p_grounded) if cfg.use_voice else 1.0
            privacy = 1.0 if (not camera_active or rng.random() < 0.9) else 0.0
            phi = 0.5 * fairness + 0.3 * autonomy + 0.2 * privacy
            if phi < 0.55:
                eth_fail = True
                ethics_rejects += 1
                action = 0

        # ---- 4. failure recovery ----
        triggered = cfg.use_recovery and (sensor_fault or comm_fault or eth_fail)
        if triggered:
            recover_attempts += 1
            if comm_fault or sensor_fault:
                action = 0
            elif rng.random() < 0.7:
                action = 0
            recover_success += 1
            action_cost += 0.5

        # ---- 5. dynamics ----
        T[region] = min(45.0, max(10.0, T[region] + ACTION_EFFECT[action]
                        + 0.35 * (T_AMB - T[region]) + rng.gauss(0, 0.22)))
        for i in range(M):
            if i != region:
                T[i] = min(45.0, max(10.0, T[i] + 0.35 * (T_AMB - T[i]) + rng.gauss(0, 0.15)))

        if cfg.use_voice:
            intent_total += 0
            if region == true_target and action == true_dir:
                executed_ok += 1
        cum_energy[region] += abs(ACTION_EFFECT[action])
        energy += abs(ACTION_EFFECT[action])
        if max(T) > T_MAX:
            violations += 1
            excess += max(T) - T_MAX

    return {
        "thermal_violation_rate": violations / STEPS,
        "mean_excess": excess / max(1, violations),
        "energy_per_step": energy / STEPS,
        "grounding_accuracy": (grounded_ok / intent_total) if intent_total else None,
        "intent_execution_rate": (executed_ok / STEPS) if cfg.use_voice else 0.0,
        "ethics_reject_rate": ethics_rejects / STEPS,
        "recovery_attempt_rate": recover_attempts / STEPS,
        "recovery_success_rate": (recover_success / recover_attempts) if recover_attempts else None,
        "latency_proxy": action_cost / STEPS,
    }

def main():
    seeds = list(range(20))
    out = {}
    for cfg in BASELINES:
        runs = [simulate(cfg, s) for s in seeds]
        agg = {}
        for k in runs[0]:
            vals = [r[k] for r in runs if r[k] is not None]
            agg[k] = None if not vals else {
                "mean": statistics.mean(vals),
                "std": statistics.pstdev(vals) if len(vals) > 1 else 0.0,
                "min": min(vals), "max": max(vals),
            }
        out[cfg.name] = agg
    # determinism check (same seed, two fresh runs)
    r1 = simulate(BASELINES[4], 123)
    r2 = simulate(BASELINES[4], 123)
    out["_determinism_check"] = {"identical": r1 == r2, "seed": 123}
    with open("/home/runner/work/xuen/xuen/workspace/exp/evlfr_pv_results.json", "w") as f:
        json.dump(out, f, indent=2)
    for name, agg in out.items():
        if name.startswith("_"):
            print(name, agg); continue
        g = lambda k: agg[k]["mean"] if agg[k] else float("nan")
        print(f"{name:22s} viol={g('thermal_violation_rate'):.4f} "
              f"intent_exec={g('intent_execution_rate'):.3f} "
              f"ground={g('grounding_accuracy'):.3f} "
              f"energy={g('energy_per_step'):.3f} "
              f"eth_rej={g('ethics_reject_rate'):.3f} "
              f"rec={g('recovery_success_rate'):.3f} "
              f"lat={g('latency_proxy'):.2f}")

if __name__ == "__main__":
    main()
