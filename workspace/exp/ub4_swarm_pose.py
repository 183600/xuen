"""Round U-B4 evidence: pose observability + pose-conditioned demonstrator dispersion.

Level: B (data-grounded mechanism check), NOT robot task-success evidence.

Source: HuggingFace datasets-server rows API for unitreerobotics/G1_Dex1_<Task>
(LeRobot v3.0), cached 2026-11-02 under ./duo_rows_cache; analysed 2026-12-15.

Two questions asked by the "swarm intelligence / pose estimation" round:
  1. Is SE(3) pose supervision actually free in the public state, and is the
     camera (d435) extrinsic effectively static?  (de-risks I14)
  2. How much cross-demonstrator action variance survives once we condition on
     end-effector pose, versus conditioning on progress only?  (tells us whether
     a pose-aligned "swarm consensus" is denoising or mode-selection)

Outputs ./ub4_swarm_pose_results.json.
Run:  PYTHONPATH=<repo>/workspace/.pylibs python3 exp/ub4_swarm_pose.py
"""
import glob
import json
import os
from collections import defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "duo_rows_cache")
OUT = os.path.join(HERE, "ub4_swarm_pose_results.json")
NBINS = 10
NN = 5
STRIDE_FRAMES = 150          # cap sampled frames per episode
MIN_EPISODES = 3


def load_tasks():
    by_task = defaultdict(list)
    for f in sorted(glob.glob(os.path.join(CACHE, "*.json"))):
        task = os.path.basename(f).rsplit("_", 1)[0]
        with open(f) as fh:
            for item in json.load(fh).get("rows", []):
                by_task[task].append(item["row"])
    return by_task


def euler_to_R(v):
    """Left-EE 6D pose is [x,y,z, roll,pitch,yaw] (proved by |rot-vector|>pi
    frames and by d435 pitch ~= 1.0 rad).  ZYX / XYZ convention is not needed
    here because we only compare aggregation rules; we use Rz@Ry@Rx."""
    r, p, y = v
    cr, sr = np.cos(r), np.sin(r)
    cp, sp = np.cos(p), np.sin(p)
    cy, sy = np.cos(y), np.sin(y)
    Rx = np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]])
    Ry = np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]])
    Rz = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def ang(R1, R2):
    return float(np.arccos(np.clip((np.trace(R1.T @ R2) - 1) / 2, -1, 1)))


def chordal_mean(rots):
    M = np.sum(rots, axis=0)
    U, _, Vt = np.linalg.svd(M)
    return U @ np.diag([1, 1, np.sign(np.linalg.det(U @ Vt))]) @ Vt


def analyse_task(task, rows):
    eps = defaultdict(list)
    for r in rows:
        eps[int(r["episode_index"])].append(r)
    eps = {k: sorted(v, key=lambda x: int(x["frame_index"])) for k, v in eps.items()}
    eps = {k: v for k, v in eps.items() if len(v) >= 10}
    if len(eps) < MIN_EPISODES:
        return None

    feats, acts, epids, progs, eul, d435, valid = [], [], [], [], [], [], []
    keys = list(eps.keys())
    for ei, k in enumerate(keys):
        v = eps[k]
        for j in range(0, len(v), max(1, len(v) // STRIDE_FRAMES)):
            r = v[j]
            le = np.asarray(r["observation.state.left_ee_pose_gripper_base"], float)
            re = np.asarray(r["observation.state.right_ee_pose_gripper_base"], float)
            feats.append(np.concatenate([le[:3], re[:3], le[3:] * 0.1, re[3:] * 0.1,
                                         [j / max(1, len(v) - 1)]]))
            acts.append(np.asarray(r["action.left_arm"] + r["action.right_arm"], float))
            epids.append(ei)
            progs.append(j / max(1, len(v) - 1))
            eul.append(le[3:])
            d435.append(np.asarray(r["observation.state.state_d435"], float))
            valid.append(int(r["observation.state.recomputed_ee_valid"]))
    if len(feats) < 40:
        return None

    X = np.asarray(feats)
    A = np.asarray(acts)
    E = np.asarray(epids)
    P = np.asarray(progs)
    eul = np.asarray(eul)
    d435 = np.asarray(d435)
    Z = (X - X.mean(0)) / (X.std(0) + 1e-9)

    cond, progdisp, rot_err = [], [], []
    for i in range(len(Z)):
        others = np.where(E != E[i])[0]
        d = ((Z[others] - Z[i]) ** 2).sum(1)
        order = others[np.argsort(d)[:NN]]
        cond.append(float(np.mean(np.std(A[order], axis=0))))

        b = min(NBINS - 1, int(P[i] * NBINS))
        cand = others[(P[others] >= b / NBINS) & (P[others] < (b + 1) / NBINS)]
        if len(cand) >= 3:
            pick = cand[np.argsort(np.abs(P[cand] - P[i]))[:NN]]
            progdisp.append(float(np.mean(np.std(A[pick], axis=0))))

        # naive Euler-component mean vs proper SO(3) chordal mean on same set
        rots = [euler_to_R(eul[t]) for t in order]
        Rn = euler_to_R(eul[order].mean(0))
        rot_err.append(ang(chordal_mean(rots), Rn))

    cond = np.asarray(cond)
    return {
        "episodes": len(eps),
        "sampled_frames": int(len(Z)),
        "pose_conditioned_dispersion_median": float(np.median(cond)),
        "pose_conditioned_dispersion_p90": float(np.percentile(cond, 90)),
        "frac_pose_dispersion_gt_0.1rad": float(np.mean(cond > 0.1)),
        "progress_conditioned_dispersion_median": float(np.median(progdisp)) if progdisp else None,
        "naive_vs_SO3_rotation_error_mean": float(np.mean(rot_err)),
        "naive_vs_SO3_rotation_error_p90": float(np.percentile(rot_err, 90)),
        "ee_valid_fraction": float(np.mean(valid)),
        "max_rot3_norm": float(np.max(np.linalg.norm(eul, axis=1))),
        "d435_trans_std_m": float(np.mean(np.std(d435[:, :3], axis=0))),
        "d435_rot_std_rad": float(np.mean(np.std(d435[:, 3:], axis=0))),
    }


def main():
    by_task = load_tasks()
    per_task = {}
    for task, rows in sorted(by_task.items()):
        s = analyse_task(task, rows)
        if s is not None:
            per_task[task] = s

    cond = [v["pose_conditioned_dispersion_median"] for v in per_task.values()]
    prog = [v["progress_conditioned_dispersion_median"] for v in per_task.values()
            if v["progress_conditioned_dispersion_median"] is not None]
    ratio = [v["progress_conditioned_dispersion_median"]
             / v["pose_conditioned_dispersion_median"]
             for v in per_task.values()
             if v["progress_conditioned_dispersion_median"]]
    result = {
        "meta": {
            "level": "B (data-grounded mechanism check; not robot success)",
            "source": "HF datasets-server rows: unitreerobotics/G1_Dex1_<Task>",
            "cache_date": "2026-11-02",
            "analysis_date": "2026-12-15",
            "tasks": sorted(per_task),
            "episodes_total": int(sum(v["episodes"] for v in per_task.values())),
            "sampled_frames_total": int(sum(v["sampled_frames"] for v in per_task.values())),
        },
        "aggregate": {
            "median_pose_conditioned_dispersion_rad": float(np.median(cond)),
            "median_progress_conditioned_dispersion_rad": float(np.median(prog)),
            "median_progress_over_pose_ratio": float(np.median(ratio)),
            "median_frac_pose_dispersion_gt_0.1rad": float(np.median(
                [v["frac_pose_dispersion_gt_0.1rad"] for v in per_task.values()])),
            "median_ee_valid_fraction": float(np.median(
                [v["ee_valid_fraction"] for v in per_task.values()])),
            "median_naive_vs_SO3_rotation_error_rad": float(np.median(
                [v["naive_vs_SO3_rotation_error_mean"] for v in per_task.values()])),
            "median_d435_trans_std_m": float(np.median(
                [v["d435_trans_std_m"] for v in per_task.values()])),
            "median_d435_rot_std_rad": float(np.median(
                [v["d435_rot_std_rad"] for v in per_task.values()])),
            "max_rot3_norm_overall": float(max(v["max_rot3_norm"] for v in per_task.values())),
        },
        "per_task": per_task,
    }
    with open(OUT, "w") as f:
        json.dump(result, f, indent=1)
    print(json.dumps(result["aggregate"], indent=2))
    print("per-task:", len(per_task), "->", OUT)


if __name__ == "__main__":
    main()
