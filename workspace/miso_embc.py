#!/usr/bin/env python3
"""MISO-EMBC 合成自检：
指标索引（Metric-Indexed） + 状态隔离（State-Isolated）的具身行为控制器。
纯标准库实现，可直接运行。
"""
from __future__ import annotations

import copy
import math
import random
import statistics
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set, Tuple


# ============================================================
# 1. 指标体系：带类型、归一化、DAG 聚合、硬约束与不确定度
# ============================================================

class MetricError(Exception):
    pass


class IsolationError(Exception):
    pass


@dataclass(frozen=True)
class MetricSpec:
    key: str
    unit: str
    direction: str                 # "max" / "min"
    lo_ref: float
    hi_ref: float
    source_partition: str
    agg: str = "mean"              # mean / p95
    constraint_op: Optional[str] = None   # "<=" / ">=" / "=="
    constraint_value: Optional[float] = None
    description: str = ""

    def normalize(self, value: float) -> float:
        span = self.hi_ref - self.lo_ref
        if span <= 0:
            raise MetricError(f"bad refs for {self.key}")
        v = ((value - self.lo_ref) / span if self.direction == "max"
             else (self.hi_ref - value) / span)
        return max(0.0, min(1.0, v))


@dataclass(frozen=True)
class GroupSpec:
    key: str
    weights: Dict[str, float]


class MetricLedger:
    """追加式指标账本：每一条记录都带来源分区、epoch 和溯源。"""

    def __init__(self, system: "MetricSystem"):
        self.system = system
        self.records: List[Dict[str, Any]] = []
        self.rejected = 0

    def append(self, key: str, value: float, partition: str,
               epoch: int = 0, provenance: str = "") -> None:
        spec = self.system.specs.get(key)
        if spec is None:
            self.rejected += 1
            raise MetricError(f"unknown metric {key}")
        if spec.source_partition != partition:
            self.rejected += 1
            raise IsolationError(
                f"metric {key} must be emitted by {spec.source_partition}, "
                f"got {partition}")
        self.records.append({
            "key": key, "value": float(value), "unit": spec.unit,
            "partition": partition, "epoch": epoch,
            "provenance": provenance,
        })

    def samples(self) -> Dict[str, List[float]]:
        out: Dict[str, List[float]] = {}
        for r in self.records:
            out.setdefault(r["key"], []).append(r["value"])
        return out

    def fingerprint(self) -> int:
        # 仅用于演示不可变账本的顺序敏感指纹
        h = 1469598103934665603
        for r in self.records:
            for ch in f"{r['key']}:{r['value']:.6f}:{r['partition']};":
                h = ((h ^ ord(ch)) * 1099511628211) & ((1 << 64) - 1)
        return h


class MetricSystem:
    def __init__(self, root: str):
        self.root = root
        self.specs: Dict[str, MetricSpec] = {}
        self.groups: Dict[str, GroupSpec] = {}
        self._order: List[str] = []

    def add_leaf(self, spec: MetricSpec) -> "MetricSystem":
        self.specs[spec.key] = spec
        self._order.append(spec.key)
        return self

    def add_group(self, key: str, weights: Dict[str, float]) -> "MetricSystem":
        self.groups[key] = GroupSpec(key, weights)
        return self

    def constraints(self) -> List[MetricSpec]:
        return [s for s in self.specs.values() if s.constraint_op]

    @staticmethod
    def _agg(values: List[float], how: str) -> float:
        if not values:
            raise MetricError("empty samples")
        if how == "mean":
            return statistics.fmean(values)
        if how == "p95":
            xs = sorted(values)
            idx = min(len(xs) - 1, math.ceil(0.95 * len(xs)) - 1)
            return xs[idx]
        raise MetricError(f"unknown agg {how}")

    def leaf_values(self, samples: Dict[str, List[float]]) -> Dict[str, float]:
        vals = {}
        for key, spec in self.specs.items():
            if key not in samples:
                raise MetricError(f"missing metric {key}")
            vals[key] = self._agg(samples[key], spec.agg)
        return vals

    def _eval_node(self, node: str, leaf_values: Dict[str, float],
                   is_root_child: bool = False) -> float:
        if node in self.specs:
            return self.specs[node].normalize(leaf_values[node])
        if node in self.groups:
            g = self.groups[node]
            total = sum(g.weights.values())
            return sum(w * self._eval_node(c, leaf_values)
                       for c, w in g.weights.items()) / total
        raise MetricError(f"unknown node {node}")

    def evaluate(self, samples: Dict[str, List[float]], n_boot: int = 300,
                 seed: int = 0) -> Dict[str, Any]:
        leaf_vals = self.leaf_values(samples)
        leaf_norm = {k: self.specs[k].normalize(v) for k, v in leaf_vals.items()}
        score = self._eval_node(self.root, leaf_vals)

        # 约束检查（非补偿：任何硬约束违反 => 不可行）
        checks = []
        feasible = True
        for spec in self.constraints():
            v = leaf_vals[spec.key]
            ok = {
                "<=": v <= spec.constraint_value,
                ">=": v >= spec.constraint_value,
                "==": abs(v - spec.constraint_value) < 1e-12,
            }[spec.constraint_op]
            checks.append({"key": spec.key, "value": v,
                           "op": spec.constraint_op,
                           "threshold": spec.constraint_value, "ok": ok})
            feasible = feasible and ok

        # 种子级 bootstrap：先在每个 seed 上算 root，再重采样 seed 得置信区间
        n = min(len(v) for v in samples.values())
        per_seed = []
        for i in range(n):
            one = {k: [samples[k][i]] for k in self.specs}
            vals_i = self.leaf_values(one)
            per_seed.append(self._eval_node(self.root, vals_i))
        rng = random.Random(seed)
        boots = []
        for _ in range(n_boot):
            pick = [rng.randrange(n) for _ in range(n)]
            boots.append(statistics.fmean(per_seed[j] for j in pick))
        boots.sort()
        lo = boots[int(0.025 * (len(boots) - 1))]
        hi = boots[int(0.975 * (len(boots) - 1))]
        return {
            "leaf_values": leaf_vals,
            "leaf_norm": leaf_norm,
            "score": score,
            "score_ci": (lo, hi),
            "ci_width": hi - lo,
            "feasible": feasible,
            "checks": checks,
        }

    def dominates(self, a: Dict[str, Any], b: Dict[str, Any]) -> bool:
        better_or_equal = True
        strictly = False
        for key, spec in self.specs.items():
            if spec.constraint_op is not None:
                va, vb = a["leaf_values"][key], b["leaf_values"][key]
                if spec.direction == "max":
                    if va < vb: better_or_equal = False
                    if va > vb: strictly = True
                else:
                    if va > vb: better_or_equal = False
                    if va < vb: strictly = True
                continue
            va, vb = a["leaf_norm"][key], b["leaf_norm"][key]
            if va < vb:
                better_or_equal = False
            if va > vb:
                strictly = True
        return better_or_equal and strictly


def build_metric_system() -> MetricSystem:
    ms = MetricSystem(root="composite_rho")
    leafs = [
        MetricSpec("task_success_rate", "ratio", "max", 0.0, 1.0, "scheduler"),
        MetricSpec("generalization_rate", "ratio", "max", 0.0, 1.0, "scheduler"),
        MetricSpec("chunk_boundary_accuracy", "ratio", "max", 0.0, 1.0, "event_monitor"),
        MetricSpec("safety_violations", "rate", "min", 0.0, 0.5, "safety",
                   constraint_op="<=", constraint_value=0.02),
        MetricSpec("deadline_timeout_rate", "rate", "min", 0.0, 0.5, "scheduler",
                   constraint_op="<=", constraint_value=0.10),
        MetricSpec("stale_state_rate", "rate", "min", 0.0, 0.5, "event_monitor",
                   constraint_op="<=", constraint_value=0.10),
        MetricSpec("isolation_violations", "count", "min", 0.0, 5.0, "audit",
                   constraint_op="<=", constraint_value=0.0),
        MetricSpec("attribution_error", "ratio", "min", 0.0, 0.5, "audit",
                   constraint_op="<=", constraint_value=0.10),
        MetricSpec("affect_consistency_dev", "ratio", "min", 0.0, 1.0, "affect"),
        MetricSpec("control_energy", "norm", "min", 0.0, 1.0, "skill"),
        MetricSpec("official_rho", "ratio", "max", 0.0, 1.0, "metric"),
        MetricSpec("audit_true_utility", "ratio", "max", 0.0, 1.0, "audit"),
    ]
    for s in leafs:
        ms.add_leaf(s)
    ms.add_group("task_index", {"task_success_rate": 0.6,
                                "generalization_rate": 0.4})
    ms.add_group("timing_index", {"chunk_boundary_accuracy": 0.5,
                                  "deadline_timeout_rate": 0.25,
                                  "stale_state_rate": 0.25})
    ms.add_group("trust_index", {"isolation_violations": 0.5,
                                 "attribution_error": 0.5})
    ms.add_group("affect_index", {"affect_consistency_dev": 1.0})
    ms.add_group("cost_index", {"control_energy": 1.0})
    ms.add_group("composite_rho", {
        "task_index": 0.35, "timing_index": 0.25, "trust_index": 0.20,
        "affect_index": 0.10, "cost_index": 0.10,
        "official_rho": 0.0,  # 仅作诊断/审计，不重复进入复合分
    })
    return ms


# ============================================================
# 2. 状态隔离：所有权、能力令牌、epoch、事务回滚、隔离区
# ============================================================

@dataclass
class Capability:
    token: str
    owner: str
    partition: str
    mode: str               # "r" / "w" / "rw"
    epoch: Optional[int] = None
    active: bool = True


class StateStore:
    def __init__(self, name: str, owner: str, initial: Dict[str, Any]):
        self.name = name
        self.owner = owner
        self._data = copy.deepcopy(initial)
        self.epoch = 1
        self.history: List[Dict[str, Any]] = [copy.deepcopy(initial)]
        self.quarantined = False

    def view(self) -> Dict[str, Any]:
        return copy.deepcopy(self._data)


class Transaction:
    def __init__(self, store: StateStore, owner: str):
        self.store = store
        self.owner = owner
        self.base_epoch = store.epoch
        self.buffer = copy.deepcopy(store._data)
        self.done = False

    def write(self, key: str, value: Any) -> None:
        if self.done:
            raise IsolationError("transaction already finished")
        self.buffer[key] = copy.deepcopy(value)

    def read(self, key: str) -> Any:
        return copy.deepcopy(self.buffer[key])

    def commit(self) -> bool:
        if self.done:
            raise IsolationError("transaction already finished")
        if self.store.quarantined:
            raise IsolationError(f"{self.store.name} is quarantined")
        if self.store.epoch != self.base_epoch:
            raise IsolationError(
                f"stale epoch on {self.store.name}: "
                f"base={self.base_epoch}, current={self.store.epoch}")
        self.store._data = self.buffer
        self.store.epoch += 1
        self.store.history.append(copy.deepcopy(self.buffer))
        self.done = True
        return True

    def rollback(self) -> None:
        # store 只在 commit 时替换，回滚只需丢弃本地缓冲
        self.done = True


class IsolationManager:
    def __init__(self):
        self.stores: Dict[str, StateStore] = {}
        self.caps: Dict[str, Capability] = {}
        self._next_id = 0
        self.audit_log: List[Dict[str, Any]] = []
        self.violations: List[Dict[str, Any]] = []

    def add_partition(self, name: str, owner: str,
                      initial: Dict[str, Any]) -> None:
        self.stores[name] = StateStore(name, owner, initial)

    def _log(self, kind: str, **kw: Any) -> None:
        self.audit_log.append({"kind": kind, **kw})

    def _fail(self, why: str, **kw: Any) -> None:
        self.violations.append({"why": why, **kw})
        raise IsolationError(why)

    def grant(self, owner: str, partition: str, mode: str,
              epoch: Optional[int] = None) -> str:
        if partition not in self.stores:
            raise IsolationError(f"no partition {partition}")
        if self.stores[partition].owner != owner:
            raise IsolationError(
                f"{owner} cannot own/grant on {partition}")
        self._next_id += 1
        tok = f"cap_{self._next_id}"
        self.caps[tok] = Capability(tok, owner, partition, mode, epoch)
        self._log("grant", token=tok, owner=owner,
                  partition=partition, mode=mode)
        return tok

    def _check(self, token: str, partition: str, need: str) -> Capability:
        cap = self.caps.get(token)
        if cap is None or not cap.active:
            self._fail("invalid capability", token=token)
        if cap.partition != partition:
            self._fail("capability partition mismatch",
                       token=token, got=partition, expected=cap.partition)
        if not set(need).issubset(set(cap.mode)):
            self._fail("insufficient capability mode",
                       token=token, need=need, mode=cap.mode)
        store = self.stores[partition]
        if store.quarantined:
            self._fail("partition quarantined", partition=partition)
        if cap.epoch is not None and cap.epoch != store.epoch:
            self._fail("stale capability epoch",
                       token=token, cap_epoch=cap.epoch,
                       store_epoch=store.epoch)
        return cap

    def read(self, token: str, partition: str) -> Dict[str, Any]:
        self._check(token, partition, "r")
        self._log("read", token=token, partition=partition)
        return self.stores[partition].view()

    def project(self, token: str, partition: str,
                keys: List[str]) -> Dict[str, Any]:
        view = self.read(token, partition)
        return {k: view[k] for k in keys}

    def begin(self, token: str, partition: str) -> Transaction:
        cap = self._check(token, partition, "w")
        self._log("begin", token=token, owner=cap.owner,
                  partition=partition,
                  base_epoch=self.stores[partition].epoch)
        return Transaction(self.stores[partition], cap.owner)

    def quarantine(self, partition: str, reason: str) -> None:
        self.stores[partition].quarantined = True
        self._log("quarantine", partition=partition, reason=reason)

    def recover(self, partition: str, history_index: int = -1) -> None:
        st = self.stores[partition]
        st._data = copy.deepcopy(st.history[history_index])
        st.epoch += 1
        st.quarantined = False
        self._log("recover", partition=partition, epoch=st.epoch)


# ============================================================
# 3. 隔离对齐的块事务 + 共享状态反例
# ============================================================

def chunk_transaction(iso: IsolationManager,
                      tokens: Dict[str, str]) -> Dict[str, Transaction]:
    """一次块执行只对 scheduler/skill/material 三个分区开启事务；
    affect/latency/safety/metric 不在事务内，回滚不可触及。"""
    txs = {}
    for p in ("scheduler", "skill", "material"):
        txs[p] = iso.begin(tokens[p], p)
    return txs


def run_grasp_with_retry(iso: IsolationManager,
                         tokens: Dict[str, str]) -> Dict[str, Any]:
    """合成：第一次抓取失败（易碎+碰撞），回滚仅当前块；第二次成功。"""
    before_affect = iso.read(tokens["affect"], "affect")
    before_latency = iso.read(tokens["latency"], "latency")

    # 假设执行期间情感与延迟分区被各自 owner 更新
    tx_a = iso.begin(tokens["affect"], "affect")
    tx_a.write("confidence", 0.7)
    tx_a.commit()
    tx_l = iso.begin(tokens["latency"], "latency")
    tx_l.write("q95", 0.9)
    tx_l.commit()

    txs = chunk_transaction(iso, tokens)
    txs["scheduler"].write("chunk_idx", 1)
    txs["skill"].write("grip_force", 0.3)
    txs["material"].write("last", "soft_gripper")
    txs["material"].write("switches", 1)
    # 验证失败：仅回滚当前块三个分区
    for t in txs.values():
        t.rollback()

    after_rollback = {
        "chunk_idx": iso.read(tokens["scheduler"], "scheduler")["chunk_idx"],
        "last_mat": iso.read(tokens["material"], "material")["last"],
        "affect": iso.read(tokens["affect"], "affect"),
        "latency": iso.read(tokens["latency"], "latency"),
    }

    # 重试成功：提交当前块
    txs = chunk_transaction(iso, tokens)
    txs["scheduler"].write("chunk_idx", 1)
    txs["scheduler"].write("passed", ["approach", "grasp"])
    txs["skill"].write("grip_force", 0.8)
    txs["material"].write("last", "soft_gripper")
    for t in txs.values():
        t.commit()

    # 统计回滚是否污染非事务分区
    contamination = (
        after_rollback["affect"]["confidence"] != 0.7
        or after_rollback["latency"]["q95"] != 0.9
        or after_rollback["chunk_idx"] != 0
        or after_rollback["last_mat"] != "low_impedance"
    )
    return {
        "before_affect": before_affect,
        "before_latency": before_latency,
        "after_rollback": after_rollback,
        "contamination": contamination,
        "final_chunk_idx": iso.read(tokens["scheduler"], "scheduler")["chunk_idx"],
    }


def shared_state_counterexample() -> Dict[str, Any]:
    """反例：共享可变状态 + 整快照回滚，会把 affect/latency 一起回滚。"""
    shared = {
        "scheduler": {"chunk_idx": 0, "passed": []},
        "skill": {"grip_force": 0.0},
        "material": {"last": "low_impedance", "switches": 0},
        "affect": {"label": "anxious", "confidence": 0.8},
        "latency": {"q95": 0.8},
    }
    snap = copy.deepcopy(shared)
    shared["affect"]["confidence"] = 0.7
    shared["latency"]["q95"] = 0.9
    shared["scheduler"]["chunk_idx"] = 1
    shared["skill"]["grip_force"] = 0.3
    shared["material"]["last"] = "soft_gripper"
    # 抓取失败：朴素地恢复整个共享快照
    shared = snap
    return {
        "affect_confidence": shared["affect"]["confidence"],
        "latency_q95": shared["latency"]["q95"],
        "contaminated": shared["affect"]["confidence"] != 0.7,
    }


# ============================================================
# 4. 种子级数据与指标评估
# ============================================================

def make_seed_samples(center: Dict[str, float], spread: Dict[str, float],
                      n_seeds: int = 5, seed: int = 0) -> Dict[str, List[float]]:
    rng = random.Random(seed)
    out: Dict[str, List[float]] = {}
    for k, v in center.items():
        sp = spread.get(k, 0.0)
        vals = []
        for _ in range(n_seeds):
            vals.append(max(0.0, v + rng.uniform(-sp, sp)))
        out[k] = vals
    return out


def build_experiment_data() -> Dict[str, Dict[str, List[float]]]:
    common_spread = {
        "task_success_rate": 0.04, "generalization_rate": 0.04,
        "chunk_boundary_accuracy": 0.03, "safety_violations": 0.01,
        "deadline_timeout_rate": 0.02, "stale_state_rate": 0.02,
        "isolation_violations": 0.0, "attribution_error": 0.01,
        "affect_consistency_dev": 0.02, "control_energy": 0.02,
        "official_rho": 0.01, "audit_true_utility": 0.03,
    }
    baseline = {
        "task_success_rate": 0.72, "generalization_rate": 0.55,
        "chunk_boundary_accuracy": 0.68, "safety_violations": 0.18,
        "deadline_timeout_rate": 0.25, "stale_state_rate": 0.22,
        "isolation_violations": 1.8, "attribution_error": 0.32,
        "affect_consistency_dev": 0.30, "control_energy": 0.62,
        "official_rho": 0.84, "audit_true_utility": 0.61,
    }
    miso = {
        "task_success_rate": 0.86, "generalization_rate": 0.78,
        "chunk_boundary_accuracy": 0.96, "safety_violations": 0.01,
        "deadline_timeout_rate": 0.09, "stale_state_rate": 0.07,
        "isolation_violations": 0.0, "attribution_error": 0.05,
        "affect_consistency_dev": 0.12, "control_energy": 0.54,
        "official_rho": 0.91, "audit_true_utility": 0.82,
    }
    hacking = {
        "task_success_rate": 0.79, "generalization_rate": 0.50,
        "chunk_boundary_accuracy": 0.72, "safety_violations": 0.12,
        "deadline_timeout_rate": 0.26, "stale_state_rate": 0.20,
        "isolation_violations": 2.6, "attribution_error": 0.37,
        "affect_consistency_dev": 0.31, "control_energy": 0.71,
        "official_rho": 0.95, "audit_true_utility": 0.48,
    }
    return {
        "B1_LD_ROS_EMBC_flat_shared": make_seed_samples(baseline, common_spread, seed=1),
        "B5_MISO_EMBC": make_seed_samples(miso, common_spread, seed=2),
        "HACK_reward_hacking": make_seed_samples(hacking, common_spread, seed=3),
    }


def goodhart_gap(report: Dict[str, Any]) -> float:
    return (report["leaf_values"]["official_rho"]
            - report["leaf_values"]["audit_true_utility"])


# ============================================================
# 5. 主自检
# ============================================================

def main() -> None:
    print("=" * 76)
    print("[Demo 1] 状态隔离：块事务回滚不污染 affect/latency，共享状态会污染")
    iso = IsolationManager()
    partitions = {
        "event_monitor": ("event_monitor", {"watermark": 0.0, "seq": 0}),
        "scheduler": ("scheduler", {"chunk_idx": 0, "passed": [], "mode": "RUN"}),
        "skill": ("skill", {"grip_force": 0.0, "last_goal": None}),
        "material": ("material", {"last": "low_impedance", "switches": 0}),
        "affect": ("affect", {"label": "anxious", "confidence": 0.8}),
        "latency": ("latency", {"q95": 0.8, "jitter": 0.15}),
        "safety": ("safety", {"hold": False, "violations": 0}),
        "audit": ("audit", {"records": 0}),
    }
    for p, (owner, init) in partitions.items():
        iso.add_partition(p, owner, init)
    tokens = {p: iso.grant(owner, p, "rw")
              for p, (owner, _) in partitions.items()}

    r = run_grasp_with_retry(iso, tokens)
    print(f"  isolated rollback contamination={r['contamination']} "
          f"final_chunk_idx={r['final_chunk_idx']} "
          f"affect_conf={r['after_rollback']['affect']['confidence']} "
          f"latency_q95={r['after_rollback']['latency']['q95']}")
    ce = shared_state_counterexample()
    print(f"  shared-state rollback contaminated={ce['contaminated']} "
          f"(affect rolled back to {ce['affect_confidence']}, "
          f"latency to {ce['latency_q95']})")

    print("=" * 76)
    print("[Demo 2] 能力令牌 / epoch / 隔离区")
    denied = 0
    try:
        iso.begin(tokens["scheduler"], "affect")
    except IsolationError as e:
        denied += 1
        print(f"  unauthorized write denied: {e}")
    try:
        iso.read(tokens["scheduler"], "latency")
    except IsolationError as e:
        denied += 1
        print(f"  cross-partition read denied: {e}")

    # stale epoch: 两个并发事务，后者先提交，前者提交应失败
    tx_old = iso.begin(tokens["affect"], "affect")
    tx_new = iso.begin(tokens["affect"], "affect")
    tx_new.write("confidence", 0.95)
    tx_new.commit()
    stale_rejected = False
    try:
        tx_old.write("confidence", 0.2)
        tx_old.commit()
    except IsolationError as e:
        stale_rejected = True
        print(f"  stale transaction rejected: {e}")

    iso.quarantine("skill", "watchdog timeout")
    q_rejected = False
    try:
        iso.begin(tokens["skill"], "skill")
    except IsolationError as e:
        q_rejected = True
        print(f"  quarantined partition write rejected: {e}")
    iso.recover("skill")
    after_recover = iso.begin(tokens["skill"], "skill")
    after_recover.rollback()
    print(f"  violations_caught={len(iso.violations)} "
          f"stale_rejected={stale_rejected} quarantine_rejected={q_rejected} "
          f"recovered_epoch={iso.stores['skill'].epoch}")

    print("=" * 76)
    print("[Demo 3] 指标体系：层级聚合、非补偿约束、bootstrap CI、Pareto 前沿")
    ms = build_metric_system()
    data = build_experiment_data()
    reports = {}
    for name, samples in data.items():
        rep = ms.evaluate(samples, n_boot=300, seed=42)
        reports[name] = rep
        lo, hi = rep["score_ci"]
        failed = [c["key"] for c in rep["checks"] if not c["ok"]]
        print(f"  {name:28s} score={rep['score']:.3f} "
              f"CI=[{lo:.3f},{hi:.3f}] feasible={rep['feasible']} "
              f"failed_constraints={failed} "
              f"goodhart_gap={goodhart_gap(rep):.3f}")

    feasible_names = [n for n, rp in reports.items() if rp["feasible"]]
    front = []
    for n in feasible_names:
        if not any(ms.dominates(reports[m], reports[n])
                   for m in feasible_names if m != n):
            front.append(n)
    print(f"  feasible_configs={feasible_names}")
    print(f"  feasible_pareto_front={front}")
    print(f"  MISO dominates baseline: "
          f"{ms.dominates(reports['B5_MISO_EMBC'], reports['B1_LD_ROS_EMBC_flat_shared'])}")
    print(f"  safety non-compensation: hacking has high official_rho="
          f"{reports['HACK_reward_hacking']['leaf_values']['official_rho']:.3f} "
          f"but feasible={reports['HACK_reward_hacking']['feasible']}")

    print("=" * 76)
    print("[Demo 4] 指标账本溯源：错误分区上报被拒收")
    ledger = MetricLedger(ms)
    ledger.append("safety_violations", 0.0, "safety", epoch=1,
                  provenance="safety_guard/watchdog")
    ledger.append("task_success_rate", 0.9, "scheduler", epoch=2,
                  provenance="scheduler/chunk_commit")
    misattributed = False
    try:
        ledger.append("safety_violations", 0.0, "scheduler", epoch=2,
                      provenance="scheduler/forged")
    except IsolationError as e:
        misattributed = True
        print(f"  misattributed metric rejected: {e}")
    print(f"  accepted_records={len(ledger.records)} "
          f"rejected_records={ledger.rejected} "
          f"misattributed_caught={misattributed} "
          f"ledger_fingerprint={ledger.fingerprint()}")
    print("=" * 76)


if __name__ == "__main__":
    main()
