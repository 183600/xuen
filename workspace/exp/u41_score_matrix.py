import json
from collections import Counter

TASKS = [
    ("T01", "hang_the_cup", "Easy", [50, 50], "杯子向后", "杯子向右", True),
    ("T02", "fruit_basket_collection", "Easy", [50, 50], "水果向前", "水果向右", True),
    ("T03", "pack_the_doll", "Easy", [50, 50], "娃娃向前", "娃娃向右", True),
    ("T04", "sort_fruit", "Easy", [30, 30, 40], "橘色盘子向左移动移动", "把梨往右移动", True),
    ("T05", "disconnect_ethernet", "Hard", [50, 50], "把网线另一头也插上", "移动道具手握网口", True),
    ("T06", "color_arrangement", "Easy", [30, 30, 40], "绿色积木向右移动", "红色积木向前移动", True),
    ("T07", "place_photo_frames", "Medium", [30, 30, 40], "相框向上移动", "相框向上移动", True),
    ("T08", "organize_bookshelf", "Easy", [50, 50], "抓到书后挪动架子", "书向右", False),
    ("T09", "toolbox_storage", "Hard", [25, 25, 25, 25], "胶带向后移动", "胶带向右移动", False),
    ("T10", "plug_charger", "Hard", [30, 30, 40], "抓插头前进行移动", "将插头拔起", True),
    ("T11", "pick_out_battery", "Medium", [30, 30, 40], "抓取电池之前动底座", "抓电池之后动绿色盒子", True),
    ("T12", "unlock", "Hard", [30, 30, 40], "锁向左移动", "中途把锁拿走", True),
    ("T13", "organize_test_cube", "Easy", [30, 30, 40], "试管向右移动", "试管向左移动", True),
    ("T14", "open_pill_bottle", "Hard", [50, 50], "拧开盖子之后拧动回来", "把瓶子向左移动", True),
    ("T15", "organize_tools", "Medium", [25, 25, 25, 25], "钳子向左移动", "螺丝刀向右移动", False),
    ("T16", "fold_towel", "Hard", [20, 20, 20, 20, 20], "将叠完的毛巾翻开", "将叠完的毛巾翻开", False),
    ("T17", "organize_stationery", "Easy", [20, 20, 20, 20, 20], "荧光笔向后", "笔盒合上之后手动打开", True),
    ("T18", "pack_bag", "Medium", [25, 25, 25, 25], "把文具盒向上移动", "把书包向左移动", True),
    ("T19", "zip_up", "Medium", [50, 50], "把包向左边移动", "拉上拉链之后拉开", False),
    ("T20", "paper_cup_stacking", "Easy", [30, 30, 40], "把左边的纸杯向上移动", "把右上角的纸杯向右移动", True),
    ("T21", "clear_plates", "Easy", [30, 30, 40], "把盘子向前移动", "把架子向左边移动", True),
    ("T22", "spell_robot", "Medium", [25, 25, 25, 25], "字母上移动", "字母向左边移动", True),
    ("T23", "store_racket", "Medium", [50, 50], "球拍向前移动", "球拍向左移动", True),
    ("T24", "sort_food_conveyor", "Medium", [50, 50], "可乐快到了然后放回传送带起点", "薯片快到了然后放回传送带起点", True),
    ("T25", "stack_cups", "Easy", [30, 30, 40], "把纸杯向左移动", "放了第一个马上放第二个挪一下底座", True),
    ("T26", "plug_in_ethernet", "Medium", [30, 30, 40], "把网线移开", "把插口移开", True),
    ("T27", "stack_bowls_three", "Easy", [30, 30, 40], "把粉色碗向下移动", "叠了第二个之后拿下第二个", True),
    ("T28", "store_earphones", "Hard", [25, 25, 25, 25], "把黄色盒子的耳机向前移动", "把红盒子的耳机向右移动", True),
    ("T29", "pack_iphone", "Hard", [30, 30, 40], "手机向上移动", "外壳盖移开", False),
    ("T30", "remove_pinned_note", "Medium", [50, 50], "把把黄色钉子移到中间", "把绿色钉子向下移动", False),
    ("T31", "pencil_case", "Medium", [30, 30, 40], None, None, False),
    ("T32", "syring_water", "Medium", [50, 50], None, None, False),
]

HAS_GENERALIZATION = {t[0] for t in TASKS if t[6] or t[4] is not None}
UNDO_H1 = {"T14", "T16", "T24"}
UNDO_H4 = {"T10", "T16", "T17", "T19", "T24", "T27"}

stats = {
    "n_tasks": len(TASKS),
    "difficulty": Counter(t[2] for t in TASKS),
    "n_steps": Counter(len(t[3]) for t in TASKS),
    "score_schemes": Counter(tuple(t[3]) for t in TASKS),
    "has_human_notes": sum(t[4] is not None and t[5] is not None for t in TASKS),
    "has_unseen_object_3": sum(t[6] for t in TASKS),
    "missing_unseen_but_has_gen": sorted(t[0] for t in TASKS if t[4] is not None and not t[6]),
    "missing_freeform_gen": sorted(t[0] for t in TASKS if t[4] is None and t[5] is None),
    "undo_human_1": sorted(UNDO_H1),
    "undo_human_4": sorted(UNDO_H4),
    "undo_union": sorted(UNDO_H1 | UNDO_H4),
}
stats["difficulty"] = dict(stats["difficulty"])
stats["n_steps"] = dict(stats["n_steps"])
stats["score_schemes"] = {"/".join(map(str, k)): v for k, v in stats["score_schemes"].items()}

per_task = []
for tid, slug, diff, scores, h1, h4, unseen in TASKS:
    n = len(scores)
    per_task.append({
        "task_id": tid, "slug": slug, "difficulty": diff,
        "n_steps": n, "scores": scores,
        "last_share": scores[-1] / 100,
        "first_step": scores[0],
        "partial_before_last": sum(scores[:-1]),
        "human_1_note": h1, "human_4_note": h4,
        "has_unseen_object_3": unseen,
    })
stats["mean_first_step"] = sum(t["first_step"] for t in per_task) / len(per_task)
stats["mean_partial_before_last"] = sum(t["partial_before_last"] for t in per_task) / len(per_task)
stats["mean_last_share"] = sum(t["last_share"] for t in per_task) / len(per_task)
stats["difficulty_x_steps"] = {
    d: dict(Counter(t["n_steps"] for t in per_task if t["difficulty"] == d))
    for d in ["Easy", "Medium", "Hard"]
}

with open("/home/runner/work/xuen/xuen/workspace/exp/u41_score_matrix_results.json", "w", encoding="utf-8") as f:
    json.dump({"stats": stats, "tasks": per_task}, f, ensure_ascii=False, indent=2)
print(json.dumps(stats, ensure_ascii=False, indent=2))
