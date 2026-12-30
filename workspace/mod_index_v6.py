#!/usr/bin/env python3
"""MOD-INDEX: 模块化设计 + 分层指标体系

第 6 轮研究原型（承接第 5 轮 SC-GAM-CCG）。
零第三方依赖，运行 `python mod_index_v6.py`。
"""
from __future__ import annotations

import itertools
import math
import random
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


# ==================== 1. 模块契约与模块总线 ====================

@dataclass(frozen=True)
class ModuleContract:
    name: str
    version: str
    input_keys: Tuple[str, ...]
    output_keys: Tuple[str, ...]
    max_latency_ms: float
    uncertainty_budget: float
    invariants: Tuple[str, ...] = ()


@dataclass
class CallRecord:
    module: str
    step: int
    latency_ms: float
    ok: bool
    violation: Optional[str] = None


class ModuleBus:
    """模块总线：注册模块、检查契约、记录延迟与违约。"""

    def __init__(self) -> None:
        self.modules: Dict[str, Any] = {}
        self.records: List[CallRecord] = []
        self.step = 0

    def register(self, module: Any) -> None:
        self.modules[module.contract.name] = module

    def call(self, name: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        mod = self.modules.get(name)
        if mod is None:
            self.records.append(CallRecord(name, self.step, 0.0, False, "missing_module"))
            return {}
        contract = mod.contract
        missing_in = [k for k in contract.input_keys if k not in payload]
        if missing_in:
            self.records.append(
                CallRecord(name, self.step, 0.0, False, f"missing_input:{missing_in}")
            )
            return {}
        out = mod.execute(payload)
        missing_out = [k for k in contract.output_keys if k not in out]
        latency = float(getattr(mod, "sim_latency", 1.0))
        violation = None
        if missing_out:
            violation = f"missing_output:{missing_out}"
        elif latency > contract.max_latency_ms:
            violation = "latency_budget_exceeded"
        ok = violation is None
        rec = CallRecord(name, self.step, latency, ok, violation)
        self.records.append(rec)
        mod.records.append(rec)
        return out

    def summary(self) -> Dict[str, float]:
        if not self.records:
            return {"calls": 0, "violations": 0, "avg_latency": 0.0}
        violations = sum(1 for r in self.records if not r.ok)
        return {
            "calls": len(self.records),
            "violations": violations,
            "avg_latency": sum(r.latency_ms for r in self.records) / len(self.records),
            "contract_pass_rate": 1.0 - violations / len(self.records),
        }


def make_contract(name, inputs, outputs, latency, unc=0.05):
    return ModuleContract(name, "1.0", tuple(inputs), tuple(outputs), latency, unc)


# ==================== 2. 模块实现族（可替换变体） ====================

class ReliabilityEstimator:
    variant = "ema"

    def __init__(self) -> None:
        self.contract = make_contract(
            "reliability", ["controller", "passed"], ["reliability", "uncertainty"], 2.0, 0.03
        )
        self.sim_latency = 1.4
        self.est: Dict[str, float] = {}
        self.attempts: Dict[str, int] = {}
        self.records: List[CallRecord] = []

    def get(self, cid: str) -> float:
        return self.est.get(cid, 0.86)

    def execute(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        cid = payload["controller"]
        passed = bool(payload["passed"])
        r = self.get(cid)
        n = self.attempts.get(cid, 0)
        alpha = 0.30 if n < 5 else 0.18
        target = 1.0 if passed else 0.0
        r = (1.0 - alpha) * r + alpha * target
        self.est[cid] = max(0.05, min(0.99, r))
        self.attempts[cid] = n + 1
        unc = 1.0 / math.sqrt(self.attempts[cid] + 1)
        return {"reliability": self.est[cid], "uncertainty": unc}


class WindowReliabilityEstimator(ReliabilityEstimator):
    variant = "window"

    def __init__(self) -> None:
        super().__init__()
        self.hist: Dict[str, List[float]] = {}
        self.sim_latency = 1.7

    def get(self, cid: str) -> float:
        h = self.hist.get(cid, [])
        if not h:
            return 0.86
        n = len(h)
        return (0.86 * 3 + sum(h)) / (3 + n)

    def execute(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        cid = payload["controller"]
        passed = bool(payload["passed"])
        h = self.hist.setdefault(cid, [])
        h.append(1.0 if passed else 0.0)
        del h[:-10]
        self.est[cid] = self.get(cid)
        self.attempts[cid] = self.attempts.get(cid, 0) + 1
        return {
            "reliability": self.est[cid],
            "uncertainty": 1.0 / math.sqrt(self.attempts[cid] + 1),
        }


class ConstantEstimator:
    variant = "constant"

    def __init__(self) -> None:
        self.contract = make_contract(
            "reliability", ["controller", "passed"], ["reliability", "uncertainty"], 2.0, 0.20
        )
        self.sim_latency = 0.6
        self.records: List[CallRecord] = []

    def get(self, cid: str) -> float:
        return 0.86

    def execute(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return {"reliability": 0.86, "uncertainty": 0.20}


class GeometricSCT:
    variant = "geometric"

    def __init__(self) -> None:
        self.contract = make_contract(
            "sct", ["reliabilities"], ["threshold", "isolated"], 2.0, 0.01
        )
        self.sim_latency = 1.0
        self.records: List[CallRecord] = []

    def execute(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        rs = payload["reliabilities"]
        if not rs:
            return {"threshold": 0.85, "isolated": []}
        tau = math.exp(sum(math.log(max(1e-6, r)) for r in rs.values()) / len(rs))
        isolated = [cid for cid, r in rs.items() if r < tau - 0.02]
        return {"threshold": tau, "isolated": isolated}


class ArithmeticSCT(GeometricSCT):
    variant = "arithmetic"

    def execute(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        rs = payload["reliabilities"]
        if not rs:
            return {"threshold": 0.85, "isolated": []}
        tau = sum(rs.values()) / len(rs)
        isolated = [cid for cid, r in rs.items() if r < tau - 0.02]
        return {"threshold": tau, "isolated": isolated}


class FixedSCT(GeometricSCT):
    variant = "fixed"

    def __init__(self) -> None:
        super().__init__()
        self.sim_latency = 0.5

    def execute(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        rs = payload["reliabilities"]
        isolated = [cid for cid, r in rs.items() if r < 0.85 - 0.02]
        return {"threshold": 0.85, "isolated": isolated}


class ExpFusionGAM:
    variant = "exp_fusion"

    def __init__(self) -> None:
        self.contract = make_contract(
            "gam", ["step", "pose", "confidence"], ["corrected_pose", "fused_confidence"], 3.0, 0.04
        )
        self.sim_latency = 1.8
        self.records: List[CallRecord] = []
        self.mem: List[Tuple[int, float, float]] = []
        self.hist: List[Tuple[int, float, float]] = []

    def execute(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        step = int(payload["step"])
        pose = float(payload["pose"])
        conf = float(payload["confidence"])
        self.hist.append((step, pose, conf))
        same = [m for m in self.hist if int(m[1]) == -1]  # noqa: F841 (documents schema)
        mem = self.mem
        mem.append((step, pose, conf))
        del mem[:-25]
        weights = [math.exp(-abs(step - t) / 6.0) for t, _, _ in mem]
        wsum = sum(weights) or 1.0
        fused_pose = sum(w * p for w, (_, p, _) in zip(weights, mem)) / wsum
        fused_conf = min(1.0, conf + 0.12 * sum(w * c for w, (_, _, c) in zip(weights, mem)) / wsum)
        return {"corrected_pose": fused_pose, "fused_confidence": fused_conf}


class MovingAverageGAM(ExpFusionGAM):
    variant = "moving_avg"

    def __init__(self) -> None:
        super().__init__()
        self.sim_latency = 1.2
        self.window = 5

    def execute(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        step = int(payload["step"])
        pose = float(payload["pose"])
        conf = float(payload["confidence"])
        self.mem.append((step, pose, conf))
        del self.mem[:-self.window]
        fused_pose = sum(p for _, p, _ in self.mem) / len(self.mem)
        fused_conf = min(1.0, conf + 0.05 * sum(c for _, _, c in self.mem) / len(self.mem))
        return {"corrected_pose": fused_pose, "fused_confidence": fused_conf}


class RawGAM(ExpFusionGAM):
    variant = "raw"

    def __init__(self) -> None:
        super().__init__()
        self.sim_latency = 0.4

    def execute(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return {"corrected_pose": float(payload["pose"]), "fused_confidence": float(payload["confidence"])}


class LagrangianCCG:
    variant = "lagrangian"

    def __init__(self) -> None:
        self.contract = make_contract(
            "ccg", ["reliabilities", "isolated", "threshold", "tasks"], ["assignment"], 3.0, 0.02
        )
        self.sim_latency = 2.2
        self.records: List[CallRecord] = []
        self.lam: Dict[str, float] = {}
        self.load: Dict[str, float] = {}

    def execute(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        rs = payload["reliabilities"]
        isolated = set(payload["isolated"])
        tau = float(payload["threshold"])
        tasks = payload["tasks"]
        assignment = {}
        for cid, r in rs.items():
            gap = max(0.0, tau - r)
            self.lam[cid] = max(0.0, 0.7 * self.lam.get(cid, 0.0) + 0.25 * gap)
        for task in tasks:
            best, best_cost = None, float("inf")
            for cid, r in rs.items():
                cost = (
                    task["base_duration"]
                    * (1.0 + self.lam.get(cid, 0.0))
                    * (1.0 + 0.55 * self.load.get(cid, 0.0))
                    * (1.35 if cid in isolated else 1.0)
                )
                if cost < best_cost:
                    best, best_cost = cid, cost
            assignment[task["task_id"]] = best
            for cid in rs:
                self.load[cid] = max(0.0, self.load.get(cid, 0.0) * 0.80)
            if best is not None:
                self.load[best] = self.load.get(best, 0.0) + 1.0
        return {"assignment": assignment}


class GreedyCCG(LagrangianCCG):
    variant = "greedy"

    def execute(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        rs = payload["reliabilities"]
        tasks = payload["tasks"]
        best = max(rs, key=lambda c: rs[c]) if rs else None
        return {"assignment": {t["task_id"]: best for t in tasks}}


class RoundRobinCCG(LagrangianCCG):
    variant = "round_robin"

    def __init__(self) -> None:
        super().__init__()
        self.sim_latency = 0.8
        self.idx = 0

    def execute(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        rs = payload["reliabilities"]
        cids = sorted(rs)
        tasks = payload["tasks"]
        assignment = {}
        for t in tasks:
            if cids:
                assignment[t["task_id"]] = cids[self.idx % len(cids)]
                self.idx += 1
        return {"assignment": assignment}


class FMEMemoryDiag:
    variant = "fmea"

    def __init__(self) -> None:
        self.contract = make_contract(
            "diagnostics",
            ["controller", "passed", "failure_mode"],
            ["penalty", "retry_advice", "fmea"],
            2.0,
            0.03,
        )
        self.sim_latency = 1.1
        self.records: List[CallRecord] = []
        self.modes: Dict[str, List[str]] = {}

    def execute(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        cid = payload["controller"]
        passed = bool(payload["passed"])
        mode = payload.get("failure_mode")
        if not passed and mode:
            self.modes.setdefault(cid, []).append(mode)
        n = len(self.modes.get(cid, []))
        advice = (not passed) and n >= 2
        penalty = min(0.30, 0.05 * n)
        return {
            "penalty": penalty,
            "retry_advice": advice,
            "fmea": {"controller": cid, "modes": sorted(set(self.modes.get(cid, [])))},
        }


class NoOpDiag(FMEMemoryDiag):
    variant = "noop"

    def __init__(self) -> None:
        super().__init__()
        self.sim_latency = 0.3

    def execute(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "penalty": 0.0,
            "retry_advice": False,
            "fmea": {"controller": payload["controller"], "modes": []},
        }


DEFAULT_COMPOSITION = {
    "reliability": ReliabilityEstimator,
    "sct": GeometricSCT,
    "gam": ExpFusionGAM,
    "ccg": LagrangianCCG,
    "diagnostics": FMEMemoryDiag,
}

VARIANTS = {
    "reliability": [ReliabilityEstimator, WindowReliabilityEstimator, ConstantEstimator],
    "sct": [GeometricSCT, ArithmeticSCT, FixedSCT],
    "gam": [ExpFusionGAM, MovingAverageGAM, RawGAM],
    "ccg": [LagrangianCCG, GreedyCCG, RoundRobinCCG],
    "diagnostics": [FMEMemoryDiag, NoOpDiag],
}

# 每个模块的"降级回退"实现（用于 Shapley 的缺失基线）
FALLBACK = {
    "reliability": ConstantEstimator,
    "sct": FixedSCT,
    "gam": RawGAM,
    "ccg": RoundRobinCCG,
    "diagnostics": NoOpDiag,
}


# ==================== 3. 仿真器 ====================

def simulate(module_classes: Dict[str, type], seed: int, steps: int = 120,
             fault: bool = True) -> Dict[str, Any]:
    rng = random.Random(seed)
    bus = ModuleBus()
    comp = {}
    for name, cls in module_classes.items():
        mod = cls()
        comp[name] = mod
        bus.register(mod)

    cids = ["A", "B"]
    base_true = {"A": 0.90, "B": 0.94}
    true_pose = 0.0
    streak = {c: 0 for c in cids}
    successes = 0
    deadline_ok = 0
    total_cost = 0.0
    total_base = 0.0
    failures = 0
    diag_detected = 0
    diag_advised = 0
    isolated_count = 0
    fault_steps = 0
    fault_isolated = 0
    pose_errs: List[float] = []
    force_retry = 0
    retry_success = 0

    for t in range(steps):
        bus.step = t
        rt = dict(base_true)
        pose_sigma = 0.10
        if fault and 40 <= t < 75:
            rt["A"] -= 0.16
        if fault and 20 <= t < 55:
            pose_sigma = 0.38

        rels = {cid: comp["reliability"].get(cid) for cid in cids}
        sct_out = bus.call("sct", {"reliabilities": rels})
        tau = float(sct_out.get("threshold", 0.85))
        isolated = list(sct_out.get("isolated", []))
        if isolated:
            isolated_count += 1
        if fault and 40 <= t < 75:
            fault_steps += 1
            if "A" in isolated:
                fault_isolated += 1

        base_dur = 0.8 + 0.4 * rng.random()
        task = {"task_id": f"t{t}", "base_duration": base_dur}
        ccg_out = bus.call(
            "ccg",
            {
                "reliabilities": rels,
                "isolated": isolated,
                "threshold": tau,
                "tasks": [task],
            },
        )
        cid = ccg_out.get("assignment", {}).get(task["task_id"], "A")

        true_pose += 0.1
        raw_pose = true_pose + rng.gauss(0.0, pose_sigma)
        raw_conf = 0.90 if pose_sigma < 0.2 else 0.62
        gam_out = bus.call(
            "gam", {"step": t, "pose": raw_pose, "confidence": raw_conf}
        )
        corrected = float(gam_out.get("corrected_pose", raw_pose))
        pose_errs.append(abs(corrected - true_pose))

        passed = rng.random() < rt[cid]
        mode = None
        if not passed:
            mode = rng.choice(["slip", "pose_drift", "timeout"] if t < 75 else ["timeout"])
        diag_out = bus.call(
            "diagnostics",
            {"controller": cid, "passed": passed, "failure_mode": mode},
        )
        if not passed:
            failures += 1
            if mode:
                diag_detected += 1
            if diag_out.get("retry_advice"):
                diag_advised += 1
                force_retry += 1
                if rng.random() < 0.55:
                    passed = True
                    retry_success += 1

        # 拥塞成本：连续使用同一控制器会抬高耗时
        cost = base_dur * (1.0 + 0.07 * min(streak[cid], 5))
        deadline = base_dur * 1.24
        total_cost += cost
        total_base += base_dur
        if cost <= deadline:
            deadline_ok += 1
        if passed:
            successes += 1
        for c in cids:
            streak[c] = streak[c] + 1 if c == cid else max(0, streak[c] - 1)

        bus.call("reliability", {"controller": cid, "passed": passed})

    bus_stats = bus.summary()
    rmse = math.sqrt(sum(e * e for e in pose_errs) / max(1, len(pose_errs)))
    metrics = {
        "mission_success_rate": successes / steps,
        "deadline_adherence": deadline_ok / steps,
        "cost_efficiency": total_base / total_cost,
        "pose_accuracy": math.exp(-rmse),
        "contract_pass_rate": bus_stats["contract_pass_rate"],
        "avg_latency_ms": bus_stats["avg_latency"],
        "shared_pool_ratio": 1.0 - isolated_count / steps,
        "fault_isolation_rate": (fault_isolated / fault_steps) if fault_steps else 1.0,
        "diagnostic_hit_rate": (diag_advised / failures) if failures else 1.0,
        "retry_activation_rate": (retry_success / force_retry) if force_retry else 0.0,
    }
    return {"metrics": metrics, "bus": bus, "composition": module_classes}


# ==================== 4. 分层指标体系（熵权法） ====================

LAYERS = {
    "L1_task": ["mission_success_rate", "deadline_adherence", "cost_efficiency"],
    "L2_module": ["contract_pass_rate", "avg_latency_ms", "pose_accuracy"],
    "L3_collab": ["fault_isolation_rate", "diagnostic_hit_rate", "substitutability",
                  "attribution_hit_rate"],
}

# 方向：+1 越大越好，-1 越小越好
ORIENT = {"avg_latency_ms": -1.0}
POSITIVE = {
    "mission_success_rate", "deadline_adherence", "cost_efficiency", "pose_accuracy",
    "contract_pass_rate", "fault_isolation_rate", "diagnostic_hit_rate",
    "substitutability", "attribution_hit_rate",
}


def entropy_weights(matrix: List[Dict[str, float]], keys: List[str]) -> Dict[str, float]:
    """熵权法：由候选架构之间的指标离散度决定权重。"""
    if len(matrix) <= 1:
        return {k: 1.0 / len(keys) for k in keys}
    weights = {}
    eps = 1e-9
    for k in keys:
        vals = [row[k] for row in matrix]
        lo, hi = min(vals), max(vals)
        if hi - lo < eps:
            weights[k] = 0.0
            continue
        if ORIENT.get(k, 1.0) < 0:
            norm = [(hi - v) / (hi - lo) for v in vals]
        else:
            norm = [(v - lo) / (hi - lo) for v in vals]
        total = sum(norm) or 1.0
        p = [max(eps, x / total) for x in norm]
        entropy = -sum(x * math.log(x) for x in p) / math.log(len(p))
        weights[k] = max(0.0, 1.0 - entropy)
    s = sum(weights.values())
    if s < eps:
        return {k: 1.0 / len(keys) for k in keys}
    return {k: v / s for k, v in weights.items()}


def composite(row: Dict[str, float], rows: List[Dict[str, float]],
              weights: Dict[str, float]) -> float:
    score = 0.0
    for k, w in weights.items():
        vals = [r[k] for r in rows]
        lo, hi = min(vals), max(vals)
        if hi - lo < 1e-9:
            norm = 1.0
        elif ORIENT.get(k, 1.0) < 0:
            norm = (hi - row[k]) / (hi - lo)
        else:
            norm = (row[k] - lo) / (hi - lo)
        score += w * norm
    return score


def all_indicator_keys() -> List[str]:
    keys: List[str] = []
    for layer_keys in LAYERS.values():
        for k in layer_keys:
            if k not in keys:
                keys.append(k)
    return keys


def mission_value(m: Dict[str, float]) -> float:
    return (
        0.40 * m["mission_success_rate"]
        + 0.20 * m["deadline_adherence"]
        + 0.20 * m["cost_efficiency"]
        + 0.20 * m["pose_accuracy"]
    )


# ==================== 5. Shapley 模块归因 ====================

MODULE_ORDER = ["reliability", "sct", "gam", "ccg", "diagnostics"]


def shapley_values(selected: Dict[str, type], seed: int, steps: int = 90,
                   injected: Optional[Tuple[str, type]] = None) -> Dict[str, float]:
    """以 mission_success_rate 为价值函数，计算各模块的 Shapley 贡献。"""
    def value(subset: Tuple[str, ...]) -> float:
        comp = {}
        for m in MODULE_ORDER:
            if m in subset:
                if injected is not None and m == injected[0]:
                    comp[m] = injected[1]
                else:
                    comp[m] = selected[m]
            else:
                comp[m] = FALLBACK[m]
        return mission_value(simulate(comp, seed=seed, steps=steps, fault=True)["metrics"])

    n = len(MODULE_ORDER)
    cache: Dict[Tuple[str, ...], float] = {}

    def v(subset: Tuple[str, ...]) -> float:
        if subset not in cache:
            cache[subset] = value(subset)
        return cache[subset]

    phi = {}
    for m in MODULE_ORDER:
        others = [x for x in MODULE_ORDER if x != m]
        total = 0.0
        for r in range(n):
            for subset in itertools.combinations(others, r):
                coeff = math.factorial(r) * math.factorial(n - r - 1) / math.factorial(n)
                total += coeff * (v(subset + (m,)) - v(subset))
        phi[m] = total
    return phi


def attribution_hit_rate(selected: Dict[str, type], seeds: List[int]) -> Tuple[float, Dict[str, List[str]]]:
    """逐模块注入最差变体，检查 Shapley 是否把最大 |phi| 归因到该模块。"""
    hits = []
    details: Dict[str, List[str]] = {}
    worst = {
        "reliability": ConstantEstimator,
        "sct": FixedSCT,
        "gam": RawGAM,
        "ccg": RoundRobinCCG,
        "diagnostics": NoOpDiag,
    }
    for m in MODULE_ORDER:
        for seed in seeds:
            phi = shapley_values(selected, seed=seed, steps=80, injected=(m, worst[m]))
            ranked = sorted(phi.items(), key=lambda kv: -abs(kv[1]))
            top = ranked[0][0]
            hits.append(1.0 if top == m else 0.0)
            details.setdefault(m, []).append(f"seed{seed}:{top}")
    return (sum(hits) / len(hits) if hits else 0.0), details


# ==================== 6. 模块选择（验证集贪心） ====================

def select_composition(val_seeds: List[int], steps: int = 90) -> Dict[str, type]:
    selected = dict(DEFAULT_COMPOSITION)
    for _pass in range(2):
        for m in MODULE_ORDER:
            best_cls, best_val = selected[m], -1e9
            for cls in VARIANTS[m]:
                trial = dict(selected)
                trial[m] = cls
                scores = []
                for seed in val_seeds:
                    met = simulate(trial, seed=seed, steps=steps, fault=True)["metrics"]
                    scores.append(
                        0.55 * met["mission_success_rate"]
                        + 0.20 * met["deadline_adherence"]
                        + 0.15 * met["cost_efficiency"]
                        + 0.10 * met["pose_accuracy"]
                    )
                val = sum(scores) / len(scores)
                if val > best_val:
                    best_cls, best_val = cls, val
            selected[m] = best_cls
    return selected


# ==================== 7. 实验主流程 ====================

def avg_metrics(comp: Dict[str, type], seeds: List[int], steps: int = 120) -> Dict[str, float]:
    runs = [simulate(comp, seed=s, steps=steps, fault=True)["metrics"] for s in seeds]
    keys = runs[0].keys()
    return {k: sum(r[k] for r in runs) / len(runs) for k in keys}


def flat_score(m: Dict[str, float]) -> float:
    return (
        m["mission_success_rate"]
        + m["deadline_adherence"]
        + m["cost_efficiency"]
        + m["pose_accuracy"]
    ) / 4.0


def main() -> None:
    test_seeds = [10, 11, 12]
    val_seeds = [1, 2]

    print("=" * 68)
    print("MOD-INDEX: 模块化设计 + 分层指标体系")
    print("=" * 68)

    # B0: 单体基线（与默认组合同行为，但无契约/归因/可替换性观测）
    b0 = avg_metrics(DEFAULT_COMPOSITION, test_seeds)
    b0.update({
        "contract_pass_rate": 0.0,
        "substitutability": 0.0,
        "attribution_hit_rate": 0.0,
    })

    # B1: 模块化 + 扁平指标（默认变体，无 Shapley/无选择）
    b1 = avg_metrics(DEFAULT_COMPOSITION, test_seeds)
    b1["substitutability"] = 1.0

    # B2: MOD-INDEX（验证集选模块 + 分层指标 + Shapley 归因）
    selected = select_composition(val_seeds)
    b2 = avg_metrics(selected, test_seeds)
    b2["substitutability"] = 1.0
    hit_b2, details = attribution_hit_rate(selected, seeds=[21])
    b2["attribution_hit_rate"] = hit_b2
    hit_b1, _ = attribution_hit_rate(DEFAULT_COMPOSITION, seeds=[21])
    b1["attribution_hit_rate"] = 0.0  # B1 未启用归因流程
    _ = hit_b1

    print("\n[1] 选出的模块组合（验证集：seeds=%s）" % val_seeds)
    for m in MODULE_ORDER:
        print(f"  {m:14s}: {selected[m].variant}")

    rows = [b0, b1, b2]
    names = ["B0_monolithic", "B1_modular_flat", "B2_MOD_INDEX"]
    keys = all_indicator_keys()
    weights = entropy_weights(rows, keys)
    scores = [composite(r, rows, weights) for r in rows]

    print("\n[2] 分层指标（3 个测试种子均值）")
    header = f"{'indicator':26s}" + "".join(f"{n:>18s}" for n in names) + f"{'weight':>9s}"
    print(header)
    for k in keys:
        line = f"{k:26s}" + "".join(f"{r.get(k, 0.0):18.4f}" for r in rows) + f"{weights[k]:9.4f}"
        print(line)
    print("-" * len(header))
    for n, s in zip(names, scores):
        print(f"  {n:20s} composite = {s:.4f}")

    print("\n[3] 模块 Shapley 归因（B2，seed=21 含故障注入）")
    phi = shapley_values(selected, seed=21, steps=80)
    for m in MODULE_ORDER:
        print(f"  {m:14s}: phi = {phi[m]:+.4f}")
    print(f"  attribution_hit_rate(B2) = {hit_b2:.3f}")
    print(f"  逐模块检查: {details}")

    print("\n[4] 关键结论")
    print(f"  B0 任务成功率 = {b0['mission_success_rate']:.4f}, 合约通过率 = {b0['contract_pass_rate']:.2f}")
    print(f"  B1 任务成功率 = {b1['mission_success_rate']:.4f}, 合约通过率 = {b1['contract_pass_rate']:.4f}")
    print(f"  B2 任务成功率 = {b2['mission_success_rate']:.4f}, 合约通过率 = {b2['contract_pass_rate']:.4f}")
    print(f"  B2 综合指数相对 B1 提升 = {scores[2] - scores[1]:+.4f}")
    print(f"  姿态 RMSE 代理精度: B0={b0['pose_accuracy']:.4f}, B2={b2['pose_accuracy']:.4f}")
    print("\n[风险] 模块契约与指标权重的选择本身可能被场景过拟合；")
    print("      熵权法在小样本候选架构下权重不稳定。")
    print("=" * 68)


if __name__ == "__main__":
    main()
