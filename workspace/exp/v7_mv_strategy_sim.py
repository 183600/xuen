import json, glob, os, math, statistics, random

BASE = '/home/runner/work/xuen/xuen/workspace/rounds/unibot_r4_intel'
INFOS = sorted(glob.glob(BASE + '/info/*.json'))

def cam_stats():
    rows = []
    for p in INFOS:
        d = json.load(open(p))
        cp = d['camera_params']; hs = cp['head_stereo']
        kl, kr = hs['camera_matrix_left'], hs['camera_matrix_right']
        fx = (kl[0][0] + kr[0][0]) / 2.0
        fy = (kl[1][1] + kr[1][1]) / 2.0
        base = abs(hs['T'][0])
        wl = cp['wrist_left']['color']['camera_matrix']
        wr = cp['wrist_right']['color']['camera_matrix']
        wfx = (wl[0][0] + wr[0][0]) / 2.0
        wfy = (wl[1][1] + wr[1][1]) / 2.0
        rows.append(dict(task=os.path.basename(p)[:-5], fx=fx, fy=fy, base_mm=base,
                         wfx=wfx, wfy=wfy, eps=d['total_episodes'],
                         frames=d['total_frames'], fps=d['fps'],
                         avg_dur_s=d['total_frames'] / d['total_episodes'] / d['fps']))
    def summ(k):
        v = [r[k] for r in rows]
        return dict(min=min(v), median=statistics.median(v), mean=statistics.mean(v), max=max(v))
    summ_all = {k: summ(k) for k in ['fx','fy','base_mm','wfx','wfy','avg_dur_s','eps']}
    # FOV using horizontal width 640
    for r in rows:
        r['head_fov_deg'] = math.degrees(2 * math.atan(320.0 / r['fx']))
        r['wrist_fov_deg'] = math.degrees(2 * math.atan(320.0 / r['wfx']))
        r['head_depth_cm_per_disp_px_0p5'] = (0.5**2) / (r['fx'] * r['base_mm']/1000.0) * 100.0
        r['head_depth_cm_per_disp_px_1p0'] = (1.0**2) / (r['fx'] * r['base_mm']/1000.0) * 100.0
        r['head_px_mm_0p5'] = 0.5 / r['fx'] * 1000.0
        r['wrist_px_mm_0p5'] = 0.5 / r['wfx'] * 1000.0
    # aggregated depth error at fixed distances using median camera
    med_fx = summ_all['fx']['median']; med_base = summ_all['base_mm']['median']
    depth_error = {}
    for z in [0.3, 0.5, 0.8, 1.0]:
        disp = (med_fx * (med_base/1000.0)) / z
        cm_per_disp_px = (z*z) / (med_fx * (med_base/1000.0)) * 100.0
        depth_error[str(z)] = dict(disparity_px=round(disp,2),
                                   cm_per_disp_px=round(cm_per_disp_px,3),
                                   cm_per_disp_px_half_resize=round(cm_per_disp_px*2,3))
    return rows, summ_all, depth_error

def main():
    rows, summ_all, depth_error = cam_stats()
    prof = json.load(open(BASE + '/profile_summary.json'))
    trows = prof['task_rows']
    dur = sorted(r['avg_dur_s'] for r in trows)
    stats = {
        'source': 'workspace/rounds/unibot_r4_intel/info/*.json + profile_summary.json',
        'n_tasks': len(trows),
        'episodes_total': sum(r['eps'] for r in trows),
        'avg_dur_s': dict(min=dur[0], median=statistics.median(dur), mean=statistics.mean(dur), max=dur[-1]),
        'budget_180s_over_max_avg': 180.0 / dur[-1],
        'camera_summary': summ_all,
        'device_geometry': depth_error,
        'head_fov_deg_range': [min(r['head_fov_deg'] for r in rows), max(r['head_fov_deg'] for r in rows)],
        'wrist_fov_deg_range': [min(r['wrist_fov_deg'] for r in rows), max(r['wrist_fov_deg'] for r in rows)],
        'robot_types': sorted(set(json.load(open(p)).get('robot_type') for p in INFOS)),
    }
    # exact weighting of official 32-task x 5-class x 2-trial protocol
    weights = {
        'total_episodes': 32*5*2,
        'one_class_share_of_task': 2/10,
        'one_task_share_of_mean': 1/32,
        'one_trial_share_of_overall': 1/320,
        'one_class_two_trials_share_of_overall': 2/320,
    }
    # binomial SE for n=2,10,320 at p=0.5 and 0.8
    se = {}
    for p in [0.5, 0.8]:
        for n in [2, 10, 320]:
            se[f'p{p}_n{n}'] = round(math.sqrt(p*(1-p)/n), 4)
    # Monte Carlo: paired vs unpaired evaluation of A vs B, true delta 5pp on p=0.5,
    # 320 trials (32 tasks x 10); class-structured correlation ignored here; report P(select B)
    rng = random.Random(20261224)
    pA, pB = 0.50, 0.55
    N = 320; reps = 5000
    unpaired_win = 0
    paired_win = 0
    # paired: same latent uniform per episode, B flips only if u<pB (coupling); unpaired independent
    for _ in range(reps):
        a = sum(rng.random() < pA for _ in range(N))
        b = sum(rng.random() < pB for _ in range(N))
        unpaired_win += (b > a) + 0.5*(b == a)
        pa = sum(rng.random() < pA for _ in range(N))
        u = [rng.random() for _ in range(N)]
        # same latents for both policies: A succeeds u<pA; B succeeds u<pB (nested/coupled)
        a2 = sum(x < pA for x in u)
        b2 = sum(x < pB for x in u)
        paired_win += (b2 > a2) + 0.5*(b2 == a2)
    eval_sim = {
        'assumption': 'pA=0.50, pB=0.55, 320 trials, independent binomial vs nested paired (same latent scenes); ignores within-task correlation',
        'p_select_B_unpaired': round(unpaired_win/reps, 4),
        'p_select_B_paired': round(paired_win/reps, 4),
        'se_binomial': se,
        'weights': weights,
    }
    # class-risk example: A per-class p=0.7 all; B mean-improved: 0.78 on 4 classes, 0.40 on 1 class
    # official mean = average of 5 classes; CVaR/min class = min class
    ex = {
        'A_class_p': [0.70]*5,
        'B_class_p': [0.78,0.78,0.78,0.78,0.40],
        'A_mean': 0.70,
        'B_mean': round(sum([0.78]*4+[0.40])/5, 3),
        'A_min': 0.70,
        'B_min': 0.40,
        'interpretation': 'B raises class-average from 0.700 to 0.704 (+0.4pp) while dropping worst-class success by 30pp (0.70->0.40); if 5 classes are equally weighted 2 trials each, a single bad class costs 20% of that task.'
    }
    out = {'stats': stats, 'evaluation': eval_sim, 'class_risk_example': ex}
    json.dump(out, open('/home/runner/work/xuen/xuen/workspace/exp/v7_mv_strategy_sim_results.json','w'), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    main()
