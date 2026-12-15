#!/usr/bin/env python3
"""U37 FusionCompiler probe.

A. Sensor fusion feasibility (contiguous slices only; the `random` split is an
   unsorted multi-episode concatenation, so velocity/Jacobian features are invalid there).
   - Kinematic complementarity: how much EE velocity is explained by arm joints alone
     vs arm+waist (a fusion gain), measured by held-out local-Jacobian residual.
   - Action->execution residual is slow baseline + innovation (EMA split).
   - Innovation vs grasp/release events.
   - Cross-modal innovation correlation (left/right EE, EE/waist).

B. Instruction-generalization feasibility (duo_rows_cache pages, contiguous 100 frames).
   - Can proprioceptive motion identify the task? leave-one-page-out NN accuracy.
   - Does it carry the verb or the object? overall vs within-verb(pick_place) accuracy,
     and within/between verb dispersion.

Descriptive feasibility only: cached teleop, no images/text, no ground-truth contact, 30 fps.
"""
import glob
import json
import os

import numpy as np

HERE = os.path.dirname(__file__)
STATES = os.path.join(HERE, "unibot_states")
DUO = os.path.join(HERE, "duo_rows_cache")
OUT = os.path.join(HERE, "u37_fusion_compiler_probe_results.json")

VERB12 = {
    "ArrangeTestTubes": "pick_place", "ConveyorSorting": "pick_place", "HangCup": "pick_place",
    "OrganizeTools": "pick_place", "SpellRobot": "pick_place", "StackBowls": "pick_place",
    "ToolboxStorage": "pick_place", "PackDoll": "insert", "PlugInEthernet": "insert",
    "FoldTowel": "deform", "ZipUp": "deform", "Unlock": "manipulate",
}
VERB_DUO = {
    "ArrangePlates": "pick_place", "ArrangeTestTubes": "pick_place", "ColorArrangement": "pick_place",
    "ConveyorSorting": "pick_place", "FruitCollection": "pick_place", "HangCup": "pick_place",
    "OrganizeBookshelf": "pick_place", "DisconnectEthernet": "insert", "PlugCharger": "insert",
    "PlugInEthernet": "insert", "FoldTowel": "deform", "ZipUp": "deform",
    "PourOutMedicine": "pour", "SyringeWaterTransfer": "pour", "Unlock": "manipulate",
}


def ema_highpass(x, beta=0.1):
    m = np.zeros(x.shape[1:])
    out = np.zeros_like(x)
    for t in range(len(x)):
        m = (1 - beta) * m + beta * x[t]
        out[t] = x[t] - m
    return out


def jac_residual(qs, p, n_train=400):
    """Multiply qs (list of joint arrays) into features dq; fit dq->dp, test held-out."""
    q = np.concatenate(qs, axis=1) if len(qs) > 1 else qs[0]
    dq = np.diff(q, axis=0)
    dp = np.diff(p, axis=0)
    n = min(n_train, len(dq) // 2)
    J, *_ = np.linalg.lstsq(dq[:n], dp[:n], rcond=None)
    r = np.linalg.norm(dp[n:] - dq[n:] @ J, axis=1)
    denom = np.median(np.linalg.norm(dp[n:], axis=1))
    return float(np.median(r) / denom) if denom > 1e-12 else None


def gripper_transitions(g, thr=0.5):
    return list(np.where(np.abs(np.diff(g)) > thr)[0])


def hit_rate(signal, events, half=3):
    if len(events) == 0 or np.std(signal) < 1e-12:
        return None
    thr = np.percentile(signal, 95)
    return float(np.mean([signal[max(0, i - half):min(len(signal), i + half + 1)].max() >= thr for i in events]))


def corr(x, y):
    x = np.asarray(x).ravel(); y = np.asarray(y).ravel()
    if np.std(x) < 1e-12 or np.std(y) < 1e-12:
        return None
    return float(np.corrcoef(x, y)[0, 1])


def analyze_state(d):
    p = d["observation.state.left_ee_pose_gripper_base"].astype(float)[:, :3]
    a = d["action.left_ee_pose_gripper_base"].astype(float)[:, :3]
    pr = d["observation.state.right_ee_pose_gripper_base"].astype(float)[:, :3]
    ql = d["observation.state.left_arm"].astype(float)
    qr = d["observation.state.right_arm"].astype(float)
    waist = d["observation.state.waist_state_joint"].astype(float)
    gl = d["observation.state.left_gripper"].astype(float).ravel()
    gr = d["observation.state.right_gripper"].astype(float).ravel()

    jac_arm = jac_residual([ql], p)
    jac_armwaist = jac_residual([ql, waist], p)
    jac_arm_r = jac_residual([qr], pr)
    jac_armwaist_r = jac_residual([qr, waist], pr)

    e = p - a
    en = np.linalg.norm(e, axis=1)
    cen = en - en.mean()
    ac1 = float(np.dot(cen[:-1], cen[1:]) / max(np.dot(cen, cen), 1e-12))
    hp = np.linalg.norm(ema_highpass(e), axis=1)
    ev = gripper_transitions(gl)
    hp_l, hp_w = ema_highpass(p), ema_highpass(waist)
    return {
        "jac_arm_l": jac_arm, "jac_armwaist_l": jac_armwaist,
        "jac_arm_r": jac_arm_r, "jac_armwaist_r": jac_armwaist_r,
        "resid_median_mm": round(float(np.median(en)) * 1000, 2),
        "resid_p95_mm": round(float(np.percentile(en, 95)) * 1000, 2),
        "resid_ac1": round(ac1, 3),
        "innov_over_raw": round(float(np.median(hp) / max(np.median(en), 1e-12)), 3),
        "gripper_events": len(ev),
        "hit_raw": hit_rate(en, ev), "hit_hp": hit_rate(hp, ev),
        "innov_corr_lr": corr(hp_l, ema_highpass(pr)),
        "innov_corr_lw": corr(np.linalg.norm(hp_l, axis=1), np.linalg.norm(hp_w, axis=1)),
        "gripper_anticorr": corr(gl, gr),
    }


def knn_fk_residual(q, p, k=5):
    """Nonlinear FK check: kNN predict EE position from arm joints (odd/even split)."""
    tr = np.arange(0, len(q), 2)
    te = np.arange(1, len(q), 2)
    mu, sd = q[tr].mean(0), q[tr].std(0) + 1e-9
    Q = (q - mu) / sd
    pred = []
    for i in te:
        d = np.linalg.norm(Q[tr] - Q[i], axis=1)
        pred.append(p[tr[np.argsort(d)[:k]]].mean(0))
    e = np.linalg.norm(np.array(pred) - p[te], axis=1)
    cen = e - e.mean()
    ac1 = float(np.dot(cen[:-1], cen[1:]) / max(np.dot(cen, cen), 1e-12))
    return round(float(np.median(e) * 1000), 2), round(float(np.percentile(e, 95) * 1000), 2), round(ac1, 3)


def state_analysis():
    rows = {}
    for path in sorted(glob.glob(os.path.join(STATES, "*.npz"))):
        name = os.path.basename(path).replace("G1_Dex1_", "").replace(".npz", "")
        z = np.load(path, allow_pickle=True)
        d = z["contig"].item()  # contiguous only
        r = analyze_state(d)
        q = d["observation.state.left_arm"].astype(float)
        p = d["observation.state.left_ee_pose_gripper_base"].astype(float)[:, :3]
        r["fk_median_mm"], r["fk_p95_mm"], r["fk_ac1"] = knn_fk_residual(q, p)
        rows[name] = r
    vals = list(rows.values())
    def agg(k):
        v = [r[k] for r in vals if r[k] is not None]
        return round(float(np.mean(v)), 3) if v else None
    summary = {
        "n_contig_windows": len(vals),
        "jac_arm_l_mean": agg("jac_arm_l"), "jac_armwaist_l_mean": agg("jac_armwaist_l"),
        "jac_arm_r_mean": agg("jac_arm_r"), "jac_armwaist_r_mean": agg("jac_armwaist_r"),
        "jac_gain_l": round(agg("jac_armwaist_l") / agg("jac_arm_l"), 3),
        "resid_median_mm_mean": agg("resid_median_mm"), "resid_p95_mm_mean": agg("resid_p95_mm"),
        "resid_ac1_mean": agg("resid_ac1"), "innov_over_raw_mean": agg("innov_over_raw"),
        "hit_raw_mean": agg("hit_raw"), "hit_hp_mean": agg("hit_hp"),
        "innov_corr_lr_mean": agg("innov_corr_lr"), "innov_corr_lw_mean": agg("innov_corr_lw"),
        "n_windows_with_gripper_events": sum(1 for r in vals if r["gripper_events"] > 0),
        "fk_median_mm_mean": agg("fk_median_mm"), "fk_p95_mm_mean": agg("fk_p95_mm"),
        "fk_ac1_mean": agg("fk_ac1"),
    }
    return summary, rows


# ---------- B. instruction / motion signature on duo pages ----------

def load_duo_page(path):
    d = json.load(open(path))
    rows = [r["row"] for r in d["rows"]]
    def arr(k):
        return np.array([r[k] for r in rows], dtype=float)
    p = arr("observation.state.left_ee_pose_gripper_base")[:, :3]
    a = arr("action.left_ee_pose_gripper_base")[:, :3]
    ql = arr("observation.state.left_arm")
    qr = arr("observation.state.right_arm")
    gl = arr("observation.state.left_gripper").ravel()
    gr = arr("observation.state.right_gripper").ravel()
    return p, a, ql, qr, gl, gr


def duo_signature(p, a, ql, qr, gl, gr):
    sp = np.linalg.norm(np.diff(p, axis=0), axis=1) * 30.0
    resid = np.linalg.norm(p - a, axis=1)
    ev = gripper_transitions(gl)
    return np.array([
        np.mean(sp), np.std(sp), np.percentile(sp, 95),
        np.median(resid), np.percentile(resid, 95),
        len(ev) / max(len(gl), 1),
        corr(gl, gr) or 0.0,
        np.std(ql), np.std(qr),
        np.ptp(p[:, 0]), np.ptp(p[:, 1]), np.ptp(p[:, 2]),
    ])


def instruction_analysis(max_per_task=8):
    files = {}
    for path in sorted(glob.glob(os.path.join(DUO, "*.json"))):
        name = os.path.basename(path).rsplit("_", 1)[0]
        files.setdefault(name, []).append(path)
    sigs, names = [], []
    for name, ps in files.items():
        # spread across the page index space to avoid near-duplicate neighbours
        step = max(1, len(ps) // max_per_task)
        for path in ps[::step][:max_per_task]:
            try:
                sigs.append(duo_signature(*load_duo_page(path)))
                names.append(name)
            except Exception:
                pass
    X = np.array(sigs)
    mu, sd = X.mean(0), X.std(0) + 1e-9
    Z = (X - mu) / sd
    verbs = [VERB_DUO.get(n, "?") for n in names]

    def nn_acc(mask):
        idx = [i for i in range(len(Z)) if mask(names[i])]
        if len(idx) < 4:
            return None
        c = 0
        for i in idx:
            d = np.linalg.norm(Z - Z[i], axis=1); d[i] = np.inf
            c += int(names[int(np.argmin(d))] == names[i])
        return round(c / len(idx), 3), len(idx)

    overall = nn_acc(lambda n: True)
    pick = nn_acc(lambda n: VERB_DUO.get(n) == "pick_place")

    V = sorted(set(verbs))
    grand = Z.mean(0)
    within = float(np.mean([
        np.mean([np.linalg.norm(Z[i] - Z[[j for j in range(len(Z)) if verbs[j] == v]].mean(0))
                 for i in range(len(Z)) if verbs[i] == v])
        for v in V if sum(1 for x in verbs if x == v) > 1
    ]))
    between = float(np.mean([np.linalg.norm(Z[[j for j in range(len(Z)) if verbs[j] == v]].mean(0) - grand) for v in V]))

    return {
        "n_pages": len(Z), "n_tasks": len(set(names)),
        "task_nn_acc_overall": overall[0] if overall else None,
        "task_nn_acc_pick_place_only": pick[0] if pick else None,
        "pick_place_pages": pick[1] if pick else None,
        "chance_overall": round(1 / max(len(set(names)), 1), 3),
        "verb_within_disp": round(within, 3), "verb_between_disp": round(between, 3),
        "verb_separation_ratio": round(between / max(within, 1e-9), 3),
    }


def main():
    s_sum, s_rows = state_analysis()
    i_sum = instruction_analysis()
    out = {
        "provenance": {
            "states": "workspace/exp/unibot_states/*.npz, 'contig' split only (sorted single episode)",
            "duo": "workspace/exp/duo_rows_cache/*.json, contiguous 100-frame pages",
            "note": "cached G1_Dex1 teleop; no images/text/failure labels; descriptive feasibility only",
            "fps_assumed": 30,
            "jac_def": "median ||dp - J dq|| / median ||dp||, J fit on first 400 transitions, tested on rest",
        },
        "sensor_fusion": s_sum,
        "instruction_generalization": i_sum,
        "tasks": s_rows,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(json.dumps({"sensor_fusion": s_sum, "instruction_generalization": i_sum}, ensure_ascii=False, indent=1))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
