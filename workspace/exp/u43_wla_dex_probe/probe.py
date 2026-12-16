#!/usr/bin/env python3
"""U43 probe: WLA interface facts for UniBot challenge.

Verifies:
  1. all 32 challenge tasks publish 5 language aliases in meta/tasks.parquet (160 total);
  2. action.pivot component ranges from full-dataset meta/stats.json;
  3. whether pivot[3:6] (waist target) is task-static or dynamic;
  4. WLA-1.0-Base model/repo metadata and server pivot mapping snippet.

Run:
  PYTHONPATH=/home/runner/work/xuen/xuen/workspace/.pylibs:/tmp/opencode/pylibs \
    python exp/u43_wla_dex_probe/probe.py
"""

from __future__ import annotations

import concurrent.futures
import json
import os
import re
import urllib.request
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
CACHE = Path("/tmp/opencode/u43")
CACHE.mkdir(parents=True, exist_ok=True)

TASKS = [
    "HangCup", "ArrangePlates", "ArrangeTestTubes", "ZipUp", "ColorArrangement",
    "Unlock", "DisconnectEthernet", "ConveyorSorting", "FruitCollection", "FoldTowel",
    "OrganizeBookshelf", "FruitSorting", "SpellRobot", "OrganizePencilCase",
    "OrganizeStationery", "StackBowls", "StoreCups", "OrganizeTools", "PackDoll",
    "PackBag", "PackPhone", "StoreEarphones", "StorePaddle", "PaperCupStacking",
    "PickOutBatteries", "ToolboxStorage", "PlugCharger", "SyringeWaterTransfer",
    "PlugInEthernet", "PlacePhotoFrame", "RemovePinnedNote", "PourOutMedicine",
]

UA = {"User-Agent": "Mozilla/5.0"}


def fetch(url: str, timeout: int = 40) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def hf_raw(repo_type: str, repo_id: str, path: str) -> bytes:
    return fetch(f"https://huggingface.co/{repo_type}/{repo_id}/resolve/main/{path}?download=true")


def get_task_languages(name: str):
    raw = hf_raw("datasets", f"unitreerobotics/G1_Dex1_{name}", "meta/tasks.parquet")
    table = pq.read_table(pa.BufferReader(raw)).to_pydict()
    text = table["task"][0]
    aliases = [x.strip() for x in text.split("@") if x.strip()]
    return name, {"task_index": table["task_index"][0], "n_aliases": len(aliases), "aliases": aliases}


def get_task_stats(name: str):
    raw = hf_raw("datasets", f"unitreerobotics/G1_Dex1_{name}", "meta/stats.json")
    d = json.loads(raw)
    piv = d["action.pivot"]
    base = d["action.base_command"]
    waist = d["observation.state.waist_state_joint"]
    lg = d["action.left_gripper"]
    rg = d["action.right_gripper"]

    def ranges(entry):
        return [round(float(b) - float(a), 6) for a, b in zip(entry["min"], entry["max"])]

    return name, {
        "pivot_min": [round(float(x), 6) for x in piv["min"]],
        "pivot_max": [round(float(x), 6) for x in piv["max"]],
        "pivot_range": ranges(piv),
        "base_range": ranges(base),
        "waist_state_range": ranges(waist),
        "gripper_action_max": [float(lg["max"][0]), float(rg["max"][0])],
        "n_frames": int(piv["count"][0]),
    }


def main():
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        lang = dict(ex.map(get_task_languages, TASKS))
        stats = dict(ex.map(get_task_stats, TASKS))

    total_aliases = sum(v["n_aliases"] for v in lang.values())
    dynamic_waist_tasks = {
        k: stats[k]["pivot_range"][3:6]
        for k in TASKS
        if max(stats[k]["pivot_range"][3:6]) > 1e-4
    }
    dynamic_vyaw_tasks = {
        k: stats[k]["pivot_range"][2]
        for k in TASKS if stats[k]["pivot_range"][2] > 1e-3
    }
    dynamic_height_tasks = {
        k: stats[k]["pivot_range"][6]
        for k in TASKS if stats[k]["pivot_range"][6] > 1e-4
    }
    static_waist_count = sum(
        1 for k in TASKS if max(stats[k]["pivot_range"][3:6]) <= 1e-4
    )
    pivot_height_means = {
        k: round((stats[k]["pivot_min"][6] + stats[k]["pivot_max"][6]) / 2, 4)
        for k in TASKS
    }

    server_path = CACHE / "wla_server.py"
    if server_path.exists():
        server_src = server_path.read_text()
    else:
        server_src = fetch(
            "https://raw.githubusercontent.com/unitreerobotics/unifolm-wla/main/"
            "model_server/action_server_wbc_msgpack_unitree.py"
        ).decode()
        server_path.write_text(server_src)

    snippet = {}
    lines = server_src.splitlines()
    for i, line in enumerate(lines):
        if "pivot = [vx, vy, vw, yaw, pitch, roll, height]" in line or "pivot = np.concatenate" in line:
            snippet[f"line_{i+1}"] = lines[max(0, i - 1):min(len(lines), i + 12)]
    obs_keys = re.findall(r'"(observation\.[^"]+)"', server_src)
    act_keys = sorted(set(re.findall(r'"(action\.[^"]+)"', server_src)))

    model = json.loads(Path(CACHE / "UnifoLM-WLA-1.0-Base.json").read_text())
    result = {
        "date": "2026-12-16",
        "tasks": len(TASKS),
        "language": {
            "total_aliases": total_aliases,
            "all_have_5": all(v["n_aliases"] == 5 for v in lang.values()),
            "examples": {k: lang[k]["aliases"][:2] for k in ["PlugCharger", "HangCup", "OrganizeTools"]},
        },
        "pivot_stats": {
            "pivot_dims_semantics_source": "WLA model_server/action_server_wbc_msgpack_unitree.py: "
                                           "[vx, vy, vw, waist_yaw, waist_pitch, waist_roll, height]",
            "static_waist_target_tasks": static_waist_count,
            "dynamic_waist_target_tasks": dynamic_waist_tasks,
            "dynamic_base_vyaw_tasks": dynamic_vyaw_tasks,
            "dynamic_height_tasks": dynamic_height_tasks,
            "pivot_heights": pivot_height_means,
            "per_task": stats,
        },
        "wla_server": {
            "obs_keys": sorted(set(obs_keys)),
            "action_keys": act_keys,
            "pivot_snippet": snippet,
        },
        "wla_model": {
            "id": model.get("id"),
            "gated": model.get("gated"),
            "downloads": model.get("downloads"),
            "lastModified": model.get("lastModified"),
            "license": (model.get("cardData") or {}).get("license"),
            "usedStorage": model.get("usedStorage"),
            "files": [x["rfilename"] for x in model.get("siblings", [])],
        },
    }
    out = HERE / "results.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2))
    print(json.dumps({
        "tasks": result["tasks"],
        "language": {k: result["language"][k] for k in ["total_aliases", "all_have_5"]},
        "static_waist_target_tasks": static_waist_count,
        "dynamic_waist_target_tasks": dynamic_waist_tasks,
        "dynamic_base_vyaw_tasks_count": len(dynamic_vyaw_tasks),
        "dynamic_height_tasks": dynamic_height_tasks,
        "wla_obs_keys": result["wla_server"]["obs_keys"],
        "wla_action_keys": result["wla_server"]["action_keys"],
        "wla_model": result["wla_model"],
        "written": str(out),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
