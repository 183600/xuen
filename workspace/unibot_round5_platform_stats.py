#!/usr/bin/env python3
"""Round 5 platform-contract / fleet statistics (UniBot v1.5 PACE-Stack).

Inputs (all retrieved 2026-12-30):
  - unibot_dataset_meta_summary_2026-12-30.json
  - unibot_schema_audit_2026-12-30.json
  - unibot_leaderboard_2026-12-30.json
Output: /tmp/opencode/round5_platform_stats.out
"""
import json, statistics as st

WS = '/home/runner/work/xuen/xuen/workspace'
meta = json.load(open(f'{WS}/unibot_dataset_meta_summary_2026-12-30.json'))
audit = json.load(open(f'{WS}/unibot_schema_audit_2026-12-30.json'))
lead = json.load(open(f'{WS}/unibot_leaderboard_2026-12-30.json'))
tasks = meta['tasks']

lines = []
def P(s=''):
    lines.append(s)
    print(s)

P('== Round 5 PACE platform statistics (2026-12-30 data) ==')
P(f"tasks: {len(tasks)}   repos: {len(set(t['repo'] for t in tasks.values()))}")
P(f"distinct feature sets: {audit['distinct_feature_sets']}   features: {audit['n_features']}")
P(f"dataset state dims: {audit['dataset_state_dims']}   deployment obs state dims: {audit['deployment_obs_state_dims_catalog']}")
P(f"dataset action dims: {audit['dataset_action_dims']}   deployment action dims: joint={audit['deployment_action_dims_joint_catalog']}, ee={audit['deployment_action_dims_ee_catalog']}")
P(f"state compression 83->43: ratio={audit['dataset_state_dims']/audit['deployment_obs_state_dims_catalog']:.2f}x, removed={audit['dataset_state_dims']-audit['deployment_obs_state_dims_catalog']} dims")
P(f"action surface 97->23(joint): ratio={audit['dataset_action_dims']/audit['deployment_action_dims_joint_catalog']:.2f}x; 97->21(ee): ratio={audit['dataset_action_dims']/audit['deployment_action_dims_ee_catalog']:.2f}x")
P(f"declared redundant state dims: {audit['duplicate_or_derived_state_dims']}")
P(f"base/torso transform check: {audit['base_torso_transform_check']}")
P(f"deployment image keys: {audit['deployment_obs_image_keys']}")

eps = [t['total_episodes'] for t in tasks.values()]
fr = [t['total_frames'] for t in tasks.values()]
hrs = [f/30/3600 for f in fr]
P()
P(f"total episodes={sum(eps)}  frames={sum(fr)}  hours@30fps={sum(fr)/30/3600:.2f}")
P(f"episodes/task: min={min(eps)} max={max(eps)} mean={st.mean(eps):.1f} sd={st.pstdev(eps):.1f} CV={st.pstdev(eps)/st.mean(eps):.3f}")
P(f"hours/task: min={min(hrs):.2f} max={max(hrs):.2f} mean={st.mean(hrs):.2f} sd={st.pstdev(hrs):.2f} CV={st.pstdev(hrs)/st.mean(hrs):.3f} max/min={max(hrs)/min(hrs):.2f}x")
lo = sorted(tasks.items(), key=lambda kv: kv[1]['total_frames']/30/3600)[:3]
hi = sorted(tasks.items(), key=lambda kv: kv[1]['total_frames']/30/3600)[-3:]
P('shortest tasks: ' + ', '.join(f"{k}({v['total_frames']/30/3600:.2f}h,{v['total_episodes']}ep)" for k,v in lo))
P('longest tasks: ' + ', '.join(f"{k}({v['total_frames']/30/3600:.2f}h,{v['total_episodes']}ep)" for k,v in hi))

# leaderboard context retained from round 3: per-task success distribution
models = lead['generalist']
if isinstance(models, dict):
    names = list(models)
    first = models[names[0]]
    per_task = first.get('per_task', []) if isinstance(first, dict) else []
    P()
    P(f"leaderboard generalist entries: {len(models)}; per-task fields in first entry: {list(first)[:8] if isinstance(first, dict) else type(first)}")
    if isinstance(first, dict) and 'tasks' in first:
        P('sample model task keys: ' + str(list(first['tasks'])[:3]) if isinstance(first['tasks'], dict) else 'tasks type='+str(type(first['tasks'])))

P()
P('Platform contract surface summary:')
P(f"- obs keys total={len(audit['features'])}; state fields={len(audit['state_fields'])}; action fields={len(audit['action_fields'])}; aux={len(audit['aux_fields'])}")
P(f"- deployment catalog requires only 4 images + {audit['deployment_obs_state_dims_catalog']} state dims + language (obs key catalog in submission README)")
P(f"- all 32 repos share exactly 1 feature set: cross-task pooling is schema-compatible; task/episode imbalance still up to {max(hrs)/min(hrs):.1f}x in hours")

out = '\n'.join(lines) + '\n'
open('/tmp/opencode/round5_platform_stats.out','w').write(out)
