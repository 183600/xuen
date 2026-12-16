import json, glob, os, collections
import numpy as np

BASE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(BASE, 'duo_rows_cache')
TASKS = ['PlugCharger','ZipUp','Unlock','FoldTowel','DisconnectEthernet','PlugInEthernet','ArrangePlates','FruitCollection']
SLUG = {'PlugCharger':'plug_charger','ZipUp':'zip_up','Unlock':'unlock','FoldTowel':'fold_towel',
        'DisconnectEthernet':'disconnect_ethernet','PlugInEthernet':'plug_in_ethernet',
        'ArrangePlates':'clear_plates','FruitCollection':'fruit_basket_collection'}

def load_task(task):
    files = sorted(glob.glob(f'{CACHE}/{task}_*.json'), key=lambda p:int(p.rsplit('_',1)[1].split('.')[0]))
    rows=[]
    for f in files:
        for rr in json.load(open(f))['rows']:
            rows.append(rr['row'])
    eps = collections.OrderedDict()
    for r in rows:
        eps.setdefault(r['episode_index'], []).append(r)
    return {k: sorted(v, key=lambda r: r['frame_index']) for k,v in eps.items()}

# state = [aL, aR, pLx,pLy,pLz, pRx,pRy,pRz]  (8)
def state_vec(r):
    return [r['observation.state.left_gripper'], r['observation.state.right_gripper']] + \
           list(r['observation.state.left_ee_pose_gripper_base'][:3]) + \
           list(r['observation.state.right_ee_pose_gripper_base'][:3])

def act_vec(r):
    u = r['action.gripper_controls']
    return list(u) + list(r['action.left_arm']) + list(r['action.right_arm'])

def build(seq):
    S = np.array([state_vec(r) for r in seq], dtype=float)
    U = np.array([act_vec(r) for r in seq], dtype=float)
    X = np.hstack([S[:-1], U[:-1]])
    Y = S[1:] - S[:-1]
    return X, Y, S, U

def ridge_fit(X, Y, lam=10.0):
    mu = X.mean(0); sd = X.std(0); sd[sd<1e-6]=1.0
    Z = np.hstack([(X-mu)/sd, np.ones((len(X),1))])
    A = Z.T @ Z + lam*np.eye(Z.shape[1]); A[-1,-1]-=lam
    w = np.linalg.solve(A, Z.T @ Y)
    return mu, sd, w

def ridge_pred(X, mu, sd, w):
    return np.hstack([(X-mu)/sd, np.ones((len(X),1))]) @ w

def auc(scores, labels):
    s=np.asarray(scores,float); y=np.asarray(labels,bool)
    pos=s[y]; neg=s[~y]
    if len(pos)==0 or len(neg)==0: return float('nan')
    allv=np.concatenate([pos,neg]); order=allv.argsort()
    ranks=np.empty_like(order,dtype=float); ranks[order]=np.arange(1,len(allv)+1)
    return float((ranks[:len(pos)].sum()-len(pos)*(len(pos)+1)/2)/(len(pos)*len(neg)))

def svec(Z):
    return np.sqrt((Z**2).mean(1))

results={'probe':'u42_gripwm_probe','date':'2026-12-16',
         'data':'exp/duo_rows_cache first 3000 rows/task (HF unitreerobotics datasets, 30 fps)',
         'state_dims':['aL','aR','pLx','pLy','pLz','pRx','pRy','pRz'],
         'note':'one-step ridge world model; synthetic target perturbations; not benchmark evidence'}

# check tasks_v2 score step count
try:
    tv=json.load(open(os.path.join(BASE,'tasks_v2_all.json')))
except Exception:
    tv={}
def n_steps(slug):
    v=tv.get(slug)
    if not v: return None
    sp=v.get('scoring_points_en','') or ''
    return sp.count('\n')+1 if sp else None

task_res={}; packs={}
for task in TASKS:
    eps=load_task(task); order=sorted(eps)
    test_id=max(order, key=lambda k: len(eps[k]))
    tr_ids=[k for k in order if k!=test_id]
    Xs=[];Ys=[]
    for k in tr_ids:
        X,Y,S,U=build(eps[k])
        if len(X)>=20: Xs.append(X); Ys.append(Y)
    Xtr=np.vstack(Xs); Ytr=np.vstack(Ys)
    mu,sd,w=ridge_fit(Xtr,Ytr,10.0)
    rtr=Ytr-ridge_pred(Xtr,mu,sd,w); sig=rtr.std(0); sig[sig<1e-6]=1.0
    Xte,Yte,Ste,Ute=build(eps[test_id])
    rte=Yte-ridge_pred(Xte,mu,sd,w); zte=rte/sig
    sc_norm=svec(zte)
    thr5=np.quantile(sc_norm,0.95)
    mu_y=Ytr.mean(0)
    ss_tot=((Yte-mu_y)**2).sum()
    r2_agg=1-(rte**2).sum()/max(ss_tot,1e-9)
    # per-dim aperture R2
    ss_ap=((Yte[:,:2]-mu_y[:2])**2).sum(0)
    r2_ap=1-(rte[:,:2]**2).sum(0)/np.where(ss_ap<1e-9,1.0,ss_ap)
    N=len(Yte)
    # masks
    aL=Ste[:-1,0]; aR=Ste[:-1,1]; uL=Ute[:-1,0]; uR=Ute[:-1,2]
    graspL=(aL<1.5)&(uL<5); graspR=(aR<1.5)&(uR<5)
    gmask=graspL|graspR
    # --- slip: aperture +delta on grasped arm, sweep delta
    slip_sweep=[]
    for delta in [0.05,0.1,0.2,0.3,0.5,0.8]:
        Yp=Yte.copy()
        if gmask.any():
            Yp[graspL,0]+=delta; Yp[graspR,1]+=delta
        rp=Yp-ridge_pred(Xte,mu,sd,w); sc=svec(rp/sig)
        lab=np.zeros(N,bool)
        if gmask.any(): lab[gmask]=True
        thr=np.quantile(sc[~lab],0.95) if (~lab).any() else thr5
        slip_sweep.append({'delta':delta,'auc':auc(sc,lab) if lab.any() else None,
                           'tpr_at_fpr5':float((sc[lab]>thr).mean()) if lab.any() else None})
    # --- external pull: EE pos perturbation on held arm
    pull_sweep=[]
    arm_dim=np.where(graspL,2,np.where(graspR,5,-1))  # pick x dim of closed arm
    for delta in [0.002,0.005,0.01,0.02,0.05]:
        Yp=Yte.copy()
        m=(arm_dim>=0)
        if m.any(): Yp[m,arm_dim[m]]+=delta
        rp=Yp-ridge_pred(Xte,mu,sd,w); sc=svec(rp/sig)
        lab=np.zeros(N,bool)
        if m.any(): lab[m]=True
        thr=np.quantile(sc[~lab],0.95) if (~lab).any() else thr5
        pull_sweep.append({'delta_m':delta,'auc':auc(sc,lab) if m.any() else None,
                           'tpr_at_fpr5':float((sc[lab]>thr).mean()) if m.any() else None})
    # --- missed grasp: force aperture next -> 0 during closing (u close, aperture 0.3..4)
    closeL=(uL<5)&(aL>0.3)&(aL<4.0); closeR=(uR<5)&(aR>0.3)&(aR<4.0)
    mmask=(closeL|closeR)
    midx=np.where(mmask)[0]
    if len(midx)>400: midx=midx[:400]
    lab=np.zeros(N,bool); lab[midx]=True
    Yp=Yte.copy()
    for i in midx:
        if closeL[i]: Yp[i,0]=-Ste[i,0]
        elif closeR[i]: Yp[i,1]=-Ste[i,1]
    rp=Yp-ridge_pred(Xte,mu,sd,w); sc=svec(rp/sig)
    thr=np.quantile(sc[~lab],0.95) if (~lab).any() else thr5
    miss_auc=auc(sc,lab) if lab.any() else None
    miss_tpr=float((sc[lab]>thr).mean()) if lab.any() else None
    # grasp event count in test episode (transitions open->closed)
    def events(a,thr_open=3.5,thr_closed=2.0):
        c=0; state='open'
        for x in a:
            if state=='open' and x<thr_closed: c+=1; state='closed'
            elif state=='closed' and x>thr_open: state='open'
        return c
    evL=events(Ste[:,0]); evR=events(Ste[:,1])
    task_res[task]={
        'n_train_frames':int(len(Xtr)),'n_test_frames':int(N),'test_episode':int(test_id),
        'episodes':len(order),'score_steps':n_steps(SLUG[task]),
        'r2_agg':float(r2_agg),'r2_aperture':[float(r2_ap[0]),float(r2_ap[1])],
        'r2_pos_mean':float(1-(rte[:,2:]**2).sum()/max(((Yte[:,2:]-mu_y[2:])**2).sum(),1e-9)),
        'resid_std_aperture':[float(sig[0]),float(sig[1])],
        'resid_std_pos_m':float(np.mean(sig[2:])),
        'resid_p95_norm':float(thr5),
        'grasp_frame_frac':float(gmask.mean()),
        'grasp_events_test':[evL,evR],
        'slip_sweep':slip_sweep,
        'pull_sweep':pull_sweep,
        'missed_grasp':{'auc':miss_auc,'tpr_at_fpr5':miss_tpr,'n_anom':int(lab.sum())}
    }
    packs[task]={'Xs':(Xtr,Ytr),'Xte':Xte,'Yte':Yte,'Ste':Ste,'Ute':Ute,'test_id':test_id,'order':order,'eps':eps}

results['tasks']=task_res

# leave-one-task-out pooled model
loto={}
for task in TASKS:
    Xs=[];Ys=[]
    for other in TASKS:
        if other==task: continue
        X,Y=packs[other]['Xs']
        Xs.append(X); Ys.append(Y)
    Xtr=np.vstack(Xs);Ytr=np.vstack(Ys)
    mu,sd,w=ridge_fit(Xtr,Ytr,10.0)
    rtr=Ytr-ridge_pred(Xtr,mu,sd,w); sig=rtr.std(0); sig[sig<1e-6]=1.0
    Xte=packs[task]['Xte']; Yte=packs[task]['Yte']
    sc=svec((Yte-ridge_pred(Xte,mu,sd,w))/sig)
    own_p95=task_res[task]['resid_p95_norm']
    loto[task]={'loto_p95':float(np.quantile(sc,0.95)),'own_p95':own_p95,
                'inflation':float(np.quantile(sc,0.95)/own_p95)}
results['leave_one_task_out']=loto

def min_detect(sweep,key):
    for r in sweep:
        if r.get('tpr_at_fpr5') is not None and r['tpr_at_fpr5']>=0.8 and r.get('auc',0)>=0.8:
            return r[key]
    return None
summary={
 'mean_r2_agg':float(np.mean([d['r2_agg'] for d in task_res.values()])),
 'median_r2_agg':float(np.median([d['r2_agg'] for d in task_res.values()])),
 'mean_r2_aperture':float(np.mean([np.mean(d['r2_aperture']) for d in task_res.values()])),
 'mean_r2_pos':float(np.mean([d['r2_pos_mean'] for d in task_res.values()])),
 'grasp_frame_frac_mean':float(np.mean([d['grasp_frame_frac'] for d in task_res.values()])),
 'slip_auc_at_0.3':float(np.mean([r['auc'] for t in task_res.values() for r in t['slip_sweep'] if r['delta']==0.3])),
 'pull_auc_at_0.01m':float(np.mean([r['auc'] for t in task_res.values() for r in t['pull_sweep'] if r['delta_m']==0.01])),
 'pull_auc_at_0.005m':float(np.mean([r['auc'] for t in task_res.values() for r in t['pull_sweep'] if r['delta_m']==0.005])),
 'missed_grasp_auc_mean':float(np.mean([d['missed_grasp']['auc'] for d in task_res.values() if d['missed_grasp']['auc'] is not None])),
 'missed_grasp_tpr5_mean':float(np.mean([d['missed_grasp']['tpr_at_fpr5'] for d in task_res.values() if d['missed_grasp']['tpr_at_fpr5'] is not None])),
 'min_slip_delta_median':float(np.median([min_detect([r for r in d['slip_sweep'] if r['auc'] is not None],'delta') or 999 for d in task_res.values()])),
 'min_pull_delta_m_median':float(np.median([min_detect([r for r in d['pull_sweep'] if r['auc'] is not None],'delta_m') or 999 for d in task_res.values()])),
 'loto_inflation_median':float(np.median([v['inflation'] for v in loto.values()])),
 'resid_std_pos_m_median':float(np.median([d['resid_std_pos_m'] for d in task_res.values()])),
 'resid_std_aperture_median':float(np.median([np.mean(d['resid_std_aperture']) for d in task_res.values()])),
}
results['summary']=summary
json.dump(results, open(os.path.join(BASE,'u42_gripwm_probe_results.json'),'w'), ensure_ascii=False, indent=2)
print(json.dumps(summary, ensure_ascii=False, indent=2))
for t,d in task_res.items():
    print(t, 'R2', round(d['r2_agg'],3), 'R2ap', round(float(np.mean(d['r2_aperture'])),3),
          'R2pos', round(d['r2_pos_mean'],3),
          'slip@0.3', [round(r['auc'],3) for r in d['slip_sweep'] if r['delta']==0.3][0],
          'pull@0.01', [round(r['auc'],3) for r in d['pull_sweep'] if r['delta_m']==0.01][0],
          'miss', round(d['missed_grasp']['auc'],3) if d['missed_grasp']['auc'] else None,
          'score_steps', d['score_steps'], 'events', d['grasp_events_test'])
