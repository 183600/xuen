#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PLR-Overlay v1 — UniBot 第 3 轮（灵感词：放置 / 比赛策略）机制自检

P 层 PlaceLock ：末端放置段的释放门 + 放后稳定验证 + 失败重抓（参数化机理仿真）
G 层 RankSlot  ：
  G1 序贯配对检验 — 反复偷看 p<0.05 的假阳性膨胀 vs O'Brien-Fleming 边界
  G2 排名效用     — 同均值不同方差候选在"落后/领先"两种名次位置下的胜负概率反转

纯机制级自检（参数化蒙特卡洛），非真机结果。
"""
from __future__ import annotations
import numpy as np
from statistics import NormalDist


def _sigmoid(x):
    return 1.0 / (1.0 + np.exp(-x))


def _pre_ok(ex, ey, eth, h, v, tol):
    tol_xy, tol_th, tol_h, tol_v = tol
    return ((np.abs(ex) <= tol_xy) & (np.abs(ey) <= tol_xy)
            & (np.abs(eth) <= tol_th) & (h <= tol_h) & (v <= tol_v))


def _p_topple(ex, ey, eth, h, v):
    r = np.hypot(ex, ey)
    logit = -5.0 + 10.0 * np.abs(eth) + 50.0 * h + 20.0 * v + 1.5 * (r / 0.015)
    return np.clip(_sigmoid(logit), 0.0, 0.85)


def _placement_mc(n, seed, align_scale=1.0, bias_scale=1.0):
    rng = np.random.default_rng(seed)
    tol = (0.015, 0.10, 0.012, 0.05)     # xy(m), theta(rad), drop_h(m), v(m/s)
    # 基线策略直接释放时的残差（已经过训练，但无显式释放门/接触下降）
    s_align = align_scale
    ex0 = rng.normal(0, 0.012 * s_align, n)
    ey0 = rng.normal(0, 0.012 * s_align, n)
    eth0 = rng.normal(0, 0.08 * s_align, n)
    h0 = np.abs(rng.normal(0.006 * s_align, 0.006, n))
    v0 = np.abs(rng.normal(0, 0.012, n))

    ok_d = _pre_ok(ex0, ey0, eth0, h0, v0, tol)
    topple_d = rng.random(n) < _p_topple(ex0, ey0, eth0, h0, v0)
    succ_d = ok_d & ~topple_d
    t_d = 0.8

    # 目标位姿估计/标定偏差（门看不见，按 episode 共享）+ 观测噪声 + 纠正动作噪声
    sb = bias_scale
    bx = rng.normal(0, 0.007 * sb, n)
    by = rng.normal(0, 0.007 * sb, n)
    bth = rng.normal(0, 0.05 * sb, n)
    bh = np.abs(rng.normal(0, 0.005 * sb, n))
    sm_xy, sm_th, sm_h, sm_v = 0.004, 0.025, 0.002, 0.004
    sa_xy, sa_th, sa_h, sa_v = 0.005, 0.030, 0.0025, 0.005
    K = 3
    ex, ey, eth, h, v = ex0.copy(), ey0.copy(), eth0.copy(), h0.copy(), v0.copy()
    released = np.zeros(n, dtype=bool)
    rex, rey, reth, rh, rv = (np.zeros(n) for _ in range(5))
    corrections = np.zeros(n, dtype=int)
    for k in range(K + 1):
        ex_h = ex + rng.normal(0, sm_xy, n)
        ey_h = ey + rng.normal(0, sm_xy, n)
        eth_h = eth + rng.normal(0, sm_th, n)
        h_h = np.maximum(0.0, h + rng.normal(0, sm_h, n))
        v_h = np.abs(v + rng.normal(0, sm_v, n))
        gate = _pre_ok(ex_h, ey_h, eth_h, h_h, v_h, tol)
        newly = gate & ~released
        rex[newly], rey[newly], reth[newly], rh[newly], rv[newly] = (
            ex[newly], ey[newly], eth[newly], h[newly], v[newly])
        released |= newly
        if k == K:
            break
        todo = ~released
        corrections[todo] += 1
        m = int(todo.sum())
        ex[todo] = bx[todo] + rng.normal(0, sa_xy, m)
        ey[todo] = by[todo] + rng.normal(0, sa_xy, m)
        eth[todo] = bth[todo] + rng.normal(0, sa_th, m)
        h[todo] = bh[todo] + np.abs(rng.normal(0, sa_h, m))
        v[todo] = np.abs(rng.normal(0, sa_v, m))

    ok_g = released & _pre_ok(rex, rey, reth, rh, rv, tol)
    topple_g = rng.random(n) < _p_topple(rex, rey, reth, rh, rv)
    succ_gateonly = ok_g & ~topple_g
    t_gate = 0.8 + 0.5 * corrections + released * 0.3

    # 完整 PlaceLock：慢开夹爪 + 退手 + 稳定窗验证 + 检出失败时重抓一次
    detected = (~succ_gateonly) & (rng.random(n) < 0.90)
    recovered = detected & (rng.random(n) < 0.55)
    succ_full = succ_gateonly | recovered
    t_full = t_gate + 0.6 + 0.4 + detected * 5.0
    return {
        "direct_ok": ok_d.mean(), "direct": succ_d.mean(),
        "gate_release": released.mean(), "gate_only_ok": ok_g.mean(),
        "gate_only": succ_gateonly.mean(), "full": succ_full.mean(),
        "corr": corrections.mean(), "t_direct": t_d,
        "t_gate": t_gate.mean(), "t_full": t_full.mean(),
        "detected": detected.mean(),
    }


def part0() -> None:
    print("=" * 78)
    print("[P] PlaceLock 末端放置门控（参数化机理仿真，n=60000，非真机结果）")
    r = _placement_mc(60000, 20261230)
    print(f"    容差：xy≤15mm, |θ|≤0.10rad, 下落高度≤12mm, 释放速度≤0.05m/s")
    print(f"    直接释放(基线)   : 放置成功率 {r['direct']:.1%}"
          f"（几何通过 {r['direct_ok']:.1%}，倾倒/滑移再扣） 耗时 {r['t_direct']:.2f}s")
    print(f"    仅释放门         : 放置成功率 {r['gate_only']:.1%}"
          f"（门放行率 {r['gate_release']:.1%}，均值纠正 {r['corr']:.2f} 次） 耗时 {r['t_gate']:.2f}s")
    print(f"    完整 PlaceLock   : 放置成功率 {r['full']:.1%}"
          f"（失败检出率 {r['detected']:.1%}） 耗时 {r['t_full']:.2f}s")
    print("    敏感性（align_scale = 基线对齐误差倍数；bias_scale = 目标感知/标定偏差倍数）：")
    print(f"      {'align×':<8s}" + "".join(f"| bias={b:<5.1f} " for b in (0.5, 1.0, 2.0)))
    for a in (0.5, 1.0, 1.5):
        cells = []
        for b in (0.5, 1.0, 2.0):
            rr = _placement_mc(12000, 1000 + int(a * 10) + int(b * 10), a, b)
            cells.append(f"  {rr['full']:.0%}/{rr['direct']:.0%}  ")
        print(f"      {a:<8.1f}" + "".join(f"| {c}" for c in cells))
    print("      （每格 = 完整 PlaceLock 成功率 / 直接释放成功率；耗时增量约 2.8s = 180s 的 1.6%）")
    print("=" * 78)


def _paired_latent(rng, n_trials, p_a, p_b, rho, n_max):
    nd = NormalDist()
    t_a = nd.inv_cdf(1.0 - p_a)
    t_b = nd.inv_cdf(1.0 - p_b)
    out_a = np.empty((n_trials, n_max), dtype=np.int8)
    out_b = np.empty((n_trials, n_max), dtype=np.int8)
    sr, si = np.sqrt(rho), np.sqrt(1.0 - rho)
    for i in range(n_trials):
        z0 = rng.standard_normal(n_max)
        za = sr * z0 + si * rng.standard_normal(n_max)
        zb = sr * z0 + si * rng.standard_normal(n_max)
        out_a[i] = za > t_a
        out_b[i] = zb > t_b
    return out_a, out_b


def _zcurves(out_a, out_b, looks):
    z = np.zeros((out_a.shape[0], len(looks)))
    for j, n in enumerate(looks):
        sa = out_a[:, :n].sum(1)
        sb = out_b[:, :n].sum(1)
        disc = (out_a[:, :n] != out_b[:, :n]).sum(1)
        with np.errstate(divide="ignore", invalid="ignore"):
            z[:, j] = np.where(disc > 0, (sa - sb) / np.sqrt(disc), 0.0)
    return z


def part1() -> None:
    print("[G1] 序贯配对检验：反复偷看 vs O'Brien-Fleming 边界（配对单元 N_max=320，5 次look）")
    rng = np.random.default_rng(7)
    looks = (64, 128, 192, 256, 320)
    n_max = 320
    t = np.array(looks) / n_max
    # 零效应校准 OBF 常数：拒绝域 max_k Z_k > c/sqrt(t_k)，单侧 α=0.05
    oa, ob = _paired_latent(rng, 30000, 0.30, 0.30, 0.40, n_max)
    z_null = _zcurves(oa, ob, looks)
    naive_fpr = float((z_null.max(1) > 1.645).mean())
    lo, hi = 0.5, 5.0
    for _ in range(40):
        c = 0.5 * (lo + hi)
        if ((z_null - c / np.sqrt(t)) > 0).any(1).mean() > 0.05:
            lo = c
        else:
            hi = c
    c = hi
    obf_fpr = float(((z_null - c / np.sqrt(t)) > 0).any(1).mean())
    print(f"    零效应(pA=pB=0.30, ρ=0.4)：naive 五次偷看 FPR = {naive_fpr:.1%}；"
          f"OBF 校准 c={c:.3f}，FPR = {obf_fpr:.1%}")
    for diff in (0.05, 0.10):
        p_b = 0.30 - diff
        oa, ob = _paired_latent(rng, 10000, 0.30, p_b, 0.40, n_max)
        z = _zcurves(oa, ob, looks)
        p_naive = float((z.max(1) > 1.645).mean())
        crossed = (z - c / np.sqrt(t)) > 0
        p_obf = float(crossed.any(1).mean())
        first = np.where(crossed.any(1), crossed.argmax(1), len(looks) - 1)
        frac = float(np.array(looks)[first].mean() / n_max)
        print(f"    真效应 Δ={diff * 100:.0f}pp：naive 检出 {p_naive:.1%}（FPR 膨胀）；"
              f"OBF 检出 {p_obf:.1%}，平均用满 {frac:.0%} N_max")
    print("=" * 78)


def part2() -> None:
    print("[G2] 排名效用：同均值不同方差的候选，在落后/领先时的胜负概率反转")
    nd = NormalDist()
    mu = 0.30
    rival_best = (0.27, 0.29, 0.30, 0.31, 0.33)
    print("    条件于对手最高分 M，候选官方得分 S~N(μ=0.30, σ)：")
    print(f"      {'对手最高分 M':<12s}| σ=0.015(低方差) | σ=0.035(高方差) | 更优")
    for m_best in rival_best:
        p_lo = 1.0 - nd.cdf((m_best - mu) / 0.015)
        p_hi = 1.0 - nd.cdf((m_best - mu) / 0.035)
        better = "低方差" if p_lo > p_hi else ("高方差" if p_hi > p_lo else "相同")
        print(f"      {m_best:<12.2f}| {p_lo:14.3f}   | {p_hi:14.3f}   | {better}")
    # 99 个对手：每个对手得分 ~ N(0.30, 0.03)；比较不同自身均值的低/高方差候选
    x = np.linspace(0.05, 0.65, 30001)
    dx = x[1] - x[0]
    f_r = np.array([nd.cdf((xi - 0.30) / 0.03) for xi in x])
    print("    对 99 个对手（对手得分~N(0.30,0.03)）的 P(top1)：")
    print(f"      {'自身均值':<10s}| P(top1) σ=0.015 | P(top1) σ=0.035 | 更优")
    for mu_own in (0.34, 0.36, 0.38, 0.40):
        ps = []
        for sd in (0.015, 0.035):
            pdf = np.exp(-0.5 * ((x - mu_own) / sd) ** 2) / (sd * np.sqrt(2 * np.pi))
            ps.append(float(np.sum(pdf * (f_r ** 99)) * dx))
        better = "低方差" if ps[0] > ps[1] else "高方差"
        print(f"      {mu_own:<10.2f}| {ps[0]:16.3f}  | {ps[1]:16.3f}  | {better}")
    print("=" * 78)


if __name__ == "__main__":
    part0()
    part1()
    part2()
