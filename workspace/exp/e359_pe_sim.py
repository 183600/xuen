import numpy as np, json

rng = np.random.default_rng(20261227)
T_MAX = 0.85
DELTAS = np.array([-0.20, -0.10, 0.0, 0.10, 0.20])
A = len(DELTAS)
PROFILES = np.array([
    [-0.8, 1.5, 0.2],   # cool-seeking, thermally sensitive
    [ 0.0, 1.0, 0.5],   # neutral
    [ 0.8, 0.7, 0.2],   # heat-seeking, less sensitive
])
N_TRAIN, N_TEST = 2400, 1200

def sample(n):
    p_id = rng.integers(0, 3, size=n)
    p = PROFILES[p_id]
    T = rng.uniform(0.25, 0.95, size=n)
    load = rng.uniform(0.2, 1.0, size=n)
    intent = rng.integers(0, 2, size=n)
    return p_id, p, T, load, intent

def costs(T, load, intent, p):
    comfort, sens = p[:, 0], p[:, 1]
    target = np.where(intent == 1, 0.20, -0.20) + 0.35 * comfort
    d = DELTAS[None, :]
    task = 0.8 * (d - target[:, None]) ** 2
    Tn = T[:, None] + d * load[:, None]
    thr = 8.0 * sens[:, None] * np.maximum(0.0, Tn - T_MAX) + 0.15 * (Tn > T_MAX)
    energy = 0.05 * np.abs(np.arange(A)[None, :] - 2)
    return task + thr + energy, Tn

def standardize_fit(X):
    mu = X.mean(0); sd = X.std(0) + 1e-8
    mu[0] = 0.0; sd[0] = 1.0
    return mu, sd

def build_features(T, load, intent, p, use_profile=False):
    cols = [np.ones_like(T), T, load, intent.astype(float), T * load]
    if use_profile:
        cols += [p[:, 0], p[:, 1]]
    return np.stack(cols, axis=1)

def teacher_attr(T, load, intent, p, y, use_profile=False):
    C, _ = costs(T, load, intent, p)
    tau = 0.18
    z = -C / tau
    z = z - z.max(1, keepdims=True)
    q = np.exp(z); q /= q.sum(1, keepdims=True)
    # numerical gradient of C wrt raw features used by student
    grad = np.zeros((len(T), A, 7))
    eps = 1e-3
    base = {'T': T, 'load': load, 'intent': intent.astype(float), 'comfort': p[:, 0], 'sens': p[:, 1]}
    feats = [('T', 1), ('load', 2), ('intent', 3), ('T*load', 4)]
    if use_profile:
        feats += [('comfort', 5), ('sens', 6)]
    for name, idx in feats:
        if name == 'T*load':
            f_plus = T + eps; f_minus = T - eps
        elif name == 'intent':
            f_plus = base['intent'] + eps; f_minus = base['intent'] - eps
        elif name == 'comfort':
            f_plus = base['comfort'] + eps; f_minus = base['comfort'] - eps
        elif name == 'sens':
            f_plus = base['sens'] + eps; f_minus = base['sens'] - eps
        else:
            f_plus = base[name] + eps; f_minus = base[name] - eps
        # build perturbed parameter sets
        Tp, lp, ip, cp, sp = T, load, intent, p[:, 0], p[:, 1]
        if name == 'T': Tp = f_plus
        elif name == 'load': lp = f_plus
        elif name == 'intent': ip = f_plus
        elif name == 'T*load': Tp = f_plus
        elif name == 'comfort': cp = f_plus
        elif name == 'sens': sp = f_plus
        Cp, _ = costs(Tp, lp, ip, np.stack([cp, sp, p[:, 2]], axis=1))
        Tm, lm, im, cm, sm = T, load, intent, p[:, 0], p[:, 1]
        if name == 'T': Tm = f_minus
        elif name == 'load': lm = f_minus
        elif name == 'intent': im = f_minus
        elif name == 'T*load': Tm = f_minus
        elif name == 'comfort': cm = f_minus
        elif name == 'sens': sm = f_minus
        Cm, _ = costs(Tm, lm, im, np.stack([cm, sm, p[:, 2]], axis=1))
        dC = (Cp - Cm) / (2 * eps)
        grad[:, :, idx] = dC
    # attribution of log policy for teacher-chosen action
    idx = np.arange(len(T))
    g_y = grad[idx, y, :]
    g_bar = np.einsum('na,nak->nk', q, grad)
    attr = -(1.0 / tau) * (g_y - g_bar)
    attr = attr / (np.linalg.norm(attr, axis=1, keepdims=True) + 1e-9)
    return q, attr

def softmax(z):
    z = z - z.max(1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(1, keepdims=True)

def train_student(Xtr, ytr, qtr, Ttr, loadtr, use_profile, use_expl, attr_teacher=None, iters=900, lr=0.35, beta=0.05, lam_th=1.0):
    n, D = Xtr.shape
    mu, sd = standardize_fit(Xtr)
    Xs = (Xtr - mu) / sd
    Y = np.zeros((n, A)); Y[np.arange(n), ytr] = 1.0
    W = rng.normal(0, 0.05, size=(D, A))
    v = np.maximum(0.0, Ttr[:, None] + DELTAS[None, :] * loadtr[:, None] - T_MAX)
    v2 = v ** 2
    for it in range(iters):
        S = Xs @ W
        P = softmax(S)
        G_logits = (P - Y) / n
        # thermal regularizer gradient
        ev = P * v2
        Rv = ev.sum(1, keepdims=True)
        G_logits += lam_th * (P * v2 - P * Rv) / n
        G = Xs.T @ G_logits
        # explanation consistency (stop-gradient on P inside attribution)
        if use_expl:
            u = Y - P
            attr_s = W @ u.T  # D x n
            diff = attr_s.T - attr_teacher  # n x D
            G_attr = (2.0 / n) * (diff.T @ u)  # D x A
            G += beta * G_attr
        # L2
        G += 1e-3 * W
        W -= lr * G
    return W, mu, sd

pid_tr, p_tr, T_tr, load_tr, int_tr = sample(N_TRAIN)
C_tr, Tn_tr = costs(T_tr, load_tr, int_tr, p_tr)
y_tr = C_tr.argmin(1)
q_tr, attr_tr = teacher_attr(T_tr, load_tr, int_tr, p_tr, y_tr, use_profile=True)

pid_te, p_te, T_te, load_te, int_te = sample(N_TEST)
C_te, Tn_te = costs(T_te, load_te, int_te, p_te)
y_te = C_te.argmin(1)
q_te, attr_te = teacher_attr(T_te, load_te, int_te, p_te, y_te, use_profile=True)

def evaluate(W, mu, sd, Xraw, use_profile, use_expl, label):
    Xs = (Xraw - mu) / sd
    P = softmax(Xs @ W)
    a_raw = P.argmax(1)
    unsafe = Tn_te[np.arange(len(a_raw)), a_raw] > T_MAX
    a = a_raw.copy()
    a[unsafe] = np.argmin(Tn_te[unsafe], axis=1)
    proj_rate = float(unsafe.mean())
    cost_sel = C_te[np.arange(len(a)), a]
    viol = (Tn_te[np.arange(len(a)), a] > T_MAX)
    agree = (a == y_te).mean()
    # explanation cosine for student vs teacher (use teacher action y_te)
    u = np.zeros((len(a), A)); u[np.arange(len(a)), y_te] = 1.0; u -= P
    attr_s = (W @ u.T).T
    # align dimensions: baseline has 5 features, compare on available feature dims? compute on common 5 or all 7
    if use_profile:
        attrs, attrt = attr_s, attr_te
    else:
        attrs, attrt = attr_s[:, :5], attr_te[:, :5]
    cos = np.sum(attrs * attrt, 1) / (np.linalg.norm(attrs, axis=1) * np.linalg.norm(attrt, axis=1) + 1e-9)
    per_prof = [float(viol[pid_te == k].mean()) for k in range(3)]
    # counterfactual validity: perturb T by +/-0.05 and check sign of action delta change matches teacher? simplified: stability
    res = dict(method=label, agreement=float(agree), mean_cost=float(cost_sel.mean()),
               violation_rate=float(viol.mean()), worst_profile_violation=max(per_prof),
               per_profile_violation=per_prof, expl_cosine=float(cos.mean()),
               projection_rate=proj_rate, n_params=int(W.size))
    return res

methods = []
# DDR baseline: no profile features, no explanation
W0, mu0, sd0 = train_student(build_features(T_tr, load_tr, int_tr, p_tr, False), y_tr, q_tr, T_tr, load_tr, False, False, iters=900)
methods.append(evaluate(W0, mu0, sd0, build_features(T_te, load_te, int_te, p_te, False), False, False, "DDR (no profile, no expl)"))
# +Profile
Xp_tr = build_features(T_tr, load_tr, int_tr, p_tr, True)
Xp_te = build_features(T_te, load_te, int_te, p_te, True)
W1, mu1, sd1 = train_student(Xp_tr, y_tr, q_tr, T_tr, load_tr, True, False, iters=900)
methods.append(evaluate(W1, mu1, sd1, Xp_te, True, False, "+Profile"))
# +Profile +Explain
W2, mu2, sd2 = train_student(Xp_tr, y_tr, q_tr, T_tr, load_tr, True, True, attr_tr, iters=900)
methods.append(evaluate(W2, mu2, sd2, Xp_te, True, True, "+Profile+Explain (PE)"))

# Oracle: teacher itself
a_or = y_te
viol_or = (Tn_te[np.arange(len(a_or)), a_or] > T_MAX)
print(json.dumps({"oracle": {"agreement":1.0, "mean_cost":float(C_te[np.arange(len(a_or)), a_or].mean()),
                              "violation_rate":float(viol_or.mean()),
                              "worst_profile_violation":float(max(viol_or[pid_te==k].mean() for k in range(3)))},
                  "methods": methods}, ensure_ascii=False, indent=2))
