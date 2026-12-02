import json, numpy as np
rng = np.random.default_rng(20261202)
out = {}

# (hd) confounding bias vs N
tau, beta = 0.3, 1.0
pz1, p_m1_g_z1, p_m1_g_z0 = 0.5, 0.85, 0.15
rows = []
for N in [10**2, 10**3, 10**4, 10**5, 10**6]:
    z = rng.integers(0, 2, N).astype(float)
    m = (rng.random(N) < np.where(z == 1, p_m1_g_z1, p_m1_g_z0)).astype(float)
    y = tau * m + beta * z + rng.normal(0, 1, N)
    un = y[m == 1].mean() - y[m == 0].mean()
    # stratified (matched) estimator with population weights
    strat = []
    for zz, w in [(1.0, pz1), (0.0, 1 - pz1)]:
        sel = z == zz
        strat.append(w * (y[sel & (m == 1)].mean() - y[sel & (m == 0)].mean()))
    mt = sum(strat)
    rows.append({"N": N, "unmatched_est": round(float(un), 4), "unmatched_bias": round(float(un - tau), 4),
                 "matched_est": round(float(mt), 4), "matched_bias": round(float(mt - tau), 4)})
out["hd_confounding_vs_N"] = {"tau_true": tau, "beta": beta, "rows": rows}

# (he) transport gap under support complement, vs N
tau0, tau1 = 0.3, 2.0
def tau_z(z): return tau0 + tau1 * (z - 0.5)
rows = []
for alpha in [0.0, 0.1, 0.2, 0.3]:
    tau_lab = tau0
    tau_U = tau0 + tau1 * (1.1 - 0.5)          # mean over z~U(1.0,1.2)
    tau_dep = (1 - alpha) * tau0 + alpha * tau_U
    # simulate lab-only estimators at several N: naive mean and clipped IS (both blind to U)
    sims = []
    for N in [10**3, 10**5, 10**6]:
        z = rng.random(N)                        # lab support [0,1]
        y = tau_z(z) + rng.normal(0, 0.5, N)
        naive = y.mean()
        w = np.full(N, 1 - alpha)                # density ratio constant on support
        w = np.minimum(w, 10.0)
        is_est = np.sum(w * y) / np.sum(w)
        sims.append({"N": N, "naive": round(float(naive), 4), "clipped_IS": round(float(is_est), 4)})
    rows.append({"alpha_U": alpha, "tau_lab": round(tau_lab, 4), "tau_dep": round(tau_dep, 4),
                 "transport_gap": round(tau_dep - tau_lab, 4), "lab_estimators": sims})
out["he_transport_gap"] = {"tau0": tau0, "tau1": tau1, "rows": rows}

# (hf) scaffolding interaction 2x2
tau_inn, tau_scaf, tau_int = 0.0, 0.3, 0.5
mu = {(0,0):0.0, (1,0):tau_inn, (0,1):tau_scaf, (1,1):tau_inn+tau_scaf+tau_int}
tau_sf = mu[(1,0)] - mu[(0,0)]
tau_demo = mu[(1,1)] - mu[(0,1)]
inter = tau_demo - tau_sf
out["hf_scaffolding"] = {"cells": {f"{m}{s}": round(v,4) for (m,s),v in mu.items()},
    "tau_scaffold_free": round(tau_sf,4), "tau_demo_with_scaffold": round(tau_demo,4),
    "interaction": round(inter,4), "last_mile_gap": round(tau_demo-tau_sf,4)}

# (hg) decoupling gap Monte Carlo
M = 200000
maturity = rng.beta(5, 3, M)                 # shared maturity in [0,1]
def ind(center, sharp=12):
    return (rng.random(M) < 1/(1+np.exp(-sharp*(maturity-center)))).astype(bool)
attr = ind(0.45); trans = ind(0.55); integ = ind(0.40)
p_attr, p_trans, p_int = attr.mean(), trans.mean(), integ.mean()
p_all = (attr & trans & integ).mean()
p_attr_int = (attr & integ).mean()
p_attr_int_not_trans = (attr & integ & ~trans).mean()
p_trans_not_attr = (trans & ~attr).mean()
out["hg_decoupling"] = {"P_attr": round(float(p_attr),4), "P_trans": round(float(p_trans),4),
    "P_int": round(float(p_int),4), "P_all": round(float(p_all),4),
    "P_attr_and_int": round(float(p_attr_int),4),
    "P_attr_and_int_not_trans": round(float(p_attr_int_not_trans),4),
    "P_trans_not_attr": round(float(p_trans_not_attr),4)}

print(json.dumps(out, ensure_ascii=False, indent=2))
with open("/tmp/iddt_sim_results.json","w") as f: json.dump(out,f,ensure_ascii=False,indent=2)
