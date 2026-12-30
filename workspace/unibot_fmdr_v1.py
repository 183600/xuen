#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""FD-Overlay v1 — UniBot 新轮（灵感词：流匹配策略 / 域随机化）机制自检

F 层 FlowBudget：
  F1 流匹配 ODE 的 NFE-精度-模式选择曲线（GMM 动作块精确边缘速度场）
  F2 流匹配 NFE 在共享 GPU 多端口（Approach 2）下的排队/预算损耗（闭环 D 秒调度）
D 层 DRAxis：
  D1 5 个域随机化轴的联合覆盖 vs 单轴分层覆盖（样本几何）
  D2 虚假相关下的 DR / 锚点 / 配对一致性（线性流端点代理，固定标注 demo 数）

纯机制级自检（解析速度场 + 蒙特卡洛 + 线性代理），非真机结果。
"""
from __future__ import annotations
import numpy as np


# ===================== F1：流匹配动作块的 NFE-精度曲线 =====================
class GMMFlow:
    """d 维动作块，GMM 先验；线性插值路径 x_t=(1-t)eps+t a 的精确边缘速度场。"""

    def __init__(self, d=16, scale=1.2, sigma_a=0.08):
        self.d = d
        self.sigma = sigma_a
        self.mu = np.zeros((4, d))
        for k in range(4):
            self.mu[k, k] = scale
        self.w = np.ones(4) / 4

    def velocity(self, x, t):
        s = t * t * self.sigma ** 2 + (1 - t) ** 2
        diff = x[..., None, :] - t * self.mu
        logp = -np.sum(diff ** 2, axis=-1) / (2 * s) + np.log(self.w)
        logp -= logp.max(axis=-1, keepdims=True)
        w = np.exp(logp)
        w /= w.sum(axis=-1, keepdims=True)
        c = (t * self.sigma ** 2 - (1 - t)) / s
        cond = self.mu + c * diff
        return np.sum(w[..., None] * cond, axis=-2)

    def integrate(self, x0, nfe):
        x = x0.copy()
        h = 1.0 / nfe
        for i in range(nfe):
            x = x + h * self.velocity(x, i * h)
        return x


def _mode(z, mu):
    return np.argmin(((z[:, None, :] - mu[None, :, :]) ** 2).sum(-1), axis=1)


def part_F1():
    print("=" * 78)
    print("[F1] 流匹配动作块：NFE-精度-模式选择（GMM 4 模式，d=16，精确边缘速度场）")
    fl = GMMFlow()
    rng = np.random.default_rng(1)
    x0 = rng.normal(size=(1500, 16))
    exact = fl.integrate(x0, 400)
    exact_mode = _mode(exact, fl.mu)
    print(f"    精确端点 RMS={np.sqrt((exact ** 2).sum(1).mean()):.2f}；"
          "误差=同初噪下 Euler-NFE 与 NFE=400 端点之差；模式=最近动作模式")
    print(f"    {'NFE':>4s} | {'误差均值':>8s} | {'误差p50':>8s} | {'模式正确率':>10s} | "
          f"{'τ=.30':>6s} | {'τ=.20':>6s} | {'τ=.15':>6s} | {'τ=.10':>6s}")
    for nfe in (1, 2, 4, 6, 8, 10, 15, 20):
        xe = fl.integrate(x0, nfe)
        err = np.linalg.norm(xe - exact, axis=1)
        mm = (_mode(xe, fl.mu) == exact_mode).mean()
        row = " | ".join(f"{(err < t).mean():6.1%}" for t in (0.30, 0.20, 0.15, 0.10))
        print(f"    {nfe:4d} | {err.mean():8.3f} | {np.median(err):8.3f} | "
              f"{mm:10.1%} | {row}")
    print("    解读：模式选择在 NFE≥2 饱和（1 步仅 ~30%）；残差细误差 ~O(1/NFE)——")
    print("    τ=.30 的粗相位 4–6 步足够，τ=.15/.10 的接触/放置相位需 ~12–20 步。")
    print("=" * 78)


# ===================== F2：流匹配 NFE 在共享 GPU 多端口下的排队 =====================
def _sim_queue(nfe_fixed=4, adaptive=False, n_runs=300, ports=3, D=0.8,
               chunks=225, budget=180.0, seed=1):
    """闭环：每端口每 D 秒需要一块；响应迟到则下一请求顺延（stall=max(lat-D,0)）。
    服务时延模型：base=60ms(视觉+VLM 前缀) + 22ms×NFE（3B 级动作头，拟合 GR00T 时序）
    + 15% 抖动；GPU 打嗝 Poisson(0.6)/run、中位 6s、p99 30s。单 GPU 串行服务。"""
    rng = np.random.default_rng(seed)
    base, step = 0.060, 0.022
    stalls, p99s, nfes = [], [], []
    for _ in range(n_runs):
        nh = rng.poisson(0.6)
        hdur = (rng.lognormal(np.log(6.0), np.log(30.0 / 6.0) / 2.326, nh)
                if nh else np.zeros(0))
        ht = np.sort(rng.uniform(0, budget, nh)) if nh else np.zeros(0)
        t_issue = [rng.uniform(0, D) for _ in range(ports)]
        issued = [0] * ports
        finish = [0.0] * ports
        stall = [0.0] * ports
        server_free = 0.0
        hi, hiccup_until = 0, 0.0
        lats, nfe_sum = [], 0
        ewma_wait = ewma_lat = 0.0
        while any(x < chunks for x in issued):
            p = min((i for i in range(ports) if issued[i] < chunks),
                    key=lambda i: t_issue[i])
            a = t_issue[p]
            while hi < len(ht) and ht[hi] <= a:
                hiccup_until = max(hiccup_until, ht[hi] + hdur[hi])
                hi += 1
            if hiccup_until < a:
                hiccup_until = 0.0
            if adaptive:
                nfe = 4
                if ewma_wait > 0.05 or server_free > a + 0.05:
                    nfe = 1
                elif ewma_lat > 0.60 * D:
                    nfe = 2
            else:
                nfe = nfe_fixed
            c = (base + step * nfe) * rng.lognormal(-0.5 * 0.15 ** 2, 0.15)
            start = max(a, server_free, hiccup_until)
            wait = start - a
            fin = start + c
            server_free = fin
            lat = wait + c
            stall[p] += max(lat - D, 0.0)
            lats.append(lat)
            nfe_sum += nfe
            issued[p] += 1
            t_issue[p] = max(a + D, fin)
            ewma_wait = 0.8 * ewma_wait + 0.2 * wait
            ewma_lat = 0.8 * ewma_lat + 0.2 * lat
        stalls.append(np.mean(stall))
        p99s.append(np.percentile(lats, 99))
        nfes.append(nfe_sum / len(lats))
    stalls = np.array(stalls)
    return {
        "stall_mean": float(stalls.mean()),
        "stall_p90": float(np.percentile(stalls, 90)),
        "gt20": float((stalls > 20).mean()),
        "p99_med": float(np.median(p99s)),
        "nfe": float(np.mean(nfes)),
    }


def part_F2():
    print("[F2] 共享 GPU 多端口（N=3，Approach 2；D=0.8s/chunk，225 chunk/run，300 runs）")
    print(f"    {'策略':<14s} | {'预算损耗均值':>10s} | {'p90':>7s} | "
          f"{'>20s概率':>8s} | {'延迟p99中位':>10s} | {'均NFE':>6s}")
    for name, kw in (
        ("固定 NFE=10", dict(nfe_fixed=10)),
        ("固定 NFE=4", dict(nfe_fixed=4)),
        ("固定 NFE=2", dict(nfe_fixed=2)),
        ("固定 NFE=1", dict(nfe_fixed=1)),
        ("自适应 4->1", dict(adaptive=True)),
    ):
        r = _sim_queue(**kw, ports=3, n_runs=300, seed=1)
        print(f"    {name:<14s} | {r['stall_mean']:9.2f}s | {r['stall_p90']:6.2f}s | "
              f"{r['gt20']:8.1%} | {r['p99_med']:9.3f}s | {r['nfe']:6.2f}")
    print("    对照：N=1 独立进程（Approach 1，无共享排队）")
    for nfe in (10, 4):
        r = _sim_queue(nfe_fixed=nfe, ports=1, n_runs=300, seed=1)
        print(f"    {'固定 NFE='+str(nfe):<14s} | {r['stall_mean']:9.2f}s | "
              f"{r['stall_p90']:6.2f}s | {r['gt20']:8.1%} | "
              f"{r['p99_med']:9.3f}s | {r['nfe']:6.2f}")
    print("    解读：3 端口共享单 GPU 时，固定 NFE=10 的服务负载 ρ≈3×(0.28)/0.8≈1.05，")
    print("    排队把预算损耗从 4.2s 放大到 12.9s、p99 从 0.32s 放大到 1.01s；")
    print("    自适应降步（均 NFE≈2.8）找回约 96% 的兜底收益，且默认仍享高精度 NFE=4。")
    print("=" * 78)


# ===================== D1：域随机化的覆盖几何 =====================
def part_D1():
    print("[D1] 5 轴域随机化的覆盖几何（每轴 [0,1]，容差 ε=0.05 → 每轴 10 格）")
    bins, d = 10, 5
    M = bins ** d
    print(f"    5D 联合格数 M={M}；联合样本落入同一格的概率=1/M（N 样本期望覆盖")
    print("    比例≈1-(1-1/M)^N，独立抽样上界），单轴分层样本只覆盖各轴边缘。")
    print(f"    {'N':>6s} | {'5D联合覆盖(均匀全轴DR)':>22s} | "
          f"{'单轴每轴样本数(20%锚点)':>22s} | {'单轴10格覆盖':>12s}")
    for N in (320, 3200, 32000):
        joint = 1 - (1 - 1 / M) ** N
        n_axis = int(round(0.8 * N / d))
        axis_cov = 1 - (1 - 1 / bins) ** n_axis
        print(f"    {N:6d} | {joint:22.1%} | {n_axis:22d} | {axis_cov:12.1%}")
    print("    解读：官方 5 类泛化若分轴评测（每类只动一轴），单轴分层在 N=320 就")
    print("    接近全覆盖；但若隐藏测试复合两轴以上，单轴样本对联合格的覆盖为 0，")
    print("    均匀全轴 DR 在 N=32000 也只覆盖 ~27% 联合格——必须显式加入少量两轴组合。")
    print("=" * 78)


# ===================== D2：虚假相关下的 DR / 锚点 / 配对一致性 =====================
def _dr_run(seed=0, N=250, U=32, lam=0.5, noise=0.10):
    """线性流端点代理：a = W_task[task] + W_g g（u 为纯视觉/干扰 nuisance）。
    clean 数据中 u 与 task 存在虚假相关；OOD 测试中 u 独立漂移。"""
    rng = np.random.default_rng(seed)
    T, A, G = 32, 4, 2
    W_task = rng.normal(0, 1.0, (T, A))
    W_g = rng.normal(0, 0.8, (G, A))
    U_task = rng.normal(0, 1.0, (T, U))
    nf = T + G + U

    def phi(t, g, u):
        z = np.zeros((len(t), nf))
        z[np.arange(len(t)), t] = 1
        z[:, T:T + G] = g
        z[:, T + G:] = u
        return z

    def y(t, g):
        return W_task[t] + g @ W_g

    def fit(P, yy, D=None, lam_c=0.0):
        M = P.T @ P + lam * np.eye(nf)
        if D is not None:
            M = M + lam_c * (D.T @ D)
        return np.linalg.solve(M, P.T @ yy)

    def make(strat):
        t = rng.integers(0, T, N)
        g = np.zeros((N, G))
        u = np.zeros((N, U))
        if strat == "clean":
            g[:] = rng.normal(0, 0.15, (N, G))
            u[:] = U_task[t] + rng.normal(0, noise, (N, U))
        elif strat == "uniform":
            g[:] = rng.normal(0, 0.4, (N, G))
            u[:] = rng.normal(0, 1.0, (N, U))
        elif strat == "uniform_anchor":
            sel = rng.random(N) < 0.2
            g[sel] = rng.normal(0, 0.15, (sel.sum(), G))
            u[sel] = U_task[t[sel]] + rng.normal(0, noise, (sel.sum(), U))
            g[~sel] = rng.normal(0, 0.4, ((~sel).sum(), G))
            u[~sel] = rng.normal(0, 1.0, ((~sel).sum(), U))
        else:  # axis：15% 锚点 + 30% 几何 + 55% 单 nuisance 组（4 组 ×8 维）
            sel = rng.random(N)
            cl, geo, nui = sel < 0.15, (sel >= 0.15) & (sel < 0.45), sel >= 0.45
            g[cl] = rng.normal(0, 0.15, (cl.sum(), G))
            u[cl] = rng.normal(0, noise, (cl.sum(), U))
            g[geo] = rng.normal(0, 0.4, (geo.sum(), G))
            u[geo] = rng.normal(0, noise, (geo.sum(), U))
            g[nui] = rng.normal(0, 0.15, (nui.sum(), G))
            for idx in np.where(nui)[0]:
                k = rng.integers(0, 4)
                u[idx, k * 8:(k + 1) * 8] = rng.normal(0, 1.0, 8)
                u[idx, np.r_[0:k * 8, (k + 1) * 8:U]] = rng.normal(0, noise, U - 8)
        return t, g, u

    res = {}
    t, g, u = make("clean")
    res["clean"] = fit(phi(t, g, u), y(t, g))
    t, g, u = make("uniform")
    res["uniform"] = fit(phi(t, g, u), y(t, g))
    t, g, u = make("uniform_anchor")
    res["uniform+anchor"] = fit(phi(t, g, u), y(t, g))
    t, g, u = make("axis")
    P = phi(t, g, u)
    yy = y(t, g)
    res["axis"] = fit(P, yy)
    u2 = u.copy()
    for idx in range(N):
        k = rng.integers(0, 4)
        u2[idx, k * 8:(k + 1) * 8] = rng.normal(0, 1.0, 8)
    res["axis+cons"] = fit(P, yy, D=P - phi(t, g, u2), lam_c=1.0)

    def ev(beta, dist, ns=4000):
        t = rng.integers(0, T, ns)
        g = np.zeros((ns, G))
        u = np.zeros((ns, U))
        if dist == "nominal":
            g[:] = rng.normal(0, 0.15, (ns, G))
            u[:] = U_task[t] + rng.normal(0, noise, (ns, U))
        elif dist == "position":
            g[:] = rng.normal(0, 0.5, (ns, G))
            u[:] = U_task[t] + rng.normal(0, noise, (ns, U))
        elif dist == "nuisance":
            g[:] = rng.normal(0, 0.15, (ns, G))
            u[:] = rng.normal(0, 1.5, (ns, U))
        else:
            g[:] = rng.normal(0, 0.5, (ns, G))
            u[:] = rng.normal(0, 1.5, (ns, U))
        err = np.linalg.norm(phi(t, g, u) @ beta - y(t, g), axis=1)
        return float((err < 0.35).mean())

    return {name: (
        {d: ev(beta, d) for d in ("nominal", "position", "nuisance", "combo")},
        float(np.linalg.norm(beta[T + G:]))
    ) for name, beta in res.items()}


def part_D2():
    print("[D2] 虚假相关下的 DR / 锚点 / 配对一致性（线性流端点代理，8 seeds 平均）")
    print("    测试：nominal=同分布；position=几何漂移；nuisance=视觉/干扰漂移；")
    print("    combo=两者复合；指标=成功率(err<0.35) 与 nuisance 权重范数 ||β_u||")
    for N in (150, 250, 400):
        agg = {}
        for s in range(8):
            for name, (succ, spur) in _dr_run(seed=s, N=N).items():
                agg.setdefault(name, []).append((succ, spur))
        print(f"    --- 标注 demo 数 N={N} ---")
        print(f"    {'策略':<15s} | {'nominal':>7s} | {'position':>8s} | "
              f"{'nuisance':>8s} | {'combo':>7s} | {'||β_u||':>7s}")
        for name in ("clean", "uniform", "uniform+anchor", "axis", "axis+cons"):
            rows = agg[name]
            succ = {d: np.mean([r[0][d] for r in rows])
                    for d in ("nominal", "position", "nuisance", "combo")}
            spur = np.mean([r[1] for r in rows])
            print(f"    {name:<15s} | {succ['nominal']:7.1%} | {succ['position']:8.1%} | "
                  f"{succ['nuisance']:8.1%} | {succ['combo']:7.1%} | {spur:7.2f}")
    print("    解读：clean-only 把动作绑到视觉虚假相关（||β_u||≈1.5–2.0），")
    print("    nuisance 漂移下成功率归零；DR 把 ||β_u|| 压到 ~0.1；固定标注 N 下")
    print("    单轴分层 + 配对一致性用 2 个视角复用同一动作标签，N=250 时四测试")
    print("    均达 ~98%，而单视角 axis 仅 ~70% nuisance——一致性几乎免费补齐 DR。")
    print("=" * 78)


if __name__ == "__main__":
    part_F1()
    part_F2()
    part_D1()
    part_D2()
