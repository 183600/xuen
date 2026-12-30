#!/usr/bin/env python3
"""BTO-Flex: Behavior-Tree Orchestrated Trajectory Optimization for Flexor control.

Round-8 inspiration loop artifact (builds on R7 Geo-Flex-GNN).
Inspiration words: trajectory optimization / behavior tree.

Core ideas:
1. TrajOpt leaf: time-indexed direct trajectory optimization over waypoints,
   with geometry-conditioned soft radius r_eff(sigma)=r0*(1-eta*sigma), obstacle
   clearance margins, velocity and smoothness penalties (Adam on interior waypoints).
2. Reactive behavior tree: Fallback(Sequence(hold), Sequence(soft-squeeze),
   Sequence(wide-detour), Recovery). Each action carries a feasibility certificate
   (predicted min clearance + kinematic speed bound).
3. Coupling: geometry graph / intent belief entropy H(b) raises the safety margin;
   the soft gate picks the minimal sigma that makes the narrow passage feasible.
   Certificate hold avoids needless replanning; reactive reprioritization handles
   a moving obstacle as velocity estimates improve.

Only numpy is required. Run: PYTHONPATH=.pylibs python bto_flex.py
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Tuple
import time as _time

import numpy as np

SEED = 20261230
R0 = 0.35
ETA = 0.45
SIGMA_MAX = 1.0
X_START = np.array([0.6, 5.0])
X_GOAL = np.array([9.4, 5.0])
WALL_X = 5.0
WALL_HALF_X = 0.15
WIDE_CENTER = np.array([5.0, 1.7])
WIDE_HALF_H = 0.8
NARROW_Y = 5.0
DYN_X = 7.4
DYN_HALF = 0.25
WORKSPACE = 10.0

N_NODES = 20
V_MAX = 2.2
ADAM_ITERS = 70
ADAM_LR = 0.045

M0 = 0.02
K_H = 0.045
DYN_MARGIN = 0.05
W_LEN = 1.0
W_ACC = 1.8
W_VEL = 40.0
W_OBS = 180.0
W_OBS_MID = 1.2
W_SOFT = 0.14

OBS_NOISE = 0.02


def r_eff(sigma: float) -> float:
    return R0 * (1.0 - ETA * float(sigma))


def plan_margin(H: float) -> float:
    return M0 + K_H * float(H)


@dataclass
class Box:
    x: float
    y: float
    hx: float
    hy: float
    vx: float = 0.0
    vy: float = 0.0
    ref_t: float = 0.0
    dynamic: bool = False

    def center(self, t):
        dt = t - self.ref_t
        return np.array([self.x + self.vx * dt, self.y + self.vy * dt])

    def centers(self, times: np.ndarray) -> np.ndarray:
        dt = times - self.ref_t
        return np.stack([self.x + self.vx * dt, self.y + self.vy * dt], axis=-1)


@dataclass
class Episode:
    w_gap: float
    T: float
    H: float
    dyn_y0: float
    dyn_vy: float
    seed: int

    @property
    def dt(self) -> float:
        return self.T / N_NODES

    def static_boxes(self) -> List[Box]:
        w = self.w_gap
        boxes = [
            Box(WALL_X, 0.45, WALL_HALF_X, 0.45),
            Box(WALL_X, 0.5 * (2.5 + (NARROW_Y - w / 2.0)),
                WALL_HALF_X, 0.5 * ((NARROW_Y - w / 2.0) - 2.5)),
            Box(WALL_X, 0.5 * ((NARROW_Y + w / 2.0) + WORKSPACE),
                WALL_HALF_X, 0.5 * (WORKSPACE - (NARROW_Y + w / 2.0))),
        ]
        return [b for b in boxes if b.hy > 1e-6]

    def true_dyn(self) -> Box:
        return Box(DYN_X, self.dyn_y0, DYN_HALF, DYN_HALF,
                   vx=0.0, vy=self.dyn_vy, ref_t=0.0, dynamic=True)


def box_signed_dist_and_grad(P: np.ndarray, centers: np.ndarray,
                             halves: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    rel = P[:, None, :] - centers
    q = np.abs(rel) - halves[None, :, :]
    outside = np.maximum(q, 0.0)
    out_norm = np.linalg.norm(outside, axis=-1)
    inner = np.minimum(np.max(q, axis=-1), 0.0)
    signed = out_norm + inner

    sign_rel = np.where(rel >= 0, 1.0, -1.0)
    grad_out = (outside / (out_norm[..., None] + 1e-12)) * sign_rel
    idx = np.argmax(q, axis=-1)
    one_hot = np.zeros_like(rel)
    np.put_along_axis(one_hot, idx[..., None], 1.0, axis=-1)
    grad_in = one_hot * sign_rel
    grad_d = np.where((out_norm > 1e-9)[..., None], grad_out, grad_in)
    return signed, grad_d


def point_clearance(p: np.ndarray, boxes: List[Box], t: float) -> float:
    best = 1e9
    for b in boxes:
        c = b.center(t)
        q = np.abs(p - c) - np.array([b.hx, b.hy])
        out = np.maximum(q, 0.0)
        d = np.linalg.norm(out) + min(np.max(q), 0.0)
        if d < best:
            best = d
    return best


def resample_polyline(points: List[np.ndarray], K: int) -> np.ndarray:
    pts = np.array(points, dtype=float)
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    s = np.concatenate([[0.0], np.cumsum(seg)])
    if s[-1] < 1e-9:
        return np.repeat(pts[:1], K, axis=0)
    targets = np.linspace(0.0, s[-1], K)
    out = np.empty((K, 2))
    for d in range(2):
        out[:, d] = np.interp(targets, s, pts[:, d])
    return out


class TrajectoryOptimizer:
    def __init__(self, sigma: float, margin: float, dt: float,
                 vmax: float = V_MAX, iters: int = ADAM_ITERS):
        self.sigma = float(sigma)
        self.margin = float(margin)
        self.dt = float(dt)
        self.vmax = float(vmax)
        self.iters = int(iters)

    @staticmethod
    def _obs_penalty(X: np.ndarray, centers: np.ndarray, halves: np.ndarray,
                     req: np.ndarray) -> Tuple[float, np.ndarray]:
        signed, grad_d = box_signed_dist_and_grad(X, centers, halves)
        pen = np.maximum(0.0, req[None, :] - signed)
        cost = W_OBS * float(np.sum(pen ** 2))
        grad = -2.0 * W_OBS * np.sum(pen[..., None] * grad_d, axis=1)
        return cost, grad

    def cost_grad(self, P: np.ndarray, centers: np.ndarray, halves: np.ndarray,
                  req: np.ndarray) -> Tuple[float, np.ndarray]:
        grad = np.zeros_like(P)
        diff = P[1:] - P[:-1]
        d = np.linalg.norm(diff, axis=1) + 1e-9
        J = W_LEN * float(np.sum(d))
        gd = W_LEN * diff / d[:, None]
        grad[1:] += gd
        grad[:-1] -= gd

        lim = self.vmax * self.dt
        ex = np.maximum(0.0, d - lim)
        J += W_VEL * float(np.sum(ex ** 2))
        gv = (2.0 * W_VEL * ex / d)[:, None] * diff
        grad[1:] += gv
        grad[:-1] -= gv

        A = P[2:] - 2.0 * P[1:-1] + P[:-2]
        J += W_ACC * float(np.sum(A ** 2))
        ga = 2.0 * W_ACC * A
        grad[:-2] += ga
        grad[1:-1] -= 2.0 * ga
        grad[2:] += ga

        # obstacle penalty at nodes and at edge midpoints (prevents corner cutting)
        cost_n, g_n = self._obs_penalty(P, centers, halves, req)
        J += cost_n
        grad += g_n
        P_mid = 0.5 * (P[:-1] + P[1:])
        centers_mid = 0.5 * (centers[:-1] + centers[1:])
        cost_m, g_m = self._obs_penalty(P_mid, centers_mid, halves, req)
        J += W_OBS_MID * cost_m
        grad[:-1] += 0.5 * W_OBS_MID * g_m
        grad[1:] += 0.5 * W_OBS_MID * g_m

        J += W_SOFT * (self.sigma ** 2) * len(P)
        grad[0] = 0.0
        grad[-1] = 0.0
        return J, grad

    def optimize(self, start: np.ndarray, goal: np.ndarray, times: np.ndarray,
                 boxes: List[Box], via: Optional[List[np.ndarray]] = None,
                 init_P: Optional[np.ndarray] = None) -> Tuple[np.ndarray, float]:
        K = len(times)
        if K <= 2:
            return np.array([start, goal]), 0.0
        if init_P is not None and len(init_P) == K:
            P = init_P.copy()
            P[0] = start
            P[-1] = goal
        else:
            pts = [start] + ([np.asarray(v, float) for v in via] if via else []) + [goal]
            P = resample_polyline(pts, K)
            P[0] = start
            P[-1] = goal
        halves = np.array([[b.hx, b.hy] for b in boxes])
        centers = np.stack([b.centers(times) for b in boxes], axis=1)
        req = np.array([
            r_eff(self.sigma) + self.margin + (DYN_MARGIN if b.dynamic else 0.0)
            for b in boxes
        ])
        m = np.zeros_like(P[1:-1])
        v = np.zeros_like(P[1:-1])
        beta1, beta2, eps = 0.9, 0.999, 1e-8
        for it in range(1, self.iters + 1):
            _, g = self.cost_grad(P, centers, halves, req)
            gi = np.clip(g[1:-1], -80.0, 80.0)
            m = beta1 * m + (1.0 - beta1) * gi
            v = beta2 * v + (1.0 - beta2) * (gi ** 2)
            mhat = m / (1.0 - beta1 ** it)
            vhat = v / (1.0 - beta2 ** it)
            P[1:-1] -= ADAM_LR * mhat / (np.sqrt(vhat) + eps)
            P = np.clip(P, 0.05, WORKSPACE - 0.05)
            P[0] = start
            P[-1] = goal
        J_final, _ = self.cost_grad(P, centers, halves, req)
        return P, J_final


SUCCESS, FAILURE = True, False


class BTNode:
    def tick(self, ctx) -> bool:
        raise NotImplementedError


class Condition(BTNode):
    def __init__(self, name: str, fn: Callable):
        self.name, self.fn = name, fn

    def tick(self, ctx) -> bool:
        ok = bool(self.fn(ctx))
        ctx.bt_trace.append((self.name, ok))
        return SUCCESS if ok else FAILURE


class Action(BTNode):
    def __init__(self, name: str, fn: Callable):
        self.name, self.fn = name, fn

    def tick(self, ctx) -> bool:
        ok = bool(self.fn(ctx))
        ctx.bt_trace.append((self.name, ok))
        return SUCCESS if ok else FAILURE


class Sequence(BTNode):
    def __init__(self, children):
        self.children = children

    def tick(self, ctx) -> bool:
        for c in self.children:
            if not c.tick(ctx):
                return FAILURE
        return SUCCESS


class Fallback(BTNode):
    def __init__(self, children):
        self.children = children

    def tick(self, ctx) -> bool:
        for c in self.children:
            if c.tick(ctx):
                return SUCCESS
        return FAILURE


@dataclass
class MethodSpec:
    name: str
    use_trajopt: bool
    use_bt: bool
    adaptive_sigma: bool
    certificate_hold: bool
    oracle: bool = False
    fixed_sigma: float = 0.3


class ControllerCtx:
    def __init__(self, ep: Episode, spec: MethodSpec, rng: np.random.Generator):
        self.ep = ep
        self.spec = spec
        self.rng = rng
        self.static = ep.static_boxes()
        self.dyn_true = ep.true_dyn()
        self.plan: Optional[np.ndarray] = None
        self.sigma = spec.fixed_sigma if not spec.adaptive_sigma else 0.0
        self.j = 0
        self.obs_t: List[float] = []
        self.obs_y: List[float] = []
        self.v_est = 0.0
        self.obs_pos_y = ep.dyn_y0
        self.last_obs_t = 0.0
        self.bt_trace: List[Tuple[str, bool]] = []
        self.force_replan = spec.use_bt and not spec.certificate_hold
        self.opt_calls = 0
        self.opt_iters = 0
        self.route_counts = {"narrow": 0, "wide": 0, "direct": 0,
                             "hold": 0, "recovery": 0}

    def _boxes_pred(self) -> List[Box]:
        if self.spec.oracle:
            return self.static + [self.dyn_true]
        dyn = Box(DYN_X, self.obs_pos_y, DYN_HALF, DYN_HALF,
                  vx=0.0, vy=self.v_est, ref_t=self.last_obs_t, dynamic=True)
        return self.static + [dyn]

    def _boxes_true(self) -> List[Box]:
        return self.static + [self.dyn_true]

    def current_pos(self) -> np.ndarray:
        if self.plan is None:
            return X_START
        return self.plan[self.j]

    def remaining_times(self) -> np.ndarray:
        return np.arange(self.j, N_NODES + 1) * self.ep.dt

    def time_remaining(self) -> float:
        return (N_NODES - self.j) * self.ep.dt

    def _sigma_for_narrow(self) -> Optional[float]:
        m = plan_margin(self.ep.H)
        half = self.ep.w_gap / 2.0
        if self.spec.adaptive_sigma:
            s_req = (1.0 - (half - m) / R0) / ETA
            if s_req <= 0.0:
                return 0.0
            if s_req > SIGMA_MAX:
                return None
            return float(s_req)
        s = self.spec.fixed_sigma
        if half - m >= r_eff(s) - 1e-9:
            return s
        return None

    def _path_len_via(self, pos: np.ndarray, via: Optional[np.ndarray]) -> float:
        if via is None:
            return float(np.linalg.norm(X_GOAL - pos))
        return float(np.linalg.norm(via - pos) + np.linalg.norm(X_GOAL - via))

    def narrow_feasible(self) -> bool:
        if self.current_pos()[0] > WALL_X + 0.25:
            return False
        s = self._sigma_for_narrow()
        if s is None:
            return False
        L = self._path_len_via(self.current_pos(), np.array([WALL_X, NARROW_Y]))
        return L <= V_MAX * self.time_remaining() * 0.97

    def wide_feasible(self) -> bool:
        if self.current_pos()[0] > WALL_X + 0.25:
            return False
        m = plan_margin(self.ep.H)
        half = WIDE_HALF_H
        s = self.spec.fixed_sigma if not self.spec.adaptive_sigma else 0.0
        if half - m < r_eff(s) - 1e-9:
            return False
        L = self._path_len_via(self.current_pos(), WIDE_CENTER)
        return L <= V_MAX * self.time_remaining() * 0.97

    def _make_plan(self, via: Optional[np.ndarray], sigma: float) -> Optional[np.ndarray]:
        times = self.remaining_times()
        K = len(times)
        start = self.current_pos()
        if K <= 2:
            return None
        margin = plan_margin(self.ep.H)
        if self.spec.use_trajopt:
            opt = TrajectoryOptimizer(sigma, margin, self.ep.dt)
            via_list = [via] if via is not None else None
            P, _ = opt.optimize(start, X_GOAL, times, self._boxes_pred(), via=via_list)
            self.opt_calls += 1
            self.opt_iters += opt.iters
        else:
            pts = [start] + ([via] if via is not None else []) + [X_GOAL]
            P = resample_polyline(pts, K)
        P[0] = start
        P[-1] = X_GOAL
        return P

    def _certify(self, P: np.ndarray, sigma: float) -> bool:
        times = self.remaining_times()[:len(P)]
        steps = np.linalg.norm(np.diff(P, axis=0), axis=1)
        if len(steps) and np.max(steps) > V_MAX * self.ep.dt * 1.03:
            return False
        base_req = r_eff(sigma) + plan_margin(self.ep.H)
        boxes = self._boxes_pred()
        samples = [(P[k], times[k]) for k in range(len(P))]
        if len(P) >= 2:
            samples += [(0.5 * (P[k] + P[k + 1]),
                         0.5 * (times[k] + times[k + 1]))
                        for k in range(len(P) - 1)]
        for pt, tt in samples:
            for b in boxes:
                c = b.center(tt)
                q = np.abs(pt - c) - np.array([b.hx, b.hy])
                cl = (np.linalg.norm(np.maximum(q, 0.0))
                      + min(float(np.max(q)), 0.0))
                req = base_req
                if b.dynamic and not self.spec.oracle:
                    req += DYN_MARGIN
                if cl < req - 0.02:
                    return False
        return True

    def plan_certified(self) -> bool:
        if self.plan is None:
            return False
        P = self.plan[self.j:]
        if len(P) < 2:
            return False
        return self._certify(P, self.sigma)

    def _install_plan(self, P: np.ndarray, sigma: float) -> bool:
        if self.plan is None:
            self.plan = np.zeros((N_NODES + 1, 2))
        self.plan[self.j:] = P
        self.sigma = sigma
        return True

    def act_hold(self) -> bool:
        self.route_counts["hold"] += 1
        return True

    def act_narrow(self) -> bool:
        s = self._sigma_for_narrow()
        if s is None:
            return False
        via = np.array([WALL_X, NARROW_Y])
        P = self._make_plan(via, s)
        if P is None or not self._certify(P, s):
            return False
        self._install_plan(P, s)
        self.route_counts["narrow"] += 1
        return True

    def act_wide(self) -> bool:
        s = self.spec.fixed_sigma if not self.spec.adaptive_sigma else 0.0
        P = self._make_plan(WIDE_CENTER, s)
        if P is None or not self._certify(P, s):
            return False
        self._install_plan(P, s)
        self.route_counts["wide"] += 1
        return True

    def act_direct(self) -> bool:
        # keep the current gate value while exiting the gap: switching to rigid
        # inside the gap would physically violate clearance
        s = self.sigma if self.spec.adaptive_sigma else self.spec.fixed_sigma
        P = self._make_plan(None, s)
        if P is None or not self._certify(P, s):
            return False
        self._install_plan(P, s)
        self.route_counts["direct"] += 1
        return True

    def act_recovery(self) -> bool:
        self.route_counts["recovery"] += 1
        s = self.sigma if self.spec.adaptive_sigma else self.spec.fixed_sigma
        times = self.remaining_times()
        if len(times) <= 2:
            return False
        if self.spec.use_trajopt:
            opt = TrajectoryOptimizer(s, plan_margin(self.ep.H), self.ep.dt,
                                      vmax=1e6)
            P, _ = opt.optimize(self.current_pos(), X_GOAL, times,
                                self._boxes_pred(), via=[WIDE_CENTER])
            self.opt_calls += 1
            self.opt_iters += opt.iters
        else:
            P = resample_polyline(
                [self.current_pos(), WIDE_CENTER, X_GOAL], len(times))
        self._install_plan(P, s)
        return True

    def build_tree(self) -> BTNode:
        return Fallback([
            Sequence([
                Condition("certified_not_forced", lambda c: not c.force_replan),
                Condition("plan_certified", lambda c: c.plan_certified()),
                Action("hold", lambda c: c.act_hold()),
            ]),
            Sequence([
                Condition("ps_wall", lambda c: c.current_pos()[0] > WALL_X + WALL_HALF_X + 0.12),
                Action("direct_trajopt", lambda c: c.act_direct()),
            ]),
            Sequence([
                Condition("narrow_feasible", lambda c: c.narrow_feasible()),
                Action("trajopt_squeeze", lambda c: c.act_narrow()),
            ]),
            Sequence([
                Condition("wide_feasible", lambda c: c.wide_feasible()),
                Action("trajopt_wide", lambda c: c.act_wide()),
            ]),
            Action("recovery", lambda c: c.act_recovery()),
        ])


def update_observation(ctx: ControllerCtx, t: float, rng: np.random.Generator):
    ep = ctx.ep
    if ctx.spec.oracle:
        ctx.obs_pos_y = ep.dyn_y0 + ep.dyn_vy * t
        ctx.last_obs_t = t
        ctx.v_est = ep.dyn_vy
        return
    y_true = ep.dyn_y0 + ep.dyn_vy * t
    y_obs = y_true + rng.normal(0.0, OBS_NOISE)
    ctx.obs_t.append(t)
    ctx.obs_y.append(y_obs)
    ctx.obs_pos_y = y_obs
    ctx.last_obs_t = t
    n = len(ctx.obs_t)
    if n >= 3:
        tt = np.array(ctx.obs_t)
        yy = np.array(ctx.obs_y)
        tc = tt - tt.mean()
        denom = float(np.sum(tc * tc))
        if denom > 1e-9:
            slope = float(np.sum(tc * (yy - yy.mean())) / denom)
            lam = 0.25
            ctx.v_est = slope * (denom / (denom + lam))
        else:
            ctx.v_est = 0.0
    else:
        ctx.v_est = 0.0


def simulate_episode(ep: Episode, spec: MethodSpec, rng: np.random.Generator) -> Dict:
    ctx = ControllerCtx(ep, spec, rng)
    tree = ctx.build_tree() if spec.use_bt else None
    pos_trace: List[np.ndarray] = [X_START.copy()]
    collided = False
    kin_fail = False
    method_failed = False
    min_clear = 1e9
    max_step = 0.0
    t0 = _time.perf_counter()

    update_observation(ctx, 0.0, rng)
    if spec.use_bt:
        ok = tree.tick(ctx)
        if not ok or ctx.plan is None:
            method_failed = True
    else:
        if ctx.narrow_feasible():
            if not ctx.act_narrow():
                if ctx.wide_feasible() and ctx.act_wide():
                    pass
                else:
                    method_failed = True
        elif ctx.wide_feasible():
            if not ctx.act_wide():
                method_failed = True
        else:
            if not ctx.act_recovery():
                method_failed = True

    if method_failed or ctx.plan is None:
        return dict(success=False, collided=False, kin_fail=True,
                    method_failed=True, route=ctx.route_counts,
                    opt_calls=ctx.opt_calls, opt_iters=ctx.opt_iters,
                    path_length=float("nan"), smoothness=float("nan"),
                    min_clear=float("nan"), max_step=float("nan"),
                    bt_ticks=0, wall_ms=(_time.perf_counter() - t0) * 1e3)

    prev_pos = ctx.current_pos().copy()
    bt_ticks = 0
    coll_info = None
    for j in range(N_NODES + 1):
        ctx.j = j
        t = j * ep.dt
        update_observation(ctx, t, rng)
        if j > 0 and spec.use_bt:
            ctx.bt_trace = []
            tree.tick(ctx)
            bt_ticks += 1
            if ctx.plan is None:
                method_failed = True
                break
        pos = ctx.current_pos().copy()
        for frac in (0.5, 1.0):
            if j == 0 and frac < 1.0:
                continue
            t_s = t if frac == 1.0 else (j - 0.5) * ep.dt
            p_s = prev_pos + frac * (pos - prev_pos)
            cl = point_clearance(p_s, ctx._boxes_true(), t_s) - r_eff(ctx.sigma)
            min_clear = min(min_clear, cl)
            if cl < 0.0 and not collided:
                collided = True
                # which box?
                worst = None
                for bi, bx in enumerate(ctx._boxes_true()):
                    q = np.abs(p_s - bx.center(t_s)) - np.array([bx.hx, bx.hy])
                    d = np.linalg.norm(np.maximum(q, 0.0)) + min(float(np.max(q)), 0.0)
                    dd = d - r_eff(ctx.sigma)
                    if dd < 0 and (worst is None or dd < worst[1]):
                        worst = (bi, dd)
                coll_info = dict(j=j, t=t_s, pos=p_s.tolist(),
                                 box=worst[0] if worst else -1,
                                 dyn=bool(worst and worst[0] == len(ctx.static)))
        step = float(np.linalg.norm(pos - prev_pos)) if j > 0 else 0.0
        max_step = max(max_step, step)
        if j > 0 and step > V_MAX * ep.dt * 1.03:
            kin_fail = True
        pos_trace.append(pos.copy())
        prev_pos = pos
        if collided:
            break

    P = np.array(pos_trace)
    final_dist = float(np.linalg.norm(P[-1] - X_GOAL))
    reached = final_dist < 0.25
    if len(P) >= 3:
        acc = P[2:] - 2.0 * P[1:-1] + P[:-2]
        smooth = float(np.mean(np.sum(acc ** 2, axis=1)))
    else:
        smooth = 0.0
    path_len = float(np.sum(np.linalg.norm(np.diff(P, axis=0), axis=1)))
    success = (not collided) and reached and (not kin_fail) and (not method_failed)
    return dict(success=success, collided=collided, kin_fail=kin_fail,
                method_failed=method_failed, route=ctx.route_counts,
                opt_calls=ctx.opt_calls, opt_iters=ctx.opt_iters,
                path_length=path_len, smoothness=smooth,
                min_clear=min_clear, max_step=max_step,
                bt_ticks=bt_ticks, coll_info=coll_info,
                wall_ms=(_time.perf_counter() - t0) * 1e3)


def make_episodes(n: int) -> List[Episode]:
    rng = np.random.default_rng(SEED)
    eps = []
    for i in range(n):
        w_gap = float(rng.uniform(0.52, 0.86))
        T = float(rng.uniform(4.4, 5.6))
        H = float(rng.uniform(0.2, 1.4))
        dyn_y0 = float(rng.uniform(2.5, 7.5))
        dyn_vy = float(rng.uniform(-0.45, 0.45))
        eps.append(Episode(w_gap, T, H, dyn_y0, dyn_vy, SEED + i))
    return eps


def summarize(name: str, rows: List[Dict]) -> Dict:
    n = len(rows)
    succ = np.mean([r["success"] for r in rows])
    coll = np.mean([r["collided"] for r in rows])
    kin = np.mean([r["kin_fail"] for r in rows])
    mfail = np.mean([r["method_failed"] for r in rows])
    ok = [r for r in rows if r["success"]]
    smooth = np.mean([r["smoothness"] for r in ok]) if ok else float("nan")
    plen = np.mean([r["path_length"] for r in ok]) if ok else float("nan")
    calls = np.mean([r["opt_calls"] for r in rows])
    iters = np.mean([r["opt_iters"] for r in rows])
    narrow = np.mean([r["route"]["narrow"] > 0 for r in rows])
    wide = np.mean([r["route"]["wide"] > 0 for r in rows])
    rec = np.mean([r["route"]["recovery"] > 0 for r in rows])
    hold = np.mean([r["route"]["hold"] for r in rows])
    ms = np.mean([r["wall_ms"] for r in rows])
    return dict(name=name, n=n, success=succ, collided=coll, kin=kin,
                mfail=mfail, smooth=smooth, plen=plen, calls=calls,
                iters=iters, narrow=narrow, wide=wide, recovery=rec,
                hold=hold, wall_ms=ms)


def run_benchmark(n_episodes: int = 260, verbose: bool = True) -> List[Dict]:
    episodes = make_episodes(n_episodes)
    specs = [
        MethodSpec("B0 R7 Geo-Flex (rigid, no TO/BT)", False, False, False, False, fixed_sigma=0.0),
        MethodSpec("B1 Fixed-BT reactive polyline", False, True, False, True, fixed_sigma=0.3),
        MethodSpec("B2 Static TrajOpt (sigma=0.3)", True, False, False, False, fixed_sigma=0.3),
        MethodSpec("B3 BTO-Flex full", True, True, True, True),
        MethodSpec("B4 BTO-Flex w/o soft-adapt", True, True, False, True, fixed_sigma=0.3),
        MethodSpec("B5 BTO-Flex always-replan", True, True, True, False),
        MethodSpec("B6 Oracle", True, False, True, False, oracle=True),
    ]
    summaries = []
    all_rows = {}
    for spec in specs:
        rows = []
        for ep in episodes:
            # per-episode deterministic rng for observations
            rng = np.random.default_rng(ep.seed ^ 0x5A5A)
            rows.append(simulate_episode(ep, spec, rng))
        all_rows[spec.name] = rows
        summaries.append(summarize(spec.name, rows))
    if verbose:
        print("=" * 112)
        print(f"BTO-Flex benchmark: {n_episodes} episodes, seed={SEED}")
        print("=" * 112)
        hdr = (f"{'method':38s} {'succ':>6s} {'coll':>6s} {'time':>6s} "
               f"{'mfail':>6s} {'smooth':>8s} {'len':>6s} {'calls':>6s} "
               f"{'iters':>6s} {'narrow':>6s} {'wide':>6s} {'hold':>6s}")
        print(hdr)
        print("-" * len(hdr))
        for s in summaries:
            print(f"{s['name']:38s} {s['success']*100:5.1f}% "
                  f"{s['collided']*100:5.1f}% {s['kin']*100:5.1f}% "
                  f"{s['mfail']*100:5.1f}% {s['smooth']*1e3:8.3f} "
                  f"{s['plen']:6.2f} {s['calls']:6.2f} {s['iters']:6.1f} "
                  f"{s['narrow']*100:5.1f}% {s['wide']*100:5.1f}% "
                  f"{s['hold']:6.2f}")

        # --- success breakdown by uncertainty H and gap width ---
        short = ["B0 R7 Geo-Flex (rigid, no TO/BT)",
                 "B1 Fixed-BT reactive polyline",
                 "B2 Static TrajOpt (sigma=0.3)",
                 "B3 BTO-Flex full",
                 "B4 BTO-Flex w/o soft-adapt",
                 "B5 BTO-Flex always-replan",
                 "B6 Oracle"]
        print("\n--- success rate by uncertainty H(b) ---")
        print(f"{'H bin':14s}" + "".join(f"{n[:2]:>7s}" for n in short))
        hbins = [(0.2, 0.6), (0.6, 1.0), (1.0, 1.4)]
        for lo, hi in hbins:
            idx = [i for i, ep in enumerate(episodes) if lo <= ep.H < hi + (1e-9 if hi == 1.4 else 0)]
            line = f"[{lo:.1f},{hi:.1f}){'':4s}"
            for name in short:
                rr = [all_rows[name][i]["success"] for i in idx]
                line += f"{np.mean(rr)*100:6.1f}%"
            print(line)
        print("\n--- success rate by narrow-gap width w ---")
        print(f"{'w bin':14s}" + "".join(f"{n[:2]:>7s}" for n in short))
        wbins = [(0.52, 0.65), (0.65, 0.75), (0.75, 0.86)]
        for lo, hi in wbins:
            idx = [i for i, ep in enumerate(episodes)
                   if lo <= ep.w_gap < hi + (1e-9 if hi == 0.86 else 0)]
            line = f"[{lo:.2f},{hi:.2f}){'':3s}"
            for name in short:
                rr = [all_rows[name][i]["success"] for i in idx]
                line += f"{np.mean(rr)*100:6.1f}%"
            print(line)

        # --- certificate hold efficiency ---
        print("\n--- certificate hold / compute ---")
        for name in ["B3 BTO-Flex full", "B5 BTO-Flex always-replan"]:
            rows = all_rows[name]
            ticks = np.mean([r["bt_ticks"] for r in rows])
            hold_rate = np.mean([r["route"]["hold"] / max(r["bt_ticks"], 1)
                                 for r in rows])
            calls = np.mean([r["opt_calls"] for r in rows])
            iters = np.mean([r["opt_iters"] for r in rows])
            print(f"{name:32s} hold_rate={hold_rate*100:5.1f}% "
                  f"opt_calls={calls:5.2f} opt_iters={iters:7.1f} "
                  f"succ={np.mean([r['success'] for r in rows])*100:5.1f}%")
    return summaries


if __name__ == "__main__":
    run_benchmark(240)
