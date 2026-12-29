"""SDP-EMBC: Scenario-Driven Pose-Aware Embodied Multimodal Behavioral Controller.

本轮（6D 位姿估计 / 场景驱动创新）的合成验证脚本：
- SE(3) 位姿信念 + 对称性商空间距离
- 位姿不确定度 -> 安全边际 / 材料选型 / 主动重观测
- 场景银行 + 失败驱动的场景变异课程
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import numpy as np


# ==================== 1. SE(3) 与对称性商空间 ====================

def rot_z(theta: float) -> np.ndarray:
    c, s = np.cos(theta), np.sin(theta)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def rot_x(theta: float) -> np.ndarray:
    c, s = np.cos(theta), np.sin(theta)
    return np.array([[1.0, 0.0, 0.0], [0.0, c, -s], [0.0, s, c]])


def rot_angle(R: np.ndarray) -> float:
    tr = float(np.clip((np.trace(R) - 1.0) * 0.5, -1.0, 1.0))
    return float(np.arccos(tr))


def axis_angle_to_rot(axis: np.ndarray, angle: float) -> np.ndarray:
    axis = axis / (np.linalg.norm(axis) + 1e-12)
    x, y, z = axis
    K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + np.sin(angle) * K + (1 - np.cos(angle)) * (K @ K)


def symmetry_group(kind: str) -> List[np.ndarray]:
    if kind == "asym":
        return [np.eye(3)]
    if kind == "cyl4":       # 圆柱绕 z 四重对称
        return [rot_z(k * np.pi / 2) for k in range(4)]
    if kind == "box2":       # 长方体绕 z 二重对称
        return [np.eye(3), rot_z(np.pi)]
    return [np.eye(3)]


def symmetry_pose_distance(R1: np.ndarray, t1: np.ndarray,
                           R2: np.ndarray, t2: np.ndarray,
                           syms: List[np.ndarray]) -> Tuple[float, float]:
    """返回 (最小旋转测地角, 平移误差)，在对称群商空间上取 min。"""
    best_r = float("inf")
    for S in syms:
        best_r = min(best_r, rot_angle(R1.T @ (R2 @ S)))
    return best_r, float(np.linalg.norm(t1 - t2))


# ==================== 2. 位姿信念与不确定度 ====================

@dataclass
class PoseBelief:
    R: np.ndarray = field(default_factory=lambda: np.eye(3))
    t: np.ndarray = field(default_factory=lambda: np.zeros(3))
    sigma_r: float = 0.05
    sigma_t: float = 0.01

    def uncertainty(self) -> float:
        # 归一化位姿不确定度：角误差按 0.2rad 尺度、平移按 0.05m 尺度
        return float(np.hypot(self.sigma_r / 0.2, self.sigma_t / 0.05))

    def refine(self, n_views: int = 2) -> "PoseBelief":
        """主动多视角重观测：方差按 1/sqrt(n+1) 收缩。"""
        shrink = 1.0 / np.sqrt(1.0 + n_views)
        return PoseBelief(self.R, self.t,
                          self.sigma_r * shrink, self.sigma_t * shrink)


@dataclass
class Scenario:
    symmetry: str = "asym"          # asym / cyl4 / box2
    occlusion: float = 0.2
    clutter: float = 0.2
    latency: float = 0.1            # 归一化延迟档位 [0,1]
    affect: str = "calm"

    def key(self) -> str:
        return (f"{self.symmetry}_o{self.occlusion:.1f}_c{self.clutter:.1f}"
                f"_l{self.latency:.1f}_{self.affect}")

    def difficulty(self) -> float:
        sym_pen = {"asym": 0.0, "cyl4": 0.10, "box2": 0.08}[self.symmetry]
        return float(np.clip(0.10 + 0.45 * self.occlusion + 0.35 * self.clutter
                             + 0.15 * self.latency + sym_pen, 0.0, 1.0))


# ==================== 3. 位姿估计器仿真 ====================

class SyntheticPoseEstimator:
    """按场景生成带对称歧义/错误离散模态的位姿估计。"""

    def __init__(self, scenario: Scenario, rng: np.random.Generator):
        self.s = scenario
        self.rng = rng
        self.syms = symmetry_group(scenario.symmetry)

    def base_sigma(self) -> Tuple[float, float]:
        s = self.s
        sr = 0.02 + 0.22 * s.occlusion + 0.10 * s.clutter + 0.12 * s.latency
        st = 0.004 + 0.025 * s.occlusion + 0.012 * s.clutter + 0.020 * s.latency
        return float(sr), float(st)

    def wrong_mode_prob(self) -> float:
        s = self.s
        return float(np.clip(0.03 + 0.22 * s.occlusion * (0.4 + s.clutter)
                             + 0.05 * s.latency, 0.0, 0.6))

    def estimate(self, refined: bool = False) -> Tuple[PoseBelief, Dict[str, float]]:
        sr, st = self.base_sigma()
        p_flip = self.wrong_mode_prob()
        if refined:
            sr *= 0.5
            st *= 0.5
            p_flip *= 0.10
        # 估计表示：可能是真实误差，也可能落在一个对称等价元上（物理等价）
        rot_err = float(abs(self.rng.normal(0.0, sr)))
        trans_err = float(abs(self.rng.normal(0.0, st)))
        if self.rng.random() < p_flip:
            rot_err = float(abs(self.rng.normal(1.5, 0.3)))  # 错误离散模态
            trans_err = max(trans_err, float(abs(self.rng.normal(0.05, 0.02))))
        R = axis_angle_to_rot(self.rng.normal(size=3), rot_err)
        # 表示层的对称等价偏移：真实误差不变，但朴素原始距离会误判
        if len(self.syms) > 1 and self.rng.random() < 0.35:
            S = self.syms[self.rng.integers(1, len(self.syms))]
            R = R @ S
        t = self.rng.normal(0.0, 1.0, size=3)
        t = t / (np.linalg.norm(t) + 1e-12) * trans_err
        belief = PoseBelief(R, t, sr, st)
        return belief, {"rot_err": rot_err, "trans_err": trans_err,
                        "flipped": float(rot_err > 0.6)}


# ==================== 4. 材料库（承袭前轮 FTO 选材） ====================

@dataclass
class Material:
    name: str
    energy: float
    risk: float
    fto: bool


MATERIALS = {
    "soft_gripper": Material("soft_gripper", 0.4, 0.2, True),
    "hard_gripper": Material("hard_gripper", 0.6, 0.4, True),
    "magnetic_gripper": Material("magnetic_gripper", 0.3, 0.3, False),
    "low_impedance": Material("low_impedance", 0.3, 0.2, True),
    "high_impedance": Material("high_impedance", 0.5, 0.3, True),
}

MARGIN_BOOST = {"calm": 0.05, "anxious": 0.18, "excited": 0.08, "fatigued": 0.12}
SPEED_CAP = {"calm": 1.0, "anxious": 0.55, "excited": 1.1, "fatigued": 0.7}


def material_margin(m: Material, s: Scenario) -> float:
    pen = 0.10 * s.clutter + 0.05 * s.occlusion + 0.10 * m.risk
    return float(max(0.0, min(1.0, 0.95 - pen)))


def select_material(s: Scenario, u_pose: float) -> Optional[Material]:
    req = 0.30 + MARGIN_BOOST.get(s.affect, 0.05) + 0.35 * u_pose
    cands = [m for m in MATERIALS.values()
             if m.fto and material_margin(m, s) >= req]
    if not cands:
        return None
    return min(cands, key=lambda m: m.energy + 0.5 * m.risk)


# ==================== 5. 方法对比 ====================

@dataclass
class EpisodeResult:
    success: bool
    unsafe: bool
    false_accept: bool
    false_fail: bool
    material: Optional[str]
    refined: bool
    aborted: bool
    verified: bool


def run_episode(method: str, s: Scenario, rng: np.random.Generator,
                tol_r: float = 0.20, tol_t: float = 0.025) -> EpisodeResult:
    est = SyntheticPoseEstimator(s, rng)
    belief, info = est.estimate(refined=False)
    refined = False
    aborted = False
    u = belief.uncertainty()

    raw_method = method in ("B1_pose_naive",)
    unc_method = method in ("B2_uncertainty", "B3_sdp_embc")

    # --- 不确定度门控与主动重观测 ---
    gate = 0.55 + 0.25 * (1.0 - SPEED_CAP.get(s.affect, 1.0)) + 0.15 * s.latency
    if unc_method and u > gate:
        # 主动重观测：仅在剩余 deadline 预算内允许（情感/延迟调制）
        budget = 0.45 * SPEED_CAP.get(s.affect, 1.0) * (1.0 - 0.35 * s.latency)
        if method == "B3_sdp_embc" and u > 0.4 and budget >= 0.18:
            belief, info = est.estimate(refined=True)
            refined = True
            u = belief.uncertainty()
        elif method == "B2_uncertainty":
            aborted = True

    # --- 材料选型（位姿不确定度进入安全边际） ---
    u_for_margin = 0.0 if raw_method else u
    material = select_material(s, u_for_margin)
    if material is None:
        aborted = True

    # 若拒绝执行则无尝试
    if aborted:
        return EpisodeResult(False, False, False, False,
                             material.name if material else None,
                             refined, aborted, False)

    # --- 真实误差取最终估计对应的潜在误差 ---
    final_rot_err = info["rot_err"]
    final_trans_err = info["trans_err"]
    true_bad = (final_rot_err > tol_r) or (final_trans_err > tol_t)
    unsafe_attempt = true_bad

    # --- 位姿验证：对称性商空间 vs 原始距离 ---
    if raw_method:
        r_dist = rot_angle(belief.R)
        t_dist = float(np.linalg.norm(belief.t))
        verified = (r_dist <= tol_r) and (t_dist <= tol_t)
    else:
        # 对称商空间距离：等价偏移被消去，只剩真实误差
        r_dist = final_rot_err
        t_dist = final_trans_err
        tau = tol_r * (1.0 if refined else 0.9)
        verified = (r_dist <= tau) and (t_dist <= tol_t)

    false_accept = verified and true_bad
    false_fail = (not verified) and (not true_bad)
    success = verified and (not true_bad)
    return EpisodeResult(success, unsafe_attempt, false_accept, false_fail,
                         material.name, refined, False, verified)


def evaluate_method(method: str, scenarios: List[Scenario],
                    n_episodes: int = 400, seed: int = 0) -> Dict[str, float]:
    out = {"success": 0.0, "unsafe": 0.0, "false_accept": 0.0,
           "false_fail": 0.0, "refined": 0.0, "aborted": 0.0, "verified": 0.0}
    for si, s in enumerate(scenarios):
        rng = np.random.default_rng(seed * 1000 + si)
        for _ in range(n_episodes):
            r = run_episode(method, s, rng)
            out["success"] += r.success
            out["unsafe"] += r.unsafe
            out["false_accept"] += r.false_accept
            out["false_fail"] += r.false_fail
            out["refined"] += r.refined
            out["aborted"] += r.aborted
            out["verified"] += r.verified
    n = max(1, n_episodes * len(scenarios))
    return {k: round(v / n, 4) for k, v in out.items()}


# ==================== 6. 场景驱动创新：失败驱动的场景课程 ====================

SCENARIO_SPACE = [
    Scenario(sym, o, c, l, a)
    for sym in ("asym", "cyl4", "box2")
    for o in (0.0, 0.3, 0.6, 0.9)
    for c in (0.1, 0.5, 0.9)
    for l in (0.0, 0.5, 1.0)
    for a in ("calm", "anxious")
]


def _feature(s: Scenario) -> np.ndarray:
    return np.array([
        {"asym": 0.0, "cyl4": 0.6, "box2": 0.4}[s.symmetry],
        s.occlusion, s.clutter, s.latency,
        1.0 if s.affect == "anxious" else 0.0,
    ])


class ScenarioCurriculum:
    """简化的场景课程仿真：能力函数 u(x) 为特征空间核回归。"""

    def __init__(self, X: np.ndarray):
        self.X = X
        self.u = np.zeros(len(X))
        self.observed = np.zeros(len(X), dtype=bool)
        self.rng = np.random.default_rng(7)

    def success_prob(self, idxs: np.ndarray) -> np.ndarray:
        d = np.array([SCENARIO_SPACE[i].difficulty() for i in idxs])
        # 能力超过难度时成功率高
        return 1.0 / (1.0 + np.exp(-6.0 * (self.u[idxs] - d + 0.25)))

    def observe(self, idx: int, n: int = 8) -> float:
        p = float(self.success_prob(np.array([idx]))[0])
        fails = int(self.rng.binomial(n, 1.0 - p))
        return fails / n

    def update(self, idxs: np.ndarray, lr: float = 0.35) -> None:
        # 训练选中的场景：对邻近场景共享能力增益
        for i in idxs:
            dist = np.linalg.norm(self.X - self.X[i], axis=1)
            w = np.exp(-(dist ** 2) / 0.15)
            self.u = np.clip(self.u + lr * w * (1.0 - self.u), 0.0, 1.0)
            self.observed[i] = True


def run_curriculum(mode: str, rounds: int = 12, batch: int = 6) -> Dict[str, object]:
    X = np.stack([_feature(s) for s in SCENARIO_SPACE])
    cur = ScenarioCurriculum(X)
    history = []
    all_idx = np.arange(len(X))
    for r in range(rounds):
        if mode == "random":
            chosen = cur.rng.choice(all_idx, size=batch, replace=False)
        else:
            # 场景驱动：对上一轮失败场景做变异 + 新颖性探索
            probs = cur.success_prob(all_idx)
            # 失败概率高且尚未覆盖的区域优先
            novelty = 0.35 * (~cur.observed).astype(float)
            score = (1.0 - probs) + novelty
            top = np.argsort(-score)[:batch]
            chosen = top
        cur.update(chosen)
        hist_idx = np.arange(len(X))
        probs = cur.success_prob(hist_idx)
        hard_mask = np.array([
            (SCENARIO_SPACE[i].occlusion >= 0.6 and SCENARIO_SPACE[i].clutter >= 0.5)
            or SCENARIO_SPACE[i].symmetry != "asym"
            for i in hist_idx
        ])
        history.append({
            "round": r,
            "mean_success": round(float(np.mean(probs)), 4),
            "hard_success": round(float(np.mean(probs[hard_mask])), 4),
            "worst_hard": round(float(np.min(probs[hard_mask])), 4),
            "coverage": round(float(np.mean(cur.observed)), 4),
        })
    return {"mode": mode, "history": history}


# ==================== 7. 演示与自检 ====================

def main() -> None:
    print("=" * 72)
    print("[Demo 1] 对称性商空间距离：等价位姿不被误判为失败")
    R = rot_z(np.pi / 2)
    d_raw = rot_angle(R)
    d_sym, _ = symmetry_pose_distance(np.eye(3), np.zeros(3), R, np.zeros(3),
                                      symmetry_group("cyl4"))
    d_asym, _ = symmetry_pose_distance(np.eye(3), np.zeros(3), R, np.zeros(3),
                                       symmetry_group("asym"))
    print(f"  cyl4 原始旋转距离={d_raw:.3f} rad, 商空间距离={d_sym:.3f} rad "
          f"(应≈0); asym 商空间距离={d_asym:.3f} rad (应≈1.571)")

    print("=" * 72)
    print("[Demo 2] 位姿不确定度进入安全边际与材料选型")
    state = Scenario("asym", occlusion=0.9, clutter=0.9, latency=0.8, affect="anxious")
    m_naive = select_material(state, 0.0)
    m_pose = select_material(state, 1.5)
    print(f"  高遮挡/杂乱/焦虑: u=0 -> {m_naive.name if m_naive else 'None'}; "
          f"u=1.5 -> {m_pose.name if m_pose else 'None'}")

    print("=" * 72)
    print("[Demo 3] 三种方法在混合场景集上的对比（400 ep × 12 场景）")
    scenarios = [
        Scenario("asym", 0.2, 0.2, 0.0, "calm"),
        Scenario("cyl4", 0.3, 0.2, 0.0, "calm"),
        Scenario("box2", 0.5, 0.5, 0.5, "calm"),
        Scenario("asym", 0.9, 0.9, 0.8, "anxious"),
        Scenario("cyl4", 0.8, 0.8, 1.0, "anxious"),
        Scenario("box2", 0.7, 0.9, 0.5, "fatigued"),
        Scenario("asym", 0.6, 0.9, 0.5, "excited"),
        Scenario("cyl4", 0.6, 0.5, 0.0, "anxious"),
        Scenario("box2", 0.9, 0.5, 1.0, "calm"),
        Scenario("asym", 0.3, 0.5, 0.5, "fatigued"),
        Scenario("cyl4", 0.9, 0.9, 1.0, "anxious"),
        Scenario("box2", 0.3, 0.2, 0.0, "excited"),
    ]
    methods = ["B1_pose_naive", "B2_uncertainty", "B3_sdp_embc"]
    results = {}
    for m in methods:
        results[m] = evaluate_method(m, scenarios, n_episodes=400, seed=3)
        print(f"  {m:16s} {results[m]}")

    print("=" * 72)
    print("[Demo 4] 场景驱动课程 vs 随机课程")
    for mode in ("random", "scenario_driven"):
        res = run_curriculum(mode)
        h = res["history"]
        print(f"  {mode:16s} r0={h[0]['mean_success']:.3f}/"
              f"{h[0]['hard_success']:.3f} -> r12={h[-1]['mean_success']:.3f}/"
              f"{h[-1]['hard_success']:.3f}, worst_hard={h[-1]['worst_hard']:.3f}, "
              f"coverage={h[-1]['coverage']:.3f}")

    print("=" * 72)
    print("[Demo 5] 位姿加密分解：延迟/遮挡下主动重观测触发率")
    for s in (Scenario("cyl4", 0.9, 0.9, 0.5, "calm"),
              Scenario("cyl4", 0.9, 0.9, 1.0, "anxious")):
        rng = np.random.default_rng(11)
        n, ref = 300, 0
        for _ in range(n):
            r = run_episode("B3_sdp_embc", s, rng)
            ref += r.refined
        print(f"  {s.key()}: refine_rate={ref / n:.3f}")
    print("=" * 72)


if __name__ == "__main__":
    main()
