#!/usr/bin/env python3
"""U41 audit of the frozen 32-task scoring/state structure from tasks_v2_all.json."""
import collections
import json
import os
import re
import statistics

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(BASE, "tasks_v2_all.json")
OUT = os.path.join(BASE, "u41_task_state_audit_results.json")

UNDO_RE = re.compile(r"(之后|叠完|拉上|中途|拔起|翻开|合上|拧开|放了.*之后|叠了.*之后|拿走)")


def main():
    d = json.load(open(SRC, encoding="utf-8"))
    assert len(d) == 32, len(d)
    difficulty = collections.Counter()
    step_counts = collections.Counter()
    weights = collections.Counter()
    gen_keys = collections.Counter()
    last_share = []
    per_diff = collections.defaultdict(lambda: {"n": 0, "steps": [], "last_share": []})
    episodes_total = 0
    human1 = human4 = unseen = 0
    undo_like = []
    rows = []
    for slug, t in d.items():
        diff = t.get("difficulty_en")
        steps = t.get("score_steps") or []
        ws = [int(s["score"]) for s in steps]
        assert sum(ws) == 100, (slug, ws)
        g = t.get("generalization") or {}
        h1 = g.get("human_1_note")
        h4 = g.get("human_4_note")
        un = g.get("unseen_object_3")
        human1 += bool(h1)
        human4 += bool(h4)
        unseen += bool(un)
        for k in g:
            gen_keys[k] += 1
        difficulty[diff] += 1
        step_counts[len(ws)] += 1
        weights.update(ws)
        share = ws[-1] / sum(ws)
        last_share.append(share)
        per_diff[diff]["n"] += 1
        per_diff[diff]["steps"].append(len(ws))
        per_diff[diff]["last_share"].append(share)
        episodes_total += len(t.get("episodes") or [])
        if h4 and UNDO_RE.search(h4):
            undo_like.append({"task_id": t.get("task_id"), "slug": slug,
                              "human_1": h1, "human_4": h4})
        rows.append({
            "task_id": t.get("task_id"), "slug": slug, "difficulty": diff,
            "n_score_steps": len(ws), "weights": ws,
            "last_step_share": round(share, 3),
            "human_1": h1, "human_4": h4, "unseen_object_3": un,
            "n_episodes_listed": len(t.get("episodes") or []),
        })
    out = {
        "source": SRC,
        "date": "2026-12-16",
        "n_tasks": len(d),
        "difficulty_counts": dict(difficulty),
        "score_step_count_histogram": {str(k): v for k, v in sorted(step_counts.items())},
        "score_weight_values": {str(k): v for k, v in sorted(weights.items())},
        "last_step_share": {
            "mean": round(statistics.mean(last_share), 4),
            "min": round(min(last_share), 4),
            "max": round(max(last_share), 4),
        },
        "per_difficulty": {
            k: {
                "n": v["n"],
                "mean_n_steps": round(statistics.mean(v["steps"]), 3),
                "mean_last_step_share": round(statistics.mean(v["last_share"]), 4),
            } for k, v in per_diff.items()
        },
        "generalization_fields": {
            "human_1_present": human1, "human_4_present": human4,
            "unseen_object_3_present": unseen,
            "key_counts": dict(gen_keys),
        },
        "human_4_undo_like_keyword_screen": {
            "count": len(undo_like),
            "denominator_human_4_notes": human4,
            "note": "Coarse keyword screen; not a final semantic label.",
            "matches": undo_like,
        },
        "episodes_listed_total": episodes_total,
        "tasks": rows,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: v for k, v in out.items() if k != "tasks"}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
