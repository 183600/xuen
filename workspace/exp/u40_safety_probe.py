import glob, json, os, math
import numpy as np

BASE='/home/runner/work/xuen/xuen/workspace/exp'
LIM = {
 'left_arm':  [(-3.0892,2.6704),(-1.5882,2.2515),(-2.618,2.618),(-1.0472,2.0944),(-1.97222,1.97222),(-1.61443,1.61443),(-1.61443,1.61443)],
 'right_arm': [(-3.0892,2.6704),(-2.2515,1.5882),(-2.618,2.618),(-1.0472,2.0944),(-1.97222,1.97222),(-1.61443,1.61443),(-1.61443,1.61443)],
}
VEL = [37,37,37,37,37,22,22]
# gather rows by task from both caches, unique by task+row_idx
rows_by_task={}
for d in ['duo_rows_cache','r16_rows_cache']:
    for f in sorted(glob.glob(os.path.join(BASE,d,'*.json'))):
        ds=json.load(open(f))
        for rr in ds.get('rows',[]):
            r=rr['row']
            # infer task from features? no task name in row; use filename prefix
            task=os.path.basename(f).rsplit('_',1)[0]
            key=(task, r.get('episode_index'), r.get('frame_index'))
            rows_by_task.setdefault(task,{})[key]=r

print('tasks', len(rows_by_task), {k:len(v) for k,v in sorted(rows_by_task.items())})
all_q=[]; all_marg=[]; all_vel_obs=[]; all_vel_act=[]; all_actjump=[]; all_resid=[]; out_limit=0; total=0
per_task={}
dt_list=[]
for task, mp in sorted(rows_by_task.items()):
    rows=[mp[k] for k in sorted(mp.keys(), key=lambda x:(str(x[1]), int(x[2]) if x[2] is not None else -1))]
    # group by episode_index contiguous frame order
    eps={}
    for r in rows:
        eps.setdefault(r.get('episode_index'), []).append(r)
    t_q=[]; t_m=[]; t_vo=[]; t_va=[]; t_aj=[]; t_res=[]; t_dt=[]
    for ep, rs in eps.items():
        rs.sort(key=lambda r: r.get('frame_index') if r.get('frame_index') is not None else 0)
        for side in ('left_arm','right_arm'):
            q=np.array([r[f'observation.state.{side}'] for r in rs],float)
            a=np.array([r[f'action.{side}'] for r in rs],float)
            ts=np.array([r.get('timestamp',np.nan) for r in rs],float)
            lo=np.array([x[0] for x in LIM[side]]); hi=np.array([x[1] for x in LIM[side]])
            marg=np.minimum(q-lo, hi-q)
            t_m.append(marg.ravel()); t_q.append(q.ravel())
            out_limit += int((marg < 0).sum()); total += len(q)
            res=np.abs(a-q); t_res.append(res.ravel())
            if len(rs)>1:
                dq=np.diff(q,axis=0); da=np.diff(a,axis=0)
                dt=np.diff(ts)
                # filter contiguous dt near 1/30
                good=(dt>0.001)&(dt<0.1)
                t_dt.extend(dt[good].tolist())
                if good.any():
                    vo=np.abs(dq[good])/dt[good,None]
                    va=np.abs(da[good])/dt[good,None]
                    t_vo.append(vo.ravel()); t_va.append(va.ravel())
                t_aj.append(np.abs(da).ravel())
    per_task[task]={
      'frames':sum(len(x) for x in [rs for rs in []]) ,
      'n_obs_arm_vectors': int(sum(len(v) for v in t_q)//7),
      'min_margin_rad': float(np.min(np.concatenate(t_m))),
      'p01_margin_rad': float(np.percentile(np.concatenate(t_m),1)),
      'frac_margin_lt_0.05': float(np.mean(np.concatenate(t_m)<0.05)),
      'frac_margin_lt_0.10': float(np.mean(np.concatenate(t_m)<0.10)),
      'vel_obs_p999': float(np.percentile(np.concatenate(t_vo),99.9)) if t_vo else None,
      'vel_act_p999': float(np.percentile(np.concatenate(t_va),99.9)) if t_va else None,
      'actjump_p999': float(np.percentile(np.concatenate(t_aj),99.9)) if t_aj else None,
      'resid_p995': float(np.percentile(np.concatenate(t_res),99.5)),
    }
    all_q.append(np.concatenate(t_q)); all_marg.append(np.concatenate(t_m)); all_resid.append(np.concatenate(t_res))
    if t_vo: all_vel_obs.append(np.concatenate(t_vo)); all_vel_act.append(np.concatenate(t_va))
    if t_aj: all_actjump.append(np.concatenate(t_aj))
    if t_dt: dt_list.extend(t_dt)
    del t_q,t_m,t_vo,t_va,t_aj,t_res,t_dt

all_q=np.concatenate(all_q); all_marg=np.concatenate(all_marg); all_resid=np.concatenate(all_resid)
all_vo=np.concatenate(all_vel_obs); all_va=np.concatenate(all_vel_act); all_aj=np.concatenate(all_actjump)
vel_lim=np.tile(np.array(VEL,float), int(len(all_vo)/7)) if False else None
res={
 'tasks': len(rows_by_task),
 'total_unique_rows': sum(len(v) for v in rows_by_task.values()),
 'arm_vectors': int(len(all_q)//7),
 'total_frames_all_tasks': int(sum(len(v) for v in rows_by_task.values())),
 'joint_out_of_limit_count': out_limit,
 'min_margin_rad': float(all_marg.min()),
 'p001_margin_rad': float(np.percentile(all_marg,0.1)),
 'p01_margin_rad': float(np.percentile(all_marg,1)),
 'p05_margin_rad': float(np.percentile(all_marg,5)),
 'frac_margin_lt_0.05': float(np.mean(all_marg<0.05)),
 'frac_margin_lt_0.10': float(np.mean(all_marg<0.10)),
 'vel_obs_p50_p99_p999_max': [float(x) for x in np.percentile(all_vo,[50,99,99.9,100])],
 'vel_act_p50_p99_p999_max': [float(x) for x in np.percentile(all_va,[50,99,99.9,100])],
 'vel_obs_frac_gt_37': float(np.mean(all_vo>37.0)),
 'vel_obs_frac_gt_22': float(np.mean(all_vo>22.0)),
 'actjump_p50_p99_p999_max': [float(x) for x in np.percentile(all_aj,[50,99,99.9,100])],
 'resid_abs_p50_p99_p995_max': [float(x) for x in np.percentile(all_resid,[50,99,99.5,100])],
 'dt_median': float(np.median(dt_list)) if dt_list else None,
 'dt_p01_p99': [float(x) for x in np.percentile(dt_list,[1,99])] if dt_list else None,
 'per_task': per_task,
}
print(json.dumps({k:v for k,v in res.items() if k!='per_task'}, indent=2, ensure_ascii=False))
print('per_task worst margin:')
for k,v in sorted(per_task.items(), key=lambda kv: kv[1]['min_margin_rad'])[:8]:
 print(k, v['min_margin_rad'], v['frac_margin_lt_0.05'], v['vel_obs_p999'], v['frames'] if 'frames' in v else '')
json.dump(res, open(os.path.join(BASE,'u40_safety_probe_results.json'),'w'), indent=2, ensure_ascii=False)
