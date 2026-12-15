#!/usr/bin/env python3
"""U-B5 Level-B 机制检验：联邦学习 x 人形机器人。

三个互不依赖的合成实验，目的只是检验「机制是否成立」，不是榜单/真机证据：
  E22 FedTask    : 非 IID 任务 = 客户端；共享 backbone + 个性化 adapter vs 联合/本地。
  E23 Fed-XD     : 人形具身鸿沟；在无标签锚点上传「任务空间潜在接口」而非动作。
  E24 FedShield  : 全身安全 critic；跨任务聚合 vs 任务本地，长尾不安全动作检出力。

所有数字均为合成数据上的确定性（固定 seed）结果，用于设计取舍，不写成 arXiv 证据。
"""
import json
import os
import numpy as np

OUT = os.path.join(os.path.dirname(__file__), "ub5_fedhumanoid_results.json")


def _ridge(X, y, lam):
    d = X.shape[1]
    A = X.T @ X + lam * np.eye(d)
    return np.linalg.solve(A, X.T @ y)


# ---------------------------------------------------------------------------
# E24: Federated task personalization (shared backbone + per-task adapter)
# y_k = x . (b + delta_k); local data scarce and non-IID (different offsets).
# ---------------------------------------------------------------------------
def sim_fedtask(seeds=24, K=16, d=12, n_train=24, n_test=400, tau=1.0, lam=1.0):
    rows = {"local": [], "pooled": [], "fedper": []}
    corr = []
    for s in range(seeds):
        rng = np.random.default_rng(1000 + s)
        b = rng.normal(size=d)
        delta = rng.normal(scale=tau, size=(K, d))
        W = b[None, :] + delta
        Xtr, ytr, Xte, yte = [], [], [], []
        for k in range(K):
            Xk = rng.normal(size=(n_train, d))
            Xtr.append(Xk)
            ytr.append(Xk @ W[k] + 0.1 * rng.normal(size=n_train))
            Xt = rng.normal(size=(n_test, d))
            Xte.append(Xt)
            yte.append(Xt @ W[k] + 0.1 * rng.normal(size=n_test))

        mse_local, mse_pool, mse_fed = [], [], []

        # local-only ridge (each task its own model, few samples -> variance)
        for k in range(K):
            w = _ridge(Xtr[k], ytr[k], lam)
            mse_local.append(np.mean((Xte[k] @ w - yte[k]) ** 2))

        # pooled / FedAvg-without-personalization (one shared w)
        Xall = np.vstack(Xtr)
        yall = np.concatenate(ytr)
        wp = _ridge(Xall, yall, lam)
        for k in range(K):
            mse_pool.append(np.mean((Xte[k] @ wp - yte[k]) ** 2))

        # FedPer: shared b + local delta_k (block coordinate descent,
        # equivalent to multiple rounds of aggregate-shared / adapt-local)
        bb = np.zeros(d)
        dk = np.zeros((K, d))
        for _ in range(30):
            for k in range(K):
                r = ytr[k] - Xtr[k] @ bb
                dk[k] = _ridge(Xtr[k], r, lam)
            # aggregate the shared part from all clients
            Xa, ya = [], []
            for k in range(K):
                Xa.append(Xtr[k])
                ya.append(ytr[k] - Xtr[k] @ dk[k])
            bb = _ridge(np.vstack(Xa), np.concatenate(ya), lam)
        for k in range(K):
            mse_fed.append(np.mean((Xte[k] @ (bb + dk[k]) - yte[k]) ** 2))

        # client-drift diagnostic: ||delta_k|| vs how much personalization buys
        drift = np.linalg.norm(dk, axis=1)
        gain = np.array(mse_pool) - np.array(mse_fed)
        if drift.std() > 1e-9 and gain.std() > 1e-9:
            corr.append(float(np.corrcoef(drift, gain)[0, 1]))

        for key, arr in (("local", mse_local), ("pooled", mse_pool),
                         ("fedper", mse_fed)):
            rows[key].append((float(np.mean(arr)), float(np.max(arr))))

    out = {}
    for key, vals in rows.items():
        mean = np.array([v[0] for v in vals])
        worst = np.array([v[1] for v in vals])
        out[key] = {"mean_mse": float(mean.mean()),
                    "worst_task_mse": float(worst.mean())}
    out["drift_gain_corr"] = float(np.mean(corr)) if corr else None
    return out


# ---------------------------------------------------------------------------
# E25: Federated cross-embodiment distillation on unlabeled anchors.
# Shared latent z*=tanh(x Wz); human action linear in z (6-DoF hand),
# robot action QUADRATIC in z (morphology gap). Robot labels are scarce.
# Use abundant human client to distill z on anchors, then fit robot decoder.
# ---------------------------------------------------------------------------
def _tanh_encoder_train(X, Y, m, rng, steps=500, lr=0.1, wd=1e-4):
    n, d = X.shape
    We = rng.normal(scale=0.3, size=(m, d))
    be = np.zeros(m)
    Dh = rng.normal(scale=0.3, size=(Y.shape[1], m))
    bh = np.zeros(Y.shape[1])
    for _ in range(steps):
        P = np.tanh(X @ We.T + be)
        pred = P @ Dh.T + bh
        dPred = (pred - Y) * (2.0 / n)
        dDh = dPred.T @ P
        dbh = dPred.sum(0)
        dA = (dPred @ Dh) * (1 - P ** 2)
        dWe = dA.T @ X
        dbe = dA.sum(0)
        We -= lr * (dWe + wd * We)
        Dh -= lr * (dDh + wd * Dh)
        be -= lr * dbe
        bh -= lr * dbh
    return We, be


def _tanh_apply(X, We, be):
    return np.tanh(X @ We.T + be)


def _quad_feats(z):
    m = z.shape[1]
    cols = [z]
    for i in range(m):
        for j in range(i, m):
            cols.append((z[:, i] * z[:, j])[:, None])
    return np.hstack(cols)


def sim_fedxd(seeds=12, d=8, m=3, n_human=900, n_robot=40,
              n_anchor=250, n_test=500):
    res = {"robot_only_linear": [], "robot_only_quad": [],
           "human_action_transfer": [], "fedxd": []}
    for s in range(seeds):
        rng = np.random.default_rng(2000 + s)
        Wz = rng.normal(scale=0.7, size=(m, d))
        Ah = rng.normal(size=(6, m))          # human hand, 6-DoF
        Ar = rng.normal(size=(2, _quad_feats(
            np.zeros((1, m))).shape[1]))      # robot decoder on quad feats

        def z_of(X):
            return np.tanh(X @ Wz.T)

        def a_h_of(X):
            return z_of(X) @ Ah.T + 0.05 * rng.normal(size=(len(X), 6))

        def a_r_of(X):
            return _quad_feats(z_of(X)) @ Ar.T + 0.05 * rng.normal(
                size=(len(X), 2))

        Xh = rng.normal(size=(n_human, d))
        Yh = a_h_of(Xh)
        Xr = rng.normal(size=(n_robot, d))
        Yr = a_r_of(Xr)
        Xa = rng.normal(size=(n_anchor, d))
        Xte = rng.normal(size=(n_test, d))
        Yte = a_r_of(Xte)

        # (a) robot-only linear x->a_r
        wr = _ridge(Xr, Yr, 0.1)
        res["robot_only_linear"].append(
            float(np.mean((Xte @ wr - Yte) ** 2)))

        # (b) robot-only quadratic-in-x (misspecified, high variance)
        Qr = _quad_feats(Xr)
        wq = _ridge(Qr, Yr, 0.5)
        res["robot_only_quad"].append(
            float(np.mean((_quad_feats(Xte) @ wq - Yte) ** 2)))

        # (c) human action -> robot action transfer (linear map on actions)
        w_h = _ridge(Xh, Yh, 0.01)
        pred_h_r = Xr @ w_h
        M = _ridge(pred_h_r, Yr, 0.1)
        res["human_action_transfer"].append(
            float(np.mean((Xte @ w_h @ M - Yte) ** 2)))

        # (d) Fed-XD: human teacher latent on anchors -> global encoder
        We, be = _tanh_encoder_train(Xh, Yh, m, rng)
        z_anchor = _tanh_apply(Xa, We, be)          # shared soft interface
        Wg = _ridge(Xa, z_anchor, 1e-3).T           # global encoder (linear)
        # simplified global encoder: tanh(x Wg^T)
        def global_z(X):
            return np.tanh(X @ Wg.T)
        # robot decoder fit on scarce labels using shared interface + quad
        Dr = _ridge(_quad_feats(global_z(Xr)), Yr, 0.5)
        res["fedxd"].append(
            float(np.mean((_quad_feats(global_z(Xte)) @ Dr - Yte) ** 2)))

    return {k: {"mean_mse": float(np.mean(v)), "std": float(np.std(v))}
            for k, v in res.items()}


# ---------------------------------------------------------------------------
# E26: Federated whole-body safety critic across tasks.
# Shared margin f(s,a); each task samples states from its own region.
# Aggregating the critic exposes it to more perturbations -> better tail coverage.
# ---------------------------------------------------------------------------
def _safety_feats(s, a):
    # quadratic state/action feature map (models common balance margin)
    z = np.hstack([s, a])
    cols = [z]
    for i in range(z.shape[1]):
        for j in range(i, z.shape[1]):
            cols.append((z[:, i] * z[:, j])[:, None])
    return np.hstack(cols)


def _auroc(score, pos):
    """score: higher = safer; pos: truly safe (1) vs unsafe (0)."""
    pos = pos.astype(bool)
    if pos.all() or (~pos).all():
        return float("nan")
    order = np.argsort(score)
    ranks = np.empty(len(score))
    ranks[order] = np.arange(1, len(score) + 1)
    npos, nneg = pos.sum(), (~pos).sum()
    return float((ranks[pos].sum() - npos * (npos + 1) / 2) / (npos * nneg))


def _eer(score, safe):
    """Equal-error-rate: threshold where reject-safe == accept-unsafe."""
    pos = safe.astype(bool)
    order = np.argsort(-score)          # descending: safest first
    sc = score[order]
    pos_s = pos[order]
    npos, nneg = pos_s.sum(), (~pos_s).sum()
    if npos == 0 or nneg == 0:
        return float("nan")
    # accept top-k as safe; k from 0..N
    tp = np.cumsum(pos_s)               # safe accepted
    fp = np.cumsum(~pos_s)              # unsafe accepted
    fnr = (npos - tp) / npos            # unsafe missed / all unsafe
    fpr = fp / nneg                     # safe rejected / all safe
    idx = np.argmin(np.abs(fnr - fpr))
    return float((fnr[idx] + fpr[idx]) / 2)


def sim_fedshield(seeds=24, K=8, d=6, n_per=60, n_tail=600, reject=0.05):
    out = {"local": {"auroc": [], "eer": [], "retain_nominal": []},
           "federated": {"auroc": [], "eer": [], "retain_nominal": []}}
    for sd in range(seeds):
        rng = np.random.default_rng(3000 + sd)
        feat_dim = _safety_feats(np.zeros((1, d)), np.zeros((1, 2))).shape[1]
        w_true = rng.normal(size=feat_dim)
        offsets = rng.normal(scale=0.3, size=K)
        means = rng.normal(scale=0.6, size=(K, d))

        def sample_task(k, n, a_scale=0.6):
            s = means[k] + 0.5 * rng.normal(size=(n, d))
            a = a_scale * rng.normal(size=(n, 2))
            return s, a

        def margin(s, a):
            return _safety_feats(s, a) @ w_true

        # local critics: each task fits only its own scarce data
        local = {"auroc": [], "eer": [], "retain_nominal": []}
        local_pred = []
        for k in range(K):
            s, a = sample_task(k, n_per)
            y = (margin(s, a) - offsets[k]).clip(-1, 1)
            wc = _ridge(_safety_feats(s, a), y, 2.0)
            local_pred.append(wc)
        # federated critic: aggregate all clients' scarce data
        Fs, ys = [], []
        for k in range(K):
            s, a = sample_task(k, n_per)
            Fs.append(_safety_feats(s, a))
            ys.append((margin(s, a) - offsets[k]).clip(-1, 1))
        wf = _ridge(np.vstack(Fs), np.concatenate(ys), 0.5)

        for k in range(K):
            # nominal calibration set (safe, in-distribution)
            sn, an = sample_task(k, 400, a_scale=0.4)
            mn = margin(sn, an)
            # broad tail: all-task states + wide actions (rare perturbations)
            st = np.vstack([sample_task(j, n_tail // K, a_scale=0.9)[0]
                            for j in range(K)])
            at = 0.9 * rng.normal(size=(len(st), 2))
            mt = margin(st, at)
            unsafe = mt < offsets[k]
            safe = ~unsafe

            for name, wc in (("local", local_pred[k]), ("federated", wf)):
                score_n = _safety_feats(sn, an) @ wc
                score_t = _safety_feats(st, at) @ wc
                theta = np.quantile(score_n, reject)  # reject lowest 5% nominal
                out[name]["auroc"].append(_auroc(score_t, safe))
                out[name]["eer"].append(_eer(score_t, safe))
                out[name]["retain_nominal"].append(
                    float(np.mean(score_n >= theta)))

    return {grp: {m: float(np.nanmean(v)) for m, v in d.items()}
            for grp, d in out.items()}


def main():
    result = {
        "note": "Level-B synthetic mechanism check; NOT leaderboard/real-robot evidence",
        "E22_fedtask": sim_fedtask(),
        "E23_fedxd": sim_fedxd(),
        "E24_fedshield": sim_fedshield(),
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
