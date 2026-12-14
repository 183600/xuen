#!/usr/bin/env python3
"""U22 motion-prior / pretraining evidence on the local Unibot state subset.

Reads exp/unibot_states/G1_Dex1_*.npz (12 tasks x {random,contig}) and reports
the quantities used in the U22 round: action-state lead, open-loop drift,
increment autocorrelation (effective horizon), jerk, and torso/waist usage.

Run:
  PYTHONPATH=.pylibs python3 exp/u22_motion_prior_stats.py
"""
import glob
import json
import os

import numpy as np

HORIZONS = [1, 2, 3, 5, 8, 10, 15, 20, 30, 45, 60]
AUTOCORR_LAGS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 20, 30, 45, 60]
LEAD_RANGE = range(-10, 11)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "u22_motion_prior_stats.json")


def _pct(x, q):
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    return float(np.percentile(x, q)) if x.size else float("nan")


def _autocorr(x, max_lag):
    x = np.asarray(x, dtype=float)
    x = x - x.mean(axis=0, keepdims=True)
    den = float((x * x).sum())
    if den <= 0 or len(x) < max_lag + 2:
        return [float("nan")] * (max_lag + 1)
    out = []
    for lag in range(max_lag + 1):
        if lag == 0:
            out.append(1.0)
        elif lag >= len(x):
            out.append(float("nan"))
        else:
            out.append(float((x[:-lag] * x[lag:]).sum() / den))
    return out


def _lead(A, S):
    """Frame lead l minimizing median ||A[t] - S[t+l]||."""
    best = (0, float("inf"))
    for lag in LEAD_RANGE:
        if lag >= 0:
            a, s = A[:len(A) - lag, :3], S[lag:, :3]
        else:
            a, s = A[-lag:, :3], S[:len(S) + lag, :3]
        n = min(len(a), len(s))
        if n < 10:
            continue
        err = float(np.median(np.linalg.norm(a[:n] - s[:n], axis=1)))
        if err < best[1]:
            best = (lag, err)
    return best


def main():
    arms = []
    leads = []
    per_task = {}
    hold = {k: [] for k in HORIZONS}
    lin = {k: [] for k in HORIZONS}
    state_hold = {k: [] for k in HORIZONS}
    inc_ac = {k: [] for k in AUTOCORR_LAGS}
    body = []
    coord = []
    tasks = 0

    for path in sorted(glob.glob(os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "unibot_states", "G1_Dex1_*.npz"))):
        task = os.path.basename(path)[len("G1_Dex1_"):-4]
        z = np.load(path, allow_pickle=True)
        tasks += 1
        for split in z.files:
            d = z[split].item()

            def g(key):
                return np.asarray(d.get(key, []), dtype=float)

            for side, ak, sk in [
                ("L", "action.left_ee_pose_gripper_base",
                 "observation.state.left_ee_pose_gripper_base"),
                ("R", "action.right_ee_pose_gripper_base",
                 "observation.state.right_ee_pose_gripper_base"),
            ]:
                A, S = g(ak), g(sk)
                if len(A) < 80:
                    continue
                lead, lead_err = _lead(A, S)
                leads.append(lead)
                dp = np.linalg.norm(np.diff(A[:, :3], axis=0), axis=1)
                dr = np.linalg.norm(np.diff(A[:, 3:6], axis=0), axis=1)
                jerk = np.linalg.norm(np.diff(A[:, :3], n=3, axis=0), axis=1)
                state_jerk = np.linalg.norm(
                    np.diff(S[:, :3], n=3, axis=0), axis=1)
                arms.append(dict(
                    task=task, split=split, side=side, n=len(A),
                    lead=lead, lead_err_m=lead_err,
                    step_p50_m=_pct(dp, 50), step_p99_m=_pct(dp, 99),
                    rot_p50=_pct(dr, 50),
                    jerk_p99=_pct(jerk, 99),
                    state_jerk_p99=_pct(state_jerk, 99)))
                per_task.setdefault(task, []).append(_pct(jerk, 99))
                for k in HORIZONS:
                    if len(A) <= k + 2:
                        continue
                    true = A[k:, :3]
                    hold[k].append(np.linalg.norm(A[:-k, :3] - true, axis=1))
                    if k == 1:
                        pred = A[:-1, :3]
                    else:
                        pred = A[:-k, :3] + k * (A[1:-k + 1, :3]
                                                 - A[:-k, :3])
                    lin[k].append(np.linalg.norm(pred - true, axis=1))
                    state_hold[k].append(np.linalg.norm(
                        S[:-k, :3] - S[k:, :3], axis=1))
                for lag, val in enumerate(_autocorr(
                        np.diff(A[:, :3], axis=0), max(AUTOCORR_LAGS))):
                    if lag in inc_ac:
                        inc_ac[lag].append(val)

            torso = g("observation.state.state_torso")
            waist = g("observation.state.waist_state_joint")
            lower = g("observation.state.lower_body")
            def span(x):
                x = np.asarray(x, dtype=float)
                if x.size == 0:
                    return float("nan")
                return float(np.nanmax(x) - np.nanmin(x))
            def max_step(x):
                x = np.asarray(x, dtype=float)
                if len(x) < 2:
                    return float("nan")
                return float(np.nanmax(np.linalg.norm(np.diff(x, axis=0), axis=1)))
            body.append(dict(task=task, split=split, n=len(torso),
                             torso_span=span(torso), waist_span=span(waist),
                             lower_span=span(lower),
                             torso_step_max=max_step(torso),
                             waist_step_max=max_step(waist),
                             lower_step_max=max_step(lower)))

            l_act = g("action.left_ee_pose_gripper_base")
            r_act = g("action.right_ee_pose_gripper_base")
            gl = g("observation.state.left_gripper")
            gr = g("observation.state.right_gripper")
            if len(l_act) > 2 and len(r_act) > 2:
                act_l = np.linalg.norm(np.diff(l_act[:, :3], axis=0),
                                       axis=1) > 0.001
                act_r = np.linalg.norm(np.diff(r_act[:, :3], axis=0),
                                       axis=1) > 0.001
                def transitions(x):
                    x = np.asarray(x, dtype=float)
                    if x.size < 2 or np.nanmax(x) == np.nanmin(x):
                        return 0, float("nan")
                    thr = (np.nanmax(x) + np.nanmin(x)) / 2.0
                    b = x > thr
                    return int(np.sum(b[1:] != b[:-1])), float(b.mean())
                tl, cl = transitions(gl)
                tr, cr = transitions(gr)
                coord.append(dict(
                    task=task, split=split,
                    both=float((act_l & act_r).mean()),
                    one=float((act_l ^ act_r).mean()),
                    none=float((~act_l & ~act_r).mean()),
                    left_closed=cl, right_closed=cr,
                    transitions_left=tl, transitions_right=tr))

    def curve(dd):
        out = []
        for k in HORIZONS:
            if dd[k]:
                a = np.concatenate(dd[k])
                out.append(dict(K=k, median_m=float(np.median(a)),
                                p90_m=float(np.percentile(a, 90))))
        return out

    ac_curve = []
    for k in AUTOCORR_LAGS:
        a = np.asarray(inc_ac[k], dtype=float)
        a = a[np.isfinite(a)]
        ac_curve.append(dict(lag=k,
                             median=float(np.median(a)) if a.size else None,
                             p25=float(np.percentile(a, 25)) if a.size else None,
                             p75=float(np.percentile(a, 75)) if a.size else None))

    jerk = np.asarray([r["jerk_p99"] for r in arms], dtype=float)
    lead_arr = np.asarray(leads, dtype=float)
    summary = dict(
        source="exp/unibot_states/G1_Dex1_*.npz (local subset)",
        tasks=tasks,
        trajectories=len(body),
        arm_segments=len(arms),
        frames=int(sum(r["n"] for r in body)),
        lead_frames=dict(median=float(np.median(lead_arr)),
                         p10=float(np.percentile(lead_arr, 10)),
                         p90=float(np.percentile(lead_arr, 90)),
                         counts={str(int(v)): int((lead_arr == v).sum())
                                 for v in sorted(set(lead_arr))}),
        action_step_m=dict(
            p50=float(np.median([r["step_p50_m"] for r in arms])),
            p99=float(np.median([r["step_p99_m"] for r in arms]))),
        action_jerk_p99=dict(median=float(np.median(jerk)),
                             p90=float(np.percentile(jerk, 90))),
        per_task_jerk_p99={k: float(np.median(v))
                           for k, v in sorted(per_task.items())},
        open_loop_hold=curve(hold),
        open_loop_linear=curve(lin),
        state_motion=curve(state_hold),
        increment_autocorr=ac_curve,
        body=dict(
            torso_span_median=float(np.median([b["torso_span"] for b in body])),
            torso_step_max_p99=float(np.percentile(
                [b["torso_step_max"] for b in body], 99)),
            waist_step_max_p99=float(np.percentile(
                [b["waist_step_max"] for b in body], 99)),
            lower_step_max_p99=float(np.percentile(
                [b["lower_step_max"] for b in body], 99)),
        ),
        coordination=dict(
            both_active_median=float(np.median([c["both"] for c in coord])),
            one_active_median=float(np.median([c["one"] for c in coord])),
            none_active_median=float(np.median([c["none"] for c in coord])),
            left_closed_median=float(np.median([c["left_closed"] for c in coord])),
            right_closed_median=float(np.median([c["right_closed"] for c in coord])),
            transitions_left_median=float(np.median(
                [c["transitions_left"] for c in coord])),
            transitions_right_median=float(np.median(
                [c["transitions_right"] for c in coord])),
            suspicious_trajectories=[
                f'{c["task"]}/{c["split"]}' for c in coord
                if c["transitions_left"] > 30 or c["transitions_right"] > 30],
        ),
        units="EEF translation assumed metres, frames at 30 fps",
    )
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False, indent=2)[:4000])
    print("\nwrote", OUT)


if __name__ == "__main__":
    main()
