import json, urllib.request, time, sys
DS="https://datasets-server.huggingface.co/rows"
def fetch_rows(dsname, offset, length=100):
    u=f"{DS}?dataset=unitreerobotics%2F{dsname}&config=default&split=train&offset={offset}&length={length}"
    for attempt in range(3):
        try:
            with urllib.request.urlopen(u, timeout=30) as r:
                return json.load(r)["rows"]
        except Exception as e:
            time.sleep(1.5)
    raise RuntimeError(f"fail {dsname} {offset}")
def get_window(dsname, n=1000):
    out=[]; off=0
    while off<n:
        rows=fetch_rows(dsname, off, 100)
        if not rows: break
        for rr in rows: out.append(rr["row"])
        off+=len(rows)
        if len(rows)<100: break
    return out
def events(row):
    # state gripper values appear continuous 0..10? derive close/open transitions by threshold 5
    lg=row["observation.state.left_gripper"]; rg=row["observation.state.right_gripper"]
    return lg, rg
tasks=[("G1_Dex1_HangCup",2),("G1_Dex1_PlugCharger",3),("G1_Dex1_ToolboxStorage",4),("G1_Dex1_FoldTowel",5)]
out={}
for ds,k in tasks:
    rows=get_window(ds, 1000)
    eps={}
    for r in rows:
        e=int(r["episode_index"]); eps.setdefault(e,[]).append(r)
    print(ds, "rows",len(rows),"episodes",{e:len(v) for e,v in eps.items()})
    for e,v in eps.items():
        lg=[x["observation.state.left_gripper"] for x in v]
        rg=[x["observation.state.right_gripper"] for x in v]
        print(" ep",e,"lg range",round(min(lg),2),round(max(lg),2),"rg",round(min(rg),2),round(max(rg),2))
    out[ds]={"n_rows":len(rows),"episodes":{str(e):len(v) for e,v in eps.items()}}
json.dump(out,open("u43_alignment_feasibility_probe_results.json","w"),indent=1)
