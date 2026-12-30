"""CRISP-Grasp: Calibrated Reliability-aware Invariant SE(3) Pose fusion for Grasp.
Zero third-party dependencies. Run: python crisp_grasp_r2.py
"""
import math, random, statistics as st

# ---------------- linear algebra ----------------
def mat_zeros(r,c): return [[0.0]*c for _ in range(r)]
def mat_eye(n):
    M=mat_zeros(n,n)
    for i in range(n): M[i][i]=1.0
    return M
def mat_mul(A,B):
    n=len(A); k=len(B); m=len(B[0])
    C=[[0.0]*m for _ in range(n)]
    for i in range(n):
        Ai=A[i]; Ci=C[i]
        for p in range(k):
            a=Ai[p]
            if a==0.0: continue
            Bp=B[p]
            for j in range(m): Ci[j]+=a*Bp[j]
    return C
def mat_T(A): return [list(row) for row in zip(*A)]
def mat_vec(A,x): return [sum(a*b for a,b in zip(row,x)) for row in A]
def mat_add(A,B): return [[A[i][j]+B[i][j] for j in range(len(A[0]))] for i in range(len(A))]
def mat_sub(A,B): return [[A[i][j]-B[i][j] for j in range(len(A[0]))] for i in range(len(A))]
def mat_scale(A,s): return [[A[i][j]*s for j in range(len(A[0]))] for i in range(len(A))]
def mat_trace(A): return sum(A[i][i] for i in range(len(A)))
def mat_det(A):
    n=len(A); M=[list(r) for r in A]; det=1.0
    for c in range(n):
        piv=max(range(c,n), key=lambda r: abs(M[r][c]))
        if abs(M[piv][c])<1e-15: return 0.0
        if piv!=c: M[c],M[piv]=M[piv],M[c]; det=-det
        pv=M[c][c]; det*=pv
        for r in range(c+1,n):
            fac=M[r][c]/pv
            if fac==0.0: continue
            for j in range(c,n): M[r][j]-=fac*M[c][j]
    return det
def mat_inv(A):
    n=len(A)
    M=[list(A[i])+[1.0 if i==j else 0.0 for j in range(n)] for i in range(n)]
    for col in range(n):
        piv=max(range(col,n), key=lambda r: abs(M[r][col]))
        if abs(M[piv][col])<1e-14:
            for i in range(n): M[i][i]+=1e-9
            piv=max(range(col,n), key=lambda r: abs(M[r][col]))
        if piv!=col: M[col],M[piv]=M[piv],M[col]
        pv=M[col][col]; invpv=1.0/pv
        Mc=M[col]
        for j in range(col,2*n): Mc[j]*=invpv
        for r in range(n):
            if r==col: continue
            fac=M[r][col]
            if fac==0.0: continue
            Mr=M[r]
            for j in range(col,2*n): Mr[j]-=fac*Mc[j]
    return [row[n:] for row in M]
def logdet_spd(A):
    L=cholesky(A)
    return sum(2.0*math.log(max(L[i][i],1e-300)) for i in range(len(L)))
def cholesky(A):
    n=len(A); L=[[0.0]*n for _ in range(n)]
    for i in range(n):
        for j in range(i+1):
            s=sum(L[i][k]*L[j][k] for k in range(j))
            if i==j: L[i][j]=math.sqrt(max(A[i][i]-s,1e-18))
            else: L[i][j]=(A[i][j]-s)/L[j][j]
    return L
def sample_gauss(rng,L):
    z=[rng.gauss(0.0,1.0) for _ in range(len(L))]
    return [sum(L[i][j]*z[j] for j in range(i+1)) for i in range(len(L))]
def diag6(d): return [[d[i] if i==j else 0.0 for j in range(6)] for i in range(6)]
def var6(vals):
    # vals = [(std_tx,std_ty,std_tz,std_rx,std_ry,std_rz)]
    stt=list(vals)
    return diag6([v*v for v in stt])

# ---------------- SE(3) ----------------
def skew(v):
    x,y,z=v
    return [[0.0,-z,y],[z,0.0,-x],[-y,x,0.0]]
def so3_exp(w):
    th=math.sqrt(sum(v*v for v in w))
    K=skew(w); K2=mat_mul(K,K)
    if th<1e-12:
        return [[(1.0 if i==j else 0.0)+K[i][j] for j in range(3)] for i in range(3)]
    a=math.sin(th)/th; b=(1-math.cos(th))/(th*th)
    return [[(1.0 if i==j else 0.0)+a*K[i][j]+b*K2[i][j] for j in range(3)] for i in range(3)]
def so3_log(R):
    tr=R[0][0]+R[1][1]+R[2][2]
    c=max(-1.0,min(1.0,(tr-1.0)/2.0)); th=math.acos(c)
    if th<1e-9:
        return [0.5*(R[2][1]-R[1][2]),0.5*(R[0][2]-R[2][0]),0.5*(R[1][0]-R[0][1])]
    if abs(math.pi-th)<1e-4:
        diag=[R[0][0],R[1][1],R[2][2]]
        k=max(range(3), key=lambda i: diag[i])
        axis=[0.0,0.0,0.0]; axis[k]=math.sqrt(max((diag[k]+1.0)/2.0,0.0))
        for j in range(3):
            if j!=k:
                axis[j]=(R[k][j]+R[j][k])/(4.0*axis[k]) if abs(axis[k])>1e-9 else 0.0
        nn=math.sqrt(sum(v*v for v in axis))
        axis=[v/nn for v in axis] if nn>1e-9 else [1.0,0.0,0.0]
        sk=[R[2][1]-R[1][2],R[0][2]-R[2][0],R[1][0]-R[0][1]]
        if sum(axis[i]*sk[i] for i in range(3))<0: axis=[-v for v in axis]
        return [axis[i]*th for i in range(3)]
    f=th/(2.0*math.sin(th))
    return [f*(R[2][1]-R[1][2]),f*(R[0][2]-R[2][0]),f*(R[1][0]-R[0][1])]
def se3_exp(xi):
    v=xi[:3]; w=xi[3:]
    R=so3_exp(w); th=math.sqrt(sum(a*a for a in w))
    K=skew(w); K2=mat_mul(K,K)
    if th<1e-9:
        V=[[(1.0 if i==j else 0.0)+0.5*K[i][j] for j in range(3)] for i in range(3)]
    else:
        c=math.cos(th); s=math.sin(th)
        a=(1-c)/(th*th); b=(th-s)/(th*th*th)
        V=[[(1.0 if i==j else 0.0)+a*K[i][j]+b*K2[i][j] for j in range(3)] for i in range(3)]
    return (R, mat_vec(V,v))
def se3_inv(T):
    R,t=T; Rt=mat_T(R); ti=mat_vec(Rt,t)
    return (Rt,[-v for v in ti])
def se3_mul(T1,T2):
    R1,t1=T1; R2,t2=T2
    return (mat_mul(R1,R2),[a+b for a,b in zip(mat_vec(R1,t2),t1)])
def se3_log(T):
    R,t=T; w=so3_log(R); th=math.sqrt(sum(a*a for a in w))
    K=skew(w); K2=mat_mul(K,K)
    if th<1e-8:
        V_inv=[[(1.0 if i==j else 0.0)-0.5*K[i][j] for j in range(3)] for i in range(3)]
    else:
        c=math.cos(th); s=math.sin(th)
        coef=(1.0/(th*th))-(1.0+c)/(2.0*th*s) if abs(s)>1e-8 else 1.0/12.0
        V_inv=[[(1.0 if i==j else 0.0)-0.5*K[i][j]+coef*K2[i][j] for j in range(3)] for i in range(3)]
    return mat_vec(V_inv,t)+w
def rel_log(Ta,Tb): return se3_log(se3_mul(se3_inv(Ta),Tb))
def identity(): return (mat_eye(3),[0.0,0.0,0.0])
def random_pose(rng):
    r=[rng.uniform(-0.5,0.5) for _ in range(3)]
    t=[rng.uniform(-0.08,0.08) for _ in range(3)]
    return se3_mul((so3_exp(r),[0,0,0]),(mat_eye(3),t))
def rotz(angle): return so3_exp([0,0,angle])

# ---------------- grasp geometry / quality ----------------
# object box half extents
HALF=[0.06,0.04,0.03]
AXES=[[1.0,0.0,0.0],[0.0,1.0,0.0],[0.0,0.0,1.0]]
def norm3(v): return math.sqrt(sum(x*x for x in v))
def grasp_quality(T_rel):
    """Quality in [0,1] of a gripper pose T_rel (gripper frame -> object frame).
    Gripper: approach z, closing x, y normal to jaws. Valid grasps approach a box
    face along its inward normal, close along a tangent axis, centered on face.
    Parallel-jaw symmetry is respected by taking |dot| for the closing axis.
    """
    R,t=T_rel
    a=[R[0][2],R[1][2],R[2][2]]  # approach
    c=[R[0][0],R[1][0],R[2][0]]  # closing
    best=0.0
    sig_a=0.32; sig_c=0.28; sig_lat=0.015; sig_n=0.022
    for i in range(3):
        hi=HALF[i]
        for s in (1.0,-1.0):
            n=[s*AXES[i][k] for k in range(3)]
            dot_a=-(a[0]*n[0]+a[1]*n[1]+a[2]*n[2])
            if dot_a<=0.0: continue
            qa=math.exp(-(1.0-dot_a)/(sig_a*sig_a))
            # face center target
            tf=[s*hi*AXES[i][k] for k in range(3)]
            d=[t[k]-tf[k] for k in range(3)]
            dn=d[0]*n[0]+d[1]*n[1]+d[2]*n[2]
            lat2=sum(x*x for x in d)-dn*dn
            qp=math.exp(-lat2/(2.0*sig_lat*sig_lat)-dn*dn/(2.0*sig_n*sig_n))
            if qa*qp<=best: continue
            # closing along either tangent axis
            qc=0.0
            for j in range(3):
                if j==i: continue
                djc=abs(c[j])
                q=math.exp(-(1.0-djc)/(sig_c*sig_c))
                if q>qc: qc=q
            q=qa*qc*qp
            if q>best: best=q
    return best

def make_candidates(rng, n_good=7, n_bad=3):
    cands=[]
    faces=[(i,s) for i in range(3) for s in (1.0,-1.0)]
    for _ in range(n_good):
        i,s=rng.choice(faces)
        j=(i+1+rng.randrange(2))%3
        # orientation: z = -n ; x = e_j
        ez=[-s*AXES[i][k] for k in range(3)]
        ex=AXES[j]
        ey=[ez[1]*ex[2]-ez[2]*ex[1], ez[2]*ex[0]-ez[0]*ex[2], ez[0]*ex[1]-ez[1]*ex[0]]
        R=[[ex[0],ey[0],ez[0]],[ex[1],ey[1],ez[1]],[ex[2],ey[2],ez[2]]]
        noisy_xi=[rng.gauss(0,0.008) for _ in range(3)]+[rng.gauss(0,0.08) for _ in range(3)]
        tg=[s*HALF[i]*AXES[i][k] for k in range(3)]
        T=(R,tg)
        T=se3_mul(T,se3_exp(noisy_xi))
        cands.append(T)
    for _ in range(n_bad):
        r=rng.uniform(-0.7,0.7)
        T=se3_mul((so3_exp([rng.uniform(-0.7,0.7) for _ in range(3)]),
                   [rng.uniform(-0.08,0.08) for _ in range(3)]),(mat_eye(3),[0,0,0]))
        cands.append(T)
    return cands

# ---------------- sensor model ----------------
SIG_VISION = var6([0.012,0.012,0.014,0.050,0.050,0.060])
SIG_WRIST  = var6([0.008,0.008,0.010,0.030,0.030,0.040])
SIG_TACT   = var6([0.004,0.004,0.005,0.015,0.015,0.020])
SIG_SHARED = var6([0.006,0.006,0.007,0.020,0.020,0.025])
SIG_BIAS_W = var6([0.018,0.018,0.020,0.045,0.045,0.050])  # covariance of systematic bias draw

class SensorState:
    def __init__(self):
        self.rel={'vision':0.85,'wrist':0.90,'tactile':0.85}
        self.calib={'vision':1.0,'wrist':1.0,'tactile':1.0}
        self.nu=4.0

def gen_measurements(rng, T_true, scenario='mixed'):
    ms=[]
    shared = sample_gauss(rng, cholesky(SIG_SHARED))
    # vision: occasional gross outlier (occlusion/reflection)
    nv = sample_gauss(rng, cholesky(SIG_VISION))
    p_out = 0.16 if scenario in ('mixed','outlier') else 0.06
    if rng.random() < p_out:
        out = [rng.gauss(0,0.07) for _ in range(3)]+[rng.gauss(0,0.28) for _ in range(3)]
        nv=[nv[k]+out[k] for k in range(6)]
    T_v = se3_mul(T_true, se3_exp([nv[k]+shared[k] for k in range(6)]))
    ms.append(('vision',T_v,SIG_VISION,True))
    # wrist camera: drifts to a biased calibration in some trials
    nw = sample_gauss(rng, cholesky(SIG_WRIST))
    bias=[0.0]*6
    p_bias = 0.85 if scenario=='biased' else (0.35 if scenario=='mixed' else 0.0)
    if rng.random() < p_bias:
        bias = sample_gauss(rng, cholesky(SIG_BIAS_W))
    T_w = se3_mul(T_true, se3_exp([nw[k]+shared[k]+bias[k] for k in range(6)]))
    ms.append(('wrist',T_w,SIG_WRIST,True))
    # tactile/contact probe: available only when contact established
    if rng.random() < 0.70:
        nt = sample_gauss(rng, cholesky(SIG_TACT))
        T_t = se3_mul(T_true, se3_exp(nt))
        ms.append(('tactile',T_t,SIG_TACT,True))
    return ms

# ---------------- fusion ----------------
def fuse(ms, state, method, update_state=True):
    """method in {'naive','crisp_noCI','crisp'}"""
    if len(ms)==0: return identity(), mat_eye(6)*1.0, {}
    # initialize at most precise reliable measurement
    def init_key(m):
        name,T,S,_=m
        return mat_trace(S)*state.calib[name]/(state.rel[name]+1e-9)
    ms_sorted=sorted(ms,key=init_key)
    T_est=ms_sorted[0][1]
    Sig_est=mat_scale(SIG_TACT,1.0)
    omega_last={}
    for it in range(4):
        ds={}
        u={}
        for name,T,S,_ in ms:
            name_d=name
            ds[name]=rel_log(T_est,T)
            Seff=mat_scale(S,state.calib[name])
            if method=='naive':
                u[name]=1.0
            else:
                # innovation vs fused estimate (include prior covariance)
                S_inn=mat_add(Seff,Sig_est)
                d2=sum(ds[name][i]*mat_vec(mat_inv(S_inn),ds[name])[i] for i in range(6))
                uu=(state.nu+6.0)/(state.nu+d2)
                u[name]=min(1.0,max(0.01,uu))
        precs={}
        raw={}
        for name,T,S,_ in ms:
            Seff=mat_scale(S,state.calib[name])
            precs[name]=mat_inv(Seff)
            if method=='naive':
                raw[name]=1.0
            else:
                raw[name]=state.rel[name]*u[name]*6.0/max(mat_trace(Seff),1e-9)
        if method in ('crisp','crisp_noCI','crisp_mean'):
            if method in ('crisp','crisp_mean'):
                tot=sum(raw.values())
                omega={k:v/tot for k,v in raw.items()}
            else:
                # independent precision fusion with reliability/robust weights
                omega={name:state.rel[name]*u[name] for name,_,_,_ in ms}
        else:
            omega={k:1.0 for k in raw}
        omega_last=omega
        Lam=mat_zeros(6,6)
        rhs=[0.0]*6
        for name,T,S,_ in ms:
            w=omega[name]
            Pm=precs[name]
            Lam=mat_add(Lam,mat_scale(Pm,w))
            d=ds[name]
            # rhs += w * Pm * d
            Pmd=mat_vec(Pm,d)
            for i in range(6): rhs[i]+=w*Pmd[i]
        Sig_est=mat_inv(Lam)
        delta=mat_vec(Sig_est,rhs)
        T_est=se3_mul(T_est,se3_exp(delta))
    # update reliability and calibration (no truth used)
    if method!='naive' and update_state:
        for name,T,S,_ in ms:
            ds_name=rel_log(T_est,T)
            Seff=mat_scale(S,state.calib[name])
            S_inn=mat_add(Seff,Sig_est)
            d2=sum(ds_name[i]*mat_vec(mat_inv(S_inn),ds_name)[i] for i in range(6))
            uu=min(1.0,max(0.01,(state.nu+6.0)/(state.nu+d2)))
            state.rel[name]=max(0.05,min(0.99,(1-0.08)*state.rel[name]+0.08*uu))
            ratio=d2/6.0
            fac=math.exp(0.05*uu*max(-0.5,min(2.0,ratio-1.0)))
            state.calib[name]=max(1.0,min(40.0,state.calib[name]*fac))
    return T_est,Sig_est,omega_last

# ---------------- grasp selection ----------------
def select_grasp(T_hat, Sig_fused, candidates, samples, risk_lam, rng):
    # draw posterior perturbation samples once per trial
    L=cholesky([row[:] for row in Sig_fused])
    pert=[sample_gauss(rng,L) for _ in range(samples)]
    best_u=-1e9; best_T=candidates[0]
    for Tg in candidates:
        qs=[]
        for xi in pert:
            qs.append(grasp_quality(se3_mul(se3_exp(xi),Tg)))
        mean=sum(qs)/len(qs)
        var=sum((q-mean)**2 for q in qs)/len(qs)
        u=mean-risk_lam*math.sqrt(var)
        if u>best_u:
            best_u=u; best_T=Tg
    return best_T, best_u

def select_mean(T_hat, Sig_fused, candidates, samples, rng):
    return select_grasp(T_hat,Sig_fused,candidates,samples,0.0,rng)

def select_chance(T_hat, Sig_fused, candidates, samples, q_thresh, rng):
    L=cholesky([row[:] for row in Sig_fused])
    pert=[sample_gauss(rng,L) for _ in range(samples)]
    best_u=-1e9; best_T=candidates[0]
    for Tg in candidates:
        succ=0.0; qsum=0.0
        for xi in pert:
            q=grasp_quality(se3_mul(se3_exp(xi),Tg))
            qsum+=q
            succ+=1.0/(1.0+math.exp(-(q-q_thresh)/0.04))
        mean=qsum/len(pert)
        u=succ/len(pert)+0.05*mean
        if u>best_u:
            best_u=u; best_T=Tg
    return best_T,best_u

# ---------------- evaluation ----------------
def pose_errors(T_true,T_hat):
    e=rel_log(T_true,T_hat)
    return 1000.0*norm3(e[:3]), 180.0/math.pi*norm3(e[3:])

def mahalanobis(T_true,T_hat,Sig):
    e=rel_log(T_true,T_hat)
    Si=mat_inv(Sig)
    v=mat_vec(Si,e)
    return sum(e[i]*v[i] for i in range(6))

def run_experiment(n_trials=180, seed=20261230, scenario='mixed', verbose=True):
    rng=random.Random(seed)
    methods=['vision','naive','crisp_noCI','crisp_mean','crisp']
    states={m:SensorState() for m in methods}
    res={m:{'terr':[],'rerr':[],'cov':[],'succ':[],'nll':[]} for m in methods}
    oracle_succ=[]
    q_thresh=0.55
    CHI2_90=10.6446
    for tr in range(n_trials):
        T_true=random_pose(rng)
        ms=gen_measurements(rng,T_true,scenario)
        cands=make_candidates(rng)
        # oracle best candidate
        best_true=max(grasp_quality(Tg) for Tg in cands)
        oracle_succ.append(1.0 if best_true>=q_thresh else 0.0)
        for m in methods:
            if m=='vision':
                mv=[x for x in ms if x[0]=='vision'][0]
                T_hat,Sig=mv[1],mv[2]
                state=states[m]
            else:
                state=states[m]
                T_hat,Sig,_=fuse(ms,state,m)
            et,er=pose_errors(T_true,T_hat)
            res[m]['terr'].append(et)
            res[m]['rerr'].append(er)
            d2=mahalanobis(T_true,T_hat,Sig)
            res[m]['cov'].append(1.0 if d2<=CHI2_90 else 0.0)
            # gaussian nll on 6d error
            det=mat_det(Sig)
            nll=0.5*(d2+math.log(max(det,1e-300))+6*math.log(2*math.pi))
            res[m]['nll'].append(nll)
            # selection
            if m in ('crisp','crisp_noCI'):
                Tg,u=select_chance(T_hat,Sig,cands,40,q_thresh,rng)
            elif m=='crisp_mean':
                Tg,u=select_mean(T_hat,Sig,cands,40,rng)
            else:
                Tg,u=select_mean(T_hat,Sig,cands,12,rng)
            e_actual=rel_log(T_true,T_hat)
            T_exec_rel=se3_mul(se3_exp(e_actual),Tg)
            q=grasp_quality(T_exec_rel)
            res[m]['succ'].append(1.0 if q>=q_thresh else 0.0)
    out={}
    for m in methods:
        d=res[m]
        out[m]={
            'trans_mm':st.mean(d['terr']),
            'rot_deg':st.mean(d['rerr']),
            'coverage':st.mean(d['cov']),
            'succ':st.mean(d['succ']),
            'nll':st.mean(d['nll']),
        }
    out['oracle_succ']=st.mean(oracle_succ)
    if verbose:
        print(f"=== scenario={scenario}, trials={n_trials} ===")
        print(f"{'method':13s} {'trans_mm':>9s} {'rot_deg':>8s} {'cov90':>7s} {'success':>8s} {'nll':>8s}")
        for m in methods:
            o=out[m]
            print(f"{m:13s} {o['trans_mm']:9.2f} {o['rot_deg']:8.2f} {o['coverage']:7.3f} {o['succ']:8.3f} {o['nll']:8.2f}")
        print(f"oracle best-candidate success = {out['oracle_succ']:.3f}")
    return out


# ---------------- active modality scheduling ----------------
COST={'vision':1.0,'wrist':2.0,'tactile':3.0}
def run_active_sensing(n_trials=140, seed=99, scenario='mixed'):
    rng=random.Random(seed)
    policies=['vision_only','always_all','active']
    states={p:SensorState() for p in policies}
    res={p:{'succ':[],'cost':[]} for p in policies}
    q_thresh=0.55
    for tr in range(n_trials):
        T_true=random_pose(rng)
        ms=gen_measurements(rng,T_true,scenario)
        cands=make_candidates(rng)
        # query policy
        for pol in policies:
            state=states[pol]
            if pol=='vision_only':
                chosen=[x for x in ms if x[0]=='vision']
            elif pol=='always_all':
                chosen=list(ms)
            else:
                # start with cheapest always-on vision
                chosen=[x for x in ms if x[0]=='vision']
                # sequential greedy EIG/cost until chance-constrained utility high
                remaining=[x for x in ms if x[0]!='vision']
                while True:
                    T_hat,Sig,_=fuse(chosen,state,'crisp',update_state=False)
                    Tg,u=select_chance(T_hat,Sig,cands,24,q_thresh,rng)
                    if u>=0.92 or not remaining: break
                    Lam=mat_inv(Sig)
                    logdet_prior=logdet_spd(Lam)
                    best=None; best_score=-1.0
                    for cand in remaining:
                        name,Tm,Sm,_=cand
                        Seff=mat_scale(Sm,state.calib[name])
                        gain=0.5*(logdet_spd(mat_add(Lam,mat_inv(Seff)))-logdet_prior)
                        score=gain/COST[name]
                        if score>best_score:
                            best_score=score; best=cand
                    chosen.append(best)
                    remaining=[x for x in remaining if x is not best]
            state=states[pol]
            T_hat,Sig,_=fuse(chosen,state,'crisp',update_state=True)
            if pol=='active':
                Tg,u=select_chance(T_hat,Sig,cands,40,q_thresh,rng)
            else:
                Tg,u=select_chance(T_hat,Sig,cands,24,q_thresh,rng)
            e_actual=rel_log(T_true,T_hat)
            q=grasp_quality(se3_mul(se3_exp(e_actual),Tg))
            res[pol]['succ'].append(1.0 if q>=q_thresh else 0.0)
            res[pol]['cost'].append(sum(COST[x[0]] for x in chosen))
    print(f"=== active sensing, scenario={scenario}, trials={n_trials} ===")
    print(f"{'policy':12s} {'success':>8s} {'avg_cost':>9s}")
    out={}
    for p in policies:
        su=st.mean(res[p]['succ']); co=st.mean(res[p]['cost'])
        out[p]=(su,co)
        print(f"{p:12s} {su:8.3f} {co:9.3f}")
    return out

def main():
    print("CRISP-Grasp validation (zero-dependency SE(3) + grasps)")
    run_experiment(n_trials=150, seed=7, scenario='mixed')
    print()
    run_experiment(n_trials=150, seed=7, scenario='outlier')
    print()
    run_experiment(n_trials=150, seed=7, scenario='biased')
    print()
    run_active_sensing(n_trials=120, seed=99, scenario='mixed')

if __name__=='__main__':
    main()
