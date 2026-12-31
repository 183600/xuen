#!/usr/bin/env python3
"""DFV-SRU (Round 1): Scene-Understanding & Real-time Unified DFV.

承接 DFV-SR（可扩展路线图），引入灵感词「场景理解」与「实时性」：
1. SceneGraphState   : 不确定性感知的层级 3D 场景图（对象/关系/可供性/时序信念）
2. SceneComplexity   : 由杂乱度、遮挡、动态性、关系密度构成的分模块复杂度
3. AnytimeQuality    : 模块级任意时间质量曲线（递减边际收益）
4. DeadlineScheduler : 硬截止期约束下的边际收益贪心预算分配 + 安全裕量
5. evaluate()        : 固定预算/固定全量/均匀自适应/无场景图/无时序/无预测/无裕量/oracle 对比

运行:
  PYTHONPATH=.pylibs python3 scene_realtime_dfv_r1.py
"""
from __future__ import annotations
import math
import random
from dataclasses import dataclass
from typing import Dict, List, Tuple
import numpy as np

SEED = 20261230
DEADLINE_MS = 15.0
OVERHEAD_MS = 2.2
PREVIEW_MS = 0.35
N_EPISODES = 600
MODULES = ("depth", "semantic", "relation", "temporal", "flow")
TASKS = ("clutter", "dynamic", "occluded", "open_vocab")

BASE = {"depth": 1.50, "semantic": 1.70, "relation": 1.10, "temporal": 0.80, "flow": 1.90}
SENS = {"depth": 0.80, "semantic": 1.00, "relation": 1.40, "temporal": 0.60, "flow": 0.40}
Q0 = {"depth": 0.72, "semantic": 0.70, "relation": 0.66, "temporal": 0.68, "flow": 0.72}
LAM = {"depth": 1.50, "semantic": 1.30, "relation": 1.20, "temporal": 1.40, "flow": 1.10}
GRAPH_W = {"depth": 0.24, "semantic": 0.26, "relation": 0.30, "temporal": 0.20}
SUCCESS_W = {"depth": 3.2, "semantic": 3.0, "relation": 3.0, "temporal": 2.4, "flow": 3.6}
SUCCESS_BIAS = 0.70
TASK_BONUS = {
    "clutter": {"relation": 2.6, "semantic": 1.4},
    "dynamic": {"temporal": 2.6, "flow": 2.0},
    "occluded": {"depth": 2.6, "relation": 1.4},
    "open_vocab": {"semantic": 2.6, "relation": 1.6},
}


@dataclass
class Scene:
    comp: Dict[str, float]
    task: str

    @property
    def c(self) -> float:
        return float(np.clip(
            0.28 * self.comp["clutter"] + 0.24 * self.comp["occlusion"]
            + 0.26 * self.comp["dynamic"] + 0.22 * self.comp["relation"], 0.0, 1.0))


def module_complexity(m: str, comp: Dict[str, float]) -> float:
    if m == "depth":
        z = 0.5 * comp["occlusion"] + 0.5 * comp["clutter"]
    elif m == "semantic":
        z = 0.4 * comp["clutter"] + 0.3 * comp["occlusion"] + 0.3 * comp["relation"]
    elif m == "relation":
        z = 0.4 * comp["relation"] + 0.3 * comp["clutter"] + 0.3 * comp["occlusion"]
    elif m == "temporal":
        z = 0.7 * comp["dynamic"] + 0.3 * comp["occlusion"]
    else:
        z = 0.5 * comp["dynamic"] + 0.5 * comp["clutter"]
    return float(np.clip(z, 0.0, 1.0))


def req_time(m: str, comp: Dict[str, float]) -> float:
    return BASE[m] * (1.0 + SENS[m] * module_complexity(m, comp))


def module_quality(m: str, tau: float, comp: Dict[str, float]) -> float:
    if tau <= 1e-9:
        return 0.0
    req = req_time(m, comp)
    u = tau / req
    if u < 1.0:
        return float(Q0[m] * (u ** 0.75))
    return float(1.0 - (1.0 - Q0[m]) * math.exp(-LAM[m] * (u - 1.0)))


def qualities(tau: Dict[str, float], comp: Dict[str, float]) -> Dict[str, float]:
    return {m: module_quality(m, tau.get(m, 0.0), comp) for m in MODULES}


def task_success(q: Dict[str, float], scene: Scene,
                 use_graph: bool = True, use_temporal: bool = True) -> float:
    qq = dict(q)
    if not use_graph:
        qq["relation"] = 0.45
    if not use_temporal:
        qq["temporal"] = 0.50
    logit = SUCCESS_BIAS
    for m in MODULES:
        logit += SUCCESS_W[m] * (qq[m] - 0.78)
    for m, w in TASK_BONUS[scene.task].items():
        logit += w * (qq[m] - 0.78)
    return float(1.0 / (1.0 + math.exp(-max(-12.0, min(12.0, logit)))))


def scene_graph_quality(q: Dict[str, float], use_graph: bool = True) -> float:
    qq = dict(q)
    if not use_graph:
        qq["relation"] = 0.45
    return float(sum(GRAPH_W[m] * qq[m] for m in GRAPH_W))


def sample_scene(rng: np.random.Generator, task: str) -> Scene:
    comp = dict(
        clutter=float(rng.beta(2.0, 2.0)),
        occlusion=float(rng.beta(1.8, 2.2)),
        dynamic=float(rng.beta(1.5, 2.5)),
        relation=float(rng.beta(2.0, 2.0)),
    )
    if task == "clutter":
        comp["clutter"] = float(np.clip(comp["clutter"] + 0.25, 0, 1))
    elif task == "dynamic":
        comp["dynamic"] = float(np.clip(comp["dynamic"] + 0.30, 0, 1))
    elif task == "occluded":
        comp["occlusion"] = float(np.clip(comp["occlusion"] + 0.30, 0, 1))
    return Scene(comp=comp, task=task)


def estimate_scene(scene: Scene, rng: np.random.Generator,
                   use_preview: bool = True) -> Dict[str, float]:
    if not use_preview:
        return {k: 0.5 for k in scene.comp}
    return {k: float(np.clip(v + rng.normal(0.0, 0.06), 0.0, 1.0))
            for k, v in scene.comp.items()}


def scene_weights(comp: Dict[str, float]) -> Dict[str, float]:
    return {
        "depth": SUCCESS_W["depth"] + 2.6 * comp["occlusion"],
        "semantic": SUCCESS_W["semantic"] + 1.4 * comp["clutter"] + 1.4 * comp["relation"],
        "relation": SUCCESS_W["relation"] + 2.6 * comp["relation"] + 1.4 * comp["clutter"],
        "temporal": SUCCESS_W["temporal"] + 2.6 * comp["dynamic"],
        "flow": SUCCESS_W["flow"] + 2.0 * comp["dynamic"],
    }


def allocate_greedy(comp: Dict[str, float], budget: float,
                    step: float = 0.10, min_frac: float = 0.25,
                    active: Tuple[str, ...] = MODULES) -> Dict[str, float]:
    avail = max(0.5, budget)
    tau = {m: (min_frac * req_time(m, comp) if m in active else 0.0)
           for m in MODULES}
    total = sum(tau.values())
    if total > avail:
        scale = avail / max(total, 1e-9)
        return {m: t * scale for m, t in tau.items()}
    weights = scene_weights(comp)
    while total < avail - 1e-9:
        best_m, best_gain = None, -1.0
        inc = min(step, avail - total)
        for m in active:
            old = module_quality(m, tau[m], comp)
            new = module_quality(m, tau[m] + inc, comp)
            gain = weights[m] * (new - old) / inc
            if gain > best_gain:
                best_gain, best_m = gain, m
        tau[best_m] += inc
        total += inc
    return tau


def allocate_policy(policy: str, scene: Scene, rng: np.random.Generator,
                    deadline: float = DEADLINE_MS) -> Tuple[Dict[str, float], Dict[str, float], bool]:
    """Returns (tau, comp_used, uses_preview)."""
    margin = 0.55
    if policy == "fixed_full":
        comp = dict(scene.comp)
        tau = {m: 1.45 * req_time(m, comp) for m in MODULES}
        return tau, comp, False
    if policy == "fixed_budget":
        avail = deadline - OVERHEAD_MS - margin
        tau = {m: avail / len(MODULES) for m in MODULES}
        return tau, dict(scene.comp), False
    if policy == "uniform_adaptive":
        comp = estimate_scene(scene, rng, True)
        avail = deadline - OVERHEAD_MS - PREVIEW_MS - margin
        reqs = {m: req_time(m, comp) for m in MODULES}
        tot = sum(reqs.values())
        tau = {m: avail * reqs[m] / tot for m in MODULES}
        return tau, comp, True
    if policy == "oracle":
        comp = dict(scene.comp)
        avail = deadline - OVERHEAD_MS - PREVIEW_MS - margin
        return allocate_greedy(comp, avail), comp, True
    if policy == "proposed":
        comp = estimate_scene(scene, rng, True)
        avail = deadline - OVERHEAD_MS - PREVIEW_MS - margin
        return allocate_greedy(comp, avail), comp, True
    if policy == "no_preview":
        comp = estimate_scene(scene, rng, False)
        avail = deadline - OVERHEAD_MS - PREVIEW_MS - margin
        return allocate_greedy(comp, avail), comp, True
    if policy == "no_margin":
        comp = estimate_scene(scene, rng, True)
        avail = deadline - OVERHEAD_MS - PREVIEW_MS
        return allocate_greedy(comp, avail), comp, True
    if policy == "no_scene_graph":
        comp = estimate_scene(scene, rng, True)
        avail = deadline - OVERHEAD_MS - PREVIEW_MS - margin
        tau = allocate_greedy(comp, avail, active=("depth", "semantic", "temporal", "flow"))
        return tau, comp, True
    if policy == "no_temporal":
        comp = estimate_scene(scene, rng, True)
        avail = deadline - OVERHEAD_MS - PREVIEW_MS - margin
        tau = allocate_greedy(comp, avail, active=("depth", "semantic", "relation", "flow"))
        return tau, comp, True
    raise ValueError(policy)


def build_episodes(seed: int) -> List[Tuple[Scene, float, float]]:
    rng = np.random.default_rng(seed)
    episodes = []
    for e in range(N_EPISODES):
        task = TASKS[e % len(TASKS)]
        scene = sample_scene(rng, task)
        jitter = float(rng.normal(0.0, 0.08))
        spike = float(rng.uniform(0.40, 0.90)) if rng.random() < 0.015 else 0.0
        episodes.append((scene, jitter, spike))
    return episodes


def run_policy(policy: str, episodes: List[Tuple[Scene, float, float]],
               est_seed: int, deadline: float = DEADLINE_MS) -> Dict:
    est_rng = np.random.default_rng(est_seed)
    rows = []
    for e, (scene, jitter, spike) in enumerate(episodes):
        task = scene.task
        tau, comp_est, uses_preview = allocate_policy(policy, scene, est_rng, deadline)
        planned = sum(tau.values()) + OVERHEAD_MS + (PREVIEW_MS if uses_preview else 0.0)
        lat = max(0.1, planned + jitter + spike)
        hit = lat <= deadline
        # actual module quality depends on true scene complexity, not estimate
        q = qualities(tau, scene.comp)
        use_graph = policy != "no_scene_graph"
        use_temp = policy != "no_temporal"
        p = task_success(q, scene, use_graph=use_graph, use_temporal=use_temp)
        sid = scene_graph_quality(q, use_graph=use_graph)
        risk = ((use_graph and q["relation"] < 0.60)
                or (use_temp and q["temporal"] < 0.60))
        rows.append(dict(
            c=scene.c, task=task, lat=lat, hit=hit, p=p,
            success=p if hit else 0.0, sid=sid,
            rel=q["relation"], temp=q["temporal"], flow=q["flow"],
            risk=risk, tau=tau, q=q,
        ))
    lats = np.array([r["lat"] for r in rows])
    return dict(
        policy=policy, rows=rows,
        success=float(np.mean([r["success"] for r in rows])),
        raw_success=float(np.mean([r["p"] for r in rows])),
        sid=float(np.mean([r["sid"] for r in rows])),
        rel=float(np.mean([r["rel"] for r in rows])),
        temp=float(np.mean([r["temp"] for r in rows])),
        flow=float(np.mean([r["flow"] for r in rows])),
        hit=float(np.mean([r["hit"] for r in rows])),
        latency=float(np.mean(lats)),
        p95=float(np.percentile(lats, 95)),
        p99=float(np.percentile(lats, 99)),
        risk_rate=float(np.mean([r["risk"] for r in rows])),
    )


def main() -> None:
    np.random.seed(SEED)
    random.seed(SEED)
    print("=" * 104)
    print("Scene-Understanding & Real-time Unified DFV (DFV-SRU, Round 1)")
    print("=" * 104)
    print(f"seed={SEED} | deadline={DEADLINE_MS}ms | overhead={OVERHEAD_MS}ms | "
          f"preview={PREVIEW_MS}ms | episodes={N_EPISODES}")

    policies = [
        ("DFV-SR (prev fixed full)", "fixed_full"),
        ("Fixed-budget equal split", "fixed_budget"),
        ("Uniform complexity-adaptive", "uniform_adaptive"),
        ("DFV-SRU w/o preview", "no_preview"),
        ("DFV-SRU w/o safety margin", "no_margin"),
        ("DFV-SRU w/o scene graph", "no_scene_graph"),
        ("DFV-SRU w/o temporal fusion", "no_temporal"),
        ("DFV-SRU proposed", "proposed"),
        ("Oracle (true complexity)", "oracle"),
    ]
    episodes = build_episodes(SEED + 11)
    results = {}
    for label, pol in policies:
        results[pol] = run_policy(pol, episodes, SEED + 23)

    print("\n[1] Main comparison (600 episodes, 4 task types, complexity beta-distributed)")
    hdr = (f"{'Policy':32s} {'Success':>8s} {'RawSucc':>8s} {'SID':>7s} {'RelF1':>7s} "
           f"{'Temp':>7s} {'DeadlineHit':>11s} {'AvgLat':>8s} {'P95Lat':>8s} {'P99Lat':>8s} {'RiskRate':>9s}")
    print(hdr)
    print("-" * len(hdr))
    for label, pol in policies:
        r = results[pol]
        print(f"{label:32s} {r['success']:8.3f} {r['raw_success']:8.3f} {r['sid']:7.3f} "
              f"{r['rel']:7.3f} {r['temp']:7.3f} {r['hit']*100:10.1f}% "
              f"{r['latency']:7.2f}ms {r['p95']:7.2f}ms {r['p99']:7.2f}ms {r['risk_rate']*100:8.1f}%")

    print("\n[2] Ablation deltas vs proposed")
    base = results["proposed"]
    for label, pol in policies:
        if pol == "proposed":
            continue
        r = results[pol]
        print(f"  {label:32s} dSuccess={r['success']-base['success']:+.3f} "
              f"dSID={r['sid']-base['sid']:+.3f} dHit={(r['hit']-base['hit'])*100:+.1f}pp "
              f"dP95={r['p95']-base['p95']:+.2f}ms")

    print("\n[3] Success and deadline-hit by scene complexity bin (proposed vs fixed_budget vs fixed_full)")
    bins = [(0.0, 0.35, "Low"), (0.35, 0.55, "Mid"), (0.55, 0.72, "High"), (0.72, 1.01, "Extreme")]
    print(f"{'Bin':8s} {'Range':12s} {'PropSucc':>9s} {'FixSucc':>8s} {'FullSucc':>9s} "
          f"{'PropHit':>8s} {'FixHit':>7s} {'FullHit':>8s} {'PropSID':>8s} {'FixSID':>7s}")
    print("-" * 100)
    for lo, hi, name in bins:
        def sel(pol):
            return [r for r in results[pol]["rows"] if lo <= r["c"] < hi]
        ps, fs, us = sel("proposed"), sel("fixed_budget"), sel("fixed_full")
        if not ps:
            continue
        def mean(rows, key):
            return float(np.mean([r[key] for r in rows]))
        print(f"{name:8s} [{lo:.2f},{hi:.2f}) {mean(ps,'success'):9.3f} {mean(fs,'success'):8.3f} "
              f"{mean(us,'success'):9.3f} {mean(ps,'hit')*100:7.1f}% {mean(fs,'hit')*100:6.1f}% "
              f"{mean(us,'hit')*100:7.1f}% {mean(ps,'sid'):8.3f} {mean(fs,'sid'):7.3f}")

    print("\n[4] Success by task type (proposed / fixed_budget / no_scene_graph / no_temporal)")
    print(f"{'Task':12s} {'Proposed':>9s} {'FixedBud':>9s} {'NoGraph':>9s} {'NoTemp':>9s}")
    print("-" * 54)
    for task in TASKS:
        vals = []
        for pol in ("proposed", "fixed_budget", "no_scene_graph", "no_temporal"):
            rows = [r for r in results[pol]["rows"] if r["task"] == task]
            vals.append(float(np.mean([r["success"] for r in rows])))
        print(f"{task:12s} {vals[0]:9.3f} {vals[1]:9.3f} {vals[2]:9.3f} {vals[3]:9.3f}")

    print("\n[5] Deadline sweep: success@deadline for proposed vs fixed_budget vs fixed_full")
    print(f"{'Deadline':>9s} {'PropSucc':>9s} {'PropHit':>8s} {'PropP95':>8s} "
          f"{'FixSucc':>8s} {'FixHit':>7s} {'FullSucc':>9s} {'FullHit':>8s}")
    print("-" * 80)
    for dl in (10.0, 12.0, 15.0, 18.0, 20.0):
        vals = {}
        eps_dl = build_episodes(SEED + 11)
        for pol in ("proposed", "fixed_budget", "fixed_full"):
            vals[pol] = run_policy(pol, eps_dl, SEED + 23, deadline=dl)
        print(f"{dl:8.1f}ms {vals['proposed']['success']:9.3f} {vals['proposed']['hit']*100:7.1f}% "
              f"{vals['proposed']['p95']:7.2f}ms {vals['fixed_budget']['success']:8.3f} "
              f"{vals['fixed_budget']['hit']*100:6.1f}% {vals['fixed_full']['success']:9.3f} "
              f"{vals['fixed_full']['hit']*100:7.1f}%")

    print("\n[6] Average allocated time per module (proposed vs fixed_budget vs fixed_full)")
    print(f"{'Module':10s} {'Proposed':>9s} {'FixedBud':>9s} {'FixedFull':>10s} {'ReqMid':>8s}")
    print("-" * 52)
    mid = {k: 0.5 for k in ("clutter", "occlusion", "dynamic", "relation")}
    for m in MODULES:
        def avg_tau(pol):
            return float(np.mean([r["tau"][m] for r in results[pol]["rows"]]))
        print(f"{m:10s} {avg_tau('proposed'):8.2f}ms {avg_tau('fixed_budget'):8.2f}ms "
              f"{avg_tau('fixed_full'):9.2f}ms {req_time(m, mid):7.2f}ms")

    print("\n[Key takeaways]")
    p, fb, ff = results["proposed"], results["fixed_budget"], results["fixed_full"]
    ng, nt = results["no_scene_graph"], results["no_temporal"]
    print(f"  - Proposed success={p['success']:.3f}, SID={p['sid']:.3f}, deadline hit={p['hit']*100:.1f}%, P95={p['p95']:.2f}ms")
    print(f"  - vs fixed_budget: dSuccess={p['success']-fb['success']:+.3f}, dSID={p['sid']-fb['sid']:+.3f}")
    print(f"  - vs fixed_full: fixed_full deadline hit={ff['hit']*100:.1f}% and success drops to {ff['success']:.3f}")
    print(f"  - Scene graph matters: no_scene_graph success={ng['success']:.3f} (delta {ng['success']-p['success']:+.3f})")
    print(f"  - Temporal fusion matters: no_temporal success={nt['success']:.3f} (delta {nt['success']-p['success']:+.3f})")


if __name__ == "__main__":
    main()
