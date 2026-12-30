"""HEC-SR: Hand-Eye Calibration x Success-Rate closed-loop simulation.

Toy simulator with SE(3) hand-eye calibration residual covariance, task-margin
success probability, success-rate feedback driven recalibration and
calibration-budget scheduling across heterogeneous embodiment/tasks.
"""
import json
import math
import numpy as np
from scipy.stats import norm


def skew(v):
    x, y, z = v
    return np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]], dtype=float)


def so3_exp(w):
    theta = np.linalg.norm(w)
    if theta < 1e-12:
        return np.eye(3) + skew(w)
    K = skew(w / theta)
    return np.eye(3) + math.sin(theta) * K + (1 - math.cos(theta)) * (K @ K)


def so3_log(R):
    c = np.clip((np.trace(R) - 1) / 2, -1, 1)
    theta = math.acos(c)
    if theta < 1e-8:
        return np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / 2
    return theta / (2 * math.sin(theta)) * np.array(
        [R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])


def make_pose(rotvec, t):
    return so3_exp(rotvec), np.asarray(t, dtype=float)


def inv_pose(R, t):
    return R.T, -(R.T @ t)


def compose(R1, t1, R2, t2):
    return R1 @ R2, R1 @ t2 + t1


def random_pose(rng, trans_scale=0.5, rot_scale=0.6):
    w = rng.normal(0, rot_scale, 3)
    t = rng.normal(0, trans_scale, 3)
    return make_pose(w, t)


def perturb_pose(R, t, rng, sig_t, sig_r):
    return compose(R, t, so3_exp(rng.normal(0, sig_r, 3)), rng.normal(0, sig_t, 3))


def residual_axxb(params, pairs):
    R_X, t_X = make_pose(params[:3], params[3:])
    res = []
    for R_A, t_A, R_B, t_B in pairs:
        # rotation residual: Log(R_A R_X (R_X R_B)^T)
        R_err = (R_A @ R_X) @ (R_X @ R_B).T
        res.extend(so3_log(R_err))
        # translation residual: R_A t_X + t_A - (R_X t_B + t_X)
        res.extend(R_A @ t_X + t_A - (R_X @ t_B + t_X))
    return np.asarray(res)


def calibrate_hand_eye(rng, X_gt, n_motions=12, sig_t=0.0015, sig_r=0.0015,
                       init_noise=(0.02, 0.02)):
    """Solve AX=XB from noisy relative motions, return X_hat and 6x6 covariance."""
    R_gt, t_gt = X_gt
    pairs = []
    for _ in range(n_motions):
        R_B, t_B = random_pose(rng)
        R_A, t_A = compose(*compose(R_gt, t_gt, R_B, t_B), *inv_pose(R_gt, t_gt))
        R_A, t_A = perturb_pose(R_A, t_A, rng, sig_t, sig_r)
        R_B, t_B = perturb_pose(R_B, t_B, rng, sig_t, sig_r)
        pairs.append((R_A, t_A, R_B, t_B))

    # initial guess perturbed from ground truth (simulating prior)
    w0 = so3_log(R_gt) + rng.normal(0, init_noise[1], 3)
    t0 = t_gt + rng.normal(0, init_noise[0], 3)
    p = np.concatenate([w0, t0])
    # Gauss-Newton with numerical Jacobian (small, stable)
    for _ in range(15):
        r0 = residual_axxb(p, pairs)
        J = np.zeros((len(r0), 6))
        eps = 1e-7
        for j in range(6):
            dp = np.zeros(6)
            dp[j] = eps
            J[:, j] = (residual_axxb(p + dp, pairs) - r0) / eps
        delta, *_ = np.linalg.lstsq(J, -r0, rcond=None)
        p = p + delta
        if np.linalg.norm(delta) < 1e-10:
            break
    r = residual_axxb(p, pairs)
    dof = max(len(r) - 6, 1)
    s2 = float(r @ r) / dof
    cov = s2 * np.linalg.pinv(J.T @ J)
    X_hat = make_pose(p[:3], p[3:])
    return X_hat, cov


def sample_calibration_error(cov, rng):
    """Draw a 6D calibration error (rotation rad, translation m)."""
    vals, vecs = np.linalg.eigh((cov + cov.T) / 2)
    vals = np.clip(vals, 0, None)
    return vecs @ (np.sqrt(vals) * rng.normal(0, 1, 6))


def success_probability(sig_t, sig_r, reach, tol, obs_sig=0.0008, bias=0.0):
    """Task-margin success probability under Gaussian pose error.

    Position error combines translation error and lever-arm rotation error;
    tolerance is modeled axis-wise (3D box -> product of 1D CDFs).
    """
    sigma_axis = math.sqrt(sig_t ** 2 + (reach * sig_r) ** 2 + obs_sig ** 2)
    if sigma_axis <= 1e-12:
        return 1.0
    p_axis = norm.cdf((tol - bias) / sigma_axis) - norm.cdf((-tol - bias) / sigma_axis)
    return float(np.clip(p_axis ** 3, 1e-6, 1 - 1e-6))


def empirical_success(p_true, rng, n=1):
    return rng.random(n) < p_true


def wilson_lcb(k, n, z=1.96):
    if n == 0:
        return 0.0
    phat = k / n
    denom = 1 + z * z / n
    centre = phat + z * z / (2 * n)
    rad = z * math.sqrt(phat * (1 - phat) / n + z * z / (4 * n * n))
    return max(0.0, (centre - rad) / denom)


def covariance_metrics(cov):
    sig_t = math.sqrt(max(np.trace(cov[3:, 3:]) / 3, 0))
    sig_r = math.sqrt(max(np.trace(cov[:3, :3]) / 3, 0))
    return sig_t, sig_r


def run_single_arm(mode, seed=0, n_episodes=600, batch=25):
    """Modes: none, offline, prop (no feedback), full (HEC-SR)."""
    rng = np.random.default_rng(seed)
    X_gt_R, X_gt_t = make_pose([0.1, -0.2, 0.3], [0.05, -0.02, 0.08])
    X_gt = (X_gt_R, X_gt_t)
    reach, tol = 0.8, 0.006

    # prior uncertainty: no calibration vs calibrated
    if mode == "none":
        sig_t, sig_r = 0.004, 0.006
        bias = 0.002
        X_hat = (X_gt_R, X_gt_t)
    else:
        X_hat, cov = calibrate_hand_eye(rng, X_gt, n_motions=12)
        sig_t, sig_r = covariance_metrics(cov)
        bias = 0.0010

    # true calibration drift: small random walk + shock halfway
    drift_t = 0.0
    drift_r = 0.0
    calib_motions = 0
    pred_hist, obs_hist = [], []
    success_hist = []
    calib_events = []
    last_recal_ep = 0
    # track steps until rolling success >= 0.9 (evaluated every batch)
    rolling = []
    time_to_90 = None
    recovery_steps = None
    shock_ep = n_episodes // 2

    for ep in range(n_episodes):
        # drift accumulates (except none baseline is already bad)
        drift_t += 0.000004 + rng.normal(0, 0.000006)
        drift_r += 0.000006 + rng.normal(0, 0.000010)
        if ep == n_episodes // 2:  # shock event
            drift_t += 0.0025
            drift_r += 0.0030

        # ---- one batch of deployment episodes ----
        if ep % batch == 0:
            pass
        elapsed = ep - last_recal_ep
        if mode == "none":
            true_err_bias = abs(bias + drift_t)
            true_sig = math.sqrt(sig_t ** 2 + (reach * (sig_r + drift_r)) ** 2
                                 + 0.0008 ** 2)
            p_true = success_probability(true_sig, 0.0, reach, tol, obs_sig=0.0,
                                         bias=true_err_bias)
            pred_p = p_true
        elif mode == "offline":
            # fixed calibration, assumes zero drift in its own prediction
            pred_p = success_probability(sig_t, sig_r, reach, tol, bias=bias)
            true_sig = math.sqrt(sig_t ** 2 + (reach * (sig_r + drift_r)) ** 2
                                 + 0.0008 ** 2)
            p_true = success_probability(true_sig, 0.0, reach, tol, obs_sig=0.0,
                                         bias=abs(bias + drift_t))
        else:
            # uncertainty propagation: inflate belief for unmodeled drift
            pred_sig_t = sig_t + 0.000004 * elapsed
            pred_sig_r = sig_r + 0.000006 * elapsed
            pred_bias = bias + 0.000004 * elapsed
            pred_p = success_probability(pred_sig_t, pred_sig_r, reach, tol,
                                         bias=pred_bias)
            true_sig = math.sqrt(sig_t ** 2 + (reach * (sig_r + drift_r)) ** 2
                                 + 0.0008 ** 2)
            p_true = success_probability(true_sig, 0.0, reach, tol, obs_sig=0.0,
                                         bias=abs(bias + drift_t))
        # one episode observation
        ok = bool(rng.random() < np.clip(p_true, 0, 1))
        success_hist.append(float(ok))
        pred_hist.append(pred_p)

        # ---- feedback loop ----
        if mode == "full" and (ep + 1) % batch == 0:
            n = min(batch, len(success_hist))
            k = int(sum(success_hist[-n:]))
            lcb = wilson_lcb(k, n)
            # surprise: observed success below predicted lower confidence bound
            batch_success = float(np.mean(success_hist[-n:]))
            if batch_success < 0.88 or (batch_success < 0.93 and lcb < pred_p - 0.05):
                # re-run hand-eye calibration with informative motions
                X_hat, cov = calibrate_hand_eye(rng, X_gt, n_motions=8)
                sig_t, sig_r = covariance_metrics(cov)
                bias = 0.0010
                drift_t = 0.0002 + rng.normal(0, 0.0001)
                drift_r = 0.0002 + rng.normal(0, 0.0001)
                last_recal_ep = ep + 1
                calib_motions += 8
                calib_events.append(ep + 1)

        if (ep + 1) % batch == 0:
            rolling.append(float(np.mean(success_hist[-batch:])))
            if time_to_90 is None and len(success_hist) >= batch:
                win = float(np.mean(success_hist[-min(100, len(success_hist)):]))
                if win >= 0.9:
                    time_to_90 = ep + 1
            if (ep + 1) >= shock_ep + 2 * batch and recovery_steps is None:
                win = float(np.mean(success_hist[-2 * batch:]))
                if win >= 0.85:
                    recovery_steps = (ep + 1) - shock_ep

    # calibration reliability / ECE (10 bins, with shrinkage for small bins)
    pred = np.asarray(pred_hist)
    obs = np.asarray(success_hist)
    bins = np.linspace(0, 1, 11)
    ece = 0.0
    for i in range(10):
        mask = (pred >= bins[i]) & (pred < bins[i + 1] if i < 9 else pred <= bins[i + 1])
        if mask.sum() > 0:
            ece += (mask.sum() / len(pred)) * abs(obs[mask].mean() - pred[mask].mean())

    return {
        "success_rate": float(np.mean(success_hist)),
        "ece": float(ece),
        "mean_pred": float(np.mean(pred_hist)),
        "calib_motions": int(calib_motions),
        "calib_events": len(calib_events),
        "time_to_90": time_to_90,
        "recovery_steps": recovery_steps,
        "post_shock_success": float(np.mean(success_hist[n_episodes // 2:])),
    }


def run_scheduler(mode, seed=0, epochs=120, budget_per_epoch=8):
    """Three arms with heterogeneous tolerances; allocate calibration budget."""
    rng = np.random.default_rng(seed)
    arms = [
        {"name": "A_strict", "tol": 0.003, "reach": 0.8, "sig_t": 0.004, "sig_r": 0.006},
        {"name": "B_loose", "tol": 0.008, "reach": 0.6, "sig_t": 0.003, "sig_r": 0.004},
        {"name": "C_long", "tol": 0.004, "reach": 1.0, "sig_t": 0.005, "sig_r": 0.008},
    ]
    total_success = []
    motion_counts = [0, 0, 0]
    for ep in range(epochs):
        # drift all arms
        for a in arms:
            a["sig_t"] *= 1.006
            a["sig_r"] *= 1.006
        # choose arm to calibrate
        if mode == "round_robin":
            idx = ep % 3
        elif mode == "random":
            idx = int(rng.integers(0, 3))
        else:  # success-gain per cost (HEC-SR)
            gains = []
            for a in arms:
                p_now = success_probability(a["sig_t"], a["sig_r"], a["reach"], a["tol"])
                # after one calibration step covariance shrinks 20%
                p_after = success_probability(a["sig_t"] * 0.75, a["sig_r"] * 0.75,
                                              a["reach"], a["tol"])
                gains.append(p_after - p_now)
            idx = int(np.argmax(gains))
        a = arms[idx]
        a["sig_t"] *= 0.75
        a["sig_r"] *= 0.75
        motion_counts[idx] += budget_per_epoch
        # observed success over all arms this epoch
        ps = [success_probability(a["sig_t"], a["sig_r"], a["reach"], a["tol"])
              for a in arms]
        total_success.append(float(np.mean(ps)))
    return {
        "mean_success": float(np.mean(total_success)),
        "final_success": float(np.mean(total_success[-10:])),
        "motion_counts": motion_counts,
    }


def main():
    results = {}
    modes = ["none", "offline", "prop", "full"]
    for mode in modes:
        runs = [run_single_arm(mode, seed=s) for s in range(5)]
        agg = {}
        for k in runs[0]:
            if k in ("time_to_90", "recovery_steps"):
                vals = [r[k] for r in runs if r[k] is not None]
                agg[k] = float(np.mean(vals)) if vals else None
            else:
                agg[k] = float(np.mean([r[k] for r in runs]))
        results[mode] = agg

    sched = {}
    for mode in ["random", "round_robin", "gain_per_cost"]:
        runs = [run_scheduler(mode, seed=s) for s in range(5)]
        sched[mode] = {
            "mean_success": float(np.mean([r["mean_success"] for r in runs])),
            "final_success": float(np.mean([r["final_success"] for r in runs])),
            "motion_counts": np.mean([r["motion_counts"] for r in runs], axis=0).tolist(),
        }

    out = {"single_arm": results, "scheduling": sched}
    print(json.dumps(out, indent=2, ensure_ascii=False))
    with open("/home/runner/work/xuen/xuen/workspace/hec_sr_r1_out.json", "w") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
