#!/usr/bin/env python3
"""U18 排行榜噪声与名次稳健性分析（基于 2026-12-13 抓取的占位榜快照）。

注意：snapshot 的顶层字段 generated_from = "gen_leaderboard.py"，
说明它是随机生成的占位数据。本脚本只用于演示「名次差异是否落在
抽样噪声内」这一统计问题，不把数值当作真实队伍水平。

官方计分：每任务 10 次试验，通用赛道平均成功率优先、平均步骤分次之。
"""
import json, math, random
from pathlib import Path

HERE = Path(__file__).resolve().parent
d = json.loads((HERE / "leaderboard_data_20261213.json").read_text())

gen = d["generalist"]
N_TASK = len(d["tasks"])
N_TRIAL = 10  # 手册镜像口径：每任务 10 次


def avg_se_from_habit(p_hat, n_task=N_TASK, n_trial=N_TRIAL):
    """把每任务成功率视为 Binomial(n_trial,p) 的均值，估计总均值的标准误。"""
    return math.sqrt(sum(p_hat * (1 - p_hat) / n_trial for _ in range(n_task))) / n_task


def bootstrap_rank(models, B=8000, seed=0):
    """对每个模型的 per-task 成功率做二项重采样，统计每个模型夺冠频率。"""
    rng = random.Random(seed)
    ps = [[t["success_rate"] / 100.0 for t in m["task_metrics"]] for m in models]
    top1 = [0] * len(models)
    for _ in range(B):
        sims = [sum(rng.binomialvariate(N_TRIAL, p) / N_TRIAL for p in model_ps)
                / len(model_ps) for model_ps in ps]
        best = max(range(len(models)), key=lambda i: sims[i])
        top1[best] += 1
    return [x / B for x in top1]


def main():
    print("== 占位榜通用赛道（generated_from=%s） ==" % d.get("generated_from"))
    prev = None
    for m in gen:
        g = "" if prev is None else f"  gap={m['avg_success_rate']-prev:+.2f}pp"
        print(f"#{m['rank']} {m['model_name']:<16} SR={m['avg_success_rate']:.2f}% "
              f"step={m['avg_step_score']:.1f}{g}")
        prev = m["avg_success_rate"]
    ps = [m["avg_success_rate"] / 100 for m in gen]
    se = [avg_se_from_habit(p) * 100 for p in ps]
    print("\n单模型均值成功率标准误（Binom 近似, 32任务x10次）：",
          " ".join(f"{s:.2f}pp" for s in se))
    print("相邻名次差 vs 差值标准误（独立近似）:")
    for a, b in zip(gen, gen[1:]):
        gap = a["avg_success_rate"] - b["avg_success_rate"]
        dse = math.hypot(avg_se_from_habit(a["avg_success_rate"]/100),
                         avg_se_from_habit(b["avg_success_rate"]/100)) * 100
        z = gap / dse if dse else 0
        # 正态近似下较高者被较低者反超的概率
        p_rev = 0.5 * (1 - math.erf(z / math.sqrt(2)))
        print(f"  {a['model_name']} > {b['model_name']}: gap={gap:+.2f}pp, "
              f"diff_se={dse:.2f}pp, z={z:.2f}, P(反超)={p_rev:.2%}")
    xs = [m["avg_success_rate"] for m in gen]
    ys = [m["avg_step_score"] for m in gen]
    mx, my = sum(xs)/len(xs), sum(ys)/len(ys)
    r = (sum((x-mx)*(y-my) for x, y in zip(xs, ys)) /
         math.sqrt(sum((x-mx)**2 for x in xs) * sum((y-my)**2 for y in ys)))
    print(f"\ncorr(平均成功率, 平均步骤分) = {r:.3f}")
    print("=> 占位榜上步骤分几乎被成功率解释；名次主要由成功率决定，"
          "而顶部相邻名次差常小于 1 个标准误。")

    p_top1 = bootstrap_rank(d["models"], B=8000)
    print("\nBootstrap 末位模型夺冠频率（演示名次不确定性）:")
    for i, (m, p) in enumerate(zip(d["models"], p_top1), 1):
        print(f"  #{i} {m['model_name']:<16} P(rank=1)={p:.2%}")


if __name__ == "__main__":
    main()
