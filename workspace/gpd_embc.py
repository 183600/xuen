from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any
import numpy as np


# ==================== 1. 多源姿态信念与协方差 ====================

@dataclass
class PoseBelief:
    """因子图/信息滤波融合后的姿态信念：均值 + 逐关键点方差 + 时间戳。"""
    joints: Dict[str, np.ndarray]
    var: Dict[str, float]
    hand: Dict[str, np.ndarray]          # 5 指基/尖 + palm + wrist
    hand_var: Dict[str, float]
    ts: float
    confidence: float = 0.8

    def key_var(self, name: str) -> float:
        return max(1e-8, float(self.var.get(name, self.hand_var.get(name, 1e-4))))

    def summary(self) -> Dict[str, Any]:
        return {
            "ts": round(self.ts, 3),
            "confidence": round(self.confidence, 3),
            "mean_key_var": round(float(np.mean(list(self.var.values()) +
                                                  list(self.hand_var.values()))), 5),
        }


def _fuse_scalar(estimates: List[Tuple[float, float]]) -> Tuple[float, float]:
    """信息滤波标量融合：输入 (mean, var)，输出 (posterior_mean, posterior_var)。"""
    prec = sum(1.0 / max(v, 1e-8) for _, v in estimates)
    mean = sum(m / max(v, 1e-8) for m, v in estimates) / prec
    return mean, 1.0 / prec


def fuse_pose_sources(sources: List[Tuple[Dict[str, np.ndarray], Dict[str, float], float]],
                      ts: float) -> PoseBelief:
    """融合 RGB-D 骨架检测、IMU 姿态先验、时序平滑器三类来源。

    sources: (keypoints, variances, source_confidence)；采用逆方差加权。
    """
    names = sorted({k for kp, _, _ in sources for k in kp})
    joints, var, hand, hand_var = {}, {}, {}, {}
    for n in names:
        est = [(kp[n], var_n.get(n, 1e-3) / max(conf, 1e-3))
               for kp, var_n, conf in sources if n in kp]
        mean, post_var = _fuse_scalar([(float(v[0]), float(v[1])) for v in est])  # x 轴代表
        # 逐分量融合（保持向量一致性）
        m = np.zeros(3)
        for d in range(3):
            m[d], _ = _fuse_scalar([(float(kp[n][d]), float(var_n.get(n, 1e-3)) / max(conf, 1e-3))
                                    for kp, var_n, conf in sources if n in kp])
        target = hand if n.startswith("h_") else joints
        vt = hand_var if n.startswith("h_") else var
        target[n] = m
        vt[n] = post_var
    conf = float(np.clip(np.mean([c for _, _, c in sources]), 0.0, 1.0))
    return PoseBelief(joints=joints, var=var, hand=hand, hand_var=hand_var,
                      ts=ts, confidence=conf)


# ==================== 2. 手势子（几何规则 + 时序去抖） ====================

@dataclass
class GestureToken:
    kind: str                     # point / open_palm / fist / thumbs_up / wave
    hand: str                     # left / right
    confidence: float
    ts: float
    direction: Optional[np.ndarray] = None
    phase: str = "onset"          # onset / peak / offset


def _finger_extended(hand: Dict[str, np.ndarray], finger: str,
                     thresh: float = 0.045) -> bool:
    palm = hand["h_palm"]
    return float(np.linalg.norm(hand[f"h_{finger}_tip"] - palm)) > thresh


def classify_hand_pose(hand: Dict[str, np.ndarray]) -> Tuple[str, float]:
    """单帧手势分类：基于手指伸展/方向几何，返回 (kind, confidence)。"""
    fingers = ["thumb", "index", "middle", "ring", "pinky"]
    ext = {f: _finger_extended(hand, f) for f in fingers}
    ext_count = sum(ext.values())
    wrist = hand["h_wrist"]
    palm = hand["h_palm"]

    if ext["index"] and not ext["middle"] and not ext["ring"] and not ext["pinky"]:
        return "point", 0.9
    if all(ext.values()):
        # 掌心朝向：手掌法向，用于区分 open_palm 与 wave
        v1 = hand["h_index_tip"] - wrist
        v2 = hand["h_pinky_tip"] - wrist
        normal = np.cross(v1, v2)
        nrm = float(np.linalg.norm(normal))
        cone = abs(float(normal[0])) / (nrm + 1e-8) if nrm > 1e-8 else 0.0
        return "open_palm", float(0.75 + 0.2 * cone)
    if ext["thumb"] and not any(ext[f] for f in ("index", "middle", "ring", "pinky")):
        return "thumbs_up", 0.85
    if ext_count == 0:
        return "fist", 0.8
    return "unknown", 0.3


@dataclass
class GestureSpotter:
    """时序去抖 + 置信度标定：要求连续 persistence 帧一致才发射事件。"""
    persistence: int = 2
    conf_thresh: float = 0.55
    window: int = 8
    history: List[Tuple[float, str, str, float]] = field(default_factory=list)
    wrist_hist: Dict[str, List[Tuple[float, float]]] = field(default_factory=dict)

    def observe(self, belief: PoseBelief, hand: str = "right",
                ts: Optional[float] = None) -> Optional[GestureToken]:
        t = belief.ts if ts is None else ts
        kind, conf = classify_hand_pose(belief.hand)
        conf *= belief.confidence
        if hand == "right":
            hw = belief.joints.get("r_wrist", belief.hand["h_wrist"])
        else:
            hw = belief.joints.get("l_wrist", belief.hand["h_wrist"])
        self.wrist_hist.setdefault(hand, []).append((t, float(hw[0])))
        self.wrist_hist[hand] = [p for p in self.wrist_hist[hand] if t - p[0] <= 1.0]
        if conf < self.conf_thresh:
            kind = "unknown"
        self.history.append((t, hand, kind, conf))
        self.history = [h for h in self.history if t - h[0] <= 1.0]
        # 时序 swing 检测（wave）：1 秒窗口内 x 方向反复穿过均值
        if kind == "open_palm" and len(self.wrist_hist[hand]) >= 4:
            xs = np.array([x for _, x in self.wrist_hist[hand]])
            signs = np.sign(xs - xs.mean())
            crossings = int(np.sum(signs[1:] * signs[:-1] < 0))
            if crossings >= 2:
                kind, conf = "wave", min(1.0, conf + 0.05)
        recent = [h for h in self.history if h[1] == hand and h[0] > t - 0.3]
        same = sum(1 for _, _, k, _ in recent if k == kind)
        if kind == "unknown" or same < self.persistence:
            return None
        avg_conf = float(np.mean([c for _, _, k, c in recent if k == kind]))
        direction = None
        if kind == "point":
            direction = belief.hand["h_index_tip"] - belief.hand["h_palm"]
            direction = direction / (np.linalg.norm(direction) + 1e-8)
        return GestureToken(kind=kind, hand=hand, confidence=avg_conf,
                            ts=t, direction=direction)


# ==================== 3. 指代消解（指向 -> 目标客体） ====================

@dataclass
class ReferentResult:
    name: Optional[str]
    confidence: float
    entropy: float
    angular_scores: Dict[str, float]


def resolve_referent(origin: np.ndarray, direction: np.ndarray,
                     objects: Dict[str, np.ndarray],
                     fov_deg: float = 25.0) -> ReferentResult:
    """将指向射线与物体中心对齐：softmax 角度评分 + 熵衡量歧义。"""
    scores: Dict[str, float] = {}
    for name, pos in objects.items():
        ray = pos - origin
        rn = np.linalg.norm(ray)
        if rn < 1e-8:
            scores[name] = 0.0
            continue
        cos = float(np.clip(np.dot(ray / rn, direction), -1.0, 1.0))
        ang = np.degrees(np.arccos(cos))
        scores[name] = float(np.exp(-(ang / fov_deg) ** 2))
    total = sum(scores.values()) + 1e-12
    probs = {k: v / total for k, v in scores.items()}
    ent = float(-sum(p * np.log(p + 1e-12) for p in probs.values()))
    best = max(probs, key=probs.get)
    return ReferentResult(name=best if scores[best] > 0.15 else None,
                          confidence=float(probs[best]), entropy=ent,
                          angular_scores=scores)


# ==================== 4. 姿态协方差感知的安全边际（机会约束） ====================

def pose_aware_margin(base_margin: float, clearance: float,
                      direction: np.ndarray, sigma: float,
                      z_alpha: float = 1.645,
                      affect_margin_boost: float = 0.0) -> Tuple[float, bool, float]:
    """机会约束：P(clearance - n^T δ > margin_req) >= 1-α。

    返回 (有效边际, 是否安全, 不确定性惩罚)。
    """
    n = direction / (np.linalg.norm(direction) + 1e-8)
    # 方向投影方差由逐关键点方差近似（各向同性则 ||n||=1）
    eff_sigma = sigma * float(np.linalg.norm(n))
    unc_pen = z_alpha * eff_sigma
    eff_margin = base_margin + affect_margin_boost + unc_pen
    safe = clearance >= eff_margin
    return eff_margin, bool(safe), unc_pen


# ==================== 5. 7-DOF 运动链 + 零空间姿态避让 ====================

LINK_LEN = np.array([0.18, 0.26, 0.24, 0.16, 0.10, 0.10, 0.08])
LINK_AXIS = [np.array([0, 0, 1.0]), np.array([0, 1.0, 0])] * 4
LINK_AXIS = LINK_AXIS[:7]


def _rot(axis: np.ndarray, angle: float) -> np.ndarray:
    axis = axis / np.linalg.norm(axis)
    K = np.array([[0, -axis[2], axis[1]],
                  [axis[2], 0, -axis[0]],
                  [-axis[1], axis[0], 0]])
    return np.eye(3) + np.sin(angle) * K + (1 - np.cos(angle)) * (K @ K)


def forward_kinematics(q: np.ndarray, base: np.ndarray) -> Tuple[np.ndarray, List[np.ndarray],
                                                                   List[np.ndarray]]:
    """返回末端位置、各关节原点、各关节世界轴。"""
    p = base.copy()
    R = np.eye(3)
    origins, axes = [], []
    for i in range(7):
        axis_w = R @ LINK_AXIS[i]
        origins.append(p.copy())
        axes.append(axis_w)
        R = R @ _rot(LINK_AXIS[i], float(q[i]))
        p = p + R @ np.array([LINK_LEN[i], 0.0, 0.0])
    return p, origins, axes


def geometric_jacobian(point: np.ndarray, origins: List[np.ndarray],
                       axes: List[np.ndarray]) -> np.ndarray:
    J = np.zeros((3, len(origins)))
    for i, (o, a) in enumerate(zip(origins, axes)):
        J[:, i] = np.cross(a, point - o)
    return J


def closest_link_point(p: np.ndarray, origins: List[np.ndarray],
                       ee: np.ndarray) -> Tuple[np.ndarray, int]:
    pts = origins + [ee]
    best_d, best_p, best_i = 1e9, pts[0], 0
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        ab = b - a
        t = float(np.clip(np.dot(p - a, ab) / (np.dot(ab, ab) + 1e-12), 0.0, 1.0))
        c = a + t * ab
        d = float(np.linalg.norm(p - c))
        if d < best_d:
            best_d, best_p, best_i = d, c, i
    return best_p, best_i


def damped_pinv(J: np.ndarray, lam: float = 0.02) -> np.ndarray:
    return J.T @ np.linalg.inv(J @ J.T + lam * np.eye(J.shape[0]))


def pose_avoiding_control(q: np.ndarray, q_nom: np.ndarray, task_twist: np.ndarray,
                          human_point: np.ndarray, safe_radius: float,
                          base: np.ndarray, speed_cap: float = 0.5,
                          rho: float = 0.05, k_rep: float = 6.0,
                          pose_sigma: float = 0.02) -> Tuple[np.ndarray, Dict[str, float]]:
    """任务空间跟踪 + 零空间姿态避让（协方差膨胀安全半径）。"""
    p_ee, origins, axes = forward_kinematics(q, base)
    J_ee = geometric_jacobian(p_ee, origins, axes)
    J_pinv = damped_pinv(J_ee)
    N = np.eye(7) - J_pinv @ J_ee

    # 名义阻尼最小二乘 + 冗余正则
    q_dot_task = np.linalg.solve(
        J_ee.T @ J_ee + rho * np.eye(7),
        J_ee.T @ task_twist - rho * (q - q_nom))

    # 最近连杆点与人的距离，按不确定性膨胀安全半径
    eff_radius = safe_radius + 1.645 * pose_sigma
    cp, link_i = closest_link_point(human_point, origins, p_ee)
    diff = cp - human_point
    dist = float(np.linalg.norm(diff))
    dir_away = diff / (dist + 1e-8)
    severity = max(0.0, eff_radius - dist)
    v_rep = k_rep * severity * dir_away

    # 该连杆点对关节速度的雅可比（用相邻关节原点近似连杆点雅可比）
    if link_i + 1 < len(origins):
        J_link = geometric_jacobian(cp, origins[:link_i + 1], axes[:link_i + 1])
        Jl_pinv = damped_pinv(J_link)
        q_dot_avoid = N[:, :link_i + 1] @ (Jl_pinv @ v_rep)
    else:
        q_dot_avoid = N @ (J_pinv @ v_rep)

    q_dot = q_dot_task + q_dot_avoid
    q_dot = np.clip(q_dot, -speed_cap, speed_cap)

    # 指标
    J_task_err = float(np.linalg.norm(J_ee @ q_dot - task_twist))
    return q_dot, {
        "task_vel_error": J_task_err,
        "human_distance_before": dist,
        "effective_safe_radius": eff_radius,
        "repulsion_active": float(severity > 0.0),
        "link_idx": float(link_i),
    }


# ==================== 6. 手势-姿态条件化块编码 ====================

class GesturePoseEncoder:
    """φ(c, g, pose, L_feat)：块类型原型 + 手势偏移 + 姿态特征 + 指令哈希。"""

    def __init__(self, dim: int = 12, seed: int = 0):
        self.dim = dim
        self.rng = np.random.default_rng(seed)
        self.proto: Dict[str, np.ndarray] = {}
        self.gesture_proto = {
            "point": np.eye(1, dim, 0)[0],
            "open_palm": np.eye(1, dim, 1)[0],
            "thumbs_up": np.eye(1, dim, 2)[0],
            "wave": np.eye(1, dim, 3)[0],
            "fist": np.eye(1, dim, 4)[0],
            "none": np.zeros(dim),
        }

    def encode(self, chunk_type: str, gesture: str, instruction: str,
               pose_feat: Optional[np.ndarray] = None) -> np.ndarray:
        if chunk_type not in self.proto:
            self.proto[chunk_type] = self.rng.normal(0, 0.5, size=self.dim)
        base = self.proto[chunk_type].copy()
        g = self.gesture_proto.get(gesture, np.zeros(self.dim))
        base += 0.8 * g
        if pose_feat is not None:
            v = np.zeros(self.dim)
            k = min(len(pose_feat), self.dim - 5)
            v[5:5 + k] = 0.15 * np.asarray(pose_feat[:k], dtype=float)
            base += v
        if instruction:
            h = abs(hash(instruction)) % 997
            base = base + 0.04 * np.sin(np.linspace(0, h, self.dim))
        return np.clip(base, -2.0, 2.0)

    @staticmethod
    def similarity(a: np.ndarray, b: np.ndarray) -> float:
        return float(np.dot(a, b) / ((np.linalg.norm(a) * np.linalg.norm(b)) + 1e-8))

    def retrieve(self, code: np.ndarray, bank: Dict[str, np.ndarray]) -> Tuple[str, float]:
        if not bank:
            return "", 0.0
        name = max(bank, key=lambda k: self.similarity(code, bank[k]))
        return name, self.similarity(code, bank[name])


# ==================== 7. 手势事件自动机（姿态/手势联合里程碑） ====================

@dataclass
class GestureEvent:
    kind: str          # point / stop / confirm / wave
    ts: float
    confidence: float
    token: Optional[GestureToken] = None


@dataclass
class GestureDrivenController:
    """手势为事件、姿态为状态：手指向选定目标，ok/stop 推进或中断块。"""
    objects: Dict[str, np.ndarray]
    watermark_delay: float = 0.05
    held: bool = False
    target: Optional[str] = None
    chunks_passed: List[str] = field(default_factory=list)
    log: List[str] = field(default_factory=list)
    _buffer: List[GestureEvent] = field(default_factory=list)
    _processed_ts: float = -1.0

    def receive(self, ev: GestureEvent, belief: PoseBelief) -> None:
        self._buffer.append(ev)
        self._buffer.sort(key=lambda e: (e.ts, e.kind))
        now = max(e.ts for e in self._buffer)
        self._drain(now, belief)

    def flush(self, now: float, belief: PoseBelief) -> None:
        self._drain(now, belief)

    def _drain(self, now: float, belief: PoseBelief) -> None:
        # 水位线：仅提交足够旧的事件，模拟乱序重排
        ready = [e for e in self._buffer if e.ts <= now - self.watermark_delay]
        self._buffer = [e for e in self._buffer if e.ts > now - self.watermark_delay]
        for e in ready:
            if e.ts < self._processed_ts:
                self.log.append(f"late-reject:{e.kind}")
                continue
            self._processed_ts = e.ts
            self._apply(e, belief)

    def _apply(self, e: GestureEvent, belief: PoseBelief) -> None:
        if e.kind == "stop":
            self.held = True
            self.log.append("STOP->HOLD")
            return
        if e.kind == "confirm":
            self.held = False
            self.log.append("CONFIRM->resume")
            return
        if e.kind == "point" and e.token is not None and e.token.direction is not None:
            res = resolve_referent(belief.hand["h_wrist"], e.token.direction, self.objects)
            if res.name is not None and res.confidence >= 0.5:
                self.target = res.name
                self.log.append(f"POINT->{res.name}({res.confidence:.2f})")
            else:
                self.log.append(f"POINT->ambiguous(ent={res.entropy:.2f})")

    def try_advance(self, chunk: str, world: Dict[str, Any], belief: PoseBelief) -> bool:
        if self.held or self.target is None:
            return False
        ok = (world.get("grip_force_ok", True) and
              float(np.linalg.norm(belief.joints["r_wrist"] - self.objects[self.target])) < 0.5)
        if ok:
            self.chunks_passed.append(chunk)
            self.target = None
            self.log.append(f"CHUNK->{chunk}")
        return bool(ok)


# ==================== 8. 合成姿态生成 + 演示自检 ====================

def make_hand(center: np.ndarray, mode: str, scale: float = 1.0,
              rng: Optional[np.random.Generator] = None,
              noise: float = 0.004) -> Dict[str, np.ndarray]:
    rng = rng or np.random.default_rng(0)
    center = np.asarray(center, dtype=float)
    wrist = center + np.array([0.0, -0.08 * scale, 0.0])
    palm = center.copy()
    tips = {}
    dirs = {"thumb": np.array([-0.6, 0.4, 0.2]),
            "index": np.array([0.0, 0.8, 0.15]),
            "middle": np.array([0.1, 0.85, 0.15]),
            "ring": np.array([0.2, 0.8, 0.15]),
            "pinky": np.array([0.3, 0.7, 0.15])}
    for f, d in dirs.items():
        d = d / np.linalg.norm(d)
        if mode == "open_palm":
            length = 0.11 * scale
        elif mode == "point":
            length = 0.13 * scale if f == "index" else 0.025 * scale
        elif mode == "thumbs_up":
            length = 0.12 * scale if f == "thumb" else 0.025 * scale
            if f == "thumb":
                d = np.array([0.0, 0.0, 1.0])
        else:  # fist
            length = 0.025 * scale
        tip = palm + d * length
        tips[f"h_{f}_tip"] = tip + rng.normal(0, noise, 3)
    hand = {"h_wrist": wrist, "h_palm": palm, **tips,
            "h_index_tip": tips["h_index_tip"],
            "h_pinky_tip": tips["h_pinky_tip"]}
    return hand


def make_skeleton(hand: Dict[str, np.ndarray], rng: np.random.Generator,
                  noise: float = 0.004) -> Dict[str, np.ndarray]:
    base = hand["h_wrist"]
    joints = {
        "r_wrist": base.copy(),
        "r_elbow": base + np.array([0.05, -0.25, 0.0]),
        "r_shoulder": base + np.array([0.05, -0.50, 0.0]),
        "l_wrist": base + np.array([-0.7, -0.2, 0.0]),
        "l_elbow": base + np.array([-0.4, -0.45, 0.0]),
        "l_shoulder": base + np.array([-0.05, -0.50, 0.0]),
        "head": base + np.array([0.0, -0.55, 0.35]),
        "torso": base + np.array([0.0, -0.75, 0.0]),
    }
    if hand:
        joints.update(hand)
    return {k: v + rng.normal(0, noise, 3) for k, v in joints.items()}


def pyramid_fuse_pose(hand: Dict[str, np.ndarray], rng: np.random.Generator,
                      noise: float = 0.004) -> PoseBelief:
    """构造三个带噪来源并做信息融合。"""
    srcs = []
    for conf, mult in ((0.6, 1.0), (0.85, 1.3), (0.75, 0.8)):
        kp = {k: v + rng.normal(0, noise * mult, 3) for k, v in hand.items()}
        var = {k: (0.002 * mult) ** 2 for k in kp}
        srcs.append((kp, var, conf))
    return fuse_pose_sources(srcs, ts=1.0)


def demo() -> None:
    rng = np.random.default_rng(7)
    print("=" * 74)
    print("[1] 手势识别：pointing -> 指代消解；fist/open_palm 区分")
    obj_a = np.array([0.25, 0.35, 0.10])
    obj_b = np.array([-0.28, 0.38, 0.10])
    objects = {"cup": obj_a, "bottle": obj_b}
    hand = make_hand(np.array([0.0, 0.0, 0.1]), "point", rng=rng, noise=0.002)
    # 指向 cup
    hand["h_index_tip"] = obj_a + np.array([0.02, 0.0, 0.0])
    direction = hand["h_index_tip"] - hand["h_palm"]
    direction = direction / np.linalg.norm(direction)
    belief_hand = make_skeleton(hand, rng, noise=0.001)
    belief_hand["h_index_tip"] = hand["h_index_tip"]
    belief_hand["h_palm"] = hand["h_palm"]
    belief_hand["h_wrist"] = hand["h_wrist"]
    spotter = GestureSpotter(persistence=2)
    tok = None
    for step in range(3):
        b = PoseBelief(joints=belief_hand, var={k: 1e-4 for k in belief_hand},
                       hand=hand, hand_var={k: 1e-4 for k in hand}, ts=1.0 + 0.1 * step,
                       confidence=0.9)
        tok = spotter.observe(b, "right")
    print(f"  gesture={tok.kind} conf={tok.confidence:.2f} dir={np.round(tok.direction, 2)}")
    res = resolve_referent(hand["h_wrist"], tok.direction, objects)
    print(f"  referent={res.name} conf={res.confidence:.3f} entropy={res.entropy:.3f}")
    assert tok.kind == "point" and res.name == "cup" and res.confidence > 0.6

    for mode in ("open_palm", "fist", "thumbs_up"):
        h = make_hand(np.array([0.0, 0.0, 0.1]), mode, rng=rng, noise=0.002)
        kind, conf = classify_hand_pose(h)
        print(f"  hand_pose[{mode}] -> {kind} ({conf:.2f})")
        assert kind == mode

    print("=" * 74)
    print("[2] 姿态协方差影响安全边际（机会约束 vs 确定性边际）")
    for sigma in (0.005, 0.04):
        margin, safe, pen = pose_aware_margin(base_margin=0.30, clearance=0.39,
                                              direction=np.array([1.0, 0, 0]),
                                              sigma=sigma, affect_margin_boost=0.05)
        print(f"  sigma={sigma:.3f} -> required_margin={margin:.3f} unc_pen={pen:.3f} safe={safe}")
    m_lo, safe_lo, _ = pose_aware_margin(0.30, 0.39, np.array([1.0, 0, 0]), 0.005, affect_margin_boost=0.05)
    m_hi, safe_hi, _ = pose_aware_margin(0.30, 0.39, np.array([1.0, 0, 0]), 0.04, affect_margin_boost=0.05)
    assert safe_lo and not safe_hi

    print("=" * 74)
    print("[3] 零空间姿态避让：不牺牲末端任务速度下增大人-机距离")
    base = np.array([0.0, 0.0, 0.2])
    q = np.array([0.2, -0.5, 0.8, -0.6, 0.4, 0.3, -0.2])
    q_nom = np.zeros(7)
    task_twist = np.array([0.10, 0.0, 0.0])
    human = np.array([0.36, 0.16, 0.28])   # 靠近前臂外侧
    p0, _, _ = forward_kinematics(q, base)
    qd_plain, info_plain = pose_avoiding_control(
        q, q_nom, task_twist, human, safe_radius=0.12, base=base,
        pose_sigma=0.01, k_rep=0.0)
    qd_avoid, info_avoid = pose_avoiding_control(
        q, q_nom, task_twist, human, safe_radius=0.12, base=base,
        pose_sigma=0.01, k_rep=8.0)
    # 短时前向比较：避让后 0.2s 离人距离变化
    p1, o1, _ = forward_kinematics(q + 0.5 * qd_plain, base)
    p2, o2, _ = forward_kinematics(q + 0.5 * qd_avoid, base)
    d1, _ = closest_link_point(human, o1, p1)
    d2, _ = closest_link_point(human, o2, p2)
    print(f"  plain: dist={np.linalg.norm(d1-human):.3f} task_err={info_plain['task_vel_error']:.3f}")
    print(f"  avoid: dist={np.linalg.norm(d2-human):.3f} task_err={info_avoid['task_vel_error']:.3f} rep_active={info_avoid['repulsion_active']:.0f}")
    print(f"  |qd|_plain={np.linalg.norm(qd_plain):.3f} |qd|_avoid={np.linalg.norm(qd_avoid):.3f}")

    print("=" * 74)
    print("[4] 手势事件驱动 + 水位线重排（乱序 stop/point/confirm）")
    ctrl = GestureDrivenController(objects)
    belief = PoseBelief(joints=belief_hand, var={k: 1e-4 for k in belief_hand},
                        hand=hand, hand_var={k: 1e-4 for k in hand}, ts=2.0, confidence=0.9)
    events = [
        GestureEvent("point", ts=0.00, confidence=0.9, token=tok),
        GestureEvent("confirm", ts=0.12, confidence=0.9),
        GestureEvent("stop", ts=0.05, confidence=0.95),
    ]
    # 故意乱序接收
    for e in events:
        ctrl.receive(e, belief)
    ctrl.receive(GestureEvent("confirm", ts=0.20, confidence=0.9), belief)
    print("  log:", ctrl.log)
    print(f"  held={ctrl.held} target={ctrl.target} chunks={ctrl.chunks_passed}")

    print("=" * 74)
    print("[5] 手势-姿态条件化块编码与跨指令泛化")
    enc = GesturePoseEncoder()
    pose_feat = np.array([0.2, -0.1, 0.3, 0.05])
    c1 = enc.encode("grasp", "point", "把杯子拿起来", pose_feat)
    c2 = enc.encode("grasp", "point", "拿起那个杯子", pose_feat)
    c3 = enc.encode("grasp", "open_palm", "把杯子拿起来", pose_feat)
    c4 = enc.encode("place", "point", "把杯子放桌上", pose_feat)
    print(f"  sim(point/grasp, 指令1 vs 指令2)={enc.similarity(c1, c2):.3f}")
    print(f"  sim(point vs open_palm, 同指令)={enc.similarity(c1, c3):.3f}")
    print(f"  sim(grasp vs place)={enc.similarity(c1, c4):.3f}")
    assert enc.similarity(c1, c2) > enc.similarity(c1, c4)

    print("=" * 74)
    print("[6] 端到端微型回合：point->grasp->stop->confirm->place")
    ctrl2 = GestureDrivenController(objects)
    b2 = belief
    tokens = GestureToken("point", "right", 0.9, 3.0, tok.direction)
    ctrl2.receive(GestureEvent("point", 3.0, 0.9, tokens), b2)
    ctrl2.receive(GestureEvent("stop", 3.1, 0.95), b2)
    ctrl2.flush(3.2, b2)
    ok_blocked = ctrl2.try_advance("grasp", {"grip_force_ok": True}, b2)
    b2_wrist_t = PoseBelief(joints={**belief.joints, "r_wrist": objects["cup"]},
                            var=belief.var, hand=belief.hand, hand_var=belief.hand_var,
                            ts=3.3, confidence=0.9)
    ctrl2.receive(GestureEvent("confirm", 3.3, 0.9), b2_wrist_t)
    ctrl2.flush(3.4, b2_wrist_t)
    ok_after = ctrl2.try_advance("grasp", {"grip_force_ok": True}, b2_wrist_t)
    print(f"  blocked_while_held={not ok_blocked} after_resume={ok_after}")
    print("  log:", ctrl2.log)
    assert (not ok_blocked) and ok_after and ctrl2.chunks_passed == ["grasp"]
    print("=" * 74)
    print("ALL SELF-CHECKS PASSED")


if __name__ == "__main__":
    demo()
