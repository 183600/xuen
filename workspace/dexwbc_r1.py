#!/usr/bin/env python3
"""DEX-WBC: Contact-Graph Conditioned Dexterous Whole-Body Control (Round 1 of new loop, R8).
Builds on Round 7 Geo-Flex-GNN geometry/soft-hard prior and fuses:
  - dexterous manipulation: contact-graph GNN + force-closure / friction-cone allocation
  - whole-body control: centroidal ZMP balance + stepping/lean coupled to arm reach
  - hand-arm-body synergy: PCA synergic prior trained from oracle demos
Pure numpy (run: PYTHONPATH=.pylibs python dexwbc_r1.py).
"""
import numpy as np
from collections import defaultdict
import time

# ----------------------------- global config -----------------------------
DT = 0.05
M_ROBOT = 35.0
BETA = 0.65                 # torso lean -> robot CoM shift
LEAN_MAX = 0.24
STEP_MAX = 0.15
HX, HY = 0.15, 0.17         # support polygon half extents (relative feet center)
R_ARM = 0.48                # arm reach from shoulder to hand contact centroid
SHOULDER_NOM = np.array([0.15, 0.0, 1.08])   # right; left is x -> -x
P_FIXED = 18.0              # fixed preload peak normal (rigid / ablated)
P_MAX = 35.0                # per-contact normal limit
MU_FOOT = 0.8
KP, KD = 45.0, 13.0
KPR, KDR = 75.0, 18.0
I_OBJ = np.array([0.030, 0.030, 0.042])

def _n(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) + 1e-12)

# contact geometry: opposing normals so each hand can pinch; symmetric preload weights
# each entry: name, hand, local contact point r, inward normal n, preload weight w
CONTACTS = [
    ('R_thumb', 'R', (+0.055, +0.010, +0.010), (-1, 0, 0), 1.0),
    ('R_index', 'R', (-0.055, +0.030, +0.030), (+1, 0, 0), 0.5),
    ('R_mid',   'R', (-0.055, -0.010, -0.010), (+1, 0, 0), 0.5),
    ('L_thumb', 'L', (-0.055, -0.010, +0.010), (+1, 0, 0), 1.0),
    ('L_index', 'L', (+0.055, -0.030, +0.030), (-1, 0, 0), 0.5),
    ('L_mid',   'L', (+0.055, +0.010, -0.010), (-1, 0, 0), 0.5),
]
for i, c in enumerate(CONTACTS):
    pass
R_LOCAL = np.array([c[2] for c in CONTACTS], float)
N_LOCAL = np.array([c[3] for c in CONTACTS], float)
W_PRE = np.array([c[4] for c in CONTACTS], float)
HAND_IDX = {'R': np.array([0, 1, 2]), 'L': np.array([3, 4, 5])}
# tangents along y,z always orthogonal to +-x normals
T1_LOCAL = np.tile(np.array([0.0, 1.0, 0.0]), (6, 1))
T2_LOCAL = np.tile(np.array([0.0, 0.0, 1.0]), (6, 1))


def hat(w):
    return np.array([[0, -w[2], w[1]], [w[2], 0, -w[0]], [-w[1], w[0], 0]])


def exp_rot(w):
    th = np.linalg.norm(w)
    if th < 1e-9:
        return np.eye(3) + hat(w)
    K = hat(w / th)
    return np.eye(3) + np.sin(th) * K + (1 - np.cos(th)) * (K @ K)


def rot_log(R):
    c = np.clip((np.trace(R) - 1) / 2, -1, 1)
    th = np.arccos(c)
    if th < 1e-8:
        return np.zeros(3)
    v = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    return v * (th / (2 * np.sin(th) + 1e-12))


def contact_world(p_obj, R_obj):
    """world contact points, r (from CoM), normals, tangents, and hand centroids"""
    r_w = (R_obj @ R_LOCAL.T).T
    pts = p_obj[None, :] + r_w
    n_w = (R_obj @ N_LOCAL.T).T
    t1_w = (R_obj @ T1_LOCAL.T).T
    t2_w = (R_obj @ T2_LOCAL.T).T
    cents = {}
    for h, idx in HAND_IDX.items():
        cents[h] = pts[idx].mean(axis=0)
    return pts, r_w, n_w, t1_w, t2_w, cents


def build_wrench_matrix(active, r_w, n_w, t1_w, t2_w):
    nc = len(active)
    G = np.zeros((6, 3 * nc))
    for k, i in enumerate(active):
        r = r_w[i]
        for j, d in enumerate((n_w[i], t1_w[i], t2_w[i])):
            G[:3, 3 * k + j] = d
            G[3:, 3 * k + j] = np.cross(r, d)
    return G


def proj_cones(lam, mu, fmax=P_MAX):
    """project (nc,3) force coefficients onto [normal>=0, ||t||<=mu*n, n<=fmax]"""
    n = np.clip(lam[:, 0], 0.0, fmax)
    t = lam[:, 1:]
    tn = np.linalg.norm(t, axis=1)
    lim = mu * n
    scale = np.minimum(1.0, lim / (tn + 1e-9))
    return np.column_stack([n, t * scale[:, None]])


def solve_dex_force(G, w_req, lam_ref, mu, fmax=P_MAX, n_iter=22):
    """Dykstra-like alternating projection onto linear wrench set and friction cones."""
    nc = lam_ref.shape[0]
    pinv = np.linalg.pinv(G, rcond=1e-6)
    lam = lam_ref.copy()
    for _ in range(n_iter):
        lam = proj_cones(lam, mu, fmax)
        lam = lam + 0.12 * (lam_ref - lam)          # bias toward preload reference
        corr = (pinv @ (w_req - G @ lam.ravel())).reshape(nc, 3)
        lam = lam + 0.9 * corr
    lam = proj_cones(lam, mu, fmax)
    lam = lam + 0.5 * (pinv @ (w_req - G @ lam.ravel())).reshape(nc, 3)
    lam = proj_cones(lam, mu, fmax)
    achieved = G @ lam.ravel()
    residual = w_req - achieved
    return lam, achieved, float(np.linalg.norm(residual))


def solve_rigid_force(G, w_req, preload, mu, fmax=P_MAX):
    """Rigid grasp baseline: fixed preload normals + min-norm correction, cone-clipped."""
    nc = G.shape[1] // 3
    lam_ref = np.zeros((nc, 3))
    lam_ref[:, 0] = preload * W_PRE[np.arange(nc) % 6] if nc == 6 else preload * 0.6
    pinv = np.linalg.pinv(G, rcond=1e-6)
    lam = lam_ref + (pinv @ (w_req - G @ lam_ref.ravel())).reshape(nc, 3)
    lam = proj_cones(lam, mu, fmax)
    achieved = G @ lam.ravel()
    return lam, achieved, float(np.linalg.norm(w_req - achieved))


# ----------------------------- synergy PCA + contact GNN -----------------------------
class SynergyPCA:
    """Low-dim hand-arm-body synergy: config c=[Lx,Ly,sx,sy,P/35] <- top-3 PCA."""
    def __init__(self, dim=3):
        self.dim = dim
        self.mean = None
        self.basis = None

    def fit(self, C):
        self.mean = C.mean(axis=0)
        X = C - self.mean
        U, S, Vt = np.linalg.svd(X, full_matrices=False)
        self.basis = Vt[:self.dim]            # (3,5)
        self.explained = float((S[:self.dim] ** 2).sum() / ((S ** 2).sum() + 1e-12))
        return self

    def encode(self, c):
        return self.basis @ (np.asarray(c) - self.mean)

    def decode(self, coeff):
        return self.mean + self.basis.T @ np.asarray(coeff)


def oracle_config(x, y, m, mu, push=0.0):
    """heuristic expert control config used to generate demos for PCA / GNN training."""
    # reach: put right shoulder near object
    qx = np.clip(x - 0.45, -0.30, 0.30)
    qy = np.clip(y, -0.30, 0.30)
    sx = np.clip(0.45 * qx, -STEP_MAX, STEP_MAX)
    sy = np.clip(0.45 * qy, -STEP_MAX, STEP_MAX)
    Mt = M_ROBOT + m
    # balance-feasible lean interval at s
    lo = np.zeros(2); hi = np.zeros(2)
    for ax, q, sv, h in ((0, qx, sx, HX), (1, qy, sy, HY)):
        b = m * ((x if ax == 0 else y) - sv) / Mt
        a = M_ROBOT * BETA / Mt
        lo[ax] = (-(h - 0.02) - b) / a
        hi[ax] = ((h - 0.02) - b) / a
    Lx = np.clip(qx - sx, lo[0], hi[0])
    Ly = np.clip(qy - sy, lo[1], hi[1])
    # two hands if one hand friction capacity inadequate
    need_left = (2 * P_MAX * mu) < (1.35 * m * 9.81)
    n_h = 2 if need_left else 1
    P = np.clip(1.35 * m * 9.81 / (2 * n_h * mu), 6.0, P_MAX)
    return np.array([Lx, Ly, sx, sy, P / P_MAX]), int(need_left)


def gnn_node_features(state):
    """Build 8x12 node feature matrix from observable/perceived state."""
    mu = state['mu']; load = state['load_meas']; slip = state['slip_risk']
    dx, dy, dz = state['obj_rel']; push = state['push_norm']
    reachR, reachL = state['reach_margin_R'], state['reach_margin_L']
    task = state['task_id']
    F = np.zeros((8, 12))
    for i in range(6):
        h = CONTACTS[i][1]
        F[i] = [1.0 if h == 'R' else 0.0, 1.0 if h == 'L' else 0.0,
                0.0, 1.0 if i in (1, 2, 4, 5) else 0.0, 0.0,
                mu, np.clip(load / 30.0, 0, 2), np.clip(slip, 0, 2),
                np.clip((reachR if h == 'R' else reachL) / 0.3, -2, 2),
                np.clip(dx / 0.5, -2, 2), np.clip(dy / 0.2, -2, 2),
                np.clip(dz / 0.3, -2, 2)]
    for k, h in enumerate(('R', 'L')):
        row = 6 + k
        F[row] = [0, 0, 0, 0, 1.0, mu, np.clip(load / 30.0, 0, 2), 0.0,
                  np.clip((reachR if h == 'R' else reachL) / 0.3, -2, 2),
                  np.clip(dx / 0.5, -2, 2), np.clip(dy / 0.2, -2, 2),
                  np.clip(push / 40.0, 0, 2)]
    return F


class ContactGraphGNN:
    """Graph attention encoder + ridge-trained heads for contact mode, preload, synergy."""
    def __init__(self, seed=7, hid=16):
        rng = np.random.RandomState(seed)
        self.Wq = rng.randn(12, hid) / np.sqrt(12)
        self.Wk = rng.randn(12, hid) / np.sqrt(12)
        self.Wv = rng.randn(12, hid) / np.sqrt(12)
        self.Ws = rng.randn(12, hid) / np.sqrt(12)
        self.hid = hid
        self.head = None
        self.pca = None

    def _edge_bias(self):
        B = np.full((8, 8), -0.6)
        for i in range(6):
            for j in range(6):
                if i // 3 == j // 3:
                    B[i, j] = 1.6
                else:
                    B[i, j] = 0.2
        for i in range(6):
            for j in range(6, 8):
                B[i, j] = B[j, i] = 0.4
        B[6, 7] = B[7, 6] = 1.0
        np.fill_diagonal(B, 0.8)
        return B

    def _encode(self, F):
        B = self._edge_bias()
        q = F @ self.Wq; k = F @ self.Wk; v = F @ self.Wv
        s = (q @ k.T) / np.sqrt(self.hid) + B
        s = s - s.max(axis=1, keepdims=True)
        a = np.exp(s); a = a / (a.sum(axis=1, keepdims=True) + 1e-9)
        h = np.tanh(a @ v + F @ self.Ws)
        return h.mean(axis=0), h

    def features_from_obs(self, mu, load_meas, slip, obj_rel, push_norm,
                          reachR, reachL, task_id):
        st = dict(mu=mu, load_meas=load_meas, slip_risk=slip, obj_rel=obj_rel,
                  push_norm=push_norm, reach_margin_R=reachR, reach_margin_L=reachL,
                  task_id=task_id)
        return gnn_node_features(st)

    def fit(self, rng, n=700):
        # 1) demo configs -> synergy PCA
        C = []
        states = []
        targets_cfg = []
        targets_left = []
        for _ in range(n):
            x = rng.uniform(0.35, 0.95); y = rng.uniform(-0.2, 0.2)
            m = rng.uniform(0.7, 3.0); mu = rng.uniform(0.25, 0.85)
            push = rng.uniform(0, 45)
            cfg, left = oracle_config(x, y, m, mu, push)
            C.append(cfg)
            load = m * 9.81 * rng.normal(1.0, 0.07)
            dx, dy = x - 0.15, y
            reachR = R_ARM - np.hypot(np.hypot(dx, 0.0), 1.08 - 0.92)
            reachL = R_ARM - np.hypot(np.hypot(x + 0.15, y), 1.08 - 0.92)
            states.append((mu, load, 0.25, (dx, dy, 0.12), push, reachR, reachL, 0))
            targets_left.append(left)
        self.pca = SynergyPCA(3).fit(np.array(C))
        # 2) build graph embeddings and targets: [left_prob_logit, P_norm, coeffs(3)]
        H = []
        T = []
        for st, cfg, left in zip(states, C, targets_left):
            F = self.features_from_obs(st[0], st[1], st[2], st[3], st[4], st[5], st[6], st[7])
            emb, _ = self._encode(F)
            H.append(np.concatenate([emb, [1.0]]))
            coeff = self.pca.encode(cfg)
            T.append(np.concatenate([[left, cfg[4]], coeff]))
        H = np.array(H); T = np.array(T)
        lam = 1e-2
        self.head = np.linalg.solve(H.T @ H + lam * np.eye(H.shape[1]), H.T @ T)
        pred = H @ self.head
        self.train_r2 = 1.0 - ((pred - T) ** 2).sum(0) / (((T - T.mean(0)) ** 2).sum(0) + 1e-9)
        # calibrate left-contact logit threshold on training labels
        logits = pred[:, 0]; labels = T[:, 0] > 0.5
        best_th, best_score = 0.0, -1.0
        for th in np.linspace(logits.min() - 0.1, logits.max() + 0.1, 61):
            acc = np.mean((logits > th) == labels)
            if acc > best_score:
                best_score, best_th = acc, th
        self.left_thresh = best_th
        self.left_train_acc = float(best_score)
        return self

    def predict(self, F):
        emb, h = self._encode(F)
        out = np.concatenate([emb, [1.0]]) @ self.head
        left_logit, p_norm = out[0], out[1]
        coeff = out[2:5]
        left_prob = float(1.0 / (1.0 + np.exp(-np.clip((left_logit - self.left_thresh) / 1.2, -20, 20))))
        cfg = self.pca.decode(coeff)
        return dict(left_prob=left_prob, p_prior=float(np.clip(cfg[4] * P_MAX, 6, P_MAX)),
                    cfg_prior=cfg)


# ----------------------------- controller -----------------------------
class DexWBCController:
    """Methods:
      B0 R7-rigid  : rigid grasp, no WBC
      B1 Dex-only  : dexterous contact GNN + adaptive preload + slip mode, no WBC
      B2 WBC-only  : full WBC (predictive + mass est), rigid grasp
      B3 DexWBC-noGNN: dexterous QP, WBC reactive/nominal mass, fixed preload/mode
      B4 DexWBC    : full
      B5 Oracle    : full + true mass/disturbance, optimal preload
    """
    def __init__(self, method, gnn):
        self.method = method
        self.gnn = gnn
        self.s = np.zeros(2)
        self.L = np.zeros(2)
        self.P = 15.0 if self.method in ('B1', 'B4', 'B5') else P_FIXED
        self.load_meas = 0.0
        self.slip_risk = 0.0
        self.m_est = 1.5
        self.mode_left_prev = False
        self.pushes = []
        self.ctrl_hist = []

    @property
    def has_wbc(self):
        return self.method in ('B2', 'B3', 'B4', 'B5')

    @property
    def dexterous(self):
        return self.method in ('B1', 'B3', 'B4', 'B5')

    @property
    def adaptive(self):
        return self.method in ('B1', 'B4', 'B5')

    @property
    def predictive(self):
        return self.method in ('B2', 'B4', 'B5')

    def reset(self):
        self.s[:] = 0; self.L[:] = 0
        self.P = 15.0 if self.method in ('B1', 'B4', 'B5') else P_FIXED
        self.load_meas = 0.0; self.slip_risk = 0.0; self.m_est = 1.5

    def act(self, obs, ep):
        t = obs['t']; p_obj = obs['p']; v_obj = obs['v']; R_obj = obs['R']
        p_des = obs['p_des']; v_des = obs['v_des']; mu = obs['mu']
        task_id = obs['task_id']; F_ext_obj = obs['F_dist_obj']
        push_torso = obs['F_push_torso']; F_push_obj = obs['F_dist_obj']
        p_des_next = obs['p_des_next']

        if self.method == 'B5':
            m_use = obs['m_true']
        elif self.method == 'B3':
            m_use = 1.5
        else:
            # load-cell based mass estimate from previous vertical forces
            if self.load_meas > 0.8:
                self.m_est = 0.7 * self.m_est + 0.3 * np.clip(self.load_meas / 9.81, 0.3, 4.0)
            m_use = self.m_est
        if self.method == 'B0':
            m_use = 1.5

        # ---------------- contact graph GNN / mode / synergy prior ----------------
        # observable features at current geometry
        cpts, r_w, n_w, t1_w, t2_w, cents = contact_world(p_obj, R_obj)
        shoulder_R = SHOULDER_NOM + np.array([self.s[0] + self.L[0], self.s[1] + self.L[1], 0.0])
        shoulder_L = np.array([-SHOULDER_NOM[0], 0.0, SHOULDER_NOM[2]]) + \
                     np.array([self.s[0] + self.L[0], self.s[1] + self.L[1], 0.0])
        dist_R = np.linalg.norm(cents['R'] - shoulder_R)
        dist_L = np.linalg.norm(cents['L'] - shoulder_L)
        reachR = R_ARM - dist_R; reachL = R_ARM - dist_L
        obj_rel = (p_obj - np.array([shoulder_R[0], shoulder_R[1], shoulder_R[2]]))
        push_norm = np.linalg.norm(push_torso) + 0.5 * np.linalg.norm(F_push_obj)
        F_nodes = gnn_node_features(dict(mu=mu, load_meas=self.load_meas,
                                        slip_risk=self.slip_risk, obj_rel=obj_rel,
                                        push_norm=push_norm, reach_margin_R=reachR,
                                        reach_margin_L=reachL, task_id=task_id))
        gnn_out = self.gnn.predict(F_nodes)
        if self.method in ('B1', 'B4', 'B5'):
            mode_left = gnn_out['left_prob'] > 0.5
            p_prior = gnn_out['p_prior']
            cfg_prior = gnn_out['cfg_prior']
        elif self.method == 'B3':
            mode_left = True                    # fixed two-hand mode (no GNN)
            p_prior = P_FIXED
            cfg_prior = np.zeros(5)
        else:
            mode_left = True
            p_prior = P_FIXED
            cfg_prior = np.zeros(5)
        if self.method == 'B0':
            mode_left = True

        # ---------------- required object wrench ----------------
        e_p = p_des - p_obj; e_v = v_des - v_obj
        a_ff = np.zeros(3)
        if obs['dof'] > 0:
            a_ff = (v_des - obs['v_des_prev']) / DT
        a_cmd = a_ff + KP * e_p + KD * e_v
        an = np.linalg.norm(a_cmd)
        if an > 9.0: a_cmd *= 9.0 / an
        F_req = m_use * (a_cmd + np.array([0.0, 0.0, 9.81]))
        rot_err = rot_log(R_obj)       # target orientation = I
        alpha_cmd = -KPR * rot_err - KDR * obs['w']
        alpha_cmd = np.clip(alpha_cmd, -28, 28)
        tau_req = I_OBJ * alpha_cmd
        w_req = np.concatenate([F_req, tau_req])

        # ---------------- WBC plan: step s, lean L ----------------
        wanted_hands = ['R'] + (['L'] if mode_left else [])
        if self.has_wbc:
            # plan position: predictive methods use target, reactive use current
            p_plan = (0.7 * p_des_next + 0.3 * p_obj) if self.predictive else p_obj
            R_plan = R_obj
            q_reach = np.zeros(2)
            best_norm = 0.0
            for h, sh_nom in (('R', SHOULDER_NOM), ('L', np.array([-SHOULDER_NOM[0], 0, SHOULDER_NOM[2]]))):
                if h not in wanted_hands:
                    continue
                cent_local_mean = R_LOCAL[HAND_IDX[h]].mean(axis=0)
                cent_plan = p_plan + R_plan @ cent_local_mean
                sh0 = np.array([sh_nom[0], sh_nom[1], SHOULDER_NOM[2]])
                v = cent_plan - sh0
                dist = np.linalg.norm(v)
                R_safe = 0.84 * R_ARM
                if dist > R_safe:
                    sh = v[:2] * (1.0 - R_safe / dist)
                    # satisfy the hardest (largest-required-shift) hand
                    if np.linalg.norm(sh) >= best_norm:
                        best_norm = np.linalg.norm(sh)
                        q_reach = sh
            if self.method in ('B4', 'B5'):
                # synergy prior from GNN/config: target shoulder shift s+L
                q_prior = cfg_prior[:2] + cfg_prior[2:4]
                q_reach = 0.90 * q_reach + 0.10 * q_prior
            q_reach = np.clip(q_reach, -(STEP_MAX + LEAN_MAX), STEP_MAX + LEAN_MAX)

            # stepping
            s_target = np.clip(0.55 * q_reach, -STEP_MAX, STEP_MAX)
            v_step = 0.60 if self.method != 'B3' else 0.45
            ds = np.clip(s_target - self.s, -v_step * DT, v_step * DT)
            s_new = np.clip(self.s + ds, -STEP_MAX, STEP_MAX)

            # pushing measurement (WBC has force sensing; oracle/others same)
            Fx = push_torso[:2] + F_push_obj[:2]
            ext_shift = (push_torso[:2] * 1.15 + F_push_obj[:2] * 0.92) / ((M_ROBOT + m_use) * 9.81)
            if self.method == 'B3':
                ext_shift = 0.0        # ablated: no disturbance feedforward
            Mt = M_ROBOT + m_use
            a_c = M_ROBOT * BETA / Mt
            b = m_use * (p_obj[:2] - s_new) / Mt + ext_shift
            margin_b = 0.02 if self.method in ('B4', 'B5', 'B2') else 0.045
            hvec = np.array([HX, HY]) - margin_b
            L_lo = (-hvec - b) / a_c
            L_hi = (hvec - b) / a_c
            L_des = q_reach - s_new
            L_target = np.zeros(2)
            for ax in range(2):
                lo = max(L_lo[ax], -LEAN_MAX); hi = min(L_hi[ax], LEAN_MAX)
                if lo <= hi:
                    L_target[ax] = np.clip(L_des[ax], lo, hi)
                else:
                    L_target[ax] = np.clip(-b[ax] / a_c, -LEAN_MAX, LEAN_MAX)
            v_lean = 0.95 if self.method != 'B3' else 0.65
            dL = np.clip(L_target - self.L, -v_lean * DT, v_lean * DT)
            self.s = s_new
            self.L = np.clip(self.L + dL, -LEAN_MAX, LEAN_MAX)
        else:
            self.s[:] = 0; self.L[:] = 0

        # recompute reach after WBC move: which hands can physically contact?
        shoulder_R = SHOULDER_NOM + np.array([self.s[0] + self.L[0], self.s[1] + self.L[1], 0.0])
        shoulder_L = np.array([-SHOULDER_NOM[0], 0.0, SHOULDER_NOM[2]]) + \
                     np.array([self.s[0] + self.L[0], self.s[1] + self.L[1], 0.0])
        can_R = np.linalg.norm(cents['R'] - shoulder_R) <= R_ARM
        can_L = np.linalg.norm(cents['L'] - shoulder_L) <= R_ARM
        active_hands = []
        if can_R:
            active_hands.append('R')
        if mode_left and can_L:
            active_hands.append('L')
        active = []
        for h in active_hands:
            active.extend(list(HAND_IDX[h]))
        if not active:
            return dict(active=[], lam=None, lam_ref=None, G=None, w_req=w_req,
                        residual_force=float(np.linalg.norm(F_req)), active_hands=[],
                        mode_left=mode_left, left_prob=gnn_out['left_prob'],
                        gnn_out=gnn_out, P=self.P, target_lean=self.L.copy(),
                        target_step=self.s.copy(), can_R=can_R, can_L=can_L)
        active = sorted(active)
        G = build_wrench_matrix(active, r_w, n_w, t1_w, t2_w)

        # ---------------- preload / force allocation ----------------
        n_h = len(active_hands)
        W_eff = np.linalg.norm(F_req) + 0.15
        if self.adaptive:
            if self.method == 'B5':
                P_req = 1.5 * np.linalg.norm(F_req) / (2 * n_h * max(mu, 0.15))
                self.P = float(np.clip(P_req, 8.0, P_MAX))
            else:
                P_react = 1.35 * W_eff / (2 * n_h * max(mu, 0.18))
                P_target = max(P_react, p_prior) if self.method in ('B1', 'B4') else P_react
                P_target = float(np.clip(P_target, 8.0, P_MAX))
                # ramp up faster than down (slip protection)
                rate = 55.0 * DT if P_target > self.P else 18.0 * DT
                self.P = float(np.clip(self.P + np.clip(P_target - self.P, -rate, rate), 5.0, P_MAX))
                if self.slip_risk > 0.4:
                    self.P = min(P_MAX, self.P + 2.0)
        else:
            if self.method == 'B3':
                self.P = P_FIXED
            elif self.method == 'B2':
                self.P = P_FIXED
            else:
                self.P = P_FIXED

        # map active to full contacts for preload weights
        pre_weights = np.array([W_PRE[i] for i in active])
        lam_ref = np.zeros((len(active), 3))
        lam_ref[:, 0] = self.P * pre_weights
        if self.dexterous and self.method != 'B2':
            lam, achieved, res = solve_dex_force(G, w_req, lam_ref, mu, P_MAX)
        else:
            # rigid methods: fixed preload, min-norm wrench correction + cone clip
            lam_ref[:, 0] = P_FIXED * pre_weights
            lam, achieved, res = solve_rigid_force(G, w_req, P_FIXED, mu, P_MAX)

        # slip risk update from residual / tangential saturation
        force_res = float(np.linalg.norm((w_req - achieved)[:3]))
        self.slip_risk = float(np.clip(0.7 * self.slip_risk + 0.3 * min(force_res / 4.0, 2.0), 0, 2))
        return dict(active=active, lam=lam, lam_ref=lam_ref, G=G, w_req=w_req,
                    residual_force=force_res, active_hands=active_hands,
                    mode_left=mode_left, left_prob=gnn_out['left_prob'],
                    gnn_out=gnn_out, P=self.P, target_lean=self.L.copy(),
                    target_step=self.s.copy(), can_R=can_R, can_L=can_L)


# ----------------------------- episode simulation -----------------------------
def make_episode(seed, task_id=None):
    rng = np.random.RandomState(seed)
    if task_id is None:
        task_id = int(rng.randint(0, 3))
    ep = dict(task_id=task_id, seed=seed, rng=rng)
    if task_id == 0:      # lift + push
        ep['name'] = 'lift+push'
        p0 = np.array([0.42, rng.uniform(-0.03, 0.03), rng.uniform(0.76, 0.82)])
        goal = np.array([0.45, rng.uniform(-0.04, 0.04), 1.02])
        ep['m'] = rng.uniform(0.8, 2.2)
        ep['mu'] = rng.uniform(0.48, 0.85)
        ep['push_torso'] = np.array([rng.uniform(-42, 42), rng.uniform(-18, 18), 0.0]) * \
                           (rng.rand() < 0.85)
        ep['push_obj'] = np.array([rng.uniform(-10, 10), rng.uniform(-6, 6), rng.uniform(-4, 6)]) * \
                         (rng.rand() < 0.7)
        ep['tau_dist'] = rng.uniform(-0.5, 0.5, 3) * (rng.rand() < 0.5)
        ep['t_push'] = (rng.uniform(0.7, 1.3), rng.uniform(1.7, 2.3))
    elif task_id == 1:    # far reach (whole-body stepping/lean)
        ep['name'] = 'far-reach'
        d = rng.uniform(0.72, 0.95)
        p0 = np.array([0.45, rng.uniform(-0.05, 0.05), rng.uniform(0.78, 0.83)])
        goal = np.array([d, rng.uniform(-0.12, 0.12), 1.0])
        ep['m'] = rng.uniform(0.8, 2.0)
        ep['mu'] = rng.uniform(0.42, 0.80)
        ep['push_torso'] = np.array([rng.uniform(-28, 28), rng.uniform(-14, 14), 0.0]) * (rng.rand() < 0.55)
        ep['push_obj'] = np.array([rng.uniform(-8, 8), rng.uniform(-5, 5), 0.0]) * (rng.rand() < 0.4)
        ep['tau_dist'] = rng.uniform(-0.4, 0.4, 3) * (rng.rand() < 0.4)
        ep['t_push'] = (rng.uniform(1.0, 1.8), rng.uniform(2.0, 2.8))
    else:                 # slip / low friction regrasp load
        ep['name'] = 'slip-grasp'
        p0 = np.array([0.44, rng.uniform(-0.03, 0.03), rng.uniform(0.78, 0.82)])
        goal = np.array([0.52, rng.uniform(-0.10, 0.10), rng.uniform(0.99, 1.03)])
        ep['m'] = rng.uniform(1.8, 2.8)
        ep['mu'] = rng.uniform(0.25, 0.37)
        ep['push_torso'] = np.array([rng.uniform(-18, 18), rng.uniform(-10, 10), 0.0]) * (rng.rand() < 0.4)
        ep['push_obj'] = np.array([rng.uniform(-10, 10), rng.uniform(-7, 7), rng.uniform(-9, 3)]) * (rng.rand() < 0.85)
        ep['tau_dist'] = rng.uniform(-1.2, 1.2, 3)
        ep['t_push'] = (rng.uniform(0.9, 1.8), rng.uniform(1.9, 2.8))
    ep['p0'] = p0; ep['goal'] = goal
    return ep


def ref_traj(ep, t):
    T = 5.0
    t0, t1 = 0.4, 2.2
    s = np.clip((t - t0) / (t1 - t0), 0, 1)
    u = 0.5 - 0.5 * np.cos(np.pi * s)
    p = ep['p0'] + u * (ep['goal'] - ep['p0'])
    # small smooth lift arc to avoid dragging
    p = p.copy(); p[2] += 0.04 * np.sin(np.pi * u)
    v = (ep['goal'] - ep['p0']) * (np.pi / 2 * np.sin(np.pi * s) / (t1 - t0)) if 0 < s < 1 else np.zeros(3)
    return p, v


def simulate_episode(method, ep, gnn, seed=0):
    rng = np.random.RandomState(ep['seed'] + 1234)
    ctrl = DexWBCController(method, gnn)
    p = ep['p0'].copy(); v = np.zeros(3)
    R = np.eye(3); w = np.zeros(3)
    m = ep['m']; mu = ep['mu']
    T = 5.0; N = int(T / DT)
    fail = None
    fall_count = 0
    slip_acc = 0.0
    max_err = 0.0; min_balance_margin = 10.0
    track_err_hist = []
    res_hist = []; force_hist = []; balance_hist = []; gnn_left_hist = []
    active_hist = []
    last_lam = None

    for k in range(N):
        t = k * DT
        p_des, v_des = ref_traj(ep, t)
        p_des_n, _ = ref_traj(ep, t + DT)
        v_des_prev = ref_traj(ep, max(0, t - DT))[1]
        # disturbance pulses
        tp0, tp1 = ep['t_push']
        on = tp0 <= t <= tp1
        F_dist_obj = ep['push_obj'] * (1.0 if on else 0.0)
        tau_dist = ep['tau_dist'] * (1.0 if (on or ep['task_id'] == 2) else 0.0)
        F_push_torso = ep['push_torso'] * (1.0 if on else 0.0)
        obs = dict(t=t, p=p, v=v, R=R, w=w, p_des=p_des, v_des=v_des,
                   v_des_prev=v_des_prev, p_des_next=p_des_n, mu=mu, task_id=ep['task_id'],
                   F_dist_obj=F_dist_obj, F_push_torso=F_push_torso, m_true=m, dof=1)
        out = ctrl.act(obs, ep)
        active = out['active']
        force_applied = np.zeros(3); tau_applied = np.zeros(3)
        if active:
            G = out['G']; lam = out['lam']
            wr = G @ lam.ravel()
            force_applied = wr[:3] + np.array([0, 0, 0.0])
            tau_applied = wr[3:]
            # record actual measured load (sum vertical contact forces)
            nc = len(active)
            fz = 0.0
            for kk in range(nc):
                fi = lam[kk, 0] * 0 + 0.0
                # world z force: reconstruct from G force rows per contact
                t1 = G[2, 3 * kk] * lam[kk, 0] + G[2, 3 * kk + 1] * lam[kk, 1] + G[2, 3 * kk + 2] * lam[kk, 2]
                fz += t1
            ctrl.load_meas = 0.7 * ctrl.load_meas + 0.3 * max(0.0, fz)
            active_hist.append(len(active))
            res_hist.append(out['residual_force'])
        else:
            res_hist.append(100.0)
            active_hist.append(0)
        # object dynamics
        a_obj = (force_applied - m * np.array([0, 0, 9.81]) + F_dist_obj) / m
        tau_total = tau_applied + tau_dist - 0.35 * w
        alpha = (tau_total - np.cross(w, I_OBJ * w)) / I_OBJ
        # integrate
        v = v + a_obj * DT
        p = p + v * DT
        w = w + alpha * DT
        wn = np.linalg.norm(w)
        if wn > 6: w *= 6 / wn
        R = exp_rot(w * DT) @ R

        # balance check (true states, true external forces)
        s = ctrl.s; L = ctrl.L
        Mt = M_ROBOT + m
        c_sys = (M_ROBOT * (s + BETA * L) + m * p[:2]) / Mt
        ext_shift = (F_push_torso[:2] * 1.15 + F_dist_obj[:2] * 0.92) / (Mt * 9.81)
        zmp_rel = c_sys - s + ext_shift
        mx = HX - abs(zmp_rel[0]); my = HY - abs(zmp_rel[1])
        margin_now = min(mx, my)
        min_balance_margin = min(min_balance_margin, margin_now)
        balance_hist.append(margin_now)
        if margin_now < 0:
            fall_count += 1
            if fall_count >= 3:
                fail = 'fall'; break
        else:
            fall_count = 0
        # tracking / drop checks
        err = np.linalg.norm(p - p_des)
        track_err_hist.append(err)
        max_err = max(max_err, err)
        if p[2] < 0.30 or err > 0.35:
            fail = 'drop'; break
        # slip accumulation: residual or orientation divergence
        slip_acc += DT * max(0.0, out['residual_force'] - 0.6)
        if np.linalg.norm(rot_log(R)) > 0.85:
            fail = 'slip_rot'; break

    if fail is None:
        tail = track_err_hist[-35:]
        final_err = float(np.mean(tail)) if tail else 9.9
        final_max = float(np.max(track_err_hist[-35:])) if tail else 9.9
        rot_err = float(np.linalg.norm(rot_log(R)))
        if final_err < 0.055 and final_max < 0.10 and rot_err < 0.45 and slip_acc < 2.5:
            ok = True
        else:
            ok = False
            fail = 'track' if final_err >= 0.055 else ('rot' if rot_err >= 0.45 else 'slip')
    else:
        final_err = float(np.mean(track_err_hist[-35:])) if track_err_hist else 9.9
        ok = False
    return dict(success=ok, fail=fail or 'ok', final_err=final_err,
                max_err=max_err, min_balance=min_balance_margin,
                slip_acc=slip_acc, mean_res=float(np.mean(res_hist[-35:])),
                mean_active=float(np.mean(active_hist[-35:])),
                P_final=ctrl.P,
                mean_res_all=float(np.mean(res_hist)),
                rot_err=float(np.linalg.norm(rot_log(R))))


METHODS = [
    ('B0 R7-rigid (no WBC)', 'B0'),
    ('B1 Dex-only (no WBC)', 'B1'),
    ('B2 WBC-only (rigid)', 'B2'),
    ('B3 DexWBC no-GNN/synergy', 'B3'),
    ('B4 DEX-WBC full', 'B4'),
    ('B5 Oracle', 'B5'),
]


def run_benchmark(n_per_task=40, seed=20261230):
    t0 = time.time()
    rng = np.random.RandomState(seed)
    gnn = ContactGraphGNN().fit(np.random.RandomState(seed + 3))
    print('GNN/synergy training R^2:', np.round(gnn.train_r2, 3),
          '| PCA explained:', round(gnn.pca.explained, 3))
    episodes = []
    for task in range(3):
        for i in range(n_per_task):
            episodes.append(make_episode(seed + 1000 * task + i, task))
    results = defaultdict(list)
    for label, key in METHODS:
        for ep in episodes:
            r = simulate_episode(key, ep, gnn, seed=seed)
            results[key].append(r)
    print('\n' + '=' * 108)
    print(f'DEX-WBC benchmark: {len(episodes)} episodes, seed={seed}')
    print('=' * 108)
    hdr = f"{'method':<28}{'succ':>7}{'fall':>7}{'drop':>7}{'track':>7}{'slip':>7}{'err':>7}{'balMarg':>9}{'resN':>7}{'P':>6}{'active':>7}"
    print(hdr)
    print('-' * len(hdr))
    for label, key in METHODS:
        rs = results[key]
        n = len(rs)
        succ = np.mean([r['success'] for r in rs]) * 100
        fall = np.mean([r['fail'] == 'fall' for r in rs]) * 100
        drop = np.mean([r['fail'] == 'drop' for r in rs]) * 100
        track = np.mean([r['fail'] in ('track', 'rot') for r in rs]) * 100
        slip = np.mean([r['fail'] in ('slip', 'slip_rot') for r in rs]) * 100
        print(f"{label:<28}{succ:6.1f}%{fall:6.1f}%{drop:6.1f}%{track:6.1f}%{slip:6.1f}%"
              f"{np.mean([r['final_err'] for r in rs]):7.3f}"
              f"{np.mean([r['min_balance'] for r in rs]):9.3f}"
              f"{np.mean([r['mean_res'] for r in rs]):7.2f}"
              f"{np.mean([r['P_final'] for r in rs]):6.1f}"
              f"{np.mean([r['mean_active'] for r in rs]):7.1f}")
    print('\n--- success rate by task ---')
    print(f"{'task':<16}" + ''.join(f"{k:>9}" for _, k in METHODS))
    for task in range(3):
        names = ['lift+push', 'far-reach', 'slip-grasp']
        row = []
        for _, key in METHODS:
            idx = [i for i, ep in enumerate(episodes) if ep['task_id'] == task]
            rs = results[key]
            row.append(np.mean([rs[i]['success'] for i in idx]) * 100)
        print(f"{names[task]:<16}" + ''.join(f"{v:8.1f}%" for v in row))
    print(f"\nwall time: {time.time()-t0:.1f}s")
    return results, episodes, gnn


if __name__ == '__main__':
    run_benchmark(n_per_task=40)
