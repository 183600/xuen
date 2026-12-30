#!/usr/bin/env python3
"""KARMA: Kinematic-Aware Reliability-gated Multi-arm task planning.

零第三方依赖。承接第 5 轮 SC-GAM-CCG 的共享控制水平线、全局姿态记忆与
成本引导，并加入机械臂可操作度（manipulability）与任务规划图（DAG）。
运行: python karma_embc.py
"""
from __future__ import annotations
import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


# ==================== 1. 机械臂运动学 ====================

@dataclass
class Arm:
    arm_id: str
    l1: float = 1.0
    l2: float = 1.0
    base_reliability: float = 0.85
    reliability: float = field(default=0.85)
    available_time: float = 0.0
    lam: float = 0.0
    attempts: int = 0
    failures: int = 0
    isolated: bool = False
    diagnostics: List[str] = field(default_factory=list)
    memory_hits: int = 0

    def __post_init__(self):
        self.reliability = self.base_reliability

    @property
    def reach_min(self) -> float:
        return abs(self.l1 - self.l2)

    @property
    def reach_max(self) -> float:
        return self.l1 + self.l2

    def ik(self, reach: float, seed: Optional[Tuple[float, float]] = None
           ) -> Optional[Tuple[float, float, float]]:
        """平面二连杆逆运动学。返回 (q1, q2, manipulability)。"""
        if reach < self.reach_min - 1e-9 or reach > self.reach_max + 1e-9:
            return None
        c2 = (reach * reach - self.l1 ** 2 - self.l2 ** 2) / (2.0 * self.l1 * self.l2)
        c2 = max(-1.0, min(1.0, c2))
        q2 = math.acos(c2)
        if seed is not None and seed[1] < 0:
            q2 = -q2
        k1 = self.l1 + self.l2 * math.cos(q2)
        k2 = self.l2 * math.sin(q2)
        q1 = math.atan2(0.0, reach) - math.atan2(k2, k1)
        if seed is not None:
            q1 = seed[0]
        manipulability = abs(math.sin(q2))
        return q1, q2, manipulability

    def update_result(self, success: bool) -> None:
        self.attempts += 1
        obs = 1.0 if success else 0.0
        if not success:
            self.failures += 1
        self.reliability = 0.75 * self.reliability + 0.25 * obs


# ==================== 2. 任务规划图 ====================

@dataclass
class Task:
    task_id: str
    duration: float
    weight: float
    reach: float
    predecessors: List[str] = field(default_factory=list)
    min_manipulability: float = 0.25
    pose_key: str = ""


class TaskPlanningGraph:
    """带先序约束的任务 DAG，支持环检测与动态就绪集。"""

    def __init__(self, tasks: List[Task]):
        self.tasks: Dict[str, Task] = {t.task_id: t for t in tasks}
        self.succs: Dict[str, List[str]] = {t.task_id: [] for t in tasks}
        for t in tasks:
            for p in t.predecessors:
                if p not in self.tasks:
                    raise ValueError(f"unknown predecessor {p}")
                self.succs[p].append(t.task_id)
        self.topo = self._toposort()

    def _toposort(self) -> List[str]:
        indeg = {k: len(t.predecessors) for k, t in self.tasks.items()}
        ready = sorted([k for k, d in indeg.items() if d == 0])
        out: List[str] = []
        while ready:
            u = ready.pop(0)
            out.append(u)
            for v in self.succs[u]:
                indeg[v] -= 1
                if indeg[v] == 0:
                    ready.append(v)
            ready.sort()
        if len(out) != len(self.tasks):
            raise ValueError("task graph contains a cycle")
        return out


# ==================== 3. 全局姿态记忆（热启动） ====================

@dataclass
class PoseMemory:
    key: str
    q_seed: Tuple[float, float]
    confidence: float = 0.5
    hits: int = 0


class PoseMemoryBank:
    """为 IK 提供关节角热启动，降低规划成本并保持构型连续。"""

    def __init__(self) -> None:
        self.blocks: Dict[str, PoseMemory] = {}

    def suggest(self, arm_id: str, task: Task
                ) -> Optional[Tuple[Tuple[float, float], float]]:
        key = f"{arm_id}:{task.pose_key}:{round(task.reach, 2)}"
        mem = self.blocks.get(key)
        if mem is None or mem.confidence < 0.35:
            return None
        mem.hits += 1
        return mem.q_seed, mem.confidence

    def record(self, arm_id: str, task: Task,
               q_seed: Tuple[float, float]) -> None:
        key = f"{arm_id}:{task.pose_key}:{round(task.reach, 2)}"
        mem = self.blocks.get(key)
        if mem is None:
            self.blocks[key] = PoseMemory(key, q_seed, confidence=0.6, hits=1)
        else:
            mem.q_seed = q_seed
            mem.confidence = min(1.0, mem.confidence + 0.15)


# ==================== 4. 可靠性门控与任务分配 ====================

class KarmaPlanner:
    def __init__(self, arms: List[Arm], graph: TaskPlanningGraph,
                 target_reliability: float = 0.85, tolerance: float = 0.03):
        self.arms: Dict[str, Arm] = {a.arm_id: a for a in arms}
        self.graph = graph
        self.target = target_reliability
        self.tolerance = tolerance
        self.memory = PoseMemoryBank()
        self.diagnostics: List[str] = []
        self.schedule: List[Dict] = []
        self.unscheduled: List[str] = []

    def global_threshold(self) -> float:
        n = len(self.arms)
        if n == 0:
            return self.target
        lp = sum(math.log(max(1e-9, a.reliability)) for a in self.arms.values())
        return math.exp(lp / n)

    def update_isolation(self, tau: float) -> None:
        for a in self.arms.values():
            was = a.isolated
            a.isolated = a.reliability < tau - self.tolerance
            if a.isolated and not was:
                mode = f"low_reliability={a.reliability:.3f}<tau={tau:.3f}"
                a.diagnostics.append(mode)
                self.diagnostics.append(f"ARM {a.arm_id} isolated: {mode}")

    def feasibility(self, arm: Arm, task: Task
                    ) -> Optional[Dict]:
        if arm.isolated:
            return None
        seed_info = self.memory.suggest(arm.arm_id, task)
        seed = seed_info[0] if seed_info else None
        ik = arm.ik(task.reach, seed)
        if ik is None:
            return None
        q1, q2, manip = ik
        if manip < task.min_manipulability:
            return None
        warm = seed_info is not None
        # 成本：时长 × (1+λ) 经可靠性/可操作度折减，记忆命中给予激励
        score = task.duration * (1.0 + arm.lam) / max(
            1e-3, arm.reliability * manip)
        if warm:
            score *= 0.85
        return {"q": (q1, q2), "manip": manip, "score": score,
                "warm": warm, "reliability": arm.reliability}

    def _pick_available(self, done: set, ready: List[str]) -> str:
        avail = [tid for tid in ready
                 if all(p in done for p in self.graph.tasks[tid].predecessors)]
        # 权重/时长优先（Smith 规则），确定性打破平局
        avail.sort(key=lambda tid: (-self.graph.tasks[tid].weight
                                    / max(1e-9, self.graph.tasks[tid].duration),
                                    tid))
        return avail[0]

    def _earliest_start(self, task: Task, arm: Arm, finish: Dict[str, float]) -> float:
        pred_finish = max((finish[p] for p in task.predecessors), default=0.0)
        return max(arm.available_time, pred_finish)

    def plan(self, rng: random.Random, fault_arm: Optional[str] = None,
             fault_task_count: int = 1) -> Dict:
        tau = self.global_threshold()
        self.update_isolation(tau)
        done: set = set()
        finish: Dict[str, float] = {}
        faults_left = fault_task_count
        total_weighted = 0.0
        makespan = 0.0
        while len(done) < len(self.graph.tasks):
            available = [tid for tid in self.graph.topo if tid not in done]
            if not available:
                break
            # 选当前可执行且优先级最高的任务
            executable = [tid for tid in available
                          if all(p in done for p in self.graph.tasks[tid].predecessors)]
            if not executable:
                break
            executable.sort(key=lambda tid: (
                -self.graph.tasks[tid].weight / max(1e-9, self.graph.tasks[tid].duration),
                tid))
            tid = executable[0]
            task = self.graph.tasks[tid]
            candidates = []
            for arm in self.arms.values():
                info = self.feasibility(arm, task)
                if info is not None:
                    start_i = self._earliest_start(task, arm, finish)
                    key = (start_i + info["score"], start_i, arm.arm_id)
                    candidates.append((key, arm, info, start_i))
            if not candidates:
                self.unscheduled.append(tid)
                done.add(tid)
                continue
            candidates.sort(key=lambda x: x[0])
            _, arm, info, start = candidates[0]
            end = start + task.duration
            arm.available_time = end
            arm.update_result(True)
            finish[tid] = end
            done.add(tid)
            total_weighted += task.weight * end
            makespan = max(makespan, end)
            if info["warm"]:
                arm.memory_hits += 1
            self.memory.record(arm.arm_id, task, info["q"])
            self.schedule.append({
                "task": tid, "arm": arm.arm_id, "start": start, "end": end,
                "manip": round(info["manip"], 3),
                "reliability": round(info["reliability"], 3),
                "warm": info["warm"],
            })
            # 可靠性反馈与拉格朗日乘子更新
            new_tau = self.global_threshold()
            arm.lam = max(0.0, arm.lam + 0.1 * (arm.reliability - new_tau))
            self.update_isolation(new_tau)
            # 简化故障注入：指定臂在若干任务上失败并触发重做
            if (fault_arm == arm.arm_id and faults_left > 0
                    and rng.random() < 0.7):
                faults_left -= 1
                arm.update_result(False)
                arm.diagnostics.append(f"failure_on={tid}")
                self.diagnostics.append(
                    f"ARM {arm.arm_id} failed task {tid}; reliability -> "
                    f"{arm.reliability:.3f}")
                retry = self.feasibility(arm, task)
                if retry is not None:
                    arm.available_time += task.duration
                    finish[tid] += task.duration
                    makespan = max(makespan, finish[tid])
                    self.memory.record(arm.arm_id, task, retry["q"])
                self.update_isolation(self.global_threshold())
        return {
            "tau_final": self.global_threshold(),
            "isolated": [a.arm_id for a in self.arms.values() if a.isolated],
            "makespan": makespan,
            "weighted_completion": total_weighted,
            "schedule": self.schedule,
            "unscheduled": self.unscheduled,
            "diagnostics": self.diagnostics,
            "memory_hits": sum(a.memory_hits for a in self.arms.values()),
            "reliabilities": {a.arm_id: round(a.reliability, 4)
                              for a in self.arms.values()},
        }


# ==================== 5. 演示 ====================

def build_demo() -> Tuple[List[Arm], TaskPlanningGraph]:
    arms = [
        Arm("A1", 1.0, 0.9, 0.92),
        Arm("A2", 1.0, 0.9, 0.86),
        Arm("A3", 1.0, 0.9, 0.78),
    ]
    tasks = [
        Task("pick_1", 2.0, 3.0, 0.9, [], 0.25, "bin_A"),
        Task("pick_2", 2.0, 2.0, 1.2, [], 0.25, "bin_B"),
        Task("assemble", 3.0, 5.0, 0.8, ["pick_1", "pick_2"], 0.35, "jig"),
        Task("inspect", 1.0, 2.0, 1.4, ["assemble"], 0.20, "cam"),
        Task("pack", 2.0, 4.0, 0.9, ["inspect"], 0.30, "bin_A"),
    ]
    return arms, TaskPlanningGraph(tasks)


def main() -> None:
    arms, graph = build_demo()
    planner = KarmaPlanner(arms, graph, target_reliability=0.85)
    rng = random.Random(7)
    result = planner.plan(rng, fault_arm="A2", fault_task_count=1)
    print("=== KARMA demo ===")
    print("initial tau: 0.85 target; final tau:", round(result["tau_final"], 4))
    print("reliabilities:", result["reliabilities"])
    print("isolated arms:", result["isolated"])
    print("memory hits:", result["memory_hits"])
    for row in result["schedule"]:
        print(f"  {row['task']:9s} -> {row['arm']} "
              f"[{row['start']:.1f}, {row['end']:.1f}] "
              f"manip={row['manip']} R={row['reliability']} warm={row['warm']}")
    print("makespan:", round(result["makespan"], 3))
    print("weighted completion:", round(result["weighted_completion"], 3))
    print("unscheduled:", result["unscheduled"])
    print("diagnostics:")
    for d in result["diagnostics"]:
        print("  -", d)
    assert not result["unscheduled"], "valid demo must schedule all tasks"
    assert result["makespan"] > 0


if __name__ == "__main__":
    main()
