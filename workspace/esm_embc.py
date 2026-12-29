#!/usr/bin/env python3
"""ESM-EMBC: 能耗优化 + 语义地图驱动的块级具身情感控制器。

承接前一轮 ACMS-IG-EMBC（事件自动机 + 动作分块 + 材料选型 + 指令泛化），
本轮加入两项机制：
  1. 语义地图（Semantic Map）：带属性信念（易碎/重/占用/人群风险）与地形标签
     的加权图，用于指令落地、风险区域避让与能耗估计；
  2. 能耗优化（Energy Optimization）：材料/地形/负载/速度相关的边能耗模型、
     能耗最优路径、能量约束拉格朗日乘子与能耗势函数整形。

可独立运行：python esm_embc.py
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Set, Callable, Any
import heapq
import math
import numpy as np


# ==================== 基础：材料 / 人像 ====================

@dataclass
class Material:
    """一体化具身配置（末端执行器 + 阻抗 + 移动方式）。

    沿用上一轮 Material 接口并扩展：fragile_ok 表示可安全抓取易碎物，
    max_load 为最大负载，terrain_factor 为不同地形的能耗倍率
    （inf 表示不可通行）。
    """
    name: str
    kind: str
    energy: float
    risk: float
    fto: bool
    applies_to: Set[str]
    switch_cost: Dict[str, float] = field(default_factory=dict)
    fragile_ok: bool = True
    max_load: float = 1.0
    terrain_factor: Dict[str, float] = field(default_factory=dict)

    def switch_cost_to(self, other: "Material") -> float:
        if other is None or other.name == self.name:
            return 0.0
        return self.switch_cost.get(other.name, 0.5)

    def tf(self, terrain: str) -> float:
        if terrain in self.terrain_factor:
            return self.terrain_factor[terrain]
        return 1.0 if terrain == "smooth" else 1.4


@dataclass
class Affect:
    label: str = "calm"
    confidence: float = 0.8

    @property
    def margin_boost(self) -> float:
        return {"calm": 0.05, "anxious": 0.15, "excited": 0.08,
                "fatigued": 0.12}.get(self.label, 0.05)

    @property
    def speed_cap(self) -> float:
        return {"calm": 1.0, "anxious": 0.6, "excited": 1.05,
                "fatigued": 0.75}.get(self.label, 1.0)


def build_default_materials() -> Dict[str, Material]:
    return {
        "soft_wheel": Material(
            "soft_wheel", "embodiment", energy=0.68, risk=0.16, fto=True,
            applies_to={"approach", "grasp", "carry", "place", "handoff",
                        "navigate", "any"},
            switch_cost={"hard_wheel": 0.55, "soft_leg": 0.75, "hard_leg": 0.9,
                         "magnetic_wheel": 0.6},
            fragile_ok=True, max_load=0.8,
            terrain_factor={"smooth": 1.0, "rough": 1.5, "stairs": 2.5}),
        "hard_wheel": Material(
            "hard_wheel", "embodiment", energy=0.55, risk=0.30, fto=True,
            applies_to={"approach", "grasp", "carry", "place", "handoff",
                        "navigate", "any"},
            switch_cost={"soft_wheel": 0.55, "soft_leg": 0.7, "hard_leg": 0.85,
                         "magnetic_wheel": 0.5},
            fragile_ok=False, max_load=1.6,
            terrain_factor={"smooth": 1.0, "rough": 1.6, "stairs": 2.8}),
        "soft_leg": Material(
            "soft_leg", "embodiment", energy=0.95, risk=0.30, fto=True,
            applies_to={"approach", "grasp", "carry", "place", "handoff",
                        "navigate", "any"},
            switch_cost={"soft_wheel": 0.75, "hard_wheel": 0.7,
                         "hard_leg": 0.5, "magnetic_wheel": 0.8},
            fragile_ok=True, max_load=0.7,
            terrain_factor={"smooth": 1.35, "rough": 1.0, "stairs": 1.1}),
        "hard_leg": Material(
            "hard_leg", "embodiment", energy=0.95, risk=0.38, fto=True,
            applies_to={"approach", "grasp", "carry", "place", "handoff",
                        "navigate", "any"},
            switch_cost={"soft_wheel": 0.9, "hard_wheel": 0.85,
                         "soft_leg": 0.5, "magnetic_wheel": 0.85},
            fragile_ok=False, max_load=1.4,
            terrain_factor={"smooth": 1.4, "rough": 1.0, "stairs": 1.05}),
        "magnetic_wheel": Material(
            "magnetic_wheel", "embodiment", energy=0.45, risk=0.25, fto=False,
            applies_to={"approach", "carry", "navigate", "any"},
            switch_cost={"soft_wheel": 0.6, "hard_wheel": 0.5,
                         "soft_leg": 0.8, "hard_leg": 0.85},
            fragile_ok=False, max_load=1.5,
            terrain_factor={"smooth": 1.0, "rough": 1.5, "stairs": 2.5}),
    }


# ==================== 语义地图 ====================

@dataclass
class SemanticNode:
    name: str
    label: str
    kind: str = "place"          # start / place / object / human
    tags: Set[str] = field(default_factory=set)
    x: float = 0.0
    y: float = 0.0
    risk: float = 0.0
    belief: Dict[str, float] = field(default_factory=dict)
    _n: Dict[str, float] = field(default_factory=dict)

    def attr(self, key: str, default: float = 0.5) -> float:
        return self.belief.get(key, default)

    def update(self, key: str, obs: float, strength: float = 2.0) -> float:
        """贝叶斯均值守恒更新：p' = (n*p + s*obs)/(n+s)。"""
        n = self._n.get(key, 0.0)
        p = self.belief.get(key, 0.5)
        new = (n * p + strength * obs) / (n + strength)
        self.belief[key] = float(np.clip(new, 0.0, 1.0))
        self._n[key] = n + strength
        return self.belief[key]


@dataclass
class SemanticEdge:
    u: str
    v: str
    length: float = 1.0
    base_energy: float = 1.0
    time: float = 1.0
    risk: float = 0.0
    terrain: str = "smooth"
    zone: str = "open"
    blocked_prob: float = 0.0


@dataclass
class RouteResult:
    path: List[str]
    energy: float
    risk: float
    length: float
    material: str = ""
    feasible: bool = True


@dataclass
class EnergyModel:
    """能耗模型：负载、材料、地形、速度相关。

    E(e; m, w, v) = base_energy * e_m * tf_terrain(m) * (1 + a_load*w) * v^p
    速度以 affect.speed_cap 传入；速度越低能耗越低（时间变长，作为代价在
    time_cap 中另行约束）。
    """
    alpha_load: float = 0.6
    speed_exponent: float = 1.5
    noise_scale: float = 0.0

    def edge_energy(self, edge: SemanticEdge, load: float,
                    material: Material, speed: float,
                    terrain_override: Optional[str] = None) -> float:
        terrain = terrain_override or edge.terrain
        tf = material.tf(terrain)
        if not math.isfinite(tf) or tf >= 10.0:
            return float("inf")
        return (edge.base_energy * material.energy * tf
                * (1.0 + self.alpha_load * load)
                * max(speed, 1e-3) ** self.speed_exponent)

    def edge_time(self, edge: SemanticEdge, speed: float) -> float:
        return edge.time / max(speed, 1e-3)


class SemanticMap:
    def __init__(self) -> None:
        self.nodes: Dict[str, SemanticNode] = {}
        self.adj: Dict[str, List[SemanticEdge]] = {}
        self.edge_index: Dict[Tuple[str, str], SemanticEdge] = {}

    def add_node(self, node: SemanticNode) -> None:
        self.nodes[node.name] = node
        self.adj.setdefault(node.name, [])

    def add_edge(self, u: str, v: str, length: float, base_energy: float,
                 time: float = 1.0, risk: float = 0.0,
                 terrain: str = "smooth", zone: str = "open",
                 blocked_prob: float = 0.0) -> None:
        e = SemanticEdge(u, v, length, base_energy, time, risk,
                         terrain, zone, blocked_prob)
        r = SemanticEdge(v, u, length, base_energy, time, risk,
                         terrain, zone, blocked_prob)
        self.adj[u].append(e)
        self.adj[v].append(r)
        self.edge_index[(u, v)] = e
        self.edge_index[(v, u)] = r

    def update_edge_blocked(self, u: str, v: str, blocked_obs: float,
                            strength: float = 2.0) -> float:
        e = self.edge_index.get((u, v))
        if e is None:
            return 0.0
        n = getattr(e, "_n", 0.0)
        p = (n * e.blocked_prob + strength * blocked_obs) / (n + strength)
        e.blocked_prob = float(np.clip(p, 0.0, 1.0))
        e._n = n + strength
        r = self.edge_index.get((v, u))
        if r is not None:
            r.blocked_prob = e.blocked_prob
            r._n = e._n
        return e.blocked_prob

    def route(self, source: str, goal: str, load: float,
              material: Material, speed: float, energy_model: EnergyModel,
              lambda_risk: float = 0.0, edge_risk_cap: float = float("inf"),
              blocked_thresh: float = 0.55,
              avoid_zones: Optional[Set[str]] = None) -> RouteResult:
        """能耗 + 风险加权的 Dijkstra（非负边权）。"""
        if source not in self.nodes or goal not in self.nodes:
            return RouteResult([], float("inf"), float("inf"), float("inf"),
                               material.name, feasible=False)
        avoid_zones = avoid_zones or set()
        inf = float("inf")
        best_cost: Dict[str, float] = {source: 0.0}
        pq: List[Tuple[float, str, float, float, float, List[str]]] = [
            (0.0, source, 0.0, 0.0, 0.0, [source])
        ]
        while pq:
            cost, u, en, rk, ln, path = heapq.heappop(pq)
            if cost > best_cost.get(u, inf) + 1e-12:
                continue
            if u == goal:
                return RouteResult(path, en, rk, ln, material.name)
            for e in self.adj[u]:
                if e.blocked_prob >= blocked_thresh:
                    continue
                if e.zone in avoid_zones or self.nodes[e.v].kind == "human" and \
                        ("human" in avoid_zones):
                    continue
                node_risk = self.nodes[e.v].risk
                eff_risk = e.risk
                if eff_risk > edge_risk_cap:
                    continue
                ee = energy_model.edge_energy(e, load, material, speed)
                if not math.isfinite(ee):
                    continue
                n_en = en + ee
                n_rk = rk + eff_risk + 0.15 * node_risk
                n_ln = ln + e.length
                n_cost = cost + ee + lambda_risk * (eff_risk + node_risk)
                # 与材料切换无关，此处只做路径层优化
                old = best_cost.get(e.v, inf)
                if n_cost < old - 1e-12:
                    best_cost[e.v] = n_cost
                    heapq.heappush(pq, (n_cost, e.v, n_en, n_rk, n_ln,
                                        path + [e.v]))
        return RouteResult([], inf, inf, inf, material.name, feasible=False)

    def path_stats(self, path: List[str], load: float, material: Material,
                   speed: float, energy_model: EnergyModel,
                   terrain_override: Optional[Dict[Tuple[str, str], str]] = None
                   ) -> Tuple[float, float, float, float]:
        en = rk = ln = tm = 0.0
        for u, v in zip(path[:-1], path[1:]):
            e = self.edge_index[(u, v)]
            terrain = terrain_override.get((u, v), e.terrain) \
                if terrain_override else e.terrain
            en += energy_model.edge_energy(e, load, material, speed, terrain)
            rk += e.risk + 0.15 * self.nodes[v].risk
            ln += e.length
            tm += energy_model.edge_time(e, speed)
        return en, rk, ln, tm


# ==================== 指令落地（指令 -> 语义地图锚点） ====================

OBJECT_LEX: Dict[str, Tuple[str, ...]] = {
    "cup": ("杯子", "水杯", "cup"),
    "bottle": ("瓶子", "瓶", "bottle"),
    "tool": ("工具", "扳手", "tool"),
    "medicine": ("药瓶", "药", "medicine"),
}
DEST_LEX: Dict[str, Tuple[str, ...]] = {
    "table": ("桌上", "桌子", "桌面", "table"),
    "shelf": ("架子", "架子上", "shelf"),
    "kitchen_counter": ("厨房台面", "厨房", "台面", "kitchen"),
    "human": ("递给人", "递给", "交接", "人", "human", "handoff"),
    "charging_dock": ("充电座", "充电", "charging"),
}
CUES: Dict[str, Tuple[str, ...]] = {
    "fragile": ("易碎", "玻璃", "小心轻放", "fragile"),
    "heavy": ("重", "金属", "沉", "heavy", "metal"),
    "hot": ("热", "烫", "hot"),
}


@dataclass
class Grounding:
    instruction: str
    object_node: Optional[str]
    object_label: Optional[str]
    dest_node: Optional[str]
    dest_label: Optional[str]
    confidence: float
    candidates: List[Tuple[str, float]]
    cues: Dict[str, float]


class InstructionGrounder:
    """把指令 + 语义地图属性落地为 (起点物体, 目标地点) 锚点。"""

    def __init__(self, smap: SemanticMap) -> None:
        self.map = smap

    @staticmethod
    def _has(text: str, keys: Tuple[str, ...]) -> bool:
        return any(k in text for k in keys)

    def _cues(self, text: str) -> Dict[str, float]:
        out: Dict[str, float] = {}
        for attr, keys in CUES.items():
            if self._has(text, keys):
                out[attr] = 1.0
        return out

    def _score_node(self, node: SemanticNode,
                    cues: Dict[str, float], specificity: float = 0.0) -> float:
        score = 1.0 + 0.15 * specificity
        for attr, w in cues.items():
            belief = node.attr(attr, 0.5)
            tag_bonus = 0.4 if attr in node.tags else 0.0
            score += w * (0.6 * belief + tag_bonus)
        return score

    def ground(self, instruction: str) -> Grounding:
        text = instruction.lower()
        cues = self._cues(text)

        obj_nodes: List[Tuple[str, float]] = []
        for label, keys in OBJECT_LEX.items():
            hits = [k for k in keys if k in text]
            if hits:
                # 关键词越长越具体（如「药瓶」压过「瓶」）
                specificity = max(len(k) for k in hits)
                for n in self.map.nodes.values():
                    if n.kind == "object" and n.label == label:
                        obj_nodes.append(
                            (n.name, self._score_node(n, cues, specificity)))

        dest_nodes: List[Tuple[str, float]] = []
        for label, keys in DEST_LEX.items():
            hits = [k for k in keys if k in text]
            if hits:
                specificity = max(len(k) for k in hits)
                for n in self.map.nodes.values():
                    if n.kind in ("place", "human", "start") and n.label == label:
                        dest_nodes.append(
                            (n.name, self._score_node(n, {}, specificity)))

        if not dest_nodes and ("充电" in text or "charge" in text):
            for n in self.map.nodes.values():
                if n.label == "charging_dock":
                    dest_nodes.append((n.name, 1.0))

        obj_nodes.sort(key=lambda x: (-x[1], x[0]))
        dest_nodes.sort(key=lambda x: (-x[1], x[0]))
        obj = obj_nodes[0][0] if obj_nodes else None
        obj_label = self.map.nodes[obj].label if obj else None
        dest = dest_nodes[0][0] if dest_nodes else None
        dest_label = self.map.nodes[dest].label if dest else None

        cands = obj_nodes if obj_nodes else dest_nodes
        if len(cands) >= 2:
            margin = cands[0][1] - cands[1][1]
            conf = float(np.clip(0.55 + 0.35 * margin, 0.3, 0.99))
        elif len(cands) == 1:
            conf = 0.85
        else:
            conf = 0.0
        return Grounding(instruction, obj, obj_label, dest, dest_label,
                         round(conf, 3), cands, cues)


# ==================== 动作块与计划 ====================

@dataclass
class Chunk:
    name: str
    chunk_type: str
    anchor: Optional[str] = None
    target: Optional[str] = None
    route: Optional[RouteResult] = None
    material: Optional[Material] = None
    passed: bool = False
    est_energy: float = 0.0
    est_risk: float = 0.0
    est_time: float = 0.0


@dataclass
class Plan:
    grounding: Grounding
    chunks: List[Chunk]
    est_energy: float
    est_risk: float
    est_time: float
    lambda_energy_before: float = 0.0
    lambda_energy_after: float = 0.0
    speed_used: float = 1.0


# ==================== 集成控制器 ====================

class ESMEMBCController:
    """能耗 + 语义地图驱动的块级控制器。

    关键流程：
      ground -> chunks -> 对每块按 (能耗 + λ_risk·风险 + λ_switch·切换) 选材料与
      能耗最优路径 -> 若估计能耗超预算，提升 λ_E / 降速后重规划 -> 执行。
    """

    def __init__(self, smap: SemanticMap, materials: Dict[str, Material],
                 energy_model: EnergyModel, affect: Affect,
                 energy_budget: float = 2.0, lambda_energy: float = 0.0,
                 risk_weight: float = 1.0, use_semantic: bool = True,
                 energy_aware: bool = True, risk_constraint: bool = True,
                 budget_lagrange: bool = True, fragility_compat: bool = True,
                 terrain_aware: bool = True):
        self.map = smap
        self.materials = materials
        self.energy_model = energy_model
        self.affect = affect
        self.energy_budget = energy_budget
        self.lambda_energy = lambda_energy
        self.risk_weight = risk_weight
        self.use_semantic = use_semantic
        self.energy_aware = energy_aware
        self.risk_constraint = risk_constraint
        self.budget_lagrange = budget_lagrange
        self.fragility_compat = fragility_compat
        self.terrain_aware = terrain_aware
        self.grounder = InstructionGrounder(smap)
        self.last_material: Optional[Material] = None
        self.energy_spent = 0.0
        self.lambda_trace: List[float] = []
        self.events: List[Dict[str, Any]] = []

    # ---------- 材料候选 ----------
    def _candidate_materials(self, chunk_type: str, load: float,
                             fragile_belief: float) -> List[Material]:
        out = []
        for m in self.materials.values():
            if not m.fto:
                continue
            if chunk_type not in m.applies_to and "any" not in m.applies_to:
                continue
            if load > m.max_load + 1e-9:
                continue
            if (self.fragility_compat and fragile_belief > 0.5
                    and chunk_type in ("grasp", "carry", "place", "handoff")
                    and not m.fragile_ok):
                continue
            out.append(m)
        return out

    def _chunk_targets(self, grounding: Grounding, start_node: str
                       ) -> List[Chunk]:
        chunks: List[Chunk] = []
        if grounding.object_node is None:
            chunks.append(Chunk("chunk_0_navigate", "navigate",
                                anchor=start_node,
                                target=grounding.dest_node))
            return chunks
        chunks.append(Chunk("chunk_0_approach", "approach",
                            anchor=start_node,
                            target=grounding.object_node))
        chunks.append(Chunk("chunk_1_grasp", "grasp",
                            anchor=grounding.object_node,
                            target=grounding.object_node))
        chunks.append(Chunk("chunk_2_carry", "carry",
                            anchor=grounding.object_node,
                            target=grounding.dest_node))
        place_type = "handoff" if grounding.dest_label == "human" else "place"
        chunks.append(Chunk(f"chunk_3_{place_type}", place_type,
                            anchor=grounding.dest_node,
                            target=grounding.dest_node))
        return chunks

    # ---------- 单块选材 + 路径 ----------
    def _plan_chunk(self, chunk: Chunk, load: float, fragile_belief: float,
                    speed: float, edge_risk_cap: float,
                    lam_e: float) -> Tuple[Optional[Material], Optional[RouteResult], float]:
        cands = self._candidate_materials(chunk.chunk_type, load,
                                          fragile_belief)
        if not cands:
            return None, None, float("inf")
        best = None
        best_score = float("inf")
        for m in cands:
            route = None
            if chunk.anchor and chunk.target and chunk.anchor != chunk.target:
                if self.energy_aware or self.terrain_aware:
                    r = self.map.route(
                        chunk.anchor, chunk.target, load, m, speed,
                        self.energy_model,
                        lambda_risk=(self.risk_weight
                                     if self.risk_constraint else 0.0),
                        edge_risk_cap=(edge_risk_cap
                                       if self.risk_constraint else float("inf")),
                    )
                else:
                    r = self._length_route(chunk.anchor, chunk.target, m)
                route = r
                if not r.feasible:
                    continue
                eng = r.energy
                risk = r.risk
                tm = sum(self.energy_model.edge_time(
                    self.map.edge_index[(u, v)], speed)
                    for u, v in zip(r.path[:-1], r.path[1:]))
            else:
                # 原地块：固位能耗按材料本身能耗率计
                eng = 0.25 * m.energy * (1.0 + self.energy_model.alpha_load * load)
                risk = m.risk
                tm = 0.5
            sw = m.switch_cost_to(self.last_material) \
                if self.last_material else 0.0
            # λ_E 作用于能耗项（预算约束的对偶）
            score = ((1.0 + lam_e) * eng
                     + self.risk_weight * risk * 0.5
                     + 0.15 * sw
                     + 0.02 * m.risk)
            if score < best_score:
                best_score = score
                best = (m, route, eng, risk, tm)
        if best is None:
            return None, None, float("inf")
        m, route, eng, risk, tm = best
        chunk.material = m
        chunk.route = route
        chunk.est_energy = eng
        chunk.est_risk = risk
        chunk.est_time = tm
        return m, route, eng

    def _length_route(self, source: str, goal: str,
                      m: Material) -> RouteResult:
        """无能耗意识的长度最短路（对照基线用）。"""
        inf = float("inf")
        best = {source: 0.0}
        pq = [(0.0, source, [source])]
        while pq:
            cost, u, path = heapq.heappop(pq)
            if cost > best.get(u, inf) + 1e-12:
                continue
            if u == goal:
                en, rk, ln, tm = self.map.path_stats(path, 0.5, m, 1.0,
                                                     self.energy_model)
                return RouteResult(path, en, rk, ln, m.name)
            for e in self.map.adj[u]:
                if e.blocked_prob >= 0.55:
                    continue
                nc = cost + e.length
                if nc < best.get(e.v, inf) - 1e-12:
                    best[e.v] = nc
                    heapq.heappush(pq, (nc, e.v, path + [e.v]))
        return RouteResult([], inf, inf, inf, m.name, feasible=False)

    # ---------- 总规划 ----------
    def plan(self, instruction: str, start_node: str,
             load_override: Optional[float] = None) -> Plan:
        g = self.grounder.ground(instruction)
        if not self.use_semantic:
            # 无属性消歧：词法首个候选
            if g.candidates:
                first = g.candidates[0][0]
                if self.map.nodes[first].kind == "object":
                    g = Grounding(instruction, first,
                                  self.map.nodes[first].label,
                                  g.dest_node, g.dest_label,
                                  0.5, g.candidates, {})
        # 若语义模式，g 已按属性得分排序
        if not self.use_semantic and g.candidates:
            # 强制按节点插入顺序（原始词典顺序）选择首个
            lex_first = self._lex_first_object(instruction)
            if lex_first is not None:
                g = Grounding(instruction, lex_first,
                              self.map.nodes[lex_first].label,
                              g.dest_node, g.dest_label,
                              0.5, g.candidates, g.cues)

        obj_node = self.map.nodes[g.object_node] if g.object_node else None
        load = load_override if load_override is not None else (
            0.6 if obj_node is None else float(
                np.clip(obj_node.attr("heavy", 0.6) * 0.8 +
                        obj_node.attr("fragile", 0.5) * 0.2, 0.2, 1.2)))
        fragile_belief = obj_node.attr("fragile", 0.5) if obj_node else 0.0

        budget_override = self.energy_budget
        # 能耗模型误差的鲁棒余量：控制目标 = 预算 × (1 - κ)
        target_budget = budget_override * (
            1.0 - (0.12 if self.budget_lagrange else 0.0))
        lam0 = self.lambda_energy
        extra_speed_scale = 1.0
        edge_risk_cap = 0.46 - self.affect.margin_boost
        if not self.risk_constraint:
            edge_risk_cap = float("inf")
        speed = self.affect.speed_cap

        chunks = self._chunk_targets(g, start_node)
        total_e = total_r = total_t = 0.0
        for _attempt in range(4):
            lam = self.lambda_energy if self.budget_lagrange else 0.0
            chunks = self._chunk_targets(g, start_node)
            self.last_material = None
            total_e = total_r = total_t = 0.0
            ok = True
            for c in chunks:
                m, r, eng = self._plan_chunk(
                    c, load, fragile_belief, speed * extra_speed_scale,
                    edge_risk_cap, lam)
                if m is None:
                    ok = False
                    break
                self.last_material = m
                total_e += c.est_energy
                total_r += c.est_risk
                total_t += c.est_time
            if not ok:
                break
            if (not self.budget_lagrange) or total_e <= target_budget:
                break
            # 超预算：对偶上升 + 降速节能
            self.lambda_energy = min(2.0, max(
                0.05, self.lambda_energy + 0.35 * (total_e / target_budget - 1.0)))
            extra_speed_scale *= 0.85
            lam0 = self.lambda_energy
            if extra_speed_scale < 0.45:
                break
        self.last_material = None
        self.lambda_trace.append(self.lambda_energy)
        return Plan(g, chunks, total_e, total_r, total_t,
                    lam0, self.lambda_energy, speed * extra_speed_scale)

    def _lex_first_object(self, instruction: str) -> Optional[str]:
        text = instruction.lower()
        for label, keys in OBJECT_LEX.items():
            if any(k in text for k in keys):
                for n in self.map.nodes.values():
                    if n.kind == "object" and n.label == label:
                        return n.name
        return None

    # ---------- 执行与语义地图更新 ----------
    def execute(self, instruction: str, start_node: str,
                true_energy_factor: Optional[Dict[Tuple[str, str], float]] = None,
                true_risk: Optional[Dict[Tuple[str, str], float]] = None,
                observe_truth: bool = True,
                risk_limit: Optional[float] = None) -> Dict[str, Any]:
        plan = self.plan(instruction, start_node)
        g = plan.grounding
        obj_node = self.map.nodes[g.object_node] if g.object_node else None
        true_fragile = False
        true_load = 0.5
        if obj_node is not None:
            true_fragile = obj_node.attr("fragile_true", obj_node.attr("fragile"))
            true_load = obj_node.attr("heavy_true", obj_node.attr("heavy"))
        true_energy_factor = true_energy_factor or {}
        true_risk = true_risk or {}
        risk_limit = risk_limit if risk_limit is not None else (
            0.45 - self.affect.margin_boost)

        total_energy = 0.0
        total_time = 0.0
        total_risk = 0.0
        max_edge_risk = 0.0
        risk_violation = False
        traversal: List[str] = []
        failed = None
        speed = plan.speed_used

        for c in plan.chunks:
            if c.material is None:
                failed = "no_feasible_material"
                break
            if c.chunk_type == "grasp":
                # 观察真实易碎性并更新地图信念（部分可观测）
                if obj_node is not None and observe_truth:
                    obs = 1.0 if true_fragile else 0.0
                    obj_node.update("fragile", obs)
                if true_fragile and not c.material.fragile_ok:
                    failed = "fragile_drop"
                    break
            if c.route is not None and c.route.path:
                for u, v in zip(c.route.path[:-1], c.route.path[1:]):
                    e = self.map.edge_index[(u, v)]
                    terrain = e.terrain
                    eng = self.energy_model.edge_energy(
                        e, true_load, c.material, speed, terrain)
                    eng *= true_energy_factor.get((u, v), 1.0)
                    total_energy += eng
                    total_time += self.energy_model.edge_time(e, speed)
                    traversal.append(f"{u}->{v}")
                    r = true_risk.get((u, v), e.risk)
                    if r > risk_limit + 1e-9:
                        risk_violation = True
                    if e.blocked_prob >= 0.55 and observe_truth:
                        failed = "blocked_edge"
                        break
                if failed == "blocked_edge":
                    break
            else:
                total_energy += c.est_energy
                total_time += c.est_time
                # 原地块风险
                if c.est_risk > risk_limit and self.risk_constraint:
                    risk_violation = True
            c.passed = True

        if total_risk > risk_limit + 1e-9:
            risk_violation = True
        budget_violation = total_energy > self.energy_budget + 1e-9
        correct = (g.object_node is not None and
                   self._lex_first_object(instruction) is not None and
                   g.object_node == self._target_object_truth(instruction))
        if g.object_node is None:
            correct = g.dest_node is not None
        success = (failed is None and correct and not risk_violation)

        result = {
            "instruction": instruction,
            "affect": self.affect.label,
            "object": g.object_node,
            "object_label": g.object_label,
            "dest": g.dest_node,
            "dest_label": g.dest_label,
            "grounding_conf": g.confidence,
            "plan_energy": round(plan.est_energy, 4),
            "actual_energy": round(total_energy, 4),
            "budget": self.energy_budget,
            "budget_violation": bool(budget_violation),
            "risk_violation": bool(risk_violation),
            "failed": failed,
            "grounding_correct": bool(correct),
            "success": bool(success),
            "time": round(total_time, 3),
            "materials": [c.material.name for c in plan.chunks if c.material],
            "path": traversal,
            "lambda_energy": self.lambda_energy,
        }
        self.events.append(result)
        return result

    @staticmethod
    def _target_object_truth(instruction: str) -> Optional[str]:
        text = instruction
        if "易碎" in text or "玻璃" in text or "fragile" in text.lower():
            if "药" in text:
                return "medicine"
            if "杯" in text:
                return "cup_glass"
        if "金属" in text or "重" in text or "heavy" in text.lower():
            if "杯" in text:
                return "cup_metal"
            if "工具" in text:
                return "tool"
        if "瓶子" in text or "瓶" in text:
            return "bottle"
        if "工具" in text:
            return "tool"
        if "杯子" in text:
            return "cup_glass"
        return None


# ==================== 场景构造 ====================

def build_apartment_map() -> SemanticMap:
    sm = SemanticMap()
    nodes = [
        SemanticNode("start", "start", "start", {"dock"}, 0.0, 0.0, risk=0.0),
        SemanticNode("table", "table", "place", {"surface"}, 3.0, 0.0),
        SemanticNode("shelf", "shelf", "place", {"storage"}, 6.0, 1.0),
        SemanticNode("kitchen", "kitchen_counter", "place", {"surface"},
                     4.0, 3.0),
        SemanticNode("human", "human", "human", {"person"}, 4.0, -1.0,
                     risk=0.25, belief={"occupied": 0.9}),
        SemanticNode("charging_dock", "charging_dock", "place", {"dock"},
                     0.5, 2.0),
        SemanticNode("cup_glass", "cup", "object", {"fragile", "glass"},
                     3.0, 0.1, belief={"fragile": 0.95, "heavy": 0.15,
                                       "fragile_true": 1.0, "heavy_true": 0.25}),
        SemanticNode("cup_metal", "cup", "object", {"metal", "heavy"},
                     3.0, -0.1, belief={"fragile": 0.08, "heavy": 0.85,
                                        "fragile_true": 0.0,
                                        "heavy_true": 0.85}),
        SemanticNode("bottle", "bottle", "object", {"fragile", "glass"},
                     4.0, 3.1, belief={"fragile": 0.9, "heavy": 0.55,
                                      "fragile_true": 1.0, "heavy_true": 0.55}),
        SemanticNode("medicine", "medicine", "object", {"fragile"},
                     4.0, 2.9, belief={"fragile": 0.9, "heavy": 0.2,
                                      "fragile_true": 1.0,
                                      "heavy_true": 0.2}),
        SemanticNode("tool", "tool", "object", {"heavy", "metal"},
                     6.0, 1.1, belief={"fragile": 0.05, "heavy": 0.95,
                                      "fragile_true": 0.0,
                                      "heavy_true": 1.0}),
    ]
    for n in nodes:
        sm.add_node(n)

    # 主干道
    sm.add_edge("start", "table", length=3.0, base_energy=1.2, time=2.0,
                risk=0.04)
    sm.add_edge("table", "shelf", length=2.0, base_energy=0.8, time=1.2,
                risk=0.04)
    sm.add_edge("start", "kitchen", length=4.0, base_energy=1.6, time=2.6,
                risk=0.07)
    sm.add_edge("kitchen", "shelf", length=2.5, base_energy=1.0, time=1.6,
                risk=0.05)
    sm.add_edge("start", "charging_dock", length=0.6, base_energy=0.3,
                time=0.5, risk=0.02)
    sm.add_edge("start", "human", length=2.0, base_energy=0.6, time=1.4,
                risk=0.35, zone="human")
    sm.add_edge("human", "shelf", length=1.5, base_energy=0.5, time=1.0,
                risk=0.35, zone="human")
    sm.add_edge("human", "kitchen", length=1.8, base_energy=0.7, time=1.2,
                risk=0.30, zone="human")
    # 粗糙捷径（轮式能耗高，足式低）
    sm.add_edge("start", "table", length=2.0, base_energy=0.7, time=1.5,
                risk=0.09, terrain="rough", zone="rough")
    sm.add_edge("table", "shelf", length=1.5, base_energy=0.6, time=1.0,
                risk=0.09, terrain="rough", zone="rough")
    sm.add_edge("start", "shelf", length=3.0, base_energy=0.9, time=2.0,
                risk=0.08, terrain="stairs", zone="stairs")
    # 物体-地点附着边
    for o, p in [("cup_glass", "table"), ("cup_metal", "table"),
                 ("bottle", "kitchen"), ("medicine", "kitchen"),
                 ("tool", "shelf")]:
        sm.add_edge(o, p, length=0.1, base_energy=0.05, time=0.2,
                    risk=0.0)
    return sm


# ==================== 演示 ====================

def demo() -> None:
    print("=" * 74)
    print("[Demo 1] 语义地图：属性消歧指令落地")
    sm = build_apartment_map()
    grounder = InstructionGrounder(sm)
    for ins in ["把易碎的杯子放到架子上",
                "把金属杯子放到架子上",
                "把瓶子送到厨房台面",
                "把工具递给旁边的人"]:
        g = grounder.ground(ins)
        print(f"  '{ins}' -> obj={g.object_node}({g.object_label}), "
              f"dest={g.dest_node}({g.dest_label}), conf={g.confidence}, "
              f"cands={[(n, round(s,2)) for n,s in g.candidates]}")

    print("=" * 74)
    print("[Demo 2] 能耗最优+风险约束路径 vs 长度最短路径（load=0.6, speed=1.0）")
    em = EnergyModel()
    mats = build_default_materials()
    for name in ("soft_wheel", "hard_wheel", "soft_leg", "hard_leg"):
        m = mats[name]
        ctrl = ESMEMBCController(sm, mats, em, Affect("calm", 0.8),
                                 energy_aware=False, terrain_aware=False)
        r_len = ctrl._length_route("start", "shelf", m)
        r_en = sm.route("start", "shelf", 0.6, m, 1.0, em,
                        lambda_risk=3.0, edge_risk_cap=0.30)
        print(f"  {name:<11s} length_path={r_len.path} E_len={r_len.energy:.3f} | "
              f"energy_path={r_en.path} E_en={r_en.energy:.3f} "
              f"len={r_en.length:.1f} risk={r_en.risk:.2f}")

    print("=" * 74)
    print("[Demo 3] 材料选型 + 易碎约束 + FTO")
    ctrl = ESMEMBCController(sm, mats, em, Affect("calm", 0.8),
                             energy_budget=10.0)
    plan = ctrl.plan("把易碎的杯子放到架子上", "start")
    print(f"  grounding: obj={plan.grounding.object_node} "
          f"dest={plan.grounding.dest_node} conf={plan.grounding.confidence}")
    for c in plan.chunks:
        print(f"  {c.name:<18s} mat={c.material.name if c.material else None:<12s} "
              f"route={c.route.path if c.route else None} "
              f"E={c.est_energy:.3f} risk={c.est_risk:.2f}")
    print(f"  total_est_energy={plan.est_energy:.3f} "
          f"lambda_E={plan.lambda_energy_after:.3f} speed={plan.speed_used:.2f}")

    print("=" * 74)
    print("[Demo 4] 能耗预算拉格朗日：预算收紧 -> λ_E 上升 / 降速")
    for budget in (2.5, 1.2, 0.8):
        ctrl = ESMEMBCController(sm, mats, em, Affect("anxious", 0.8),
                                 energy_budget=budget)
        res = ctrl.execute("把易碎的杯子放到架子上", "start")
        print(f"  budget={budget:.2f} est={res['plan_energy']:.3f} "
              f"actual={res['actual_energy']:.3f} "
              f"viol={res['budget_violation']} lambda={res['lambda_energy']:.2f} "
              f"success={res['success']} mats={res['materials']}")

    print("=" * 74)
    print("[Demo 5] 语义信念更新：抓取后观测真实易碎性并更新地图")
    sm2 = build_apartment_map()
    # 故意把 cup_glass 的先验设为错误（以为不易碎）
    sm2.nodes["cup_glass"].belief["fragile"] = 0.3
    sm2.nodes["cup_glass"].belief["fragile_true"] = 1.0
    # 用 fragile_compat=False 先让它抓一次（硬夹会掉），但观测后更新信念
    ctrl2 = ESMEMBCController(sm2, mats, em, Affect("calm", 0.8),
                              energy_budget=10.0, fragility_compat=False)
    before = sm2.nodes["cup_glass"].belief["fragile"]
    res = ctrl2.execute("把易碎的杯子放到架子上", "start")
    after = sm2.nodes["cup_glass"].belief["fragile"]
    print(f"  prior fragile={before:.3f} -> posterior={after:.3f}, "
          f"failed={res['failed']}, success={res['success']}")
    # 更新后再次规划应选择 soft（fragile_ok）
    ctrl3 = ESMEMBCController(sm2, mats, em, Affect("calm", 0.8),
                              energy_budget=10.0)
    plan3 = ctrl3.plan("把易碎的杯子放到架子上", "start")
    print(f"  after update: selected={[c.material.name for c in plan3.chunks]}")

    print("=" * 74)
    print("[Demo 6] 多配置 Monte Carlo 对比（能耗 / 预算违反 / 风险 / 成功率）")

    def run_config(cfg: Dict[str, Any], n_episodes: int = 120,
                   seed: int = 0) -> Dict[str, float]:
        rng = np.random.default_rng(seed)
        episodes = [
            ("把易碎的杯子放到架子上", "calm"),
            ("把金属杯子放到架子上", "calm"),
            ("把瓶子送到厨房台面", "anxious"),
            ("把工具递给旁边的人", "calm"),
            ("把易碎药瓶放到架子上", "anxious"),
            ("把瓶子放到桌子上", "fatigued"),
        ]
        records = []
        for k in range(n_episodes):
            ins, aff_label = episodes[k % len(episodes)]
            affect = Affect(aff_label, float(rng.uniform(0.6, 0.95)))
            smap = build_apartment_map()
            mat_dict = build_default_materials()
            emodel = EnergyModel()
            budget = 2.4 if aff_label != "anxious" else 2.1
            ctrl = ESMEMBCController(
                smap, mat_dict, emodel, affect, energy_budget=budget,
                **cfg)
            # 真实世界扰动：能耗因子 ~ 1±0.12；风险隐蔽偏移
            noise = {}
            for (u, v), e in smap.edge_index.items():
                base = float(rng.normal(1.0, 0.12))
                noise[(u, v)] = max(0.6, base)
            true_risk = {}
            for (u, v), e in smap.edge_index.items():
                true_risk[(u, v)] = max(0.0, e.risk + float(rng.normal(0, 0.03)))
            # 20% 概率人群区有人导致风险升高
            if rng.random() < 0.2:
                true_risk[("start", "human")] = 0.62
                true_risk[("human", "shelf")] = 0.62
                true_risk[("human", "kitchen")] = 0.55
            res = ctrl.execute(ins, "start", true_energy_factor=noise,
                               true_risk=true_risk)
            records.append(res)
        n = len(records)
        return {
            "success_rate": float(np.mean([r["success"] for r in records])),
            "grounding_acc": float(np.mean([r["grounding_correct"]
                                            for r in records])),
            "mean_energy": float(np.mean([r["actual_energy"]
                                          for r in records])),
            "budget_viol_rate": float(np.mean([r["budget_violation"]
                                               for r in records])),
            "risk_viol_rate": float(np.mean([r["risk_violation"]
                                             for r in records])),
            "fragile_fail_rate": float(np.mean([r["failed"] == "fragile_drop"
                                               for r in records])),
            "mean_time": float(np.mean([r["time"] for r in records])),
        }

    configs = {
        "B1_prev_no_map": dict(use_semantic=False, energy_aware=False,
                               terrain_aware=False, risk_constraint=False,
                               budget_lagrange=False, fragility_compat=False,
                               lambda_energy=0.0),
        "B2_map_len_route": dict(use_semantic=True, energy_aware=False,
                                 terrain_aware=False, risk_constraint=True,
                                 budget_lagrange=False,
                                 fragility_compat=True),
        "B3_energy_no_semantic": dict(use_semantic=False, energy_aware=True,
                                      terrain_aware=True, risk_constraint=False,
                                      budget_lagrange=True,
                                      fragility_compat=False),
        "B4_map_energy_no_budget": dict(use_semantic=True, energy_aware=True,
                                        terrain_aware=True,
                                        risk_constraint=False,
                                        budget_lagrange=False,
                                        fragility_compat=True),
        "B5_ESM_EMBC_full": dict(use_semantic=True, energy_aware=True,
                                 terrain_aware=True, risk_constraint=True,
                                 budget_lagrange=True,
                                 fragility_compat=True),
    }
    print(f"  {'config':<25s} {'succ':>6s} {'grnd':>6s} {'E':>7s} "
          f"{'budV':>6s} {'riskV':>6s} {'fragF':>6s} {'time':>6s}")
    for name, cfg in configs.items():
        m = run_config(cfg, n_episodes=120, seed=7)
        print(f"  {name:<25s} {m['success_rate']*100:5.1f}% "
              f"{m['grounding_acc']*100:5.1f}% {m['mean_energy']:7.3f} "
              f"{m['budget_viol_rate']*100:5.1f}% "
              f"{m['risk_viol_rate']*100:5.1f}% "
              f"{m['fragile_fail_rate']*100:5.1f}% {m['mean_time']:6.2f}")
    print("=" * 74)


if __name__ == "__main__":
    demo()
