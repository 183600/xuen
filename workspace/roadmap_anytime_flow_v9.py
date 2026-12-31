#!/usr/bin/env python3
"""Roadmap-Anytime Speculative Flow (RASF, Round 9).

承接第 8 轮 Depth-Flow-Vocab (DFV)，引入灵感词「实时推理」与「技术路线图」：
1. SpeculativeFlowVerifier : 1-NFE 蒸馏草稿 + 二阶缺陷验证器 (a posteriori certificate)
2. RoadmapScheduler        : 任务里程碑路线图 -> 分阶段容差/算力预算调度
3. AnytimeFlowSolver       : 草稿 -> RK4 升级阶梯 + 截止期护栏, 随时可返回最优解
4. evaluate()              : 多基线 / 消融 / 宏观部署路线图认证
5. 输出报告 -> roadmap_anytime_flow_v9_out.txt

运行:
  PYTHONPATH=.pylibs python roadmap_anytime_flow_v9.py
"""
from dataclasses import dataclass
from typing import Dict, List, Tuple
import numpy as np

SEED = 20261230
D = 6
LAM = 0.8
SWIRL = 0.1
GAMMA_LO, GAMMA_HI = 0.3, 1.0

DEADLINE_MS = 10.0      # 100 Hz control deadline
OVERHEAD_MS = 1.5       # perception -> policy dispatch overhead
NFE_MS = 0.32           # ms per velocity-field forward pass

TICKS_PER_EPISODE = 40
N_EPISODES = 120
PHASES = ("transit", "pre_contact", "contact")
PHASE_TOL = {"transit": 0.40, "pre_contact": 0.04, "contact": 0.002}
PHASE_FRACTION = {"transit": 0.80, "pre_contact": 0.10, "contact": 0.10}
# stage tolerance -> phase tolerances scale (transit loose, contact tight)
STAGE_SCALE = {"transit": 7.5, "pre_contact": 1.0, "contact": 0.05}
ALPHA = 0.5             # conservative calibration of draft defect

# Offline-calibrated certified error bounds (p99 per fidelity tier)
CERT_BOUND = {"rk4_1": 0.024, "rk4_2": 0.0015, "rk4_4": 0.0001}
STEPS = {"rk4_1": 1, "rk4_2": 2, "rk4_4": 4}
NFE = {"rk4_1": 4, "rk4_2": 8, "rk4_4": 16}


def latency_ms(nfe: int) -> float:
    return OVERHEAD_MS + NFE_MS * nfe


def velocity(x: np.ndarray, t: float, g: np.ndarray, gamma: np.ndarray) -> np.ndarray:
    """Analytic stand-in for the conditional rectified-flow velocity field."""
    return (-LAM * (x - g)
            + gamma * np.tanh(x) * np.cos(np.pi * t)
            + SWIRL * np.roll(x, 2, axis=1))


def rk4_rollout(x0: np.ndarray, n: int, g: np.ndarray, gamma: np.ndarray) -> np.ndarray:
    dt = 1.0 / n
    x, t = x0.copy(), 0.0
    for _ in range(n):
        k1 = velocity(x, t, g, gamma)
        k2 = velocity(x + 0.5 * dt * k1, t + 0.5 * dt, g, gamma)
        k3 = velocity(x + 0.5 * dt * k2, t + 0.5 * dt, g, gamma)
        k4 = velocity(x + dt * k3, t + dt, g, gamma)
        x = x + (dt / 6.0) * (k1 + 2 * k2 + 2 * k3 + k4)
        t += dt
    return x


def draft_distilled(x0: np.ndarray, g: np.ndarray, gamma: np.ndarray) -> np.ndarray:
    """Simulated 1-NFE consistency distillate (quality matches 2nd-order midpoint)."""
    v0 = velocity(x0, 0.0, g, gamma)
    return x0 + velocity(x0 + 0.5 * v0, 0.5, g, gamma)


def draft_certificate(x0: np.ndarray, xd: np.ndarray, g: np.ndarray,
                      gamma: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """A posteriori trapezoidal defect -> conservative error estimate."""
    v0 = velocity(x0, 0.0, g, gamma)
    v1 = velocity(xd, 1.0, g, gamma)
    defect = np.linalg.norm(xd - (x0 + 0.5 * (v0 + v1)), axis=1)
    return defect, ALPHA * defect


@dataclass
class Tier:
    name: str
    nfe: int
    bound: float


LADDER: List[Tier] = [
    Tier("rk4_1", NFE["rk4_1"], CERT_BOUND["rk4_1"]),
    Tier("rk4_2", NFE["rk4_2"], CERT_BOUND["rk4_2"]),
    Tier("rk4_4", NFE["rk4_4"], CERT_BOUND["rk4_4"]),
]


def phase_of_spectrum(T: int) -> np.ndarray:
    idx = np.arange(T) / T
    p = np.empty(T, dtype=object)
    c1 = PHASE_FRACTION["transit"]
    c2 = c1 + PHASE_FRACTION["pre_contact"]
    p[idx < c1] = "transit"
    p[(idx >= c1) & (idx < c2)] = "pre_contact"
    p[idx >= c2] = "contact"
    return p


def pick_tier(tol: float) -> Tier:
    """Roadmap scheduler: smallest certified fidelity fitting the tolerance."""
    for t in LADDER:
        if t.bound <= tol:
            return t
    return LADDER[-1]


def deadline_guard(x: np.ndarray, nfe: np.ndarray, lat: np.ndarray,
                   fallback_x: np.ndarray, fallback_nfe: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Any-time guard: if next tier would blow the deadline, return best so far."""
    bad = lat > DEADLINE_MS + 1e-9
    if bad.any():
        x[bad] = fallback_x[bad]
        nfe[bad] = fallback_nfe[bad]
        lat[bad] = latency_ms(int(fallback_nfe[bad][0])) if bad.sum() else lat[bad]
    return x, nfe, lat


def simulate(variant: str, x0: np.ndarray, g: np.ndarray, gamma: np.ndarray,
             phases: np.ndarray, tol_map: Dict[str, float], deadline: float) -> Dict[str, np.ndarray]:
    N = x0.shape[0]
    tol = np.array([tol_map[p] for p in phases])
    x = np.zeros_like(x0)
    nfe = np.zeros(N, dtype=int)
    lat = np.zeros(N)

    if variant == "fixed_rk4_10":
        x = rk4_rollout(x0, 10, g, gamma)
        nfe[:] = 40
        lat[:] = latency_ms(40)
    elif variant == "distilled_1nfe":
        x = draft_distilled(x0, g, gamma)
        nfe[:] = 1
        lat[:] = latency_ms(1)
    elif variant == "fixed_rk4_1":
        x = rk4_rollout(x0, 1, g, gamma)
        nfe[:] = 4
        lat[:] = latency_ms(4)
    elif variant == "speculative_fixed":
        xd = draft_distilled(x0, g, gamma)
        _, pred = draft_certificate(x0, xd, g, gamma)
        acc = pred <= tol_map["transit"]
        x = xd.copy()
        nfe[:] = np.where(acc, 2, 6)
        if (~acc).any():
            x[~acc] = rk4_rollout(x0[~acc], 1, g[~acc], gamma[~acc])
        lat[:] = latency_ms(2)
        lat[~acc] = latency_ms(6)
    elif variant == "roadmap_no_spec":
        for ph in PHASES:
            m = phases == ph
            if not m.any():
                continue
            tier = pick_tier(tol_map[ph])
            x[m] = rk4_rollout(x0[m], STEPS[tier.name], g[m], gamma[m])
            nfe[m] = tier.nfe
            lat[m] = latency_ms(tier.nfe)
    elif variant == "rasf_full":
        # transit: speculative draft + a posteriori certificate
        tr = phases == "transit"
        if tr.any():
            xd = draft_distilled(x0[tr], g[tr], gamma[tr])
            _, pred = draft_certificate(x0[tr], xd, g[tr], gamma[tr])
            acc = pred <= tol_map["transit"]
            xtr = xd.copy()
            ntr = np.full(tr.sum(), 2, dtype=int)
            ltr = np.full(tr.sum(), latency_ms(2))
            if (~acc).any():
                xtr[~acc] = rk4_rollout(x0[tr][~acc], 1, g[tr][~acc], gamma[tr][~acc])
                ntr[~acc] = 6
                ltr[~acc] = latency_ms(6)
            x[tr], nfe[tr], lat[tr] = xtr, ntr, ltr
        # critical phases: roadmap-certified tier
        for ph in ("pre_contact", "contact"):
            m = phases == ph
            if not m.any():
                continue
            tier = pick_tier(tol_map[ph])
            x[m] = rk4_rollout(x0[m], STEPS[tier.name], g[m], gamma[m])
            nfe[m] = tier.nfe
            lat[m] = latency_ms(tier.nfe)
        # budget guard: keep last certified cheaper solution if deadline exceeded
        if (lat > deadline + 1e-9).any():
            # hypothetical cheaper fallback: last roadmap tier one step down
            for ph in ("pre_contact", "contact"):
                m = (phases == ph) & (lat > deadline + 1e-9)
                if m.any():
                    tier = pick_tier(tol_map[ph])
                    idx = LADDER.index(tier)
                    if idx > 0:
                        fb = LADDER[idx - 1]
                        x[m] = rk4_rollout(x0[m], STEPS[fb.name], g[m], gamma[m])
                        nfe[m] = fb.nfe
                        lat[m] = latency_ms(fb.nfe)
    elif variant == "oracle_full_anytime":
        # same as RASF but with certified full ladder (no draft); reference upper bound
        for ph in PHASES:
            m = phases == ph
            if not m.any():
                continue
            tier = pick_tier(tol_map[ph])
            x[m] = rk4_rollout(x0[m], STEPS[tier.name], g[m], gamma[m])
            nfe[m] = tier.nfe
            lat[m] = latency_ms(tier.nfe)
    else:
        raise ValueError(variant)

    # Any-time deadline guard (only anytime variants degrade gracefully)
    if variant in ("rasf_full", "oracle_full_anytime"):
        over = lat > deadline + 1e-9
        if over.any():
            x[over] = rk4_rollout(x0[over], 1, g[over], gamma[over])
            nfe[over] = 4
            lat[over] = latency_ms(4)

    return {"x": x, "nfe": nfe, "lat": lat, "tol": tol}


def evaluate(variant: str, x0: np.ndarray, g: np.ndarray, gamma: np.ndarray,
             phases: np.ndarray, fine: np.ndarray,
             tol_map: Dict[str, float], deadline: float) -> Dict:
    out = simulate(variant, x0, g, gamma, phases, tol_map, deadline)
    x, nfe, lat, tol = out["x"], out["nfe"], out["lat"], out["tol"]
    err = np.linalg.norm(x - fine, axis=1)
    tick_ok = err <= tol
    dl_ok = lat <= deadline + 1e-9
    T = TICKS_PER_EPISODE
    ep_tick_rate = tick_ok.reshape(-1, T).mean(axis=1)
    ep_dl = dl_ok.reshape(-1, T).all(axis=1)
    task_ok = (ep_tick_rate >= 0.95) & ep_dl
    return {
        "tick_success": float(tick_ok.mean()),
        "task_success": float(task_ok.mean()),
        "deadline_ok": float(dl_ok.mean()),
        "latency_mean": float(lat.mean()),
        "latency_p99": float(np.percentile(lat, 99)),
        "nfe_mean": float(nfe.mean()),
        "err_mean": float(err.mean()),
    }


VARIANTS = [
    ("fixed_rk4_10", "B1 DFV-R8 fixed RK4(H=10)"),
    ("distilled_1nfe", "B2 distilled 1-NFE"),
    ("fixed_rk4_1", "B3 fixed RK4(H=1)"),
    ("speculative_fixed", "B4 speculative fixed threshold"),
    ("roadmap_no_spec", "B5 roadmap w/o speculation"),
    ("rasf_full", "B6 RASF full"),
]

STAGES = [
    ("S0 simulation", 0.20, 20.0),
    ("S1 tabletop static", 0.08, 15.0),
    ("S2 dynamic clutter", 0.03, 10.0),
    ("S3 open-world", 0.005, 10.0),
]


def build_batch(seed: int):
    rng = np.random.default_rng(seed)
    E, T = N_EPISODES, TICKS_PER_EPISODE
    g = rng.normal(0.0, 0.5, (E, D))
    gamma = rng.uniform(GAMMA_LO, GAMMA_HI, (E, 1))
    x0 = rng.normal(0.0, 1.0, (E, T, D))
    g_b = np.repeat(g[:, None, :], T, axis=1).reshape(E * T, D)
    gamma_b = np.repeat(gamma[:, None, :], T, axis=1).reshape(E * T, 1)
    x0_b = x0.reshape(E * T, D)
    phases = np.tile(phase_of_spectrum(T), E)
    fine = rk4_rollout(x0_b, 200, g_b, gamma_b)
    return x0_b, g_b, gamma_b, phases, fine


def calibrate(seed: int) -> None:
    rng = np.random.default_rng(seed)
    N = 3000
    g = rng.normal(0.0, 0.5, (N, D))
    gamma = rng.uniform(GAMMA_LO, GAMMA_HI, (N, 1))
    x0 = rng.normal(0.0, 1.0, (N, D))
    fine = rk4_rollout(x0, 200, g, gamma)
    drafts = draft_distilled(x0, g, gamma)
    _, pred = draft_certificate(x0, drafts, g, gamma)
    me = np.linalg.norm(drafts - fine, axis=1)
    ratio = float(np.percentile(me / np.maximum(pred, 1e-9), 95))
    print(f"[calibration] draft_actual/pred p95 = {ratio:.3f} (ALPHA={ALPHA})")
    for name, n in (("rk4_1", 1), ("rk4_2", 2), ("rk4_4", 4)):
        e = np.linalg.norm(rk4_rollout(x0, n, g, gamma) - fine, axis=1)
        print(f"[calibration] {name:6s} p99 err = {np.percentile(e, 99):.5f} "
              f"(certified bound = {CERT_BOUND[name]:.5f})")


def stage_tol_map(stage_tol: float) -> Dict[str, float]:
    return {ph: stage_tol * STAGE_SCALE[ph] for ph in PHASES}


def main() -> None:
    np.random.seed(SEED)
    calibrate(SEED + 1)
    x0, g, gamma, phases, fine = build_batch(SEED)
    label = dict(VARIANTS)

    rows = [dict(evaluate(v, x0, g, gamma, phases, fine, PHASE_TOL, DEADLINE_MS), name=v)
            for v, _ in VARIANTS]

    print("=" * 112)
    print("Roadmap-Anytime Speculative Flow (RASF, Round 9)")
    print("=" * 112)
    print(f"Episodes: {N_EPISODES} x {TICKS_PER_EPISODE} ticks @100Hz | "
          f"deadline={DEADLINE_MS}ms | overhead={OVERHEAD_MS}ms | NFE={NFE_MS}ms")
    print(f"Phase tolerances: {PHASE_TOL} | ratios: {PHASE_FRACTION}")
    print()
    hdr = f"{'Variant':38s} {'TickSucc':>9s} {'TaskSucc':>9s} {'DL-ok':>7s} {'LatMean':>8s} {'LatP99':>8s} {'NFE':>6s} {'ErrMean':>8s}"
    print(hdr)
    print("-" * len(hdr))
    for r in rows:
        print(f"{label[r['name']]:38s} {r['tick_success']:9.3f} {r['task_success']:9.3f} "
              f"{r['deadline_ok']:7.3f} {r['latency_mean']:7.2f}ms {r['latency_p99']:7.2f}ms "
              f"{r['nfe_mean']:6.1f} {r['err_mean']:8.4f}")

    print("\n[Macro deployment roadmap certification: task success under stage tolerance/deadline]")
    print(f"{'Stage':22s} {'tol':>7s} {'dl_ms':>6s} | " +
          " | ".join(f"{label[r['name']][:11]:>11s}" for r in rows))
    print("-" * 118)
    for sname, stol, sdl in STAGES:
        tmap = stage_tol_map(stol)
        cells = []
        for v, _ in VARIANTS:
            r = evaluate(v, x0, g, gamma, phases, fine, tmap, sdl)
            cells.append(f"{r['task_success']:11.3f}")
        print(f"{sname:22s} {stol:7.3f} {sdl:6.1f} | " + " | ".join(cells))

    r = {x["name"]: x for x in rows}
    print("\n[Key takeaways]")
    print(f"  - Deadline adherence @100Hz: fixed RK4(H=10) DL-ok={r['fixed_rk4_10']['deadline_ok']:.2f} "
          f"(lat {r['fixed_rk4_10']['latency_mean']:.1f}ms); RASF DL-ok={r['rasf_full']['deadline_ok']:.2f} "
          f"(p99 {r['rasf_full']['latency_p99']:.2f}ms, mean {r['rasf_full']['latency_mean']:.2f}ms)")
    print(f"  - Task success: RASF {r['rasf_full']['task_success']:.3f} vs distilled "
          f"{r['distilled_1nfe']['task_success']:.3f}, fixed RK4-1 {r['fixed_rk4_1']['task_success']:.3f}, "
          f"fixed-threshold spec {r['speculative_fixed']['task_success']:.3f}")
    print(f"  - Compute saving vs fixed RK4(H=10): "
          f"{(1 - r['rasf_full']['nfe_mean']/r['fixed_rk4_10']['nfe_mean'])*100:.1f}% NFE")


if __name__ == "__main__":
    main()
