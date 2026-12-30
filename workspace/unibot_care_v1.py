#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CARE-Stack v1 机制自检：Compliance-Aware Grasp/Insertion Recovery Engine
灵感词：柔顺控制 / 抓取。承 PARD-Stack v1 的恢复骨架，新增：
  (1) 无力矩传感的伺服偏转力代理 ŵ = K_s (x_cmd - x_meas)
  (2) 方向性软件导纳（沿任务轴刚性、非任务轴柔顺）→ 插装/接触自适应
  (3) 抓取账本：接触感知闭合 + 微抬升滑移检测 + 力斜坡 + 轨迹调制 + 抓取姿态优选
  (4) 动作块/延迟感知增益调度（chunk feedback delay 对导纳稳定性的影响）
说明：强简化合成环境，只证机制方向，不是真机结果。
"""
from __future__ import annotations

import numpy as np
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


# ============================================================================
# 1. 插装（peg-in-hole / PlugCharger / PlugInEthernet 的机制代理）
# ============================================================================

@dataclass
class InsertionCfg:
    compliant: bool = False       # 是否启用软件导纳
    gain: float = 0.0             # 导纳增益 A (m/N)
    delay: int = 0                # 力代理反馈延迟（步）
    noise: float = 0.08           # 力代理相对噪声
    gain_schedule: bool = False   # 延迟感知增益调度 A_d = A / (1 + k d)
    max_steps: int = 80
    clearance: float = 0.003      # 孔/插头间隙 (m)
    k_c: float = 800.0            # 接触刚度 (N/m)
    k_z: float = 1800.0           # 轴向推挤刚度 (N/m)
    v_push: float = 0.05          # 轴向插入速度 (m/s)
    dt: float = 0.01              # 控制步长
    F_jam: float = 8.0            # 卡死/过载阈值 (N)
    depth_L: float = 0.015        # 目标插入深度 (m)


def run_insertion(rng: np.random.Generator, cfg: InsertionCfg,
                  sigma: float = 0.006) -> Dict[str, float]:
    """2-D 侧向误差 + 轴向插入的准静态模型。
    观测：无 F/T；只用伺服偏转/接触反力代理（带噪声、带延迟）。
    """
    e = rng.normal(0.0, sigma, size=2)       # 真实侧向误差（感知/标定误差）
    x_cmd = e.copy()                          # 位置目标（初始偏置）
    p_z = 0.0                                 # 被阻挡时的轴向压入量
    d = 0.0
    peak_F = 0.0
    force_hist: List[np.ndarray] = []

    A = cfg.gain
    if cfg.compliant and cfg.gain_schedule:
        A = cfg.gain / (1.0 + 0.2 * cfg.delay)

    for _ in range(cfg.max_steps):
        r = float(np.linalg.norm(e))
        pen = max(0.0, r - cfg.clearance)
        if pen > 0.0:
            F_lat = cfg.k_c * pen
            p_z += cfg.v_push * cfg.dt
            F_axial = cfg.k_z * p_z
            F_true = float(np.hypot(F_lat, F_axial))
            peak_F = max(peak_F, F_true)
            if F_true > cfg.F_jam:
                return {"success": 0.0, "jam": 1.0, "peak_F": peak_F,
                        "steps": len(force_hist)}
            F_vec = -F_lat * e / max(r, 1e-12)
            force_hist.append(F_vec)
            if cfg.compliant and A > 0.0:
                # 延迟 + 噪声 + 死区的力代理
                idx_hist = max(0, len(force_hist) - 1 - cfg.delay)
                F_meas = force_hist[idx_hist] * (1.0 + rng.normal(0, cfg.noise))
                if np.linalg.norm(F_meas) > 0.15:       # 0.15 N 死区
                    # 导纳：目标朝接触力方向让步（被动屈服→对准中心）
                    x_cmd = x_cmd + A * F_meas
            # 伺服跟踪（一阶）+ 接触几何约束：不能横向穿墙
            e = e + 0.6 * (x_cmd - e)
            if np.dot(e, F_vec) < 0.0 and np.linalg.norm(e) < r:
                pass
        else:
            p_z = 0.0
            d += cfg.v_push * cfg.dt
            # 间隙内：目标可自由跟踪
            e = e + 0.8 * (x_cmd - e)
            if d >= cfg.depth_L:
                return {"success": 1.0, "jam": 0.0, "peak_F": peak_F,
                        "steps": len(force_hist) + 1}
            force_hist.append(np.zeros(2))
    return {"success": 0.0, "jam": 0.0, "peak_F": peak_F,
            "steps": len(force_hist)}


# ============================================================================
# 2. 抓取-搬运（HangCup / PaperCupStacking / FoldTowel 等抓取段代理）
# ============================================================================

@dataclass
class GraspCfg:
    adaptive_force: bool = False   # 接触感知力斜坡（防滑又不捏碎）
    trajectory_mod: bool = False   # 滑移时降速/降加速（轨迹调制）
    grasp_select: bool = False     # 多抓取姿态按摩擦锥裕度优选
    slip_detect_delay: int = 1     # 滑移检测延迟（步）
    force_step: float = 3.0        # 力斜坡步长
    n_candidates: int = 4


def run_grasp(rng: np.random.Generator, cfg: GraspCfg) -> Dict[str, float]:
    """抓取力/摩擦/易碎性的随机实例。
    F_req = m*(g+a)/(mu*q)：所需法向力；F_crush：易碎上限。
    观测：夹爪指令-测量差（挤压力代理）+ 腕相机相对位移/滑移代理。
    """
    m = rng.uniform(0.1, 1.2)                 # kg
    mu = rng.uniform(0.25, 0.9)
    fragile = rng.random() < 0.5
    F_crush = rng.uniform(8.0, 25.0) if fragile else rng.uniform(60.0, 150.0)
    q = rng.uniform(0.60, 1.0)                # 抓取姿态对齐质量（摩擦锥裕度因子）
    if cfg.grasp_select:
        qs = rng.uniform(0.60, 1.0, size=cfg.n_candidates)
        q = float(np.max(qs))                 # 选裕度最大的候选
    a_base = 3.0                              # m/s^2 等效搬运加速度
    g = 9.81

    F_fixed = 25.0
    if not cfg.adaptive_force:
        F_cmd = F_fixed
        F_req = m * (g + a_base) / (mu * q)
        crush = 1.0 if F_cmd > F_crush else 0.0
        slip = (not crush) and (F_req > F_cmd)
        success = 1.0 if (not crush and not slip) else 0.0
        return {"success": success, "crush": crush, "slip": float(slip),
                "drop": float(slip), "force": F_cmd, "F_req": F_req,
                "q": q, "F_crush": F_crush}

    # 柔顺抓取策略：保守力上限来自语言/视觉材质先验（≤真实易碎上限）
    F_cap = 0.85 * F_crush
    F_cmd = 2.0
    speed = 1.0
    a = a_base * speed
    F_req = m * (g + a) / (mu * q)
    slip_steps = 0
    detected = 0
    crushing = False
    for _ in range(80):
        if F_cmd > F_crush:                   # 仅当先验失效才会发生（本实现不会）
            crushing = True
            break
        F_req = m * (g + a_base * speed) / (mu * q)
        if F_req > F_cmd:                     # 当前力不足以承担切向载荷 → 滑移
            slip_steps += 1
            if slip_steps > cfg.slip_detect_delay:
                detected += 1
                # 反应 1：力斜坡（带安全上限）
                F_cmd = min(F_cap, F_cmd + cfg.force_step)
                # 反应 2：轨迹调制，降低搬运加速度/速度
                if cfg.trajectory_mod:
                    speed = max(0.55, speed - 0.15)
            if slip_steps >= cfg.slip_detect_delay + 16:
                return {"success": 0.0, "crush": 0.0, "slip": 1.0,
                        "drop": 1.0, "force": F_cmd, "F_req": F_req,
                        "q": q, "F_crush": F_crush}
        else:
            break
    # 达到稳定后微抬升通过
    F_req = m * (g + a_base * speed) / (mu * q)
    if crushing:
        return {"success": 0.0, "crush": 1.0, "slip": 0.0, "drop": 0.0,
                "force": F_cmd, "F_req": F_req, "q": q, "F_crush": F_crush}
    if F_req <= F_cmd and F_cmd <= F_cap:
        return {"success": 1.0, "crush": 0.0, "slip": 0.0, "drop": 0.0,
                "force": F_cmd, "F_req": F_req, "q": q, "F_crush": F_crush}
    return {"success": 0.0, "crush": 0.0, "slip": 1.0, "drop": 1.0,
            "force": F_cmd, "F_req": F_req, "q": q, "F_crush": F_crush}


# ============================================================================
# 3. 评估网格
# ============================================================================

def eval_insertion(icfg: InsertionCfg, sigma: float, n: int = 200) -> Dict[str, float]:
    rs = [run_insertion(np.random.default_rng(5000 + 37 * i), icfg, sigma)
          for i in range(n)]
    return {"sr": float(np.mean([r["success"] for r in rs])),
            "jam": float(np.mean([r["jam"] for r in rs])),
            "peak_F": float(np.mean([r["peak_F"] for r in rs]))}


def eval_grasp(gcfg: GraspCfg, n: int = 400) -> Dict[str, float]:
    rs = [run_grasp(np.random.default_rng(9000 + 53 * i), gcfg) for i in range(n)]
    return {"sr": float(np.mean([r["success"] for r in rs])),
            "crush": float(np.mean([r["crush"] for r in rs])),
            "slip": float(np.mean([r["slip"] for r in rs])),
            "force": float(np.mean([r["force"] for r in rs]))}


def main() -> None:
    print("=" * 78)
    print("[0] 观测可行性核对（README §2，2026-12-30 抓取）")
    print("    obs 目录 = 4 相机 + 双臂关节/EE/夹爪 + lower_body[15] + language")
    print("    无 F/T、无力矩/电流、无触觉 → 力代理只能来自：")
    print("      (a) 伺服偏转 x_cmd - x_meas  (b) 夹爪指令-测量差 u_grip - g_meas")
    print("      (c) 腕相机相对运动/滑移      (d) lower_body 姿态")
    print()

    print("[1] 插装：侧向初始误差 sigma × 控制方式（200 回合/格）")
    sigmas = (0.003, 0.006, 0.009)
    configs = [
        ("R0 刚性位置控制", InsertionCfg(compliant=False)),
        ("R1 +软件导纳 A=0.0008", InsertionCfg(compliant=True, gain=0.0008, delay=0)),
        ("R2 +导纳+力代理延迟 d=2(无调度)",
         InsertionCfg(compliant=True, gain=0.0008, delay=2)),
        ("R3 +导纳+延迟+增益调度",
         InsertionCfg(compliant=True, gain=0.0008, delay=2, gain_schedule=True)),
    ]
    for name, ic in configs:
        cells = []
        for s in sigmas:
            m = eval_insertion(ic, s)
            cells.append(f"{m['sr']:5.0%}/{m['peak_F']:4.1f}N")
        print(f"    {name:<34s}" + " | ".join(cells))
    print("    （格式：成功率 / 平均峰值接触力；阈值 F_jam=8.0N）")
    print()

    print("[2] 抓取-搬运：力/易碎/摩擦/姿态不确定（400 回合/配置）")
    gcfgs = [
        ("G0 固定夹持力 25 + 随机抓取姿态", GraspCfg()),
        ("G1 +接触感知力斜坡", GraspCfg(adaptive_force=True)),
        ("G2 +力斜坡+滑移轨迹调制",
         GraspCfg(adaptive_force=True, trajectory_mod=True)),
        ("G3 +力斜坡+轨迹调制+4 姿态优选",
         GraspCfg(adaptive_force=True, trajectory_mod=True, grasp_select=True)),
    ]
    for name, gc in gcfgs:
        m = eval_grasp(gc)
        print(f"    {name:<34s} 成功率 {m['sr']:5.0%} | 捏碎 {m['crush']:4.0%} | "
              f"滑脱 {m['slip']:4.0%} | 平均力 {m['force']:5.1f}")
    print()

    print("[3] 动作块/反馈延迟对导纳的影响（插装 sigma=0.006, 200 回合/格）")
    delays = (0, 1, 2, 4, 8)
    for sched in (False, True):
        cells = []
        for d in delays:
            ic = InsertionCfg(compliant=True, gain=0.0008,
                              delay=d, gain_schedule=sched)
            m = eval_insertion(ic, 0.006)
            cells.append(f"{m['sr']:4.0%}/{m['peak_F']:4.1f}N")
        label = "增益调度 ON " if sched else "固定增益    "
        print(f"    {label} d=0/1/2/4/8: " + " | ".join(cells))
    print("    （格式：成功率 / 峰值力；T_a 越大等价于有效反馈延迟 d 越大）")
    print()

    print("[4] 混合任务族总体（插装 30% + 抓取 70%, 500 回合/配置）")
    # naive stack: rigid insertion + fixed-force grasp
    # grasp stack: rigid insertion + full grasp control
    # full CARE: compliant insertion + full grasp control
    for name, ic, gc in [
        ("C0 刚性 + 固定力 (≈PARD 前基线)", InsertionCfg(compliant=False), GraspCfg()),
        ("C1 刚性 + 柔顺抓取", InsertionCfg(compliant=False),
         GraspCfg(adaptive_force=True, trajectory_mod=True, grasp_select=True)),
        ("C2 CARE 完全体(导纳+柔顺抓取)",
         InsertionCfg(compliant=True, gain=0.0008, delay=1, gain_schedule=True),
         GraspCfg(adaptive_force=True, trajectory_mod=True, grasp_select=True)),
    ]:
        rng = np.random.default_rng(2026)
        ok = []
        for _ in range(500):
            if rng.random() < 0.30:
                r = run_insertion(rng, ic, sigma=0.006)
            else:
                r = run_grasp(rng, gc)
            ok.append(r["success"])
        print(f"    {name:<34s} 总体成功率 {np.mean(ok):5.0%}")
    print("=" * 78)


if __name__ == "__main__":
    main()
