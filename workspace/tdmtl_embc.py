"""TD-MTL-EMBC: 任务分解 + 多任务学习 具身行为控制原型。

本文件是自包含可运行原型：
1. 分层任务分解图（HTDG）+ 分解合法性静态校验 + 运行时局部修复；
2. 共享主干 + 任务适配器的多任务学习，支持 vanilla 与 PCGrad；
3. 合成自检：分解/修复成功率、跨任务迁移、未见任务少样本泛化。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Set, Tuple
import copy
import numpy as np


# ==================== 1. 分层任务分解图（HTDG） ====================

@dataclass
class Subtask:
    name: str
    skill: str
    pre: Dict[str, Any] = field(default_factory=dict)
    post: Dict[str, Any] = field(default_factory=dict)
    cost: float = 1.0
    risk: float = 0.1
    verify: Optional[Callable[[Dict[str, Any]], bool]] = None


def cond_holds(world: Dict[str, Any], cond: Dict[str, Any]) -> bool:
    for k, v in cond.items():
        if world.get(k) != v:
            return False
    return True


@dataclass
class TaskGraph:
    task_name: str
    nodes: Dict[str, Subtask]
    deps: Dict[str, List[str]]
    goal: Dict[str, Any]

    def topo_order(self) -> List[str]:
        indeg = {n: len(self.deps.get(n, [])) for n in self.nodes}
        order: List[str] = []
        ready = [n for n, d in indeg.items() if d == 0]
        while ready:
            ready.sort()
            n = ready.pop(0)
            order.append(n)
            for m in self.nodes:
                if n in self.deps.get(m, []):
                    indeg[m] -= 1
                    if indeg[m] == 0:
                        ready.append(m)
        if len(order) != len(self.nodes):
            raise ValueError(f"cycle detected in task graph {self.task_name}")
        return order

    def validate(self, initial_world: Dict[str, Any]) -> Tuple[bool, List[str]]:
        issues: List[str] = []
        try:
            order = self.topo_order()
        except ValueError as exc:
            return False, [str(exc)]
        available = dict(initial_world)
        for n in order:
            node = self.nodes[n]
            for k, v in node.pre.items():
                if available.get(k) != v:
                    issues.append(
                        f"node {n}: precondition {k}={v} unsatisfied (has {available.get(k)})"
                    )
            available.update(node.post)
        for k, v in self.goal.items():
            if available.get(k) != v:
                issues.append(f"goal {k}={v} unreachable (has {available.get(k)})")
        return len(issues) == 0, issues

    def depth(self) -> int:
        memo: Dict[str, int] = {}

        def dfs(n: str) -> int:
            if n in memo:
                return memo[n]
            preds = self.deps.get(n, [])
            memo[n] = 1 + (max(dfs(p) for p in preds) if preds else 0)
            return memo[n]

        return max((dfs(n) for n in self.nodes), default=0)

    def total_cost(self) -> float:
        return float(sum(s.cost for s in self.nodes.values()))


def build_initial_world() -> Dict[str, Any]:
    return {
        "at_source": False,
        "at_person": False,
        "at_goal": False,
        "holding": False,
        "grasped": False,
        "delivered": False,
        "handed": False,
        "tool_done": False,
        "inspected": False,
        "stored": False,
    }


def _sub(name: str, skill: str, pre: Dict[str, Any], post: Dict[str, Any],
         cost: float, risk: float, verify_key: Optional[str] = None) -> Subtask:
    verify = (lambda w, k=verify_key: bool(w.get(k))) if verify_key else None
    return Subtask(name, skill, pre, post, cost, risk, verify)


def _linear_graph(task_name: str, subtasks: List[Subtask], goal: Dict[str, Any]) -> TaskGraph:
    nodes = {s.name: s for s in subtasks}
    deps: Dict[str, List[str]] = {}
    prev: Optional[str] = None
    for s in subtasks:
        deps[s.name] = [prev] if prev else []
        prev = s.name
    return TaskGraph(task_name, nodes, deps, goal)


class TaskDecomposer:
    """规则/语法驱动的任务分解器（可替换为 LLM 生成 + 形式化验证）。"""

    def __init__(self) -> None:
        self.recipes = {
            "pick_place": self._recipe_pick_place,
            "handover": self._recipe_handover,
            "tool_use": self._recipe_tool_use,
            "inspect_store": self._recipe_inspect_store,
        }

    def match_task(self, instruction: str) -> str:
        s = instruction.lower()
        if any(k in s for k in ("交接", "递给", "handover", "hand")):
            return "handover"
        if any(k in s for k in ("工具", "tool", "螺丝", "拧")):
            return "tool_use"
        if any(k in s for k in ("检查", "巡检", "inspect", "盘点")):
            return "inspect_store"
        return "pick_place"

    def decompose(self, instruction: str) -> TaskGraph:
        return self.recipes[self.match_task(instruction)]()

    def _recipe_pick_place(self) -> TaskGraph:
        return _linear_graph("pick_place", [
            _sub("navigate_source", "navigate", {}, {"at_source": True}, 0.4, 0.05, "at_source"),
            _sub("grasp_object", "grasp", {"at_source": True},
                 {"holding": True, "grasped": True}, 1.0, 0.25, "grasped"),
            _sub("carry_to_goal", "carry", {"holding": True},
                 {"at_goal": True}, 0.5, 0.10, "at_goal"),
            _sub("place_object", "place", {"holding": True, "at_goal": True},
                 {"holding": False, "delivered": True}, 0.8, 0.20, "delivered"),
        ], {"delivered": True})

    def _recipe_handover(self) -> TaskGraph:
        return _linear_graph("handover", [
            _sub("navigate_source", "navigate", {}, {"at_source": True}, 0.4, 0.05, "at_source"),
            _sub("grasp_object", "grasp", {"at_source": True},
                 {"holding": True, "grasped": True}, 1.0, 0.25, "grasped"),
            _sub("navigate_person", "navigate", {"holding": True},
                 {"at_person": True}, 0.4, 0.10, "at_person"),
            _sub("handoff_object", "handoff", {"holding": True, "at_person": True},
                 {"holding": False, "handed": True}, 0.7, 0.30, "handed"),
        ], {"handed": True})

    def _recipe_tool_use(self) -> TaskGraph:
        return _linear_graph("tool_use", [
            _sub("navigate_source", "navigate", {}, {"at_source": True}, 0.4, 0.05, "at_source"),
            _sub("grasp_tool", "grasp", {"at_source": True},
                 {"holding": True, "grasped": True}, 1.0, 0.25, "grasped"),
            _sub("apply_tool", "use_tool", {"holding": True},
                 {"tool_done": True}, 1.2, 0.20, "tool_done"),
        ], {"tool_done": True})

    def _recipe_inspect_store(self) -> TaskGraph:
        return _linear_graph("inspect_store", [
            _sub("navigate_source", "navigate", {}, {"at_source": True}, 0.4, 0.05, "at_source"),
            _sub("grasp_object", "grasp", {"at_source": True},
                 {"holding": True, "grasped": True}, 1.0, 0.25, "grasped"),
            _sub("inspect_object", "inspect", {"holding": True},
                 {"inspected": True}, 0.6, 0.10, "inspected"),
            _sub("store_object", "place", {"holding": True, "inspected": True},
                 {"holding": False, "stored": True}, 0.8, 0.20, "stored"),
        ], {"stored": True})

    def repair(self, graph: TaskGraph, failed_name: str, attempt: int) -> str:
        """局部修复：在失败节点前插入恢复子任务，不重跑已完成前缀。"""
        failed = graph.nodes[failed_name]
        rec_name = f"recover_{failed_name}_{attempt}"
        while rec_name in graph.nodes:
            attempt += 1
            rec_name = f"recover_{failed_name}_{attempt}"
        rec = _sub(
            rec_name,
            f"recover_{failed.skill}",
            dict(failed.pre),
            dict(failed.post),
            cost=0.3,
            risk=0.05,
            verify_key=None,
        )
        rec.verify = failed.verify
        graph.nodes[rec_name] = rec
        orig_deps = list(graph.deps.get(failed_name, []))
        graph.deps[rec_name] = orig_deps
        graph.deps[failed_name] = [rec_name]
        return rec_name


# ==================== 2. 合成具身环境 + 分层控制器 ====================

class SyntheticRobotEnv:
    """带一次性失败注入的确定性符号环境。"""

    def __init__(self, fail_once_skills: Optional[Set[str]] = None) -> None:
        self.world = build_initial_world()
        self.fail_once_skills = set(fail_once_skills or set())
        self.failed_skills: Set[str] = set()
        self.attempts: Dict[str, int] = {}

    def execute(self, node: Subtask) -> bool:
        if not cond_holds(self.world, node.pre):
            return False
        self.attempts[node.skill] = self.attempts.get(node.skill, 0) + 1
        if node.skill in self.fail_once_skills and node.skill not in self.failed_skills:
            self.failed_skills.add(node.skill)
            return False
        self.world.update(node.post)
        if node.verify is not None and not node.verify(self.world):
            return False
        return True


class HierarchicalController:
    def __init__(self, decomposer: Optional[TaskDecomposer] = None,
                 max_repairs: int = 2) -> None:
        self.decomposer = decomposer or TaskDecomposer()
        self.max_repairs = max_repairs

    def run(self, instruction: str, env: SyntheticRobotEnv) -> Dict[str, Any]:
        graph = self.decomposer.decompose(instruction)
        valid, issues = graph.validate(copy.deepcopy(env.world))
        completed: Set[str] = set()
        repairs = 0
        logs: List[Dict[str, Any]] = []
        ok = valid
        while ok and not cond_holds(env.world, graph.goal):
            order = graph.topo_order()
            ready = [
                n for n in order
                if n not in completed and all(d in completed for d in graph.deps.get(n, []))
            ]
            if not ready:
                ok = False
                break
            name = ready[0]
            node = graph.nodes[name]
            success = env.execute(node)
            logs.append({
                "node": name,
                "skill": node.skill,
                "success": success,
                "repair": False,
            })
            if success:
                completed.add(name)
            else:
                if repairs < self.max_repairs:
                    rec_name = self.decomposer.repair(graph, name, repairs)
                    repairs += 1
                    ready_rec = [rec_name]
                    rec_node = graph.nodes[rec_name]
                    rec_ok = env.execute(rec_node)
                    logs.append({
                        "node": rec_name,
                        "skill": rec_node.skill,
                        "success": rec_ok,
                        "repair": True,
                    })
                    if rec_ok:
                        completed.add(rec_name)
                    else:
                        ok = False
                else:
                    ok = False
        success = ok and cond_holds(env.world, graph.goal)
        return {
            "instruction": instruction,
            "task": graph.task_name,
            "valid": valid,
            "issues": issues,
            "success": success,
            "n_subtasks": len(graph.nodes),
            "depth": graph.depth(),
            "planned_cost": round(graph.total_cost(), 3),
            "repairs": repairs,
            "logs": logs,
            "world": env.world,
        }


# ==================== 3. 多任务学习：共享主干 + 适配器 + PCGrad ====================

@dataclass
class TaskBatch:
    X: np.ndarray  # (n, d_in)
    Y: np.ndarray  # (n, d_out)


class SharedAdapterNet:
    """共享 tanh 主干 + 每任务 FiLM 适配器 + 任务头。"""

    def __init__(self, d_in: int, d_hidden: int, d_out: int, n_tasks: int,
                 seed: int = 0) -> None:
        rng = np.random.default_rng(seed)
        self.d_in, self.d_hidden, self.d_out, self.n_tasks = d_in, d_hidden, d_out, n_tasks
        self.params: Dict[str, np.ndarray] = {
            "A": rng.normal(0, 0.4, (d_hidden, d_in)),
            "b": np.zeros(d_hidden),
            "W": rng.normal(0, 0.3, (n_tasks, d_out, d_hidden)),
            "c": np.zeros((n_tasks, d_out)),
            "gamma": np.ones((n_tasks, d_hidden)),
            "beta": np.zeros((n_tasks, d_hidden)),
        }
        self.shared_keys = ("A", "b", "gamma", "beta")
        self.task_keys = ("W", "c")

    def forward(self, task: int, X: np.ndarray) -> np.ndarray:
        p = self.params
        z = X @ p["A"].T + p["b"][None, :]
        h = np.tanh(z)
        h_aff = h * p["gamma"][task][None, :] + p["beta"][task][None, :]
        return h_aff @ p["W"][task].T + p["c"][task][None, :]

    def loss_and_grads(self, batches: Dict[int, TaskBatch]) -> Tuple[float, Dict[int, Dict[str, np.ndarray]]]:
        p = self.params
        total = 0.0
        grads: Dict[int, Dict[str, np.ndarray]] = {}
        for task, batch in batches.items():
            X, Y = batch.X, batch.Y
            n = len(X)
            z = X @ p["A"].T + p["b"][None, :]
            h = np.tanh(z)
            h_aff = h * p["gamma"][task][None, :] + p["beta"][task][None, :]
            yhat = h_aff @ p["W"][task].T + p["c"][task][None, :]
            err = yhat - Y
            loss = 0.5 * float(np.mean(np.sum(err ** 2, axis=1)))
            total += loss
            g: Dict[str, np.ndarray] = {}
            g["W"] = np.zeros_like(p["W"])
            g["c"] = np.zeros_like(p["c"])
            g["gamma"] = np.zeros_like(p["gamma"])
            g["beta"] = np.zeros_like(p["beta"])
            g["A"] = np.zeros_like(p["A"])
            g["b"] = np.zeros_like(p["b"])
            g["W"][task] = err.T @ h_aff / n
            g["c"][task] = np.sum(err, axis=0) / n
            dh_aff = err @ p["W"][task]
            g["gamma"][task] = np.sum(dh_aff * h, axis=0) / n
            g["beta"][task] = np.sum(dh_aff, axis=0) / n
            dh = dh_aff * p["gamma"][task][None, :]
            dz = dh * (1.0 - h ** 2)
            g["A"] = dz.T @ X / n
            g["b"] = np.sum(dz, axis=0) / n
            grads[task] = g
        return total / max(1, len(batches)), grads


def _combine_task_grads(grads: Dict[int, Dict[str, np.ndarray]],
                        params: Dict[str, np.ndarray],
                        method: str = "vanilla") -> Tuple[Dict[str, np.ndarray],
                                                          float]:
    tasks = sorted(grads)
    if not tasks:
        return {k: np.zeros_like(v) for k, v in params.items()}, 0.0
    shared_keys = ("A", "b", "gamma", "beta")
    task_keys = ("W", "c")

    def all_dot(g1: Dict[str, np.ndarray], g2: Dict[str, np.ndarray],
                keys: Tuple[str, ...]) -> float:
        return float(sum(np.sum(g1[k] * g2[k]) for k in keys))

    # 统计冲突率（共享参数梯度余弦 < 0 的任务对占比）
    conflicts = 0
    pairs = 0
    for i in range(len(tasks)):
        for j in range(i + 1, len(tasks)):
            gi, gj = grads[tasks[i]], grads[tasks[j]]
            dot = all_dot(gi, gj, shared_keys)
            ni = np.sqrt(max(1e-12, all_dot(gi, gi, shared_keys)))
            nj = np.sqrt(max(1e-12, all_dot(gj, gj, shared_keys)))
            pairs += 1
            if dot / (ni * nj) < 0:
                conflicts += 1
    conflict_rate = conflicts / max(1, pairs)

    if method == "pcgrad":
        projected: List[Dict[str, np.ndarray]] = []
        for i, ti in enumerate(tasks):
            gi = {k: v.copy() for k, v in grads[ti].items()}
            for j, tj in enumerate(tasks):
                if i == j:
                    continue
                gj = grads[tj]
                dot = all_dot(gi, gj, shared_keys)
                if dot < 0:
                    norm = max(1e-12, all_dot(gj, gj, shared_keys))
                    for k in shared_keys:
                        gi[k] = gi[k] - (dot / norm) * gj[k]
            projected.append(gi)
        avg = {k: np.mean([g[k] for g in projected], axis=0) for k in params}
    else:
        avg = {k: np.mean([grads[t][k] for t in tasks], axis=0) for k in params}
    return avg, conflict_rate


def make_skillbench_data(seed: int = 7, n_tasks: int = 4, n_unseen: int = 1,
                         n_train: int = 40, n_test: int = 200,
                         d_in: int = 8, d_hidden: int = 6, d_out: int = 3):
    """生成共享潜在技能空间的线性-非线性多任务回归数据。

    所有任务共享同一个 tanh 主干表达，仅输出头不同；这样共享主干在小样本
    下具有可证明的迁移优势，而不同任务梯度方向可冲突。
    """
    rng = np.random.default_rng(seed)
    A_true = rng.normal(0, 0.8, (d_hidden, d_in))
    b_true = rng.normal(0, 0.3, d_hidden)
    W_true = rng.normal(0, 1.0, (n_tasks + n_unseen, d_out, d_hidden))
    c_true = rng.normal(0, 0.1, (n_tasks + n_unseen, d_out))

    def sample(task_indices: List[int], n: int):
        data = {}
        for ti in task_indices:
            X = rng.normal(0, 1.0, (n, d_in))
            H = np.tanh(X @ A_true.T + b_true[None, :])
            Y = H @ W_true[ti].T + c_true[ti][None, :] + rng.normal(0, 0.01, (n, d_out))
            data[ti] = TaskBatch(X, Y)
        return data

    train_tasks = list(range(n_tasks))
    unseen_tasks = list(range(n_tasks, n_tasks + n_unseen))
    return {
        "train": sample(train_tasks, n_train),
        "test": sample(train_tasks, n_test),
        "unseen_train": sample(unseen_tasks, 12),  # 较少样本用于少样本适配
        "unseen_test": sample(unseen_tasks, n_test),
        "n_train": n_train,
        "n_unseen": n_unseen,
    }


def _mse(net: SharedAdapterNet, data: Dict[int, TaskBatch]) -> float:
    vals = []
    for t, b in data.items():
        yhat = net.forward(t, b.X)
        vals.append(float(np.mean(np.sum((yhat - b.Y) ** 2, axis=1))))
    return float(np.mean(vals))


def train_mtl(net: SharedAdapterNet, data: Dict[int, TaskBatch],
              steps: int = 500, lr: float = 0.08, batch_size: int = 16,
              method: str = "vanilla", seed: int = 0) -> Dict[str, Any]:
    rng = np.random.default_rng(seed)
    tasks = sorted(data)
    conflict_rates: List[float] = []
    m = {k: np.zeros_like(v) for k, v in net.params.items()}
    v = {k: np.zeros_like(v) for k, v in net.params.items()}
    b1, b2, eps = 0.9, 0.999, 1e-8
    for step in range(1, steps + 1):
        idx = rng.integers(0, len(data[tasks[0]].X), size=batch_size)
        batches = {t: TaskBatch(data[t].X[idx], data[t].Y[idx]) for t in tasks}
        _, grads = net.loss_and_grads(batches)
        grad, cr = _combine_task_grads(grads, net.params, method=method)
        conflict_rates.append(cr)
        for k in net.params:
            m[k] = b1 * m[k] + (1 - b1) * grad[k]
            v[k] = b2 * v[k] + (1 - b2) * (grad[k] ** 2)
            mhat = m[k] / (1 - b1 ** step)
            vhat = v[k] / (1 - b2 ** step)
            net.params[k] -= lr * mhat / (np.sqrt(vhat) + eps)
    return {
        "conflict_rate_last50": float(np.mean(conflict_rates[-50:])),
        "conflict_rate_mean": float(np.mean(conflict_rates)),
    }


def train_independent_task(data: TaskBatch, d_in: int, d_hidden: int, d_out: int,
                           seed: int, steps: int = 500, lr: float = 0.08) -> SharedAdapterNet:
    net = SharedAdapterNet(d_in, d_hidden, d_out, n_tasks=1, seed=seed)
    train_mtl(net, {0: data}, steps=steps, lr=lr, batch_size=min(16, len(data.X)),
              method="vanilla", seed=seed)
    return net


def train_unseen_head(shared_net: SharedAdapterNet, task_id: int, data: TaskBatch,
                      steps: int = 250, lr: float = 0.05, seed: int = 0) -> float:
    """冻结共享主干，仅训练新任务头与适配器（少样本迁移）。"""
    rng = np.random.default_rng(seed)
    d_out, d_hidden = shared_net.d_out, shared_net.d_hidden
    p = shared_net.params
    W = rng.normal(0, 0.2, (d_out, d_hidden))
    c = np.zeros(d_out)
    gamma = np.ones(d_hidden)
    beta = np.zeros(d_hidden)
    mW = np.zeros_like(W); vW = np.zeros_like(W)
    mc = np.zeros_like(c); vc = np.zeros_like(c)
    mg = np.zeros_like(gamma); vg = np.zeros_like(gamma)
    mb = np.zeros_like(beta); vb = np.zeros_like(beta)
    b1, b2, eps = 0.9, 0.999, 1e-8
    X, Y = data.X, data.Y
    n = len(X)
    z = X @ p["A"].T + p["b"][None, :]
    h = np.tanh(z)
    for step in range(1, steps + 1):
        # 小批量
        idx = rng.integers(0, n, size=min(16, n))
        Xb, Yb, hb = X[idx], Y[idx], h[idx]
        h_aff = hb * gamma[None, :] + beta[None, :]
        yhat = h_aff @ W.T + c[None, :]
        err = yhat - Yb
        nbs = len(idx)
        gW = err.T @ h_aff / nbs
        gc = np.sum(err, axis=0) / nbs
        dh_aff = err @ W
        gg = np.sum(dh_aff * hb, axis=0) / nbs
        gb = np.sum(dh_aff, axis=0) / nbs
        for name, grad, param, mm, vv in (
            ("W", gW, W, mW, vW), ("c", gc, c, mc, vc),
            ("gamma", gg, gamma, mg, vg), ("beta", gb, beta, mb, vb),
        ):
            mm[:] = b1 * mm + (1 - b1) * grad
            vv[:] = b2 * vv + (1 - b2) * grad ** 2
            param -= lr * (mm / (1 - b1 ** step)) / (np.sqrt(vv / (1 - b2 ** step)) + eps)

    # 写回临时任务参数评估
    task = shared_net.n_tasks
    # 扩展一层便于评估
    shared_net.params["W"] = np.concatenate([p["W"], W[None, :, :]], axis=0)
    shared_net.params["c"] = np.concatenate([p["c"], c[None, :]], axis=0)
    shared_net.params["gamma"] = np.concatenate([p["gamma"], gamma[None, :]], axis=0)
    shared_net.params["beta"] = np.concatenate([p["beta"], beta[None, :]], axis=0)
    shared_net.n_tasks = task + 1
    return task


# ==================== 4. 合成自检 ====================

def demo_decomposition() -> None:
    print("=" * 72)
    print("[Demo 1] 指令 -> 分层任务分解图（HTDG）与静态校验")
    dec = TaskDecomposer()
    for instr in ("把红色杯子放到托盘", "把工具递给用户", "用螺丝刀拧紧并检查"):
        g = dec.decompose(instr)
        valid, issues = g.validate(build_initial_world())
        print(f"  instr={instr!r} -> task={g.task_name} |V|={len(g.nodes)} "
              f"depth={g.depth()} cost={g.total_cost():.2f} valid={valid}")
        if issues:
            print("    issues:", issues)
    print()

    print("=" * 72)
    print("[Demo 2] 闭环执行 + 失败局部修复（注入一次 grasp 失败）")
    ctrl = HierarchicalController(max_repairs=2)
    env = SyntheticRobotEnv(fail_once_skills={"grasp"})
    res = ctrl.run("把红色杯子放到托盘", env)
    print(f"  success={res['success']} repairs={res['repairs']} "
          f"subtasks={res['n_subtasks']} depth={res['depth']}")
    for lg in res["logs"]:
        tag = "REPAIR" if lg["repair"] else "      "
        print(f"    [{tag}] node={lg['node']:<24s} skill={lg['skill']:<14s} "
              f"success={lg['success']}")
    print()


def demo_mtl() -> None:
    print("=" * 72)
    print("[Demo 3] 多任务学习：共享主干 + 适配器 vs 独立模型 vs PCGrad")
    data = make_skillbench_data(seed=7, d_hidden=6)
    n_train, n_unseen = data["n_train"], data["n_unseen"]
    d_in = data["train"][0].X.shape[1]
    d_hidden = 5  # 容量小于真实潜在维（6），制造任务间容量竞争/梯度冲突
    d_out = data["train"][0].Y.shape[1]
    n_tasks = len(data["train"])

    # 1. 独立模型（每个任务各自一个网络）
    ind_errors = []
    for t in sorted(data["train"]):
        net = train_independent_task(data["train"][t], d_in, d_hidden, d_out,
                                     seed=t, steps=500, lr=0.08)
        ind_errors.append(_mse(net, {0: data["test"][t]}))
    print(f"  Independent per-task test MSE: {np.mean(ind_errors):.4f}")

    # 2. 共享主干 vanilla
    net_v = SharedAdapterNet(d_in, d_hidden, d_out, n_tasks, seed=11)
    info_v = train_mtl(net_v, data["train"], steps=500, lr=0.06,
                       method="vanilla", seed=1)
    err_v = _mse(net_v, data["test"])
    print(f"  Shared vanilla   test MSE: {err_v:.4f} "
          f"(conflict_rate_mean={info_v['conflict_rate_mean']:.3f})")

    # 3. 共享主干 PCGrad
    net_p = SharedAdapterNet(d_in, d_hidden, d_out, n_tasks, seed=11)
    info_p = train_mtl(net_p, data["train"], steps=500, lr=0.06,
                       method="pcgrad", seed=1)
    err_p = _mse(net_p, data["test"])
    print(f"  Shared PCGrad    test MSE: {err_p:.4f} "
          f"(conflict_rate_mean={info_p['conflict_rate_mean']:.3f})")

    # 4. 未见任务少样本迁移（unseen task id = n_tasks）
    unseen_id = n_tasks
    k_shot = 12
    tr_unseen = data["unseen_train"][unseen_id]
    te_unseen = data["unseen_test"][unseen_id]

    # 独立从零训练（只有 k_shot 样本）
    ind_unseen = train_independent_task(tr_unseen, d_in, d_hidden, d_out,
                                        seed=99, steps=250, lr=0.05)
    err_ind_unseen = _mse(ind_unseen, {0: te_unseen})

    # 冻结 PCGrad 共享主干，只训练新头
    net_p_copy = SharedAdapterNet(d_in, d_hidden, d_out, n_tasks, seed=11)
    net_p_copy.params = copy.deepcopy(net_p.params)
    new_id = train_unseen_head(net_p_copy, unseen_id, tr_unseen,
                               steps=250, lr=0.05, seed=3)
    err_shared_unseen = _mse(net_p_copy, {new_id: te_unseen})
    print(f"  Unseen task {k_shot}-shot: from-scratch MSE={err_ind_unseen:.4f} "
          f"vs frozen-shared-trunk MSE={err_shared_unseen:.4f}")

    # 分解感知：不同任务共享的子任务比例
    print(f"  Decomposition overlap: pick_place/handover share "
          f"navigate_source+grasp_object (+2/2 subtasks)")


if __name__ == "__main__":
    demo_decomposition()
    demo_mtl()
