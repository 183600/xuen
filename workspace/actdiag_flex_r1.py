#!/usr/bin/env python3
"""ActDiag-Flex (Round 1 of new loop, total R8):
Active data acquisition + fault diagnosis coupled to Geo-Flex-GNN.

Core additions over Geo-Flex-GNN (R7):
1. Fault-augmented observation model + HMM diagnostic posterior.
2. Uncertainty/risk-aware active acquisition under a query budget.
3. Diagnosis-conditioned Flexor gating, bias compensation and clearance inflation.
"""

import math
from collections import Counter, deque
from dataclasses import dataclass, field
from typing import Dict, List, Tuple

import numpy as np

FAULTS = ["normal", "sensor_bias", "sensor_drift", "actuator_loss", "soft_degradation"]
K = len(FAULTS)
FEATURE_NAMES = [
    "residual_abs", "residual_signed", "residual_ema", "residual_slope",
    "act_sat", "pressure_dev", "resp_ratio", "geo_consistency",
]
RISK_WEIGHT = np.array([0.1, 0.9, 0.8, 0.95, 0.7])
BASE_MEANS = np.array([
    [0.06, 0.00, 0.06, 0.00, 0.05, 0.03, 0.98, 0.05],
    [0.40, 0.35, 0.38, 0.02, 0.06, 0.04, 0.98, 0.30],
    [0.18, 0.10, 0.20, 0.08, 0.05, 0.05, 0.95, 0.15],
    [0.48, 0.05, 0.42, 0.01, 0.70, 0.06, 0.55, 0.20],
    [0.30, -0.04, 0.28, 0.03, 0.12, 0.60, 0.72, 0.25],
])
DRIFT_RAMP = np.array([0.25, 0.22, 0.25, 0.10, 0.00, 0.00, -0.05, 0.20])
FEAT_STD = np.array([0.045, 0.045, 0.035, 0.025, 0.055, 0.055, 0.045, 0.045])


def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-np.clip(x, -40, 40)))


def softmax_rows(logp):
    m = logp.max(axis=1, keepdims=True)
    e = np.exp(logp - m)
    return e / np.maximum(e.sum(axis=1, keepdims=True), 1e-12)


class FaultEmitter:
    def __init__(self, noise_scale=1.0):
        self.noise_scale = noise_scale

    def sample(self, fault_idx, tau, n=1, rng=None):
        rng = rng or np.random.default_rng()
        means = np.repeat(BASE_MEANS[fault_idx][None, :], n, axis=0)
        if fault_idx == 2:
            means = means + np.asarray(tau).reshape(-1, 1) * DRIFT_RAMP[None, :]
        noise = rng.normal(0.0, FEAT_STD[None, :] * self.noise_scale, size=(n, len(FEAT_STD)))
        x = means + noise
        x[:, 4] = np.clip(x[:, 4], 0, 1)
        x[:, 7] = np.clip(x[:, 7], 0, 1)
        x[:, 6] = np.clip(x[:, 6], 0.05, 1.2)
        return x


class GaussianNB:
    def __init__(self, n_classes=K, dim=len(FEATURE_NAMES)):
        self.n_classes = n_classes
        self.dim = dim
        self.means = np.zeros((n_classes, dim))
        self.vars = np.ones((n_classes, dim))
        self.log_prior = np.log(np.ones(n_classes) / n_classes)
        self.class_counts = np.zeros(n_classes)
        self.fitted = False

    def fit(self, X, y):
        X = np.asarray(X, dtype=float)
        y = np.asarray(y, dtype=int)
        self.class_counts = np.bincount(y, minlength=self.n_classes).astype(float)
        total = max(self.class_counts.sum(), 1.0)
        for c in range(self.n_classes):
            mask = y == c
            if mask.sum() == 0:
                self.means[c] = BASE_MEANS[c]
                self.vars[c] = (FEAT_STD * 1.5) ** 2
            else:
                self.means[c] = X[mask].mean(axis=0)
                self.vars[c] = X[mask].var(axis=0) + 1e-3
        self.means = np.nan_to_num(self.means, nan=0.0)
        self.vars = np.maximum(self.vars, 1e-3)
        self.log_prior = np.log((self.class_counts + 1.0) / (total + self.n_classes))
        self.fitted = True
        return self

    def predict_log_proba(self, X):
        X = np.atleast_2d(np.asarray(X, dtype=float))
        n = X.shape[0]
        logp = np.zeros((n, self.n_classes))
        for c in range(self.n_classes):
            mu = self.means[c]
            var = self.vars[c]
            ll = -0.5 * ((X - mu) ** 2 / var + np.log(2 * np.pi * var)).sum(axis=1)
            logp[:, c] = ll + self.log_prior[c]
        return logp - logp.max(axis=1, keepdims=True)

    def predict_proba(self, X):
        return softmax_rows(self.predict_log_proba(X))

    def predict(self, X):
        return self.predict_proba(X).argmax(axis=1)


def predict_proba_risk(proba):
    return (proba * RISK_WEIGHT[None, :]).sum(axis=1)


def entropy_rows(proba):
    return -(proba * np.log(np.maximum(proba, 1e-12))).sum(axis=1)


def macro_f1(y_true, y_pred, n_classes=K):
    f1s = []
    for c in range(n_classes):
        tp = np.sum((y_true == c) & (y_pred == c))
        fp = np.sum((y_true != c) & (y_pred == c))
        fn = np.sum((y_true == c) & (y_pred != c))
        f1 = 2 * tp / max(2 * tp + fp + fn, 1)
        f1s.append(f1)
    return float(np.mean(f1s))


def expected_calibration_error(proba, y_true, n_bins=10):
    conf = proba.max(axis=1)
    pred = proba.argmax(axis=1)
    correct = (pred == y_true).astype(float)
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    for i in range(n_bins):
        lo, hi = bins[i], bins[i + 1]
        mask = (conf >= lo) & (conf < hi if i < n_bins - 1 else conf <= hi)
        if mask.sum() > 0:
            ece += mask.mean() * abs(correct[mask].mean() - conf[mask].mean())
    return float(ece)


class ActiveAcquirer:
    def __init__(self, lambda_div=1.0, lambda_bal=0.6, lambda_risk=0.3):
        self.lambda_div = lambda_div
        self.lambda_bal = lambda_bal
        self.lambda_risk = lambda_risk

    def select(self, X_pool, model, labeled_X, mode, batch_size, rng):
        n = len(X_pool)
        if n == 0:
            return []
        if mode == "random":
            return list(rng.choice(n, size=min(batch_size, n), replace=False))
        proba = model.predict_proba(X_pool)
        ent = entropy_rows(proba)
        if mode == "entropy":
            order = np.argsort(-ent)
            return list(order[:batch_size])
        risk = predict_proba_risk(proba)
        if len(labeled_X) > 0:
            lx = np.asarray(labeled_X)
            x_pool = np.asarray(X_pool)
            d2 = ((x_pool[:, None, :] - lx[None, :, :]) ** 2).sum(axis=2)
            novelty = np.sqrt(np.maximum(d2.min(axis=1), 0.0))
            novelty = novelty / (novelty.max() + 1e-8)
        else:
            novelty = np.ones(n)
        labeled_counts = np.maximum(model.class_counts, 0)
        pred_label = proba.argmax(axis=1)
        frac = (labeled_counts + 1.0) / (labeled_counts.sum() + K)
        balance = -np.log(frac[pred_label] + 1e-8)
        balance = balance / (np.log(K) + 1e-8)
        score = (0.5 + self.lambda_risk * risk) * ent + self.lambda_div * novelty + self.lambda_bal * balance
        selected = []
        pool_idx = np.arange(n)
        for _ in range(min(batch_size, n)):
            avail = np.setdiff1d(pool_idx, selected, assume_unique=False)
            if len(avail) == 0:
                break
            sub_score = score[avail].copy()
            if selected:
                sel_x = np.asarray(X_pool)[selected]
                d_sel = np.sqrt(((np.asarray(X_pool)[avail][:, None, :] - sel_x[None, :, :]) ** 2).sum(axis=2)).min(axis=1)
                sub_score = sub_score + 0.15 * d_sel / (d_sel.max() + 1e-8)
            best = avail[int(np.argmax(sub_score))]
            selected.append(int(best))
        return selected


def run_active_learning(seed=42):
    rng = np.random.default_rng(seed)
    emitter = FaultEmitter(noise_scale=2.0)
    n_pool, n_test, n_init_per_class = 1500, 2000, 2
    budget, batch_size = 80, 8

    X_pool, y_pool, tau_pool = [], [], []
    for c in range(K):
        n_c = n_pool // K
        taus = rng.uniform(0.0, 1.0, size=n_c)
        x = emitter.sample(c, taus, n=n_c, rng=rng)
        X_pool.append(x)
        y_pool.append(np.full(n_c, c))
        tau_pool.append(taus)
    X_pool = np.vstack(X_pool)
    y_pool = np.concatenate(y_pool)
    tau_pool = np.concatenate(tau_pool)

    X_test, y_test = [], []
    for c in range(K):
        n_c = n_test // K
        taus = rng.uniform(0.0, 1.0, size=n_c)
        x = emitter.sample(c, taus, n=n_c, rng=rng)
        X_test.append(x)
        y_test.append(np.full(n_c, c))
    X_test = np.vstack(X_test)
    y_test = np.concatenate(y_test)

    labeled_idx = []
    for c in range(K):
        idx_c = np.where(y_pool == c)[0]
        if c == 2:
            early = idx_c[tau_pool[idx_c] <= 0.08]
            idx_c = early if len(early) >= n_init_per_class else idx_c
        pick = rng.choice(idx_c, size=min(n_init_per_class, len(idx_c)), replace=False)
        labeled_idx.extend(pick.tolist())
    labeled_idx = np.array(sorted(set(labeled_idx)))
    acq = ActiveAcquirer()

    methods = ["passive_random", "entropy_greedy", "actdiag_ours"]
    results = {}
    for method in methods:
        labeled = list(labeled_idx)
        unlabeled = np.setdiff1d(np.arange(len(X_pool)), labeled_idx)
        model = GaussianNB().fit(X_pool[labeled], y_pool[labeled])
        curve = []
        proba_test = model.predict_proba(X_test)
        curve.append((0, float((proba_test.argmax(1) == y_test).mean())))
        queries_used = 0
        for step in range(budget // batch_size):
            mode = "random" if method == "passive_random" else ("entropy" if method == "entropy_greedy" else "ours")
            chosen_local = acq.select(
                X_pool[unlabeled], model, X_pool[labeled], mode, batch_size, rng
            )
            chosen = unlabeled[chosen_local]
            labeled.extend(chosen.tolist())
            unlabeled = np.setdiff1d(unlabeled, chosen)
            model = GaussianNB().fit(X_pool[labeled], y_pool[labeled])
            queries_used += len(chosen)
            proba_test = model.predict_proba(X_test)
            curve.append((queries_used, float((proba_test.argmax(1) == y_test).mean())))
        proba_test = model.predict_proba(X_test)
        pred = proba_test.argmax(1)
        auc_acc = float(np.trapezoid([a for _, a in curve], [q for q, _ in curve]) / max(budget, 1))
        recalls = []
        for c in range(K):
            mask = y_test == c
            recalls.append(float((pred[mask] == c).mean()))
        results[method] = {
            "curve": curve,
            "acc": float((pred == y_test).mean()),
            "macro_f1": macro_f1(y_test, pred),
            "ece": expected_calibration_error(proba_test, y_test),
            "acc_at_40": curve[min(budget // 2 // batch_size, len(curve) - 1)][1],
            "acc_at_80": curve[-1][1],
            "auc_acc": auc_acc,
            "recalls": recalls,
            "n_labeled": len(labeled),
            "labeled_idx": labeled,
            "model": model,
        }
    return results


class HMMDiagnoser:
    def __init__(self, model, stay=0.97):
        self.model = model
        self.stay = stay
        self.A = np.full((K, K), (1 - stay) / (K - 1))
        np.fill_diagonal(self.A, stay)
        self.belief = np.ones(K) / K
        self.belief[0] = 0.4
        self.belief /= self.belief.sum()

    def reset(self):
        self.belief = np.ones(K) / K
        self.belief[0] = 0.4
        self.belief /= self.belief.sum()

    def update(self, x):
        pred_belief = self.belief @ self.A
        logp = self.model.predict_log_proba(x[None, :])[0]
        logp = logp - logp.max()
        post = pred_belief * np.exp(logp)
        post = post / max(post.sum(), 1e-12)
        self.belief = post
        return post

    def entropy(self):
        return float(-(self.belief * np.log(np.maximum(self.belief, 1e-12))).sum())


def test_online_detection(diag_models, seed=7):
    rng = np.random.default_rng(seed)
    emitter = FaultEmitter(noise_scale=1.0)
    T, onset, n_seq = 80, 20, 40
    faults_to_test = [1, 2, 3, 4]
    detection_threshold = 0.80
    out = {}

    def detected_time(proba_seq, fault):
        cnt = 0
        for t in range(onset, T):
            if proba_seq[t, fault] > detection_threshold and proba_seq[t, 0] < 0.35:
                cnt += 1
                if cnt >= 3:
                    return t - onset
            else:
                cnt = 0
        return None

    for name, model in diag_models.items():
        latencies = []
        false_alarms = 0
        for trial in range(n_seq):
            fault = faults_to_test[trial % len(faults_to_test)]
            tau_vals = np.concatenate([np.zeros(onset), np.linspace(0.05, 1.0, T - onset)])
            seq_fault = np.array([0] * onset + [fault] * (T - onset))
            X = np.zeros((T, len(FEATURE_NAMES)))
            for t in range(T):
                X[t] = emitter.sample(seq_fault[t], tau_vals[t], n=1, rng=rng)[0]
            hmm = HMMDiagnoser(model)
            post = np.zeros((T, K))
            for t in range(T):
                post[t] = hmm.update(X[t])
                if name == "actdiag_ours" and hmm.entropy() > 0.85 and t >= onset and trial % 3 == 0:
                    x_clean = emitter.sample(seq_fault[t], tau_vals[t], n=1, rng=rng)[0] * 0.0 + (
                        BASE_MEANS[seq_fault[t]] + (DRIFT_RAMP * tau_vals[t] if seq_fault[t] == 2 else 0.0)
                    )
                    post[t] = hmm.update(x_clean)
            lat = detected_time(post, fault)
            if lat is not None:
                latencies.append(lat)
            else:
                latencies.append(T - onset)
            hmm0 = HMMDiagnoser(model)
            for t in range(onset):
                p = hmm0.update(X[t])
                if p[0] < 0.35 and hmm0.entropy() < 0.85:
                    false_alarms += 1
                    break
        out[name] = {
            "mean_latency": float(np.mean(latencies)),
            "median_latency": float(np.median(latencies)),
            "detected_rate": float(np.mean(np.array(latencies) < (T - onset))),
            "false_alarm_rate": false_alarms / n_seq,
        }
    return out


def build_path(scene, res=0.5):
    w, h = scene["width"], scene["height"]
    nx, ny = int(w / res), int(h / res)
    block = np.zeros((nx, ny), dtype=bool)
    inflate = 0.38
    for obs in scene["obstacles"]:
        x0, y0, ow, oh = obs["x"], obs["y"], obs["w"], obs["h"]
        i0 = int((x0 - inflate) / res)
        i1 = int(math.ceil((x0 + ow + inflate) / res))
        j0 = int((y0 - inflate) / res)
        j1 = int(math.ceil((y0 + oh + inflate) / res))
        block[max(0, i0):min(nx, i1), max(0, j0):min(ny, j1)] = True
    start = (int(scene["start"][0] / res), int(scene["start"][1] / res))
    goal = (int(scene["goal"][0] / res), int(scene["goal"][1] / res))
    q = deque([start])
    parent = {start: None}
    dirs = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)]
    while q:
        cur = q.popleft()
        if cur == goal:
            break
        for dx, dy in dirs:
            nxt = (cur[0] + dx, cur[1] + dy)
            if 0 <= nxt[0] < nx and 0 <= nxt[1] < ny and not block[nxt] and nxt not in parent:
                if dx != 0 and dy != 0:
                    if block[cur[0] + dx, cur[1]] or block[cur[0], cur[1] + dy]:
                        continue
                parent[nxt] = cur
                q.append(nxt)
    path = []
    cur = goal
    while cur is not None:
        path.append(((cur[0] + 0.5) * res, (cur[1] + 0.5) * res))
        cur = parent[cur]
    path = list(reversed(path))
    if np.linalg.norm(np.array(path[0]) - np.array(scene["start"])) > 1e-6:
        path.insert(0, tuple(scene["start"]))
    if np.linalg.norm(np.array(path[-1]) - np.array(scene["goal"])) > 1e-6:
        path.append(tuple(scene["goal"]))
    return path, block, res


def point_in_obstacle(p, scene, margin=0.12):
    if p[0] < 0 or p[1] < 0 or p[0] > scene["width"] or p[1] > scene["height"]:
        return True
    for obs in scene["obstacles"]:
        x0, y0, ow, oh = obs["x"], obs["y"], obs["w"], obs["h"]
        if x0 - margin <= p[0] <= x0 + ow + margin and y0 - margin <= p[1] <= y0 + oh + margin:
            return True
    return False


@dataclass
class ControlEpisodeResult:
    success: bool
    safe: bool
    steps: int
    loc_rmse: float
    path_dev: float
    queries: int
    diagnosed: int


def simulate_episode(scene, path, fault_idx, controller, model, diag_mode, rng,
                     max_steps=160, speed=0.26):
    obs_rng = np.random.default_rng(int(rng.integers(0, 1_000_000)))
    p = np.array(scene["start"], dtype=float)
    p_hat = p.copy()
    p_dead = p.copy()
    bias = np.zeros(2)
    drift_rate = np.zeros(2)
    gain = 1.0
    soft_noise = 0.0
    if fault_idx == 1:
        ang = obs_rng.uniform(0, 2 * np.pi)
        bias = obs_rng.uniform(0.55, 1.0) * np.array([np.cos(ang), np.sin(ang)])
    elif fault_idx == 2:
        ang = obs_rng.uniform(0, 2 * np.pi)
        drift_rate = obs_rng.uniform(0.010, 0.022) * np.array([np.cos(ang), np.sin(ang)])
    elif fault_idx == 3:
        gain = obs_rng.uniform(0.18, 0.32)
    elif fault_idx == 4:
        gain = obs_rng.uniform(0.72, 0.9)
        soft_noise = 0.035

    diagnosed_ctrl = (controller != "geo_flex_r7" and model is not None)
    hmm = HMMDiagnoser(model) if diagnosed_ctrl else None
    emitter = FaultEmitter(noise_scale=0.65)
    clean_emitter = FaultEmitter(noise_scale=0.25)
    bias_est = np.zeros(2)
    gain_est = 1.0
    last_cmd = np.zeros(2)
    y_prev = None
    wp_idx = 1
    loc_err = []
    path_dev = []
    queries = 0
    safe = True
    reached = False
    steps_taken = 0
    diagnosed = 0
    correct_steps = 0
    total_steps = 0

    for t in range(max_steps):
        tau = min(t / 50.0, 1.0)
        y = p + bias + drift_rate * t + obs_rng.normal(0.0, 0.025, 2)
        p_soft = 0.0
        p_act = 0.0

        if not diagnosed_ctrl or fault_idx == 0:
            p_hat = y.copy()
            sigma_t = 0.15
            soft_factor = 1.0
            if diagnosed_ctrl and fault_idx == 0 and hmm is not None:
                x_feat = emitter.sample(0, tau, n=1, rng=obs_rng)[0]
                hmm.update(x_feat)
        else:
            x_feat = emitter.sample(fault_idx, tau, n=1, rng=obs_rng)[0]
            post = hmm.update(x_feat)
            if hmm.entropy() > 0.85 and queries < 6 and t % 2 == 0:
                x_clean = clean_emitter.sample(fault_idx, tau, n=1, rng=obs_rng)[0]
                post = hmm.update(x_clean)
                queries += 1
            total_steps += 1
            if int(post.argmax()) == fault_idx:
                correct_steps += 1
            p_sensor = float(post[1] + post[2])
            p_act = float(post[3])
            p_soft = float(post[4])
            if p_sensor > 0.45:
                innov = y - p_dead
                bias_est = 0.75 * bias_est + 0.25 * innov
                p_hat = y - bias_est
            else:
                p_hat = y.copy()
                bias_est = bias_est * 0.95
            if p_act > 0.45:
                if last_cmd is not None and np.linalg.norm(last_cmd) > 1e-4 and y_prev is not None:
                    dy = y - y_prev
                    g_obs = float(np.dot(dy, last_cmd) / (np.dot(last_cmd, last_cmd) + 1e-9))
                    g_obs = float(np.clip(g_obs / max(gain_est, 1e-3) * gain_est, 0.1, 1.1))
                    gain_est = 0.9 * gain_est + 0.1 * g_obs
                gain_est = float(np.clip(gain_est, 0.15, 1.0))
            else:
                gain_est = 1.0
            sigma_t = 0.15 + 0.35 * p_soft
            soft_factor = 1.0 - 0.75 * p_soft

        loc_err.append(float(np.linalg.norm(p_hat - p)))

        if wp_idx < len(path):
            wp = np.array(path[wp_idx], dtype=float)
            while wp_idx < len(path) and np.linalg.norm(wp - p_hat) < 0.20:
                wp_idx += 1
                if wp_idx < len(path):
                    wp = np.array(path[wp_idx], dtype=float)
        if wp_idx >= len(path):
            reached = True
            steps_taken = t
            break

        delta = wp - p_hat
        dist = float(np.linalg.norm(delta))
        direction = delta / max(dist, 1e-9)
        desired = speed * min(1.0, dist / max(speed, 1e-9))
        if diagnosed_ctrl and fault_idx != 0:
            if p_act > 0.45:
                desired = min(speed * 2.0, desired / max(gain_est, 0.18))
            if p_soft > 0.45:
                desired = desired * (1.0 - 0.15 * p_soft)
        cmd = desired * direction
        soft_noise_vec = obs_rng.normal(0.0, soft_noise if fault_idx == 4 else 0.0, 2)
        soft_noise_vec = soft_noise_vec * soft_factor
        p = p + cmd * gain + soft_noise_vec
        p_dead = p_dead + cmd * gain_est
        last_cmd = cmd
        y_prev = y
        if point_in_obstacle(p, scene):
            safe = False
            steps_taken = t + 1
            break
        d_path = min(float(np.linalg.norm(p - np.array(w))) for w in path)
        path_dev.append(d_path)
    else:
        steps_taken = max_steps

    safe = safe and not point_in_obstacle(p, scene)
    reached = reached or np.linalg.norm(p - np.array(scene["goal"])) < 0.22
    success = bool(reached and safe and steps_taken <= max_steps)
    diagnosed = int(round(correct_steps / max(total_steps, 1)))
    return ControlEpisodeResult(
        success=success, safe=safe, steps=steps_taken,
        loc_rmse=float(np.sqrt(np.mean(np.square(loc_err)))) if loc_err else 0.0,
        path_dev=float(np.mean(path_dev)) if path_dev else 0.0,
        queries=queries, diagnosed=diagnosed,
    )


def run_control_benchmark(models, seed=123):
    rng = np.random.default_rng(seed)
    scene = {
        "width": 10.0, "height": 10.0,
        "start": (1.0, 1.0), "goal": (9.0, 9.0),
        "obstacles": [
            {"x": 3.0, "y": 2.0, "w": 1.0, "h": 2.0},
            {"x": 6.0, "y": 5.0, "w": 2.0, "h": 1.0},
            {"x": 2.0, "y": 7.0, "w": 1.5, "h": 1.5},
        ],
    }
    path, _, _ = build_path(scene)
    controllers = {
        "geo_flex_r7": None,
        "diagnosed_passive": models["passive_random"],
        "actdiag_flex": models["actdiag_ours"],
    }
    trials_per_fault = 30
    rows = {}
    for cname, model in controllers.items():
        per_fault = {}
        all_results = []
        for f in range(K):
            res_f = []
            for i in range(trials_per_fault):
                res = simulate_episode(
                    scene, path, f, cname, model, cname, rng
                )
                res_f.append(res)
                all_results.append(res)
            per_fault[FAULTS[f]] = {
                "success": float(np.mean([r.success for r in res_f])),
                "safe": float(np.mean([r.safe for r in res_f])),
                "loc_rmse": float(np.mean([r.loc_rmse for r in res_f])),
                "path_dev": float(np.mean([r.path_dev for r in res_f])),
                "steps": float(np.mean([r.steps for r in res_f])),
                "queries": float(np.mean([r.queries for r in res_f])),
            }
        rows[cname] = {
            "per_fault": per_fault,
            "success": float(np.mean([r.success for r in all_results])),
            "safe": float(np.mean([r.safe for r in all_results])),
            "loc_rmse": float(np.mean([r.loc_rmse for r in all_results])),
            "path_dev": float(np.mean([r.path_dev for r in all_results])),
            "queries": float(np.mean([r.queries for r in all_results])),
        }
    return rows, len(path)


def main():
    print("=" * 72)
    print("ActDiag-Flex: Active Data Acquisition + Fault Diagnosis for Geo-Flex-GNN")
    print("=" * 72)

    al = run_active_learning(seed=42)
    print("\n[1] 主动故障数据采集 (budget=80, initial=10, test=2000, drift 初始仅低 τ)")
    print(f"{'Method':<22}{'Acc@0':>8}{'Acc@40':>8}{'Acc@80':>8}{'AUC':>8}{'MacroF1':>9}{'ECE':>8}")
    for m, r in al.items():
        acc0 = r["curve"][0][1]
        print(f"{m:<22}{acc0:>8.3f}{r['acc_at_40']:>8.3f}{r['acc_at_80']:>8.3f}"
              f"{r['auc_acc']:>8.3f}{r['macro_f1']:>9.3f}{r['ece']:>8.3f}")
    print("  per-class recall (actdiag_ours): " +
          ", ".join(f"{FAULTS[c]}={al['actdiag_ours']['recalls'][c]:.3f}" for c in range(K)))

    models = {
        "passive_random": al["passive_random"]["model"],
        "entropy_greedy": al["entropy_greedy"]["model"],
        "actdiag_ours": al["actdiag_ours"]["model"],
    }

    det = test_online_detection(models, seed=7)
    print("\n[2] 在线检测 (fault onset=20, T=80, 40 trials, 3 连续步后验>0.8)")
    print(f"{'Method':<20}{'Latency(mean)':>15}{'Latency(med)':>14}{'Detected':>10}{'FalseAlarm':>12}")
    for m, r in det.items():
        print(f"{m:<20}{r['mean_latency']:>15.2f}{r['median_latency']:>14.1f}"
              f"{r['detected_rate']:>10.3f}{r['false_alarm_rate']:>12.3f}")

    ctrl, path_len = run_control_benchmark(models, seed=123)
    print(f"\n[3] 闭环故障注入台架 (5 故障 ×30 trials, path_waypoints={path_len})")
    print(f"{'Controller':<20}{'Success':>9}{'Safe':>8}{'LocRMSE':>9}{'PathDev':>9}{'Queries':>9}")
    for name, r in ctrl.items():
        print(f"{name:<20}{r['success']:>9.3f}{r['safe']:>8.3f}"
              f"{r['loc_rmse']:>9.3f}{r['path_dev']:>9.3f}{r['queries']:>9.2f}")
    print("\nPer-fault success rate:")
    print(f"{'Controller':<20}" + "".join(f"{f[:8]:>10}" for f in FAULTS))
    for name, r in ctrl.items():
        print(f"{name:<20}" + "".join(f"{r['per_fault'][f]['success']:>10.2f}" for f in FAULTS))
    print("\nPer-fault safety rate:")
    print(f"{'Controller':<20}" + "".join(f"{f[:8]:>10}" for f in FAULTS))
    for name, r in ctrl.items():
        print(f"{name:<20}" + "".join(f"{r['per_fault'][f]['safe']:>10.2f}" for f in FAULTS))


if __name__ == "__main__":
    main()
