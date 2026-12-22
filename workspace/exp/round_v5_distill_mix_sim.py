"""Round v5 pilot: mixture-allocation synthetic calibration on archived UniBot task stats.

NOT real-robot evidence. Uses real archived per-task metadata (episodes/frames/step counts
from exp/r16_task_profile.json + exp/r17_hf_meta.json) and a deliberately simple synthetic
learning curve calibrated so the frame-uniform baseline matches TabTabTab's public anchor
(31.6% success / 52.1% step score; F18) approximately.

Purpose: (1) quantify how non-uniform task frame volume is; (2) show whether evaluation-
aligned mixture reweighting is a meaningful lever under a concave gain model; (3) test
sensitivity to noisy marginal-gain estimates and coverage floors.
"""
import json, math, random, os
base = os.path.dirname(os.path.abspath(__file__))
prof = json.load(open(os.path.join(base, 'r16_task_profile.json')))['tasks']
hf = {x['tid']: x for x in json.load(open(os.path.join(base, 'r17_hf_meta.json')))}
tasks = []
for tid, v in sorted(prof.items()):
    tasks.append(dict(tid=tid, name=v['name'], diff=v['diff'], k=len(v['w']),
                      w=v['w'], frames=hf[tid]['frames'], eps=v['eps'],
                      fpe=hf[tid]['frames']/v['eps']))
N = sum(t['frames'] for t in tasks)
P0 = {'Easy': 0.05, 'Medium': 0.0, 'Hard': 0.0}
R = {'Easy': 0.50, 'Medium': 0.35, 'Hard': 0.18}

def p_task(i, D, rnoise=None):
    t = tasks[i]
    r = R[t['diff']] * (rnoise[i] if rnoise else 1.0)
    x = r * D / t['frames']
    return P0[t['diff']] + (1 - P0[t['diff']]) * (1 - math.exp(-x))

def eval_D(D, rnoise=None):
    ps = [p_task(i, D[i], rnoise) for i in range(32)]
    succ = sum(ps) / 32.0
    # F18: failed episodes average ~30/100 progress; E[step] = 30 + 70*succ
    step = 0.30 + 0.70 * succ
    J = 0.5 * succ + 0.5 * step
    return {'J': round(J, 4), 'succ': round(succ, 4), 'step_score': round(step, 4)}

def greedy(cap_mult=3.0, floor_frac=0.0, rnoise=None, chunk=5000.0):
    D = [min(floor_frac * N / 32.0, cap_mult * t['frames']) for t in tasks]
    remain = N - sum(D)
    if remain < 0:
        s = sum(D) / N
        D = [d / s for d in D]
        remain = 0.0
    def marg(i, Dv):
        t = tasks[i]
        r = R[t['diff']] * (rnoise[i] if rnoise else 1.0)
        x = r * Dv / t['frames']
        return (1 - P0[t['diff']]) * r / t['frames'] * math.exp(-x)
    while remain > 1e-6:
        add = min(chunk, remain)
        best, bestv = None, -1.0
        for i, t in enumerate(tasks):
            if D[i] + add <= cap_mult * t['frames'] + 1e-6:
                v = marg(i, D[i])
                if v > bestv:
                    best, bestv = i, v
        if best is None:
            add = min(1000.0, remain)
            for i, t in enumerate(tasks):
                if D[i] + add <= cap_mult * t['frames'] + 1e-6:
                    v = marg(i, D[i])
                    if v > bestv:
                        best, bestv = i, v
            if best is None:
                break
        D[best] += add
        remain -= add
    return D

fpe_all = [t['fpe'] for t in tasks]
# equal episodes per task (resample to 32 equal episode budgets), expressed in frame budget
D_epbal = [N * (t['fpe'] / sum(fpe_all)) for t in tasks]
baselines = {
    'frame_uniform': eval_D([t['frames'] for t in tasks]),
    'task_equal_frames': eval_D([N / 32.0 for t in tasks]),
    'step_equal_frames': eval_D([N * t['k'] / 94.0 for t in tasks]),
    'episode_balanced': eval_D(D_epbal),
}
D_oracle = greedy(cap_mult=3.0, floor_frac=0.5)
oracle = eval_D(D_oracle)
noise_out = {}
random.seed(1)
for eps in [0.1, 0.2, 0.3]:
    Ds = []
    for _ in range(20):
        noise = [max(0.2, 1 + random.gauss(0, eps)) for _ in range(32)]
        Ds.append(greedy(cap_mult=3.0, floor_frac=0.5, rnoise=noise))
    Davg = [sum(D[i] for D in Ds) / len(Ds) for i in range(32)]
    noise_out[str(eps)] = eval_D(Davg)
shares = sorted([(D_oracle[i]/N, D_oracle[i]/tasks[i]['frames'], tasks[i]['tid'],
                  tasks[i]['name'], tasks[i]['diff'], tasks[i]['k'], tasks[i]['frames'])
                 for i in range(32)])
out = {
    'note': 'SYNTHETIC mixture calibration; real archived task metadata, synthetic gain curves; not robot evidence',
    'corpus': {'tasks': 32, 'total_episodes': sum(t['eps'] for t in tasks),
               'total_frames': N, 'hours_at_30fps': round(N/30/3600, 2),
               'frames_per_episode_min': round(min(t['fpe'] for t in tasks), 1),
               'frames_per_episode_max': round(max(t['fpe'] for t in tasks), 1)},
    'baselines': baselines,
    'oracle_floor0.5_cap3': {'metrics': oracle,
        'epoch_multiplier_min': round(shares[0][1], 2),
        'epoch_multiplier_max': round(shares[-1][1], 2),
        'low_shares': shares[:5], 'high_shares': shares[-5:]},
    'noise_robustness_avg_alloc_true_metrics': noise_out,
}
print(json.dumps(out, ensure_ascii=False, indent=2))
with open(os.path.join(base, 'round_v5_distill_mix_results.json'), 'w') as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
