#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""WLT-Overlay v1 — UniBot 第 3 轮（灵感词：轮足机器人 / 轨迹优化）机制自检

T 层 TOPP-Task ：几何路径约束下的时间最优轨迹参数化 vs 匀速基线
B 层 BudgetTraj ：180s 预算下按阶段风险/得分的最优速度分配（轨迹时间缩放 + 早得分）
W 层 WLSwitch  ：连续巡航档(W) / 离散接触档(L) 的迟滞模式调度 vs 单档/无迟滞/先知

纯机制级自检（解析模型 + 数值优化 + 蒙特卡洛），非真机结果。
参数为显式假设，须在单任务测试通道实测替换。
"""
from __future__ import annotations
import math
import numpy as np


# ================= T 层：TOPP 时间参数化 =================

def part_top() -> None:
    print("=" * 78)
    print("[T] 路径约束下的时间最优参数化（2D S 弯，离散弧长）")
    v_max, a_t_max, a_n_max = 1.0, 1.0, 1.0
    N = 600
    th = np.linspace(0.0, 2.0 * np.pi, 40001)
    x = 3.0 * th
    y = 2.0 * np.sin(4.0 * th)
    dx, dy = np.gradient(x, th), np.gradient(y, th)
    ddx, ddy = np.gradient(dx, th), np.gradient(dy, th)
    speed = np.hypot(dx, dy)
    ds_dense = speed * (th[1] - th[0])
    s_dense = np.concatenate([[0.0], np.cumsum(ds_dense[:-1])])
    L = s_dense[-1]
    kappa_dense = np.abs(dx * ddy - dy * ddx) / np.maximum(speed ** 3, 1e-12)
    s = np.linspace(0.0, L, N + 1)
    kappa = np.interp(s, s_dense, kappa_dense)
    ds = L / N

    # 节点速度平方上界：v_max 与曲率侧向约束 kappa*v^2 <= a_n_max
    cap = np.minimum(v_max ** 2, a_n_max / np.maximum(kappa, 1e-9))
    xv = cap.copy()
    v0 = 0.05
    xv[0], xv[-1] = v0 ** 2, v0 ** 2
    for i in range(N):                       # 前向（加速可达）
        xv[i + 1] = min(xv[i + 1], xv[i] + 2.0 * a_t_max * ds)
    for i in range(N - 1, -1, -1):           # 后向（减速可达）
        xv[i] = min(xv[i], xv[i + 1] + 2.0 * a_t_max * ds)
    xv = np.maximum(xv, 1e-8)
    vv = np.sqrt(xv)
    T_opt = float(np.sum(ds / np.maximum(vv, 1e-6)))

    # 匀速基线：全程取最坏曲率允许速度（不看加速度/曲率分布）
    v_uni = min(v_max, math.sqrt(a_n_max / kappa.max()))
    T_uni = L / v_uni

    a_n = kappa * xv
    a_t = 0.5 * np.diff(xv) / ds
    print(f"    路径长 L={L:.2f}m，最大曲率 κ_max={kappa.max():.2f} 1/m")
    print(f"    匀速基线（按最坏曲率）: v={v_uni:.3f}m/s, T={T_uni:.2f}s")
    print(f"    时间最优 TOPP        : T={T_opt:.2f}s，加速 {T_uni / T_opt:.2f}x")
    print(f"    约束校验: max κv²={a_n.max():.2f} (≤{a_n_max})，"
          f"max |a_t|={np.abs(a_t).max():.2f} (≤{a_t_max})，"
          f"v范围=[{vv.min():.2f},{vv.max():.2f}]")
    print("=" * 78)


# ================= B 层：180s 预算下的最优速度分配 =================

PHASES = [
    # name, d_nom(s), score, p_max, beta_fast(快于1), beta_slow(慢于1)
    ("approach",  55.0, 10, 0.99, 0.15, 0.20),
    ("grasp",     45.0, 30, 0.97, 1.80, 0.30),
    ("lift",      20.0, 15, 0.98, 0.40, 0.20),
    ("transport", 60.0, 20, 0.98, 0.15, 0.20),
    ("place",     60.0, 25, 0.97, 2.20, 0.30),
]


def phase_prob(pmax: float, bf: float, bs: float, v: float) -> float:
    d = v - 1.0
    pen = bf * d * d if d > 0 else bs * d * d
    return float(pmax * math.exp(-pen))


def part_budget() -> None:
    print("[B] 180s 预算 × 阶段风险的最优速度分配（早得分/风险敏感）")
    T_max = 180.0
    grid = np.arange(0.80, 1.81, 0.05)
    dt = 0.5
    n_t = int(T_max / dt) + 2

    def eval_plan(speeds):
        t, pref, exp_score, full_ok = 0.0, 1.0, 0.0, True
        for (name, d, w, pmax, bf, bs), v in zip(PHASES, speeds):
            dur = d / v
            t += dur
            if t > T_max + 1e-9:
                full_ok = False
                break
            pref *= phase_prob(pmax, bf, bs, v)
            exp_score += pref * w
        full_success = pref if full_ok else 0.0
        return t, full_success, exp_score

    # 逆向 DP：V_i[t] = 条件于已到达阶段 i、耗时 t 时的最大期望剩余得分
    V = np.zeros((len(PHASES) + 1, n_t))
    choice = np.zeros((len(PHASES), n_t), dtype=int)
    for i in range(len(PHASES) - 1, -1, -1):
        name, d, w, pmax, bf, bs = PHASES[i]
        for k in range(n_t):
            t = k * dt
            best, bi = -1.0, 0
            for j, v in enumerate(grid):
                dur = d / v
                nk = int(round((t + dur) / dt))
                if nk < n_t and t + dur <= T_max + 1e-9:
                    val = phase_prob(pmax, bf, bs, v) * (w + V[i + 1, nk])
                else:
                    val = 0.0
                if val > best:
                    best, bi = val, j
            V[i, k] = best
            choice[i, k] = bi

    def rollout_from_dp():
        speeds, k = [], 0
        for i in range(len(PHASES)):
            v = float(grid[choice[i, k]])
            speeds.append(v)
            name, d, *_ = PHASES[i]
            k = int(round((k * dt + d / v) / dt))
        return speeds

    v_opt = rollout_from_dp()
    t_opt, p_opt, s_opt = eval_plan(v_opt)
    plans = [
        ("名义 v=1.0（各阶段）", [1.0] * len(PHASES)),
        ("统一压缩 v=1.4（拟合180s）", [1.4] * len(PHASES)),
        ("统一压缩 v=1.5", [1.5] * len(PHASES)),
        ("DP 风险/得分最优", v_opt),
    ]
    for label, sp in plans:
        t, p, es = eval_plan(sp)
        print(f"    {label:<24s}: v=[{','.join(f'{q:.2f}' for q in sp)}]")
        print(f"      → 计划耗时 {t:6.1f}s，全任务成功概率 {p:5.1%}，期望步骤分 {es:5.1f}")
    print(f"    名义总耗时 {sum(d for _, d, *_ in PHASES):.0f}s > 180s → 名义方案在不减阶段时必超时")
    print(f"    DP 相对统一 v=1.4 的期望步骤分增益："
          f"{s_opt - eval_plan([1.4] * len(PHASES))[2]:+.1f} 分；"
          f"相对名义方案：{s_opt - eval_plan([1.0] * len(PHASES))[2]:+.1f} 分")
    print("=" * 78)


# ================= W 层：轮足双档模式调度 =================

def part_wheel_leg() -> None:
    print("[W] 轮足双档执行器（W=连续巡航 / L=离散接触）模式调度（HMM 隐地形）")
    rng = np.random.default_rng(17)
    n_seg = 20
    n_ep = 4000
    p_s2r, p_r2s = 0.10, 0.25
    p_rough_stationary = p_s2r / (p_s2r + p_r2s)

    # 每段成功概率与时耗：W 快、rough 下不可靠；L 慢、rough 下可靠
    succ = {
        ("W", 0): 0.990, ("W", 1): 0.600,
        ("L", 0): 0.960, ("L", 1): 0.970,
    }
    cost = {"W": 1.0, "L": 2.0}
    switch_cost = 0.35
    switch_fail = 0.005

    def run(policy):
        times, fails, switches = [], 0, []
        for _ in range(n_ep):
            hidden = 1 if rng.random() < p_rough_stationary else 0
            belief = p_rough_stationary
            mode = "W"
            dwell = 99
            t = 0.0
            nsw = 0
            ok = True
            for seg in range(n_seg):
                if seg > 0:
                    if hidden == 0 and rng.random() < p_s2r:
                        hidden = 1
                    elif hidden == 1 and rng.random() < p_r2s:
                        hidden = 0
                # 噪声观测：P(y=1|r=1)=0.8, P(y=1|r=0)=0.1
                y = 1 if rng.random() < (0.8 if hidden else 0.1) else 0
                # 贝叶斯更新（预测→观测）
                pred = belief * (1 - p_r2s) + (1 - belief) * p_s2r
                if y == 1:
                    belief = pred * 0.8 / (pred * 0.8 + (1 - pred) * 0.1)
                else:
                    belief = pred * 0.2 / (pred * 0.2 + (1 - pred) * 0.9)
                new_mode = policy(mode, belief, dwell, seg)
                if new_mode != mode:
                    t += switch_cost
                    nsw += 1
                    if rng.random() < switch_fail:
                        ok = False
                        break
                    mode, dwell = new_mode, 1
                else:
                    dwell += 1
                t += cost[mode]
                if rng.random() > succ[(mode, hidden)]:
                    ok = False
                    break
            times.append(t)
            switches.append(nsw)
            fails += (not ok)
        return (float(np.mean(times)), 1.0 - fails / n_ep,
                float(np.mean(switches)))

    def always(m):
        return lambda mode, b, d, s: m

    def myopic(mode, b, dwell, seg):
        return "L" if b > 0.50 else "W"

    def hysteresis(mode, b, dwell, seg):
        if mode == "W" and b > 0.50 and dwell >= 1:
            return "L"
        if mode == "L" and b < 0.35 and dwell >= 3:
            return "W"
        return mode

    # 先知：直接看 hidden（为了公平，重跑同一结构内部分支）
    def run_oracle():
        times, fails, switches = [], 0, []
        for _ in range(n_ep):
            hidden = 1 if rng.random() < p_rough_stationary else 0
            mode, t, nsw, ok = "W", 0.0, 0, True
            for seg in range(n_seg):
                if seg > 0:
                    if hidden == 0 and rng.random() < p_s2r:
                        hidden = 1
                    elif hidden == 1 and rng.random() < p_r2s:
                        hidden = 0
                new_mode = "L" if hidden == 1 else "W"
                if new_mode != mode:
                    t += switch_cost
                    nsw += 1
                    if rng.random() < switch_fail:
                        ok = False
                        break
                    mode = new_mode
                t += cost[mode]
                if rng.random() > succ[(mode, hidden)]:
                    ok = False
                    break
            times.append(t); switches.append(nsw); fails += (not ok)
        return (float(np.mean(times)), 1.0 - fails / n_ep,
                float(np.mean(switches)))

    rows = [
        ("恒 W（只巡航）", run(always("W"))),
        ("恒 L（只接触档）", run(always("L"))),
        ("无迟滞 myopic θ=0.5", run(myopic)),
        ("非对称迟滞 .50/.35(min dwell 3)", run(hysteresis)),
        ("先知 oracle", run_oracle()),
    ]
    for label, (t, sw, ns) in rows:
        print(f"    {label:<26s}: 平均耗时 {t:5.1f}，成功率 {sw:5.1%}，"
              f"平均切换 {ns:4.1f} 次")
    print(f"    隐状态稳态 rough 占比 {p_rough_stationary:.1%}；切换耗时 {switch_cost}s、"
          f"切换风险 {switch_fail:.1%}/次")
    print("=" * 78)


if __name__ == "__main__":
    part_top()
    part_budget()
    part_wheel_leg()
