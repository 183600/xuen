#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CLC-v1 — Competition-Conditioned Continual Learning self-check for UniBot-V1.

本轮灵感词：持续学习 / 机器人竞赛。
两个机制自检（均为合成环境，机制级而非真机结果）：
  [A] 32 任务顺序 continual learning：朴素顺序微调 vs 平衡回放 vs 回放+EWC 锚定
      —— 量化灾难性遗忘与稳定性-可塑性权衡。
  [B] 竞赛反馈预算分配：160 个 (任务×泛化类型) 单元、每次 10 run 的噪声观测、
      有限调试槽 —— 均匀 vs 随机 vs 贪心 vs Thompson 采样。
"""
from __future__ import annotations
import numpy as np

# =====================================================================
# shared bilinear model: logit_t(x) = a_t^T (W x) + b_t
#   W (D x D) shared across 32 tasks; a (D x T), b (T) task heads.
# =====================================================================
T, D = 32, 16
STEPS_PER_TASK = 140
BATCH = 64
LR = 0.4
WD = 1e-3
MEM_PER_TASK = 128
REPLAY_BATCH = 64
EWC_LAMBDA = 0.5


def make_tasks(seed: int = 11):
    rng = np.random.default_rng(seed)
    W_true = rng.normal(size=(T, D))
    W_true /= np.linalg.norm(W_true, axis=1, keepdims=True)
    X = [rng.normal(size=(600, D)) for _ in range(T)]
    Y = []
    for t in range(T):
        y = np.sign(X[t] @ W_true[t])
        y[rng.random(len(y)) < 0.05] *= -1.0
        Y.append(y)
    return X, Y


def grad_batch(W, a, b, xb, yb, tb):
    """Returns (gW, ga (D x T), gb (T,)) for a per-sample-task batch."""
    z = xb @ W.T                                  # (n,D)
    A = a[:, tb].T                                # (n,D)
    logit = np.sum(z * A, axis=1) + b[tb]         # (n,)
    m = yb * logit
    s = 1.0 / (1.0 + np.exp(np.clip(m, -40, 40)))
    dlogit = -yb * s / len(yb)                    # (n,)
    dz = dlogit[:, None] * A                      # (n,D)
    gW = dz.T @ xb                                # (D,D)
    ga_part = z * dlogit[:, None]                 # (n,D)
    ga = np.zeros_like(a)
    np.add.at(ga.T, tb, ga_part)                  # accumulate by task
    gb = np.zeros(T)
    np.add.at(gb, tb, dlogit)
    return gW, ga, gb


def accuracy(W, a, b, X, Y, t):
    logit = (X[t] @ W.T) @ a[:, t] + b[t]
    return float(np.mean(np.sign(logit) == Y[t]))


def train_task(W, a, b, t, X, Y, rng, replay, anchor, fisher):
    n = len(X[t])
    for _ in range(STEPS_PER_TASK):
        idx = rng.integers(0, n, size=BATCH)
        xb = X[t][idx] + rng.normal(0, 0.15, size=(BATCH, D))
        yb = Y[t][idx]
        tb = np.full(BATCH, t)
        if replay is not None and len(replay["x"]) > 0:
            r = min(REPLAY_BATCH, len(replay["x"]))
            ridx = rng.integers(0, len(replay["x"]), size=r)
            xb = np.vstack([xb, replay["x"][ridx]])
            yb = np.concatenate([yb, replay["y"][ridx]])
            tb = np.concatenate([tb, replay["t"][ridx]])
        gW, ga, gb = grad_batch(W, a, b, xb, yb, tb)
        W -= LR * (gW + WD * W)
        a -= LR * (ga + WD * a)
        b -= LR * (gb + WD * b)
        if anchor is not None:
            W -= LR * EWC_LAMBDA * fisher * (W - anchor)
        np.clip(W, -5, 5, out=W)
    return W, a, b


def estimate_fisher(W, a, b, replay, rng):
    if len(replay["x"]) == 0:
        return np.ones((D, D)) * 1e-4
    ridx = rng.integers(0, len(replay["x"]), size=min(256, len(replay["x"])))
    fishers = []
    for _ in range(8):
        j = rng.integers(0, len(ridx), size=32)
        ii = ridx[j]
        gW, _, _ = grad_batch(W, a, b, replay["x"][ii], replay["y"][ii],
                              replay["t"][ii])
        fishers.append(gW ** 2)
    return np.mean(fishers, axis=0) + 1e-4


def run_continual(mode: str, seed: int = 7):
    X, Y = make_tasks(seed=11)
    rng = np.random.default_rng(seed)
    W = np.eye(D) * 0.15 + rng.normal(0, 0.05, size=(D, D))
    a = rng.normal(0, 0.05, size=(D, T))
    b = np.zeros(T)
    memory = {"x": np.zeros((0, D)), "y": np.zeros(0), "t": np.zeros(0, dtype=int)}
    peak = np.zeros(T)
    for t in range(T):
        replay = None if mode == "naive" else memory
        anchor = None
        fisher = np.ones((D, D)) * 1e-4
        if mode == "replay_ewc":
            anchor = W.copy()
            fisher = estimate_fisher(W, a, b, memory, rng)
        W, a, b = train_task(W, a, b, t, X, Y, rng, replay, anchor, fisher)
        if mode != "naive":
            k = min(MEM_PER_TASK, len(X[t]))
            idx = rng.choice(len(X[t]), size=k, replace=False)
            memory["x"] = np.vstack([memory["x"], X[t][idx]])
            memory["y"] = np.concatenate([memory["y"], Y[t][idx]])
            memory["t"] = np.concatenate([memory["t"], np.full(k, t)])
        for s in range(t + 1):
            peak[s] = max(peak[s], accuracy(W, a, b, X, Y, s))
    final = np.array([accuracy(W, a, b, X, Y, s) for s in range(T)])
    forget = float(np.mean(peak - final))
    return {"avg": float(np.mean(final)),
            "worst": float(np.min(final)),
            "forget": forget}


# =====================================================================
# [B] Competition budget allocation over 160 (task x generalization) cells
# =====================================================================
N_CELLS = 160
N_RUNS = 10
BUDGET = 60
SEED = 2026


def allocation_experiment(mode: str, seed: int = SEED):
    rng = np.random.default_rng(seed)
    p = rng.beta(2.0, 2.0, size=N_CELLS)
    gain = (1.0 - p) * rng.uniform(0.05, 0.35, size=N_CELLS)
    gain = np.minimum(gain, 1.0 - p)
    mu0 = np.clip(p + rng.normal(0, 0.05, size=N_CELLS), 0.01, 0.99)
    n_obs = np.zeros(N_CELLS)
    s_obs = np.zeros(N_CELLS)
    for _ in range(BUDGET):
        if mode == "uniform":
            i = int(np.argmin(n_obs))
        elif mode == "random":
            i = int(rng.integers(0, N_CELLS))
        elif mode == "greedy":
            est = (s_obs + 5.0 * mu0) / (n_obs * N_RUNS + 5.0)
            i = int(np.argmin(est))
        elif mode == "thompson":
            est = (s_obs + 5.0 * mu0) / (n_obs * N_RUNS + 5.0)
            var = est * (1 - est) / (n_obs * N_RUNS + 10.0)
            i = int(np.argmin(est + rng.normal(0, 1, size=N_CELLS) * np.sqrt(var + 1e-6)))
        else:
            raise ValueError(mode)
        n_obs[i] += 1
        s_obs[i] += rng.binomial(N_RUNS, p[i])
        if mode in ("greedy", "thompson") and n_obs[i] == 1:
            p[i] = min(1.0, p[i] + gain[i])
    return float(np.mean(p)), int(np.sum(n_obs > 0))


def noise_floor():
    from math import ceil
    p0 = 0.5
    se10 = np.sqrt(p0 * (1 - p0) / 10)
    def n_needed(d):
        z_a, z_b = 1.96, 0.8416
        return ceil(2 * ((z_a + z_b) ** 2) * p0 * (1 - p0) / (d ** 2))
    return se10, n_needed(0.10), n_needed(0.05)


if __name__ == "__main__":
    print("=" * 78)
    print(f"[A] 32任务顺序持续学习（双线性共享编码器 W {D}x{D}，每任务 {STEPS_PER_TASK} 步）")
    print(f"    {'配置':<20s} | 最终平均成功率 | 最差任务 | 平均遗忘(peak-final)")
    for mode, name in [("naive", "C1 朴素顺序微调"),
                       ("replay", "C2 +平衡回放"),
                       ("replay_ewc", "C3 回放+EWC锚定")]:
        r = run_continual(mode, seed=7)
        print(f"    {name:<20s} | {r['avg']:11.1%}       | {r['worst']:6.1%}   | {r['forget']:8.1%}")
    print()
    print(f"[B] 竞赛预算分配（{N_CELLS} 单元 / {N_RUNS} runs/探针 / 预算 {BUDGET} 槽）")
    for mode, name in [("uniform", "均匀轮转"), ("random", "随机"),
                       ("greedy", "贪心(按估计成功率)"), ("thompson", "Thompson采样")]:
        avg_p, hit = allocation_experiment(mode)
        print(f"    {name:<18s} | 终局榜单均值 {avg_p:6.3f} | 覆盖单元 {hit:3d}/{N_CELLS}")
    print()
    se10, n10, n5 = noise_floor()
    print(f"[C] 官方反馈噪声（每任务 10 run，p=0.5）：SE={se10:.3f}；"
          f"检测 10pp 提升需 ~{n10} run/任务，检测 5pp 需 ~{n5} run/任务")
    print("=" * 78)
