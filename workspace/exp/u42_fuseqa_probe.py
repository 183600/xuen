#!/usr/bin/env python3
"""U42 FuseQA offline probe (2026-12-16).

A. Compile 32 task JSON score_steps into an observability / VQA question bank audit.
B. Audit cross-frame sensor redundancy on cached G1 state rows (first 3000 rows/task).
C. Synthetic fault perturbation probe: channel specialization vs naive fusion.

NOTE: all synthetic perturbations are mechanism checks, not benchmark evidence.
"""
import collections
import glob
import json
import os
import re
import numpy as np

BASE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(BASE, 'duo_rows_cache')
TASKS_ALL = os.path.join(BASE, 'tasks_v2_all.json')

TASKS = ['PlugCharger', 'ZipUp', 'Unlock', 'FoldTowel', 'DisconnectEthernet',
         'PlugInEthernet', 'ArrangePlates', 'FruitCollection']
GROUP_KEYS = {
    'grip': ['left_gripper', 'right_gripper'],
    'ee_base': ['left_ee_pose_gripper_base', 'right_ee_pose_gripper_base'],
    'ee_torso': ['left_ee_pose_gripper_torso', 'right_ee_pose_gripper_torso'],
    'arm': ['left_arm', 'right_arm'],
    'head_torso': ['state_torso', 'state_d435', 'waist_state_joint'],
    'lower': ['lower_body', 'left_leg', 'right_leg'],
}
SCORE_DIMS = {
    'grip': slice(0, 2),
    'ee_base': [0, 1, 2, 6, 7, 8],
    'ee_torso': [0, 1, 2, 6, 7, 8],
    'arm': slice(None),
    'head_torso': slice(None),
    'lower': slice(None),
}
ACT_KEYS = ['left_arm', 'right_arm', 'left_gripper', 'right_gripper',
            'gripper_controls', 'pivot']

KW = {
    'grasp': re.compile(r'抓住|抓起|抓取|夹住|夹起|拿起'),
    'place': re.compile(r'放入|放到|摆正|摆到|挂到|堆叠|放回|收回|装进|装入|收纳'),
    'insert_fine': re.compile(r'插入|插到|拔出|拔起|拉开|拉上|拧动|拧开|盖上|合上|锁上|吸取|注入|倒出|挑出|翻开|折'),
    'semantic_attr': re.compile(r'对应颜色|不夹带|标记位置|最[左右中]|中间|旁边|上边|指定位置|所有|全部|颜色|字母'),
}


def vals(r, prefix, keys):
    out = []
    for k in keys:
        x = r[f'{prefix}.{k}']
        out.extend(x if isinstance(x, list) else [x])
    return out


def load_task(task):
    files = sorted(glob.glob(f'{CACHE}/{task}_*.json'),
                   key=lambda p: int(p.rsplit('_', 1)[1].split('.')[0]))
    rows = []
    for f in files:
        for rr in json.load(open(f))['rows']:
            rows.append(rr['row'])
    eps = collections.OrderedDict()
    for r in rows:
        eps.setdefault(r['episode_index'], []).append(r)
    return {k: sorted(v, key=lambda r: r['frame_index']) for k, v in eps.items()}


def build(seq):
    S = {g: np.array([vals(r, 'observation.state', GROUP_KEYS[g]) for r in seq], float)
         for g in GROUP_KEYS}
    U = np.array([vals(r, 'action', ACT_KEYS) for r in seq], float)
    aL = np.array([r['observation.state.left_gripper'] for r in seq], float)
    aR = np.array([r['observation.state.right_gripper'] for r in seq], float)
    return S, U, aL, aR


def ridge_fit(X, Y, lam=10.0):
    mu = X.mean(0)
    sd = X.std(0)
    sd[sd < 1e-6] = 1.0
    Z = np.hstack([(X - mu) / sd, np.ones((len(X), 1))])
    A = Z.T @ Z + lam * np.eye(Z.shape[1])
    A[-1, -1] -= lam
    w = np.linalg.solve(A, Z.T @ Y)
    return mu, sd, w


def ridge_pred(X, mu, sd, w):
    return np.hstack([(X - mu) / sd, np.ones((len(X), 1))]) @ w


def svec(Z):
    return np.sqrt((Z ** 2).mean(1))


def auc(scores, labels):
    s = np.asarray(scores, float)
    y = np.asarray(labels, bool)
    pos, neg = s[y], s[~y]
    if len(pos) == 0 or len(neg) == 0:
        return float('nan')
    allv = np.concatenate([pos, neg])
    order = allv.argsort()
    ranks = np.empty_like(order, dtype=float)
    ranks[order] = np.arange(1, len(allv) + 1)
    return float((ranks[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2)
                 / (len(pos) * len(neg)))


def observability_audit():
    D = json.load(open(TASKS_ALL))
    step_dist = collections.Counter()
    score_vals = collections.Counter()
    cat = collections.Counter()
    pure_grasp = 0
    needs_vision = 0
    semantic_steps = 0
    per_task = {}
    sample_questions = []
    all_steps = 0
    for slug, v in D.items():
        steps = v['score_steps']
        step_dist[len(steps)] += 1
        task_rows = []
        for s in steps:
            all_steps += 1
            score_vals[s['score']] += 1
            zh = s['zh']
            tags = [k for k, p in KW.items() if p.search(zh)]
            for t in tags:
                cat[t] += 1
            is_grasp = 'grasp' in tags
            is_sem = 'semantic_attr' in tags
            is_vis = any(t in tags for t in ('place', 'insert_fine', 'semantic_attr')) or not is_grasp
            if is_grasp and not is_vis:
                pure_grasp += 1
            if is_vis:
                needs_vision += 1
            if is_sem:
                semantic_steps += 1
            task_rows.append({'zh': zh, 'score': s['score'], 'tags': tags,
                              'state_proxy': is_grasp, 'vision_required': is_vis})
            if len(sample_questions) < 8 and len(task_rows) == 1:
                sample_questions.append({
                    'task_id': v['task_id'], 'slug': slug,
                    'question': f'画面中是否已经完成“{zh}”？',
                    'ambiguous_if_unanswerable': True,
                })
        per_task[slug] = {'task_id': v['task_id'], 'zh_name': v['zh_name'],
                          'n_steps': len(steps), 'steps': task_rows}
    return {
        'n_tasks': len(D), 'n_steps': all_steps,
        'step_count_distribution': dict(sorted(step_dist.items())),
        'score_value_distribution': dict(sorted(score_vals.items())),
        'category_counts': dict(cat),
        'pure_grasp_steps': pure_grasp,
        'vision_required_steps': needs_vision,
        'semantic_attr_steps': semantic_steps,
        'vision_required_share': needs_vision / all_steps,
        'sample_questions': sample_questions,
        'per_task': per_task,
    }


def redundancy_audit(task_list):
    rows = {}
    all_r2_torso = []
    all_resid_p95 = []
    all_group_r2 = {g: [] for g in GROUP_KEYS}
    for task in task_list:
        eps = load_task(task)
        order = sorted(eps)
        test_id = max(order, key=lambda k: len(eps[k]))
        tr_ids = [k for k in order if k != test_id]
        # cross-frame: predict torso-frame EE pose from base-frame EE + torso/waist/d435
        Xtr, Ytr = [], []
        for k in tr_ids:
            for r in eps[k]:
                base = r['observation.state.left_ee_pose_gripper_base'] + r['observation.state.right_ee_pose_gripper_base']
                ts = r['observation.state.state_torso'] + r['observation.state.waist_state_joint'] + r['observation.state.state_d435']
                tt = r['observation.state.left_ee_pose_gripper_torso'] + r['observation.state.right_ee_pose_gripper_torso']
                Xtr.append(base + ts)
                Ytr.append(tt)
        Xtr = np.array(Xtr)
        Ytr = np.array(Ytr)
        mu, sd, w = ridge_fit(Xtr, Ytr, 10.0)
        Xte, Yte = [], []
        for r in eps[test_id]:
            base = r['observation.state.left_ee_pose_gripper_base'] + r['observation.state.right_ee_pose_gripper_base']
            ts = r['observation.state.state_torso'] + r['observation.state.waist_state_joint'] + r['observation.state.state_d435']
            tt = r['observation.state.left_ee_pose_gripper_torso'] + r['observation.state.right_ee_pose_gripper_torso']
            Xte.append(base + ts)
            Yte.append(tt)
        Xte = np.array(Xte)
        Yte = np.array(Yte)
        P = ridge_pred(Xte, mu, sd, w)
        ss_tot = ((Yte - Ytr.mean(0)) ** 2).sum()
        r2 = 1.0 - ((Yte - P) ** 2).sum() / max(ss_tot, 1e-9)
        pos_resid = np.concatenate([(Yte - P)[:, :3], (Yte - P)[:, 6:9]], 1)
        p95 = float(np.quantile(np.linalg.norm(pos_resid, axis=1), 0.95))
        # per-group one-step ridge R2 on test episode
        group_r2 = {}
        for g in GROUP_KEYS:
            Xtr_g, Ytr_g = [], []
            for k in tr_ids:
                S, U, _, _ = build(eps[k])
                X = np.hstack([S[g][:-1], U[:-1]])
                Y = S[g][1:]
                if len(X) > 10:
                    Xtr_g.append(X)
                    Ytr_g.append(Y)
            Xtr_g = np.vstack(Xtr_g)
            Ytr_g = np.vstack(Ytr_g)
            mu_g, sd_g, w_g = ridge_fit(Xtr_g, Ytr_g, 10.0)
            S, U, _, _ = build(eps[test_id])
            Xg = np.hstack([S[g][:-1], U[:-1]])
            Yg = S[g][1:]
            Pg = ridge_pred(Xg, mu_g, sd_g, w_g)
            r2g = 1.0 - ((Yg - Pg) ** 2).sum() / max(((Yg - Ytr_g.mean(0)) ** 2).sum(), 1e-9)
            group_r2[g] = float(r2g)
            all_group_r2[g].append(float(r2g))
        rows[task] = {'test_episode': int(test_id), 'episodes': len(order),
                      'cross_frame_r2': float(r2), 'cross_frame_pos_resid_p95_m': p95,
                      'group_r2': group_r2}
        all_r2_torso.append(float(r2))
        all_resid_p95.append(p95)
    return {
        'tasks': rows,
        'summary': {
            'n_tasks': len(task_list),
            'cross_frame_r2_min': float(np.min(all_r2_torso)),
            'cross_frame_r2_median': float(np.median(all_r2_torso)),
            'cross_frame_pos_resid_p95_m_median': float(np.median(all_resid_p95)),
            'group_r2_median': {g: float(np.median(v)) for g, v in all_group_r2.items()},
        }
    }


def fusion_probe(task_list):
    per_task = {}
    agg = collections.defaultdict(list)
    for task in task_list:
        eps = load_task(task)
        order = sorted(eps)
        test_id = max(order, key=lambda k: len(eps[k]))
        tr_ids = [k for k in order if k != test_id]
        models = {}
        tr_dist = {}
        for g in GROUP_KEYS:
            Xs, Ys = [], []
            for k in tr_ids:
                S, U, _, _ = build(eps[k])
                X = np.hstack([S[g][:-1], U[:-1]])
                Y = S[g][1:]
                if len(X) > 10:
                    Xs.append(X)
                    Ys.append(Y)
            Xtr = np.vstack(Xs)
            Ytr = np.vstack(Ys)
            mu, sd, w = ridge_fit(Xtr, Ytr, 10.0)
            rt = Ytr - ridge_pred(Xtr, mu, sd, w)
            sig = rt.std(0)
            sig[sig < 1e-6] = 1.0
            models[g] = (mu, sd, w, sig)
            # training null distribution of selected-dim residual scores
            rr = (rt / sig)[:, SCORE_DIMS[g]]
            tr_dist[g] = np.sort(svec(rr))
        S, U, aL, aR = build(eps[test_id])
        preds, Ys, sigs = {}, {}, {}
        for g, (mu, sd, w, sig) in models.items():
            X = np.hstack([S[g][:-1], U[:-1]])
            Y = S[g][1:]
            preds[g] = ridge_pred(X, mu, sd, w)
            Ys[g] = Y
            sigs[g] = sig
        uL = U[:-1, 16]
        uR = U[:-1, 17]
        gl = (aL[:-1] < 1.5) & (uL < 5)
        gr = (aR[:-1] < 1.5) & (uR < 5)
        gmask = gl | gr

        def scores(ov=None):
            ov = ov or {}
            ss = {}
            for g in GROUP_KEYS:
                R = (Ys[g] - preds[g]) / sigs[g]
                if g in ov:
                    R = ov[g]
                ss[g] = svec(R[:, SCORE_DIMS[g]])
            return ss

        def pvals(ss):
            ps = {}
            for g in GROUP_KEYS:
                arr = tr_dist[g]
                n = len(arr)
                ps[g] = (n - np.searchsorted(arr, ss[g], side='left') + 1) / (n + 1)
            return ps

        def report(ov, lab):
            ss = scores(ov)
            out = {g: auc(ss[g], lab) for g in GROUP_KEYS}
            out['fusion_mean'] = auc(np.mean([ss[g] for g in GROUP_KEYS], 0), lab)
            out['fusion_max'] = auc(np.max([ss[g] for g in GROUP_KEYS], 0), lab)
            ps = pvals(ss)
            out['fusion_minp'] = auc(-np.log(np.min(np.stack([ps[g] for g in GROUP_KEYS], 0), 0) + 1e-12), lab)
            out['fusion_fisher'] = auc(-np.sum(np.log(np.stack([ps[g] for g in GROUP_KEYS], 0) + 1e-12), 0), lab)
            out['oracle_channel'] = max(auc(ss[g], lab) for g in GROUP_KEYS)
            return out

        # slip: add 0.3 rad? aperture units on closed gripper (synthetic)
        R = (Ys['grip'] - preds['grip']) / sigs['grip']
        R[gl, 0] += 0.3 / sigs['grip'][0]
        R[gr, 1] += 0.3 / sigs['grip'][1]
        slip = report({'grip': R}, gmask)
        # pull: add 1 cm to EE x-dim in both base and torso frames on closed arm
        ov = {}
        for g in ('ee_base', 'ee_torso'):
            R = (Ys[g] - preds[g]) / sigs[g]
            for i in (0, 1, 2):
                R[gl, i] += 0.01 / sigs[g][i]
                R[gr, i + 6] += 0.01 / sigs[g][i + 6]
            ov[g] = R
        pull = report(ov, gmask)
        per_task[task] = {'n_test_frames': int(len(gmask)), 'n_grasp_frames': int(gmask.sum()),
                          'slip': slip, 'pull': pull}
        for fault in ('slip', 'pull'):
            for k, v in per_task[task][fault].items():
                agg[f'{fault}:{k}'].append(v)
    summary = {k: float(np.nanmean(v)) for k, v in agg.items()}
    return {'tasks': per_task, 'summary_mean_auc': summary}


def main():
    out = {
        'probe': 'u42_fuseqa_probe',
        'date': '2026-12-16',
        'note': 'Offline mechanism audit on cached HF demo rows (first 3000 rows/task) + 32 task JSON; synthetic perturbations are not benchmark evidence.',
        'observability': observability_audit(),
        'redundancy': redundancy_audit(TASKS),
        'fusion_probe': fusion_probe(TASKS),
    }
    path = os.path.join(BASE, 'u42_fuseqa_results.json')
    json.dump(out, open(path, 'w'), ensure_ascii=False, indent=2)
    obs = out['observability']
    print('OBS', obs['n_tasks'], 'tasks', obs['n_steps'], 'steps',
          'dist', obs['step_count_distribution'], 'cats', obs['category_counts'],
          'grasp_only', obs['pure_grasp_steps'], 'vision_required', obs['vision_required_steps'],
          'semantic', obs['semantic_attr_steps'])
    print('RED', json.dumps(out['redundancy']['summary'], ensure_ascii=False))
    print('FUSION', json.dumps(out['fusion_probe']['summary_mean_auc'], ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
