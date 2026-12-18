#!/usr/bin/env python3
import json
import os
import urllib.request
from pathlib import Path

import numpy as np

ROOT = Path('/home/runner/work/xuen/xuen/workspace')
OUT = ROOT / 'exp' / 'ub1_data_audit_results.json'
CACHE = Path('/tmp/ubstats')
COLLECTION = Path('/tmp/coll.json')


def fetch_json(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode('utf-8'))


def load_collection():
    if COLLECTION.exists():
        return json.loads(COLLECTION.read_text())
    url = 'https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset'
    return fetch_json(url)


def main():
    coll = load_collection()
    items = coll['items']
    CACHE.mkdir(parents=True, exist_ok=True)
    per_task = {}
    for it in items:
        ds = it['id']
        name = ds.split('/')[-1]
        p = CACHE / f'{name}.json'
        if p.exists():
            stats = json.loads(p.read_text())
        else:
            stats = fetch_json(f'https://huggingface.co/datasets/{ds}/raw/main/meta/stats.json')
            p.write_text(json.dumps(stats))
        pivot_std = np.asarray(stats['action.pivot']['std'], float)
        pivot_min = np.asarray(stats['action.pivot']['min'], float)
        pivot_max = np.asarray(stats['action.pivot']['max'], float)
        waist_std = np.asarray(stats['action.waist_action_joint']['std'], float)
        waist_rng = np.asarray(stats['action.waist_action_joint']['max'], float) - np.asarray(
            stats['action.waist_action_joint']['min'], float)
        waist_mean = np.asarray(stats['action.waist_action_joint']['mean'], float)
        arm_rng_l = np.asarray(stats['action.left_arm']['max'], float) - np.asarray(
            stats['action.left_arm']['min'], float)
        arm_rng_r = np.asarray(stats['action.right_arm']['max'], float) - np.asarray(
            stats['action.right_arm']['min'], float)
        arms_rng = np.r_[arm_rng_l, arm_rng_r]
        lb_rng = np.asarray(stats['action.lower_body']['max'], float) - np.asarray(
            stats['action.lower_body']['min'], float)
        torso_rng = np.asarray(stats['action.action_torso']['max'], float) - np.asarray(
            stats['action.action_torso']['min'], float)
        base_rng = np.asarray(stats['action.base_command']['max'], float) - np.asarray(
            stats['action.base_command']['min'], float)
        valid = np.asarray(stats['observation.state.recomputed_ee_valid']['mean'], float).ravel() if (
            'observation.state.recomputed_ee_valid' in stats) else None
        per_task[name] = {
            'num_rows': int(it['datasetsServerInfo']['numRows']),
            'episodes': int(it['lerobot']['totalEpisodes']),
            'pivot_std': pivot_std.tolist(),
            'pivot_min': pivot_min.tolist(),
            'pivot_max': pivot_max.tolist(),
            'pivot_range': (pivot_max - pivot_min).tolist(),
            'waist_action_std': waist_std.tolist(),
            'waist_action_mean': waist_mean.tolist(),
            'waist_action_range': waist_rng.tolist(),
            'legs_action_max_range': float(lb_rng[:12].max()),
            'arms_action_mean_range': float(arms_rng.mean()),
            'arms_action_max_range': float(arms_rng.max()),
            'waist_to_arms_range_ratio': float(waist_rng.sum() / arms_rng.mean()),
            'torso_action_range': torso_rng.tolist(),
            'base_command_range': base_rng.tolist(),
            'recomputed_ee_valid_mean': float(valid[0]) if valid is not None else None,
        }

    names = sorted(per_task)
    P = np.asarray([per_task[n]['pivot_std'] for n in names])
    W = np.asarray([per_task[n]['waist_action_std'] for n in names])
    A = np.asarray([per_task[n]['arms_action_mean_range'] for n in names])
    R_wa = np.asarray([per_task[n]['waist_to_arms_range_ratio'] for n in names])
    H_rng = np.asarray([per_task[n]['pivot_range'][6] for n in names])
    Y_rng = np.asarray([per_task[n]['pivot_range'][2] for n in names])
    P4_rng = np.asarray([per_task[n]['pivot_range'][4] for n in names])
    legs = np.asarray([per_task[n]['legs_action_max_range'] for n in names])
    valid_means = [per_task[n]['recomputed_ee_valid_mean'] for n in names
                   if per_task[n]['recomputed_ee_valid_mean'] is not None]
    arm_max_rng = np.asarray([per_task[n]['arms_action_max_range'] for n in names])

    def active_count(col, thr=1e-4):
        return int((col > thr).sum())

    summary = {
        'source': 'HuggingFace unitreerobotics/unibot-v1-challenge-dataset meta/stats.json (32 tasks), fetched/cached 2026-12-18; collection metadata: 33,276 episodes, 18,282,246 rows, 169.28 h, 30 fps, G1 Dex1',
        'n_tasks': len(names),
        'total_episodes': int(sum(per_task[n]['episodes'] for n in names)),
        'total_rows': int(sum(per_task[n]['num_rows'] for n in names)),
        'pivot_channel_active_tasks_std_gt_1e-4': {
            'vx': active_count(P[:, 0]),
            'vy': active_count(P[:, 1]),
            'angle_z': active_count(P[:, 2]),
            'pivot_3': active_count(P[:, 3]),
            'pivot_4': active_count(P[:, 4]),
            'pivot_5': active_count(P[:, 5]),
            'height': active_count(P[:, 6]),
        },
        'pivot_std_median': np.median(P, 0).tolist(),
        'pivot_std_max': P.max(0).tolist(),
        'pivot_range_median': {
            'angle_z': float(np.median(Y_rng)),
            'height': float(np.median(H_rng)),
            'pivot_4': float(np.median(P4_rng)),
        },
        'waist_action_std_median': np.median(W, 0).tolist(),
        'waist_action_std_max': W.max(0).tolist(),
        'waist_to_arms_action_range_ratio': {
            'min': float(R_wa.min()), 'median': float(np.median(R_wa)),
            'max': float(R_wa.max()),
        },
        'legs_action_max_range_median': float(np.median(legs)),
        'legs_action_max_range_max': float(legs.max()),
        'arms_action_mean_range_median': float(np.median(A)),
        'arms_action_max_range_median': float(np.median(arm_max_rng)),
        'recomputed_ee_valid_mean_range': (
            [min(valid_means), max(valid_means)] if valid_means else None),
        'pivot_only_strong_task': [n for n in names if per_task[n]['pivot_std'][3] > 0.01],
        'notes': [
            'stats.json q01/q10/q50/q90/q99 are unusable in these files (identical despite nonzero std); only min/max/mean/std used.',
            'pivot_3..5 physical meanings are not defined in the dataset README. Public unifolm-wla action_server_wbc_msgpack_unitree.py maps waist [yaw, roll, pitch] to pivot [yaw, pitch, roll] positions 3..5, but challenge execution-side mapping is unverified.',
            'Aggregate min/max can reflect between-episode posture differences; within-episode motion is much smaller (see exp/ub1_tracking_audit_results.json).',
        ],
    }
    result = {'summary': summary, 'per_task': per_task}
    OUT.write_text(json.dumps(result, indent=2, ensure_ascii=False))
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
