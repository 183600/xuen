"""Toy 2D validation for round U24: Pose-Space Domain Randomization (PSDR)
+ robustness-radius certificate + active (pivot) domain alignment.

Inspiration words: 域随机化 (domain randomization) / 末端位姿 (end-effector pose).

Controlled toy, NOT a robot benchmark. Two mechanisms are isolated:
  * coverage gap   : demos only approach from a frontal cone, so lateral /
                     backward relative poses are unsupported ("interference zone")
  * mode boundary  : expert policy has a tangential term switched on at
                     |r| = R_NEAR -> derivative discontinuity (contact analogue)

Tested claims:
  C1  Domain randomization *in relative-EEF-pose space*, with local-linear
      (Jacobian) relabeling of the synthetic poses, reduces recovery error in
      coverage gaps vs 0-order kNN; err_jac ~ O(d_nn^2), err_knn ~ O(d_nn).
  C2  A data-derived Lipschitz certificate yields a certified interference
      radius rho* (largest |delta| with <=5% of queries over tolerance).
      PSDR inflates rho* versus kNN.
  C3  Honest limit: local Lipschitz explodes at the mode boundary; there PSDR
      overshoots, so extrapolation MUST be gated.
  C4  Active domain alignment: when the interfered relative pose is outside the
      certified radius, base pivot (action.pivot) re-anchors it into the
      memorized support -> error drops, at the cost of base motion.
"""
import json
import numpy as np
from scipy.spatial import cKDTree

DT = 0.15
R_NEAR = 0.40
KAPPA = 0.8
STOP = 0.06
T_MAX = 80
CONE = 0.5          # demos approach from front cone [-CONE, CONE]
TOL = 0.10          # action-L2 tolerance for the certificate
BUDGET_B = 0.5      # max base (pivot) displacement for active alignment


def expert_action(r):
    r = np.asarray(r, dtype=float)
    base = -np.clip(r, -1.2, 1.2)
    n = np.linalg.norm(r, axis=-1) + 1e-12
    near = (n < R_NEAR).astype(float)
    tang = np.stack([-r[..., 1], r[..., 0]], axis=-1) / n[..., None]
    return base + near[..., None] * KAPPA * np.minimum(n, 1.0)[..., None] * tang


def rollout(r0):
    r = r0.copy()
    frames = []
    for _ in range(T_MAX):
        if np.linalg.norm(r) < STOP:
            break
        a = expert_action(r)
        frames.append((r.copy(), a.copy()))
        r = r + DT * a
    return frames


def build(n_ep, rng):
    R, A = [], []
    for _ in range(n_ep):
        ang = rng.uniform(-CONE, CONE)
        rad = rng.uniform(0.6, 1.6)
        r0 = np.array([np.cos(ang), np.sin(ang)]) * rad
        for rr, a in rollout(r0):
            R.append(rr); A.append(a)
    return np.array(R), np.array(A)


def knn0(tree, A, q, k=5):
    d, idx = tree.query(q, k=min(k, len(A)))
    if np.isscalar(d):
        d, idx = np.array([d]), np.array([idx])
    w = 1.0 / (d + 1e-9); w /= w.sum()
    return (A[idx] * w[:, None]).sum(0), float(d[0])


def local_linear(tree, R, A, q, k=12):
    """Weighted local affine fit around q. Returns (pred, d_nn, Lhat)."""
    d, idx = tree.query(q, k=min(k, len(A)))
    if np.isscalar(d):
        d, idx = np.array([d]), np.array([idx])
    Xn = R[idx] - q
    An = A[idx]
    w = 1.0 / (d + 1e-6); w /= w.sum()
    Sw = np.sqrt(w)[:, None]
    Xd = np.concatenate([Xn, np.ones((len(idx), 1))], axis=1)
    W, *_ = np.linalg.lstsq(Xd * Sw, An * Sw, rcond=None)
    pred = W[-1]
    # Lipschitz estimate from the (up to) 4 nearest neighbor pairs only
    m = min(5, len(idx)); Lhat = 0.0
    for i in range(m):
        for j in range(i + 1, m):
            dr = np.linalg.norm(R[idx[i]] - R[idx[j]]) + 1e-9
            da = np.linalg.norm(A[idx[i]] - A[idx[j]])
            Lhat = max(Lhat, da / dr)
    return pred, float(d[0]), float(Lhat)


def run():
    rng_c = np.random.default_rng(7)     # corpus (training demos)
    rng_q = np.random.default_rng(99)    # held-out query pool (no leakage)
    R, A = build(150, rng_c)
    tree = cKDTree(R)
    Rq, _ = build(400, rng_q)
    print("corpus frames:", len(A), " query pool:", len(Rq), flush=True)

    n_q = 2000
    qi = rng_q.integers(0, len(Rq), n_q)
    r_base = Rq[qi]

    deltas = [0.0, 0.1, 0.2, 0.4, 0.7]
    rng_g = np.random.default_rng(2024)
    cache = {}
    for d in deltas:
        ang = rng_g.uniform(0, 2 * np.pi, n_q)
        disp = d * np.stack([np.cos(ang), np.sin(ang)], axis=1)
        cache[d] = r_base - disp        # object moved by +disp -> relative -disp

    rows = []
    detail = {}
    for delta in deltas:
        rp = cache[delta]
        atrue = expert_action(rp)
        ek, ej, eg, es, dnns, Ls, gate = [], [], [], [], [], [], []
        for q, at in zip(rp, atrue):
            pk, dnn = knn0(tree, A, q, k=5)
            pj, dnn2, L = local_linear(tree, R, A, q, k=12)
            ek.append(np.linalg.norm(pk - at))
            ej.append(np.linalg.norm(pj - at))
            # certificate gate: extrapolate only if L*d_nn <= 2*TOL
            use_jac = (L * dnn) <= 2 * TOL
            eg.append(np.linalg.norm(pj - at) if use_jac else np.linalg.norm(pk - at))
            # full system: extrapolate if certified, else actively re-anchor via pivot
            if use_jac:
                es.append(np.linalg.norm(pj - at))
            else:
                _, idx = tree.query(q, k=1)
                b = R[idx] - q
                nb = np.linalg.norm(b)
                if nb > BUDGET_B and nb > 0:
                    b = b * (BUDGET_B / nb)
                q2 = q + b
                p2, _ = knn0(tree, A, q2, k=5)
                es.append(np.linalg.norm(p2 - expert_action(q2)))
            gate.append(use_jac)
            dnns.append(dnn); Ls.append(L)
        ek, ej, eg, es = map(np.array, (ek, ej, eg, es))
        dnns, Ls = np.array(dnns), np.array(Ls)
        row = {
            "delta": delta,
            "err_knn": float(ek.mean()),
            "err_jac": float(ej.mean()),
            "err_gated": float(eg.mean()),
            "err_system": float(es.mean()),
            "frac_knn_gt_tol": float(np.mean(ek > TOL)),
            "frac_jac_gt_tol": float(np.mean(ej > TOL)),
            "frac_gated_gt_tol": float(np.mean(eg > TOL)),
            "frac_system_gt_tol": float(np.mean(es > TOL)),
            "mean_nn_dist": float(dnns.mean()),
            "frac_gap_dnn_gt_0.12": float(np.mean(dnns > 0.12)),
            "mean_Lhat": float(Ls.mean()),
            "gate_accept_frac": float(np.mean(gate)),
        }
        rows.append(row); detail[delta] = dict(dnn=dnns, L=Ls, ek=ek, ej=ej)
        print(row, flush=True)
    res = {"config": {"dt": DT, "r_near": R_NEAR, "kappa": KAPPA, "cone": CONE,
                      "n_ep_corpus": 150, "n_frames": int(len(A)), "n_q": n_q,
                      "tol": TOL,
                      "note": "toy 2D translation; held-out query pool; not a robot benchmark"},
           "rows": rows}

    # ---- C1: gap-only improvement + error-vs-gap scaling ----
    d = 0.4; det = detail[d]; gap = det["dnn"] > 0.12
    res["C1_gap_improvement_delta0.4"] = {
        "n_gap": int(gap.sum()),
        "err_knn_gap": float(det["ek"][gap].mean()),
        "err_jac_gap": float(det["ej"][gap].mean()),
        "ratio_knn_over_jac": float(det["ek"][gap].mean() / max(det["ej"][gap].mean(), 1e-12)),
    }
    # scaling: pool all deltas, fit log err vs log d_nn on points with d_nn>0.05
    D = np.concatenate([detail[x]["dnn"] for x in deltas])
    EK = np.concatenate([detail[x]["ek"] for x in deltas])
    EJ = np.concatenate([detail[x]["ej"] for x in deltas])
    Lall = np.concatenate([detail[x]["L"] for x in deltas])
    m = D > 0.05
    smooth = m & (Lall < 2.5) & (D < 0.6)

    def slope(x, y):
        x = np.log(x); y = np.log(y)
        xm, ym = x.mean(), y.mean()
        return float(((x - xm) * (y - ym)).sum() / ((x - xm) ** 2).sum())
    edges = [0.05, 0.08, 0.12, 0.18, 0.27, 0.40, 0.60]
    bx, bk, bj, bn = [], [], [], []
    for lo, hi in zip(edges[:-1], edges[1:]):
        mm = smooth & (D >= lo) & (D < hi)
        if mm.sum() < 20:
            continue
        bx.append(float(D[mm].mean()))
        bk.append(float(EK[mm].mean()))
        bj.append(float(EJ[mm].mean()))
        bn.append(int(mm.sum()))
    res["C1_scaling_slope_err_vs_dnn"] = {
        "n_points": int(m.sum()),
        "bins": list(zip([round(x, 4) for x in bx], [round(y, 5) for y in bk],
                         [round(y, 5) for y in bj], bn)),
        "slope_knn_binmeans": slope(np.array(bx), np.array(bk)),
        "slope_jac_binmeans": slope(np.array(bx), np.array(bj)),
        "interpretation": "smooth region: knn ~ d_nn^1, jac ~ d_nn^2 (first-order removal)",
    }
    print("C1", res["C1_gap_improvement_delta0.4"], res["C1_scaling_slope_err_vs_dnn"], flush=True)

    # ---- C2: certified radius (largest delta with frac_gt_tol <= 5%) ----
    def cert(key):
        ok = [r["delta"] for r in rows if r[key] <= 0.05]
        return max(ok) if ok else None
    res["C2_certified_radius"] = {
        "criterion": "largest delta with frac over tol <= 5%",
        "knn": cert("frac_knn_gt_tol"),
        "jac": cert("frac_jac_gt_tol"),
        "gated_extrapolate": cert("frac_gated_gt_tol"),
        "system_psdr_plus_pivot": cert("frac_system_gt_tol"),
    }
    print("C2", res["C2_certified_radius"], flush=True)

    # ---- C3: Lipschitz by distance to object (mode boundary at R_NEAR) ----
    det0 = detail[0.0]; rad = np.linalg.norm(cache[0.0], axis=1)
    bins = [(0.0, 0.25), (0.25, 0.42), (0.42, 0.7), (0.7, 1.3)]
    c3 = []
    for lo, hi in bins:
        mm = (rad >= lo) & (rad < hi)
        if mm.sum() == 0:
            continue
        c3.append({"r_lo": lo, "r_hi": hi, "n": int(mm.sum()),
                   "mean_Lhat": float(det0["L"][mm].mean()),
                   "mean_err_knn": float(det0["ek"][mm].mean()),
                   "mean_err_jac": float(det0["ej"][mm].mean())})
    res["C3_lipschitz_by_radius"] = c3
    print("C3", c3, flush=True)

    # ---- C4: active (pivot) alignment on the gap subset ----
    d = 0.4; rp = cache[d]; gap = detail[d]["dnn"] > 0.12
    rq = rp[gap]
    e_gap_knn = np.array([np.linalg.norm(knn0(tree, A, q, k=5)[0] - expert_action(q)) for q in rq])
    e_gap_jac = np.array([np.linalg.norm(local_linear(tree, R, A, q, k=12)[0] - expert_action(q)) for q in rq])
    sweep = []
    for Bmax in [0.0, 0.1, 0.25, 0.5, 1.0]:
        e_after, moved = [], []
        for q in rq:
            _, idx = tree.query(q, k=1)
            b = R[idx] - q
            nb = np.linalg.norm(b)
            if nb > Bmax and nb > 0:
                b = b * (Bmax / nb)
            q2 = q + b
            p, _ = knn0(tree, A, q2, k=5)
            e_after.append(np.linalg.norm(p - expert_action(q2)))
            moved.append(float(np.linalg.norm(b)))
        sweep.append({"Bmax": Bmax, "err_after_align": float(np.mean(e_after)),
                      "mean_base_move": float(np.mean(moved))})
        print("C4", sweep[-1], flush=True)
    res["C4_active_alignment"] = {
        "delta": d, "n_gap": int(gap.sum()),
        "err_extrap_knn": float(e_gap_knn.mean()),
        "err_extrap_jac": float(e_gap_jac.mean()),
        "sweep": sweep,
    }
    print("C4 summary", {k: v for k, v in res["C4_active_alignment"].items() if k != "sweep"}, flush=True)

    json.dump(res, open("u24_pose_dr_results.json", "w"), indent=1)
    print("saved u24_pose_dr_results.json")


if __name__ == "__main__":
    run()
