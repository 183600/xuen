#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""S2R-FD v1 — UniBot 第 1 轮（灵感词：仿真到现实 / 故障诊断）机制自检

R 层 RealityLedger：sim-to-real 缺口分解、可辨识性排序与校验预算收益（解析生成模型 + 蒙特卡洛）
D 层 Diagnose    ：仿真故障库训练的诊断器在 real-shift 下的闭集/开放集表现与阈值漂移
P 层 ActiveProbe ：被动不可分辨故障对的探针价值、触发率与时间成本

纯机制级自检（参数化合成模型），非真机结果，不含真实策略权重。
"""
from __future__ import annotations
import numpy as np


def _sigmoid(x):
    return 1.0 / (1.0 + np.exp(-x))


# ================= R 层：RealityLedger（仿真到现实缺口账本） =================

def part_reality() -> None:
    print("=" * 78)
    print("[R] sim-to-real 缺口分解：后验残差 vs 真机成功率（参数化模型，50k MC）")
    rng = np.random.default_rng(7)
    n = 50000
    z = rng.standard_normal((n, 5))          # 标准化隐藏缺口 g_i ~ N(0,1)
    # 5 个缺口维度：摩擦、质量、相机外参、执行延迟、未建模接触/回差（不可辨识）
    w = np.array([0.9, 0.7, 0.8, 0.4, 0.6])
    names = ["摩擦", "质量", "相机", "延迟", "未建模接触"]
    # 单次探针观测噪声方差 r；r=inf 表示观测不可辨识
    r_probe = np.array([0.25, 0.50, 0.70, 0.15, np.inf])
    a0 = 1.5                                # 名义仿真成功率 sigmoid(1.5)=0.82
    prior_var = np.ones(5)

    def mean_success(v):
        # 残差 e_i ~ N(0, v_i)，成功率 = E[sigmoid(a0 - sum w_i e_i^2)]
        p = _sigmoid(a0 - (w[None, :] * (z ** 2) * v[None, :]).sum(1))
        return float(p.mean())

    p_nominal = mean_success(prior_var)
    print(f"    名义仿真成功率 = {_sigmoid(a0):.1%}；真机零样本（未校准）= {p_nominal:.1%}")
    print(f"    {'策略 / 校验预算':<26s}{'后验残差方差(5维)':<34s}{'真机成功率':>10s}")

    def fmt_v(v):
        return "[" + ", ".join("inf" if np.isinf(x) else f"{x:.2f}" for x in v) + "]"

    print(f"    {'零样本（无 DR，无探针）':<26s}{fmt_v(prior_var):<34s}{p_nominal:>9.1%}")

    # 域随机化宽度扫描：覆盖换容量（DR tax）
    print("    --- 域随机化宽度 dr 扫描（无探针；含容量税 tax=0.30*dr^2）---")
    best_dr, best_p = None, -1.0
    for dr in (0.25, 0.5, 0.75, 1.0, 1.5, 2.0):
        tax = 0.30 * dr ** 2
        v_dr = np.full(5, 1.0 / (1.0 + dr ** 2))
        p = float(_sigmoid(a0 - tax - (w[None, :] * (z ** 2) * v_dr[None, :]).sum(1)).mean())
        if p > best_p:
            best_dr, best_p = dr, p
        print(f"    {'DR width=' + str(dr):<26s}{'v_eff=' + f'{1/(1+dr**2):.2f} (all)':<34s}{p:>9.1%}")
    print(f"    DR 最优 dr={best_dr} → 真机成功率 {best_p:.1%}（仍低于校准后预算）")

    # 探针预算贪心分配：选边际方差下降 * 权重 最大的维度
    print("    --- RealityLedger 探针预算（贪心分配；不可辨识维度保持 inf）---")
    v = prior_var.copy()
    alloc = np.zeros(5, dtype=int)
    for K in (0, 1, 2, 4, 8):
        while alloc.sum() < K:
            best_i, best_gain = None, -1.0
            for i in range(5):
                if np.isinf(r_probe[i]) or alloc[i] >= 12:
                    continue
                # 高斯后验方差：1/(1 + k/r)
                v_now = 1.0 / (1.0 + alloc[i] / r_probe[i])
                v_nxt = 1.0 / (1.0 + (alloc[i] + 1) / r_probe[i])
                gain = w[i] * (v_now - v_nxt)
                if gain > best_gain:
                    best_gain, best_i = gain, i
            if best_i is None:
                break
            alloc[best_i] += 1
        v = np.array([1.0 / (1.0 + alloc[i] / r_probe[i]) if not np.isinf(r_probe[i])
                      else 1.0 for i in range(5)])
        p = mean_success(v)
        alloc_s = ",".join(f"{names[i]}:{alloc[i]}" for i in range(5))
        print(f"    {f'探针 K={K}':<26s}{fmt_v(v):<34s}{p:>9.1%}   分配 {alloc_s}")
    print("    结论：可辨识维度（尤其摩擦/延迟）是最高杠杆；未建模接触维度探针无法降低，")
    print("          构成不可消除残差，必须靠安全兜底/保守恢复而不是继续堆仿真精度。")
    print("=" * 78)


# ================= D 层：故障诊断（开放集 + sim->real 阈值漂移） =================

FEATURES = ["occl", "disp", "slip", "track", "tilt", "lat", "vis", "probe"]
CLASSES = ["normal", "occlusion", "obj_moved", "slip", "low_friction",
           "act_delay", "calib_drift"]
# 8 维可观测症状（probe 列在被动观测中恒为 0）
MEANS = np.array([
    [0.05, 0.05, 0.05, 0.05, 0.03, 0.05, 0.05, 0.0],  # normal
    [0.85, 0.05, 0.05, 0.15, 0.03, 0.05, 0.05, 0.0],  # occlusion
    [0.10, 0.85, 0.10, 0.10, 0.05, 0.05, 0.05, 0.0],  # obj_moved
    [0.05, 0.15, 0.85, 0.35, 0.15, 0.05, 0.05, 0.0],  # slip
    [0.05, 0.15, 0.85, 0.35, 0.15, 0.05, 0.05, 0.0],  # low_friction（与 slip 被动同分布）
    [0.05, 0.05, 0.05, 0.60, 0.05, 0.90, 0.05, 0.0],  # act_delay
    [0.05, 0.05, 0.05, 0.55, 0.05, 0.05, 0.75, 0.0],  # calib_drift
])
UNKNOWN_VISIBLE = np.array([0.05, 0.05, 0.05, 0.65, 0.05, 0.35, 0.55, 0.0])
UNKNOWN_HIDDEN = MEANS[6].copy()  # 观测上与 calib_drift 完全同像，但维修动作不同
STD = np.array([0.08, 0.08, 0.10, 0.10, 0.06, 0.08, 0.08, 0.05])


def _fit_nb(X, y, n_cls):
    """对角高斯朴素贝叶斯（共享方差）——小样本稳定、可解释。"""
    means = np.zeros((n_cls, X.shape[1]))
    var = np.zeros(X.shape[1])
    for c in range(n_cls):
        Xc = X[y == c]
        means[c] = Xc.mean(0)
        var += ((Xc - means[c]) ** 2).sum(0)
    var = var / max(len(X) - n_cls, 1)
    var = np.maximum(var, 1e-4)
    return means, var


def _loglik(X, means, var):
    # (N, C)
    d = X.shape[1]
    const = -0.5 * (d * np.log(2 * np.pi) + np.log(var).sum())
    out = np.empty((len(X), len(means)))
    for c in range(len(means)):
        out[:, c] = const - 0.5 * (((X - means[c]) ** 2) / var[None, :]).sum(1)
    return out


def _sample(rng, mean, std, n, steps=1):
    return mean[None, None, :] + rng.normal(0.0, std[None, None, :], (n, steps, mean.size))


def part_diagnose() -> None:
    print("[D] 仿真故障库训练 → real-shift 开放集诊断（对角高斯 NB）")
    rng = np.random.default_rng(11)
    n_per = 800
    Xs, ys = [], []
    for c in range(len(CLASSES)):
        Xs.append(_sample(rng, MEANS[c], STD, n_per)[:, 0, :])
        ys.append(np.full(n_per, c))
    Xsim, ysim = np.vstack(Xs), np.concatenate(ys)
    means, var = _fit_nb(Xsim, ysim, len(CLASSES))

    # 真实已知故障：轻微微观分布漂移（均值 +0.08 track/lat，噪声 ×1.15）
    real_bias = np.array([0, 0, 0, 0.08, 0, 0.08, 0, 0])
    real_std = STD * 1.15

    def evaluate(X, y, threshold=None):
        ll = _loglik(X, means, var)
        pred = ll.argmax(1)
        acc = float((pred == y).mean())
        score = ll.max(1)
        if threshold is None:
            return acc, score
        abstain = score < threshold
        acc_cov = float(((pred == y) & ~abstain).sum() / max((~abstain).sum(), 1))
        return acc, acc_cov, float(abstain.mean()), score

    # 阈值：仿真已知样本 95% 覆盖率
    _, score_sim = evaluate(Xsim, ysim)
    thr_sim = np.percentile(score_sim, 5)

    n_eval = 1200
    Xreal, yreal = [], []
    for c in range(len(CLASSES)):
        Xreal.append(_sample(rng, MEANS[c] + real_bias, real_std, n_eval)[:, 0, :])
        yreal.append(np.full(n_eval, c))
    Xreal, yreal = np.vstack(Xreal), np.concatenate(yreal)
    Xunk_v = _sample(rng, UNKNOWN_VISIBLE + real_bias, real_std, 2400)[:, 0, :]
    Xunk_h = _sample(rng, UNKNOWN_HIDDEN + real_bias, real_std, 2400)[:, 0, :]

    acc_sim, cov_sim, abst_sim, sc_sim = evaluate(Xsim, ysim, thr_sim)
    acc_real, cov_real, abst_real, sc_real = evaluate(Xreal, yreal, thr_sim)
    # 用真实已知故障的第 5 百分位重标定阈值（模拟少量真实标定样本）
    thr_real = np.percentile(sc_real, 5)
    acc_real2, cov_real2, abst_real2, _ = evaluate(Xreal, yreal, thr_real)

    print(f"    {'评估集合':<34s}{'准确率':>8s}{'覆盖率':>8s}{'弃权率':>8s}")
    print(f"    {'仿真已知 + sim 阈值(95%)':<34s}{acc_sim:>8.1%}{cov_sim:>8.1%}{abst_sim:>8.1%}")
    print(f"    {'真实已知(偏移) + 同阈值':<34s}{acc_real:>8.1%}{cov_real:>8.1%}{abst_real:>8.1%}")
    print(f"    {'真实已知(偏移) + 真实重标定':<34s}{acc_real2:>8.1%}{cov_real2:>8.1%}{abst_real2:>8.1%}")
    # 分解：剔除被动同像对(slip/low_friction)后的准确率
    ll_r = _loglik(Xreal, means, var)
    pr_r = ll_r.argmax(1)
    mask_nc = ~np.isin(yreal, [3, 4])
    print(f"    分解：剔除 slip/low_friction 同像对后，真实已知准确率 = {float((pr_r[mask_nc]==yreal[mask_nc]).mean()):.1%}，"
          f"同像对内部准确率 = {float((pr_r[~mask_nc]==yreal[~mask_nc]).mean()):.1%}（≈掷硬币）")

    for tag, Xu in (("可见新故障(复合症状)", Xunk_v), ("观测等价新故障(同像异因)", Xunk_h)):
        ll_u = _loglik(Xu, means, var)
        pred_u = ll_u.argmax(1)
        abst_u = ll_u.max(1) < thr_sim
        abst_u2 = ll_u.max(1) < thr_real
        print(f"    {tag}：闭集误判为已知={float((~abst_u).mean()):.1%}；"
              f"开放集弃权 sim 阈值={float(abst_u.mean()):.1%} → 真实重标定={float(abst_u2.mean()):.1%}")
    print(f"    阈值漂移后果：同阈值下 true-known 弃权 {abst_real:.1%}（太保守，浪费时间/槽位）；"
          f"重标定后回到 {abst_real2:.1%}。")
    print("    注：可见新故障可靠弃权；与已知故障'观测等价'的新故障原理上不可由被动观测分辨，")
    print("        必须靠主动探针/修复后验证/安全回退，不能指望开放集检测器。")

    # 时间窗长度：平均 L 步观测降低噪声（真实已知，重标定阈值）
    print("    --- 观测窗长度 L（步）对真实已知准确率的影响（重标定阈值）---")
    for L in (1, 2, 4, 8):
        Xr, yr = [], []
        for c in range(len(CLASSES)):
            Xr.append(_sample(rng, MEANS[c] + real_bias, real_std, 800, steps=L).mean(1))
            yr.append(np.full(800, c))
        Xr, yr = np.vstack(Xr), np.concatenate(yr)
        acc_L, cov_L, abst_L, sc_L = evaluate(Xr, yr, thr_real)
        print(f"    L={L:<3d} ({L*0.8:3.1f}s) 准确率={acc_L:.1%}，覆盖率={cov_L:.1%}，弃权={abst_L:.1%}")
    print("    结论：加长观测窗只降噪，不解决 slip/low_friction 的被动同像（准确率卡在 ~86%）；")
    print("          必须靠 P 层主动探针或共同安全动作来拆开这一个混淆对。")
    print("=" * 78)


# ================= P 层：ActiveProbe（被动不可分辨对的主动诊断） =================

def part_probe() -> None:
    print("[P] 被动不可分辨故障对：探针价值 vs 触发率/时间成本")
    rng = np.random.default_rng(23)
    n = 20000
    # 被动 7 维对 slip / low_friction 完全同分布；probe 维度只在探测后出现
    # 探针观测：slip ~ N(0.80, 0.20)，low_friction ~ N(0.20, 0.20)
    sig_s, sig_l = 0.80, 0.20
    sd = 0.20
    y = rng.integers(0, 2, n)                 # 0=slip, 1=low_friction
    obs = np.where(y == 0, rng.normal(sig_s, sd, n), rng.normal(sig_l, sd, n))
    pred = (obs > 0.50).astype(int)           # 高响应=slip(1) 需反转标签映射
    pred = 1 - pred
    acc_probe = float((pred == y).mean())
    # 被动：同分布随机猜，准确率 50%
    print(f"    被动观测：slip 与 low_friction 症状均值完全相同 → 最佳准确率 = 50.0%")
    print(f"    主动探针（1 次，0.5s）：准确率 = {acc_probe:.1%}（决策阈值 0.50）")

    # 在所有 8 类故障中，只对 {slip, low_friction} 模糊对触发探针：
    # 均匀先验下该对占 2/7 ≈ 28.6%（本处按 7 个已知故障类计）
    p_pair = 2.0 / len(CLASSES)
    probe_cost = 0.5
    expected_cost = p_pair * probe_cost
    print(f"    只在模糊对触发：触发率≈{p_pair:.1%}，期望时间成本={expected_cost:.3f}s/次"
          f"（180s 预算的 {expected_cost/180:.3%}）")
    # 若模糊对不做探针而猜错，按恢复动作不同构造期望差异：
    # 正确恢复成功率 0.75，错误恢复 0.10，主动探针 0.5s 的时间成本忽略不计
    gain = p_pair * (0.75 - 0.10) * (acc_probe - 0.50)
    print(f"    仅这一对带来的全故障期望成功率增量 ≈ {gain:.1%}（相对 0.5 准确率基线的探针净收益）")
    print("    约束：探针只在安全相位/低价值时刻执行，且必须计入 180s 时间预算；")
    print("          若 VOI <= 预计时间/风险成本，则选择弃权 + 安全保持（Watchtower 兜底）。")
    print("=" * 78)


if __name__ == "__main__":
    part_reality()
    part_diagnose()
    part_probe()
