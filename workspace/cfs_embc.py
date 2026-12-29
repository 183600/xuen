#!/usr/bin/env python3
"""CFS-EMBC: Cost-aware Force-Sensing Embodied Multi-modal Behavioral Controller.

本轮产物：把「力觉传感」视作有成本、有噪声、有漂移、可选档位的信息资源，
把「成本控制」视作与安全/成功率耦合的约束（预算约束 + 拉格朗日乘子 +
预算节奏），在块级自动机上做力觉模态选择与抓取力调节。

运行:
    PYTHONPATH=.pylibs python cfs_embc.py
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

# ==================== 1. 力觉传感模态与成本模型 ====================

@dataclass(frozen=True)
class ForceSensingMode:
    """力觉传感模态：成本、噪声、漂移、磨损、带宽。"""
    name: str
    cost_per_sec: float      # 传感/计算/带宽 单位时间成本
    noise_sd: float          # 单步负载观测噪声 (N)
    bias_drift: float        # 每块偏置随机游走标准差 (N)
    wear_per_sec: float      # 传感器/皮肤磨损成本率
    switch_cost: float       # 模态切换固定成本
    bandwidth: float         # 占用通信带宽 (相对值)


MODES: Dict[str, ForceSensingMode] = {
    "none": ForceSensingMode("none", 0.00, 0.80, 0.00, 0.00, 0.0, 0.00),
    "proprio": ForceSensingMode("proprio", 0.15, 0.30, 0.04, 0.01, 0.2, 0.05),
    "wrist_ft": ForceSensingMode("wrist_ft", 0.60, 0.10, 0.03, 0.02, 0.4, 0.15),
    "tactile": ForceSensingMode("tactile", 1.10, 0.06, 0.02, 0.08, 0.6, 0.25),
    "fused": ForceSensingMode("fused", 1.60, 0.035, 0.015, 0.10, 0.8, 0.40),
}


@dataclass
class Material:
    """承袭前轮：材料/部件，增加力觉/磨损相关成本参数。"""
    name: str
    kind: str
    energy: float
    risk: float
    fto: bool
    applies_to: set
    switch_cost: Dict[str, float] = field(default_factory=dict)
    grip_efficiency: float = 1.0      # 相同抓取力下的能耗系数
    wear_coeff: float = 1.0           # 磨损系数
    force_tolerance: float = 1.0      # 力控精度容忍度 (越大越不挑传感器)

    def switch_cost_to(self, other: "Material") -> float:
        return self.switch_cost.get(other.name, 0.5)


@dataclass
class ForceChunk:
    """带力觉需求的块（承袭动作分块/里程碑块）。"""
    name: str
    chunk_type: str
    duration: float
    load_mean: float
    load_amp: float
    load_noise: float
    fragile: float          # 0..1 易碎度
    reward_weight: float = 1.0


def default_chunks() -> List[ForceChunk]:
    return [
        ForceChunk("approach_0", "approach", 0.6, 2.0, 0.2, 0.10, 0.00),
        ForceChunk("grasp_1", "grasp", 0.5, 4.0, 0.3, 0.12, 0.45),
        ForceChunk("carry_2", "carry", 1.5, 6.0, 0.6, 0.20, 0.70),
        ForceChunk("place_3", "place", 0.8, 3.0, 0.3, 0.12, 0.40),
        ForceChunk("handoff_4", "handoff", 1.0, 4.5, 0.4, 0.15, 0.75),
        ForceChunk("release_5", "release", 0.4, 0.5, 0.1, 0.05, 0.10),
    ]


def default_materials() -> Dict[str, Material]:
    return {
        "soft_gripper": Material(
            "soft_gripper", "gripper", energy=0.40, risk=0.20, fto=True,
            applies_to={"grasp", "handoff", "place", "any"},
            switch_cost={"hard_gripper": 0.8, "tactile_skin": 0.6},
            grip_efficiency=1.05, wear_coeff=0.8, force_tolerance=1.1),
        "hard_gripper": Material(
            "hard_gripper", "gripper", energy=0.55, risk=0.35, fto=True,
            applies_to={"grasp", "carry", "place", "any"},
            switch_cost={"soft_gripper": 0.8, "tactile_skin": 0.5},
            grip_efficiency=0.90, wear_coeff=1.2, force_tolerance=1.0),
        "tactile_skin": Material(
            "tactile_skin", "force_sensor", energy=0.30, risk=0.15, fto=True,
            applies_to={"grasp", "handoff", "any"},
            switch_cost={"soft_gripper": 0.6, "hard_gripper": 0.5},
            grip_efficiency=1.00, wear_coeff=1.5, force_tolerance=1.4),
        "magnetic_gripper": Material(
            "magnetic_gripper", "gripper", energy=0.30, risk=0.30, fto=False,
            applies_to={"carry", "place"},
            grip_efficiency=0.85, wear_coeff=1.0, force_tolerance=0.9),
    }


# ==================== 2. 力觉-滑移-损伤物理模型 ====================

MU = 0.60                # 名义摩擦系数
GRIP_DAMAGE_BASE = 26.0  # 夹持力损伤基线 (N)
K_ENERGY = 0.012         # 能耗系数 (cost per N^2*s)
K_DAMAGE = 4.0           # 损伤惩罚系数
K_SLIP = 25.0            # 滑移惩罚 (远高于传感成本)
K_WEAR = 0.05
SLIP_FAIL_COUNT = 1      # 一块滑移一次即失败


def damage_threshold(material: Material, fragile: float) -> float:
    return (GRIP_DAMAGE_BASE - 12.0 * fragile) * material.force_tolerance


def effective_friction(material: Material, fragile: float) -> float:
    return MU * (1.05 - 0.15 * fragile)


@dataclass
class ChunkOutcome:
    chunk: str
    mode: str
    material: str
    success: bool
    slip: bool
    slip_events: int
    damage: float
    cost: float
    cost_breakdown: Dict[str, float]
    force_trace: List[float] = field(default_factory=list)
    load_trace: List[float] = field(default_factory=list)


class ForceSensingSimulator:
    """单块力觉闭环仿真：观测->夹持力规划->物理滑移/损伤/成本累计。"""

    def __init__(self, rng: random.Random, dt: float = 0.05):
        self.rng = rng
        self.dt = dt

    def run_chunk(self, chunk: ForceChunk, material: Material,
                  mode: ForceSensingMode, g_cap: float,
                  z_margin: float = 1.28,
                  drift_bias: float = 0.0,
                  sensor_k: float = 1.0,
                  trial_slip_penalty: bool = True) -> ChunkOutcome:
        n_steps = max(1, int(round(chunk.duration / self.dt)))
        mu = effective_friction(material, chunk.fragile)
        f_dmg = damage_threshold(material, chunk.fragile)
        # 观测不确定性：传感器噪声 + 漂移 + 负载波动
        sigma_eff = math.sqrt(
            (mode.noise_sd * sensor_k) ** 2
            + (drift_bias * 1.5) ** 2
            + (0.5 * chunk.load_noise) ** 2
            + (0.08 * chunk.load_amp) ** 2
        )
        # 夹持力规划：均值 + 风险分位边际，再受执行器/材料上限截断
        g_plan = (chunk.load_mean + z_margin * sigma_eff) / mu
        g_plan = min(g_plan, g_cap)
        g_plan = max(g_plan, 0.5)
        # 材料能效调制目标夹持力（低效材料需要更大夹持力）
        g_plan_eff = g_plan / max(0.5, material.grip_efficiency)

        g_actual = g_plan_eff
        damage = 0.0
        slip_events = 0
        cost = 0.0
        breakdown = {"sensing": 0.0, "energy": 0.0, "wear": 0.0,
                     "damage": 0.0, "slip": 0.0, "switch": 0.0,
                     "retry": 0.0}
        force_trace: List[float] = []
        load_trace: List[float] = []

        for step in range(n_steps):
            t = step * self.dt
            phase = self.rng.uniform(0, 2 * math.pi)
            # 真实外载：周期扰动 + 近端噪声 + 偶发冲击
            load = chunk.load_mean + chunk.load_amp * math.sin(2 * math.pi * 1.7 * t + phase)
            load += self.rng.gauss(0.0, chunk.load_noise)
            if self.rng.random() < 0.03:
                load += 2.0 * chunk.load_noise + 0.4 * chunk.load_amp
            load = max(0.0, load)

            # 观测（偏置 + 噪声），控制器按 EMA 估计
            y = load + drift_bias + self.rng.gauss(0.0, mode.noise_sd * sensor_k)
            f_hat = 0.7 * chunk.load_mean + 0.3 * y
            g_cmd = (max(0.0, f_hat) + z_margin * sigma_eff) / mu
            g_cmd = min(max(g_cmd, 0.5), g_cap) / max(0.5, material.grip_efficiency)
            # 执行器一阶跟踪 + 微噪声
            alpha = 0.55
            g_actual = (1 - alpha) * g_actual + alpha * g_cmd
            g_actual = max(0.0, g_actual + self.rng.gauss(0.0, 0.05))

            force_trace.append(g_actual)
            load_trace.append(load)

            # 物理：滑移与损伤
            if g_actual * mu < load:
                slip_events += 1
            excess = g_actual - f_dmg
            if excess > 0:
                damage += chunk.fragile * excess * self.dt

            breakdown["sensing"] += mode.cost_per_sec * self.dt
            breakdown["energy"] += (material.energy * 0.15
                                    + K_ENERGY * material.grip_efficiency
                                    * g_actual * g_actual) * self.dt
            breakdown["wear"] += (K_WEAR * material.wear_coeff
                                  + mode.wear_per_sec) * self.dt

        breakdown["damage"] = K_DAMAGE * damage
        slip = slip_events > 0
        breakdown["slip"] = K_SLIP if (slip and trial_slip_penalty) else 0.0
        cost = sum(breakdown.values())
        success = (not slip) and damage < 2.0
        return ChunkOutcome(chunk.name, mode.name, material.name, success,
                            slip, slip_events, damage, cost, breakdown,
                            force_trace, load_trace)


# ==================== 3. 成本感知力觉模态选择（VoI vs 成本） ====================

@dataclass
class CostBudget:
    total: float
    spent: float = 0.0

    @property
    def remaining(self) -> float:
        return max(0.0, self.total - self.spent)

    def charge(self, amount: float) -> None:
        self.spent += amount


class ForceModeSelector:
    """基于预测成本的传感器模态选择：期望风险成本 + 传感成本的最小化。

    同时支持拉格朗日成本乘子 lambda_cost 与切换成本、预算节奏。
    """

    def __init__(self, modes: Dict[str, ForceSensingMode],
                 lambda_cost: float = 1.0,
                 z_margin: float = 1.28):
        self.modes = modes
        self.lambda_cost = lambda_cost
        self.z_margin = z_margin
        self.last_mode: Optional[str] = None
        self.records: List[Dict[str, float]] = []

    def predict_chunk_cost(self, chunk: ForceChunk, material: Material,
                           mode: ForceSensingMode, g_cap: float,
                           drift_bound: float, speed_weight: float) -> float:
        mu = effective_friction(material, chunk.fragile)
        sigma = math.sqrt((mode.noise_sd * speed_weight) ** 2
                          + (drift_bound * 1.5) ** 2
                          + (0.5 * chunk.load_noise) ** 2
                          + (0.08 * chunk.load_amp) ** 2)
        g_req = (chunk.load_mean + self.z_margin * sigma) / mu
        g_req = min(g_req, g_cap) / max(0.5, material.grip_efficiency)
        f_dmg = damage_threshold(material, chunk.fragile)
        # 预测滑移风险
        if g_req * mu < chunk.load_mean:
            p_slip = 1.0
        else:
            z = (g_req * mu - chunk.load_mean) / max(1e-6, sigma)
            p_slip = 0.5 * math.erfc(z / math.sqrt(2.0))
        exp_damage = max(0.0, g_req - f_dmg) * chunk.fragile * chunk.duration
        exp_energy = (material.energy * 0.15
                      + K_ENERGY * material.grip_efficiency * g_req * g_req) * chunk.duration
        exp_sensing = (mode.cost_per_sec + mode.wear_per_sec) * chunk.duration
        exp_switch = (mode.switch_cost if (self.last_mode
                      and self.last_mode != mode.name) else 0.0)
        return (self.lambda_cost * (exp_sensing + exp_switch + exp_energy)
                + K_DAMAGE * exp_damage + K_SLIP * p_slip)

    def select(self, chunk: ForceChunk, material: Material, g_cap: float,
               drift_bound: float, budget: Optional[CostBudget] = None,
               speed_weight: float = 1.0,
               remaining_time: float = 1.0,
               force_low_cost: bool = False) -> Tuple[str, Dict[str, float]]:
        scored: Dict[str, float] = {}
        for name, mode in self.modes.items():
            if force_low_cost and mode.cost_per_sec > 0.20:
                continue
            scored[name] = self.predict_chunk_cost(
                chunk, material, mode, g_cap, drift_bound, speed_weight)
        # 预算节奏：若剩余预算不足以支撑当前最优模态，提高成本权重
        if budget is not None and budget.remaining < 0.05:
            scored = {n: s + 50.0 * self.modes[n].cost_per_sec
                      for n, s in scored.items()}
        best = min(scored, key=lambda n: scored[n])
        self.last_mode = best
        self.records.append({"chunk": chunk.name, "mode": best,
                             "pred_cost": scored[best]})
        return best, scored


# ==================== 4. 成本感知材料选型（融合力觉/磨损） ====================

class CostAwareMaterialSelector:
    def __init__(self, materials: Dict[str, Material],
                 lambda_cost: float = 1.0):
        self.materials = materials
        self.lambda_cost = lambda_cost
        self.last: Optional[Material] = None

    def select(self, chunk: ForceChunk, mode: ForceSensingMode,
               force_sense_bool: bool = True) -> Optional[Material]:
        cands = []
        for m in self.materials.values():
            if not m.fto:
                continue
            if chunk.chunk_type not in m.applies_to and "any" not in m.applies_to:
                continue
            sw = self.last.switch_cost_to(m) if self.last else 0.0
            # 力觉模态与材料耦合：触觉皮肤降低磨损/提高精度容忍
            synergy = 0.0
            if mode.name in ("tactile", "fused") and m.kind == "force_sensor":
                synergy = -0.25
            cost = (self.lambda_cost * (m.energy + sw * 0.5 + m.wear_coeff * 0.05)
                    + 0.5 * m.risk + synergy)
            cands.append((cost, m))
        if not cands:
            return None
        cands.sort(key=lambda x: x[0])
        self.last = cands[0][1]
        return cands[0][1]


# ==================== 5. 预算节奏与拉格朗日对偶 ====================

class BudgetController:
    """预算约束下的成本控制：拉格朗日乘子投影梯度 + 剩余预算节奏。"""

    def __init__(self, budget: CostBudget, eta: float = 0.35,
                 lambda_init: float = 1.0, lambda_max: float = 4.0):
        self.budget = budget
        self.eta = eta
        self.lambda_cost = lambda_init
        self.lambda_max = lambda_max
        self.lambda_history: List[float] = [lambda_init]

    def update(self, chunk_cost: float, n_remaining: int,
               planned_total: float) -> float:
        if n_remaining <= 0:
            target = self.budget.total
        else:
            # 目标：剩余块按比例使用剩余预算
            target = self.budget.spent + (self.budget.total - self.budget.spent)
        violation = (self.budget.spent + chunk_cost * 0.0) - target
        # 用累计超支/预算比例做对偶上升
        ratio = self.budget.spent / max(1e-6, self.budget.total)
        progress = 1.0 / max(1, n_remaining + 1)
        error = ratio - progress
        self.lambda_cost = min(self.lambda_max,
                               max(0.2, self.lambda_cost + self.eta * error))
        self.lambda_history.append(self.lambda_cost)
        return self.lambda_cost


# ==================== 6. 漂移与校准成本控制 ====================

class DriftManager:
    """力传感器偏置漂移：跟踪漂移上界，超阈值才付费校准。"""

    def __init__(self, threshold: float = 0.18,
                 calib_cost: float = 0.35):
        self.threshold = threshold
        self.calib_cost = calib_cost
        self.bias = 0.0
        self.bound = 0.0
        self.calibrations = 0
        self.calib_cost_paid = 0.0

    def step(self, mode: ForceSensingMode, rng: random.Random) -> float:
        if mode.bias_drift > 0:
            self.bias += rng.gauss(0.0, mode.bias_drift)
            self.bound = min(0.5, self.bound + mode.bias_drift)
        self.bound += abs(self.bias) * 0.0  # 上界按累计漂移估计
        return self.bias

    def maybe_calibrate(self, rng: random.Random,
                        cost_sensitive: bool = True) -> float:
        if self.bound > self.threshold:
            paid = self.calib_cost
            self.bias = 0.0
            self.bound = 0.0
            self.calibrations += 1
            self.calib_cost_paid += paid
            return paid
        return 0.0


# ==================== 7. 集成控制器 ====================

@dataclass
class EpisodeResult:
    variant: str
    success: bool
    n_chunks_passed: int
    total_cost: float
    breakdown: Dict[str, float]
    modality_used: List[str]
    material_used: List[str]
    damage_total: float
    budget_violation: bool


class CFSEMBCController:
    """成本感知-力觉传感-块级控制器（融合前轮分块/选材/延迟约束）。"""

    def __init__(self, budget_total: float = 5.5,
                 z_margin: float = 1.28,
                 cost_aware: bool = True,
                 adaptive_mode: bool = True,
                 drift_aware: bool = True,
                 material_aware: bool = True):
        self.materials = default_materials()
        self.modes = MODES
        self.budget = CostBudget(budget_total)
        self.budget_ctrl = BudgetController(self.budget)
        self.z_margin = z_margin
        self.cost_aware = cost_aware
        self.adaptive_mode = adaptive_mode
        self.drift_aware = drift_aware
        self.material_aware = material_aware
        self.mat_selector = CostAwareMaterialSelector(self.materials)
        self.drift = DriftManager()
        self.mode_selector = ForceModeSelector(self.modes, z_margin=z_margin)
        self.sim = ForceSensingSimulator(random.Random(0))
        self.g_cap = 22.0

    def run_episode(self, variant: str, seed: int,
                    fixed_mode: Optional[str] = None,
                    fixed_material: Optional[str] = None,
                    chunks: Optional[List[ForceChunk]] = None) -> EpisodeResult:
        rng = random.Random(seed)
        self.sim = ForceSensingSimulator(rng)
        self.budget = CostBudget(self.budget.total)
        self.budget_ctrl = BudgetController(self.budget)
        self.drift = DriftManager()
        self.mat_selector = CostAwareMaterialSelector(self.materials)
        self.mode_selector = ForceModeSelector(self.modes,
                                               z_margin=self.z_margin)
        chunks = chunks or default_chunks()

        total_cost = 0.0
        breakdown = {k: 0.0 for k in
                     ("sensing", "energy", "wear", "damage", "slip",
                      "switch", "retry", "calib", "material_switch")}
        modality_used: List[str] = []
        material_used: List[str] = []
        passed = 0
        damage_total = 0.0
        episode_ok = True
        last_mode = None
        last_material = None

        for idx, chunk in enumerate(chunks):
            # ---- 选材（延迟/力觉感知） ----
            if fixed_material is not None:
                mat = self.materials[fixed_material]
            else:
                mat = self.mat_selector.select(
                    chunk,
                    self.modes[fixed_mode] if fixed_mode else MODES["wrist_ft"])
            if mat is None:
                mat = self.materials["soft_gripper"]
            if last_material is not None and last_material.name != mat.name:
                ms = last_material.switch_cost_to(mat)
                breakdown["material_switch"] += ms
                total_cost += ms
            last_material = mat
            material_used.append(mat.name)

            # ---- 选力觉模态 ----
            remaining_time = sum(c.duration for c in chunks[idx:])
            if fixed_mode is not None:
                mode = self.modes[fixed_mode]
            elif not self.adaptive_mode:
                mode = self.modes["wrist_ft"]
            else:
                # 用当前 lambda_cost 同步选择器
                self.mode_selector.lambda_cost = (
                    self.budget_ctrl.lambda_cost if self.cost_aware else 1.0)
                # 按预算节奏限制高档传感
                budget_link = self.budget if self.cost_aware else None
                mname, _ = self.mode_selector.select(
                    chunk, mat, self.g_cap, self.drift.bound,
                    budget=budget_link,
                    speed_weight=1.0 if self.drift_aware else 1.3)
                mode = self.modes[mname]
            if last_mode is not None and last_mode.name != mode.name:
                breakdown["switch"] += mode.switch_cost
                total_cost += mode.switch_cost
            last_mode = mode
            modality_used.append(mode.name)

            # ---- 漂移与校准 ----
            drift_paid = 0.0
            if self.drift_aware:
                self.drift.step(mode, rng)
                drift_paid = self.drift.maybe_calibrate(rng)
                breakdown["calib"] += drift_paid
                total_cost += drift_paid

            bias_used = self.drift.bias if self.drift_aware else 0.0
            drift_bound = self.drift.bound if self.drift_aware else 0.0

            # ---- 执行块 ----
            outcome = self.sim.run_chunk(
                chunk, mat, mode, self.g_cap,
                z_margin=self.z_margin, drift_bias=bias_used)
            ok = outcome.success
            # 滑移重试一次（成本控制：重试只重跑当前块）
            if not ok and outcome.slip:
                retry_cost = 2.0 + chunk.duration * mode.cost_per_sec
                breakdown["retry"] += retry_cost
                total_cost += retry_cost
                outcome = self.sim.run_chunk(
                    chunk, mat, mode, self.g_cap,
                    z_margin=self.z_margin * 1.1, drift_bias=bias_used)
                ok = outcome.success

            for k, v in outcome.cost_breakdown.items():
                breakdown[k] += v
            total_cost += outcome.cost
            damage_total += outcome.damage
            self.budget.charge(outcome.cost + (drift_paid if self.drift_aware else 0.0))

            if ok:
                passed += 1
            else:
                episode_ok = False
                break

            # ---- 成本对偶更新 ----
            if self.cost_aware:
                self.budget_ctrl.update(total_cost, len(chunks) - idx - 1,
                                        total_cost)

        violation = self.budget.spent > self.budget.total * 1.05
        return EpisodeResult(variant, episode_ok, passed, total_cost,
                             breakdown, modality_used, material_used,
                             damage_total, violation)


# ==================== 8. 对比实验 ====================

VARIANTS = {
    "B1_fixed_wrist": dict(fixed_mode="wrist_ft"),
    "B2_fixed_none": dict(fixed_mode="none"),
    "B3_fixed_tactile": dict(fixed_mode="tactile"),
    "B4_adaptive_unaware": dict(cost_aware=False, adaptive_mode=True),
    "B5_CFS_full": dict(cost_aware=True, adaptive_mode=True),
    "B6_CFS_no_drift": dict(cost_aware=True, adaptive_mode=True,
                            drift_aware=False),
}


def run_experiment(seeds: int = 20) -> Dict[str, Dict[str, float]]:
    summary: Dict[str, Dict[str, float]] = {}
    for name, kw in VARIANTS.items():
        succ = 0
        costs: List[float] = []
        sensing: List[float] = []
        energy: List[float] = []
        damage: List[float] = []
        violations = 0
        mode_hist: Dict[str, int] = {}
        mat_hist: Dict[str, int] = {}
        chunk_pass = 0
        for s in range(seeds):
            ctrl = CFSEMBCController(budget_total=5.5)
            res = ctrl.run_episode(name, seed=s, **kw)
            succ += int(res.success)
            costs.append(res.total_cost)
            sensing.append(res.breakdown["sensing"] + res.breakdown["wear"]
                           + res.breakdown["calib"])
            energy.append(res.breakdown["energy"])
            damage.append(res.damage_total)
            violations += int(res.budget_violation)
            chunk_pass += res.n_chunks_passed
            for m in res.modality_used:
                mode_hist[m] = mode_hist.get(m, 0) + 1
            for m in res.material_used:
                mat_hist[m] = mat_hist.get(m, 0) + 1
        n = seeds
        summary[name] = {
            "success_rate": succ / n,
            "avg_cost": sum(costs) / n,
            "avg_sensing_cost": sum(sensing) / n,
            "avg_energy_cost": sum(energy) / n,
            "avg_damage": sum(damage) / n,
            "budget_violation_rate": violations / n,
            "avg_chunks_passed": chunk_pass / n,
            "modes": mode_hist,
            "materials": mat_hist,
        }
    return summary


# ==================== 9. 消融实验 ====================

def run_ablation(seeds: int = 10) -> Dict[str, Dict[str, float]]:
    configs = {
        "A1_no_adaptive_mode": dict(cost_aware=True, adaptive_mode=False),
        "A2_no_cost_aware": dict(cost_aware=False, adaptive_mode=True),
        "A3_no_drift_manager": dict(cost_aware=True, adaptive_mode=True,
                                    drift_aware=False),
        "A4_no_material_force": dict(cost_aware=True, adaptive_mode=True,
                                     material_aware=False),
        "A5_full_CFS": dict(cost_aware=True, adaptive_mode=True),
    }
    out: Dict[str, Dict[str, float]] = {}
    for name, kw in configs.items():
        total_cost = 0.0
        succ = 0
        for s in range(seeds):
            ctrl = CFSEMBCController(budget_total=5.5)
            res = ctrl.run_episode(name, seed=100 + s, **kw)
            total_cost += res.total_cost
            succ += int(res.success)
        out[name] = {"success_rate": succ / seeds,
                     "avg_cost": total_cost / seeds}
    return out


# ==================== 10. 主程序与自检输出 ====================

def main() -> None:
    print("=" * 76)
    print("CFS-EMBC 对比实验（20 seeds，预算 5.5 成本单位）")
    print("=" * 76)
    summary = run_experiment(seeds=20)
    print(f"{'variant':<24s} {'succ':>5s} {'cost':>7s} {'sense':>7s} "
          f"{'energy':>7s} {'dmg':>6s} {'viol':>5s}  modes")
    for name, s in summary.items():
        modes = ",".join(f"{k}:{v}" for k, v in sorted(s["modes"].items()))
        print(f"{name:<24s} {s['success_rate']:5.2f} {s['avg_cost']:7.3f} "
              f"{s['avg_sensing_cost']:7.3f} {s['avg_energy_cost']:7.3f} "
              f"{s['avg_damage']:6.3f} {s['budget_violation_rate']:5.2f}  {modes}")

    print("\n" + "=" * 76)
    print("消融实验（10 seeds）")
    print("=" * 76)
    abl = run_ablation(seeds=10)
    for name, s in abl.items():
        print(f"{name:<26s} success={s['success_rate']:.2f} "
              f"avg_cost={s['avg_cost']:.3f}")

    print("\n" + "=" * 76)
    print("单回合轨迹自检（B5_CFS_full, seed=0）")
    print("=" * 76)
    ctrl = CFSEMBCController(budget_total=5.5)
    res = ctrl.run_episode("B5_CFS_full", seed=0, **VARIANTS["B5_CFS_full"])
    print(f"success={res.success} passed={res.n_chunks_passed} "
          f"total_cost={res.total_cost:.3f} damage={res.damage_total:.3f} "
          f"violation={res.budget_violation}")
    print("modalities:", res.modality_used)
    print("materials :", res.material_used)
    print("breakdown :", {k: round(v, 3) for k, v in res.breakdown.items()})
    print("=" * 76)


if __name__ == "__main__":
    main()
