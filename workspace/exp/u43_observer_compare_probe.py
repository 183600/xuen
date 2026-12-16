#!/usr/bin/env python3
"""U43 AdaResid-2: one-pass comparison of next-state predictors.
baselines: persistence s_t, raw action a_t, AR(1) residual observer.
"""
import json, urllib.request, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np
DS="https://datasets-server.huggingface.co/rows"
TASKS=["HangCup","PlugCharger","ZipUp","FoldTowel","RemovePinnedNote","OrganizeTools"]
OFFSETS=[0,500,1200]
CH=["left_arm","right_arm","left_ee_pose_gripper_base","right_ee_pose_gripper_base"]
def fetch(t,o,length=100,tries=4):
    u=f"{DS}?dataset=unitreerobotics%2FG1_Dex1_{t}&config=default&split=train&offset={o}&length={length}"
    for _ in range(tries):
        try:
            with urllib.request.urlopen(u,timeout=40) as r: return t,o,[x["row"] for x in json.load(r)["rows"]]
        except Exception: time.sleep(8)
    return t,o,[]
def segs(rows):
    cur=[];last=None
    for r in rows:
        k=int(r["episode_index"]);fi=int(r["frame_index"])
        if last is not None and (k!=last[0] or fi!=last[1]+1):
            if len(cur)>=4: yield cur
            cur=[]
        cur.append(r);last=(k,fi)
    if len(cur)>=4: yield cur
with ThreadPoolExecutor(max_workers=1) as ex:
    got=list(ex.map(lambda t:[fetch(t,o) for o in OFFSETS],TASKS))
st={t:list(segs(sum((rr for _,_,rr in lst),[]))) for t,lst in zip(TASKS,got)}
res={"probe":"U43 AdaResid-2 next-state predictor comparison","date":"2026-12-16","source":DS,
     "tasks":TASKS,"offsets":OFFSETS,"channels":{}}
for ch in CH:
    store=[];num=den=0.0
    for t,ss in st.items():
        for s in ss:
            S=np.array([np.atleast_1d(r[f"observation.state.{ch}"]) for r in s],float)
            A=np.array([np.atleast_1d(r[f"action.{ch}"]) for r in s],float)
            if S.shape!=A.shape or S.shape[0]<5: continue
            r=A[:-1]-S[1:]
            store.append((S,A,r));num+=float((r[1:]*r[:-1]).sum());den+=float((r[:-1]**2).sum())
    rho=num/den if den else 0.0
    ep=[];ea=[];eo=[];r_all=[];e_all=[]
    for S,A,r in store:
        r_all.append(r.ravel())
        e=r[1:]-rho*r[:-1]; e_all.append(e.ravel())
        ep.append(np.abs(S[1:]-S[:-1]).ravel())
        ea.append(np.abs(S[1:]-A[:-1]).ravel())
        eo.append(np.abs(e).ravel())
    P=np.concatenate(ep);Ae=np.concatenate(ea);O=np.concatenate(eo);R=np.concatenate(r_all);E=np.concatenate(e_all)
    # residual autocorr lags
    def ac(lag):
        a=[];b=[]
        for S,A,r in store:
            if r.shape[0]>lag: a.append(r[lag:].ravel());b.append(r[:-lag].ravel())
        if not a: return None
        x=np.concatenate(a);y=np.concatenate(b)
        return float(np.corrcoef(x,y)[0,1])
    bias=[]
    for S,A,r in store:
        bias.append(r.mean(axis=0))
    B=np.concatenate([b.ravel() for b in bias])
    res["channels"][ch]={
      "n_segments":len(store),"n_samples":int(R.size),"rho_ar1":round(rho,5),
      "mean_abs_persistence":round(float(P.mean()),6),
      "mean_abs_action_as_state":round(float(Ae.mean()),6),
      "mean_abs_observer":round(float(O.mean()),6),
      "observer_vs_persistence":round(float(P.mean()/O.mean()),3),
      "observer_vs_action":round(float(Ae.mean()/O.mean()),3),
      "residual_autocorr_lag":{str(l):(round(ac(l),4) if ac(l) is not None else None) for l in (1,2,4,8,16)},
      "bias_norm_over_resid_std":round(float(np.linalg.norm(B)/ (np.sqrt(np.var(R))+1e-12)),4),
    }
json.dump(res,open("u43_observer_compare_probe_results.json","w"),indent=1,ensure_ascii=False)
print(json.dumps(res,indent=1,ensure_ascii=False))
