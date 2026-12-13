"""U22 evidence: contact-phase decomposition (CPG) + haptic-empathic intent (HEAR).

Two experiments, each explicit about what it is and is NOT.

E1 (DATA-GROUNDED, B-level).  From the public UniBot-V1 G1 demonstrations
(unitreerobotics/G1_Dex1_<Task>, LeRobot v3.0, 30 fps, rows cached under
./duo_rows_cache and ./r16_rows_cache) we identify the per-joint servo model

        q[t+1] - q[t] = kappa * (q_cmd[t-lag] - q[t]) + eps

and use the *tracking residual* as the sensorless "virtual torque" channel.
On this channel we test two things that the Contact-Phase Graph (I52) assumes:

  E1a  separatedness : the standardised residual magnitude separates free
                       motion from load-bearing (hold) motion, per arm.
  E1b  decomposability : an unsupervised change-point segmentation on
                       [residual, gripper closure, |EE vertical velocity|]
                       recovers a small number of phases whose boundaries
                       align with the observable gripper open/close events.

This is evidence about plant observability and phase structure, NOT about
UniBot task success.  Frames after the cache horizon can be truncated.

E2 (SYNTHETIC, mechanism check).  We simulate the external wrench seen while
a human guides / resists / takes over / disturbs the arm, add GTO estimation
noise, and test whether a small feature classifier + confidence gate recovers
the intent class and, critically, how often a *wrong* "comply" decision is
emitted.  Numbers are properties of the stated generative model, not robot data.

Run:  PYTHONPATH=.pylibs python3 exp/contact_phase_sim.py
"""
import glob
import json
import os
import re
import statistics as st

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "contact_phase_results.json")
CACHES = [os.path.join(HERE, "duo_rows_cache"), os.path.join(HERE, "r16_rows_cache")]

GRIP_OPEN = 4.0
GRIP_CLOSED = 1.5
LAGS = (0, 1, 2, 3, 4)

TASKS = ["HangCup", "Unlock", "PlugInEthernet", "ZipUp", "ArrangePlates",
         "FoldTowel", "PourOutMedicine", "DisconnectEthernet", "PlugCharger",
         "ArrangePlates"]


# --------------------------------------------------------------------- loading
def load_rows(task):
    """Merge the cached row pages for one task (dedupe by row_idx)."""
    seen = {}
    pat = re.compile(re.escape(task) + r"_(\d+)\.json$")
    files = []
    for cache in CACHES:
        for p in glob.glob(os.path.join(cache, task + "_*.json")):
            m = pat.search(os.path.basename(p))
            if m:
                files.append((int(m.group(1)), p))
    for _, p in sorted(files):
        try:
            with open(p) as f:
                d = json.load(f)
        except (OSError, ValueError):
            continue
        for r in d.get("rows", []):
            key = (int(r.get("row_idx", r["row"].get("index", -1))),)
            seen[key] = r.get("row", r)
    return list(seen.values())


def episodes(rows):
    eps = {}
    for tr in rows:
        eps.setdefault(int(tr["episode_index"]), []).append(
            (int(tr["frame_index"]), tr))
    out = []
    for ei in sorted(eps):
        fr = sorted(eps[ei], key=lambda x: x[0])
        out.append((ei, [t for _, t in fr]))
    return out


def col(frames, key, dim):
    vals = []
    for t in frames:
        v = t.get(key)
        if v is None:
            return None
        v = np.asarray(v, dtype=np.float64).ravel()
        if v.size != dim:
            return None
        vals.append(v)
    return np.asarray(vals)


# --------------------------------------------------------- servo identification
def identify_servo(q, qc):
    T = len(q)
    best = None
    for lag in LAGS:
        ks, res = [], []
        for j in range(q.shape[1]):
            xs, ys = [], []
            for t in range(lag, T - 1):
                xs.append(qc[t - lag, j] - q[t, j])
                ys.append(q[t + 1, j] - q[t, j])
            xs = np.asarray(xs)
            ys = np.asarray(ys)
            den = float(xs @ xs)
            k = float(xs @ ys / den) if den > 1e-12 else 0.0
            ks.append(k)
            res.append(np.median(np.abs(ys - k * xs)) if ys.size else 0.0)
        score = float(np.mean(res))
        if best is None or score < best["score"]:
            best = {"lag": lag, "kappa": np.asarray(ks), "res_med": np.asarray(res),
                    "score": score}
    return best


def residual(q, qc, kappa, lag):
    T = len(q)
    r = np.zeros((T - 1, q.shape[1]))
    for t in range(lag, T - 1):
        r[t - lag] = (q[t + 1] - q[t]) - kappa * (qc[t - lag] - q[t])
    return r


def auroc(pos, neg):
    pos = np.asarray(pos, dtype=np.float64).ravel()
    neg = np.asarray(neg, dtype=np.float64).ravel()
    if pos.size == 0 or neg.size == 0:
        return float("nan")
    allv = np.concatenate([pos, neg])
    order = np.argsort(allv, kind="mergesort")
    ranks = np.empty_like(order, dtype=np.float64)
    ranks[order] = np.arange(1, allv.size + 1)
    vals = allv[order]
    i = 0
    while i < vals.size:
        j = i
        while j + 1 < vals.size and vals[j + 1] == vals[i]:
            j += 1
        if j > i:
            ranks[order[i:j + 1]] = (i + 1 + j + 1) / 2.0
        i = j + 1
    rp = ranks[:pos.size].sum()
    return float((rp - pos.size * (pos.size + 1) / 2.0) / (pos.size * neg.size))


# ------------------------------------------------------- change-point segmenter
def binseg(X, penalty, min_size=15):
    """Greedy binary segmentation with an L2 cost and a BIC-style penalty.

    Cost via prefix sums so each split is vectorised over candidate cut points.
    """
    X = np.asarray(X, dtype=np.float64)
    n, d = X.shape
    P = np.vstack([np.zeros(d), np.cumsum(X, axis=0)])
    Q = np.vstack([np.zeros(d), np.cumsum(X ** 2, axis=0)])

    def cost(a, b):
        n_ab = b - a
        s1 = P[b] - P[a]
        s2 = Q[b] - Q[a]
        return float(np.sum(s2) - np.sum(s1 * s1) / max(n_ab, 1))

    cps = []
    segments = [(0, n)]
    while len(cps) < 32:
        best = None
        for (a, b) in segments:
            if b - a < 2 * min_size:
                continue
            c = np.arange(a + min_size, b - min_size + 1)
            if c.size == 0:
                continue
            n1 = c - a
            n2 = b - c
            s1a = P[c] - P[a]
            q1a = Q[c] - Q[a]
            s2b = P[b] - P[c]
            q2b = Q[b] - Q[c]
            c_ac = np.sum(q1a, axis=1) - np.sum(s1a * s1a, axis=1) / n1
            c_cb = np.sum(q2b, axis=1) - np.sum(s2b * s2b, axis=1) / n2
            gain = cost(a, b) - (c_ac + c_cb)
            k = int(np.argmax(gain))
            if best is None or gain[k] > best[0]:
                best = (float(gain[k]), a, int(c[k]), b)
        if best is None or best[0] < penalty:
            break
        _, a, c, b = best
        cps.append(c)
        segments.remove((a, b))
        segments += [(a, c), (c, b)]
    return sorted(cps)


def episode_features(rec, arm):
    q, qc = rec[f"q_{arm}"], rec[f"qc_{arm}"]
    ident = identify_servo(q, qc)
    r = residual(q, qc, ident["kappa"], ident["lag"])
    T = len(r)
    scale = ident["res_med"] * 1.4826 + 1e-9
    s = np.linalg.norm(r / scale, axis=1)

    g = rec[f"g_{arm}"].ravel()[:T]
    gc = rec[f"gc_{arm}"].ravel()[:T]
    closure = np.clip((GRIP_OPEN + 0.5 - g) / (GRIP_OPEN + 0.5 - GRIP_CLOSED), 0, 1)
    z = rec[f"ez_{arm}"].ravel()[:T + 1]
    lift = np.zeros(T)
    for t in range(T):
        lift[t] = z[t] - z[max(0, t - 15)]
    return {"s": s, "closure": closure, "vz": np.abs(lift), "lift": lift,
            "gc": gc, "ident": ident, "T": T}


# ---------------------------------------------------------------------- E1
def run_e1(tasks):
    result = {"per_task": {}, "pooled": {"free_load_auc": [], "free_closed_auc": []}}
    for task in dict.fromkeys(tasks):
        rows = load_rows(task)
        if not rows:
            continue
        tstat = {"episodes": 0, "free_load_auc": [], "free_closed_auc": [],
                 "segments_per_episode": [], "phase_frames": [],
                 "boundary_recall": [], "boundary_precision": []}
        for _, frames in episodes(rows):
            rec = {"frame_index": np.asarray([t["frame_index"] for t in frames])}
            ok = True
            for arm in ("left", "right"):
                specs = [
                    (f"q_{arm}", "observation.state", "left_arm" if arm == "left" else "right_arm", 7, False),
                    (f"qc_{arm}", "action", "left_arm" if arm == "left" else "right_arm", 7, False),
                    (f"g_{arm}", "observation.state", "left_gripper" if arm == "left" else "right_gripper", 1, False),
                    (f"gc_{arm}", "action", "left_gripper" if arm == "left" else "right_gripper", 1, False),
                    (f"ez_{arm}", "observation.state", "left_ee_pose_gripper_base" if arm == "left" else "right_ee_pose_gripper_base", 6, True),
                ]
                for name, group, field, dim, take_z in specs:
                    src = f"{group}.{field}"
                    arr = col(frames, src, dim)
                    if arr is None:
                        ok = False
                        break
                    rec[name] = arr[:, 2:3] if take_z else arr
                if not ok:
                    break
            if not ok:
                continue
            tstat["episodes"] += 1

            for arm in ("left", "right"):
                f = episode_features(rec, arm)
                T = f["T"]
                if T < 40:
                    continue
                gc = f["gc"]
                free = gc > GRIP_OPEN
                closed = gc <= GRIP_CLOSED
                g = rec[f"g_{arm}"].ravel()[:T]
                hold = closed & (g <= 1.6) & (f["lift"] > 0.02)
                if free.sum() > 5 and hold.sum() > 5:
                    tstat["free_load_auc"].append(auroc(f["s"][hold], f["s"][free]))
                if free.sum() > 5 and closed.sum() > 5:
                    tstat["free_closed_auc"].append(auroc(f["s"][closed], f["s"][free]))

                # change-point decomposition on standardised features
                X = np.column_stack([
                    (f["s"] - f["s"].mean()) / (f["s"].std() + 1e-9),
                    (f["closure"] - f["closure"].mean()) / (f["closure"].std() + 1e-9),
                    (f["vz"] - f["vz"].mean()) / (f["vz"].std() + 1e-9),
                ])
                pen = 6.0 * np.log(max(T, 2))
                cps = binseg(X, pen)
                tstat["segments_per_episode"].append(len(cps) + 1)
                if len(cps) >= 1:
                    edges = [0] + cps + [T]
                    tstat["phase_frames"].extend(np.diff(edges).tolist())
                # observable gripper open/close events as a verifiable subset
                dgc = np.abs(np.diff(gc))
                gtruth = list(np.where(dgc > 0.5)[0])
                tol = 15
                if gtruth:
                    hit = sum(1 for b in gtruth if any(abs(b - c) <= tol for c in cps))
                    tstat["boundary_recall"].append(hit / len(gtruth))
                    if cps:
                        tp = sum(1 for c in cps if any(abs(c - b) <= tol for b in gtruth))
                        tstat["boundary_precision"].append(tp / len(cps))

        def med(v):
            v = [x for x in v if x == x]
            return round(float(st.median(v)), 4) if v else None

        result["per_task"][task] = {
            "episodes": tstat["episodes"],
            "free_load_auc": med(tstat["free_load_auc"]),
            "free_closed_auc": med(tstat["free_closed_auc"]),
            "segments_per_episode": med(tstat["segments_per_episode"]),
            "phase_frames_median": med(tstat["phase_frames"]),
            "boundary_recall_vs_gripper": med(tstat["boundary_recall"]),
            "boundary_precision_vs_gripper": med(tstat["boundary_precision"]),
        }
        result["pooled"]["free_load_auc"].extend(tstat["free_load_auc"])
        result["pooled"]["free_closed_auc"].extend(tstat["free_closed_auc"])

    def summary(v):
        v = [x for x in v if x == x]
        if not v:
            return {"n": 0}
        return {"n": len(v), "median": round(float(st.median(v)), 4),
                "q25": round(float(np.percentile(v, 25)), 4),
                "q75": round(float(np.percentile(v, 75)), 4)}

    result["pooled"] = {k: summary(v) for k, v in result["pooled"].items()}
    return result


# ---------------------------------------------------------------------- E2
def simulate_intent(rng, cls, T=90):
    """Return (force[T,3], robot velocity[T,3], object moved flag)."""
    v = np.zeros((T, 3))
    v[:, 0] = 0.10 + 0.02 * rng.standard_normal(T)          # nominal +x approach
    f = np.zeros((T, 3))
    t = np.arange(T)
    if cls == "assist":
        edge = 1.0 / (1.0 + np.exp(-(t - T / 3) / 4.0))
        f[:, 0] = 2.5 * edge + 0.25 * rng.standard_normal(T)
    elif cls == "halt":
        edge = 1.0 / (1.0 + np.exp(-(t - T / 3) / 4.0))
        f[:, 0] = -3.2 * edge + 0.25 * rng.standard_normal(T)
    elif cls == "takeover":
        f[:, 0] = 0.4 * rng.standard_normal(T)
        f[:, 1] = 1.4 + 0.2 * rng.standard_normal(T)         # sustained sideways
        v[:, 0] *= 0.15
    elif cls == "disturb":
        f += 0.25 * rng.standard_normal((T, 3))
        k = rng.integers(T // 3, 2 * T // 3)
        f[k:k + 4] += rng.standard_normal((min(4, T - k), 3)) * 8.0
    return f, v, cls == "takeover"


def feats(f, v):
    P = np.sum(f * v, axis=1)
    fp = np.linalg.norm(f, axis=1)
    df = np.linalg.norm(np.diff(f, axis=0), axis=1)
    same = np.sign(P)
    persist = np.abs(np.mean(np.sign(P[-20:])))
    return np.array([
        np.mean(np.sign(P) * np.sqrt(np.abs(P))),
        np.mean(fp),
        np.std(fp),
        np.mean(df) if df.size else 0.0,
        np.max(fp),
        persist,
    ])


def _e2_sweep(seed, mu, sd, W, b, classes):
    sweep = []
    for noise in (0.0, 0.5, 1.0, 2.0, 4.0):
        accs, unsafes = [], []
        for rep in range(5):
            rr = np.random.default_rng(seed + rep + 1)
            Xr, yr = [], []
            for ci, cls in enumerate(classes):
                for _ in range(80):
                    f, v, _ = simulate_intent(rr, cls)
                    f = f + noise * rr.standard_normal(f.shape)
                    Xr.append(feats(f, v))
                    yr.append(ci)
            Xr = (np.asarray(Xr) - mu) / sd
            pr = (Xr @ W + b).argmax(1)
            yr = np.asarray(yr)
            accs.append(float(np.mean(pr == yr)))
            unsafes.append(float(np.mean((yr != 0) & (pr == 0))))
        sweep.append({"force_noise": noise,
                      "acc_mean": round(float(np.mean(accs)), 4),
                      "unsafe_comply_mean": round(float(np.mean(unsafes)), 4)})
    return sweep


def run_e2(seed=20261213, n_per_class=400):
    rng = np.random.default_rng(seed)
    classes = ["assist", "halt", "takeover", "disturb"]
    X, y = [], []
    F, V = [], []
    for ci, cls in enumerate(classes):
        for _ in range(n_per_class):
            f, v, moved = simulate_intent(rng, cls)
            X.append(feats(f, v))
            F.append(f)
            V.append(v)
            y.append(ci)
    X = np.asarray(X)
    y = np.asarray(y)
    mu, sd = X.mean(0), X.std(0) + 1e-9
    Xn = (X - mu) / sd

    # stratified split
    idx = rng.permutation(len(y))
    cut = int(0.7 * len(y))
    tr, te = idx[:cut], idx[cut:]

    # LDA (shared covariance) fitted with numpy
    def fit_lda(Xtr, ytr):
        mus, pri = [], []
        for c in range(len(classes)):
            xc = Xtr[ytr == c]
            mus.append(xc.mean(0))
            pri.append(len(xc) / len(Xtr))
        mus = np.asarray(mus)
        S = np.zeros((Xtr.shape[1], Xtr.shape[1]))
        for c in range(len(classes)):
            d = Xtr[ytr == c] - mus[c]
            S += d.T @ d
        S /= max(len(Xtr) - len(classes), 1)
        S += 1e-6 * np.eye(S.shape[0])
        W = np.linalg.inv(S) @ mus.T
        b = -0.5 * np.sum(mus @ W, axis=1) + np.log(np.asarray(pri))
        return W, b

    W, b = fit_lda(Xn[tr], y[tr])
    logits = Xn[te] @ W + b
    pred = logits.argmax(1)
    acc = float(np.mean(pred == y[te]))
    cm = np.zeros((4, 4), dtype=int)
    for t_, p_ in zip(y[te], pred):
        cm[t_, p_] += 1
    recall = [round(float(np.mean(pred[y[te] == c] == c)), 4)
              for c in range(len(classes))]

    # confidence gate: only "comply" (assist/halt treated as admissible) when
    # posterior margin >= tau; otherwise default HOLD (mapped to halt here for
    # scoring, since HOLD is the safe action).
    prob = np.exp(logits - logits.max(1, keepdims=True))
    prob /= prob.sum(1, keepdims=True)
    margin = np.sort(prob, axis=1)[:, -1] - np.sort(prob, axis=1)[:, -2]
    truth = y[te]
    # unsafe = robot complies (ASSIST) when the human is stopping/taking/disturbing
    unsafe = (truth != 0) & (pred == 0)
    gated = margin < 0.45
    p_safe = pred.copy()
    p_safe[gated] = 1  # default HOLD
    unsafe_safe = (truth != 0) & (p_safe == 0)

    return {"seed": seed, "n": int(len(y)), "classes": classes,
            "accuracy_holdout": round(acc, 4),
            "recall_per_class": dict(zip(classes, recall)),
            "confusion": cm.tolist(),
            "unsafe_comply_raw": round(float(np.mean(unsafe)), 4),
            "unsafe_comply_gated": round(float(np.mean(unsafe_safe)), 4),
            "gate_fraction": round(float(np.mean(gated)), 4),
            "noise_sweep": _e2_sweep(seed, mu, sd, W, b, classes)}


def main():
    res = {
        "note": "E1 data-grounded on cached public demos; E2 synthetic mechanism check",
        "e1_contact_phase": run_e1(TASKS),
        "e2_haptic_intent": run_e2(),
    }
    with open(OUT, "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
