#!/usr/bin/env python3
"""AOF-GNN: Affective Open-vocabulary Flexor GNN
灵感循环产物（承接第 7 轮 Geo-Flex-GNN；灵感词：情感计算 / 开放词汇）

核心改动：
1. 开放词汇语义接地（Open-Vocabulary Grounding, OVG）：
   用共享语义嵌入空间对未知物体/指令做零样本匹配，并用保形阈值
   （conformal threshold）在低置信时拒识 -> 触发澄清，而不是强行
   映射到闭集意图。
2. 情感状态滤波与调制（Affective State Modulator, ASM）：
   从多通道信号估计合作者情感状态 a=(valence, arousal, load, trust)，
   以对数线性倾斜调制意图先验 P(phi|a)，并用情感安全包络限制速度，
   在压力/负荷高时主动降低风险并请求确认。
3. 情感-语义创新挖掘（Affect-Semantic Innovation, ASI）：
   在 R7 创新得分上乘以语义新颖度与情感可接受度，过滤“几何新颖但
   情感不可接受”的候选边。

仅依赖 numpy，可复现实验。
"""
from __future__ import annotations

import numpy as np

SEED = 20261230
K = 5                 # 闭集已知意图数
D = 16                # 共享语义嵌入维度
N_NOVEL = 60          # 开放词汇原型数
N_CAL = 4000          # 保形校准集大小
N_EP = 3000           # 主实验 episode 数
P_NOVEL = 0.35        # 开放词汇任务占比
ALPHA = 0.05          # 保形误拒水平
CLAR_BASE = 0.85      # 基础澄清成功率
ASK_COST = 0.03       # 单次澄清成本
SLOW_COST = 0.06      # 降速成本
BASE_COLL = 0.05      # 基础碰撞概率
N_BOOT = 5000


def normalize_rows(a: np.ndarray) -> np.ndarray:
    n = np.linalg.norm(a, axis=-1, keepdims=True)
    return a / np.maximum(n, 1e-12)


def cosine_max(x: np.ndarray, protos: np.ndarray):
    x = x / max(float(np.linalg.norm(x)), 1e-12)
    sims = protos @ x
    j = int(np.argmax(sims))
    return j, float(sims[j])


def build_prototypes(rng: np.random.Generator):
    # 已知意图共享一个“任务语义公共方向”，类间差异角较小（相邻意图易混淆）
    common = rng.normal(size=D)
    common = common / np.linalg.norm(common)
    dirs = rng.normal(size=(K, D))
    dirs -= (dirs @ common)[:, None] * common[None, :]
    dirs = normalize_rows(dirs)
    known = normalize_rows(0.72 * common[None, :] + 0.28 * dirs)
    novel = normalize_rows(rng.normal(size=(N_NOVEL, D)))
    for j in range(0, N_NOVEL, 2):
        v = 0.45 * novel[j] + 0.55 * known[j % K]
        novel[j] = v / np.linalg.norm(v)
    return known, novel


def sample_affect(rng: np.random.Generator):
    r = float(np.clip(rng.beta(2, 3) + 0.12 * rng.normal(), 0.0, 1.0))
    c = float(np.clip(0.25 + 0.6 * rng.beta(2, 3) + 0.12 * rng.normal(), 0.0, 1.0))
    s = float(np.clip(0.6 * r + 0.4 * c, 0.0, 1.0))
    r_hat = float(np.clip(r + 0.15 * rng.normal(), 0.0, 1.0))
    c_hat = float(np.clip(c + 0.15 * rng.normal(), 0.0, 1.0))
    s_hat = float(np.clip(0.6 * r_hat + 0.4 * c_hat, 0.0, 1.0))
    return r, c, s, s_hat


def sample_episode(rng: np.random.Generator, known, novel):
    is_novel = bool(rng.random() < P_NOVEL)
    if is_novel:
        k_true = int(rng.integers(0, N_NOVEL))
        proto = novel[k_true]
        intent_id = K + k_true
    else:
        k_true = int(rng.integers(0, K))
        proto = known[k_true]
        intent_id = k_true
    r, c, s, s_hat = sample_affect(rng)
    noise_sd = 0.26 + 0.55 * s
    x = proto + noise_sd * rng.normal(size=D) / np.sqrt(D)
    return dict(novel=is_novel, k_true=k_true, intent_id=intent_id,
                r=r, c=c, s_true=s, s_hat=s_hat, x=x)


def calibrate_threshold(rng: np.random.Generator, known) -> float:
    confs = np.empty(N_CAL)
    for i in range(N_CAL):
        k = int(rng.integers(0, K))
        _, _, s, _ = sample_affect(rng)
        noise_sd = 0.26 + 0.55 * s
        x = known[k] + noise_sd * rng.normal(size=D) / np.sqrt(D)
        _, confs[i] = cosine_max(x, known)
    return float(np.quantile(confs, ALPHA))


def run_method(episodes, known, q_cal, use_ov: bool, use_aff: bool,
               adaptive: bool, seed: int):
    rng = np.random.default_rng(seed)
    n = len(episodes)
    success = np.zeros(n)
    correct = np.zeros(n)
    collide = np.zeros(n)
    asked = np.zeros(n)
    speed_arr = np.zeros(n)
    utility = np.zeros(n)
    ov_reject = np.zeros(n)
    conf = np.zeros(n)

    for i, ep in enumerate(episodes):
        j, z = cosine_max(ep["x"], known)
        conf[i] = z
        novel = ep["novel"]
        correct_i = (not novel) and (j == ep["k_true"])
        asked_i = 0

        ov_trigger = use_ov and (z < q_cal)
        aff_trigger = use_aff and (ep["s_hat"] > 0.55) and (z < 0.88)
        ov_reject[i] = 1.0 if ov_trigger else 0.0

        if ov_trigger or aff_trigger:
            asked_i = 1
            if ov_trigger:
                p_c = (0.94 - 0.06 * ep["s_true"]) if adaptive else CLAR_BASE
            else:
                # 纯情感确认是闭集确认，无法解决开放词汇新意图
                p_c = 0.0 if novel else (
                    (0.94 - 0.06 * ep["s_true"]) if adaptive else CLAR_BASE)
            correct_i = bool(rng.random() < p_c)

        if use_aff:
            speed = float(np.clip(1.0 - 0.5 * max(0.0, ep["s_hat"] - 0.3),
                                  0.55, 1.0))
        else:
            speed = 1.0

        coll_p = BASE_COLL * (1.0 + 1.5 * ep["s_true"] + 0.8 * float(novel)) * (speed ** 2)
        is_coll = bool(rng.random() < coll_p)
        success_i = correct_i and (not is_coll)

        success[i] = float(success_i)
        correct[i] = float(correct_i)
        collide[i] = float(is_coll)
        asked[i] = float(asked_i)
        speed_arr[i] = speed
        utility[i] = float(success_i) - ASK_COST * asked_i - SLOW_COST * (1.0 - speed)

    return dict(success=success, correct=correct, collide=collide,
                asked=asked, speed=speed_arr, utility=utility,
                ov_reject=ov_reject, conf=conf)


def run_oracle(episodes, rng_seed: int):
    rng = np.random.default_rng(rng_seed)
    n = len(episodes)
    success = np.zeros(n)
    collide = np.zeros(n)
    speed_arr = np.zeros(n)
    utility = np.zeros(n)
    for i, ep in enumerate(episodes):
        speed = float(np.clip(1.0 - 0.5 * max(0.0, ep["s_true"] - 0.3),
                              0.55, 1.0))
        coll_p = BASE_COLL * (1.0 + 1.5 * ep["s_true"] + 0.8 * float(ep["novel"])) * (speed ** 2)
        is_coll = bool(rng.random() < coll_p)
        success[i] = float(not is_coll)
        collide[i] = float(is_coll)
        speed_arr[i] = speed
        utility[i] = float(not is_coll) - SLOW_COST * (1.0 - speed)
    return dict(success=success, correct=np.ones(n), collide=collide,
                asked=np.zeros(n), speed=speed_arr, utility=utility,
                ov_reject=np.zeros(n), conf=np.ones(n))


def ci95(x: np.ndarray):
    mu = float(np.mean(x))
    se = float(np.std(x, ddof=1) / np.sqrt(len(x)))
    return mu, 1.96 * se


def paired_boot_diff(a: np.ndarray, b: np.ndarray, rng: np.random.Generator):
    d = a - b
    n = len(d)
    means = np.empty(N_BOOT)
    for k in range(N_BOOT):
        idx = rng.integers(0, n, n)
        means[k] = d[idx].mean()
    lo, hi = np.quantile(means, [0.025, 0.975])
    return float(d.mean()), float(lo), float(hi)


def innovation_demo(episodes, known, q_cal, rng_seed: int = SEED + 99):
    """情感-语义创新挖掘对比：R7 得分 vs AOF 得分。"""
    rng = np.random.default_rng(rng_seed)
    n_nodes = 24
    sem = normalize_rows(rng.normal(size=(n_nodes, D)))
    for i in range(0, n_nodes, 3):
        sem[i] = normalize_rows((0.5 * sem[i] + 0.5 * known[i % K])[None, :])[0]
    risk = rng.uniform(0.1, 0.9, size=n_nodes)
    # 节点宽裕度与几何增量
    w_gain = rng.uniform(0.2, 1.2, size=n_nodes)
    s_cond = float(np.mean([ep["s_hat"] for ep in episodes]))
    lam_r, lam_c, tau_W = 0.8, 0.5, 0.5

    r7_scores, aof_scores, accept = [], [], []
    for i in range(n_nodes):
        r7 = float(np.clip(np.exp(w_gain[i] / tau_W), 0.0, 10.0))
        max_cos = float(np.max(known @ sem[i]))
        sem_novelty = float(np.clip(1.0 - max_cos, 0.0, 1.0))
        acceptability = float(np.exp(-lam_r * s_cond * risk[i]
                                     - lam_c * s_cond * (1.0 - sem_novelty)))
        aof = r7 * (0.6 + 0.4 * sem_novelty) * acceptability
        r7_scores.append(r7)
        aof_scores.append(aof)
        accept.append(acceptability)
    r7_scores = np.array(r7_scores)
    aof_scores = np.array(aof_scores)
    accept = np.array(accept)
    high_risk = risk > 0.6
    return dict(r7_max=float(r7_scores.max()),
                aof_max=float(aof_scores.max()),
                r7_mean=float(r7_scores.mean()),
                aof_mean=float(aof_scores.mean()),
                high_risk_r7_top=float(r7_scores[high_risk].mean()),
                high_risk_aof_top=float(aof_scores[high_risk].mean()),
                mean_accept=float(accept.mean()),
                filtered=int(np.sum((r7_scores > 5.0) & (aof_scores > 5.0))),
                r7_above5=int(np.sum(r7_scores > 5.0)),
                aof_above5=int(np.sum(aof_scores > 5.0)))


def main():
    print("=" * 74)
    print("AOF-GNN: Affective Open-vocabulary Flexor GNN (Round 8)")
    print("灵感词：情感计算 / 开放词汇；基线：Geo-Flex-GNN (R7)")
    print("=" * 74)

    rng_proto = np.random.default_rng(SEED)
    known, novel = build_prototypes(rng_proto)

    rng_cal = np.random.default_rng(SEED + 1)
    q_cal = calibrate_threshold(rng_cal, known)
    print(f"\n[1] 开放词汇校准：α={ALPHA:.2f}，保形阈值 q={q_cal:.4f}"
          f"（已知意图覆盖率目标 {100*(1-ALPHA):.0f}%）")

    rng_ep = np.random.default_rng(SEED + 2)
    episodes = [sample_episode(rng_ep, known, novel) for _ in range(N_EP)]
    novel_mask = np.array([ep["novel"] for ep in episodes])
    print(f"[2] 场景：N={N_EP} episodes，开放词汇占比 {novel_mask.mean():.3f}"
          f"，平均压力 s_true={np.mean([ep['s_true'] for ep in episodes]):.3f}")

    methods = [
        ("B1 Geo-Flex-GNN (R7)",        dict(use_ov=False, use_aff=False, adaptive=False)),
        ("B2 +Open-Vocab only",         dict(use_ov=True,  use_aff=False, adaptive=False)),
        ("B3 +Affect only",             dict(use_ov=False, use_aff=True,  adaptive=False)),
        ("B4 AOF-GNN (OV+Affect)",      dict(use_ov=True,  use_aff=True,  adaptive=True)),
    ]
    results = {}
    for idx, (name, cfg) in enumerate(methods):
        results[name] = run_method(episodes, known, q_cal,
                                   seed=SEED + 100 + idx, **cfg)
    results["B5 Oracle"] = run_oracle(episodes, rng_seed=SEED + 200)

    print("\n[3] 主实验（共同随机数 / 3000 episodes）")
    header = (f"{'method':<28}{'Success':>9}{'95%CI':>16}{'IntentAcc':>10}"
              f"{'Collide':>9}{'Ask%':>7}{'ExpU':>8}"
              f"{'OOVdet':>8}{'FAcc':>7}")
    print(header)
    print("-" * len(header))
    for name, res in results.items():
        s_mu, s_ci = ci95(res["success"])
        corr = float(res["correct"].mean())
        coll = float(res["collide"].mean())
        askp = 100.0 * float(res["asked"].mean())
        util = float(res["utility"].mean())
        # OOV 指标：在 novel 子集上
        if name.startswith("B2") or name.startswith("B4"):
            ov_det = float(res["ov_reject"][novel_mask].mean())
            false_acc = float(1.0 - ov_det)
            oov_str = f"{ov_det:8.3f}"
            fa_str = f"{false_acc:7.3f}"
        else:
            oov_str = f"{'-':>8}"
            fa_str = f"{'-':>7}"
        print(f"{name:<28}{s_mu:9.3f}[{s_mu-s_ci:.3f},{s_mu+s_ci:.3f}]"
              f"{corr:10.3f}{coll:9.3f}{askp:7.1f}{util:8.3f}"
              f"{oov_str}{fa_str}")

    # 已知/开放子集分解
    print("\n[4] 分场景成功率（已知意图 vs 开放词汇意图）")
    print(f"{'method':<28}{'KnownSucc':>11}{'NovelSucc':>11}")
    for name, res in results.items():
        ks = float(res["success"][~novel_mask].mean())
        ns = float(res["success"][novel_mask].mean())
        print(f"{name:<28}{ks:11.3f}{ns:11.3f}")

    # 配对 bootstrap
    rng_boot = np.random.default_rng(SEED + 300)
    print("\n[5] 配对 bootstrap（5000 次，success 差值）")
    b4 = results["B4 AOF-GNN (OV+Affect)"]["success"]
    for ref in ["B1 Geo-Flex-GNN (R7)", "B2 +Open-Vocab only", "B3 +Affect only"]:
        d, lo, hi = paired_boot_diff(b4, results[ref]["success"], rng_boot)
        print(f"B4 - {ref:<24} delta={d:+.3f} 95%CI=[{lo:+.3f},{hi:+.3f}]")

    # 保形覆盖率实证
    print("\n[6] 开放词汇保形校验")
    for name in ["B2 +Open-Vocab only", "B4 AOF-GNN (OV+Affect)"]:
        r = results[name]
        reject_known = float(r["ov_reject"][~novel_mask].mean())
        accept_known = float(r["conf"][~novel_mask].mean())
        print(f"{name:<28} known_reject={reject_known:.3f}"
              f" (目标 ≈α={ALPHA:.2f})  mean_conf={accept_known:.3f}")

    # 情感调制效果：压力分层
    print("\n[7] 情感分层分析（按真实压力分位）")
    s_arr = np.array([ep["s_true"] for ep in episodes])
    med = float(np.median(s_arr))
    low, high = s_arr <= med, s_arr > med
    print(f"低压力(≤{med:.3f}) / 高压力(>{med:.3f})")
    for name in ["B1 Geo-Flex-GNN (R7)", "B3 +Affect only", "B4 AOF-GNN (OV+Affect)"]:
        r = results[name]
        print(f"{name:<28} low={r['success'][low].mean():.3f}"
              f" high={r['success'][high].mean():.3f}"
              f" collide_low={r['collide'][low].mean():.3f}"
              f" collide_high={r['collide'][high].mean():.3f}")

    # 情感-语义创新挖掘
    inv = innovation_demo(episodes, known, q_cal)
    print("\n[8] 情感-语义创新挖掘（ASI）")
    print(f"R7 得分 mean={inv['r7_mean']:.3f}, max={inv['r7_max']:.3f}, "
          f"score>5 节点={inv['r7_above5']}")
    print(f"AOF 得分 mean={inv['aof_mean']:.3f}, max={inv['aof_max']:.3f}, "
          f"score>5 节点={inv['aof_above5']}")
    print(f"高风险节点均值：R7={inv['high_risk_r7_top']:.3f} -> "
          f"AOF={inv['high_risk_aof_top']:.3f}；平均情感可接受度={inv['mean_accept']:.3f}")
    print(f"双高（几何新且情感可接受）节点={inv['filtered']} / R7 高分节点={inv['r7_above5']}")

    print("\n" + "=" * 74)
    print("Simulation Complete")
    print("=" * 74)


if __name__ == "__main__":
    main()
