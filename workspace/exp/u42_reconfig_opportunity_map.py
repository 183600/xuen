"""U42 ReMech opportunity map (task JSON + cached demo stats).

Descriptive only; categories are provisional manual labels over official
tasks_v2_all.json score_steps, not official annotations.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
tasks = json.load(open(os.path.join(HERE, "tasks_v2_all.json"), encoding="utf-8"))
demo = json.load(open(os.path.join(HERE, "u42_reconfig_demo_stats.json"), encoding="utf-8"))

# Provisional manual labels: score_steps require holding/fixing one object
# while acting on/with another, or explicit left/right dual contact.
DUAL_CONTACT = {
    "T05", "T10", "T12", "T16", "T18", "T19", "T23", "T26", "T31", "T32",
}
# Score steps involve insertion / closing / zipping / stacking (contact-rich
# fitting or closure that changes contact topology).
FIT_CLOSE_STACK = {
    "T01", "T09", "T10", "T12", "T14", "T17", "T18", "T19", "T20", "T22",
    "T23", "T25", "T26", "T27", "T28", "T29", "T31", "T32",
}
# human_4 / human_1 notes that undo or reopen a completed state (keyword screen
# from previous audit; provisional).
UNDO_NOTES = {"T10", "T14", "T16", "T17", "T19", "T24", "T27"}

# Map slug (task JSON key) to G1_Dex1_<Dataset> cache key prefix used in demo.
DEMO_ALIAS = {
    "hang_the_cup": "HangCup",
    "fruit_basket_collection": "FruitCollection",
    "unlock": "Unlock",
    "disconnect_ethernet": "DisconnectEthernet",
    "plug_in_ethernet": "PlugInEthernet",
    "plug_charger": "PlugCharger",
    "open_pill_bottle": "PourOutMedicine",
    "fold_towel": "FoldTowel",
    "organize_stationery": "OrganizeStationery",
    "zip_up": "ZipUp",
    "syring_water": "SyringeWaterTransfer",
    "color_arrangement": "ColorArrangement",
    "sort_food_conveyor": "ConveyorSorting",
    "organize_bookshelf": "OrganizeBookshelf",
    "stack_bowls_three": "StackBowls",
    "remove_pinned_note": "RemovePinnedNote",
    "store_earphones": "StoreEarphones",
    "organize_test_cube": "ArrangeTestTubes",
    "clear_plates": "ArrangePlates",
}

rows = []
for slug, t in tasks.items():
    tid = t["task_id"]
    rec = {
        "task_id": tid,
        "slug": slug,
        "difficulty": t.get("difficulty_en"),
        "n_steps": len(t["score_steps"]),
        "scores": [s["score"] for s in t["score_steps"]],
        "dual_contact_manual": tid in DUAL_CONTACT,
        "fit_close_stack_manual": tid in FIT_CLOSE_STACK,
        "undo_notes_keyword": tid in UNDO_NOTES,
        "has_human_notes": bool(t.get("generalization")),
    }
    dkey = DEMO_ALIAS.get(slug)
    if dkey and dkey in demo:
        rec["demo_preview"] = demo[dkey]
    rows.append(rec)

n = len(rows)
summary = {
    "n_tasks": n,
    "dual_contact": sum(r["dual_contact_manual"] for r in rows),
    "fit_close_stack": sum(r["fit_close_stack_manual"] for r in rows),
    "undo_notes": sum(r["undo_notes_keyword"] for r in rows),
    "dual_and_undo": sorted(
        r["task_id"] for r in rows
        if r["dual_contact_manual"] and r["undo_notes_keyword"]
    ),
    "n_ge3_steps": sum(r["n_steps"] >= 3 for r in rows),
    "mean_steps": round(sum(r["n_steps"] for r in rows) / n, 4),
    "demo_tasks_joined": sum("demo_preview" in r for r in rows),
    "provisional": True,
}
out = {"summary": summary, "tasks": rows}
path = os.path.join(HERE, "u42_reconfig_opportunity_map.json")
json.dump(out, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(summary, ensure_ascii=False, indent=1))
print("wrote", path)
