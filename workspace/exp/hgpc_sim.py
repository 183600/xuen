#!/usr/bin/env python3
"""Synthetic sanity check for GFA-FedDHAS 2.10 (HGPC).

Compares a PID baseline, a flat 2.9-ANCC-style receding-horizon continuous
planner, and the proposed hierarchical gait-planning comfort cruise controller
(HGPC) plus ablations, on an 8-zone thermal network with:
  - 30 s control steps, 5 min gait/route slots, 1 h mission updates
  - ambient/solar/occupancy forecast and unmodelled window/meeting events
  - actuator power cap, minimum on/off dwell (short-cycle guard)
  - time-of-use energy price
The simulation is intentionally small; it is a sanity check for the mechanism,
not a benchmark.  Results are written to hgpc_sim_results.json.
"""
from __future__ import annotations

import json
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".pylibs"))
import numpy as np
from scipy.optimize import linprog

# ----------------------------------------------------------------------------
# Plant
# ----------------------------------------------------------------------------
M = 8
DT_S = 30.0 / 3600.0          # 30 s in hours
SUB = 10                       # 30 s steps per 5 min slot
DT_SLOT = SUB * DT_S          # 5 min in hours
T_STAR = np.array([24.0, 24.0, 24.2, 24.2, 24.5, 24.5, 24.7, 24.7])
SIGMA = 1.15
BAND_LO = T_STAR - 1.15
BAND_HI = T_STAR + 0.95
T_SAFE_MIN = 21.5
T_SAFE_MAX = 27.5
T_TARGET_MAX = 26.8            # soft CBF guard target
P_MAX = 5.0                    # sum of normalized cooling commands
ALPHA = np.array([0.40, 0.42, 0.39, 0.43, 0.41, 0.40, 0.44, 0.42])
BETA = 0.11
GAMMA = np.array([7.2, 7.0, 7.4, 7.1, 7.0, 7.3, 6.9, 7.2])
MIN_ON_STEPS = 20              # 10 min at 30 s
MIN_OFF_STEPS = 20
MIN_DWELL_SLOTS = 2

# planner model has a small bias vs plant (learned map error)
ALPHA_HAT = ALPHA * 1.02
GAMMA_HAT = GAMMA * 0.98

T_START_H = 6.0
SIM_HOURS = 14.0
N_SLOTS = int(SIM_HOURS * 12)          # 5-min slots
N_STEPS = N_SLOTS * SUB

L_GRAPH = np.zeros((M, M))
for i in range(M - 1):
    L_GRAPH[i, i + 1] = L_GRAPH[i + 1, i] = -1.0
for i in range(M):
    L_GRAPH[i, i] = -np.sum(L_GRAPH[i])


def ambient(h: float) -> float:
    return 28.8 + 3.2 * np.sin(2.0 * np.pi * (h - 8.0) / 24.0)


def price(h: float) -> float:
    hh = h % 24.0
    if 6.0 <= hh < 8.0:
        return 0.055
    if 12.0 <= hh < 17.0:
        return 0.23
    if 17.0 <= hh < 20.0:
        return 0.14
    return 0.10


def q_base(h: float) -> np.ndarray:
    q = np.full(M, 0.18)
    hh = h % 24.0
    if 8.0 <= hh < 18.0:
        q[:4] += 0.40
        q[4:] += 0.12
    # solar on south/east zones (zones 2,3,5)
    solar = max(0.0, np.sin(np.pi * (hh - 6.0) / 12.0)) if 6.0 <= hh <= 18.0 else 0.0
    q[2] += 0.22 * solar
    q[3] += 0.28 * solar
    q[5] += 0.18 * solar
    return q


def q_event(h: float) -> np.ndarray:
    """Unmodelled disturbances (not in any controller's forecast)."""
    q = np.zeros(M)
    hh = h % 24.0
    if 9.0 <= hh < 10.5:
        q[3] += 1.5                        # window open
    if 11.0 <= hh < 12.5:
        q[0] += 1.6                        # meeting
        q[1] += 1.6
    if 13.0 <= hh < 14.5:
        q[5] += 1.0                        # unexpected equipment load
    return q


def comfort_band(h: float):
    return BAND_LO, BAND_HI


# ----------------------------------------------------------------------------
# Dynamics helpers
# ----------------------------------------------------------------------------
def plant_step(T: np.ndarray, u: np.ndarray, h: float) -> np.ndarray:
    q = q_base(h) + q_event(h)
    dT = -ALPHA * (T - ambient(h)) - BETA * (L_GRAPH @ T) - GAMMA * u + q
    Tn = T + DT_S * dT
    return np.clip(Tn, 12.0, 38.0)


def slot_model(alpha=ALPHA_HAT, gamma=GAMMA_HAT):
    """Linear 5-min slot model: T+ = A_slot T + B_slot u + c_slot(h)."""
    A = np.eye(M) - DT_SLOT * (np.diag(alpha) + BETA * L_GRAPH)
    B = -DT_SLOT * np.diag(gamma)
    return A, B


A_SLOT, B_SLOT = slot_model()
A_PLANT = np.eye(M) - DT_SLOT * (np.diag(ALPHA) + BETA * L_GRAPH)
B_PLANT = -DT_SLOT * np.diag(GAMMA)

# hourly LP abstraction (12 slot substeps, constant u over hour)
_As = np.eye(M) - DT_SLOT * (np.diag(ALPHA_HAT) + BETA * L_GRAPH)
_Bs = -DT_SLOT * np.diag(GAMMA_HAT)
A_HOUR = np.linalg.matrix_power(_As, 12)
B_HOUR = np.zeros_like(_Bs)
_power = np.eye(M)
for _ in range(12):
    B_HOUR += _power @ _Bs
    _power = _power @ _As


def slot_offset(h: float, model=False):
    """Additive 5-min slot term from ambient + forecast q_base."""
    amb = ambient(h + DT_SLOT / 2.0)
    q = q_base(h + DT_SLOT / 2.0)
    return DT_SLOT * (ALPHA_HAT * amb + q)


def hour_offset(h0: float):
    """Approximate additive hourly term using mid-hour forecast."""
    # integrate ambient/q at hourly midpoint through 12 substeps, accumulated
    c = np.zeros(M)
    for j in range(12):
        hj = h0 + (j + 0.5) * (1.0 / 12.0)
        amb = ambient(hj)
        q = q_base(hj)
        c = A_HOUR @ np.zeros(M) if False else c
        # use recursion over slots with identity propagation:
        # simpler: sum over remaining slot powers
        pass
    # exact accumulation of additive term: c_{k+1}=As*c_k + d_k
    c = np.zeros(M)
    for j in range(12):
        hj = h0 + (j + 0.5) * (1.0 / 12.0)
        d = _As @ np.zeros(M)
        add = DT_SLOT * (ALPHA_HAT * ambient(hj) + q_base(hj))
        c = (_As @ c) + add
    return c


# ----------------------------------------------------------------------------
# Gaits (contact schedules)
# ----------------------------------------------------------------------------
PARTITIONS: Dict[str, Tuple[Tuple[int, ...], Tuple[int, ...]]] = {
    "p4x4": ((0, 1, 2, 3), (4, 5, 6, 7)),
    "p5x3": ((0, 1, 2, 5, 6), (3, 4, 7)),
    "p6x2": ((0, 1, 2, 3, 4, 6), (5, 7)),
}


@dataclass(frozen=True)
class GaitSpec:
    name: str
    mask_seq: Tuple[Tuple[bool, ...], ...]   # cycle
    period: int


def make_gait_library(max_gait: bool = True) -> List[GaitSpec]:
    lib = [GaitSpec("all_active", tuple([tuple([True] * M)]), 1)]
    if not max_gait:
        return lib
    for pname, (ga, gb) in PARTITIONS.items():
        for dwell in (2, 3):
            for overlap in (1,):
                cycle = []
                # A stance for dwell slots, then double-support transition,
                # then B stance for dwell slots, then double-support transition
                for _ in range(dwell):
                    cycle.append(tuple((i in ga) for i in range(M)))
                for _ in range(overlap):
                    cycle.append(tuple(True for _ in range(M)))
                for _ in range(dwell):
                    cycle.append(tuple((i in gb) for i in range(M)))
                for _ in range(overlap):
                    cycle.append(tuple(True for _ in range(M)))
                lib.append(GaitSpec(f"{pname}_d{dwell}_o{overlap}",
                                    tuple(cycle), len(cycle)))
    return lib


def gait_masks(spec: GaitSpec, horizon: int, phase: int = 0) -> np.ndarray:
    out = np.zeros((horizon, M), dtype=bool)
    for k in range(horizon):
        out[k] = spec.mask_seq[(k + phase) % spec.period]
    return out


# ----------------------------------------------------------------------------
# Planning helpers
# ----------------------------------------------------------------------------
def forecast_q(h: float) -> np.ndarray:
    return q_base(h)


def rollout_gait(
    T0: np.ndarray,
    h0: float,
    masks: np.ndarray,
    Tref: np.ndarray,
    gait_spec: GaitSpec,
    prev_mask: Optional[np.ndarray] = None,
    w_switch: float = 0.035,
    w_comf: float = 2.0,
    w_energy: float = 0.9,
) -> Tuple[float, np.ndarray, np.ndarray, bool]:
    """Fast slot-level rollout of a gait candidate.

    Returns (cost, predicted_states[H+1,M], actions[H,M], feasible).
    """
    H = masks.shape[0]
    T = T0.copy()
    states = np.empty((H + 1, M))
    states[0] = T
    actions = np.zeros((H, M))
    cost = 0.0
    feasible = True
    prev_act = prev_mask if prev_mask is not None else masks[0]
    for k in range(H):
        h = h0 + k * DT_SLOT
        # desired action to track Tref[k] in one slot (one-step deadbeat clipped)
        err = T - Tref[k]
        # cooling needed to remove current error plus natural heat gain
        amb = ambient(h + DT_SLOT / 2.0)
        q = forecast_q(h + DT_SLOT / 2.0)
        nat = DT_SLOT * (ALPHA_HAT * (amb - T) - BETA * (L_GRAPH @ T) + q)
        desired = (T + nat - Tref[k]) / (DT_SLOT * GAMMA_HAT)
        desired = np.clip(desired, 0.0, 1.0)
        active = masks[k]
        u = np.where(active, desired, 0.0)
        # power cap
        if u.sum() > P_MAX:
            order = np.argsort(-u)
            rem = P_MAX
            uc = np.zeros_like(u)
            for z in order:
                if rem <= 0:
                    break
                val = min(u[z], rem)
                uc[z] = val
                rem -= val
            u = uc
        # apply slot model
        Tn = A_SLOT @ T + B_SLOT @ u + slot_offset(h)
        states[k + 1] = Tn
        actions[k] = u

        hi = Tref[k] + 1.05
        lo = Tref[k] - 1.15
        dev = (Tn - Tref[k]) / SIGMA
        cost += w_comf * float(np.mean(dev ** 2))
        cost += w_energy * price(h) * float(np.sum(u)) * DT_SLOT * 12.0
        # support / safety penalties (soft in cost; hard on T_max)
        if np.any(Tn > T_SAFE_MAX - 0.25):
            feasible = False
            cost += 50.0 * float(np.sum(np.maximum(0.0, Tn - (T_SAFE_MAX - 0.25))))
        # swing zones must not leave comfortable band during swing
        swing = ~active
        if np.any(swing):
            over = np.maximum(0.0, Tn[swing] - (BAND_HI[swing] + 0.15))
            under = np.maximum(0.0, (BAND_LO[swing] - 0.15) - Tn[swing])
            cost += 1.5 * float(np.sum(over) + np.sum(under))
        # switching cost
        if k == 0:
            changes = np.sum(active != prev_act)
        else:
            changes = np.sum(active != masks[k - 1])
        cost += w_switch * float(changes)
        # action smoothness
        if k > 0:
            cost += 0.15 * float(np.sum((u - actions[k - 1]) ** 2))
        # comfort hinge
        out = np.maximum(0.0, Tn - hi) + np.maximum(0.0, lo - Tn)
        cost += 4.0 * float(np.sum(out))
        T = Tn
    return cost, states, actions, feasible


def plan_l2_gait(
    T0: np.ndarray,
    h0: float,
    Tref: np.ndarray,
    library: List[GaitSpec],
    prev_mask: Optional[np.ndarray],
    use_gait: bool = True,
) -> Tuple[GaitSpec, np.ndarray, np.ndarray, np.ndarray, float]:
    H = Tref.shape[0]
    lib = library if use_gait else [library[0]]
    best = None
    for spec in lib:
        phases = range(spec.period) if spec.period > 1 else range(1)
        for ph in phases:
            masks = gait_masks(spec, H, ph)
            cost, states, acts, feasible = rollout_gait(
                T0, h0, masks, Tref, spec, prev_mask
            )
            if not feasible:
                # keep as last resort with huge cost
                cost += 1000.0
            if best is None or cost < best[0]:
                best = (cost, spec, masks, states, acts)
    assert best is not None
    cost, spec, masks, states, acts = best
    return spec, masks, states, acts, cost


# ----------------------------------------------------------------------------
# L3 mission layer: hourly LP with tariff/ambient/occupancy forecast
# ----------------------------------------------------------------------------
def plan_l3_lp(T0: np.ndarray, h0: float, horizon_hours: int = 10,
               w_dev_hi: float = 0.50, w_dev_lo: float = 0.03) -> np.ndarray:
    """Return hourly reference temperature trajectory (H+1, M)."""
    H = horizon_hours
    nT = (H + 1) * M
    nU = H * M
    nD = (H + 1) * 2 * M      # d+ and d- for |T-T*|
    nV = nT + nU + nD

    def iT(h, z):
        return h * M + z

    def iU(h, z):
        return nT + h * M + z

    def iD(h, z, sign):
        return nT + nU + (h * M + z) * 2 + sign

    c = np.zeros(nV)
    for h in range(H):
        for z in range(M):
            c[iU(h, z)] = price(h0 + h) * 12.0   # relative weight
    for h in range(H + 1):
        for z in range(M):
            c[iD(h, z, 0)] = w_dev_hi
            c[iD(h, z, 1)] = w_dev_lo

    A_eq, b_eq = [], []
    for h in range(H):
        ch = hour_offset(h0 + h)
        for z in range(M):
            row = np.zeros(nV)
            row[iT(h + 1, z)] = 1.0
            for zz in range(M):
                row[iT(h, zz)] = -A_HOUR[z, zz]
                row[iU(h, zz)] = -B_HOUR[z, zz]
            A_eq.append(row)
            b_eq.append(ch[z])

    # |T - T*| = d+ - d-
    A_eq2, b_eq2 = [], []
    for h in range(H + 1):
        for z in range(M):
            row = np.zeros(nV)
            row[iD(h, z, 0)] = 1.0
            row[iD(h, z, 1)] = -1.0
            row[iT(h, z)] = -1.0
            A_eq.append(row)
            b_eq.append(-T_STAR[z])
            # note: T* constant; adjust by adding T* to RHS below
    b_eq = list(b_eq)
    # fix the second set of equality RHS: T - d+ + d- = T* -> d+ - d- - T = -T*
    # (we wrote -T on LHS, so RHS should be -T*)
    # already appended -T_STAR[z] above; good.

    A_ub, b_ub = [], []
    # power cap per hour
    for h in range(H):
        row = np.zeros(nV)
        for z in range(M):
            row[iU(h, z)] = 1.0
        A_ub.append(row)
        b_ub.append(P_MAX)
    # keep the mission reference inside the real comfort band (small slack)
    for h in range(1, H + 1):
        for z in range(M):
            row = np.zeros(nV)
            row[iT(h, z)] = 1.0
            A_ub.append(row)
            b_ub.append(BAND_HI[z] - 0.25)
            row = np.zeros(nV)
            row[iT(h, z)] = -1.0
            A_ub.append(row)
            b_ub.append(-(BAND_LO[z] + 0.25))
    # bounded hourly slew rate (smooth mission reference; h=0 is initial free)
    for h in range(1, H):
        for z in range(M):
            row = np.zeros(nV)
            row[iT(h + 1, z)] = 1.0
            row[iT(h, z)] = -1.0
            A_ub.append(row)
            b_ub.append(0.6)
            row = np.zeros(nV)
            row[iT(h + 1, z)] = -1.0
            row[iT(h, z)] = 1.0
            A_ub.append(row)
            b_ub.append(0.6)

    bounds = []
    for h in range(H + 1):
        for z in range(M):
            if h == 0:
                bounds.append((float(T0[z]), float(T0[z])))
            else:
                bounds.append((T_SAFE_MIN + 0.2, T_SAFE_MAX - 0.3))
    for h in range(H):
        for z in range(M):
            bounds.append((0.0, 1.0))
    for _ in range(nD):
        bounds.append((0.0, None))

    res = linprog(c, A_ub=np.asarray(A_ub), b_ub=np.asarray(b_ub),
                  A_eq=np.asarray(A_eq), b_eq=np.asarray(b_eq),
                  bounds=bounds, method="highs")
    if not res.success:
        return np.tile(T_STAR, (H + 1, 1))
    x = res.x
    Tplan = np.array([[x[iT(h, z)] for z in range(M)] for h in range(H + 1)])
    return Tplan


def ref_from_hourly(Tplan_hourly: np.ndarray, h0: float, n_slots: int) -> np.ndarray:
    """Interpolate hourly plan to 5-min slot references."""
    out = np.empty((n_slots, M))
    for k in range(n_slots):
        rel_h = (k * DT_SLOT)
        x = rel_h
        i0 = min(int(np.floor(x)), Tplan_hourly.shape[0] - 2)
        frac = x - i0
        out[k] = (1 - frac) * Tplan_hourly[i0] + frac * Tplan_hourly[i0 + 1]
    return out


# ----------------------------------------------------------------------------
# Controllers
# ----------------------------------------------------------------------------
@dataclass
class Metrics:
    kappa_sum: float = 0.0
    dev_sq_sum: float = 0.0
    comfort_out_steps: int = 0
    energy_act: float = 0.0
    energy_cost: float = 0.0
    peak_power: float = 0.0
    safety_violations: int = 0
    max_temp: float = -1e9
    actuator_starts: int = 0
    short_cycles: int = 0
    switches_total: int = 0
    jerk_sum: float = 0.0
    n_steps: int = 0
    planner_calls: int = 0
    planner_units: int = 0
    contract_replans: int = 0
    contract_triggers: int = 0
    gait_counts: Dict[str, int] = field(default_factory=dict)
    mode: str = ""
    wall_time: float = 0.0


class ActuatorGuard:
    """Minimum on/off dwell tracking and short-cycle accounting."""

    def __init__(self, enforce: bool = True):
        self.enforce = enforce
        self.status = np.zeros(M, dtype=bool)
        self.last_switch = np.full(M, -10**9)
        self.on_since = np.full(M, -10**9)
        self.off_since = np.full(M, -10**9)
        self.metrics = Metrics()

    def apply(self, desired_on: np.ndarray, step: int) -> np.ndarray:
        """Return allowed_on mask and update dwell state/accounting."""
        allowed = desired_on.copy()
        for z in range(M):
            elapsed = step - self.last_switch[z]
            if desired_on[z] != self.status[z]:
                if self.enforce:
                    need = MIN_ON_STEPS if self.status[z] else MIN_OFF_STEPS
                    if elapsed < need:
                        allowed[z] = self.status[z]
                    else:
                        self._switch(z, desired_on[z], step)
                else:
                    self._switch(z, desired_on[z], step)
            # no change
        return allowed

    def _switch(self, z: int, new_status: bool, step: int):
        if new_status:
            # on -> off or off -> on; detect short cycle
            if not self.status[z]:
                # starting
                if step - self.off_since[z] < MIN_OFF_STEPS:
                    self.metrics.short_cycles += 1
                if step - self.on_since[z] < MIN_ON_STEPS and self.last_switch[z] > -1e8:
                    self.metrics.short_cycles += 1
                self.metrics.actuator_starts += 1
                self.on_since[z] = step
            self.metrics.switches_total += 1
        else:
            if self.status[z]:
                if step - self.on_since[z] < MIN_ON_STEPS:
                    self.metrics.short_cycles += 1
                self.off_since[z] = step
            self.metrics.switches_total += 1
        self.status[z] = new_status
        self.last_switch[z] = step


def update_metrics(met: Metrics, T: np.ndarray, u: np.ndarray, h: float,
                   prev_T: Optional[np.ndarray], step: int):
    met.kappa_sum += float(np.exp(-np.mean(((T - T_STAR) / SIGMA) ** 2)))
    met.dev_sq_sum += float(np.mean(((T - T_STAR) / SIGMA) ** 2))
    out = np.any((T < BAND_LO) | (T > BAND_HI))
    if out:
        met.comfort_out_steps += 1
    met.energy_act += float(np.sum(u) * DT_S)
    met.energy_cost += float(np.sum(u) * DT_S * price(h))
    met.peak_power = max(met.peak_power, float(np.sum(u)))
    if np.any(T > T_SAFE_MAX) or np.any(T < T_SAFE_MIN):
        met.safety_violations += 1
    met.max_temp = max(met.max_temp, float(np.max(T)))
    if prev_T is not None:
        jerk = np.linalg.norm((T - prev_T) / DT_S, ord=2)
        met.jerk_sum += jerk
    met.n_steps += 1


def power_cap(u: np.ndarray, p_max: Optional[float] = None) -> np.ndarray:
    if p_max is None:
        p_max = P_MAX
    s = float(np.sum(u))
    if s > p_max and s > 0:
        u = u * (p_max / s)
    return u


def cbf_safety(T: np.ndarray, u: np.ndarray) -> np.ndarray:
    """Emergency upper-temperature guard (DDR/CBF fallback)."""
    u = u.copy()
    hot = T > T_TARGET_MAX - 0.35
    if np.any(hot):
        u[hot] = 1.0
    cold = T < T_SAFE_MIN + 0.6
    u[cold] = 0.0
    return power_cap(u)


class PIDController:
    def __init__(self):
        self.guard = ActuatorGuard(enforce=False)
        self.met = Metrics(mode="B0_PID")
        self.guard.metrics = self.met
        self.prev_T = None
        self.integ = np.zeros(M)

    def run(self, T_init: np.ndarray) -> Metrics:
        t0 = time.perf_counter()
        T = T_init.copy()
        met = self.met
        for step in range(N_STEPS):
            h = T_START_H + step * DT_S
            err = T - T_STAR
            self.integ = np.clip(self.integ + err * DT_S * 12.0, -3, 3)
            u = np.clip(0.16 * err + 0.045 * self.integ, 0.0, 1.0)
            u = cbf_safety(T, power_cap(u))
            on = u > 0.08
            self.guard.apply(on, step)
            Tn = plant_step(T, u, h)
            update_metrics(met, Tn, u, h, self.prev_T, step)
            self.prev_T = T
            T = Tn
        met.wall_time = time.perf_counter() - t0
        return met


class FlatANCEEController:
    """2.9 ANCC-style flat receding-horizon continuous planner (2 h horizon)."""

    def __init__(self, horizon_slots: int = 24, use_dwell: bool = False):
        self.H = horizon_slots
        self.guard = ActuatorGuard(enforce=use_dwell)
        self.met = Metrics(mode="B2_ANCC_flat")
        self.guard.metrics = self.met
        self.warm: Optional[np.ndarray] = None
        self.prev_T = None
        self.pending_u: Optional[np.ndarray] = None
        self.plan_step = 0
        self.T_ref_const = T_STAR

    def _plan(self, T0: np.ndarray, h0: float) -> np.ndarray:
        H = self.H
        # initialize from warm start
        if self.warm is not None and self.warm.shape == (H, M):
            U = self.warm.copy()
        else:
            U = np.full((H, M), 0.4)
        Tref = np.tile(self.T_ref_const, (H, 1))
        # analytic projected gradient on linear slot dynamics
        lr = 0.9
        for it in range(28):
            T = T0.copy()
            states = np.empty((H + 1, M))
            states[0] = T
            for k in range(H):
                Tn = A_SLOT @ T + B_SLOT @ U[k] + slot_offset(h0 + k * DT_SLOT)
                states[k + 1] = Tn
                T = Tn
            grad = np.zeros_like(U)
            # backward adjoint
            lam = np.zeros(M)
            for k in range(H - 1, -1, -1):
                Tk = states[k + 1]
                err = (Tk - Tref[k]) / (SIGMA ** 2)
                # comfort hinge at band
                out_h = np.maximum(0.0, Tk - BAND_HI)
                out_l = np.maximum(0.0, BAND_LO - Tk)
                d_T = 1.6 * err + 3.0 * (out_h - out_l)
                # safety barrier
                over = np.maximum(0.0, Tk - (T_TARGET_MAX - 0.4))
                d_T += 40.0 * over
                lam = lam + 2.0 * d_T / H
                grad[k] = B_SLOT.T @ lam + 0.5 * price(h0 + k * DT_SLOT) * 12.0
                # smoothness penalty relative to neighbor
                if k > 0:
                    diff = U[k] - U[k - 1]
                    grad[k] += 0.35 * diff
                    grad[k - 1] -= 0.35 * diff
                if k < H - 1:
                    diff = U[k + 1] - U[k]
                    grad[k] -= 0.35 * diff
                    grad[k + 1] += 0.35 * diff
                lam = A_SLOT.T @ lam
            U = np.clip(U - lr * grad / 10.0, 0.0, 1.0)
            for k in range(H):
                U[k] = power_cap(U[k])
        self.warm = U.copy()
        return U

    def run(self, T_init: np.ndarray) -> Metrics:
        t0 = time.perf_counter()
        T = T_init.copy()
        met = self.met
        U = None
        for step in range(N_STEPS):
            h = T_START_H + step * DT_S
            slot, sub = divmod(step, SUB)
            if sub == 0:
                U = self._plan(T, h)
                met.planner_calls += 1
                met.planner_units += self.H * 28
            u_des = U[0].copy() if U is not None else np.zeros(M)
            u = cbf_safety(T, power_cap(u_des))
            desired_on = u > 0.08
            allowed = self.guard.apply(desired_on, step)
            u = np.where(allowed, u, 0.0)
            Tn = plant_step(T, u, h)
            update_metrics(met, Tn, u, h, self.prev_T, step)
            self.prev_T = T
            T = Tn
        met.wall_time = time.perf_counter() - t0
        return met


class HGPCController:
    """Hierarchical gait-planning comfort cruise (proposed)."""

    def __init__(self,
                 use_l3: bool = True,
                 use_gait: bool = True,
                 use_guard: bool = True,
                 use_contract_feedback: bool = True,
                 l2_period_slots: int = 8,
                 name: str = "HGPC"):
        self.use_l3 = use_l3
        self.use_gait = use_gait
        self.use_guard = use_guard
        self.use_feedback = use_contract_feedback
        self.l2_period = l2_period_slots
        self.guard = ActuatorGuard(enforce=use_guard)
        self.met = Metrics(mode=name)
        self.guard.metrics = self.met
        self.prev_T = None
        self.library = make_gait_library(max_gait=use_gait)
        self.hourly_ref: Optional[np.ndarray] = None
        self.last_l3_hour = -999
        self.l2_next_slot = 0
        self.contract_masks: Optional[np.ndarray] = None
        self.contract_states: Optional[np.ndarray] = None
        self.contract_actions: Optional[np.ndarray] = None
        self.contract_slot0 = 0
        self.cur_gait: Optional[GaitSpec] = None
        self.last_active_mask: Optional[np.ndarray] = None
        self.last_zone_status = np.zeros(M, dtype=bool)
        self.last_zone_switch_slot = np.full(M, -999)

    def _l2_plan(self, T: np.ndarray, h: float, slot: int):
        H = 24
        if self.use_l3:
            if self.hourly_ref is None or int(h) != self.last_l3_hour:
                self.hourly_ref = plan_l3_lp(T, h, horizon_hours=10)
                self.last_l3_hour = int(h)
                self.met.planner_calls += 1
                self.met.planner_units += 10 * M * 12  # LP proxy
            Tref = ref_from_hourly(self.hourly_ref, h, H)
        else:
            Tref = np.tile(T_STAR, (H, 1))
        spec, masks, states, acts, cost = plan_l2_gait(
            T, h, Tref, self.library,
            prev_mask=self.last_active_mask, use_gait=self.use_gait
        )
        # transition / double-support guard between old and new gaits
        if self.use_guard and self.last_active_mask is not None:
            old = self.last_active_mask
            new = masks[0]
            # keep zones that cannot yet leave stance active, and insert
            # double-support union when switching stance groups
            union = old | new
            keep = np.zeros(M, dtype=bool)
            for z in range(M):
                if new[z] != old[z] and (slot - self.last_zone_switch_slot[z]) < MIN_DWELL_SLOTS:
                    keep[z] = old[z]
            trans = new.copy()
            if np.any(old) and np.any(new) and np.any(old & ~new) and np.any(new & ~old):
                trans = union  # one double-support slot
            masks = np.vstack([trans[None, :], masks[:-1]])
            # re-evaluate reference states roughly by rollout of fixed masks
            cost, states, acts, feasible = rollout_gait(
                T, h, masks, Tref, spec, self.last_active_mask
            )
            if not feasible:
                # still accept but mark; L1 safety will guard
                pass
        self.contract_masks = masks
        self.contract_states = states
        self.contract_actions = acts
        self.contract_slot0 = slot
        self.cur_gait = spec
        self.met.gait_counts[spec.name] = self.met.gait_counts.get(spec.name, 0) + 1
        self.l2_next_slot = slot + self.l2_period
        self.met.planner_calls += 1
        self.met.planner_units += len(self.library) * H * M // 4

    def _contract_violated(self, T: np.ndarray, slot: int) -> bool:
        if self.contract_states is None:
            return True
        idx = slot - self.contract_slot0
        if idx < 0 or idx >= self.contract_states.shape[0]:
            return True
        ref = self.contract_states[idx]
        # corridor deviation or support/safety warning
        if float(np.max(np.abs(T - ref))) > 0.35:
            return True
        return False

    def run(self, T_init: np.ndarray) -> Metrics:
        t0 = time.perf_counter()
        T = T_init.copy()
        met = self.met
        prev_u = np.zeros(M)
        for step in range(N_STEPS):
            h = T_START_H + step * DT_S
            slot, sub = divmod(step, SUB)
            need_plan = (sub == 0) and (
                slot >= self.l2_next_slot or self.contract_masks is None
            )
            if self.use_feedback and sub == 0 and self._contract_violated(T, slot):
                if slot >= self.l2_next_slot:
                    pass
                else:
                    met.contract_triggers += 1
                    met.contract_replans += 1
                    need_plan = True
            if need_plan:
                self._l2_plan(T, h, slot)
                # track actual per-zone on/off at slot boundaries for guard
                if self.contract_masks is not None:
                    m0 = self.contract_masks[0]
                    changed = m0 != self.last_zone_status
                    self.last_zone_switch_slot[changed] = slot
                    self.last_zone_status = m0.copy()
            # current slot index within contract
            idx = slot - self.contract_slot0
            idx = max(0, min(idx, self.contract_masks.shape[0] - 1))
            active = self.contract_masks[idx]
            # reference for current slot: predicted end state at idx
            ref_end = self.contract_states[idx + 1] if self.contract_states is not None else T_STAR
            ref_start = self.contract_states[idx] if self.contract_states is not None else T
            frac = (sub + 1) / SUB
            Tref_now = (1 - frac) * ref_start + frac * ref_end
            # L1 feedback law at 30 s
            desired_u = np.zeros(M)
            nat_step = DT_S * (ALPHA_HAT * (ambient(h) - T) - BETA * (L_GRAPH @ T) + forecast_q(h))
            need = (T + nat_step - Tref_now) / (DT_S * GAMMA_HAT)
            desired_u = np.clip(need, 0.0, 1.0)
            u = np.where(active, desired_u, 0.0)
            # dwell guard on actual actuator on/off (with safety override)
            desired_on = active & (u > 0.08)
            allowed = self.guard.apply(desired_on, step)
            if self.use_guard:
                # keep on zones with minimum stage if requested but short off; guard
                # already preserves status; re-apply mask
                on_status = self.guard.status.copy()
                # safety override: hot zones always allowed on
                hot = T > T_TARGET_MAX - 0.25
                on_status = on_status | (desired_on & hot) | hot
                u = np.where(on_status, np.maximum(u, 0.06 * on_status), 0.0)
                u = np.where(hot, 1.0, u)
                # swing zones (not active) are off unless hot safety override
                u = np.where(active | hot, u, 0.0)
            u = cbf_safety(T, power_cap(u))
            Tn = plant_step(T, u, h)
            update_metrics(met, Tn, u, h, self.prev_T, step)
            self.prev_T = T
            T = Tn
        met.wall_time = time.perf_counter() - t0
        return met


# ----------------------------------------------------------------------------
# Experiment runner
# ----------------------------------------------------------------------------
def run_all() -> Dict[str, Dict[str, float]]:
    results: Dict[str, Dict[str, float]] = {}
    T_init = np.array([25.2, 25.4, 25.6, 25.5, 25.0, 25.2, 24.9, 24.8])
    controllers = [
        ("B0_PID", PIDController()),
        ("B2_ANCC_flat", FlatANCEEController()),
        ("HGPC_noL3", HGPCController(use_l3=False, name="HGPC_noL3")),
        ("HGPC_noGait", HGPCController(use_gait=False, name="HGPC_noGait")),
        ("HGPC_noGuard", HGPCController(use_guard=False, name="HGPC_noGuard")),
        ("HGPC_noFeedback", HGPCController(use_contract_feedback=False, name="HGPC_noFeedback")),
        ("HGPC_full", HGPCController(name="HGPC_full")),
    ]
    for name, ctrl in controllers:
        met = ctrl.run(T_init)
        n = max(1, met.n_steps)
        results[name] = {
            "mean_kappa": met.kappa_sum / n,
            "mean_dev_sq": met.dev_sq_sum / n,
            "comfort_out_pct": 100.0 * met.comfort_out_steps / n,
            "energy_act_h": met.energy_act,
            "energy_cost": met.energy_cost,
            "peak_power": met.peak_power,
            "safety_violation_steps": met.safety_violations,
            "max_temp": met.max_temp,
            "actuator_starts": met.actuator_starts,
            "short_cycle_count": met.short_cycles,
            "switches_total": met.switches_total,
            "jerk_mean": met.jerk_sum / n,
            "planner_calls": met.planner_calls,
            "planner_units": met.planner_units,
            "contract_replans": met.contract_replans,
            "contract_triggers": met.contract_triggers,
            "gait_counts": met.gait_counts,
            "wall_time_s": met.wall_time,
        }
    return results


if __name__ == "__main__":
    res = run_all()
    out = Path(__file__).with_name("hgpc_sim_results.json")
    out.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(res, indent=2, ensure_ascii=False))
