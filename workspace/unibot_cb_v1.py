#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CB-Stack v1 — UniBot 第 3 轮（灵感词：课程学习 / 基准测试）机制自检

C 层 StagedCurriculum：任务难度课程 × 扰动课程（前置门控 + 回放）vs 均匀采样
B 层 MiniBench        ：双轨内部基准（MiniRank 信息最优 vs MiniDiag 分层无偏）
                        + 选择偏差 / 胜者诅咒（best-of-M）量化

纯机制级自检（参数化学习模型 + 2PL IRT 蒙特卡洛），非真机结果。
"""
from __future__ import annotations
import numpy as np


def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-x))


# ================= C 层：课程学习（任务难度 × 扰动强度） =================

def simulate_curriculum(strategy, seed=0, n_tasks=32, budget=12000,
                        q_eval=0.40, p_dist_target=0.35,
                        difficulty_noise=0.10, replay=0.25, decay=2e-5,
                        n_easy=8, unlock_frac=0.75, t_ramp=0.60,
                        threshold=0.55, shared_eta=1 / 1800, cur_k=8.0,
                        wrong_order=False):
    """参数化学习模型：
    - 每任务有上限成功率 p_max_i、先修门槛 req_i、学习速率 k_clean_i/k_rob_i；
    - 共享主干 u 随有效更新增长，更新效率 eff_i = sigmoid(cur_k*(u - req_i))；
    - 干净更新提升 s_i，扰动更新以 0.6 倍贡献 s_i、并提升恢复能力 r_i；
    - 当 s_i < threshold * p_max_i 时，扰动训练门控 gate=0.2（基础未稳时收效低）；
    - 所有任务每步有微小遗忘衰减 decay。
    课程 = 任务易→难解锁（活跃池 8→32）+ 25% 均匀回放 + 扰动延迟/渐进放行。
    """
    rng = np.random.default_rng(seed)
    p_max = np.clip(rng.normal(0.48, 0.16, n_tasks), 0.08, 0.85)
    req = np.clip(0.12 + 0.75 * rng.beta(1.3, 1.3, n_tasks)
                  + 0.25 * (0.42 - p_max), 0.05, 0.95)
    k_clean = np.exp(rng.normal(np.log(140), 0.45, n_tasks))
    k_rob = np.exp(rng.normal(np.log(90), 0.45, n_tasks))
    s = np.zeros(n_tasks)
    r = np.zeros(n_tasks)
    u = 0.12
    raw = p_max * sigmoid(cur_k * (u - req))
    est = raw + rng.normal(0, difficulty_noise, n_tasks)
    order = np.argsort(est) if wrong_order else np.argsort(-est)
    use_task = strategy in ("task_curr", "combined")
    use_dist = strategy in ("dist_curr", "combined")
    low_eff = 0
    for step in range(budget):
        t = step / budget
        s *= (1 - decay)
        r *= (1 - 0.5 * decay)
        if strategy == "uniform":
            i = rng.integers(n_tasks)
            disturb = rng.random() < p_dist_target
        else:
            if use_task:
                k = int(round(n_easy + (n_tasks - n_easy)
                              * min(1.0, t / unlock_frac)))
                if rng.random() < replay:
                    i = rng.integers(n_tasks)
                else:
                    i = order[rng.integers(max(1, k))]
            else:
                i = rng.integers(n_tasks)
            if use_dist:
                ramp = min(1.0, max(0.0, (t - 0.15) / t_ramp))
                disturb = rng.random() < p_dist_target * ramp
                if disturb and s[i] < threshold * p_max[i]:
                    disturb = False
            else:
                disturb = rng.random() < p_dist_target
        eff = sigmoid(cur_k * (u - req[i]))
        if eff < 0.5:
            low_eff += 1
        if disturb:
            gate = 1.0 if s[i] >= threshold * p_max[i] else 0.2
            s[i] += (p_max[i] - s[i]) * (1 - np.exp(-0.6 * eff / k_clean[i]))
            r[i] += (1 - r[i]) * (1 - np.exp(-gate * eff / k_rob[i]))
            u += (1 - u) * shared_eta * 0.5 * eff
        else:
            s[i] += (p_max[i] - s[i]) * (1 - np.exp(-eff / k_clean[i]))
            u += (1 - u) * shared_eta * eff
    clean = s
    dist = s * r
    overall = s * (1 - q_eval + q_eval * r)
    return dict(clean=clean.mean(), overall=overall.mean(), dist=dist.mean(),
                p10=np.percentile(overall, 10), worst=overall.min(),
                r=r.mean(), u=u, wasted=low_eff / budget)


def part0() -> None:
    print("=" * 84)
    print("[C] 课程学习：任务难度课程 x 扰动课程（32 任务、预算 12000 更新、30 seed）")
    print("    模型：共享主干 u 先修门控 + 干净/扰动双技能；评估 q_eval=40% 扰动回合")
    strategies = ("uniform", "dist_curr", "task_curr", "combined")
    labels = {"uniform": "均匀(基线)", "dist_curr": "仅扰动课程",
              "task_curr": "仅任务课程", "combined": "双轴课程"}
    scenarios = ((0.0, False, "oracle 难度估计(噪声=0)"),
                 (0.10, False, "基准难度估计(噪声=0.10)"),
                 (0.25, False, "噪声基准(噪声=0.25)"),
                 (0.10, True, "错误排序(基准反向, 噪声=0.10)"))
    n_seed = 30
    results = {}
    for noise, wrong, desc in scenarios:
        print(f"  -- {desc} --")
        print(f"    {'策略':<12s} {'clean':>6s} {'overall':>7s} {'dist':>6s} "
              f"{'p10':>6s} {'worst':>6s} {'r_mean':>6s} {'低效更新':>7s}")
        for strat in strategies:
            vals = [simulate_curriculum(strat, seed=sd, difficulty_noise=noise,
                                        wrong_order=wrong) for sd in range(n_seed)]
            agg = {k: float(np.mean([v[k] for v in vals])) for k in vals[0]}
            results[(noise, wrong, strat)] = [v["overall"] for v in vals]
            print(f"    {labels[strat]:<12s} {agg['clean']:6.3f} {agg['overall']:7.3f} "
                  f"{agg['dist']:6.3f} {agg['p10']:6.3f} {agg['worst']:6.3f} "
                  f"{agg['r']:6.3f} {agg['wasted']:7.1%}")
    print("  -- 配对差（双轴课程 − 均匀，overall，30 seed 均值 ± 95%CI）--")
    for noise, wrong, desc in scenarios:
        d = np.array(results[(noise, wrong, "combined")]) \
            - np.array(results[(noise, wrong, "uniform")])
        ci = 1.96 * d.std(ddof=1) / np.sqrt(len(d))
        print(f"    {desc:<26s}: {d.mean()*100:+5.2f}pp ± {ci*100:4.2f}pp")
    print("=" * 84)


# ================= B 层：基准测试（双轨内部基准 + 胜者诅咒） =================

def spearman(a, b):
    ra = np.argsort(np.argsort(a)).astype(float)
    rb = np.argsort(np.argsort(b)).astype(float)
    ra -= ra.mean()
    rb -= rb.mean()
    return (ra @ rb) / np.sqrt((ra @ ra) * (rb @ rb))


def make_bank(seed=0):
    rng = np.random.default_rng(seed)
    n_tasks, n_types = 32, 5
    n_items = n_tasks * n_types
    task_id = np.repeat(np.arange(n_tasks), n_types)
    type_id = np.tile(np.arange(n_types), n_tasks)
    b_task = rng.normal(0, 0.8, n_tasks)
    type_delta = np.array([-0.45, -0.20, 0.05, 0.28, 0.55])
    b = b_task[task_id] + type_delta[type_id]
    alpha = np.clip(np.exp(rng.normal(0, 0.20, n_items)), 0.65, 1.7)
    return task_id, type_id, b, alpha, -1.05, n_tasks, n_types


def probs(theta, b, alpha, intercept):
    return sigmoid(alpha[None, :] * (theta[:, None] - b[None, :]) + intercept)


def item_info(b, alpha, intercept):
    grid = np.linspace(-1.2, 1.2, 25)
    P = probs(grid, b, alpha, intercept)
    return (alpha[None, :] ** 2 * P * (1 - P)).mean(axis=0)


def select_cells(strategy, K, task_id, type_id, b, alpha, intercept, rng):
    n_items = len(b)
    if strategy == "random":
        return rng.choice(n_items, size=K, replace=False)
    if strategy == "stratified":
        chosen, used = [], set()
        counts = [K // 5 + (1 if t < K % 5 else 0) for t in range(5)]
        for t, c in enumerate(counts):
            cand = [i for i in range(n_items) if type_id[i] == t]
            rng.shuffle(cand)
            for i in cand:
                if sum(type_id[x] == t for x in chosen) >= c:
                    break
                if task_id[i] not in used:
                    chosen.append(i)
                    used.add(task_id[i])
            for i in cand:
                if sum(type_id[x] == t for x in chosen) >= c:
                    break
                if i not in chosen:
                    chosen.append(i)
        return np.array(chosen[:K])
    if strategy in ("maxinfo", "maxinfo_cov"):
        info = item_info(b, alpha, intercept)
        chosen, used_tasks = [], set()
        type_count = np.zeros(5, int)
        cap = max(2, int(np.ceil(K * 0.4)))
        if strategy == "maxinfo_cov":
            for t in range(5):
                cand = [i for i in range(n_items) if type_id[i] == t]
                cand.sort(key=lambda i: -info[i])
                pick = next((i for i in cand if task_id[i] not in used_tasks), cand[0])
                chosen.append(pick)
                used_tasks.add(task_id[pick])
                type_count[t] += 1
        while len(chosen) < K:
            best, bs = -1, -1e9
            for i in range(n_items):
                if i in chosen or type_count[type_id[i]] >= cap:
                    continue
                pen = 0.0
                if task_id[i] in used_tasks:
                    pen -= 0.25 * info[i]
                if chosen:
                    pen += 0.15 * np.min(np.abs(b[chosen] - b[i]))
                sc = info[i] + pen
                if sc > bs:
                    bs, best = sc, i
            if best < 0:
                break
            chosen.append(best)
            used_tasks.add(task_id[best])
            type_count[type_id[best]] += 1
        return np.array(chosen)


def evaluate_bench(K, r, strategy, M=300, seed=1):
    task_id, type_id, b, alpha, intercept, n_tasks, n_types = make_bank(0)
    rng = np.random.default_rng(seed)
    theta = np.clip(rng.normal(0, 0.5, M), -1.2, 1.2)
    P = probs(theta, b, alpha, intercept)
    full_true = P.mean(axis=1)
    full_noisy = rng.binomial(2, P).sum(axis=1) / (2 * len(b))
    cells = select_cells(strategy, K, task_id, type_id, b, alpha, intercept,
                         np.random.default_rng(seed + 99))
    Pm = P[:, cells]
    mini = rng.binomial(r, Pm).sum(axis=1) / (r * K)
    half = max(1, K // 2)
    m1 = rng.binomial(r, Pm[:, :half]).mean(axis=1)
    m2 = rng.binomial(r, Pm[:, half:2 * half]).mean(axis=1)
    raw = np.corrcoef(m1, m2)[0, 1]
    rel = 2 * raw / (1 + raw) if raw > -1 else -1
    j = int(np.argmax(mini))
    mc = mini - mini.mean()
    fc = full_true - full_true.mean()
    opt = mc[j] - fc[j]
    regret = full_true.max() - full_true[j]
    top10 = len(set(np.argsort(-mini)[:10]) & set(np.argsort(-full_true)[:10])) / 10
    type_errs = []
    for t in range(n_types):
        cm = cells[type_id[cells] == t]
        if len(cm) == 0:
            type_errs.append(np.inf)
        else:
            type_errs.append(abs(P[:, cm].mean() - P[:, type_id == t].mean()))
    type_err = float(np.mean(type_errs)) if all(np.isfinite(type_errs)) else np.inf
    return dict(rho_true=spearman(mini, full_true),
                rho_noisy=spearman(mini, full_noisy), rel=rel,
                opt=opt, regret=regret, top10=top10, type_err=type_err,
                cov=len(set(type_id[cells])), task_cov=len(set(task_id[cells])))


def part1() -> None:
    print("[B] 基准测试：32 任务 x 5 泛化类型=160 cell 的 2PL IRT 题库，300 个候选系统")
    print("    固定预算 64 runs 的分配：K 个 cell x r 次重复（r*K=64）")
    print(f"    {'策略':<13s} {'K':>2s} {'r':>2s} {'rho_true':>8s} {'rho_noisy':>9s} "
          f"{'rel':>6s} {'opt_pp':>7s} {'regret':>7s} {'top10':>6s} "
          f"{'typeErr':>8s} {'cov':>4s} {'taskCov':>7s}")
    for strat in ("random", "stratified", "maxinfo", "maxinfo_cov"):
        for K, r in ((8, 8), (16, 4), (32, 2), (64, 1)):
            vals = [evaluate_bench(K, r, strat, seed=s) for s in range(8)]
            agg = {k: float(np.mean([x[k] for x in vals])) for k in vals[0]}
            te = "N/A" if not np.isfinite(agg["type_err"]) else f"{agg['type_err']:.3f}"
            print(f"    {strat:<13s} {K:2d} {r:2d} {agg['rho_true']:8.3f} "
                  f"{agg['rho_noisy']:9.3f} {agg['rel']:6.3f} {agg['opt']*100:+7.1f} "
                  f"{agg['regret']:7.3f} {agg['top10']:6.2f} {te:>8s} "
                  f"{agg['cov']:4.1f} {agg['task_cov']:7.1f}")
    print("  -- 预算扫描：MiniRank(maxinfo_cov, K=16) --")
    for r in (1, 2, 4, 8):
        vals = [evaluate_bench(16, r, "maxinfo_cov", seed=s) for s in range(8)]
        agg = {k: float(np.mean([x[k] for x in vals])) for k in vals[0]}
        print(f"    K=16 r={r} B={16*r:3d} rho={agg['rho_true']:.3f} "
              f"rel={agg['rel']:.3f} opt={agg['opt']*100:+.1f}pp "
              f"regret={agg['regret']:.3f} top10={agg['top10']:.2f} "
              f"typeErr={agg['type_err']:.3f}")
    print("  -- 胜者诅咒（best-of-M 选择，centered optimism = 选中者 mini 相对全量虚高）--")
    for K, r, strat in ((16, 4, "maxinfo_cov"), (8, 8, "stratified"),
                        (64, 1, "stratified")):
        vals = [evaluate_bench(K, r, strat, seed=s) for s in range(8)]
        agg = {k: float(np.mean([x[k] for x in vals])) for k in vals[0]}
        print(f"    {strat:<13s} K={K:2d} r={r} B={K*r:2d}: "
              f"opt={agg['opt']*100:+.1f}pp, regret={agg['regret']:.3f}, "
              f"rho={agg['rho_true']:.3f}, rel={agg['rel']:.3f}")
    print("=" * 84)


if __name__ == "__main__":
    part0()
    part1()
