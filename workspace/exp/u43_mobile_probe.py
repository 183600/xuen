#!/usr/bin/env python3
"""U43 mobile-base / pivot channel probe on the 32 G1_Dex1 datasets."""
import json, urllib.request, statistics
from concurrent.futures import ThreadPoolExecutor

DS = "https://datasets-server.huggingface.co"
TASKS = ["HangCup","ArrangePlates","ArrangeTestTubes","ZipUp","ColorArrangement","Unlock",
"DisconnectEthernet","ConveyorSorting","FruitCollection","FoldTowel","OrganizeBookshelf",
"FruitSorting","SpellRobot","OrganizePencilCase","OrganizeStationery","StackBowls","StoreCups",
"OrganizeTools","PackDoll","PackBag","PackPhone","StoreEarphones","StorePaddle",
"PaperCupStacking","PickOutBatteries","ToolboxStorage","PlugCharger","SyringeWaterTransfer",
"PlugInEthernet","PlacePhotoFrame","RemovePinnedNote","PourOutMedicine"]
KEYS = ["action.pivot","action.base_command","action.waist_action_joint",
        "observation.state.state_torso","observation.state.lower_body","action.left_leg","action.right_leg"]

def get(url, tries=3):
    last=None
    for _ in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=45) as r:
                return json.loads(r.read().decode())
        except Exception as e:
            last=e
    return {"error": repr(last)}

def rows(task):
    out=[]
    for q in [f"{DS}/first-rows?dataset=unitreerobotics%2FG1_Dex1_{task}&config=default&split=train"] + [
        f"{DS}/rows?dataset=unitreerobotics%2FG1_Dex1_{task}&config=default&split=train&offset={off}&length=20"
        for off in (300, 800)]:
        d=get(q)
        if "rows" in d:
            out.extend(r["row"] for r in d["rows"])
    return task, out

def stats(xs):
    if not xs: return None
    return {"min": min(xs), "max": max(xs), "mean": sum(xs)/len(xs),
            "max_abs": max(abs(x) for x in xs)}

def corr(a,b):
    n=len(a)
    if n<3: return None
    ma=sum(a)/n; mb=sum(b)/n
    va=sum((x-ma)**2 for x in a); vb=sum((x-mb)**2 for x in b)
    if va<=0 or vb<=0: return None
    return sum((x-ma)*(y-mb) for x,y in zip(a,b))/(va*vb)**0.5

res={"date":"2026-12-16","source":DS,"tasks":TASKS,"per_task":{}}
def work(task):
    return rows(task)

with ThreadPoolExecutor(max_workers=8) as ex:
    got=list(ex.map(work, TASKS))

for task, rs in got:
    rows_ok=[r for r in rs if all(k in r for k in KEYS)]
    if not rows_ok:
        res["per_task"][task]={"n_rows":len(rows_ok),"error":"missing keys"}
        continue
    p=[r["action.pivot"] for r in rows_ok]
    bc=[r["action.base_command"] for r in rows_ok]
    wj=[r["action.waist_action_joint"] for r in rows_ok]
    st=[r["observation.state.state_torso"] for r in rows_ok]
    lb=[r["observation.state.lower_body"] for r in rows_ok]
    lg=[r["action.left_leg"] for r in rows_ok]
    rg=[r["action.right_leg"] for r in rows_ok]
    n=len(rows_ok)
    base_lin=[max(abs(bc[i][0]),abs(bc[i][1]),abs(bc[i][2])) for i in range(n)]
    p_base_diff=[max(abs(p[i][j]-bc[i][j]) for j in range(3)) for i in range(n)]
    p6_bc3_diff=[abs(p[i][6]-bc[i][3]) for i in range(n)]
    p345={
      "p3":stats([p[i][3] for i in range(n)]),
      "p4":stats([p[i][4] for i in range(n)]),
      "p5":stats([p[i][5] for i in range(n)]),
    }
    torso_rpy={
      "t3":stats([st[i][3] for i in range(n)]),
      "t4":stats([st[i][4] for i in range(n)]),
      "t5":stats([st[i][5] for i in range(n)]),
    }
    waist_stats={f"w{j}":stats([wj[i][j] for i in range(n)]) for j in range(3)}
    # correlations pivot[3],pivot[4] vs waist and torso rpy
    c={}
    for pj in (3,4,5):
        for j in range(3):
            c[f"p{pj}_w{j}"]=corr([p[i][pj] for i in range(n)],[wj[i][j] for i in range(n)])
        for j in range(3,6):
            c[f"p{pj}_t{j}"]=corr([p[i][pj] for i in range(n)],[st[i][j] for i in range(n)])
    leg_motion=max(max(abs(lg[i][j]-lg[0][j]) for j in range(6)) for i in range(n))
    waist_motion=max(max(abs(lb[i][12+j]-lb[0][12+j]) for j in range(3)) for i in range(n))
    res["per_task"][task]={
      "n_rows":n,
      "base_lin_max_abs":max(base_lin),
      "base_lin_gt_1e-3_frac":sum(x>1e-3 for x in base_lin)/n,
      "base_lin_gt_0.01_frac":sum(x>0.01 for x in base_lin)/n,
      "base_height":stats([bc[i][3] for i in range(n)]),
      "pivot_0_3_eq_base_maxdiff":max(p_base_diff),
      "pivot_6_eq_base3_maxdiff":max(p6_bc3_diff),
      "pivot_cols":p345,
      "torso_rpy_cols":torso_rpy,
      "waist_cols":waist_stats,
      "corr":c,
      "leg_motion_max":leg_motion,
      "waist_motion_max":waist_motion,
    }

# aggregate
agg={
  "n_tasks":len(res["per_task"]),
  "tasks_with_base_motion_gt_0.01": [t for t,v in res["per_task"].items() if v.get("base_lin_gt_0.01_frac",0)>0],
  "tasks_with_base_motion_gt_1e-3": [t for t,v in res["per_task"].items() if v.get("base_lin_gt_1e-3_frac",0)>0],
  "base_height_values": sorted(set(round(v["base_height"]["mean"],4) for v in res["per_task"].values() if v.get("base_height"))),
  "max_base_lin_any_task": max((v.get("base_lin_max_abs",0),t) for t,v in res["per_task"].items()),
  "max_leg_motion": max((v.get("leg_motion_max",0),t) for t,v in res["per_task"].items()),
  "max_waist_motion": max((v.get("waist_motion_max",0),t) for t,v in res["per_task"].items()),
  "pivot6_always_base3": max(v.get("pivot_6_eq_base3_maxdiff",9) for v in res["per_task"].values() if v.get("pivot_6_eq_base3_maxdiff") is not None),
  "pivot03_always_base03": max(v.get("pivot_0_3_eq_base_maxdiff",9) for v in res["per_task"].values() if v.get("pivot_0_3_eq_base_maxdiff") is not None),
}
res["aggregate"]=agg
out="/home/runner/work/xuen/xuen/workspace/exp/u43_mobile_probe_results.json"
json.dump(res, open(out,"w"), indent=1)
print(json.dumps(agg, indent=1))
