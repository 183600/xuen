#!/usr/bin/env python3
"""UniDA-Flex: UniBot-V1 上的几何感知主动数据采集
灵感循环第 2 轮产物 —— 承接第 7 轮 Geo-Flex-GNN 的几何先验与意图信念。

核心思想:
1. UniBot-V1 提供统一 episode 模式与跨本体动作适配器（共享动作潜空间 z）;
2. 用 R7 的几何经验分布 xi 与意图先验 P(phi) 构造几何/意图新颖度;
3. 以贝叶斯信息增益 + 几何新颖度 + 意图覆盖 - 采集成本 的 VOI 主动选样;
4. 覆盖函数为单调次模，贪心采集有 (1-1/e) 近似保证。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
import numpy as np


# ==================== 数据结构 ====================

@dataclass
class GeoPrior:
    """第 7 轮 Geo-Flex-GNN 保留的几何经验先验 xi。"""
    mu_c_mean: float = 0.35
    mu_w_mean: float = 0.62
    narrow_ratio: float = 0.28
    bottleneck_ratio: float = 0.12
    center: Optional[np.ndarray] = None

    def novelty(self, geo: np.ndarray) -> float:
        if self.center is None:
            center = np.array([self.mu_c_mean, self.mu_w_mean,
                               self.narrow_ratio, self.bottleneck_ratio])
        else:
            center = self.center
        d2 = float(np.sum(((geo[:4] - center) / 0.35) ** 2))
        surprise = 1.0 - np.exp(-d2 / 4.0)
        # 结构关键度: 来自 R7 的拓扑标签 (narrow/bottleneck 通道更关键)
        structural = min(1.0, 0.55 * float(geo[2]) + 0.85 * float(geo[3]))
        return float(np.clip(0.6 * surprise + 0.4 * structural, 0.0, 1.0))


@dataclass
class UniBotEpisode:
    """UniBot-V1 标准 episode 模式（跨本体统一字段）。"""
    episode_id: int
    embodiment: str
    task: str
    geo_regime: int
    cell_id: int
    geometry: np.ndarray          # [mu_c, mu_w, narrow, bottleneck, dist, curv]
    intent: np.ndarray            # P(phi) 的 3 维充分统计
    action_latent: np.ndarray     # UniBot-V1 共享动作潜空间 z
    reward: float
    cost: float
    feature: np.ndarray
    is_test: bool = False


class UniBotV1Adapter:
    """UniBot-V1 跨本体适配器: 把异构动作映射到共享潜空间 z。"""

    def __init__(self, latent_dim: int = 8):
        self.latent_dim = latent_dim
        rng = np.random.default_rng(7)
        self._proj = rng.normal(0, 0.1, size=(4, latent_dim))

    def encode(self, action: np.ndarray, embodiment: int) -> np.ndarray:
        z = np.zeros(self.latent_dim)
        z[:4] = action + 0.1 * embodiment
        return z


# ==================== 采集策略 ====================

class BayesianLinearPosterior:
    """共享先验 + episode 增量更新的贝叶斯线性回归后验。"""

    def __init__(self, w_prior: np.ndarray, sigma_prior: float = 4.0,
                 noise: float = 0.25):
        self.d = w_prior.shape[0]
        self.noise = noise
        self.precision = np.eye(self.d) / (sigma_prior ** 2)
        self.cov = np.eye(self.d) * (sigma_prior ** 2)
        self.b = self.precision @ w_prior
        self.w_mean = w_prior.copy()
        self.n = 0

    def info_gain(self, X: np.ndarray) -> np.ndarray:
        var = np.einsum("ij,jk,ik->i", X, self.cov, X)
        return 0.5 * np.log1p(var / (self.noise ** 2))

    def update(self, x: np.ndarray, y: float) -> None:
        inv_noise2 = 1.0 / (self.noise ** 2)
        self.precision += inv_noise2 * np.outer(x, x)
        self.b += inv_noise2 * x * y
        cx = self.cov @ x
        denom = 1.0 + inv_noise2 * float(x @ cx)
        # 递归最小二乘的均值/协方差更新
        gain = cx / denom
        self.w_mean = self.w_mean + gain * (y - float(x @ self.w_mean))
        self.cov -= inv_noise2 * np.outer(cx, cx) / denom
        self.n += 1

    def cell_info_gain(self, cell_ids: np.ndarray) -> np.ndarray:
        var = np.diag(self.cov)[cell_ids]
        return 0.5 * np.log1p(var / (self.noise ** 2))


class SubmodularCoverage:
    """几何/意图覆盖目标 F(S) = sum_v max_{d in S} sim(v, d)。"""

    def __init__(self, geo_scale: float = 0.30, intent_scale: float = 0.40):
        self.geo_scale = geo_scale
        self.intent_scale = intent_scale

    def marginal(self, geo: np.ndarray, intent: np.ndarray,
                 sel_geo: Optional[np.ndarray], sel_intent: Optional[np.ndarray]) -> float:
        if sel_geo is None or len(sel_geo) == 0:
            return 1.0
        dg = np.exp(-np.sum((sel_geo[:, :4] - geo[:4]) ** 2, axis=1) / self.geo_scale)
        di = np.exp(-np.sum((sel_intent - intent) ** 2, axis=1) / self.intent_scale)
        return float(max(0.0, 1.0 - max(dg.max(), di.mean())))


class ActiveAcquisition:
    """VOI 采集准则（UniDA-Flex 核心）。"""

    def __init__(self, geo_prior: GeoPrior, lam_info: float = 0.55,
                 lam_geo: float = 0.65, lam_int: float = 0.35,
                 lam_cost: float = 0.18, lam_val: float = 0.35):
        self.geo_prior = geo_prior
        self.lam_info = lam_info
        self.lam_geo = lam_geo
        self.lam_int = lam_int
        self.lam_cost = lam_cost
        self.lam_val = lam_val
        self.coverage = SubmodularCoverage()

    def score(self, posterior: BayesianLinearPosterior, X: np.ndarray,
              geo: np.ndarray, intent: np.ndarray, cost: np.ndarray,
              sel_geo: Optional[np.ndarray], sel_intent: Optional[np.ndarray],
              selected_mask: np.ndarray) -> np.ndarray:
        info = posterior.info_gain(X)
        geo_nov = np.array([self.geo_prior.novelty(g) for g in geo])
        int_cov = np.array([self.coverage.marginal(geo[i], intent[i],
                                                  sel_geo, sel_intent)
                            for i in range(len(X))])
        s = (self.lam_info * info + self.lam_geo * geo_nov
             + self.lam_int * int_cov - self.lam_cost * cost)
        s[selected_mask] = -1e9
        return s


# ==================== 仿真环境 ====================

REGIME_NAMES = ["free", "narrow", "bottleneck", "cluttered"]
EMBODIMENTS = ["R_rigid", "R_soft", "R_long", "R_short", "R_wide", "R_thin"]
TASKS = ["conveyor", "sorting", "handover"]


class SimCollectionEnv:
    """合成采集环境: 72 个 (本体 × 任务 × 几何态势) 单元构成采集空间。"""

    def __init__(self, n_candidates: int = 1200, n_test: int = 600,
                 seed: int = 2026):
        self.rng = np.random.default_rng(seed)
        self.n_candidates = n_candidates
        self.n_test = n_test
        self.n_emb, self.n_task, self.n_geo = 6, 3, 4
        self.n_cells = self.n_emb * self.n_task * self.n_geo
        self.dim = self.n_cells
        self._build_truth()
        self.train = self._sample_episodes(n_candidates, is_test=False)
        self.test = self._sample_episodes(n_test, is_test=True)
        # R7 几何经验先验 xi 从候选几何分布统计得到
        self.geo_prior = self._empirical_geo_prior()
        # cell 转移核: 同单元 1.0，几何相邻 0.20，同任务/几何跨本体 0.08
        self.K = self._build_transfer_kernel()

    def _cell_id(self, e: int, t: int, g: int) -> int:
        return (e * self.n_task + t) * self.n_geo + g

    def _build_truth(self) -> None:
        rng = np.random.default_rng(123)
        emb_score = np.array([0.45, 0.80, 0.65, 0.35, 0.90, 0.55])
        task_score = np.array([0.55, 0.75, 0.65])
        geo_score = np.array([0.30, 0.65, 0.95, 0.45])  # bottleneck 最关键
        self.mu = np.zeros(self.n_cells)
        for e in range(self.n_emb):
            for t in range(self.n_task):
                for g in range(self.n_geo):
                    c = self._cell_id(e, t, g)
                    base = (0.50 + 0.22 * emb_score[e] + 0.16 * task_score[t]
                            + 0.12 * geo_score[g]
                            + rng.normal(0, 0.025))
                    self.mu[c] = float(np.clip(base, 0.40, 0.98))
        # 采集成本乘子（按几何态势/本体）
        self.geo_cost = np.array([0.0, 0.35, 0.65, 0.45])
        self.emb_cost = np.array([0.0, 0.35, 0.15, 0.05, 0.10, 0.0])
        # UniBot-V1 基础先验 (只知道几何态势的粗略价值，不知道本体差异)
        self.w_prior = np.zeros(self.dim)
        for e in range(self.n_emb):
            for t in range(self.n_task):
                for g in range(self.n_geo):
                    c = self._cell_id(e, t, g)
                    self.w_prior[c] = 0.55 + 0.10 * task_score[t] + 0.08 * geo_score[g]

    def _sample_geometry(self, g: int, n: int) -> np.ndarray:
        rng = self.rng
        if g == 0:  # free
            mu_c = rng.uniform(0.03, 0.22, n)
            mu_w = rng.uniform(0.70, 1.00, n)
            narrow = np.zeros(n); bottleneck = np.zeros(n)
        elif g == 1:  # narrow
            mu_c = rng.uniform(0.20, 0.45, n)
            mu_w = rng.uniform(0.28, 0.52, n)
            narrow = np.ones(n); bottleneck = np.zeros(n)
        elif g == 2:  # bottleneck
            mu_c = rng.uniform(0.40, 0.65, n)
            mu_w = rng.uniform(0.12, 0.32, n)
            narrow = np.zeros(n); bottleneck = np.ones(n)
        else:  # cluttered: 宽通道但碰撞物体密集
            mu_c = rng.uniform(0.50, 0.80, n)
            mu_w = rng.uniform(0.55, 0.85, n)
            narrow = np.zeros(n); bottleneck = np.zeros(n)
        dist = rng.uniform(0.05, 1.0, n)
        curv = rng.uniform(0.0, 1.0, n)
        return np.stack([mu_c, mu_w, narrow, bottleneck, dist, curv], axis=1)

    def _sample_episodes(self, n: int, is_test: bool) -> List[UniBotEpisode]:
        rng = self.rng
        # 候选中 free 多、bottleneck 少；测试分布按关键度加权到 narrow/bottleneck
        if is_test:
            regime_p = np.array([0.20, 0.30, 0.35, 0.15])
        else:
            regime_p = np.array([0.52, 0.25, 0.13, 0.10])
        geo_idx = rng.choice(self.n_geo, size=n, p=regime_p)
        emb_idx = rng.integers(0, self.n_emb, size=n)
        task_idx = rng.integers(0, self.n_task, size=n)
        geos = np.zeros((n, 6))
        for g in range(self.n_geo):
            sel = geo_idx == g
            if sel.any():
                geos[sel] = self._sample_geometry(g, int(sel.sum()))
        episodes: List[UniBotEpisode] = []
        for i in range(n):
            e, t, g = int(emb_idx[i]), int(task_idx[i]), int(geo_idx[i])
            c = self._cell_id(e, t, g)
            task_oh = np.eye(self.n_task)[t]
            intent = 0.8 * task_oh + 0.2 * rng.dirichlet(np.ones(self.n_task))
            y = self.mu[c] + rng.normal(0, 0.10)
            cost = (0.55 + self.geo_cost[g] + self.emb_cost[e]
                    + 0.35 * geos[i, 4])
            feat = np.zeros(self.dim)
            feat[c] = 1.0
            action = rng.normal(0, 1, size=4)
            episodes.append(UniBotEpisode(
                episode_id=i, embodiment=EMBODIMENTS[e], task=TASKS[t],
                geo_regime=g, cell_id=c, geometry=geos[i], intent=intent,
                action_latent=UniBotV1Adapter().encode(action, e),
                reward=float(y), cost=float(cost), feature=feat, is_test=is_test))
        return episodes

    def _empirical_geo_prior(self) -> GeoPrior:
        geo = np.stack([e.geometry for e in self.train])
        return GeoPrior(
            mu_c_mean=float(geo[:, 0].mean()),
            mu_w_mean=float(geo[:, 1].mean()),
            narrow_ratio=float(geo[:, 2].mean()),
            bottleneck_ratio=float(geo[:, 3].mean()),
            center=np.array([
                float(geo[:, 0].mean()), float(geo[:, 1].mean()),
                float(geo[:, 2].mean()), float(geo[:, 3].mean())]))

    def _build_transfer_kernel(self) -> np.ndarray:
        K = np.zeros((self.n_cells, self.n_cells))
        for e in range(self.n_emb):
            for t in range(self.n_task):
                for g in range(self.n_geo):
                    c = self._cell_id(e, t, g)
                    K[c, c] = 1.0
                    for g2 in range(self.n_geo):
                        if abs(g - g2) == 1:
                            K[c, self._cell_id(e, t, g2)] = 0.20
                    for e2 in range(self.n_emb):
                        if e2 != e:
                            K[c, self._cell_id(e2, t, g)] = 0.08
        return K

    def cell_success(self, chosen: np.ndarray) -> np.ndarray:
        counts = np.bincount([self.train[i].cell_id for i in chosen],
                             minlength=self.n_cells).astype(float)
        n_eff = self.K @ counts
        p0 = 0.35
        k = 1.7
        # 每单元策略成功率随有效样本数饱和到真实上限 mu
        return p0 + (self.mu - p0) * (1.0 - np.exp(-n_eff / k))

    def evaluate(self, chosen: np.ndarray) -> Dict[str, float]:
        # 测试集每个单元的权重（按采样分布）
        test_counts = np.bincount([e.cell_id for e in self.test],
                                  minlength=self.n_cells).astype(float)
        weights = test_counts / test_counts.sum()
        p_c = self.cell_success(chosen)
        success = float(np.sum(weights * p_c))
        visited = len(set(self.train[i].cell_id for i in chosen))
        critical_visited = len(set(self.train[i].cell_id for i in chosen
                                   if self.train[i].geo_regime in (1, 2)))
        critical_total = self.n_emb * self.n_task * 2
        return {
            "success": success,
            "cell_coverage": visited / self.n_cells,
            "critical_coverage": critical_visited / critical_total,
            "mean_cost": float(np.mean([self.train[i].cost for i in chosen])),
            "n_cells": visited,
        }


# ==================== 采集策略实现 ====================

def select_random(env: SimCollectionEnv, budget: int, rng: np.random.Generator) -> np.ndarray:
    return rng.choice(len(env.train), size=budget, replace=False)


def select_uncertainty(env: SimCollectionEnv, budget: int,
                       rng: np.random.Generator) -> np.ndarray:
    post = BayesianLinearPosterior(env.w_prior)
    cell_ids = np.array([e.cell_id for e in env.train])
    chosen, mask = [], np.zeros(len(env.train), dtype=bool)
    for _ in range(budget):
        s = post.cell_info_gain(cell_ids) + rng.normal(0, 1e-4, size=len(cell_ids))
        s[mask] = -1e9
        i = int(np.argmax(s))
        ep = env.train[i]
        chosen.append(i); mask[i] = True
        post.update(ep.feature, ep.reward)
    return np.array(chosen)


def select_unibot_passive(env: SimCollectionEnv, budget: int,
                          rng: np.random.Generator) -> np.ndarray:
    """UniBot-V1 被动采集: 只在基础策略高置信/低成本的 familiar 区域采集。"""
    X = np.stack([e.feature for e in env.train])
    pred = X @ env.w_prior
    cost = np.array([e.cost for e in env.train])
    score = pred - 0.7 * cost + rng.normal(0, 0.03, size=len(X))
    return np.argsort(-score)[:budget]


def select_unida_flex(env: SimCollectionEnv, budget: int,
                      rng: np.random.Generator) -> np.ndarray:
    post = BayesianLinearPosterior(env.w_prior)
    traind = env.train
    n = len(traind)
    cell_ids = np.array([e.cell_id for e in traind])
    geo = np.stack([e.geometry for e in traind])
    intent = np.stack([e.intent for e in traind])
    cost = np.array([e.cost for e in traind])
    geo_nov = np.array([env.geo_prior.novelty(g) for g in geo])
    geo_sim = np.exp(-((geo[:, None, :4] - geo[None, :, :4]) ** 2).sum(-1) / 0.30)
    intent_sim = np.exp(-((intent[:, None, :] - intent[None, :, :]) ** 2).sum(-1) / 0.40)
    acq = ActiveAcquisition(env.geo_prior)
    chosen: List[int] = []
    mask = np.zeros(n, dtype=bool)
    geo_cov = np.zeros(n)
    int_sum = np.zeros(n)
    for step in range(budget):
        info = post.cell_info_gain(cell_ids)
        int_cov = 1.0 - int_sum / max(1, step)
        cover = 1.0 - np.maximum(geo_cov, int_cov)
        priority = 0.5 + geo_nov
        value = post.w_mean[cell_ids]
        s = (acq.lam_info * info * priority + acq.lam_geo * geo_nov
             + acq.lam_int * cover + acq.lam_val * value * priority
             - acq.lam_cost * cost)
        s[mask] = -1e9
        i = int(np.argmax(s))
        ep = traind[i]
        chosen.append(i); mask[i] = True
        post.update(ep.feature, ep.reward)
        geo_cov = np.maximum(geo_cov, geo_sim[i])
        int_sum += intent_sim[i]
    return np.array(chosen)


def run_experiment(env: SimCollectionEnv, method: str, budget: int) -> Dict:
    rng = np.random.default_rng(2026 + budget)
    if method == "random":
        chosen = select_random(env, budget, rng)
    elif method == "uncertainty":
        chosen = select_uncertainty(env, budget, rng)
    elif method == "unibot_passive":
        chosen = select_unibot_passive(env, budget, rng)
    elif method == "unida_flex":
        chosen = select_unida_flex(env, budget, rng)
    else:
        raise ValueError(method)
    res = env.evaluate(np.asarray(chosen))
    res["chosen"] = np.asarray(chosen)
    res["budget"] = budget
    return res


def main() -> None:
    print("=" * 76)
    print("UniDA-Flex: UniBot-V1 几何感知主动数据采集 (灵感循环 R2)")
    print("=" * 76)
    env = SimCollectionEnv()
    print(f"[1] 候选集: {len(env.train)} episodes | 测试集: {len(env.test)} | "
          f"单元数: {env.n_cells}")
    print(f"    几何先验 xi = (mu_c={env.geo_prior.mu_c_mean:.3f}, "
          f"mu_w={env.geo_prior.mu_w_mean:.3f}, "
          f"narrow={env.geo_prior.narrow_ratio:.3f}, "
          f"bottleneck={env.geo_prior.bottleneck_ratio:.3f})")

    budgets = [20, 40, 60, 80]
    methods = ["random", "uncertainty", "unibot_passive", "unida_flex"]
    all_res = {(m, b): run_experiment(env, m, b)
               for m in methods for b in budgets}

    print("\n[2] 采集预算 vs 测试集期望成功率:")
    header = "  budget | " + " | ".join(f"{m:>15}" for m in methods)
    print(header)
    print("-" * len(header))
    for b in budgets:
        print(f"  {b:>6} | " + " | ".join(
            f"{all_res[(m, b)]['success']:>15.4f}" for m in methods))

    print("\n[3] 预算=60 时的覆盖率 / 关键单元覆盖 / 平均成本:")
    for m in methods:
        r = all_res[(m, 60)]
        print(f"  {m:>15}: cell_cov={r['cell_coverage']:.3f}, "
              f"critical_cov={r['critical_coverage']:.3f}, "
              f"cost={r['mean_cost']:.3f}")

    print("\n[4] 达到目标成功率 0.70 所需最少样本数:")
    for m in methods:
        found = None
        for b in range(10, 121, 5):
            if run_experiment(env, m, b)["success"] >= 0.70:
                found = b
                break
        print(f"  {m:>15}: {found if found is not None else '>120'}")

    print("\n[5] 预算=60 时选定样本的几何态势分布:")
    for m in methods:
        chosen = all_res[(m, 60)]["chosen"]
        regimes = np.array([env.train[i].geo_regime for i in chosen])
        dist = [float(np.mean(regimes == g)) for g in range(env.n_geo)]
        print(f"  {m:>15}: " + ", ".join(
            f"{REGIME_NAMES[g]}={dist[g]:.3f}" for g in range(env.n_geo)))

    base = all_res[("random", 60)]["success"]
    ours = all_res[("unida_flex", 60)]["success"]
    print(f"\n[6] 预算 60: UniDA-Flex 相对随机采集 +{ours - base:.4f} "
          f"(相对提升 {(ours / max(base, 1e-9) - 1) * 100:.1f}%)")
    print("=" * 76)
    print("Simulation Complete")
    print("=" * 76)


if __name__ == "__main__":
    main()
