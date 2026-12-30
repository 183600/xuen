#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MF-Overlay v1 — UniBot 第 3 轮（灵感词：多模态融合 / 最小可行产品）机制自检

F 层 ModalityLadder：可靠性门控融合 vs 等权/静态/贝叶斯上界；过自信质量信号压力测试；
                     模态子集阶梯（准确率 vs 延迟/带宽）与最小可行模态集。
P 层 FirstValid：MVP 竖切交付 vs 全栈大爆炸（BigBang）的蒙特卡洛日程/积分比较。

纯机制级自检（参数化生成模型 + 蒙特卡洛），非真机结果。
"""
from __future__ import annotations
import numpy as np

# ================= F 层：多模态融合（可靠性门控 + 模态阶梯） =================
MODALITIES = ["vision", "proprio", "language", "contact"]
CONDS = ["normal", "lighting", "background", "occlusion", "moved"]
# 各泛化场景下各模态对同一潜变量（候选目标/相位，K=4）的可靠度（参数化假设）
P_TRUE = {
    "normal":     {"vision": 0.95, "proprio": 0.75, "language": 0.85, "contact": 0.70},
    "lighting":   {"vision": 0.55, "proprio": 0.75, "language": 0.85, "contact": 0.70},
    "background": {"vision": 0.70, "proprio": 0.75, "language": 0.85, "contact": 0.70},
    "occlusion":  {"vision": 0.25, "proprio": 0.75, "language": 0.85, "contact": 0.70},
    "moved":      {"vision": 0.80, "proprio": 0.65, "language": 0.70, "contact": 0.85},
}
COST_LAT_MS = {"vision": 35.0, "proprio": 2.0, "language": 1.0, "contact": 4.0}
COST_BW_MBS = {"vision": 36.9, "proprio": 0.0, "language": 0.0, "contact": 0.0}
K = 4
N_PER_COND = 20000
Q_SIGMA = 0.08


def _reliability_weights(q, k=K):
    p = np.clip(q, 0.05, 0.95)
    return np.log(p * (k - 1) / (1.0 - p))


def _decide(obs, weights):
    # obs: (n, M) votes；weights: (n, M) -> 加权投票
    n = obs.shape[0]
    score = np.zeros((n, K), dtype=np.float64)
    for j in range(K):
        score[:, j] = ((obs == j) * weights).sum(axis=1)
    return np.argmax(score, axis=1)


def _sim_cond(rng, cond):
    n = N_PER_COND
    y = rng.integers(0, K, size=n)
    obs = np.empty((n, len(MODALITIES)), dtype=np.int64)
    q_honest = np.empty((n, len(MODALITIES)), dtype=np.float64)
    for mi, m in enumerate(MODALITIES):
        p = P_TRUE[cond][m]
        correct = rng.random(n) < p
        wrong = (y + 1 + rng.integers(0, K - 1, size=n)) % K
        obs[:, mi] = np.where(correct, y, wrong)
        q_honest[:, mi] = np.clip(p + rng.normal(0.0, Q_SIGMA, size=n), 0.05, 0.95)
    return y, obs, q_honest


def part_fusion():
    print("=" * 78)
    print("[F1] 可靠性门控融合（K=4 候选投票；5 泛化场景等权混合；每场景 20000 幕）")
    rng = np.random.default_rng(20261230)
    static_w = np.array([
        np.log(P_TRUE["normal"][m] * (K - 1) / (1.0 - P_TRUE["normal"][m]))
        for m in MODALITIES
    ])
    names = ["仅视觉", "等权拼接", "静态权重", "质量门控", "贝叶斯上界", "过自信门控"]
    data = {cond: _sim_cond(rng, cond) for cond in CONDS}
    all_correct = {name: [] for name in names}
    for cond in CONDS:
        y, obs, q_honest = data[cond]
        oracle_w = np.tile(np.array([
            np.log(P_TRUE[cond][m] * (K - 1) / (1.0 - P_TRUE[cond][m]))
            for m in MODALITIES
        ]), (len(y), 1))
        q_over = q_honest.copy()
        if cond in ("lighting", "occlusion"):
            q_over[:, 0] = 0.90          # 过自信视觉：置信度虚高，真实 reliability 低
        preds = {
            "仅视觉": obs[:, 0],
            "等权拼接": _decide(obs, np.ones((len(y), len(MODALITIES)))),
            "静态权重": _decide(obs, np.tile(static_w, (len(y), 1))),
            "质量门控": _decide(obs, _reliability_weights(q_honest)),
            "贝叶斯上界": _decide(obs, oracle_w),
            "过自信门控": _decide(obs, _reliability_weights(q_over)),
        }
        print(f"    {cond:<11s}: " + "  ".join(
            f"{nm}={np.mean(preds[nm] == y):.3f}" for nm in names))
        for nm in names:
            all_correct[nm].append(preds[nm] == y)
    print("    总体（5 场景等权）:")
    overall = {}
    for nm in names:
        arr = np.concatenate(all_correct[nm])
        overall[nm] = float(arr.mean())
        print(f"      {nm:<8s} = {overall[nm]:.4f}")
    # 配对差（同幕公共随机数）置信区间
    for a, b in (("质量门控", "等权拼接"), ("质量门控", "静态权重"),
                 ("质量门控", "过自信门控")):
        d = np.concatenate(all_correct[a]).astype(float) - \
            np.concatenate(all_correct[b]).astype(float)
        se = d.std(ddof=1) / np.sqrt(d.size)
        print(f"    配对差 {a} - {b} = {d.mean()*100:+.2f}pp "
              f"[95%CI {d.mean()*100-1.96*se*100:+.2f}, {d.mean()*100+1.96*se*100:+.2f}]")
    return data


def part_ladder(data):
    print("=" * 78)
    print("[F2] 模态子集阶梯（质量门控；延迟/带宽为每步（10Hz）相对成本）")
    rows = []
    for mask in range(1, 1 << len(MODALITIES)):
        idx = [i for i in range(len(MODALITIES)) if mask & (1 << i)]
        corr = []
        for cond in CONDS:
            y, obs, q_honest = data[cond]
            w = np.zeros_like(q_honest)
            w[:, idx] = _reliability_weights(q_honest[:, idx])
            corr.append(_decide(obs, w) == y)
        acc = float(np.concatenate(corr).mean())
        lat = sum(COST_LAT_MS[MODALITIES[i]] for i in idx)
        bw = sum(COST_BW_MBS[MODALITIES[i]] for i in idx)
        rows.append((tuple(MODALITIES[i] for i in idx), acc, lat, bw))
    full_acc = next(r[1] for r in rows if len(r[0]) == len(MODALITIES))
    rows.sort(key=lambda r: (r[2], -r[1]))
    # Pareto 前沿（延迟更低且精度更高）
    pareto = []
    best_acc = -1.0
    for r in rows:
        if r[1] > best_acc:
            pareto.append(r)
            best_acc = r[1]
    print(f"    全模态 = {full_acc:.4f}（延迟 {sum(COST_LAT_MS.values()):.0f}ms, "
          f"带宽 {sum(COST_BW_MBS.values()):.1f}MB/s）")
    print("    Pareto 前沿（子集 | 准确率 | 延迟 | 带宽）:")
    for s, a, lat, bw in pareto:
        print(f"      {'+'.join(s):<32s} | {a:.4f} | {lat:5.0f}ms | {bw:5.1f}MB/s")
    # 最小可行模态集：达到全模态 -4pp 的最低延迟子集（4pp < 5pp 回放检出阈值）
    near = [r for r in rows if r[1] >= full_acc - 0.04]
    mvp = min(near, key=lambda r: (r[2], -r[1])) if near else None
    if mvp is not None:
        print(f"    最小可行模态集 S*（≥全模态-4pp 的最低延迟）: {'+'.join(mvp[0])} "
              f"acc={mvp[1]:.4f} lat={mvp[2]:.0f}ms bw={mvp[3]:.1f}MB/s")
        print(f"      相对全模态损失 = {(full_acc-mvp[1])*100:.2f}pp，"
              f"延迟节省 {sum(COST_LAT_MS.values())-mvp[2]:.0f}ms，"
              f"带宽节省 {sum(COST_BW_MBS.values())-mvp[3]:.1f}MB/s")
        # 剩余模态的边际增益（在 S* 基础上逐个加入）
        for m in MODALITIES:
            if m in mvp[0]:
                continue
            idx = [MODALITIES.index(x) for x in mvp[0]] + [MODALITIES.index(m)]
            corr = []
            for cond in CONDS:
                y, obs, q = data[cond]
                w = np.zeros_like(q)
                w[:, idx] = _reliability_weights(q[:, idx])
                corr.append(_decide(obs, w) == y)
            a = float(np.concatenate(corr).mean())
            print(f"      +{m:<8s} 边际增益 = {(a-mvp[1])*100:+.2f}pp"
                  f"（+{COST_LAT_MS[m]:.0f}ms / +{COST_BW_MBS[m]:.1f}MB/s）")
    print("    全部子集（按延迟升序）:")
    for s, a, lat, bw in rows:
        print(f"      {'+'.join(s):<32s} | {a:.4f} | {lat:5.0f}ms | {bw:5.1f}MB/s")
    return rows


# ================= P 层：最小可行交付 vs 全栈大爆炸 =================
COMPS = [
    ("protocol_service", 0,  (1.0, 1.0, 2.0), 0.05),
    ("base_policy",      10, (1.0, 2.0, 3.0), 0.10),
    ("grounding_fusion",  8, (1.0, 2.0, 4.0), 0.20),
    ("recovery_liveness", 7, (1.0, 2.0, 4.0), 0.20),
    ("verification",      5, (2.0, 3.0, 5.0), 0.15),
]
TOTAL_VALUE = sum(c[1] for c in COMPS)
DEADLINE = 14.0
N_TRIALS = 40000


def _tri(rng, dist):
    lo, mode, hi = dist
    return rng.triangular(lo, mode, hi)


def part_mvp():
    print("=" * 78)
    print(f"[P] 最小可行交付（MVP 竖切） vs 全栈大爆炸：{N_TRIALS} 次日程模拟，期限 {DEADLINE:.0f} sprint")
    print(f"    组件（价值/工期三角分布/缺陷率）: " + "；".join(
        f"{n}(v={v},d={d},q={q})" for n, v, d, q in COMPS))
    rng = np.random.default_rng(7)
    big = {"valid": [], "score": [], "weeks": [], "ttfss": [], "rel": []}
    mvp = {"valid": [], "score": [], "weeks": [], "ttfss": [], "rel": []}
    for _ in range(N_TRIALS):
        durs = np.array([_tri(rng, c[2]) for c in COMPS])
        defs = rng.random(len(COMPS)) < np.array([c[3] for c in COMPS])
        reworks = np.array([_tri(rng, (1.0, 1.5, 2.0)) for _ in COMPS]) * defs
        # 大爆炸：全部开发完 + 集成 + 集成时才暴露的缺陷返工
        integ = _tri(rng, (1.0, 2.0, 3.0))
        t_done = float(durs.sum() + reworks.sum() + integ)
        ok = t_done <= DEADLINE
        big["valid"].append(ok)
        big["score"].append(TOTAL_VALUE if ok else 0.0)
        big["weeks"].append(TOTAL_VALUE * max(DEADLINE - t_done, 0.0) if ok else 0.0)
        big["ttfss"].append(t_done if ok else np.inf)
        big["rel"].append(1.0 if ok else 0.0)
        # MVP：顺序竖切，每个组件完成并过本地检查即发布；缺陷当场返工
        t = 0.0
        t_by_comp = []
        for i in range(len(COMPS)):
            t += durs[i] + reworks[i]
            t_by_comp.append(t)
        t_first = t_by_comp[1]  # protocol+base_policy 构成首个可计分竖切
        ok_first = t_first <= DEADLINE
        score = 0.0
        weeks = 0.0
        rel = 0.0
        for i, (name, val, _, _) in enumerate(COMPS):
            if t_by_comp[i] <= DEADLINE:
                score += val
                weeks += val * (DEADLINE - t_by_comp[i])
                if i >= 1:
                    rel += 1.0
        mvp["valid"].append(ok_first)
        mvp["score"].append(score)
        mvp["weeks"].append(weeks)
        mvp["ttfss"].append(t_first if ok_first else np.inf)
        mvp["rel"].append(rel)

    def summarize(tag, d):
        valid = np.array(d["valid"]); score = np.array(d["score"])
        weeks = np.array(d["weeks"]); ttf = np.array(d["ttfss"])
        rel = np.array(d["rel"])
        finite = ttf[np.isfinite(ttf)]
        print(f"    {tag:<7s}: P(首份有效提交≤期限)={valid.mean():.1%}"
              f" | E[期末分数]={score.mean():5.1f}/{TOTAL_VALUE}"
              f" | E[分数·sprint]={weeks.mean():5.1f}"
              f" | 首提中位={np.median(finite) if finite.size else np.nan:.1f} sprint"
              f" | E[发布次数]={rel.mean():.2f}")
    summarize("BigBang", big)
    summarize("MVP", mvp)
    # 早期提交概率与零分概率
    for tag, d in (("BigBang", big), ("MVP", mvp)):
        ttf = np.array(d["ttfss"]); sc = np.array(d["score"])
        print(f"    {tag:<7s}: P(零交付/零分)={np.mean(sc == 0):.1%}"
              f" | P(首提≤3 sprint)={np.mean(ttf <= 3.0):.1%}")
    print("=" * 78)


if __name__ == "__main__":
    data = part_fusion()
    part_ladder(data)
    part_mvp()
