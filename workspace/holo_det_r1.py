#!/usr/bin/env python3
"""HOLO-Det: 长程任务中的层级目标检测与几何-信息增益感知调度
第 1 轮灵感循环产物（灵感词：目标检测 / 长程任务）
承接第 7 轮 Geo-Flex-GNN 的几何图 G 与 DIM-MW 的意图信念，
把目标检测从“每帧被动执行”改造成“由长程任务价值驱动的可控观测动作”。
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np

SEED = 20261230
ARENA = 10.0
N_OBJECTS = 10          # 每类唯一，共 10 类
N_STAGES = 8            # 长程子目标数
MAX_STEPS = 100
AGENT_SPEED = 0.42
REACH_RADIUS = 0.85

# 几何场参数：窄通道（对应 Geo-Flex-GNN 的 mu_c/mu_w 拓扑标签）
CORRIDORS = [
    (3.0, 1.0, 5.0, 9.0),   # 竖直窄通道
    (5.0, 5.0, 9.0, 7.0),   # 水平窄通道
]

# 观测模型参数
SIGMA_DET = 0.22
SIGMA_PROC = 0.02
SIGMA_VEL = 0.022
CLASS_CONF = 0.88
P_DET_VISIBLE = 0.92
P_DET_OCCLUDED = 0.02
P_OCC_VISIBLE_BASE = 0.012
P_OCC_VISIBLE_NARROW = 0.16
P_OCC_RECOVER = 0.24


# ---------------------------------------------------------------------------
# 1. 几何场：把静态环境压成可查询的稀疏几何先验（承接 Geo-Flex-GNN）
# ---------------------------------------------------------------------------
class GeometryField:
    """轻量几何图查询：返回节点局部碰撞比例 mu_c、通道宽度 mu_w 与风险度。"""

    def __init__(self, resolution: float = 0.5, arena: float = ARENA):
        self.res = resolution
        self.n = int(round(arena / resolution))
        self.mu_c = np.zeros((self.n, self.n))
        self.mu_w = np.ones((self.n, self.n))
        for x0, y0, x1, y1 in CORRIDORS:
            i0, i1 = int(x0 / resolution), math.ceil(x1 / resolution)
            j0, j1 = int(y0 / resolution), math.ceil(y1 / resolution)
            self.mu_c[i0:i1, j0:j1] = 0.55
            self.mu_w[i0:i1, j0:j1] = 0.30

    def query(self, p: np.ndarray) -> Dict[str, float]:
        i = int(np.clip(p[0] / self.res, 0, self.n - 1))
        j = int(np.clip(p[1] / self.res, 0, self.n - 1))
        mu_c = float(self.mu_c[i, j])
        mu_w = float(self.mu_w[i, j])
        risk = min(1.0, mu_c / max(mu_w * 2.0, 1e-6))
        return {"mu_c": mu_c, "mu_w": mu_w, "risk": risk}

    def criticality(self, p: np.ndarray) -> float:
        # 窄通道/高碰撞风险处给更高感知权重：g(v) = 1 + mu_c / mu_w
        q = self.query(p)
        return 1.0 + q["mu_c"] / max(q["mu_w"], 1e-6)


# ---------------------------------------------------------------------------
# 2. 环境与预生成观测表（公共随机数，保证基线公平）
# ---------------------------------------------------------------------------
@dataclass
class Episode:
    true_pos: np.ndarray        # (T+1, M, 2)
    true_cls: np.ndarray        # (M,)
    occluded: np.ndarray        # (T+1, M)
    det_hit: np.ndarray         # (T+1, M)
    det_pos: np.ndarray         # (T+1, M, 2)
    det_cls: np.ndarray         # (T+1, M)
    stages: np.ndarray          # (H,)
    agent_init: np.ndarray
    T: int


def generate_episode(rng: np.random.Generator, T: int = MAX_STEPS,
                     field: GeometryField = None) -> Episode:
    M = N_OBJECTS
    true_cls = rng.permutation(M)
    pos = rng.uniform(1.0, ARENA - 1.0, size=(M, 2))
    vel = rng.normal(0.0, SIGMA_VEL, size=(M, 2))
    true_pos = np.zeros((T + 1, M, 2))
    true_pos[0] = pos

    occ = np.zeros((T + 1, M), dtype=bool)
    for t in range(1, T + 1):
        pos = pos + vel + rng.normal(0.0, SIGMA_PROC, size=(M, 2))
        # 反射边界
        for d in range(2):
            lo = pos[:, d] < 0.8
            hi = pos[:, d] > ARENA - 0.8
            pos[lo, d] = 1.6 - pos[lo, d]
            pos[hi, d] = 2 * (ARENA - 0.8) - pos[hi, d]
            vel[lo | hi, d] *= -1.0
        true_pos[t] = pos
        for i in range(M):
            risk = field.query(pos[i])["risk"]
            if occ[t - 1, i]:
                p_rec = P_OCC_RECOVER * (1.0 - 0.55 * risk)
                occ[t, i] = rng.random() > p_rec
            else:
                p_occ = P_OCC_VISIBLE_BASE + P_OCC_VISIBLE_NARROW * risk
                occ[t, i] = rng.random() < p_occ

    # 预生成检测结果表：t=0 强制成功，给所有方法同一冷启动
    det_hit = np.zeros((T + 1, M), dtype=bool)
    det_pos = np.zeros((T + 1, M, 2))
    det_cls = np.zeros((T + 1, M), dtype=int)
    for t in range(T + 1):
        for i in range(M):
            p_hit = 1.0 if t == 0 else (P_DET_OCCLUDED if occ[t, i] else P_DET_VISIBLE)
            if t == 0 or rng.random() < p_hit:
                det_hit[t, i] = True
                det_pos[t, i] = true_pos[t, i] + rng.normal(0.0, SIGMA_DET, size=2)
                if t == 0 or rng.random() < CLASS_CONF:
                    det_cls[t, i] = int(true_cls[i])
                else:
                    wrong = rng.integers(0, M - 1)
                    if wrong >= true_cls[i]:
                        wrong += 1
                    det_cls[t, i] = int(wrong)

    stages = rng.permutation(M)[:N_STAGES]
    agent_init = np.array([ARENA / 2.0, ARENA / 2.0])
    return Episode(true_pos, true_cls, occ, det_hit, det_pos, det_cls,
                   stages, agent_init, T)


# ---------------------------------------------------------------------------
# 3. 对象信念：Kalman 跟踪 + 类别 Bayes 后验 + 几何-任务先验
# ---------------------------------------------------------------------------
class ObjectBelief:
    def __init__(self, n_classes: int):
        self.mu = np.zeros(4)
        self.cov = np.diag([25.0, 25.0, 1.0, 1.0])
        self.logp = np.zeros(n_classes)  # 均匀类别先验

    # 状态 [x, y, vx, vy]
    def predict(self):
        F = np.eye(4)
        F[0, 2] = F[1, 3] = 1.0
        Q = np.diag([SIGMA_PROC ** 2] * 2 + [SIGMA_VEL ** 2] * 2)
        self.mu = F @ self.mu
        self.cov = F @ self.cov @ F.T + Q

    def update(self, z_pos: np.ndarray, z_cls: int):
        H = np.zeros((2, 4))
        H[0, 0] = H[1, 1] = 1.0
        R = np.eye(2) * (SIGMA_DET ** 2)
        S = H @ self.cov @ H.T + R
        K = self.cov @ H.T @ np.linalg.inv(S)
        self.mu = self.mu + K @ (z_pos - H @ self.mu)
        self.cov = (np.eye(4) - K @ H) @ self.cov

        # 类别后验（类别混淆矩阵：对角 0.88，非对角均分）
        n = self.logp.shape[0]
        off = (1.0 - CLASS_CONF) / max(n - 1, 1)
        likelihood = np.full(n, off)
        likelihood[z_cls] = CLASS_CONF
        self.logp = self.logp + np.log(np.maximum(likelihood, 1e-12))
        self.logp = self.logp - self.logp.max()

    def class_probs(self) -> np.ndarray:
        e = np.exp(self.logp - self.logp.max())
        return e / e.sum()

    @property
    def pos(self) -> np.ndarray:
        return self.mu[:2]

    @property
    def pos_var(self) -> np.ndarray:
        return self.cov[:2, :2]

    def pos_std(self) -> float:
        return float(math.sqrt(max(trace2(self.pos_var) / 2.0, 1e-12)))

    def info_gain(self) -> float:
        # 二维位置高斯互信息上界：IG = log(1 + tr(P_pos)/(2 R))
        r = SIGMA_DET ** 2
        return float(max(0.0, math.log(1.0 + trace2(self.pos_var) / (2.0 * r))))


def trace2(A: np.ndarray) -> float:
    return float(A[0, 0] + A[1, 1])


class BeliefTracker:
    def __init__(self, n_objects: int, n_classes: int):
        self.objects = [ObjectBelief(n_classes) for _ in range(n_objects)]

    def predict(self):
        for b in self.objects:
            b.predict()

    def update(self, i: int, z_pos: np.ndarray, z_cls: int):
        self.objects[i].update(z_pos, z_cls)

    def class_logp_matrix(self) -> np.ndarray:
        return np.stack([b.logp for b in self.objects], axis=0)


# ---------------------------------------------------------------------------
# 4. 检测调度器：HOLO-Det（几何-任务-信息增益）
# ---------------------------------------------------------------------------
class HOLOScheduler:
    """把检测看成可控观测动作：只在任务价值/不确定性超过阈值时调用 ROI 检测。

    评分  score(i) = rel_i * IG_i * g(v_i)
      rel_i = P(class_i = 当前子目标任务类 | B_t)
      IG_i  = log(1 + tr(P_pos,i)/(2 R))     （期望信息增益）
      g(v_i)= 1 + mu_c/mu_w                   （几何关键度）
    门控：只有以下对象才进入候选
      - 当前目标类后验占优且位置标准差 > tol_track / max(g(v)-1, 0.6)  （跟踪需求）
      - 尚未建立足够类别置信度                              （探索需求）
    """

    def __init__(self, geometry: GeometryField, budget: int = 3,
                 tol_track: float = 0.42, cls_conf_th: float = 0.72):
        self.field = geometry
        self.budget = budget
        self.tol_track = tol_track
        self.cls_conf_th = cls_conf_th

    def select(self, tracker: BeliefTracker, target_cls: int) -> List[int]:
        cands = []
        # 是否已经找到目标类的高置信候选
        found_target = any(
            int(np.argmax(b.class_probs())) == target_cls
            and float(b.class_probs().max()) >= self.cls_conf_th
            for b in tracker.objects
        )
        for i, b in enumerate(tracker.objects):
            probs = b.class_probs()
            rel = float(probs[target_cls])
            conf = float(probs.max())
            pred_cls = int(np.argmax(probs))
            geom = self.field.criticality(b.pos)
            ig = b.info_gain()

            tracking_need = (
                pred_cls == target_cls
                and b.pos_std() > self.tol_track / max(geom - 1.0, 0.6)
            )
            exploring_need = (not found_target) and (conf < self.cls_conf_th)
            if tracking_need or exploring_need:
                score = rel * ig * geom
                if score > 1e-6:
                    cands.append((score, i))
        cands.sort(reverse=True)
        return [i for _, i in cands[: self.budget]]


# ---------------------------------------------------------------------------
# 5. 基线调度器
# ---------------------------------------------------------------------------
class RandomScheduler:
    def __init__(self, n_objects: int, budget: int = 2, seed: int = 0):
        self.M = n_objects
        self.budget = budget
        self.rng = np.random.default_rng(seed)

    def select(self, tracker: BeliefTracker, target_cls: int) -> List[int]:
        return list(self.rng.choice(self.M, size=min(self.budget, self.M),
                                    replace=False))


# ---------------------------------------------------------------------------
# 6. 单局仿真
# ---------------------------------------------------------------------------
@dataclass
class MethodStats:
    name: str
    success: bool = False
    stages_completed: int = 0
    steps_used: int = 0
    calls: int = 0
    hit_steps: int = 0
    total_steps: int = 0
    narrow_hit: int = 0
    narrow_total: int = 0
    stage_hit: List[int] = field(default_factory=lambda: [0] * N_STAGES)
    stage_total: List[int] = field(default_factory=lambda: [0] * N_STAGES)
    err_sum: float = 0.0
    err_steps: int = 0


def choose_target(tracker: BeliefTracker, target_cls: int,
                  agent: np.ndarray) -> Optional[Tuple[int, np.ndarray]]:
    """按类别后验 × 邻近性选择当前目标实例。"""
    best = None
    best_score = -1e9
    for i, b in enumerate(tracker.objects):
        p = float(b.class_probs()[target_cls])
        dist = float(np.linalg.norm(b.pos - agent))
        score = p / (1.0 + 0.15 * dist)
        if score > best_score:
            best_score = score
            best = (i, b.pos.copy(), p)
    if best is None or best[2] < 1e-4:
        return None
    return best[0], best[1]


def run_episode(ep: Episode, method: str, field: GeometryField) -> MethodStats:
    T, M, H = ep.T, N_OBJECTS, N_STAGES
    rng0 = np.random.default_rng(SEED)
    st = MethodStats(name=method)
    agent = ep.agent_init.copy()
    stage = 0
    calls = 0
    hit_steps = 0
    total_steps = 0
    narrow_hit = 0
    narrow_total = 0
    stage_hit = [0] * N_STAGES
    stage_total = [0] * N_STAGES
    err_sum = 0.0
    err_steps = 0

    use_memory = method != "FrameDet"
    tracker = BeliefTracker(M, M) if use_memory else None
    geometry = field
    sched = None
    if method == "HOLO-Det":
        sched = HOLOScheduler(geometry, budget=3)
    elif method == "HOLO-NoGeo":
        sched = HOLOScheduler(GeometryFieldFlat(), budget=3)
    elif method == "RandomBudget":
        sched = RandomScheduler(M, budget=2, seed=SEED + 7)

    periodic_every = 4
    initial_only = method == "InitOnlyMem"

    # t=0 公共冷启动：所有方法执行一次全场景检测（成本 M）
    if use_memory:
        for i in range(M):
            if ep.det_hit[0, i]:
                tracker.update(i, ep.det_pos[0, i], ep.det_cls[0, i])
        calls += M
    else:
        current_det = {}
        for i in range(M):
            if ep.det_hit[0, i]:
                current_det[i] = (ep.det_pos[0, i].copy(), int(ep.det_cls[0, i]))
        calls += M

    # 无记忆基线保存当前帧观测
    if not use_memory:
        current_det: Dict[int, Tuple[np.ndarray, int]] = {}
        for i in range(M):
            if ep.det_hit[0, i]:
                current_det[i] = (ep.det_pos[0, i].copy(), int(ep.det_cls[0, i]))

    def run_detection(indices: List[int], t: int):
        nonlocal calls, current_det
        for i in indices:
            calls += 1
            if ep.det_hit[t, i]:
                if use_memory:
                    tracker.update(i, ep.det_pos[t, i], ep.det_cls[t, i])
                else:
                    current_det[i] = (ep.det_pos[t, i].copy(), int(ep.det_cls[t, i]))
            elif not use_memory:
                current_det.pop(i, None)

    if use_memory:
        # 对 t=0 后立刻预测到 t=1 由循环统一处理
        pass

    for t in range(1, T + 1):
        target_cls = int(ep.stages[stage])

        if use_memory:
            tracker.predict()
        else:
            current_det = {}

        # ---------------- 观测动作 ----------------
        if method == "FrameDet":
            run_detection(list(range(M)), t)
        elif method == "FullMem":
            run_detection(list(range(M)), t)
        elif method == "InitOnlyMem":
            pass
        elif method == "PeriodicMem":
            if t % periodic_every == 0:
                run_detection(list(range(M)), t)
        else:
            sel = sched.select(tracker, target_cls)
            run_detection(sel, t)

        # ---------------- 目标推断 ----------------
        est_obj = None
        est_pos = None
        est_prob = 0.0
        if use_memory:
            res = choose_target(tracker, target_cls, agent)
            if res is not None:
                est_obj, est_pos, est_prob = res[0], res[1], None
                est_prob = float(tracker.objects[est_obj].class_probs()[target_cls])
        else:
            # 无记忆：只用本帧检测结果
            best_score = -1e9
            for i, (p, c) in current_det.items():
                if c == target_cls:
                    score = 1.0 / (1.0 + 0.15 * float(np.linalg.norm(p - agent)))
                    if score > best_score:
                        best_score = score
                        est_obj = i
                        est_pos = p
                        est_prob = 1.0
            if est_pos is None:
                est_obj, est_pos, est_prob = None, None, 0.0

        # ---------------- 局部化命中与误差统计 ----------------
        true_target_idx = int(np.where(ep.true_cls == target_cls)[0][0])
        true_target_pos = ep.true_pos[t, true_target_idx]
        total_steps += 1
        in_narrow = field.query(true_target_pos)["risk"] > 0.5
        if in_narrow:
            narrow_total += 1
        stage_total[stage] += 1
        if est_pos is not None:
            err = float(np.linalg.norm(est_pos - true_target_pos))
            if err <= REACH_RADIUS:
                hit_steps += 1
                stage_hit[stage] += 1
                if in_narrow:
                    narrow_hit += 1
            err_sum += err
            err_steps += 1
        else:
            err_sum += ARENA
            err_steps += 1

        # ---------------- 运动与子目标推进 ----------------
        if est_pos is not None:
            delta = est_pos - agent
            d = float(np.linalg.norm(delta))
            if d > 1e-9:
                agent = agent + delta / d * min(AGENT_SPEED, d)
        if float(np.linalg.norm(agent - true_target_pos)) <= REACH_RADIUS:
            stage += 1
            if stage >= H:
                break

        # 若长时间无观测且未完成，以可选随机扰动避免完全卡死（保持确定性）
        if est_pos is None and t % 17 == 0:
            agent = agent + rng0.normal(0.0, 0.05, size=2)
            agent = np.clip(agent, 0.5, ARENA - 0.5)

    st.success = stage >= H
    st.stages_completed = stage
    st.steps_used = t
    st.calls = calls
    st.hit_steps = hit_steps
    st.total_steps = total_steps
    st.narrow_hit = narrow_hit
    st.narrow_total = narrow_total
    st.stage_hit = stage_hit
    st.stage_total = stage_total
    st.err_sum = err_sum
    st.err_steps = err_steps
    return st


class GeometryFieldFlat(GeometryField):
    """消融：去掉几何关键度（mu_c=0, mu_w=1）。"""

    def __init__(self):
        super().__init__()
        self.mu_c[:] = 0.0
        self.mu_w[:] = 1.0

    def query(self, p: np.ndarray) -> Dict[str, float]:
        return {"mu_c": 0.0, "mu_w": 1.0, "risk": 0.0}


# ---------------------------------------------------------------------------
# 7. 实验：多回合对比
# ---------------------------------------------------------------------------
def evaluate(n_episodes: int = 30, T: int = MAX_STEPS):
    field = GeometryField()
    rng = np.random.default_rng(SEED)
    eps = [generate_episode(rng, T=T, field=field) for _ in range(n_episodes)]
    methods = ["FrameDet", "FullMem", "PeriodicMem", "RandomBudget",
               "InitOnlyMem", "HOLO-NoGeo", "HOLO-Det"]

    results = {}
    for m in methods:
        stats = [run_episode(ep, m, field) for ep in eps]
        succ = np.mean([s.success for s in stats])
        stages = np.mean([s.stages_completed for s in stats]) / N_STAGES
        steps = np.mean([s.steps_used for s in stats])
        calls = np.mean([s.calls for s in stats])
        hit = sum(s.hit_steps for s in stats) / max(1, sum(s.total_steps for s in stats))
        rmse = math.sqrt(max(0.0, (sum((s.err_sum ** 2) / max(1, s.err_steps) for s in stats)) / len(stats))) if False else None
        mae = np.mean([s.err_sum / max(1, s.err_steps) for s in stats])
        nhit = sum(s.narrow_hit for s in stats) / max(1, sum(s.narrow_total for s in stats))
        sh = np.sum([s.stage_hit for s in stats], axis=0)
        stt = np.sum([s.stage_total for s in stats], axis=0)
        half = N_STAGES // 2
        early_hit = sh[:half].sum() / max(1, stt[:half].sum())
        late_hit = sh[half:].sum() / max(1, stt[half:].sum())
        eff = stages / max(calls, 1e-9) * 1000.0  # 每千次检测调用完成的阶段数
        results[m] = dict(success=succ, stage_frac=stages, steps=steps,
                          calls=calls, hit=hit, mae=mae, narrow_hit=nhit,
                          early_hit=early_hit, late_hit=late_hit, eff=eff)
    return results, eps


def print_results(results):
    print(f"{'方法':<14}{'任务成功率':>10}{'阶段完成':>10}{'局部化命中':>10}"
          f"{'窄区命中':>9}{'早程命中':>9}{'晚程命中':>9}{'平均步数':>9}"
          f"{'检测调用':>9}{'每阶段调用':>11}{'定位MAE':>9}{'阶段/千调用':>11}")
    print("-" * 130)
    for name, r in results.items():
        per_stage = r['calls'] / max(1e-9, r['stage_frac'] * N_STAGES)
        print(f"{name:<14}{r['success']*100:>9.1f}%{r['stage_frac']*100:>9.1f}%"
              f"{r['hit']*100:>9.1f}%{r['narrow_hit']*100:>8.1f}%"
              f"{r['early_hit']*100:>8.1f}%{r['late_hit']*100:>8.1f}%"
              f"{r['steps']:>9.1f}{r['calls']:>9.1f}{per_stage:>11.1f}"
              f"{r['mae']:>9.2f}{r['eff']:>11.2f}")


if __name__ == "__main__":
    print("=" * 92)
    print("HOLO-Det Round 1: Object Detection as Active Perception for Long-horizon Tasks")
    print("=" * 92)
    res, _ = evaluate(n_episodes=50, T=MAX_STEPS)
    print_results(res)
    print("=" * 92)
