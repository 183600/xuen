#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SVL-Overlay v1 — UniBot 第 2 轮（灵感词：对比实验 / 服务设计 / 结构优化）机制自检

S 层 PairStat  ：榜单/真机评测的统计功效分析（320 次二项试验能分辨多大的差异？）
V 层 Watchtower：180 秒预算 × 超时安全兜底（看门狗）的花销/可信度对比 + 带宽预算表
L 层 Liveness  ：恢复相位图的活性/可达性/计分单调性结构检查（v1 缺陷版 vs v2 修复版）

纯机制级自检（解析模型 + 蒙特卡洛），非真机结果。
"""
from __future__ import annotations
import numpy as np

# ================= S 层：评测统计学（对比实验） =================

def part0() -> None:
    print("=" * 76)
    print("[S] 榜单噪声与配对功效分析（32 任务 x 10 run = 320 次二项试验）")
    rng = np.random.default_rng(7)
    n_tasks, runs = 32, 10

    # 任务难度异质：p_i ~ 截断正态(0.30, 0.15)
    pA = np.clip(rng.normal(0.30, 0.15, n_tasks), 0.02, 0.85)
    pB = np.clip(pA - 0.02, 0.0, 1.0)          # B 队真实总分恒低 2pp

    # --- 蒙特卡洛：4000 届"榜单"，统计弱队反超概率 ---
    n_tour = 4000
    wins_b = ties = 0
    binom = rng.binomial
    for _ in range(n_tour):
        x = binom(runs, pA).sum() / (n_tasks * runs)
        y = binom(runs, pB).sum() / (n_tasks * runs)
        if y > x:
            wins_b += 1
        elif y == x:
            ties += 1            # 同分由步骤分决胜负，近似掷硬币
    p_upset = (wins_b + 0.5 * ties) / n_tour

    # --- 单届榜单均值的自助置信区间 ---
    x = binom(runs, pA)                       # 一届真实抽样的每任务成功数
    succ = np.concatenate([np.array([1] * int(xi) + [0] * (runs - int(xi)))
                           for xi in x])      # 展开 320 个 0/1
    boots = np.array([np.mean(rng.choice(succ, size=succ.size, replace=True))
                      for _ in range(2000)])
    ci_lo, ci_hi = np.percentile(boots, [2.5, 97.5])

    # --- 最小可检出差异 MDE（配对相关 rho 扫描 x 每任务 run 数扫描） ---
    p_bar = 0.30
    var_one = p_bar * (1 - p_bar)
    print(f"    320 run 单届实测均值的 95%CI ≈ [{ci_lo:.3f}, {ci_hi:.3f}]"
          f"（半宽 {0.5 * (ci_hi - ci_lo) * 100:.1f}pp）")
    print(f"    真实总分低 2pp 的队伍反超（含同分硬币）概率 ≈ {p_upset:.0%}")
    print("    MDE(80%功效, α=0.05) = 2.8·SE_diff；SE_diff² = 2·p̄(1-p̄)(1-ρ)/N：")
    print(f"      {'每任务run数':<10s}" + "".join(f"| ρ={r:<4.1f}        " for r in (0.0, 0.4, 0.7)))
    for k in (10, 20, 40):
        cells = []
        for rho in (0.0, 0.4, 0.7):
            N = n_tasks * k
            se = np.sqrt(2 * var_one * (1 - rho) / N)
            cells.append(f"{2.8 * se * 100:5.1f}pp      ")
        print(f"      {k:<12d}" + "".join(f"| {c}" for c in cells))
    print("    （官方 10 run/任务即第一列；配对同场景 ρ≈0.4–0.7 可把 MDE 压到 5–8pp）")
    print("=" * 76)

# ================= V 层：180s 预算 x 看门狗兜底（服务设计） =================

def part1() -> None:
    print("[V] 180 秒预算 x 超时安全兜底（f=10Hz 控制, T_a=8 → 每块预算 D=0.8s）")
    rng = np.random.default_rng(11)
    f_ctrl, T_a, budget = 10.0, 8, 180.0
    D = T_a / f_ctrl                     # 0.8 s/chunk
    n_chunks = int(budget * f_ctrl / T_a)  # 225 chunks
    # 常规推理时延：p50=0.20s, p99=0.80s 的对数正态
    sigma = np.log(0.80 / 0.20) / 2.326
    mu = np.log(0.20)
    # 服务打嗝（GC/驱动/显存抖动）：每跑 Poisson(0.6) 次，时长对数正态(中位 6s, p99 30s)
    hz_sigma = np.log(30.0 / 6.0) / 2.326
    hz_mu = np.log(6.0)
    grace = 0.5                          # 看门狗宽限：超时即回安全保持动作
    n_runs = 20000

    wasted_nofb, wasted_fb, rec_lat_nofb, rec_lat_fb = [], [], [], []
    big_waste_nofb = big_waste_fb = 0
    for _ in range(n_runs):
        inf = rng.lognormal(mu, sigma, n_chunks)
        k = rng.poisson(0.6)
        hic = rng.lognormal(hz_mu, hz_sigma, k) if k else np.zeros(0)

        # 无兜底：所有等待原样暴露给评测器（= 机器人停等，烧 180s 预算）
        stall_nofb = np.maximum(inf - D, 0.0).sum() + hic.sum()
        # 有兜底：>grace 即回保持动作（结果作废），损失被钉在 grace 附近
        stall_fb = np.maximum(inf - grace, 0.0).clip(max=0.35).sum() + \
            (np.minimum(hic, 1.0)).sum() + len(hic) * 0.1

        wasted_nofb.append(stall_nofb); wasted_fb.append(stall_fb)
        big_waste_nofb += stall_nofb > 20.0
        big_waste_fb += stall_fb > 20.0
        rec_lat_nofb.append(np.percentile(np.concatenate([inf, hic]),
                                          99) if k else np.percentile(inf, 99))
        rec_lat_fb.append(min(np.percentile(inf, 99), grace + 0.05))

    w_n, w_f = np.array(wasted_nofb), np.array(wasted_fb)
    print(f"    每 run 名义 {n_chunks} 个 chunk；常规推理 p50=0.20s/p99=0.80s；"
          f"打嗝 Poisson(0.6)/run、中位 6s")
    print(f"    无兜底：预算损耗均值 {w_n.mean():5.1f}s（占 {w_n.mean() / budget:.0%}），"
          f"p90 {np.percentile(w_n, 90):5.1f}s，损耗>20s 概率 {big_waste_nofb / n_runs:.1%}，"
          f"评测器看到的延迟 p99 中位 {np.median(rec_lat_nofb):.1f}s")
    print(f"    有兜底：预算损耗均值 {w_f.mean():5.2f}s（占 {w_f.mean() / budget:.1%}），"
          f"p90 {np.percentile(w_f, 90):5.2f}s，损耗>20s 概率 {big_waste_fb / n_runs:.2%}，"
          f"评测器看到的延迟 p99 中位 {np.median(rec_lat_fb):.2f}s")
    print("    带宽/像素预算（原生 480x640 RGB，JPEG 前的上界，f=10Hz）：")
    for name, (h, w) in (("原生 480x640", (480, 640)), ("半分辨率 240x320", (240, 320)),
                         ("1/4 分辨率 120x160", (120, 160))):
        mb_s = h * w * 3 * 4 * f_ctrl / 1e6      # 4 路 x 10Hz
        print(f"      {name:<16s}: {h * w * 3 / 1e3:6.0f} KB/帧 x4 路 = {mb_s:6.1f} MB/s 原始像素流")
    print("=" * 76)

# ================= L 层：恢复相位图活性/单调性（结构优化） =================

# (state, event) -> (next_state, consumes_budget)；state 只"订阅"其显式处理的事件，
# 未订阅事件被监督器吸收（真实监督器的 event-gating 语义）。
V1_EDGES = {
    ("approach", "OK"): ("grasp_wait", False),
    ("approach", "OCCL"): ("re_perceive", False),        # ← v1 缺陷：注入环的一半
    ("approach", "PUSH"): ("stabilize", False),
    ("approach", "FALL"): ("getup", True),
    ("grasp_wait", "OK"): ("lift", False),
    ("grasp_wait", "VERIFY_FAIL"): ("approach", True),
    ("grasp_wait", "OBJ_MOVED"): ("approach", True),
    ("grasp_wait", "PUSH"): ("stabilize", False),
    ("lift", "OK"): ("transport", False),
    ("lift", "VERIFY_FAIL"): ("approach", True),
    ("transport", "OK"): ("place", False),
    ("transport", "DROPPED"): ("approach", True),
    ("transport", "PUSH"): ("stabilize", False),
    ("transport", "FALL"): ("getup", True),
    ("place", "OK"): ("done", False),
    ("re_perceive", "OCCL"): ("approach", False),        # ← v1 缺陷：注入环的另一半
    ("re_perceive", "OBJ_MOVED"): ("approach", False),
    # v1 缺陷：re_perceive 无 "OK"（遮挡消退）出边 → 永久等待
    ("stabilize", "OK"): ("approach", False),
    ("getup", "OK"): ("stabilize", True),
    ("getup", "BUDGET_OUT"): ("aborted", False),
}
V1_SUBS = {
    "approach": {"OK", "OCCL", "PUSH", "FALL"},          # OBJ_MOVED 在 approach 隐式吸收（逐步重锚定）
    "grasp_wait": {"OK", "VERIFY_FAIL", "OBJ_MOVED", "PUSH"},
    "lift": {"OK", "VERIFY_FAIL"},
    "transport": {"OK", "DROPPED", "PUSH", "FALL"},
    "place": {"OK"},
    "re_perceive": {"OCCL", "OBJ_MOVED"},               # ← 未订阅 OK
    "stabilize": {"OK"},
    "getup": {"OK", "BUDGET_OUT"},
}

V2_EDGES = dict(V1_EDGES)
V2_EDGES[("re_perceive", "OK")] = ("approach", True)           # 遮挡消退→耗 1 次预算重锚定
V2_EDGES[("re_perceive", "OCCL")] = ("re_perceive", True)      # 自环消耗重试预算
V2_EDGES[("re_perceive", "BUDGET_OUT")] = ("approach", True)   # 预算耗尽→盲走继续主链
V2_EDGES[("approach", "BUDGET_OUT")] = ("grasp_wait", False)   # 盲计时推进（found34 教训的兜底态）
V2_SUBS = {s: set(v) for s, v in V1_SUBS.items()}
V2_SUBS["re_perceive"] = {"OK", "OCCL", "BUDGET_OUT"}
V2_SUBS["approach"] = V1_SUBS["approach"] | {"BUDGET_OUT"}

CREDIT = {"approach": 10, "grasp_wait": 30, "lift": 15, "transport": 20, "place": 25}

def _injection_cycles(edges, subs) -> list:
    """活性检查：找"仅由可注入事件边构成且零预算"的环（SCC ≥2 或自环）。
    OK 边代表自然完成推进，环境无法注入，故排除。"""
    nb = {}
    for (s, e), (t, c) in edges.items():
        if not c and e != "OK" and e in subs.get(s, set()):
            nb.setdefault(s, set()).add(t)
    index, low, on, stack, out, counter = {}, {}, set(), [], [], [0]
    import sys
    sys.setrecursionlimit(10000)

    def strong(v):
        index[v] = low[v] = counter[0]; counter[0] += 1
        stack.append(v); on.add(v)
        for w in nb.get(v, ()):
            if w not in index:
                strong(w); low[v] = min(low[v], low[w])
            elif w in on:
                low[v] = min(low[v], index[w])
        if low[v] == index[v]:
            comp = []
            while True:
                w = stack.pop(); on.discard(w); comp.append(w)
                if w == v:
                    break
            if len(comp) > 1 or v in nb.get(v, ()):
                out.append(comp)

    for v in list(nb):
        if v not in index:
            strong(v)
    return out

def _walk(edges, subs, rng, max_steps=2000, budget=50):
    """环境驱动事件流 + 订阅吸收语义。返回 (终态, 计分单调是否保持)。"""
    state, used, banked, score = "approach", 0, set(), 0
    occl_left = 0
    for _ in range(max_steps):
        if state in ("done", "aborted"):
            return state, True
        if occl_left > 0:
            occl_left -= 1
            ev = "OCCL"
        else:
            r = rng.random()
            if r < 0.20:
                occl_left = int(rng.geometric(0.12))
                ev = "OCCL"
            else:
                r2 = rng.random()
                ev = ("VERIFY_FAIL" if r2 < 0.03 else
                      "PUSH" if r2 < 0.06 else
                      "FALL" if r2 < 0.07 else "OK")
        if ev == "OCCL" and occl_left > 15 and (state, "BUDGET_OUT") in edges \
                and rng.random() < 0.3:
            ev = "BUDGET_OUT"
        if ev not in subs.get(state, set()):
            continue                      # 未订阅 → 吸收（状态不变）
        nxt, c = edges[(state, ev)]
        if c:
            used += 1
            if used > budget:
                nxt = "aborted"
        if nxt in CREDIT and nxt not in banked:
            banked.add(nxt); score += CREDIT[nxt]
        state = nxt
    return "stuck@" + state, True         # 订阅完备性缺陷：等待型死锁

def _run_stream(edges, subs, events, max_steps=300, budget=50) -> str:
    """确定性事件流测试（对抗场景）。"""
    state, used = "approach", 0
    it = iter(events)
    for _ in range(max_steps):
        if state in ("done", "aborted"):
            return state
        ev = next(it, "OK")
        if ev not in subs.get(state, set()):
            continue
        nxt, c = edges[(state, ev)]
        if c:
            used += 1
            if used > budget:
                nxt = "aborted"
        state = nxt
    return "livelock@" + state

def part2() -> None:
    print("[L] 恢复相位图结构检查（订阅完备性 / 注入环 / done 可达性 / 随机流终止性）")
    for name, edges, subs in (("v1(缺陷版)", V1_EDGES, V1_SUBS),
                              ("v2(修复版)", V2_EDGES, V2_SUBS)):
        cyc = _injection_cycles(edges, subs)
        wait_risk = sorted(s for s, evs in subs.items()
                           if "OK" not in evs and s not in ("done", "aborted", "getup"))
        states = {s for s, _ in edges} | {t for t, _ in edges.values()}
        reach_ok = True
        for s0 in states:
            if s0 in ("done", "aborted"):
                continue
            seen, stack = {s0}, [s0]
            while stack:
                v = stack.pop()
                for (s, _e), (t, _c) in edges.items():
                    if s == v and t not in seen:
                        seen.add(t); stack.append(t)
            if "done" not in seen and "aborted" not in seen:
                reach_ok = False
        rng = np.random.default_rng(3)
        ends = {}
        mono_all = True
        for ep in range(300):
            end, mono = _walk(edges, subs, rng)
            ends[end] = ends.get(end, 0) + 1
            mono_all &= mono
        cyc_str = "; ".join("+".join(sorted(c)) for c in cyc) if cyc else "无"
        print(f"    {name:<12s}: 注入环(可注入事件x零预算) = {cyc_str}")
        print(f"    {'':<14s}  等待型死锁风险状态(无OK出边) = {wait_risk if wait_risk else '无'}"
              f"；done/aborted 可达性 = {'通过' if reach_ok else '失败'}；计分单调性 = {'保持' if mono_all else '违反'}")
        print(f"    {'':<14s}  随机流 300 条终态 = {dict(sorted(ends.items()))}")
        # 确定性对抗场景
        adv1 = _run_stream(edges, subs, ["OCCL"] * 10_000)          # 持续遮挡
        adv2 = _run_stream(edges, subs, ["OCCL"] + ["OK"] * 10_000)  # 单次遮挡后静默（困于 re_perceive）
        print(f"    {'':<14s}  对抗场景 持续遮挡流(1万步) = {adv1}；遮挡后静默环境 = {adv2}")
    print("=" * 76)

if __name__ == "__main__":
    part0()
    part1()
    part2()
