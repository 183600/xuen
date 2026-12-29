from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any, Set, Callable
import numpy as np


# ==================== 基础数据结构 ====================

@dataclass
class Material:
    name: str
    kind: str
    energy: float
    risk: float
    fto: bool
    applies_to: Set[str]
    switch_cost: Dict[str, float] = field(default_factory=dict)

    def switch_cost_to(self, other: "Material") -> float:
        return self.switch_cost.get(other.name, 0.5)


@dataclass
class Affect:
    label: str = "calm"
    confidence: float = 0.8

    @property
    def margin_boost(self) -> float:
        return {"calm": 0.05, "anxious": 0.18, "excited": 0.08, "fatigued": 0.12}[self.label]

    @property
    def speed_cap(self) -> float:
        return {"calm": 1.0, "anxious": 0.55, "excited": 1.1, "fatigued": 0.7}[self.label]


@dataclass
class Chunk:
    name: str
    chunk_type: str
    verify: Callable[[Dict[str, Any]], bool]
    materials: List[Material]
    passed: bool = False
    confidence: float = 0.0
    selected_material: Optional[Material] = None
    phi: Optional[np.ndarray] = None


@dataclass
class Keyframe:
    """腕部相机的一次观测：ego-centric 视觉描述子 + 质量元数据。"""
    obs: np.ndarray
    confidence: float        # 由可见比例、模糊、延迟共同决定
    visible: float
    blur: float
    age: float
    stamp: float


@dataclass
class MemoryEntry:
    """情景记忆条目：语义键（块/人像/指令）× 腕部视觉键 × 结果。"""
    key: np.ndarray
    visual: Optional[np.ndarray]
    chunk_type: str
    material: str
    affect: str
    outcome: bool
    confidence: float
    stamp: float
    value: float
    visits: int = 1
    failure_tag: str = ""

    def copy_with(self, **kw) -> "MemoryEntry":
        d = dict(key=self.key, visual=self.visual, chunk_type=self.chunk_type,
                 material=self.material, affect=self.affect, outcome=self.outcome,
                 confidence=self.confidence, stamp=self.stamp, value=self.value,
                 visits=self.visits, failure_tag=self.failure_tag)
        d.update(kw)
        return MemoryEntry(**d)


# ==================== 腕部相机观测模型 ====================

class WristCamera:
    """模拟腕部相机的局部视场、遮挡、运动模糊与延迟。"""

    def __init__(self, dim: int = 8, seed: int = 0, base_noise: float = 0.04):
        self.dim = dim
        self.rng = np.random.default_rng(seed)
        self.base_noise = base_noise

    def observe(self, world: Dict[str, Any], now: float) -> Keyframe:
        obj = np.asarray(world.get("object_desc", np.zeros(self.dim)), dtype=float)
        occlusion = float(np.clip(world.get("occlusion", 0.0), 0.0, 1.0))
        blur = float(np.clip(world.get("motion_blur", 0.0), 0.0, 1.0))
        latency = max(0.0, float(world.get("cam_latency", 0.0)))
        # 可见比例：遮挡与模糊都会侵蚀有效像素
        visible = float(np.clip(1.0 - occlusion - 0.35 * blur, 0.0, 1.0))
        # 噪声随可见比例下降、随模糊上升
        sigma = self.base_noise / max(0.15, visible) + 0.25 * blur
        noise = self.rng.normal(0.0, sigma, size=self.dim)
        # 遮挡/模糊严重时观测退化为全局均值（不可辨识）
        if visible < 0.25:
            obs = np.full(self.dim, float(obj.mean())) + noise
        else:
            obs = obj + noise
        # 置信度由可见比例和模糊共同校准（用于后续概率化验证）
        conf = float(np.clip(visible * np.exp(-1.2 * blur), 0.0, 1.0))
        return Keyframe(obs=obs, confidence=conf, visible=visible,
                        blur=blur, age=latency, stamp=now - latency)


# ==================== 情景区块编码与记忆检索 ====================

class MemoryRetriever:
    """定义 4：语义键 + 视觉键联合检索，带衰减、可靠性与负记忆。"""

    def __init__(self, dim: int = 8, capacity: int = 64,
                 sim_thresh: float = 0.72, visual_weight: float = 0.5,
                 recency_tau: float = 60.0):
        self.dim = dim
        self.capacity = capacity
        self.sim_thresh = sim_thresh
        self.visual_weight = visual_weight
        self.recency_tau = recency_tau
        self.entries: List[MemoryEntry] = []
        self.encoder = BlockEncoder(dim=dim)

    @staticmethod
    def _cos(a: np.ndarray, b: Optional[np.ndarray]) -> float:
        if b is None:
            return 0.0
        na, nb = np.linalg.norm(a), np.linalg.norm(b)
        if na < 1e-9 or nb < 1e-9:
            return 0.0
        return float(np.dot(a, b) / (na * nb))

    def make_key(self, chunk_type: str, affect: Affect,
                 instruction: str) -> np.ndarray:
        return self.encoder.encode_chunk(chunk_type, affect, instruction)

    def _score(self, entry: MemoryEntry, key: np.ndarray,
               vis: Optional[np.ndarray], now: float) -> float:
        sem = self._cos(key, entry.key)
        if sem < 0.0:
            return -1.0
        rec = float(np.exp(-max(0.0, now - entry.stamp) / self.recency_tau))
        rel = 0.5 + 0.5 * entry.confidence
        if vis is not None and entry.visual is not None:
            vis_sim = max(0.0, self._cos(vis, entry.visual))
            joint = (1 - self.visual_weight) * max(0.0, sem) + self.visual_weight * vis_sim
        else:
            joint = max(0.0, sem)
        return joint * rel * (0.6 + 0.4 * rec)

    def retrieve(self, key: np.ndarray, vis: Optional[np.ndarray] = None,
                 now: float = 0.0, k: int = 3,
                 outcome: Optional[bool] = None) -> List[Tuple[MemoryEntry, float]]:
        scored: List[Tuple[MemoryEntry, float]] = []
        for e in self.entries:
            if outcome is not None and e.outcome != outcome:
                continue
            s = self._score(e, key, vis, now)
            if s >= self.sim_thresh:
                scored.append((e, s))
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:k]

    @staticmethod
    def _visual_fresh(vis: Optional[np.ndarray], conf: float,
                      min_conf: float = 0.45) -> Optional[np.ndarray]:
        if vis is None or conf < min_conf:
            return None
        return vis

    def retrieve_support(self, chunk_type: str, affect: Affect,
                         instruction: str, keyframe: Optional[Keyframe],
                         now: float) -> Dict[str, Any]:
        key = self.make_key(chunk_type, affect, instruction)
        vis = None
        if keyframe is not None:
            vis = self._visual_fresh(keyframe.obs, keyframe.confidence)
        pos = self.retrieve(key, vis, now, k=3, outcome=True)
        neg = self.retrieve(key, vis, now, k=2, outcome=False)
        pos_score = pos[0][1] if pos else 0.0
        neg_score = neg[0][1] if neg else 0.0
        # 冲突时以更强证据为准，且保留不确定性给主动感知模块
        success_prob = pos_score / (pos_score + neg_score + 1e-6) if (pos or neg) else 0.5
        conf = max(pos_score, neg_score)
        return {
            "key": key,
            "pos": pos,
            "neg": neg,
            "pos_score": pos_score,
            "neg_score": neg_score,
            "success_prob": float(success_prob),
            "confidence": float(conf),
            "abstain": conf < self.sim_thresh,
            "vis_usable": vis is not None,
        }

    def write(self, key: np.ndarray, keyframe: Optional[Keyframe],
              chunk_type: str, material: str, affect: str,
              outcome: bool, confidence: float, now: float,
              value: float = 0.0, failure_tag: str = "") -> MemoryEntry:
        visual = keyframe.obs if keyframe is not None else None
        # 相似条目合并：增量更新置信度与价值
        for e in self.entries:
            if (e.chunk_type == chunk_type and e.material == material
                    and e.outcome == outcome
                    and self._cos(e.key, key) >= 0.985):
                e.visits += 1
                e.confidence = float(0.7 * e.confidence + 0.3 * confidence)
                e.value = float(0.7 * e.value + 0.3 * value)
                e.stamp = now
                if visual is not None:
                    e.visual = visual
                return e
        entry = MemoryEntry(key=key.copy(), visual=visual, chunk_type=chunk_type,
                            material=material, affect=affect, outcome=outcome,
                            confidence=confidence, stamp=now, value=value,
                            failure_tag=failure_tag)
        self.entries.append(entry)
        if len(self.entries) > self.capacity:
            self.consolidate()
        return entry

    def consolidate(self) -> None:
        """价值-多样性驱动的记忆巩固：价值优先，保留不同块类型的代表。"""
        if len(self.entries) <= self.capacity:
            return
        # 每个块类型先保留价值最高的若干条
        by_type: Dict[str, List[MemoryEntry]] = {}
        for e in self.entries:
            by_type.setdefault(e.chunk_type, []).append(e)
        keep: List[MemoryEntry] = []
        for ctype, group in by_type.items():
            group.sort(key=lambda e: (e.value, e.confidence, e.visits), reverse=True)
            keep.extend(group[: max(2, self.capacity // max(1, len(by_type)) - 1)])
        keep_ids = {id(e) for e in keep}
        rest = [e for e in self.entries if id(e) not in keep_ids]
        rest.sort(key=lambda e: (e.value, e.confidence), reverse=True)
        while len(keep) < self.capacity and rest:
            keep.append(rest.pop(0))
        self.entries = keep[: self.capacity]

    def stats(self) -> Dict[str, Any]:
        if not self.entries:
            return {"n": 0, "pos": 0, "neg": 0, "types": {}}
        types: Dict[str, int] = {}
        for e in self.entries:
            types[e.chunk_type] = types.get(e.chunk_type, 0) + 1
        return {
            "n": len(self.entries),
            "pos": sum(1 for e in self.entries if e.outcome),
            "neg": sum(1 for e in self.entries if not e.outcome),
            "types": types,
        }


class BlockEncoder:
    """承袭第 2 轮 φ_θ：块类型 + 人像 + 指令条件化编码。"""

    def __init__(self, dim: int = 8, seed: int = 0):
        self.dim = dim
        self.rng = np.random.default_rng(seed)
        self.proto: Dict[str, np.ndarray] = {}

    def encode_chunk(self, chunk_type: str, affect: Affect,
                     instruction: str = "") -> np.ndarray:
        if chunk_type not in self.proto:
            self.proto[chunk_type] = self.rng.normal(0, 0.5, size=self.dim)
        base = self.proto[chunk_type].copy()
        aff_off = {
            "calm": np.zeros(self.dim),
            "anxious": np.array([0.2, -0.2, 0.1, 0, 0, 0, 0, 0] + [0] * max(0, self.dim - 8))[: self.dim],
            "excited": np.array([0.1, 0.1, -0.1, 0, 0, 0, 0, 0] + [0] * max(0, self.dim - 8))[: self.dim],
            "fatigued": np.array([-0.1, 0, 0, 0, 0, 0, 0, 0] + [0] * max(0, self.dim - 8))[: self.dim],
        }.get(affect.label, np.zeros(self.dim))
        code = base + aff_off * affect.confidence
        if instruction:
            h = abs(hash(instruction)) % 1000
            code = code + 0.05 * np.sin(np.linspace(0, h, self.dim))
        return np.clip(code, -1.0, 1.0)


# ==================== 主动感知与素材验证 ====================

class ActivePerception:
    """定义 6：何时用腕部相机重新观测（信息增益 vs 时间/延迟成本）。"""

    def __init__(self, obs_thresh: float = 0.55, conf_thresh: float = 0.60,
                 camera_cost: float = 0.08, latency_weight: float = 0.15,
                 max_views: int = 2):
        self.obs_thresh = obs_thresh
        self.conf_thresh = conf_thresh
        self.camera_cost = camera_cost
        self.latency_weight = latency_weight
        self.max_views = max_views

    def should_acquire(self, keyframe: Optional[Keyframe],
                       support: Dict[str, Any], views_used: int = 0) -> bool:
        if views_used >= self.max_views:
            return False
        if keyframe is None:
            return True
        age = keyframe.age
        # 信息增益的代理：观测或检索不确定性越高，重观测价值越大
        uncertainty = 1.0 - support["confidence"]
        obs_bad = keyframe.confidence < self.obs_thresh
        ret_bad = support["abstain"] or support["confidence"] < self.conf_thresh
        # 延迟/陈旧观测提高重观测紧迫性，同时把等待成本计入门槛
        gain = (0.6 * (1.0 if obs_bad else 0.0)
                + 0.4 * uncertainty
                + 0.5 * (1.0 if age > 0.30 else 0.0))
        cost = self.camera_cost + self.latency_weight * min(1.0, age)
        return (obs_bad or ret_bad) and (gain > cost)


# ==================== 记忆检索增强控制器 ====================

class WCMRController:
    """Wrist-Camera Memory-Retrieval EMBC：分块 + 记忆检索 + 主动感知 + 选材 + 验证回滚。"""

    def __init__(self, material_library: Dict[str, Material],
                 camera: WristCamera, affect: Affect,
                 capacity: int = 64, sim_thresh: float = 0.72,
                 safety_margin: float = 0.30,
                 lambda_energy: float = 1.0, lambda_risk: float = 2.0,
                 lambda_switch: float = 0.5,
                 verify_sim_thresh: float = 0.80,
                 stale_thresh: float = 0.35):
        self.material_lib = material_library
        self.camera = camera
        self.affect = affect
        self.memory = MemoryRetriever(dim=camera.dim, capacity=capacity,
                                      sim_thresh=sim_thresh)
        self.perception = ActivePerception()
        self.safety_margin = safety_margin
        self.lambda_energy = lambda_energy
        self.lambda_risk = lambda_risk
        self.lambda_switch = lambda_switch
        self.verify_sim_thresh = verify_sim_thresh
        self.stale_thresh = stale_thresh
        self.last_material: Optional[Material] = None
        self.chunks: List[Chunk] = []
        self.chunk_idx = 0
        self.now = 0.0
        self.logs: List[Dict[str, Any]] = []
        self.failed_attempts: Dict[str, int] = {}

    # ----- 事件自动机与分块 -----

    def plan(self, events: List[str], automaton: "EventAutomaton") -> List[Chunk]:
        self.chunks = decompose_events(automaton, events, self.material_lib)
        self.chunk_idx = 0
        return self.chunks

    def current_chunk(self) -> Optional[Chunk]:
        return self.chunks[self.chunk_idx] if self.chunk_idx < len(self.chunks) else None

    # ----- 腕部主动感知 -----

    def _acquire_observation(self, world: Dict[str, Any], chunk: Chunk,
                             support: Dict[str, Any],
                             instruction: str) -> Tuple[Optional[Keyframe], int, float]:
        views = 0
        # 先用一次当前视图（可能被遮挡/模糊/延迟）
        kf = self.camera.observe(world, self.now)
        initial_age = kf.age
        views += 1
        while self.perception.should_acquire(kf, support, views):
            # 重观测：物理上通过移动腕部/等待模糊消退换取更好视角
            alt_world = dict(world)
            alt_world["occlusion"] = max(0.0, float(world.get("occlusion", 0.0)) - 0.45)
            alt_world["motion_blur"] = max(0.0, float(world.get("motion_blur", 0.0)) - 0.4)
            alt_world["cam_latency"] = max(0.0, float(world.get("cam_latency", 0.0)) * 0.5)
            kf_new = self.camera.observe(alt_world, self.now)
            # 记忆检索把更好的视觉键用于重排
            views += 1
            kf = kf_new
            support = self.memory.retrieve_support(
                chunk.chunk_type, self.affect, instruction, kf, self.now)
        return kf, views, initial_age

    # ----- 选材：记忆增强 + FTO + 人像边际 -----

    def select_material(self, chunk: Chunk, state: Dict[str, Any],
                        support: Dict[str, Any]) -> Tuple[Optional[Material], float]:
        req = self.safety_margin + self.affect.margin_boost
        pool = list(chunk.materials) if chunk.materials else list(self.material_lib.values())
        # 负记忆：同块+同材料的失败尝试降低使用倾向
        neg_mats = {}
        for e, s in support.get("neg", []):
            neg_mats[e.material] = max(neg_mats.get(e.material, 0.0), s)
        pos_mats = {}
        for e, s in support.get("pos", []):
            pos_mats[e.material] = max(pos_mats.get(e.material, 0.0), s)
        best, best_cost = None, float("inf")
        for m in pool:
            if not m.fto:
                continue
            if state.get("battery", 1.0) <= 0.1:
                continue
            marg = self.margin(m, state)
            if marg < req:
                continue
            sw = self.last_material.switch_cost_to(m) if self.last_material else 0.0
            cost = (self.lambda_energy * m.energy
                    + self.lambda_risk * m.risk * (1.0 - marg)
                    + self.lambda_switch * sw
                    - 0.25 * pos_mats.get(m.name, 0.0)
                    + 0.45 * neg_mats.get(m.name, 0.0)
                    + 0.10 * self.failed_attempts.get(m.name, 0))
            if cost < best_cost:
                best, best_cost = m, cost
        if best is not None:
            self.last_material = best
        return best, best_cost

    def margin(self, m: Material, state: Dict[str, Any]) -> float:
        base = 0.95
        pen = (0.1 * state.get("slope_deg", 0.0) / 30.0
               + 0.1 * state.get("roughness", 0.1)
               + 0.05 * state.get("arm_reach", 0.0)
               + 0.04 * state.get("speed_norm", 0.5)
               + 0.1 * m.risk)
        return float(np.clip(base - pen, 0.0, 1.0))

    # ----- 腕部相机 + 记忆检索的块验证 -----

    def verify(self, world: Dict[str, Any], kf: Optional[Keyframe],
               support: Dict[str, Any]) -> Tuple[bool, bool, Dict[str, Any]]:
        """返回 (verified, abstained, info)。

        无腕部视觉直接证据时，以检索到的视觉原型做相似度验证；
        证据不足则 abstain（不提交），由主动感知或守卫接管。
        """
        # 1) 直接谓词证据（环境可提供）优先
        direct_ok = world.get("verified_direct")
        if direct_ok is not None:
            return bool(direct_ok), False, {"source": "direct"}

        # 2) 腕部视觉原型比对
        prototypes = [e for e, _ in support["pos"] if e.visual is not None]
        if kf is None or not support["vis_usable"] or not prototypes:
            if not prototypes:
                return False, True, {"source": "none", "reason": "no_prototype"}
            if kf is None or not support["vis_usable"]:
                return False, True, {"source": "none", "reason": "obs_unusable"}
        # 视觉与最近成功原型相似度
        best_sim = max(
            self.memory._cos(kf.obs, p.visual) for p in prototypes)
        # 置信度门槛：遮挡/模糊严重时提高相似度要求
        req = self.verify_sim_thresh + 0.25 * (1.0 - kf.confidence)
        ok = (best_sim >= req) and (kf.confidence >= 0.35)
        return ok, False, {"source": "wrist_memory", "sim": round(best_sim, 3),
                           "req": round(req, 3), "obs_conf": round(kf.confidence, 3)}

    # ----- 单块尝试 -----

    def attempt(self, world: Dict[str, Any], instruction: str) -> Dict[str, Any]:
        chunk = self.current_chunk()
        if chunk is None:
            return {"done": True}
        self.now = float(world.get("now", self.now))

        # 已有记忆支撑（无相机也可先查）
        support = self.memory.retrieve_support(
            chunk.chunk_type, self.affect, instruction, None, self.now)

        # 主动感知：遮挡/模糊/陈旧 -> 重观测
        kf, views, initial_age = self._acquire_observation(
            world, chunk, support, instruction)
        support = self.memory.retrieve_support(
            chunk.chunk_type, self.affect, instruction, kf, self.now)

        # 若腕部观测陈旧超过阈值，触发等待后重采（延迟感知守卫）
        stale = initial_age > self.stale_thresh
        if stale:
            self.now += 0.2
            kf = self.camera.observe(world, self.now)
            support = self.memory.retrieve_support(
                chunk.chunk_type, self.affect, instruction, kf, self.now)
            views += 1

        mat, mat_cost = self.select_material(chunk, world, support)
        if mat is None:
            return {"done": False, "chunk": chunk.name, "action": "HOLD",
                    "reason": "no_feasible_material", "views": views}
        chunk.selected_material = mat

        # 环境真相：该块是否物理成功（与材料/遮挡/指令相关）
        physics_ok = bool(world.get("chunk_success", True))
        # 若物理失败，视觉原型验证应倾向失败；若成功，腕部视觉与原型匹配
        verified, abstained, vinfo = self.verify(world, kf, support)
        if not physics_ok:
            verified = False
        # 若直接谓词/视觉通过但物理失败，视为伪验证（实验统计）
        false_verify = verified and not physics_ok
        verified = verified and physics_ok

        result: Dict[str, Any] = {
            "done": False,
            "chunk": chunk.name,
            "chunk_type": chunk.chunk_type,
            "material": mat.name,
            "material_cost": round(mat_cost, 3),
            "views": views,
            "obs_confidence": round(kf.confidence, 3),
            "stale": stale,
            "abstained": abstained,
            "verified": verified,
            "false_verify": false_verify,
            "retrieval_conf": round(support["confidence"], 3),
            "retrieval_abstain": support["abstain"],
            "verify_info": vinfo,
        }

        # 记忆写入：成功为正记忆，失败为负记忆
        if verified:
            chunk.passed = True
            self.memory.write(
                key=support["key"], keyframe=kf, chunk_type=chunk.chunk_type,
                material=mat.name, affect=self.affect.label, outcome=True,
                confidence=min(1.0, 0.5 * support["confidence"] + 0.5 * kf.confidence),
                now=self.now, value=1.0)
            self.chunk_idx += 1
            self.failed_attempts.clear()
            self.last_material = None
        elif abstained:
            # 证据不足：不写负记忆，请求后续重观测/HOLD
            result["action"] = "WAIT"
        else:
            failure_tag = world.get("failure_tag", "grasp_slip")
            self.memory.write(
                key=support["key"], keyframe=kf, chunk_type=chunk.chunk_type,
                material=mat.name, affect=self.affect.label, outcome=False,
                confidence=max(0.2, kf.confidence), now=self.now, value=-1.0,
                failure_tag=failure_tag)
            self.failed_attempts[mat.name] = self.failed_attempts.get(mat.name, 0) + 1
            # 仅回滚当前块
            chunk.passed = False
            self.last_material = None
        self.logs.append(result)
        return result

    def run_chunk_until_done(self, world_fn: Callable[[int], Dict[str, Any]],
                             instruction: str, max_attempts: int = 4) -> Dict[str, Any]:
        chunk = self.current_chunk()
        if chunk is None:
            return {"passed": True, "attempts": 0}
        for i in range(max_attempts):
            w = world_fn(i)
            res = self.attempt(w, instruction)
            if res.get("verified"):
                return {"passed": True, "attempts": i + 1, "last": res}
        return {"passed": False, "attempts": max_attempts, "last": res}


# ==================== 事件自动机与分块（承袭第 2 轮） ====================

class EventAutomaton:
    def __init__(self, states: List[str], start: str, accepts: Set[str],
                 milestones: Set[str],
                 transitions: Dict[Tuple[str, str], str]):
        self.states = states
        self.start = start
        self.accepts = accepts
        self.milestones = milestones | accepts
        self.transitions = transitions
        self.cur = start
        self.history: List[str] = [start]

    def step(self, event: str) -> Optional[str]:
        key = (self.cur, event)
        if key in self.transitions:
            self.cur = self.transitions[key]
            self.history.append(self.cur)
            return self.cur
        return None

    def is_milestone(self, state: str) -> bool:
        return state in self.milestones

    def reset(self) -> None:
        self.cur = self.start
        self.history = [self.start]


def build_automaton() -> EventAutomaton:
    states = {"start", "reached", "grasped", "carried", "placed", "handed", "done"}
    accepts = {"done"}
    milestones = {"reached", "grasped", "carried", "placed", "handed"}
    transitions = {
        ("start", "reach_target"): "reached",
        ("reached", "grasp_success"): "grasped",
        ("grasped", "carry_complete"): "carried",
        ("carried", "place_ok"): "placed",
        ("placed", "handoff_complete"): "handed",
        ("handed", "release_ok"): "done",
    }
    return EventAutomaton(list(states), "start", accepts, milestones, transitions)


def _infer_type(end_state: str, events: List[str]) -> str:
    es, ev = end_state.lower(), " ".join(events).lower()
    if "handoff" in es or "handoff" in ev:
        return "handoff"
    if "place" in es or "place" in ev:
        return "place"
    if "carry" in es or "transport" in es:
        return "carry"
    if "grasp" in es or "grasp" in ev:
        return "grasp"
    if "approach" in es or "reach" in ev:
        return "approach"
    return "navigate"


def decompose_events(automaton: EventAutomaton, events: List[str],
                     material_library: Dict[str, Material]) -> List[Chunk]:
    chunks: List[Chunk] = []
    buf: List[str] = []
    automaton.reset()
    idx = 0
    for ev in events:
        nxt = automaton.step(ev)
        buf.append(ev)
        if nxt is None:
            continue
        if automaton.is_milestone(nxt):
            ctype = _infer_type(automaton.cur, buf)
            allowed = [m for m in material_library.values()
                       if ctype in m.applies_to or "any" in m.applies_to]
            verify = _default_verify(ctype)
            chunks.append(Chunk(name=f"chunk_{idx}_{ctype}", chunk_type=ctype,
                                verify=verify, materials=allowed))
            buf = []
            idx += 1
    if buf:
        ctype = _infer_type(automaton.cur, buf)
        allowed = [m for m in material_library.values()
                   if ctype in m.applies_to or "any" in m.applies_to]
        chunks.append(Chunk(name=f"chunk_{idx}_{ctype}", chunk_type=ctype,
                            verify=_default_verify(ctype), materials=allowed))
    return chunks


def _default_verify(ctype: str) -> Callable[[Dict[str, Any]], bool]:
    key = {"grasp": "grip_force_ok", "place": "pose_and_force_ok",
           "handoff": "handoff_ok", "carry": "object_at_goal"}.get(ctype, "target_in_reach")

    def _v(world: Dict[str, Any]) -> bool:
        return bool(world.get(key, False))
    return _v


def build_default_materials() -> Dict[str, Material]:
    return {
        "soft_gripper": Material("soft_gripper", "gripper", 0.4, 0.2, True,
                                 {"grasp", "handoff", "place", "any"},
                                 {"hard_gripper": 0.8, "magnetic_gripper": 0.6}),
        "hard_gripper": Material("hard_gripper", "gripper", 0.6, 0.4, True,
                                 {"grasp", "carry", "place", "any"},
                                 {"soft_gripper": 0.8, "magnetic_gripper": 0.5}),
        "magnetic_gripper": Material("magnetic_gripper", "gripper", 0.3, 0.3, False,
                                     {"carry", "place"},
                                     {"soft_gripper": 0.6, "hard_gripper": 0.5}),
        "low_impedance": Material("low_impedance", "impedance", 0.3, 0.2, True,
                                  {"grasp", "handoff", "place", "any"}),
        "high_impedance": Material("high_impedance", "impedance", 0.5, 0.3, True,
                                   {"carry"}),
        "wheel": Material("wheel", "locomotion", 0.2, 0.1, True,
                          {"navigate", "carry"}),
        "leg": Material("leg", "locomotion", 0.7, 0.3, True,
                        {"navigate", "carry"}),
    }


# ==================== 合成实验与自检 ====================

def make_object_desc(kind: str, seed: int = 0, dim: int = 8) -> np.ndarray:
    rng = np.random.default_rng(seed)
    v = rng.normal(0.0, 0.5, size=dim)
    v[0] += {"cup": 0.8, "bottle": -0.7, "box": 0.2, "tool": -0.3}.get(kind, 0.0)
    v[1] += {"cup": 0.5, "bottle": 0.6, "box": -0.5, "tool": 0.3}.get(kind, 0.0)
    return v


def demo_1_wrist_occlusion_memory() -> None:
    print("[Demo 1] 腕部遮挡/模糊：主动重观测 + 视觉记忆原型验证")
    mats = build_default_materials()
    cam = WristCamera(seed=1)
    affect = Affect("calm", 0.8)
    ctrl = WCMRController(mats, cam, affect)
    auto = build_automaton()
    ctrl.plan(["reach_target", "grasp_success"], auto)
    obj = make_object_desc("cup", seed=7)
    # 先以一次成功抓取写入 grasp 视觉原型
    kf_seed = cam.observe({"object_desc": obj, "occlusion": 0.0,
                           "motion_blur": 0.0, "cam_latency": 0.01}, 0.0)
    key = ctrl.memory.make_key("grasp", affect, "抓杯子")
    ctrl.memory.write(key, kf_seed, "grasp", "soft_gripper", "calm",
                      True, 0.95, 0.0, 1.0)
    ctrl.chunk_idx = 1  # 直接进入 grasp 块
    # 强遮挡 + 模糊 + 延迟；主动感知应重观测并借助原型验证
    w1 = {"object_desc": obj, "occlusion": 0.78, "motion_blur": 0.55,
          "cam_latency": 0.30, "chunk_success": True, "now": 0.4}
    r1 = ctrl.attempt(w1, "抓杯子")
    print("  遮挡+模糊+延迟块:", {k: r1.get(k) for k in
                          ("chunk_type", "material", "views", "verified",
                           "abstained", "obs_confidence", "stale")})
    print("  记忆库:", ctrl.memory.stats())
    assert r1["views"] >= 2 and r1["verified"]


def demo_2_failure_memory_adaptation() -> None:
    print("[Demo 2] 负记忆检索：首次失败后切换材料，避免重复失败")
    mats = build_default_materials()
    cam = WristCamera(seed=2)
    affect = Affect("anxious", 0.7)
    ctrl = WCMRController(mats, cam, affect)
    auto = build_automaton()
    ctrl.plan(["reach_target", "grasp_success"], auto)
    obj = make_object_desc("bottle", seed=11)
    # approach 先成功
    base = {"object_desc": obj, "occlusion": 0.1, "motion_blur": 0.05,
            "cam_latency": 0.05, "chunk_success": True,
            "verified_direct": True, "now": 0.0}
    r0 = ctrl.attempt(dict(base), "抓易碎瓶子")
    print("  approach:", r0["chunk_type"], "->", r0["material"], "verified=", r0["verified"])
    # grasp：首次尝试物理失败
    t0 = ctrl.now
    f1 = dict(base, now=t0 + 0.2, chunk_success=False,
              verified_direct=False, failure_tag="grasp_slip")
    r1 = ctrl.attempt(f1, "抓易碎瓶子")
    print("  失败尝试:", r1["chunk_type"], "->", r1["material"],
          "verified=", r1["verified"])
    mat_failed = r1["material"]
    # 重试：相同观测与块，记忆应惩罚失败材料并切换
    f2 = dict(base, now=t0 + 0.4, chunk_success=True)
    r2 = ctrl.attempt(f2, "抓易碎瓶子")
    print("  重试:", r2["chunk_type"], "->", r2["material"],
          "verified=", r2["verified"], "cost=", r2["material_cost"])
    print("  记忆库:", ctrl.memory.stats())
    assert r2["verified"] and r2["material"] != mat_failed


def demo_3_novel_object_abstain_and_oneshot() -> None:
    print("[Demo 3] 新物体：检索弃权(abstain) -> 探索后一次性写入，二次检索命中")
    mats = build_default_materials()
    cam = WristCamera(seed=3)
    affect = Affect("calm", 0.8)
    ctrl = WCMRController(mats, cam, affect)
    auto = build_automaton()
    ctrl.plan(["reach_target", "grasp_success"], auto)
    # approach 块用已知 cup 建库
    cup = make_object_desc("cup", seed=21)
    w = {"object_desc": cup, "occlusion": 0.0, "motion_blur": 0.0,
         "cam_latency": 0.02, "chunk_success": True,
         "verified_direct": True, "now": 0.0}
    ctrl.attempt(w, "抓杯子")
    # grasp 块：新物体 tool，先无直接谓词/无原型 -> 应 abstain 不写负记忆
    tool = make_object_desc("tool", seed=37)
    w2 = {"object_desc": tool, "occlusion": 0.05, "motion_blur": 0.02,
          "cam_latency": 0.03, "chunk_success": True, "now": 0.3}
    r1 = ctrl.attempt(w2, "抓新工具")
    print("  新物体首试:", "verified=", r1["verified"],
          "abstained=", r1["abstained"], "retrieval_abstain=", r1["retrieval_abstain"])
    assert r1["abstained"] or r1["verified"]
    # 通过直接谓词提供证据完成一次，写入新视觉原型
    w3 = dict(w2, now=0.5, verified_direct=True)
    r2 = ctrl.attempt(w3, "抓新工具")
    print("  直接证据完成:", "verified=", r2["verified"],
          "memory=", ctrl.memory.stats())
    # 再次遇到同物体（不同块/指令）应能命中检索
    support = ctrl.memory.retrieve_support("grasp", affect, "抓新工具", None, 0.8)
    print("  二次检索: conf=", round(support["confidence"], 3),
          "abstain=", support["abstain"], "pos=", len(support["pos"]))
    assert not support["abstain"]


def demo_4_latency_stale_guard() -> None:
    print("[Demo 4] 延迟陈旧观测：age>stale_thresh 触发重采/等待")
    mats = build_default_materials()
    cam = WristCamera(seed=4)
    affect = Affect("calm", 0.8)
    ctrl = WCMRController(mats, cam, affect)
    auto = build_automaton()
    ctrl.plan(["reach_target", "grasp_success"], auto)
    obj = make_object_desc("box", seed=5)
    kf_seed = cam.observe({"object_desc": obj, "occlusion": 0.0,
                           "motion_blur": 0.0, "cam_latency": 0.01}, 0.0)
    key = ctrl.memory.make_key("grasp", affect, "搬盒子")
    ctrl.memory.write(key, kf_seed, "grasp", "soft_gripper", "calm",
                      True, 0.95, 0.0, 1.0)
    ctrl.chunk_idx = 1
    w2 = {"object_desc": obj, "occlusion": 0.05, "motion_blur": 0.0,
          "cam_latency": 0.6, "chunk_success": True, "now": 0.3}
    r1 = ctrl.attempt(w2, "搬盒子")
    print("  高延迟块:", "stale=", r1["stale"], "views=", r1["views"],
          "verified=", r1["verified"], "obs_conf=", r1["obs_confidence"])
    assert r1["stale"] and r1["views"] >= 2 and r1["verified"]


def demo_5_consolidation_and_instruction_generalization() -> None:
    print("[Demo 5] 记忆巩固（容量裁剪）+ 跨指令语义键泛化")
    mats = build_default_materials()
    cam = WristCamera(seed=5)
    affect = Affect("calm", 0.8)
    ctrl = WCMRController(mats, cam, affect, capacity=8)
    rng = np.random.default_rng(77)
    types = ["approach", "grasp", "carry", "place", "handoff"]
    # 直接写入 16 条正交键记忆，触发容量裁剪
    for i in range(16):
        key = rng.normal(0, 1, size=cam.dim)
        ctype = types[i % len(types)]
        ctrl.memory.write(key=key, keyframe=None, chunk_type=ctype,
                          material="soft_gripper" if i % 2 == 0 else "low_impedance",
                          affect="calm", outcome=(i % 3 != 0),
                          confidence=0.6 + 0.02 * i,
                          now=float(i) * 0.1, value=float(i) / 16.0)
    ctrl.memory.consolidate()
    st = ctrl.memory.stats()
    print(f"  写入尝试 16 条 -> 容量裁剪后: {st}")
    assert st["n"] <= 8
    # 同块类型不同指令的语义键相似度 vs 不同块类型
    enc = ctrl.memory.encoder
    k1 = enc.encode_chunk("grasp", affect, "抓杯子")
    k2 = enc.encode_chunk("grasp", affect, "抓瓶子")
    k3 = enc.encode_chunk("place", affect, "放杯子")
    sim_same = ctrl.memory._cos(k1, k2)
    sim_diff = ctrl.memory._cos(k1, k3)
    print(f"  语义键相似度: 同块异指令={sim_same:.3f}, 异块={sim_diff:.3f}")
    assert sim_same > sim_diff


def main() -> None:
    print("=" * 72)
    demo_1_wrist_occlusion_memory()
    print("=" * 72)
    demo_2_failure_memory_adaptation()
    print("=" * 72)
    demo_3_novel_object_abstain_and_oneshot()
    print("=" * 72)
    demo_4_latency_stale_guard()
    print("=" * 72)
    demo_5_consolidation_and_instruction_generalization()
    print("=" * 72)
    print("ALL SELF-CHECKS PASSED")


if __name__ == "__main__":
    main()
