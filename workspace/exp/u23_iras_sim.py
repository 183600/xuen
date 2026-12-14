"""Toy validation for round U23: Intent-Recognition + Adaptive Compliance.

Inspiration words: 自适应控制 (adaptive control) / 意图识别 (intent recognition).

This is a controlled 1-D toy, NOT a robot benchmark. It isolates two mechanisms
that the round claims are separable and composable:

  Part A -- anticipatory intent trigger.
    A disturbance (interferer moving the target / pulling the held object)
    starts at an unknown time and shows up as a noisy offset innovation z_t.
    We compare:
      * reactive band detector (v23: fire when |z_t| crosses a fixed band),
      * CUSUM sequential detector (v24: integrate log-likelihood evidence).
    Both are calibrated to the SAME per-episode false-alarm rate on clean
    episodes.  Claim: at equal false alarms CUSUM detects earlier, most of all
    for small disturbances that never leave the reactive band.

  Part B -- projection-bounded adaptive compliance law.
    A first-order command-space response y_{t+1} = a y_t + b u_t + d with
    unknown actuator gain b.  A fixed gain tuned for one b is slow/unstable for
    another.  A gradient adaptation law with projection keeps theta bounded and
    tracks across gains; without projection / with too-large gain it diverges.
    Claim: boundedness comes from the projection + rate limit, not from tuning.

Outputs exp/u23_iras_results.json.
"""
import json
import numpy as np

rng = np.random.default_rng(20261214)

# ---------------------------------------------------------------- Part A
T = 40
ONSET_LO, ONSET_HI = 5, 20
SIGMA = 1.0
MUS = [0.5, 1.0, 2.0, 4.0]
N_CLEAN = 6000
N_DIST = 4000
FAR_TARGET = 0.02


def episode(mu, t0):
    z = rng.normal(0.0, SIGMA, T)
    if t0 is not None:
        z[t0:] += rng.choice([-1.0, 1.0]) * mu
    return z


def band_stat(z, tau):
    hit = np.abs(z) > tau
    return int(np.argmax(hit)) if hit.any() else -1


def cusum_stat(z, k, h):
    sp = sm = 0.0
    for t, x in enumerate(z):
        sp = max(0.0, sp + x - k)
        sm = max(0.0, sm - x - k)
        if max(sp, sm) > h:
            return t, (1 if sp >= sm else -1)
    return -1, 0


def calibrate():
    clean = [episode(0.0, None) for _ in range(N_CLEAN)]
    # reactive band: per-episode max|z| quantile -> FAR_TARGET
    maxabs = np.array([np.max(np.abs(z)) for z in clean])
    tau = float(np.quantile(maxabs, 1.0 - FAR_TARGET))
    # cusum: choose k ~ half the smallest tested amplitude
    k = MUS[0] / 2.0
    stats = []
    for z in clean:
        sp = sm = 0.0
        mx = 0.0
        for x in z:
            sp = max(0.0, sp + x - k)
            sm = max(0.0, sm - x - k)
            mx = max(mx, sp, sm)
        stats.append(mx)
    h = float(np.quantile(stats, 1.0 - FAR_TARGET))
    # realized clean FAR for both
    far_band = float(np.mean([band_stat(z, tau) >= 0 for z in clean]))
    far_cusum = float(np.mean([cusum_stat(z, k, h)[0] >= 0 for z in clean]))
    return tau, k, h, far_band, far_cusum


def part_a(tau, k, h):
    rows = []
    for mu in MUS:
        d_band, d_cus, rate_band, rate_cus, cls = [], [], 0, 0, []
        for _ in range(N_DIST):
            t0 = int(rng.integers(ONSET_LO, ONSET_HI + 1))
            z = episode(mu, t0)
            true_sign = 1.0 if z[t0] > 0 else -1.0
            ib = band_stat(z, tau)
            ic, sc = cusum_stat(z, k, h)
            if ib >= t0:
                rate_band += 1
                d_band.append(ib - t0)
            if ic >= t0:
                rate_cus += 1
                d_cus.append(ic - t0)
                cls.append(1.0 if sc == true_sign else 0.0)
        rows.append({
            "mu_over_sigma": mu,
            "band_detect_rate": rate_band / N_DIST,
            "cusum_detect_rate": rate_cus / N_DIST,
            "band_mean_delay": float(np.mean(d_band)) if d_band else None,
            "cusum_mean_delay": float(np.mean(d_cus)) if d_cus else None,
            "band_p90_delay": float(np.quantile(d_band, 0.9)) if d_band else None,
            "cusum_p90_delay": float(np.quantile(d_cus, 0.9)) if d_cus else None,
            "cusum_class_acc": float(np.mean(cls)) if cls else None,
        })
    return rows


# ---------------------------------------------------------------- Part B
A_PLANT = 0.9
A_REF = 0.7
B_VALUES = [0.10, 0.20, 0.50, 1.00, 2.00]
B_NOMINAL = 0.50
N_B = 6
HORIZON = 120
THETA_LO, THETA_HI = -4.0, 0.0


def run_response(b, theta0, gamma, project, start=1.0):
    y = start
    y_m = start
    theta = theta0
    es, thetas = [], []
    for t in range(HORIZON):
        u = theta * y
        y = A_PLANT * y + b * u
        y_m = A_REF * y_m
        e = y - y_m
        es.append(e)
        thetas.append(theta)
        if not np.isfinite(y) or abs(y) > 1e3:
            return np.array(es + [1e3]), np.array(thetas), True
        if project:
            theta = theta - gamma * e * y / (1.0 + y * y)
            theta = float(np.clip(theta, THETA_LO, THETA_HI))
        else:
            theta = theta - gamma * e * y
    return np.array(es), np.array(thetas), False


def evaluate(b, gamma, project, theta0=0.0):
    errs, div, thetas, overs = [], 0, [], []
    for _ in range(N_B):
        es, th, bad = run_response(b, theta0, gamma, project)
        div += int(bad)
        errs.append(float(np.sqrt(np.mean(es ** 2))))
        overs.append(float(np.max(np.abs(es))))
        thetas.append(float(np.max(np.abs(th))))
    return float(np.mean(errs)), div, float(np.max(thetas)), float(np.max(overs))


def part_b():
    ideal = {b: (A_REF - A_PLANT) / b for b in B_VALUES}
    theta_nom = ideal[B_NOMINAL]
    rows = []
    for b in B_VALUES:
        for name, th0, gamma, proj in [
            ("fixed_ideal_oracle", ideal[b], 0.0, True),
            ("fixed_nominal_cal", theta_nom, 0.0, True),
            ("adaptive_proj_g4", 0.0, 4.0, True),
            ("adaptive_proj_g6", 0.0, 6.0, True),
            ("adaptive_noproj_g4", 0.0, 4.0, False),
        ]:
            e, div, mx, ov = evaluate(b, gamma, proj, theta0=th0)
            rows.append({"b": b, "method": name, "rms": e,
                         "diverged": div, "max_abs_theta": mx,
                         "max_abs_e": ov})
    return rows, ideal


def main():
    tau, k, h, far_band, far_cus = calibrate()
    a_rows = part_a(tau, k, h)
    b_rows, ideal = part_b()
    out = {
        "config": {
            "note": "1-D toy; not a robot benchmark",
            "T": T, "sigma": SIGMA, "mus": MUS, "n_clean": N_CLEAN,
            "n_dist": N_DIST, "far_target": FAR_TARGET,
            "tau": tau, "cusum_k": k, "cusum_h": h,
            "realized_clean_far_band": far_band,
            "realized_clean_far_cusum": far_cus,
            "plant_a": A_PLANT, "ref_a": A_REF,
            "b_values": B_VALUES, "b_nominal": B_NOMINAL,
            "horizon": HORIZON,
        },
        "part_a_intent_detection": a_rows,
        "part_b_adaptive": b_rows,
        "part_b_ideal_theta": {str(k): v for k, v in ideal.items()},
    }
    with open("exp/u23_iras_results.json", "w") as f:
        json.dump(out, f, indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
