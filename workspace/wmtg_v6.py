#!/usr/bin/env python3
"""WMTG-ERIM: 世界模型门控的工具调用 (World-Model Tool-Gating with Epistemic Reliability)

零第三方依赖。运行: python wmtg_v6.py
承接第 5 轮 SC-GAM-CCG：把「控制器可靠性水平线」升级为
「世界模型预测 + 历史可靠性账本 + 认知不确定性」的三重门控工具调用。
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

# ==================== 1. 工具契约 ====================

@dataclass
class ToolContract:
    """工具调用契约：声明前置/后置条件、成本、风险与可逆性。"""
    name: str
    cost: float
    reversible: bool = True
    probe: bool = False
    preconditions: Tuple[str, ...] = ()
    postconditions: Tuple[str, ...] = ()
    risk: float = 0.0


class ToolRegistry:
    def __init__(self) -> None:
        self.tools: Dict[str, ToolContract] = {}

    def register(self, contract: ToolContract) -> None:
        self.tools[contract.name] = contract

    def names(self) -> List[str]:
        return list(self.tools.keys())

    def feasible(self, state: Dict[str, Any]) -> List[str]:
        return [n for n, c in self.tools.items()
                if all(state.get(p, True) for p in c.preconditions)]


# ==================== 2. 世界模型（集成线性 logistic + 认知不确定性）====================

def _sigmoid(z: float) -> float:
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    ez = math.exp(z)
    return ez / (1.0 + ez)


class EnsembleWorldModel:
    """预测 p(success | belief, tool) 的集成线性模型；成员方差 = 认知不确定性。

    特征包含 belief × tool 交互项，使线性模型能表达「不同上下文偏好不同工具」。
    """

    def __init__(self, dim: int, n_members: int = 5, lr: float = 0.15,
                 seed: int = 7) -> None:
        self.dim = dim
        self.n_members = n_members
        self.lr = lr
        self.rng = random.Random(seed)
        self.weights = [
            [self.rng.gauss(0.0, 0.3) for _ in range(dim)]
            for _ in range(n_members)
        ]
        self.n_updates = 0

    def predict(self, phi: List[float]) -> Tuple[float, float]:
        preds = [_sigmoid(sum(w * x for w, x in zip(ws, phi)))
                 for ws in self.weights]
        mean = sum(preds) / len(preds)
        var = sum((p - mean) ** 2 for p in preds) / len(preds)
        return mean, math.sqrt(max(var, 1e-12))

    def update(self, phi: List[float], target: float, mask_prob: float = 0.10) -> None:
        self.n_updates += 1
        for ws in self.weights:
            # 特征 dropout 维持集成多样性（近似 bootstrap）
            active = [x if self.rng.random() > mask_prob else 0.0 for x in phi]
            pred = _sigmoid(sum(w * x for w, x in zip(ws, active)))
            err = pred - target
            for i in range(self.dim):
                ws[i] -= self.lr * err * active[i] + 1e-4 * ws[i]


# ==================== 3. 历史可靠性账本（带遗忘的 Beta-Bernoulli）====================

class ReliabilityLedger:
    def __init__(self, decay: float = 0.99, prior_alpha: float = 1.0,
                 prior_beta: float = 1.0) -> None:
        self.decay = decay
        self.alpha: Dict[str, float] = {}
        self.beta: Dict[str, float] = {}
        self.prior_alpha = prior_alpha
        self.prior_beta = prior_beta

    def _ensure(self, tool: str) -> None:
        if tool not in self.alpha:
            self.alpha[tool] = self.prior_alpha
            self.beta[tool] = self.prior_beta

    def update(self, tool: str, success: bool) -> None:
        self._ensure(tool)
        self.alpha[tool] = self.alpha[tool] * self.decay + (1.0 if success else 0.0)
        self.beta[tool] = self.beta[tool] * self.decay + (0.0 if success else 1.0)

    def stats(self, tool: str) -> Tuple[float, float]:
        """返回 (后验均值, 有效样本精度 alpha+beta)。"""
        self._ensure(tool)
        a, b = self.alpha[tool], self.beta[tool]
        return a / (a + b), a + b


# ==================== 4. 工具调用门控 ====================

@dataclass
class GateDecision:
    tool: Optional[str]
    mode: str               # execute / probe / abstain
    fused_reliability: float = 0.0
    world_pred: float = 0.0
    uncertainty: float = 0.0
    score: float = 0.0


class ToolCallGate:
    """WMTG 门控：历史可靠性 × 世界模型预测，受不确定性与成本约束。"""

    def __init__(self, tau: float = 0.78, u_max: float = 0.12,
                 u_probe: float = 0.16, lambda_cost: float = 0.15,
                 gamma_u: float = 1.0, wm_precision_scale: float = 6.0,
                 eps: float = 1e-6) -> None:
        self.tau = tau
        self.u_max = u_max
        self.u_probe = u_probe
        self.lambda_cost = lambda_cost
        self.gamma_u = gamma_u
        self.wm_precision_scale = wm_precision_scale
        self.eps = eps

    def fuse(self, hist_mean: float, hist_precision: float,
             p_wm: float, u_wm: float) -> float:
        """精度加权融合：历史 Beta 后验与带不确定性的世界模型预测。"""
        wm_precision = self.wm_precision_scale / (u_wm * u_wm + self.eps)
        total = hist_precision + wm_precision
        if total <= self.eps:
            return hist_mean
        return (hist_precision * hist_mean + wm_precision * p_wm) / total

    def decide(self, belief: List[float], registry: ToolRegistry,
               model: EnsembleWorldModel, ledger: ReliabilityLedger,
               feature_fn, probe_tool: Optional[str] = None,
               history_only: bool = False) -> GateDecision:
        feasible = registry.feasible({"battery_ok": True})
        candidates = [t for t in feasible if not registry.tools[t].probe]
        probe = probe_tool if (probe_tool in feasible) else None

        best: Optional[GateDecision] = None
        min_u = float("inf")
        for tool in candidates:
            hist_mean, hist_prec = ledger.stats(tool)
            phi = feature_fn(belief, tool)
            p_wm, u_wm = model.predict(phi)
            min_u = min(min_u, u_wm)
            fused = hist_mean if history_only else self.fuse(
                hist_mean, hist_prec, p_wm, u_wm)
            cost = registry.tools[tool].cost
            score = fused - self.lambda_cost * cost - self.gamma_u * u_wm
            if fused < self.tau:
                continue
            if (not history_only) and u_wm > self.u_max:
                continue
            if best is None or score > best.score:
                best = GateDecision(tool, "execute", fused, p_wm, u_wm, score)

        # 认知不确定性过高时主动探测，降低下一轮信念熵
        if (not history_only) and probe is not None and \
                (min_u > self.u_probe or best is None):
            return GateDecision(probe, "probe", uncertainty=min_u)
        if best is None:
            return GateDecision(None, "abstain", uncertainty=min_u)
        return best


# ==================== 5. 仿真环境（上下文相关的工具成功率 + 信念观测）====================

P_MATRIX = {
    #            context 0  context 1  context 2
    "align":   (0.95,       0.55,      0.40),
    "grasp":   (0.50,       0.94,      0.52),
    "pour":    (0.42,       0.50,      0.95),
    "fast":    (0.80,       0.80,      0.80),   # 上下文无关的通用工具
}
PROBE = "scan"
TOOL_COSTS = {"align": 1.0, "grasp": 1.0, "pour": 1.0, "fast": 1.6, "scan": 0.2}
N_TOOLS = 5  # 4 task tools + probe


def build_registry() -> ToolRegistry:
    reg = ToolRegistry()
    reg.register(ToolContract("align", 1.0))
    reg.register(ToolContract("grasp", 1.0))
    reg.register(ToolContract("pour", 1.0))
    reg.register(ToolContract("fast", 1.6))
    reg.register(ToolContract("scan", 0.2, probe=True, postconditions=("belief_updated",)))
    return reg


def make_feature_fn(tool_names: List[str]):
    task_tools = [t for t in tool_names if t != PROBE]

    def feature_fn(belief: List[float], tool: str) -> List[float]:
        onehot = [1.0 if tool == t else 0.0 for t in task_tools]
        outer = [b * o for b in belief for o in onehot]
        return belief + onehot + outer + [1.0]

    return feature_fn, len(task_tools)


def observe(context: int, noise: float, rng: random.Random) -> List[float]:
    obs = [0.0, 0.0, 0.0]
    obs[context] = 1.0
    noisy = [max(0.0, v + rng.gauss(0.0, noise)) for v in obs]
    s = sum(noisy) or 1.0
    return [v / s for v in noisy]


def run_episode(seed: int, steps: int = 500, history_only: bool = False):
    rng = random.Random(seed)
    reg = build_registry()
    tool_names = reg.names()
    feature_fn, n_task = make_feature_fn(tool_names)
    dim = 3 + n_task + 3 * n_task + 1
    model = EnsembleWorldModel(dim=dim, n_members=5, lr=0.30, seed=seed + 11)
    ledger = ReliabilityLedger()
    gate = ToolCallGate(tau=0.75, u_max=0.12, u_probe=0.16,
                        lambda_cost=0.15, gamma_u=1.0, wm_precision_scale=6.0)

    context = rng.randrange(3)
    belief = [1 / 3, 1 / 3, 1 / 3]
    belief_noise = 0.55

    # 历史数据冷启动：模拟前几轮共享池积累的经验，训练世界模型与账本
    for _ in range(600):
        if rng.random() < 0.12:
            context = rng.choice([c for c in range(3) if c != context])
        belief = observe(context, 0.12, rng)
        tool = rng.choice([t for t in tool_names if t != PROBE])
        ok = 1 if rng.random() < P_MATRIX[tool][context] else 0
        ledger.update(tool, bool(ok))
        model.update(feature_fn(belief, tool), float(ok))
    context = rng.randrange(3)
    belief = [1 / 3, 1 / 3, 1 / 3]
    belief_noise = 0.55

    attempts = successes = probes = abstains = 0
    total_cost = 0.0
    calibration_pairs: List[Tuple[float, int]] = []
    uncertainties: List[float] = []

    for _ in range(steps):
        # 上下文偶发切换
        if rng.random() < 0.08:
            context = rng.choice([c for c in range(3) if c != context])
        # 用带噪观测更新信念（EMA）
        obs = observe(context, belief_noise, rng)
        belief = [0.75 * b + 0.25 * o for b, o in zip(belief, obs)]
        s = sum(belief) or 1.0
        belief = [b / s for b in belief]

        decision = gate.decide(belief, reg, model, ledger, feature_fn,
                               probe_tool=PROBE, history_only=history_only)
        if decision.mode == "abstain":
            abstains += 1
            continue
        if decision.mode == "probe":
            probes += 1
            total_cost += TOOL_COSTS[PROBE]
            belief_noise = 0.05  # 探测后获得更清晰的观测
            # 保持信念信息
            clean = observe(context, 0.03, rng)
            belief = list(clean)
            s = sum(belief) or 1.0
            belief = [b / s for b in belief]
            continue
        belief_noise = min(0.55, belief_noise + 0.03)  # 无探测时信念缓慢退化

        tool = decision.tool
        attempts += 1
        total_cost += TOOL_COSTS[tool]
        p = P_MATRIX[tool][context]
        success = 1 if rng.random() < p else 0
        successes += success
        ledger.update(tool, bool(success))
        phi = feature_fn(belief, tool)
        p_wm, u_wm = model.predict(phi)
        calibration_pairs.append((p_wm, success))
        uncertainties.append(u_wm)
        model.update(phi, float(success))

    success_rate = successes / attempts if attempts else 0.0
    cost_per_step = total_cost / steps
    ece = _ece(calibration_pairs)
    return {
        "success_rate": success_rate,
        "attempts": attempts,
        "probes": probes,
        "abstains": abstains,
        "cost_per_step": cost_per_step,
        "ece": ece,
        "mean_u": sum(uncertainties) / len(uncertainties) if uncertainties else 0.0,
    }


def _ece(pairs: List[Tuple[float, int]], n_bins: int = 8) -> float:
    if not pairs:
        return 0.0
    bins: List[List[Tuple[float, int]]] = [[] for _ in range(n_bins)]
    for p, y in pairs:
        idx = min(n_bins - 1, int(p * n_bins))
        bins[idx].append((p, y))
    total = len(pairs)
    err = 0.0
    for b in bins:
        if not b:
            continue
        avg_p = sum(p for p, _ in b) / len(b)
        avg_y = sum(y for _, y in b) / len(b)
        err += len(b) / total * abs(avg_p - avg_y)
    return err


# ==================== 6. 运行与验证 ====================

def main() -> None:
    print("=" * 64)
    print("[WMTG-ERIM] 世界模型门控的工具调用")
    print("=" * 64)

    # 单步组件演示
    reg = build_registry()
    tool_names = reg.names()
    feature_fn, n_task = make_feature_fn(tool_names)
    dim = 3 + n_task + 3 * n_task + 1
    model = EnsembleWorldModel(dim=dim, seed=3)
    ledger = ReliabilityLedger()
    gate = ToolCallGate()

    belief = [0.9, 0.05, 0.05]
    print("\n[Demo] 信念分布 belief =", [round(b, 2) for b in belief])
    for tool in ["align", "grasp", "pour", "fast"]:
        hist, prec = ledger.stats(tool)
        phi = feature_fn(belief, tool)
        pw, uw = model.predict(phi)
        fused = gate.fuse(hist, prec, pw, uw)
        print(f"  {tool:5s}: hist={hist:.3f}  wm={pw:.3f}±{uw:.3f}  fused={fused:.3f}")
    d = gate.decide(belief, reg, model, ledger, feature_fn, probe_tool=PROBE)
    print(f"  门控决策: mode={d.mode}, tool={d.tool}")

    # 多随机种子对照
    print("\n[Benchmark] 10 seeds × 500 steps")
    seeds = list(range(10))
    base = [run_episode(s, 500, history_only=True) for s in seeds]
    ours = [run_episode(s, 500, history_only=False) for s in seeds]

    def avg(runs, key):
        return sum(r[key] for r in runs) / len(runs)

    print(f"{'metric':<18}{'ERIM(仅账本)':>16}{'WMTG-ERIM':>16}")
    for key, label in [("success_rate", "任务成功率"),
                       ("attempts", "尝试次数"),
                       ("probes", "探测次数"),
                       ("abstains", "弃权次数"),
                       ("cost_per_step", "每步成本"),
                       ("ece", "预测校准ECE"),
                       ("mean_u", "平均不确定性")]:
        print(f"{label:<18}{avg(base, key):>16.4f}{avg(ours, key):>16.4f}")

    ok = avg(ours, "success_rate") > avg(base, "success_rate")
    safe = avg(ours, "success_rate") >= 0.75
    print(f"\n世界模型门控提升任务成功率: {ok}")
    print(f"门控后实测条件成功率 >= τ(0.75): {safe} "
          f"(实测 {avg(ours, 'success_rate'):.4f})")
    print("=" * 64)
    print("[最大风险] 世界模型在分布漂移下会给出过度自信的错误预测，")
    print("            若校准失效，融合可靠性可能把不安全工具放行。")
    print("=" * 64)


if __name__ == "__main__":
    main()
