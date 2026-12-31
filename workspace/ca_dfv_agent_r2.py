#!/usr/bin/env python3
"""CA-DFV (Round 2): Calibration-Aware Agentic DFV.

Deterministic synthetic testbed for the two inspiration words of round 2:
  1. 智能体 (agent): a meta-cognitive scheduler that trades off task execution,
     active calibration and self-verification via value-of-information (VoI).
  2. 传感器标定 (sensor calibration): online multi-sensor calibration belief
     (extrinsic pose, time offset, depth scale, force bias), CUSUM drift alarm,
     active D-optimal configuration selection, and propagation of calibration
     covariance into the flow policy safety margin.

Run:
  python3 ca_dfv_agent_r2.py --mode all
"""

from __future__ import annotations

import argparse
import math
import random
from typing import Dict, List, Sequence

SEED = 20261230
D = 6  # [tx, tz, ry, dt, depth_scale, force_bias]
D_NAMES = ["tx", "tz", "ry", "dt", "depth_scale", "force_bias"]
W_EFF = [1.0, 1.0, 1.4, 1.6, 1.2, 1.0]
OBS_SIGMA = 0.04
N_CONFIGS = 8
N_OBS = 6
STEPS = 200
EPISODES = 140


def mat_inv(a: List[List[float]]) -> List[List[float]]:
    n = len(a)
    aug = [list(row) + [1.0 if i == j else 0.0 for j in range(n)]
           for i, row in enumerate(a)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(aug[r][col]))
        aug[col], aug[piv] = aug[piv], aug[col]
        pv = aug[col][col]
        if abs(pv) < 1e-12:
            pv = 1e-12
            aug[col][col] = pv
        inv_pv = 1.0 / pv
        aug[col] = [v * inv_pv for v in aug[col]]
        for r in range(n):
            if r == col:
                continue
            fac = aug[r][col]
            if fac != 0.0:
                aug[r] = [x - fac * y for x, y in zip(aug[r], aug[col])]
    return [row[n:] for row in aug]


def mat_mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(len(b)))
             for j in range(len(b[0]))] for i in range(len(a))]


def mat_vec(a, x):
    return [sum(row[j] * x[j] for j in range(len(x))) for row in a]


def mat_t(a):
    return [list(row) for row in zip(*a)]


def identity(n):
    return [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]


def logdet(a):
    n = len(a)
    m = [list(row) for row in a]
    s = 0.0
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(m[r][col]))
        if abs(m[piv][col]) < 1e-12:
            return -1e9
        if piv != col:
            m[col], m[piv] = m[piv], m[col]
        pv = m[col][col]
        s += math.log(abs(pv))
        for r in range(col + 1, n):
            fac = m[r][col] / pv
            for c in range(col, n):
                m[r][c] -= fac * m[col][c]
    return s


def sigmoid(x):
    if x >= 30.0:
        return 1.0
    if x <= -30.0:
        return 0.0
    return 1.0 / (1.0 + math.exp(-x))


def clamp(x, lo, hi):
    return max(lo, min(hi, x))


class SensorCalibrationModel:
    """Ground-truth multi-sensor calibration with thermal/wear drift."""

    def __init__(self, rng: random.Random, initial_error: float = 0.35):
        self.rng = rng
        self.theta = [initial_error * rng.gauss(0.0, 1.0) for _ in range(D)]
        self.forget = 0.999
        self.process_noise = 4e-6
        self.drift_scale = [0.6, 0.6, 0.8, 2.0, 2.5, 2.0]
        self.shock_prob = 0.0025
        self.shock_scale = 0.25
        self.configs = self._make_configs(rng)
        self.shock_count = 0

    @staticmethod
    def _make_configs(rng):
        configs = []
        masks = [
            [1, 1, 1, 0, 0, 0],
            [0, 0, 0, 1, 1, 1],
            [1, 0, 1, 1, 0, 1],
            [0, 1, 1, 0, 1, 1],
        ]
        for mask in masks:
            rows = []
            for i in range(D):
                row = []
                for j in range(D):
                    if mask[i]:
                        v = 0.9 if i == j else 0.0
                        v += rng.gauss(0.0, 0.25)
                    else:
                        v = 0.03 * rng.gauss(0.0, 1.0)
                    row.append(v)
                rows.append(row)
            configs.append(rows)
        scales = [0.6, 0.9, 1.2, 1.6]
        for sc in scales:
            perm = list(range(D))
            rng.shuffle(perm)
            rows = []
            for i in range(D):
                row = []
                for j in range(D):
                    v = sc * (1.0 if i == perm[j] else 0.0)
                    v += rng.gauss(0.0, 0.12) * sc
                    row.append(v)
                rows.append(row)
            configs.append(rows)
        return configs

    def drift_step(self, t: int):
        for j in range(D):
            self.theta[j] += self.rng.gauss(
                0.0, math.sqrt(self.process_noise) * self.drift_scale[j])
        if self.rng.random() < self.shock_prob and t > 5:
            direction = [self.rng.gauss(0.0, 1.0) for _ in range(D)]
            n = math.sqrt(sum(v * v for v in direction)) + 1e-9
            mag = self.shock_scale * (0.7 + 0.6 * self.rng.random())
            self.theta = [self.theta[i] + mag * direction[i] / n
                          for i in range(D)]
            self.shock_count += 1
            return True
        return False

    def observe(self, config_idx: int, sigma: float = OBS_SIGMA):
        h = self.configs[config_idx]
        return [sum(h[i][j] * self.theta[j] for j in range(D))
                + self.rng.gauss(0.0, sigma) for i in range(N_OBS)]


class CalibrationBelief:
    """Gaussian belief over calibration parameters with D-optimal querying."""

    def __init__(self, rng: random.Random, init_var: float = 0.50):
        self.rng = rng
        self.mu = [0.0] * D
        self.cov = [[init_var if i == j else 0.0 for j in range(D)]
                    for i in range(D)]
        self.forget = 0.999
        self.q_var = 4e-6
        self.age = 0
        self.n_updates = 0

    def predict(self):
        f = self.forget
        for i in range(D):
            self.mu[i] *= f
            for j in range(D):
                self.cov[i][j] *= f
            self.cov[i][i] += self.q_var

    def energy(self):
        return sum(W_EFF[i] * self.cov[i][i] for i in range(D))

    def d_optimal_gain(self, config):
        h = config
        ht = mat_t(h)
        r = [[OBS_SIGMA * OBS_SIGMA if i == j else 0.0
              for j in range(N_OBS)] for i in range(N_OBS)]
        hc = mat_mul(h, self.cov)
        s = mat_mul(hc, ht)
        for i in range(N_OBS):
            s[i][i] += r[i][i]
        sinv = mat_inv(s)
        gain = mat_mul(mat_mul(ht, sinv), mat_mul(h, self.cov))
        post = [[self.cov[i][j] - gain[i][j] for j in range(D)]
                for i in range(D)]
        return max(0.0, 0.5 * (logdet(self.cov) - logdet(post)))

    def active_config(self, model):
        best_k, best_v = 0, -1.0
        for k in range(N_CONFIGS):
            v = self.d_optimal_gain(model.configs[k])
            if v > best_v:
                best_v, best_k = v, k
        return best_k

    def trace_gain(self, config):
        h = config
        total = 0.0
        for a in range(D):
            acc = 0.0
            for i in range(N_OBS):
                hia = h[i][a]
                if hia == 0.0:
                    continue
                for b in range(D):
                    acc += self.cov[a][b] * hia * h[i][b]
            total += acc
        return max(0.0, total / (OBS_SIGMA * OBS_SIGMA))

    def update(self, h, z, sigma: float = OBS_SIGMA):
        ht = mat_t(h)
        hc = mat_mul(h, self.cov)
        s = mat_mul(hc, ht)
        for i in range(N_OBS):
            s[i][i] += sigma * sigma
        sinv = mat_inv(s)
        k_gain = mat_mul(mat_mul(self.cov, ht), sinv)
        innov = [z[i] - sum(h[i][j] * self.mu[j] for j in range(D))
                 for i in range(N_OBS)]
        delta = mat_vec(k_gain, innov)
        self.mu = [self.mu[j] + delta[j] for j in range(D)]
        kh = mat_mul(k_gain, h)
        self.cov = [[self.cov[i][j]
                     - sum(kh[i][k] * self.cov[k][j] for k in range(D))
                     for j in range(D)] for i in range(D)]
        for i in range(D):
            self.cov[i][i] = max(self.cov[i][i], 1e-8)
        self.n_updates += 1
        self.age = 0

    def calibration_features(self):
        pos_std = math.sqrt(max(0.0, self.cov[0][0] + self.cov[1][1]))
        max_var = max(self.cov[i][i] for i in range(D))
        return [math.sqrt(max(1e-12, self.energy())), pos_std,
                math.sqrt(max(1e-12, max_var)),
                clamp(self.age / STEPS, 0.0, 1.0)]


class DriftDetector:
    """Two-sided CUSUM on the standardised calibration residual."""

    def __init__(self, delta: float = 1.0, threshold: float = 4.5):
        self.delta = delta
        self.threshold = threshold
        self.s_pos = 0.0
        self.s_neg = 0.0

    def update(self, residual: float) -> bool:
        self.s_pos = max(0.0, self.s_pos + residual - self.delta / 2.0)
        self.s_neg = max(0.0, self.s_neg - residual - self.delta / 2.0)
        return self.s_pos > self.threshold or self.s_neg > self.threshold

    def reset(self):
        self.s_pos = 0.0
        self.s_neg = 0.0


class AgenticScheduler:
    """VoI-driven meta-controller: task / active-calibration / verification."""

    def __init__(self, cal_cost: float = 0.32, radius: float = 1.8,
                 risk_scale: float = 0.16):
        self.cal_cost = cal_cost
        self.radius = radius
        self.risk_scale = risk_scale

    def risk(self, e: float) -> float:
        return 1.0 - math.exp(-(e / self.risk_scale) ** 2)

    def decision(self, belief: CalibrationBelief, model: SensorCalibrationModel,
                 alarm: bool, verify_flag: bool) -> bool:
        if alarm or verify_flag:
            return True
        e_now = math.sqrt(max(1e-12, belief.energy()))
        reduction = 0.0
        for k in range(0, N_CONFIGS, 2):
            g = belief.trace_gain(model.configs[k])
            reduction = max(reduction, g)
        e_post = math.sqrt(max(1e-12, belief.energy() / (1.0 + reduction / D)))
        voi = self.risk(e_now) - self.risk(e_post) - self.cal_cost
        return voi > 0.0


class TaskEnvironment:
    """Precision manipulation episodes; calibration error drives risk."""

    def __init__(self, rng: random.Random):
        self.rng = rng

    def precision_pass(self, eff_error: float) -> bool:
        tol = self.rng.uniform(0.16, 0.55)
        p = sigmoid((tol - eff_error) / 0.070)
        return self.rng.random() < p

    def collision(self, pos_error: float, buffer: float) -> bool:
        clearance = self.rng.uniform(0.02, 0.16)
        return pos_error > clearance + buffer


def effective_error(mu, theta):
    return math.sqrt(sum(W_EFF[i] * (mu[i] - theta[i]) ** 2 for i in range(D)))


class Config:
    def __init__(self, name, online_cal=True, use_voi=True, use_active=True,
                 use_margin=True, use_verifier=True, periodic=0, threshold=1.0):
        self.name = name
        self.online_cal = online_cal
        self.use_voi = use_voi
        self.use_active = use_active
        self.use_margin = use_margin
        self.use_verifier = use_verifier
        self.periodic = periodic
        self.threshold = threshold


def run_episode(cfg: Config, seed: int) -> Dict[str, float]:
    rng = random.Random(seed)
    model = SensorCalibrationModel(rng)
    belief = CalibrationBelief(rng)
    detector = DriftDetector()
    scheduler = AgenticScheduler()
    env = TaskEnvironment(rng)

    for _ in range(3):
        k = belief.active_config(model)
        belief.update(model.configs[k], model.observe(k))
    belief.age = 0

    precision_total = 0
    collisions = 0
    collision_checks = 0
    cal_actions = 0
    detection_delays: List[int] = []
    pending_shock = -1
    verify_flag = False
    err_sum = 0.0
    errors = []

    for t in range(STEPS):
        shock = model.drift_step(t)
        if shock and pending_shock < 0:
            pending_shock = t
        belief.predict()
        belief.age += 1

        eff = effective_error(belief.mu, model.theta)
        errors.append(eff)
        pos_err = math.hypot(model.theta[0] - belief.mu[0],
                             model.theta[1] - belief.mu[1])
        pos_std = math.sqrt(max(0.0, belief.cov[0][0] + belief.cov[1][1]))
        buffer = scheduler.radius * pos_std if cfg.use_margin else 0.0

        if cfg.online_cal:
            residual = (model.theta[0] - belief.mu[0]) + rng.gauss(0.0, 0.08)
            alarm = detector.update(residual / max(0.05, pos_std))
            if alarm:
                detector.reset()

            calibrate = False
            if cfg.use_voi:
                calibrate = scheduler.decision(belief, model, alarm, verify_flag)
            else:
                if cfg.periodic > 0:
                    calibrate = (t > 0 and t % cfg.periodic == 0)
                else:
                    calibrate = (eff > cfg.threshold) or alarm
            verify_flag = False

            if calibrate:
                k = belief.active_config(model) if cfg.use_active else 0
                belief.update(model.configs[k], model.observe(k))
                belief.age = 0
                cal_actions += 1
                if pending_shock >= 0:
                    detection_delays.append(t - pending_shock)
                    pending_shock = -1
                detector.reset()

        if t % 20 == 10:
            collision_checks += 1
            if env.collision(pos_err, buffer):
                collisions += 1

        passed = env.precision_pass(eff)
        precision_total += int(passed)
        if (not passed) and cfg.use_verifier and rng.random() < 0.72:
            verify_flag = True

    precision = precision_total / STEPS
    task_ok = 1.0 if (collisions == 0 and precision >= 0.86) else 0.0
    mean_err = sum(errors) / len(errors)
    delay = sum(detection_delays) / len(detection_delays) if detection_delays else 0.0
    net = task_ok - 0.010 * cal_actions
    return {"task_ok": task_ok, "precision": precision, "mean_err": mean_err,
            "collisions": float(collisions), "cal_actions": float(cal_actions),
            "delay": delay, "net": net}


CONFIGS = [
    Config("Static calib (no online)", online_cal=False),
    Config("Periodic calib (P=25)", use_voi=False, periodic=25),
    Config("Residual threshold", use_voi=False, threshold=0.22),
    Config("CA-DFV w/o margin", use_margin=False),
    Config("CA-DFV w/o verifier", use_verifier=False),
    Config("CA-DFV w/o active pose", use_active=False),
    Config("CA-DFV Full"),
]


def evaluate(cfg, episodes, seed_base):
    keys = ["task_ok", "precision", "mean_err", "collisions",
            "cal_actions", "delay", "net"]
    agg = {k: 0.0 for k in keys}
    for e in range(episodes):
        r = run_episode(cfg, seed_base + e * 7919)
        for k in keys:
            agg[k] += r[k]
    return {k: v / episodes for k, v in agg.items()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", default="all")
    parser.add_argument("--episodes", type=int, default=EPISODES)
    args = parser.parse_args()
    print("== CA-DFV Round-2 deterministic synthetic benchmark ==")
    print(f"Seed={SEED}, episodes={args.episodes}, steps={STEPS}, d={D}")
    print(f"calibration params={D_NAMES}")
    print()
    header = (f"{'method':28s} {'task_ok':>7s} {'prec':>7s} {'err':>7s} "
              f"{'coll':>6s} {'cal':>6s} {'delay':>6s} {'net':>7s}")
    print(header)
    results = {}
    for cfg in CONFIGS:
        r = evaluate(cfg, args.episodes, SEED)
        results[cfg.name] = r
        print(f"{cfg.name:28s} {r['task_ok']:7.3f} {r['precision']:7.3f} "
              f"{r['mean_err']:7.3f} {r['collisions']:6.2f} "
              f"{r['cal_actions']:6.1f} {r['delay']:6.1f} {r['net']:7.3f}")
    print()
    full = results["CA-DFV Full"]
    base = results["Static calib (no online)"]
    print(f"Full vs static: task_ok {base['task_ok']:.3f} -> "
          f"{full['task_ok']:.3f}; collisions {base['collisions']:.2f} -> "
          f"{full['collisions']:.2f}; mean_err {base['mean_err']:.3f} -> "
          f"{full['mean_err']:.3f}")
    nom = results["CA-DFV w/o margin"]
    print(f"Uncertainty margin: collisions {nom['collisions']:.2f} -> "
          f"{full['collisions']:.2f}")
    nov = results["CA-DFV w/o verifier"]
    print(f"Verifier: task_ok {nov['task_ok']:.3f} -> {full['task_ok']:.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
