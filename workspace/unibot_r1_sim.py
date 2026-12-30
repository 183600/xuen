#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""UniBot-V1 第 1 轮灵感验证（toy-level，仅 numpy）。

S1 分块调度：固定 vs 自适应 action_chunk_size 在「推理延迟 + 中途扰动」下的
   墙钟时间与无效步占比（对应步骤分与交互可信度）。
S2 共享后端：N=3 端口「独立实例共抢 1 GPU 串行」vs「动态批处理共享后端」
   的请求时延（对应部署可信度）。
S3 残差扰动检测：AR(2)+CUSUM 在合成本体感知序列上的检测延迟与误报率
   （对应人为干扰场景的免视觉传感器鲁棒性）。
S4 粗-精伺服：开环 chunk 落点 vs k 步视觉伺服在插入类容差扫描下的成功率
   （对应接触丰富任务短板）。

所有结论为玩具级验证，仅用于支持方向判断，不替代真机评测。
"""
import numpy as np

rng = np.random.default_rng(20261230)
FPS = 30.0


# ---------------------------------------------------------------- S1
def s1_chunk_scheduling(n_mc=300):
    L_MEAN, L_STD = 0.15, 0.03          # get_action 推理延迟（秒）
    P_DIST = 0.004                      # 每步受扰概率（≈每 8.3s 一次，人为干扰场景）
    RECOVER = 5                         # 受扰后恢复损耗步数
    IDEAL = 120                         # 无扰动反应式理想步数
    IDEAL_T = IDEAL / FPS

    def run(adaptive):
        t_wall = 0.0
        steps_done, wasted = 0, 0
        while steps_done < IDEAL:
            if adaptive:
                T = 4 if 60 <= steps_done < 100 else 12   # 接触窗内小分块
            else:
                T = FIXED_T
            L = float(np.clip(rng.normal(L_MEAN, L_STD), 0.08, 0.30))
            t_wall += T / FPS + L               # 保守模型：执行与推理不重叠
            dist_at = rng.random() < 1 - (1 - P_DIST) ** T
            if dist_at:
                hit = int(rng.integers(0, T))
                wasted += (T - hit) + RECOVER   # chunk 剩余步失效 + 恢复
                steps_done += hit               # 只有受扰前的步有效
            else:
                steps_done += T
        return t_wall, wasted

    print("== S1 分块调度（MC=%d, L~N(%.2f,%.2f)s, P_dist=%.3f/步）=="
          % (n_mc, L_MEAN, L_STD, P_DIST))
    print(f"{'策略':<22}{'墙钟(s)':>9}{'无效步':>8}{'无效步%':>9}{'代理步分':>10}")
    for name, adaptive, FIXED_T in [("固定 T=4", False, 4), ("固定 T=8", False, 8),
                                    ("固定 T=16", False, 16), ("自适应 4/12", True, 0)]:
        walls, wastes = [], []
        for _ in range(n_mc):
            w, ws = run(adaptive)
            walls.append(w)
            wastes.append(ws)
        wall, ws = float(np.mean(walls)), float(np.mean(wastes))
        ineff = ws / (IDEAL + ws) * 100
        proxy = float(np.clip(100 - 1.5 * ws - 30 * max(0.0, wall - IDEAL_T), 0, 100))
        print(f"{name:<22}{wall:>9.2f}{ws:>8.1f}{ineff:>8.1f}%{proxy:>10.1f}")
    print()


# ---------------------------------------------------------------- S2
def s2_shared_backend(n_req=3000, n_ports=3, s_gpu=0.11):
    """离散事件仿真：每端口约每 0.42s 一次 get_action 请求。"""
    lam = n_ports / 0.42
    print("== S2 共享后端（N=%d 端口, 单模型调用 %.2fs, 请求率≈%.1f rps）=="
          % (n_ports, s_gpu, lam))

    def arrivals():
        t, out = 0.0, []
        for _ in range(n_req):
            t += rng.exponential(1 / lam)
            out.append(t)
        return out

    # A: N 个独立进程共抢 1 GPU（FIFO 串行服务）
    arr = arrivals(); busy = 0.0; waits = []
    for a in arr:
        start = max(a, busy)
        waits.append(start - a)
        busy = start + s_gpu
    lat = np.array(waits) + s_gpu
    print(f"{'A 独立实例×3 抢 1 GPU':<24}均值 {lat.mean():.3f}s  p95 {np.percentile(lat,95):.3f}s")

    # B: 动态批处理共享后端（25ms 收集窗，批处理时间不随批规模显著增长）
    arr = arrivals(); waits = []; i = 0
    while i < len(arr):
        j = i
        while j < len(arr) and arr[j] < arr[i] + 0.025:
            j += 1
        done = max(arr[i], (waits[-1] + s_gpu) if waits else 0) + s_gpu
        for a in arr[i:j]:
            waits.append(done - a)
        i = j
    lat = np.array(waits)
    print(f"{'B 动态批处理共享后端':<24}均值 {lat.mean():.3f}s  p95 {np.percentile(lat,95):.3f}s")
    print()


# ---------------------------------------------------------------- S3
def s3_residual_detection(n_mc=400, thresh=8.0, k=0.5):
    def series(disturbed, seed):
        r = np.random.default_rng(seed)
        t = np.arange(460)
        q = 0.3 * np.sin(2 * np.pi * t / 80) + 0.1 * np.sin(2 * np.pi * t / 37 + 1)
        q = q + r.normal(0, 0.01, len(t))
        if disturbed:
            td = 250
            q[td:] += 0.35 * np.exp(-(t[td:] - td) / 12.0)
        return q

    def cusum_delay(disturbed, seed):
        q = series(disturbed, seed)
        # 用前 120 步拟合 AR(2)（岭回归）
        X = np.stack([q[2:122], q[1:121], q[0:120]], axis=1)
        y = q[3:123]
        w = np.linalg.solve(X.T @ X + 1e-3 * np.eye(3), X.T @ y)
        r = q[3:] - X @ w  # 残差序列（对应 t=3..）
        sigma = r[:120].std() + 1e-9
        z = np.abs(r) / sigma
        S = 0.0
        for i, zi in enumerate(z):
            S = max(0.0, S + zi - k)
            if S >= thresh:
                return i + 3 if disturbed else None
        return None

    delays = [d for d in (cusum_delay(True, s) for s in range(n_mc)) if d is not None]
    fa = sum(1 for s in range(n_mc) if cusum_delay(False, s) is not None)
    print("== S3 残差扰动检测（AR(2)+CUSUM, h=%.0fσ, k=%.1f, MC=%d）==" % (thresh, k, n_mc))
    print(f"检测延迟: 均值 {np.mean(delays):.1f} 步  中位 {np.median(delays):.0f} 步  "
          f"p95 {np.percentile(delays,95):.0f} 步  漏检 {n_mc-len(delays)}")
    print(f"误报: {fa} / {n_mc} 段（≈{fa / n_mc * 1000 / 460:.2f} 次/千步）")
    print()


# ---------------------------------------------------------------- S4
def s4_servo(n_mc=40000):
    eps_list = [1, 2, 3, 4, 6, 8, 10, 12, 16]
    e0 = rng.normal(3.0, 4.0, n_mc)      # 开环/VLA 粗定位误差（mm）
    e_open = np.abs(e0)
    e_servo = e0.copy()
    for _ in range(6):                    # 6 步伺服：增益 0.45，每步视觉-控制噪声 1.2mm
        e_servo = 0.45 * e_servo + rng.normal(0, 1.2, n_mc)
    e_servo = np.abs(e_servo)
    print("== S4 粗-精伺服 vs 开环（插入容差扫描, MC=%d）==" % n_mc)
    print(f"{'容差ε(mm)':>9}{'开环成功%':>11}{'伺服成功%':>11}")
    for eps in eps_list:
        po = (e_open < eps).mean() * 100
        ps = (e_servo < eps).mean() * 100
        print(f"{eps:>9}{po:>11.1f}{ps:>11.1f}")
    print()


if __name__ == "__main__":
    s1_chunk_scheduling()
    s2_shared_backend()
    s3_residual_detection()
    s4_servo()
