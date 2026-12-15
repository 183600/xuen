"""U-B5 toy mechanism check: balance-aware manipulation as disturbance rejection.

灵感词: 平衡控制 / 抗干扰.

B-level mechanism check, NOT a robot result.  Question: when a humanoid
manipulates with an outstretched arm, arm reaction forces and external pushes
are *disturbances* on the CoM.  Do (i) feed-forward waist counter-shifting,
(ii) an extended-state observer (ESO/ADRC) estimating the unknown disturbance,
and (iii) balance-aware arm speed scaling reduce balance violations / falls, and
at what cost to task time?

Model (1-D linear inverted pendulum, metres):
    x_ddot = w2 * (x - p) + d_arm + d_ext - beta * w_state
  x        CoM offset from the mid-support point
  p        ankle ZMP, saturating at |p| <= L (support polygon)
  d_arm    self-induced disturbance = -g_arm * r_ddot(phase)   (arm reaction)
  d_ext    external push (velocity kick), unmodelled by the controller
  w_state  first-order waist counter-shift response to d_arm (authority beta)
Fall when |x| > X_FALL.  Infeasible ZMP (|p_req| > L) is clipped and accumulates
as zmp_excess.

Controllers:
  ankle     ankle PD on CoM only; no waist, no disturbance estimate
  waist_ff  + feed-forward waist counter-shift from the planned arm motion
  dob       + ESO estimating d_ext from the tracking residual, fed back into ZMP
  dob_scale + balance-aware arm speed scaling when the support margin is small

Synthetic and small on purpose: fixed seeds, assumptions reported.  Checks the
mechanism and the sign of the effects, not UniBot success.
"""
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "ub_b5_balance_results.json")

DT = 1.0 / 30.0
N = 300                       # 10 s
G, H = 9.81, 0.80
W2 = G / H                    # 12.26
L = 0.09                      # support half-length (m)
X_FALL = 0.22                 # CoM offset that counts as a fall
X_REF = 0.0
KP, KD = 16.0, 8.0            # desired closed-loop CoM stiffness/damping

R = 0.35                      # arm reach
SEGS = [(0.8, 1.8, 0.0, 1.0), (2.6, 3.6, 1.0, 0.0)]   # (t0,t1,frac_from,frac_to)
G_ARM = 0.70                  # nominal reaction gain (m_a/M)
BETA = 0.75                   # waist authority fraction
TAU_W = 0.15                  # waist response time constant (s)
W_OBS = 9.0                   # ESO bandwidth (rad/s)
MARGIN_SCALE = 0.05           # below this support margin, slow the arm
SLOW = 0.55                   # arm speed factor when scaling is active
PUSH_T = (1.4, 6.5)           # external push start-time window
PUSH_ACC = 2.0                # push acceleration magnitude +/- (m/s^2)
PUSH_DUR = 0.25               # push duration (s)
LOAD_STD = 0.18               # per-seed arm-load lognormal std
SEEDS = range(40)


def minjerk_frac(s):
    return 10 * s**3 - 15 * s**4 + 6 * s**5


def minjerk_ddot_frac(s):
    return 60 * s - 180 * s**2 + 120 * s**3


def arm_state(ph):
    r = 0.0
    rdd = 0.0
    for t0, t1, fa, fb in SEGS:
        if t0 <= ph <= t1:
            s = (ph - t0) / (t1 - t0)
            span = fb - fa
            r = R * (fa + span * minjerk_frac(s))
            rdd = R * span * minjerk_ddot_frac(s) / (t1 - t0) ** 2
        elif ph > t1:
            r = R * fb
    return r, rdd


def run(ctrl, seed, pushes_on=True):
    rng = np.random.default_rng(1000 + seed)
    x, v = 0.0, 0.0
    ph = 0.0
    w_state = 0.0
    # ESO state
    xh, vh, dh = 0.0, 0.0, 0.0
    l1, l2, l3 = 3 * W_OBS, 3 * W_OBS**2, W_OBS**3

    load = float(rng.lognormal(0.0, LOAD_STD))     # per-seed arm load
    g_eff = G_ARM * load
    pushes = []                                    # (start_step, n_steps, accel)
    if pushes_on:
        n_push = 1 if rng.random() < 0.6 else 2
        for _ in range(n_push):
            st = int(rng.uniform(*PUSH_T) / DT)
            pushes.append((st, int(PUSH_DUR / DT),
                           float(rng.uniform(-PUSH_ACC, PUSH_ACC))))
    def d_ext_at(k):
        return sum(a for st, dur, a in pushes if st <= k < st + dur)

    fall = False
    zmp_excess = 0.0
    com_sq = 0.0
    max_absx = 0.0
    dob_sq = 0.0
    dob_n = 0
    finished_at = None
    for k in range(N):
        t = k * DT
        _, rdd = arm_state(ph)
        d_arm = -g_eff * rdd
        d_ext = d_ext_at(k)

        if ctrl in ("waist_ff", "dob", "dob_scale"):
            w_state += (d_arm - w_state) * min(1.0, DT / TAU_W)
        else:
            w_state = 0.0
        waist_term = BETA * w_state

        speed = 1.0
        if ctrl == "dob_scale" and (L - abs(x)) < MARGIN_SCALE and ph < 4.0:
            speed = SLOW
        ph += speed * DT
        if finished_at is None and ph >= 4.0:
            finished_at = t

        # ankle command (uses current disturbance estimate if available)
        d_comp = dh if ctrl in ("dob", "dob_scale") else 0.0
        p_req = x + (KP * (x - X_REF) + KD * v + d_comp) / W2
        p = float(np.clip(p_req, -L, L))
        zmp_excess += max(0.0, abs(p_req) - L) * DT

        # true plant
        a = W2 * (x - p) + d_arm + d_ext - waist_term
        v += a * DT
        x += v * DT

        # extended-state observer: model knows d_arm, waist, ankle; not d_ext
        eh = x - xh
        xh += (vh + l1 * eh) * DT
        vh += (W2 * (xh - p) + d_arm - waist_term + dh + l2 * eh) * DT
        dh += (l3 * eh) * DT
        if ctrl in ("dob", "dob_scale"):
            dob_sq += (dh - d_ext) ** 2
            dob_n += 1

        com_sq += x * x
        max_absx = max(max_absx, abs(x))
        if abs(x) > X_FALL:
            fall = True
            break

    success = (not fall) and (finished_at is not None)
    return {
        "fall": int(fall),
        "success": int(success),
        "zmp_excess": zmp_excess,
        "com_rms": float(np.sqrt(com_sq / (k + 1))),
        "max_absx": max_absx,
        "finish_time": finished_at if finished_at is not None else N * DT,
        "dob_rmse": float(np.sqrt(dob_sq / dob_n)) if dob_n else None,
    }


def main():
    regimes = {"arm_only": False, "with_push": True}
    payload = {"assumptions": {
        "model": "1D LIPM", "dt": DT, "N": N, "w2": W2, "support_half": L,
        "x_fall": X_FALL, "g_arm": G_ARM, "beta": BETA, "tau_w": TAU_W,
        "eso_bandwidth": W_OBS, "margin_scale": MARGIN_SCALE, "slow": SLOW,
        "push_acc": PUSH_ACC, "push_dur": PUSH_DUR, "load_std": LOAD_STD,
        "seeds": len(list(SEEDS))}, "regimes": {}, "note": "toy mechanism check; not a robot result"}
    for rname, pushes_on in regimes.items():
        rows = {}
        for ctrl in ("ankle", "waist_ff", "dob", "dob_scale"):
            rs = [run(ctrl, s, pushes_on) for s in SEEDS]
            agg = {
                "fall_rate": float(np.mean([r["fall"] for r in rs])),
                "success_rate": float(np.mean([r["success"] for r in rs])),
                "mean_zmp_excess": float(np.mean([r["zmp_excess"] for r in rs])),
                "mean_com_rms": float(np.mean([r["com_rms"] for r in rs])),
                "mean_max_absx": float(np.mean([r["max_absx"] for r in rs])),
                "mean_finish_time": float(np.mean([r["finish_time"] for r in rs])),
            }
            dob = [r["dob_rmse"] for r in rs if r["dob_rmse"] is not None]
            agg["dob_rmse"] = float(np.mean(dob)) if dob else None
            rows[ctrl] = agg
        payload["regimes"][rname] = rows
    with open(OUT, "w") as f:
        json.dump(payload, f, indent=2)
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
