import json, re, collections
res=json.load(open('u43_task_json_all32_results.json'))
ok=[r for r in res if r['status']=='ok']
print("n ok", len(ok))
keys=collections.Counter()
for r in ok:
    keys.update(r['json'].keys())
print("json keys:", dict(keys))
# dataset names from HF collection (frozen F51)
datasets = ["HangCup","ArrangePlates","ArrangeTestTubes","ZipUp","ColorArrangement","Unlock",
"DisconnectEthernet","ConveyorSorting","FruitCollection","FoldTowel","OrganizeBookshelf",
"FruitSorting","SpellRobot","OrganizePencilCase","OrganizeStationery","StackBowls","StoreCups",
"OrganizeTools","PackDoll","PackBag","PackPhone","StoreEarphones","StorePaddle","PaperCupStacking",
"PickOutBatteries","ToolboxStorage","PlugCharger","SyringeWaterTransfer","PlugInEthernet",
"PlacePhotoFrame","RemovePinnedNote","PourOutMedicine"]
by_en={r['json']['en_name']:r for r in ok}
print("en_name match dataset:", sum(1 for d in datasets if d in by_en), "/", len(datasets))
print("missing from site:", [d for d in datasets if d not in by_en])
print("extra on site:", [r['json']['en_name'] for r in ok if r['json']['en_name'] not in datasets])
# slugs differing from snake_case
def snake(s):
    s=re.sub(r'(?<=[a-z0-9])(?=[A-Z])','_',s)
    s=re.sub(r'(?<=[A-Z])(?=[A-Z][a-z])','_',s)
    return s.lower()
diffs=[]
for r in ok:
    j=r['json']
    exp=snake(j['en_name'])
    if exp!=j['slug']:
        diffs.append((j['task_id'],j['en_name'],exp,j['slug']))
print("slug != snake(en_name):", len(diffs))
for d in diffs: print(" ", d)
# score steps structure
part=collections.Counter()
nsteps=collections.Counter()
for r in ok:
    j=r['json']
    sc=tuple(s['score'] for s in j['score_steps'])
    part[sc]+=1
    nsteps[len(sc)]+=1
print("partitions:", dict(part))
print("nsteps:", dict(nsteps))
total_steps=sum(len(r['json']['score_steps']) for r in ok)
print("total milestones:", total_steps)
# difficulty
print("difficulty:", collections.Counter(r['json']['difficulty_en'] for r in ok))
# generalization fields
gen_keys=collections.Counter()
missing_gen=[]
for r in ok:
    j=r['json']
    g=j.get('generalization')
    if not g: missing_gen.append((j['task_id'],j['en_name']))
    else:
        gen_keys.update(g.keys())
print("gen keys:", dict(gen_keys), "missing gen:", missing_gen)
# classify gen notes by keywords
def classify(note):
    if not note: return 'none'
    if any(k in note for k in ['拿走','拔起','拧动回来','翻开','拿下','移开','拉开','手动打开','放回','拧开盖子之后']): return 'undo_or_remove_mid'
    if any(k in note for k in ['移动','向前','向后','向左','向右','向上','向下','挪动','底座','动']): return 'spatial_reposition'
    if any(k in note for k in ['插上','找不到']): return 'other'
    return 'other'
c1=collections.Counter(); c4=collections.Counter()
for r in ok:
    g=r['json'].get('generalization') or {}
    c1[classify(g.get('human_1_note'))]+=1
    c4[classify(g.get('human_4_note'))]+=1
print("human_1 classify:", dict(c1))
print("human_4 classify:", dict(c4))
# verb extraction from en score steps
verbs=collections.Counter()
for r in ok:
    for s in r['json']['score_steps']:
        en=s['en'].strip().lower()
        w=re.match(r'[a-z]+', en)
        verbs[w.group(0) if w else '?']+=1
print("top first verbs:", verbs.most_common(25))
# build semantic map
task_rows=[]
for i,r in enumerate(ok,1):
    j=r['json']
    task_rows.append({
        'index': i, 'task_id': j['task_id'], 'dataset': j['en_name'], 'slug': j['slug'],
        'difficulty': j['difficulty_en'], 'en_desc': j['en_desc'], 'zh_desc': j['zh_desc'],
        'steps': [{'n': k+1, 'en': s['en'], 'zh': s['zh'], 'score': s['score']} for k,s in enumerate(j['score_steps'])],
        'gen': j.get('generalization'),
    })
sem={'source':'https://unibot.unitree.com/challenges.html inline TASKS + tasks_v2/<slug>/info.json','date':'2026-12-16','n_tasks':len(task_rows),'tasks':task_rows}
json.dump(sem, open('u43_task_semantic_map.json','w'), ensure_ascii=False, indent=1)
print("wrote u43_task_semantic_map.json", len(task_rows))
