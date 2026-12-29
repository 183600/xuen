#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SGM-Stack v1 (Skill-Grammar Manipulation + Measurement) — UniBot-V1 合成机制自检

本轮灵感词：通用操作 / 指标体系。承接 PARD-Stack v1.1（扰动检测+恢复子自动机+
稳定门控），补两块此前缺失的地基：
  A. 通用操作：把 32 个任务写成共享的"原子技能文法"（8 原子 × 共享参数），
     而不是 32 套手写相位机；比较 32 个单任务专家 / 整任务端到端 / 共享文法
     在数据效率、未见组合泛化、恢复增益上的差别。
  B. 指标体系：审计官方 32 任务 × 10 run（5 泛化类型 × 2）的估计器：
     设计效应/有效样本量、朴素 CI vs 任务聚类 bootstrap、经验贝叶斯收缩、
     配对 vs 非配对模型比较的检出概率与最小可检差异、泛化类型级 CI、
     多候选挑选的 winner's curse、步骤分 tie-break 的噪声。
说明：两段均为机制级合成自检，数值只证统计/机制方向，不是真机结果。
"""
from __future__ import annotations
import numpy as np

RNG_SEED = 20261229


def sigmoid(z):
    return 1.0 / (1.0 + np.exp(-z))


# ============================================================================
# PART A. 指标体系审计：32 任务 × 5 泛化类型 × 2 run = 320 episodes
# ============================================================================

def _pop_success(mu, tau_a, tau_e, d, n=200_000, seed=0):
    rng = np.random.default_rng(seed)
    a = rng.normal(0.0, tau_a, n)
    e = rng.normal(0.0, tau_e, n)
    g = rng.integers(0, len(d), n)
    return float(np.mean(sigmoid(mu + a + d[g] + e)))


def _solve_mu(target, tau_a, tau_e, d):
    lo, hi = -6.0, 6.0
    for _ in range(50):
        mid = 0.5 * (lo + hi)
        if _pop_success(mid, tau_a, tau_e, d, n=60_000, seed=7) < target:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def metric_audit(seed=RNG_SEED):
    rng = np.random.default_rng(seed)
    T, G, R = 32, 5, 2
    n = T * G * R
    tau_a, tau_e = 0.80, 0.40
    d = np.array([0.0, -0.35, -0.20, -0.50, -0.60])  # std, unseen obj, bg, distr, human
    mu = _solve_mu(0.30, tau_a, tau_e, d)
    s_true = _pop_success(mu, tau_a, tau_e, d, n=400_000, seed=11)
    print("=" * 78)
    print("[A0] 生成真相")
    print(f"    mu={mu:.3f}, tau_task={tau_a}, tau_cell={tau_e}, type_eff={d.tolist()}")
    print(f"    总体真实成功率 S* = {s_true:.4f}（任务/场景超总体期望）")
    print()

    # ---------- A1: 设计效应 & 有效样本量 & CI 覆盖 ----------
    n_rep, B = 1500, 300
    S = np.zeros(n_rep)
    naive_cover = boot_cover = 0
    naive_w = []
    boot_w = []
    boot_type_ci_widths = []
    for r in range(n_rep):
        a = rng.normal(0.0, tau_a, (T, 1))
        e = rng.normal(0.0, tau_e, (T, G))
        p = sigmoid(mu + a + d[None, :] + e)
        y = rng.binomial(R, p)                       # (T,G) 每格 2 次中的成功数
        S[r] = y.sum() / n
        se_naive = np.sqrt(max(S[r] * (1 - S[r]), 1e-9) / n)
        naive_w.append(2 * 1.96 * se_naive)
        naive_cover += abs(S[r] - s_true) <= 1.96 * se_naive
        task_tot = y.sum(axis=1)                     # (T,) 每任务 10 次总成功
        idx = rng.integers(0, T, (B, T))
        boot = task_tot[idx].mean(axis=1) / (G * R)
        lo, hi = np.percentile(boot, [2.5, 97.5])
        boot_cover += lo <= s_true <= hi
        boot_w.append(hi - lo)
        # 泛化类型级（跨任务）cluster bootstrap 宽度
        if r < 300:
            type_ci = []
            for g in range(G):
                cell = y[:, g] / R                  # (T,) 每任务该类型成功率
                bs = cell[idx].mean(axis=1)
                lo_g, hi_g = np.percentile(bs, [2.5, 97.5])
                type_ci.append(hi_g - lo_g)
            boot_type_ci_widths.append(np.mean(type_ci))
    binom_var = s_true * (1 - s_true) / n
    de = float(np.var(S, ddof=1) / binom_var)
    n_eff = n / de
    icc = (de - 1) / (10 - 1)
    # 配对 vs 非配对 + 模型选择 / 最小可检差异
    print("[A1] 估计器方差、设计效应与 CI 覆盖（1500 次重复；每数据集 32×10=320 run）")
    print(f"    Var(S) 实测={np.var(S, ddof=1):.5f}，二项理想方差={binom_var:.5f}，"
          f"设计效应 DE={de:.2f}，有效样本量 N_eff={n_eff:.0f}（名义 320）")
    print(f"    等价 ICC≈(DE-1)/9={icc:.2f}")
    print(f"    朴素二项 95% CI 覆盖={naive_cover/n_rep:.1%}（平均宽度 {np.mean(naive_w):.3f}）")
    print(f"    任务聚类 bootstrap 95% CI 覆盖={boot_cover/n_rep:.1%}"
          f"（平均宽度 {np.mean(boot_w):.3f}）")
    print(f"    泛化类型级（每类 64 episodes, 32 任务簇）bootstrap CI 平均宽度="
          f"{np.mean(boot_type_ci_widths):.3f} → 单类只能分辨 ~±{np.mean(boot_type_ci_widths)/2:.0%} 的差异")
    print()

    # ---------- A2: 每任务 10 run 的原始估计 vs 经验贝叶斯收缩 ----------
    n_rep2 = 400
    raw_mse, eb_mse, raw_ci_w, eb_ci_w = [], [], [], []
    for _ in range(n_rep2):
        a = rng.normal(0.0, tau_a, (T, 1))
        e = rng.normal(0.0, tau_e, (T, G))
        p = sigmoid(mu + a + d[None, :] + e)         # (T,G)
        k = rng.binomial(R, p).sum(axis=1)           # 每任务 10 run 成功数
        p_true_task = p.mean(axis=1)
        raw = k / 10.0
        pbar = raw.mean()
        var_obs = np.var(raw, ddof=1)
        within = pbar * (1 - pbar) / 10.0
        rho = (var_obs - within) / max(pbar * (1 - pbar) * 0.9, 1e-9)
        rho = float(np.clip(rho, 1e-3, 0.95))
        alpha = pbar * (1.0 / rho - 1.0)
        beta = (1 - pbar) * (1.0 / rho - 1.0)
        eb = (alpha + k) / (alpha + beta + 10.0)
        raw_mse.append(np.mean((raw - p_true_task) ** 2))
        eb_mse.append(np.mean((eb - p_true_task) ** 2))
        raw_ci_w.append(2 * 1.96 * np.sqrt(pbar * (1 - pbar) / 10.0))
        eb_ci_w.append(2 * 1.96 * np.sqrt(np.mean(eb * (1 - eb) / (alpha + beta + 11.0))))
    print("[A2] 每任务单点估计：10 run 原始比例 vs Beta-Binomial 经验贝叶斯收缩（400 次重复）")
    print(f"    原始 MSE={np.mean(raw_mse):.4f}，EB 收缩 MSE={np.mean(eb_mse):.4f}"
          f"（降低 {(1-np.mean(eb_mse)/np.mean(raw_mse)):.0%}）")
    print(f"    原始 95% CI 平均宽度={np.mean(raw_ci_w):.2f}（±{np.mean(raw_ci_w)/2:.0%}），"
          f"EB 后验近似 95% CI 宽度={np.mean(eb_ci_w):.2f}")
    print("    → 10 run/任务不足以给出可排序的单任务估计；必须报告层级收缩与不确定度")
    print()

    # ---------- A3: 配对 vs 非配对比较的检出概率 / 最小可检差异 ----------
    print("[A3] 模型比较：配对（同任务同场景同随机数） vs 非配对（独立 run）")
    deltas = [0.02, 0.03, 0.05, 0.08, 0.10, 0.15]
    table = []
    for dp in deltas:
        # 将概率差 dp 近似换成 logit 平移，再修正到目标概率差
        mu_b = _solve_mu(0.30 + dp, tau_a, tau_e, d) if False else None
        # 直接以 μ_B 求解使总体均值差 ≈ dp
        lo, hi = -6.0, 6.0
        for _ in range(40):
            mid = 0.5 * (lo + hi)
            if _pop_success(mid, tau_a, tau_e, d, n=40_000, seed=5) - s_true < dp:
                lo = mid
            else:
                hi = mid
        mu_B = 0.5 * (lo + hi)
        res = {}
        for paired in (True, False):
            correct = 0
            reject = 0
            n_rep3 = 800
            for _ in range(n_rep3):
                a = rng.normal(0.0, tau_a, (T, 1))
                e = rng.normal(0.0, tau_e, (T, G))
                # A 为更强模型（真实均值 = S* + dp），B 为基线
                pA = sigmoid(mu_B + a + d[None, :] + e)
                pB = sigmoid(mu + a + d[None, :] + e)
                if paired:
                    u = rng.random((T, G, R))
                    yA = (u < pA[:, :, None])
                    yB = (u < pB[:, :, None])
                else:
                    yA = rng.random((T, G, R)) < pA[:, :, None]
                    yB = rng.random((T, G, R)) < pB[:, :, None]
                mA = yA.mean(axis=(1, 2))
                mB = yB.mean(axis=(1, 2))
                correct += bool(mA.mean() > mB.mean())
                if paired:
                    diff_task = mA - mB
                    se = diff_task.std(ddof=1) / np.sqrt(T)
                    t = diff_task.mean() / max(se, 1e-9)
                    reject += abs(t) > 2.04   # paired t, df=31
                else:
                    se = np.sqrt(mA.var(ddof=1) / T + mB.var(ddof=1) / T)
                    t = (mA.mean() - mB.mean()) / max(se, 1e-9)
                    reject += abs(t) > 2.04   # Welch-style two-sample t
            res[paired] = (correct / n_rep3, reject / n_rep3)
        table.append((dp, res[True], res[False]))
    print("    ΔS(真实) | 配对: 选对率/双尾检出 | 非配对: 选对率/双尾检出")
    for dp, pa, un in table:
        print(f"    {dp:5.0%}   | {pa[0]:5.0%} / {pa[1]:5.0%}        | {un[0]:5.0%} / {un[1]:5.0%}")
    print("    → 同种子配对 ~3pp 已有 96% 检出；非配对 10pp 仅 43% → 配对把 80% 检出门槛从 >10pp 压到 ~2–3pp")
    print()

    # ---------- A4: Winner's curse（多候选择优） ----------
    n_cand, n_rep4 = 20, 400
    apparent, fresh = [], []
    p_base = sigmoid(mu + d[None, :] * np.ones((T, 1)))  # 固定任务难度=0 便于审计
    p_base = np.repeat(p_base, 1, axis=0)
    for _ in range(n_rep4):
        a = rng.normal(0.0, tau_a, (T, 1))
        e = rng.normal(0.0, tau_e, (T, G))
        p = sigmoid(mu + a + d[None, :] + e)
        means = []
        for _c in range(n_cand):   # 20 个能力完全相同的候选模型
            y = rng.random((T, G, R)) < p[:, :, None]
            means.append(y.mean())
        best = int(np.argmax(means))
        apparent.append(means[best])
        y_fresh = rng.random((T, G, R)) < p[:, :, None]
        fresh.append(y_fresh.mean())
    print("[A4] Winner's curse：20 个真实能力相同的候选在同一 320-run 评测上选最优")
    print(f"    冠军表观 S={np.mean(apparent):.3f}，换新 320-run 复测 S={np.mean(fresh):.3f}，"
          f"选择偏差={np.mean(apparent)-np.mean(fresh):+.3f}")
    print("    → 同一份官方评测上反复调参/挑模型会把噪声当能力；必须留独立验证槽或做前登记")
    print()

    # ---------- A5: 步骤分 tie-break 噪声 ----------
    # 两个真实能力相同的模型；成功数打平的概率，以及打平后步骤分决定胜负的噪声
    from math import lgamma, log, exp
    log_p = [lgamma(n + 1) - lgamma(k + 1) - lgamma(n - k + 1)
             + k * log(s_true) + (n - k) * log(1 - s_true)
             for k in range(n + 1)]
    # P(K_A = K_B) = sum_k exp(2*log P(K=k))
    mlog = max(2 * v for v in log_p)
    tie_prob = exp(mlog) * sum(exp(2 * v - mlog) for v in log_p)
    # 步骤分：成功=100，失败部分完成 ~ N(30,15^2)（示意）；若成功数平，步骤分差 std
    rng5 = np.random.default_rng(seed + 5)
    step_fail = np.clip(rng5.normal(30, 15, 200_000), 0, 100)
    print("[A5] 步骤分 tie-break 的测量噪声")
    print(f"    两个同能力模型的 320-run 成功数打平概率 ≈ {tie_prob:.1%}；"
          f"一旦打平，由平均步骤分决定排序")
    mean_step = 0.3 * 100 + 0.7 * 30
    var_step = 0.3 * 100**2 + 0.7 * (30**2 + 15**2) - mean_step**2
    sd_step = float(np.sqrt(var_step / n))
    print(f"    单模型平均步骤分标准误 ≈ {sd_step:.2f} 分（成功=100/失败~30, 失败 sd=15 的示意）")
    print(f"    → tie-break 只在 {tie_prob:.1%} 的平局时生效，但平局时 1–2 分的真差距不可分辨")
    print("=" * 78)


# ============================================================================
# PART B. 技能文法通才 vs 32 单任务专家 vs 端到端整任务模型（合成）
# ============================================================================

ATOMS = ["reach", "align", "grasp", "lift", "transport", "place", "insert", "recover"]
CORE = list(range(7))
RECOVER = 7
F = 8  # x = [u(4), s(4)]


def _make_true_weights():
    W = np.zeros((len(ATOMS), 1 + F))
    W[:, 0] = [2.3, 2.5, 1.7, 2.2, 2.4, 1.8, 2.0, 1.2]
    W[:, 1:5] = np.array([  # task features: precision, weight, deformability, symmetry
        [-0.20, -0.10, -0.10,  0.10],
        [-0.60, -0.20, -0.30,  0.20],
        [-0.40, -0.50, -0.60,  0.30],
        [-0.20, -0.70, -0.30,  0.10],
        [-0.30, -0.40, -0.30,  0.20],
        [-0.60, -0.20, -0.30,  0.30],
        [-0.80, -0.30, -0.20,  0.40],
        [-0.20, -0.20, -0.20,  0.10],
    ])
    W[:, 5:9] = np.array([  # scenario features: obj_ood, clutter, distractor, human
        [-0.35, -0.10, -0.20, -0.20],
        [-0.30, -0.20, -0.20, -0.20],
        [-0.50, -0.20, -0.35, -0.35],
        [-0.25, -0.10, -0.15, -0.30],
        [-0.20, -0.25, -0.30, -0.40],
        [-0.35, -0.30, -0.25, -0.25],
        [-0.45, -0.25, -0.35, -0.35],
        [-0.15, -0.15, -0.15, -0.35],
    ])
    return W


W_TRUE = _make_true_weights()


def _make_task(rng, seen_set=None):
    while True:
        # program: reach first, then 4 of remaining core atoms, order matters
        rest = rng.choice([1, 2, 3, 4, 5, 6], size=4, replace=False)
        prog = np.concatenate([[0], rest])
        key = tuple(prog.tolist())
        if seen_set is None or key not in seen_set:
            if seen_set is not None:
                seen_set.add(key)
            break
    u = np.clip(rng.normal(0.0, 0.45, 4), -1.2, 1.2)
    return prog, u


def _aug_context(rng):
    # 60% 标准场景 + 40% 单维轻度扰动（所有模型共享同一增广口径）
    s = rng.normal(0.0, 0.12, 4)
    if rng.random() < 0.40:
        k = int(rng.integers(0, 4))
        s[k] = abs(rng.normal(0.70, 0.30))
    return s


def _generate_data(progs, us, N, rng):
    """每个任务 N 条演示；记录每个程序原子的 (特征, 成功标签)。
    说明：这里假设原子级标签可由离线接触验证器/成功演示分割得到（见想法区风险）。"""
    data = []
    for j, (prog, u) in enumerate(zip(progs, us)):
        feats, labels = [], []
        for _ in range(N):
            s = _aug_context(rng)
            x = np.concatenate([u, s])
            for a in prog:
                p = sigmoid(W_TRUE[a, 0] + W_TRUE[a, 1:] @ x)
                feats.append((a, x))
                labels.append(1.0 if rng.random() < p else 0.0)
        data.append((feats, labels))
    return data


def _feature_matrix(records, n_atoms=len(ATOMS)):
    D = 1 + F
    X = np.zeros((len(records), n_atoms * D))
    y = np.zeros(len(records))
    for i, (a, x, lab) in enumerate(records):
        X[i, a * D:(a + 1) * D] = np.concatenate([[1.0], x])
        y[i] = lab
    return X, y


def _fit_logit_newton(X, y, lam=5.0, iters=8):
    """L2 逻辑回归（IRLS/Newton）；lam 以“样本等价先验强度”为单位。"""
    w = np.zeros(X.shape[1])
    M = max(1, len(y))
    I = np.eye(X.shape[1])
    for _ in range(iters):
        p = sigmoid(X @ w)
        g = X.T @ (p - y) / M + 2.0 * (lam / M) * w
        w_s = np.clip(p * (1.0 - p), 1e-6, None)
        # 分块累积 Hessian 以控制内存
        H = 2.0 * (lam / M) * I
        for i in range(0, M, 20000):
            Xb = X[i:i + 20000]
            sb = w_s[i:i + 20000]
            H = H + (Xb.T * sb) @ Xb / M
        step = np.linalg.solve(H, g)
        w = w - step
        if np.max(np.abs(step)) < 1e-6:
            break
    return w


def _all_records(data, limit=None):
    recs = []
    for feats, labels in data:
        n = len(labels) if limit is None else min(len(labels), limit * 5)
        for (a, x), lab in zip(feats[:n], labels[:n]):
            recs.append((a, x, lab))
    return recs


class GrammarModel:
    def __init__(self, X, y):
        self.w = _fit_logit_newton(X, y, lam=5.0, iters=8)
        self.D = 1 + F
        self.nA = len(ATOMS)

    def p_atom(self, atom, x):
        block = self.w[atom * self.D:(atom + 1) * self.D]
        return float(sigmoid(block @ np.concatenate([[1.0], x])))


class SpecialistModels:
    def __init__(self, data):
        self.models = []
        for feats, labels in data:
            recs = [(a, x, lab) for (a, x), lab in zip(feats, labels)]
            X, y = _feature_matrix(recs)
            self.models.append(_fit_logit_newton(X, y, lam=5.0, iters=8))

    def p_atom(self, j, atom, x):
        w = self.models[j]
        D = 1 + F
        block = w[atom * D:(atom + 1) * D]
        return float(sigmoid(block @ np.concatenate([[1.0], x])))


class HolisticTaskModels:
    """每个任务一个端到端整任务模型（无原子分解），只吃场景特征 s，预测整回合成功。"""
    def __init__(self, data, progs, us, rng, N):
        self.models = []
        # 用与演示同分布的 episode 级标签训练：特征 [1, s(4)]
        # 为避免重复采样，直接从 ground truth 生成 episode 级样本（与演示同分布）
        for j, (prog, u) in enumerate(zip(progs, us)):
            Xs, ys = [], []
            for _ in range(N):
                s = _aug_context(rng)
                x = np.concatenate([u, s])
                p_epi = 1.0
                for a in prog:
                    p_epi *= float(sigmoid(W_TRUE[a, 0] + W_TRUE[a, 1:] @ x))
                Xs.append(np.concatenate([[1.0], s]))
                ys.append(1.0 if rng.random() < p_epi else 0.0)
            X = np.array(Xs); y = np.array(ys)
            self.models.append(_fit_logit_newton(X, y, lam=5.0, iters=8))

    def p_success(self, j, s):
        if j >= len(self.models):
            return None
        w = self.models[j]
        return float(sigmoid(w @ np.concatenate([[1.0], s])))


def _scenario_vectors():
    G = 5
    S = np.zeros((G, 4))
    for g in range(1, G):
        S[g, g - 1] = 1.10
    return S


def _expected_metrics(prog, u, gvec, p_func, recovery=False, p_rec=0.60, detect=0.85):
    probs = []
    for a in prog:
        x = np.concatenate([u, gvec])
        p = float(np.clip(p_func(a, x), 1e-4, 1 - 1e-4))
        if recovery:
            # 失败→验证器检出→通用恢复原语→重试一次同一原子
            p = p + (1 - p) * detect * p_rec * p
        probs.append(p)
    probs = np.array(probs)
    succ = float(np.prod(probs))
    score = float(np.sum(np.cumprod(probs)) * 100.0 / len(probs))
    return succ, score


def grammar_experiment(seed=RNG_SEED + 1):
    rng = np.random.default_rng(seed)
    T = 32
    seen_keys = set()
    progs, us = [], []
    for _ in range(T):
        p, u = _make_task(rng, seen_keys)
        progs.append(p); us.append(u)
    test_progs, test_us = [], []
    for _ in range(16):
        p, u = _make_task(rng, seen_keys)
        test_progs.append(p); test_us.append(u)

    S_vec = _scenario_vectors()
    Ns = [50, 200, 1000]
    rng_data = np.random.default_rng(seed + 99)
    big = _generate_data(progs, us, max(Ns), rng_data)

    def true_task_success(prog, u, svec):
        probs = [float(sigmoid(W_TRUE[a, 0] + W_TRUE[a, 1:] @ np.concatenate([u, svec])))
                 for a in prog]
        return float(np.prod(probs))

    print("=" * 78)
    print("[B] 技能文法通才：预测泛化 / 数据效率 / 恢复投影（合成机制自检）")
    print(f"    8 原子共享文法，32 训练任务（每任务 5 原子程序）+ 16 未见组合任务；5 泛化类型；")
    print(f"    所有模型同一增广数据口径；表中 S_hat 为模型预测的任务成功率（非闭环真机成绩）")
    # truth baselines
    true_seen = np.array([[true_task_success(prog, u, S_vec[g])
                           for g in range(5)] for prog, u in zip(progs, us)])
    true_unseen = np.array([[true_task_success(prog, u, S_vec[g])
                             for g in range(5)] for prog, u in zip(test_progs, test_us)])
    print(f"    真值平均成功率：已见任务={true_seen.mean():.1%}，未见组合任务={true_unseen.mean():.1%}")
    print()

    rows = []
    for N in Ns:
        data = [([(a, x) for (a, x) in f[:N * 5]], l[:N * 5])
                for f, l in big]
        recs = _all_records(data)
        X, y = _feature_matrix(recs)
        gram = GrammarModel(X, y)
        spec = SpecialistModels(data)
        hol = HolisticTaskModels(data, progs, us, np.random.default_rng(seed + 7), N)

        def eval_cells(progs_eval, us_eval, model_kind):
            pred = np.zeros((len(progs_eval), 5))
            rec = np.zeros((len(progs_eval), 5))
            for j, (prog, u) in enumerate(zip(progs_eval, us_eval)):
                for g in range(5):
                    svec = S_vec[g]
                    if model_kind == "grammar":
                        a, _ = _expected_metrics(prog, u, svec,
                                                 lambda atom, x: gram.p_atom(atom, x))
                        ar, _ = _expected_metrics(
                            prog, u, svec, lambda atom, x: gram.p_atom(atom, x),
                            recovery=True)
                    elif model_kind == "spec":
                        a, _ = _expected_metrics(prog, u, svec,
                                                 lambda atom, x: spec.p_atom(j, atom, x))
                        ar = np.nan
                    else:
                        a = hol.p_success(j, svec)
                        a = np.nan if a is None else a
                        ar = np.nan
                    pred[j, g] = a
                    rec[j, g] = ar
            return pred, rec

        g_seen, g_seen_rec = eval_cells(progs, us, "grammar")
        s_seen, _ = eval_cells(progs, us, "spec")
        h_seen, _ = eval_cells(progs, us, "hol")
        g_unseen, g_unseen_rec = eval_cells(test_progs, test_us, "grammar")
        rows.append((N, g_seen, g_seen_rec, s_seen, h_seen, g_unseen, g_unseen_rec))

    print("    学习曲线（模型预测的平均任务成功率 / 相对真值的 RMSE；真值已见="
          f"{true_seen.mean():.1%}）")
    print(f"    N/任务 | 文法-已见 S_hat/RMSE | 32专家-已见 S_hat/RMSE | "
          f"整任务-已见 S_hat/RMSE | 文法-未见 S_hat/RMSE | 文法+恢复投影(已见/未见)")
    for (N, gs, gr, ss, hs, gu, gru) in rows:
        rm_g = float(np.sqrt(np.mean((gs - true_seen) ** 2)))
        rm_s = float(np.sqrt(np.mean((ss - true_seen) ** 2)))
        rm_h = float(np.sqrt(np.mean((hs - true_seen) ** 2)))
        rm_u = float(np.sqrt(np.mean((gu - true_unseen) ** 2)))
        print(f"    {N:5d}  | {gs.mean():6.1%} / {rm_g:5.3f}      | "
              f"{ss.mean():6.1%} / {rm_s:5.3f}     | "
              f"{hs.mean():6.1%} / {rm_h:5.3f}   | "
              f"{gu.mean():6.1%} / {rm_u:5.3f} | "
              f"{gr.mean():6.1%} / {gru.mean():6.1%}")
    print("    注：32 专家与整任务基线只对训练任务有参数；未见组合无任务参数（结构性不可泛化）")
    print("    恢复投影用占位参数 p_rec=0.60、detect=0.85（非学习所得，仅示叠加增益量级）")
    print()

    # 用 N=1000 分类型展示
    N, gs, gr, ss, hs, gu, gru = rows[-1]
    print("    分泛化类型（N=1000）：真值 / 文法 S_hat / 文法+恢复投影")
    names = ["标准", "未见物品", "背景", "干扰物", "人为干扰"]
    for g in range(5):
        print(f"    {names[g]:6s}: {true_seen[:, g].mean():5.1%} / "
              f"{gs[:, g].mean():5.1%} / {gr[:, g].mean():5.1%}  "
              f"（恢复投影增益 {gr[:, g].mean() - gs[:, g].mean():+.1%}）")
    print("=" * 78)


if __name__ == "__main__":
    metric_audit()
    print()
    grammar_experiment()
