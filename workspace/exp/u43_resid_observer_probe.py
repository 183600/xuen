#!/usr/bin/env python3
"""U43 AdaResid probe: is the action->next-state residual predictable, and does
its AR(1) innovation spike at gripper (contact) events?

r_t = action_t - state_{t+1}  (per channel, per dim)
AR(1) per dim: rhat_t = rho * r_{t-1}; innovation e_t = r_t - rhat_t
Also compare a causal EMA bias estimator.
"""
import json, urllib.request, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np

DS = "https://datasets-server.huggingface.co/rows"
TASKS = ["HangCup", "PlugCharger", "ZipUp", "FoldTowel", "RemovePinnedNote", "OrganizeTools"]
OFFSETS = [0, 400, 900, 1600]
CHANNELS = ["left_arm", "right_arm", "left_ee_pose_gripper_base", "right_ee_pose_gripper_base"]


def fetch(task, off, length=80, tries=4):
    u = f"{DS}?dataset=unitreerobotics%2FG1_Dex1_{task}&config=default&split=train&offset={off}&length={length}"
    for _ in range(tries):
        try:
            with urllib.request.urlopen(u, timeout=40) as r:
                return task, off, [x["row"] for x in json.load(r)["rows"]]
        except Exception:
            time.sleep(2)
    return task, off, []


def segments(rows):
    cur = []
    last = None
    for r in rows:
        key = int(r["episode_index"])
        fi = int(r["frame_index"])
        if last is not None and (key != last[0] or fi != last[1] + 1):
            if len(cur) >= 4:
                yield cur
            cur = []
        cur.append(r)
        last = (key, fi)
    if len(cur) >= 4:
        yield cur


def gripper_events(sig):
    # state: open ~4.5, closed ~0
    state = 0 if sig[0] > 2 else 1
    ev = []
    for i, v in enumerate(sig):
        if state == 0 and v < 1.0:
            state = 1
            ev.append(("close", i))
        elif state == 1 and v > 3.5:
            state = 0
            ev.append(("open", i))
    return ev


def auc(pos, neg):
    if not pos or not neg:
        return None
    allv = [(x, 1) for x in pos] + [(x, 0) for x in neg]
    allv.sort()
    # rank-sum
    ranks = {}
    i = 0
    rsum_pos = 0.0
    n = len(allv)
    while i < n:
        j = i
        while j < n and allv[j][0] == allv[i][0]:
            j += 1
        avg = (i + 1 + j) / 2.0
        for k in range(i, j):
            if allv[k][1] == 1:
                rsum_pos += avg
        i = j
    n1, n0 = len(pos), len(neg)
    return (rsum_pos - n1 * (n1 + 1) / 2.0) / (n1 * n0)


with ThreadPoolExecutor(max_workers=6) as ex:
    got = list(ex.map(lambda t: [fetch(t, o) for o in OFFSETS], TASKS))

res = {"probe": "U43 AdaResid residual-predictability / contact-innovation probe",
       "date": "2026-12-16", "source": DS, "tasks": TASKS, "offsets": OFFSETS,
       "definition": "r_t=action_t-state_{t+1}; AR(1) rho per dim pooled; e_t=r_t-rho*r_{t-1}",
       "channels": {}, "events": {}}

# collect segments per task
segs_by_task = {}
for task, lst in zip(TASKS, got):
    rows = []
    for _, _, rr in lst:
        rows.extend(rr)
    segs_by_task[task] = list(segments(rows))

for ch in CHANNELS:
    Rs, Rs_prev, Es = [], [], []
    rho_num = rho_den = 0.0
    # first pass: estimate rho per dim
    seg_store = []
    for task, segs in segs_by_task.items():
        for seg in segs:
            s = np.array([np.atleast_1d(r[f"observation.state.{ch}"]) for r in seg], float)
            a = np.array([np.atleast_1d(r[f"action.{ch}"]) for r in seg], float)
            if s.shape != a.shape:
                continue
            r = a[:-1] - s[1:]          # length n-1
            if r.shape[0] < 3:
                continue
            seg_store.append((task, seg, s, a, r))
            rho_num += float((r[1:] * r[:-1]).sum())
            rho_den += float((r[:-1] ** 2).sum())
    rho = rho_num / rho_den if rho_den > 0 else 0.0
    # second pass: innovation + variance reduction
    r_all, e_all = [], []
    ev_pos, ev_neg = [], []
    for task, seg, s, a, r in seg_store:
        e = r[1:] - rho * r[:-1]
        r_all.append(r[1:].ravel()); e_all.append(e.ravel())
        # gripper events for both hands
        for side in ("left", "right"):
            sig = [float(np.atleast_1d(x[f"observation.state.{side}_gripper"])[0]) for x in seg]
            for typ, idx in gripper_events(sig):
                if typ != "close":
                    continue
                # state index idx -> residual index idx-1 (r_t uses s_{t+1})
                ri = idx - 1
                if 1 <= ri < e.shape[0] - 1:
                    win = np.abs(e[max(0, ri - 2):ri + 3]).max()
                    ev_pos.append(float(win))
    # negatives: innovations not within +-5 of any close event
    for task, seg, s, a, r in seg_store:
        e = r[1:] - rho * r[:-1]
        close_idx = set()
        for side in ("left", "right"):
            sig = [float(np.atleast_1d(x[f"observation.state.{side}_gripper"])[0]) for x in seg]
            for typ, idx in gripper_events(sig):
                if typ == "close":
                    for k in range(idx - 1 - 5, idx - 1 + 6):
                        close_idx.add(k)
        for i in range(e.shape[0]):
            if i not in close_idx:
                ev_neg.append(float(np.abs(e[i]).max()))
    R = np.concatenate(r_all); E = np.concatenate(e_all)
    var_r = float(np.var(R)); var_e = float(np.var(E))
    res["channels"][ch] = {
        "n_segments": len(seg_store),
        "n_samples": int(R.size),
        "rho_ar1": round(rho, 5),
        "var_residual": round(var_r, 8),
        "var_innovation": round(var_e, 8),
        "variance_reduction_frac": round(1.0 - var_e / var_r, 4) if var_r > 0 else None,
        "mean_abs_residual": round(float(np.abs(R).mean()), 6),
        "mean_abs_innovation": round(float(np.abs(E).mean()), 6),
    }
    res["events"][ch] = {
        "n_close_events": len(ev_pos),
        "mean_innov_event": round(float(np.mean(ev_pos)), 6) if ev_pos else None,
        "mean_innov_baseline": round(float(np.mean(ev_neg)), 6) if ev_neg else None,
        "event_baseline_ratio": round(float(np.mean(ev_pos) / np.mean(ev_neg)), 3) if ev_pos and ev_neg else None,
        "auc_innovation_event_vs_base": round(auc(ev_pos, ev_neg), 4) if auc(ev_pos, ev_neg) is not None else None,
    }

# aggregate event AUC across channels
aucs = [v["auc_innovation_event_vs_base"] for v in res["events"].values() if v["auc_innovation_event_vs_base"] is not None]
res["aggregate"] = {"mean_event_auc": round(float(np.mean(aucs)), 4) if aucs else None,
                    "min_event_auc": min(aucs) if aucs else None,
                    "max_event_auc": max(aucs) if aucs else None}
out = "/home/runner/work/xuen/xuen/workspace/exp/u43_resid_observer_probe_results.json"
json.dump(res, open(out, "w"), indent=1, ensure_ascii=False)
print(json.dumps(res, indent=1, ensure_ascii=False))
