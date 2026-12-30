#!/usr/bin/env python3
"""MOSAIC v8: Motion-planning-grounded Open-Source Adaptive Imitation Cycle.
第 8 轮(新循环第 1 轮)灵感循环产物, 承接第 7 轮 Geo-Flex-GNN.
运行: python mosaic_v8.py"""
import numpy as np

SEED = 20261230
SIZE = 20.0
N_OBS = 8
N_NODES = 90
KNN = 7
N_RAYS = 12
MAX_STEPS = 120
N_ROBOTS = 10
N_TASKS = 5
EP_COMBO = 3
R_DEMO = 0.35
W_TRUE_GEO = np.array([2.2, 1.8, 0.6, -0.8, 0.6, 0.0])
W_TRUE_BARE = np.array([2.2, 0.6, 0.0])
TAU_EXP = 0.6
PERC_SIGMA = 0.25
MARGIN = 0.05
P_FN, P_FP, CRUSH = 0.03, 0.02, 0.9
TAU_D, Q_BUDGET = 0.12, 300
ETA_TRUST, TAU_TRUST, K_VERIFY = 0.25, 0.5, 3
R_BAR_SIG = 0.35
INNOV_PROB, INNOV_TOPK = 0.30, 30
BC_STEPS, BC_LR = 300, 0.15
FT_STEPS, FT_LR = 15, 0.08
DIM = {'geo': 6, 'bare': 3}


def softmax(z):
    z = z - z.max()
    e = np.exp(z)
    return e / e.sum()


class Scene:
    def __init__(self, rng):
        self.obstacles = []
        corners = np.array([[1.5, 1.5], [SIZE - 1.5, 1.5],
                            [1.5, SIZE - 1.5], [SIZE - 1.5, SIZE - 1.5]])
        tries = 0
        while len(self.obstacles) < N_OBS and tries < 300:
            tries += 1
            x, y = rng.uniform(2.5, SIZE - 2.5, 2)
            R = rng.uniform(1.2, 2.4)
            if np.all(np.linalg.norm(corners - np.array([x, y]), axis=1) > R + 2.2):
                self.obstacles.append((x, y, R))

    def clearance(self, pts):
        pts = np.atleast_2d(np.asarray(pts, float))
        dmin = np.full(len(pts), 1e9)
        for x, y, R in self.obstacles:
            d = np.linalg.norm(pts - np.array([x, y]), axis=1) - R
            dmin = np.minimum(dmin, d)
        b = np.minimum.reduce([pts[:, 0], pts[:, 1], SIZE - pts[:, 0], SIZE - pts[:, 1]])
        return np.minimum(dmin, b)


def segment_clearance(scene, a, b, n=12):
    ts = np.linspace(0.0, 1.0, n)[:, None]
    pts = np.asarray(a)[None, :] * (1 - ts) + np.asarray(b)[None, :] * ts
    return float(scene.clearance(pts).min())


class Graph:
    def __init__(self):
        self.P = None
        self.CL = None
        self.MU_C = None
        self.MU_W = None
        self.TAU = None
        self.adj = None
        self.E = {}

    def edge_key(self, i, j):
        return (i, j) if i < j else (j, i)

    def seg_cl(self, i, j):
        return self.E[self.edge_key(i, j)]


def build_graph(scene, rng):
    g = Graph()
    pts = []
    guard = 0
    while len(pts) < N_NODES and guard < 20000:
        guard += 1
        p = rng.uniform(0.6, SIZE - 0.6, 2)
        if scene.clearance(p)[0] > 0.55:
            pts.append(p)
    g.P = np.array(pts)
    g.CL = scene.clearance(g.P)
    mu_c, mu_w = [], []
    for p in g.P:
        blocked = 0
        ray_d = []
        for k in range(N_RAYS):
            ang = 2.0 * np.pi * k / N_RAYS
            steps = np.arange(1, 13)[:, None] * 0.35 * np.array([np.cos(ang), np.sin(ang)])
            c = scene.clearance(p + steps)
            idx = int(np.argmax(c < 0.0)) if np.any(c < 0.0) else 12
            ray_d.append(idx * 0.35)
            if idx < 12:
                blocked += 1
        mu_c.append(blocked / N_RAYS)
        mu_w.append(min(float(np.mean(ray_d)) / 2.5, 1.0))
    g.MU_C = np.array(mu_c)
    g.MU_W = np.array(mu_w)
    g.TAU = ['narrow' if w < 0.45 else 'free' for w in g.MU_W]
    D = np.linalg.norm(g.P[:, None, :] - g.P[None, :, :], axis=2)
    np.fill_diagonal(D, np.inf)
    g.adj = [[] for _ in range(N_NODES)]
    for i in range(N_NODES):
        order = np.argsort(D[i])
        cnt = 0
        for j in order:
            if cnt >= KNN:
                break
            if j in g.adj[i] or D[i, j] > 6.0:
                continue
            seg = segment_clearance(scene, g.P[i], g.P[j])
            if seg < 0.45:
                continue
            g.E[g.edge_key(i, j)] = seg
            g.adj[i].append(j)
            g.adj[j].append(i)
            cnt += 1
    for i in range(N_NODES):
        if g.TAU[i] == 'free' and len(g.adj[i]) <= 2:
            g.TAU[i] = 'bottleneck'
    return g


def reachable(g, s, t, rmin):
    seen = {s}
    stack = [s]
    ok = {i for i in range(N_NODES) if g.CL[i] >= rmin}
    while stack:
        u = stack.pop()
        if u == t:
            return True
        for v in g.adj[u]:
            if v not in seen and v in ok and g.seg_cl(u, v) >= rmin:
                seen.add(v)
                stack.append(v)
    return False


def cand_features(g, cur, cands, goal_pt, r, noisy, rng):
    rows = []
    dcur = np.linalg.norm(g.P[cur] - goal_pt)
    for j in cands:
        rel = min(g.seg_cl(cur, j), g.CL[j]) / r
        if noisy:
            rel = rel * np.exp(rng.normal(0.0, PERC_SIGMA))
        dj = np.linalg.norm(g.P[j] - goal_pt)
        prog = (dcur - dj) / 4.0
        v = g.P[j] - g.P[cur]
        w = goal_pt - g.P[cur]
        aln = float(np.clip(np.dot(v, w) / (np.linalg.norm(v) * np.linalg.norm(w) + 1e-9), -1, 1))
        dstep = float(np.linalg.norm(g.P[j] - g.P[cur])) / 6.0
        rows.append([prog, rel / 2.0, g.MU_W[j], dstep, aln, 1.0])
    return np.array(rows)


def expert_action(g, cur, cands, goal_pt, r, mode, rng, use_feas=True):
    X = cand_features(g, cur, cands, goal_pt, r, noisy=False, rng=rng)
    if mode == 'bare':
        X = X[:, [0, 4, 5]]
    Wt = W_TRUE_GEO if mode == 'geo' else W_TRUE_BARE
    s = X @ Wt
    if use_feas:
        mask = np.full(len(cands), -1e9)
        any_f = False
        for a, j in enumerate(cands):
            if min(g.seg_cl(cur, j), g.CL[j]) >= r:
                mask[a] = s[a]
                any_f = True
        if not any_f:
            return None, X
        p = softmax(mask / TAU_EXP)
    else:
        p = softmax(s / TAU_EXP)
    return int(rng.choice(len(cands), p=p)), X


def hist_of(cls):
    h, _ = np.histogram(np.clip(np.asarray(cls, float), 0.0, 1.0), bins=10, range=(0.0, 1.0))
    h = h.astype(float) + 1e-3
    return h / h.sum()


def kl(p, q):
    return float(np.sum(p * np.log(p / q)))


def pack(X_list, ys, dim, K=8):
    Xp = np.zeros((len(X_list), K, dim))
    mk = np.zeros((len(X_list), K))
    yv = np.zeros(len(X_list), int)
    for i, (x, y) in enumerate(zip(X_list, ys)):
        k = min(len(x), K)
        Xp[i, :k] = x[:k]
        mk[i, :k] = 1.0
        yv[i] = y
    return Xp, mk, yv


def grad_ce(Xp, mk, yv, w):
    Z = Xp @ w
    Z = np.where(mk > 0, Z, -1e9)
    Z = Z - Z.max(2, keepdims=True)
    P = np.exp(Z) * mk
    P = P / (P.sum(2, keepdims=True) + 1e-12)
    oh = np.zeros_like(P)
    oh[np.arange(len(yv)), yv] = 1.0
    return np.einsum('nk,nkd->nd', P - oh, Xp) / max(len(yv), 1)


def train(X_list, ys, dim, steps, lr):
    if not X_list:
        return np.zeros(dim)
    Xp, mk, yv = pack(X_list, ys, dim)
    w = np.zeros(dim)
    for _ in range(steps):
        w -= lr * grad_ce(Xp, mk, yv, w)
    return w


def finetune(buf, w0, dim):
    X_list = [b[0] for b in buf]
    ys = [b[1] for b in buf]
    w = w0.copy()
    Xp, mk, yv = pack(X_list, ys, dim)
    for _ in range(FT_STEPS):
        w -= FT_LR * grad_ce(Xp, mk, yv, w)
    return w


def collect_demos(g, task, rng, mode):
    Xs, ys, visited = [], [], []
    n_ok = 0
    for _ in range(14):
        cur = task['start']
        path = [cur]
        ok = False
        for _ in range(200):
            if cur == task['goal']:
                ok = True
                break
            cands = g.adj[cur]
            a, _ = expert_action(g, cur, cands, task['goal_pt'], R_DEMO, mode, rng,
                                 use_feas=(mode == 'geo'))
            if a is None:
                break
            nb = cands[a]
            if min(g.seg_cl(cur, nb), g.CL[nb]) < R_DEMO * CRUSH:
                break
            cur = nb
            path.append(cur)
        if ok:
            n_ok += 1
            visited.extend(path)
            for node in path[:-1]:
                cands = g.adj[node]
                a, _ = expert_action(g, node, cands, task['goal_pt'], R_DEMO, mode, rng,
                                     use_feas=(mode == 'geo'))
                if a is None:
                    continue
                Xn = cand_features(g, node, cands, task['goal_pt'], R_DEMO, noisy=True, rng=rng)
                if mode == 'bare':
                    Xn = Xn[:, [0, 4, 5]]
                Xs.append(Xn)
                ys.append(a)
    dep_hist = hist_of([g.CL[v] / 2.0 for v in visited]) if visited else hist_of([0.5])
    return Xs, ys, visited, dep_hist, n_ok


def mine_innov(g, W_base):
    scored = []
    for (i, j), seg in g.E.items():
        if g.TAU[i] == 'free' and g.TAU[j] == 'free':
            continue
        W_local = (g.MU_W[i] / (g.MU_C[i] + 0.05) + g.MU_W[j] / (g.MU_C[j] + 0.05)) / 2.0
        scored.append((W_base / (W_local + 0.01), i, j))
    scored.sort(key=lambda x: -x[0])
    adj = {}
    for s, i, j in scored[:INNOV_TOPK]:
        adj.setdefault(i, []).append(j)
        adj.setdefault(j, []).append(i)
    return adj


class Package:
    __slots__ = ('id', 'ver', 'parent', 'theta', 'dep_hist', 'r_bar',
                 'trust', 'license', 'streak', 'n_ep', 'n_succ')

    def __init__(self, pid, ver, parent, theta, dep_hist, r_bar):
        self.id = pid
        self.ver = ver
        self.parent = parent
        self.theta = np.array(theta, dtype=float)
        self.dep_hist = dep_hist
        self.r_bar = float(r_bar)
        self.trust = 0.5
        self.license = 'experimental'
        self.streak = 0
        self.n_ep = 0
        self.n_succ = 0


def init_eco(w_bc, dep_hist):
    eco = {'packages': {}, 'next_id': 0, 'n_dep': 0, 'n_verified': 0, 'calib': []}
    for rb in (0.40, 0.75, 1.10):
        p = Package(eco['next_id'], 1, None, w_bc, dep_hist, rb)
        eco['next_id'] += 1
        eco['packages'][p.id] = p
    return eco


def install(eco, r, rng):
    cands = [p for p in eco['packages'].values() if p.license != 'deprecated']
    if not cands:
        cands = list(eco['packages'].values())
    wts = np.array([np.exp(p.trust / TAU_TRUST) *
                    np.exp(-((r - p.r_bar) / R_BAR_SIG) ** 2) for p in cands])
    tot = wts.sum()
    return cands[int(rng.choice(len(cands), p=wts / tot))]


def rollback_target(eco, pkg):
    pid = pkg.parent
    while pid is not None:
        anc = eco['packages'].get(pid)
        if anc is None:
            return None
        if anc.license == 'verified':
            return anc
        pid = anc.parent
    return None


def eco_update(eco, pkg, success, ci_fail, crashed, r):
    pkg.n_ep += 1
    pkg.n_succ += int(success)
    ok = success and ci_fail == 0 and not crashed
    eco['calib'].append((pkg.trust, ok))
    pkg.r_bar = 0.8 * pkg.r_bar + 0.2 * r
    if crashed or ci_fail >= 3:
        pkg.license = 'deprecated'
        eco['n_dep'] += 1
        pkg.streak = 0
        anc = rollback_target(eco, pkg)
        base = anc.theta if anc is not None else pkg.theta
        npkg = Package(eco['next_id'], pkg.ver + 1, pkg.id, base, pkg.dep_hist, pkg.r_bar)
        eco['next_id'] += 1
        eco['packages'][npkg.id] = npkg
        return npkg
    if ok:
        pkg.streak += 1
        if pkg.streak >= K_VERIFY and pkg.license == 'experimental':
            pkg.license = 'verified'
            eco['n_verified'] += 1
    else:
        pkg.streak = 0
    return pkg


def run_episode(cfg, g, task, r, theta_ref, eco, dagger, innov, rng, st):
    pkg = install(eco, r, rng) if cfg['eco'] else None
    theta = pkg.theta if cfg['eco'] else theta_ref[0]
    dep_ref = pkg.dep_hist if cfg['eco'] else task['dep_hist']
    cur = task['start']
    visited = [min(g.CL[cur] / 2.0, 1.0)]
    ci_fail = 0
    crashed = False
    success = False
    queries = 0
    buf = []
    kl_sum = 0.0
    kl_n = 0
    for t in range(MAX_STEPS):
        if cur == task['goal']:
            success = True
            break
        cands = g.adj[cur]
        if not cands:
            break
        X = cand_features(g, cur, cands, task['goal_pt'], r, noisy=True, rng=rng)
        if cfg['mode'] == 'bare':
            X = X[:, [0, 4, 5]]
        a = None
        if cfg['dagger'] and len(visited) >= 3 and t % 3 == 0:
            d = kl(hist_of(visited), dep_ref)
            kl_sum += d
            kl_n += 1
            if d > TAU_D and dagger['budget'] > 0 and rng.random() < min(1.0, d / TAU_D):
                a_exp, _ = expert_action(g, cur, cands, task['goal_pt'], r, cfg['mode'], rng)
                if a_exp is not None:
                    dagger['budget'] -= 1
                    queries += 1
                    buf.append((X, a_exp))
                    a = a_exp
        if a is None and cfg['innov'] and rng.random() < INNOV_PROB:
            lst = innov.get(cur)
            if lst:
                nb = lst[int(rng.integers(len(lst)))]
                if nb in cands:
                    true_cl = min(g.seg_cl(cur, nb), g.CL[nb])
                    if cfg['innov_ci']:
                        st['innov_uses'] += 1
                        if true_cl >= r:
                            a = cands.index(nb)
                        else:
                            st['innov_blocked'] += 1
                    else:
                        st['innov_uses'] += 1
                        if true_cl < r:
                            st['innov_polluted'] += 1
                        a = cands.index(nb)
        if a is None:
            p = softmax(X @ theta)
            a = int(rng.choice(len(cands), p=p))
        nb = g.adj[cur][a]
        true_cl = min(g.seg_cl(cur, nb), g.CL[nb])
        move = True
        if true_cl < r * CRUSH:
            actual = 'crush'
        elif true_cl < r:
            actual = 'graze'
        else:
            actual = 'ok'
        if cfg['ci']:
            if true_cl < r:
                ci_pass = rng.random() < P_FN
            elif true_cl < r + MARGIN:
                ci_pass = False
            else:
                ci_pass = rng.random() >= P_FP
            if not ci_pass:
                ci_fail += 1
                st['ci_blocks'] += 1
                move = False
            elif actual == 'crush':
                crashed = True
                st['crashes'] += 1
                break
        else:
            if actual == 'crush':
                crashed = True
                st['crashes'] += 1
                break
        if move:
            cur = nb
            visited.append(min(g.CL[cur] / 2.0, 1.0))
            if actual == 'graze':
                st['grazes'] += 1
    st['kl_sum'] += kl_sum
    st['kl_n'] += kl_n
    if cfg['dagger']:
        dagger['used'] += queries
        if buf and ((not cfg['eco']) or success):
            w0 = pkg.theta if cfg['eco'] else theta_ref[0]
            w2 = finetune(buf, w0, DIM[cfg['mode']])
            if cfg['eco']:
                pkg.theta = w2
            else:
                theta_ref[0] = w2
    st['eps'] += 1
    st['succ'] += int(success)
    if success:
        st['steps_sum'] += t + 1
        st['steps_n'] += 1
    if cfg['eco'] and pkg is not None:
        eco_update(eco, pkg, success, ci_fail, crashed, r)


CONFIGS = [
    ('B1 DIM-MW(简化·无几何)', dict(mode='bare', ci=False, dagger=False, eco=False, innov=False, innov_ci=False)),
    ('B2 Geo-Flex-GNN(R7)', dict(mode='geo', ci=False, dagger=False, eco=False, innov=True, innov_ci=False)),
    ('B3 MOSAIC-eco(无纠偏)', dict(mode='geo', ci=True, dagger=False, eco=True, innov=True, innov_ci=True)),
    ('B4 MOSAIC-dagger(单包)', dict(mode='geo', ci=True, dagger=True, eco=False, innov=True, innov_ci=True)),
    ('B5 MOSAIC-full', dict(mode='geo', ci=True, dagger=True, eco=True, innov=True, innov_ci=True)),
]


def main():
    rng = np.random.default_rng(SEED)
    corner_pairs = [((1.5, 1.5), (SIZE - 1.5, SIZE - 1.5)),
                    ((SIZE - 1.5, 1.5), (1.5, SIZE - 1.5)),
                    ((1.5, SIZE - 1.5), (SIZE - 1.5, 1.5)),
                    ((SIZE - 1.5, SIZE - 1.5), (1.5, 1.5))]
    tasks = []
    for idx in range(N_TASKS):
        s_pt, g_pt = corner_pairs[idx % 4]
        for attempt in range(40):
            scene = Scene(rng)
            g = build_graph(scene, rng)
            start = int(np.argmin(np.linalg.norm(g.P - np.array(s_pt), axis=1)))
            goal = int(np.argmin(np.linalg.norm(g.P - np.array(g_pt), axis=1)))
            if reachable(g, start, goal, 1.2):
                break
        tasks.append(dict(scene=scene, graph=g, start=start, goal=goal,
                          goal_pt=np.array(g_pt), start_pt=np.array(s_pt)))
    demo_X_geo, demo_y_geo, demo_hist, demo_Ws, demo_ok = [], [], [], [], 0
    demo_X_bare, demo_y_bare = [], []
    for task in tasks:
        g = task['graph']
        Xg, yg, vis, dh, n_ok = collect_demos(g, task, rng, 'geo')
        demo_X_geo += Xg
        demo_y_geo += yg
        demo_hist.append(dh)
        demo_ok += n_ok
        Wv = [g.MU_W[v] / (g.MU_C[v] + 0.05) for v in vis]
        demo_Ws.append(float(np.mean(Wv)) if Wv else 1.0)
        Xb, yb, _, _, _ = collect_demos(g, task, rng, 'bare')
        demo_X_bare += Xb
        demo_y_bare += yb
        task['dep_hist'] = dh
    dep_mix = np.mean(demo_hist, axis=0)
    dep_mix = dep_mix / dep_mix.sum()
    W_base = float(np.mean(demo_Ws))
    w_bc_geo = train(demo_X_geo, demo_y_geo, DIM['geo'], BC_STEPS, BC_LR)
    w_bc_bare = train(demo_X_bare, demo_y_bare, DIM['bare'], BC_STEPS, BC_LR)
    print('=== MOSAIC v8 | 演示与行为克隆 ===')
    print(f'演示成功率(专家, geo/bare): {demo_ok}/{N_TASKS * 14} | '
          f'bare 成功轨迹数据: {len(demo_y_bare)} 条')
    print(f'w_bc(geo)  = {np.round(w_bc_geo, 3)}')
    print(f'W_TRUE(geo)= {W_TRUE_GEO}   <- clearance 维(第2个)被低估 => 分布外窄通道失灵')
    print(f'w_bc(bare) = {np.round(w_bc_bare, 3)}')
    print(f'演示几何声明 dep_hist(10 bins) = {np.round(dep_mix, 3)}')
    print(f'演示 W_base = {W_base:.3f}')
    innov_pools = []
    for task in tasks:
        innov_pools.append(mine_innov(task['graph'], W_base))
    robots = np.linspace(0.35, 1.15, N_ROBOTS)
    results = {}
    for name, cfg in CONFIGS:
        rng_c = np.random.default_rng(SEED + 7)
        theta_ref = [w_bc_bare if cfg['mode'] == 'bare' else w_bc_geo]
        eco = init_eco(w_bc_geo, dep_mix) if cfg['eco'] else None
        dagger = {'budget': Q_BUDGET, 'used': 0}
        st = dict(eps=0, succ=0, steps_sum=0, steps_n=0, crashes=0, grazes=0,
                  ci_blocks=0, kl_sum=0.0, kl_n=0, innov_uses=0,
                  innov_polluted=0, innov_blocked=0)
        for r in robots:
            for ti, task in enumerate(tasks):
                for _ in range(EP_COMBO):
                    run_episode(cfg, task['graph'], task, float(r), theta_ref,
                                eco, dagger, innov_pools[ti], rng_c, st)
        acc = st['succ'] / max(st['eps'], 1)
        msteps = st['steps_sum'] / max(st['steps_n'], 1)
        klm = st['kl_sum'] / max(st['kl_n'], 1)
        poll = st['innov_polluted'] / max(st['innov_uses'], 1)
        ece = float('nan')
        if eco is not None and eco['calib']:
            bins = [(0.0, 0.25), (0.25, 0.5), (0.5, 0.75), (0.75, 1.001)]
            n = len(eco['calib'])
            ece = 0.0
            for b0, b1 in bins:
                grp = [(t, o) for t, o in eco['calib'] if b0 <= t < b1]
                if grp:
                    mt = np.mean([t for t, _ in grp])
                    mo = np.mean([o for _, o in grp])
                    ece += len(grp) / n * abs(mt - mo)
        results[name] = dict(acc=acc, msteps=msteps, crash=st['crashes'],
                             grazes=st['grazes'], cib=st['ci_blocks'], kl=klm,
                             q=dagger['used'], npk=len(eco['packages']) if eco else 0,
                             ndep=eco['n_dep'] if eco else 0,
                             nver=eco['n_verified'] if eco else 0,
                             iu=st['innov_uses'], ip=st['innov_polluted'],
                             ib=st['innov_blocked'], poll=poll, ece=ece,
                             theta=theta_ref[0].copy())
    print()
    print('=== 主对照实验: 10 机器人 x 5 任务 x 3 episodes (随机种子固定) ===')
    hdr = (f"{'配置':<26}{'Acc':>6}{'步数':>6}{'撞毁':>5}{'擦碰':>5}{'CI拦截':>6}"
           f"{'KL偏移':>7}{'查询':>5}{'包/弃/认证':>10}{'创新用/污/拦':>12}{'ECE':>6}")
    print(hdr)
    for name, _ in CONFIGS:
        r = results[name]
        eco_s = f"{r['npk']}/{r['ndep']}/{r['nver']}" if r['npk'] else '  -  '
        inno = f"{r['iu']}/{r['ip']}/{r['ib']}" if r['iu'] else '  -  '
        ece_s = f"{r['ece']:.3f}" if r['ece'] == r['ece'] else '  -  '
        print(f"{name:<26}{r['acc']:>6.2f}{r['msteps']:>6.0f}{r['crash']:>5}"
              f"{r['grazes']:>5}{r['cib']:>6}{r['kl']:>7.3f}{r['q']:>5}"
              f"{eco_s:>10}{inno:>12}{ece_s:>6}")
    print()
    print('=== 关键诊断 ===')
    print(f"[R7语义bug修复] INQ 修正后创新得分=W_base/W_local(窄度奖励), 池规模 top{INNOV_TOPK}/任务")
    print(f"[创新池污染] B2(R7无评审) 污染率={results['B2 Geo-Flex-GNN(R7)']['poll']:.2f}"
          f" -> B5(CI准入) 拦截={results['B5 MOSAIC-full']['ib']} 污染率={results['B5 MOSAIC-full']['poll']:.2f}")
    print(f"[DAgger纠偏] KL偏移 B2={results['B2 Geo-Flex-GNN(R7)']['kl']:.3f}"
          f" B4={results['B4 MOSAIC-dagger(单包)']['kl']:.3f}"
          f" B5={results['B5 MOSAIC-full']['kl']:.3f}"
          f" (预算 {Q_BUDGET}, B4 用 {results['B4 MOSAIC-dagger(单包)']['q']}, B5 用 {results['B5 MOSAIC-full']['q']})")
    print(f"[clearance权重演化] w_bc={results['B1 DIM-MW(简化·无几何)']['theta'].tolist() if False else ''}"
          f"B4 终值={np.round(results['B4 MOSAIC-dagger(单包)']['theta'], 3)}")
    print(f"[完成率] B1={results['B1 DIM-MW(简化·无几何)']['acc']:.2f}"
          f" B2={results['B2 Geo-Flex-GNN(R7)']['acc']:.2f}"
          f" B3={results['B3 MOSAIC-eco(无纠偏)']['acc']:.2f}"
          f" B4={results['B4 MOSAIC-dagger(单包)']['acc']:.2f}"
          f" B5={results['B5 MOSAIC-full']['acc']:.2f}")
    print(f"[撞毁数] B2={results['B2 Geo-Flex-GNN(R7)']['crash']}"
          f" B3={results['B3 MOSAIC-eco(无纠偏)']['crash']}"
          f" B5={results['B5 MOSAIC-full']['crash']}"
          f" (CI假阴性率 P_FN={P_FN}, 撞毁应≈P_FN×漏拦机会)")
    if eco is not None:
        pass
    eco_full = None
    for nm, cf in CONFIGS:
        if cf['eco']:
            pass
    print(f"[信任校准] B5 ECE_trust={results['B5 MOSAIC-full']['ece']:.3f}"
          f" B3 ECE_trust={results['B3 MOSAIC-eco(无纠偏)']['ece']:.3f}")


if __name__ == '__main__':
    main()
