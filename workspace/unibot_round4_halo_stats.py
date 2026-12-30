#!/usr/bin/env python3
"""Round-4 (HALO) innovation-point mining stats for UniBot-V1.

Inputs:
  workspace/unibot_leaderboard_2026-12-30.json
  workspace/unibot_dataset_meta_summary_2026-12-30.json
  workspace/unibot_pose_sample_summary_2026-12-30.json
  workspace/unibot_motor_offset_summary_2026-12-30.json
Outputs a two-way ANOVA + task horizon/phase proxies + MINE score ranking.
No external dependencies.
"""
import json, math, statistics as st

W = '/home/runner/work/xuen/xuen/workspace/'
L = json.load(open(W + 'unibot_leaderboard_2026-12-30.json'))
M = json.load(open(W + 'unibot_dataset_meta_summary_2026-12-30.json'))
P = json.load(open(W + 'unibot_pose_sample_summary_2026-12-30.json'))
B = json.load(open(W + 'unibot_motor_offset_summary_2026-12-30.json'))

tasks = L['tasks']
models = L['models']
S = {m['model_name']: {t['task']: t['success_rate'] for t in m['task_metrics']} for m in models}
STEP = {m['model_name']: {t['task']: t['step_score'] for t in m['task_metrics']} for m in models}
names = [m['model_name'] for m in models]
mu = sum(S[m][t] for m in names for t in tasks) / (len(names) * len(tasks))
row_mu = {m: sum(S[m][t] for t in tasks) / len(tasks) for m in names}
col_mu = {t: sum(S[m][t] for m in names) / len(names) for t in tasks}
resid = {m: {t: S[m][t] - mu - (row_mu[m] - mu) - (col_mu[t] - mu) for t in tasks} for m in names}
task_rms = {t: math.sqrt(sum(resid[m][t] ** 2 for m in names) / len(names)) for t in tasks}
ss_task = len(names) * sum((col_mu[t] - mu) ** 2 for t in tasks)
ss_model = len(tasks) * sum((row_mu[m] - mu) ** 2 for m in names)
ss_int = sum(resid[m][t] ** 2 for m in names for t in tasks)
ss_tot = ss_task + ss_model + ss_int

def pearson(x, y):
    n = len(x)
    mx, my = sum(x) / n, sum(y) / n
    num = sum((a - mx) * (b - my) for a, b in zip(x, y))
    den = math.sqrt(sum((a - mx) ** 2 for a in x) * sum((b - my) ** 2 for b in y))
    return num / den if den else float('nan')

def rank(v):
    order = sorted(range(len(v)), key=lambda i: v[i])
    r = [0.0] * len(v)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
            j += 1
        avg = (i + j) / 2 + 1
        for k in range(i, j + 1):
            r[order[k]] = avg
        i = j + 1
    return r

def spearman(x, y):
    return pearson(rank(x), rank(y))

rows = []
for t in tasks:
    meta = M['tasks'][t]
    pose = P['tasks'][t]
    motor = next(x for x in B['tasks'] if x['task'] == t)
    vals = [S[m][t] for m in names]
    eps = meta['total_episodes']
    fps = meta.get('fps', 30)
    horizon_s = meta['total_frames'] / eps / fps
    rows.append({
        'task': t,
        'mean': col_mu[t],
        'min': min(vals),
        'max': max(vals),
        'range': max(vals) - min(vals),
        'std': st.stdev(vals),
        'task_rms': task_rms[t],
        'horizon_s': horizon_s,
        'ep_frames': meta['total_frames'] / eps,
        'static_frac': pose['static_frac'],
        'slow_frac': pose['slow_frac'],
        'median_speed': pose['median_speed'],
        'pose_bins': pose['pose_bins_occupied'],
        'arm_res': motor['arm_res_l2_rad'],
        'ee_res_mm': motor['ee_pos_res_mm'],
        'grip_res': motor['gripper_res_sum'],
    })

# min-max normalization for MINE score
def norm(vals):
    lo, hi = min(vals), max(vals)
    return [(v - lo) / (hi - lo) if hi > lo else 0.0 for v in vals]

base = norm([r['mean'] for r in rows])  # invert for headroom
headroom = [1 - x for x in base]
n_range = norm([r['range'] for r in rows])
n_horizon = norm([r['horizon_s'] for r in rows])
n_int = norm([r['task_rms'] for r in rows])
n_pose = norm([r['pose_bins'] for r in rows])
for i, r in enumerate(rows):
    r['mine'] = 0.30 * headroom[i] + 0.25 * n_range[i] + 0.25 * n_horizon[i] + 0.20 * n_int[i]
    r['mine_eq'] = 0.25 * headroom[i] + 0.25 * n_range[i] + 0.25 * n_horizon[i] + 0.25 * n_int[i]
    r['mine_hh'] = 0.5 * headroom[i] + 0.5 * n_horizon[i]
    r['mine_pose'] = 0.25 * headroom[i] + 0.20 * n_range[i] + 0.25 * n_horizon[i] + 0.15 * n_int[i] + 0.15 * n_pose[i]

print('=== TWO-WAY ANOVA (8 models x 32 tasks) ===')
print(f'grand_mean={mu:.4f}  SS_task={ss_task:.1f} ({100*ss_task/ss_tot:.1f}%)  '
      f'SS_model={ss_model:.1f} ({100*ss_model/ss_tot:.1f}%)  '
      f'SS_interaction={ss_int:.1f} ({100*ss_int/ss_tot:.1f}%)')
print(f'model means: ' + ', '.join(f'{m}={row_mu[m]:.2f}' for m in names))
print()
print('=== TASK TABLE (sorted by MINE) ===')
print('task | mean | range | std | intRMS | horizon_s | static | slow | bins | arm_res | MINE')
for r in sorted(rows, key=lambda x: -x['mine']):
    print(f"{r['task'][:24]:24s} | {r['mean']:5.2f} | {r['range']:5.2f} | {r['std']:4.2f} | "
          f"{r['task_rms']:4.2f} | {r['horizon_s']:5.2f} | {r['static_frac']:.3f} | "
          f"{r['slow_frac']:.3f} | {r['pose_bins']:3d} | {r['arm_res']:.4f} | {r['mine']:.3f}")
print()
print('=== CORRELATIONS across 32 tasks (Pearson / Spearman) ===')
pairs = [
    ('mean_success', [r['mean'] for r in rows]),
    ('model_range', [r['range'] for r in rows]),
    ('std', [r['std'] for r in rows]),
    ('interaction_rms', [r['task_rms'] for r in rows]),
    ('horizon_s', [r['horizon_s'] for r in rows]),
    ('static_frac', [r['static_frac'] for r in rows]),
    ('slow_frac', [r['slow_frac'] for r in rows]),
    ('median_speed', [r['median_speed'] for r in rows]),
    ('pose_bins', [r['pose_bins'] for r in rows]),
    ('arm_res', [r['arm_res'] for r in rows]),
    ('ee_res_mm', [r['ee_res_mm'] for r in rows]),
]
targets = ['mean_success', 'model_range', 'interaction_rms']
for a in targets:
    xa = dict(pairs)[a]
    for b, xb in pairs:
        if a == b:
            continue
        print(f'{a}_vs_{b}: r={pearson(xa, xb):+.3f} rho={spearman(xa, xb):+.3f}')
print()
print('=== MINE ranking sensitivity (Spearman rank corr vs primary) ===')
mine = [r['mine'] for r in rows]
for key in ['mine_eq', 'mine_hh', 'mine_pose']:
    print(f'primary_vs_{key}: rho={spearman(mine, [r[key] for r in rows]):+.3f}')
for key in ['mine', 'mine_eq', 'mine_hh', 'mine_pose']:
    top = [r['task'] for r in sorted(rows, key=lambda x: -x[key])[:8]]
    print(key, 'top8:', top)
print()
print('=== TOP-10 MINE detail ===')
for r in sorted(rows, key=lambda x: -x['mine'])[:10]:
    print(f"{r['task']}: MINE={r['mine']:.3f} mean={r['mean']:.1f} range={r['range']:.1f} "
          f"intRMS={r['task_rms']:.1f} horizon={r['horizon_s']:.1f}s")
print()
print('=== HIERARCHY-INTEREST SUMMARY ===')
long_tasks = sorted(rows, key=lambda x: -x['horizon_s'])[:8]
print('longest horizon:', [(r['task'], round(r['horizon_s'], 1)) for r in long_tasks])
print('mean_success of longest quartile =',
      sum(r['mean'] for r in long_tasks) / len(long_tasks),
      'shortest quartile =',
      sum(r['mean'] for r in sorted(rows, key=lambda x: x['horizon_s'])[:8]) / 8)
high_var = sorted(rows, key=lambda x: -x['range'])[:8]
print('highest model-range tasks:', [(r['task'], round(r['range'], 1)) for r in high_var])
