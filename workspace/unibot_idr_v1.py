#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IDR-Overlay v1 — UniBot 第 3 轮（灵感词：模仿学习 / 域随机化）机制自检

I 层 RAIL ：专家演示模仿的协变量偏移 vs 恢复感知的干预式模仿（DAgger/恢复片段）
D 层 MDR  ：域随机化宽度 w 与评测扰动宽度 sigma 的权衡（有限样本下的 DR tax）

纯机制级自检（参数化随机模型 + 玩具回归器），非真机结果，也不含真实策略权重。
"""
from __future__ import annotations
import numpy as np


# ================= I 层：模仿学习的协变量偏移与恢复数据（模仿学习） =================

def simulate_imitation(eps_h, rec, fail_off, p_pert,
                       n_ep=20000, H=5, max_steps=225, seed=1):
    """5 相位任务（对应 A.1/A.14 最小共享相位图：approach 等 5 个计分相位）。

    每步 = 一个动作块决策；最多 225 步（= 180s / 0.8s，对齐 V 层预算模型）。
    eps_h   : 健康流形上的单步动作失误→偏离流形概率
    rec     : 偏离流形后一步恢复并推进相位的概率
    fail_off: 偏离流形后一步不可恢复失败的概率
    p_pert  : 每个相位遭遇状态扰动的概率（对应泛化类型中的干扰）
    返回：成功率、成功平均步数、平均相位进度（步骤分代理）、超时率。
    """
    rng = np.random.default_rng(seed)
    succ = 0
    steps, prog = [], []
    timeout = 0
    for _ in range(n_ep):
        phase, off, t, best = 0, False, 0, 0
        pert = rng.random(H) < p_pert
        while t < max_steps and phase < H:
            t += 1
            if not off and pert[phase] and rng.random() < 0.7:
                off = True
                pert[phase] = False
                continue
            if not off:
                r = rng.random()
                if r < eps_h * 0.7:
                    off = True
                elif r < eps_h:
                    break
                else:
                    phase += 1
                    best = max(best, phase)
            else:
                r = rng.random()
                if r < rec:
                    off = False
                    phase += 1
                    best = max(best, phase)
                elif r < rec + fail_off:
                    break
        if phase == H:
            succ += 1
            steps.append(t)
        elif t >= max_steps:
            timeout += 1
        prog.append(best / H)
    return (succ / n_ep,
            float(np.mean(steps)) if steps else 0.0,
            float(np.mean(prog)),
            timeout / n_ep)


def part_imitation() -> None:
    print("=" * 78)
    print("[I] 模仿学习的协变量偏移与恢复数据（5 相位，最多 225 步 = 180s/0.8s）")
    methods = [
        ("BC(仅专家演示)",        0.03, 0.35, 0.30, 0.15),
        ("BC+过宽DR",            0.05, 0.35, 0.30, 0.04),
        ("BC+匹配DR",            0.03, 0.35, 0.30, 0.04),
        ("RAIL(恢复感知模仿)",    0.03, 0.85, 0.05, 0.15),
        ("RAIL+匹配DR(本方案)",   0.03, 0.85, 0.05, 0.04),
    ]
    print(f"    {'方法':<22s}{'成功率':>8s}{'成功步数':>10s}"
          f"{'相位进度':>10s}{'超时率':>9s}")
    for name, eh, rec, fo, pp in methods:
        s, st, pr, to = simulate_imitation(eh, rec, fo, pp)
        print(f"    {name:<22s}{s:>7.1%}{st:>10.2f}{pr:>10.3f}{to:>8.1%}")
    print("    参数假设：健康失误=3%（过宽DR容量稀释到5%）；偏离后恢复/失败："
          "BC 35%/30%，RAIL 85%/5%；")
    print("              每相位扰动率：无/弱DR 15%，匹配DR 4%。")
    print("=" * 78)


# ================= D 层：域随机化宽度 vs 评测扰动（域随机化） =================

def _fit_predict(x, y, xt, deg=6, lam=1e-3):
    """有限样本多项式岭回归：固定容量 + 固定样本数 N，用于显式暴露 DR tax。"""
    Phi = np.vander(x, deg + 1, increasing=True)
    A = Phi.T @ Phi + lam * np.eye(deg + 1)
    w = np.linalg.solve(A, Phi.T @ y)
    return np.vander(xt, deg + 1, increasing=True) @ w


def part_domain_randomization() -> None:
    print("[D] 域随机化宽度 w vs 评测扰动宽度 sigma（有限样本岭回归）")
    rng = np.random.default_rng(42)
    f = lambda x: np.sin(2 * np.pi * x) + 0.3 * np.sin(6 * np.pi * x)
    N, deg = 180, 6
    ws = (0.0, 0.10, 0.20, 0.35, 0.50, 0.80)
    print(f"    N={N} 个演示，6 次多项式岭回归，真实动作 f(x)=sin(2πx)+0.3sin(6πx)，"
          f"观测噪声 0.03；评测 = 65% 名义态 + 35% 偏移态")
    print("    （MSE；w=训练随机化外扩宽度，sigma=评测偏移宽度；150 次重复取均值）")
    header = f"    {'w':<6s}" + "".join(
        f"| σ={s:<4.2f} nom/shift      " for s in (0.00, 0.15, 0.35))
    print(header)
    for w in ws:
        cells = []
        for sigma in (0.00, 0.15, 0.35):
            nom_errs, ev_errs = [], []
            for _ in range(150):
                x = rng.uniform(-w, 1 + w, N)
                y = f(x) + rng.normal(0.0, 0.03, N)
                xn = rng.uniform(0, 1, 400)
                nom_errs.append(np.mean((_fit_predict(x, y, xn, deg) - f(xn)) ** 2))
                ns = int(0.35 * 400)
                xs = rng.uniform(-sigma, 1 + sigma, ns)
                xe = np.concatenate([rng.uniform(0, 1, 400 - ns), xs])
                ev_errs.append(np.mean((_fit_predict(x, y, xe, deg) - f(xe)) ** 2))
            cells.append(f"| {np.mean(nom_errs):.4f}/{np.mean(ev_errs):.4f}       ")
        print(f"    {w:<6.2f}" + "".join(cells))
    print("    读法：w 过窄 → 偏移态外推爆炸（σ=0.35 时 w=0 的 0.3533 vs w=0.35 的 0.0552）；")
    print("          w 过宽 → 样本密度稀释，名义与偏移误差同时变差（w=0.50 名义 0.0730 vs 0.0494）。")
    print("=" * 78)


if __name__ == "__main__":
    part_imitation()
    part_domain_randomization()
