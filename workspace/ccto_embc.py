from __future__ import annotations

"""CCTO-EMBC: Cooperative-Control & Trajectory-Optimization Embodied Multi-modal
Behavioral Controller.

Round inspiration: cooperative control / trajectory optimization.
Synthetic verification (numpy only):
  E1 dual-arm rigid cooperative transport: non-cooperative baseline vs periodic
     consensus ADMM vs event-triggered consensus ADMM;
  E2 affect-trajectory coupling (speed/accel cap, safe corridor margin, jerk);
  E3 latency profiles x periodic/event-triggered communication (staleness);
  E4 ablation: latency-inflated uncertainty margin under Congested execution
     mismatch; plus non-cooperative coupling failure.
"""

import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np


# ============================================================================
# 1. Affect / latency / chunk primitives
# ============================================================================

@dataclass
class Affect:
    label: str = "calm"
    confidence: float = 0.8

    @property
    def speed_cap(self) -> float:
        return {"calm": 1.0, "anxious": 0.55, "excited": 1.1, "fatigued": 0.7}[self.label]

    @property
    def margin_boost(self) -> float:
        return {"calm": 0.04, "anxious": 0.16, "excited": 0.06, "fatigued": 0.11}[self.label]

    @property
    def jerk_weight(self) -> float:
        return {"calm": 0.05, "anxious": 0.14, "excited": 0.04, "fatigued": 0.10}[self.label]


@dataclass
class LatencyProfile:
    name: str
    q50: float
    q95: float
    jitter: float
    out_of_order: float = 0.0
    clock_skew: float = 0.0

    def sample(self, rng: random.Random) -> float:
        sigma = max(1e-3, math.log(max(1.05, self.q95 / max(self.q50, 1e-4))) / 1.645)
        mu = math.log(max(self.q50, 1e-4)) - 0.5 * sigma * sigma
        d = rng.lognormvariate(mu, sigma) + rng.uniform(-self.jitter, self.jitter)
        return max(0.0, d)


LATENCY_PROFILES: Dict[str, LatencyProfile] = {
    "LAN": LatencyProfile("LAN", 0.005, 0.020, 0.002),
    "WiFi": LatencyProfile("WiFi", 0.040, 0.120, 0.025, out_of_order=0.05),
    "Congested": LatencyProfile("Congested", 0.150, 0.800, 0.150, out_of_order=0.10),
    "Skew": LatencyProfile("Skew", 0.150, 0.800, 0.150, out_of_order=0.10, clock_skew=0.020),
}


def uncertainty_radius(latency_q95: float, v_norm: float = 0.4, a_norm: float = 1.5) -> float:
    """u_pred(L) = min(1, v_norm*L + 0.5*a_norm*L^2) with a_norm absorbed."""
    return min(1.0, v_norm * latency_q95 + 0.5 * a_norm * latency_q95 * latency_q95)


# ============================================================================
# 2. Double-integrator trajectory transcription
# ============================================================================

class DoubleIntegrator2D:
    """p_{k+1}=p_k+dt v_k+0.5 dt^2 u_k ; v_{k+1}=v_k+dt u_k.

    Positions p(t_1..t_N) are affine in stacked control u=[u_x;u_y] in R^{2N}.
    """

    def __init__(self, N: int = 20, dt: float = 0.1):
        self.N = N
        self.dt = dt
        self.T = N * dt
        P = np.zeros((N, N))
        V = np.zeros((N, N))
        for k in range(1, N + 1):
            for j in range(k):
                P[k - 1, j] = dt * dt * (k - j - 0.5)
                V[k - 1, j] = dt
        Z = np.zeros_like(P)
        self.P1, self.V1 = P, V
        self.Pb = np.block([[P, Z], [Z, P]])
        self.Vb = np.block([[V, Z], [Z, V]])
        self.t_grid = np.arange(1, N + 1) * dt

    def positions(self, p0: np.ndarray, v0: np.ndarray, u: np.ndarray) -> np.ndarray:
        base = np.vstack([p0[0] + self.t_grid * v0[0],
                          p0[1] + self.t_grid * v0[1]]).reshape(-1)
        return (base + self.Pb @ u).reshape(2, self.N)

    def velocities(self, v0: np.ndarray, u: np.ndarray) -> np.ndarray:
        base = np.vstack([v0[0] * np.ones(self.N),
                          v0[1] * np.ones(self.N)]).reshape(-1)
        return (base + self.Vb @ u).reshape(2, self.N)


# ============================================================================
# 3. Local trajectory optimization (convex corridor QP + box control bounds)
# ============================================================================

@dataclass
class AgentSpec:
    name: str
    p0: np.ndarray
    v0: np.ndarray
    goal: np.ndarray
    offset: np.ndarray
    # convex wall/corridor: for t in window, coord coordinate must satisfy
    # sign * p[coord](t) <= bound - margin  (sign=+1 -> p_x <= bound)
    wall_window: Optional[Tuple[float, float]] = None
    wall_coord: int = 0
    wall_sign: float = 1.0
    wall_bound: float = 0.0


class LocalTrajectoryProblem:
    """min_u 0.5 u^T Q u + q^T u + hinge penalties,  |u| <= a_cap."""

    def __init__(self, model: DoubleIntegrator2D, agent: AgentSpec, affect: Affect,
                 margin: float, w_goal: float = 40.0, w_u: float = 0.03,
                 w_vel: float = 25.0, w_wall: float = 200.0,
                 v_base: float = 1.5, a_base: float = 4.0):
        self.m = model
        self.agent = agent
        self.affect = affect
        self.margin = margin
        self.w_vel, self.w_wall = w_vel, w_wall
        self.v_cap = v_base * affect.speed_cap
        self.a_cap = a_base * affect.speed_cap

        N = model.N
        Pb = model.Pb
        self.p_base = np.vstack([
            agent.p0[0] + model.t_grid * agent.v0[0],
            agent.p0[1] + model.t_grid * agent.v0[1],
        ]).reshape(-1)
        self.v_base = np.vstack([
            agent.v0[0] * np.ones(N), agent.v0[1] * np.ones(N)
        ]).reshape(-1)

        # terminal goal cost  w_goal * ||A_N u + b_N - goal||^2
        A_N = np.zeros((2, 2 * N))
        A_N[0, :] = Pb[N - 1, :]
        A_N[1, :] = Pb[2 * N - 1, :]
        b_N = np.array([agent.p0[0] + model.T * agent.v0[0],
                        agent.p0[1] + model.T * agent.v0[1]])
        Q_goal = 2.0 * w_goal * (A_N.T @ A_N)
        q_goal = 2.0 * w_goal * (A_N.T @ (b_N - agent.goal))

        # control effort
        Q_u = 2.0 * w_u * np.eye(2 * N)

        # jerk penalty (affect-modulated)
        D = np.zeros((2 * N - 2, 2 * N))
        for t in range(1, N):
            D[2 * (t - 1):2 * t, 2 * (t - 1):2 * t] = np.eye(2)
            D[2 * (t - 1):2 * t, 2 * t:2 * t + 2] = -np.eye(2)
        Q_j = 2.0 * affect.jerk_weight * (D.T @ D)

        self.Q = Q_goal + Q_u + Q_j
        self.q = q_goal

        # corridor/wall rows in position space
        rows = []
        bound_values = []
        if agent.wall_window is not None:
            t0, t1 = agent.wall_window
            row_offset = agent.wall_coord * N
            for k in range(N):
                tk = model.t_grid[k]
                if t0 - 1e-9 <= tk <= t1 + 1e-9:
                    row = np.zeros(2 * N)
                    row[:] = Pb[row_offset + k, :]
                    rows.append(agent.wall_sign * row)
                    base_val = agent.wall_sign * self.p_base[row_offset + k]
                    bound_values.append(base_val - agent.wall_bound + margin)
        self.wall_A = np.array(rows) if rows else np.zeros((0, 2 * N))
        self.wall_b = np.array(bound_values) if bound_values else np.zeros(0)

        # Lipschitz estimate for FISTA
        normA = float(np.linalg.norm(self.wall_A, 2)) if len(rows) else 0.0
        self.L = (float(np.linalg.norm(self.Q, 2))
                  + 2.0 * w_vel * float(np.linalg.norm(model.Vb, 2) ** 2)
                  + 2.0 * w_wall * normA ** 2 + 1e-6)

    def cost(self, u: np.ndarray) -> float:
        p = self.m.positions(self.agent.p0, self.agent.v0, u)
        v = self.m.velocities(self.agent.v0, u)
        c = 0.5 * float(u @ (self.Q @ u)) + float(self.q @ u)
        speed = np.linalg.norm(v, axis=0)
        c += self.w_vel * float(np.sum(np.maximum(0.0, speed - self.v_cap) ** 2))
        if len(self.wall_b):
            viol = self.wall_A @ u + self.wall_b
            c += self.w_wall * float(np.sum(np.maximum(0.0, viol) ** 2))
        return c

    def grad(self, u: np.ndarray) -> np.ndarray:
        v = self.m.velocities(self.agent.v0, u)
        g = self.Q @ u + self.q
        speed = np.linalg.norm(v, axis=0) + 1e-9
        hv = np.maximum(0.0, speed - self.v_cap)
        if np.any(hv > 0):
            gp_v = (2.0 * self.w_vel * hv / speed)[None, :] * v
            g += self.m.Vb.T @ gp_v.reshape(-1)
        if len(self.wall_b):
            viol = self.wall_A @ u + self.wall_b
            hw = np.maximum(0.0, viol)
            if np.any(hw > 0):
                g += self.wall_A.T @ (2.0 * self.w_wall * hw)
        return g

    def solve(self, u_init: Optional[np.ndarray] = None,
              iters: int = 120) -> np.ndarray:
        u = np.zeros(2 * self.m.N) if u_init is None else u_init.copy()
        y = u.copy()
        t = 1.0
        step = 1.0 / self.L
        for _ in range(iters):
            g = self.grad(y)
            u_new = np.clip(y - step * g, -self.a_cap, self.a_cap)
            t_new = 0.5 * (1.0 + math.sqrt(1.0 + 4.0 * t * t))
            if np.dot(y - u_new, u_new - u) > 0:
                t_new = 1.0
                y = u_new.copy()
            else:
                y = u_new + ((t - 1.0) / t_new) * (u_new - u)
            u, t = u_new, t_new
        return u


# ============================================================================
# 4. Cooperative consensus ADMM with latency + event-triggered communication
# ============================================================================

@dataclass
class CommStats:
    messages: int = 0
    rounds: int = 0
    stale_rounds: int = 0
    watermarks: int = 0


class CooperativeADMM:
    """Consensus ADMM over object-centre trajectory z(t) = p_i(t) - offset_i.

    Local : u_i = argmin J_i(u_i) + (rho/2)||c_i(u_i) - z_used + lam_i||^2
    Global: z   = mean_i(c_i + lam_i)
    Dual  : lam_i <- lam_i + (c_i - z)
    """

    def __init__(self, problems: List[LocalTrajectoryProblem], model: DoubleIntegrator2D,
                 latency: LatencyProfile, seed: int = 0, rho: float = 20.0,
                 max_stale: int = 4, event_triggered: bool = True,
                 eps_comm: float = 0.012, eps_dual: float = 0.03,
                 heartbeat: int = 5, round_period: float = 0.05):
        self.problems = problems
        self.model = model
        self.latency = latency
        self.rng = random.Random(seed)
        self.rho = rho
        self.max_stale = max_stale
        self.event_triggered = event_triggered
        self.eps_comm = eps_comm
        self.eps_dual = eps_dual
        self.heartbeat = heartbeat
        self.round_period = round_period
        self.stats = CommStats()
        self.N = model.N
        self._centre = lambda p, off: p - off[:, None]

    def _p(self, i: int, u: np.ndarray) -> np.ndarray:
        pr = self.problems[i]
        return self.model.positions(pr.agent.p0, pr.agent.v0, u)

    def run(self, z_init: np.ndarray, max_iter: int = 70,
            tol: float = 2e-3) -> Dict[str, object]:
        N = self.N
        n = len(self.problems)
        u_sol = [np.zeros(2 * N) for _ in range(n)]
        lam = [np.zeros((2, N)) for _ in range(n)]
        z = z_init.copy()
        z_hist: List[np.ndarray] = [z.copy()]
        c_hist = [self._centre(self._p(i, u_sol[i]), self.problems[i].agent.offset)
                  for i in range(n)]
        last_sent = [c.copy() for c in c_hist]
        last_bcast = z.copy()
        residual = float("inf")

        for k in range(max_iter):
            self.stats.rounds += 1
            for i, pr in enumerate(self.problems):
                delay = self.latency.sample(self.rng)
                stale_k = int(min(self.max_stale,
                                  max(0, round(delay / self.round_period))))
                if stale_k > 0:
                    self.stats.stale_rounds += 1
                z_used = z_hist[max(0, len(z_hist) - 1 - stale_k)]

                if self.event_triggered:
                    dual_res = float(np.linalg.norm(c_hist[i] - z))
                    change = float(np.linalg.norm(c_hist[i] - last_sent[i]))
                    upload = (change > self.eps_comm or dual_res > self.eps_dual
                              or k % self.heartbeat == 0)
                else:
                    upload = True
                if upload:
                    self.stats.messages += 1          # uplink
                    last_sent[i] = c_hist[i].copy()
                elif self.event_triggered:
                    # no fresh link: keep a more stale broadcast
                    z_used = z_hist[max(0, len(z_hist) - 1 - max(1, stale_k))]

                # local augmented FISTA
                u = u_sol[i].copy()
                y = u.copy()
                t = 1.0
                Lloc = pr.L + self.rho * float(np.linalg.norm(self.model.Pb, 2) ** 2) + 1e-6
                step = 1.0 / Lloc

                def grad_aug(uu: np.ndarray, _pr=pr, _i=i, _z=z_used):
                    p = self._p(_i, uu)
                    c = self._centre(p, _pr.agent.offset)
                    gc = self.rho * (c - _z + lam[_i])
                    return _pr.grad(uu) + self.model.Pb.T @ gc.reshape(-1)

                for _ in range(70):
                    g = grad_aug(y)
                    u_new = np.clip(y - step * g, -pr.a_cap, pr.a_cap)
                    t_new = 0.5 * (1.0 + math.sqrt(1.0 + 4.0 * t * t))
                    if np.dot(y - u_new, u_new - u) > 0:
                        t_new = 1.0
                        y = u_new.copy()
                    else:
                        y = u_new + ((t - 1.0) / t_new) * (u_new - u)
                    u, t = u_new, t_new
                u_sol[i] = u
                c_hist[i] = self._centre(self._p(i, u), pr.agent.offset)

            # global consensus broadcast
            z_new = np.mean([c_hist[i] + lam[i] for i in range(n)], axis=0)
            changed = float(np.linalg.norm(z_new - last_bcast))
            if self.event_triggered:
                broadcast = (changed > self.eps_comm or k % self.heartbeat == 0)
            else:
                broadcast = True
            if broadcast:
                self.stats.messages += 1              # downlink
                self.stats.watermarks += 1
                last_bcast = z_new.copy()
                z = z_new
            for i in range(n):
                lam[i] = lam[i] + (c_hist[i] - z)
            z_hist.append(z.copy())
            if len(z_hist) > 16:
                z_hist.pop(0)

            residual = float(np.mean([np.linalg.norm(c_hist[i] - z) for i in range(n)]))
            if residual < tol and k > 8:
                break

        finals = []
        for i, pr in enumerate(self.problems):
            p = self._p(i, u_sol[i])
            v = self.model.velocities(pr.agent.v0, u_sol[i])
            finals.append({
                "name": pr.agent.name, "p": p, "v": v, "u": u_sol[i],
                "goal_err": float(np.linalg.norm(p[:, -1] - pr.agent.goal)),
                "peak_vel": float(np.max(np.linalg.norm(v, axis=0))),
                "peak_acc": float(np.max(np.abs(u_sol[i]))),
                "cost": pr.cost(u_sol[i]),
                "implied_centre": self._centre(p, pr.agent.offset),
            })
        ce_vec = np.linalg.norm(finals[0]["implied_centre"] - finals[1]["implied_centre"], axis=0)
        return {
            "final": finals,
            "coupling_err_mean": float(ce_vec.mean()),
            "coupling_err_max": float(ce_vec.max()),
            "residual": residual,
            "iters": self.stats.rounds,
            "stats": self.stats,
        }


# ============================================================================
# 5. Scenario and evaluation
# ============================================================================

@dataclass
class Scenario:
    model: DoubleIntegrator2D = field(default_factory=lambda: DoubleIntegrator2D(N=26, dt=0.1))
    start_centre: np.ndarray = field(default_factory=lambda: np.array([0.0, 0.0]))
    goal_centre: np.ndarray = field(default_factory=lambda: np.array([1.0, 1.0]))
    half_span: float = 0.40
    wall_window: Tuple[float, float] = (0.5, 1.7)
    wall_bound: float = 0.0           # physical wall: left arm x <= 0 during window

    def agents(self) -> List[AgentSpec]:
        d = np.array([self.half_span, 0.0])
        return [
            AgentSpec("left_arm", self.start_centre - d, np.zeros(2),
                      self.goal_centre - d, -d,
                      wall_window=self.wall_window, wall_coord=0,
                      wall_sign=1.0, wall_bound=self.wall_bound),
            AgentSpec("right_arm", self.start_centre + d, np.zeros(2),
                      self.goal_centre + d, +d),
        ]

    def z_init(self) -> np.ndarray:
        t = self.model.t_grid / (self.model.T + self.model.dt)
        return (self.start_centre[:, None] * (1 - t[None, :])
                + self.goal_centre[:, None] * t[None, :])


def build_problems(sc: Scenario, affect: Affect, latency_q: float,
                   inflate_margin: bool = True) -> List[LocalTrajectoryProblem]:
    u_pred = uncertainty_radius(latency_q)
    margin = 0.02 + affect.margin_boost + (0.20 * u_pred if inflate_margin else 0.0)
    return [LocalTrajectoryProblem(sc.model, ag, affect, margin) for ag in sc.agents()]


def run_non_cooperative(sc: Scenario, affect: Affect, latency_q: float) -> Dict[str, object]:
    probs = build_problems(sc, affect, latency_q)
    finals, msgs = [], 0
    for pr in probs:
        u = pr.solve()
        p = sc.model.positions(pr.agent.p0, pr.agent.v0, u)
        v = sc.model.velocities(pr.agent.v0, u)
        finals.append({
            "name": pr.agent.name, "p": p, "v": v, "u": u,
            "goal_err": float(np.linalg.norm(p[:, -1] - pr.agent.goal)),
            "peak_vel": float(np.max(np.linalg.norm(v, axis=0))),
            "peak_acc": float(np.max(np.abs(u))),
            "cost": pr.cost(u),
            "implied_centre": p - pr.agent.offset[:, None],
        })
        msgs += 1
    ce = np.linalg.norm(finals[0]["implied_centre"] - finals[1]["implied_centre"], axis=0)
    return {"final": finals, "coupling_err_mean": float(ce.mean()),
            "coupling_err_max": float(ce.max()), "residual": float(ce.mean()),
            "iters": 1, "stats": CommStats(messages=msgs, rounds=1)}


def wall_margin_stats(sc: Scenario, res: Dict[str, object],
                      exec_shift: float = 0.0) -> Dict[str, float]:
    """Physical wall gap for constrained left arm; exec_shift models worst-case
    prediction error pushing the true wall toward the robot (execution mismatch)."""
    finals = res["final"]
    left = finals[0]
    p = left["p"]
    t = sc.model.t_grid
    mask = (t >= sc.wall_window[0] - 1e-9) & (t <= sc.wall_window[1] + 1e-9)
    x_vals = p[0, mask]
    # physical wall at x = wall_bound; execution mismatch at x = wall_bound - shift
    true_gap = float(np.min(sc.wall_bound - exec_shift - x_vals))
    margin_gap = float(np.min(sc.wall_bound - x_vals))
    return {"wall_gap": margin_gap, "true_gap": true_gap,
            "safety_violation": float(true_gap < 0.0)}


def evaluate_result(sc: Scenario, res: Dict[str, object], affect: Affect,
                    exec_shift: float = 0.0, tol_goal: float = 0.12,
                    tol_coup: float = 0.06) -> Dict[str, float]:
    finals = res["final"]
    success = all(f["goal_err"] <= tol_goal for f in finals) and \
        res["coupling_err_mean"] <= tol_coup
    ws = wall_margin_stats(sc, res, exec_shift)
    # margin slack: wall gap minus required margin (0.02 + margin_boost; inflating
    # latency margin is checked separately via safety_violation)
    out = {
        "success": float(success),
        "goal_err": float(np.mean([f["goal_err"] for f in finals])),
        "coupling_err": float(res["coupling_err_mean"]),
        "wall_gap": ws["wall_gap"],
        "true_gap": ws["true_gap"],
        "safety_violation": ws["safety_violation"],
        "peak_acc": float(max(f["peak_acc"] for f in finals)),
        "peak_vel": float(max(f["peak_vel"] for f in finals)),
        "cost": float(np.sum([f["cost"] for f in finals])),
        "messages": float(res["stats"].messages),
        "iters": float(res["iters"]),
    }
    return out


# ============================================================================
# 6. Experiments
# ============================================================================

def experiment_cooperative_vs_baselines() -> None:
    print("=" * 80)
    print("[E1] Dual-arm rigid transport: non-cooperative vs CCTO ADMM (LAN, calm)")
    print("=" * 80)
    sc, aff, lat = Scenario(), Affect("calm", 0.8), LATENCY_PROFILES["LAN"]
    nc = run_non_cooperative(sc, aff, lat.q95)
    m_nc = evaluate_result(sc, nc, aff, exec_shift=0.02)
    adm_p = CooperativeADMM(build_problems(sc, aff, lat.q95), sc.model, lat,
                            seed=1, event_triggered=False)
    m_p = evaluate_result(sc, adm_p.run(sc.z_init(), max_iter=70), aff, exec_shift=0.02)
    adm_e = CooperativeADMM(build_problems(sc, aff, lat.q95), sc.model, lat,
                            seed=1, event_triggered=True)
    m_e = evaluate_result(sc, adm_e.run(sc.z_init(), max_iter=70), aff, exec_shift=0.02)
    for label, m in [("B1 non-cooperative", m_nc),
                     ("B2 CCTO periodic", m_p),
                     ("B3 CCTO event-triggered", m_e)]:
        print(f"  {label:26s} success={m['success']:.0f} goal_err={m['goal_err']:.3f} "
              f"coupling={m['coupling_err']:.3f} wall_gap={m['wall_gap']:+.3f} "
              f"peak_a={m['peak_acc']:.2f} msgs={m['messages']:.0f} iters={m['iters']:.0f}")
    print(f"  -> B3 message reduction vs B2: "
          f"{100*(1 - m_e['messages']/max(m_p['messages'],1)):.1f}%")


def experiment_affect_coupling() -> None:
    print()
    print("=" * 80)
    print("[E2] Affect-trajectory coupling (LAN, event-triggered CCTO)")
    print("=" * 80)
    sc, lat = Scenario(), LATENCY_PROFILES["LAN"]
    for label in ["calm", "anxious", "excited", "fatigued"]:
        aff = Affect(label, 0.8)
        adm = CooperativeADMM(build_problems(sc, aff, lat.q95), sc.model, lat,
                              seed=2, event_triggered=True)
        m = evaluate_result(sc, adm.run(sc.z_init(), max_iter=70), aff, exec_shift=0.02)
        margin = build_problems(sc, aff, lat.q95)[0].margin
        print(f"  {label:9s} margin={margin:.3f} success={m['success']:.0f} "
              f"wall_gap={m['wall_gap']:+.3f} peak_v={m['peak_vel']:.2f} "
              f"peak_a={m['peak_acc']:.2f} cost={m['cost']:.2f} "
              f"coupling={m['coupling_err']:.3f}")


def experiment_latency_event_trigger() -> None:
    print()
    print("=" * 80)
    print("[E3] Latency x communication policy (calm)")
    print("=" * 80)
    sc, aff = Scenario(), Affect("calm", 0.8)
    for name in ["LAN", "WiFi", "Congested"]:
        lat = LATENCY_PROFILES[name]
        for ev in [False, True]:
            adm = CooperativeADMM(build_problems(sc, aff, lat.q95), sc.model, lat,
                                  seed=3, event_triggered=ev)
            res = adm.run(sc.z_init(), max_iter=70)
            m = evaluate_result(sc, res, aff, exec_shift=0.02)
            tag = "event" if ev else "periodic"
            print(f"  {name:9s} {tag:8s} success={m['success']:.0f} "
                  f"coupling={m['coupling_err']:.3f} residual={res['residual']:.3f} "
                  f"msgs={m['messages']:.0f} iters={m['iters']:.0f} "
                  f"stale={res['stats'].stale_rounds:.0f}")


def experiment_ablation() -> None:
    print()
    print("=" * 80)
    print("[E4] Ablation: latency-inflated margin under Congested execution mismatch")
    print("=" * 80)
    sc, aff, lat = Scenario(), Affect("calm", 0.8), LATENCY_PROFILES["Congested"]
    shift = 0.15   # calibrated worst-case prediction error under Congested
    for inflate in [False, True]:
        probs = build_problems(sc, aff, lat.q95, inflate_margin=inflate)
        adm = CooperativeADMM(probs, sc.model, lat, seed=4, event_triggered=True)
        res = adm.run(sc.z_init(), max_iter=70)
        m = evaluate_result(sc, res, aff, exec_shift=shift)
        tag = "margin+latency" if inflate else "no-latency-margin"
        print(f"  {tag:18s} req_margin={probs[0].margin:.3f} success={m['success']:.0f} "
              f"wall_gap={m['wall_gap']:+.3f} true_gap={m['true_gap']:+.3f} "
              f"safety_viol={m['safety_violation']:.0f} coupling={m['coupling_err']:.3f}")
    nc = run_non_cooperative(sc, aff, lat.q95)
    m_nc = evaluate_result(sc, nc, aff, exec_shift=shift)
    print(f"  {'non-cooperative':18s} req_margin=--    success={m_nc['success']:.0f} "
          f"wall_gap={m_nc['wall_gap']:+.3f} true_gap={m_nc['true_gap']:+.3f} "
          f"safety_viol={m_nc['safety_violation']:.0f} coupling={m_nc['coupling_err']:.3f}")


def main() -> None:
    experiment_cooperative_vs_baselines()
    experiment_affect_coupling()
    experiment_latency_event_trigger()
    experiment_ablation()


if __name__ == "__main__":
    main()
