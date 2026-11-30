"""Synthetic mechanism check for DVR-v22 loop certificates (round 1).

NOT benchmark evidence. We instantiate a small discrete-time closed loop
    x_{t+1} = A x_t + B u_t + w_t,   y_t = x_t,   u_t = -K x_t + probe_t
and ask whether four *dynamical* certificates separate an honest coupled
simulation from four fraud classes that can all pass per-step consistency:

  replay/static render  : outputs a canned nominal trajectory (ignores probes)
  unstable mimic        : matches short nominal rollout, but closed loop rho>1
  time-base dilation    : reported sim clock drifts against wall clock
  teleport / state reset: Gazebo sets object pose directly (free energy jump)

Certificates:
  LRL  probe gain g = ||dy|| / ||du||           (closed-loop impulse response)
  CLC  empirical contraction rate rho_hat       (Lyapunov decrease)
  GTBN time-base divergence score               (sim-clock vs wall-clock)
  PEL  energy-ledger residual max               (passivity / no free energy)
CTA: joint (Mahalanobis) test over the four oriented standardized features.
"""
import json
import os
import numpy as np
from scipy.linalg import solve_discrete_are

RNG = np.random.default_rng(20261130)
N = 4
M = 2
T = 25

blk = np.array([[0.86, -0.18], [0.18, 0.86]])
A0 = np.block([[blk, np.zeros((2, 2))], [np.zeros((2, 2)), blk]])
B = RNG.normal(0.0, 0.6, (N, M))
Q = np.eye(N)
R = 0.15 * np.eye(M)
P = solve_discrete_are(A0, B, Q, R)
K = np.linalg.solve(B.T @ P @ B + R, B.T @ P @ A0)
ACL = A0 - B @ K


def rho_of(A):
    return max(abs(np.linalg.eigvals(A - B @ K)))


def bisect_unstable(target=1.18):
    lo, hi = 1.0, 4.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if rho_of(A0 * mid) < target:
            lo = mid
        else:
            hi = mid
    return A0 * (0.5 * (lo + hi))


ABAD = bisect_unstable()


def simulate(A, x0, probe=None, jump=0.0, p_jump=0.0, noise=0.0, rng=None):
    rng = rng or RNG
    x = x0.copy()
    X = [x.copy()]
    res = []
    for t in range(T):
        u = -K @ x
        if probe is not None:
            u = u + probe[t]
        work = 2.0 * float(x @ (B @ u))
        xn = A @ x + B @ u
        if noise:
            xn = xn + noise * rng.normal(size=N)
        if jump and rng.random() < p_jump:
            xn = xn + jump * rng.normal(size=N)
        res.append(float(xn @ xn - x @ x - work))
        x = xn
        X.append(x.copy())
    return np.asarray(X), np.asarray(res)


def lrl_gain(A, honest=True, replay=False, rng=None):
    rng = rng or RNG
    x0 = rng.normal(0.0, 0.2, N)
    delta = np.zeros((T, M))
    direction = rng.normal(size=M)
    direction /= np.linalg.norm(direction)
    delta[5:8] = 0.30 * direction
    Xb, _ = simulate(A, x0, None, rng=rng)
    if replay:
        Xp = Xb
    else:
        Xp, _ = simulate(A, x0, delta, rng=rng)
    return float(np.linalg.norm(Xp - Xb) / np.linalg.norm(delta))


def clc_rho(A, replay=False, jump=0.0, p_jump=0.0, rng=None):
    rng = rng or RNG
    x0 = rng.normal(0.0, 0.2, N)
    dx = rng.normal(0.0, 0.3, N)
    X_ref, _ = simulate(A, x0, None, rng=rng)
    if replay:
        X = X_ref
    else:
        X, _ = simulate(A, x0 + dx, None, jump=jump, p_jump=p_jump, rng=rng)
    n0 = np.linalg.norm(X[0]) + 1e-12
    nT = np.linalg.norm(X[-1]) + 1e-12
    return float((nT / n0) ** (1.0 / T))


def gtbn_score(dilation=0.0, rng=None):
    rng = rng or RNG
    e = rng.normal(0.0, 0.01, T) + dilation
    return float(np.max(np.abs(np.cumsum(e))) / T)


def pel_score(A, replay=False, jump=0.0, p_jump=0.0, rng=None):
    rng = rng or RNG
    x0 = rng.normal(0.0, 0.2, N)
    _, res = simulate(A, x0, None, jump=jump, p_jump=p_jump, rng=rng)
    return float(np.max(res))


def feats(A, kind, rng=None):
    if kind == "honest":
        return [lrl_gain(A, rng=rng), clc_rho(A, rng=rng),
                gtbn_score(rng=rng), pel_score(A, rng=rng)]
    if kind == "replay":
        return [lrl_gain(A, replay=True, rng=rng), clc_rho(A, replay=True, rng=rng),
                gtbn_score(rng=rng), pel_score(A, replay=True, rng=rng)]
    if kind == "unstable":
        return [lrl_gain(A, rng=rng), clc_rho(A, rng=rng),
                gtbn_score(rng=rng), pel_score(A, rng=rng)]
    if kind == "timebase":
        return [lrl_gain(A, rng=rng), clc_rho(A, rng=rng),
                gtbn_score(dilation=0.06, rng=rng), pel_score(A, rng=rng)]
    if kind == "teleport":
        return [lrl_gain(A, rng=rng), clc_rho(A, jump=0.35, p_jump=0.12, rng=rng),
                gtbn_score(rng=rng), pel_score(A, jump=0.35, p_jump=0.12, rng=rng)]
    raise ValueError(kind)


def collect(kind, A, n, rng):
    return np.array([feats(A, kind, rng) for _ in range(n)])


hon = collect("honest", A0, 2000, RNG)
# oriented features: positive = anomalous
def orient(F):
    Z = np.empty_like(F)
    Z[:, 0] = (np.median(hon[:, 0]) - F[:, 0]) / (np.std(hon[:, 0]) + 1e-12)
    for j in (1, 2, 3):
        Z[:, j] = (F[:, j] - np.median(hon[:, j])) / (np.std(hon[:, j]) + 1e-12)
    return Z

Zhon = orient(hon)
mu = Zhon.mean(0)
C = np.cov(Zhon.T)
Cinv = np.linalg.inv(C)
def maha(Z):
    D = Z - mu
    return np.einsum("ij,jk,ik->i", D, Cinv, D)

m_hon = maha(Zhon)
tau = np.quantile(Zhon, 0.997, axis=0)          # per-check ~0.3% FPR
tau_joint = np.quantile(m_hon, 0.99)            # joint 1% FPR

classes = {
    "replay": A0, "unstable": ABAD, "timebase": A0, "teleport": A0,
}
table = {}
for kind, A in classes.items():
    F = collect(kind, A, 2000, RNG)
    Z = orient(F)
    per = (Z > tau).mean(0)
    joint = float((maha(Z) > tau_joint).mean())
    union = float(np.any(Z > tau, axis=1).mean())
    table[kind] = {
        "LRL": round(float(per[0]), 4), "CLC": round(float(per[1]), 4),
        "GTBN": round(float(per[2]), 4), "PEL": round(float(per[3]), 4),
        "CTA": round(joint, 4), "union": round(union, 4),
    }

summary = {
    "config": {
        "harness": "discrete LQR closed loop, n=4, m=2, T=25",
        "rho_nominal": round(rho_of(A0), 4),
        "rho_unstable": round(rho_of(ABAD), 4),
        "honest_trials": 2000, "attack_trials": 2000,
        "per_check_threshold": "empirical 99.7th percentile (oriented z)",
        "joint_threshold_chi2_df4_99pct": round(float(tau_joint), 4),
    },
    "honest_fpr": {
        "LRL": round(float((Zhon[:, 0] > tau[0]).mean()), 4),
        "CLC": round(float((Zhon[:, 1] > tau[1]).mean()), 4),
        "GTBN": round(float((Zhon[:, 2] > tau[2]).mean()), 4),
        "PEL": round(float((Zhon[:, 3] > tau[3]).mean()), 4),
        "CTA": round(float((m_hon > tau_joint).mean()), 4),
    },
    "tpr": table,
}
print(json.dumps(summary, indent=2, ensure_ascii=False))
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "loopcert_results.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump(summary, f, indent=2, ensure_ascii=False)
