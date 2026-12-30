#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""APAM-Overlay v1 — UniBot 第 2 轮（灵感词：动作空间 / 痛点分析）机制自检

P 层 PainLedger ：痛点账本（损失上界 x 修复概率 / 成本）、不确定性下的排序稳定性、
                 与 A.13 MDE 门槛联动的槽位分配。
G 层 ActionGauge：动作规范坐标——SO(3) 旋转时序集成 vs 朴素 RPY、约束可行域投影
                 （任务子空间优先 / pivot 吸收修正）、T_a 时间坐标表。

纯机制级自检（参数化假设 + 蒙特卡洛），非真机结果。
"""
from __future__ import annotations
import numpy as np

# ================= P 层：痛点账本 =================
# loss_pp = 该痛点在全部 run 上的成功率损失期望上界（= 频率 x 严重度，pp）；
# fix_prob = 专项机制把它基本消除的概率；effort = 槽位/人周。
PAINS = [
    # key, label,                     loss_pp, fix_prob, effort, owner
    ("P1", "接触/夹持失手",            18.0, 0.55, 2.0, "A.5+A.15"),
    ("P2", "不可恢复扰动",              15.0, 0.50, 2.5, "A.2+A.14"),
    ("P3", "平衡/跌倒(pivot 未用)",      9.0, 0.45, 2.5, "A.3+A.15"),
    ("P4", "相位/监督错配",             10.0, 0.65, 2.0, "A.1"),
    ("P5", "接地/语言混淆",              8.0, 0.40, 2.5, "A.7"),
    ("P6", "超时/服务停顿",              6.0, 0.90, 1.5, "A.6+A.15"),
    ("P7", "动作空间缺陷(rpy/越限/chunk)", 4.0, 0.80, 1.0, "A.15"),
    ("P8", "标定/初始态错配",            2.0, 0.70, 0.5, "A.1+A.15"),
]
KEYS = [p[0] for p in PAINS]
LABELS = [p[1] for p in PAINS]
LOSS = np.array([p[2] for p in PAINS])
FIX = np.array([p[3] for p in PAINS])
EFF = np.array([p[4] for p in PAINS])
EV = LOSS * FIX
PPI = EV / EFF
MDE_UNPAIRED, MDE_P04, MDE_P07 = 10.1, 7.9, 5.6


def part_p() -> None:
    print("=" * 78)
    print("[P] PainLedger：痛点账本、排序稳定性与 MDE 槽位门（假设 72pp 失败 = <30% 胜率）")
    print(f"    总失败上界 {LOSS.sum():.0f}pp（成功率工作假设 {100 - LOSS.sum():.0f}%）；"
          f"总可回收 EV = {EV.sum():.1f}pp；effort 合计 {EFF.sum():.1f} 槽位周")
    print(f"    {'键':<3s} {'痛点':<24s} {'loss':>5s} {'fix':>4s} {'EV':>5s} "
          f"{'eff':>4s} {'PPI':>5s} {'Top3%':>5s} {'MDE 档':<12s} {'承接':<10s}")
    rng = np.random.default_rng(17)
    n_mc = 20000
    shares = LOSS / LOSS.sum()
    # 份额不确定：以期望为中心 Dirichlet(45*share)；fix 不确定：Beta 浓度 30
    loss_mc = rng.dirichlet(shares * 45.0, size=n_mc) * LOSS.sum()
    conc = 30.0
    fix_mc = rng.beta(FIX * conc, (1 - FIX) * conc, size=(n_mc, len(PAINS)))
    ppi_mc = loss_mc * fix_mc / EFF[None, :]
    top3 = np.argsort(-ppi_mc, axis=1)[:, :3]
    p_top3 = np.array([(top3 == i).any(axis=1).mean() for i in range(len(PAINS))])
    q05, q50, q95 = np.percentile(ppi_mc, [5, 50, 95], axis=0)
    for i in np.argsort(-PPI):
        ev = EV[i]
        if ev >= MDE_UNPAIRED:
            gate = "非配对可辨"
        elif ev >= MDE_P04:
            gate = "配对ρ=.4"
        elif ev >= MDE_P07:
            gate = "配对ρ=.7"
        else:
            gate = "仅回放/过程"
        print(f"    {KEYS[i]:<3s} {LABELS[i]:<24s} {LOSS[i]:5.1f} {FIX[i]:4.2f} "
              f"{ev:5.1f} {EFF[i]:4.1f} {PPI[i]:5.2f} {p_top3[i]:5.0%} "
              f"{gate:<12s} {PAINS[i][5]:<10s}"
              f"   [PPI 5–95%: {q05[i]:.1f}–{q95[i]:.1f}]")

    # 固定预算 6 槽位周的分配对比（线性饱和 gain_i = EV_i * min(1, x_i/eff_i)）
    budget = 6.0

    def alloc(order: np.ndarray) -> tuple[float, np.ndarray]:
        rem, x = budget, np.zeros(len(PAINS))
        for i in order:
            if rem <= 0:
                break
            take = min(rem, EFF[i])
            x[i] = take
            rem -= take
        return float((EV * np.minimum(1.0, x / EFF)).sum()), x

    gain_ppi, x_ppi = alloc(np.argsort(-PPI))
    gain_loss, _ = alloc(np.argsort(-EV))
    x_eq = np.full(len(PAINS), budget / len(PAINS))
    gain_eq = float((EV * np.minimum(1.0, x_eq / EFF)).sum())
    print(f"    —— 预算 {budget:.0f} 槽位周的分配（线性饱和假设）——")
    print(f"    按 PPI 贪心（最优分数背包）：回收 {gain_ppi:5.1f}pp "
          f"（占全部 EV {gain_ppi / EV.sum():.0%}），分配 = " +
          ", ".join(f"{KEYS[i]}:{x_ppi[i]:.1f}" for i in range(len(PAINS)) if x_ppi[i] > 0))
    print(f"    按损失绝对大小贪心        ：回收 {gain_loss:5.1f}pp "
          f"（占 {gain_loss / EV.sum():.0%}）")
    print(f"    平均分配（每项 {budget / len(PAINS):.2f} 周）      ：回收 {gain_eq:5.1f}pp "
          f"（占 {gain_eq / EV.sum():.0%}）")
    print("    注：loss/fix/effort 均为**先验假设**（据 found34 审计与上轮事实），"
          "须用单任务 flight log 重估。")
    print("=" * 78)


# ================= G 层：动作规范坐标（旋转 + 约束投影 + 时间坐标） =================
def rpy_to_R_batch(r, p, y):
    cr, sr = np.cos(r), np.sin(r)
    cp, sp = np.cos(p), np.sin(p)
    cy, sy = np.cos(y), np.sin(y)
    R = np.empty(r.shape + (3, 3))
    R[..., 0, 0] = cy * cp
    R[..., 0, 1] = cy * sp * sr - sy * cr
    R[..., 0, 2] = cy * sp * cr + sy * sr
    R[..., 1, 0] = sy * cp
    R[..., 1, 1] = sy * sp * sr + cy * cr
    R[..., 1, 2] = sy * sp * cr - cy * sr
    R[..., 2, 0] = -sp
    R[..., 2, 1] = cp * sr
    R[..., 2, 2] = cp * cr
    return R


def geo_deg(Ra, Rb) -> np.ndarray:
    Rrel = np.einsum("nji,njk->nik", Ra, Rb)
    tr = np.trace(Rrel, axis1=1, axis2=2)
    return np.degrees(np.arccos(np.clip((tr - 1.0) / 2.0, -1.0, 1.0)))


def part_g1() -> None:
    print("[G1] 旋转动作表示：朴素 RPY 算术时序集成 vs SO(3) chordal 集成")
    rng = np.random.default_rng(5)
    n, k, sig = 8000, 8, 0.35
    true_yaw = rng.uniform(-np.pi, np.pi, n)
    true_roll = rng.normal(0.0, 0.05, n)
    true_pitch = rng.normal(0.0, 0.05, n)
    pred_yaw = true_yaw[:, None] + rng.normal(0.0, sig, (n, k))
    pred_roll = true_roll[:, None] + rng.normal(0.0, 0.3 * sig, (n, k))
    pred_pitch = true_pitch[:, None] + rng.normal(0.0, 0.3 * sig, (n, k))

    # 朴素：先把 RPY 各自 wrap 到 [-pi, pi)，再做算术平均
    yaw_w = (pred_yaw + np.pi) % (2 * np.pi) - np.pi
    R_naive = rpy_to_R_batch(pred_roll.mean(axis=1), pred_pitch.mean(axis=1),
                             yaw_w.mean(axis=1))
    # 规范：每帧转 SO(3)，矩阵均值后 SVD 投影回 SO(3)（等价于 6D/四元数连续表示）
    Rs = rpy_to_R_batch(pred_roll, pred_pitch, pred_yaw)
    M = Rs.mean(axis=1)
    U, _, Vt = np.linalg.svd(M)
    d = np.linalg.det(U @ Vt)
    U[:, :, -1] *= d[:, None]
    R_chord = U @ Vt
    R_true = rpy_to_R_batch(true_roll, true_pitch, true_yaw)

    e_naive = geo_deg(R_naive, R_true)
    e_chord = geo_deg(R_chord, R_true)

    def stat(e):
        return (e.mean(), np.median(e), np.percentile(e, 95),
                (e > 30).mean(), (e > 90).mean())

    for name, e in (("朴素 RPY 平均", e_naive), ("SO(3) chordal", e_chord)):
        m, med, p95, f30, f90 = stat(e)
        print(f"    {name:<14s}: 平均 {m:6.2f}°  中位 {med:6.2f}°  p95 {p95:6.2f}°  "
              f">30° {f30:5.1%}  >90° {f90:5.1%}")
    print(f"    （真值 yaw~U(-π,π)，每帧噪声 σ={sig}rad，K={k} 帧时序集成；"
          "边界 ±π 处朴素平均会跨支切）")
    print("=" * 78)


def part_g2() -> None:
    print("[G2] 可行性投影：裸输出 vs 盒裁剪 vs 全可行域投影（欧氏/加权）")
    rng = np.random.default_rng(21)
    n = 20000
    sl, sr = slice(0, 7), slice(7, 14)
    lg, rg, pv = 14, 15, slice(16, 23)
    dim = 23

    q = np.empty((n, dim))
    q[:, sl] = rng.normal(0.0, 0.4, (n, 7))
    q[:, sr] = rng.normal(0.0, 0.4, (n, 7))
    q[:, lg] = rng.uniform(0.0, 1.0, n)
    q[:, rg] = rng.uniform(0.0, 1.0, n)
    q[:, pv] = rng.normal(0.0, 0.05, (n, 7))

    t = q.copy()
    t[:, sl] = q[:, sl] + rng.normal(0.0, 0.18, (n, 7))
    t[:, sr] = q[:, sr] + rng.normal(0.0, 0.18, (n, 7))
    t[:, lg] = q[:, lg] + rng.normal(0.0, 0.25, n)
    t[:, rg] = q[:, rg] + rng.normal(0.0, 0.25, n)
    t[:, pv] = q[:, pv] + rng.normal(0.0, 0.08, (n, 7))
    out = rng.random(n) < 0.12                      # OOD 重尾
    scale = np.where(out, 4.0, 1.0)
    t = q + (t - q) * scale[:, None]

    lo = np.empty_like(q)
    hi = np.empty_like(q)
    lo[:, sl] = np.maximum(-2.4, q[:, sl] - 0.55)
    hi[:, sl] = np.minimum(2.4, q[:, sl] + 0.55)
    lo[:, sr] = np.maximum(-2.4, q[:, sr] - 0.55)
    hi[:, sr] = np.minimum(2.4, q[:, sr] + 0.55)
    lo[:, lg] = np.maximum(0.0, q[:, lg] - 0.8)
    hi[:, lg] = np.minimum(1.0, q[:, lg] + 0.8)
    lo[:, rg] = np.maximum(0.0, q[:, rg] - 0.8)
    hi[:, rg] = np.minimum(1.0, q[:, rg] + 0.8)
    lo[:, pv] = np.maximum(-0.35, q[:, pv] - 0.15)
    hi[:, pv] = np.minimum(0.35, q[:, pv] + 0.15)

    # 简化平衡/CoM 代理：下身(pivot)为主 + 手臂伸展耦合项；|g·x| <= b
    g = np.zeros(dim)
    g[16:23] = np.array([1.0, -0.8, 0.6, -0.4, 0.5, 0.3, -0.2])
    g[[0, 1, 7, 8]] = np.array([0.25, -0.20, 0.20, -0.15])   # 手臂对重心代理的耦合
    g = g / np.linalg.norm(g)
    b = 0.16

    def proj_half(x, sign, winv):
        v = sign * (x @ g) - b
        bad = v > 0
        if not bad.any():
            return x
        denom = float((g * g * winv).sum())
        step = np.where(bad, v / denom, 0.0)
        y = x.copy()
        y -= step[:, None] * (sign * g)[None, :] * winv[None, :]
        return y

    def gauge(target, winv, iters=120):
        x = target.copy()
        p0 = np.zeros_like(x); p1 = np.zeros_like(x); p2 = np.zeros_like(x)
        for _ in range(iters):
            y = np.clip(x + p0, lo, hi); p0 = x + p0 - y; x = y
            y = proj_half(x + p1, +1.0, winv); p1 = x + p1 - y; x = y
            y = proj_half(x + p2, -1.0, winv); p2 = x + p2 - y; x = y
        return x

    bal_active = np.abs(t @ g) > b

    def report(name, x):
        box_v = np.maximum(np.maximum(lo - x, x - hi), 0.0)
        bal_v = np.maximum(np.abs(x @ g) - b, 0.0)
        any_v = (box_v.max(axis=1) > 1e-4) | (bal_v > 1e-4)
        task_err = np.sqrt(((x[:, :16] - t[:, :16]) ** 2).mean(axis=1))
        piv_err = np.sqrt(((x[:, pv] - t[:, pv]) ** 2).mean(axis=1))
        act = (np.abs(x - t).max(axis=1) > 1e-6).mean()
        print(f"    {name:<18s}: 违约束率 {any_v.mean():6.1%}  平衡违例均值 {bal_v.mean():.4f}  "
              f"投影激活 {act:5.1%} | 平衡受限样本任务RMSE {task_err[bal_active].mean():.3f} "
              f"pivot RMSE {piv_err[bal_active].mean():.3f} | 全样本任务RMSE {task_err.mean():.3f}")

    clip = np.clip(t, lo, hi)
    winv_e = np.ones(dim)
    winv_w = np.ones(dim); winv_w[pv] = 5.0           # pivot 权重 W=0.2，优先吸收修正
    print(f"    N={n}（12% 重尾 OOD）；约束=限位/速度盒 ∩ 平衡半空间 |g·x|≤{b}"
          f"（平衡受限样本 {bal_active.mean():.1%}）")
    report("裸输出", t)
    report("盒裁剪", clip)
    report("可行域投影(欧氏)", gauge(t, winv_e))
    report("可行域投影(加权)", gauge(t, winv_w))
    print("=" * 78)


def part_g3() -> None:
    print("[G3] T_a 时间坐标（假设 f_ctrl=10Hz；D=T_a/f 为每次 get_action 的推理预算，"
          "盲区上界=T_a/f）")
    f = 10.0
    print(f"    {'T_a':>4s} {'预算D(s)':>9s} {'盲区上界(s)':>11s} {'平均盲区(s)':>11s} "
          f"{'180s内调用数':>12s}")
    for ta in (1, 2, 4, 8, 16):
        print(f"    {ta:4d} {ta / f:9.2f} {ta / f:11.2f} {ta / (2 * f):11.2f} "
              f"{180 * f / ta:12.0f}")
    print("    （README 中 control_space 与 action_chunk_size 均为静态 metadata："
          "全局单一模式/单一 T_a）")
    print("=" * 78)


if __name__ == "__main__":
    part_p()
    part_g1()
    part_g2()
    part_g3()
