#!/usr/bin/env python3
"""QuaD-Flex: 数据质量感知的嵌入式跨任务几何控制
第 8 轮灵感循环产物（承接第 7 轮 Geo-Flex-GNN；灵感词：数据质量 / 嵌入式系统）

核心改动：
1. 数据质量评估器 DQA：从完整性/一致性/新鲜度/精度/多样性五个可观测维度
   估计演示数据质量 Q 与逐样本质量权重 q_d；
2. 质量加权意图信念 QWB：用质量折扣的证据计数替代等权计数，抑制低质量/
   误标演示对先验 P(phi) 的污染，并用先验强度 n0 控制先验-观测平衡；
3. 嵌入式任意时间预算器 EAB：在硬截止期与电池能量双约束下，用贪心
   子模分配选择图粒度、GNN 精度（fp32/int8）、创新挖掘的执行档位；
4. 质量门控降级 QGD：低质量时关闭高风险创新挖掘并切换保守刚体门控，
   低电量/超时前切换安全回退，保证硬实时与安全。

仅依赖 numpy，可复现实验。
"""
from __future__ import annotations

import numpy as np

SEED = 20261230
K = 5
D = 8
N_DEMO = 150
N_EPISODE = 800
DEADLINE_MS = 30.0
BATTERY_J = 135.0
STEPS = 500
Q_LOW = 0.62
N_SEEDS = 3

INTENTS = ["assembly", "transport", "inspection", "sorting", "packaging"]
PRIOR = np.array([0.38, 0.25, 0.16, 0.13, 0.08])


# ----------------------------------------------------------------------------
# 1. 数据质量评估器 DQA
# ----------------------------------------------------------------------------
def knn_agreement(X: np.ndarray, y: np.ndarray, k: int = 7) -> np.ndarray:
    d2 = ((X[:, None, :] - X[None, :, :]) ** 2).sum(-1)
    np.fill_diagonal(d2, np.inf)
    nn = np.argsort(d2, axis=1)[:, :k]
    return (y[nn] == y[:, None]).mean(axis=1)


class DataQualityAssessor:
    """把可观测统计量映射为 [0,1] 质量向量 q=(c,s,f,rho,nu)。"""

    def __init__(self, tau_age: float = 10.0):
        self.tau_age = tau_age

    def assess(self, X: np.ndarray, y: np.ndarray, ages: np.ndarray,
               sensor_noise: float) -> dict:
        counts = np.bincount(y, minlength=K)
        covered = (counts > 0).sum() / K
        balance = counts.min() / max(counts.max(), 1)
        c = float(0.7 * covered + 0.3 * balance)

        agree = knn_agreement(X, y)
        s = float(np.mean(agree))

        f = float(np.mean(np.exp(-ages / self.tau_age)))
        rho = float(1.0 / (1.0 + 2.5 * sensor_noise))

        p = counts / max(len(y), 1)
        ent = -np.sum(p[p > 0] * np.log(p[p > 0])) / np.log(K)
        spread = np.mean(np.linalg.norm(X - X.mean(0), axis=1))
        nu = float(0.5 * ent + 0.5 * np.tanh(spread / 6.0))

        dims = np.array([c, s, f, rho, nu])
        w = np.array([0.18, 0.30, 0.22, 0.15, 0.15])
        Q = float(np.exp(np.sum(w * np.log(np.clip(dims, 1e-3, 1.0)))))

        # 基于类质心间隔的逐样本一致性权重（对类不平衡更稳健）
        cent = np.array([X[y == cls].mean(0) if np.any(y == cls)
                         else X.mean(0) for cls in range(K)])
        dist = np.linalg.norm(X[:, None, :] - cent[None, :, :], axis=2)
        own = dist[np.arange(len(y)), y]
        other = dist.copy()
        other[np.arange(len(y)), y] = np.inf
        margin = other.min(1) - own
        scale = float(np.median(other.min(1))) + 1e-6
        score = np.clip(margin / scale + 0.5, 0.0, 1.5)
        per_demo = Q * np.sqrt(np.clip(score, 0.05, 1.0))
        return dict(c=c, s=s, f=f, rho=rho, nu=nu, Q=Q, per_demo=per_demo)


# ----------------------------------------------------------------------------
# 2. 质量加权意图信念 QWB
# ----------------------------------------------------------------------------
class QualityWeightedBelief:
    def __init__(self, weighted: bool = True, n0: float = 5.0):
        self.weighted = weighted
        self.n0 = n0

    def fit(self, y: np.ndarray, q_d: np.ndarray) -> np.ndarray:
        counts = np.zeros(K)
        for cls in range(K):
            mask = y == cls
            counts[cls] = q_d[mask].sum() if self.weighted else mask.sum()
        if self.weighted and counts.sum() > 0:
            counts = counts * (len(y) / counts.sum())
        prior = (counts + 1.0) / (counts.sum() + K)
        return self.n0 * prior

    def infer(self, alpha_prior: np.ndarray, obs: np.ndarray) -> np.ndarray:
        alpha = alpha_prior + obs + 0.5
        return alpha / alpha.sum()


# ----------------------------------------------------------------------------
# 3. 嵌入式任意时间预算器 EAB
# ----------------------------------------------------------------------------
class EmbeddedBudgeter:
    """模块备选（组内互斥）：
      belief:     信念融合 (3ms, 0.05J), c=0.10
      graph:      fine (8ms, 0.12J, c=0.15) / coarse (4ms, 0.06J, c=0.10)
      gnn:        fp32 (14ms, 0.22J, c=0.15) / int8 (4ms, 0.07J, c=0.145)
      innov:      创新挖掘 (9ms, 0.15J, c=+0.08 (Q>0.6) / +0.02 / -0.06)
    目标：最大化 1 - prod(1-c_i)，成本按 (time/D + energy/B) 归一化。
    """

    def __init__(self):
        self.items = [
            ("belief", "belief", 3.0, 0.05, 0.10),
            ("graph_fine", "graph", 8.0, 0.12, 0.15),
            ("graph_coarse", "graph", 4.0, 0.06, 0.10),
            ("gnn_fp32", "gnn", 14.0, 0.22, 0.15),
            ("gnn_int8", "gnn", 4.0, 0.07, 0.145),
            ("innov", "innov", 9.0, 0.15, 0.08),
        ]

    @staticmethod
    def innov_gain(Q: float) -> float:
        if Q > 0.6:
            return 0.08
        if Q > Q_LOW:
            return 0.02
        return -0.06

    def select(self, Q: float, budget_J: float, latency_ms: float):
        chosen, groups, cov = [], set(), 0.0
        remaining = list(self.items)
        while True:
            best, best_ratio = None, -1.0
            for it in remaining:
                name, group, t, e, c_base = it
                if group in groups or t > latency_ms or e > budget_J:
                    continue
                c = self.innov_gain(Q) if group == "innov" else c_base
                marginal = (1 - cov) * c
                cost = t / DEADLINE_MS + e / max(budget_J, 1e-6)
                ratio = marginal / max(cost, 1e-6)
                if ratio > best_ratio:
                    best, best_ratio = it, ratio
            if best is None or best_ratio <= 0:
                break
            name, group, t, e, c_base = best
            c = self.innov_gain(Q) if group == "innov" else c_base
            chosen.append(name)
            groups.add(group)
            cov = 1 - (1 - cov) * (1 - c)
            latency_ms -= t
            budget_J -= e
            remaining.remove(best)
        return chosen, cov

    def costs(self, chosen):
        t = sum(it[2] for it in self.items if it[0] in chosen)
        e = sum(it[3] for it in self.items if it[0] in chosen)
        return t, e


# ----------------------------------------------------------------------------
# 4. 场景与单方法评测
# ----------------------------------------------------------------------------
SCENARIOS = {
    "clean": dict(noise=0.02, missing=0.00, age=0.5, sensor=0.05),
    "noisy": dict(noise=0.30, missing=0.30, age=2.0, sensor=0.15),
    "stale": dict(noise=0.10, missing=0.10, age=14.0, sensor=0.10),
    "severe": dict(noise=0.45, missing=0.50, age=8.0, sensor=0.30),
}


def make_demo(sc: dict):
    means = np.random.randn(K, D) * 1.8
    true_y = np.random.choice(K, N_DEMO, p=PRIOR)
    X = means[true_y] + np.random.randn(N_DEMO, D) * sc["sensor"]
    flip = np.random.rand(N_DEMO) < sc["noise"]
    y = true_y.copy()
    y[flip] = np.random.randint(0, K, flip.sum())
    keep = np.random.rand(N_DEMO) >= sc["missing"]
    X, y = X[keep], y[keep]
    ages = np.random.exponential(sc["age"], len(y))
    return X, y, ages


def simulate_episodes(dq: dict, sc: dict):
    """生成在线观测并返回 (beliefs, true_intents, prior_tv)。"""
    sc_obs = 2
    ti = np.random.choice(K, N_EPISODE, p=PRIOR)
    r_sig = float(0.45 + 0.30 * dq["rho"])
    obs = np.zeros((N_EPISODE, K))
    for _ in range(sc_obs):
        correct = np.random.rand(N_EPISODE) < r_sig
        sig = np.where(correct, ti, np.random.randint(0, K, N_EPISODE))
        for c in range(K):
            obs[:, c] += (sig == c)
    return ti, obs, r_sig


def eval_belief(method: str, sc: dict, seed: int):
    np.random.seed(seed)
    X, y, ages = make_demo(sc)
    dq = DataQualityAssessor().assess(X, y, ages, sc["sensor"])
    weighted = method not in ("DIM-MW", "Geo-Flex-GNN", "QuaD-noQ")
    qwb = QualityWeightedBelief(weighted=weighted)
    ap = qwb.fit(y, dq["per_demo"])
    prior_hat = ap / ap.sum()
    prior_tv = 0.5 * np.abs(prior_hat - PRIOR).sum()

    ti, obs, _ = simulate_episodes(dq, sc)
    beliefs = np.array([qwb.infer(ap, obs[i]) for i in range(N_EPISODE)])
    acc = float((beliefs.argmax(1) == ti).mean())
    conf = beliefs.max(1)
    corr = beliefs.argmax(1) == ti
    ece = 0.0
    for b in range(10):
        lo, hi = b / 10, (b + 1) / 10
        m = (conf >= lo) & (conf < hi) if b < 9 else (conf >= lo)
        if m.sum():
            ece += m.mean() * abs(corr[m].mean() - conf[m].mean())
    return dq, prior_tv, beliefs, ti, acc, float(ece)


def run_method(method: str, sc: dict, seed: int):
    dq, prior_tv, beliefs, ti, acc, ece = eval_belief(method, sc, seed)
    Q = dq["Q"]
    p_true = beliefs[np.arange(N_EPISODE), ti]

    budgeter = EmbeddedBudgeter()
    battery = BATTERY_J
    remaining_steps = STEPS
    adaptive = method in ("QuaD-Flex", "QuaD-noQ", "QuaD-noEmb")
    tot_energy = tot_lat = 0.0
    deadline_miss = fallback = unsafe = 0
    success_mc = 0.0

    for t in range(STEPS):
        avg_budget = battery / max(remaining_steps, 1)
        if method == "DIM-MW":
            chosen = ["belief", "graph_fine", "gnn_fp32"]
            cov = 0.10 + 0.15 + 0.15
        elif method == "Geo-Flex-GNN":
            chosen = ["belief", "graph_fine", "gnn_fp32", "innov"]
            cov = 0.10 + 0.15 + 0.15 + (0.08 if Q > 0.6 else -0.06)
        elif method in ("QuaD-Flex", "QuaD-noQ"):
            chosen, cov = budgeter.select(Q, max(avg_budget, 0.03), DEADLINE_MS)
        else:  # QuaD-noEmb: 质量加权但无嵌入式预算管理
            chosen = ["belief", "graph_fine", "gnn_fp32"]
            if Q > Q_LOW:
                chosen.append("innov")
            cov = 0.10 + 0.15 + 0.15 + (0.08 if Q > 0.6 else 0.02)

        t_lat, e_use = budgeter.costs(chosen)
        is_fallback = False

        # QGD：低质量门控（关闭高风险创新 + 保守刚体门控）
        low_quality = adaptive and Q < Q_LOW
        if low_quality:
            chosen = [c for c in chosen if c != "innov"]
            cov = min(cov, 0.40)

        # 安全回退：电量不足或严重低质量且无廉价 GNN 档位
        if e_use > battery:
            chosen, cov = ["belief"], 0.10
            t_lat, e_use = budgeter.costs(chosen)
            is_fallback = True
            fallback += 1

        battery -= e_use
        remaining_steps -= 1
        tot_energy += e_use
        tot_lat += t_lat
        miss = t_lat > DEADLINE_MS
        if miss:
            deadline_miss += 1

        has_fine = "graph_fine" in chosen
        has_coarse = "graph_coarse" in chosen
        has_fp32 = "gnn_fp32" in chosen
        has_int8 = "gnn_int8" in chosen
        has_innov = "innov" in chosen

        use_i = t % N_EPISODE
        belief_factor = float(np.clip((p_true[use_i] - 1.0 / K) / (1.0 - 1.0 / K),
                                      0.0, 1.0))
        geom_fid = 1.0 if has_fine else (0.86 if has_coarse else 0.68)
        gnn_fid = 1.0 if has_fp32 else (0.965 if has_int8 else 0.86)
        sigma_eff = 0.0 if low_quality else 0.3
        gate_factor = float(np.clip(1.0 - 1.2 * (sigma_eff - 0.3) ** 2, 0.85, 1.0))

        p = 0.22 + 0.42 * belief_factor + 0.14 * geom_fid + \
            0.11 * gnn_fid + 0.08 * gate_factor
        if has_innov:
            if Q > 0.6:
                p += 0.05
            elif Q > Q_LOW:
                p += 0.01
            else:
                p -= 0.08
                unsafe += 1
        if is_fallback:
            p = min(p, 0.78)
        if miss:
            p *= float(np.exp(-(t_lat - DEADLINE_MS) / DEADLINE_MS))
        p = float(np.clip(p, 0.0, 0.99))
        success_mc += 1.0 if np.random.rand() < p else 0.0

    return dict(
        Q=Q, prior_tv=prior_tv, acc=acc, ece=ece,
        success=success_mc / STEPS,
        miss=deadline_miss / STEPS,
        fallback=fallback / STEPS,
        energy=tot_energy / STEPS,
        latency=tot_lat / STEPS,
        unsafe=unsafe / STEPS,
        battery=battery,
    )


def ablate_quality():
    print("\n### 消融：质量加权信念 QWB 的先验纠偏（噪声率扫描）")
    print(f"{'噪声率':<8}{'等权先验TV':>11}{'质量加权TV':>11}"
          f"{'等权Acc':>10}{'加权Acc':>10}")
    for noise in [0.05, 0.15, 0.30, 0.45]:
        vals = []
        for weighted in [False, True]:
            np.random.seed(SEED)
            sc = dict(noise=noise, missing=0.0, age=1.0, sensor=0.08)
            X, y, ages = make_demo(sc)
            dq = DataQualityAssessor().assess(X, y, ages, sc["sensor"])
            qwb = QualityWeightedBelief(weighted=weighted)
            ap = qwb.fit(y, dq["per_demo"])
            pr = ap / ap.sum()
            tv = 0.5 * np.abs(pr - PRIOR).sum()
            ti, obs, _ = simulate_episodes(dq, sc)
            be = np.array([qwb.infer(ap, obs[i]) for i in range(N_EPISODE)])
            acc = (be.argmax(1) == ti).mean()
            vals.append((tv, acc))
        print(f"{noise:<8.2f}{vals[0][0]:>11.3f}{vals[1][0]:>11.3f}"
              f"{vals[0][1]:>10.3f}{vals[1][1]:>10.3f}")


def main():
    print("=" * 84)
    print("QuaD-Flex Simulation (Round 8) — Data Quality x Embedded Systems")
    print("=" * 84)
    methods = ["DIM-MW", "Geo-Flex-GNN", "QuaD-noQ", "QuaD-noEmb", "QuaD-Flex"]
    for sname, sc in SCENARIOS.items():
        print(f"\n### 场景：{sname}  (noise={sc['noise']}, missing={sc['missing']}, "
              f"age={sc['age']}, sensor={sc['sensor']})")
        print(f"{'方法':<14}{'Q':>6}{'PriorTV':>8}{'Acc':>7}{'Succ':>7}"
              f"{'Miss':>7}{'Fallbk':>8}{'Energy':>8}{'Unsafe':>7}")
        for i, m in enumerate(methods):
            rows = [run_method(m, sc, SEED + s) for s in range(N_SEEDS)]
            avg = {k: float(np.mean([r[k] for r in rows])) for k in rows[0]}
            print(f"{m:<14}{avg['Q']:>6.3f}{avg['prior_tv']:>8.3f}"
                  f"{avg['acc']:>7.3f}{avg['success']:>7.3f}"
                  f"{avg['miss']:>7.3f}{avg['fallback']:>8.3f}"
                  f"{avg['energy']:>8.3f}{avg['unsafe']:>7.3f}")
    ablate_quality()


if __name__ == "__main__":
    main()
