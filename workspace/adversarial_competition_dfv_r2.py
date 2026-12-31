#!/usr/bin/env python3
"""DFV-AC (Round 2): Adversarial-Competition & Anti-Interference DFV.

承接 DFV-SR（Scalable Roadmap DFV），引入灵感词「竞赛策略」与「抗干扰」：
1. DisturbanceModel   : 5 通道有界干扰（深度噪声/遮挡/动态障碍/语言扰动/通信干扰）
2. DefenseAttackGame  : 防守方 p 与干扰方 q 的零和资源分配博弈（minimax 注水 + MWU）
3. RacingScheduler    : 候选鲁棒分支的 successive-halving 竞速筛选
4. AntiInterference   : 自适应扰动观测器 + 保形安全门（conformal abstention gate）
5. evaluate()         : 博弈/竞速/观测器/安全门/消融/弹性/扰动路线图代理评测

运行:
  python3 adversarial_competition_dfv_r2.py
"""
from __future__ import annotations
import math
import random
from typing import Dict, List, Tuple

SEED = 20261231
EXPONENTS = dict(alpha=0.34, beta=0.28, gamma=0.45, delta=0.52)
METRIC_NAMES = ("zero", "cross", "dynamic", "usability")
METRIC_CN = dict(zero="Zero-Shot", cross="Cross-Emb", dynamic="Dyn-Avoid", usability="Usability")

TRUE_PARAMS = {
    "zero":      dict(eps=0.030, a=0.32, b=0.30, c=0.12, d=0.07),
    "cross":     dict(eps=0.020, a=0.22, b=0.26, c=0.16, d=0.23),
    "dynamic":   dict(eps=0.020, a=0.12, b=0.22, c=0.08, d=0.10),
    "usability": dict(eps=0.020, a=0.10, b=0.25, c=0.15, d=0.12),
}

# DFV-SR（上一轮）路线图完成后的状态（N,D,M,E）
X_SR = dict(N=356.0, D=972.0, M=32.0, E=18.0)
DEADLINE_MS = 15.0
TOP_K = 2

CHANNELS = ("depth_noise", "occlusion", "dyn_obst", "prompt", "jamming")
CH_CN = dict(depth_noise="深度噪声", occlusion="遮挡", dyn_obst="动态障碍",
             prompt="语言扰动", jamming="通信/欺骗干扰")
K = len(CHANNELS)
JAM = CHANNELS.index("jamming")
# 各指标对各干扰通道的脆弱系数 W[metric][channel]
W = {
    "zero":      [0.20, 0.16, 0.10, 0.20, 0.26],
    "cross":     [0.18, 0.20, 0.12, 0.14, 0.28],
    "dynamic":   [0.22, 0.20, 0.34, 0.10, 0.30],
    "usability": [0.14, 0.12, 0.22, 0.16, 0.22],
}
METRIC_WEIGHTS = {m: 0.25 for m in METRIC_NAMES}

THETA = 0.80          # 防守分配最大可削减的通道脆弱度
HARD_GAIN = 0.025     # 对抗训练对干净成功率的增益
HARD_VULN = 0.85      # 对抗训练对脆弱度的最大削减比例
OBS_C = 0.60          # 扰动观测器噪声放大系数 c_o
GATE_PASS = 0.35      # 通用安全门对干扰导致的损失折减比例
GATE_COST = 0.0015    # 安全门可用性代价系数（乘 delta_eff）
FALLBACK = 0.72       # 安全门拒识后的保守回退成功率

STAGES = [
    ("S0 Simulation", 0.10, 30.0,  dict(zero=0.780)),
    ("S1 Tabletop",   0.25, 110.0, dict(zero=0.800, cross=0.750, dynamic=0.840, usability=0.820)),
    ("S2 Clutter",    0.40, 240.0, dict(zero=0.820, cross=0.790, dynamic=0.870, usability=0.845)),
    ("S3 Open-world", 0.70, 420.0, dict(zero=0.840, cross=0.820, dynamic=0.890, usability=0.865)),
]


def clip(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def true_error(metric: str, x: Dict[str, float]) -> float:
    p = TRUE_PARAMS[metric]
    return (p["eps"] + p["a"] * x["N"] ** (-EXPONENTS["alpha"])
            + p["b"] * x["D"] ** (-EXPONENTS["beta"])
            + p["c"] * x["M"] ** (-EXPONENTS["gamma"])
            + p["d"] * x["E"] ** (-EXPONENTS["delta"]))


def true_success(metric: str, x: Dict[str, float]) -> float:
    return clip(1.0 - true_error(metric, x), 0.0, 1.0)


def latency_mofe(x: Dict[str, float]) -> float:
    compute_params = x["N"] + TOP_K * 0.25 * x["N"]
    return 7.0 + 0.003 * compute_params + 0.35 * TOP_K + 0.10 * x["E"] + 0.01 * x["M"]


def latency_ac(x: Dict[str, float], observer: bool = True, gate: bool = True) -> float:
    return latency_mofe(x) + (0.50 if observer else 0.0) + (0.15 if gate else 0.0)


# ---------------------------------------------------------------- 博弈
def channel_sensitivity() -> List[float]:
    return [sum(METRIC_WEIGHTS[m] * W[m][k] for m in METRIC_NAMES) for k in range(K)]


def minimax_allocation(A: List[float], theta: float = THETA) -> Tuple[List[float], float]:
    """注水法求 min_p max_k A_k (1 - theta p_k), s.t. p in simplex."""
    lo, hi = 0.0, max(A)
    for _ in range(100):
        lam = 0.5 * (lo + hi)
        p = [min(1.0, max(0.0, (1.0 - lam / a) / theta)) if a > 0 else 0.0 for a in A]
        if sum(p) > 1.0:
            lo = lam
        else:
            hi = lam
    lam = 0.5 * (lo + hi)
    p = [min(1.0, max(0.0, (1.0 - lam / a) / theta)) if a > 0 else 0.0 for a in A]
    tot = sum(p)
    p = [v / tot for v in p] if tot > 0 else [1.0 / K] * K
    return p, lam


def game_value(A: List[float], p: List[float], theta: float = THETA) -> float:
    return max(a * (1.0 - theta * pk) for a, pk in zip(A, p))


def best_response_attack(p: List[float], A: List[float] | None = None,
                         theta: float = THETA) -> List[float]:
    A = A or channel_sensitivity()
    scores = [a * (1.0 - theta * p[k]) for k, a in enumerate(A)]
    k = max(range(K), key=lambda i: scores[i])
    q = [0.0] * K
    q[k] = 1.0
    return q


def mwu_saddle(A: List[float], T: int, seed: int, eta_scale: float = 0.8):
    """双人镜像下降/乘法权重求解双线性零和博弈，返回平均策略与利用度."""
    rng = random.Random(seed)
    p = [1.0 / K] * K
    q = [1.0 / K] * K
    p_sum = [0.0] * K
    q_sum = [0.0] * K
    for t in range(1, T + 1):
        eta = eta_scale / math.sqrt(t)
        gp = [THETA * q[k] * A[k] for k in range(K)]
        mg = max(gp) or 1.0
        p = [p[k] * math.exp(eta * gp[k] / mg) for k in range(K)]
        sp = sum(p)
        p = [v / sp for v in p]
        gq = [A[k] * (1.0 - THETA * p[k]) for k in range(K)]
        mgq = max(gq) or 1.0
        q = [q[k] * math.exp(eta * gq[k] / mgq) for k in range(K)]
        sq = sum(q)
        q = [v / sq for v in q]
        for k in range(K):
            p_sum[k] += p[k]
            q_sum[k] += q[k]
    p_avg = [v / T for v in p_sum]
    q_avg = [v / T for v in q_sum]
    return p_avg, q_avg


# ---------------------------------------------------------------- 抗干扰
def observer_residual(delta: float, beta: float | None = None) -> Tuple[float, float]:
    """delta_eff = delta*(1-beta) + c_o*beta^2；beta=None 用最优自适应增益."""
    if beta is None:
        beta = clip(delta / (2.0 * OBS_C), 0.0, 1.0)
    beta = clip(beta, 0.0, 1.0)
    return delta * (1.0 - beta) + OBS_C * beta * beta, beta


def robust_metrics(x: Dict[str, float], delta: float, p: List[float], q: List[float],
                   hardening: float = 0.0, observer: bool = True,
                   gate: bool = True, beta_fixed: float | None = None) -> Dict[str, float]:
    if observer:
        d_eff, _ = observer_residual(delta, beta_fixed)
    else:
        d_eff = delta
    vuln_scale = 1.0 - HARD_VULN * hardening
    out: Dict[str, float] = {}
    for m in METRIC_NAMES:
        base = clip(true_success(m, x) + HARD_GAIN * hardening, 0.0, 1.0)
        raw = sum(W[m][k] * q[k] * (1.0 - THETA * p[k]) for k in range(K))
        loss_raw = d_eff * vuln_scale * raw
        if gate:
            loss = (1.0 - GATE_PASS) * loss_raw + GATE_COST * d_eff
        else:
            loss = loss_raw
        out[m] = clip(base - loss, 0.0, 1.0)
    return out


def robust_score(mm: Dict[str, float]) -> float:
    return sum(METRIC_WEIGHTS[m] * mm[m] for m in METRIC_NAMES)


# ---------------------------------------------------------------- 竞速调度
def successive_halving(mu: List[float], sigma: float, budget: int, seed: int):
    rng = random.Random(seed)
    n = len(mu)
    scores = [0.0] * n
    counts = [0] * n
    active = list(range(n))
    rounds = [2, 2, 4]           # 每轮每候选的评估次数；8->4->2
    remaining = budget
    for per in rounds:
        if len(active) == 1 or remaining <= 0:
            break
        take = min(per, remaining // len(active)) if active else 0
        if take <= 0:
            break
        for i in active:
            for _ in range(take):
                scores[i] += mu[i] + rng.gauss(0.0, sigma)
                counts[i] += 1
            remaining -= take
        active.sort(key=lambda i: scores[i] / max(counts[i], 1), reverse=True)
        active = active[: max(1, len(active) // 2)]
    best = max(active, key=lambda i: scores[i] / max(counts[i], 1))
    return best, counts


# ---------------------------------------------------------------- 评测
def evaluation() -> None:
    print("=" * 96)
    print("Adversarial-Competition & Anti-Interference DFV (DFV-AC, Round 2)")
    print("=" * 96)
    A = channel_sensitivity()
    p_star, lam_star = minimax_allocation(A)
    p_unif = [1.0 / K] * K
    k_greedy = max(range(K), key=lambda k: A[k])
    p_greedy = [0.0] * K
    p_greedy[k_greedy] = 1.0
    print(f"seed={SEED} | deadline={DEADLINE_MS}ms | X_SR={X_SR}")
    print(f"channel sensitivity A = " + ", ".join(f"{CHANNELS[k]}:{A[k]:.3f}" for k in range(K)))

    print("\n[1] 零和防守-攻击博弈：分配策略对比（min_p max_k A_k(1-theta p_k)）")
    print(f"{'Allocation':26s} {'p':46s} {'WorstLoss':>10s} {'vsMinimax':>10s}")
    print("-" * 96)
    for name, p in (("Minimax water-filling", p_star),
                    ("Uniform", p_unif),
                    ("Greedy max-vuln", p_greedy)):
        val = game_value(A, p)
        ps = "[" + ",".join(f"{v:.2f}" for v in p) + "]"
        print(f"{name:26s} {ps:46s} {val:10.4f} {val/lam_star:9.3f}x")
    print(f"  minimax value lambda* = {lam_star:.4f}；greedy 集中保护反而被攻击方转移通道打败。")

    print("\n[2] MWU 在线对抗学习收敛（利用度 = 平均策略最坏损失 - lambda*）")
    print(f"{'T':>6s} {'eta/sqrt(T)':>12s} {'Exploit_p':>10s} {'Exploit_q':>10s} {'AvgP':>44s}")
    print("-" * 88)
    for T in (10, 50, 200, 1000, 5000):
        p_avg, q_avg = mwu_saddle(A, T, SEED + T)
        eps_p = game_value(A, p_avg) - lam_star
        # 攻击方利用度：其平均 q 带来的损失 vs 博弈值（防守方可再降）
        def loss_with_avg_q(qv):
            return sum(qv[k] * A[k] * (1.0 - THETA * p_star[k]) for k in range(K))
        eps_q = lam_star - loss_with_avg_q(q_avg)
        ps = "[" + ",".join(f"{v:.2f}" for v in p_avg) + "]"
        print(f"{T:6d} {0.8/math.sqrt(T):12.4f} {eps_p:10.4f} {max(0.0, eps_q):10.4f} {ps:>44s}")

    print("\n[3] 竞赛式候选筛选：Successive-Halving Racing vs Uniform（预算=32，300 seeds）")
    mu = [0.020, 0.048, 0.033, 0.015, 0.041, 0.026, 0.038, 0.011]
    sigma = 0.012
    budget = 32
    best_mu = max(mu)
    n_seeds = 300
    methods = ["Racing (successive halving)", "Uniform full-eval", "One-shot (budget=8)"]
    stats = {m: dict(regret=0.0, top1=0, evals=0.0) for m in methods}
    counts_acc: Dict[str, List[int]] = {m: [] for m in methods}
    for s in range(n_seeds):
        rng = random.Random(SEED + 1000 + s)
        # racing
        best, counts = successive_halving(mu, sigma, budget, SEED + 2000 + s)
        stats[methods[0]]["regret"] += best_mu - mu[best]
        stats[methods[0]]["top1"] += int(best == int(max(range(len(mu)), key=lambda i: mu[i])))
        stats[methods[0]]["evals"] += sum(counts)
        # uniform 4 each
        scores = [sum(mu[i] + rng.gauss(0, sigma) for _ in range(budget // len(mu))) / (budget // len(mu))
                  for i in range(len(mu))]
        b = max(range(len(mu)), key=lambda i: scores[i])
        stats[methods[1]]["regret"] += best_mu - mu[b]
        stats[methods[1]]["top1"] += int(b == int(max(range(len(mu)), key=lambda i: mu[i])))
        stats[methods[1]]["evals"] += budget
        # one-shot
        scores = [mu[i] + rng.gauss(0, sigma) for i in range(len(mu))]
        b = max(range(len(mu)), key=lambda i: scores[i])
        stats[methods[2]]["regret"] += best_mu - mu[b]
        stats[methods[2]]["top1"] += int(b == int(max(range(len(mu)), key=lambda i: mu[i])))
        stats[methods[2]]["evals"] += len(mu)
    print(f"{'Method':32s} {'MeanRegret':>11s} {'Top1Acc':>9s} {'AvgEvals':>9s}")
    print("-" * 64)
    for m in methods:
        print(f"{m:32s} {stats[m]['regret']/n_seeds:11.5f} "
              f"{stats[m]['top1']/n_seeds:9.3f} {stats[m]['evals']/n_seeds:9.1f}")

    print("\n[4] 抗干扰扰动观测器：增益/噪声放大权衡（c_o=0.60）")
    print(f"{'delta':>6s} {'beta*':>7s} {'d_eff(adapt)':>13s} {'d_eff(beta=0)':>14s} {'d_eff(beta=1)':>14s}")
    print("-" * 60)
    for d in (0.1, 0.2, 0.4, 0.6, 0.8, 1.0):
        de_a, b = observer_residual(d, None)
        de_0, _ = observer_residual(d, 0.0)
        de_1, _ = observer_residual(d, 1.0)
        print(f"{d:6.2f} {b:7.3f} {de_a:13.4f} {de_0:14.4f} {de_1:14.4f}")

    print("\n[5] 保形安全门的可用性-安全性前沿（干扰型攻击 delta=0.7, 干扰通道占比 1.0）")
    q_jam = [0.0] * K
    q_jam[JAM] = 1.0
    # 门控工作点：(TPR, FPR)
    gate_pts = [("No gate", 0.0, 0.0), ("Lax", 0.50, 0.02),
                ("Balanced", 0.85, 0.05), ("Strict", 0.98, 0.15)]
    print(f"{'Gate':10s} {'TPR':>5s} {'FPR':>5s} {'CleanS':>8s} {'BadS':>6s} {'Success':>9s} {'Unsafe':>8s} {'Avail':>7s}")
    print("-" * 68)
    delta = 0.7
    p_gate = p_star
    # base clean (non-jam) and corrupted episode success
    # 用观测器后的分辨率 + 防守/硬化参数（DFV-AC 配置）
    de, _ = observer_residual(delta, None)
    hard = 1.0
    vs = 1.0 - HARD_VULN * hard
    metrics_all = {}
    # clean success 不含 jamming
    clean_s = {}
    for m in METRIC_NAMES:
        base = clip(true_success(m, X_SR) + HARD_GAIN * hard, 0.0, 1.0)
        nonjam_w = [W[m][k] * (1.0 - THETA * p_gate[k]) for k in range(K) if k != JAM]
        # worst-case among non-jam channels under compound mix (equal)
        loss_nj = de * vs * (sum(nonjam_w) / max(1, len(nonjam_w)))
        clean_s[m] = clip(base - loss_nj, 0.0, 1.0)
    # 干扰导致被污染 episode 的成功率（回退到一个低可靠值）
    bad_s = {m: clip(clean_s[m] - 0.85 * de, 0.05, 1.0) for m in METRIC_NAMES}
    S_c = sum(clean_s[m] for m in METRIC_NAMES) / 4.0
    S_b = sum(bad_s[m] for m in METRIC_NAMES) / 4.0
    p_corrupt = clip(0.05 + 0.40 * de, 0.0, 0.65)
    for name, tpr, fpr in gate_pts:
        # 分布漂移使 FPR 略微放大
        fpr_eff = clip(fpr + 0.06 * de * (1.0 if fpr > 0 else 0.0), 0.0, 1.0)
        good = 1.0 - p_corrupt
        success = (good * ((1.0 - fpr_eff) * S_c + fpr_eff * FALLBACK)
                   + p_corrupt * ((1.0 - tpr) * S_b + tpr * FALLBACK))
        unsafe = p_corrupt * (1.0 - tpr) * (1.0 - S_b)
        avail = 1.0 - (good * fpr_eff + p_corrupt * tpr)
        print(f"{name:10s} {tpr:5.2f} {fpr:5.2f} {S_c:8.3f} {S_b:6.3f} "
              f"{success:9.3f} {unsafe:8.3f} {avail:7.3f}")

    print("\n[6] 消融（delta=0.7, X=DFV-SR 终态）：最坏自适应攻击 WorstAvg / 混合干扰 MixedAvg")
    q_mix_att = [0.20, 0.20, 0.20, 0.10, 0.30]
    configs = [
        ("DFV-SR (baseline)",        0.00, [0.0] * K, False, False),
        ("+ robust hardening",       1.00, [0.0] * K, False, False),
        ("+ minimax defense",        1.00, p_star,    False, False),
        ("+ adaptive observer",      1.00, p_star,    True,  False),
        ("DFV-AC Full (+gate)",      1.00, p_star,    True,  True),
        ("w/o competition (static)", 0.45, p_unif,    True,  True),
        ("w/o defense game (unif)",  1.00, p_unif,    True,  True),
        ("w/o observer",             1.00, p_star,    False, True),
        ("w/o gate",                 1.00, p_star,    True,  False),
        ("w/o robust training",      0.00, p_star,    True,  True),
    ]
    print(f"{'Variant':28s} {'WorstAvg':>9s} {'MixedAvg':>9s} {'Zero':>6s} {'Cross':>6s} {'Dyn':>6s} {'Usab':>6s} {'Lat(ms)':>8s} {'DL-ok':>6s}")
    print("-" * 98)
    for name, hard, p, obs, gate in configs:
        q_wc = best_response_attack(p, A)
        m_wc = robust_metrics(X_SR, 0.7, p, q_wc, hardening=hard, observer=obs, gate=gate)
        m_mix = robust_metrics(X_SR, 0.7, p, q_mix_att, hardening=hard, observer=obs, gate=gate)
        avg_wc, avg_mix = robust_score(m_wc), robust_score(m_mix)
        lat = latency_ac(X_SR, observer=obs, gate=gate)
        print(f"{name:28s} {avg_wc:9.3f} {avg_mix:9.3f} {m_wc['zero']:6.3f} {m_wc['cross']:6.3f} "
              f"{m_wc['dynamic']:6.3f} {m_wc['usability']:6.3f} {lat:8.2f} {str(lat <= DEADLINE_MS):>6s}")

    print("\n[7] 干扰预算扫描 delta：DFV-SR vs DFV-AC 鲁棒成功率（最坏攻击）")
    q_baseline = best_response_attack([0.0] * K, A)
    q_full = best_response_attack(p_star, A)
    print(f"{'delta':>6s} {'SR_zero':>8s} {'SR_dyn':>7s} {'AC_zero':>8s} {'AC_dyn':>7s} {'AC_usab':>8s} {'LipBound':>13s}")
    print("-" * 64)
    for d in (0.0, 0.1, 0.2, 0.4, 0.6, 0.8, 1.0):
        m_sr = robust_metrics(X_SR, d, [0.0] * K, q_baseline, 0.0, False, False)
        m_ac = robust_metrics(X_SR, d, p_star, q_full, 1.0, True, True)
        # 理论 Lipschitz 上界：delta * max_k A_k
        bound = d * max(A)
        print(f"{d:6.2f} {m_sr['zero']:8.3f} {m_sr['dynamic']:7.3f} "
              f"{m_ac['zero']:8.3f} {m_ac['dynamic']:7.3f} {m_ac['usability']:8.3f} {bound:13.3f}")

    print("\n[8] 抗干扰路线图：各阶段最坏干扰下的里程碑达成（X=DFV-SR 终态，不追加容量）")
    print(f"{'Stage':16s} {'delta':>5s} {'DFV-SR':>8s} {'DFV-AC':>8s} {'SR_avg':>8s} {'AC_avg':>8s}")
    print("-" * 60)
    pass_sr, pass_ac = 0, 0
    for name, d, _budget, targets in STAGES:
        qs = best_response_attack([0.0] * K, A)
        qa = best_response_attack(p_star, A)
        m_sr = robust_metrics(X_SR, d, [0.0] * K, qs, 0.0, False, False)
        m_ac = robust_metrics(X_SR, d, p_star, qa, 1.0, True, True)
        ok_sr = all(m_sr[m] >= t for m, t in targets.items())
        ok_ac = all(m_ac[m] >= t for m, t in targets.items())
        pass_sr += int(ok_sr)
        pass_ac += int(ok_ac)
        print(f"{name:16s} {d:5.2f} {str(ok_sr):>8s} {str(ok_ac):>8s} "
              f"{robust_score(m_sr):8.3f} {robust_score(m_ac):8.3f}")
    print(f"  Milestones reached: DFV-SR {pass_sr}/4, DFV-AC {pass_ac}/4")

    print("\n[9] 冲击恢复弹性（delta_shock=0.7, 60Hz 控制环, 干扰衰减 exp(-t/10)）")
    print(f"{'Method':24s} {'PeakDeficit':>12s} {'AUC_loss':>9s} {'RecT(ms)':>9s} {'Note'}")
    print("-" * 74)
    shock = 0.7
    for name, mode in (("No observer", "none"), ("Fixed high gain", "fixed"),
                       ("Adaptive observer", "adapt")):
        vals = []
        for t in range(60):
            d = shock * math.exp(-t / 10.0)
            if mode == "none":
                beta = 0.0
            elif mode == "fixed":
                beta = 1.0
            else:
                beta = clip(d / (2.0 * OBS_C), 0.0, 1.0)
            vals.append(d * (1.0 - beta) + OBS_C * beta * beta)
        peak = vals[0]
        auc = sum(vals) / 60.0
        rec = next((t for t, v in enumerate(vals) if v < 0.15), None)
        rec_txt = "never" if rec is None else f"{rec * 1000.0 / 60.0:.1f}"
        note = "noise floor 0.60" if mode == "fixed" else ""
        print(f"{name:24s} {peak:12.3f} {auc:9.4f} {rec_txt:>9s} {note}")

    print("\n[Key takeaways]")
    print(f"  - Minimax 分配最坏损失 {game_value(A,p_star):.4f} 优于 uniform "
          f"{game_value(A,p_unif):.4f} 和 greedy {game_value(A,p_greedy):.4f}")
    p_avg, q_avg = mwu_saddle(A, 1000, SEED + 1000)
    print(f"  - MWU T=1000 防守利用度 {game_value(A,p_avg)-lam_star:.4f}，平均策略逼近 minimax")
    print(f"  - Racing 平均选择遗憾 {stats[methods[0]]['regret']/n_seeds:.5f} vs Uniform "
          f"{stats[methods[1]]['regret']/n_seeds:.5f}；最终候选得到更多评估")
    m_full_wc = robust_metrics(X_SR, 0.7, p_star, best_response_attack(p_star, A), 1.0, True, True)
    print(f"  - DFV-AC 在最坏干扰下四指标均值 {robust_score(m_full_wc):.3f}，"
          f"延迟 {latency_ac(X_SR):.2f}ms < {DEADLINE_MS}ms")
    print(f"  - 路线图在扰动下：DFV-SR {pass_sr}/4 阶段 vs DFV-AC {pass_ac}/4 阶段")


if __name__ == "__main__":
    evaluation()
