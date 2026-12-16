#!/usr/bin/env python3
"""U41 probe: shared-structure vs task-specificity for single-model multi-task
and hierarchical task decomposition. Offline analysis on cached official G1_Dex1
demo rows; measured facts only, not benchmark success evidence."""
import collections, glob, json, os
import numpy as np

CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "duo_rows_cache")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "u41_decomp_share_probe_results.json")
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
RNG = np.random.default_rng(20261216)

def vec(row, spec):
    out = []
    for k, dim in spec:
        v = row[k]
        out.extend(v if isinstance(v, list) else [v])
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
        eps[e] = {"state": state, "action": action}
    if len(eps) > 1:
        eps.pop(max(eps))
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
    events, i = [], 0
    while i < n:
        if active[i]:
            j = i
            while j + 1 < n and active[j + 1]:
                j += 1
            events.append((i, j)); i = j + 1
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
        by_task[os.path.basename(f).rsplit("_", 1)[0]].append(f)

    data = {}
    all_states, all_actions, all_tasks, all_phases, all_eps = [], [], [], [], []
    ep_len, events_per_ep = [], []
    for task in sorted(by_task):
        eps = load_task(by_task[task])
        if not eps:
            continue
        data[task] = {}
        for e, v in eps.items():
            n = len(v["state"])
            if n < 2:
                continue
            lg, rg = v["state"][:, 26], v["state"][:, 27]
            ll = arm_labels(lg, v["state"][:, 14:17])
            rl = arm_labels(rg, v["state"][:, 20:23])
            labels = [f"{a}|{b}" for a, b in zip(ll, rl)]
            data[task][e] = {"state": v["state"], "action": v["action"], "labels": labels}
            all_states.append(v["state"]); all_actions.append(v["action"])
            all_tasks.extend([task] * n); all_phases.extend(labels)
            all_eps.extend([(task, e)] * n)
            ep_len.append(n); events_per_ep.append(len(gripper_events([{"action.left_gripper": float(a[14]), "action.right_gripper": float(a[15])} for a in v["action"]])))

    S = np.concatenate(all_states, 0)
    A = np.concatenate(all_actions, 0)
    tasks = np.array(all_tasks)
    phases = np.array(all_phases)
    eps_arr = np.array([f"{t}#{e}" for t, e in all_eps])
    N = len(A)

    # global per-dim standardization for distance; raw action variance decomposition
    gmean = A.mean(0)
    ss_total = float(((A - gmean) ** 2).sum())

    def r2_for(groups):
        # categorical group means; R2 = 1 - SSE/SST (action vector-wise)
        sums = collections.defaultdict(lambda: [0.0, np.zeros(A.shape[1])])
        for i, g in enumerate(groups):
            s = sums[g]
            s[0] += 1; s[1] += A[i]
        means = {g: s[1] / s[0] for g, s in sums.items()}
        sse = 0.0
        for i, g in enumerate(groups):
            diff = A[i] - means[g]
            sse += float((diff * diff).sum())
        return 1.0 - sse / ss_total

    r2_task = r2_for(tasks.tolist())
    r2_phase = r2_for(phases.tolist())
    r2_joint = r2_for([f"{t}|{p}" for t, p in zip(tasks, phases)])
    # normalized residual variance by phase within task vs task within phase
    act_std = np.maximum(A.std(0), 1e-6)
    Sn = (S - S.mean(0)) / np.maximum(S.std(0), 1e-6)
    An = A / act_std

    # sample queries: up to 200 per task, excluding first/last frame
    q_idx = []
    for task in data:
        idx = [i for i, t in enumerate(tasks) if t == task]
        if len(idx) > 200:
            idx = np.sort(RNG.choice(idx, 200, replace=False)).tolist()
        q_idx.extend(idx)
    q_idx = np.array(q_idx)
    # library candidate pool sampled to keep matrix memory manageable (~8k frames)
    pool_idx = np.sort(RNG.choice(N, min(N, 8000), replace=False))

    # Precompute distances of all queries to candidate pool once (float32)
    cand_all = pool_idx
    P = Sn[cand_all].astype(np.float32)
    Q = Sn[q_idx].astype(np.float32)
    p_sq = (P * P).sum(1)
    # (n_q, n_cand)
    D = (Q * Q).sum(1)[:, None] + p_sq[None, :] - 2.0 * (Q @ P.T)
    q_tasks = tasks[q_idx]
    q_phases = phases[q_idx]
    q_eps = eps_arr[q_idx]
    c_tasks = tasks[cand_all]
    c_phases = phases[cand_all]
    c_eps = eps_arr[cand_all]
    targets = An[q_idx]
    base = float(((targets - targets.mean(0)) ** 2).mean())

    def knn_cross(mode, phase_filter=False):
        ests, tgs = [], []
        for i in range(len(q_idx)):
            if mode == "same_task":
                m = (c_tasks == q_tasks[i]) & (c_eps != q_eps[i])
            elif mode == "other_task":
                m = c_tasks != q_tasks[i]
            else:
                m = c_eps != q_eps[i]
            if phase_filter:
                m &= (c_phases == q_phases[i])
            d = D[i].copy()
            d[~m] = np.inf
            j = int(np.argmin(d))
            if not np.isfinite(d[j]):
                continue
            ests.append(An[cand_all[j]]); tgs.append(targets[i])
        ests = np.array(ests); tgs = np.array(tgs)
        mse = float(((ests - tgs) ** 2).mean())
        return {"queries": int(len(ests)), "nmse": mse,
                "mean_baseline_nmse": float(((tgs - tgs.mean(0)) ** 2).mean()),
                "relative_rmse_vs_mean": float(np.sqrt(mse / (((tgs - targets.mean(0)) ** 2).mean())))}

    results = {
        "source": "workspace/exp/duo_rows_cache/*.json (HF datasets-server rows, official G1_Dex1 demos)",
        "tasks_loaded": len(data),
        "episodes_loaded": sum(len(v) for v in data.values()),
        "frames_loaded": int(N),
        "decomposition": {
            "episode_len_p50": float(np.percentile(ep_len, 50)),
            "episode_len_mean": float(np.mean(ep_len)),
            "gripper_events_per_episode_mean": float(np.mean(events_per_ep)),
            "gripper_events_per_episode_p50": float(np.percentile(events_per_ep, 50)),
            "score_steps_mean_all32": 2.5625,
            "primitive_events_per_score_step_ratio": float(np.mean(events_per_ep) / 2.5625),
        },
        "variance_decomposition": {
            "r2_task_only": r2_task,
            "r2_phase_only": r2_phase,
            "r2_task_plus_phase": r2_joint,
            "r2_increment_of_phase_over_task": r2_joint - r2_task,
            "unique_phases_observed": int(len(set(phases))),
        },
        "retrieval": {
            "h1_all_tasks_leave_ep_out": knn_cross("all"),
            "h1_same_task_leave_ep_out": knn_cross("same_task"),
            "h1_other_task": knn_cross("other_task"),
            "h1_other_task_same_phase": knn_cross("other_task", phase_filter=True),
            "h1_same_task_same_phase": knn_cross("same_task", phase_filter=True),
        },
    }
    json.dump(results, open(OUT, "w"), ensure_ascii=False, indent=2)
    print(json.dumps(results, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
