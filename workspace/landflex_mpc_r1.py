#!/usr/bin/env python3
"""LandFlex-MPC (Round 1): 场景落地驱动的延迟感知运动控制
承接 Geo-Flex-GNN (R7)：把几何/意图高层输出落到真实执行层。
核心：延迟增广 MPC + 少量标定数据的残差动力学辨识 + CBF 安全护盾 + 场景化验收。
"""
import time
import numpy as np

# ----------------------------- basic constants -----------------------------
DT = 0.10
L = 5.0
START = np.array([0.40, 0.40])
GOAL = np.array([4.60, 4.60])
ROBOT_R = 0.14
SAFE_MARGIN = 0.18
VMAX = 1.35
AMAX = 1.0
H = 14
MAX_STEPS = 110


# ----------------------------- scenarios -----------------------------
def rot2(theta):
    c, s = np.cos(theta), np.sin(theta)
    return np.array([[c, -s], [s, c]])


def make_scenes():
    return {
        'warehouse': dict(G=np.array([[0.85, 0.15], [-0.10, 1.15]]),
                          c=0.35, b=np.array([0.03, -0.02]), delay=2,
                          proc_std=0.010, obs=[(1.60, 1.40, 0.36), (2.70, 2.60, 0.40), (1.20, 3.40, 0.32)]),
        'kitchen': dict(G=np.array([[1.50, -0.10], [0.10, 0.75]]),
                        c=0.90, b=np.array([-0.03, 0.02]), delay=4,
                        proc_std=0.008, obs=[(1.80, 1.55, 0.40), (2.35, 2.75, 0.42), (3.05, 1.80, 0.36)]),
        'outdoor': dict(G=1.2 * rot2(0.22),
                        c=0.30, b=np.array([0.04, 0.03]), delay=1,
                        proc_std=0.018, obs=[(1.50, 1.75, 0.36), (2.60, 2.45, 0.44), (3.05, 1.35, 0.30)]),
    }


NOMINAL = dict(G=np.eye(2), c=0.50, b=np.zeros(2), delay=0)


# ----------------------------- dynamics -----------------------------
def dynamics_predict(p, v, a, model):
    G, c, b = model['G'], model['c'], model['b']
    v2 = v + DT * (G @ a - c * v + b)
    p2 = p + DT * v2
    return p2, v2


def direct_state_grad(p, v, goal, obstacles, terminal=False):
    wp = 3.0 if terminal else 1.8
    gp = 2.0 * wp * (p - goal)
    gv = np.zeros(2)
    # velocity limit penalty
    speed = np.linalg.norm(v)
    if speed > VMAX:
        gv += 2.0 * 40.0 * (speed - VMAX) * (v / max(speed, 1e-9))
    # obstacle penalty (soft barrier)
    for (cx, cy, r) in obstacles:
        cxy = np.array([cx, cy])
        R = r + ROBOT_R + SAFE_MARGIN
        dvec = p - cxy
        d = np.linalg.norm(dvec)
        if d < R:
            pen = 220.0 * (R - d) ** 2 + 1200.0 * (R - d) ** 4
            gp += (440.0 * (R - d) + 4800.0 * (R - d) ** 3) * (-dvec / max(d, 1e-9))
    # boundary penalty
    lo, hi = 0.08, L - 0.08
    for k in range(2):
        if p[k] < lo:
            gp[k] += -2.0 * 80.0 * (lo - p[k])
        elif p[k] > hi:
            gp[k] += 2.0 * 80.0 * (p[k] - hi)
    return gp, gv


def state_cost(p, v, goal, obstacles, terminal=False):
    wp = 3.0 if terminal else 1.8
    cost = wp * np.sum((p - goal) ** 2)
    speed = np.linalg.norm(v)
    if speed > VMAX:
        cost += 40.0 * (speed - VMAX) ** 2
    for (cx, cy, r) in obstacles:
        cxy = np.array([cx, cy])
        R = r + ROBOT_R + SAFE_MARGIN
        d = np.linalg.norm(p - cxy)
        if d < R:
            cost += 220.0 * (R - d) ** 2 + 1200.0 * (R - d) ** 4
    lo, hi = 0.08, L - 0.08
    for k in range(2):
        if p[k] < lo:
            cost += 80.0 * (lo - p[k]) ** 2
        elif p[k] > hi:
            cost += 80.0 * (p[k] - hi) ** 2
    return cost


def mpc_cost_and_grad(p0, v0, goal, obstacles, model, U):
    G, c, b = model['G'], model['c'], model['b']
    A = 1.0 - DT * c
    Hn = U.shape[0]
    P = np.zeros((Hn + 1, 2)); V = np.zeros((Hn + 1, 2))
    P[0], V[0] = p0, v0
    for k in range(Hn):
        V[k + 1] = A * V[k] + DT * (G @ U[k]) + DT * b
        P[k + 1] = P[k] + DT * V[k + 1]
    J = 0.0
    wu = 0.035
    for k in range(1, Hn + 1):
        J += state_cost(P[k], V[k], goal, obstacles, terminal=(k == Hn))
    J += wu * np.sum(U ** 2)
    # backward
    gp, gv = direct_state_grad(P[Hn], V[Hn], goal, obstacles, terminal=True)
    gradU = np.zeros_like(U)
    for k in range(Hn - 1, -1, -1):
        gv_tot = gv + DT * gp
        gradU[k] = DT * (G.T @ gv_tot) + 2.0 * wu * U[k]
        gp_prev = gp
        gv_prev = A * gv_tot
        gp, gv = gp_prev, gv_prev
        if k >= 1:
            dcp, dcv = direct_state_grad(P[k], V[k], goal, obstacles, terminal=False)
            gp = gp + dcp
            gv = gv + dcv
    return J, gradU


def solve_mpc(p0, v0, goal, obstacles, model, U_init, iters=12):
    U = np.clip(U_init.copy(), -AMAX, AMAX)
    lr = 0.22
    for it in range(iters):
        J, g = mpc_cost_and_grad(p0, v0, goal, obstacles, model, U)
        # normalized gradient step with mild decay
        gn = np.linalg.norm(g)
        if gn < 1e-9:
            break
        step = lr / (1.0 + 0.04 * it)
        U = np.clip(U - step * g / max(1.0, gn / 1.5), -AMAX, AMAX)
    return U


# ----------------------------- safety shield -----------------------------
def _rollout_min_clearance(p, v, actions, obstacles, model, goal=None):
    """Roll out a fixed action sequence; return (safe, min_clearance, bound_ok)."""
    pp, vv = p.copy(), v.copy()
    min_clear = 1e9
    safe = True
    for a in actions:
        pp, vv = dynamics_predict(pp, vv, a, model)
        if goal is not None and np.linalg.norm(pp - goal) < 0.22:
            break
        if np.any(pp < 0.02) or np.any(pp > L - 0.02):
            safe = False
            min_clear = min(min_clear, -1.0)
        for (cx, cy, r) in obstacles:
            clear = np.linalg.norm(pp - np.array([cx, cy])) - r - ROBOT_R
            min_clear = min(min_clear, clear)
            if clear < 0.035:
                safe = False
    return safe, min_clear


def safety_shield(p, v, exec_cmd, future_tail, obstacles, model, goal=None, horizon=4):
    """Predictive backup-controller shield: override only if imminent collision.

    exec_cmd is the command about to be executed; future_tail is the queue of
    commands already committed after it plus the freshly planned tail action.
    """
    seq = [exec_cmd] + list(future_tail)
    seq = (seq + [seq[-1]] * horizon)[:horizon]
    safe, clear0 = _rollout_min_clearance(p, v, seq, obstacles, model, goal)
    if safe:
        return exec_cmd
    # candidate emergency actions
    cands = [np.zeros(2)]
    if np.linalg.norm(v) > 1e-6:
        cands.append(-AMAX * v / np.linalg.norm(v))
    for (cx, cy, r) in obstacles:
        dvec = p - np.array([cx, cy])
        d = np.linalg.norm(dvec)
        if d < 1.2:
            n = dvec / max(d, 1e-9)
            cands.append(AMAX * n)
            # tangential deflections
            tang = np.array([-n[1], n[0]])
            cands.append(AMAX * (0.75 * n + 0.66 * tang))
            cands.append(AMAX * (0.75 * n - 0.66 * tang))
    best = exec_cmd; best_clear = clear0
    for c in cands:
        c = np.clip(c, -AMAX, AMAX)
        seq_c = [c] + list(future_tail)
        seq_c = (seq_c + [seq_c[-1]] * horizon)[:horizon]
        ok, cl = _rollout_min_clearance(p, v, seq_c, obstacles, model, goal)
        if ok:
            return c
        if cl > best_clear:
            best_clear = cl; best = c
    return best


# ----------------------------- calibration / system ID -----------------------------
def simulate_calibration(scene, n_trans, seed=0):
    rng = np.random.default_rng(seed)
    p = rng.uniform(0.6, L - 0.6, 2)
    v = rng.uniform(-0.4, 0.4, 2)
    d = scene['delay']
    queue = [np.zeros(2) for _ in range(d)]
    states = [(p.copy(), v.copy())]
    actions = []
    for t in range(n_trans + d + 2):
        a_sent = rng.uniform(-AMAX, AMAX, 2)
        actions.append(a_sent)
        if d > 0:
            a_exec = queue[0]
            queue = queue[1:] + [a_sent]
        else:
            a_exec = a_sent
        p_new, v_new = dynamics_predict(p, v, a_exec, scene)
        p_new = p_new + rng.normal(0, scene['proc_std'], 2)
        p, v = p_new, v_new
        states.append((p.copy(), v.copy()))
    return dict(states=states, actions=np.array(actions), dt=DT)


def fit_residual_model(recs, max_delay=4, ridge=1e-5):
    """Estimate actuator delay + affine acceleration dynamics from calibration traces."""
    if not recs or len(recs.get('actions', [])) < 6:
        return dict(G=np.eye(2), c=0.5, b=np.zeros(2), delay=0), {'delay_err': float('nan')}
    states = recs['states']
    actions = recs['actions']
    T = len(actions)
    best_model = None
    best_err = np.inf
    best_d = 0
    for d in range(max_delay + 1):
        X, Y = [], []
        for t in range(d, T):
            p_t, v_t = states[t]
            v_next = states[t + 1][1]
            a = actions[t - d]
            y = (v_next - v_t) / DT
            X.append([a[0], a[1], v_t[0], v_t[1], 1.0])
            Y.append([y[0], y[1]])
        if len(X) < 6:
            continue
        X = np.array(X); Y = np.array(Y)
        W = np.zeros((5, 2))
        for j in range(2):
            W[:, j] = np.linalg.solve(X.T @ X + ridge * np.eye(5), X.T @ Y[:, j])
        G_hat = W[:2, :].T
        cx = -W[2, 0]; cy = -W[3, 1]
        b_hat = W[4, :]
        pred = (X[:, :2] @ G_hat.T) - np.column_stack([cx * X[:, 2], cy * X[:, 3]]) + b_hat
        err = float(np.mean(np.sum((pred - Y) ** 2, axis=1)))
        if err < best_err:
            best_err = err; best_d = d
            best_model = dict(G=G_hat, c=float(0.5 * (cx + cy)), b=b_hat, delay=d)
    if best_model is None:
        best_model = dict(G=np.eye(2), c=0.5, b=np.zeros(2), delay=0)
    return best_model, {'delay_err': best_err, 'delay': best_d}


# ----------------------------- rollouts -----------------------------
def run_episode(scene, method, seed=0, rng=None):
    if rng is None:
        rng = np.random.default_rng(seed)
    obstacles = scene['obs']
    d_true = scene['delay']
    if method == 'oracle':
        model = {k: scene[k] for k in ('G', 'c', 'b', 'delay')}
    elif method == 'naive':
        model = NOMINAL
    elif method == 'delay':
        model = dict(NOMINAL); model['delay'] = d_true
    elif method in ('landflex', 'full'):
        model = scene.get('_fit_model', NOMINAL)
    else:
        model = NOMINAL
    d_plan = model['delay']
    p = START.copy(); v = np.zeros(2)
    goal = GOAL.copy()
    queue = [np.zeros(2) for _ in range(d_true)]
    U_warm = np.zeros((H, 2))
    collided = False; min_obs_dist = 1e9
    steps = 0; succ = False; max_speed = 0.0
    for t in range(MAX_STEPS):
        obs_p = p + rng.normal(0, 0.008, 2)
        # predict state d_plan steps ahead using pending actions if delay-aware
        pp, vv = obs_p.copy(), v.copy()
        for j in range(min(d_plan, d_true)):
            a_pend = queue[j]
            pp, vv = dynamics_predict(pp, vv, a_pend, model)
        U_warm = solve_mpc(pp, vv, goal, obstacles, model, U_warm, iters=10)
        a_cmd = U_warm[0].copy()
        if method in ('full', 'oracle'):
            if d_true > 0:
                exec_cmd = queue[0]
                tail = queue[1:] + [a_cmd]
                exec_cmd = safety_shield(p, v, exec_cmd, tail, obstacles, model, goal)
                queue[0] = exec_cmd
            else:
                tail = [a_cmd]
                a_cmd = safety_shield(p, v, a_cmd, tail, obstacles, model, goal)
        # execute queue head, enqueue planned action
        if d_true > 0:
            a_exec = queue[0]
            queue = queue[1:] + [a_cmd]
        else:
            a_exec = a_cmd
        # true dynamics
        v_next = v + DT * (scene['G'] @ a_exec - scene['c'] * v + scene['b'])
        v_next = v_next + rng.normal(0, scene['proc_std'], 2)
        p_next = p + DT * v_next
        p, v = p_next, v_next
        steps = t + 1
        max_speed = max(max_speed, float(np.linalg.norm(v)))
        # collision check
        for (cx, cy, r) in obstacles:
            dist = np.linalg.norm(p - np.array([cx, cy])) - r
            min_obs_dist = min(min_obs_dist, dist)
            if dist < ROBOT_R * 0.8:
                collided = True
        if collided:
            break
        if np.linalg.norm(p - goal) < 0.22:
            succ = True
            break
    # final collision flag if inside
    return dict(success=succ, collision=collided, steps=steps,
                min_obs_dist=float(min_obs_dist), max_speed=max_speed)


def evaluate(scene, method, n_ep=24, seed=100):
    rng = np.random.default_rng(seed)
    res = [run_episode(scene, method, rng=rng) for _ in range(n_ep)]
    succ = np.mean([r['success'] for r in res])
    coll = np.mean([r['collision'] for r in res])
    steps = np.mean([r['steps'] for r in res])
    min_d = np.mean([r['min_obs_dist'] for r in res])
    to = max(0.0, 100.0 - 100*succ - 100*coll)
    return dict(succ=100*succ, coll=100*coll, timeout=to, steps=steps, min_d=min_d)


if __name__ == '__main__':
    t0 = time.time()
    scenes = make_scenes()
    for idx, (name, sc) in enumerate(scenes.items()):
        recs = simulate_calibration(sc, n_trans=30, seed=7 + idx)
        fit, info = fit_residual_model(recs)
        sc['_fit_model'] = fit
        print(f"[calib] {name:9s} true_d={sc['delay']} est_d={fit['delay']} "
              f"G_est={np.round(fit['G'],3).tolist()} c_est={fit['c']:.3f} "
              f"mse={info.get('delay_err', float('nan')):.3e}")

    print("\n" + "=" * 86)
    print("LandFlex-MPC (Round 1) | scene landing & motion control")
    print("=" * 86)
    methods = [('naive', 'B0 Nominal MPC (sim-only)'),
               ('delay', 'B1 Delay-aware MPC (nominal dyn)'),
               ('landflex', 'B2 LandFlex-MPC (ID+delay, no shield)'),
               ('full', 'B3 LandFlex-MPC + safety shield'),
               ('oracle', 'B4 Oracle model + shield')]
    aggregate = {m: [] for m, _ in methods}
    for name, sc in scenes.items():
        print(f"\n--- Scene: {name} (delay={sc['delay']}, friction c={sc['c']}) ---")
        for m, label in methods:
            r = evaluate(sc, m, n_ep=10, seed=1234)
            aggregate[m].append(r)
            print(f"  {label:38s} | succ={r['succ']:5.1f}% | coll={r['coll']:5.1f}% | "
                  f"timeout={r['timeout']:4.1f}% | steps={r['steps']:5.1f} | min_obs={r['min_d']:.3f}")
    print("\n--- Mean over 3 deployment scenes ---")
    for m, label in methods:
        rs = aggregate[m]
        print(f"  {label:38s} | succ={np.mean([r['succ'] for r in rs]):5.1f}% | "
              f"coll={np.mean([r['coll'] for r in rs]):5.1f}% | "
              f"timeout={np.mean([r['timeout'] for r in rs]):4.1f}% | "
              f"min_obs={np.mean([r['min_d'] for r in rs]):.3f}")

    print("\n--- Few-shot calibration (scene=kitchen, B2 no shield) ---")
    sc = scenes['kitchen']
    for n in (0, 2, 4, 8, 16, 30):
        recs = simulate_calibration(sc, n_trans=n, seed=77) if n > 0 else None
        fit, _ = fit_residual_model(recs)
        sc['_fit_model'] = fit
        r = evaluate(sc, 'landflex', n_ep=6, seed=1234)
        print(f"  n_calib={n:2d} | est_d={fit['delay']} | c_est={fit['c']:.2f} | "
              f"succ={r['succ']:5.1f}% | coll={r['coll']:5.1f}% | min_obs={r['min_d']:.3f}")
    print(f"\nElapsed: {time.time() - t0:.2f}s")
