import numpy as np, json
rng = np.random.default_rng(20261214)

HX, HZ = 0.010, 0.006   # port face half-sizes (2cm x 1.2cm)
SEP = 0.035
TAU = 0.003
SIG_H, SIG_W, SIG_EE, SIG_PRIOR = 0.0040, 0.0025, 0.0030, 0.012
P_ALIAS_H, P_OCC_H, P_OCC_W, P_BIAS_W, BIAS_W = 0.18, 0.08, 0.33, 0.25, 0.006

def in_port(x, c):
    return (abs(x[0]-c[0]) <= HX+TAU) and (abs(x[1]-c[1]) <= HZ+TAU)
def logpdf2(x, mu, s):
    d = x-mu
    return -0.5*(d@d)/(s*s) - np.log(2*np.pi*s*s)

def gen_trial():
    c0 = rng.uniform([-0.06,0.25],[0.06,0.45])
    d = np.array([rng.uniform(-1,1),rng.uniform(-1,1)]); d/=np.linalg.norm(d)
    c1 = c0 + d*SEP
    prior = c0 + rng.normal(0,SIG_PRIOR,2)
    h_missing = rng.random()<P_OCC_H
    h_alias = rng.random()<P_ALIAS_H
    h = (c1 if h_alias else c0) + rng.normal(0,SIG_H,2)
    w_missing = rng.random()<P_OCC_W
    wbias = rng.normal(0,BIAS_W,2) if rng.random()<P_BIAS_W else np.zeros(2)
    w = c0 + wbias + rng.normal(0,SIG_W,2)
    return dict(c0=c0,c1=c1,prior=prior,h=h,h_missing=h_missing,h_alias=h_alias,
                w=w,w_missing=w_missing,wbias=wbias)

def hyp_ll(x, t):
    """log likelihood of all measurements given target at x (mixture assignment)."""
    if not (in_port(x,t["c0"]) or in_port(x,t["c1"])): return -np.inf
    lp=0.0
    if not t["h_missing"]:
        other = t["c1"] if in_port(x,t["c0"]) else t["c0"]
        ll_t = np.log(1-P_ALIAS_H)+logpdf2(t["h"],x,SIG_H)
        ll_a = np.log(P_ALIAS_H)+logpdf2(t["h"],other,SIG_H)
        lp += np.logaddexp(ll_t,ll_a)
    if not t["w_missing"]:
        lp += logpdf2(t["w"],x,SIG_W+BIAS_W)
    lp += logpdf2(t["prior"],x,SIG_PRIOR)
    return lp

# grid over union of port rectangles (1mm)
off = np.arange(-(HX+TAU), HX+TAU+1e-6, 0.001)
offz= np.arange(-(HZ+TAU), HZ+TAU+1e-6, 0.001)
GX,GZ = np.meshgrid(off,offz)
OFFS = np.stack([GX.ravel(),GZ.ravel()],1)

def ours(t, active=False, thr=0.75):
    def post_pts(tt):
        pts = np.vstack([t["c" if False else "c0"]+OFFS, t["c1"]+OFFS])  # placeholder
        base = np.vstack([tt["c0"]+OFFS, tt["c1"]+OFFS])
        ll = np.array([hyp_ll(p,tt) for p in base])
        ll -= ll.max(); p = np.exp(ll); p/=p.sum()
        return base,p
    base,p = post_pts(t)
    # port-level mass
    n=len(OFFS)
    mass0=p[:n].sum(); mass1=p[n:].sum()
    if max(mass0,mass1) < thr and active:
        # second head view disambiguates (alias collapses), higher noise
        h2 = t["c0"]+rng.normal(0,SIG_H*1.15,2)
        tt=dict(t); tt["h"]=h2; tt["h_missing"]=False
        # emulate disambiguation: use a separate low-alias likelihood
        def ll2(x):
            if not (in_port(x,t["c0"]) or in_port(x,t["c1"])): return -np.inf
            lp=0.0
            other=t["c1"] if in_port(x,t["c0"]) else t["c0"]
            lp+=np.logaddexp(np.log(0.95)+logpdf2(h2,x,SIG_H*1.15),
                             np.log(0.05)+logpdf2(h2,other,SIG_H*1.15))
            if not t["w_missing"]: lp+=logpdf2(t["w"],x,SIG_W+BIAS_W)
            lp+=logpdf2(t["prior"],x,SIG_PRIOR)
            return lp
        ll=np.array([ll2(x) for x in base]); ll-=ll.max(); p=np.exp(ll); p/=p.sum()
        mass0=p[:n].sum(); mass1=p[n:].sum()
    use0 = mass0>=mass1
    seg = p[:n] if use0 else p[n:]
    ws = seg/seg.sum()
    x = (base[:n] if use0 else base[n:]).T @ ws
    return x, (1.0 if use0 else 0.0)

def naive_ivw(t):
    num=np.zeros(2); den=0.0
    if not t["h_missing"]: num+=t["h"]/(SIG_H**2); den+=1/SIG_H**2
    if not t["w_missing"]: num+=t["w"]/(SIG_W**2); den+=1/SIG_W**2
    return num/den if den else t["prior"]

def robust_median(t):
    pts=[]
    if not t["h_missing"]: pts.append(t["h"])
    if not t["w_missing"]: pts.append(t["w"])
    return np.median(np.array(pts),axis=0) if pts else t["prior"]

def assoc(x,t):
    d0=np.linalg.norm(x-t["c0"]); d1=np.linalg.norm(x-t["c1"])
    return 0 if d0<=d1 else 1

methods={
 "head_only": lambda t:(t["h"] if not t["h_missing"] else t["prior"]),
 "wrist_only": lambda t:(t["w"] if not t["w_missing"] else t["prior"]),
 "naive_ivw": naive_ivw,
 "robust_median": robust_median,
 "ours_noactive": lambda t: ours(t,active=False)[0],
 "ours_active": lambda t: ours(t,active=True)[0],
}
N=4000
trials=[gen_trial() for _ in range(N)]
out={}
for k,fn in methods.items():
    errs=[]; assoc_ok=0
    for t in trials:
        x=fn(t); e=float(np.linalg.norm(np.asarray(x)-t["c0"]))*1000
        errs.append(e); assoc_ok += (assoc(np.asarray(x),t)==0)
    a=np.array(errs)
    out[k]={"assoc_acc_pct":round(100*assoc_ok/N,2),"mean_mm":round(float(a.mean()),2),
            "p90_mm":round(float(np.percentile(a,90)),2),"gross_gt10mm_pct":round(100*(a>10).mean(),2),
            "succ_lt5mm_pct":round(100*(a<5).mean(),2)}
print(json.dumps(out,indent=2))
tr=[t for t in trials if t["h_alias"]]
print("\n-- head-aliased subset n=%d --"%len(tr))
for k,fn in methods.items():
    e=np.array([np.linalg.norm(np.asarray(fn(t))-t["c0"])*1000 for t in tr])
    ac=np.mean([assoc(np.asarray(fn(t)),t)==0 for t in tr])*100
    print("  %-14s assoc %.1f%% mean %.2fmm p90 %.2f succ<5 %.1f%%"%(k,ac,e.mean(),np.percentile(e,90),100*(e<5).mean()))
