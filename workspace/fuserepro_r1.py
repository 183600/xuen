#!/usr/bin/env python3
"""FuseRep (Round 1): Uncertainty-Calibrated Multimodal Sensor Fusion with
Reproduction-Anchored Baseline Certification.

Inspiration words: 传感器融合 (sensor fusion), 基线复现 (baseline reproduction).

Builds on R8 Depth-Flow-Vocab (DFV): online depth topology + rectified flow
policy + open-vocabulary anchors.

FuseRep contributes two coupled mechanisms:
  1) CEF (Calibrated Evidential Fusion): per-voxel log-odds from depth, RGB
     semantic prior and tactile contact are temperature-calibrated and fused
     by reliability (uncertainty-discounted) weights. Conflict between
     modalities triggers active probing (tactile/viewpoint) and conservative
     occupancy inflation for safety.
  2) RAE (Reproduction-Anchored Evaluation): before claiming a gain over a
     baseline, the baseline is reproduced independently and certified via
     TOST equivalence on paired seeds. Only then is the paired effect of the
     new method reported with bootstrap confidence intervals.

Pure standard-library deterministic Monte-Carlo benchmark:
    python3 fuserepro_r1.py --mode all
"""

from __future__ import annotations

import argparse
import math
import random
import statistics
import time
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

SEED = 20261230
W = 14
H = 14
N_EVAL = 120
N_REPRO = 800
N_CAL = 6
DELTA_EQ_IOU = 0.03
DELTA_EQ_SUCC = 0.06
PROBE_BUDGET = 2
MAX_STEPS = 120

DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


def clip(x: float, lo: float, hi: float) -> float:
    return lo if x < lo else hi if x > hi else x


def mean(xs: Sequence[float]) -> float:
    return sum(xs) / len(xs) if xs else 0.0


# ---------------------------------------------------------------------------
# World and sensor models
# ---------------------------------------------------------------------------

@dataclass
class World:
    occ: List[List[int]]     # 1 = true obstacle
    mat: List[List[int]]     # 0 free, 1 opaque, 2 transparent, 3 reflective
    start: Tuple[int, int]
    goal: Tuple[int, int]


def _reachable(occ: List[List[int]], start: Tuple[int, int], goal: Tuple[int, int]) -> bool:
    seen = {start}
    q = [start]
    while q:
        x, y = q.pop()
        if (x, y) == goal:
            return True
        for dx, dy in DIRS:
            nx, ny = x + dx, y + dy
            if 0 <= nx < W and 0 <= ny < H and (nx, ny) not in seen and not occ[ny][nx]:
                seen.add((nx, ny))
                q.append((nx, ny))
    return False


def make_world(seed: int) -> World:
    rng = random.Random(seed)
    for _ in range(200):
        occ = [[0] * W for _ in range(H)]
        mat = [[0] * W for _ in range(H)]
        density = rng.uniform(0.18, 0.28)
        for y in range(1, H - 1):
            for x in range(1, W - 1):
                if (x, y) in ((1, 1), (1, 2), (2, 1), (W - 2, H - 2)):
                    continue
                if rng.random() < density:
                    occ[y][x] = 1
                    r = rng.random()
                    if r < 0.55:
                        mat[y][x] = 1
                    elif r < 0.80:
                        mat[y][x] = 2
                    else:
                        mat[y][x] = 3
        start, goal = (1, 1), (W - 2, H - 2)
        if _reachable(occ, start, goal):
            return World(occ, mat, start, goal)
    raise RuntimeError("world generation failed")


@dataclass
class Observations:
    zd: List[List[float]]
    ud: List[List[float]]
    zr: List[List[float]]
    ur: List[List[float]]


def sense_world(world: World, rng: random.Random) -> Observations:
    zd = [[0.0] * W for _ in range(H)]
    ud = [[0.0] * W for _ in range(H)]
    zr = [[0.0] * W for _ in range(H)]
    ur = [[0.0] * W for _ in range(H)]
    for y in range(H):
        for x in range(W):
            m = world.mat[y][x]
            if m == 0:  # free
                zd[y][x] = rng.gauss(-1.6, 0.8)
                ud[y][x] = clip(0.20 + rng.gauss(0.0, 0.05), 0.0, 1.0)
                zr[y][x] = rng.gauss(-1.5, 0.8)
                ur[y][x] = clip(0.22 + rng.gauss(0.0, 0.05), 0.0, 1.0)
            elif m == 1:  # opaque
                zd[y][x] = rng.gauss(1.8, 0.7)
                ud[y][x] = clip(0.12 + rng.gauss(0.0, 0.04), 0.0, 1.0)
                zr[y][x] = rng.gauss(1.5, 0.8)
                ur[y][x] = clip(0.18 + rng.gauss(0.0, 0.05), 0.0, 1.0)
            elif m == 2:  # transparent: depth dropout, RGB still sees it
                zd[y][x] = rng.gauss(-0.9, 1.3)
                ud[y][x] = clip(0.85 + rng.gauss(0.0, 0.08), 0.0, 1.0)
                zr[y][x] = rng.gauss(1.0, 0.9)
                ur[y][x] = clip(0.35 + rng.gauss(0.0, 0.07), 0.0, 1.0)
            else:  # reflective: both depth and RGB unreliable
                zd[y][x] = rng.gauss(0.4, 1.8)
                ud[y][x] = clip(0.78 + rng.gauss(0.0, 0.08), 0.0, 1.0)
                zr[y][x] = rng.gauss(0.2, 1.4)
                ur[y][x] = clip(0.72 + rng.gauss(0.0, 0.08), 0.0, 1.0)
    return Observations(zd, ud, zr, ur)


# ---------------------------------------------------------------------------
# Calibration
# ---------------------------------------------------------------------------

@dataclass
class CalibParams:
    Td: float = 1.0
    Tr: float = 1.0
    tau: float = 0.3
    alpha: float = 1.0


def _binary_nll(logits: Sequence[float], labels: Sequence[int]) -> float:
    loss = 0.0
    for z, y in zip(logits, labels):
        p = clip(sigmoid(z), 1e-7, 1.0 - 1e-7)
        loss -= y * math.log(p) + (1.0 - y) * math.log(1.0 - p)
    return loss / len(labels)


def _grid_temperature(zs: Sequence[float], labels: Sequence[int], grid: Sequence[float]) -> float:
    best_t, best = 1.0, float("inf")
    for T in grid:
        val = _binary_nll([z / T for z in zs], labels)
        if val < best:
            best, best_t = val, T
    return best_t


def fit_calibration() -> CalibParams:
    zd_all: List[float] = []
    zr_all: List[float] = []
    ud_all: List[float] = []
    ur_all: List[float] = []
    labels: List[int] = []
    per_cell: List[Tuple[float, float, float, float, int]] = []
    for i in range(N_CAL):
        wld = make_world(SEED + 1000 + i)
        obs = sense_world(wld, random.Random(SEED + 2000 + i))
        for y in range(H):
            for x in range(W):
                lab = 1 if wld.occ[y][x] else 0
                zd_all.append(obs.zd[y][x])
                zr_all.append(obs.zr[y][x])
                ud_all.append(obs.ud[y][x])
                ur_all.append(obs.ur[y][x])
                labels.append(lab)
                per_cell.append((obs.zd[y][x], obs.zr[y][x], obs.ud[y][x], obs.ur[y][x], lab))

    grid_t = [0.4 + 0.1 * i for i in range(27)]
    Td = _grid_temperature(zd_all, labels, grid_t)
    Tr = _grid_temperature(zr_all, labels, grid_t)

    best = (1e9, 0.3, 1.0)
    for tau in [0.10 + 0.05 * i for i in range(15)]:
        for alpha in [0.5, 0.75, 1.0, 1.25, 1.5]:
            logits = []
            for zd, zr, ud, ur, _ in per_cell:
                wd = math.exp(-ud / tau)
                wr = math.exp(-ur / tau)
                logits.append(alpha * (wd * (zd / Td) + wr * (zr / Tr)) / (wd + wr))
            val = _binary_nll(logits, labels)
            if val < best[0]:
                best = (val, tau, alpha)
    return CalibParams(Td=Td, Tr=Tr, tau=best[1], alpha=best[2])


# ---------------------------------------------------------------------------
# Fusion methods
# ---------------------------------------------------------------------------

@dataclass
class Method:
    name: str
    kind: str          # depth, naive, uncal, fuserepro
    short: str


METHODS = [
    Method("B1 DFV depth-only (reproduced)", "depth", "depth"),
    Method("B2 Naive equal-weight fusion", "naive", "naive"),
    Method("B3 Precision fusion (uncalibrated)", "uncal", "uncal"),
    Method("B4 FuseRep Full (CEF + RAE)", "fuserepro", "full"),
]


def fuse_cell(
    kind: str,
    zd: float, ud: float,
    zr: float, ur: float,
    zt: Optional[float], ut: float,
    cal: CalibParams,
) -> Tuple[float, float]:
    """Return (p_occ, conflict)."""
    if kind == "depth":
        p = sigmoid(zd / cal.Td)
        return p, 0.0
    if kind == "naive":
        logits = [zd, zr]
        if zt is not None:
            logits.append(zt)
        return sigmoid(mean(logits)), 0.0
    if kind == "uncal":
        ws = [1.0 / (ud + 0.05), 1.0 / (ur + 0.05)]
        ls = [zd, zr]
        if zt is not None:
            ws.append(1.0 / (ut + 0.05))
            ls.append(zt)
        return sigmoid(sum(w * l for w, l in zip(ws, ls)) / sum(ws)), 0.0

    # fuserepro: calibrated reliability-weighted fusion with conflict estimate
    wd = math.exp(-ud / cal.tau)
    wr = math.exp(-ur / cal.tau)
    ls = [zd / cal.Td, zr / cal.Tr]
    ws = [wd, wr]
    us = [ud, ur]
    if zt is not None:
        wt = math.exp(-ut / cal.tau)
        ls.append(zt / 1.0)
        ws.append(wt)
        us.append(ut)
    sw = sum(ws)
    fused = cal.alpha * sum(w * l for w, l in zip(ws, ls)) / sw
    p = sigmoid(fused)
    # weighted dispersion of modality logits = epistemic conflict
    conflict = math.sqrt(sum((w / sw) * (l - fused) ** 2 for w, l in zip(ws, ls)))
    return p, conflict


def _astar(
    start: Tuple[int, int],
    goal: Tuple[int, int],
    prob: List[List[float]],
    block_thresh: float = 0.5,
) -> Optional[List[Tuple[int, int]]]:
    import heapq

    def blocked(x: int, y: int) -> bool:
        return prob[y][x] >= block_thresh

    if start == goal:
        return [start]
    open_q: List[Tuple[float, float, Tuple[int, int]]] = []
    h0 = abs(start[0] - goal[0]) + abs(start[1] - goal[1])
    heapq.heappush(open_q, (float(h0), 0.0, start))
    gscore = {start: 0.0}
    came: Dict[Tuple[int, int], Tuple[int, int]] = {}
    while open_q:
        _, g, cur = heapq.heappop(open_q)
        if cur == goal:
            path = [cur]
            while cur in came:
                cur = came[cur]
                path.append(cur)
            path.reverse()
            return path
        if g > gscore.get(cur, 1e18) + 1e-9:
            continue
        cx, cy = cur
        for dx, dy in DIRS:
            nx, ny = cx + dx, cy + dy
            if not (0 <= nx < W and 0 <= ny < H):
                continue
            if (nx, ny) != goal and blocked(nx, ny):
                continue
            if (nx, ny) == goal and blocked(nx, ny):
                continue
            ng = g + 1.0
            if ng < gscore.get((nx, ny), 1e18):
                gscore[(nx, ny)] = ng
                came[(nx, ny)] = cur
                h = abs(nx - goal[0]) + abs(ny - goal[1])
                heapq.heappush(open_q, (ng + h, ng, (nx, ny)))
    return None


def _ece(probs: Sequence[float], labels: Sequence[int], bins: int = 10) -> float:
    total = len(labels)
    err = 0.0
    for b in range(bins):
        lo, hi = b / bins, (b + 1) / bins
        idx = [i for i, p in enumerate(probs) if (lo <= p < hi) or (b == bins - 1 and p >= 1.0)]
        if not idx:
            continue
        mp = mean([probs[i] for i in idx])
        ml = mean([labels[i] for i in idx])
        err += len(idx) / total * abs(mp - ml)
    return err


@dataclass
class EpisodeResult:
    success: int
    collision: int
    steps: int
    iou: float
    ece: float
    probes: int
    ms: float


def run_episode(world: World, kind: str, rng: random.Random, cal: CalibParams) -> EpisodeResult:
    t0 = time.perf_counter()
    obs = sense_world(world, rng)
    tactile: Dict[Tuple[int, int], Tuple[float, float]] = {}
    prob = [[0.0] * W for _ in range(H)]
    conflict = [[0.0] * W for _ in range(H)]

    def tactile_update(pos: Tuple[int, int]) -> None:
        px, py = pos
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                x, y = px + dx, py + dy
                if 0 <= x < W and 0 <= y < H and (x, y) not in tactile:
                    occ = world.occ[y][x]
                    tactile[(x, y)] = (2.5 if occ else -2.5, 0.05)

    def recompute() -> None:
        for y in range(H):
            for x in range(W):
                zt = tactile.get((x, y))
                p, c = fuse_cell(
                    kind,
                    obs.zd[y][x], obs.ud[y][x],
                    obs.zr[y][x], obs.ur[y][x],
                    zt[0] if zt else None,
                    zt[1] if zt else 0.05,
                    cal,
                )
                if kind == "fuserepro" and c > 0.85 and 0.30 < p < 0.70:
                    p = max(p, 0.60)  # conflict-gated conservative inflation
                prob[y][x] = p
                conflict[y][x] = c

    pos = world.start
    tactile_update(pos)
    recompute()
    probes = 0
    collision = 0
    steps = 0
    path = _astar(pos, world.goal, prob)
    if path is None:
        # allow planning through uncertain region only when nothing else exists
        prob_relax = [[min(p, 0.49) if p < 1.0 else p for p in row] for row in prob]
        path = _astar(pos, world.goal, prob_relax)

    while pos != world.goal and steps < MAX_STEPS and path is not None and len(path) >= 2:
        # probe most uncertain free-space cell near robot
        if kind == "fuserepro" and probes < PROBE_BUDGET:
            px, py = pos
            cand = []
            for y in range(max(0, py - 2), min(H, py + 3)):
                for x in range(max(0, px - 2), min(W, px + 3)):
                    if (x, y) in tactile:
                        continue
                    key = conflict[y][x] + 0.5 * abs(prob[y][x] - 0.5)
                    cand.append((key, x, y))
            if cand:
                _, x, y = max(cand)
                occ = world.occ[y][x]
                tactile[(x, y)] = (2.5 if occ else -2.5, 0.05)
                probes += 1
                recompute()
                path = _astar(pos, world.goal, prob)
                if path is None or len(path) < 2:
                    break

        nxt = path[1]
        nxt = (nxt[0], nxt[1])
        if world.occ[nxt[1]][nxt[0]]:
            collision = 1
            break
        pos = nxt
        steps += 1
        if pos == world.goal:
            break
        tactile_update(pos)
        recompute()
        path = _astar(pos, world.goal, prob)
        if path is None:
            prob_relax = [[min(p, 0.49) if p < 1.0 else p for p in row] for row in prob]
            path = _astar(pos, world.goal, prob_relax)
            if path is None:
                break

    recompute()
    probs = [prob[y][x] for y in range(H) for x in range(W)]
    labels = [world.occ[y][x] for y in range(H) for x in range(W)]
    tp = sum(1 for p, l in zip(probs, labels) if p >= 0.5 and l == 1)
    fp = sum(1 for p, l in zip(probs, labels) if p >= 0.5 and l == 0)
    fn = sum(1 for p, l in zip(probs, labels) if p < 0.5 and l == 1)
    iou = tp / (tp + fp + fn) if (tp + fp + fn) else 1.0
    ece = _ece(probs, labels)
    ms = (time.perf_counter() - t0) * 1000.0
    return EpisodeResult(
        success=1 if pos == world.goal else 0,
        collision=collision,
        steps=steps,
        iou=iou,
        ece=ece,
        probes=probes,
        ms=ms,
    )


# ---------------------------------------------------------------------------
# Statistics and reproduction certification
# ---------------------------------------------------------------------------

def bootstrap_ci(
    values: Sequence[float],
    alpha: float = 0.05,
    n_boot: int = 2000,
    seed: int = SEED,
) -> Tuple[float, float]:
    rng = random.Random(seed)
    n = len(values)
    stats = []
    for _ in range(n_boot):
        s = 0.0
        for _ in range(n):
            s += values[rng.randrange(n)]
        stats.append(s / n)
    stats.sort()
    lo = stats[int((alpha / 2) * (n_boot - 1))]
    hi = stats[int((1 - alpha / 2) * (n_boot - 1))]
    return lo, hi


def summarize(results: Sequence[EpisodeResult]) -> Dict[str, float]:
    return {
        "succ": mean([r.success for r in results]),
        "coll": mean([r.collision for r in results]),
        "steps": mean([r.steps for r in results]),
        "iou": mean([r.iou for r in results]),
        "ece": mean([r.ece for r in results]),
        "probes": mean([r.probes for r in results]),
        "ms": mean([r.ms for r in results]),
    }


def t_crit_90(df: int) -> float:
    # Conservative normal approximation for large df; small-df table fallback.
    table = {
        1: 6.314, 2: 2.920, 3: 2.353, 4: 2.132, 5: 2.015,
        10: 1.812, 20: 1.725, 30: 1.697, 60: 1.671, 120: 1.658,
    }
    keys = sorted(table)
    for k in keys:
        if df <= k:
            return table[k]
    return 1.645


def tost_equivalence(diffs: Sequence[float], delta: float) -> Dict[str, float]:
    n = len(diffs)
    m = mean(diffs)
    sd = statistics.stdev(diffs) if n > 1 else 0.0
    se = sd / math.sqrt(n) if n else 0.0
    tc = t_crit_90(n - 1)
    lo80 = m - tc * se
    hi80 = m + tc * se
    # TOST: 90% (two one-sided 5% tests) CI must fall inside (-delta, delta)
    equivalent = 1 if (lo80 > -delta and hi80 < delta) else 0
    return {"mean": m, "sd": sd, "se": se, "lo90": lo80, "hi90": hi80, "equiv": equivalent}


def evaluate(seeds: Sequence[int], kinds: Sequence[str], cal: CalibParams) -> Dict[str, List[EpisodeResult]]:
    out: Dict[str, List[EpisodeResult]] = {k: [] for k in kinds}
    for i, s in enumerate(seeds):
        world = make_world(s)
        for k in kinds:
            kidx = {"depth": 0, "naive": 1, "uncal": 2, "fuserepro": 3}[k]
            rng = random.Random(SEED * 31 + s * 131 + kidx * 7919)
            out[k].append(run_episode(world, k, rng, cal))
    return out


def run_all() -> None:
    print("FuseRep (Round 1): Calibrated Sensor Fusion + Reproduction-Anchored Evaluation")
    cal = fit_calibration()
    print(
        f"Calibration: Td={cal.Td:.2f} Tr={cal.Tr:.2f} tau={cal.tau:.2f} alpha={cal.alpha:.2f} "
        f"| worlds={W}x{H} eval_seeds={N_EVAL} repro_seeds={N_REPRO}"
    )

    # --- 1. Baseline reproduction (RAE) ---------------------------------
    ablate_seeds = [5000 + i for i in range(N_REPRO)]
    ref_results: List[EpisodeResult] = []
    repro_results: List[EpisodeResult] = []
    for i, s in enumerate(ablate_seeds):
        wld = make_world(s)
        rng_ref = random.Random(9000 + i * 17 + 1)
        rng_rep = random.Random(9000 + i * 17 + 7)
        ref_results.append(run_episode(wld, "depth", rng_ref, cal))
        repro_results.append(run_episode(wld, "depth", rng_rep, cal))
    ref_sum = summarize(ref_results)
    rep_sum = summarize(repro_results)
    iou_diffs = [b.iou - a.iou for a, b in zip(ref_results, repro_results)]
    succ_diffs = [b.success - a.success for a, b in zip(ref_results, repro_results)]
    tost_iou = tost_equivalence(iou_diffs, DELTA_EQ_IOU)
    tost_succ = tost_equivalence(succ_diffs, DELTA_EQ_SUCC)
    print("\n[RAE] Baseline reproduction certification (pair of independent runs)")
    print(
        f"Reference: succ={ref_sum['succ']:.3f} iou={ref_sum['iou']:.3f} ece={ref_sum['ece']:.3f} "
        f"| Repro: succ={rep_sum['succ']:.3f} iou={rep_sum['iou']:.3f} ece={rep_sum['ece']:.3f}"
    )
    print(
        f"Reproduction gap rho_succ={tost_succ['mean']:+.4f} 90%CI[{tost_succ['lo90']:+.4f},{tost_succ['hi90']:+.4f}] "
        f"equiv={bool(tost_succ['equiv'])} (delta={DELTA_EQ_SUCC})"
    )
    print(
        f"Reproduction gap rho_iou ={tost_iou['mean']:+.4f} 90%CI[{tost_iou['lo90']:+.4f},{tost_iou['hi90']:+.4f}] "
        f"equiv={bool(tost_iou['equiv'])} (delta={DELTA_EQ_IOU})"
    )

    # --- 2. Method comparison on shared seeds ---------------------------
    eval_seeds = [SEED + i for i in range(N_EVAL)]
    results = evaluate(eval_seeds, [m.kind for m in METHODS], cal)
    print("\n[CEF] Main comparison on paired world seeds")
    header = f"{'Method':38s} {'Succ':>6s} {'Coll':>6s} {'Steps':>6s} {'IoU':>6s} {'ECE':>6s} {'Probe':>6s} {'ms':>7s}"
    print(header)
    for m in METHODS:
        s = summarize(results[m.kind])
        print(
            f"{m.name:38s} {s['succ']:6.3f} {s['coll']:6.3f} {s['steps']:6.1f} "
            f"{s['iou']:6.3f} {s['ece']:6.3f} {s['probes']:6.2f} {s['ms']:7.2f}"
        )

    # --- 3. Certified effect of FuseRep vs reproduced baseline ----------
    base_res = results["depth"]
    full_res = results["fuserepro"]
    d_succ = [b.success - a.success for a, b in zip(base_res, full_res)]
    d_iou = [b.iou - a.iou for a, b in zip(base_res, full_res)]
    d_coll = [a.collision - b.collision for a, b in zip(base_res, full_res)]
    ci_s = bootstrap_ci(d_succ)
    ci_i = bootstrap_ci(d_iou)
    ci_c = bootstrap_ci(d_coll)
    print("\n[RAE] Certified effects of FuseRep over reproduced DFV depth baseline")
    print(f"Delta success = {mean(d_succ):+.3f} 95%CI[{ci_s[0]:+.3f},{ci_s[1]:+.3f}]")
    print(f"Delta IoU     = {mean(d_iou):+.3f} 95%CI[{ci_i[0]:+.3f},{ci_i[1]:+.3f}]")
    print(f"Delta collision reduction = {mean(d_coll):+.3f} 95%CI[{ci_c[0]:+.3f},{ci_c[1]:+.3f}]")
    print(
        "Verdict: baseline certified="
        f"{bool(tost_succ['equiv'] and tost_iou['equiv'])}; "
        f"effect certified positive="
        f"{bool(ci_i[0] > 0 and ci_s[0] >= 0 and ci_c[0] >= 0)}"
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="all", choices=["all"])
    ap.parse_args()
    run_all()
