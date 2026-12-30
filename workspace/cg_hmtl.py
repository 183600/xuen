#!/usr/bin/env python3
from __future__ import annotations
import math
import random
from dataclasses import dataclass
from typing import List, Tuple

D_IN = 6
D_HID = 3
D_OUT = 2
AUG = D_IN + 1
K = 3
TASK_NAMES = ("balance", "locomotion", "reach")
PRIORITY = (0, 1, 2)

B_MATS = [
    [[1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.20],
     [0.0, 1.0, 0.0, 0.0, 0.0, 0.0, -0.10]],
    [[0.80, 0.0, 0.60, 0.0, 0.0, 0.0, 0.40],
     [0.0, 0.80, 0.0, -0.60, 0.0, 0.0, 0.30]],
    [[-0.90, 0.0, 0.20, 0.0, 0.90, 0.0, 0.50],
     [0.0, -0.90, 0.0, 0.20, 0.0, 0.90, -0.40]],
]


def zeros(r: int, c: int) -> List[List[float]]:
    return [[0.0] * c for _ in range(r)]


def matmul(a: List[List[float]], b: List[List[float]]) -> List[List[float]]:
    r, k, c = len(a), len(a[0]), len(b[0])
    out = zeros(r, c)
    for i in range(r):
        ai = a[i]
        oi = out[i]
        for m in range(k):
            aim = ai[m]
            if aim == 0.0:
                continue
            bm = b[m]
            for j in range(c):
                oi[j] += aim * bm[j]
    return out


def transpose(a: List[List[float]]) -> List[List[float]]:
    return [[a[i][j] for i in range(len(a))] for j in range(len(a[0]))]


def add(a: List[List[float]], b: List[List[float]], scale: float = 1.0) -> List[List[float]]:
    return [[a[i][j] + scale * b[i][j] for j in range(len(a[0]))] for i in range(len(a))]


def scale_mat(a: List[List[float]], s: float) -> List[List[float]]:
    return [[x * s for x in row] for row in a]


def dot(a: List[List[float]], b: List[List[float]]) -> float:
    return sum(a[i][j] * b[i][j] for i in range(len(a)) for j in range(len(a[0])))


def norm(a: List[List[float]]) -> float:
    return math.sqrt(max(1e-18, dot(a, a)))


def frob_inner(a: List[List[float]], b: List[List[float]]) -> float:
    return dot(a, b)


def trace2(a: List[List[float]]) -> float:
    return a[0][0] + a[1][1]


def sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


@dataclass
class Stats:
    gxx: List[List[float]]
    gyx: List[List[List[float]]]
    gyy: List[List[List[float]]]
    n: int


def build_stats(features: List[List[float]], targets: List[List[List[float]]]) -> Stats:
    n = len(features)
    gxx = zeros(AUG, AUG)
    gyx = [zeros(D_OUT, AUG) for _ in range(K)]
    gyy = [zeros(D_OUT, D_OUT) for _ in range(K)]
    for i in range(n):
        x = features[i]
        for a in range(AUG):
            xa = x[a]
            for b in range(AUG):
                gxx[a][b] += xa * x[b]
        for k in range(K):
            y = targets[k][i]
            for a in range(D_OUT):
                ya = y[a]
                for b in range(AUG):
                    gyx[k][a][b] += ya * x[b]
                for b in range(D_OUT):
                    gyy[k][a][b] += ya * y[b]
    inv = 1.0 / n
    gxx = scale_mat(gxx, inv)
    gyx = [scale_mat(g, inv) for g in gyx]
    gyy = [scale_mat(g, inv) for g in gyy]
    return Stats(gxx, gyx, gyy, n)


def gen_dataset(rng: random.Random, n: int, morph_mode: str) -> Tuple[List[List[float]], List[List[float]], List[List[List[float]]], List[List[float]], List[List[float]], List[List[List[float]]]]:
    def make(cnt: int):
        raw_feats = []
        norm_feats = []
        targets = [[] for _ in range(K)]
        for _ in range(cnt):
            x = [rng.gauss(0.0, 1.0) for _ in range(D_IN)]
            if morph_mode == "mixed":
                mu0 = rng.uniform(0.85, 1.15)
                mu1 = rng.uniform(0.85, 1.15)
            elif morph_mode == "train_nominal":
                mu0 = mu1 = 1.0
            elif morph_mode == "test_longleg":
                mu0, mu1 = 0.75, 1.30
            else:
                mu0 = mu1 = 1.0
            r = []
            nf = []
            for j in range(D_IN):
                s = mu0 if j % 2 == 0 else mu1
                r.append(s * x[j])
                nf.append(r[j] / s)
            xa = x + [1.0]
            raw_feats.append(r + [1.0])
            norm_feats.append(nf + [1.0])
            for k in range(K):
                y = []
                for row in range(D_OUT):
                    val = sum(B_MATS[k][row][j] * xa[j] for j in range(AUG))
                    val += rng.gauss(0.0, 0.05)
                    y.append(val)
                targets[k].append(y)
        return raw_feats, norm_feats, targets
    tr_raw, tr_norm, tr_y = make(n)
    te_raw, te_norm, te_y = make(n // 2)
    return tr_raw, tr_norm, tr_y, te_raw, te_norm, te_y


class Model:
    def __init__(self, rng: random.Random, shared: bool = True, adapters: bool = False):
        self.shared = shared
        self.adapters = adapters
        self.W = [[rng.gauss(0.0, 0.25) for _ in range(AUG)] for _ in range(D_HID)]
        self.V = [[[rng.gauss(0.0, 0.25) for _ in range(D_HID)] for _ in range(D_OUT)] for _ in range(K)]
        self.Delta = [[[0.0] * AUG for _ in range(D_HID)] for _ in range(K)]
        if not shared:
            self.Ws = [[[rng.gauss(0.0, 0.25) for _ in range(AUG)] for _ in range(D_HID)] for _ in range(K)]
        else:
            self.Ws = None

    def effective_w(self, k: int, alpha: float) -> List[List[float]]:
        if not self.shared:
            return self.Ws[k]
        if self.adapters and alpha > 0.0:
            return add(self.W, self.Delta[k], alpha)
        return self.W


def task_grad(model: Model, k: int, stats: Stats, alpha: float = 0.0):
    M = model.effective_w(k, alpha)
    V = model.V[k]
    P = matmul(V, M)
    PG = matmul(P, stats.gxx)
    D = add(PG, stats.gyx[k], -1.0)
    gW = matmul(transpose(V), D)
    gV = matmul(D, transpose(M))
    tr_term = trace2(matmul(PG, transpose(P)))
    cross = frob_inner(P, stats.gyx[k])
    loss = 0.5 * (tr_term - 2.0 * cross + trace2(stats.gyy[k]))
    return loss, gW, gV


def project_out(g: List[List[float]], basis_vecs: List[List[float]]) -> List[List[float]]:
    out = [row[:] for row in g]
    ortho: List[List[float]] = []
    for v in basis_vecs:
        u = [row[:] for row in v]
        for q in ortho:
            coef = dot(u, q)
            u = add(u, q, -coef)
        n = norm(u)
        if n > 1e-9:
            ortho.append(scale_mat(u, 1.0 / n))
    for q in ortho:
        coef = dot(out, q)
        out = add(out, q, -coef)
    return out


def conflict_score(gi: List[List[float]], gj: List[List[float]]) -> float:
    denom = norm(gi) * norm(gj)
    if denom <= 1e-12:
        return 0.0
    cos = dot(gi, gj) / denom
    return max(0.0, -cos)


def eval_model(model: Model, stats: Stats, alphas: List[float] | None = None) -> List[float]:
    losses = []
    for k in range(K):
        a = 0.0 if alphas is None else alphas[k]
        loss, _, _ = task_grad(model, k, stats, a)
        losses.append(loss)
    return losses


def train_method(method: str, seed: int, steps: int = 500, lr: float = 0.06,
                 train_n: int = 300, morph_mode: str = "mixed",
                 gate_tau: float = 0.25, gate_temp: float = 0.12):
    rng = random.Random(seed)
    tr_raw, tr_norm, tr_y, te_raw, te_norm, te_y = gen_dataset(rng, train_n, morph_mode)
    use_norm = method != "A3_no_morph"
    tr_feat = tr_norm if use_norm else tr_raw
    tr_stats = build_stats(tr_feat, tr_y)
    te_stats = build_stats(te_norm if use_norm else te_raw, te_y)

    shared = method != "B0_single"
    adapters = method in ("B4_CG_HMTL", "A1_no_priority", "A2_no_gate", "A3_no_morph")
    model = Model(rng, shared=shared, adapters=adapters)
    last_alphas = [0.0] * K
    if method == "B0_single":
        for _ in range(steps):
            for k in range(K):
                loss, gW, gV = task_grad(model, k, tr_stats, 0.0)
                model.Ws[k] = add(model.Ws[k], gW, -lr)
                model.V[k] = add(model.V[k], gV, -lr)
    else:
        logvar = [0.0] * K
        rng_proj = random.Random(seed + 999)
        alphas = [0.0] * K
        for step in range(steps):
            if method in ("B4_CG_HMTL", "A1_no_priority", "A3_no_morph"):
                prov_gW = []
                for k in range(K):
                    _, gw, _ = task_grad(model, k, tr_stats, alphas[k])
                    prov_gW.append(gw)
                new_alphas = [0.0] * K
                for k in range(1, K):
                    c = max(conflict_score(prov_gW[k], prov_gW[j]) for j in range(k))
                    new_alphas[k] = sigmoid((c - gate_tau) / gate_temp) if c > 0.0 else 0.0
                alphas = new_alphas
            elif method == "A2_no_gate":
                alphas = [0.0] + [1.0] * (K - 1)
            else:
                alphas = [0.0] * K
            last_alphas = alphas[:]

            raw_gW = []
            raw_gV = []
            losses = []
            for k in range(K):
                loss, gW, gV = task_grad(model, k, tr_stats, alphas[k])
                raw_gW.append(gW)
                raw_gV.append(gV)
                losses.append(loss)
            W_update = zeros(D_HID, AUG)
            if method == "B1_naive":
                for k in range(K):
                    W_update = add(W_update, raw_gW[k], 1.0 / K)
            elif method == "B2_pcgrad":
                order = list(range(K))
                rng_proj.shuffle(order)
                for idx in order:
                    g = [row[:] for row in raw_gW[idx]]
                    for jdx in order:
                        if jdx == idx:
                            continue
                        denom = dot(raw_gW[jdx], raw_gW[jdx])
                        if denom > 1e-12 and dot(g, raw_gW[jdx]) < 0.0:
                            c = dot(g, raw_gW[jdx]) / denom
                            g = add(g, raw_gW[jdx], -c)
                    W_update = add(W_update, g, 1.0 / K)
            elif method == "B3_uncertainty":
                weights = [0.5 * math.exp(-s) for s in logvar]
                total_w = sum(weights)
                for k in range(K):
                    W_update = add(W_update, raw_gW[k], weights[k] / max(1e-9, total_w))
                for k in range(K):
                    grad_s = 0.5 * (1.0 - math.exp(-logvar[k]) * losses[k])
                    logvar[k] -= 0.03 * grad_s
                    logvar[k] = max(-4.0, min(4.0, logvar[k]))
            elif method in ("B4_CG_HMTL", "A1_no_priority", "A2_no_gate", "A3_no_morph"):
                projected = []
                for k in range(K):
                    if method == "A1_no_priority":
                        projected.append(raw_gW[k])
                    else:
                        higher = [raw_gW[j] for j in range(k) if dot(raw_gW[k], raw_gW[j]) < 0.0]
                        projected.append(project_out(raw_gW[k], higher))
                for k in range(K):
                    w_eff = 1.0 - alphas[k]
                    W_update = add(W_update, projected[k], w_eff / K)
                for k in range(1, K):
                    if model.adapters and alphas[k] > 0.0:
                        grad_delta = scale_mat(raw_gW[k], alphas[k])
                        model.Delta[k] = add(model.Delta[k], grad_delta, -lr)
            else:
                raise ValueError(method)

            for k in range(K):
                model.V[k] = add(model.V[k], raw_gV[k], -lr)
            model.W = add(model.W, W_update, -lr)

    test_losses = []
    for k in range(K):
        a = last_alphas[k] if model.adapters else 0.0
        loss, _, _ = task_grad(model, k, te_stats, a)
        test_losses.append(loss)
    return test_losses

def run_benchmark(seeds: int = 10):
    methods = ["B0_single", "B1_naive", "B2_pcgrad", "B3_uncertainty", "B4_CG_HMTL"]
    results = {m: [[] for _ in range(K)] for m in methods}
    for m in methods:
        for s in range(seeds):
            losses = train_method(m, s)
            for k in range(K):
                results[m][k].append(losses[k])
    print("main mixed-morphology benchmark, mean_total_loss (seeds=%d)" % seeds)
    header = "method".ljust(18) + "".join(t.rjust(14) for t in TASK_NAMES) + "total".rjust(14)
    print(header)
    for m in methods:
        means = [sum(results[m][k]) / seeds for k in range(K)]
        print(m.ljust(18) + "".join(f"{v:14.5f}" for v in means) + f"{sum(means):14.5f}")

    print("\nablations vs B4 on mixed morphology")
    abl = ["B4_CG_HMTL", "A1_no_priority", "A2_no_gate"]
    res2 = {m: [[] for _ in range(K)] for m in abl}
    for m in abl:
        for s in range(seeds):
            losses = train_method(m, s)
            for k in range(K):
                res2[m][k].append(losses[k])
    for m in abl:
        means = [sum(res2[m][k]) / seeds for k in range(K)]
        print(m.ljust(18) + "".join(f"{v:14.5f}" for v in means) + f"{sum(means):14.5f}")

    print("\ncross-morphology transfer (train nominal, test long-leg), total loss")
    for m in ("B1_naive", "B4_CG_HMTL", "A3_no_morph"):
        vals = []
        for s in range(seeds):
            tr_raw, tr_norm, tr_y, te_raw, te_norm, te_y = gen_dataset(random.Random(s), 300, "train_nominal")
            tr_raw2, tr_norm2, tr_y2, te_raw2, te_norm2, te_y2 = gen_dataset(random.Random(s + 10000), 150, "test_longleg")
            use_norm = m != "A3_no_morph"
            tr_stats = build_stats(tr_norm if use_norm else tr_raw, tr_y)
            te_stats = build_stats(te_norm2 if use_norm else te_raw2, te_y2)
            rng = random.Random(s)
            model = Model(rng, shared=True, adapters=(m == "B4_CG_HMTL"))
            for step in range(500):
                raw_gW = []
                raw_gV = []
                for k in range(K):
                    loss, gW, gV = task_grad(model, k, tr_stats, 0.0)
                    raw_gW.append(gW)
                    raw_gV.append(gV)
                W_update = zeros(D_HID, AUG)
                if m == "B4_CG_HMTL":
                    alphas = [0.0] * K
                    for k in range(K):
                        if k > 0:
                            c = max(conflict_score(raw_gW[k], raw_gW[j]) for j in range(k))
                            alphas[k] = sigmoid((c - 0.25) / 0.12) if c > 0 else 0.0
                    for k in range(K):
                        higher = [raw_gW[j] for j in range(k) if dot(raw_gW[k], raw_gW[j]) < 0.0]
                        proj = project_out(raw_gW[k], higher)
                        W_update = add(W_update, proj, (1.0 - alphas[k]) / K)
                        if k > 0 and alphas[k] > 0:
                            model.Delta[k] = add(model.Delta[k], scale_mat(raw_gW[k], alphas[k]), -0.06)
                else:
                    for k in range(K):
                        W_update = add(W_update, raw_gW[k], 1.0 / K)
                for k in range(K):
                    model.V[k] = add(model.V[k], raw_gV[k], -0.06)
                model.W = add(model.W, W_update, -0.06)
            tot = 0.0
            for k in range(K):
                l0 = task_grad(model, k, te_stats, 0.0)[0]
                l1 = task_grad(model, k, te_stats, 1.0)[0] if model.adapters and k > 0 else l0
                tot += min(l0, l1)
            vals.append(tot)
        print(m.ljust(18) + f"{sum(vals)/len(vals):14.5f}")


if __name__ == "__main__":
    run_benchmark(10)
