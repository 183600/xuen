#!/usr/bin/env python3
"""DFV-CF (Competitive Frugal DFV): 比赛策略 + 低成本方案驱动的 DFV.

承接 DFV-SR（可扩展技术路线图），引入灵感词「比赛策略」与「低成本方案」：
1. CostModel          : 多维成本（推理/数据/参数/存储/现场评测）与成本效能
2. CascadePolicy      : 低成本级联 / 早退门控（cheap path -> full path）
3. CostAwareAcquisitor: 成本感知主动数据获取（真实/合成/伪标签的每美元有效数据）
4. AdversarialTournament: 预算约束下的淘汰赛 / 对抗隐藏场景 / 成本感知选择
5. evaluate()         : 级联阈值扫描、主动数据成本、淘汰赛协议对比、预算扫描

运行:
  PYTHONPATH=.pylibs python3 competitive_frugal_dfv_r2.py
"""
from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Dict, List, Tuple
import numpy as np

SEED = 20261230
DEADLINE_MS = 15.0
LAMBDA_COST = 0.15          # utility = worst-case success - lambda * route_cost
N_EVAL_BUDGET = 16.0        # 每轮选拔赛的评测预算（成本单位）
N_SEEDS = 40

SCENARIOS = ["nominal", "lowlight", "clutter", "new_morph", "vocab_shift"]
SCENARIO_CN = dict(nominal="标称", lowlight="弱光", clutter="杂乱",
                   new_morph="新本体", vocab_shift="词表漂移")

# 候选方案（竞赛中的参赛者）：各场景成功率 + 部署成本（相对 Full DFV-SR = 1.0）
ARMS: List[Dict] = [
    dict(name="A0 Full DFV-SR", cost=1.00,
         succ=[0.900, 0.860, 0.850, 0.845, 0.845]),
    dict(name="A1 Frugal DFV-CF", cost=0.30,
         succ=[0.885, 0.860, 0.845, 0.838, 0.835]),
    dict(name="A2 Tiny (no cascade)", cost=0.10,
         succ=[0.800, 0.740, 0.700, 0.670, 0.660]),
    dict(name="A3 Mid dense", cost=0.55,
         succ=[0.865, 0.810, 0.790, 0.780, 0.770]),
    dict(name="A4 Gate-overfit", cost=0.28,
         succ=[0.970, 0.960, 0.950, 0.720, 0.700]),
    dict(name="A5 Balanced adapters", cost=0.40,
         succ=[0.850, 0.828, 0.812, 0.800, 0.795]),
    dict(name="A6 Semi-frugal", cost=0.22,
         succ=[0.860, 0.790, 0.765, 0.750, 0.745]),
    dict(name="A7 Random-scale", cost=0.08,
         succ=[0.760, 0.720, 0.700, 0.680, 0.670]),
]
SEEN = [0, 1, 2]            # 便宜代理可测的已见场景
HIDDEN = [3, 4]             # 只由昂贵盲测/现场验证覆盖的隐藏场景


def utility(row: np.ndarray, cost: float, lam: float = LAMBDA_COST) -> float:
    return float(np.min(row) - lam * cost)


def oracle() -> Tuple[int, float]:
    vals = [utility(np.array(a["succ"]), a["cost"]) for a in ARMS]
    i = int(np.argmax(vals))
    return i, vals[i]


# ---------------------------------------------------------------- 1. Cascade
def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-x))


def evaluate_cascade(seed: int = SEED, n_inst: int = 40000) -> Dict:
    """低成本级联：cheap path 处理简单样本，门控把难样本升级到 full path."""
    rng = np.random.default_rng(seed)
    z = rng.normal(0.0, 1.0, n_inst)            # 越大越难
    L_FULL = 11.42                               # ms, DFV-SR 全流程
    L_CHEAP = 3.60                               # ms, 1-step 蒸馏 + 量化 + 小主干
    C_FULL, C_CHEAP = 1.00, 0.35                 # 归一化每任务成本

    a_f, k_f = 2.197, 1.10                       # full: 均值约 0.860
    a_c, k_c = 1.75, 1.50                        # cheap: 均值约 0.780
    s_f = sigmoid(a_f - k_f * z)
    s_c = sigmoid(a_c - k_c * z)
    z_hat = z + rng.normal(0.0, 0.55, n_inst)   # 门控置信度带噪
    u_c = rng.random(n_inst)
    u_f = rng.random(n_inst)
    win_f = u_f < s_f
    win_c = u_c < s_c

    a_c2, k_c2 = 2.02, 1.25                      # 蒸馏后的廉价路径更强
    s_c2 = sigmoid(a_c2 - k_c2 * z)
    win_c2 = rng.random(n_inst) < s_c2

    def run(thr: float, use_cheap: bool = True, use_full: bool = True,
            cheap_wins=None):
        cw = win_c if cheap_wins is None else cheap_wins
        if not use_cheap:
            escalate = np.ones(n_inst, dtype=bool)
        elif not use_full:
            escalate = np.zeros(n_inst, dtype=bool)
        else:
            escalate = z_hat > thr
        success = np.where(escalate, win_f, cw)
        lat = np.where(escalate, L_FULL, L_CHEAP)
        cost = np.where(escalate, C_FULL, C_CHEAP)
        return dict(
            success=float(success.mean()),
            cheap_share=float((~escalate).mean()),
            latency=float(lat.mean()),
            p95=float(np.percentile(lat, 95)),
            cost=float(cost.mean()),
            viol=float((lat > DEADLINE_MS).mean()),
            eff=float(success.mean() / cost.mean()),
        )

    full = run(0.0, use_cheap=False)
    target = full["success"] - 0.010

    def tune(cheap_wins=None):
        best = None
        for thr in np.linspace(-0.5, 2.0, 51):
            r = run(thr, cheap_wins=cheap_wins)
            if r["success"] >= target and (best is None or r["cost"] < best[1]["cost"]):
                best = (float(thr), r)
        return best

    thr_star, casc = tune(win_c)
    thr_d, distill = tune(win_c2)

    return dict(full=full, always_cheap=run(0.0, use_full=False),
                cascade=casc, distill=distill, thr=thr_star, thr_d=thr_d)


# ------------------------------------------------------- 2. Active acquisition
EXPONENTS = dict(alpha=0.34, beta=0.28, gamma=0.45, delta=0.52)
TRUE_ZERO = dict(eps=0.030, a=0.32, b=0.30, c=0.12, d=0.07)


def evaluate_acquisition() -> Dict:
    """用缩放律反解：达到目标 Zero-Shot 所需的 D_eff 与真实花费."""
    p = TRUE_ZERO
    fixed = p["eps"] + p["a"] * 192 ** (-0.34) \
        + p["c"] * 16 ** (-0.45) + p["d"] * 8 ** (-0.52)
    target_s = 0.810
    rem = (1.0 - target_s) - fixed
    d_need = (p["b"] / max(rem, 1e-9)) ** (1.0 / 0.28)
    # 每美元有效数据量（相对均匀真实采样的效率）
    eff = {
        "Uniform real demos": 1.00,
        "Active real demos": 1.75,
        "Active + synthetic/pseudo": 2.60,
    }
    rows = []
    for name, e in eff.items():
        real_share = 1.0 if name != "Active + synthetic/pseudo" else 0.35
        rows.append(dict(name=name, eff=e, budget=d_need / e,
                         real_samples=(d_need / e) * real_share))
    base = rows[0]["budget"]
    for r in rows:
        r["saving"] = 1.0 - r["budget"] / base
    return dict(d_needed=float(d_need), rows=rows)


# ------------------------------------------------------- 3. Tournament
def loud_blind(arm: Dict, rng, sigma: float = 0.02) -> np.ndarray:
    return np.clip(np.array(arm["succ"], dtype=float)
                   + rng.normal(0.0, sigma, len(SCENARIOS)), 0.0, 1.0)


def loud_proxy(arm: Dict, rng, sigma: float = 0.025) -> float:
    s = SEEN[int(rng.integers(len(SEEN)))]
    return float(np.clip(arm["succ"][s] + rng.normal(0.0, sigma), 0.0, 1.0))


def select_arm(protocol: str, rng, budget: float = N_EVAL_BUDGET) -> Tuple[int, float]:
    """返回 (被选中的 arm 索引, 实际消耗的评测成本)."""
    k = len(ARMS)
    if protocol == "static_roadmap":
        return 0, 6.0
    if protocol == "random":
        return int(rng.integers(k)), 0.0
    if protocol == "greedy_nominal":
        # 把预算全部花在便宜的已见场景代理上，选代理均值最高者
        sums = np.zeros(k)
        cnts = np.zeros(k)
        cost = 0.0
        c_proxy = 0.25
        n_iter = int(budget / c_proxy)
        for _ in range(n_iter):
            a = int(rng.integers(k))
            sums[a] += loud_proxy(ARMS[a], rng)
            cnts[a] += 1
            cost += c_proxy
        mean = sums / np.maximum(cnts, 1)
        return int(np.argmax(mean)), cost
    if protocol == "uniform":
        # 预算均分给所有参赛者做盲测，按经验均值（非最坏情形）选择
        c_blind = 2.0
        per_arm = int(budget / (c_blind * k))
        per_arm = max(per_arm, 1)
        est = []
        cost = 0.0
        for a in range(k):
            acc = np.zeros(len(SCENARIOS))
            for _ in range(per_arm):
                acc += loud_blind(ARMS[a], rng)
                cost += c_blind
            est.append(acc.mean() / per_arm)
        return int(np.argmax(est)), cost

    # 以下为分阶段淘汰赛（cost_blind_sh / proposed）
    c_proxy, c_blind = 0.25, 2.0
    cost = 0.0
    # Stage 1: 便宜代理筛选（按预算自适应），保留前一半
    stage1_budget = min(4.0, 0.35 * budget)
    n_proxy_each = max(1, int(stage1_budget / (k * c_proxy)))
    seen_scores = []
    for a in range(k):
        vals = [loud_proxy(ARMS[a], rng) for _ in range(n_proxy_each)]
        seen_scores.append(float(np.mean(vals)))
        cost += c_proxy * n_proxy_each
    ranked = list(np.argsort(seen_scores)[::-1])
    survivors = ranked[:max(k // 2, 2)]

    # Stage 2: 昂贵盲测 survivors（受剩余预算约束），估计最坏场景并做 LCB
    remaining = budget - cost
    n_surv = int(max(1, min(len(survivors), remaining // c_blind)))
    if remaining < c_blind:
        return int(ranked[0]), cost           # 预算不足，退化为代理最优
    survivors = survivors[:n_surv]
    est_robust: Dict[int, float] = {}
    for a in survivors:
        vec = loud_blind(ARMS[a], rng)
        cost += c_blind
        worst_lcb = float(np.min(vec) - 0.02)
        if protocol == "cost_blind_sh":
            score = worst_lcb                       # 忽略部署成本
        else:                                       # proposed: 成本感知效用
            score = worst_lcb - LAMBDA_COST * ARMS[a]["cost"]
        est_robust[a] = score
    best_a = max(est_robust, key=est_robust.get)

    # Stage 3: proposed 的预算感知提前停止；边际足够大则不再花预算确认
    if protocol == "proposed" and len(est_robust) >= 2:
        ordered = sorted(est_robust, key=est_robust.get, reverse=True)
        margin = est_robust[ordered[0]] - est_robust[ordered[1]]
        if margin < 0.03 and budget - cost >= 2 * c_blind:
            acc = {}
            for a in ordered[:2]:
                vec = loud_blind(ARMS[a], rng)
                cost += c_blind
                acc[a] = float(np.min(vec) - 0.02) - LAMBDA_COST * ARMS[a]["cost"]
            best_a = max(acc, key=acc.get)
    return int(best_a), cost


def shifted_success(row: np.ndarray) -> float:
    # 现场分布向隐藏场景漂移：已见 0.25 + 隐藏 0.75
    w_seen = 0.25 / len(SEEN)
    w_hid = 0.75 / len(HIDDEN)
    return float(sum(row[s] * w_seen for s in SEEN)
                 + sum(row[s] * w_hid for s in HIDDEN))


def evaluate_tournament() -> Dict:
    oi, ou = oracle()
    protocols = ["static_roadmap", "greedy_nominal", "uniform",
                 "cost_blind_sh", "proposed", "random"]
    res = {}
    for p in protocols:
        chosen, utils, worsts, shifteds, eval_costs, regrets = [], [], [], [], [], []
        for s in range(N_SEEDS):
            pid = {"static_roadmap": 1, "greedy_nominal": 2, "uniform": 3,
                   "cost_blind_sh": 4, "proposed": 5, "random": 6}[p]
            rng = np.random.default_rng(SEED + 1000 * s + pid * 37)
            a, c = select_arm(p, rng)
            row = np.array(ARMS[a]["succ"])
            u = utility(row, ARMS[a]["cost"])
            chosen.append(a)
            utils.append(u)
            worsts.append(float(np.min(row)))
            shifteds.append(shifted_success(row))
            eval_costs.append(c)
            regrets.append(ou - u)
        res[p] = dict(
            chosen=chosen,
            chosen_mode=int(np.bincount(chosen, minlength=len(ARMS)).argmax()),
            hit_oracle=float(np.mean(np.array(chosen) == oi)),
            worst=float(np.mean(worsts)),
            shifted=float(np.mean(shifteds)),
            utility=float(np.mean(utils)),
            regret=float(np.mean(regrets)),
            eval_cost=float(np.mean(eval_costs)),
        )
    return dict(oracle=(oi, ou), res=res)


def budget_sweep() -> List[Tuple[float, float, float, float]]:
    rows = []
    for B in [4.0, 8.0, 12.0, 16.0, 24.0]:
        out = {}
        for p in ["uniform", "proposed"]:
            us, cs = [], []
            for s in range(20):
                rng = np.random.default_rng(SEED + 31 * s + int(B * 7))
                a, c = select_arm(p, rng, budget=B)
                us.append(utility(np.array(ARMS[a]["succ"]), ARMS[a]["cost"]))
                cs.append(c)
            out[p] = (float(np.mean(us)), float(np.mean(cs)))
        rows.append((B, out["uniform"][0], out["proposed"][0], out["proposed"][1]))
    return rows


# ---------------------------------------------------------------- reporting
def main():
    line = "=" * 88
    print(line)
    print("Competitive Frugal DFV (DFV-CF): 比赛策略 + 低成本方案")
    print(line)
    print(f"seed={SEED} | deadline={DEADLINE_MS}ms | lambda_cost={LAMBDA_COST} "
          f"| eval_budget={N_EVAL_BUDGET} | seeds={N_SEEDS}")

    cas = evaluate_cascade()
    print("\n[1] 低成本级联 / 早退门控（40k 任务实例，门控带噪）")
    print(f"  tuned thresholds: cascade tau*={cas['thr']:.3f}, "
          f"distill tau*={cas['thr_d']:.3f}")
    print(f"{'Config':<28}{'Succ':>8}{'Cheap%':>8}{'Lat(ms)':>9}"
          f"{'P95(ms)':>9}{'Cost':>7}{'Succ/$':>8}")
    print("-" * 77)
    cfg = [
        ("Always full (DFV-SR)", cas["full"]),
        ("Always cheap", cas["always_cheap"]),
        ("Cascade (tuned)", cas["cascade"]),
        ("Cascade + distill (CF)", cas["distill"]),
    ]
    for name, r in cfg:
        print(f"{name:<28}{r['success']:>8.4f}{r['cheap_share']*100:>7.1f}%"
              f"{r['latency']:>9.2f}{r['p95']:>9.2f}{r['cost']:>7.3f}"
              f"{r['eff']:>8.3f}")

    acq = evaluate_acquisition()
    print("\n[2] 成本感知主动数据获取（目标 Zero-Shot=0.810，N=192,M=16,E=8）")
    print(f"  所需有效数据 D_eff = {acq['d_needed']:.1f}")
    print(f"{'Strategy':<30}{'Eff/$':>8}{'Budget':>10}{'RealDemos':>11}{'Saving':>9}")
    print("-" * 68)
    for r in acq["rows"]:
        print(f"{r['name']:<30}{r['eff']:>8.2f}{r['budget']:>10.1f}"
              f"{r['real_samples']:>11.1f}{r['saving']*100:>8.1f}%")

    tour = evaluate_tournament()
    oi, ou = tour["oracle"]
    print("\n[3] 对抗淘汰赛：预算约束下从 8 个候选方案中选拔")
    print(f"  Oracle: {ARMS[oi]['name']}  (worst={min(ARMS[oi]['succ']):.3f}, "
          f"cost={ARMS[oi]['cost']:.2f}, utility={ou:.3f})")
    print(f"{'Protocol':<20}{'Chosen(modal)':<24}{'Worst':>7}{'Shift':>7}"
          f"{'Utility':>8}{'Regret':>8}{'EvalCost':>9}{'HitOracle':>10}")
    print("-" * 93)
    label = {
        "static_roadmap": "Static roadmap",
        "greedy_nominal": "Greedy nominal",
        "uniform": "Uniform alloc",
        "cost_blind_sh": "Cost-blind SH",
        "proposed": "DFV-CF proposed",
        "random": "Random",
    }
    for p in ["static_roadmap", "greedy_nominal", "uniform",
              "cost_blind_sh", "proposed", "random"]:
        r = tour["res"][p]
        print(f"{label[p]:<20}{ARMS[r['chosen_mode']]['name']:<24}"
              f"{r['worst']:>7.3f}{r['shifted']:>7.3f}{r['utility']:>8.3f}"
              f"{r['regret']:>8.3f}{r['eval_cost']:>9.2f}"
              f"{r['hit_oracle']*100:>9.1f}%")

    print("\n[4] 评测预算扫描（utility, 20 seeds）")
    print(f"{'Budget':>8}{'Uniform U':>12}{'Proposed U':>12}{'ProposedCost':>14}")
    print("-" * 46)
    for B, uu, pu, pc in budget_sweep():
        print(f"{B:>8.1f}{uu:>12.3f}{pu:>12.3f}{pc:>14.2f}")

    # synthesis
    c = cas["distill"]
    f = cas["full"]
    print("\n[Key takeaways]")
    print(f"  - Cascade+distill: success {c['success']:.4f} vs full {f['success']:.4f}, "
          f"latency {c['latency']:.2f}ms vs {f['latency']:.2f}ms, "
          f"cost {c['cost']:.3f} vs {f['cost']:.3f}, success/$ {c['eff']:.2f} vs {f['eff']:.2f}")
    print(f"  - Active + synthetic data cuts acquisition budget by "
          f"{acq['rows'][-1]['saving']*100:.1f}% to reach the same target")
    rp = tour["res"]["proposed"]
    ru = tour["res"]["uniform"]
    rg = tour["res"]["greedy_nominal"]
    print(f"  - Proposed utility={rp['utility']:.3f} (cost {rp['eval_cost']:.1f}), "
          f"uniform={ru['utility']:.3f} (cost {ru['eval_cost']:.1f}), "
          f"greedy-nominal={rg['utility']:.3f}")
    print(f"  - Proposed hits oracle arm in {rp['hit_oracle']*100:.0f}% runs; "
          f"greedy-nominal worst-case={rg['worst']:.3f}")


if __name__ == "__main__":
    main()
