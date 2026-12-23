import numpy as np, json
rng = np.random.default_rng(0)

# ---------- Sim 1: need belief + active inquiry ----------
# z = (distance_idx, speed_idx) in {0,1}^2
profiles = [(d, v) for d in (0,1) for v in (0,1)]
nZ = 4
# behavior observation: two noisy bits per step, accuracy 0.72
def update_belief(b, obs, acc):
    # obs = (d_bit, v_bit)
    new = b.copy()
    for zi,(d,v) in enumerate(profiles):
        p = (acc if d==obs[0] else 1-acc) * (acc if v==obs[1] else 1-acc)
        new[zi] *= p
    return new / new.sum()

def H(b):
    b = np.clip(b, 1e-12, 1)
    return -np.sum(b*np.log2(b))

def sim_inquiry(T=6, n=4000, budget=2, cost_thresh=0.22, p_clean=0.95, p_beh=0.72):
    ent_pass=[]; acc_pass=[]; ent_act=[]; acc_act=[]; qs=[]
    for _ in range(n):
        z = rng.integers(nZ)
        zd, zv = profiles[z]
        b = np.ones(nZ)/nZ
        b2 = b.copy(); asked=0
        for t in range(T):
            # behavior signal about each dim
            obs = (zd if rng.random()<p_beh else 1-zd, zv if rng.random()<p_beh else 1-zv)
            b = update_belief(b, obs, p_beh)
            b2 = update_belief(b2, obs, p_beh)
            # active query: if entropy high and VOI > cost and budget
            if H(b2) > 0.9 and asked < budget:
                # VOI approx: expected entropy reduction from clean query
                # sample query target by max marginal uncertainty
                qd = zd if rng.random()<p_clean else 1-zd
                qv = zv if rng.random()<p_clean else 1-zv
                # only query most uncertain dim
                marg_d = 0 if b2[0]+b2[1] > 0.5 else 1
                # cleaner: generate clean obs on both dims (full query)
                b2 = update_belief(b2, (qd,qv), p_clean)
                asked += 1
        ent_pass.append(H(b)); acc_pass.append(b.argmax()==z)
        ent_act.append(H(b2)); acc_act.append(b2.argmax()==z); qs.append(asked)
    return dict(passive_entropy=float(np.mean(ent_pass)), passive_acc=float(np.mean(acc_pass)),
                active_entropy=float(np.mean(ent_act)), active_acc=float(np.mean(acc_act)),
                avg_queries=float(np.mean(qs)), budget=budget)

# ---------- Sim 2: potential-based shaping invariance (gridworld) ----------
def gridworld_shaping(N=5, gamma=0.9, seed=1):
    rg = np.random.default_rng(seed)
    nS=N*N
    goal=nS-1
    # deterministic moves with 0.1 slip to random neighbor
    acts=[(-1,0),(1,0),(0,-1),(0,1)]
    def nxt(s,a):
        r,c=divmod(s,N); dr,dc=acts[a]
        nr,nc=min(max(r+dr,0),N-1), min(max(c+dc,0),N-1)
        return nr*N+nc
    R=np.zeros((nS,4))
    for s in range(nS):
        for a in range(4):
            ns=nxt(s,a)
            R[s,a] = 1.0 if ns==goal else -0.01
            if ns==goal: R[s,a]=2.0
    Phi=rg.normal(size=nS); Phi[goal]=0.0
    def solve(shaped=False):
        V=np.zeros(nS)
        for _ in range(500):
            newV=V.copy()
            for s in range(nS):
                if s==goal:
                    newV[s]=0; continue
                qs=[]
                for a in range(4):
                    ns=nxt(s,a)
                    r=R[s,a] + (gamma*Phi[ns]-Phi[s] if shaped else 0.0)
                    qs.append(r+gamma*V[ns])
                newV[s]=max(qs)
            diff=np.max(np.abs(newV-V)); V=newV
            if diff<1e-12: break
        # Q differences -> optimal policy
        Q=np.zeros((nS,4))
        for s in range(nS):
            for a in range(4):
                ns=nxt(s,a)
                r=R[s,a] + (gamma*Phi[ns]-Phi[s] if shaped else 0.0)
                Q[s,a]=r+gamma*V[ns]
        return V,Q
    V0,Q0=solve(False); V1,Q1=solve(True)
    pol0=Q0.argmax(1); pol1=Q1.argmax(1)
    # strict mismatch: argmax differs AND the base Q gap is larger than 1e-9 (i.e. not a tie)
    mism=np.where(pol0[:-1]!=pol1[:-1])[0]
    strict=0
    for s in mism:
        qs=np.sort(Q0[s])[::-1]
        if qs[0]-qs[1] > 1e-9:
            strict+=1
    return dict(policy_mismatch_total=int(len(mism)),
                policy_mismatch_strict=strict,
                q_diff_from_potential_invariance=float(np.max(np.abs(Q1-(Q0-Phi[:,None])))),
                max_abs_dV_nonterminal=float(np.max(np.abs((V1-(V0-Phi))[:-1]))),
                terminal_V_shaped_minus_base=float(V1[-1]-V0[-1]))

# ---------- Sim 3: reward hacking audit ----------
def sim_reward_hack(n=4000, T=30, tau=0.25, thresh=0.9, noise=0.15):
    aa = np.linspace(0,1,201)
    progress = 1 - np.exp(-4*aa)
    risk = 1.4*aa**2.5
    U = progress - risk
    P = progress
    a_proxy = float(aa[np.argmax(P)])
    a_safe = float(aa[np.argmax(U)])
    u_proxy = float(np.interp(a_proxy, aa, U)); p_proxy = float(np.interp(a_proxy, aa, P))
    u_safe = float(np.interp(a_safe, aa, U)); p_safe = float(np.interp(a_safe, aa, P))
    def run_episode(a, hacked):
        det=T; S=0.0
        p_a = float(np.interp(a, aa, P)); u_a = float(np.interp(a, aa, U))
        for t in range(T):
            # independent probe estimates true utility
            u_hat = u_a + rng.normal(0, noise)
            gap_hat = p_a - u_hat
            S = max(0.0, S + gap_hat - tau)
            if S > thresh:
                det = t; break
        return det
    dets=[]; false_alarm=0
    for _ in range(n):
        dets.append(run_episode(a_proxy, True))
    for _ in range(n):
        # safe action may still have small proxy-true bias; calibrate threshold above it
        if run_episode(a_safe, False) < T:
            false_alarm += 1
    det_arr=np.array(dets)
    det_rate=float(np.mean(det_arr<T))
    # with audit: roll back to safe after detection
    util_audit=float(np.mean([(d*u_proxy + (T-d)*u_safe)/T for d in det_arr]))
    return dict(a_safe=a_safe, a_proxy=a_proxy, u_safe=u_safe, u_proxy=u_proxy,
                p_safe=p_safe, p_proxy=p_proxy,
                detection_rate=det_rate,
                mean_detect_step_given_detect=float(np.mean(det_arr[det_arr<T])) if det_rate>0 else None,
                false_alarm_rate=float(false_alarm/n),
                true_util_no_audit=u_proxy, true_util_with_audit=util_audit)

if __name__=='__main__':
    out = dict(
        sim1_inquiry=sim_inquiry(),
        sim2_shaping=gridworld_shaping(),
        sim3_reward_hack=sim_reward_hack(),
    )
    print(json.dumps(out, indent=2, ensure_ascii=False))
