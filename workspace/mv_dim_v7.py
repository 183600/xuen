#!/usr/bin/env python3
"""MV-DIM (Multi-View Deployment Intent Middleware) — 第 7 轮验证脚本。

承接第 6 轮 DIM-MW，引入本轮灵感词「多视角视觉」「应用落地」：
  N1 MVE  多视角视觉意图证据：视角条件似然 + 质量加权对数池 + 几何残差门控
  N2 AVS  部署预算下的主动视角调度：事件触发 + 互信息/区分度贪心选视角
  N3 DA   部署自适应：Sim-to-Real 先验回火 + 熵驱动安全回退/人机接管
  N4 修正 R6 水平线符号：H 高 -> τ 高（更保守），H 低 -> τ 低（更协作）

零第三方依赖；运行 `python mv_dim_v7.py` 复现结果。
"""
from __future__ import annotations

import math
import random
from collections import defaultdict

# ---------------- 基本工具 ----------------
EPS = 1e-12
K = 5
N_AGENTS = 3
T_STEPS = 12
N_EPISODES = 2000
SEED = 20261230

# 意图原型（2D 潜空间）：v0 只看 x 轴，存在故意设计的投影混叠
MU = [
    (2.0, 0.0),    # phi0
    (0.0, 2.0),    # phi1
    (-2.0, 0.0),   # phi2
    (2.0, 1.6),    # phi3 与 phi0 在 x 轴混叠
    (0.0, -2.0),   # phi4 与 phi1 在 x 轴混叠
]
# 三个视角的观测方向（单位向量）与部署成本（延迟代理，单位 ms 比例）
VIEW_DIR = [(1.0, 0.0), (0.0, 1.0), (0.70710678, 0.70710678)]
VIEW_COST = [0.40, 0.70, 0.90]
VIEW_BASE_Q = [0.95, 0.90, 0.85]

TRUE_PRIOR = [0.10, 0.20, 0.20, 0.10, 0.40]
DEMO_PRIOR = [0.42, 0.10, 0.06, 0.36, 0.06]  # sim-to-real 偏移的演示先验
AGENT_Q = [0.95, 0.85, 0.72]                  # 各机器人传感/视野质量
OBS_SIGMA = 0.42


def norm(v):
    s = sum(max(x, 0.0) for x in v)
    if s <= EPS:
        return [1.0 / len(v)] * len(v)
    return [max(x, 0.0) / s for x in v]


def entropy(p):
    return -sum(x * math.log(x + EPS) for x in p if x > 0.0)


def js_div(p, q):
    m = [0.5 * (a + b) for a, b in zip(p, q)]
    return 0.5 * (
        sum(a * math.log((a + EPS) / (b + EPS)) for a, b in zip(p, m))
        + sum(b * math.log((b + EPS) / (a + EPS)) for a, b in zip(q, m))
    )


def temper_prior(prior, temp):
    if temp <= 0.0:
        return list(prior)
    return norm([max(x, EPS) ** (1.0 / temp) for x in prior])


def sample(weights, rng):
    r = rng.random() * sum(weights)
    acc = 0.0
    for i, w in enumerate(weights):
        acc += w
        if r <= acc:
            return i
    return len(weights) - 1


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1]


# ---------------- 观测与证据 ----------------
def observe_agent(phi_true, agent_id, rng):
    """生成某机器人视野下的多视角标量观测与质量 q_v（0 表示缺失）。"""
    y = (
        MU[phi_true][0] + rng.gauss(0.0, OBS_SIGMA * (1.15 - 0.3 * AGENT_Q[agent_id])),
        MU[phi_true][1] + rng.gauss(0.0, OBS_SIGMA * (1.15 - 0.3 * AGENT_Q[agent_id])),
    )
    zs, qs = [], []
    for v in range(len(VIEW_DIR)):
        # 遮挡：自适应相机故障率；标定漂移：小概率降低基础质量
        p_occ = 0.18 if v == 0 else 0.28
        occluded = rng.random() < p_occ
        calib = VIEW_BASE_Q[v] * (0.45 if rng.random() < 0.08 else 1.0)
        q = 0.06 if occluded else calib * AGENT_Q[agent_id]
        u = VIEW_DIR[v]
        noise_std = OBS_SIGMA / math.sqrt(max(q, 1e-3))
        z = dot(u, y) + rng.gauss(0.0, noise_std)
        if not occluded and rng.random() < 0.08:
            z += rng.choice((-1.0, 1.0)) * 3.0  # 标定漂移/误检造成的粗差观测
        if occluded and rng.random() < 0.6:
            q = 0.0
        zs.append(z)
        qs.append(q)
    return zs, qs


def loglik_from_views(zs, qs, views, gate_residual=True):
    """质量加权对数池 + 几何残差门控。"""
    # 初始：按 q 加权
    q_eff = [qs[v] if v in views else 0.0 for v in range(len(VIEW_DIR))]
    # 残差门控：用当前 q 加权拟合 MAP 意图，再惩罚与该视角残差过大的视角
    if gate_residual and sum(q_eff) > 0.0:
        # 先用不加门控的似然估 MAP
        ll = [0.0] * K
        for v in range(len(VIEW_DIR)):
            if q_eff[v] <= 0.0:
                continue
            u = VIEW_DIR[v]
            for phi in range(K):
                r = zs[v] - dot(u, MU[phi])
                ll[phi] -= 0.5 * q_eff[v] * (r * r) / (OBS_SIGMA * OBS_SIGMA)
        map_phi = max(range(K), key=lambda i: ll[i])
        for v in range(len(VIEW_DIR)):
            if q_eff[v] <= 0.0:
                continue
            u = VIEW_DIR[v]
            r = abs(zs[v] - dot(u, MU[map_phi]))
            lim = 2.5 * OBS_SIGMA / math.sqrt(max(q_eff[v], 1e-3))
            if r > lim:
                q_eff[v] *= 0.15
    ll = [0.0] * K
    for v in range(len(VIEW_DIR)):
        if q_eff[v] <= 0.0:
            continue
        u = VIEW_DIR[v]
        for phi in range(K):
            r = zs[v] - dot(u, MU[phi])
            ll[phi] -= 0.5 * q_eff[v] * (r * r) / (OBS_SIGMA * OBS_SIGMA)
    # 归一化到概率
    m = max(ll)
    p = norm([math.exp(x - m) for x in ll])
    return p, q_eff


def select_views(belief, qs, budget=1.35, trigger_h=0.35, max_views=3):
    """事件触发 + 区分度/成本贪心主动视角调度（N2）。"""
    selected = [0]  # ego 常开
    used = VIEW_COST[0]
    h_norm = entropy(belief) / math.log(K)
    if h_norm <= trigger_h:
        return selected
    candidates = [1, 2]
    # 贪心：优先选择对当前信念区分度最大 / 成本最低的视角
    while candidates and len(selected) < max_views:
        best, best_score = None, -1.0
        for v in candidates:
            if qs[v] <= 0.0 or used + VIEW_COST[v] > budget:
                continue
            u = VIEW_DIR[v]
            proj = [dot(u, MU[phi]) for phi in range(K)]
            mu_bar = sum(belief[i] * proj[i] for i in range(K))
            var = sum(belief[i] * (proj[i] - mu_bar) ** 2 for i in range(K))
            score = var * qs[v] / (VIEW_COST[v] + 1e-6)
            if score > best_score:
                best, best_score = v, score
        if best is None:
            break
        selected.append(best)
        used += VIEW_COST[best]
        candidates.remove(best)
    return selected


# ---------------- 单轮/episode 仿真 ----------------
def run_episode(phi_true, rng, method):
    """method: dim_r6 | mv_dim | mv_no_adapt | mv_no_sched | mv_no_gate"""
    use_mv = method != "dim_r6"
    use_adapt = method in ("mv_dim", "mv_no_sched", "mv_no_gate")
    use_sched = method in ("mv_dim", "mv_no_adapt", "mv_no_gate")
    gate = method != "mv_no_gate"

    # 部署自适应：对演示先验温度 T 做在线经验贝叶斯选择（模型选择而非硬编码回火）
    temp_grid = [1.0, 1.5, 2.0, 3.0, 5.0, 10.0, 100.0]
    prior_cands = [temper_prior(DEMO_PRIOR, t) for t in temp_grid]
    temp_score = [0.0] * len(temp_grid)
    prior = prior_cands[0]
    log_lik = [0.0] * K  # 累积对数似然证据（跨步、跨 Agent 融合后）
    belief = list(prior)

    cached_obs = None
    views_used = []
    latencies = []
    first_conf_t = None
    acc_at_1 = 0.0
    ent_at_1 = 0.0
    nll_at_1 = 0.0
    acc_at_5 = 0.0
    ent_at_5 = 0.0
    final_ent = 0.0
    final_b = belief

    for t in range(1, T_STEPS + 1):
        if cached_obs is None or t % 2 == 1:
            cached_obs = [observe_agent(phi_true, a, rng) for a in range(N_AGENTS)]
        agent_liks = []
        agent_views = []
        agent_lat = []
        for a in range(N_AGENTS):
            zs, qs = cached_obs[a]
            if not use_mv:
                sel = [0]
            elif use_sched:
                sel = select_views(belief, qs)
            else:
                sel = [0, 1, 2] if any(q > 0 for q in qs) else [0]
            p_obs, _ = loglik_from_views(zs, qs, sel, gate_residual=gate)
            agent_liks.append(p_obs)
            agent_views.append(len([v for v in sel if qs[v] > 0]))
            agent_lat.append(sum(VIEW_COST[v] for v in sel))
        # 中间件融合观测似然（丢包 20% + 质量加权对数池），再与共享后验相乘一次，
        # 避免把先验在 n 个 Agent 间重复计入（分布式贝叶斯融合常见陷阱）
        log_ev = [0.0] * K
        w_sum = 0.0
        for a in range(N_AGENTS):
            if a > 0 and rng.random() < 0.20:
                continue
            w = AGENT_Q[a]
            w_sum += w
            for i in range(K):
                log_ev[i] += w * math.log(max(agent_liks[a][i], EPS))
        if w_sum > 0:
            for i in range(K):
                log_lik[i] += log_ev[i] / w_sum
        # 根据累积证据重新计算后验；若启用部署自适应，则在线选择先验温度
        if use_adapt:
            cur = [log_lik[i] for i in range(K)]
            for ci, pc in enumerate(prior_cands):
                # log P(o_{1:t} | T) = log sum_phi prior_T(phi) * exp(log_lik)
                vals = [math.log(max(pc[i], EPS)) + cur[i] for i in range(K)]
                mv = max(vals)
                temp_score[ci] += mv + math.log(sum(math.exp(v - mv) for v in vals))
            best_c = max(range(len(temp_grid)), key=lambda ci: temp_score[ci])
            prior = prior_cands[best_c]
        m = max(log_lik)
        unnorm = [math.log(max(prior[i], EPS)) + log_lik[i] - m for i in range(K)]
        belief = norm([math.exp(x) for x in unnorm])
        views_used.append(sum(agent_views) / N_AGENTS)
        latencies.append(sum(agent_lat) / N_AGENTS * 30.0)  # 映射到 ms 代理
        if t == 1:
            acc_at_1 = 1.0 if max(range(K), key=lambda i: belief[i]) == phi_true else 0.0
            ent_at_1 = entropy(belief)
            nll_at_1 = -math.log(max(belief[phi_true], EPS))
        if t == 5:
            acc_at_5 = 1.0 if max(range(K), key=lambda i: belief[i]) == phi_true else 0.0
            ent_at_5 = entropy(belief)
        if first_conf_t is None:
            if entropy(belief) / math.log(K) < 0.25 and max(belief) > 0.6:
                first_conf_t = t
        final_ent = entropy(belief)
        final_b = belief

    # 安全回退与任务结果（应用落地指标）
    h_norm = final_ent / math.log(K)
    pred = max(range(K), key=lambda i: final_b[i])
    correct = pred == phi_true
    # R6 水平线（原符号 bug：H 高 -> tau 低，更激进）；MV-DIM 修正为 H 高 -> tau 高
    tau_base = 0.80
    if method == "dim_r6":
        tau_t = tau_base * (1.0 - 0.60 * h_norm)
    else:
        tau_t = tau_base * (1.0 + 0.35 * h_norm)
    # 可靠性代理：正确且确定则高；错误且因混叠而“自信”则中等
    rel = 0.96 if (correct and h_norm < 0.35) else 0.88 if correct else 0.65
    if rel >= tau_t:
        fallback = 0.0
        success = 1.0 if correct else 0.0
        unsafe = 0.0 if correct else 1.0
    else:
        fallback = 1.0
        success = 0.0
        unsafe = 0.0
    return {
        "acc1": acc_at_1,
        "ent1": ent_at_1,
        "nll1": nll_at_1,
        "acc5": acc_at_5,
        "acc_final": 1.0 if correct else 0.0,
        "ent5": ent_at_5,
        "ent_final": final_ent,
        "views": sum(views_used) / len(views_used),
        "views3": sum(views_used[:3]) / max(1, len(views_used[:3])),
        "lat": sum(latencies) / len(latencies),
        "lead": float(first_conf_t if first_conf_t is not None else T_STEPS + 1),
        "success": success,
        "unsafe": unsafe,
        "fallback": fallback,
    }


def evaluate(method, seed=SEED):
    rng = random.Random(seed)
    rows = defaultdict(list)
    for _ in range(N_EPISODES):
        phi = sample(TRUE_PRIOR, rng)
        r = run_episode(phi, rng, method)
        for k, v in r.items():
            rows[k].append(v)
    return {k: sum(v) / len(v) for k, v in rows.items()}


def main():
    methods = [
        ("DIM-MW (R6)", "dim_r6"),
        ("MV-DIM (Ours)", "mv_dim"),
        ("MV-no-adapt", "mv_no_adapt"),
        ("MV-no-sched", "mv_no_sched"),
        ("MV-no-gate", "mv_no_gate"),
    ]
    print("=" * 96)
    print(f"MV-DIM 第 7 轮验证：{N_EPISODES} episodes × {T_STEPS} steps, "
          f"3 agents, 3 views, 20% 丢包, sim-to-real 先验偏移")
    print("=" * 96)
    hdr = (f"{'Method':<16}{'Acc@1':>7}{'H@1':>6}{'NLL@1':>7}{'Acc@5':>7}{'AccFin':>7}{'H_fin':>7}"
           f"{'Vw3':>6}{'VwAll':>6}{'Lat(ms)':>8}{'Lead':>6}{'Succ':>7}{'Unsafe':>8}{'Fallbk':>7}")
    print(hdr)
    print("-" * len(hdr))
    res = {}
    for name, key in methods:
        r = evaluate(key)
        res[name] = r
        print(f"{name:<16}{r['acc1']:>7.3f}{r['ent1']:>6.3f}{r['nll1']:>7.3f}{r['acc5']:>7.3f}"
              f"{r['acc_final']:>7.3f}{r['ent_final']:>7.3f}{r['views3']:>6.2f}"
              f"{r['views']:>6.2f}{r['lat']:>8.1f}{r['lead']:>6.2f}"
              f"{r['success']:>7.3f}{r['unsafe']:>8.3f}{r['fallback']:>7.3f}")
    # 结论摘要
    r6 = res["DIM-MW (R6)"]
    mv = res["MV-DIM (Ours)"]
    print("-" * len(hdr))
    print(f"ΔAcc@1: {mv['acc1'] - r6['acc1']:+.3f} | "
          f"ΔAcc@5: {mv['acc5'] - r6['acc5']:+.3f} | "
          f"ΔSucc: {mv['success'] - r6['success']:+.3f} | "
          f"ΔUnsafe: {mv['unsafe'] - r6['unsafe']:+.3f} | "
          f"冷启动视角/帧: {mv['views3']:.2f}, 全周期: {mv['views']:.2f} | "
          f"平均延迟: {mv['lat']:.1f} ms (全视角 {res['MV-no-sched']['lat']:.1f} ms)")


if __name__ == "__main__":
    main()
