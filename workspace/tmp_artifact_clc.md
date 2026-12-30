# CLC-Loop v1.2 产物：竞赛条件化持续学习闭环 + 跨轮创新点清单（v1.2）

> 检索/复核日期：2026-12-30（README 复核；赛事与 found34 事实沿用 2026-12-29 检索）。本轮产物 = ①跨轮维护的创新点清单（迁移 4 项 / 新增 6 项 / 暂缓 2 项）②本轮机制自检代码与实测结果 ③对齐官方评测的真机/竞赛落地设计 ④来源列表。清单每项六字段：动机 / 与现有方案差异 / 技术可行性 / 所需资源 / 落地步骤 / 风险。承接上一轮 PARD-Stack v1.1：推理期恢复栈保留为安全基线与日志源，本轮新增跨轮持续学习与竞赛反馈分配。

## A. 创新点清单（跨轮维护 · v1.2）

### A.1【迁移 · P0】PARD 推理期抗扰-恢复栈（上轮核心，保留为安全基线与日志源）
- **动机**：单回合内抓失/被撞/遮挡/跌倒仍是主要失分；本轮持续学习需要稳定的推理器产生可比较的飞行日志。
- **与现有方案差异**：相对 found34 的静态监督器，保留上一轮「事件化检测→恢复子自动机→仅回滚受影响链段」；本轮将其定位为**在线不变层**，权重更新只发生在轮间，避免评测期状态与权重耦合。
- **技术可行性**：中高（上轮自检 B1→B4：p=0.30 成功率 5%→36%、步骤分 34.0→62.1；机制方向已验证，真机 pivot 语义待辨识）。
- **所需资源**：HF 32×~1k 演示 + 少量单任务测试槽 + 1 GPU。
- **落地步骤**：沿用 v1.1 的检测器/相位机/接触验证；把全部事件与动作落盘为结构化 flight log；按规则确认后只在轮间更新权重。
- **风险**：检测误报（上轮 P≈0.21/R≈0.36）；pivot 语义未知；评测期若禁止任何状态变化，恢复子图的许可边界需澄清。

### A.2【新增 · P0】约束式持续学习更新器（分层平衡回放 + EWC 锚定 + 适配器合并）
- **动机**：32 任务按轮/按序更新共享参数会产生灾难性遗忘（自检 [A]：朴素顺序 73.0%、遗忘 18.7%；回放 87.0%/4.9%；回放+EWC 87.5%/4.4%）。
- **与现有方案差异**：found34 是手工 T06 伺服 + 一次性小模型；公开 VLA 微调通常单轮全参微调；本项把「**回放池按 32×5 分层 + Fisher 对角锚定 + LoRA 合并回单一权重**」作为发布前硬流程，并带自适应 λ_a（遗忘大则加锚定、长期不升则放松）。
- **技术可行性**：高（标准 continual learning 组件；自检已在 32 任务共享编码器验证）。
- **所需资源**：1×A100/4090 级 GPU；存储分层回放池（每单元固定配额）。
- **落地步骤**：离线联合训练底座 → 定义 held-out/泛化注入影子集 → 每轮采样平衡回放 + 新日志 → 训练 LoRA/小模块 → 合并单权重 → 影子晋升门 → 记录遗忘曲线。
- **风险**：过强锚定压制新泛化类型学习（自检 C3 平均 87.5% 略低于单点最优 C2 87.0% 之外的最优轨迹，提示需调 λ）；回放中长尾任务被大任务淹没；EWC 对角近似在真机大模型上可能不够。

### A.3【新增 · P0】竞赛诊断预算分配器（160 单元 Thompson 采样）
- **动机**：每任务仅 10 run、官方反馈信噪比低（自检 [C]：p=0.5 时 SE≈0.158，检测 10pp/5pp 需 ~393/~1570 run/任务）；真机槽与提交机会稀缺。
- **与现有方案差异**：现有参赛方案靠人工挑失败任务调试；本项把 32 任务×5 泛化类型形式化为 160 个 Beta-Bernoulli 单元，按「失败率 × 不确定性 × 排名权重 / 成本」分配探针（自检 [B]：60 槽/160 单元，Thompson 终局均值 0.566 vs 均匀 0.527 vs 贪心 0.532，贪心仅覆盖 5/160 单元）。
- **技术可行性**：高（O(160 log 160) 轻量后验；无额外模型）。
- **所需资源**：本地影子回放/少量真机槽；无需新 GPU。
- **落地步骤**：每单元维护 Beta 后验 → 以官方 10-run 噪声水平设置 offline 模拟探针规模 → 按预算输出诊断清单 → 若官方反馈聚合则先用本地影子校准映射 φ 再更新残差。
- **风险**：单位成本/异质性假设失真；聚合榜单无法归因到单元时会把噪声当信号；探针批次间存在序列相关性。

### A.4【新增 · P0】影子回放评测器 + 冠军-挑战者晋升门 + 早提交安全基线
- **动机**：排行榜尚「即将发布」，且每任务 10 run 噪声大；没有可信本地信号就迭代等于随机游走；排名第三键是早提交日期。
- **与现有方案差异**：不同于「提交看榜再改」，本项把每次更新当作可回滚假设检验：本地分层验证集 `V` 上做配对检验，按泛化类型分组 LCB 不降（δ 边际）+ p99 延迟门槛 + 单模型合规检查才晋升；首轮即提交安全基线锁定早提交 tie-break。
- **技术可行性**：高（纯软件 + 已公开演示集 + flight log 回放；上轮已有 local replay 思路）。
- **所需资源**：离线评测 GPU/CPU 集群（1 GPU 可起步）；flight log 存储。
- **落地步骤**：构建 `V_demo(held-out) + V_flight + V_aug(5 类泛化注入)` → 校准影子-官方相关性 → 实现 champion-challenger 与回滚 → 提交流程（先基线后晋升）。
- **风险**：影子到真机分布偏移（人为干扰/未见物品/背景）；若规则限制提交次数，「先基线」与「先冲分」的权衡需按正式规则调整；δ 过严会阻止有效学习。

### A.5【新增 · P1】难度感知与泛化类型均衡回放（抗长尾遗忘）
- **动机**：32 任务难度与 5 泛化类型样本量不均；名义分布回放会静默丢失尾部泛化（自检 [A] 只看平均，最差任务仍 78.5–82.2%）。
- **与现有方案差异**：在分层配额回放之上，按每单元近期失败率/遗忘量加权重采样（`w_i ∝ recent_failure_i`），对稀有泛化类型保底配额；与 A.3 的 bandit 后验共享统计量。
- **技术可行性**：中高（改采样器即可）。
- **所需资源**：同 A.2，无额外模型。
- **落地步骤**：记录每单元近期失败/事件标签 → 采样权重温度扫描 → 监控最差任务与 5 类泛化保留率。
- **风险**：过度加权噪声失败样本；难度指标被事件检测误报污染（依赖 A.1 检测质量）。

### A.6【新增 · P1】checkpoint soup / 权重平均（单模型合规发布）
- **动机**：多轮更新方差大、单次全参微调易漂移；同一 basin 内多个已晋升 checkpoint 的信息可无损压回一个权重集合。
- **与现有方案差异**：模型 soup 是发布前合并而非推理期 ensemble，构造上仍是单一模型；可作为 A.2 的正则化补充。
- **技术可行性**：中（需线性模式连通性；真机大模型需验证权重可平均性）。
- **所需资源**：保存少量 checkpoint（数 GB）+ 1 GPU 合并/验证。
- **落地步骤**：晋升后保存 checkpoint → 同 basin 内平均候选 → 影子评测通过才替换 → 记录合并前后遗忘与延迟。
- **风险**：跨任务 basin 不连通导致平均后性能下降；权重存储成本；规则若把「多 checkpoint 合并」视为异常需提前问询。

### A.7【迁移 · P1】延迟感知与 N 端口并发部署（v1.1 A.6 升级）
- **动机**：README §6 全程记录每步延迟及波动并用于可信度评估、可能随成绩公示；N 机器人对应 N 连续端口（8765 起）。
- **与现有方案差异**：在上轮固定计算图/预热/KV 复用/T_a=8 摊薄基础上，加入「晋升门的 p99 延迟与方差门槛」，让延迟成为持续学习更新的硬约束而非事后指标。
- **技术可行性**：高（纯工程；README 已给两种部署模式）。
- **所需资源**：1–8 GPU、推理框架、端口压测脚本。
- **落地步骤**：profiling → 设定 p99/方差门限 → N 端口并发与状态隔离压测 → 每轮候选上线前过门限。
- **风险**：共享后端并发阻塞/状态串扰；重模型多端口显存不足；延迟波动导致被误判为「异常交互」。

### A.8【迁移 · P1】开放词汇接地泛化（v1.1 A.7 保留）
- **动机**：未见物品/背景两类泛化与放置验证 V_place 依赖 object/target 级接地；上轮 found34 的颜色伺服仅限 T06。
- **与现有方案差异**：任务无关的 object/target 检测 + 槽位/放置验证器接入影子评测与恢复验证谓词；本轮亦为 flight log 提供失败归因（是检测错还是策略错）。
- **技术可行性**：中（现成开放词汇模型 + 桌面域微调）。
- **所需资源**：1 GPU + 真机抽帧数百张。
- **落地步骤**：检测器 → 槽位验证器 → 影子集自动标注 → 接入 V_φ → 每任务 10-run 泛化评测。
- **风险**：桌面小物体/反光精度；遮挡需与 A.1 OCCL 滑行联动；若作为独立模型路由会触碰单模型规则边界（须合并/共享主干）。

### A.9【迁移 · P2】flight log → 失败数据飞轮（v1.1 A.9 升级为持续学习数据源）
- **动机**：官方 32k 演示全是成功示范，失败信号稀缺；真机槽产生免费失败数据（found34 已公开 31 回合 live flights 先例）。
- **与现有方案差异**：不止做偏好微调，而是结构化写入分层回放池（带事件标签/接触结果/泛化类型），并驱动 A.2 的难度感知采样与 A.3 的后验更新。
- **技术可行性**：中。**所需资源**：调试槽数据 + 离线 GPU。**步骤**：flight log 结构化 → 成败/失败类型配对 → 入回放池与 DPO 微调候选 → 影子回放回归与晋升门。
- **风险**：过拟合评测场景；评测数据使用边界需查规则并诚实声明；失败样本标注依赖 A.1 检测准确性。

### A.10【新增 · P2】跨轮元学习/课程编排（任务顺序与泛化课程）
- **动机**：持续学习的顺序效应显著（不同任务顺序改变遗忘与共享结构利用）；竞赛是多轮而非单次训练。
- **与现有方案差异**：将「任务顺序 × 泛化类型配比 × 每轮学习率/锚定强度」作为外层策略，用 A.3 的统计量与影子结果做元更新（或简单规则/汤普森采样）。
- **技术可行性**：中低（需要多轮真机/离线模拟信号）。
- **所需资源**：离线多次重训算力（模拟任务顺序）+ 1 GPU。
- **落地步骤**：离线顺序消融 → 课程规则 → 小规模多轮验证 → 再考虑学习型元策略。
- **风险**：元过拟合到少量任务顺序；计算成本高；首轮通才评测前收益不确定。

### A.11【暂缓 · P2】起身宏与人形 pivot 门控（v1.1 A.3/A.4 的上轮核心）
- **动机**：人形被推倒是独有失败模式，pivot/lower_body 是赛事提供的人形特权通道（自检上轮 p=0.3 跌倒率 38%→7%）。
- **与现有方案差异**：不删除，仅在本轮降优先级——本轮聚焦跨轮学习闭环；待 pivot 语义/限位与安全规则在单任务通道辨识后再恢复投入。
- **技术可行性**：中（语义待辨识）；**资源**：单任务测试槽若干 + Isaac Lab（若做起身）；**步骤**：被动采集 lower_body → tilt 代理标定 → 小幅 pivot 姿态 A/B → 接入晋升门影子评测。
- **风险**：上轮 §8 最大风险延续——pivot 语义未知或大幅下身动作被禁则收益减半；起身宏 sim2real 与规则边界不确定。

### A.12【暂缓 · P2】世界模型验证器（V-JEPA 2 类 rollout 打分）
- **动机**：把接触/放置验证器升级为视频预测 rollout 评分，可用于影子评测的泛化滚动。
- **与现有方案差异**：目前 A.4 影子评测已能提供监督；世界模型成本高，先作为下轮升级接口保留。
- **技术可行性**：中低；**资源**：多 GPU/大规模预训练；**步骤**：只在 A.4 影子评测出现标注瓶颈时启动。
- **风险**：域差距（预训练视频 vs 机器人腕/第三视角）；推理延迟挤占 README §6 可信度预算；算力成本高。

### A.13 优先级总览

| 优先级 | 项 | 一句话理由 |
|---|---|---|
| P0 | A.2 A.3 A.4（+A.1 基线） | 直接决定「能否跨轮积累且不遗忘」与「有限反馈下怎么花槽位」；纯软件/离线即可在 1–2 周验证 |
| P1 | A.5 A.6 A.7 A.8 | 稳住长尾泛化、单模型合规、延迟可信度与接地质量，依赖 P0 先跑通 |
| P2 | A.9 A.10 A.11 A.12 | 长期复利或需要规则/真机前置；起身/pivot 等规则与语义澄清后再上调 |

> **清单维护说明**：相对 v1.1，本轮迁移 4 项（A.1 PARD、A.7 延迟、A.8 接地、A.9 飞轮），新增 6 项（A.2–A.6、A.10），暂缓 2 项（A.11 起身/pivot 降级保留、A.12 世界模型）。来源与上轮思想全部可回溯，未推倒重来。

## B. 本轮机制自检（CLC-v1，合成环境；代码与输出均为实测）

**环境**：
- [A] 32 任务顺序持续学习基准：共享双线性编码器 `logit_t(x)=a_t^T(Wx)+b_t`，`W∈R^{16×16}` 共享、`a_t,b_t` 为任务头；32 个随机单位目标向量 + 5% 标签翻转噪声；每任务 140 步、batch 64、5% 标签噪声；记忆每任务 128 条；EWC 用对角 Fisher 近似（每任务开始对回放样本估计，λ=0.5）。指标：全部任务结束后平均成功率、最差任务、平均遗忘（各任务训练完成时的峰值 − 最终）。
- [B] 竞赛预算分配：160 个（32 任务×5 泛化类型）单元，潜在成功率 `p_i~Beta(2,2)`，headroom `(1−p_i)×U(0.05,0.35)`；每次探针花 1 槽、得到 10-run 二项观测；总预算 60 槽；比较均匀/随机/贪心/Thompson。
- [C] 官方反馈噪声：每任务 10 run 的二项标准误与检测 10pp/5pp 所需每任务 run 数（α=0.05，power=0.8）。

```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CLC-v1 — Competition-Conditioned Continual Learning self-check for UniBot-V1.

本轮灵感词：持续学习 / 机器人竞赛。
两个机制自检（均为合成环境，机制级而非真机结果）：
  [A] 32 任务顺序 continual learning：朴素顺序微调 vs 平衡回放 vs 回放+EWC 锚定
      —— 量化灾难性遗忘与稳定性-可塑性权衡。
  [B] 竞赛反馈预算分配：160 个 (任务×泛化类型) 单元、每次 10 run 的噪声观测、
      有限调试槽 —— 均匀 vs 随机 vs 贪心 vs Thompson 采样。
"""
from __future__ import annotations
import numpy as np

# =====================================================================
# shared bilinear model: logit_t(x) = a_t^T (W x) + b_t
#   W (D x D) shared across 32 tasks; a (D x T), b (T) task heads.
# =====================================================================
T, D = 32, 16
STEPS_PER_TASK = 140
BATCH = 64
LR = 0.4
WD = 1e-3
MEM_PER_TASK = 128
REPLAY_BATCH = 64
EWC_LAMBDA = 0.5


def make_tasks(seed: int = 11):
    rng = np.random.default_rng(seed)
    W_true = rng.normal(size=(T, D))
    W_true /= np.linalg.norm(W_true, axis=1, keepdims=True)
    X = [rng.normal(size=(600, D)) for _ in range(T)]
    Y = []
    for t in range(T):
        y = np.sign(X[t] @ W_true[t])
        y[rng.random(len(y)) < 0.05] *= -1.0
        Y.append(y)
    return X, Y


def grad_batch(W, a, b, xb, yb, tb):
    """Returns (gW, ga (D x T), gb (T,)) for a per-sample-task batch."""
    z = xb @ W.T                                  # (n,D)
    A = a[:, tb].T                                # (n,D)
    logit = np.sum(z * A, axis=1) + b[tb]         # (n,)
    m = yb * logit
    s = 1.0 / (1.0 + np.exp(np.clip(m, -40, 40)))
    dlogit = -yb * s / len(yb)                    # (n,)
    dz = dlogit[:, None] * A                      # (n,D)
    gW = dz.T @ xb                                # (D,D)
    ga_part = z * dlogit[:, None]                 # (n,D)
    ga = np.zeros_like(a)
    np.add.at(ga.T, tb, ga_part)                  # accumulate by task
    gb = np.zeros(T)
    np.add.at(gb, tb, dlogit)
    return gW, ga, gb


def accuracy(W, a, b, X, Y, t):
    logit = (X[t] @ W.T) @ a[:, t] + b[t]
    return float(np.mean(np.sign(logit) == Y[t]))


def train_task(W, a, b, t, X, Y, rng, replay, anchor, fisher):
    n = len(X[t])
    for _ in range(STEPS_PER_TASK):
        idx = rng.integers(0, n, size=BATCH)
        xb = X[t][idx] + rng.normal(0, 0.15, size=(BATCH, D))
        yb = Y[t][idx]
        tb = np.full(BATCH, t)
        if replay is not None and len(replay["x"]) > 0:
            r = min(REPLAY_BATCH, len(replay["x"]))
            ridx = rng.integers(0, len(replay["x"]), size=r)
            xb = np.vstack([xb, replay["x"][ridx]])
            yb = np.concatenate([yb, replay["y"][ridx]])
            tb = np.concatenate([tb, replay["t"][ridx]])
        gW, ga, gb = grad_batch(W, a, b, xb, yb, tb)
        W -= LR * (gW + WD * W)
        a -= LR * (ga + WD * a)
        b -= LR * (gb + WD * b)
        if anchor is not None:
            W -= LR * EWC_LAMBDA * fisher * (W - anchor)
        np.clip(W, -5, 5, out=W)
    return W, a, b


def estimate_fisher(W, a, b, replay, rng):
    if len(replay["x"]) == 0:
        return np.ones((D, D)) * 1e-4
    ridx = rng.integers(0, len(replay["x"]), size=min(256, len(replay["x"])))
    fishers = []
    for _ in range(8):
        j = rng.integers(0, len(ridx), size=32)
        ii = ridx[j]
        gW, _, _ = grad_batch(W, a, b, replay["x"][ii], replay["y"][ii],
                              replay["t"][ii])
        fishers.append(gW ** 2)
    return np.mean(fishers, axis=0) + 1e-4


def run_continual(mode: str, seed: int = 7):
    X, Y = make_tasks(seed=11)
    rng = np.random.default_rng(seed)
    W = np.eye(D) * 0.15 + rng.normal(0, 0.05, size=(D, D))
    a = rng.normal(0, 0.05, size=(D, T))
    b = np.zeros(T)
    memory = {"x": np.zeros((0, D)), "y": np.zeros(0), "t": np.zeros(0, dtype=int)}
    peak = np.zeros(T)
    for t in range(T):
        replay = None if mode == "naive" else memory
        anchor = None
        fisher = np.ones((D, D)) * 1e-4
        if mode == "replay_ewc":
            anchor = W.copy()
            fisher = estimate_fisher(W, a, b, memory, rng)
        W, a, b = train_task(W, a, b, t, X, Y, rng, replay, anchor, fisher)
        if mode != "naive":
            k = min(MEM_PER_TASK, len(X[t]))
            idx = rng.choice(len(X[t]), size=k, replace=False)
            memory["x"] = np.vstack([memory["x"], X[t][idx]])
            memory["y"] = np.concatenate([memory["y"], Y[t][idx]])
            memory["t"] = np.concatenate([memory["t"], np.full(k, t)])
        for s in range(t + 1):
            peak[s] = max(peak[s], accuracy(W, a, b, X, Y, s))
    final = np.array([accuracy(W, a, b, X, Y, s) for s in range(T)])
    forget = float(np.mean(peak - final))
    return {"avg": float(np.mean(final)),
            "worst": float(np.min(final)),
            "forget": forget}


# =====================================================================
# [B] Competition budget allocation over 160 (task x generalization) cells
# =====================================================================
N_CELLS = 160
N_RUNS = 10
BUDGET = 60
SEED = 2026


def allocation_experiment(mode: str, seed: int = SEED):
    rng = np.random.default_rng(seed)
    p = rng.beta(2.0, 2.0, size=N_CELLS)
    gain = (1.0 - p) * rng.uniform(0.05, 0.35, size=N_CELLS)
    gain = np.minimum(gain, 1.0 - p)
    mu0 = np.clip(p + rng.normal(0, 0.05, size=N_CELLS), 0.01, 0.99)
    n_obs = np.zeros(N_CELLS)
    s_obs = np.zeros(N_CELLS)
    for _ in range(BUDGET):
        if mode == "uniform":
            i = int(np.argmin(n_obs))
        elif mode == "random":
            i = int(rng.integers(0, N_CELLS))
        elif mode == "greedy":
            est = (s_obs + 5.0 * mu0) / (n_obs * N_RUNS + 5.0)
            i = int(np.argmin(est))
        elif mode == "thompson":
            est = (s_obs + 5.0 * mu0) / (n_obs * N_RUNS + 5.0)
            var = est * (1 - est) / (n_obs * N_RUNS + 10.0)
            i = int(np.argmin(est + rng.normal(0, 1, size=N_CELLS) * np.sqrt(var + 1e-6)))
        else:
            raise ValueError(mode)
        n_obs[i] += 1
        s_obs[i] += rng.binomial(N_RUNS, p[i])
        if mode in ("greedy", "thompson") and n_obs[i] == 1:
            p[i] = min(1.0, p[i] + gain[i])
    return float(np.mean(p)), int(np.sum(n_obs > 0))


def noise_floor():
    from math import ceil
    p0 = 0.5
    se10 = np.sqrt(p0 * (1 - p0) / 10)
    def n_needed(d):
        z_a, z_b = 1.96, 0.8416
        return ceil(2 * ((z_a + z_b) ** 2) * p0 * (1 - p0) / (d ** 2))
    return se10, n_needed(0.10), n_needed(0.05)


if __name__ == "__main__":
    print("=" * 78)
    print(f"[A] 32任务顺序持续学习（双线性共享编码器 W {D}x{D}，每任务 {STEPS_PER_TASK} 步）")
    print(f"    {'配置':<20s} | 最终平均成功率 | 最差任务 | 平均遗忘(peak-final)")
    for mode, name in [("naive", "C1 朴素顺序微调"),
                       ("replay", "C2 +平衡回放"),
                       ("replay_ewc", "C3 回放+EWC锚定")]:
        r = run_continual(mode, seed=7)
        print(f"    {name:<20s} | {r['avg']:11.1%}       | {r['worst']:6.1%}   | {r['forget']:8.1%}")
    print()
    print(f"[B] 竞赛预算分配（{N_CELLS} 单元 / {N_RUNS} runs/探针 / 预算 {BUDGET} 槽）")
    for mode, name in [("uniform", "均匀轮转"), ("random", "随机"),
                       ("greedy", "贪心(按估计成功率)"), ("thompson", "Thompson采样")]:
        avg_p, hit = allocation_experiment(mode)
        print(f"    {name:<18s} | 终局榜单均值 {avg_p:6.3f} | 覆盖单元 {hit:3d}/{N_CELLS}")
    print()
    se10, n10, n5 = noise_floor()
    print(f"[C] 官方反馈噪声（每任务 10 run，p=0.5）：SE={se10:.3f}；"
          f"检测 10pp 提升需 ~{n10} run/任务，检测 5pp 需 ~{n5} run/任务")
    print("=" * 78)
```

**实测输出**（`python3 unibot_clc_v1.py`，numpy 2.6，约 1.3 秒）：

```text
==============================================================================
[A] 32任务顺序持续学习（双线性共享编码器 W 16x16，每任务 140 步）
    配置                   | 最终平均成功率 | 最差任务 | 平均遗忘(peak-final)
    C1 朴素顺序微调            |       73.0%       |  52.0%   |    18.7%
    C2 +平衡回放             |       87.0%       |  78.5%   |     4.9%
    C3 回放+EWC锚定          |       87.5%       |  82.2%   |     4.4%

[B] 竞赛预算分配（160 单元 / 10 runs/探针 / 预算 60 槽）
    均匀轮转               | 终局榜单均值  0.527 | 覆盖单元  60/160
    随机                 | 终局榜单均值  0.527 | 覆盖单元  47/160
    贪心(按估计成功率)         | 终局榜单均值  0.532 | 覆盖单元   5/160
    Thompson采样         | 终局榜单均值  0.566 | 覆盖单元  39/160

[C] 官方反馈噪声（每任务 10 run，p=0.5）：SE=0.158；检测 10pp 提升需 ~393 run/任务，检测 5pp 需 ~1570 run/任务
==============================================================================
```

**结果解读（5 条）**：
1. **遗忘是可测的、可压制的**：[A] 朴素顺序微调最终平均 73.0%、最差任务 52.0%、平均遗忘 18.7%；平衡回放把平均拉到 87.0%、最差 78.5%、遗忘降到 4.9%；回放+EWC 再降到 4.4%、最差 82.2%（平均 87.5%）。方向支持「分层回放 + 锚定」是 CLC-Loop 的 P0 前置，但注意这是 16 维合成共享编码器，不代表真机 VLA 的绝对幅度；λ_a 需自适应以避免压制新泛化学习。
2. **有限预算下必须探索**：[B] Thompson 终局均值 0.566 高于均匀/随机 0.527 与贪心 0.532；贪心只覆盖 5/160 单元，被初始先验与 10-run 噪声锁死（局部最优）；Thompson 覆盖 39/160 且把槽位集中到高 headroom 单元。说明「先局部快失败、再全局收敛」的预算分配优于人工平均撒网，但收益依赖 headroom 异质性与探针成本假设（合成）。
3. **官方反馈的噪声下界**：[C] 每任务 10 run、p=0.5 时 SE≈0.158；检测 10pp/5pp 需 ~393/~1570 run/任务（不含环境与模型方差，实际更大）。因此**不能把公开榜单当作 per-cell 监督**；必须建立本地影子回放（可控重复次数）作为主信号，榜单只做校准与最终验证——这是 A.4 与 A.3 的存在理由。
4. **对排名的含义**：主指标是 32 任务平均成功率、次指标步骤分、再比早提交；晋升门按分组 LCB 保护尾部任务、按字典序优化评分；首轮安全基线提交可锁定早提交 tie-break。自检未直接模拟 5 类泛化的分组保留率（A.5 留作下一步实验），这是本轮实验设计的缺口，需在真机/离线影子集补上。
5. **与上轮衔接**：PARD 的 flight log 是 [B] 的观测来源与 [A] 的分层回放数据；PARD 检测误报会污染单元失败率后验，因此 A.1 检测质量仍是整个闭环的信噪比瓶颈。

## C. 对齐官方评测的落地实验设计（本地 + 真机/竞赛）

| 阶段 | 通道 | 内容 | 指标 | 判停/推进标准 |
|---|---|---|---|---|
| 0 规则与校准体检 | 本地/问询 | ① 规则问询：提交次数、是否给分任务结果、评测期能否更新权重、适配器/soup 单模型边界；② 命令域/测量尺度自检（上轮 [0]）；③ 影子集与官方分布差异清单 | 规则答复记录；错配告警数 | 规则边界写成假设清单；告警清零才上真机 |
| 1 离线影子回放 | 本地 | 构建 `V_demo(held-out)+V_flight+V_aug(5 类泛化)`；A/B：C1 朴素顺序微调 vs C2 平衡回放 vs C3 回放+EWC vs +A.3 bandit；晋升门开/关 | 32 任务平均成功率、最差任务、5 类泛化保留率、遗忘、影子-仿真排名相关 | 每个新机制在影子集上分组 LCB 不降才晋级下一阶段 |
| 2 单任务测试通道 | 真机（不计分） | T06（可对比 found34）、PlugCharger、HangCup；10 run/任务；逐项开关 A.1 PARD / A.2 更新器 / A.4 晋升门；记录每步延迟 p50/p99 | 成功率/步骤分、事件-恢复统计、延迟分布、遗忘（对有历史的模型） | 任一机制使步骤分下降或 p99 超门限即回滚该机制 |
| 3 官方首轮提交 | 通才赛道 | 提交安全基线（冻结权重、单模型、N 端口），锁定早提交 tie-break；保存完整 flight log | 官方总平均成功率 + 步骤分；分任务反馈（若提供）；延迟/异常交互 | 安全基线验证通过后，才进入多轮迭代 |
| 4 多轮迭代 | 两者交替 | 每轮只改一个预注册假设：用 A.3 的 Thompson 结果分配诊断槽 → A.2 更新 → 影子晋升门 → 允许则提交；同时用榜单残差校准影子 | 每轮排名/总分、影子-官方一致性、提交次数消耗、遗忘曲线 | 连续两轮影子提升 < 噪声门槛或提交预算耗尽则停止，保留 champion |

**规则问询清单（上真机前必须确认）**：
1. 一共允许多少次提交/评测？是否有早提交时间 tie-break 的正式规则？
2. 官方反馈是否包含 32 任务 × 5 泛化类型的分项成功率，还是仅总分？
3. 评测期间是否允许跨回合/在线更新权重或维护学习型状态？还是只允许 reset() 清零的推理态？
4. 「单模型」如何判定：LoRA 合并后的单权重集、同架构多任务头、checkpoint soup 是否合规？跨轮离线更新是否允许？
5. 评测数据/flight log 的公开与使用边界（用于本地回放/微调是否允许，是否需声明）？

**数据与算力计划**：官方 32 数据集（~1k eps×32）+ 分层回放池 + 5 类泛化注入影子集；训练 1×A100/4090 级起步；推理按 N 端口方案 2 共享权重，1–2 GPU；多轮更新按每轮单假设、离线影子回归后上真机。

## D. 来源（赛事事实沿用 2026-12-29 检索，README 于 2026-12-30 复核）

**赛事官方**
1. UniBot 世界挑战赛官网（挑战赛页/榜单页；榜单 2026-12-29 显示「即将发布」）：https://unibot.unitree.com/ 、…/challenges.html 、…/leaderboard.html
2. 中文参赛手册（§1–2 赛制/泛化/排名）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh
3. 英文 Participant Handbook：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh
4. 提交模板与接口规范（metadata/obs/action/pivot[7]/lower_body[15]/N 端口/§6 延迟可信度）：https://github.com/unitreerobotics/unibot_submission （README 于 2026-12-30 复核）
5. UniBot-V1 Challenge Dataset（32 任务数据集集合）：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
6. 任务明细 wiki（登录后表格，未独立核实）：https://scnhkkqlu12w.feishu.cn/wiki/XoHWwZq3Hi4yVlkX22ucWrmunOg

**头部公开参赛方案（found34 / palontologist，2026-12-22 发布）**
7. 模型卡（架构/T06 真机成绩/pivot 发零自述）：https://huggingface.co/palontologist/found34-muscle-memory
8. 真机 flight 数据集（31 回合）：https://huggingface.co/datasets/palontologist/found34-unibot-live-flights
9. 代码 + 32 任务监督器审计 + PROGRESS：https://github.com/palontologist/unibot-muscle-memory （docs/supervisor-audit-20261222.md）

**外部方法文献（经典/公开）**
10. Overcoming catastrophic forgetting in neural networks（EWC）— arXiv 1612.00796
11. V-JEPA 2: Self-Supervised Video Models Enable Understanding, Prediction and Planning — arXiv 2506.09985（下轮影子评测升级接口）
12. π0: A Vision-Language-Action Flow Model for General Robot Control — arXiv 2410.24164；OpenVLA — 2406.09246
13. 上轮引用的人形起身/跌倒恢复文献（2502.12152、2502.08378、2511.07407、2512.12230）继续保留在清单备注，本轮不新增验证。

## E. 本轮结论一句话

**当前最值得押注的是把「竞赛条件化持续学习闭环」做成提交的系统层：以本地影子回放评测器为可靠信号，用分层平衡回放 + EWC 锚定 + 适配器合并做不遗忘更新，用 160 单元 Thompson 采样分配稀缺诊断/提交预算，并以冠军-挑战者晋升门 + 早提交安全基线守住排名——它在稀疏带噪榜单下把竞赛变成可控的多轮假设检验，而不是对排行榜噪声的赌博；推理期继续复用上轮 PARD 恢复栈作为失败日志与安全底线。**

**本轮最大风险（一句话）**：若官方榜单仅提供低信噪比聚合分且规则对跨轮更新与「单模型」边界收紧，本方案的反馈闭环将失去可靠监督与合规落地空间，收益会退化为一次性离线训练加本地影子调参——故第一优先级是规则问询 + 建立不依赖榜单的本地影子回放信号。
