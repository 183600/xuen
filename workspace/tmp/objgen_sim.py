"""Synthetic sanity check for object-generalized, embodiment-conditioned dual-arm control.

Compares:
  B1 (LLM-EMBC-AVD++ style): discrete object-category lookup table
      (category-keyed fixed T, kp, kd, k_h; fixed resonance model).
  Ours: object-centric canonical latent regression (log m, log L, log(W/L))
      + online effective-inertia identification for harmonic constraint.
"""
import numpy as np

rng = np.random.default_rng(7)

W_D = 8.0          # desired closed-loop bandwidth (rad/s)
ZETA = 0.8         # desired damping ratio
K_STRUCT = 300.0   # structural stiffness of arm-object mode (N/m)
C_STRUCT = 6.0     # structural damping (Ns/m)
M_ARM_NOM = 1.0    # nominal reflected arm inertia (kg)
F_DIST = 10.0      # disturbance / excitation amplitude (N)

def true_params(obj):
    m, L, W = obj
    kp = m * W_D**2
    kd = 2.0 * ZETA * m * W_D
    T = np.clip(1.2 + 0.9 * np.sqrt(m) + 1.5 * L, 1.5, 6.0)
    return kp, kd, T

def make_split():
    train, test = [], []
    # 40 training objects on a coarse grid with slight jitter
    for m in (0.3, 0.5, 0.8, 1.2, 1.8):
        for L in (0.15, 0.25, 0.4, 0.55):
            for aspect in (0.15, 0.35):
                W = L * aspect
                if len(train) < 40:
                    train.append((m * rng.uniform(0.92, 1.08),
                                  L * rng.uniform(0.95, 1.05),
                                  W * rng.uniform(0.95, 1.05)))
    # 20 held-out objects: interpolation + extrapolation (heavy / slender)
    test += [(3.0, 0.6, 0.06), (2.6, 0.7, 0.08), (2.2, 0.45, 0.05),
             (0.22, 0.12, 0.02), (0.2, 0.5, 0.04), (0.35, 0.65, 0.05),
             (0.95, 0.33, 0.07), (1.5, 0.22, 0.09), (2.0, 0.5, 0.18),
             (0.6, 0.75, 0.30), (1.05, 0.48, 0.10), (1.7, 0.35, 0.04),
             (0.45, 0.30, 0.11), (1.3, 0.60, 0.12), (2.4, 0.40, 0.20),
             (0.28, 0.20, 0.03), (0.75, 0.18, 0.06), (1.9, 0.28, 0.05),
             (1.1, 0.70, 0.21), (0.5, 0.42, 0.14)]
    return train, test

def canon_feats(objs):
    a = np.asarray(objs)
    m, L, W = a[:, 0], a[:, 1], a[:, 2]
    return np.column_stack([np.log(m), np.log(L), np.log(W / L)])

def fit_ridge(X, Y, lam=1e-3):
    Xa = np.column_stack([np.ones(len(X)), X])
    return np.linalg.solve(Xa.T @ Xa + lam * np.eye(Xa.shape[1]), Xa.T @ Y)

def predict_ridge(beta, X):
    return np.column_stack([np.ones(len(X)), X]) @ beta

def category_baseline(train):
    """B1: category string -> mean parameters (hand-crafted key table)."""
    table = {}
    for obj in train:
        m, L, W = obj
        cat = 'slender' if W / L < 0.25 else 'bulky'
        kp, kd, T = true_params(obj)
        table.setdefault(cat, []).append((T, kp, kd))
    return {k: tuple(np.mean(v, axis=0)) for k, v in table.items()}

def simulate_tracking(m, T, kp, kd, n=600):
    t = np.linspace(0.0, T, n)
    s = t / T
    r = 0.4 * (10 * s**3 - 15 * s**4 + 6 * s**5)      # C^2 reference
    rd = 0.4 * (30 * s**2 - 60 * s**3 + 30 * s**4) / T
    rdd = 0.4 * (60 * s - 180 * s**2 + 120 * s**3) / T**2
    # no feedforward compensation: m e'' + kd e' + kp e = -m r''
    dt = t[1] - t[0]
    e, ed = np.zeros(n), np.zeros(n)
    for i in range(1, n):
        acc = (-m * rdd[i - 1] - kd * ed[i - 1] - kp * e[i - 1]) / m
        ed[i] = ed[i - 1] + acc * dt
        e[i] = e[i - 1] + ed[i] * dt
    rmse = float(np.sqrt(np.mean(e**2)))
    overshoot = float(np.max(np.abs(e)) / max(np.max(r), 1e-9))
    return rmse, overshoot

def harmonic_residual(m, m_arm, k_h):
    m_tot = m + m_arm
    omega_r = np.sqrt(K_STRUCT / m_tot)
    c_v = 2.0 * 0.1 * omega_r          # structural damping (zeta=0.1)
    Z = k_h + 1j * omega_r * c_v
    plant = (K_STRUCT - m_tot * omega_r**2) + 1j * C_STRUCT * omega_r
    # transmissibility of the harmonic force difference through the impedance
    trans = F_DIST * abs(1j * omega_r * c_v) / abs(plant + Z + 1e-9)
    return float(trans)

def evaluate(objects, mode, beta=None, table=None, m_arm=M_ARM_NOM,
             adaptive=False, mass_noise=0.05):
    rmses, resids, succ = [], [], []
    for obj in objects:
        m, L, W = obj
        m_hat = m * (1.0 + mass_noise * rng.normal())
        kp_t, kd_t, T_t = true_params(obj)
        if mode == 'baseline':
            cat = 'slender' if W / L < 0.25 else 'bulky'
            T, kp, kd = table[cat]
            k_h = 150.0      # round-2 fixed formula from coupling_error=0.2
        else:
            feat = canon_feats([obj])
            pred = predict_ridge(beta, feat)[0]
            T, kp, kd = np.exp(pred)
            k_h = 150.0
        rmse, over = simulate_tracking(m, T, kp, kd)
        if adaptive:
            # online identification of effective inertia -> matched harmonic stiffness
            m_eff = m_hat + m_arm
            omega_r_hat = np.sqrt(K_STRUCT / m_eff)
            k_h = m_eff * (2.0 * omega_r_hat)**2  # impedance matched (2x critical-ish)
        resid = harmonic_residual(m, m_arm, k_h)
        rmses.append(rmse)
        resids.append(resid)
        ok = (rmse < 0.015) and (over < 0.35) and (resid < 2.0)
        succ.append(ok)
    return dict(rmse=float(np.mean(rmses)), resid=float(np.mean(resids)),
                success=float(np.mean(succ)))

train, test = make_split()
table = category_baseline(train)
Xtr = canon_feats(train)
Ytr = np.column_stack([
    np.log([true_params(o)[2] for o in train]),
    np.log([true_params(o)[0] for o in train]),
    np.log([true_params(o)[1] for o in train]),
])
beta = fit_ridge(Xtr, Ytr)

print('train/test objects:', len(train), len(test))
print('B1  (category lookup, fixed harm):', evaluate(test, 'baseline', table=table))
print('B1+ (category lookup, adaptive ):', evaluate(test, 'baseline', table=table, adaptive=True))
print('Ours (latent regression, fixed ):', evaluate(test, 'ours', beta=beta))
print('Ours (latent regression, adaptive):', evaluate(test, 'ours', beta=beta, adaptive=True))

print('\n--- unseen robot morphology (m_arm = 0.5 / 1.0 / 2.0) ---')
for ma in (0.5, 1.0, 2.0):
    b = evaluate(test, 'baseline', table=table, m_arm=ma, adaptive=False)
    o = evaluate(test, 'ours', beta=beta, m_arm=ma, adaptive=True)
    print(f"m_arm={ma:.1f}  B1 resid={b['resid']:.2f} succ={b['success']:.2f} | "
          f"Ours resid={o['resid']:.2f} succ={o['success']:.2f}")

# parameter prediction RMSE on held-out (relative error)
pred = np.exp(predict_ridge(beta, canon_feats(test)))
truth = np.array([true_params(o) for o in test])[:, [2, 0, 1]]
rel = np.mean(np.abs(pred - truth) / truth, axis=0)
print('\nrelative param error (T, kp, kd):', np.round(rel, 3))
