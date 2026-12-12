"""Round-1 ( multilingual / trajectory-opt / context ) metadata analysis for UniBot-V1.

Inputs: exp/meta32/<Task>/{info.json,tasks.parquet,episodes.parquet}  (fetched from HF, 2026-12-12)
Outputs: exp/round1_meta_stats.json + printed report.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".pylibs"))
import pyarrow.parquet as pq  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
META = os.path.join(HERE, "meta32")
TASKS = sorted(os.listdir(META))

report = {"tasks": {}, "instruction": [], "episode_len": {}, "totals": {}}

all_ep_len = []
for t in TASKS:
    d = os.path.join(META, t)
    info = json.load(open(os.path.join(d, "info.json")))
    tasks_tbl = pq.read_table(os.path.join(d, "tasks.parquet")).to_pydict()
    ep_tbl = pq.read_table(os.path.join(d, "episodes.parquet"), columns=None).to_pydict()
    ep_len = ep_tbl.get("length") or ep_tbl.get("episode_length") or []
    tasks_col = ep_tbl.get("tasks") or []
    all_ep_len.extend(ep_len or [])
    report["tasks"][t] = {
        "total_episodes": info.get("total_episodes"),
        "total_frames": info.get("total_frames"),
        "total_tasks": info.get("total_tasks"),
        "fps": info.get("fps"),
        "n_ep_rows": len(ep_len or []),
        "ep_len_mean": (sum(ep_len) / len(ep_len)) if ep_len else None,
        "ep_len_min": min(ep_len) if ep_len else None,
        "ep_len_max": max(ep_len) if ep_len else None,
        "task_strings": tasks_tbl.get("task"),
    }
    report["instruction"].append({"task": t, "strings": tasks_tbl.get("task")})

# ---- instruction inventory -------------------------------------------------
uniq = []
for row in report["instruction"]:
    for s in row["strings"] or []:
        uniq.append((row["task"], s))
report["totals"]["n_instruction_strings"] = len(uniq)
report["totals"]["n_unique_strings"] = len({s for _, s in uniq})
report["totals"]["n_tasks_with_cjk"] = sum(
    1 for _, s in uniq if any("\u4e00" <= c <= "\u9fff" for c in s))
report["totals"]["n_tasks_with_ascii_only"] = sum(
    1 for _, s in uniq if all(ord(c) < 128 for c in s))

# ---- episode length / chunk statistics -------------------------------------
def pct(a, q):
    a = sorted(a)
    if not a:
        return None
    i = min(len(a) - 1, int(round(q / 100.0 * (len(a) - 1))))
    return a[i]

lens = [x for x in all_ep_len if x]
report["totals"]["episodes_total"] = len(lens)
report["totals"]["frames_total"] = sum(lens)
report["totals"]["ep_len_frames"] = {
    "min": min(lens), "p10": pct(lens, 10), "p50": pct(lens, 50),
    "p90": pct(lens, 90), "max": max(lens),
}
report["totals"]["ep_len_sec"] = {
    k: (None if v is None else round(v / 30.0, 2))
    for k, v in report["totals"]["ep_len_frames"].items()
}
for T in (8, 16, 30):
    report["totals"][f"chunks_per_episode_T{T}"] = {
        "p10": round(pct(lens, 10) / T, 2), "p50": round(pct(lens, 50) / T, 2),
        "p90": round(pct(lens, 90) / T, 2),
    }

# per-task episode-length buckets
report["episode_len"] = {t: report["tasks"][t]["ep_len_mean"] for t in TASKS}

with open(os.path.join(HERE, "round1_meta_stats.json"), "w") as f:
    json.dump(report, f, indent=2, ensure_ascii=False)

print("== instruction inventory ==")
for t, s in uniq:
    print(f"  {t:22s} | {s}")
print("unique strings:", report["totals"]["n_unique_strings"],
      "| tasks with CJK:", report["totals"]["n_tasks_with_cjk"],
      "| ascii-only:", report["totals"]["n_tasks_with_ascii_only"])
print("== episode length (frames) ==", report["totals"]["ep_len_frames"])
print("== episode length (sec @30fps) ==", report["totals"]["ep_len_sec"])
for T in (8, 16, 30):
    print(f"  chunks/episode T={T}:", report["totals"][f"chunks_per_episode_T{T}"])
print("== per-task ==")
for t in TASKS:
    r = report["tasks"][t]
    print(f"  {t:22s} eps={r['total_episodes']:5d} frames={r['total_frames']:9d} "
          f"len(mean/min/max)={r['ep_len_mean']:.0f}/{r['ep_len_min']}/{r['ep_len_max']} "
          f"ntasks={r['total_tasks']}")
