"""U24 offline check: does motion-phase (arc-length) alignment raise the
measured trajectory "modularity" of a task over plain clock-time alignment?

Reuses exp/duo_rows_cache (LeRobot rows, EE pose channels). For every episode
we build a 32-point bimanual EE trajectory two ways:
  time     : uniform in frame index (what u24_rag_path_analysis used)
  arc      : uniform in cumulative *EE path length* (motion phase)
Both are start-aligned (subtract first sample) before comparing, so only the
trajectory *shape* is scored.  Modularity = 1 - NN_prior / mean_prior.

No network. Run: PYTHONPATH=.pylibs python3 exp/u24_phase_align.py
"""
import collections
import json
import os
import re

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
N = 32


def load():
    fs = [f for f in os.listdir(os.path.join(HERE, "duo_rows_cache"))
          if f.endswith(".json")]
    rows = collections.defaultdict(list)
    for f in fs:
        d = json.load(open(os.path.join(HERE, "duo_rows_cache", f)))
        t = re.sub(r"_\d+\.json$", "", f)
        for rr in d["rows"]:
            r = rr["row"]
            rows[(t, int(r["episode_index"]))].append(r)
    out = {}
    for (t, e), rs in rows.items():
        rs.sort(key=lambda r: r["frame_index"])

        def arr(k):
            return np.array([r[k] if isinstance(r[k], list) else [np.nan] * 6
                             for r in rs], float)

        L, R = arr("observation.state.left_ee_pose_gripper_base")[:, :3], \
            arr("observation.state.right_ee_pose_gripper_base")[:, :3]
        if len(L) < 8 or not np.isfinite(L).all() or not np.isfinite(R).all():
            continue
        out[(t, e)] = (L, R)
    return out


def resample(seq, phase, n=N):
    """Interpolate `seq` at n uniform points of normalized `phase`."""
    xp = np.asarray(phase, float)
    xp = np.maximum.accumulate(xp)          # enforce monotone for np.interp
    dst = np.linspace(0, 1, n)
    return np.stack([np.interp(dst, xp, seq[:, c]) for c in range(seq.shape[1])], 1)


def build(L, R, mode):
    if mode == "time":
        dst = np.linspace(0, 1, N)
        l = np.stack([np.interp(dst, np.linspace(0, 1, len(L)), L[:, c])
                      for c in range(3)], 1)
        r = np.stack([np.interp(dst, np.linspace(0, 1, len(R)), R[:, c])
                      for c in range(3)], 1)
    else:
        # motion phase = cumulative bimanual path length, normalized
        Lp, Rp = L - L[0], R - R[0]
        sp = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(Lp, axis=0), axis=1)
                                  + np.linalg.norm(np.diff(Rp, axis=0), axis=1))]
        if sp[-1] <= 1e-9:
            sp = np.linspace(0, 1, len(L))
        phase = sp / sp[-1]
        l, r = resample(L, phase), resample(R, phase)
    l, r = l - l[0], r - r[0]
    return np.concatenate([l, r], 1)


def rms(a, b):
    return float(np.sqrt(np.mean((a - b) ** 2)))


def score(data, mode):
    byt = collections.defaultdict(list)
    for (t, e), (L, R) in data.items():
        byt[t].append(build(L, R, mode))
    per, allw = {}, []
    for t, Hs in byt.items():
        if len(Hs) < 2:
            continue
        nn = [min(rms(Hs[i], Hs[j]) for j in range(len(Hs)) if j != i)
              for i in range(len(Hs))]
        meanp = [rms(Hs[i], np.mean([Hs[j] for j in range(len(Hs)) if j != i], 0))
                 for i in range(len(Hs))]
        allw += nn
        per[t] = {"n": len(Hs), "nn": np.mean(nn), "mean": np.mean(meanp),
                  "m": float(1 - np.mean(nn) / np.mean(meanp))}
    return per, float(np.mean(allw))


if __name__ == "__main__":
    data = load()
    res = {}
    for mode in ("time", "arc"):
        per, _ = score(data, mode)
        for t, v in per.items():
            res.setdefault(t, {})[mode] = round(100 * v["m"], 1)
            res[t]["n"] = v["n"]
    rows = []
    for t, v in res.items():
        if "time" in v and "arc" in v:
            rows.append((t, v["n"], v["time"], v["arc"], round(v["arc"] - v["time"], 1)))
    rows.sort(key=lambda r: -r[4])
    out = {
        "definition": "modularity m = 100*(1 - NN_prior/mean_prior), %; "
                      "arc = resample by cumulative EE path length",
        "n_episodes": len(data), "n_tasks": len(rows),
        "mean_time": round(float(np.mean([r[2] for r in rows])), 1),
        "mean_arc": round(float(np.mean([r[3] for r in rows])), 1),
        "mean_delta": round(float(np.mean([r[4] for r in rows])), 1),
        "per_task": [{"task": r[0], "n": r[1], "m_time": r[2], "m_arc": r[3],
                      "delta": r[4]} for r in rows],
    }
    p = os.path.join(HERE, "u24_phase_align.json")
    json.dump(out, open(p, "w"), indent=2, ensure_ascii=False)
    print(json.dumps(out, indent=2, ensure_ascii=False))
