"""U21 evidence probe: is the official demonstration stream a usable
proprioceptive metric scaffold for an end-effector / semantic-task map?

Data: installed cache exp/duo_rows_cache/*.json (HF datasets-server rows API,
      unitreerobotics/G1_Dex1_<Task>, LeRobot v3.0). Rows contain the
      *demonstration* state stream (not the evaluation API): 6-DoF EE poses in
      a base and a torso frame, torso pose, depth-camera mount pose, waist.

Measured (no images, no depth needed):
  A. Frame-graph consistency: compose state_torso with the torso-frame EE pose
     and compare to the recorded base-frame EE pose. Tests whether the
     proprioceptive frame graph is metrically self-consistent (position and
     orientation separately; orientation convention is an open caveat).
  B. Camera-mount motion: T_torso<-d435. Is the head camera a fixed extrinsic?
  C. Torso articulation: how much does state_torso move -> base-frame maps must
     apply a live torso transform.
  D. EE motion decomposition: per-frame position vs orientation change; the
     fraction of "orientation-only" and "position-only" steps; path-length
     ratio. Justifies 6-DoF pose, not 3-D position, as the canonical action.

All numbers are lower bounds from <=3000-frame samples over 15/32 tasks.
"""

import glob
import json
import os

import numpy as np
from scipy.spatial.transform import Rotation

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "duo_rows_cache")
OUT = os.path.join(HERE, "past_anchor_results.json")

ERE = "observation.state.recomputed_ee_valid"


def se3(v, euler="xyz"):
    """Official docs: EE/state poses are xyz(3) + rpy(3).

    Scipy's lowercase 'xyz' reproduces the recorded frame graph to float32
    precision; rotvec or other orders introduce 11-22 deg errors (see probe).
    """
    v = np.asarray(v, dtype=np.float64)
    return v[:3], Rotation.from_euler(euler, v[3:6]).as_matrix()


def compose(p1, R1, p2, R2):
    return p1 + R1 @ p2, R1 @ R2


def inv(p, R):
    Rt = R.T
    return -Rt @ p, Rt


def rel(p1, R1, p2, R2):
    pi, Ri = inv(p1, R1)
    return compose(pi, Ri, p2, R2)


def rot_deg(R):
    c = (np.trace(R) - 1.0) / 2.0
    return float(np.degrees(np.arccos(np.clip(c, -1.0, 1.0))))


def pct(x, q):
    x = np.asarray(x, dtype=np.float64)
    return None if x.size == 0 else float(np.percentile(x, q))


def stats(vals, unit=1.0):
    v = np.asarray(vals, dtype=np.float64) * unit
    if v.size == 0:
        return None
    return {"n": int(v.size), "p50": pct(v, 50), "p95": pct(v, 95),
            "max": float(v.max()), "mean": float(v.mean())}


def load():
    by = {}
    for f in sorted(glob.glob(os.path.join(CACHE, "*.json"))):
        ds = os.path.basename(f).rsplit("_", 1)[0]
        d = json.load(open(f))
        for it in d.get("rows", []):
            by.setdefault(ds, []).append(it["row"])
    return by


def analyse(rows):
    out = {}
    out["n"] = len(rows)
    out["ee_valid_rate"] = float(np.mean(
        [int(r.get(ERE, 0)) for r in rows])) if rows else None

    # ---- A. frame-graph consistency (torso -> base), translation & rotation
    for arm in ("left", "right"):
        dp, da = [], []
        for r in rows:
            pt, Rt = se3(r["observation.state.state_torso"])
            pee, Ree = se3(r[f"observation.state.{arm}_ee_pose_gripper_torso"])
            pb, Rb = se3(r[f"observation.state.{arm}_ee_pose_gripper_base"])
            p_pred = pt + Rt @ pee
            R_pred = Rt @ Ree
            dp.append(np.linalg.norm(p_pred - pb) * 1000.0)
            da.append(rot_deg(R_pred @ Rb.T))
        out[f"frame_graph_{arm}_pos_mm"] = stats(dp)
        out[f"frame_graph_{arm}_rot_deg"] = stats(da)

    # ---- B. camera mount T_torso<-d435
    cam = []
    for r in rows:
        pt, Rt = se3(r["observation.state.state_torso"])
        pd, Rd = se3(r["observation.state.state_d435"])
        cam.append(rel(pt, Rt, pd, Rd))
    if cam:
        arr = np.array([c[0] for c in cam])
        med = np.median(arr, axis=0)
        td = np.linalg.norm(arr - med, axis=1) * 1000.0
        Rm = Rotation.from_matrix(np.array([c[1] for c in cam])).mean().as_matrix()
        rd = [rot_deg(R @ Rm.T) for _, R in cam]
        out["camera_mount_pos_mm"] = stats(td)
        out["camera_mount_rot_deg"] = stats(rd)

    # ---- C. torso articulation (spread of state_torso about its median)
    tp = np.array([se3(r["observation.state.state_torso"])[0] for r in rows])
    med = np.median(tp, axis=0)
    out["torso_pos_range_mm"] = [float(x) for x in (tp.max(0) - tp.min(0)) * 1000.0]
    trr = [se3(r["observation.state.state_torso"])[1] for r in rows]
    Rm = Rotation.from_matrix(trr).mean().as_matrix()
    out["torso_rot_spread_deg"] = stats(
        [rot_deg(R @ Rm.T) for R in trr])

    # ---- D. EE motion decomposition within episodes
    by_ep = {}
    for r in rows:
        by_ep.setdefault(int(r.get("episode_index", -1)), []).append(r)
    dp, da = [], []
    ori_only = pos_only = both = neither = 0
    for arm in ("left", "right"):
        for ep, rs in by_ep.items():
            rs.sort(key=lambda r: int(r.get("frame_index", 0)))
            for a, b in zip(rs[:-1], rs[1:]):
                if (int(b.get("frame_index", 0)) - int(a.get("frame_index", 0))
                        != 1):
                    continue
                pa, Ra = se3(a[f"observation.state.{arm}_ee_pose_gripper_base"])
                pb, Rb = se3(b[f"observation.state.{arm}_ee_pose_gripper_base"])
                dpos = np.linalg.norm(pb - pa) * 1000.0
                drot = rot_deg(Ra @ Rb.T)
                dp.append(dpos)
                da.append(drot)
                if arm == "left":  # count events once, on one arm
                    if drot >= 2.0 and dpos < 5.0:
                        ori_only += 1
                    elif dpos >= 5.0 and drot < 2.0:
                        pos_only += 1
                    elif dpos >= 5.0 and drot >= 2.0:
                        both += 1
                    else:
                        neither += 1
    out["ee_step_pos_mm"] = stats(dp)
    out["ee_step_rot_deg"] = stats(da)
    tot = ori_only + pos_only + both + neither
    out["step_class_frac"] = {
        "orientation_only": ori_only / tot if tot else None,
        "position_only": pos_only / tot if tot else None,
        "both": both / tot if tot else None,
        "neither": neither / tot if tot else None}
    out["path_ratio_deg_per_mm"] = (
        float(np.sum(da) / max(np.sum(dp), 1e-9)) if dp else None)

    # ---- E. 1-second parallax available for known-pose triangulation (KineTri)
    net_p, net_a = [], []
    for ep, rs in by_ep.items():
        rs.sort(key=lambda r: int(r.get("frame_index", 0)))
        fidx = [int(r.get("frame_index", 0)) for r in rs]
        for i, r in enumerate(rs):
            j = i + 30
            if j >= len(rs) or fidx[j] - fidx[i] != 30:
                continue
            pa, Ra = se3(r["observation.state.left_ee_pose_gripper_base"])
            pb, Rb = se3(rs[j]["observation.state.left_ee_pose_gripper_base"])
            net_p.append(np.linalg.norm(pb - pa) * 1000.0)
            net_a.append(rot_deg(Ra @ Rb.T))
    out["onesec_parallax_pos_mm"] = stats(net_p)
    out["onesec_parallax_rot_deg"] = stats(net_a)
    return out


def convention_probe(rows):
    """How sensitive is the frame graph to the rotation convention?

    Official docs say rpy(3). Using rotvec or the wrong Euler order is a silent
    failure mode: the error is the same order as the orientation tolerance a
    pose-verified subgoal would use.
    """
    out = {}
    sample = rows[:: max(1, len(rows) // 3000)]

    def residual(seq):
        vals = []
        for r in sample:
            pt, Rt = se3(r["observation.state.state_torso"], seq)
            pee, Ree = se3(r["observation.state.left_ee_pose_gripper_torso"], seq)
            pb, Rb = se3(r["observation.state.left_ee_pose_gripper_base"], seq)
            vals.append(rot_deg((Rt @ Ree) @ Rb.T))
        return {"p50_deg": pct(vals, 50), "p95_deg": pct(vals, 95)}

    for seq in ("xyz", "XYZ", "zyx", "ZYX"):
        out[seq] = residual(seq)
    # rotvec baseline
    vals = []
    for r in sample:
        pt, Rt = se3(r["observation.state.state_torso"])
        Rt = Rotation.from_rotvec(r["observation.state.state_torso"][3:6]).as_matrix()
        Ree = Rotation.from_rotvec(
            r["observation.state.left_ee_pose_gripper_torso"][3:6]).as_matrix()
        Rb = Rotation.from_rotvec(
            r["observation.state.left_ee_pose_gripper_base"][3:6]).as_matrix()
        vals.append(rot_deg((Rt @ Ree) @ Rb.T))
    out["rotvec"] = {"p50_deg": pct(vals, 50), "p95_deg": pct(vals, 95)}
    return out


def main():
    by = load()
    per = {ds: analyse(rows) for ds, rows in sorted(by.items())}
    all_rows = [r for rows in by.values() for r in rows]
    res = {
        "artifact": "PAST-Map proprioceptive anchor probe (U21)",
        "source": "exp/duo_rows_cache, HF rows API, 15/32 tasks, <=3000 frames/task",
        "n_rows": len(all_rows),
        "convention_probe": convention_probe(all_rows),
        "per_dataset": per,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2, ensure_ascii=False)

    print(f"rows={len(all_rows)} datasets={len(per)}")
    print("convention probe (frame-graph rotation residual p50/p95 deg):")
    for k, v in res["convention_probe"].items():
        print(f"  {k:7s} {v['p50_deg']:.4f}/{v['p95_deg']:.4f}")
    for ds, o in per.items():
        print(f"\n[{ds}] n={o['n']} valid={o['ee_valid_rate']:.3f}")
        for arm in ("left", "right"):
            p = o[f"frame_graph_{arm}_pos_mm"]
            r = o[f"frame_graph_{arm}_rot_deg"]
            print(f"  frame-graph {arm:5s} pos p50/p95={p['p50']:.3f}/{p['p95']:.3f} mm "
                  f"rot p50/p95={r['p50']:.2f}/{r['p95']:.2f} deg")
        c = o["camera_mount_pos_mm"]; cr = o["camera_mount_rot_deg"]
        print(f"  cam-mount pos p50/p95/max={c['p50']:.2f}/{c['p95']:.2f}/{c['max']:.2f} mm "
              f"rot={cr['p50']:.2f}/{cr['p95']:.2f}/{cr['max']:.2f} deg")
        print(f"  torso pos range={np.round(o['torso_pos_range_mm'],2).tolist()} mm "
              f"rot spread p95={o['torso_rot_spread_deg']['p95']:.2f} deg")
        s = o["ee_step_pos_mm"]; sr = o["ee_step_rot_deg"]; f = o["step_class_frac"]
        print(f"  ee step pos p50/p95={s['p50']:.2f}/{s['p95']:.2f} mm rot={sr['p50']:.2f}/{sr['p95']:.2f} deg "
              f"ori-only={f['orientation_only']:.3f} pos-only={f['position_only']:.3f} "
              f"both={f['both']:.3f} ratio={o['path_ratio_deg_per_mm']:.2f} deg/mm")
    print("\nwrote", OUT)


if __name__ == "__main__":
    main()
