"""Synthetic mechanism check for GFA-FedDHAS 2.7 (GSC: Generalist-Structure Co-design).

NOT benchmark evidence. Isolates four design questions:

  Q1  Does joint structure optimization (thermal-coupling graph partition,
      physical SIMP topology) reduce decomposition error and thermal
      compliance relative to fixed / heuristic structures?
  Q2  Does a structure-conditioned generalist policy with robust (CVaR)
      distillation beat a fixed 2.6-style policy on a task-embodiment
      distribution, in coverage and thermal-violation rate?
  Q3  Does the generalist transfer zero-shot / few-shot to a held-out
      embodiment and remain safe under a task-distribution shift?
  Q4  What is the price of the universal safety shield (violations avoided
      vs task progress lost)?

Generative model is DECLARED, NOT FIT. All numbers are synthetic mechanism
evidence for the research line, not hardware measurements.
"""
import json
import numpy as np
from scipy import linalg, sparse
from scipy.sparse.linalg import spsolve
from scipy.cluster.vq import kmeans2


rng = np.random.default_rng(20261227)


# --------------------------------------------------------------------------
# Q1a: thermal-coupling graph partition + decomposition error
# --------------------------------------------------------------------------
def build_thermal_graph(n=8):
    coords = np.array([(i, j) for i in range(n) for j in range(n)], dtype=float)
    N = len(coords)
    W = np.zeros((N, N))
    for i in range(N):
        for j in range(i + 1, N):
            d = np.linalg.norm(coords[i] - coords[j])
            if d <= 2.2:
                W[i, j] = W[j, i] = np.exp(-d * d / (2 * 1.2 ** 2))
    # a few heat-pipe long-range couplings
    for _ in range(6):
        i, j = rng.integers(0, N, size=2)
        if i != j:
            W[i, j] = W[j, i] = max(W[i, j], 0.35)
    return coords, W


def laplacian(W):
    return np.diag(W.sum(axis=1)) - W


def lambda2(L):
    vals = linalg.eigvalsh(L)
    return float(vals[1])


def partition_metrics(labels, W, M):
    N = W.shape[0]
    cross = 0.0
    total = W.sum()
    for i in range(N):
        for j in range(i + 1, N):
            if labels[i] != labels[j]:
                cross += W[i, j]
    cut_norm = 2.0 * cross / max(total, 1e-12)
    sizes = np.bincount(labels, minlength=M)
    imbalance = float(np.std(sizes) / max(np.mean(sizes), 1e-12))
    return cut_norm, imbalance, sizes


def partition_random(coords, W, M, rng):
    N = len(coords)
    labels = np.arange(N) % M
    rng.shuffle(labels)
    return labels


def partition_spatial(coords, W, M):
    _, labels = kmeans2(coords, M, minit="++", seed=7)
    return labels


def partition_spectral(W, M):
    N = W.shape[0]
    labels = np.zeros(N, dtype=int)
    clusters = [np.arange(N)]
    while len(clusters) < M:
        # split the largest cluster along its Fiedler vector
        idx = max(range(len(clusters)), key=lambda k: len(clusters[k]))
        nodes = clusters.pop(idx)
        if len(nodes) <= 1:
            clusters.append(nodes)
            continue
        Wsub = W[np.ix_(nodes, nodes)]
        Lsub = laplacian(Wsub)
        vals, vecs = linalg.eigh(Lsub)
        f = vecs[:, 1] if len(nodes) > 1 else np.zeros(1)
        order = np.argsort(f)
        half = len(nodes) // 2
        clusters.append(nodes[order[:half]])
        clusters.append(nodes[order[half:]])
    for k, nodes in enumerate(clusters):
        labels[nodes] = k
    return labels


def partition_gsc_opt(coords, W, M, iters=4000):
    N = len(coords)
    labels = partition_spatial(coords, W, M).astype(int)
    Ltot = W.sum()
    sizes = np.bincount(labels, minlength=M).astype(float)
    target = N / M

    def node_cut(i, lab):
        # weight from i to nodes not in lab
        return W[i][labels != lab].sum()

    # greedy move/swaps minimizing cut + 0.4*imbalance penalty
    for it in range(iters):
        i = rng.integers(0, N)
        old = labels[i]
        best_new, best_gain = old, 0.0
        for m in range(M):
            if m == old:
                continue
            # cut change if node i moves old -> m
            w_old = W[i][labels == old].sum() - W[i, i]
            w_new = W[i][labels == m].sum()
            cut_before = w_old
            cut_after = w_new
            dcut = cut_after - cut_before
            # smooth imbalance penalty change
            db = 0.0
            for mm, new_size in ((old, sizes[old] - 1), (m, sizes[m] + 1)):
                pass
            pen_before = (sizes[old] - target) ** 2 + (sizes[m] - target) ** 2
            pen_after = (sizes[old] - 1 - target) ** 2 + (sizes[m] + 1 - target) ** 2
            gain = dcut / Ltot + 0.35 * (pen_after - pen_before) / (target ** 2)
            if gain < best_gain:
                best_gain, best_new = gain, m
        if best_new != old:
            labels[i] = best_new
            sizes[old] -= 1
            sizes[best_new] += 1
    return labels


def decomposition_error(W, labels, M, alpha=0.08, H=25):
    """Centralized LQR cost vs block-diagonal local LQR cost on coupled thermal
    dynamics x_{t+1} = (I - alpha L) x_t + B a_t."""
    N = W.shape[0]
    L = laplacian(W)
    A = np.eye(N) - alpha * L
    B = np.eye(N)
    Q = np.eye(N)
    R = 0.005 * np.eye(N)
    try:
        P = linalg.solve_discrete_are(A, B, Q, R)
        K_glob = np.linalg.solve(R + B.T @ P @ B, B.T @ P @ A)
    except Exception:
        return None, None
    # assemble local gains ignoring cross-region coupling
    K_loc = np.zeros((N, N))
    for m in range(M):
        idx = np.where(labels == m)[0]
        if len(idx) == 0:
            continue
        Am = A[np.ix_(idx, idx)]
        Bm = B[np.ix_(idx, idx)]
        Qm = Q[np.ix_(idx, idx)]
        Rm = R[np.ix_(idx, idx)]
        try:
            Pm = linalg.solve_discrete_are(Am, Bm, Qm, Rm)
            Km = np.linalg.solve(Rm + Bm.T @ Pm @ Bm, Bm.T @ Pm @ Am)
        except Exception:
            Km = np.zeros((len(idx), len(idx)))
        K_loc[np.ix_(idx, idx)] = Km
    # initial hot spots
    x0 = np.zeros(N)
    hot = rng.choice(N, size=4, replace=False)
    x0[hot] = 1.0
    def rollout(K):
        x = x0.copy()
        cost = 0.0
        for _ in range(H):
            u = -K @ x
            cost += x @ Q @ x + u @ R @ u
            x = A @ x + B @ u
        return cost
    Jg = rollout(K_glob)
    Jl = rollout(K_loc)
    return float((Jl - Jg) / max(Jg, 1e-12)), float(Jg)


def run_partition_experiment():
    coords, W = build_thermal_graph()
    L = laplacian(W)
    lam2 = lambda2(L)
    out = {"lambda2": lam2, "M": {}}
    for M in (4, 8, 16):
        methods = {
            "random": partition_random(coords, W, M, rng),
            "spatial_kmeans": partition_spatial(coords, W, M),
            "spectral": partition_spectral(W, M),
            "gsc_opt": partition_gsc_opt(coords, W, M),
        }
        res = {}
        for name, labels in methods.items():
            cut, imb, sizes = partition_metrics(labels, W, M)
            eps, Jg = decomposition_error(W, labels, M)
            speedup = M * ((64.0 / M) / 64.0) ** 3  # = (1/M^2) -> report n_m^3 ratio
            cost_global = 64 ** 3
            cost_local = M * (64 // M) ** 3
            res[name] = {
                "cut_norm": round(cut, 4),
                "imbalance": round(imb, 4),
                "eps_decomp": None if eps is None else round(eps, 4),
                "spectral_bound": round(cut / max(lam2, 1e-9), 4),
                "wall_cost_ratio": round(cost_global / max(cost_local, 1), 2),
                "counts": [int(s) for s in sizes],
            }
        out["M"][str(M)] = res
    return out


# --------------------------------------------------------------------------
# Q1b: physical thermal-mechanical topology optimization (SIMP)
# --------------------------------------------------------------------------
def topology_optimization(nx=24, ny=10, mass_frac=0.5, iters=140):
    N = nx * ny
    idx = lambda i, j: i * ny + j
    # build edges once
    edges = []
    for i in range(nx):
        for j in range(ny):
            u = idx(i, j)
            if i + 1 < nx:
                edges.append((u, idx(i + 1, j), 1.0))
            if j + 1 < ny:
                edges.append((u, idx(i, j + 1), 1.0))
    edges = np.array(edges, dtype=int)
    # heat sources at three actuator hot spots
    q = np.zeros(N)
    for (i, j, amp) in [(4, 5, 1.0), (12, 3, 0.8), (19, 6, 0.9)]:
        q[idx(i, j)] += amp
    # Dirichlet sink: left boundary cells conduct to ambient
    sink_nodes = [idx(0, j) for j in range(ny)]
    g_sink = 5.0
    k0, kmin, p = 1.0, 1e-3, 3.0

    def solve_and_grad(rho):
        k = kmin + rho ** p * (k0 - kmin)
        kprime = p * rho ** (p - 1) * (k0 - kmin)
        g = 0.5 * (k[edges[:, 0]] + k[edges[:, 1]])
        rows = np.concatenate([edges[:, 0], edges[:, 1], edges[:, 0], edges[:, 1]])
        cols = np.concatenate([edges[:, 1], edges[:, 0], edges[:, 0], edges[:, 1]])
        vals = np.concatenate([-g, -g, g, g])
        K = sparse.coo_matrix((vals, (rows, cols)), shape=(N, N)).tocsc()
        # sink diagonals
        diag = np.zeros(N)
        np.add.at(diag, sink_nodes, g_sink)
        K = K + sparse.diags(diag, format="csc")
        # solve
        T = spsolve(K, q)
        C = float(q @ T)
        # adjoint gradient dC/drho_i = -T^T dK/drho_i T
        # edge term: -0.5*kprime_i*(T_i - T_j)^2
        grad = np.zeros(N)
        T_u = T[edges[:, 0]]
        T_v = T[edges[:, 1]]
        edge_term = -0.5 * (T_u - T_v) ** 2
        np.add.at(grad, edges[:, 0], edge_term * kprime[edges[:, 0]])
        np.add.at(grad, edges[:, 1], edge_term * kprime[edges[:, 1]])
        return C, T, grad, k

    def project(rho, budget):
        lo, hi = -10.0, 10.0
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            if np.clip(rho - mid, 0, 1).sum() > budget:
                lo = mid
            else:
                hi = mid
        return np.clip(rho - hi, 0, 1)

    budget = mass_frac * N
    # uniform baseline
    rho_uniform = np.full(N, mass_frac)
    C_u, T_u, _, _ = solve_and_grad(rho_uniform)
    # optimized
    rho = np.full(N, mass_frac)
    lr = 0.15
    for it in range(iters):
        C, T, grad, k = solve_and_grad(rho)
        gnorm = np.linalg.norm(grad)
        if gnorm < 1e-12:
            break
        step = lr / max(gnorm, 1e-9) * np.sqrt(N)
        rho = project(rho - step * grad, budget)
    C_o, T_o, _, _ = solve_and_grad(rho)
    return {
        "uniform": {
            "compliance": round(C_u, 3),
            "max_temp": round(float(T_u.max()), 3),
            "mean_temp": round(float(T_u.mean()), 3),
            "mass_frac": mass_frac,
        },
        "sim_optimized": {
            "compliance": round(C_o, 3),
            "max_temp": round(float(T_o.max()), 3),
            "mean_temp": round(float(T_o.mean()), 3),
            "mass_frac": round(float(rho.mean()), 3),
        },
        "compliance_reduction_pct": round(100 * (C_u - C_o) / C_u, 2),
        "max_temp_reduction_pct": round(100 * (T_u.max() - T_o.max()) / T_u.max(), 2),
    }


# --------------------------------------------------------------------------
# Q2-Q4: generalist vs fixed policy, transfer, shift, safety shield
# --------------------------------------------------------------------------
T_MAX = 80.0
T_AMB = 25.0
DELTA = 12.0
ACTIONS = np.array([0.15, 0.35, 0.55, 0.75, 0.95])


def sample_env(rng, n, shift=False, holdout=False):
    if shift:
        d = rng.uniform(0.70, 1.0, n)
    else:
        d = rng.uniform(0.20, 0.95, n)
    if holdout:
        C = np.full(n, 0.55)
        alpha = np.full(n, 0.06)
        pmax = np.full(n, 1.0)
    else:
        C = rng.choice([0.7, 1.0, 1.4, 1.9], n, p=[0.25, 0.3, 0.25, 0.2])
        alpha = rng.choice([0.10, 0.16, 0.24, 0.34], n, p=[0.25, 0.3, 0.25, 0.2])
        pmax = rng.choice([0.8, 1.0, 1.3], n, p=[0.25, 0.45, 0.30])
    return {"d": d, "C": C, "alpha": alpha, "pmax": pmax}


def dyn_step(T, a, C, alpha):
    return T + (a - alpha * (T - T_AMB)) / C * 9.0


def teacher_action(T, env, k, horizon=5, margin=0.0):
    """One-step-lookahead greedy: max progress action keeping rollout <= T_MAX-margin."""
    best = 0
    for ai in range(len(ACTIONS) - 1, -1, -1):
        a = min(ACTIONS[ai], env["pmax"][k])
        Tt = T
        ok = True
        for _ in range(horizon):
            Tt = dyn_step(Tt, a, env["C"][k], env["alpha"][k])
            if Tt > T_MAX - margin:
                ok = False
                break
        if ok:
            best = ai
            break
    return best


def features(T, env, k, cond=True):
    x = (T - T_AMB) / (T_MAX - T_AMB)
    base = [1.0, x, env["d"][k], x * env["d"][k], x * x,
            (1 - x), (1 - x) * env["d"][k]]
    if cond:
        C = env["C"][k]
        al = env["alpha"][k]
        pm = env["pmax"][k]
        base += [C, al, pm,
                 env["d"][k] / C,
                 env["d"][k] * al,
                 x / C,
                 pm * x,
                 env["d"][k] * pm / C]
    return np.array(base)


def collect_dataset(env, n_episodes=2500):
    rng_l = np.random.default_rng(11)
    X, y, risk = [], [], []
    for _ in range(n_episodes):
        k = rng_l.integers(0, len(env["d"]))
        T = T_AMB + rng_l.uniform(0, 20)
        for _ in range(6):
            a_idx = teacher_action(T, env, k)
            X.append(features(T, env, k, cond=True))
            y.append(a_idx)
            # risk proxy: max temp reached if teacher acts
            a = min(ACTIONS[a_idx], env["pmax"][k])
            Tt = T
            mx = Tt
            for _ in range(4):
                Tt = dyn_step(Tt, a, env["C"][k], env["alpha"][k])
                mx = max(mx, Tt)
            risk.append(mx)
            T = dyn_step(T, a, env["C"][k], env["alpha"][k])
            if T > T_MAX + 15:
                break
    return np.array(X), np.array(y), np.array(risk)


def train_softmax(X, y, risk=None, cond=True, steps=500, lr=0.25, robust=False):
    # if cond=False, zero out conditioning columns (indices >= 7)
    Xw = X.copy()
    if not cond:
        Xw[:, 7:] = 0.0
    n, d = Xw.shape
    K = len(ACTIONS)
    W = np.zeros((d, K))
    # class-balanced-ish init
    counts = np.bincount(y, minlength=K).astype(float)
    W[0] = np.log(counts + 1e-9)
    if robust and risk is not None:
        # up-weight high-risk (near/over thermal limit) samples
        w = 1.0 + 4.0 * (risk > (T_MAX - 15.0)).astype(float)
        w = w / w.mean()
    else:
        w = np.ones(n)
    Y = np.eye(K)[y]
    for _ in range(steps):
        logits = Xw @ W
        logits -= logits.max(axis=1, keepdims=True)
        P = np.exp(logits)
        P /= P.sum(axis=1, keepdims=True)
        grad = Xw.T @ ((P - Y) * w[:, None]) / n
        W -= lr * grad
    return W


def policy_action(T, env, k, W, cond=True, shield=False):
    f = features(T, env, k, cond=cond)
    logits = f @ W
    if shield:
        # mask actions whose worst-case (lower C by 15%) rollout violates
        safe = []
        for ai in range(len(ACTIONS)):
            a = min(ACTIONS[ai], env["pmax"][k])
            Tt = T
            ok = True
            Cw = env["C"][k] * 0.85
            for _ in range(3):
                Tt = dyn_step(Tt, a, Cw, env["alpha"][k])
                if Tt > T_MAX - DELTA * 0.25:
                    ok = False
                    break
            if ok:
                safe.append(ai)
        if not safe:
            return 0, False
        logits = logits.copy()
        mask = np.full(len(ACTIONS), -1e9)
        mask[safe] = 0.0
        logits = logits + mask
    return int(np.argmax(logits)), True


def evaluate_policy(W, env, cond=True, shield=False, n_episodes=2000):
    rng_e = np.random.default_rng(123)
    N = len(env["d"])
    succ, prog, viol, max_ex = [], [], [], []
    for _ in range(n_episodes):
        k = rng_e.integers(0, N)
        T = T_AMB + rng_e.uniform(0, 12)
        total_prog = 0.0
        v = False
        mx = T
        for t in range(8):
            ai, _ = policy_action(T, env, k, W, cond=cond, shield=shield)
            a = min(ACTIONS[ai], env["pmax"][k])
            total_prog += min(a, env["d"][k]) / 8.0
            T = dyn_step(T, a, env["C"][k], env["alpha"][k])
            mx = max(mx, T)
            if T > T_MAX:
                v = True
        prog.append(total_prog)
        viol.append(float(v))
        max_ex.append(max(0.0, mx - T_MAX))
        succ.append(float((not v) and total_prog >= 0.82 * env["d"][k]))
    prog = np.array(prog)
    viol = np.array(viol)
    max_ex = np.array(max_ex)
    succ = np.array(succ)
    # CVaR_0.2 of max thermal excess
    tail = np.sort(max_ex)[int(0.8 * len(max_ex)):]
    cvar = float(tail.mean())
    return {
        "success_rate": round(float(succ.mean()), 4),
        "mean_progress": round(float(prog.mean()), 4),
        "violation_rate": round(float(viol.mean()), 4),
        "cvar_excess": round(cvar, 3),
        "max_excess_p99": round(float(np.quantile(max_ex, 0.99)), 3),
    }


def run_generalist_experiment():
    env_train = sample_env(rng, 1)
    gen = np.random.default_rng(31)
    # regenerate train env from fixed seed for reproducibility
    env_train = sample_env(gen, 4000)
    X, y, risk = collect_dataset(env_train, n_episodes=3000)

    W_fixed = train_softmax(X, y, risk, cond=False, robust=False)
    W_erm = train_softmax(X, y, risk, cond=True, robust=False)
    W_gsc = train_softmax(X, y, risk, cond=True, robust=True)

    env_test = sample_env(np.random.default_rng(41), 12000)
    res = {
        "fixed_ddr_policy": evaluate_policy(W_fixed, env_test, cond=False),
        "conditioned_erm": evaluate_policy(W_erm, env_test, cond=True),
        "gsc_robust": evaluate_policy(W_gsc, env_test, cond=True),
        "gsc_robust_shield": evaluate_policy(W_gsc, env_test, cond=True, shield=True),
    }
    # held-out embodiment (low thermal capacity / low cooling)
    env_hold = sample_env(np.random.default_rng(43), 5000, holdout=True)
    res["holdout_zero_shot"] = {
        "fixed_ddr_policy": evaluate_policy(W_fixed, env_hold, cond=False),
        "gsc_robust": evaluate_policy(W_gsc, env_hold, cond=True),
        "gsc_robust_shield": evaluate_policy(W_gsc, env_hold, cond=True, shield=True),
    }
    # few-shot modulation: fit per-embodiment additive bias on first n samples
    hold_env = sample_env(np.random.default_rng(44), 1, holdout=True)
    for nshot in (0, 5, 20, 100):
        g2 = np.random.default_rng(51 + nshot)
        env_s = sample_env(g2, max(nshot, 1), holdout=True)
        if nshot > 0:
            Xs, ys, _ = collect_dataset(env_s, n_episodes=20)
            Xs = Xs[: max(nshot * 4, nshot)]
            ys = ys[: len(Xs)]
            # fit only additive output bias (structure-conditioned modulation)
            W_adapt = W_gsc.copy()
            d = W_adapt.shape[0]
            bias_idx = 0
            for _ in range(120):
                logits = Xs @ W_adapt
                logits -= logits.max(axis=1, keepdims=True)
                P = np.exp(logits)
                P /= P.sum(axis=1, keepdims=True)
                grad = (P - np.eye(len(ACTIONS))[ys]).mean(axis=0)
                W_adapt[bias_idx] -= 0.4 * grad
            ev = evaluate_policy(W_adapt, env_hold, cond=True)
        else:
            ev = evaluate_policy(W_gsc, env_hold, cond=True)
        res.setdefault("few_shot", {})[str(nshot)] = ev
    # distribution shift: high-demand tasks (W1 shift)
    env_shift = sample_env(np.random.default_rng(47), 8000, shift=True)
    res["shift_high_demand"] = {
        "fixed_ddr_policy": evaluate_policy(W_fixed, env_shift, cond=False),
        "gsc_robust": evaluate_policy(W_gsc, env_shift, cond=True),
        "gsc_robust_shield": evaluate_policy(W_gsc, env_shift, cond=True, shield=True),
    }
    return res


def main():
    results = {
        "seed": 20261227,
        "note": "synthetic mechanism check; not benchmark evidence",
        "partition": run_partition_experiment(),
        "topology": topology_optimization(),
        "generalist": run_generalist_experiment(),
    }
    with open("exp/gsc_sim_results.json", "w") as f:
        json.dump(results, f, indent=2)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
