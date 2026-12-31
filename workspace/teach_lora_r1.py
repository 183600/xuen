#!/usr/bin/env python3
"""TeachLoRA: 示教驱动的低秩意图技能适配
第 1 轮灵感循环产物（灵感词：LoRA / 示教学习）

核心思想：
    冻结共享基座策略 W0（承接第 7 轮 Geo-Flex-GNN 的几何骨干），
    仅用演示数据为每个意图 k 学习一个低秩残差 ΔW_k = B_k A_k，
    在线时按 DIM-MW 意图信念 b(φ) 对残差做凸组合：
        W(b) = W0 + sum_k b_k * B_k A_k
    从而以极少的示教样本完成多意图适配，同时不遗忘基座能力。
"""

import math
import random
from typing import List, Tuple

SEED = 20261230


# ---------- 纯 Python 小型矩阵工具 ----------
def zeros(r: int, c: int) -> List[List[float]]:
    return [[0.0] * c for _ in range(r)]


def randn(r: int, c: int, scale: float = 1.0) -> List[List[float]]:
    return [[random.gauss(0.0, scale) for _ in range(c)] for _ in range(r)]


def matmul(A: List[List[float]], B: List[List[float]]) -> List[List[float]]:
    ra, ca, cb = len(A), len(A[0]), len(B[0])
    C = zeros(ra, cb)
    for i in range(ra):
        Ai = A[i]
        Ci = C[i]
        for k in range(ca):
            a = Ai[k]
            if a == 0.0:
                continue
            Bk = B[k]
            for j in range(cb):
                Ci[j] += a * Bk[j]
    return C


def transpose(A: List[List[float]]) -> List[List[float]]:
    return [list(row) for row in zip(*A)]


def add(A: List[List[float]], B: List[List[float]], alpha: float = 1.0) -> List[List[float]]:
    return [[A[i][j] + alpha * B[i][j] for j in range(len(A[0]))] for i in range(len(A))]


def norm_f(A: List[List[float]]) -> float:
    return math.sqrt(sum(v * v for row in A for v in row))


def mse(W: List[List[float]], X: List[List[float]], Y: List[List[float]]) -> float:
    P = matmul(W, X)
    n = len(X[0])
    return sum((P[i][j] - Y[i][j]) ** 2 for i in range(len(Y)) for j in range(n)) / (len(Y) * n)


def make_data(W: List[List[float]], X: List[List[float]], noise: float) -> List[List[float]]:
    Y = matmul(W, X)
    return [[v + random.gauss(0.0, noise) for v in row] for row in Y]


def sample_states(n: int, d: int) -> List[List[float]]:
    X = randn(d, n, 1.0)
    return X


# ---------- 基线：全参数残差微调 ----------
def fit_full(W0, X, Y, lam=1e-3, epochs=300, lr=0.02):
    m, d = len(W0), len(W0[0])
    dW = zeros(m, d)
    v = zeros(m, d)
    n = len(X[0])
    XT = transpose(X)
    for t in range(1, epochs + 1):
        W = add(W0, dW)
        P = matmul(W, X)
        R = [[P[i][j] - Y[i][j] for j in range(n)] for i in range(m)]
        G = matmul(R, XT)
        for i in range(m):
            for j in range(d):
                g = G[i][j] / n + lam * dW[i][j]
                v[i][j] = 0.9 * v[i][j] + 0.1 * g
                dW[i][j] -= lr * v[i][j]
    return add(W0, dW), dW


# ---------- TeachLoRA：低秩残差 ----------
def fit_lora(W0, X, Y, rank=2, lam=1e-3, epochs=300, lr=0.03):
    m, d = len(W0), len(W0[0])
    A = randn(rank, d, 0.1)
    B = randn(m, rank, 0.1)
    vA, vB = zeros(rank, d), zeros(m, rank)
    n = len(X[0])
    XT = transpose(X)
    for t in range(1, epochs + 1):
        dW = matmul(B, A)
        W = add(W0, dW)
        P = matmul(W, X)
        R = [[P[i][j] - Y[i][j] for j in range(n)] for i in range(m)]
        G = add(matmul(R, XT), dW, lam * n)    # n * dL/dW
        gB = matmul(G, transpose(A))
        gA = matmul(transpose(B), G)
        for i in range(m):
            for j in range(rank):
                g = gB[i][j] / n
                vB[i][j] = 0.9 * vB[i][j] + 0.1 * g
                B[i][j] -= lr * vB[i][j]
        for i in range(rank):
            for j in range(d):
                g = gA[i][j] / n
                vA[i][j] = 0.9 * vA[i][j] + 0.1 * g
                A[i][j] -= lr * vA[i][j]
    return add(W0, matmul(B, A)), matmul(B, A), (A, B)


def build_problem(d=16, m=6, K=4, r_true=2):
    W0 = randn(m, d, 0.25)
    As = [randn(r_true, d, 0.35) for _ in range(K)]
    Bs = [randn(m, r_true, 0.35) for _ in range(K)]
    Ws = [add(W0, matmul(Bs[k], As[k])) for k in range(K)]
    return W0, Ws, As, Bs


def main():
    random.seed(SEED)
    d, m, K, r_true = 16, 6, 4, 2
    W0, Ws, As, Bs = build_problem(d, m, K, r_true)

    X_test = sample_states(400, d)
    Y_test = [make_data(Ws[k], X_test, 0.0) for k in range(K)]

    print("=" * 66)
    print("TeachLoRA Simulation (Round 1 / LoRA + 示教学习)")
    print("=" * 66)
    print(f"维度: d={d}, m={m}, 意图数 K={K}, 真实技能残差秩 r*={r_true}")
    print(f"每个意图可训练参数量: full={m*d} / LoRA(r=2)={2*(m+d)}")

    # ---------- 实验 1: 低样本示教对比 ----------
    print("\n[实验 1] 低样本示教：Full Fine-tune vs TeachLoRA (r=2)")
    print(f"{'n_demo':>7} | {'Base MSE':>9} | {'Full MSE':>9} | {'LoRA MSE':>9} | {'Full 基座遗忘':>12} | {'LoRA 基座遗忘':>12}")
    lora_models = {}
    for n_demo in (8, 32, 128):
        err_base, err_full, err_lora = [], [], []
        forget_full, forget_lora = [], []
        Xb = sample_states(200, d)
        Yb = make_data(W0, Xb, 0.0)
        for k in range(K):
            Xk = sample_states(n_demo, d)
            Yk = make_data(Ws[k], Xk, 0.05)
            err_base.append(mse(W0, X_test, Y_test[k]))
            Wf, dWf = fit_full(W0, Xk, Yk, lam=2e-3, epochs=600, lr=0.02)
            Wl, dWl, params = fit_lora(W0, Xk, Yk, rank=2, lam=2e-3, epochs=600, lr=0.03)
            err_full.append(mse(Wf, X_test, Y_test[k]))
            err_lora.append(mse(Wl, X_test, Y_test[k]))
            forget_full.append(mse(Wf, Xb, Yb) - mse(W0, Xb, Yb))
            forget_lora.append(mse(Wl, Xb, Yb) - mse(W0, Xb, Yb))
            if n_demo == 32:
                lora_models[k] = Wl
        print(f"{n_demo:>7} | {sum(err_base)/K:>9.4f} | {sum(err_full)/K:>9.4f} | "
              f"{sum(err_lora)/K:>9.4f} | {sum(forget_full)/K:>12.4f} | {sum(forget_lora)/K:>12.4f}")

    # ---------- 实验 2: LoRA 秩消融 ----------
    print("\n[实验 2] 秩消融（n_demo=32，4 意图均值）")
    print(f"{'rank r':>6} | {'Test MSE':>9} | {'相对 r=1 降幅':>12}")
    n_demo = 32
    datas = []
    for k in range(K):
        Xk = sample_states(n_demo, d)
        Yk = make_data(Ws[k], Xk, 0.05)
        datas.append((Xk, Yk))
    rank_mse = {}
    for r in (1, 2, 4, 8):
        vals = []
        for k in range(K):
            Xk, Yk = datas[k]
            Wl, _, _ = fit_lora(W0, Xk, Yk, rank=r, lam=2e-3, epochs=600, lr=0.03)
            vals.append(mse(Wl, X_test, Y_test[k]))
        rank_mse[r] = sum(vals) / K
    base_r1 = rank_mse[1]
    for r in (1, 2, 4, 8):
        drop = (base_r1 - rank_mse[r]) / base_r1 * 100 if base_r1 > 0 else 0.0
        print(f"{r:>6} | {rank_mse[r]:>9.4f} | {drop:>11.2f}%")

    # ---------- 实验 3: 信念加权 LoRA 混合 ----------
    print("\n[实验 3] 信念路由：DeltaW(b)=sum_k b_k B_k A_k (真实意图 k*=0)")
    delta = {k: add(lora_models[k], W0, -1.0) for k in range(K)}
    beliefs = [0.70, 0.20, 0.07, 0.03]
    mixed = zeros(m, d)
    for k in range(K):
        for i in range(m):
            for j in range(d):
                mixed[i][j] += beliefs[k] * delta[k][i][j]
    W_mix = add(W0, mixed)
    W_true = lora_models[0]
    W_wrong = lora_models[1]
    print(f"  b = {beliefs}")
    print(f"  正确意图适配器 MSE      = {mse(W_true, X_test, Y_test[0]):.4f}")
    print(f"  信念混合适配器 MSE      = {mse(W_mix, X_test, Y_test[0]):.4f}")
    print(f"  错误意图(top-1)适配器 MSE= {mse(W_wrong, X_test, Y_test[0]):.4f}")
    dev = norm_f(add(mixed, delta[0], -1.0))
    bound = 2 * max(norm_f(add(delta[k], delta[0], -1.0)) for k in range(1, K)) * (1 - beliefs[0])
    print(f"  ||DeltaW(b)-DeltaW_0||_F = {dev:.4f}  <=  2(1-b_0)max_k||Delta_k-Delta_0|| = {bound:.4f}")
    print(f"  混合残差范数 ||DeltaW(b)||_F = {norm_f(mixed):.4f}")


if __name__ == "__main__":
    main()
