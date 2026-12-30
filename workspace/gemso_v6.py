#!/usr/bin/env python3
"""GEMSO-SC：通用机器人形态-结构优化 + 共享控制可靠性

承接第 5 轮 SC-GAM-CCG（共享控制水平线 / 全局姿态记忆 / 协同成本引导），
引入本轮灵感词「通用机器人」「结构优化」：
  - 通用机器人：模块化机身 + 跨任务/跨形态技能复用（skill bank）
  - 结构优化：SIMP 幂律刚度 + 可靠性约束下的投影梯度密度优化
  - 可靠性共享：沿用 SCT 几何平均水平线，隔离低可靠模块
  - 姿态连续：重构前后用 GAM 滑窗融合保持位姿连续
零第三方依赖，运行 `python gemso_v6.py`。
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

R_TARGET = 0.85
ISOLATION_TOL = 0.05
P_SIMP = 3.0
X_MIN, X_MAX = 0.20, 1.60
P_REL, P_DEFL, P_MASS = 200.0, 100.0, 50.0
FULL_ITERS = 60
WARM_ITERS = 10


# ==================== 1. 模块化通用机身（结构单元）====================

@dataclass
class StructuralModule:
    module_id: str
    base_mass: float
    base_stiffness: float
    base_reliability: float


def _module_reliability(m: StructuralModule, x: float) -> float:
    """密度 x 下的模块可靠度：r(x) = 1 - (1-r0)/x，截断到 (0.01, 0.999)。"""
    x = max(X_MIN, x)
    r = 1.0 - (1.0 - m.base_reliability) / x
    return min(0.999, max(0.01, r))


def _module_reliability_grad(m: StructuralModule, x: float) -> float:
    x = max(X_MIN, x)
    return (1.0 - m.base_reliability) / (x * x)


class ModularRobot:
    """可重构串联机械臂：模块密度 x_i 决定质量/刚度/可靠度。"""

    MODULES = [
        StructuralModule("M0", 1.0, 1.0, 0.985),
        StructuralModule("M1", 1.0, 1.0, 0.975),
        StructuralModule("M2", 1.0, 1.0, 0.990),
        StructuralModule("M3", 1.0, 1.0, 0.968),
        StructuralModule("M4", 1.0, 1.0, 0.980),
        StructuralModule("M5", 1.0, 1.0, 0.700),  # 历史低可靠模块
    ]

    def __init__(self, modules: Optional[List[StructuralModule]] = None):
        self.modules = list(modules or self.MODULES)
        self.x: Dict[str, float] = {m.module_id: 1.0 for m in self.modules}
        self.active: Dict[str, bool] = {m.module_id: True for m in self.modules}
        self.global_threshold = R_TARGET

    # ---- 共享控制水平线（SCT）----
    def update_shared_threshold(self) -> float:
        rels = [_module_reliability(m, 1.0) for m in self.modules]
        self.global_threshold = math.exp(
            sum(math.log(max(1e-9, r)) for r in rels) / len(rels)
        )
        cut = self.global_threshold - ISOLATION_TOL
        for m in self.modules:
            r0 = _module_reliability(m, 1.0)
            self.active[m.module_id] = r0 >= cut
        return self.global_threshold

    def isolated_ids(self) -> List[str]:
        return [m.module_id for m in self.modules if not self.active[m.module_id]]

    def active_modules(self) -> List[StructuralModule]:
        return [m for m in self.modules if self.active[m.module_id]]

    # ---- 结构响应 ----
    def compliance(self, x: Optional[Dict[str, float]] = None) -> float:
        x = x if x is not None else self.x
        c = 0.0
        for m in self.active_modules():
            xi = max(X_MIN, x[m.module_id])
            c += 1.0 / (m.base_stiffness * xi ** P_SIMP)
        return c

    def mass(self, x: Optional[Dict[str, float]] = None) -> float:
        x = x if x is not None else self.x
        return sum(m.base_mass * x[m.module_id] for m in self.active_modules())

    def reliability(self, x: Optional[Dict[str, float]] = None) -> float:
        x = x if x is not None else self.x
        R = 1.0
        for m in self.active_modules():
            R *= _module_reliability(m, x[m.module_id])
        return R

    def measure(self, task: "Task", x: Optional[Dict[str, float]] = None) -> Dict[str, float]:
        x = x if x is not None else self.x
        delta = task.load * self.compliance(x)
        return {
            "mass": self.mass(x),
            "deflection": delta,
            "deflection_ratio": delta / task.deflection_limit,
            "reliability": self.reliability(x),
        }


# ==================== 2. 任务与结构优化（GEMSO 核心）====================

@dataclass
class Task:
    task_id: str
    category: str
    load: float
    deflection_limit: float
    duration: float
    weight_mass: float = 0.40
    weight_deflection: float = 1.00
    weight_reliability: float = 4.00
    mass_budget: float = 7.0


@dataclass
class OptResult:
    x: Dict[str, float]
    objective: float
    iterations: int
    feasible: bool
    metrics: Dict[str, float]


def _objective_and_grad(robot: ModularRobot, task: Task,
                        x: Dict[str, float]) -> Tuple[float, Dict[str, float], Dict[str, float]]:
    mods = robot.active_modules()
    delta = task.load * robot.compliance(x)
    ratio = delta / task.deflection_limit
    R = robot.reliability(x)
    mass = robot.mass(x)

    J = (task.weight_mass * mass
         + task.weight_deflection * ratio
         + task.weight_reliability * (1.0 - R))

    grad: Dict[str, float] = {}
    for m in mods:
        xi = max(X_MIN, x[m.module_id])
        # d(delta)/dx_i
        ddelta = -P_SIMP * task.load / (m.base_stiffness * xi ** (P_SIMP + 1.0))
        ddelta_dx = ddelta
        # dR/dx_i = R * r_i'(x_i) / r_i(x_i)
        ri = _module_reliability(m, xi)
        dR = R * _module_reliability_grad(m, xi) / max(1e-9, ri)
        g = (task.weight_mass * m.base_mass
             + task.weight_deflection * ddelta_dx / task.deflection_limit
             - task.weight_reliability * dR)

        rel_gap = max(0.0, R_TARGET - R)
        if rel_gap > 0.0:
            J += P_REL * rel_gap
            g += P_REL * (-dR)

        if ratio > 1.0:
            J += P_DEFL * (ratio - 1.0)
            g += P_DEFL * (ddelta_dx / task.deflection_limit)

        mass_gap = max(0.0, mass - task.mass_budget)
        if mass_gap > 0.0:
            J += P_MASS * mass_gap
            g += P_MASS * m.base_mass

        grad[m.module_id] = g

    info = {"R": R, "mass": mass, "deflection_ratio": ratio, "delta": delta}
    return J, grad, info


def optimize_structure(robot: ModularRobot, task: Task,
                       x_init: Optional[Dict[str, float]] = None,
                       max_iters: int = FULL_ITERS,
                       lr: float = 0.12) -> OptResult:
    """可靠性/挠度/质量约束下的投影梯度结构优化（带回溯线搜索）。"""
    x = {m.module_id: 1.0 for m in robot.modules}
    if x_init:
        for k, v in x_init.items():
            if k in x:
                x[k] = min(X_MAX, max(X_MIN, v))
    active_ids = [m.module_id for m in robot.active_modules()]
    if not active_ids:
        return OptResult(x, float("inf"), 0, False, {"R": 0.0, "mass": 0.0,
                                                    "deflection_ratio": float("inf")})

    J, grad, info = _objective_and_grad(robot, task, x)
    iters = 0
    for it in range(max_iters):
        iters = it + 1
        gmax = max((abs(grad[i]) for i in active_ids), default=0.0)
        if gmax < 1e-9:
            break
        direction = {i: -grad[i] / gmax for i in active_ids}
        step = lr * (1.0 - 0.5 * it / max_iters)
        accepted = False
        for _ in range(8):
            x_new = dict(x)
            for i in active_ids:
                x_new[i] = min(X_MAX, max(X_MIN, x[i] + step * direction[i]))
            J_new, grad_new, info_new = _objective_and_grad(robot, task, x_new)
            if J_new < J - 1e-12:
                x, J, grad, info = x_new, J_new, grad_new, info_new
                accepted = True
                break
            step *= 0.5
        if not accepted:
            break

    feasible = (info["R"] >= R_TARGET - 1e-9
                and info["deflection_ratio"] <= 1.0 + 1e-6
                and info["mass"] <= task.mass_budget + 1e-6)
    return OptResult(x, J, iters, feasible, info)


# ==================== 3. 通用机器人技能库（跨形态迁移）====================

@dataclass
class SkillEntry:
    signature: Tuple[float, float, float]
    x: Dict[str, float]
    category: str


class GeneralistSkillBank:
    """结构-技能库：新任务由最近形态热启动，减少重优化成本。"""

    def __init__(self, threshold: float = 0.55):
        self.entries: List[SkillEntry] = []
        self.threshold = threshold
        self.reuse_hits = 0
        self.total_queries = 0

    @staticmethod
    def _signature(task: Task) -> Tuple[float, float, float]:
        return (task.load, task.deflection_limit, task.duration)

    def query(self, task: Task) -> Optional[Tuple[Dict[str, float], float]]:
        self.total_queries += 1
        if not self.entries:
            return None
        sig = self._signature(task)
        best, best_d = None, float("inf")
        for e in self.entries:
            s = e.signature
            d = math.sqrt(
                ((sig[0] - s[0]) / max(0.1, s[0])) ** 2
                + ((sig[1] - s[1]) / max(0.1, s[1])) ** 2
                + ((sig[2] - s[2]) / max(0.1, s[2])) ** 2
            )
            if d < best_d:
                best_d, best = d, e
        if best is not None and best_d <= self.threshold:
            self.reuse_hits += 1
            return dict(best.x), best_d
        return None

    def add(self, task: Task, x: Dict[str, float]) -> None:
        self.entries.append(SkillEntry(self._signature(task), dict(x), task.category))


# ==================== 4. 姿态记忆连续性（GAM 简化版）====================

@dataclass
class PoseMemory:
    mem_id: str
    start_t: int
    end_t: int
    pose: Dict[str, float]
    confidence: float


class PoseMemoryStore:
    def __init__(self, sigma: float = 2.0):
        self.sigma = sigma
        self.memories: List[PoseMemory] = []

    def record(self, t: int, pose: Dict[str, float], conf: float) -> PoseMemory:
        mem = PoseMemory(f"m{t}", t, t, dict(pose), conf)
        self.memories.append(mem)
        return mem

    def fuse(self, t: int, pose: Dict[str, float], conf: float) -> Dict[str, Any]:
        if not self.memories:
            self.record(t, pose, conf)
            return {"pose": pose, "confidence": conf, "alpha": 1.0}
        weights, weighted = [], []
        for m in self.memories:
            d = min(abs(t - m.start_t), abs(t - m.end_t))
            w = math.exp(-d / self.sigma) * m.confidence
            if w > 1e-6:
                weights.append(w)
                weighted.append((w, m.pose))
        if not weights:
            self.record(t, pose, conf)
            return {"pose": pose, "confidence": conf, "alpha": 1.0}
        wsum = sum(weights)
        fused = {k: sum(w * p[k] for w, p in weighted) / wsum for k in pose}
        fused["p0"] = 0.5 * fused.get("p0", pose.get("p0", 0.0)) + 0.5 * pose.get("p0", 0.0)
        return {"pose": fused, "confidence": min(1.0, conf + 0.5 * (wsum / len(weights))),
                "alpha": 1.0 / len(weights)}


# ==================== 5. 仿真与对照实验 =====================

def make_tasks(seed: int) -> List[Task]:
    rng = random.Random(seed)
    tasks: List[Task] = []
    specs = [
        # category, load, deflection_limit, duration, weights(m,d,r), mass_budget
        ("light", 0.9, 5.0, 4.0, (0.50, 0.80, 3.0), 6.0),
        ("heavy", 1.15, 3.0, 7.0, (0.30, 1.20, 5.0), 8.0),
        ("precision", 1.0, 2.2, 9.0, (0.35, 1.50, 5.0), 8.5),
        ("fast", 1.0, 4.0, 2.5, (0.70, 0.90, 3.5), 6.5),
    ]
    for rep in range(3):
        for idx, (cat, load, dlim, dur, w, budget) in enumerate(specs):
            tasks.append(Task(
                task_id=f"s{seed}-{cat}-{rep}",
                category=cat,
                load=load * rng.uniform(0.92, 1.08),
                deflection_limit=dlim * rng.uniform(0.95, 1.05),
                duration=dur * rng.uniform(0.9, 1.1),
                weight_mass=w[0], weight_deflection=w[1], weight_reliability=w[2],
                mass_budget=budget,
            ))
    return tasks


def evaluate_baseline(robot: ModularRobot, task: Task) -> Dict[str, float]:
    """B1: 固定结构 x=1（SC-GAM-CCG 不做结构优化）。"""
    x = {m.module_id: 1.0 for m in robot.modules}
    met = robot.measure(task, x)
    feasible = (met["reliability"] >= R_TARGET - 1e-9
                and met["deflection_ratio"] <= 1.0 + 1e-6)
    success_prob = met["reliability"] if feasible else 0.0
    cost = (task.duration + 0.2 * met["mass"]
            + 10.0 * (1.0 - success_prob))
    return {"success": success_prob, "cost": cost, "mass": met["mass"],
            "R": met["reliability"], "iters": 0.0,
            "feasible": 1.0 if feasible else 0.0}


def evaluate_gemso(robot: ModularRobot, task: Task, bank: GeneralistSkillBank,
                   use_reuse: bool = True) -> Dict[str, float]:
    warm = bank.query(task) if use_reuse else None
    if warm is not None:
        res = optimize_structure(robot, task, x_init=warm[0], max_iters=WARM_ITERS)
    else:
        res = optimize_structure(robot, task, max_iters=FULL_ITERS)
    met = res.metrics
    success_prob = met["R"] if res.feasible and "R" in met else 0.0
    cost = (task.duration + 0.2 * met.get("mass", 0.0)
            + 0.02 * res.iterations
            + 10.0 * (1.0 - success_prob))
    bank.add(task, res.x)
    return {"success": success_prob, "cost": cost,
            "mass": met.get("mass", 0.0), "R": met.get("R", 0.0),
            "iters": float(res.iterations),
            "feasible": 1.0 if res.feasible else 0.0}


def run_experiment() -> Dict[str, Any]:
    seeds = list(range(10))
    agg = {
        "B1_fixed": {"success": [], "cost": [], "mass": [], "iters": []},
        "GEMSO_no_reuse": {"success": [], "cost": [], "mass": [], "iters": []},
        "GEMSO_reuse": {"success": [], "cost": [], "mass": [], "iters": []},
    }
    reuse_hits = total = 0
    first_opt = None

    for seed in seeds:
        tasks = make_tasks(seed)
        for name in agg:
            robot = ModularRobot()
            robot.update_shared_threshold()
            bank = GeneralistSkillBank()
            for task in tasks:
                if name == "B1_fixed":
                    m = evaluate_baseline(robot, task)
                elif name == "GEMSO_no_reuse":
                    m = evaluate_gemso(robot, task, bank, use_reuse=False)
                else:
                    m = evaluate_gemso(robot, task, bank, use_reuse=True)
                    if first_opt is None and task.category == "heavy" and seed == 0:
                        res = optimize_structure(robot, task, max_iters=FULL_ITERS)
                        first_opt = {
                            "task": task.task_id,
                            "x": {k: round(v, 4) for k, v in res.x.items()},
                            "mass": round(res.metrics["mass"], 4),
                            "deflection_ratio": round(res.metrics["deflection_ratio"], 4),
                            "reliability": round(res.metrics["R"], 4),
                            "feasible": res.feasible,
                            "objective": round(res.objective, 4),
                        }
                agg[name]["success"].append(m["success"])
                agg[name]["cost"].append(m["cost"])
                agg[name]["mass"].append(m["mass"])
                agg[name]["iters"].append(m["iters"])

            if name == "GEMSO_reuse":
                reuse_hits += bank.reuse_hits
                total += bank.total_queries

    summary = {}
    for name, d in agg.items():
        n = len(d["success"])
        summary[name] = {
            "success_rate": sum(d["success"]) / n,
            "mean_cost": sum(d["cost"]) / n,
            "mean_mass": sum(d["mass"]) / n,
            "mean_iters": sum(d["iters"]) / n,
        }
    return {"summary": summary, "reuse_rate": reuse_hits / max(1, total),
            "first_opt": first_opt}


def demo_structure_and_threshold() -> None:
    print("=" * 68)
    print("[GEMSO-SC] 通用机器人形态-结构优化 + 共享控制可靠性")
    print("=" * 68)

    robot = ModularRobot()
    tau = robot.update_shared_threshold()
    print("\n[1] 共享控制水平线（SCT）与模块隔离")
    print(f"  全局水平线 τ = {tau:.4f}（目标 R_target={R_TARGET}）")
    print(f"  隔离模块: {robot.isolated_ids()}")
    print(f"  活跃模块: {[m.module_id for m in robot.active_modules()]}")
    print(f"  基准活跃链可靠度 R(x=1) = {robot.reliability():.4f}")
    print(f"  基准柔度 c(x=1) = {robot.compliance():.4f}")

    task = Task("demo-heavy", "heavy", 1.15, 3.0, 7.0,
                weight_mass=0.30, weight_deflection=1.20,
                weight_reliability=5.0, mass_budget=8.0)
    print("\n[2] 结构优化（重载任务，可靠性+挠度+质量约束）")
    base = robot.measure(task)
    print(f"  优化前: mass={base['mass']:.3f}, 挠度比={base['deflection_ratio']:.3f}, "
          f"R={base['reliability']:.4f}")
    res = optimize_structure(robot, task, max_iters=FULL_ITERS)
    print(f"  优化后: mass={res.metrics['mass']:.3f}, "
          f"挠度比={res.metrics['deflection_ratio']:.3f}, "
          f"R={res.metrics['R']:.4f}, 迭代={res.iterations}, 可行={res.feasible}")
    print("  模块密度: " + ", ".join(
        f"{k}={res.x[k]:.3f}" for k in sorted(res.x) if robot.active[k]))
    print(f"  目标 J: {res.objective:.4f}")

    print("\n[3] 通用机器人技能库（跨任务热启动）")
    tasks = make_tasks(0)
    bank = GeneralistSkillBank()
    robot2 = ModularRobot()
    robot2.update_shared_threshold()
    total_iters = 0
    for t in tasks:
        r = evaluate_gemso(robot2, t, bank, use_reuse=True)
        total_iters += r["iters"]
    print(f"  任务数={len(tasks)}, 复用命中率={bank.reuse_hits / bank.total_queries:.2%}, "
          f"平均迭代={total_iters / len(tasks):.2f}")
    print(f"  技能库条目数={len(bank.entries)}")

    print("\n[4] 重构后的姿态记忆连续性（GAM 简化版）")
    store = PoseMemoryStore(sigma=2.0)
    store.record(0, {"p0": 1.0, "yaw": 0.10}, 0.90)
    store.record(1, {"p0": 1.05, "yaw": 0.12}, 0.88)
    fused = store.fuse(2, {"p0": 1.12, "yaw": 0.15}, 0.85)
    print(f"  重构后 t=2 融合位姿={ {k: round(v, 4) for k, v in fused['pose'].items()} }, "
          f"置信度={fused['confidence']:.3f}")

    print("\n[5] 对照实验（10 种子 × 12 任务 = 120 任务）")
    exp = run_experiment()
    print(f"  {'方案':<16}{'成功率':>8}{'平均成本':>10}{'平均质量':>10}{'平均迭代':>10}")
    for name, s in exp["summary"].items():
        print(f"  {name:<16}{s['success_rate']:>8.3f}{s['mean_cost']:>10.3f}"
              f"{s['mean_mass']:>10.3f}{s['mean_iters']:>10.2f}")
    print(f"  技能复用率: {exp['reuse_rate']:.2%}")
    print(f"  首个重型任务优化结果: {exp['first_opt']}")

    print("\n" + "=" * 68)
    print("[本轮最大风险] 结构优化高度依赖任务分布与仿真模型；")
    print("形态重配置会改变动力学并造成 sim-to-real 失配，")
    print("通用技能库可能把过拟合的形态迁移到物理系统中。")
    print("=" * 68)


if __name__ == "__main__":
    demo_structure_and_threshold()
