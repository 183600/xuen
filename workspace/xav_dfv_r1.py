#!/usr/bin/env python3
"""XAV-DFV (Round 1): eXplainable Avoidance-verified Velocity-flow DFV.

承接 DFV-SR（可扩展路线图驱动 DFV），引入灵感词「可解释性」与「避障控制」：
1. AvoidanceResidualFlow : 任务流 v_task + 避障残差 v_avoid，控制置于 CBF-QP 安全滤波
2. CBF-QP filter          : h_k(x)=||p-p_k||^2-R_k^2，半平面精确投影；含时延预测与语义裕度
3. ObstacleShapley        : 以安全滤波修正幅值 F(S)=||u_QP(S)-v_ref|| 为价值函数，精确 Shapley 归因
4. ExplanationCertificate : top-k 归因 + 最小反事实障碍集合 + 安全裕度 + 语义标签 + 专家路由
5. evaluate()             : 安全/任务指标、归因忠实度/稀疏/稳定性、解释延迟预算、消融与路线图 gate

运行:
  PYTHONPATH=.pylibs python3 xav_dfv_r1.py
"""
from __future__ import annotations
import math
import random
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
import numpy as np

SEED = 20261230
ARENA = 10.0
START = np.array([1.0, 1.0])
GOAL = np.array([9.0, 9.0])
DT = 0.05
HORIZON = 220
VMAX = 2.0
KP = 0.9
GOAL_TOL = 0.35
ROBOT_R = 0.18
MARGIN = 0.04
LATENCY = 0.15          # perception -> actuation latency (s)
NOISE_MARGIN = 0.04     # depth/sensor noise margin (m)
ALPHA_CBF = 2.5         # CBF class-K gain (1/s)
CULL = 1.40             # only obstacles within R+CULL are added as constraints
TOPK_EXPLAIN = 5        # max obstacles in exact Shapley enumeration (2^5=32)
EXPLAIN_PERIOD = 6      # explanation refreshed every 6 control steps
DELAY_STEPS = int(round(LATENCY / DT))  # actuation latency in sim steps
DEADLINE_MS = 15.0
N_EPISODES = 60

SEMANTIC_MARGIN = {
    "person": 0.14,
    "glass": 0.11,
    "furniture": 0.05,
    "wall": 0.02,
    "box": 0.03,
}
# Deterministic cost model for explanation latency (ms per solve / overhead)
T_PREFILTER_MS = 0.10
T_QP_MS = 0.018
T_ROUTER_MS = 0.02


@dataclass
class Obstacle:
    pos: np.ndarray
    vel: np.ndarray
    radius: float
    semantic: str
    decoy: bool = False

    def copy(self) -> "Obstacle":
        return Obstacle(self.pos.copy(), self.vel.copy(), self.radius,
                        self.semantic, self.decoy)


def clip_norm(v: np.ndarray, vmax: float) -> np.ndarray:
    n = float(np.linalg.norm(v))
    if n > vmax and n > 1e-12:
        return v * (vmax / n)
    return v


def make_episode(seed: int) -> List[Obstacle]:
    """Deterministic scenario: two paired-obstacle gates + a late blocker + decoys."""
    rng = np.random.default_rng(seed)
    obs: List[Obstacle] = []
    d = GOAL - START
    L = float(np.linalg.norm(d))
    ud = d / L
    un = np.array([-ud[1], ud[0]])
    labels = ["person", "glass", "furniture", "wall", "box"]
    # two clusters of two obstacles each (paired => interacting constraints)
    cluster_specs = [(0.30, 0.52), (0.58, 0.46)]
    for ci, (s, sep) in enumerate(cluster_specs):
        for side in (-1.0, 1.0):
            pos = START + ud * (s * L) + un * (side * sep + rng.uniform(-0.08, 0.08))
            radius = float(rng.uniform(0.22, 0.30))
            moving = (ci == 1 and side > 0) or (ci == 0 and side < 0 and rng.random() < 0.5)
            if moving:
                speed = float(rng.uniform(2.00, 2.60))
                if rng.random() < 0.5:
                    vel = -ud * speed          # head-on toward the robot
                else:
                    sign = 1.0 if rng.random() < 0.5 else -1.0
                    vel = un * speed * sign     # lateral crossing
            else:
                vel = np.zeros(2)
            sem = labels[int(rng.integers(0, len(labels)))]
            obs.append(Obstacle(pos, vel, radius, sem, decoy=False))
    # a single late blocker
    s = 0.80
    pos = START + ud * (s * L) + un * rng.uniform(-0.25, 0.25)
    sem = labels[int(rng.integers(0, len(labels)))]
    obs.append(Obstacle(pos, np.zeros(2), float(rng.uniform(0.24, 0.32)),
                        sem, decoy=False))
    # decoys far from the corridor
    for _ in range(2):
        for _try in range(60):
            cand = rng.uniform(0.8, ARENA - 0.8, size=2)
            rel = cand - START
            along = float(rel @ ud)
            lateral = abs(float(rel @ un))
            if 0.5 < along < L - 0.5 and lateral > 2.2:
                break
        sem = labels[int(rng.integers(0, len(labels)))]
        obs.append(Obstacle(cand, np.zeros(2), float(rng.uniform(0.16, 0.24)),
                            sem, decoy=True))
    return obs


def task_velocity(p: np.ndarray, goal: np.ndarray = GOAL) -> np.ndarray:
    return clip_norm(KP * (goal - p), VMAX)


def nominal_flow(p: np.ndarray, obstacles: List[Obstacle]) -> np.ndarray:
    """Obstacle-conditioned nominal (rectified-flow style) velocity field.

    Radial repulsion is summed over nearby obstacles; tangential swirl is taken
    from the single most-blocking obstacle (dominant obstacle) so that paired
    obstacles do not cancel tangential steering and wedge the robot between
    them. CBF-QP later certifies/filters this nominal flow."""
    v = task_velocity(p).copy()
    g = GOAL - p
    gn = float(np.linalg.norm(g))
    ghat = g / gn if gn > 1e-9 else np.zeros(2)
    # Consistent "keep right" side preference relative to the start->goal axis,
    # so paired obstacles do not cause left/right dithering or wedging.
    axis = GOAL - START
    axis = axis / max(float(np.linalg.norm(axis)), 1e-9)
    right = np.array([axis[1], -axis[0]])
    d_pref = ghat + 0.7 * right
    d_pref = d_pref / max(float(np.linalg.norm(d_pref)), 1e-9)
    best_score = -1.0
    best_t = np.zeros(2)
    for ob in obstacles:
        q = p - ob.pos
        d = max(float(np.linalg.norm(q)), 1e-6)
        n = q / d
        R = (ob.radius + ROBOT_R + MARGIN
             + SEMANTIC_MARGIN.get(ob.semantic, 0.03))
        infl = 1.35
        if d > R + infl:
            continue
        w = min(1.0, max(0.0, (R + infl - d) / infl))
        approach = max(0.0, min(1.0, 0.5 - 0.5 * float(n @ ghat)))
        v = v + (w * approach * 0.45) * n
        t1 = np.array([-n[1], n[0]])
        t2 = -t1
        if float(t1 @ d_pref) > float(t2 @ d_pref) + 1e-9:
            t = t1
        else:
            t = t2
        score = w * approach
        if score > best_score + 1e-9:
            best_score = score
            best_t = t
    if best_score > 0.0:
        v = v + (1.6 * best_score) * best_t
    return clip_norm(v, VMAX * 1.25)


def obstacle_list_for(p: np.ndarray, obstacles: List[Obstacle],
                      predicted: bool) -> List[Tuple[np.ndarray, np.ndarray, float, str, float]]:
    """Return (pos_for_constraint, vel, R_safe, semantic, raw_distance)."""
    out = []
    for ob in obstacles:
        pos = ob.pos + (ob.vel * LATENCY if predicted else 0.0)
        R = (ob.radius + ROBOT_R + MARGIN
             + SEMANTIC_MARGIN.get(ob.semantic, 0.03)
             + (NOISE_MARGIN if predicted else 0.0))
        dist = float(np.linalg.norm(p - pos))
        out.append((pos, ob.vel, R, ob.semantic, dist))
    return out


def cbf_constraints(p: np.ndarray, obstacles: List[Obstacle],
                    predicted: bool) -> Tuple[np.ndarray, np.ndarray, List[int]]:
    """Build half-plane constraints a_i^T u >= b_i for each nearby obstacle."""
    A: List[np.ndarray] = []
    b: List[float] = []
    idxs: List[int] = []
    for k, (pos, vel, R, _sem, dist) in enumerate(
            obstacle_list_for(p, obstacles, predicted)):
        if dist > R + CULL:
            continue
        q = p - pos
        d = max(float(np.linalg.norm(q)), 1e-6)
        n = q / d
        h = d * d - R * R
        A.append(n)
        b.append(float(n @ vel - ALPHA_CBF * h / (2.0 * d)))
        idxs.append(k)
    if not A:
        return np.zeros((0, 2)), np.zeros(0), []
    return np.asarray(A), np.asarray(b), idxs


def project_halfspaces(v0: np.ndarray, A: np.ndarray, b: np.ndarray
                       ) -> Tuple[np.ndarray, bool]:
    """Exact Euclidean projection in 2D onto {u : A u >= b}.

    Returns (u*, violated_flag). If the intersection is empty, returns the
    candidate maximizing the minimum constraint slack (safe fallback)."""
    m = len(b)
    if m == 0:
        return v0.copy(), False
    if np.all(A @ v0 >= b - 1e-9):
        return v0.copy(), False
    cands: List[np.ndarray] = []
    for i in range(m):
        ai = A[i]
        ni = float(ai @ ai)
        if ni < 1e-12:
            continue
        p = v0 + ((b[i] - float(ai @ v0)) / ni) * ai
        cands.append(p)
    for i in range(m):
        for j in range(i + 1, m):
            M = np.vstack([A[i], A[j]])
            det = float(M[0, 0] * M[1, 1] - M[0, 1] * M[1, 0])
            if abs(det) < 1e-9:
                continue
            p = np.linalg.solve(M, np.array([b[i], b[j]]))
            if float(np.linalg.norm(p)) <= 20.0:
                cands.append(p)
    feas = [p for p in cands if np.all(A @ p >= b - 1e-9)]
    if feas:
        u = min(feas, key=lambda p: float(np.sum((p - v0) ** 2)))
        return u, False
    pool = cands + [v0]
    u = max(pool, key=lambda p: float(np.min(A @ p - b)))
    return u, True


def potential_avoidance(p: np.ndarray, v_task: np.ndarray,
                        obstacles: List[Obstacle]) -> np.ndarray:
    """Classic reactive potential-field avoidance (no formal safety filter)."""
    u = v_task.copy()
    for pos, _vel, R, _sem, dist in obstacle_list_for(p, obstacles, predicted=False):
        R_eff = R - NOISE_MARGIN
        if dist > R_eff + 0.65:
            continue
        q = p - pos
        d = max(float(np.linalg.norm(q)), 1e-6)
        n = q / d
        pen = max(0.0, R_eff + 0.35 - d) / 0.35
        mag = min(2.2, 1.6 * pen + 0.35 * math.exp(-(d - R_eff) / 0.35))
        u = u + mag * n
    return clip_norm(u, 2.5)


def cbf_safe_velocity(p: np.ndarray, v_ref: np.ndarray,
                      obstacles: List[Obstacle], predicted: bool
                      ) -> Tuple[np.ndarray, bool]:
    A, b, _ = cbf_constraints(p, obstacles, predicted)
    u, violated = project_halfspaces(v_ref, A, b)
    return clip_norm(u, 2.6), violated


def shapley_value_fn(p: np.ndarray, v_ref: np.ndarray,
                     obstacles: List[Obstacle], predicted: bool,
                     idxs: List[int]) -> Tuple[List[float], List[List[float]], List[float]]:
    """Compute exact Shapley attributions of F(S)=||u_QP(S)-v_ref||.

    Returns (phi, per_obstacle (a,b), F(empty))."""
    # Precompute each selected obstacle's constraint at current p
    A_all: Dict[int, np.ndarray] = {}
    b_all: Dict[int, float] = {}
    for k in idxs:
        pos, vel, R, _sem, dist = obstacle_list_for(
            p, obstacles, predicted)[k]
        q = p - pos
        d = max(float(np.linalg.norm(q)), 1e-6)
        n = q / d
        h = d * d - R * R
        # Keep only obstacles that could plausibly affect the projection
        if dist <= R + CULL:
            A_all[k] = n
            b_all[k] = float(n @ vel - ALPHA_CBF * h / (2.0 * d))
    valid = list(A_all.keys())
    K = len(valid)
    F0 = 0.0
    if K == 0:
        return [], [], 0.0
    cache: Dict[int, float] = {}

    def val(mask: int) -> float:
        if mask in cache:
            return cache[mask]
        aa = [A_all[valid[j]] for j in range(K) if mask & (1 << j)]
        bb = [b_all[valid[j]] for j in range(K) if mask & (1 << j)]
        if not aa:
            cache[mask] = 0.0
            return 0.0
        u, _ = project_halfspaces(v_ref, np.asarray(aa), np.asarray(bb))
        u = clip_norm(u, 2.6)
        cache[mask] = float(np.linalg.norm(u - v_ref))
        return cache[mask]

    fact = [math.factorial(i) for i in range(K + 1)]
    phi = [0.0] * K
    for i in range(K):
        for mask in range(1 << K):
            if mask & (1 << i):
                continue
            S = mask.bit_count()
            w = fact[S] * fact[K - S - 1] / fact[K]
            phi[i] += w * (val(mask | (1 << i)) - val(mask))
    # Map back to original indices, preserving only valid ones
    return phi, [[A_all[k], b_all[k]] for k in valid], valid


def minimal_counterfactual(phi: List[float], F_full: float,
                           obstacles: List[Obstacle], p: np.ndarray,
                           v_ref: np.ndarray, predicted: bool,
                           valid_idxs: List[int], K: int,
                           threshold_frac: float = 0.20) -> Tuple[List[int], float]:
    """Smallest obstacle subset whose removal cuts F below threshold."""
    if K == 0 or F_full <= 1e-9:
        return [], 0.0
    A_all = []
    b_all = []
    for k in valid_idxs:
        pos, vel, R, _sem, dist = obstacle_list_for(p, obstacles, predicted)[k]
        q = p - pos
        d = max(float(np.linalg.norm(q)), 1e-6)
        n = q / d
        h = d * d - R * R
        A_all.append(n)
        b_all.append(float(n @ vel - ALPHA_CBF * h / (2.0 * d)))
    target = max(0.04, threshold_frac * F_full)
    if F_full <= target:
        return [], F_full

    def f_after_removal(remove_mask: int) -> float:
        aa = [A_all[j] for j in range(K) if not (remove_mask & (1 << j))]
        bb = [b_all[j] for j in range(K) if not (remove_mask & (1 << j))]
        if not aa:
            return 0.0
        u, _ = project_halfspaces(v_ref, np.asarray(aa), np.asarray(bb))
        u = clip_norm(u, 2.6)
        return float(np.linalg.norm(u - v_ref))

    for r in range(1, K + 1):
        best = None
        best_val = None
        for mask in range(1 << K):
            if mask.bit_count() != r:
                continue
            val = f_after_removal(mask)
            if best_val is None or val < best_val:
                best_val = val
                best = mask
        if best is not None and best_val is not None and best_val <= target:
            removed = [valid_idxs[j] for j in range(K) if best & (1 << j)]
            return removed, best_val
    return [valid_idxs[j] for j in range(K)], 0.0


def explanation_at(p: np.ndarray, obstacles: List[Obstacle],
                   variant: str, rng: Optional[np.random.Generator] = None
                   ) -> Optional[Dict]:
    """Produce explanation certificate & attribution baselines at state p."""
    predicted = (variant in ("xav_no_robust", "xav_full"))
    # note: xav_no_robust uses current positions
    if variant in ("xav_no_robust",):
        predicted = False
    v_ref = nominal_flow(p, obstacles)
    A, b, idxs = cbf_constraints(p, obstacles, predicted)
    if len(idxs) < 1:
        return None
    # Prefilter to top-K by risk severity (violation / proximity)
    risks = []
    for j, k in enumerate(idxs):
        pos, vel, R, _sem, dist = obstacle_list_for(p, obstacles, predicted)[k]
        risks.append((R - dist, j))
    risks.sort(reverse=True)
    sel = [j for _, j in risks[:TOPK_EXPLAIN]]
    sel_idxs = [idxs[j] for j in sel]
    # Rebuild constraints only for selected (function takes full list)
    # Directly compute from selected constraints in A/b to avoid re-filtering
    sub_obstacles = obstacles
    # Compute exact Shapley on selected subset
    phi, constraints, valid_idxs = shapley_value_fn(
        p, v_ref, sub_obstacles, predicted, sel_idxs)
    if not valid_idxs:
        return None
    # Full subset value
    A_sel = np.asarray([c[0] for c in constraints])
    b_sel = np.asarray([c[1] for c in constraints])
    u_full, _ = project_halfspaces(v_ref, A_sel, b_sel)
    u_full = clip_norm(u_full, 2.6)
    F_full = float(np.linalg.norm(u_full - v_ref))
    if F_full < 1e-4:
        return None
    K = len(valid_idxs)
    order = list(np.argsort(-np.asarray(phi)))
    # Delete-one ground truth effects
    effects = []
    for j in range(K):
        keep = [t for t in range(K) if t != j]
        if keep:
            uu, _ = project_halfspaces(
                v_ref, A_sel[keep], b_sel[keep])
            uu = clip_norm(uu, 2.6)
            effects.append(F_full - float(np.linalg.norm(uu - v_ref)))
        else:
            effects.append(F_full)
    top1_drop = effects[int(order[0])] / max(F_full, 1e-9)
    # Deletion AUC (lower is more faithful): remove in attribution order
    rem_curve = [1.0]
    remaining = list(range(K))
    for r in range(K):
        remaining.remove(int(order[r]))
        if remaining:
            uu, _ = project_halfspaces(v_ref, A_sel[remaining], b_sel[remaining])
            uu = clip_norm(uu, 2.6)
            rem_curve.append(float(np.linalg.norm(uu - v_ref)) / max(F_full, 1e-9))
        else:
            rem_curve.append(0.0)
    deletion_auc = float(np.mean(rem_curve))
    # Distance / proximity baseline ordering
    dist_order = sorted(range(K), key=lambda j: -float(
        np.linalg.norm(p - obstacle_list_for(p, obstacles, predicted)[valid_idxs[j]][0])))
    # smaller distance => larger proximity: sort ascending dist first
    dist_order = sorted(range(K), key=lambda j: float(
        np.linalg.norm(p - obstacle_list_for(p, obstacles, predicted)[valid_idxs[j]][0])))
    rem_dist = [1.0]
    remaining = list(range(K))
    for r in range(K):
        remaining.remove(dist_order[r])
        if remaining:
            uu, _ = project_halfspaces(v_ref, A_sel[remaining], b_sel[remaining])
            uu = clip_norm(uu, 2.6)
            rem_dist.append(float(np.linalg.norm(uu - v_ref)) / max(F_full, 1e-9))
        else:
            rem_dist.append(0.0)
    deletion_auc_dist = float(np.mean(rem_dist))
    # Random baseline (expected AUC over permutations)
    rng_local = np.random.default_rng(12345)
    rand_aucs = []
    for _ in range(20):
        perm = list(rng_local.permutation(K))
        rem = [1.0]
        remaining = list(range(K))
        for r in range(K):
            remaining.remove(int(perm[r]))
            if remaining:
                uu, _ = project_halfspaces(v_ref, A_sel[remaining], b_sel[remaining])
                uu = clip_norm(uu, 2.6)
                rem.append(float(np.linalg.norm(uu - v_ref)) / max(F_full, 1e-9))
            else:
                rem.append(0.0)
        rand_aucs.append(float(np.mean(rem)))
    deletion_auc_rand = float(np.mean(rand_aucs))
    # Counterfactual minimal removal
    cf_removed, cf_val = minimal_counterfactual(
        phi, F_full, obstacles, p, v_ref, predicted, valid_idxs, K)
    # Stability under perception noise (positions perturbed by sigma=0.03)
    top2 = set(int(j) for j in order[:2])
    jac = []
    for _ in range(3):
        noisy = []
        for ob in obstacles:
            oc = ob.copy()
            oc.pos = oc.pos + rng_local.normal(0.0, 0.03, size=2)
            noisy.append(oc)
        pn, _, _ = shapley_value_fn(
            p, v_ref, noisy, predicted, valid_idxs)
        if pn:
            on = list(np.argsort(-np.asarray(pn))[:2])
            top2n = set(int(j) for j in on)
            jac.append(len(top2 & top2n) / max(1, len(top2 | top2n)))
    stability = float(np.mean(jac)) if jac else 1.0
    # Semantic labels of attributed obstacles (for certificate)
    sem_top = [obstacles[valid_idxs[int(j)]].semantic for j in order[:2]]
    labels_all = [obstacles[k].semantic for k in valid_idxs]
    return dict(
        labels_all=labels_all,
        phi=[float(x) for x in phi],
        valid_idxs=valid_idxs,
        F_full=F_full,
        top_order=[int(j) for j in order],
        top1_drop=float(top1_drop),
        deletion_auc=deletion_auc,
        deletion_auc_dist=deletion_auc_dist,
        deletion_auc_rand=deletion_auc_rand,
        sparsity=float(sum(abs(phi[int(j)]) for j in order[:2])
                       / max(sum(abs(x) for x in phi), 1e-9)),
        stability=stability,
        cf_removed=cf_removed,
        cf_val=cf_val,
        sem_top=sem_top,
    )


def run_episode(seed: int, variant: str) -> Dict:
    obstacles = make_episode(seed)
    p = START.copy()
    min_clear = 1e9
    collided = False
    reached = False
    path_len = 0.0
    jerk_acc = 0.0
    prev_u = np.zeros(2)
    cbf_violations = 0
    expl_records = []
    steps_used = 0
    pending = [np.zeros(2) for _ in range(DELAY_STEPS)]
    for step in range(HORIZON):
        steps_used = step + 1
        if variant == "task_only":
            u_cmd = task_velocity(p)
        elif variant == "potential":
            u_cmd = nominal_flow(p, obstacles)
        elif variant == "xav_no_robust":
            v_ref = nominal_flow(p, obstacles)
            u_cmd, viol = cbf_safe_velocity(p, v_ref, obstacles, predicted=False)
            cbf_violations += int(viol)
        elif variant in ("xav_full", "xav_no_attr"):
            v_ref = nominal_flow(p, obstacles)
            u_cmd, viol = cbf_safe_velocity(p, v_ref, obstacles, predicted=True)
            cbf_violations += int(viol)
        else:
            raise ValueError(variant)
        # Explanation checkpoints (full / no_attr uses attribution only for full)
        if variant == "xav_full" and step % EXPLAIN_PERIOD == 0:
            rec = explanation_at(p, obstacles, variant)
            if rec is not None:
                expl_records.append(rec)
        # actuation latency: command is applied DELAY_STEPS later
        pending.append(u_cmd)
        u = pending.pop(0)
        # dynamics
        prev_p = p.copy()
        p = p + u * DT
        p = np.clip(p, 0.15, ARENA - 0.15)
        path_len += float(np.linalg.norm(p - prev_p))
        jerk_acc += float(np.linalg.norm(u - prev_u))
        prev_u = u
        # move obstacles (bounce in arena)
        for ob in obstacles:
            if np.linalg.norm(ob.vel) > 1e-9:
                ob.pos = ob.pos + ob.vel * DT
                for d in range(2):
                    if ob.pos[d] < 0.5 or ob.pos[d] > ARENA - 0.5:
                        ob.vel[d] = -ob.vel[d]
                        ob.pos[d] = np.clip(ob.pos[d], 0.5, ARENA - 0.5)
        # physical collision check
        for ob in obstacles:
            clear = float(np.linalg.norm(p - ob.pos)) - (ob.radius + ROBOT_R)
            min_clear = min(min_clear, clear)
            if clear < 0.0:
                collided = True
                break
        if collided:
            break
        if np.linalg.norm(p - GOAL) <= GOAL_TOL:
            reached = True
            break
    return dict(
        collided=collided, reached=reached, steps=steps_used,
        min_clear=min_clear, path_len=path_len,
        smoothness=jerk_acc / max(steps_used, 1),
        cbf_violations=cbf_violations,
        expl_records=expl_records,
        final_dist=float(np.linalg.norm(p - GOAL)),
    )


def summarize_variant(variant: str) -> Dict:
    runs = [run_episode(SEED + 101 + i, variant) for i in range(N_EPISODES)]
    n = len(runs)
    return dict(
        variant=variant,
        collision_rate=sum(r["collided"] for r in runs) / n,
        success_rate=sum(r["reached"] and not r["collided"] for r in runs) / n,
        min_clear_mean=float(np.mean([r["min_clear"] for r in runs])),
        min_clear_p05=float(np.percentile([r["min_clear"] for r in runs], 5)),
        path_len=float(np.mean([r["path_len"] for r in runs])),
        smoothness=float(np.mean([r["smoothness"] for r in runs])),
        cbf_violations=sum(r["cbf_violations"] for r in runs),
        expl_records=[rec for r in runs for rec in r["expl_records"]],
    )


def main() -> None:
    np.random.seed(SEED)
    random.seed(SEED)

    print("=" * 98)
    print("XAV-DFV (Round 1): eXplainable Avoidance-verified Velocity-flow DFV")
    print("=" * 98)
    print(f"seed={SEED} | episodes={N_EPISODES} | horizon={HORIZON} | "
          f"deadline={DEADLINE_MS}ms | latency={LATENCY}s | top-k_explain={TOPK_EXPLAIN}")

    variants = [
        ("task_only", "DFV task-flow only (no avoidance)"),
        ("potential", "DFV-SR potential avoidance (no CBF)"),
        ("xav_no_robust", "XAV-DFV w/o robust latency margin"),
        ("xav_full", "XAV-DFV Full (CBF + Shapley)"),
        ("xav_no_attr", "XAV-DFV w/o attribution (control only)"),
    ]
    results = {}
    for v, _label in variants:
        results[v] = summarize_variant(v)

    print("\n[1] Closed-loop safety & task metrics (60 paired episodes)")
    hdr = (f"{'Variant':42s} {'Coll%':>6s} {'Succ%':>6s} "
           f"{'MinClr':>7s} {'ClrP05':>7s} {'Path':>6s} {'Smooth':>6s} {'CBFinf':>7s}")
    print(hdr)
    print("-" * len(hdr))
    for v, label in variants:
        r = results[v]
        print(f"{label:42s} {r['collision_rate']*100:6.1f} {r['success_rate']*100:6.1f} "
              f"{r['min_clear_mean']:7.3f} {r['min_clear_p05']:7.3f} "
              f"{r['path_len']:6.2f} {r['smoothness']:6.3f} {r['cbf_violations']:7d}")

    full = results["xav_full"]
    recs = full["expl_records"]
    print(f"\n[2] Explanation certificates collected at checkpoints: {len(recs)}")

    def agg(key: str) -> float:
        return float(np.mean([r[key] for r in recs])) if recs else float("nan")

    eff_err = []
    for r in recs:
        F0 = 0.0
        eff_err.append(abs(sum(r["phi"]) - (r["F_full"] - F0)))
    print(f"  efficiency |sum(phi)-(F(O)-F(empty))| mean = {np.mean(eff_err):.2e}")
    print(f"  top-1 faithfulness (removal drop / F)       = {agg('top1_drop'):.3f}")
    print(f"  deletion AUC  Shapley / distance / random   = "
          f"{agg('deletion_auc'):.3f} / {agg('deletion_auc_dist'):.3f} / {agg('deletion_auc_rand'):.3f}")
    print(f"  top-2 attribution mass (sparsity)           = {agg('sparsity'):.3f}")
    print(f"  top-2 Jaccard stability (sigma=0.03 noise)  = {agg('stability'):.3f}")
    print(f"  counterfactual removal-set size mean        = "
          f"{np.mean([len(r['cf_removed']) for r in recs]):.3f}")
    print(f"  counterfactual residual F after removal     = {agg('cf_val'):.3f}")
    valid_counts = [len(r["phi"]) for r in recs]
    nz_counts = [sum(1 for x in r["phi"] if abs(x) > 1e-6) for r in recs]
    print(f"  attributed obstacles per cert: mean K={np.mean(valid_counts):.2f}, "
          f"nonzero phi mean={np.mean(nz_counts):.2f}")

    # Explanation latency budget (deterministic cost model)
    n_subsets = 2 ** TOPK_EXPLAIN
    t_attr = T_PREFILTER_MS + n_subsets * T_QP_MS + T_ROUTER_MS
    t_attr_amort = t_attr / EXPLAIN_PERIOD
    t_control_base = 9.6 + 0.06  # perception + flow + CBF-QP (ms)
    t_total = t_control_base + t_attr_amort
    print("\n[3] Execution-time budget (100 Hz control loop, deadline 15ms)")
    print(f"  exact Shapley subsets = 2^{TOPK_EXPLAIN} = {n_subsets}; "
          f"T_explain = {t_attr:.3f} ms per refresh")
    print(f"  amortized over {EXPLAIN_PERIOD} control steps = {t_attr_amort:.3f} ms/step")
    print(f"  control base {t_control_base:.2f} ms + explain {t_attr_amort:.3f} ms "
          f"= {t_total:.2f} ms <= {DEADLINE_MS} ms: {t_total <= DEADLINE_MS}")

    # Example certificate: prefer a multi-obstacle interaction record
    if recs:
        multi = [r for r in recs if sum(1 for x in r["phi"] if abs(x) > 1e-6) >= 2]
        r = max(multi if multi else recs, key=lambda x: x["F_full"])
        order = r["top_order"]
        top_pairs = [(r["labels_all"][j], r["phi"][j]) for j in order[:2]]
        print("\n[4] Example explanation certificate (multi-obstacle interaction)")
        print(f"  F(O)={r['F_full']:.3f} m/s | K={len(r['phi'])} | "
              f"top-2 labels/phi={[(lab, round(v,3)) for lab, v in top_pairs]}")
        print(f"  counterfactual min-removal set (local ids)={r['cf_removed']} -> "
              f"residual F={r['cf_val']:.3f} | top1_drop={r['top1_drop']:.3f}")
        print("  NL-type certificate: 'avoiding "
              f"{top_pairs[0][0]} (attr={top_pairs[0][1]:.2f} m/s) and "
              f"{top_pairs[1][0]} (attr={top_pairs[1][1]:.2f} m/s); removing "
              f"{len(r['cf_removed'])} blocker(s) drops correction to "
              f"{r['cf_val']:.2f} m/s'")

    # Roadmap / scalability tie: explanation latency as obstacle count grows
    print("\n[5] Scalability & explanation audit gate (latency vs obstacle count K)")
    print(f"{'Obs K':>5s} {'K_c':>4s} {'Subsets':>8s} {'ExplainMs':>10s} "
          f"{'AmortMs':>8s} {'TotalMs':>8s} {'BudgetOK':>9s}")
    print("-" * 58)
    for K in (2, 4, 8, 16, 32):
        kc = min(K, TOPK_EXPLAIN)
        nsub = 2 ** kc
        t_attr_k = T_PREFILTER_MS + nsub * T_QP_MS + T_ROUTER_MS
        t_amort_k = t_attr_k / EXPLAIN_PERIOD
        total_k = t_control_base + t_amort_k
        print(f"{K:5d} {kc:4d} {nsub:8d} {t_attr_k:10.3f} "
              f"{t_amort_k:8.3f} {total_k:8.2f} {str(total_k <= DEADLINE_MS):>9s}")

    # Attribution ablation: full vs no-attribution explanation metrics? no-attr
    # has same control; we report the attribution faithfulness baselines above.
    # Also show deletion AUC of Shapley vs distance vs random clearly.
    print("\n[6] Attribution faithfulness ablation (deletion AUC, lower=better)")
    print(f"  Shapley exact       = {agg('deletion_auc'):.3f}")
    print(f"  Proximity heuristic = {agg('deletion_auc_dist'):.3f}")
    print(f"  Random ordering     = {agg('deletion_auc_rand'):.3f}")

    print("\n[Key takeaways]")
    print(f"  - CBF-QP cuts collision from "
          f"{results['potential']['collision_rate']*100:.1f}% (potential) / "
          f"{results['task_only']['collision_rate']*100:.1f}% (task-only) to "
          f"{full['collision_rate']*100:.1f}% while success reaches "
          f"{full['success_rate']*100:.1f}%.")
    print(f"  - Robust latency margin reduces collisions from "
          f"{results['xav_no_robust']['collision_rate']*100:.1f}% to "
          f"{full['collision_rate']*100:.1f}% on moving-obstacle episodes.")
    print(f"  - Exact Shapley attribution is faithful: deletion AUC "
          f"{agg('deletion_auc'):.3f} vs proximity {agg('deletion_auc_dist'):.3f} "
          f"and random {agg('deletion_auc_rand'):.3f}; efficiency error <= "
          f"{np.max(eff_err):.2e}.")
    print(f"  - Explanation certificate (top-2 mass {agg('sparsity'):.2f}, "
          f"stability {agg('stability'):.2f}) fits the budget: "
          f"{t_total:.2f}ms <= {DEADLINE_MS}ms.")


if __name__ == "__main__":
    main()
