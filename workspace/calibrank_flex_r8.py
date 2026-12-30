#!/usr/bin/env python3
"""CaliRank-Flex (Round 8): 传感器标定感知 + 排行榜后验的 Geo-Flex-GNN 扩展.

部件:
1. OnlineCalibrator      : 在线高斯/Laplace 标定后验 (b_hat, Sigma)
2. RobustGeometryGraph   : 将标定协方差传播为碰撞风险与稳健通道宽度
3. LeaderboardPosterior  : 带标定可靠度权重的 Plackett-Luce 排行榜后验 (LCB)
4. CaliRankSelector      : 标定门控迁移 + 风险感知的策略选择
5. baselines             : Geo-Flex-GNN / Calib-only / Leaderboard-only / Oracle
"""
import numpy as np

SEED = 20261230
R_USERS = 12
T_TASKS = 8
N_POLICIES = 6
K_SEEDS = 16

POLICIES = [
    # name, clearance a_p, base skill q_p
    ("rigid-safe", 0.200, 0.70),
    ("balanced",   0.145, 0.82),
    ("transfer",   0.115, 0.88),
    ("soft-mix",   0.095, 0.95),
    ("aggressive", 0.070, 0.97),
    ("innovation", 0.050, 0.85),
]
P_CLEAR = np.array([p[1] for p in POLICIES])
P_SKILL = np.array([p[2] for p in POLICIES])

SIGMA_PRIOR = 0.25       # 标定先验标准差 (m)
SIGMA_OBS = 0.075        # 单次标定观测噪声 (m)
SIGMA_BIAS = 0.15        # 真实外参偏差标准差 (m)
Z_BETA = 1.64            # 稳健下界分位数 (95%)
TAU_PASS = 0.045
TAU_COLL = 0.035
LAMBDA_RISK = 6.0
KAPPA_LCB = 1.0
GAMMA_CAL_W = 2.0
PL_PRIOR = 1.0
PL_LR = 0.25
PL_ITERS = 80


def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-np.clip(x, -30, 30)))


def softmax(z):
    z = z - np.max(z)
    e = np.exp(z)
    return e / e.sum()


class OnlineCalibrator:
    def __init__(self, dim=2):
        self.mu = np.zeros(dim)
        self.Sigma = np.eye(dim) * (SIGMA_PRIOR ** 2)

    def update(self, y):
        S = self.Sigma + np.eye(2) * (SIGMA_OBS ** 2)
        K = self.Sigma @ np.linalg.inv(S)
        self.mu = self.mu + K @ (y - self.mu)
        self.Sigma = (np.eye(2) - K) @ self.Sigma

    def reliability(self):
        return 1.0 / (1.0 + GAMMA_CAL_W * np.trace(self.Sigma) / (2 * SIGMA_PRIOR ** 2))


def build_leaderboard(rng, users, tasks, scenario="mixed"):
    """生成多个 benchmark 机器人/任务上的策略排行榜 (Plackett-Luce 数据)."""
    rankings = []
    for u in users:
        w = u["calib"].reliability()
        for t in tasks:
            n = np.array([nvec for nvec in [t["n"]]])[0]
            succ = []
            for p in range(N_POLICIES):
                gap = t["m"] - P_CLEAR[p] - n @ (u["b_true"] - u["calib"].mu)
                prob = P_SKILL[p] * sigmoid(gap / TAU_PASS)
                # benchmark 评估噪声: 15 次试验的經驗成功率
                k = rng.binomial(15, np.clip(prob, 0.01, 0.99))
                succ.append(k / 15.0 + rng.normal(0, 0.01))
            order = list(np.argsort(-np.array(succ)))
            rankings.append((order, w))
    return rankings


def pl_posterior(rankings, use_weights=True, kappa=KAPPA_LCB):
    """Plackett-Luce MAP + Laplace 后验; 返回 (theta, LCB, cov)."""
    m = N_POLICIES
    theta = np.zeros(m)
    for _ in range(PL_ITERS):
        grad = -theta / (PL_PRIOR ** 2)
        H = np.eye(m) / (PL_PRIOR ** 2)
        for order, w in rankings:
            ww = w if use_weights else 1.0
            # 稳定计算 PL 概率与梯度
            for k in range(m - 1):
                tail = np.array(order[k:], dtype=int)
                z = theta[tail]
                p = softmax(z)
                g = np.zeros(m)
                g[tail] = -p
                g[order[k]] += 1.0
                grad += ww * g
                H[tail[:, None], tail[None, :]] += ww * (np.diag(p) - np.outer(p, p))
        theta = theta + PL_LR * grad
    H += np.eye(m) * 1e-6
    cov = np.linalg.inv(H)
    lcb = theta - kappa * np.sqrt(np.diag(cov))
    return theta, lcb, cov


def robust_risk(calib, tasks, robust=True):
    """在当前标定后验下估计每个策略的期望碰撞风险."""
    risks = np.zeros(N_POLICIES)
    for p in range(N_POLICIES):
        for t in tasks:
            n = t["n"]
            unc = Z_BETA * np.sqrt(max(n @ calib.Sigma @ n, 1e-12)) if robust else 0.0
            gap = t["m"] - P_CLEAR[p] - unc
            risks[p] += sigmoid(-gap / TAU_COLL)
    return risks / max(len(tasks), 1)


def deploy(rng, users, tasks, policy_id, robust=True):
    """在真实机器人上部署策略, 返回成功率和碰撞率."""
    succ, coll = [], []
    for u in users:
        for t in tasks:
            n = t["n"]
            unc = Z_BETA * np.sqrt(max(n @ u["calib"].Sigma @ n, 1e-12)) if robust else 0.0
            gap = t["m"] - P_CLEAR[policy_id] - unc - n @ (u["b_true"] - u["calib"].mu)
            succ.append(P_SKILL[policy_id] * sigmoid(gap / TAU_PASS))
            coll.append(sigmoid(-gap / TAU_COLL))
    return float(np.mean(succ)), float(np.mean(coll))


def choose_policy(mode, calib, tasks, theta, lcb):
    if mode == "B2_calib_safe":
        # 只有标定, 没有排行榜: 选择稳健最安全策略 (最小碰撞风险)
        risks = robust_risk(calib, tasks, robust=True)
        return int(np.argmin(risks))
    if mode in ("B1_geo_flex", "B3_leaderboard_only"):
        # 排行榜-only / 基线: 直接取排行榜均值最高者
        return int(np.argmax(theta))
    if mode == "B4_calirank_flex":
        risks = robust_risk(calib, tasks, robust=True)
        score = lcb - LAMBDA_RISK * risks
        return int(np.argmax(score))
    if mode == "B5_oracle":
        return int(np.argmax(P_SKILL * sigmoid((np.mean([t["m"] for t in tasks]) - P_CLEAR) / TAU_PASS)))
    raise ValueError(mode)


def evaluate_seed(seed):
    rng = np.random.default_rng(seed)
    # 任务: 窄通道与普通通道混合
    tasks = []
    for t in range(T_TASKS):
        theta_n = rng.uniform(0, 2 * np.pi)
        n = np.array([np.cos(theta_n), np.sin(theta_n)])
        if t < 3:
            m = rng.uniform(0.09, 0.16)   # 窄通道
        else:
            m = rng.uniform(0.20, 0.36)   # 普通通道
        tasks.append({"m": m, "n": n})

    users = []
    for r in range(R_USERS):
        b_true = rng.normal(0, SIGMA_BIAS, 2)
        calib = OnlineCalibrator()
        n_cal = rng.integers(4, 10)
        for _ in range(n_cal):
            y = b_true + rng.normal(0, SIGMA_OBS, 2)
            calib.update(y)
        users.append({"b_true": b_true, "calib": calib})

    rankings = build_leaderboard(rng, users, tasks)

    # B1/B3: 未标定, 无权重排行榜
    unc_calib = OnlineCalibrator()  # 只有先验, 不做标定观测
    theta_raw, lcb_raw, _ = pl_posterior(rankings, use_weights=False)
    # B4: 标定加权排行榜
    theta_w, lcb_w, _ = pl_posterior(rankings, use_weights=True)

    calib_current = OnlineCalibrator()
    for y in [u["b_true"] + rng.normal(0, SIGMA_OBS, 2) for u in users[:2]]:
        calib_current.update(y)
    # 为了公平, B4 使用与用户同分布的在线标定后验 (汇总所有用户观测)
    calib_pool = OnlineCalibrator()
    for u in users:
        # 重建该用户后验的等效观测 (近似为 mu 的加权平均)
        pass
    # 直接取平均后验协方差 / 均值
    mean_mu = np.mean([u["calib"].mu for u in users], axis=0)
    mean_Sigma = np.mean([u["calib"].Sigma for u in users], axis=0)
    calib_pool.mu = mean_mu
    calib_pool.Sigma = mean_Sigma

    modes = ["B1_geo_flex", "B2_calib_safe", "B3_leaderboard_only",
             "B4_calirank_flex", "B5_oracle"]
    out = {}
    for mode in modes:
        if mode == "B1_geo_flex":
            pid = choose_policy(mode, unc_calib, tasks, theta_raw, lcb_raw)
            robust = False
            calib_step = 0
        elif mode == "B2_calib_safe":
            pid = choose_policy(mode, calib_pool, tasks, theta_raw, lcb_raw)
            robust = True
            calib_step = 1
        elif mode == "B3_leaderboard_only":
            pid = choose_policy(mode, unc_calib, tasks, theta_raw, lcb_raw)
            robust = False
            calib_step = 0
        elif mode == "B4_calirank_flex":
            pid = choose_policy(mode, calib_pool, tasks, theta_w, lcb_w)
            robust = True
            calib_step = 1
        else:
            pid = choose_policy(mode, calib_pool, tasks, theta_w, lcb_w)
            robust = True
            calib_step = 1
        s, c = deploy(rng, users, tasks, pid, robust=robust)
        out[mode] = (s, c, pid)
    # 校准误差
    calib_err = float(np.mean([np.linalg.norm(u["calib"].mu - u["b_true"]) for u in users]))
    trace_cal = float(np.mean([np.trace(u["calib"].Sigma) for u in users]))
    return out, calib_err, trace_cal, rankings, theta_w, lcb_w


def main():
    accum = {m: [[], []] for m in ["B1_geo_flex", "B2_calib_safe",
                                   "B3_leaderboard_only", "B4_calirank_flex", "B5_oracle"]}
    pids = {m: [] for m in accum}
    errs, traces = [], []
    for k in range(K_SEEDS):
        out, ce, tc, _, _, _ = evaluate_seed(SEED + k)
        errs.append(ce); traces.append(tc)
        for m, (s, c, pid) in out.items():
            accum[m][0].append(s); accum[m][1].append(c); pids[m].append(pid)

    print("=" * 72)
    print("CaliRank-Flex (Round 8) Simulation")
    print("=" * 72)
    print(f"seeds={K_SEEDS}, robots={R_USERS}, tasks={T_TASKS}, policies={N_POLICIES}")
    print(f"mean calibration error={np.mean(errs):.4f} m, mean trace(Sigma)={np.mean(traces):.4f}")
    print("-" * 72)
    print(f"{'Condition':<24}{'Success':>10}{'Collision':>12}{'Pick(policy)':>18}")
    print("-" * 72)
    for m in accum:
        s = np.mean(accum[m][0]); sd = np.std(accum[m][0])
        c = np.mean(accum[m][1]); csd = np.std(accum[m][1])
        top = np.bincount(pids[m], minlength=N_POLICIES).argmax()
        print(f"{m:<24}{s:>8.3f}±{sd:.3f}{c:>10.3f}±{csd:.3f}   {POLICIES[top][0]}")
    print("-" * 72)

    # 标定步数消融
    print("\n[消融: 标定观测次数对 B4 的影响]")
    for n_cal in [0, 2, 4, 8, 16]:
        succs, colls = [], []
        rng = np.random.default_rng(SEED + 99)
        for k in range(8):
            tasks = []
            for t in range(T_TASKS):
                th = rng.uniform(0, 2 * np.pi)
                n = np.array([np.cos(th), np.sin(th)])
                m = rng.uniform(0.09, 0.16) if t < 3 else rng.uniform(0.20, 0.36)
                tasks.append({"m": m, "n": n})
            users = []
            for r in range(R_USERS):
                b = rng.normal(0, SIGMA_BIAS, 2)
                cal = OnlineCalibrator()
                for _ in range(n_cal):
                    cal.update(b + rng.normal(0, SIGMA_OBS, 2))
                users.append({"b_true": b, "calib": cal})
            rankings = build_leaderboard(rng, users, tasks)
            tw, lw, _ = pl_posterior(rankings, use_weights=True)
            pool = OnlineCalibrator()
            pool.mu = np.mean([u["calib"].mu for u in users], axis=0)
            pool.Sigma = np.mean([u["calib"].Sigma for u in users], axis=0)
            pid = choose_policy("B4_calirank_flex", pool, tasks, tw, lw)
            s, c = deploy(rng, users, tasks, pid, robust=True)
            succs.append(s); colls.append(c)
        print(f"  n_cal={n_cal:>2}: Success={np.mean(succs):.3f}, Collision={np.mean(colls):.3f}")

    # 排名稳定性诊断
    rng = np.random.default_rng(SEED + 7)
    theta_all = []
    for k in range(12):
        _, _, _, rankings, tw, lw = evaluate_seed(SEED + 100 + k)
        theta_all.append(softmax(tw))
    theta_all = np.array(theta_all)
    top_prob = np.mean(np.argmax(theta_all, axis=1)[:, None] == np.arange(N_POLICIES)[None, :], axis=0)
    print("\n[排行榜后验 top-1 概率]")
    for p, name in enumerate(POLICIES):
        print(f"  {name:<12}: {top_prob[p]:.2f}  (theta_mean={np.mean(theta_all[:,p]):.3f})")


if __name__ == "__main__":
    main()
