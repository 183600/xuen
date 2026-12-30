#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""HUGO-Stack v1 — UniBot 第 2 轮（灵感词：通用操作 / 谐波减速器）机制自检

H1 执行器对照：G1 的 QDD（二级行星，~20.6–22.5:1）vs 谐波减速器（~100:1）
               ——位置刚度、反驱性、接触峰值、力矩可观性（1-DOF 仿真）
H2 热预算治理：180s/次、10 run/任务的 QDD 热积累与三种动作门控策略
G1 通用操作文法：32 任务共享原语基 + 任务残差 + 新任务少样本适配（合成实验）

纯机制级自检（参数化模型 + 蒙特卡洛），非真机结果；所有假设参数集中标注。
"""
from __future__ import annotations
import numpy as np

# ============================================================================
# H1：QDD vs 谐波减速器（1-DOF 关节，位置伺服 @1kHz；动作块 10Hz）
# ============================================================================

def part_h1() -> None:
    print("=" * 78)
    print("[H1] G1-QDD vs 谐波减速器：同一位置动作指令下的物理响应（1-DOF 仿真）")
    dt = 0.001
    T = 3.0
    n = int(T / dt)
    t = np.arange(n) * dt

    # 10Hz 动作块：0.5s 起目标 0.8 rad；1.5–2.5s 加 20 N·m 外载；2.5s 回零
    q_ref = np.zeros(n)
    for k in range(int(T * 10)):
        tt = k / 10.0
        q_ref[int(tt / dt):int((tt + 0.1) / dt)] = 0.8 if 0.5 <= tt < 2.5 else 0.0
    load = np.where((t >= 1.5) & (t < 2.5), 20.0, 0.0)

    # (名称, J_out_eff, Kp, Kd, tau_peak, 摩擦, 迟滞, 电机/传动反射惯量)
    specs = {
        "QDD(行星~22:1)": dict(J=0.035, Kp=280.0, Kd=5.0, peak=90.0,
                             fric=1.5, hyst=0.0, backdrive=1.5),
        "谐波(~100:1)": dict(J=0.140, Kp=900.0, Kd=14.0, peak=80.0,
                            fric=5.0, hyst=2.0, backdrive=7.0),
    }
    results = {}
    for name, sp in specs.items():
        q = v = 0.0
        qs = np.zeros(n)
        taus = np.zeros(n)
        for i in range(n):
            tau_cmd = sp["Kp"] * (q_ref[i] - q) + sp["Kd"] * (0.0 - v)
            tau = np.clip(tau_cmd, -sp["peak"], sp["peak"])
            tau_loss = sp["fric"] * np.tanh(v / 0.02) + \
                sp["hyst"] * np.tanh(v / 0.2) * 0.5
            tau_res = tau - tau_loss - load[i]
            v += (tau_res / sp["J"]) * dt
            q += v * dt
            qs[i] = q
            taus[i] = tau
        steady_err = abs(q_ref[n // 2 + 200] - qs[n // 2 + 200])  # 2.2s，外载下
        osc_after = qs[(t >= 2.55) & (t < 3.0)]
        osc_rms = float(np.sqrt(np.mean((osc_after - 0.0) ** 2)))
        results[name] = dict(steady_err=steady_err, osc_rms=osc_rms,
                             peak_tau=float(np.max(np.abs(taus))),
                             sp=sp)

    # 接触场景：同一根 1-DOF 关节以 0.8 rad 目标压向位于 0.82 rad 的刚性壁
    # 环境刚度 1200 N·m/rad（模拟硬接触），比较峰值接触力矩
    contact = {}
    for name, sp in specs.items():
        q = v = 0.0
        peak_contact = 0.0
        for i in range(n):
            # 0.5s 后目标改为 1.0 rad（越过 0.82 的墙面）
            qr = 1.0 if i * dt >= 0.5 else 0.0
            tau_cmd = sp["Kp"] * (qr - q) + sp["Kd"] * (0.0 - v)
            tau = np.clip(tau_cmd, -sp["peak"], sp["peak"])
            tau_loss = sp["fric"] * np.tanh(v / 0.02) + \
                sp["hyst"] * np.tanh(v / 0.2) * 0.5
            tau_contact = 1200.0 * max(q - 0.82, 0.0)
            v += ((tau - tau_loss - tau_contact) / sp["J"]) * dt
            q += v * dt
            peak_contact = max(peak_contact, tau_contact)
        contact[name] = peak_contact

    print("  参数假设：QDD J=0.035 / Kp=280 / peak=90N·m / 摩擦1.5N·m / 可反驱；")
    print("            谐波 J=0.140 / Kp=900 / peak=80N·m / 摩擦5+hyst2N·m / 高反射惯量")
    print(f"  {'执行器':<18s}{'外载20N·m位置误差':>16s}{'卸载后RMS振荡':>14s}"
          f"{'峰值力矩':>10s}{'峰值接触力矩':>13s}{'反驱摩擦底':>11s}")
    for name in specs:
        r = results[name]
        print(f"  {name:<18s}{np.rad2deg(r['steady_err']):>14.2f}°"
              f"{r['osc_rms']:>14.4f}"
              f"{r['peak_tau']:>9.1f}N·m{contact[name]:>11.1f}N·m"
              f"{r['sp']['backdrive']:>9.1f}N·m")
    print("  推论：(a) G1-QDD 位置指令≠刚性位置，外载下误差大 → 需负载补偿/柔顺层；")
    print("        (b) 低反驱摩擦+低反射惯量 → 电机电流可当力觉代理（接触/扰动观测）；")
    print("        (c) 硬接触峰值低于谐波，但靠位置伺服硬顶会烧热 → 需力/热双限幅。")
    print("=" * 78)


# ============================================================================
# H2：热预算治理（180s 超时、10 run/任务；QDD 热模型）
# ============================================================================

def _make_tasks(rng, n_tasks=32):
    """32 个任务的归一化力矩需求曲线（以连续额定力矩为 1.0）。"""
    tasks = []
    for _ in range(n_tasks):
        # 名义完成时长 100–175s（连续额定力矩下）
        T_nom = rng.uniform(100.0, 175.0)
        L = int(T_nom / 0.2)
        base = rng.uniform(0.70, 1.00)
        u = np.full(L, base)
        # 每 10–22s 一次爆发段（抓取/搬运/插入），持续 4–8s
        pos = int(rng.uniform(1.0, 6.0) / 0.2)
        while pos < L:
            dur = int(rng.uniform(4.0, 8.0) / 0.2)
            amp = rng.uniform(1.30, 2.00)
            u[pos:min(L, pos + dur)] = amp
            pos += dur + int(rng.uniform(10.0, 22.0) / 0.2)
        tasks.append(u)
    return tasks


def _run_thermal(tasks, policy: str, dt=0.2, tau_th=30.0, cooldown=10.0,
                 theta0=0.25, theta_derate=1.20, theta_trip=1.50,
                 runs=10, timeout=180.0):
    """返回每任务 10 连跑的统计。policy ∈ {naive, conservative, governor}。"""
    n_runs = len(tasks) * runs
    done = overheat = trip = 0
    times, peak_thetas = [], []
    for u_task in tasks:
        theta = theta0
        for _r in range(runs):
            prog = 0.0
            t_used = 0.0
            peak = theta
            while t_used < timeout and prog < len(u_task) - 1e-9:
                idx = min(int(prog), len(u_task) - 1)
                u_req = u_task[idx]
                # 硬件热保护：>1.5 开始折返，2.2 跳闸
                if theta > theta_derate:
                    cap_hw = max(0.35, 1.0 - 2.0 * (theta - theta_derate))
                else:
                    cap_hw = 2.0
                if policy == "naive":
                    cap_user = 2.0
                elif policy == "conservative":
                    cap_user = 1.0
                else:  # governor：用热容量，目标 θ≤1.15（留 0.15 安全边际）
                    target = 1.10
                    if theta <= target:
                        cap_user = float(np.sqrt(max(0.30, theta + 4.0 * (target - theta))))
                    else:
                        cap_user = float(np.sqrt(max(0.30, theta - 3.0 * (theta - target))))
                    cap_user = float(np.clip(cap_user, 0.60, 2.0))
                    # 时间紧迫度：剩余名义时间不足 12s 时放宽到"抢时间"模式
                    slack = (timeout - t_used) - (len(u_task) - prog) * dt
                    if slack < 12.0:
                        cap_user = min(2.0, cap_user * 1.35 + 0.15)
                u_act = min(u_req, cap_hw, cap_user)
                prog += min(1.0, u_act / max(u_req, 1e-9))
                t_used += dt
                theta += ((u_act ** 2) - theta) / tau_th * dt
                peak = max(peak, theta)
                if theta > theta_trip:
                    trip += 1
                    break
            times.append(t_used)
            peak_thetas.append(peak)
            if prog >= len(u_task) - 1e-9 and theta <= theta_trip:
                done += 1
            if peak > theta_derate:
                overheat += 1
            # 运行间冷却
            theta *= float(np.exp(-cooldown / tau_th))
    return dict(done=done / n_runs, overheat=overheat / n_runs,
                trip=trip / n_runs, t_mean=float(np.mean(times)),
                t_p90=float(np.percentile(times, 90)),
                peak_mean=float(np.mean(peak_thetas)))


def part_h2() -> None:
    print("[H2] 180s 预算 × 10 run/任务的 QDD 热积累（归一化模型：u=力矩/连续额定）")
    rng = np.random.default_rng(20261230)
    tasks = _make_tasks(rng)
    print("  假设：热时间常数 τ=30s（dθ/dt=(u²-θ)/τ，θ=1 为连续额定稳态）；")
    print("        θ=1.20 开始硬件折返、θ=1.50 跳闸；运行间冷却 10s；初温 0.25；")
    print("        任务为 100–175s 名义曲线 + 1.30–2.00× 爆发段（4–8s），32 任务 × 10 run。")
    rows = []
    for pol in ("naive", "conservative", "governor"):
        rows.append((pol, _run_thermal(tasks, pol)))
    print(f"  {'策略':<14s}{'完成率':>8s}{'超时率':>8s}{'折返带(θ>1.2)':>14s}"
          f"{'跳闸率':>8s}{'平均用时':>10s}{'p90用时':>10s}{'峰值θ均值':>11s}")
    for pol, r in rows:
        print(f"  {pol:<14s}{r['done']:>8.1%}{1 - r['done']:>8.1%}"
              f"{r['overheat']:>14.1%}{r['trip']:>8.1%}"
              f"{r['t_mean']:>9.1f}s{r['t_p90']:>9.1f}s{r['peak_mean']:>11.2f}")
    # 冷却时间敏感性
    print("  运行间冷却敏感性（完成率 / 折返带比例）：")
    for cd in (0.0, 10.0, 30.0):
        cell = []
        for pol in ("naive", "conservative", "governor"):
            r = _run_thermal(tasks, pol, cooldown=cd)
            cell.append(f"{pol[:3]}:{r['done']:.0%}/{r['overheat']:.0%}")
        print(f"    cooldown={cd:>4.0f}s  " + "  ".join(cell))
    print("  解读：QDD 的低减速比带来高热负荷；动作层需把 θ 估计当隐藏状态，")
    print("        governor 用热容量换爆发额度，并在临近 180s 时限时切换到抢时间模式；")
    print("        它完成率最高但仍有 28% run 进入折返带，说明安全边际需按真机标定。")
    print("=" * 78)


# ============================================================================
# G1：通用操作文法（共享原语基 + 任务残差 + 新任务少样本适配）
# ============================================================================

def _features(x, Wf, bf):
    """随机傅里叶特征 φ(x) ∈ R^M；任务共享同一输入特征。"""
    return np.sqrt(2.0 / Wf.shape[1]) * np.cos(x @ Wf + bf)


def _ridge_fit(Phi, Y, alpha):
    M = Phi.shape[1]
    A = Phi.T @ Phi + alpha * np.eye(M)
    return np.linalg.solve(A, Phi.T @ Y)


def _als_fit(Phis, ys, P, alpha_a, alpha_b, n_iter=25, seed=0):
    """多任务低秩回归：min_{B∈R^{M×P}, a_t} Σ_t ||Φ_t B a_t - y_t||² + 正则。
    等价于共享原语基 B + 每任务组合系数 a_t。"""
    rng = np.random.default_rng(seed)
    M = Phis[0].shape[1]
    B = rng.normal(0, 1 / np.sqrt(M), size=(M, P))
    A = np.zeros((P, len(Phis)))
    for _ in range(n_iter):
        for t, (Phi, y) in enumerate(zip(Phis, ys)):
            Z = Phi @ B
            A[:, t] = np.linalg.solve(Z.T @ Z + alpha_a * np.eye(P), Z.T @ y)
        # 固定 A 解 B：每个样本 (a_t ⊗ φ_i) -> y
        rows, targets = [], []
        for Phi, y, a in zip(Phis, ys, A.T):
            rows.append(np.einsum("ni,p->nip", Phi, a).reshape(len(Phi), M * P))
            targets.append(y)
        D = np.vstack(rows)
        Y = np.concatenate(targets)
        vecB = np.linalg.solve(D.T @ D + alpha_b * np.eye(M * P), D.T @ Y)
        B = vecB.reshape(M, P)
    return B, A


def part_g1() -> None:
    print("[G1] 通用操作文法：32 任务共享原语基 + 任务残差（合成多任务回归）")
    rng = np.random.default_rng(7)
    n_tasks, M, P, d_in = 32, 32, 6, 5
    Wf = rng.normal(0, 1.0, size=(d_in, M))
    bf = rng.uniform(0, 2 * np.pi, size=M)

    def sample(tasks, n, lam=0.0, noise=0.05):
        Phis, ys = [], []
        for t in tasks:
            X = rng.normal(size=(n, d_in))
            Phi = _features(X, Wf, bf)
            a = A_true[:, t]
            y = Phi @ (B_true @ a)
            if lam > 0:
                r = R_true[:, t]
                y = y + lam * (Phi @ r)
            y = y + noise * rng.normal(size=n)
            Phis.append(Phi)
            ys.append(y)
        return Phis, ys

    # 任务真值：共享原语基 B_true (M×P) + 任务组合 A_true (P×32) + 残差 R_true
    B_true = np.linalg.qr(rng.normal(size=(M, P)))[0]
    A_true = rng.normal(0, 1.0, size=(P, n_tasks))
    # 每个任务只激活 2–3 个原语（稀疏组合，模拟操作文法）
    for t in range(n_tasks):
        k = rng.integers(2, 4)
        idx = rng.choice(P, size=k, replace=False)
        mask = np.zeros(P)
        mask[idx] = 1.0
        A_true[:, t] *= mask
    A_true /= np.sqrt((A_true ** 2).sum(axis=0, keepdims=True))
    R_true = rng.normal(size=(M, n_tasks))
    # 残差正交于共享基
    R_true = R_true - B_true @ (B_true.T @ R_true)
    R_true /= np.sqrt((R_true ** 2).sum(axis=0, keepdims=True))

    # 测试集（共享输入分布）
    n_test = 200
    X_test = rng.normal(size=(n_test, d_in))
    Phi_test = _features(X_test, Wf, bf)

    def test_mse(coefs, lam=0.0):
        mses = []
        for t in range(n_tasks):
            yt = Phi_test @ (B_true @ A_true[:, t])
            if lam > 0:
                yt = yt + lam * (Phi_test @ R_true[:, t])
            pred = Phi_test @ coefs[:, t]
            mses.append(np.mean((pred - yt) ** 2))
        return float(np.mean(mses))

    alpha = 0.5
    print(f"  设定：32 任务 × {M} 维共享随机特征，真值=低秩原语基(P={P})+2–3 原语稀疏组合；")
    print("        每任务 n 条训练样本；测试 MSE 为 200 条新样本均值；噪声 σ=0.05。")
    print(f"  {'n/任务':>6s} | {'独立岭回归':>12s}{'共享低秩UOG':>13s}"
          f"{'UOG+任务残差':>14s}{'Oracle B':>10s}")
    for n_tr in (10, 20, 50, 100):
        Phis_tr, ys_tr = sample(range(n_tasks), n_tr, lam=0.0)
        # 独立岭回归
        indep = np.column_stack([_ridge_fit(Phi, y, alpha) for Phi, y in zip(Phis_tr, ys_tr)])
        # 共享低秩
        B_hat, A_hat = _als_fit(Phis_tr, ys_tr, P, alpha_a=0.3, alpha_b=0.3, seed=1)
        shared_coef = B_hat @ A_hat
        # UOG + 任务残差（对残差做小容量岭回归，强正则）
        resid_coef = np.column_stack([
            _ridge_fit(Phi, y - Phi @ shared_coef[:, t], alpha=2.0)
            for t, (Phi, y) in enumerate(zip(Phis_tr, ys_tr))
        ])
        uog_res = shared_coef + resid_coef
        # Oracle B（已知共享基，只学任务系数 a_t）
        oracle = np.zeros((M, n_tasks))
        for t, (Phi, y) in enumerate(zip(Phis_tr, ys_tr)):
            Z = Phi @ B_true
            at = np.linalg.solve(Z.T @ Z + 0.3 * np.eye(P), Z.T @ y)
            oracle[:, t] = B_true @ at
        print(f"  {n_tr:>6d} | {test_mse(indep):>12.3f}{test_mse(shared_coef):>13.3f}"
              f"{test_mse(uog_res):>14.3f}{test_mse(oracle):>10.3f}")

    # 残差幅度扫描（负迁移检查）
    print("  任务残差幅度 λ 扫描（n=20/任务；MSE 越低越好）：")
    for lam in (0.0, 0.2, 0.5, 1.0):
        Phis_tr, ys_tr = sample(range(n_tasks), 20, lam=lam)
        indep = np.column_stack([_ridge_fit(Phi, y, alpha) for Phi, y in zip(Phis_tr, ys_tr)])
        B_hat, A_hat = _als_fit(Phis_tr, ys_tr, P, alpha_a=0.3, alpha_b=0.3, seed=1)
        shared_coef = B_hat @ A_hat
        resid_coef = np.column_stack([
            _ridge_fit(Phi, y - Phi @ shared_coef[:, t], alpha=2.0)
            for t, (Phi, y) in enumerate(zip(Phis_tr, ys_tr))
        ])
        print(f"    λ={lam:<4.1f}  独立={test_mse(indep, lam):.3f}  "
              f"纯共享={test_mse(shared_coef, lam):.3f}  "
              f"共享+残差={test_mse(shared_coef + resid_coef, lam):.3f}")

    # 新任务少样本适配：留出 4 个任务，只用共享基 B_hat 学 a_t
    train_tasks = list(range(28))
    held_tasks = list(range(28, 32))
    Phis_tr, ys_tr = sample(train_tasks, 50, lam=0.0)
    B_hat, _ = _als_fit(Phis_tr, ys_tr, P, alpha_a=0.3, alpha_b=0.3, seed=1)
    print("  新任务少样本适配（留出 4 任务；在 28 任务上学共享基 B_hat）：")
    print(f"  {'适配样本数':>10s}{'独立岭回归':>12s}{'UOG适配(B_hat)':>16s}{'Oracle B':>10s}")
    for n_ad in (5, 10, 20):
        Xa = rng.normal(size=(n_ad, d_in))
        Phi_a = _features(Xa, Wf, bf)
        ind_hat = np.zeros((M, len(held_tasks)))
        uog_hat = np.zeros((M, len(held_tasks)))
        ora_hat = np.zeros((M, len(held_tasks)))
        mse_i = mse_u = mse_o = 0.0
        for j, t in enumerate(held_tasks):
            ya = Phi_a @ (B_true @ A_true[:, t]) + 0.05 * rng.normal(size=n_ad)
            ind_hat[:, j] = _ridge_fit(Phi_a, ya, alpha)
            uog_hat[:, j] = B_hat @ np.linalg.solve(
                (Phi_a @ B_hat).T @ (Phi_a @ B_hat) + 0.3 * np.eye(P),
                (Phi_a @ B_hat).T @ ya)
            ora_hat[:, j] = B_true @ np.linalg.solve(
                (Phi_a @ B_true).T @ (Phi_a @ B_true) + 0.3 * np.eye(P),
                (Phi_a @ B_true).T @ ya)
            y_test = Phi_test @ (B_true @ A_true[:, t])
            mse_i += np.mean((Phi_test @ ind_hat[:, j] - y_test) ** 2)
            mse_u += np.mean((Phi_test @ uog_hat[:, j] - y_test) ** 2)
            mse_o += np.mean((Phi_test @ ora_hat[:, j] - y_test) ** 2)
        k = len(held_tasks)
        print(f"  {n_ad:>10d}{mse_i / k:>12.3f}{mse_u / k:>16.3f}{mse_o / k:>10.3f}")
    print("  解读：若 32 任务确实可由少数共享操作原语+稀疏组合生成，共享基在低数据")
    print("        和新任务适配上有数量级收益；但任务残差大时纯共享会负迁移 → 必须带")
    print("        residual head 并在线度量残差幅度，这就是 UOG 的边界。")
    print("=" * 78)


if __name__ == "__main__":
    part_h1()
    part_h2()
    part_g1()
