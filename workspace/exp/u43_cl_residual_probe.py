import json, urllib.request, time, numpy as np
DS="https://datasets-server.huggingface.co/rows"
TASKS=["HangCup","PlugCharger","FoldTowel","RemovePinnedNote","OrganizeTools","ZipUp"]
OFFSETS=[0,500,1200,2000]
KEYS=["left_arm","right_arm","left_ee_pose_gripper_base","right_ee_pose_gripper_base","left_gripper","right_gripper"]
def fetch(ds,off,length=100):
    u=f"{DS}?dataset=unitreerobotics%2FG1_Dex1_{ds}&config=default&split=train&offset={off}&length={length}"
    for k in range(3):
        try:
            with urllib.request.urlopen(u,timeout=30) as r: return [x["row"] for x in json.load(r)["rows"]]
        except Exception as e:
            time.sleep(2)
    return []
allrows=[]
for t in TASKS:
    for off in OFFSETS:
        rows=fetch(t,off)
        for r in rows: r["_task"]=t
        allrows+=rows
        print(t,off,len(rows),flush=True)
# group contiguous within task+episode
def segs(rows):
    cur=[]; last=None
    for r in rows:
        key=(r["_task"],int(r["episode_index"]))
        if last is not None and (key!=last or int(r["frame_index"])!=last_fi+1):
            if len(cur)>=3: yield cur
            cur=[]
        cur.append(r); last=key; last_fi=int(r["frame_index"])
    if len(cur)>=3: yield cur
def arr(seg,key,prefix):
    return np.array([r[f"{prefix}.{key}"] if key in ("left_gripper","right_gripper") else r[f"{prefix}.{key}"] for r in seg],float)
res={}
segments=list(segs(allrows))
print("segments",len(segments))
for key in KEYS:
    rs=[]; motions=[]; pairs=[]
    for seg in segments:
        s=np.array([np.atleast_1d(r[f"observation.state.{key}"]) for r in seg],float)
        a=np.array([np.atleast_1d(r[f"action.{key}"]) for r in seg],float)
        # command at t vs achieved state at t+1
        r=a[:-1]-s[1:]
        # effective command magnitude relative to actual motion
        m=s[1:]-s[:-1]
        rs.append(r); motions.append(m)
        pairs.append((r[:-1],r[1:]))
    R=np.concatenate(rs); M=np.concatenate(motions)
    # pooled lag-1 corr over dims / samples
    x=np.concatenate([p[0] for p in pairs]); y=np.concatenate([p[1] for p in pairs])
    # flatten dims and compute overall corr
    def corr(a,b):
        a=a.flatten(); b=b.flatten()
        if a.size<2: return 0.0
        return float(np.corrcoef(a,b)[0,1])
    # per segment bias share (mean vector) / residual energy
    bias_energy=[]; res_energy=[]
    for r in rs:
        bias_energy.append((r.mean(axis=0)**2).sum())
        res_energy.append((r**2).sum(axis=0).mean())
    horizon={}
    for h in [1,2,4,8,16]:
        hh=[]; mm=[]
        for seg in segments:
            if len(seg)<=h: continue
            s=np.array([np.atleast_1d(r[f"observation.state.{key}"]) for r in seg],float)
            a=np.array([np.atleast_1d(r[f"action.{key}"]) for r in seg],float)
            hh.append(a[:-h]-s[h:])
            mm.append(s[h:]-s[:-h])
        H=np.concatenate(hh); Mh=np.concatenate(mm)
        horizon[str(h)]={"n":int(H.shape[0]),"mean_abs_residual":float(np.abs(H).mean()),
                         "mean_abs_motion":float(np.abs(Mh).mean()),
                         "ratio":float(np.abs(H).mean()/(np.abs(Mh).mean()+1e-9))}
    res[key]={
        "n_segments":len(segments),
        "horizon_residual":horizon,
        "n_pairs":int(R.shape[0]),
        "mse_residual":float((R**2).mean()),
        "mean_abs_residual":float(np.abs(R).mean()),
        "mean_abs_motion":float(np.abs(M).mean()),
        "residual_to_motion_ratio":float(np.abs(R).mean()/(np.abs(M).mean()+1e-9)),
        "lag1_autocorr":corr(x,y),
        "bias_fraction":float(np.sum(bias_energy)/(np.sum(res_energy)+1e-9)),
        "residual_std_overall":float(R.std()),
    }
out={"probe":"U43 E-P4 closed-loop residual persistence on dataset transitions",
     "date":"2026-12-16",
     "source":"datasets-server.huggingface.co/rows first windows of 6 tasks",
     "tasks":TASKS,"offsets":OFFSETS,"n_rows":len(allrows),"n_segments":len(segments),
     "definition":"r_t = action_t - observation.state_{t+1}; motion = state_{t+1}-state_t; lag1_autocorr pooled over contiguous within-episode pairs",
     "results":res}
json.dump(out,open("u43_cl_residual_probe_results.json","w"),ensure_ascii=False,indent=1)
print(json.dumps({k:out["results"][k] for k in KEYS},ensure_ascii=False,indent=1))
