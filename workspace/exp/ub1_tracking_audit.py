#!/usr/bin/env python3
import glob
import json
import os
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

ROOT = Path('/home/runner/work/xuen/xuen/workspace')
STATES = ROOT / 'exp' / 'unibot_states'
OUT = ROOT / 'exp' / 'ub1_tracking_audit_results.json'


def ee_errors(action, state, lag):
    if lag > 0:
        a = action[:-lag]
        s = state[lag:]
    else:
        a = action
        s = state
    dp = np.linalg.norm(a[:, :3] - s[:, :3], axis=1)
    ra = R.from_euler('xyz', a[:, 3:6])
    rs = R.from_euler('xyz', s[:, 3:6])
    dr = np.degrees((ra.inv() * rs).magnitude())
    return {
        'pos_rmse_mm': float(1000 * np.sqrt(np.mean(dp ** 2))),
        'pos_median_mm': float(1000 * np.median(dp)),
        'pos_p95_mm': float(1000 * np.percentile(dp, 95)),
        'rot_rmse_deg': float(np.sqrt(np.mean(dr ** 2))),
        'rot_median_deg': float(np.median(dr)),
        'rot_p95_deg': float(np.percentile(dr, 95)),
    }


def summarize_segment(seg):
    out = {}
    for lag in range(5):
        out[f'lag_{lag}'] = {}
        for side in ('left', 'right'):
            a = np.asarray(seg[f'action.{side}_ee_pose_gripper_base'], float)
            s = np.asarray(seg[f'observation.state.{side}_ee_pose_gripper_base'], float)
            out[f'lag_{lag}'][side] = ee_errors(a, s, lag)
    w = np.asarray(seg['observation.state.waist_state_joint'], float)
    torso = np.asarray(seg['observation.state.state_torso'], float)
    lb = np.asarray(seg['observation.state.lower_body'], float)
    arm_l = np.asarray(seg['observation.state.left_arm'], float)
    arm_r = np.asarray(seg['observation.state.right_arm'], float)
    arms = np.c_[arm_l, arm_r]
    w_rng = w.max(0) - w.min(0)
    arm_rng = arms.max(0) - arms.min(0)
    torso_rng = torso.max(0) - torso.min(0)
    leg_rng = lb[:, :12].max(0) - lb[:, :12].min(0)
    out['ranges'] = {
        'waist_rad': w_rng.tolist(),
        'torso_xyz_rpy': torso_rng.tolist(),
        'legs_max_rad': float(leg_rng.max()),
        'arms_mean_rad': float(arm_rng.mean()),
        'arms_max_rad': float(arm_rng.max()),
        'waist_sum_over_arms_mean': float(w_rng.sum() / arm_rng.mean()),
    }
    out['n_unique_episodes'] = int(len(np.unique(seg['episode_index'])))
    out['n_frames'] = int(len(w))
    return out


def main():
    results = {}
    all_best = []
    all_lag = {0: [], 1: [], 2: [], 3: [], 4: []}
    all_ratio = []
    all_waist_rng = []
    all_arm_rng = []
    for f in sorted(glob.glob(str(STATES / '*.npz'))):
        name = os.path.basename(f)[:-4]
        data = np.load(f, allow_pickle=True)
        task = {}
        for split in ('random', 'contig'):
            seg = data[split].item()
            res = summarize_segment(seg)
            if split == 'contig':
                for lag in range(5):
                    for side in ('left', 'right'):
                        all_lag[lag].append(res[f'lag_{lag}'][side]['pos_rmse_mm'])
                # Find best lag per side by RMSE.
                best = {}
                for side in ('left', 'right'):
                    errs = [res[f'lag_{l}'][side]['pos_rmse_mm'] for l in range(5)]
                    best_lag = int(np.argmin(errs))
                    best[side] = {'lag': best_lag, 'rmse_mm': errs[best_lag]}
                    all_best.append(best_lag)
                res['best_lag_per_side'] = best
                all_ratio.append(res['ranges']['waist_sum_over_arms_mean'])
                all_waist_rng.append(sum(res['ranges']['waist_rad']))
                all_arm_rng.append(res['ranges']['arms_mean_rad'])
            task[split] = res
        results[name] = task
    summary = {
        'source': 'exp/unibot_states/*.npz: 12 tasks x (1000 shuffled + 800 contiguous frames from HF datasets-server rows, action/state fields for EE, grippers, arms/lower_body/waist/torso)',
        'n_tasks': len(results),
        'ee_target_state_error_rmse_mm_median_across_tasks_contig': {
            f'lag_{lag}': float(np.median(all_lag[lag])) for lag in range(5)
        },
        'best_lag_histogram_per_arm': {str(k): int(np.sum(np.asarray(all_best) == k)) for k in range(5)},
        'contig_waist_range_sum_median_rad': float(np.median(all_waist_rng)),
        'contig_waist_range_sum_range_rad': [float(min(all_waist_rng)), float(max(all_waist_rng))],
        'contig_arms_mean_range_median_rad': float(np.median(all_arm_rng)),
        'contig_waist_to_arms_range_ratio_median': float(np.median(all_ratio)),
    }
    out = {'summary': summary, 'per_task': results}
    OUT.write_text(json.dumps(out, indent=2, ensure_ascii=False))
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
