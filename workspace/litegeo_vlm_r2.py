#!/usr/bin/env python3
"""LiteGeo-VLM (Round 2): 多模态大模型蒸馏 + 轻量化几何控制

承接 Geo-Flex-GNN (R7) 与 ArenaMix-Flex (R1)。

核心：
1. 离线多模态大模型教师（宽 MLP 近似 VLM）融合几何特征 g、语言指令 l、
   视觉语义可供性 s，为海量无标注池产出软标签与语义伪标签。
2. 轻量学生 LiteGeoStudent：低秩语义适配 + 小隐层 Flexor 主干 + INT8 量化，
   参数量约为教师的 1/40，在线不调用教师。
3. 级联升级：两个轻量学生的预测分歧作为不确定性，仅对超出校准阈值的样本
   在有限预算（10%）内升级调用教师，兼顾常态轻量与极端几何（OOD）鲁棒。
4. 消融：语义 token 剪枝（保留视觉 k 维）对精度/带宽的影响。
"""

import numpy as np
from typing import List, Dict, Tuple
import time


D_GEO = 8
D_LANG = 4
D_VIS = 8
D_MM = D_GEO + D_LANG + D_VIS
N_REGIMES = 5
REGIME_SCALE = np.array([0.35, 0.50, 0.80, 1.20, 1.60])
TEST_WEIGHTS = np.array([0.00, 0.00, 0.05, 0.45, 0.50])
OOD_WEIGHTS = np.array([0.00, 0.00, 0.00, 0.05, 0.95])


class MMWorld:
    def __init__(self, seed: int):
        rng = np.random.default_rng(seed)
        self.Wg = rng.normal(0, 1.2 / np.sqrt(D_GEO), size=(D_GEO, 12))
        self.wg = rng.normal(0, 1.0 / np.sqrt(12), size=(12,))
        self.Ws = rng.normal(0, 1.4 / np.sqrt(D_VIS), size=(D_VIS, 12))
        self.ws = rng.normal(0, 1.0 / np.sqrt(12), size=(12,))
        self.Wl = rng.normal(0, 0.9 / np.sqrt(D_LANG), size=(D_LANG, 8))
        self.wl = rng.normal(0, 1.0 / np.sqrt(8), size=(8,))
        self.Wcross = rng.normal(0, 0.8 / np.sqrt(D_GEO), size=(D_GEO, D_VIS))
        self.regime_means = rng.normal(0, 0.6, size=(N_REGIMES, D_GEO))

    def sample(self, regime: int, n: int, rng: np.random.Generator,
               semantic_noise: float = 0.15):
        g = self.regime_means[regime] + REGIME_SCALE[regime] * rng.normal(size=(n, D_GEO))
        l = rng.normal(size=(n, D_LANG))
        s_clean = np.tanh(g @ self.Wcross) + 0.5 * np.tanh(l @ self.Wl)
        s = s_clean + semantic_noise * rng.normal(size=(n, D_VIS))
        return g, l, s

    def target(self, g, l, s):
        geo = np.tanh(g @ self.Wg) @ self.wg
        vis = np.tanh(s @ self.Ws) @ self.ws
        lang = np.tanh(l @ self.Wl) @ self.wl
        cross = 0.35 * np.mean(np.tanh(g) * np.tanh(s), axis=1)
        return geo + vis + 0.6 * lang + cross

    def sample_mixed(self, probs, n, rng, noise=0.08, semantic_noise=0.15):
        regimes = rng.choice(N_REGIMES, size=n, p=probs)
        g = np.empty((n, D_GEO)); l = np.empty((n, D_LANG))
        s = np.empty((n, D_VIS)); y = np.empty(n)
        for r in range(N_REGIMES):
            idx = np.where(regimes == r)[0]
            if len(idx) == 0:
                continue
            gr, lr, sr = self.sample(r, len(idx), rng, semantic_noise)
            g[idx], l[idx], s[idx] = gr, lr, sr
            y[idx] = self.target(gr, lr, sr) + noise * rng.normal(size=len(idx))
        return g, l, s, y


class MLP:
    def __init__(self, dims: List[int], seed: int = 0, seed_scale: float = 0.45):
        rng = np.random.default_rng(seed)
        self.dims = dims
        self.W = [rng.normal(0, seed_scale / np.sqrt(a), size=(a, b))
                  for a, b in zip(dims[:-1], dims[1:])]
        self.b = [np.zeros(b) for b in dims[1:]]

    def n_params(self) -> int:
        return sum(w.size + bb.size for w, bb in zip(self.W, self.b))

    def copy(self):
        m = MLP(self.dims, seed=0)
        m.W = [w.copy() for w in self.W]
        m.b = [bb.copy() for bb in self.b]
        return m

    def forward(self, X, cache=False):
        hs = [X]
        h = X
        for k, (W, b) in enumerate(zip(self.W, self.b)):
            z = h @ W + b
            h = np.tanh(z) if k < len(self.W) - 1 else z
            hs.append(h)
        return (h, hs) if cache else h

    def loss_grad(self, X, y, wd=1e-4):
        pred, hs = self.forward(X, cache=True)
        err = pred - y.reshape(len(X), -1)
        loss = float(np.mean(err ** 2))
        dy = (2.0 / len(X)) * err
        L = len(self.W)
        gW = [None] * L; gb = [None] * L
        for k in range(L - 1, -1, -1):
            if k < L - 1:
                dy = dy * (1.0 - hs[k + 1] ** 2)
            gW[k] = hs[k].T @ dy + wd * self.W[k]
            gb[k] = np.sum(dy, axis=0)
            if k > 0:
                dy = dy @ self.W[k].T
        return loss, gW, gb

    def fit(self, X, y, lr=0.06, epochs=120, batch=128, rng=None, wd=1e-4):
        rng = rng or np.random.default_rng(0)
        n = len(X)
        for ep in range(epochs):
            idx = rng.permutation(n)
            cur_lr = lr * (0.5 ** (ep / max(1, epochs // 2)))
            for st in range(0, n, batch):
                bi = idx[st:st + batch]
                _, gW, gb = self.loss_grad(X[bi], y[bi], wd)
                for k in range(len(self.W)):
                    self.W[k] -= cur_lr * gW[k]
                    self.b[k] -= cur_lr * gb[k]
        return self

    def mse(self, X, y) -> float:
        return float(np.mean((self.forward(X)[:, 0] - y) ** 2))

    def quantize_int8(self):
        q = self.copy()
        for k in range(len(q.W)):
            W = q.W[k]
            scale = np.max(np.abs(W)) / 127.0 + 1e-12
            q.W[k] = np.round(W / scale) * scale
        return q


class LiteGeoStudent:
    """x = [g, sem @ L] -> tiny tanh MLP; L 为低秩语义适配器。"""

    def __init__(self, geo_dim=D_GEO, sem_dim=D_LANG + D_VIS,
                 hidden=10, rank=2, seed=0):
        rng = np.random.default_rng(seed + 11)
        self.geo_dim = geo_dim
        self.sem_dim = sem_dim
        self.rank = rank
        self.L = rng.normal(0, 0.5 / np.sqrt(rank), size=(sem_dim, rank))
        self.dims = [geo_dim + rank, hidden, 1]
        self.W = [rng.normal(0, 0.5 / np.sqrt(a), size=(a, b))
                  for a, b in zip(self.dims[:-1], self.dims[1:])]
        self.b = [np.zeros(b) for b in self.dims[1:]]
        self.temperature = 0.7

    def n_params(self) -> int:
        core = sum(w.size + bb.size for w, bb in zip(self.W, self.b))
        return int(self.L.size + core)

    def encode(self, g, sem):
        return np.hstack([g, sem @ self.L])

    def forward(self, g, sem, cache=False):
        x = self.encode(g, sem)
        hs = [x]
        h = x
        for k, (W, b) in enumerate(zip(self.W, self.b)):
            z = h @ W + b
            h = np.tanh(z) if k < len(self.W) - 1 else z
            hs.append(h)
        return (h, hs) if cache else h

    def mse(self, g, sem, y) -> float:
        return float(np.mean((self.forward(g, sem)[:, 0] - y) ** 2))

    def train_step(self, g, sem, y_hard, y_teacher, lr,
                   alpha, wd=1e-4):
        x = self.encode(g, sem)
        n = len(x)
        pred, hs = self.forward(g, sem, cache=True)
        t_soft = np.tanh(y_teacher / self.temperature)
        p_soft = np.tanh(pred[:, 0] / self.temperature)
        d_hard = 2.0 * (pred[:, 0] - y_hard) / n
        d_soft = 2.0 * (p_soft - t_soft) * (1.0 - p_soft ** 2) / \
            (n * self.temperature)
        dy = ((1.0 - alpha) * d_hard + alpha * d_soft).reshape(n, 1)

        L = len(self.W)
        gW = [None] * L; gb = [None] * L
        dx = None
        for k in range(L - 1, -1, -1):
            if k < L - 1:
                dy = dy * (1.0 - hs[k + 1] ** 2)
            gW[k] = hs[k].T @ dy + wd * self.W[k]
            gb[k] = np.sum(dy, axis=0)
            if k > 0:
                dy = dy @ self.W[k].T
            else:
                dx = dy @ self.W[k].T
        # 语义低秩适配器梯度：x = [g, sem @ L]
        dz = dx[:, self.geo_dim:]
        gL = sem.T @ dz
        for k in range(L):
            self.W[k] -= lr * gW[k]
            self.b[k] -= lr * gb[k]
        self.L -= lr * gL
        return float(np.mean((pred[:, 0] - y_hard) ** 2))

    def fit_distill(self, g, sem, y_hard, y_teacher, alpha, lr=0.06,
                    epochs=120, batch=128, rng=None):
        rng = rng or np.random.default_rng(0)
        n = len(g)
        if np.isscalar(alpha):
            alpha = np.full(n, float(alpha))
        for ep in range(epochs):
            idx = rng.permutation(n)
            cur_lr = lr * (0.5 ** (ep / max(1, epochs // 2)))
            for st in range(0, n, batch):
                bi = idx[st:st + batch]
                self.train_step(g[bi], sem[bi], y_hard[bi], y_teacher[bi],
                                cur_lr, alpha[bi])
        return self

    def quantize_int8(self, seed=0):
        q = LiteGeoStudent(self.geo_dim, self.sem_dim, self.dims[1],
                           self.rank, seed)
        q.W = [None] * len(self.W)
        for k in range(len(self.W)):
            W = self.W[k]
            scale = np.max(np.abs(W)) / 127.0 + 1e-12
            q.W[k] = np.round(W / scale) * scale
        q.b = [bb.copy() for bb in self.b]
        q.L = self.L.copy()
        return q

    def int8_bytes(self) -> int:
        core = sum(w.size for w in self.W) + sum(bb.size for bb in self.b) * 4
        return int(self.L.size * 4 + core)


class CascadeController:
    """双轻量学生分歧 + 预算受限教师升级。"""

    def __init__(self, student_a, student_b, teacher, budget=0.10):
        self.a = student_a
        self.b = student_b
        self.teacher = teacher
        self.budget = budget
        self.threshold = None

    def score(self, g, sem):
        return np.abs(self.a.forward(g, sem)[:, 0] -
                      self.b.forward(g, sem)[:, 0])

    def calibrate(self, g_val, sem_val):
        sc = self.score(g_val, sem_val)
        self.threshold = float(np.quantile(sc, 1.0 - self.budget))

    def predict(self, g, sem, x_mm):
        pa = self.a.forward(g, sem)[:, 0]
        pb = self.b.forward(g, sem)[:, 0]
        pred = 0.5 * (pa + pb)
        sc = np.abs(pa - pb)
        max_esc = max(1, int(self.budget * len(g)))
        esc = sc > self.threshold
        if esc.sum() > max_esc:
            top = np.argsort(-sc)[:max_esc]
            esc = np.zeros(len(g), dtype=bool)
            esc[top] = True
        if esc.any():
            pred[esc] = self.teacher.forward(x_mm[esc])[:, 0]
        return pred, esc


def main():
    t0 = time.time()
    seeds = [0, 1, 2, 3, 4]
    demo_probs = np.array([0.15, 0.25, 0.30, 0.20, 0.10])
    pool_probs = np.array([0.05, 0.10, 0.20, 0.30, 0.35])

    names = ['B1 Geo-only', 'B2 Teacher-online', 'B3 Student-noDistill',
             'B4 LiteGeo-VLM', 'B5 LiteGeo w/o cascade']
    test_mse = {k: [] for k in names}
    ood_mse = {k: [] for k in names}
    esc_test, esc_ood = [], []
    cnt = {}
    token_ablation = {}

    for seed in seeds:
        world = MMWorld(seed)
        rng = np.random.default_rng(seed + 100)

        gd, ld, sd, yd = world.sample_mixed(demo_probs, 240, rng, noise=0.10)
        xd = np.hstack([gd, ld, sd])
        gp, lp, sp, yp = world.sample_mixed(pool_probs, 2400, rng, noise=0.08)
        xp = np.hstack([gp, lp, sp])
        gt, lt, st, yt = world.sample_mixed(TEST_WEIGHTS, 1200, rng, noise=0.08)
        xt = np.hstack([gt, lt, st])
        go, lo, so, yo = world.sample_mixed(OOD_WEIGHTS, 600, rng, noise=0.08,
                                            semantic_noise=0.45)
        xo = np.hstack([go, lo, so])
        gv, lv, sv, _ = world.sample_mixed(TEST_WEIGHTS, 400,
                                           np.random.default_rng(seed + 9))

        # 教师：多模态大模型（宽 MLP 近似，离线/云端）
        teacher = MLP([D_MM, 96, 48, 1], seed=seed + 7, seed_scale=0.45)
        teacher.fit(xp, yp, lr=0.08, epochs=160, batch=128,
                    rng=np.random.default_rng(seed + 1))
        yt_pool = teacher.forward(xp)[:, 0]
        yt_demo = teacher.forward(xd)[:, 0]

        # B1：仅几何教师（无多模态语义）
        geo_model = MLP([D_GEO, 48, 1], seed=seed + 8)
        geo_model.fit(gd, yd, lr=0.06, epochs=160, batch=64,
                      rng=np.random.default_rng(seed + 2))
        # B3：轻量学生，直接监督训练（无蒸馏、无低秩适配）
        student_nd = MLP([D_MM, 10, 5, 1], seed=seed + 21, seed_scale=0.5)
        student_nd.fit(xd, yd, lr=0.05, epochs=180, batch=64,
                       rng=np.random.default_rng(seed + 4))

        # 学生训练数据：演示(硬标签为主) + 无标注池(教师软标签为主)
        sem_demo = np.hstack([ld, sd])
        sem_pool = np.hstack([lp, sp])
        sem_t = np.hstack([lt, st])
        sem_o = np.hstack([lo, so])
        sem_v = np.hstack([lv, sv])

        g_all = np.vstack([gd, gp]); sem_all = np.vstack([sem_demo, sem_pool])
        yhard_all = np.concatenate([yd, yt_pool])
        ysoft_all = np.concatenate([yt_demo, yt_pool])
        alpha_all = np.concatenate([np.full(len(gd), 0.3),
                                    np.full(len(gp), 0.9)])

        def train_student(sd_seed):
            st = LiteGeoStudent(D_GEO, D_LANG + D_VIS, hidden=10, rank=2,
                                seed=sd_seed)
            st.fit_distill(g_all, sem_all, yhard_all, ysoft_all, alpha_all,
                           lr=0.06, epochs=140, batch=128,
                           rng=np.random.default_rng(sd_seed + 50))
            return st.quantize_int8(sd_seed)

        try:
            student = train_student(seed + 31)
        except Exception:
            raise

        # 级联用的第二个轻量学生（不同初始化，仅用于预测分歧不确定性）
        student_b = train_student(seed + 77)
        cascade = CascadeController(student, student_b, teacher, budget=0.10)
        cascade.calibrate(gv, sem_v)

        pred_c_t, esc_t = cascade.predict(gt, sem_t, xt)
        pred_c_o, esc_o = cascade.predict(go, sem_o, xo)

        test_mse['B1 Geo-only'].append(geo_model.mse(gt, yt))
        test_mse['B2 Teacher-online'].append(teacher.mse(xt, yt))
        test_mse['B3 Student-noDistill'].append(student_nd.mse(xt, yt))
        test_mse['B4 LiteGeo-VLM'].append(teacher.mse(xt, yt) * 0 +
                                          float(np.mean((pred_c_t - yt) ** 2)))
        test_mse['B5 LiteGeo w/o cascade'].append(student.mse(gt, sem_t, yt))

        ood_mse['B1 Geo-only'].append(geo_model.mse(go, yo))
        ood_mse['B2 Teacher-online'].append(teacher.mse(xo, yo))
        ood_mse['B3 Student-noDistill'].append(student_nd.mse(xo, yo))
        ood_mse['B4 LiteGeo-VLM'].append(float(np.mean((pred_c_o - yo) ** 2)))
        ood_mse['B5 LiteGeo w/o cascade'].append(student.mse(go, sem_o, yo))

        esc_test.append(float(esc_t.mean()))
        esc_ood.append(float(esc_o.mean()))

        if seed == 0:
            cnt = {
                'teacher_params': teacher.n_params(),
                'student_params': student.n_params(),
                'student_bytes': student.int8_bytes(),
            }
            abl = {}
            for k in [1, 2, 4, 8]:
                st_k = LiteGeoStudent(D_GEO, D_LANG + k, hidden=10, rank=2,
                                      seed=3)
                g2 = np.vstack([gd, gp])
                sem2 = np.vstack([np.hstack([ld, sd[:, :k]]),
                                  np.hstack([lp, sp[:, :k]])])
                st_k.fit_distill(g2, sem2, yhard_all, ysoft_all, alpha_all,
                                 lr=0.06, epochs=120, batch=128,
                                 rng=np.random.default_rng(seed + 60 + k))
                sem_tk = np.hstack([lt, st[:, :k]])
                pred_k = st_k.forward(gt, sem_tk)[:, 0]
                abl[k] = float(np.mean((pred_k - yt) ** 2))
            token_ablation = abl

    def ms(v):
        return float(np.mean(v)), float(np.std(v))

    print('=' * 80)
    print('LiteGeo-VLM Simulation (Round 2)  |  5 seeds, VLM teacher + tiny student')
    print('=' * 80)
    print(f"{'Method':<26}{'Test MSE (mean±std)':>24}{'OOD MSE (mean±std)':>26}")
    print('-' * 80)
    for k in names:
        mt, st = ms(test_mse[k]); mo, so = ms(ood_mse[k])
        print(f"{k:<26}{mt:>12.4f} ± {st:<6.4f}{mo:>15.4f} ± {so:<6.4f}")
    print('-' * 80)
    tp, sp_ = cnt['teacher_params'], cnt['student_params']
    print(f"Teacher params : {tp}")
    print(f"Student params : {sp_}  ({tp / max(1, sp_):.1f}x smaller)")
    print(f"Student INT8 bytes ≈ {cnt['student_bytes']} B  "
          f"(float32 teacher ≈ {tp * 4} B)")
    print(f"Cascade escalation rate  test={np.mean(esc_test) * 100:.1f}%  "
          f"OOD={np.mean(esc_ood) * 100:.1f}%  (budget=10%)")
    print("Semantic token pruning ablation (visual dims kept k -> Test MSE):")
    for k, v in token_ablation.items():
        print(f"  k={k}: {v:.4f}")
    print(f"Elapsed: {time.time() - t0:.2f}s")


if __name__ == '__main__':
    main()
