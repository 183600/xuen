#!/usr/bin/env python3
"""Toy ROS2-like scheduler simulation for GAIT-ROL-ETHOS-BRIDGE.

Compares (a) naive single-threaded equal-priority executor (non-preemptive FIFO)
with (b) fixed-priority preemptive RT executor.  Reports RT deadline-miss rate,
p99 response time, and soft-path (explain/ethics) staleness.  This is a
synthetic sanity check, not a ROS 2 measurement.
"""
import json, math, random
from dataclasses import dataclass

RES = 0.05  # ms per tick
HORIZON = 10_000.0  # ms

@dataclass
class Task:
    name: str
    period: float
    wcet: float
    jitter: float
    priority: int
    rt: bool

TASKS = [
    Task("sensor",      1.0,   0.10, 0.02, 0, True),
    Task("state_est",   1.0,   0.12, 0.02, 1, True),
    Task("safety_mon",  1.0,   0.08, 0.01, 2, True),
    Task("impedance",   2.0,   0.15, 0.03, 3, True),
    Task("mcl_qp",      1.0,   0.25, 0.03, 4, True),
    Task("audit_log",  10.0,   0.80, 0.10, 5, False),
    Task("ethics",    200.0,  20.00, 2.00, 6, False),
    Task("explain",   250.0,  25.00, 3.00, 7, False),
]

def simulate(preemptive: bool, seed: int, tasks=None):
    tasks = TASKS if tasks is None else tasks
    rng = random.Random(seed)
    n_ticks = int(HORIZON / RES)
    # active instance per task
    active = [None] * len(tasks)   # dict(release, remaining, wcet)
    next_rel = [0.0] * len(tasks)
    resp = {t.name: [] for t in tasks}
    misses = {t.name: 0 for t in tasks}
    completions = {t.name: 0 for t in tasks}
    running = None
    for tick in range(n_ticks):
        t = tick * RES
        # release
        for i, task in enumerate(tasks):
            if t + 1e-9 >= next_rel[i]:
                if active[i] is not None:
                    # overrun: previous instance not finished
                    misses[task.name] += 1
                    resp[task.name].append(t - active[i]["release"])
                c = max(0.02, task.wcet + rng.uniform(-task.jitter, task.jitter))
                active[i] = {"release": t, "remaining": c, "wcet": c}
                next_rel[i] += task.period
        # choose task
        if preemptive:
            ready = [i for i, a in enumerate(active) if a is not None]
            if ready:
                idx = min(ready, key=lambda i: tasks[i].priority)
            else:
                idx = None
        else:
            if running is not None and active[running] is not None:
                idx = running
            else:
                ready = [i for i, a in enumerate(active) if a is not None]
                idx = min(ready, key=lambda i: active[i]["release"]) if ready else None
                running = idx
        if idx is None:
            continue
        a = active[idx]
        a["remaining"] -= RES
        if a["remaining"] <= 1e-9:
            r = t + RES - a["release"]
            resp[tasks[idx].name].append(r)
            completions[tasks[idx].name] += 1
            deadline = tasks[idx].period if tasks[idx].rt else 100.0
            if r > deadline + 1e-9:
                misses[TASKS[idx].name] += 1
            active[idx] = None
            if not preemptive:
                running = None
    out = {}
    for task in tasks:
        r = sorted(resp[task.name])
        if not r:
            out[task.name] = {"n": 0}
            continue
        p99 = r[min(len(r) - 1, int(0.99 * len(r)))]
        out[task.name] = {
            "n": len(r),
            "miss_rate": misses[task.name] / len(r),
            "mean_resp_ms": sum(r) / len(r),
            "p99_resp_ms": p99,
            "max_resp_ms": r[-1],
        }
    rt_names = [t.name for t in tasks if t.rt]
    soft_names = [t.name for t in tasks if not t.rt]
    out["_summary"] = {
        "rt_miss_rate": sum(out[n]["miss_rate"] for n in rt_names) / len(rt_names) if rt_names else 0.0,
        "rt_max_resp_ms": max(out[n]["max_resp_ms"] for n in rt_names) if rt_names else 0.0,
        "soft_p99_resp_ms": max(out[n]["p99_resp_ms"] for n in soft_names) if soft_names else 0.0,
        "soft_max_resp_ms": max(out[n]["max_resp_ms"] for n in soft_names) if soft_names else 0.0,
    }
    return out

def rta():
    # deadline-monotonic fixed priority response-time analysis for RT tasks
    rt = sorted([t for t in TASKS if t.rt], key=lambda x: x.priority)
    res = {}
    for i, task in enumerate(rt):
        hp = rt[:i]
        R = task.wcet
        for _ in range(100):
            nxt = task.wcet + sum(math.ceil(R / h.period) * h.wcet for h in hp)
            if abs(nxt - R) < 1e-9:
                break
            R = nxt
        res[task.name] = {"R_ms": R, "deadline_ms": task.period, "schedulable": R <= task.period + 1e-9}
    util = sum(t.wcet / t.period for t in TASKS)
    rt_util = sum(t.wcet / t.period for t in TASKS if t.rt)
    return {"tasks": res, "total_util": util, "rt_util": rt_util}

if __name__ == "__main__":
    seeds = [1, 2, 3, 4, 5]
    rt_tasks = [t for t in TASKS if t.rt]
    soft_tasks = [t for t in TASKS if not t.rt]
    results = {"seeds": seeds, "naive": [], "priority": [], "bridge": [], "rta": rta()}
    for s in seeds:
        results["naive"].append(simulate(False, s))
        results["priority"].append(simulate(True, s))
        # BRIDGE: RT tasks on core 0, soft tasks on core 1 (no interference)
        a = simulate(True, s, rt_tasks)
        b = simulate(True, s, soft_tasks)
        merged = {**a, **{k: v for k, v in b.items() if not k.startswith("_")}}
        rt_names = [t.name for t in rt_tasks]
        soft_names = [t.name for t in soft_tasks]
        merged["_summary"] = {
            "rt_miss_rate": sum(merged[n]["miss_rate"] for n in rt_names) / len(rt_names),
            "rt_max_resp_ms": max(merged[n]["max_resp_ms"] for n in rt_names),
            "soft_p99_resp_ms": max(merged[n]["p99_resp_ms"] for n in soft_names),
            "soft_max_resp_ms": max(merged[n]["max_resp_ms"] for n in soft_names),
        }
        results["bridge"].append(merged)

    def agg(mode):
        keys = ["rt_miss_rate", "rt_max_resp_ms", "soft_p99_resp_ms", "soft_max_resp_ms"]
        return {k: sum(r["_summary"][k] for r in results[mode]) / len(seeds) for k in keys}

    summary = {"naive_mean": agg("naive"), "priority_mean": agg("priority"), "bridge_mean": agg("bridge")}
    results["summary"] = summary
    with open("/home/runner/work/xuen/xuen/workspace/exp/bridge_ros_baseline.json", "w") as f:
        json.dump(results, f, indent=2)
    print(json.dumps(summary, indent=2))
    print(json.dumps(results["rta"], indent=2))
