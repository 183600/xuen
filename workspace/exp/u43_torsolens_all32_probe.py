#!/usr/bin/env python3
import json, urllib.request, math
from concurrent.futures import ThreadPoolExecutor
DS="https://datasets-server.huggingface.co"
TASKS=["HangCup","ArrangePlates","ArrangeTestTubes","ZipUp","ColorArrangement","Unlock",
"DisconnectEthernet","ConveyorSorting","FruitCollection","FoldTowel","OrganizeBookshelf",
"FruitSorting","SpellRobot","OrganizePencilCase","OrganizeStationery","StackBowls","StoreCups",
"OrganizeTools","PackDoll","PackBag","PackPhone","StoreEarphones","StorePaddle",
"PaperCupStacking","PickOutBatteries","ToolboxStorage","PlugCharger","SyringeWaterTransfer",
"PlugInEthernet","PlacePhotoFrame","RemovePinnedNote","PourOutMedicine"]
def get(task):
    for _ in range(3):
        try:
            with urllib.request.urlopen(f"{DS}/first-rows?dataset=unitreerobotics%2FG1_Dex1_{task}&config=default&split=train",timeout=45) as r:
                return task,json.loads(r.read().decode())
        except Exception: pass
    return task,{}
res={"date":"2026-12-16","source":DS,"tasks":TASKS,"per_task":{}}
with ThreadPoolExecutor(max_workers=8) as ex: got=list(ex.map(get,TASKS))
tot=eq=0; maxres=0; tvals=[]
for task,d in got:
    rows=[r["row"] for r in d.get("rows",[])]
    n=len(rows); e=0; mr=0; ts=[]
    for r in rows:
        tot+=1
        try:
            lb=r["observation.state.lower_body"]; wj=r["observation.state.waist_state_joint"]; st=r["observation.state.state_torso"]
        except KeyError: continue
        if all(abs(lb[12+i]-wj[i])<1e-6 for i in range(3)): e+=1; eq+=1
        mr=max(mr, max(abs(st[3+i]-[wj[1],wj[2],wj[0]][i]) for i in range(3)))
        ts.append(st[:3])
    maxres=max(maxres,mr)
    if ts:
        mean=[sum(t[i] for t in ts)/len(ts) for i in range(3)]
        tvals.append(mean)
        res["per_task"][task]={"n_rows":n,"waist_eq_frac":e/n if n else None,"rpy_max_residual":mr,"torso_t_mean":mean}
    else:
        res["per_task"][task]={"n_rows":n}
res["aggregate"]={"n_rows_total":tot,"waist_eq_frac":eq/tot if tot else None,
  "rpy_max_residual_rad":maxres,
  "torso_t_mean_xyz":[sum(t[i] for t in tvals)/len(tvals) for i in range(3)] if tvals else None,
  "torso_t_min_xyz":[min(t[i] for t in tvals) for i in range(3)] if tvals else None,
  "torso_t_max_xyz":[max(t[i] for t in tvals) for i in range(3)] if tvals else None,
  "tasks_ok":sum(1 for v in res["per_task"].values() if v.get("n_rows",0)>0)}
json.dump(res,open('/home/runner/work/xuen/xuen/workspace/exp/u43_torsolens_all32_results.json','w'),indent=1)
print(json.dumps(res["aggregate"],indent=1))
