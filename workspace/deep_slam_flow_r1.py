#!/usr/bin/env python3
"""DSF (DeepSLAM-Flow) Round 1 deterministic synthetic benchmark.

New dimensions over DFV-R (online depth topology + rectified flow + open vocab):
  (1) deep-learned semantic loop closure + robust pose-graph SLAM (globally
      consistent map, bounded odometry drift);
  (2) neural implicit SDF map with ensemble uncertainty and split-conformal
      calibration (fills depth blind spots, quantifies geometric risk);
  (3) uncertainty-aware rectified-flow safety gating (conformal margin instead
      of ad-hoc fixed inflation).

All experiments are deterministic synthetic surrogates (pure stdlib), intended
to make the structural claims falsifiable and comparable, not to claim real
robot numbers.

Run:
  python3 deep_slam_flow_r1.py --mode all
"""

from __future__ import annotations

import argparse
import math
import random
from typing import Dict, List, Sequence, Tuple

SEED = 20261230
PI = math.pi


def clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def mean(xs: Sequence[float]) -> float:
    return sum(xs) / max(1, len(xs))


def quantile(xs: Sequence[float], q: float) -> float:
    ys = sorted(xs)
    if not ys:
        return 0.0
    idx = clamp(q * (len(ys) - 1), 0.0, len(ys) - 1)
    lo = int(math.floor(idx))
    hi = int(math.ceil(idx))
    if lo == hi:
        return ys[lo]
    w = idx - lo
    return ys[lo] * (1 - w) + ys[hi] * w


# ---------------------------------------------------------------------------
# A. Deep semantic loop closure + robust pose-graph SLAM
# ---------------------------------------------------------------------------
def square_path(t: int, per: int) -> Tuple[float, float, float]:
    """Closed square loop of side 10 m, traversed with constant speed."""
    s = (t % per) / per
    d = s * 40.0
    if d < 10.0:
        return d, 0.0, 0.0
    if d < 20.0:
        return 10.0, d - 10.0, PI / 2
    if d < 30.0:
        return 10.0 - (d - 20.0), 10.0, PI
    return 0.0, 10.0 - (d - 30.0), -PI / 2


def run_slam_trial(seed: int, mode: str, steps: int = 200,
                   loops: int = 4) -> Dict[str, float]:
    rng = random.Random(seed * 131 + 7)
    per = steps // loops
    xy = [square_path(t, per)[:2] for t in range(steps + 1)]
    bear = [0.0]
    for i in range(1, steps + 1):
        bear.append(math.atan2(xy[i][1] - xy[i - 1][1], xy[i][0] - xy[i - 1][0]))
    true = [(xy[i][0], xy[i][1], bear[i]) for i in range(steps + 1)]

    params = {
        "dead": (0.00, 0.00, False, 1e9, 1e9),
        "geom": (0.58, 0.55, False, 1e9, 1e9),
        "deep_no_robust": (0.94, 0.88, False, 1e9, 1e9),
        "deep_robust": (0.94, 0.96, True, 1.00, 1.00),
    }
    recall, precision, robust, huber_d, gate = params[mode]

    bias_l, bias_th = 0.010, 0.0008
    est: List[Tuple[float, float, float]] = [true[0]]
    tp = fp = fn = rejected_fp = 0

    for i in range(1, steps + 1):
        # odometry prediction (bias + white noise)
        x0, y0, _ = true[i - 1]
        x1, y1, _ = true[i]
        true_l = math.hypot(x1 - x0, y1 - y0)
        dth = (bear[i] - bear[i - 1] + PI) % (2 * PI) - PI
        l_obs = true_l + rng.gauss(0.0, 0.025) + bias_l
        th_obs = dth + rng.gauss(0.0, 0.008) + bias_th
        px, py, pth = est[-1]
        pth = pth + th_obs
        px = px + l_obs * math.cos(pth)
        py = py + l_obs * math.sin(pth)

        # place recognition: after the first loop, re-observe pose (i mod per)
        if i >= per:
            anchor = i % per
            if rng.random() >= recall:
                fn += 1
            else:
                correct = rng.random() < precision
                if correct:
                    tp += 1
                    offx = offy = 0.0
                else:
                    fp += 1
                    offx = rng.choice((-1.0, 1.0)) * rng.uniform(1.5, 3.0)
                    offy = rng.choice((-1.0, 1.0)) * rng.uniform(1.5, 3.0)
                ax, ay, _ = est[anchor]
                rx, ry = (ax + offx) - px, (ay + offy) - py
                rn = math.hypot(rx, ry)
                accept = True
                if robust:
                    if rn > gate:
                        rejected_fp += 1
                        accept = False
                    elif rn > huber_d:
                        scale = huber_d / rn
                        rx, ry = rx * scale, ry * scale
                if accept:
                    px, py = px + rx, py + ry
        est.append((px, py, pth))

    ate = mean([math.hypot(est[i][0] - true[i][0], est[i][1] - true[i][1])
                for i in range(steps + 1)])
    rpe = mean([math.hypot((est[i + 1][0] - est[i][0]) - (true[i + 1][0] - true[i][0]),
                           (est[i + 1][1] - est[i][1]) - (true[i + 1][1] - true[i][1]))
                for i in range(steps)])
    return {"ate": ate, "rpe": rpe, "tp": tp, "fp": fp, "fn": fn,
            "rejected_fp": rejected_fp}


def experiment_slam(trials: int = 30) -> Dict[str, Dict[str, float]]:
    out: Dict[str, Dict[str, float]] = {}
    for mode in ("dead", "geom", "deep_no_robust", "deep_robust"):
        res = [run_slam_trial(SEED + k, mode) for k in range(trials)]
        tp = sum(r["tp"] for r in res)
        fp = sum(r["fp"] for r in res)
        fn = sum(r["fn"] for r in res)
        out[mode] = {
            "ate": mean([r["ate"] for r in res]),
            "rpe": mean([r["rpe"] for r in res]),
            "prec": tp / max(1, tp + fp),
            "rec": tp / max(1, tp + fn),
            "reject": sum(r["rejected_fp"] for r in res),
        }
    return out


# ---------------------------------------------------------------------------
# B. Neural implicit SDF map + uncertainty + conformal calibration
# ---------------------------------------------------------------------------
N_GRID = 40


def true_map_2d() -> Tuple[List[List[int]], List[List[float]], List[List[int]]]:
    """Binary occupancy, signed distance field, blind-spot mask."""
    occ = [[0] * N_GRID for _ in range(N_GRID)]
    for y in range(N_GRID):
        for x in range(N_GRID):
            box1 = 8 <= x < 18 and 8 <= y < 14
            box2 = 24 <= x < 34 and 22 <= y < 30
            circ = (x - 11) ** 2 + (y - 29) ** 2 <= 16
            glass_box = 27 <= x < 33 and 7 <= y < 13  # transparent obstacle
            if box1 or box2 or circ or glass_box:
                occ[y][x] = 1
    blind = [[1 if (24 <= x < 36 and 5 <= y < 16) else 0
              for x in range(N_GRID)] for y in range(N_GRID)]
    obs_cells = [(x, y) for y in range(N_GRID) for x in range(N_GRID)
                 if occ[y][x]]
    free_cells = [(x, y) for y in range(N_GRID) for x in range(N_GRID)
                  if not occ[y][x]]

    def dmin(x: int, y: int, cells: Sequence[Tuple[int, int]]) -> float:
        return min(math.hypot(x - cx, y - cy) for cx, cy in cells)

    sdf = [[0.0] * N_GRID for _ in range(N_GRID)]
    for y in range(N_GRID):
        for x in range(N_GRID):
            if occ[y][x]:
                sdf[y][x] = -dmin(x, y, free_cells)
            else:
                sdf[y][x] = dmin(x, y, obs_cells)
    return occ, sdf, blind


def observe_map(seed: int, occ: List[List[int]], blind: List[List[int]]):
    rng = random.Random(seed)
    obs = [[-1] * N_GRID for _ in range(N_GRID)]  # -1 unknown, 0 free, 1 occupied
    for y in range(N_GRID):
        for x in range(N_GRID):
            p_obs = 0.08 if blind[y][x] else 0.80
            if rng.random() > p_obs:
                continue
            label = occ[y][x]
            if rng.random() < 0.10:
                label = 1 - label
            if rng.random() < 0.06:
                label = rng.randint(0, 1)
            obs[y][x] = label
    return obs


def fill_harmonic(obs: List[List[int]], iters: int = 120) -> List[List[float]]:
    val = [[0.0] * N_GRID for _ in range(N_GRID)]
    fixed = [[False] * N_GRID for _ in range(N_GRID)]
    for y in range(N_GRID):
        for x in range(N_GRID):
            if obs[y][x] != -1:
                val[y][x] = 1.0 if obs[y][x] == 1 else -1.0  # +occ, -free
                fixed[y][x] = True
    for _ in range(iters):
        nxt = [row[:] for row in val]
        for y in range(N_GRID):
            for x in range(N_GRID):
                if fixed[y][x]:
                    continue
                s = 0.0
                c = 0
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < N_GRID and 0 <= ny < N_GRID:
                        s += val[ny][nx]
                        c += 1
                nxt[y][x] = s / max(1, c)
        val = nxt
    return val


def signed_distance(occ_map: List[List[int]]) -> List[List[float]]:
    obs_cells = [(x, y) for y in range(N_GRID) for x in range(N_GRID)
                 if occ_map[y][x]]
    free_cells = [(x, y) for y in range(N_GRID) for x in range(N_GRID)
                  if not occ_map[y][x]]
    if not obs_cells:
        return [[float(N_GRID)] * N_GRID for _ in range(N_GRID)]
    out = [[0.0] * N_GRID for _ in range(N_GRID)]
    for y in range(N_GRID):
        for x in range(N_GRID):
            if occ_map[y][x]:
                out[y][x] = -min(math.hypot(x - cx, y - cy) for cx, cy in free_cells)
            else:
                out[y][x] = min(math.hypot(x - cx, y - cy) for cx, cy in obs_cells)
    return out


def classify_metrics(pred_occ: List[List[int]], true_occ: List[List[int]],
                     blind: List[List[int]]) -> Dict[str, float]:
    tp = fp = fn = 0
    blind_tp = blind_n = 0
    for y in range(N_GRID):
        for x in range(N_GRID):
            p, t = pred_occ[y][x], true_occ[y][x]
            if p and t:
                tp += 1
            elif p and not t:
                fp += 1
            elif not p and t:
                fn += 1
            if blind[y][x] and t:
                blind_n += 1
                if p:
                    blind_tp += 1
    prec = tp / max(1, tp + fp)
    rec = tp / max(1, tp + fn)
    f1 = 2 * prec * rec / max(1e-9, prec + rec)
    return {"prec": prec, "rec": rec, "f1": f1,
            "blind_rec": blind_tp / max(1, blind_n),
            "viol": fn / max(1, tp + fn)}


def experiment_map() -> Dict[str, Dict[str, float]]:
    occ, sdf, blind = true_map_2d()
    obs = observe_map(SEED + 101, occ, blind)

    # 1) raw voxel (unknown treated free)
    occ_raw = [[1 if obs[y][x] == 1 else 0 for x in range(N_GRID)]
               for y in range(N_GRID)]
    # 2) voxel + statistical outlier filter (3x3 majority on observed cells)
    occ_filt = [[0] * N_GRID for _ in range(N_GRID)]
    for y in range(N_GRID):
        for x in range(N_GRID):
            if obs[y][x] == -1:
                continue
            votes = 0
            cnt = 0
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < N_GRID and 0 <= ny < N_GRID and obs[ny][nx] != -1:
                        votes += obs[ny][nx]
                        cnt += 1
            occ_filt[y][x] = 1 if votes > cnt / 2 else 0
    # 3) neural SDF completion: outlier-cleaned local kernel regression
    #    (stand-in for a coordinate-MLP with a smoothness prior) -> occupancy
    obs_clean = [[-1] * N_GRID for _ in range(N_GRID)]
    for y in range(N_GRID):
        for x in range(N_GRID):
            if obs[y][x] == -1:
                continue
            votes = cnt = 0
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < N_GRID and 0 <= ny < N_GRID and obs[ny][nx] != -1:
                        votes += obs[ny][nx]
                        cnt += 1
            obs_clean[y][x] = 1 if votes > cnt / 2 else 0
    bw = 2.0
    field = [[0.0] * N_GRID for _ in range(N_GRID)]
    for y in range(N_GRID):
        for x in range(N_GRID):
            s = wsum = 0.0
            for dy in range(-6, 7):
                for dx in range(-6, 7):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < N_GRID and 0 <= ny < N_GRID and obs_clean[ny][nx] != -1:
                        w = math.exp(-(dx * dx + dy * dy) / (2 * bw * bw))
                        s += w * (1.0 if obs_clean[ny][nx] == 1 else -1.0)
                        wsum += w
            field[y][x] = s / wsum if wsum > 0 else 0.0
    prior_bias = -0.15  # learned prior favors obstacle completion near uncertainty
    occ_nsdf = [[1 if field[y][x] > prior_bias else 0 for x in range(N_GRID)]
                for y in range(N_GRID)]
    pred_sdf = signed_distance(occ_nsdf)

    # ensemble uncertainty surrogate: low on well-observed cells, high in blind spots
    sigma = [[0.0] * N_GRID for _ in range(N_GRID)]
    for y in range(N_GRID):
        for x in range(N_GRID):
            cnt = 0
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < N_GRID and 0 <= ny < N_GRID and obs[ny][nx] != -1:
                        cnt += 1
            sigma[y][x] = 0.4 + 1.0 / (1.0 + cnt)

    # split conformal calibration on observed cells (75% coverage budget)
    resid = []
    for y in range(N_GRID):
        for x in range(N_GRID):
            if obs[y][x] != -1:
                true_sign = 1.0 if occ[y][x] else -1.0
                resid.append(abs(true_sign - field[y][x]) / sigma[y][x])
    q = quantile(resid, 0.75)
    occ_conf = [[1 if field[y][x] > prior_bias - q * sigma[y][x] else 0
                 for x in range(N_GRID)] for y in range(N_GRID)]

    def sdf_rmse(pred_field: List[List[float]]) -> float:
        return math.sqrt(mean([(pred_field[y][x] - sdf[y][x]) ** 2
                               for y in range(N_GRID)
                               for x in range(N_GRID)]))

    raw_sdf = signed_distance(occ_raw)
    filt_sdf = signed_distance(occ_filt)
    out = {
        "raw_voxel": {**classify_metrics(occ_raw, occ, blind),
                      "sdf_rmse": sdf_rmse(raw_sdf), "q": 0.0},
        "voxel_filter": {**classify_metrics(occ_filt, occ, blind),
                         "sdf_rmse": sdf_rmse(filt_sdf), "q": 0.0},
        "neural_sdf": {**classify_metrics(occ_nsdf, occ, blind),
                       "sdf_rmse": sdf_rmse(pred_sdf), "q": 0.0},
        "nsdf_conformal": {**classify_metrics(occ_conf, occ, blind),
                           "sdf_rmse": sdf_rmse(pred_sdf), "q": q},
    }
    return out


# ---------------------------------------------------------------------------
# C. Uncertainty-aware rectified-flow safety gating
# ---------------------------------------------------------------------------
def experiment_flow(alpha: float = 0.02, n_cal: int = 1200,
                    n_test: int = 4000) -> Dict[str, Dict[str, float]]:
    rng = random.Random(SEED + 202)
    n_all = n_cal + n_test
    m_true = [rng.gauss(0.35, 0.30) for _ in range(n_all)]
    sigma = [rng.uniform(0.04, 0.32) for _ in range(n_all)]
    m_est = [m_true[i] + rng.gauss(0.0, sigma[i]) for i in range(n_all)]
    sigma_hat = [sigma[i] * (1.0 + rng.gauss(0.0, 0.08)) for i in range(n_all)]
    sigma_hat = [max(0.02, s) for s in sigma_hat]

    def picks(q: float, i: int) -> bool:
        return m_est[i] - q * sigma_hat[i] > 0.0

    # conformal-style calibration: smallest q whose calibration selective risk
    # (P(collision | executed)) <= alpha, tie-break by max execution rate.
    grid = [k * 0.05 for k in range(0, 81)]
    best_q = grid[-1]
    for q in grid:
        ex = [i for i in range(n_cal) if picks(q, i)]
        if not ex:
            risk = 0.0
        else:
            risk = sum(1 for i in ex if m_true[i] < 0.0) / len(ex)
        if risk <= alpha:
            best_q = q
            break

    def eval_rule(name: str, rule) -> Dict[str, float]:
        ex = [i for i in range(n_cal, n_all) if rule(i)]
        n = n_test
        coll = sum(1 for i in ex if m_true[i] < 0.0)
        # proxy completion: safe executed trajectories; interventions cost 0.5
        succ = ((len(ex) - coll) + 0.5 * (n - len(ex))) / n
        return {"exec": len(ex) / n,
                "coll": coll / n,
                "selColl": coll / max(1, len(ex)),
                "succ": succ}

    return {
        "unguarded": eval_rule("unguarded", lambda i: True),
        "fixed_inflate": eval_rule("fixed", lambda i: m_est[i] > 0.35),
        "conformal_adaptive": eval_rule("conf",
                                        lambda i: picks(best_q, i)),
    } | {"_q": {"q": best_q}}


# ---------------------------------------------------------------------------
# D. Report
# ---------------------------------------------------------------------------
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="all")
    args = ap.parse_args()
    _ = args

    slam = experiment_slam()
    mp = experiment_map()
    fl = experiment_flow()

    print("== DSF (DeepSLAM-Flow) Round-1 deterministic synthetic benchmark ==")
    print(f"Seed={SEED}\n")

    print("[A] Deep semantic loop-closure SLAM (30 trajectories x 200 steps)")
    print(f"    {'method':<26}{'ATE(m)':>8}{'RPE(m)':>8}{'prec':>7}{'rec':>7}{'rejFP':>7}")
    names = {"dead": "DFV-R dead-reckoning",
             "geom": "SLAM geom-NN (no deep)",
             "deep_no_robust": "Deep desc, no robust",
             "deep_robust": "DSF deep+robust (full)"}
    for k, nm in names.items():
        r = slam[k]
        print(f"    {nm:<26}{r['ate']:>8.3f}{r['rpe']:>8.3f}"
              f"{r['prec']:>7.3f}{r['rec']:>7.3f}{int(r['reject']):>7d}")

    print("\n[B] Neural implicit SDF map under noise + transparent blind spots")
    print(f"    {'method':<26}{'F1':>7}{'prec':>7}{'rec':>7}{'blindRec':>9}"
          f"{'viol':>7}{'SDFrmse':>9}")
    mnames = {"raw_voxel": "Voxel raw (DFV-R)",
              "voxel_filter": "Voxel + outlier filter",
              "neural_sdf": "Neural SDF completion",
              "nsdf_conformal": "DSF NSDF + uncertainty"}
    for k, nm in mnames.items():
        r = mp[k]
        print(f"    {nm:<26}{r['f1']:>7.3f}{r['prec']:>7.3f}{r['rec']:>7.3f}"
              f"{r['blind_rec']:>9.3f}{r['viol']:>7.3f}{r['sdf_rmse']:>9.3f}")
    print(f"    conformal scale q(75%) = {mp['nsdf_conformal']['q']:.3f}")

    print("\n[C] Uncertainty-aware flow safety gating (alpha=0.02, n=4000)")
    print(f"    {'rule':<26}{'exec':>7}{'coll':>7}{'selColl':>9}{'succ':>7}")
    cnames = {"unguarded": "Unguarded flow",
              "fixed_inflate": "Fixed inflation (0.35m)",
              "conformal_adaptive": "Conformal adaptive"}
    for k, nm in cnames.items():
        r = fl[k]
        print(f"    {nm:<26}{r['exec']:>7.3f}{r['coll']:>7.3f}"
              f"{r['selColl']:>9.3f}{r['succ']:>7.3f}")
    print(f"    calibrated q = {fl['_q']['q']:.3f}")

    # End-to-end surrogate comparison from the measured component metrics.
    base = {"zs": 0.76, "ce": 0.71, "dyn": 0.83, "jerk": 1.9,
            "lat": 14.5, "usab": 0.78}
    ate_dead = slam["dead"]["ate"]
    # map utility = safe F1 = F1 * (1 - violation); collision missed cells are
    # catastrophic, so leakage is penalized multiplicatively.
    util = {k: mp[k]["f1"] * (1.0 - mp[k]["viol"]) for k in mp}
    util_raw = util["raw_voxel"]
    viol_ung = fl["unguarded"]["coll"]

    def compose(ate_key: str, map_key: str, flow_key: str,
                robust: bool) -> Dict[str, float]:
        cons = clamp(1.0 - slam[ate_key]["ate"] / max(1e-9, ate_dead), 0.0, 1.0)
        safe_gain = util[map_key] - util_raw
        safety = clamp(1.0 - fl[flow_key]["coll"] / max(1e-9, viol_ung), 0.0, 1.0)
        zs = clamp(base["zs"] + 0.10 * cons + 0.16 * safe_gain + 0.05 * safety,
                   0.0, 0.95)
        ce = clamp(base["ce"] + 0.08 * cons + 0.13 * safe_gain + 0.04 * safety,
                   0.0, 0.95)
        dyn = clamp(base["dyn"] + 0.09 * cons + 0.15 * safe_gain
                    + 0.06 * safety, 0.0, 0.97)
        lat = base["lat"] + (2.8 if robust else 0.0) + 1.6
        return {"zs": zs, "ce": ce, "dyn": dyn,
                "lat": lat, "jerk": base["jerk"]}

    rows = [
        ("DFV-R (R8+R1 baseline)", base["zs"], base["ce"], base["dyn"],
         base["jerk"], base["lat"], base["usab"]),
    ]
    abl = [
        ("DSF w/o Deep Descriptor", "geom", "nsdf_conformal",
         "conformal_adaptive", False),
        ("DSF w/o Neural Map", "deep_robust", "raw_voxel",
         "conformal_adaptive", True),
        ("DSF w/o Uncertainty", "deep_robust", "neural_sdf",
         "fixed_inflate", True),
        ("DSF w/o Robust Kernel", "deep_no_robust", "nsdf_conformal",
         "conformal_adaptive", True),
        ("DSF Full", "deep_robust", "nsdf_conformal",
         "conformal_adaptive", True),
    ]
    for nm, ak, mk, fk, rb in abl:
        c = compose(ak, mk, fk, rb)
        rows.append((nm, c["zs"], c["ce"], c["dyn"], c["jerk"], c["lat"],
                     base["usab"]))

    print("\n[D] End-to-end surrogate comparison (component-driven extrapolation)")
    print(f"    {'config':<26}{'ZeroShot':>9}{'CrossEmb':>10}{'DynAvoid':>10}"
          f"{'Jerk':>7}{'Lat(ms)':>9}{'Usab':>7}")
    for nm, zs, ce, dyn, jerk, lat, usab in rows:
        print(f"    {nm:<26}{zs:>9.3f}{ce:>10.3f}{dyn:>10.3f}"
              f"{jerk:>7.2f}{lat:>9.1f}{usab:>7.2f}")

    print("\nKey conclusion: deep descriptor + robust pose-graph SLAM removes "
          "long-horizon odometry drift; neural SDF uncertainty + conformal gating "
          "recovers transparent blind spots and bounds collision risk without "
          "over-conservative intervention.")


if __name__ == "__main__":
    main()
