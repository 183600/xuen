#!/usr/bin/env python3
"""U41 probe: phase-conditioned retrieval and material/task dynamic envelope heterogeneity.

Sources: workspace/exp/duo_rows_cache/*.json (HF datasets-server rows, official G1_Dex1 demos).
Measured facts only; no claim about evaluator dynamics or absolute benchmark success.
"""
import collections
import glob
import json
import os
import numpy as np

BASE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(BASE, "duo_rows_cache")
OUT = os.path.join(BASE, "u41_scene_material_probe_results.json")

STATE_KEYS = [
    ("observation.state.left_arm", 7),
    ("observation.state.right_arm", 7),
    ("observation.state.left_ee_pose_gripper_base", 6),
    ("observation.state.right_ee_pose_gripper_base", 6),
    ("observation.state.left_gripper", 1),
    ("observation.state.right_gripper", 1),
]
ACTION_KEYS = [
    ("action.left_arm", 7),
    ("action.right_arm", 7),
    ("action.left_gripper", 1),
    ("action.right_gripper", 1),
]
H_MAX = 8
EVENT_THRESH = 0.05
BOUNDARY_RADIUS = 5


def vec(row, spec):
    out = []
    for k, dim in spec:
        v = row[k]
        if isinstance(v, list):
            out.extend(v)
        else:
            out.append(v)
    return out


def load_task(paths):
    by_ep = collections.defaultdict(list)
    for f in sorted(paths):
        if os.path.getsize(f) == 0:
            continue
        try:
            d = json.load(open(f))
        except Exception:
            continue
        for item in d.get("rows", []):
            r = item["row"]
            by_ep[int(r.get("episode_index", -1))].append(r)
    eps = {}
    for e, rows in sorted(by_ep.items()):
        rows.sort(key=lambda r: int(r["frame_index"]))
        state = np.array([vec(r, STATE_KEYS) for r in rows], dtype=np.float64)
        action = np.array([vec(r, ACTION_KEYS) for r in rows], dtype=np.float64)
        eps[e] = {"rows": rows, "state": state, "action": action}
    if len(eps) > 1:
        eps.pop(max(eps))
    return eps


def gripper_events(rows):
    n = len(rows)
    if n < 2:
        return [], np.zeros(0, dtype=bool)
    active = np.zeros(n, dtype=bool)
    for k in ("action.left_gripper", "action.right_gripper"):
        x = np.array([r[k] for r in rows], dtype=np.float64)
        d = np.abs(np.diff(x))
        active[:-1] |= d > EVENT_THRESH
        active[1:] |= d > EVENT_THRESH
    events = []
    i = 0
    while i < n:
        if active[i]:
            j = i
            while j + 1 < n and active[j + 1]:
                j += 1
            events.append((i, j))
            i = j + 1
        else:
            i += 1
    merged = []
    for a, b in events:
        if merged and a - merged[-1][1] <= 2:
            merged[-1] = (merged[-1][0], b)
        else:
            merged.append((a, b))
    return merged, active


def phase_label(state, t):
    """Proxy phase from proprioception: left/right gripper motion sign over last frame."""
    if t == 0:
        return (0, 0)
    d = state[t, [20, 27]] - state[t - 1, [20, 27]]  # right? index 20=left gripper, 27=right gripper
    def s(x):
        return -1 if x < -0.01 else (1 if x > 0.01 else 0)
    return (s(float(d[0])), s(float(d[1])))


def main():
    files = glob.glob(os.path.join(CACHE, "*.json"))
    by_task = collections.defaultdict(list)
    for f in files:
        task = os.path.basename(f).rsplit("_", 1)[0]
        by_task[task].append(f)

    configs = ["state0", "state3", "state0+phasegate", "state3+phasegate"]
    errors = {c: {k: [] for k in ["all", "boundary", "interior"]} for c in configs}
    mean_errors = {k: [] for k in ["all", "boundary", "interior"]}
    n_queries = 0
    task_phase_stats = {}
    task_dyn = {}
    all_v, all_a = [], []
    per_task_dyn = {}

    for task in sorted(by_task):
        eps = load_task(by_task[task])
        if not eps:
            continue
        # normalize per task using all frames (same convention as demoplan probe)
        all_state = np.concatenate([v["state"] for v in eps.values()], axis=0)
        all_action = np.concatenate([v["action"] for v in eps.values()], axis=0)
        st_mean = all_state.mean(axis=0)
        st_std = np.maximum(all_state.std(axis=0), 1e-6)
        a_std = np.maximum(all_action.std(axis=0), 1e-6)
        act_mean = all_action.mean(axis=0)

        # dynamics heterogeneity (per task, on arm actions)
        arm = all_action[:, :14]
        ep_arm_v, ep_arm_a = [], []
        # compute per-episode diffs respecting boundaries
        for e, v in eps.items():
            A = v["action"][:, :14]
            if len(A) < 4:
                continue
            vel = np.abs(np.diff(A, axis=0) * 30.0)
            acc = np.abs(np.diff(np.diff(A, axis=0) * 30.0, axis=0) * 30.0)
            ep_arm_v.append(vel)
            ep_arm_a.append(acc)
        if ep_arm_v:
            V = np.concatenate(ep_arm_v, axis=0)
            Ac = np.concatenate(ep_arm_a, axis=0)
            per_task_dyn[task] = {
                "vel_p99": float(np.percentile(V, 99)),
                "acc_p99": float(np.percentile(Ac, 99)),
                "vel_mean": float(V.mean()),
                "acc_mean": float(Ac.mean()),
                "rows": int(len(arm)),
            }
            all_v.append(V)
            all_a.append(Ac)

        # build per-episode normalized states, action chunks, phase, boundary masks
        task_eps = {}
        for e, v in eps.items():
            L = len(v["rows"])
            if L < 8:
                continue
            s = (v["state"] - st_mean) / st_std
            events, active = gripper_events(v["rows"])
            near = np.zeros(L, dtype=bool)
            for a, b in events:
                near[max(0, a - BOUNDARY_RADIUS):min(L, b + BOUNDARY_RADIUS + 1)] = True
            ph = [phase_label(v["state"], t) for t in range(L)]
            task_eps[e] = {"state": s, "action": v["action"], "len": L,
                           "near": near, "phase": ph}
        task_phase_stats[task] = {
            "episodes": len(task_eps),
            "frames": int(sum(v["len"] for v in task_eps.values())),
        }

        # leave-one-episode-out
        for held, hv in task_eps.items():
            lib_s0, lib_s3, lib_chunks, lib_phase, lib_near = [], [], [], [], []
            for e, v in task_eps.items():
                if e == held:
                    continue
                keep = max(0, v["len"] - (H_MAX - 1))
                if keep <= 0:
                    continue
                s = v["state"]
                s_prev2 = np.vstack([s[0:1], s[0:1], s[:-2]]) if v["len"] > 2 else np.vstack([s[0:1], s[0:1], s])
                s_prev1 = np.vstack([s[0:1], s[:-1]])
                s3 = np.concatenate([s_prev2[:keep], s_prev1[:keep], s[:keep]], axis=1)
                a = v["action"]
                chunks = np.stack([a[i:i + H_MAX] for i in range(keep)], axis=0)
                lib_s0.append(s[:keep]); lib_s3.append(s3)
                lib_chunks.append(chunks)
                lib_phase.extend(v["phase"][:keep])
                lib_near.extend(v["near"][:keep].tolist())
            if not lib_s0:
                continue
            lib_s0 = np.concatenate(lib_s0, axis=0)
            lib_s3 = np.concatenate(lib_s3, axis=0)
            lib_chunks = np.concatenate(lib_chunks, axis=0)
            # keep phase as list of tuples (no numpy conversion)
            lib_sq0 = (lib_s0 * lib_s0).sum(axis=1)
            lib_sq3 = (lib_s3 * lib_s3).sum(axis=1)

            qL = max(0, hv["len"] - (H_MAX - 1))
            if qL <= 0:
                continue
            stride = max(1, qL // 30)
            q_idx = np.arange(0, qL, stride)
            s = hv["state"]
            for ti in q_idx:
                q0 = s[ti]
                s_prev2 = s[max(0, ti - 2)]
                s_prev1 = s[max(0, ti - 1)]
                q3 = np.concatenate([s_prev2, s_prev1, q0])
                qph = hv["phase"][ti]
                true = hv["action"][ti:ti + H_MAX]
                mpred = act_mean[None, :]
                # mean baseline error on this query
                ms = ((mpred - true) / a_std[None, :]) ** 2
                cat_m = "boundary" if hv["near"][ti] else "interior"
                mean_errors["all"].append(float(ms.mean()))
                mean_errors[cat_m].append(float(ms.mean()))

                for cfg in configs:
                    if "state3" in cfg:
                        q = q3
                        dist = (q * q).sum() + lib_sq3 - 2.0 * (lib_s3 @ q)
                        base_dist = dist
                    else:
                        q = q0
                        dist = (q * q).sum() + lib_sq0 - 2.0 * (lib_s0 @ q)
                        base_dist = dist
                    if "phasegate" in cfg:
                        mask = np.fromiter((p == qph for p in lib_phase), dtype=bool, count=len(lib_phase))
                        if mask.any():
                            dist = np.where(mask, base_dist, np.inf)
                    j = int(np.argmin(dist))
                    pred = lib_chunks[j]
                    rs = ((pred - true) / a_std[None, :]) ** 2
                    e_val = float(rs.mean())
                    errors[cfg]["all"].append(e_val)
                    errors[cfg][cat_m].append(e_val)
                n_queries += 1

    def summarize(vals, mvals=None):
        v = np.asarray(vals)
        if v.size == 0:
            return {}
        out = {"n": int(v.size), "nmse": float(v.mean())}
        if mvals is not None and len(mvals):
            mm = np.asarray(mvals)
            out["mean_baseline_nmse"] = float(mm.mean())
            out["relative_rmse_vs_mean"] = float(np.sqrt(v.mean() / max(mm.mean(), 1e-12)))
        return out

    retrieval = {}
    for cfg in configs:
        retrieval[cfg] = {}
        for cat in ["all", "boundary", "interior"]:
            retrieval[cfg][cat] = summarize(errors[cfg][cat], mean_errors[cat])
        retrieval[cfg]["boundary_over_interior"] = (
            errors[cfg]["boundary"] and float(np.mean(errors[cfg]["boundary"]) / max(np.mean(errors[cfg]["interior"]), 1e-12))
        )
    mean_baseline = {cat: summarize(mean_errors[cat]) for cat in ["all", "boundary", "interior"]}

    # material-class grouping (manual, hypothesis-generating)
    material_groups = {
        "rigid_contact_insert": ["PlugCharger", "PlugInEthernet", "DisconnectEthernet", "Unlock"],
        "deformable_fabric": ["FoldTowel", "ZipUp"],
        "light_fragile_container": ["HangCup", "ArrangePlates", "ArrangeTestTubes"],
        "fluid_or_pouring": ["SyringeWaterTransfer", "PourOutMedicine"],
        "rigid_multi_object": ["FruitCollection", "ColorArrangement", "ConveyorSorting", "OrganizeBookshelf"],
    }
    mat = {}
    for grp, names in material_groups.items():
        rows = [per_task_dyn[n] for n in names if n in per_task_dyn]
        if rows:
            mat[grp] = {
                "tasks": [n for n in names if n in per_task_dyn],
                "vel_p99_mean": float(np.mean([r["vel_p99"] for r in rows])),
                "acc_p99_mean": float(np.mean([r["acc_p99"] for r in rows])),
                "max_acc_p99": float(np.max([r["acc_p99"] for r in rows])),
                "min_acc_p99": float(np.min([r["acc_p99"] for r in rows])),
            }

    # cross-task heterogeneity and global envelope violations
    allv = np.concatenate(all_v, axis=0) if all_v else np.zeros((0, 14))
    alla = np.concatenate(all_a, axis=0) if all_a else np.zeros((0, 14))
    global_v_p99 = np.percentile(allv, 99, axis=0) if allv.size else np.zeros(14)
    global_a_p99 = np.percentile(alla, 99, axis=0) if alla.size else np.zeros(14)
    # per-task violation against leave-one-out global joint p99 (computed from other tasks)
    task_viol = {}
    # store per-task raw V/A to compute LOO
    # recompute quickly from per-task files (only 15 tasks)
    raw_v, raw_a = {}, {}
    for task in sorted(by_task):
        eps = load_task(by_task[task])
        if not eps:
            continue
        vv, aa = [], []
        for e, v in eps.items():
            A = v["action"][:, :14]
            if len(A) < 4:
                continue
            vv.append(np.abs(np.diff(A, axis=0) * 30.0))
            aa.append(np.abs(np.diff(np.diff(A, axis=0) * 30.0, axis=0) * 30.0))
        if vv:
            raw_v[task] = np.concatenate(vv, axis=0)
            raw_a[task] = np.concatenate(aa, axis=0)
    for task in sorted(raw_v):
        v_other = np.concatenate([raw_v[t] for t in raw_v if t != task], axis=0)
        a_other = np.concatenate([raw_a[t] for t in raw_a if t != task], axis=0)
        vthr = np.percentile(v_other, 99, axis=0)
        athr = np.percentile(a_other, 99, axis=0)
        task_viol[task] = {
            "frac_vel_any_joint_gt_other_p99": float(np.mean((raw_v[task] > vthr[None, :]).any(axis=1))),
            "frac_acc_any_joint_gt_other_p99": float(np.mean((raw_a[task] > athr[None, :]).any(axis=1))),
        }
    vp = np.array([d["vel_p99"] for d in per_task_dyn.values()])
    ap = np.array([d["acc_p99"] for d in per_task_dyn.values()])

    result = {
        "source": "workspace/exp/duo_rows_cache/*.json (HF datasets-server rows, official G1_Dex1 demos)",
        "dt_assumed": 1 / 30,
        "tasks_loaded": len(task_phase_stats),
        "episodes_loaded": int(sum(v["episodes"] for v in task_phase_stats.values())),
        "frames_loaded": int(sum(v["frames"] for v in task_phase_stats.values())),
        "retrieval": {
            "n_queries": n_queries,
            "mean_baseline": mean_baseline,
            "configs": retrieval,
            "note": "phasegate uses proprioceptive gripper-motion sign proxy; LOO episode; stride ~30 queries/episode; not evaluator performance.",
        },
        "dynamics_heterogeneity": {
            "per_task": per_task_dyn,
            "cross_task_vel_p99": {"min": float(vp.min()), "max": float(vp.max()), "ratio_max_min": float(vp.max() / max(vp.min(), 1e-12)), "cv": float(vp.std() / max(vp.mean(), 1e-12))},
            "cross_task_acc_p99": {"min": float(ap.min()), "max": float(ap.max()), "ratio_max_min": float(ap.max() / max(ap.min(), 1e-12)), "cv": float(ap.std() / max(ap.mean(), 1e-12))},
            "loo_envelope_violation": task_viol,
            "max_loo_vel_violation": float(max(v["frac_vel_any_joint_gt_other_p99"] for v in task_viol.values())),
            "max_loo_acc_violation": float(max(v["frac_acc_any_joint_gt_other_p99"] for v in task_viol.values())),
        },
        "material_groups_manual": mat,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: v for k, v in result.items() if k not in ("dynamics_heterogeneity",)}, ensure_ascii=False, indent=1)[:6000])
    print("HETEROGENEITY", json.dumps({k: v for k, v in result["dynamics_heterogeneity"].items() if k not in ("per_task", "loo_envelope_violation")}, ensure_ascii=False, indent=1))
    print("MAX_LOO", result["dynamics_heterogeneity"]["max_loo_vel_violation"], result["dynamics_heterogeneity"]["max_loo_acc_violation"])


if __name__ == "__main__":
    main()
