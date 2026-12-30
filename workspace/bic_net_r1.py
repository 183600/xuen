#!/usr/bin/env python3
"""BIC-Net: Balance-Impedance Coupled Control (新循环第 1 轮)
灵感词：平衡控制 / 阻抗控制

核心思想：
  把“平衡裕度（ZMP 到支撑多边形边界的距离）”作为阻抗参数的在线约束，
  用 BIC-Net 预测 (k, d)，再经平衡-阻抗安全投影层（软化刚度 + 膨胀阻尼
  + 能量罐）修正，使柔顺交互不破坏平衡，平衡恢复又不需要牺牲接触跟踪。
"""

import numpy as np
from collections import defaultdict

DT = 0.005
T_END = 5.0
G = 9.81
M = 1.5            # 机器人等效质量
H_COM = 0.8        # CoM 高度
W_SUPPORT = 0.10   # 支撑半宽
K_ENV = 1500.0     # 环境接触刚度
M_EE = 0.6         # 末端等效质量
E_REF = 0.015      # 期望接触压缩量
CPL = 0.05         # 接触反力向 CoM 的耦合系数
E_TANK_MAX = 0.30  # 能量罐上限


# ---------------------------------------------------------------- 被控对象
class BalanceImpedancePlant:
    """倒立摆平衡 + 末端柔顺接触的耦合仿真对象。"""

    def __init__(self, seed: int = 0):
        self.rng = np.random.RandomState(seed)
        self.reset(seed)

    def reset(self, seed: int = 0):
        self.rng = np.random.RandomState(seed)
        self.x = 0.0        # CoM 偏移
        self.v = 0.0        # CoM 速度
        self.e = 0.0        # 接触压缩量
        self.ev = 0.0       # 接触压缩速度
        self.t = 0.0
        self.tipover = False
        self.peak_force = 0.0
        self.zmp_violations = 0
        self.track_sq = 0.0
        self.n_track = 0
        # 每回合 2~3 次随机推力扰动
        self.pushes = []
        n_push = self.rng.randint(2, 4)
        for _ in range(n_push):
            t0 = self.rng.uniform(0.5, T_END - 0.6)
            dur = self.rng.uniform(0.08, 0.14)
            mag = self.rng.uniform(1.0, 2.8) * self.rng.choice([-1.0, 1.0])
            self.pushes.append((t0, dur, mag))

    def push_force(self):
        f = 0.0
        for t0, dur, mag in self.pushes:
            if t0 <= self.t < t0 + dur:
                f += mag
        return f

    def contact_force(self):
        return K_ENV * max(self.e, 0.0)

    def reaction_acc(self):
        return CPL * self.contact_force() / M

    def step(self, k: float, d: float, kp: float, kd: float):
        # 平衡 PD 力矩 -> 期望 CoM 加速度，并按 ZMP 约束裁剪
        f_push = self.push_force()
        a_dist = f_push / M + self.reaction_acc()
        a_cmd = -kp * self.x - kd * self.v
        # ZMP = x - (H/G)(a_cmd + a_dist)，要求 |ZMP| <= W_SUPPORT
        a_lo = (G / H_COM) * (self.x - W_SUPPORT) - a_dist
        a_hi = (G / H_COM) * (self.x + W_SUPPORT) - a_dist
        a_feas = np.clip(a_cmd, a_lo, a_hi)
        a_com = a_feas + a_dist
        zmp = self.x - (H_COM / G) * a_com
        margin = W_SUPPORT - abs(zmp)
        if margin < 0:
            self.zmp_violations += 1
            self.tipover = True
        # 末端阻抗-环境接触动力学
        e_pen = max(self.e, 0.0)
        f_env = K_ENV * e_pen
        a_ee = (k * (E_REF - self.e) - d * self.ev - f_env) / M_EE
        # 半隐式欧拉
        self.v += a_com * DT
        self.x += self.v * DT
        self.ev += a_ee * DT
        self.e += self.ev * DT
        if abs(self.x) > 0.5:
            self.tipover = True
        self.peak_force = max(self.peak_force, f_env)
        self.track_sq += (self.e - E_REF) ** 2
        self.n_track += 1
        self.t += DT
        return margin, f_env, zmp

    def min_available_margin(self):
        x, v = self.x, self.v
        zmp_static = x + (H_COM / G) * (0.0)
        return W_SUPPORT - abs(x)


# ---------------------------------------------------------------- BIC-Net
class BICNet:
    """2 层 tanh MLP：状态 -> (log k, log d)。"""

    def __init__(self, hidden: int = 24, seed: int = 7):
        rng = np.random.RandomState(seed)
        self.W1 = rng.randn(5, hidden) * 0.5
        self.b1 = np.zeros(hidden)
        self.W2 = rng.randn(hidden, 2) * 0.3
        self.b2 = np.array([np.log(600.0), np.log(25.0)])

    def _features(self, x, v, margin, f_ext, track_err):
        return np.array([
            np.clip(x / W_SUPPORT, -2, 2),
            np.clip(v / 0.5, -2, 2),
            np.clip(margin / W_SUPPORT, -1, 2),
            np.clip(f_ext / 10.0, -2, 2),
            np.clip(track_err / E_REF, -2, 2),
        ])

    def forward(self, feat):
        z = np.tanh(feat @ self.W1 + self.b1)
        out = z @ self.W2 + self.b2
        return out, z

    def predict(self, feat):
        out, _ = self.forward(feat)
        k = float(np.exp(np.clip(out[0], np.log(100), np.log(1800))))
        d = float(np.exp(np.clip(out[1], np.log(8), np.log(80))))
        return k, d

    def fit(self, X, Y, lr=0.05, epochs=400):
        """监督回归到 oracle 标签 (log k*, log d*) 。"""
        n = len(X)
        for _ in range(epochs):
            out, z = self.forward(X)
            err = out - Y
            grad_out = 2.0 * err / n
            gW2 = z.T @ grad_out
            gb2 = grad_out.sum(0)
            dz = (grad_out @ self.W2.T) * (1 - z ** 2)
            gW1 = X.T @ dz
            gb1 = dz.sum(0)
            for p, g in ((self.W1, gW1), (self.b1, gb1),
                         (self.W2, gW2), (self.b2, gb2)):
                p -= lr * g


def oracle_label(x, v, margin, f_ext, track_err):
    """离线 oracle：在 (k,d) 网格上短视评估平衡风险与跟踪误差。"""
    best = None
    for k in (150.0, 300.0, 600.0, 900.0, 1300.0):
        for d in (10.0, 20.0, 35.0, 55.0):
            # 静态接触压缩近似：e_ss = k*E_REF/(k+K_ENV)
            e_ss = k * E_REF / (k + K_ENV)
            f_ss = K_ENV * e_ss
            a_react = CPL * f_ss / M
            # 捕获点裕度惩罚：当捕获点裕度小且接触反力大时风险高
            risk = max(0.0, 0.02 - (margin - (H_COM / G) * a_react)) * 120.0
            # 瞬态力冲击近似（阻尼越小冲击越大）
            trans = abs(k * E_REF) / max(d, 1.0) * 0.01
            cost = ((e_ss - E_REF) / E_REF) ** 2 + 0.6 * risk + 0.2 * trans
            if best is None or cost < best[0]:
                best = (cost, k, d)
    return np.log(best[1]), np.log(best[2])


def collect_oracle_data(n_samples=400, seed=3):
    rng = np.random.RandomState(seed)
    X, Y = [], []
    for _ in range(n_samples):
        x = rng.uniform(-0.09, 0.09)
        v = rng.uniform(-0.6, 0.6)
        omega0 = np.sqrt(G / H_COM)
        margin = W_SUPPORT - abs(x + v / omega0)
        f_ext = rng.uniform(0.0, 10.0)
        terr = rng.uniform(0.0, E_REF * 1.5)
        X.append([np.clip(x / W_SUPPORT, -2, 2),
                  np.clip(v / 0.5, -2, 2),
                  np.clip(margin / W_SUPPORT, -1, 2),
                  np.clip(f_ext / 10.0, -2, 2),
                  np.clip(terr / E_REF, -2, 2)])
        Y.append(oracle_label(x, v, margin, f_ext, terr))
    return np.array(X), np.array(Y)


def train_bic_net():
    X, Y = collect_oracle_data()
    net = BICNet()
    net.fit(X, Y, lr=0.15, epochs=600)
    return net


# ---------------------------------------------------------------- 安全投影
def safety_project(k, d, margin, f_ext, energy_tank, dt):
    """平衡-阻抗安全投影：裕度不足时软化 k、膨胀 d，并受能量罐约束。"""
    m_safe = 0.03
    # 预测接触反力造成的额外 ZMP 漂移（刚度的幅值风险）
    a_react = CPL * (K_ENV * (k * E_REF / (k + K_ENV))) / M
    pred_margin = margin - (H_COM / G) * (abs(a_react) + abs(f_ext) / M)
    if pred_margin < m_safe:
        severity = (m_safe - pred_margin) / m_safe
        k = k * np.exp(-1.2 * min(severity, 2.0))
        d = d * (1.0 + 0.8 * min(severity, 2.0))
        k = max(k, 120.0)
        d = min(d, 80.0)
    # 能量罐：交互功率 > 0 时消耗，过载则进一步阻尼化
    p_int = f_ext * dt
    energy_tank = np.clip(energy_tank - max(p_int, 0.0), 0.0, E_TANK_MAX)
    if energy_tank <= 0.05:
        d = min(d * 1.3, 80.0)
        k = max(k * 0.8, 120.0)
    return k, d, energy_tank


# ---------------------------------------------------------------- 控制器族
class FixedImpedance:
    def __init__(self, k=1200.0, d=35.0):
        self.k, self.d = k, d
        self.name = f"Fixed(k={k:.0f},d={d:.0f})"

    def act(self, state, net=None):
        return self.k, self.d, 9.0, 4.0


class FixedModerate(FixedImpedance):
    def __init__(self):
        super().__init__(k=350.0, d=18.0)
        self.name = "Decoupled(k=350,d=18)"


class BICRaw:
    """仅神经网络输出，无安全投影。"""

    def __init__(self, net):
        self.net = net
        self.name = "BIC-Net(w/o projection)"

    def act(self, state, net=None):
        feat = self.net._features(*state)
        k, d = self.net.predict(feat)
        return k, d, 9.0, 4.0


class BICFull:
    """BIC-Net + 平衡-阻抗安全投影 + 能量罐。"""

    def __init__(self, net):
        self.net = net
        self.name = "BIC-Net + SafetyProjection"
        self.energy_tank = E_TANK_MAX

    def act(self, state, net=None):
        x, v, margin, f_ext, terr = state
        feat = self.net._features(*state)
        k, d = self.net.predict(feat)
        k, d, self.energy_tank = safety_project(
            k, d, margin, f_ext, self.energy_tank, DT)
        return k, d, 9.0, 4.0


# ---------------------------------------------------------------- 执行评估
def run_trial(controller, seed, net):
    plant = BalanceImpedancePlant(seed)
    controller.energy_tank = E_TANK_MAX if hasattr(controller, "energy_tank") else 0.0
    margins, forces, ks, ds, push_ks = [], [], [], [], []
    viol = 0
    while plant.t < T_END and not plant.tipover:
        f_ext = plant.push_force()
        omega0 = np.sqrt(G / H_COM)
        margin_cp = W_SUPPORT - abs(plant.x + plant.v / omega0)
        terr = plant.e - E_REF
        state = (plant.x, plant.v, margin_cp, f_ext, terr)
        if controller.name.startswith("BIC"):
            k, d, kp, kd = controller.act(state, net)
        else:
            k, d, kp, kd = controller.act(state, net)
        margin, f_contact, zmp = plant.step(k, d, kp, kd)
        margins.append(margin)
        forces.append(f_contact)
        ks.append(k)
        ds.append(d)
        if abs(f_ext) > 1e-9:
            push_ks.append(k)
        if abs(zmp) > W_SUPPORT:
            viol += 1
    rms_track = np.sqrt(plant.track_sq / max(plant.n_track, 1))
    return dict(
        success=not plant.tipover,
        peak_force=plant.peak_force,
        rms_track=rms_track,
        min_margin=min(margins) if margins else W_SUPPORT,
        viol_rate=viol / max(len(margins), 1),
        mean_k=float(np.mean(ks)) if ks else 0.0,
        mean_d=float(np.mean(ds)) if ds else 0.0,
        push_k=float(np.mean(push_ks)) if push_ks else 0.0,
        final_track=abs(plant.e - E_REF),
    )


def evaluate(controller, net, n_trials=60):
    results = [run_trial(controller, 100 + i, net) for i in range(n_trials)]
    succ = np.mean([r["success"] for r in results])
    # 综合成功：不翻倒且接触跟踪 RMS < 0.012
    task_succ = np.mean([r["success"] and r["rms_track"] < 0.0115 for r in results])
    return dict(
        name=controller.name,
        balance_succ=succ,
        task_succ=task_succ,
        peak_force=np.mean([r["peak_force"] for r in results]),
        rms_track=np.mean([r["rms_track"] for r in results]),
        min_margin=np.mean([r["min_margin"] for r in results]),
        viol_rate=np.mean([r["viol_rate"] for r in results]),
        mean_k=np.mean([r["mean_k"] for r in results]),
        mean_d=np.mean([r["mean_d"] for r in results]),
        push_k=np.mean([r["push_k"] for r in results]),
    )


def main():
    print("=" * 68)
    print("BIC-Net: 平衡-阻抗耦合控制仿真（新循环第 1 轮）")
    print("=" * 68)
    net = train_bic_net()
    probe = np.array([[0.5, 0.8, 0.3, 0.5, 0.5]])
    k, d = net.predict(probe[0])
    print(f"[BIC-Net] 训练完成，探针状态输出 k={k:.1f} N/m, d={d:.1f} N·s/m")

    controllers = [
        FixedImpedance(k=1200.0, d=35.0),
        FixedModerate(),
        BICRaw(net),
        BICFull(net),
    ]
    rows = [evaluate(c, net) for c in controllers]

    header = (f"{'控制器':<28}{'平衡成功':>9}{'任务成功':>9}{'峰值力(N)':>11}"
              f"{'跟踪RMS':>10}{'最小裕度':>10}{'ZMP违例':>9}{'均k':>8}{'均d':>7}{'扰动窗k':>9}")
    print("\n" + header)
    print("-" * len(header))
    for r in rows:
        print(f"{r['name']:<28}{r['balance_succ']*100:>8.1f}%{r['task_succ']*100:>8.1f}%"
              f"{r['peak_force']:>10.2f}{r['rms_track']:>10.4f}"
              f"{r['min_margin']:>10.4f}{r['viol_rate']*100:>8.2f}%"
              f"{r['mean_k']:>8.1f}{r['mean_d']:>7.1f}{r['push_k']:>9.1f}")
    print("\n[说明] 任务成功 = 不翻倒 且 接触压缩跟踪 RMS < 0.0115 m；"
          "60 回合随机推力，固定种子 100~159。")


if __name__ == "__main__":
    main()
