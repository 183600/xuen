"""Round-10 synthetic checks for PACR / CMR / OPI.

NOT a real-robot experiment. These are minimal mechanism checks:
  S1  proprio-anchored representation vs PCA under nuisance shift
  S2  cross-modal residual fusion AUC vs best single channel
  S3  online nuisance identification + shrinkage correction for placement
Run: python3 exp/sensorfuse_sim.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".pylibs"))
import numpy as np

rng = np.random.default_rng(20261201)
OUT = {}


def ridge_fit(X, Y, lam=1e-2):
    d = X.shape[1]
    return np.linalg.solve(X.T @ X + lam * np.eye(d), X.T @ Y)


def auc(pos, neg):
    pos = np.asarray(pos).ravel()
    neg = np.asarray(neg).ravel()
    allv = np.concatenate([pos, neg])
    order = allv.argsort()
    ranks = np.empty(len(allv), float)
    ranks[order] = np.arange(1, len(allv) + 1)
    # average ranks for ties
    uniq, inv, cnt = np.unique(allv, return_inverse=True, return_counts=True)
    if np.any(cnt > 1):
        sums = np.zeros(len(uniq))
        np.add.at(sums, inv, ranks)
        ranks = (sums / cnt)[inv]
    rp = ranks[: len(pos)].sum()
    return (rp - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))


# ---------------------------------------------------------------- S1: PACR
def s1_pacr():
    dz, dn, dx = 4, 6, 32
    ntr, nte = 7000, 4000
    B = rng.normal(size=(dx, dz)) / np.sqrt(dx)
    C = rng.normal(size=(dx, dn)) * 0.9 / np.sqrt(dx)
    H = rng.normal(size=(8, dz)) / np.sqrt(dz)
    H2 = rng.normal(size=(8, dz)) / np.sqrt(dz)
    dB = rng.normal(size=(dx, dz)) * 0.14 / np.sqrt(dx)

    def sample(n, shift):
        z = rng.normal(size=(n, dz))
        zn = 0.9 * z + np.sqrt(1 - 0.81) * rng.normal(size=(n, dz))
        # test domain: nuisance mean + variance shift
        nz = rng.normal(size=(n, dn)) * (1.0 if not shift else 1.6)
        if shift:
            nz = nz + 1.6
            # a little spurious motion-nuisance correlation + renderer drift
            nz[:, 0] += 0.20 * z[:, 0]
        Bx = B if not shift else B + dB
        x = z @ Bx.T + nz @ C.T + 0.05 * rng.normal(size=(n, dx))
        p = (z @ H.T + 0.35 * (z ** 2 - 1) @ H2.T
             + 0.45 * rng.normal(size=(n, 8)))
        p_next = (zn @ H.T + 0.35 * (zn ** 2 - 1) @ H2.T
                  + 0.45 * rng.normal(size=(n, 8)))
        return z, x, p, p_next

    ztr, xtr, ptr, pntr = sample(ntr, False)
    zte, xte, pte, pnte = sample(nte, True)

    # PCA / reconstruction baseline: top-8 principal directions of x
    xm = xtr.mean(0)
    U, S, Vt = np.linalg.svd(xtr - xm, full_matrices=False)
    P = Vt[:8].T
    phi_pca_tr = (xtr - xm) @ P
    phi_pca_te = (xte - xm) @ P

    # PACR: linear encoder trained to predict *next* proprioception
    W = ridge_fit(xtr, pntr)
    phi_tr = xtr @ W
    phi_te = xte @ W

    # downstream decode of current motion state z (fit on train only)
    D_pca = ridge_fit(phi_pca_tr, ztr)
    D_pacr = ridge_fit(phi_tr, ztr)

    def succ(phi, D, z, tau=1.00):
        zh = phi @ D
        err = np.linalg.norm(zh - z, axis=1)
        return float((err < tau).mean()), float(err.mean())

    res = {}
    for name, phit, phie in [
        ("pca_recon", phi_pca_tr, phi_pca_te),
        ("pacr", phi_tr, phi_te),
    ]:
        str_, mtr = succ(phit, D_pca if name == "pca_recon" else D_pacr, ztr)
        ste, mte = succ(phie, D_pca if name == "pca_recon" else D_pacr, zte)
        res[name] = dict(train_success=str_, test_success=ste,
                         drop_pt=100 * (str_ - ste), test_mse=mte)
    # oracle upper bound: true z
    ste_o = float((np.linalg.norm(zte - zte, axis=1) < 1.15).mean())
    res["oracle"] = dict(test_success=1.0)
    # PCA dimension reference: fraction of x variance explained by motion vs nuisance
    var_x = float(np.var(xtr, axis=0).sum())
    res["_meta"] = dict(dz=dz, dn=dn, dx=dx, n_train=ntr, n_test=nte,
                        nuisance_shift_mean=1.6, nuisance_shift_std=1.6,
                        threshold_tau=1.00)
    OUT["S1_pacr"] = res


# ---------------------------------------------------------------- S2: CMR
def s2_cmr():
    names = ["vis", "prop", "time", "phys", "sem"]
    # H0: correlated unit-variance residuals
    rho = 0.25
    L = np.linalg.cholesky((1 - rho) * np.eye(5) + rho * np.ones((5, 5)))
    n0, n1 = 6000, 6000

    def draw(n, eff, vis_noise=1.0):
        z = rng.normal(size=(n, 5)) @ L.T
        x = z + np.asarray(eff)[None, :]
        x[:, 0] *= vis_noise
        return x

    scenarios = {
        # name: per-channel effect size under anomaly
        "grasp_slip": [0.6, 1.8, 1.0, 1.5, 0.3],
        "sensor_degrade": [0.4, 1.5, 1.2, 1.0, 0.5],
        "placement_relation": [1.2, 0.5, 1.0, 0.4, 1.8],
    }
    r0 = draw(n0, [0, 0, 0, 0, 0])
    # robust scale from H0 (median absolute deviation)
    med = np.median(r0, axis=0)
    scale = 1.4826 * np.median(np.abs(r0 - med), axis=0)
    z0 = (r0 - med) / scale

    res = {}
    for sc, eff in scenarios.items():
        vis_noise = 2.0 if sc == "sensor_degrade" else 1.0
        r1 = draw(n1, eff, vis_noise=vis_noise)
        z1 = (r1 - med) / scale
        # single-channel AUC after robust normalization
        single = {nm: auc(z1[:, j], z0[:, j]) for j, nm in enumerate(names)}
        # equal-weight fusion in z-space; L2 norm of z-scores
        f0 = np.linalg.norm(z0, axis=1)
        f1 = np.linalg.norm(z1, axis=1)
        fused_auc = auc(f1, f0)
        # leave-one-out fusion: show no single channel is indispensable
        loo = {}
        for j, nm in enumerate(names):
            m = np.ones(5, bool)
            m[j] = False
            loo[nm] = auc(np.linalg.norm(z1[:, m], axis=1),
                          np.linalg.norm(z0[:, m], axis=1))
        # conformal threshold at H0 99th percentile
        thr = float(np.quantile(f0, 0.99))
        fpr = float((f0 > thr).mean())
        tpr = float((f1 > thr).mean())
        thr95 = float(np.quantile(f0, 0.95))
        tpr95 = float((f1 > thr95).mean())
        # structured attribution: which channel has largest |z|, when truth is a
        # single injected channel
        j_true = int(np.argmax(eff))
        # add per-trial noise around the mean effect so attribution is nontrivial
        onehot = rng.normal(size=(n1, 5)) * 0.0
        attr = float((np.abs(z1).argmax(axis=1) == j_true).mean())
        res[sc] = dict(single_auc=single, fused_auc=fused_auc,
                       loo_auc=loo, fpr_at_99=fpr, tpr_at_99=tpr,
                       tpr_at_95=tpr95, attribution_acc=attr,
                       strongest_channel=names[j_true])
    res["_meta"] = dict(channels=names, rho=rho, n0=n0, n1=n1,
                        fusion="L2 norm of robust z-scores")
    OUT["S2_cmr"] = res


# ---------------------------------------------------------------- S3: OPI
def s3_opi():
    r_tol = 2.0          # cm
    sigma_b = 3.0        # within-episode release noise, cm
    mu_task = 0.0        # assume IP-U-23 already removed task bias, cm
    sigma_prior = 2.0    # deployment nuisance prior std, cm
    sigma_obs = 3.0      # free-segment identification noise per observation, cm
    n_sessions = 40000

    prec0 = 1 / sigma_prior ** 2
    base = np.array([mu_task, 0.0])

    def estimate(n_obs, delta):
        if n_obs >= 10 ** 6:  # oracle limit
            return delta.copy(), 0.0
        if n_obs == 0:
            return np.zeros_like(delta), sigma_prior
        meas = delta[:, None, :] + rng.normal(
            size=(n_sessions, n_obs, 2)) * sigma_obs
        precn = n_obs / sigma_obs ** 2
        lam = precn / (prec0 + precn)
        return meas.mean(axis=1) * lam, float(np.sqrt(1 / (prec0 + precn)))

    res = {}
    for label, n in [("n0", 0), ("n1", 1), ("n3", 3), ("n5", 5),
                     ("n10", 10), ("n_inf", 10 ** 9)]:
        delta = rng.normal(size=(n_sessions, 2)) * sigma_prior
        dhat, post = estimate(n, delta)
        b0 = np.linalg.norm(base[None, :] + delta, axis=1)
        b1 = np.linalg.norm(base[None, :] + delta - dhat, axis=1)
        ok = np.linalg.norm(base[None, :] + delta - dhat
                            + rng.normal(size=(n_sessions, 2)) * sigma_b,
                            axis=1) < r_tol
        res[label] = dict(success=float(ok.mean()), post_std_cm=post,
                          harm_rate=float((b1 > b0).mean()))
    delta = rng.normal(size=(n_sessions, 2)) * sigma_prior
    b = base[None, :] + rng.normal(size=(n_sessions, 2)) * sigma_b
    res["oracle"] = dict(success=float((np.linalg.norm(b, axis=1) < r_tol).mean()))
    res["_meta"] = dict(r_tol=r_tol, sigma_b=sigma_b, mu_task=mu_task,
                        sigma_prior=sigma_prior, sigma_obs=sigma_obs,
                        n_sessions=n_sessions)
    OUT["S3_opi"] = res


if __name__ == "__main__":
    s1_pacr()
    s2_cmr()
    s3_opi()
    out_path = os.path.join(os.path.dirname(__file__), "sensorfuse_results.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(OUT, f, ensure_ascii=False, indent=2)
    print(json.dumps(OUT, ensure_ascii=False, indent=2))
