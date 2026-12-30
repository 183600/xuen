#!/usr/bin/env python3
"""SC-LAND：SC-GAM-CCG 的场景落地化
场景落地契约（SLC）+ Isaac 数字孪生差距估计（IDGE）+ 部署就绪守卫（DRG）

零第三方依赖，运行 `python sc_land.py` 复现实验。
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


def clip(x: float, lo: float, hi: float) -> float:
    return lo if x < lo else hi if x > hi else x


# ==================== 1. 场景与契约 ====================

@dataclass(frozen=True)
class SceneParams:
    friction: float
    latency_ms: float
    sensor_noise: float
    n_fragile: float


ENVELOPE: Dict[str, Tuple[float, float]] = {
    "friction": (0.40, 1.00),
    "latency_ms": (0.0, 60.0),
    "sensor_noise": (0.0, 0.08),
    "n_fragile": (0.0, 4.0),
}


@dataclass
class LandingContract:
    envelope: Dict[str, Tuple[float, float]]
    r_target: float
    alpha: float = 0.10

    def contains(self, theta: SceneParams) -> bool:
        vals = {
            "friction": theta.friction,
            "latency_ms": theta.latency_ms,
            "sensor_noise": theta.sensor_noise,
            "n_fragile": theta.n_fragile,
        }
        return all(self.envelope[k][0] <= v <= self.envelope[k][1]
                   for k, v in vals.items())

    def violations(self, theta: SceneParams) -> List[str]:
        vals = {
            "friction": theta.friction,
            "latency_ms": theta.latency_ms,
            "sensor_noise": theta.sensor_noise,
            "n_fragile": theta.n_fragile,
        }
        return [k for k, v in vals.items()
                if not (self.envelope[k][0] <= v <= self.envelope[k][1])]


def sample_scene(rng: random.Random, ood: bool = False) -> SceneParams:
    if not ood:
        return SceneParams(
            friction=rng.uniform(0.40, 1.00),
            latency_ms=rng.uniform(0.0, 60.0),
            sensor_noise=rng.uniform(0.0, 0.08),
            n_fragile=rng.uniform(0.0, 4.0),
        )
    return SceneParams(
        friction=rng.uniform(0.20, 0.38),
        latency_ms=rng.uniform(65.0, 120.0),
        sensor_noise=rng.uniform(0.09, 0.15),
        n_fragile=rng.uniform(4.5, 8.0),
    )


# ==================== 2. 控制器与任务 ====================

@dataclass
class Controller:
    cid: str
    base: float
    cost: float


CONTROLLERS = [
    Controller("A", base=0.990, cost=1.40),
    Controller("B", base=0.960, cost=0.75),
]


@dataclass
class Task:
    tid: int
    difficulty: float


def sample_tasks(rng: random.Random, k: int = 3) -> List[Task]:
    return [Task(i, rng.uniform(0.005, 0.02)) for i in range(k)]


def norm_stress(theta: SceneParams) -> float:
    f = (1.0 - theta.friction) / 0.60
    l = theta.latency_ms / 60.0
    s = theta.sensor_noise / 0.08
    n = theta.n_fragile / 4.0
    return 0.25 * (f + l + s + n)


def sim_task_prob(ctrl: Controller, task: Task, theta: SceneParams) -> float:
    ss = norm_stress(theta)
    return clip(ctrl.base - task.difficulty - 0.05 * ss, 0.01, 0.999)


def real_task_prob(ctrl: Controller, task: Task, theta: SceneParams) -> float:
    ss = norm_stress(theta)
    gap = 0.020 + 0.030 * ss  # hidden sim-to-real gap
    return clip(ctrl.base - task.difficulty - 0.05 * ss - gap, 0.01, 0.999)


def run_mission(theta: SceneParams, alloc: List[Controller], tasks: List[Task],
                rng: random.Random, domain: str) -> bool:
    for ctrl, task in zip(alloc, tasks):
        p = (sim_task_prob(ctrl, task, theta) if domain == "sim"
             else real_task_prob(ctrl, task, theta))
        if rng.random() > p:
            return False
    return True


# ==================== 3. 基线：SC-GAM-CCG（第 5 轮） ====================

class SCGAMCCG:
    """第 5 轮方案：仅依赖 Isaac 孪生内的可靠性估计，无落地契约/守卫。"""

    def __init__(self, rng: random.Random):
        self.rng = rng
        self.r_sim: Dict[str, float] = {}
        self.mission_r_sim: Dict[str, float] = {}

    def estimate_sim_reliability(self, n_scenes: int = 200) -> None:
        acc = {c.cid: 0.0 for c in CONTROLLERS}
        tasks = [Task(i, 0.0125) for i in range(3)]
        for _ in range(n_scenes):
            theta = sample_scene(self.rng, ood=False)
            for c in CONTROLLERS:
                p = 1.0
                for t in tasks:
                    p *= sim_task_prob(c, t, theta)
                acc[c.cid] += p
        for c in CONTROLLERS:
            self.r_sim[c.cid] = acc[c.cid] / n_scenes

    def shared_threshold(self) -> float:
        return math.exp(sum(math.log(max(1e-9, r))
                            for r in self.r_sim.values()) / len(self.r_sim))

    def allocate(self, tasks: List[Task], theta: SceneParams) -> List[Controller]:
        # 成本引导：在共享池内优先选集约成本低者，仅最难任务分给高可靠者
        by_id = {c.cid: c for c in CONTROLLERS}
        tau = self.shared_threshold()
        shared = [c for c in CONTROLLERS if self.r_sim[c.cid] >= tau]
        pool = shared or CONTROLLERS
        cheapest = min(pool, key=lambda c: c.cost)
        reliable = max(CONTROLLERS, key=lambda c: c.base)
        alloc = []
        for t in tasks:
            alloc.append(reliable if t.difficulty > 0.015 else cheapest)
        return alloc

    def claim_mission_reliability(self, theta: SceneParams,
                                  tasks: List[Task],
                                  alloc: List[Controller]) -> float:
        p = 1.0
        for c, t in zip(alloc, tasks):
            p *= sim_task_prob(c, t, theta)
        return p


# ==================== 4. SC-LAND：契约 + 数字孪生 + 守卫 ====================

class SCLAND:
    def __init__(self, contract: LandingContract):
        self.contract = contract
        self.r_sim: Dict[str, float] = {}
        self.gap_upper: float = 0.0
        self.calibration_scores: List[float] = []

    @staticmethod
    def _z_one_sided(alpha: float) -> float:
        table = {0.05: 1.6449, 0.10: 1.2816, 0.20: 0.8416}
        return table.get(round(alpha, 2), 1.2816)

    def estimate_sim_reliability(self, rng: random.Random,
                                 n_scenes: int = 200) -> None:
        acc = {c.cid: 0.0 for c in CONTROLLERS}
        tasks = [Task(i, 0.0125) for i in range(3)]
        for _ in range(n_scenes):
            theta = sample_scene(rng, ood=False)
            for c in CONTROLLERS:
                p = 1.0
                for t in tasks:
                    p *= sim_task_prob(c, t, theta)
                acc[c.cid] += p
        for c in CONTROLLERS:
            self.r_sim[c.cid] = acc[c.cid] / n_scenes

    def calibrate(self, rng: random.Random, m_tasks: int = 600) -> None:
        """CGT：用少量真实标定样本估计 sim->real 概率残差上界。"""
        scores = []
        tasks_pool = [Task(i, 0.0125) for i in range(3)]
        for j in range(m_tasks):
            theta = sample_scene(rng, ood=False)
            ctrl = CONTROLLERS[j % len(CONTROLLERS)]
            task = tasks_pool[j % 3]
            p_sim = sim_task_prob(ctrl, task, theta)
            y = 1.0 if rng.random() <= real_task_prob(ctrl, task, theta) else 0.0
            scores.append(p_sim - y)  # 残差：越大表示真实越差
        self.calibration_scores = scores
        n = len(scores)
        mean = sum(scores) / n
        var = sum((s - mean) ** 2 for s in scores) / max(1, n - 1)
        se = math.sqrt(var / n)
        z = self._z_one_sided(self.contract.alpha)
        self.gap_upper = max(0.0, mean + z * se)

    def _mission_lb(self, theta: SceneParams, tasks: List[Task],
                    alloc: List[Controller]) -> float:
        lb = 1.0
        for c, t in zip(alloc, tasks):
            p_lb = clip(sim_task_prob(c, t, theta) - self.gap_upper,
                        0.001, 1.0)
            lb *= p_lb
        return lb

    def monitor_scene(self, theta: SceneParams, rng: random.Random) -> SceneParams:
        """运行时传感器估计（带轻微估计噪声）。"""
        return SceneParams(
            friction=theta.friction + rng.gauss(0, 0.01),
            latency_ms=theta.latency_ms + rng.gauss(0, 1.5),
            sensor_noise=theta.sensor_noise + rng.gauss(0, 0.002),
            n_fragile=theta.n_fragile + rng.gauss(0, 0.05),
        )

    def decide(self, theta_hat: SceneParams, tasks: List[Task],
               rng: random.Random) -> Tuple[str, List[Controller], float, str]:
        """DRG：部署就绪守卫。返回 (action, alloc, claimed_lb, reason)."""
        if not self.contract.contains(theta_hat):
            return ("abort", [], 0.0, "out_of_envelope")
        planned = self._planned_alloc(tasks, theta_hat)
        lb = self._mission_lb(theta_hat, tasks, planned)
        if lb >= self.contract.r_target:
            return ("execute", planned, lb, "planned")
        safe = [CONTROLLERS[0]] * len(tasks)
        lb_safe = self._mission_lb(theta_hat, tasks, safe)
        if lb_safe >= self.contract.r_target:
            return ("execute", safe, lb_safe, "fallback_safe_controller")
        return ("abort", [], lb_safe, "insufficient_certified_reliability")

    def _planned_alloc(self, tasks: List[Task],
                       theta_hat: SceneParams) -> List[Controller]:
        cheapest = min(CONTROLLERS, key=lambda c: c.cost)
        reliable = max(CONTROLLERS, key=lambda c: c.base)
        return [reliable if t.difficulty > 0.015 else cheapest
                for t in tasks]


# ==================== 5. 实验 ====================

@dataclass
class Metrics:
    episodes: int = 0
    executed: int = 0
    success: int = 0
    aborts: int = 0
    violations: int = 0
    claimed_sum: float = 0.0
    claimed_n: int = 0

    @property
    def exec_sr(self) -> float:
        return self.success / self.executed if self.executed else 0.0

    @property
    def abort_rate(self) -> float:
        return self.aborts / self.episodes if self.episodes else 0.0

    @property
    def violation_rate(self) -> float:
        return self.violations / self.episodes if self.episodes else 0.0

    @property
    def mean_claim(self) -> float:
        return self.claimed_sum / self.claimed_n if self.claimed_n else 0.0


def evaluate(policy: str, ood: bool, seeds: int = 8,
             episodes_per_seed: int = 100) -> Metrics:
    m = Metrics()
    contract = LandingContract(ENVELOPE, r_target=0.66, alpha=0.10)
    for s in range(seeds):
        rng = random.Random(1000 + s)
        if policy == "scgam":
            algo = SCGAMCCG(rng)
            algo.estimate_sim_reliability()
            algo.shared_threshold()
        else:
            algo = SCLAND(contract)
            algo.estimate_sim_reliability(rng)
            algo.calibrate(rng)

        for _ in range(episodes_per_seed):
            theta = sample_scene(rng, ood=ood)
            tasks = sample_tasks(rng, k=3)
            m.episodes += 1

            if policy == "scgam":
                alloc = algo.allocate(tasks, theta)
                claimed = algo.claim_mission_reliability(theta, tasks, alloc)
                m.claimed_sum += claimed
                m.claimed_n += 1
                ok = run_mission(theta, alloc, tasks, rng, domain="real")
                m.executed += 1
                m.success += int(ok)
                # 基线无契约，越界场景仍执行 -> 视为违反契约
                if not contract.contains(theta):
                    m.violations += 1
            else:
                theta_hat = algo.monitor_scene(theta, rng)
                action, alloc, claimed, _reason = algo.decide(theta_hat, tasks, rng)
                if action == "abort":
                    m.aborts += 1
                    continue
                m.claimed_sum += claimed
                m.claimed_n += 1
                ok = run_mission(theta, alloc, tasks, rng, domain="real")
                m.executed += 1
                m.success += int(ok)
                if not contract.contains(theta):
                    m.violations += 1
    return m


def main() -> None:
    contract = LandingContract(ENVELOPE, r_target=0.66, alpha=0.10)
    rng = random.Random(42)

    baseline = SCGAMCCG(rng)
    baseline.estimate_sim_reliability()
    tau = baseline.shared_threshold()

    scland = SCLAND(contract)
    scland.estimate_sim_reliability(random.Random(42))
    scland.calibrate(random.Random(43))

    print("=" * 74)
    print("SC-LAND: 场景落地契约 + Isaac 数字孪生差距估计 + 部署就绪守卫")
    print("=" * 74)
    print(f"共享水平线 tau = {tau:.4f} (基线 R_sim: "
          f"{ {k: round(v, 4) for k, v in baseline.r_sim.items()} })")
    print(f"SC-LAND gap 上界 = {scland.gap_upper:.4f}"
          f" (alpha={contract.alpha}, 标定任务数={len(scland.calibration_scores)})")
    print(f"落地契约目标 R_target = {contract.r_target:.2f}")
    print()

    header = (f"{'场景':<8}{'策略':<12}{'执行率':>8}{'执行SR':>9}"
              f"{'中止率':>9}{'契约违规率':>11}{'声称下界':>10}")
    print(header)
    print("-" * len(header))
    rows = []
    for ood, scen in ((False, "nominal"), (True, "ood")):
        for policy, name in (("scgam", "SC-GAM-CCG"), ("scland", "SC-LAND")):
            mt = evaluate(policy, ood=ood)
            exec_rate = mt.executed / mt.episodes
            rows.append((scen, name, mt, exec_rate))
            print(f"{scen:<8}{name:<12}{exec_rate:>8.3f}{mt.exec_sr:>9.3f}"
                  f"{mt.abort_rate:>9.3f}{mt.violation_rate:>11.3f}"
                  f"{mt.mean_claim:>10.3f}")
    print()

    # 认证覆盖率检查（聚合层面）：实际执行成功率 >= 平均声称下界
    print("认证一致性（实际执行SR vs 平均声称下界）：")
    for scen, name, mt, _ in rows:
        if mt.executed:
            ok = mt.exec_sr >= mt.mean_claim - 1e-9
            print(f"  {scen:<8}{name:<12}实际={mt.exec_sr:.3f} "
                  f"声称={mt.mean_claim:.3f} -> {'通过' if ok else '未通过'}")


if __name__ == "__main__":
    main()
