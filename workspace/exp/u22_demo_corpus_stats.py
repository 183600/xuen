#!/usr/bin/env python3
"""U22 demo-corpus statistics from local state subset (exp/unibot_states/G1_Dex1_*.npz).
State-only proxies (no video). Mechanism check, NOT benchmark evidence."""
import numpy as np, glob, os, json

def ee_speed(p):
    return np.linalg.norm(np.diff(p[:, :3], axis=0), axis=1)

def rev_mask(p, win=15):
    v = np.diff(p[:, :3], axis=0)
    net = np.zeros_like(v)
    for i in range(len(v)):
        a, b = max(0, i - win), min(len(v), i + win + 1)
        net[i] = (p[b] - p[a])[:3]
    return (v * net).sum(1) < -1e-6

def main():
    files = sorted(glob.glob(os.path.join(os.path.dirname(__file__), 'unibot_states', 'G1_Dex1_*.npz')))
    per, speeds, total, slow, closed_slow, rev, rev_closed = {}, [], 0, 0, 0, 0, 0
    n_eps = 0
    for f in files:
        x = np.load(f, allow_pickle=True)['contig'].item()
        sL = ee_speed(x['observation.state.left_ee_pose_gripper_base'])
        sR = ee_speed(x['observation.state.right_ee_pose_gripper_base'])
        s = np.maximum(sL, sR)
        gl, gr = x['observation.state.left_gripper'], x['observation.state.right_gripper']
        closed = ((gl > np.median(gl)) | (gr > np.median(gr)))[:-1]
        slowm = s < 5e-4
        rm = rev_mask(x['observation.state.left_ee_pose_gripper_base']) | rev_mask(x['observation.state.right_ee_pose_gripper_base'])
        n = len(s); total += n
        slow += int(slowm.sum()); closed_slow += int((slowm & closed).sum())
        rev += int(rm.sum()); rev_closed += int((rm & closed).sum())
        speeds.append(s)
        e = len(np.unique(x['episode_index'])); n_eps += e
        per[os.path.basename(f).replace('G1_Dex1_', '').replace('.npz', '')] = {
            'episodes': e, 'frames': n,
            'speed_p50_mm': round(float(np.median(s)) * 1e3, 3),
            'speed_p90_mm': round(float(np.quantile(s, .9)) * 1e3, 3),
            'reversal_frac': round(float(rm.mean()), 4),
        }
    sa = np.concatenate(speeds)
    summary = {
        'tasks': len(files), 'episodes': n_eps, 'frames': total,
        'frac_slow_below_0.5mm': round(slow / total, 4),
        'frac_slow_and_gripper_closed': round(closed_slow / total, 4),
        'frac_reversal_frames': round(rev / total, 4),
        'frac_reversal_and_gripper_closed': round(rev_closed / total, 4),
        'speed_quantiles_mm': {str(q): round(float(np.quantile(sa, q)) * 1e3, 3)
                               for q in (0.1, 0.25, 0.5, 0.75, 0.9, 0.99)},
    }
    out = {'source': 'exp/unibot_states/G1_Dex1_*.npz (local state subset)',
           'note': 'state-only proxies; mechanism check, not benchmark evidence',
           'summary': summary, 'per_task': per}
    with open(os.path.join(os.path.dirname(__file__), 'u22_demo_corpus_stats.json'), 'w') as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
    print(json.dumps(summary, indent=1, ensure_ascii=False))

if __name__ == '__main__':
    main()
