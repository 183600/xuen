"""U22 evidence: safe interaction + proactive interaction, as MECHANISM CHECKS.

This file is deliberately explicit about what it is and is NOT.

All three experiments are SYNTHETIC.  They validate the *logic* of the three
proposed runtime components; they say nothing about UniBot task success and
nothing about real G1 plant behaviour.  They are cheap falsification probes:

  E1 GUARDIAN : discrete-time control-barrier / safety filter on a velocity
                command, with a robust margin inflated by stereo depth
                uncertainty.  Question: does a *minimal-intervention*
                projection keep the true (unobserved) obstacle untouchable
                when the sensor estimate is noisy, and at what control cost?

  E2 SIGNAL   : legibility of motion under a simple human goal-inference
                model.  Question: can an early via-point raise the human's
                posterior on the intended goal at small path-length cost,
                i.e. is motion itself a usable "proactive" channel?

  E3 SEEK     : value-of-information gate for an active probe (extra look /
                gentle lift test) vs commit.  Question: for what prior
                uncertainty does probing pay once its step cost is charged?

Run:  PYTHONPATH=.pylibs python3 exp/safe_proactive_sim.py
"""
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "safe_proactive_results.json")

RNG = np.random.default_rng(20261213)


# ----------------------------------------------------------------- E1: filter
def _step_safety_filter(p, v, goal, p_obs, r_safe, gamma, vmax, u_ref=None):
    """Velocity-level discrete CBF QP with an L2-minimal half-space projection.

    Dynamics: p' = p + dt * u, |u| <= vmax.
    Barrier  : h(p) = ||p - p_obs|| - r_safe.
    Constraint (discrete CBF): dt * n . u >= -gamma * h,  n = (p-p_obs)/||.||.
    Projection: u = u_ref + max(0, (-gamma*h/dt) - n . u_ref) * n  (exact
    projection of u_ref onto the half-space {u : n.u >= -gamma*h/dt}).
    If u_ref already satisfies the constraint the filter returns it unchanged.
    """
    dt = 0.1
    if u_ref is None:
        u_ref = np.clip(2.0 * (goal - p), -vmax, vmax)
    dvec = p - p_obs
    dist = float(np.linalg.norm(dvec))
    if dist < 1e-9:
        n = np.array([1.0, 0.0])
        dist = 1e-9
    else:
        n = dvec / dist
    h = dist - r_safe
    need = (-gamma * h / dt) - float(n @ u_ref)
    u = u_ref.copy()
    if need > 0:
        u = u + need * n
    # control saturation (re-project onto the velocity ball along the same ray)
    nu = float(np.linalg.norm(u))
    if nu > vmax:
        u = u * (vmax / nu)
    return u


def _run_trial(mode, seed):
    rng = np.random.default_rng(seed)
    dt, T, vmax = 0.1, 70, 3.0
    gamma, r_safe, beta = 0.5, 0.55, 1.5
    p = np.array([0.0, 0.0])
    goal = np.array([4.0, 0.0])
    # true obstacle slightly off the straight line; sensor estimate is noisy
    p_obs_true = np.array([2.0, rng.uniform(-0.15, 0.15)])
    # stereo-depth position sigma grows with range^2; calibrate to ~8cm @1.5m
    z = float(np.linalg.norm(p_obs_true))
    sigma = 0.035 * (z / 1.5) ** 2 * 1.5
    p_obs_hat = p_obs_true + rng.normal(0.0, sigma, size=2)
    if mode == "none":
        r_eff, use_filter = r_safe, False
    elif mode == "naive":
        r_eff, use_filter = r_safe, True
    else:  # robust
        r_eff, use_filter = r_safe + beta * sigma, True
    r_eff_hat = r_eff
    dmin_true = 1e9
    intervention = 0.0
    n_int = 0
    for _ in range(T):
        u_ref = np.clip(2.0 * (goal - p), -vmax, vmax)
        if use_filter:
            u = _step_safety_filter(p, None, goal, p_obs_hat, r_eff_hat,
                                    gamma, vmax, u_ref)
        else:
            u = u_ref
        intervention += float(np.linalg.norm(u - u_ref))
        n_int += 1
        p = p + dt * u
        dmin_true = min(dmin_true, float(np.linalg.norm(p - p_obs_true)))
        if np.linalg.norm(p - goal) < 0.15:
            break
    collided = dmin_true < (r_safe - 0.05)  # true surface under the nominal r
    reached = float(np.linalg.norm(p - goal)) < 0.15
    return collided, reached, dmin_true, intervention / max(n_int, 1), z, sigma


def exp1():
    modes = ["none", "naive", "robust"]
    out = {}
    for m in modes:
        rows = [_run_trial(m, 1000 + i) for i in range(400)]
        coll = np.mean([r[0] for r in rows])
        reach = np.mean([r[1] for r in rows])
        dmin = float(np.mean([r[2] for r in rows]))
        dmin_p5 = float(np.percentile([r[2] for r in rows], 5))
        intv = float(np.mean([r[3] for r in rows]))
        out[m] = {"collision_rate": coll, "reach_rate": reach,
                  "dmin_mean": dmin, "dmin_p5": dmin_p5,
                  "mean_intervention": intv}
    zs = [r[4] for r in [_run_trial("robust", 2000 + i) for i in range(50)]]
    out["sigma_at_1p5m"] = float(np.mean([
        0.035 * (z / 1.5) ** 2 * 1.5 for z in zs]))
    out["note"] = ("true obstacle never observed; robust inflates r_safe by "
                   "beta*sigma; collision judged against the nominal r_safe")
    return out


# --------------------------------------------------------------- E2: legible
def _belief_true_goal(p, g_star, g_alt, beta=4.0):
    d_star = float(np.linalg.norm(p - g_star))
    d_alt = float(np.linalg.norm(p - g_alt))
    w = np.exp(-beta * np.array([d_star, d_alt]))
    w = w / w.sum()
    return float(w[0])


def _traj_via(y_via, frac=0.35, dt=0.05):
    """Two-segment prefix: start -> (frac*Lx, y_via) -> goal, sample points."""
    start = np.array([0.0, 0.0])
    g_star = np.array([4.0, 1.0])
    via = np.array([1.4, y_via])
    pts = []
    for a, b in ((start, via), (via, g_star)):
        n = max(2, int(np.linalg.norm(b - a) / 0.08))
        for i in range(n):
            pts.append(a + (b - a) * (i / n))
    pts.append(g_star)
    return np.array(pts)


def _legibility_at(pts, frac, g_star, g_alt):
    idx = max(1, int(frac * (len(pts) - 1)))
    return _belief_true_goal(pts[idx], g_star, g_alt)


def exp2():
    g_star = np.array([4.0, 1.0])
    g_alt = np.array([4.0, -1.0])
    nominal = _traj_via(0.0)
    base_len = float(np.sum(np.linalg.norm(np.diff(nominal, axis=0), axis=1)))
    best = None
    for y in np.linspace(0.0, 1.2, 121):
        pts = _traj_via(y)
        L = float(np.sum(np.linalg.norm(np.diff(pts, axis=0), axis=1)))
        if L > 1.10 * base_len:  # <=10% path-length budget
            continue
        score = np.mean([_legibility_at(pts, f, g_star, g_alt)
                         for f in (0.3, 0.5)])
        if best is None or score > best[1]:
            best = (y, score, L, pts)
    y_best, _, L_best, pts_best = best
    res = {"path_len_nominal": base_len,
           "path_len_legible": L_best,
           "path_len_ratio": L_best / base_len,
           "via_y_best": float(y_best),
           "belief_true_goal": {}}
    for f in (0.2, 0.3, 0.5, 0.7):
        res["belief_true_goal"][f"{int(f*100)}pct"] = {
            "nominal": _legibility_at(nominal, f, g_star, g_alt),
            "legible": _legibility_at(pts_best, f, g_star, g_alt),
        }
    res["note"] = ("belief from distance-to-goal exponential inference; "
                   "path-length budget 10%; synthetic goals, not robot data")
    return res


# ------------------------------------------------------------------- E3: VoI
def exp3():
    # two pose hypotheses; success if commit-correct vs commit-wrong.
    # A probe is informative with probability rho (noisy look/lift test):
    #   E[probe] = rho*s_high + (1-rho)*commit - c
    #   gate iff rho*(s_high - commit) > c
    #   threshold p* = 1 - (c/rho)/(s_high - s_low)
    s_high, s_low, rho = 0.90, 0.25, 0.60
    costs = [0.05, 0.10, 0.15, 0.20, 0.30, 0.45]  # probe cost in success units
    out = {"s_high": s_high, "s_low": s_low, "rho": rho, "rows": []}
    for c in costs:
        # probing is most useful when the prior on the correct hypothesis is
        # LOW, so the informative-probe region is p in [0, p*]; take sup p*.
        thresh = None
        for p in np.linspace(0.0, 1.0, 1001):
            commit = p * s_high + (1 - p) * s_low
            probe = rho * s_high + (1 - rho) * commit - c
            if probe >= commit:
                thresh = float(p)
        out["rows"].append({"probe_cost": c,
                            "probe_prior_threshold": thresh})
    # simulate a population with random priors, compare gating policies
    priors = RNG.uniform(0.0, 1.0, size=4000)
    for c in (0.15,):
        commit = priors * s_high + (1 - priors) * s_low
        th = next(r["probe_prior_threshold"] for r in out["rows"]
                  if abs(r["probe_cost"] - c) < 1e-9)
        th = 1.0 if th is None else th
        commit_now = commit
        probe_now = rho * s_high + (1 - rho) * commit - c
        gate = np.where(priors <= th, probe_now, commit_now)
        out[f"mean_success_gate_c{c}"] = float(np.mean(gate))
        out[f"mean_success_commit_c{c}"] = float(np.mean(commit_now))
        out[f"mean_success_alwaysprobe_c{c}"] = float(np.mean(probe_now))
    out["note"] = ("analytic VoI with a rho-informative probe; step cost is "
                   "charged once; proves gating direction, not magnitudes")
    return out


def main():
    res = {"note": "ALL SYNTHETIC mechanism checks; not robot/task evidence",
           "E1_guardian": exp1(),
           "E2_signal": exp2(),
           "E3_seek": exp3()}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
