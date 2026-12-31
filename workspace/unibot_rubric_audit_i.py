import json,glob,re,collections,statistics
rows=[json.load(open(f)) for f in sorted(glob.glob('/tmp/tasks/*.json'))]
rows.sort(key=lambda r:r['task_id'])
out={}
out['n_tasks']=len(rows)
out['difficulty']=dict(collections.Counter(r['difficulty_en'] for r in rows))
steps=[(r['task_id'],r['en_name'],r['difficulty_en'],s['en'],s.get('score')) for r in rows for s in r.get('score_steps',[])]
out['n_steps']=len(steps)
out['step_count_dist']=dict(collections.Counter(len(r.get('score_steps',[])) for r in rows))
out['step_score_dist']=dict(collections.Counter(s[4] for s in steps))
out['all_sum_100']=all(sum(s.get('score',0) for s in r.get('score_steps',[]))==100 for r in rows)
out['n_videos']=sum(len(r.get('episodes',[])) for r in rows)
# lexical visual predicates
tags=collections.Counter()
per_task={}
for r in rows:
    ts=set()
    for s in r.get('score_steps',[]):
        t=s['en']
        if re.search(r'\b(red|green|yellow|blue|pink|black|white|orange|purple|color|colour|matching color)\b',t,re.I): ts.add('color')
        if re.search(r'left|right|middle|front|back|top|bottom|center|rightmost|leftmost|designated|corresponding|slot|position|side|row|stack|behind|next to',t,re.I): ts.add('spatial')
        if re.search(r'grasp|grab|pick|hold|lift',t,re.I): ts.add('grasp')
        if re.search(r'insert|plug|put|place|into|onto|in the|hang|drop|pour|return',t,re.I): ts.add('place/insert')
        if re.search(r'open|close|zip|fold|turn|twist|screw|unlock|remove|pull|push|press|straighten|take out',t,re.I): ts.add('articulate/state')
        if re.search(r'two|both|bimanual|left side and|right side and',t,re.I): ts.add('bimanual-cue')
    per_task[r['task_id']]={'tags':sorted(ts),'n_steps':len(r.get('score_steps',[])),'difficulty':r['difficulty_en']}
    tags.update(ts)
out['step_tag_counts']=dict(tags)
out['tasks_with_color']=[k for k,v in per_task.items() if 'color' in v['tags']]
out['tasks_with_spatial']=sum(1 for v in per_task.values() if 'spatial' in v['tags'])
out['tasks_with_articulate']=sum(1 for v in per_task.values() if 'articulate/state' in v['tags'])
# generalization
gen=collections.Counter(k for r in rows for k in (r.get('generalization') or {}))
out['gen_field_counts']=dict(gen)
out['no_gen_tasks']=[r['task_id'] for r in rows if not r.get('generalization')]
out['no_unseen_object']=[r['task_id'] for r in rows if 'unseen_object_3' not in (r.get('generalization') or {})]
# interference categories by keywords (Chinese)
cats=collections.Counter()
examples=collections.defaultdict(list)
for r in rows:
    g=r.get('generalization') or {}
    for k in ('human_1_note','human_4_note'):
        note=g.get(k)
        if not note: continue
        if re.search(r'拿走|移开|移走|拔起|拿下|放回|另一头',note): c='remove/undo/add-part'
        elif re.search(r'动底座|挪动架子|把架子|外壳盖|插口|书包|文具盒|底座',note): c='move receptacle/prop'
        elif re.search(r'向左|向右|向前|向后|向上|向下|上移动|移动|往右',note): c='relocate target/prop'
        else: c='other'
        cats[c]+=1; examples[c].append((r['task_id'],note))
out['human_note_categories']=dict(cats)
out['human_notes_total']=sum(cats.values())
# per difficulty mean steps / max weight
for d in ('Easy','Medium','Hard'):
    sub=[r for r in rows if r['difficulty_en']==d]
    out.setdefault('difficulty_stats',{})[d]={'n':len(sub),'mean_steps':round(statistics.mean(len(r.get('score_steps',[])) for r in sub),2),'max_step_score':max(s.get('score',0) for r in sub for s in r.get('score_steps',[]))}
print(json.dumps(out,ensure_ascii=False,indent=1))
print('--- categories examples ---')
for c,ex in examples.items(): print(c,len(ex),ex[:4])
