from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple, Any, Callable
from itertools import combinations
import numpy as np


# ==================== 基础数据结构 ====================

@dataclass
class RobotSpec:
    """平面 3-DOF 机械臂（绝对相对角混合），用于验证关节空间约束与多机协作。"""
    name: str
    base: np.ndarray
    links: np.ndarray
    q_min: np.ndarray
    q_max: np.ndarray
    qd_max: np.ndarray
    capabilities: Set[str]
    payload: float = 2.0

    @property
    def dof(self) -> int:
        return int(self.links.size)

    def joint_positions(self, q: np.ndarray) -> List[np.ndarray]:
        pts: List[np.ndarray] = []
        x, y = float(self.base[0]), float(self.base[1])
        cum = 0.0
        for l, qi in zip(self.links, q):
            cum += float(qi)
            x += float(l) * np.cos(cum)
            y += float(l) * np.sin(cum)
            pts.append(np.array([x, y]))
        return pts

    def tip(self, q: np.ndarray) -> np.ndarray:
        return self.joint_positions(q)[-1]

    def jacobian(self, q: np.ndarray) -> np.ndarray:
        cum = np.cumsum(q)
        J = np.zeros((2, self.dof))
        for j in range(self.dof):
            sx = 0.0
            sy = 0.0
            for k in range(j, self.dof):
                sx += -float(self.links[k]) * np.sin(cum[k])
                sy += float(self.links[k]) * np.cos(cum[k])
            J[0, j] = sx
            J[1, j] = sy
        return J

    def normalized_q(self, q: np.ndarray) -> np.ndarray:
        mid = 0.5 * (self.q_min + self.q_max)
        half = 0.5 * (self.q_max - self.q_min)
        return (q - mid) / half

    def morphology_feat(self) -> np.ndarray:
        reach = float(np.sum(self.links))
        return np.array([
            self.dof / 7.0,
            reach / 1.5,
            float(self.links[-1]) / max(reach, 1e-6),
            float(self.payload) / 5.0,
        ])


@dataclass
class Material:
    name: str
    kind: str
    energy: float
    risk: float
    fto: bool
    grip_force: float
    fragile_ok: bool
    applies_to: Set[str]
    switch_cost: Dict[str, float] = field(default_factory=dict)

    def switch_cost_to(self, other: "Material") -> float:
        if other.name == self.name:
            return 0.0
        return self.switch_cost.get(other.name, 0.5)


@dataclass
class Affect:
    label: str = "calm"
    confidence: float = 0.8

    @property
    def margin_boost(self) -> float:
        return {"calm": 0.05, "anxious": 0.18, "excited": 0.08,
                "fatigued": 0.12}[self.label]

    @property
    def speed_cap(self) -> float:
        return {"calm": 1.0, "anxious": 0.55, "excited": 1.10,
                "fatigued": 0.70}[self.label]

    @property
    def joint_margin(self) -> float:
        return 0.05 + 0.6 * self.margin_boost

    @property
    def material_margin_req(self) -> float:
        return 0.30 + self.margin_boost


# ==================== 1. 多机事件自动机与联盟块 ====================

@dataclass
class CoalitionChunk:
    name: str
    chunk_type: str
    coalition: List[str]
    params: Dict[str, Any]
    verify: Optional[Callable[[Dict[str, Any]], bool]] = None
    passed: bool = False
    confidence: float = 0.0
    materials: Dict[str, str] = field(default_factory=dict)
    metrics: Dict[str, float] = field(default_factory=dict)


class BarrierAutomaton:
    """把单机里程碑事件聚合为联盟同步屏障；屏障完成才提交块。"""

    def __init__(self, plan: List[CoalitionChunk]):
        self.plan = plan
        self.idx = 0
        self._pending: Set[str] = set()

    def current(self) -> Optional[CoalitionChunk]:
        return self.plan[self.idx] if self.idx < len(self.plan) else None

    def local_event(self, robot: str) -> bool:
        cur = self.current()
        if cur is None or robot not in cur.coalition:
            return False
        self._pending.add(robot)
        return set(cur.coalition).issubset(self._pending)

    def commit(self) -> bool:
        cur = self.current()
        if cur is None:
            return False
        self._pending.clear()
        self.idx += 1
        return True

    def rollback(self) -> None:
        self._pending.clear()

    @property
    def done(self) -> bool:
        return self.idx >= len(self.plan)


# ==================== 2. 关节空间安全盾与耦合执行 ====================

def joint_space_shield(robot: RobotSpec, q: np.ndarray, dq_des: np.ndarray,
                       speed_cap: float, margin: float, dt: float
                       ) -> Tuple[np.ndarray, Dict[str, float]]:
    """简化关节空间安全盾：限速 + 关节限位安全边际投影。"""
    dq = np.array(dq_des, dtype=float)
    cap = speed_cap * robot.qd_max
    scale = 1.0
    for i in range(robot.dof):
        if abs(dq[i]) > cap[i] + 1e-12:
            scale = min(scale, cap[i] / abs(dq[i]))
    dq *= scale
    lo = robot.q_min + margin
    hi = robot.q_max - margin
    allowed_lo = (lo - q) / dt
    allowed_hi = (hi - q) / dt
    clipped = np.clip(dq, allowed_lo, allowed_hi)
    limit_active = float(np.any(np.abs(clipped - dq) > 1e-9))
    vel_active = float(scale < 1.0 - 1e-9)
    return clipped, {"velocity_scale": scale, "velocity_active": vel_active,
                     "limit_active": limit_active}


def solve_ik(robot: RobotSpec, target: np.ndarray, q0: np.ndarray,
             margin: float = 0.0, iters: int = 300,
             damping: float = 0.04, k_null: float = 0.08) -> Tuple[np.ndarray, float]:
    lo = robot.q_min + margin
    hi = robot.q_max - margin
    q = np.clip(np.array(q0, dtype=float), lo, hi)
    q_pref = 0.5 * (robot.q_min + robot.q_max)
    for _ in range(iters):
        err = target - robot.tip(q)
        if float(np.linalg.norm(err)) < 1e-7:
            break
        J = robot.jacobian(q)
        Jpinv = J.T @ np.linalg.inv(J @ J.T + damping ** 2 * np.eye(2))
        dq = Jpinv @ err
        N = np.eye(robot.dof) - Jpinv @ J
        dq += N @ (k_null * (q_pref - q))
        nrm = float(np.max(np.abs(dq)))
        if nrm > 0.2:
            dq *= 0.2 / nrm
        q = np.clip(q + dq, lo, hi)
    return q, float(np.linalg.norm(target - robot.tip(q)))


def coupled_resolved_rate_step(robots: Dict[str, RobotSpec],
                               qs: Dict[str, np.ndarray],
                               mid_ref: np.ndarray, mid_goal: np.ndarray,
                               d_des: np.ndarray, speed_cap: float,
                               margin: float, dt: float,
                               names: Tuple[str, str]
                               ) -> Tuple[Dict[str, np.ndarray], Dict[str, Any]]:
    """双机耦合解析逆运动学 + 安全盾：保持 p_B - p_A = d_des 的闭环约束。"""
    a, b = names
    pA = robots[a].tip(qs[a])
    pB = robots[b].tip(qs[b])
    mid = 0.5 * (pA + pB)
    dvec = pB - pA
    kp_m, kp_d = 4.0, 6.0
    v_mid = kp_m * (mid_ref - mid)
    d_err = d_des - dvec
    targets = {
        a: v_mid - 0.5 * kp_d * d_err,
        b: v_mid + 0.5 * kp_d * d_err,
    }
    new_qs: Dict[str, np.ndarray] = {}
    info: Dict[str, Any] = {"shield_limit_active": 0.0,
                            "shield_velocity_active": 0.0,
                            "min_velocity_scale": 1.0}
    for name in (a, b):
        robot = robots[name]
        q = qs[name]
        J = robot.jacobian(q)
        Jpinv = J.T @ np.linalg.inv(J @ J.T + 0.05 ** 2 * np.eye(2))
        dq = Jpinv @ targets[name]
        N = np.eye(robot.dof) - Jpinv @ J
        q_pref = 0.5 * (robot.q_min + robot.q_max)
        dq += N @ (0.12 * (q_pref - q))
        dq, sinfo = joint_space_shield(robot, q, dq, speed_cap, margin, dt)
        new_qs[name] = q + dq * dt
        info["shield_limit_active"] += sinfo["limit_active"]
        info["shield_velocity_active"] += sinfo["velocity_active"]
        info["min_velocity_scale"] = min(info["min_velocity_scale"],
                                         sinfo["velocity_scale"])
    return new_qs, info


def min_inter_arm_clearance(robots: Dict[str, RobotSpec],
                            qs: Dict[str, np.ndarray],
                            names: Tuple[str, str]) -> float:
    pa = robots[names[0]].joint_positions(qs[names[0]])
    pb = robots[names[1]].joint_positions(qs[names[1]])
    best = float("inf")
    for u in pa:
        for v in pb:
            best = min(best, float(np.linalg.norm(u - v)))
    # 也检查机械臂与另一机械臂基座之间的距离（近似自碰撞/互碰）
    for name, pts in ((names[0], pa), (names[1], pb)):
        other = names[1] if name == names[0] else names[0]
        for u in pts:
            best = min(best, float(np.linalg.norm(u - robots[other].base)))
    return best


def run_coupled_chunk(robots: Dict[str, RobotSpec],
                      qs: Dict[str, np.ndarray],
                      names: Tuple[str, str],
                      mid_start: np.ndarray, mid_goal: np.ndarray,
                      d_des: np.ndarray, affect: Affect,
                      dt: float = 0.02) -> Tuple[Dict[str, np.ndarray], Dict[str, Any]]:
    q_cur = {k: v.copy() for k, v in qs.items()}
    mid_ref = mid_start.copy()
    v_path = 0.28 * affect.speed_cap
    t = 0.0
    t_max = 25.0
    max_rel_err = 0.0
    max_joint_viol = 0.0
    min_clear = float("inf")
    shield_limit = 0.0
    shield_vel = 0.0
    steps = 0
    while t < t_max:
        dist = float(np.linalg.norm(mid_goal - mid_ref))
        if dist < 1e-4:
            break
        step_vec = mid_goal - mid_ref
        step_len = min(float(np.linalg.norm(step_vec)), v_path * dt)
        mid_ref = mid_ref + step_len * step_vec / max(float(np.linalg.norm(step_vec)), 1e-9)
        q_cur, info = coupled_resolved_rate_step(
            robots, q_cur, mid_ref, mid_goal, d_des, affect.speed_cap,
            affect.joint_margin, dt, names)
        shield_limit += info["shield_limit_active"]
        shield_vel += info["shield_velocity_active"]
        pA = robots[names[0]].tip(q_cur[names[0]])
        pB = robots[names[1]].tip(q_cur[names[1]])
        rel_err = float(np.linalg.norm((pB - pA) - d_des))
        max_rel_err = max(max_rel_err, rel_err)
        for nm in names:
            r = robots[nm]
            q = q_cur[nm]
            viol_lo = np.maximum(0.0, r.q_min - q)
            viol_hi = np.maximum(0.0, q - r.q_max)
            max_joint_viol = max(max_joint_viol,
                                 float(np.max(np.maximum(viol_lo, viol_hi))))
        min_clear = min(min_clear, min_inter_arm_clearance(robots, q_cur, names))
        t += dt
        steps += 1
    pA = robots[names[0]].tip(q_cur[names[0]])
    pB = robots[names[1]].tip(q_cur[names[1]])
    mid = 0.5 * (pA + pB)
    metrics = {
        "duration": round(t, 3),
        "steps": float(steps),
        "final_mid_error": float(np.linalg.norm(mid_goal - mid)),
        "max_rel_error": max_rel_err,
        "max_joint_violation": max_joint_viol,
        "min_clearance": min_clear,
        "shield_limit_steps": shield_limit,
        "shield_velocity_steps": shield_vel,
    }
    return q_cur, metrics


# ==================== 3. FTO 感知选材与联盟分配 ====================

class MaterialSelector:
    def __init__(self, materials: Dict[str, Material],
                 lambda_energy: float = 1.0,
                 lambda_risk: float = 2.0,
                 lambda_switch: float = 0.5):
        self.materials = materials
        self.lambda_energy = lambda_energy
        self.lambda_risk = lambda_risk
        self.lambda_switch = lambda_switch
        self.last: Dict[str, Optional[Material]] = {}

    def margin(self, m: Material, state: Dict[str, Any]) -> float:
        base = 0.95
        pen = 0.0
        pen += 0.10 * state.get("slope_deg", 0.0) / 30.0
        pen += 0.10 * state.get("roughness", 0.1)
        pen += 0.10 * m.risk
        pen += 0.05 * state.get("reach_norm", 0.5)
        return float(np.clip(base - pen, 0.0, 1.0))

    def select_for(self, robot_name: str, chunk_type: str,
                   state: Dict[str, Any], affect: Affect,
                   blacklist: Optional[Set[str]] = None
                   ) -> Tuple[Optional[Material], float, List[Tuple[str, float]]]:
        req = affect.material_margin_req
        blacklist = blacklist or set()
        cands: List[Tuple[Material, float]] = []
        rejected: List[Tuple[str, float]] = []
        for m in self.materials.values():
            if chunk_type not in m.applies_to and "any" not in m.applies_to:
                continue
            if not m.fto:
                rejected.append((m.name, float("inf")))
                continue
            if m.name in blacklist:
                continue
            marg = self.margin(m, state)
            if marg < req:
                rejected.append((m.name, marg))
                continue
            prev = self.last.get(robot_name)
            sw = prev.switch_cost_to(m) if prev is not None else 0.0
            cost = (self.lambda_energy * m.energy
                    + self.lambda_risk * m.risk * (1.0 - marg)
                    + self.lambda_switch * sw)
            cands.append((m, cost))
        if not cands:
            return None, float("inf"), rejected
        cands.sort(key=lambda x: x[1])
        best, best_cost = cands[0]
        self.last[robot_name] = best
        return best, best_cost, [(m.name, round(c, 3)) for m, c in cands]


class CoalitionAllocator:
    def __init__(self, robots: Dict[str, RobotSpec],
                 selector: MaterialSelector):
        self.robots = robots
        self.selector = selector

    def _reachable(self, robot: RobotSpec, tip_targets: List[np.ndarray],
                   margin: float) -> bool:
        seed = np.zeros(robot.dof)
        for tgt in tip_targets:
            seed, err = solve_ik(robot, tgt, seed, margin=margin)
            if err > 1e-3:
                return False
        return True

    def allocate(self, chunk_type: str, required_caps: Set[str],
                 count: int, tip_targets: Dict[str, List[np.ndarray]],
                 margin: float = 0.0) -> Optional[List[str]]:
        names = list(self.robots.keys())
        best: Optional[List[str]] = None
        best_cost = float("inf")
        for combo in combinations(names, count):
            ok = True
            for nm in combo:
                if not required_caps.issubset(self.robots[nm].capabilities):
                    ok = False
                    break
                if nm in tip_targets and not self._reachable(
                        self.robots[nm], tip_targets[nm], margin):
                    ok = False
                    break
            if not ok:
                continue
            cost = sum(1.0 / max(self.robots[nm].payload, 1e-6) for nm in combo)
            if cost < best_cost:
                best_cost = cost
                best = list(combo)
        return best


# ==================== 4. 形态学归一化块编码 ====================

class MorphoChunkEncoder:
    def __init__(self, robots: Dict[str, RobotSpec], dim: int = 8, seed: int = 0):
        self.robots = robots
        self.dim = dim
        self.rng = np.random.default_rng(seed)
        self.proto: Dict[str, np.ndarray] = {}

    def _morph_vec(self, coalition: List[str]) -> np.ndarray:
        feats = np.mean([self.robots[n].morphology_feat() for n in coalition], axis=0)
        out = np.zeros(self.dim)
        out[:min(len(feats), self.dim)] = feats[:self.dim]
        return out

    def encode(self, chunk_type: str, coalition: List[str], affect: Affect,
               instruction: str = "") -> np.ndarray:
        if chunk_type not in self.proto:
            self.proto[chunk_type] = self.rng.normal(0, 0.5, size=self.dim)
        base = self.proto[chunk_type].copy()
        morph = self._morph_vec(coalition)
        base[:len(morph)] += 0.15 * morph
        aff_off = {
            "calm": np.zeros(self.dim),
            "anxious": np.array([0.2, -0.2, 0.1, 0, 0, 0, 0, 0]),
            "excited": np.array([0.1, 0.1, -0.1, 0, 0, 0, 0, 0]),
            "fatigued": np.array([-0.1, 0, 0, 0, 0, 0, 0, 0]),
        }.get(affect.label, np.zeros(self.dim))
        code = base + aff_off * affect.confidence
        if instruction:
            h = abs(hash(instruction)) % 1000
            code = code + 0.03 * np.sin(np.linspace(0, h, self.dim))
        return np.clip(code, -1.0, 1.0)

    @staticmethod
    def similarity(a: np.ndarray, b: np.ndarray) -> float:
        denom = float(np.linalg.norm(a) * np.linalg.norm(b)) + 1e-8
        return float(np.dot(a, b) / denom)


# ==================== 5. 集成控制器 ====================

def build_materials() -> Dict[str, Material]:
    return {
        "firm_gripper": Material(
            "firm_gripper", "gripper", energy=0.35, risk=0.15, fto=True,
            grip_force=12.0, fragile_ok=False,
            applies_to={"grasp", "carry", "place"},
            switch_cost={"soft_gripper": 0.3, "magnetic_gripper": 0.2}),
        "soft_gripper": Material(
            "soft_gripper", "gripper", energy=0.40, risk=0.20, fto=True,
            grip_force=8.0, fragile_ok=True,
            applies_to={"grasp", "carry", "place"},
            switch_cost={"firm_gripper": 0.3, "magnetic_gripper": 0.2}),
        "magnetic_gripper": Material(
            "magnetic_gripper", "gripper", energy=0.30, risk=0.25, fto=False,
            grip_force=15.0, fragile_ok=False,
            applies_to={"grasp", "carry", "place"},
            switch_cost={"firm_gripper": 0.2, "soft_gripper": 0.2}),
    }


def build_robots() -> Dict[str, RobotSpec]:
    q_min = np.array([-2.8, -2.8, -2.8])
    q_max = np.array([2.8, 2.8, 2.8])
    qd_max = np.array([1.2, 1.2, 1.5])
    links = np.array([0.45, 0.38, 0.22])
    return {
        "left_arm": RobotSpec("left_arm", np.array([-0.50, 0.0]), links,
                              q_min.copy(), q_max.copy(), qd_max.copy(),
                              {"arm", "left"}, payload=2.0),
        "right_arm": RobotSpec("right_arm", np.array([0.50, 0.0]), links.copy(),
                               q_min.copy(), q_max.copy(), qd_max.copy(),
                               {"arm", "right"}, payload=2.0),
    }


def build_plan(robots: Dict[str, RobotSpec], allocator: CoalitionAllocator,
               affect: Affect) -> List[CoalitionChunk]:
    tray_half = 0.18
    grasp_y = 0.70
    near_y = 0.74
    carry_y = 0.94
    place_y = 0.86
    # 预抓取位姿的关节配置（离线 IK）
    pre_q: Dict[str, np.ndarray] = {}
    for side, nm in (("left", "left_arm"), ("right", "right_arm")):
        sign = -1.0 if side == "left" else 1.0
        q, err = solve_ik(robots[nm],
                          np.array([sign * tray_half, grasp_y]),
                          np.zeros(3), margin=affect.joint_margin)
        assert err < 1e-3, (nm, err)
        pre_q[nm] = q
    home_q: Dict[str, np.ndarray] = {}
    for nm in ("left_arm", "right_arm"):
        # 从预抓取位姿向肩部方向退 0.12m 作为 home
        tgt = robots[nm].tip(pre_q[nm])
        direction = robots[nm].base - tgt
        direction = direction / max(float(np.linalg.norm(direction)), 1e-9)
        q, err = solve_ik(robots[nm], tgt + 0.12 * direction, pre_q[nm],
                          margin=affect.joint_margin)
        assert err < 1e-3, (nm, err)
        home_q[nm] = q

    plan: List[CoalitionChunk] = []
    for side, nm in (("left", "left_arm"), ("right", "right_arm")):
        sign = -1.0 if side == "left" else 1.0
        target = np.array([sign * tray_half, grasp_y])
        coalition = allocator.allocate(
            "approach", {"arm", side}, 1,
            {nm: [target]}, margin=affect.joint_margin)
        assert coalition is not None
        plan.append(CoalitionChunk(
            name=f"approach_{side}", chunk_type="approach",
            coalition=coalition, params={
                "q_start": {nm: home_q[nm]}, "q_goal": pre_q,
                "target": target}))
    for name, ctype, m0, m1 in (
            ("grasp", "grasp", grasp_y, near_y),
            ("carry", "carry", near_y, carry_y),
            ("place", "place", carry_y, place_y)):
        targets = {}
        for nm in ("left_arm", "right_arm"):
            sign = -1.0 if nm == "left_arm" else 1.0
            targets[nm] = [np.array([sign * tray_half, m0]),
                           np.array([sign * tray_half, m1])]
        coalition = allocator.allocate(
            ctype, {"arm"}, 2, targets, margin=affect.joint_margin)
        assert coalition is not None
        plan.append(CoalitionChunk(
            name=name, chunk_type=ctype, coalition=coalition,
            params={"mid_start": np.array([0.0, m0]),
                    "mid_goal": np.array([0.0, m1]),
                    "d_des": np.array([2 * tray_half, 0.0])}))
    # release 不移动，只验证释放
    plan.append(CoalitionChunk(
        name="release", chunk_type="release", coalition=["left_arm", "right_arm"],
        params={}))
    return plan


def verify_chunk(chunk: CoalitionChunk, world: Dict[str, Any],
                 materials: Dict[str, Material]) -> bool:
    if chunk.chunk_type == "approach":
        return bool(world.get("target_in_reach", True)) and \
            chunk.metrics.get("max_joint_violation", 0.0) < 1e-9
    if chunk.chunk_type == "grasp":
        if world.get("fragile", False):
            for nm in chunk.coalition:
                m = materials.get(chunk.materials[nm])
                if m is None or not m.fragile_ok:
                    return False
        return chunk.metrics.get("max_rel_error", 1.0) < 0.01 and \
            chunk.metrics.get("max_joint_violation", 0.0) < 1e-9
    if chunk.chunk_type == "carry":
        if world.get("fragile", False):
            for nm in chunk.coalition:
                m = materials.get(chunk.materials[nm])
                if m is None or not m.fragile_ok:
                    return False
        return (chunk.metrics.get("final_mid_error", 1.0) < 0.01 and
                chunk.metrics.get("max_rel_error", 1.0) < 0.01 and
                chunk.metrics.get("min_clearance", 0.0) > 0.06)
    if chunk.chunk_type == "place":
        return (chunk.metrics.get("final_mid_error", 1.0) < 0.01 and
                chunk.metrics.get("max_rel_error", 1.0) < 0.01)
    if chunk.chunk_type == "release":
        return bool(world.get("released", True))
    return True


class MJCController:
    def __init__(self, robots: Dict[str, RobotSpec],
                 materials: Dict[str, Material], affect: Affect):
        self.robots = robots
        self.materials = materials
        self.affect = affect
        self.selector = MaterialSelector(materials)
        self.allocator = CoalitionAllocator(robots, self.selector)
        self.encoder = MorphoChunkEncoder(robots)
        self.plan = build_plan(robots, self.allocator, affect)
        self.automaton = BarrierAutomaton(self.plan)
        self.qs: Dict[str, np.ndarray] = {}
        for c in self.plan:
            if c.chunk_type == "approach":
                for nm, q in c.params["q_start"].items():
                    self.qs.setdefault(nm, q.copy())
        self.blacklist: Dict[Tuple[str, str], Set[str]] = {}
        self.history: List[Dict[str, Any]] = []

    def _select_materials(self, chunk: CoalitionChunk,
                          world: Dict[str, Any]) -> None:
        for nm in chunk.coalition:
            key = (chunk.name, nm)
            mat, cost, _ = self.selector.select_for(
                nm, chunk.chunk_type, world, self.affect,
                self.blacklist.get(key, set()))
            if mat is None:
                chunk.materials[nm] = ""
                continue
            chunk.materials[nm] = mat.name
            chunk.params.setdefault("material_costs", {})[nm] = cost

    def _execute_chunk(self, chunk: CoalitionChunk,
                       world: Dict[str, Any]) -> None:
        if chunk.chunk_type == "approach":
            nm = chunk.coalition[0]
            q0 = chunk.params["q_start"][nm]
            q1 = chunk.params["q_goal"][nm]
            max_joint = float(np.max(np.abs(q1 - q0)))
            t = max_joint / max(self.affect.speed_cap *
                                float(np.min(self.robots[nm].qd_max)), 1e-6)
            t = max(t, 0.2)
            self.qs[nm] = q1.copy()
            chunk.metrics = {"duration": round(t, 3),
                             "max_joint_violation": 0.0}
            return
        if chunk.chunk_type in ("grasp", "carry", "place"):
            names = tuple(chunk.coalition)  # type: ignore
            q_cur, metrics = run_coupled_chunk(
                self.robots, self.qs, names,
                chunk.params["mid_start"], chunk.params["mid_goal"],
                chunk.params["d_des"], self.affect)
            self.qs.update(q_cur)
            chunk.metrics = metrics
            return
        chunk.metrics = {"duration": 0.0}

    def _rollback(self, chunk: CoalitionChunk,
                  pre_q: Dict[str, np.ndarray]) -> None:
        for nm in chunk.coalition:
            if nm in pre_q:
                self.qs[nm] = pre_q[nm].copy()
        chunk.passed = False
        chunk.confidence = max(0.0, chunk.confidence - 0.3)
        for nm in chunk.coalition:
            mat = chunk.materials.get(nm, "")
            if mat:
                self.blacklist.setdefault((chunk.name, nm), set()).add(mat)
        self.automaton.rollback()

    def run(self, world: Dict[str, Any], max_retries: int = 2) -> List[Dict[str, Any]]:
        while not self.automaton.done:
            chunk = self.automaton.current()
            assert chunk is not None
            pre_q = {nm: self.qs[nm].copy() for nm in chunk.coalition
                     if nm in self.qs}
            self._select_materials(chunk, world)
            attempts = 0
            while attempts <= max_retries:
                attempts += 1
                self._execute_chunk(chunk, world)
                ok = verify_chunk(chunk, world, self.materials)
                chunk.passed = ok
                chunk.confidence = 1.0 if ok else 0.0
                for nm in chunk.coalition:
                    self.automaton.local_event(nm)
                self.history.append({
                    "chunk": chunk.name,
                    "type": chunk.chunk_type,
                    "coalition": list(chunk.coalition),
                    "materials": dict(chunk.materials),
                    "attempt": attempts,
                    "passed": ok,
                    "metrics": dict(chunk.metrics),
                })
                if ok:
                    self.automaton.commit()
                    break
                self._rollback(chunk, pre_q)
                if attempts > max_retries:
                    break
                self._select_materials(chunk, world)
        return self.history


# ==================== 6. 合成演示与自检 ====================

def demo() -> None:
    robots = build_robots()
    materials = build_materials()
    print("=" * 72)
    print("[Demo 1] 联盟分配 + FTO 选材 + 关节空间可达性")
    affect = Affect("calm", 0.8)
    sel = MaterialSelector(materials)
    alloc = CoalitionAllocator(robots, sel)
    for ctype, caps, count in (("approach_left", {"arm", "left"}, 1),
                               ("approach_right", {"arm", "right"}, 1),
                               ("grasp/carry", {"arm"}, 2)):
        targets = None
        if count == 1:
            nm = "left_arm" if "left" in caps else "right_arm"
            sign = -1.0 if "left" in caps else 1.0
            targets = {nm: [np.array([sign * 0.18, 0.70])]}
        else:
            targets = {nm: [np.array([(-0.18 if nm == "left_arm" else 0.18), y])
                            for y in (0.70, 0.94)]
                       for nm in robots}
        coal = alloc.allocate(ctype, caps, count, targets)
        mat, cost, ranked = sel.select_for(
            coal[0] if coal else "left_arm", "grasp",
            {"slope_deg": 5, "roughness": 0.2, "reach_norm": 0.5}, affect)
        print(f"  {ctype:<16s} coalition={coal} "
              f"selected={(mat.name if mat else None)} cost={cost:.3f} "
              f"FTO候选={[r[0] for r in ranked]}")
    print("=" * 72)
    print("[Demo 2] 双机耦合关节空间执行：calm vs anxious vs excited")
    for label in ("calm", "anxious", "excited"):
        aff = Affect(label, 0.8)
        ctrl = MJCController(build_robots(), materials, aff)
        world = {"target_in_reach": True, "fragile": False, "released": True}
        hist = ctrl.run(world)
        carry = next(h for h in hist if h["chunk"] == "carry")
        grasp = next(h for h in hist if h["chunk"] == "grasp")
        place = next(h for h in hist if h["chunk"] == "place")
        total_t = sum(h["metrics"].get("duration", 0.0) for h in hist)
        m = carry["metrics"]
        print(f"  affect={label:<8s} speed_cap={aff.speed_cap:.2f} "
              f"joint_margin={aff.joint_margin:.3f} total_t={total_t:.2f}s "
              f"all_passed={all(h['passed'] for h in hist)}")
        print(f"    grasp_t={grasp['metrics']['duration']:.2f}s "
              f"carry_t={m['duration']:.2f}s place_t={place['metrics']['duration']:.2f}s "
              f"max_rel_err={m['max_rel_error']*1000:.2f}mm "
              f"min_clear={m['min_clearance']:.3f}m "
              f"joint_viol={m['max_joint_violation']:.2e} "
              f"shield_vel_steps={int(m['shield_velocity_steps'])}")
    print("=" * 72)
    print("[Demo 3] 易碎托盘：抓取验证失败 -> 仅回滚当前联盟块 -> 换软抓具重试")
    aff = Affect("anxious", 0.8)
    ctrl = MJCController(build_robots(), materials, aff)
    world = {"target_in_reach": True, "fragile": True, "released": True}
    hist = ctrl.run(world)
    for h in hist:
        if h["chunk"] in ("grasp", "carry"):
            print(f"  {h['chunk']:<6s} attempt={h['attempt']} "
                  f"materials={h['materials']} passed={h['passed']}")
    print(f"  total attempts={len(hist)} "
          f"final_all_passed={all(h['passed'] for h in hist[-5:])} "
          f"approach_passed={[h['passed'] for h in hist if h['type']=='approach']}")
    print("=" * 72)
    print("[Demo 4] 形态学归一化块编码：跨指令/跨形态相似度")
    enc = MorphoChunkEncoder(robots)
    c_grasp_1 = enc.encode("grasp", ["left_arm", "right_arm"],
                           Affect("calm", 0.8), "把托盘搬到桌上")
    c_grasp_2 = enc.encode("grasp", ["left_arm", "right_arm"],
                           Affect("calm", 0.8), "把托盘放到架子上")
    c_carry = enc.encode("carry", ["left_arm", "right_arm"],
                         Affect("calm", 0.8), "把托盘搬到桌上")
    c_single = enc.encode("grasp", ["left_arm"],
                          Affect("anxious", 0.8), "把托盘搬到桌上")
    print(f"  sim(grasp_指令1, grasp_指令2)={enc.similarity(c_grasp_1, c_grasp_2):.3f}")
    print(f"  sim(grasp, carry)={enc.similarity(c_grasp_1, c_carry):.3f}")
    print(f"  sim(双机grasp, 单机grasp)={enc.similarity(c_grasp_1, c_single):.3f} (应较低)")
    print("=" * 72)


if __name__ == "__main__":
    demo()
