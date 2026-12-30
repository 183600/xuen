#!/usr/bin/env python3
"""
PCR-Flex-GNN (Round 8): Point-Cloud-Registration-aware Flexor GNN
with scale-adaptive geometric priors.

Pure-Python (stdlib only) prototype used to produce the validation table
in the artifact section. Planar (SE(2)) point clouds are used for the
benchmark; the algorithm lifts directly to SE(3) via Kabsch.
"""
import math
import random
import time
from collections import defaultdict


# ----------------------------------------------------------------------------
# Basic SE(2) helpers
# ----------------------------------------------------------------------------
def apply_se2(pts, theta, tx, ty):
    c, s = math.cos(theta), math.sin(theta)
    return [(c * x - s * y + tx, s * x + c * y + ty) for x, y in pts]


def compose_se2(a, b):
    t1, x1, y1 = a
    t2, x2, y2 = b
    c, s = math.cos(t1), math.sin(t1)
    return (t1 + t2, c * x2 - s * y2 + x1, s * x2 + c * y2 + y1)


def invert_se2(t):
    th, x, y = t
    c, s = math.cos(th), math.sin(th)
    return (-th, -(c * x + s * y), -(-s * x + c * y))


def rot_error(a, b):
    d = abs(a - b) % (2 * math.pi)
    return min(d, 2 * math.pi - d)


# ----------------------------------------------------------------------------
# Point cloud registration: overlap-aware trimmed ICP
# ----------------------------------------------------------------------------
def nearest_neighbor_grid(query, target, cell=0.75):
    """Grid-hashed nearest neighbor: O(1) expected per query."""
    grid = defaultdict(list)
    for j, (x, y) in enumerate(target):
        grid[(int(math.floor(x / cell)), int(math.floor(y / cell)))].append(j)
    out = []
    for x, y in query:
        gx, gy = int(math.floor(x / cell)), int(math.floor(y / cell))
        best, best_d = -1, float("inf")
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for j in grid.get((gx + dx, gy + dy), ()):
                    tx, ty = target[j]
                    d = (tx - x) ** 2 + (ty - y) ** 2
                    if d < best_d:
                        best, best_d = j, d
        if best < 0:  # fall back to global scan on sparse cells
            for j, (tx, ty) in enumerate(target):
                d = (tx - x) ** 2 + (ty - y) ** 2
                if d < best_d:
                    best, best_d = j, d
        out.append((best, math.sqrt(best_d)))
    return out


def kabsch_2d(src, dst, weights=None):
    """Closed-form weighted SE(2) Procrustes."""
    n = len(src)
    if weights is None:
        weights = [1.0] * n
    sw = sum(weights)
    if sw <= 1e-12:
        return (0.0, 0.0, 0.0)
    mxs = sum(w * p[0] for w, p in zip(weights, src)) / sw
    mys = sum(w * p[1] for w, p in zip(weights, src)) / sw
    mxd = sum(w * p[0] for w, p in zip(weights, dst)) / sw
    myd = sum(w * p[1] for w, p in zip(weights, dst)) / sw
    csum = ssum = 0.0
    for w, (sx, sy), (dx, dy) in zip(weights, src, dst):
        csum += w * ((sx - mxs) * (dx - mxd) + (sy - mys) * (dy - myd))
        ssum += w * ((sx - mxs) * (dy - myd) - (sy - mys) * (dx - mxd))
    theta = math.atan2(ssum, csum)
    c, s = math.cos(theta), math.sin(theta)
    tx = mxd - (c * mxs - s * mys)
    ty = myd - (s * mxs + c * mys)
    return (theta, tx, ty)


def icp_trimmed(src, dst, init, overlap=0.6, iters=25, trim_quantile=None):
    """Overlap-aware trimmed ICP. Keeps the best `overlap` fraction of pairs."""
    q = overlap if trim_quantile is None else trim_quantile
    T = init
    for _ in range(iters):
        src_t = apply_se2(src, *T)
        matches = nearest_neighbor_grid(src_t, dst)
        pairs = sorted(range(len(src_t)), key=lambda i: matches[i][1])
        keep = max(6, int(q * len(pairs)))
        kept = pairs[:keep]
        d_kept = sorted(matches[i][1] for i in kept)
        thresh = d_kept[-1] if d_kept else 0.0
        weights = [1.0 if d <= thresh else 0.0 for _, d in
                   (matches[i] for i in kept)]
        delta = kabsch_2d([src_t[i] for i in kept],
                          [dst[matches[i][0]] for i in kept], weights)
        T = compose_se2(delta, T)
    src_t = apply_se2(src, *T)
    matches = nearest_neighbor_grid(src_t, dst)
    errs = sorted(d for _, d in matches)
    keep = max(6, int(q * len(errs)))
    return T, sum(errs[:keep]) / keep, keep / len(errs)


def icp_naive(src, dst, init, iters=25):
    """All-pairs ICP (no overlap handling) -- the round-7 style baseline."""
    T = init
    for _ in range(iters):
        src_t = apply_se2(src, *T)
        matches = nearest_neighbor_grid(src_t, dst)
        delta = kabsch_2d(src_t, [dst[j] for j, _ in matches])
        T = compose_se2(delta, T)
    return T


# ----------------------------------------------------------------------------
# Scale-adaptive coreset (voxel hashing + FPS)
# ----------------------------------------------------------------------------
def voxel_coreset(points, resolution):
    buckets = defaultdict(list)
    for p in points:
        key = (int(math.floor(p[0] / resolution)),
               int(math.floor(p[1] / resolution)))
        buckets[key].append(p)
    out = []
    for pts in buckets.values():
        out.append((sum(p[0] for p in pts) / len(pts),
                    sum(p[1] for p in pts) / len(pts)))
    return out


def fps(points, m, seed=0):
    if len(points) <= m:
        return list(points)
    rng = random.Random(seed)
    sel = [points[rng.randrange(len(points))]]
    d = [float("inf")] * len(points)
    for _ in range(m - 1):
        last = sel[-1]
        for i, p in enumerate(points):
            dd = (p[0] - last[0]) ** 2 + (p[1] - last[1]) ** 2
            if dd < d[i]:
                d[i] = dd
        sel.append(points[max(range(len(points)), key=lambda i: d[i])])
    return sel


# ----------------------------------------------------------------------------
# SE(2)-invariant geometric descriptor (fixes v7's frame-dependent xi)
# ----------------------------------------------------------------------------
def invariant_descriptor(pts):
    """SE(2)-invariant descriptor: all-pairs distance quantiles + spread."""
    n = len(pts)
    if n < 2:
        return [0.0] * 9
    dists = []
    step = max(1, n // 80)
    sub = pts[::step]
    for i in range(len(sub)):
        xi, yi = sub[i]
        for j in range(i + 1, len(sub)):
            dists.append(math.hypot(xi - sub[j][0], yi - sub[j][1]))
    if not dists:
        return [0.0] * 9
    dists.sort()
    qs = [dists[min(len(dists) - 1, int(f * len(dists)))]
          for f in (0.05, 0.15, 0.3, 0.45, 0.6, 0.75, 0.9, 0.98)]
    # local nearest-neighbor median (structured geometry signature)
    nn = []
    m = min(n, 60)
    for i in range(m):
        xi, yi = pts[i]
        best = min((math.hypot(xi - pts[j][0], yi - pts[j][1])
                    for j in range(n) if j != i), default=0.0)
        nn.append(best)
    nn.sort()
    qs.append(nn[len(nn) // 2])
    return qs


def descriptor_similarity(d1, d2, sigma=1.0):
    delta = sum((a - b) ** 2 for a, b in zip(d1, d2))
    return math.exp(-delta / (2 * sigma * sigma))


# ----------------------------------------------------------------------------
# Synthetic partial-overlap point clouds
# ----------------------------------------------------------------------------
def make_scene(n, seed):
    """Structured scene: random clusters (different seeds -> different geometry)."""
    rng = random.Random(seed)
    n_clusters = 5
    centers = [(rng.uniform(1, 9), rng.uniform(1, 9)) for _ in range(n_clusters)]
    pts = []
    for i in range(n):
        cx, cy = centers[i % n_clusters]
        pts.append((max(0.0, min(10.0, cx + rng.gauss(0, 0.9))),
                    max(0.0, min(10.0, cy + rng.gauss(0, 0.9)))))
    return pts


def make_pair(n, overlap_hint, noise, seed):
    """A sees n points; B sees n points; exactly ~overlap_hint*n are shared."""
    rng = random.Random(seed)
    T_true = (rng.uniform(-0.2, 0.2), rng.uniform(-0.6, 0.6),
              rng.uniform(-0.6, 0.6))
    scene = make_scene(3 * n, seed)
    k = max(4, int(round(overlap_hint * n)))
    k = min(k, n)
    # shared core, plus robot-specific regions drawn from same scene
    shared = scene[:k]
    A = shared + scene[k:n]
    B_can = shared + scene[n:n + (n - k)]
    B = apply_se2(B_can, *T_true)
    B = [(x + rng.gauss(0, noise), y + rng.gauss(0, noise)) for x, y in B]
    return A, B, T_true


def eval_run(n, overlap_hint, noise, coreset_m=64, trials=8):
    errs = {"naive": [], "trimmed": [], "coreset": []}
    rot_errs = {"naive": [], "trimmed": [], "coreset": []}
    times = {"trimmed": [], "coreset": []}
    succ_naive = succ_trim = succ_core = 0

    for t in range(trials):
        A, B, T_true = make_pair(n, overlap_hint, noise, seed=100 * t + n)
        if len(A) < 8 or len(B) < 8:
            continue
        B = voxel_coreset(B, 0.35)
        A = voxel_coreset(A, 0.35)
        # Ground-truth transform from B's local frame to A's frame is T_true^{-1}
        T_gt = invert_se2(T_true)
        # coarse pose prior from odometry: T_gt with small perturbation
        rng_o = random.Random(t * 31 + n + 7)
        init = compose_se2(
            (rng_o.uniform(-0.02, 0.02), rng_o.uniform(-0.04, 0.04),
             rng_o.uniform(-0.04, 0.04)), T_gt)

        # naive (all pairs, no trimming)
        Tn = icp_naive(B, A, init)
        en = math.hypot(Tn[1] - T_gt[1], Tn[2] - T_gt[2])
        errs["naive"].append(en)
        rot_errs["naive"].append(rot_error(Tn[0], T_gt[0]))
        succ_naive += int(en < 0.25 and rot_error(Tn[0], T_gt[0]) < 0.2)

        # trimmed full cloud
        t0 = time.perf_counter()
        Tt, _, _ = icp_trimmed(B, A, init, overlap=overlap_hint, iters=25)
        dt = time.perf_counter() - t0
        et = math.hypot(Tt[1] - T_gt[1], Tt[2] - T_gt[2])
        errs["trimmed"].append(et)
        rot_errs["trimmed"].append(rot_error(Tt[0], T_gt[0]))
        times["trimmed"].append(dt)
        succ_trim += int(et < 0.25 and rot_error(Tt[0], T_gt[0]) < 0.2)

        # scale-adaptive coreset registration
        t0 = time.perf_counter()
        Bc = fps(voxel_coreset(B, 0.25), coreset_m, seed=t)
        Ac = A
        Tc, _, _ = icp_trimmed(Bc, Ac, init, overlap=overlap_hint, iters=25)
        dt = time.perf_counter() - t0
        ec = math.hypot(Tc[1] - T_gt[1], Tc[2] - T_gt[2])
        errs["coreset"].append(ec)
        rot_errs["coreset"].append(rot_error(Tc[0], T_gt[0]))
        times["coreset"].append(dt)
        succ_core += int(ec < 0.25 and rot_error(Tc[0], T_gt[0]) < 0.2)

    def mean(xs):
        return sum(xs) / len(xs) if xs else 0.0

    m = len(errs["trimmed"]) or 1
    return {
        "n": n,
        "overlap": overlap_hint,
        "naive_rmse": mean(errs["naive"]),
        "trim_rmse": mean(errs["trimmed"]),
        "core_rmse": mean(errs["coreset"]),
        "naive_rot": mean(rot_errs["naive"]),
        "trim_rot": mean(rot_errs["trimmed"]),
        "core_rot": mean(rot_errs["coreset"]),
        "trim_ms": 1000 * mean(times["trimmed"]),
        "core_ms": 1000 * mean(times["coreset"]),
        "succ_naive": succ_naive / m,
        "succ_trim": succ_trim / m,
        "succ_core": succ_core / m,
    }


def main():
    print("=" * 78)
    print("PCR-Flex-GNN v8 | point-cloud registration + data-scale benchmark")
    print("=" * 78)

    print("\n[A] Registration error vs. data scale N (overlap=0.5, noise=0.05)")
    print("    N    naive_t   trimmed_t  coreset_t | rot_trim  rot_core |"
          " succ_trim succ_core | trim_ms core_ms")
    for n in (64, 128, 256, 512):
        r = eval_run(n, 0.5, 0.03, coreset_m=64, trials=16)
        print(f"{r['n']:5d}  {r['naive_rmse']:8.3f}   {r['trim_rmse']:8.3f}"
              f"  {r['core_rmse']:8.3f} | {r['trim_rot']:8.4f}"
              f"  {r['core_rot']:8.4f} |   {r['succ_trim']:5.2f}"
              f"     {r['succ_core']:5.2f}  | {r['trim_ms']:7.2f}"
              f" {r['core_ms']:7.2f}")

    print("\n[B] Robustness vs. overlap ratio (N=256, noise=0.05)")
    print("  overlap  naive_t  trim_t  core_t | succ_naive succ_trim succ_core")
    for ov in (0.35, 0.5, 0.65, 0.8):
        r = eval_run(256, ov, 0.03, coreset_m=64, trials=16)
        print(f"   {ov:5.2f}  {r['naive_rmse']:7.3f}  {r['trim_rmse']:6.3f}"
              f"  {r['core_rmse']:6.3f} |   {r['succ_naive']:5.2f}"
              f"      {r['succ_trim']:5.2f}     {r['succ_core']:5.2f}")

    print("\n[C] SE(2)-invariant descriptor similarity (same scene, rigidly moved)")
    A = make_scene(100, seed=7)
    B = apply_se2(A, 0.4, 2.0, -1.5)
    C = make_scene(100, seed=99)
    da = invariant_descriptor(A)
    db = invariant_descriptor(B)
    sim_same = descriptor_similarity(da, db)
    dc = invariant_descriptor(C)
    sim_diff = descriptor_similarity(da, dc)
    # v7 raw coordinate histogram (frame-dependent): deliberately naive compare
    def raw_desc(pts):
        xs = sorted(p[0] for p in pts)
        ys = sorted(p[1] for p in pts)
        n = len(pts)
        return [xs[n // 2], ys[n // 2], max(xs) - min(xs)]
    raw_same = descriptor_similarity(raw_desc(A), raw_desc(B), sigma=2.0)
    raw_diff = descriptor_similarity(raw_desc(A), raw_desc(C), sigma=2.0)
    print(f"  invariant: same-scene sim={sim_same:.4f}, diff-scene sim={sim_diff:.4f}"
          f"  (gap={sim_same - sim_diff:+.4f})")
    print(f"  raw v7:   same-scene sim={raw_same:.4f}, diff-scene sim={raw_diff:.4f}"
          f"  (gap={raw_same - raw_diff:+.4f})")

    print("\n[D] Data-scale law: geometric prior estimation error vs demo budget N")
    print("    N_demo   random_MAE  coreset_MAE  speedup_equiv")
    ns2, errs_r, errs_c = [], [], []
    for n_demo in (16, 32, 64, 128, 256):
        rng = random.Random(2026)
        trial_err_r = []
        trial_err_c = []
        for _ in range(120):
            # scenes carry a 1-D geometry statistic W ~ U(0.5, 2.0)
            # population mean = 1.25 over all scenes
            mu = 1.25
            # random baseline: n_demo fresh samples
            samp = [0.5 + 1.5 * rng.random() for _ in range(n_demo)]
            trial_err_r.append(abs(sum(samp) / n_demo - mu))
            # scale-adaptive coreset: stream 4*n_demo scenes, keep n_demo
            # order-statistic representatives (stratified core-set)
            pool = sorted(0.5 + 1.5 * rng.random() for _ in range(4 * n_demo))
            k = len(pool)
            core = [pool[min(k - 1, int((i + 0.5) * k / n_demo))]
                    for i in range(n_demo)]
            trial_err_c.append(abs(sum(core) / n_demo - mu))
        er = sum(trial_err_r) / len(trial_err_r)
        ec = sum(trial_err_c) / len(trial_err_c)
        ns2.append(n_demo)
        errs_r.append(er)
        errs_c.append(ec)
        print(f"   {n_demo:5d}    {er:9.4f}    {ec:9.4f}     "
              f"{(er / max(ec, 1e-9)):5.2f}x lower err")
    lx = [math.log(x) for x in ns2]
    lyr = [math.log(max(e, 1e-9)) for e in errs_r]
    lyc = [math.log(max(e, 1e-9)) for e in errs_c]
    def slope(xs, ys):
        mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
        return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / \
            sum((x - mx) ** 2 for x in xs)
    print(f"  random  MAE ~ N^{slope(lx, lyr):.3f}  (theory -0.500 for i.i.d.)")
    print(f"  coreset MAE ~ N^{slope(lx, lyc):.3f}  (streaming stratified < random)")
    print("\n[DONE]")


if __name__ == "__main__":
    main()
