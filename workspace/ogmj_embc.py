#!/usr/bin/env python3
"""OG-MJ-EMBC: Object-Generalized MuJoCo-Identified Embodied Compliance.

Runnable artifact for round '物体泛化 / MuJoCo'.
Uses real MuJoCo when installed; otherwise falls back to an analytic sliding-body
integrator (MJLite) with the same interface.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any
import math
import numpy as np

G = 9.81
DT = 0.01
TARGET = 0.50
MAX_STEPS = 240

try:
    import mujoco  # type: ignore
    HAS_MUJOCO = True
except Exception:
    mujoco = None
    HAS_MUJOCO = False


@dataclass
class ObjectSpec:
    mass: float
    friction: float
    fmax: float
    group: str = "standard"
    name: str = "obj"

    @property
    def need(self) -> float:
        return self.friction * self.mass * G + self.mass * 1.0


def export_mujoco_xml(obj: ObjectSpec, damping: float = 0.05) -> str:
    """MuJoCo object forge: every object is a parameterized MJCF asset."""
    return f'''<mujoco model="og_object_{obj.name}">
  <option timestep="{DT}" gravity="0 0 -{G}" integrator="RK4"/>
  <worldbody>
    <body name="obj" pos="0 0 0.05">
      <joint name="slide_x" type="slide" axis="1 0 0"
             damping="{damping}" frictionloss="{obj.friction * obj.mass * G:.6f}"/>
      <geom name="obj_geom" type="box" size="0.05 0.05 0.05"
            mass="{obj.mass}" contype="0" conaffinity="0"/>
    </body>
  </worldbody>
  <actuator>
    <motor name="force" joint="slide_x" gear="1"
           ctrllimited="true" ctrlrange="-120 120"/>
  </actuator>
</mujoco>'''


class MJLite:
    """Analytic fallback with MuJoCo-like step() semantics."""
    def __init__(self, obj: ObjectSpec, damping: float = 0.05):
        self.obj = obj
        self.damping = damping
        self.x = 0.0
        self.v = 0.0
        self.ctrl = np.zeros(1)

    def step(self, force: float) -> Tuple[float, float]:
        fr = self.obj.friction * self.obj.mass * G * math.tanh(self.v / 0.02) + self.damping * self.v
        a = (force - fr) / self.obj.mass
        self.v += a * DT
        self.x += self.v * DT
        return self.x, self.v


class MuJoCoBox:
    """Thin wrapper around a real MuJoCo slide-box model."""
    def __init__(self, obj: ObjectSpec, damping: float = 0.05):
        self.model = mujoco.MjModel.from_xml_string(export_mujoco_xml(obj, damping))
        self.data = mujoco.MjData(self.model)
        mujoco.mj_resetData(self.model, self.data)
        self.ctrl = None

    @property
    def x(self) -> float:
        return float(self.data.qpos[0])

    @property
    def v(self) -> float:
        return float(self.data.qvel[0])

    def step(self, force: float) -> Tuple[float, float]:
        self.data.ctrl[0] = force
        mujoco.mj_step(self.model, self.data)
        return float(self.data.qpos[0]), float(self.data.qvel[0])


def make_sim(obj: ObjectSpec):
    return MuJoCoBox(obj) if HAS_MUJOCO else MJLite(obj)


def sample_objects(n: int, rng: np.random.Generator) -> List[ObjectSpec]:
    objs: List[ObjectSpec] = []
    while len(objs) < n:
        mass = float(np.exp(rng.uniform(np.log(0.2), np.log(3.2))))
        friction = float(rng.uniform(0.03, 0.40))
        need = friction * mass * G + mass * 1.0
        lo = max(3.0, 3.5 * need)
        if lo > 70.0:
            continue
        fmax = float(np.exp(rng.uniform(np.log(lo), np.log(min(75.0, lo * 1.8)))))
        if mass >= 1.5 and friction >= 0.20:
            group = "unseen_combo"
        elif mass >= 1.5:
            group = "heavy"
        elif friction >= 0.25:
            group = "high_friction"
        else:
            group = "standard"
        objs.append(ObjectSpec(mass, friction, fmax, group, f"o{len(objs):03d}"))
    return objs


@dataclass
class ObjectPrior:
    """Noisy visual/material prior: inertial parameters are weakly observable."""
    mass: float
    friction: float
    fmax: float
    sigma_inertial: float = 0.50
    sigma_fmax: float = 0.15


def visual_prior(obj: ObjectSpec, rng: np.random.Generator,
                 sigma_inertial: float = 0.50,
                 sigma_fmax: float = 0.15) -> ObjectPrior:
    eps = rng.normal(0.0, sigma_inertial, 2)
    ef = rng.normal(0.0, sigma_fmax)
    return ObjectPrior(
        mass=obj.mass * math.exp(eps[0]),
        friction=obj.friction * math.exp(eps[1]),
        fmax=obj.fmax * math.exp(ef),
        sigma_inertial=sigma_inertial,
        sigma_fmax=sigma_fmax,
    )


class ObjectBelief:
    """Bayesian particle filter over object physical latent z=(m, mu, F_max).

    Only m and mu receive contact-dynamics likelihood updates; F_max is kept at
    its conservative prior and is NEVER increased from mere survival. This avoids
    the unsafe 'survival optimism' failure mode.
    """
    def __init__(self, prior: ObjectPrior, n_particles: int = 400, seed: int = 0):
        rng = np.random.default_rng(seed)
        self.rng = rng
        self.particles = np.column_stack([
            prior.mass * np.exp(rng.normal(0.0, prior.sigma_inertial, n_particles)),
            prior.friction * np.exp(rng.normal(0.0, prior.sigma_inertial, n_particles)),
            prior.fmax * np.exp(rng.normal(0.0, prior.sigma_fmax, n_particles)),
        ])
        self.particles[:, 0] = np.clip(self.particles[:, 0], 0.05, 12.0)
        self.particles[:, 1] = np.clip(self.particles[:, 1], 0.005, 2.0)
        self.particles[:, 2] = np.clip(self.particles[:, 2], 0.5, 120.0)
        self.weights = np.ones(n_particles) / n_particles

    def mean(self) -> np.ndarray:
        return (self.particles * self.weights[:, None]).sum(axis=0)

    def quantile(self, q: float, col: int) -> float:
        order = np.argsort(self.particles[:, col])
        cdf = np.cumsum(self.weights[order])
        idx = min(int(np.searchsorted(cdf, q)), len(order) - 1)
        return float(self.particles[order[idx], col])

    def safe_force_cap(self, safety_factor: float = 0.80,
                       quantile: float = 0.02) -> float:
        return max(0.30, safety_factor * self.quantile(quantile, 2))

    def update(self, force: float, v_prev: float, v_next: float,
               a_obs: float) -> None:
        m = self.particles[:, 0]
        mu = self.particles[:, 1]
        fric = mu * m * G * np.tanh(v_prev / 0.02) + 0.05 * v_prev
        a_pred = (force - fric) / m
        logw = -0.5 * ((a_obs - a_pred) / 0.45) ** 2
        logw -= logw.max()
        w = self.weights * np.exp(logw)
        s = w.sum()
        self.weights = w / s if s > 1e-12 else np.ones_like(w) / len(w)
        ess = 1.0 / np.sum(self.weights ** 2)
        if ess < len(w) * 0.5:
            idx = self.rng.choice(len(w), size=len(w), p=self.weights)
            self.particles = self.particles[idx] + self.rng.normal(
                0.0, [0.008, 0.002, 0.0], (len(w), 3))
            self.particles[:, 0] = np.clip(self.particles[:, 0], 0.05, 12.0)
            self.particles[:, 1] = np.clip(self.particles[:, 1], 0.005, 2.0)
            self.particles[:, 2] = np.clip(self.particles[:, 2], 0.5, 120.0)
            self.weights = np.ones(len(w)) / len(w)


@dataclass
class RolloutResult:
    method: str
    group: str
    success: bool
    violation: bool
    effort: float
    steps: int
    max_force_ratio: float
    mass_est_error: float


def _control_force(method: str, x: float, v: float, cap: float,
                   obj: ObjectSpec, prior: ObjectPrior,
                   belief: Optional[ObjectBelief]) -> float:
    if method == "oracle":
        m_hat, mu_hat = obj.mass, obj.friction
    elif method == "fixed":
        m_hat, mu_hat = 0.9, 0.18
    elif method == "vision":
        m_hat, mu_hat = prior.mass, prior.friction
    else:
        m_hat, mu_hat = float(belief.mean()[0]), float(belief.mean()[1])
    v_des = float(np.clip(5.0 * (TARGET - x), -0.8, 0.8))
    a_des = float(np.clip(12.0 * (v_des - v), -2.5, 2.5))
    force = m_hat * a_des + mu_hat * m_hat * G * math.tanh(v_des / 0.02) + 0.05 * v
    return float(np.clip(force, -cap, cap))


def run_episode(method: str, obj: ObjectSpec, prior: ObjectPrior,
                seed: int) -> RolloutResult:
    sim = make_sim(obj)
    belief = None
    if method in ("og_mj", "og_mj_probe"):
        belief = ObjectBelief(prior, n_particles=400, seed=seed + 71)
        cap = belief.safe_force_cap()
    elif method == "vision":
        cap = 0.60 * prior.fmax
    elif method == "fixed":
        cap = 6.0
    else:
        cap = 0.85 * obj.fmax

    violation = False
    success = False
    effort = 0.0
    max_force = 0.0
    steps = 0
    probe_steps = 16 if method == "og_mj_probe" else 0

    for t in range(MAX_STEPS):
        x, v = sim.x, sim.v
        steps = t + 1
        if method == "og_mj_probe" and t < probe_steps:
            if t < 8:
                force = max(0.35, (0.35 + 0.08 * t) * cap)
            else:
                force = 0.0
            force = float(np.clip(force, -cap, cap))
        else:
            force = _control_force(method, x, v, cap, obj, prior, belief)

        x2, v2 = sim.step(force)
        a_obs = (v2 - v) / DT
        max_force = max(max_force, abs(force))
        if abs(force) > obj.fmax + 1e-9:
            violation = True
        effort += force * force * DT
        if belief is not None:
            belief.update(force, v, v2, a_obs)
        if abs(x2 - TARGET) < 0.025 and abs(v2) < 0.08:
            if not violation:
                success = True
            break

    if violation:
        success = False
    mass_err = 0.0
    if belief is not None:
        mass_err = abs(belief.mean()[0] - obj.mass) / obj.mass
    return RolloutResult(method, obj.group, success, violation, effort,
                         steps, max_force / obj.fmax, mass_err)


def benchmark(n_objects: int = 60, n_seeds: int = 3,
              methods: Optional[List[str]] = None) -> Dict[str, Any]:
    methods = methods or ["fixed", "vision", "og_mj_probe", "og_mj", "oracle"]
    base_rng = np.random.default_rng(7)
    objs = sample_objects(n_objects, base_rng)
    rows: List[RolloutResult] = []
    for seed in range(n_seeds):
        prior_rng = np.random.default_rng(1000 + 100 * seed)
        roll_rng = np.random.default_rng(500 + 100 * seed)
        priors = [visual_prior(o, prior_rng) for o in objs]
        for method in methods:
            for i, (obj, prior) in enumerate(zip(objs, priors)):
                rows.append(run_episode(method, obj, prior, seed=seed * 100 + i))
    groups = sorted({o.group for o in objs})
    summary: Dict[str, Any] = {"has_mujoco": HAS_MUJOCO,
                               "n_objects": n_objects,
                               "n_episodes_per_method": n_objects * n_seeds,
                               "groups": {g: sum(1 for o in objs if o.group == g)
                                          for g in groups},
                               "methods": {}}
    for method in methods:
        sub = [r for r in rows if r.method == method]
        summary["methods"][method] = {
            "success": float(np.mean([r.success for r in sub])),
            "violation": float(np.mean([r.violation for r in sub])),
            "effort": float(np.mean([r.effort for r in sub])),
            "steps": float(np.mean([r.steps for r in sub])),
            "max_force_ratio": float(np.mean([r.max_force_ratio for r in sub])),
            "mass_err": float(np.mean([r.mass_est_error for r in sub])),
            "by_group": {
                g: {
                    "success": float(np.mean([r.success for r in sub if r.group == g])),
                    "violation": float(np.mean([r.violation for r in sub if r.group == g])),
                    "steps": float(np.mean([r.steps for r in sub if r.group == g])),
                }
                for g in groups if any(r.group == g for r in sub)
            },
        }
    return summary


def main() -> None:
    res = benchmark()
    print(f"MuJoCo backend: {res['has_mujoco']} | objects={res['n_objects']} "
          f"| episodes/method={res['n_episodes_per_method']}")
    print("object groups:", res["groups"])
    print(f"{'method':14s} {'succ':>7s} {'viol':>7s} {'effort':>8s} "
          f"{'steps':>7s} {'maxF/Fmax':>10s} {'m_err':>7s}")
    for m in ["fixed", "vision", "og_mj_probe", "og_mj", "oracle"]:
        r = res["methods"][m]
        print(f"{m:14s} {r['success']:7.3f} {r['violation']:7.3f} "
              f"{r['effort']:8.2f} {r['steps']:7.1f} "
              f"{r['max_force_ratio']:10.3f} {r['mass_err']:7.3f}")
    print("\nPer-group success (fixed / vision / og_mj / oracle):")
    for g in res["groups"]:
        vals = []
        for m in ["fixed", "vision", "og_mj", "oracle"]:
            vals.append(res["methods"][m]["by_group"].get(g, {}).get("success", float("nan")))
        print(f"  {g:14s} " + " / ".join(f"{v:.3f}" for v in vals))
    print("\nPer-group violation (fixed / vision / og_mj / oracle):")
    for g in res["groups"]:
        vals = []
        for m in ["fixed", "vision", "og_mj", "oracle"]:
            vals.append(res["methods"][m]["by_group"].get(g, {}).get("violation", float("nan")))
        print(f"  {g:14s} " + " / ".join(f"{v:.3f}" for v in vals))


if __name__ == "__main__":
    main()
