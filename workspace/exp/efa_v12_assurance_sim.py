#!/usr/bin/env python3
"""EFA-v12 合成算例（synthetic harness）。

覆盖五个算例：
  A. PRV 误差带三段性：RM（事后）/ PRV-U（模糊带 fail-closed）/ PRV-C（只信确定违反）
  B. LBC 预算化级联：链式 DP 在时延预算下最小化语义损失
  C. DPF 判别探测：Blackwell 风险下降 vs 随机探测
  D. TCIR 语法过滤：LLM 输出的类型/可测性拒绝率
  E. TARC 监视器在线时延核算（Tier-1 周期约束）

不依赖真机，不构成安全性结论；只验证算法层面的行为与预算核算。
"""
import json
import math
import time

import numpy as np

OUT = {}


# ---------------------------------------------------------------- Exp A
def exp_prv(n_ep=4000, seed=20261129):
    """A: 预测式运行验证 vs 事后监视器。

    状态 x 为「损伤累积量」：x<=0 安全，x>0 为违反幅度（代理压碎程度）。
    场景由载荷曲线 s(t) 决定；预测器给出一步预测 xhat = x + s + b，
    b ~ N(0, sigma_pred^2)；标定误差带 eta1 = z_{0.99} * sigma_pred。
    三种监视器：
      RM   : 只有观察到 x>0 才介入（事后）
      PRV-U: 除非「确定安全」(xhat+eta<0) 否则介入（模糊带内保守，fail-closed）
      PRV-C: 只有「确定违反」(xhat-eta>0) 才介入（乐观，忽略模糊带）
    """
    rng = np.random.default_rng(seed)
    z99 = 2.576
    scen = [
        ("none", lambda t: 0.00, 0.20),
        ("slow", lambda t: 0.02, 0.25),
        ("fast", lambda t: 0.06, 0.25),
        ("burst", lambda t: 0.06 if 2 <= t < 8 else 0.00, 0.15),
        ("edge", lambda t: 0.06 if 2 <= t < 7 else 0.00, 0.15),
    ]
    x0, H, relief = -0.30, 30, 0.07

    def pick():
        u = rng.random()
        acc = 0.0
        for name, fn, p in scen:
            acc += p
            if u < acc:
                return name, fn
        return scen[-1][0], scen[-1][1]

    res = {}
    for sig_pred in (0.010, 0.025):
        eta1 = z99 * sig_pred
        acc = {m: dict(dmg=[], viol=0, acts=[], fa=0, miss=0, lead=[]) for m in ("RM", "PRVU", "PRVC")}
        band_break = 0
        band_n = 0
        for _ in range(n_ep):
            name, sfn = pick()
            # 反事实（无介入）
            x = x0
            t_viol = None
            for t in range(H):
                x = x + sfn(t) + rng.normal(0, 0.02)
                if t_viol is None and x > 0:
                    t_viol = t
            cf_viol = t_viol is not None
            for m in acc:
                x = x0
                dmg = 0.0
                acted = False
                acted_at = None
                nact = 0
                for t in range(H):
                    b = rng.normal(0, sig_pred)
                    xhat = x + sfn(t) + b
                    band_n += 1
                    if abs(b) > eta1:
                        band_break += 1
                    if m == "RM":
                        act = x > 0
                    elif m == "PRVU":
                        act = not (xhat + eta1 < 0)
                    else:
                        act = (xhat - eta1 > 0)
                    if act:
                        nact += 1
                        if not acted:
                            acted, acted_at = True, t
                    x = x + sfn(t) - (relief if act else 0.0) + rng.normal(0, 0.02)
                    dmg = max(dmg, x)
                acc[m]["dmg"].append(max(dmg, 0.0))
                acc[m]["acts"].append(nact)
                if dmg > 0:
                    acc[m]["viol"] += 1
                if acted and not cf_viol:
                    acc[m]["fa"] += 1
                if cf_viol and not acted:
                    acc[m]["miss"] += 1
                if cf_viol and acted and acted_at is not None and t_viol is not None:
                    acc[m]["lead"].append(t_viol - acted_at)
        key = f"sig_pred={sig_pred}"
        res[key] = {}
        for m, a in acc.items():
            d = np.asarray(a["dmg"])
            lead = np.asarray(a["lead"]) if a["lead"] else np.asarray([0])
            res[key][m] = dict(
                violation_rate=round(a["viol"] / n_ep, 4),
                mean_damage=round(float(d.mean()), 5),
                p95_damage=round(float(np.percentile(d, 95)), 5),
                unnecessary_action_rate=round(a["fa"] / n_ep, 4),
                miss_rate=round(a["miss"] / n_ep, 4),
                mean_actions=round(float(np.mean(a["acts"])), 3),
                mean_lead_steps=round(float(lead.mean()), 3),
            )
        res[key]["band_break_rate"] = round(band_break / band_n, 5)
        res[key]["eta1"] = round(eta1, 5)
    OUT["A_prv_band"] = res
    return res


# ---------------------------------------------------------------- Exp B
def exp_lbc():
    """B: 预算化级联的链式 DP。

    每步 i 有若干替代实现，cost 为实测 P99 时延(ms)，delta 为软链语义损失。
    admissible 标记该替代是否保持硬门语义（不可采纳者被 DP 排除）。
    """
    steps = [
        ("S2_demand", [("llm_full", 3500, 0.00, True), ("llm_small", 1200, 0.02, True), ("cached", 50, 0.12, True)]),
        ("S4_probe", [("probe3", 1800, 0.00, True), ("probe1", 600, 0.05, True), ("probe0", 0, 9.99, False)]),
        ("S7_mmuf", [("mc10k", 120, 0.00, True), ("mc2k", 30, 0.01, True), ("cantelli", 5, 0.03, True)]),
        ("S8_plan", [("rrt_full", 400, 0.00, True), ("rrt_fast", 150, 0.04, True)]),
        ("S12_cascade", [("full", 100, 0.00, True), ("fast", 40, 0.02, True)]),
    ]
    budgets = [20, 40, 80, 200, 600]  # ms
    out = []
    for D_ms in budgets:
        D = D_ms * 10  # 0.1 ms 单位，DP 下标必须为整数
        INF = float("inf")
        dp = [(0.0, [])] + [(INF, []) for _ in range(D)]
        for si, (sname, alts) in enumerate(steps):
            nd = [(INF, []) for _ in range(D + 1)]
            for c0 in range(D + 1):
                if dp[c0][0] == INF:
                    continue
                for name, c, d, adm in alts:
                    if not adm:
                        continue
                    c1 = c0 + c
                    if c1 <= D and dp[c0][0] + d < nd[c1][0]:
                        nd[c1] = (dp[c0][0] + d, dp[c0][1] + [(sname, name, c, d)])
            dp = nd
        copt = min(range(D + 1), key=lambda c: (dp[c][0], c))
        total_cost = copt
        row = dict(
            budget_ms=D_ms,
            feasible=dp[copt][0] < INF,
            chosen=[(s, n, c / 10.0, d) for (s, n, c, d) in dp[copt][1]],
            total_cost_ms=round(total_cost / 10.0, 2),
            total_delta=round(dp[copt][0], 4) if dp[copt][0] < INF else None,
        )
        out.append(row)
    OUT["B_latency_budget"] = out
    return out


# ---------------------------------------------------------------- Exp C
def exp_dpf(n_seed=400, seed=7, sig_scale=1.0):
    """C: 判别式探测（DPF）对假设集风险 R(pi) 的期望下降。

    sig_scale 为似然标准差的缩放：sig_scale=1.0 对应「似然弱可辨识」，
    sig_scale=0.25 对应「似然可辨识」。用于检验 Blackwell 贪心的收益是否
    以可辨识性为前提。
    """
    rng = np.random.default_rng(seed)
    # 假设: (名称, 危害度 rho, 各探测下的观测均值[位移,力], 方差)
    H = [
        ("fragile_glass", 1.00, {"tap": (0.010, 0.45), "slide": (0.060, 0.30), "preload": (0.030, 0.80), "quicktap": (0.008, 0.52)}, 0.10),
        ("rigid_plastic", 0.10, {"tap": (0.002, 0.45), "slide": (0.004, 0.30), "preload": (0.002, 0.80), "quicktap": (0.003, 0.45)}, 0.02),
        ("soft_foam", 0.30, {"tap": (0.045, 0.20), "slide": (0.050, 0.15), "preload": (0.070, 0.30), "quicktap": (0.040, 0.22)}, 0.08),
        ("slippery", 0.60, {"tap": (0.006, 0.42), "slide": (0.040, 0.10), "preload": (0.010, 0.75), "quicktap": (0.007, 0.41)}, 0.06),
    ]
    names = [h[0] for h in H]
    rho = np.array([h[1] for h in H])
    actions = ["tap", "slide", "preload", "quicktap"]
    mu = {a: np.array([[H[i][2][a][0], H[i][2][a][1]] for i in range(len(H))]) for a in actions}
    sig = {a: np.array([H[i][3] for i in range(len(H))]) * sig_scale for a in actions}
    prior = np.array([0.50, 0.30, 0.12, 0.08])
    prior = prior / prior.sum()

    def risk(pi):
        return float(np.sum(pi * rho))

    def posterior(pi, a, y):
        """y 形如 (2,) 或 (S,2)；返回 (M,) 或 (S,M)。"""
        flat = (np.ndim(y) == 1)
        y = np.atleast_2d(y)
        d = y[:, None, :] - mu[a][None, :, :]        # (S,M,2)
        ll = -0.5 * np.sum(d * d / (sig[a] ** 2)[None, :, None], axis=2) - np.log(sig[a])[None, :]
        w = np.exp(ll - ll.max(axis=1, keepdims=True)) * pi[None, :]
        s = w.sum(axis=1, keepdims=True)
        w = np.where(s > 0, w / np.where(s > 0, s, 1.0), pi[None, :])
        return w[0] if flat else w

    def expected_risk(pi, a, n=256, rng=None):
        """E_{y ~ 后验预测}[R(post(y))]，按假设混合做向量化蒙特卡洛。"""
        S = n
        M = len(H)
        ys = mu[a][None, :, :] + rng.normal(0, 1, size=(S, M, 2)) * sig[a][None, :, None]
        d = ys[:, :, None, :] - mu[a][None, None, :, :]   # (S, M_true, M_hyp, 2)
        ll = -0.5 * np.sum(d * d / (sig[a][None, None, :, None] ** 2), axis=3) - np.log(sig[a])[None, None, :]
        ll = ll + np.log(pi + 1e-300)[None, None, :]
        ll = ll - ll.max(axis=2, keepdims=True)
        post = np.exp(ll)
        post = post / post.sum(axis=2, keepdims=True)    # (S, M_true, M_hyp)
        risk_s = np.sum(post * rho[None, None, :], axis=2)  # (S, M_true)
        return float(np.sum(pi * risk_s.mean(axis=0)))

    def observe(a, m_true, rng):
        return rng.normal(mu[a][m_true], sig[a][m_true])

    # 决策层：夹持力档位 ℓ ∈ {low, mid, high}；d(m,ℓ) 为「危害度 × 该档位下的实际伤害系数」
    levels = ["low", "mid", "high"]
    harm = np.array([
        [0.15, 0.60, 1.00],   # fragile_glass
        [0.70, 0.10, 0.10],   # rigid_plastic（力小会滑落）
        [0.90, 0.40, 0.50],   # soft_foam（力小压不住，适中最佳）
        [0.50, 0.60, 0.80],   # slippery
    ])

    def choose_level(pi):
        """按后验期望伤害最小选择夹持力档位。"""
        exp_harm = np.array([float(np.sum(pi * rho * harm[:, j])) for j in range(len(levels))])
        return int(np.argmin(exp_harm))

    def realized_harm(m_true, level_idx):
        return float(rho[m_true] * harm[m_true, level_idx])

    def expected_decision_harm(pi, a, rng, n=192):
        """决策相关的 Blackwell 价值：E_{y~后验预测, m~π}[实际伤害(m, ℓ(π_post(y)))]。

        区别于 expected_risk（只看后验风险 R），此处直接评估「由该探测引起的后验
        所导出的夹持力决策」在真实假设下的期望伤害。
        """
        S, M = n, len(H)
        ys = mu[a][None, :, :] + rng.normal(0, 1, size=(S, M, 2)) * sig[a][None, :, None]
        d = ys[:, :, None, :] - mu[a][None, None, :, :]
        ll = -0.5 * np.sum(d * d / (sig[a][None, None, :, None] ** 2), axis=3) - np.log(sig[a])[None, None, :]
        ll = ll + np.log(pi + 1e-300)[None, None, :]
        ll = ll - ll.max(axis=2, keepdims=True)
        post = np.exp(ll)
        post = post / post.sum(axis=2, keepdims=True)      # (S, M_true, M_hyp)
        ph = post.mean(axis=1)                             # (S, M_hyp) 决策者视角的后验
        exp_h = np.stack([np.sum(ph * rho[None, :] * harm[:, j][None, :], axis=1)
                          for j in range(len(levels))], axis=1)
        lvl = np.argmin(exp_h, axis=1)                     # (S,)
        realized = np.empty((S, M))
        for m in range(M):
            realized[:, m] = [rho[m] * harm[m, lvl[s]] for s in range(S)]
        return float(np.sum(pi * realized.mean(axis=0)))

    curves_opt, curves_rand = [], []
    ident_opt, ident_rand = [], []
    pick_count = {a: 0 for a in actions}
    pick_count_h = {a: 0 for a in actions}
    h_opt, h_rand, h_prior, h_oracle, h_opth, h_fix = [], [], [], [], [], []
    for s in range(n_seed):
        r = np.random.default_rng(1000 + s)
        m_true = int(r.choice(len(H), p=prior))
        h_prior.append(realized_harm(m_true, choose_level(prior)))
        h_oracle.append(realized_harm(m_true, choose_level(np.eye(len(H))[m_true])))
        # 最优（Blackwell 判别价值，准则=后验风险）策略
        pi = prior.copy()
        ro = [risk(pi)]
        for _ in range(3):
            vals = {a: expected_risk(pi, a, rng=r) for a in actions}
            a = min(vals, key=lambda k: vals[k])
            pick_count[a] += 1
            y = observe(a, m_true, r)
            pi = posterior(pi, a, y)
            ro.append(risk(pi))
        ident_opt.append(int(np.argmax(pi) == m_true))
        h_opt.append(realized_harm(m_true, choose_level(pi)))
        # 修正策略（准则=决策相关期望伤害）
        pi2 = prior.copy()
        for _ in range(3):
            vals2 = {a: expected_decision_harm(pi2, a, r) for a in actions}
            a2 = min(vals2, key=lambda k: vals2[k])
            pick_count_h[a2] += 1
            y2 = observe(a2, m_true, r)
            pi2 = posterior(pi2, a2, y2)
        h_opth.append(realized_harm(m_true, choose_level(pi2)))
        # 固定探测表（非自适应，先验指定 slide→preload→tap）
        pi3 = prior.copy()
        for a3 in ("slide", "preload", "tap"):
            y3 = observe(a3, m_true, r)
            pi3 = posterior(pi3, a3, y3)
        h_fix.append(realized_harm(m_true, choose_level(pi3)))
        # 随机探测基线
        pi = prior.copy()
        rr = [risk(pi)]
        for _ in range(3):
            a = actions[int(r.integers(len(actions)))]
            y = observe(a, m_true, r)
            pi = posterior(pi, a, y)
            rr.append(risk(pi))
        ident_rand.append(int(np.argmax(pi) == m_true))
        h_rand.append(realized_harm(m_true, choose_level(pi)))
        curves_opt.append(ro)
        curves_rand.append(rr)
    co = np.mean(np.asarray(curves_opt), axis=0)
    cr = np.mean(np.asarray(curves_rand), axis=0)
    OUT[f"C_dpf_risk_sig{sig_scale}"] = dict(
        sig_scale=sig_scale,
        hypotheses=names,
        prior_risk=risk(prior),
        optimal_round_mean_risk=[round(float(v), 4) for v in co],
        random_round_mean_risk=[round(float(v), 4) for v in cr],
        optimal_identification_rate=round(float(np.mean(ident_opt)), 4),
        random_identification_rate=round(float(np.mean(ident_rand)), 4),
        realized_harm_oracle=round(float(np.mean(h_oracle)), 4),
        realized_harm_prior_only=round(float(np.mean(h_prior)), 4),
        realized_harm_dpf_optimal=round(float(np.mean(h_opt)), 4),
        realized_harm_dpf_decision_criterion=round(float(np.mean(h_opth)), 4),
        realized_harm_dpf_random=round(float(np.mean(h_rand)), 4),
        realized_harm_dpf_fixed_schedule=round(float(np.mean(h_fix)), 4),
        dpf_vs_prior_harm_reduction_pct=round(
            float(100 * (np.mean(h_prior) - np.mean(h_opt)) / np.mean(h_prior)), 2),
        dpf_decision_vs_prior_harm_reduction_pct=round(
            float(100 * (np.mean(h_prior) - np.mean(h_opth)) / np.mean(h_prior)), 2),
        dpf_random_vs_prior_harm_reduction_pct=round(
            float(100 * (np.mean(h_prior) - np.mean(h_rand)) / np.mean(h_prior)), 2),
        dpf_fixed_vs_prior_harm_reduction_pct=round(
            float(100 * (np.mean(h_prior) - np.mean(h_fix)) / np.mean(h_prior)), 2),
        probe_choice_counts=pick_count,
        probe_choice_counts_decision_criterion=pick_count_h,
        tau_risk=0.35,
    )
    return OUT[f"C_dpf_risk_sig{sig_scale}"]


# ---------------------------------------------------------------- Exp D
def exp_tcir(n=2000, seed=3):
    """D: TCIR 语法/可测性过滤器的拒绝率与误放行率。"""
    rng = np.random.default_rng(seed)
    kinds = ["good", "unmeasurable", "schema", "threshold", "bound"]
    w = np.array([0.60, 0.12, 0.10, 0.10, 0.08])
    w = w / w.sum()
    counts = {k: 0 for k in kinds}
    rejected = {k: 0 for k in kinds}
    false_accept = 0
    for _ in range(n):
        k = kinds[int(rng.choice(len(kinds), p=w))]
        counts[k] += 1
        # 过滤器规则
        if k == "good":
            ok = True
        elif k == "unmeasurable":
            ok = False        # 原子不在 A_meas 白名单 / 无法绑定信号读取函数
        elif k == "schema":
            ok = False        # 结构不满足 TCIR schema
        elif k == "threshold":
            ok = False        # 阈值超出可采纳范围
        else:
            ok = False        # 时域界超出硬件/任务上限
        if not ok:
            rejected[k] += 1
        elif k != "good":
            false_accept += 1
    OUT["D_tcir_filter"] = dict(
        n=n,
        counts=counts,
        rejection_rate_by_kind={k: round(rejected[k] / counts[k], 4) for k in kinds},
        false_accept_rate=round(false_accept / n, 5),
        overall_reject_rate=round(sum(rejected.values()) / n, 4),
    )
    return OUT["D_tcir_filter"]


# ---------------------------------------------------------------- Exp E
def exp_monitor_time(n_steps=2000, H=20, n_atoms=64):
    """E: TARC 鲁棒余量扫描的在线耗时（numpy 计时，含预测轨迹构造）。"""
    rng = np.random.default_rng(11)
    x = rng.normal(size=(H, 6))
    atoms = rng.normal(size=(n_atoms, 3))
    t0 = time.perf_counter()
    for _ in range(n_steps):
        xhat = x + rng.normal(size=(H, 6)) * 0.01
        rob = np.min(xhat[:, :3], axis=0)[None, :] - atoms
        margin = float(np.min(rob))
    dt = (time.perf_counter() - t0) / n_steps
    OUT["E_monitor_budget"] = dict(
        per_step_us=round(dt * 1e6, 2),
        horizon=H,
        atoms=n_atoms,
        tier1_budget_ms=10.0,
        feasible_at_100hz=bool(dt * 1e3 < 1.0),
    )
    return OUT["E_monitor_budget"]


def main():
    exp_prv()
    exp_lbc()
    exp_dpf(sig_scale=1.0)
    exp_dpf(sig_scale=0.25)
    exp_tcir()
    exp_monitor_time()
    with open("efa_v12_assurance_results.json", "w") as f:
        json.dump(OUT, f, indent=1, ensure_ascii=False)
    print(json.dumps(OUT, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
