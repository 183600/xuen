"""U24 offline checks (idea: affective computing x federated learning).

(a) Federation / personalization geometry of the public leaderboard snapshot.
(b) Appraisal-signal (valence / arousal / dominance proxies) from cached demos:
    surprise, tracking residual, pauses, concentration, and relation to task difficulty.

Local data only (network to leaderboard is WAF-blocked this round):
  r16_leaderboard_data.json   8 generalists x 32 tasks
  duo_rows_cache/*.json       15 tasks x 30 episodes LeRobot rows (joint + EE)
"""
import collections, json, os, re, glob
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))

TASK_MAP = {
    "HangCup": "Hang the Cup", "FruitCollection": "Fruit Basket Collection",
    "DisconnectEthernet": "Disconnect Ethernet", "ColorArrangement": "Color Arrangement",
    "OrganizeBookshelf": "Organize Bookshelf", "PlugCharger": "Plug Charger",
    "Unlock": "Unlock", "ArrangeTestTubes": "Arrange Test Tubes", "FoldTowel": "Fold Towel",
    "ZipUp": "Zip Up", "ConveyorSorting": "Conveyor Food Sorting",
    "PlugInEthernet": "Plug In Ethernet", "SyringeWaterTransfer": "Syringe Water Transfer",
    "ArrangePlates": "Clear Plates", "PourOutMedicine": "Open Pill Bottle",
}


def load_rows():
    rows = collections.defaultdict(list)
    for f in glob.glob(os.path.join(HERE, "duo_rows_cache", "*.json")):
        t = re.sub(r"_\d+\.json$", "", os.path.basename(f))
        d = json.load(open(f))
        for rr in d["rows"]:
            r = rr["row"]
            rows[(t, int(r["episode_index"]))].append(r)
    for k in rows:
        rows[k].sort(key=lambda r: r["frame_index"])
    return rows



def variance_decomp(M):
    I, J = M.shape
    gm = M.mean(); rm = M.mean(1, keepdims=True); cm = M.mean(0, keepdims=True)
    res = M - rm - cm + gm
    sst = ((M - gm) ** 2).sum()
    return {"model": round(100 * (J * (rm - gm) ** 2).sum() / sst, 1),
            "task": round(100 * (I * (cm - gm) ** 2).sum() / sst, 1),
            "interaction": round(100 * (res ** 2).sum() / sst, 1)}


def committee_curve(M, names):
    """Greedy client selection: maximise per-task max SR (oracle coverage)."""
    I, J = M.shape
    oracle = M.max(0)
    chosen, cur = [], np.full(J, -np.inf)
    curve = []
    for _ in range(I):
        best, bestv = None, -np.inf
        for i in range(I):
            if i in chosen:
                continue
            v = np.maximum(cur, M[i]).mean()
            if v > bestv:
                best, bestv = i, v
        chosen.append(best)
        cur = np.maximum(cur, M[best])
        covered = float((cur.mean() - M.mean(1).max()) / (oracle.mean() - M.mean(1).max()))
        curve.append({"k": len(chosen), "members": [names[i] for i in chosen],
                      "committee_SR": round(float(cur.mean()), 2),
                      "gap_captured_vs_best_single": round(covered, 3)})
    return curve


def topk_curve(M):
    J = M.shape[1]
    srt = np.sort(M, 0)[::-1]
    return [{"k": k, "topk_mean_SR": round(float(srt[:k].mean()), 2),
             "vs_oracle_pct": round(float(100 * srt[:k].mean() / srt[0].mean()), 1)}
            for k in range(1, M.shape[0] + 1)]

def federation(lb):
    tasks, models = lb["tasks"], lb["models"]
    M = np.array([[m["task_metrics"][i]["success_rate"] for i in range(len(tasks))]
                  for m in models], float)
    SS = np.array([[m["task_metrics"][i].get("step_score", np.nan) for i in range(len(tasks))]
                   for m in models], float)
    I, J = M.shape
    per_task_best = M.max(0)
    per_task_mean = M.mean(0)       # consensus/naive FedAvg student proxy
    best_global = M.mean(1).max()   # best fixed generalist
    gap12 = np.sort(M, 0)[-1] - np.sort(M, 0)[-2]
    # pairwise correlation of model per-task SR profiles
    C = np.corrcoef(M)
    iu = np.triu_indices(I, 1)
    # rank of each model per task (0=best)
    rank = np.argsort(np.argsort(-M, axis=0), axis=0)
    # per task: how many models are within 3pp of the best
    within3 = ((per_task_best[None, :] - M) <= 3.0).sum(0)
    # "personalization needed": best not the global-best model
    best_per = M.argmax(0)
    # disagreement weighted by how much it matters
    std = M.std(0)
    out = {
        "n_models": I, "n_tasks": J,
        "best_global_SR": round(float(best_global), 2),
        "per_task_oracle_SR": round(float(per_task_best.mean()), 2),
        "consensus_mean_SR": round(float(per_task_mean.mean()), 2),
        "personalization_gain_pp": round(float(per_task_best.mean() - best_global), 2),
        "oracle_minus_consensus_pp": round(float(per_task_best.mean() - per_task_mean.mean()), 2),
        "best_global_minus_consensus_pp": round(float(best_global - per_task_mean.mean()), 2),
        "mean_pairwise_model_corr": round(float(C[iu].mean()), 3),
        "min_pairwise_model_corr": round(float(C[iu].min()), 3),
        "mean_best_second_gap_pp": round(float(gap12.mean()), 2),
        "frac_tasks_gap_lt_3pp": round(float((gap12 < 3).mean()), 2),
        "frac_tasks_best_not_global_best": round(float((best_per != int(np.argmax(M.mean(1)))).mean()), 2),
        "mean_models_within_3pp_of_best": round(float(within3.mean()), 2),
        "mean_task_std_pp": round(float(std.mean()), 2),
        "personalization_gain_by_task": {
            tasks[j]: round(float(per_task_best[j] - per_task_mean[j]), 2) for j in range(J)
        },
        "model_pairwise_corr": {
            models[a]["model_name"]: {models[b]["model_name"]: round(float(C[a, b]), 2) for b in range(I)}
            for a in range(I)
        },
        "variance_decomp_pct": variance_decomp(M),
        "committee_curve": committee_curve(M, [m["model_name"] for m in models]),
        "topk_curve": topk_curve(M),
        "per_task": {
            tasks[j]: {
                "best": round(float(per_task_best[j]), 2),
                "consensus": round(float(per_task_mean[j]), 2),
                "gap12": round(float(gap12[j]), 2),
                "std": round(float(std[j]), 2),
                "best_model": models[int(best_per[j])]["model_name"],
                "within3": int(within3[j]),
            } for j in range(J)
        },
    }
    return M, tasks, models, out


def appraisal(rows):
    def arr(rs, k):
        return np.array([r[k] for r in rs], float)

    eps = {}
    for (t, e), rs in rows.items():
        if len(rs) < 16:
            continue
        ts = arr(rs, "timestamp")
        dt = np.diff(ts)
        if not np.all(dt > 0):
            dt = np.full(len(ts) - 1, np.median(dt[dt > 0]) if np.any(dt > 0) else 1/30)
        L = arr(rs, "observation.state.left_ee_pose_gripper_base")[:, :3]
        R = arr(rs, "observation.state.right_ee_pose_gripper_base")[:, :3]
        aL = arr(rs, "action.left_ee_pose_gripper_base")[:, :3]
        aR = arr(rs, "action.right_ee_pose_gripper_base")[:, :3]
        vL = np.diff(L, axis=0) / dt[:, None]
        vR = np.diff(R, axis=0) / dt[:, None]
        speed = np.sqrt(((vL ** 2).sum(1) + (vR ** 2).sum(1)) / 2)  # per-arm rms speed, m/s
        # constant-velocity prediction surprise on next frame
        predL = L[1:-1] + vL[:-1] * dt[1:, None]
        predR = R[1:-1] + vR[:-1] * dt[1:, None]
        surp = np.sqrt((((L[2:] - predL) ** 2).sum(1) + ((R[2:] - predR) ** 2).sum(1)) / 2)
        # dominance proxy: command vs next state tracking residual (m)
        track = np.sqrt((((aL[:-1] - L[1:]) ** 2).sum(1) + ((aR[:-1] - R[1:]) ** 2).sum(1)) / 2)
        # jerk on speed (finite diff), robust
        acc = np.diff(speed) / dt[1:]
        jerk = np.abs(np.diff(acc) / dt[2:]) if len(acc) > 1 else np.array([0.0])
        # pauses: speed below 20th percentile and not at ends
        vis = speed[1:-1]
        thr = np.quantile(vis, 0.20) if len(vis) else 0
        pauses = (vis < max(thr, 1e-4)).mean() if len(vis) else 0.0
        # surprise concentration: share of total surprise in top 10% frames
        s = surp[np.isfinite(surp)]
        if len(s) > 0 and s.sum() > 0:
            k = max(1, int(0.10 * len(s)))
            conc = float(np.sort(s)[-k:].sum() / s.sum())
            # effective number of surprise-carrying frames (participation ratio)
            n_eff = float((s.sum() ** 2) / (s ** 2).sum())
            n_eff_frac = n_eff / len(s)
            # Gini of surprise
            xs = np.sort(s); n = len(xs)
            gini = float((2 * np.arange(1, n + 1) - n - 1).dot(xs) / (n * xs.sum()))
        else:
            conc, n_eff_frac, gini = 0.0, 0.0, 0.0
        fast_frac = float((speed >= 0.06).mean()) if len(speed) else 0.0
        fine_frac = float((speed < 0.02).mean()) if len(speed) else 0.0
        eps[(t, e)] = dict(speed=float(speed.mean()) if len(speed) else 0,
                           surp=float(s.mean()) if len(s) else 0,
                           track=float(track.mean()) if len(track) else 0,
                           jerk=float(np.median(jerk)) if len(jerk) else 0,
                           pause=float(pauses), conc=conc, fast_frac=fast_frac,
                           n_eff_frac=n_eff_frac, gini=gini, fine_frac=fine_frac,
                           n=len(rs))
    byt = collections.defaultdict(list)
    for (t, e), v in eps.items():
        byt[t].append(v)
    per_task = {}
    for t, vs in byt.items():
        per_task[t] = {k: round(float(np.nanmean([v[k] for v in vs])), 4)
                       for k in ("speed", "surp", "track", "jerk", "pause", "conc",
                                 "fast_frac", "n_eff_frac", "gini", "fine_frac")}
        per_task[t]["n_ep"] = len(vs)
    return per_task


def main():
    lb = json.load(open(os.path.join(HERE, "r16_leaderboard_data.json")))
    M, tasks, models, fed = federation(lb)
    rows = load_rows()
    app = appraisal(rows)
    # relate per-task appraisal to leaderboard difficulty
    tmap = {v: k for k, v in TASK_MAP.items()}
    lb_by_task = {}
    for j, tn in enumerate(tasks):
        lb_by_task[tn] = {"best": float(M[:, j].max()), "mean": float(M[:, j].mean())}
    rel = []
    for demo, name in TASK_MAP.items():
        if demo in app and name in lb_by_task:
            rel.append({"task": name, "demo": demo,
                        **{k: app[demo][k] for k in ("speed", "surp", "track", "jerk", "pause", "conc", "fast_frac", "n_eff_frac", "gini", "fine_frac", "n_ep")},
                        "lb_best_SR": round(lb_by_task[name]["best"], 2),
                        "lb_mean_SR": round(lb_by_task[name]["mean"], 2)})

    def corr(key, ykey):
        x = np.array([r[key] for r in rel], float)
        y = np.array([r[ykey] for r in rel], float)
        if x.std() == 0 or y.std() == 0:
            return None
        return round(float(np.corrcoef(x, y)[0, 1]), 3)

    rel_out = {
        "n_tasks": len(rel),
        "corr_surprise_vs_lb_best": corr("surp", "lb_best_SR"),
        "corr_surprise_vs_lb_mean": corr("surp", "lb_mean_SR"),
        "corr_track_vs_lb_best": corr("track", "lb_best_SR"),
        "corr_pause_vs_lb_best": corr("pause", "lb_best_SR"),
        "corr_jerk_vs_lb_best": corr("jerk", "lb_best_SR"),
        "corr_conc_vs_lb_best": corr("conc", "lb_best_SR"),
        "pooled_transit_frac_mean": round(float(np.mean([r["fast_frac"] for r in rel])), 3),
        "pooled_fine_frac_mean": round(float(np.mean([r["fine_frac"] for r in rel])), 3),
        "pooled_n_eff_frac_mean": round(float(np.mean([r["n_eff_frac"] for r in rel])), 3),
        "pooled_surprise_gini_mean": round(float(np.mean([r["gini"] for r in rel])), 3),
        "pooled_conc_mean": round(float(np.mean([r["conc"] for r in rel])), 3),
        "pooled_pause_mean": round(float(np.mean([r["pause"] for r in rel])), 3),
        "rows": rel,
    }
    out = {"federation": fed, "appraisal_per_task": app, "appraisal_vs_difficulty": rel_out}
    json.dump(out, open(os.path.join(HERE, "u24_fed_appraisal.json"), "w"), indent=2, ensure_ascii=False)
    print(json.dumps({k: (v if k != "appraisal_per_task" else "...") for k, v in out.items()},
                     indent=2, ensure_ascii=False))
    print("APPRAISAL per task:")
    print(json.dumps(app, indent=2, ensure_ascii=False))
    print("RELATION:")
    print(json.dumps(rel_out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
