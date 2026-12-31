"""Kinematic knowledge-graph audit for UniBot-V1 (iteration I, 2026-12-31).

Questions:
  Q1  Semantic KG (skill/object labels) -> cross-task action transfer?
  Q2  Marginal kinematic descriptor graph -> cross-task transfer?
  Q3  Where is the shared kinematic content in the action representation?
  Q4  Official 94 scoring steps -> kinematic predicate schema coverage?
Uses only local official task info + provided 32-task state/action samples.
"""
from __future__ import annotations
import glob, json, os
from collections import Counter
import numpy as np

EXP = "/home/runner/work/xuen/xuen/workspace/exp"
PROF = json.load(open(f"{EXP}/r16_task_profile.json"))["tasks"]
HF2TID = {v["hf"]: k for k, v in PROF.items()}
INFO = json.load(open(f"{EXP}/unibot_task_info_32.json"))
TR = json.load(open(f"{EXP}/unibot_traj_generalization.json"))
TASKS = TR["gain_matrix_tasks"]
GAIN = np.array(TR["gain_matrix"], float)


def load_npz(tid):
    path = f"{EXP}/unibot_states/{PROF[tid]['hf']}.npz"
    z = np.load(path, allow_pickle=True)
    out = {}
    for split in ("random", "contig"):
        o = z[split].item()
        states, actions = [], []
        for side in ("left", "right"):
            states += [
                np.asarray(o[f"observation.state.{side}_arm"], float),
                np.asarray(o[f"observation.state.{side}_ee_pose_gripper_base"], float),
                np.asarray(o[f"observation.state.{side}_gripper"], float)[:, None],
            ]
            actions += [
                np.asarray(o[f"action.{side}_ee_pose_gripper_base"], float),
                np.asarray(o[f"action.{side}_gripper"], float)[:, None],
            ]
        out[split] = (np.concatenate(states, 1), np.concatenate(actions, 1))
    return out


def descriptors(data):
    d = data["contig"][0]
    # column map: left arm 0:7, left ee 7:13, left grip 13,
    #             right arm 14:21, right ee 21:27, right grip 27
    feats, names = [], []
    for side, (ee_sl, grip_i) in (("left", (slice(7, 13), 13)), ("right", (slice(21, 27), 27))):
        ee = d[:, ee_sl][:, :3]
        rpy = d[:, ee_sl][:, 3:]
        v = np.diff(ee, 0) if len(ee) > 1 else np.zeros_like(ee)
        a = np.diff(v, 0) if len(v) > 1 else np.zeros_like(v)
        sp = np.linalg.norm(v, axis=1)
        acc = np.linalg.norm(a, axis=1)
        signs = (v >= 0).astype(int)
        octant = signs[:, 0] * 4 + signs[:, 1] * 2 + signs[:, 2]
        cnt = np.bincount(octant, minlength=8)
        p = cnt / max(cnt.sum(), 1)
        ent = float(-(p[p > 0] * np.log(p[p > 0])).sum() / np.log(8))
        g = d[:, grip_i]
        gd = np.abs(np.diff(g))
        w = np.linalg.norm(np.diff(rpy, 0), axis=1)
        feats += [
            ee.std(0)[0], ee.std(0)[1], ee.std(0)[2],
            (ee.max(0) - ee.min(0))[0], (ee.max(0) - ee.min(0))[1], (ee.max(0) - ee.min(0))[2],
            sp.mean(), np.percentile(sp, 95), acc.mean(), np.percentile(acc, 95),
            ent, float(np.linalg.norm(np.diff(a, 0), axis=1).mean()),
            float((sp < 1e-4).mean()), float((gd > 1e-3).mean()),
            float(g.max() - g.min()), w.mean(), np.percentile(w, 95),
            float((g > 0.1).mean()),
        ]
        names += [f"{side}_{x}" for x in (
            "stdx", "stdy", "stdz", "rngx", "rngy", "rngz", "vmean", "vp95",
            "amean", "ap95", "dir_ent", "jerk", "still", "g_event", "g_range",
            "wmean", "wp95", "g_active")]
    vl = np.diff(d[:, 7:10], 0)
    vr = np.diff(d[:, 21:24], 0)
    lr = 0.0
    if vl.std() > 1e-9 and vr.std() > 1e-9:
        lr = float(np.corrcoef(vl.ravel(), vr.ravel())[0, 1])
    feats += [lr]
    names += ["lr_vel_corr"]
    return np.asarray(feats), names


def rank(x):
    order = np.argsort(x, kind="mergesort")
    r = np.empty(len(x))
    r[order] = np.arange(len(x))
    vals, inv, cnt = np.unique(x, return_inverse=True, return_counts=True)
    cum = np.cumsum(cnt)
    starts = cum - cnt
    return (starts[inv] + cum[inv] - 1) / 2.0


def main():
    raw = {t: load_npz(t) for t in TASKS}

    # Q2 marginal kinematic descriptor graph
    F, names = [], None
    for t in TASKS:
        f, nm = descriptors(raw[t])
        F.append(f)
        names = nm
    F = np.asarray(F)
    Z = (F - F.mean(0)) / (F.std(0) + 1e-9)
    C = (Z @ Z.T) / (np.linalg.norm(Z, axis=1)[:, None] * np.linalg.norm(Z, axis=1)[None, :] + 1e-9)
    iu = np.triu_indices(len(TASKS), 1)
    gv, cv = GAIN[iu], C[iu]
    kin_pear = float(np.corrcoef(cv, gv)[0, 1])
    kin_spear = float(np.corrcoef(rank(cv), rank(gv))[0, 1])
    kin_pred, oracle, hit = [], [], 0
    for i in range(len(TASKS)):
        cand = np.where(np.arange(len(TASKS)) == i, -9, C[i])
        j = int(np.argmax(cand))
        best = int(np.argmax(np.where(np.arange(len(TASKS)) == i, -9, GAIN[i])))
        kin_pred.append(GAIN[i, j])
        oracle.append(GAIN[i, best])
        hit += int(j == best)

    # Q3 shared nominal kinematics vs task-specific residual
    allS = np.concatenate([raw[t][s][0] for t in TASKS for s in ("random", "contig")], 0)
    allA = np.concatenate([raw[t][s][1] for t in TASKS for s in ("random", "contig")], 0)
    smu, sstd = allS.mean(0), allS.std(0) + 1e-8
    amu, astd = allA.mean(0), allA.std(0) + 1e-8
    grep = [7, 8, 9, 10, 11, 12, 13, 21, 22, 23, 24, 25, 26, 27]
    # action layout: left ee 0:6, left grip 6, right ee 7:13, right grip 13
    copy_r2 = []
    for t in TASKS:
        S, A = raw[t]["contig"]
        A_n = (A - amu) / astd
        Xn = (S[:, grep] - smu[grep]) / sstd[grep]
        copy_r2.append(float(1 - ((A_n - Xn) ** 2).sum() / ((A_n - A_n.mean(0)) ** 2).sum()))

    def ridge(X, Y, lam=10.0):
        Xb = np.concatenate([X, np.ones((len(X), 1))], 1)
        return np.linalg.solve(Xb.T @ Xb + lam * np.eye(Xb.shape[1]), Xb.T @ Y)

    def r2(W, X, Y):
        Xb = np.concatenate([X, np.ones((len(X), 1))], 1)
        P = Xb @ W
        return float(1 - ((P - Y) ** 2).sum() / max(((Y - Y.mean(0)) ** 2).sum(), 1e-9))

    G = np.zeros((len(TASKS), len(TASKS)))
    for i, ti in enumerate(TASKS):
        S, A = raw[ti]["contig"]
        Sn = (S - smu) / sstd
        An = (A - amu) / astd
        for j, tj in enumerate(TASKS):
            Sr, Ar = raw[tj]["random"]
            W = ridge((Sr - smu) / sstd, (Ar - amu) / astd)
            G[i, j] = r2(W, Sn, An)
    G_cross = G[iu]

    # residual action relative to current ee/gripper pose
    resid = {}
    for t in TASKS:
        for s in ("random", "contig"):
            S, A = raw[t][s]
            A_n = (A - amu) / astd
            X_n = (S[:, grep] - smu[grep]) / sstd[grep]
            resid[(t, s)] = (S, A_n - X_n)
    allR = np.concatenate([resid[(t, s)][1] for t in TASKS for s in ("random", "contig")], 0)
    rmu, rstd = allR.mean(0), allR.std(0) + 1e-8
    Gres = np.zeros((len(TASKS), len(TASKS)))
    for i, ti in enumerate(TASKS):
        S, R = resid[(ti, "contig")]
        Sn = (S - smu) / sstd
        Rn = (R - rmu) / rstd
        for j, tj in enumerate(TASKS):
            Sr, Rr = resid[(tj, "random")]
            W = ridge((Sr - smu) / sstd, (Rr - rmu) / rstd)
            Gres[i, j] = r2(W, Sn, Rn)

    # Q4 predicate schema tags (keyword rule; multi-label, approximate)
    tags = {
        "grasp_contact": ["grab", "grip", "hold", "pick", "pull", "remove", "draw"],
        "placement": ["place", "put", "pack", "store", "return", "inject"],
        "support_stack": ["stack", "on top", "hang", "into the rack", "onto", "on the bookshelf"],
        "articulation": ["open", "close", "lock", "unlock", "flip", "turn", "spin", "rotate", "straighten", "fold"],
        "insertion": ["plug", "unplug", "insert", "zip", "zipper"],
        "fluid_transfer": ["pour", "draw water", "inject", "syringe"],
        "deformable": ["fold", "towel", "straighten"],
    }
    tag_steps = Counter()
    untagged = []
    steps_total = 0
    for tid, v in INFO.items():
        for st in v.get("score_steps", []):
            steps_total += 1
            text = st.get("en", "").lower()
            hit_tags = [k for k, kws in tags.items() if any(w in text for w in kws)]
            if not hit_tags:
                untagged.append((tid, st.get("en")))
            for k in hit_tags:
                tag_steps[k] += 1

    # arm activity stats
    arm_stats = {}
    for t in TASKS:
        d = raw[t]["contig"][0]
        gl, gr = d[:, 13], d[:, 27]
        vl = np.linalg.norm(np.diff(d[:, 7:10], 0), axis=1)
        vr = np.linalg.norm(np.diff(d[:, 21:24], 0), axis=1)
        arm_stats[t] = {
            "left_active_frac": float((vl > 1e-4).mean()),
            "right_active_frac": float((vr > 1e-4).mean()),
            "left_grip_active_frac": float((gl > 0.1).mean()),
            "right_grip_active_frac": float((gr > 0.1).mean()),
        }

    out = {
        "n_tasks": len(TASKS), "n_steps": steps_total,
        "semantic_kg": TR["cross_task_corr"],
        "kinematic_descriptor_graph": {
            "n_features": len(names),
            "feature_names": names,
            "spearman_vs_transfer_gain": kin_spear,
            "pearson_vs_transfer_gain": kin_pear,
            "top1_gain_mean": float(np.mean(kin_pred)),
            "oracle_gain_mean": float(np.mean(oracle)),
            "top1_regret_mean": float(np.mean(np.array(oracle) - np.array(kin_pred))),
            "top1_hit_rate": hit / len(TASKS),
        },
        "nominal_vs_residual": {
            "state_to_action_copy_r2_mean": float(np.mean(copy_r2)),
            "state_to_action_copy_r2_median": float(np.median(copy_r2)),
            "cross_task_ridge_r2_mean": float(G_cross.mean()),
            "cross_task_ridge_r2_frac_positive": float((G_cross > 0).mean()),
            "residual_cross_task_ridge_r2_mean": float(Gres[iu].mean()),
            "residual_cross_task_ridge_r2_max": float(Gres[iu].max()),
            "residual_cross_task_ridge_r2_frac_positive": float((Gres[iu] > 0).mean()),
        },
        "predicate_tags_step_counts": dict(tag_steps),
        "untagged_steps": untagged,
        "arm_stats": arm_stats,
    }
    json.dump(out, open(f"{EXP}/unibot_kinematic_kg_audit.json", "w"), ensure_ascii=False, indent=1)
    lines = [
        "== kinematic KG audit (32 tasks / 94 official steps) ==",
        f"semantic_kg: spear_skill={TR['cross_task_corr']['spearman_skill_jaccard_vs_transfer_gain']:.3f} "
        f"spear_obj={TR['cross_task_corr']['spearman_object_jaccard_vs_transfer_gain']:.3f} "
        f"top1_hit={TR['cross_task_corr']['top1_source_hit_rate']:.3f} "
        f"top1_gain={TR['cross_task_corr']['graph_top1_source_gain_mean']:.3f} oracle={TR['cross_task_corr']['oracle_source_gain_mean']:.3f}",
        f"kinematic_graph: n_feat={len(names)} spear={kin_spear:.3f} pearson={kin_pear:.3f} "
        f"top1_gain={np.mean(kin_pred):.3f} oracle={np.mean(oracle):.3f} regret={np.mean(np.array(oracle)-np.array(kin_pred)):.3f} hit={hit/len(TASKS):.3f}",
        f"nominal_copy_r2: mean={np.mean(copy_r2):.3f} median={np.median(copy_r2):.3f}",
        f"ridge_transfer: cross_mean={G_cross.mean():.3f} frac_pos={(G_cross>0).mean():.3f}",
        f"residual_ridge: cross_mean={Gres[iu].mean():.3f} max={Gres[iu].max():.3f} frac_pos={(Gres[iu]>0).mean():.3f}",
        f"predicate_tags: {dict(tag_steps)} untagged={len(untagged)}/{steps_total}",
        "arm activity extremes:",
    ]
    for t in TASKS:
        s = arm_stats[t]
        if min(s["left_active_frac"], s["right_active_frac"]) < 0.05 or max(s["left_active_frac"], s["right_active_frac"]) < 0.1:
            lines.append(f"  {t}: L_act={s['left_active_frac']:.2f} R_act={s['right_active_frac']:.2f} "
                         f"L_grip={s['left_grip_active_frac']:.2f} R_grip={s['right_grip_active_frac']:.2f}")
    open(f"{EXP}/unibot_kinematic_kg_audit_summary.txt", "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
