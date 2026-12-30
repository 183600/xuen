"""Generalization-aware task knowledge graph + 32-task trajectory transfer audit.

Inputs (all local, verified from unibot.unitree.com/tasks_v2/<slug>/info.json and HF datasets-server):
  exp/unibot_task_info_32.json   : official per-task descriptions, score_steps, generalization notes
  exp/unibot_states/*.npz        : sampled observation/action windows for all 32 G1_Dex1 tasks

Outputs:
  exp/unibot_generalization_kg.json
  exp/unibot_generalization_kg_summary.txt
"""
from __future__ import annotations

import glob
import json
import os
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

EXP = Path("/home/runner/work/xuen/xuen/workspace/exp")

# Canonical skill vocabulary (10 atoms) curated from the 32 official scoring-step lists.
SKILL_MAP = {
    "T01": ["grasp", "hold", "hang"],
    "T02": ["grasp", "transport", "place"],
    "T03": ["grasp", "transport", "place", "orient"],
    "T04": ["grasp", "transport", "place", "arrange"],
    "T05": ["hold", "grasp", "extract"],
    "T06": ["grasp", "transport", "place", "arrange"],
    "T07": ["grasp", "open_close", "orient"],
    "T08": ["grasp", "transport", "place"],
    "T09": ["grasp", "transport", "place", "open_close"],
    "T10": ["grasp", "transport", "place", "insert"],
    "T11": ["grasp", "extract", "transport", "place"],
    "T12": ["grasp", "rotate", "open_close"],
    "T13": ["grasp", "place", "arrange"],
    "T14": ["rotate", "open_close", "pour"],
    "T15": ["grasp", "transport", "place", "arrange"],
    "T16": ["grasp", "fold", "place", "orient"],
    "T17": ["grasp", "place", "open_close"],
    "T18": ["grasp", "transport", "place", "zip"],
    "T19": ["open_close", "zip"],
    "T20": ["grasp", "place", "stack"],
    "T21": ["grasp", "place", "arrange"],
    "T22": ["grasp", "place", "arrange"],
    "T23": ["grasp", "place", "zip"],
    "T24": ["grasp", "place", "arrange"],
    "T25": ["grasp", "place", "arrange"],
    "T26": ["grasp", "hold", "insert"],
    "T27": ["grasp", "place", "stack"],
    "T28": ["grasp", "place", "open_close"],
    "T29": ["grasp", "place", "open_close"],
    "T30": ["grasp", "extract", "place"],
    "T31": ["grasp", "place", "zip", "open_close"],
    "T32": ["grasp", "pour"],
}

# Object/affordance classes (multi-label) from official descriptions.
OBJECT_CLASS = {
    "T01": ["vessel", "rack", "hook"],
    "T02": ["food", "container"],
    "T03": ["soft_object", "container"],
    "T04": ["food", "receptacle"],
    "T05": ["cable", "port"],
    "T06": ["block", "slot"],
    "T07": ["articulated", "frame"],
    "T08": ["book", "shelf"],
    "T09": ["tool", "container", "lid"],
    "T10": ["electronic", "plug", "receptacle"],
    "T11": ["battery", "block", "container"],
    "T12": ["lock", "key"],
    "T13": ["tube", "rack"],
    "T14": ["bottle", "cap", "container", "liquid"],
    "T15": ["tool", "rack"],
    "T16": ["soft_object", "foldable"],
    "T17": ["stationery", "container", "zipper"],
    "T18": ["container", "zipper", "stationery"],
    "T19": ["soft_object", "zipper"],
    "T20": ["cup", "stackable"],
    "T21": ["plate", "rack"],
    "T22": ["block", "letter", "board"],
    "T23": ["tool", "container", "zipper"],
    "T24": ["food", "conveyor", "rack"],
    "T25": ["cup", "rack"],
    "T26": ["cable", "port"],
    "T27": ["bowl", "stackable"],
    "T28": ["electronic", "container", "lid"],
    "T29": ["electronic", "container", "lid"],
    "T30": ["note", "pin", "container"],
    "T31": ["stationery", "container", "zipper"],
    "T32": ["tool", "liquid", "cup"],
}


def jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if (a | b) else 0.0


def build_kg():
    info = json.load(open(EXP / "unibot_task_info_32.json"))
    prof = json.load(open(EXP / "r16_task_profile.json"))["tasks"]
    tasks = {}
    skill_freq = Counter()
    obj_freq = Counter()
    n_steps = 0
    gen_coverage = Counter()
    step_weights = Counter()
    missing_gen = []

    for tid in sorted(info):
        v = info[tid]
        steps = v.get("score_steps", [])
        weights = [int(s.get("score", 0)) for s in steps]
        n_steps += len(steps)
        step_weights.update(weights)
        g = v.get("generalization", {})
        if "unseen_object_3" in g:
            gen_coverage["unseen_object"] += 1
        else:
            missing_gen.append((tid, "unseen_object"))
        if "human_1_note" in g or "human_4_note" in g:
            gen_coverage["human_intervention"] += 1
        else:
            missing_gen.append((tid, "human_intervention"))
        skills = SKILL_MAP.get(tid, [])
        objs = OBJECT_CLASS.get(tid, [])
        skill_freq.update(skills)
        obj_freq.update(objs)
        tasks[tid] = {
            "id": tid,
            "name": v.get("en_name"),
            "slug": prof.get(tid, {}).get("slug"),
            "difficulty": v.get("difficulty_en"),
            "n_steps": len(steps),
            "weights": weights,
            "steps": [s.get("en") for s in steps],
            "skills": skills,
            "object_classes": objs,
            "unseen_note": g.get("unseen_object_3"),
            "human_notes": [g.get("human_1_note"), g.get("human_4_note")],
            "hf_episodes": prof.get(tid, {}).get("eps"),
        }

    # Task similarity graph: skill Jaccard + object-class Jaccard (weighted graph).
    pairs = []
    for i, a in enumerate(sorted(tasks)):
        for b in sorted(tasks):
            if a >= b:
                continue
            sj = jaccard(set(tasks[a]["skills"]), set(tasks[b]["skills"]))
            oj = jaccard(set(tasks[a]["object_classes"]), set(tasks[b]["object_classes"]))
            pairs.append((a, b, sj, oj, 0.7 * sj + 0.3 * oj))
    pairs.sort(key=lambda x: -x[4])

    # Connected components at Jaccard threshold 0.35 (skill+object similarity).
    parent = {t: t for t in tasks}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(x, y):
        parent[find(x)] = find(y)

    for a, b, sj, oj, w in pairs:
        if sj >= 0.5 or (sj >= 0.34 and oj > 0):
            union(a, b)
    comps = defaultdict(list)
    for t in tasks:
        comps[find(t)].append(t)
    clusters = sorted(comps.values(), key=len, reverse=True)

    # Hardest transfer pairs: low skill overlap but high object overlap, etc.
    top_edges = [
        {"a": a, "b": b, "skill_jaccard": round(sj, 3), "object_jaccard": round(oj, 3), "combo": round(w, 3)}
        for a, b, sj, oj, w in pairs[:20]
    ]

    deg = Counter()
    for a, b, sj, oj, w in pairs:
        if sj >= 0.34:
            deg[a] += 1
            deg[b] += 1

    graph = {
        "nodes": {
            "task": len(tasks),
            "step": n_steps,
            "skill": len(skill_freq),
            "object_class": len(obj_freq),
            "generalization_axis": 2,
        },
        "edges": {
            "task_has_step": n_steps,
            "step_requires_skill": sum(len(t["skills"]) for t in tasks.values()),
            "task_touches_object_class": sum(len(t["object_classes"]) for t in tasks.values()),
            "task_exposed_to_generalization": sum(gen_coverage.values()),
            "task_skill_similarity_edges": sum(1 for a, b, sj, oj, w in pairs if sj >= 0.34),
        },
        "steps_total": n_steps,
        "steps_per_task_hist": dict(sorted(Counter(t["n_steps"] for t in tasks.values()).items())),
        "step_weight_hist": dict(sorted(step_weights.items())),
        "skills": dict(skill_freq.most_common()),
        "object_classes": dict(obj_freq.most_common()),
        "generalization_coverage": dict(gen_coverage),
        "missing_generalization_notes": missing_gen,
        "clusters_jaccard_0.34": clusters,
        "top_task_edges": top_edges,
        "task_degree_skill_graph": dict(deg.most_common()),
        "tasks": tasks,
    }
    json.dump(graph, open(EXP / "unibot_generalization_kg.json", "w"), ensure_ascii=False, indent=1)
    return graph


# ---------------- trajectory audit ----------------
def load_task_states(path):
    d = np.load(path, allow_pickle=True)
    out = {}
    for kind in ("random", "contig"):
        o = d[kind].item()
        left = o["observation.state.left_arm"]
        right = o["observation.state.right_arm"]
        lee = o["observation.state.left_ee_pose_gripper_base"]
        ree = o["observation.state.right_ee_pose_gripper_base"]
        lg = o["observation.state.left_gripper"][:, None]
        rg = o["observation.state.right_gripper"][:, None]
        state = np.concatenate([left, right, lee, ree, lg, rg], axis=1)
        alee = o["action.left_ee_pose_gripper_base"]
        aree = o["action.right_ee_pose_gripper_base"]
        alg = o["action.left_gripper"][:, None]
        arg = o["action.right_gripper"][:, None]
        action = np.concatenate([alee, aree, alg, arg], axis=1)
        out[kind] = {"state": state.astype(np.float64), "action": action.astype(np.float64)}
    return out


def nn_predict(q, qa, idx, ia, chunk=128):
    """Nearest-neighbor action prediction; returns (mse, mean_nn_distance)."""
    idx_n = (idx * idx).sum(1)
    se = 0.0
    n = 0
    dsum = 0.0
    for s in range(0, len(q), chunk):
        qq = q[s:s + chunk]
        d = (qq * qq).sum(1)[:, None] + idx_n[None, :] - 2.0 * qq @ idx.T
        j = d.argmin(1)
        pred = ia[j]
        m = qa[s:s + chunk] - pred
        se += float((m * m).sum())
        n += m.size
        dsum += float(np.sqrt(np.maximum(d[np.arange(len(qq)), j], 0)).sum())
    return se / max(n, 1), dsum / max(len(q), 1)


def traj_audit():
    files = {Path(f).name[:-4]: f for f in sorted(glob.glob(str(EXP / "unibot_states" / "*.npz")))}
    prof = json.load(open(EXP / "r16_task_profile.json"))["tasks"]
    hf_to_tid = {m["hf"]: tid for tid, m in prof.items()}
    raw = {}
    for hf, path in files.items():
        if hf not in hf_to_tid:
            continue
        raw[hf_to_tid[hf]] = load_task_states(path)

    # Global normalisation statistics over all sampled frames.
    all_s = np.concatenate([raw[t]["random"]["state"] for t in raw] + [raw[t]["contig"]["state"] for t in raw], 0)
    all_a = np.concatenate([raw[t]["random"]["action"] for t in raw] + [raw[t]["contig"]["action"] for t in raw], 0)
    smu, sstd = np.nanmean(all_s, 0), np.nanstd(all_s, 0) + 1e-6
    amu, astd = np.nanmean(all_a, 0), np.nanstd(all_a, 0) + 1e-6

    norm = {}
    for t, v in raw.items():
        rng = np.random.default_rng(1234)
        s_r = (v["random"]["state"] - smu) / sstd
        a_r = (v["random"]["action"] - amu) / astd
        s_c = (v["contig"]["state"] - smu) / sstd
        a_c = (v["contig"]["action"] - amu) / astd
        # subsample fixed budgets for cross-task fairness
        r_idx = rng.choice(len(s_r), size=min(400, len(s_r)), replace=False)
        c_idx = rng.choice(len(s_c), size=min(160, len(s_c)), replace=False)
        norm[t] = {
            "r_s": s_r[r_idx], "r_a": a_r[r_idx],
            "c_s": s_c[c_idx], "c_a": a_c[c_idx],
            "r_all_s": s_r, "r_all_a": a_r,
        }

    tasks = sorted(norm)
    per_task = {}
    # cross-task transfer matrix (NN gain vs target-mean baseline)
    gain = np.zeros((len(tasks), len(tasks)))
    mse_mat = np.zeros((len(tasks), len(tasks)))
    for i, ti in enumerate(tasks):
        qi, qa = norm[ti]["c_s"], norm[ti]["c_a"]
        base = ((qa - qa.mean(0)) ** 2).mean()
        for j, tj in enumerate(tasks):
            mse, _ = nn_predict(qi, qa, norm[tj]["r_s"], norm[tj]["r_a"])
            mse_mat[i, j] = mse
            gain[i, j] = 1.0 - mse / max(base, 1e-9)

    for i, t in enumerate(tasks):
        v = norm[t]
        # within-task cross-window: use half random (first 200) as query, other half as index
        rs, ra = v["r_all_s"], v["r_all_a"]
        # split random by 100-frame blocks to respect fetch windows
        nwin = max(1, len(rs) // 100)
        wins = [np.arange(k * 100, min((k + 1) * 100, len(rs))) for k in range(nwin)]
        cv_mses, cv_gains, cv_dists = [], [], []
        for k in range(nwin):
            if nwin < 2:
                break
            qw = wins[k]
            iw = np.concatenate([wins[j] for j in range(nwin) if j != k])
            qs = rs[qw]
            qa = ra[qw]
            idx_s = rs[iw]
            idx_a = ra[iw]
            # cap sizes
            if len(idx_s) > 400:
                sel = np.linspace(0, len(idx_s) - 1, 400).astype(int)
                idx_s, idx_a = idx_s[sel], idx_a[sel]
            mse, dist = nn_predict(qs, qa, idx_s, idx_a)
            base = ((qa - qa.mean(0)) ** 2).mean()
            cv_mses.append(mse)
            cv_gains.append(1.0 - mse / max(base, 1e-9))
            cv_dists.append(dist)
        # contig -> random index (cross-episode)
        mse_cr, dist_cr = nn_predict(v["c_s"], v["c_a"], v["r_s"], v["r_a"])
        base_c = ((v["c_a"] - v["c_a"].mean(0)) ** 2).mean()
        gain_cr = 1.0 - mse_cr / max(base_c, 1e-9)
        # state novelty: mean NN distance contig->random divided by random->random LOO median distance
        # use 120 random index and 120 random query (different half)
        half = len(rs) // 2
        _, d_rr = nn_predict(rs[:min(120, half)], ra[:min(120, half)], rs[half:half + 400], ra[half:half + 400])
        _, d_cr_dist = nn_predict(v["c_s"], v["c_a"], v["r_s"], v["r_a"])
        per_task[t] = {
            "within_random_nn_gain": float(np.mean(cv_gains)) if cv_gains else None,
            "contig_to_random_nn_gain": float(gain_cr),
            "contig_to_random_nn_mse": float(mse_cr),
            "state_novelty_ratio": float(d_cr_dist / max(d_rr, 1e-9)),
            "self_nn_gain_own_task": float(gain[i, i]),
            "best_cross_task_gain": float(np.max(np.delete(gain[i], i))),
            "best_cross_task": tasks[int(np.argmax(np.where(np.arange(len(tasks)) != i, gain[i], -1)))],
            "n_random_frames": int(len(v["r_all_s"])),
            "n_contig_frames": int(len(v["c_s"])),
        }

    # Correlation between KG similarity and cross-task transfer gain.
    kg = json.load(open(EXP / "unibot_generalization_kg.json"))
    skill_j, obj_j, gains = [], [], []
    for i, a in enumerate(tasks):
        for j, b in enumerate(tasks):
            if i == j:
                continue
            sj = jaccard(set(kg["tasks"][a]["skills"]), set(kg["tasks"][b]["skills"]))
            oj = jaccard(set(kg["tasks"][a]["object_classes"]), set(kg["tasks"][b]["object_classes"]))
            skill_j.append(sj)
            obj_j.append(oj)
            gains.append(gain[i, j])
    skill_j = np.array(skill_j)
    obj_j = np.array(obj_j)
    gains = np.array(gains)

    def spearman(x, y):
        # rank average, vectorised
        def rank(a):
            order = np.argsort(a, kind="mergesort")
            r = np.empty(len(a))
            r[order] = np.arange(len(a))
            # average ties
            vals, inv, cnt = np.unique(a, return_inverse=True, return_counts=True)
            cum = np.cumsum(cnt)
            starts = cum - cnt
            r = (starts[inv] + cum[inv] - 1) / 2.0
            return r
        rx, ry = rank(x), rank(y)
        return float(np.corrcoef(rx, ry)[0, 1])

    corr = {
        "spearman_skill_jaccard_vs_transfer_gain": spearman(skill_j, gains),
        "spearman_object_jaccard_vs_transfer_gain": spearman(obj_j, gains),
        "mean_gain_skill_overlap_gt0": float(gains[skill_j > 0].mean()) if (skill_j > 0).any() else None,
        "mean_gain_skill_overlap_eq0": float(gains[skill_j == 0].mean()) if (skill_j == 0).any() else None,
        "n_pairs": int(len(gains)),
    }
    # graph-predicted source: max combo similarity among other tasks -> its gain; regret vs best gain
    predicted_gain, oracle_gain = [], []
    for i, a in enumerate(tasks):
        best_src, best_sim = None, -1.0
        for j, b in enumerate(tasks):
            if i == j:
                continue
            sj = jaccard(set(kg["tasks"][a]["skills"]), set(kg["tasks"][b]["skills"]))
            oj = jaccard(set(kg["tasks"][a]["object_classes"]), set(kg["tasks"][b]["object_classes"]))
            sim = 0.7 * sj + 0.3 * oj
            if sim > best_sim:
                best_sim, best_src = sim, j
        predicted_gain.append(float(gain[i, best_src]))
        oracle_gain.append(float(np.max(np.delete(gain[i], i))))
    corr["graph_top1_source_gain_mean"] = float(np.mean(predicted_gain))
    corr["oracle_source_gain_mean"] = float(np.mean(oracle_gain))
    corr["graph_top1_source_regret_mean"] = float(np.mean(np.array(oracle_gain) - np.array(predicted_gain)))
    corr["top1_source_hit_rate"] = float(np.mean([
        int(np.argmax(np.where(np.arange(len(tasks)) != i, gain[i], -1)) ==
            int(np.argmax([0.7 * jaccard(set(kg["tasks"][a]["skills"]), set(kg["tasks"][b]["skills"])) +
                           0.3 * jaccard(set(kg["tasks"][a]["object_classes"]), set(kg["tasks"][b]["object_classes"]))
                           if b != a else -1 for b in tasks])))
        for i, a in enumerate(tasks)
    ]))

    out = {
        "per_task": per_task,
        "cross_task_corr": corr,
        "gain_matrix_tasks": tasks,
        "gain_matrix": gain.round(4).tolist(),
    }
    json.dump(out, open(EXP / "unibot_traj_generalization.json", "w"), ensure_ascii=False, indent=1)
    return out


def main():
    kg = build_kg()
    tr = traj_audit()
    lines = []
    lines.append("== KG ==")
    lines.append(f"nodes: {kg['nodes']}")
    lines.append(f"edges: {kg['edges']}")
    lines.append(f"steps_per_task_hist: {kg['steps_per_task_hist']}")
    lines.append(f"step_weight_hist: {kg['step_weight_hist']}")
    lines.append(f"skills: {kg['skills']}")
    lines.append(f"object_classes: {kg['object_classes']}")
    lines.append(f"generalization_coverage: {kg['generalization_coverage']}")
    lines.append(f"missing_generalization_notes: {kg['missing_generalization_notes']}")
    lines.append(f"clusters: {kg['clusters_jaccard_0.34']}")
    lines.append(f"task_degree: {kg['task_degree_skill_graph']}")
    lines.append("== TRAJ ==")
    lines.append(f"cross_task_corr: {json.dumps(tr['cross_task_corr'], ensure_ascii=False)}")
    for t, v in tr["per_task"].items():
        lines.append(
            f"{t}: within_gain={v['within_random_nn_gain']:.3f} contig_gain={v['contig_to_random_nn_gain']:.3f} "
            f"novelty={v['state_novelty_ratio']:.2f} self={v['self_nn_gain_own_task']:.3f} "
            f"best_x={v['best_cross_task_gain']:.3f}({v['best_cross_task']})"
        )
    Path(EXP / "unibot_generalization_kg_summary.txt").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
