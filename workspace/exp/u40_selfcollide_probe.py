import sys, os, glob, json, time
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import u40_selfcollide_lib as sc
BASE='/home/runner/work/xuen/xuen/workspace/exp'
G=sc.G
HAND={s:[bn for bn in G['distal_'+s[0]] if 'wrist_yaw' in bn] for s in ('left','right')}
UP={s:[bn for bn in G['upper_'+s[0]] if 'shoulder' in bn] for s in ('left','right')}
ARMNOHAND={s:[bn for bn in G[s] if 'wrist_yaw' not in bn] for s in ('left','right')}
def clearance(qmap):
    world=sc.fk(qmap)
    clouds={k:sc.cat_cloud(v,world) for k,v in G.items()}
    hand={s:sc.cat_cloud(HAND[s],world) for s in ('left','right')}
    up={s:sc.cat_cloud(UP[s],world) for s in ('left','right')}
    armnh={s:sc.cat_cloud(ARMNOHAND[s],world) for s in ('left','right')}
    def mind(a,b):
        if len(a)==0 or len(b)==0: return float('nan')
        return float(sc.cKDTree(a).query(b)[0].min())
    res={}
    res['arm_arm']=mind(clouds['left'],clouds['right'])
    res['arm_arm_no_hand']=mind(armnh['left'],armnh['right'])
    res['hand_hand']=mind(hand['left'],hand['right'])
    res['hand_opposite_arm']=min(mind(hand['left'],armnh['right']),mind(hand['right'],armnh['left']))
    res['left_distal_static']=min(mind(clouds['distal_l'],clouds['torso']),mind(clouds['distal_l'],clouds['legs']))
    res['right_distal_static']=min(mind(clouds['distal_r'],clouds['torso']),mind(clouds['distal_r'],clouds['legs']))
    res['left_hand_self']=mind(hand['left'],up['left'])
    res['right_hand_self']=mind(hand['right'],up['right'])
    return res
rows_by_task={}
for d in ['duo_rows_cache','r16_rows_cache']:
    for f in sorted(glob.glob(os.path.join(BASE,d,'*.json'))):
        ds=json.load(open(f)); task=os.path.basename(f).rsplit('_',1)[0]
        for rr in ds.get('rows',[]):
            r=rr['row']; rows_by_task.setdefault(task,{})[(r.get('episode_index'),r.get('frame_index'))]=r
keys0=['arm_arm','arm_arm_no_hand','hand_hand','hand_opposite_arm','left_distal_static','right_distal_static','left_hand_self','right_hand_self']
all_res={k:[] for k in keys0}; per_task={}; n=0; t0=time.time()
for task, mp in sorted(rows_by_task.items()):
    keys=sorted(mp.keys(), key=lambda x:(str(x[0]), int(x[1]) if x[1] is not None else -1))
    tr={k:[] for k in keys0}
    for i,k in enumerate(keys):
        if i%30!=0: continue
        r=mp[k]; qmap={}
        for side in ('left','right'):
            for jn,val in zip(sc.JOINT_SIDE[side], r[f'observation.state.{side}_arm']): qmap[jn]=val
        for jn,val in zip(sc.WAIST, r.get('observation.state.waist_state_joint',[0,0,0])): qmap[jn]=val
        c=clearance(qmap)
        for kk,v in c.items(): all_res[kk].append(v); tr[kk].append(v)
        n+=1
    per_task[task]={kk:[float(np.min(v)),float(np.percentile(v,1)),float(np.median(v))] for kk,v in tr.items()}
summary={}
for k,v in all_res.items():
    a=np.array(v)
    summary[k]={'min':float(a.min()),'p001':float(np.percentile(a,0.1)),'p01':float(np.percentile(a,1)),'p05':float(np.percentile(a,5)),'median':float(np.median(a)),'frac_lt_0.02':float(np.mean(a<0.02)),'frac_lt_0.05':float(np.mean(a<0.05))}
out={'n_frames':n,'tasks':len(rows_by_task),'spacing_m':float(os.environ.get('SC_SPACING','0.02')),'note':'point-cloud pilot on cached HF rows, 1/30 frames, official g1_body29 collision meshes + rubber hand proxy','summary':summary,'per_task':per_task}
json.dump(out,open(os.path.join(BASE,'u40_selfcollide_results.json'),'w'),indent=2,ensure_ascii=False)
print(json.dumps(out['summary'],indent=2))
print('tasks with arm_arm_no_hand < 0.03:')
for task,v in sorted(per_task.items(), key=lambda kv: kv[1]['arm_arm_no_hand'][0]):
    if v['arm_arm_no_hand'][0]<0.05: print(task, v['arm_arm_no_hand'], 'handhand',v['hand_hand'])
