#!/usr/bin/env python3
"""BWA-v42 (Blind-Window Avoidance) toy calibration for UniBot-V6.

NOT benchmark evidence.  Isolates the round's central question:

  Chunked VLA policies execute a T_a-step action chunk OPEN-LOOP, then re-observe
  after an inference latency L.  Between two observations the robot is blind.
  When a *dynamic* obstacle (a human hand, a moving distractor) crosses the
  workspace, classic reactive obstacle avoidance (CBF / potential field at the
  control rate) is structurally unavailable.  How much avoidance is even
  *possible* under this protocol, and what does a boundary safety governor buy?

Three governors on one declared 2-D tabletop model:
  G0  open-loop baseline   : always commit the full T_a chunk, ignore obstacles
  G1  naive yield          : hold when an obstacle is inside a fixed radius
  G2  BWA-yield            : predict the linear tube, compute time-to-collision
                             tau; tau > R_min -> commit safe prefix h*;
                             tau <= R_min -> hold one step
  G3  BWA-addressable-only : identical, but when tau <= R_min it does NOTHING
                             (commits the full chunk): "only act when you can"
  G4  BWA-escape           : G2 + geometry-aware fallback: when unaddressable,
                             retreat away from the crossing point (or dash
                             through if already past it) instead of holding

Experiments:
  X1  addressability map   : collision / success vs obstacle speed (G0..G4)
  X2  horizon Pareto       : collision vs time overhead as base horizon shrinks
  X3  analytic vs empirical: predicted addressable fraction vs measured

Pure stdlib (no numpy).  Run: python3 bwa_v42_sim.py [--out FILE]
"""
import argparse
import json
import math
import random

F = 30.0            # control rate (Hz)
TA = 16             # max chunk length (steps)  -> 0.533 s open-loop
DT = 1.0 / 300.0    # integration step (s)
EE_SPEED = 0.15     # EE cruise speed (m/s)
R_SAFE = 0.04       # collision clearance (m)
GOAL_X = 0.50       # reach goal at x >= GOAL_X
X_CROSS_MIN, X_CROSS_MAX = 0.08, 0.42
Y_EDGE = 0.30       # obstacle enters at y=-Y_EDGE, exits at y=+Y_EDGE
L_LAT = 0.15        # inference latency (s)
T_STOP = 0.10       # time to brake EE (s)
T_MARGIN = 0.05     # decision safety margin (s)
R_MIN = L_LAT + T_STOP + T_MARGIN   # reaction budget for *any* boundary reaction
TIME_LIMIT = 30.0   # episode wall clock (s)


def closest_entry_time(x_ee, y_ee, x_o, y_o, vx_o, vy_o, horizon, r=R_SAFE):
    """Earliest s in [0,horizon] at which the (predicted) obstacle center comes
    within r of the EE, assuming EE cruises at EE_SPEED along +x.

    Returns +inf if no entry within horizon.  Solves |p + q s|^2 = r^2.
    """
    # relative position/velocity of EE w.r.t. obstacle center
    px = x_ee - x_o
    py = y_ee - y_o
    qx = EE_SPEED - vx_o
    qy = 0.0 - vy_o
    a = qx * qx + qy * qy
    b = 2.0 * (px * qx + py * qy)
    c = px * px + py * py - r * r
    if a < 1e-12:
        return 0.0 if c <= 0.0 else float("inf")
    disc = b * b - 4.0 * a * c
    if disc < 0.0:
        return float("inf")
    sq = math.sqrt(disc)
    s1 = (-b - sq) / (2.0 * a)
    s2 = (-b + sq) / (2.0 * a)
    if c <= 0.0:
        return 0.0            # already inside the tube
    if s1 >= 0.0:
        return s1
    if s2 >= 0.0:
        return s2
    return float("inf")


class Episode:
    def __init__(self, rng, v_obs, governor, h_base=TA):
        self.rng = rng
        self.v_obs = v_obs
        self.governor = governor
        self.h_base = h_base
        self.x = 0.0
        self.t = 0.0
        self.collided = False
        self.success = False
        self.yields = 0
        self.steps = 0
        self.x_cross = rng.uniform(X_CROSS_MIN, X_CROSS_MAX)
        self.t_start = rng.uniform(0.3, 3.6)
        self.vy = v_obs
        self.y0 = -Y_EDGE

    def obstacle(self, t):
        y = self.y0 + self.vy * max(0.0, t - self.t_start)
        return self.x_cross, y

    def observe(self, t):
        xo, yo = self.obstacle(t)
        nx = self.rng.gauss(0.0, 0.004)
        ny = self.rng.gauss(0.0, 0.004)
        nv = self.rng.gauss(0.0, 0.10 * self.vy)
        return xo + nx, yo + ny, 0.0, self.vy + nv

    def in_view(self, t):
        xo, yo = self.obstacle(t)
        return -Y_EDGE <= yo <= Y_EDGE

    def distance(self, t):
        xo, yo = self.obstacle(t)
        return math.hypot(self.x - xo, yo)

    def advance_hold(self, dur):
        n = max(1, int(round(dur / DT)))
        for _ in range(n):
            self.t += DT
            if self.in_view(self.t) and self.distance(self.t) < R_SAFE:
                self.collided = True
                return
            if self.t > TIME_LIMIT:
                return

    def advance_cruise(self, dur, sign=1.0):
        n = max(1, int(round(dur / DT)))
        for _ in range(n):
            self.t += DT
            self.x += sign * EE_SPEED * DT
            if self.x < 0.0:
                self.x = 0.0
            if self.in_view(self.t) and self.distance(self.t) < R_SAFE:
                self.collided = True
                return
            if self.x >= GOAL_X:
                self.success = True
                return
            if self.t > TIME_LIMIT:
                return

    def decide(self):
        """Return (mode, h) at the current boundary."""
        g = self.governor
        if g == "G0":
            return "cruise", self.h_base
        if g == "G1":
            xo, yo = self.obstacle(self.t)
            if self.in_view(self.t) and abs(self.x - xo) < 0.12 and abs(yo) < 0.18:
                return "hold", 1
            return "cruise", self.h_base
        if not self.in_view(self.t):
            return "cruise", self.h_base
        xo, yo, vx, vy = self.observe(self.t)
        horizon = self.h_base / F
        tau = closest_entry_time(self.x, 0.0, xo, yo, vx, vy, horizon)
        if tau == float("inf"):
            return "cruise", self.h_base
        if tau <= R_MIN:
            if g == "G2":
                return "hold", 1
            if g == "G3":
                return "cruise", self.h_base      # only act when you can act
            # G4: geometry-aware escape (move away from the crossing point)
            return ("retreat" if self.x < xo else "cruise"), 1
        h = int(math.floor(F * (tau - L_LAT - T_MARGIN)))
        h = max(1, min(self.h_base, h))
        return "cruise", h

    def run(self):
        while not (self.collided or self.success) and self.t <= TIME_LIMIT:
            mode, h = self.decide()
            self.steps += 1
            if mode == "hold":
                self.yields += 1
                self.advance_hold(1.0 / F)
            elif mode == "retreat":
                self.yields += 1
                self.advance_cruise(1.0 / F, sign=-1.0)
            else:
                self.advance_cruise(h / F)
        return self

    def cost_time(self):
        return self.t


def run_suite(v_obs, governor, h_base=TA, n=1500, seed=20261220):
    rng = random.Random(seed + int(v_obs * 1000) + hash((governor, h_base)) % 9973)
    coll = succ = 0
    times = []
    yields = 0
    for _ in range(n):
        ep = Episode(rng, v_obs, governor, h_base).run()
        coll += int(ep.collided)
        succ += int(ep.success)
        times.append(ep.t)
        yields += ep.yields
    times.sort()
    return {
        "v_obs": v_obs,
        "governor": governor,
        "h_base": h_base,
        "n": n,
        "collision_rate": coll / n,
        "success_rate": succ / n,
        "mean_time": sum(times) / n,
        "p95_time": times[int(0.95 * (n - 1))],
        "mean_yields": yields / n,
    }


def analytic_addressable(v_obs, h_base=TA):
    """First-order estimate of the addressable intrusion fraction.

    A crossing is *unaddressable at the first boundary that sees it* when the
    remaining time to the collision tube is below R_min.  For a head-on crossing
    the first boundary after entry can be up to h_base/F late, so the detection
    slack is up to h_base/F.  Addressable iff  tau_obs - boundary_lag > R_min,
    with tau_obs ~ |y|/v_obs at entry and boundary_lag ~ U(0, h_base/F).
    This is a deliberately crude upper-bound style estimate; X3 compares it to
    the measured G2 residual collision rate, not to be taken as a proof.
    """
    lag = h_base / (2.0 * F)              # expected boundary lag
    # entry distance to tube ~ Y_EDGE (worst) ; time to reach y=0 from edge
    tau_obs = Y_EDGE / max(v_obs, 1e-9)
    return max(0.0, min(1.0, (tau_obs - lag - R_MIN) / tau_obs))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="bwa_v42_results.json")
    ap.add_argument("--n", type=int, default=1500)
    args = ap.parse_args()

    speeds = [0.2, 0.4, 0.6, 0.8, 1.0, 1.2]
    govs = ("G0", "G1", "G2", "G3", "G4")
    x1 = []
    for v in speeds:
        row = {"v_obs": v}
        for g in govs:
            row[g] = run_suite(v, g, TA, args.n)
        row["analytic_addressable"] = analytic_addressable(v, TA)
        x1.append(row)

    # X2: horizon Pareto at a fast and a moderate obstacle speed
    x2 = []
    for v in (0.6, 1.0):
        for hb in (2, 4, 8, 16):
            x2.append(run_suite(v, "G4", hb, args.n))

    # X3: empirical addressability = 1 - (G4 collision - G0 collision) / G0 collision
    #     i.e. fraction of baseline collisions that G4 removes, vs analytic.
    x3 = []
    for row in x1:
        g0 = row["G0"]["collision_rate"]
        g4 = row["G4"]["collision_rate"]
        removed = 0.0 if g0 <= 1e-9 else max(0.0, (g0 - g4) / g0)
        x3.append({
            "v_obs": row["v_obs"],
            "analytic_addressable": row["analytic_addressable"],
            "empirical_removed_fraction": removed,
            "residual_collision_G4": g4,
        })

    out = {
        "meta": {
            "model": "BWA-v42 declared 2-D tabletop",
            "F": F, "TA": TA, "L_LAT": L_LAT, "T_STOP": T_STOP,
            "T_MARGIN": T_MARGIN, "R_MIN": R_MIN, "R_SAFE": R_SAFE,
            "EE_SPEED": EE_SPEED, "GOAL_X": GOAL_X, "n_per_cell": args.n,
        },
        "X1_addressability": x1,
        "X2_horizon_pareto": x2,
        "X3_analytic_vs_empirical": x3,
    }
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
    print(json.dumps(out["X3_analytic_vs_empirical"], indent=1, ensure_ascii=False))
    print("wrote", args.out)


if __name__ == "__main__":
    main()
