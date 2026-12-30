#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SIP-Overlay v1 — UniBot 第 3 轮（灵感词：状态隔离 / 语音合成）机制自检

I 层 SessionQuarantine：共享后端跨会话串扰、重置残留、故障爆炸半径
P 层 ProsodyStream   ：流式动作块的接缝修复、相位自适应 chunk 周期、韵律时长模型

纯机制级自检（参数化蒙特卡洛），非真机结果。
"""
from __future__ import annotations

import math
import numpy as np

# ============================================================================
# I 层：状态隔离（SessionQuarantine）
# ============================================================================

T_CHUNK = 0.8                 # f=10Hz, 每 8 步发一次请求
LAT_P50, LAT_P99 = 0.20, 0.80  # 常规推理时延假设（沿用第 2 轮 V 层）
LAT_SIGMA = math.log(LAT_P99 / LAT_P50) / 2.326
LAT_MU = math.log(LAT_P50)

STATE_SLOTS = [
    "obs_ring_buffer",     # obs_delta_indices 帧堆叠
    "session_token",       # 握手 + 每步 meta.token
    "task_grounding",      # 指令/开放词汇接地缓存
    "phase_fsm",           # 相位机状态
    "recovery_queue",      # 恢复事件队列/活性状态
    "retry_budget",        # 重试/预算计数
    "banked_score",        # 已 bank 步骤分/进度
    "planner_cache",       # best-of-N / 候选缓存
    "prosody_buffer",      # 流式动作接缝缓冲/韵律包络
    "rng_worker",          # RNG 与推理 worker 上下文
]


def _sim_crosstalk(C: int, n_chunks: int = 50, n_batches: int = 200,
                   seed: int = 7) -> tuple[float, float]:
    """共享后端 + 可重入请求（推理期间让出）且上下文为全局变量时的跨会话串扰。
    只统计其他会话在本次请求飞行期间启动请求（覆盖全局上下文）的情形。"""
    rng = np.random.default_rng(seed)
    req_n = req_aff = 0
    sess_n = sess_aff = 0
    for _ in range(n_batches):
        starts = (np.arange(n_chunks) * T_CHUNK)[None, :] + \
            rng.uniform(0.0, T_CHUNK, C)[:, None]
        durs = rng.lognormal(LAT_MU, LAT_SIGMA, (C, n_chunks))
        ends = starts + durs
        affected = np.zeros(C, dtype=bool)
        for i in range(C):
            others = np.delete(starts, i, axis=0).ravel()
            for k in range(n_chunks):
                s, e = starts[i, k], ends[i, k]
                hit = bool(np.any((others > s) & (others < e)))
                req_n += 1
                if hit:
                    req_aff += 1
                    affected[i] = True
        sess_n += C
        sess_aff += int(affected.sum())
    return req_aff / req_n, sess_aff / sess_n


def part_i() -> None:
    print("=" * 78)
    print("[I] 状态隔离：共享后端跨会话串扰（每会话 50 个请求≈40s；C=并发端口数）")
    print(f"    10 个可变态槽位：{', '.join(STATE_SLOTS)}")
    print(f"    请求周期 {T_CHUNK}s；推理时延 lognormal(p50={LAT_P50}s, p99={LAT_P99}s)")
    print(f"    {'并发会话 C':<12s}| {'受影响请求比例':<16s}| {'受影响会话比例':<16s}"
          f"| {'实现'} ")
    for C in (1, 2, 4, 8, 16):
        r, s = _sim_crosstalk(C)
        impl = ("进程独占(Approach 1)" if C == 1 else
                "共享全局上下文(无隔离) -> 全部受影响")
        print(f"    {C:<14d}| {r:6.1%}            | {s:6.1%}            | {impl}")
    print("    机制说明：token 若也在全局上下文，串扰表现为动作 meta.token 不匹配→")
    print("      协议层拒收（显性失败）；若仅 token 局部而 obs/相位/预算全局，则表现为")
    print("      动作被接受但内容错误（隐性污染）。两者都算该会话 run 失败，")
    print("      且只会发生在并发/重入路径上——单会话本地测试测不出来。")
    print("    故障爆炸半径：Approach 1 进程独占=1 会话；共享后端无隔离=全部 C 会话；")
    print("      共享后端+会话级 worker/监督器=1 会话（慢/崩溃会话被隔离重启）。")

    print("    重置残留风险（10 槽位 × 320 次评测；每槽位单次重置遗漏概率 q）：")
    print(f"      {'q':<10s}| {'单次会话无残留':<15s}| {'320 次至少一次残留':<18s}")
    for q in (1e-3, 1e-4, 1e-5, 1e-6):
        p_sess = (1.0 - q) ** len(STATE_SLOTS)
        p_batch = 1.0 - p_sess ** 320
        print(f"      {q:<10.0e}| {p_sess:8.1%}        | {p_batch:8.1%}")
    print("    -> 要 <5% 批次残留风险，需要每槽位遗漏率 < ~1.6e-5；人工 reset 清单")
    print("       不可靠，必须 reset 后重建状态指纹 == 空指纹 + 金丝雀测试覆盖全部槽位。")
    print("=" * 78)


# ============================================================================
# P 层：流式动作合成（ProsodyStream）
# ============================================================================

N_STEPS = 1000                 # 100s @10Hz
F_CTRL = 10.0
PHASES = [
    ("approach", 250, 0.00, 0.35, False),
    ("grasp",    100, 0.35, 0.40, True),
    ("lift",     100, 0.40, 0.55, True),
    ("transport", 350, 0.55, 0.85, False),
    ("place",    200, 0.85, 1.00, True),
]


def _minjerk(u: np.ndarray) -> np.ndarray:
    return 10.0 * u ** 3 - 15.0 * u ** 4 + 6.0 * u ** 5


def _reference():
    x = np.zeros(N_STEPS)
    labels = np.empty(N_STEPS, dtype=object)
    i = 0
    for name, L, a, b, _contact in PHASES:
        u = np.linspace(0.0, 1.0, L)
        x[i:i + L] = a + (b - a) * _minjerk(u)
        labels[i:i + L] = name
        i += L
    contact = np.isin(labels, [p[0] for p in PHASES if p[4]])
    return x, labels, contact


X_REF, PHASE_LABELS, CONTACT = _reference()


def _raw_commands(P: int, seed: int, sigma_e: float = 0.01,
                  sigma_s: float = 0.001) -> np.ndarray:
    """P 步硬切块：每块有独立模型偏置 eps（块内恒定）与逐步噪声。"""
    rng = np.random.default_rng(seed)
    cmd = np.zeros(N_STEPS)
    for t0 in range(0, N_STEPS, P):
        L = min(P, N_STEPS - t0)
        eps = rng.normal(0.0, sigma_e)
        eta = rng.normal(0.0, sigma_s, L)
        cmd[t0:t0 + L] = X_REF[t0:t0 + L] + eps + eta
    return cmd


def _declick(P: int, w: int, seed: int, sigma_e: float = 0.01,
             sigma_s: float = 0.001) -> np.ndarray:
    """边界去咔哒：新块首 w 步加指数/余弦衰减的偏移修正，使首步与上一块末步连续。
    不增加推理次数，也不要求更长的动作 horizon。"""
    rng = np.random.default_rng(seed)
    cmd = np.zeros(N_STEPS)
    prev_end = None
    for t0 in range(0, N_STEPS, P):
        L = min(P, N_STEPS - t0)
        eps = rng.normal(0.0, sigma_e)
        eta = rng.normal(0.0, sigma_s, L)
        vals = X_REF[t0:t0 + L] + eps + eta
        if prev_end is not None:
            m = min(w, L)
            j = np.arange(m)
            ramp = 0.5 * (1.0 - np.cos(np.pi * (j + 0.5) / w))
            vals[:m] += (prev_end - vals[0]) * (1.0 - ramp)
        cmd[t0:t0 + L] = vals
        prev_end = vals[-1]
    return cmd


def _slew(cmd: np.ndarray, max_step: float) -> np.ndarray:
    out = cmd.copy()
    for i in range(1, len(out)):
        d = out[i] - out[i - 1]
        if abs(d) > max_step:
            out[i] = out[i - 1] + math.copysign(max_step, d)
    return out


def _seam_metrics(cmd: np.ndarray, P: int, w_hint: int) -> tuple[float, float, float, float]:
    dx = np.abs(np.diff(cmd))
    seam_idx = np.arange(P, len(cmd), P) - 1
    win = max(1, w_hint)
    jumps = np.array([
        dx[max(0, i - 1):min(len(dx), i + win + 1)].max() for i in seam_idx
    ])
    c = CONTACT[seam_idx]
    seam_jump = float(jumps[c].mean())
    event_rate = float(np.mean(jumps[c] > 0.01))
    rmse = float(np.sqrt(np.mean((cmd - X_REF) ** 2)))
    max_err = float(np.max(np.abs(cmd - X_REF)))
    return seam_jump, event_rate, rmse, max_err


def _phase_table() -> None:
    p50, p99 = LAT_P50, LAT_P99
    sigma = math.log(p99 / p50) / 2.326
    mu = math.log(p50)
    cdf = lambda z: 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))

    def overrun(D: float) -> tuple[float, float]:
        z = (math.log(D) - mu) / sigma
        surv = 1.0 - cdf(z)
        stop = math.exp(mu + sigma ** 2 / 2.0) * (1.0 - cdf(z - sigma)) - D * surv
        return surv, max(0.0, stop)

    phase_steps = {p[0]: p[1] for p in PHASES}
    contact_names = [p[0] for p in PHASES if p[4]]
    free_names = [p[0] for p in PHASES if not p[4]]

    plans = {
        "定长 P=4":  {k: 4 for k in phase_steps},
        "定长 P=6":  {k: 6 for k in phase_steps},
        "定长 P=8":  {k: 8 for k in phase_steps},
        "定长 P=12": {k: 12 for k in phase_steps},
        "自适应A 自由12/接触6":  {"approach": 12, "grasp": 6, "lift": 6,
                                "transport": 12, "place": 6},
        "自适应B 自由12/接触5":  {"approach": 12, "grasp": 5, "lift": 5,
                                "transport": 12, "place": 5},
    }
    print("[P] 相位自适应 chunk 周期（推理 p50=0.20s/p99=0.80s；100s 任务/5 相位）")
    print(f"    {'方案':<22s}| {'推理次数':<8s}| {'超时块/run':<10s}|"
          f" {'预算损耗s':<9s}| {'接触反应s':<9s}| {'自由反应s':<9s}")
    for name, plan in plans.items():
        calls = 0.0
        over = 0.0
        loss = 0.0
        for ph, L in phase_steps.items():
            P = plan[ph]
            n = math.ceil(L / P)
            D = P / F_CTRL
            surv, stop = overrun(D)
            calls += n
            over += n * surv
            loss += n * stop
        react = lambda names: sum(plan[nm] * (1.0 / F_CTRL) / 2.0 * phase_steps[nm]
                                  for nm in names) / sum(phase_steps[nm] for nm in names)
        print(f"    {name:<24s}| {calls:5.0f}   | {over:8.2f}  |"
              f" {loss:7.2f}  | {react(contact_names):7.2f}  | {react(free_names):7.2f}")
    print("    （反应延迟=干扰在块内均匀到达时的平均重规划等待；超时块=推理>块时长；")
    print("      预算损耗=sum E[(L-D)+]，不含 Watchtower 兜底后的封顶）")


def part_p() -> None:
    P = 8
    n_seeds = 200
    rows = []
    for name, fn, w_hint in [
        ("raw 硬切块", lambda s: _raw_commands(P, s), 0),
        ("declick w=1", lambda s: _declick(P, 1, s), 1),
        ("declick w=2", lambda s: _declick(P, 2, s), 2),
        ("declick w=4", lambda s: _declick(P, 4, s), 4),
        ("declick w=6", lambda s: _declick(P, 6, s), 6),
        ("slew maxstep=0.008", lambda s: _slew(_raw_commands(P, s), 0.008), 0),
    ]:
        ms = np.array([_seam_metrics(fn(s), P, w_hint) for s in range(n_seeds)])
        rows.append((name, ms.mean(axis=0)))
    print("=" * 78)
    print("[P] 流式动作接缝修复（P=8 步=0.8s；1000 步参考轨迹；偏置 sigma=0.01/块；")
    print("    接触相位=grasp/lift/place；阈值为单步位移 0.01 归一化单位）")
    print(f"    {'方案':<22s}| {'接触接缝|Δx|':<12s}| {'接触跳变超阈率':<12s}|"
          f" {'RMSE':<8s}| {'最大偏差':<8s}")
    for name, (sj, ev, rmse, mx) in rows:
        print(f"    {name:<24s}| {sj:9.4f}    | {ev:9.1%}    | {rmse:7.4f} | {mx:7.4f}")
    print("    -> 仅去边界偏移（不增推理次数、不增动作 horizon）即可把接触接缝")
    print("       超阈率从 ~46% 降到 ~8.5%（w=4）/ ~2.3%（w=6）；slew 限幅可归零但")
    print("       会改变有意快速动作，需按运动学上限标定而非拍脑袋。")
    print("-" * 78)
    _phase_table()
    print("-" * 78)
    print("[P] 韵律时长模型：剩余预算 B 下先压缩自由相位速度（接触相位 40s 保持 1.0x）")
    free_s, contact_s = 60.0, 40.0
    cap = 1.5
    print(f"    标称：自由相位 {free_s:.0f}s + 接触相位 {contact_s:.0f}s = 100s；"
          f"速度倍率上限 {cap}x")
    print(f"    {'剩余预算 B':<12s}| {'所需自由速度倍率':<18s}| {'可行性'}")
    for B in (100.0, 90.0, 80.0, 70.0, 60.0):
        need = free_s / max(B - contact_s, 1e-9)
        ok = "可行" if need <= cap else "超上限→不加速接触，提前 bank/止损"
        print(f"    {B:5.0f}s      | {need:6.2f}x            | {ok}")
    print("=" * 78)


if __name__ == "__main__":
    part_i()
    part_p()
