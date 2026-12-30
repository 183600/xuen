#!/usr/bin/env python3
"""TacEmb-MW: 具身智能 × 力觉传感 的触觉落地意图中间件
灵感循环第 1 轮产物 —— 承接 DIM-MW / Geo-Flex-GNN，将“力觉证据”接入意图信念与柔顺控制。

核心模块：
1. ContactSignatureEncoder: 触觉/力觉信号 -> 接触签名 psi
2. ForceGroundedBelief:     贝叶斯力觉证据落地 P(phi | psi, g)
3. AdmittanceController:    力觉驱动的导纳/刚度自适应 + 力闭合安全滤波
4. TactileSurpriseTrigger:  触觉惊奇事件触发的创新探索与事件通信

运行：PYTHONPATH=.pylibs python tac_emb_mw_r1.py
"""

import numpy as np

# ---------------- 环境参数 ----------------
K = 4                          # 意图数：0=lift, 1=insert, 2=rotate, 3=hold
INTENT_NAMES = ["lift", "insert", "rotate", "hold"]
FORCE_DIM = 6                  # [f_n, f_t, torque, contact_area, slip_rate, stiffness]
GEO_DIM = 2

MU_FORCE = np.array([
    [12.0, 3.0, 1.0, 0.80, 0.05, 0.30],
    [ 8.0, 6.0, 1.5, 0.50, 0.10, 0.70],
    [10.0, 7.0, 3.0, 0.60, 0.15, 0.50],
    [ 6.0, 2.0, 0.5, 0.90, 0.02, 0.20],
])
MU_GEO = np.array([[0.9, 0.1], [0.5, 0.8], [0.55, 0.75], [0.2, 0.9]])
SIGMA_FORCE = np.diag([0.9, 0.6, 0.3, 0.04, 0.02, 0.05])
SIGMA_GEO = np.diag([0.45, 0.45])
FRICTION_MU = 0.5
PEAK_FORCE_LIMIT = 40.0
SURPRISE_TAU = 0.75


def gaussian_loglik(x, mu, cov):
    d = x - mu
    inv = np.linalg.inv(cov)
    sign, logdet = np.linalg.slogdet(cov)
    return -0.5 * (d @ inv @ d + logdet + len(x) * np.log(2 * np.pi))


def entropy(b):
    b = np.clip(b, 1e-12, 1.0)
    return float(-np.sum(b * np.log(b)) / np.log(K))


class ContactSignatureEncoder:
    """归一化 6 维接触签名为单位球特征，供力觉似然与惊奇估计使用。"""
    def __init__(self):
        self.scale = np.array([15.0, 10.0, 4.0, 1.0, 0.3, 1.0])

    def encode(self, raw):
        return np.asarray(raw, dtype=float) / self.scale


class ForceGroundedBelief:
    """DIM-MW 意图信念的力觉落地：b_t(phi) ∝ b_{t-1}(phi) * L_geo * L_force. """
    def __init__(self, use_force=True, beta=2.0):
        self.use_force = use_force
        self.beta = beta
        self.encoder = ContactSignatureEncoder()
        self.b = np.full(K, 1.0 / K)

    def reset(self):
        self.b = np.full(K, 1.0 / K)

    def update(self, geo_obs, force_raw):
        logits = np.zeros(K)
        for k in range(K):
            logits[k] += gaussian_loglik(geo_obs, MU_GEO[k], SIGMA_GEO)
            if self.use_force:
                psi = self.encoder.encode(force_raw)
                mu = self.encoder.encode(MU_FORCE[k])
                d = psi - mu
                logits[k] += self.beta * (-0.5 * np.dot(d, d) / 0.05)
        logits += np.log(np.clip(self.b, 1e-12, 1.0))
        z = logits - logits.max()
        self.b = np.exp(z) / np.exp(z).sum()
        return self.b.copy()


class AdmittanceController:
    """力觉驱动导纳控制：估计 f_t 自适应法向力，接触时降低刚度；可选力闭合安全滤波。"""
    def __init__(self, adaptive_force=True, safety_filter=True, sigma=0.3):
        self.adaptive_force = adaptive_force
        self.safety_filter = safety_filter
        self.sigma = sigma

    def act(self, b, force_raw):
        # 后验加权接触力估计（具身落地）
        f_t_est = float(b @ MU_FORCE[:, 1])
        f_t_obs = max(0.0, float(force_raw[1]))
        if self.adaptive_force:
            f_n_cmd = max(6.0, f_t_est / (FRICTION_MU * 0.6) + 2.0)
        else:
            f_n_cmd = 10.0                      # 几何-only 名义夹持力
        # 柔顺刚度：检测到接触时降低刚度，sigma 控制软体比例
        contact_ratio = min(1.0, f_t_obs / 8.0)
        k_eff = 0.9 - 0.45 * self.sigma * contact_ratio
        # 力闭合安全滤波：使用实时力觉观测校验摩擦锥裕度
        margin = FRICTION_MU * f_n_cmd - f_t_obs
        if self.safety_filter and margin < 1.0:
            f_n_cmd = (f_t_obs + 1.0) / FRICTION_MU
            margin = FRICTION_MU * f_n_cmd - f_t_obs
        return f_n_cmd, k_eff, margin


class TactileSurpriseTrigger:
    """触觉惊奇 S_t = ||psi_t - psi_hat(b_t)|| 触发创新探索与事件通信。"""
    def __init__(self, tau=SURPRISE_TAU):
        self.tau = tau
        self.encoder = ContactSignatureEncoder()
        self.events = 0
        self.hits = 0
        self.steps = 0

    def check(self, belief, force_raw, f_t_true):
        self.steps += 1
        psi = self.encoder.encode(force_raw)
        psi_hat = self.encoder.encode(belief @ MU_FORCE)
        surprise = float(np.linalg.norm(psi - psi_hat))
        fired = surprise > self.tau
        if fired:
            self.events += 1
            # 惊奇触发“重抓握/降刚”探索，若正处于滑移边缘则记为有效创新
            if f_t_true > 0.85 * FRICTION_MU * 10.0:
                self.hits += 1
        return fired, surprise


def simulate(method, n_episodes=60, steps=40, seed=0):
    rng = np.random.default_rng(seed)
    use_force = method in ("tac_no_safety", "tac_full")
    adaptive = method in ("geo_compliance", "tac_no_safety", "tac_full")
    safety = method in ("tac_full",)
    sigma = 0.0 if method == "dim_mw" else 0.3
    trigger = TactileSurpriseTrigger() if use_force else None

    ent_list, acc_list, slip_list, peak_list, succ_list, comm_list = [], [], [], [], [], []
    for _ in range(n_episodes):
        phi = rng.integers(0, K)
        belief = ForceGroundedBelief(use_force=use_force, beta=2.0)
        ctrl = AdmittanceController(adaptive_force=adaptive, safety_filter=safety, sigma=sigma)
        slipped = False
        peak = 0.0
        correct = 0
        events = 0
        for t in range(steps):
            # 意图 Markov 切换
            if rng.random() < 0.08:
                phi = rng.integers(0, K)
            force_raw = MU_FORCE[phi] + rng.multivariate_normal(np.zeros(FORCE_DIM), SIGMA_FORCE)
            geo_obs = MU_GEO[phi] + rng.multivariate_normal(np.zeros(GEO_DIM), SIGMA_GEO)
            b = belief.update(geo_obs, force_raw)
            f_n_cmd, k_eff, margin = ctrl.act(b, force_raw)
            f_t_true = max(0.0, force_raw[1])
            # 滑移：切向负载超过摩擦锥
            if f_t_true > FRICTION_MU * f_n_cmd:
                slipped = True
            # 接触峰值力：刚度越高冲击/超调越大
            peak = max(peak, f_n_cmd * (1.0 + 0.5 * k_eff) + 0.2 * f_t_true)
            if use_force:
                fired, _ = trigger.check(b, force_raw, f_t_true)
                if fired:
                    events += 1
            correct += int(np.argmax(b) == phi)
        ent_list.append(entropy(b))
        acc_list.append(correct / steps)
        slip_list.append(float(slipped))
        peak_list.append(peak)
        succ_list.append(float((not slipped) and peak <= PEAK_FORCE_LIMIT))
        comm_list.append(events / steps if use_force else 1.0)
    return {
        "entropy": float(np.mean(ent_list)),
        "acc": float(np.mean(acc_list)),
        "slip_rate": float(np.mean(slip_list)),
        "peak_force": float(np.mean(peak_list)),
        "success": float(np.mean(succ_list)),
        "comm": float(np.mean(comm_list)),
        "innov_hits": trigger.hits if trigger else 0,
        "events": trigger.events if trigger else 0,
    }


def main():
    methods = ["dim_mw", "geo_compliance", "tac_no_safety", "tac_full"]
    labels = {
        "dim_mw": "DIM-MW (几何-only, 固定刚度)",
        "geo_compliance": "Geo-Flex + 柔顺 (无力觉)",
        "tac_no_safety": "TacEmb-MW 无力闭合安全滤波",
        "tac_full": "TacEmb-MW 完整",
    }
    print("=" * 78)
    print("TacEmb-MW 仿真：触觉落地意图 + 导纳控制 + 事件通信 (60 episodes x 40 steps)")
    print("=" * 78)
    header = f"{'方法':<34}{'熵H':>7}{'意图Acc':>9}{'滑移率':>8}{'峰值力':>8}{'完成率':>8}{'通信/步':>8}"
    print(header)
    print("-" * 78)
    results = {}
    for m in methods:
        r = simulate(m, seed=42)
        results[m] = r
        print(f"{labels[m]:<34}{r['entropy']:>7.3f}{r['acc']:>9.3f}"
              f"{r['slip_rate']:>8.3f}{r['peak_force']:>8.2f}{r['success']:>8.3f}{r['comm']:>8.3f}")
    print("-" * 78)
    full = results["tac_full"]
    print(f"触觉惊奇触发次数={full['events']}，有效创新命中={full['innov_hits']}，"
          f"通信压缩比={1.0 / max(full['comm'], 1e-6):.2f}x")
    base = results["dim_mw"]
    print(f"相对 DIM-MW：意图准确率 +{full['acc'] - base['acc']:.3f}，"
          f"完成率 +{full['success'] - base['success']:.3f}，"
          f"滑移率 {base['slip_rate'] - full['slip_rate']:+.3f}")
    print("=" * 78)


if __name__ == "__main__":
    main()
