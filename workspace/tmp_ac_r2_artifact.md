## 0. 本轮产物概览

在 DFV-SR（`scalable_roadmap_dfv_r1.py`）基础上实现 **DFV-AC（对抗竞赛与抗干扰 DFV）** 的确定性代理实验：

- 代码：`adversarial_competition_dfv_r2.py`（纯标准库、可直接运行）
- 输出：`adversarial_competition_dfv_r2_out.txt`
- 运行：`python3 adversarial_competition_dfv_r2.py`
- 设定：种子 20261230（→ 20261231），DFV-SR 终态 \(x=(N=356,D=972,M=32,E=18)\)，延迟硬约束 15ms，5 干扰通道（深度噪声/遮挡/动态障碍/语言扰动/通信干扰），脆弱矩阵 \(W\)、minimax 注水、MWU、Successive-Halving、自适应观测器、保形安全门与鲁棒路线图。

## 1. 轮次迭代中的 Python 实现增量

### (1) 通道脆弱矩阵与鲁棒成功率

```python
CHANNELS = ("depth_noise", "occlusion", "dyn_obst", "prompt", "jamming")
JAM = CHANNELS.index("jamming")
W = {
    "zero":      [0.20, 0.16, 0.10, 0.20, 0.26],
    "cross":     [0.18, 0.20, 0.12, 0.14, 0.28],
    "dynamic":   [0.22, 0.20, 0.34, 0.10, 0.30],
    "usability": [0.14, 0.12, 0.22, 0.16, 0.22],
}
THETA = 0.80; HARD_GAIN = 0.025; HARD_VULN = 0.85
GATE_PASS = 0.35; GATE_COST = 0.0015; OBS_C = 0.60

def robust_metrics(x, delta, p, q, hardening=0.0, observer=True, gate=True,
                   beta_fixed=None):
    d_eff = observer_residual(delta, beta_fixed)[0] if observer else delta
    vuln_scale = 1.0 - HARD_VULN * hardening
    out = {}
    for m in METRIC_NAMES:
        base = clip(true_success(m, x) + HARD_GAIN * hardening, 0.0, 1.0)
        raw = sum(W[m][k] * q[k] * (1.0 - THETA * p[k]) for k in range(K))
        loss_raw = d_eff * vuln_scale * raw
        if gate:
            loss = (1.0 - GATE_PASS) * loss_raw + GATE_COST * d_eff
        else:
            loss = loss_raw
        out[m] = clip(base - loss, 0.0, 1.0)
    return out
```

### (2) minimax 注水分配与 MWU 在线对抗学习

```python
def minimax_allocation(A, theta=THETA):
    lo, hi = 0.0, max(A)
    for _ in range(100):                      # 二分 lambda*
        lam = 0.5 * (lo + hi)
        p = [min(1.0, max(0.0, (1.0 - lam / a) / theta)) if a > 0 else 0.0
             for a in A]
        if sum(p) > 1.0: lo = lam
        else: hi = lam
    lam = 0.5 * (lo + hi)
    p = [min(1.0, max(0.0, (1.0 - lam / a) / theta)) if a > 0 else 0.0
         for a in A]
    tot = sum(p)
    return ([v / tot for v in p] if tot > 0 else [1.0 / K] * K), lam

def mwu_saddle(A, T, seed, eta_scale=0.8):
    p = [1.0 / K] * K; q = [1.0 / K] * K
    p_sum = [0.0] * K; q_sum = [0.0] * K
    for t in range(1, T + 1):
        eta = eta_scale / math.sqrt(t)
        gp = [THETA * q[k] * A[k] for k in range(K)]
        mg = max(gp) or 1.0
        p = [p[k] * math.exp(eta * gp[k] / mg) for k in range(K)]
        sp = sum(p); p = [v / sp for v in p]
        gq = [A[k] * (1.0 - THETA * p[k]) for k in range(K)]
        mgq = max(gq) or 1.0
        q = [q[k] * math.exp(eta * gq[k] / mgq) for k in range(K)]
        sq = sum(q); q = [v / sq for v in q]
        for k in range(K):
            p_sum[k] += p[k]; q_sum[k] += q[k]
    return [v / T for v in p_sum], [v / T for v in q_sum]
```

### (3) 竞赛式候选筛选（Successive-Halving Racing）

```python
def successive_halving(mu, sigma, budget, seed):
    rng = random.Random(seed)
    n = len(mu); scores = [0.0] * n; counts = [0] * n
    active = list(range(n)); remaining = budget
    for per in (2, 2, 4):                     # 8 -> 4 -> 2 候选
        if len(active) == 1 or remaining <= 0: break
        take = min(per, remaining // len(active))
        if take <= 0: break
        for i in active:
            for _ in range(take):
                scores[i] += mu[i] + rng.gauss(0.0, sigma)
                counts[i] += 1
            remaining -= take
        active.sort(key=lambda i: scores[i] / max(counts[i], 1), reverse=True)
        active = active[: max(1, len(active) // 2)]
    return max(active, key=lambda i: scores[i] / max(counts[i], 1)), counts
```

### (4) 自适应扰动观测器与安全门

```python
def observer_residual(delta, beta=None):
    if beta is None:                          # 自适应最优增益
        beta = clip(delta / (2.0 * OBS_C), 0.0, 1.0)
    beta = clip(beta, 0.0, 1.0)
    return delta * (1.0 - beta) + OBS_C * beta * beta, beta

# 保形安全门按工作点 (TPR, FPR) 评估：
fpr_eff = clip(fpr + 0.06 * de * (fpr > 0), 0.0, 1.0)   # 漂移放大
success = ((1 - p_corrupt) * ((1 - fpr_eff) * S_c + fpr_eff * FALLBACK)
           + p_corrupt * ((1 - tpr) * S_b + tpr * FALLBACK))
unsafe  = p_corrupt * (1 - tpr) * (1 - S_b)
avail   = 1 - ((1 - p_corrupt) * fpr_eff + p_corrupt * tpr)
```

### (5) 延迟与鲁棒路线图 gate

```python
def latency_ac(x, observer=True, gate=True):
    return latency_mofe(x) + (0.50 if observer else 0.0) + (0.15 if gate else 0.0)

STAGES = [
    ("S0 Simulation", 0.10, 30.0,  dict(zero=0.780)),
    ("S1 Tabletop",   0.25, 110.0, dict(zero=0.800, cross=0.750, dynamic=0.840, usability=0.820)),
    ("S2 Clutter",    0.40, 240.0, dict(zero=0.820, cross=0.790, dynamic=0.870, usability=0.845)),
    ("S3 Open-world", 0.70, 420.0, dict(zero=0.840, cross=0.820, dynamic=0.890, usability=0.865)),
]
# 每阶段用最坏 q* 计算 robust_metrics 并与 targets 比较，不再使用干净成功率
```

## 2. 更新后的复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 |
|------|------------|------------|
| 通道脆弱度标定（离线） | O(K·n_cal·d) | O(K²) |
| minimax 注水（二分 100 次） | O(K·100) | O(K) |
| MWU 在线博弈（T 步） | O(T·K) | O(K) |
| Successive-Halving（预算 B） | O(B) 评测 | O(K_c) |
| 自适应观测器 | O(d)/控制步 | O(d) |
| 保形安全门（在线） | O(1)/控制步（离线校准 O(n_cal log n_cal)） | O(n_cal) |
| 鲁棒路线图 gate | O(|A|·K_metric·K) | O(K) |
| **DFV-AC 在线控制步（相对 DFV-SR）** | +O(d+K)（实测 +0.65ms） | +O(d+K+n_cal) |

实测：DFV-SR 11.42ms → DFV-AC 12.07ms（观测器 +0.50ms、安全门 +0.15ms），仍 <15ms；注水/MWU/racing 均为离线或低频，不进入控制回路。

## 3. 代理实验结果（`adversarial_competition_dfv_r2_out.txt`）

### [1] 零和防守-攻击博弈：分配策略对比

通道敏感度 \(A=[0.185,0.170,0.195,0.150,0.265]\)。

| Allocation | p | WorstLoss | vs Minimax |
|---|---|---:|---:|
| Minimax water-filling | [0.18, 0.08, 0.23, 0.00, 0.50] | **0.1585** | 1.000x |
| Uniform | [0.20, 0.20, 0.20, 0.20, 0.20] | 0.2226 | 1.404x |
| Greedy max-vuln | [0, 0, 0, 0, 1.00] | 0.1950 | 1.230x |

要点：贪心集中保护最大脆弱通道，反而被攻击方转移通道打败；minimax 注水把最坏损失降低 28.8%（相对 uniform）。

### [2] MWU 在线对抗学习收敛

| T | Exploit_p | Exploit_q | AvgP |
|---:|---:|---:|---|
| 10 | 0.0110 | 0.0012 | [0.14,0.12,0.16,0.10,0.47] |
| 50 | 0.0096 | 0.0009 | [0.11,0.05,0.24,0.03,0.57] |
| 200 | 0.0077 | 0.0007 | [0.19,0.03,0.21,0.01,0.56] |
| 1000 | 0.0027 | 0.0003 | [0.18,0.06,0.24,0.00,0.52] |
| 5000 | 0.0009 | 0.0001 | [0.18,0.08,0.24,0.00,0.50] |

要点：MWU 平均策略随 T 收敛到注水解 [0.18,0.08,0.23,0.00,0.50]，利用度按 O(1/√T) 下降。

### [3] 竞赛式候选筛选（预算=32，300 seeds）

| Method | MeanRegret | Top1Acc | AvgEvals |
|---|---:|---:|---:|
| Racing (successive halving) | **0.00135** | **0.830** | 32.0 |
| Uniform full-eval | 0.00226 | 0.730 | 32.0 |
| One-shot (budget=8) | 0.00557 | 0.477 | 8.0 |

要点：同预算下 racing 将选择遗憾降低 40.3%、Top1 命中率提高 10 个百分点；one-shot 虽有 8 次评估但遗憾高 4.1 倍。

### [4] 自适应扰动观测器：增益/噪声权衡（c_o=0.60）

| δ | β* | d_eff(adapt) | d_eff(β=0) | d_eff(β=1) |
|---:|---:|---:|---:|---:|
| 0.10 | 0.083 | 0.0958 | 0.1000 | 0.6000 |
| 0.20 | 0.167 | 0.1833 | 0.2000 | 0.6000 |
| 0.40 | 0.333 | 0.3333 | 0.4000 | 0.6000 |
| 0.60 | 0.500 | 0.4500 | 0.6000 | 0.6000 |
| 0.80 | 0.667 | 0.5333 | 0.8000 | 0.6000 |
| 1.00 | 0.833 | 0.5833 | 1.0000 | 0.6000 |

要点：固定高增益 β=1 在弱干扰下把残差抬到噪声底 0.60，反而远差于无观测器；自适应增益单调优于两者。

### [5] 保形安全门的可用性-安全性前沿（干扰型攻击 δ=0.7）

| Gate | TPR | FPR | CleanS | BadS | Success | Unsafe | Avail |
|---|---:|---:|---:|---:|---:|---:|---:|
| No gate | 0.00 | 0.00 | 0.872 | 0.450 | 0.767 | 0.136 | 1.000 |
| Lax | 0.50 | 0.02 | 0.872 | 0.450 | 0.795 | 0.068 | 0.838 |
| Balanced | 0.85 | 0.05 | 0.872 | 0.450 | **0.815** | **0.020** | 0.729 |
| Strict | 0.98 | 0.15 | 0.872 | 0.450 | 0.812 | 0.003 | 0.622 |

要点：Balanced 把成功率从 0.767 提到 0.815（+4.8 个百分点），不安全率从 0.136 降到 0.020（-85%），代价是可用性 0.729；Strict 进一步降不安全率但平均成功率开始回落。

### [6] 消融（δ=0.7，DFV-SR 终态；WorstAvg / MixedAvg）

| Variant | WorstAvg | MixedAvg | Zero | Cross | Dyn | Usab | Lat(ms) | DL-ok |
|---|---:|---:|---:|---:|---:|---:|---:|:---:|
| DFV-SR (baseline) | 0.673 | 0.715 | 0.660 | 0.631 | 0.683 | 0.718 | 11.42 | True |
| + robust hardening | 0.856 | 0.862 | 0.840 | 0.823 | 0.886 | 0.874 | 11.42 | True |
| + minimax defense | 0.867 | 0.867 | 0.851 | 0.835 | 0.899 | 0.883 | 11.42 | True |
| + adaptive observer | 0.872 | 0.872 | 0.856 | 0.840 | 0.904 | 0.887 | 11.92 | True |
| **DFV-AC Full (+gate)** | **0.875** | **0.875** | 0.859 | 0.844 | 0.908 | 0.890 | **12.07** | True |
| w/o competition (static) | 0.825 | 0.835 | 0.809 | 0.791 | 0.853 | 0.846 | 12.07 | True |
| w/o defense game (unif) | 0.872 | 0.874 | 0.856 | 0.840 | 0.905 | 0.887 | 12.07 | True |
| w/o observer | 0.872 | 0.872 | 0.855 | 0.840 | 0.904 | 0.887 | 11.57 | True |
| w/o gate | 0.872 | 0.872 | 0.856 | 0.840 | 0.904 | 0.887 | 11.92 | True |
| w/o robust training | 0.807 | 0.807 | 0.791 | 0.773 | 0.834 | 0.829 | 12.07 | True |

要点：鲁棒硬化贡献最大（+0.183），其次为博弈/观测器/安全门各约 +0.003~+0.011；在强硬化下各层存在部分替代（例如安全门与博弈都作用于干扰通道），但完整方案在两项攻击下均最优且延迟 <15ms。

### [7] 干扰预算扫描 δ：DFV-SR vs DFV-AC（最坏攻击）

| δ | SR_zero | SR_dyn | AC_zero | AC_dyn | AC_usab | LipBound |
|---:|---:|---:|---:|---:|---:|---:|
| 0.00 | 0.842 | 0.893 | 0.867 | 0.918 | 0.897 | 0.000 |
| 0.10 | 0.816 | 0.863 | 0.867 | 0.917 | 0.896 | 0.027 |
| 0.20 | 0.790 | 0.833 | 0.866 | 0.916 | 0.896 | 0.053 |
| 0.40 | 0.738 | 0.773 | 0.865 | 0.916 | 0.895 | 0.106 |
| 0.60 | 0.686 | 0.713 | 0.865 | 0.915 | 0.895 | 0.159 |
| 0.80 | 0.634 | 0.653 | 0.864 | 0.914 | 0.894 | 0.212 |
| 1.00 | 0.582 | 0.593 | 0.864 | 0.914 | 0.894 | 0.265 |

要点：DFV-SR 的动态避障成功率从 0.893 掉到 0.593（-0.300），DFV-AC 仅 0.918→0.914（-0.004），且实际退化远低于 Lipschitz 上界。

### [8] 抗干扰路线图：各阶段最坏干扰下的里程碑达成

| Stage | δ | DFV-SR | DFV-AC | SR_avg | AC_avg |
|---|---:|---|---|---:|---:|
| S0 Simulation | 0.10 | True | True | 0.832 | 0.882 |
| S1 Tabletop | 0.25 | False | True | 0.792 | 0.880 |
| S2 Clutter | 0.40 | False | True | 0.752 | 0.878 |
| S3 Open-world | 0.70 | False | True | 0.673 | 0.875 |

**Milestones reached: DFV-SR 1/4，DFV-AC 4/4**（不追加 N/D/M/E 容量，仅增加抗干扰机制）。

### [9] 冲击恢复弹性（δ_shock=0.7，60Hz，干扰衰减 exp(-t/10)）

| Method | PeakDeficit | AUC_loss | RecT(ms) | Note |
|---|---:|---:|---:|---|
| No observer | 0.700 | 0.1223 | 266.7 | — |
| Fixed high gain | 0.600 | 0.6000 | never | 噪声底 0.60 |
| Adaptive observer | **0.496** | **0.1035** | **250.0** | 增益随估计干扰衰减 |

要点：自适应观测器同时降低峰值与累计损失并缩短恢复时间；固定高增益虽峰值略低，但因持续噪声底永不恢复到阈值以下。

## 4. 与上一轮 DFV-SR 的增量对比

| 维度 | DFV-SR (R1) | DFV-AC (R2, 本轮) |
|------|-------------|-------------------|
| 核心问题 | 可扩展、按路线图增长 | 干扰/对手存在下仍按路线图可靠达成 |
| 资源分配 | 瓶颈导向贪心调度 | 调度 + 攻防 minimax 注水 + 候选 racing |
| 环境假设 | 良性、平均成功率 | 有界干扰、最坏通道、非平稳对手 |
| 在线防御 | 无 | 自适应扰动观测器 + 保形安全门回退 |
| 训练 | 模块化持续学习 | 模块化 + 对抗竞赛硬化（MWU 课程） |
| 路线图 gate | 干净指标阈值 | 最坏干扰预算下的鲁棒指标阈值 |
| 理论保证 | 缩放律/遗忘/调度近似 | +Lipschitz 鲁棒界、注水最优、MWU 收敛、racing ε-正确、门控前沿 |
| 实测延迟 | 11.42ms | 12.07ms（+0.65ms，仍 <15ms） |
| 路线图完成 | 4/4（干净） | 干净 4/4；扰动下 DFV-SR 1/4 → DFV-AC 4/4 |
| 主要风险 | 缩放律 OOD、阈值人为、路由坍塌 | 脆弱矩阵失配、最坏 gate 过度保守、分布漂移 |

## 5. 本轮新增已知风险

- **脆弱矩阵 W 的标定偏差**：当前 W 为设定值，未覆盖非线性耦合与未知攻击；错误标定会让注水解把预算投到错误通道，需在线再标定与 \( \Delta W\) 裕量。
- **minimax 解的保守性与可用性代价**：最坏 gate 与 balanced 安全门使可用性降至 0.729，任务效率可能被牺牲；需按现场风险偏好调节。
- **MWU 非平稳滞后**：对手突变时平均策略收敛需要 O(1/√T) 时间；需变化检测、滑动窗口与重启机制。
- **观测器增益与噪声底冲突**：高增益在弱干扰下放大噪声（β=1 时残差恒为 0.60）；自适应需可信的干扰强度估计，估计错误会反向恶化。
- **安全门分布漂移**：exchangeability 破坏后 FPR 超调（本轮以 +0.06δ 模拟），真实漂移可能更严重；需在线校准与安全裕量。
- **对抗硬化鲁棒过拟合**：强硬化（h=1）提升干净指标与平均鲁棒性，但可能对预算/通道过拟合，需 hidden attack 测试。
- **代理仿真与实域缺口**：未包含真实传感失效、无线物理层干扰、执行器饱和与接触动力学；需真机干扰注入与用户研究验证。

---
**本轮产物文件**：`adversarial_competition_dfv_r2.py`、`adversarial_competition_dfv_r2_out.txt`（纯标准库可复现）
**下一轮灵感建议**：非平稳对抗课程与变化检测 / 安全-可用性风险偏好个性化 / 真实无线与传感器干扰注入测试台 / 多智能体竞争与通信抗干扰
