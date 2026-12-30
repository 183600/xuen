#!/usr/bin/env python3
"""AffectFlow-MW 小型可运行验证（纯 Python）：
  合成走廊合作任务，演示 情感条件化 + 流匹配 + OT 耦合 的增益。
"""
import math, random

SEED = 20261230
N_TRAIN = 9000
N_TEST = 1200
BATCH = 160
EPOCHS = 22
LR = 0.01

CUE_SD = 0.35
CUE_K = 3
INTENT_FLIP = 0.10
SIGMA_X = 0.10
SIGMA_Y = 0.08
N_EMB = 7  # t 多项式阶

def gauss(rng, mu=0.0, sd=1.0):
    return mu + sd * rng.gauss(0.0, 1.0)

def clip(v, lo, hi):
    return max(lo, min(hi, v))

def expert_mu(phi, alpha):
    return 0.65 + 0.25 * alpha, 0.30 * phi

def sample_context(rng):
    phi = rng.choice((-1.0, 1.0))
    alpha = rng.uniform(-1.0, 1.0)
    cues = [clip(alpha + gauss(rng, 0, CUE_SD), -2.0, 2.0) for _ in range(CUE_K)]
    cue_avg = sum(cues) / CUE_K
    estimator_gain = (1/3) / (1/3 + (CUE_SD**2) / CUE_K)
    alpha_est = clip(estimator_gain * cue_avg, -1.3, 1.3)
    phi_hat = phi if rng.random() > INTENT_FLIP else -phi
    return phi, phi_hat, alpha, alpha_est

def sample_pair(rng):
    phi, phi_hat, alpha, alpha_est = sample_context(rng)
    mux, muy = expert_mu(phi, alpha)
    x1 = gauss(rng, mux, SIGMA_X)
    y1 = gauss(rng, muy, SIGMA_Y)
    return phi, phi_hat, alpha, alpha_est, x1, y1

def is_success(phi, alpha, ax, ay):
    mux, muy = expert_mu(phi, alpha)
    return abs(ax - mux) <= 0.10 and abs(ay - muy) <= 0.20

class FlowModel:
    """线性于特征基的 velocity field：v_dim = w · phi(x,t,c)"""
    def __init__(self, use_affect, degree=6):
        self.use_affect = use_affect
        self.degree = degree
        self.nfeat = 4 * (degree + 1)
        self.w = [0.0] * self.nfeat
    def feats(self, x, t, phi_hat, alpha_est):
        c2 = alpha_est if self.use_affect else 0.0
        f = []
        tp = 1.0
        for _ in range(self.degree + 1):
            f.append(x * tp)      # x * t^k
            tp *= t
        tp = 1.0
        for _ in range(self.degree + 1):
            f.append(phi_hat * tp)
            tp *= t
        tp = 1.0
        for _ in range(self.degree + 1):
            f.append(c2 * tp)
            tp *= t
        tp = 1.0
        for _ in range(self.degree + 1):
            f.append(tp)          # t^k bias
            tp *= t
        return f
    def vel(self, x, t, phi_hat, alpha_est):
        f = self.feats(x, t, phi_hat, alpha_est)
        return sum(w * fi for w, fi in zip(self.w, f))
    def sgd(self, f, err, lr):
        for i in range(len(self.w)):
            self.w[i] += lr * err * f[i]

def train_model(use_affect, ot, dim, data, rng):
    model = FlowModel(use_affect=use_affect)
    for epoch in range(EPOCHS):
        idx = list(range(len(data)))
        rng.shuffle(idx)
        lr = LR * (0.9 ** epoch)
        for start in range(0, len(idx), BATCH):
            batch = [data[i] for i in idx[start:start+BATCH]]
            if ot:
                groups = {}
                for rec in batch:
                    phi, phi_hat, alpha, alpha_est, x1, y1 = rec
                    if use_affect:
                        key = (int(phi_hat), int((alpha_est + 1.3) / 0.325))
                    else:
                        key = (int(phi_hat), 0)
                    groups.setdefault(key, []).append(rec)
                pairs = []
                for key, recs in groups.items():
                    if len(recs) < 2:
                        pairs.extend((r, gauss(rng)) for r in recs)
                        continue
                    recs_sorted = sorted(recs, key=lambda r: r[4] if dim == 0 else r[5])
                    x0s = sorted(gauss(rng) for _ in recs)
                    pairs.extend(zip(recs_sorted, x0s))
            else:
                pairs = [(rec, gauss(rng)) for rec in batch]
            for rec, x0 in pairs:
                phi, phi_hat, alpha, alpha_est, x1, y1 = rec
                x1d = x1 if dim == 0 else y1
                t = rng.random()
                xt = (1.0 - t) * x0 + t * x1d
                f = model.feats(xt, t, phi_hat, alpha_est)
                pred = sum(w * fi for w, fi in zip(model.w, f))
                model.sgd(f, (x1d - x0) - pred, lr)
    return model

def rollout(model, x0, phi_hat, alpha_est, nfe):
    x = x0
    dt = 1.0 / nfe
    t = 0.0
    for _ in range(nfe):
        x = x + dt * model.vel(x, t, phi_hat, alpha_est)
        t += dt
    return x

def eval_deterministic(mx, my, test, nfe, shield=True):
    ok = 0
    err_x = err_y = 0.0
    for phi, phi_hat, alpha, alpha_est in test:
        ax = rollout(mx, 0.0, phi_hat, alpha_est, nfe)
        ay = rollout(my, 0.0, phi_hat, alpha_est, nfe)
        if shield:
            ax = clip(ax, 0.0, 1.0)
            ay = clip(ay, -0.6, 0.6)
        ok += is_success(phi, alpha, ax, ay)
        mux, muy = expert_mu(phi, alpha)
        err_x += (ax - mux) ** 2
        err_y += (ay - muy) ** 2
    n = len(test)
    return ok / n, math.sqrt(err_x / n), math.sqrt(err_y / n)

def eval_dim_mw(test):
    ok = 0
    rng = random.Random(7)
    for phi, phi_hat, alpha, alpha_est in test:
        ax = 0.65 + gauss(rng, 0, 0.02)
        ay = 0.30 * phi_hat + gauss(rng, 0, 0.02)
        ok += is_success(phi, alpha, ax, ay)
    return ok / len(test)

def w1_gaussian_samples(generated, sigma, mu=0.0):
    """生成样本 vs N(0, sigma^2) 的 W1 近似（排序分位差均值）。"""
    gen = sorted(generated)
    n = len(gen)
    # 用分位点 z_q 对应 N(0,sigma^2) 的近似分位表（二分法）
    def norm_ppf(p):
        # Acklam 近似
        if p <= 0: return -8.0
        if p >= 1: return 8.0
        a = [-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02,
             1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00]
        b = [-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02,
             6.680131188771972e+01, -1.328068155288572e+01]
        c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00,
             -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00]
        d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00,
             3.754408661907416e+00]
        plow, phigh = 0.02425, 1 - 0.02425
        if p < plow:
            q = math.sqrt(-2 * math.log(p))
            return (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / \
                   ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
        if p > phigh:
            q = math.sqrt(-2 * math.log(1 - p))
            return -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / \
                    ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
        q = p - 0.5
        r = q * q
        return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q / \
               (((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1)
    err = 0.0
    for i, g in enumerate(gen):
        q = (i + 0.5) / n
        err += abs(g - (mu + sigma * norm_ppf(q)))
    return err / n

def main():
    rng = random.Random(SEED)
    train = [sample_pair(rng) for _ in range(N_TRAIN)]
    test = [sample_context(rng) for _ in range(N_TEST)]

    # 情感编码器质量
    est = [r[3] for r in test]
    true_a = [r[2] for r in test]
    mae = sum(abs(e - t) for e, t in zip(est, true_a)) / len(est)
    print(f"Affect encoder (K={CUE_K}, cue_sd={CUE_SD}): alpha MAE={mae:.3f}")

    models = {}
    specs = [("flow_only", False, False), ("affect_fm", True, False),
             ("affect_ot_fm", True, True)]
    for name, use_affect, ot in specs:
        mx = train_model(use_affect, ot, 0, train, rng)
        my = train_model(use_affect, ot, 1, train, rng)
        models[name] = (mx, my)

    results = {}
    for nfe in (1, 2, 4, 10):
        row = {}
        row["DIM-MW"] = (eval_dim_mw(test), None, None)
        for name, _, _ in specs:
            mx, my = models[name]
            ok, ex, ey = eval_deterministic(mx, my, test, nfe)
            row[name] = (ok, ex, ey)
        results[nfe] = row
        print(f"\nNFE={nfe}")
        for k, v in row.items():
            ok, ex, ey = v
            if ex is None:
                print(f"  {k:14s} success={ok:.3f}")
            else:
                print(f"  {k:14s} success={ok:.3f} RMSE_x={ex:.3f} RMSE_y={ey:.3f}")

    # 分布匹配 W1：固定上下文，比较生成动作分布与专家高斯
    print("\nDistribution W1_x (NFE=10, sigma=0.10) by method:")
    mx_test = {}
    for name, _, _ in specs:
        mx, my = models[name]
        # 在 phi=1, alpha=0.6 上下文，alpha_est≈0.6
        samples = [rollout(mx, gauss(rng), 1.0, 0.6 * 0.0 + 0.6, 10) for _ in range(600)]
        w1 = w1_gaussian_samples(samples, SIGMA_X, mu=0.65 + 0.25 * 0.6)
        mx_test[name] = w1
        print(f"  {name:14s} W1={w1:.3f}")
    print("\nNFE 扫描 W1_x (固定上下文 phi=1, alpha_est=0.6):")
    for name in ("affect_fm", "affect_ot_fm"):
        mx, _ = models[name]
        vals = []
        for nfe in (1, 2, 4, 10):
            samples = [rollout(mx, gauss(rng), 1.0, 0.6, nfe) for _ in range(600)]
            vals.append(round(w1_gaussian_samples(samples, SIGMA_X, mu=0.65 + 0.25 * 0.6), 3))
        print(f"  {name:14s} NFE 1/2/4/10 -> {vals}")

    # 分激活度成功率的增益
    print("\nSuccess by |alpha| bucket (NFE=4):")
    mx, my = models["affect_ot_fm"]
    for lo, hi in [(0.0, 0.4), (0.4, 0.75), (0.75, 1.01)]:
        sub = [r for r in test if lo <= abs(r[2]) < hi]
        ok_ot, _, _ = eval_deterministic(mx, my, sub, 4)
        ok_base = eval_dim_mw(sub)
        print(f"  |alpha|∈[{lo:.2f},{hi:.2f}): DIM-MW={ok_base:.3f} Affect-OT-FM={ok_ot:.3f}")

if __name__ == "__main__":
    main()
