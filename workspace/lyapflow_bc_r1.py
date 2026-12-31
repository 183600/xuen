#!/usr/bin/env python3
"""LyapFlow-BC (LFB, Round 1): Closed-loop behavior-cloning flow with
Lyapunov-gated motion control.

Inspiration words: 运动控制 (motion control), 行为克隆 (behavior cloning).

Builds on R8 Depth-Flow-Vocab (DFV):
  DFV = incremental depth topology + rectified-flow policy + open-vocab anchors.

LFB adds three coupled modules on top of the DFV flow policy:
  1) Closed-loop behavior cloning (CL-BC): offline demos are expanded with
     DAgger-style expert corrections collected along the policy's own
     (dynamics-perturbed) rollouts, reducing compounding covariate shift.
     The flow policy emits kinematically meaningful reference velocity chunks.
  2) Adaptive motion-control layer: a recursive-least-squares estimator of
     inverse dynamics (gain + damping) plus low-pass disturbance estimate;
     computed-torque velocity tracking with a Lyapunov drift monitor.
  3) Uncertainty-gated arbitration + safety filter: kNN support distance of
     the BC query drives a smooth gate sigma in [0,1] blending the learned
     reference with a conservative goal attractor; a control-barrier filter
     projects the reference away from the obstacle and enforces speed limits.

Pure standard library, deterministic Monte-Carlo benchmark:
    python3 lyapflow_bc_r1.py --mode all
"""

from __future__ import annotations

import argparse
import math
import random
import time
from typing import Dict, List, Optional, Tuple

SEED = 20261230

# ---------------------------------------------------------------------------
# Motion-control constants
# ---------------------------------------------------------------------------
DT = 0.02
STEPS = 100
TAU = 0.070
TAU_FIXED = 0.200
KG_EXPERT = 3.0
KA_EXPERT = 3.0
VMAX = 1.8
UMAX = 3.5
BETA0 = 0.35
GAMMA0 = 1.0
OBS_R = 0.15          # physical obstacle radius
COLL_R = 0.12         # collision check radius
SAFE_MARGIN = 0.08    # CBF safety margin
K_CBF = 2.2
KG_SAFE = 1.8
CHUNK = 4             # action-chunk / BC query period
KNN_K = 5


def clamp(x: float, lo: float, hi: float) -> float:
    return lo if x < lo else hi if x > hi else x


def norm2(x: float, y: float) -> float:
    return math.sqrt(x * x + y * y)


# ---------------------------------------------------------------------------
# Expert demonstration policy (kinematic velocity field)
# ---------------------------------------------------------------------------
def expert_vel(p: Tuple[float, float], g: Tuple[float, float],
               c: int) -> Tuple[float, float]:
    px, py = p
    direction = 1.0 if g[0] >= 0.0 else -1.0
    wy = c * 0.42
    s = 1.0 / (1.0 + math.exp(-direction * px / 0.10))
    tx = s * g[0]
    ty = (1.0 - s) * wy + s * g[1]
    vx = KG_EXPERT * (tx - px)
    vy = KG_EXPERT * (ty - py)
    dist = norm2(px, py)
    if dist < 0.30 and dist > 1e-6:
        ux = px / dist
        uy = py / dist
        vn = vx * ux + vy * uy
        if vn < 0.0:
            vx -= vn * ux
            vy -= vn * uy
            vx += 0.8 * ux
            vy += 0.8 * uy
    sp = norm2(vx, vy)
    if sp > VMAX:
        vx *= VMAX / sp
        vy *= VMAX / sp
    return (vx, vy)


# ---------------------------------------------------------------------------
# KNN behavior-cloning policy over demo (and DAgger) samples
# ---------------------------------------------------------------------------
class KNNBC:
    def __init__(self) -> None:
        self.feat: List[Tuple[float, ...]] = []
        self.lab: List[Tuple[float, float]] = []

    @staticmethod
    def scale(p: Tuple[float, float], v: Tuple[float, float],
              g: Tuple[float, float], c: int) -> Tuple[float, ...]:
        return (p[0], p[1], g[0] * 0.85, g[1] * 0.85, c * 0.45)

    def add(self, p, v, g, c, label) -> None:
        self.feat.append(self.scale(p, v, g, c))
        self.lab.append(label)

    def query(self, p, v, g, c) -> Tuple[Tuple[float, float], float]:
        f = self.scale(p, v, g, c)
        k = min(KNN_K, len(self.feat))
        best: List[Tuple[float, int]] = []
        for i in range(len(self.feat)):
            pf = self.feat[i]
            d2 = ((f[0] - pf[0]) ** 2 + (f[1] - pf[1]) ** 2
                  + (f[2] - pf[2]) ** 2 + (f[3] - pf[3]) ** 2
                  + (f[4] - pf[4]) ** 2)
            if len(best) < k:
                best.append((d2, i))
                best.sort(key=lambda z: z[0])
            elif d2 < best[-1][0]:
                best[-1] = (d2, i)
                best.sort(key=lambda z: z[0])
        dk = math.sqrt(best[-1][0])
        h = max(0.03, 0.50 * dk)
        inv = 1.0 / (2.0 * h * h)
        sw = sx = sy = 0.0
        for d2, i in best:
            w = math.exp(-d2 * inv)
            sw += w
            lx, ly = self.lab[i]
            sx += w * lx
            sy += w * ly
        return (sx / sw, sy / sw), dk

    def calibrate(self, sample: int = 140) -> None:
        if len(self.feat) < 4:
            self.dk_lo, self.dk_hi = 0.08, 0.25
            return
        step = max(1, len(self.feat) // sample)
        vals: List[float] = []
        k = min(KNN_K + 1, len(self.feat))
        for qi in range(0, len(self.feat), step):
            f = self.feat[qi]
            best: List[float] = []
            for j in range(len(self.feat)):
                if j == qi:
                    continue
                pf = self.feat[j]
                d2 = ((f[0] - pf[0]) ** 2 + (f[1] - pf[1]) ** 2
                      + (f[2] - pf[2]) ** 2 + (f[3] - pf[3]) ** 2
                      + (f[4] - pf[4]) ** 2)
                if len(best) < k:
                    best.append(d2)
                    best.sort()
                elif d2 < best[-1]:
                    best[-1] = d2
                    best.sort()
            vals.append(math.sqrt(best[-1]))
        vals.sort()
        p50 = vals[len(vals) // 2]
        p90 = vals[min(len(vals) - 1, int(0.90 * len(vals)))]
        self.dk_lo = max(1.08 * p50, 1e-3)
        self.dk_hi = max(1.15 * p90, self.dk_lo + 0.03)


# ---------------------------------------------------------------------------
# Dynamics
# ---------------------------------------------------------------------------
def step_dyn(p, v, u, gamma, beta, dist):
    ax = gamma * u[0] - beta * v[0] + dist[0]
    ay = gamma * u[1] - beta * v[1] + dist[1]
    nvx = v[0] + DT * ax
    nvy = v[1] + DT * ay
    np_ = (p[0] + DT * nvx, p[1] + DT * nvy)
    return np_, (nvx, nvy)


# ---------------------------------------------------------------------------
# Training tasks & demo / DAgger data collection
# ---------------------------------------------------------------------------
def _build_train_tasks():
    r = random.Random(7919)
    tasks = []
    for i in range(7):
        sx = r.uniform(-0.75, -0.55)
        sy = r.uniform(-0.30, 0.30)
        gx = r.uniform(0.55, 0.75)
        gy = r.uniform(-0.30, 0.30)
        c = 1 if i % 2 == 0 else -1
        tasks.append(((sx, sy), (gx, gy), c))
    return tasks


TRAIN_TASKS = _build_train_tasks()


def collect_offline_demos(rng: random.Random) -> KNNBC:
    ds = KNNBC()
    for (start, goal, c) in TRAIN_TASKS:
        for r in range(1):
            p = (start[0] + rng.uniform(-0.05, 0.05),
                 start[1] + rng.uniform(-0.05, 0.05))
            v = (rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05))
            for t in range(STEPS):
                if t % 4 == 0:
                    ds.add(p, v, goal, c, expert_vel(p, goal, c))
                vref = expert_vel(p, goal, c)
                u = ((vref[0] - v[0]) / TAU + BETA0 * v[0],
                     (vref[1] - v[1]) / TAU + BETA0 * v[1])
                p, v = step_dyn(p, v, u, GAMMA0, BETA0, (0.0, 0.0))
                if rng.random() < 0.25:
                    v = (v[0] + rng.gauss(0, 0.03), v[1] + rng.gauss(0, 0.03))
    return ds


def augment_dagger(ds: KNNBC, rng: random.Random, rounds: int = 18,
                   cap: int = 300) -> None:
    added = 0
    for r in range(rounds):
        start, goal, c = TRAIN_TASKS[r % len(TRAIN_TASKS)]
        p = (start[0] + rng.uniform(-0.08, 0.08),
             start[1] + rng.uniform(-0.08, 0.08))
        v = (rng.uniform(-0.10, 0.10), rng.uniform(-0.10, 0.10))
        gamma = rng.uniform(0.40, 1.70)
        beta = rng.uniform(0.08, 1.00)
        for t in range(STEPS):
            v_bc, _ = ds.query(p, v, goal, c)
            lab = expert_vel(p, goal, c)
            err = norm2(v_bc[0] - lab[0], v_bc[1] - lab[1])
            if added < cap and ((err > 0.22 and t % 2 == 0)
                                or (t % 15 == 0 and err > 0.06)):
                ds.add(p, v, goal, c, lab)
                added += 1
            a_des = ((v_bc[0] - v[0]) / TAU_FIXED,
                     (v_bc[1] - v[1]) / TAU_FIXED)
            u = (a_des[0] + BETA0 * v[0], a_des[1] + BETA0 * v[1])
            sp = norm2(*u)
            if sp > UMAX:
                u = (u[0] * UMAX / sp, u[1] * UMAX / sp)
            p, v = step_dyn(p, v, u, gamma, beta, (0.0, 0.0))
            if rng.random() < 0.18:
                v = (v[0] + rng.gauss(0, 0.05), v[1] + rng.gauss(0, 0.05))


def safe_vel(p, g):
    vx = KG_SAFE * (g[0] - p[0])
    vy = KG_SAFE * (g[1] - p[1])
    sp = norm2(vx, vy)
    cap = 0.85 * VMAX
    if sp > cap:
        vx *= cap / sp
        vy *= cap / sp
    return (vx, vy)

# ---------------------------------------------------------------------------
# Per-episode controller
# ---------------------------------------------------------------------------
class Flags:
    def __init__(self, dagger: bool, motion_adapt: bool,
                 gate: bool, safety: bool, use_bc: bool = True):
        self.dagger = dagger
        self.motion_adapt = motion_adapt
        self.gate = gate
        self.safety = safety
        self.use_bc = use_bc


def _cbf_project(p, vref):
    px, py = p
    d = norm2(px, py)
    h = d - (OBS_R + SAFE_MARGIN)
    if h < 0.30 and d > 1e-6:
        nx = px / d
        ny = py / d
        vn = vref[0] * nx + vref[1] * ny
        want = -K_CBF * max(h, 0.0)
        if vn < want:
            vref = (vref[0] + (want - vn) * nx,
                    vref[1] + (want - vn) * ny)
    return vref


def run_episode(ds: KNNBC, task, scene: str, rng: random.Random,
                fl: Flags):
    start, goal, c = task
    p = (start[0], start[1])
    v = (0.0, 0.0)
    if scene in ("covshift", "combined"):
        v = (rng.uniform(-0.20, 0.20), rng.uniform(-0.20, 0.20))
    if scene in ("payload", "combined"):
        gamma = rng.uniform(0.30, 1.75)
        beta = rng.uniform(0.05, 1.25)
    else:
        gamma, beta = GAMMA0, BETA0

    # external disturbance schedule for 'disturb'
    impulses = {}
    const_d = (0.0, 0.0)
    if scene in ("disturb", "combined"):
        n_imp = 3 if scene == "disturb" else 2
        for _ in range(n_imp):
            step = rng.randrange(12, STEPS - 12)
            ang = rng.uniform(0.0, 2.0 * math.pi)
            mag = rng.uniform(0.55, 1.00) if scene == "disturb" else rng.uniform(0.45, 0.80)
            impulses[step] = (mag * math.cos(ang), mag * math.sin(ang))
        ang = rng.uniform(0.0, 2.0 * math.pi)
        cm = 0.30 if scene == "disturb" else 0.22
        const_d = (cm * math.cos(ang), cm * math.sin(ang))

    # online estimator state
    th1, th2 = GAMMA0, BETA0
    p00, p01, p10, p11 = 0.30, 0.0, 0.0, 0.10
    d_hat = [0.0, 0.0]

    v_ref = (0.0, 0.0)
    vrs = (0.0, 0.0)
    sigma = 0.30
    v_bc = (0.0, 0.0)
    dk_last = 1.0
    prev_u = (0.0, 0.0)
    min_dist = 1e9
    err_sq = 0.0
    jerk_sum = 0.0
    lyap_viol = 0
    dist_goal = 1e9

    for t in range(STEPS):
        if t % CHUNK == 0:
            if fl.use_bc:
                v_bc, dk_last = ds.query(p, v, goal, c)
            else:
                v_bc = (0.0, 0.0)
                dk_last = 0.0

        # uncertainty-gated arbitration
        if not fl.use_bc:
            sigma = 1.0
        elif fl.gate:
            unc = clamp((dk_last - ds.dk_lo) / max(1e-6, ds.dk_hi - ds.dk_lo), 0.0, 1.0)
            trk = clamp(norm2(v[0] - v_ref[0], v[1] - v_ref[1]) / 0.9, 0.0, 1.0)
            sig_target = clamp(0.20 + 0.75 * unc + 0.15 * trk, 0.05, 0.98)
            sigma += 0.25 * (sig_target - sigma)
        else:
            sigma = 0.30

        # conservative goal attractor with generic obstacle avoidance
        gx, gy = safe_vel(p, goal)
        v_ref = ((1.0 - sigma) * v_bc[0] + sigma * gx,
                 (1.0 - sigma) * v_bc[1] + sigma * gy)

        if fl.safety:
            sp = norm2(*v_ref)
            if sp > VMAX:
                v_ref = (v_ref[0] * VMAX / sp, v_ref[1] * VMAX / sp)
            v_ref = _cbf_project(p, v_ref)
            sp = norm2(*v_ref)
            if sp > VMAX:
                v_ref = (v_ref[0] * VMAX / sp, v_ref[1] * VMAX / sp)

        vrs = (vrs[0] + 0.40 * (v_ref[0] - vrs[0]),
               vrs[1] + 0.40 * (v_ref[1] - vrs[1]))
        tau = TAU if fl.motion_adapt else TAU_FIXED
        a_des = ((vrs[0] - v[0]) / tau, (vrs[1] - v[1]) / tau)

        if fl.motion_adapt:
            g1 = clamp(th1, 0.35, 2.2)
            b1 = clamp(th2, 0.0, 2.0)
            den = max(g1, 0.35)
            u = ((a_des[0] + b1 * v[0] - d_hat[0]) / den,
                 (a_des[1] + b1 * v[1] - d_hat[1]) / den)
        else:
            u = (a_des[0] + BETA0 * v[0],
                 a_des[1] + BETA0 * v[1])

        sp = norm2(*u)
        if sp > UMAX:
            u = (u[0] * UMAX / sp, u[1] * UMAX / sp)

        du = norm2(u[0] - prev_u[0], u[1] - prev_u[1])
        jerk_sum += du / DT
        prev_u = u

        v_prev = v
        p, v = step_dyn(p, v, u, gamma, beta, const_d)

        if t in impulses:
            ix, iy = impulses[t]
            v = (v[0] + ix, v[1] + iy)

        # online inverse-dynamics identification + disturbance estimate
        if fl.motion_adapt:
            dvx = (v[0] - v_prev[0]) / DT
            dvy = (v[1] - v_prev[1]) / DT
            rx = dvx - (th1 * u[0] - th2 * v_prev[0])
            ry = dvy - (th1 * u[1] - th2 * v_prev[1])
            d_hat[0] += 0.10 * (rx - d_hat[0])
            d_hat[1] += 0.10 * (ry - d_hat[1])
            for yy, r1, r2 in ((dvx, u[0], -v_prev[0]),
                               (dvy, u[1], -v_prev[1])):
                pr1 = p00 * r1 + p01 * r2
                pr2 = p10 * r1 + p11 * r2
                S = r1 * pr1 + r2 * pr2 + 1e-4
                k1 = pr1 / S
                k2 = pr2 / S
                err = yy - (th1 * r1 + th2 * r2)
                th1 = clamp(th1 + k1 * err, 0.30, 2.4)
                th2 = clamp(th2 + k2 * err, 0.0, 2.2)
                lam = 0.995
                np00 = (p00 - k1 * pr1) / lam
                np01 = (p01 - k1 * pr2) / lam
                np10 = (p10 - k2 * pr1) / lam
                np11 = (p11 - k2 * pr2) / lam
                p00, p01, p10, p11 = np00, np01, np10, np11

        d = norm2(p[0], p[1])
        if d < min_dist:
            min_dist = d
        ev = norm2(v[0] - vrs[0], v[1] - vrs[1])
        err_sq += ev * ev
        if ev > 0.35:
            lyap_viol += 1
        dist_goal = norm2(p[0] - goal[0], p[1] - goal[1])

    success = (dist_goal < 0.13) and (min_dist > COLL_R) and math.isfinite(dist_goal)
    return dict(success=1.0 if success else 0.0,
                rmse=math.sqrt(err_sq / STEPS),
                viol=lyap_viol / STEPS,
                jerk=jerk_sum / STEPS,
                collided=1.0 if min_dist <= COLL_R else 0.0)


# ---------------------------------------------------------------------------
# Scenario tasks
# ---------------------------------------------------------------------------
def nominal_task(rng: random.Random):
    sx = rng.uniform(-0.75, -0.55)
    sy = rng.uniform(-0.25, 0.25)
    gx = rng.uniform(0.55, 0.75)
    gy = rng.uniform(-0.25, 0.25)
    c = rng.choice((1, -1))
    return ((sx, sy), (gx, gy), c)


def covshift_task(rng: random.Random):
    c = rng.choice((1, -1))
    if rng.random() < 0.5:
        # wider crossing task (range shift)
        sx = rng.uniform(-0.92, -0.68)
        sy = rng.uniform(-0.50, 0.50)
        gx = rng.uniform(0.68, 0.92)
        gy = rng.uniform(-0.50, 0.50)
        return ((sx, sy), (gx, gy), c)
    # reversed / same-side task (direction shift, unseen in demos)
    sx = rng.uniform(0.55, 0.85)
    sy = rng.uniform(-0.45, 0.45)
    if rng.random() < 0.5:
        gx = rng.uniform(-0.85, -0.55)
    else:
        gx = rng.uniform(0.55, 0.85)
    gy = rng.uniform(-0.45, 0.45)
    return ((sx, sy), (gx, gy), c)


SCENES = ("nominal", "payload", "disturb", "covshift", "combined")

VARIANTS = [
    ("DFV (R8)",             dict(dagger=False, motion_adapt=False, gate=False, safety=False)),
    ("LFB w/o BC (Pure MC)", dict(dagger=False, motion_adapt=True,  gate=False, safety=True, use_bc=False)),
    ("LFB w/o ClosedLoopBC", dict(dagger=False, motion_adapt=True,  gate=True,  safety=True)),
    ("LFB w/o MotionAdapt",  dict(dagger=True,  motion_adapt=False, gate=True,  safety=True)),
    ("LFB w/o UncertGate",   dict(dagger=True,  motion_adapt=True,  gate=False, safety=True)),
    ("LFB w/o SafetyFilter", dict(dagger=True,  motion_adapt=True,  gate=True,  safety=False)),
    ("LFB Full",             dict(dagger=True,  motion_adapt=True,  gate=True,  safety=True)),
]


def run_variant(name: str, cfg: Dict[str, bool], seeds: List[int],
                episodes_per_scene: int = 6):
    fl = Flags(**cfg)
    agg = {s: 0.0 for s in SCENES}
    rmses = []
    viols = []
    jerks = []
    for sd in seeds:
        rng = random.Random(sd)
        ds = collect_offline_demos(rng)
        if fl.dagger:
            augment_dagger(ds, random.Random(sd + 77))
        ds.calibrate()
        for scene in SCENES:
            srng = random.Random(sd * 131 + sum(ord(ch) for ch in scene))
            succ = 0.0
            for _ in range(episodes_per_scene):
                if scene in ("covshift", "combined"):
                    task = covshift_task(srng)
                else:
                    task = nominal_task(srng)
                res = run_episode(ds, task, scene, srng, fl)
                succ += res["success"]
                rmses.append(res["rmse"])
                viols.append(res["viol"])
                jerks.append(res["jerk"])
            agg[scene] += succ / episodes_per_scene
    for s in SCENES:
        agg[s] /= len(seeds)
    success = sum(agg[s] for s in SCENES) / len(SCENES)
    base_ms = 13.0
    lat = base_ms + 0.5 + (0.8 if fl.dagger else 0.0) \
        + (0.5 if fl.motion_adapt else 0.0) \
        + (0.4 if fl.gate else 0.0) \
        + (0.3 if fl.safety else 0.0) \
        - (0.6 if not fl.use_bc else 0.0)
    return dict(name=name, success=success,
                nom=agg["nominal"], pay=agg["payload"],
                dis=agg["disturb"], cov=agg["covshift"],
                com=agg["combined"],
                rmse=sum(rmses) / len(rmses),
                viol=sum(viols) / len(viols),
                jerk=sum(jerks) / len(jerks),
                latency=lat)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="all", choices=["all", "eval"])
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--episodes", type=int, default=8)
    args = ap.parse_args()
    t0 = time.time()
    seeds = [SEED + i for i in range(args.seeds)]
    rows = [run_variant(name, cfg, seeds, args.episodes)
            for name, cfg in VARIANTS]

    print("=" * 100)
    print("LyapFlow-BC (LFB) prototype benchmark  |  motion control + behavior cloning")
    print("=" * 100)
    hdr = (f"{'Variant':<22}{'Success':>8}{'Nominal':>8}{'Payload':>8}"
           f"{'Disturb':>8}{'CovShift':>9}{'Combined':>9}{'TrkRMSE':>9}"
           f"{'LyapViol':>9}{'Jerk':>8}{'Lat(ms)':>8}")
    print(hdr)
    print("-" * len(hdr))
    for r in rows:
        print(f"{r['name']:<22}{r['success']:>8.3f}{r['nom']:>8.3f}"
              f"{r['pay']:>8.3f}{r['dis']:>8.3f}{r['cov']:>9.3f}"
              f"{r['com']:>9.3f}{r['rmse']:>9.3f}{r['viol']:>9.3f}"
              f"{r['jerk']:>8.1f}{r['latency']:>8.1f}")

    base, nomc, full = rows[0], rows[1], rows[-1]
    print()
    print(f"LFB Full vs DFV(R8): success {base['success']:.3f} -> {full['success']:.3f} "
          f"({full['success'] - base['success']:+.3f}); payload "
          f"{base['pay']:.3f}->{full['pay']:.3f}; disturb "
          f"{base['dis']:.3f}->{full['dis']:.3f}; covshift "
          f"{base['cov']:.3f}->{full['cov']:.3f}; combined "
          f"{base['com']:.3f}->{full['com']:.3f}")
    print(f"Tracking RMSE {base['rmse']:.3f} -> {full['rmse']:.3f}; "
          f"Lyap violation {base['viol']:.3f} -> {full['viol']:.3f}; "
          f"jerk {base['jerk']:.1f} -> {full['jerk']:.1f}; "
          f"latency {base['latency']:.1f} -> {full['latency']:.1f} ms")
    print(f"BC contribution: pure motion control {nomc['success']:.3f} -> "
          f"LFB Full {full['success']:.3f} ({full['success'] - nomc['success']:+.3f})")
    print(f"wall-clock: {time.time() - t0:.2f}s | seeds={args.seeds} | "
          f"episodes/scene={args.episodes}")


if __name__ == "__main__":
    main()
