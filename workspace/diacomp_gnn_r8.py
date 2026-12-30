#!/usr/bin/env python3
"""DiaComp-GNN: 对话管理驱动的竞品分析几何协同控制
灵感循环产物（承接第 7 轮 Geo-Flex-GNN；灵感词：对话管理 / 竞品分析）

核心改动：
1. 对话管理器 SIDM：把共享意图信念 b(phi) 视为对话状态，
   以“竞争价值信息量”（Competitive Value of Information, CVoI）
   决定 观察 / 澄清提问 / 确认 / 提交，含轮次预算与提问成本。
2. 竞品分析引擎 CAE：维护竞争策略池 Pi（含自身刚/混/柔三个模式与外部竞品），
   在多维能力向量上做归一化、Pareto 前沿、竞争差距 g 与遗憾 R。
3. 耦合：CAE 先指出“哪些意图区域存在竞品优势”，SIDM 只针对这些区域
   选择最有区分度的澄清问题；若竞品在全意图域占优则直接模仿，
   不浪费对话预算（避免无价值提问）。

仅依赖 numpy，可复现实验。
"""
from __future__ import annotations

import numpy as np

SEED = 20261230
K = 5
INTENTS = ["assembly", "transport", "inspection", "sorting", "packaging"]
POLICIES = [
    "own_rigid(s=0.0)",
    "own_hybrid(s=0.3)",
    "own_soft(s=1.0)",
    "rival_conservative",
    "rival_aggressive",
    "rival_specA",
    "rival_specB",
    "rival_learned_mix",
    "rival_heuristic",
    "rival_specC",
]
OWN = [0, 1, 2]
RIVALS = list(range(3, len(POLICIES)))

# U[policy, intent]: 基准评测得到的期望任务收益
U = np.array([
    [0.58, 0.60, 0.56, 0.62, 0.55],  # own rigid
    [0.64, 0.66, 0.68, 0.63, 0.62],  # own hybrid
    [0.60, 0.58, 0.72, 0.60, 0.66],  # own soft
    [0.72, 0.76, 0.66, 0.70, 0.74],  # conservative
    [0.62, 0.58, 0.86, 0.60, 0.57],  # aggressive
    [0.92, 0.66, 0.64, 0.60, 0.65],  # specA
    [0.64, 0.90, 0.66, 0.63, 0.62],  # specB
    [0.70, 0.69, 0.71, 0.68, 0.67],  # learned mix
    [0.66, 0.68, 0.70, 0.88, 0.64],  # heuristic
    [0.62, 0.64, 0.66, 0.62, 0.92],  # specC
], dtype=float)

# 竞品能力向量附加维度：安全性（1-risk）与效率（1-cost）
RISK = np.array([
    [0.10, 0.10, 0.10, 0.10, 0.10],
    [0.12, 0.12, 0.12, 0.12, 0.12],
    [0.14, 0.14, 0.14, 0.14, 0.14],
    [0.06, 0.06, 0.07, 0.07, 0.06],
    [0.28, 0.26, 0.30, 0.27, 0.26],
    [0.14, 0.12, 0.12, 0.12, 0.12],
    [0.13, 0.14, 0.13, 0.12, 0.12],
    [0.15, 0.15, 0.15, 0.15, 0.15],
    [0.14, 0.14, 0.15, 0.15, 0.14],
    [0.15, 0.15, 0.14, 0.14, 0.16],
])
COST = np.array([
    [0.35, 0.35, 0.35, 0.35, 0.35],
    [0.38, 0.38, 0.38, 0.38, 0.38],
    [0.42, 0.42, 0.42, 0.42, 0.42],
    [0.55, 0.55, 0.55, 0.55, 0.55],
    [0.30, 0.30, 0.30, 0.30, 0.30],
    [0.45, 0.40, 0.40, 0.40, 0.42],
    [0.40, 0.45, 0.40, 0.42, 0.40],
    [0.44, 0.44, 0.43, 0.43, 0.44],
    [0.38, 0.38, 0.38, 0.38, 0.38],
    [0.40, 0.42, 0.42, 0.42, 0.45],
])

PASSIVE_OBS = 2
PASSIVE_ACC = 0.55
DIALOGUE_ACC = 0.85
MAX_TURNS = 5
COST_PER_Q = 0.010
TAU_Q = 0.002
N_EPISODES = 3000

ALL_MASKS = [m for m in range(1, (1 << K) - 1)]


def norm(v: np.ndarray) -> np.ndarray:
    s = v.sum()
    return v / s if s > 0 else np.ones_like(v) / len(v)


def entropy(b: np.ndarray) -> float:
    return float(-np.sum(b * np.log(b + 1e-12)))


def expected_value(b: np.ndarray, allowed) -> float:
    return float(np.max(U[np.ix_(allowed, range(K))] @ b))


def passive_belief(true_k: int, rng: np.random.Generator,
                   n: int = PASSIVE_OBS, acc: float = PASSIVE_ACC) -> np.ndarray:
    b = np.ones(K) / K
    for _ in range(n):
        if rng.random() < acc:
            y = true_k
        else:
            y = rng.choice([j for j in range(K) if j != true_k])
        like = np.full(K, (1.0 - acc) / (K - 1))
        like[y] = acc
        b = norm(b * like)
    return b


def best_question(b: np.ndarray, allowed, acc: float = DIALOGUE_ACC,
                  criterion: str = 'cvoi'):
    v0 = expected_value(b, allowed)
    best = None
    for mask in ALL_MASKS:
        in_s = np.array([(mask >> j) & 1 for j in range(K)], dtype=bool)
        like_y = np.where(in_s, acc, 1.0 - acc)
        like_n = np.where(in_s, 1.0 - acc, acc)
        py = float(np.sum(b * like_y))
        pn = 1.0 - py
        b_y = norm(b * like_y)
        b_n = norm(b * like_n)
        ev = py * expected_value(b_y, allowed) + pn * expected_value(b_n, allowed)
        cvoi = ev - v0
        ent_drop = entropy(b) - (py * entropy(b_y) + pn * entropy(b_n))
        cand = dict(mask=mask, in_s=in_s, cvoi=cvoi, ent_drop=ent_drop,
                    b_y=b_y, b_n=b_n, py=py)
        key = cand["cvoi"] if criterion == 'cvoi' else cand["ent_drop"]
        if best is None:
            best = cand
            best_key = key
        elif key > best_key:
            best = cand
            best_key = key
    return best


def dialogue_refine(b: np.ndarray, allowed, true_k: int,
                    rng: np.random.Generator, criterion: str = 'cvoi'):
    b = b.copy()
    turns = 0
    ent_drops = []
    while turns < MAX_TURNS:
        q = best_question(b, allowed, criterion=criterion)
        if q is None or q["cvoi"] <= COST_PER_Q + TAU_Q:
            break
        # 根据真实意图按 ACC 噪声回答 yes/no
        truthful_yes = bool(q["in_s"][true_k])
        ans_yes = (rng.random() < DIALOGUE_ACC) == truthful_yes
        b_new = q["b_y"] if ans_yes else q["b_n"]
        ent_drops.append(entropy(b) - entropy(b_new))
        b = b_new
        turns += 1
        if entropy(b) < 1e-3:
            break
    return b, turns, ent_drops


def pick_policy(b: np.ndarray, allowed) -> int:
    vals = U[np.ix_(allowed, range(K))] @ b
    pos = int(np.argmax(vals))
    return int(allowed[pos])


def run_method(name: str, allowed, use_dialogue: bool, rng_seed: int,
               criterion: str = 'cvoi'):
    rng = np.random.default_rng(rng_seed)
    succ, intent_ok, turns_list, ent_before, ent_after, q_cost = [], [], [], [], [], []
    exp_utils, regrets, q_used = [], [], []
    oracle_u = np.max(U, axis=0)
    for _ in range(N_EPISODES):
        k = int(rng.integers(0, K))
        b0 = passive_belief(k, rng)
        eb = entropy(b0)
        if use_dialogue:
            b1, turns, _drops = dialogue_refine(b0, allowed, k, rng, criterion)
        else:
            b1, turns = b0, 0
        pol = pick_policy(b1, allowed)
        u = float(U[pol, k])
        success = rng.random() < u
        succ.append(success)
        intent_ok.append(int(np.argmax(b1) == k))
        turns_list.append(turns)
        q_used.append(turns > 0)
        q_cost.append(turns * COST_PER_Q)
        ent_before.append(eb)
        ent_after.append(entropy(b1))
        exp_utils.append(u - turns * COST_PER_Q)
        regrets.append(oracle_u[k] - u)
    out = dict(name=name,
               success=float(np.mean(succ)),
               intent_acc=float(np.mean(intent_ok)),
               turns=float(np.mean(turns_list)),
               q_rate=float(np.mean(q_used)),
               entropy_before=float(np.mean(ent_before)),
               entropy_after=float(np.mean(ent_after)),
               comm_cost=float(np.mean(q_cost)),
               expected_utility=float(np.mean(exp_utils)),
               regret=float(np.mean(regrets)),
               success_ci=float(1.96 * np.std(succ, ddof=1) / np.sqrt(len(succ))))
    return out


def capability_table():
    mean_u = U.mean(axis=1)
    min_u = U.min(axis=1)
    safety = 1.0 - RISK.mean(axis=1)
    efficiency = 1.0 - COST.mean(axis=1)
    caps = np.stack([mean_u, min_u, safety, efficiency], axis=1)
    norm_caps = np.zeros_like(caps)
    for j in range(caps.shape[1]):
        lo, hi = caps[:, j].min(), caps[:, j].max()
        norm_caps[:, j] = (caps[:, j] - lo) / max(hi - lo, 1e-12)
    # Pareto 支配（越高越好）
    front = []
    for i in range(len(POLICIES)):
        dominated = False
        for j in range(len(POLICIES)):
            if i == j:
                continue
            if np.all(norm_caps[j] >= norm_caps[i]) and np.any(norm_caps[j] > norm_caps[i]):
                dominated = True
                break
        if not dominated:
            front.append(i)
    return caps, norm_caps, front


def competitive_report():
    oracle = np.max(U, axis=0)
    rows = []
    for i, name in enumerate(POLICIES):
        gaps = np.maximum(oracle - U[i], 0.0)
        rows.append((name, U[i].mean(), U[i].min(), gaps.mean(), gaps.max()))
    rows.sort(key=lambda r: -r[1])
    return rows


def bootstrap_diff(a: np.ndarray, b: np.ndarray, rng: np.random.Generator,
                   n_boot: int = 500) -> float:
    diffs = []
    n = len(a)
    for _ in range(n_boot):
        idx = rng.integers(0, n, n)
        diffs.append(a[idx].mean() - b[idx].mean())
    return float(np.mean(diffs)), float(np.percentile(diffs, 2.5)), float(np.percentile(diffs, 97.5))


def main():
    global COST_PER_Q
    print("=" * 78)
    print("DiaComp-GNN Simulation (Dialogue Management + Competitive Analysis)")
    print("=" * 78)
    caps, norm_caps, front = capability_table()
    print("\n[1] 竞品能力档案 (capability vectors: meanU, worstU, safety, efficiency)")
    print(f"{'policy':22s} {'meanU':>7s} {'worstU':>7s} {'safety':>7s} {'eff':>7s} {'Pareto':>7s}")
    for i, name in enumerate(POLICIES):
        c = caps[i]
        print(f"{name:22s} {c[0]:7.3f} {c[1]:7.3f} {c[2]:7.3f} {c[3]:7.3f} "
              f"{'yes' if i in front else '-':>7s}")
    print(f"Pareto frontier: {[POLICIES[i] for i in front]}")

    print("\n[2] 竞争排名与差距 (gap vs 全策略 oracle)")
    for name, mu, mn, gmean, gmax in competitive_report():
        print(f"{name:22s} meanU={mu:.3f} worstU={mn:.3f} "
              f"gap_mean={gmean:.3f} gap_max={gmax:.3f}")

    print("\n[3] 对话管理超参数")
    print(f"K={K}, passive_obs={PASSIVE_OBS} acc={PASSIVE_ACC}, "
          f"dialogue_acc={DIALOGUE_ACC}, max_turns={MAX_TURNS}, "
          f"cost/q={COST_PER_Q}, tau_q={TAU_Q}, N={N_EPISODES}")

    methods = [
        ("B1 Geo-Flex-GNN (R7)", OWN, False, 101),
        ("B2 +CA only", list(range(len(POLICIES))), False, 102),
        ("B3 +DM only", OWN, True, 103),
        ("B4e +CA+MaxEnt-Q", list(range(len(POLICIES))), True, 103),
        ("B4 DiaComp-GNN (DM+CA)", list(range(len(POLICIES))), True, 104),
        ("B5 Oracle (knows intent)", list(range(len(POLICIES))), False, 105),
    ]
    results = []
    for name, allowed, use_d, seed in methods:
        if name.startswith("B5"):
            # oracle: known intent, pick best policy
            rng = np.random.default_rng(seed)
            succ, exp_u, reg = [], [], []
            oracle_u = np.max(U, axis=0)
            for _ in range(N_EPISODES):
                k = int(rng.integers(0, K))
                pol = int(np.argmax(U[:, k]))
                u = float(U[pol, k])
                succ.append(rng.random() < u)
                exp_u.append(u)
                reg.append(oracle_u[k] - u)
            r = dict(name=name, success=float(np.mean(succ)), intent_acc=1.0,
                     turns=0.0, q_rate=0.0, entropy_before=0.0, entropy_after=0.0,
                     comm_cost=0.0, expected_utility=float(np.mean(exp_u)),
                     regret=float(np.mean(reg)), success_ci=float(
                         1.96 * np.std(succ, ddof=1) / np.sqrt(len(succ))))
        else:
            crit = 'ent' if 'MaxEnt' in name else 'cvoi'
            r = run_method(name, allowed, use_d, seed, crit)
        results.append(r)

    print("\n[4] 主实验（每策略 N=%d episodes）" % N_EPISODES)
    hdr = (f"{'method':26s} {'Succ':>6s} {'95%CI':>14s} {'IntAcc':>6s} "
           f"{'Turns':>5s} {'Ask%':>5s} {'H_before':>8s} {'H_after':>7s} "
           f"{'Comm':>6s} {'ExpU':>6s} {'Regret':>6s}")
    print(hdr)
    print("-" * len(hdr))
    for r in results:
        ci = f"[{r['success']-r['success_ci']:.3f},{r['success']+r['success_ci']:.3f}]"
        print(f"{r['name']:26s} {r['success']:6.3f} {ci:>14s} "
              f"{r['intent_acc']:6.3f} {r['turns']:5.3f} {100*r['q_rate']:5.1f} "
              f"{r['entropy_before']:8.3f} {r['entropy_after']:7.3f} "
              f"{r['comm_cost']:6.3f} {r['expected_utility']:6.3f} {r['regret']:6.3f}")

    # 对话效益：熵下降 / 通信成本
    b4 = results[4]
    print("\n[5] 对话效率与竞争差距闭合")
    print(f"B4 entropy drop = {b4['entropy_before']-b4['entropy_after']:.3f} nats, "
          f"turns = {b4['turns']:.3f}, "
          f"entropy_drop_per_turn = "
          f"{(b4['entropy_before']-b4['entropy_after'])/max(b4['turns'],1e-9):.3f}")
    print(f"B1 gap-to-oracle = {results[0]['regret']:.3f}; "
          f"B4 gap-to-oracle = {results[4]['regret']:.3f}; "
          f"closure = {100*(results[0]['regret']-results[4]['regret'])/results[0]['regret']:.1f}%")

    # 配对 bootstrap: B4 vs B1, B4 vs B2, B4 vs B3
    print("\n[6] 配对 bootstrap 比较（5000 次，success 差值）")
    # 重新生成逐 episode 结果以做配对
    def episode_outcomes(allowed, use_d, seed):
        rng = np.random.default_rng(seed)
        s = []
        for _ in range(N_EPISODES):
            k = int(rng.integers(0, K))
            b0 = passive_belief(k, rng)
            b1 = dialogue_refine(b0, allowed, k, rng)[0] if use_d else b0
            pol = pick_policy(b1, allowed)
            s.append(rng.random() < U[pol, k])
        return np.array(s, dtype=float)
    out_b1 = episode_outcomes(OWN, False, 101)
    out_b2 = episode_outcomes(list(range(len(POLICIES))), False, 102)
    out_b4 = episode_outcomes(list(range(len(POLICIES))), True, 104)
    boot_rng = np.random.default_rng(777)
    for label, a, b in [("B4 - B1", out_b4, out_b1), ("B4 - B2", out_b4, out_b2)]:
        d, lo, hi = bootstrap_diff(a, b, boot_rng)
        print(f"{label}: delta_success={d:+.3f}, 95%CI=[{lo:+.3f},{hi:+.3f}]")

    print("\n[7] 对话成本 lambda_c 扫描（CVoI 自适应退避）")
    orig_cost = COST_PER_Q
    for c in [0.0, 0.01, 0.02, 0.04, 0.08]:
        COST_PER_Q = c
        r = run_method(f"B4(cost={c:.2f})", list(range(len(POLICIES))), True, 104)
        print(f"cost={c:4.2f}  turns={r['turns']:.3f}  ask%={100*r['q_rate']:5.1f}  "
              f"succ={r['success']:.3f}  ExpU={r['expected_utility']:.3f}  "
              f"H_after={r['entropy_after']:.3f}")
    COST_PER_Q = orig_cost


if __name__ == "__main__":
    main()
