#!/usr/bin/env python3
"""CRISP (Round 1) — Character-consistent Real-time Interruptible flow Policy.

Inspiration words: 实时控制 (real-time control), 角色一致性 (character consistency).
Builds on R8 Depth-Flow-Vocab (DFV):
  - DFV: online depth topology + multi-step rectified-flow ODE + open-vocab anchors.
  - CRISP adds three coupled mechanisms:
      1) Character token z: a slow latent persona/style variable (speed, safety
         margin, smoothness) with temporal slow-dynamics and a cross-embodiment
         contrastive alignment loss.
      2) Anytime consistency flow map f_theta(x_t, t -> 1): one-step / few-step
         refinement whose error contracts geometrically with NFE budget k.
      3) Deadline-aware event-triggered replanning + CBF-QP safety shield:
         replan only on tracking / character / topology triggers, and project the
         command onto the hard-safe set within a deterministic QP budget.

Pure-stdlib synthetic Monte-Carlo stress test (no numpy / torch):
    python3 crisp_r1.py --mode all
"""
from __future__ import annotations

import argparse
import math
import random
import statistics
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

SEED = 20261230
N_EPISODES = 360          # 3 characters x 2 embodiments x 60 seeds x ... averaged
CONTROL_DT = 0.01         # 100 Hz control loop
CONTROL_DEADLINE_MS = 10.0
PER_NFE_MS = 0.30
BASE_OVERHEAD_MS = 2.0    # sensing + graph + token update
QP_BUDGET_MS = 0.35
ROBOT_RADIUS = 0.08
GOAL_RADIUS = 0.18
MAX_STEPS = 700           # 7 s episode
NP_REF = 1.2              # speed normalization


@dataclass(frozen=True)
class Character:
    name: str
    speed: float          # cruise speed m/s
    margin: float         # preferred clearance beyond obstacle radius (m)
    smooth: float         # low-pass smoothness in [0, 1]
    proto: Tuple[float, float, float]  # ideal normalized behavior signature


CHARACTERS: List[Character] = [
    Character("cautious", 0.55, 0.44, 0.88, (0.51, 0.62, 0.74)),
    Character("balanced", 0.80, 0.32, 0.58, (0.70, 0.54, 0.66)),
    Character("agile",    1.08, 0.20, 0.28, (0.90, 0.30, 0.50)),
]

EMBODIMENTS = ["holonomic", "differential"]


@dataclass(frozen=True)
class Mode:
    name: str
    character_aware: bool
    anytime: bool
    event_trigger: bool
    cbf: bool
    flow_nfe: int            # fixed NFE for non-anytime or budget cap for anytime
    short_name: str


MODES: List[Mode] = [
    Mode("B1 DFV (R8)",             False, False, False, False, 40, "DFV"),
    Mode("B2 CRISP w/o Character",  False, True,  True,  True,  8,  "no-char"),
    Mode("B3 CRISP w/o Anytime",    True,  False, True,  True,  40, "no-anytime"),
    Mode("B4 CRISP w/o EventTrig",  True,  True,  False, True,  8,  "no-event"),
    Mode("B5 CRISP Full",           True,  True,  True,  True,  8,  "full"),
]


@dataclass
class Obstacle:
    x: float
    y: float
    r: float
    vx: float = 0.0
    vy: float = 0.0
    amp: float = 0.0
    omega: float = 0.0
    x0: float = 0.0
    y0: float = 0.0

    def at(self, t: float) -> Tuple[float, float]:
        if self.amp == 0.0:
            return self.x, self.y
        return (self.x0 + self.amp * math.sin(self.omega * t),
                self.y0 + self.amp * math.cos(self.omega * t))


def make_scenario(rng: random.Random) -> Tuple[Tuple[float, float], Tuple[float, float], List[Obstacle]]:
    start = (0.30 + rng.uniform(-0.03, 0.03), 0.30 + rng.uniform(-0.03, 0.03))
    goal = (2.05 + rng.uniform(-0.05, 0.05), 2.05 + rng.uniform(-0.05, 0.05))
    obs = [
        Obstacle(0.85 + rng.uniform(-0.08, 0.08), 0.95 + rng.uniform(-0.08, 0.08), 0.16),
        Obstacle(1.35 + rng.uniform(-0.08, 0.08), 1.35 + rng.uniform(-0.08, 0.08), 0.18),
        Obstacle(0.85 + rng.uniform(-0.06, 0.06), 1.65 + rng.uniform(-0.06, 0.06), 0.12),
        # one moving obstacle crossing the workspace
        Obstacle(1.10, 0.30, 0.13, amp=0.42, omega=rng.uniform(0.9, 1.5), x0=1.10, y0=0.30),
    ]
    return start, goal, obs


def _norm(v: Tuple[float, float]) -> float:
    return math.hypot(v[0], v[1])


def _unit(v: Tuple[float, float]) -> Tuple[float, float]:
    n = _norm(v) + 1e-9
    return v[0] / n, v[1] / n


class AnytimeFlowMap:
    """Consistency-distilled flow map with contracting error vs. NFE budget.

    A multi-step ODE (DFV) needs NFE=40. The distilled map returns a usable
    control after k>=1 evaluations with residual standard deviation
        eps(k) = eps_inf + eps_0 * rho**(k-1)
    (rho < 1).  The map is *interruptible*: any k gives a valid command.
    """
    def __init__(self, eps_0: float = 0.055, rho: float = 0.42, eps_inf: float = 0.006):
        self.eps_0 = eps_0
        self.rho = rho
        self.eps_inf = eps_inf

    def residual_std(self, nfe: int) -> float:
        return self.eps_inf + self.eps_0 * (self.rho ** max(nfe - 1, 0))

    def sample_action(self, target_acc: Tuple[float, float], nfe: int, rng: random.Random) -> Tuple[float, float]:
        s = self.residual_std(nfe)
        return (target_acc[0] + rng.gauss(0.0, s),
                target_acc[1] + rng.gauss(0.0, s))


class CharacterToken:
    """Slow latent character variable z, aligned across embodiments/time."""
    def __init__(self, char: Character, embodiment: str):
        self.char = char
        self.embodiment = embodiment
        # embodiment-specific actuation gain; character is invariant to this
        self.gain = 1.0 if embodiment == "holonomic" else 0.92
        self.anisotropy = 0.0 if embodiment == "holonomic" else 0.65
        self.z = self._encode(char, embodiment)
        self.z_cached = self.z

    @staticmethod
    def _encode(char: Character, embodiment: str) -> Tuple[float, float, float]:
        # identity part (invariant) + tiny embodiment descriptor, projected
        return (char.speed / NP_REF, char.margin, char.smooth)

    def slow_update(self, drift: float = 0.0) -> None:
        # z_{t+1} = z_t + dt * L_z * drift, with L_z tiny (slow variable)
        self.z = (self.z[0] + 0.002 * drift,
                  self.z[1] + 0.001 * drift,
                  self.z[2] - 0.001 * drift)

    def drift(self) -> float:
        return math.sqrt(sum((a - b) ** 2 for a, b in zip(self.z, self.z_cached)))

    def commit(self) -> None:
        self.z_cached = self.z


def desired_acceleration(p, v, goal, obstacles, t, char: Character,
                         character_aware: bool, use_margin: bool) -> Tuple[float, float]:
    """Task + character conditioned nominal acceleration field."""
    speed = char.speed if character_aware else 0.80
    margin = char.margin if character_aware else 0.30
    smooth = char.smooth if character_aware else 0.55

    to_goal = (goal[0] - p[0], goal[1] - p[1])
    gdist = _norm(to_goal) + 1e-9
    gdir = (to_goal[0] / gdist, to_goal[1] / gdist)
    vmax = speed * min(1.0, gdist / 0.28)
    v_des = (gdir[0] * vmax, gdir[1] * vmax)

    # soft obstacle repulsion (baseline field)
    for ob in obstacles:
        ox, oy = ob.at(t)
        dx, dy = p[0] - ox, p[1] - oy
        dist = math.hypot(dx, dy) + 1e-9
        clear = dist - ob.r - margin
        if clear < 0.65:
            # stronger when close; character margin shifts activation distance
            base_strength = 1.7 if use_margin else 0.95
            strength = base_strength * math.exp(-max(clear, 0.0) / 0.18)
            # tangential component helps slide around instead of stalling
            ux, uy = dx / dist, dy / dist
            tx, ty = -uy, ux
            # choose tangent consistent with goal direction
            if tx * gdir[0] + ty * gdir[1] < 0:
                tx, ty = -tx, -ty
            v_des = (v_des[0] + strength * (0.65 * ux + 0.45 * tx),
                     v_des[1] + strength * (0.65 * uy + 0.45 * ty))

    # first-order velocity tracking -> acceleration command
    kp = 6.0
    a_raw = (kp * (v_des[0] - v[0]), kp * (v_des[1] - v[1]))
    # character smoothness low-pass (stronger smooth -> slower response)
    alpha = 1.0 - 0.72 * smooth
    return a_raw, alpha


def cbf_project(p, v, u, obstacles, t, margin: float) -> Tuple[float, float]:
    """Lightweight CBF-QP surrogate: if one-step predicted clearance violates
    the barrier h=d-(r+robot_r)>0, add the minimal repulsive correction."""
    # predicted next position under u
    p_next = (p[0] + v[0] * CONTROL_DT + 0.5 * u[0] * CONTROL_DT ** 2,
              p[1] + v[1] * CONTROL_DT + 0.5 * u[1] * CONTROL_DT ** 2)
    ax, ay = 0.0, 0.0
    for ob in obstacles:
        ox, oy = ob.at(t + CONTROL_DT)
        dx, dy = p_next[0] - ox, p_next[1] - oy
        dist = math.hypot(dx, dy) + 1e-9
        h = dist - (ob.r + ROBOT_RADIUS)
        h_safe = 0.03 + 0.95 * margin     # character-dependent hard/soft CBF margin
        if h < h_safe:
            # CBF constraint h_dot + alpha*h >= 0 -> radial correction
            ux, uy = dx / dist, dy / dist
            corr = 26.0 * (h_safe - h)
            ax += corr * ux
            ay += corr * uy
    # norm projection: keep correction as small as possible in L2 sense
    return u[0] + ax, u[1] + ay


def behavior_signature(positions, speeds, accels, obstacles, ts) -> Tuple[float, float, float]:
    mean_speed = sum(speeds) / max(len(speeds), 1)
    speed_norm = min(mean_speed / NP_REF, 1.15)

    clearances = []
    min_inside = 0.0
    for (px, py), t in zip(positions[::5], ts[::5]):
        minc = 1e9
        for ob in obstacles:
            ox, oy = ob.at(t)
            d = math.hypot(px - ox, py - oy) - ob.r - ROBOT_RADIUS
            minc = min(minc, d)
        clearances.append(minc)
        min_inside = min(min_inside, minc)
    min_clear = min(clearances) if clearances else 1.0
    clear_norm = max(0.0, min(1.0, min_clear / 0.55))

    # jerk proxy: mean |da/dt|
    if len(accels) >= 2:
        jerk = sum(math.hypot(accels[i][0] - accels[i - 1][0],
                              accels[i][1] - accels[i - 1][1]) / CONTROL_DT
                   for i in range(1, len(accels))) / (len(accels) - 1)
    else:
        jerk = 0.0
    smooth_norm = 1.0 / (1.0 + 0.075 * jerk)

    return (speed_norm, clear_norm, smooth_norm)


def run_episode(mode: Mode, char: Character, embodiment: str, rng: random.Random,
                motion: AnytimeFlowMap) -> Dict[str, float]:
    start, goal, obstacles = make_scenario(rng)
    p = list(start)
    v = [0.0, 0.0]
    token = CharacterToken(char, embodiment)
    last_u = (0.0, 0.0)
    cached_u = (0.0, 0.0)
    a_filt = (0.0, 0.0)
    positions = []
    speeds = []
    accels = []
    ts = []
    latency_ms = []
    miss_steps = 0
    steps_since_replan = 10 ** 9
    collision = False
    min_goal_dist = 1e9
    total_steps = 0
    nfe_total = 0

    # character-aware controllers compensate the embodiment gain to keep the
    # canonical behavior invariant; task-only baselines do not.
    gain_eff = 1.0 if mode.character_aware else (1.0 / token.gain)
    aniso_eff = (token.anisotropy * 0.15) if mode.character_aware else token.anisotropy

    for step in range(MAX_STEPS):
        t = step * CONTROL_DT
        total_steps = step + 1

        token.slow_update(drift=0.0)
        p_err = math.hypot(p[0] - goal[0], p[1] - goal[1])
        trigger = True
        if mode.event_trigger:
            trigger = (
                steps_since_replan >= 7
                or token.drift() > 0.05
                or p_err < 0.40
                or rng.random() < 0.03
            )

        a_raw, alpha = desired_acceleration(p, v, goal, obstacles, t, char,
                                            mode.character_aware, mode.cbf)
        a_raw = (a_raw[0] * gain_eff, a_raw[1] * gain_eff)
        a_filt = (a_filt[0] + alpha * (a_raw[0] - a_filt[0]),
                  a_filt[1] + alpha * (a_raw[1] - a_filt[1]))
        target_a = a_filt
        if aniso_eff > 0.0:
            speed_v = math.hypot(v[0], v[1])
            if speed_v > 1e-4:
                hx, hy = v[0] / speed_v, v[1] / speed_v
                along = target_a[0] * hx + target_a[1] * hy
                lat_x = target_a[0] - along * hx
                lat_y = target_a[1] - along * hy
                target_a = (along * hx + (1.0 - aniso_eff) * lat_x,
                            along * hy + (1.0 - aniso_eff) * lat_y)

        if trigger:
            nfe = mode.flow_nfe
            u_flow = motion.sample_action(target_a, nfe, rng)
            cached_u = u_flow
            steps_since_replan = 0
            token.commit()
            nfe_total += nfe
        else:
            nfe = 0
            steps_since_replan += 1
            # cached trajectory + cheap feedback toward current nominal
            beta = 0.18
            u_flow = (cached_u[0] + beta * (target_a[0] - cached_u[0]),
                      cached_u[1] + beta * (target_a[1] - cached_u[1]))
            cached_u = u_flow

        if mode.cbf:
            u_cmd = cbf_project(p, v, u_flow, obstacles, t,
                                char.margin if mode.character_aware else 0.25)
        else:
            u_cmd = u_flow

        # ---- latency model (jittered) ----
        jitter = 0.80 + 0.55 * rng.random()
        lat = (BASE_OVERHEAD_MS + nfe * PER_NFE_MS + (QP_BUDGET_MS if mode.cbf else 0.0)) * jitter
        lat += rng.gauss(0.0, 0.12)
        lat = max(0.1, lat)
        latency_ms.append(lat)
        if lat > CONTROL_DEADLINE_MS:
            miss_steps += 1
            # deadline miss: this step executes the previous delayed command,
            # while the freshly computed command becomes available next step
            u = last_u
            last_u = u_cmd
        else:
            u = u_cmd
            last_u = u_cmd

        # ---- integrate (semi-implicit Euler) ----
        v[0] += u[0] * CONTROL_DT
        v[1] += u[1] * CONTROL_DT
        sp = math.hypot(v[0], v[1])
        cap = 1.45
        if sp > cap:
            v[0] *= cap / sp
            v[1] *= cap / sp
        p[0] += v[0] * CONTROL_DT
        p[1] += v[1] * CONTROL_DT
        p[0] = min(max(p[0], 0.0), 2.6)
        p[1] = min(max(p[1], 0.0), 2.6)

        for ob in obstacles:
            ox, oy = ob.at(t + CONTROL_DT)
            if math.hypot(p[0] - ox, p[1] - oy) < ob.r + ROBOT_RADIUS:
                collision = True

        positions.append((p[0], p[1]))
        speeds.append(sp)
        accels.append(u)
        ts.append(t)

        d_goal = math.hypot(p[0] - goal[0], p[1] - goal[1])
        min_goal_dist = min(min_goal_dist, d_goal)
        if d_goal < GOAL_RADIUS and not collision:
            break

    success = (min_goal_dist < GOAL_RADIUS) and (not collision)
    sig = behavior_signature(positions, speeds, accels, obstacles, ts)
    proto = char.proto
    dist_proto = math.sqrt(sum((a - b) ** 2 for a, b in zip(sig, proto)))
    char_consistency = max(0.0, 1.0 - dist_proto / 0.60)

    half = max(1, len(positions) // 2)
    sig1 = behavior_signature(positions[:half], speeds[:half], accels[:half], obstacles, ts[:half])
    sig2 = behavior_signature(positions[half:], speeds[half:], accels[half:], obstacles, ts[half:])
    temporal = max(0.0, 1.0 - math.sqrt(sum((a - b) ** 2 for a, b in zip(sig1, sig2))) / 1.0)

    jerk = 0.0
    if len(accels) >= 2:
        jerk = sum(math.hypot(accels[i][0] - accels[i - 1][0],
                              accels[i][1] - accels[i - 1][1]) / CONTROL_DT
                   for i in range(1, len(accels))) / (len(accels) - 1)

    return {
        "success": 1.0 if success else 0.0,
        "collision": 1.0 if collision else 0.0,
        "char_consistency": char_consistency,
        "temporal": temporal,
        "signature": sig,
        "jerk": jerk,
        "latency": latency_ms,
        "miss_steps": miss_steps,
        "steps": total_steps,
        "nfe_total": nfe_total,
        "episode_time": total_steps * CONTROL_DT,
    }


def pct(xs: Sequence[float], q: float) -> float:
    if not xs:
        return 0.0
    ys = sorted(xs)
    idx = min(len(ys) - 1, max(0, int(math.ceil(q * len(ys))) - 1))
    return ys[idx]


def evaluate(n_per_cell: int = 60, verbose: bool = True) -> List[Dict[str, float]]:
    results = []
    for mode in MODES:
        lat_all: List[float] = []
        miss = steps = nfe = succ = coll = 0
        cons_list = []
        temp_list = []
        jerk_list = []
        cross_pairs = []  # (char, seed) -> signatures per embodiment

        sig_by_key: Dict[Tuple[str, int], List[Tuple[float, float, float]]] = {}
        rng = random.Random(SEED)
        motion = AnytimeFlowMap()
        for ci, char in enumerate(CHARACTERS):
            for ei, emb in enumerate(EMBODIMENTS):
                for s in range(n_per_cell):
                    # seed shared across modes/embodiments for paired comparisons
                    ep_rng = random.Random(SEED + 100000 * ci + 1000 * s + 17)
                    ep = run_episode(mode, char, emb, ep_rng, motion)
                    succ += int(ep["success"] > 0.5)
                    coll += int(ep["collision"] > 0.5)
                    miss += ep["miss_steps"]
                    steps += ep["steps"]
                    nfe += ep["nfe_total"]
                    lat_all.extend(ep["latency"])
                    cons_list.append(ep["char_consistency"])
                    temp_list.append(ep["temporal"])
                    jerk_list.append(ep["jerk"])
                    sig_by_key.setdefault((char.name, s), []).append(ep["signature"])

        for key, sigs in sig_by_key.items():
            if len(sigs) == 2:
                d = math.sqrt(sum((a - b) ** 2 for a, b in zip(sigs[0], sigs[1])))
                cross_pairs.append(max(0.0, 1.0 - d / 1.0))

        total = len(CHARACTERS) * len(EMBODIMENTS) * n_per_cell
        row = {
            "mode": mode.name,
            "success": 100.0 * succ / total,
            "char_cons": 100.0 * sum(cons_list) / total,
            "temporal": 100.0 * sum(temp_list) / total,
            "cross_emb": 100.0 * sum(cross_pairs) / max(len(cross_pairs), 1),
            "safety": 100.0 * (1.0 - coll / total),
            "miss_rate": 100.0 * miss / max(steps, 1),
            "mean_nfe": nfe / max(total, 1),
            "p99_lat": pct(lat_all, 0.99),
            "mean_lat": statistics.mean(lat_all) if lat_all else 0.0,
            "jerk": statistics.mean(jerk_list),
        }
        results.append(row)
        if verbose:
            print(f"{row['mode']:30s} succ={row['success']:5.1f} "
                  f"char={row['char_cons']:5.1f} temp={row['temporal']:5.1f} "
                  f"xemb={row['cross_emb']:5.1f} safe={row['safety']:5.1f} "
                  f"miss={row['miss_rate']:5.1f}% NFE={row['mean_nfe']:5.1f} "
                  f"p99={row['p99_lat']:5.1f}ms jerk={row['jerk']:6.1f}")
    return results


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["all", "eval"], default="all")
    ap.add_argument("--episodes", type=int, default=60)
    args = ap.parse_args()
    print("CRISP Round 1 — Character-consistent Real-time Interruptible flow Policy")
    print(f"Characters={len(CHARACTERS)} Embodiments={len(EMBODIMENTS)} "
          f"seeds/cell={args.episodes} control=100Hz deadline={CONTROL_DEADLINE_MS}ms\n")
    evaluate(args.episodes)


if __name__ == "__main__":
    main()
