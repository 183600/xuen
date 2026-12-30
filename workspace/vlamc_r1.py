#!/usr/bin/env python3
"""VLA-MC toy benchmark: motion-consistent execution layer for contact/transfer tasks.

Provenance: synthetic mechanism check for Round 1 inspiration words
(Vision-Language-Action model x motion control).  Not the official UniBot evaluator.
"""

from __future__ import annotations

import math
import time
from collections import deque
from dataclasses import dataclass

import numpy as np

DT = 1.0 / 30.0
SERVO_KP = 36.0
SERVO_KD = 11.0
SERVO_AMAX = 40.0
V_MAX = 2.4
A_MAX = 7.0

# insertion geometry (units ~ decimeters)
SURF_Y = 4.15
R_TOL = 0.045
R_FUNNEL = 0.14
HOLE_DEPTH_Y = 3.80
F_SAFE = 5.0
K_CONE = 22.0

METHODS = ["raw", "smooth", "mc", "mc_struct"]


@dataclass
class StepOut:
    x: float
    y: float
    vx: float
    vy: float
    f_contact: float
    f_servo: float
    blocked: bool


def servo_step(x, vx, y, vy, xc, yc, ext_ax=0.0, ext_ay=0.0):
    ax = SERVO_KP * (xc - x) - SERVO_KD * vx + ext_ax
    ay = SERVO_KP * (yc - y) - SERVO_KD * vy + ext_ay
    ax = float(np.clip(ax, -SERVO_AMAX, SERVO_AMAX))
    ay = float(np.clip(ay, -SERVO_AMAX, SERVO_AMAX))
    vx2 = vx + ax * DT
    vy2 = vy + ay * DT
    x2 = x + vx2 * DT
    y2 = y + vy2 * DT
    return x2, vx2, y2, vy2


class PlanSource:
    def __init__(self, rng, bias_x=0.0, sigma=0.04, bias_x2=0.0, sigma2=0.04):
        self.rng = rng
        self.bias_x = bias_x
        self.sigma = sigma
        self.bias_x2 = bias_x2
        self.sigma2 = sigma2

    def estimate(self, true_x, which=1):
        if which == 1:
            return true_x + self.bias_x + self.rng.normal(0.0, self.sigma)
        return true_x + self.bias_x2 + self.rng.normal(0.0, self.sigma2)


def motion_reversal_stats(vxs, vys):
    rev = 0
    last = None
    for vx, vy in zip(vxs, vys):
        sp = math.hypot(vx, vy)
        if sp < 0.12:
            continue
        s = (vx > 0), (vy > 0)
        if last is not None:
            if (s[0] != last[0] and abs(vx) > 0.12 and last[2][0] > 0.12) or (
                s[1] != last[1] and abs(vy) > 0.12 and last[2][1] > 0.12
            ):
                rev += 1
        last = (s[0], s[1], (vx, vy))
    return rev


def accel_violation_ratio(vxs, vys):
    if len(vxs) < 2:
        return 0.0
    ax = np.diff(vxs) / DT
    ay = np.diff(vys) / DT
    sp = np.hypot(vxs, vys)
    bad = (np.abs(ax) > A_MAX + 0.5) | (np.abs(ay) > A_MAX + 0.5) | (sp[1:] > V_MAX + 0.15)
    return float(bad.mean())


def jerk_rms(vxs, vys):
    if len(vxs) < 3:
        return 0.0
    ax = np.diff(vxs) / DT
    ay = np.diff(vys) / DT
    jx = np.diff(ax) / DT
    jy = np.diff(ay) / DT
    return float(np.sqrt(np.mean(jx * jx + jy * jy)))


class Layer:
    def __init__(self, method, plan_interval_s, latency_s, delay_ticks, seed=0):
        self.method = method
        self.plan_interval = int(round(plan_interval_s / DT))
        self.latency = int(round(latency_s / DT))
        self.delay = delay_ticks
        self.raw_target = None
        self.filter_hist = deque(maxlen=4)
        self.x_ref = None
        self.y_ref = None
        self.vx_ref = 0.0
        self.vy_ref = 0.0
        self.prev_x_ref = None
        self.prev_y_ref = None
        self.cmd_hist = deque(maxlen=64)
        self.obs_hist = deque(maxlen=64)
        self.contact_mode = False
        self.stall = 0
        self.y_start = None
        self.prev_obs_y = None
        self.search_offset = 0.0
        self.search_lo = -0.24
        self.search_hi = 0.24
        self.preload = 0.025
        self.beta = 0.55
        self.last_y_goal = None
        self.wait = 0
        self.pending_ready = None
        self.next_plan = 0
        self.telemetry = {"rev": 0, "fmax": 0.0, "f_viol": 0, "blocked": 0}

    def reset_cmd_hist(self, x, y):
        self.cmd_hist.clear()
        for _ in range(64):
            self.cmd_hist.append((x, y))

    def delayed_obs(self, hist):
        idx = max(0, len(hist) - 1 - self.delay)
        return hist[idx]

    def on_new_plan(self, tx, ty):
        self.raw_target = (tx, ty)
        if self.method in ("raw",):
            self.x_ref, self.y_ref = tx, ty
        elif self.method in ("smooth",):
            self.filter_hist.append((tx, ty))
            if len(self.filter_hist) < 4:
                while len(self.filter_hist) < 4:
                    self.filter_hist.appendleft((tx, ty))
            w = (0.4, 0.3, 0.2, 0.1)
            self.x_ref = sum(w[i] * self.filter_hist[i][0] for i in range(4))
            self.y_ref = sum(w[i] * self.filter_hist[i][1] for i in range(4))
        elif self.method == "mc":
            pass
        elif self.method == "mc_struct":
            pass

    def apply_motion_layer(self, obs_x, obs_y, obs_vx, obs_vy, obs_g, task):
        m = self.method
        if m in ("raw",):
            return self.x_ref, self.y_ref, self.raw_target[0], self.raw_target[1]
        if m == "smooth":
            return self.x_ref, self.y_ref, self.raw_target[0], self.raw_target[1]

        tx, ty = self.raw_target
        if self.x_ref is None:
            self.x_ref, self.y_ref = tx, ty
        if task == "insert":
            speed_cap = V_MAX
            # determine contact via delayed measurement
            err_x = obs_x - self._cmd_at_delay()[0]
            err_y = obs_y - self._cmd_at_delay()[1]
            y_cmd_eff = self._cmd_at_delay()[1]
            if self.y_start is None:
                self.y_start = obs_y
            dy_obs = abs(obs_y - self.prev_obs_y) if self.prev_obs_y is not None else 9.0
            self.prev_obs_y = obs_y
            descended = self.y_start - obs_y
            stall_now = ((y_cmd_eff < obs_y - 0.04) and (abs(obs_vy) < 0.06)
                         and (dy_obs < 0.004) and (descended > 0.6))
            if (not self.contact_mode) and stall_now:
                self.stall += 1
                if self.stall >= 4:
                    self.contact_mode = True
                    self.search_offset = 0.0
                    self.stall = 0
            else:
                if not stall_now and not self.contact_mode:
                    self.stall = max(0, self.stall - 1)
            if self.contact_mode:
                if abs(err_x) > 1e-4:
                    delta = float(np.clip(err_x, -0.04, 0.04))
                    beta = 0.45 if m == "mc_struct" else self.beta
                    off = float(np.clip(self.search_offset + beta * delta, self.search_lo, self.search_hi))
                    self.search_offset = off
                # relieve normal load and probe gently downward
                desired_x = tx + self.search_offset
                desired_y = obs_y - self.preload
                if obs_y < SURF_Y - 0.03:
                    self.contact_mode = False
                    desired_y = ty
            else:
                desired_x = tx + self.search_offset
                desired_y = max(ty, obs_y - 0.12)
                if m == "mc_struct" and ty < SURF_Y + 0.05:
                    speed_cap = 0.55
                else:
                    speed_cap = V_MAX
        else:
            desired_x = tx
            desired_y = ty
            speed_cap = V_MAX
            if m == "mc_struct":
                d = math.hypot(obs_x - tx, obs_y - ty)
                if d < 0.45:
                    speed_cap = 0.55
            # compliant yielding on unexpected residual (human push / contact)
            res = math.hypot(obs_x - self.prev_x_ref, obs_y - self.prev_y_ref) if self.prev_x_ref is not None else 0.0
            if res > 0.16:
                self.x_ref += 0.30 * (obs_x - self.x_ref)
                self.y_ref += 0.30 * (obs_y - self.y_ref)
                speed_cap = min(speed_cap, 0.50)

        if m == "mc_struct":
            # second-order reference with look-ahead blend (structured spline proxy)
            alpha = 0.22
            self.x_ref = (1 - alpha) * self.x_ref + alpha * desired_x
            self.y_ref = (1 - alpha) * self.y_ref + alpha * desired_y
            vx_des = (self.x_ref - (self.prev_x_ref if self.prev_x_ref is not None else self.x_ref)) / DT
            vy_des = (self.y_ref - (self.prev_y_ref if self.prev_y_ref is not None else self.y_ref)) / DT
            self.vx_ref = 0.6 * self.vx_ref + 0.4 * vx_des
            self.vy_ref = 0.6 * self.vy_ref + 0.4 * vy_des
        else:
            # acceleration/speed-limited tracking (receding-horizon finite difference proxy)
            dx = desired_x - self.x_ref
            dy = desired_y - self.y_ref
            d = math.hypot(dx, dy)
            max_step = speed_cap * DT
            if d > max_step and d > 1e-9:
                dx = dx / d * max_step
                dy = dy / d * max_step
            # acceleration limit
            adx = dx / DT - self.vx_ref
            ady = dy / DT - self.vy_ref
            am = math.hypot(adx, ady)
            if am > A_MAX and am > 1e-9:
                adx *= A_MAX / am
                ady *= A_MAX / am
            self.vx_ref += adx
            self.vy_ref += ady
            vm = math.hypot(self.vx_ref, self.vy_ref)
            if vm > speed_cap:
                self.vx_ref *= speed_cap / vm
                self.vy_ref *= speed_cap / vm
            self.x_ref += self.vx_ref * DT
            self.y_ref += self.vy_ref * DT

        if m in ("mc", "mc_struct") and task == "insert":
            if self.contact_mode:
                self.y_ref = desired_y
                self.vy_ref = 0.0
            else:
                floor = obs_y - 0.12
                if self.y_ref < floor:
                    self.y_ref = floor
                    if self.vy_ref < 0:
                        self.vy_ref = 0.0
        self.prev_x_ref = obs_x
        self.prev_y_ref = obs_y
        return self.x_ref, self.y_ref, desired_x, desired_y

    def _cmd_at_delay(self):
        idx = max(0, len(self.cmd_hist) - 1 - self.delay)
        return self.cmd_hist[idx]

    def record(self, xc, yc):
        self.cmd_hist.append((xc, yc))


def limit_ref_step(prev, new, vcap=V_MAX):
    if prev is None:
        return new
    dx = new[0] - prev[0]
    dy = new[1] - prev[1]
    d = math.hypot(dx, dy)
    ms = vcap * DT
    if d > ms and d > 1e-9:
        dx, dy = dx / d * ms, dy / d * ms
    return prev[0] + dx, prev[1] + dy


def run_insertion_episode(rng, method, delay_ticks=1, beta=0.55):
    hx = float(rng.uniform(4.0, 6.0))
    bias = float(rng.uniform(-0.18, 0.18))
    x0 = hx + float(rng.uniform(-0.7, 0.7))
    y0 = 5.3
    sigma = 0.035
    plan_interval = 0.65
    latency = float(rng.uniform(0.18, 0.55))
    layer = Layer(method, plan_interval, latency, delay_ticks)
    layer.beta = beta
    layer.reset_cmd_hist(hx + bias, 4.35)

    x, y = x0, y0
    vx, vy = 0.0, 0.0
    obs_hist = deque(maxlen=64)
    for _ in range(64):
        obs_hist.append((x, y, vx, vy))
    layer.obs_hist = obs_hist

    max_steps = 40 * 30
    t = 0
    switch_tick = int(round(0.9 / DT))
    plan = None
    pending_ready = None
    next_due = 0
    min_abs_e = 9.0
    aligned = False
    contacted = False
    inserted = False
    force_max = 0.0
    force_viol_steps = 0
    vxs, vys = [], []
    wait_ticks = 0
    contact_seen = 0
    insertion_started = False
    switch_to_down = False

    while t < max_steps:
        obs = layer.delayed_obs(obs_hist)
        ox, oy, ovx, ovy = obs

        if t >= switch_tick:
            switch_to_down = True

        if method in ("raw", "smooth"):
            if t >= next_due:
                wait_ticks += layer.latency
                t += layer.latency
                if t >= max_steps:
                    break
                if t < switch_tick:
                    ty_plan = 4.35
                else:
                    ty_plan = HOLE_DEPTH_Y
                tx_plan = hx + bias + rng.normal(0.0, sigma)
                layer.on_new_plan(tx_plan, ty_plan)
                next_due = t + layer.plan_interval
        else:
            if next_due == 0:
                next_due = t
            if pending_ready is not None and t >= pending_ready:
                tx_plan = hx + bias + rng.normal(0.0, sigma)
                ty_plan = 4.35 if t < switch_tick else HOLE_DEPTH_Y
                layer.on_new_plan(tx_plan, ty_plan)
                pending_ready = None
                next_due = t + layer.plan_interval
            if t >= next_due and pending_ready is None:
                pending_ready = t + layer.latency
            if layer.raw_target is None:
                tx_plan = hx + bias + rng.normal(0.0, sigma)
                layer.on_new_plan(tx_plan, 4.35)

        xc, yc, dx_des, dy_des = layer.apply_motion_layer(ox, oy, ovx, ovy, 1.0, "insert")
        layer.record(xc, yc)

        e = x - hx
        min_abs_e = min(min_abs_e, abs(e))
        if y <= SURF_Y + 0.25 and abs(e) <= 0.22:
            aligned = True
        if y <= SURF_Y + 0.006 and abs(e) <= R_FUNNEL:
            contacted = True

        ext_ax = 0.0
        contact_force = 0.0
        blocked = False
        nx, nvx = x, vx
        ny, nvy = y, vy
        if y > SURF_Y or abs(e) <= R_TOL:
            nx, nvx, ny, nvy = servo_step(x, vx, y, vy, xc, yc)
        else:
            if abs(e) < R_FUNNEL:
                blocked = True
                # lateral cone dynamics toward hole center
                fx = -K_CONE * (e - math.copysign(R_TOL, e))
                nx, nvx, ny, nvy = servo_step(x, vx, y, vy, xc, yc, ext_ax=fx, ext_ay=0.0)
                # vertical blocked at surface, reaction is servo push
                if ny < SURF_Y:
                    ny = SURF_Y
                    nvy = 0.0
                contact_force = max(0.0, SERVO_KP * (SURF_Y - yc))
            else:
                blocked = True
                # outside funnel: flat surface, no centering
                nx, nvx, ny, nvy = servo_step(x, vx, y, vy, xc, yc)
                if ny < SURF_Y:
                    ny = SURF_Y
                    nvy = 0.0
                contact_force = max(0.0, SERVO_KP * (SURF_Y - yc))
            force_max = max(force_max, contact_force)
            if contact_force > F_SAFE:
                force_viol_steps += 1

        x, vx, y, vy = nx, nvx, ny, nvy
        obs_hist.append((x, y, vx, vy))
        vxs.append(vx)
        vys.append(vy)

        if y <= HOLE_DEPTH_Y + 1e-6:
            inserted = True
            break
        t += 1
        if t < switch_tick:
            layer.raw_target = (layer.raw_target[0], 4.35)

    rev = motion_reversal_stats(vxs, vys)
    score = (30 if aligned else 0) + (30 if contacted else 0) + (40 if inserted else 0)
    if inserted:
        score = 100
    acc_viol = accel_violation_ratio(vxs, vys)
    return {
        "success": int(inserted),
        "score": int(score),
        "aligned": int(aligned),
        "contacted": int(contacted),
        "reversals": rev,
        "rev_epi": int(rev >= 3),
        "force_max": force_max,
        "force_viol": int(force_viol_steps > 0),
        "force_viol_steps": force_viol_steps,
        "acc_viol": acc_viol,
        "jerk": jerk_rms(vxs, vys),
        "time": t * DT,
        "wait": wait_ticks * DT,
        "blocked_steps": int(blocked),
        "final_x": x,
        "final_y": y,
        "hx": hx,
        "bias": bias,
        "search_offset": layer.search_offset,
        "cmd_x": layer.x_ref,
        "cmd_y": layer.y_ref,
    }


def run_pickplace_episode(rng, method, delay_ticks=1):
    ox = float(rng.uniform(3.6, 6.4))
    oy = float(rng.uniform(2.2, 4.3))
    for _ in range(50):
        bx = float(rng.uniform(3.2, 6.8))
        by = float(rng.uniform(2.2, 4.5))
        if math.hypot(bx - ox, by - oy) > 1.6:
            break
    bias_ox = float(rng.uniform(-0.12, 0.12))
    bias_oy = float(rng.uniform(-0.12, 0.12))
    bias_bx = float(rng.uniform(-0.12, 0.12))
    bias_by = float(rng.uniform(-0.12, 0.12))
    sigma = 0.045

    plan_interval = 0.65
    latency = float(rng.uniform(0.18, 0.55))
    layer = Layer(method, plan_interval, latency, delay_ticks)
    x, y = 5.0, 1.3
    vx, vy = 0.0, 0.0
    obs_hist = deque(maxlen=64)
    for _ in range(64):
        obs_hist.append((x, y, vx, vy, 1.0))

    stage = "reach"
    held = False
    grip_cmd = 1.0
    grip_obs_val = 1.0
    grasp_wait = 0
    release_ticks = -1
    grabbed_at = None
    disturb_t = None
    disturb_dir = None
    disturb_left = 0
    disturb_base_res = 0.0
    max_res = 0.0
    f_slip_seen = False
    vxs, vys = [], []
    rev = 0
    score_reach = 0
    score_transport = 0
    score_place = 0
    accidental_release = False
    release_pos = None
    empty_retries = 0
    release_stage_tick = 0
    wait_ticks = 0
    next_due = 0
    pending_ready = None
    layer.reset_cmd_hist(x, y)

    max_steps = 40 * 30
    t = 0
    while t < max_steps:
        obs_x, obs_y, obs_vx, obs_vy, obs_g = obs_hist[max(0, len(obs_hist) - 1 - delay_ticks)]
        if grabbed_at is not None and disturb_t is None:
            if t >= grabbed_at + int(rng.uniform(1.2, 4.0) / DT):
                disturb_t = t
                ang = rng.uniform(0, 2 * math.pi)
                disturb_dir = (math.cos(ang), math.sin(ang))
                disturb_left = 5
                disturb_base_res = math.hypot(x - layer.x_ref, y - layer.y_ref)

        if stage == "reach":
            if not (method in ("mc", "mc_struct") and empty_retries > 0 and next_due > t):
                pass
            tx_true, ty_true = ox, oy
            tx_est = ox + bias_ox + rng.normal(0.0, sigma)
            ty_est = oy + bias_oy + rng.normal(0.0, sigma)
            if method in ("raw", "smooth"):
                if t >= next_due:
                    wait_ticks += layer.latency
                    t += layer.latency
                    if t >= max_steps:
                        break
                    layer.on_new_plan(tx_est, ty_est)
                    next_due = t + layer.plan_interval
            else:
                if next_due == 0:
                    next_due = t
                if pending_ready is not None and t >= pending_ready:
                    layer.on_new_plan(tx_est, ty_est)
                    pending_ready = None
                    next_due = t + layer.plan_interval
                if t >= next_due and pending_ready is None:
                    pending_ready = t + layer.latency
                if layer.raw_target is None:
                    layer.on_new_plan(tx_est, ty_est)
        elif stage == "transport":
            tx_est = bx + bias_bx + rng.normal(0.0, sigma)
            ty_est = by + bias_by + rng.normal(0.0, sigma)
            if method in ("raw", "smooth"):
                if t >= next_due:
                    wait_ticks += layer.latency
                    t += layer.latency
                    if t >= max_steps:
                        break
                    layer.on_new_plan(tx_est, ty_est)
                    next_due = t + layer.plan_interval
            else:
                if pending_ready is not None and t >= pending_ready:
                    layer.on_new_plan(tx_est, ty_est)
                    pending_ready = None
                    next_due = t + layer.plan_interval
                if t >= next_due and pending_ready is None:
                    pending_ready = t + layer.latency
                if layer.raw_target is None:
                    layer.on_new_plan(tx_est, ty_est)
        if stage == "reach" and grip_cmd < 0 and method in ("raw", "smooth"):
            pass

        xc, yc, _, _ = layer.apply_motion_layer(obs_x, obs_y, obs_vx, obs_vy, grip_obs_val, "pick")
        layer.record(xc, yc)

        if layer.raw_target is not None and stage in ("reach", "transport"):
            pass

        if stage == "reach":
            if grip_cmd > 0 and math.hypot(x - ox, y - oy) <= 0.18:
                score_reach = 30
            if method in ("raw", "smooth"):
                if layer.raw_target is not None:
                    tex, tey = layer.raw_target
                    if stage == "reach" and math.hypot(obs_x - tex, obs_y - tey) < 0.125 and math.hypot(obs_vx, obs_vy) < 0.45:
                        grip_cmd = -1.0
                        stage = "grasp_wait"
                        grasp_wait = 8
            else:
                if layer.raw_target is not None:
                    tex, tey = layer.raw_target
                    if math.hypot(obs_x - tex, obs_y - tey) < 0.13 and math.hypot(obs_vx, obs_vy) < 0.35:
                        grip_cmd = -1.0
                        stage = "grasp_wait"
                        grasp_wait = 8
        elif stage == "grasp_wait":
            if method in ("raw", "smooth"):
                if grasp_wait <= 0:
                    held = math.hypot(x - ox, y - oy) <= 0.19
                    if held:
                        grabbed_at = t
                        grip_obs_val = 0.5
                    else:
                        grip_obs_val = 0.0
                    stage = "transport"
                    if method in ("raw", "smooth"):
                        layer.on_new_plan(bx + bias_bx + rng.normal(0.0, sigma),
                                          by + bias_by + rng.normal(0.0, sigma))
                        next_due = t + layer.plan_interval
                else:
                    grasp_wait -= 1
            else:
                if grasp_wait <= 0:
                    held = math.hypot(x - ox, y - oy) <= 0.19
                    if held:
                        grabbed_at = t
                        grip_obs_val = 0.5
                        stage = "transport"
                        layer.on_new_plan(bx + bias_bx + rng.normal(0.0, sigma),
                                          by + bias_by + rng.normal(0.0, sigma))
                        next_due = t + layer.plan_interval
                    else:
                        grip_obs_val = 0.0
                        empty_retries += 1
                        grip_cmd = 1.0
                        if empty_retries <= 2:
                            stage = "reopen"
                            grasp_wait = 6
                        else:
                            stage = "transport"
                            layer.on_new_plan(bx + bias_bx + rng.normal(0.0, sigma),
                                              by + bias_by + rng.normal(0.0, sigma))
                            next_due = t + layer.plan_interval
                else:
                    grasp_wait -= 1
        elif stage == "reopen":
            grip_obs_val = 1.0
            if grasp_wait <= 0:
                stage = "reach"
                layer.on_new_plan(ox + bias_ox + rng.normal(0.0, sigma),
                                  oy + bias_oy + rng.normal(0.0, sigma))
                next_due = t + layer.plan_interval
                layer.x_ref, layer.y_ref = x, y
            else:
                grasp_wait -= 1
        elif stage == "transport":
            if layer.raw_target is not None:
                tex, tey = layer.raw_target
                if math.hypot(x - bx, y - by) <= 0.30 and held:
                    score_transport = 30
                rel_thr = 0.135
                vel_thr = 0.40 if method in ("raw", "smooth") else 0.30
                if held and math.hypot(obs_x - tex, obs_y - tey) < rel_thr and math.hypot(obs_vx, obs_vy) < vel_thr:
                    grip_cmd = 1.0
                    release_pos = (x, y)
                    if math.hypot(x - bx, y - by) <= 0.18:
                        score_place = 40
                    break

        ext_ax = ext_ay = 0.0
        if disturb_left > 0 and held and stage == "transport":
            ext_ax = 26.0 * disturb_dir[0]
            ext_ay = 26.0 * disturb_dir[1]
            disturb_left -= 1

        res_vec_x = x - layer.x_ref
        res_vec_y = y - layer.y_ref
        res_mag = math.hypot(res_vec_x, res_vec_y)
        max_res = max(max_res, res_mag)
        sx, svx, sy, svy = servo_step(x, vx, y, vy, xc, yc, ext_ax, ext_ay)
        x, vx, y, vy = sx, svx, sy, svy
        if disturb_t is not None and t - disturb_t <= 24:
            if held and res_mag > disturb_base_res + 0.33:
                held = False
                f_slip_seen = True
                grip_obs_val = 0.0
                accidental_release = True
                release_pos = (x, y)

        if stage == "transport" and held and math.hypot(x - bx, y - by) <= 0.30:
            score_transport = 30

        vxs.append(vx)
        vys.append(vy)
        obs_hist.append((x, y, vx, vy, grip_obs_val))
        t += 1

    if accidental_release:
        score_place = 0
    success = int(not accidental_release and release_pos is not None and math.hypot(release_pos[0] - bx, release_pos[1] - by) <= 0.18 and score_place == 40)
    if success:
        score = 100
    else:
        score = score_reach + (30 if score_transport else 0) + (40 if success else 0)
    rev = motion_reversal_stats(vxs, vys)
    return {
        "success": success,
        "score": score,
        "reversals": rev,
        "rev_epi": int(rev >= 3),
        "acc_viol": accel_violation_ratio(vxs, vys),
        "jerk": jerk_rms(vxs, vys),
        "slip": int(accidental_release),
        "max_res": max_res,
        "time": t * DT,
        "wait": wait_ticks * DT,
        "empty_retries": empty_retries,
        "disturbed": int(disturb_t is not None),
    }


def summarize(rows):
    n = len(rows)
    out = {}
    out["succ"] = 100.0 * np.mean([r["success"] for r in rows])
    out["score"] = float(np.mean([r["score"] for r in rows]))
    out["rev_epi"] = 100.0 * np.mean([r["rev_epi"] for r in rows])
    out["rev_mean"] = float(np.mean([r["reversals"] for r in rows]))
    out["jerk"] = float(np.mean([r["jerk"] for r in rows]))
    out["acc_viol"] = 100.0 * np.mean([r["acc_viol"] for r in rows])
    out["time"] = float(np.mean([r["time"] for r in rows]))
    out["wait"] = float(np.mean([r["wait"] for r in rows]))
    if "force_viol" in rows[0]:
        out["fviol"] = 100.0 * np.mean([r["force_viol"] for r in rows])
        out["fmax"] = float(np.mean([r["force_max"] for r in rows]))
        out["contact"] = 100.0 * np.mean([r["contacted"] for r in rows])
        out["align"] = 100.0 * np.mean([r["aligned"] for r in rows])
    if "slip" in rows[0]:
        out["slip"] = 100.0 * np.mean([r["slip"] for r in rows])
        out["max_res"] = float(np.mean([r["max_res"] for r in rows]))
        out["retries"] = float(np.mean([r["empty_retries"] for r in rows]))
    return out


def bootstrap_ci(vals, rng, n=2000):
    vals = np.asarray(vals, dtype=float)
    idx = rng.integers(0, len(vals), size=(n, len(vals)))
    means = vals[idx].mean(axis=1)
    return np.percentile(means, 2.5), np.percentile(means, 97.5)


def main():
    t0 = time.time()
    rng = np.random.default_rng(20261230)
    N = 220
    print("=" * 78)
    print("VLA-MC toy benchmark | Round 1 | inspiration: VLA x motion control")
    print("=" * 78)
    print(f"dt={DT:.4f}s control=30Hz; servo kp={SERVO_KP}, kd={SERVO_KD}; obs delay=1 tick")
    print("Provenance: synthetic mechanism check, NOT the official UniBot evaluator.\n")

    insert_rows = {}
    for m in METHODS:
        rows = [run_insertion_episode(np.random.default_rng(100000 + i), m, delay_ticks=1) for i in range(N)]
        insert_rows[m] = rows
    print("[1] Contact-rich insertion (hole funnel r_funnel=%.2f, tolerance r_tol=%.3f)" % (R_FUNNEL, R_TOL))
    print(f"{'method':<11}{'Succ%':>7}{'Step':>7}{'Align%':>8}{'Contact%':>9}{'Fviol%':>8}{'RevEpi%':>8}{'Jerk':>9}{'AccViol%':>9}{'Time(s)':>8}{'Wait(s)':>8}")
    for m in METHODS:
        s = summarize(insert_rows[m])
        print(f"{m:<11}{s['succ']:7.1f}{s['score']:7.1f}{s['align']:8.1f}{s['contact']:9.1f}{s['fviol']:8.1f}{s['rev_epi']:8.1f}{s['jerk']:9.1f}{s['acc_viol']:9.1f}{s['time']:8.2f}{s['wait']:8.2f}")
    print("\n  pairwise paired bootstrap (success difference, 95% CI):")
    base = np.array([r["success"] for r in insert_rows["smooth"]])
    for m in ("raw", "mc", "mc_struct"):
        v = np.array([r["success"] for r in insert_rows[m]])
        d = v - base
        lo, hi = bootstrap_ci(d, np.random.default_rng(7))
        print(f"    {m:<10} - smooth : {100*d.mean():+6.1f} pt  CI=[{100*lo:+6.1f},{100*hi:+6.1f}]")

    pick_rows = {}
    for m in METHODS:
        rows = [run_pickplace_episode(np.random.default_rng(200000 + i), m, delay_ticks=1) for i in range(N)]
        pick_rows[m] = rows
    print("\n[2] Pick-place with latency + one human-like impulse during transport")
    print(f"{'method':<11}{'Succ%':>7}{'Step':>7}{'Slip%':>7}{'RevEpi%':>8}{'Jerk':>9}{'AccViol%':>9}{'Time(s)':>8}{'Wait(s)':>8}{'Retries':>8}")
    for m in METHODS:
        s = summarize(pick_rows[m])
        print(f"{m:<11}{s['succ']:7.1f}{s['score']:7.1f}{s['slip']:7.1f}{s['rev_epi']:8.1f}{s['jerk']:9.1f}{s['acc_viol']:9.1f}{s['time']:8.2f}{s['wait']:8.2f}{s['retries']:8.2f}")

    print("\n[3] Contact-search gain x observation delay sweep (insertion, N=120/cell)")
    print("    rows=beta, cols=delay(ticks) -> success% / force-violation%")
    betas = [0.0, 0.15, 0.30, 0.45, 0.65, 1.0]
    delays = [0, 2, 4, 6]
    header = "beta   " + "".join(f"d={d:<11}" for d in delays)
    print(header)
    for b in betas:
        cells = []
        for d in delays:
            rows = [run_insertion_episode(np.random.default_rng(300000 + int(b * 1000) * 100 + d * 1000 + i), "mc", delay_ticks=d, beta=b) for i in range(120)]
            succ = 100.0 * np.mean([r["success"] for r in rows])
            fv = 100.0 * np.mean([r["force_viol"] for r in rows])
            cells.append(f"{succ:4.0f}/{fv:<4.0f} ")
        print(f"{b:5.2f}  " + " ".join(cells))

    print("\n[4] Structured-head ablation: mc vs mc_struct (paired, N=220 each task)")
    for name, rows in (("insertion", insert_rows), ("pick-place", pick_rows)):
        a = np.array([r["success"] for r in rows["mc"]])
        b = np.array([r["success"] for r in rows["mc_struct"]])
        d = b - a
        lo, hi = bootstrap_ci(d, np.random.default_rng(11))
        ra = summarize(rows["mc"])
        rb = summarize(rows["mc_struct"])
        print(f"  {name:<10} delta_succ={100*d.mean():+5.1f} pt CI=[{100*lo:+5.1f},{100*hi:+5.1f}] | jerk {ra['jerk']:.1f}->{rb['jerk']:.1f} | revEpi {ra['rev_epi']:.1f}->{rb['rev_epi']:.1f} | fviol {ra.get('fviol',0):.1f}->{rb.get('fviol',0):.1f}")

    print(f"\nDone. Wall time {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
