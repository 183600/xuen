#!/usr/bin/env python3
"""ArenaMix-Flex (Round 1): 竞赛驱动 + 自适应数据配比的跨任务几何控制

承接 Geo-Flex-GNN (R7)：
1. 机器人竞赛引擎：多控制器在困难几何赛区对抗，胜者轨迹进入 Arena 池，
   败者高误差边界进入 Fail 池，Elo 评分作为课程与对手采样信号。
2. 自适应数据配比引擎：在 Demo / Arena / Fail / Geo 四类数据源上，
   用验证集单步下降增益做指数梯度（Exponentiated Gradient）更新混合权重 π。
3. 沿用 Flexor 软硬混合头（σ 控制刚体线性分支与软体非线性分支）。
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Dict, List, Tuple
import time


# ---------------------------------------------------------------------------
# Synthetic cross-task geometry benchmark
# ---------------------------------------------------------------------------
D = 8
H_TRUE = 12
N_REGIMES = 5
# 任务难度与测试分布：高难度几何（3,4）主导测试集
REGIME_SCALE = np.array([0.35, 0.50, 0.80, 1.20, 1.60])
REGIME_DIFFICULTY = np.array([0.15, 0.30, 0.55, 0.80, 1.00])
TEST_WEIGHTS = np.array([0.0, 0.0, 0.05, 0.45, 0.50])
# 竞赛采样更偏向困难几何（课程）
COMP_WEIGHTS = np.array([0.05, 0.10, 0.20, 0.30, 0.35])


class World:
    def __init__(self, seed: int):
        rng = np.random.default_rng(seed)
        self.rng = rng
        self.W1_true = rng.normal(0, 1.0 / np.sqrt(D), size=(D, H_TRUE))
        self.w2_true = rng.normal(0, 1.0 / np.sqrt(H_TRUE), size=(H_TRUE,))
        self.regime_means = rng.normal(0, 0.6, size=(N_REGIMES, D))

    def sample_x(self, regime: int, n: int, rng: np.random.Generator) -> np.ndarray:
        return self.regime_means[regime] + REGIME_SCALE[regime] * rng.normal(size=(n, D))

    def true_y(self, x: np.ndarray) -> np.ndarray:
        return np.tanh(x @ self.W1_true) @ self.w2_true + 0.35 * np.sin(x[:, 0] * x[:, 1])

    def sample_source(
        self,
        regime_probs: np.ndarray,
        n: int,
        noise: float,
        rng: np.random.Generator,
    ) -> Tuple[np.ndarray, np.ndarray]:
        regimes = rng.choice(N_REGIMES, size=n, p=regime_probs)
        xs = np.empty((n, D))
        for r in range(N_REGIMES):
            idx = np.where(regimes == r)[0]
            if len(idx):
                xs[idx] = self.sample_x(r, len(idx), rng)
        ys = self.true_y(xs) + noise * rng.normal(size=n)
        return xs, ys

    def sample_regime_batch(self, regime: int, n: int, noise: float,
                            rng: np.random.Generator):
        xs = self.sample_x(regime, n, rng)
        ys = self.true_y(xs) + noise * rng.normal(size=n)
        return xs, ys


# ---------------------------------------------------------------------------
# Flexor soft-rigid policy head
# ---------------------------------------------------------------------------
class FlexorNet:
    """y = (1-σ)·rigid_linear(x) + σ·soft_mlp(x)."""

    def __init__(self, sigma: float = 0.3, hidden: int = 20, seed: int = 0):
        rng = np.random.default_rng(seed)
        self.sigma = sigma
        self.hidden = hidden
        self.W1 = rng.normal(0, 0.4, size=(D, hidden))
        self.b1 = np.zeros(hidden)
        self.w2 = rng.normal(0, 0.2, size=(hidden,))
        self.b2 = 0.0
        self.wr = rng.normal(0, 0.2, size=(D,))
        self.br = 0.0

    def params(self) -> Dict[str, np.ndarray]:
        return {
            'W1': self.W1, 'b1': self.b1, 'w2': self.w2, 'b2': self.b2,
            'wr': self.wr, 'br': self.br,
        }

    def copy(self) -> 'FlexorNet':
        m = FlexorNet(sigma=self.sigma, hidden=self.hidden, seed=0)
        m.W1 = self.W1.copy(); m.b1 = self.b1.copy()
        m.w2 = self.w2.copy(); m.b2 = float(self.b2)
        m.wr = self.wr.copy(); m.br = float(self.br)
        return m

    def forward(self, X: np.ndarray, cache: bool = False):
        H = np.tanh(X @ self.W1 + self.b1)
        y_soft = H @ self.w2 + self.b2
        y_rigid = X @ self.wr + self.br
        y = (1.0 - self.sigma) * y_rigid + self.sigma * y_soft
        if cache:
            return y, (X, H, y_soft, y_rigid)
        return y

    def loss_and_grad(self, X: np.ndarray, y: np.ndarray):
        pred, (X, H, y_soft, y_rigid) = self.forward(X, cache=True)
        err = pred - y
        loss = float(np.mean(err ** 2))
        dy = (2.0 / len(X)) * err
        d_soft = self.sigma * dy
        d_rigid = (1.0 - self.sigma) * dy

        g_w2 = H.T @ d_soft
        g_b2 = float(np.sum(d_soft))
        dH = np.outer(d_soft, self.w2)
        dpre = dH * (1.0 - H ** 2)
        g_W1 = X.T @ dpre
        g_b1 = np.sum(dpre, axis=0)
        g_wr = X.T @ d_rigid
        g_br = float(np.sum(d_rigid))
        grads = {
            'W1': g_W1, 'b1': g_b1, 'w2': g_w2, 'b2': g_b2,
            'wr': g_wr, 'br': g_br,
        }
        return loss, grads

    def sgd_step(self, X: np.ndarray, y: np.ndarray, lr: float) -> float:
        loss, grads = self.loss_and_grad(X, y)
        self.W1 -= lr * grads['W1']
        self.b1 -= lr * grads['b1']
        self.w2 -= lr * grads['w2']
        self.b2 -= lr * grads['b2']
        self.wr -= lr * grads['wr']
        self.br -= lr * grads['br']
        return loss

    def eval_loss(self, X: np.ndarray, y: np.ndarray) -> float:
        return float(np.mean((self.forward(X) - y) ** 2))


# ---------------------------------------------------------------------------
# Data pools and adaptive mixture
# ---------------------------------------------------------------------------
@dataclass
class DataPool:
    name: str
    X: np.ndarray
    y: np.ndarray
    noise: float = 0.1
    max_size: int = 6000

    def append(self, X: np.ndarray, y: np.ndarray):
        if len(self.X) == 0:
            self.X, self.y = X.copy(), y.copy()
        else:
            self.X = np.vstack([self.X, X])
            self.y = np.concatenate([self.y, y])
        if len(self.X) > self.max_size:
            keep = len(self.X) - self.max_size
            self.X = self.X[keep:]
            self.y = self.y[keep:]

    def sample(self, n: int, rng: np.random.Generator):
        idx = rng.integers(0, len(self.X), size=n)
        return self.X[idx], self.y[idx]


class AdaptiveMixer:
    """指数梯度更新：π_k ∝ π_k · exp(-η · ΔL_val(θ - η_lr g_k) / c_k)."""

    def __init__(self, n_sources: int, eta: float = 1.5,
                 cost: np.ndarray = None, floor: float = 0.02):
        self.pi = np.ones(n_sources) / n_sources
        self.eta = eta
        self.cost = np.ones(n_sources) if cost is None else cost
        self.floor = floor

    def update(self, model: FlexorNet, pools: List[DataPool],
               X_val: np.ndarray, y_val: np.ndarray,
               rng: np.random.Generator, inner_lr: float = 0.15,
               probe: int = 256):
        base = model.eval_loss(X_val, y_val)
        delta = np.zeros(len(pools))
        for k, pool in enumerate(pools):
            Xk, yk = pool.sample(probe, rng)
            _, grads = model.loss_and_grad(Xk, yk)
            # first-order estimate of validation loss after one SGD step on source k
            m = model.copy()
            for name, g in grads.items():
                setattr(m, name, getattr(m, name) - inner_lr * g)
            delta[k] = m.eval_loss(X_val, y_val) - base
        # 相对验证损失下降 × 成本：越能降低验证损失，权重越大
        base = max(base, 1e-8)
        delta_rel = delta / base
        log_pi = np.log(self.pi + 1e-12) - self.eta * delta_rel / self.cost
        log_pi -= log_pi.max()
        pi = np.exp(log_pi)
        pi /= pi.sum()
        pi = (1.0 - self.floor * len(pools)) * pi + self.floor
        pi /= pi.sum()
        self.pi = pi
        return delta


# ---------------------------------------------------------------------------
# Robot competition engine
# ---------------------------------------------------------------------------
class CompetitiveArena:
    """多控制器对抗：Elo 评分 + 胜者轨迹 / 败者边界数据生成。"""

    def __init__(self, world: World, seed: int, n_competitors: int = 6,
                 sigma: float = 0.3):
        self.world = world
        self.rng = np.random.default_rng(seed + 777)
        self.sigma = sigma
        self.competitors = [
            FlexorNet(sigma=sigma, hidden=20, seed=seed * 100 + i + 1)
            for i in range(n_competitors)
        ]
        self.elo = np.full(n_competitors, 1500.0)
        self.matches = 0
        self.regime_wins = np.zeros(N_REGIMES)

    def _pick_regime(self) -> int:
        # 困难赛区优先，同时按对手平均 Elo 做轻度探索
        return int(self.rng.choice(N_REGIMES, p=COMP_WEIGHTS))

    def run_match(self, arena_pool: DataPool, fail_pool: DataPool):
        n = len(self.competitors)
        i, j = self.rng.choice(n, size=2, replace=False)
        r = self._pick_regime()
        X_probe, y_probe = self.world.sample_regime_batch(r, 128, 0.0, self.rng)
        li = self.competitors[i].eval_loss(X_probe, y_probe)
        lj = self.competitors[j].eval_loss(X_probe, y_probe)
        # 以损失差映射胜率，加入少量随机性
        diff = lj - li
        p_i = 1.0 / (1.0 + np.exp(-diff / 0.08))
        i_wins = self.rng.random() < p_i
        winner, loser = (i, j) if i_wins else (j, i)
        w_loss = min(li, lj)

        # Elo 更新
        expected = 1.0 / (1.0 + 10 ** ((self.elo[loser] - self.elo[winner]) / 400.0))
        self.elo[winner] += 16.0 * (1.0 - expected)
        self.elo[loser] -= 16.0 * (1.0 - expected)
        self.matches += 1
        self.regime_wins[r] += 1

        # 胜者轨迹：低噪声、聚焦当前竞赛赛区 → Arena 池
        Xw, yw = self.world.sample_regime_batch(r, 64, 0.05, self.rng)
        arena_pool.append(Xw, yw)

        # 败者高误差边界：按损失选取前 25% 样本，用真值修正 → Fail 池
        Xl, yl = self.world.sample_regime_batch(r, 128, 0.0, self.rng)
        err = np.abs(self.competitors[loser].forward(Xl) - yl)
        top = np.argsort(err)[-32:]
        yl_noisy = self.world.true_y(Xl[top]) + 0.05 * self.rng.normal(size=len(top))
        fail_pool.append(Xl[top], yl_noisy)

        # 败者向胜者赛区数据做少量自适应（竞赛即训练课程）
        agg_X = np.vstack([Xw, Xl[top]])
        agg_y = np.concatenate([yw, yl_noisy])
        for _ in range(2):
            self.competitors[loser].sgd_step(agg_X, agg_y, lr=0.08)
            self.competitors[winner].sgd_step(agg_X, agg_y, lr=0.05)

        return getattr(self, '_last', None) or {
            'regime': r, 'winner': winner, 'loser': loser,
            'win_loss': w_loss, 'elo_gap': float(abs(self.elo[winner] - self.elo[loser])),
        }


# ---------------------------------------------------------------------------
# Training / evaluation protocol
# ---------------------------------------------------------------------------
def build_static_pools(world: World, seed: int):
    rng = np.random.default_rng(seed + 11)
    demo_p = np.array([0.80, 0.20, 0.00, 0.00, 0.00])
    Xd, yd = world.sample_source(demo_p, 900, 0.05, rng)
    Xg, yg = world.sample_source(np.ones(N_REGIMES) / N_REGIMES, 900, 0.40, rng)
    Xa, ya = world.sample_source(np.ones(N_REGIMES) / N_REGIMES, 300, 0.12, rng)
    Xf, yf = world.sample_source(np.ones(N_REGIMES) / N_REGIMES, 300, 0.20, rng)
    return (
        DataPool('demo', Xd, yd, noise=0.05),
        DataPool('arena', Xa, ya, noise=0.12),
        DataPool('fail', Xf, yf, noise=0.20),
        DataPool('geo', Xg, yg, noise=0.40),
    )


def eval_on_test(model: FlexorNet, world: World, X_test, y_test):
    return model.eval_loss(X_test, y_test)


def make_validation(world: World, seed: int, n: int = 600):
    rng = np.random.default_rng(seed + 23)
    return world.sample_source(TEST_WEIGHTS, n, 0.0, rng)


def run_method(name: str, world: World, seed: int, method: str,
               sigma: float = 0.3, n_iters: int = 55):
    rng = np.random.default_rng(seed + 101)
    pools = list(build_static_pools(world, seed))
    demo, arena_p, fail_p, geo = pools
    X_val, y_val = make_validation(world, seed)
    X_test, y_test = make_validation(world, seed + 5, n=2000)

    model = FlexorNet(sigma=sigma, hidden=20, seed=seed + 5)
    mixer = AdaptiveMixer(4, eta=2.2, cost=np.array([1.0, 1.3, 1.2, 1.1]))
    arena = CompetitiveArena(world, seed=seed, sigma=sigma)

    use_comp = method in ('uniform_comp', 'adapt_comp')
    use_adapt = method in ('adapt_nocomp', 'adapt_comp')

    for it in range(n_iters):
        if use_comp:
            arena.run_match(arena_p, fail_p)
            arena.run_match(arena_p, fail_p)

        if method in ('demo_only',):
            pi = np.array([1.0, 0.0, 0.0, 0.0])
        elif method in ('uniform', 'uniform_comp'):
            pi = np.array([0.25, 0.25, 0.25, 0.25])
        elif method in ('adapt_nocomp', 'adapt_comp'):
            pi = mixer.pi
        else:
            raise ValueError(method)

        # 训练：每轮固定采样 192 条，样本预算一致
        Xb_list, yb_list = [], []
        for k, pool in enumerate(pools):
            nk = rng.multinomial(192, pi)[k]
            if nk > 0:
                Xk, yk = pool.sample(nk, rng)
                Xb_list.append(Xk); yb_list.append(yk)
        if not Xb_list:
            continue
        Xb = np.vstack(Xb_list); yb = np.concatenate(yb_list)
        idx = rng.permutation(len(Xb))
        Xb, yb = Xb[idx], yb[idx]
        for _ in range(4):
            model.sgd_step(Xb, yb, lr=0.08)

        if use_adapt and (it + 1) % 3 == 0:
            mixer.update(model, pools, X_val, y_val, rng, inner_lr=0.15, probe=256)

    # 终态评估
    test_mse = eval_on_test(model, world, X_test, y_test)
    per_regime = []
    rng_t = np.random.default_rng(seed + 99)
    for r in range(N_REGIMES):
        Xr, yr = world.sample_regime_batch(r, 400, 0.0, rng_t)
        per_regime.append(model.eval_loss(Xr, yr))
    return {
        'name': name,
        'test_mse': test_mse,
        'hard_mse': float(np.mean(np.array(per_regime)[3:])),
        'per_regime': per_regime,
        'pi': mixer.pi.copy(),
        'arena_size': len(arena_p.X),
        'fail_size': len(fail_p.X),
        'elo_std': float(np.std(arena.elo)) if arena.matches else 0.0,
        'matches': arena.matches,
    }


def main():
    t0 = time.time()
    methods = [
        ('B1 Demo-only', 'demo_only'),
        ('B2 Uniform (static)', 'uniform'),
        ('B3 Uniform + Comp', 'uniform_comp'),
        ('B4 ArenaMix w/o Comp', 'adapt_nocomp'),
        ('B5 ArenaMix-Flex (ours)', 'adapt_comp'),
    ]
    seeds = [0, 1, 2, 3, 4]
    all_results = {name: [] for name, _ in methods}

    for seed in seeds:
        world = World(seed)
        for name, method in methods:
            res = run_method(name, world, seed, method, sigma=0.3)
            all_results[name].append(res)

    print('=' * 78)
    print('ArenaMix-Flex Simulation (Round 1)  |  sigma=0.3, 5 seeds')
    print('=' * 78)
    print(f"{'Method':<28}{'Test MSE':>16}{'Hard MSE':>16}{'Matches':>9}")
    print('-' * 78)
    for name, _ in methods:
        rs = all_results[name]
        tm = np.mean([r['test_mse'] for r in rs])
        ts = np.std([r['test_mse'] for r in rs])
        hm = np.mean([r['hard_mse'] for r in rs])
        hs = np.std([r['hard_mse'] for r in rs])
        mm = np.mean([r['matches'] for r in rs])
        print(f"{name:<28}{tm:>8.4f} ± {ts:.4f} {hm:>8.4f} ± {hs:.4f} {mm:>9.1f}")

    print('\n' + '=' * 78)
    print('ArenaMix-Flex learned data mixture pi (mean over seeds):')
    names = ['demo', 'arena', 'fail', 'geo']
    for name, _ in methods:
        if 'ArenaMix' in name:
            pis = np.mean([r['pi'] for r in all_results[name]], axis=0)
            print(f"  {name:<28} " + '  '.join(f"{n}={p:.3f}" for n, p in zip(names, pis)))

    print('\nPool growth after competition (seed 0, final):')
    final_comp = all_results['B5 ArenaMix-Flex (ours)'][0]
    print(f"  arena={final_comp['arena_size']}, fail={final_comp['fail_size']}, "
          f"matches={final_comp['matches']}, final Elo std={final_comp['elo_std']:.1f}")

    print('\nSigma ablation (test MSE mean over 5 seeds, adaptive_comp):')
    for sig in (0.0, 0.3, 0.6):
        vals = []
        for seed in seeds:
            world = World(seed)
            r = run_method('abl', world, seed, 'adapt_comp', sigma=sig)
            vals.append(r['test_mse'])
        print(f"  sigma={sig:.1f}: {np.mean(vals):.4f} ± {np.std(vals):.4f}")

    # 单种子示例的 per-regime 误差（提案方法 vs demo-only）
    print('\nPer-regime MSE (seed 0):')
    r_demo = all_results['B1 Demo-only'][0]
    r_ours = all_results['B5 ArenaMix-Flex (ours)'][0]
    print('  regime      : ' + ' '.join(f'R{i}`'.replace('`', ' ') for i in range(N_REGIMES)))
    print('  Demo-only   : ' + ' '.join(f'{v:5.3f}' for v in r_demo['per_regime']))
    print('  ArenaMix    : ' + ' '.join(f'{v:5.3f}' for v in r_ours['per_regime']))

    print(f"\nElapsed: {time.time() - t0:.2f}s")


if __name__ == '__main__':
    main()
