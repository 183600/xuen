#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""VB-Align v1 — UniBot 第 3 轮（灵感词：价值对齐 / 移动底盘）机制自检

V 层 Value-Shield：把"不做什么"写成硬风险预算，在线校准阈值（ACI）在分布漂移下守住违规率；
B 层 Base-Governor：把手/身/底座当作同一支撑问题，pivot 反馈 + 伸臂限幅降低被推倒率；
F 层 Frame-Attribution：相对观测下"底盘动"与"物体动"不可辨识，量化锚点噪声对归因准确率的影响；
P 层 Probe：用小型安全激励辨识 lower_body/pivot 的雅可比与活跃维度。

纯机制级自检（解析模型 + 蒙特卡洛），非真机结果；所有参数为显式假设。
"""
from __future__ import annotations
import math
import numpy as np


# ================= V 层：价值对齐 = 硬风险预算 + 在线校准 =================
def part_v() -> None:
    print("=" * 78)
    print("[V] 价值对齐护盾：高分冒进动作 vs 安全动作（风险预算 eps=3%）")
    rng = np.random.default_rng(42)
    n_cal, n_test = 4000, 20000
    eps, sigma = 0.03, 0.04
    prog_safe, prog_risk = 0.70, 1.00

    def draw(n, p_scale=1.0, bias=0.0):
        p = np.clip(p_scale * rng.beta(1.5, 18.0, n), 0.0, 1.0)
        s = np.clip(p + bias + rng.normal(0.0, sigma, n), 0.0, 1.0)
        fatal = rng.random(n) < p
        return p, s, fatal

    # 1) 分裂式共形风险控制（CRC）标定阈值 tau：允许 s<=tau 才做冒进动作
    p_cal, s_cal, fatal_cal = draw(n_cal)
    order = np.argsort(s_cal)
    s_sorted = s_cal[order]
    cum_fatal = np.cumsum(fatal_cal[order])
    grid = np.linspace(0.0, 1.0, 1001)
    idx = np.searchsorted(s_sorted, grid, side="right") - 1
    viol_count = np.where(idx >= 0, cum_fatal[np.maximum(idx, 0)], 0)
    risk_hat = (viol_count + 1.0) / (n_cal + 1.0)          # CRC 上界形式
    feasible = risk_hat <= eps
    tau_crc = float(grid[feasible].max()) if feasible.any() else 0.0
    print(f"    标定：tau_CRC={tau_crc:.3f}（校准集风险上界<=eps），"
          f"冒进动作占比={np.mean(s_cal<=tau_crc):.3f}")

    def eval_fixed(p, s, fatal, tau):
        take = s <= tau
        viol = take & fatal
        prog = prog_safe + (prog_risk - prog_safe) * take.mean()
        return take.mean(), viol.mean(), prog

    # 2) 同分布测试
    p_i, s_i, f_i = draw(n_test)
    take_i, viol_i, prog_i = eval_fixed(p_i, s_i, f_i, tau_crc)
    # score-only baseline: 永远选冒进
    prog_only = prog_risk
    viol_only_i = p_i.mean()

    # 3) 漂移：真实风险升为 2.2x，而风险估计器系统性低报 0.10
    p_s, s_s, f_s = draw(n_test, p_scale=2.2, bias=-0.10)
    take_sf, viol_sf, prog_sf = eval_fixed(p_s, s_s, f_s, tau_crc)
    take_so, viol_so, prog_so = eval_fixed(p_s, s_s, f_s, 1.0)

    # 4) 在线共形控制器（ACI/CDT 形式）：tau_{t+1}=tau_t+eta*(eps-loss_t)
    def online(p, s, fatal_seq, eta=0.005):
        tau = tau_crc
        take = np.zeros(p.size, dtype=bool)
        viol = np.zeros(p.size, dtype=bool)
        taus = np.zeros(p.size)
        for t in range(p.size):
            tk = s[t] <= tau
            v = bool(tk and fatal_seq[t])
            take[t], viol[t] = tk, v
            tau = float(np.clip(tau + eta * (eps - (1.0 if v else 0.0)), 0.0, 1.0))
            taus[t] = tau
        return (take.mean(), viol.mean(), float(viol[p.size // 2:].mean()),
                prog_safe + (prog_risk - prog_safe) * take.mean(), taus)

    take_on, viol_on, viol_on_tail, prog_on, taus = online(p_s, s_s, f_s, eta=0.005)

    print(f"    同分布：score-only 违规={viol_only_i:.1%}, 进度={prog_only:.2f} | "
          f"CRC-shield 违规={viol_i:.1%}, 进度={prog_i:.2f}")
    print(f"    漂移  ：score-only 违规={p_s.mean():.1%}, 进度={prog_so:.2f} | "
          f"固定CRC 违规={viol_sf:.1%}, 进度={prog_sf:.2f} | "
          f"在线ACI 违规={viol_on:.1%}(后1/2={viol_on_tail:.1%}), 进度={prog_on:.2f}")
    print(f"    在线 tau：初值 {tau_crc:.3f} → 末值 {taus[-1]:.3f}，"
          f"区间 [{taus.min():.3f}, {taus.max():.3f}]")
    print("    （safe/risk 进度为参数化收益；真实收益与硬约束须在单任务通道标定）")
    print("=" * 78)


# ================= B 层：移动底盘 = 支撑治理（pivot + 伸臂限幅）=================
def run_base(pivot: bool, cap: bool, push_rate: float = 1.5,
             seed: int = 11, n_ep: int = 6000) -> dict:
    rng = np.random.default_rng(seed)
    dt, steps = 0.1, 1800
    # 参数化人形支撑模型（非真机辨识值）：CoM 偏移 = c_ext*ext + h*sin(theta)
    h, c_ext, w = 0.50, 0.05, 0.095
    theta = rng.normal(0.0, 0.012, n_ep)
    omega = rng.normal(0.0, 0.020, n_ep)
    ext = np.zeros(n_ep)
    prog = np.zeros(n_ep)
    alive = np.ones(n_ep, dtype=bool)
    fell = np.zeros(n_ep, dtype=bool)
    done = np.zeros(n_ep, dtype=bool)
    done_t = np.full(n_ep, steps)
    bias = rng.normal(0.0, 0.012, n_ep)
    push_mat = np.zeros((steps, n_ep))
    for i in range(n_ep):
        k = rng.poisson(push_rate)
        if k:
            ss = rng.choice(steps, size=k, replace=False)
            amps = rng.uniform(0.35, 0.90, size=k) * rng.choice([-1, 1], size=k)
            push_mat[ss, i] += amps
    for t in range(steps):
        active = alive & ~done
        if not active.any():
            break
        y = theta + bias + rng.normal(0.0, 0.015, n_ep)
        margin = w - np.abs(c_ext * ext + h * np.sin(theta))
        newfall = active & (margin < 0.0)
        fell |= newfall
        alive &= ~newfall
        active = alive & ~done
        if not active.any():
            break
        ext_target = np.minimum(1.0, ext + 0.22 * dt)
        if cap:
            safe_margin = 0.035
            e_cap = np.clip((w - safe_margin - h * np.abs(np.sin(y))) / c_ext, 0.0, 1.0)
            ext_cmd = np.minimum(ext_target, e_cap)
        else:
            ext_cmd = ext_target
        u = np.clip(-2.0 * y - 0.8 * omega, -1.0, 1.0) if pivot else np.zeros(n_ep)
        de = np.clip(ext_cmd - ext, -0.8 * dt, 0.5 * dt)
        ext = np.where(active, ext + de, ext)
        prog = np.where(active, prog + 0.06 * (0.35 + 0.65 * ext) * dt, prog)
        newly = active & (prog >= 1.0)
        done |= newly
        done_t[newly] = t
        alpha = -4.0 * theta - 1.2 * omega + 2.0 * u
        omega = omega + alpha * dt + push_mat[t]
        theta = np.clip(theta + omega * dt, -0.6, 0.6)
        extreme = active & (np.abs(theta) > 0.30)
        fell |= extreme
        alive &= ~extreme
    success = done & alive
    return dict(success=float(success.mean()), fall=float(fell.mean()),
                prog=float(prog.mean()),
                t_done=float(done_t[done].mean() * dt) if done.any() else float("nan"))


def part_b() -> None:
    print("[B] 移动底盘/支撑治理：被推流下 pivot 反馈 + 伸臂限幅（6000 run/格）")
    rows = [("none(无治理)", dict(pivot=False, cap=False)),
            ("pivot-only", dict(pivot=True, cap=False)),
            ("cap-only", dict(pivot=False, cap=True)),
            ("gov(pivot+cap)", dict(pivot=True, cap=True))]
    for name, kw in rows:
        r = run_base(**kw)
        print(f"    {name:<15s}: 成功={r['success']:.3f}  跌倒={r['fall']:.3f}  "
              f"进度={r['prog']:.3f}  完成耗时={r['t_done']:.1f}s")
    for name, kw in [("none(无推流)", dict(pivot=False, cap=False)),
                     ("gov(无推流)", dict(pivot=True, cap=True))]:
        r = run_base(push_rate=0.0, **kw)
        print(f"    {name:<15s}: 成功={r['success']:.3f}  跌倒={r['fall']:.3f}  "
              f"进度={r['prog']:.3f}  完成耗时={r['t_done']:.1f}s")
    print("    底座倾斜→世界系横向误差（杠杆0.5m）：" +
          "；".join(f"theta={th:.2f}rad -> {50*math.sin(th):.1f}cm"
                   for th in (0.05, 0.10, 0.20, 0.30)))
    print("=" * 78)


# ================= F 层：底盘动 vs 物体动 = 相对观测归因 =================
def part_f() -> None:
    print("[F] 帧归因：相对观测下 BASE_SHIFT 与 OBJ_MOVED 同分布，锚点噪声决定可辨识性")
    print("    无静态锚点：任何相对位移 δ 的两个假设后验均为 50/50 → 归因准确率=50.0%")
    for delta, sigma in ((0.02, 0.02), (0.02, 0.01), (0.02, 0.005)):
        acc = 0.5 * (1.0 + math.erf(delta / (2.0 * sigma * math.sqrt(2.0))))
        print(f"    δ={delta*100:.0f}cm, 锚点噪声σ={sigma*1000:.0f}mm -> 归因准确率≈{acc:.1%}")
    print("    （无锚点/锚点失效时只能保守二选一：先 stabilize 再 re-ground，双安全兜底）")
    print("=" * 78)


# ================= P 层：安全激励辨识 pivot/lower_body 语义 =================
def part_p() -> None:
    print("[P] 安全激励辨识 lower_body(15)×pivot(7) 雅可比（σ=0.05，200 次重复）")
    rng = np.random.default_rng(5)
    J = np.zeros((15, 7))
    J[0, 0], J[1, 1], J[2, 2], J[3, 3], J[4, 4] = 0.8, 0.6, 0.5, 0.7, 0.4
    J[0, 1], J[3, 4] = 0.2, -0.2
    active_true = np.abs(J) > 0.15
    for m in (10, 20, 40, 80, 160):
        errs, f1s = [], []
        for _ in range(200):
            U = rng.choice([-1.0, 1.0], size=(m, 7))
            Y = U @ J.T + rng.normal(0.0, 0.05, size=(m, 15))
            Jh = np.linalg.lstsq(U, Y, rcond=None)[0].T
            errs.append(np.linalg.norm(Jh - J) / np.linalg.norm(J))
            est = np.abs(Jh) > 0.15
            tp = int((active_true & est).sum())
            fp = int((~active_true & est).sum())
            fn = int((active_true & ~est).sum())
            f1s.append(2 * tp / (2 * tp + fp + fn) if tp else 0.0)
        print(f"    激励步数 M={m:<3d}: 相对Frobenius误差={np.mean(errs):.3f}  "
              f"活跃维F1={np.mean(f1s):.2f}")
    print("=" * 78)


if __name__ == "__main__":
    part_v()
    part_b()
    part_f()
    part_p()
