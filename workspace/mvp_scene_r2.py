#!/usr/bin/env python3
"""MVP-Scene: 最小可行场景理解（Minimum Viable Product Scene Understanding）

灵感词：最小可行产品 / 场景理解
承接第 7 轮 Geo-Flex-GNN（几何拓扑图 + Flexor GNN + 创新挖掘），
将场景理解建模为“任务条件下恰好够用的最小场景图（MVSG）”。

核心思想：
1. 把场景理解拆成带观测成本 c_e 的异质场景元素 e（几何/物体/可供性/关系）。
2. 任务条件效用 v_e = u_e - gamma * d_e（信号收益 - 干扰代价）。
3. 用少量验证场景回归出 v_e 的估计 v_hat_e，并按 v_hat_e / c_e 贪心构造 MVSG。
4. MVP 停止准则：累计预测效用达到验证集校准阈值 U*，使验证成功率 >= 1-epsilon。
5. 在线 MVP 验证器：场景分布漂移或预测熵超阈值时，升级到完整场景理解（escalation）。

运行：PYTHONPATH=.pylibs python mvp_scene_r2.py
"""

import numpy as np
import math
from dataclasses import dataclass
from typing import List, Dict, Tuple, Optional

RNG_GLOBAL = 20261230
GAMMA = 0.6            # 干扰惩罚系数
KAPPA = 1.6            # 策略 sigmoid 斜率
M0 = 2.6               # 成功裕度阈值
N_TYPES = 4
TYPE_NAMES = ["geometry", "object", "affordance", "relation"]
TYPE_BASE_COST = np.array([0.55, 1.25, 1.45, 1.05])


@dataclass
class SceneElement:
    idx: int
    etype: int
    cost: float
    u: float          # 真实信号收益
    d: float          # 真实干扰代价
    a_obs: float      # 任务条件场景理解得分（affordance probe）
    g_obs: float      # 几何先验得分（来自 Geo-Flex-GNN 的 xi 先验）
    v: float          # 真实任务条件贡献 = u - GAMMA * d

    def features(self) -> np.ndarray:
        onehot = np.zeros(N_TYPES)
        onehot[self.etype] = 1.0
        a = self.a_obs
        g = self.g_obs
        return np.concatenate([
            onehot,
            np.array([a, g, a * a, abs(g), self.cost / 1.5]),
        ])


def sample_scene(rng: np.random.Generator, n_elems: int = 48) -> List[SceneElement]:
    elems = []
    for i in range(n_elems):
        etype = int(rng.choice(N_TYPES, p=[0.35, 0.25, 0.20, 0.20]))
        cost = float(TYPE_BASE_COST[etype] + rng.uniform(0.15, 0.75))
        latent = rng.choice(3, p=[0.25, 0.25, 0.50])  # 0 signal,1 weak,2 distractor
        if latent == 0:
            u = float(rng.uniform(0.5, 1.3))
            d = float(rng.uniform(0.0, 0.05))
            a = float(u + rng.normal(0, 0.22))
        elif latent == 1:
            u = float(rng.uniform(0.0, 0.2))
            d = float(rng.uniform(0.05, 0.15))
            a = float(u + rng.normal(0.05, 0.15))
        else:
            u = 0.0
            d = float(rng.uniform(0.10, 0.35))
            a = float(rng.normal(0.0, 0.18))
        g = float(0.6 * u - 0.3 * d + rng.normal(0, 0.25))
        v = u - GAMMA * d
        elems.append(SceneElement(i, etype, cost, u, d, a, g, v))
    return elems


def scene_success_margin(elems: List[SceneElement], kept: np.ndarray) -> Tuple[float, float]:
    """给定保留掩码，返回真实裕度与成功概率。"""
    margin = sum((elems[i].u - GAMMA * elems[i].d)
                 for i in np.nonzero(kept)[0])
    p = 1.0 / (1.0 + math.exp(-KAPPA * (margin - M0)))
    return margin, p


class MVPEstimator:
    """用验证场景（少量 rollout / 标注）拟合 v_hat 的岭回归模型。"""

    def __init__(self, lam: float = 0.5):
        self.lam = lam
        self.w: Optional[np.ndarray] = None
        self.U_star: float = 0.0

    def fit(self, val_scenes: List[List[SceneElement]]) -> None:
        X, y = [], []
        for elems in val_scenes:
            for e in elems:
                X.append(e.features())
                y.append(e.v)
        X = np.asarray(X)
        y = np.asarray(y)
        d = X.shape[1]
        A = X.T @ X + self.lam * np.eye(d)
        self.w = np.linalg.solve(A, X.T @ y)
        pred = X @ self.w
        self.r2 = 1.0 - np.sum((y - pred) ** 2) / (np.sum((y - y.mean()) ** 2) + 1e-12)

    def predict_v(self, elems: List[SceneElement]) -> np.ndarray:
        X = np.asarray([e.features() for e in elems])
        return X @ self.w

    def calibrate_threshold(self, val_scenes: List[List[SceneElement]],
                            target_success: float = 0.90) -> None:
        """扫描 U*：验证集上贪心保留直到累计 v_hat >= U*，取满足成功率的次小 U*。"""
        candidates = np.linspace(0.0, 14.0, 141)
        best = None
        for U in candidates:
            probs, costs = [], []
            for elems in val_scenes:
                kept, cost = self.greedy_select(elems, U)
                _, p = scene_success_margin(elems, kept)
                probs.append(p)
                costs.append(cost)
            if np.mean(probs) >= target_success:
                best = U
                break
        self.U_star = float(best if best is not None else candidates[-1])

    def greedy_select(self, elems: List[SceneElement],
                      U_target: Optional[float] = None) -> Tuple[np.ndarray, float]:
        if U_target is None:
            U_target = self.U_star
        vhat = self.predict_v(elems)
        order = np.argsort(-(vhat / np.array([e.cost for e in elems])))
        kept = np.zeros(len(elems), dtype=bool)
        cum = 0.0
        cum_cost = 0.0
        total_cost = sum(e.cost for e in elems)
        for i in order:
            if vhat[i] <= 0:
                continue
            kept[i] = True
            cum += vhat[i]
            cum_cost += elems[i].cost
            if cum >= U_target:
                break
        return kept, cum_cost / total_cost


class GeoPriorSelector:
    """消融基线：只用几何先验 g_obs 排序，阈值同法校准。"""

    def __init__(self):
        self.U_star = 0.0

    def _select(self, elems, U):
        gvals = np.array([e.g_obs for e in elems])
        order = np.argsort(-(gvals / np.array([e.cost for e in elems])))
        kept = np.zeros(len(elems), dtype=bool)
        cum, cum_cost = 0.0, 0.0
        total = sum(e.cost for e in elems)
        for i in order:
            if gvals[i] <= 0:
                continue
            kept[i] = True
            cum += gvals[i]
            cum_cost += elems[i].cost
            if cum >= U:
                break
        return kept, cum_cost / total

    def calibrate(self, val_scenes, target_success=0.90):
        for U in np.linspace(0.0, 10.0, 101):
            ps = [scene_success_margin(s, self._select(s, U)[0])[1] for s in val_scenes]
            if np.mean(ps) >= target_success:
                self.U_star = float(U)
                return
        self.U_star = 10.0

    def select(self, elems):
        return self._select(elems, self.U_star)


def random_matched_cost(rng, elems, target_cost_frac):
    total = sum(e.cost for e in elems)
    order = rng.permutation(len(elems))
    kept = np.zeros(len(elems), dtype=bool)
    cost = 0.0
    for i in order:
        if cost / total >= target_cost_frac:
            break
        kept[i] = True
        cost += elems[i].cost
    return kept, cost / total


def spearman(x: np.ndarray, y: np.ndarray) -> float:
    rx = np.argsort(np.argsort(x)).astype(float)
    ry = np.argsort(np.argsort(y)).astype(float)
    rx -= rx.mean()
    ry -= ry.mean()
    return float((rx @ ry) / (np.linalg.norm(rx) * np.linalg.norm(ry) + 1e-12))


def evaluate_offline(rng):
    print("=" * 68)
    print("MVP-Scene 实验一：最小可行场景图（MVSG）离线剪枝")
    print("=" * 68)
    val_scenes = [sample_scene(rng, 48) for _ in range(120)]
    test_scenes = [sample_scene(rng, 48) for _ in range(200)]

    est = MVPEstimator(lam=0.5)
    est.fit(val_scenes)
    est.calibrate_threshold(val_scenes, target_success=0.90)
    print(f"[校准] 岭回归 R^2 = {est.r2:.3f}，MVP 累计效用阈值 U* = {est.U_star:.2f}")

    # 测试集估计质量
    all_true, all_pred = [], []
    for s in test_scenes:
        all_true.extend([e.v for e in s])
        all_pred.extend(est.predict_v(s))
    rho = spearman(np.asarray(all_true), np.asarray(all_pred))

    geo = GeoPriorSelector()
    geo.calibrate(val_scenes, 0.90)

    rows: Dict[str, List[float]] = {
        "Full scene": [], "Random @careful": [], "Geo-prior MVP": [],
        "MVP-Scene (ours)": [], "Oracle MVSG": [],
    }
    costs: Dict[str, List[float]] = {k: [] for k in rows}
    cards: Dict[str, List[float]] = {k: [] for k in rows}

    # Oracle 选择器：用真实 v 排序，同样扫描阈值
    def oracle_select(s, U):
        order = np.argsort(-(np.array([e.v for e in s]) / np.array([e.cost for e in s])))
        kept = np.zeros(len(s), dtype=bool)
        cum, cc = 0.0, 0.0
        total = sum(e.cost for e in s)
        for i in order:
            if s[i].v <= 0:
                continue
            kept[i] = True
            cum += s[i].v
            cc += s[i].cost
            if cum >= U:
                break
        return kept, cc / total

    U_or = 0.0
    for U in np.linspace(0.0, 14.0, 141):
        ps = [scene_success_margin(s, oracle_select(s, U)[0])[1] for s in val_scenes]
        if np.mean(ps) >= 0.90:
            U_or = float(U)
            break

    for s in test_scenes:
        full_mask = np.ones(len(s), dtype=bool)
        p_full = scene_success_margin(s, full_mask)[1]
        rows["Full scene"].append(p_full)
        costs["Full scene"].append(1.0)
        cards["Full scene"].append(1.0)

        kept, cf = est.greedy_select(s)
        rows["MVP-Scene (ours)"].append(scene_success_margin(s, kept)[1])
        costs["MVP-Scene (ours)"].append(cf)
        cards["MVP-Scene (ours)"].append(kept.mean())

        kept_r, cf_r = random_matched_cost(rng, s, cf)
        rows["Random @careful"].append(scene_success_margin(s, kept_r)[1])
        costs["Random @careful"].append(cf_r)
        cards["Random @careful"].append(kept_r.mean())

        kept_g, cf_g = geo.select(s)
        rows["Geo-prior MVP"].append(scene_success_margin(s, kept_g)[1])
        costs["Geo-prior MVP"].append(cf_g)
        cards["Geo-prior MVP"].append(kept_g.mean())

        kept_o, cf_o = oracle_select(s, U_or)
        rows["Oracle MVSG"].append(scene_success_margin(s, kept_o)[1])
        costs["Oracle MVSG"].append(cf_o)
        cards["Oracle MVSG"].append(kept_o.mean())

    print(f"[估计质量] 测试集 v_hat 与 v 的 Spearman rho = {rho:.3f}")
    print(f"\n{'-'*72}")
    print(f"{'方法':<20}{'成功率':>10}{'感知成本':>12}{'元素保留率':>12}")
    print(f"{'-'*72}")
    summary = {}
    for k in rows:
        sr = float(np.mean(rows[k]))
        co = float(np.mean(costs[k]))
        ca = float(np.mean(cards[k]))
        summary[k] = (sr, co, ca)
        print(f"{k:<20}{sr:>10.4f}{co:>12.4f}{ca:>12.4f}")
    print(f"{'-'*72}")
    return summary, rho, est.U_star, est.r2


def evaluate_online(rng):
    print("\n" + "=" * 68)
    print("MVP-Scene 实验二：在线 MVP 验证器与按需升级（escalation）")
    print("=" * 68)
    val_scenes = [sample_scene(rng, 36) for _ in range(80)]
    est = MVPEstimator(lam=0.5)
    est.fit(val_scenes)
    est.calibrate_threshold(val_scenes, target_success=0.90)

    # 正常场景摘要分布（用于 OOD 检测）
    def summary(s):
        a = np.array([e.a_obs for e in s])
        g = np.array([e.g_obs for e in s])
        return np.array([a.mean(), a.std(), g.mean(), g.std()])

    S_val = np.asarray([summary(s) for s in val_scenes])
    mu0 = S_val.mean(0)
    sd0 = S_val.std(0) + 1e-6
    NOVEL_THRESH = 4.5

    n_episodes, n_steps = 120, 60
    stats = {k: {"succ": [], "cost": []} for k in
             ["Always MVP", "Always Full", "MVP+Verifier (ours)"]}
    escalations = 0
    novel_steps = 0
    verifier_tp = 0

    for _ in range(n_episodes):
        novel_start = int(rng.integers(10, 45))
        for t in range(n_steps):
            s = sample_scene(rng, 36)
            is_novel = novel_start <= t < novel_start + 4

            # MVP 在正常场景上在线构造，成本为 cf
            kept_base, cf = est.greedy_select(s)
            if is_novel:
                novel_steps += 1
                # 分布外新物体/新障碍在 MVP 决策之后才出现（或位于校准支持域外），
                # MVP 保留掩码不覆盖它们，只有升级到完整场景理解才纳入处理。
                kept_mask = kept_base
                for j in range(6):
                    e = s[j]
                    u_new = float(rng.uniform(1.4, 2.4))
                    s.append(SceneElement(
                        idx=len(s), etype=e.etype,
                        cost=float(TYPE_BASE_COST[e.etype] + 0.5),
                        u=u_new, d=0.02,
                        a_obs=float(rng.uniform(2.2, 3.2)),
                        g_obs=float(rng.normal(1.8, 0.4)),
                        v=u_new - GAMMA * 0.02))
                kept = np.concatenate([kept_mask,
                                       np.zeros(len(s) - len(kept_mask), dtype=bool)])
            else:
                kept = kept_base
            p_mvp = scene_success_margin(s, kept)[1]
            p_full = scene_success_margin(s, np.ones(len(s), dtype=bool))[1]

            z = np.abs((summary(s) - mu0) / sd0)
            novelty_score = float(z.max())
            escalate = novelty_score > NOVEL_THRESH
            if escalate:
                escalations += 1
                if is_novel:
                    verifier_tp += 1
            p_ver = p_full if escalate else p_mvp
            c_ver = 1.0 if escalate else cf

            stats["Always MVP"]["succ"].append(p_mvp)
            stats["Always MVP"]["cost"].append(cf)
            stats["Always Full"]["succ"].append(p_full)
            stats["Always Full"]["cost"].append(1.0)
            stats["MVP+Verifier (ours)"]["succ"].append(p_ver)
            stats["MVP+Verifier (ours)"]["cost"].append(c_ver)

    print(f"{'-'*68}")
    print(f"{'方法':<24}{'时间平均成功率':>14}{'平均感知成本':>14}")
    print(f"{'-'*68}")
    out = {}
    for k, v in stats.items():
        sr = float(np.mean(v["succ"]))
        co = float(np.mean(v["cost"]))
        out[k] = (sr, co)
        print(f"{k:<24}{sr:>14.4f}{co:>14.4f}")
    print(f"{'-'*68}")
    recall = verifier_tp / max(novel_steps, 1)
    print(f"新颖事件步占比 = {novel_steps/(n_episodes*n_steps):.3f}，"
          f"升级步占比 = {escalations/(n_episodes*n_steps):.3f}，"
          f"新颖召回率 = {recall:.3f}")
    return out


if __name__ == "__main__":
    rng = np.random.default_rng(RNG_GLOBAL)
    evaluate_offline(rng)
    evaluate_online(rng)
