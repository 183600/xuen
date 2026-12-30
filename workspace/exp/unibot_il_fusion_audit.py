"""Iteration F original audit: imitation-learning (IL) learnability + fusion tests on
the 32 official UniBot-V1 G1_Dex1 task state/action samples.

Inputs : exp/unibot_states/*.npz (official HF datasets-server rows, 30 fps)
         exp/unibot_task_info_32.json (official score steps / difficulty)
Outputs: exp/unibot_il_fusion_audit_results.json
         exp/unibot_il_fusion_audit_summary.txt

Questions:
  Q1 (IL): at a given robot state, how deterministic is the demonstrated action?
     Cross-episode nearest-neighbour action error vs global-mean baseline
     (R2_nn), kNN action dispersion, opposite-direction command rate.
  Q2 (fusion): does fusing non-parametric demo retrieval (state NN) with
     parametric BC (ridge) reduce held-out action error vs either alone?
  Q3 (chunk/phase): on contiguous official frames, action persistence horizon,
     autocorrelation and gripper event rate -> supports fixed/adaptive chunking.
"""
from __future__ import annotations

import glob
import json
from pathlib import Path

import numpy as np

EXP = Path("/home/runner/work/xuen/xuen/workspace/exp")
INFO = json.load(open(EXP / "unibot_task_info_32.json"))


def col(d, *names):
    out = []
    for n in names:
        v = np.asarray(d[n], dtype=np.float64)
        if v.ndim == 1:
            v = v[:, None]
        out.append(v)
    return np.concatenate(out, axis=1)


def state_action(d):
    s = col(
        d,
        "observation.state.left_arm",
        "observation.state.right_arm",
        "observation.state.left_gripper",
        "observation.state.right_gripper",
        "observation.state.left_ee_pose_gripper_base",
        "observation.state.right_ee_pose_gripper_base",
    )
    a = col(
        d,
        "action.left_ee_pose_gripper_base",
        "action.right_ee_pose_gripper_base",
        "action.left_gripper",
        "action.right_gripper",
    )
    ep = np.asarray(d["episode_index"], dtype=np.int64)
    fr = np.asarray(d["frame_index"], dtype=np.float64)
    ok = np.isfinite(s).all(1) & np.isfinite(a).all(1)
    return s[ok], a[ok], ep[ok], fr[ok]


def zscore(x):
    mu = x.mean(0)
    sd = x.std(0)
    sd = np.where(sd < 1e-6, 1.0, sd)
    return (x - mu) / sd, mu, sd


def task_audit(name, path):
    z = np.load(path, allow_pickle=True)
    sr, ar, epr, frr = state_action(z["random"].item())
    sc, ac, epc, frc = state_action(z["contig"].item())
    # normalize using pooled random+contig statistics (no test-label leakage for scales)
    s_all = np.vstack([sr, sc])
    a_all = np.vstack([ar, ac])
    sz, smu, ssd = zscore(s_all)
    az, amu, asd = zscore(a_all)
    S = sz[: len(sr)]
    A = az[: len(sr)]
    Sc = sz[len(sr):]
    Ac = az[len(sr):]

    D = S.shape[1]
    order = np.unique(epr)
    # pairwise squared distances between random frames (states)
    d2 = ((S[:, None, :] - S[None, :, :]) ** 2).sum(-1)
    same_ep = epr[:, None] == epr[None, :]
    d2 = np.where(same_ep, np.inf, d2)
    nn = d2.argmin(1)
    nn_ok = np.isfinite(d2[np.arange(len(S)), nn])
    q_idx = np.where(nn_ok)[0]
    nn_err = ((A[q_idx] - A[nn[q_idx]]) ** 2).mean()
    # action global variance (per-dim normalized => mean ~1)
    base_err = ((A - A.mean(0)) ** 2).mean()
    r2_nn = 1.0 - nn_err / base_err
    # negative control: constrain NN to the same binary gripper-contact mode
    # (raw state gripper cols: 14=left, 15=right)
    lc = sr[:, 14] < 2.5
    rc = sr[:, 15] < 2.5
    sig = lc.astype(int) * 2 + rc.astype(int)
    d2c = np.where(sig[:, None] == sig[None, :], d2, np.inf)
    nnc = d2c.argmin(1)
    qc = np.where(np.isfinite(d2c[np.arange(len(S)), nnc]))[0]
    contact_nn_err = ((A[qc] - A[nnc[qc]]) ** 2).mean()
    r2_nn_contact = 1.0 - contact_nn_err / base_err

    # k=5 NN action dispersion (normalized action space)
    k = min(5, len(S) - 1)
    kdisp = []
    for i in q_idx:
        row = d2[i]
        idx = np.argpartition(row, k)[:k]
        idx = idx[np.isfinite(row[idx])]
        if len(idx) < 2:
            continue
        aa = A[idx]
        pw = ((aa[:, None, :] - aa[None, :, :]) ** 2).sum(-1)
        kdisp.append(np.sqrt(pw[np.triu_indices(len(idx), 1)].mean()))
    kdisp = float(np.mean(kdisp)) if kdisp else float("nan")
    # reference: distance between random pairs from different episodes
    rng = np.random.default_rng(0)
    ref = []
    for _ in range(2000):
        i, j = rng.integers(0, len(S), 2)
        if epr[i] != epr[j]:
            ref.append(np.sqrt(((A[i] - A[j]) ** 2).sum()))
    ref = float(np.mean(ref)) if ref else float("nan")

    # command-direction ambiguity: (action_ee_pos - state_ee_pos) left/right
    # state cols: left_arm 0:7, right_arm 7:14, lg 14, rg 15,
    # left_ee 16:22, right_ee 22:28 ; action: lee 0:6, ree 6:12, lg 12, rg 13
    dl = ar[:, 0:3] - sr[:, 16:19]
    dr = ar[:, 6:9] - sr[:, 22:25]
    cosl, cosr = [], []
    for i in q_idx:
        j = nn[i]
        for d, out in ((dl, cosl), (dr, cosr)):
            na, nb = np.linalg.norm(d[i]), np.linalg.norm(d[j])
            if na > 1e-4 and nb > 1e-4:
                out.append(float(d[i] @ d[j] / (na * nb)))
    opp_l = float(np.mean(np.asarray(cosl) <= 0)) if cosl else float("nan")
    opp_r = float(np.mean(np.asarray(cosr) <= 0)) if cosr else float("nan")
    mean_cos = float(np.mean(cosl + cosr)) if (cosl or cosr) else float("nan")

    # parametric BC: ridge state->action, leave-one-episode-out with nested
    # lambda selection on the training episodes (no test-episode leakage)
    X = np.concatenate([S, np.ones((len(S), 1))], 1)
    LAMS = (0.1, 1.0, 10.0, 100.0, 1000.0)

    def fit_ridge(tr_mask, lam):
        Xt, Yt = X[tr_mask], A[tr_mask]
        return np.linalg.solve(Xt.T @ Xt + lam * np.eye(X.shape[1]), Xt.T @ Yt)

    def cv_lam(tr_mask):
        eps = [e for e in order if (tr_mask & (epr == e)).sum() > 0]
        if len(eps) < 2:
            return 10.0
        best = (1e9, 10.0)
        for lam in LAMS:
            errs = []
            for e in eps:
                inner_te = tr_mask & (epr == e)
                inner_tr = tr_mask & ~inner_te
                if inner_tr.sum() < 20:
                    continue
                W = fit_ridge(inner_tr, lam)
                errs.append(((X[inner_te] @ W - A[inner_te]) ** 2).mean())
            if errs and np.mean(errs) < best[0]:
                best = (float(np.mean(errs)), lam)
        return best[1]

    e_ridge, e_nn, e_blend, e_blend05, alphas, lams = [], [], [], [], [], []
    for e in order:
        te = epr == e
        tr = ~te
        if tr.sum() < 20 or te.sum() == 0:
            continue
        lam = cv_lam(tr)
        W = fit_ridge(tr, lam)
        pr = X[te] @ W
        # NN restricted to training episodes
        dtr = d2[np.ix_(np.where(te)[0], np.where(tr)[0])]
        j = dtr.argmin(1)
        pn = A[tr][j]
        y = A[te]
        er = ((pr - y) ** 2).mean()
        en = ((pn - y) ** 2).mean()
        e_ridge.append(er)
        e_nn.append(en)
        e_blend05.append((((0.5 * pr + 0.5 * pn) - y) ** 2).mean())
        # per-task optimal blend weight on this held-out episode (diagnostic)
        best = (1e9, 0.5)
        for al in np.linspace(0, 1, 21):
            eb = (((al * pr + (1 - al) * pn) - y) ** 2).mean()
            if eb < best[0]:
                best = (eb, float(al))
        e_blend.append(best[0])
        alphas.append(best[1])
        lams.append(lam)
    ridge_err = float(np.mean(e_ridge)) if e_ridge else float("nan")
    nn_loo_err = float(np.mean(e_nn)) if e_nn else float("nan")
    blend_err = float(np.mean(e_blend)) if e_blend else float("nan")
    blend05_err = float(np.mean(e_blend05)) if e_blend05 else float("nan")
    r2_ridge = 1.0 - ridge_err / base_err if e_ridge else float("nan")
    r2_nn_loo = 1.0 - nn_loo_err / base_err if e_nn else float("nan")
    r2_blend = 1.0 - blend_err / base_err if e_blend else float("nan")
    r2_blend05 = 1.0 - blend05_err / base_err if e_blend05 else float("nan")

    # contiguous trajectory: persistence / autocorrelation / gripper events
    pers = {}
    for lag in (1, 4, 8, 16, 32):
        errs = []
        for e in np.unique(epc):
            ix = np.where(epc == e)[0]
            if len(ix) <= lag + 1:
                continue
            # frame_index consecutive check
            a0, a1 = Ac[ix[:-lag]], Ac[ix[lag:]]
            ok = (frc[ix[lag:]] - frc[ix[:-lag]]) == lag
            errs.append(((a0[ok] - a1[ok]) ** 2).mean())
        # baseline against global mean for same pairs
        pers[lag] = float(np.mean(errs)) if errs else float("nan")

    # gripper command transitions per 100 frames
    g_events = 0
    g_frames = 0
    for e in np.unique(epc):
        ix = np.where(epc == e)[0]
        g = np.asarray(z["contig"].item()["action.gripper_controls"])[ix]
        if g.ndim == 1:
            g = g[:, None]
        g_events += int((np.abs(np.diff(g, axis=0)) > 1e-3).any(1).sum())
        g_frames += max(len(ix) - 1, 0)
    g_event_rate = float(100.0 * g_events / max(g_frames, 1))

    # lag-1 command delta magnitude relative to action std
    d1 = []
    for e in np.unique(epc):
        ix = np.where(epc == e)[0]
        if len(ix) > 1:
            ok = np.diff(frc[ix]) == 1
            if ok.any():
                d1.append(np.abs(np.diff(Ac[ix], axis=0))[ok].mean())
    smooth = float(np.mean(d1)) if d1 else float("nan")

    return dict(
        n_random=int(len(sr)), n_episodes_random=int(len(order)),
        n_contig=int(len(sc)), n_episodes_contig=int(len(np.unique(epc))),
        base_err=float(base_err),
        nn_err=float(nn_err), r2_nn=float(r2_nn),
        r2_nn_same_contact=float(r2_nn_contact),
        same_contact_coverage=float(len(qc) / max(len(S), 1)),
        knn_dispersion=kdisp, ref_pair_dispersion=ref,
        disp_ratio=float(kdisp / ref) if ref else float("nan"),
        opp_dir_left=opp_l, opp_dir_right=opp_r, mean_dir_cos=mean_cos,
        ridge_err=ridge_err, nn_loo_err=nn_loo_err, blend_err=blend_err,
        r2_ridge=float(r2_ridge), r2_nn_loo=float(r2_nn_loo),
        r2_blend=float(r2_blend),
        r2_blend05=float(r2_blend05),
        optimal_blend_alpha=float(np.mean(alphas)) if alphas else float("nan"),
        chosen_lambda=float(np.mean(lams)) if lams else float("nan"),
        persistence_mse={str(k): v for k, v in pers.items()},
        gripper_events_per_100=g_event_rate,
        lag1_delta_norm=smooth,
    )


def main():
    res = {}
    for path in sorted(glob.glob(str(EXP / "unibot_states" / "*.npz"))):
        ds = Path(path).stem
        slug = ds.replace("G1_Dex1_", "")
        tid = next(k for k, v in INFO.items() if v["en_name"] == slug)
        r = task_audit(ds, path)
        r["task_id"] = tid
        r["difficulty"] = INFO[tid]["difficulty_en"]
        r["n_score_steps"] = len(INFO[tid].get("score_steps", []))
        res[tid] = r
        print(f"{tid} {slug:22s} {r['difficulty']:6s} "
              f"R2nn={r['r2_nn']:+.2f} R2ridge={r['r2_ridge']:+.2f} "
              f"R2blend={r['r2_blend']:+.2f} disp={r['disp_ratio']:.2f} "
              f"opp={max(r['opp_dir_left'], r['opp_dir_right']):.2f} "
              f"gripEv={r['gripper_events_per_100']:.1f}", flush=True)
    (EXP / "unibot_il_fusion_audit_results.json").write_text(
        json.dumps(res, ensure_ascii=False, indent=1))

    def agg(key, pred=lambda r: True):
        v = [r[key] for r in res.values() if pred(r) and np.isfinite(r[key])]
        return float(np.mean(v)), float(np.median(v)), len(v)

    lines = []
    lines.append("== IL/FUSION AUDIT (32 tasks) ==")
    for key in ["r2_nn", "r2_nn_same_contact", "same_contact_coverage",
                "r2_ridge", "r2_nn_loo", "r2_blend", "r2_blend05", "disp_ratio",
                "opp_dir_left", "opp_dir_right", "mean_dir_cos",
                "gripper_events_per_100", "lag1_delta_norm"]:
        m, md, n = agg(key)
        lines.append(f"{key:22s} mean={m:+.3f} median={md:+.3f} n={n}")
    for lag in (1, 4, 8, 16, 32):
        vals = [r["persistence_mse"][str(lag)] for r in res.values()]
        lines.append(f"persistence_mse_lag{lag:<2d} mean={np.mean(vals):.3f} median={np.median(vals):.3f}")
    for diff in ("Easy", "Medium", "Hard"):
        m, _, n = agg("r2_nn", lambda r, d=diff: r["difficulty"] == d)
        mr, _, _ = agg("r2_ridge", lambda r, d=diff: r["difficulty"] == d)
        lines.append(f"difficulty={diff:6s} n={n:2d} R2nn={m:+.3f} R2ridge={mr:+.3f}")
    lines.append("worst R2nn tasks: " + ", ".join(
        f"{k}({v['r2_nn']:+.2f})" for k, v in sorted(res.items(), key=lambda kv: kv[1]["r2_nn"])[:6]))
    lines.append("best  R2nn tasks: " + ", ".join(
        f"{k}({v['r2_nn']:+.2f})" for k, v in sorted(res.items(), key=lambda kv: -kv[1]["r2_nn"])[:6]))
    lines.append("highest direction-opposite tasks: " + ", ".join(
        f"{k}({max(v['opp_dir_left'], v['opp_dir_right']):.2f})"
        for k, v in sorted(res.items(), key=lambda kv: -max(kv[1]["opp_dir_left"], kv[1]["opp_dir_right"]))[:6]))
    txt = "\n".join(lines)
    (EXP / "unibot_il_fusion_audit_summary.txt").write_text(txt)
    print("\n" + txt)


if __name__ == "__main__":
    main()
