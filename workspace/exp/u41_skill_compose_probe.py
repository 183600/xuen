#!/usr/bin/env python3
"""U41 probe: phase-conditioned skill retrieval + cross-task skill-transition reuse.

Input: workspace/exp/duo_rows_cache/*.json (official G1_Dex1 demo rows; cached HF rows).
Outputs measured offline facts only; no benchmark success claim.
"""
import collections, glob, json, os, math
import numpy as np

CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "duo_rows_cache")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "u41_skill_compose_probe_results.json")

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
FPS = 30.0
G_CLOSED = 1.5
V_TH = 0.03
EVENT_THRESH = 0.05
BOUNDARY_RADIUS = 5
HORIZONS = (1, 4, 8)
MAX_QUERIES_PER_TASK = 500
RNG = np.random.default_rng(20261216)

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
        eps.pop(max(eps))  # truncated tail episode
    return eps

def arm_labels(grip, pos):
    n = len(grip)
    speed = np.zeros(n)
    if n > 1:
        speed[1:] = np.linalg.norm(np.diff(pos, axis=0), axis=1) * FPS
    closed = grip < G_CLOSED
    labels = np.empty(n, dtype=object)
    prev = False
    for t in range(n):
        if closed[t] and not prev:
            lab = "CLOSE"
        elif (not closed[t]) and prev:
            lab = "OPEN"
        elif closed[t]:
            lab = "CARRY" if speed[t] > V_TH else "HOLD"
        else:
            lab = "REACH" if speed[t] > V_TH else "REGROUP"
        labels[t] = lab
        prev = bool(closed[t])
    return labels

def gripper_events(rows):
    n = len(rows)
    active = np.zeros(n, dtype=bool)
    if n < 2:
        return []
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
    return merged

def main():
    files = glob.glob(os.path.join(CACHE, "*.json"))
    by_task = collections.defaultdict(list)
    for f in files:
        task = os.path.basename(f).rsplit("_", 1)[0]
        by_task[task].append(f)

    task_stats = {}
    phase_frame_counts = collections.Counter()
    trans_counts = collections.Counter()
    task_transitions = {}
    tasks_used = 0
    episodes_used = 0
    frames_used = 0
    step_all, step_bnd, step_int = [], [], []
    bnd_fracs = []

    agg = {H: {
        "global_mse": 0.0, "mean_mse": 0.0,
        "phase_mse": 0.0, "phase_fallback": 0,
        "global_b_mse": 0.0, "mean_b_mse": 0.0, "phase_b_mse": 0.0,
        "global_i_mse": 0.0, "mean_i_mse": 0.0, "phase_i_mse": 0.0,
        "n": 0, "nb": 0, "ni": 0,
    } for H in HORIZONS}

    for task in sorted(by_task):
        eps = load_task(by_task[task])
        if not eps:
            continue
        tasks_used += 1
        episodes_used += len(eps)
        # task-level mean/std over all frames
        all_state = np.concatenate([v["state"] for v in eps.values()], axis=0)
        all_action = np.concatenate([v["action"] for v in eps.values()], axis=0)
        st_mean = all_state.mean(0)
        st_std = np.maximum(all_state.std(0), 1e-6)
        act_mean = all_action.mean(0)
        act_std = np.maximum(all_action.std(0), 1e-6)

        task_eps = {}
        task_trans = collections.Counter()
        task_phase = collections.Counter()
        for e, v in eps.items():
            L = len(v["rows"])
            frames_used += L
            rows = v["rows"]
            lp = v["state"][:, 20:26]  # left ee pose in state after left_arm/right_arm? check below
            # safer: explicitly use ee pose columns from state keys
            # state layout: left_arm 0:7, right_arm 7:14, left_ee 14:20, right_ee 20:26, grips 26,27
            lg = v["state"][:, 26]
            rg = v["state"][:, 27]
            ll = arm_labels(lg, v["state"][:, 14:17])
            rl = arm_labels(rg, v["state"][:, 20:23])
            labels = [f"{a}|{b}" for a, b in zip(ll, rl)]
            for lab in labels:
                phase_frame_counts[lab] += 1
                task_phase[lab] += 1
            for a, b in zip(labels[:-1], labels[1:]):
                trans_counts[(a, b)] += 1
                task_trans[(a, b)] += 1
            events = gripper_events(rows)
            near = np.zeros(L, dtype=bool)
            for a, b in events:
                near[max(0, a - BOUNDARY_RADIUS):min(L, b + BOUNDARY_RADIUS + 1)] = True
            if L > 1:
                step = np.linalg.norm(np.diff(v["action"], axis=0), axis=1)
                step_all.extend(step.tolist())
                bm = near[:-1]
                if bm.any():
                    step_bnd.extend(step[bm].tolist())
                if (~bm).any():
                    step_int.extend(step[~bm].tolist())
            bnd_fracs.append(float(near.mean()))
            task_eps[e] = {
                "state": (v["state"] - st_mean) / st_std,
                "action": v["action"],
                "labels": labels,
                "near": near,
                "len": L,
            }
        task_transitions[task] = dict(task_trans)
        task_stats[task] = {
            "episodes_complete": len(eps),
            "frames": int(sum(v["len"] for v in task_eps.values())),
            "boundary_frame_fraction": round(float(np.mean(np.concatenate([v["near"] for v in task_eps.values()]))), 4),
            "top_phases": [[k, int(c)] for k, c in task_phase.most_common(3)],
        }

        for H in HORIZONS:
            # leave-one-episode-out candidate library and query sampling
            for held, hv in task_eps.items():
                lib_states, lib_labels, lib_chunks = [], [], []
                for e, v in task_eps.items():
                    if e == held:
                        continue
                    keep = max(0, v["len"] - (H - 1))
                    if keep <= 0:
                        continue
                    lib_states.append(v["state"][:keep])
                    lib_labels.extend(v["labels"][:keep])
                    a = v["action"]
                    lib_chunks.append(np.stack([a[i:i + H] for i in range(keep)], 0))
                if not lib_states:
                    continue
                lib_s = np.concatenate(lib_states, 0)
                lib_c = np.concatenate(lib_chunks, 0)
                lib_lab = np.array(lib_labels)
                qL = max(0, hv["len"] - (H - 1))
                if qL <= 0:
                    continue
                # action mean baseline per step
                mean_action = lib_c.reshape(-1, lib_c.shape[-1]).mean(0)
                qidx = np.arange(qL)
                if qL > MAX_QUERIES_PER_TASK:
                    qidx = np.sort(RNG.choice(qL, MAX_QUERIES_PER_TASK, replace=False))
                qs = hv["state"][qidx]
                qa = np.stack([hv["action"][i:i + H] for i in qidx], 0)
                qlab = [hv["labels"][i] for i in qidx]
                # distances blockwise
                # normalize by number of candidate states; use local indexing
                qsq = (qs * qs).sum(1)
                csq = (lib_s * lib_s).sum(1)
                dist = qsq[:, None] + csq[None, :] - 2.0 * (qs @ lib_s.T)
                nn = np.argmin(dist, axis=1)
                # phase-conditioned nearest: mask mismatched labels
                phase_nn = nn.copy()
                fallback = 0
                for qi, lab in enumerate(qlab):
                    cand = np.flatnonzero(lib_lab == lab)
                    if cand.size == 0:
                        fallback += 1
                        continue
                    sub = dist[qi, cand]
                    phase_nn[qi] = cand[int(np.argmin(sub))]
                d = hv["near"][qidx]
                # compute squared error over action chunks, normalized by action variance
                var = (act_std * act_std)
                g_err = ((lib_c[nn] - qa) ** 2) / var[None, None, :]
                p_err = ((lib_c[phase_nn] - qa) ** 2) / var[None, None, :]
                m_err = ((mean_action[None, None, :] - qa) ** 2) / var[None, None, :]
                a = agg[H]
                a["global_mse"] += float(g_err.sum())
                a["phase_mse"] += float(p_err.sum())
                a["mean_mse"] += float(m_err.sum())
                a["phase_fallback"] += fallback
                a["n"] += int(g_err.size)
                if d.any():
                    a["global_b_mse"] += float(g_err[d].sum())
                    a["phase_b_mse"] += float(p_err[d].sum())
                    a["mean_b_mse"] += float(m_err[d].sum())
                    a["nb"] += int(g_err[d].size)
                if (~d).any():
                    a["global_i_mse"] += float(g_err[~d].sum())
                    a["phase_i_mse"] += float(p_err[~d].sum())
                    a["mean_i_mse"] += float(m_err[~d].sum())
                    a["ni"] += int(g_err[~d].size)

    retrieval = {}
    for H in HORIZONS:
        a = agg[H]
        retrieval[str(H)] = {
            "queries": int(a["n"] / (H * 16)),  # approximate frame count
            "global_nmse": round(a["global_mse"] / a["n"], 5),
            "phase_nmse": round(a["phase_mse"] / a["n"], 5),
            "mean_nmse": round(a["mean_mse"] / a["n"], 5),
            "global_rel_rmse_vs_mean": round(math.sqrt(a["global_mse"] / a["mean_mse"]), 4),
            "phase_rel_rmse_vs_mean": round(math.sqrt(a["phase_mse"] / a["mean_mse"]), 4),
            "phase_vs_global_mse_ratio": round(a["phase_mse"] / a["global_mse"], 4),
            "boundary_global_nmse": round(a["global_b_mse"] / max(a["nb"], 1), 5),
            "boundary_phase_nmse": round(a["phase_b_mse"] / max(a["nb"], 1), 5),
            "boundary_mean_nmse": round(a["mean_b_mse"] / max(a["nb"], 1), 5),
            "interior_global_nmse": round(a["global_i_mse"] / max(a["ni"], 1), 5),
            "interior_phase_nmse": round(a["phase_i_mse"] / max(a["ni"], 1), 5),
            "phase_fallback_count": int(a["phase_fallback"]),
        }

    # transition reuse across tasks
    tasks_with_trans = {k: v for k, v in task_transitions.items() if v}
    trans_task_support = collections.defaultdict(int)
    for task, tc in tasks_with_trans.items():
        for tr in tc:
            trans_task_support[tr] += 1
    top_trans = sorted(trans_task_support.items(), key=lambda x: (-x[1], -trans_counts[x[0]]))[:12]

    total_frames = sum(phase_frame_counts.values())
    def pct(a):
        a = np.asarray(a, dtype=float)
        if a.size == 0:
            return {}
        return {f"p{p}": round(float(np.percentile(a, p)), 5) for p in (50, 90, 99)} | {
            "mean": round(float(a.mean()), 5), "max": round(float(a.max()), 5), "n": int(a.size)}

    out = {
        "source": "workspace/exp/duo_rows_cache/*.json (official G1_Dex1 demo rows)",
        "boundary_stats": {
            "episode_boundary_frame_fraction_mean": round(float(np.mean(bnd_fracs)), 4),
            "episode_boundary_frame_fraction_p50": round(float(np.median(bnd_fracs)), 4),
            "action_step_norm_all": pct(step_all),
            "action_step_norm_boundary": pct(step_bnd),
            "action_step_norm_interior": pct(step_int),
            "boundary_over_interior_p50": round(float(np.median(step_bnd)) / float(np.median(step_int)), 3),
            "boundary_over_interior_mean": round(float(np.mean(step_bnd)) / float(np.mean(step_int)), 3),
        },
        "tasks_used": tasks_used,
        "episodes_used": episodes_used,
        "frames_used": frames_used,
        "phase_definition": "per-arm label from gripper aperture (<1.5 closed) and EE xyz speed (>0.03 m/s moving); pair of left|right labels",
        "phase_frame_pct": {k: round(100.0 * v / total_frames, 3) for k, v in phase_frame_counts.most_common(15)},
        "top_transitions_across_tasks": [
            {"from": a, "to": b, "tasks_support": int(s), "count": int(trans_counts[(a, b)])}
            for (a, b), s in top_trans
        ],
        "unique_phase_pairs": len(phase_frame_counts),
        "tasks": task_stats,
        "retrieval": retrieval,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: out[k] for k in ("tasks_used", "episodes_used", "frames_used", "unique_phase_pairs", "retrieval", "phase_frame_pct")}, ensure_ascii=False, indent=2)[:6000])
    print("top transitions:", out["top_transitions_across_tasks"][:8])

if __name__ == "__main__":
    main()
