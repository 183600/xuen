import numpy as np

rng = np.random.default_rng(0)

T = 32          # phases per episode
D = 64          # spatial (weight-direction) dim
K = 12          # skills in bank
r = 3           # spatial rank per skill
M = 18           # global smooth temporal basis functions

# ---- bank: each skill = sum_i c_{j,i}(t) a_{j,i}  (spatio-temporal rank-r) ----
def gauss(t, mu, sig):
    return np.exp(-((t - mu) ** 2) / (2 * sig ** 2))

bank = []
for j in range(K):
    atoms = rng.normal(size=(r, D))
    atoms /= np.linalg.norm(atoms, axis=1, keepdims=True)
    mu = rng.uniform(4, T - 4, size=r)
    sig = rng.uniform(1.2, 3.0, size=r)
    env = np.stack([gauss(np.arange(T), mu[i], sig[i]) for i in range(r)])  # r x T
    bank.append((atoms, env))          # delta_j(t) = atoms^T env[:,t]

def skill_delta(j, shift=0):
    atoms, env = bank[j]
    env_shift = np.stack([np.interp(np.arange(T), np.arange(T) - shift,
                                    e, left=e[0], right=e[-1]) for e in env])
    return atoms.T @ env_shift        # D x T

# ---- query: convex combo of S skills + a global tempo shift s* ----
S = 3
idx = rng.choice(K, size=S, replace=False)
alpha = rng.dirichlet(np.ones(S))
s_star = 4.0
target = sum(alpha[k] * skill_delta(idx[k], s_star) for k in range(S))

def mse(a, b):
    return float(np.mean((a - b) ** 2))

# ---- 1) Static (U20): time-constant increment = time-average of each skill ----
static = sum(alpha[k] * skill_delta(idx[k]).mean(axis=1, keepdims=True)
             * np.ones((1, T)) for k in range(S))
# ---- 2) ST-LoRA: estimate warp, then compose time-varying increments ----
errs = {}
for align_err in [0.0, 0.5, 1.0]:
    shat = s_star + align_err
    comp = sum(alpha[k] * skill_delta(idx[k], shat) for k in range(S))
    errs[align_err] = mse(comp, target)

# ---- param counts per skill (vectors/output-space view) ----
p_static = r * D + r            # atoms + time-constant coeffs
p_st = r * D + 2 * r            # atoms + (mu,sigma) per atom -> time-varying
p_naive = T * r * D             # independent rank-r atoms per phase

# ---- 3) phase-localized vs global smooth-basis adaptation ----
win = np.zeros(T, bool)
win[20:26] = True
a_fail = rng.normal(size=D); a_fail /= np.linalg.norm(a_fail)
p = np.outer(a_fail, win.astype(float))   # sharp localized perturbation

# global smooth basis (DCT-like) adaptation: correction = a_fail * (Psi gamma)
Psi = np.stack([np.cos(np.pi * m * (np.arange(T) + 0.5) / T) for m in range(M)], axis=1)
win_proj = p.T @ a_fail / np.dot(a_fail, a_fail)        # temporal profile of perturbation
gamma, *_ = np.linalg.lstsq(Psi, win_proj, rcond=None)
corr_global = np.outer(a_fail, Psi @ gamma)
# phase-localized: add a localized atom supported on the failing window
loc = win.astype(float)
corr_local = np.outer(a_fail, loc * np.dot(win_proj, loc) / np.dot(loc, loc))

def region_mse(corr, mask):
    return float(np.mean((corr[:, mask] - p[:, mask]) ** 2))

res = {
    "fit_win_global": region_mse(corr_global, win),
    "fit_win_local": region_mse(corr_local, win),
    "leak_out_global": region_mse(corr_global, ~win),
    "leak_out_local": region_mse(corr_local, ~win),
    "energy_out_global": float(np.mean(corr_global[:, ~win] ** 2)),
    "energy_out_local": float(np.mean(corr_local[:, ~win] ** 2)),
}

print("=== temporal reconstruction MSE (target is time-varying) ===")
print(f"static U20 (time-constant): {mse(static, target):.4f}")
for e, v in errs.items():
    print(f"ST-LoRA (warp est err {e} phase): {v:.4f}")
print("\n=== params per skill ===")
print(f"static={p_static}, ST={p_st}, naive-time={p_naive}  (ST/naive={p_st/p_naive:.3f})")
print("\n=== phase-localized adaptation ===")
for k, v in res.items():
    print(f"{k}: {v:.5f}")
print("\nST vs static temporal MSE reduction:",
      f"{100*(1-errs[0.5]/mse(static,target)):.1f}% (0.5-phase align err)")
