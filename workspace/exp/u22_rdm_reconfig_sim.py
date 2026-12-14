#!/usr/bin/env python3
"""U22 RDM: Reconfigurable Demonstration Machine -- mechanism check.

Mine discrete configuration modes + reconfiguration transitions from the local
state-only demonstration subset (exp/unibot_states/G1_Dex1_*.npz).
MECHANISM check on 19 episodes; NOT benchmark evidence. Proprioception only."""
import numpy as np, glob, os, json, collections

TAU_G = 2.5
MOVE = 1e-3
WIN = 15
EPS = 1e-9

def load_eps(f):
    x = np.load(f, allow_pickle=True)['contig'].item()
    ep = np.asarray(x['episode_index']); fi = np.asarray(x['frame_index'])
    idx, start = [], 0
    for i in range(1, len(ep)):
        if ep[i] != ep[i-1] or fi[i] < fi[i-1]:
            idx.append((start, i)); start = i
    idx.append((start, len(ep)))
    return [{k: np.asarray(v)[a:b] for k, v in x.items()}
            for a, b in idx if b - a >= 30]

def active_label(d):
    pL = d['observation.state.left_ee_pose_gripper_base']
    pR = d['observation.state.right_ee_pose_gripper_base']
    n = len(pL); raw = []
    for t in range(n):
        a, b = max(0, t-WIN), min(n, t+WIN+1)
        dL = np.linalg.norm(pL[b-1, :3] - pL[a, :3])
        dR = np.linalg.norm(pR[b-1, :3] - pR[a, :3])
        if dL < MOVE and dR < MOVE: raw.append('I')
        else:
            r = dL/(dR+EPS)
            if 0.6 <= r <= 1.67 and dL >= MOVE and dR >= MOVE: raw.append('B')
            else: raw.append('L' if dL > dR else 'R')
    lab = np.array(raw); sm = lab.copy()
    for t in range(n):
        a, b = max(0, t-WIN), min(n, t+WIN+1)
        sm[t] = collections.Counter(lab[a:b]).most_common(1)[0][0]
    return sm

def grippers(d):
    return np.asarray(d['observation.state.left_gripper']), np.asarray(d['observation.state.right_gripper'])

def kmeans(X, K, iters=40, seed=0):
    rng = np.random.default_rng(seed); n = len(X)
    C = [X[rng.integers(n)]]
    for _ in range(1, K):
        dist = np.min(((X[:, None, :] - np.array(C)[None])**2).sum(-1), axis=1)
        C.append(X[rng.choice(n, p=dist/(dist.sum()+EPS))])
    C = np.array(C)
    for _ in range(iters):
        D = ((X[:, None, :] - C[None])**2).sum(-1); a = D.argmin(1)
        newC = np.array([X[a == k].mean(0) if (a == k).any() else C[k] for k in range(K)])
        if np.allclose(newC, C): break
        C = newC
    D = ((X[:, None, :] - C[None])**2).sum(-1); a = D.argmin(1)
    return a, D[np.arange(n), a].sum(), C

def main():
    files = sorted(glob.glob(os.path.join(os.path.dirname(__file__), 'unibot_states', 'G1_Dex1_*.npz')))
    eps = [(os.path.basename(f)[8:-4], d) for f in files for d in load_eps(f)]
    print(f"episodes={len(eps)} frames={sum(len(d['episode_index']) for _,d in eps)}")

    alabels, gl_all, gr_all, feats, ep_of, tasksused = [], [], [], [], [], []
    for ei, (task, d) in enumerate(eps):
        sm = active_label(d); gl, gr = grippers(d)
        feats.extend(np.c_[d['observation.state.left_arm'], d['observation.state.right_arm'],
                           d['observation.state.waist_state_joint']])
        alabels.extend(sm.tolist()); gl_all.extend(gl.tolist()); gr_all.extend(gr.tolist())
        ep_of.extend([ei]*len(sm)); tasksused.append(task)
    alabels = np.array(alabels); gl_all = np.array(gl_all); gr_all = np.array(gr_all)
    feats = np.array(feats); ep_of = np.array(ep_of)
    holdL = gl_all > TAU_G; holdR = gr_all > TAU_G; holdany = holdL | holdR
    print("holding any frac", round(float(holdany.mean()),3), " L", round(float(holdL.mean()),3), " R", round(float(holdR.mean()),3))

    # --- decompose reconfiguration events ---
    arm_only = grasp_only = both = total = 0
    per_ep_arm = []
    # load-bearing arm-role switches: outgoing active arm's gripper closed
    out_load = out_free = in_load = in_free = 0
    handoff = 0
    for ei in range(len(eps)):
        m = ep_of == ei; la = alabels[m]; hL = holdL[m]; hR = holdR[m]
        ae = 0
        for t in range(len(la)-1):
            ca = la[t] != la[t+1]; cg = (hL[t] != hL[t+1]) or (hR[t] != hR[t+1])
            if not (ca or cg): continue
            total += 1
            if ca and cg: both += 1
            elif ca: arm_only += 1
            elif cg: grasp_only += 1
            if ca:
                ae += 1
                old, new = la[t], la[t+1]
                # outgoing arm's holding state
                if old == 'L': o_hold = hL[t]
                elif old == 'R': o_hold = hR[t]
                elif old == 'B': o_hold = hL[t] and hR[t]
                else: o_hold = False
                if new == 'L': n_hold = hL[t]
                elif new == 'R': n_hold = hR[t]
                elif new == 'B': n_hold = hL[t] and hR[t]
                else: n_hold = False
                out_load += int(o_hold); out_free += int(not o_hold)
                in_load += int(n_hold); in_free += int(not n_hold)
                if o_hold and n_hold: handoff += 1
        per_ep_arm.append(ae)
    arm_tot = out_load + out_free
    print(f"\nreconfig events total={total}: arm-role={arm_only} grasp-toggle={grasp_only} both={both}")
    print(f"arm-role switches/episode mean={np.mean(per_ep_arm):.2f} median={np.median(per_ep_arm):.0f} max={max(per_ep_arm)}")
    print(f"outgoing arm under load={out_load}/{arm_tot} = {out_load/max(1,arm_tot):.3f}")
    print(f"incoming arm under load={in_load}/{arm_tot} = {in_load/max(1,arm_tot):.3f}")
    print(f"handoff (both under load)={handoff}/{arm_tot} = {handoff/max(1,arm_tot):.3f}")

    # --- posture inventory ---
    mu = feats.mean(0); sd = feats.std(0) + EPS; Z = (feats - mu)/sd
    total_ss = ((Z - Z.mean(0))**2).sum()
    ep_task = np.array(tasksused)[ep_of]
    print("\nK  var_exp  resid_rad  posture_dwell  arm_sw/ep  switch_with_posture_change  task_reuse")
    kres = {}
    for K in [2,3,4,6,8,12,16]:
        a, inertia, C = kmeans(Z, K, seed=0)
        ve = 1 - inertia/total_ss
        Corig = C*sd + mu
        resid = np.sqrt(((feats - Corig[a])**2).sum(1)/feats.shape[1])
        dwells = []; sw = 0; coincide = 0
        for ei in range(len(eps)):
            m = ep_of == ei; aa = a[m]; la = alabels[m]; s = 0
            for t in range(len(aa)-1):
                if la[t] != la[t+1]:
                    sw += 1
                    if aa[t] != aa[t+1]: coincide += 1
            for j in range(1, len(aa)+1):
                if j == len(aa) or aa[j] != aa[s]:
                    dwells.append(j-s); s = j
        per_ct = [len(set(ep_task[a == k])) for k in range(K)]
        reuse = float(np.mean(per_ct))
        print(f"{K:2d} {ve*100:5.1f}%  {np.mean(resid):.3f}    {np.mean(dwells):6.1f}      {sw/len(eps):5.2f}        {coincide/max(1,sw):.3f}                 {reuse:.2f}")
        kres[K] = dict(var_explained=round(float(ve),4), residual_rad=round(float(np.mean(resid)),4),
                       posture_dwell=round(float(np.mean(dwells)),2), arm_sw_per_ep=round(float(sw/len(eps)),3),
                       switch_posture_coincide=round(float(coincide/max(1,sw)),3), task_reuse=round(reuse,3),
                       cluster_task_counts=per_ct)

    # --- Markov: predict next DISTINCT coordination mode ---
    ckeys = sorted(set(zip(alabels.tolist(), holdany.tolist())))
    cidx = {k:i for i,k in enumerate(ckeys)}
    coord = np.array([cidx[(l,h)] for l,h in zip(alabels.tolist(), holdany.tolist())])
    ncls = len(ckeys); T = np.zeros((ncls,ncls))
    for t in range(len(coord)-1):
        if ep_of[t] == ep_of[t+1]: T[coord[t], coord[t+1]] += 1
    ntr = mk = base = 0; marg = np.bincount(coord, minlength=ncls).astype(float)
    for t in range(len(coord)-1):
        if ep_of[t] != ep_of[t+1] or coord[t] == coord[t+1]: continue
        ntr += 1
        row = T[coord[t]].copy(); row[coord[t]] = -1
        mk += int(row.argmax() == coord[t+1])
        mm = marg.copy(); mm[coord[t]] = -1
        base += int(mm.argmax() == coord[t+1])
    print(f"\nnext-mode acc at reconf boundaries: Markov={mk/max(1,ntr):.3f} vs global-frequency={base/max(1,ntr):.3f} (n={ntr})")

    out = dict(episodes=len(eps), frames=int(len(coord)),
        holding_frac=dict(any=round(float(holdany.mean()),3), left=round(float(holdL.mean()),3), right=round(float(holdR.mean()),3)),
        reconfig_events=dict(total=total, arm_role=arm_only, grasp_toggle=grasp_only, both=both),
        arm_switches_per_ep=dict(mean=round(float(np.mean(per_ep_arm)),3), median=float(np.median(per_ep_arm)), max=int(max(per_ep_arm))),
        switch_load=dict(outgoing_under_load=out_load, incoming_under_load=in_load, handoff=handoff, n=arm_tot,
                         outgoing_load_frac=round(out_load/max(1,arm_tot),3), handoff_frac=round(handoff/max(1,arm_tot),3)),
        posture_inventory=kres,
        reconf_markov_acc=round(mk/max(1,ntr),3), reconf_global_acc=round(base/max(1,ntr),3), n_transitions=int(ntr),
        note="state-only mechanism check on 19 episodes; NOT benchmark evidence")
    with open(os.path.join(os.path.dirname(__file__), 'u22_rdm_reconfig_results.json'), 'w') as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print("\nsaved exp/u22_rdm_reconfig_results.json")

def extra_stats():
    """Role dwell timing + example transcripts (appended analysis)."""
    files = sorted(glob.glob(os.path.join(os.path.dirname(__file__), 'unibot_states', 'G1_Dex1_*.npz')))
    all_dwell = []; modes_per_ep = []; transcripts = {}
    for f in files:
        task = os.path.basename(f)[8:-4]
        for d in load_eps(f):
            la = active_label(d); gl = np.asarray(d['observation.state.left_gripper']); gr = np.asarray(d['observation.state.right_gripper'])
            h = (gl > TAU_G) | (gr > TAU_G)
            modes = np.array([f"{a}{'+h' if b else 'o'}" for a, b in zip(la.tolist(), h.tolist())])
            modes_per_ep.append(len(set(modes.tolist())))
            s = 0
            for j in range(1, len(la)+1):
                if j == len(la) or la[j] != la[s]:
                    all_dwell.append(j-s); s = j
            rle = []; s = 0
            for j in range(1, len(modes)+1):
                if j == len(modes) or modes[j] != modes[s]:
                    rle.append((modes[s], j-s)); s = j
            if task not in transcripts:
                transcripts[task] = rle[:14]
    ad = np.array(all_dwell)
    return dict(role_dwell_frames=dict(mean=round(float(ad.mean()),2), median=float(np.median(ad)),
                                       p10=float(np.percentile(ad,10)), p90=float(np.percentile(ad,90))),
                role_dwell_sec=dict(mean=round(float(ad.mean()/30),3), median=round(float(np.median(ad)/30),3)),
                modes_per_episode=round(float(np.mean(modes_per_ep)),3),
                transcripts={k: v for k, v in transcripts.items()})

if __name__ == '__main__':
    main()
    p = os.path.join(os.path.dirname(__file__), 'u22_rdm_reconfig_results.json')
    with open(p) as fh:
        data = json.load(fh)
    data['timing_and_examples'] = extra_stats()
    with open(p, 'w') as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
