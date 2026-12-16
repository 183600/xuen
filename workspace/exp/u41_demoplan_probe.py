#!/usr/bin/env python3
"""U41 probe: demonstration-corpus structure and action-chunk predictability from cached official demos.

Sources: workspace/exp/duo_rows_cache/*.json (HF datasets-server rows, 100 rows/page).
Measured facts only. No claim about evaluator dynamics or absolute benchmark success.
"""
import collections
import glob
import json
import os
import numpy as np

CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "duo_rows_cache")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "u41_demoplan_probe_results.json")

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
GRIPPER_KEYS = ["action.left_gripper", "action.right_gripper"]
H_MAX = 16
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
    # Drop the trailing episode: page cache truncates it for several tasks.
    if len(eps) > 1:
        eps.pop(max(eps))
    return eps


def gripper_events(rows):
    """Connected runs where either gripper action changes by > EVENT_THRESH per frame."""
    n = len(rows)
    if n < 2:
        return [], np.zeros(0, dtype=bool)
    active = np.zeros(n, dtype=bool)
    for k in GRIPPER_KEYS:
        x = np.array([r[k] for r in rows], dtype=np.float64)
        d = np.abs(np.diff(x))
        active[:-1] |= d > EVENT_THRESH
        active[1:] |= d > EVENT_THRESH
    # count connected components of changed frames, merging gaps <= 2 frames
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
    # merge close events
    merged = []
    for a, b in events:
        if merged and a - merged[-1][1] <= 2:
            merged[-1] = (merged[-1][0], b)
        else:
            merged.append((a, b))
    return merged, active


def pct(a, ps=(50, 90, 99)):
    a = np.asarray(a, dtype=np.float64)
    if a.size == 0:
        return {}
    d = {f"p{p}": float(np.percentile(a, p)) for p in ps}
    d.update({"mean": float(a.mean()), "max": float(a.max()), "n": int(a.size)})
    return d


def main():
    files = glob.glob(os.path.join(CACHE, "*.json"))
    by_task = collections.defaultdict(list)
    for f in files:
        task = os.path.basename(f).rsplit("_", 1)[0]
        by_task[task].append(f)

    corpus = {}
    all_ep_lengths = []
    all_events_per_ep = []
    all_boundary_frac = []
    all_action_step = []
    all_boundary_step = []
    all_interior_step = []

    # per-horizon normalized errors for retrieval and mean baseline
    err_ret = [[] for _ in range(H_MAX)]
    err_mean = [[] for _ in range(H_MAX)]
    err_ret_boundary = [[] for _ in range(H_MAX)]
    err_ret_interior = [[] for _ in range(H_MAX)]
    q_count = 0
    q_boundary = 0

    for task in sorted(by_task):
        eps = load_task(by_task[task])
        if not eps:
            continue
        task_eps = {}
        ep_lengths = []
        task_events = 0
        all_actions = np.concatenate([v["action"] for v in eps.values()], axis=0)
        act_mean = all_actions.mean(axis=0)
        act_std = np.maximum(all_actions.std(axis=0), 1e-6)
        all_state = np.concatenate([v["state"] for v in eps.values()], axis=0)
        st_mean = all_state.mean(axis=0)
        st_std = np.maximum(all_state.std(axis=0), 1e-6)

        # corpus + phase stats
        for e, v in eps.items():
            L = len(v["rows"])
            ep_lengths.append(L)
            all_ep_lengths.append(L)
            events, active = gripper_events(v["rows"])
            task_events += len(events)
            all_events_per_ep.append(len(events))
            rad = BOUNDARY_RADIUS
            near = np.zeros(L, dtype=bool)
            for a, b in events:
                near[max(0, a - rad):min(L, b + rad + 1)] = True
            all_boundary_frac.append(float(near.mean()))
            # per-frame action step norm
            if L > 1:
                step = np.linalg.norm(np.diff(v["action"], axis=0), axis=1)
                all_action_step.extend(step.tolist())
                bm = near[:-1]
                if bm.any():
                    all_boundary_step.extend(step[bm].tolist())
                if (~bm).any():
                    all_interior_step.extend(step[~bm].tolist())
            task_eps[e] = {
                "state": (v["state"] - st_mean) / st_std,
                "action": v["action"],
                "len": L,
                "near": near,
            }

        # leave-one-episode-out retrieval
        for held, hv in task_eps.items():
            lib_states = []
            lib_chunks = []
            for e, v in task_eps.items():
                if e == held:
                    continue
                s = v["state"]
                a = v["action"]
                # keep frames whose next H_MAX actions stay in the same episode
                keep = max(0, v["len"] - (H_MAX - 1))
                if keep <= 0:
                    continue
                lib_states.append(s[:keep])
                lib_chunks.append(np.stack([a[i:i + H_MAX] for i in range(keep)], axis=0))
            if not lib_states:
                continue
            lib_s = np.concatenate(lib_states, axis=0)
            lib_chunks = np.concatenate(lib_chunks, axis=0)
            lib_sq = (lib_s * lib_s).sum(axis=1)
            qL = max(0, hv["len"] - (H_MAX - 1))
            if qL <= 0:
                continue
            stride = max(1, qL // 30)
            q_idx = np.arange(0, qL, stride)
            for ti in q_idx:
                q = hv["state"][ti]
                dist = (q * q).sum() + lib_sq - 2.0 * (lib_s @ q)
                j = int(np.argmin(dist))
                pred = lib_chunks[j]
                true = hv["action"][ti:ti + H_MAX]
                mean_pred = act_mean[None, :]
                # normalized squared error per step
                rs = ((pred - true) / act_std[None, :]) ** 2
                ms = ((mean_pred - true) / act_std[None, :]) ** 2
                is_b = bool(hv["near"][ti])
                q_count += 1
                q_boundary += int(is_b)
                for k in range(H_MAX):
                    err_ret[k].append(float(rs[k].mean()))
                    err_mean[k].append(float(ms[k].mean()))
                    if is_b:
                        err_ret_boundary[k].append(float(rs[k].mean()))
                    else:
                        err_ret_interior[k].append(float(rs[k].mean()))

        corpus[task] = {
            "episodes_complete": len(eps),
            "frames": int(sum(ep_lengths)),
            "episode_len_p50": float(np.median(ep_lengths)),
            "episode_len_min": int(min(ep_lengths)),
            "episode_len_max": int(max(ep_lengths)),
            "gripper_event_count": int(task_events),
            "gripper_events_per_episode": float(task_events / max(1, len(eps))),
        }

    # aggregate horizon curves
    horizon = {}
    for k in range(H_MAX):
        rm = np.array(err_ret[k])
        mm = np.array(err_mean[k])
        # relative RMSE vs mean-action baseline (both normalized by action std)
        rel = float(np.sqrt(rm.mean() / max(mm.mean(), 1e-12))) if rm.size else None
        b = np.array(err_ret_boundary[k])
        it = np.array(err_ret_interior[k])
        horizon[str(k + 1)] = {
            "n": int(rm.size),
            "retrieval_nmse": float(rm.mean()) if rm.size else None,
            "mean_baseline_nmse": float(mm.mean()) if mm.size else None,
            "relative_rmse_vs_mean": rel,
            "boundary_nmse": float(b.mean()) if b.size else None,
            "interior_nmse": float(it.mean()) if it.size else None,
            "boundary_over_interior": float(b.mean() / max(it.mean(), 1e-12))
            if b.size and it.size else None,
        }

    result = {
        "source": "workspace/exp/duo_rows_cache/*.json (HF datasets-server rows, official G1_Dex1 demos)",
        "dt_assumed": 1.0 / 30.0,
        "tasks_loaded": len(corpus),
        "episodes_total_complete": int(sum(v["episodes_complete"] for v in corpus.values())),
        "frames_total_complete": int(sum(v["frames"] for v in corpus.values())),
        "corpus": corpus,
        "aggregate": {
            "episode_len": pct(all_ep_lengths, (50, 90, 99)),
            "gripper_events_per_episode": pct(all_events_per_ep, (50, 90, 99)),
            "boundary_frame_fraction": pct(all_boundary_frac, (50, 90, 99)),
            "action_step_norm_all": pct(all_action_step, (50, 90, 99)),
            "action_step_norm_boundary": pct(all_boundary_step, (50, 90, 99)),
            "action_step_norm_interior": pct(all_interior_step, (50, 90, 99)),
            "boundary_over_interior_step_p50": float(
                np.percentile(all_boundary_step, 50) / max(np.percentile(all_interior_step, 50), 1e-12)
            ) if all_boundary_step and all_interior_step else None,
        },
        "retrieval": {
            "queries": q_count,
            "queries_near_boundary": q_boundary,
            "boundary_query_fraction": float(q_boundary / max(1, q_count)),
            "horizon": horizon,
        },
    }
    with open(OUT, "w") as f:
        json.dump(result, f, indent=2)
    print(json.dumps({k: v for k, v in result.items() if k != "corpus"}, indent=2))


if __name__ == "__main__":
    main()
