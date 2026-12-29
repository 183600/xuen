from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any
import numpy as np


@dataclass
class Component:
    name: str
    h: float = 1.0                 # health index in [0,1]
    h_fail: float = 0.15
    wear_rate: float = 0.012       # true drift theta* per unit load-step
    noise: float = 0.004
    load: float = 1.0              # current load multiplier
    maintenance_steps: int = 3


class DegradationTracker:
    """Online Bayesian estimator of per-component wear drift and RUL.

    Model: delta_h_t = -theta * load_t + eps, eps ~ N(0, sigma^2).
    Prior theta ~ N(mu0, tau0^2); after n observations the posterior is
    closed-form (normal-normal conjugate).
    """
    def __init__(self, comp: Component, sigma: float = 0.004,
                 prior_mu: float = 0.010, prior_tau: float = 0.010):
        self.comp = comp
        self.sigma = sigma
        self.mu = prior_mu
        self.tau2 = prior_tau ** 2
        self.n = 0

    def update(self, observed_delta: float, load: float) -> None:
        y = -observed_delta / max(load, 1e-6)   # observed theta sample
        prec = 1.0 / (self.sigma ** 2)
        post_var = 1.0 / (1.0 / self.tau2 + self.n * prec)
        post_mean = post_var * (self.mu / self.tau2 + prec * self._sum_y) if False else None
        # recursive conjugate update
        old_prec = 1.0 / self.tau2
        new_prec = old_prec + prec
        self.mu = (old_prec * self.mu + prec * y) / new_prec
        self.tau2 = 1.0 / new_prec
        self.n += 1
        self.last_y = y

    def rul_mean(self) -> float:
        theta = max(self.mu, 1e-6)
        return max(0.0, (self.comp.h - self.comp.h_fail) / (theta * max(self.comp.load, 1e-6)))

    def rul_lower(self, z: float = 1.645) -> float:
        theta_hi = max(self.mu + z * np.sqrt(self.tau2), 1e-6)
        return max(0.0, (self.comp.h - self.comp.h_fail) / (theta_hi * max(self.comp.load, 1e-6)))


class OnlineLearner:
    """Online recursive least squares with optional forgetting for chunk policy.

    Tracks a slowly drifting linear reward/affect mapping y = w_t^T x + noise,
    updating per chunk so the controller follows degradation-induced drift.
    """
    def __init__(self, dim: int = 4, forget: float = 0.92, ridge: float = 1e-3):
        self.dim = dim
        self.forget = forget
        self.ridge = ridge
        self.P = np.eye(dim) / 0.1
        self.w = np.zeros(dim)

    def update(self, x: np.ndarray, y: float) -> None:
        x = x.reshape(-1)
        Px = self.P @ x
        denom = self.forget + x @ Px
        k = Px / denom
        err = y - self.w @ x
        self.w = self.w + k * err
        self.P = (self.P - np.outer(k, Px)) / self.forget
        self.P = 0.5 * (self.P + self.P.T) + self.ridge * np.eye(self.dim)

    def predict(self, x: np.ndarray) -> float:
        return float(self.w @ x.reshape(-1))


@dataclass
class MaintenanceDecision:
    action: str          # CONTINUE / DERATE / MAINTAIN / HOLD
    derate: float = 1.0
    reason: str = ""
    rul_lower: float = float("inf")


class PredictiveMaintenancePlanner:
    """RUL-quantile + latency-aware maintenance scheduler coupling with chunks."""
    def __init__(self, tracker: DegradationTracker,
                 remaining_task_steps: int,
                 latency_est: float = 0.05,
                 deadline_slack: float = 0.70,
                 rul_safety: float = 1.5):
        self.tracker = tracker
        self.remaining_task_steps = remaining_task_steps
        self.latency_est = latency_est
        self.deadline_slack = deadline_slack
        self.rul_safety = rul_safety

    def maintain_window_feasible(self, maintain_time: float) -> bool:
        # maintenance round-trip must fit current chunk deadline slack
        return (self.latency_est + maintain_time) <= self.deadline_slack

    def decide(self, chunk_horizon: float, risk: float = 0.0) -> MaintenanceDecision:
        rul = self.tracker.rul_lower()
        # lead time in steps = time to execute maintenance + latency round-trip
        lat_steps = self.latency_est / max(chunk_horizon, 1e-6)
        lead = (self.tracker.comp.maintenance_steps
                + lat_steps) * (1.0 + 0.3 * risk)
        need_maint = rul < max(lead, self.rul_safety)
        if need_maint:
            if self.maintain_window_feasible(self.tracker.comp.maintenance_steps * chunk_horizon):
                return MaintenanceDecision("MAINTAIN", 0.0, "rul<lead_time", rul)
            # cannot stop within deadline -> derate to stretch remaining life
            derate = max(0.4, min(1.0, rul / max(lead, 1e-6)))
            return MaintenanceDecision("DERATE", derate, "maint_infeasible_derate", rul)
        # proactive gentle derating when health margin thin
        health_margin = self.tracker.comp.h - self.tracker.comp.h_fail
        derate = float(np.clip(0.6 + 0.4 * health_margin / 0.85, 0.4, 1.0))
        return MaintenanceDecision("CONTINUE", derate, "healthy", rul)


class OLPMScheduler:
    """Integrates online learning, predictive maintenance and adaptive chunking."""
    def __init__(self, comp: Component, remaining_steps: int = 30,
                 latency: float = 0.05, forget: float = 0.92):
        self.comp = comp
        self.tracker = DegradationTracker(comp)
        self.learner = OnlineLearner(dim=4, forget=forget)
        self.planner = PredictiveMaintenancePlanner(self.tracker, remaining_steps, latency)
        self.remaining_steps = remaining_steps

    def adaptive_horizon(self, L: float, alpha: float = 0.5, beta: float = 2.0,
                         H_min: float = 0.10, H_max: float = 0.50,
                         speed_cap: float = 1.0) -> float:
        h_star = np.sqrt(alpha * (1.0 + L) / beta)
        return float(np.clip(h_star, H_min, H_max * speed_cap))

    def step(self, x_feat: np.ndarray, load: float, latency: float) -> Dict[str, Any]:
        self.comp.load = load
        h = self.adaptive_horizon(latency)
        dec = self.planner.decide(h)
        speed_cap = dec.derate if dec.action != "MAINTAIN" else 0.0
        if dec.action == "MAINTAIN":
            self.comp.h = 1.0
            self.tracker.mu = max(self.tracker.mu * 0.8, 1e-3)
            self.tracker.tau2 *= 0.5
            obs_delta = 0.0
        else:
            eff_load = load * speed_cap
            obs_delta = -(self.comp.wear_rate * eff_load) + \
                        np.random.normal(0.0, self.comp.noise)
            self.comp.h = float(np.clip(self.comp.h + obs_delta, 0.0, 1.0))
            self.tracker.update(obs_delta, max(eff_load, 1e-6))
        y = 0.5 * speed_cap - 0.2 * (self.comp.h)
        pred = self.learner.predict(x_feat)
        err = float((y - pred) ** 2)
        self.learner.update(x_feat, y)
        self.remaining_steps = max(0, self.remaining_steps - 1)
        self.planner.remaining_task_steps = self.remaining_steps
        failed = self.comp.h <= self.comp.h_fail
        return {
            "h": round(self.comp.h, 4),
            "rul_lower": round(dec.rul_lower, 2),
            "action": dec.action,
            "h_chunk": round(h, 3),
            "online_mse": round(err, 4),
            "failed": failed,
        }


def simulate_drift_online_learning(forget_adaptive: float, forget_static: float = 1.0,
                                   steps: int = 400, seed: int = 0) -> Tuple[float, float]:
    rng = np.random.default_rng(seed)
    x = np.ones(4); x[1:] = rng.normal(0, 1, 3)
    base = np.array([0.5, -0.2, 0.3, 0.1])
    ad = OnlineLearner(dim=4, forget=forget_adaptive)
    st = OnlineLearner(dim=4, forget=forget_static if forget_static < 1 else 0.999999)
    ad.P = np.eye(4) / 0.1
    st.P = np.eye(4) / 0.1
    e_ad = e_st = 0.0
    for t in range(steps):
        drift = 0.3 * np.sin(2 * np.pi * t / 120.0)   # non-stationary drift
        w_true = base + drift * np.array([1.0, -0.5, 0.8, -0.2])
        xt = rng.normal(0, 1, 4)
        y = float(w_true @ xt + rng.normal(0, 0.05))
        e_ad += (ad.predict(xt) - y) ** 2
        e_st += (st.predict(xt) - y) ** 2
        ad.update(xt, y)
        st.update(xt, y)
    return e_ad / steps, e_st / steps


def simulate_maintenance(policy: str, episodes: int = 60, steps: int = 40,
                         latency: float = 0.05, seed: int = 1) -> Dict[str, float]:
    rng = np.random.default_rng(seed)
    fails = maint = downtime = failed_episodes = 0
    for ep in range(episodes):
        comp = Component("joint_1", h=1.0, wear_rate=0.050,
                         noise=0.004, maintenance_steps=3)
        tracker = DegradationTracker(comp, sigma=0.004,
                                     prior_mu=0.040, prior_tau=0.020)
        planner = PredictiveMaintenancePlanner(tracker, remaining_task_steps=steps,
                                               latency_est=latency)
        t = 0
        failed = False
        ep_failed = False
        while t < steps:
            if policy == "fixed" and t > 0 and t % 12 == 0:
                maint += 1; downtime += 3; comp.h = 1.0; t += 3
                continue
            derate = 1.0
            if policy == "predictive":
                planner.remaining_task_steps = steps - t
                dec = planner.decide(0.2)
                if dec.action == "MAINTAIN":
                    maint += 1; downtime += 3; comp.h = 1.0; t += 3
                    continue
                derate = dec.derate
            # wear step
            obs = -(comp.wear_rate * derate) + rng.normal(0, comp.noise)
            comp.h = float(np.clip(comp.h + obs, 0.0, 1.0))
            tracker.update(obs, derate)
            if comp.h <= comp.h_fail:
                if policy == "reactive":
                    fails += 1; maint += 1; downtime += 3
                    if not ep_failed:
                        failed_episodes += 1; ep_failed = True
                    comp.h = 1.0; t += 3
                    continue
                failed = True
                break
            t += 1
        if failed:
            fails += 1
            if not ep_failed:
                failed_episodes += 1; ep_failed = True
    return {"policy": policy,
            "failures": fails / episodes,
            "maintenance": maint / episodes,
            "downtime": downtime / episodes,
            "success_rate": round(1.0 - failed_episodes / episodes, 2)}


if __name__ == "__main__":
    print("=" * 68)
    print("[Check 1] online learning under parameter drift")
    e_ad, e_st = simulate_drift_online_learning(forget_adaptive=0.90)
    print(f"  adaptive(forget=0.90) mse={e_ad:.4f}  static mse={e_st:.4f}")

    print("=" * 68)
    print("[Check 2] RUL tracker vs true degradation (1000 single steps)")
    rng = np.random.default_rng(0)
    comp = Component("joint_1", h=1.0, wear_rate=0.012, noise=0.002)
    tr = DegradationTracker(comp, sigma=0.002, prior_mu=0.006, prior_tau=0.006)
    for _ in range(30):
        d = -0.012 + rng.normal(0, 0.002)
        comp.h = max(0.0, comp.h + d)
        tr.update(d, 1.0)
    true_rul = (comp.h - comp.h_fail) / 0.012
    print(f"  h={comp.h:.3f} est_rul={tr.rul_mean():.2f} true_rul={true_rul:.2f} "
          f"lower={tr.rul_lower():.2f} theta_hat={tr.mu:.4f}")

    print("=" * 68)
    print("[Check 3] predictive maintenance vs reactive / fixed")
    for pol in ("reactive", "fixed", "predictive"):
        r = simulate_maintenance(pol)
        print(f"  {pol:10s} success={r['success_rate']:.2f} "
              f"fails/ep={r['failures']:.2f} maint/ep={r['maintenance']:.2f} "
              f"downtime={r['downtime']:.1f}")

    print("=" * 68)
    print("[Check 4] latency-aware maintenance feasibility")
    for lat in (0.02, 0.20, 0.80):
        comp = Component("joint_1", h=0.30, wear_rate=0.05, noise=0.0)
        sched = OLPMScheduler(comp, remaining_steps=30, latency=lat)
        sched.tracker.mu = 0.05
        sched.tracker.tau2 = 1e-4
        dec = sched.planner.decide(0.2)
        print(f"  L={lat:.2f}s -> action={dec.action:9s} derate={dec.derate:.2f} "
              f"h_chunk={sched.adaptive_horizon(lat):.3f}")
    print("=" * 68)
