"""Fetch official LeRobot v3 metadata for all 32 UniBot-V1 task datasets.

Sources (HF resolve URLs):
  meta/info.json            -> fps, features, total episodes/frames
  meta/tasks.parquet        -> canonical instruction strings per task id
  meta/episodes/chunk-000/file-000.parquet -> per-episode length + task id

Output: exp/meta32/<Task>/{info.json,tasks.parquet,episodes.parquet}
"""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".pylibs"))

BASE = "https://huggingface.co/datasets/unitreerobotics/{task}/resolve/main/{path}"
OUT = os.path.join(os.path.dirname(__file__), "meta32")

TASKS = [
    "HangCup", "ArrangePlates", "ArrangeTestTubes", "ZipUp", "ColorArrangement", "Unlock",
    "DisconnectEthernet", "ConveyorSorting", "FruitCollection", "FoldTowel", "OrganizeBookshelf",
    "FruitSorting", "SpellRobot", "OrganizePencilCase", "OrganizeStationery", "StackBowls",
    "StoreCups", "OrganizeTools", "PackDoll", "PackBag", "PackPhone", "StoreEarphones",
    "StorePaddle", "PaperCupStacking", "PickOutBatteries", "ToolboxStorage", "PlugCharger",
    "SyringeWaterTransfer", "PlugInEthernet", "PlacePhotoFrame", "RemovePinnedNote",
    "PourOutMedicine",
]

PATHS = [
    ("info.json", "meta/info.json"),
    ("tasks.parquet", "meta/tasks.parquet"),
    ("episodes.parquet", "meta/episodes/chunk-000/file-000.parquet"),
]


def fetch(task, name, path):
    dst_dir = os.path.join(OUT, task)
    os.makedirs(dst_dir, exist_ok=True)
    dst = os.path.join(dst_dir, name)
    if os.path.exists(dst) and os.path.getsize(dst) > 0:
        return (task, name, "cached")
    url = BASE.format(task="G1_Dex1_" + task, path=path)
    tmp = dst + ".tmp"
    for attempt in range(4):
        code = subprocess.run(
            ["curl", "-sSL", "-m", "120", "-o", tmp, "-w", "%{http_code}", url],
            capture_output=True, text=True).stdout.strip()
        if code == "200" and os.path.getsize(tmp) > 0:
            os.replace(tmp, dst)
            return (task, name, f"ok {os.path.getsize(dst)}B")
        import time
        time.sleep(3 * (attempt + 1))
    if os.path.exists(tmp):
        os.remove(tmp)
    return (task, name, f"ERR http {code}")


if __name__ == "__main__":
    jobs = [(t, n, p) for t in TASKS for n, p in PATHS]
    with ThreadPoolExecutor(max_workers=3) as ex:
        for res in ex.map(lambda a: fetch(*a), jobs):
            print(res, flush=True)
