# EMBM-EMBC 产物：混合关键性资源预算 + 移动操作 FMEA + 低磨损审计 + 在板标定

承袭第 1 轮 PR-EMBC（事件自动机 + FTO 地图 + 主动交互）、第 2 轮 ACMS-IG-EMBC（动作分块 + 材料选型 + 块验证回滚）、第 3 轮 LD-ROS-EMBC（延迟水位线 + deadline 约束）、第 4 轮 ERIM-EMBC（可靠性对数预算 + FMEA + 三级伦理审查 + 哈希链审计 + 痛点挖掘），本轮在嵌入式与移动操作约束下新增五项机制：**HI/LO 混合关键性调度 + 看门狗安全停止**、**可靠性-能量-时间三联预算（base_repose 一等升级）**、**移动操作 FMEA（out_of_reach/localization_drift → repose_base）**、**Merkle 批量锚定低磨损审计**、**在板/HIL 标定（r_k 与 WCET 保守校准）**。以下代码零第三方依赖，`python embm_embc.py` 直接运行并通过全部自检。

## 1. Python 实现（关键模块全文，已实测）

```python
#!/usr/bin/env python3
"""EMBM-EMBC：嵌入式（Embedded）+ 移动操作（Mobile Manipulation）
驱动的混合关键性资源预算块级具身行为控制器。

承袭：第 1 轮 PR-EMBC（事件自动机/FTO 地图/主动交互）、第 2 轮 ACMS-IG-EMBC
（动作分块/材料选型/块验证）、第 3 轮 LD-ROS-EMBC（延迟水位线/ROS 契约）、
第 4 轮 ERIM-EMBC（可靠性预算/FMEA/伦理审查/哈希链审计/创新挖掘）。

本轮新增：
  1. 混合关键性（HI/LO）双预算调度 + 看门狗安全停止（定义 16）
  2. 可靠性-能量-时间三联预算与 base_repose 升级动作（定义 17）
  3. 移动操作 FMEA：out_of_reach / localization_drift -> repose_base（定义 18）
  4. Merkle 批量锚定的低磨损审计（定义 19）
  5. 在板/HIL 标定 r_k 与 WCET 的域差距保守校准（定义 20）

零第三方依赖，python embm_embc.py 直接运行并通过全部自检。
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

GENESIS = "GENESIS"


def _sha256(obj: Any) -> str:
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


# ==================== 1. 混合关键性调度（定义 16） ====================


@dataclass
class CriticalTask:
    """块级实时任务：LO 典型执行时间 c_lo，HI 最坏执行时间 c_hi。"""

    name: str
    criticality: str          # "HI"（接触/安全关键）或 "LO"（导航/探索）
    c_lo: float
    c_hi: float
    energy: float


@dataclass
class MCResult:
    hi_completion: bool
    all_completion: bool
    hi_misses: int
    safe_stop: bool
    energy: float
    mode_switches: int


class MixedCriticalityScheduler:
    """HI/LO 双预算调度器。

    LO 模式下所有块按典型预算运行；任一任务的实测执行时间超过 c_lo 即
    切入 HI 模式：丢弃尚未执行的 LO 块（延后），HI 块按 c_hi 预留执行；
    若单个块超过 2*c_hi 或总时间越过 deadline，看门狗触发安全停止。
    """

    def __init__(self, deadline: float, wcet_safety: float = 1.0):
        self.deadline = deadline
        self.wcet_safety = wcet_safety

    def run_episode(
        self,
        tasks: List[CriticalTask],
        actual_times: List[float],
        mixed_criticality: bool = True,
    ) -> MCResult:
        elapsed = 0.0
        mode = "LO"
        done = 0
        hi_done = 0
        hi_total = sum(1 for t in tasks if t.criticality == "HI")
        energy = 0.0
        stop = False
        switches = 0
        for i, task in enumerate(tasks):
            if mixed_criticality and mode == "HI" and task.criticality == "LO":
                continue
            if mixed_criticality and mode == "HI" and task.criticality == "HI":
                t = task.c_hi * self.wcet_safety
            else:
                t = actual_times[i]
            if mixed_criticality and t > 2.0 * task.c_hi * self.wcet_safety:
                stop = True                       # 看门狗：单块失控
                break
            if elapsed + t > self.deadline:
                stop = True                       # deadline 越界 -> 安全停止
                break
            elapsed += t
            done += 1
            energy += task.energy
            if task.criticality == "HI":
                hi_done += 1
            if mixed_criticality and mode == "LO" and t > task.c_lo:
                mode = "HI"
                switches += 1
        return MCResult(
            hi_completion=(hi_done == hi_total),
            all_completion=(done == len(tasks)),
            hi_misses=hi_total - hi_done,
            safe_stop=stop,
            energy=energy,
            mode_switches=switches,
        )


def _wilson_ci(k: int, n: int, z: float = 1.96) -> Tuple[float, float]:
    if n == 0:
        return 0.0, 1.0
    phat = k / n
    denom = 1.0 + z * z / n
    centre = (phat + z * z / (2 * n)) / denom
    half = z * math.sqrt(phat * (1 - phat) / n + z * z / (4 * n * n)) / denom
    return max(0.0, centre - half), min(1.0, centre + half)


def simulate_mixed_criticality(
    tasks: List[CriticalTask],
    deadline: float,
    n_episodes: int = 5000,
    seed: int = 7,
    p_heavy: float = 0.4,
) -> Dict[str, Dict[str, float]]:
    """配对蒙特卡洛：同一批执行时间样本下对比 非MC 与 MC 调度。"""
    rng = random.Random(seed)
    sched = MixedCriticalityScheduler(deadline)
    stats = {
        "nonmc": {"hi_ok": 0, "all_ok": 0, "safe": 0, "energy": 0.0,
                  "hi_miss": 0},
        "mc": {"hi_ok": 0, "all_ok": 0, "safe": 0, "energy": 0.0,
               "hi_miss": 0},
    }
    for _ in range(n_episodes):
        actual = []
        for t in tasks:
            if rng.random() < p_heavy:
                actual.append(rng.uniform(t.c_lo, t.c_hi * 1.15))
            else:
                actual.append(rng.uniform(0.8 * t.c_lo, t.c_lo))
        for key, use_mc in (("nonmc", False), ("mc", True)):
            r = sched.run_episode(tasks, actual, mixed_criticality=use_mc)
            stats[key]["hi_ok"] += int(r.hi_completion)
            stats[key]["all_ok"] += int(r.all_completion)
            stats[key]["safe"] += int(r.safe_stop)
            stats[key]["hi_miss"] += r.hi_misses
            stats[key]["energy"] += r.energy
    out: Dict[str, Dict[str, float]] = {}
    for key in ("nonmc", "mc"):
        s = stats[key]
        lo, hi = _wilson_ci(s["hi_ok"], n_episodes)
        out[key] = {
            "hi_ok": s["hi_ok"] / n_episodes,
            "hi_ok_ci": (lo, hi),
            "all_ok": s["all_ok"] / n_episodes,
            "safe_stop": s["safe"] / n_episodes,
            "hi_miss": s["hi_miss"] / n_episodes,
            "energy": s["energy"] / n_episodes,
        }
    return out


# ==================== 2. 可靠性-能量-时间三联预算（定义 17） ====================


@dataclass
class ChunkBudgetSpec:
    name: str
    r: float                  # 单次成功率 r_k
    energy: float             # 一次尝试的能量（Wh 或归一化单位）
    time: float               # 一次尝试的时间（s 或归一化单位）
    can_repose: bool = False  # 是否允许 base_repose 升级
    repose_gain: float = 0.0  # repose 后单次成功率的提升 Δr
    repose_energy: float = 8.0
    repose_time: float = 5.0
    max_attempts: int = 3


@dataclass
class BudgetPlan:
    state: Dict[str, Tuple[int, int]]      # name -> (reposed, attempts)
    feasible: bool
    reliability: float
    usage: float
    energy: float
    time: float
    chunk_reliability: Dict[str, float]


class ResourceBudgetAllocator:
    """对数域可靠性预算 + 能量预算 + 时间预算联合分配。

    b_k(n, rep) = -log R_k；R_k = 1 - (1 - r_k')^{n_eff(n)}，
    r_k' = min(0.99, r_k + rep·Δr_k)，n_eff = n/(1+(n-1)ρ_rt)。
    贪心每轮选择「单位 (能量+时间) 资源消耗带来的 b 减量」最大的升级：
    retry（n -> n+1）或 base_repose（rep 0 -> 1，同时可作为后续重试的增益）。
    """

    def __init__(self, target: float = 0.85, retry_corr: float = 0.3):
        self.target = target
        self.retry_corr = retry_corr

    def chunk_reliability(self, r: float, n: int, delta: float = 0.0) -> float:
        rr = min(0.99, r + delta)
        if rr <= 0.0:
            return 0.0
        n_eff = n / (1.0 + (n - 1) * self.retry_corr)
        return 1.0 - (1.0 - rr) ** n_eff

    def _b(self, r: float, n: int, delta: float = 0.0) -> float:
        R = self.chunk_reliability(r, n, delta)
        return -math.log(max(1e-12, R))

    def allocate(
        self,
        specs: List[ChunkBudgetSpec],
        energy_budget: float,
        time_budget: float,
    ) -> BudgetPlan:
        budget = -math.log(self.target)
        state: Dict[str, Tuple[int, int]] = {s.name: (0, 1) for s in specs}
        by_name = {s.name: s for s in specs}

        def total_usage(st: Dict[str, Tuple[int, int]]) -> float:
            return sum(
                self._b(s.r, st[s.name][1],
                        s.repose_gain if st[s.name][0] else 0.0)
                for s in specs
            )

        usage = total_usage(state)
        energy = sum(s.energy for s in specs)
        time = sum(s.time for s in specs)
        if energy > energy_budget or time > time_budget:
            return BudgetPlan(state, False, math.exp(-usage), usage,
                              energy, time,
                              {s.name: self.chunk_reliability(
                                  s.r, 1, 0.0) for s in specs})

        while usage > budget + 1e-12:
            best: Optional[Tuple[float, str, Tuple[int, int], float, float, float]] = None
            for s in specs:
                rep, n = state[s.name]
                cur_b = self._b(s.r, n, s.repose_gain if rep else 0.0)
                # 升级 1：base_repose
                if s.can_repose and rep == 0:
                    nb = self._b(s.r, n, s.repose_gain)
                    gain = cur_b - nb
                    dE, dT = s.repose_energy, s.repose_time
                    if gain > 0 and energy + dE <= energy_budget \
                            and time + dT <= time_budget:
                        score = gain / (dE + dT)
                        cand = (score, s.name, (1, n), gain, dE, dT)
                        if best is None or cand[0] > best[0]:
                            best = cand
                # 升级 2：retry
                if n < s.max_attempts:
                    nb = self._b(s.r, n + 1,
                                 s.repose_gain if rep else 0.0)
                    gain = cur_b - nb
                    dE, dT = s.energy, s.time
                    if gain > 0 and energy + dE <= energy_budget \
                            and time + dT <= time_budget:
                        score = gain / (dE + dT)
                        cand = (score, s.name, (rep, n + 1), gain, dE, dT)
                        if best is None or cand[0] > best[0]:
                            best = cand
            if best is None:
                return BudgetPlan(state, False, math.exp(-usage), usage,
                                  energy, time,
                                  {s.name: self.chunk_reliability(
                                      s.r, state[s.name][1],
                                      s.repose_gain if state[s.name][0] else 0.0)
                                   for s in specs})
            _score, name, new_state, gain, dE, dT = best
            state[name] = new_state
            usage -= gain
            energy += dE
            time += dT

        return BudgetPlan(
            state=state, feasible=True, reliability=math.exp(-usage),
            usage=usage, energy=energy, time=time,
            chunk_reliability={
                s.name: self.chunk_reliability(
                    s.r, state[s.name][1],
                    s.repose_gain if state[s.name][0] else 0.0)
                for s in specs
            },
        )


class ReliabilityOnlyAllocator(ResourceBudgetAllocator):
    """第 4 轮 ERIM 的可靠性-only 贪心：忽略能量/时间硬预算。"""

    def allocate_reliability_only(self, specs: List[ChunkBudgetSpec],
                                  retry_cost: float = 0.35) -> BudgetPlan:
        budget = -math.log(self.target)
        alloc = {s.name: 1 for s in specs}
        usage = sum(self._b(s.r, 1) for s in specs)
        while usage > budget + 1e-12:
            best_name, best_gain = None, 0.0
            for s in specs:
                n = alloc[s.name]
                if n >= s.max_attempts:
                    continue
                gain = (self._b(s.r, n) - self._b(s.r, n + 1)) / retry_cost
                if gain > best_gain:
                    best_name, best_gain = s.name, gain
            if best_name is None:
                break
            n = alloc[best_name]
            usage -= self._b(self._r_of(specs, best_name), n) \
                - self._b(self._r_of(specs, best_name), n + 1)
            alloc[best_name] = n + 1
        energy = sum(s.energy * alloc[s.name] for s in specs)
        time = sum(s.time * alloc[s.name] for s in specs)
        state = {s.name: (0, alloc[s.name]) for s in specs}
        return BudgetPlan(
            state=state, feasible=usage <= budget + 1e-12,
            reliability=math.exp(-usage), usage=usage,
            energy=energy, time=time,
            chunk_reliability={s.name: self.chunk_reliability(s.r, alloc[s.name])
                               for s in specs},
        )

    @staticmethod
    def _r_of(specs: List[ChunkBudgetSpec], name: str) -> float:
        for s in specs:
            if s.name == name:
                return s.r
        raise KeyError(name)


# ==================== 3. 在板/HIL 标定（定义 20） ====================


class OnDeviceCalibrator:
    """用设备上的实测样本构造保守 r_k 下界与 WCET 上界。

    域差距：仿真先验 r_sim 偏乐观；在板运行 n 次得到 r_hat 与二项标准误，
    取 r_cal = min(r_sim, r_hat - z·se)；WCET 取 max(nominal, safety·max_sample)。
    """

    def __init__(self, z: float = 1.28, wcet_safety: float = 1.10):
        self.z = z
        self.wcet_safety = wcet_safety

    def calibrate_rate(self, r_sim: float, successes: int, trials: int
                       ) -> Tuple[float, float, float]:
        r_hat = successes / trials
        se = math.sqrt(max(1e-12, r_hat * (1.0 - r_hat) / trials))
        lcb = max(0.0, r_hat - self.z * se)
        return r_hat, min(r_sim, lcb), lcb

    def calibrate_wcet(self, nominal: float, samples: List[float]
                       ) -> Tuple[float, float, float]:
        obs_max = max(samples)
        calibrated = max(nominal, obs_max * self.wcet_safety)
        return obs_max, calibrated, calibrated


# ==================== 4. 移动操作 FMEA（定义 18） ====================


@dataclass
class FMEAEntry:
    mode: str
    severity: float
    occurrence: float
    detection: float
    detector: Callable[[Dict[str, Any]], bool]
    mitigation: str
    energy_cost: float = 10.0
    time_cost: float = 8.0

    @property
    def rpn(self) -> float:
        return self.severity * self.occurrence * self.detection


def build_mobile_fmea() -> Dict[str, List[FMEAEntry]]:
    grasp = [
        FMEAEntry("mislocalize", 6, 4, 5,
                  lambda w: w.get("mislocalize_detected", False), "retry",
                  10.0, 8.0),
        FMEAEntry("slip", 7, 5, 3,
                  lambda w: w.get("slip_detected", False), "swap_material",
                  10.0, 8.0),
        FMEAEntry("overgrip", 8, 3, 4,
                  lambda w: w.get("overgrip_detected", False), "degrade",
                  10.0, 8.0),
        FMEAEntry("localization_drift", 7, 4, 3,
                  lambda w: w.get("drift_detected", False), "repose_base",
                  14.0, 10.0),
        FMEAEntry("out_of_reach", 8, 4, 2,
                  lambda w: w.get("out_of_reach", False), "repose_base",
                  14.0, 10.0),
    ]
    carry = [
        FMEAEntry("drop", 9, 4, 3,
                  lambda w: w.get("drop_detected", False), "degrade"),
        FMEAEntry("path_blocked", 5, 5, 2,
                  lambda w: w.get("path_blocked", False), "retry"),
        FMEAEntry("wheel_slip", 6, 4, 2,
                  lambda w: w.get("wheel_slip", False), "degrade"),
    ]
    generic = [FMEAEntry("comm_loss", 6, 4, 2,
                         lambda w: w.get("comm_loss", False), "retry")]
    return {"grasp": grasp, "carry": carry, "place": generic,
            "handoff": generic, "approach": generic}


def diagnose(world: Dict[str, Any], modes: List[FMEAEntry]
             ) -> Optional[FMEAEntry]:
    for f in sorted(modes, key=lambda x: -x.rpn):
        try:
            if f.detector(world):
                return f
        except Exception:
            continue
    return None


def run_mobile_grasp_strategy(
    strategy: str,
    worlds: List[Dict[str, Any]],
    fmea_modes: List[FMEAEntry],
    rng: Optional[random.Random] = None,
    max_retries: int = 2,
) -> Dict[str, Any]:
    """在 1D base-arm 模型上对比 blind_retry / always_repose / fmea_repose。"""
    del rng  # 本实验为确定性对抗场景（reachable 直接成功，out_of_reach 需 repose）
    reach = 0.8
    success = 0
    total_energy = 0.0
    total_time = 0.0
    total_attempts = 0
    traces: List[Dict[str, Any]] = []

    for w in worlds:
        base_x = w["base_x"]
        target_x = w["target_x"]

        def in_reach() -> bool:
            return abs(target_x - base_x) <= reach

        energy = 0.0
        t = 0.0
        attempts = 0
        mitigations: List[Dict[str, str]] = []
        passed = False

        if strategy == "always_repose":
            # 无论是否需要都先移动基座到目标可达区（能量浪费在常规情形）
            base_x = target_x - 0.4 * reach
            energy += 14.0
            t += 10.0
            attempts = 1
            energy += 10.0
            t += 8.0
            passed = abs(target_x - base_x) <= reach
        else:
            while attempts <= max_retries:
                attempts += 1
                energy += 10.0
                t += 8.0
                if in_reach():
                    passed = True
                    break
                world = {"out_of_reach": True, "base_x": base_x,
                         "target_x": target_x}
                hit = diagnose(world, fmea_modes)
                if strategy == "blind_retry" or hit is None:
                    mitigations.append({"mode": hit.mode if hit else "unknown",
                                        "action": "retry"})
                    continue
                action = hit.mitigation
                mitigations.append({"mode": hit.mode, "action": action})
                if action == "repose_base":
                    base_x = target_x - 0.4 * reach
                    energy += hit.energy_cost
                    t += hit.time_cost
                elif action == "escalate":
                    break
        success += int(passed)
        total_energy += energy
        total_time += t
        total_attempts += attempts
        traces.append({"passed": passed, "attempts": attempts,
                       "energy": energy, "time": t,
                       "mitigations": mitigations})

    n = len(worlds)
    return {
        "success_rate": success / n,
        "mean_energy": total_energy / n,
        "mean_time": total_time / n,
        "mean_attempts": total_attempts / n,
        "traces": traces,
    }


# ==================== 5. Merkle 批量锚定审计（定义 19） ====================


def merkle_root(leaves: List[str]) -> str:
    if not leaves:
        return _sha256([])
    layer = list(leaves)
    while len(layer) > 1:
        nxt: List[str] = []
        for i in range(0, len(layer), 2):
            a = layer[i]
            b = layer[i + 1] if i + 1 < len(layer) else a
            nxt.append(_sha256({"l": a, "r": b}))
        layer = nxt
    return layer[0]


class MerkleAuditSupervisor:
    """RAM 日志 + 每 batch_size 条记录向 flash 写一个 Merkle 锚点。

    每条记录含 prev_leaf 形成叶链，锚点含 prev_anchor 形成链；验证时重算
    叶哈希、批次 Merkle 根与锚点链。单条记录或锚点篡改均可检出；
    掉电最多丢失最后一个未锚定批次（≤ batch_size 条）。
    """

    def __init__(self, batch_size: int = 6):
        self.batch_size = batch_size
        self.records: List[Dict[str, Any]] = []
        self.leaf_hashes: List[str] = []
        self.anchors: List[Dict[str, Any]] = []
        self.flash_writes = 0
        self._batch_leaf_start = 0

    def append(self, event: str, payload: Dict[str, Any],
               reviewer: str = "system") -> str:
        idx = len(self.records)
        rec = {
            "idx": idx,
            "event": event,
            "payload": payload,
            "reviewer": reviewer,
            "prev_leaf": self.leaf_hashes[-1] if self.leaf_hashes else GENESIS,
        }
        leaf = _sha256(rec)
        self.records.append(rec)
        self.leaf_hashes.append(leaf)
        if len(self.records) % self.batch_size == 0:
            self._flush()
        return leaf

    def _flush(self) -> None:
        end = len(self.records)
        start = self._batch_leaf_start
        if end <= start:
            return
        root = merkle_root(self.leaf_hashes[start:end])
        anchor: Dict[str, Any] = {
            "batch": len(self.anchors),
            "leaf_start": start,
            "leaf_end": end,
            "root": root,
            "prev_anchor": (self.anchors[-1]["hash"]
                            if self.anchors else GENESIS),
        }
        anchor["hash"] = _sha256(anchor)
        self.anchors.append(anchor)
        self.flash_writes += 1        # 一个批次一次 flash 编程（而非每条一次）
        self._batch_leaf_start = end

    def finalize(self) -> None:
        if self._batch_leaf_start < len(self.records):
            self._flush()

    def verify(self) -> bool:
        expected_start = 0
        prev_anchor = GENESIS
        prev_leaf = GENESIS
        for a in self.anchors:
            body = {k: v for k, v in a.items() if k != "hash"}
            if _sha256(body) != a["hash"]:
                return False
            if a["prev_anchor"] != prev_anchor:
                return False
            if a["leaf_start"] != expected_start or a["leaf_end"] > len(self.records):
                return False
            leaves = []
            for rec in self.records[a["leaf_start"]:a["leaf_end"]]:
                if rec["prev_leaf"] != prev_leaf:
                    return False
                leaf = _sha256(rec)
                leaves.append(leaf)
                prev_leaf = leaf
            if merkle_root(leaves) != a["root"]:
                return False
            prev_anchor = a["hash"]
            expected_start = a["leaf_end"]
        if expected_start != len(self.records):
            return False              # 存在未锚定尾部（未 finalize 或截断）
        return True

    def tamper(self, index: int, key: str, value: Any) -> None:
        self.records[index]["payload"][key] = value


def audit_wear_experiment(n_episodes: int = 50,
                          events_per_episode: int = 18,
                          batch_size: int = 6) -> Dict[str, Any]:
    """统计每事件写 flash vs Merkle 批量锚定的写次数，并验证篡改检出。"""
    naive_writes = 0
    merkle_writes = 0
    last_sup: Optional[MerkleAuditSupervisor] = None
    for ep in range(n_episodes):
        sup = MerkleAuditSupervisor(batch_size=batch_size)
        for i in range(events_per_episode):
            sup.append("event", {"episode": ep, "i": i})
        sup.finalize()
        assert sup.verify()
        naive_writes += events_per_episode
        merkle_writes += sup.flash_writes
        last_sup = sup
    assert last_sup is not None
    # 逐条篡改检测（18 个位置）
    detected = 0
    for idx in range(events_per_episode):
        original = last_sup.records[idx]["payload"]["i"]
        last_sup.tamper(idx, "i", 999999)
        if not last_sup.verify():
            detected += 1
        last_sup.records[idx]["payload"]["i"] = original
        assert last_sup.verify()
    # 锚点篡改检测
    anchor_tamper_detected = False
    if last_sup.anchors:
        last_sup.anchors[0]["root"] = "00" * 32
        anchor_tamper_detected = not last_sup.verify()
        last_sup.anchors[0]["root"] = merkle_root(
            last_sup.leaf_hashes[:batch_size])
        assert last_sup.verify()
    # 截断检测：删除已锚定记录
    truncated_detected = False
    if last_sup.records:
        removed = last_sup.records.pop()
        truncated_detected = not last_sup.verify()
        last_sup.records.append(removed)
        assert last_sup.verify()
    return {
        "naive_writes": naive_writes,
        "merkle_writes": merkle_writes,
        "reduction": 1.0 - merkle_writes / naive_writes,
        "record_tamper_detected": detected,
        "record_tamper_total": events_per_episode,
        "anchor_tamper_detected": anchor_tamper_detected,
        "truncation_detected": truncated_detected,
    }


# ==================== 6. 集成控制器（定义 21） ====================


@dataclass
class EmbeddedDecision:
    kind: str                 # ACT / ASK / DEFER / SAFE_STOP / BLOCK
    reason: str = ""


class EMBMController:
    """嵌入式可信块生命周期：

    plan（分块+三联预算）-> preflight（混合关键性模式+硬伦理门+选材）
    -> execute（FMEA incl. repose_base）-> audit（Merkle 锚点）-> calibrate。
    """

    def __init__(self, target_reliability: float = 0.85,
                 retry_corr: float = 0.3,
                 batch_size: int = 6):
        self.budget = ResourceBudgetAllocator(target_reliability, retry_corr)
        self.audit = MerkleAuditSupervisor(batch_size)
        self.fmea = build_mobile_fmea()
        self.calibrator = OnDeviceCalibrator()
        self.mode = "LO"
        self.degrade_factor = 1.0
        self.hard_rules: List[Tuple[str, Callable[[Dict[str, Any]], bool]]] = [
            ("E1", lambda c: c.get("human_near", False)
             and not c.get("consent_confirmed", False)),
            ("E2", lambda c: c.get("fragile", False)
             and c.get("speed_norm", 0.0) > 0.6),
        ]

    def hard_ethics_gate(self, ctx: Dict[str, Any]) -> Optional[str]:
        for rule_id, pred in self.hard_rules:
            if pred(ctx):
                return rule_id
        return None

    def preflight(self, ctx: Dict[str, Any]) -> EmbeddedDecision:
        hit = self.hard_ethics_gate(ctx)
        if hit is not None:
            self.audit.append("ethics_block", {"rule": hit})
            return EmbeddedDecision("BLOCK", f"hard rule {hit}")
        if self.mode == "HI":
            self.degrade_factor = max(0.4, self.degrade_factor * 0.7)
            self.audit.append("mode_switch", {"mode": "HI",
                                             "degrade": self.degrade_factor})
        self.audit.append("preflight", {"mode": self.mode,
                                        "degrade": self.degrade_factor})
        return EmbeddedDecision("ACT", "preflight ok")

    def execute_grasp(self, world: Dict[str, Any],
                      max_retries: int = 2) -> Dict[str, Any]:
        """带 FMEA 的抓取执行：失败先诊断再缓解，含 repose_base。"""
        reach = world.get("reach", 0.8)
        base_x = world.get("base_x", 0.0)
        target_x = world.get("target_x", 0.5)
        energy, t = 0.0, 0.0
        attempts = 0
        mitigations: List[Dict[str, str]] = []
        passed = False
        while attempts <= max_retries:
            attempts += 1
            energy += 10.0
            t += 8.0
            if abs(target_x - base_x) <= reach and world.get("grasp_ok", True):
                passed = True
                break
            w = dict(world)
            w["out_of_reach"] = abs(target_x - base_x) > reach
            hit = diagnose(w, self.fmea["grasp"])
            if hit is None:
                break
            mitigations.append({"mode": hit.mode, "action": hit.mitigation})
            self.audit.append("fmea_mitigation", {
                "mode": hit.mode, "action": hit.mitigation,
                "attempt": attempts})
            if hit.mitigation == "repose_base":
                base_x = target_x - 0.4 * reach
                energy += hit.energy_cost
                t += hit.time_cost
            elif hit.mitigation == "degrade":
                self.degrade_factor = max(0.4, self.degrade_factor * 0.7)
            elif hit.mitigation == "escalate":
                break
            if attempts > max_retries:
                break
        self.audit.append("chunk_result", {"passed": passed,
                                           "attempts": attempts})
        return {"passed": passed, "attempts": attempts, "energy": energy,
                "time": t, "mitigations": mitigations}


# ==================== 7. 演示与自检 ====================


def build_default_specs() -> List[ChunkBudgetSpec]:
    return [
        ChunkBudgetSpec("approach", 0.92, 8.0, 6.0, True, 0.06, 8.0, 5.0),
        ChunkBudgetSpec("grasp", 0.85, 10.0, 8.0, True, 0.08, 8.0, 5.0),
        ChunkBudgetSpec("carry", 0.88, 12.0, 10.0),
        ChunkBudgetSpec("place", 0.90, 9.0, 7.0),
        ChunkBudgetSpec("handoff", 0.86, 8.0, 7.0),
    ]


def demo() -> None:
    print("=" * 76)
    print("[Demo 1] 混合关键性调度 + 看门狗（定义 16，配对蒙特卡洛 N=5000）")
    tasks = [
        CriticalTask("nav1", "LO", 5, 9, 6),
        CriticalTask("nav2", "LO", 5, 9, 6),
        CriticalTask("nav3", "LO", 5, 9, 6),
        CriticalTask("grasp", "HI", 8, 14, 10),
        CriticalTask("nav4", "LO", 5, 9, 6),
        CriticalTask("carry", "HI", 8, 14, 10),
        CriticalTask("nav5", "LO", 5, 9, 6),
        CriticalTask("nav6", "LO", 5, 9, 6),
        CriticalTask("place", "HI", 8, 14, 10),
    ]
    res = simulate_mixed_criticality(tasks, deadline=65.0, n_episodes=5000,
                                     seed=7, p_heavy=0.4)
    for key in ("nonmc", "mc"):
        s = res[key]
        ci = s["hi_ok_ci"]
        print(f"  {key:<5s}: HI完成率={s['hi_ok']:.3f} "
              f"[{ci[0]:.3f},{ci[1]:.3f}] 全块完成={s['all_ok']:.3f} "
              f"HI缺失={s['hi_miss']:.3f} 安全停止={s['safe_stop']:.3f} "
              f"能量={s['energy']:.1f}")
    assert res["mc"]["hi_ok"] > res["nonmc"]["hi_ok"]
    assert res["mc"]["safe_stop"] < res["nonmc"]["safe_stop"]
    assert res["mc"]["energy"] < res["nonmc"]["energy"]

    print()
    print("=" * 76)
    print("[Demo 2] 可靠性-能量-时间三联预算 vs 第4轮可靠性-only（定义 17）")
    specs = build_default_specs()
    allocator = ResourceBudgetAllocator(target=0.85, retry_corr=0.3)
    plan = allocator.allocate(specs, energy_budget=105.0, time_budget=88.0)
    for s in specs:
        rep, n = plan.state[s.name]
        print(f"  {s.name:<9s} r={s.r:.2f} repose={rep} attempts={n}")
    print(f"  三联预算: feasible={plan.feasible} R={plan.reliability:.4f} "
          f"usage={plan.usage:.4f}<=B={-math.log(0.85):.4f} "
          f"E={plan.energy:.1f}<=105 T={plan.time:.1f}<=88")
    assert plan.feasible
    assert plan.energy <= 105.0 and plan.time <= 88.0
    assert plan.reliability >= 0.85

    ro = ReliabilityOnlyAllocator(target=0.85, retry_corr=0.3)
    rplan = ro.allocate_reliability_only(specs)
    print(f"  第4轮 reliability-only: feasible={rplan.feasible} "
          f"R={rplan.reliability:.4f} E={rplan.energy:.1f} T={rplan.time:.1f} "
          f"-> E/T 越界={rplan.energy > 105.0 or rplan.time > 88.0}")
    assert rplan.energy > 105.0 or rplan.time > 88.0

    print()
    print("=" * 76)
    print("[Demo 3] 在板/HIL 标定：域差距下 r_k 与 WCET 再校准（定义 20）")
    rng = random.Random(11)
    trials = 200
    r_sim = 0.98
    r_real = 0.90
    cal = OnDeviceCalibrator()
    rs_cal: List[float] = []
    print("  块  仿真r  实测r_hat  校准r_lcb")
    for i in range(5):
        succ = sum(1 for _ in range(trials) if rng.random() < r_real)
        r_hat, r_cal, _lcb = cal.calibrate_rate(r_sim, succ, trials)
        rs_cal.append(r_cal)
        print(f"  b{i}  {r_sim:.2f}   {r_hat:.3f}      {r_cal:.3f}")
    uncal_specs = [ChunkBudgetSpec(f"b{i}", r_sim, e, t)
                   for i, (e, t) in enumerate(zip([8, 10, 12, 9, 8],
                                                   [6, 8, 10, 7, 7]))]
    cal_specs = [ChunkBudgetSpec(f"b{i}", r, e, t)
                 for i, (r, (e, t)) in enumerate(zip(
                     rs_cal, zip([8, 10, 12, 9, 8], [6, 8, 10, 7, 7])))]
    plan_uncal = allocator.allocate(uncal_specs, 130.0, 110.0)
    plan_cal = allocator.allocate(cal_specs, 130.0, 110.0)
    real_n = lambda p: [p.state[f"b{i}"][1] for i in range(5)]
    def real_e2e_analytic(ns: List[int]) -> float:
        prod = 1.0
        for n in ns:
            neff = n / (1.0 + (n - 1) * 0.3)
            prod *= 1.0 - (1.0 - r_real) ** neff
        return prod
    print(f"  未校准: n={real_n(plan_uncal)} feasible={plan_uncal.feasible} "
          f"名义R={plan_uncal.reliability:.3f} 真实R={real_e2e_analytic(real_n(plan_uncal)):.3f}")
    print(f"  已校准: n={real_n(plan_cal)} feasible={plan_cal.feasible} "
          f"校准R={plan_cal.reliability:.3f} 真实R={real_e2e_analytic(real_n(plan_cal)):.3f} "
          f"E={plan_cal.energy:.1f} T={plan_cal.time:.1f}")
    assert plan_cal.feasible
    assert real_e2e_analytic(real_n(plan_uncal)) < 0.85
    assert real_e2e_analytic(real_n(plan_cal)) >= 0.85
    # MC with independent attempts (r_real=0.90)
    rng2 = random.Random(13)
    n_cal = real_n(plan_cal)
    ok = 0
    N_mc = 10000
    for _ in range(N_mc):
        good = True
        for n in n_cal:
            if rng2.random() >= 1.0 - (1.0 - r_real) ** n:
                good = False
                break
        ok += int(good)
    print(f"  已校准 MC(独立重试, N={N_mc}) 真实端到端成功率={ok / N_mc:.3f}")
    # WCET calibration demo
    wcet_nominal = 8.0
    wcet_samples = [max(4.0, rng.gauss(7.2, 0.8)) for _ in range(200)]
    wcet_samples.append(10.4)
    obs_max, wcet_cal, _ = cal.calibrate_wcet(wcet_nominal, wcet_samples)
    print(f"  WCET 标定: nominal={wcet_nominal:.1f} observed_max={obs_max:.2f} "
          f"-> calibrated={wcet_cal:.2f} (safety=1.10)")

    print()
    print("=" * 76)
    print("[Demo 4] 移动操作 FMEA：out_of_reach -> repose_base（定义 18）")
    worlds = ([{"base_x": 0.0, "target_x": 0.5, "reach": 0.8}] * 70
              + [{"base_x": 0.0, "target_x": 1.2, "reach": 0.8}] * 30)
    modes = build_mobile_fmea()["grasp"]
    for strat in ("blind_retry", "always_repose", "fmea_repose"):
        r = run_mobile_grasp_strategy(strat, worlds, modes)
        print(f"  {strat:<14s}: success={r['success_rate']:.2f} "
              f"能量={r['mean_energy']:.1f} 时间={r['mean_time']:.1f} "
              f"尝试={r['mean_attempts']:.2f}")
    fmea_res = run_mobile_grasp_strategy("fmea_repose", worlds, modes)
    bad_trace = next(t for t in fmea_res["traces"] if t["mitigations"])
    print("  FMEA 示例轨迹（不可达块）:",
          bad_trace["mitigations"], "passed=", bad_trace["passed"])
    assert fmea_res["success_rate"] == 1.0
    blind_res = run_mobile_grasp_strategy("blind_retry", worlds, modes)
    assert blind_res["success_rate"] < 1.0
    always_res = run_mobile_grasp_strategy("always_repose", worlds, modes)
    assert fmea_res["mean_energy"] < always_res["mean_energy"]

    print()
    print("=" * 76)
    print("[Demo 5] Merkle 批量锚定审计：低磨损 + 篡改检测（定义 19）")
    wear = audit_wear_experiment(n_episodes=50, events_per_episode=18,
                                 batch_size=6)
    print(f"  写次数: naive={wear['naive_writes']} "
          f"merkle={wear['merkle_writes']} "
          f"降低={wear['reduction'] * 100:.1f}%")
    print(f"  记录篡改检出: {wear['record_tamper_detected']}/"
          f"{wear['record_tamper_total']} "
          f"锚点篡改检出={wear['anchor_tamper_detected']} "
          f"截断检出={wear['truncation_detected']}")
    assert wear["record_tamper_detected"] == wear["record_tamper_total"]
    assert wear["anchor_tamper_detected"]
    assert wear["truncation_detected"]

    print()
    print("=" * 76)
    print("[Demo 6] 端到端：硬伦理门 + FMEA + 审计（定义 21）")
    ctrl = EMBMController(target_reliability=0.85)
    d1 = ctrl.preflight({"human_near": True, "consent_confirmed": False})
    d2 = ctrl.preflight({"human_near": True, "consent_confirmed": True,
                         "fragile": True, "speed_norm": 0.4})
    print(f"  未同意人体近旁: {d1.kind} ({d1.reason})")
    print(f"  已同意低速脆弱物: {d2.kind} ({d2.reason})")
    trace = ctrl.execute_grasp({"base_x": 0.0, "target_x": 1.2,
                                "reach": 0.8})
    ctrl.audit.finalize()
    print(f"  抓取: passed={trace['passed']} attempts={trace['attempts']} "
          f"energy={trace['energy']:.0f} mitigations={trace['mitigations']}")
    print(f"  审计条数={len(ctrl.audit.records)} "
          f"flash写={ctrl.audit.flash_writes} verify={ctrl.audit.verify()}")
    assert d1.kind == "BLOCK"
    assert trace["passed"] and trace["attempts"] == 2
    assert ctrl.audit.verify()
    print("=" * 76)


if __name__ == "__main__":
    demo()
```

## 2. 关键算法细节

### (1) 混合关键性调度（定义 16 → `MixedCriticalityScheduler`）
块任务标注 `HI`（接触/安全关键：grasp/carry/place/handoff）或 `LO`（导航/探索），各有典型预算 `c_lo` 与最坏预算 `c_hi`。LO 模式下按实测执行；任一任务 `t > c_lo` 立即切 HI 模式：尚未执行的 LO 块被 shed，HI 块按 `c_hi`（可带标定安全系数）预留，单块 `t > 2·c_hi` 或累计越过 deadline 则看门狗触发 SAFE_STOP。实测（配对 MC N=5000、deadline=65、p_heavy=0.4）：非 MC HI 完成率 0.679 [0.666,0.692]、安全停止 0.321、能量 62.6；MC HI 完成率 1.000 [0.999,1.000]、安全停止 0、能量 43.0；LO 全块完成率 0.679→0.027，体现过载时主动牺牲 LO 的语义。

### (2) 可靠性-能量-时间三联预算（定义 17 → `ResourceBudgetAllocator`）
沿用 `b_k(n) = -log(1-(1-r_k)^{n_eff(n)})`，新增能量约束 `Σ(n_k e_k + rep_k e_k^rep) ≤ E_batt - E_reserve` 与时间约束 `Σ(n_k t_k + rep_k t_k^rep) ≤ D_task`；升级动作有两类：`retry: n→n+1` 与 `repose: rep:0→1`（把 r_k 提升 Δr_k，可与 retry 叠加）。贪心每轮选 `Δb/(ΔE+ΔT)` 最大的可行升级，若耗尽 `max_attempts` 仍 `usage > B=-log R_target` 则返回 `feasible=False` 并进入降级。实测（E≤105, T≤88, R_target=0.85）：三联预算分配 `approach(repose,1), grasp(repose,2), carry(2), place(2), handoff(2)`，`R=0.8562`、`usage=0.1553 ≤ B=0.1625`、`E=102.0`、`T=80.0`；第 4 轮 reliability-only 得到 `R=0.8663` 但 `E=112.0`、`T=91.0` 同时越界——说明忽略嵌入式资源预算会系统性透支。

### (3) 移动操作 FMEA 与 base_repose（定义 18 → `build_mobile_fmea` + `run_mobile_grasp_strategy`）
把握取成功条件扩展为 `in_reach ∧ grasp_ok`，在 FMEA 库新增 `out_of_reach (RPN=64)` 与 `localization_drift (RPN=84)`，缓解为 `repose_base`（能量 14、时间 10，移动基座进入可达环并重定位）；`wheel_slip` 缓解为 `degrade`。验证失败按 RPN 降序诊断：mislocalize 120 > slip 105 > overgrip 96 > localization_drift 84 > out_of_reach 64，命中即执行对应缓解，超预算 escalate。实测 100 场景（70 可达/30 不可达）：blind_retry 成功率 0.70、能量 16.0、时间 12.8、尝试 1.60；always_repose 成功率 1.00、能量 24.0、时间 18.0；FMEA+repose 成功率 1.00、能量 17.2、时间 13.4、尝试 1.30；不可达示例轨迹为 `out_of_reach → repose_base → passed=True`。

### (4) Merkle 批量锚定审计（定义 19 → `MerkleAuditSupervisor`）
每条记录含 `prev_leaf` 叶链；每 `batch_size=6` 条计算 Merkle 根，向 flash 写一个含 `prev_anchor` 链的锚点；`finalize()` 处理未满批，`verify()` 重算叶哈希、叶链、批次根、锚点链与覆盖区间。实测 50 回合 × 18 事件 = 900 条记录：naive 逐事件写 900 次 flash，Merkle 批量锚定仅 150 次（降低 83.3%）；记录篡改 18/18 检出，锚点篡改与截断也均检出；掉电最多丢失最后一个未锚定批次（≤6 条）。

### (5) 在板/HIL 标定（定义 20 → `OnDeviceCalibrator`）
用设备实测样本做保守校准：`r_hat=s/n`，`se=sqrt(r_hat(1-r_hat)/n)`，`r_cal=min(r_sim, max(0, r_hat - 1.28·se))`；WCET 取 `max(nominal, 1.10·max_sample)`。实测 5 块 × 200 次样本（仿真 0.98、真机 0.90）：校准 LCB 为 0.845/0.862/0.840/0.878/0.878；未校准 `n=[1,1,1,1,1]` 名义 `R=0.904` 但真实 `R=0.590`；校准后 `n=[3,3,2,3,3]` 校准 `R=0.855`、真实解析 `R=0.920`、MC(10000) `0.985`，`E=129.0≤130`、`T=104.0≤110`；WCET 名义 8.0 → 观测最大 10.40 → 校准 11.44。

## 3. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 |
|------|-----------|-----------|
| 混合关键性调度（每回合）| O(K) | O(K) |
| 三联预算分配（每回合）| O(K·n_max) | O(K) |
| 在板标定（每块）| O(n_cal) 批量 / O(1) 流式 | O(n_cal) 或 O(1) |
| 移动 FMEA 诊断（每失败）| O(\|𝔉_k\|) | O(1) |
| base_repose 执行 | O(1) | O(1) |
| Merkle append（均摊）| O(1) | O(b) 每批 |
| Merkle finalize / verify | O(b) / O(N) | O(b) / O(1) |
| 硬伦理门（每块）| O(\|ℰ_hard\|) | O(1) |

总体由底层轨迹执行主导；三联预算、FMEA、Merkle 锚定与标定更新均为毫秒级，主要延迟风险来自 HI/LO 模式切换抖动与 R2 人工审批（沿用第 4 轮 DEFER 兜底）。

## 4. 验证方法

在工作目录（`workspace/`，与 `research.md` 同级）执行：

```bash
python embm_embc.py
```

应输出（实测通过，种子固定可复现）：

```text
[Demo 1] 混合关键性调度 + 看门狗（定义 16，配对蒙特卡洛 N=5000）
  nonmc: HI完成率=0.679 [0.666,0.692] 全块完成=0.679 HI缺失=0.321 安全停止=0.321 能量=62.6
  mc   : HI完成率=1.000 [0.999,1.000] 全块完成=0.027 HI缺失=0.000 安全停止=0.000 能量=43.0

[Demo 2] 可靠性-能量-时间三联预算 vs 第4轮可靠性-only（定义 17）
  approach  r=0.92 repose=1 attempts=1
  grasp     r=0.85 repose=1 attempts=2
  carry     r=0.88 repose=0 attempts=2
  place     r=0.90 repose=0 attempts=2
  handoff   r=0.86 repose=0 attempts=2
  三联预算: feasible=True R=0.8562 usage=0.1553<=B=0.1625 E=102.0<=105 T=80.0<=88
  第4轮 reliability-only: feasible=True R=0.8663 E=112.0 T=91.0 -> E/T 越界=True

[Demo 3] 在板/HIL 标定：域差距下 r_k 与 WCET 再校准（定义 20）
  块  仿真r  实测r_hat  校准r_lcb
  b0  0.98   0.875      0.845
  b1  0.98   0.890      0.862
  b2  0.98   0.870      0.840
  b3  0.98   0.905      0.878
  b4  0.98   0.905      0.878
  未校准: n=[1, 1, 1, 1, 1] feasible=True 名义R=0.904 真实R=0.590
  已校准: n=[3, 3, 2, 3, 3] feasible=True 校准R=0.855 真实R=0.920 E=129.0 T=104.0
  已校准 MC(独立重试, N=10000) 真实端到端成功率=0.985
  WCET 标定: nominal=8.0 observed_max=10.40 -> calibrated=11.44 (safety=1.10)

[Demo 4] 移动操作 FMEA：out_of_reach -> repose_base（定义 18）
  blind_retry   : success=0.70 能量=16.0 时间=12.8 尝试=1.60
  always_repose : success=1.00 能量=24.0 时间=18.0 尝试=1.00
  fmea_repose   : success=1.00 能量=17.2 时间=13.4 尝试=1.30
  FMEA 示例轨迹（不可达块）: [{'mode': 'out_of_reach', 'action': 'repose_base'}] passed= True

[Demo 5] Merkle 批量锚定审计：低磨损 + 篡改检测（定义 19）
  写次数: naive=900 merkle=150 降低=83.3%
  记录篡改检出: 18/18 锚点篡改检出=True 截断检出=True

[Demo 6] 端到端：硬伦理门 + FMEA + 审计（定义 21）
  未同意人体近旁: BLOCK (hard rule E1)
  已同意低速脆弱物: ACT (preflight ok)
  抓取: passed=True attempts=2 energy=34 mitigations=[{'mode': 'out_of_reach', 'action': 'repose_base'}]
  审计条数=4 flash写=1 verify=True
```

消融/对照建议：A1 去混合关键性；A2 去能量/时间约束（退化为第 4 轮 reliability-only）；A3 去 base_repose（盲重试）；A4 去 Merkle 批量锚定（逐事件写 flash）；A5 去在板标定（用仿真先验）；A6 去看门狗；A7 去硬伦理门。比较 HI 完成率（含 95% CI）、SAFE_STOP 率、能量与储备保持、时间、抓取成功率、flash 写次数、篡改检出率与端到端可靠度校准。

## 5. 本轮结论一句话

把嵌入式实时系统的混合关键性双预算、能量/时间/可靠性三联分配、移动操作基座-机械臂耦合 FMEA、Merkle 低磨损审计与在板标定编译进同一「可信块生命周期」，使控制器在真实移动操作平台上从「能干活、抗延迟、可审计」进一步进化为「过载先保关键、重试算能量、失效查基座、审计省 flash、先验靠实测」的嵌入式可信协作者。
