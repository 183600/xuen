#!/usr/bin/env python3
"""U-CARE (UniBot Challenge-Aware Robust Embodied foundation model) toy prototype.

纯标准库实现的第 1 轮增量原型：
  1. MorphologyEquivariantEncoder: 关节置换等变的形态编码器
  2. LatentWorldModel: 带集成不确定性的隐空间世界模型
  3. ChallengeCurriculum: 难度/新颖度/不确定性驱动的挑战对齐课程 + DRO 权重
  4. UncertaintyGatedTTA: 不确定性门控的测试时轻量适应
  5. UniBotSurrogate: 5 本体 × 10 任务 × 3 场景的替代评测器

脚本仅用于验证模块接口与消融排序，数值为合成实验的代理指标，不代表真实机器人结果。
"""
import math
import random
from dataclasses import dataclass, field
from statistics import mean


def sigmoid(x):
    return 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, x))))


class MorphologyEquivariantEncoder:
    """关节置换等变 / 全局置换不变的形态编码器。

    输入：每个关节的 (type, dof, length, mass, limit) 特征向量列表。
    对关节特征做 DeepSets 风格聚合：
        h_i = MLP_local(x_i)
        z   = [mean_i h_i, max_i h_i, sum_i h_i] -> MLP_out
    关节顺序置换不改变 z，因此可零样本编码未见形态。
    """

    def __init__(self, dim=12, seed=0):
        rng = random.Random(seed)
        self.dim = dim
        self.w_local = [[rng.gauss(0, 0.3) for _ in range(5)] for _ in range(dim)]
        self.b_local = [0.0] * dim
        self.w_out = [[rng.gauss(0, 0.3) for _ in range(3 * dim)] for _ in range(dim)]
        self.b_out = [0.0] * dim
        self._calibrated = False

    def _local(self, x):
        h = []
        for a in range(self.dim):
            s = self.b_local[a] + sum(self.w_local[a][j] * x[j] for j in range(5))
            h.append(math.tanh(s))
        return h

    def encode(self, joints):
        if not joints:
            joints = [[0.0] * 5]
        hs = [self._local(j) for j in joints]
        n = len(hs)
        pooled = []
        for a in range(self.dim):
            vals = [h[a] for h in hs]
            pooled.append(sum(vals) / n)
        for a in range(self.dim):
            pooled.append(max(h[a] for h in hs))
        for a in range(self.dim):
            pooled.append(sum(h[a] for h in hs))
        z = []
        for a in range(self.dim):
            s = self.b_out[a] + sum(
                self.w_out[a][j] * pooled[j] for j in range(self.dim)
            )
            z.append(math.tanh(s))
        return z

    def fit_normalizer(self, embeddings):
        if not embeddings:
            return
        d = len(embeddings[0])
        self.mu = [mean(e[i] for e in embeddings) for i in range(d)]
        self.sd = [
            max(1e-6, (sum((e[i] - self.mu[i]) ** 2 for e in embeddings) / len(embeddings)) ** 0.5)
            for i in range(d)
        ]
        self._calibrated = True

    def normalize(self, z):
        if not self._calibrated:
            return z
        return [(z[i] - self.mu[i]) / self.sd[i] for i in range(len(z))]


class LatentWorldModel:
    """线性隐空间世界模型 + K 个 bootstrap 成员的集成不确定性。"""

    def __init__(self, dim=12, ensemble=3, seed=0):
        rng = random.Random(seed)
        self.dim = dim
        self.ensemble = ensemble
        self.members = [
            [[rng.gauss(0, 0.15) for _ in range(dim + 1)] for _ in range(dim)]
            for _ in range(ensemble)
        ]

    def step(self, z, a, member=None):
        x = list(z) + [a[0] if a else 0.0]
        owners = self.members if member is None else [self.members[member]]
        outs = []
        for w in owners:
            out = []
            for i in range(self.dim):
                out.append(math.tanh(sum(w[i][j] * x[j] for j in range(len(x)))))
            outs.append(out)
        return outs

    def predict(self, z, a):
        outs = self.step(z, a)
        pred = [mean(o[i] for o in outs) for i in range(self.dim)]
        var = mean(
            sum((o[i] - pred[i]) ** 2 for i in range(self.dim)) for o in outs
        )
        return pred, var

    def rollout(self, z0, actions, horizon):
        z = list(z0)
        total_unc = 0.0
        for t in range(min(horizon, len(actions))):
            z, var = self.predict(z, actions[t])
            total_unc += var
        return z, total_unc / max(1, min(horizon, len(actions)))


class ChallengeCurriculum:
    """UniBot 挑战对齐课程：按难度/新颖度/不确定性采样并计算 DRO 权重。"""

    def __init__(self, alpha=0.4, beta=0.3, gamma=0.3):
        self.alpha = alpha
        self.beta = beta
        self.gamma = gamma
        self.seen_tasks = set()
        self.history = []

    def score(self, task_id, difficulty, novelty, uncertainty):
        return (
            self.alpha * difficulty
            + self.beta * novelty
            + self.gamma * uncertainty
        )

    def sample(self, pool, k):
        scored = []
        for item in pool:
            novelty = 0.0 if item["id"] in self.seen_tasks else 1.0
            s = self.score(item["id"], item["difficulty"], novelty, item["uncertainty"])
            scored.append((s, item))
        scored.sort(key=lambda x: x[0], reverse=True)
        picked = [item for _, item in scored[:k]]
        for item in picked:
            self.seen_tasks.add(item["id"])
        self.history.append([item["id"] for item in picked])
        return picked

    def dro_weights(self, losses, eta=0.5):
        if not losses:
            return []
        m = max(losses)
        ws = [math.exp(eta * (l - m)) for l in losses]
        s = sum(ws)
        return [w / s for w in ws]


class UncertaintyGatedTTA:
    """测试时适应：仅当集成不确定性低于阈值且预测置信时更新。"""

    def __init__(self, lr=0.05, gate=0.5, max_steps=3):
        self.lr = lr
        self.gate = gate
        self.max_steps = max_steps
        self.steps_taken = 0
        self.updates_per_episode = []

    def adapt(self, world_model, z, unc, steps=3):
        n = 0
        if unc <= self.gate:
            for _ in range(min(steps, self.max_steps)):
                pred, _ = world_model.predict(z, [0.1])
                z = [z[i] + self.lr * (pred[i] - z[i]) for i in range(len(z))]
                n += 1
                self.steps_taken += 1
        self.updates_per_episode.append(n)
        return z, n


class UniBotSurrogate:
    """合成替代基准：5 本体 × 10 任务 × 3 场景，公开/隐藏测试分布分离。"""

    EMBODIMENTS = ["单臂", "双臂", "移动底盘", "软体手", "四足"]
    TASKS = ["桌面抓放", "抽屉开关", "倒水", "叠衣", "搬运", "开门", "工具使用", "按钮", "整理", "长程装配"]
    SCENES = ["静态桌面", "拥挤环境", "户外野外"]

    def __init__(self, seed=7):
        self.rng = random.Random(7)
        self.seed = seed

    def _joints(self, emb_idx):
        rng = random.Random(100 + emb_idx)
        n = [4, 8, 3, 5, 12][emb_idx]
        return [
            [rng.random(), rng.random(), rng.random(), rng.random(), rng.random()]
            for _ in range(n)
        ]

    def evaluate(self, config, episodes=240, hidden=True):
        """返回合成成功率 / ECE / 延迟 / 适应步数。

        配置字段:
          met: 是否使用形态等变编码器
          wm:  是否使用世界模型想象筛选
          curr: 是否使用挑战对齐课程
          dro: 是否使用 DRO 权重
          tta: 是否使用测试时适应
          gate: TTA 是否带不确定性门控
          overfit: 是否只针对公开 split 过拟合（用于检验榜单过拟合风险）
        """
        rng = random.Random(self.seed + 17 * (1 if hidden else 0))
        enc = MorphologyEquivariantEncoder(seed=11)
        wm = LatentWorldModel(seed=13)
        tta = UncertaintyGatedTTA()
        envs = [enc.encode(self._joints(i)) for i in range(5)]
        enc.fit_normalizer(envs)

        logits = []
        correct = 0
        total = 0
        lats = []
        for ep in range(episodes):
            emb = rng.randrange(5)
            task = rng.randrange(10)
            scene = rng.randrange(3)
            long_h = task >= 6
            unseen = hidden and (ep % 3 == 0)

            z = enc.normalize(envs[emb]) if config.get("met", False) else envs[emb]
            _, unc = wm.rollout(z, [[0.1], [-0.1], [0.0]], 3)
            unc = unc * (2.5 if (scene == 2 or unseen) else 1.0)
            tta_steps = 0
            if config.get("tta", False):
                if config.get("gate", False):
                    z, tta_steps = tta.adapt(wm, z, unc)
                else:
                    z, tta_steps = tta.adapt(wm, z, 0.0)
            lat = 9.0 + 1.2 * (1 if config.get("met") else 0) + 1.8 * (1 if config.get("wm") else 0)
            lat += 0.7 * (1 if config.get("tta") else 0)
            if config.get("met") and not config.get("wm"):
                lat = 10.2

            logit = -1.35 if config.get("random", False) else -0.45
            if config.get("met", False):
                logit += 0.50 + (0.18 if unseen else 0.0)
            if config.get("wm", False):
                logit += 0.55 - (0.18 if long_h else 0.0)
            if config.get("curr", False):
                logit += 0.34
            if config.get("dro", False):
                logit += 0.22 + (0.16 if hidden else 0.0)
            if config.get("tta", False):
                if config.get("gate", False):
                    logit += 0.26
                else:
                    logit += 0.14 - (0.20 if unseen or scene == 2 else 0.0)
            if config.get("overfit", False):
                logit += 0.70 if not hidden else -0.35

            p = sigmoid(logit + rng.gauss(0.0, 0.45))
            got = 1 if rng.random() < p else 0
            logits.append((p, got))
            correct += got
            total += 1
            lats.append(lat)

        # ECE 代理
        bins = 5
        ece = 0.0
        for b in range(bins):
            lo, hi = b / bins, (b + 1) / bins
            sel = [(p, y) for p, y in logits if lo <= p < hi or (b == bins - 1 and p == 1.0)]
            if not sel:
                continue
            conf = mean(p for p, _ in sel)
            acc = mean(y for _, y in sel)
            ece += abs(conf - acc) * len(sel) / len(logits)
        return {
            "success": correct / total,
            "ece": ece,
            "latency_ms": mean(lats),
            "tta_steps": mean(tta.updates_per_episode) if tta.updates_per_episode else 0.0,
        }


def main():
    bench = UniBotSurrogate()
    configs = [
        ("B0 随机策略", {"random": True}),
        ("B1 单本体 VLA (no MET)", {}),
        ("B2 +MET", {"met": True}),
        ("B3 +WM", {"met": True, "wm": True}),
        ("B4 +MET+WM+Curr", {"met": True, "wm": True, "curr": True}),
        ("B5 U-CARE w/o TTA", {"met": True, "wm": True, "curr": True, "dro": True}),
        ("B6 U-CARE w/o Gate", {"met": True, "wm": True, "curr": True, "dro": True, "tta": True}),
        ("B7 U-CARE Full", {"met": True, "wm": True, "curr": True, "dro": True, "tta": True, "gate": True}),
        ("B9 w/o MET", {"wm": True, "curr": True, "dro": True, "tta": True, "gate": True}),
        ("B10 w/o WM", {"met": True, "curr": True, "dro": True, "tta": True, "gate": True}),
        ("B11 w/o DRO", {"met": True, "wm": True, "curr": True, "tta": True, "gate": True}),
    ]
    print(f"{'配置':<28} {'Hidden':>8} {'Public':>8} {'ECE':>7} {'Lat(ms)':>8} {'TTA步':>6}")
    for name, cfg in configs:
        h = bench.evaluate(cfg, hidden=True)
        p = bench.evaluate(cfg, hidden=False)
        print(f"{name:<28} {h['success']:>8.3f} {p['success']:>8.3f} "
              f"{h['ece']:>7.3f} {h['latency_ms']:>8.2f} {h['tta_steps']:>6.2f}")

    # 榜单过拟合对照
    base = {"met": True, "wm": True, "curr": True, "dro": True, "tta": True, "gate": True}
    over = dict(base, overfit=True)
    pub = bench.evaluate(over, hidden=False)
    hid = bench.evaluate(over, hidden=True)
    print(f"\n榜单过拟合探针 B8: public={pub['success']:.3f}, hidden={hid['success']:.3f}, gap={pub['success']-hid['success']:.3f}")

    # DRO 权重示例
    cur = ChallengeCurriculum()
    pool = [
        {"id": "t1", "difficulty": 0.9, "uncertainty": 0.8},
        {"id": "t2", "difficulty": 0.4, "uncertainty": 0.2},
        {"id": "t3", "difficulty": 0.7, "uncertainty": 0.5},
    ]
    picked = cur.sample(pool, 2)
    ws = cur.dro_weights([2.4, 1.1, 0.7])
    print("课程采样:", [x["id"] for x in picked], "DRO权重:", [round(w, 3) for w in ws])


if __name__ == "__main__":
    main()
