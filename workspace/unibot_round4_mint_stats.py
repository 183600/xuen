import json, math, re, itertools, collections

BASE='/home/runner/work/xuen/xuen/workspace/'
meta=json.load(open(BASE+'unibot_dataset_meta_summary_2026-12-30.json'))
lb=json.load(open(BASE+'unibot_leaderboard_2026-12-30.json'))
schema=json.load(open(BASE+'unibot_schema_audit_2026-12-30.json'))
tasks=lb['tasks']
assert all(t in meta['tasks'] for t in tasks)

def mean(xs): return sum(xs)/len(xs)
def std(xs):
    m=mean(xs); return math.sqrt(sum((x-m)**2 for x in xs)/len(xs))
def median(xs):
    s=sorted(xs); n=len(s)
    return s[n//2] if n%2 else (s[n//2-1]+s[n//2])/2
def pearson(x,y):
    mx,my=mean(x),mean(y)
    num=sum((a-mx)*(b-my) for a,b in zip(x,y))
    dx=math.sqrt(sum((a-mx)**2 for a in x)); dy=math.sqrt(sum((b-my)**2 for b in y))
    return num/(dx*dy) if dx*dy else 0.0
def ranks(xs):
    order=sorted(range(len(xs)), key=lambda i: xs[i])
    r=[0.0]*len(xs); i=0
    while i<len(order):
        j=i
        while j+1<len(order) and xs[order[j+1]]==xs[order[i]]: j+=1
        avg=(i+j)/2+1
        for k in range(i,j+1): r[order[k]]=avg
        i=j+1
    return r

# ---------- 1. dataset scale / episode lengths ----------
eps=[meta['tasks'][t]['total_episodes'] for t in tasks]
frames=[meta['tasks'][t]['total_frames'] for t in tasks]
print('== DATASET SCALE ==')
print('tasks=%d episodes total=%d frames total=%d hours@30fps=%.1f'%(len(tasks),sum(eps),sum(frames),sum(frames)/30/3600))
print('episodes/task: min=%d median=%.0f mean=%.1f max=%d (max task=%s)'%(min(eps),median(eps),mean(eps),max(eps),tasks[eps.index(max(eps))]))
lens=[f/e for f,e in zip(frames,eps)]
print('frames/episode: min=%.1f median=%.1f mean=%.1f max=%.1f'%(min(lens),median(lens),mean(lens),max(lens)))

# ---------- 2. task kinematics feature matrix ----------
fields_state=['observation.state.left_arm','observation.state.right_arm',
 'observation.state.left_ee_pose_gripper_base','observation.state.right_ee_pose_gripper_base',
 'observation.state.left_gripper','observation.state.right_gripper']
fields_action=['action.left_ee_pose_gripper_base','action.right_ee_pose_gripper_base',
 'action.left_arm','action.right_arm']
fields=[f for f in fields_state+fields_action if f in meta['tasks'][tasks[0]]['stats']]
def feat(t):
    v=[]
    for f in fields:
        s=meta['tasks'][t]['stats'][f]
        v.extend(s['mean']); v.extend(s['std'])
    return v
X=[feat(t) for t in tasks]
d=len(X[0])
mu=[mean([X[i][j] for i in range(len(tasks))]) for j in range(d)]
sd=[std([X[i][j] for i in range(len(tasks))]) or 1.0 for j in range(d)]
Z=[[(X[i][j]-mu[j])/sd[j] for j in range(d)] for i in range(len(tasks))]
def euclid(a,b): return math.sqrt(sum((x-y)**2 for x,y in zip(a,b)))
def cosine(a,b):
    na=math.sqrt(sum(x*x for x in a)); nb=math.sqrt(sum(y*y for y in b))
    return 1-sum(x*y for x,y in zip(a,b))/(na*nb) if na*nb else 0.0
D_kin=[[euclid(Z[i],Z[j]) for j in range(len(tasks))] for i in range(len(tasks))]

# ---------- 3. leaderboard task profile matrix ----------
models=lb['models']
model_names=[m['model_name'] for m in models]
succ=[[next(x for x in mm['task_metrics'] if x['task']==t)['success_rate'] for t in tasks] for mm in models]
best=[max(succ[m][j] for m in range(len(models))) for j in range(len(tasks))]
mn=[mean([succ[m][j] for m in range(len(models))]) for j in range(len(tasks))]
sd_t=[std([succ[m][j] for m in range(len(models))]) for j in range(len(tasks))]
best_idx=[max(range(len(models)), key=lambda m: succ[m][j]) for j in range(len(tasks))]
top1_mean=mean(succ[0])
print('\n== LEADERBOARD TASK PROFILE ==')
print('per-task success: min=%.2f median=%.2f mean=%.2f max=%.2f'%(min(min(r) for r in succ),median([x for r in succ for x in r]),mean([x for r in succ for x in r]),max(max(r) for r in succ)))
print('oracle mean=%.2f vs top1 mean=%.2f -> oracle gap=%.2fpp'%(mean(best),top1_mean,mean(best)-top1_mean))
print('per-task std across 8 models: min=%.2f median=%.2f max=%.2f (max task=%s)'%(min(sd_t),median(sd_t),max(sd_t),tasks[sd_t.index(max(sd_t))]))
print('best-model counts:',dict(collections.Counter(model_names[i] for i in best_idx)))
print('per-model best count:',{model_names[i]:sum(1 for bi in best_idx if bi==i) for i in range(len(models))})
print('corr(task mean success, task std across models)=%.3f'%pearson(mn,sd_t))
# task profile correlation matrix (profile = 8-model vector per task)
task_prof=[[succ[m][j] for m in range(len(models))] for j in range(len(tasks))]
C_lb=[[pearson(task_prof[a],task_prof[b]) for b in range(len(tasks))] for a in range(len(tasks))]
# Mantel-like correlation between distance matrices (upper triangle)
d_kin=[]; d_lb=[]; pairs=[]
for i in range(len(tasks)):
    for j in range(i+1,len(tasks)):
        d_kin.append(D_kin[i][j]); d_lb.append(1-C_lb[i][j]); pairs.append((i,j))
print('Mantel corr(dataset-kin distance, leaderboard-profile distance)=%.3f (Spearman=%.3f)'%(
    pearson(d_kin,d_lb), pearson(ranks(d_kin),ranks(d_lb))))
# quick-neighbor agreement: are nearest tasks in kinematics also correlated in leaderboard?
nearest=[]
for i in range(len(tasks)):
    j=min((j for j in range(len(tasks)) if j!=i), key=lambda j: D_kin[i][j])
    nearest.append((i,j,C_lb[i][j],D_kin[i][j]))
print('mean leaderboard-profile corr of kinematically nearest task=%.3f (median=%.3f)'%(
    mean([x[2] for x in nearest]),median([x[2] for x in nearest])))
print('examples nearest kin pair:', [(tasks[i],tasks[j],round(c,2)) for i,j,c,_ in nearest[:8]])

# ---------- 4. simple average-linkage clustering, K=4 and K=6 ----------
def agglo(D,K):
    clusters=[[i] for i in range(len(D))]
    while len(clusters)>K:
        best=None
        for a,b in itertools.combinations(range(len(clusters)),2):
            d=mean([D[i][j] for i in clusters[a] for j in clusters[b]])
            if best is None or d<best[0]: best=(d,a,b)
        _,a,b=best
        clusters[a]=clusters[a]+clusters[b]
        clusters.pop(b)
    return clusters
for K in [4,6]:
    cl=agglo(D_kin,K)
    print('\n-- kinematic clusters K=%d --'%K)
    for c in cl:
        print('  ['+', '.join(tasks[i] for i in c)+']')
        ms=[mean([succ[m][j] for j in c]) for m in range(len(models))]
        print('     cluster mean=%.2f, best model=%s (%.2f)'%(mean([succ[m][j] for m in range(len(models)) for j in c]),model_names[ms.index(max(ms))],max(ms)))
    cl2=agglo([[1-C_lb[i][j] for j in range(len(tasks))] for i in range(len(tasks))],K)
    print('-- leaderboard clusters K=%d --'%K)
    for c in cl2:
        print('  ['+', '.join(tasks[i] for i in c)+']')

# ---------- 5. language inventory from task names ----------
print('\n== TASK-NAME LANGUAGE INVENTORY ==')
words=[]
for t in tasks: words += [w.lower() for w in re.findall(r"[A-Za-z]+",t)]
cnt=collections.Counter(words)
print('total tokens=%d unique=%d'%(len(words),len(set(words))))
print('most frequent tokens:',cnt.most_common(15))
first=collections.Counter(t.split()[0] for t in tasks)
print('first-word inventory (%d unique):'%len(first), dict(first))
print('task name length tokens: min=%d median=%.1f max=%d'%(min(len(t.split()) for t in tasks),median([len(t.split()) for t in tasks]),max(len(t.split()) for t in tasks)))

# ---------- 6. language field absence / interface fact ----------
feats=set(schema['features'])
print('\n== SCHEMA / LANGUAGE FACT ==')
print('n_features=%d has observation.language=%s has task_index=%s'%(len(feats),'observation.language' in feats,'task_index' in feats))
print('state_dims=%d action_dims=%d deployment_state_dims=%d deployment_action_dims_joint=%d ee=%d'%(
 schema['dataset_state_dims'],schema['dataset_action_dims'],schema['deployment_obs_state_dims_catalog'],
 schema['deployment_action_dims_joint_catalog'],schema['deployment_action_dims_ee_catalog']))
print('image keys:',schema['deployment_obs_image_keys'])

# ---------- 7. routing / expert budget ----------
print('\n== ROUTING / EXPERT HEADROOM ==')
for K in [4,6,8]:
    cl=agglo(D_kin,K)
    tot=0.0
    for c in cl:
        ms=max(mean([succ[m][j] for j in c]) for m in range(len(models)))
        tot+=ms*len(c)
    print('K=%d cluster-oracle mean=%.2fpp (vs top1 %.2fpp, gap=%+.2fpp)'%(K,tot/len(tasks),top1_mean,tot/len(tasks)-top1_mean))
# full per-task oracle decomposition: gain from top1 per task
gains=[best[j]-succ[0][j] for j in range(len(tasks))]
print('oracle-top1: mean=%+.2fpp; tasks improved=%d; biggest gains:'%(mean(gains),sum(1 for g in gains if g>0)))
for j in sorted(range(len(tasks)), key=lambda j: gains[j], reverse=True)[:6]:
    print('  %-26s top1=%.1f best=%.1f (%s) gain=%+.1fpp'%(tasks[j],succ[0][j],best[j],model_names[best_idx[j]],gains[j]))
