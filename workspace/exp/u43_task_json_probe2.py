import json, urllib.request, urllib.error
slugs = ["hang_the_cup","fruit_basket_collection","pack_the_doll","sort_fruit",
"disconnect_ethernet","color_arrangement","place_photo_frames","organize_bookshelf",
"toolbox_storage","plug_charger","pick_out_battery","unlock","organize_test_cube",
"open_pill_bottle","organize_tools","fold_towel","organize_stationery","pack_bag",
"zip_up","paper_cup_stacking","clear_plates","spell_robot","store_racket",
"sort_food_conveyor","stack_cups","plug_in_ethernet","stack_bowls_three",
"store_earphones","pack_iphone","remove_pinned_note","pencil_case","syring_water"]
def get(slug):
    url=f"https://unibot.unitree.com/tasks_v2/{slug}/info.json?v=2026-07"
    req=urllib.request.Request(url, headers={"Accept":"application/json","User-Agent":"Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            b=r.read()
        return {"slug":slug,"status":"ok","json":json.loads(b)}
    except urllib.error.HTTPError as e:
        return {"slug":slug,"status":f"http{e.code}"}
    except Exception as e:
        return {"slug":slug,"status":f"err:{e}"}
res=[get(s) for s in slugs]
json.dump(res, open("u43_task_json_all32_results.json","w"), ensure_ascii=False, indent=1)
ok=[r for r in res if r["status"]=="ok"]
print("ok",len(ok),"of",len(res))
for r in res:
    if r["status"]!="ok": print("MISS",r["slug"],r["status"])
for i,r in enumerate(ok,1):
    j=r["json"]
    print(i, j.get("task_id"), r["slug"], "|", j.get("difficulty_en"), "|", j.get("en_name"), "| steps", [(s.get("score"), s.get("en")) for s in j.get("score_steps",[])], "| gen", j.get("generalization"))
