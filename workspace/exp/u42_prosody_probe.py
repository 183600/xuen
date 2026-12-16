#!/usr/bin/env python3
"""U42 GraspProsody semi-synthetic probe (cached real demo slices + injected perturbations).

Uses exp/duo_rows_cache (first 3000 frames per task, 15 tasks available; here 5 tasks)
to compute kinematic/contact "prosody" windows from real successful demonstrations.
Then injects synthetic perturbations (hesitation, slip, impulse, post-success retreat)
and tests whether a PCA reconstruction-error prosody detector separates them from
held-out real windows. This is NOT benchmark evidence; perturbations are synthetic.
"""
import json, os, re, math, random
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "duo_rows_cache")
TASKS = ["PlugCharger", "PlugInEthernet", "DisconnectEthernet", "ZipUp", "Unlock"]
W = 30          # 1 s prosody window
STRIDE = 15
DT = 1.0 / 30.0

def load_task(task):
    eps = {}
    for p in range(0, 3000, 100):
        path = os.path.join(CACHE, f"{task}_{p}.json")
        if not os.path.exists(path):
            continue
        d = json.load(open(path, encoding="utf-8"))
        for item in d["rows"]:
            r = item["row"]
            ep = int(r["episode_index"])
            eps.setdefault(ep, []).append(r)
    for ep in eps:
        eps[ep].sort(key=lambda r: int(r["frame_index"]))
    return eps

def rpy_diff(a, b):
    # a,b: rpy arrays; wrap to [-pi,pi]
    d = b - a
    return (d + math.pi) % (2 * math.pi) - math.pi

def episode_signals(rows):
    n = len(rows)
    if n < W + 2:
        return None
    L = np.zeros((n, 6)); R = np.zeros((n, 6)); gL = np.zeros(n); gR = np.zeros(n)
    qL = np.zeros((n, 7)); qR = np.zeros((n, 7)); aL = np.zeros((n, 7)); aR = np.zeros((n, 7))
    for i, r in enumerate(rows):
        L[i] = r["observation.state.left_ee_pose_gripper_base"]
        R[i] = r["observation.state.right_ee_pose_gripper_base"]
        gL[i] = float(r["observation.state.left_gripper"])
        gR[i] = float(r["observation.state.right_gripper"])
        qL[i] = r["observation.state.left_arm"]
        qR[i] = r["observation.state.right_arm"]
        if "action.left_arm" in r:
            aL[i] = r["action.left_arm"]; aR[i] = r["action.right_arm"]
    # linear velocities (m/s) from positions
    vL = np.diff(L[:, :3], axis=0) / DT
    vR = np.diff(R[:, :3], axis=0) / DT
    # angular velocities (rad/s) from rpy
    wL = np.array([rpy_diff(L[i, 3:], L[i+1, 3:]) / DT for i in range(n-1)])
    wR = np.array([rpy_diff(R[i, 3:], R[i+1, 3:]) / DT for i in range(n-1)])
    # joint velocities
    jvL = np.diff(qL, axis=0) / DT; jvR = np.diff(qR, axis=0) / DT
    # gripper velocity
    gvL = np.diff(gL) / DT; gvR = np.diff(gR) / DT
    # align to n-1
    speedL = np.linalg.norm(vL, axis=1); speedR = np.linalg.norm(vR, axis=1)
    accL = np.linalg.norm(np.diff(vL, axis=0) / DT, axis=1)
    accR = np.linalg.norm(np.diff(vR, axis=0) / DT, axis=1)
    jerkL = np.linalg.norm(np.diff(vL, n=2, axis=0) / (DT**2), axis=1) if n > 3 else np.zeros(1)
    jerkR = np.linalg.norm(np.diff(vR, n=2, axis=0) / (DT**2), axis=1) if n > 3 else np.zeros(1)
    # residual control effort proxy
    resL = np.linalg.norm(aL - qL, axis=1); resR = np.linalg.norm(aR - qR, axis=1)
    # pad to common length n-2 for accel/jerk arrays
    m = min(len(speedL), len(speedR), len(accL), len(accR), len(jerkL), len(jerkR),
            len(gvL), len(gvR), len(resL)-0, len(vL), len(wL))
    return {
        "speedL": speedL[:m], "speedR": speedR[:m],
        "wL": np.linalg.norm(wL, axis=1)[:m], "wR": np.linalg.norm(wR, axis=1)[:m],
        "accL": accL[:m], "accR": accR[:m], "jerkL": jerkL[:m], "jerkR": jerkR[:m],
        "gvL": gvL[:m], "gvR": gvR[:m], "gL": gL[:m], "gR": gR[:m],
        "resL": resL[:m], "resR": resR[:m], "m": m,
    }

def window_features(sig, start):
    sl = lambda k: sig[k][start:start+W]
    spL, spR = sl("speedL"), sl("speedR")
    acL, acR = sl("accL"), sl("accR")
    jkL, jkR = sl("jerkL"), sl("jerkR")
    gvL, gvR = sl("gvL"), sl("gvR")
    wL, wR = sl("wL"), sl("wR")
    gL, gR = sl("gL"), sl("gR")
    resL, resR = sl("resL"), sl("resR")
    speed = np.concatenate([spL, spR]); acc = np.concatenate([acL, acR])
    jerk = np.concatenate([jkL, jkR]); gv = np.abs(np.concatenate([gvL, gvR]))
    ang = np.concatenate([wL, wR]); res = np.concatenate([resL, resR])
    pause = np.mean(speed < 0.01)
    # coordination: correlation of left/right speed if variance > 0
    if spL.std() > 1e-6 and spR.std() > 1e-6:
        corr = float(np.corrcoef(spL, spR)[0, 1])
    else:
        corr = 0.0
    # gripper activity: closing vs opening
    gclose = float(np.mean(np.concatenate([gvL, gvR]) < -0.05))
    gopen = float(np.mean(np.concatenate([gvL, gvR]) > 0.05))
    return np.array([
        np.mean(speed), np.std(speed), np.max(speed),
        np.mean(acc), np.std(acc), np.max(acc),
        np.mean(jerk), np.std(jerk), np.percentile(jerk, 95),
        np.mean(gv), np.max(gv), gclose, gopen,
        np.mean(ang), np.max(ang),
        np.mean(res), np.max(res),
        pause, corr,
        float(np.mean(gL)), float(np.mean(gR)),
    ], dtype=np.float64)

FEAT_NAMES = [
    "speed_mean", "speed_std", "speed_max", "acc_mean", "acc_std", "acc_max",
    "jerk_mean", "jerk_std", "jerk_p95", "gv_mean", "gv_max", "g_close_frac",
    "g_open_frac", "ang_mean", "ang_max", "res_mean", "res_max", "pause_frac",
    "lr_corr", "gL_mean", "gR_mean"
]

def perturb_rows(rows, kind, rng):
    """Return modified copy of rows with synthetic perturbation injected."""
    out = [dict(r) for r in rows]
    n = len(out)
    if n < W + 10:
        return out
    if kind == "hesitation":
        # 0.4 s freeze mid-episode (positions, grippers held)
        i0 = rng.randint(max(1, n//3), max(2, 2*n//3))
        for i in range(i0, min(n, i0 + 12)):
            for k in ["observation.state.left_ee_pose_gripper_base",
                      "observation.state.right_ee_pose_gripper_base",
                      "observation.state.left_gripper",
                      "observation.state.right_gripper",
                      "observation.state.left_arm",
                      "observation.state.right_arm"]:
                out[i][k] = out[i0][k]
    elif kind == "slip":
        # after a gripper closing (gripper decreasing), reopen one gripper and retreat EE
        closes = [i for i in range(1, n) if float(out[i]["observation.state.right_gripper"]) < float(out[i-1]["observation.state.right_gripper"]) - 0.05]
        i0 = closes[len(closes)//2] if closes else n//2
        for j, i in enumerate(range(i0, min(n, i0 + 12))):
            frac = (j + 1) / 12.0
            r = out[i]
            r["observation.state.right_gripper"] = float(r["observation.state.right_gripper"]) + 0.5 * frac
            ee = list(r["observation.state.right_ee_pose_gripper_base"])
            ee[0] -= 0.03 * frac
            r["observation.state.right_ee_pose_gripper_base"] = ee
    elif kind == "impulse":
        # 2-frame EE impulse -> large acceleration/jerk
        i0 = rng.randint(max(1, n//4), max(2, 3*n//4))
        for i in range(i0, min(n, i0 + 2)):
            r = out[i]
            ee = list(r["observation.state.left_ee_pose_gripper_base"])
            ee[0] += 0.04 if i == i0 else -0.02
            ee[2] += 0.03 if i == i0 else 0.0
            r["observation.state.left_ee_pose_gripper_base"] = ee
    elif kind == "post_success":
        # last 30%: object/EE retreat + gripper opening (successful state disturbed)
        i0 = max(1, int(0.7 * n))
        for j, i in enumerate(range(i0, n)):
            frac = min(1.0, (j + 1) / 12.0)
            r = out[i]
            ee = list(r["observation.state.right_ee_pose_gripper_base"])
            ee[0] -= 0.04 * frac
            r["observation.state.right_ee_pose_gripper_base"] = ee
            r["observation.state.right_gripper"] = float(r["observation.state.right_gripper"]) + 0.4 * frac
    return out

def main():
    random.seed(0); np.random.seed(0)
    rng = random.Random(0)
    episodes = {}
    for t in TASKS:
        eps = load_task(t)
        episodes[t] = eps
        print(t, "episodes", len(eps), "frames", sum(len(v) for v in eps.values()))
    # Build windows
    good = []
    meta = []
    for t in TASKS:
        for ep, rows in episodes[t].items():
            sig = episode_signals(rows)
            if sig is None:
                continue
            m = sig["m"]
            for s in range(0, m - W, STRIDE):
                good.append(window_features(sig, s))
                meta.append((t, ep, s))
    good = np.asarray(good)
    print("good windows", good.shape)
    # split by episode (hash deterministic)
    train_mask = np.array([(hash((m[0], m[1])) % 5) != 0 for m in meta])
    train, test = good[train_mask], good[~train_mask]
    test_meta = [m for m, keep in zip(meta, ~train_mask) if keep]
    # standardize on train
    mu = train.mean(axis=0); sd = train.std(axis=0) + 1e-8
    Ztr = (train - mu) / sd; Zte = (test - mu) / sd
    # PCA k=8 via SVD
    k = 8
    U, S, Vt = np.linalg.svd(Ztr, full_matrices=False)
    P = Vt[:k].T
    def score(Z):
        R = Z - (Z @ P) @ P.T
        return np.sum(R * R, axis=1)
    str_ = score(Ztr); ste = score(Zte)
    thr = float(np.percentile(str_, 95))
    fpr = float(np.mean(ste > thr))
    print("PCA k", k, "train threshold", thr, "held-out FPR@thr", fpr)
    # Perturbed windows: for each task, sample episodes, inject, compute windows overlapping perturbation
    pert_results = {}
    for kind in ["hesitation", "slip", "impulse", "post_success"]:
        scores = []
        for t in TASKS:
            eps = episodes[t]
            ep_ids = list(eps.keys())
            rng2 = random.Random(12345)
            for ep in ep_ids:
                rows = eps[ep]
                mod = perturb_rows(rows, kind, rng2)
                # only keep if modified; compare raw window features
                sig = episode_signals(mod)
                if sig is None: continue
                m = sig["m"]
                # take windows in altered region: for simplicity all windows, but mark changed
                # detect change by comparing to original rows
                orig = rows
                changed = [i for i in range(min(len(rows), len(mod))) if rows[i] != mod[i]]
                if not changed: continue
                lo = max(0, min(changed) - 1); hi = min(m - W, max(changed) + 1)
                for s in range(lo, max(lo+1, hi), STRIDE):
                    if s + W > m: break
                    f = window_features(sig, s)
                    scores.append(float(score(((f - mu) / sd)[None, :])[0]))
        scores = np.array(scores)
        det = float(np.mean(scores > thr)) if len(scores) else 0.0
        # AUC vs held-out good via Mann-Whitney
        all_scores = np.concatenate([ste, scores])
        labels = np.concatenate([np.zeros(len(ste)), np.ones(len(scores))])
        order = np.argsort(all_scores)
        ranks = np.empty_like(order, dtype=float)
        ranks[order] = np.arange(1, len(all_scores) + 1)
        n1 = labels.sum(); n0 = len(labels) - n1
        auc = (ranks[labels == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0) if n1 and n0 else 0.0
        pert_results[kind] = {
            "n_windows": int(len(scores)),
            "detection_rate_at_train95": det,
            "auc_vs_heldout_good": float(auc),
            "score_median": float(np.median(scores)) if len(scores) else 0.0,
            "score_p95": float(np.percentile(scores, 95)) if len(scores) else 0.0,
        }
        print(kind, pert_results[kind])
    # feature stats by task for prosody lexicon
    task_stats = {}
    for t in TASKS:
        idx = [i for i, m in enumerate(meta) if m[0] == t]
        X = good[idx]
        task_stats[t] = {
            "n_windows": int(len(X)),
            "speed_mean": float(np.mean(X[:, 0])),
            "jerk_p95_mean": float(np.mean(X[:, 8])),
            "gv_max_mean": float(np.mean(X[:, 10])),
            "pause_frac_mean": float(np.mean(X[:, 17])),
            "lr_corr_mean": float(np.mean(X[:, 18])),
        }
    out = {
        "probe": "U42 GraspProsody semi-synthetic probe (cached real demos + synthetic perturbations)",
        "date": "2026-12-16",
        "tasks": TASKS,
        "window_frames": W,
        "stride": STRIDE,
        "dt": DT,
        "feature_names": FEAT_NAMES,
        "n_episodes": {t: len(episodes[t]) for t in TASKS},
        "n_windows": int(len(good)),
        "n_train": int(train_mask.sum()),
        "n_test": int((~train_mask).sum()),
        "pca_k": k,
        "threshold_train_p95": thr,
        "heldout_good_fpr_at_thr": fpr,
        "heldout_good_score_median": float(np.median(ste)),
        "perturbations": pert_results,
        "task_stats": task_stats,
        "note": "Semi-synthetic mechanism check only; perturbations are injected, not benchmark failures. Cached rows are first 3000 frames per task, not full episodes.",
    }
    path = os.path.join(HERE, "u42_prosody_probe_results.json")
    json.dump(out, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("wrote", path)

if __name__ == "__main__":
    main()
