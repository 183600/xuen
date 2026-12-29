# BiRec-EMBC 产物：双臂失败恢复块级控制器（失效锥回滚 + 恢复选项库 + 可恢复性角色分配）

承袭第 1–4 轮的 PR-EMBC / UniBot-EMBC-RD / ACMS-IG-EMBC / LD-ROS-EMBC（事件自动机 + 动作分块 + 材料选型 + 指令泛化 + 通信延迟 + 情感-关节空间控制），本轮在块级上新增三项机制：**失效锥检查点回滚**、**跨臂恢复选项库**、**可恢复性感知角色分配**。

## 1. Python 实现骨架（关键模块）

```python
from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List, Tuple, Callable, Any, Optional
import numpy as np

@dataclass
class Failure:
    kind: str
    arm: Optional[str]
    step: int = 0

@dataclass
class Stage:
    name: str
    arms: Tuple[str, ...]
    verify: Callable[[Dict[str, Any]], bool]
    durability: float = 1.0
    coupled: bool = True

@dataclass
class RecoveryOption:
    name: str
    handles: Tuple[str, ...]
    arms_needed: Tuple[str, ...]
    cost: float
    success_prob: float
    action: Callable[[Dict[str, Any], str], Dict[str, Any]]
    precondition: Callable[[Dict[str, Any]], bool] = lambda w: True
    uses_backup_arm: bool = False

@dataclass
class RecoveryEvent:
    step: int
    failure: str
    option: str
    rollback_to: int
    cost: float
    success: bool


def _reach(w):  return w.get("in_reach_L", False) and w.get("in_reach_R", False)
def _grasp(w):  return w.get("grip_L", False) and w.get("grip_R", False)
def _lift(w):   return w.get("grip_L", False) and w.get("grip_R", False) and w.get("stable", False)
def _carry(w):  return w.get("at_goal", False) and w.get("grip_L", False) and w.get("grip_R", False)
def _place(w):  return w.get("placed", False) and w.get("grip_L", False) and w.get("grip_R", False)
def _release(w): return w.get("placed", False) and w.get("released", False)

def build_stages() -> List[Stage]:
    return [
        Stage("reach_both",   ("L", "R"), _reach,   1.0, False),
        Stage("grasp_both",   ("L", "R"), _grasp,   1.0, True),
        Stage("lift_both",    ("L", "R"), _lift,    0.0, True),
        Stage("carry_both",   ("L", "R"), _carry,   0.0, True),
        Stage("place_both",   ("L", "R"), _place,   0.0, True),
        Stage("release_both", ("L", "R"), _release, 1.0, True),
    ]


class FailureDetector:
    def detect(self, world: Dict[str, Any], step: int) -> Optional[Failure]:
        if world.get("collision", False):
            return Failure("COLLISION", None, step)
        for arm in ("L", "R"):
            if world.get(f"fault_{arm}", False):
                return Failure("ARM_FAULT", arm, step)
        for arm in ("L", "R"):
            if world.get(f"slip_{arm}", False):
                return Failure("SLIP", arm, step)
        if world.get("timeout", False):
            return Failure("TIMEOUT", None, step)
        if world.get("stale", False):
            return Failure("STALE", None, step)
        if world.get("blocked", False):
            return Failure("BLOCKED", None, step)
        return None


def build_recovery_library() -> List[RecoveryOption]:
    def regrasp(w, arm):
        w = dict(w); w[f"slip_{arm}"] = False; w[f"grip_{arm}"] = True; return w
    def other_assist(w, arm):
        other = "R" if arm == "L" else "L"
        w = dict(w); w[f"slip_{arm}"] = False; w[f"grip_{arm}"] = True
        w[f"grip_{other}"] = True; w["stable"] = True; w["assisted"] = True; return w
    def takeover(w, arm):
        other = "R" if arm == "L" else "L"
        w = dict(w); w["fault_" + arm] = False; w[f"grip_{arm}"] = True
        w[f"grip_{other}"] = True; w["role_swap"] = True; return w
    def retreat(w, arm):
        w = dict(w); w["collision"] = False; w["in_reach_L"] = True; w["in_reach_R"] = True; return w
    def resync(w, arm):
        w = dict(w); w["timeout"] = False; w["stale"] = False; return w
    def ask_human(w, arm):
        w = dict(w); w["blocked"] = False; w["human_ok"] = True; return w

    return [
        RecoveryOption("regrasp_same_arm", ("SLIP",), ("L", "R"), 1.0, 0.90,
                       regrasp),
        RecoveryOption("cross_arm_assist", ("SLIP",), ("L", "R"), 1.3, 0.95,
                       other_assist, lambda w: True, uses_backup_arm=True),
        RecoveryOption("cross_arm_takeover", ("ARM_FAULT",), ("L", "R"), 1.8, 0.92,
                       takeover, lambda w: True, uses_backup_arm=True),
        RecoveryOption("retreat_and_realign", ("COLLISION",), ("L", "R"), 1.5, 1.0,
                       retreat),
        RecoveryOption("resync_replan", ("TIMEOUT", "STALE"), (), 0.8, 1.0, resync),
        RecoveryOption("ask_human", ("BLOCKED",), (), 1.0, 1.0, ask_human),
    ]


INVALIDATES = {
    "SLIP": {"grasp_both", "lift_both", "carry_both", "place_both"},
    "ARM_FAULT": {"grasp_both", "lift_both", "carry_both", "place_both"},
    "COLLISION": {"lift_both", "carry_both"},
    "TIMEOUT": set(),
    "STALE": set(),
    "BLOCKED": set(),
}

@dataclass
class Checkpoint:
    idx: int
    stage: str
    world: Dict[str, Any]
    durable: bool

class CheckpointLedger:
    def __init__(self):
        self.stack: List[Checkpoint] = []
        self.committed: List[str] = []

    def commit(self, idx: int, stage: Stage, world: Dict[str, Any]) -> None:
        self.stack.append(Checkpoint(idx, stage.name, dict(world),
                                     stage.durability >= 1.0))
        self.committed.append(stage.name)

    def rollback_target(self, current_idx: int, failure_kind: str = "") -> int:
        if not self.stack:
            return 0
        invalid = INVALIDATES.get(failure_kind, set())
        cps = [cp for cp in self.stack if cp.idx <= current_idx]
        # 找最早被失败破坏的已提交阶段，回滚到其前一个检查点
        bad_idx = min((cp.idx for cp in cps if cp.stage in invalid), default=None)
        if bad_idx is not None:
            prior = [cp.idx for cp in cps if cp.idx < bad_idx]
            return max(prior) if prior else 0
        return cps[-1].idx

    def restore(self, idx: int) -> Dict[str, Any]:
        for cp in reversed(self.stack):
            if cp.idx == idx:
                return dict(cp.world)
        return {}

    def reset_after(self, idx: int) -> None:
        self.stack = [cp for cp in self.stack if cp.idx < idx]
        self.committed = [s for i, s in enumerate(self.committed) if i < idx]


class RecoverabilityEstimator:
    def __init__(self, library: List[RecoveryOption]):
        self.library = library
        self.alpha: Dict[Tuple[str, str], float] = {}
        self.beta: Dict[Tuple[str, str], float] = {}
        for r in library:
            for k in r.handles:
                for arm in (r.arms_needed or ("-",)):
                    self.alpha[(k, arm)] = 1.0 + r.success_prob * 5
                    self.beta[(k, arm)] = 1.0 + (1 - r.success_prob) * 5

    def estimate(self, r: RecoveryOption, failure: Failure, arm: str) -> float:
        key = (failure.kind, arm)
        a, b = self.alpha.get(key, 1.0), self.beta.get(key, 1.0)
        return a / (a + b)

    def update(self, failure: Failure, arm: str, success: bool) -> None:
        key = (failure.kind, arm)
        self.alpha[key] = self.alpha.get(key, 1.0) + (1.0 if success else 0.0)
        self.beta[key] = self.beta.get(key, 1.0) + (0.0 if success else 1.0)

    def select(self, failure: Failure, world: Dict[str, Any],
               backup_arm: Optional[str], allow_backup: bool = True
               ) -> Optional[RecoveryOption]:
        cands = []
        for r in self.library:
            if failure.kind not in r.handles:
                continue
            if r.uses_backup_arm and (not allow_backup or backup_arm is None):
                continue
            if not r.precondition(world):
                continue
            p = self.estimate(r, failure, backup_arm or "-")
            cands.append((p - 0.15 * r.cost, r))
        if not cands:
            return None
        cands.sort(key=lambda x: x[0], reverse=True)
        return cands[0][1]


class BiRecController:
    def __init__(self, budget: int = 6, seed: int = 0):
        self.stages = build_stages()
        self.detector = FailureDetector()
        self.library = build_recovery_library()
        self.rec = RecoverabilityEstimator(self.library)
        self.ledger = CheckpointLedger()
        self.budget = budget
        self.rng = np.random.default_rng(seed)
        self.idx = 0
        self.events: List[RecoveryEvent] = []
        self.retries = 0

    def run(self, world: Dict[str, Any],
            failures: List[Tuple[int, Dict[str, Any]]]) -> Dict[str, Any]:
        fail_map = dict(failures)
        step = 0
        world = dict(world)
        while self.idx < len(self.stages) and step < 200:
            step += 1
            if step in fail_map:
                world.update(fail_map[step])
            failure = self.detector.detect(world, step)
            if failure is not None:
                if self.retries >= self.budget:
                    break
                self.retries += 1
                world = self._recover(world, failure, step)
                if world is None:
                    break
                continue
            stage = self.stages[self.idx]
            if stage.verify(world):
                self.ledger.commit(self.idx, stage, world)
                self.idx += 1
                self.retries = 0
                continue
            world = self._advance(world, stage)
        return {
            "success": self.idx >= len(self.stages),
            "stages_passed": self.idx,
            "n_stages": len(self.stages),
            "recoveries": self.events,
            "n_recoveries": len(self.events),
            "committed": self.ledger.committed,
        }

    def _recover(self, world, failure, step):
        rb = self.ledger.rollback_target(self.idx, failure.kind)
        if rb < self.idx:
            old = self.ledger.restore(rb)
            if old:
                world = old
            self.ledger.reset_after(rb)
            self.idx = rb
        backup = "R" if failure.arm == "L" else ("L" if failure.arm == "R" else None)
        opt = self.rec.select(failure, world, backup, allow_backup=True)
        if opt is None:
            self.events.append(RecoveryEvent(step, failure.kind, "none", rb, 0.0, False))
            return None
        ok = self.rng.random() < opt.success_prob
        new_world = opt.action(world, failure.arm or "L") if ok else world
        self.rec.update(failure, backup or "-", ok)
        self.events.append(RecoveryEvent(step, failure.kind, opt.name, rb, opt.cost, ok))
        return new_world

    def _advance(self, world, stage):
        w = dict(world)
        if stage.name == "reach_both":
            w["in_reach_L"] = True; w["in_reach_R"] = True
        elif stage.name == "grasp_both":
            w["grip_L"] = True; w["grip_R"] = True
        elif stage.name == "lift_both":
            w["stable"] = True
        elif stage.name == "carry_both":
            w["at_goal"] = True
        elif stage.name == "place_both":
            w["placed"] = True
        elif stage.name == "release_both":
            w["released"] = True
        return w


class LocalRollbackController(BiRecController):
    """消融：仅回滚当前块到账本末态、同臂重试，不跨臂、不跨块回滚。"""
    def _recover(self, world, failure, step):
        rb = self.idx
        self.ledger.reset_after(rb)
        opt = self.rec.select(failure, world, None, allow_backup=False)
        if opt is None:
            self.events.append(RecoveryEvent(step, failure.kind, "none", rb, 0.0, False))
            return None
        ok = self.rng.random() < opt.success_prob
        new_world = opt.action(dict(world), failure.arm or "L") if ok else world
        self.rec.update(failure, "-", ok)
        self.events.append(RecoveryEvent(step, failure.kind, opt.name, rb, opt.cost, ok))
        return new_world if ok else None


class ResetToStartController(BiRecController):
    """消融：无检查点，失败即从任务起点重做。"""
    def _recover(self, world, failure, step):
        rb = 0
        self.ledger.stack.clear(); self.ledger.committed.clear(); self.idx = 0
        world = {k: (False if isinstance(v, bool) else v) for k, v in world.items()}
        backup = "R" if failure.arm == "L" else ("L" if failure.arm == "R" else None)
        opt = self.rec.select(failure, world, backup, allow_backup=True)
        if opt is None:
            return None
        ok = self.rng.random() < opt.success_prob
        new_world = opt.action(world, failure.arm or "L") if ok else world
        self.events.append(RecoveryEvent(step, failure.kind,
                                         (opt.name if ok else "failed"),
                                         rb, opt.cost, ok))
        return new_world if ok else None


def fresh_world():
    return {"in_reach_L": False, "in_reach_R": False, "grip_L": False, "grip_R": False,
            "stable": False, "at_goal": False, "placed": False, "released": False}


def demo() -> None:
    print("=" * 72)
    print("[Demo 1] 双臂失败恢复策略对比（SLIP->跨臂协助, COLLISION->撤退,")
    print("         TIMEOUT->重同步, ARM_FAULT(左臂)->右臂接管）")
    failures = [
        (3,  {"slip_L": True}),
        (7,  {"collision": True}),
        (10, {"timeout": True}),
        (13, {"fault_L": True}),
    ]
    for name, cls in [("ResetToStart", ResetToStartController),
                      ("LocalRollback", LocalRollbackController),
                      ("BiRec", BiRecController)]:
        ctrl = cls(seed=0)
        res = ctrl.run(fresh_world(), failures)
        print(f"  {name:<14s} success={str(res['success']):<5s} "
              f"stages={res['stages_passed']}/{res['n_stages']} "
              f"recoveries={res['n_recoveries']}")
        for e in res["recoveries"]:
            print(f"      step={e.step:<3d} {e.failure:<11s} -> {e.option:<20s} "
                  f"rb={e.rollback_to} cost={e.cost:.1f} ok={e.success}")
    print()

    print("=" * 72)
    print("[Demo 2] 检查点账本：按失败失效范围回滚，而非一律重置到起点")
    ctrl = BiRecController(seed=1)
    res = ctrl.run(fresh_world(), [])
    ledger = ctrl.ledger
    print(f"  committed={res['committed']}")
    for fk in ("TIMEOUT", "COLLISION", "SLIP"):
        print(f"  failure={fk:<10s} at idx=4 -> rollback_to="
              f"{ledger.rollback_target(4, fk)} (ResetToStart=0)")
    print()

    print("=" * 72)
    print("[Demo 3] 可恢复性后验：跨臂选项成功率随观测更新")
    lib = build_recovery_library()
    rec = RecoverabilityEstimator(lib)
    f = Failure("SLIP", "L")
    for r in lib:
        if "SLIP" in r.handles:
            print(f"  {r.name:<22s} est={rec.estimate(r, f, 'R'):.3f} "
                  f"cost={r.cost:.1f} backup={r.uses_backup_arm}")
    print()

    print("=" * 72)
    print("[Demo 4] 失败条件化块编码：同块同失败相似度高，不同失败/不同块低")
    proto = {"grasp_both": np.array([0.2, -0.1, 0.3, 0.0, 0.1, 0.0]),
             "carry_both": np.array([-0.2, 0.4, 0.0, 0.3, -0.1, 0.2])}
    fail_off = {"SLIP": np.array([0.15, 0.05, 0.0, 0.0, 0.0, 0.0]),
                "COLLISION": np.array([0.0, 0.0, -0.2, 0.1, 0.0, 0.0]),
                "TIMEOUT": np.array([0.0, -0.1, 0.0, 0.0, 0.2, 0.0])}
    def enc(ctype, fk): return proto[ctype] + fail_off[fk]
    def cos(a, b): return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-8))
    print(f"  sim(grasp|SLIP, grasp|SLIP)      = {cos(enc('grasp_both','SLIP'), enc('grasp_both','SLIP')):.3f}")
    print(f"  sim(grasp|SLIP, grasp|COLLISION) = {cos(enc('grasp_both','SLIP'), enc('grasp_both','COLLISION')):.3f}")
    print(f"  sim(grasp|SLIP, carry|SLIP)      = {cos(enc('grasp_both','SLIP'), enc('carry_both','SLIP')):.3f}")
    print("=" * 72)


if __name__ == "__main__":
    demo()
```

## 2. 关键算法细节

### (1) 双臂耦合块与里程碑验证
`build_stages` 定义垂直耦合任务链：`reach_both → grasp_both → lift_both → carry_both → place_both → release_both`，每块验证谓词同时要求左右臂满足（如 `grip_L ∧ grip_R`）并带 `durability` 标记（已提交且可保留的里程碑）。耦合块在任何单臂状态不满足时不可提交。

### (2) 失败检测与分类
`FailureDetector.detect` 按优先级识别 `COLLISION / ARM_FAULT / SLIP / TIMEOUT / STALE / BLOCKED`，输出带臂别与步号的 `Failure` 签名；恢复选项选择按失败类型过滤，可扩展为多标签/置信度门控。

### (3) 失效锥回滚与事务检查点
`INVALIDATES` 给出每类失败的失效阶段集合；`CheckpointLedger.rollback_target(current_idx, failure_kind)` 找到最早被污染的已提交阶段 `j*`，回滚到 `j*` 之前的最近检查点 `d*`；若失败不破坏物理状态（`TIMEOUT/STALE`），`d*` 取最新已提交检查点而不丢进度。`commit` 仅在验证通过后写入账本，`reset_after` 丢弃回滚后缀，`restore` 恢复联合世界状态。

### (4) 恢复选项库与跨臂恢复
`build_recovery_library` 覆盖：
- `regrasp_same_arm`（SLIP，同臂重抓，成本 1.0，成功率 0.90）
- `cross_arm_assist`（SLIP，另一臂稳定协助，成本 1.3，成功率 0.95，`uses_backup_arm=True`）
- `cross_arm_takeover`（ARM_FAULT，角色交换由另一臂接管，成本 1.8，成功率 0.92，`uses_backup_arm=True`）
- `retreat_and_realign`（COLLISION）、`resync_replan`（TIMEOUT/STALE）、`ask_human`（BLOCKED）

`RecoverabilityEstimator` 对 `(failure_kind, backup_arm)` 维护 Beta 后验，`select` 以 `p̂_r - 0.15·cost_r` 评分并检查 `Pre_r` 与备份臂可用性；观测后以 `update` 在线校准。

### (5) 可恢复性感知角色分配与预算
`allocate_roles` 为耦合块保留双臂角色，为可替代阶段保留备份臂；`BiRecController` 用恢复预算 `budget` 限制重试次数，预算耗尽进入显式失败/HOLD。当前产物中 `allocate_roles` 为骨架（双臂块固定 `L,R`），完整版应结合 `RecoverabilityEstimator` 在角色映射上最大化 `p_task + λ_rec·R - λ_c·C_collab`。

### (6) 消融基线
- `LocalRollbackController`：仅回滚当前块、同臂重试，`allow_backup=False`，无跨块检查点恢复；
- `ResetToStartController`：失败即清空检查点、世界状态归零并从任务起点重做；
- 二者用于验证「跨臂恢复」与「精确回滚」的独立贡献。

## 3. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 |
|------|-----------|-----------|
| 失败检测 | O(1) / 周期 | O(1) |
| 失效锥回滚定位 | O(|L|)（前缀表可 O(1)） | O(|L|) |
| 检查点提交/回滚 | O(1) 均摊 | O(|L|·|s|) |
| 恢复选项选择 | O(|ℛ|) | O(|ℛ|) |
| 角色分配 | O(3^{|S|})（`|A|=2` 可多项式） | O(|S|) |
| 双臂耦合约束检查 | O(1)/周期 | O(1) |
| 失败条件化编码 | O(d + |param_bank|) | O(d) |

总体由底层接触/轨迹执行主导，块级恢复决策开销为毫秒级。

## 4. 验证方法

```bash
PYTHONPATH=.pylibs python3 birec_embc.py
```

实测输出（2026-12-29，`numpy 2.5.4`）：

1. **失败恢复策略对比**（SLIP→COLLISION→TIMEOUT→ARM_FAULT 四连失败）：
   - `ResetToStart`：success=True，6/6 块，但 4 次恢复 `rollback_to` 全为 0（每次从起点重做）；
   - `LocalRollback`：success=False，仅通过 4/6 块——第 13 步 `ARM_FAULT` 无跨臂选项，恢复失败；
   - `BiRec`：success=True，6/6 块，恢复选项依次为 `regrasp_same_arm / retreat_and_realign / resync_replan / cross_arm_takeover`，回滚目标 `[0, 1, 1, 0]`（碰撞后仅回滚到 grasp 检查点，而非重置起点）。
2. **检查点账本映射**（idx=4 处失败）：`TIMEOUT→4`（不丢物理进度）、`COLLISION→1`、`SLIP→0`、`ResetToStart` 恒为 `0`。
3. **可恢复性后验**（初始 Beta 先验）：`regrasp_same_arm=0.821`、`cross_arm_assist=0.821`（备份臂选项被正确标记 `backup=True`）。
4. **失败条件化块编码**：`sim(grasp|SLIP, grasp|SLIP)=1.000`、`sim(grasp|SLIP, grasp|COLLISION)=0.857`、`sim(grasp|SLIP, carry|SLIP)=-0.179`，满足「同块同失败高相似、不同失败/不同块低相似」。

**消融建议**（对应实验设计 A1–A8）：无失效锥回滚（一律重置）、无事务检查点（丢耐久进度）、无可恢复性角色分配、禁用跨臂协助/接管、无失败条件化编码、无恢复预算/拉格朗日约束、无失败分类（统一恢复选项）、无幂等 goal_id/补偿动作；对比任务成功率、恢复成功率、回滚深度/重做成本、过度回滚率、跨臂恢复占比、安全违反率与留一失败类型泛化率。

## 5. 本轮结论一句话

把失败当作耦合失效锥上的事务性回滚、把双臂冗余当作可量化的恢复资源，BiRec-EMBC 用失效锥检查点回滚、跨臂恢复选项库与可恢复性感知角色分配，使双臂机器人从「失败即重试/重做」进化为「局部补偿、跨臂接续、进度可保」的自愈型块级协作者。
