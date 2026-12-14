#!/usr/bin/env python3
"""U22 CRC: Contact-Residual Compliance -- mechanism check on the local
state-only demonstration subset (exp/unibot_states/G1_Dex1_*.npz).

Question: can the CARRIED residual between the commanded EE target (action.*)
and the achieved EE pose (observation.state.*) serve as a sensorless contact /
force proxy that gates a compliant insertion primitive?

MECHANISM check on 12 tasks (proprioception only). NOT benchmark evidence and
NOT a force measurement: in teleoperated demos `action` is a human command, so
the residual mixes servo lag, frame offset and contact. We quantify the
confounds explicitly and test a de-confounded ("whitened") residual.
"""
import numpy as np, glob, os, json

def load_eps(f):
    x = np.load(f, allow_pickle=True)['contig'].item()
    ep = np.asarray(x['episode_index']); fi = np.asarray(x['frame_index'])
    idx, start = [], 0
    for i in range(1, len(ep)):
        if ep[i] != ep[i-1] or fi[i] < fi[i-1]:
            idx.append((start, i)); start = i
    idx.append((start, len(ep)))
    out = []
    for a, b in idx:
        if b - a < 30:
            continue
        for side in ('left', 'right'):
            out.append({
                'a': np.asarray(x[f'action.{side}_ee_pose_gripper_base'])[a:b, :3],
                's': np.asarray(x[f'observation.state.{side}_ee_pose_gripper_base'])[a:b, :3],
                'g': np.asarray(x[f'observation.state.{side}_gripper'])[a:b],
            })
    return out

def win_speed(x, win):
    n = len(x); v = np.zeros(n)
    for t in range(n):
        a, b = max(0, t-win), min(n-1, t+win)
        if b > a:
            v[t] = np.linalg.norm(x[b] - x[a]) / (b - a)
    return v

def auroc(score, lab):
    pos, neg = score[lab], score[~lab]
    if len(pos) == 0 or len(neg) == 0:
        return float('nan')
    allv = np.r_[pos, neg]; order = allv.argsort().argsort()
    r = order[:len(pos)].sum()
    return float((r - len(pos)*(len(pos)-1)/2) / (len(pos)*len(neg)))

def main():
    files = sorted(glob.glob(os.path.join(os.path.dirname(__file__),
                                          'unibot_states', 'G1_Dex1_*.npz')))
    rows, P_e, P_w, P_lab, P_va = {}, [], [], [], []
    all_bias = []
    for f in files:
        task = os.path.basename(f)[8:-4]
        E, VC, VA, GC = [], [], [], []
        for d in load_eps(f):
            a, s = d['a'], d['s']
            n = min(len(a), len(s)); a, s = a[:n], s[:n]
            va = win_speed(s, 5); vc = win_speed(a, 5)
            e = np.linalg.norm(a - s, axis=1)
            all_bias.append((a - s).mean(0))
            E.append(e[1:]); VC.append(vc[1:]); VA.append(va[1:]); GC.append(d['g'][1:])
        E = np.concatenate(E); VC = np.concatenate(VC); VA = np.concatenate(VA)
        GC = np.concatenate(GC)

        vc_hi = np.percentile(VC, 75)
        stall = (VC > vc_hi) & (VA < 0.25 * VC) & (VA < 1.5e-3)
        free = (VC > vc_hi) & (VA > 0.75 * VC)
        if free.sum() < 30:
            free = VA > np.percentile(VA, 75)

        # free-space residual model e ~ 1 + vc + va ; whitened residual
        X = np.c_[np.ones(free.sum()), VC[free], VA[free]]
        beta, *_ = np.linalg.lstsq(X, E[free], rcond=None)
        wh = np.abs(E - (beta[0] + beta[1]*VC + beta[2]*VA))

        # operating point: tau at 97.5th pct of whitened residual on free frames
        tau = np.percentile(wh[free], 97.5)
        rec = float((wh[stall] > tau).mean()) if stall.any() else float('nan')
        fpr = float((wh[free] > tau).mean())

        rows[task] = {
            'frames': int(len(E)),
            'e_p50_mm': round(float(np.median(E))*1e3, 2),
            'e_p95_mm': round(float(np.percentile(E, 95))*1e3, 2),
            'stall_frac': round(float(stall.mean()), 4),
            'auroc_raw': round(auroc(E, stall), 3),
            'auroc_whiten': round(auroc(wh, stall), 3),
            'tau_mm': round(float(tau)*1e3, 2),
            'recall_at_tau': round(rec, 3) if not np.isnan(rec) else None,
            'fpr_free': round(fpr, 4),
            'corr_e_va': round(float(np.corrcoef(E, VA)[0, 1]), 3),
        }
        P_e.append(E); P_w.append(wh); P_lab.append(stall); P_va.append(VA)

    P_e = np.concatenate(P_e); P_w = np.concatenate(P_w)
    P_lab = np.concatenate(P_lab); P_va = np.concatenate(P_va)
    bias = np.mean(all_bias, axis=0)
    # variance of raw residual explained by measured speed (linear)
    Xs = np.c_[np.ones(len(P_e)), P_va]
    bs, *_ = np.linalg.lstsq(Xs, P_e, rcond=None)
    pred = Xs @ bs
    r2 = 1 - ((P_e - pred)**2).sum() / ((P_e - P_e.mean())**2).sum()

    tau = np.percentile(P_w[~P_lab], 97.5)
    out = {
        'note': 'mechanism check on 12 tasks, proprioception-only, NOT benchmark evidence',
        'pooled': {
            'frames': int(len(P_e)),
            'stall_frac': round(float(P_lab.mean()), 4),
            'auroc_raw': round(auroc(P_e, P_lab), 3),
            'auroc_whiten': round(auroc(P_w, P_lab), 3),
            'bias_xyz_mm': [round(float(v)*1e3, 2) for v in bias],
            'r2_e_on_speed': round(float(r2), 3),
            'tau_mm': round(float(tau)*1e3, 2),
            'recall_at_tau': round(float((P_w[P_lab] > tau).mean()), 3),
            'fpr_free': round(float((P_w[~P_lab] > tau).mean()), 4),
        },
        'rank_by_p95_residual': [(t, r['e_p95_mm'], r['stall_frac'])
                                 for t, r in sorted(rows.items(),
                                                    key=lambda kv: -kv[1]['e_p95_mm'])],
        'per_task': rows,
    }
    with open(os.path.join(os.path.dirname(__file__),
                           'u22_compliance_results.json'), 'w') as fh:
        json.dump(out, fh, indent=1)
    print(json.dumps(out['pooled'], indent=1))
    print()
    for t, r in rows.items():
        print(f"{t:20s} e50={r['e_p50_mm']:5.1f} e95={r['e_p95_mm']:5.1f} "
              f"stall={r['stall_frac']*100:4.1f}% AUROCraw={r['auroc_raw']:5.2f} "
              f"AUROCwh={r['auroc_whiten']:5.2f} corrEva={r['corr_e_va']:5.2f}")

if __name__ == '__main__':
    main()
