"""Synthetic mechanism check for U19: GRASP-POSE estimation x BALANCE control.

NOT benchmark evidence, NOT fitted to UniBot data.  Isolates three mechanism
questions left open by U18 (SP6B pose belief / EERCL EE control / PCSI):

  P1  EE command target is  T_ee = T_obj . g  (object pose belief T_obj from
      SP6B, relative grasp pose g from the new grasp-pose head).  Does searching
      only inside the *object* covariance (U18 behaviour) under-cover the true
      EE target?  First-order SE(3) propagation is checked against Monte-Carlo,
      then a 95% ellipsoid calibrated on the object-only covariance is applied
      to the composite targets and its coverage is measured.

  P2  Grasp candidates differ in grasp quality AND in the lean/reach + payload
      they demand.  Does quality-only selection pick grasps that violate a
      CoM/support margin, and how much does a balance-feasibility filter recover?

  P3  Does payload centering (grasp near the load's CoM) buy balance margin
      during carry relative to an off-centre grasp, and how does it scale with
      payload mass?

P1 is a mathematical check (adjoint propagation).  P2/P3 use a DECLARED linear
surrogate margin model with hand-set constants; they are sanity bounds for
design, not UniBot success rates.
"""
import json
import math
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "grasp_balance_sim_results.json")

# ---------------------------------------------------------------- SE(3) tools
def skew(w):
    return np.array([[0.0, -w[2], w[1]],
                     [w[2], 0.0, -w[0]],
                     [-w[1], w[0], 0.0]])

def so3_exp(w):
    th = np.linalg.norm(w)
    if th < 1e-10:
        return np.eye(3)
    k = w / th
    K = skew(k)
    return np.eye(3) + math.sin(th) * K + (1.0 - math.cos(th)) * (K @ K)

def so3_log(R):
    c = min(1.0, max(-1.0, (np.trace(R) - 1.0) / 2.0))
    th = math.acos(c)
    if th < 1e-10:
        return np.zeros(3)
    if abs(math.pi - th) < 1e-6:
        A = (R + np.eye(3)) / 2.0
        k = np.sqrt(np.maximum(np.diag(A), 0.0))
        return math.pi * k / (np.linalg.norm(k) + 1e-12)
    return (th / (2.0 * math.sin(th))) * np.array(
        [R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])

def se3_exp(xi):
    v, w = xi[:3], xi[3:]
    th = np.linalg.norm(w)
    R = so3_exp(w)
    if th < 1e-10:
        V = np.eye(3) + 0.5 * skew(w)
    else:
        K = skew(w)
        V = (np.eye(3) + (1.0 - math.cos(th)) / th**2 * K
             + (th - math.sin(th)) / th**3 * (K @ K))
    T = np.eye(4)
    T[:3, :3] = R
    T[:3, 3] = V @ v
    return T

def se3_log(T):
    R, t = T[:3, :3], T[:3, 3]
    w = so3_log(R)
    th = np.linalg.norm(w)
    if th < 1e-10:
        Vinv = np.eye(3) - 0.5 * skew(w)
    else:
        K = skew(w)
        a = 0.5 * th / math.tan(0.5 * th)
        Vinv = np.eye(3) - 0.5 * K + (1.0 - a) / th**2 * (K @ K)
    return np.concatenate([Vinv @ t, w])

def adjoint(T):
    R, t = T[:3, :3], T[:3, 3]
    Ad = np.zeros((6, 6))
    Ad[:3, :3] = R
    Ad[:3, 3:] = skew(t) @ R
    Ad[3:, 3:] = R
    return Ad

def make_T(R=np.eye(3), t=(0, 0, 0)):
    T = np.eye(4)
    T[:3, :3] = R
    T[:3, 3] = t
    return T

# ---------------------------------------------------------------- P1
CHI2_3_95 = 7.814727903251178

def _mahal(x, mu, S):
    d = x - mu
    return np.sqrt(np.einsum("ni,ij,nj->n", d, np.linalg.inv(S), d))

def probe_covariance(n=200000, seed=7):
    r = np.random.default_rng(seed)
    s_obj = np.array([0.010, 0.010, 0.012, 0.03, 0.03, 0.06])   # (v, w) std
    s_g   = np.array([0.008, 0.008, 0.006, 0.10, 0.10, 0.20])
    S_obj = np.diag(s_obj**2)
    S_g = np.diag(s_g**2)
    T_obj = make_T(so3_exp([0.0, 0.0, 0.7]), t=(0.42, -0.05, 0.12))
    g = make_T(so3_exp([0.0, math.pi / 2, 0.0]), t=(0.0, 0.0, -0.07))
    T_ee = T_obj @ g

    def sample(with_grasp):
        xi_o = r.multivariate_normal(np.zeros(6), S_obj, size=n)
        xi_g = (r.multivariate_normal(np.zeros(6), S_g, size=n)
                if with_grasp else np.zeros((n, 6)))
        Tobj = np.array([T_obj @ se3_exp(x) for x in xi_o])
        G = np.array([g @ se3_exp(x) for x in xi_g])
        Tee = np.einsum("nij,njk->nik", Tobj, G)
        Tinv = np.linalg.inv(T_ee)
        delta = np.array([se3_log(Tinv @ T) for T in Tee])
        return delta

    delta_obj = sample(False)
    delta_comp = sample(True)
    C_obj = np.cov(delta_obj.T, bias=True)
    C_comp = np.cov(delta_comp.T, bias=True)

    Ad = adjoint(np.linalg.inv(g))
    C_ana = Ad @ S_obj @ Ad.T + S_g

    def relerr(A, B):
        return float(np.linalg.norm(A - B) / (np.linalg.norm(B) + 1e-12))

    def trans_std(C):
        return float(math.sqrt(np.trace(C[:3, :3]) / 3.0))

    # 95% Mahalanobis ellipsoid calibrated on object-only distribution,
    # then applied to composite targets -> under-coverage if grasp noise matters
    mu = delta_comp.mean(axis=0)
    d_obj_cal = _mahal(delta_obj, delta_obj.mean(axis=0), C_obj)
    t_obj = float(np.quantile(d_obj_cal, 0.95))
    d_obj_on_comp = _mahal(delta_comp, mu, C_obj)
    coverage = float(np.mean(d_obj_on_comp <= t_obj))

    # translation-only 95% radii (isotropic approximation), same quantile
    r_obj = math.sqrt(CHI2_3_95) * trans_std(C_obj)
    r_comp = math.sqrt(CHI2_3_95) * trans_std(C_comp)
    dist = np.linalg.norm(delta_comp[:, :3], axis=1)
    miss_obj = float(np.mean(dist > r_obj))
    miss_comp = float(np.mean(dist > r_comp))

    return {
        "sigma_obj_trans_rms_m": trans_std(C_obj),
        "sigma_comp_trans_rms_m": trans_std(C_comp),
        "sigma_growth_ratio": trans_std(C_comp) / trans_std(C_obj),
        "analytic_vs_mc_relerr_obj_only_plus_grasp": relerr(C_ana - S_g, C_obj),
        "analytic_vs_mc_relerr_composite": relerr(C_ana, C_comp),
        "trans_radius95_obj_m": r_obj,
        "trans_radius95_comp_m": r_comp,
        "trans_miss_obj_radius_on_composite": miss_obj,
        "trans_miss_comp_radius_on_composite": miss_comp,
        "coverage_of_obj95_ellipsoid_on_composite": coverage,
        "declared_sigma_obj": s_obj.tolist(),
        "declared_sigma_grasp": s_g.tolist(),
    }

# ---------------------------------------------------------------- P2 / P3
M0 = 0.130         # m, nominal CoM margin at zero reach / zero payload
A_REACH = 0.20     # m margin lost per m of reach beyond neutral
B_PAY = 0.020      # m margin lost per kg payload
C_OFF = 1.2        # m margin lost per m of payload-CoM offset
M_MIN = 0.030      # m, required balance margin
Q_MIN = 0.45       # grasp-quality floor

def margin(reach, payload, offset=0.0):
    return M0 - A_REACH * reach - B_PAY * payload - C_OFF * abs(offset)

def probe_selection(episodes=200000, K=8, seed=3):
    r = np.random.default_rng(seed)
    naive_ok = naive_infeasible = bal_ok = bal_any = 0
    for _ in range(episodes):
        reach = r.uniform(0.0, 0.55, K)
        q = r.beta(2.0, 2.0, K)
        pay = r.uniform(0.1, 1.5, K)
        feas = margin(reach, pay) >= M_MIN
        good = q >= Q_MIN
        j = int(np.argmax(q))                      # quality-only baseline
        naive_infeasible += 0 if feas[j] else 1
        naive_ok += 1 if (feas[j] and good[j]) else 0
        if feas.any():                             # balance-aware filter
            bal_any += 1
            jj = int(np.argmax(np.where(feas, q, -1.0)))
            bal_ok += 1 if good[jj] else 0
    return {
        "episodes": episodes, "K_candidates": K,
        "quality_only_success": naive_ok / episodes,
        "quality_only_infeasible_rate": naive_infeasible / episodes,
        "balance_aware_success": bal_ok / episodes,
        "balance_aware_reachable_rate": bal_any / episodes,
        "success_gain_pp": 100.0 * (bal_ok - naive_ok) / episodes,
    }

def probe_centering(n=200000, seed=5):
    r = np.random.default_rng(seed)
    reach = r.uniform(0.15, 0.5, n)
    pay = r.uniform(0.1, 1.5, n)
    off = r.uniform(-0.04, 0.04, n)
    m_c = margin(reach, pay, 0.0)
    m_o = margin(reach, pay, off)
    heavy = pay > 0.8
    return {
        "mean_margin_centred_m": float(m_c.mean()),
        "mean_margin_offcentre_m": float(m_o.mean()),
        "margin_gain_centred_mm": float(1000 * (m_c - m_o).mean()),
        "violation_rate_centred": float(np.mean(m_c < M_MIN)),
        "violation_rate_offcentre": float(np.mean(m_o < M_MIN)),
        "violation_gain_pp": 100.0 * float(np.mean(m_o < M_MIN) - np.mean(m_c < M_MIN)),
        "offcentre_violation_when_heavy": float(np.mean((m_o < M_MIN)[heavy])),
        "centred_violation_when_heavy": float(np.mean((m_c < M_MIN)[heavy])),
    }

if __name__ == "__main__":
    res = {
        "date": "2026-12-13",
        "purpose": "synthetic mechanism check; not benchmark evidence",
        "constants": {
            "M0_m": M0, "A_reach": A_REACH, "B_payload": B_PAY,
            "C_offset": C_OFF, "margin_min_m": M_MIN, "quality_min": Q_MIN,
        },
        "P1_covariance_composition": probe_covariance(),
        "P2_balance_aware_selection": probe_selection(),
        "P3_payload_centering": probe_centering(),
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print(json.dumps(res, ensure_ascii=False, indent=2))
