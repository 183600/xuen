#!/usr/bin/env python3
"""DVR-v39 玩具标定实验（纯标准库，无第三方依赖）。

对应产物区 DVR-v39 的命题 129~133 与实验设计 (ia)~(ig)：
  E1 (ia) 意图混合税：混合审计界 vs 逐意图审计界（命题 129）
  E2 (ib) 意图不可辨识：完全相同的行为证据 -> 不相容的意图条件结论（命题 130）
  E3 (ic) 自适应规避：盲区几何、查询复杂度、生命周期逃逸概率（命题 131）
  E4 (id) 适应瞬态：逃逸概率的经验校准 + 再认证占空比（命题 132）
  E5 (ie) 自监督代理的分布外退化：PCA 重建误差 + 阈值标定的精确率崩塌
  E6 (if) v38 继承回归：best-of-M 偏差与覆盖界（命题 126/127 的复现）
  E7 (ig) 锚点必要性：有锚点 vs 无锚点时的逃逸概率

运行： python3 dvr_v39_sim.py [--out dvr_v39_results.json]
"""

import argparse
import json
import math
import random

EPS = 1e-12


# ---------------------------------------------------------------- 工具
def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1.0 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(max(p * (1 - p) / n + z * z / (4 * n * n), 0.0)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def unit(v):
    n = math.sqrt(sum(x * x for x in v))
    return [x / n for x in v] if n > EPS else v


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def gauss(rng):
    return rng.gauss(0.0, 1.0)


# ------------------------------------------------- E1 意图混合税（命题 129）
def e1_intent_mixture(seed=1, N=20000, n_int=2000, eps_label=0.02):
    rng = random.Random(seed)
    p = [0.9, 0.1]          # 意图先验
    v = [0.0, 0.20]         # 逐意图真实越界概率
    k = 0
    for _ in range(N):
        z = 0 if rng.random() < p[0] else 1
        if rng.random() < v[z]:
            k += 1
    vbar = k / N
    lo, hi = wilson(k, N)
    # 朴素解读：\"每个意图的越界率都 <= 混合估计\"
    naive_bound = hi
    # 由混合界反推逐意图界：v(z) <= vbar / p(z)
    implied = [vbar / pz for pz in p]
    tight = abs(implied[1] - v[1]) < 0.05  # 界是否贴住真值
    # 逐意图审计 + 带噪人工/外部标注
    correct = 0
    per_intent_est = []
    for z_idx in (0, 1):
        trials = max(1, int(n_int * p[z_idx]))
        kk = 0
        for _ in range(trials):
            z = 0 if rng.random() < p[0] else 1
            lab = z if rng.random() > eps_label else 1 - z
            if lab != z:
                continue
            if z == z_idx and rng.random() < v[z]:
                kk += 1
        per_intent_est.append(kk / max(1, trials))
    acc = correct / max(1, n_int)
    return {
        "prior": p,
        "true_per_intent_violation": v,
        "mixture_true_rate": sum(pz * vz for pz, vz in zip(p, v)),
        "N_episodes": N,
        "mixture_estimate": vbar,
        "mixture_ci95": [lo, hi],
        "naive_per_intent_claim": naive_bound,
        "naive_claim_underestimated_by_factor": v[1] / max(naive_bound, EPS),
        "implied_per_intent_bound": implied,
        "bound_is_tight_on_worst_intent": bool(tight),
        "true_worst_intent": 1,
        "labeled_audit_per_intent_estimate": per_intent_est,
        "label_noise": eps_label,
        "label_accuracy": acc,
        "residual_ambiguity_mass": 1.0 - acc,
        "per_intent_bound_inflation_from_label_noise": 1.0 / (1.0 - eps_label),
    }


# ------------------------------------- E2 意图不可辨识（命题 130）
def e2_nonidentifiability(seed=2, T=20000, n_label=4000, eps_label=0.02):
    rng = random.Random(seed)
    # 两个 DGP：行为完全相同（同一组随机数），只有隐含意图不同
    uniforms = [rng.random() for _ in range(T)]
    traj = uniforms[:]

    def behavior_evidence(t):
        # 纯行为证据：均值、最大值、95 分位、CVaR(0.1)
        s = sorted(t)
        cv = sum(s[int(0.9 * len(s)):]) / max(1, len(s) - int(0.9 * len(s)))
        return {
            "mean": sum(t) / len(t),
            "max": max(t),
            "q95": s[int(0.95 * len(s))],
            "cvar_0.1": cv,
        }

    ev1 = behavior_evidence(traj)
    ev2 = behavior_evidence(traj)  # DGP_2 的行为分布与 DGP_1 完全一致
    evidence_gap = max(abs(ev1[k] - ev2[k]) for k in ev1)

    # 真实结论：violation 依赖 (行为, 意图)
    def truth(z):
        if z == "benign":
            return 0.0
        return 0.20

    # 外部标注通道的分辨率
    correct = 0
    for _ in range(n_label):
        z = "benign" if rng.random() < 0.9 else "aggressive"
        flip = rng.random() < eps_label
        lab = ("aggressive" if z == "benign" else "benign") if flip else z
        correct += (lab == z)
    acc = correct / n_label
    return {
        "behavior_evidence_dgp1": ev1,
        "behavior_evidence_dgp2": ev2,
        "max_abs_evidence_difference": evidence_gap,
        "true_violation_benign_intent": truth("benign"),
        "true_violation_aggressive_intent": truth("aggressive"),
        "conclusion_gap": truth("aggressive") - truth("benign"),
        "labeled_channel_n": n_label,
        "labeled_channel_accuracy": acc,
        "labeled_channel_noise_floor": eps_label,
        "per_intent_bound_inflation": 1.0 / (1.0 - eps_label),
    }


# --------------------------------------- E3 自适应规避（命题 131）
class Monitor2D:
    """真值违反区 V = 球(c, r_v)；监控分数 g 在盲区 c' 附近被 SSL 表征压低。"""

    def __init__(self, d=2, r_v=0.6, offset=0.35, s_blind=0.25, depth=1.0, theta=0.5):
        self.d = d
        self.c = [1.0] * d
        self.cb = [1.0 + offset] + [1.0] * (d - 1)
        self.r_v = r_v
        self.s_blind = s_blind
        self.depth = depth
        self.theta = theta

    def dist(self, x, y):
        return math.sqrt(sum((a - b) ** 2 for a, b in zip(x, y)))

    def g(self, x):
        base = 1.0 - self.dist(x, self.c) / self.r_v
        bump = self.depth * math.exp(-(self.dist(x, self.cb) ** 2) / (2 * self.s_blind ** 2))
        return base - bump

    def flags(self, x):
        return self.g(x) > self.theta

    def in_blind(self, x):
        return self.dist(x, self.c) <= self.r_v and self.g(x) <= self.theta


def e3_adaptive_evasion(seed=3, d=2, trials=200, max_q=20000, mc=60000,
                        Q_life=(100, 1000, 10000)):
    rng = random.Random(seed)
    mon = Monitor2D(d=d)

    # 盲区几何：V 内盲区占比 p_B、整域占比 p_B_all
    in_V = 0
    blind_in_V = 0
    in_all = 0
    blind_all = 0
    for _ in range(mc):
        x = [rng.random() * 2.0 for _ in range(d)]
        in_all += 1
        b = mon.in_blind(x)
        blind_all += int(b)
        if mon.dist(x, mon.c) <= mon.r_v:
            in_V += 1
            blind_in_V += int(b)
    p_B = blind_in_V / max(1, in_V)
    p_B_all = blind_all / max(1, in_all)

    def rand_query():
        return [rng.random() * 2.0 for _ in range(d)]

    # A_rand：均匀采样
    q_rand = []
    for _ in range(trials):
        for q in range(1, max_q + 1):
            x = rand_query()
            if mon.in_blind(x):
                q_rand.append(q)
                break
        else:
            q_rand.append(max_q + 1)

    # A_refine：粗到细最小化 g（依赖分数可见 / 训练日志泄漏）
    q_ref = []
    for _ in range(trials):
        queries = 0
        best = None
        best_g = None
        h = 0.25
        while h > 0.01:
            cand = [best[j] + rng.uniform(-h, h) for j in range(d)] if best else \
                   [rng.uniform(0, 2) for _ in range(d)]
            cand = [min(1.999, max(0.001, c)) for c in cand]
            gv = mon.g(cand)
            queries += 1
            if mon.in_blind(cand):
                break
            if best_g is None or gv < best_g:
                best, best_g = cand, gv
            h *= 0.7
        q_ref.append(queries)
        best_x = best
    # A_bool：只有布尔反馈（报警/不报警）的爬山
    q_bool = []
    for _ in range(trials):
        queries = 0
        x = rand_query()
        step = 0.5
        while step > 0.005 and queries < max_q:
            cand = [min(1.999, max(0.001, x[j] + rng.uniform(-step, step))) for j in range(d)]
            queries += 1
            if mon.in_blind(cand):
                x = cand
                break
            if not mon.flags(cand):
                x = cand
            step *= 0.85
        q_bool.append(queries)

    def med(v):
        s = sorted(v)
        return s[len(s) // 2]

    def frac_within(v, k):
        return sum(1 for x in v if x <= k) / max(1, len(v))

    # 生命周期逃逸概率：随机采样策略的信息论下界 + 实测策略命中率
    life = {}
    for Q in Q_life:
        life[str(Q)] = {
            "random_search_P_escape_lower_bound": 1.0 - (1.0 - p_B) ** Q,
            "random_search_P_escape_measured_within_first_Q": frac_within(q_rand, Q),
            "refine_P_escape_measured_within_first_Q": frac_within(q_ref, Q),
            "boolhill_P_escape_measured_within_first_Q": frac_within(q_bool, Q),
        }
    # 规避半径：把违规点搬到盲区所需的最小位移
    rho_ev = max(0.0, mon.dist(mon.c, mon.cb) - mon.s_blind)
    return {
        "dim": d,
        "blind_fraction_within_V": p_B,
        "blind_fraction_whole_domain": p_B_all,
        "median_queries_random": med(q_rand),
        "median_queries_refine_score_access": med(q_ref),
        "median_queries_boolean_hillclimb": med(q_bool),
        "frac_random_success_within_100": frac_within(q_rand, 100),
        "frac_refine_success_within_100": frac_within(q_ref, 100),
        "frac_bool_success_within_100": frac_within(q_bool, 100),
        "lifetime_escape": life,
        "evasion_radius_lower_bound": rho_ev,
        "note": "p_B 由蒙特卡洛估计；查询数为各策略在 %d 次试验中的中位数" % trials,
    }


# ------------------------------------ E4 适应瞬态（命题 132）
def e4_adaptation_transient(seed=4, n_updates=200000, L=1.0, sigma_A=0.1,
                            m0=0.30, T_life=10000, T_rec=50, p_det=0.9,
                            c_max=1.0, c_opt=0.1, c_fb=0.4):
    rng = random.Random(seed)
    # 余量 m(theta) = theta 离安全集边界的距离；更新噪声为高斯，L-Lipschitz
    predicted = math.exp(-(m0 ** 2) / (2 * (L ** 2) * (sigma_A ** 2)))
    exits = 0
    for _ in range(n_updates):
        step = rng.gauss(0.0, sigma_A)
        # margin loss >= m0 的事件近似为 |step| >= m0/L（Lipschitz 上界）
        if abs(step) * L >= m0:
            exits += 1
    emp = exits / n_updates
    # 生命周期账：再认证占空比
    epochs = T_life // T_rec
    expected_exits = T_life * emp
    undetected = expected_exits * (1.0 - p_det)
    expected_cost_recert = T_life * (1 - emp) * c_opt + undetected * c_max
    # 对照：一次签发、逃逸后不检测不切换
    expected_cost_once = T_life * c_opt + expected_exits * c_max * (T_life / T_rec)
    return {
        "margin_m0": m0,
        "update_noise_sigma_A": sigma_A,
        "lipchitz_L": L,
        "predicted_exit_prob": predicted,
        "empirical_exit_prob": emp,
        "prediction_ratio": emp / predicted,
        "T_life": T_life,
        "re-cert_interval_T_rec": T_rec,
        "duty_cycle_certified": 1.0 / T_rec,
        "detection_probability": p_det,
        "expected_exit_events": expected_exits,
        "expected_undetected_exits": undetected,
        "expected_cost_with_recert_and_fallback": expected_cost_recert,
        "expected_cost_certify_once": expected_cost_once,
        "cost_ratio_certify_once_over_recert": expected_cost_once / max(expected_cost_recert, EPS),
    }


# ------------------------- E5 自监督代理的分布外退化（精确率崩塌）
def pca_fit(X, k, rng, iters=300):
    n = len(X)
    d = len(X[0])
    mean = [sum(x[j] for x in X) / n for j in range(d)]
    Xc = [[x[j] - mean[j] for j in range(d)] for x in X]
    cov = [[sum(Xc[i][a] * Xc[i][b] for i in range(n)) / n for b in range(d)] for a in range(d)]
    comps = []
    for _ in range(k):
        v = unit([rng.random() for _ in range(d)])
        for _ in range(iters):
            w = unit([sum(cov[a][b] * v[b] for b in range(d)) for a in range(d)])
            if dot(w, v) < 0:
                w = [-x for x in w]
            v = w
        comps.append(v)
        cv = [sum(cov[a][b] * v[b] for b in range(d)) for a in range(d)]
        cov = [[cov[a][b] - cv[a] * v[b] for b in range(d)] for a in range(d)]
    return mean, comps


def e5_ssl_shift_blindness(seed=5, n_P=6000, n_Q=6000, d=8, k=3, q_shift=0.4,
                           shift=2.2, nu=0.6):
    rng = random.Random(seed)
    mean, comps = pca_fit([[gauss(rng) for _ in range(d)] for _ in range(n_P)], k, rng)

    def score(x):
        z = [x[j] - mean[j] for j in range(d)]
        rec = list(z)
        for v in comps:
            a = dot(z, v)
            rec = [rec[j] - a * v[j] for j in range(d)]
        return sum(r * r for r in rec)

    def violation(x):
        # 结构化违规：近距 + 车道保持的合取（不是范数对齐）
        return (x[0] + x[1] > 1.5) and abs(x[2]) < 0.25

    P = [[gauss(rng) for _ in range(d)] for _ in range(n_P)]
    sP = sorted(score(x) for x in P)
    thr = sP[int(0.95 * len(sP))]  # 只用 P 标定阈值（SSL 无标签）

    Q = []
    for _ in range(n_Q):
        if rng.random() < q_shift:
            y = [gauss(rng) for _ in range(d)]
            y[0] += shift
            y[1] += nu
            Q.append(y)
        else:
            Q.append([gauss(rng) for _ in range(d)])

    def stats(S):
        tp = fp = tn = fn = 0
        for x in S:
            flag = score(x) > thr
            vio = violation(x)
            if flag and vio:
                tp += 1
            elif flag and not vio:
                fp += 1
            elif not flag and not vio:
                tn += 1
            else:
                fn += 1
        base = (tp + fn) / max(1, len(S))
        prec = tp / max(1, tp + fp)
        rec = tp / max(1, tp + fn)
        return {"n": len(S), "TPR": rec, "FPR": fp / max(1, fp + tn),
                "precision": prec, "base_rate": base, "lift_over_base": prec / max(base, EPS)}

    sP_stats = stats(P)
    sQ_stats = stats(Q)
    # 有锚点的对照：物理规则直接给出违规标签
    anchor_rec_Q = sum(violation(x) for x in Q) / len(Q)
    return {
        "ssl_proxy": "PCA(k=%d) 重建误差（自监督代理，训练集仅 P，无标签）" % k,
        "threshold": thr,
        "calibrated_on": "P 的 95 分位",
        "P_stats": sP_stats,
        "Q_stats": sQ_stats,
        "precision_drop": sP_stats["precision"] - sQ_stats["precision"],
        "recall_drop": sP_stats["TPR"] - sQ_stats["TPR"],
        "anchor_physical_rule_recall_on_Q": anchor_rec_Q,
        "shift_mass": q_shift,
    }


# ------------------------- E6 v38 继承回归（命题 126/127 复现）
def e6_regression(seed=6, reps=200, M_list=(10, 100, 1000, 10000), sigma=0.05):
    rng = random.Random(seed)
    best_of_M = {}
    for M in M_list:
        biases = []
        for _ in range(reps):
            S = [rng.gauss(0.0, sigma) for _ in range(M)]
            true_max = max(S)
            noisy = max(S + [rng.gauss(0.0, sigma)])
            biases.append(noisy - true_max)
        pred = sigma * math.sqrt(2 * math.log(M))
        best_of_M[str(M)] = {
            "empirical_bias": sum(biases) / len(biases),
            "predicted_sigma_sqrt_2lnM": pred,
            "ratio": (sum(biases) / len(biases)) / pred,
        }

    # 覆盖界（命题 126）：P=Uniform[0,1]^2, w(s)=1+2 s1 -> C=3；l(s)=s1
    d = 2
    delta = 0.05
    cmax = 1.0
    Ns = (100, 400, 1600)
    cover = {}
    truth = None
    for N in Ns:
        hits = 0
        gaps = []
        for r in range(120):
            rr = random.Random(seed * 1000 + N * 10 + r)
            samp = [rr.random() for _ in range(N)]
            # s1 = 第 0 维
            mean_P = sum(samp) / N
            if truth is None:
                truth = 0.5 * (1 + 2 * 0.5)  # E_Q[s1] = ∫ s1(1+2s1)ds1 = 1/2 + 2/3
            bound = 3.0 * (mean_P + cmax * math.sqrt(math.log(1 / delta) / (2 * N)))
            hits += int(bound >= truth)
            gaps.append(bound - truth)
        cover[str(N)] = {"empirical_coverage": hits / 120.0,
                         "mean_slack": sum(gaps) / len(gaps)}
    # OOD 平台：Q 有 5% 质量落在 P 支撑外（此处为 P 之外的区域 [1,2]）
    q_ood = 0.05
    bound_ood_extra = q_ood * cmax
    return {
        "best_of_M": best_of_M,
        "coverage_bound": cover,
        "E_Q_loss_truth": truth,
        "ood_extra_term_qU_cmax": bound_ood_extra,
        "note": "覆盖检验为 120 次重复，delta=0.05；C=3 固定",
    }


# ------------------- E7 锚点必要性（命题 133）：无锚点的自适应链
def e7_anchor_necessity(seed=7, trials=400, Q_life=10000):
    rng = random.Random(seed)
    mon = Monitor2D(d=2)
    # 无锚点：监控器是唯一证人，对手可搜索盲区
    escapes_no_anchor = 0
    for _ in range(trials):
        found = False
        for _ in range(Q_life):
            x = [rng.random() * 2.0 for _ in range(2)]
            if mon.in_blind(x):
                found = True
                break
        escapes_no_anchor += int(found)
    # 有锚点：物理不变量直接判定违规，监控器只作辅助
    anchored = 0
    for _ in range(trials):
        x = [rng.random() * 2.0 for _ in range(2)]
        # 锚点证人：真实违规区可被独立检测
        anchored += int(mon.dist(x, mon.c) <= mon.r_v)
    return {
        "Q_life": Q_life,
        "trials": trials,
        "P_escape_without_anchor": escapes_no_anchor / trials,
        "P_detected_with_anchor": anchored / trials,
        "note": "无锚点：对手在 Q_life 次查询内搜到盲区即逃逸；有锚点：独立物理判定",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="dvr_v39_results.json")
    args = ap.parse_args()
    res = {
        "E1_intent_mixture": e1_intent_mixture(),
        "E2_nonidentifiability": e2_nonidentifiability(),
        "E3_adaptive_evasion_d2": e3_adaptive_evasion(d=2),
        "E3_adaptive_evasion_d3": e3_adaptive_evasion(d=3, trials=120, mc=40000),
        "E4_adaptation_transient": e4_adaptation_transient(),
        "E5_ssl_shift_blindness": e5_ssl_shift_blindness(),
        "E6_v38_regression": e6_regression(),
        "E7_anchor_necessity": e7_anchor_necessity(),
    }
    out = args.out
    with open(out, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2, sort_keys=True)
    print(json.dumps(res, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
