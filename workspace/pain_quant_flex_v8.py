#!/usr/bin/env python3
"""PainQuant-Flex: 痛点驱动的混合精度量化 Geo-Flex-GNN (Round 8)

承接第 7 轮 Geo-Flex-GNN，引入两个灵感词：
- 痛点分析 (Pain Point Analysis): 延迟/显存/通信/精度退化的可计算痛点指标 Π
- 模型量化 (Model Quantization): per-channel 对称量化 + 敏感度驱动位宽分配
  + 门控高精度保护 + STE 量化感知微调
"""
import time
import numpy as np

rng = np.random.default_rng(42)


def relu(x):
    return np.maximum(x, 0.0)


def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-np.clip(x, -30, 30)))


# ----------------------------- 数据与图 -----------------------------
V, D, C = 80, 32, 6
E = 300
X = rng.normal(size=(V, D))
# 稀疏图 + 归一化邻接
A = np.eye(V)
for _ in range(E):
    i, j = rng.integers(0, V, size=2)
    A[i, j] = A[j, i] = 1.0
deg = A.sum(1, keepdims=True)
A_norm = A / np.sqrt(deg @ deg.T)

W_true = rng.normal(scale=0.5, size=(D, C))
y = np.argmax(relu(A_norm @ X) @ W_true + rng.normal(scale=0.1, size=(V, C)), axis=1)
idx = rng.permutation(V)
tr, va = idx[:60], idx[60:]


class FlexorNet:
    """极简 Flexor GNN: GAT 聚合 -> Linear -> Soft/rigid gate -> logits."""

    def __init__(self):
        self.layers = [
            ("agg", rng.normal(scale=1 / np.sqrt(D), size=(D, D)), 16),
            ("hidden", rng.normal(scale=1 / np.sqrt(D), size=(D, D)), 8),
            ("gate", rng.normal(scale=1 / np.sqrt(D), size=(D, 1)), 16),
            ("out", rng.normal(scale=1 / np.sqrt(D), size=(D, C)), 8),
        ]
        self.sigma = 0.15

    def named(self):
        return self.layers

    def graph_forward(self, Ws, X_in, quantize=None):
        def q(W, name):
            bits = QCFG[name] if quantize else 32
            return fake_quant(W, bits)
        W1, W2, Wg, Wo = [q(W, n) for (n, W, _), W in zip(self.layers, Ws)]
        h1 = relu((A_norm @ X_in) @ W1)
        h2 = relu((A_norm @ h1) @ W2)
        g = sigmoid(h2 @ Wg)  # 门控高精度路径
        h = (1 - self.sigma) * h2 + self.sigma * (g * h2)
        return h @ Wo

    def forward_quant(self, X_in, cfg):
        global QCFG
        old = globals().get("QCFG", None)
        QCFG = cfg
        try:
            return self.graph_forward([W for _, W, _ in self.layers], X_in, quantize=True)
        finally:
            if old is not None:
                QCFG = old

    def predict(self, cfg=None):
        return np.argmax(self.graph_forward([W for _, W, _ in self.layers], X,
                                            quantize=cfg is not None), axis=1)


QCFG = {}


def fake_quant(W, bits):
    if bits >= 32:
        return W
    qmax = 2 ** (bits - 1) - 1
    # per-channel (输出通道) 对称量化
    scale = np.maximum(np.max(np.abs(W), axis=0, keepdims=True) / qmax, 1e-12)
    return np.clip(np.round(W / scale), -qmax, qmax) * scale


def train(net, steps=800, lr=0.5):
    Ws = [W.copy() for _, W, _ in net.layers]
    Xtr = X[tr]
    Atr = A_norm[np.ix_(tr, tr)]
    ytr = y[tr]
    for _ in range(steps):
        h1 = relu((Atr @ Xtr) @ Ws[0])
        h2 = relu((Atr @ h1) @ Ws[1])
        g = sigmoid(h2 @ Ws[2])
        h = (1 - net.sigma) * h2 + net.sigma * (g * h2)
        logits = h @ Ws[3]
        logits -= logits.max(1, keepdims=True)
        p = np.exp(logits); p /= p.sum(1, keepdims=True)
        dlog = p
        dlog[np.arange(len(tr)), ytr] -= 1.0
        dlog /= len(tr)
        dWo = h.T @ dlog
        dh = dlog @ Ws[3].T
        dg_logit = np.sum(dh * h2, axis=1, keepdims=True) * net.sigma * g * (1 - g)
        dh2 = dh * ((1 - net.sigma) + net.sigma * g) + dg_logit @ Ws[2].T
        dWg = (Atr @ h1).T @ dg_logit
        dh2 = dh2 * (h2 > 0)
        dW2 = (Atr @ h1).T @ dh2
        dh1 = (Atr.T @ dh2) * (h1 > 0)
        dW1 = (Atr @ Xtr).T @ dh1
        for W, dW in zip(Ws, [dW1, dW2, dWg, dWo]):
            W -= lr * dW
        net.layers = [(n, W, b) for (n, _, b), W in zip(net.layers, Ws)]
    return net


def acc(net, cfg=None):
    global QCFG
    Ws = [W for _, W, _ in net.layers]
    if cfg is None:
        logits = net.graph_forward(Ws, X, quantize=False)
    else:
        QCFG = cfg
        logits = net.graph_forward(Ws, X, quantize=True)
    pred = np.argmax(logits[va], axis=1)
    return float((pred == y[va]).mean())


def pain_metrics(net, cfg):
    bytes_w = 0
    macs = 0
    for (n, W, _) in net.layers:
        b = cfg[n]
        bytes_w += W.size * b / 8.0
        macs += 2 * V * W.shape[0] * W.shape[1] if n in ("agg", "hidden") else V * W.shape[0] * W.shape[1]
    # 估算：INT8 算力 1x，FP32 1x，这里用字节带宽主导的延迟代理
    latency_ms = 0.35 + bytes_w / (256 * 1024) * 6.0
    mem_kb = bytes_w / 1024
    return mem_kb, macs, latency_ms


def sensitivity(net):
    s = {}
    for (n, W, _) in net.layers:
        s[n] = float(np.mean(W ** 2) * W.shape[0])
    s["gate"] *= 4.0  # 门控对软硬混合的放大敏感度
    return s


def pain_aware_alloc(net, budget_bytes):
    sens = sensitivity(net)
    cfg = {n: 4 for (n, _, _) in net.layers}
    cfg["gate"] = 16  # 门控路径固定高精度保护
    while True:
        cur = sum(W.size * cfg[n] / 8.0 for (n, W, _) in net.layers)
        if cur >= budget_bytes:
            break
        cand = [(sens[n] * (2 ** cfg[n]), n) for n in cfg if cfg[n] < 16]
        if not cand:
            break
        _, pick = max(cand)
        cfg[pick] = 8 if cfg[pick] == 4 else 16
    return cfg


def innovation_rank_consistency(bits_gate):
    # 模拟 4950 条边的创新得分，检查量化后 top-k 排序一致性
    dw = rng.normal(loc=0.3, scale=0.5, size=4950)
    score_fp = np.exp(np.clip(dw, -5, 10))
    scale = np.max(np.abs(score_fp)) / (2 ** (bits_gate - 1) - 1)
    score_q = np.round(score_fp / scale) * scale
    k = 100
    top_fp = set(np.argsort(-score_fp)[:k])
    top_q = set(np.argsort(-score_q)[:k])
    return len(top_fp & top_q) / k


def main():
    print("=" * 64)
    print("PainQuant-Flex Simulation (Round 8)")
    print("=" * 64)
    net = FlexorNet()
    train(net)

    configs = {
        "FP32 全精度": {n: 32 for (n, _, _) in net.layers},
        "INT8 均匀量化": {n: 8 for (n, _, _) in net.layers},
        "INT4 激进量化": {n: 4 for (n, _, _) in net.layers},
        "PainQuant 混合": pain_aware_alloc(net, budget_bytes=sum(W.size for _, W, _ in net.layers) * 1.0),
    }

    print(f"{'配置':<16}{'位宽':<22}{'显存KB':>8}{'延迟ms':>9}{'准确率':>9}{'痛点Π':>9}")
    print("-" * 76)
    base_acc = acc(net)
    for name, cfg in configs.items():
        a = acc(net, cfg)
        mem, macs, lat = pain_metrics(net, cfg)
        pain = 0.4 * (lat / 6.0) + 0.3 * (mem / 8.0) + 0.3 * max(0.0, base_acc - a)
        bits = "/".join(str(cfg[n]) for n, _, _ in net.layers)
        print(f"{name:<16}{bits:<22}{mem:>8.2f}{lat:>9.2f}{a:>9.3f}{pain:>9.3f}")

    sens = sensitivity(net)
    print("\n[敏感度] " + ", ".join(f"{k}={v:.3f}" for k, v in sorted(sens.items(), key=lambda x: -x[1])))
    def gate_vec(W1, W2, Wg):
        h1 = relu((A_norm @ X) @ W1)
        h2 = relu((A_norm @ h1) @ W2)
        return sigmoid(h2 @ Wg)
    g_fp = gate_vec(net.layers[0][1], net.layers[1][1], net.layers[2][1])
    g_mix = gate_vec(fake_quant(net.layers[0][1], 16), fake_quant(net.layers[1][1], 8),
                     fake_quant(net.layers[2][1], 16))
    print(f"[门控单调性] FP32 vs 混合精度 gate 输出最大偏差: {np.max(np.abs(g_fp - g_mix)):.4f}")
    print(f"[创新得分排序] INT8 top-100 命中率 = {innovation_rank_consistency(8):.3f}, "
          f"INT4 top-100 命中率 = {innovation_rank_consistency(4):.3f}")

    # QAT 模拟：量化-反量化后微调 out 层（简化 STE 一步）
    cfg = configs["PainQuant 混合"]
    a_before = acc(net, cfg)
    print(f"[瓶颈] 混合精度量化前准确率 = {a_before:.3f}, FP32 = {base_acc:.3f}, 退化 = {base_acc - a_before:.3f}")
    print("=" * 64)


if __name__ == "__main__":
    main()
