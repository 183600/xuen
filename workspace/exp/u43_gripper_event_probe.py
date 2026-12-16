import json, urllib.request, time
DS="https://datasets-server.huggingface.co/rows"
def fetch(ds,off,length=100):
    u=f"{DS}?dataset=unitreerobotics%2F{ds}&config=default&split=train&offset={off}&length={length}"
    for _ in range(3):
        try:
            with urllib.request.urlopen(u,timeout=30) as r: return json.load(r)["rows"]
        except Exception: time.sleep(2)
    return []
def window(ds,n=1200):
    out=[]; off=0
    while off<n:
        rows=fetch(ds,off,100)
        if not rows: break
        out += [r["row"] for r in rows]; off+=len(rows)
        if len(rows)<100: break
    return out
def trans(sig, lo=1.0, hi=3.5):
    # state values open ~4.5, closed ~0; hysteresis
    state=0 if sig[0]>2 else 1
    last=state; ev=[]
    for i,v in enumerate(sig):
        if last==0 and v<lo: last=1; ev.append(("close",i))
        elif last==1 and v>hi: last=0; ev.append(("open",i))
    return ev
tasks=[("G1_Dex1_ZipUp",["straighten pouch","zip up pouch"]),
       ("G1_Dex1_HangCup",["grab handle","hang on rack"]),
       ("G1_Dex1_PlugCharger",["grab power strip","grab plug","plug it in"]),
       ("G1_Dex1_FoldTowel",["straighten","fold top-bottom","fold left","fold right","fold and set aside"])]
out={}
for ds,steps in tasks:
    rows=window(ds,1300)
    eps={}
    for r in rows: eps.setdefault(int(r["episode_index"]),[]).append(r)
    summary={}
    for e,v in list(eps.items())[:4]:
        if len(v)<50: continue
        lg=[x["observation.state.left_gripper"] for x in v]
        rg=[x["observation.state.right_gripper"] for x in v]
        el=trans(lg); er=trans(rg)
        summary[str(e)]={"n":len(v),"left_events":len(el),"right_events":len(er),
                         "left_closes":sum(1 for t,_ in el if t=="close"),
                         "right_closes":sum(1 for t,_ in er if t=="close")}
    out[ds]={"score_steps":len(steps),"episodes":summary}
    print(ds,"steps",len(steps),summary)
json.dump(out,open("u43_gripper_event_probe_results.json","w"),indent=1)
