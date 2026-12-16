import numpy as np
rng = np.random.default_rng(0)

# ---------- Sim 1: calibrated continuous prosody vs fixed binary detector ----------
N = 400000
pi = 0.25
dprime = 1.6
h = rng.random(N) < pi
x = rng.normal(np.where(h, dprime/2, -dprime/2), 1.0)
q = 1/(1+np.exp(-(np.log(pi/(1-pi)) + dprime*x)))   # calibrated posterior
# AUC of the continuous cue
pos, neg = x[h], x[~h]
auc = (pos[:,None] > neg[None,:]).mean() if len(pos)*len(neg) < 2e8 else 0.5
# rank-based AUC (fast)
from scipy.stats import rankdata
r = rankdata(x); auc = (r[h].sum() - h.sum()*(h.sum()+1)/2)/(h.sum()*(~h).sum())

c_CI, c_YI = 6.0, 1.0
def cost_of(threshold, c_YN):
    y = q > threshold
    return np.where(y, np.where(h, c_YI, c_YN), np.where(h, c_CI, 0.0)).mean()

regimes = {"A_budget_rich": 1.0, "B_budget_tight": 4.0}
grid = np.linspace(0.01,0.99,99)
pooled = [0.5*(cost_of(t,1.0)+cost_of(t,4.0)) for t in grid]
t_fix = grid[int(np.argmin(pooled))]
print(f"Sim1  prosody AUC={auc:.3f}  single fixed threshold t*={t_fix:.3f}")
print("regime          always_commit always_yield fixed_binary calibrated  opt_thr")
for name, c_YN in regimes.items():
    qstar = c_YN/(c_CI + c_YN - c_YI)
    print(f"{name:14s} {cost_of(1.01,c_YN):10.3f} {cost_of(-0.01,c_YN):11.3f} "
          f"{cost_of(t_fix,c_YN):11.3f} {cost_of(qstar,c_YN):10.3f} {qstar:8.3f}")

# ---------- Sim 2: predictive pre-brake at fixed chunk length ----------
print("\nSim2  expected blind-zone loss vs pre-brake width k (T_a=4, delta=0.05)")
T_a, delta, L_int, M = 4, 0.05, 1.0, 300000
for s in [0.3, 0.6, 1.2]:
    b = rng.uniform(-2, T_a+2, M)     # boundary may fall outside the chunk
    bhat = b + rng.laplace(0, s, M)
    interior = (b>0)&(b<T_a)
    loss0 = interior.mean()*L_int
    best = min(((k, ((interior & (np.abs(b-bhat)>k)).mean()*L_int + delta*k)) for k in range(0,T_a+1)), key=lambda z:z[1])
    print(f"  predictor noise s={s:4.1f}: no-brake={loss0:.3f}  best k={best[0]}  "
          f"loss={best[1]:.3f}  reduction={(loss0-best[1])/loss0*100:4.1f}%")
