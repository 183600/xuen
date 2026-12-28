import heapq
import numpy as np

DT = 0.01
A_MAX = 3.5
D_SAFE = 0.06
ALPHA1 = 3.0
ALPHA2 = 2.0
GOAL_TOL = 0.06
MAX_STEPS = 600
SEED = 20261228

TAU = 2.5
ALPHA_Z = 25.0
BETA_Z = ALPHA_Z / 4.0
ALPHA_S = 4.0
N_BASIS = 24
BASIS_H = 200.0

START = np.array([-0.8, -0.6])
GOAL = np.array([0.8, 0.6])
WORLD_MIN, WORLD_MAX, GRID_RES = -1.0, 1.0, 0.05


def demo_trajectory(amp=0.56, width=0.22, T=2.5, sign=-1.0):
    n = int(T / DT) + 1
    t = np.linspace(0.0, T, n)
    tau = t / T
    s = 10 * tau**3 - 15 * tau**4 + 6 * tau**5
    d = GOAL - START
    L = np.linalg.norm(d)
    normal = np.array([-d[1], d[0]]) / L
    bump = sign * amp * np.exp(-((s - 0.5) / width) ** 2)
    p = START[None, :] + s[:, None] * d[None, :] + bump[:, None] * normal[None, :]
    v = np.gradient(p, DT, axis=0)
    a = np.gradient(v, DT, axis=0)
    return t, s, p, v, a


def basis_matrix(s):
    s = np.atleast_1d(s)
    centers = np.linspace(0.0, 1.0, N_BASIS)
    psi = np.exp(-BASIS_H * (s[:, None] - centers[None, :]) ** 2)
    psi /= (psi.sum(axis=1, keepdims=True) + 1e-12)
    return psi


def fit_dmp(demos):
    X, Y = [], []
    for (t, s, p, v, a) in demos:
        sigma = np.exp(-ALPHA_S * t / TAU)
        f_target = TAU**2 * a - ALPHA_Z * (BETA_Z * (GOAL[None, :] - p) - TAU * v)
        X.append(basis_matrix(sigma))
        Y.append(f_target)
    X = np.vstack(X)
    Y = np.vstack(Y)
    return np.linalg.solve(X.T @ X + 1e-4 * np.eye(N_BASIS), X.T @ Y)


def fit_ensemble(demos, n_models=5, seed=123):
    rng = np.random.default_rng(seed)
    n = len(demos)
    return [fit_dmp([demos[i] for i in rng.choice(n, max(2, int(0.8 * n)), replace=True)])
            for _ in range(n_models)]


def dmp_accel(p, v, phase, W):
    sigma = float(np.clip(phase, 0.0, 1.0))
    f = basis_matrix(np.array([sigma])) @ W
    return (ALPHA_Z * (BETA_Z * (GOAL - p) - TAU * v) + f[0]) / TAU**2


def apf_accel(p, v, obstacles, kp=2.0, kd=2.5, kr=1.0, d0=1.0, kt=2.0, side=1.0):
    u = kp * (GOAL - p) - kd * v
    for c, r in obstacles:
        diff = p - c
        d = max(np.linalg.norm(diff), 1e-4)
        if d < d0:
            n = diff / d
            tang = np.array([-n[1], n[0]]) * side
            u = (u + kr * (1.0 / d - 1.0 / d0) / (d * d) * n
                 + kt * max(0.0, (d0 - d) / d0) * tang)
    return u


def qp_project(u_ref, A, b):
    m = A.shape[0]
    candidates = [u_ref]
    for i in range(m):
        ai, bi = A[i], b[i]
        denom = ai @ ai
        if denom < 1e-12:
            continue
        candidates.append(u_ref + ((bi - ai @ u_ref) / denom) * ai)
    for i in range(m):
        for j in range(i + 1, m):
            M = np.vstack([A[i], A[j]])
            if abs(np.linalg.det(M)) < 1e-9:
                continue
            try:
                candidates.append(np.linalg.solve(M, np.array([b[i], b[j]])))
            except np.linalg.LinAlgError:
                pass
    best, best_cost = None, np.inf
    for u in candidates:
        if np.all(A @ u <= b + 1e-8):
            cost = float(np.sum((u - u_ref) ** 2))
            if cost < best_cost:
                best_cost, best = cost, u
    if best is None:
        return np.zeros(2), False
    return best, True


def cbf_constraints(p, v, obstacles, d_safe=D_SAFE):
    A, b = [], []
    for c, r in obstacles:
        diff = p - c
        d = max(np.linalg.norm(diff), 1e-4)
        n = diff / d
        h = d - (r + d_safe)
        hdot = n @ v
        curv = (np.dot(v, v) - hdot**2) / d
        G = curv + (ALPHA1 + ALPHA2) * hdot + ALPHA1 * ALPHA2 * h
        A.append(-n)
        b.append(G)
    for k in range(2):
        e = np.zeros(2); e[k] = 1.0
        A.append(e); b.append(A_MAX)
        A.append(-e); b.append(A_MAX)
    return np.array(A), np.array(b)


def segment_point_dist(a, b, c):
    ab = b - a
    denom = float(ab @ ab)
    if denom < 1e-12:
        return float(np.linalg.norm(c - a))
    t = float(np.clip((c - a) @ ab / denom, 0.0, 1.0))
    return float(np.linalg.norm(c - (a + t * ab)))


def astar_path(start, goal, obstacles, d_safe=D_SAFE, res=GRID_RES,
               margin=0.02):
    n = int(round((WORLD_MAX - WORLD_MIN) / res)) + 1
    def idx(p):
        return tuple(np.clip(np.round((p - WORLD_MIN) / res).astype(int), 0, n - 1))
    def pos(ij):
        return np.array([WORLD_MIN + ij[0] * res, WORLD_MIN + ij[1] * res])
    def free(ij):
        p = pos(ij)
        return all(np.linalg.norm(p - c) >= r + d_safe + margin for c, r in obstacles)
    s_ij, g_ij = idx(start), idx(goal)
    if not free(s_ij):
        # find nearest free grid cell
        cand = [(ij, np.linalg.norm(pos(ij) - start))
                for i in range(n) for j in range(n) for ij in [(i, j)] if free(ij)]
        s_ij = min(cand, key=lambda z: z[1])[0]
    if not free(g_ij):
        cand = [(ij, np.linalg.norm(pos(ij) - goal))
                for i in range(n) for j in range(n) for ij in [(i, j)] if free(ij)]
        g_ij = min(cand, key=lambda z: z[1])[0]
    open_q = [(0.0, s_ij)]
    g_score = {s_ij: 0.0}
    came = {}
    nbrs = [(di, dj) for di in (-1, 0, 1) for dj in (-1, 0, 1) if (di, dj) != (0, 0)]
    while open_q:
        _, cur = heapq.heappop(open_q)
        if cur == g_ij:
            path = []
            node = cur
            while node in came:
                path.append(pos(node)); node = came[node]
            path.append(pos(s_ij)); path.reverse()
            return np.array(path)
        for di, dj in nbrs:
            nb = (cur[0] + di, cur[1] + dj)
            if not (0 <= nb[0] < n and 0 <= nb[1] < n) or not free(nb):
                continue
            step = np.hypot(di, dj) * res
            if di and dj:
                # avoid corner cutting
                if not free((cur[0] + di, cur[1])) or not free((cur[0], cur[1] + dj)):
                    continue
            ng = g_score[cur] + step
            if ng < g_score.get(nb, np.inf):
                g_score[nb] = ng
                came[nb] = cur
                h = np.linalg.norm(pos(nb) - pos(g_ij))
                heapq.heappush(open_q, (ng + h, nb))
    return None


def simplify_path(path, obstacles, d_safe=D_SAFE, margin=0.03):
    if path is None or len(path) <= 2:
        return path
    out = [path[0]]
    i = 0
    while i < len(path) - 1:
        j = len(path) - 1
        while j > i + 1:
            if all(segment_point_dist(path[i], path[j], c) > r + d_safe + margin
                   for c, r in obstacles):
                break
            j -= 1
        out.append(path[j])
        i = j
    return np.array(out)


def path_deviation(path, ref_path):
    d2 = ((path[:, None, :] - ref_path[None, :, :]) ** 2).sum(axis=2)
    return float(np.sqrt(d2.min(axis=1)).mean())


def trajectory_metrics(path, dt=DT):
    if len(path) < 4:
        return dict(length=0.0, jerk=0.0)
    v = np.gradient(path, dt, axis=0)
    a = np.gradient(v, dt, axis=0)
    j = np.gradient(a, dt, axis=0)
    return dict(length=float(np.sum(np.linalg.norm(np.diff(path, axis=0), axis=1))),
                jerk=float(np.mean(np.linalg.norm(j, axis=1))))


def rollout(method, obstacles, Ws, ref_path, seed=0, noise=0.08,
            gate_thr=4.0, d_safe=D_SAFE):
    rng = np.random.default_rng(seed)
    p = START.copy()
    v = np.zeros(2)
    phase = 1.0
    min_clear = np.inf
    collision = False
    path = [p.copy()]
    qp_infeas = fallback = gate_hits = 0
    inter_sum = 0.0
    plan = simplify_path(astar_path(p, GOAL, obstacles, d_safe), obstacles, d_safe) if method == "A*+CBF" else None
    plan_idx = 0
    fallback_plan = None
    fallback_idx = 0
    progress_hist = [float(np.linalg.norm(p - GOAL))]
    for step in range(MAX_STEPS):
        progress_hist.append(float(np.linalg.norm(p - GOAL)))
        stalled = (len(progress_hist) > 50 and
                   progress_hist[-50] - progress_hist[-1] < 0.015)
        if stalled:
            progress_hist = progress_hist[-20:]
        use_fb = method in ("A*+CBF", "CIL+FB")
        if method == "A*+CBF":
            if plan is None:
                u_ref = np.zeros(2)
            else:
                while (plan_idx < len(plan) - 1 and
                       np.linalg.norm(p - plan[plan_idx]) < 0.08):
                    plan_idx += 1
                target = plan[plan_idx] if plan_idx < len(plan) else GOAL
                u_ref = 5.0 * (target - p) - 3.0 * v
        elif method == "IL":
            u_ref = dmp_accel(p, v, phase, Ws[0])
        elif method == "APF+CBF":
            u_ref = apf_accel(p, v, obstacles)
        elif method in ("CIL", "CIL+FB"):
            us = np.array([dmp_accel(p, v, phase, W) for W in Ws])
            u_ref = us[0] if method == "CIL" else us.mean(axis=0)
            if method == "CIL+FB":
                std = float(np.linalg.norm(us.std(axis=0)))
                if std > gate_thr:
                    gate_hits += 1
                if fallback_plan is None and (std > gate_thr or stalled):
                    fallback_plan = simplify_path(
                        astar_path(p, GOAL, obstacles, d_safe), obstacles, d_safe)
                    fallback_idx = 0
                    fallback += 1
                if fallback_plan is not None:
                    while (fallback_idx < len(fallback_plan) - 1 and
                           np.linalg.norm(p - fallback_plan[fallback_idx]) < 0.08):
                        fallback_idx += 1
                    target = fallback_plan[fallback_idx]
                    if (fallback_idx == len(fallback_plan) - 1 and
                            np.linalg.norm(p - target) < 0.04):
                        fallback_plan = None
                    else:
                        u_ref = 5.0 * (target - p) - 3.0 * v
        else:
            raise ValueError(method)
        if noise > 0:
            u_ref = u_ref + rng.normal(0.0, noise, size=2)
        if method in ("A*+CBF", "APF+CBF", "CIL", "CIL+FB"):
            A, b = cbf_constraints(p, v, obstacles, d_safe)
            u, feasible = qp_project(u_ref, A, b)
            if not feasible:
                qp_infeas += 1
                u_fb = np.clip(-2.0 * v + 0.5 * (GOAL - p), -A_MAX, A_MAX)
                u, feas2 = qp_project(u_fb, A, b)
                if not feas2:
                    u = u_fb
                fallback += 1
        else:
            u = np.clip(u_ref, -A_MAX, A_MAX)
        inter_sum += float(np.linalg.norm(u - u_ref))
        p = p + v * DT + 0.5 * u * DT**2
        v = np.clip(v + u * DT, -2.5, 2.5)
        phase = max(0.0, phase - ALPHA_S * phase * DT / TAU)
        path.append(p.copy())
        for c, r in obstacles:
            clear = float(np.linalg.norm(p - c) - r)
            min_clear = min(min_clear, clear)
            if clear < 0.0:
                collision = True
        if np.linalg.norm(p - GOAL) < GOAL_TOL:
            break
    path = np.array(path)
    tm = trajectory_metrics(path)
    return dict(
        success=bool(np.linalg.norm(p - GOAL) < GOAL_TOL),
        collision=bool(collision),
        min_clear=float(min_clear),
        steps=len(path) - 1,
        path=path,
        path_dev=path_deviation(path, ref_path),
        length=tm["length"],
        jerk=tm["jerk"],
        qp_infeas=qp_infeas,
        fallback=fallback,
        gate_hits=gate_hits,
        intervention=inter_sum,
    )


def make_demos_bimodal(n=12, seed=7):
    rng = np.random.default_rng(seed)
    return [demo_trajectory(amp=rng.uniform(0.50, 0.62),
                            width=rng.uniform(0.20, 0.28),
                            T=rng.uniform(2.2, 2.8),
                            sign=(1.0 if i % 2 else -1.0))
            for i in range(n)]


def make_demos_unimodal(n=12, seed=7):
    rng = np.random.default_rng(seed)
    return [demo_trajectory(amp=rng.uniform(0.50, 0.62),
                            width=rng.uniform(0.20, 0.28),
                            T=rng.uniform(2.2, 2.8), sign=-1.0)
            for _ in range(n)]


if __name__ == "__main__":
    demos_uni = make_demos_unimodal()
    Ws_uni = fit_ensemble(demos_uni)
    Ws_single = [fit_dmp(demos_uni)]
    ref_path = demo_trajectory(amp=0.56, width=0.22, T=2.5)[2]
    scenarios = {
        "ID": [(np.array([0.0, 0.0]), 0.20)],
        "shift": [(np.array([0.0, -0.35]), 0.20)],
        "clutter": [(np.array([0.0, 0.0]), 0.20), (np.array([0.3, -0.5]), 0.12)],
    }
    methods = ["IL", "APF+CBF", "A*+CBF", "CIL", "CIL+FB"]
    for sc_name, obs in scenarios.items():
        for method in methods:
            Ws = Ws_single if method == "IL" else Ws_uni
            runs = [rollout(method, obs, Ws, ref_path, seed=SEED + i, noise=0.08)
                    for i in range(8)]
            def avg(k, f=float):
                return round(float(np.mean([f(r[k]) for r in runs])), 3)
            print(dict(
                scenario=sc_name, method=method,
                success=avg("success"),
                collision=avg("collision"),
                min_clear=avg("min_clear"),
                path_dev=avg("path_dev"),
                length=avg("length"),
                jerk=round(float(np.mean([r["jerk"] for r in runs])), 2),
                fallback=round(float(np.mean([r["fallback"] for r in runs])), 1),
                intervention=round(float(np.mean(
                    [r["intervention"] / max(r["steps"], 1) for r in runs])), 2),
            ))
    print("--- gate check (unimodal vs bimodal) ---")
    demos_bi = make_demos_bimodal()
    Ws_bi = fit_ensemble(demos_bi)
    for name, Ws in [("unimodal", Ws_uni), ("bimodal", Ws_bi)]:
        runs = [rollout("CIL+FB", scenarios["ID"], Ws, ref_path,
                        seed=SEED + i, noise=0.08, gate_thr=4.0) for i in range(8)]
        def avg(k):
            return round(float(np.mean([r[k] for r in runs])), 3)
        print(name, "success", avg("success"), "collision", avg("collision"),
              "gate_hits", round(float(np.mean([r["gate_hits"] for r in runs])), 1),
              "min_clear", avg("min_clear"), "path_dev", avg("path_dev"))
