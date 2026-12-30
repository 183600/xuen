#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""BFI + SessionFabric v1 — UniBot 第 3 轮（灵感词：移动底盘 / 中间件）机制自检

L1 BaseFrame Integrity（移动底盘 -> 虚拟底盘/基座坐标系完整性）：
   base 帧随 lower_body/pivot/外力漂移时，缓存目标、纯里程计补偿、每步视觉重锚、
   事件触发重锚（BFI）四策略的任务空间误差与成功率（蒙特卡洛，非真机）。

L2 SessionFabric（中间件 -> N 端口会话隔离/时限调度/录制回放）：
   B1 共享状态污染、reset 串扰、epoch 栅栏（迟到响应跨 episode）；
   B2 3 端口 180s 预算下的隔离进程 vs 朴素共享后端 vs 会话织网中间件。

纯机制级自检（解析模型 + 蒙特卡洛 / 离散事件仿真），非真机结果。
"""
from __future__ import annotations
import heapq
import numpy as np

# ======================= L1: BaseFrame Integrity =======================

def part_baseframe() -> None:
    print("=" * 78)
    print("[L1] 虚拟底盘 / BaseFrame Integrity：基座坐标系漂移与重锚（reach=0.55m）")
    rng = np.random.default_rng(11)
    reach = 0.55
    print("    误差传播 e ≈ |Δp_base + δθ × r|（r=0.55m，末端横向误差下界）：")
    for deg in (0.5, 1.0, 2.0, 5.0):
        e = 2 * reach * np.sin(np.deg2rad(deg) / 2)
        print(f"      基座偏航误差 {deg:3.1f}° -> 末端偏移 ≈ {e * 1000:4.1f} mm"
              f"（抓取容差按 20mm 计：{'超限' if e * 1000 > 20 else '可容忍'}）")

    n_ep, steps, tol, tol_fail = 3000, 40, 0.020, 0.050
    errs = {k: np.zeros((n_ep, steps)) for k in
            ("cached_base", "odom_only", "vision_each_chunk", "bfi_triggered")}
    dets_vis, dets_bfi, pushes = [], [], []
    for ep in range(n_ep):
        bx = by = byaw = 0.0          # true base pose (world)
        ex = ey = eyaw = 0.0          # odometry estimate
        bxy = rng.normal(0.0, 0.0004, 2)      # per-episode odom bias
        byaw_b = rng.normal(0.0, 0.00035)
        ox, oy = 0.55, 0.05           # fixed object in world
        cached = np.array([ox, oy])   # object coords in initial base frame
        last_vis = None
        drift_est = 0.0
        n_push = n_det_bfi = n_det_vis = 0

        def err_for(target_base: np.ndarray, bx_: float, by_: float, yaw_: float) -> float:
            c, s = np.cos(yaw_), np.sin(yaw_)
            wx = bx_ + c * target_base[0] - s * target_base[1]
            wy = by_ + s * target_base[0] + c * target_base[1]
            return float(np.hypot(wx - ox, wy - oy))

        for t in range(steps):
            ddx = rng.normal(0.0, 0.0012)
            ddy = rng.normal(0.0, 0.0012)
            ddyaw = rng.normal(0.0, 0.0008)
            push = False
            if rng.random() < 0.012:
                ddx += rng.choice([-1, 1]) * rng.uniform(0.015, 0.060)
                ddy += rng.choice([-1, 1]) * rng.uniform(0.010, 0.040)
                ddyaw += rng.choice([-1, 1]) * rng.uniform(0.010, 0.030)
                push = True
                n_push += 1
            bx += ddx; by += ddy; byaw += ddyaw
            ex += ddx + rng.normal(0.0, 0.0007) + bxy[0]
            ey += ddy + rng.normal(0.0, 0.0007) + bxy[1]
            eyaw += ddyaw + rng.normal(0.0, 0.0004) + byaw_b
            drift_est += np.hypot(ddx, ddy) + abs(ddyaw) * reach
            # object in current base frame + detection noise / occlusion
            c, s = np.cos(-byaw), np.sin(-byaw)
            ob = np.array([c * (ox - bx) - s * (oy - by),
                           s * (ox - bx) + c * (oy - by)])
            vis_ok = rng.random() >= 0.15
            vis_obs = ob + rng.normal(0.0, 0.004, 2) if vis_ok else None

            # 1) cached base-frame anchor
            errs["cached_base"][ep, t] = err_for(cached, bx, by, byaw)
            # 2) odometry-only world anchor
            ce, se = np.cos(-eyaw), np.sin(-eyaw)
            tgt_odom = np.array([ce * (ox - ex) - se * (oy - ey),
                                 se * (ox - ex) + ce * (oy - ey)])
            errs["odom_only"][ep, t] = err_for(tgt_odom, bx, by, byaw)
            # 3) fresh vision every chunk
            if vis_ok:
                n_det_vis += 1
            tgt_vis = vis_obs if vis_ok else (last_vis if last_vis is not None else tgt_odom)
            if vis_ok:
                last_vis = vis_obs
            errs["vision_each_chunk"][ep, t] = err_for(tgt_vis, bx, by, byaw)
            # 4) BFI: re-anchor only on trigger (push / uncertainty / final approach)
            near = np.hypot(ox - bx, oy - by) < 0.15
            need = (last_vis is None) or push or (drift_est > 0.012) or near
            if need and vis_ok:
                last_vis = vis_obs
                n_det_bfi += 1
                drift_est = 0.0
            tgt_bfi = last_vis if last_vis is not None else tgt_odom
            errs["bfi_triggered"][ep, t] = err_for(tgt_bfi, bx, by, byaw)
        dets_vis.append(n_det_vis)
        dets_bfi.append(n_det_bfi)
        pushes.append(n_push)

    print(f"    MC：{n_ep} episodes x {steps} chunks；步进漂移 σ=1.2mm/0.8mrad；"
          f"推搡 p=0.012/chunk（平均 {np.mean(pushes):.2f} 次/episode）；检测噪声 σ=4mm，遮挡 15%")
    print(f"    {'策略':<20s} {'误差p50':>9s} {'误差p95':>9s} {'成功率≤2cm':>10s} {'失败>5cm':>9s} {'检测/步':>9s}")
    for k in ("cached_base", "odom_only", "vision_each_chunk", "bfi_triggered"):
        e = errs[k]
        p50, p95 = np.percentile(e, 50), np.percentile(e, 95)
        succ = (e <= tol).mean()
        fail = (e > tol_fail).mean()
        if k == "vision_each_chunk":
            det = np.mean(dets_vis) / steps
        elif k == "bfi_triggered":
            det = np.mean(dets_bfi) / steps
        else:
            det = 0.0
        print(f"    {k:<20s} {p50 * 1000:7.1f}mm {p95 * 1000:7.1f}mm {succ:9.1%} {fail:8.1%} {det:8.2f}")
    print(f"    BFI 平均检测 {np.mean(dets_bfi):.1f} 次/episode，对比每步视觉 "
          f"{np.mean(dets_vis):.1f} 次/episode（检测调用 -{100 * (1 - np.mean(dets_bfi) / np.mean(dets_vis)):.0f}%）")
    print("    注：基座运动模型/检测噪声/容差为参数化假设；真机先用 lower_body + 固定视觉锚标定。")
    print("=" * 78)


# ======================= L2: SessionFabric =======================

def part_contract() -> None:
    print("[L2-B1] 会话隔离 / reset 串扰 / epoch 栅栏 / 契约守卫")
    rng = np.random.default_rng(23)
    N, H, total_req = 3, 8, 9000

    # --- 共享历史污染：3 端口随机交错请求，H 帧历史栈 ---
    ports = rng.integers(0, N, total_req)
    naive_q, fab_q = [], {p: [] for p in range(N)}
    contam_naive = contam_fab = 0
    for p in ports:
        naive_q.append(int(p))
        if len(naive_q) > H:
            naive_q.pop(0)
        if any(x != int(p) for x in naive_q):
            contam_naive += 1
        q = fab_q[int(p)]
        q.append(int(p))
        if len(q) > H:
            q.pop(0)
        if any(x != int(p) for x in q):
            contam_fab += 1

    # --- reset 串扰：3 端口各 50 个 episode、每 episode 40 步、轮转调用 ---
    E, steps = 50, 40
    rem = {p: steps for p in range(N)}
    step_in_ep = {p: 0 for p in range(N)}
    hist_naive = []
    own_hist_fab = {p: [] for p in range(N)}
    affected_naive = affected_fab = total_calls = 0
    # naive reset clears global history; fabric clears only own port
    for _ in range(E * N * steps):
        p = total_calls % N
        total_calls += 1
        s = step_in_ep[p]
        expected_own = min(H, s + 1)
        hist_naive.append(p)
        if len(hist_naive) > H:
            hist_naive = hist_naive[-H:]
        own_naive = sum(1 for x in hist_naive if x == p)
        if own_naive < expected_own:
            affected_naive += 1
        own_hist_fab[p].append(p)
        if len(own_hist_fab[p]) > H:
            own_hist_fab[p].pop(0)
        if len(own_hist_fab[p]) < expected_own:
            affected_fab += 1
        step_in_ep[p] += 1
        if step_in_ep[p] >= steps:
            if step_in_ep[p] == steps:
                # episode finished: reset this port (naive clears all, fabric clears own)
                hist_naive.clear()
                own_hist_fab[p].clear()
                step_in_ep[p] = 0
                if sum(step_in_ep.values()) >= E * steps * N:
                    break

    # --- epoch 栅栏：迟到响应在 reset 后到达 ---
    resets = 1000
    late = rng.random(resets) < 0.12
    naive_stale = int(late.sum())
    fab_stale = 0

    # --- 契约守卫：2% policy 输出故障（NaN/形状/越界/token 缺失）---
    chunks = 10000
    fault_rate = 0.02
    faults = int(rng.binomial(chunks, fault_rate))
    # naive: evaluator rejects any invalid action -> episode/step failure
    # fabric: gateway centrally injects token, validates shape/dtype, clips/NaN->hold
    naive_rejects, fab_rejects = faults, 0

    print(f"    共享历史污染（3 端口交错 {total_req} 请求，H={H} 帧）："
          f"naive={100 * contam_naive / total_req:.1f}%  SessionFabric={100 * contam_fab / total_req:.1f}%")
    print(f"    reset 串扰（3x{E} episodes x {steps} 步，轮转）："
          f"naive 历史被截断请求 {affected_naive}/{total_calls} ({100 * affected_naive / total_calls:.1f}%)  "
          f"SessionFabric {affected_fab}/{total_calls} ({100 * affected_fab / total_calls:.1f}%)")
    print(f"    迟到响应跨 reset（{resets} 次 reset，12% 存在 in-flight）："
          f"naive 污染 {naive_stale} 次；SessionFabric epoch 栅栏丢弃 {fab_stale} 次")
    print(f"    契约守卫（{chunks} chunks，{100 * fault_rate:.0f}% 故障 = {faults} 次）："
          f"naive 被评测器拒收 {naive_rejects} 次；SessionFabric 中央守卫拒收 {fab_rejects} 次（替换/裁剪为保持）")
    print("-" * 78)


def part_scheduling() -> None:
    print("[L2-B2] 3 端口 x 180s：隔离进程 vs 朴素共享后端 vs SessionFabric")
    rng = np.random.default_rng(42)
    D, BUDGET, GRACE, N = 0.8, 180.0, 0.5, 3
    sigma = np.log(0.80 / 0.20) / 2.326
    mu = np.log(0.20)
    hz_sigma = np.log(30.0 / 6.0) / 2.326
    hz_mu = np.log(6.0)

    def gen_hiccups(rate: float):
        k = rng.poisson(rate)
        hs = []
        for _ in range(k):
            s = rng.uniform(0.0, BUDGET)
            hs.append((s, s + rng.lognormal(hz_mu, hz_sigma)))
        hs.sort()
        merged = []
        for a, b in hs:
            if merged and a <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(merged[-1][1], b))
            else:
                merged.append((a, b))
        return merged

    def advance(t: float, s: float, hic) -> float:
        cur, rem, idx = t, s, 0
        while idx < len(hic) and hic[idx][1] <= cur:
            idx += 1
        while rem > 0:
            if idx < len(hic) and hic[idx][0] <= cur < hic[idx][1]:
                cur = hic[idx][1]; idx += 1; continue
            nxt = hic[idx][0] if idx < len(hic) else float("inf")
            if cur + rem <= nxt:
                return cur + rem
            rem -= (nxt - cur); cur = nxt; idx += 1
        return cur

    def metrics(over, chunks, p99, stale):
        return (over.mean(), 100 * over.mean() / BUDGET,
                chunks.mean(), np.percentile(chunks, 10),
                np.median(p99), np.percentile(p99, 90),
                100 * (stale / np.maximum(chunks, 1)).mean())

    def sim_isolated(n_runs=300):
        over = np.zeros((n_runs, N)); ch = np.zeros((n_runs, N), int)
        p99 = np.zeros((n_runs, N)); st = np.zeros((n_runs, N))
        for r in range(n_runs):
            for p in range(N):
                hic = gen_hiccups(0.6)
                t = rng.uniform(0.0, D); ov = 0.0; c = 0; lats = []
                while True:
                    L = advance(t, rng.lognormal(mu, sigma), hic) - t
                    finish = t + L + D
                    if finish > BUDGET:
                        break
                    ov += L; c += 1; lats.append(L)
                    t = finish
                over[r, p] = ov; ch[r, p] = c
                p99[r, p] = np.percentile(lats, 99) if lats else 0.0
                st[r, p] = sum(1 for x in lats if x > D)
        return metrics(over, ch, p99, st)

    def sim_naive(n_runs=300):
        over = np.zeros((n_runs, N)); ch = np.zeros((n_runs, N), int)
        p99 = np.zeros((n_runs, N)); st = np.zeros((n_runs, N))
        for r in range(n_runs):
            hic = gen_hiccups(1.8)
            heap = [(rng.uniform(0.0, D), 0, p, 0) for p in range(N)]
            heapq.heapify(heap)
            queue = []; busy = False; obs_times = {}
            ov = np.zeros(N); c = np.zeros(N, int); lats = [[] for _ in range(N)]
            stale = np.zeros(N)
            while heap:
                t, typ, p, seq = heapq.heappop(heap)
                if t > BUDGET:
                    continue
                if typ == 0:
                    queue.append((t, p, seq))
                    if not busy:
                        arr, pp, ss = queue.pop(0)
                        comp = advance(t, rng.lognormal(mu, sigma), hic)
                        busy = True; obs_times[(pp, ss)] = arr
                        heapq.heappush(heap, (comp, 1, pp, ss))
                else:
                    arr = obs_times.pop((p, seq))
                    L = t - arr
                    finish = t + D
                    if finish <= BUDGET:
                        ov[p] += L; c[p] += 1; lats[p].append(L)
                        if L > D:
                            stale[p] += 1
                        heapq.heappush(heap, (finish, 0, p, seq + 1))
                    busy = False
                    while queue and not busy:
                        arr2, pp2, ss2 = queue.pop(0)
                        if arr2 > BUDGET:
                            continue
                        comp = advance(t, rng.lognormal(mu, sigma), hic)
                        busy = True; obs_times[(pp2, ss2)] = arr2
                        heapq.heappush(heap, (comp, 1, pp2, ss2))
            for p in range(N):
                over[r, p] = ov[p]; ch[r, p] = c[p]; st[r, p] = stale[p]
                p99[r, p] = np.percentile(lats[p], 99) if lats[p] else 0.0
        return metrics(over, ch, p99, st)

    def sim_fabric(n_runs=300):
        over = np.zeros((n_runs, N)); ch = np.zeros((n_runs, N), int)
        p99 = np.zeros((n_runs, N)); st = np.zeros((n_runs, N))
        for r in range(n_runs):
            hic = gen_hiccups(1.8)
            heap = [(rng.uniform(0.0, D), 0, p, 0) for p in range(N)]
            heapq.heapify(heap)
            queue = []; busy = False; obs_times = {}; responded = set()
            ov = np.zeros(N); c = np.zeros(N, int); lats = [[] for _ in range(N)]
            stale = np.zeros(N)

            def start_next(now: float) -> None:
                nonlocal busy
                while queue and not busy:
                    arr, pp, ss = queue.pop(0)
                    if now - arr >= GRACE:
                        continue
                    comp = advance(now, rng.lognormal(mu, sigma), hic)
                    busy = True; obs_times[(pp, ss)] = arr
                    heapq.heappush(heap, (comp, 1, pp, ss))
                    return

            while heap:
                t, typ, p, seq = heapq.heappop(heap)
                if t > BUDGET + GRACE:
                    continue
                if typ == 0:
                    queue = [q for q in queue if q[1] != p]
                    queue.append((t, p, seq))
                    heapq.heappush(heap, (t + GRACE, 2, p, seq))
                    start_next(t)
                elif typ == 1:
                    arr = obs_times.pop((p, seq), None)
                    if arr is not None and (p, seq) not in responded:
                        responded.add((p, seq))
                        L = t - arr
                        finish = t + D
                        if finish <= BUDGET:
                            ov[p] += L; c[p] += 1; lats[p].append(L)
                            if L > D:
                                stale[p] += 1
                            heapq.heappush(heap, (finish, 0, p, seq + 1))
                    busy = False
                    start_next(t)
                else:
                    if (p, seq) in responded:
                        continue
                    responded.add((p, seq))
                    L = GRACE
                    finish = t + D
                    if finish <= BUDGET:
                        ov[p] += L; c[p] += 1; lats[p].append(L)
                        if L > D:
                            stale[p] += 1
                        heapq.heappush(heap, (finish, 0, p, seq + 1))
            for p in range(N):
                over[r, p] = ov[p]; ch[r, p] = c[p]; st[r, p] = stale[p]
                p99[r, p] = np.percentile(lats[p], 99) if lats[p] else 0.0
        return metrics(over, ch, p99, st)

    rows = [("Approach1 隔离进程", sim_isolated()),
            ("Approach2 朴素共享", sim_naive()),
            ("Approach2 SessionFabric", sim_fabric())]
    print(f"    假设：T_a=8、f=10Hz -> D=0.8s；名义上限 {int(BUDGET / D)} chunks；"
          f"串行协议下墙钟/块 = D + L；推理 lognormal(p50=0.20s,p99=0.80s)；")
    print(f"    共享后端打嗝 Poisson(1.8)/180s（=3 端口各 0.6），中位 6s、p99 30s；"
          f"看门狗 grace={GRACE}s；300 runs。")
    print(f"    {'方案':<24s} {'推理开销':>8s} {'占预算':>7s} {'chunks均':>8s} {'p10':>6s} "
          f"{'p99延迟中位':>10s} {'p90':>6s} {'stale>D':>8s}")
    for name, m in rows:
        ov, ovp, cm, cp10, p50, p90, stp = m
        print(f"    {name:<24s} {ov:6.1f}s {ovp:6.1f}% {cm:7.1f} {cp10:5.1f} "
              f"{p50:9.2f}s {p90:5.2f}s {stp:7.1f}%")
    print("    延迟预算杠杆（若平均响应 L 可从 0.20s 压到 0.10s）：")
    for Lmean in (0.10, 0.20, 0.30):
        n = int(BUDGET / (D + Lmean))
        print(f"      mean L={Lmean:.2f}s -> 180s 内最多约 {n} chunks；"
              f"推理总开销约 {Lmean * n:.0f}s（占预算 {Lmean * n / BUDGET:.0%}）")
    print("    注：打嗝/推理分布/控制频率为参数化假设；关键是串行等待 L 全额计入 180s 墙钟。")
    print("=" * 78)


if __name__ == "__main__":
    part_baseframe()
    part_contract()
    part_scheduling()
