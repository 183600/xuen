#!/usr/bin/env python3
"""JAM-MW: Joint-Actuated Multi-Port Middleware.

第 7 轮研究原型（承接第 6 轮 DIM-MW 的意图中间件）。
灵感词：多端口部署 / 关节驱动。
零第三方依赖，运行 `python jam_mw_v7.py`。
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple


# ==================== 1. 意图信念与端口契约 ====================

class IntentBelief:
    """在线贝叶斯意图信念（简化自 DIM-MW 的意图中间件）。"""

    def __init__(self, prior: Sequence[float], means: Sequence[Tuple[float, ...]],
                 sigma: float = 0.75) -> None:
        self.prior = list(prior)
        self.means = [tuple(m) for m in means]
        self.sigma = sigma
        self.belief = list(prior)

    def entropy(self) -> float:
        return -sum(p * math.log(p + 1e-12) for p in self.belief)

    def confidence(self) -> float:
        k = len(self.belief)
        if k <= 1:
            return 1.0
        return max(0.0, 1.0 - self.entropy() / math.log(k))

    def update(self, obs: Sequence[float]) -> None:
        lik = []
        var = self.sigma * self.sigma
        for mu in self.means:
            d2 = sum((o - m) ** 2 for o, m in zip(obs, mu))
            lik.append(math.exp(-0.5 * d2 / var))
        post = [b * l for b, l in zip(self.belief, lik)]
        s = sum(post)
        if s <= 1e-15:
            post = list(self.prior)
            s = sum(post)
        self.belief = [p / s for p in post]


@dataclass
class Port:
    port_id: int
    max_dof: int
    torque_limit: float
    k_min: float
    k_max: float
    latency: float
    reliability: float
    adapter_quality: float
    specialty: int
    dof: int = 0
    q: List[float] = field(default_factory=list)
    health: float = 1.0
    faulted: bool = False
    torque_cap: float = 0.0

    def __post_init__(self) -> None:
        self.dof = self.max_dof
        self.q = [0.0] * self.dof
        self.torque_cap = self.torque_limit
        self.health = self.reliability


@dataclass
class Task:
    task_id: int
    req_dof: int
    torque_req: float
    deadline: float
    n_ports: int
    true_intent: int
    duration: int
    fault_step: int
    fault_port_slot: int
    phase: float
    min_adapter: float


def make_ports() -> List[Port]:
    specs = [
        (0, 6, 95.0, 40.0, 155.0, 0.007, 0.96, 0.98, 0),
        (1, 4, 65.0, 32.0, 115.0, 0.003, 0.90, 0.92, 1),
        (2, 6, 95.0, 36.0, 140.0, 0.004, 0.93, 0.95, 2),
        (3, 4, 55.0, 28.0, 95.0, 0.005, 0.86, 0.89, 3),
    ]
    return [Port(*s) for s in specs]


def contract_feasible(port: Port, task: Task) -> bool:
    return (
        port.max_dof >= task.req_dof
        and port.torque_limit >= 1.25 * task.torque_req
        and port.latency <= task.deadline
        and port.adapter_quality >= task.min_adapter
        and port.health >= 0.50
    )


# ==================== 2. 关节驱动层 ====================

class JointActuationLayer:
    """关节阻抗 + 意图置信度刚度调度 + 耦合/负载前馈补偿。"""

    def __init__(self, method: Dict[str, bool], gamma_cross: float = 8.0) -> None:
        self.method = method
        self.gamma_cross = gamma_cross
        self.rng = random.Random(20261230)

    @staticmethod
    def _desired(task: Task, t: int, j: int) -> float:
        return 0.28 * math.sin(0.22 * t + task.phase + 0.4 * j) + 0.06 * j

    @staticmethod
    def _coupling_matrix(d: int) -> List[List[float]]:
        c = [[0.0] * d for _ in range(d)]
        for i in range(d):
            for j in range(d):
                if i != j:
                    c[i][j] = 14.0 * (
                        0.6 + 0.4 * math.sin(0.7 * (i + 1) + 1.3 * (j + 1))
                    )
        return c

    def run_task(
        self,
        task: Task,
        ports: List[Port],
        belief: IntentBelief,
        slots: List[int],
        contract_pass: bool,
        obs_seq: Sequence[Sequence[float]],
    ) -> Dict[str, float]:
        d = task.req_dof
        T = task.duration
        C = self._coupling_matrix(d)
        compensate_coupling = self.method["coupling"]
        use_ff = self.method["load_ff"]

        for port in ports:
            port.q = [self._desired(task, 0, j) - 0.45 for j in range(d)]
            port.health = port.reliability
            port.faulted = False
            port.torque_cap = port.torque_limit

        active_slots = list(slots)
        faulted_flag = False
        fault_at = task.fault_step
        swap_done = False
        recovery_step = -1

        total_err = 0.0
        total_steps = 0
        violations = 0
        nonfault_violations = 0
        joint_steps = 0
        energy = 0.0
        swap_events = 0
        infeasible_dof = any(ports[s].max_dof < task.req_dof for s in active_slots)

        if infeasible_dof:
            return {
                "success": 0.0,
                "err": 1.0,
                "violation": 1.0,
                "energy": 0.0,
                "swaps": 0.0,
                "recovery": float("nan"),
                "contract": 0.0,
            }

        err_vecs: List[List[float]] = [[0.0] * d for _ in active_slots]

        for t in range(T):
            belief.update(obs_seq[t])
            # 注入故障：主端口扭矩能力骤降 + 负载抬升
            if task.fault_step >= 0 and t == fault_at and not faulted_flag:
                faulted_flag = True
                slot = task.fault_port_slot % len(active_slots)
                p = ports[active_slots[slot]]
                p.faulted = True
                p.torque_cap = 0.30 * p.torque_limit

            # 热切换到备用端口（关节状态/目标由 GAM 记忆迁移）
            if (
                self.method["swap"]
                and faulted_flag
                and not swap_done
                and t >= fault_at + 1
            ):
                bad_idx = task.fault_port_slot % len(active_slots)
                bad_port = ports[active_slots[bad_idx]]
                if bad_port.faulted:
                    occupied = set(active_slots)
                    candidates = [
                        idx for idx, p in enumerate(ports)
                        if idx not in occupied and contract_feasible(p, task)
                    ]
                    if candidates:
                        candidates.sort(
                            key=lambda idx: self._port_score(
                                ports[idx], task, belief
                            ),
                            reverse=True,
                        )
                        new_port = ports[candidates[0]]
                        new_port.q = [
                            self._desired(task, t, j) + 0.03 for j in range(d)
                        ]
                        new_port.health = new_port.reliability
                        new_port.faulted = False
                        new_port.torque_cap = new_port.torque_limit
                        active_slots[bad_idx] = candidates[0]
                        swap_events += 1
                        swap_done = True
                        recovery_step = t
                        err_vecs[bad_idx] = [0.0] * d

            conf = belief.confidence() if self.method["adaptive"] else 0.5

            for slot_idx, port_idx in enumerate(active_slots):
                port = ports[port_idx]
                err = [0.0] * d
                q_des = [self._desired(task, t, j) for j in range(d)]
                err = [q_des[j] - port.q[j] for j in range(d)]
                err_vecs[slot_idx] = err

                load_scale = 1.0 if not port.faulted else 1.8
                load = [
                    task.torque_req * load_scale
                    * (0.75 + 0.25 * math.sin(0.35 * t + 0.6 * j + task.phase))
                    for j in range(d)
                ]

                cpl = [0.0] * d
                for j in range(d):
                    cpl[j] = sum(C[j][k] * err[k] for k in range(d))
                if len(active_slots) > 1 and len(err_vecs) == 2:
                    other_err = err_vecs[1 - slot_idx]
                    for j in range(d):
                        cpl[j] += self.gamma_cross * other_err[j]

                parent_load = [load[j] + cpl[j] for j in range(d)]
                feedforward = [
                    (load[j] if use_ff else 0.0)
                    + (cpl[j] if compensate_coupling else 0.0)
                    for j in range(d)
                ]
                if self.method["adaptive"]:
                    k_cmd = port.k_min + conf * (port.k_max - port.k_min)
                elif not self.method["contract"]:
                    k_cmd = 0.55 * (port.k_min + port.k_max)
                else:
                    k_cmd = port.k_max

                max_err = max(abs(e) for e in err) + 0.04
                margin = max(3.0, 0.95 * port.torque_cap - max(parent_load))
                k_safe = max(port.k_min * 0.5, margin / max_err)
                if self.method["adaptive"]:
                    kp = min(k_cmd, k_safe)
                else:
                    kp = k_cmd

                tau_des = [kp * err[j] + feedforward[j] for j in range(d)]
                sat = [
                    max(-port.torque_cap, min(port.torque_cap, tau_des[j]))
                    for j in range(d)
                ]

                viol_now = any(abs(tau_des[j]) > port.torque_cap for j in range(d))
                violations += 1 if viol_now else 0
                if viol_now and not port.faulted:
                    nonfault_violations += 1
                joint_steps += d

                dt = 0.04
                damping = 8.0
                for j in range(d):
                    accel = (sat[j] - parent_load[j]) / damping
                    port.q[j] += dt * accel + self.rng.gauss(0.0, 0.0008)
                    energy += sat[j] * sat[j] * dt

                # 端口健康度：跟踪残差 + 关节饱和 + 故障
                mean_abs_err = sum(abs(e) for e in err) / d
                tau_ratio = max(abs(tau_des[j]) for j in range(d)) / max(
                    port.torque_cap, 1e-6
                )
                signal = math.exp(-mean_abs_err / 0.16) * math.exp(
                    -max(0.0, tau_ratio - 0.85) * 4.0
                )
                if port.faulted:
                    signal *= 0.10
                if viol_now:
                    signal *= 0.50
                port.health = 0.82 * port.health + 0.18 * signal

                total_err += mean_abs_err
                total_steps += 1

        # 故障无热切换时允许的“带伤完成”判定由误差与违约率自然反映
        mean_err = total_err / max(1, total_steps)
        viol_rate = nonfault_violations / max(1, total_steps)
        success = 1.0 if (mean_err <= 0.18 and viol_rate <= 0.05) else 0.0

        return {
            "success": success,
            "err": mean_err,
            "violation": viol_rate,
            "energy": energy / max(1, total_steps),
            "swaps": float(swap_events),
            "recovery": float(recovery_step - fault_at + 1)
            if recovery_step >= 0 else float("nan"),
            "contract": 1.0 if contract_pass else 0.0,
        }

    @staticmethod
    def _port_score(port: Port, task: Task, belief: IntentBelief) -> float:
        if port.health < 0.5:
            return -1e9
        score = port.reliability * port.health * port.adapter_quality
        score /= 1.0 + port.latency / max(task.deadline, 1e-6)
        score *= 1.0 + 0.25 * belief.confidence() * port.adapter_quality
        score *= 1.0 / (1.0 + 0.20 * task.torque_req / port.torque_limit)
        return score


# ==================== 3. 多端口部署器 ====================

class MultiPortDeployer:
    def __init__(self, method: Dict[str, bool]) -> None:
        self.method = method

    def select(
        self,
        task: Task,
        ports: List[Port],
        belief: IntentBelief,
    ) -> Tuple[List[int], bool]:
        n = task.n_ports
        if self.method["contract"]:
            feasible = [
                idx for idx, p in enumerate(ports) if contract_feasible(p, task)
            ]
            ranked = sorted(
                feasible,
                key=lambda idx: JointActuationLayer._port_score(
                    ports[idx], task, belief
                ),
                reverse=True,
            )
            if len(ranked) >= n:
                return ranked[:n], True
            fallback = [i for i in range(len(ports)) if i not in ranked]
            fallback.sort(
                key=lambda idx: JointActuationLayer._port_score(
                    ports[idx], task, belief
                ),
                reverse=True,
            )
            chosen = (ranked + fallback)[:n]
            return chosen, False

        # DIM-MW 基线：意图/成本驱动，但无端口契约与健康感知
        def old_cost(idx: int) -> float:
            p = ports[idx]
            intent_fit = belief.belief[p.specialty % len(belief.belief)]
            return (
                (1.0 - 0.25 * intent_fit) / max(p.reliability, 1e-3)
                + 0.15 * p.latency / max(task.deadline, 1e-6)
                + 0.10 * task.torque_req / max(p.torque_limit, 1e-6)
            )

        dof_ok = [i for i in range(len(ports)) if ports[i].max_dof >= task.req_dof]
        pool = dof_ok if dof_ok else list(range(len(ports)))
        ranked = sorted(pool, key=old_cost)
        chosen = ranked[:n]
        ok = all(contract_feasible(ports[i], task) for i in chosen)
        return chosen, ok


# ==================== 4. 仿真任务流 ====================

def generate_tasks(rng: random.Random, n_tasks: int) -> List[Task]:
    tasks: List[Task] = []
    for k in range(n_tasks):
        dual = rng.random() < 0.30
        if dual:
            req_dof = 4
            torque_req = rng.uniform(28.0, 50.0)
            n_ports = 2
        else:
            req_dof = 6 if rng.random() < 0.45 else 4
            torque_req = rng.uniform(38.0, 75.0 if req_dof == 6 else 50.0)
            n_ports = 1
        fault_step = rng.randint(4, 10) if rng.random() < 0.36 else -1
        min_adapter = rng.choice([0.85, 0.90, 0.93])
        if req_dof == 6 or n_ports == 2:
            deadline = 0.008
        else:
            deadline = rng.choice([0.005, 0.008])
        tasks.append(
            Task(
                task_id=k,
                req_dof=req_dof,
                torque_req=torque_req,
                deadline=deadline,
                n_ports=n_ports,
                true_intent=rng.randrange(4),
                duration=15,
                fault_step=fault_step,
                fault_port_slot=rng.randrange(n_ports),
                phase=rng.uniform(0.0, 6.28),
                min_adapter=min_adapter,
            )
        )
    return tasks


def run_episode(
    method: Dict[str, bool],
    seed: int,
    n_tasks: int = 80,
) -> Dict[str, float]:
    rng = random.Random(seed)
    ports = make_ports()
    tasks = generate_tasks(rng, n_tasks)
    deployer = MultiPortDeployer(method)
    joint = JointActuationLayer(method)

    prior = [0.30, 0.25, 0.25, 0.20]
    means = [(1.0, 0.0), (0.0, 1.0), (-1.0, 0.0), (0.0, -1.0)]

    rows = []
    for task in tasks:
        belief = IntentBelief(prior, means)
        mu = means[task.true_intent]
        obs_seq = [
            (
                mu[0] + rng.gauss(0.0, 0.75),
                mu[1] + rng.gauss(0.0, 0.75),
            )
            for _ in range(task.duration)
        ]

        for port in ports:
            port.health = port.reliability
            port.faulted = False
            port.torque_cap = port.torque_limit
        slots, contract_pass = deployer.select(task, ports, belief)
        res = joint.run_task(task, ports, belief, slots, contract_pass, obs_seq)
        res["dual"] = 1.0 if task.n_ports == 2 else 0.0
        res["fault"] = 1.0 if task.fault_step >= 0 else 0.0
        rows.append(res)

    n = len(rows)
    successes = [r for r in rows if r["success"] > 0.5]
    rec = [r["recovery"] for r in rows if not math.isnan(r["recovery"])]
    fault_rows = [r for r in rows if r["fault"] > 0.5]
    fault_succ = [r for r in fault_rows if r["success"] > 0.5]
    dual_rows = [r for r in rows if r["dual"] > 0.5]
    dual_succ = [r for r in dual_rows if r["success"] > 0.5]
    return {
        "success": sum(r["success"] for r in rows) / n,
        "err": sum(r["err"] for r in rows) / n,
        "violation": sum(r["violation"] for r in rows) / n,
        "energy": sum(r["energy"] for r in rows) / n,
        "contract": sum(r["contract"] for r in rows) / n,
        "swaps": sum(r["swaps"] for r in rows) / n,
        "recovery": sum(rec) / len(rec) if rec else float("nan"),
        "fault_success": (
            sum(r["success"] for r in fault_rows) / len(fault_rows)
            if fault_rows else 0.0
        ),
        "dual_success": (
            sum(r["success"] for r in dual_rows) / len(dual_rows)
            if dual_rows else 0.0
        ),
        "n_success": len(successes),
    }


def main() -> None:
    methods: Dict[str, Dict[str, bool]] = {
        "DIM-MW (R6)": dict(
            contract=False, adaptive=False, coupling=False, swap=False, load_ff=True
        ),
        "JAM-MW (Ours)": dict(
            contract=True, adaptive=True, coupling=True, swap=True, load_ff=True
        ),
        "JAM-no-swap": dict(
            contract=True, adaptive=True, coupling=True, swap=False, load_ff=True
        ),
        "JAM-fixed-K": dict(
            contract=True, adaptive=False, coupling=True, swap=True, load_ff=True
        ),
        "JAM-no-coupling": dict(
            contract=True, adaptive=True, coupling=False, swap=True, load_ff=True
        ),
    }
    seeds = range(20)
    print("=" * 78)
    print("JAM-MW 第 7 轮验证：20 seeds × 80 tasks/seed，异构 4 端口 + 关节耦合 + 故障注入")
    print("=" * 78)
    header = (
        f"{'Method':<17}{'Success':>8}{'FaultSucc':>10}{'DualSucc':>9}"
        f"{'TrackErr':>9}{'ViolRate':>9}{'Contract':>9}{'Recovery':>9}{'Energy':>8}"
    )
    print(header)
    print("-" * len(header))
    for name, flags in methods.items():
        agg = []
        for seed in seeds:
            agg.append(run_episode(flags, seed))
        def mean(key: str) -> float:
            vals = [a[key] for a in agg if not math.isnan(a[key])]
            return sum(vals) / len(vals) if vals else float("nan")
        print(
            f"{name:<17}{mean('success'):>8.3f}{mean('fault_success'):>10.3f}"
            f"{mean('dual_success'):>9.3f}{mean('err'):>9.3f}"
            f"{mean('violation'):>9.3f}{mean('contract'):>9.3f}"
            f"{mean('recovery'):>9.2f}{mean('energy'):>8.1f}"
        )


if __name__ == "__main__":
    main()
