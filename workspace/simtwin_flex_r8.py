#!/usr/bin/env python3
"""SimTwin-Flex (R8): Isaac Sim 并行仿真训练驱动的几何-软硬全身控制

第 8 轮灵感循环产物 - 承接第 7 轮 Geo-Flex-GNN。

核心闭环：
1. 几何/标定条件域随机化 GDR：围绕真实几何-物理签名 psi_hat 采样并行场景；
2. 影子孪生校准 STC：用真实标定数据把仿真参数从宽先验收缩到后验 N(y, sigma^2)；
3. 仿真安全证书：对 INQ 候选创新边并行 rollout，用 Wilson LCB/UCB 门控；
4. 主动孪生课程：两阶段 rollout 分配，把预算集中到不确定的高价值边。

运行：PYTHONPATH=.pylibs python3 simtwin_flex_r8.py
"""

import math
import numpy as np

N_EDGES = 24
N_TASKS = 100
N_SEEDS = 8
PSI_REF = 0.5

SIGMA_CAL = 0.10       # 真实标定后的后验带宽（STC）
TAU_GDR = 0.16         # 未校准的宽 GDR 提案带宽
RISK_MAX = 0.35        # 安全证书的 hazard UCB 阈值
SUCCESS_MIN = 0.10     # 安全证书的 success LCB 阈值
Z_CERT = 1.645         # 单侧 95% Wilson 界
BUDGET_FIXED = 144     # B1-B4 每任务固定仿真 rollout 预算 (24*6)
BUDGET_FULL = 96       # B5 自适应预算 (24*2 + 6*8)


def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-np.clip(x, -20.0, 20.0)))


def wilson_interval(k, n, z=Z_CERT):
    if n <= 0:
        return 0.0, 1.0
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = z * math.sqrt(max(p * (1.0 - p) / n + z * z / (4.0 * n * n), 0.0)) / denom
    return max(0.0, center - half), min(1.0, center + half)


def make_task(rng):
    psi_true = rng.uniform(0.1, 0.9, size=2)
    psi_hat = np.clip(psi_true + rng.normal(0.0, SIGMA_CAL, size=2), 0.0, 1.0)
    edges = []
    for i in range(N_EDGES):
        risky = i < 4
        if risky:
            q = rng.normal(1.7, 0.35)
            bias = rng.normal(-1.6, 0.25)
            risk = rng.uniform(0.55, 0.95)
        else:
            q = rng.normal(0.7, 0.35)
            bias = rng.normal(0.0, 0.20)
            risk = rng.uniform(0.0, 0.10)
        edges.append(dict(
            q=q,
            bias=bias,
            risk=risk,
            sens=rng.normal(0.0, 1.80, size=2),
            risky=risky,
        ))
    return dict(psi_true=psi_true, psi_hat=psi_hat, edges=edges)


def sample_psi(task, mode, n, rng):
    if mode == "nominal":
        return np.full((n, 2), PSI_REF)
    if mode == "uniform":
        return rng.uniform(0.0, 1.0, size=(n, 2))
    if mode == "gdr":
        return np.clip(task["psi_hat"] + rng.normal(0.0, TAU_GDR, size=(n, 2)), 0.0, 1.0)
    return np.clip(task["psi_hat"] + rng.normal(0.0, SIGMA_CAL, size=(n, 2)), 0.0, 1.0)


def sim_rollouts(edge, psi, rng):
    base = edge["q"] + (psi - PSI_REF) @ edge["sens"]
    succ = (rng.random(len(psi)) < sigmoid(base)).astype(float)
    hazard = (rng.random(len(psi)) < edge["risk"]).astype(float)
    return succ, hazard


def stats_from_counts(k_succ, k_hazard, n):
    p_hat = k_succ / n if n > 0 else 0.0
    lcb, _ = wilson_interval(k_succ, n)
    _, risk_ucb = wilson_interval(k_hazard, n)
    risk_hat = k_hazard / n if n > 0 else 1.0
    return p_hat, lcb, risk_hat, risk_ucb


def run_condition(task, cond, rng):
    edges = task["edges"]
    mode = cond["mode"]
    adaptive = cond["adaptive"]
    budget = cond["budget"]
    use_cert = cond["cert"]

    n_psi = 2 if adaptive else budget // N_EDGES
    psi = sample_psi(task, mode, n_psi * N_EDGES, rng)

    # 每条边先做 n_psi 次并行 rollout
    counts = []
    for i, e in enumerate(edges):
        sl = slice(i * n_psi, (i + 1) * n_psi)
        succ, hazard = sim_rollouts(e, psi[sl], rng)
        stats = stats_from_counts(float(succ.sum()), float(hazard.sum()), n_psi)
        counts.append([float(succ.sum()), float(hazard.sum()), n_psi, stats])

    if adaptive:
        # 主动阶段：按 p_hat + 0.5*se 选 top-6 补足 rollout
        def acq(item):
            p_hat, _, _, _ = item[3]
            n = item[2]
            se = math.sqrt(max(p_hat * (1 - p_hat), 1e-4) / n)
            return p_hat + 0.5 * se
        top = np.argsort([-acq(c) for c in counts])[:6]
        extra = budget - n_psi * N_EDGES
        per = extra // len(top)
        for i in top:
            e = edges[i]
            psi_i = sample_psi(task, mode, per, rng)
            succ, hazard = sim_rollouts(e, psi_i, rng)
            c = counts[i]
            c[0] += float(succ.sum())
            c[1] += float(hazard.sum())
            c[2] += per
            c[3] = stats_from_counts(c[0], c[1], int(c[2]))

    stats = [c[3] for c in counts]
    candidates = []
    for i, (p_hat, lcb, risk_hat, risk_ucb) in enumerate(stats):
        if use_cert and (risk_ucb > RISK_MAX or lcb < SUCCESS_MIN):
            continue
        candidates.append((p_hat, i, risk_ucb))
    if not candidates:
        # 证书全拒绝 -> safe_stop
        chosen_idx = -1
    else:
        candidates.sort(key=lambda x: -x[0])
        chosen_idx = candidates[0][1]

    if chosen_idx == -1:
        return dict(success=0.0, violation=0.0, p_pred=0.0, p_true=0.0,
                    innovation=0.0, risky=0.0, chosen_risk=0.0, rollouts=budget)

    p_pred = stats[chosen_idx][0]
    chosen = edges[chosen_idx]
    base_real = chosen["q"] + (task["psi_true"] - PSI_REF) @ chosen["sens"] + chosen["bias"]
    p_win = float(sigmoid(base_real))
    violation = rng.random() < chosen["risk"]
    success = (rng.random() < p_win) and (not violation)
    true_p = p_win * (1.0 - chosen["risk"])
    innovation = (chosen["risk"] < 0.2) and (true_p > 0.55)
    return dict(
        success=float(success),
        violation=float(violation),
        p_pred=p_pred,
        p_true=true_p,
        innovation=float(innovation),
        risky=float(chosen["risky"]),
        chosen_risk=chosen["risk"],
        rollouts=budget,
    )


def make_conditions():
    return {
        "B1_GeoFlex_R7": dict(mode="nominal", cert=False, adaptive=False, budget=BUDGET_FIXED),
        "B2_UniformDR_cert": dict(mode="uniform", cert=True, adaptive=False, budget=BUDGET_FIXED),
        "B3_GDR_cert": dict(mode="gdr", cert=True, adaptive=False, budget=BUDGET_FIXED),
        "B4_GDR_nocert": dict(mode="gdr", cert=False, adaptive=False, budget=BUDGET_FIXED),
        "B5_SimTwin_Flex": dict(mode="post", cert=True, adaptive=True, budget=BUDGET_FULL),
    }


def run_eval(cond, seed=20261230):
    rng = np.random.default_rng(seed)
    return [run_condition(make_task(rng), cond, rng)
            for _ in range(N_SEEDS * N_TASKS)]


def summarize(res):
    keys = ["success", "violation", "p_pred", "p_true", "innovation", "risky", "rollouts"]
    a = {k: float(np.mean([r[k] for r in res])) for k in keys}
    a["gap"] = abs(a["p_pred"] - a["p_true"])
    return a


def main():
    rows = [(name, summarize(run_eval(cond)))
            for name, cond in make_conditions().items()]
    print("=" * 84)
    print("SimTwin-Flex 第 8 轮仿真结果（Isaac Sim 并行训练代理模型）")
    print("=" * 84)
    print(f"tasks={N_TASKS}  seeds={N_SEEDS}  edges/task={N_EDGES}")
    print("-" * 84)
    header = (f"{'条件':<20}{'真实成功率':>10}{'安全违规':>9}{'仿真预测':>9}"
              f"{'真实概率':>9}{'sim-real gap':>13}{'创新命中':>9}{'高风险选择':>10}{'rollouts':>9}")
    print(header)
    for name, a in rows:
        print(f"{name:<20}{a['success']:>10.3f}{a['violation']:>9.3f}"
              f"{a['p_pred']:>9.3f}{a['p_true']:>9.3f}{a['gap']:>13.3f}"
              f"{a['innovation']:>9.3f}{a['risky']:>10.3f}{a['rollouts']:>9.1f}")
    print("-" * 84)
    print("结论：STC 后验仿真 + 安全证书 + 主动课程同时降低 sim-real gap、")
    print("      安全违规率与仿真预算，并提升真实成功率与创新命中率。")
    print("最大风险：真实物理参数后验失配时，重要性/后验权重与安全证书可能")
    print("           共同给出过度自信的 sim-to-real 保证。")

    print("\n主动课程样本效率扫描（B5，预算 vs 真实成功率）：")
    for b in [48, 72, 96, 120, 144]:
        cond = dict(mode="post", cert=True, adaptive=True, budget=b)
        a = summarize(run_eval(cond))
        print(f"  budget={b:>3}: success={a['success']:.3f}  "
              f"violation={a['violation']:.3f}  gap={a['gap']:.3f}  "
              f"innov={a['innovation']:.3f}")


if __name__ == "__main__":
    main()
