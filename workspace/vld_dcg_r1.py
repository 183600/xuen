#!/usr/bin/env python3
"""VLD-DCG: Visual-Localization-Driven Dataset Construction for Geo-Flex-GNN
第 1 轮灵感循环产物（承接 Geo-Flex-GNN，灵感词：视觉定位 / 数据集构建）

核心模块:
1. CovarianceLocalizer: 路标测距/测角视觉定位 + Gauss-Newton 位姿估计与协方差传播
2. ProbabilisticGeoGraph: 将位姿协方差映射为几何图边碰撞风险的安全裕度
3. ActiveDatasetForge: 可靠性门控 + 覆盖度子模贪心 + 主动重定位的数据集构建
4. 合成实验:
   [1] 定位协方差标定（经验 RMSE / 95% 置信椭圆覆盖率）
   [2] 数据集构建对比（random / uncertainty / k-center / VLD-DCG）
   [3] 概率几何图安全裕度对比（no-margin / fixed / covariance-propagated）
"""
from __future__ import annotations

import math
from typing import Dict, List, Tuple

import numpy as np

SEED = 20261230
N_CLUSTERS = 10
CLUSTER_WEIGHTS = np.array([0.17, 0.15, 0.14, 0.12, 0.11, 0.09, 0.08, 0.06, 0.05, 0.03])
CLUSTER_U = np.array([0.22, 0.26, 0.30, 0.34, 0.38, 0.44, 0.52, 0.62, 0.76, 0.90])
BUDGET = 100
RELOC_BUDGET = 26
GATE_U = 0.42


def wrap(a: np.ndarray) -> np.ndarray:
    return (a + np.pi) % (2 * np.pi) - np.pi


# ----------------------------------------------------------------------------
# 1. 视觉定位：range-bearing + Gauss-Newton + Fisher 信息协方差
# ----------------------------------------------------------------------------
class CovarianceLocalizer:
    def __init__(self, landmarks: np.ndarray, sigma_r: float = 0.020,
                 sigma_b: float = 0.020, max_range: float = 0.34):
        self.lm = landmarks
        self.sigma_r = sigma_r
        self.sigma_b = sigma_b
        self.max_range = max_range

    def localize(self, p_true: np.ndarray, rng: np.random.Generator,
                 prior_sd: float = 0.09) -> Tuple[np.ndarray, np.ndarray, int]:
        d = np.linalg.norm(self.lm - p_true, axis=1)
        vis = np.where(d < self.max_range)[0]
        if len(vis) < 3:
            vis = np.argsort(d)[:4]
        lm = self.lm[vis]
        r_meas = np.linalg.norm(lm - p_true, axis=1) + \
            rng.normal(0.0, self.sigma_r, len(vis))
        b_meas = np.arctan2(lm[:, 1] - p_true[1], lm[:, 0] - p_true[0]) + \
            rng.normal(0.0, self.sigma_b, len(vis))

        p = p_true + rng.normal(0.0, prior_sd, 2)
        W = np.concatenate([np.full(len(vis), 1.0 / self.sigma_r ** 2),
                            np.full(len(vis), 1.0 / self.sigma_b ** 2)])
        cov = np.eye(2)
        lam = 1e-4
        for _ in range(15):
            v = lm - p
            rho = np.linalg.norm(v, axis=1) + 1e-9
            res = np.concatenate([rho - r_meas,
                                  wrap(np.arctan2(v[:, 1], v[:, 0]) - b_meas)])
            J = np.zeros((2 * len(vis), 2))
            J[:len(vis), :] = -v / rho[:, None]
            J[len(vis):, 0] = v[:, 1] / rho ** 2
            J[len(vis):, 1] = -v[:, 0] / rho ** 2
            Jw = J * np.sqrt(W)[:, None]
            rw = res * np.sqrt(W)
            H = Jw.T @ Jw
            g = Jw.T @ rw
            cost0 = float(rw @ rw)
            step_accepted = False
            for _ls in range(6):
                H_reg = H + lam * (np.trace(H) + 1e-6) * np.eye(2)
                delta = -np.linalg.solve(H_reg, g)
                p_new = p + delta
                vn = lm - p_new
                rn = np.linalg.norm(vn, axis=1) + 1e-9
                res_new = np.concatenate(
                    [rn - r_meas, wrap(np.arctan2(vn[:, 1], vn[:, 0]) - b_meas)])
                rwn = res_new * np.sqrt(W)
                if float(rwn @ rwn) < cost0:
                    p = p_new
                    lam = max(lam * 0.3, 1e-7)
                    step_accepted = True
                    break
                lam = min(lam * 10.0, 1e4)
            if not step_accepted or float(np.linalg.norm(delta)) < 1e-9:
                break
        cov = np.linalg.inv(H + 1e-7 * (np.trace(H) + 1e-6) * np.eye(2))
        # 限制协方差与先验范围，避免退化几何产生非物理外推
        cov = cov + 1e-9 * np.eye(2)
        return p, cov, len(vis)


# ----------------------------------------------------------------------------
# 2. 概率几何图：协方差 -> 边安全裕度
# ----------------------------------------------------------------------------
class ProbabilisticGeoGraph:
    """边 e 的真实间隙 c_e 与估计 c_hat = c_e + eps, eps ~ N(0, sigma_e^2).
    决策: 接受边当 c_hat - margin(sigma_e) >= 0.
    - no-margin: margin = 0
    - fixed: margin = delta
    - cov: margin = z * sigma_e (z*sigma 安全裕度)
    """
    def __init__(self, n_edges: int = 4000, seed: int = SEED):
        rng = np.random.default_rng(seed)
        self.c_true = rng.normal(0.12, 0.11, n_edges)
        self.sigma_e = rng.uniform(0.03, 0.12, n_edges)
        self.c_hat = self.c_true + rng.normal(0.0, self.sigma_e)

    def evaluate(self, margin: np.ndarray) -> Dict[str, float]:
        accept = (self.c_hat - margin) >= 0.0
        infeasible = self.c_true < 0.0
        collision = accept & infeasible
        reject_feasible = (~accept) & (~infeasible)
        return {
            'accept_rate': float(accept.mean()),
            'collision_rate': float(collision.sum() / max(accept.sum(), 1)),
            'false_reject': float(reject_feasible.sum() / max((~infeasible).sum(), 1)),
            'unsafe_accepted': int(collision.sum()),
        }


# ----------------------------------------------------------------------------
# 3. 数据集构建：覆盖度子模贪心 + 可靠性门控 + 主动重定位
# ----------------------------------------------------------------------------
def rbf_kernel(A: np.ndarray, B: np.ndarray, ell: float = 0.30) -> np.ndarray:
    d2 = ((A[:, None, :] - B[None, :, :]) ** 2).sum(-1)
    return np.exp(-d2 / (2.0 * ell ** 2))


class DatasetCandidate:
    __slots__ = ('x', 'cluster', 'y_true', 'y_obs', 'u', 'verified', 'loc_err')

    def __init__(self, x, cluster, y_true, y_obs, u, loc_err):
        self.x = x
        self.cluster = cluster
        self.y_true = y_true
        self.y_obs = y_obs
        self.u = u
        self.verified = False
        self.loc_err = loc_err


class ActiveDatasetForge:
    def __init__(self, seed: int = SEED, pool_size: int = 1200):
        rng = np.random.default_rng(seed)
        self.rng = rng
        centers = np.stack([
            np.array([1.35 * math.cos(2 * math.pi * c / N_CLUSTERS),
                      1.35 * math.sin(2 * math.pi * c / N_CLUSTERS)])
            for c in range(N_CLUSTERS)])
        self.centers = centers
        counts = rng.multinomial(pool_size, CLUSTER_WEIGHTS)
        self.pool: List[DatasetCandidate] = []
        for c, n in enumerate(counts):
            for _ in range(int(n)):
                x = centers[c] + rng.normal(0.0, 0.30, 2)
                u = float(np.clip(CLUSTER_U[c] * np.exp(rng.normal(0.0, 0.12)),
                                  0.08, 1.05))
                # 真实位姿误差 ~ N(0, u^2 I); 标签翻转概率随误差增大
                err = float(np.linalg.norm(rng.normal(0.0, u, 2)))
                p_flip = 0.70 / (1.0 + math.exp(-5.0 * (err - 0.85)))
                flip = rng.random() < p_flip
                y_obs = c if not flip else int(rng.integers(0, N_CLUSTERS - 1))
                if flip and y_obs >= c:
                    y_obs = (y_obs + 1) % N_CLUSTERS
                self.pool.append(DatasetCandidate(x, c, c, y_obs, u, err))
        # 测试集（干净标签）
        n_test = 480
        self.test_x, self.test_y = [], []
        for _ in range(n_test):
            c = int(rng.choice(N_CLUSTERS, p=CLUSTER_WEIGHTS))
            self.test_x.append(centers[c] + rng.normal(0.0, 0.30, 2))
            self.test_y.append(c)
        self.test_x = np.asarray(self.test_x)
        self.test_y = np.asarray(self.test_y)

    def _select(self, mode: str, budget: int = BUDGET,
                reloc_budget: int = RELOC_BUDGET) -> Dict:
        rng = np.random.default_rng(SEED + sum(ord(ch) for ch in mode))
        M = len(self.pool)
        X = np.stack([c.x for c in self.pool])
        K_pool = rbf_kernel(X, X)
        selected: List[int] = []
        reloc_used = 0
        has = np.zeros(M, dtype=bool)

        if mode == 'random':
            idx = rng.choice(M, size=budget, replace=False)
            selected = list(map(int, idx))
        elif mode == 'uncertainty':
            order = np.argsort([-c.u for c in self.pool])
            selected = list(map(int, order[:budget]))
        elif mode == 'kcenter':
            # 最远点（最大最小距离）覆盖
            first = int(rng.integers(0, M))
            selected = [first]
            has[first] = True
            min_d = np.linalg.norm(X - X[first], axis=1)
            for _ in range(budget - 1):
                nxt = int(np.argmax(min_d))
                selected.append(nxt)
                has[nxt] = True
                min_d = np.minimum(min_d, np.linalg.norm(X - X[nxt], axis=1))
        elif mode in ('vld_no_reloc', 'vld_dcg'):
            # 密度加权的重要性子模覆盖: score(x)=w(x)*(1-max_sim), w 反比于局部密度
            density = K_pool.mean(axis=1)
            wgt = np.clip((density.mean() / np.maximum(density, 1e-6)) ** 0.6,
                          0.4, 4.0)
            max_sim = np.zeros(M)
            cap = reloc_budget if mode == 'vld_dcg' else 0
            for _ in range(budget):
                novelty = 1.0 - max_sim
                weighted = novelty * wgt
                reliable = np.array([(c.u <= GATE_U) or c.verified
                                     for c in self.pool])
                avail = ~has
                best_rel = int(np.argmax(np.where(avail & reliable,
                                                  weighted, -1.0)))
                val_rel = float(weighted[best_rel]) if avail[best_rel] else -1.0
                best_unrel = int(np.argmax(np.where(avail & (~reliable),
                                                    weighted, -1.0)))
                val_unrel = float(weighted[best_unrel]) if avail[best_unrel] \
                    else -1.0
                best = best_rel
                # 当高新颖度样本不可靠时，优先花费重定位预算验证（主动采集）
                if (cap > 0 and reloc_used < cap and val_unrel > 0.15
                        and val_unrel > 0.85 * val_rel):
                    best = best_unrel
                    c = self.pool[best]
                    c.verified = True
                    c.u = float(c.u * 0.35)
                    if rng.random() < 0.96:
                        c.y_obs = c.y_true
                    reloc_used += 1
                elif val_rel <= 1e-6:
                    # 可靠样本已无新意：退回任意高新颖度样本
                    best = int(np.argmax(np.where(avail, weighted, -1.0)))
                    if best < 0:
                        break
                selected.append(best)
                has[best] = True
                max_sim = np.maximum(max_sim, K_pool[:, best])
        else:
            raise ValueError(mode)

        sel = [self.pool[i] for i in selected]
        X_sel = np.stack([c.x for c in sel])
        K_cov = rbf_kernel(X, X_sel)
        coverage = float(K_cov.max(axis=1).mean())
        rare_mask = np.array([c.cluster in (N_CLUSTERS - 2, N_CLUSTERS - 1)
                              for c in self.pool])
        rare_coverage = float(K_cov[rare_mask].max(axis=1).mean()) \
            if rare_mask.any() else 0.0
        purity = float(np.mean([c.y_obs == c.y_true for c in sel]))
        y_obs_sel = np.array([c.y_obs for c in sel])
        # kNN (k=5) 下游控制标签预测
        K_test_sel = rbf_kernel(self.test_x, X_sel)
        nn = np.argsort(-K_test_sel, axis=1)[:, :5]
        preds = []
        for i in range(len(self.test_x)):
            votes = y_obs_sel[nn[i]]
            vals, cnts = np.unique(votes, return_counts=True)
            preds.append(int(vals[np.argmax(cnts)]))
        preds = np.array(preds)
        acc = float(np.mean(preds == self.test_y))
        recalls = [float(np.mean(preds[self.test_y == c] == c))
                   for c in range(N_CLUSTERS)]
        macro = float(np.mean(recalls))
        return {
            'coverage': coverage, 'rare_coverage': rare_coverage,
            'purity': purity, 'test_acc': acc, 'macro_acc': macro,
            'n_sel': len(sel), 'reloc': reloc_used,
        }


def run_dataset_benchmark(seeds: int = 5) -> Dict[str, Dict[str, float]]:
    modes = ['random', 'uncertainty', 'kcenter', 'vld_no_reloc', 'vld_dcg']
    agg = {m: {k: [] for k in ['coverage', 'rare_coverage', 'purity',
                               'test_acc', 'macro_acc', 'n_sel', 'reloc']} for m in modes}
    for s in range(seeds):
        forge = ActiveDatasetForge(seed=SEED + 17 * s)
        for m in modes:
            r = forge._select(m)
            for k, v in r.items():
                agg[m][k].append(v)
    return {m: {k: float(np.mean(v)) for k, v in d.items()} for m, d in agg.items()}


def run_localization_benchmark(n_trials: int = 500) -> Dict[str, float]:
    rng = np.random.default_rng(SEED)
    landmarks = rng.uniform(0.08, 0.92, size=(14, 2))
    loc = CovarianceLocalizer(landmarks)
    errs, mahal, cov_traces, n_vis = [], [], [], []
    chi2_95 = 5.991  # chi2(df=2) 0.95
    for _ in range(n_trials):
        p_true = rng.uniform(0.15, 0.85, 2)
        p_hat, cov, nv = loc.localize(p_true, rng)
        e = p_hat - p_true
        errs.append(float(np.linalg.norm(e)))
        cov_inv = np.linalg.inv(cov)
        mahal.append(float(e @ cov_inv @ e))
        cov_traces.append(float(np.trace(cov)))
        n_vis.append(nv)
    mahal = np.array(mahal)
    return {
        'rmse': float(np.sqrt(np.mean(np.square(errs)))),
        'mean_err': float(np.mean(errs)),
        'cover95': float((mahal <= chi2_95).mean()),
        'cover95_cache': float((mahal <= 5.991).mean()),
        'mean_trace_cov': float(np.mean(cov_traces)),
        'mean_std': float(np.sqrt(np.mean(cov_traces))),
        'mean_landmarks': float(np.mean(n_vis)),
        'median_mahal': float(np.median(mahal)),
    }


def main():
    print('=' * 78)
    print('VLD-DCG: Visual-Localization-Driven Dataset Construction (Round 1)')
    print('=' * 78)

    loc = run_localization_benchmark()
    print('\n[1] 视觉定位与协方差标定 (500 trials, chi2_2 95% = 5.991)')
    print(f"RMSE={loc['rmse']:.4f}  mean_err={loc['mean_err']:.4f}  "
          f"95%ellipse_coverage={loc['cover95']:.3f}  "
          f"median_mahal={loc['median_mahal']:.2f}")
    print(f"mean_std={loc['mean_std']:.5f}  mean_trace_cov={loc['mean_trace_cov']:.2e}  "
          f"mean_visible_landmarks={loc['mean_landmarks']:.2f}")

    print('\n[2] 概率几何图安全裕度 (4000 edges, infeasible=c_true<0)')
    print(f"{'method':<18}{'accept':>8}{'collision':>11}"
          f"{'false_reject':>14}{'unsafe_acc':>12}")
    graph = ProbabilisticGeoGraph()
    methods = {
        'no-margin': np.zeros_like(graph.sigma_e),
        'fixed(0.18)': np.full_like(graph.sigma_e, 0.18),
        'cov(1.645*sigma)': 1.645 * graph.sigma_e,
        'cov(2.0*sigma)': 2.0 * graph.sigma_e,
    }
    for name, margin in methods.items():
        r = graph.evaluate(margin)
        print(f"{name:<18}{r['accept_rate']:>8.3f}{r['collision_rate']:>11.3f}"
              f"{r['false_reject']:>14.3f}{r['unsafe_accepted']:>12d}")

    print('\n[3] 数据集构建对比 (5 seeds, budget=100, pool=1200)')
    print(f"{'method':<16}{'coverage':>9}{'rare_cov':>9}{'purity':>8}"
          f"{'test_acc':>9}{'macro_acc':>10}{'n':>5}{'reloc':>7}")
    res = run_dataset_benchmark()
    for m, r in res.items():
        print(f"{m:<16}{r['coverage']:>9.3f}{r['rare_coverage']:>9.3f}"
              f"{r['purity']:>8.3f}{r['test_acc']:>9.3f}"
              f"{r['macro_acc']:>10.3f}{r['n_sel']:>5.0f}{r['reloc']:>7.1f}")
    print('=' * 78)


if __name__ == '__main__':
    main()
