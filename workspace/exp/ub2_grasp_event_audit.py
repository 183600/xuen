#!/usr/bin/env python3
"""UB2 evidence: grasp-event extractability + event-anchored chunking audit.

Inputs: exp/unibot_states/G1_Dex1_*.npz (official HF rows API, fetched 2026-11-04).
Question:
  Q1 Can a grasp closure event be extracted from proprioception alone
     (commanded gripper + measured gripper), per arm, with no labels?
  Q2 How large is the grasp-pose spread across episodes (position axis)?
  Q3 Under a static chunk length T_a, how many frames of post-closure
     blindness does a fixed-phase policy incur, and how much does
     event-anchoring remove?
"""
import glob, json, os, statistics
import numpy as np

OPEN, CLOSED = 3.0, 1.5

def segments(ep):
    # contiguous episode runs
    runs=[]; s=0
    for i in range(1,len(ep)+1):
        if i==len(ep) or ep[i]!=ep[s]:
            runs.append((s,i)); s=i
    return runs

def closure_time(g, lo=CLOSED, hi=OPEN, lookback=15, need_open=5):
    for t in range(1,len(g)):
        if g[t] < lo:
            w=g[max(0,t-lookback):t]
            if (w>=hi).sum()>=need_open:
                return t
    return None

def close_duration(g, t, lo=CLOSED, hi=OPEN):
    # frames from first drop below OPEN (before t) to first reaching <= lo
    i=t
    while i>0 and g[i-1] < hi: i-=1
    j=t
    while j<len(g) and g[j] > lo: j+=1
    return (j-i) if j<len(g) else None

tasks={}; all_rel=[]; all_blind={4:[],8:[],16:[]}; all_dur=[]
for f in sorted(glob.glob('exp/unibot_states/*.npz')):
    name=os.path.basename(f)[:-4]
    o=np.load(f,allow_pickle=True)['contig'].item()
    ep=o['episode_index'].astype(int)
    runs=segments(ep)
    rec={'episodes':len(runs),'arms':{}}
    for side in ['left','right']:
        g=o['action.%s_gripper'%side]
        gm=o['observation.state.%s_gripper'%side]
        det=[]; rels=[]; durs=[]; gaps=[]
        for (a,b) in runs:
            gg=g[a:b]; mm=gm[a:b]
            t=closure_time(gg)
            if t is not None:
                det.append(True); rels.append(t/len(gg))
                d=close_duration(gg,t)
                if d is not None: durs.append(d)
                closed=gg<CLOSED
                if closed.any(): gaps.append(float(np.mean(np.abs(gg[closed]-mm[closed]))))
            else:
                det.append(False)
        # only count an arm as "used" if it has any closed frames
        used = bool((g<CLOSED).mean()>0.02)
        rec['arms'][side]={'used':used,'detect_rate':(sum(det)/len(det) if det else 0.0),
                           'n_detect':sum(det),'n_ep':len(det),
                           'rel_time_median':(statistics.median(rels) if rels else None),
                           'close_dur_median':(statistics.median(durs) if durs else None),
                           'cmd_meas_gap_mean':(statistics.mean(gaps) if gaps else None)}
        if used:
            all_rel+=rels; all_dur+=durs
            for (a,b) in runs:
                gg=g[a:b]; t=closure_time(gg)
                if t is None: continue
                for Ta in (4,8,16):
                    blind=(Ta-(t%Ta))%Ta
                    all_blind[Ta].append(blind)
    tasks[name]=rec

out={
 'source':'exp/unibot_states/G1_Dex1_*.npz (HF datasets-server rows API, 2026-11-04)',
 'definitions':{'open':OPEN,'closed':CLOSED,'fps':30,'chunk_Ta_frames':[4,8,16]},
 'per_task':tasks,
 'aggregate':{
   'n_closure_events_used_arms':len(all_rel),
   'rel_closure_time_median':statistics.median(all_rel) if all_rel else None,
   'rel_closure_time_min':min(all_rel) if all_rel else None,
   'rel_closure_time_max':max(all_rel) if all_rel else None,
   'close_duration_frames_median':statistics.median(all_dur) if all_dur else None,
   'blind_frames_fixed_phase_mean':{str(k):statistics.mean(v) for k,v in all_blind.items() if v},
   'blind_frames_event_anchored_mean':{str(k):0.0 for k in all_blind},
   'blind_ms_fixed_phase_mean':{str(k):1000*statistics.mean(v)/30 for k,v in all_blind.items() if v},
 }
}
os.makedirs('exp',exist_ok=True)
json.dump(out,open('exp/ub2_grasp_event_audit_results.json','w'),indent=1,ensure_ascii=False)
print(json.dumps(out['aggregate'],indent=1,ensure_ascii=False))
print('\nper-task used-arm detection:')
for k,v in tasks.items():
    parts=[]
    for s in ['left','right']:
        a=v['arms'][s]
        if a['used']:
            parts.append('%s det%d/%d rel%s dur%s gap%s'%(s[0],a['n_detect'],a['n_ep'],
              None if a['rel_time_median'] is None else round(a['rel_time_median'],2),
              a['close_dur_median'],None if a['cmd_meas_gap_mean'] is None else round(a['cmd_meas_gap_mean'],2)))
    print('  %-24s %s'%(k.replace('G1_Dex1_',''),' | '.join(parts)))
