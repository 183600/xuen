#!/usr/bin/env python3
"""WorFuse (Round 1): Geometry-Conditioned World Model + Multi-Sensor Fusion
for Intent-Aware Embodied Collaboration.

Builds on Geo-Flex-GNN (R7) / DIM-MW (R6):
  - heterogeneous sensors with latency, dropout, corruption
  - latency-compensated inverse-variance latent fusion + Mahalanobis gating
  - identified linear-Gaussian recurrent world model (RSSM instantiation)
  - imagination-based risk-aware MPC + epistemic uncertainty propagation
"""
import numpy as np
from scipy.stats import chi2
from collections import defaultdict

DT = 0.1
D = 10
PX, PY, VX, VY, OX, OY, OVX, OVY, GX, GY = range(10)
GOALS = np.array([[0.8, 4.2], [4.2, 4.2], [0.8, 2.5], [4.2, 2.5]])
START = np.array([2.5, 0.6])

# True linear dynamics
A_TRUE = np.eye(D)
A_TRUE[PX, VX] = DT; A_TRUE[PY, VY] = DT
A_TRUE[OX, OVX] = DT; A_TRUE[OY, OVY] = DT
B_TRUE = np.zeros((D, 2))
B_TRUE[PX, 0] = 0.5 * DT * DT; B_TRUE[PY, 1] = 0.5 * DT * DT
B_TRUE[VX, 0] = DT; B_TRUE[VY, 1] = DT
Q_TRUE = np.diag([0.002, 0.002, 0.01, 0.01, 0.001, 0.001, 0.0005, 0.0005, 0.0, 0.0])

# Sensor observation matrices and noise
def _sel(dims):
    C = np.zeros((len(dims), D))
    for r, d in enumerate(dims):
        C[r, d] = 1.0
    return C

SENSORS = [
    dict(name='proprio', C=_sel([PX, PY, VX, VY]), sig=np.array([0.05, 0.05, 0.08, 0.08]), lat=0, drop_w=0.5),
    dict(name='lidar',   C=_sel([PX, PY, OX, OY]), sig=np.array([0.12, 0.12, 0.12, 0.12]), lat=2, drop_w=1.0),
    dict(name='vision',  C=_sel([PX, PY, OX, OY, GX, GY]), sig=np.array([0.20, 0.20, 0.20, 0.20, 0.25, 0.25]), lat=4, drop_w=1.0),
    dict(name='tactile', C=_sel([PX, PY, GX, GY]), sig=np.array([0.18, 0.18, 0.30, 0.30]), lat=1, drop_w=1.5),
]
for s in SENSORS:
    s['R'] = np.diag(s['sig'] ** 2)
    s['y_dim'] = s['C'].shape[0]
MAX_LAT = max(s['lat'] for s in SENSORS)
R_EQUAL = float(np.mean([np.mean(s['sig'] ** 2) for s in SENSORS]))

# Collision configuration
OBS_RADIUS = 0.50
ROBOT_RADIUS = 0.18
R_COLL = OBS_RADIUS + ROBOT_RADIUS
R_SAFE = R_COLL + 0.15
V_MAX = 1.6
A_MAX = 2.0


def sample_episode(rng, p_drop=0.0, p_corr=0.0):
    goal_idx = rng.integers(len(GOALS))
    goal = GOALS[goal_idx]
    # obstacle starts somewhere in central band and drifts
    obs_pos = np.array([rng.uniform(2.0, 3.0), rng.uniform(1.8, 3.2)])
    ang = rng.uniform(0, 2 * np.pi)
    speed = rng.uniform(0.18, 0.30)
    obs_vel = speed * np.array([np.cos(ang), np.sin(ang)])
    s = np.zeros(D)
    s[PX:PX+2] = START; s[VX:VX+2] = 0.0
    s[OX:OX+2] = obs_pos; s[OVX:OVX+2] = obs_vel
    s[GX:GX+2] = goal
    # pre-generate sensor streams: each entry (arrival_time, timestamp, sensor_idx, y)
    streams = []
    for m, sdef in enumerate(SENSORS):
        for t in range(140):
            state_t = step_state(s, np.zeros(2), rng, noise=True)[0] if False else None
            # filled lazily in run loop instead
    return s, goal_idx


def step_state(s, a, rng, add_noise=True):
    a = np.clip(a, -A_MAX, A_MAX)
    n = A_TRUE @ s + B_TRUE @ a
    if add_noise:
        n = n + rng.multivariate_normal(np.zeros(D), Q_TRUE)
    # clip robot velocity
    sp = np.linalg.norm(n[VX:VX+2])
    if sp > V_MAX:
        n[VX:VX+2] *= V_MAX / sp
    return n, a


class KalmanFusion:
    """Latency-compensated information fusion with innovation gating.

    If `latency_comp=False`, delayed observations are applied at arrival time to
    the current state (naive). If `use_gate=False`, no Mahalanobis rejection.
    If `equal_R=True`, all sensors share an isotropic noise covariance.
    """
    def __init__(self, A, B, Q, latency_comp=True, use_gate=True, equal_R=False):
        self.A, self.B, self.Q = A, B, Q
        self.latency_comp = latency_comp
        self.use_gate = use_gate
        self.equal_R = equal_R
        self.reset()

    def reset(self):
        self.mean0 = np.zeros(D)
        self.mean0[PX:PX+2] = START
        self.cov0 = np.diag([0.08, 0.08, 0.05, 0.05,
                             3.0, 3.0, 2.0, 2.0, 5.0, 5.0])
        self.prior_mean = self.mean0.copy()
        self.prior_cov = self.cov0.copy()
        self.post_mean = []  # per timestamp
        self.post_cov = []
        self.actions = []
        self.obs_by_time = defaultdict(list)
        self.time = 0
        self.gated_ids = set()
        self.next_oid = 0

    @property
    def gated(self):
        return len(self.gated_ids)

    def R_for(self, m):
        if self.equal_R:
            return R_EQUAL * np.eye(SENSORS[m]['y_dim'])
        return SENSORS[m]['R']

    def predict(self, mean, cov, a):
        mean = self.A @ mean + self.B @ a
        cov = self.A @ cov @ self.A.T + self.Q
        return mean, cov

    def update(self, mean, cov, C, R, y, oid=None):
        S = C @ cov @ C.T + R
        innov = y - C @ mean
        try:
            Sinv = np.linalg.inv(S)
            d2 = float(innov @ Sinv @ innov)
        except np.linalg.LinAlgError:
            return mean, cov, False
        # chi-square gate (99.9% per measurement vector)
        if self.use_gate and d2 > chi2.ppf(0.999, df=len(y)):
            if oid is not None:
                self.gated_ids.add(oid)
            return mean, cov, False
        K = cov @ C.T @ Sinv
        mean = mean + K @ innov
        cov = (np.eye(D) - K @ C) @ cov
        cov = 0.5 * (cov + cov.T)
        return mean, cov, True

    def add_observation(self, arrival_t, timestamp, m, y):
        oid = self.next_oid
        self.next_oid += 1
        if not self.latency_comp:
            # naive: treat delayed observation as a current observation
            self.obs_by_time[arrival_t].append((m, y, oid))
        else:
            self.obs_by_time[timestamp].append((m, y, oid))

    def advance(self, t, a_prev):
        """Compute posterior at time t after processing arrived observations."""
        self.time = t
        if not self.latency_comp:
            if t == 0:
                mean, cov = self.prior_mean, self.prior_cov
            else:
                mean, cov = self.predict(self.post_mean[t-1], self.post_cov[t-1], a_prev)
            for m, y, oid in self.obs_by_time[t]:
                mean, cov, _ = self.update(mean, cov, SENSORS[m]['C'], self.R_for(m), y, oid)
            while len(self.post_mean) <= t:
                self.post_mean.append(mean); self.post_cov.append(cov)
            self.post_mean[t], self.post_cov[t] = mean, cov
            return mean, cov

        # latency-compensated replay over the last MAX_LAT steps
        k = max(0, t - MAX_LAT)
        if k == 0:
            mean, cov = self.prior_mean, self.prior_cov
        else:
            mean, cov = self.post_mean[k-1], self.post_cov[k-1]
        while len(self.post_mean) < t + 1:
            self.post_mean.append(mean); self.post_cov.append(cov)
        for j in range(k, t + 1):
            if j > 0:
                a = self.actions[j-1] if j - 1 < len(self.actions) else a_prev
                mean, cov = self.predict(mean, cov, a)
            for m, y, oid in self.obs_by_time[j]:
                mean, cov, _ = self.update(mean, cov, SENSORS[m]['C'], self.R_for(m), y, oid)
            self.post_mean[j], self.post_cov[j] = mean, cov
        return mean, cov

    def estimate(self, t):
        return self.post_mean[t], self.post_cov[t]


def identify_world_model(rng, n=2000):
    """Identify (A,B,Q) from exploratory transitions (least squares).

    States are freshly randomized to excite every latent coordinate; the
    identified linear-Gaussian recurrent model is the structured RSSM used by
    the filter and the imagination planner.
    """
    Z, Y, res = [], [], []
    for i in range(n):
        s = np.zeros(D)
        s[PX:PX+2] = rng.uniform(0.0, 5.0, 2)
        s[VX:VX+2] = rng.normal(0, 0.5, 2)
        s[OX:OX+2] = rng.uniform(0.0, 5.0, 2)
        s[OVX:OVX+2] = rng.normal(0, 0.2, 2)
        s[GX:GX+2] = rng.uniform(0.0, 5.0, 2)
        a = rng.uniform(-A_MAX, A_MAX, size=2)
        nxt, _ = step_state(s, a, rng, add_noise=True)
        Z.append(np.concatenate([s, a]))
        Y.append(nxt)
    Z = np.array(Z); Y = np.array(Y)
    theta, *_ = np.linalg.lstsq(Z, Y, rcond=None)
    A_hat = theta[:-2].T
    B_hat = theta[-2:].T
    pred = Z @ theta
    resid = Y - pred
    Q_hat = np.cov(resid.T) + 1e-6 * np.eye(D)
    return A_hat, B_hat, Q_hat


# ---------------------------------------------------------------------------
# Controllers
# ---------------------------------------------------------------------------
def reactive_action(mean, P=None):
    p = mean[PX:PX+2]; v = mean[VX:VX+2]
    g = mean[GX:GX+2]; o = mean[OX:OX+2]; ov = mean[OVX:OVX+2]
    a = 2.2 * (g - p) - 1.4 * v
    d = p - o
    nd = np.linalg.norm(d) + 1e-6
    # repulsion from obstacle incl. predicted one-step position
    op = o + ov * DT
    do = p - op; ndo = np.linalg.norm(do) + 1e-6
    if ndo < R_SAFE * 2.2:
        a += 5.0 * (R_SAFE * 2.2 - ndo) * (do / ndo)
    return np.clip(a, -A_MAX, A_MAX)


def mpc_imagine_action(mean, P, A, B, Q, rng=None, H=7):
    """Risk-aware latent imagination with epistemic uncertainty propagation."""
    p = mean[PX:PX+2]; g = mean[GX:GX+2]
    best_a, best_cost = np.zeros(2), 1e18
    # candidate accelerations
    cands = [np.zeros(2)]
    for ang in np.linspace(0, 2 * np.pi, 8, endpoint=False):
        for mag in (0.5 * A_MAX, A_MAX):
            cands.append(mag * np.array([np.cos(ang), np.sin(ang)]))
    # propagate covariance one step to estimate position uncertainty
    P1 = A @ P @ A.T + Q
    sig_p = np.sqrt(max(P1[PX, PX] + P1[PY, PY], 1e-6))
    sig_o = np.sqrt(max(P1[OX, OX] + P1[OY, OY], 1e-6))
    sig_g = np.sqrt(max(P1[GX, GX] + P1[GY, GY], 1e-6))

    for a0 in cands:
        s = mean.copy()
        s, _ = s @ A.T + B @ a0, None
        # clip velocity in imagination
        sp = np.linalg.norm(s[VX:VX+2])
        if sp > V_MAX:
            s[VX:VX+2] *= V_MAX / sp
        min_clear = 1e9
        for h in range(H):
            # nominal goal-directed continuation
            if h > 0:
                ak = 2.2 * (s[GX:GX+2] - s[PX:PX+2]) - 1.4 * s[VX:VX+2]
                d = s[PX:PX+2] - (s[OX:OX+2] + s[OVX:OVX+2] * DT)
                nd = np.linalg.norm(d) + 1e-6
                if nd < R_SAFE * 2.2:
                    ak += 5.0 * (R_SAFE * 2.2 - nd) * (d / nd)
                ak = np.clip(ak, -A_MAX, A_MAX)
            else:
                ak = a0
            s = A @ s + B @ ak
            sp = np.linalg.norm(s[VX:VX+2])
            if sp > V_MAX:
                s[VX:VX+2] *= V_MAX / sp
            clear = np.linalg.norm(s[PX:PX+2] - s[OX:OX+2])
            min_clear = min(min_clear, clear)
        goal_dist = np.linalg.norm(s[PX:PX+2] - s[GX:GX+2])
        # epistemic uncertainty grows over horizon
        unc_g = sig_g * np.sqrt(H) * 0.15
        unc_o = sig_o * np.sqrt(H) * 0.15
        # smooth collision risk: margin shrinks with uncertainty
        margin = min_clear - (R_SAFE + 1.5 * np.sqrt(sig_o**2 + sig_p**2))
        risk = 1.0 / (1.0 + np.exp(margin / 0.12)) if margin < 1.0 else 0.0
        cost = goal_dist + 6.0 * risk + 0.35 * unc_g + 0.5 * unc_o + 0.03 * np.linalg.norm(a0)
        if cost < best_cost:
            best_cost, best_a = cost, a0
    return np.clip(best_a, -A_MAX, A_MAX)


# ---------------------------------------------------------------------------
# Episode runner
# ---------------------------------------------------------------------------
def run_episode(mode, seed, p_drop=0.0, p_corr=0.0, T=70, A_hat=None, B_hat=None, Q_hat=None):
    rng = np.random.default_rng(seed)
    goal_idx = int(rng.integers(len(GOALS)))
    goal = GOALS[goal_idx]
    obs_pos = np.array([rng.uniform(2.0, 3.0), rng.uniform(1.8, 3.2)])
    ang = rng.uniform(0, 2 * np.pi)
    speed = rng.uniform(0.18, 0.30)
    obs_vel = speed * np.array([np.cos(ang), np.sin(ang)])
    s = np.zeros(D)
    s[PX:PX+2] = START; s[VX:VX+2] = 0.0
    s[OX:OX+2] = obs_pos; s[OVX:OVX+2] = obs_vel
    s[GX:GX+2] = goal

    if mode == 'proprio':
        filt = KalmanFusion(A_hat, B_hat, Q_hat, latency_comp=True, use_gate=True, equal_R=False)
    elif mode == 'naive':
        filt = KalmanFusion(A_hat, B_hat, Q_hat, latency_comp=False, use_gate=False, equal_R=True)
    elif mode == 'latency_equal':
        filt = KalmanFusion(A_hat, B_hat, Q_hat, latency_comp=True, use_gate=False, equal_R=True)
    elif mode == 'wor_fuse_nogate':
        filt = KalmanFusion(A_hat, B_hat, Q_hat, latency_comp=True, use_gate=False, equal_R=False)
    elif mode == 'wor_fuse_filter':
        filt = KalmanFusion(A_hat, B_hat, Q_hat, latency_comp=True, use_gate=True, equal_R=False)
    elif mode == 'wor_fuse_full':
        filt = KalmanFusion(A_hat, B_hat, Q_hat, latency_comp=True, use_gate=True, equal_R=False)
    else:
        raise ValueError(mode)
    filt.reset()

    # pending arrivals: list per time of (m, y)
    arrivals = defaultdict(list)
    true_states = [s.copy()]
    sq_err = []
    intent_ok = []
    collided = False
    success = False
    action = np.zeros(2)
    min_clear = 1e9

    for t in range(T):
        # generate sensor observations from true state at time t
        for m, sdef in enumerate(SENSORS):
            if mode == 'proprio' and m != 0:
                continue
            drop_p = min(0.95, p_drop * sdef['drop_w'])
            if rng.random() < drop_p:
                continue
            y = sdef['C'] @ s + rng.multivariate_normal(np.zeros(sdef['y_dim']), sdef['R'])
            if p_corr > 0 and rng.random() < p_corr:
                bias_dir = rng.normal(size=sdef['y_dim'])
                bias_dir /= (np.linalg.norm(bias_dir) + 1e-6)
                y = y + bias_dir * rng.uniform(1.0, 2.0)
            arrivals[t + sdef['lat']].append((t, m, y))

        # deliver arrivals at time t
        for (ts, m, y) in arrivals.get(t, []):
            filt.add_observation(t, ts, m, y)

        # advance filter to time t
        a_prev = action
        mean, cov = filt.advance(t, a_prev)
        # apply velocity clipping / sanity not needed

        # choose action
        if mode == 'wor_fuse_full':
            action = mpc_imagine_action(mean, cov, A_hat, B_hat, Q_hat)
        else:
            action = reactive_action(mean, cov)
        filt.actions.append(action)

        # evaluate estimate at time t
        true_vec = s[[PX, PY, OX, OY, GX, GY]]
        est_vec = mean[[PX, PY, OX, OY, GX, GY]]
        sq_err.append(np.mean((true_vec - est_vec) ** 2))
        est_goal = mean[GX:GX+2]
        pred_idx = int(np.argmin(np.linalg.norm(GOALS - est_goal, axis=1)))
        intent_ok.append(pred_idx == goal_idx)

        # execute action
        s, _ = step_state(s, action, rng, add_noise=True)
        true_states.append(s.copy())
        clear = np.linalg.norm(s[PX:PX+2] - s[OX:OX+2])
        min_clear = min(min_clear, clear)
        if clear < R_COLL:
            collided = True
            break
        if np.linalg.norm(s[PX:PX+2] - s[GX:GX+2]) < 0.30:
            success = True
            break

    rmse = float(np.sqrt(np.mean(sq_err)))
    return dict(rmse=rmse, success=float(success and not collided), collision=float(collided),
                intent=float(np.mean(intent_ok)), min_clear=float(min_clear),
                steps=len(sq_err), gated=filt.gated)



# ---------------------------------------------------------------------------
# Controlled estimation benchmark (common sensor streams across methods)
# ---------------------------------------------------------------------------
def make_estimation_stream(seed, p_drop=0.0, p_corr=0.0, T=60):
    rng = np.random.default_rng(seed)
    goal_idx = int(rng.integers(len(GOALS)))
    goal = GOALS[goal_idx]
    obs_pos = np.array([rng.uniform(2.0, 3.0), rng.uniform(1.8, 3.2)])
    ang = rng.uniform(0, 2 * np.pi)
    speed = rng.uniform(0.18, 0.30)
    obs_vel = speed * np.array([np.cos(ang), np.sin(ang)])
    s = np.zeros(D)
    s[PX:PX+2] = START; s[VX:VX+2] = 0.0
    s[OX:OX+2] = obs_pos; s[OVX:OVX+2] = obs_vel
    s[GX:GX+2] = goal
    states = [s.copy()]
    actions = []
    arrivals = defaultdict(list)
    n_corrupt = 0
    for t in range(T):
        for m, sdef in enumerate(SENSORS):
            drop_p = min(0.95, p_drop * sdef['drop_w'])
            if rng.random() < drop_p:
                continue
            y = sdef['C'] @ s + rng.multivariate_normal(np.zeros(sdef['y_dim']), sdef['R'])
            if p_corr > 0 and rng.random() < p_corr:
                bias_dir = rng.normal(size=sdef['y_dim'])
                bias_dir /= (np.linalg.norm(bias_dir) + 1e-6)
                y = y + bias_dir * rng.uniform(1.5, 3.0)
                n_corrupt += 1
            arrivals[t + sdef['lat']].append((t, m, y))
        # oracle goal-directed action keeps the trajectory physically plausible
        a = reactive_action(s)
        actions.append(a)
        s, _ = step_state(s, a, rng, add_noise=True)
        states.append(s.copy())
    return dict(states=states, actions=actions, arrivals=arrivals,
                goal_idx=goal_idx, n_corrupt=n_corrupt)


def run_estimation_mode(mode, stream, A_hat, B_hat, Q_hat):
    if mode == 'proprio':
        filt = KalmanFusion(A_hat, B_hat, Q_hat, latency_comp=True, use_gate=True, equal_R=False)
    elif mode == 'naive':
        filt = KalmanFusion(A_hat, B_hat, Q_hat, latency_comp=False, use_gate=False, equal_R=True)
    elif mode == 'latency_equal':
        filt = KalmanFusion(A_hat, B_hat, Q_hat, latency_comp=True, use_gate=False, equal_R=True)
    elif mode == 'wor_fuse_nogate':
        filt = KalmanFusion(A_hat, B_hat, Q_hat, latency_comp=True, use_gate=False, equal_R=False)
    elif mode == 'wor_fuse_filter':
        filt = KalmanFusion(A_hat, B_hat, Q_hat, latency_comp=True, use_gate=True, equal_R=False)
    else:
        raise ValueError(mode)
    filt.reset()
    states = stream['states']; actions = stream['actions']
    T = len(actions)
    sq_err, intent_ok = [], []
    for t in range(T + 1):
        for (ts, m, y) in stream['arrivals'].get(t, []):
            if mode == 'proprio' and m != 0:
                continue
            filt.add_observation(t, ts, m, y)
        a_prev = actions[t-1] if t > 0 else np.zeros(2)
        mean, cov = filt.advance(t, a_prev)
        true_vec = states[t][[PX, PY, OX, OY, GX, GY]]
        est_vec = mean[[PX, PY, OX, OY, GX, GY]]
        sq_err.append(np.mean((true_vec - est_vec) ** 2))
        pred_idx = int(np.argmin(np.linalg.norm(GOALS - mean[GX:GX+2], axis=1)))
        intent_ok.append(pred_idx == stream['goal_idx'])
    return dict(rmse=float(np.sqrt(np.mean(sq_err))),
                intent=float(np.mean(intent_ok)), gated=float(filt.gated))


def estimation_benchmark(methods, scenarios, n_ep=50, seed_base=5000, A_hat=None, B_hat=None, Q_hat=None):
    out = {}
    for sc_name, (p_drop, p_corr) in scenarios.items():
        streams = [make_estimation_stream(seed_base + e, p_drop, p_corr)
                   for e in range(n_ep)]
        out[sc_name] = {}
        for mode in methods:
            rs = [run_estimation_mode(mode, st, A_hat, B_hat, Q_hat) for st in streams]
            out[sc_name][mode] = {
                'rmse': float(np.mean([r['rmse'] for r in rs])),
                'intent': float(np.mean([r['intent'] for r in rs])),
                'gated': float(np.mean([r['gated'] for r in rs])),
                'corrupt_events': float(np.mean([st['n_corrupt'] for st in streams])),
            }
    return out

def benchmark(methods, scenarios, n_ep=30, seed_base=2026):
    A_hat, B_hat, Q_hat = identify_world_model(np.random.default_rng(7), n=1200)
    results = {}
    for sc_name, (p_drop, p_corr) in scenarios.items():
        results[sc_name] = {}
        for mode in methods:
            rs = []
            for e in range(n_ep):
                r = run_episode(mode, seed_base + e, p_drop=p_drop, p_corr=p_corr,
                                A_hat=A_hat, B_hat=B_hat, Q_hat=Q_hat)
                rs.append(r)
            agg = {k: float(np.mean([r[k] for r in rs])) for k in
                   ['rmse', 'success', 'collision', 'intent', 'min_clear', 'steps', 'gated']}
            results[sc_name][mode] = agg
    return results, (A_hat, B_hat, Q_hat)


if __name__ == '__main__':
    methods = ['proprio', 'naive', 'latency_equal', 'wor_fuse_nogate',
               'wor_fuse_filter', 'wor_fuse_full']
    est_methods = ['proprio', 'naive', 'latency_equal', 'wor_fuse_nogate',
                   'wor_fuse_filter']
    scenarios = {
        'nominal': (0.0, 0.0),
        'dropout': (0.25, 0.0),
        'corrupt': (0.15, 0.12),
    }
    A_hat, B_hat, Q_hat = identify_world_model(np.random.default_rng(7), n=2000)
    print('=== World model identification ===')
    print('||A_hat-A_true||_F =', float(np.linalg.norm(A_hat - A_TRUE)))
    print('||B_hat-B_true||_F =', float(np.linalg.norm(B_hat - B_TRUE)))

    est = estimation_benchmark(est_methods, scenarios, n_ep=50,
                               A_hat=A_hat, B_hat=B_hat, Q_hat=Q_hat)
    print('\n=== Estimation benchmark (50 episodes, common streams, T=60) ===')
    print(f"{'scenario':<9}{'method':<17}{'RMSE':>8}{'Intent':>8}{'Gated':>8}")
    for sc in scenarios:
        for mode in est_methods:
            r = est[sc][mode]
            print(f"{sc:<9}{mode:<17}{r['rmse']:>8.4f}{r['intent']:>8.3f}{r['gated']:>8.2f}")
        print(f"{'':<9}corrupt_events/ep = {est[sc][est_methods[0]]['corrupt_events']:.2f}")

    res, _ = benchmark(methods, scenarios, n_ep=48)
    print('\n=== Control benchmark (48 episodes/scenario, T=70) ===')
    hdr = f"{'scenario':<9}{'method':<17}{'RMSE':>8}{'Succ':>8}{'Coll':>8}{'MinClr':>8}"
    print(hdr)
    for sc in scenarios:
        for mode in methods:
            r = res[sc][mode]
            print(f"{sc:<9}{mode:<17}{r['rmse']:>8.4f}"
                  f"{r['success']:>8.3f}{r['collision']:>8.3f}{r['min_clear']:>8.3f}")
