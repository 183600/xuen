#!/usr/bin/env python3
"""DiffRec-GFN: 失败恢复感知的扩散策略 + 几何泛化全身控制
第 8 轮灵感循环产物（承接第 7 轮 Geo-Flex-GNN）

核心创新：
1. 条件扩散策略生成多模态动作轨迹，替代单峰关节分布
2. 共形风险头在线检测失败，触发前缀修复式（inpainting）恢复扩散
3. 失败记忆库 + 安全回退，与 DIM-MW 意图信念和 Geo-Flex 几何图条件耦合
"""

import numpy as np
from dataclasses import dataclass, field
from typing import List, Tuple, Dict, Optional
import math

RNG = np.random.default_rng(20261230)

# ---------------- 环境与几何 ----------------

@dataclass
class Box:
    x: float
    y: float
    w: float
    h: float

    def signed_clearance(self, p: np.ndarray) -> float:
        dx = max(self.x - p[0], 0.0, p[0] - (self.x + self.w))
        dy = max(self.y - p[1], 0.0, p[1] - (self.y + self.h))
        if dx == 0.0 and dy == 0.0:
            return -min(p[0] - self.x, self.x + self.w - p[0],
                        p[1] - self.y, self.y + self.h - p[1])
        return math.hypot(dx, dy)


def min_clearance(traj: np.ndarray, boxes: List[Box]) -> float:
    c = 1e9
    for p in traj:
        for b in boxes:
            c = min(c, b.signed_clearance(p))
    return c


def collision_free(traj: np.ndarray, boxes: List[Box], margin: float = 0.15) -> bool:
    return min_clearance(traj, boxes) > margin


# ---------------- 条件扩散策略 ----------------

class TrajectoryDiffusion:
    """轻量轨迹扩散：x_k -> x_{k-1} 去噪，条件含起终点/意图/几何/失败 token。"""

    def __init__(self, horizon: int = 20, steps: int = 12):
        self.H = horizon
        self.K = steps

    def _base_path(self, start, goal, H):
        u = np.linspace(0.0, 1.0, H)[:, None]
        return start[None, :] * (1 - u) + goal[None, :] * u

    def _obstacle_guidance(self, traj, boxes, step_scale):
        g = np.zeros_like(traj)
        for i in range(len(traj)):
            for b in boxes:
                c = b.signed_clearance(traj[i])
                if c < 0.8:
                    # 从最近障碍质心向外推
                    center = np.array([b.x + b.w / 2, b.y + b.h / 2])
                    d = traj[i] - center
                    n = np.linalg.norm(d)
                    if n < 1e-6:
                        d = RNG.normal(size=2)
                        n = np.linalg.norm(d)
                    g[i] += (d / n) * (0.8 - max(c, 0.0)) * 1.5 * step_scale
        return g

    def sample(self, start, goal, boxes, intent_bias=None,
               failure_token: float = 0.0, prefix: Optional[np.ndarray] = None,
               detour_bias: float = 0.0, n_steps: Optional[int] = None) -> np.ndarray:
        K = n_steps or self.K
        H = self.H
        base = self._base_path(start, goal, H)
        if detour_bias != 0.0:
            direction = np.array([-(goal - start)[1], (goal - start)[0]])
            direction /= np.linalg.norm(direction) + 1e-9
            ramp = np.sin(np.linspace(0, np.pi, H))[:, None]
            base = base + detour_bias * direction[None, :] * ramp
        x = base + RNG.normal(scale=0.5 + 0.8 * failure_token, size=(H, 2))
        x[0] = start
        for k in range(K):
            s = (k + 1) / K
            # 去噪向条件均值收缩（DDIM 风格确定性主干）
            x = x + 0.45 * s * (base - x)
            # 几何约束引导（分类器引导近似）
            x = x + self._obstacle_guidance(x, boxes, 0.55 * s)
            # 意图先验偏置（DIM-MW 信念）
            if intent_bias is not None:
                x[1:] = x[1:] + 0.04 * s * intent_bias[None, :]
            # 恢复时冻结已执行前缀
            if prefix is not None:
                L = len(prefix)
                x[:L] = prefix
            schedule = 0.30 * (1 - s)
            x[1:] = x[1:] + RNG.normal(scale=schedule, size=(H - 1, 2))
            # 平滑
            x[1:-1] = 0.25 * x[:-2] + 0.5 * x[1:-1] + 0.25 * x[2:]
            x[0] = start
        return x

    def ensemble_risk(self, condition_fn, n_samples: int = 5) -> float:
        """采样分歧度：轨迹两两 Hausdorff 近似，用于 OOD/不确定风险。"""
        trajs = [condition_fn() for _ in range(n_samples)]
        d = 0.0
        for i in range(n_samples):
            for j in range(i + 1, n_samples):
                d += np.mean(np.linalg.norm(trajs[i] - trajs[j], axis=1))
        return float(d / (n_samples * (n_samples - 1) / 2))


# ---------------- 失败检测（共形风险头） ----------------

class ConformalRiskDetector:
    def __init__(self, alpha: float = 0.05, margin: float = 0.45):
        self.alpha = alpha
        self.margin = margin
        self.calib_scores: List[float] = []
        self.threshold = 1.0

    def risk(self, traj: np.ndarray, boxes: List[Box], progress: int) -> float:
        future = traj[max(0, progress):]
        if len(future) == 0:
            return 1.0
        c = min_clearance(future, boxes)
        # 风险打分：越小越危险；归一化到 [0,1]
        return float(np.clip((self.margin - c) / self.margin, 0.0, 1.0))

    def calibrate(self, scores: List[float]) -> None:
        self.calib_scores = sorted(scores)
        n = len(self.calib_scores)
        if n == 0:
            return
        idx = min(n - 1, int(math.ceil((1 - self.alpha) * (n + 1))) - 1)
        self.threshold = self.calib_scores[max(0, idx)]

    def detect(self, traj, boxes, progress) -> Tuple[bool, float]:
        r = self.risk(traj, boxes, progress)
        return r > max(self.threshold, 0.15), r


# ---------------- 失败记忆 / DiffRec-GFN ----------------

@dataclass
class FailureMemory:
    table: Dict[int, Dict[int, List[int]]] = field(default_factory=dict)
    episodes: int = 0

    def _entry(self, sig: int) -> Dict[int, List[int]]:
        if sig not in self.table:
            self.table[sig] = {1: [1, 1], -1: [1, 1]}  # [success, fail]
        return self.table[sig]

    def prefer_side(self, sig: int) -> int:
        e = self._entry(sig)
        p1 = e[1][0] / (e[1][0] + e[1][1])
        pm = e[-1][0] / (e[-1][0] + e[-1][1])
        if abs(p1 - pm) < 1e-9:
            return 1 if RNG.random() < 0.5 else -1
        return 1 if p1 > pm else -1

    def update(self, sig: int, side: int, success: bool) -> None:
        self.episodes += 1
        e = self._entry(sig)
        e[side][0 if success else 1] += 1

    def summary(self) -> Dict[int, Dict[int, int]]:
        return {sig: {s: v[0] for s, v in e.items()} for sig, e in self.table.items()}


class DiffRecGFN:
    def __init__(self, horizon: int = 20, max_retries: int = 1,
                 rewind: int = 3, n_candidates: int = 4,
                 detector: Optional[ConformalRiskDetector] = None):
        self.diff = TrajectoryDiffusion(horizon=horizon)
        self.detector = detector or ConformalRiskDetector()
        self.memory = FailureMemory()
        self.max_retries = max_retries
        self.rewind = rewind
        self.n_candidates = n_candidates

    def plan(self, start, goal, boxes, intent_bias=None, failure_token=0.0):
        return self.diff.sample(start, goal, boxes, intent_bias=intent_bias,
                                failure_token=failure_token)

    def _failure_signature(self, prefix: np.ndarray, boxes, goal) -> int:
        """失败签名：障碍相对当前路径的有符号侧向位置（与障碍同侧/异侧）。"""
        p0 = prefix[-1]
        d = goal - p0
        n = np.linalg.norm(d)
        if n < 1e-6:
            return 0
        perp = np.array([-d[1], d[0]]) / n
        best_sig = 0
        best_clear = 1e9
        for b in boxes:
            center = np.array([b.x + b.w / 2, b.y + b.h / 2])
            rel = center - p0
            along = np.dot(rel, d / n)
            if along < 0:
                continue
            c = b.signed_clearance(p0)
            if c < best_clear:
                best_clear = c
                best_sig = 1 if np.dot(rel, perp) >= 0 else -1
        return best_sig if best_sig != 0 else 1

    def recover(self, executed: np.ndarray, goal, boxes, fail_idx: int,
                intent_bias=None, failure_token=1.0):
        """前缀修复式恢复：冻结已执行前缀，从安全检查点后退重扩散后缀。"""
        safe_end = max(1, fail_idx - self.rewind)
        prefix = executed[:safe_end].copy()
        sig = self._failure_signature(prefix, boxes, goal)
        side = self.memory.prefer_side(sig)  # 记忆存的是绕行方向
        start = prefix[-1]
        best = None
        used_side = side
        for attempt in range(self.max_retries):
            if self.max_retries > 1 and attempt == self.max_retries - 1:
                side = -side  # 末次尝试探索另一侧
            for cand in range(self.n_candidates):
                bias = side * (1.6 + 0.35 * attempt + 0.18 * cand)
                suffix = self.diff.sample(start, goal, boxes,
                                          intent_bias=intent_bias,
                                          failure_token=failure_token,
                                          prefix=prefix,
                                          detour_bias=bias)
                full = np.vstack([prefix[:-1], suffix])
                if collision_free(full, boxes, margin=0.1):
                    if best is None or min_clearance(full, boxes) > min_clearance(best, boxes):
                        best = full
                        used_side = side
            if best is not None and min_clearance(best, boxes) > 0.5:
                break
        if best is not None:
            self.memory.update(sig, used_side, True)
            return best, used_side, self.max_retries
        self.memory.update(sig, side, False)
        return None, side, self.max_retries


# ---------------- 仿真 ----------------

def make_scene(episode: int):
    """随机静态障碍 + 动态阻塞障碍；返回 boxes, dynamic_box, t_fail。"""
    boxes = [
        Box(3.0, 1.0, 1.0, 2.2),
        Box(5.5, 4.0, 1.2, 2.5),
    ]
    # 动态障碍：出现在名义路径中段，随机偏向一侧，另一侧可通过
    t_fail = int(RNG.integers(4, 10))
    progress = t_fail / 19.0
    nominal = np.array([1.0, 1.0]) * (1 - progress) + np.array([9.0, 9.0]) * progress
    side_block = RNG.choice([-1, 1])
    # 用垂直方向偏移，使障碍堵住路径，另一侧留 1.5 宽通道
    perp = np.array([-1.0, 1.0]) / math.sqrt(2)
    center = nominal + side_block * 0.9 * perp
    dyn = Box(center[0] - 1.2, center[1] - 1.2, 2.4, 2.4)
    return boxes, dyn, t_fail


def episode(mode: str, detector: ConformalRiskDetector):
    """mode: 'reactive' | 'diff_only' | 'diffrec' | 'diffrec_nomem'."""
    start = np.array([1.0, 1.0])
    goal = np.array([9.0, 9.0])
    boxes, dyn, t_fail = make_scene(0)
    intent_bias = RNG.normal(scale=0.15, size=2)

    diff = TrajectoryDiffusion()
    traj = diff.sample(start, goal, boxes, intent_bias=intent_bias)
    executed = [traj[0].copy()]
    collisions = 0
    recovered = False
    detected = False
    detect_step = None
    recovery_steps = 0
    fail_idx = None
    final_ok = False
    side_used = 0

    if mode == "reactive":
        # 无扩散：朝目标直走，遇障局部绕行（单侧贪心，可能被堵）
        p = start.copy()
        for t in range(25):
            p = p + 0.42 * (goal - p) / (np.linalg.norm(goal - p) + 1e-9)
            for b in boxes + [dyn]:
                if b.signed_clearance(p) < 0.3:
                    center = np.array([b.x + b.w / 2, b.y + b.h / 2])
                    d = p - center
                    n = np.linalg.norm(d)
                    if n > 1e-6:
                        p = p + 0.35 * d / n
            if any(b.signed_clearance(p) <= 0 for b in boxes + [dyn]):
                collisions += 1
                break
            if np.linalg.norm(p - goal) < 0.6:
                final_ok = True
                break
        return dict(ok=final_ok, collision=(collisions > 0), detected=False,
                    recovery=0.0, latency=0.0, side=0, recovered=False, tries=0.0,
                    path_len=float(sum(np.linalg.norm(np.array(executed[i + 1]) - executed[i])
                                       for i in range(len(executed) - 1))))

    # 扩散模式：执行轨迹，在 t_fail 注入动态障碍
    active_boxes = list(boxes)
    idx = 0
    steps = 0
    while idx < len(traj) and steps < 60:
        steps += 1
        if idx == t_fail:
            active_boxes.append(dyn)
        p = traj[idx]
        if idx >= 1 and (len(executed) <= idx or not np.allclose(executed[-1], p)):
            executed.append(p.copy())

        if mode in ("diffrec", "diffrec_nomem"):
            det, r = detector.detect(traj, active_boxes, idx)
            if det and not detected:
                detected = True
                detect_step = idx
                fail_idx = idx
                # 触发恢复
                model = DiffRecGFN(detector=detector)
                if mode == "diffrec_nomem":
                    model.memory = FailureMemory()  # 每 episode 无记忆
                # 用全局记忆：共享
                model.memory = SHARED_MEMORY if mode == "diffrec" else model.memory
                prefix_exec = np.array(executed)
                rec_traj, side, tries = model.recover(prefix_exec, goal, active_boxes,
                                                      fail_idx, intent_bias=intent_bias)
                recovery_steps = tries
                side_used = side
                if rec_traj is not None:
                    safe_end = max(1, fail_idx - model.rewind)
                    traj = rec_traj
                    recovered = True
                    executed = [traj[i].copy() for i in range(safe_end)]
                    idx = safe_end
                    continue

        # 碰撞检查
        if any(b.signed_clearance(p) <= 0.0 for b in active_boxes):
            collisions += 1
            break
        if np.linalg.norm(p - goal) < 0.5:
            final_ok = True
            break
        idx += 1

    path_len = float(sum(np.linalg.norm(np.array(executed[i + 1]) - executed[i])
                         for i in range(len(executed) - 1))) if len(executed) > 1 else 0.0
    return dict(ok=final_ok, collision=(collisions > 0), detected=detected,
                recovery=(1.0 if (recovered and final_ok) else 0.0),
                latency=(1.0 if detected else 0.0),
                side=side_used, recovered=recovered, tries=float(recovery_steps), path_len=path_len)


SHARED_MEMORY = FailureMemory()


def calibrate_detector(n_calib: int = 60) -> ConformalRiskDetector:
    det = ConformalRiskDetector(alpha=0.05)
    scores = []
    for _ in range(n_calib):
        start = np.array([1.0, 1.0])
        goal = np.array([9.0, 9.0])
        boxes, _, _ = make_scene(0)
        diff = TrajectoryDiffusion()
        traj = diff.sample(start, goal, boxes)
        s = det.risk(traj, boxes, 0)
        scores.append(s)
    det.calibrate(scores)
    return det


def run_benchmark(n: int = 200):
    global SHARED_MEMORY
    print("=" * 64)
    print("DiffRec-GFN Simulation (Round 8)")
    print("=" * 64)
    detector = calibrate_detector()
    print(f"[Calib] conformal alpha=0.05, threshold={detector.threshold:.4f}")

    results = {}
    for mode in ["reactive", "diff_only", "diffrec_nomem", "diffrec"]:
        SHARED_MEMORY = FailureMemory()
        rows = [episode(mode, detector) for _ in range(n)]
        ok = np.mean([r["ok"] and not r["collision"] for r in rows])
        coll = np.mean([r["collision"] for r in rows])
        det = np.mean([r["detected"] for r in rows if mode.startswith("diffrec")]) if mode.startswith("diffrec") else 0.0
        rec = np.mean([r["recovery"] for r in rows]) if mode.startswith("diffrec") else 0.0
        lat = np.mean([r["latency"] for r in rows]) if mode.startswith("diffrec") else 0.0
        plen = np.mean([r["path_len"] for r in rows if r["path_len"] > 0]) if any(r["path_len"] > 0 for r in rows) else 0.0
        tries = np.mean([r["tries"] for r in rows])
        results[mode] = dict(success=ok, collision=coll, detect=det, recovery=rec,
                             latency=lat, path_len=plen, tries=tries,
                             mem_success=SHARED_MEMORY.summary())
        print(f"{mode:15s} | success={ok:.3f} collision={coll:.3f} "
              f"detect={det:.3f} recover={rec:.3f} tries={tries:.2f} path={plen:.2f}")

    # 多模态多样性：同条件采样 20 条轨迹的终点/侧向方差
    start = np.array([1.0, 1.0]); goal = np.array([9.0, 9.0])
    diff = TrajectoryDiffusion()
    boxes, _, _ = make_scene(0)
    ts = [diff.sample(start, goal, boxes) for _ in range(20)]
    side_std = float(np.std([t[10, 0] - t[10, 1] for t in ts]))
    print(f"[Diversity] lateral std at midpoint = {side_std:.3f}")
    print(f"[Memory] success counts by signature={results['diffrec']['mem_success']}")
    return results


if __name__ == "__main__":
    run_benchmark()
