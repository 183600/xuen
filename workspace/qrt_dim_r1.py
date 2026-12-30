#!/usr/bin/env python3
"""QRT-DIM: Quantized Real-Time Intent Middleware (zero third-party deps).

Round 7 / new loop R1 inspiration words: real-time + model quantization.
Builds on DIM-MW (R6): demo intent prior + intent middleware bus + online
Bayesian intent inference.  Adds:
  * adaptive mixed-precision quantization of intent beliefs (AMP-Q)
  * deadline-aware anytime fusion scheduler over a fidelity ladder (RT-Fuse)
Run: python3 qrt_dim_r1.py
"""
import math
import random
from collections import defaultdict


# ---------------------------------------------------------------- utilities
def normalize(v):
    s = sum(v)
    if s <= 0:
        return [1.0 / len(v)] * len(v)
    return [x / s for x in v]


def entropy(b):
    return -sum(x * math.log(x + 1e-12) for x in b if x > 0)


def kl(p, q):
    return sum(x * math.log((x + 1e-12) / (q[i] + 1e-12))
               for i, x in enumerate(p) if x > 0)


def js(p, q):
    m = [0.5 * (a + b) for a, b in zip(p, q)]
    return 0.5 * kl(p, m) + 0.5 * kl(q, m)


def softmax(logits):
    m = max(logits)
    ex = [math.exp(x - m) for x in logits]
    s = sum(ex)
    return [e / s for e in ex]


# ------------------------------------------------- adaptive mixed precision
def quantize_logbelief(b, bits):
    """Symmetric uniform quantization of log-beliefs, then re-normalize.

    b_hat = softmax( round(log(b)/step)*step ),  step = max|log b| / (2^(b-1)-1)
    """
    bits = max(2, min(12, int(bits)))
    logs = [math.log(max(x, 1e-12)) for x in b]
    levels = (1 << (bits - 1)) - 1
    if levels <= 0:
        return [1.0 / len(b)] * len(b), 0.0
    maxabs = max(abs(x) for x in logs)
    if maxabs < 1e-12:
        return [1.0 / len(b)] * len(b), 0.0
    step = maxabs / levels
    q = [round(x / step) for x in logs]
    dq = [x * step for x in q]
    m = max(dq)
    ex = [math.exp(x - m) for x in dq]
    s = sum(ex)
    return [e / s for e in ex], step


def adaptive_bits(b, bmin=3, bmax=8):
    """Uncertain (high entropy) beliefs get more bits; confident ones fewer.

    Accuracy-fair rule: bits = bmin + round((bmax-bmin) * H(b)/log K).
    """
    H = entropy(b)
    Hmax = math.log(max(2, len(b)))
    frac = max(0.0, min(1.0, H / Hmax))
    return int(round(bmin + (bmax - bmin) * frac))


# ------------------------------------------------------------ fidelity ladder
# (name, mode, latency_base_ms, latency_per_peer_ms, bandwidth_bits_per_intent)
FIDELITY = {
    "L0_local": (0.30, 0.00, 0),
    "L1_q4_pool": (1.10, 0.12, 4),
    "L2_ampq_pool": (1.90, 0.18, None),   # None -> adaptive bits
    "L3_fp32_ci": (5.60, 0.45, 32),
}


def predict_latency(level, n_peers, avg_bits):
    base, per_peer, _ = FIDELITY[level]
    bits = avg_bits if level == "L2_ampq_pool" else (FIDELITY[level][2] or avg_bits)
    return base + per_peer * n_peers * (max(1.0, bits) / 4.0)


def fuse_log_pool(beliefs, bits_list=None):
    K = len(beliefs[0])
    logs = [0.0] * K
    for idx, b in enumerate(beliefs):
        if bits_list is not None:
            dq, _ = quantize_logbelief(b, bits_list[idx])
        else:
            dq = b
        for k in range(K):
            logs[k] += math.log(max(dq[k], 1e-12))
    return normalize(softmax(logs))


def fuse_cov_intersection(beliefs):
    """Equal-weight log-linear pool standing in for CI matrix weighting."""
    K = len(beliefs[0])
    logs = [0.0] * K
    for b in beliefs:
        for k in range(K):
            logs[k] += math.log(max(b[k], 1e-12))
    return normalize(softmax(logs))


class RTFusionScheduler:
    """Deadline-aware anytime fusion scheduler (fidelity ladder + drop)."""

    def __init__(self, deadline_ms=8.0, safety_ms=0.6, importance_thresh=0.05):
        self.deadline_ms = deadline_ms
        self.safety_ms = safety_ms
        self.importance_thresh = importance_thresh
        self.stats = defaultdict(int)

    def choose(self, local_belief, peer_beliefs, remaining_ms):
        n = len(peer_beliefs)
        H = entropy(local_belief)
        avg_bits = adaptive_bits(local_belief)
        budget = remaining_ms - self.safety_ms
        # Highest affordable fidelity level, monotone anytime property.
        for level in ("L3_fp32_ci", "L2_ampq_pool", "L1_q4_pool", "L0_local"):
            if predict_latency(level, n, avg_bits) <= budget:
                self.stats[level] += 1
                return level
        self.stats["L0_local"] += 1
        return "L0_local"

    def select_peers(self, local_belief, peer_beliefs, level):
        """Drop stale/low-information peers when budget forces a low level."""
        if level in ("L3_fp32_ci", "L2_ampq_pool"):
            return peer_beliefs
        kept = []
        for pid, pb in peer_beliefs.items():
            importance = 0.5 * kl(local_belief, pb) + 0.5 * entropy(pb)
            if importance >= self.importance_thresh:
                kept.append((pid, pb))
        return dict(kept)


# --------------------------------------------------------- one control step
def run(seed=7, steps=600, n_agents=4, K=5, deadline_ms=8.0):
    rng = random.Random(seed)
    prior = normalize([0.22, 0.18, 0.25, 0.20, 0.15])
    true_intent = 2

    # Per-agent belief state (baseline and qrt)
    base_beliefs = {i: prior[:] for i in range(n_agents)}
    qrt_beliefs = {i: prior[:] for i in range(n_agents)}
    sched = RTFusionScheduler(deadline_ms=deadline_ms)

    metrics = {
        "base": defaultdict(float), "qrt": defaultdict(float),
        "base_lat": [], "qrt_lat": [],
    }
    q_errs = []
    bits_hist = []

    for t in range(steps):
        if t > 0 and t % 180 == 0:
            true_intent = (true_intent + 1 + rng.randrange(K - 1)) % K

        obs = {}
        for i in range(n_agents):
            logits = [rng.gauss(0.0, 1.0) for _ in range(K)]
            # correct intent gets a signal; occasionally an agent is noisy
            snr = 2.4 if rng.random() > 0.1 else 0.6
            logits[true_intent] += snr
            lik = softmax(logits)
            obs[i] = lik

        # ---------------- baseline DIM-MW: fp32, full CI, no deadline awareness
        local_base = {}
        for i in range(n_agents):
            lb = [prior[k] * obs[i][k] for k in range(K)]
            local_base[i] = normalize(lb)
        all_base = list(local_base.values())
        fused_base = fuse_cov_intersection(all_base)
        lat_b = FIDELITY["L3_fp32_ci"][0] + FIDELITY["L3_fp32_ci"][1] * n_agents \
            + rng.gauss(0.0, 1.0)
        lat_b = max(0.2, lat_b)
        metrics["base_lat"].append(lat_b)
        miss_b = lat_b > deadline_ms
        for i in range(n_agents):
            if miss_b:
                # deadline miss -> actuator reuses stale previous belief
                base_beliefs[i] = base_beliefs[i]
            else:
                base_beliefs[i] = fused_base
            metrics["base"]["correct"] += (max(range(K), key=lambda k: base_beliefs[i][k]) == true_intent)
        metrics["base"]["miss"] += miss_b
        metrics["base"]["lat"] += lat_b

        # ---------------- QRT-DIM: adaptive bits + deadline-aware anytime fusion
        local_qrt = {}
        qbits = {}
        for i in range(n_agents):
            lb = [prior[k] * obs[i][k] for k in range(K)]
            lb = normalize(lb)
            local_qrt[i] = lb
            qbits[i] = adaptive_bits(lb)
            bits_hist.append(qbits[i])
        # jitter of upstream perception reduces remaining budget
        remaining = deadline_ms - abs(rng.gauss(0.0, 0.9))
        level = sched.choose(local_qrt[0], {j: local_qrt[j] for j in range(1, n_agents)}, remaining)
        peers_sel = sched.select_peers(local_qrt[0], {j: local_qrt[j] for j in range(1, n_agents)}, level)
        beliefs_in = [local_qrt[0]] + list(peers_sel.values())
        bits_in = [qbits[0]] + [qbits[int(pid)] for pid in peers_sel.keys()]

        if level == "L0_local":
            fused_qrt = local_qrt[0][:]
            lat_q = FIDELITY["L0_local"][0]
            used_bits = 0
        elif level == "L1_q4_pool":
            fused_qrt = fuse_log_pool(beliefs_in, [4] * len(beliefs_in))
            lat_q = predict_latency(level, len(peers_sel), 4) + abs(rng.gauss(0, 0.25))
            used_bits = 4
        elif level == "L2_ampq_pool":
            fused_qrt = fuse_log_pool(beliefs_in, bits_in)
            lat_q = predict_latency(level, len(peers_sel), sum(bits_in) / len(bits_in)) \
                + abs(rng.gauss(0, 0.25))
            used_bits = sum(bits_in) / len(bits_in)
        else:  # L3
            fused_qrt = fuse_cov_intersection(beliefs_in)
            lat_q = predict_latency(level, len(peers_sel), 32) + abs(rng.gauss(0, 0.5))
            used_bits = 32
        lat_q = max(0.2, lat_q)
        metrics["qrt_lat"].append(lat_q)
        miss_q = lat_q > deadline_ms
        for i in range(n_agents):
            if not miss_q:
                qrt_beliefs[i] = fused_qrt
            metrics["qrt"]["correct"] += (max(range(K), key=lambda k: qrt_beliefs[i][k]) == true_intent)
        metrics["qrt"]["miss"] += miss_q
        metrics["qrt"]["lat"] += lat_q
        metrics["qrt"]["bits"] += used_bits

        # quantization error on fused belief
        if level in ("L1_q4_pool", "L2_ampq_pool"):
            fp32_ref = fuse_cov_intersection(beliefs_in)
            q_errs.append(kl(fused_qrt, fp32_ref))
        else:
            q_errs.append(0.0)

    out = {}
    for tag in ("base", "qrt"):
        lats = sorted(metrics[tag + "_lat"])
        out[tag] = {
            "acc": metrics[tag]["correct"] / (steps * n_agents),
            "miss_rate": metrics[tag]["miss"] / steps,
            "avg_lat_ms": sum(lats) / len(lats),
            "p95_lat_ms": lats[int(0.95 * (len(lats) - 1))],
        }
    out["qrt"]["avg_bits"] = metrics["qrt"]["bits"] / steps
    out["qrt"]["avg_kl_qerr"] = sum(q_errs) / len(q_errs)
    out["qrt"]["sched_stats"] = dict(sched.stats)
    out["qrt"]["bandwidth_ratio"] = out["qrt"]["avg_bits"] / 32.0
    out["qrt"]["max_bits_hist"] = bits_hist[:10]
    out["config"] = dict(seed=seed, steps=steps, n_agents=n_agents, K=K, deadline=deadline_ms)
    return out


if __name__ == "__main__":
    import json
    res = run()
    print(json.dumps(res, indent=2, ensure_ascii=False))


def weight_quant_demo(seed=11):
    """Per-tensor symmetric integer quantization of the likelihood model."""
    rng = random.Random(seed)
    K, d = 5, 16
    W = [[rng.gauss(0.0, 1.0) for _ in range(d)] for _ in range(K)]
    inputs = [[rng.gauss(0.0, 1.0) for _ in range(d)] for _ in range(400)]
    ref = [max(range(K), key=lambda k: sum(W[k][j] * x[j] for j in range(d)))
           for x in inputs]
    out = {}
    for bits in (8, 4):
        qmax = (1 << (bits - 1)) - 1
        maxabs = max(abs(w) for row in W for w in row)
        step = maxabs / qmax
        Wq = [[round(w / step) * step for w in row] for row in W]
        pred = [max(range(K), key=lambda k: sum(Wq[k][j] * x[j] for j in range(d)))
                for x in inputs]
        agree = sum(p == r for p, r in zip(pred, ref)) / len(ref)
        rel_err = sum((W[k][j] - Wq[k][j]) ** 2 for k in range(K) for j in range(d)) \
            / sum(W[k][j] ** 2 for k in range(K) for j in range(d))
        out[f"int{bits}"] = {
            "top1_agreement": round(agree, 4),
            "rel_sq_weight_err": round(rel_err, 6),
        }
    return out
