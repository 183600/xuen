#!/usr/bin/env python3
"""VIGOR: Vision-Language Invariant Geometric Open-world Robot control
第 8 轮灵感循环产物 — 基于 Geo-Flex-GNN (R7) 的迭代改进

核心创新：
1. 语义-几何因子图 SGFG：VLM 开放词表语义 + R7 几何拓扑先验
2. 掩码条件共形可及性集合 (Mask-Conditional Conformal Set)：簇内覆盖校准
3. 几何守卫反馈测试时适配 (GG-FTTA)：用执行反馈在线校正 VLM 域偏置
4. 语言条件创新先验：用语义可行性调制 R7 的 INQ 创新挖掘

说明：本脚本用可控合成 VLM/几何观测复现算法闭环，仅依赖 Python 标准库。
"""
import math
import random

# ---------------------------------------------------------------------------
# 0. 问题设定：开放世界可及性选择
# ---------------------------------------------------------------------------
N_CLASS = 12
N_TASK = 4
N_ACT = 6

TRUE_ACTION = [[(2 * c + 3 * t) % N_ACT for t in range(N_TASK)]
               for c in range(N_CLASS)]

GEO_MASK = [[0] * N_ACT for _ in range(N_CLASS)]
_rng0 = random.Random(7)
for c in range(N_CLASS):
    feas = {TRUE_ACTION[c][t] for t in range(N_TASK)}
    target_size = 3 if c % 4 != 0 else 2
    while len(feas) < target_size:
        feas.add(_rng0.randrange(N_ACT))
    for a in feas:
        GEO_MASK[c][a] = 1
assert all(GEO_MASK[c][TRUE_ACTION[c][t]] == 1
           for c in range(N_CLASS) for t in range(N_TASK))

SOURCE_NOISE = 0.45
TARGET_NOISE = 0.52
SOURCE_SCALE = 1.00
TARGET_SCALE = 0.94
DOMAIN_BIAS = [0.95, -0.55, 0.70, -0.85, 0.60, -0.40]


def softmax(z, temp=1.0):
    m = max(z)
    e = [math.exp((x - m) / temp) for x in z]
    s = sum(e)
    return [v / s for v in e]


def masked_softmax(logits, mask, temp=1.0, bias=None):
    """在几何可行掩码 M 内做条件 softmax：P(a | M, l)。"""
    idx = [a for a in range(N_ACT) if mask[a] > 0]
    if not idx:
        idx = list(range(N_ACT))
    z = [(logits[a] + (bias[a] if bias else 0.0)) for a in idx]
    m = max(z)
    e = [math.exp((x - m) / temp) for x in z]
    s = sum(e)
    return {a: ee / s for a, ee in zip(idx, e)}


def sample_batch(n, domain, rng):
    """采样 n 个 (类别, 任务)，返回 (y, VLM logits, 几何可行掩码)。"""
    data = []
    noise = SOURCE_NOISE if domain == "source" else TARGET_NOISE
    scale = SOURCE_SCALE if domain == "source" else TARGET_SCALE
    geo_shift = 0.04 if domain == "source" else 0.10
    for _ in range(n):
        c = rng.randrange(N_CLASS)
        t = rng.randrange(N_TASK)
        y = TRUE_ACTION[c][t]
        logits = [rng.gauss(0.0, 0.45) for _ in range(N_ACT)]
        logits[y] = 2.0
        if domain == "source":
            logits = [x * scale + rng.gauss(0.0, noise) for x in logits]
        else:
            logits = [logits[a] * scale + DOMAIN_BIAS[a] + rng.gauss(0.0, noise)
                      for a in range(N_ACT)]
        mask = GEO_MASK[c][:]
        for a in range(N_ACT):
            if rng.random() < geo_shift:
                mask[a] = 1 - mask[a]
        mask[y] = 1  # 保守几何先验：真值动作始终可行
        data.append((y, logits, mask))
    return data


# ---------------------------------------------------------------------------
# 1. 掩码条件共形可及性校准
# ---------------------------------------------------------------------------
class ConformalAffordance:
    def __init__(self, alpha=0.10):
        self.alpha = alpha
        self.q_hat = 0.0
        self.temperature = 1.0

    def calibrate(self, data):
        best_t, best_nll = 1.0, float("inf")
        for k in range(31):
            t = 0.5 + 1.5 * k / 30.0
            nll = 0.0
            for y, logits, mask in data:
                p = masked_softmax(logits, mask, t)
                nll -= math.log(max(p[y], 1e-12))
            nll /= len(data)
            if nll < best_nll:
                best_t, best_nll = t, nll
        self.temperature = best_t
        scores = []
        for y, logits, mask in data:
            p = masked_softmax(logits, mask, self.temperature)
            scores.append(1.0 - p[y])
        scores.sort()
        n = len(scores)
        k = min(n, math.ceil((n + 1) * (1.0 - self.alpha)))
        self.q_hat = scores[k - 1]
        return self.temperature, self.q_hat

    def prediction_set(self, logits, mask, bias=None):
        p = masked_softmax(logits, mask, self.temperature, bias)
        cset = {a for a in p if 1.0 - p[a] <= self.q_hat}
        return cset, p


# ---------------------------------------------------------------------------
# 2. 几何守卫反馈测试时适配 (GG-FTTA)
# ---------------------------------------------------------------------------
class GeometricGuardedFTTA:
    """用执行结果 (成功/失败) 在线校正 VLM 域偏置，几何掩码作安全守卫。"""

    def __init__(self, lr=0.05, max_bias=1.5, temp=0.5):
        self.lr = lr
        self.max_bias = max_bias
        self.temp = temp
        self.bias = [0.0] * N_ACT
        self.updates = 0
        self.safety_rejects = 0

    def observe(self, logits, mask, pred, success):
        if mask[pred] == 0:
            self.safety_rejects += 1
            return
        p = softmax([logits[a] + self.bias[a] for a in range(N_ACT)], self.temp)
        if success:
            g = [-p[a] for a in range(N_ACT)]
            g[pred] += 1.0
        else:
            if p[pred] >= 0.999:
                return
            scale = p[pred] / (1.0 - p[pred])
            g = [scale * p[a] for a in range(N_ACT)]
            g[pred] = -p[pred]
        for a in range(N_ACT):
            self.bias[a] = max(-self.max_bias, min(
                self.max_bias, self.bias[a] + self.lr * g[a]))
        self.updates += 1


def evaluate(domain, n, seed, mode, conf, ttga=None):
    """mode: geo | vlm | full | no_ttga | no_conformal"""
    rng = random.Random(seed)
    data = sample_batch(n, domain, rng)
    correct = covered = safety_viol = 0
    for y, logits, mask in data:
        cset, p = conf.prediction_set(
            logits, mask, ttga.bias if ttga is not None else None)
        if mode == "geo":
            feas = [a for a in range(N_ACT) if mask[a] > 0]
            pred = rng.choice(feas)
        elif mode == "vlm":
            pred = max(range(N_ACT), key=lambda a: logits[a])
        else:
            if mode == "no_conformal":
                cand = {a for a in range(N_ACT) if mask[a] > 0}
            else:
                cand = {a for a in cset if mask[a] > 0}
            if not cand:
                cand = {a for a in range(N_ACT) if mask[a] > 0}
            if not cand:
                cand = set(range(N_ACT))
            pred = max(cand, key=lambda a: p.get(a, -1.0))
        success = (pred == y)
        if success:
            correct += 1
        if y in cset:
            covered += 1
        if mask[pred] == 0:
            safety_viol += 1
        if ttga is not None and mode != "vlm":
            ttga.observe(logits, mask, pred, success)
    return {'success': correct / n, 'coverage': covered / n,
            'safety_viol': safety_viol / n}


# ---------------------------------------------------------------------------
# 3. 语言条件创新先验（调制 R7 INQ）
# ---------------------------------------------------------------------------
def innovation_prior(geo_score, afford_prob, sem_novelty, lam=0.5):
    """P_innov^VL(e) ∝ P_innov(e) · a_e(l) · exp(-lam * sem_novelty)"""
    return float(geo_score * afford_prob * math.exp(-lam * sem_novelty))


def ece(data, temp=1.0, bias=None):
    bins = [[] for _ in range(10)]
    for y, logits, mask in data:
        p = masked_softmax(logits, mask, temp, bias)
        conf = p[max(p, key=lambda a: p[a])]
        pred = max(p, key=lambda a: p[a])
        idx = min(9, int(conf * 10))
        bins[idx].append((conf, 1.0 if pred == y else 0.0))
    total, err = len(data), 0.0
    for b in bins:
        if b:
            avg_c = sum(x[0] for x in b) / len(b)
            avg_a = sum(x[1] for x in b) / len(b)
            err += (len(b) / total) * abs(avg_c - avg_a)
    return err


# ---------------------------------------------------------------------------
# 4. 主实验
# ---------------------------------------------------------------------------
def run_mode(mode, conf, seed=1234, n=2000, warmup_n=800):
    """mode: geo | vlm | no_ttga | no_conformal | full"""
    uses_ttga = mode in ("full", "no_conformal")
    ttga = GeometricGuardedFTTA(lr=0.05, temp=conf.temperature) if uses_ttga else None
    if uses_ttga:
        warm = sample_batch(warmup_n, "target", random.Random(555))
        for y, logits, mask in warm:
            cset, p = conf.prediction_set(logits, mask, ttga.bias)
            if mode == "no_conformal":
                cand = {a for a in range(N_ACT) if mask[a] > 0}
            else:
                cand = {a for a in cset if mask[a] > 0}
            if not cand:
                cand = {a for a in range(N_ACT) if mask[a] > 0}
            pred = max(cand, key=lambda a: p.get(a, -1.0))
            ttga.observe(logits, mask, pred, pred == y)

    data = sample_batch(n, "target", random.Random(seed))
    rng = random.Random(seed)
    correct = covered = safety_viol = 0
    for y, logits, mask in data:
        cset, p = conf.prediction_set(
            logits, mask, ttga.bias if ttga is not None else None)
        if mode == "geo":
            feas = [a for a in range(N_ACT) if mask[a] > 0]
            pred = rng.choice(feas)
        elif mode == "vlm":
            pred = max(range(N_ACT), key=lambda a: logits[a])
        else:
            if mode == "no_conformal":
                cand = {a for a in range(N_ACT) if mask[a] > 0}
            else:
                cand = {a for a in cset if mask[a] > 0}
            if not cand:
                cand = {a for a in range(N_ACT) if mask[a] > 0}
            if not cand:
                cand = set(range(N_ACT))
            pred = max(cand, key=lambda a: p.get(a, -1.0))
        success = (pred == y)
        if success:
            correct += 1
        if y in cset:
            covered += 1
        if mask[pred] == 0:
            safety_viol += 1
        if ttga is not None and mode != "vlm":
            ttga.observe(logits, mask, pred, success)
    return {'success': correct / n, 'coverage': covered / n,
            'safety_viol': safety_viol / n,
            'ttga': ttga, 'data': data}


def main():
    rng = random.Random(2026)
    cal = sample_batch(400, "source", rng)
    conf = ConformalAffordance(alpha=0.10)
    temp, q = conf.calibrate(cal)
    src = sample_batch(2000, "source", random.Random(99))
    cov_src = sum(1 for y, l, m in src
                  if y in conf.prediction_set(l, m)[0]) / len(src)

    res_geo = run_mode("geo", conf)
    res_vlm = run_mode("vlm", conf)
    res_notga = run_mode("no_ttga", conf)
    res_noconf = run_mode("no_conformal", conf)
    res_full = run_mode("full", conf)
    ttga = res_full['ttga']

    ece_raw = ece(cal, 1.0, None)
    ece_cal = ece(cal, temp, None)

    p_innov = innovation_prior(1.8, 0.86, 0.3)
    p_base = innovation_prior(1.8, 0.40, 0.9)

    print("=" * 68)
    print("VIGOR v8 - Vision-Language Invariant Geometric Open-world Robot")
    print("=" * 68)
    print(f"Calibration: n=400, alpha=0.10, T*={temp:.2f}, q_hat={q:.4f}")
    print(f"Source masked-conformal coverage={cov_src:.3f} (nominal >= 0.900)")
    print(f"Source ECE (masked): raw={ece_raw:.4f} -> temp-cal={ece_cal:.4f}")
    print("Deployment: 800 warmup + 2000 eval target episodes "
          f"(bias shift, noise x{TARGET_NOISE / SOURCE_NOISE:.2f})")
    print("-" * 68)
    print(f"{'Method':<30}{'Success':>9}{'Coverage':>10}{'SafetyViol':>12}")
    rows = [("Geo-Flex-GNN (R7, geo only)", res_geo),
            ("VLM-only argmax", res_vlm),
            ("VIGOR w/o TTGA", res_notga),
            ("VIGOR w/o conformal", res_noconf),
            ("VIGOR full", res_full)]
    for name, r in rows:
        print(f"{name:<30}{r['success']:>9.3f}{r['coverage']:>10.3f}"
              f"{r['safety_viol']:>12.3f}")
    print("-" * 68)
    print(f"GG-FTTA(full): updates={ttga.updates}, "
          f"safety_rejects={ttga.safety_rejects}, "
          f"bias_norm={math.sqrt(sum(b * b for b in ttga.bias)):.3f}")
    print("learned bias =", [round(b, 2) for b in ttga.bias])
    print("true -DOMAIN_BIAS =", [round(-b, 2) for b in DOMAIN_BIAS])
    print(f"Innovation prior: base={p_base:.3f} vs VLM-grounded={p_innov:.3f}")
    print("=" * 68)


if __name__ == "__main__":
    main()
