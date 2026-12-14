"""U24 offline checks: (a) leaderboard variance decomposition / routing headroom,
(b) real demonstration EE-trajectory retrieval geometry.

Data sources (local, no network needed):
  r16_leaderboard_data.json   full leaderboard JSON (8 generalists x 32 tasks)
  duo_rows_cache/*.json       HF datasets-server rows cache (LeRobot v3.0),
                              15 tasks x ~3000 frames, both joint and EE channels.
"""

import collections
import json
import os
import re

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def leaderboard_decomp():
    d = json.load(open(os.path.join(HERE, "r16_leaderboard_data.json")))
    tasks, models = d["tasks"], d["models"]
    M = np.array(
        [[m["task_metrics"][i]["success_rate"] for i in range(len(tasks))]
         for m in models], float)
    I, J = M.shape
    gm = M.mean()
    rm = M.mean(axis=1, keepdims=True)
    cm = M.mean(axis=0, keepdims=True)
    res = M - rm - cm + gm
    ss_tot = ((M - gm) ** 2).sum()
    ss_model = (J * (rm - gm) ** 2).sum()
    ss_task = (I * (cm - gm) ** 2).sum()
    ss_int = (res ** 2).sum()
    srt = np.sort(M, axis=0)
    gap = srt[-1] - srt[-2]
    best = [int(np.argmax(M[:, j])) for j in range(J)]
    cnt = collections.Counter(best)
    p = np.array(list(cnt.values())) / J
    entropy = -(p * np.log(p)).sum() / np.log(I)
    out = {
        "variance_decomp_pct": {
            "model": round(100 * ss_model / ss_tot, 1),
            "task": round(100 * ss_task / ss_tot, 1),
            "interaction": round(100 * ss_int / ss_tot, 1),
        },
        "best_model_entropy_norm": round(float(entropy), 3),
        "best_model_counts": {models[k]["model_name"]: v
                              for k, v in sorted(cnt.items(), key=lambda kv: -kv[1])},
        "routing_ceiling_SR": round(float(srt[-1].mean()), 2),
        "ensemble_mean_SR": round(float(M.mean()), 2),
        "routing_delta_pp_over_best_generalist":
            round(float(srt[-1].mean() - max(m["avg_success_rate"] for m in models)), 2),
        "best_second_gap_mean_pp": round(float(gap.mean()), 2),
        "frac_tasks_gap_lt_3pp": round(float((gap < 3.0).mean()), 2),
    }
    return out


def traj_retrieval(N=32):
    fs = [f for f in os.listdir(os.path.join(HERE, "duo_rows_cache"))
          if f.endswith(".json")]
    rows = collections.defaultdict(list)
    for f in fs:
        d = json.load(open(os.path.join(HERE, "duo_rows_cache", f)))
        for rr in d["rows"]:
            r = rr["row"]
            t = re.sub(r"_\d+\.json$", "", f)
            rows[(t, int(r["episode_index"]))].append(r)
    data = {}
    for (t, e), rs in rows.items():
        rs.sort(key=lambda r: r["frame_index"])

        def arr(k):
            return np.array([r[k] if isinstance(r[k], list) else [np.nan] * 6
                             for r in rs], float)

        L = arr("observation.state.left_ee_pose_gripper_base")[:, :3]
        R = arr("observation.state.right_ee_pose_gripper_base")[:, :3]
        if len(L) < 8:
            continue
        src = np.linspace(0, 1, len(L))
        dst = np.linspace(0, 1, N)
        l = np.stack([np.interp(dst, src, L[:, c]) for c in range(3)], 1)
        r = np.stack([np.interp(dst, src, R[:, c]) for c in range(3)], 1)
        l, r = l - l[0], r - r[0]          # start-align: object placement is the variation
        data[(t, e)] = np.concatenate([l, r], 1)
    byt = collections.defaultdict(list)
    for (t, e), H in data.items():
        byt[t].append(H)

    def rms(a, b):
        return float(np.sqrt(np.mean((a - b) ** 2)))

    within, cross, task_out = [], [], {}
    for t, Hs in byt.items():
        if len(Hs) < 2:
            continue
        pw = [rms(Hs[i], Hs[j]) for i in range(len(Hs)) for j in range(i + 1, len(Hs))]
        nn = [min(rms(Hs[i], Hs[j]) for j in range(len(Hs)) if j != i)
              for i in range(len(Hs))]
        mean_pred = [rms(Hs[i], np.mean([Hs[j] for j in range(len(Hs)) if j != i], 0))
                     for i in range(len(Hs))]
        within += pw
        task_out[t] = {
            "n_ep": len(Hs),
            "within_rms_mean_m": round(float(np.mean(pw)), 4),
            "nn_prior_rms_m": round(float(np.mean(nn)), 4),
            "mean_prior_rms_m": round(float(np.mean(mean_pred)), 4),
            "retrieval_gain_over_mean_pct":
                round(float(100 * (1 - np.mean(nn) / np.mean(mean_pred))), 1),
        }
    for t1 in byt:
        for t2 in byt:
            if t2 <= t1:
                continue
            for a in byt[t1]:
                for b in byt[t2]:
                    cross.append(rms(a, b))
    return {
        "n_episodes": len(data),
        "n_tasks": len(byt),
        "within_rms_mean_m": round(float(np.mean(within)), 4),
        "cross_rms_mean_m": round(float(np.mean(cross)), 4),
        "within_over_cross": round(float(np.mean(within) / np.mean(cross)), 3),
        "mean_retrieval_gain_over_mean_pct":
            round(float(np.mean([v["retrieval_gain_over_mean_pct"]
                                 for v in task_out.values()])), 1),
        "per_task": task_out,
    }


if __name__ == "__main__":
    out = {
        "leaderboard": leaderboard_decomp(),
        "trajectory_retrieval": traj_retrieval(),
    }
    path = os.path.join(HERE, "u24_rag_path_analysis.json")
    json.dump(out, open(path, "w"), indent=2, ensure_ascii=False)
    print(json.dumps(out, indent=2, ensure_ascii=False))
