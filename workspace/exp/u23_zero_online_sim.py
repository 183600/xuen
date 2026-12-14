#!/usr/bin/env python3
"""U23 mechanism check: zero-shot transfer (leave-one-task-out) + online
recursive-least-squares adaptation on the local UniBot state subset.

Data: exp/unibot_states/G1_Dex1_*.npz, 'contig' split (one contiguous episode
per task, 12 tasks x 800 frames).  Only proprioception / EEF pose is available
locally, so this is a MECHANISM CHECK on real state-action statistics -- NOT a
UniBot benchmark result and NOT an image/VLA experiment.

Two questions:
  Q1 (zero-shot): does an object/goal-relative representation transfer to a
     held-out task better than an absolute-pose representation?  (LOTO ridge)
  Q2 (online): can a closed-form RLS residual update improve prequential
     prediction on the unseen task, and does a trust-region projection keep it
     from diverging?  (no gradients, O(d^2) per step)

Run:
  cd workspace && PYTHONPATH=.pylibs python3 exp/u23_zero_online_sim.py
"""
import glob
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "u23_zero_online_results.json")
LAM_GRID = [1e-3, 1e-2, 1e-1, 1.0, 10.0]
RLS_FORGET = 0.995
RLS_P0 = 100.0
TRUST_RADII = [0.5, 1.0, 2.0, 4.0, float("inf")]


def load_tasks():
    data = {}
    for path in sorted(glob.glob(os.path.join(HERE, "unibot_states", "G1_Dex1_*.npz"))):
        task = os.path.basename(path)[len("G1_Dex1_"):-4]
        z = np.load(path, allow_pickle=True)
        if "contig" not in z.files:
            continue
        d = z["contig"].item()
        T = len(np.asarray(d["observation.state.left_ee_pose_gripper_base"]))
        sides = {}
        for side, key_ee, key_j, key_g, key_a in [
            ("L", "observation.state.left_ee_pose_gripper_base",
             "observation.state.left_arm", "observation.state.left_gripper",
             "action.left_ee_pose_gripper_base"),
            ("R", "observation.state.right_ee_pose_gripper_base",
             "observation.state.right_arm", "observation.state.right_gripper",
             "action.right_ee_pose_gripper_base"),
        ]:
            ee = np.asarray(d[key_ee], float)
            j = np.asarray(d[key_j], float)
            g = np.asarray(d[key_g], float).reshape(-1, 1)
            a = np.asarray(d[key_a], float)
            n = min(T, len(ee), len(j), len(g), len(a))
            goal = ee[n - 1].copy()  # demonstration endpoint = goal proxy
            sides[side] = dict(ee=ee[:n], j=j[:n], g=g[:n], a=a[:n], goal=goal)
        data[task] = sides
    return data


def build_xy(side, mode):
    ee, j, g, a, goal = (side["ee"], side["j"], side["g"],
                         side["a"], side["goal"])
    if mode == "abs":
        X = np.concatenate([ee, j, g], axis=1)
        Y = a
    elif mode == "delta":
        X = np.concatenate([ee, j, g], axis=1)
        Y = a - ee
    elif mode == "goal_rel":
        X = np.concatenate([ee - goal[None, :], j, g], axis=1)
        Y = a - ee
    else:
        raise ValueError(mode)
    return X, Y


def fit_ridge(X, Y, lam):
    mu = X.mean(0, keepdims=True)
    sd = X.std(0, keepdims=True) + 1e-9
    ymu = Y.mean(0, keepdims=True)
    ysd = Y.std(0, keepdims=True) + 1e-9
    Xs = (X - mu) / sd
    Ys = (Y - ymu) / ysd
    Xb = np.concatenate([Xs, np.ones((len(Xs), 1))], axis=1)
    A = Xb.T @ Xb + lam * np.eye(Xb.shape[1])
    theta = np.linalg.solve(A, Xb.T @ Ys)
    return dict(theta=theta, mu=mu, sd=sd, ymu=ymu, ysd=ysd)


def predict(model, X):
    Xs = (X - model["mu"]) / model["sd"]
    Xb = np.concatenate([Xs, np.ones((len(Xs), 1))], axis=1)
    return Xb @ model["theta"] * model["ysd"] + model["ymu"]


def reconstruct(side, mode, Yhat):
    if mode == "abs":
        return Yhat
    return side["ee"] + Yhat


def metrics(side, pred_abs):
    true_abs = side["a"]
    pos = np.linalg.norm(pred_abs[:, :3] - true_abs[:, :3], axis=1) * 1000.0
    ori = np.linalg.norm(pred_abs[:, 3:] - true_abs[:, 3:], axis=1)
    return float(np.sqrt(np.mean(pos ** 2))), float(np.sqrt(np.mean(ori ** 2)))


def goal_progress(side, pred_abs, tau_mm=1.0):
    """Task-relevant metric: does the predicted action move the EEF toward the
    demonstration goal?  Exact imitation is not required for zero-shot success;
    reaching the goal is.  Only frames where the true action makes > tau progress
    are counted (so passive/no-op frames do not inflate the ratio)."""
    goal = side["a"][-1, :3]
    cur = side["ee"][:, :3]
    true_next = side["a"][:, :3]
    pred_next = pred_abs[:, :3]
    d_cur = np.linalg.norm(cur - goal, axis=1)
    prog_true = d_cur - np.linalg.norm(true_next - goal, axis=1)
    prog_pred = d_cur - np.linalg.norm(pred_next - goal, axis=1)
    mask = prog_true > tau_mm / 1000.0
    if mask.sum() < 10:
        return None
    ratio = float(np.mean(prog_pred[mask]) / (np.mean(prog_true[mask]) + 1e-9))
    positive = float(np.mean(prog_pred[mask] > 0))
    return dict(progress_ratio=ratio, frac_positive=positive,
                n_active=int(mask.sum()), d_pred_mm=float(
                    np.mean(np.linalg.norm(pred_next[mask] - goal, axis=1)) * 1000),
                d_true_mm=float(
                    np.mean(np.linalg.norm(true_next[mask] - goal, axis=1)) * 1000))


def loto(data, mode, lam):
    tasks = list(data)
    pos_err, ori_err, per_task = [], [], {}
    gp_ratio, gp_pos = [], []
    for held in tasks:
        Xtr, Ytr = [], []
        for t in tasks:
            if t == held:
                continue
            for side in data[t].values():
                x, y = build_xy(side, mode)
                Xtr.append(x)
                Ytr.append(y)
        model = fit_ridge(np.concatenate(Xtr), np.concatenate(Ytr), lam)
        tp, to, tg = [], [], []
        for side in data[held].values():
            x, y = build_xy(side, mode)
            p = reconstruct(side, mode, predict(model, x))
            pe, oe = metrics(side, p)
            tp.append(pe)
            to.append(oe)
            g = goal_progress(side, p)
            if g is not None:
                tg.append(g)
        per_task[held] = dict(
            pos_rmse_mm=float(np.mean(tp)),
            ori_rmse_rad=float(np.mean(to)),
            progress_ratio=float(np.mean([g["progress_ratio"] for g in tg]))
            if tg else None,
            frac_positive=float(np.mean([g["frac_positive"] for g in tg]))
            if tg else None)
        pos_err.extend(tp)
        ori_err.extend(to)
        gp_ratio.extend([g["progress_ratio"] for g in tg])
        gp_pos.extend([g["frac_positive"] for g in tg])
    return dict(pos_rmse_mm=float(np.mean(pos_err)),
                ori_rmse_rad=float(np.mean(ori_err)),
                progress_ratio=float(np.mean(gp_ratio)) if gp_ratio else None,
                frac_positive=float(np.mean(gp_pos)) if gp_pos else None,
                per_task=per_task)


def oracle_task_specific(data, mode, lam):
    """Task-specific ridge (train and test on the same held-out task): an
    in-sample upper bound on how much of the error is task-specific residual
    that an online learner would have to absorb."""
    pos_err, ori_err, per = [], [], {}
    for held in data:
        X = np.concatenate([build_xy(s, mode)[0] for s in data[held].values()])
        Y = np.concatenate([build_xy(s, mode)[1] for s in data[held].values()])
        model = fit_ridge(X, Y, lam)
        tp, to = [], []
        for side in data[held].values():
            x, y = build_xy(side, mode)
            p = reconstruct(side, mode, predict(model, x))
            pe, oe = metrics(side, p)
            tp.append(pe)
            to.append(oe)
        per[held] = dict(pos_rmse_mm=float(np.mean(tp)),
                         ori_rmse_rad=float(np.mean(to)))
        pos_err.extend(tp)
        ori_err.extend(to)
    return dict(pos_rmse_mm=float(np.mean(pos_err)),
                ori_rmse_rad=float(np.mean(ori_err)), per_task=per)


def rls_online(data, mode, lam, held, radius):
    """Sequential prequential adaptation on the held-out task.

    theta0 comes from the other 11 tasks (zero-shot prior).  At every frame we
    predict before updating (true online protocol), then apply one RLS step.
    `radius` projects theta back into a trust region around theta0.
    """
    tasks = list(data)
    Xtr, Ytr = [], []
    for t in tasks:
        if t == held:
            continue
        for side in data[t].values():
            x, y = build_xy(side, mode)
            Xtr.append(x)
            Ytr.append(y)
    Xtr, Ytr = np.concatenate(Xtr), np.concatenate(Ytr)
    model = fit_ridge(Xtr, Ytr, lam)
    theta0 = model["theta"].copy()
    mu, sd = model["mu"], model["sd"]
    ymu, ysd = model["ymu"], model["ysd"]

    d = theta0.shape[0]
    P = RLS_P0 * np.eye(d)
    theta = theta0.copy()
    pre_pos, pre_ori = [], []
    for side in data[held].values():
        x, y = build_xy(side, mode)
        Xs = (x - mu) / sd
        Ys = (y - ymu) / ysd
        Xb = np.concatenate([Xs, np.ones((len(Xs), 1))], axis=1)
        pos_seq, ori_seq = [], []
        for t in range(len(Xb)):
            xt, yt = Xb[t], Ys[t]
            pred_std = xt @ theta
            pred = pred_std * ysd[0] + ymu[0]
            # reconstruct absolute and score
            if mode == "abs":
                p_abs = pred
            else:
                p_abs = side["ee"][t] + pred
            pe = np.linalg.norm(p_abs[:3] - side["a"][t, :3]) * 1000.0
            oe = np.linalg.norm(p_abs[3:] - side["a"][t, 3:])
            pos_seq.append(pe)
            ori_seq.append(oe)

            k = (P @ xt) / (RLS_FORGET + xt @ P @ xt)
            theta = theta + np.outer(k, (yt - pred_std))
            P = (P - np.outer(k, xt @ P)) / RLS_FORGET
            if np.isfinite(radius):
                delta = theta - theta0
                nrm = np.linalg.norm(delta)
                if nrm > radius:
                    theta = theta0 + delta * (radius / nrm)
        pre_pos.extend(pos_seq)
        pre_ori.extend(ori_seq)
    return dict(pos_rmse_mm=float(np.sqrt(np.mean(np.square(pre_pos)))),
                ori_rmse_rad=float(np.sqrt(np.mean(np.square(pre_ori)))),
                pos_head_mm=float(np.mean(pre_pos[:100])),
                pos_tail_mm=float(np.mean(pre_pos[-100:])),
                theta_shift=float(np.linalg.norm(theta - theta0)))


def main():
    data = load_tasks()
    result = {
        "note": "Mechanism check on local state subset (12 tasks x 800 frames). "
                "NOT UniBot benchmark results. No images / no VLA.",
        "tasks": list(data),
        "frames_per_task": {t: int(sum(len(s["ee"]) for s in data[t].values()))
                            for t in data},
        "Q1_zero_shot_loto": {},
        "Q1_oracle_task_specific": {},
        "Q2_online_rls": {},
    }
    # Q1: representation comparison, lambda tuned by training-side LOTO is
    # expensive; report the full grid to stay honest.
    best = {}
    for mode in ["abs", "delta", "goal_rel"]:
        result["Q1_zero_shot_loto"][mode] = {}
        for lam in LAM_GRID:
            r = loto(data, mode, lam)
            result["Q1_zero_shot_loto"][mode][f"lam={lam}"] = r
            if mode not in best or r["pos_rmse_mm"] < best[mode][1]:
                best[mode] = (lam, r["pos_rmse_mm"], r["ori_rmse_rad"])
    result["Q1_best"] = {m: dict(lam=v[0], pos_rmse_mm=v[1], ori_rmse_rad=v[2])
                         for m, v in best.items()}

    # Task-specific in-sample error quantifies the residual an online learner
    # must absorb on an unseen task.
    for mode in ["abs", "delta", "goal_rel"]:
        result["Q1_oracle_task_specific"][mode] = oracle_task_specific(
            data, mode, best[mode][0])

    # Q2: online adaptation on the best representation.
    mode = min(best, key=lambda m: best[m][1])
    lam = best[mode][0]
    result["Q2_mode"] = mode
    result["Q2_lambda"] = lam
    for radius in TRUST_RADII:
        key = "inf" if not np.isfinite(radius) else f"B={radius}"
        per = {}
        for held in data:
            per[held] = rls_online(data, mode, lam, held, radius)
        result["Q2_online_rls"][key] = dict(
            pos_rmse_mm=float(np.mean([v["pos_rmse_mm"] for v in per.values()])),
            ori_rmse_rad=float(np.mean([v["ori_rmse_rad"] for v in per.values()])),
            pos_head_mm=float(np.mean([v["pos_head_mm"] for v in per.values()])),
            pos_tail_mm=float(np.mean([v["pos_tail_mm"] for v in per.values()])),
            theta_shift=float(np.mean([v["theta_shift"] for v in per.values()])),
            per_task=per,
        )
    with open(OUT, "w") as f:
        json.dump(result, f, indent=1)
    print(json.dumps({k: v for k, v in result.items()
                      if k not in ("Q1_zero_shot_loto", "Q2_online_rls")},
                     indent=1))
    print("Q2 summary:")
    for key, v in result["Q2_online_rls"].items():
        print(f"  {key:10s} pos={v['pos_rmse_mm']:.3f}mm "
              f"head={v['pos_head_mm']:.2f} tail={v['pos_tail_mm']:.2f} "
              f"shift={v['theta_shift']:.3f}")


if __name__ == "__main__":
    main()
