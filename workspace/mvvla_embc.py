#!/usr/bin/env python3
"""MV-VLA-EMBC 最小可运行骨架。

核心：多视角 VLA + 跨视角几何一致性与动作分歧校准 + conformal 安全门控
+ 主动视角选择 + 事件自动机里程碑验证 + 不确定性感知的块级奖励。
真实系统应把 descriptor / MultiViewVLA 替换为 DINOv2/CLIP + 3D 融合与
action-chunk 流匹配头；本文件的几何/特征均为可复现的合成替代。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple
import hashlib
import numpy as np


def _unit(v: np.ndarray) -> np.ndarray:
    return v / (np.linalg.norm(v) + 1e-9)


def look_at(eye: Sequence[float], target: Sequence[float],
            up: Sequence[float] = (0.0, 0.0, 1.0)) -> np.ndarray:
    """OpenCV 约定 (x 右, y 下, z 前) 的 camera-to-world 4x4。"""
    eye = np.asarray(eye, dtype=float)
    target = np.asarray(target, dtype=float)
    up = np.asarray(up, dtype=float)
    z = _unit(target - eye)
    x = _unit(np.cross(z, up))
    y = np.cross(z, x)
    T = np.eye(4)
    T[:3, :3] = np.stack([x, y, z], axis=1)
    T[:3, 3] = eye
    return T


@dataclass
class View:
    name: str
    K: np.ndarray
    T_wc: np.ndarray
    depth: np.ndarray
    rgb: np.ndarray

    @property
    def R(self) -> np.ndarray:
        return self.T_wc[:3, :3]

    @property
    def t(self) -> np.ndarray:
        return self.T_wc[:3, 3]


def sample_scene(n: int = 20000, center=(0.0, 0.0, 1.5), radius: float = 0.45,
                 seed: int = 0) -> Tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    dirs = rng.normal(size=(n, 3))
    dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
    points = np.asarray(center) + radius * dirs
    colors = 0.5 + 0.5 * dirs
    return points, colors


def render_view(name: str, K: np.ndarray, T_wc: np.ndarray,
                points: np.ndarray, colors: np.ndarray,
                H: int = 24, W: int = 24) -> View:
    R, t = T_wc[:3, :3], T_wc[:3, 3]
    Xc = (points - t) @ R
    z = Xc[:, 2]
    valid = z > 0.1
    safe_z = np.where(valid, z, 1.0)
    u = K[0, 0] * Xc[:, 0] / safe_z + K[0, 2]
    v = K[1, 1] * Xc[:, 1] / safe_z + K[1, 2]
    ui = np.rint(u).astype(int)
    vi = np.rint(v).astype(int)
    ok = valid & (ui >= 0) & (ui < W) & (vi >= 0) & (vi < H)
    idx = vi[ok] * W + ui[ok]
    z_ok, c_ok = z[ok], colors[ok]
    order = np.argsort(z_ok)
    pix = idx[order]
    uniq, first = np.unique(pix, return_index=True)
    sel = order[first]
    depth = np.zeros(H * W)
    rgb = np.zeros((H * W, 3))
    depth[uniq] = z_ok[sel]
    rgb[uniq] = c_ok[sel]
    return View(name, K, T_wc, depth.reshape(H, W), rgb.reshape(H, W, 3))


def make_views(seed: int = 0, corrupt: Optional[int] = None,
               azimuths: Sequence[float] = (0.0, 90.0, 180.0, 270.0),
               elevation: float = 0.5, dist: float = 3.0,
               H: int = 24, W: int = 24) -> List[View]:
    points, colors = sample_scene(seed=seed)
    K = np.array([[45.0, 0.0, W / 2], [0.0, 45.0, H / 2], [0.0, 0.0, 1.0]])
    target = np.array([0.0, 0.0, 1.5])
    views = []
    for i, az in enumerate(azimuths):
        a = np.deg2rad(az)
        eye = np.array([dist * np.cos(a), dist * np.sin(a),
                        1.5 + dist * np.sin(elevation)])
        v = render_view(f"cam{i}", K, look_at(eye, target),
                        points, colors, H, W)
        if corrupt is not None and i == corrupt:
            rng = np.random.default_rng(1000 + seed)
            mask = v.depth > 0
            d = v.depth.copy()
            d[mask] = d[mask] * 1.15 + 0.05
            rgb = np.clip(v.rgb + rng.normal(0.0, 0.45, v.rgb.shape), 0.0, 1.0)
            v = View(v.name, v.K, v.T_wc, d, rgb)
        views.append(v)
    return views


# ==================== 多视角几何一致性 ====================

def backproject(view: View, max_points: int = 160) -> np.ndarray:
    H, W = view.depth.shape
    ys, xs = np.where(view.depth > 0)
    if len(xs) == 0:
        return np.zeros((0, 3))
    if len(xs) > max_points:
        sel = np.linspace(0, len(xs) - 1, max_points).astype(int)
        ys, xs = ys[sel], xs[sel]
    z = view.depth[ys, xs]
    fx, fy, cx, cy = view.K[0, 0], view.K[1, 1], view.K[0, 2], view.K[1, 2]
    Xc = np.stack([(xs - cx) / fx * z, (ys - cy) / fy * z, z], axis=1)
    return Xc @ view.R.T + view.t


def _ordered_geometry_error(src: View, dst: View, tol: float = 0.12) -> Optional[float]:
    pts = backproject(src)
    if len(pts) == 0:
        return None
    Xc = (pts - dst.t) @ dst.R
    z = Xc[:, 2]
    safe_z = np.where(z > 0.05, z, 1.0)
    u = dst.K[0, 0] * Xc[:, 0] / safe_z + dst.K[0, 2]
    v = dst.K[1, 1] * Xc[:, 1] / safe_z + dst.K[1, 2]
    ui = np.rint(u).astype(int)
    vi = np.rint(v).astype(int)
    H, W = dst.depth.shape
    ok = ((z > 0.05) & (ui >= 0) & (ui < W) & (vi >= 0) & (vi < H))
    if not np.any(ok):
        return None
    d2 = dst.depth[vi[ok], ui[ok]]
    z2 = z[ok]
    valid = d2 > 0
    if not np.any(valid):
        return None
    d2, z2 = d2[valid], z2[valid]
    # 若 dst 处深度明显更近，视为遮挡而非不一致。
    cand = d2 >= z2 * (1.0 - tol)
    if cand.sum() < 3:
        return None
    rel = np.abs(d2[cand] - z2[cand]) / np.maximum(d2[cand], z2[cand])
    return float(np.clip(np.median(rel), 0.0, 1.0))


def pair_geometry_error(a: View, b: View) -> float:
    vals = [e for e in (_ordered_geometry_error(a, b),
                        _ordered_geometry_error(b, a))
            if e is not None]
    return float(max(vals)) if vals else 0.0


# ==================== 多视角 VLA 与不确定性 ====================

def view_descriptor(view: View) -> np.ndarray:
    """简化的视角无关几何描述子；真实系统用几何对齐后的 ViT+3D token。"""
    mask = view.depth > 0
    if mask.sum() < 8:
        return np.zeros(8)
    d = view.depth[mask]
    q = np.percentile(d, [10, 50, 90])
    return np.array([
        d.mean() / 3.0, d.std() / 2.0, q[0] / 3.0, q[1] / 3.0,
        q[2] / 3.0, d.min() / 3.0, d.max() / 3.0, float(mask.mean()),
    ])


class MultiViewVLA:
    """多视角融合 VLA 策略的合成替代。"""

    def __init__(self, horizon: int = 4, act_dim: int = 2,
                 dim_lang: int = 8, dim_aff: int = 4, seed: int = 0):
        self.horizon = horizon
        self.act_dim = act_dim
        self.dim_lang = dim_lang
        self.dim_aff = dim_aff
        self.rng = np.random.default_rng(seed)
        self.W_head = self.rng.normal(0.0, 0.35,
                                      size=(8 + dim_lang + dim_aff,
                                            horizon * act_dim))

    def lang_code(self, text: str) -> np.ndarray:
        digest = hashlib.md5(text.encode("utf-8")).digest()
        rng = np.random.default_rng(int.from_bytes(digest[:4], "little"))
        return rng.normal(0.0, 0.5, size=self.dim_lang)

    @staticmethod
    def aff_code(affect: Dict[str, float]) -> np.ndarray:
        return np.array([affect.get("margin_boost", 0.05),
                         affect.get("speed_cap", 1.0),
                         affect.get("risk", 0.3),
                         affect.get("confidence", 0.8)], dtype=float)

    def features(self, views: Sequence[View]) -> np.ndarray:
        return np.stack([view_descriptor(v) for v in views], axis=0)

    def _chunk_from_feat(self, feat: np.ndarray, lang: np.ndarray,
                         aff: np.ndarray) -> np.ndarray:
        out = np.tanh(np.concatenate([feat, lang, aff]) @ self.W_head)
        return out.reshape(self.horizon, self.act_dim)

    def propose(self, views: Sequence[View], instruction: str,
                affect: Dict[str, float]) -> Tuple[np.ndarray, np.ndarray]:
        feats = self.features(views)
        lang = self.lang_code(instruction)
        aff = self.aff_code(affect)
        per_view = np.stack([
            self._chunk_from_feat(f, lang, aff).reshape(-1) for f in feats
        ], axis=0)
        fused = self._chunk_from_feat(feats.mean(axis=0), lang, aff)
        return fused, per_view

    def uncertainty(self, views: Sequence[View], instruction: str,
                    affect: Dict[str, float],
                    w_geo: float = 1.2, w_sem: float = 0.5,
                    w_act: float = 0.8) -> Tuple[float, Dict[str, float]]:
        n = len(views)
        geos = [pair_geometry_error(views[i], views[j])
                for i in range(n) for j in range(i + 1, n)]
        geo = float(np.mean(geos)) if geos else 0.6
        feats = self.features(views)
        mean_f = feats.mean(axis=0)
        sem_dist = float(np.mean(np.sum((feats - mean_f) ** 2, axis=1)))
        sem = 1.0 - float(np.exp(-sem_dist / 0.05))
        _, per_view = self.propose(views, instruction, affect)
        act = float(np.clip(np.mean(np.std(per_view, axis=0)) / 0.5, 0.0, 1.0))
        u = float(np.clip(w_geo * geo + w_sem * sem + w_act * act, 0.0, 1.0))
        return u, {"geo": geo, "sem": sem, "act": act}


# ==================== Conformal 安全门控 ====================

class ConformalGate:
    """以 clean 校准集上的不确定性分位数给出选择性执行阈值。"""

    def __init__(self, alpha: float = 0.1):
        self.alpha = alpha
        self.tau = 1.0

    def calibrate(self, scores: Sequence[float]) -> float:
        s = np.sort(np.asarray(scores, dtype=float))
        n = len(s)
        if n == 0:
            self.tau = 1.0
            return self.tau
        k = int(np.ceil((n + 1) * (1.0 - self.alpha))) - 1
        k = int(np.clip(k, 0, n - 1))
        self.tau = float(s[k])
        return self.tau

    def allow(self, u: float) -> bool:
        return u <= self.tau


# ==================== 主动视角选择 ====================

class ActiveViewSelector:
    def select(self, views: Sequence[View], vla: MultiViewVLA,
               instruction: str, affect: Dict[str, float],
               budget: int) -> Tuple[List[View], np.ndarray]:
        n = len(views)
        if n <= budget:
            return list(views), np.zeros(n)
        geo = np.zeros(n)
        for i in range(n):
            geo[i] = np.mean([pair_geometry_error(views[i], views[j])
                              for j in range(n) if j != i])
        feats = vla.features(views)
        sem = np.array([np.mean([np.sum((feats[i] - feats[j]) ** 2)
                                 for j in range(n) if j != i])
                        for i in range(n)])
        _, per_view = vla.propose(views, instruction, affect)
        act = np.mean(np.abs(per_view - per_view.mean(axis=0, keepdims=True)), axis=1)
        norm = lambda x: (x - x.min()) / (x.max() - x.min() + 1e-9)
        score = norm(geo) + norm(sem) + norm(act)
        keep = list(np.argsort(score)[:budget])
        return [views[i] for i in keep], score


# ==================== 事件自动机与块级验证 ====================

class EventAutomaton:
    def __init__(self, states: List[str], start: str, accepts: set,
                 milestones: set, transitions: Dict[Tuple[str, str], str]):
        self.states = states
        self.start = start
        self.accepts = accepts
        self.milestones = milestones | accepts
        self.transitions = transitions
        self.cur = start
        self.history = [start]

    def step(self, event: str) -> Optional[str]:
        nxt = self.transitions.get((self.cur, event))
        if nxt is not None:
            self.cur = nxt
            self.history.append(nxt)
        return nxt


def build_automaton() -> EventAutomaton:
    states = ["start", "reached", "grasped", "carried", "placed", "done"]
    transitions = {
        ("start", "reach_target"): "reached",
        ("reached", "grasp_success"): "grasped",
        ("grasped", "carry_complete"): "carried",
        ("carried", "place_ok"): "placed",
        ("placed", "release_ok"): "done",
    }
    return EventAutomaton(states, "start", {"done"},
                          {"reached", "grasped", "carried", "placed"},
                          transitions)


def verify_predicate(chunk_state: str, world: Dict[str, float]) -> bool:
    return {
        "reached": world.get("target_in_reach", 0.0) > 0.5,
        "grasped": world.get("grip_force_ok", 0.0) > 0.5,
        "carried": world.get("object_at_goal", 0.0) > 0.5,
        "placed": world.get("pose_and_force_ok", 0.0) > 0.5,
        "done": world.get("release_ok", 0.0) > 0.5,
    }.get(chunk_state, False)


# ==================== 块奖励与控制器 ====================

def mvvla_reward(world: Dict[str, float], action: np.ndarray,
                 affect: Dict[str, float], uncertainty: float,
                 loo_consistency: float) -> float:
    r_task = world.get("task_score_delta", 0.0)
    r_prog = world.get("progress_delta", 0.0)
    r_safe = -sum(max(0.0, v) ** 2 for v in world.get("safe_violations", []))
    r_smooth = -0.01 * float(np.sum(action ** 2))
    r_aff = -0.1 * (float(action[0]) - affect.get("speed_cap", 1.0)) ** 2
    r_unc = -(uncertainty + (1.0 - loo_consistency))
    return (1.0 * r_task + 0.5 * r_prog + 2.0 * r_safe
            + 0.1 * r_smooth + 0.2 * r_aff + 0.5 * r_unc)


def leave_one_out_consistency(views: Sequence[View], vla: MultiViewVLA,
                              instruction: str,
                              affect: Dict[str, float]) -> float:
    if len(views) < 2:
        return 0.0
    cons = []
    for i in range(len(views)):
        rest = [v for j, v in enumerate(views) if j != i]
        _, per_view = vla.propose(rest, instruction, affect)
        a_fused = per_view.mean(axis=0)
        _, pv_i = vla.propose([views[i]], instruction, affect)
        a_i = pv_i[0]
        denom = np.linalg.norm(a_fused) * np.linalg.norm(a_i) + 1e-8
        cons.append(float(np.clip(np.dot(a_fused, a_i) / denom, -1, 1)))
    return float(np.mean(cons))


class MVVLAEMBCController:
    def __init__(self, alpha: float = 0.1, view_budget: int = 3,
                 seed: int = 0, safe_limit: float = 0.2,
                 lr_lagrange: float = 0.05):
        self.vla = MultiViewVLA(seed=seed)
        self.gate = ConformalGate(alpha=alpha)
        self.selector = ActiveViewSelector()
        self.automaton = build_automaton()
        self.view_budget = view_budget
        self.safe_limit = safe_limit
        self.lr_lagrange = lr_lagrange
        self.lambda_safe = 0.5
        self.passed_chunks: List[str] = []
        self.history: List[Dict[str, object]] = []

    def calibrate(self, calib_view_sets: Sequence[Sequence[View]],
                  instruction: str, affect: Dict[str, float]) -> float:
        scores = [self.vla.uncertainty(v, instruction, affect)[0]
                  for v in calib_view_sets]
        return self.gate.calibrate(scores)

    def _decide_action(self, u: float, world: Dict[str, float],
                       affect: Dict[str, float]) -> Tuple[str, float]:
        risk = float(np.clip(world.get("risk", 0.0), 0.0, 1.0))
        if self.gate.allow(u) and risk <= 0.7:
            return "ACT", 1.0
        if u > self.gate.tau * 1.25:
            return "ASK", 0.0
        return "WAIT", 0.0

    def step(self, views: Sequence[View], instruction: str,
             affect: Dict[str, float], world: Dict[str, float],
             events: Optional[Sequence[str]] = None) -> Dict[str, object]:
        selected, view_scores = self.selector.select(
            views, self.vla, instruction, affect, self.view_budget)
        u, comps = self.vla.uncertainty(selected, instruction, affect)
        loo = leave_one_out_consistency(selected, self.vla, instruction, affect)
        action_kind, act_scale = self._decide_action(u, world, affect)
        chunk, _ = self.vla.propose(selected, instruction, affect)
        action = chunk[0] * act_scale
        r = mvvla_reward(world, action, affect, u, loo)

        violation = float(world.get("safety_violation", 0.0))
        self.lambda_safe = max(0.0, self.lambda_safe
                               + self.lr_lagrange * (violation - self.safe_limit))

        verified = False
        rolled_back = False
        if events:
            for ev in events:
                prev_state = self.automaton.cur
                nxt = self.automaton.step(ev)
                if nxt is not None:
                    ok = verify_predicate(nxt, world)
                    if ok:
                        self.passed_chunks.append(nxt)
                        verified = True
                    else:
                        # 仅回滚当前块，回到上一里程碑，不回滚已通过块
                        self.automaton.cur = prev_state
                        if self.automaton.history and self.automaton.history[-1] == nxt:
                            self.automaton.history.pop()
                        rolled_back = True
                        break

        out = {
            "selected": [v.name for v in selected],
            "view_scores": [round(float(s), 3) for s in view_scores],
            "uncertainty": round(u, 3),
            "components": {k: round(v, 3) for k, v in comps.items()},
            "loo_consistency": round(loo, 3),
            "action": action_kind,
            "reward": round(r, 3),
            "lambda_safe": round(self.lambda_safe, 3),
            "chunk_state": self.automaton.cur,
            "verified": verified,
            "rolled_back": rolled_back,
            "allowed": self.gate.allow(u),
        }
        self.history.append(out)
        return out


# ==================== 演示与自检 ====================

def demo() -> None:
    print("=" * 72)
    print("[Demo 1] 多视角几何一致性与不确定性：clean vs 单视角损坏")
    vla = MultiViewVLA(seed=0)
    affect = {"margin_boost": 0.05, "speed_cap": 1.0,
              "risk": 0.3, "confidence": 0.8}
    instruction = "把易碎杯子放到桌上"
    clean = make_views(seed=0, corrupt=None)
    corrupt = make_views(seed=0, corrupt=1)
    for name, vs in [("clean", clean), ("one_corrupt", corrupt)]:
        u, comps = vla.uncertainty(vs, instruction, affect)
        geos = [pair_geometry_error(vs[i], vs[j])
                for i in range(len(vs)) for j in range(i + 1, len(vs))]
        print(f"  {name:<12s} geo_pairs={[round(g, 3) for g in geos]}")
        print(f"               U={u:.3f} comps={ {k: round(v, 3) for k, v in comps.items()} }")

    print("=" * 72)
    print("[Demo 2] Conformal 校准与安全门控")
    ctrl = MVVLAEMBCController(alpha=0.1, view_budget=4, seed=0)
    calib = [make_views(seed=s, corrupt=None) for s in range(12)]
    tau = ctrl.calibrate(calib, instruction, affect)
    u_clean, _ = ctrl.vla.uncertainty(clean, instruction, affect)
    u_bad, _ = ctrl.vla.uncertainty(corrupt, instruction, affect)
    print(f"  tau={tau:.3f}  U_clean={u_clean:.3f} (allow={ctrl.gate.allow(u_clean)}) "
          f"U_corrupt={u_bad:.3f} (allow={ctrl.gate.allow(u_bad)})")
    assert ctrl.gate.allow(u_clean) and not ctrl.gate.allow(u_bad)

    print("=" * 72)
    print("[Demo 3] 主动视角选择：4 选 3 剔除损坏视角并恢复可执行")
    for budget in (4, 3):
        c = MVVLAEMBCController(alpha=0.1, view_budget=budget, seed=0)
        c.calibrate(calib, instruction, affect)
        world = {"risk": 0.2, "target_in_reach": 1.0}
        out = c.step(corrupt, instruction, affect, world,
                     events=["reach_target"])
        print(f"  budget={budget} selected={out['selected']} "
              f"U={out['uncertainty']} action={out['action']} "
              f"view_scores={out['view_scores']}")
        if budget == 3:
            assert "cam1" not in out["selected"]
            assert out["action"] == "ACT"

    print("=" * 72)
    print("[Demo 4] 事件自动机块验证 + 失败仅回滚当前块")
    c = MVVLAEMBCController(alpha=0.1, view_budget=3, seed=0)
    c.calibrate(calib, instruction, affect)
    ws = [
        ({"risk": 0.1, "target_in_reach": 1.0}, ["reach_target"]),
        ({"risk": 0.1, "target_in_reach": 1.0, "grip_force_ok": 0.0}, ["grasp_success"]),
        ({"risk": 0.1, "target_in_reach": 1.0, "grip_force_ok": 1.0}, ["grasp_success"]),
    ]
    for w, ev in ws:
        out = c.step(clean, instruction, affect, w, events=ev)
        print(f"  chunk_state={out['chunk_state']:<9s} action={out['action']:<4s} "
              f"verified={out['verified']} rolled_back={out['rolled_back']} "
              f"passed_chunks={c.passed_chunks}")
    assert c.passed_chunks == ["reached", "grasped"]
    print("=" * 72)
    print("MV-VLA-EMBC demo OK")


if __name__ == "__main__":
    demo()
