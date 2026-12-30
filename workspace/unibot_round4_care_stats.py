#!/usr/bin/env python3
"""Round 4 (v1.5) leaderboard checks for the Contact-Aware Recovery & Execution layer.

Reads workspace/unibot_leaderboard_2026-12-30.json (official JSON snapshot).
Pure stdlib; no external dependencies.
"""
import json
import os
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "unibot_leaderboard_2026-12-30.json")


def main():
    data = json.load(open(SRC, encoding="utf-8"))
    tasks = data["tasks"]
    models = data["models"]
    names = [m["model_name"] for m in models]

    def table(key):
        out = []
        for m in models:
            by_task = {tm["task"]: tm[key] for tm in m["task_metrics"]}
            out.append([by_task[t] for t in tasks])
        return out

    succ = table("success_rate")
    step = table("step_score")
    dur = table("avg_duration_sec")
    n_models, n_tasks = len(models), len(tasks)

    print("== models ==")
    for i, m in enumerate(models):
        print(f"{i+1:2d} {m['model_name']:16s} {m['user_name']:24s} "
              f"succ={m['avg_success_rate']:.1f} step={m['avg_step_score']:.1f} dur={m['avg_duration_sec']:.2f}")

    print("\n== per-task (sorted by mean success over 8 models) ==")
    rows = []
    for j, t in enumerate(tasks):
        vals = [succ[i][j] for i in range(n_models)]
        mean = sum(vals) / n_models
        best = max(range(n_models), key=lambda i: succ[i][j])
        rows.append((mean, t, min(vals), max(vals), max(vals) - min(vals),
                     succ[0][j], step[0][j], names[best], vals))
    rows.sort()
    print("mean  min   max   spread top1  step0 best_model        task")
    for mean, t, mn, mx, spr, t1, st1, bm, vals in rows:
        print(f"{mean:5.1f} {mn:5.1f} {mx:5.1f} {spr:5.1f} {t1:5.1f} {st1:5.1f} {bm:16s} {t}")

    wins = Counter()
    ties = 0
    for j, _ in enumerate(tasks):
        vals = [succ[i][j] for i in range(n_models)]
        mx = max(vals)
        winners = [i for i, v in enumerate(vals) if v == mx]
        if len(winners) > 1:
            ties += 1
        for i in winners:
            wins[i] += 1.0 / len(winners)
    print("\n== success wins by task (fractional ties) ==")
    for i, nm in enumerate(names):
        print(f"{nm:16s} wins={wins[i]:.2f} tasks")
    print(f"ties={ties}/{n_tasks}; per-task oracle mean={sum(r[3] for r in rows)/n_tasks:.2f}% "
          f"vs top1={sum(succ[0])/n_tasks:.2f}%")

    groups = {
        "contact/insertion": ["Plug In Ethernet", "Unlock", "Open Pill Bottle", "Arrange Test Tubes",
                              "Plug Charger", "Pick Out Battery", "Remove Pinned Note", "Disconnect Ethernet",
                              "Syringe Water Transfer"],
        "deformable/bimanual": ["Fold Towel", "Zip Up", "Pack Bag", "Pack the Doll", "Hang the Cup",
                                "Paper Cup Stacking", "Stack Cups", "Stack Bowls", "Place Photo Frames",
                                "Pack Phone"],
        "sort/organize": ["Fruit Sorting", "Conveyor Food Sorting", "Fruit Basket Collection",
                          "Color Arrangement", "Organize Stationery", "Organize Tools", "Organize Bookshelf",
                          "Toolbox Storage", "Spell robot", "Clear Plates", "Store Earphones", "Store Racket",
                          "Organize Pencil Case"],
    }
    print("\n== crude manual groups (direction only) ==")
    for g, ts in groups.items():
        idx = [tasks.index(t) for t in ts]
        vals = [succ[i][j] for i in range(n_models) for j in idx]
        print(f"{g:20s} n={len(idx):2d} mean_succ={sum(vals)/len(vals):.1f}")

    print("\n== low-success, high-spread tasks (mean<24, spread>18) ==")
    for mean, t, mn, mx, spr, t1, st1, bm, vals in rows:
        if mean < 24 and spr > 18:
            print(f"{t:24s} mean={mean:.1f} spread={spr:.1f} top1={t1:.1f} best={bm} {mx:.1f}")

    print("\n== top1 extremes ==")
    t1rows = sorted((succ[0][j], tasks[j], step[0][j], dur[0][j]) for j in range(n_tasks))
    print("weakest:", [f"{t}({p:.1f})" for p, t, _, _ in t1rows[:6]])
    print("strongest:", [f"{t}({p:.1f})" for p, t, _, _ in t1rows[-6:]])


if __name__ == "__main__":
    main()
