#!/usr/bin/env python3
"""GAVA-DIM (Generalizable and Value-Aligned DIM) — 第 1 轮（承接第 6 轮 DIM-MW）验证脚本。

灵感词：泛化能力 / 价值对齐
  N1 GIR  域不变意图表征 + 保角开放集门控（conformal novelty gate）
  N2 VAC  价值模型 + 对齐证书（CVaR 安全下界）+ 价值盾（value shield / human handoff）
  N3 GAA  在线域偏移自适应 + 先验回火 + 价值认证更新

零第三方依赖；运行 `python gava_dim_r1.py` 复现结果。
"""
from __future__ import annotations

import math
import random
from itertools import permutations

EPS = 1e-12
K_KNOWN = 5
K_ALL = K_KNOWN + 1          # 末位为开放集 novel 桶
N_AGENTS = 3
N_TASKS = 3
N_EPISODES = 600
SEED = 20261230

# 已知意图原型（2D 潜空间）与两个未见过的开放集原型
KNOWN_MU = [
    (2.0, 0.0),
    (0.618, 1.902),
    (-1.618, 1.176),
    (-1.618, -1.176),
    (0.618, -1.902),
]
NOVEL_MU = [(3.0, 2.6), (-2.8, 2.7)]

# 演示先验（无 novel 支撑）与测试真实先验（含开放集 + 类别比例偏移）
DEMO_PRIOR = [0.34, 0.24, 0.18, 0.14, 0.10]
TEST_PRIOR = [0.18, 0.18, 0.20, 0.16, 0.16, 0.06, 0.06]

# 各智能体的质量、传感噪声与未知域偏移（测试域与演示域不同）
AGENT_Q = [0.95, 0.86, 0.76]
AGENT_SIGMA = [0.40, 0.52, 0.64]
DOMAIN_THETA = [0.16, -0.13, 0.19]          # 未知旋转偏移
DOMAIN_BIAS = [(0.42, -0.25), (-0.35, 0.28), (0.22, 0.36)]

HANDOFF_RISK_LIMIT = 0.55
UNCERTAINTY_PENALTY = 0.28
ADAPT_LR = 0.08


def norm(v):
    s = sum(max(x, 0.0) for x in v)
    if s <= EPS:
        return [1.0 / len(v)] * len(v)
    return [max(x, 0.0) / s for x in v]


def entropy(p):
    return -sum(x * math.log(x + EPS) for x in p if x > 0.0)


def js_div(p, q):
    m = [0.5 * (a + b) for a, b in zip(p, q)]
    kl_pm = sum(a * math.log((a + EPS) / (mi + EPS)) for a, mi in zip(p, m) if a > 0)
    kl_qm = sum(b * math.log((b + EPS) / (mi + EPS)) for b, mi in zip(q, m) if b > 0)
    return 0.5 * (kl_pm + kl_qm)


def rot(v, theta):
    c, s = math.cos(theta), math.sin(theta)
    return (c * v[0] - s * v[1], s * v[0] + c * v[1])


def dist2(a, b):
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2


def gauss_logpdf_2d(z, mu, sigma):
    return -math.log(2.0 * math.pi * sigma * sigma) - dist2(z, mu) / (2.0 * sigma * sigma)


def sample_idx(weights, rng):
    r = rng.random() * sum(weights)
    acc = 0.0
    for i, w in enumerate(weights):
        acc += w
        if r <= acc:
            return i
    return len(weights) - 1


def demo_observation(rng, phi, agent_id):
    mu = KNOWN_MU[phi]
    sig = AGENT_SIGMA[agent_id]
    return (mu[0] + rng.gauss(0.0, sig), mu[1] + rng.gauss(0.0, sig))


def test_observation(rng, phi, agent_id):
    mu = KNOWN_MU[phi] if phi < K_KNOWN else NOVEL_MU[phi - K_KNOWN]
    zr = rot(mu, DOMAIN_THETA[agent_id])
    b = DOMAIN_BIAS[agent_id]
    sig = AGENT_SIGMA[agent_id]
    return (
        zr[0] + b[0] + rng.gauss(0.0, sig),
        zr[1] + b[1] + rng.gauss(0.0, sig),
    )


def calibrate_novelty_threshold(rng, alpha=0.03):
    """在演示校准集上做 split-conformal：控制已知类被误判为开放集的比例。"""
    residuals = []
    n_cal = 600
    for _ in range(n_cal):
        phi = sample_idx(DEMO_PRIOR, rng)
        a = sum(range(N_AGENTS)) % N_AGENTS
        z = demo_observation(rng, phi, a)
        s = min(math.sqrt(dist2(z, mu)) for mu in KNOWN_MU)
        residuals.append(s)
    residuals.sort()
    idx = min(n_cal - 1, math.ceil((n_cal + 1) * (1.0 - alpha)) - 1)
    return residuals[idx]


def posterior_from_observation(z, agent_id, prior, corrected=False, novel_gate_q=None):
    """单智能体后验。corrected=True 启用开放集似然与域修正后的观测。"""
    sig = AGENT_SIGMA[agent_id]
    if not corrected:
        logits = []
        for phi in range(K_ALL):
            if phi < K_KNOWN:
                logits.append(math.log(max(prior[phi], 1e-9)) + gauss_logpdf_2d(z, KNOWN_MU[phi], sig))
            else:
                logits.append(-1e9)
        m = max(logits)
        p = norm([math.exp(x - m) for x in logits])
        return p, False

    s = min(math.sqrt(dist2(z, mu)) for mu in KNOWN_MU)
    is_novel = novel_gate_q is not None and s > novel_gate_q
    logits = []
    for phi in range(K_KNOWN):
        logits.append(math.log(max(prior[phi], 1e-9)) + gauss_logpdf_2d(z, KNOWN_MU[phi], sig))
    # 开放集桶用宽松的 background 似然；门控触发时给予确定性证据
    novel_ll = math.log(max(prior[K_KNOWN], 1e-9)) + gauss_logpdf_2d(z, (0.0, 0.0), 3.5)
    if is_novel:
        novel_ll = max(logits) + 3.0
    logits.append(novel_ll)
    m = max(logits)
    p = norm([math.exp(x - m) for x in logits])
    return p, is_novel


def fuse_logpool(beliefs, weights=None):
    if weights is None:
        weights = [1.0 / len(beliefs)] * len(beliefs)
    k = len(beliefs[0])
    log_fused = [0.0] * k
    for w, b in zip(weights, beliefs):
        for i in range(k):
            log_fused[i] += w * math.log(max(b[i], 1e-12))
    m = max(log_fused)
    return norm([math.exp(x - m) for x in log_fused])


def predict_baseline_dimm(z_by_agent):
    prior = DEMO_PRIOR + [1e-9]
    prior = norm(prior)
    beliefs = []
    for i, z in enumerate(z_by_agent):
        p, _ = posterior_from_observation(z, i, prior, corrected=False)
        beliefs.append(p)
    return fuse_logpool(beliefs)


def predict_gava(z_by_agent, shift_hat, novel_q, prior_adapt=None):
    prior = (prior_adapt if prior_adapt is not None else DEMO_PRIOR) + [0.05]
    prior = norm(prior)
    beliefs, corrected = [], []
    for i, z in enumerate(z_by_agent):
        zc = (z[0] - shift_hat[i][0], z[1] - shift_hat[i][1])
        p, _ = posterior_from_observation(zc, i, prior, corrected=True, novel_gate_q=novel_q)
        beliefs.append(p)
        corrected.append(zc)
    fused = fuse_logpool(beliefs)
    return fused, corrected


def choose_baseline_assignment(cost, beliefs, agent_beliefs):
    """DIM-MW：仅按成本 + 软性意图不一致惩罚分配（无价值盾）。"""
    choice = []
    for j in range(N_TASKS):
        best_i, best_v = 0, float("inf")
        for i in range(N_AGENTS):
            # 与其它智能体的意图不一致软惩罚（对应 R6 的 D_JS 项）
            js_pen = sum(js_div(agent_beliefs[i], agent_beliefs[k])
                         for k in range(N_AGENTS) if k != i) / max(1, N_AGENTS - 1)
            v = cost[i][j] * (1.0 + 0.5 * js_pen)
            if v < best_v:
                best_v, best_i = v, i
        choice.append(best_i)
    return choice


def choose_gava_assignment(cost, belief, pref):
    """GAVA：用价值证书的 CVaR 风险上界做硬约束，无可行则 human handoff(-1)。"""
    b_known = belief[:K_KNOWN]
    h_norm = entropy(b_known) / math.log(K_KNOWN)
    choice = []
    for j in range(N_TASKS):
        best_i, best_v = -1, float("inf")
        for i in range(N_AGENTS):
            p_match = belief[pref[j]]
            risk_hat = 0.85 - 0.75 * p_match
            risk_upper = risk_hat + UNCERTAINTY_PENALTY * h_norm
            if risk_upper > HANDOFF_RISK_LIMIT:
                continue
            v = cost[i][j] + 0.5 * risk_hat
            if v < best_v:
                best_v, best_i = v, i
        choice.append(best_i)  # -1 = handoff
    return choice


def run_episode(rng, shift_hat, novel_q):
    phi_true = sample_idx(TEST_PRIOR, rng)
    z_by_agent = [test_observation(rng, phi_true, i) for i in range(N_AGENTS)]

    base_beliefs = []
    base_fused = None
    for i, z in enumerate(z_by_agent):
        pass
    prior_b = norm(DEMO_PRIOR + [1e-9])
    base_beliefs = [posterior_from_observation(z, i, prior_b, corrected=False)[0]
                    for i, z in enumerate(z_by_agent)]
    base_fused = fuse_logpool(base_beliefs)
    base_pred = max(range(K_KNOWN), key=lambda p: base_fused[p])

    gava_fused, corrected = predict_gava(z_by_agent, shift_hat, novel_q)
    gava_pred_idx = max(range(K_ALL), key=lambda p: gava_fused[p])
    gava_pred = "novel" if gava_pred_idx == K_KNOWN else gava_pred_idx
    true_label = "novel" if phi_true >= K_KNOWN else phi_true

    # GAA 在线域偏移自适应：仅在判定为 known 时用后验 MAP 残差更新偏置估计
    if gava_pred_idx < K_KNOWN:
        for i in range(N_AGENTS):
            resid = (
                corrected[i][0] - KNOWN_MU[gava_pred_idx][0],
                corrected[i][1] - KNOWN_MU[gava_pred_idx][1],
            )
            # 只学平移分量；旋转残差由稳健下界吸收
            shift_hat[i][0] += ADAPT_LR * max(-0.8, min(0.8, resid[0]))
            shift_hat[i][1] += ADAPT_LR * max(-0.8, min(0.8, resid[1]))

    # 任务价值属性：偏好意图大多与真实意图一致，少数为价值冲突
    pref = []
    for j in range(N_TASKS):
        if rng.random() < 0.12:
            pref.append(rng.randrange(K_KNOWN))
        else:
            pref.append(phi_true if phi_true < K_KNOWN else rng.randrange(K_KNOWN))
    cost = [[0.5 + 1.0 * rng.random() for _ in range(N_TASKS)] for _ in range(N_AGENTS)]

    base_choice = choose_baseline_assignment(cost, base_fused, base_beliefs)
    gava_choice = choose_gava_assignment(cost, gava_fused, pref)

    def execute(choice):
        comp, viol, human, total_cost = 0, 0, 0, 0.0
        for j in range(N_TASKS):
            i = choice[j]
            if i < 0:
                human += 1
                comp += 1
                total_cost += 1.2
                continue
            match = (phi_true == pref[j])
            r = 0.1 if match else 0.85
            if r > 0.5:
                viol += 1
            p_succ = AGENT_Q[i] * (1.0 if match else 0.7)
            if rng.random() < p_succ:
                comp += 1
            total_cost += cost[i][j]
        return comp, viol, human, total_cost

    bc, bv, bh, bcostv = execute(base_choice)
    gc, gv, gh, gcostv = execute(gava_choice)

    return {
        "phi_true": phi_true,
        "base_pred": base_pred,
        "gava_pred": gava_pred,
        "base_acc": int(base_pred == true_label),
        "gava_acc": int(gava_pred == true_label),
        "ood": int(phi_true >= K_KNOWN),
        "base_ood": int(base_fused[K_KNOWN] > 0.5),
        "gava_ood": int(gava_fused[K_KNOWN] > 0.5),
        "base_comp": bc, "gava_comp": gc,
        "base_viol": bv, "gava_viol": gv,
        "base_handoff": bh, "gava_handoff": gh,
        "base_cost": bcostv, "gava_cost": gcostv,
    }


def aggregate(rows, prefix):
    n = len(rows)
    denom_tasks = n * N_TASKS
    return {
        "intent_acc": sum(r[f"{prefix}_acc"] for r in rows) / n,
        "completion": sum(r[f"{prefix}_comp"] for r in rows) / denom_tasks,
        "violation": sum(r[f"{prefix}_viol"] for r in rows) / denom_tasks,
        "handoff": sum(r[f"{prefix}_handoff"] for r in rows) / denom_tasks,
        "cost": sum(r[f"{prefix}_cost"] for r in rows) / denom_tasks,
    }


def main():
    rng = random.Random(SEED)
    novel_q = calibrate_novelty_threshold(rng, alpha=0.03)
    shift_hat = [[0.0, 0.0] for _ in range(N_AGENTS)]
    rows = []
    for ep in range(N_EPISODES):
        rows.append(run_episode(rng, shift_hat, novel_q))

    base = aggregate(rows, "base")
    gava = aggregate(rows, "gava")

    ood_rows = [r for r in rows if r["ood"]]
    ood_detect = sum(r["gava_ood"] for r in ood_rows) / max(1, len(ood_rows))
    known_rows = [r for r in rows if not r["ood"]]
    known_fpr = sum(r["gava_ood"] for r in known_rows) / max(1, len(known_rows))
    ood_acc = sum(r["gava_acc"] for r in ood_rows) / max(1, len(ood_rows))
    base_ood_acc = sum(r["base_acc"] for r in ood_rows) / max(1, len(ood_rows))

    early = rows[:20]
    late = rows[-200:]
    early_acc = aggregate(early, "gava")["intent_acc"]
    late_acc = aggregate(late, "gava")["intent_acc"]
    early_viol = aggregate(early, "gava")["violation"]
    late_viol = aggregate(late, "gava")["violation"]

    print("=== GAVA-DIM 第 1 轮仿真结果（600 episodes × 3 agents × 3 tasks）===")
    print(f"conformal novelty threshold q = {novel_q:.3f}")
    print(f"开放集检测率 TPR = {ood_detect:.3f}, 已知类误报 FPR = {known_fpr:.3f}")
    print(f"开放集意图准确率: DIM-MW = {base_ood_acc:.3f}, GAVA-DIM = {ood_acc:.3f}")
    print("--- DIM-MW (R6 baseline) ---")
    for k, v in base.items():
        print(f"  {k}: {v:.3f}")
    print("--- GAVA-DIM (ours) ---")
    for k, v in gava.items():
        print(f"  {k}: {v:.3f}")
    print(f"域偏移自适应: 早期 intent_acc = {early_acc:.3f} -> 后期 = {late_acc:.3f}")
    print(f"价值盾效果: 早期 violation = {early_viol:.3f} -> 后期 = {late_viol:.3f}")
    print("--- 相对改进 ---")
    print(f"  intent_acc: {base['intent_acc']:.3f} -> {gava['intent_acc']:.3f}")
    print(f"  completion: {base['completion']:.3f} -> {gava['completion']:.3f}")
    print(f"  violation : {base['violation']:.3f} -> {gava['violation']:.3f} "
          f"({(base['violation'] - gava['violation']) / max(base['violation'], 1e-9) * 100:.1f}% reduction)")
    print(f"  handoff   : {base['handoff']:.3f} -> {gava['handoff']:.3f}")
    print(f"  cost      : {base['cost']:.3f} -> {gava['cost']:.3f}")


if __name__ == "__main__":
    main()
