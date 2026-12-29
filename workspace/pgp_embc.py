from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any, Set, Callable
import heapq, hashlib, math
import numpy as np


# ==================== 1. SE(3) 六自由度位姿信念 ====================

@dataclass
class PoseBelief:
    """SE(3) 切空间高斯信念：[x,y,z, rx,ry,rz]，协方差 6x6。"""
    mean: np.ndarray
    cov: np.ndarray

    def sigma_eff(self) -> float:
        """等效米制位姿不确定度（平移 + 0.1*旋转臂长）。"""
        st = math.sqrt(max(0.0, float(np.trace(self.cov[:3, :3]))))
        sr = math.sqrt(max(0.0, float(np.trace(self.cov[3:, 3:]))))
        return st + 0.1 * sr

    def entropy(self) -> float:
        sign, logdet = np.linalg.slogdet(self.cov)
        if sign <= 0:
            return 0.0
        return 0.5 * (6 * math.log(2 * math.pi * math.e) + logdet)

    def info(self) -> np.ndarray:
        return np.linalg.inv(self.cov)

    def fuse(self, z: np.ndarray, R_meas: np.ndarray) -> "PoseBelief":
        """线性高斯量测融合（信息形式）。"""
        I_post = self.info() + np.linalg.inv(R_meas)
        cov_post = np.linalg.inv(I_post)
        mean_post = cov_post @ (self.info() @ self.mean + np.linalg.inv(R_meas) @ z)
        return PoseBelief(mean_post, cov_post)


@dataclass
class ViewPoint:
    name: str
    position: np.ndarray
    quality: float          # 可见性/成像质量 ∈ (0,1]
    meas_sigma_t: float = 0.006
    meas_sigma_r: float = 0.010


class ActivePoseEstimator:
    """6D 位姿主动感知：选择使后验不确定度下降最大且行程最短的视角。"""

    def __init__(self, belief: PoseBelief, view_cost: float = 0.8):
        self.belief = belief
        self.view_cost = view_cost

    def expected_posterior(self, view: ViewPoint) -> PoseBelief:
        q = max(0.05, min(1.0, view.quality))
        R = np.diag([view.meas_sigma_t ** 2 / q] * 3
                    + [view.meas_sigma_r ** 2 / q] * 3)
        I_post = self.belief.info() + np.linalg.inv(R)
        return PoseBelief(self.belief.mean.copy(), np.linalg.inv(I_post))

    def choose_view(self, candidates: List[ViewPoint],
                    current_xy: np.ndarray) -> Tuple[ViewPoint, float]:
        best, best_u = candidates[0], -1e18
        base = self.belief.sigma_eff()
        for v in candidates:
            post = self.expected_posterior(v)
            gain = base - post.sigma_eff()
            travel = float(np.linalg.norm(v.position[:2] - current_xy)) * 0.01
            u = gain - self.view_cost * travel
            if u > best_u:
                best_u, best = u, v
        return best, best_u

    def observe(self, view: ViewPoint, true_pose: np.ndarray,
                rng: np.random.Generator) -> PoseBelief:
        q = max(0.05, min(1.0, view.quality))
        noise = rng.normal(0.0, [view.meas_sigma_t] * 3 + [view.meas_sigma_r] * 3)
        z = true_pose + noise / math.sqrt(q)
        R = np.diag([view.meas_sigma_t ** 2 / q] * 3
                    + [view.meas_sigma_r ** 2 / q] * 3)
        self.belief = self.belief.fuse(z, R)
        return self.belief


# ==================== 2. 不确定度膨胀的路径规划 ====================

def _inflation_cells(sigma_eff: float, cell: float = 0.1,
                     robot_radius: float = 0.1, k: float = 3.0) -> int:
    return int(math.ceil((robot_radius + k * sigma_eff) / cell))


def plan_path(grid_size: int, obstacles: Set[Tuple[int, int]],
              start: Tuple[int, int], goal: Tuple[int, int],
              inflation: int, risk_weight: float = 0.0) -> Tuple[Optional[List[Tuple[int, int]]], float]:
    """A*：障碍按位姿不确定度膨胀，并对近障单元加风险惩罚。"""
    W = grid_size
    blocked: Set[Tuple[int, int]] = set()
    for (ox, oy) in obstacles:
        for dx in range(-inflation, inflation + 1):
            for dy in range(-inflation, inflation + 1):
                if dx * dx + dy * dy <= inflation * inflation:
                    x, y = ox + dx, oy + dy
                    if 0 <= x < W and 0 <= y < W:
                        blocked.add((x, y))
    if start in blocked or goal in blocked:
        return None, float("inf")

    def h(p):
        return abs(p[0] - goal[0]) + abs(p[1] - goal[1])

    def risk(p):
        if risk_weight <= 0:
            return 0.0
        d = min(abs(p[0] - ox) + abs(p[1] - oy) for ox, oy in obstacles)
        return risk_weight * math.exp(-0.5 * d)

    open_heap = [(h(start), 0.0, start)]
    g = {start: 0.0}
    parent: Dict[Tuple[int, int], Optional[Tuple[int, int]]] = {start: None}
    while open_heap:
        _, gc, cur = heapq.heappop(open_heap)
        if cur == goal:
            path = []
            n: Optional[Tuple[int, int]] = cur
            while n is not None:
                path.append(n)
                n = parent[n]
            path.reverse()
            return path, gc
        if gc > g.get(cur, float("inf")):
            continue
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = cur[0] + dx, cur[1] + dy
            if not (0 <= nx < W and 0 <= ny < W):
                continue
            if (nx, ny) in blocked:
                continue
            step = 1.0 + risk((nx, ny))
            ng = gc + step
            if ng < g.get((nx, ny), float("inf")):
                g[(nx, ny)] = ng
                parent[(nx, ny)] = cur
                heapq.heappush(open_heap, (ng + h((nx, ny)), ng, (nx, ny)))
    return None, float("inf")


def path_length(path: Optional[List[Tuple[int, int]]]) -> float:
    if not path:
        return float("inf")
    return sum(math.dist(path[i], path[i + 1]) for i in range(len(path) - 1))


# ==================== 3. 事件自动机与位姿感知分块 ====================

@dataclass
class Material:
    name: str
    kind: str
    energy: float
    risk: float
    pose_tol: float
    fto: bool
    applies_to: Set[str]
    switch_cost: Dict[str, float] = field(default_factory=dict)

    def switch_to(self, other: "Material") -> float:
        return self.switch_cost.get(other.name, 0.5)


@dataclass
class Chunk:
    name: str
    chunk_type: str
    verify: Callable[[Dict[str, Any]], bool]
    materials: List[Material]
    passed: bool = False
    selected_material: Optional[Material] = None
    path: Optional[List[Tuple[int, int]]] = None
    pose_sigma_at_start: float = 0.0
    pose_sigma_at_end: float = 0.0
    phi: Optional[np.ndarray] = None


class EventAutomaton:
    def __init__(self, start: str, accepts: Set[str], milestones: Set[str],
                 transitions: Dict[Tuple[str, str], str]):
        self.start, self.accepts = start, accepts
        self.milestones = milestones | accepts
        self.transitions = transitions
        self.cur = start
        self.history = [start]

    def step(self, ev: str) -> Optional[str]:
        nxt = self.transitions.get((self.cur, ev))
        if nxt is not None:
            self.cur = nxt
            self.history.append(nxt)
        return nxt

    def reset(self):
        self.cur = self.start
        self.history = [self.start]


def build_automaton() -> EventAutomaton:
    transitions = {
        ("start", "reach_target"): "reached",
        ("reached", "grasp_success"): "grasped",
        ("grasped", "carry_complete"): "carried",
        ("carried", "place_ok"): "placed",
        ("placed", "handoff_complete"): "handed",
        ("handed", "release_ok"): "done",
    }
    return EventAutomaton("start", {"done"},
                          {"reached", "grasped", "carried", "placed", "handed"},
                          transitions)


class PoseAwareChunkDecomposer:
    def __init__(self, automaton: EventAutomaton,
                 material_lib: Dict[str, Material]):
        self.automaton = automaton
        self.material_lib = material_lib

    def decompose(self, events: List[str]) -> List[Chunk]:
        chunks, buf = [], []
        auto = self.automaton
        auto.reset()
        idx = 0
        for ev in events:
            nxt = auto.step(ev)
            buf.append(ev)
            if nxt is not None and nxt in auto.milestones:
                chunks.append(self._make(idx, buf, nxt))
                buf, idx = [], idx + 1
        if buf:
            chunks.append(self._make(idx, buf, auto.cur))
        return chunks

    def _make(self, idx: int, events: List[str], end_state: str) -> Chunk:
        ctype = self._infer_type(end_state, events)
        mats = [m for m in self.material_lib.values()
                if ctype in m.applies_to or "any" in m.applies_to]
        return Chunk(f"chunk_{idx}_{ctype}", ctype, self._verify(ctype), mats)

    @staticmethod
    def _infer_type(end_state: str, events: List[str]) -> str:
        s = (end_state + " " + " ".join(events)).lower()
        for key, val in (("handoff", "handoff"), ("place", "place"),
                         ("carry", "carry"), ("grasp", "grasp"),
                         ("reach", "approach")):
            if key in s:
                return val
        return "navigate"

    @staticmethod
    def _verify(ctype: str) -> Callable[[Dict[str, Any]], bool]:
        def _v(w: Dict[str, Any]) -> bool:
            if not w.get("pose_ok", True):
                return False
            return {
                "grasp": w.get("grip_force_ok", False),
                "place": w.get("pose_and_force_ok", False),
                "handoff": w.get("handoff_ok", False),
                "carry": w.get("object_at_goal", False),
                "approach": w.get("target_in_reach", False),
            }.get(ctype, True)
        return _v


# ==================== 4. 位姿不确定度条件化选材（FTO + 安全边际） ====================

class PoseAwareMaterialSelector:
    def __init__(self, material_lib: Dict[str, Material],
                 lambda_energy: float = 1.0, lambda_risk: float = 1.0,
                 lambda_switch: float = 0.4, safety_margin: float = 0.0,
                 affect_margin: float = 0.004):
        self.material_lib = material_lib
        self.lambda_energy = lambda_energy
        self.lambda_risk = lambda_risk
        self.lambda_switch = lambda_switch
        self.safety_margin = safety_margin
        self.affect_margin = affect_margin
        self.last_material: Optional[Material] = None

    def select(self, chunk: Chunk, belief: PoseBelief,
               affect_margin_boost: float = 0.0,
               allow_violation: bool = False) -> Tuple[Optional[Material], float, bool]:
        """返回 (material, cost, feasible)。高不确定度下若允许降级则返回最小违反者。"""
        sig = belief.sigma_eff()
        req = self.safety_margin + self.affect_margin * (1.0 + affect_margin_boost)
        feasible, fallback = [], []
        for m in chunk.materials:
            if not m.fto:
                continue
            margin = m.pose_tol - sig
            sw = self.last_material.switch_to(m) if self.last_material else 0.0
            cost = (self.lambda_energy * m.energy
                    + self.lambda_risk * m.risk
                    + self.lambda_switch * sw
                    + 0.08 * sig / max(1e-6, m.pose_tol))
            if margin >= req:
                feasible.append((m, cost, margin))
            else:
                fallback.append((m, cost, margin))
        if feasible:
            feasible.sort(key=lambda x: x[1])
            best = feasible[0][0]
            self.last_material = best
            return best, feasible[0][1], True
        if allow_violation and fallback:
            fallback.sort(key=lambda x: -x[2])  # 选违反最小（pose_tol 最大）者
            best = fallback[0][0]
            self.last_material = best
            return best, fallback[0][1], False
        return None, float("inf"), False

    def reset(self):
        self.last_material = None


# ==================== 5. 位姿/路径条件化块编码 ====================

class PosePathEncoder:
    """φ_θ(chunk_type, affect, instruction, pose_features, path_features)。"""

    def __init__(self, dim: int = 10):
        self.dim = dim
        self.proto: Dict[str, np.ndarray] = {}

    def _proto(self, ctype: str) -> np.ndarray:
        if ctype not in self.proto:
            seed = int.from_bytes(hashlib.md5(ctype.encode()).digest()[:4], "big")
            v = np.random.default_rng(seed).normal(0, 0.5, self.dim)
            # Gram-Schmidt：不同块类型原型近似正交，避免仅因随机种子产生高相似
            for u in self.proto.values():
                u_n = u / (np.linalg.norm(u) + 1e-8)
                v = v - np.dot(v, u_n) * u_n
            self.proto[ctype] = v / (np.linalg.norm(v) + 1e-8) * (0.5 * math.sqrt(self.dim))
        return self.proto[ctype]

    def encode(self, ctype: str, instruction: str, pose_sigma: float,
               path_clearance: float, affect_label: str = "calm") -> np.ndarray:
        code = self._proto(ctype).copy()
        h = int.from_bytes(hashlib.md5(instruction.encode()).digest()[:4], "big") % 1000
        code = code + 0.05 * np.sin(np.linspace(0, h, self.dim))
        # 低幅、可被指令主导的位姿/路径特征
        code[0] += 0.10 * min(1.0, pose_sigma / 0.05)
        code[1] += 0.10 * min(1.0, path_clearance / 2.0)
        aff = {"calm": 0.0, "anxious": 0.1, "excited": 0.05, "fatigued": -0.05}.get(affect_label, 0.0)
        code[2] += aff
        return np.clip(code, -1.0, 1.0)

    @staticmethod
    def similarity(a: np.ndarray, b: np.ndarray) -> float:
        return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-8))


# ==================== 6. 集成控制器 ====================

class PGPController:
    """Pose-Guided Path-planning EMBC：位姿主动感知 + 不确定度膨胀路径 + 位姿感知分块选材。"""

    def __init__(self, material_lib: Dict[str, Material],
                 automaton: EventAutomaton,
                 belief: PoseBelief,
                 true_pose: np.ndarray,
                 viewpoints: List[ViewPoint],
                 seed: int = 7,
                 uncertainty_threshold: float = 0.020,
                 enable_nbv: bool = True,
                 enable_inflation: bool = True):
        self.mats = material_lib
        self.decomposer = PoseAwareChunkDecomposer(automaton, material_lib)
        self.selector = PoseAwareMaterialSelector(material_lib)
        self.encoder = PosePathEncoder()
        self.estimator = ActivePoseEstimator(belief)
        self.true_pose = true_pose
        self.viewpoints = viewpoints
        self.rng = np.random.default_rng(seed)
        self.u_thresh = uncertainty_threshold
        self.enable_nbv = enable_nbv
        self.enable_inflation = enable_inflation
        self.chunks: List[Chunk] = []
        self.chunk_idx = 0
        self.log: List[Dict[str, Any]] = []
        self.param_bank: Dict[str, np.ndarray] = {}
        self.nbv_count = 0
        self.rollbacks = 0
        self.grid_size = 21
        self.path_start = (2, 10)
        self.path_goal = (18, 10)
        self.obstacles = {(10, y) for y in range(5, 17) if not (8 <= y <= 12)}

    def plan(self, instruction: str, events: List[str]) -> List[Chunk]:
        self.chunks = self.decomposer.decompose(events)
        for c in self.chunks:
            c.phi = self.encoder.encode(c.chunk_type, instruction,
                                        self.estimator.belief.sigma_eff(), 1.0)
            self.param_bank[c.name] = c.phi
        self.chunk_idx = 0
        return self.chunks

    def current_chunk(self) -> Optional[Chunk]:
        return self.chunks[self.chunk_idx] if self.chunk_idx < len(self.chunks) else None

    def refine_pose(self, current_xy: np.ndarray) -> Tuple[ViewPoint, float, float]:
        before = self.estimator.belief.sigma_eff()
        view, utility = self.estimator.choose_view(self.viewpoints, current_xy)
        self.estimator.observe(view, self.true_pose, self.rng)
        self.nbv_count += 1
        return view, before, self.estimator.belief.sigma_eff()

    def plan_for_chunk(self, chunk: Chunk, start: Tuple[int, int],
                       goal: Tuple[int, int], obstacles: Set[Tuple[int, int]],
                       grid_size: int) -> Tuple[Optional[List[Tuple[int, int]]], int]:
        sig = self.estimator.belief.sigma_eff()
        infl = _inflation_cells(sig) if self.enable_inflation else 1
        path, cost = plan_path(grid_size, obstacles, start, goal, infl,
                               risk_weight=0.5 * sig)
        chunk.path = path
        return path, infl

    def pose_grasp_margin(self, material: Material) -> float:
        return material.pose_tol - self.estimator.belief.sigma_eff()

    def grasp_success(self, material: Material) -> bool:
        # 执行时机器人使用后验估计，真实残差 = 真值 - 当前估计均值
        err = self.true_pose - self.estimator.belief.mean
        err_norm = float(np.linalg.norm(err[:3]) + 0.1 * np.linalg.norm(err[3:]))
        return err_norm <= material.pose_tol

    def run_chunk(self, world: Dict[str, Any]) -> bool:
        chunk = self.current_chunk()
        if chunk is None:
            return False
        chunk.pose_sigma_at_start = self.estimator.belief.sigma_eff()
        sig = chunk.pose_sigma_at_start
        used_nbv = False
        # 路径块按当前位姿不确定度膨胀障碍重新规划
        if chunk.chunk_type in ("approach", "carry", "navigate"):
            path, infl = self.plan_for_chunk(
                chunk, self.path_start, self.path_goal,
                self.obstacles, self.grid_size)
            chunk.path = path
            self.log.append({"event": "plan_path", "chunk": chunk.name,
                             "sigma": round(self.estimator.belief.sigma_eff(), 4),
                             "inflation": infl,
                             "path_len": round(path_length(path), 1),
                             "via_gap": any(8 <= y <= 12 for x, y in (path or []) if x == 10)})
        allow_violation = (chunk.chunk_type != "grasp") or not self.enable_nbv
        mat, mat_cost, feasible = self.selector.select(
            chunk, self.estimator.belief, allow_violation=allow_violation)
        if (chunk.chunk_type == "grasp" and self.enable_nbv
                and (not feasible or sig > self.u_thresh)):
            # 位姿不确定度守卫：强制主动感知后再选材
            before = self.estimator.belief.sigma_eff()
            view, utility = self.estimator.choose_view(
                self.viewpoints, np.zeros(2))
            self.estimator.observe(view, self.true_pose, self.rng)
            self.nbv_count += 1
            used_nbv = True
            self.log.append({"event": "nbv_guard", "chunk": chunk.name,
                             "view": view.name, "sigma_before": round(before, 4),
                             "sigma_after": round(self.estimator.belief.sigma_eff(), 4)})
            mat, mat_cost, feasible = self.selector.select(
                chunk, self.estimator.belief)
        chunk.selected_material = mat
        chunk.pose_sigma_at_end = self.estimator.belief.sigma_eff()
        ok = chunk.verify(world)
        if chunk.chunk_type == "grasp":
            ok = ok and mat is not None and self.grasp_success(mat)
        if ok:
            chunk.passed = True
            if chunk.phi is not None:
                self.param_bank[chunk.name] = chunk.phi
            self.chunk_idx += 1
            self.selector.reset()
        else:
            chunk.passed = False
            self.rollbacks += 1
            self.selector.reset()
        self.log.append({
            "chunk": chunk.name, "type": chunk.chunk_type,
            "sigma_start": round(chunk.pose_sigma_at_start, 4),
            "sigma_end": round(chunk.pose_sigma_at_end, 4),
            "material": mat.name if mat else None,
            "material_cost": round(mat_cost, 3) if math.isfinite(mat_cost) else None,
            "feasible": feasible, "nbv": used_nbv, "verified": ok,
        })
        return ok

    def run_episode(self, instruction: str, events: List[str],
                    world_seq: List[Dict[str, Any]]) -> Dict[str, Any]:
        self.plan(instruction, events)
        results = []
        for world in world_seq:
            if self.current_chunk() is None:
                break
            ok = self.run_chunk(world)
            results.append(ok)
        n_chunks = len(self.chunks)
        n_passed = sum(1 for c in self.chunks if c.passed)
        return {
            "n_chunks": n_chunks,
            "n_passed": n_passed,
            "success_rate": round(n_passed / max(1, n_chunks), 3),
            "nbv_count": self.nbv_count,
            "rollbacks": self.rollbacks,
            "sigma_final": round(self.estimator.belief.sigma_eff(), 4),
            "log": self.log,
        }


# ==================== 7. 场景与自检 ====================

def build_materials() -> Dict[str, Material]:
    return {
        "soft_gripper": Material("soft_gripper", "gripper", energy=0.45, risk=0.15,
                                 pose_tol=0.030, fto=True,
                                 applies_to={"grasp", "handoff", "place", "any"},
                                 switch_cost={"hard_gripper": 0.4, "low_impedance": 0.3}),
        "hard_gripper": Material("hard_gripper", "gripper", energy=0.22, risk=0.30,
                                 pose_tol=0.018, fto=True,
                                 applies_to={"grasp", "carry", "place", "any"},
                                 switch_cost={"soft_gripper": 0.4, "low_impedance": 0.3}),
        "magnetic_gripper": Material("magnetic_gripper", "gripper", energy=0.15, risk=0.25,
                                     pose_tol=0.025, fto=False,
                                     applies_to={"carry", "place"}),
        "low_impedance": Material("low_impedance", "impedance", energy=0.35, risk=0.20,
                                  pose_tol=0.024, fto=True,
                                  applies_to={"grasp", "handoff", "place", "any"}),
        "high_impedance": Material("high_impedance", "impedance", energy=0.40, risk=0.30,
                                   pose_tol=0.012, fto=True, applies_to={"carry"}),
        "wheel": Material("wheel", "locomotion", energy=0.20, risk=0.10,
                          pose_tol=0.040, fto=True, applies_to={"navigate", "carry", "approach"}),
    }


def build_viewpoints() -> List[ViewPoint]:
    return [
        ViewPoint("front", np.array([1.5, 0.0, 1.0]), quality=0.85),
        ViewPoint("left", np.array([0.5, 1.2, 1.0]), quality=0.60),
        ViewPoint("right", np.array([0.5, -1.2, 1.0]), quality=0.55),
        ViewPoint("top", np.array([0.8, 0.0, 1.8]), quality=0.35),
    ]


def make_episode_inputs():
    events = ["reach_target", "grasp_success", "carry_complete",
              "place_ok", "handoff_complete", "release_ok"]
    world_seq = [
        {"target_in_reach": True, "pose_ok": True},                 # approach
        {"grip_force_ok": True, "pose_ok": True},                   # grasp（位姿由控制器判定）
        {"object_at_goal": True, "pose_ok": True},                  # carry
        {"pose_and_force_ok": True, "pose_ok": True},               # place
        {"handoff_ok": True, "pose_ok": True},                      # handoff
        {"pose_ok": True},                                          # done(release)
    ]
    return events, world_seq


def demo():
    print("=" * 76)
    print("[Demo 1] 6D 位姿主动感知（NBV）：不确定度下降、视角选择")
    rng = np.random.default_rng(7)
    true_pose = np.array([0.5, 0.0, 0.8, 0.0, 0.0, 0.0])
    prior_sigma_t, prior_sigma_r = 0.020, 0.030
    belief = PoseBelief(np.array([0.5, 0.0, 0.8, 0.0, 0.0, 0.0]),
                        np.diag([prior_sigma_t ** 2] * 3 + [prior_sigma_r ** 2] * 3))
    est = ActivePoseEstimator(belief)
    prior_belief = PoseBelief(belief.mean.copy(), belief.cov.copy())
    print(f"  prior sigma_eff = {est.belief.sigma_eff():.4f} m, entropy = {est.belief.entropy():.3f}")
    for v in build_viewpoints():
        post = est.expected_posterior(v)
        print(f"  view={v.name:<6s} q={v.quality:.2f} -> expected sigma={post.sigma_eff():.4f}")
    view, util = est.choose_view(build_viewpoints(), np.zeros(2))
    print(f"  chosen view = {view.name}, utility = {util:.4f}")
    est.observe(view, true_pose, rng)
    post_belief = PoseBelief(est.belief.mean.copy(), est.belief.cov.copy())
    print(f"  after observation sigma_eff = {est.belief.sigma_eff():.4f} m, "
          f"entropy = {est.belief.entropy():.3f}")
    print()

    print("=" * 76)
    print("[Demo 2] 不确定度膨胀路径规划：高不确定度绕行，NBV 后可穿缺口")
    grid_size = 21
    obstacles = {(10, y) for y in range(5, 17) if not (8 <= y <= 12)}
    start, goal = (2, 10), (18, 10)
    for label, b in (("prior(high)", prior_belief),
                     ("after NBV(low)", post_belief)):
        infl = _inflation_cells(b.sigma_eff())
        path, cost = plan_path(grid_size, obstacles, start, goal, infl,
                               risk_weight=0.5 * b.sigma_eff())
        print(f"  {label:<15s} sigma={b.sigma_eff():.4f} inflation={infl} cells "
              f"path_len={path_length(path):.1f} cost={cost:.2f} "
              f"via_gap={any(8 <= y <= 12 for x, y in (path or []) if x == 10)}")
    print()

    print("=" * 76)
    print("[Demo 3] 位姿不确定度条件化选材（FTO 过滤 + 安全边际）")
    mats = build_materials()
    chunk_grasp = Chunk("grasp_probe", "grasp", lambda w: True,
                        [m for m in mats.values()
                         if "grasp" in m.applies_to or "any" in m.applies_to])
    for label, sig_t, sig_r in (("high_uncertainty", 0.020, 0.030),
                                ("low_uncertainty", 0.006, 0.008)):
        b = PoseBelief(np.zeros(6), np.diag([sig_t ** 2] * 3 + [sig_r ** 2] * 3))
        sel = PoseAwareMaterialSelector(mats)
        m, cost, feas = sel.select(chunk_grasp, b)
        mf, cf, ff = sel.select(chunk_grasp, b, allow_violation=True)
        print(f"  {label:<18s} sigma_eff={b.sigma_eff():.4f} "
              f"feasible={feas} chosen={m.name if m else None} "
              f"| fallback={mf.name if mf else None} (feasible={ff})")
    print(f"  magnetic_gripper in candidates? "
          f"{'magnetic_gripper' in [m.name for m in chunk_grasp.materials]} but fto=False -> filtered")
    print()

    print("=" * 76)
    print("[Demo 4] 完整 episode：基线(无 NBV/守卫) vs 本方案(PNBV 守卫)")
    events, world_seq = make_episode_inputs()

    def run(enable_nbv: bool, seed: int = 11):
        mean = np.array([0.5, 0.0, 0.8, 0.0, 0.0, 0.0])
        belief = PoseBelief(mean.copy(),
                            np.diag([0.020 ** 2] * 3 + [0.030 ** 2] * 3))
        true_pose = mean + np.array([0.022, 0.020, 0.022, 0.010, 0.008, 0.012])
        ctrl = PGPController(build_materials(), build_automaton(),
                             belief, true_pose, build_viewpoints(),
                             seed=seed, enable_nbv=enable_nbv)
        return ctrl.run_episode("把易碎杯子搬运并交接", events, world_seq), ctrl

    res_base, ctrl_base = run(enable_nbv=False)
    res_ours, ctrl_ours = run(enable_nbv=True)
    for name, res in (("baseline(no NBV)", res_base), ("PNBV-EMBC", res_ours)):
        print(f"  {name:<18s} passed={res['n_passed']}/{res['n_chunks']} "
              f"success_rate={res['success_rate']} nbv={res['nbv_count']} "
              f"rollbacks={res['rollbacks']} sigma_final={res['sigma_final']}")
    print("  -- PN BV 方案 chunk 日志 --")
    for entry in ctrl_ours.log:
        print("   ", entry)
    print()

    print("=" * 76)
    print("[Demo 5] 位姿/路径条件化块编码：同块类型跨指令相似，不同块类型低相似")
    enc = PosePathEncoder()
    a = enc.encode("grasp", "把杯子放桌上", 0.025, 1.2, "calm")
    b = enc.encode("grasp", "把瓶子放架子", 0.025, 1.2, "calm")
    c = enc.encode("place", "把杯子放桌上", 0.025, 1.2, "anxious")
    print(f"  sim(grasp/杯子, grasp/瓶子) = {enc.similarity(a, b):.3f}")
    print(f"  sim(grasp/杯子, place/杯子) = {enc.similarity(a, c):.3f}")
    print("=" * 76)


if __name__ == "__main__":
    demo()
