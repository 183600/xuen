#!/usr/bin/env python3
"""U41 probe: joint-drive envelopes and contact/tracking residual from cached official demos.

Sources: workspace/exp/duo_rows_cache/*.json (HF datasets-server rows, 100 rows/page).
Measured facts only; no claim about evaluator dynamics.
"""
import glob, json, os, re
from collections import defaultdict
import numpy as np

CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "duo_rows_cache")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "u41_impedance_probe_results.json")

def q(a, ps=(50, 90, 99, 99.9)):
    a = np.asarray(a, dtype=np.float64)
    if a.size == 0:
        return {}
    d = {f"p{p}": float(np.percentile(a, p)) for p in ps}
    d.update({"mean": float(a.mean()), "max": float(a.max()), "max_abs": float(np.abs(a).max()), "n": int(a.size)})
    return d

def load_task(paths):
    rows = []
    for p in paths:
        if os.path.getsize(p) == 0:
            continue
        try:
            d = json.load(open(p))
        except Exception:
            continue
        for item in d.get("rows", []):
            rows.append(item["row"])
    rows.sort(key=lambda r: (r.get("episode_index", 0), r.get("frame_index", 0)))
    return rows

def series(rows, key, dim):
    return np.array([r[key] for r in rows if key in r], dtype=np.float64).reshape(-1, dim)

def episode_mask(rows):
    ep = np.array([r.get("episode_index", -1) for r in rows])
    return ep

files = glob.glob(os.path.join(CACHE, "*.json"))
by_task = defaultdict(list)
for f in files:
    base = os.path.basename(f)
    task = base.rsplit("_", 1)[0]
    by_task[task].append(f)

tasks = sorted(by_task)
per_task = {}
all_arm_v, all_arm_a, all_arm_j = [], [], []
# exclude speed from huge? all are 30 pages = 3000 rows
for task in tasks:
    rows = load_task(by_task[task])
    if len(rows) < 10:
        continue
    L = series(rows, "action.left_arm", 7)
    R = series(rows, "action.right_arm", 7)
    # need alignment by episode; rows sorted, but left/right arrays filtered only if missing (assume both present)
    A = np.concatenate([L, R], axis=1)
    ep = episode_mask(rows)
    same = ep[1:] == ep[:-1]
    v = np.diff(A, axis=0) * 30.0
    a = np.diff(v, axis=0) * 30.0
    j = np.diff(a, axis=0) * 30.0
    v = v[same]
    a = a[same[:-1] & same[1:]]
    j = j[same[:-2] & same[1:-1] & same[2:]]
    # tracking residual: next obs arm - current action arm (same episode, dt=1/30)
    obsL = series(rows, "observation.state.left_arm", 7)
    obsR = series(rows, "observation.state.right_arm", 7)
    O = np.concatenate([obsL, obsR], axis=1)
    if len(O) == len(A):
        e_next = (O[1:] - A[:-1])[same]
        e_same = (O[:-1] - A[:-1])[same]
    else:
        e_next = np.zeros((0, 14)); e_same = np.zeros((0, 14))
    per_task[task] = {
        "rows": len(rows),
        "episodes": int(len(set(ep.tolist()))),
        "arm_vel_inf": q(np.abs(v).max(axis=1)),
        "arm_acc_inf": q(np.abs(a).max(axis=1)),
        "arm_jerk_inf": q(np.abs(j).max(axis=1)),
        "resid_same_inf": q(np.abs(e_same).max(axis=1)) if e_same.size else {},
        "resid_next_inf": q(np.abs(e_next).max(axis=1)) if e_next.size else {},
        "resid_next_l2": q(np.linalg.norm(e_next, axis=1)) if e_next.size else {},
        "resid_next_per_joint_p95": np.percentile(np.abs(e_next), 95, axis=0).round(5).tolist() if e_next.size else [],
        "resid_next_per_joint_p99": np.percentile(np.abs(e_next), 99, axis=0).round(5).tolist() if e_next.size else [],
        "frac_next_resid_gt_0.1": float(np.mean(np.abs(e_next).max(axis=1) > 0.1)) if e_next.size else 0.0,
        "frac_next_resid_gt_0.2": float(np.mean(np.abs(e_next).max(axis=1) > 0.2)) if e_next.size else 0.0,
        "gripper_L_range": (float(np.min([r["action.left_gripper"] for r in rows if "action.left_gripper" in r])), float(np.max([r["action.left_gripper"] for r in rows if "action.left_gripper" in r]))),
    }
    all_arm_v.append(np.abs(v)); all_arm_a.append(np.abs(a)); all_arm_j.append(np.abs(j))

V = np.concatenate(all_arm_v, axis=0)
Ac = np.concatenate(all_arm_a, axis=0)
Jc = np.concatenate(all_arm_j, axis=0)

# Cross-task envelope transfer: per-joint/joint-vector p99 from all tasks except target
aggregate = {
    "joint_vel_inf": q(np.abs(V).max(axis=1)),
    "joint_acc_inf": q(np.abs(Ac).max(axis=1)),
    "joint_jerk_inf": q(np.abs(Jc).max(axis=1)),
    "per_joint_vel_p99": np.percentile(np.abs(V), 99, axis=0).round(5).tolist(),
    "per_joint_acc_p99": np.percentile(np.abs(Ac), 99, axis=0).round(5).tolist(),
    "per_joint_vel_p995": np.percentile(np.abs(V), 99.5, axis=0).round(5).tolist(),
    "per_joint_acc_p995": np.percentile(np.abs(Ac), 99.5, axis=0).round(5).tolist(),
    "frac_arm_vel_inf_gt_0.5": float(np.mean(np.abs(V).max(axis=1) > 0.5)),
    "frac_arm_vel_inf_gt_1.0": float(np.mean(np.abs(V).max(axis=1) > 1.0)),
}
# leave-one-out envelope violation on selected tasks using abs joint-wise p99 from other tasks
selected = ["PlugCharger", "PlugInEthernet", "Unlock", "FoldTowel", "OrganizeBookshelf"]
loo = {}
for t in selected:
    if t not in per_task:
        continue
    rows = load_task(by_task[t])
    L = series(rows, "action.left_arm", 7); R = series(rows, "action.right_arm", 7)
    A_t = np.concatenate([L, R], axis=1)
    ep = episode_mask(rows); same = ep[1:] == ep[:-1]
    vt = np.abs(np.diff(A_t, axis=0) * 30.0)[same]
    at = np.abs(np.diff(np.diff(A_t, axis=0) * 30.0, axis=0) * 30.0)[same[:-1] & same[1:]]
    # concatenate other tasks
    v_other = np.concatenate([x for task2, x in zip(tasks, all_arm_v) if task2 != t], axis=0) if len(tasks) > 1 else V
    a_other = np.concatenate([x for task2, x in zip(tasks, all_arm_a) if task2 != t], axis=0) if len(tasks) > 1 else Ac
    vthr = np.percentile(v_other, 99, axis=0)
    athr = np.percentile(a_other, 99, axis=0)
    loo[t] = {
        "rows": len(rows),
        "frac_vel_any_joint_gt_other_p99": float(np.mean((vt > vthr[None, :]).any(axis=1))) if vt.size else 0.0,
        "frac_acc_any_joint_gt_other_p99": float(np.mean((at > athr[None, :]).any(axis=1))) if at.size else 0.0,
        "frac_vel_vec_norm_gt_other_p99_norm": float(np.mean(np.linalg.norm(vt, axis=1) > np.percentile(np.linalg.norm(v_other, axis=1), 99))) if vt.size else 0.0,
    }

# Synthetic 1-D virtual compliance probe (illustrative only)
def sim_mode(alpha, wall=0.45, x_nom_target=0.5, human_force=20.0, dt=1/30, T=150):
    # plant: m x'' = -b x' + kp (x_ref - x) + f_ext
    m, b, kp = 1.0, 10.0, 300.0
    kc = 1000.0
    x = 0.0; v = 0.0
    xs = []; refs = []; r_servo = []; f_contact = []; dev_nom = []
    for k in range(T):
        t = k * dt
        x_nom = min(x_nom_target, x_nom_target * t / 1.0)  # reach 0.5 at t=1s
        # virtual compliance: x_ref is convex blend of nominal and measured
        x_ref = (1 - alpha) * x_nom + alpha * x
        f_ext = -kc * max(0.0, x - wall)  # wall contact
        if 2.0 <= t < 2.2:
            f_ext -= human_force  # human pull in negative direction
        acc = (kp * (x_ref - x) - b * v + f_ext) / m
        v += acc * dt
        x += v * dt
        xs.append(x); refs.append(x_ref)
        r_servo.append(kp * (x_ref - x))
        f_contact.append(kc * max(0.0, x - wall))
        dev_nom.append(x_nom - x)
    xs=np.array(xs); refs=np.array(refs); r_servo=np.array(r_servo)
    f_contact=np.array(f_contact); dev_nom=np.array(dev_nom)
    # detection: task-level deviation from nominal > threshold (e.g. 0.01)
    return {
        "alpha": alpha,
        "peak_contact_force": float(f_contact.max()),
        "peak_servo_force_proxy": float(np.max(np.abs(r_servo))),
        "peak_dev_nom": float(np.max(np.abs(dev_nom))),
        "dev_nom_after_human": float(np.max(np.abs(dev_nom[int(2.0*30):int(2.6*30)]))),
        "peak_x": float(xs.max()),
        "final_x": float(xs[-1]),
        "frac_steps_dev_nom_gt_0.01": float(np.mean(np.abs(dev_nom) > 0.01)),
        "frac_steps_dev_nom_gt_0.02": float(np.mean(np.abs(dev_nom) > 0.02)),
    }

sim = {"note": "toy 1-D servo; wall at 0.45, nominal target 0.5; human pull 20N at t=2.0-2.2s; illustrative only",
       "modes": {name: sim_mode(alpha) for name, alpha in [("stiff", 0.0), ("yield0.5", 0.5), ("yield0.8", 0.8), ("yield0.9", 0.9)]}}

out = {
    "source": "workspace/exp/duo_rows_cache/*.json (HF datasets-server rows, official G1_Dex1 demos)",
    "dt_assumed": 1/30,
    "tasks_loaded": len(per_task),
    "aggregate": aggregate,
    "per_task": per_task,
    "leave_one_out_envelope": loo,
    "synthetic_compliance_probe": {"note": "toy 1-D servo, illustrative only, not robot dynamics", "modes": sim},
}
with open(OUT, "w") as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
print(json.dumps({"tasks_loaded": len(per_task), "aggregate": aggregate, "leave_one_out_envelope": loo, "synthetic": sim}, ensure_ascii=False, indent=2))
