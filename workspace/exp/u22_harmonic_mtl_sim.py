#!/usr/bin/env python3
"""U22 灵感轮（谐波减速器 / 多任务学习）合成仿真 sanity check。

三个可复算的小实验（纯标准库，无外部依赖）：
  A. 换向回差（dead-zone / lost motion）与补偿的跟踪误差；
  B. 谐波（DCT）截断对动作抖动 / 方向反转次数的影响；
  C. 频带分解多任务学习 vs 池化共享 vs 逐任务独立（负迁移 / 样本效率）。

注意：全部为合成模型上的模拟，数字仅用于说明命题方向，不是实机测量。
输出 exp/u22_harmonic_mtl_results.json。
"""
import json
import math
import random

random.seed(20261214)
OUT = "exp/u22_harmonic_mtl_results.json"

# ---------------------------------------------------------------- 通用工具
def mean(xs):
    return sum(xs) / len(xs)


def rms(xs):
    return math.sqrt(sum(x * x for x in xs) / len(xs))


def solve(a, b):
    """高斯消元（部分主元），解 a x = b。a 为 list[list[float]]。"""
    n = len(a)
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(m[r][c]))
        m[c], m[p] = m[p], m[c]
        d = m[c][c]
        if abs(d) < 1e-15:
            continue
        for j in range(c, n + 1):
            m[c][j] /= d
        for r in range(n):
            if r != c and m[r][c] != 0.0:
                f = m[r][c]
                for j in range(c, n + 1):
                    m[r][j] -= f * m[c][j]
    return [m[i][n] for i in range(n)]


def ridge_fit(X, Y, lam):
    """多输出岭回归：W = (X^T X + lam I)^-1 X^T Y。X: n x p, Y: n x q -> W: p x q。"""
    p = len(X[0])
    q = len(Y[0])
    XtX = [[0.0] * p for _ in range(p)]
    XtY = [[0.0] * q for _ in range(p)]
    for x, y in zip(X, Y):
        for i in range(p):
            for j in range(p):
                XtX[i][j] += x[i] * x[j]
            for k in range(q):
                XtY[i][k] += x[i] * y[k]
    for i in range(p):
        XtX[i][i] += lam
    cols = []
    for k in range(q):
        cols.append(solve([row[:] for row in XtX], [XtY[i][k] for i in range(p)]))
    # 转成 W[p][q]
    return [[cols[k][i] for k in range(q)] for i in range(p)]


def ridge_pred(W, x):
    return [sum(W[i][k] * x[i] for i in range(len(x))) for k in range(len(W[0]))]


# ---------------------------------------------------------------- A. 回差
def sim_backlash(trials=400, b=0.30, alpha=0.55, T=240):
    """位置伺服 + 死区（lost motion）。单位：mrad（输出轴角）。
    参考轨迹含多次换向，模拟抓取-接近-退回的往复。
    """
    errs = {"ideal": [], "uncomp": [], "comp_exact": [], "comp_lo": [], "comp_hi": []}
    for _ in range(trials):
        q = 0.0
        qs = {"ideal": 0.0, "uncomp": 0.0, "comp_exact": 0.0, "comp_lo": 0.0, "comp_hi": 0.0}
        e_hist = {k: [] for k in errs}
        # 参考：若干段带换向的平滑运动
        ref = []
        for seg in range(6):
            amp = random.uniform(0.6, 2.2)
            n = T // 6
            for i in range(n):
                phase = i / max(1, n - 1)
                if seg % 2 == 0:
                    ref.append(amp * (3 * phase * phase - 2 * phase ** 3))
                else:
                    ref.append(amp * (1 - (3 * phase * phase - 2 * phase ** 3)))
        base = ref[0]
        ref = [r - base for r in ref]
        for a in ref:
            # ideal
            qs["ideal"] += alpha * (a - qs["ideal"])
            # uncompensated dead-zone servo
            e = a - qs["uncomp"]
            ex = 0.0 if abs(e) <= b else e - math.copysign(b, e)
            qs["uncomp"] += alpha * ex
            # compensated variants
            for key, bh in (("comp_exact", b), ("comp_lo", 0.8 * b), ("comp_hi", 1.2 * b)):
                q = qs[key]
                e = a - q
                a_cmd = a + (math.copysign(bh, e) if e != 0 else 0.0)
                e2 = a_cmd - q
                ex2 = 0.0 if abs(e2) <= b else e2 - math.copysign(b, e2)
                qs[key] = q + alpha * ex2
            for k in e_hist:
                # 跟踪误差相对理想（无死区、无滞后）轨迹
                e_hist[k].append(qs[k] - qs["ideal"])
        for k in errs:
            errs[k].extend(e_hist[k])
    return {k: rms(v) for k, v in errs.items()}


# ---------------------------------------------------------------- B. 谐波截断
def dct_basis(K):
    Phi = [[0.0] * K for _ in range(K)]
    for n in range(K):
        for k in range(K):
            a = math.sqrt(1.0 / K) if k == 0 else math.sqrt(2.0 / K)
            Phi[n][k] = a * math.cos(math.pi / K * (n + 0.5) * k)
    return Phi


def sim_harmonic(K=16, trials=800):
    Phi = dct_basis(K)
    rows = []
    for L in range(1, K + 1):
        recon_err, jerk_raw, jerk_sm, revs = [], [], [], []
        for _ in range(trials):
            # 低频“意图” + 高频“遥操作抖动/噪声”
            c_true = [0.0] * K
            c_true[0] = random.uniform(-1, 1)
            c_true[1] = random.uniform(-1, 1)
            c_true[2] = random.uniform(-0.6, 0.6)
            clean = [sum(Phi[n][k] * c_true[k] for k in range(K)) for n in range(K)]
            noisy = [clean[n] + random.gauss(0, 0.06) for n in range(K)]
            cn = [sum(Phi[n][k] * noisy[n] for n in range(K)) for k in range(K)]
            sm = [sum(Phi[n][k] * (cn[k] if k < L else 0.0) for k in range(K)) for n in range(K)]
            recon_err.append(rms([sm[n] - clean[n] for n in range(K)]))
            jr = [(noisy[n + 1] - 2 * noisy[n] + noisy[n - 1]) for n in range(1, K - 1)]
            js = [(sm[n + 1] - 2 * sm[n] + sm[n - 1]) for n in range(1, K - 1)]
            jerk_raw.append(rms(jr))
            jerk_sm.append(rms(js))
            d = [noisy[n + 1] - noisy[n] for n in range(K - 1)]
            revs.append(sum(1 for i in range(1, len(d)) if d[i] * d[i - 1] < 0))
        rows.append({
            "L": L,
            "recon_rms": mean(recon_err),
            "jerk_raw": mean(jerk_raw),
            "jerk_smoothed": mean(jerk_sm),
            "jerk_ratio": mean(jerk_sm) / mean(jerk_raw),
            "dir_reversals_mean": mean(revs),
        })
    return rows


# ---------------------------------------------------------------- C. 分频多任务
def make_mtl(T=8, K=10, L0=3, xd=10, N=20, seed=7):
    rnd = random.Random(seed)
    W_low = [[rnd.gauss(0, 1) for _ in range(xd)] for _ in range(L0)]
    W_high, mu_high = {}, {}
    for t in range(T):
        scale = 0.4 + 1.6 * (t / max(1, T - 1))       # 不同任务的接触高频强度不同
        W_high[t] = [[scale * rnd.gauss(0, 1) for _ in range(xd)] for _ in range(K - L0)]
        mu_high[t] = [scale * 0.8 * rnd.gauss(0, 1) for _ in range(K - L0)]
    data = {}
    for t in range(T):
        X, Y = [], []
        for _ in range(N + 200):
            x = [rnd.gauss(0, 1) for _ in range(xd)]
            c = [0.0] * K
            for k in range(L0):
                c[k] = sum(W_low[k][i] * x[i] for i in range(xd))
            extra = [sum(W_high[t][j][i] * x[i] for i in range(xd)) + mu_high[t][j]
                     for j in range(K - L0)]
            for j in range(K - L0):
                c[L0 + j] = extra[j]
            c = [v + rnd.gauss(0, 0.05) for v in c]
            X.append(x)
            Y.append(c)
        data[t] = (X[:N], Y[:N], X[N:], Y[N:])   # train / test
    return data, L0


def mse_on(W, X, Y, sl=None):
    se = []
    for x, y in zip(X, Y):
        p = ridge_pred(W, x)
        idx = range(len(y)) if sl is None else sl
        for k in idx:
            se.append((p[k] - y[k]) ** 2)
    return mean(se)


def sim_mtl(lam=1.0):
    T, K, L0 = 8, 10, 3
    data, L0 = make_mtl(T=T, K=K, L0=L0)
    Xall = [x for t in range(T) for x in data[t][0]]
    Yall = [y for t in range(T) for y in data[t][1]]
    # 1) 池化共享（无 task 条件）
    W_pool = ridge_fit(Xall, Yall, lam)
    # 2) 逐任务独立（full per-task）
    W_task = {t: ridge_fit(data[t][0], data[t][1], lam) for t in range(T)}
    # 3) 分频：共享低带 + 逐任务高带
    W_low_shared = ridge_fit(Xall, [y[:L0] for y in Yall], lam)
    W_high_task = {}
    for t in range(T):
        W_high_task[t] = ridge_fit(data[t][0], [y[L0:] for y in data[t][1]], lam)

    res = {"pooled_full": [], "task_full": [], "factorized": []}
    low = {"pooled_full": [], "task_full": [], "factorized": []}
    high = {"pooled_full": [], "task_full": [], "factorized": []}
    for t in range(T):
        Xte, Yte = data[t][2], data[t][3]
        # pooled
        res["pooled_full"].append(mse_on(W_pool, Xte, Yte))
        low["pooled_full"].append(mse_on(W_pool, Xte, Yte, range(L0)))
        high["pooled_full"].append(mse_on(W_pool, Xte, Yte, range(L0, K)))
        # per-task full
        res["task_full"].append(mse_on(W_task[t], Xte, Yte))
        low["task_full"].append(mse_on(W_task[t], Xte, Yte, range(L0)))
        high["task_full"].append(mse_on(W_task[t], Xte, Yte, range(L0, K)))
        # factorized
        se, sel, seh = [], [], []
        for x, y in zip(Xte, Yte):
            pl = ridge_pred(W_low_shared, x)
            ph = ridge_pred(W_high_task[t], x)
            p = pl + ph
            for k in range(K):
                e = (p[k] - y[k]) ** 2
                se.append(e)
                if k < L0:
                    sel.append(e)
                else:
                    seh.append(e)
        res["factorized"].append(mean(se))
        low["factorized"].append(mean(sel))
        high["factorized"].append(mean(seh))
    out = {}
    for m in res:
        out[m] = {
            "total_mse": mean(res[m]),
            "low_mse": mean(low[m]),
            "high_mse": mean(high[m]),
            "worst_task_mse": max(res[m]),
        }
    return out


def main():
    a = sim_backlash()
    b = sim_harmonic()
    c = sim_mtl()
    # 回差换算：0.4 m 力臂，1 mrad = 0.001 rad -> 0.4 mm
    lever_mm_per_mrad = 0.4
    a_summary = {
        "rms_error_mrad": a,
        "rms_error_mm_at_0.4m": {k: v * lever_mm_per_mrad for k, v in a.items()},
        "deadzone_b_mrad": 0.30,
    }
    # 谐波：挑 L=4,6 与原始对比
    by_L = {row["L"]: row for row in b}
    b_summary = {
        "K": 16,
        "raw_jerk_rms": by_L[16]["jerk_raw"],
        "L4": by_L[4],
        "L6": by_L[6],
        "L8": by_L[8],
        "jerk_ratio_L4": by_L[4]["jerk_ratio"],
        "jerk_ratio_L6": by_L[6]["jerk_ratio"],
        "recon_rms_L4": by_L[4]["recon_rms"],
        "recon_rms_L6": by_L[6]["recon_rms"],
        "revs_raw_vs_L4": [mean([r["dir_reversals_mean"] for r in [by_L[16]]]),
                           by_L[4]["dir_reversals_mean"]],
    }
    payload = {
        "note": "Synthetic sanity checks only; NOT real-robot measurements.",
        "A_backlash": a_summary,
        "B_harmonic_truncation": b_summary,
        "B_table": b,
        "C_frequency_factorized_MTL": c,
        "C_setup": {"T": 8, "K": 10, "L0_low_band": 3, "x_dim": 10, "N_train_per_task": 20,
                    "ridge_lambda": 1.0},
    }
    with open(OUT, "w") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(json.dumps({
        "A_backlash": a_summary,
        "B_harmonic_truncation": b_summary,
        "C_frequency_factorized_MTL": c,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
