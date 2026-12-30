#!/usr/bin/env python3
"""ThermoRise-GNN (Round 8): 热管理 × 跌倒恢复 × 几何-全身控制

承接第 7 轮 Geo-Flex-GNN：
- 将几何拓扑图扩展为「热-姿耦合图」G_TP = (V, E)
- 顶点携带 RC 热状态 (T, R_th, C_th, P_load, eta) 与接触/支撑角色
- ThermoRise 层使用热门控注意力进行图消息传递
- FallRecoveryPlanner 在热预算约束下选择恢复模态
- 纯 numpy 仿真，python thermo_rise_gnn_v8.py 运行
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional

import numpy as np

# ----------------------------- 常数 -----------------------------
T_AMB = 25.0
T_SOFT = 65.0
T_MAX = 80.0
EA_OVER_KB = 1160.0       # Ea / kB (K)
T_REF = 298.15            # 25 C
DT = 0.2                  # s
MAX_STEPS = 600
TASK_STEPS = 380.0
P_IDLE = 0.25             # W / node
P_LOAD = 5.0              # W / node at u=1
N_NODES = 8

# 恢复模态: (持续步数, 前段负荷, 后段负荷, 前段步数, 基线成功率)
MODES: Dict[str, Dict] = {
    "dynamic_rise":     dict(dur=5,  pre_load=2.80, post_load=2.80, split=5,  base=0.93),
    "compliant_crouch": dict(dur=10, pre_load=1.25, post_load=1.25, split=10, base=0.86),
    "quasi_static":     dict(dur=14, pre_load=0.75, post_load=0.75, split=14, base=0.72),
    "wait_cool_rise":   dict(dur=22, pre_load=0.25, post_load=1.20, split=12, base=0.80),
}


def thermal_derate(T: float) -> float:
    """Arrhenius-like 降额因子 eta(T) <= 1."""
    Tk = max(1.0, T + 273.15)
    val = EA_OVER_KB * (1.0 / T_REF - 1.0 / Tk)
    return float(math.exp(-max(0.0, val)))


@dataclass
class Node:
    idx: int
    pos: np.ndarray
    mu_c: float = 0.2
    mu_w: float = 0.8
    tau: str = "free"
    R_th: float = 3.0       # C/W
    C_th: float = 2.0       # J/C
    p_load: float = P_LOAD  # W at u=1
    T: float = T_AMB
    peak_T: float = T_AMB

    @property
    def eta(self) -> float:
        return thermal_derate(self.T)

    def power(self, u: float) -> float:
        return P_IDLE + self.p_load * (u ** 2)

    def step_thermal(self, u: float, dt: float) -> None:
        P = self.power(u)
        # 精确离散化 RC 方程: T' = T_amb + (T-T_amb - P R) exp(-dt/RC) + P R
        R, C = self.R_th, self.C_th
        steady = T_AMB + P * R
        self.T = steady + (self.T - steady) * math.exp(-dt / (R * C))
        self.peak_T = max(self.peak_T, self.T)

    def forecast_trace(self, loads: List[float], dt: float) -> Tuple[float, float, float, float]:
        """返回 (T_peak_hat, T_final, eta_final, energy_J)."""
        T = self.T
        peak = T
        energy = 0.0
        R, C = self.R_th, self.C_th
        for u in loads:
            P = self.power(u)
            energy += P * dt
            steady = T_AMB + P * R
            T = steady + (T - steady) * math.exp(-dt / (R * C))
            peak = max(peak, T)
        return peak, T, thermal_derate(T), energy


def mode_loads(name: str) -> List[float]:
    m = MODES[name]
    return [m["pre_load"]] * m["split"] + [m["post_load"]] * (m["dur"] - m["split"])


class ThermoGraph:
    def __init__(self, nodes: List[Node], edges: List[Tuple[int, int, Dict]]):
        self.nodes = nodes
        self.edges = edges

    def attention(self) -> np.ndarray:
        """ThermoRise 热门控几何注意力矩阵。"""
        n = len(self.nodes)
        feats = np.array([
            [nd.pos[0], nd.pos[1], nd.mu_c, nd.mu_w, nd.T / 100.0]
            for nd in self.nodes
        ])
        # 简单随机投影得到 query/key
        rng = np.random.RandomState(7)
        W = rng.randn(feats.shape[1], 8)
        phi = np.tanh(feats @ W) / math.sqrt(8)
        A = np.full((n, n), -1e9)
        for i, j, attr in self.edges:
            dist = max(attr["d"], 0.1)
            score = float(phi[i] @ phi[j]) / dist
            score *= self.nodes[i].eta * self.nodes[j].eta
            score *= math.exp(-abs(self.nodes[i].T - self.nodes[j].T) / 8.0)
            A[i, j] = score
            A[j, i] = score
        for i in range(n):
            row = A[i]
            m = row.max()
            e = np.exp(row - m)
            e[A[i] < -1e8] = 0.0
            A[i] = e / (e.sum() + 1e-12)
        return A


class ThermoGraphBuilder:
    def __init__(self, seed: int = 0):
        self.rng = np.random.RandomState(seed)

    def build(self) -> ThermoGraph:
        nodes: List[Node] = []
        for i in range(N_NODES):
            ang = 2 * math.pi * i / N_NODES
            pos = np.array([0.35 * math.cos(ang), 0.35 * math.sin(ang)])
            R_th = float(self.rng.uniform(3.0, 5.5))
            C_th = float(self.rng.uniform(1.3, 2.3))
            # 承重关节热负荷略高
            p_load = float(P_LOAD * (1.25 if i % 2 == 0 else 0.95))
            nodes.append(Node(idx=i, pos=pos, R_th=R_th, C_th=C_th,
                              p_load=p_load, tau="free"))
        nodes[0].tau = "bottleneck"
        edges = []
        for i in range(N_NODES):
            for j in range(i + 1, N_NODES):
                d = float(np.linalg.norm(nodes[i].pos - nodes[j].pos))
                edges.append((i, j, dict(d=d, collision=0)))
        return ThermoGraph(nodes, edges)


class FallRecoveryPlanner:
    """在热预算下选择恢复模态。"""

    def __init__(self, thermal_aware: bool = True, fixed_mode: Optional[str] = None):
        self.thermal_aware = thermal_aware
        self.fixed_mode = fixed_mode
        self.lambda_T = 0.0

    def _predict(self, nodes: List[Node], mode: str) -> Dict:
        loads = mode_loads(mode)
        peaks, finals, etas, energies = [], [], [], []
        for nd in nodes:
            pk, tf, ef, en = nd.forecast_trace(loads, DT)
            peaks.append(pk)
            finals.append(tf)
            etas.append(ef)
            energies.append(en)
        T_peak = max(peaks)
        mean_eta = float(np.mean(etas))
        m = MODES[mode]
        cap = 0.55 + 0.45 * mean_eta
        if T_peak > T_MAX:
            safety = 0.35
        elif T_peak > T_SOFT:
            safety = 0.75
        else:
            safety = 1.0
        p_hat = float(np.clip(m["base"] * cap * safety, 0.0, 0.99))
        headroom = sum(max(0.0, T_SOFT - nd.T) * nd.C_th for nd in nodes)
        return dict(p_hat=p_hat, T_peak=T_peak, T_final=float(max(finals)), mean_eta=mean_eta,
                    energy=float(np.sum(energies)),
                    duration=m["dur"], headroom=headroom,
                    feasible=T_peak <= T_SOFT)

    def choose(self, nodes: List[Node]) -> str:
        if self.fixed_mode is not None:
            return self.fixed_mode
        if not self.thermal_aware:
            return "dynamic_rise"
        preds = {name: self._predict(nodes, name) for name in MODES}
        feasible = [name for name, p in preds.items() if p["feasible"]]
        if feasible:
            # 可行集中最大化 成功率 - 时间成本
            return max(feasible,
                       key=lambda n: preds[n]["p_hat"] - 0.0015 * preds[n]["duration"])
        # 都超出热软阈值：选预测终温最低的冷却方案
        return min(preds, key=lambda n: preds[n]["T_final"])

    def update_dual(self, actual_peak: float, lr: float = 0.05) -> None:
        gap = actual_peak - T_SOFT
        self.lambda_T = max(0.0, self.lambda_T + lr * gap)


def simulate_policy(policy: str, seed: int) -> Dict:
    rng = np.random.RandomState(1000 + seed)
    random.seed(2000 + seed)
    G = ThermoGraphBuilder(seed=seed).build()
    nodes = G.nodes

    if policy == "B1_GeoFlex":
        planner = FallRecoveryPlanner(thermal_aware=False, fixed_mode=None)
        allow_recovery = False
        adaptive_load = False
    elif policy == "B2_ThermalUnaware":
        planner = FallRecoveryPlanner(thermal_aware=False)
        allow_recovery = True
        adaptive_load = False
    elif policy == "B3_LowPower":
        planner = FallRecoveryPlanner(thermal_aware=False, fixed_mode="compliant_crouch")
        allow_recovery = True
        adaptive_load = False
    elif policy == "B5_NoProactiveCool":
        planner = FallRecoveryPlanner(thermal_aware=True)
        allow_recovery = True
        adaptive_load = False
    elif policy == "B4_ThermoRise":
        planner = FallRecoveryPlanner(thermal_aware=True)
        allow_recovery = True
        adaptive_load = True
    else:
        raise ValueError(policy)

    # 平衡状态
    x, v = 0.0, 0.0
    omega = 1.5
    half_width = 1.0
    progress = 0.0
    fallen = False
    failed = False
    recovery_left = 0
    recovering_mode = None
    # 恢复过程中记录负荷序列
    recovery_loads: List[float] = []
    recovery_idx = 0

    fall_events = 0
    recovery_success = 0
    recovery_times: List[float] = []
    thermal_violation_steps = 0
    peak_T = T_AMB
    energy = 0.0
    secondary_falls = 0

    for step in range(MAX_STEPS):
        if failed:
            break
        if not fallen:
            # 正常任务步
            if adaptive_load:
                hot = max(nd.T for nd in nodes)
                if hot > 50.0:
                    u = 0.80
                elif hot > 44.0:
                    u = 0.92
                else:
                    u = 1.05
            else:
                u = 1.05

            for nd in nodes:
                nd.step_thermal(u, DT)
                energy += nd.power(u) * DT
                if nd.T > T_MAX:
                    thermal_violation_steps += 1
                    failed = True
                    break
            if failed:
                break
            peak_T = max(peak_T, max(nd.T for nd in nodes))

            mean_eta = float(np.mean([nd.eta for nd in nodes]))
            # 低层平衡控制
            authority = 0.55 + 0.45 * mean_eta
            a = authority * (-2.2 * x - 1.6 * v)
            v += a * DT
            x += v * DT
            # 随机扰动导致跌倒
            if step > 20 and rng.rand() < 0.0028:
                shock = rng.choice([-1.0, 1.0]) * rng.uniform(2.2, 3.2)
                v += shock
                fall_events += 1
                cp = x + v / omega
                if abs(cp) > half_width:
                    fallen = True
                    if not allow_recovery:
                        failed = True
                        break
                    mode = planner.choose(nodes)
                    recovering_mode = mode
                    recovery_loads = mode_loads(mode)
                    recovery_idx = 0
                    recovery_left = len(recovery_loads)
                    recovery_times.append(len(recovery_loads) * DT)
            cp = x + v / omega
            if abs(cp) > half_width and not fallen:
                # 平衡失稳但尚未触发恢复：本步按跌倒处理
                fallen = True
                fall_events += 1
                if not allow_recovery:
                    failed = True
                    break
                mode = planner.choose(nodes)
                recovering_mode = mode
                recovery_loads = mode_loads(mode)
                recovery_idx = 0
                recovery_left = len(recovery_loads)
                recovery_times.append(len(recovery_loads) * DT)

            if not fallen and not failed:
                progress += (1.0 / TASK_STEPS) * (0.55 + 0.45 * mean_eta)
        else:
            # 恢复阶段
            u = recovery_loads[recovery_idx]
            recovery_idx += 1
            recovery_left -= 1
            for nd in nodes:
                nd.step_thermal(u, DT)
                energy += nd.power(u) * DT
                if nd.T > T_MAX:
                    thermal_violation_steps += 1
                    failed = True
                    break
            if failed:
                break
            peak_T = max(peak_T, max(nd.T for nd in nodes))
            if recovery_left <= 0:
                # 判定恢复是否成功
                mode = recovering_mode
                mean_T = float(np.mean([nd.T for nd in nodes]))
                mean_eta = float(np.mean([nd.eta for nd in nodes]))
                m = MODES[mode]
                cap = 0.55 + 0.45 * mean_eta
                if peak_T > T_MAX:
                    safety = 0.35
                elif peak_T > T_SOFT:
                    safety = 0.75
                else:
                    safety = 1.0
                p_succ = float(np.clip(m["base"] * cap * safety, 0.0, 0.99))
                if rng.rand() < p_succ:
                    recovery_success += 1
                    fallen = False
                    x, v = 0.0, 0.0
                    # 二次跌倒风险：热降额严重时
                    min_eta = float(np.min([nd.eta for nd in nodes]))
                    if min_eta < 0.45 and rng.rand() < 0.28:
                        secondary_falls += 1
                        fallen = True
                        mode2 = planner.choose(nodes)
                        recovering_mode = mode2
                        recovery_loads = mode_loads(mode2)
                        recovery_idx = 0
                        recovery_left = len(recovery_loads)
                        recovery_times.append(len(recovery_loads) * DT)
                else:
                    failed = True
                    break
            if step == MAX_STEPS - 1 and fallen:
                failed = True

    completed = (progress >= 1.0) and (not failed)
    return dict(
        completed=completed,
        progress=min(progress, 1.0),
        fall_events=fall_events,
        recovery_success=recovery_success,
        recovery_rate=(recovery_success / fall_events if fall_events else 0.0),
        thermal_violation_steps=thermal_violation_steps,
        peak_T=peak_T,
        energy=energy,
        recovery_times=recovery_times,
        secondary_falls=secondary_falls,
    )


def run_benchmark(seeds: int = 40) -> Dict[str, Dict[str, float]]:
    policies = ["B1_GeoFlex", "B2_ThermalUnaware", "B3_LowPower",
                "B5_NoProactiveCool", "B4_ThermoRise"]
    summary: Dict[str, Dict[str, float]] = {}
    for pol in policies:
        runs = [simulate_policy(pol, s) for s in range(seeds)]
        comp = np.mean([r["completed"] for r in runs])
        fall_events = np.sum([r["fall_events"] for r in runs])
        rec_succ = np.sum([r["recovery_success"] for r in runs])
        violations = np.mean([r["thermal_violation_steps"] > 0 for r in runs])
        peak_T = np.mean([r["peak_T"] for r in runs])
        energy = np.mean([r["energy"] for r in runs])
        rec_times = [t for r in runs for t in r["recovery_times"]]
        mean_rec_t = float(np.mean(rec_times)) if rec_times else 0.0
        sec_falls = np.sum([r["secondary_falls"] for r in runs])
        summary[pol] = dict(
            completion=float(comp),
            fall_events=int(fall_events),
            recovery_success=int(rec_succ),
            recovery_rate=float(rec_succ / fall_events) if fall_events else 0.0,
            thermal_violation_rate=float(violations),
            peak_T=float(peak_T),
            energy=float(energy),
            mean_recovery_time=mean_rec_t,
            secondary_falls=int(sec_falls),
        )
    return summary


if __name__ == "__main__":
    summary = run_benchmark(seeds=100)
    print("=" * 96)
    print("ThermoRise-GNN 仿真（100 seeds × 600 steps; 物理含 RC 热模型 + 跌倒/恢复）")
    print("=" * 96)
    header = f"{'policy':22s} {'完成率':>8s} {'跌倒':>6s} {'恢复率':>8s} {'热违例率':>8s} {'峰值T':>8s} {'能耗J':>9s} {'恢复时长':>8s} {'二次跌倒':>8s}"
    print(header)
    for pol, m in summary.items():
        print(f"{pol:22s} {m['completion']:8.3f} {m['fall_events']:6d} "
              f"{m['recovery_rate']:8.3f} {m['thermal_violation_rate']:8.3f} "
              f"{m['peak_T']:8.2f} {m['energy']:9.1f} "
              f"{m['mean_recovery_time']:8.2f} {m['secondary_falls']:8d}")

    # 热-姿耦合图注意力样例
    G = ThermoGraphBuilder(seed=3).build()
    # 注入一次恢复后的温升模式
    for i, nd in enumerate(G.nodes):
        nd.T = 45.0 + 4.0 * (i % 4)
    A = G.attention()
    print("\n[ThermoRise 热门控注意力]")
    ent = -np.sum(A * np.log(A + 1e-12), axis=1)
    print(f"  节点温度 = {[round(nd.T,1) for nd in G.nodes]}")
    print(f"  平均注意力熵 = {float(ent.mean()):.3f} (越低越局域化)")
    top_pairs = []
    for i in range(N_NODES):
        for j in range(i + 1, N_NODES):
            top_pairs.append((A[i, j], i, j))
    top_pairs.sort(reverse=True)
    print("  最强耦合边 top-3 = " + ", ".join(
        f"({i},{j}):{a:.3f}" for a, i, j in top_pairs[:3]))

    # 热预算规划样例
    planner = FallRecoveryPlanner(thermal_aware=True)
    for label, Ts in [("冷却态", 35.0), ("温热态", 58.0), ("高热态", 70.0)]:
        Gx = ThermoGraphBuilder(seed=1).build()
        for nd in Gx.nodes:
            nd.T = Ts
        preds = {name: planner._predict(Gx.nodes, name) for name in MODES}
        print(f"\n[规划样例: {label} T={Ts}C]")
        for name in MODES:
            p = preds[name]
            print(f"  {name:18s} p_hat={p['p_hat']:.3f} T_peak={p['T_peak']:.1f} "
                  f"feasible={p['feasible']}")
        print(f"  -> 选择: {planner.choose(Gx.nodes)}")
