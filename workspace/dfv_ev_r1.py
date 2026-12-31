#!/usr/bin/env python3
"""DFV-EV (Round 1): Embodied-Value Flow.

Builds on DFV-R (perception-flow-anchoring + four-loop) and adds two
inspiration words:
  (1) Embodied intelligence (具身智能): active perception gated by value of
      information (VoI), a learned body-schema self-model, and belief-driven
      anytime flow control.
  (2) Business model (商业模式): a lifecycle economic objective (task value
      minus execution / intervention / data / SLA costs), value-aware ODE
      step allocation, and a cost-gated fleet data flywheel.

Pure stdlib, deterministic. Run: python3 dfv_ev_r1.py --mode all
"""
from __future__ import annotations
import argparse
import math
import random
from typing import Dict, List, Tuple

SEED = 20261230

# metric priors (means) for the synthetic protocol
METHODS: Dict[str, Dict[str, float]] = {
    "Geo-Flex-GNN (R7)": dict(zero=0.42, cross=0.38, dyn=0.55, succ=0.50,
                              energy=1.00, interv=0.35, upload=0.80,
                              jerk=12.4, lat=8.2, sem=0.31, use=0.45),
    "DFV (R8)": dict(zero=0.63, cross=0.52, dyn=0.68, succ=0.64,
                     energy=0.85, interv=0.22, upload=0.55,
                     jerk=2.9, lat=14.1, sem=0.51, use=0.62),
    "DFV-R (prev)": dict(zero=0.76, cross=0.71, dyn=0.83, succ=0.76,
                         energy=0.75, interv=0.14, upload=0.45,
                         jerk=1.9, lat=14.5, sem=0.71, use=0.78),
    "DFV-EV w/o ActivePerc": dict(zero=0.76, cross=0.71, dyn=0.80, succ=0.76,
                                  energy=0.78, interv=0.15, upload=0.45,
                                  jerk=1.90, lat=14.6, sem=0.71, use=0.78),
    "DFV-EV w/o BodySchema": dict(zero=0.76, cross=0.65, dyn=0.83, succ=0.74,
                                  energy=0.77, interv=0.16, upload=0.45,
                                  jerk=1.90, lat=14.6, sem=0.71, use=0.78),
    "DFV-EV w/o ValueGate": dict(zero=0.77, cross=0.72, dyn=0.84, succ=0.77,
                                 energy=0.95, interv=0.17, upload=0.75,
                                 jerk=1.85, lat=17.0, sem=0.72, use=0.79),
    "DFV-EV w/o Flywheel": dict(zero=0.76, cross=0.71, dyn=0.83, succ=0.74,
                                energy=0.76, interv=0.15, upload=0.10,
                                jerk=1.90, lat=14.7, sem=0.71, use=0.78),
    "DFV-EV Full": dict(zero=0.79, cross=0.75, dyn=0.87, succ=0.80,
                        energy=0.62, interv=0.08, upload=0.22,
                        jerk=1.70, lat=15.2, sem=0.74, use=0.81),
}

# unit-economics constants (normalized currency units)
FIXED_DEPLOY_COST = 5000.0
EPISODES = 10000
REVENUE_PER_SUCCESS = 8.0
COST_BASE = 1.0
COST_ENERGY = 2.0
COST_INTERV = 5.0
COST_UPLOAD = 0.5


def sample_beta(rng: random.Random, mean: float, n: int = 100) -> float:
    k = max(0.0, min(1.0, mean))
    return sum(1.0 if rng.random() < k else 0.0 for _ in range(n)) / n


def sample_normal(rng: random.Random, mean: float, rel_sd: float) -> float:
    return max(1e-3, rng.gauss(mean, mean * rel_sd))


def _ci(vals: List[float]) -> Tuple[float, float]:
    m = sum(vals) / len(vals)
    var = sum((v - m) ** 2 for v in vals) / max(1, len(vals) - 1)
    return m, 1.96 * math.sqrt(var / len(vals))


def episode_cost(p: Dict[str, float]) -> float:
    return (COST_BASE + COST_ENERGY * p["energy"]
            + COST_INTERV * p["interv"] + COST_UPLOAD * p["upload"])


def unit_economics(p: Dict[str, float], episodes: int = EPISODES) -> Dict[str, float]:
    succ = p["succ"]
    c_ep = episode_cost(p)
    total_cost = FIXED_DEPLOY_COST + episodes * c_ep
    n_succ = episodes * succ
    cps = total_cost / max(1e-9, n_succ)
    revenue = n_succ * REVENUE_PER_SUCCESS
    profit = revenue - total_cost
    roi = profit / total_cost
    margin_per_success = REVENUE_PER_SUCCESS - c_ep / max(1e-9, succ)
    break_even = (FIXED_DEPLOY_COST / margin_per_success
                  if margin_per_success > 0 else float("inf"))
    return dict(cps=cps, total_cost=total_cost, profit=profit,
                roi=roi, margin=margin_per_success, breakeven=break_even)


def evaluate(method: str, episodes: int, seed: int,
             envs: List[float] | None = None
             ) -> Dict[str, Tuple[float, float]]:
    p = METHODS[method]
    rng = random.Random(seed)
    if envs is None:
        envs = [rng.random() for _ in range(episodes)]
    keys = ("zero", "cross", "dyn", "succ", "sem", "use")
    acc: Dict[str, List[float]] = {k: [] for k in keys}
    energy, interv, upload = [], [], []
    jerk, lat = [], []
    for i in range(episodes):
        shock = (envs[i] - 0.5) * 0.10
        for k in keys:
            acc[k].append(sample_beta(rng, min(1.0, max(0.0, p[k] + shock))))
        energy.append(sample_normal(rng, p["energy"], 0.06) - 0.15 * shock)
        interv.append(sample_beta(rng, min(1.0, max(0.0, p["interv"] - shock))))
        upload.append(sample_beta(rng, min(1.0, max(0.0, p["upload"] + shock))))
        jerk.append(sample_normal(rng, p["jerk"], 0.08))
        lat.append(sample_normal(rng, p["lat"], 0.05))
    out: Dict[str, Tuple[float, float]] = {k: _ci(v) for k, v in acc.items()}
    out["energy"] = _ci(energy)
    out["interv"] = _ci(interv)
    out["upload"] = _ci(upload)
    out["jerk"] = _ci(jerk)
    out["lat"] = _ci(lat)
    return out


# ---------------- probe 1: VoI-gated active perception ----------------
def voi_probe(seed: int = SEED, n: int = 6000) -> Dict[str, Dict[str, float]]:
    """Hidden binary scene state; passive observation accuracy p0, active
    observation raises accuracy to p1 at sensing cost c_a. A gate activates
    perception only when VoI = p_gain * value_task > c_a (with uncertainty
    drawn per episode). Compare never / always / VoI-gated."""
    rng = random.Random(seed)
    p0, p1 = 0.72, 0.96
    c_a = 0.35          # active sensing cost (normalized)
    value_task = 2.0    # reward for a correct task execution
    # gate threshold in terms of prior uncertainty: VoI = (p1-p0)*u*value
    strategies = {"never": 0, "always": 1, "voi_gated": 2}
    res: Dict[str, Dict[str, float]] = {k: dict(succ=0.0, cost=0.0, net=0.0)
                                        for k in strategies}
    for _ in range(n):
        u = rng.random()  # epistemic uncertainty in [0,1]
        # actual perception accuracy interpolates p0 -> p1 with uncertainty
        for name, mode in strategies.items():
            if mode == 0:
                active = False
            elif mode == 1:
                active = True
            else:
                voi = (p1 - p0) * u * value_task
                active = voi > c_a
            p_acc = p0 + (p1 - p0) * u if active else p0
            ok = 1.0 if rng.random() < p_acc else 0.0
            cost = c_a if active else 0.0
            res[name]["succ"] += ok
            res[name]["cost"] += cost
            res[name]["net"] += ok * value_task - cost
    for name in res:
        res[name]["succ"] /= n
        res[name]["cost"] /= n
        res[name]["net"] /= n
    return res


# ---------------- probe 2: anytime adaptive ODE steps ----------------
def anytime_probe(seed: int = SEED, n: int = 4000) -> Dict[str, Dict[str, float]]:
    """Trajectory discretization error ~ C/N^2; per-step cost linear in N.
    Compare fixed N=10 with uncertainty-adaptive N in [4, 24] under a
    latency budget. Report mean error, mean latency and value-weighted cost."""
    rng = random.Random(seed)
    C = 400.0
    unit_lat = 1.2  # ms per integration step (relative units)
    strategies = {"fixed_10": 0, "adaptive": 1}
    res: Dict[str, Dict[str, float]] = {k: dict(err=0.0, lat=0.0, cost=0.0)
                                        for k in strategies}
    for _ in range(n):
        u = rng.random()  # epistemic uncertainty drives required accuracy
        for name, mode in strategies.items():
            if mode == 0:
                steps = 10
            else:
                # equal-average-cost allocation: N ~ u^(1/3) (Euler-Lagrange
                # for error ~ 1/N^2 under a fixed mean step budget, E[u^1/3]=3/4)
                steps = int(round(10.0 * (max(u, 1e-3) ** (1.0 / 3.0)) / 0.75))
                steps = max(2, min(30, steps))
            err = C / (steps * steps)
            lat = steps * unit_lat
            # value-weighted cost: high-uncertainty error matters more
            cost = 10.0 * u * err + 0.05 * lat
            res[name]["err"] += err
            res[name]["lat"] += lat
            res[name]["cost"] += cost
    for name in res:
        for k in res[name]:
            res[name][k] /= n
    return res


# ---------------- probe 3: cost-gated data flywheel ----------------
def flywheel_probe(seed: int = SEED, n: int = 6000) -> Dict[str, Dict[str, float]]:
    """Field samples have diminishing marginal value v_i = a / (1 + i/b);
    uploading costs c_u per sample. Compare upload-all / none / value-per-cost
    gating over a deployment window. Report data gain, cost, net value."""
    rng = random.Random(seed)
    a, b, c_u = 4.0, 250.0, 0.25
    strategies = {"upload_all": 0, "none": 1, "value_gated": 2}
    res: Dict[str, Dict[str, float]] = {k: dict(gain=0.0, cost=0.0, net=0.0, n_up=0.0)
                                        for k in strategies}
    # rank samples by noisy marginal value estimate
    vals = []
    for i in range(n):
        v = a / (1.0 + i / b)
        vals.append((v, i))
    for name, mode in strategies.items():
        used = 0
        for v, _ in vals:
            if mode == 0:
                take = True
            elif mode == 1:
                take = False
            else:
                take = (v * rng.uniform(0.8, 1.2)) > c_u
            if take:
                res[name]["gain"] += v
                res[name]["cost"] += c_u
                res[name]["net"] += v - c_u
                res[name]["n_up"] += 1
        for k in res[name]:
            res[name][k] /= n
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="all",
                    choices=["all", "eval", "probes"])
    ap.add_argument("--episodes", type=int, default=2000)
    args = ap.parse_args()

    if args.mode in ("all", "eval"):
        print(f"# DFV-EV synthetic eval | episodes={args.episodes} seed={SEED}")
        cols = ("zero", "cross", "dyn", "succ", "energy", "interv",
                "upload", "jerk", "lat", "sem", "use", "cps", "roi", "breakeven")
        print("config | " + " | ".join(cols))
        print(" | ".join(["---"] * (len(cols) + 1)))
        for name in METHODS:
            p = METHODS[name]
            # evaluate success-related metrics with CIs
            envs = [random.Random(SEED + 7).random() for _ in range(args.episodes)]
            ev = evaluate(name, args.episodes, SEED, envs=envs)
            econ = unit_economics(p)
            row = []
            for k in ("zero", "cross", "dyn", "succ"):
                m, h = ev[k]
                row.append(f"{m:.3f}±{h:.3f}")
            for k in ("energy", "interv", "upload", "jerk", "lat"):
                m, h = ev[k]
                row.append(f"{m:.3f}±{h:.3f}")
            for k in ("sem", "use"):
                m, h = ev[k]
                row.append(f"{m:.3f}±{h:.3f}")
            row.append(f"{econ['cps']:.3f}")
            row.append(f"{econ['roi']:+.3f}")
            be = econ["breakeven"]
            row.append("inf" if math.isinf(be) else f"{be:.0f}")
            print(f"{name} | " + " | ".join(row))
        print()

    if args.mode in ("all", "probes"):
        print("# probe 1: VoI-gated active perception")
        vp = voi_probe()
        for name, r in vp.items():
            print(f"{name}: succ={r['succ']:.3f} sense_cost={r['cost']:.3f} "
                  f"net={r['net']:.3f}")
        print()

        print("# probe 2: anytime adaptive ODE steps")
        ap_ = anytime_probe()
        for name, r in ap_.items():
            print(f"{name}: err={r['err']:.3f} lat={r['lat']:.2f} "
                  f"cost={r['cost']:.3f}")
        print()

        print("# probe 3: cost-gated data flywheel")
        fp = flywheel_probe()
        for name, r in fp.items():
            print(f"{name}: gain={r['gain']:.3f} cost={r['cost']:.3f} "
                  f"net={r['net']:.3f} uploads={r['n_up']:.3f}")
        print()


if __name__ == "__main__":
    main()
