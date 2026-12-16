#!/usr/bin/env python3
"""U43 CausalProto probe:
1) estimate action -> next-state causal gain beyond state persistence (held-out);
2) test causal forward-model residual and action-effect prototypes as online
   chunk/transition validation scores (counterfactual action-swap detection + OOD).
"""
import json, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
import numpy as np

DS = "https://datasets-server.huggingface.co/rows"
DATE = "2026-12-16"
TASKS = ["HangCup", "PlugCharger", "ZipUp", "FoldTowel",
         "RemovePinnedNote", "OrganizeTools", "FruitSorting", "ArrangeTestTubes"]
OFFSETS = [0, 400, 900, 1500]
LENGTH = 100

STATE_KEYS = ["left_arm", "right_arm", "left_ee_pose_gripper_base",
              "right_ee_pose_gripper_base", "left_gripper", "right_gripper"]
ACTION_KEYS = ["left_arm", "right_arm", "left_ee_pose_gripper_base",
               "right_ee_pose_gripper_base", "left_gripper", "right_gripper"]


def fetch(task, off):
    url = (f"{DS}?dataset=unitreerobotics%2FG1_Dex1_{task}&config=default"
           f"&split=train&offset={off}&length={LENGTH}")
    last = None
    for k in range(5):
        try:
            with urllib.request.urlopen(url, timeout=40) as r:
                return task, off, [x["row"] for x in json.load(r)["rows"]]
        except Exception as e:
            last = e
            time.sleep(1.5 * (k + 1))
    return task, off, {"error": repr(last)}


def vec(row, prefix, keys):
    out = []
    for k in keys:
        v = row[f"{prefix}.{k}"]
        out.extend(v if isinstance(v, list) else [v])
    return np.asarray(out, dtype=float)


def segments(rows):
    segs, cur, prev = [], [], None
    for r in rows:
        key = (r["task"], int(r["episode_index"]))
        fi = int(r["frame_index"])
        if prev is not None and (key != prev[0] or fi != prev[1] + 1):
            if len(cur) >= 3:
                segs.append(cur)
            cur = []
        cur.append(r)
        prev = (key, fi)
    if len(cur) >= 3:
        segs.append(cur)
    return segs


def ridge_fit(X, Y, lam=1.0):
    X = np.hstack([X, np.ones((len(X), 1))])
    P = np.eye(X.shape[1]) * lam
    P[-1, -1] = 0.0
    W = np.linalg.solve(X.T @ X + P, X.T @ Y)
    return W


def ridge_pred(W, X):
    return np.hstack([X, np.ones((len(X), 1))]) @ W


def mse(pred, y):
    return float(np.mean((pred - y) ** 2))


def auroc(scores_pos, scores_neg):
    s = np.concatenate([scores_pos, scores_neg])
    y = np.concatenate([np.zeros(len(scores_pos)), np.ones(len(scores_neg))])
    order = np.argsort(s)
    ranks = np.empty_like(order, dtype=float)
    ranks[order] = np.arange(1, len(s) + 1)
    # average ties
    for i in range(len(s)):
        pass
    pos_rank = ranks[y == 1].sum()
    npos, nneg = len(scores_neg), len(scores_pos)
    return float((pos_rank - npos * (npos + 1) / 2) / (npos * nneg))


def main():
    jobs = [(t, o) for t in TASKS for o in OFFSETS]
    raw = {}
    with ThreadPoolExecutor(max_workers=4) as ex:
        for task, off, rows in ex.map(lambda z: fetch(*z), jobs):
            raw[(task, off)] = rows
    allrows = []
    for t in TASKS:
        for o in OFFSETS:
            rows = raw[(t, o)]
            if isinstance(rows, dict):
                print("ERR", t, o, rows.get("error"))
                continue
            for r in rows:
                r["task"] = t
            allrows.extend(rows)

    segs = segments(allrows)
    # build transitions
    S, A, S1, seg_id = [], [], [], []
    for si, seg in enumerate(segs):
        Ss = np.array([vec(r, "observation.state", STATE_KEYS) for r in seg])
        Aa = np.array([vec(r, "action", ACTION_KEYS) for r in seg])
        for i in range(len(seg) - 1):
            S.append(Ss[i]); A.append(Aa[i]); S1.append(Ss[i + 1]); seg_id.append(si)
    S = np.array(S); A = np.array(A); S1 = np.array(S1); seg_id = np.array(seg_id)
    n = len(S)
    ds = S1 - S

    # train/test split by segment (stratified across tasks: hash segments)
    rng = np.random.default_rng(20261216)
    uniq = np.unique(seg_id)
    # group segments by task
    seg_task = {}
    for si, seg in enumerate(segs):
        seg_task[si] = seg[0]["task"]
    train_seg, test_seg = set(), set()
    for task in TASKS:
        ids = [si for si in uniq if seg_task[si] == task]
        rng.shuffle(ids)
        cut = max(1, int(0.6 * len(ids)))
        train_seg.update(ids[:cut])
        test_seg.update(ids[cut:])
    tr = np.array([i for i in range(n) if seg_id[i] in train_seg])
    te = np.array([i for i in range(n) if seg_id[i] in test_seg])

    # standardize using train only
    smu, sstd = S[tr].mean(0), S[tr].std(0) + 1e-8
    amu, astd = A[tr].mean(0), A[tr].std(0) + 1e-8
    dmu, dstd = ds[tr].mean(0), ds[tr].std(0) + 1e-8
    Sz = (S - smu) / sstd
    Az = (A - amu) / astd
    Dsz = (ds - dmu) / dstd

    def eval_model(name, Xtr, Ytr, Xte, Yte):
        W = ridge_fit(Xtr, Ytr)
        pred = ridge_pred(W, Xte)
        return W, mse(pred, Yte)

    lam = 5.0
    W_s, mse_persist = None, mse(np.zeros_like(Dsz[te]), Dsz[te])
    W_state, mse_state = eval_model("state", Sz[tr], Dsz[tr], Sz[te], Dsz[te])
    W_action, mse_action = eval_model("action", Az[tr], Dsz[tr], Az[te], Dsz[te])
    W_full, mse_full = eval_model("full", np.hstack([Sz[tr], Az[tr]]), Dsz[tr],
                                  np.hstack([Sz[te], Az[te]]), Dsz[te])
    # action-permuted placebo
    perm = rng.permutation(tr)
    W_perm, mse_perm = eval_model("perm", np.hstack([Sz[tr], Az[perm]]), Dsz[tr],
                                  np.hstack([Sz[te], Az[te]]), Dsz[te])
    # action permutation at test too? placebo should train on shuffled action
    def r2(m):
        return float(1.0 - m / mse_persist)

    # per-channel partial gain
    ch_names, offsets = [], []
    off = 0
    for k, sz in [("L_arm", 7), ("R_arm", 7), ("L_ee_base", 6),
                  ("R_ee_base", 6), ("L_grip", 1), ("R_grip", 1)]:
        ch_names.append(k); offsets.append((off, off + sz)); off += sz
    per_ch = {}
    for name, (a0, a1) in zip(ch_names, offsets):
        per_ch[name] = {
            "persistence_mse": float(np.mean(Dsz[te][:, a0:a1] ** 2)),
            "state_only_mse": float(np.mean((ridge_pred(W_state, Sz[te]) - Dsz[te])[:, a0:a1] ** 2)),
            "full_mse": float(np.mean((ridge_pred(W_full, np.hstack([Sz[te], Az[te]])) - Dsz[te])[:, a0:a1] ** 2)),
        }
        per_ch[name]["partial_action_gain_frac"] = float(
            1 - per_ch[name]["full_mse"] / max(per_ch[name]["state_only_mse"], 1e-12))

    # action-effect Jacobian block analysis on W_full: last 28 rows are action coefficients
    d = Sz.shape[1]
    Wa = W_full[d:d + 2 * d]  # action block rows: after state block d rows (output is d x (2d+1)? check)
    # W_full shape = (2d+1) x d ; action rows are d:2d, columns are output state dims
    action_effect = W_full[d:2 * d, :]  # rows action features, cols output dims
    blocks = {}
    # action groups map to state groups; compute diagonal group energy vs off
    a_groups = offsets
    tot = 0.0; diag = 0.0
    for ai, (a0, a1) in enumerate(a_groups):
        for si, (s0, s1) in enumerate(a_groups):
            e = float(np.sum(action_effect[a0:a1, s0:s1] ** 2))
            tot += e
            if ai == si:
                diag += e
    blocks["diag_effect_frac"] = float(diag / max(tot, 1e-12))

    # forward residuals on test
    pred_test = ridge_pred(W_full, np.hstack([Sz[te], Az[te]]))
    res_pos = np.sqrt(np.mean((pred_test - Dsz[te]) ** 2, axis=1))  # per transition RMSE

    # counterfactual action swap negatives: swap action to random other segment within same task (test set)
    test_idx = list(te)
    neg_res = []
    for i in test_idx:
        # find a random test transition from same task but different segment
        candidates = [j for j in test_idx if seg_task[seg_id[j]] == seg_task[seg_id[i]] and seg_id[j] != seg_id[i]]
        if not candidates:
            continue
        j = candidates[rng.integers(len(candidates))]
        Xn = np.hstack([Sz[i], Az[j]])
        pn = ridge_pred(W_full, Xn[None, :])[0]
        neg_res.append(float(np.sqrt(np.mean((pn - Dsz[i]) ** 2))))
    neg_res = np.array(neg_res)
    pos_for_auc = np.array([float(np.sqrt(np.mean((pred_test[k] - Dsz[te][k]) ** 2))) for k in range(len(te))])

    # prototype bank: k-means (numpy simple kmeans) on [s,a] train; prototype effect = mean Δs
    Xctx_tr = np.hstack([Sz[tr], Az[tr]])
    Xctx_te = np.hstack([Sz[te], Az[te]])
    K = 64
    km_rng = np.random.default_rng(7)
    cent = Xctx_tr[km_rng.choice(len(Xctx_tr), K, replace=False)].copy()
    for _ in range(15):
        d2 = ((Xctx_tr[:, None, :] - cent[None, :, :]) ** 2).sum(2) if False else None
        # faster chunked assign
        assign = []
        for chunk in np.array_split(Xctx_tr, 8):
            dd = ((chunk[:, None, :] - cent[None, :, :]) ** 2).sum(2)
            assign.append(dd.argmin(1))
        assign = np.concatenate(assign)
        for k in range(K):
            m = assign == k
            if m.any():
                cent[k] = Xctx_tr[m].mean(0)
    # prototype effect per cluster
    proto_eff = np.zeros((K, d))
    assign_tr = []
    for chunk in np.array_split(Xctx_tr, 8):
        dd = ((chunk[:, None, :] - cent[None, :, :]) ** 2).sum(2)
        assign_tr.append(dd.argmin(1))
    assign_tr = np.concatenate(assign_tr)
    for k in range(K):
        m = assign_tr == k
        if m.any():
            proto_eff[k] = Dsz[tr][m].mean(0)
    # test prototype score: nearest centroid effect mismatch
    def proto_score(sz, az, dz):
        x = np.hstack([sz[None, :], az[None, :]])
        dd = ((x[None, :, :] - cent[None, :, :]) if False else ((x - cent) ** 2).sum(1))
        k = int(dd.argmin())
        return float(np.sqrt(np.mean((proto_eff[k] - dz) ** 2)))
    proto_pos = np.array([proto_score(Sz[i], Az[i], Dsz[i]) for i in te])
    proto_neg = []
    for i in test_idx:
        candidates = [j for j in test_idx if seg_task[seg_id[j]] == seg_task[seg_id[i]] and seg_id[j] != seg_id[i]]
        if not candidates:
            continue
        j = candidates[rng.integers(len(candidates))]
        proto_neg.append(proto_score(Sz[i], Az[j], Dsz[i]))
    proto_neg = np.array(proto_neg)

    # threshold calibration: 90th percentile of positive residual -> FPR/detection
    def rates(pos, neg, q=0.90):
        thr = float(np.quantile(pos, q))
        return {"threshold_q90": thr,
                "false_reject_on_pos": float(np.mean(pos > thr)),
                "detect_action_swap": float(np.mean(neg > thr))}

    # cross-task OOD: train on 4 tasks, test on other 4
    tr_tasks = set(TASKS[:4]); te_tasks = set(TASKS[4:])
    tr2 = np.array([i for i in range(n) if seg_task[seg_id[i]] in tr_tasks])
    te2 = np.array([i for i in range(n) if seg_task[seg_id[i]] in te_tasks])
    if len(tr2) and len(te2):
        smu2, sstd2 = S[tr2].mean(0), S[tr2].std(0) + 1e-8
        amu2, astd2 = A[tr2].mean(0), A[tr2].std(0) + 1e-8
        dmu2, dstd2 = ds[tr2].mean(0), ds[tr2].std(0) + 1e-8
        S2 = (S - smu2) / sstd2; A2 = (A - amu2) / astd2; D2 = (ds - dmu2) / dstd2
        W2 = ridge_fit(np.hstack([S2[tr2], A2[tr2]]), D2[tr2], lam)
        pred2 = ridge_pred(W2, np.hstack([S2[te2], A2[te2]]))
        ood = {
            "train_tasks": sorted(tr_tasks), "test_tasks": sorted(te_tasks),
            "test_mse_in_ood": float(np.mean((pred2 - D2[te2]) ** 2)),
            "persistence_mse_ood": float(np.mean(D2[te2] ** 2)),
            "r2_ood": float(1 - np.mean((pred2 - D2[te2]) ** 2) / np.mean(D2[te2] ** 2)),
        }
    else:
        ood = {}

    out = {
        "probe": "U43 CausalProto action-effect + prototype validation",
        "date": DATE,
        "source": "datasets-server.huggingface.co rows, first windows",
        "tasks": TASKS, "offsets": OFFSETS,
        "n_rows": len(allrows), "n_segments": len(segs),
        "n_transitions": int(n), "train_test_transitions": [int(len(tr)), int(len(te))],
        "state_action_dims": int(d),
        "causal_gain": {
            "persistence_mse": mse_persist,
            "state_only_mse": mse_state, "state_only_r2": r2(mse_state),
            "action_only_mse": mse_action, "action_only_r2": r2(mse_action),
            "full_mse": mse_full, "full_r2": r2(mse_full),
            "action_permuted_mse": mse_perm, "action_permuted_r2": r2(mse_perm),
            "partial_action_gain_over_state_mse_frac": float(1 - mse_full / max(mse_state, 1e-12)),
            "partial_action_gain_over_state_r2_frac": float((r2(mse_full) - r2(mse_state)) / max(1 - r2(mse_state), 1e-12)),
            "per_channel": per_ch,
            "action_to_state_diag_effect_frac": blocks["diag_effect_frac"],
        },
        "causal_proto_validation": {
            "forward_residual_auroc_action_swap": auroc(pos_for_auc, neg_res),
            "forward_rates": rates(pos_for_auc, neg_res),
            "proto_residual_auroc_action_swap": auroc(proto_pos, proto_neg),
            "proto_rates": rates(proto_pos, proto_neg),
            "proto_k": K,
            "forward_pos_rmse_mean": float(pos_for_auc.mean()),
            "forward_neg_rmse_mean": float(neg_res.mean()),
            "proto_pos_rmse_mean": float(proto_pos.mean()),
            "proto_neg_rmse_mean": float(proto_neg.mean()),
        },
        "cross_task_ood": ood,
    }
    with open("/home/runner/work/xuen/xuen/workspace/exp/u43_causal_proto_probe_results.json", "w") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
