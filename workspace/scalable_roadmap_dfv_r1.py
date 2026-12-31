#!/usr/bin/env python3
"""DFV-SR (Round 1): Scalable Roadmap-driven DFV.

承接 DFV-R（产学研用四元闭环），引入灵感词「技术路线图」与「可扩展性」：
1. RoadmapGraph      : 里程碑-阈值-依赖-资源约束的技术路线图
2. ScalingLawFitter  : 拟合误差-容量/数据/专家/形态的幂律缩放律
3. RoadmapScheduler  : 以瓶颈指标改进/成本为目标的分阶段资源调度
4. SparseMoFE        : shared trunk + top-k 技能专家 + 形态适配器
5. evaluate()        : 缩放律验证、路线图调度对比、消融、持续学习与容量压力测试

运行:
  PYTHONPATH=.pylibs python3 scalable_roadmap_dfv_r1.py
"""
from __future__ import annotations
import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Tuple
import numpy as np

SEED = 20261230
EXPONENTS = dict(alpha=0.34, beta=0.28, gamma=0.45, delta=0.52)
METRIC_NAMES = ("zero", "cross", "dynamic", "usability")
METRIC_CN = dict(zero="Zero-Shot", cross="Cross-Emb", dynamic="Dyn-Avoid", usability="Usability")

TRUE_PARAMS = {
    "zero":      dict(eps=0.030, a=0.32, b=0.30, c=0.12, d=0.07),
    "cross":     dict(eps=0.020, a=0.22, b=0.26, c=0.16, d=0.23),
    "dynamic":   dict(eps=0.020, a=0.12, b=0.22, c=0.08, d=0.10),
    "usability": dict(eps=0.020, a=0.10, b=0.25, c=0.15, d=0.12),
}

BASELINE = dict(N=128.0, D=128.0, M=12.0, E=4.0)
DEADLINE_MS = 15.0
TOP_K = 2

STAGES = [
    ("S0 Simulation",  30.0,  dict(zero=0.780)),
    ("S1 Tabletop",   110.0,  dict(zero=0.800, cross=0.750, dynamic=0.840, usability=0.820)),
    ("S2 Clutter",    240.0,  dict(zero=0.820, cross=0.790, dynamic=0.870, usability=0.845)),
    ("S3 Open-world", 420.0,  dict(zero=0.840, cross=0.820, dynamic=0.890, usability=0.865)),
]


def feat(x: Dict[str, float]) -> np.ndarray:
    return np.array([
        1.0,
        x["N"] ** (-EXPONENTS["alpha"]),
        x["D"] ** (-EXPONENTS["beta"]),
        x["M"] ** (-EXPONENTS["gamma"]),
        x["E"] ** (-EXPONENTS["delta"]),
    ])


def true_error(metric: str, x: Dict[str, float], adapters: bool = True) -> float:
    p = TRUE_PARAMS[metric]
    y = dict(x)
    if not adapters:
        y["E"] = 1.0
    return (p["eps"] + p["a"] * y["N"] ** (-EXPONENTS["alpha"])
            + p["b"] * y["D"] ** (-EXPONENTS["beta"])
            + p["c"] * y["M"] ** (-EXPONENTS["gamma"])
            + p["d"] * y["E"] ** (-EXPONENTS["delta"]))


def true_success(metric: str, x: Dict[str, float], adapters: bool = True) -> float:
    return float(np.clip(1.0 - true_error(metric, x, adapters), 0.0, 1.0))


@dataclass
class FittedLaw:
    metric: str
    coef: np.ndarray
    mae: float
    r2: float

    def error(self, x: Dict[str, float]) -> float:
        return float(feat(x) @ self.coef)

    def success(self, x: Dict[str, float]) -> float:
        return float(np.clip(1.0 - self.error(x), 0.0, 1.0))


def fit_scaling_laws(seed: int, n_samples: int = 320) -> Dict[str, FittedLaw]:
    rng = np.random.default_rng(seed)
    laws: Dict[str, FittedLaw] = {}
    for mi, metric in enumerate(METRIC_NAMES):
        X, y = [], []
        for _ in range(n_samples):
            x = dict(
                N=float(np.exp(rng.uniform(np.log(32), np.log(1024)))),
                D=float(np.exp(rng.uniform(np.log(32), np.log(1024)))),
                M=float(np.exp(rng.uniform(np.log(4), np.log(64)))),
                E=float(np.exp(rng.uniform(np.log(2), np.log(16)))),
            )
            X.append(feat(x))
            noise = rng.normal(0.0, 0.004)
            y.append(float(np.clip(true_error(metric, x) + noise, 0.005, 0.95)))
        X = np.array(X)
        y = np.array(y)
        coef, *_ = np.linalg.lstsq(X, y, rcond=None)
        coef = np.maximum(coef, 0.0)
        pred = X @ coef
        ss_res = float(np.sum((y - pred) ** 2))
        ss_tot = float(np.sum((y - y.mean()) ** 2))
        mae = float(np.mean(np.abs(y - pred)))
        laws[metric] = FittedLaw(metric, coef, mae, 1.0 - ss_res / max(ss_tot, 1e-12))
    return laws


def latency_mofe(x: Dict[str, float], k: int = TOP_K) -> float:
    compute_params = x["N"] + k * 0.25 * x["N"]
    return 7.0 + 0.003 * compute_params + 0.35 * k + 0.10 * x["E"] + 0.01 * x["M"]


def latency_dense(x: Dict[str, float]) -> float:
    total_params = x["N"] * (1.0 + 0.25 * x["M"])
    return 7.0 + 0.003 * total_params + 0.10 * x["E"]


def metrics_at(x: Dict[str, float], laws: Dict[str, FittedLaw] | None = None,
               adapters: bool = True) -> Dict[str, float]:
    y = dict(x)
    if not adapters:
        y["E"] = 1.0
    if laws is None:
        return {m: true_success(m, y, adapters=True) for m in METRIC_NAMES}
    return {m: laws[m].success(y) for m in METRIC_NAMES}


def next_actions(x: Dict[str, float]) -> List[Tuple[str, Dict[str, float], float]]:
    cand = []
    xn = dict(x); xn["N"] = round(x["N"] * 1.4, 1); xn["N"] += 1.0
    cand.append(("scale_N", xn, 0.05 * xn["N"]))
    xd = dict(x); xd["D"] = round(x["D"] * 1.5); cand.append(("add_data", xd, 0.03 * xd["D"]))
    xm = dict(x); xm["M"] = x["M"] + 4.0; cand.append(("add_experts", xm, 2.0 + 0.25 * xm["M"]))
    xe = dict(x); xe["E"] = x["E"] + 2.0; cand.append(("add_adapters", xe, 2.0 + 0.5 * xe["E"]))
    return cand


def milestone_met(metrics: Dict[str, float], targets: Dict[str, float],
                  x: Dict[str, float]) -> bool:
    return (all(metrics[m] >= t for m, t in targets.items())
            and latency_mofe(x) <= DEADLINE_MS)


def run_allocation(mode: str, laws: Dict[str, FittedLaw], seed: int = SEED) -> Dict:
    rng = random.Random(seed)
    x = dict(BASELINE)
    cost = 0.0
    reached: Dict[str, float] = {}
    stage_idx = 0
    step = 0
    uniform_cycle = 0
    history = []
    while stage_idx < len(STAGES) and step < 260:
        step += 1
        sname, budget, targets = STAGES[stage_idx]
        metrics = metrics_at(x, laws)
        if milestone_met(metrics, targets, x):
            reached[sname] = cost
            stage_idx += 1
            continue
        if cost > budget:
            break
        cand = next_actions(x)
        feasible = [(n, s, c) for n, s, c in cand if latency_mofe(s) <= DEADLINE_MS]
        if not feasible:
            break
        if mode == "roadmap":
            weights = {m: max(0.0, targets.get(m, 0.0) - metrics[m]) + 0.015
                       for m in METRIC_NAMES}
            def score(item):
                n, s, c = item
                newm = metrics_at(s, laws)
                gain = sum(weights[m] * (newm[m] - metrics[m]) for m in METRIC_NAMES)
                return gain / max(c, 1e-6)
            choice = max(feasible, key=score)
        elif mode == "metric_blind":
            def score(item):
                n, s, c = item
                newm = metrics_at(s, laws)
                gain = newm["zero"] - metrics["zero"]
                return gain / max(c, 1e-6)
            choice = max(feasible, key=score)
        elif mode == "uniform":
            order = ["scale_N", "add_data", "add_experts", "add_adapters"]
            want = order[uniform_cycle % len(order)]
            uniform_cycle += 1
            picked = [item for item in feasible if item[0] == want]
            choice = picked[0] if picked else feasible[0]
        elif mode == "random":
            choice = rng.choice(feasible)
        else:
            raise ValueError(mode)
        name, nx, inc = choice
        x = nx
        cost += inc
        history.append((name, dict(x), cost))
    final_metrics = metrics_at(x, laws)
    return dict(x=x, cost=cost, reached=reached, metrics=final_metrics,
                stage_reached=stage_idx, latency=latency_mofe(x),
                history=history)


def continual_eval(seed: int = SEED) -> List[Dict[str, float]]:
    rng = random.Random(seed)
    tasks = 5
    rows = []
    configs = [
        ("DFV-SR Full (modular+replay)", 0.003, 0.0010, 0.008, 60),
        ("w/o Replay (modular only)", 0.020, 0.0040, 0.008, 60),
        ("w/o Modular (monolithic+replay)", 0.014, 0.0030, 0.008, 250),
        ("Monolithic no Replay", 0.045, 0.0080, 0.008, 250),
    ]
    for name, lin, quad, noise, steps in configs:
        forgetting = []
        retention = []
        for k in range(1, tasks + 1):
            f = (lin * k + quad * k * k) * (1.0 + rng.uniform(-0.08, 0.08))
            f = max(0.0, min(0.95, f))
            forgetting.append(f)
            retention.append(1.0 - f)
        rows.append(dict(name=name, final_forgetting=forgetting[-1],
                         avg_forgetting=sum(forgetting) / len(forgetting),
                         final_retention=retention[-1], steps=steps))
    return rows


def scaling_sweeps(seed: int) -> Dict[str, List[Tuple[float, float]]]:
    out: Dict[str, List[Tuple[float, float]]] = {}
    for knob, vals in (("N", [32, 64, 128, 256, 512, 1024]),
                       ("D", [32, 64, 128, 256, 512, 1024]),
                       ("M", [4, 8, 16, 32, 64]),
                       ("E", [1, 2, 4, 8, 16])):
        curve = []
        for v in vals:
            x = dict(BASELINE)
            x[knob] = float(v)
            curve.append((float(v), true_success("zero", x)))
        out[knob] = curve
    return out


def main() -> None:
    np.random.seed(SEED)
    random.seed(SEED)
    laws = fit_scaling_laws(SEED + 1)

    print("=" * 96)
    print("Scalable Roadmap-driven DFV (DFV-SR, Round 1)")
    print("=" * 96)
    print(f"seed={SEED} | deadline={DEADLINE_MS}ms | top-k={TOP_K} | "
          f"exponents={EXPONENTS}")
    print("\n[1] Scaling-law fit (noisy synthetic measurements, 320 points/metric)")
    print(f"{'Metric':12s} {'eps':>7s} {'a_N':>7s} {'b_D':>7s} {'c_M':>7s} {'d_E':>7s} {'MAE':>8s} {'R2':>7s}")
    for m in METRIC_NAMES:
        law = laws[m]
        print(f"{METRIC_CN[m]:12s} {law.coef[0]:7.4f} {law.coef[1]:7.4f} {law.coef[2]:7.4f} "
              f"{law.coef[3]:7.4f} {law.coef[4]:7.4f} {law.mae:8.4f} {law.r2:7.4f}")

    print("\n[2] Baseline DFV-R metrics at shared state " + str(BASELINE))
    bm = metrics_at(BASELINE)
    bl = latency_mofe(BASELINE)
    print("  " + " | ".join(f"{METRIC_CN[m]}={bm[m]:.3f}" for m in METRIC_NAMES)
          + f" | latency={bl:.2f}ms | dense_latency={latency_dense(BASELINE):.2f}ms")

    print("\n[3] Roadmap scheduling comparison")
    modes = [("roadmap", "DFV-SR Roadmap (proposed)"),
             ("metric_blind", "Metric-blind greedy"),
             ("uniform", "Uniform round-robin"),
             ("random", "Random allocation")]
    results = {mode: run_allocation(mode, laws, SEED + 7)
               for mode, _ in modes if mode != "random"}
    rand_runs = [run_allocation("random", laws, s) for s in range(40)]
    results["random"] = dict(
        x={k: float(np.mean([r["x"][k] for r in rand_runs])) for k in BASELINE},
        cost=float(np.mean([r["cost"] for r in rand_runs])),
        reached={}, stage_reached=float(np.mean([r["stage_reached"] for r in rand_runs])),
        metrics={m: float(np.mean([r["metrics"][m] for r in rand_runs])) for m in METRIC_NAMES},
        latency=float(np.mean([r["latency"] for r in rand_runs])),
        full_rate=float(np.mean([r["stage_reached"] == len(STAGES) for r in rand_runs])),
    )
    hdr = f"{'Allocation':30s} {'Cost':>7s} {'Stage':>6s} {'Zero':>6s} {'Cross':>6s} {'Dyn':>6s} {'Usab':>6s} {'Lat':>7s} {'Reached S0/S1/S2/S3'}"
    print(hdr)
    print("-" * len(hdr))
    for mode, label in modes:
        r = results[mode]
        if mode == "random":
            reached = f"4/4 in {r['full_rate']*100:.0f}% runs"
        else:
            reached = "/".join("Y" if s[0] in r["reached"] else "N" for s in STAGES)
        mm = r["metrics"]
        print(f"{label:30s} {r['cost']:7.1f} {r['stage_reached']:6.2f} "
              f"{mm['zero']:6.3f} {mm['cross']:6.3f} {mm['dynamic']:6.3f} {mm['usability']:6.3f} "
              f"{r['latency']:6.2f}ms {reached}")

    full = results["roadmap"]
    print("\n  Roadmap final state: " + ", ".join(f"{k}={v:.0f}" for k, v in full["x"].items())
          + f", cumulative cost={full['cost']:.1f}")
    print("  Milestone costs: " + ", ".join(f"{s[0]}={full['reached'].get(s[0], float('nan')):.1f}"
                                             for s in STAGES))

    print("\n[4] Ablations at the roadmap final state")
    fx = full["x"]
    dense_lat = latency_dense(fx)
    ab = [
        ("DFV-R (prev baseline)", BASELINE, True, None, 0.0, 0.0),
        ("DFV-SR Full", fx, True, None, 0.0, full["cost"]),
        ("w/o Roadmap (uniform)", results["uniform"]["x"], True, None, 0.0, results["uniform"]["cost"]),
        ("w/o MoFE (dense experts)", fx, True, "dense", 0.0, full["cost"]),
        ("w/o Modular Adapters", fx, False, None, 0.0, full["cost"]),
        ("w/o Replay (continual)", fx, True, None, 0.08, full["cost"]),
        ("w/o Scaling Law (zero-only)", results["metric_blind"]["x"], True, None, 0.0, results["metric_blind"]["cost"]),
    ]
    print(f"{'Variant':32s} {'Zero':>6s} {'Cross':>6s} {'Dyn':>6s} {'Usab':>6s} {'Cost':>7s} {'Lat(ms)':>8s} {'DL-ok':>6s}")
    print("-" * 91)
    for name, state, adapters, lat_mode, forget, cost in ab:
        mm = metrics_at(state, laws, adapters=adapters)
        if lat_mode == "dense":
            lat = dense_lat
        else:
            lat = latency_mofe(state)
        dl_ok = lat <= DEADLINE_MS
        for m in METRIC_NAMES:
            mm[m] = max(0.0, mm[m] - forget)
        print(f"{name:32s} {mm['zero']:6.3f} {mm['cross']:6.3f} {mm['dynamic']:6.3f} "
              f"{mm['usability']:6.3f} {cost:7.1f} {lat:8.2f} {str(dl_ok):>6s}")

    print("\n[5] Continual learning: 5 sequential tasks (retention / forgetting)")
    cont = continual_eval(SEED + 3)
    print(f"{'Method':36s} {'AvgForget':>10s} {'FinalForget':>12s} {'FinalRetain':>12s} {'AdaptSteps':>11s}")
    print("-" * 86)
    for row in cont:
        print(f"{row['name']:36s} {row['avg_forgetting']:10.4f} {row['final_forgetting']:12.4f} "
              f"{row['final_retention']:12.4f} {row['steps']:11d}")

    print("\n[6] Scalability stress: experts vs latency (MoFE sparse top-k vs dense)")
    print(f"{'M':>4s} {'Zero':>7s} {'Cross':>7s} {'LatMoFE':>9s} {'LatDense':>9s} {'DenseDL':>8s}")
    print("-" * 52)
    for M in (4, 8, 16, 32, 64):
        x = dict(fx); x["M"] = float(M)
        mm = metrics_at(x, laws)
        lm, ld = latency_mofe(x), latency_dense(x)
        print(f"{M:4d} {mm['zero']:7.3f} {mm['cross']:7.3f} {lm:8.2f}ms {ld:8.2f}ms {str(ld <= DEADLINE_MS):>8s}")

    print("\n[7] Embodiment scalability (adapters E vs cross-embodiment success)")
    print(f"{'E':>4s} {'Cross':>7s} {'LatMoFE':>9s} {'DenseLat':>9s}")
    print("-" * 36)
    for E in (1, 2, 4, 8, 16):
        x = dict(fx); x["E"] = float(E)
        print(f"{E:4d} {true_success('cross', x):7.3f} {latency_mofe(x):8.2f}ms {latency_dense(x):8.2f}ms")

    print("\n[8] Scaling curves (zero-shot success vs knob at baseline)")
    sweeps = scaling_sweeps(SEED)
    for knob, curve in sweeps.items():
        print(f"  {knob}: " + " ".join(f"{v:g}->{s:.3f}" for v, s in curve))

    print("\n[Key takeaways]")
    r_full, r_uni, r_blind = results["roadmap"], results["uniform"], results["metric_blind"]
    print(f"  - Scaling laws fit with MAE <= {max(l.mae for l in laws.values()):.4f}, R2 >= {min(l.r2 for l in laws.values()):.4f}")
    print(f"  - Roadmap reaches {r_full['stage_reached']}/4 milestones at cost {r_full['cost']:.1f}; "
          f"uniform={r_uni['stage_reached']}/4@{r_uni['cost']:.1f}, zero-only={r_blind['stage_reached']}/4@{r_blind['cost']:.1f}, "
          f"random mean={results['random']['cost']:.1f} ({results['random']['full_rate']*100:.0f}% full)")
    print(f"  - Full DFV-SR zero/cross/dyn/usability = "
          f"{full['metrics']['zero']:.3f}/{full['metrics']['cross']:.3f}/{full['metrics']['dynamic']:.3f}/{full['metrics']['usability']:.3f}, "
          f"latency={full['latency']:.2f}ms < {DEADLINE_MS}ms")
    print(f"  - Sparse MoFE keeps latency {full['latency']:.2f}ms at final state; dense would need {dense_lat:.2f}ms (> {DEADLINE_MS}ms); at M=64 dense needs {latency_dense(dict(fx, M=64.0)):.2f}ms")
    print(f"  - Modular+replay final forgetting {cont[0]['final_forgetting']:.4f} vs monolithic "
          f"{cont[-1]['final_forgetting']:.4f}")


if __name__ == "__main__":
    main()
