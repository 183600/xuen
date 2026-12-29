#!/usr/bin/env python3
"""HGP-EMBC 合成原型：分层规划 + 通用操作原语 + 契约验证 + 局部修复 + 跨具身投影。

仅依赖 numpy；用于验证想法区中的定义 1-6 的自洽性。
运行：PYTHONPATH=.pylibs python3 hgp_embc.py
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Set, Tuple
from copy import deepcopy
import numpy as np


# ==================== 符号状态与契约 ====================

State = Dict[str, Any]


def make_state(objects: Dict[str, Dict[str, Any]],
               containers: Dict[str, bool],
               arm_at: Optional[str] = None,
               holding: Optional[str] = None) -> State:
    return {
        "at": {name: props["at"] for name, props in objects.items()},
        "props": deepcopy(objects),
        "open": dict(containers),
        "arm_at": arm_at,
        "holding": holding,
    }


def pre_satisfied(name: str, pre: Callable[[State, Tuple[Any, ...]], bool],
                  state: State, args: Tuple[Any, ...]) -> bool:
    return bool(pre(state, args))


# ==================== 通用操作原语（GOP） ====================

@dataclass
class Primitive:
    """定义 2：参数化通用操作原语 ω = ⟨name, params, contact, pre, eff, cost, caps⟩。"""
    name: str
    params: Tuple[str, ...]
    contact_mode: str
    pre: Callable[[State, Tuple[Any, ...]], bool]
    eff: Callable[[State, Tuple[Any, ...]], State]
    cost: Callable[[State, Tuple[Any, ...]], float]
    capabilities: Set[str]

    def bind(self, args: Tuple[Any, ...]) -> Tuple[str, Tuple[Any, ...]]:
        return (self.name, tuple(args))


def _reach_pre(s: State, a: Tuple[Any, ...]) -> bool:
    return a[0] in s["at"] and s["holding"] is None


def _reach_eff(s: State, a: Tuple[Any, ...]) -> State:
    s = deepcopy(s)
    s["arm_at"] = a[0]
    return s


def _grasp_pre(s: State, a: Tuple[Any, ...]) -> bool:
    obj = a[0]
    return (s["arm_at"] == obj and s["holding"] is None
            and s["props"][obj].get("graspable", True))


def _grasp_eff(s: State, a: Tuple[Any, ...]) -> State:
    s = deepcopy(s)
    s["holding"] = a[0]
    s["arm_at"] = a[0]
    return s


def _gentle_pre(s: State, a: Tuple[Any, ...]) -> bool:
    return _grasp_pre(s, a) and s["props"][a[0]].get("fragile", False)


def _release_pre(s: State, a: Tuple[Any, ...]) -> bool:
    obj, dst = a
    if s["holding"] != obj:
        return False
    if dst in s["open"]:
        return bool(s["open"][dst])
    return dst in s["at"].values()


def _release_eff(s: State, a: Tuple[Any, ...]) -> State:
    s = deepcopy(s)
    obj, dst = a
    s["holding"] = None
    s["at"][obj] = dst
    return s


def _open_pre(s: State, a: Tuple[Any, ...]) -> bool:
    cont = a[0]
    return cont in s["open"] and not s["open"][cont]


def _open_eff(s: State, a: Tuple[Any, ...]) -> State:
    s = deepcopy(s)
    s["open"][a[0]] = True
    return s


def _close_pre(s: State, a: Tuple[Any, ...]) -> bool:
    cont = a[0]
    return cont in s["open"] and s["open"][cont]


def _close_eff(s: State, a: Tuple[Any, ...]) -> State:
    s = deepcopy(s)
    s["open"][a[0]] = False
    return s


def _move_pre(s: State, a: Tuple[Any, ...]) -> bool:
    return a[0] in s["at"] or a[0] in s["open"] or a[0] in s["at"].values()


def _move_eff(s: State, a: Tuple[Any, ...]) -> State:
    s = deepcopy(s)
    s["arm_at"] = a[0]
    return s


def _bimanual_pre(s: State, a: Tuple[Any, ...]) -> bool:
    obj, dst = a
    return s["holding"] == obj and s["props"][obj].get("heavy", False)


def _bimanual_eff(s: State, a: Tuple[Any, ...]) -> State:
    s = deepcopy(s)
    obj, dst = a
    s["holding"] = None
    s["at"][obj] = dst
    return s


def _push_pre(s: State, a: Tuple[Any, ...]) -> bool:
    obj, dst = a
    return (s["holding"] is None and s["at"][obj] == "table"
            and s["props"][obj].get("pushable", False) and dst in s["at"])


def _push_eff(s: State, a: Tuple[Any, ...]) -> State:
    s = deepcopy(s)
    s["at"][a[0]] = a[1]
    return s


def build_skill_library() -> Dict[str, Primitive]:
    cost = lambda s, a: 1.0
    defs = [
        Primitive("reach", ("obj",), "contact", _reach_pre, _reach_eff, cost, {"reach"}),
        Primitive("grasp", ("obj",), "form_closure", _grasp_pre, _grasp_eff, cost, {"grasp"}),
        Primitive("gentle_grasp", ("obj",), "compliant_closure", _gentle_pre, _grasp_eff, cost, {"compliant_grasp"}),
        Primitive("release", ("obj", "dst"), "open", _release_pre, _release_eff, cost, {"release"}),
        Primitive("open", ("cont",), "pull", _open_pre, _open_eff, cost, {"articulate"}),
        Primitive("close", ("cont",), "push", _close_pre, _close_eff, cost, {"articulate"}),
        Primitive("move_to", ("loc",), "free_motion", _move_pre, _move_eff, cost, {"reach"}),
        Primitive("push", ("obj", "dst"), "push", _push_pre, _push_eff, cost, {"push"}),
        Primitive("bimanual_carry", ("obj", "dst"), "bimanual", _bimanual_pre, _bimanual_eff, cost, {"bimanual"}),
    ]
    return {p.name: p for p in defs}


# ==================== 分层任务网络（HTN）与规划 ====================

@dataclass(frozen=True)
class Task:
    name: str
    args: Tuple[Any, ...]


@dataclass
class Method:
    name: str
    applicable: Callable[[State, Tuple[Any, ...]], bool]
    subtasks: Callable[[State, Tuple[Any, ...]], List[Task]]


@dataclass
class PlanNode:
    task: Task
    method: str
    children: List["PlanNode"] = field(default_factory=list)
    primitive: Optional[Tuple[str, Tuple[Any, ...]]] = None
    cost: float = 0.0

    def is_leaf(self) -> bool:
        return self.primitive is not None

    def n_nodes(self) -> int:
        return 1 + sum(c.n_nodes() for c in self.children)

    def leaves(self) -> List["PlanNode"]:
        if self.is_leaf():
            return [self]
        out: List[PlanNode] = []
        for c in self.children:
            out.extend(c.leaves())
        return out


class HTNPlanner:
    """定义 1/3：按契约自顶向下分解，返回分层计划树并计数扩展。"""

    def __init__(self, library: Dict[str, Primitive], methods: Dict[str, List[Method]],
                 max_depth: int = 12):
        self.library = library
        self.methods = methods
        self.max_depth = max_depth
        self.expansions = 0
        self.primitive_steps = 0

    def plan(self, task: Task, state: State, depth: int = 0) -> Optional[Tuple[PlanNode, State]]:
        self.expansions += 1
        if depth > self.max_depth:
            return None
        if task.name in self.library:
            prim = self.library[task.name]
            if not prim.pre(state, task.args):
                return None
            nxt = prim.eff(state, task.args)
            self.primitive_steps += 1
            node = PlanNode(task, method="primitive",
                            primitive=prim.bind(task.args),
                            cost=prim.cost(state, task.args))
            return node, nxt
        for method in self.methods.get(task.name, []):
            if not method.applicable(state, task.args):
                continue
            cur_state = state
            children: List[PlanNode] = []
            ok = True
            for sub in method.subtasks(cur_state, task.args):
                res = self.plan(sub, cur_state, depth + 1)
                if res is None:
                    ok = False
                    break
                child, cur_state = res
                children.append(child)
            if ok:
                total_cost = sum(c.cost for c in children)
                node = PlanNode(task, method=method.name, children=children, cost=total_cost)
                return node, cur_state
        return None


def build_methods() -> Dict[str, List[Method]]:
    """分层任务结构：transport -> open/pick/place/close -> reach/grasp/release ..."""

    def transport_applicable(s: State, a: Tuple[Any, ...]) -> bool:
        obj, src, dst = a
        return s["at"].get(obj) == src and s["props"][obj].get("movable", True)

    def transport_subtasks(s: State, a: Tuple[Any, ...]) -> List[Task]:
        obj, src, dst = a
        tasks: List[Task] = []
        if dst in s["open"] and not s["open"][dst]:
            tasks.append(Task("open", (dst,)))
        tasks.append(Task("pick", (obj, src)))
        tasks.append(Task("place", (obj, dst)))
        if dst in s["open"]:
            tasks.append(Task("close", (dst,)))
        return tasks

    def pick_applicable(s: State, a: Tuple[Any, ...]) -> bool:
        obj, src = a
        return s["at"].get(obj) == src and s["holding"] is None

    def pick_subtasks(s: State, a: Tuple[Any, ...]) -> List[Task]:
        obj, src = a
        grasp = "gentle_grasp" if s["props"][obj].get("fragile", False) else "grasp"
        return [Task("reach", (obj,)), Task(grasp, (obj,))]

    def place_subtasks(s: State, a: Tuple[Any, ...]) -> List[Task]:
        obj, dst = a
        return [Task("move_to", (dst,)), Task("release", (obj, dst))]

    def bimanual_applicable(s: State, a: Tuple[Any, ...]) -> bool:
        obj, src, dst = a
        return s["props"][obj].get("heavy", False) and s["at"].get(obj) == src

    def bimanual_subtasks(s: State, a: Tuple[Any, ...]) -> List[Task]:
        obj, src, dst = a
        tasks = [Task("pick", (obj, src)), Task("bimanual_carry", (obj, dst))]
        return tasks

    return {
        "transport": [
            Method("heavy_bimanual", bimanual_applicable, bimanual_subtasks),
            Method("symbolic_standard", transport_applicable, transport_subtasks),
        ],
        "pick": [Method("affordance_pick", pick_applicable, pick_subtasks)],
        "place": [Method("standard_place", lambda s, a: s["holding"] == a[0], place_subtasks)],
    }


# ==================== 扁平规划基线（无分层，直接搜索原语） ====================

class FlatPlanner:
    def __init__(self, library: Dict[str, Primitive], max_depth: int = 6):
        self.library = library
        self.max_depth = max_depth
        self.expansions = 0

    def goal(self, state: State, goal: State) -> bool:
        return all(state["at"][o] == loc for o, loc in goal["at"].items()) and \
            all(state["open"][c] == v for c, v in goal["open"].items())

    def plan(self, state: State, goal: State) -> Optional[List[Tuple[str, Tuple[Any, ...]]]]:
        objs = list(state["at"].keys())
        conts = list(state["open"].keys())
        locs = set(state["at"].values()) | set(conts)
        frontier: List[Tuple[State, List[Tuple[str, Tuple[Any, ...]]]]] = [(state, [])]
        seen: Set[str] = set()
        while frontier:
            cur, path = frontier.pop(0)
            if self.goal(cur, goal):
                return path
            if len(path) >= self.max_depth:
                continue
            self.expansions += 1
            cand: List[Tuple[str, Tuple[Any, ...]]] = []
            cand += [("move_to", (o,)) for o in objs]
            cand += [("reach", (o,)) for o in objs]
            cand += [("grasp", (o,)) for o in objs]
            cand += [("gentle_grasp", (o,)) for o in objs]
            cand += [("release", (o, c)) for o in objs for c in locs]
            cand += [("open", (c,)) for c in conts]
            cand += [("close", (c,)) for c in conts]
            for name, args in cand:
                prim = self.library[name]
                if not prim.pre(cur, args):
                    continue
                nxt = prim.eff(cur, args)
                key = repr(sorted(nxt["at"].items())) + repr(sorted(nxt["open"].items())) + \
                    repr(nxt["holding"]) + repr(nxt["arm_at"])
                if key in seen:
                    continue
                seen.add(key)
                frontier.append((nxt, path + [(name, args)]))
        return None


# ==================== 局部修复（分层回滚） ====================

@dataclass
class RepairStats:
    attempted: int = 0
    failed_at: Optional[str] = None
    replanned_subtask: Optional[str] = None
    preserved_prefix: int = 0
    repaired: bool = False


def execute_with_repair(root: PlanNode, state: State, planner: HTNPlanner,
                        fail_leaf_index: int = 1) -> Tuple[State, RepairStats]:
    leaves = root.leaves()
    stats = RepairStats()
    cur = state
    idx = 0
    injected = False
    while idx < len(leaves):
        leaf = leaves[idx]
        stats.attempted += 1
        name, args = leaf.primitive  # type: ignore[misc]
        if not injected and idx == fail_leaf_index:
            injected = True
            stats.failed_at = f"{name}{args}"
            # 找到失败叶子的最小父任务（此处取其父任务 pick 作为修复单元）
            target = Task("pick", (args[0], cur["at"][args[0]])) if name in ("grasp", "gentle_grasp", "reach", "move_to") else leaf.task
            res = planner.plan(target, cur)
            if res is None:
                return cur, stats
            new_sub, cur = res
            stats.replanned_subtask = f"{target.name}{target.args}"
            stats.preserved_prefix = idx
            new_leaves = new_sub.leaves()
            # 用修复后的叶子替换失败叶子，继续执行
            leaves = leaves[:idx] + new_leaves + leaves[idx + 1:]
            stats.repaired = True
            continue
        prim = planner.library[name]
        cur = prim.eff(cur, args)
        idx += 1
    return cur, stats


# ==================== 跨具身语义投影（定义 5） ====================

@dataclass
class Embodiment:
    name: str
    capabilities: Set[str]
    speed_scale: float
    force_scale: float
    aliases: Dict[str, str]


def build_embodiments() -> Dict[str, Embodiment]:
    base = {"reach", "grasp", "compliant_grasp", "release", "articulate", "push"}
    return {
        "single_arm": Embodiment("single_arm", base, 1.0, 1.0,
                                 {"gentle_grasp": "grasp"}),
        "arm_plus_hand": Embodiment("arm_plus_hand", base, 1.2, 1.3,
                                    {"gentle_grasp": "gentle_grasp"}),
        "dual_arm": Embodiment("dual_arm", base | {"bimanual"}, 0.8, 1.8,
                               {"gentle_grasp": "gentle_grasp"}),
    }


def project_plan(root: PlanNode, library: Dict[str, Primitive],
                 embodiment: Embodiment) -> Tuple[List[Dict[str, Any]], float]:
    """把同一语义计划投影到具体具身：能力检查 + 参数缩放。"""
    out: List[Dict[str, Any]] = []
    total_cost = 0.0
    for leaf in root.leaves():
        name, args = leaf.primitive  # type: ignore[misc]
        prim = library[name]
        caps = prim.capabilities
        if not (caps & embodiment.capabilities):
            raise RuntimeError(f"embodiment {embodiment.name} lacks capability {caps}")
        exec_name = embodiment.aliases.get(name, name)
        total_cost += leaf.cost / max(embodiment.speed_scale, 1e-6)
        out.append({"semantic": name, "exec": exec_name, "args": args,
                    "force_scale": embodiment.force_scale})
    return out, total_cost


# ==================== 通用原语编码器（定义 4） ====================

class GeneralistEncoder:
    """块/原语编码对具身与对象身份不变，仅保留接触模式与抽象属性。"""

    CONTACT = ["contact", "form_closure", "compliant_closure", "open",
               "pull", "push", "free_motion"]

    def encode(self, prim_name: str, primitive: Optional[Primitive],
               object_props: Dict[str, Any]) -> np.ndarray:
        vec = np.zeros(len(self.CONTACT) + 4)
        if primitive is not None and primitive.contact_mode in self.CONTACT:
            vec[self.CONTACT.index(primitive.contact_mode)] = 1.0
        vec[-4] = 1.0 if object_props.get("fragile") else 0.0
        vec[-3] = 1.0 if object_props.get("heavy") else 0.0
        vec[-2] = 1.0 if object_props.get("graspable", True) else 0.0
        vec[-1] = 1.0 if object_props.get("pushable") else 0.0
        return vec

    @staticmethod
    def cosine(a: np.ndarray, b: np.ndarray) -> float:
        d = (np.linalg.norm(a) * np.linalg.norm(b)) + 1e-8
        return float(np.dot(a, b) / d)


# ==================== 演示与自检 ====================

def make_world() -> State:
    objects = {
        "cup": {"at": "table", "graspable": True, "fragile": True, "movable": True},
        "pen": {"at": "table", "graspable": True, "fragile": False, "movable": True,
                "pushable": True},
        "anvil": {"at": "floor", "graspable": True, "fragile": False, "movable": True,
                  "heavy": True},
    }
    return make_state(objects, {"drawer": False})


def demo() -> None:
    lib = build_skill_library()
    methods = build_methods()
    print("=" * 72)
    print("[Demo 1] 分层规划：未见指令『把易碎杯子放进抽屉』被分解为原语契约链")
    planner = HTNPlanner(lib, methods)
    s0 = make_world()
    task = Task("transport", ("cup", "table", "drawer"))
    res = planner.plan(task, s0)
    assert res is not None
    plan, s_final = res
    assert s_final["at"]["cup"] == "drawer" and s_final["open"]["drawer"] is False
    print(f"  plan_method={plan.method} nodes={plan.n_nodes()} "
          f"primitives={[l.primitive[0] for l in plan.leaves()]} cost={plan.cost:.1f}")
    print(f"  HTN expansions={planner.expansions} primitive_steps={planner.primitive_steps}")

    print("=" * 72)
    print("[Demo 2] 扁平规划 vs 分层规划：相同目标下的搜索扩展对比")
    goal = make_state(
        {"cup": {"at": "drawer"}, "pen": {"at": "table"}, "anvil": {"at": "floor"}},
        {"drawer": False})
    flat = FlatPlanner(lib, max_depth=8)
    flat_plan = flat.plan(s0, goal)
    assert flat_plan is not None
    print(f"  flat plan len={len(flat_plan)} expansions={flat.expansions}")
    print(f"  htn  plan len={len(plan.leaves())} expansions={planner.expansions}")

    print("=" * 72)
    print("[Demo 3] 分层局部修复：gentle_grasp 失败时只重规划 pick 子树")
    planner2 = HTNPlanner(lib, methods)
    plan2, _ = planner2.plan(task, s0)
    s_rep, stats = execute_with_repair(plan2, s0, planner2, fail_leaf_index=2)
    print(f"  failed_at={stats.failed_at} replanned={stats.replanned_subtask} "
          f"preserved_prefix={stats.preserved_prefix} repaired={stats.repaired}")
    print(f"  final at[cup]={s_rep['at']['cup']} open[drawer]={s_rep['open']['drawer']} "
          f"attempted={stats.attempted}")

    print("=" * 72)
    print("[Demo 4] 跨具身语义投影：同一分层计划适配不同本体")
    embs = build_embodiments()
    for name in ("single_arm", "arm_plus_hand", "dual_arm"):
        projected, cost = project_plan(plan, lib, embs[name])
        print(f"  {name:14s} k={len(projected)} cost={cost:.2f} "
              f"execs={[p['exec'] for p in projected]}")

    print("=" * 72)
    print("[Demo 5] 重物任务触发重载方法：heavy 对象走 bimanual 方法，且单臂无法投影")
    planner3 = HTNPlanner(lib, methods)
    task_heavy = Task("transport", ("anvil", "floor", "drawer"))
    plan_heavy, _ = planner3.plan(task_heavy, s0)
    print(f"  method={plan_heavy.method} "
          f"leaves={[l.primitive[0] for l in plan_heavy.leaves()]}")
    for name in ("single_arm", "dual_arm"):
        try:
            projected, cost = project_plan(plan_heavy, lib, embs[name])
            print(f"  {name:14s} projected k={len(projected)} cost={cost:.2f}")
        except RuntimeError as exc:
            print(f"  {name:14s} projection rejected: {exc}")

    print("=" * 72)
    print("[Demo 6] 通用原语编码：同接触模式跨对象/具身不变")
    enc = GeneralistEncoder()
    c_grasp_cup = enc.encode("gentle_grasp", lib["gentle_grasp"],
                             s0["props"]["cup"])
    c_grasp_pen = enc.encode("gentle_grasp", lib["gentle_grasp"],
                             s0["props"]["pen"])
    c_push_pen = enc.encode("push", lib["push"], s0["props"]["pen"])
    print(f"  sim(gentle_grasp/cup, gentle_grasp/pen)={enc.cosine(c_grasp_cup, c_grasp_pen):.3f}")
    print(f"  sim(gentle_grasp/cup, push/pen)={enc.cosine(c_grasp_cup, c_push_pen):.3f}")

    print("=" * 72)
    print("[Demo 7] 合成消融：有/无分层与契约")
    print(f"  hierarchical expansions={planner.expansions}")
    print(f"  flat expansions={flat.expansions}")
    print(f"  compositional generalization: unseen cup->drawer solved={s_final['at']['cup'] == 'drawer'}")
    print("=" * 72)


if __name__ == "__main__":
    demo()
