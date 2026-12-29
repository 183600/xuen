from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import numpy as np


# ==================== SE(3) 基础 ====================

def skew(v: np.ndarray) -> np.ndarray:
    x, y, z = v
    return np.array([[0.0, -z, y], [z, 0.0, -x], [-y, x, 0.0]])


def so3_exp(w: np.ndarray) -> np.ndarray:
    th = float(np.linalg.norm(w))
    if th < 1e-10:
        return np.eye(3) + skew(w)
    K = skew(w / th)
    return np.eye(3) + np.sin(th) * K + (1.0 - np.cos(th)) * (K @ K)


def so3_log(R: np.ndarray) -> np.ndarray:
    c = float(np.clip((np.trace(R) - 1.0) / 2.0, -1.0, 1.0))
    th = float(np.arccos(c))
    if th < 1e-8:
        return 0.5 * np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    if np.pi - th < 1e-4:
        vals, vecs = np.linalg.eig(R + np.eye(3))
        axis = np.real(vecs[:, np.argmax(vals)])
        axis = axis / np.linalg.norm(axis)
        if np.dot(axis, np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])) < 0:
            axis = -axis
        return th * axis
    W = (th / (2.0 * np.sin(th))) * (R - R.T)
    return np.array([W[2, 1], W[0, 2], W[1, 0]])


@dataclass
class Pose:
    R: np.ndarray = field(default_factory=lambda: np.eye(3))
    t: np.ndarray = field(default_factory=lambda: np.zeros(3))

    def compose(self, other: "Pose") -> "Pose":
        return Pose(self.R @ other.R, self.R @ other.t + self.t)

    def inverse(self) -> "Pose":
        Rt = self.R.T
        return Pose(Rt, -Rt @ self.t)

    def exp_tangent(self, delta: np.ndarray) -> "Pose":
        dt, dw = delta[:3], delta[3:]
        return Pose(self.R @ so3_exp(dw), self.t + self.R @ dt)


def pose_residual(est: Pose, true: Pose) -> np.ndarray:
    """left-invariant tangent residual log(est^{-1} * true) = [dt, dtheta]."""
    rel = est.inverse().compose(true)
    return np.concatenate([rel.t, so3_log(rel.R)])


# ==================== 1. 位姿信念：SE(3) 切空间高斯 + 熵 ====================

@dataclass
class PoseBelief:
    mean: Pose
    cov: np.ndarray  # 6x6, order [translation, rotation]

    def entropy(self) -> float:
        sign, logdet = np.linalg.slogdet(self.cov)
        d = 6
        return float(0.5 * (d * np.log(2 * np.pi * np.e) + logdet))

    def translation_std(self) -> float:
        return float(np.sqrt(np.trace(self.cov[:3, :3])))

    def rotation_std(self) -> float:
        return float(np.sqrt(np.trace(self.cov[3:, 3:])))

    def grasp_axis_std(self, axis_unit: np.ndarray) -> float:
        a = axis_unit / np.linalg.norm(axis_unit)
        return float(np.sqrt(a @ self.cov[:3, :3] @ a + a @ self.cov[3:, 3:] @ a))

    def update(self, z_pose: Pose, R_meas: np.ndarray) -> Tuple[np.ndarray, float]:
        """EKF on SE(3): direct pose measurement, residual in current body frame."""
        nu = pose_residual(self.mean, z_pose)
        S = self.cov + R_meas
        K = self.cov @ np.linalg.inv(S)
        self.mean = self.mean.exp_tangent(K @ nu)
        self.cov = (np.eye(6) - K) @ self.cov
        self.cov = 0.5 * (self.cov + self.cov.T)
        nis = float(nu @ np.linalg.solve(S, nu))
        return nu, nis


# ==================== 2. 自适应保形门控（ACI，无真值在线门控用 NIS） ====================

class AdaptiveConformalGate:
    """对 6-DOF 位姿 innovation 的 NIS 做在线分位数跟踪。

    score = nu^T S^{-1} nu；若 score > q 则判为「位姿不可信」。
    ACI 更新: q <- q + gamma * (alpha - err) * scale，使长期误覆盖率趋近 alpha。
    """

    def __init__(self, alpha: float = 0.1, gamma: float = 0.05,
                 q_init: float = 12.592, q_min: float = 1.0):
        self.alpha = alpha
        self.gamma = gamma
        self.q = q_init
        self.q_min = q_min
        self.scores: List[float] = []
        self.flagged: List[bool] = []

    def score(self, nu: np.ndarray, S: np.ndarray) -> float:
        return float(nu @ np.linalg.solve(S, nu))

    def step(self, nu: np.ndarray, S: np.ndarray) -> Tuple[bool, float]:
        s = self.score(nu, S)
        flagged = s > self.q
        err = 1.0 if flagged else 0.0
        # ACI: q_{t+1} = q_t * exp(gamma * (err - alpha))，err=1 表示误覆盖
        self.q = max(self.q_min, self.q * float(np.exp(self.gamma * (err - self.alpha))))
        self.scores.append(s)
        self.flagged.append(flagged)
        return flagged, s

    def coverage(self) -> float:
        return 1.0 - float(np.mean(self.flagged)) if self.flagged else 1.0


# ==================== 3. 主动视点规划（机械臂运动学可达 + 信息增益） ====================

@dataclass
class Viewpoint:
    name: str
    reach_cost: float          # 机械臂运动/避障代价
    reachable: bool = True
    sigma_t: float = 0.01      # 该视点下单轴平移量测噪声
    sigma_r: float = 0.01      # 该视点下单轴旋转量测噪声


class ActiveViewPlanner:
    """D-最优下一最佳视角：最大化期望熵减 - 代价。"""

    def __init__(self, lambda_cost: float = 0.6):
        self.lambda_cost = lambda_cost

    @staticmethod
    def expected_info_gain(belief: PoseBelief, vp: Viewpoint) -> float:
        R = np.diag([vp.sigma_t ** 2] * 3 + [vp.sigma_r ** 2] * 3)
        info = np.linalg.inv(belief.cov) + np.linalg.inv(R)
        cov_post = np.linalg.inv(info)
        _, ld_pre = np.linalg.slogdet(belief.cov)
        _, ld_post = np.linalg.slogdet(cov_post)
        return float(0.5 * (ld_pre - ld_post))

    def select(self, belief: PoseBelief,
               viewpoints: List[Viewpoint]) -> Tuple[Optional[Viewpoint], float]:
        best, best_u = None, -1e9
        for vp in viewpoints:
            if not vp.reachable:
                continue
            ig = self.expected_info_gain(belief, vp)
            u = ig - self.lambda_cost * vp.reach_cost
            if u > best_u:
                best, best_u = vp, u
        return best, best_u


# ==================== 4. 不确定性感知材料选型（承袭第 2 轮） ====================

@dataclass
class Material:
    name: str
    kind: str
    energy: float
    risk: float
    fto: bool
    applies_to: set
    sigma_tol_t: float = 0.05   # 允许的最大平移不确定度
    sigma_tol_r: float = 0.08   # 允许的最大旋转不确定度
    switch_cost: float = 0.4


class UncertaintyAwareMaterialSelector:
    def __init__(self, materials: List[Material], base_margin: float = 0.95,
                 kappa_unc: float = 6.0, lambda_energy: float = 1.0,
                 lambda_risk: float = 2.0, lambda_switch: float = 0.5,
                 safety_margin: float = 0.30):
        self.materials = materials
        self.base_margin = base_margin
        self.kappa_unc = kappa_unc
        self.lambda_energy = lambda_energy
        self.lambda_risk = lambda_risk
        self.lambda_switch = lambda_switch
        self.safety_margin = safety_margin
        self.last: Optional[Material] = None

    def effective_margin(self, m: Material, belief: PoseBelief,
                         grasp_axis: np.ndarray) -> float:
        unc_t = belief.translation_std()
        unc_r = belief.rotation_std()
        axis_unc = belief.grasp_axis_std(grasp_axis)
        pen = (self.kappa_unc * (unc_t + 0.5 * unc_r + axis_unc)
               + 0.1 * m.risk + 0.15 * belief.translation_std() / max(m.sigma_tol_t, 1e-6))
        return float(max(0.0, min(1.0, self.base_margin - pen)))

    def select(self, chunk_type: str, belief: PoseBelief, affect_boost: float,
               grasp_axis: np.ndarray) -> Tuple[Optional[Material], float, List[Tuple[Material, float]]]:
        req = self.safety_margin + affect_boost
        # 不确定性门控：超过材料级容差直接判不可行（触发 refine chunk 而非硬选）
        cands: List[Tuple[Material, float]] = []
        for m in self.materials:
            if chunk_type not in m.applies_to and "any" not in m.applies_to:
                continue
            if not m.fto:
                continue
            if (belief.translation_std() > m.sigma_tol_t
                    or belief.rotation_std() > m.sigma_tol_r):
                continue
            marg = self.effective_margin(m, belief, grasp_axis)
            if marg < req:
                continue
            sw = m.switch_cost if (self.last is not None and self.last.name != m.name) else 0.0
            cost = (self.lambda_energy * m.energy
                    + self.lambda_risk * m.risk * (1.0 - marg)
                    + self.lambda_switch * sw)
            cands.append((m, cost))
        if not cands:
            return None, float("inf"), []
        cands.sort(key=lambda x: x[1])
        best, best_cost = cands[0]
        self.last = best
        return best, best_cost, cands


# ==================== 5. 信念 PBRS 奖励 ====================

def belief_pbrs_reward(base_reward: float, belief_pre: PoseBelief,
                       belief_post: PoseBelief, gamma: float = 0.99,
                       lambda_h: float = 0.2) -> Tuple[float, float]:
    """Φ(b) = -lambda_h * H(b)；r' = r + gamma*Φ(b') - Φ(b)。"""
    phi_pre = -lambda_h * belief_pre.entropy()
    phi_post = -lambda_h * belief_post.entropy()
    shaping = gamma * phi_post - phi_pre
    return base_reward + shaping, shaping


# ==================== 6. 不确定性门控的块控制器 ====================

@dataclass
class Chunk:
    name: str
    chunk_type: str
    required: bool = True


class PoseAwareChunkController:
    """把位姿信念、保形门控、主动视角、材料选型接入第 2 轮块级控制器。"""

    def __init__(self, material_selector: UncertaintyAwareMaterialSelector,
                 planner: ActiveViewPlanner,
                 gate: AdaptiveConformalGate,
                 tau_t: float = 0.03, tau_r: float = 0.05):
        self.selector = material_selector
        self.planner = planner
        self.gate = gate
        self.tau_t = tau_t
        self.tau_r = tau_r
        self.chunks: List[Chunk] = []
        self.idx = 0
        self.refine_count = 0
        self.log: List[Dict] = []

    def plan(self, task_chunks: List[Chunk]) -> None:
        self.chunks = [Chunk(c.name, c.chunk_type) for c in task_chunks]
        self.idx = 0

    def need_pose_refine(self, belief: PoseBelief, gate_flagged: bool) -> Tuple[bool, str]:
        if gate_flagged:
            return True, "aci_gate"
        if belief.translation_std() > self.tau_t:
            return True, "trans_unc"
        if belief.rotation_std() > self.tau_r:
            return True, "rot_unc"
        return False, "ok"

    def maybe_insert_refine(self, belief: PoseBelief, affected_pose: Pose,
                            R_meas: np.ndarray, flagged: bool,
                            reason: str) -> PoseBelief:
        """执行一次主动视角位姿精化（refine chunk），并更新块序列。"""
        vp, _ = self.planner.select(belief, self._candidate_views(affected_pose))
        if vp is None:
            return belief
        self.refine_count += 1
        R_v = np.diag([vp.sigma_t ** 2] * 3 + [vp.sigma_r ** 2] * 3)
        # 模拟该视点下的量测：以当前均值为准叠加噪声
        rng = np.random.default_rng(self.refine_count)
        z = belief.mean.exp_tangent(rng.normal(0.0, 0.0, 6))
        # 生成噪声量测
        noise = np.concatenate([rng.normal(0, vp.sigma_t, 3), rng.normal(0, vp.sigma_r, 3)])
        z = belief.mean.exp_tangent(noise)
        belief.update(z, R_v)
        return belief

    @staticmethod
    def _candidate_views(pose: Pose) -> List[Viewpoint]:
        return [
            Viewpoint("front_close", reach_cost=0.2, reachable=True, sigma_t=0.004, sigma_r=0.006),
            Viewpoint("top", reach_cost=0.6, reachable=True, sigma_t=0.008, sigma_r=0.01),
            Viewpoint("side_behind", reach_cost=0.9, reachable=False, sigma_t=0.003, sigma_r=0.004),
            Viewpoint("far_oblique", reach_cost=1.2, reachable=True, sigma_t=0.02, sigma_r=0.03),
        ]

    def select_material(self, chunk: Chunk, belief: PoseBelief,
                        affect_boost: float, grasp_axis: np.ndarray):
        return self.selector.select(chunk.chunk_type, belief, affect_boost, grasp_axis)

    def advance(self) -> None:
        self.idx += 1

    def done(self) -> bool:
        return self.idx >= len(self.chunks)


# ==================== 7. 合成演示与自检 ====================

def _true_pose(seed: int = 0) -> Pose:
    rng = np.random.default_rng(seed)
    R = so3_exp(rng.normal(0, 0.2, 3))
    t = np.array([0.45, 0.02, 0.30]) + rng.normal(0, 0.02, 3)
    return Pose(R, t)


def demo_belief_and_conformal() -> None:
    print("=" * 72)
    print("[Demo 1] SE(3) 位姿信念：多视点观测降低熵与不确定度")
    true = _true_pose(0)
    prior_std = np.diag([0.04] * 3 + [0.08] * 3) ** 2
    init_noise = np.array([0.03, -0.02, 0.01, 0.04, -0.03, 0.02])
    belief = PoseBelief(true.exp_tangent(init_noise), prior_std)
    h0 = belief.entropy()
    print(f"  prior: trans_std={belief.translation_std():.4f} m, "
          f"rot_std={belief.rotation_std():.4f} rad, H={h0:.3f}")
    rng = np.random.default_rng(1)
    for k in range(4):
        R_m = np.diag([0.01] * 3 + [0.015] * 3) ** 2
        noise = np.concatenate([rng.normal(0, 0.01, 3), rng.normal(0, 0.015, 3)])
        z = true.exp_tangent(noise)
        _, nis = belief.update(z, R_m)
        print(f"  obs#{k+1}: trans_std={belief.translation_std():.4f} m, "
              f"rot_std={belief.rotation_std():.4f} rad, H={belief.entropy():.3f}, NIS={nis:.2f}")

    print("=" * 72)
    print("[Demo 2] 自适应保形门控：协方差失配下覆盖率的在线矫正")
    rng = np.random.default_rng(42)
    gate = AdaptiveConformalGate(alpha=0.1, gamma=0.05, q_init=12.592)
    # 前 60% 协方差匹配（σ 比例 1.0），后 40% 噪声放大 3 倍（漏标定）
    cov = np.diag([0.02 ** 2] * 3 + [0.03 ** 2] * 3)
    R_m = np.diag([0.01 ** 2] * 3 + [0.015 ** 2] * 3)
    S_true = cov + R_m
    for step in range(900):
        scale = 1.0 if step < 300 else 3.0  # 300 步后噪声放大 3 倍
        nu = rng.multivariate_normal(np.zeros(6), scale ** 2 * S_true)
        gate.step(nu, S_true)  # 仍按未放大的 S 计算 NIS -> 失配
    first = gate.flagged[:300]
    second = gate.flagged[300:]
    tail = gate.flagged[-200:]
    print(f"  matched regime miscoverage={np.mean(first):.3f} (target 0.100)")
    print(f"  shifted regime all miscoverage={np.mean(second):.3f} (target 0.100)")
    print(f"  shifted regime tail-200 miscoverage={np.mean(tail):.3f} (target 0.100)")
    print(f"  final q={gate.q:.2f} (matched chi2_0.9(6)=12.59, shifted ~9x=113.3)")


def demo_active_view() -> None:
    print("=" * 72)
    print("[Demo 3] 主动视点规划：信息增益 - 机械臂可达代价")
    belief = PoseBelief(_true_pose(0), np.diag([0.05 ** 2] * 3 + [0.10 ** 2] * 3))
    planner = ActiveViewPlanner(lambda_cost=0.6)
    views = PoseAwareChunkController._candidate_views(belief.mean)
    for vp in views:
        ig = planner.expected_info_gain(belief, vp)
        print(f"  {vp.name:<12s} reachable={vp.reachable!s:<5s} "
              f"IG={ig:.3f} cost={vp.reach_cost:.1f} util={ig - planner.lambda_cost*vp.reach_cost:.3f}")
    best, u = planner.select(belief, views)
    print(f"  selected={best.name if best else None} utility={u:.3f}")


def demo_material_with_uncertainty() -> None:
    print("=" * 72)
    print("[Demo 4] 不确定性感知选材：高不确定度触发精化，而非勉强选材")
    mats = [
        Material("soft_gripper", "gripper", 0.4, 0.2, True, {"grasp", "place", "any"},
                 sigma_tol_t=0.04, sigma_tol_r=0.06, switch_cost=0.8),
        Material("hard_gripper", "gripper", 0.6, 0.4, True, {"grasp", "place", "any"},
                 sigma_tol_t=0.01, sigma_tol_r=0.015, switch_cost=0.5),
        Material("magnetic_gripper", "gripper", 0.3, 0.3, False, {"grasp", "place"},
                 sigma_tol_t=0.05, sigma_tol_r=0.08, switch_cost=0.4),
    ]
    sel = UncertaintyAwareMaterialSelector(mats)
    axis = np.array([1.0, 0.0, 0.0])
    high = PoseBelief(_true_pose(0), np.diag([0.05 ** 2] * 3 + [0.08 ** 2] * 3))
    low = PoseBelief(_true_pose(0), np.diag([0.008 ** 2] * 3 + [0.012 ** 2] * 3))
    for tag, b in (("high_unc", high), ("refined_low_unc", low)):
        m, cost, _ = sel.select("grasp", b, affect_boost=0.05, grasp_axis=axis)
        print(f"  {tag:<16s} trans_std={b.translation_std():.4f} "
              f"-> selected={m.name if m else None} cost={cost:.3f}")
    # 强制高不确定度 + 焦虑人像：要求更严，应回退为 refine 触发
    mid = PoseBelief(_true_pose(0), np.diag([0.018 ** 2] * 3 + [0.023 ** 2] * 3))
    m_calm, _, _ = sel.select("grasp", mid, affect_boost=0.0, grasp_axis=axis)
    m_anx, _, _ = sel.select("grasp", mid, affect_boost=0.18, grasp_axis=axis)
    print(f"  mid_unc_calm     -> selected={m_calm.name if m_calm else None}")
    print(f"  mid_unc_anxious  -> selected={m_anx.name if m_anx else None} (None 表示触发 pose_refine)")


def demo_full_episode() -> None:
    print("=" * 72)
    print("[Demo 5] 块级闭环：位姿门控 + 主动精化 + 选材 + 信念 PBRS")
    mats = [
        Material("soft_gripper", "gripper", 0.4, 0.2, True, {"grasp", "place", "any"},
                 sigma_tol_t=0.04, sigma_tol_r=0.06, switch_cost=0.8),
        Material("hard_gripper", "gripper", 0.6, 0.4, True, {"grasp", "place", "any"},
                 sigma_tol_t=0.01, sigma_tol_r=0.015, switch_cost=0.5),
    ]
    rng = np.random.default_rng(7)
    true = _true_pose(3)
    init_noise = np.array([0.05, -0.04, 0.03, 0.06, -0.05, 0.04])
    belief = PoseBelief(true.exp_tangent(init_noise),
                        np.diag([0.04 ** 2] * 3 + [0.07 ** 2] * 3))
    ctrl = PoseAwareChunkController(
        UncertaintyAwareMaterialSelector(mats),
        ActiveViewPlanner(lambda_cost=0.6),
        AdaptiveConformalGate(alpha=0.1, gamma=0.05),
        tau_t=0.06, tau_r=0.08,
    )
    ctrl.plan([Chunk("c0_approach", "approach"), Chunk("c1_grasp", "grasp"),
               Chunk("c2_place", "place")])
    axis = np.array([1.0, 0.0, 0.0])
    total_reward = 0.0
    refinements_this_chunk = 0
    while not ctrl.done():
        chunk = ctrl.chunks[ctrl.idx]
        b_pre = PoseBelief(belief.mean, belief.cov.copy())
        R_m = np.diag([0.015 ** 2] * 3 + [0.02 ** 2] * 3)
        noise = np.concatenate([rng.normal(0, 0.015, 3), rng.normal(0, 0.02, 3)])
        z = true.exp_tangent(noise)
        nu, nis = belief.update(z, R_m)
        flagged, _ = ctrl.gate.step(nu, belief.cov + R_m)
        need, reason = ctrl.need_pose_refine(belief, flagged)
        if need and refinements_this_chunk < 2:
            refinements_this_chunk += 1
            belief = ctrl.maybe_insert_refine(belief, true, R_m, flagged, reason)
            b_post = PoseBelief(belief.mean, belief.cov.copy())
            r, shaping = belief_pbrs_reward(0.0, b_pre, b_post)
            total_reward += r
            ctrl.log.append({
                "chunk": "pose_refine", "reason": reason,
                "mat": None, "r": round(r, 3),
                "shaping": round(shaping, 4), "H": round(belief.entropy(), 3),
            })
            continue  # 不推进块索引，精化后重试当前块
        mat, cost, _ = ctrl.select_material(chunk, belief, 0.05, axis)
        base_r = 1.0 if mat is not None else 0.0
        r, shaping = belief_pbrs_reward(base_r, b_pre, belief)
        total_reward += r
        ctrl.log.append({
            "chunk": chunk.name, "reason": reason if need else "ok",
            "mat": mat.name if mat else None, "r": round(r, 3),
            "shaping": round(shaping, 4), "H": round(belief.entropy(), 3),
        })
        refinements_this_chunk = 0
        ctrl.advance()
    for row in ctrl.log:
        print(f"  {row['chunk']:<12s} reason={row['reason']:<11s} "
              f"mat={str(row['mat']):<12s} H={row['H']:<7.3f} r={row['r']:.3f} shape={row['shaping']:.4f}")
    print(f"  refine_chunks={ctrl.refine_count}, total_shaped_reward={total_reward:.3f}")


if __name__ == "__main__":
    demo_belief_and_conformal()
    demo_active_view()
    demo_material_with_uncertainty()
    demo_full_episode()
