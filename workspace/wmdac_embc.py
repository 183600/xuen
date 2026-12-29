#!/usr/bin/env python3
"""WM-DAO-EMBC: World-Model Predictive Dynamic-Avoidance Embodied Controller.

Round 4 artifact. Builds on LD-ROS-EMBC (event automaton + chunking + latency
watermark + FTO material selection). Adds:
  1. a timestamped latent world model with latency compensation;
  2. uncertainty-inflated robust CBF safety for dynamic obstacles;
  3. uncertainty-aware adaptive chunk horizon;
  4. event-triggered replanning (innovation / safety / new track);
  5. world-model-conditioned material selection (wheel vs. leg).

Pure standard-library implementation (no NumPy dependency).
Run: python wmdac_embc.py
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

Vec = Tuple[float, float]


def vadd(a: Vec, b: Vec) -> Vec:
    return (a[0] + b[0], a[1] + b[1])


def vsub(a: Vec, b: Vec) -> Vec:
    return (a[0] - b[0], a[1] - b[1])


def vmul(a: Vec, s: float) -> Vec:
    return (a[0] * s, a[1] * s)


def vnorm(a: Vec) -> float:
    return math.hypot(a[0], a[1])


def vdot(a: Vec, b: Vec) -> float:
    return a[0] * b[0] + a[1] * b[1]


def dist(a: Vec, b: Vec) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def clip_norm(a: Vec, max_norm: float) -> Vec:
    n = vnorm(a)
    if n > max_norm and n > 1e-9:
        return vmul(a, max_norm / n)
    return a


# ----------------------------- materials -----------------------------

@dataclass(frozen=True)
class MaterialMode:
    name: str
    vmax: float
    amax: float
    energy: float          # e(m)
    switch_cost: float     # sigma(m, m') baseline
    risk_scale: float      # dynamic-avoidance difficulty multiplier


MATERIALS = {
    "wheel": MaterialMode("wheel", vmax=2.0, amax=2.5, energy=0.15,
                          switch_cost=0.08, risk_scale=1.15),
    "leg":   MaterialMode("leg",   vmax=1.5, amax=4.5, energy=0.55,
                          switch_cost=0.10, risk_scale=0.90),
}


@dataclass
class Affect:
    label: str = "calm"
    confidence: float = 0.8

    @property
    def margin_boost(self) -> float:
        return {"calm": 0.04, "anxious": 0.16, "excited": 0.08,
                "fatigued": 0.12}[self.label]

    @property
    def sigma_budget(self) -> float:
        return {"calm": 0.45, "anxious": 0.20, "excited": 0.30,
                "fatigued": 0.25}[self.label]

    @property
    def speed_cap(self) -> float:
        return {"calm": 1.0, "anxious": 0.60, "excited": 1.05,
                "fatigued": 0.75}[self.label]


# ----------------------------- world model -----------------------------

@dataclass
class Track:
    pid: str
    p: Vec                  # filtered position at track.t
    v: Vec                  # filtered velocity (m/s)
    t: float                # source timestamp of last update
    radius: float
    n: int = 1
    residual: float = 0.0
    innov_ema: float = 0.0


class LatentWorldModel:
    """Timestamped alpha-beta tracker + constant-velocity rollout.

    Latent obstacle state z_j = (p_j, v_j, r_j, sigma_j). Prediction at current
    time t and future horizon tau extrapolates from source-time estimate and
    inflates uncertainty with age = t - t_track + tau.
    """

    def __init__(self, alpha: float = 0.55, beta: float = 0.16,
                 sigma0: float = 0.02, sig_v: float = 0.12,
                 sig_a: float = 0.28):
        self.alpha, self.beta = alpha, beta
        self.sigma0, self.sig_v, self.sig_a = sigma0, sig_v, sig_a
        self.tracks: Dict[str, Track] = {}
        self.new_track_event = False
        self.last_innovation = 0.0

    def update(self, observations: List[Tuple[str, Vec, float]],
               t_obs: float) -> None:
        self.new_track_event = False
        max_res = 0.0
        for pid, z, rad in observations:
            tr = self.tracks.get(pid)
            if tr is None:
                self.tracks[pid] = Track(pid, z, (0.0, 0.0), t_obs, rad)
                self.new_track_event = True
                continue
            dt = t_obs - tr.t
            if dt > 1e-6:
                pred = vadd(tr.p, vmul(tr.v, dt))
                r = vsub(z, pred)
                rn = vnorm(r)
                tr.p = vadd(pred, vmul(r, self.alpha))
                tr.v = vadd(tr.v, vmul(r, self.beta / dt))
                tr.t = t_obs
                tr.n += 1
                tr.residual = rn
                tr.innov_ema = 0.7 * tr.innov_ema + 0.3 * rn
                max_res = max(max_res, rn)
            else:
                tr.p = z
                tr.t = t_obs
        self.last_innovation = max_res

    def predict(self, t_now: float, tau: float,
                compensate: bool = True
                ) -> List[Tuple[str, Vec, float, float]]:
        """Return (pid, p_pred, sigma, radius) at time t_now + tau."""
        out = []
        for tr in self.tracks.values():
            age = max(0.0, t_now - tr.t) if compensate else 0.0
            horizon = age + tau
            v_sigma = self.sig_v if tr.n >= 3 else 0.45
            sigma = (self.sigma0 + v_sigma * horizon
                     + 0.5 * self.sig_a * horizon * horizon)
            p_now = vadd(tr.p, vmul(tr.v, age))
            p_pred = vadd(p_now, vmul(tr.v, tau))
            out.append((tr.pid, p_pred, sigma, tr.radius))
        return out

    def observability(self, t_now: float, compensate: bool = True) -> float:
        if not self.tracks:
            return 0.0
        ages = [max(0.0, t_now - tr.t) if compensate else 0.0
                for tr in self.tracks.values()]
        return float(min(1.0, sum(ages) / len(ages) / 0.5))

    def max_innovation(self) -> float:
        return max((tr.innov_ema for tr in self.tracks.values()), default=0.0)


# ----------------------------- simulation -----------------------------

@dataclass
class Obstacle:
    pid: str
    x: float
    vy: float
    t_cross: float
    radius: float

    def position(self, t: float) -> Vec:
        return (self.x, self.vy * (t - self.t_cross))

    def active(self, t: float) -> bool:
        return abs(self.vy * (t - self.t_cross)) <= 4.5


def make_scene(seed: int) -> Tuple[List[Obstacle], Vec]:
    rng = random.Random(seed)
    xs = [2.8, 4.8, 6.7, 8.4]
    windows = [(0.8, 3.2), (2.0, 4.8), (3.2, 6.3), (4.6, 8.0)]
    obs = []
    for i, (x, (a, b)) in enumerate(zip(xs, windows)):
        vy = (1.0 if i % 2 == 0 else -1.0) * rng.uniform(0.9, 1.5)
        tc = rng.uniform(a, b)
        rad = rng.uniform(0.38, 0.55)
        obs.append(Obstacle(f"o{i}", x + rng.uniform(-0.25, 0.25),
                            vy, tc, rad))
    return obs, (10.0, 0.0)


# ----------------------------- controller -----------------------------

@dataclass
class ControllerConfig:
    use_world_model: bool = True
    inflate_uncertainty: bool = True
    adaptive_horizon: bool = True
    event_triggered: bool = True
    latency_compensation: bool = True
    fixed_horizon: float = 0.50
    h_min: float = 0.15
    h_max: float = 1.00
    k_sigma: float = 1.25
    innovation_thresh: float = 0.055
    alpha: float = 0.40
    beta: float = 0.50
    use_material_adaptation: bool = True
    replan_cost: float = 0.012


class WMDAController:
    def __init__(self, cfg: ControllerConfig, affect: Affect,
                 goal: Vec, dt: float = 0.05):
        self.cfg = cfg
        self.affect = affect
        self.goal = goal
        self.dt = dt
        self.wm = LatentWorldModel()
        self.material = MATERIALS["wheel"]
        self.v_chunk: Vec = (0.0, 0.0)
        self.chunk_timer = 0.0
        self.chunk_horizon = 0.0
        self.replans = 0
        self.material_switches = 0
        self.last_event = "init"

    # ---------- safety evaluation ----------
    def _predicts(self, t_now: float, horizon: float) -> List[List[Tuple[str, Vec, float, float]]]:
        """Precompute obstacle predictions at each future time step."""
        if not self.cfg.use_world_model:
            # Reactive baseline: last observed positions treated as current,
            # no velocity prediction and no uncertainty inflation.
            static = [(tr.pid, tr.p, 0.0, tr.radius) for tr in self.wm.tracks.values()]
            n = max(1, int(round(horizon / self.dt)))
            return [static for _ in range(n + 1)]
        n = max(1, int(round(horizon / self.dt)))
        comp = self.cfg.latency_compensation
        return [self.wm.predict(t_now, min(horizon, k * self.dt), comp)
                for k in range(n + 1)]

    def min_margin(self, p: Vec, v: Vec, mat: MaterialMode,
                   preds: List[List[Tuple[str, Vec, float, float]]]) -> float:
        r_robot = 0.28
        margin = 10.0
        pad = self.affect.margin_boost + 0.03
        for k, cur in enumerate(preds):
            tau = k * self.dt
            rp = vadd(p, vmul(v, tau))
            for _, po, sig, ra in cur:
                sig_eff = sig if self.cfg.inflate_uncertainty else 0.0
                h = (dist(rp, po) - (r_robot + ra)
                     - self.cfg.k_sigma * mat.risk_scale * sig_eff - pad)
                margin = min(margin, h)
        return margin

    def _sample_candidates(self, v: Vec, mat: MaterialMode,
                           goal_dir: Vec) -> List[Vec]:
        cands: List[Vec] = [(0.0, 0.0), vmul(v, 0.5)]
        # feasible next velocities from acceleration directions
        for i in range(16):
            ang = 2.0 * math.pi * i / 16.0
            d = (math.cos(ang), math.sin(ang))
            for scale in (0.35, 0.70, 1.0):
                dv = vmul(d, mat.amax * self.dt * scale * 3.0)
                nv = clip_norm(vadd(v, dv), mat.vmax)
                cands.append(nv)
        # explicit goal-directed candidates
        for spd in (0.3, 0.6, 1.0):
            cands.append(vmul(goal_dir, mat.vmax * spd * self.affect.speed_cap))
        return cands

    def _sigma(self, t_now: float, tau: float) -> float:
        if not self.cfg.use_world_model:
            return 0.0
        preds = self.wm.predict(t_now, tau, self.cfg.latency_compensation)
        return max((s for _, _, s, _ in preds), default=0.0)

    def _choose_horizon(self, t_now: float, mat: MaterialMode) -> float:
        if not self.cfg.adaptive_horizon:
            return self.cfg.fixed_horizon
        latency = self.wm.observability(t_now, self.cfg.latency_compensation) * 0.3
        h_lat = math.sqrt(self.cfg.alpha * (1.0 + latency) / self.cfg.beta)
        budget = self.affect.sigma_budget
        lo, hi = self.cfg.h_min, self.cfg.h_max
        if self._sigma(t_now, lo) > budget:
            h_unc = self.cfg.h_min
        elif self._sigma(t_now, hi) <= budget:
            h_unc = hi
        else:
            for _ in range(20):
                mid = 0.5 * (lo + hi)
                if self._sigma(t_now, mid) <= budget:
                    lo = mid
                else:
                    hi = mid
            h_unc = lo
        return max(self.cfg.h_min, min(self.cfg.h_max, min(h_lat, h_unc)))

    def _replan(self, p: Vec, v: Vec, t_now: float) -> None:
        self.replans += 1
        goal_vec = vsub(self.goal, p)
        dist_goal = max(vnorm(goal_vec), 1e-6)
        goal_dir = vmul(goal_vec, 1.0 / dist_goal)

        mode_names = ["wheel", "leg"] if self.cfg.use_material_adaptation \
            else [self.material.name]
        best = None
        for mname in mode_names:
            mat = MATERIALS[mname]
            H = self._choose_horizon(t_now, mat)
            preds = self._predicts(t_now, H)
            for nv in self._sample_candidates(v, mat, goal_dir):
                spd = vnorm(nv)
                if spd > 0:
                    nv = vmul(nv, min(1.0, mat.vmax / spd))
                    nv = vmul(nv, self.affect.speed_cap)
                margin = self.min_margin(p, nv, mat, preds)
                progress = vdot(nv, goal_dir)
                cross = abs(goal_dir[0] * nv[1] - goal_dir[1] * nv[0])
                score = progress - 0.15 * cross
                if margin < 0.0:
                    score = -10.0 + margin * 5.0 + 0.05 * progress
                switch = 0.0 if mname == self.material.name else mat.switch_cost
                cost = -score + 0.12 * mat.energy * H + switch + self.cfg.replan_cost
                # lexicographic: safety feasibility dominates
                key = (margin >= 0.0, score, -cost)
                if best is None or key > best[0]:
                    best = (key, mname, nv, H, margin, score)
        assert best is not None
        _, mname, nv, H, margin, score = best
        if mname != self.material.name:
            self.material_switches += 1
        self.material = MATERIALS[mname]
        self.v_chunk = nv
        self.chunk_horizon = H
        self.chunk_timer = H
        self.last_event = "replan"

    # ---------- main step ----------
    def act(self, p: Vec, v: Vec, t_now: float,
            observations: List[Tuple[str, Vec, float]],
            t_obs: float) -> Tuple[Vec, str]:
        self.wm.update(observations, t_obs)

        need_replan = self.chunk_timer <= 0.0 or self.replans == 0
        if self.cfg.event_triggered and self.replans > 0:
            if self.cfg.use_world_model and self.wm.new_track_event:
                need_replan, self.last_event = True, "new_track"
            elif self.cfg.use_world_model and self.wm.max_innovation() > self.cfg.innovation_thresh:
                need_replan, self.last_event = True, "innovation"
            else:
                remaining = max(self.dt, self.chunk_horizon - self.chunk_timer)
                preds = self._predicts(t_now, remaining)
                guard = 0.03
                if self.min_margin(p, self.v_chunk, self.material, preds) < guard:
                    need_replan, self.last_event = True, "safety"

        if need_replan:
            self._replan(p, v, t_now)
        v_cmd = self.v_chunk
        self.chunk_timer -= self.dt
        return v_cmd, self.last_event


# ----------------------------- simulation runner -----------------------------

@dataclass
class EpisodeResult:
    success: bool
    collision: bool
    reached_goal: bool
    time_to_goal: float
    min_clearance: float
    replans: int
    material_switches: int
    energy: float


def simulate(seed: int, delay: float, cfg: ControllerConfig,
             affect: Affect, max_time: float = 30.0,
             noise: float = 0.008) -> EpisodeResult:
    dt = 0.05
    rng = random.Random(seed + 1000)
    obstacles, goal = make_scene(seed)
    p: Vec = (0.0, 0.0)
    v: Vec = (0.0, 0.0)
    ctrl = WMDAController(cfg, affect, goal, dt)
    r_robot = 0.28
    min_clear = 10.0
    collision = False
    reached = False
    energy = 0.0
    hist: List[Tuple[List[Tuple[str, Vec, float]], float]] = []

    n_steps = int(max_time / dt)
    for k in range(n_steps):
        t = k * dt
        obs_now: List[Tuple[str, Vec, float]] = []
        for o in obstacles:
            if o.active(t):
                z = o.position(t)
                z = (z[0] + rng.gauss(0, noise), z[1] + rng.gauss(0, noise))
                obs_now.append((o.pid, z, o.radius))
        hist.append((obs_now, t))
        idx = max(0, int(round((t - delay) / dt)))
        obs_del, t_obs = hist[min(idx, len(hist) - 1)]

        v_cmd, _ = ctrl.act(p, v, t, obs_del, t_obs)
        v = v_cmd
        p = vadd(p, vmul(v, dt))
        energy += ctrl.material.energy * vnorm(v) * dt

        for o in obstacles:
            if not o.active(t):
                continue
            d = dist(p, o.position(t)) - (r_robot + o.radius)
            min_clear = min(min_clear, d)
            if d < 0.0:
                collision = True
        if collision:
            break
        if dist(p, goal) < 0.35:
            reached = True
            break
    return EpisodeResult(
        success=reached and not collision, collision=collision,
        reached_goal=reached,
        time_to_goal=(k + 1) * dt if reached else max_time,
        min_clearance=min_clear, replans=ctrl.replans,
        material_switches=ctrl.material_switches, energy=energy)


# ----------------------------- benchmarks -----------------------------

CONFIGS = {
    "B1_reactive": ControllerConfig(
        use_world_model=False, inflate_uncertainty=False,
        adaptive_horizon=False, event_triggered=False,
        latency_compensation=False, fixed_horizon=0.30,
        use_material_adaptation=False, k_sigma=0.0),
    "B2_wm_fixed_no_event": ControllerConfig(
        use_world_model=True, inflate_uncertainty=True,
        adaptive_horizon=False, event_triggered=False,
        fixed_horizon=0.50, use_material_adaptation=False),
    "B3_wm_no_inflate": ControllerConfig(
        use_world_model=True, inflate_uncertainty=False,
        adaptive_horizon=True, event_triggered=True,
        use_material_adaptation=False, k_sigma=0.0),
    "B4_wm_dao_full": ControllerConfig(
        use_world_model=True, inflate_uncertainty=True,
        adaptive_horizon=True, event_triggered=True,
        use_material_adaptation=True),
}


def run_benchmark(seeds: List[int], delays: List[float],
                  affect: Affect = Affect("calm", 0.8)) -> None:
    print("=" * 78)
    print("WM-DAO-EMBC synthetic benchmark (corridor, crossing dynamic obstacles)")
    print("=" * 78)
    for delay in delays:
        print(f"\n--- communication latency = {delay * 1000:.0f} ms ---")
        print(f"{'policy':<24s} {'succ':>6s} {'coll':>6s} {'time':>6s} "
              f"{'clear':>7s} {'replans':>8s} {'switches':>9s} {'energy':>7s}")
        for name, cfg in CONFIGS.items():
            res = [simulate(s, delay, cfg, affect) for s in seeds]
            succ = sum(r.success for r in res) / len(res)
            coll = sum(r.collision for r in res) / len(res)
            time = sum(r.time_to_goal for r in res) / len(res)
            clear = sum(r.min_clearance for r in res) / len(res)
            repl = sum(r.replans for r in res) / len(res)
            sw = sum(r.material_switches for r in res) / len(res)
            en = sum(r.energy for r in res) / len(res)
            print(f"{name:<24s} {succ:6.2f} {coll:6.2f} {time:6.2f} "
                  f"{clear:7.3f} {repl:8.1f} {sw:9.2f} {en:7.2f}")

    seeds_check = list(range(12))
    full = [simulate(s, 0.20, CONFIGS["B4_wm_dao_full"], affect) for s in seeds_check]
    react = [simulate(s, 0.20, CONFIGS["B1_reactive"], affect) for s in seeds_check]
    assert sum(r.success for r in full) >= sum(r.success for r in react), \
        "full controller should not underperform reactive baseline"

    wm = LatentWorldModel()
    for t in [i * 0.05 for i in range(16)]:
        z = (3.0, -1.0 + 1.2 * t)
        wm.update([("o0", z, 0.45)], t)
    for label, a in [("calm", Affect("calm")), ("anxious", Affect("anxious"))]:
        ctrl = WMDAController(CONFIGS["B4_wm_dao_full"], a, (10.0, 0.0))
        ctrl.wm = wm
        h = ctrl._choose_horizon(0.8, MATERIALS["wheel"])
        print(f"  horizon({label}) = {h:.3f}s, sigma_budget={a.sigma_budget:.2f}")


if __name__ == "__main__":
    run_benchmark(list(range(20)), [0.0, 0.10, 0.20])
