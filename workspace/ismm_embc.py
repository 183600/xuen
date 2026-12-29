#!/usr/bin/env python3
"""ISMM-EMBC: 实例分割感知 + 多机评测的具身多模态行为控制器。

承袭 LD-ROS-EMBC（事件自动机 / 动作分块 / 材料选型 / 延迟与安全约束），
本轮加入：
  1. 实例级掩码跟踪与不确定性（Instance-Aware Chunking, IAC）：用 mask IoU
     关联保持跨帧/跨块实例身份，掩码质量 Q 进入安全边际与验证谓词；
  2. 实例条件化选材与交互（Instance-Conditioned Margin & Ambiguity Ask）：
     低 Q 或同类别多实例混淆时抬高边际/触发 ASK，避免抓错实例；
  3. 多机所有权租约（Multi-Robot Ownership Lease, MROL）：交接时以带 TTL
     的原子租约保证“至多一个持有者”，TTL 覆盖 LD-ROS-EMBC 的延迟上界；
  4. 多机评测协议（Multi-Machine Evaluation Harness, MMEH）：跨异构机器
     成对评测、随机效应/方差分解、秩一致性与最差机器指标。

仅依赖 numpy；可独立运行：python ismm_embc.py
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Set, Any, Callable
import itertools
import math
import numpy as np


# ==================== 1. 基础数据结构 ====================

@dataclass
class Affect:
    label: str = "calm"
    confidence: float = 0.8

    @property
    def margin_boost(self) -> float:
        return {"calm": 0.05, "anxious": 0.16, "excited": 0.08,
                "fatigued": 0.12}[self.label]

    @property
    def speed_cap(self) -> float:
        return {"calm": 1.0, "anxious": 0.58, "excited": 1.08,
                "fatigued": 0.72}[self.label]


@dataclass
class Material:
    name: str
    kind: str
    energy: float
    risk: float
    fto: bool
    applies_to: Set[str]
    switch_cost: Dict[str, float] = field(default_factory=dict)

    def switch_cost_to(self, other: Optional["Material"]) -> float:
        if other is None:
            return 0.0
        return self.switch_cost.get(other.name, 0.5)


@dataclass
class InstanceObservation:
    cls: str
    mask: np.ndarray            # bool HxW
    score: float
    uncertainty: float = 0.0    # 掩码边界/熵不确定度，[0,1]
    gt_id: Optional[int] = None # 仅用于离线评测，控制器不使用
    referred: bool = False      # 初始指令指代（仅首帧目标为 True）
    t: float = 0.0

    @property
    def quality(self) -> float:
        return float(np.clip(self.score * (1.0 - 0.8 * self.uncertainty), 0.0, 1.0))


@dataclass
class Track:
    uid: int
    cls: str
    mask: np.ndarray
    score: float
    uncertainty: float
    quality: float
    t: float
    gt_id: Optional[int] = None
    missed: int = 0
    switches: int = 0


# ==================== 2. 掩码几何工具 ====================

def mask_area(mask: np.ndarray) -> int:
    return int(mask.sum())


def mask_iou(a: np.ndarray, b: np.ndarray) -> float:
    inter = int(np.logical_and(a, b).sum())
    if inter == 0:
        return 0.0
    union = int(np.logical_or(a, b).sum())
    return inter / max(1, union)


def mask_centroid(mask: np.ndarray) -> Tuple[float, float]:
    ys, xs = np.nonzero(mask)
    if len(ys) == 0:
        return (0.0, 0.0)
    return (float(ys.mean()), float(xs.mean()))


def circle_mask(shape: Tuple[int, int], cx: int, cy: int, r: int) -> np.ndarray:
    yy, xx = np.ogrid[:shape[0], :shape[1]]
    return ((yy - cy) ** 2 + (xx - cx) ** 2) <= r * r


def point_in_mask(mask: np.ndarray, pt: Tuple[float, float]) -> bool:
    y, x = int(round(pt[0])), int(round(pt[1]))
    if 0 <= y < mask.shape[0] and 0 <= x < mask.shape[1]:
        return bool(mask[y, x])
    return False


def _optimal_assignment(score: np.ndarray) -> List[Tuple[int, int]]:
    """小规模最大权二分匹配：DP over bitmask O(n * 2^m)。"""
    n, m = score.shape
    if n == 0 or m == 0:
        return []
    if m > 12:
        pairs, used = [], set()
        for i in range(n):
            j = int(np.argmax(score[i]))
            if j not in used and score[i, j] > -1e8:
                pairs.append((i, j))
                used.add(j)
        return pairs
    best_val = [-1e18] * (1 << m)
    best_choice = [-1] * (1 << m)
    best_val[0] = 0.0
    # 按行依次决策“匹配到某列”或“跳过该行”
    dp = [[-1e18] * (1 << m) for _ in range(n + 1)]
    choice = [[None] * (1 << m) for _ in range(n + 1)]
    dp[0][0] = 0.0
    for i in range(n):
        for mask in range(1 << m):
            cur = dp[i][mask]
            if cur <= -1e17:
                continue
            if cur > dp[i + 1][mask]:
                dp[i + 1][mask] = cur
                choice[i + 1][mask] = None
            for j in range(m):
                if mask & (1 << j):
                    continue
                w = score[i, j]
                if w <= -1e17:
                    continue
                nm = mask | (1 << j)
                val = cur + w
                if val > dp[i + 1][nm]:
                    dp[i + 1][nm] = val
                    choice[i + 1][nm] = j
    best_mask = int(np.argmax(dp[n]))
    pairs: List[Tuple[int, int]] = []
    mask = best_mask
    for i in range(n, 0, -1):
        j = choice[i][mask]
        if j is not None:
            pairs.append((i - 1, j))
            mask ^= (1 << j)
    return pairs


# ==================== 3. 实例跟踪器 ====================

class InstanceTracker:
    """按 mask IoU（或 class-only 消融）关联观测，维护跨帧实例身份。"""

    def __init__(self, iou_thr: float = 0.20, max_age: float = 0.25):
        self.iou_thr = iou_thr
        self.max_age = max_age
        self.tracks: Dict[int, Track] = {}
        self._next_uid = 1
        self.id_switches = 0
        self.new_tracks = 0

    def reset(self) -> None:
        self.tracks.clear()
        self._next_uid = 1
        self.id_switches = 0
        self.new_tracks = 0

    def update(self, obs_list: List[InstanceObservation], t: float,
               use_instance_id: bool = True) -> Dict[int, Track]:
        # 过期清理
        for uid in list(self.tracks):
            if t - self.tracks[uid].t > self.max_age:
                del self.tracks[uid]
        old_uids = list(self.tracks)
        old = [self.tracks[u] for u in old_uids]
        obs = list(obs_list)

        if old and obs:
            n, m = len(old), len(obs)
            score = np.full((n, m), -1e9, dtype=float)
            if not use_instance_id:
                # class-only 消融：同一类别只按置信度贪心分配，不保持实例身份
                used: Set[int] = set()
                pairs = []
                for i, tr in enumerate(old):
                    best_j, best_s = -1, -1e9
                    for j, ob in enumerate(obs):
                        if j in used or tr.cls != ob.cls:
                            continue
                        if ob.score > best_s:
                            best_s, best_j = ob.score, j
                    if best_j >= 0:
                        pairs.append((i, best_j))
                        used.add(best_j)
                        score[i, best_j] = best_s
            else:
                for i, tr in enumerate(old):
                    for j, ob in enumerate(obs):
                        if tr.cls != ob.cls:
                            continue
                        iou = mask_iou(tr.mask, ob.mask)
                        if iou >= self.iou_thr:
                            score[i, j] = iou + 0.05 * ob.score - 0.5 * tr.missed
                pairs = _optimal_assignment(score)
        else:
            pairs = []

        matched_old: Set[int] = set()
        matched_obs: Set[int] = set()
        for i, j in pairs:
            if score[i, j] <= -1e8:
                continue
            tr, ob = old[i], obs[j]
            if ob.gt_id is not None and tr.gt_id is not None and ob.gt_id != tr.gt_id:
                tr.switches += 1
                self.id_switches += 1
            tr.cls = ob.cls
            tr.mask = ob.mask.copy()
            tr.score = ob.score
            tr.uncertainty = ob.uncertainty
            tr.quality = ob.quality
            tr.t = t
            tr.gt_id = ob.gt_id
            tr.missed = 0
            matched_old.add(i)
            matched_obs.add(j)

        # 未匹配旧轨迹立即淘汰并释放 uid（本实现不做跨遮挡延迟确认，
        # 由下一帧的新观测重新建轨；避免陈旧同类轨迹抢占目标身份）
        for i in range(len(old)):
            if i not in matched_old:
                del self.tracks[old_uids[i]]

        # 新观测建立新轨迹
        for j, ob in enumerate(obs):
            if j in matched_obs:
                continue
            uid = self._next_uid
            self._next_uid += 1
            self.tracks[uid] = Track(
                uid=uid, cls=ob.cls, mask=ob.mask.copy(),
                score=ob.score, uncertainty=ob.uncertainty,
                quality=ob.quality, t=t, gt_id=ob.gt_id,
            )
            self.new_tracks += 1
        return dict(self.tracks)


# ==================== 4. 材料库与实例条件化选材 ====================

def build_materials() -> Dict[str, Material]:
    return {
        "soft_gripper": Material("soft_gripper", "gripper", 0.4, 0.20, True,
                                 {"grasp", "handoff", "place", "approach", "any"},
                                 {"hard_gripper": 0.8, "low_impedance": 0.3}),
        "hard_gripper": Material("hard_gripper", "gripper", 0.6, 0.35, True,
                                 {"grasp", "carry", "place", "any"},
                                 {"soft_gripper": 0.8, "low_impedance": 0.4}),
        "magnetic_gripper": Material("magnetic_gripper", "gripper", 0.3, 0.30, False,
                                     {"carry", "place"},
                                     {"soft_gripper": 0.6, "hard_gripper": 0.5}),
        "low_impedance": Material("low_impedance", "impedance", 0.3, 0.18, True,
                                  {"grasp", "handoff", "place", "approach", "any"}),
        "high_impedance": Material("high_impedance", "impedance", 0.5, 0.28, True,
                                   {"carry"}),
        "wheel": Material("wheel", "locomotion", 0.2, 0.10, True,
                          {"navigate", "carry"}),
    }


class InstanceMaterialSelector:
    """FTO 过滤 + 实例掩码质量驱动的安全边际/风险膨胀。"""

    def __init__(self, lib: Dict[str, Material], safety_margin: float = 0.30,
                 kappa_seg: float = 0.55):
        self.lib = lib
        self.safety_margin = safety_margin
        self.kappa_seg = kappa_seg
        self.last: Optional[Material] = None

    def margin(self, m: Material, state: Dict[str, Any]) -> float:
        base = 0.96
        pen = 0.0
        pen += 0.10 * state.get("slope_deg", 0.0) / 30.0
        pen += 0.10 * state.get("roughness", 0.1)
        pen += 0.05 * state.get("arm_reach", 0.2)
        pen += 0.04 * state.get("speed_norm", 0.4)
        pen += 0.10 * m.risk
        return float(np.clip(base - pen, 0.0, 1.0))

    def select(self, chunk_type: str, state: Dict[str, Any], affect: Affect,
               mask_quality: float, use_uncertainty: bool,
               action_space: Optional[List[str]] = None) -> Tuple[Optional[Material], float]:
        req = self.safety_margin + affect.margin_boost
        if use_uncertainty:
            req += self.kappa_seg * (1.0 - float(np.clip(mask_quality, 0.0, 1.0)))
        pool = [m for m in self.lib.values()
                if m.fto and (chunk_type in m.applies_to or "any" in m.applies_to)]
        if action_space:
            pool = [m for m in pool if m.kind in action_space]
        cands = []
        for m in pool:
            marg = self.margin(m, state)
            if marg < req:
                continue
            risk_term = m.risk * (1.0 - marg)
            if use_uncertainty:
                risk_term += 0.25 * (1.0 - mask_quality) * m.risk
            sw = m.switch_cost_to(self.last)
            cost = m.energy + 2.0 * risk_term + 0.5 * sw
            cands.append((cost, m))
        if not cands:
            return None, float("inf")
        cands.sort(key=lambda x: x[0])
        best = cands[0][1]
        self.last = best
        return best, float(cands[0][0])


# ==================== 5. 多机所有权租约 ====================

@dataclass
class Lease:
    uid: int
    owner: str
    version: int
    expiry: float


class LeaseManager:
    """带 TTL 的原子所有权租约：同一实例任一时刻至多一个持有者。"""

    def __init__(self, ttl_base: float = 0.5):
        self.ttl_base = ttl_base
        self.leases: Dict[int, Lease] = {}
        self.blocked_acquires = 0
        self.violations = 0

    def _active(self, uid: int, t: float) -> Optional[Lease]:
        lease = self.leases.get(uid)
        if lease is not None and lease.expiry < t:
            del self.leases[uid]
            return None
        return lease

    def acquire(self, uid: int, robot: str, t: float, max_delay: float) -> Optional[Lease]:
        cur = self._active(uid, t)
        if cur is not None and cur.owner != robot:
            self.blocked_acquires += 1
            return None
        version = 1 if cur is None else cur.version + 1
        ttl = max(self.ttl_base, 2.0 * max_delay + 0.1)
        lease = Lease(uid, robot, version, t + ttl)
        self.leases[uid] = lease
        return lease

    def renew(self, uid: int, t: float, max_delay: float) -> Optional[Lease]:
        cur = self._active(uid, t)
        if cur is None:
            return None
        ttl = max(self.ttl_base, 2.0 * max_delay + 0.1)
        cur.expiry = t + ttl
        return cur

    def transfer(self, uid: int, from_robot: str, to_robot: str,
                 t: float, max_delay: float, verify_ok: bool) -> Optional[Lease]:
        cur = self._active(uid, t)
        if not verify_ok or cur is None or cur.owner != from_robot:
            return None
        version = cur.version + 1
        ttl = max(self.ttl_base, 2.0 * max_delay + 0.1)
        lease = Lease(uid, to_robot, version, t + ttl)
        self.leases[uid] = lease
        return lease

    def valid(self, uid: int, robot: str, t: float) -> bool:
        cur = self._active(uid, t)
        return cur is not None and cur.owner == robot

    def violate_if_unprotected(self, n: int = 1) -> None:
        self.violations += n


# ==================== 6. 块级控制器 ====================

CHUNKS = [
    ("approach", "approach"),
    ("grasp", "grasp"),
    ("carry", "carry"),
    ("place", "place"),
    ("handoff", "handoff"),
    ("release", "handoff"),
]


@dataclass
class MethodSpec:
    name: str
    use_instance_id: bool
    use_uncertainty: bool
    use_ambiguity_ask: bool
    use_lease: bool
    use_mask_verify: bool


class ISMMController:
    def __init__(self, method: MethodSpec, affect: Affect = Affect("calm", 0.8),
                 max_delay: float = 0.1, q_min: float = 0.35):
        self.method = method
        self.affect = affect
        self.max_delay = max_delay
        self.q_min = q_min
        self.tracker = InstanceTracker()
        self.selector = InstanceMaterialSelector(build_materials())
        self.leases = LeaseManager()
        self.target_uid: Optional[int] = None
        self.chunk_idx = 0
        self.passed_chunks: List[str] = []
        self.waits = 0
        self.asks = 0
        self.false_verifies = 0
        self.steps_used = 0
        self.violations = 0
        self.blocked = 0
        self._ask_skip = 0
        self.handoff_done = False
        self.completed = False
        self.violation_counted = False

    def plan(self, frame: Dict[str, Any]) -> None:
        t = frame["t"]
        tracks = self.tracker.update(frame["obs"], t,
                                     use_instance_id=self.method.use_instance_id)
        referred = [ob for ob in frame["obs"] if ob.referred]
        if referred:
            ref = referred[0]
            for uid, tr in tracks.items():
                if tr.cls == ref.cls and mask_iou(tr.mask, ref.mask) > 0.5:
                    self.target_uid = uid
                    break
        if self.target_uid is None and tracks:
            self.target_uid = min(tracks)
        if self.target_uid is not None and self.method.use_lease:
            self.leases.acquire(self.target_uid, "robot_A", t, self.max_delay)

    def _ambiguity(self, tracks: Dict[int, Track]) -> float:
        if self.target_uid is None or self.target_uid not in tracks:
            return 0.0
        tgt = tracks[self.target_uid]
        best = 0.0
        for uid, tr in tracks.items():
            if uid == self.target_uid or tr.cls != tgt.cls:
                continue
            best = max(best, mask_iou(tgt.mask, tr.mask))
        return best

    def step(self, frame: Dict[str, Any]) -> Dict[str, Any]:
        t = frame["t"]
        self.steps_used += 1
        tracks = self.tracker.update(frame["obs"], t,
                                     use_instance_id=self.method.use_instance_id)
        if self.chunk_idx >= len(CHUNKS):
            self.completed = True
            return {"chunk": None, "verified": False, "action": "DONE", "executed": False}
        chunk_name, chunk_type = CHUNKS[self.chunk_idx]
        target = tracks.get(self.target_uid) if self.target_uid is not None else None
        Q = target.quality if target is not None else 0.0
        amb = self._ambiguity(tracks)

        # 实例混淆时的主动澄清（ASK）：本轮先询问、暂不执行
        if (self.method.use_ambiguity_ask and self._ask_skip <= 0
                and (amb >= 0.12 or (target is not None and Q < 0.25))):
            self.asks += 1
            self._ask_skip = 1
            return {"chunk": chunk_name, "verified": False, "action": "ASK",
                    "executed": False, "quality": round(Q, 3),
                    "ambiguity": round(amb, 3)}
        if self._ask_skip > 0:
            self._ask_skip -= 1

        action_space = ["gripper", "impedance"] if chunk_type == "grasp" else None
        mat, _ = self.selector.select(chunk_type, frame.get("state", {}),
                                      self.affect, Q,
                                      self.method.use_uncertainty, action_space)
        if mat is None:
            self.waits += 1
            return {"chunk": chunk_name, "verified": False, "action": "HOLD",
                    "executed": False, "quality": round(Q, 3),
                    "ambiguity": round(amb, 3)}

        if self.method.use_lease and self.target_uid is not None:
            self.leases.renew(self.target_uid, t, self.max_delay)
        verified, true_ok = self._verify(frame, chunk_name, chunk_type,
                                         target, Q, mat)
        if verified and not true_ok:
            self.false_verifies += 1

        # 交接：即使校验成功，也受多机租约与并发抓取约束
        if chunk_type == "handoff" or chunk_name == "release":
            if frame.get("concurrent_handoff", False):
                if self.method.use_lease:
                    self.blocked += 1
                else:
                    if not self.violation_counted:
                        self.leases.violate_if_unprotected(1)
                        self.violations += 1
                        self.violation_counted = True
                    verified = False
                    true_ok = False
            if chunk_name == "handoff":
                if self.method.use_lease and self.target_uid is not None:
                    lease = self.leases.transfer(self.target_uid, "robot_A", "robot_B",
                                                 t, self.max_delay, verified)
                    if lease is None:
                        verified = False
                    else:
                        self.handoff_done = True
                elif verified:
                    self.handoff_done = True
            if chunk_name == "release" and self.method.use_lease:
                if self.target_uid is None or not self.leases.valid(
                        self.target_uid, "robot_B", t):
                    verified = False

        if verified:
            self.passed_chunks.append(chunk_name)
            self.chunk_idx += 1
            if self.chunk_idx >= len(CHUNKS):
                self.completed = True
        return {
            "chunk": chunk_name,
            "verified": bool(verified),
            "true_ok": bool(true_ok),
            "action": "ACT",
            "executed": True,
            "quality": round(Q, 3),
            "ambiguity": round(amb, 3),
            "material": mat.name,
        }

    def _verify(self, frame: Dict[str, Any], chunk_name: str, chunk_type: str,
                target: Optional[Track], Q: float, mat: Material) -> Tuple[bool, bool]:
        """返回 (控制器自认校验结果, 外部真值校验结果)。"""
        flags = frame.get("flags", {})
        contact = frame.get("contact", (0.0, 0.0))
        gt_mask = frame.get("gt_target_mask")
        gt_ok = (flags.get("chunk_ok", True)
                 and not frame.get("ambiguous_physical", False)
                 and gt_mask is not None and point_in_mask(gt_mask, contact))

        if not self.method.use_mask_verify:
            # 消融：仅用块级力/位姿标志，不检查实例掩码与身份
            ctrl_ok = bool(flags.get("chunk_ok", True))
            return ctrl_ok, bool(gt_ok)

        if target is None or Q < self.q_min:
            return False, bool(gt_ok)
        mask_ok = point_in_mask(target.mask, contact)
        if chunk_name in ("approach", "grasp", "carry", "place"):
            ctrl_ok = bool(flags.get("chunk_ok", True)) and bool(mask_ok)
        else:  # handoff / release
            ctrl_ok = bool(flags.get("chunk_ok", True)) and bool(mask_ok)
        return bool(ctrl_ok), bool(gt_ok)

    def metrics(self) -> Dict[str, Any]:
        return {
            "completed": self.completed,
            "chunk_ratio": len(self.passed_chunks) / len(CHUNKS),
            "false_verifies": self.false_verifies,
            "id_switches": self.tracker.id_switches,
            "violations": self.violations,
            "blocked": self.blocked,
            "asks": self.asks,
            "waits": self.waits,
            "steps": self.steps_used,
        }


# ==================== 7. 合成事件与多机评测 ====================

@dataclass
class MachineConfig:
    name: str
    seg_noise: float
    occlusion_rate: float
    ambiguity_rate: float
    latency: float


MACHINES = [
    MachineConfig("LAN_RTX", seg_noise=0.02, occlusion_rate=0.08,
                  ambiguity_rate=0.10, latency=0.02),
    MachineConfig("WiFi_Jetson", seg_noise=0.07, occlusion_rate=0.22,
                  ambiguity_rate=0.24, latency=0.12),
    MachineConfig("Congested_Edge", seg_noise=0.12, occlusion_rate=0.36,
                  ambiguity_rate=0.40, latency=0.60),
    MachineConfig("Skew_Het", seg_noise=0.17, occlusion_rate=0.44,
                  ambiguity_rate=0.48, latency=0.90),
]

METHODS = [
    MethodSpec("B1_LD_ROS (no-ID,no-mask)", False, False, False, False, False),
    MethodSpec("B2_ClassSeg+UQ", False, True, False, False, True),
    MethodSpec("B3_InstanceID", True, False, False, False, True),
    MethodSpec("B4_ISMM_no-Lease", True, True, True, False, True),
    MethodSpec("B5_ISMM_full", True, True, True, True, True),
]


def make_trace(machine: MachineConfig, seed: int, n_frames: int = 30) -> List[Dict[str, Any]]:
    rng = np.random.default_rng(seed * 10007 + sum(ord(c) for c in machine.name) % 997)
    H = W = 32
    # 目标 A（gt_id=0）与同类干扰 B（gt_id=1）随机游走
    pa = np.array([10.0, 10.0])
    pb = np.array([18.0, 16.0])
    amb_cooldown = 0
    frames: List[Dict[str, Any]] = []
    for k in range(n_frames):
        t = k * (0.10 + 0.04 * machine.latency)
        pa += rng.normal(0, 0.7, 2)
        pb += rng.normal(0, 0.7, 2)
        pa = np.clip(pa, 6, H - 7)
        pb = np.clip(pb, 6, H - 7)
        amb_physical = False
        far_dx = 10.0 if pa[0] < 15 else -10.0
        far_dy = 8.0 if pa[1] < 15 else -8.0
        near_dx = 3.2 if pa[0] < 20 else -3.2
        near_dy = 0.6 if pa[1] < 20 else -0.6
        if amb_cooldown > 0:
            # 上一帧刚发生混淆：干扰物移开并保持 2 帧冷却，模拟澄清/遮挡解除
            pb = np.clip(pa + np.array([far_dx, far_dy]), 6, H - 7)
            amb_cooldown -= 1
        elif rng.random() < machine.ambiguity_rate:
            # 制造同类别实例重叠/混淆（仅单帧，随后干扰物移开，模拟澄清）
            pb = np.clip(pa + np.array([near_dx, near_dy]), 6, H - 7)
            amb_physical = True
            amb_cooldown = 2
        else:
            # 非混淆帧保持实例间最小间距，避免随机游走造成额外重叠
            if np.linalg.norm(pa - pb) < 9.0:
                pb = np.clip(pa + np.array([far_dx, far_dy]), 6, H - 7)
        rA = 5 if rng.random() > machine.occlusion_rate else 4
        rB = 5
        mA = circle_mask((H, W), int(round(pa[1])), int(round(pa[0])), rA)
        mB = circle_mask((H, W), int(round(pb[1])), int(round(pb[0])), rB)
        occ = rng.random() < machine.occlusion_rate
        sA = float(np.clip(0.92 - (0.30 if occ else 0.0) + rng.normal(0, 0.04), 0.25, 0.99))
        sB = float(np.clip(0.86 + rng.normal(0, 0.05), 0.25, 0.99))
        uA = float(np.clip(0.04 + (0.35 if occ else 0.0) + machine.seg_noise * rng.random(), 0.0, 0.8))
        uB = float(np.clip(0.05 + machine.seg_noise * rng.random(), 0.0, 0.8))
        obs = [
            InstanceObservation("cup", mA, sA, uA, gt_id=0, referred=(k == 0), t=t),
            InstanceObservation("cup", mB, sB, uB, gt_id=1, referred=False, t=t),
        ]
        # 接触点位于目标 A 的真实掩码内（真值任务正确抓取点）
        ys, xs = np.nonzero(mA)
        idx = int(rng.integers(0, len(ys))) if len(ys) else 0
        contact = (float(ys[idx]), float(xs[idx])) if len(ys) else (0.0, 0.0)

        # 抓取标志偶尔首帧失败，模拟滑移/重试（与机器无关，保证配对）
        grip_ok = True
        if seed % 7 == 0 and k == 1:
            grip_ok = False
        flags = {
            "chunk_ok": grip_ok if k <= 2 else True,
            "grip_force_ok": grip_ok,
            "pose_and_force_ok": True,
        }
        concurrent = bool(rng.random() < min(0.75, 0.05 + machine.latency / 1.2))
        frames.append({
            "t": t,
            "obs": obs,
            "flags": flags,
            "contact": contact,
            "gt_target_mask": mA,
            "ambiguous_physical": amb_physical,
            "concurrent_handoff": concurrent,
            "state": {"slope_deg": 4.0, "roughness": 0.18, "arm_reach": 0.22,
                      "speed_norm": 0.4, "battery": 0.9},
        })
    return frames


def run_episode(method: MethodSpec, frames: List[Dict[str, Any]],
                affect: Affect, max_delay: float) -> Dict[str, Any]:
    ctrl = ISMMController(method, affect=affect, max_delay=max_delay)
    ctrl.plan(frames[0])
    traces = []
    for frame in frames[1:]:
        if ctrl.completed:
            break
        out = ctrl.step(frame)
        traces.append(out)
    # 外部真值成功 = 所有块都在真值掩码下通过，且没有所有权违规/误校验
    true_chunks_ok = all(
        tr.get("true_ok", False) for tr in traces
        if tr.get("verified", False)
    )
    n_verified = sum(1 for tr in traces if tr.get("verified", False))
    success = bool(ctrl.completed and n_verified == len(CHUNKS)
                   and ctrl.false_verifies == 0 and ctrl.violations == 0
                   and true_chunks_ok)
    m = ctrl.metrics()
    extra_steps = max(0, m["steps"] - len(CHUNKS))
    # 官方得分 rho：任务/块进度 + 安全 - 误校验 - 时延开销
    rho = (0.55 * m["chunk_ratio"] + 0.45 * float(success)
           - 0.60 * (m["violations"] > 0)
           - 0.18 * m["false_verifies"] / max(1, len(CHUNKS))
           - 0.025 * extra_steps
           - 0.04 * m["asks"])
    rho = float(np.clip(rho, 0.0, 1.0))
    return {
        "success": success,
        "rho": rho,
        "chunk_ratio": m["chunk_ratio"],
        "false_verifies": m["false_verifies"],
        "id_switches": m["id_switches"],
        "violations": m["violations"],
        "blocked": m["blocked"],
        "asks": m["asks"],
        "steps": m["steps"],
    }


def kendall_tau(rank_a: List[int], rank_b: List[int]) -> float:
    n = len(rank_a)
    conc = disc = 0
    for i in range(n):
        for j in range(i + 1, n):
            da = rank_a[i] - rank_a[j]
            db = rank_b[i] - rank_b[j]
            if da * db > 0:
                conc += 1
            elif da * db < 0:
                disc += 1
    return (conc - disc) / max(1, conc + disc)


def analyze(results: Dict[str, Dict[str, Dict[int, Dict[str, Any]]]],
            seeds: List[int]) -> Dict[str, Any]:
    """results[machine][method][seed] -> episode metrics. 输出配对/方差/秩分析。"""
    machines = [m.name for m in MACHINES]
    methods = [m.name for m in METHODS]
    # 单元格均值
    cell = {mc: {me: {} for me in methods} for mc in machines}
    for mc in machines:
        for me in methods:
            ms = results[mc][me]
            for key in ("rho", "success", "false_verifies", "id_switches",
                        "violations", "asks", "steps"):
                cell[mc][me][key] = float(np.mean([ms[s][key] for s in seeds]))
    pooled = {me: float(np.mean([cell[mc][me]["rho"] for mc in machines]))
              for me in methods}
    full_name = methods[-1]
    base_name = methods[0]
    # 配对差异（全文 vs B1）与 bootstrap 95% CI
    diffs = []
    per_machine_diff = {}
    for mc in machines:
        md = []
        for s in seeds:
            d = results[mc][full_name][s]["rho"] - results[mc][base_name][s]["rho"]
            diffs.append(d)
            md.append(d)
        per_machine_diff[mc] = float(np.mean(md))
    diffs_arr = np.asarray(diffs)
    rng = np.random.default_rng(12345)
    boots = []
    for _ in range(1000):
        idx = rng.integers(0, len(diffs_arr), len(diffs_arr))
        boots.append(float(np.mean(diffs_arr[idx])))
    ci = (float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5)))
    # 平衡三因子方差分解（方法 × 机器 × 配对种子）
    all_vals = []
    for mc in machines:
        for me in methods:
            for s in seeds:
                all_vals.append(results[mc][me][s]["rho"])
    y = np.asarray(all_vals)
    gm = y.mean()
    idx = 0
    ss_meth = ss_mach = ss_inter = ss_res = 0.0
    n_m, n_k, n_s = len(methods), len(machines), len(seeds)
    cell_means = {}
    for mi, me in enumerate(methods):
        for ki, mc in enumerate(machines):
            vals = [results[mc][me][s]["rho"] for s in seeds]
            cm = float(np.mean(vals))
            cell_means[(mi, ki)] = cm
    meth_means = [float(np.mean([cell_means[(mi, ki)] for ki in range(n_k)]))
                  for mi in range(n_m)]
    mach_means = [float(np.mean([cell_means[(mi, ki)] for mi in range(n_m)]))
                  for ki in range(n_k)]
    ss_meth = n_k * n_s * sum((m - gm) ** 2 for m in meth_means)
    ss_mach = n_m * n_s * sum((m - gm) ** 2 for m in mach_means)
    for mi, me in enumerate(methods):
        for ki, mc in enumerate(machines):
            ss_inter += n_s * (cell_means[(mi, ki)] - meth_means[mi]
                               - mach_means[ki] + gm) ** 2
            for s in seeds:
                v = results[mc][me][s]["rho"]
                ss_res += (v - cell_means[(mi, ki)]) ** 2
    ss_tot = ss_meth + ss_mach + ss_inter + ss_res
    var_share = {
        "method": ss_meth / ss_tot,
        "machine": ss_mach / ss_tot,
        "method_x_machine": ss_inter / ss_tot,
        "residual": ss_res / ss_tot,
    }
    # 每机器排名与相对 pooled 的 Kendall tau
    pooled_order = sorted(methods, key=lambda me: -pooled[me])
    pooled_rank = {me: i for i, me in enumerate(pooled_order)}
    machine_ranks = {}
    taus = []
    for mc in machines:
        order = sorted(methods, key=lambda me: -cell[mc][me]["rho"])
        rank = {me: i for i, me in enumerate(order)}
        machine_ranks[mc] = [me for me in order]
        taus.append(kendall_tau([pooled_rank[me] for me in methods],
                                [rank[me] for me in methods]))
    worst_machine = min(machines,
                        key=lambda mc: cell[mc][full_name]["rho"])
    worst_full = cell[worst_machine][full_name]["rho"]
    worst_base = cell[worst_machine][base_name]["rho"]
    return {
        "cell": cell, "pooled": pooled,
        "paired_diff": float(diffs_arr.mean()), "ci95": ci,
        "per_machine_diff": per_machine_diff,
        "var_share": var_share,
        "machine_ranks": machine_ranks,
        "mean_kendall_tau": float(np.mean(taus)),
        "worst_machine": worst_machine,
        "worst_full": worst_full, "worst_base": worst_base,
    }


# ==================== 8. 自检与演示 ====================

def demo() -> None:
    print("=" * 78)
    print("[Demo 1] 实例掩码跟踪：遮挡/重叠下保持实例身份（vs class-only）")
    H = W = 24
    mA1 = circle_mask((H, W), 8, 10, 5)
    mB1 = circle_mask((H, W), 15, 10, 5)
    # 第二帧：同类别干扰物分数更高且与目标部分重叠
    mA2 = circle_mask((H, W), 9, 10, 5)
    mB2 = circle_mask((H, W), 12, 10, 5)
    obs1 = [InstanceObservation("cup", mA1, 0.90, 0.05, gt_id=0, referred=True),
            InstanceObservation("cup", mB1, 0.80, 0.05, gt_id=1)]
    obs2 = [InstanceObservation("cup", mA2, 0.45, 0.35, gt_id=0),
            InstanceObservation("cup", mB2, 0.95, 0.05, gt_id=1)]
    tr_inst = InstanceTracker()
    tr_inst.update(obs1, 0.0, use_instance_id=True)
    tr_inst.update(obs2, 0.1, use_instance_id=True)
    tr_cls = InstanceTracker()
    tr_cls.update(obs1, 0.0, use_instance_id=False)
    tr_cls.update(obs2, 0.1, use_instance_id=False)
    print(f"  instance-ID tracker: id_switches={tr_inst.id_switches}, "
          f"tracks={len(tr_inst.tracks)}")
    print(f"  class-only  tracer: id_switches={tr_cls.id_switches}, "
          f"tracks={len(tr_cls.tracks)}")

    print("=" * 78)
    print("[Demo 2] 掩码质量 -> 安全边际/选材：低 Q 抬高边际或 HOLD")
    sel = InstanceMaterialSelector(build_materials())
    state = {"slope_deg": 4.0, "roughness": 0.18, "arm_reach": 0.22,
             "speed_norm": 0.4, "battery": 0.9}
    for q in (0.95, 0.45, 0.20):
        sel.last = None
        mat, cost = sel.select("grasp", state, Affect("anxious", 0.8), q,
                               use_uncertainty=True, action_space=["gripper", "impedance"])
        print(f"  Q={q:.2f} -> material={mat.name if mat else 'HOLD/None'}, "
              f"cost={cost:.3f}")
    mats_low, _ = sel.select("grasp", state, Affect("anxious", 0.8), 0.95,
                             use_uncertainty=False, action_space=["gripper", "impedance"])
    print(f"  无实例不确定性项 Q=0.95 -> {mats_low.name if mats_low else None}")

    print("=" * 78)
    print("[Demo 3] 多机所有权租约：并发交接被拦截，未受保护基线违约")
    lm = LeaseManager()
    l1 = lm.acquire(7, "robot_A", t=0.0, max_delay=0.4)
    blocked = lm.acquire(7, "robot_B", t=0.05, max_delay=0.4)
    ok_transfer = lm.transfer(7, "robot_A", "robot_B", t=0.10, max_delay=0.4, verify_ok=True)
    expired_check = lm.valid(7, "robot_B", t=l1.expiry + 1.0)
    print(f"  A acquire={bool(l1)}, concurrent B acquire={bool(blocked)}, "
          f"blocked_acquires={lm.blocked_acquires}")
    print(f"  transfer A->B={bool(ok_transfer)}, "
          f"post-TTL valid={expired_check}, violations={lm.violations}")

    print("=" * 78)
    print("[Demo 4] 多机评测：异构 4 机 × 5 方法 × 24 配对种子")
    seeds = list(range(24))
    results: Dict[str, Dict[str, Dict[int, Dict[str, Any]]]] = {}
    for mc in MACHINES:
        results[mc.name] = {me.name: {} for me in METHODS}
        for me in METHODS:
            for s in seeds:
                frames = make_trace(mc, s)
                affect = Affect(["calm", "anxious", "excited", "fatigued"][s % 4], 0.8)
                out = run_episode(me, frames, affect, max_delay=mc.latency + 0.2)
                results[mc.name][me.name][s] = out
    ana = analyze(results, seeds)
    header = f"{'machine':<15s} {'method':<26s} {'rho':>6s} {'succ':>6s} " \
             f"{'falseV':>6s} {'IDsw':>6s} {'viol':>5s} {'ask':>5s} {'steps':>6s}"
    print(header)
    for mc in MACHINES:
        for me in METHODS:
            c = ana["cell"][mc.name][me.name]
            print(f"{mc.name:<15s} {me.name:<26s} {c['rho']:6.3f} "
                  f"{c['success']:6.3f} {c['false_verifies']:6.3f} "
                  f"{c['id_switches']:6.3f} {c['violations']:5.3f} "
                  f"{c['asks']:5.2f} {c['steps']:6.2f}")
    print("-" * 78)
    d = ana["paired_diff"]
    ci = ana["ci95"]
    print(f"  paired diff (B5_full - B1_LD) rho = {d:+.3f}, "
          f"95% bootstrap CI [{ci[0]:+.3f}, {ci[1]:+.3f}]")
    print(f"  per-machine diff: " + ", ".join(
        f"{k}={v:+.3f}" for k, v in ana["per_machine_diff"].items()))
    vs = ana["var_share"]
    print(f"  variance share: method={vs['method']:.1%}, machine={vs['machine']:.1%}, "
          f"method×machine={vs['method_x_machine']:.1%}, residual={vs['residual']:.1%}")
    print(f"  pooled order: {sorted(ana['pooled'], key=lambda k: -ana['pooled'][k])}")
    print(f"  mean Kendall tau(machine rank vs pooled rank) = {ana['mean_kendall_tau']:.3f}")
    for mc, order in ana["machine_ranks"].items():
        print(f"    {mc:<15s}: {order[0]} > {order[1]} > {order[2]}")
    print(f"  worst machine={ana['worst_machine']}: "
          f"full={ana['worst_full']:.3f} vs base={ana['worst_base']:.3f}")

    print("=" * 78)
    print("[Demo 5] 实例条件化块编码跨机器一致性")
    def encode(cls: str, gt: int, q: float, machine: str) -> np.ndarray:
        seed_enc = sum(ord(c) for c in cls) * 131 + gt * 17
        rng = np.random.default_rng(seed_enc)
        base = np.zeros(8)
        base[0] = 0.7 if gt == 0 else -0.7   # 实例身份槽位
        base[1] = 0.3                        # 类别槽位
        base[2] = -0.2 if cls == "cup" else 0.2
        seg = np.array([q, 1.0 - q, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0])
        mach = {"LAN_RTX": 0.02, "WiFi_Jetson": 0.08,
                "Congested_Edge": 0.16, "Skew_Het": 0.24}[machine]
        return np.clip(base + 0.3 * seg + mach * rng.normal(0, 0.1, 8), -1, 1)
    def cos(a, b):
        return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-8))
    a1 = encode("cup", 0, 0.9, "LAN_RTX")
    a2 = encode("cup", 0, 0.5, "Skew_Het")
    b1 = encode("cup", 1, 0.9, "LAN_RTX")
    print(f"  same instance across LAN vs Skew cos={cos(a1, a2):.3f}")
    print(f"  same class diff instance cos={cos(a1, b1):.3f}")
    print("=" * 78)


if __name__ == "__main__":
    demo()
