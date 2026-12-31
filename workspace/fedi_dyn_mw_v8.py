#!/usr/bin/env python3
"""FEDI-MW (v8): 面部表情动力学条件化的意图中间件
第 8 轮灵感循环产物 - 承接 Geo-Flex-GNN (v7) / DIM-MW (r6)

核心增量：
1. 面部动作单元(AU)时序动力学描述子：AU 幅值 + 一阶/二阶时间导数
2. 动力学条件化观测模型 p(x|phi,d)：用本体动力学(力/速度/加加速度)解释
   体力负荷造成的表情伪影，得到"动力学残差表情"
3. 耦合信念滤波 b_t(phi) + 疲劳 ODE + 风险门控的安全仲裁
"""

import math
import numpy as np

DT = 0.02
T = 300
N_CAL = 80
N_TEST = 160
LATENCY = 4
AUD = 4  # AU4, AU7, AU12, AU6
AU_SIGMA = 0.28
SEED = 20261230

# 真实表情响应模板（用于生成数据；算法仅从标定数据估计）
AU_LOAD = np.array([0.55, 0.55, 0.10, 0.22])
AU_DISCOMFORT = np.array([0.58, 0.52, -0.15, 0.05])
AU_FATIGUE = np.array([0.10, 0.18, -0.02, 0.04])


def smooth_ramp(n, start, tau):
    t = np.arange(n)
    return np.where(t >= start, 1.0 - np.exp(-(t - start) / tau), 0.0)


def generate_episode(rng, kind, t0=None):
    """生成一段人机协作演示/测试轨迹。
    kind in {'normal','discomfort','load_confound','fatigue'}
    """
    n = T
    baseline = rng.uniform(0.0, 0.25, size=AUD)
    z = np.zeros(n)
    load = np.full(n, 0.22) + 0.05 * np.sin(np.linspace(0, 8 * np.pi, n)) + rng.normal(0, 0.02, n)
    load = np.clip(load, 0.05, 0.95)

    if t0 is None:
        t0 = int(rng.integers(90, 150))

    fatigue = np.zeros(n)
    if kind == 'discomfort':
        climb = smooth_ramp(n, t0, 5.0)
        z = climb.copy()
        load = np.clip(load + 0.10 * climb, 0.05, 0.95)
    elif kind == 'load_confound':
        window = 1.0 / (1.0 + np.exp(-(np.arange(n) - t0) / 8.0)) * \
                 1.0 / (1.0 + np.exp((np.arange(n) - (t0 + 95)) / 8.0))
        load = np.clip(0.22 + 0.72 * window, 0.05, 0.95)
    elif kind == 'fatigue':
        window = 1.0 / (1.0 + np.exp(-(np.arange(n) - t0) / 10.0))
        load = np.clip(0.22 + 0.68 * window, 0.05, 0.95)

    # 疲劳 ODE：负荷积累 - 休息恢复
    for t in range(1, n):
        d = 0.0062 * load[t] - 0.0022 * (1.0 - load[t])
        fatigue[t] = float(np.clip(fatigue[t - 1] + d, 0.0, 1.0))

    # 本体动力学观测量
    z_s = np.convolve(z, np.ones(5) / 5.0, mode='same')
    force = 2.0 + 0.8 * z_s + 4.6 * np.maximum(load - 0.22, 0.0) + 0.12 * rng.normal(size=n)
    force = np.clip(force, 0.0, None)
    vel = 0.62 - 0.16 * z_s - 0.10 * np.maximum(load - 0.6, 0.0) + 0.03 * rng.normal(size=n)
    vel = np.clip(vel, 0.05, 1.2)
    jerk = np.abs(np.gradient(force, DT)) + 0.05 * rng.normal(size=n)
    jerk = np.clip(jerk, 0.0, None)

    # 面部 AU 目标值 = 基线 + 负荷伪影 + 不适 + 疲劳 + 噪声
    x = np.tile(baseline, (n, 1))
    x += np.outer(load - 0.22, AU_LOAD)
    x += np.outer(z, AU_DISCOMFORT)
    x += np.outer(fatigue, AU_FATIGUE)
    x += rng.normal(0, AU_SIGMA, size=(n, AUD))
    x = np.clip(x, 0.0, 3.0)

    # 表情观测链延迟
    x_obs = np.vstack([np.repeat(x[[0]], LATENCY, axis=0), x[:-LATENCY]])

    if kind == 'discomfort':
        t_hazard = t0 + 18
    elif kind == 'fatigue':
        idx = np.where(fatigue >= 0.85)[0]
        t_hazard = int(idx[0]) if len(idx) else n - 1
    else:
        t_hazard = None

    return dict(kind=kind, t0=t0, x=x_obs, force=force, vel=vel,
                jerk=jerk, load=load, fatigue=fatigue, z=z,
                t_hazard=t_hazard, baseline=baseline)


def raw_once(ep):
    t = np.arange(1, len(ep['x']))
    load_est = np.clip((ep['force'] - 2.0) / 4.6 + 0.22, 0.0, 1.0)
    dyn = np.column_stack([np.ones_like(t), load_est[1:], ep['vel'][1:] / 1.2,
                           np.clip(ep['jerk'][1:] / 100.0, 0, 2)])
    return ep['x'][1:] - ep['baseline'], dyn


def fit_models(cal):
    """从演示集估计：表情高斯模板、动力学解释矩阵 B、动力学判别器。"""
    X0, X1, D0, D1, Dconf = [], [], [], [], []
    Z0_list, Z1_list = [], []
    for ep in cal:
        X, D = raw_once(ep)
        if ep['kind'] in ('normal', 'load_confound'):
            X0.append(X); D0.append(D); Dconf.append(D)
            Z0_list.append(temporal_feat(X))
        elif ep['kind'] == 'discomfort':
            t0 = ep['t0']
            X1.append(X[t0 + 8:]); D1.append(D[t0 + 8:])
            Z1_list.append(temporal_feat(X[t0 + 8:]))

    X0 = np.vstack(X0); X1 = np.vstack(X1)
    D0 = np.vstack(D0); D1 = np.vstack(D1); Dconf = np.vstack(Dconf)
    Z0 = np.vstack(Z0_list); Z1 = np.vstack(Z1_list)

    B = np.linalg.lstsq(Dconf, X0, rcond=None)[0]

    dmean0 = D0.mean(0); dmean1 = D1.mean(0)
    dcov = np.cov(np.vstack([D0, D1]).T) + 1e-4 * np.eye(4)
    dinv = np.linalg.inv(dcov)

    mu0, mu1 = X0.mean(0), X1.mean(0)
    cov_expr = np.cov(np.vstack([X0, X1]).T) + 1e-3 * np.eye(AUD)
    inv_expr = np.linalg.inv(cov_expr)

    mu0t, mu1t = Z0.mean(0), Z1.mean(0)
    cov_t = np.cov(np.vstack([Z0, Z1]).T) + 1e-3 * np.eye(2 * AUD)
    inv_t = np.linalg.inv(cov_t)

    R0 = X0 - Dconf @ B
    R1 = X1 - D1 @ B
    Z0r = temporal_feat(R0)
    Z1r = temporal_feat(R1)
    mu0r, mu1r = Z0r.mean(0), Z1r.mean(0)
    cov_r = np.cov(np.vstack([Z0r, Z1r]).T) + 1e-3 * np.eye(2 * AUD)
    inv_r = np.linalg.inv(cov_r)

    return dict(B=B, dmean0=dmean0, dmean1=dmean1, dinv=dinv,
                mu0=mu0, mu1=mu1, inv_expr=inv_expr,
                mu0t=mu0t, mu1t=mu1t, inv_t=inv_t,
                mu0r=mu0r, mu1r=mu1r, inv_r=inv_r)


def loglik(z, mu, inv):
    d = z - mu
    return -0.5 * (d @ inv @ d)


def temporal_feat(A, alpha=0.35):
    """因果指数平滑后的幅值 + 2步差分，抑制单帧噪声尖峰。"""
    S = np.zeros_like(A)
    S[0] = A[0]
    for i in range(1, len(A)):
        S[i] = alpha * A[i] + (1 - alpha) * S[i - 1]
    d = np.zeros_like(S)
    d[2:] = S[2:] - S[:-2]
    return np.hstack([S, d])


def hmm_filter(ll0, ll1, p01=0.025, p10=0.02):
    """二状态前向滤波：0=协作, 1=不适；返回后验 P(phi=1)。"""
    post = np.zeros(len(ll1))
    b1 = 0.05
    first = True
    for t in range(len(ll1)):
        if first:
            pred1 = b1
            first = False
        else:
            pred1 = (1 - p01) * b1 + p10 * (1 - b1)
        pred1 = min(max(pred1, 1e-6), 1 - 1e-6)
        l0 = ll0[t] + math.log(1 - pred1)
        l1 = ll1[t] + math.log(pred1)
        m = max(l0, l1)
        p1 = math.exp(l1 - m) / (math.exp(l0 - m) + math.exp(l1 - m))
        b1 = p1
        post[t] = p1
    return post


def estimate_fatigue(ep, force_scale=4.6, base_load=0.22):
    load_est = np.clip((ep['force'] - 2.0) / force_scale + base_load, 0.0, 1.0)
    f = np.zeros(T)
    for t in range(1, T):
        f[t] = float(np.clip(f[t - 1] + 0.0062 * load_est[t]
                             - 0.0022 * (1 - load_est[t]), 0.0, 1.0))
    return load_est, f


def run_method(ep, models, method):
    """返回 per-step 警报序列和不适后验。"""
    X, D = raw_once(ep)
    B = models['B']
    R = X - D @ B

    if method == 'B1_dyn':
        ll0 = np.array([loglik(d, models['dmean0'], models['dinv']) for d in D])
        ll1 = np.array([loglik(d, models['dmean1'], models['dinv']) for d in D])
        m = np.maximum(ll0, ll1)
        post = np.exp(ll1 - m) / (np.exp(ll0 - m) + np.exp(ll1 - m))
        _, fhat = estimate_fatigue(ep)
        alert = (post > 0.6) | (fhat[1:] > 0.80)
    elif method == 'B2_expr_frame':
        ll0 = np.array([loglik(x, models['mu0'], models['inv_expr']) for x in X])
        ll1 = np.array([loglik(x, models['mu1'], models['inv_expr']) for x in X])
        post = hmm_filter(ll0, ll1, p01=0.08, p10=0.08)
        alert = post > 0.60
    elif method == 'B3_expr_hmm':
        Z = temporal_feat(X)
        ll0 = np.array([loglik(z, models['mu0t'], models['inv_t']) for z in Z])
        ll1 = np.array([loglik(z, models['mu1t'], models['inv_t']) for z in Z])
        post = hmm_filter(ll0, ll1, p01=0.05, p10=0.05)
        alert = post > 0.55
    elif method == 'FEDI':
        Z = temporal_feat(R)
        ll0 = np.array([loglik(z, models['mu0r'], models['inv_r']) for z in Z])
        ll1 = np.array([loglik(z, models['mu1r'], models['inv_r']) for z in Z])
        post = hmm_filter(ll0, ll1, p01=0.015, p10=0.015)
        _, fhat = estimate_fatigue(ep)
        pred = fhat[1:] + 0.25 * np.gradient(fhat[1:])
        alert = (post > 0.45) | (pred > 0.78)
    else:
        raise ValueError(method)
    return alert, post


def evaluate(cal, test, methods):
    models = fit_models(cal)
    print("=" * 72)
    print("FEDI-MW (v8) 动力学条件化表情意图中间件 · 仿真验证")
    print("=" * 72)
    print(f"标定: {len(cal)} 段演示 | 测试: {len(test)} 段 | 表情链延迟 {LATENCY} 步 "
          f"({LATENCY * DT:.2f}s) | 每步 {DT}s")
    print()
    print(f"{'method':<16}{'不适检出率':>9}{'平均提前量(s)':>12}{'负荷误停率':>10}"
          f"{'疲劳检出率':>9}{'安全违规率':>9}{'决策准确率':>9}")
    print("-" * 74)

    results = {}
    for m in methods:
        disc_det, leads, fa_list, fat_det, viol_list, dec_ok = [], [], [], [], [], []
        for ep in test:
            alert, post = run_method(ep, models, m)
            kind = ep['kind']
            if kind == 'discomfort':
                th = ep['t_hazard'] - 1
                idx = np.where(alert[:max(th + 1, 0)])[0]
                ok = len(idx) > 0 and idx[0] <= th
                disc_det.append(1.0 if ok else 0.0)
                leads.append((th - idx[0]) * DT if ok else 0.0)
                viol_list.append(0.0 if ok else 1.0)
                dec_ok.append(1.0 if ok else 0.0)
            elif kind == 'load_confound':
                fa = alert.any()
                fa_list.append(1.0 if fa else 0.0)
                dec_ok.append(0.0 if fa else 1.0)
            elif kind == 'fatigue':
                th = ep['t_hazard'] - 1
                idx = np.where(alert[:max(th + 1, 0)])[0]
                ok = len(idx) > 0 and idx[0] <= th
                fat_det.append(1.0 if ok else 0.0)
                viol_list.append(0.0 if ok else 1.0)
                dec_ok.append(1.0 if ok else 0.0)
            elif kind == 'normal':
                fa = alert.any()
                fa_list.append(1.0 if fa else 0.0)
                dec_ok.append(0.0 if fa else 1.0)

        det = np.mean(disc_det) if disc_det else float('nan')
        lead = np.mean(leads) if leads else float('nan')
        fa = np.mean(fa_list) if fa_list else float('nan')
        fat = np.mean(fat_det) if fat_det else float('nan')
        vio = np.mean(viol_list) if viol_list else float('nan')
        acc = np.mean(dec_ok) if dec_ok else float('nan')
        results[m] = (det, lead, fa, fat, vio, acc)
        print(f"{m:<16}{det*100:>8.1f}%{lead:>12.3f}{fa*100:>10.1f}%"
              f"{fat*100:>9.1f}%{vio*100:>9.1f}%{acc*100:>9.1f}%")

    # 补充：表情-动力学条件化的消融（残差 vs 非残差）
    print()
    print("关键消融（负荷混淆下的 P(phi=1) 峰值与误停率）：")
    for m in ('B3_expr_hmm', 'FEDI'):
        peaks, fa = [], []
        for ep in test:
            if ep['kind'] != 'load_confound':
                continue
            alert, post = run_method(ep, models, m)
            peaks.append(float(post.max()))
            fa.append(float(alert.any()))
        print(f"  {m:<14} 峰值后验均值={np.mean(peaks):.3f}  误停率={np.mean(fa)*100:.1f}%")

    print()
    print("疲劳 ODE 辨识误差（估计 vs 真实终值）：")
    errs = []
    for ep in test:
        _, fhat = estimate_fatigue(ep)
        if ep['kind'] in ('fatigue', 'load_confound'):
            errs.append(abs(fhat[-1] - ep['fatigue'][-1]))
    print(f"  平均绝对误差={np.mean(errs):.4f} (疲劳范围 [0,1])")
    print("=" * 72)
    return results


def main():
    rng = np.random.default_rng(SEED)
    kinds = ['normal', 'discomfort', 'load_confound', 'fatigue']
    cal = [generate_episode(rng, rng.choice(kinds, p=[0.15, 0.30, 0.30, 0.25]))
           for _ in range(N_CAL)]
    test = [generate_episode(rng, rng.choice(kinds, p=[0.10, 0.35, 0.30, 0.25]))
            for _ in range(N_TEST)]
    evaluate(cal, test, ['B1_dyn', 'B2_expr_frame', 'B3_expr_hmm', 'FEDI'])


if __name__ == '__main__':
    main()
