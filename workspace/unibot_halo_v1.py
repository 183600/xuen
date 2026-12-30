#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""HALO-Stack v1 mechanism self-check (UniBot round: harmonic reducer / optimal control).

This is a parameterized mechanism check ONLY (not real-robot evidence):
  P1  1-DOF QDD vs harmonic transmission, PD vs position-domain optimal
      compensation (slow load observer) and phase-gated force-limited admittance.
  P2  2-DOF tabletop precision-insertion abstraction: chunked policy vs
      block-level optimal-control refiner (OC-R) with momentum disturbance
      observer (DOB), trust region and table-contact penalty.
  P3  inverse-optimal-control cost recovery and optimality-residual filtering
      (A.22): can a cost fitted from demos rank good vs bad trajectories?

Output is printed to stdout. All assumptions are parameterized in the code.
"""
from __future__ import annotations

import numpy as np
from scipy.optimize import minimize

SEED = 20261230

# ============================================================================
# P1. 1-DOF transmission: QDD vs harmonic, position-domain optimal layer
# ============================================================================
DT1 = 0.001
T1 = 3.0
N1 = int(T1 / DT1)
CTRL_EVERY = 10
NCTRL = N1 // CTRL_EVERY

QDD = dict(J=0.035, Kp=280.0, Kd=5.0, tau_max=90.0, fric=1.5, visc=0.20,
           hyst=0.3, hyst_r=0.01)
HD = dict(J=0.140, Kp=900.0, Kd=14.0, tau_max=80.0, fric=5.0, visc=0.40,
          hyst=2.0, hyst_r=0.01)


def play_update(y_prev, q, r):
    return max(q - r, min(q + r, y_prev))


def run_joint(params, mode, scenario, seed=0, mism=0.0, noise=0.0003):
    rng = np.random.default_rng(seed)
    J = params['J'] * (1 + mism * rng.uniform(-1, 1))
    fric = params['fric'] * (1 + mism * rng.uniform(-1, 1))
    visc = params['visc'] * (1 + mism * rng.uniform(-1, 1))
    hyst = params['hyst'] * (1 + mism * rng.uniform(-1, 1))
    Kp = params['Kp'] * (1 + mism * rng.uniform(-1, 1))
    Kd = params['Kd'] * (1 + mism * rng.uniform(-1, 1))
    tau_max = params['tau_max']
    r = params['hyst_r']
    k_h = hyst / r
    # nominal model known to controller
    fric_n, visc_n, hyst_n, r_n = params['fric'], params['visc'], params['hyst'], r
    k_h_n = hyst_n / r_n
    Kp_n, J_n = params['Kp'], params['J']
    q = v = y = y_n = 0.0
    tau_act = q_cmd = d_slow = d_fast = q_lim = q_comp = 0.0
    v_prev_m = 0.0

    if scenario == 'load':
        q_ref_fn = lambda t: 0.8 if 0.5 <= t < 2.5 else 0.0
        ext_fn = lambda t: 20.0 if 1.5 <= t < 2.5 else 0.0
        wall = None
        phase_fn = lambda t: 'hold'
    elif scenario == 'wall':
        q_ref_fn = lambda t: 1.0 if t >= 0.5 else 0.0
        ext_fn = lambda t: 0.0
        wall = 0.82
        phase_fn = lambda t: 'contact' if t >= 0.5 else 'hold'
    elif scenario == 'push':
        q_ref_fn = lambda t: 0.8 if t >= 0.5 else 0.0
        ext_fn = lambda t: 25.0 if 1.8 <= t < 1.9 else 0.0
        wall = None
        phase_fn = lambda t: 'interaction' if 1.8 <= t < 1.98 else 'hold'
    else:
        raise ValueError(scenario)

    qs = np.zeros(N1)
    qrefs = np.zeros(N1)
    taus = np.zeros(N1)
    contact = np.zeros(N1)

    for i in range(N1):
        t = i * DT1
        q_ref = q_ref_fn(t)
        ext = ext_fn(t)
        if i % CTRL_EVERY == 0:
            qm = q + (rng.normal(0, noise) if noise else 0.0)
            vm = v + (rng.normal(0, noise * 10) if noise else 0.0)
            y_n = play_update(y_n, qm, r_n)
            tau_loss_n = fric_n * np.tanh(vm / 0.03) + visc_n * vm + k_h_n * (qm - y_n)
            tau_servo_now = np.clip(Kp * (q_cmd - qm) + Kd * (0 - vm), -tau_max, tau_max)
            a_est = float(np.clip((vm - v_prev_m) / (DT1 * CTRL_EVERY), -50.0, 50.0))
            v_prev_m = vm
            d_raw = tau_servo_now - tau_loss_n - J_n * a_est
            d_fast = 0.75 * d_fast + 0.25 * d_raw
            d_slow = 0.85 * d_slow + 0.15 * d_raw
            phase = phase_fn(t)
            comp = float(np.clip(d_slow / Kp_n, -0.35, 0.35))
            if mode == 'pd':
                q_cmd = q_ref
            elif mode == 'comp':
                q_cmd = q_ref + comp
            elif mode == 'halo':
                if phase in ('contact', 'interaction'):
                    tau_lim = 8.0
                    if d_fast > tau_lim:
                        q_lim -= 0.25 * (d_fast - tau_lim) / Kp_n
                    elif d_fast < -tau_lim:
                        q_lim -= 0.25 * (d_fast + tau_lim) / Kp_n
                    else:
                        q_lim *= 0.98
                    q_lim = float(np.clip(q_lim, -0.6, 0.6))
                    q_cmd = q_ref + q_lim
                else:
                    q_lim *= 0.9
                    q_comp = 0.8 * q_comp + 0.2 * comp
                    q_cmd = q_ref + q_comp
            else:
                raise ValueError(mode)
            q_cmd = float(np.clip(q_cmd, -1.5, 1.5))

        tau_cmd = Kp * (q_cmd - q) + Kd * (0.0 - v)
        tau_cmd = float(np.clip(tau_cmd, -tau_max, tau_max))
        tau_act += (tau_cmd - tau_act) * (DT1 / 0.004)
        y = play_update(y, q, r)
        tau_loss = fric * np.tanh(v / 0.03) + visc * v + k_h * (q - y)
        tau_c = 0.0
        if wall is not None and q > wall:
            tau_c = 1200.0 * (q - wall) + 2.0 * max(v, 0.0)
        a = (tau_act - tau_loss - ext - tau_c) / J
        v += a * DT1
        q += v * DT1
        qs[i], qrefs[i], taus[i], contact[i] = q, q_ref, tau_act, tau_c

    tt = np.arange(N1) * DT1
    if scenario == 'load':
        sl = (tt >= 2.2) & (tt <= 2.45)
        steady_err = float(np.mean(np.abs(qrefs[sl] - qs[sl])))
        after = tt >= 2.8
        resid = float(np.sqrt(np.mean(qs[after] ** 2)))
        return dict(err_deg=np.rad2deg(steady_err),
                    resid_deg=np.rad2deg(resid),
                    peak_tau=float(np.max(np.abs(taus))))
    if scenario == 'wall':
        return dict(peak_contact=float(np.max(contact)),
                    final_contact=float(np.mean(contact[-100:])),
                    max_q_deg=np.rad2deg(float(np.max(qs))))
    # push
    sl2 = (tt >= 1.8) & (tt < 2.0)
    push_dev = float(np.max(np.abs(qrefs[sl2] - qs[sl2])))
    sl4 = (tt >= 1.85) & (tt < 1.96)
    mean_push_tau = float(np.mean(np.abs(taus[sl4])))
    rec = 3.0
    for j in range(int(1.9 / DT1), N1):
        if abs(qrefs[j] - qs[j]) < 0.02:
            rec = j * DT1 - 1.9
            break
    later = tt >= 2.8
    final_err = float(np.max(np.abs(qrefs[later] - qs[later])))
    return dict(push_dev_deg=np.rad2deg(push_dev),
                mean_push_tau=mean_push_tau,
                recovery_s=rec,
                final_err_deg=np.rad2deg(final_err))


def summarize_joint(name, params, mode, scenario, n=60, mism=0.2):
    vals = [run_joint(params, mode, scenario, seed=s, mism=mism) for s in range(n)]
    parts = []
    for k in vals[0]:
        arr = np.array([v[k] for v in vals])
        parts.append(f"{k}={arr.mean():.3f}±{arr.std():.3f}")
    print(f"  {name:<14s} {mode:<5s} {scenario:<7s} " + " ".join(parts))


def part1():
    print("=" * 86)
    print("[P1] 1-DOF joint, parameterized mechanism self-check (QDD vs harmonic; not real robot)")
    print("  QDD: J=0.035, Kp=280, Kd=5, tau_max=90, fric=1.5, hyst=0.3;")
    print("  HD : J=0.140, Kp=900, Kd=14, tau_max=80, fric=5.0, hyst=2.0;")
    print("  Modes: pd=fixed position servo; comp=slow load compensation (naive);")
    print("         halo=load compensation + phase-gated force-limited admittance")
    for scen in ['load', 'wall', 'push']:
        print(f"-- scenario: {scen} (60 episodes, ±20% parameter mismatch, sensor noise) --")
        for nm, p in [('QDD', QDD), ('HD', HD)]:
            for mode in ['pd', 'comp', 'halo']:
                summarize_joint(nm, p, mode, scen)
    print("  Reading: QDD-PD has large load sag but low contact force; harmonic-PD is precise")
    print("  under load but stiff/expensive in contact; QDD+comp removes sag but naive comp")
    print("  makes wall/human contact worse; QDD+halo keeps sag compensated in hold phase and")
    print("  caps sustained contact force in contact/interaction phases.")
    print("  Caveat: residual vibration slightly increases (no input shaping in P1).")


# ============================================================================
# P2. 2-DOF block-level optimal control refinement (OC-R)
# ============================================================================
DT = 1.0 / 30.0
STEPS = 90
CHUNK = 16
OC_EVERY = 8
H_OC = 20
ALPHA_NOM = 0.75
UMAX = 15.0
GOAL = np.array([0.0, 0.0])
START = np.array([0.0, 0.12])
KP_PI = 8.0
KD_PI = 6.0
LAG_PI = 2
PI_STEP_NOISE = 0.05
PI_CHUNK_BIAS = 0.03
OBS_P_NOISE = 0.0005
OBS_V_NOISE = 0.005


def dyn_step(s, u, dist, alpha=ALPHA_NOM, u_scale=1.0, table=True):
    u = np.clip(np.asarray(u, float) * u_scale, -UMAX, UMAX)
    p, v, a = s[0:2], s[2:4], s[4:6]
    a_next = alpha * a + (1 - alpha) * u
    v_next = v + DT * (a_next + np.asarray(dist, float))
    p_next = p + DT * v_next
    pen = 0.0
    if table and p_next[1] < 0.0:
        pen = -p_next[1]
        p_next[1] = 0.0
        if v_next[1] < 0.0:
            v_next[1] = 0.0
    return np.concatenate([p_next, v_next, a_next]), pen


def make_policy_chunk(p_obs, v_obs, rng, bias):
    us = []
    p, v = p_obs.copy(), v_obs.copy()
    a = np.zeros(2)
    for _ in range(CHUNK):
        u = KP_PI * (GOAL - p) - KD_PI * v + bias + rng.normal(0, PI_STEP_NOISE, 2)
        u = np.clip(u, -UMAX, UMAX)
        us.append(u)
        a = ALPHA_NOM * a + (1 - ALPHA_NOM) * u
        v = v + DT * a
        p = p + DT * v
    return np.array(us)


def solve_oc(s0, warm, d_hat):
    # smoothed weights chosen to avoid chatter (toy only)
    wp, wv, wu, wdu = 90.0, 3.0, 0.005, 0.15
    wpt, wvt, wtbl, wtr = 700.0, 15.0, 4.0e5, 0.01
    H = H_OC
    A = np.zeros((6, 6))
    B = np.zeros((6, 2))
    A[0:2, 0:2] = np.eye(2)
    A[0:2, 2:4] = np.eye(2) * DT
    A[0:2, 4:6] = np.eye(2) * DT * DT * ALPHA_NOM
    A[2:4, 2:4] = np.eye(2)
    A[2:4, 4:6] = np.eye(2) * DT * ALPHA_NOM
    A[4:6, 4:6] = np.eye(2) * ALPHA_NOM
    B[0:2, :] = np.eye(2) * DT * DT * (1 - ALPHA_NOM)
    B[2:4, :] = np.eye(2) * DT * (1 - ALPHA_NOM)
    B[4:6, :] = np.eye(2) * (1 - ALPHA_NOM)
    gd = np.zeros(6)
    gd[2:4] = DT * d_hat

    def cost_and_grad(U):
        U = U.reshape(H, 2)
        xs = np.zeros((H + 1, 6))
        xs[0] = s0
        for k in range(H):
            xs[k + 1] = A @ xs[k] + B @ U[k] + gd
        J = 0.0
        dJ_dx = np.zeros((H + 1, 6))
        dJ_du = np.zeros((H, 2))
        for k in range(H):
            p, v = xs[k, 0:2], xs[k, 2:4]
            e = p - GOAL
            J += wp * (e @ e) + wv * (v @ v) + wu * (U[k] @ U[k])
            dJ_dx[k, 0:2] += 2 * wp * e
            dJ_dx[k, 2:4] += 2 * wv * v
            dJ_du[k] += 2 * wu * U[k]
            if k > 0:
                d = U[k] - U[k - 1]
                J += wdu * (d @ d)
                dJ_du[k] += 2 * wdu * d
                dJ_du[k - 1] -= 2 * wdu * d
            dtr = U[k] - warm[k]
            J += wtr * (dtr @ dtr)
            dJ_du[k] += 2 * wtr * dtr
            if xs[k, 1] < 0:
                pen = xs[k, 1]
                J += wtbl * pen * pen
                dJ_dx[k, 1] += 2 * wtbl * pen
        p, v = xs[H, 0:2], xs[H, 2:4]
        e = p - GOAL
        J += wpt * (e @ e) + wvt * (v @ v)
        dJ_dx[H, 0:2] += 2 * wpt * e
        dJ_dx[H, 2:4] += 2 * wvt * v
        if xs[H, 1] < 0:
            pen = xs[H, 1]
            J += wtbl * pen * pen
            dJ_dx[H, 1] += 2 * wtbl * pen
        lam = dJ_dx[H].copy()
        grad = np.zeros((H, 2))
        for k in range(H - 1, -1, -1):
            grad[k] += dJ_du[k] + B.T @ lam
            lam = dJ_dx[k] + A.T @ lam
        return J, grad.reshape(-1)

    bounds = [(-UMAX, UMAX)] * (2 * H)
    res = minimize(cost_and_grad, warm.reshape(-1), jac=True, method='L-BFGS-B',
                   bounds=bounds, options=dict(maxiter=25, ftol=1e-9, gtol=1e-6))
    return res.x.reshape(H, 2)


def run_precision(mode, scenario, seed):
    rng = np.random.default_rng(seed)
    if scenario == 'mismatch':
        alpha = ALPHA_NOM * (1 + rng.uniform(-0.12, 0.12))
        u_scale = 1.0 + rng.uniform(-0.08, 0.08)
    else:
        alpha, u_scale = ALPHA_NOM, 1.0
    if scenario in ('bias', 'mismatch'):
        bias_d = rng.normal(0, 0.08, 2)
        bias_d[1] += 0.05
    else:
        bias_d = np.zeros(2)
    push_vec = np.zeros(2)
    if scenario == 'push':
        push_vec = rng.normal(0, 1.0, 2)
        push_vec = push_vec / (np.linalg.norm(push_vec) + 1e-9) * 1.0
    bias_pi = rng.normal(0, PI_CHUNK_BIAS, 2)
    s = np.concatenate([START, np.zeros(4)])
    policy_plan = {}
    oc_plan = None
    oc_start = None
    hist_p, hist_v, hist_u = [], [], []
    d_hat = np.zeros(2)
    v_prev_meas = None
    a_nom_state = np.zeros(2)
    last_u = np.zeros(2)
    max_pen = 0.0

    for t in range(STEPS):
        if t % CHUNK == 0:
            if t - LAG_PI <= 0:
                p_stale, v_stale = START.copy(), np.zeros(2)
            else:
                p_stale = hist_p[t - LAG_PI - 1].copy()
                v_stale = hist_v[t - LAG_PI - 1].copy()
            p_obs = p_stale + rng.normal(0, OBS_P_NOISE, 2)
            v_obs = v_stale + rng.normal(0, OBS_V_NOISE, 2)
            chunk = make_policy_chunk(p_obs, v_obs, rng, bias_pi)
            for k in range(CHUNK):
                policy_plan[t + k] = chunk[k]

        dist = bias_d.copy()
        if scenario == 'push' and 8 <= t < 11:
            dist = dist + push_vec

        v_meas = s[2:4] + rng.normal(0, OBS_V_NOISE, 2)
        if t == 0:
            v_prev_meas = v_meas.copy()
            d_hat = np.zeros(2)
        else:
            if t == 1:
                a_nom_state = (1 - ALPHA_NOM) * last_u
            else:
                a_nom_state = ALPHA_NOM * a_nom_state + (1 - ALPHA_NOM) * last_u
            v_pred = v_prev_meas + DT * a_nom_state
            raw_d = np.clip((v_meas - v_pred) / DT, -20, 20)
            d_hat = 0.90 * d_hat + 0.10 * raw_d
            v_prev_meas = v_meas.copy()

        if mode == 'policy':
            u = policy_plan.get(t, np.zeros(2))
        else:
            if t % OC_EVERY == 0:
                warm = np.zeros((H_OC, 2))
                for k in range(H_OC):
                    if t + k in policy_plan:
                        warm[k] = policy_plan[t + k]
                    else:
                        warm[k] = np.clip(KP_PI * (GOAL - s[0:2]) - KD_PI * s[2:4], -UMAX, UMAX)
                dd = np.zeros(2)
                if mode == 'ocr' and np.linalg.norm(d_hat) > 0.05:
                    dd = np.clip(d_hat, -3.0, 3.0) * 0.8
                u_opt = solve_oc(s, warm, dd)
                oc_plan = u_opt if np.all(np.isfinite(u_opt)) else warm
                oc_start = t
            idx = t - oc_start
            if oc_plan is not None and 0 <= idx < len(oc_plan):
                u = oc_plan[idx]
            else:
                u = policy_plan.get(t, np.zeros(2))
        u = np.clip(u, -UMAX, UMAX)
        last_u = u.copy()
        s, pen = dyn_step(s, u, dist, alpha=alpha, u_scale=u_scale)
        max_pen = max(max_pen, pen)
        hist_p.append(s[0:2].copy())
        hist_v.append(s[2:4].copy())
        hist_u.append(u.copy())

    p_end, v_end = s[0:2], s[2:4]
    err = float(np.linalg.norm(p_end - GOAL))
    success = (err <= 0.006) and (np.linalg.norm(v_end) <= 0.08) and (max_pen <= 0.008)
    hu = np.array(hist_u)
    jerk = float(np.mean(np.linalg.norm(np.diff(hu, axis=0), axis=1)))
    rev = 0
    for j in range(2):
        sgn = np.sign(hu[:, j])
        sgn = sgn[sgn != 0]
        if len(sgn) > 1:
            rev += int(np.sum(sgn[1:] != sgn[:-1]))
    return dict(success=float(success), err_mm=err * 1e3,
                max_pen_mm=max_pen * 1e3, jerk=jerk, reversals=float(rev))


def summarize_precision(mode, scenario, n=25):
    vals = [run_precision(mode, scenario, SEED + s) for s in range(n)]
    out = {}
    for k in vals[0]:
        arr = np.array([v[k] for v in vals])
        out[k] = (float(arr.mean()), float(arr.std()))
    print(f"  {mode:<10s} {scenario:<8s} " + " ".join(
        f"{k}={m:.3f}±{sd:.3f}" for k, (m, sd) in out.items()))


def part2():
    print("=" * 86)
    print("[P2] 2-DOF precision-insertion toy (3.0 s horizon (90 steps), 30 Hz, chunk=16, OC every 8)")
    print("  policy = chunked PD with latency + noise; ocr_nodob = local OC no DOB;")
    print("  ocr = local OC + momentum disturbance observer + trust region + table barrier.")
    print("  metric success: final <=6 mm, speed <=0.08 m/s, max penetration <=8 mm.")
    for scen in ['nominal', 'bias', 'push', 'mismatch']:
        print(f"-- scenario: {scen} (25 episodes) --")
        for mode in ['policy', 'ocr_nodob', 'ocr']:
            summarize_precision(mode, scen, n=25)
    print("  Reading: local OC with current state fixes stale-chunk drift, DOB recovers constant")
    print("  bias/model mismatch, and table barrier limits penetration; P2 is not real-time")
    print("  evidence (pure-Python solver), so deployment needs a C++/JIT latency gate.")


# ============================================================================
# P3. Inverse optimal control cost recovery / optimality residual (A.22)
# ============================================================================
DT3 = 1.0 / 30.0
H3 = 45
A3 = np.zeros((6, 6))
B3 = np.zeros((6, 2))
A3[0:2, 0:2] = np.eye(2)
A3[0:2, 2:4] = np.eye(2) * DT3
A3[0:2, 4:6] = np.eye(2) * DT3 * DT3 * ALPHA_NOM
A3[2:4, 2:4] = np.eye(2)
A3[2:4, 4:6] = np.eye(2) * DT3 * ALPHA_NOM
A3[4:6, 4:6] = np.eye(2) * ALPHA_NOM
B3[0:2, :] = np.eye(2) * DT3 * DT3 * (1 - ALPHA_NOM)
B3[2:4, :] = np.eye(2) * DT3 * (1 - ALPHA_NOM)
B3[4:6, :] = np.eye(2) * (1 - ALPHA_NOM)
TOLP3, TOLV3 = 0.008, 0.10


def gen_traj(noise, bias, rng):
    s = np.concatenate([START, np.zeros(4)])
    us = []
    pen_max = 0.0
    xs = [s.copy()]
    a = np.zeros(2)
    for _ in range(H3):
        u = 10.0 * (GOAL - s[0:2]) - 6.0 * s[2:4] + bias + rng.normal(0, noise, 2)
        u = np.clip(u, -UMAX, UMAX)
        us.append(u)
        a = ALPHA_NOM * a + (1 - ALPHA_NOM) * u
        v = s[2:4] + DT3 * a
        p = s[0:2] + DT3 * v
        pen = 0.0
        if p[1] < 0:
            pen = -p[1]
            p[1] = 0.0
            if v[1] < 0:
                v[1] = 0.0
        pen_max = max(pen_max, pen)
        s = np.concatenate([p, v, a])
        xs.append(s.copy())
    return np.array(xs), np.array(us), pen_max


def features(xs, us, pen_max):
    # features normalized by task tolerances / actuator limits
    p, v = xs[:, 0:2], xs[:, 2:4]
    e = p - GOAL
    du = np.diff(us, axis=0)
    return np.array([
        np.mean(np.sum(e * e, axis=1)) / TOLP3 ** 2,       # mean pos error
        np.mean(np.sum(v * v, axis=1)) / TOLV3 ** 2,       # mean velocity
        np.mean(np.sum(us * us, axis=1)) / UMAX ** 2,      # effort
        np.mean(np.sum(du * du, axis=1)) / (2 * UMAX) ** 2,  # smoothness
        np.sum(e[-1] ** 2) / TOLP3 ** 2,                  # terminal pos
        np.sum(v[-1] ** 2) / TOLV3 ** 2,                  # terminal vel
        max(0.0, pen_max - 0.006) ** 2 / (0.002 ** 2),    # excess contact
    ])


def auc_score(neg, pos):
    allv = [(x, 0) for x in neg] + [(x, 1) for x in pos]
    allv.sort(key=lambda z: z[0])
    rank_sum = 0.0
    n_pos, n_neg = len(pos), len(neg)
    i = 0
    while i < len(allv):
        j = i
        while j < len(allv) and allv[j][0] == allv[i][0]:
            j += 1
        avg_rank = (i + 1 + j) / 2.0
        for k in range(i, j):
            if allv[k][1] == 1:
                rank_sum += avg_rank
        i = j
    return (rank_sum - n_pos * (n_pos + 1) / 2.0) / (n_pos * n_neg)


def spearman(a, b):
    ra = np.argsort(np.argsort(a)).astype(float)
    rb = np.argsort(np.argsort(b)).astype(float)
    return float(np.corrcoef(ra, rb)[0, 1])


def part3():
    rng = np.random.default_rng(SEED + 7)
    # true task cost (normalized feature scale; lower is better)
    w_true = np.array([1.0, 0.2, 0.05, 0.05, 5.0, 2.0, 2.0])
    experts = []
    for _ in range(200):
        xs, us, pen = gen_traj(0.05, np.zeros(2), rng)
        experts.append(features(xs, us, pen))
    # pairwise logistic ranking: expert > perturbed candidate (lower cost better)
    pairs = []
    for _ in range(2000):
        noise = rng.uniform(0.2, 1.8)
        bias = rng.normal(0, 0.4, 2)
        xs, us, pen = gen_traj(noise, bias, rng)
        fb = features(xs, us, pen)
        fe = experts[rng.integers(0, len(experts))]
        pairs.append(fb - fe)
    D = np.array(pairs)
    scale = np.std(D, axis=0) + 1e-12
    Dn = D / scale
    lam = 1e-4

    def obj(v):
        w_std = np.exp(v)
        z = Dn @ w_std
        loss = np.mean(np.logaddexp(0.0, -z)) + lam * (v @ v)
        dz = -1.0 / (1.0 + np.exp(np.clip(z, -30, 30)))
        gv = ((Dn.T @ dz) / len(D) + 2 * lam * v) * w_std
        return loss, gv

    res = minimize(obj, np.zeros(D.shape[1]), jac=True, method='L-BFGS-B')
    w_hat = np.exp(res.x) / scale

    test = []
    for _ in range(600):
        noise = rng.uniform(0.0, 1.8)
        bias = rng.normal(0, 0.4, 2)
        xs, us, pen = gen_traj(noise, bias, rng)
        f = features(xs, us, pen)
        err = np.linalg.norm(xs[-1, 0:2] - GOAL)
        succ = (err <= TOLP3) and (pen <= TOLP3) and (np.linalg.norm(xs[-1, 2:4]) <= TOLV3)
        test.append(dict(Jt=float(w_true @ f), Jh=float(w_hat @ f),
                         succ=bool(succ), noise=noise, err=err, pen=pen))
    pos = [d for d in test if d['succ']]
    neg = [d for d in test if not d['succ']]
    auc_true_succ = auc_score([-d['Jt'] for d in neg], [-d['Jt'] for d in pos])
    auc_hat_succ = auc_score([-d['Jh'] for d in neg], [-d['Jh'] for d in pos])
    low = [d for d in test if d['noise'] <= 0.2]
    high = [d for d in test if d['noise'] >= 0.8]
    auc_hat_tier = auc_score([-d['Jh'] for d in high], [-d['Jh'] for d in low])
    rho = spearman([d['Jh'] for d in test], [d['Jt'] for d in test])
    rho_noise = spearman([d['Jh'] for d in test], [d['noise'] for d in test])
    print("=" * 86)
    print("[P3] Inverse optimal control / optimality residual toy (A.22 data filter)")
    print(f"  n_success={len(pos)}, n_fail={len(neg)}; fit success={res.success}")
    print(f"  Spearman(J_hat,J_true)={rho:.3f}; Spearman(J_hat,noise)={rho_noise:.3f}")
    print(f"  AUC(tier: noise<=0.2 vs >=0.8, J_hat)={auc_hat_tier:.3f}")
    print(f"  AUC(success threshold, J_true)={auc_true_succ:.3f}; J_hat={auc_hat_succ:.3f}")
    print("  Reading: demo-fitted cost strongly ranks perturbation/quality tiers (AUC ~0.99)")
    print("  and correlates with noise, but it over-weights smoothness/effort and only")
    print("  weakly predicts binary task success (~0.68) while outcome-weighted true cost")
    print("  predicts success well (~0.98). A.22 therefore needs TWO residuals: IOC")
    print("  expert-likeness + calibrated value/outcome head; use both to filter data.")


if __name__ == '__main__':
    part1()
    part2()
    part3()
