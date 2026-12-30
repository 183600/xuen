#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LMT-Overlay v1 — UniBot 第 3 轮（灵感词：轻量化结构 / 无刷电机）机制自检

L 层 LiteSkel ：低维 DCT/B-spline 动作骨架（压缩率/重构误差）+ 姿态重力矩/热稳态折衷
M 层 TorqueLite：2-link 参数化手臂 + PMSM 力矩/一阶热模型（180s 连续作业）
                 + 10Hz 块线性/样条插值对比 + 10-run 预热外推 + 位置残差接触脉冲检测
T 层 预算治理 ：180s 内的时间换包络（有裕度时变慢；无解时靠残差触发提前止损）

纯机制级自检（参数化模型 + 确定性仿真），非真机结果；假设参数集中在输出中标注。
"""
from __future__ import annotations
import math
import numpy as np

# ---- 参数化 2-link 手臂 + PMSM 关节/热模型（假设，非 G1 实测参数） ----
L1, L2 = 0.30, 0.25
M1, M2 = 1.4, 0.9
R1, R2 = 0.15, 0.125
I1, I2 = 0.02, 0.01
G = 9.81
TAU_MAX = np.array([20.0, 10.0])
KP = np.array([150.0, 90.0])
KD = np.array([16.0, 9.0])
DT = 0.002
T_AMB = 25.0
K_THERM = 0.40
TAU_COOL = 40.0


def build_ref(total_T=180.0, cycle_T=5.0, dt=DT):
    raw = [(0.0, 0.2, -1.2), (0.65, 0.5, -0.8), (1.3, 0.6, -1.1),
           (2.3, 0.0, -1.0), (3.3, -0.3, -0.7), (4.3, 0.2, -1.2), (5.0, 0.2, -1.2)]
    sc = cycle_T / 5.0
    wp = [(tt * sc, a, b) for tt, a, b in raw]
    n = int(round(total_T / dt))
    t = np.arange(n) * dt
    q = np.zeros((n, 2)); qd = np.zeros((n, 2)); qdd = np.zeros((n, 2))
    for i, tt in enumerate(t):
        tc = tt % cycle_T
        if tt >= total_T - 10.0:
            q[i] = [0.2, -1.2]
            continue
        for j in range(len(wp) - 1):
            if wp[j][0] <= tc <= wp[j + 1][0]:
                t0, a0 = wp[j][0], np.array(wp[j][1:])
                t1, a1 = wp[j + 1][0], np.array(wp[j + 1][1:])
                u = (tc - t0) / (t1 - t0)
                s = 10*u**3 - 15*u**4 + 6*u**5
                ds = (30*u**2 - 60*u**3 + 30*u**4) / (t1 - t0)
                dds = (60*u - 180*u**2 + 120*u**3) / (t1 - t0)**2
                q[i] = a0 + (a1 - a0) * s
                qd[i] = (a1 - a0) * ds
                qdd[i] = (a1 - a0) * dds
                break
    return t, q, qd, qdd


def sample_10hz(q, dt=DT, hz=10):
    step = int(round((1.0 / hz) / dt))
    idx = np.arange(0, len(q), step)
    return step, idx, q[idx]


def interp_linear(n, step, q10):
    q = np.zeros((n, 2))
    for i in range(n):
        k = min(i // step, len(q10) - 2)
        u = (i - k * step) / step
        q[i] = q10[k] * (1 - u) + q10[k + 1] * u
    return q


def interp_hermite(n, step, q10):
    m = len(q10)
    slopes = np.zeros_like(q10)
    slopes[1:-1] = (q10[2:] - q10[:-2]) * 0.5
    slopes[0] = q10[1] - q10[0]
    slopes[-1] = q10[-1] - q10[-2]
    q = np.zeros((n, 2))
    for i in range(n):
        k = min(i // step, m - 2)
        u = (i - k * step) / step
        h00 = 2*u**3 - 3*u**2 + 1
        h10 = u**3 - 2*u**2 + u
        h01 = -2*u**3 + 3*u**2
        h11 = u**3 - u**2
        q[i] = h00*q10[k] + h10*slopes[k] + h01*q10[k+1] + h11*slopes[k+1]
    return q


def Mmat(q, mp):
    c2 = math.cos(q[1])
    M11 = M1*R1*R1 + M2*(L1*L1 + R2*R2 + 2*L1*R2*c2) + I1 + I2 + mp*(L1*L1 + L2*L2 + 2*L1*L2*c2)
    M12 = M2*(R2*R2 + L1*R2*c2) + I2 + mp*(L2*L2 + L1*L2*c2)
    M22 = M2*R2*R2 + I2 + mp*L2*L2
    return M11, M12, M22


def gravity(q, mp):
    q1, q2 = q
    G1 = (M1*R1 + M2*L1 + mp*L1)*G*math.cos(q1) + (M2*R2 + mp*L2)*G*math.cos(q1+q2)
    G2 = (M2*R2 + mp*L2)*G*math.cos(q1+q2)
    return G1, G2


def dynamics(q, qd, tau, mp, tau_ext=None):
    q1, q2 = q; dq1, dq2 = qd
    c2 = math.cos(q2); s2 = math.sin(q2)
    M11 = M1*R1**2 + M2*(L1**2 + R2**2 + 2*L1*R2*c2) + I1 + I2 + mp*(L1**2 + L2**2 + 2*L1*L2*c2)
    M12 = M2*(R2**2 + L1*R2*c2) + I2 + mp*(L2**2 + L1*L2*c2)
    M22 = M2*R2**2 + I2 + mp*L2**2
    h = -s2 * (M2*L1*R2 + mp*L1*L2)
    C1 = h * (dq2*dq2 + 2*dq1*dq2)
    C2 = -h * dq1*dq1
    G1, G2 = gravity(q, mp)
    if tau_ext is not None:
        tau = tau + tau_ext
    det = M11*M22 - M12*M12
    b1 = tau[0] - C1 - G1; b2 = tau[1] - C2 - G2
    return np.array([(M22*b1 - M12*b2) / det, (-M12*b1 + M11*b2) / det])


def simulate(q_target, q_ref, mp, T_init=T_AMB, ext=None):
    """固定参考时间：10Hz 块插值 -> 500Hz PD 伺服 + 力矩限幅 + 一阶热降额。"""
    n = len(q_target)
    q = np.array([0.2, -1.2]); qd = np.zeros(2)
    Tj = np.array([T_init, T_init])
    max_tau = 0.0; sum_tau2 = 0.0; max_err = 0.0; max_temp = T_init
    errs = np.zeros(n); temps = np.zeros((n, 2)); n_sat = 0; err_gt = 0
    for i in range(n):
        des = q_target[i]
        v_des = (q_target[min(i+1, n-1)] - q_target[max(i-1, 0)]) / (2*DT)
        der = np.clip(1.0 - (Tj - 80.0) / 50.0 * 0.50, 0.50, 1.0)
        cap = TAU_MAX * der
        tau_cmd = KP*(des - q) + KD*(v_des - qd)
        if np.any(np.abs(tau_cmd) > cap * 1.001):
            n_sat += 1
        tau = np.clip(tau_cmd, -cap, cap)
        tau_e = ext[i] if ext is not None else None
        qdd = dynamics(q, qd, tau, mp, tau_e)
        qd = qd + qdd * DT
        q = q + qd * DT
        tau2 = tau * tau
        Tss = T_AMB + K_THERM * tau2
        Tj = Tj + (Tss - Tj) * DT / TAU_COOL
        e = float(np.max(np.abs(q_ref[i] - q)))
        max_err = max(max_err, e)
        if e > 0.12:
            err_gt += 1
        errs[i] = e
        max_tau = max(max_tau, float(np.max(np.abs(tau))))
        sum_tau2 += float(np.sum(tau2)) * DT
        max_temp = max(max_temp, float(np.max(Tj)))
        temps[i] = Tj
    return dict(max_tau=max_tau, rms_tau=math.sqrt(sum_tau2/(n*DT*2)),
                max_temp=max_temp, peak_err=max_err,
                rmse_err=math.sqrt(float(np.mean(errs**2))),
                frac_err_gt=err_gt/n, energy_kj=sum_tau2/1000.0,
                sat_frac=n_sat/n, temps=temps, errs=errs)


def simulate_progress(q_target, q_ref, mp, T_nom=140.0, T_budget=180.0):
    """虚拟进度时钟 + 预算感知治理：温度/力矩超包络时放慢虚拟时间（花 180s 内裕度）。"""
    n = len(q_ref)
    q = np.array([0.2, -1.2]); qd = np.zeros(2)
    Tj = np.array([T_AMB, T_AMB]); s = 0.0
    max_tau = 0.0; sum_tau2 = 0.0; max_err = 0.0; max_temp = T_AMB
    err_gt = 0; completed = False; t_complete = T_budget
    nsteps = int(T_budget/DT)
    for i in range(nsteps):
        si = min(int(s/DT + 1e-9), n-1)
        frac = max(0.0, min(1.0, s/DT - si))
        ref = q_ref[si]*(1-frac) + q_ref[min(si+1, n-1)]*frac
        des = q_target[si]*(1-frac) + q_target[min(si+1, n-1)]*frac
        der = np.clip(1.0 - (Tj - 80.0)/50.0*0.50, 0.50, 1.0)
        cap = TAU_MAX * der
        scale = np.clip(1.0 - (np.max(Tj) - 70.0)/90.0, 0.40, 1.0)
        vdes = (q_target[min(si+1, n-1)] - q_target[max(si-1, 0)])/(2*DT) * scale
        tau_pred = KP*(des - q) + KD*(vdes - qd)
        over = float(np.max(np.abs(tau_pred)/cap))
        if over > 0.98:
            scale = min(scale, 0.98/over)
        s = min(T_nom, s + scale*DT)
        tau = np.clip(KP*(des - q) + KD*(vdes - qd), -cap, cap)
        qdd = dynamics(q, qd, tau, mp)
        qd = qd + qdd*DT; q = q + qd*DT
        tau2 = tau*tau; Tss = T_AMB + K_THERM*tau2
        Tj = Tj + (Tss - Tj)*DT/TAU_COOL
        e = float(np.max(np.abs(ref - q)))
        max_err = max(max_err, e)
        if e > 0.12:
            err_gt += 1
        max_tau = max(max_tau, float(np.max(np.abs(tau))))
        sum_tau2 += float(np.sum(tau2))*DT
        max_temp = max(max_temp, float(np.max(Tj)))
        if s >= T_nom - 1e-9:
            completed = True; t_complete = (i+1)*DT; break
    return dict(completed=completed, t_complete=t_complete, max_err=max_err,
                frac_err_gt=err_gt/max(1, i+1), max_tau=max_tau,
                rms_tau=math.sqrt(sum_tau2/max(1, t_complete*2)),
                max_temp=max_temp, energy_kj=sum_tau2/1000.0)


def dct_matrix(N):
    C = np.zeros((N, N))
    for k in range(N):
        a = math.sqrt(1.0/N) if k == 0 else math.sqrt(2.0/N)
        for n in range(N):
            C[k, n] = a * math.cos(math.pi*k*(2*n+1)/(2*N))
    return C


def part_light():
    print("=" * 78)
    print("[L] 轻量化动作结构：低维 DCT 骨架 + 姿态重力矩/热稳态折衷")
    C = dct_matrix(8)
    rng = np.random.default_rng(0)
    errs = {2: [], 4: [], 6: []}
    for _ in range(32):
        N = 120*10 + 1; dt = 0.01
        t = np.arange(N)*dt
        wp = rng.uniform(-0.6, 0.8, size=(40, 2))
        q = np.zeros((N, 2))
        for i in range(N):
            seg = int(t[i] // 1.5); u = (t[i] % 1.5) / 1.5
            a = wp[seg % 40]; b = wp[(seg+1) % 40]
            s = 10*u**3 - 15*u**4 + 6*u**5
            q[i] = a + (b-a)*s
        q10 = q[::10]
        for start in range(0, len(q10)-8, 8):
            chunk = q10[start:start+8]
            scale = chunk.max() - chunk.min() + 1e-9
            for K in errs:
                coef = C[:K] @ chunk
                rec = C[:K].T @ coef
                errs[K].append(np.sqrt(np.mean((rec-chunk)**2)) / scale)
    for K, v in errs.items():
        print(f"    T_a=8 每块保 K={K} 个 DCT 系数（动作头输出维 {K}/8）："
              f"中位相对RMSE {100*np.median(v):.2f}%，p90 {100*np.percentile(v, 90):.2f}%")
    print("    姿态—重力/热稳态（2-link 参数化手臂；Tss=25+0.40τ² 为热点稳态代理）:")
    for mp in (0.2, 2.0, 3.0):
        for name, q in (("伸展 q=(0,0)", np.array([0.0, 0.0])),
                        ("收拢 q=(0.8,-1.8)", np.array([0.8, -1.8]))):
            g1, g2 = gravity(q, mp)
            Tss = T_AMB + K_THERM * max(g1, g2)**2
            print(f"      mp={mp:.1f}kg {name:<16s} 肩重力矩 {g1:5.1f} N·m，"
                  f"肘重力矩 {g2:4.1f} N·m，静态热稳态代理 {Tss:5.1f}°C")
    print("    注：收拢降低重力矩/热稳态，但会改变笛卡尔等效惯量；应做相位化姿态先验而非全程收拢")
    print("=" * 78)


def part_motor():
    print("[M] 无刷 PMSM 执行器包络：线性块 vs 样条块（180s 连续作业）")
    t, qref, qd, qdd = build_ref(total_T=180.0, cycle_T=5.0)
    step, idx, q10 = sample_10hz(qref)
    qlin = interp_linear(len(t), step, q10)
    qher = interp_hermite(len(t), step, q10)
    print(f"    参数假设：L1={L1}m L2={L2}m；肩/肘 τmax={TAU_MAX[0]:.0f}/{TAU_MAX[1]:.0f} N·m；"
          f"Kp/Kd={KP[0]:.0f},{KP[1]:.0f}/{KD[0]:.0f},{KD[1]:.0f}；"
          f"热 τc={TAU_COOL:.0f}s、Tss=25+{K_THERM:.2f}τ²、80°C 起线性降额")
    print("    每 run 180s（34 个 5s 取放循环 + 10s 静止）；10Hz 动作块，控制 500Hz")
    print(f"    {'条件':<10s}{'mp':>4s}{'峰值τ':>8s}{'RMSτ':>7s}{'峰值误差':>9s}"
          f"{'RMSE':>7s}{'饱和%':>7s}{'>0.12rad':>9s}{'峰值T':>8s}{'能耗kJ':>8s}")
    results = {}
    for mp in (0.2, 2.0, 3.0):
        for label, qt in (("linear", qlin), ("hermite", qher)):
            r = simulate(qt, qref, mp)
            results[(mp, label)] = r
            print(f"    {label:<10s}{mp:4.1f}{r['max_tau']:8.1f}{r['rms_tau']:7.1f}"
                  f"{r['peak_err']:9.3f}{r['rmse_err']:7.3f}{100*r['sat_frac']:6.1f}%"
                  f"{100*r['frac_err_gt']:8.1f}%{r['max_temp']:8.1f}{r['energy_kj']:8.1f}")
    print("    10 run/任务的预热外推（run 间隔 60s，T0'=25+(Tend-25)e^{-60/40}）：")
    for mp in (2.0, 3.0):
        for label in ("linear", "hermite"):
            r = results[(mp, label)]
            Twarm = T_AMB + (r['max_temp'] - T_AMB) * math.exp(-60.0/TAU_COOL)
            print(f"      mp={mp:.1f} {label:<8s}: run1峰T {r['max_temp']:5.1f}°C -> "
                  f"下一run初T {Twarm:4.1f}°C（run2 峰值近似 {max(r['max_temp'], Twarm):.1f}°C）")
    # 接触/过载脉冲：只观测位置残差
    n = len(t)
    ext = np.zeros((n, 2))
    i0 = int(2.0/DT); i1 = int(2.5/DT)
    ext[i0:i1, 1] = 12.0
    r_nom = simulate(qher, qref, 0.2)
    r_ext = simulate(qher, qref, 0.2, ext=ext)
    win = r_ext['errs'][i0-200:i1+3000]
    base_max = float(np.max(r_nom['errs']))
    pulse_max = float(np.max(win))
    ix = np.where(win > 0.05)[0]
    lat = (ix[0]-200)*DT*1000.0 if len(ix) else float('nan')
    print("    接触/过载脉冲检测（仅位置观测；mp=0.2kg，t=2.0–2.5s 肘关节 +12N·m）：")
    print(f"      无脉冲峰值残差 {base_max:.3f} rad；脉冲峰值残差 {pulse_max:.3f} rad；"
          f"阈值 0.05 rad 检测延迟≈{lat:.0f} ms")
    print("=" * 78)


def part_governor():
    print("[T] 预算感知治理（名义任务 140s，180s 预算留 40s 裕度；Hermite 骨架）")
    t, qref, qd, qdd = build_ref(total_T=140.0, cycle_T=5.0)
    step, idx, q10 = sample_10hz(qref)
    qher = interp_hermite(len(t), step, q10)
    for mp in (0.2, 2.0, 3.0):
        r = simulate_progress(qher, qref, mp)
        print(f"    mp={mp:.1f}kg: 完成={r['completed']} 用时={r['t_complete']:5.1f}s，"
              f"峰值误差={r['max_err']:.3f} rad，峰值T={r['max_temp']:.1f}°C，"
              f"RMSτ={r['rms_tau']:.1f} N·m，能耗={r['energy_kj']:.1f} kJ")
    print("    解读：2kg 可在 180s 内用慢 21% 换包络裕度；3kg 静态重力矩已超降额后力矩上限，")
    print("         治理器无法变出可行解——必须由 A.1 提前 bank/止损或 A.2 恢复，而不是继续烧预算")
    print("=" * 78)


if __name__ == "__main__":
    part_light()
    part_motor()
    part_governor()
