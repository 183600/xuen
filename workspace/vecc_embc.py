from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import numpy as np


# ==================== 1. 视觉编码器：潜变量 + 校准不确定度 ====================

@dataclass
class VisualObservation:
    features: np.ndarray          # 原始视觉特征（RGB-D + 手势/注视）
    view_id: int = 0
    occlusion: float = 0.0        # 0=无遮挡, 1=完全遮挡
    instruction: str = ""
    affordance_true: Optional[int] = None


@dataclass
class VisualCode:
    latent: np.ndarray            # z_t，多任务共享视觉潜变量
    probs: np.ndarray             # 可供性/意图分布
    uncertainty: float            # 熵归一化不确定度
    ood_score: float              # 能量/OOD 分数
    conformal_radius: float = 0.0


class VisualEncoder:
    """f_theta: 多视角观测 -> 共享潜变量 z + 可供性分布 + 不确定度 + OOD。"""

    def __init__(self, dim: int = 8, n_classes: int = 5, seed: int = 0):
        self.dim = dim
        self.n_classes = n_classes
        rng = np.random.default_rng(seed)
        q, _ = np.linalg.qr(rng.normal(0, 1.0, size=(dim, dim)))
        self.proj = q
        protos, _ = np.linalg.qr(rng.normal(0, 1.0, size=(n_classes, dim)).T)
        self.protos = protos.T[:n_classes]
        self.latent_protos = np.stack([self._latent(p) for p in self.protos])
        self.temperature = 4.0
        self.rng = np.random.default_rng(seed + 7)

    def _latent(self, x: np.ndarray) -> np.ndarray:
        h = self.proj @ x
        return h / (np.linalg.norm(h) + 1e-8)

    def encode(self, obs: VisualObservation) -> VisualCode:
        x = obs.features.astype(float) * (1.0 - 0.8 * obs.occlusion)
        if obs.occlusion > 0:
            x = x + self.rng.normal(0, 0.9 * obs.occlusion, size=self.dim)
        z = self._latent(x)
        logits = self.temperature * (self.latent_protos @ z)
        logits = logits - logits.max()
        p = np.exp(logits) / (np.exp(logits).sum() + 1e-8)
        ent = float(-(p * np.log(p + 1e-12)).sum() / np.log(self.n_classes))
        min_dist = float(np.min(np.linalg.norm(self.latent_protos - z, axis=1)))
        ood = float(np.clip((min_dist - 0.35) / 0.9, 0.0, 1.0))
        return VisualCode(z, p, ent, ood)


class ConformalCalibrator:
    """分裂共形校准：以 1-p_max 为非一致性分数给出覆盖半径。"""

    def __init__(self, alpha: float = 0.1):
        self.alpha = alpha
        self.q = 1.0

    @staticmethod
    def score(code: VisualCode, label: int) -> float:
        return float(1.0 - code.probs[label])

    def fit(self, scores: List[float]) -> float:
        n = len(scores)
        if n == 0:
            return 1.0
        k = int(np.ceil((n + 1) * (1.0 - self.alpha)))
        self.q = float(np.sort(scores)[min(k, n) - 1])
        return self.q

    def contains(self, code: VisualCode, cls: int) -> bool:
        return self.score(code, cls) <= self.q

    def predict_set(self, code: VisualCode) -> List[int]:
        return [c for c in range(code.probs.size) if self.contains(code, c)]

    def coverage(self, codes: List[VisualCode], labels: List[int]) -> float:
        if not codes:
            return 0.0
        hit = sum(1 for c, y in zip(codes, labels) if self.contains(c, y))
        return hit / len(codes)


# ==================== 2. 共享潜空间对齐与共同心智模型 ====================

@dataclass
class SharedBelief:
    latent: np.ndarray
    agreement: float              # 机器人与人类意图潜变量余弦一致度
    shared_uncertainty: float
    role: str                     # robot / shared / human


class SharedLatentAlignment:
    """双语/跨主体共享潜空间：对齐机器人视觉码与人类意图码。"""

    def __init__(self, align_gain: float = 0.6):
        self.align_gain = align_gain

    @staticmethod
    def cos(a: np.ndarray, b: np.ndarray) -> float:
        return float(np.dot(a, b) / ((np.linalg.norm(a) * np.linalg.norm(b)) + 1e-8))

    def update(self, z_robot: np.ndarray, z_human: np.ndarray,
               u_robot: float, u_human: float) -> SharedBelief:
        agreement = max(0.0, min(1.0, 0.5 * (self.cos(z_robot, z_human) + 1.0)))
        z_shared = self.align_gain * z_robot + (1.0 - self.align_gain) * z_human
        z_shared = z_shared / (np.linalg.norm(z_shared) + 1e-8)
        shared_u = float(1.0 - (1.0 - u_robot) * (1.0 - u_human))
        if shared_u > 0.65 or agreement < 0.45:
            role = "human"
        elif shared_u > 0.35 or agreement < 0.75:
            role = "shared"
        else:
            role = "robot"
        return SharedBelief(z_shared, agreement, shared_u, role)


# ==================== 3. 协同控制：权限仲裁 + 安全滤波 ====================

@dataclass
class ArbitrationState:
    uncertainty: float
    agreement: float
    human_intent_conf: float
    risk: float
    latency: float
    competence: float
    fatigue: float = 0.0

    def features(self) -> np.ndarray:
        return np.array([self.uncertainty, 1.0 - self.agreement,
                         1.0 - self.human_intent_conf, self.risk,
                         self.latency, 1.0 - self.competence, self.fatigue])


class AuthorityArbitrator:
    """学习/规则混合的权限仲裁：a∈[0,1] 为机器人控制份额。"""

    def __init__(self, w: Optional[np.ndarray] = None,
                 takeover_cost: float = 0.35, safe_limit: float = 1.0):
        # 权重：不确定度/分歧/风险/延迟降低机器人权限；人类置信/能力提高权限
        self.w = np.array([-2.2, -1.8, 1.6, -2.5, -0.8, 2.0, -1.5]) if w is None else w
        self.bias = 0.4
        self.takeover_cost = takeover_cost
        self.safe_limit = safe_limit

    def authority(self, s: ArbitrationState) -> float:
        return float(1.0 / (1.0 + np.exp(-(self.w @ s.features() + self.bias))))

    def blend(self, u_robot: float, u_human: float, a: float) -> float:
        return a * u_robot + (1.0 - a) * u_human

    def safety_filter(self, x: float, x_next: float, u: float,
                      dt: float = 0.1) -> Tuple[float, bool]:
        """一维安全区 |x|<=safe_limit 的简化 CBF 投影。"""
        if abs(x_next) > self.safe_limit:
            u_safe = np.clip(u - (x_next - np.sign(x_next) * self.safe_limit) / dt,
                             -1.0, 1.0)
            return float(u_safe), True
        return float(np.clip(u, -1.0, 1.0)), False

    def decide(self, s: ArbitrationState, u_robot: float, u_human: float) -> Dict[str, float]:
        a = self.authority(s)
        # 高 latent 分歧直接触发意图澄清/接管
        force_human = int(s.uncertainty > 0.72 or s.agreement < 0.35 or s.risk > 0.85)
        if force_human:
            a = 0.0
        return {"authority": a, "human_share": 1.0 - a,
                "u_cmd": self.blend(u_robot, u_human, a),
                "force_human": float(force_human)}


# ==================== 4. 主动视角规划 ====================

@dataclass
class ViewCandidate:
    view_id: int
    predicted_entropy: float
    motion_cost: float
    occlusion: float = 0.0


class ActiveViewPlanner:
    """以信息增益 - 运动代价选择下一视角，降低视觉编码器不确定度。"""

    def __init__(self, lambda_cost: float = 0.25):
        self.lambda_cost = lambda_cost

    def select(self, current_entropy: float,
               views: List[ViewCandidate]) -> Tuple[int, float]:
        best_id, best_gain = views[0].view_id, -1e9
        for v in views:
            info_gain = max(0.0, current_entropy - v.predicted_entropy)
            # 遮挡惩罚隐含在 predicted_entropy，另加运动代价
            score = info_gain - self.lambda_cost * v.motion_cost
            if score > best_gain:
                best_gain, best_id = score, v.view_id
        return best_id, float(best_gain)


# ==================== 5. 视觉门控块执行 + 验证 ====================

@dataclass
class Chunk:
    name: str
    chunk_type: str
    expected_affordance: int
    visual_required: bool = True
    passed: bool = False


class VisualGatedChunkController:
    """把视觉不确定度接入块提交：高不确定 -> 主动重观测；OOD -> 追问/降级。"""

    def __init__(self, encoder: VisualEncoder, calibrator: ConformalCalibrator,
                 alignment: SharedLatentAlignment, arbitrator: AuthorityArbitrator,
                 planner: ActiveViewPlanner,
                 u_reobserve: float = 0.45, ood_thresh: float = 0.55):
        self.encoder = encoder
        self.calibrator = calibrator
        self.alignment = alignment
        self.arbitrator = arbitrator
        self.planner = planner
        self.u_reobserve = u_reobserve
        self.ood_thresh = ood_thresh

    def verify_chunk(self, chunk: Chunk, obs: VisualObservation,
                     z_human: np.ndarray, u_human: float,
                     human_conf: float, risk: float, latency: float,
                     competence: float) -> Dict[str, object]:
        code = self.encoder.encode(obs)
        belief = self.alignment.update(code.latent, z_human,
                                       code.uncertainty, u_human)
        closure = self.calibrator.contains(code, chunk.expected_affordance)
        # 视觉门控逻辑
        if code.ood_score > self.ood_thresh:
            gate = "ASK_OR_HOLD"
        elif code.uncertainty > self.u_reobserve or not closure:
            gate = "REOBSERVE"
        else:
            gate = "COMMIT"
        ar_state = ArbitrationState(code.uncertainty, belief.agreement,
                                    human_conf, risk, latency, competence)
        arb = self.arbitrator.decide(ar_state, 0.8, -0.4)
        passed = gate == "COMMIT" and bool(closure)
        chunk.passed = passed
        return {"chunk": chunk.name, "gate": gate, "passed": passed,
                "uncertainty": round(code.uncertainty, 3),
                "ood": round(code.ood_score, 3),
                "conformal_contains": bool(closure),
                "agreement": round(belief.agreement, 3),
                "role": belief.role, "authority": round(arb["authority"], 3)}


# ==================== 6. 跨视角/跨指令块编码 ====================

class VisualBlockEncoder:
    def __init__(self, dim: int = 8, seed: int = 1):
        self.dim = dim
        rng = np.random.default_rng(seed)
        self.proto: Dict[str, np.ndarray] = {}
        self.rng = rng

    def encode(self, chunk_type: str, z_vis: np.ndarray,
               instruction_code: float, affect_off: float = 0.0) -> np.ndarray:
        if chunk_type not in self.proto:
            self.proto[chunk_type] = self.rng.normal(0, 0.5, size=self.dim)
        code = (self.proto[chunk_type]
                + 0.35 * z_vis
                + affect_off
                + 0.05 * np.sin(np.linspace(0, instruction_code, self.dim)))
        n = np.linalg.norm(code) + 1e-8
        return code / n


# ==================== 7. 合成自检 ====================

def _simulate_arbitration(n_steps: int = 400, seed: int = 3) -> Dict[str, float]:
    rng = np.random.default_rng(seed)
    arb = AuthorityArbitrator()
    # 一维协作任务：人类意图 x_target 在 [-0.8, 0.8]，机器人有偏观测
    x = 0.0
    x_target = 0.7
    human_intent = 0.8
    robot_bias = -0.5
    dt = 0.1
    violation = 0
    takeover = 0
    for t in range(n_steps):
        # 周期性地注入视觉退化/遮挡，模拟需要重新仲裁
        degraded = (t % 80) in range(30, 45)
        unc = 0.75 if degraded else 0.15
        agr = 0.30 if degraded else 0.92
        # 机器人命令：朝有偏目标；人类命令：朝真实目标（但可能有噪声）
        x_robot_est = x_target + robot_bias * (0.6 if degraded else 0.15)
        u_robot = float(np.clip(1.5 * (x_robot_est - x), -1, 1))
        u_human = float(np.clip(1.2 * (human_intent - x) + rng.normal(0, 0.05), -1, 1))
        s = ArbitrationState(unc, agr, 0.9, 0.2 + 0.3 * unc,
                             0.05, 0.8)
        d = arb.decide(s, u_robot, u_human)
        if d["force_human"] > 0.5:
            takeover += 1
        u = d["u_cmd"]
        x_next = x + u * dt
        u_safe, clipped = arb.safety_filter(x, x_next, u, dt)
        if clipped:
            violation += 1
        x = x + u_safe * dt
    return {"final_x": round(float(x), 3),
            "target": round(float(x_target), 3),
            "safety_violations": int(violation),
            "takeover_steps": int(takeover)}


def _fixed_authority_baseline(n_steps: int = 400, seed: int = 3) -> Dict[str, float]:
    rng = np.random.default_rng(seed)
    x = 0.0
    x_target = 0.7
    human_intent = 0.8
    robot_bias = -0.5
    dt = 0.1
    violation = 0
    for t in range(n_steps):
        degraded = (t % 80) in range(30, 45)
        x_robot_est = x_target + robot_bias * (0.6 if degraded else 0.15)
        u_robot = float(np.clip(1.5 * (x_robot_est - x), -1, 1))
        u_human = float(np.clip(1.2 * (human_intent - x) + rng.normal(0, 0.05), -1, 1))
        u = 0.85 * u_robot + 0.15 * u_human  # 固定权限，忽视不确定度
        x_next = x + u * dt
        if abs(x_next) > 1.0:
            violation += 1
            u = np.clip(u - (x_next - np.sign(x_next) * 1.0) / dt, -1, 1)
        x = x + u * dt
    return {"final_x": round(float(x), 3), "target": round(float(x_target), 3),
            "safety_violations": int(violation), "takeover_steps": 0}


def demo() -> None:
    rng = np.random.default_rng(0)
    print("=" * 72)
    print("[Demo 1] 视觉编码器 + 分裂共形校准（覆盖与 OOD）")
    enc = VisualEncoder(dim=8, n_classes=5, seed=0)
    cal = ConformalCalibrator(alpha=0.10)
    # 合成验证集：类中心加高斯扰动
    val_codes, val_labels = [], []
    for c in range(5):
        for _ in range(200):
            obs = VisualObservation(enc.protos[c] + rng.normal(0, 0.25, 8))
            val_codes.append(enc.encode(obs))
            val_labels.append(c)
    q = cal.fit([ConformalCalibrator.score(c, y) for c, y in zip(val_codes, val_labels)])
    val_cov = cal.coverage(val_codes, val_labels)
    test_codes, test_labels = [], []
    for c in range(5):
        for _ in range(100):
            obs = VisualObservation(enc.protos[c] + rng.normal(0, 0.25, 8))
            test_codes.append(enc.encode(obs))
            test_labels.append(c)
    test_cov = cal.coverage(test_codes, test_labels)
    print(f"  conformal_q={q:.3f} val_cov={val_cov:.3f} test_cov={test_cov:.3f} (target>=0.90)")
    ood_obs = VisualObservation(rng.normal(0, 1.0, 8) + 2.5)
    ood_code = enc.encode(ood_obs)
    print(f"  OOD score={ood_code.ood_score:.3f} uncertainty={ood_code.uncertainty:.3f}")

    print("=" * 72)
    print("[Demo 2] 共享潜空间对齐 -> 角色/权限切换")
    align = SharedLatentAlignment()
    arb = AuthorityArbitrator()
    z_robot = enc.latent_protos[0]
    z_human_aligned = z_robot + rng.normal(0, 0.05, 8)
    z_human_conflict = -z_robot + rng.normal(0, 0.2, 8)
    for name, zh, ur, uh in [
        ("aligned", z_human_aligned, 0.12, 0.15),
        ("conflict", z_human_conflict, 0.10, 0.15),
    ]:
        b = align.update(z_robot, zh, ur, uh)
        st = ArbitrationState(b.shared_uncertainty, b.agreement, 0.9, 0.2, 0.05, 0.8)
        d = arb.decide(st, 0.8, -0.4)
        print(f"  {name:<9s} agreement={b.agreement:.3f} role={b.role:<7s} "
              f"authority={d['authority']:.3f} u_cmd={d['u_cmd']:+.3f}")

    print("=" * 72)
    print("[Demo 3] 自适应权限仲裁 vs 固定权限（含退化区间）")
    ad = _simulate_arbitration()
    fx = _fixed_authority_baseline()
    print(f"  adaptive: final_x={ad['final_x']} target={ad['target']} "
          f"takeover={ad['takeover_steps']} safety_viol={ad['safety_violations']}")
    print(f"  fixed   : final_x={fx['final_x']} target={fx['target']} "
          f"safety_viol={fx['safety_violations']}")

    print("=" * 72)
    print("[Demo 4] 主动视角规划：遮挡时降低视觉不确定度")
    planner = ActiveViewPlanner(lambda_cost=0.25)
    obs_occ = VisualObservation(enc.protos[2] + rng.normal(0, 0.2, 8), occlusion=0.85)
    code_occ = enc.encode(obs_occ)
    views = [
        ViewCandidate(0, predicted_entropy=0.78, motion_cost=0.0, occlusion=0.85),
        ViewCandidate(1, predicted_entropy=0.30, motion_cost=0.4, occlusion=0.25),
        ViewCandidate(2, predicted_entropy=0.55, motion_cost=0.1, occlusion=0.5),
    ]
    vid, gain = planner.select(code_occ.uncertainty, views)
    print(f"  initial_entropy={code_occ.uncertainty:.3f} selected_view={vid} "
          f"info_gain={gain:.3f}")

    print("=" * 72)
    print("[Demo 5] 视觉门控块执行：遮挡/冲突/正常")
    ctrl = VisualGatedChunkController(enc, cal, align, arb, planner)
    zh = enc.latent_protos[0] + rng.normal(0, 0.05, 8)
    scenarios = [
        ("normal", VisualObservation(enc.protos[0] + rng.normal(0, 0.15, 8)),
         0.2, 0.9, 0.2, 0.05, 0.85),
        ("occluded", VisualObservation(enc.protos[0] + rng.normal(0, 0.15, 8), occlusion=0.85),
         0.2, 0.9, 0.2, 0.05, 0.85),
        ("ood", VisualObservation(rng.normal(0, 1.0, 8) + 2.2),
         0.2, 0.9, 0.2, 0.05, 0.85),
    ]
    for name, obs, uh, hc, risk, lat, comp in scenarios:
        ch = Chunk(name=f"chunk_grasp_{name}", chunk_type="grasp", expected_affordance=0)
        out = ctrl.verify_chunk(ch, obs, zh, uh, hc, risk, lat, comp)
        print(f"  {name:<9s} gate={out['gate']:<10s} passed={out['passed']} "
              f"u={out['uncertainty']:.3f} ood={out['ood']:.3f} "
              f"role={out['role']:<7s} auth={out['authority']:.3f}")

    print("=" * 72)
    print("[Demo 6] 视觉条件化块编码：同块跨视角相似、异块低相似")
    vbe = VisualBlockEncoder()
    z_a = enc.encode(VisualObservation(enc.protos[0] + rng.normal(0, 0.1, 8))).latent
    z_b = enc.encode(VisualObservation(enc.protos[0] + rng.normal(0, 0.1, 8), view_id=1)).latent
    z_c = enc.encode(VisualObservation(enc.protos[2] + rng.normal(0, 0.1, 8))).latent
    c_grasp_a = vbe.encode("grasp", z_a, 1.0)
    c_grasp_b = vbe.encode("grasp", z_b, 2.0)
    c_place = vbe.encode("place", z_a, 1.0)
    sim_same = float(np.dot(c_grasp_a, c_grasp_b))
    sim_diff = float(np.dot(c_grasp_a, c_place))
    print(f"  sim(grasp_view0, grasp_view1, diff_instr)={sim_same:.3f} (应高)")
    print(f"  sim(grasp, place)={sim_diff:.3f} (应低)")
    print("=" * 72)


if __name__ == "__main__":
    demo()
