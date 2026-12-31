"""Iteration I local audit: how much of UniBot-V1 is context/history dependent,
and how much online-learning budget the 32x10 evaluation stream provides.

Inputs : exp/unibot_task_info_32.json (official task descriptions + score steps + generalization notes)
         exp/unibot_generalization_kg.json (skill/object step graph)
Output : exp/ctx_online_audit_out.txt
"""
from __future__ import annotations
import json, re
from collections import Counter
from pathlib import Path

EXP = Path(__file__).resolve().parent
info = json.load(open(EXP / "unibot_task_info_32.json"))
kg = json.load(open(EXP / "unibot_generalization_kg.json"))

rows = []
for tid, v in info.items():
    desc = v.get("en_desc", "")
    steps = v.get("score_steps", [])
    gen = v.get("generalization", {})
    low = desc.lower()
    rows.append({
        "tid": tid,
        "slug": v.get("slug"),
        "n_steps": len(steps),
        "weights": [s.get("score") for s in steps],
        "multi_object": bool(re.search(r"\b(all|each|every|three|two)\b", low)),
        "order_or_color": bool(re.search(r"(order|from right to left|first|top|bottom|left|right|matching|color)", low)),
        "relational": bool(re.search(r"(on the|into the|onto the|in front of|inside)", low)),
        "has_unseen_obj_note": "unseen_object_3" in gen,
        "has_human_note": ("human_1_note" in gen) or ("human_4_note" in gen),
        "n_score_steps_ge3": len(steps) >= 3,
    })

step_hist = Counter(r["n_steps"] for r in rows)
weight_hist = Counter(w for r in rows for w in r["weights"])
summary = {
    "n_tasks": len(rows),
    "steps_total": sum(r["n_steps"] for r in rows),
    "step_hist": dict(sorted(step_hist.items())),
    "step_weight_hist": dict(sorted(weight_hist.items())),
    "multi_step_ge3_tasks": sum(r["n_score_steps_ge3"] for r in rows),
    "multi_object_tasks": sum(r["multi_object"] for r in rows),
    "order_or_color_tasks": sum(r["order_or_color"] for r in rows),
    "relational_tasks": sum(r["relational"] for r in rows),
    "unseen_object_notes": sum(r["has_unseen_obj_note"] for r in rows),
    "human_intervention_notes": sum(r["has_human_note"] for r in rows),
    "eval_episodes_32x10": 320,
    "interference_episodes_64": 64,
    "prior_episode_opportunities_per_task_first_9": 9,
    "total_prior_episodes_before_last": 32 * 9,
    "public_demo_episodes": 32000,
}

lines = ["== context/online audit (official task info 2026-12-31) =="]
for k, v in summary.items():
    lines.append(f"{k}: {v}")
lines.append("\n-- per-task --")
for r in rows:
    lines.append(f"{r['tid']} {r['slug']:<22} steps={r['n_steps']} weights={r['weights']} "
                 f"multi={int(r['multi_object'])} order={int(r['order_or_color'])} "
                 f"rel={int(r['relational'])} unseen={int(r['has_unseen_obj_note'])} human={int(r['has_human_note'])}")
(EXP / "ctx_online_audit_out.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines[:22]))
