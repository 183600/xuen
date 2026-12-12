"""Fetch full episodes (frames) for selected UniBot-V1 tasks via HF datasets-server rows API.

Episode row offsets are derived from meta/episodes.parquet lengths (LeRobot v3 stores
episode rows contiguously, ordered by episode_index).

Kept fields (small):
  action.left_ee_pose_gripper_base / action.right_ee_pose_gripper_base (6+6)
  action.left_gripper / action.right_gripper (1+1)
  action.pivot (7), action.base_command (4)
  observation.state.left_ee_pose_gripper_base / right (6+6)
  observation.state.left_gripper / right (1+1)
  frame_index, episode_index, timestamp

Output: exp/r1_frames/<Task>/ep<idx>.json
"""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".pylibs"))
import pyarrow.parquet as pq  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
META = os.path.join(HERE, "meta32")
OUT = os.path.join(HERE, "r1_frames")
ROWS_API = ("https://datasets-server.huggingface.co/rows?dataset=unitreerobotics/G1_Dex1_{t}"
            "&config=default&split=train&offset={o}&length=100")

KEEP = [
    "action.left_ee_pose_gripper_base", "action.right_ee_pose_gripper_base",
    "action.left_gripper", "action.right_gripper", "action.pivot", "action.base_command",
    "observation.state.left_ee_pose_gripper_base", "observation.state.right_ee_pose_gripper_base",
    "observation.state.left_gripper", "observation.state.right_gripper",
    "frame_index", "episode_index", "timestamp",
]

TASKS = [
    "ArrangePlates", "SpellRobot", "StoreCups", "ColorArrangement", "PaperCupStacking",
    "PlugInEthernet", "PourOutMedicine", "SyringeWaterTransfer", "OrganizePencilCase",
    "PackDoll", "FoldTowel", "ConveyorSorting", "HangCup", "Unlock", "PlugCharger",
    "ToolboxStorage", "FruitSorting",
]
EPISODES = [0, 1]


def api_get(url, tries=4):
    for i in range(tries):
        r = subprocess.run(["curl", "-sSL", "-m", "120", url], capture_output=True, text=True)
        try:
            return json.loads(r.stdout)
        except Exception:
            import time
            time.sleep(2 * (i + 1))
    return None


def fetch_episode(task, ep):
    dst_dir = os.path.join(OUT, task)
    os.makedirs(dst_dir, exist_ok=True)
    dst = os.path.join(dst_dir, f"ep{ep}.json")
    if os.path.exists(dst) and os.path.getsize(dst) > 0:
        return (task, ep, "cached")
    ep_tbl = pq.read_table(os.path.join(META, task, "episodes.parquet"),
                           columns=["episode_index", "length"]).to_pydict()
    lengths = ep_tbl["length"]
    order = ep_tbl["episode_index"]
    # lengths are ordered by episode_index
    pairs = sorted(zip(order, lengths))
    offset = sum(l for ei, l in pairs if ei < ep)
    total = pairs[ep][1]
    frames = []
    got = 0
    while got < total:
        payload = api_get(ROWS_API.format(t=task, o=offset + got))
        if not payload or "rows" not in payload:
            return (task, ep, "ERR rows")
        for r in payload["rows"]:
            row = r["row"]
            frames.append({k: row[k] for k in KEEP if k in row})
        got += len(payload["rows"])
        if len(payload["rows"]) == 0:
            break
    with open(dst, "w") as f:
        json.dump({"task": task, "episode": ep, "frames": frames}, f)
    return (task, ep, f"ok {len(frames)} frames")


if __name__ == "__main__":
    jobs = [(t, e) for t in TASKS for e in EPISODES]
    with ThreadPoolExecutor(max_workers=4) as ex:
        for res in ex.map(lambda a: fetch_episode(*a), jobs):
            print(res, flush=True)
