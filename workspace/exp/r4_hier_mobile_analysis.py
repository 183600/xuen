#!/usr/bin/env python3
"""Round-4 UniBot corpus audit: hierarchical subgoal structure + mobile/root motion.

Inputs:
  * workspace/rounds/unibot_r4_intel/{info,stats}/<task>.json  (HF meta/info.json + meta/stats.json, fetched 2026-12-24)
  * workspace/exp/r16_rows_cache/<Task>_*.json                (datasets-server rows for 6 tasks, 3000 rows each)

Outputs:
  workspace/exp/r4_hier_mobile_results.json

Pure stdlib; no numpy required.
"""
import glob
import json
import math
import os
import statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
INTEL = os.path.join(ROOT, "rounds", "unibot_r4_intel")
CACHE = os.path.join(HERE, "r16_rows_cache")


def percentile(xs, q):
    if not xs:
        return None
    ys = sorted(xs)
    idx = min(len(ys) - 1, max(0, int(round((len(ys) - 1) * q))))
    return ys[idx]


def task_stats():
    out = []
    tot_eps = tot_frames = 0
    for p in sorted(glob.glob(os.path.join(INTEL, "info", "*.json"))):
        slug = os.path.basename(p)[:-5]
        info = json.load(open(p))
        stats = json.load(open(os.path.join(INTEL, "stats", slug + ".json")))
        eps = info.get("total_episodes", 0)
        frames = info.get("total_frames", 0)
        fps = info.get("fps", 30)
        tot_eps += eps
        tot_frames += frames
        bc = stats.get("action.base_command", {})
        ws = stats.get("action.waist_action_joint", {})
        bs = bc.get("std", [0, 0, 0, 0])
        wstd = ws.get("std", [0, 0, 0])
        out.append({
            "slug": slug,
            "name": slug.replace("G1_Dex1_", ""),
            "episodes": eps,
            "frames": frames,
            "avg_duration_s": round(frames / max(1, eps) / fps, 2),
            "base_std_vx_vy_yaw_h": [round(x, 5) for x in bs],
            "base_height_mean": round(bc.get("mean", [0, 0, 0, 0])[3], 4),
            "base_height_min": round(bc.get("min", [0, 0, 0, 0])[3], 4),
            "base_height_max": round(bc.get("max", [0, 0, 0, 0])[3], 4),
            "waist_std_yaw_roll_pitch": [round(x, 5) for x in wstd],
            "waist_std_sum": round(sum(wstd), 5),
        })
    out.sort(key=lambda r: -r["avg_duration_s"])
    return {
        "n_tasks": len(out),
        "total_episodes": tot_eps,
        "total_frames": tot_frames,
        "total_hours_at_30fps": round(tot_frames / 30.0 / 3600.0, 2),
        "tasks": out,
        "summary": {
            "max_base_vx_std": max(r["base_std_vx_vy_yaw_h"][0] for r in out),
            "max_base_vy_std": max(r["base_std_vx_vy_yaw_h"][1] for r in out),
            "max_base_yaw_std": max(r["base_std_vx_vy_yaw_h"][2] for r in out),
            "max_base_height_std": max(r["base_std_vx_vy_yaw_h"][3] for r in out),
            "max_waist_std_sum": max(r["waist_std_sum"] for r in out),
            "duration_min_s": min(r["avg_duration_s"] for r in out),
            "duration_max_s": max(r["avg_duration_s"] for r in out),
        },
    }


def gripper_events(g):
    ev = []
    state = "open" if g[0] > 2.5 else "closed"
    for i, v in enumerate(g):
        nxt = "closed" if v < 1.5 else ("open" if v > 3.5 else state)
        if nxt != state:
            ev.append((i, state, nxt))
            state = nxt
    return ev


def hierarchy_stats():
    tasks = ["OrganizeBookshelf", "ArrangePlates", "PickOutBatteries",
             "PlacePhotoFrame", "SpellRobot", "StackBowls"]
    per_task = []
    for task in tasks:
        rows = []
        files = sorted(glob.glob(os.path.join(CACHE, task + "_*.json")),
                       key=lambda p: int(p.rsplit("_", 1)[1].split(".")[0]))
        for f in files:
            rows.extend(r["row"] for r in json.load(open(f))["rows"])
        eps = {}
        for r in rows:
            eps.setdefault(r["episode_index"], []).append(r)
        grasp_pts = []
        close_counts = []
        carry_durs = []
        ep_durs = []
        bimanual = []
        reach_frac = []
        speed_med = []
        speed_p95 = []
        acf1s = []
        acf30s = []
        for e, fr in eps.items():
            if len(fr) < 150:
                continue
            ep_durs.append(len(fr) / 30.0)
            gr = [r["action.right_gripper"] for r in fr]
            gl = [r["action.left_gripper"] for r in fr]
            er = gripper_events(gr)
            el = gripper_events(gl)
            close_counts.append(sum(1 for x in er if x[2] == "closed") +
                                sum(1 for x in el if x[2] == "closed"))
            for evs, g, arm in ((er, gr, "right"), (el, gl, "left")):
                for k, (i, a, b) in enumerate(evs):
                    if a == "open" and b == "closed":
                        ee = fr[i]["observation.state.%s_ee_pose_gripper_base" % arm]
                        grasp_pts.append(ee[:3])
                    if a == "closed" and b == "open":
                        pass
                # open->close followed by close->open
                for k, (i, a, b) in enumerate(evs):
                    if a == "open" and b == "closed":
                        for j, a2, b2 in evs[k + 1:]:
                            if a2 == "closed" and b2 == "open":
                                carry_durs.append((j - i) / 30.0)
                                break
            both = sum(1 for a, b in zip(gr, gl) if a < 1.5 and b < 1.5)
            bimanual.append(both / float(len(fr)))
            ee = [r["observation.state.right_ee_pose_gripper_base"][:3] for r in fr]
            le = [r["observation.state.left_ee_pose_gripper_base"][:3] for r in fr]
            rr = [math.hypot(p[0], p[1]) for p in ee]
            rl = [math.hypot(p[0], p[1]) for p in le]
            reach_frac.append(sum(1 for a, b in zip(rr, rl) if max(a, b) > 0.5) / float(len(fr)))
            sp = [math.dist(ee[i], ee[i + 1]) * 30.0 for i in range(len(ee) - 1)]
            speed_med.append(st.median(sp))
            speed_p95.append(percentile(sp, 0.95))
            def acf(x, lag):
                if len(x) <= lag + 1:
                    return None
                m = sum(x) / len(x)
                a = [v - m for v in x]
                den = sum(v * v for v in a)
                if den <= 1e-12:
                    return None
                num = sum(a[i] * a[i + lag] for i in range(len(a) - lag))
                return num / den
            acf1s.append(acf(sp, 1))
            acf30s.append(acf(sp, 30))
        rad = [math.hypot(p[0], p[1]) for p in grasp_pts]
        def frac_after(dx, dy, thr=0.60):
            if not grasp_pts:
                return None
            n = sum(1 for p in grasp_pts if math.hypot(p[0] + dx, p[1] + dy) > thr)
            return round(n / float(len(grasp_pts)), 4)
        per_task.append({
            "task": task,
            "episodes_analyzed": len(ep_durs),
            "episode_duration_median_s": round(st.median(ep_durs), 2) if ep_durs else None,
            "close_events_per_episode_mean": round(sum(close_counts) / len(close_counts), 2) if close_counts else None,
            "carry_duration_median_s": round(st.median(carry_durs), 2) if carry_durs else None,
            "carry_duration_p90_s": round(percentile(carry_durs, 0.90), 2) if carry_durs else None,
            "bimanual_both_closed_frac": round(sum(bimanual) / len(bimanual), 4) if bimanual else None,
            "reach_gt_0_5m_frac": round(sum(reach_frac) / len(reach_frac), 4) if reach_frac else None,
            "ee_speed_median_mps": round(st.median(speed_med), 3) if speed_med else None,
            "ee_speed_p95_mps": round(st.median(speed_p95), 3) if speed_p95 else None,
            "speed_autocorr_lag1_mean": round(sum(x for x in acf1s if x is not None) / max(1, len([x for x in acf1s if x is not None])), 3),
            "speed_autocorr_lag30_1s_mean": round(sum(x for x in acf30s if x is not None) / max(1, len([x for x in acf30s if x is not None])), 3),
            "n_grasp_points": len(grasp_pts),
            "grasp_radial_median_m": round(st.median(rad), 3) if rad else None,
            "grasp_radial_p90_m": round(percentile(rad, 0.90), 3) if rad else None,
            "grasp_radial_max_m": round(max(rad), 3) if rad else None,
            "grasp_frac_gt_0_55m": round(sum(1 for r in rad if r > 0.55) / len(rad), 4) if rad else None,
            "grasp_frac_gt_0_60m": round(sum(1 for r in rad if r > 0.60) / len(rad), 4) if rad else None,
            "grasp_frac_gt_0_60m_after_shift_x10cm": frac_after(0.10, 0.0),
            "grasp_frac_gt_0_60m_after_shift_y10cm": frac_after(0.0, 0.10),
            "grasp_frac_gt_0_60m_after_shift_x15cm": frac_after(0.15, 0.0),
        })
    return per_task


if __name__ == "__main__":
    res = {
        "retrieved": "2026-12-24",
        "sources": [
            "https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset",
            "https://huggingface.co/datasets/<dataset>/raw/main/meta/{info,stats}.json",
            "datasets-server rows cached in exp/r16_rows_cache (6 tasks x 3000 rows)",
        ],
        "corpus": task_stats(),
        "hierarchy": hierarchy_stats(),
    }
    out = os.path.join(HERE, "r4_hier_mobile_results.json")
    json.dump(res, open(out, "w"), ensure_ascii=False, indent=1)
    print("wrote", out)
    c = res["corpus"]
    print("tasks=%d eps=%d frames=%d hours=%.2f" % (
        c["n_tasks"], c["total_episodes"], c["total_frames"], c["total_hours_at_30fps"]))
    print("summary", json.dumps(c["summary"], ensure_ascii=False))
    for r in res["hierarchy"]:
        print(r["task"], "subgoals/ep=%.1f" % r["close_events_per_episode_mean"],
              "carry_med=%.1fs" % r["carry_duration_median_s"],
              "ep_med=%.1fs" % r["episode_duration_median_s"],
              "reach>0.5m=%.0f%%" % (100 * r["reach_gt_0_5m_frac"]),
              "acf1s=%.2f" % r["speed_autocorr_lag30_1s_mean"],
              "grasp r90=%.2f max=%.2f" % (r["grasp_radial_p90_m"], r["grasp_radial_max_m"]))
