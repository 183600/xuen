#!/usr/bin/env python3
"""Round-4 UniBot intel profiler: task profiles, action envelopes, depth geometry.

Reads info/*.json, stats/*.json, analysis_basic.json and writes
profile_summary.json. Pure stdlib (no numpy dependency).
"""
import glob, json, os, statistics

HERE = os.path.dirname(os.path.abspath(__file__))
def load(name):
    return json.load(open(os.path.join(HERE, name), encoding="utf-8"))

def main():
    tasks = load("analysis_basic.json")
    infos = {os.path.basename(f)[:-5]: json.load(open(f, encoding="utf-8"))
             for f in sorted(glob.glob(os.path.join(HERE, "info", "*.json")))}
    stats = {os.path.basename(f)[:-5]: json.load(open(f, encoding="utf-8"))
             for f in sorted(glob.glob(os.path.join(HERE, "stats", "*.json")))}

    out = {"n_tasks": len(infos), "totals": {}}
    out["totals"] = {
        "episodes": sum(v["total_episodes"] for v in infos.values()),
        "frames": sum(v["total_frames"] for v in infos.values()),
        "hours_30fps": sum(v["total_frames"] for v in infos.values()) / 30 / 3600,
        "tasks": len(infos),
        "fps_set": sorted({v["fps"] for v in infos.values()}),
        "feature_count_set": sorted({len(v["features"]) for v in infos.values()}),
        "robot_types": sorted({v["robot_type"] for v in infos.values()}),
    }

    durs = sorted(d["avg_dur"] for d in tasks)
    out["avg_dur_s"] = {
        "min": durs[0], "median": statistics.median(durs), "max": durs[-1],
        "p90": durs[int(0.9 * (len(durs) - 1))],
        "budget_ratio_180_over_max_avg": 180.0 / durs[-1],
    }

    # Camera geometry across datasets (head stereo baseline/fx, wrist IR baseline)
    head_b, head_fx, wrist_b = [], [], []
    for v in infos.values():
        cp = v["camera_params"]
        head_b.append(abs(cp["head_stereo"]["T"][0]))  # mm
        head_fx.append(cp["head_stereo"]["camera_matrix_left"][0][0])
        wrist_b.append(abs(cp["wrist_left"]["ir2"]["extrinsics_to_ir1"]["translation"][0]) * 1000.0)
    med_fx, med_b = statistics.median(head_fx), statistics.median(head_b)
    depth_err = {}
    for z in (0.3, 0.5, 0.8, 1.0):
        dz = z * z / (med_fx * (med_b / 1000.0))
        depth_err[str(z)] = {
            "disparity_px": med_fx * (med_b / 1000.0) / z,
            "cm_per_px": dz * 100.0,
            "cm_per_px_half_res": dz * 200.0,
        }
    out["depth_geometry"] = {
        "head_baseline_mm": [min(head_b), statistics.median(head_b), max(head_b)],
        "head_fx": [min(head_fx), statistics.median(head_fx), max(head_fx)],
        "wrist_ir_baseline_mm": [min(wrist_b), statistics.median(wrist_b), max(wrist_b)],
        "depth_error_table": depth_err,
    }

    # Per-task rows + action envelope
    def rng(e):
        return sum(hi - lo for lo, hi in zip(e["q01"], e["q99"])) / len(e["q01"])

    rows = []
    for d in tasks:
        slug = d["slug"]
        st = stats[slug]
        rows.append({
            "task": slug[len("G1_Dex1_"):], "eps": d["eps"], "frames": d["frames"],
            "avg_dur_s": round(d["avg_dur"], 2),
            "left_arm_range_q01_q99": round(rng(st["action.left_arm"]), 2),
            "right_arm_range_q01_q99": round(rng(st["action.right_arm"]), 2),
            "left_gripper_range": round(st["action.left_gripper"]["q99"][0] - st["action.left_gripper"]["q01"][0], 2),
            "right_gripper_range": round(st["action.right_gripper"]["q99"][0] - st["action.right_gripper"]["q01"][0], 2),
            "waist_exc_max": round(max(d["waist_exc"]), 3),
            "base_exc_max": round(max(abs(x) for x in d["base_exc"]), 3),
        })
    rows.sort(key=lambda r: -r["avg_dur_s"])
    out["task_rows"] = rows

    # Zero-policy conformance audit against per-task q01..q99 action envelope
    joint_keys = ["action.left_arm", "action.right_arm", "action.left_gripper",
                  "action.right_gripper", "action.pivot"]
    ee_keys = ["action.left_ee_pose_gripper_base", "action.right_ee_pose_gripper_base",
               "action.left_gripper", "action.right_gripper", "action.pivot"]

    def audit(keys):
        rates = []
        for slug, st in stats.items():
            viol = tot = 0
            for k in keys:
                e = st[k]
                for lo, hi in zip(e["q01"], e["q99"]):
                    tot += 1
                    if 0.0 < lo or 0.0 > hi:
                        viol += 1
            rates.append(viol / tot)
        return {"mean_violation_rate": statistics.mean(rates),
                "min": min(rates), "max": max(rates)}

    out["zero_policy_envelope_audit"] = {
        "joint": audit(joint_keys), "ee": audit(ee_keys),
    }

    # Action union q01..q99 and pivot invariance
    unions = {}
    for k in joint_keys:
        dims = len(next(iter(stats.values()))[k]["q01"])
        lo = [min(st[k]["q01"][i] for st in stats.values()) for i in range(dims)]
        hi = [max(st[k]["q99"][i] for st in stats.values()) for i in range(dims)]
        unions[k] = {"q01_union": [round(x, 3) for x in lo],
                     "q99_union": [round(x, 3) for x in hi]}
    out["action_envelope_union"] = unions

    with open(os.path.join(HERE, "profile_summary.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(json.dumps({k: out[k] for k in
                      ("totals", "avg_dur_s", "depth_geometry",
                       "zero_policy_envelope_audit")}, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
