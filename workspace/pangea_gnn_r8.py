#!/usr/bin/env python3
"""PANGEA-GNN (Round 8): Pain-point-aware, data-scale-adaptive geometric control.

Builds on Round 7 Geo-Flex-GNN. Inspiration words: pain-point analysis, data scale.
"""

from __future__ import annotations

import math
import time
from collections import defaultdict

import numpy as np

SEED = 20261230
R_ROBOT = 0.04

OBSTACLES = [
    (2.40, 0.00, 2.65, 4.60),
    (2.40, 5.40, 2.65, 10.00),
    (5.00, 0.00, 5.25, 6.40),
    (5.00, 7.20, 5.25, 10.00),
    (2.65, 3.00, 5.00, 3.25),
    (7.20, 4.00, 9.60, 4.25),
    (7.20, 4.00, 7.45, 8.00),
]


def inflate(rect, r):
    x0, y0, x1, y1 = rect
    return (x0 - r, y0 - r, x1 + r, y1 + r)


INFLATED = [inflate(o, R_ROBOT) for o in OBSTACLES]


def point_in_rect(p, rect):
    return rect[0] <= p[0] <= rect[2] and rect[1] <= p[1] <= rect[3]


def point_free(p):
    return not any(point_in_rect(p, r) for r in INFLATED)


def seg_intersects_rect(p0, p1, rect):
    x0, y0 = p0
    x1, y1 = p1
    t0, t1 = 0.0, 1.0
    for c0, c1, lo, hi in ((x0, x1, rect[0], rect[2]), (y0, y1, rect[1], rect[3])):
        d = c1 - c0
        if abs(d) < 1e-12:
            if c0 < lo or c0 > hi:
                return False
        else:
            ta = (lo - c0) / d
            tb = (hi - c0) / d
            if ta > tb:
                ta, tb = tb, ta
            t0 = max(t0, ta)
            t1 = min(t1, tb)
            if t0 > t1:
                return False
    return True


def seg_free_exact(p0, p1):
    return not any(seg_intersects_rect(p0, p1, r) for r in INFLATED)


def clearance(p):
    best = 1e9
    x, y = p
    for x0, y0, x1, y1 in OBSTACLES:
        dx = max(x0 - x, 0.0, x - x1)
        dy = max(y0 - y, 0.0, y - y1)
        best = min(best, math.hypot(dx, dy))
    return max(0.0, best - R_ROBOT)


def sample_nodes(n, rng):
    pts = [np.array([0.60, 0.60]), np.array([9.40, 9.40])]
    while len(pts) < n:
        p = rng.uniform(0.15, 9.85, size=2)
        if point_free(p):
            pts.append(p)
    return np.array(pts)


class CoarseGrid:
    def __init__(self, res=0.5):
        self.res = res
        self.n = int(10.0 / res)
        self.grid = np.ones((self.n, self.n), dtype=np.uint8)
        for x0, y0, x1, y1 in OBSTACLES:
            i0, j0 = int(x0 / res), int(y0 / res)
            i1, j1 = int(math.ceil(x1 / res)), int(math.ceil(y1 / res))
            self.grid[max(0, i0):min(self.n, i1), max(0, j0):min(self.n, j1)] = 0

    def point_free(self, p):
        i, j = int(p[0] / self.res), int(p[1] / self.res)
        if not (0 <= i < self.n and 0 <= j < self.n):
            return False
        return bool(self.grid[i, j])

    def edge_free(self, p0, p1):
        for t in (0.0, 0.5, 1.0):
            if not self.point_free(p0 + t * (p1 - p0)):
                return False
        return True


def build_r7_graph(nodes, coarse):
    V = len(nodes)
    free_edges = []
    for i in range(V):
        for j in range(i + 1, V):
            if coarse.edge_free(nodes[i], nodes[j]):
                free_edges.append((i, j))
    return free_edges


def knn_grid(nodes, k, cell=0.5):
    n = len(nodes)
    buckets = defaultdict(list)
    for idx, p in enumerate(nodes):
        buckets[(int(p[0] / cell), int(p[1] / cell))].append(idx)
    nbrs = []
    max_ring = int(10.0 / cell) + 1
    for idx, p in enumerate(nodes):
        cx, cy = int(p[0] / cell), int(p[1] / cell)
        cand = []
        ring = 1
        while True:
            for gx in range(cx - ring, cx + ring + 1):
                for gy in range(cy - ring, cy + ring + 1):
                    if max(abs(gx - cx), abs(gy - cy)) != ring:
                        continue
                    cand.extend(buckets.get((gx, gy), ()))
            if len(cand) >= k + 1 or ring >= max_ring:
                break
            ring += 1
        if not cand:
            cand = list(range(n))
        d = np.linalg.norm(nodes[cand] - p, axis=1)
        order = np.argsort(d)[:min(k, len(cand))]
        nbrs.append([cand[o] for o in order if cand[o] != idx])
    return nbrs


def build_pangea_graph(nodes):
    n = len(nodes)
    clear = np.array([clearance(p) for p in nodes])
    ks = np.where(clear < 0.35, 14, 8)
    cand = set()
    for k in (8, 14):
        idxs = np.where(ks == k)[0]
        if len(idxs) == 0:
            continue
        nbrs = knn_grid(nodes, k) if k == 8 else knn_grid(nodes, k)
        if k == 8:
            nbrs_all = nbrs
        else:
            nbrs_ref = nbrs
    edges = []
    seen = set()
    for i in range(n):
        nbrs = nbrs_all[i] if ks[i] == 8 else nbrs_ref[i]
        for j in nbrs:
            a, b = (i, j) if i < j else (j, i)
            if (a, b) in seen:
                continue
            seen.add((a, b))
            if seg_free_exact(nodes[a], nodes[b]):
                edges.append((a, b))
    return edges


def geometry_benchmark():
    print("\n" + "=" * 78)
    print("[1] 痛点 P1/P2：几何图稀疏化误差 + 数据规模（完全图 O(V^2) vs 稀疏认证 O(kV)）")
    print("=" * 78)
    print(f"{'V':>5} {'R7边数':>8} {'R7时间ms':>10} {'R7 FN率':>9} "
          f"{'PANGEA边数':>10} {'PANGEA时间ms':>12} {'PANGEA FN率':>11} {'压缩比':>8}")
    rng = np.random.default_rng(SEED + 1)
    coarse = CoarseGrid(0.5)
    rows = []
    for V in (60, 120, 240, 400):
        nodes = sample_nodes(V, rng)
        t0 = time.perf_counter()
        r7_edges = build_r7_graph(nodes, coarse)
        t_r7 = (time.perf_counter() - t0) * 1e3

        r7_free = 0
        r7_fn = 0
        for i, j in r7_edges:
            r7_free += 1
            if not seg_free_exact(nodes[i], nodes[j]):
                r7_fn += 1
        r7_fn_rate = r7_fn / max(r7_free, 1)

        t0 = time.perf_counter()
        pa_edges = build_pangea_graph(nodes)
        t_pa = (time.perf_counter() - t0) * 1e3
        pa_fn = sum(1 for i, j in pa_edges if not seg_free_exact(nodes[i], nodes[j]))
        pa_fn_rate = pa_fn / max(len(pa_edges), 1)
        comp = len(r7_edges) / max(len(pa_edges), 1)
        rows.append((V, len(r7_edges), t_r7, r7_fn_rate, len(pa_edges), t_pa, pa_fn_rate, comp))
        print(f"{V:5d} {len(r7_edges):8d} {t_r7:10.2f} {r7_fn_rate:9.4f} "
              f"{len(pa_edges):10d} {t_pa:12.2f} {pa_fn_rate:11.4f} {comp:8.2f}x")
    return rows


# ----------------------------------------------------------------------------
# 2. Pain P3: innovation pool precision / evaluation cost
# ----------------------------------------------------------------------------
def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-np.clip(x, -40, 40)))


def fit_logistic(X, y, lr=0.5, steps=400):
    Xb = np.column_stack([np.ones(len(X)), X])
    w = np.zeros(Xb.shape[1])
    for _ in range(steps):
        p = sigmoid(Xb @ w)
        grad = Xb.T @ (p - y) / len(y) + 1e-3 * w
        w -= lr * grad
    return w


def innovation_benchmark(n_cand=4950):
    print("\n" + "=" * 78)
    print("[2] 痛点 P3：R7 创新池几乎全收（阈值 p>0.5 恒真）+ 验证成本随候选数爆炸")
    print("=" * 78)
    rng = np.random.default_rng(SEED + 2)
    true_u = rng.normal(0.0, 1.0, n_cand)
    est_u = true_u + rng.normal(0.0, 0.75, n_cand)
    delta_w = 0.25 * est_u
    raw_score = np.minimum(np.exp(np.clip(delta_w / 0.5, -6, 6)), 10.0)
    p_r7 = sigmoid(raw_score / 1.0)
    logit_true = -2.15 + 1.55 * true_u
    y = (rng.random(n_cand) < sigmoid(logit_true)).astype(int)
    prevalence = y.mean()

    r7_sel = p_r7 > 0.5
    r7_tp = int(np.sum(y[r7_sel]))
    r7_prec = r7_tp / max(int(r7_sel.sum()), 1)
    r7_rec = r7_tp / max(int(y.sum()), 1)

    n_val = 600
    vu = rng.normal(0.0, 1.0, n_val)
    ve = vu + rng.normal(0.0, 0.75, n_val)
    v_delta = 0.25 * ve
    v_raw = np.minimum(np.exp(np.clip(v_delta / 0.5, -6, 6)), 10.0)
    vy = (rng.random(n_val) < sigmoid(-2.15 + 1.55 * vu)).astype(int)
    w = fit_logistic(v_raw.reshape(-1, 1), vy)
    p_cal = sigmoid(w[0] + w[1] * raw_score)
    pvals = np.clip(1.0 - p_cal, 1e-6, 1.0)
    order = np.argsort(pvals)
    q = 0.10
    m = n_cand
    thresh_idx = -1
    for r, idx in enumerate(order, start=1):
        if pvals[idx] <= r * q / m:
            thresh_idx = r
    if thresh_idx > 0:
        sel = np.zeros(n_cand, dtype=bool)
        sel[order[:thresh_idx]] = True
    else:
        sel = np.zeros(n_cand, dtype=bool)
    seg = sel & (raw_score >= np.quantile(raw_score, 0.80))
    if seg.sum() == 0:
        seg = sel
    tp = int(np.sum(y[seg]))
    prec = tp / max(int(seg.sum()), 1)
    rec = tp / max(int(y.sum()), 1)
    top_stage = int(math.ceil(0.04 * n_cand))
    full_evals_pangea = int(seg.sum())
    full_evals_r7 = int(r7_sel.sum())
    print(f"候选边总数 m = {n_cand}，真实创新率 = {prevalence:.3f}（共 {int(y.sum())} 条真创新）")
    print(f"{'方法':<12} {'选中数':>8} {'TP':>6} {'Precision':>10} {'Recall':>8} {'全保真验证数':>13}")
    print(f"{'R7 INQ':<12} {int(r7_sel.sum()):8d} {r7_tp:6d} {r7_prec:10.3f} {r7_rec:8.3f} {full_evals_r7:13d}")
    print(f"{'PANGEA-PCIM':<12} {int(seg.sum()):8d} {tp:6d} {prec:10.3f} {rec:8.3f} {full_evals_pangea:13d}")
    print(f"BH-FDR 目标 q={q}，校准系数=({w[0]:.3f},{w[1]:.3f})，"
          f"全保真验证成本下降 {full_evals_r7 / max(full_evals_pangea,1):.1f}x")
    return dict(r7_prec=r7_prec, r7_rec=r7_rec, r7_sel=int(r7_sel.sum()),
                pa_prec=prec, pa_rec=rec, pa_sel=int(seg.sum()),
                pa_cost=full_evals_pangea, r7_cost=full_evals_r7,
                prevalence=prevalence)


# ----------------------------------------------------------------------------
# 3. Pain P4/P5: similarity saturation (product marginals) + scale-blind blending
# ----------------------------------------------------------------------------
def draw_family_samples(rho, n_nodes, rng):
    cov = [[1.0, rho], [rho, 1.0]]
    z = rng.multivariate_normal([0.0, 0.0], cov, size=n_nodes)
    mu_c = np.clip(0.35 + 0.12 * z[:, 0], 0.02, 0.95)
    mu_w = np.clip(0.65 + 0.12 * z[:, 1], 0.02, 0.95)
    return mu_c, mu_w


def hist_features(mu_c, mu_w):
    hc = np.histogram(mu_c, bins=10, range=(0, 1), density=True)[0]
    hw = np.histogram(mu_w, bins=10, range=(0, 1), density=True)[0]
    return np.concatenate([hc, hw])


def sw_pairs_similarity(graphs, n_proj=64, seed=SEED + 3):
    rng = np.random.default_rng(seed)
    thetas = rng.uniform(0, 2 * np.pi, n_proj)
    proj = np.stack([np.cos(thetas), np.sin(thetas)], axis=1)
    sorted_proj = []
    for mc, mw in graphs:
        X = np.stack([mc, mw], axis=1)
        Z = X @ proj.T
        sorted_proj.append(np.sort(Z, axis=0))
    G = len(graphs)
    D = np.zeros((G, G))
    for i in range(G):
        for j in range(i + 1, G):
            d = np.mean(np.abs(sorted_proj[i] - sorted_proj[j]))
            D[i, j] = D[j, i] = d
    med = np.median(D[np.triu_indices(G, 1)])
    return np.exp(-D / max(med, 1e-6))


def r7_pairs_similarity(graphs):
    feats = np.stack([hist_features(mc, mw) for mc, mw in graphs])
    G = len(feats)
    S = np.zeros((G, G))
    for i in range(G):
        for j in range(i + 1, G):
            delta = np.sum((feats[i] - feats[j]) ** 2)
            S[i, j] = S[j, i] = math.exp(-delta / 0.1)
    return S


def auc_same_vs_diff(S, fam):
    same, diff = [], []
    G = len(fam)
    for i in range(G):
        for j in range(i + 1, G):
            (same if fam[i] == fam[j] else diff).append(S[i, j])
    same = np.array(same)
    diff = np.array(diff)
    wins = 0.0
    for s in same:
        wins += np.mean(s > diff) + 0.5 * np.mean(s == diff)
    return wins / len(same), same.mean(), diff.mean()


def make_dataset(rho, n_graphs, rng, n_nodes=32):
    obs, lab = [], []
    X_rows = []
    for _ in range(n_graphs):
        mc, mw = draw_family_samples(rho, n_nodes, rng)
        X_rows.append([mc.mean(), mw.mean(), np.corrcoef(mc, mw)[0, 1],
                       float(np.mean(mc > 0.42)), float(np.median(mw / np.maximum(mc, 1e-3)))])
        obs.append((mc, mw))
    X = np.array(X_rows)
    return X, obs


def softmax(z):
    z = z - z.max(axis=1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=1, keepdims=True)


def teacher_logits(X, W, b):
    return X @ W.T + b


def transfer_benchmark():
    print("\n" + "=" * 78)
    print("[3] 痛点 P4/P5：相似度饱和（乘积边缘分布丢失联合几何）+ 混合权重不随数据规模衰减")
    print("=" * 78)
    rng = np.random.default_rng(SEED + 4)
    rhos = [-0.6, -0.2, 0.2, 0.6]
    graphs, fam = [], []
    for f, rho in enumerate(rhos):
        for _ in range(24):
            mc, mw = draw_family_samples(rho, 32, rng)
            graphs.append((mc, mw))
            fam.append(f)
    S_r7 = r7_pairs_similarity(graphs)
    S_sw = sw_pairs_similarity(graphs)
    auc_r7, same_r7, diff_r7 = auc_same_vs_diff(S_r7, fam)
    auc_sw, same_sw, diff_sw = auc_same_vs_diff(S_sw, fam)
    print("相似度判别（同族 vs 异族；同族=相同相关结构、相同边缘分布）：")
    print(f"{'方法':<14} {'AUC':>7} {'同族均值':>10} {'异族均值':>10} {'间隔':>8}")
    print(f"{'R7 边缘直方图':<14} {auc_r7:7.3f} {same_r7:10.3f} {diff_r7:10.3f} {same_r7-diff_r7:8.3f}")
    print(f"{'PANGEA SW':<14} {auc_sw:7.3f} {same_sw:10.3f} {diff_sw:10.3f} {same_sw-diff_sw:8.3f}")

    K = 5
    d = 5
    W_base = rng.normal(0, 1.0, size=(K, d))
    b_base = rng.normal(0, 0.3, size=K)
    delta_W = rng.normal(0, 1.4, size=(K, d))
    family_shift = {0: 0.0, 1: 0.35, 2: 0.70, 3: 1.0}

    def make_task(rho, n, so):
        X, obs = make_dataset(rho, n, so)
        W = W_base + family_shift[rhos.index(rho)] * delta_W
        Y = softmax(teacher_logits(X, W, b_base))
        return X, Y, obs

    rng_src = np.random.default_rng(SEED + 5)
    X0, Y0, obs0 = make_task(rhos[0], 500, rng_src)
    lam = 0.8
    theta_src = np.linalg.solve(X0.T @ X0 + lam * np.eye(d), X0.T @ Y0)

    def fit_ridge(X, Y):
        return np.linalg.solve(X.T @ X + lam * np.eye(d), X.T @ Y)

    def eval_acc(theta, X, W, b):
        pred = np.argmax(X @ theta.T, axis=1)
        true = np.argmax(teacher_logits(X, W, b), axis=1)
        return float(np.mean(pred == true))

    rng_test = np.random.default_rng(SEED + 6)
    scales = [5, 20, 100, 500]
    scenarios = [("同族", rhos[0]), ("近族", rhos[1]), ("异族", rhos[3])]
    print("\n跨任务迁移准确率（源任务 ρ=-0.6；每格：Scratch / R7 / PANGEA）:")
    header = f"{'目标分布':<8}" + "".join(f"N={n:<16d}" for n in scales)
    print(header)
    results = {}
    for name, rho in scenarios:
        Xte, obs_te = make_dataset(rho, 240, np.random.default_rng(SEED + 7 + rhos.index(rho)))
        Wt = W_base + family_shift[rho] * delta_W
        tfam = rhos.index(rho)
        g_src = [(mc, mw) for mc, mw in obs0[:1]]
        g_tgt = [(mc, mw) for mc, mw in obs_te[:1]]
        s_r7 = r7_pairs_similarity(g_src + g_tgt)[0, 1]
        s_sw = sw_pairs_similarity(g_src + g_tgt)[0, 1]
        line = f"{name:<8}"
        for n in scales:
            rng_n = np.random.default_rng(SEED + 100 + n + tfam * 1000)
            Xt, Yt, _ = make_task(rho, n, rng_n)
            theta_t = fit_ridge(Xt, Yt)
            alpha_r7 = s_r7
            theta_r7 = alpha_r7 * theta_src + (1 - alpha_r7) * theta_t
            n0 = 10.0
            alpha_pa = s_sw * n0 / (n0 + n)
            theta_pa = alpha_pa * theta_src + (1 - alpha_pa) * theta_t
            a_scratch = eval_acc(theta_t, Xte, Wt, b_base)
            a_r7 = eval_acc(theta_r7, Xte, Wt, b_base)
            a_pa = eval_acc(theta_pa, Xte, Wt, b_base)
            results[(name, n)] = (a_scratch, a_r7, a_pa, s_r7, s_sw)
            line += f"  {a_scratch:.2f}/{a_r7:.2f}/{a_pa:.2f}   "
        print(line)
        print(f"         s_R7={s_r7:.3f}, s_SW={s_sw:.3f}")
    return dict(auc_r7=auc_r7, auc_sw=auc_sw, results=results)


# ----------------------------------------------------------------------------
# 4. Pain P6: fixed soft-hard sigma mismatch
# ----------------------------------------------------------------------------
def sigma_benchmark(n_ep=2000):
    print("\n" + "=" * 78)
    print("[4] 痛点 P6：固定 σ 的软硬门控失配（安全约束随情境变化）")
    print("=" * 78)
    rng = np.random.default_rng(SEED + 8)
    c = rng.uniform(0.0, 1.0, n_ep)
    c_hat = np.clip(c + rng.normal(0, 0.08, n_ep), 0.0, 1.0)
    sigma_opt = 0.05 + 0.65 * c
    sigma_limit = 0.15 + 0.55 * c

    def evaluate(sigma, label):
        err = (sigma - sigma_opt) ** 2
        rmse = float(np.sqrt(np.mean(err)))
        viol = float(np.mean(sigma > sigma_limit))
        return label, rmse, viol

    rows = []
    for s_val in (0.0, 0.15, 0.30):
        rows.append(evaluate(np.full(n_ep, s_val), f"固定 σ={s_val:.2f}"))
    a, b = np.polyfit(c_hat, c, 1)
    sig_hat = np.clip(0.05 + 0.65 * (a * c_hat + b), 0.0, 0.95)
    rows.append(evaluate(sig_hat, "PANGEA 自适应 σ(c)"))
    print(f"{'控制器':<20} {'跟踪RMSE':>10} {'安全违约率':>12}")
    for label, rmse, viol in rows:
        print(f"{label:<20} {rmse:10.4f} {viol:12.4f}")
    return rows


# ----------------------------------------------------------------------------
# 5. Pain-point attribution + budget allocation
# ----------------------------------------------------------------------------
def pain_analysis(geom_rows, innov, transfer, sigma_rows):
    print("\n" + "=" * 78)
    print("[5] 痛点诊断器 PPD：风险归因与预算分配（成本单位=归一化工程/算力）")
    print("=" * 78)
    base_geom_fn = float(np.mean([r[3] for r in geom_rows]))
    pa_geom_fn = float(np.mean([r[6] for r in geom_rows]))
    base_transfer = float(np.mean([v[1] for k, v in transfer["results"].items()
                                   if k[0] == "异族"]))
    pa_transfer = float(np.mean([v[2] for k, v in transfer["results"].items()
                                 if k[0] == "异族"]))
    base_gate_rmse = sigma_rows[1][1]
    pa_gate_rmse = sigma_rows[-1][1]
    components = [
        ("P1 几何稀疏碰撞", base_geom_fn, pa_geom_fn, 0.20),
        ("P2 图规模 O(V^2)", 1.0 - 1.0 / max(np.mean([r[7] for r in geom_rows]), 1.0),
         pa_geom_fn, 0.10),
        ("P3 创新池精确率", 1.0 - innov["r7_prec"], 1.0 - innov["pa_prec"], 0.35),
        ("P4 相似度饱和", transfer["auc_r7"], transfer["auc_sw"], 0.15),
        ("P5 数据规模混合", 1.0 - base_transfer, 1.0 - pa_transfer, 0.15),
        ("P6 软硬门控失配", base_gate_rmse, pa_gate_rmse, 0.10),
    ]
    rows = []
    for name, r0, r1, cost in components:
        delta = max(0.0, r0 - r1)
        rows.append((name, r0, r1, delta, cost, delta / cost))
    rows_sorted = sorted(rows, key=lambda x: -x[5])
    print(f"{'痛点':<18} {'基线风险':>9} {'改进后':>8} {'Δ风险':>8} {'成本':>6} {'优先级Δ/成本':>14}")
    for name, r0, r1, delta, cost, prio in rows_sorted:
        print(f"{name:<18} {r0:9.3f} {r1:8.3f} {delta:8.3f} {cost:6.2f} {prio:14.3f}")
    budget = 1.0
    spent = 0.0
    uniform = [c for _, _, _, _, c, _ in rows_sorted]
    reduction_pain = 0.0
    reduction_uniform = 0.0
    chosen = []
    for name, r0, r1, delta, cost, prio in rows_sorted:
        if spent + cost <= budget:
            spent += cost
            reduction_pain += delta
            chosen.append(name)
    rem = budget
    for name, r0, r1, delta, cost, prio in rows_sorted:
        share = min(cost, rem)
        reduction_uniform += delta * (share / cost)
        rem -= share
        if rem <= 0:
            break
    total_base = sum(r[1] for r in rows)
    print(f"预算 B={budget:.2f}：PANGEA 贪心分配选中 {chosen}，浪费预算={budget-spent:.2f}")
    print(f"风险下降：痛点优先={reduction_pain:.3f} vs 均匀分配={reduction_uniform:.3f} "
          f"（总基线风险 {total_base:.3f}）")
    return rows_sorted


def main():
    print("=" * 78)
    print("PANGEA-GNN (Round 8): 痛点分析 × 数据规模")
    print("Pain-point-Aware Networked GEometry at Adaptive scale")
    print("=" * 78)
    geom = geometry_benchmark()
    innov = innovation_benchmark()
    trans = transfer_benchmark()
    sig = sigma_benchmark()
    pain_analysis(geom, innov, trans, sig)
    print("\n" + "=" * 78)
    print("Simulation Complete")
    print("=" * 78)


if __name__ == "__main__":
    main()
