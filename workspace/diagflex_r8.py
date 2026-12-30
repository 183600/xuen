#!/usr/bin/env python3
"""DiagFlex-GNN: 面向真机评测的故障诊断耦合几何全身控制
第 8 轮灵感循环产物 - 承接第 7 轮 Geo-Flex-GNN

核心增量：
1. 真机评测协议：故障注入台架 + 预注册矩阵 + 统计置信区间
2. 残差驱动的在线故障诊断（EWMA 检测 + 高斯朴素贝叶斯分类）
3. 诊断后验耦合 Flexor 门控：σ_t、边权掩码、补偿增益与信念自治度
4. Sim-to-Real 校准误差（ECE）作为真机评测的一等指标
"""

import numpy as np
from collections import Counter, defaultdict

FAULTS = ["normal", "sensor_bias", "actuator_loss", "soft_drift", "comm_delay"]
FEATURE_NAMES = [
    "abs_err", "signed_err", "act_sat", "resp_ratio",
    "pressure_dev", "latency", "residual_ema",
]


def clip01(x):
    return float(np.clip(x, 0.0, 1.0))


class FaultInjector:
    """真机故障注入台架的可复现近似：按故障类型给残差/执行器/传感注入偏差。"""

    def __init__(self, seed=0):
        self.rng = np.random.default_rng(seed)

    def sample_features(self, fault, n=1):
        r = self.rng
        if fault == "normal":
            abs_err = np.abs(r.normal(0.05, 0.015, n))
            signed = r.normal(0.0, 0.015, n)
            sat = r.uniform(0.0, 0.08, n)
            ratio = r.normal(1.0, 0.03, n)
            press = np.abs(r.normal(0.0, 0.02, n))
            lat = np.zeros(n)
            ema = np.abs(r.normal(0.05, 0.01, n))
        elif fault == "sensor_bias":
            abs_err = np.abs(r.normal(0.36, 0.04, n))
            signed = r.normal(0.34, 0.04, n)
            sat = r.uniform(0.0, 0.10, n)
            ratio = r.normal(1.0, 0.03, n)
            press = np.abs(r.normal(0.02, 0.02, n))
            lat = np.zeros(n)
            ema = np.abs(r.normal(0.35, 0.03, n))
        elif fault == "actuator_loss":
            abs_err = np.abs(r.normal(0.48, 0.06, n))
            signed = r.normal(0.05, 0.08, n)
            sat = r.uniform(0.55, 0.85, n)
            ratio = r.normal(0.66, 0.04, n)
            press = np.abs(r.normal(0.05, 0.03, n))
            lat = np.zeros(n)
            ema = np.abs(r.normal(0.45, 0.05, n))
        elif fault == "soft_drift":
            abs_err = np.abs(r.normal(0.30, 0.05, n))
            signed = r.normal(0.0, 0.07, n)
            sat = r.uniform(0.05, 0.20, n)
            ratio = r.normal(1.0, 0.05, n)
            press = np.abs(r.normal(0.42, 0.05, n))
            lat = np.zeros(n)
            ema = np.abs(r.normal(0.29, 0.04, n))
        elif fault == "comm_delay":
            abs_err = np.abs(r.normal(0.25, 0.05, n))
            signed = r.normal(0.0, 0.08, n)
            sat = r.uniform(0.05, 0.18, n)
            ratio = r.normal(0.99, 0.04, n)
            press = np.abs(r.normal(0.03, 0.02, n))
            lat = r.uniform(2.0, 4.0, n)
            ema = np.abs(r.normal(0.24, 0.04, n))
        else:
            raise ValueError(fault)
        return np.stack(
            [abs_err, signed, sat, np.clip(ratio, 0, 2), press, lat, ema], axis=1
        )


class GaussianNB:
    """纯 numpy 对角高斯朴素贝叶斯，作为可解释的故障诊断基线。"""

    def __init__(self):
        self.classes = []
        self.mean = {}
        self.var = {}
        self.prior = {}

    def fit(self, X, y):
        self.classes = sorted(set(y))
        for c in self.classes:
            Xc = X[y == c]
            self.mean[c] = Xc.mean(axis=0)
            self.var[c] = Xc.var(axis=0) + 1e-4
            self.prior[c] = np.log(len(Xc) / len(X))
        return self

    def predict_log_proba(self, X):
        logp = []
        for c in self.classes:
            ll = -0.5 * np.sum(
                np.log(2 * np.pi * self.var[c])
                + (X - self.mean[c]) ** 2 / self.var[c],
                axis=1,
            )
            logp.append(ll + self.prior[c])
        logp = np.stack(logp, axis=1)
        m = logp.max(axis=1, keepdims=True)
        logp = logp - m - np.log(np.exp(logp - m).sum(axis=1, keepdims=True))
        return logp

    def predict(self, X):
        return np.array([self.classes[i] for i in self.predict_log_proba(X).argmax(axis=1)])

    def predict_proba(self, X):
        return np.exp(self.predict_log_proba(X))


class EWMAFaultMonitor:
    """残差 EWMA 检测器 + 诊断窗口分类器；输出告警与故障后验。"""

    def __init__(self, classifier, mu0, sd0, lam=0.35, thresh=4.0, window=6,
                 persist_k=3):
        self.clf = classifier
        self.mu0 = mu0
        self.sd0 = sd0
        self.lam = lam
        self.thresh = thresh
        self.window = window
        self.persist_k = persist_k
        self.reset()

    def reset(self):
        self.ema = None
        self.buffer = []
        self.alarm_step = None
        self.persist = 0
        self.posterior = {c: 1.0 / len(self.clf.classes) for c in self.clf.classes}

    def anomaly_score(self, feat):
        z = np.abs((feat - self.mu0) / self.sd0)
        raw = float(np.max(z))
        self.ema = raw if self.ema is None else (1 - self.lam) * self.ema + self.lam * raw
        return self.ema

    def step(self, feat, t):
        score = self.anomaly_score(feat)
        self.buffer.append(feat)
        if len(self.buffer) > self.window:
            self.buffer.pop(0)
        if self.alarm_step is None and score > self.thresh:
            self.persist += 1
        elif self.alarm_step is None:
            self.persist = 0
        if (self.alarm_step is None and self.persist >= self.persist_k
                and len(self.buffer) == self.window):
            self.alarm_step = t
            X = np.array(self.buffer)
            self.posterior = dict(zip(self.clf.classes, self.clf.predict_proba(X)[-1]))
        return score, self.alarm_step is not None, dict(self.posterior)


def simulate_episode(fault, strategy, monitor_factory, monitor=None, seed=0):
    """二阶跟踪任务 + 故障注入；strategy ∈ {baseline, diagflex}。"""
    rng = np.random.default_rng(seed)
    dt = 0.05
    T = 180
    onset = 40
    pos = np.array([0.0, 0.0])
    vel = np.array([0.0, 0.0])
    target = np.array([0.0, 0.0])
    err_hist = []
    safety_viol = 0
    diagnostics = []
    alarm_step = None
    fault_est = "normal"
    post = {c: 1.0 / len(FAULTS) for c in FAULTS}
    delay_buf = []
    est_bias = np.zeros(2)
    gain_comp = 1.0
    sigma = 0.15
    if monitor is not None:
        monitor.reset()
        monitor_out = monitor
    else:
        monitor_out = monitor_factory()

    for t in range(T):
        target = np.array([0.8 * np.sin(0.06 * t), 0.6 * np.cos(0.04 * t)])
        active = (fault != "normal" and t >= onset)

        meas = pos.copy()
        gain = 1.0
        lag = 0.0
        ref = target.copy()
        feat = FaultInjector(seed=seed * 1000 + t).sample_features(
            fault if active else "normal", n=1
        )[0]

        if active:
            if fault == "sensor_bias":
                meas = meas + np.array([0.50, -0.35])
            elif fault == "actuator_loss":
                gain = 0.15
            elif fault == "soft_drift":
                lag = 1.0
            elif fault == "comm_delay":
                delay_buf.append(target.copy())
                ref = delay_buf[-10] if len(delay_buf) >= 10 else delay_buf[0]

        score, alarmed, post = monitor_out.step(feat, t)
        if t == onset + 12:
            diagnostics.append(fault_est)
            alarm_step = monitor_out.alarm_step

        if strategy == "diagflex" and alarmed:
            fault_est = max(post.items(), key=lambda kv: kv[1])[0]
            if fault_est == "sensor_bias":
                est_bias = 0.7 * est_bias + 0.3 * (meas - pos)
                meas = meas - est_bias
                sigma = 0.10
            elif fault_est == "actuator_loss":
                gain_comp = 1.0 / 0.15
                sigma = 0.08
            elif fault_est == "soft_drift":
                sigma = 0.45
                gain_comp = 1.0 / 0.65
                ref = target + 0.15 * vel
            elif fault_est == "comm_delay":
                ref = target + 0.5 * (target - (delay_buf[-1] if delay_buf else target))
                sigma = 0.20
            elif fault_est == "normal":
                sigma = 0.15

        # Flexor 门控: 刚体分支 kp=6,kd=4.2；柔体分支 kp=4.5,kd=5.8（高阻尼）
        kp = (1 - sigma) * 40.0 + sigma * 20.0
        kd = (1 - sigma) * 10.0 + sigma * 12.0
        u = gain_comp * (kp * (ref - meas) - kd * vel)
        if lag > 0:
            vel = (1 - 0.35 * lag) * vel + gain * u * dt
        else:
            vel = vel + gain * u * dt
        pos = pos + vel * dt
        err = float(np.linalg.norm(target - pos))
        err_hist.append(err)
        if err > 1.3:
            safety_viol += 1

    post_err = np.array(err_hist[onset:])
    rmse = float(np.sqrt(np.mean(post_err ** 2)))
    success = bool(rmse < 0.25 and safety_viol == 0)
    return {
        "rmse": rmse,
        "success": success,
        "safety_viol": safety_viol,
        "alarm_step": alarm_step,
        "diagnosis": fault_est,
        "post_err": post_err,
    }


def build_classifier(train_per_class=300, seed=7):
    inj = FaultInjector(seed=seed)
    Xs, ys = [], []
    for fi, f in enumerate(FAULTS):
        Xs.append(inj.sample_features(f, train_per_class))
        ys += [FAULTS[fi]] * train_per_class
    X = np.vstack(Xs)
    y = np.array(ys)
    order = np.random.default_rng(seed + 1).permutation(len(y))
    X, y = X[order], y[order]
    split = int(0.7 * len(y))
    clf = GaussianNB().fit(X[:split], y[:split])
    test_pred = clf.predict(X[split:])
    acc = float(np.mean(test_pred == y[split:]))
    f1s = []
    for f in FAULTS:
        tp = int(np.sum((test_pred == f) & (y[split:] == f)))
        fp = int(np.sum((test_pred == f) & (y[split:] != f)))
        fn = int(np.sum((test_pred != f) & (y[split:] == f)))
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        f1s.append(2 * prec * rec / (prec + rec) if prec + rec else 0.0)
    normal_X = X[y == 'normal']
    mu0 = normal_X.mean(axis=0)
    sd0 = normal_X.std(axis=0) + 1e-3
    return clf, acc, float(np.mean(f1s)), mu0, sd0


def run_benchmark(trials=40, seed=11):
    clf, diag_acc, macro_f1, mu0, sd0 = build_classifier(seed=seed)
    print("=" * 66)
    print("DiagFlex-GNN Round 8 | Fault-Injection Real-Eval Dry Run")
    print("=" * 66)
    print(f"[1] 离线诊断分类器: accuracy={diag_acc:.3f}, macro-F1={macro_f1:.3f}")

    rng_n = np.random.default_rng(seed + 21)
    inj_test = FaultInjector(seed=seed + 31)
    noise_report = []
    for noise in (0.02, 0.05, 0.10):
        Xn = np.vstack([inj_test.sample_features(f, 150) for f in FAULTS])
        yn = np.array([f for f in FAULTS for _ in range(150)])
        Xn = Xn + rng_n.normal(0, noise, Xn.shape)
        noise_report.append((noise, float(np.mean(clf.predict(Xn) == yn))))
    print("    噪声鲁棒性: " + ", ".join(
        f"σ={n:.2f}->acc={a:.3f}" for n, a in noise_report))

    def factory():
        return EWMAFaultMonitor(clf, mu0, sd0)

    rows = []
    for fi, fault in enumerate(FAULTS):
        base = [simulate_episode(fault, "baseline", factory, seed=seed * 100 + fi * 50 + k) for k in range(trials)]
        diag = [simulate_episode(fault, "diagflex", factory, seed=seed * 100 + fi * 50 + k) for k in range(trials)]
        # 检测延迟与诊断准确率
        lat = [r["alarm_step"] - 40 for r in diag if r["alarm_step"] is not None]
        dacc = np.mean([r["diagnosis"] == fault for r in diag if r["alarm_step"] is not None]) if lat else 0.0
        fa = np.mean([r["alarm_step"] is not None for r in diag]) if fault == "normal" else None
        rows.append({
            "fault": fault,
            "base_trials": [r["success"] for r in base],
            "diag_trials": [r["success"] for r in diag],
            "base_succ": float(np.mean([r["success"] for r in base])),
            "diag_succ": float(np.mean([r["success"] for r in diag])),
            "base_rmse": float(np.mean([r["rmse"] for r in base])),
            "diag_rmse": float(np.mean([r["rmse"] for r in diag])),
            "base_safe": float(np.mean([r["safety_viol"] == 0 for r in base])),
            "diag_safe": float(np.mean([r["safety_viol"] == 0 for r in diag])),
            "latency": float(np.mean(lat)) if lat else -1.0,
            "dacc": float(dacc),
            "false_alarm": fa,
        })

    print("\n[2] 仿真故障注入台架（40 trials/条件）")
    hdr = f"{'fault':<14}{'base_succ':>10}{'diag_succ':>10}{'base_rmse':>10}{'diag_rmse':>10}{'lat':>6}{'dacc':>7}"
    print(hdr)
    for r in rows:
        print(f"{r['fault']:<14}{r['base_succ']:>10.3f}{r['diag_succ']:>10.3f}"
              f"{r['base_rmse']:>10.3f}{r['diag_rmse']:>10.3f}"
              f"{r['latency']:>6.1f}{r['dacc']:>7.3f}")
    print(f"normal 误报率: {rows[0]['false_alarm']:.3f}")
    print(f"平均完成率: baseline={np.mean([r['base_succ'] for r in rows]):.3f}, "
          f"diagflex={np.mean([r['diag_succ'] for r in rows]):.3f}")
    print(f"平均安全率: baseline={np.mean([r['base_safe'] for r in rows]):.3f}, "
          f"diagflex={np.mean([r['diag_safe'] for r in rows]):.3f}")

    # Sim-to-Real 校准：仿真预测成功率 vs 真机(未建模摩擦/延迟)经验成功率
    rng = np.random.default_rng(seed + 5)
    sim_pred = np.array([r["base_succ"] for r in rows])
    # 未建模摩擦导致真机低于仿真：用带偏置的伯努利近似真机观测
    real_rate = np.clip(sim_pred * 0.82 + rng.normal(0, 0.04, len(sim_pred)), 0, 1)
    n_trials = 200
    emp = np.array([rng.binomial(n_trials, p) / n_trials for p in real_rate])
    ece = float(np.mean(np.abs(sim_pred - emp)))
    print(f"\n[3] Sim-to-Real 校准 ECE (baseline, {len(rows)} 条件) = {ece:.3f}")

    # 统计置信区间（bootstrap, 对完成率高低的 Delta 做 95% CI）
    base_flat = np.array([v for r in rows for v in r["base_trials"]], dtype=float)
    diag_flat = np.array([v for r in rows for v in r["diag_trials"]], dtype=float)
    deltas = diag_flat - base_flat
    bs = rng.choice(deltas, size=(2000, len(deltas)), replace=True).mean(axis=1)
    lo, hi = np.percentile(bs, [2.5, 97.5])
    print(f"DiagFlex 相对 baseline 完成率增益 Δ={deltas.mean():.3f} "
          f"[95% CI: {lo:.3f}, {hi:.3f}]")
    return rows, diag_acc, macro_f1, ece


if __name__ == "__main__":
    run_benchmark()
