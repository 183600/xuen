import numpy as np, json, os

rng = np.random.default_rng(int(os.environ.get("SEED", "20261227")))

T_MAX = 80.0
T_AMB = 25.0
T_EMERG = 4.0
NOISE_SD = 0.05
A_MAX = 4.0

# profile clusters: (alpha, tau, weight, tier)
CLUSTERS = [
    (1.50, 0.25, 0.45, 1),
    (2.20, 0.22, 0.30, 2),
    (3.20, 0.18, 0.15, 3),
    (4.20, 0.14, 0.10, 4),
]
N_USERS = 200
N_EPISODES = 20
H = 20

# prototype fidelity levels L0..L3
# relative systematic error of surrogate alpha, and cost proxy
PROTO_ERR = [0.15, 0.08, 0.03, 0.008]
PROTO_COST = [1.0, 3.0, 8.0, 20.0]

def make_users():
    users = []
    for ci, (ac, tc, w, tier) in enumerate(CLUSTERS):
        count = int(round(N_USERS * w))
        for _ in range(count):
            alpha = ac * rng.lognormal(0.0, 0.14)
            tau = tc * rng.lognormal(0.0, 0.10)
            users.append(dict(cluster=ci, alpha=alpha, tau=tau, tier=tier))
    return users

def demand_series():
    # Markov demand in [0,4]
    d = rng.uniform(0, 4)
    out = []
    for _ in range(H):
        if rng.random() < 0.55:
            d = rng.uniform(0, 4)
        out.append(float(np.clip(d, 0, A_MAX)))
    return out

def rollout(user, alpha_hat, tau_hat, margin, proto_bias=0.0, emergency=True, episodes=N_EPISODES):
    alpha_true = user["alpha"]
    tau_true = user["tau"]
    viol = 0
    steps = 0
    utils = []
    teacher_utils = []
    max_T = -1e9
    for _ in range(episodes):
        T = T_AMB + 20.0
        ds = demand_series()
        for d in ds:
            steps += 1
            T_prev = T
            # emergency safe hold
            if emergency and T_prev > T_MAX - T_EMERG:
                a = 0.0
            else:
                # use surrogate alpha: multiplicative bias plus estimation
                ah = max(0.2, (alpha_hat + proto_bias * alpha_hat))
                th = max(0.02, tau_hat)
                # allowed next temp = T_MAX - margin
                a_safe = (T_MAX - margin - T_prev + th * (T_prev - T_AMB)) / ah
                a = float(np.clip(min(d, max(0.0, a_safe)), 0.0, A_MAX))
            # true dynamics
            T = T_prev + alpha_true * a - tau_true * (T_prev - T_AMB) + rng.normal(0, NOISE_SD)
            T = max(T, T_AMB - 5.0)
            max_T = max(max_T, T)
            viol += int(T > T_MAX)
            utils.append(1.0 - abs(a - d) / A_MAX)
            # teacher: knows true params, enforces T_next <= T_MAX
            a_teach = min(d, max(0.0, (T_MAX - T_prev + tau_true * (T_prev - T_AMB)) / alpha_true))
            a_teach = float(np.clip(a_teach, 0, A_MAX))
            teacher_utils.append(1.0 - abs(a_teach - d) / A_MAX)
    return dict(violation_rate=viol / steps, utility=float(np.mean(utils)),
                teacher_utility=float(np.mean(teacher_utils))), max_T

def calibrate_alpha(user, n, prior_mean, prior_sd, proto_err, obs_sd=0.35):
    # Gaussian posterior on alpha from n noisy observations at moderate actions
    # surrogate bias added deterministically (seeded per user+level via user hash-ish)
    prec = 1.0 / (prior_sd ** 2)
    mu_num = prior_mean / (prior_sd ** 2)
    for _ in range(n):
        a = rng.uniform(1.0, 3.0)
        y = user["alpha"] * a + rng.normal(0, obs_sd)
        prec += (a * a) / (obs_sd ** 2)
        mu_num += (a * y) / (obs_sd ** 2)
    mu = mu_num / prec
    sd = np.sqrt(1.0 / prec)
    bias = rng.normal(0, proto_err)
    return mu, sd, bias

users = make_users()
# global means (for DDR baseline and global profile)
alpha_global = np.mean([u["alpha"] for u in users])
tau_global = np.mean([u["tau"] for u in users])

# DDR baseline: global parameters, fixed L2 prototype, margin=1.0, no personalization
def eval_ddr(users):
    vrs, utils, tutils, gaps = [], [], [], []
    for u in users:
        # surrogate bias for L2
        bias = rng.normal(0, PROTO_ERR[2])
        m, _ = rollout(u, alpha_global, tau_global, margin=1.0, proto_bias=bias)
        vrs.append(m["violation_rate"])
        utils.append(m["utility"])
        tutils.append(m["teacher_utility"])
        gaps.append(max(0.0, m["teacher_utility"] - m["utility"]))
    return dict(violation_rate=float(np.mean(vrs)), utility=float(np.mean(utils)),
                teacher_utility=float(np.mean(tutils)), mean_utility_gap=float(np.mean(gaps)),
                worst_utility_gap=float(np.max(gaps)))

# PDRP: profile prior + few-shot calibration + adaptive fidelity + risk margin
def select_level(tier):
    # smallest level meeting risk-tier certificate; high-risk needs higher fidelity
    return {1: 0, 2: 1, 3: 2, 4: 3}[tier]

def eval_pdrp(users, n_shot=8, adaptive=True, profile=True, margin_base=1.0):
    vrs, utils, tutils, gaps, costs, by_tier = [], [], [], [], [], {}
    for i, u in enumerate(users):
        tier = u["tier"]
        level = select_level(tier) if adaptive else 2
        cost = PROTO_COST[level]
        costs.append(cost)
        if profile:
            ac, tc = CLUSTERS[u["cluster"]][0], CLUSTERS[u["cluster"]][1]
            # prior from cluster profile, prior sd reflects within-cluster dispersion
            prior_mean, prior_sd = ac, 0.28
        else:
            prior_mean, prior_sd = alpha_global, 0.9
            tc = tau_global
        mu, sd, bias = calibrate_alpha(u, n_shot, prior_mean, prior_sd, PROTO_ERR[level])
        # profile-conditioned safety margin: risk tier tightens; uncertainty tightens
        margin = margin_base + 0.4 * (tier - 1) if profile else margin_base
        m, _ = rollout(u, mu, tc, margin=margin, proto_bias=bias)
        vrs.append(m["violation_rate"]); utils.append(m["utility"]); tutils.append(m["teacher_utility"])
        gaps.append(max(0.0, m["teacher_utility"] - m["utility"]))
        by_tier.setdefault(tier, []).append((m["violation_rate"], m["utility"], m["teacher_utility"]))
    tiers = {}
    for t, arr in sorted(by_tier.items()):
        tiers[t] = dict(violation_rate=float(np.mean([x[0] for x in arr])),
                        utility=float(np.mean([x[1] for x in arr])),
                        teacher_utility=float(np.mean([x[2] for x in arr])))
    return dict(violation_rate=float(np.mean(vrs)), utility=float(np.mean(utils)),
                teacher_utility=float(np.mean(tutils)), mean_utility_gap=float(np.mean(gaps)),
                worst_utility_gap=float(np.max(gaps)), mean_proto_cost=float(np.mean(costs)),
                by_tier=tiers)

res = {}
res["ddr"] = eval_ddr(users)
res["pdrp"] = eval_pdrp(users, n_shot=8)
res["pdrp_no_profile"] = eval_pdrp(users, n_shot=8, profile=False)
res["pdrp_no_adaptive_proto"] = eval_pdrp(users, n_shot=8, adaptive=False)
# few-shot sweep
sweep = {}
for n in [0, 2, 5, 10, 20, 40]:
    sweep[str(n)] = eval_pdrp(users, n_shot=n)
res["fewshot_sweep"] = sweep
# fidelity ladder frontier (all users at each level, with PDRP pipeline)
frontier = {}
for lvl in range(4):
    vrs, utils, gaps = [], [], []
    for u in users:
        ac, tc = CLUSTERS[u["cluster"]][0], CLUSTERS[u["cluster"]][1]
        mu, sd, bias = calibrate_alpha(u, 8, ac, 0.28, PROTO_ERR[lvl])
        margin = 1.0 + 0.4 * (u["tier"] - 1)
        m, _ = rollout(u, mu, tc, margin=margin, proto_bias=bias)
        vrs.append(m["violation_rate"]); utils.append(m["utility"]); gaps.append(max(0, m["teacher_utility"]-m["utility"]))
    frontier[f"L{lvl}"] = dict(proto_cost=PROTO_COST[lvl], violation_rate=float(np.mean(vrs)),
                               utility=float(np.mean(utils)), worst_gap=float(np.max(gaps)))
res["fidelity_frontier"] = frontier
print(json.dumps(res, ensure_ascii=False, indent=2))
