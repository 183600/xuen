#!/usr/bin/env python3
"""OmniFlex-S2R (Round 1): 单模型多任务几何策略 + 分层残差校准的仿真到现实迁移

承接 Geo-Flex-GNN (R7)：
1. 单一共享策略 π_θ(s, g, z_task) 覆盖全部任务（单模型多任务），
   以任务描述子 z 做 FiLM 式线性调制，避免每任务独立模型。
2. 仿真到现实迁移：真实执行器存在隐仿射残差 a_eff = D_{m,k} a + c_{m,k}。
   用少量真实标定转移估计残差；提出分层共享适配器：
   D_{m,k} = D_m + Δ_{m,k},  c_{m,k} = c_m + δc_{m,k}
   —— 跨任务共享形态基座，任务差异用岭收缩修正（仍是单模型）。
3. 保形(conformal)不确定性证书：对仿射残差拟合给出逐点预测区间半径，
   在线把高不确定性指令向仿真名义动作回退（安全门控）。
"""

import time
import numpy as np

rng_global = np.random.default_rng(20261230)

# ---------------------------------------------------------------------------
# Environment constants
# ---------------------------------------------------------------------------
N_TASKS = 4
N_MORPHS = 3
HORIZON = 30
SUCCESS_RAD = 0.10
DT_POS = 0.10
GAMMA_V = 0.85
BETA_A = 0.15
ACTION_LIM = 1.0

# Task descriptors and goal regions
TASK_Z = np.array([[0.8, 0.4], [-0.6, 0.8], [0.5, -0.7], [-0.9, -0.3]])
TASK_KP = 3.5 + 1.5 * TASK_Z[:, 0]
TASK_KD = 1.4 + 0.5 * TASK_Z[:, 1]
TASK_GOAL_CENTER = np.array([[1.0, 0.6], [-0.9, 0.9], [0.8, -1.0], [-0.5, -0.7]])


def wrap_angle(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


# ---------------------------------------------------------------------------
# True simulator and hidden real dynamics
# ---------------------------------------------------------------------------
def sim_step(p, v, a_eff):
    v2 = GAMMA_V * v + BETA_A * a_eff
    p2 = p + DT_POS * v2
    return p2, v2


def make_real_dynamics(seed=7):
    """Per-morphology base D_m,c_m + small per-task perturbation."""
    rng = np.random.default_rng(seed)
    base = {}
    for m in range(N_MORPHS):
        phi = rng.uniform(-0.55, 0.55)
        c, s = np.cos(phi), np.sin(phi)
        R = np.array([[c, -s], [s, c]])
        scale = rng.uniform(0.55, 1.45)
        shear = rng.uniform(0.78, 1.22)
        D = scale * R @ np.diag([shear, 1.0 / shear])
        cvec = rng.uniform(-0.16, 0.16, size=2)
        base[m] = (D, cvec)
    true_aff = {}
    for m in range(N_MORPHS):
        D0, c0 = base[m]
        for k in range(N_TASKS):
            dphi = rng.normal(0.0, 0.09)
            c2, s2 = np.cos(dphi), np.sin(dphi)
            dR = np.array([[c2, -s2], [s2, c2]])
            dscale = 1.0 + rng.normal(0.0, 0.08)
            D = D0 + 0.25 * (dscale * dR - np.eye(2))
            cvec = c0 + rng.normal(0.0, 0.045, size=2)
            true_aff[(m, k)] = (D, cvec)
    return true_aff


TRUE_AFF = make_real_dynamics(seed=7)


def sample_goals():
    rng = np.random.default_rng(123)
    goals = {}
    for k in range(N_TASKS):
        gs = []
        for _ in range(20):
            center = TASK_GOAL_CENTER[k]
            g = center + rng.normal(0.0, 0.28, size=2)
            gs.append(g)
        goals[k] = gs
    return goals


EVAL_GOALS = sample_goals()


# ---------------------------------------------------------------------------
# Single multi-task simulation policy (ridge behavior cloning)
# ---------------------------------------------------------------------------
def policy_features(p, v, g, z):
    d = g - p
    z1, z2 = z[0], z[1]
    return np.array([
        d[0], d[1], v[0], v[1],
        z1 * d[0], z1 * d[1], z2 * d[0], z2 * d[1],
        z1 * v[0], z1 * v[1], z2 * v[0], z2 * v[1],
        1.0,
    ])


def sample_demo_data(n_per_task=260, seed=11):
    rng = np.random.default_rng(seed)
    X, Y, task_ids = [], [], []
    for k in range(N_TASKS):
        for _ in range(n_per_task):
            p = rng.uniform(-1.6, 1.6, size=2)
            v = rng.uniform(-1.2, 1.2, size=2)
            g = TASK_GOAL_CENTER[k] + rng.normal(0.0, 0.45, size=2)
            z = TASK_Z[k]
            a_des = TASK_KP[k] * (g - p) - TASK_KD[k] * v
            a_des = a_des + rng.normal(0.0, 0.01, size=2)
            X.append(policy_features(p, v, g, z))
            Y.append(a_des)
            task_ids.append(k)
    return np.array(X), np.array(Y), np.array(task_ids)


class SingleSharedPolicy:
    """Single shared linear policy with task-descriptor modulation."""

    def __init__(self, ridge=1e-4):
        self.ridge = ridge
        self.W = None

    def fit(self, X, Y):
        D = X.shape[1]
        self.W = np.linalg.solve(X.T @ X + self.ridge * np.eye(D), X.T @ Y)
        return self

    def act(self, p, v, g, k):
        phi = policy_features(p, v, g, TASK_Z[k])
        if getattr(self, 'bias', None) is not None:
            return np.clip(phi[:-1] @ self.W[:-1] + self.bias,
                           -ACTION_LIM, ACTION_LIM)
        return np.clip(phi @ self.W, -ACTION_LIM, ACTION_LIM)


class PerTaskPolicy:
    """Baseline: four independent policies (no shared parameters)."""

    def __init__(self, ridge=1e-4):
        self.ridge = ridge
        self.Ws = [None] * N_TASKS

    def fit(self, X, Y, task_ids):
        for k in range(N_TASKS):
            Xk = X[task_ids == k]
            Yk = Y[task_ids == k]
            self.Ws[k] = np.linalg.solve(
                Xk.T @ Xk + self.ridge * np.eye(Xk.shape[1]), Xk.T @ Yk)
        return self

    def act(self, p, v, g, k):
        phi = policy_features(p, v, g, TASK_Z[k])
        return np.clip(phi @ self.Ws[k], -ACTION_LIM, ACTION_LIM)


class DomainRandPolicy:
    """Baseline: shared policy trained against randomized hidden residuals."""

    def __init__(self, ridge=1e-4, n_samples=10, seed=21):
        self.ridge = ridge
        self.n_samples = n_samples
        self.seed = seed
        self.W = None
        self.bias = None

    def fit(self, X, Y):
        rng = np.random.default_rng(self.seed)
        Y_aug = np.zeros_like(Y)
        for i in range(len(X)):
            a_des = Y[i]
            acc = np.zeros(2)
            for _ in range(self.n_samples):
                phi = rng.uniform(-0.55, 0.55)
                scale = rng.uniform(0.55, 1.45)
                shear = rng.uniform(0.78, 1.22)
                c, s = np.cos(phi), np.sin(phi)
                R = np.array([[c, -s], [s, c]])
                D = scale * R @ np.diag([shear, 1.0 / shear])
                b = rng.uniform(-0.16, 0.16, size=2)
                try:
                    a_t = np.linalg.solve(D, a_des - b)
                except np.linalg.LinAlgError:
                    a_t = a_des
                acc += a_t
            Y_aug[i] = acc / self.n_samples
        D = X.shape[1]
        W = np.linalg.solve(X.T @ X + self.ridge * np.eye(D), X.T @ Y_aug)
        # absorb constant-feature bias into a fixed offset at act time
        self.bias = W[-1]
        self.W = W[:-1]
        self.W = np.vstack([self.W, np.zeros((1, 2))])
        return self

    def act(self, p, v, g, k):
        phi = policy_features(p, v, g, TASK_Z[k])
        return np.clip(phi @ self.W, -ACTION_LIM, ACTION_LIM)


# ---------------------------------------------------------------------------
# Residual affine models
# ---------------------------------------------------------------------------
def collect_real_data(policy, morph, task, n_samples, seed, n_steps=12):
    """Excited trajectories on the real robot -> transitions (a, a_eff)."""
    rng = np.random.default_rng(seed)
    D, c = TRUE_AFF[(morph, task)]
    # collect from random states/actions for identifiability
    A_rows = []
    Y_rows = []
    for _ in range(n_samples):
        p = rng.uniform(-0.8, 0.8, size=2)
        v = rng.uniform(-0.6, 0.6, size=2)
        # mix of random excitation and policy action
        if rng.random() < 0.6:
            a = rng.uniform(-0.95, 0.95, size=2)
        else:
            a = policy.act(p, v, p + rng.uniform(-0.4, 0.4, size=2), task)
        a_eff = D @ a + c + rng.normal(0.0, 0.022, size=2)
        v2 = GAMMA_V * v + BETA_A * a_eff + rng.normal(0.0, 0.004, size=2)
        # infer effective action from observed v2
        a_obs = (v2 - GAMMA_V * v) / BETA_A
        A_rows.append(np.array([a[0], a[1], 1.0]))
        Y_rows.append(a_obs)
    return np.array(A_rows), np.array(Y_rows)


class AffineAdapter:
    """Ridge affine model with optional hierarchical shared + task residual."""

    def __init__(self, lam_shared=1e-3, lam_task=2.0):
        self.lam_shared = lam_shared
        self.lam_task = lam_task
        self.mode = None
        self.Theta = None
        self.cov = None
        self.sigma2 = 0.0
        self.q_conf = 1.0
        self.alpha = 0.10

    # -- feature layouts -----------------------------------------------------
    @staticmethod
    def feat_pertask(a):
        return np.array([a[0], a[1], 1.0])

    @staticmethod
    def feat_pooled(a, m):
        x = np.zeros(3 * N_MORPHS)
        x[3 * m:3 * m + 3] = [a[0], a[1], 1.0]
        return x

    @staticmethod
    def feat_hier(a, m, k):
        # 9 shared (morph onehot * [a,1]) + 36 task residual ((m,k) onehot*[a,1])
        x = np.zeros(3 * N_MORPHS + 3 * N_MORPHS * N_TASKS)
        x[3 * m:3 * m + 3] = [a[0], a[1], 1.0]
        off = 3 * N_MORPHS + 3 * (m * N_TASKS + k)
        x[off:off + 3] = [a[0], a[1], 1.0]
        return x

    # -- fitting -------------------------------------------------------------
    def fit_pertask(self, data, lam=2e-2):
        self.mode = 'pertask'
        self.Theta = {}
        self.Minv = {}
        self.sigma2 = {}
        for key, (X, Y) in data.items():
            D = X.shape[1]
            M = X.T @ X + lam * np.eye(D)
            self.Theta[key] = np.linalg.solve(M, X.T @ Y)
            resid = Y - X @ self.Theta[key]
            self.sigma2[key] = float(np.mean(resid ** 2))
            self.Minv[key] = np.linalg.inv(M)
        return self

    def fit_pooled(self, data, P):
        """Pool all tasks per morphology: single shared residual model."""
        self.mode = 'pooled'
        Xs, Ys = [], []
        for (m, k), (Xraw, Y) in data.items():
            X = np.zeros((len(Xraw), 3 * N_MORPHS))
            X[:, 3 * m:3 * m + 3] = Xraw
            Xs.append(X)
            Ys.append(Y)
        X = np.vstack(Xs)
        Y = np.vstack(Ys)
        M = X.T @ X + self.lam_shared * np.eye(X.shape[1])
        Theta = np.linalg.solve(M, X.T @ Y)
        resid = Y - X @ Theta
        self.Theta = {'pooled': Theta}
        self.Minv = {'pooled': np.linalg.inv(M)}
        self.sigma2 = {'pooled': float(np.mean(resid ** 2))}
        return self

    def fit_hierarchical(self, data, P):
        """One single hierarchical ridge model over all (morph, task) pairs."""
        self.mode = 'hier'
        d = 3 * N_MORPHS + 3 * N_MORPHS * N_TASKS
        Xs, Ys = [], []
        for (m, k), (Xraw, Y) in data.items():
            X = np.zeros((len(Xraw), d))
            X[:, 0:3 * N_MORPHS] = np.stack(
                [self.feat_pooled(a, m) for a in Xraw])
            for i, a in enumerate(Xraw):
                off = 3 * N_MORPHS + 3 * (m * N_TASKS + k)
                X[i, off:off + 3] = [a[0], a[1], 1.0]
            Xs.append(X)
            Ys.append(Y)
        X = np.vstack(Xs)
        Y = np.vstack(Ys)
        lam = self.lam_shared * np.ones(d)
        lam[3 * N_MORPHS:] = self.lam_task
        M = X.T @ X + np.diag(lam)
        Theta = np.linalg.solve(M, X.T @ Y)
        resid = Y - X @ Theta
        self.Theta = {'hier': Theta}
        self.sigma2 = {'hier': float(np.mean(resid ** 2))}
        self.Minv = {'hier': np.linalg.inv(M)}
        self._d = d
        return self

    # -- querying ------------------------------------------------------------
    def _design(self, a, m, k):
        if self.mode == 'pertask':
            return self.feat_pertask(a)
        if self.mode == 'pooled':
            return self.feat_pooled(a, m)
        return self.feat_hier(a, m, k)

    def _params(self, m, k):
        if self.mode == 'pertask':
            key = (m, k)
            return self.Theta[key], self.Minv[key], self.sigma2[key]
        if self.mode == 'pooled':
            key = 'pooled'
            return self.Theta[key], self.Minv[key], self.sigma2[key]
        key = 'hier'
        return self.Theta[key], self.Minv[key], self.sigma2[key]

    def predict(self, a, m, k):
        Theta, _, _ = self._params(m, k)
        x = self._design(a, m, k)
        return x @ Theta, x

    def predictive_std(self, a, m, k):
        Theta, Minv, sig2 = self._params(m, k)
        x = self._design(a, m, k)
        var_one = sig2 * (1.0 + float(x @ Minv @ x))
        return float(np.sqrt(max(2.0 * var_one, 1e-12)))

    def extract_Dc(self, m, k):
        if self.mode == 'hier':
            Theta = self.Theta['hier']
            a0 = np.array([0.0, 0.0])
            _, x0 = self.predict(a0, m, k)
            c = x0 @ Theta
            D = np.zeros((2, 2))
            for j in range(2):
                ej = np.zeros(2)
                ej[j] = 1.0
                _, xj = self.predict(ej, m, k)
                D[:, j] = (xj @ Theta) - c
            return D, c
        if self.mode == 'pooled':
            Theta = self.Theta['pooled']
            base = 3 * m
            D = Theta[base:base + 2, :].T
            c = Theta[base + 2, :]
            return D, c
        Theta = self.Theta[(m, k)]
        return Theta[:2, :].T, Theta[2, :]

    # -- conformal calibration ----------------------------------------------
    def calibrate(self, cal_data, alpha=0.10):
        scores = []
        for (m, k), (X, Y) in cal_data.items():
            for i in range(len(X)):
                a = X[i]
                # X stored is raw [a,1]; recover a for feature design
                aa = np.array([a[0], a[1]])
                mu, _ = self.predict(aa, m, k)
                s = self.predictive_std(aa, m, k)
                resid = np.linalg.norm(Y[i] - mu)
                scores.append(resid / max(s, 1e-6))
        scores = np.array(sorted(scores))
        n = len(scores)
        idx = min(int(np.ceil((n + 1) * (1 - alpha))) - 1, n - 1)
        self.q_conf = float(scores[idx]) if n else 1.0
        self.alpha = alpha
        return self.q_conf

    # -- commands ------------------------------------------------------------
    def command(self, a_des, m, k, use_gate=False, delta_safe=0.06,
                damping=2.0):
        D, c = self.extract_Dc(m, k)
        # posterior uncertainty of D entries (approx)
        if self.mode == 'hier':
            Minv = self.Minv['hier']
            sig2 = self.sigma2['hier']
        elif self.mode == 'pooled':
            Minv = self.Minv['pooled']
            sig2 = self.sigma2['pooled']
        else:
            Minv = self.Minv[(m, k)]
            sig2 = self.sigma2[(m, k)]
        # trace cov of D via basis differences
        unc = 0.0
        a0 = np.zeros(2)
        _, x0 = self.predict(a0, m, k)
        for j in range(2):
            ej = np.zeros(2)
            ej[j] = 1.0
            _, xj = self.predict(ej, m, k)
            dx = xj - x0
            unc += 2.0 * sig2 * float(dx @ Minv @ dx)
        unc = float(np.sqrt(max(unc, 1e-12)))
        mu_reg = damping * unc
        try:
            a_cmd = np.linalg.solve(
                D.T @ D + mu_reg * np.eye(2), D.T @ (a_des - c))
        except np.linalg.LinAlgError:
            a_cmd = a_des.copy()
        if use_gate:
            # conformal radius on the commanded effect
            s_pred = self.predictive_std(a_cmd, m, k)
            radius = self.q_conf * s_pred
            if radius > delta_safe:
                beta = delta_safe / radius
                # blend back toward nominal simulation action (safe fallback)
                a_cmd = beta * a_cmd + (1.0 - beta) * a_des
        a_raw = a_cmd.copy()
        a_cmd = np.clip(a_cmd, -ACTION_LIM, ACTION_LIM)
        return a_cmd, a_raw


# ---------------------------------------------------------------------------
# Real rollout / evaluation
# ---------------------------------------------------------------------------
def real_rollout(policy, adapter, morph, task, goal, seed, mode='sim',
                 oracle=False, gate=False, delta_safe=0.06):
    rng = np.random.default_rng(seed)
    D, c = TRUE_AFF[(morph, task)]
    p = np.zeros(2)
    v = np.zeros(2)
    sat_steps = 0
    max_speed = 0.0
    for t in range(HORIZON):
        a_des = policy.act(p, v, goal, task)
        if mode == 'sim':
            a_cmd = a_des
            a_raw = a_cmd
        elif oracle:
            try:
                a_raw = np.linalg.solve(D, a_des - c)
            except np.linalg.LinAlgError:
                a_raw = a_des
            a_cmd = np.clip(a_raw, -ACTION_LIM, ACTION_LIM)
        else:
            a_cmd, a_raw = adapter.command(
                a_des, morph, task, use_gate=gate, delta_safe=delta_safe)
        if np.max(np.abs(a_raw)) > 1.2:
            sat_steps += 1
        a_eff = D @ a_cmd + c + rng.normal(0.0, 0.022, size=2)
        v = GAMMA_V * v + BETA_A * a_eff + rng.normal(0.0, 0.004, size=2)
        p = p + DT_POS * v
        max_speed = max(max_speed, float(np.linalg.norm(v)))
    dist = float(np.linalg.norm(p - goal))
    success = dist <= SUCCESS_RAD
    unstable = max_speed > 2.2 or np.linalg.norm(p) > 3.5
    return success, dist, sat_steps / HORIZON, unstable


def evaluate(name, policy, adapter=None, mode='sim', oracle=False, gate=False,
             delta_safe=0.06):
    succ = []
    dists = []
    sat = []
    unstable = 0
    n_ep = 0
    for m in range(N_MORPHS):
        for k in range(N_TASKS):
            for i, g in enumerate(EVAL_GOALS[k]):
                seed = 100000 + m * 10000 + k * 1000 + i
                s, d, sr, u = real_rollout(
                    policy, adapter, m, k, g, seed, mode=mode,
                    oracle=oracle, gate=gate, delta_safe=delta_safe)
                succ.append(float(s))
                dists.append(d)
                sat.append(sr)
                unstable += int(u)
                n_ep += 1
    print(f"{name:34s} | succ={np.mean(succ)*100:5.1f}% | "
          f"dist={np.mean(dists):.3f} | sat={np.mean(sat)*100:5.1f}% | "
          f"unstable={unstable/n_ep*100:4.1f}%")
    return {'succ': np.mean(succ), 'dist': np.mean(dists),
            'sat': np.mean(sat), 'unstable': unstable / n_ep}


# ---------------------------------------------------------------------------
# Conformal coverage check
# ---------------------------------------------------------------------------
def check_coverage(adapter, morph, task, n=400, seed=55):
    rng = np.random.default_rng(seed)
    D, c = TRUE_AFF[(morph, task)]
    covered = 0
    for _ in range(n):
        a = rng.uniform(-0.9, 0.9, size=2)
        y = D @ a + c + rng.normal(0.0, 0.022, size=2)
        mu, _ = adapter.predict(a, morph, task)
        s = adapter.predictive_std(a, morph, task)
        radius = adapter.q_conf * s
        if np.linalg.norm(y - mu) <= radius:
            covered += 1
    return covered / n


def main():
    t0 = time.time()
    print("=" * 78)
    print("OmniFlex-S2R (Round 1) | single-model multi-task + sim-to-real")
    print("=" * 78)

    X, Y, tids = sample_demo_data()
    single = SingleSharedPolicy().fit(X, Y)
    per_task = PerTaskPolicy().fit(X, Y, tids)
    dr = DomainRandPolicy().fit(X, Y)
    print(f"sim policy train MSE: single={np.mean((X@single.W-Y)**2):.2e}"
          f" (params={single.W.size}), "
          f"per-task params={sum(w.size for w in per_task.Ws)}")
    print()

    # Collect adaptation data (same budget for all adapters)
    n_adapt = 8
    data = {}
    cal_data = {}
    for m in range(N_MORPHS):
        for k in range(N_TASKS):
            Xa, Ya = collect_real_data(single, m, k, n_adapt,
                                       seed=5000 + m * 100 + k)
            data[(m, k)] = (Xa, Ya)
            Xc, Yc = collect_real_data(single, m, k, 4,
                                       seed=7000 + m * 100 + k)
            cal_data[(m, k)] = (Xc, Yc)

    ad_pt = AffineAdapter().fit_pertask(data)
    ad_pool = AffineAdapter(lam_shared=1e-3).fit_pooled(data, None)
    ad_hier = AffineAdapter(lam_shared=1e-3, lam_task=2.0).fit_hierarchical(
        data, None)
    q_hier = ad_hier.calibrate(cal_data, alpha=0.10)
    q_pool = ad_pool.calibrate(cal_data, alpha=0.10)
    print(f"conformal q: hier={q_hier:.2f}, pooled={q_pool:.2f}")
    print()

    print("-" * 78)
    print(f"Main results (n_adapt={n_adapt} transitions per condition, "
          f"240 episodes)")
    print("-" * 78)
    r = {}
    r['B0_oracle'] = evaluate("B0 Oracle affine inverse", single, oracle=True,
                              mode='real')
    r['B1_sim'] = evaluate("B1 Single policy, sim-only", single, mode='sim')
    r['B2_dr'] = evaluate("B2 Single policy + domain rand", dr, mode='sim')
    r['B1b_pertask_policy'] = evaluate("B1b Per-task sim policies", per_task,
                                       mode='sim')
    r['B3_pertask_adapt'] = evaluate("B3 Per-task residual adapter", single,
                                     ad_pt, mode='real')
    r['B4_pooled'] = evaluate("B4 Pooled residual adapter", single, ad_pool,
                              mode='real')
    r['B5_hier'] = evaluate("B5 OmniFlex-S2R (hier)", single, ad_hier,
                            mode='real')
    r['B6_hier_gate'] = evaluate("B6 OmniFlex-S2R (hier+gate)",
                                 single, ad_hier, mode='real', gate=True,
                                 delta_safe=0.06)

    # conformal coverage on test points
    covs = [check_coverage(ad_hier, m, k) for m in range(N_MORPHS)
            for k in range(N_TASKS)]
    print(f"\nConformal coverage (target 90%): mean={np.mean(covs)*100:.1f}% "
          f"min={np.min(covs)*100:.1f}% max={np.max(covs)*100:.1f}%")

    # sample efficiency sweep
    print("\n" + "-" * 78)
    print("Sample efficiency: success rate vs n_adapt per condition")
    print("-" * 78)
    for n_ad in (2, 4, 8, 12):
        d2, c2 = {}, {}
        for m in range(N_MORPHS):
            for k in range(N_TASKS):
                Xa, Ya = collect_real_data(single, m, k, n_ad,
                                           seed=5000 + m * 100 + k)
                d2[(m, k)] = (Xa, Ya)
                Xc, Yc = collect_real_data(single, m, k, 4,
                                           seed=7000 + m * 100 + k)
                c2[(m, k)] = (Xc, Yc)
        a_pt = AffineAdapter().fit_pertask(d2)
        a_pool = AffineAdapter(lam_shared=1e-3).fit_pooled(d2, None)
        a_h = AffineAdapter(lam_shared=1e-3, lam_task=2.0).fit_hierarchical(
            d2, None)
        a_h.calibrate(c2, alpha=0.10)
        b = evaluate(f"  n={n_ad:2d} per-task", single, a_pt, mode='real')
        p = evaluate(f"  n={n_ad:2d} pooled", single, a_pool, mode='real')
        h = evaluate(f"  n={n_ad:2d} hier(gate)", single, a_h, mode='real',
                     gate=True, delta_safe=0.06)
        print(f"    -> hier gain vs per-task: "
              f"{(h['succ']-b['succ'])*100:+.1f} pp")

    # parameter count summary
    print("\n" + "-" * 78)
    print("Model compactness:")
    print(f"  single shared policy params: {single.W.size}")
    print(f"  per-task policy total params: {sum(w.size for w in per_task.Ws)}")
    print(f"  hier adapter params: {ad_hier.Theta['hier'].size} "
          f"(shared part {3*N_MORPHS*2}, task residual part "
          f"{3*N_MORPHS*N_TASKS*2} mostly shrunk)")
    print(f"  elapsed: {time.time()-t0:.2f}s")


if __name__ == '__main__':
    main()
