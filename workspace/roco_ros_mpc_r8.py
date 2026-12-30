#!/usr/bin/env python3
"""ROCO-MPC (Round 8): QoS-aware Optimal Control Orchestration on a ROS 2 graph.

Builds on Geo-Flex-GNN (R7):
  - R7 Flexor soft-rigid policy is kept as a warm-start/prior branch.
  - ROS 2 computational graph (nodes/topics/QoS deadlines, history depth) is
    modeled explicitly. End-to-end latency = communication delay + controller
    computation; messages carry timestamps so the controller knows its age.
  - The optimal-control layer is a receding-horizon LQR-MPC with terminal
    Riccati value, delay compensation via control-history prediction, QoS-aware
    horizon adaptation, certified infinite-horizon LQR fallback, and a
    speed-CBF safety filter.
"""

import time
from dataclasses import dataclass
import numpy as np

# ----------------------------------------------------------------------------
# Physical system: 2D double integrator, dt = 0.05 s
# ----------------------------------------------------------------------------
DT = 0.05
A = np.array([
    [1, 0, DT, 0],
    [0, 1, 0, DT],
    [0, 0, 1, 0],
    [0, 0, 0, 1],
], dtype=float)
B = np.array([
    [0.5 * DT * DT, 0],
    [0, 0.5 * DT * DT],
    [DT, 0],
    [0, DT],
], dtype=float)
Q = np.diag([15.0, 15.0, 2.0, 2.0])
R = np.diag([0.5, 0.5])
U_MAX = 2.0
V_MAX = 1.08
V_MARGIN = 0.05
SAFE_RADIUS = 2.6
N_NOM = 10
D_DEADLINE = 6.0          # QoS deadline in control steps (300 ms)
C_BASE, C_PER_N = 0.50, 0.15
C_LQR = 0.25


def solve_dare(A, B, Q, R, iters=600):
    P = Q.copy()
    for _ in range(iters):
        M = R + B.T @ P @ B
        K = np.linalg.solve(M, B.T @ P @ A)
        P_new = Q + A.T @ P @ A - A.T @ P @ B @ K
        if np.max(np.abs(P_new - P)) < 1e-10:
            P = P_new
            break
        P = P_new
    M = R + B.T @ P @ B
    K = np.linalg.solve(M, B.T @ P @ A)
    return P, K


P_INF, K_LQR = solve_dare(A, B, Q, R)


def circular_ref(k):
    radius, omega = 1.2, 0.80
    th = omega * k * DT
    p = np.array([radius * np.cos(th), radius * np.sin(th)])
    v = np.array([-radius * omega * np.sin(th), radius * omega * np.cos(th)])
    return np.concatenate([p, v])


def riccati_mpc(x0, refs, N, P_term=P_INF, u_max=U_MAX):
    """Finite-horizon LQR-MPC with terminal value P_term, input clipping."""
    Ps = [None] * (N + 1)
    qs = [None] * (N + 1)
    Ks = [None] * N
    ks = [None] * N
    Ps[N] = P_term
    qs[N] = -P_term @ refs[N]
    for t in range(N - 1, -1, -1):
        Pn, qn = Ps[t + 1], qs[t + 1]
        M = R + B.T @ Pn @ B
        Minv = np.linalg.inv(M)
        AtPB = A.T @ Pn @ B
        Ks[t] = Minv @ (B.T @ Pn @ A)
        ks[t] = Minv @ (B.T @ qn)
        Ps[t] = Q + A.T @ Pn @ A - AtPB @ Ks[t]
        qs[t] = -Q @ refs[t] + A.T @ qn - AtPB @ ks[t]
    x = x0.copy()
    us = []
    for t in range(N):
        u = -Ks[t] @ x - ks[t]
        u = np.clip(u, -u_max, u_max)
        us.append(u)
        x = A @ x + B @ u
    return us[0]


# ----------------------------------------------------------------------------
# ROS 2 graph / QoS latency model
# ----------------------------------------------------------------------------
@dataclass
class ROS2Graph:
    """Five-node control chain represented by per-topic QoS contracts."""
    load: float = 1.0
    deadline: float = D_DEADLINE
    history_depth: int = 12

    def sample_delay(self, rng):
        base = 2
        la = rng.poisson(self.load) + rng.poisson(0.3 * self.load)
        burst = 0
        if rng.random() < min(0.08 * self.load, 0.35):
            burst = rng.poisson(2.5)
        return int(np.clip(base + la + burst, 1, 12))


def compute_time(N):
    return C_BASE + C_PER_N * N


def ref_feedforward(k):
    r_now = circular_ref(k)
    r_next = circular_ref(k + 1)
    return (r_next[2:4] - r_now[2:4]) / DT


def lqr_track(x, ref, K):
    u_ff = ref_feedforward_from_ref(ref)
    return u_ff - K @ (x - ref)


def ref_feedforward_from_ref(ref):
    # reference acceleration for the circular trajectory: -omega^2 * position
    return -(0.80 ** 2) * ref[:2]


def apply_speed_cbf(x, u, delta=0):
    """Project acceleration so that the next velocity stays in the safe ball."""
    v = x[2:4]
    v_next = v + DT * u
    n = np.linalg.norm(v_next)
    v_target = V_MAX - V_MARGIN - 0.012 * delta
    if n > v_target:
        v_safe = v_next * (v_target / n)
        u = (v_safe - v) / DT
    return np.clip(u, -U_MAX, U_MAX)


# ----------------------------------------------------------------------------
# Controllers
# ----------------------------------------------------------------------------
class GeoFlexProxy:
    """R7 proxy: delay-unaware soft-rigid reactive policy (sigma=0.3)."""
    name = "B1 Geo-Flex-GNN (R7 proxy)"

    def __init__(self, sigma=0.3):
        self.sigma = sigma

    def act(self, x_del, x_pred, k, qos, rng):
        K = (1.0 - self.sigma) * K_LQR + self.sigma * (0.70 * K_LQR)
        r = circular_ref(k)
        u = ref_feedforward_from_ref(r) - K @ (x_del - r)
        return np.clip(u, -U_MAX, U_MAX), 0, C_LQR


class NominalLQR:
    name = "B2 Nominal LQR (delay-unaware)"

    def act(self, x_del, x_pred, k, qos, rng):
        r = circular_ref(k)
        u = ref_feedforward_from_ref(r) - K_LQR @ (x_del - r)
        return np.clip(u, -U_MAX, U_MAX), 0, C_LQR


class IdealMPC:
    name = "B3 Ideal MPC (oracle, no delay)"

    def act(self, x_del, x_pred, k, qos, rng):
        refs = [circular_ref(k + t) for t in range(N_NOM + 1)]
        u = riccati_mpc(x_pred, refs, N_NOM)
        return u, N_NOM, compute_time(N_NOM)


class NaiveQoSMPC:
    name = "B4 QoS-Naive MPC (stale state, fixed N)"

    def act(self, x_del, x_pred, k, qos, rng):
        refs = [circular_ref(k + t) for t in range(N_NOM + 1)]
        u = riccati_mpc(x_del, refs, N_NOM)
        return u, N_NOM, compute_time(N_NOM)


class ROCOMPC:
    """Delay-compensated, QoS-adaptive MPC + certified LQR fallback + CBF."""
    name = "B5 ROCO-MPC (ours)"

    def __init__(self, use_delay_comp=True, use_qos_adapt=True,
                 use_safety=True, sigma=0.3):
        self.use_delay_comp = use_delay_comp
        self.use_qos_adapt = use_qos_adapt
        self.use_safety = use_safety
        self.sigma = sigma
        self.miss_window = []

    def _budget_horizon(self, delta):
        # keep 0.25-step jitter reserve inside the QoS deadline
        budget = D_DEADLINE - delta - 0.25
        n = int(np.floor((budget - C_BASE) / C_PER_N))
        return max(3, min(N_NOM, n))

    def act(self, x_del, x_pred, k, qos, rng):
        delta = qos["delta"]
        if self.use_qos_adapt:
            budget = D_DEADLINE - delta - 0.25
            need_fallback = budget < compute_time(3)
            N_eff = 0 if need_fallback else self._budget_horizon(delta)
            if need_fallback:
                # Certified infinite-horizon LQR + Flexor soft-rigid prior
                x_use = x_pred if self.use_delay_comp else x_del
                K_mix = ((1 - self.sigma) * K_LQR +
                         self.sigma * 0.70 * K_LQR)
                r = circular_ref(k)
                u = ref_feedforward_from_ref(r) - K_mix @ (x_use - r)
                if self.use_safety:
                    u = apply_speed_cbf(x_use, u, delta)
                miss = 1.0 if delta + C_LQR > D_DEADLINE else 0.0
                self.miss_window.append(miss)
                return u, 0, C_LQR
        else:
            N_eff = N_NOM

        x_use = x_pred if self.use_delay_comp else x_del
        refs = [circular_ref(k + t) for t in range(N_eff + 1)]
        u = riccati_mpc(x_use, refs, N_eff)
        if self.use_safety:
            u = apply_speed_cbf(x_use, u, delta)
        self.miss_window.append(
            1.0 if delta + compute_time(N_eff) > D_DEADLINE else 0.0)
        return u, N_eff, compute_time(N_eff)


# ----------------------------------------------------------------------------
# Simulation
# ----------------------------------------------------------------------------
def run_episode(controller, graph, seed, T=220):
    rng = np.random.default_rng(seed)
    x = circular_ref(0) + np.array([0.15, -0.10, 0.0, 0.0])
    x_hist = [x.copy()]
    u_hist = []
    errs = []
    energies = []
    violations = 0
    misses = 0
    delays = []
    horizons = []
    comp_times = []
    last_u = np.zeros(2)

    for k in range(T):
        delta = graph.sample_delay(rng)
        delays.append(delta)
        j = max(0, k - delta)
        x_del = x_hist[j].copy()
        # delayed-state estimator: propagate using applied control history
        x_pred = x_del.copy()
        if j < k:
            for tau in range(j, k):
                x_pred = A @ x_pred + B @ u_hist[tau]
        qos = {"delta": delta, "deadline": graph.deadline}
        is_oracle = isinstance(controller, IdealMPC)
        x_arg_del = x if is_oracle else x_del
        x_arg_pred = x if is_oracle else x_pred
        u, n_used, c_time = controller.act(x_arg_del, x_arg_pred, k, qos, rng)
        horizons.append(n_used)
        comp_times.append(c_time)
        # deadline check: communication + computation (oracle ignores comm)
        if is_oracle:
            if c_time > D_DEADLINE + 1e-9:
                misses += 1
        elif delta + c_time > D_DEADLINE + 1e-9:
            misses += 1
        applied = np.clip(u, -U_MAX, U_MAX)
        u_hist.append(applied.copy())
        last_u = applied
        # process noise
        w = np.concatenate([rng.normal(0, 0.003, 2),
                            rng.normal(0, 0.012, 2)])
        x = A @ x + B @ applied + w
        x_hist.append(x.copy())

        ref = circular_ref(k + 1)
        err = x[:2] - ref[:2]
        errs.append(float(err @ err))
        energies.append(float(applied @ applied))
        spd = float(np.linalg.norm(x[2:4]))
        rad = float(np.linalg.norm(x[:2]))
        if spd > V_MAX + 1e-6 or rad > SAFE_RADIUS:
            violations += 1

    rmse = float(np.sqrt(np.mean(errs)))
    return {
        "rmse": rmse,
        "energy": float(np.mean(energies)),
        "viol_rate": violations / T,
        "miss_rate": misses / T,
        "mean_delay": float(np.mean(delays)),
        "mean_N": float(np.mean(horizons)),
        "mean_comp": float(np.mean(comp_times)),
    }


def evaluate(ctrl_cls, load, seeds, T=220):
    rows = []
    for s in seeds:
        graph = ROS2Graph(load=load)
        ctrl = ctrl_cls() if isinstance(ctrl_cls, type) else ctrl_cls
        rows.append(run_episode(ctrl, graph, seed=1000 + s, T=T))
    return {k: (np.mean([r[k] for r in rows]),
                np.std([r[k] for r in rows])) for k in rows[0]}


def main():
    t0 = time.time()
    seeds = range(4)
    loads = [("nominal", 1.0), ("congested", 1.8)]
    methods = [
        ("B1", GeoFlexProxy),
        ("B2", NominalLQR),
        ("B3", IdealMPC),
        ("B4", NaiveQoSMPC),
        ("B5", ROCOMPC),
    ]
    for tag, load in loads:
        print("=" * 78)
        print(f"ROCO-MPC Simulation (R8) | load={load} ({tag}), "
              f"seeds={len(list(seeds))}, deadline={D_DEADLINE} steps")
        print("=" * 78)
        print(f"{'Method':34s} {'RMSE':>16s} {'Viol%':>8s} {'Miss%':>8s} "
              f"{'Energy':>8s} {'N_eff':>7s}")
        print("-" * 78)
        for mid, cls in methods:
            res = evaluate(cls, load, seeds)
            name = (cls.name if isinstance(cls, type) else cls.name)
            print(f"{mid + ' ' + name:34s} "
                  f"{res['rmse'][0]:.4f}±{res['rmse'][1]:.4f}   "
                  f"{100*res['viol_rate'][0]:6.2f}   "
                  f"{100*res['miss_rate'][0]:6.2f}   "
                  f"{res['energy'][0]:7.3f}   "
                  f"{res['mean_N'][0]:5.1f}")
        print()

    # Ablation at congested load
    print("=" * 78)
    print("Ablation at congested load (load=1.8): components of ROCO-MPC")
    print("=" * 78)
    print(f"{'Variant':40s} {'RMSE':>10s} {'Viol%':>8s} {'Miss%':>8s}")
    print("-" * 78)
    variants = [
        ("ROCO full", dict(use_delay_comp=True, use_qos_adapt=True, use_safety=True)),
        ("w/o delay compensation", dict(use_delay_comp=False, use_qos_adapt=True, use_safety=True)),
        ("w/o QoS adaptation/fallback", dict(use_delay_comp=True, use_qos_adapt=False, use_safety=True)),
        ("w/o safety CBF", dict(use_delay_comp=True, use_qos_adapt=True, use_safety=False)),
    ]
    for label, kw in variants:
        rows = []
        for s in seeds:
            graph = ROS2Graph(load=1.8)
            rows.append(run_episode(ROCOMPC(**kw), graph, seed=1000 + s, T=220))
        rmse = np.mean([r['rmse'] for r in rows])
        viol = np.mean([r['viol_rate'] for r in rows])
        miss = np.mean([r['miss_rate'] for r in rows])
        print(f"{label:40s} {rmse:10.4f} {100*viol:7.2f}% {100*miss:7.2f}%")

    # Delay sweep for ROCO vs Naive
    print()
    print("=" * 78)
    print("Load sweep: RMSE (mean over 4 seeds)")
    print("=" * 78)
    print(f"{'load':>6s} {'B2 LQR':>10s} {'B4 Naive':>10s} {'B5 ROCO':>10s}")
    for load in [0.6, 1.0, 1.4, 1.8, 2.2]:
        r2 = evaluate(NominalLQR, load, seeds)['rmse'][0]
        r4 = evaluate(NaiveQoSMPC, load, seeds)['rmse'][0]
        r5 = evaluate(ROCOMPC, load, seeds)['rmse'][0]
        print(f"{load:6.1f} {r2:10.4f} {r4:10.4f} {r5:10.4f}")

    print(f"\nElapsed: {time.time() - t0:.2f}s")


if __name__ == "__main__":
    main()
