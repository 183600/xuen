#!/usr/bin/env python3
"""U22 round toy: Adaptive Instance Servo (AIS) vs fixed-gain servo vs VLA-only.

Inspiration words: adaptive control / instance segmentation.

State  e in R^4 = (x, y, z, theta): relative pose between a held object and its
target (e.g. plug vs socket).  The task is closed on an *instance relation*
observation r_t = e_t + noise with confidence sigma_t (drops on occlusion).

  plant     e_{t+1} = e_t - G_t @ u_t + w,   G_t = GAIN * J_t   (unknown)
  J_t       block-diagonal: a rotated, anisotropic 2x2 lateral block (the hard
            insert direction), plus axial and angular scalars.  Human
            interference = setpoint jump (state rollback) and, at the first
            event, a rotation of the lateral block (parameter jump).

Controllers
  vla_only    chunked fixed-gain policy, open loop inside a chunk
  fixed_servo constant-authority servo overlay, no online adaptation
  ais         RLS-estimated G_t (forgetting) + confidence-scheduled authority
              + deadband + action-deviation cap vs VLA (ours)
  ais_nosched same adaptive law but constant authority (ablation)
"""
import json
import os

import numpy as np

D = 4
DT = 1.0 / 30.0
HORIZON = 150
EPS = np.ones(4)          # normalized: success deadband = 1 in every dim
DIV = np.full(4, 80.0)
GAIN = 0.08
CHUNK = 6


def _rot2(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s], [s, c]])


def make_jacobian(rng):
    phi = rng.uniform(-0.6, 0.6)
    eig = np.array([1.1 + rng.uniform(-0.1, 0.1), 0.4 + rng.uniform(-0.05, 0.05)])
    J = np.zeros((D, D))
    J[:2, :2] = _rot2(phi) @ np.diag(eig) @ _rot2(phi).T
    J[2, 2] = 0.5
    J[3, 3] = 0.9
    return J


def rotate_lateral(J, rng):
    J = J.copy()
    J[:2, :2] = _rot2(rng.uniform(-0.9, 0.9)) @ J[:2, :2]
    return J


def seg_observe(rng, e, occluded, noise):
    if occluded:
        sigma = float(np.clip(rng.uniform(0.10, 0.35), 0.0, 1.0))
        eff = noise * 8.0
    else:
        sigma = float(np.clip(1.0 - 0.5 * noise - rng.uniform(0.0, 0.12), 0.0, 1.0))
        eff = noise
    return e + rng.normal(0.0, eff, D), sigma


def simulate(controller, seed, noise=0.30, p_occ=0.05, forget=0.985):
    rng = np.random.default_rng(seed)
    J = make_jacobian(rng)
    e = rng.uniform(-12.0, 12.0, D)
    e[2] = abs(e[2]) + 6.0

    Ghat = GAIN * np.eye(D)
    P = 5.0 * np.eye(D)
    u_prev = np.zeros(D)
    vla_hold = np.zeros(D)
    k_since = CHUNK
    dev_hist = []

    ev1 = 45 + int(rng.integers(-4, 5))
    ev2 = 90 + int(rng.integers(-4, 5))
    occluded = False
    occ_left = 0

    for t in range(HORIZON):
        if occ_left <= 0:
            occluded = rng.random() < p_occ
            occ_left = int(rng.integers(2, 7)) if occluded else 0
        else:
            occ_left -= 1
        r, sigma = seg_observe(rng, e, occluded, noise)

        # --- human interference (state rollback + parameter jump) ---
        if t == ev1 or t == ev2:
            jump = rng.normal(0.0, 4.0, D)
            jump[2] = abs(jump[2]) + 2.0
            e = e + jump
            if t == ev1:
                J = rotate_lateral(J, rng)

        # --- baseline VLA: chunked fixed gain 5*I on the relation estimate ---
        if k_since >= CHUNK:
            vla_hold = np.clip(5.0 * r + rng.normal(0, 0.4, D), -55.0, 55.0)
            k_since = 0
        u_vla = vla_hold.copy()
        k_since += 1

        if controller == "vla_only":
            u = u_vla
        elif controller == "fixed_servo":
            u_servo = np.clip(7.0 * r, -55.0, 55.0)
            alpha = 0.6
            u = (1 - alpha) * u_vla + alpha * u_servo
        elif controller in ("ais", "ais_nosched"):
            inside = np.all(np.abs(r) < 1.5 * EPS)
            alpha_max = 0.0 if inside else 0.85
            alpha = alpha_max if controller == "ais_nosched" else alpha_max * sigma
            lam = 0.002
            GtG = Ghat.T @ Ghat + lam * np.eye(D)
            u_servo = np.clip(np.linalg.solve(GtG, Ghat.T @ r), -50.0, 50.0)
            mix = (1 - alpha) * u_vla + alpha * u_servo
            dev = mix - u_vla
            cap = 10.0 + 30.0 * sigma
            nrm = np.linalg.norm(dev)
            if nrm > cap:
                dev *= cap / nrm
            u = u_vla + dev
        else:
            raise ValueError(controller)

        u_exec = u_prev + np.clip(u - u_prev, -30.0, 30.0)
        u_prev = u_exec

        de = -GAIN * (J @ u_exec)
        e = e + de + rng.normal(0.0, 0.05, D)
        e[2] = max(e[2], -2.0)

        if controller in ("ais", "ais_nosched"):
            phi = u_exec
            if phi @ phi > 1e-6:          # only adapt with excitation
                y = -de
                kvec = (P @ phi) / (forget + phi @ P @ phi)
                Ghat += np.outer(kvec, y - Ghat @ phi)
                P = (P - np.outer(kvec, phi) @ P) / forget
                Ghat = np.clip(Ghat, -2.5 * GAIN, 2.5 * GAIN)

        dev_hist.append(float(np.linalg.norm(u_exec - u_vla)))

    e_abs = np.abs(e)
    return {
        "success": bool(np.all(e_abs < EPS)),
        "divergent": bool(np.any(e_abs > DIV)),
        "final_err": float(np.linalg.norm(e / EPS)),
        "mean_dev": float(np.mean(dev_hist)),
        "p99_dev": float(np.percentile(dev_hist, 99)),
    }


def run(controller, n=200, seed0=1000, **kw):
    rs = [simulate(controller, seed=seed0 + s, **kw) for s in range(n)]
    return {
        "controller": controller,
        "success_rate": round(float(np.mean([r["success"] for r in rs])), 4),
        "divergence_rate": round(float(np.mean([r["divergent"] for r in rs])), 4),
        "mean_final_err_norm": round(float(np.mean([r["final_err"] for r in rs])), 4),
        "mean_action_dev": round(float(np.mean([r["mean_dev"] for r in rs])), 4),
        "p99_action_dev": round(float(np.mean([r["p99_dev"] for r in rs])), 4),
    }


def main():
    main_rows = [run(c, n=150) for c in ("vla_only", "fixed_servo", "ais_nosched", "ais")]

    occ_rows = []
    for p in (0.0, 0.05, 0.15, 0.30):
        row = {"p_occ": p}
        for c in ("vla_only", "fixed_servo", "ais_nosched", "ais"):
            r = run(c, n=80, seed0=3000, p_occ=p)
            row[c + "_succ"] = r["success_rate"]
            row[c + "_div"] = r["divergence_rate"]
        occ_rows.append(row)

    forget_rows = []
    for f in (0.97, 0.985, 0.995, 1.0):
        r = run("ais", n=80, seed0=5000, forget=f)
        forget_rows.append({
            "forget": f,
            "success_rate": r["success_rate"],
            "divergence_rate": r["divergence_rate"],
            "mean_final_err_norm": r["mean_final_err_norm"],
        })

    results = {
        "meta": {
            "round": "U22",
            "episodes_per_cell": 200,
            "seed_base": 1000,
            "horizon_steps": HORIZON,
            "dt": DT,
            "interference_steps": "t~45 (rollback+param jump), t~90 (rollback)",
            "obs_noise": 0.30,
            "plant_gain": GAIN,
        },
        "main": main_rows,
        "occlusion_sweep": occ_rows,
        "forgetting_sweep": forget_rows,
    }
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "u22_adaptive_inst_results.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(json.dumps(results, ensure_ascii=False, indent=2))
    print("wrote", out)


if __name__ == "__main__":
    main()
