"""U21 DEMO-AUDIT: descriptive audit of the UniBot-V1 demonstration corpus.

Purpose
-------
Ground the "demonstration data / dataset" round in measurements that a reader
can recompute, rather than in prose.  Two layers:

  (A) AUTHORITATIVE scale, from Hugging Face metadata (retrieved 2026-12-13):
      - HF collection API  -> numRows per dataset
      - meta/info.json     -> total_episodes, total_frames, total_tasks, fps, cameras
      Values are embedded below so the audit runs offline.

  (B) STRATIFIED motion audit: rows API pages (100 contiguous frames each),
      12 offsets spread uniformly over each dataset's row range.  We measure
      within-page consecutive frames only, so no cross-episode "motion" is
      fabricated.

Run
---
    PYTHONPATH=../.pylibs python3 exp/u21_demo_audit.py
    # optional: STRAT_DIR=/tmp/strat  UNIBOT_META=/tmp/unibot_meta
    # optional live refetch: FETCH=1

Output: exp/u21_demo_audit_results.json  (all numbers used in the artifact)

Caveat
------
Only 15/32 sub-datasets have a stratified row cache in this workspace.
The audit therefore reports MOTION statistics for 15 datasets and SCALE for
all 32.  Video bytes are not downloaded, so visual diversity is NOT measured
here; any visual claim in the artifact is explicitly marked as unmeasured.
"""
import glob
import json
import os
import urllib.parse
import urllib.request

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STRAT_DIR = os.environ.get("STRAT_DIR", os.path.join(HERE, "u21_strat_cache"))
META_DIR = os.environ.get("UNIBOT_META", "/tmp/unibot_meta")
OUT = os.path.join(HERE, "u21_demo_audit_results.json")
FETCH = os.environ.get("FETCH", "0") == "1"

# (dataset_slug, total_frames, total_episodes) from HF meta/info.json, 2026-12-13.
# total_tasks == 1 for all 32 (verified); fps == 30 for all.
SCALE = {
    "HangCup": (194564, 1043),
    "ArrangePlates": (683859, 1069),
    "ArrangeTestTubes": (535169, 1004),
    "ZipUp": (426552, 1006),
    "ColorArrangement": (625771, 1533),
    "Unlock": (420522, 970),
    "DisconnectEthernet": (323878, 1025),
    "ConveyorSorting": (383721, 1049),
    "FruitCollection": (340701, 1050),
    "FoldTowel": (814363, 1053),
    "OrganizeBookshelf": (316651, 1027),
    "FruitSorting": (330023, 1032),
    "SpellRobot": (951972, 1018),
    "OrganizePencilCase": (630494, 1024),
    "OrganizeStationery": (738414, 1028),
    "StackBowls": (295609, 979),
    "StoreCups": (609391, 1025),
    "OrganizeTools": (774261, 1032),
    "PackDoll": (624447, 1060),
    "PackBag": (483831, 1067),
    "PackPhone": (888914, 1016),
    "StoreEarphones": (709077, 982),
    "StorePaddle": (1072466, 1047),
    "PaperCupStacking": (402646, 969),
    "PickOutBatteries": (479925, 993),
    "ToolboxStorage": (1199136, 1064),
    "PlugCharger": (463451, 1022),
    "SyringeWaterTransfer": (474353, 1034),
    "PlugInEthernet": (496037, 1009),
    "PlacePhotoFrame": (348459, 1041),
    "RemovePinnedNote": (602619, 1026),
    "PourOutMedicine": (640970, 979),
}
FPS = 30
STATIC_EPS = 0.01        # rad/frame over 14 arm joints -> 0.3 rad/s at 30 fps
GRIP_CLOSED = 1.0        # Dex1 opening: ~0 closed .. 4.5 open


def fetch_strat(ds, total_frames, n_offsets=12, page=100):
    os.makedirs(STRAT_DIR, exist_ok=True)
    paths = []
    for k in range(n_offsets):
        off = int(k * total_frames / n_offsets)
        path = os.path.join(STRAT_DIR, f"{ds}_{off}.json")
        if not os.path.exists(path):
            if not FETCH:
                continue
            q = urllib.parse.urlencode({
                "dataset": f"unitreerobotics/G1_Dex1_{ds}",
                "config": "default", "split": "train",
                "offset": off, "length": page,
            })
            try:
                with urllib.request.urlopen(
                        f"https://datasets-server.huggingface.co/rows?{q}",
                        timeout=45) as r:
                    data = json.load(r)
            except Exception:
                continue
            with open(path, "w") as f:
                json.dump(data, f)
        paths.append(path)
    return paths


def load_rows(ds, total_frames):
    paths = fetch_strat(ds, total_frames)
    rows = []
    for p in paths:
        try:
            with open(p) as f:
                data = json.load(f)
        except (OSError, ValueError):
            continue
        for it in data.get("rows", []):
            rows.append(it["row"])
    return rows


def motion_stats(rows):
    """Consecutive within-episode frame statistics only."""
    if len(rows) < 20:
        return None
    rows = sorted(rows, key=lambda r: (r["episode_index"], r["frame_index"]))
    L = np.array([r["action.left_arm"] for r in rows], float)
    R = np.array([r["action.right_arm"] for r in rows], float)
    gl = np.array([r["action.left_gripper"] for r in rows], float)
    gr = np.array([r["action.right_gripper"] for r in rows], float)
    ep = np.array([r["episode_index"] for r in rows])

    q = np.concatenate([L, R], axis=1)
    dq = np.linalg.norm(np.diff(q, axis=0), axis=1)
    same = ep[1:] == ep[:-1]
    if same.sum() < 5:
        return None
    dq = dq[same]
    closed_prev = ((gl[1:] <= GRIP_CLOSED) | (gr[1:] <= GRIP_CLOSED))[same]

    static = dq < STATIC_EPS
    idle = static & ~closed_prev        # still + open gripper
    hold = static & closed_prev         # still + closed gripper (contact hold)
    move = ~static

    # action-manifold redundancy: PCA participation ratio of 14-D arm action
    A = q
    X = (A - A.mean(0)) / (A.std(0) + 1e-9)
    C = np.cov(X, rowvar=False)
    w = np.clip(np.linalg.eigvalsh(C)[::-1], 0, None)
    pr = float((w.sum() ** 2) / max((w ** 2).sum(), 1e-12))
    top3 = float(100 * w[:3].sum() / max(w.sum(), 1e-12))

    return {
        "sampled_rows": int(len(rows)),
        "episodes_in_sample": int(len(set(ep.tolist()))),
        "static_pct": float(100 * static.mean()),
        "idle_open_pct": float(100 * idle.mean()),
        "hold_closed_pct": float(100 * hold.mean()),
        "moving_pct": float(100 * move.mean()),
        "median_arm_delta_rad_per_frame": float(np.median(dq)),
        "action_participation_ratio": pr,
        "action_top3_pc_pct": top3,
        "gripper_open_p50_L": float(np.percentile(gl, 50)),
        "gripper_open_p50_R": float(np.percentile(gr, 50)),
    }


def main():
    total_frames = sum(v[0] for v in SCALE.values())
    total_episodes = sum(v[1] for v in SCALE.values())
    per_ds = {}
    for ds, (fr, ep) in SCALE.items():
        rows = load_rows(ds, fr)
        s = motion_stats(rows)
        rec = {
            "total_frames": fr,
            "total_episodes": ep,
            "mean_episode_frames": round(fr / ep, 1),
            "mean_episode_seconds": round(fr / ep / FPS, 2),
        }
        if s is not None:
            rec.update(s)
        per_ds[ds] = rec

    with_motion = [v for v in per_ds.values() if "static_pct" in v]
    agg = {}
    if with_motion:
        weights = np.array([v["sampled_rows"] for v in with_motion], float)
        for k in ("static_pct", "idle_open_pct", "hold_closed_pct", "moving_pct"):
            agg[k] = round(float(
                np.average([v[k] for v in with_motion], weights=weights)), 2)
        agg["action_participation_ratio_min"] = round(
            float(min(v["action_participation_ratio"] for v in with_motion)), 2)
        agg["action_participation_ratio_max"] = round(
            float(max(v["action_participation_ratio"] for v in with_motion)), 2)
        agg["action_top3_pc_pct_min"] = round(
            float(min(v["action_top3_pc_pct"] for v in with_motion)), 1)
        agg["action_top3_pc_pct_max"] = round(
            float(max(v["action_top3_pc_pct"] for v in with_motion)), 1)
        agg["static_pct_min"] = round(
            float(min(v["static_pct"] for v in with_motion)), 1)
        agg["static_pct_max"] = round(
            float(max(v["static_pct"] for v in with_motion)), 1)

    lens = sorted(v["mean_episode_frames"] for v in per_ds.values())
    out = {
        "meta": {
            "retrieved": "2026-12-13",
            "source": "HF collection API + per-dataset meta/info.json",
            "motion_datasets_measured": len(with_motion),
            "motion_datasets_total": len(SCALE),
            "note": "video not downloaded; visual diversity NOT measured",
        },
        "corpus": {
            "num_datasets": len(SCALE),
            "total_frames": total_frames,
            "total_episodes": total_episodes,
            "total_hours": round(total_frames / FPS / 3600, 1),
            "mean_episode_frames": round(total_frames / total_episodes, 1),
            "mean_episode_seconds": round(total_frames / total_episodes / FPS, 2),
            "mean_episode_frames_min": lens[0],
            "mean_episode_frames_max": lens[-1],
            "total_tasks_per_dataset": 1,
            "fps": FPS,
            "cameras": ["head_stereo_left", "head_stereo_right",
                         "wrist_left", "wrist_right"],
            "camera_shape": [480, 640, 3],
        },
        "motion_aggregate": agg,
        "per_dataset": per_ds,
    }
    with open(OUT, "w") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print(json.dumps({k: out[k] for k in ("corpus", "motion_aggregate")},
                     indent=2, ensure_ascii=False))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
