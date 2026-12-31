import json, numpy as np, os

OUT='/home/runner/work/xuen/xuen/workspace/exp/unibot_round1'
TASKS=['PlugInEthernet','Unlock','ColorArrangement','HangCup','ZipUp','SyringeWaterTransfer']
SIGNALS=[('left_arm','observation.state.left_arm','action.left_arm'),
         ('right_arm','observation.state.right_arm','action.right_arm'),
         ('left_grip','observation.state.left_gripper','action.left_gripper'),
         ('right_grip','observation.state.right_gripper','action.right_gripper')]

def load(task):
    rows=json.load(open(f'{OUT}/rows_{task}.json'))
    eps={}
    for r in rows:
        eps.setdefault(r['episode_index'],[]).append(r)
    return eps

def build(eps, sk, ak, lags=2):
    Xs=[]; ys=[]; raws=[]
    for ei, seq in eps.items():
        seq=sorted(seq, key=lambda r:r['frame_index'])
        s=np.array([r[sk] for r in seq], dtype=float)
        a=np.array([r[ak] for r in seq], dtype=float)
        if s.ndim==1: s=s[:,None]; a=a[:,None]
        for t in range(lags, len(seq)):
            feats=[a[t]]
            for l in range(1,lags+1): feats.append(a[t-l])
            for l in range(1,lags+1): feats.append(s[t-l])
            Xs.append(np.concatenate(feats+[np.ones(1)]))
            ys.append(s[t]); raws.append(np.abs(a[t]-s[t]))
    return np.array(Xs), np.array(ys), np.array(raws)

def ridge(X,y,lam=1e-3):
    return np.linalg.solve(X.T@X + lam*np.eye(X.shape[1]), X.T@y)

def rms(v): return float(np.sqrt(np.mean(np.square(v))))

out={'tasks':TASKS,'signals':{}}
for name,sk,ak in SIGNALS:
    data={t:build(load(t),sk,ak) for t in TASKS}
    sig={'within_task':{}, 'cross_from_PlugInEthernet':{}}
    for t in TASKS:
        X,y,raw=data[t]; n=len(X); cut=int(n*0.6)
        W=ridge(X[:cut],y[:cut]); res=y[cut:]-X[cut:]@W
        sig['within_task'][t]={'n':n,'raw_rms':rms(raw[cut:]),'detrend_rms':rms(res),'ratio':rms(raw[cut:])/max(rms(res),1e-9)}
    Xtr,ytr,_=data['PlugInEthernet']; W=ridge(Xtr,ytr)
    for t in TASKS:
        X,y,raw=data[t]; res=y-X@W
        sig['cross_from_PlugInEthernet'][t]={'raw_rms':rms(raw),'detrend_rms':rms(res),'ratio':rms(raw)/max(rms(res),1e-9)}
    out['signals'][name]=sig
json.dump(out, open(f'{OUT}/residual_transfer_results.json','w'), indent=2)
for name,sig in out['signals'].items():
    print(name, 'within ratios', {t:round(v['ratio'],1) for t,v in sig['within_task'].items()})
    print(name, 'cross ratios ', {t:round(v['ratio'],1) for t,v in sig['cross_from_PlugInEthernet'].items()})
