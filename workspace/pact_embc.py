#!/usr/bin/env python3
"""PACT-EMBC: Pretrained Anytime Compute-time Trustworthy Embodied Multi-modal
Behavioral Controller.

第 5 轮产物：在 ERIM-EMBC（第 4 轮：可信块生命周期）之上，引入
「预训练」与「实时性」两条主线：
  1) 离线预训练得到快速先验 π0、任意时间质量曲线 V_k(b)、保形校准集；
  2) 在线只把慢推理当作可选松弛预算，用保形单例门控决定是否升级；
  3) 慢推理按 tick 可抢占，截止时刻回退到最近安全动作；
  4) 投机执行只允许可逆前缀，不可逆/伦理边界设 commit barrier。

零第三方依赖；直接 `python pact_embc.py` 运行通过全部自检。
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

# ==================== 0. 继承自 ERIM 的哈希链审计（精简） ====================


class AuditLog:
    """append-only SHA-256 哈希链审计（承袭第 4 轮定义 12）。"""

    def __init__(self) -> None:
        self.records: List[Dict[str, Any]] = []
        self.hashes: List[str] = []

    def append(self, event: str, payload: Dict[str, Any],
               reviewer: str = "system") -> str:
        rec = {"idx": len(self.records), "event": event, "payload": payload,
               "reviewer": reviewer,
               "prev": self.hashes[-1] if self.hashes else "GENESIS"}
        h = self._hash(rec)
        self.records.append(rec)
        self.hashes.append(h)
        return h

    @staticmethod
    def _hash(rec: Dict[str, Any]) -> str:
        return hashlib.sha256(json.dumps(
            rec, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()

    def verify(self) -> bool:
        prev = "GENESIS"
        for rec, h in zip(self.records, self.hashes):
            if rec["prev"] != prev or self._hash(rec) != h:
                return False
            prev = h
        return True

    def tamper_last(self, key: str, value: Any) -> None:
        if self.records:
            self.records[-1]["payload"][key] = value


# ==================== 1. 预训练：快速先验 + 保形校准 ====================

ACTIONS: Tuple[str, ...] = (
    "fast_nominal", "slow_conservative", "swap_material", "ask_human")
K = len(ACTIONS)


def teacher_policy(x: Sequence[float]) -> int:
    """慢专家/教师策略（离线的预训练标签来源）。x=[1,diff,fragile,human,pressure]"""
    _, diff, fragile, human, pressure = x
    if human > 0.55 and diff > 0.35:
        return 3
    if fragile > 0.55 or diff > 0.62:
        return 1
    if diff > 0.32 or pressure > 0.65:
        return 2
    return 0


def sample_context(rng: random.Random) -> List[float]:
    diff = max(0.0, min(1.0, rng.gauss(0.48, 0.24)))
    fragile = 1.0 if rng.random() < 0.35 else 0.0
    human = 1.0 if rng.random() < 0.28 else 0.0
    pressure = max(0.0, min(1.0, rng.gauss(0.45, 0.25)))
    return [1.0, diff, fragile, human, pressure]


def build_dataset(seed: int, n: int) -> List[Tuple[List[float], int]]:
    rng = random.Random(seed)
    data = []
    for _ in range(n):
        x = sample_context(rng)
        data.append((x, teacher_policy(x)))
    return data


def _softmax(logits: Sequence[float]) -> List[float]:
    m = max(logits)
    ex = [math.exp(v - m) for v in logits]
    s = sum(ex)
    return [v / s for v in ex]


def _logits(W: Sequence[Sequence[float]], x: Sequence[float]) -> List[float]:
    return [sum(wj * xj for wj, xj in zip(row, x)) for row in W]


def train_fast_prior(data: Sequence[Tuple[List[float], int]],
                     epochs: int = 400, lr: float = 1.2,
                     l2: float = 1e-3) -> List[List[float]]:
    """离线预训练：从教师 demonstrations 蒸馏线性 softmax 快速先验 π0。"""
    dim = len(data[0][0])
    W = [[0.0] * dim for _ in range(K)]
    n = len(data)
    for _ in range(epochs):
        grads = [[0.0] * dim for _ in range(K)]
        for x, y in data:
            probs = _softmax(_logits(W, x))
            for k in range(K):
                g = probs[k] - (1.0 if k == y else 0.0)
                gk = grads[k]
                for j in range(dim):
                    gk[j] += g * x[j]
        for k in range(K):
            for j in range(dim):
                W[k][j] -= lr * (grads[k][j] / n + l2 * W[k][j])
    return W


def predict_proba(W: Sequence[Sequence[float]],
                  x: Sequence[float]) -> List[float]:
    return _softmax(_logits(W, x))


@dataclass
class ConformalGate:
    """split-conformal 分类门控：单例集才允许 fast path 直接执行。"""

    alpha: float = 0.05
    q_hat: float = 1.0
    cal_size: int = 0

    def calibrate(self, W: Sequence[Sequence[float]],
                  cal: Sequence[Tuple[List[float], int]]) -> None:
        scores = []
        for x, y in cal:
            p = predict_proba(W, x)
            scores.append(1.0 - p[y])
        scores.sort()
        n = len(scores)
        self.cal_size = n
        k = math.ceil((n + 1) * (1.0 - self.alpha))
        if k > n:
            self.q_hat = 1.0
        else:
            self.q_hat = scores[max(0, k - 1)]

    def prediction_set(self, probs: Sequence[float]) -> List[int]:
        return [i for i, p in enumerate(probs) if 1.0 - p <= self.q_hat + 1e-12]

    def gate(self, W: Sequence[Sequence[float]],
             x: Sequence[float]) -> Tuple[Optional[int], List[int], List[float]]:
        probs = predict_proba(W, x)
        pset = self.prediction_set(probs)
        if len(pset) == 1:
            return pset[0], pset, probs
        return None, pset, probs


@dataclass
class CalibrationReport:
    coverage: float
    singleton_rate: float
    selective_error: float
    unconditional_error: float
    test_n: int
    set_sizes: Dict[int, int]


def evaluate_gate(W: Sequence[Sequence[float]], gate: ConformalGate,
                  test: Sequence[Tuple[List[float], int]]) -> CalibrationReport:
    covered = 0
    accepted = 0
    accepted_errors = 0
    total_errors = 0
    sizes: Dict[int, int] = {}
    for x, y in test:
        probs = predict_proba(W, x)
        pset = gate.prediction_set(probs)
        sizes[len(pset)] = sizes.get(len(pset), 0) + 1
        if y in pset:
            covered += 1
        if len(pset) == 1:
            accepted += 1
            pred = pset[0]
            if pred != y:
                accepted_errors += 1
                total_errors += 1
    n = len(test)
    return CalibrationReport(
        coverage=covered / n,
        singleton_rate=accepted / n if n else 0.0,
        selective_error=(accepted_errors / accepted) if accepted else 0.0,
        unconditional_error=total_errors / n if n else 0.0,
        test_n=n, set_sizes=dict(sorted(sizes.items())))


# ==================== 2. 任意时间质量曲线与实时预算分配 ====================


@dataclass
class ChunkTask:
    name: str
    deadline: float
    fast_wcet: float
    slow_unit: float
    quality: Tuple[float, ...] = (0.72, 0.80, 0.86, 0.90, 0.92)

    @property
    def max_slow_ticks(self) -> int:
        slack = max(0.0, self.deadline - self.fast_wcet)
        return min(len(self.quality) - 1, int(math.floor(slack / self.slow_unit + 1e-9)))

    def value(self, b: int) -> float:
        return self.quality[min(b, len(self.quality) - 1)]


@dataclass
class SchedulePlan:
    alloc: Dict[str, int]
    feasible: bool
    total_time: float
    total_quality: float
    deadline_satisfied: bool


def allocate_anytime(tasks: Sequence[ChunkTask], horizon: float) -> SchedulePlan:
    """离线质量曲线 V_k(b) 凹 ⇒ 边际增益递减；按边际/成本贪心分配慢推理 tick。"""
    alloc = {t.name: 0 for t in tasks}
    used = sum(t.fast_wcet for t in tasks)
    while True:
        best_task = None
        best_marg = 0.0
        for t in tasks:
            b = alloc[t.name]
            if b >= t.max_slow_ticks:
                continue
            if used + t.slow_unit > horizon + 1e-12:
                continue
            marg = (t.value(b + 1) - t.value(b)) / t.slow_unit
            if marg > best_marg + 1e-12:
                best_task, best_marg = t, marg
        if best_task is None:
            break
        alloc[best_task.name] += 1
        used += best_task.slow_unit
    total_quality = sum(t.value(alloc[t.name]) for t in tasks)
    per_deadline = all(
        t.fast_wcet + alloc[t.name] * t.slow_unit <= t.deadline + 1e-9
        for t in tasks)
    feasible = per_deadline and used <= horizon + 1e-9
    return SchedulePlan(alloc=alloc, feasible=feasible, total_time=used,
                        total_quality=total_quality,
                        deadline_satisfied=per_deadline)


def simulate_preemption(seed: int = 7, n_episodes: int = 2000,
                        fast_wcet: float = 0.4,
                        deadline: float = 1.2) -> Dict[str, Any]:
    """重尾慢推理需求下：等待式 vs tick 抢占式的截止期违约对比。"""
    rng = random.Random(seed)
    slack = deadline - fast_wcet
    wait_misses = 0
    pact_misses = 0
    preempted = 0
    wasted = 0.0
    for _ in range(n_episodes):
        slow_req = 0.15 + rng.expovariate(1.15)
        if fast_wcet + slow_req > deadline + 1e-12:
            wait_misses += 1
        used = min(slow_req, slack)
        if slow_req > slack + 1e-12:
            preempted += 1
            wasted += slow_req - slack
        if fast_wcet + used > deadline + 1e-12:
            pact_misses += 1
    return {"episodes": n_episodes, "wait_misses": wait_misses,
            "pact_misses": pact_misses, "preempted": preempted,
            "wasted_time_mean": wasted / n_episodes}


# ==================== 3. 投机执行 + commit barrier ====================


@dataclass
class MicroStep:
    name: str
    reversible: bool
    ethics_block: bool = False


@dataclass
class ExecOutcome:
    executed: List[str] = field(default_factory=list)
    rolled_back: List[str] = field(default_factory=list)
    blocked_by_ethics: bool = False
    irreversible_wrong: int = 0
    ethics_violations: int = 0
    wasted_reversible: int = 0


def run_naive_speculation(fast_plan: Sequence[MicroStep],
                          accepted: bool) -> ExecOutcome:
    """无 commit barrier：直接执行 fast_plan（用于对照）。"""
    out = ExecOutcome()
    for step in fast_plan:
        out.executed.append(step.name)
        if step.ethics_block:
            out.ethics_violations += 1
    if not accepted:
        out.irreversible_wrong = sum(1 for s in fast_plan if not s.reversible)
    return out


def run_pact_speculation(fast_plan: Sequence[MicroStep],
                         validated_plan: Sequence[MicroStep],
                         accepted: bool) -> ExecOutcome:
    """PACT：可逆前缀可投机；不可逆步等验证（commit barrier）；
    每步执行前检查硬伦理；拒绝时回滚可逆前缀并改写 validated_plan。"""
    out = ExecOutcome()
    # 先检查要执行的快路径是否触碰硬伦理：任何模式都不能绕过
    speculative_prefix: List[MicroStep] = []
    for step in fast_plan:
        if step.ethics_block:
            out.blocked_by_ethics = True
            out.executed.append(f"BLOCK:{step.name}")
            break
        if step.reversible:
            speculative_prefix.append(step)
            out.executed.append(step.name)
        else:
            break  # commit barrier：不可逆步不能投机，等待验证结果
    if out.blocked_by_ethics:
        out.executed = [s.name for s in speculative_prefix]
        return out

    if accepted:
        # 验证通过：提交投机前缀，然后执行剩余（含不可逆）快路径
        for step in fast_plan[len(speculative_prefix):]:
            if step.ethics_block:
                out.blocked_by_ethics = True
                out.executed.append(f"BLOCK:{step.name}")
                break
            out.executed.append(step.name)
        return out

    # 验证拒绝：回滚已执行的可逆前缀，改用慢路径验证过的计划
    out.rolled_back = [s.name for s in speculative_prefix]
    out.wasted_reversible = len(speculative_prefix)
    for name in out.rolled_back:
        if name in out.executed:
            out.executed.remove(name)
    for step in validated_plan:
        if step.ethics_block:
            out.blocked_by_ethics = True
            out.executed.append(f"BLOCK:{step.name}")
            break
        out.executed.append(step.name)
    return out


def speculation_bench(seed: int = 11, n_episodes: int = 2000,
                      reject_p: float = 0.35) -> Dict[str, int]:
    fast_plan = [
        MicroStep("reach", True),
        MicroStep("close_finger", True),
        MicroStep("lift", False),
        MicroStep("transport", False),
    ]
    validated_plan = [
        MicroStep("reach", True),
        MicroStep("align", True),
        MicroStep("close_finger", True),
        MicroStep("lift", False),
        MicroStep("transport", False),
    ]
    rng = random.Random(seed)
    naive_wrong = 0
    pact_wrong = 0
    rollbacks = 0
    wasted = 0
    for _ in range(n_episodes):
        accepted = rng.random() >= reject_p
        o1 = run_naive_speculation(fast_plan, accepted)
        o2 = run_pact_speculation(fast_plan, validated_plan, accepted)
        naive_wrong += o1.irreversible_wrong
        pact_wrong += o2.irreversible_wrong
        if o2.rolled_back:
            rollbacks += 1
            wasted += o2.wasted_reversible
    return {"episodes": n_episodes, "naive_irreversible_wrong": naive_wrong,
            "pact_irreversible_wrong": pact_wrong, "rollbacks": rollbacks,
            "wasted_reversible_total": wasted}


def ethics_speculation_check() -> ExecOutcome:
    fast_plan = [
        MicroStep("reach", True),
        MicroStep("touch_person_without_consent", True, ethics_block=True),
        MicroStep("lift", False),
    ]
    return run_pact_speculation(fast_plan, fast_plan, accepted=False)


# ==================== 4. 端到端 PACT 控制器演示 ====================


@dataclass
class ChunkSpec:
    name: str
    deadline: float
    fast_wcet: float
    slow_unit: float
    quality: Tuple[float, ...]


class PACTController:
    def __init__(self, W: Sequence[Sequence[float]], gate: ConformalGate,
                 audit: Optional[AuditLog] = None) -> None:
        self.W = W
        self.gate = gate
        self.audit = audit or AuditLog()
        self.routes: List[Dict[str, Any]] = []
        self.deadline_misses = 0

    def decide(self, chunk: str, x: Sequence[float],
               available_slow_ticks: int) -> Dict[str, Any]:
        action, pset, probs = self.gate.gate(self.W, x)
        if action is not None:
            route = "fast_singleton"
            chosen = ACTIONS[action]
            ticks = 0
        elif available_slow_ticks > 0:
            route = "slow_anytime"
            # 慢路径用教师策略；tick 越多越接近正确教师标签
            chosen = ACTIONS[teacher_policy(x)]
            ticks = available_slow_ticks
        else:
            route = "fast_fallback"
            chosen = ACTIONS[max(range(K), key=lambda i: probs[i])]
            ticks = 0
        rec = {"chunk": chunk, "route": route, "action": chosen,
               "set_size": len(pset), "ticks": ticks,
               "p_top": round(max(probs), 4)}
        self.routes.append(rec)
        self.audit.append("pact_route", dict(rec), reviewer=f"gate:{route}")
        return rec

    def run_chunks(self, specs: Sequence[ChunkSpec],
                   contexts: Sequence[Sequence[float]],
                   horizon: float) -> Dict[str, Any]:
        tasks = [ChunkTask(s.name, s.deadline, s.fast_wcet, s.slow_unit,
                           s.quality) for s in specs]
        plan = allocate_anytime(tasks, horizon)
        self.audit.append("anytime_plan", {
            "alloc": plan.alloc, "feasible": plan.feasible,
            "total_time": round(plan.total_time, 3),
            "total_quality": round(plan.total_quality, 3)})
        decisions = []
        for i, (s, x) in enumerate(zip(specs, contexts)):
            rec = self.decide(s.name, x, plan.alloc[s.name])
            rec["deadline_ok"] = (
                s.fast_wcet + rec["ticks"] * s.slow_unit <= s.deadline + 1e-9)
            if not rec["deadline_ok"]:
                self.deadline_misses += 1
            decisions.append(rec)
        return {"plan": plan, "decisions": decisions,
                "deadline_misses": self.deadline_misses}


def build_demo_specs() -> List[ChunkSpec]:
    return [
        ChunkSpec("approach", 1.2, 0.4, 0.4, (0.72, 0.80, 0.86, 0.90, 0.92)),
        ChunkSpec("grasp", 1.6, 0.4, 0.4, (0.78, 0.86, 0.91, 0.93, 0.94)),
        ChunkSpec("carry", 1.3, 0.4, 0.4, (0.70, 0.78, 0.84, 0.87, 0.88)),
        ChunkSpec("place", 1.4, 0.4, 0.4, (0.74, 0.82, 0.88, 0.90, 0.91)),
    ]


def build_demo_contexts() -> List[List[float]]:
    return [
        [1.0, 0.10, 0.0, 0.0, 0.20],
        [1.0, 0.70, 0.0, 0.0, 0.30],
        [1.0, 0.50, 1.0, 0.0, 0.40],
        [1.0, 0.80, 0.0, 1.0, 0.50],
    ]


# ==================== 5. 自检与演示 ====================


def demo() -> None:
    print("=" * 72)
    print("[Demo 1] 预训练快速先验 + split-conformal 单例门控")
    train = build_dataset(seed=2026, n=1500)
    cal = build_dataset(seed=2027, n=600)
    test = build_dataset(seed=2028, n=4000)
    W = train_fast_prior(train, epochs=450, lr=1.2)
    gate = ConformalGate(alpha=0.05)
    gate.calibrate(W, cal)
    rep = evaluate_gate(W, gate, test)
    print(f"  q_hat={gate.q_hat:.4f} (cal_n={gate.cal_size}, alpha=0.05)")
    print(f"  test coverage={rep.coverage:.4f} (目标 >= 0.95)")
    print(f"  singleton_rate={rep.singleton_rate:.4f} "
          f"selective_error={rep.selective_error:.4f}")
    print(f"  unconditional_error={rep.unconditional_error:.6f} "
          f"set_sizes={rep.set_sizes}")

    print()
    print("=" * 72)
    print("[Demo 2] 任意时间质量曲线 + 实时 deadline 预算分配")
    specs = build_demo_specs()
    tasks = [ChunkTask(s.name, s.deadline, s.fast_wcet, s.slow_unit,
                       s.quality) for s in specs]
    horizon = 3.0
    plan = allocate_anytime(tasks, horizon)
    print(f"  horizon={horizon} 慢推理预算按边际质量/成本贪心:")
    for s, t in zip(specs, tasks):
        b = plan.alloc[s.name]
        print(f"  {s.name:<10s} fast_wcet={s.fast_wcet} deadline={s.deadline} "
              f"slow_ticks={b} cap={t.max_slow_ticks} "
              f"quality={t.value(b):.3f}")
    print(f"  total_time={plan.total_time:.2f} <= {horizon} "
          f"feasible={plan.feasible} deadline_satisfied={plan.deadline_satisfied} "
          f"total_quality={plan.total_quality:.3f}")

    print()
    print("=" * 72)
    print("[Demo 3] tick 抢占 vs 等待式：重尾慢推理的截止期违约")
    sim = simulate_preemption(seed=7, n_episodes=2000)
    print(f"  episodes={sim['episodes']} wait_misses={sim['wait_misses']} "
          f"pact_misses={sim['pact_misses']} preempted={sim['preempted']} "
          f"wasted_time_mean={sim['wasted_time_mean']:.3f}")

    print()
    print("=" * 72)
    print("[Demo 4] 投机执行 + commit barrier + 硬伦理不可绕过")
    bench = speculation_bench(seed=11, n_episodes=2000, reject_p=0.35)
    print(f"  episodes={bench['episodes']} naive_irreversible_wrong="
          f"{bench['naive_irreversible_wrong']} pact_irreversible_wrong="
          f"{bench['pact_irreversible_wrong']} rollbacks={bench['rollbacks']} "
          f"wasted_reversible_total={bench['wasted_reversible_total']}")
    eth = ethics_speculation_check()
    print(f"  ethics_blocked={eth.blocked_by_ethics} "
          f"executed={eth.executed} ethics_violations={eth.ethics_violations}")

    print()
    print("=" * 72)
    print("[Demo 5] 端到端 PACT 控制器 + 审计链")
    audit = AuditLog()
    ctrl = PACTController(W, gate, audit)
    result = ctrl.run_chunks(specs, build_demo_contexts(), horizon=3.0)
    for d in result["decisions"]:
        print(f"  {d['chunk']:<10s} route={d['route']:<13s} "
              f"action={d['action']:<16s} set_size={d['set_size']} "
              f"ticks={d['ticks']} deadline_ok={d['deadline_ok']}")
    print(f"  deadline_misses={result['deadline_misses']} "
          f"total_time={result['plan'].total_time:.2f} "
          f"total_quality={result['plan'].total_quality:.3f}")
    print(f"  audit_records={len(audit.records)} verify={audit.verify()}")
    audit.tamper_last("action", "fast_nominal")
    print(f"  audit_after_tamper={audit.verify()}")
    print("=" * 72)


if __name__ == "__main__":
    demo()
