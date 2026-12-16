import json, urllib.request, urllib.error, concurrent.futures, re, time
names = ["HangCup","ArrangePlates","ArrangeTestTubes","ZipUp","ColorArrangement","Unlock",
"DisconnectEthernet","ConveyorSorting","FruitCollection","FoldTowel","OrganizeBookshelf",
"FruitSorting","SpellRobot","OrganizePencilCase","OrganizeStationery","StackBowls","StoreCups",
"OrganizeTools","PackDoll","PackBag","PackPhone","StoreEarphones","StorePaddle","PaperCupStacking",
"PickOutBatteries","ToolboxStorage","PlugCharger","SyringeWaterTransfer","PlugInEthernet",
"PlacePhotoFrame","RemovePinnedNote","PourOutMedicine"]
def get_meta(n):
    u=f"https://huggingface.co/api/datasets/unitreerobotics/G1_Dex1_{n}"
    try:
        with urllib.request.urlopen(u,timeout=30) as r:d=json.load(r)
        cd=d.get("cardData") or {}
        return n,{"status":"ok","gated":d.get("gated"),"license":cd.get("license"),"lastModified":d.get("lastModified"),"private":d.get("private")}
    except Exception as e: return n,{"status":"err","error":str(e)}
def get_task(t):
    slug=t["slug"]
    u=f"https://unibot.unitree.com/tasks_v2/{slug}/info.json"
    try:
        with urllib.request.urlopen(u,timeout=30) as r:d=json.load(r)
        steps=d.get("score_steps") or []
        return slug,{"status":"ok","task_id":d.get("task_id"),"difficulty":d.get("difficulty_en"),
                     "n_steps":len(steps),"scores":[s.get("score") for s in steps],
                     "n_episodes":len(d.get("episodes") or []),
                     "gen_keys":list((d.get("generalization") or {}).keys())}
    except Exception as e: return slug,{"status":"err","error":str(e)}
# load local semantic map if exists just for slug list, else derive from earlier map is not acceptable; fetch challenges via local map? use u43_task_semantic_map already generated
m=json.load(open("u43_task_semantic_map.json"))
tasks=m["tasks"]
out={"date":"2026-12-16","source":["huggingface.co/api/datasets","unibot.unitree.com/tasks_v2/<slug>/info.json"],
     "license":{},"tasks":{}}
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
    out["license"]=dict(ex.map(get_meta,names))
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
    out["tasks"]=dict(ex.map(get_task,tasks))
out["license_summary"]={"ok":sum(v["status"]=="ok" for v in out["license"].values()),
 "apache":sum(v.get("license")=="apache-2.0" for v in out["license"].values()),
 "not_gated":sum(v.get("gated")==False for v in out["license"].values())}
out["task_summary"]={"ok":sum(v["status"]=="ok" for v in out["tasks"].values()),
 "total_steps":sum(v.get("n_steps",0) for v in out["tasks"].values()),
 "score_hist":{str(s):sum(v.get("scores",[]).count(s) for v in out["tasks"].values()) for s in [20,25,30,40,50]},
 "episode_rows":sum(v.get("n_episodes",0) for v in out["tasks"].values())}
# leaderboard/runs text
for name,url in [("leaderboard","https://unibot.unitree.com/leaderboard.html"),("runs","https://unibot.unitree.com/runs.html")]:
    try:
        with urllib.request.urlopen(url,timeout=30) as r: t=r.read().decode("utf-8","ignore")
        out[name]={"coming_soon":"Coming Soon" in t or "即将发布" in t,"length":len(t)}
    except Exception as e: out[name]={"error":str(e)}
json.dump(out,open("u43_license_and_tasks_probe_results.json","w"),ensure_ascii=False,indent=1)
print(json.dumps({k:v for k,v in out.items() if k not in ("license","tasks")},ensure_ascii=False,indent=1))
