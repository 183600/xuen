#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""FA-Overlay v1 — UniBot 第 3 轮（灵感词：小样本学习 / 数据增强）机制自检

F 层 FewShot  ：少样本后验收缩曲线 + 与 A.13 MDE 门限的对照（真实槽位值不值得投）
A 层 EquivAug ：动作一致的数据增强 vs 标签破坏增强（核岭回归 + 等变残差）
S 层 SampleEff：增强样本的有效样本量饱和 n_eff = N*m/(1+(m-1)rho)

纯机制级自检（解析模型 + 小型回归实验），非真机结果。
"""
from __future__ import annotations
import numpy as np


def part_sample() -> None:
    print("=" * 76)
    print("[S] 数据增强的有效样本量饱和：n_eff = N*m / (1 + (m-1)*rho)")
    N = 16
    ms = (1, 2, 4, 8, 16)
    print(f"    原始独立演示 N={N}（每份演示复制/微扰出 m 个增强视图）")
    print(f"    {'rho':<6s}" + "".join(f"| m={m:<2d} n_eff   " for m in ms))
    for rho in (0.0, 0.1, 0.3, 0.5, 0.8):
        cells = []
        for m in ms:
            neff = N * m / (1 + (m - 1) * rho)
            cells.append(f"{neff:6.1f} ({neff / N:4.1f}x)")
        print(f"    {rho:<6.1f}" + "".join(f"| {c:<14s}" for c in cells))
    print("    说明：m 是增强视图数不是新信息量；副本相关性 rho 越高，")
    print("          有效样本量上限 N/rho，把增强当'免费加数据'会高估 2-16 倍。")
    print("=" * 76)


def _rbf_predict(Xtr, Ytr, Xte, sigma=0.55, lam=1e-3):
    def kernel(A, B):
        d2 = ((A[:, None, :] - B[None, :, :]) ** 2).sum(-1)
        return np.exp(-d2 / (2.0 * sigma ** 2))
    K = kernel(Xtr, Xtr)
    W = np.linalg.solve(K + lam * np.eye(len(Xtr)), Ytr)
    return kernel(Xte, Xtr) @ W


def part_aug() -> None:
    print("[A] 数据增强必须动作一致：旋转等变增强 vs 非等变/标签破坏（KRR 回归）")
    rng = np.random.default_rng(7)
    alpha = 0.7                                  # 真实动作映射 y = R_alpha x
    R = np.array([[np.cos(alpha), -np.sin(alpha)],
                  [np.sin(alpha),  np.cos(alpha)]])

    def rotate(P, ang):
        c, s = np.cos(ang), np.sin(ang)
        Q = np.array([[c, -s], [s, c]])
        return P @ Q.T, Q

    # 真实演示只有 N=6 条，且集中在视野左侧一个窄锥内（低覆盖）
    N = 6
    ang = rng.normal(0.0, 0.10, N)
    rad = rng.uniform(0.9, 1.5, N)
    X_real = np.stack([rad * np.cos(ang), rad * np.sin(ang)], axis=1)
    Y_real = X_real @ R.T
    Y_real += rng.normal(0.0, 0.005, Y_real.shape)

    # 测试覆盖整圈（泛化场景：物体出现在任意方位）
    te_ang = rng.uniform(-np.pi, np.pi, 400)
    te_rad = rng.uniform(0.9, 1.5, 400)
    X_te = np.stack([te_rad * np.cos(te_ang), te_rad * np.sin(te_ang)], axis=1)
    Y_te = X_te @ R.T

    def make_aug(mode, m=24):
        if mode == "real":
            return X_real, Y_real
        if mode == "identity_dup":
            return (np.repeat(X_real, m, axis=0), np.repeat(Y_real, m, axis=0))
        Xs = [X_real]
        Ys = [Y_real]
        for i in range(N):
            for j in range(m):
                th = 2 * np.pi * (j + rng.uniform(0, 1)) / m
                c, s = np.cos(th), np.sin(th)
                Q = np.array([[c, -s], [s, c]])
                xa = Q @ X_real[i]
                ya_true = Q @ Y_real[i]
                if mode == "equivariant":
                    ya = ya_true
                elif mode == "wrong_sign":
                    ya = Q.T @ Y_real[i]
                elif mode == "label_break":
                    ya = Y_real[i]
                else:
                    raise ValueError(mode)
                Xs.append(xa[None, :]); Ys.append(ya[None, :])
        return np.vstack(Xs), np.vstack(Ys)

    print(f"    真实演示 N={N}（窄锥）；测试 400 点覆盖整圈；真实映射 = 绕原点旋转 {alpha:.1f} rad")
    print(f"    {'训练条件':<22s}{'train n':>8s}{'test RMSE':>11s}{'等变残差':>11s}")
    for mode, name in (("real", "仅真实演示"),
                       ("identity_dup", "重复同图(像素级)"),
                       ("equivariant", "旋转等变(x,y同转)"),
                       ("wrong_sign", "旋转反向(y逆变换)"),
                       ("label_break", "只转x不转y(标签破坏)")):
        Xtr, Ytr = make_aug(mode)
        Yhat = _rbf_predict(Xtr, Ytr, X_te)
        rmse = np.sqrt(((Yhat - Y_te) ** 2).sum(-1).mean())
        # 等变残差：pi(Qx) 与 Q pi(x) 的相对偏差（取 60 个随机旋转平均）
        eq_res = 0.0
        for th in rng.uniform(-np.pi, np.pi, 60):
            Q = np.array([[np.cos(th), -np.sin(th)], [np.sin(th), np.cos(th)]])
            pred_Qx = _rbf_predict(Xtr, Ytr, X_te @ Q.T)
            pred_x = Yhat
            eq_res += np.linalg.norm(pred_Qx - pred_x @ Q.T) / (
                np.linalg.norm(pred_x @ Q.T) + 1e-9)
        eq_res /= 60
        print(f"    {name:<22s}{len(Xtr):>8d}{rmse:>11.3f}{eq_res:>11.3f}")
    print("    说明：等变增强把窄锥覆盖扩成整圈 → RMSE 最低；只转 x 或转错方向")
    print("          直接把动作标签破坏成冲突监督 → 比不加还差。")
    print("=" * 76)


def part_fewshot() -> None:
    print("[F] 少样本后验收缩曲线（k 条真实 episodic support）+ A.13 MDE 对照")
    p0, p_max, kappa = 0.30, 0.55, 2.0
    rho_paired, n_official = 0.5, 320
    ks = (0, 1, 2, 3, 5, 10, 20)
    # 后验剩余误差比例 = kappa/(k+kappa)（delta~N(0,tau^2), obs noise sigma^2=kappa*tau^2）
    ps = [p_max - (p_max - p0) * kappa / (k + kappa) for k in ks]
    print(f"    先验 p0={p0:.2f}，可校准上限 p_max={p_max:.2f}，噪声比 kappa={kappa:.1f}")
    print(f"    {'k':>3s}{'p_k':>9s}{'边际增益':>10s}{'需配对N(Δ)':>13s}{'320对MDE':>11s}")
    p_ref = 0.38
    mde320 = 2.8 * np.sqrt(2 * p_ref * (1 - p_ref) * (1 - rho_paired) / n_official)
    for i, k in enumerate(ks):
        p = ps[i]
        if i == 0:
            gain = float('nan'); nreq = float('nan')
        else:
            gain = p - ps[i - 1]
            nreq = (2.8 / max(gain, 1e-9)) ** 2 * 2 * p_ref * (1 - p_ref) * (1 - rho_paired)
        gain_s = "   --   " if np.isnan(gain) else f"{gain * 100:6.1f}pp "
        nreq_s = "   --   " if np.isnan(nreq) else f"{nreq:10.0f}对"
        print(f"    {k:>3d}{p:>9.3f}{gain_s:>10s}{nreq_s:>13s}{mde320 * 100:>9.1f}pp")
    print(f"    320 对（官方 32x10 run 全量）在 rho={rho_paired} 下 MDE≈{mde320 * 100:.1f}pp")
    print("    → 只有第 1 条真实 support 的增益（约 +8pp）接近官方全量 MDE；")
    print("      k>=2 的边际增益（2-4pp）只能靠配对回放（N≥2000）检出。")
    print("=" * 76)


if __name__ == "__main__":
    part_sample()
    part_aug()
    part_fewshot()
