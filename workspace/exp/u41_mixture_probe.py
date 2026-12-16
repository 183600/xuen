import json, math, statistics
from collections import Counter

BASE = '/home/runner/work/xuen/xuen/workspace/exp'

def load(name):
    with open(f'{BASE}/{name}', encoding='utf-8') as f:
        return json.load(f)

prof = load('r16_task_profile.json')['tasks']
score = {t['task_id']: t for t in load('u41_score_matrix_results.json')['tasks']}
lb = load('r16_leaderboard_stats.json')['per_task']
lb = {t['id']: t for t in lb}
skill = load('u41_skill_compose_probe_results.json')
decomp = load('u41_decomp_share_probe_results.json')

tasks = []
for tid in sorted(prof):
    p = prof[tid]; s = score[tid]; l = lb[tid]
    tasks.append(dict(
        id=tid, slug=p['slug'], diff=p['diff'], eps=p['eps'],
        weights=p['w'], last_share=s['last_share'],
        mean_step=l['mean'], min_step=l['min'], max_step=l['max'],
        spread=l['spread'],
    ))

# A. correlation of data volume with score headroom
n = [t['eps'] for t in tasks]
head_best = [t['max_step'] - t['mean_step'] for t in tasks]
head_100 = [100.0 - t['mean_step'] for t in tasks]
def pearson(x, y):
    mx, my = statistics.fmean(x), statistics.fmean(y)
    cov = sum((a-mx)*(b-my) for a, b in zip(x, y))
    vx = sum((a-mx)**2 for a in x); vy = sum((b-my)**2 for b in y)
    return cov / math.sqrt(vx*vy) if vx and vy else 0.0

# B. headroom-aware reallocation with diminishing returns
B = float(sum(n))                      # effective episode budget = corpus size
kappa = 1.0
def gain(task, x):
    h = task['max_step'] - task['mean_step']
    return h * (1.0 - math.exp(-x / (kappa * task['eps'])))

# water-filling: marginal gain per episode equal across tasks
def marginal(task, x):
    h = task['max_step'] - task['mean_step']
    return h / (kappa * task['eps']) * math.exp(-x / (kappa * task['eps']))

def allocate(total):
    lo = [0.0]*len(tasks); hi = [max(1.0, total)]*len(tasks)
    for _ in range(200):                     # bisection on marginal value
        mid = (lo[0]+hi[0])/2 if False else None
        # find mu such that sum x_i(mu)=total, x_i = k*n_i*ln(h_i/(mu*k*n_i))
        a, b = 0.0, 1e6
        for _ in range(100):
            mu = (a+b)/2
            xs = []
            for t in tasks:
                h = t['max_step'] - t['mean_step']
                if h <= 0 or mu <= 0:
                    xs.append(0.0)
                else:
                    x = kappa*t['eps']*math.log(h/(mu*kappa*t['eps']))
                    xs.append(max(0.0, x))
            s = sum(xs)
            if s > total: a = mu
            else: b = mu
        return xs
    return [total/len(tasks)]*len(tasks)

# simple bounded water-filling via bisection on marginal lambda
def waterfill(total):
    lo_lam, hi_lam = 0.0, 1.0
    # find lambda upper
    while sum(min(t['eps']*2, max(0.0, kappa*t['eps']*math.log(max(1e-12,(t['max_step']-t['mean_step'])/(hi_lam*kappa*t['eps'])))) ) for t in tasks) > total:
        hi_lam *= 2
        if hi_lam > 1e12: break
    for _ in range(200):
        lam = (lo_lam+hi_lam)/2
        xs = []
        for t in tasks:
            h = t['max_step'] - t['mean_step']
            if h <= 0 or lam <= 0:
                xs.append(0.0)
            else:
                x = kappa*t['eps']*math.log(h/(lam*kappa*t['eps']))
                xs.append(min(t['eps']*2, max(0.0, x)))
        if sum(xs) > total: lo_lam = lam
        else: hi_lam = lam
    return xs

xs = waterfill(B)
uniform = [B/len(tasks)]*len(tasks)
base = statistics.fmean(t['mean_step'] for t in tasks)
pred_u = statistics.fmean(t['mean_step'] + gain(t, x) for t, x in zip(tasks, uniform))
pred_w = statistics.fmean(t['mean_step'] + gain(t, x) for t, x in zip(tasks, xs))
alloc_sorted = sorted(zip(tasks, xs), key=lambda z: -z[1])
top_alloc = [dict(id=t['id'], slug=t['slug'], eps=t['eps'], alloc=round(x,1),
                  alloc_over_eps=round(x/t['eps'],3),
                  headroom=round(t['max_step']-t['mean_step'],2))
             for t, x in alloc_sorted[:8]]
bottom_alloc = [dict(id=t['id'], slug=t['slug'], eps=t['eps'], alloc=round(x,1),
                     alloc_over_eps=round(x/t['eps'],3),
                     headroom=round(t['max_step']-t['mean_step'],2))
                for t, x in alloc_sorted[-5:]]

# C. phase temperature mixture
pct = skill['phase_frame_pct']
p = {k: v/100.0 for k, v in pct.items()}
def effective_n(q):
    s = sum(q.values())
    q = {k: v/s for k, v in q.items()}
    H = -sum(v*math.log(v) for v in q.values() if v > 0)
    return math.exp(H)

def temp(q, tau):
    r = {k: v**tau for k, v in q.items()}
    s = sum(r.values())
    return {k: v/s for k, v in r.items()}

phase = {}
for tau in [1.0, 0.75, 0.5, 0.25, 0.0]:
    q = temp(p, tau)
    phase[f'tau={tau}'] = dict(
        effective_phases=round(effective_n(q), 2),
        min_share=round(min(q.values()), 4),
        max_share=round(max(q.values()), 4),
        max_min_ratio=round(max(q.values())/min(q.values()), 2),
        top=dict(sorted(q.items(), key=lambda z: -z[1])[:3]),
        rare=dict(sorted(q.items(), key=lambda z: z[1])[:3]),
    )

# D. boundary oversampling
bfrac = skill['boundary_stats']['episode_boundary_frame_fraction_mean']
w = 2.0
b_share_natural = bfrac
b_share_over = (w*bfrac) / (w*bfrac + (1-bfrac))
d = skill['boundary_stats']
norm = d['action_step_norm_all']
# approximate action-mass share of boundary if boundary=2x weight
b_action_share_nat = (bfrac*norm['mean']) / (bfrac*norm['mean'] + (1-bfrac)*d['action_step_norm_interior']['mean'])
b_action_share_over = (w*bfrac*norm['mean']) / (w*bfrac*norm['mean'] + (1-bfrac)*d['action_step_norm_interior']['mean'])

# E. task score distribution / equalization
last_shares = [t['last_share'] for t in tasks]
score_weights = Counter(w for t in tasks for w in t['weights'])

out = dict(
    probe='U41 data-mixture audit on cached official/cached assets',
    date='2026-12-16',
    sources=dict(
        task_profile='r16_task_profile.json (task JSON + HF episode counts, retrieved 2026-11-04)',
        cached_leaderboard='r16_leaderboard_stats.json / lb_20261102.json (cached snapshot; generated_from gen_leaderboard.py; provenance must be re-verified, NOT official)',
        score_matrix='u41_score_matrix_results.json (32 task JSON score_steps)',
        phase='u41_skill_compose_probe_results.json (76 complete episodes, 15 tasks, 37698 frames)',
        decomposition='u41_decomp_share_probe_results.json (same demo rows)',
    ),
    corpus=dict(n_tasks=len(tasks), episodes_listed=sum(n),
                episodes_min=min(n), episodes_max=max(n), episodes_cv=round(statistics.pstdev(n)/statistics.fmean(n),4)),
    correlations=dict(
        pearson_episodes_vs_headroom_to_best=round(pearson(n, head_best), 4),
        pearson_episodes_vs_headroom_to_100=round(pearson(n, head_100), 4),
        note='Near-zero => raw data volume is not aligned with score headroom.',
    ),
    headroom=dict(
        mean_episodes_per_task=round(statistics.fmean(n),1),
        mean_headroom_to_best=round(statistics.fmean(head_best),2),
        mean_headroom_to_100=round(statistics.fmean(head_100),2),
        top5_headroom_to_best=sorted([
            dict(id=t['id'], slug=t['slug'], headroom=round(t['max_step']-t['mean_step'],2),
                 mean=round(t['mean_step'],2), best=round(t['max_step'],2))
            for t in tasks], key=lambda z: -z['headroom'])[:5],
    ),
    reallocation=dict(
        budget_episodes=round(B,1), kappa=kappa,
        uniform_pred_mean_step=round(pred_u,3),
        headroom_pred_mean_step=round(pred_w,3),
        predicted_gain=round(pred_w-pred_u,3),
        top_alloc=top_alloc, bottom_alloc=bottom_alloc,
        note='Toy diminishing-return model; target=max of 8 cached models. Not an official benchmark result.',
    ),
    phase_mixture=dict(
        unique_phase_pairs_observed=skill.get('unique_phase_pairs'),
        phase_pairs_in_file=len(p),
        listed_coverage=round(sum(pct.values()),3),
        variance_r2=dict(task_only=round(decomp['variance_decomposition']['r2_task_only'],4),
                         phase_only=round(decomp['variance_decomposition']['r2_phase_only'],4),
                         task_plus_phase=round(decomp['variance_decomposition']['r2_task_plus_phase'],4)),
        temperature=phase,
        note='Phase variance share > task variance share; a task-only (episode-uniform) mixture leaves phase information on the table.',
    ),
    boundary=dict(
        boundary_frame_fraction=round(bfrac,4),
        sample_share_natural=round(b_share_natural,4),
        sample_share_boundary_x2=round(b_share_over,4),
        action_mass_share_natural=round(b_action_share_nat,4),
        action_mass_share_boundary_x2=round(b_action_share_over,4),
        boundary_over_interior_step_norm_p50=d['boundary_over_interior_p50'],
        note='Boundary frames are 28.2% of frames but carry ~2.7x median action norm; x2 oversampling raises their sample share to 43.9%.',
    ),
    last_step_share=dict(mean=round(statistics.fmean(last_shares),4),
                         min=min(last_shares), max=max(last_shares),
                         weight_histogram=dict(sorted(score_weights.items()))),
)

with open(f'{BASE}/u41_mixture_probe_results.json', 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
print(json.dumps(out, ensure_ascii=False, indent=2))
