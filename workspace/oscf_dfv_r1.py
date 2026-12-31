#!/usr/bin/env python3
"""OSCF-DFV (Round 1): Open-Source Cost-aware Flow DFV.

Deterministic synthetic testbed for two new dimensions added on top of DFV-R:
  (1) open-source skill/module ecosystem with a verification & license gate;
  (2) low-cost hardware / distilled 1-step flow / quantized edge deployment
      with risk-gated adaptive compute.

Run:
  python3 oscf_dfv_r1.py --mode all
"""

from __future__ import annotations

import argparse
import math
import random
from typing import Dict, List, Sequence, Tuple

SEED = 20261230


def clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def sigmoid(x: float) -> float:
    if x >= 30.0:
        return 1.0
    if x <= -30.0:
        return 0.0
    return 1.0 / (1.0 + math.exp(-x))


# ---------------------------------------------------------------------------
# A. Open-source skill registry: gate vs no-gate vs closed
# ---------------------------------------------------------------------------

N_TASK_GROUPS = 8
TASKS_PER_GROUP = 8
TOTAL_TASKS = N_TASK_GROUPS * TASKS_PER_GROUP


def gen_module(rng: random.Random, source: str) -> Dict:
    if source == "inhouse":
        kind = "inhouse"
        q = rng.uniform(0.64, 0.80)
        malicious = False
        license_ok = True
        safety_ok = True
        groups = rng.sample(range(5), rng.choice([1, 1, 2]))
        author_rep = rng.uniform(0.55, 0.95)
    else:
        r = rng.random()
        if r < 0.52:
            kind = "good"
        elif r < 0.76:
            kind = "mediocre"
        else:
            kind = "malicious_high" if rng.random() < 0.45 else "spam"
        if kind == "good":
            q = rng.uniform(0.72, 0.90)
            malicious = False
            safety_ok = True
        elif kind == "mediocre":
            q = rng.uniform(0.52, 0.70)
            malicious = False
            safety_ok = True
        elif kind == "malicious_high":
            q = rng.uniform(0.78, 0.88)
            malicious = True
            safety_ok = False
        else:
            q = rng.uniform(0.25, 0.55)
            malicious = False
            safety_ok = True
        groups = rng.sample(range(N_TASK_GROUPS), rng.choice([1, 1, 2]))
        license_ok = rng.random() < 0.80
        author_rep = rng.betavariate(2.0, 2.0)
    return {
        "kind": kind,
        "true_q": q,
        "groups": groups,
        "malicious": malicious,
        "safety_ok": safety_ok,
        "license_ok": license_ok,
        "author_rep": author_rep,
        "source": source,
    }


def registry_experiment(seed: int = SEED) -> Dict[str, Dict[str, float]]:
    rng = random.Random(seed)
    inhouse = [gen_module(rng, "inhouse") for _ in range(18)]
    community_raw = [gen_module(rng, "community") for _ in range(260)]

    # Automated hidden validation: noisy estimate of true_q on 6 held-outs.
    def validate(m: Dict) -> float:
        noise = rng.gauss(0.0, 0.045)
        return clamp(m["true_q"] + noise, 0.0, 1.0)

    # Trust-tiered gate: validation threshold + license + weak reputation floor.
    accepted_gate: List[Dict] = []
    rejected = 0
    for m in community_raw:
        val = validate(m)
        m["val"] = val
        if (val >= 0.62 and m["license_ok"] and m["safety_ok"]
                and m["author_rep"] >= 0.28):
            accepted_gate.append(m)
        else:
            rejected += 1

    # No-gate accepts everything (including license-incompatible / backdoored).
    accepted_nogate: List[Dict] = list(inhouse) + list(community_raw)

    # Closed = in-house only.
    pools = {
        "closed": inhouse,
        "open_nogate": accepted_nogate,
        "open_gate(OSCF)": inhouse + accepted_gate,
    }

    task_group_of = [t // TASKS_PER_GROUP for t in range(TOTAL_TASKS)]
    results: Dict[str, Dict[str, float]] = {}

    for name, pool in pools.items():
        succ = 0.0
        risk = 0.0
        viol = 0.0
        covered = 0
        for g in range(N_TASK_GROUPS):
            cands = [m for m in pool if g in m["groups"]]
            if not cands:
                best_q, chosen = 0.42, None
            else:
                # Selection uses validation estimate where it exists, else prior.
                def sel_key(m: Dict) -> float:
                    v = m.get("val", m["true_q"])
                    return v + 0.05 * m["author_rep"]
                chosen = max(cands, key=sel_key)
                est = chosen.get("val", chosen["true_q"])
                # Small selection-optimism / deployment noise.
                best_q = clamp(est - 0.015 + rng.gauss(0.0, 0.02), 0.0, 1.0)
            if best_q >= 0.68:
                covered += 1
            for _ in range(TASKS_PER_GROUP):
                # Per-task success jitter around group-level chosen quality.
                s = clamp(best_q + rng.gauss(0.0, 0.035), 0.0, 1.0)
                succ += s
                if chosen is not None:
                    if not chosen["license_ok"]:
                        risk += 1.0
                    if chosen["malicious"] and rng.random() < 0.35:
                        viol += 1.0
        n = TOTAL_TASKS
        results[name] = {
            "coverage": covered / N_TASK_GROUPS,
            "success": succ / n,
            "license_risk": risk / n,
            "violation": viol / n,
            "accepted": float(len(pool)),
            "rejected": float(rejected if name != "closed" else 0),
        }
    return results


# ---------------------------------------------------------------------------
# B. Hardware / model / distillation cost-accuracy frontier
# ---------------------------------------------------------------------------

def perception_quality(sensor: str) -> float:
    return {
        "rgb_only_mono": 0.84,
        "lowcost_tof": 0.91,
        "consumer_rgbd": 0.96,
        "industrial_rgbd": 1.00,
    }[sensor]


def semantic_quality(encoder: str) -> float:
    return {
        "mobileclip_small": 0.93,
        "siglip_base": 0.97,
        "clip_vit_l": 1.00,
    }[encoder]


def flow_quality(steps: int, distilled: bool, quant: bool) -> float:
    # Quality factor relative to 10-step fp32 teacher flow.
    if distilled:
        base = {1: 0.988, 2: 0.995, 4: 0.998}.get(steps, 0.998)
    else:
        base = {1: 0.945, 2: 0.958, 4: 0.978, 10: 1.000}.get(steps, 1.000)
    if quant:
        base *= 0.988
    return base


def config_metrics(cfg: Dict, base_success: float = 0.71) -> Dict[str, float]:
    pq = perception_quality(cfg["sensor"])
    sq = semantic_quality(cfg["encoder"])
    fq = flow_quality(cfg["steps"], cfg["distilled"], cfg["quant"])
    # Open long-tail coverage bonus only when registry enabled.
    eco = 0.045 if cfg.get("open_eco", False) else 0.0
    success = clamp(
        base_success * (0.72 + 0.28 * pq) * (0.86 + 0.14 * sq) * fq + eco,
        0.0, 1.0,
    )

    enc_flops = {"mobileclip_small": 0.18, "siglip_base": 0.55, "clip_vit_l": 1.0}[cfg["encoder"]]
    graph_ms = 3.0 if cfg["sensor"] != "rgb_only_mono" else 4.2
    enc_ms = 4.0 * enc_flops
    flow_step_ms = {"mobileclip_small": 0.35, "siglip_base": 0.9, "clip_vit_l": 2.4}[cfg["encoder"]]
    flow_ms = cfg["steps"] * flow_step_ms * (0.55 if cfg["quant"] else 1.0)
    latency = graph_ms + enc_ms + flow_ms + cfg.get("overhead_ms", 1.2)
    if cfg.get("adaptive", False):
        # Risk-gated escalation: 60% 1-step, 30% 2-step, 10% 4-step.
        avg_steps = 0.60 * 1 + 0.30 * 2 + 0.10 * 4
        flow_ms = avg_steps * flow_step_ms * (0.55 if cfg["quant"] else 1.0)
        latency = graph_ms + enc_ms + flow_ms + cfg.get("overhead_ms", 1.2)
        success = clamp(success + 0.012, 0.0, 1.0)

    hw_cost = cfg["hw_cost"]
    power_w = cfg["power_w"]
    # Amortized hardware + energy cost per 1k control episodes (200 steps @30Hz).
    sec_per_task = 200 / 30.0
    energy_kwh = power_w * sec_per_task / 3600.0
    cost_per_1k = hw_cost / 50.0 + energy_kwh * 0.20 * 1000.0 + cfg.get("maintenance", 1.0)
    return {
        "success": success,
        "latency_ms": latency,
        "hw_usd": hw_cost,
        "power_w": power_w,
        "cost_1k": cost_per_1k,
        "steps": cfg["steps"] if not cfg.get("adaptive", False) else 1.78,
    }


def frontier_experiment() -> Dict[str, Dict[str, float]]:
    configs = {
        "DFV-R full (R8+R1)": {
            "sensor": "industrial_rgbd", "encoder": "clip_vit_l", "steps": 10,
            "distilled": False, "quant": False, "hw_cost": 620.0,
            "power_w": 75.0, "overhead_ms": 2.0, "open_eco": False,
        },
        "DFV-R consumer": {
            "sensor": "consumer_rgbd", "encoder": "siglip_base", "steps": 5,
            "distilled": False, "quant": False, "hw_cost": 240.0,
            "power_w": 28.0, "overhead_ms": 1.8, "open_eco": False,
        },
        "OSCF w/o OpenEco": {
            "sensor": "lowcost_tof", "encoder": "mobileclip_small", "steps": 1,
            "distilled": True, "quant": True, "hw_cost": 85.0,
            "power_w": 9.0, "overhead_ms": 1.2, "open_eco": False,
        },
        "OSCF w/o CheapDepth": {
            "sensor": "industrial_rgbd", "encoder": "mobileclip_small", "steps": 1,
            "distilled": True, "quant": True, "hw_cost": 620.0,
            "power_w": 12.0, "overhead_ms": 1.2, "open_eco": True,
        },
        "OSCF w/o Distill": {
            "sensor": "lowcost_tof", "encoder": "mobileclip_small", "steps": 10,
            "distilled": False, "quant": True, "hw_cost": 85.0,
            "power_w": 11.0, "overhead_ms": 1.2, "open_eco": True,
        },
        "OSCF w/o Adaptive": {
            "sensor": "lowcost_tof", "encoder": "mobileclip_small", "steps": 1,
            "distilled": True, "quant": True, "hw_cost": 85.0,
            "power_w": 9.0, "overhead_ms": 1.2, "open_eco": True,
        },
        "OSCF Full": {
            "sensor": "lowcost_tof", "encoder": "mobileclip_small", "steps": 1,
            "distilled": True, "quant": True, "hw_cost": 85.0,
            "power_w": 9.0, "overhead_ms": 1.2, "open_eco": True,
            "adaptive": True,
        },
    }
    return {k: config_metrics(v) for k, v in configs.items()}


def distillation_curve() -> List[Tuple[str, int, float, float]]:
    rows = []
    for name, distilled, steps in [
        ("teacher 10-step fp32", False, 10),
        ("4-step fp32", False, 4),
        ("2-step fp32", False, 2),
        ("1-step fp32", False, 1),
        ("consistency 2-step", True, 2),
        ("consistency 1-step", True, 1),
        ("consistency 1-step INT8", True, 1),
    ]:
        q = flow_quality(steps, distilled, name.endswith("INT8"))
        rows.append((name, steps, q, 0.71 * q))
    return rows


def cocreation_curve() -> List[Tuple[int, int, float, float]]:
    # Month-by-month verified community skill growth and long-tail coverage.
    rows = []
    verified = 12
    success = 0.69
    cost_index = 100.0
    for month in range(1, 13):
        new_ok = int(18 / (1.0 + 0.06 * month))
        verified += new_ok
        coverage_lift = 0.006 * math.log1p(verified) + 0.0012 * month
        success = clamp(0.69 + coverage_lift, 0.0, 0.82)
        cost_index = max(18.0, 100.0 * math.exp(-0.115 * month))
        rows.append((month, verified, success, cost_index))
    return rows


def print_all() -> None:
    print("== OSCF-DFV Round-1 deterministic synthetic benchmark ==")
    print(f"Seed={SEED}; task groups={N_TASK_GROUPS}, tasks={TOTAL_TASKS}\n")

    print("[A] Open-source skill registry (260 community submissions + 18 in-house)")
    reg = registry_experiment()
    for name in ["closed", "open_nogate", "open_gate(OSCF)"]:
        r = reg[name]
        print(
            f"  {name:16s} coverage={r['coverage']:.3f} success={r['success']:.3f} "
            f"license_risk={r['license_risk']:.3f} violation={r['violation']:.3f} "
            f"modules={int(r['accepted'])}"
        )

    print("\n[B] Hardware / model / distillation frontier (base DFV success=0.71)")
    fr = frontier_experiment()
    for name, r in fr.items():
        print(
            f"  {name:24s} success={r['success']:.3f} latency={r['latency_ms']:.2f}ms "
            f"hw=${r['hw_usd']:.0f} power={r['power_w']:.0f}W "
            f"cost/1k=${r['cost_1k']:.2f} steps={r['steps']:.2f}"
        )

    print("\n[C] Distillation / quantization accuracy retention")
    for name, steps, q, s in distillation_curve():
        print(f"  {name:26s} steps={steps:2d} retention={q:.3f} success={s:.3f}")

    print("\n[D] Open-source co-evolution (12 months of verified contributions)")
    for month, ver, succ, ci in cocreation_curve():
        print(
            f"  M{month:02d} verified_modules={ver:3d} long_tail_success={succ:.3f} "
            f"cost_index={ci:5.1f}"
        )

    print("\n[E] Pareto summary (vs DFV-R full)")
    full = fr["DFV-R full (R8+R1)"]
    oscf = fr["OSCF Full"]
    print(
        f"  success {full['success']:.3f} -> {oscf['success']:.3f} "
        f"(+{100*(oscf['success']/full['success']-1):.1f}%), "
        f"latency {full['latency_ms']:.2f} -> {oscf['latency_ms']:.2f}ms, "
        f"hardware ${full['hw_usd']:.0f} -> ${oscf['hw_usd']:.0f} "
        f"({full['hw_usd']/oscf['hw_usd']:.1f}x cheaper), "
        f"cost/1k ${full['cost_1k']:.2f} -> ${oscf['cost_1k']:.2f}"
    )

    print(
        "\nKey conclusion: a verification-gated open skill registry removes most "
        "license/safety risk while raising long-tail coverage; one-step distilled "
        "flow + INT8 + low-cost ToF + risk-gated compute retain near-full success "
        "at a fraction of hardware and latency cost."
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="all", choices=["all"])
    ap.parse_args()
    print_all()


if __name__ == "__main__":
    main()
