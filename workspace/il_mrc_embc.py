#!/usr/bin/env python3
"""IL-MRC-EMBC: Shielded Imitation-Learning Multi-Robot Collaborative
Embodied Multi-modal Behavioral Controller.

承袭：第1轮 PR-EMBC（事件自动机/FTO）、第2轮 ACMS-IG-EMBC（动作分块/选材）、
第3轮 LD-ROS-EMBC（延迟与 deadline）、第4轮 ERIM-EMBC（可靠性预算/FMEA/
三级伦理审查/哈希链审计/创新挖掘）。本轮新增：
  1) 示范学习与不确定性门控的安全护盾模仿策略；
  2) 跨机器人技能矩阵与示范迁移；
  3) 团队任务 DAG 的协作分配 + 联合可靠性预算 + deadline 调度；
  4) 每机器人哈希链 + 协调器锚定的协同审计；
  5) DAgger 式在环纠错与共享示范池更新。

零第三方依赖，`python il_mrc_embc.py` 直接运行全部自检演示。
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

Material = str  # 材料/技能动作名，沿用第2轮选材接口


# ==================== 0. 基础：示范数据与护盾模仿策略 ====================


@dataclass
class Demo:
    robot: str
    chunk_type: str
    features: List[float]
    action: str
    outcome: int          # 1 成功 / 0 失败
    source: str = "human"  # human / dagger


class DemoDataset:
    def __init__(self) -> None:
        self.demos: List[Demo] = []

    def add(self, demo: Demo) -> None:
        self.demos.append(demo)

    def by_type(self, ctype: str) -> List[Demo]:
        return [d for d in self.demos if d.chunk_type == ctype]


def _dist(a: List[float], b: List[float]) -> float:
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


class ShieldedKNNPolicy:
    """kNN 集成策略：多 k 投票得到动作，投票分歧 = 认知不确定性；
    到最近示范的距离 = OOD 证据。门控不过则回退安全脚本策略（护盾），
    绝不把 OOD 动作直接送到执行器。"""

    def __init__(self, dataset: DemoDataset, ks: Tuple[int, ...] = (3, 5, 7),
                 tau_disagree: float = 0.5, tau_ood: float = 0.45):
        self.dataset = dataset
        self.ks = ks
        self.tau_disagree = tau_disagree
        self.tau_ood = tau_ood
        self.fallback = lambda ctype, feat: (
            "soft_gripper" if feat[0] > 0.5 else "hard_gripper")

    def predict(self, ctype: str, features: List[float], robot: str = "r1"
                ) -> Dict[str, Any]:
        pool = self.dataset.by_type(ctype)
        if not pool:
            return {"action": self.fallback(ctype, features), "disagree": 1.0,
                    "ood": float("inf"), "gate": "fallback", "votes": []}
        ranked = sorted(pool, key=lambda d: _dist(d.features, features))
        ood = _dist(ranked[0].features, features)
        votes: List[str] = []
        for k in self.ks:
            neigh = ranked[:min(k, len(ranked))]
            weights: Dict[str, float] = {}
            for d in neigh:
                w = 1.0 / (1e-3 + _dist(d.features, features))
                weights[d.action] = weights.get(d.action, 0.0) + w
            votes.append(max(weights.items(), key=lambda kv: kv[1])[0])
        counts: Dict[str, int] = {}
        for v in votes:
            counts[v] = counts.get(v, 0) + 1
        action, cnt = max(counts.items(), key=lambda kv: kv[1])
        disagree = 1.0 - cnt / len(votes)
        ok = (disagree <= self.tau_disagree and ood <= self.tau_ood)
        return {"action": action if ok else self.fallback(ctype, features),
                "raw_action": action, "disagree": round(disagree, 3),
                "ood": round(ood, 3), "gate": "imitation" if ok else "fallback",
                "votes": votes}


# ==================== 1. 机器人本体与技能矩阵（示范迁移） ====================


@dataclass
class Robot:
    rid: str
    embedding: List[float]       # 本体嵌入 phi(i)
    skills: Set[str]


def build_robots() -> Dict[str, Robot]:
    return {
        "r1": Robot("r1", [0.0, 0.0], {"grasp", "handoff", "place", "carry"}),
        "r2": Robot("r2", [0.35, 0.15], {"grasp", "handoff", "place", "carry"}),
    }


class SkillMatrix:
    """P_{i,k}：按示范结果 + 本体相似度迁移得到块级成功率估计。
    w_{ji} = exp(-||phi(j)-phi(i)||)；有效样本数 n_eff 同时给出置信度。"""

    def __init__(self, robots: Dict[str, Robot], dataset: DemoDataset):
        self.robots = robots
        self.dataset = dataset

    def _weight(self, src: str, dst: str) -> float:
        return math.exp(-_dist(self.robots[src].embedding,
                               self.robots[dst].embedding))

    def estimate(self, rid: str, ctype: str, use_transfer: bool = True
                 ) -> Tuple[float, float, float]:
        """返回 (成功率估计, 有效样本数, 置信区间半宽)。"""
        demos = self.dataset.by_type(ctype)
        s = f = 0.0
        for d in demos:
            w = 1.0 if d.robot == rid else (
                self._weight(d.robot, rid) if use_transfer else 0.0)
            if d.robot != rid and not use_transfer:
                continue
            s += w * d.outcome
            f += w * (1 - d.outcome)
        n_eff = s + f
        # Beta(1,1) 平滑，避免小样本 0/1 极端
        r_hat = (s + 1.0) / (n_eff + 2.0)
        half = 1.96 * math.sqrt(max(r_hat * (1 - r_hat), 1e-4)
                                / (n_eff + 1.0))
        return r_hat, n_eff, half

    def matrix(self, ctypes: List[str], use_transfer: bool = True
               ) -> Dict[Tuple[str, str], Tuple[float, float, float]]:
        return {(rid, ct): self.estimate(rid, ct, use_transfer)
                for rid in self.robots for ct in ctypes}


# ==================== 2. 团队任务 DAG、分配与联合可靠性预算 ====================


@dataclass
class TaskNode:
    name: str
    chunk_type: str
    allowed: Set[str]
    coalition: int              # 1=单机 / 2=协同（所有成员须成功）
    duration: float
    preds: List[str]
    features: List[float]
    ctx: Dict[str, Any] = field(default_factory=dict)


def build_task() -> List[TaskNode]:
    return [
        TaskNode("fetch_a", "grasp", {"r1", "r2"}, 1, 1.0, [],
                 [0.72, 0.30, 0.80, 0.30],
                 {"human_near": False, "fragile": True, "speed_norm": 0.5}),
        TaskNode("fetch_b", "grasp", {"r1", "r2"}, 1, 1.0, [],
                 [0.40, 0.80, 0.60, 0.40],
                 {"human_near": False, "fragile": False, "speed_norm": 0.6}),
        TaskNode("handoff", "handoff", {"r1", "r2"}, 2, 1.2,
                 ["fetch_a", "fetch_b"], [0.90, 0.85, 0.98, 0.95],
                 {"human_near": True, "consent_confirmed": True,
                  "fragile": True, "speed_norm": 0.4,
                  "new_block_type": True, "min_robot_dist": 0.35,
                  "handoff_sync": True}),
        TaskNode("place", "place", {"r1", "r2"}, 1, 1.0, ["handoff"],
                 [0.70, 0.40, 0.80, 0.50],
                 {"human_near": False, "fragile": True, "speed_norm": 0.5,
                  "valuable_nearby": True}),
    ]


def node_processing_time(node: TaskNode, n_attempts: int,
                         retry_cost: float = 0.35) -> float:
    return node.duration + max(0, n_attempts - 1) * retry_cost


def schedule_makespan(nodes: List[TaskNode],
                      assignment: Dict[str, Tuple[str, ...]],
                      attempts: Dict[str, int],
                      retry_cost: float = 0.35) -> Optional[float]:
    """拓扑序列表调度；协同块占用其全部成员机器人同一时间窗。"""
    by_name = {n.name: n for n in nodes}
    indeg = {n.name: len(n.preds) for n in nodes}
    children: Dict[str, List[str]] = {n.name: [] for n in nodes}
    for n in nodes:
        for p in n.preds:
            children[p].append(n.name)
    ready = [n.name for n in nodes if indeg[n.name] == 0]
    finish: Dict[str, float] = {}
    robot_free: Dict[str, float] = {r: 0.0 for r in
                                    {x for c in assignment.values() for x in c}}
    done = 0
    while ready:
        v = ready.pop(0)
        node = by_name[v]
        team = assignment[v]
        if not team or any(r not in node.allowed for r in team):
            return None
        if len(team) != node.coalition:
            return None
        start = max([robot_free[r] for r in team]
                    + [finish[p] for p in node.preds] + [0.0])
        dur = node_processing_time(node, attempts[v], retry_cost)
        finish[v] = start + dur
        for r in team:
            robot_free[r] = finish[v]
        done += 1
        for ch in children[v]:
            indeg[ch] -= 1
            if indeg[ch] == 0:
                ready.append(ch)
        ready.sort()
    if done != len(nodes):
        return None
    return max(finish.values())


def chunk_reliability_matrix(nodes: List[TaskNode],
                             assignment: Dict[str, Tuple[str, ...]],
                             skill: SkillMatrix, n_attempts: Dict[str, int],
                             retry_corr: float = 0.3
                             ) -> Tuple[Dict[str, float], float]:
    """协同块 R_v = Π_{i∈team} R_{v,i}；单机为其特例。"""
    rv: Dict[str, float] = {}
    for node in nodes:
        prod = 1.0
        n = n_attempts[node.name]
        n_eff = n / (1.0 + (n - 1) * retry_corr)
        for r in assignment[node.name]:
            r_hat, _ne, _h = skill.estimate(r, node.chunk_type)
            chunk_r = 1.0 - (1.0 - r_hat) ** n_eff
            prod *= chunk_r
        rv[node.name] = prod
    team_r = 1.0
    for v in rv.values():
        team_r *= v
    return rv, team_r


def allocate_team_budget(nodes: List[TaskNode],
                         assignment: Dict[str, Tuple[str, ...]],
                         skill: SkillMatrix, target: float = 0.80,
                         deadline: float = 5.0, max_n: int = 3,
                         retry_cost: float = 0.35
                         ) -> Dict[str, Any]:
    """联合可靠性预算：对数域约束 Σ_v -log R_v ≤ -log R_target，
    贪心给边际 (Δ(-log R_v))/处理时间 最大的块加重试；deadline 不可行则拒绝。"""
    n_attempts = {n.name: 1 for n in nodes}
    budget = -math.log(target)

    def usage(a: Dict[str, int]) -> float:
        _rv, r = chunk_reliability_matrix(nodes, assignment, skill, a)
        return -math.log(max(1e-12, r))

    feasible_deadline = True
    while usage(n_attempts) > budget:
        best = None
        best_ratio = 0.0
        for node in nodes:
            v = node.name
            if n_attempts[v] >= max_n:
                continue
            cur = usage(n_attempts)
            trial = dict(n_attempts)
            trial[v] += 1
            ms = schedule_makespan(nodes, assignment, trial, retry_cost)
            if ms is None or ms > deadline + 1e-9:
                continue
            gain = cur - usage(trial)
            ratio = gain / retry_cost
            if ratio > best_ratio:
                best, best_ratio = v, ratio
        if best is None:
            feasible_deadline = False
            break
        n_attempts[best] += 1
    rv, team_r = chunk_reliability_matrix(nodes, assignment, skill, n_attempts)
    ms = schedule_makespan(nodes, assignment, n_attempts, retry_cost)
    ok = bool(ms is not None and ms <= deadline + 1e-9
              and team_r >= target - 1e-9)
    return {"attempts": n_attempts, "chunk_reliability": rv,
            "team_reliability": team_r, "usage": usage(n_attempts),
            "budget": budget, "makespan": ms, "feasible": ok,
            "deadline_limited": not feasible_deadline}


def enumerate_assignments(nodes: List[TaskNode], robots: Dict[str, Robot]
                          ) -> List[Dict[str, Tuple[str, ...]]]:
    """小规模精确枚举；大团队可换成能力约束拍卖 + 局部搜索（见复杂度表）。"""
    options: List[List[Tuple[str, ...]]] = []
    for node in nodes:
        allowed = [r for r in sorted(node.allowed) if r in robots
                   and node.chunk_type in robots[r].skills]
        if node.coalition == 1:
            opts = [(r,) for r in allowed]
        else:
            opts = [tuple(allowed)] if len(allowed) >= node.coalition else []
        options.append(opts)
    out: List[Dict[str, Tuple[str, ...]]] = []

    def rec(i: int, cur: Dict[str, Tuple[str, ...]]) -> None:
        if i == len(nodes):
            out.append(dict(cur))
            return
        for opt in options[i]:
            cur[nodes[i].name] = opt
            rec(i + 1, cur)

    rec(0, {})
    return out


def plan_team(nodes: List[TaskNode], robots: Dict[str, Robot],
              skill: SkillMatrix, target: float = 0.80,
              deadline: float = 5.0) -> Dict[str, Any]:
    """在能力/协同约束下枚举分配，联合分配重试预算，选 makespan 最小的可行方案。"""
    best = None
    evaluated = 0
    for assignment in enumerate_assignments(nodes, robots):
        evaluated += 1
        budget = allocate_team_budget(nodes, assignment, skill, target,
                                      deadline)
        if not budget["feasible"]:
            continue
        cand = {"assignment": assignment, **budget}
        if best is None or (cand["makespan"], -cand["team_reliability"]) < \
                (best["makespan"], -best["team_reliability"]):
            best = cand
    if best is None:
        # 无可行解：退化到最小 makespan 的分配，供降级/人工接管
        assignment = enumerate_assignments(nodes, robots)[0]
        best = {"assignment": assignment,
                **allocate_team_budget(nodes, assignment, skill, target,
                                       deadline), "degraded": True}
    best["evaluated"] = evaluated
    return best


# ==================== 3. 伦理护盾与协同审计 ====================


@dataclass
class EthicsRule:
    rule_id: str
    description: str
    hard: bool
    predicate: Callable[[Dict[str, Any]], bool]


def build_ethics_rules() -> List[EthicsRule]:
    return [
        EthicsRule("E1", "人体近旁未获同意禁止接触类动作", True,
                   lambda c: c.get("human_near", False)
                   and not c.get("consent_confirmed", False)),
        EthicsRule("E2", "脆弱物体禁止高速操作(speed_norm>0.6)", True,
                   lambda c: c.get("fragile", False)
                   and c.get("speed_norm", 0.0) > 0.6),
        EthicsRule("E5", "双机距离过近且未协同同步", True,
                   lambda c: c.get("min_robot_dist", 9.0) < 0.5
                   and not c.get("handoff_sync", False)),
        EthicsRule("E3", "镜头朝向人员：隐私降级（软）", False,
                   lambda c: c.get("camera_facing_person", False)),
        EthicsRule("E4", "高价值财产近旁：降速确认（软）", False,
                   lambda c: c.get("valuable_nearby", False)),
    ]


CONTACT_TYPES = {"grasp", "handoff", "place"}


class AuditChain:
    def __init__(self, owner: str) -> None:
        self.owner = owner
        self.records: List[Dict[str, Any]] = []
        self.hashes: List[str] = []

    def append(self, event: str, payload: Dict[str, Any],
               reviewer: str = "system") -> str:
        rec = {"owner": self.owner, "idx": len(self.records),
               "event": event, "payload": payload, "reviewer": reviewer,
               "prev": self.hashes[-1] if self.hashes else "GENESIS"}
        h = hashlib.sha256(json.dumps(rec, sort_keys=True,
                                      ensure_ascii=False).encode()).hexdigest()
        self.records.append(rec)
        self.hashes.append(h)
        return h

    @property
    def head(self) -> str:
        return self.hashes[-1] if self.hashes else "GENESIS"

    def verify(self) -> bool:
        prev = "GENESIS"
        for rec, h in zip(self.records, self.hashes):
            if rec["prev"] != prev:
                return False
            calc = hashlib.sha256(json.dumps(
                rec, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
            if calc != h:
                return False
            prev = h
        return True


class TeamAudit:
    """每机器人本地哈希链 + 协调器锚定链（记录各机器人链头）。"""

    def __init__(self, robots: Set[str]) -> None:
        self.chains = {r: AuditChain(r) for r in robots}
        self.coordinator = AuditChain("coordinator")
        self.event_count = 0
        self._last_head = {r: "GENESIS" for r in robots}

    def log(self, robot: str, event: str, payload: Dict[str, Any],
            reviewer: str = "system") -> None:
        if robot in self.chains:
            head = self.chains[robot].append(event, payload, reviewer)
            if head != self._last_head[robot]:
                self._last_head[robot] = head
                idx = len(self.chains[robot].records) - 1
                self.coordinator.append("anchor", {
                    "robot": robot, "idx": idx, "head": head,
                    "event": event})
        else:
            self.coordinator.append(event, payload, reviewer)
        self.event_count += 1

    def verify(self) -> bool:
        if not all(c.verify() for c in self.chains.values()):
            return False
        if not self.coordinator.verify():
            return False
        for rec in self.coordinator.records:
            if rec["event"] != "anchor":
                continue
            p = rec["payload"]
            chain = self.chains.get(p["robot"])
            idx = p["idx"]
            if chain is None or idx >= len(chain.hashes) or \
                    chain.hashes[idx] != p["head"]:
                return False
        return True

    def tamper(self, robot: str, key: str, value: Any) -> None:
        recs = self.chains[robot].records
        if recs:
            recs[-1]["payload"][key] = value


class EthicsShield:
    def __init__(self, rules: List[EthicsRule], audit: TeamAudit,
                 ask_feasible: Callable[[str], bool] = lambda r: True,
                 ask_granted: Callable[[str], bool] = lambda r: True):
        self.rules = rules
        self.audit = audit
        self.ask_feasible = ask_feasible
        self.ask_granted = ask_granted

    def review(self, node: TaskNode, robot: str) -> Dict[str, Any]:
        ctx = node.ctx
        hard = [r for r in self.rules if r.hard and r.predicate(ctx)]
        soft = [r for r in self.rules if not r.hard and r.predicate(ctx)]
        if hard:
            level, decision, ids = "BLOCK", "BLOCK", [r.rule_id for r in hard]
        elif node.chunk_type not in CONTACT_TYPES and not soft:
            level, decision, ids = "R0", "PASS", []
        elif ctx.get("new_block_type", False) or len(soft) >= 2:
            ids = [r.rule_id for r in soft]
            if not self.ask_feasible(robot):
                level, decision = "R2", "DEFER"
            elif self.ask_granted(robot):
                level, decision = "R2", "APPROVED"
            else:
                level, decision = "R2", "NEED_HUMAN"
        else:
            level, decision, ids = "R1", "PASS", [r.rule_id for r in soft]
        self.audit.log(robot, "ethics_review", {
            "node": node.name, "level": level, "decision": decision,
            "soft_rules": ids}, reviewer=f"ethics:{level}")
        return {"level": level, "decision": decision,
                "soft_rules": ids, "hard_rules": [r.rule_id for r in hard]}


# ==================== 4. 集成控制器：规划→护盾→执行→DAgger→审计 ====================


class ILMRCController:
    def __init__(self, robots: Dict[str, Robot], dataset: DemoDataset,
                 target: float = 0.80, deadline: float = 5.0):
        self.robots = robots
        self.dataset = dataset
        self.policy = ShieldedKNNPolicy(dataset)
        self.skill = SkillMatrix(robots, dataset)
        self.audit = TeamAudit(set(robots))
        self.shield = EthicsShield(build_ethics_rules(), self.audit)
        self.target = target
        self.deadline = deadline
        self.nodes = build_task()
        self.plan: Dict[str, Any] = {}

    def plan_team(self) -> Dict[str, Any]:
        self.skill = SkillMatrix(self.robots, self.dataset)
        self.plan = plan_team(self.nodes, self.robots, self.skill,
                              self.target, self.deadline)
        self.audit.log("coordinator", "team_plan", {
            "assignment": {k: list(v) for k, v in
                           self.plan["assignment"].items()},
            "attempts": self.plan["attempts"],
            "team_reliability": round(self.plan["team_reliability"], 4),
            "makespan": self.plan["makespan"],
            "feasible": self.plan["feasible"],
            "evaluated": self.plan["evaluated"]})
        return self.plan

    def preflight(self, node: TaskNode, owner: str) -> Dict[str, Any]:
        review = self.shield.review(node, owner)
        if review["decision"] in ("BLOCK", "NEED_HUMAN", "DEFER"):
            return {"review": review, "il": None, "decision": review["decision"]}
        il = self.policy.predict(node.chunk_type, node.features, owner)
        self.audit.log(owner, "il_gate", {
            "node": node.name, "gate": il["gate"],
            "imitation_action": il.get("raw_action", il["action"]),
            "executed_action": il["action"],
            "disagree": il["disagree"], "ood": il["ood"]})
        return {"review": review, "il": il, "decision": "ACT"}

    def execute_node(self, node: TaskNode, world: List[Dict[str, Any]]
                     ) -> Dict[str, Any]:
        team = self.plan["assignment"][node.name]
        max_attempts = self.plan["attempts"][node.name]
        attempts = 0
        passed = False
        mitigations: List[str] = []
        while attempts < max_attempts:
            attempts += 1
            frame = world[min(attempts - 1, len(world) - 1)]
            if frame.get("success", False):
                passed = True
                break
            mode = frame.get("mode", "unknown")
            mitigations.append(mode)
            # 承袭第4轮 FMEA：换材/重试；此处以软指替代硬指演示
            self.audit.log(team[0], "fmea_mitigation", {
                "node": node.name, "attempt": attempts, "mode": mode,
                "mitigation": "swap_material+retry"})
        self.audit.log(team[0], "node_result", {
            "node": node.name, "team": list(team), "attempts": attempts,
            "passed": passed})
        return {"node": node.name, "team": team, "attempts": attempts,
                "passed": passed, "mitigations": mitigations}

    def dagger_update(self, node: TaskNode, owner: str, il: Dict[str, Any]
                      ) -> Demo:
        """在环纠错：用专家/安全脚本动作标注当前状态，加入共享示范池。"""
        expert_action = self.policy.fallback(node.chunk_type, node.features)
        demo = Demo(owner, node.chunk_type, list(node.features),
                    expert_action, outcome=1, source="dagger")
        self.dataset.add(demo)
        self.audit.log(owner, "dagger_label", {
            "node": node.name, "expert_action": expert_action,
            "state_ood": il["ood"], "state_disagree": il["disagree"]})
        return demo

    def run(self, world_seq: Dict[str, List[Dict[str, Any]]],
            dagger: bool = True) -> List[Dict[str, Any]]:
        self.plan_team()
        results: List[Dict[str, Any]] = []
        for node in self.nodes:
            owner = self.plan["assignment"][node.name][0]
            pre = self.preflight(node, owner)
            if pre["decision"] != "ACT":
                results.append({"node": node.name, "team":
                                list(self.plan["assignment"][node.name]),
                                "decision": pre["decision"], "passed": False,
                                "attempts": 0, "il_gate": None, "mitigations": []})
                continue
            il = pre["il"]
            # 新协同块/不确定动作触发 R2 已由 review 处理；这里若 IL 门控失败则
            # 走安全回退并可选收集 DAgger 纠正示范
            if il["gate"] == "fallback" and dagger:
                self.dagger_update(node, owner, il)
            res = self.execute_node(node, world_seq[node.name])
            res.update({"decision": "ACT", "il_gate": il["gate"],
                        "il_action": il["action"],
                        "review_level": pre["review"]["level"]})
            results.append(res)
        self.audit.log("coordinator", "episode_end", {
            "n_nodes": len(self.nodes),
            "n_passed": sum(1 for r in results if r["passed"])})
        return results


# ==================== 5. 示范生成、训练与端到端演示 ====================


def build_demos(seed: int = 7) -> DemoDataset:
    rng = random.Random(seed)
    ds = DemoDataset()
    # r1 经验丰富；r2 少量示范（体现跨本体迁移价值）
    specs = {
        "r1": {"grasp": 14, "handoff": 10, "place": 8},
        "r2": {"grasp": 5, "handoff": 4, "place": 3},
    }
    success = {"r1": {"grasp": 0.94, "handoff": 0.90, "place": 0.93},
               "r2": {"grasp": 0.84, "handoff": 0.78, "place": 0.86}}
    centers = {"grasp": [0.60, 0.35, 0.75, 0.30],
               "handoff": [0.55, 0.50, 0.85, 0.55],
               "place": [0.65, 0.42, 0.80, 0.48]}
    for rid, counts in specs.items():
        for ctype, n in counts.items():
            for _ in range(n):
                feat = [round(min(1.0, max(0.0, c + rng.gauss(0, 0.08))), 3)
                        for c in centers[ctype]]
                action = "soft_gripper" if feat[0] > 0.5 else "hard_gripper"
                ok = 1 if rng.random() < success[rid][ctype] else 0
                ds.add(Demo(rid, ctype, feat, action, ok))
    return ds


def fmt_pct(x: float) -> str:
    return f"{100 * x:5.1f}%"


def demo() -> None:
    print("=" * 76)
    print("[Demo 1] 跨机器人技能矩阵：自身示范 + 跨本体迁移 vs 仅自身示范")
    ds = build_demos()
    robots = build_robots()
    sm = SkillMatrix(robots, ds)
    for rid in ("r1", "r2"):
        for ct in ("grasp", "handoff", "place"):
            own = sm.estimate(rid, ct, use_transfer=False)
            tr = sm.estimate(rid, ct, use_transfer=True)
            print(f"  {rid} {ct:<8s} 仅自身: r={own[0]:.3f} n_eff={own[1]:4.2f} "
                  f"CI±{own[2]:.3f} | 迁移: r={tr[0]:.3f} n_eff={tr[1]:4.2f} "
                  f"CI±{tr[2]:.3f}")
    print("  结论：r2 样本少，r1 的示范经本体相似度加权迁移后 n_eff 上升、CI 变窄。")

    print()
    print("=" * 76)
    print("[Demo 2] 多机器人任务 DAG 分配 + 联合可靠性预算 + deadline")
    ctrl = ILMRCController(robots, ds, target=0.80, deadline=5.0)
    plan = ctrl.plan_team()
    print(f"  枚举分配数={plan['evaluated']}；最优分配={ {k: list(v) for k, v in plan['assignment'].items()} }")
    print(f"  重试预算 attempts={plan['attempts']}")
    print(f"  联合可靠性={plan['team_reliability']:.4f} ≥ target=0.80；"
          f"log预算={plan['usage']:.4f} ≤ B={plan['budget']:.4f}")
    print(f"  makespan={plan['makespan']:.2f} ≤ deadline=5.00；"
          f"feasible={plan['feasible']}；degraded={plan.get('degraded', False)}")
    single_asg = {n.name: ("r1",) if n.coalition == 1 else ("r1", "r2")
                  for n in ctrl.nodes}
    # 单机顺序执行（协同块由 r1 主导仍需 r2，但无并行收益）
    single_attempts = {n.name: plan["attempts"][n.name] for n in ctrl.nodes}
    ms_single = schedule_makespan(ctrl.nodes, single_asg, single_attempts)
    print(f"  对照：全部单机/串行分配（含协同）makespan≈{ms_single:.2f}，"
          f"并行分配节省={ms_single - plan['makespan']:.2f} 时间单位")

    print()
    print("=" * 76)
    print("[Demo 3] 护盾模仿策略门控 + 伦理三级审查")
    policy = ShieldedKNNPolicy(ds)
    in_dist = [0.62, 0.30, 0.78, 0.32]
    ood = [0.95, 0.95, 0.95, 0.95]
    out1 = policy.predict("grasp", in_dist)
    out2 = policy.predict("handoff", ood)
    print(f"  分布内 grasp: action={out1['action']} disagree={out1['disagree']} "
          f"ood={out1['ood']} gate={out1['gate']}")
    print(f"  分布外 handoff: action={out2['action']} disagree={out2['disagree']} "
          f"ood={out2['ood']} gate={out2['gate']}")
    # 伦理反事实：人体近旁未同意 → 硬拦截
    bad = TaskNode("bad_grasp", "grasp", {"r1"}, 1, 1.0, [], [0.7, 0.3, 0.8, 0.3],
                   {"human_near": True, "consent_confirmed": False,
                    "speed_norm": 0.5})
    r_bad = ctrl.shield.review(bad, "r1")
    r_ok = ctrl.shield.review(ctrl.nodes[2], "r1")
    print(f"  反事实 人体近旁未同意 -> level={r_bad['level']} decision={r_bad['decision']} hard={r_bad['hard_rules']}")
    print(f"  实际 handoff(已同意+新协同块) -> level={r_ok['level']} decision={r_ok['decision']}")

    print()
    print("=" * 76)
    print("[Demo 4] 端到端协作回合 + 失败重试 + DAgger 在环纠错 + 协同审计")
    ds2 = build_demos()
    ctrl2 = ILMRCController(robots, ds2, target=0.80, deadline=5.0)
    world = {
        "fetch_a": [{"success": True}],
        "fetch_b": [{"success": False, "mode": "slip"},
                    {"success": True}],
        "handoff": [{"success": True}],
        "place": [{"success": True}],
    }
    before = ctrl2.policy.predict("handoff", ctrl2.nodes[2].features)
    results = ctrl2.run(world, dagger=True)
    for r in results:
        print(f"  {r['node']:<8s} team={r['team']} 审查={r.get('review_level','-'):<3s} "
              f"决策={r['decision']:<8s} IL门控={str(r.get('il_gate')):<8s} "
              f"尝试={r['attempts']} 缓解={r['mitigations']} passed={r['passed']}")
    after = ctrl2.policy.predict("handoff", ctrl2.nodes[2].features)
    print(f"  DAgger 前后 handoff 预测: ood {before['ood']:.3f}→{after['ood']:.3f}, "
          f"disagree {before['disagree']:.3f}→{after['disagree']:.3f}, "
          f"gate {before['gate']}→{after['gate']}")
    chain_counts = {r: len(c.records)
                    for r, c in ctrl2.audit.chains.items()}
    print(f"  团队通过 {sum(1 for r in results if r['passed'])}/{len(results)}；"
          f"审计事件总数={ctrl2.audit.event_count}；"
          f"各链记录={chain_counts}")
    print(f"  审计链 verify={ctrl2.audit.verify()}")
    ctrl2.audit.tamper("r1", "passed", False)
    print(f"  篡改 r1 本地链后 verify={ctrl2.audit.verify()}")
    print("=" * 76)


if __name__ == "__main__":
    demo()
