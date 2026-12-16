import numpy as np, glob, os, json
rng=np.random.default_rng(20261216)
tasks={}
for f in sorted(glob.glob('exp/unibot_states/*.npz')):
    task=os.path.basename(f)[9:-4]  # strip G1_Dex1_
    z=np.load(f,allow_pickle=True)
    d=z['random'].item()
    lb=d['observation.state.lower_body']
    torso=d['observation.state.state_torso']
    waist=d['observation.state.waist_state_joint']
    l=d['observation.state.left_ee_pose_gripper_base']; r=d['observation.state.right_ee_pose_gripper_base']
    arm=np.concatenate([d['observation.state.left_arm'],d['observation.state.right_arm']],axis=1)
    grip=np.concatenate([d['observation.state.left_gripper'][:,None],d['observation.state.right_gripper'][:,None]],axis=1)
    rpy=torso[:,3:6]
    # permutation check: torso rpy vs [waist_roll, waist_pitch, waist_yaw] = [w1,w2,w0]
    perm_pred=waist[:,[1,2,0]]
    err_perm=float(np.max(np.abs(rpy-perm_pred)))
    # moment proxies
    lx,ly=l[:,0],l[:,1]; rx,ry=r[:,0],r[:,1]
    Sx=lx+rx; Sy=ly+ry
    reachL=np.sqrt(lx*lx+ly*ly); reachR=np.sqrt(rx*rx+ry*ry)
    maxreach=np.maximum(reachL,reachR)
    def corr(a,b):
        if np.std(a)<1e-12 or np.std(b)<1e-12: return 0.0
        return float(np.corrcoef(a,b)[0,1])
    # envelope calibrations (episode split)
    X_lb=lb
    eps=d['episode_index']; u=np.unique(eps)
    # episode-centered lower body
    Xc=np.zeros_like(lb)
    for e in u:
        m=eps==e; Xc[m]=lb[m]-np.median(lb[m],axis=0)
    def env_probe(X, perturb_cols=None, pert=1.0):
        uu=u.copy(); rng.shuffle(uu); cut=max(1,int(.8*len(uu)))
        tr=np.isin(eps,uu[:cut]); te=~tr
        mu=X[tr].mean(0); sd=X[tr].std(0)+1e-6; Z=(X-mu)/sd
        cov=np.cov(Z[tr],rowvar=False)+1e-2*np.eye(Z.shape[1]); inv=np.linalg.inv(cov)
        sc=lambda A: np.sqrt(np.einsum('ij,jk,ik->i',A,inv,A))
        st=sc(Z[tr]); se=sc(Z[te]); thr=np.quantile(st,.95)
        fpr=float((se>thr).mean())
        if perturb_cols is not None:
            Zp=Z[te].copy(); Zp[:,perturb_cols]+=pert
            tpr=float((sc(Zp)>thr).mean())
        else: tpr=None
        return fpr,tpr
    fpr_global,tpr_global=env_probe(Xc, slice(0,15),1.0)
    tasks[task]={
      'n_rows':int(len(lb)),'n_episodes':int(len(u)),
      'torso_perm_waist_maxabs_rad':err_perm,
      'roll_range':float(np.ptp(rpy[:,0])),'pitch_range':float(np.ptp(rpy[:,1])),'yaw_range':float(np.ptp(rpy[:,2])),
      'waist_range':float(np.max(np.ptp(waist,axis=0))),
      'leg_range':float(np.ptp(lb[:,:12],axis=0).max()),
      'reach_mean_m':float(maxreach.mean()),'reach_max_m':float(maxreach.max()),
      'corr_roll_Sy':corr(rpy[:,0],Sy),'corr_pitch_Sx':corr(rpy[:,1],Sx),
      'corr_yaw_Sy':corr(rpy[:,2],Sy),
      'env_centered_fpr_at_95':fpr_global,'env_centered_tpr_waist1sd':tpr_global,
    }
def med(vals): return float(np.median(vals))
summary={
 'n_tasks':len(tasks),
 'total_rows':sum(v['n_rows'] for v in tasks.values()),
 'median_torso_perm_waist_maxabs_rad':med([v['torso_perm_waist_maxabs_rad'] for v in tasks.values()]),
 'median_roll_range_rad':med([v['roll_range'] for v in tasks.values()]),
 'median_pitch_range_rad':med([v['pitch_range'] for v in tasks.values()]),
 'median_yaw_range_rad':med([v['yaw_range'] for v in tasks.values()]),
 'median_waist_range_rad':med([v['waist_range'] for v in tasks.values()]),
 'median_leg_range_rad':med([v['leg_range'] for v in tasks.values()]),
 'median_reach_mean_m':med([v['reach_mean_m'] for v in tasks.values()]),
 'median_reach_max_m':med([v['reach_max_m'] for v in tasks.values()]),
 'median_abs_corr_roll_Sy':med([abs(v['corr_roll_Sy']) for v in tasks.values()]),
 'median_abs_corr_pitch_Sx':med([abs(v['corr_pitch_Sx']) for v in tasks.values()]),
 'median_abs_corr_yaw_Sy':med([abs(v['corr_yaw_Sy']) for v in tasks.values()]),
 'median_env_centered_fpr_at_95':med([v['env_centered_fpr_at_95'] for v in tasks.values()]),
 'median_env_centered_tpr_waist1sd':med([v['env_centered_tpr_waist1sd'] for v in tasks.values()]),
 'payload_bytes':{
   'full_4cam_native':4*480*640*3,
   '4cam_240x320':4*240*320*3,
   '2cam_240x320':2*240*320*3,
   'state_keys_1frame':(15+7+7+6+6+1+1)*4,
   'state_keys_3frame':(15+7+7+6+6+1+1)*4*3,
 },
}
out={'probe':'U44 E-P4 balance/lightweight grounding probe','date':'2026-12-16','source':'workspace exp/unibot_states/*.npz (10 tasks, 30Hz, v3.0)','summary':summary,'per_task':tasks}
open('exp/u44_balance_lite_probe_results.json','w').write(json.dumps(out,indent=1))
print(json.dumps(summary,indent=1))
