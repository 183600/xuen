#!/usr/bin/env python3
"""PATC：姿态条件化的工具调用（Pose-Aware Tool Calling）
承接第 5 轮 SC-GAM-CCG，融合本轮灵感词「工具调用」「位姿估计」。

三个组件：
1. PoseBelief        —— 对角高斯位姿信念 (mu, Sigma) 与马氏距离
2. ToolContract      —— 工具契约：姿态前置条件 + 容差 + 成本 + 信息增益
3. PoseAwareToolCalling —— 门控执行 / 主动位姿探针 / 位姿可信度预算

零第三方依赖，运行 `python patc_v6.py` 复现实验结论。
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

DIM = 3  # (x, y, yaw)


# ==================== 0. 位姿信念 ====================

@dataclass
class PoseBelief:
    """对角高斯位姿信念 b_t(p) = N(mu, diag(var))。"""
    mu: List[float] = field(default_factory=lambda: [0.0] * DIM)
    var: List[float] = field(default_factory=lambda: [0.0] * DIM)

    def predict(self, q: List[float]) -> None:
        for i in range(DIM):
            self.var[i] += q[i]

    def mahalanobis2(self, target: List[float]) -> float:
        s = 0.0
        for i in range(DIM):
            s += (self.mu[i] - target[i]) ** 2 / max(self.var[i], 1e-12)
        return s

    def measurement_update(self, measurement: List[float],
                           noise_var: List[float]) -> None:
        for i in range(DIM):
            r = max(noise_var[i], 1e-12)
            k = self.var[i] / (self.var[i] + r)
            self.mu[i] += k * (measurement[i] - self.mu[i])
            self.var[i] *= (1.0 - k)

    def entropy(self) -> float:
        return 0.5 * sum(math.log(2.0 * math.pi * math.e * max(v, 1e-12))
                         for v in self.var)


# ==================== 1. 工具契约 ====================

@dataclass
class ToolContract:
    """工具契约 τ = <name, kind, pose_req, tol, cost, reliability, obs_var, info_gain>。

    kind == "act"   执行型工具（抓取/放置/插入），有姿态前置条件。
    kind == "probe" 观测型工具（重定位/视觉伺服/触觉探测），返回位姿观测。
    """
    name: str
    kind: str
    pose_req: List[float] = field(default_factory=lambda: [0.0] * DIM)
    tol: List[float] = field(default_factory=lambda: [0.1] * DIM)
    cost: float = 1.0
    reliability: float = 0.95
    obs_var: List[float] = field(default_factory=lambda: [1e-3] * DIM)
    info_gain: float = 1.0

    def predicted_success(self, belief: PoseBelief) -> float:
        """P_succ(τ) = reliability · exp(-1/2 · Σ (mu_i - req_i)^2 / (tol_i^2 + var_i))
        用期望误差（含方差）近似成功概率，方差越大越保守。"""
        d2 = 0.0
        for i in range(DIM):
            mu = belief.mu[i] - self.pose_req[i]
            d2 += (mu * mu + belief.var[i]) / (self.tol[i] ** 2)
        return max(0.0, min(1.0, self.reliability * math.exp(-0.5 * d2)))


# ==================== 2. PACT 决策器 ====================

@dataclass
class Decision:
    action: str          # "act" | "probe" | "ask" | "skip"
    tool: Optional[str]
    p_succ: float
    reason: str


class PoseAwareToolCalling:
    """姿态条件化门控 + 主动探针选择 + 位姿可信度预算。"""

    def __init__(self, gate_threshold: float = 0.55,
                 fail_cost: float = 10.0,
                 budget: float = 20.0,
                 euler_mu: float = 0.5):
        self.gate_threshold = gate_threshold
        self.fail_cost = fail_cost
        self.budget = budget
        self.remaining_budget = budget
        self.euler_mu = euler_mu  # 步长/风险厌恶系数

    # ---- 门控 ----
    def gate(self, tool: ToolContract, belief: PoseBelief) -> bool:
        return tool.predicted_success(belief) >= self.gate_threshold

    # ---- 主动位姿探针的期望价值 ----
    def probe_voi(self, probe: ToolContract, act: ToolContract,
                  belief: PoseBelief) -> float:
        """单步 VoI ≈ P_succ(after probe) - P_succ(now) 乘以失败成本 - 调用成本。"""
        p0 = act.predicted_success(belief)
        post = PoseBelief(list(belief.mu), list(belief.var))
        for i in range(DIM):
            r = max(probe.obs_var[i], 1e-12)
            post.var[i] = post.var[i] * r / (post.var[i] + r)
        p1 = act.predicted_success(post)
        return (p1 - p0) * (self.fail_cost + 1.0) - probe.cost

    def decide(self, act_tools: List[ToolContract],
               probe_tools: List[ToolContract],
               belief: PoseBelief) -> Decision:
        # 1) 选出预测成功率最高的执行型工具
        if not act_tools:
            return Decision("skip", None, 0.0, "no_act_tool")
        best_act = max(act_tools, key=lambda t: t.predicted_success(belief))
        p_best = best_act.predicted_success(belief)

        # 2) 通过姿态门控 -> 直接调用（PATC 的第一道闸门）
        if self.gate(best_act, belief):
            return Decision("act", best_act.name, p_best, "gate_passed")

        # 3) 未过门控 -> 按 VoI 选择主动位姿探针（第二道闸门）
        candidates: List[Tuple[float, ToolContract]] = []
        for probe in probe_tools:
            if probe.cost > self.remaining_budget:
                continue
            voi = self.probe_voi(probe, best_act, belief)
            if voi > 0:
                candidates.append((voi, probe))

        if candidates:
            voi, probe = max(candidates, key=lambda x: x[0])
            self.remaining_budget -= probe.cost
            return Decision("probe", probe.name, p_best,
                            f"voi={voi:.3f}")

        # 4) 无有价探针 -> 问人或安全跳过（继承 ERIM "该问才动手"）
        if self.remaining_budget > 1e-9 and best_act.predicted_success(belief) > 0.25:
            self.remaining_budget -= 3.0
            return Decision("ask", "human_confirm", p_best, "low_confidence_ask")
        return Decision("skip", None, p_best, "budget_exhausted")

    def reset(self) -> None:
        self.remaining_budget = self.budget


# ==================== 3. 仿真环境 ====================

@dataclass
class SimConfig:
    episodes: int = 300
    tasks_per_episode: int = 10
    drift_std: Tuple[float, ...] = (0.02, 0.02, 0.015)
    obs_noise: Tuple[float, ...] = (2e-3, 2e-3, 1e-3)
    tol: Tuple[float, ...] = (0.06, 0.06, 0.08)
    seed: int = 7


def _norm_err(e: List[float], tol: List[float]) -> float:
    return math.sqrt(sum((e[i] / tol[i]) ** 2 for i in range(DIM)) / DIM)


def run_simulation(policy: str, cfg: SimConfig) -> Dict[str, float]:
    rng = random.Random(cfg.seed)
    drift_var = [d * d for d in cfg.drift_std]
    obs_var = list(cfg.obs_noise)
    tol = list(cfg.tol)

    # 工具库
    def make_tools() -> List[ToolContract]:
        return [
            ToolContract("grasp", "act", [0, 0, 0], tol, cost=1.0,
                         reliability=0.97),
            ToolContract("place", "act", [0.05, 0, 0.1], tol, cost=1.2,
                         reliability=0.95),
            ToolContract("visual_servo", "probe", [0, 0, 0], tol,
                         cost=0.8, obs_var=obs_var),
            ToolContract("tactile_probe", "probe", [0, 0, 0], tol,
                         cost=0.5, obs_var=[1e-3, 1e-3, 4e-3]),
            ToolContract("relocalize", "probe", [0, 0, 0], tol,
                         cost=1.5, obs_var=[5e-4, 5e-4, 5e-4]),
        ]

    total_tasks = cfg.episodes * cfg.tasks_per_episode
    success = 0
    probe_calls = 0
    act_calls = 0
    ask_calls = 0
    skip_calls = 0
    precondition_failures = 0
    end_entropy = 0.0
    total_cost = 0.0

    for _ in range(cfg.episodes):
        # 每个任务重新初始化真实位姿误差与信念
        x = [rng.gauss(0, cfg.drift_std[i]) for i in range(DIM)]
        belief = PoseBelief([0.0] * DIM, [d * d for d in cfg.drift_std])
        act_tools = [t for t in make_tools() if t.kind == "act"]
        probe_tools = [t for t in make_tools() if t.kind == "probe"]
        controller = PoseAwareToolCalling()
        for _t in range(cfg.tasks_per_episode):
            # 漂移：真实位姿误差随机游走，信念方差同步增长
            for i in range(DIM):
                x[i] += rng.gauss(0, cfg.drift_std[i])
                belief.var[i] += drift_var[i]

            target_tool = act_tools[0]
            if policy == "eager":
                # 基线：不门控、不探测，直接调用
                act_calls += 1
                total_cost += 1.0
                ok = _norm_err(x, tol) <= 1.0 and rng.random() < target_tool.reliability
                if ok:
                    success += 1
                else:
                    precondition_failures += 1
                continue

            dec = controller.decide(act_tools, probe_tools, belief)
            if policy == "gate_only" and dec.action == "probe":
                dec = controller.decide(act_tools, [], belief)

            # 允许连续探测，直到门控执行 / 询问 / 放弃（受预算约束）
            for _guard in range(4):
                if dec.action != "probe":
                    break
                probe = next(t for t in probe_tools if t.name == dec.tool)
                probe_calls += 1
                total_cost += probe.cost
                z = [x[i] + rng.gauss(0, math.sqrt(probe.obs_var[i]))
                     for i in range(DIM)]
                belief.measurement_update(z, probe.obs_var)
                dec = controller.decide(act_tools, probe_tools, belief)

            if dec.action == "act":
                act_calls += 1
                total_cost += target_tool.cost
                ok = _norm_err(x, tol) <= 1.0 and rng.random() < target_tool.reliability
                if ok:
                    success += 1
                else:
                    precondition_failures += 1
            elif dec.action == "ask":
                ask_calls += 1
                total_cost += 3.0
                # 人工确认视为安全成功
                success += 1
            else:
                skip_calls += 1
        end_entropy += belief.entropy()

    return {
        "policy": policy,
        "success_rate": success / total_tasks,
        "act_calls_per_task": act_calls / total_tasks,
        "probe_calls_per_task": probe_calls / total_tasks,
        "ask_calls_per_task": ask_calls / total_tasks,
        "skip_calls_per_task": skip_calls / total_tasks,
        "precondition_fail_per_task": precondition_failures / total_tasks,
        "end_entropy": end_entropy / cfg.episodes,
        "cost_per_task": total_cost / total_tasks,
    }


def main() -> None:
    cfg = SimConfig()
    print("=== PATC 仿真：姿态条件化工具调用 ===")
    print(f"episodes={cfg.episodes}, tasks/ep={cfg.tasks_per_episode}, "
          f"drift={cfg.drift_std}, tol={cfg.tol}")
    rows = [run_simulation(p, cfg)
            for p in ("eager", "gate_only", "pact")]
    header = (f"{'policy':<10}{'success':>9}{'act/t':>8}{'probe/t':>9}"
              f"{'ask/t':>7}{'skip/t':>8}{'precond_fail/t':>16}{'cost/t':>8}")
    print(header)
    print("-" * len(header))
    for r in rows:
        print(f"{r['policy']:<10}{r['success_rate']:>9.3f}"
              f"{r['act_calls_per_task']:>8.3f}{r['probe_calls_per_task']:>9.3f}"
              f"{r['ask_calls_per_task']:>7.3f}{r['skip_calls_per_task']:>8.3f}"
              f"{r['precondition_fail_per_task']:>16.3f}"
              f"{r['cost_per_task']:>8.3f}")
    pact = rows[-1]
    eager = rows[0]
    print(f"\nPATC 相对 eager：成功率 {eager['success_rate']:.3f} -> "
          f"{pact['success_rate']:.3f}，前置条件失败 "
          f"{eager['precondition_fail_per_task']:.3f} -> "
          f"{pact['precondition_fail_per_task']:.3f}")


if __name__ == "__main__":
    main()
