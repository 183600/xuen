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
