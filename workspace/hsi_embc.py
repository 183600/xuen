from __future__ import annotations

from collections import deque
from copy import deepcopy
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


class IsolationViolation(RuntimeError):
    """Raised when a layer touches a state namespace it does not own."""


@dataclass(eq=False)
class OwnerToken:
    layer: str


class IsolatedStore:
    """Single-writer layered state store with staged writes and atomic commit."""

    def __init__(self, name: str, initial: Dict[str, Any]):
        self.name = name
        self._owner = OwnerToken(name)
        self._committed: Dict[str, Any] = deepcopy(initial)
        self._staged: Dict[str, Any] = {}
        self.version = 0
        self.epoch = 0
        self.commit_log: List[Tuple[int, int, Dict[str, Any]]] = []

    @property
    def token(self) -> OwnerToken:
        return self._owner

    def _check(self, token: OwnerToken) -> None:
        if token is not self._owner:
            raise IsolationViolation(
                f"layer {getattr(token, 'layer', token)} cannot write namespace {self.name}"
            )

    def read_committed(self) -> Tuple[Dict[str, Any], int]:
        """Return an immutable snapshot of committed state (staged writes invisible)."""
        return deepcopy(self._committed), self.version

    def view(self, keys: Optional[List[str]] = None) -> Dict[str, Any]:
        snap, _ = self.read_committed()
        if keys is None:
            return snap
        return {k: snap.get(k) for k in keys}

    def stage(self, token: OwnerToken, key: str, value: Any) -> None:
        self._check(token)
        self._staged[key] = deepcopy(value)

    def commit(self, token: OwnerToken) -> None:
        self._check(token)
        if self._staged:
            self._committed.update(self._staged)
            self.commit_log.append((self.version + 1, self.epoch, deepcopy(self._staged)))
            self._staged.clear()
            self.version += 1

    def abort(self, token: OwnerToken) -> None:
        self._check(token)
        self._staged.clear()
        self.epoch += 1


def port_read(store: IsolatedStore, allowed_keys: List[str]) -> Dict[str, Any]:
    """Typed, read-only cross-layer port projection."""
    return store.view(allowed_keys)


@dataclass
class ChunkSpec:
    name: str
    chunk_type: str
    verify_key: str
    material: str


CHUNKS = [
    ChunkSpec("chunk_0_approach", "approach", "target_in_reach", "wheel"),
    ChunkSpec("chunk_1_grasp", "grasp", "grip_force_ok", "low_impedance"),
    ChunkSpec("chunk_2_carry", "carry", "object_at_goal", "wheel"),
    ChunkSpec("chunk_3_place", "place", "pose_and_force_ok", "soft_gripper"),
]

SUBGOAL_DEPTH = {
    "acquire": CHUNKS[:2],
    "transport": CHUNKS[2:],
}

LEGAL_MATERIALS = {"wheel", "low_impedance", "soft_gripper", "hard_gripper"}


class HISPController:
    """Hierarchical isolated-state planner: task -> chunk -> control."""

    def __init__(self) -> None:
        self.task = IsolatedStore(
            "task",
            {
                "subgoals": ["acquire", "transport"],
                "cursor": 0,
                "belief_acquired": False,
            },
        )
        self.chunk = IsolatedStore(
            "chunk",
            {"queue": [], "idx": 0, "material": None},
        )
        self.control = IsolatedStore(
            "control",
            {"last_action": None, "grasp_force_ok": False, "attempts": 0},
        )
        self.leak_events = 0
        self.failed_attempts = 0
        self.violation_caught = 0
        self._load_current_subgoal()

    def _load_current_subgoal(self) -> None:
        task_snap = port_read(self.task, ["subgoals", "cursor"])
        cursor = task_snap["cursor"]
        if cursor >= len(task_snap["subgoals"]):
            return
        subgoal = task_snap["subgoals"][cursor]
        queue = SUBGOAL_DEPTH[subgoal]
        self.chunk.stage(self.chunk.token, "queue", [c.name for c in queue])
        self.chunk.stage(self.chunk.token, "idx", 0)
        self.chunk.commit(self.chunk.token)

    def current_chunk(self) -> Optional[ChunkSpec]:
        chunk_snap = port_read(self.chunk, ["queue", "idx"])
        idx = chunk_snap["idx"]
        if idx >= len(chunk_snap["queue"]):
            return None
        name = chunk_snap["queue"][idx]
        return next(c for c in CHUNKS if c.name == name)

    def execute_chunk(self, world: Dict[str, Any]) -> bool:
        spec = self.current_chunk()
        if spec is None:
            return False

        # Control layer stages its own write set only.
        self.control.stage(self.control.token, "last_action", spec.chunk_type)
        if spec.chunk_type == "grasp":
            attempts = port_read(self.control, ["attempts"])["attempts"] + 1
            self.control.stage(self.control.token, "attempts", attempts)
        # Deliberate cross-layer write attempt is blocked by isolation token.
        try:
            self.control.stage(self.task.token, "belief_acquired", True)
        except IsolationViolation:
            self.violation_caught += 1

        # Compute world effect (simple deterministic toy simulator).
        success = self._apply_and_verify(spec, world)

        if success:
            self.control.stage(self.control.token, spec.verify_key, True)
            self.control.commit(self.control.token)
            chunk_snap = port_read(self.chunk, ["queue", "idx"])
            new_idx = chunk_snap["idx"] + 1
            self.chunk.stage(self.chunk.token, "idx", new_idx)
            self.chunk.stage(self.chunk.token, "material", spec.material)
            self.chunk.commit(self.chunk.token)
            if new_idx >= len(chunk_snap["queue"]):
                task_snap = port_read(self.task, ["subgoals", "cursor"])
                self.task.stage(self.task.token, "cursor", task_snap["cursor"] + 1)
                if task_snap["cursor"] == 0:
                    self.task.stage(self.task.token, "belief_acquired", True)
                self.task.commit(self.task.token)
                self._load_current_subgoal()
            return True

        # Failure: abort staged writes in every layer, do not touch committed state.
        self.control.abort(self.control.token)
        self.chunk.abort(self.chunk.token)
        self.failed_attempts += 1
        return False

    @staticmethod
    def _apply_and_verify(spec: ChunkSpec, world: Dict[str, Any]) -> bool:
        if spec.verify_key == "grip_force_ok":
            world["grasp_attempts"] = world.get("grasp_attempts", 0) + 1
            if world["grasp_attempts"] < 2:
                return False
            world["object_grasped"] = True
            return True
        if spec.verify_key == "object_at_goal":
            if not world.get("object_grasped", False):
                return False
            world["object_at_goal"] = True
            return True
        if spec.verify_key == "pose_and_force_ok":
            return bool(world.get("object_at_goal", False))
        if spec.verify_key == "target_in_reach":
            return bool(world.get("target_in_reach", False))
        return False

    def run(self, world: Dict[str, Any], max_steps: int = 10) -> Dict[str, Any]:
        passed = 0
        for _ in range(max_steps):
            if self.current_chunk() is None:
                break
            if self.execute_chunk(world):
                passed += 1
        return {
            "success": passed == len(CHUNKS),
            "passed": passed,
            "total": len(CHUNKS),
            "leaks": self.leak_events,
            "failed_attempts": self.failed_attempts,
            "violation_caught": self.violation_caught,
            "epochs": {
                "task": self.task.epoch,
                "chunk": self.chunk.epoch,
                "control": self.control.epoch,
            },
            "versions": {
                "task": self.task.version,
                "chunk": self.chunk.version,
                "control": self.control.version,
            },
        }


class SharedStateBaseline:
    """Flat planner with one global mutable state and non-transactional rollback."""

    def __init__(self) -> None:
        self.global_state: Dict[str, Any] = {
            "chunks": [c.name for c in CHUNKS],
            "idx": 0,
            "belief_acquired": False,
            "dirty_material": None,
            "leaks": 0,
        }
        self.failed_attempts = 0

    def run(self, world: Dict[str, Any], max_steps: int = 10) -> Dict[str, Any]:
        passed = 0
        for _ in range(max_steps):
            idx = self.global_state["idx"]
            if idx >= len(CHUNKS):
                break
            # If a leaked belief says grasp is done, the failed chunk is skipped.
            if idx == 1 and self.global_state["belief_acquired"]:
                self.global_state["idx"] += 1
                continue
            spec = CHUNKS[idx]
            success = self._simulate(spec, world)
            if success:
                self.global_state["idx"] += 1
                if spec.chunk_type == "grasp":
                    self.global_state["belief_acquired"] = True
                passed += 1
            else:
                # Buggy low-level writes leak into shared state before rollback.
                self.global_state["belief_acquired"] = True
                self.global_state["dirty_material"] = "magnetic_gripper"
                self.global_state["leaks"] += 1
                self.failed_attempts += 1
                if spec.chunk_type == "grasp":
                    # The high-level planner trusts the leaked belief and
                    # advances past the failed grasp instead of retrying.
                    self.global_state["idx"] += 1
                    continue
                break
        # Stale material invalidates the FTO-compliant assembly.
        fto_ok = self.global_state["dirty_material"] is None
        success = passed == len(CHUNKS) and fto_ok and world.get("object_at_goal", False)
        return {
            "success": success,
            "passed": passed,
            "total": len(CHUNKS),
            "leaks": self.global_state["leaks"],
            "failed_attempts": self.failed_attempts,
            "dirty_material": self.global_state["dirty_material"],
            "fto_ok": fto_ok,
        }

    @staticmethod
    def _simulate(spec: ChunkSpec, world: Dict[str, Any]) -> bool:
        return HISPController._apply_and_verify(spec, world)


def bfs_tree_expansions(branching: int, depth: int) -> int:
    """Number of nodes expanded by BFS on a full b-ary tree of given depth."""
    count = 0
    frontier = [0]
    nodes = 1
    while frontier:
        depth_of = frontier.pop()
        count += 1
        if depth_of < depth:
            for _ in range(branching):
                frontier.append(depth_of + 1)
                nodes += 1
    return count


def planning_cost_analysis(branching: int = 2, task_depth: int = 3,
                           chunk_depth: int = 3, distinct_subgoal_types: int = 2) -> Dict[str, Any]:
    """Compare flat product search vs hierarchical template refinement search."""
    task_nodes = bfs_tree_expansions(branching, task_depth)
    chunk_nodes = bfs_tree_expansions(branching, chunk_depth)
    flat_nodes = task_nodes * chunk_nodes
    hier_nodes = task_nodes + distinct_subgoal_types * chunk_nodes
    return {
        "task_expansions": task_nodes,
        "chunk_expansions_per_template": chunk_nodes,
        "distinct_subgoal_types": distinct_subgoal_types,
        "flat_expansions": flat_nodes,
        "hier_expansions": hier_nodes,
        "ratio": round(flat_nodes / hier_nodes, 2),
    }


def allocate_deadlines(total_deadline: float,
                       layer_nominal: Dict[str, float],
                       latency_upper: Dict[str, float]) -> Dict[str, Any]:
    """Water-filling style hierarchical deadline split with per-layer latency slack."""
    layers = list(layer_nominal.keys())
    hard = {k: layer_nominal[k] + latency_upper[k] for k in layers}
    remaining = total_deadline - sum(hard.values())
    budget = dict(hard)
    if remaining >= 0:
        weights = {k: layer_nominal[k] for k in layers}
        wsum = sum(weights.values())
        for k in layers:
            budget[k] = hard[k] + remaining * weights[k] / wsum
        feasible = True
        degrade = False
    else:
        # Infeasible: shrink proportionally, signal degraded mode.
        scale = total_deadline / sum(hard.values())
        budget = {k: hard[k] * scale for k in layers}
        feasible = False
        degrade = True
    return {
        "feasible": feasible,
        "degrade_mode": degrade,
        "budget": {k: round(v, 4) for k, v in budget.items()},
        "sum_budget": round(sum(budget.values()), 4),
    }


def main() -> None:
    print("=" * 72)
    print("[Demo 1] 状态隔离：分层命名空间 + 事务回滚（失败块不污染高层信念）")
    world_iso = {"target_in_reach": True}
    ctrl = HISPController()
    res_iso = ctrl.run(world_iso)
    print(f"  HISP-EMBC: success={res_iso['success']} passed={res_iso['passed']}/{res_iso['total']} "
          f"leaks={res_iso['leaks']} failed_attempts={res_iso['failed_attempts']} "
          f"blocked_cross_layer_writes={res_iso['violation_caught']}")
    print(f"  epochs={res_iso['epochs']} versions={res_iso['versions']}")

    world_shared = {"target_in_reach": True}
    shared = SharedStateBaseline()
    res_shared = shared.run(world_shared)
    print(f"  Shared-flat baseline: success={res_shared['success']} "
          f"passed={res_shared['passed']}/{res_shared['total']} "
          f"leaks={res_shared['leaks']} dirty_material={res_shared['dirty_material']} "
          f"fto_ok={res_shared['fto_ok']}")
    print()

    print("=" * 72)
    print("[Demo 2] 分层规划：扁平乘积搜索 vs 分层模板细化搜索")
    cost = planning_cost_analysis(branching=2, task_depth=3, chunk_depth=3,
                                  distinct_subgoal_types=2)
    print(f"  task_expansions={cost['task_expansions']} "
          f"chunk_template_expansions={cost['chunk_expansions_per_template']} "
          f"distinct_subgoals={cost['distinct_subgoal_types']}")
    print(f"  flat={cost['flat_expansions']} hier={cost['hier_expansions']} "
          f"reduction_factor={cost['ratio']}x")
    print()

    print("=" * 72)
    print("[Demo 3] 分层 deadline/延迟预算隔离与分配")
    nominal = {"task": 0.08, "chunk": 0.10, "control": 0.02}
    latency_hi = {"task": 0.05, "chunk": 0.12, "control": 0.03}
    ok = allocate_deadlines(1.0, nominal, latency_hi)
    bad = allocate_deadlines(0.35, nominal, latency_hi)
    print(f"  D_total=1.00: feasible={ok['feasible']} degrade={ok['degrade_mode']} "
          f"budget={ok['budget']} sum={ok['sum_budget']}")
    print(f"  D_total=0.35: feasible={bad['feasible']} degrade={bad['degrade_mode']} "
          f"budget={bad['budget']} sum={bad['sum_budget']}")
    print("=" * 72)


if __name__ == "__main__":
    main()
