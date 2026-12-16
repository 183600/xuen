import json, re, urllib.request, urllib.error
slugs = [
 "hang_cup","arrange_plates","arrange_test_tubes","zip_up","color_arrangement",
 "unlock","disconnect_ethernet","conveyor_sorting","fruit_collection","fold_towel",
 "organize_bookshelf","fruit_sorting","spell_robot","organize_pencil_case",
 "organize_stationery","stack_bowls","store_cups","organize_tools","pack_doll",
 "pack_bag","pack_phone","store_earphones","store_paddle","paper_cup_stacking",
 "pick_out_batteries","toolbox_storage","plug_charger","syringe_water_transfer",
 "plug_in_ethernet","place_photo_frame","remove_pinned_note","pour_out_medicine",
]
def get(slug):
    url=f"https://unibot.unitree.com/tasks_v2/{slug}/info.json"
    req=urllib.request.Request(url, headers={"Accept":"application/json","User-Agent":"Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            b=r.read()
        try:
            return {"slug":slug,"status":"ok","json":json.loads(b)}
        except Exception:
            return {"slug":slug,"status":"nonjson","head":b[:120].decode('utf-8','replace')}
    except urllib.error.HTTPError as e:
        return {"slug":slug,"status":f"http{e.code}"}
    except Exception as e:
        return {"slug":slug,"status":f"err:{e}"}
res=[get(s) for s in slugs]
json.dump(res, open("u43_task_json_probe_results.json","w"), ensure_ascii=False, indent=1)
ok=[r for r in res if r["status"]=="ok"]
print("ok",len(ok),"of",len(res))
for r in res:
    if r["status"]!="ok": print("MISS",r["slug"],r["status"], r.get("head","")[:60])
for r in ok:
    j=r["json"]
    print(j.get("task_id"), j.get("slug"), j.get("difficulty_en"), j.get("en_name"), "steps", len(j.get("score_steps",[])), "gen", list((j.get("generalization") or {}).keys()))
