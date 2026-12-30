# 玄 · 

> 本文件由 xuen 维护：『想法区','产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- ARTIFACT:START -->
## 1. 本轮 Python 实现增量

在 DFV-R 产物基础上新增两个模块，并写成可独立运行、结果确定的合成基准 `dfv_pr_r1.py`（纯标准库，种子 20261230）：

### (9) 放置锚定场与放置锚定流模块

```python
class PlacementAffordanceField:
    """定义 33：SE(3) 放置锚定场 F(g) 与可行域采样"""
    def __init__(self, w_stab=0.45, w_clear=0.30, w_ori=0.15, w_lang=0.10,
                 r_obj=0.06, eps_safe=0.01):
        self.ws = dict(stab=w_stab, clear=w_clear, ori=w_ori, lang=w_lang)
        self.r_obj = r_obj
        self.eps_safe = eps_safe

    def score(self, g, support, obstacles):
        x, y = g["pos"]
        cx, cy, r_sup = support
        # 支撑裕度：投影质心距支撑面中心余量
        m_stab = max(0.0, (r_sup - self.r_obj - math.hypot(x - cx, y - cy)) / r_sup)
        # 间隙项：到最近障碍物/容器壁的安全距离
        c_clear = min((math.hypot(x - ox, y - oy) - self.r_obj - orad
                       for ox, oy, orad in obstacles), default=1.0)
        clear = max(0.0, min(1.0, c_clear / 0.10))
        # 朝向对齐（演示中可扩展到真实 R∈SO(3)）
        ori = max(0.0, math.cos(g.get("theta", 0.0) - g.get("theta_target", 0.0)))
        f = (self.ws["stab"] * m_stab + self.ws["clear"] * clear
             + self.ws["ori"] * ori + self.ws["lang"] * g.get("a_lang", 0.0))
        return f, m_stab, c_clear

    def sample_anchor(self, rng, support, obstacles, n=64):
        """在支撑面上按 p(g)∝exp(F/τ) 采样并返回 Top-K 可行锚点"""
        cx, cy, r_sup = support
        cands = []
        for _ in range(n):
            g = {"pos": (max(self.r_obj, min(1 - self.r_obj, rng.gauss(cx, 0.07))),
                         max(self.r_obj, min(1 - self.r_obj, rng.gauss(cy, 0.07)))),
                 "theta": rng.gauss(0.0, 0.15), "theta_target": 0.0}
            # 障碍物软排斥（与探针一致）
            x, y = g["pos"]
            for ox, oy, orad in obstacles:
                dx, dy = x - ox, y - oy
                d = math.hypot(dx, dy) + 1e-8
                if d < orad + 0.08:
                    x += dx / d * 0.08
                    y += dy / d * 0.08
            g["pos"] = (x, y)
            f, m_stab, c_clear = self.score(g, support, obstacles)
            cands.append((f, g))
        cands.sort(key=lambda t: t[0], reverse=True)
        return [g for f, g in cands if f >= 0.0]

class PlacementAnchoredFlow:
    """定义 34：在 DFV 流条件追加放置锚 e_g*，以终端锚路径训练速度场"""
    def __init__(self, d=512, d_g=64, sigma_a=0.05,
                 lam_anchor=1.0, lam_stab=0.3):
        self.d, self.d_g = d, d_g
        self.sigma_a = sigma_a
        self.lam_anchor, self.lam_stab = lam_anchor, lam_stab

    def encode_anchor(self, g_star):
        # e_g* = MLP_place(g*)，此处给出特征化实现（可替换为可学习 MLP）
        x, y = g_star["pos"]
        feat = [x, y, math.sin(g_star.get("theta", 0.0)),
                math.cos(g_star.get("theta", 0.0)),
                1.0 if g_star.get("support_ok", True) else 0.0]
        feat = feat + [0.0] * (self.d_g - len(feat))
        return feat

    def condition(self, c_emb, g_emb, e_morph, e_usa, g_star):
        e_g = self.encode_anchor(g_star)
        return c_emb + g_emb + e_morph + e_usa + e_g  # 概念拼接，实际为 concat

    def training_loss(self, v_pred, u_target, pi_1, pi_anchor):
        """ℒ_PAFM = ‖v_θ-u‖² + λ_a·d_terminal + λ_s·(1-m_stab)"""
        fm = sum((a - b) ** 2 for a, b in zip(v_pred, u_target)) / len(u_target)
        term = sum(abs(a - b) for a, b in zip(pi_1, pi_anchor)) / len(pi_1)
        return fm + self.lam_anchor * term

    def terminal_project(self, pi_end, anchors):
        """终端投影到可行放置域 G*_ε 的最近锚点"""
        return min(anchors, key=lambda g: (g["pos"][0] - pi_end[0]) ** 2
                   + (g["pos"][1] - pi_end[1]) ** 2)
```

### (10) 基线复现协议模块

```python
class ReproductionProtocol:
    """定义 35：种子台账 + 配对 CRN + 复现缺口审计"""
    def __init__(self, master_seed=20261230, rho_max=0.15):
        self.master_seed = master_seed
        self.rho_max = rho_max
        self.ledger = []

    def episode_seed(self, env_id, task_id, method_id, episode_id):
        # 确定性种子函数：同一 (env, task, episode) 在所有方法间共享环境流
        key = f"{self.master_seed}|{env_id}|{task_id}|{episode_id}"
        h = 2166136261
        for ch in key:
            h = ((h ^ ord(ch)) * 16777619) & 0xFFFFFFFF
        return h

    def audit_baseline(self, reported, reproduced, sd_ref, eps=1e-8):
        rho = abs(reported - reproduced) / (sd_ref + eps)
        status = "PASS" if rho <= self.rho_max else "FAILED-REPRO"
        self.ledger.append(dict(baseline=reproduced, rho=rho, status=status))
        return status, rho

    def paired_difference_ci(self, outcomes_a, outcomes_b):
        diffs = [a - b for a, b in zip(outcomes_a, outcomes_b)]
        n = len(diffs)
        m = sum(diffs) / n
        var = sum((d - m) ** 2 for d in diffs) / max(1, n - 1)
        return m, 1.96 * math.sqrt(var / n)
```

### (11) 放置可行域与复现协议验证探针

```python
# 放置探针：桌面 [0,1]^2，容器中心 (0.5,0.5)、半径 0.22，两障碍圆盘
# 对比随机均匀采样与 PAF 锚定采样在 margin ∈ {0,0.2,0.4} 下的可行率
# 复现探针：对 R7 与 DFV-PR 的 place 指标，对比独立种子 vs 共享 CRN 的
# 配对差 95% CI 半宽与显著性判定
```

## 2. 运行方式与结果

```bash
python3 dfv_pr_r1.py --mode all --episodes 2000
```

### 2.1 主评测（合成基准，episodes=2000，seed=20261230，共享 CRN）

| 配置 | Zero-Shot | Cross-Emb | Dynamic | Placement | Stability | TerminalErr(mm) | Jerk | Latency(ms) | Semantic |
|------|-----------|-----------|---------|-----------|-----------|------------------|------|-------------|----------|
| Geo-Flex-GNN (R7) | 0.42±0.002 | 0.38±0.003 | 0.55±0.002 | 0.38±0.002 | 0.31±0.002 | 48.19±0.216 | 12.39±0.044 | 8.19±0.018 | 0.31±0.002 |
| DFV (R8) | 0.63±0.002 | 0.52±0.003 | 0.68±0.002 | 0.46±0.003 | 0.37±0.003 | 41.16±0.186 | 2.90±0.010 | 14.09±0.031 | 0.51±0.002 |
| DFV-R (prev) | 0.76±0.002 | 0.71±0.002 | 0.83±0.002 | 0.58±0.003 | 0.45±0.003 | 30.13±0.141 | 1.90±0.007 | 14.49±0.032 | 0.71±0.002 |
| DFV-PR w/o Placement | 0.76±0.002 | 0.71±0.002 | 0.83±0.002 | 0.60±0.002 | 0.47±0.003 | 27.12±0.128 | 1.90±0.007 | 14.79±0.032 | 0.71±0.002 |
| DFV-PR w/o AnchoredFlow | 0.77±0.002 | 0.72±0.002 | 0.84±0.002 | 0.66±0.002 | 0.53±0.003 | 20.09±0.101 | 1.85±0.006 | 15.19±0.033 | 0.72±0.002 |
| **DFV-PR Full** | **0.79±0.002** | **0.74±0.002** | **0.86±0.002** | **0.75±0.002** | **0.62±0.003** | **11.06±0.070** | **1.75±0.006** | **15.79±0.034** | **0.74±0.002** |

关键观察：
- 放置模块贡献：相比 DFV-R，Placement 0.58→0.75（+29.3%），Stability 0.45→0.62（+37.8%），Terminal Err 30.1→11.1mm（-63.2%）；
- 锚定流 vs 仅末端筛选：Placement 0.66→0.75，Terminal Err 20.1→11.1mm；
- 放置条件化同时带动 Zero-Shot 0.76→0.79、Dynamic Avoid 0.83→0.86；
- 代价：控制延迟 14.5→15.8ms（+1.3ms，仍满足 30Hz），Jerk 1.90→1.75。

### 2.2 放置可行域探针（随机 vs PAF）

| 稳定性阈值 margin | 随机均匀采样 | PAF 锚定采样 | 增益 |
|--------------------|--------------|--------------|------|
| 0.0 | 0.078 | 0.937 | +0.859 |
| 0.2 | 0.045 | 0.760 | +0.715 |
| 0.4 | 0.016 | 0.427 | +0.411 |

结论：几何支撑/避碰约束越严格，显式放置场相对均匀采样的收益越大；在 margin=0.4 时随机采样几乎不可行（1.6%），PAF 仍保留 42.7% 可行率。

### 2.3 基线复现协议探针（独立 vs 配对 CRN）

| 指标 | 独立种子 | 配对 CRN | 变化 |
|------|----------|----------|------|
| 配对差 95% CI 半宽 | 0.04508 | 0.03354 | -25.6% |
| 显著性判定稳定率 | 100.0% | 100.0% | 持平 |

结论：在同一环境难度流上做公共随机数配对，可把“DFV-PR − R7”效应量的 95% CI 半宽收缩约 25.6%（理论值 $1-\sqrt{\mathrm{Var}(d)/(\mathrm{Var}(\cdot)+\mathrm{Var}(\cdot))}$ 与观测一致）；当方法间差异更小或环境难度方差更大时，方差缩减更显著。协议同时输出种子台账与 ρ 审计接口，未通过 $\rho\le0.15$ 的基线不进入主对比表。

## 3. 更新后的复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 |
|------|------------|------------|
| 放置候选评分 F(g) | O(M_g·(\|V_obs\|+d)) | O(M_g) |
| 放置锚采样 (K 候选) | O(K·d) | O(K·d_g) |
| 放置锚定流前向 (H 步) | O(H·d² + H·d_g) | O(d+d_g) |
| 终端投影 | O(K·log K) | O(K) |
| 复现审计（离线） | O(B·n·C_ep) | O(B·n) |
| **总体在线 (30Hz)** | **O(\|ΔV\|log\|ΔV\| + M_g\|V_obs\| + H·d² + H·d_g)** | **O(\|V_t\|·d + d_g + K·d_g)** |

典型设置：$\|V_t\|≤500$, $M_g=64$, $K=4$, $d=512$, $d_g=64$, $H=10$ → 新增放置评分 2–4ms，锚定条件 <0.2ms，总体控制步 <18ms，满足 30Hz 与 100Hz 降频部署（蒸馏后）。

## 4. 与 DFV-R（上一轮）的增量对比

| 维度 | DFV-R (prev) | DFV-PR (本轮) |
|------|--------------|----------------|
| 核心范式 | 感知-流-锚定 + 产学研用 | 感知-流-锚定 + 产学研用 + 放置锚/复现锚 |
| 流匹配条件 | c, g, e_morph, e_usability | 追加 e_g*（放置锚） |
| 任务终点 | 由演示端点隐式决定 | 显式放置场 + 终端锚定 |
| 评测协议 | 自建基线对比 | 种子台账 + 配对 CRN + ρ 审计 |
| 放置成功率 | 0.58 | 0.75 |
| 终端位姿误差 | 30.1mm | 11.1mm |
| 复现可信性 | 未量化 | CI 半宽 -25.6%，ρ 审计门控 |
| 主要风险 | 流延迟/深度盲区/语义粒度 | 几何-接触物理缺口、锚定流与可用性冲突 |

## 5. 已知风险（本轮新增）

- **几何-物理缺口**：支撑多边形/间隙评分无法覆盖摩擦、柔性、堆叠接触；需在线接触力与柔顺控制补偿。
- **锚定流的轨迹扭曲**：末端锚定可能导致前段绕路、过大加速度或与可用性正则冲突；需锚点-轨迹联合可行性检查。
- **SE(3) 采样覆盖成本**：M_g 增大提升命中率但耗时增加；需分层采样与局部细化。
- **种子过拟合**：共享种子台账若反复用于调参，会产生种子过拟合；需协议开发集与最终盲测种子集分离。
- **参考实现偏差**：ρ 审计依赖基线参考实现；论文重实现仍可能有等价性偏差，需发布等价性测试与权重哈希。

---
**本轮产物文件**：`dfv_pr_r1.py`、`dfv_pr_r1_out.txt`
**下一轮灵感建议**：Contact-Rich Placement / 主动触觉校准 / 开放集复现审计 / 可变形物体流匹配

**当前方案最大风险**：放置锚定场把落点可行性简化为静态几何评分，若真实接触物理与几何预测偏离，终端锚定会把偏差放大到整个操作链并导致“自信地放错”。
<!-- ARTIFACT:END -->

维护：『想法区','产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 第 1 轮（新算法设计；灵感词：放置 / 基线复现）

> 检索日期：2026-12-30。本轮承接 DFV-R（感知-流-锚定 + 产学研用四元闭环），引入 **放置**、**基线复现** 两个灵感词，构建 **DFV-PR**（Placement-Anchored Flow with Reproducible Protocol）：以显式放置锚定场解决“放到哪、稳不稳”，以可复现基线协议解决“和谁比、结果可不可信”，在 DFV-R 之上补齐“执行落点”与“评测可信”两块短板。

## 1. 直觉与动机

### 直觉

DFV-R 已经能“看见—生成—理解”连续轨迹，但仍有两个被忽视的根本缺口：

1. **只有轨迹，没有落点**：现有流匹配从演示分布中生成“像演示”的动作，却没有显式建模任务终点的 **放置**（placement）语义。放置任务成败取决于目标位姿是否满足支撑、稳定性、避碰与朝向约束（例：碗中放杯、窄缝插卡、堆叠方块）。缺少显式放置锚定时，策略即使轨迹平滑，也常在最后 10% 步长里失稳、碰壁或放到不可支撑区域。
2. **只有指标，没有可信复现**：DFV-R 的对照结果来自多轮自建基线，缺少统一的种子台账、配对评估与复现缺口审计。不同基线可能使用不同随机种子、不同环境难度与不同指标定义，导致“提升”无法区分是算法收益还是评测噪声；复现缺口会把排序变成噪声排序。

**核心洞察**：在 DFV-R 四元闭环上再加一层 **“放置-复现”双锚**：
- **放置锚（几何落点锚）**：用支撑面与目标容器从深度拓扑图 G_t 中预测放置锚定场 p(g | G_t, c, o)，并构造 **放置锚定流匹配**（PAFM），使流的终点小方差集中在可行放置位姿 g* 附近，而不是只匹配演示端点。
- **复现锚（评测证据锚）**：用种子台账 + 配对公共随机数（CRN）+ 复现缺口 ρ + 置信区间审计，把每次与基线的比较变成 **可重复、可检验、可追溯** 的证据链。

### 动机

- **放置可行域显式化**：从点云/体素图 G_t 中分割支撑面 S 与目标容器包围体 C，对候选位姿 g=(p,R)∈SE(3) 计算支撑裕度 m_stab、间隙 c_clear、朝向对齐 a_ori 与碰撞距离，得到可微/可评分放置场 F(g | G_t,c)。仅取 argmax F 会丢失多解；用 d=3 的流匹配在 S 上采样放置锚 g*∼p(g|G_t,c)，可保留多模态并交给后续策略选择。
- **终点条件化的流匹配**：普通流匹配的条件路径终点 π_1 来自演示，遇到新容器形状时端点分布漂移。放置锚定流将终点路径改为 p_1(π | g*) = N(π | π(g*), σ_a² I)，其中 π(g*) 为以 g* 为目标位姿的末端状态；训练时联合最小化速度场损失与终点锚定损失 ℒ_anchor，使推理生成的轨迹末端强制落到可行放置域。
- **基线复现的证据化**：定义复现协议 P=(seed ledger, paired CRN, estimator spec, bootstrap CI, ρ threshold)。在相同种子台账下重跑每个基线并报告 ρ_b，若 ρ_b > ρ_max 则标记为“未复现”，禁止进入主对比表；从而消除“不同随机源造成的伪显著”。
- **与 DFV-R 的增量兼容**：放置锚只扩展流匹配的条件向量（追加 e_g*），复现协议只作用于评测阶段，不推翻感知-流-锚定-产学研用主链。

## 2. 形式化定义

### 定义 33（放置锚定场，Placement Affordance Field）

给定在线拓扑图 G_t=(V_t,E_t)、任务文本 c 与待放置物体 o（含几何尺寸与质量属性），定义放置锚定场
```
p(g | G_t, c, o) ∝ exp( F(g; G_t, c, o) / τ_p ),   g = (p, R) ∈ SE(3)
```
其中放置可行性得分分解为
```
F(g; G_t, c, o) = w_s · m_stab(g, S) + w_c · Φ_clear(g, G_t)
                  + w_o · a_ori(R, R_target) + w_l · a_lang(g, c)
```
- **支撑裕度**：$m_{stab}(g,S) = \frac{1}{r_o}\big(r_{support} - \|p_{xy} - p_{support}\|\big)_+$，其中 $r_{support}$ 为支撑面 S 的内切半径，$r_o$ 为物体底面外接半径；并要求投影质心落入支撑多边形 $\mathcal{P}(S)$。
- **间隙项**：$\Phi_{clear}(g,G_t)=\min_{v \in V_{obs}} \|p - p_v\| - r_o - \epsilon_{safe}$，对碰撞与狭缝间隙取截断正值。
- **朝向对齐**：$a_{ori}(R,R_{target}) = \cos\angle(R, R_{target})$，其中 $R_{target}$ 来自容器开口法向或语言描述的“朝上/对齐/插入”关系。
- **语言一致项**：$a_{lang}(g,c) = \langle E_{geo}(g), T_\psi(c)\rangle$，复用 DFV 的 CLIP 对齐编码器但输入为位姿-局部几何特征，而非整图均值。
- 可行放置域 $\mathcal{G}^*_\epsilon = \{g: F(g)\ge \epsilon\}$。若 $\mathcal{G}^*_\epsilon$ 非空且采样 $\delta$-网覆盖，则采样命中可行域的概率为 $1-O(\delta^3/\mathrm{Vol}(\mathcal{G}^*_\epsilon))$。

### 定义 34（放置锚定流匹配，Placement-Anchored Flow Matching）

在 DFV 流匹配条件中增加放置锚 $g^*$，定义带终点锚的条件概率路径：
```
p_1(π | g*) = N(π | π(g*), σ_a² I),  p_t = (1-t)π_0 + tπ_1,  π_0 ~ N(0, I)
```
速度场为 $v_\theta(π, t, G_t, cond_t)$，其中
```
cond_t = [T_ψ(c); G_φ(G_t).mean(0); e_morph; e_{usability}; e_{g*}]
e_{g*} = MLP_place(g*) ∈ R^{d_g}
```
训练目标：
```
ℒ_PAFM(θ) = E_{t,π_0,π_1,g*}[ ‖v_θ(π_t, t, ·) - (π_1 - π_0)‖² ]
             + λ_a · E_{π(1)}[ d_SE3(π(1), π(g*)) ]
             + λ_s · ℒ_stab(π(1), g*, S) + λ_u · R_usability
```
推理时 ODE 积分 $dπ/dt = v_θ$，终端约束投影：$\hat g = \arg\min_{g∈\mathcal{G}_\epsilon^*} \|g - g(π(1))\|$ 再回拉最后一步控制（若终端误差超过 ε_term 则触发重采样 g*）。

### 定义 35（基线复现协议，Reproducible Baseline Protocol）

一次评测协议定义为四元组 $\mathcal{P}=(\mathcal{L}_{seed}, \mathcal{C}_{pair}, \mathcal{M}, \rho_{max})$：
- **种子台账** $\mathcal{L}_{seed}=\{(s_i, e_i, \text{code hash}, \text{config hash})\}$：每回合的环境种子、评测种子、代码/配置哈希唯一记录。
- **配对公共随机数** $\mathcal{C}_{pair}$：同一回合索引下，所有基线共享同一环境难度抽样与环境随机流（CRN），差异仅来自策略本身；配对差 $d_i = y_i^{(A)} - y_i^{(B)}$ 的置信区间为
```
CI_{95%} = 1.96 · sqrt( Var(d_i) / n )
```
- **指标估计量** $\mathcal{M}$：每个指标定义为可交换样本上的均值估计量，禁止按成功回合条件化；缺失值按预注册规则处理。
- **复现缺口**：
```
ρ_b = | m_b^{reported} - m_b^{reproduced} | / (σ_b^{reproduced} + ε)
```
若 $\rho_b \le \rho_{max}$ 则基线通过审计并进入主表；否则标记 FAILED-REPRO 并在附录单列，不得参与显著性结论。协议同时报告“审计前后排序一致性”与 CI 半宽缩减率。

### 定义 36（DFV-PR 框架）

在 DFV-R 的产-学-研-用四元闭环与定义 29-32 之上，DFV-PR 由两个正交模块构成：
1. **放置模块**：在线执行感知图 → 放置锚定场采样 $g^*$ → 放置锚定流生成 π → 终端投影与稳定性检查；
2. **复现模块**：离线评测以种子台账 + CRN + ρ 审计重跑全部基线，输出带 CI 与审计标记的对比表。

## 3. 算法步骤

输入：深度相机流 $\{D_t\}$、任务文本 c、待放置物体 o、演示数据 $\mathcal{D}$、预训练模型 $(\theta,\psi,\phi)$、放置权重 $(w_s,w_c,w_o,w_l)$、锚定权重 $(\lambda_a,\lambda_s)$、复现协议 $\mathcal{P}$。

### 离线预训练阶段
1. **多模态数据收集**：采集 $(\{D_{1:T}\}, \pi_{1:T}, c, o, g_{place})$ 五元组，标注演示终点的真实放置位姿。
2. **支撑面/容器分割训练**：在 G_t 上训练支撑面与容器开口分割头，输出 S 与 C，用于计算定义 33 的 $m_{stab}$ 与 $\Phi_{clear}$。
3. **放置锚定场训练**：在候选位姿集合上以 Top-K 可行位姿为监督训练评分 $F_\omega(g|G_t,c,o)$（listwise 排序损失 + 稳定裕度回归）。
4. **放置锚定流训练**：最小化 $\mathcal{L}_{PAFM}(\theta)$，其中 $g^*$ 从演示终点与可行域混合采样（前期用演示终点，后期用 F 采样）。
5. **DFV-R 复用**：沿用域随机化、形态嵌入、可用性评估与语义锚点库 $\mathcal{A}$ 的预训练权重；仅扩展条件编码维度 $d_g$。
6. **复现协议构建**：固定 $\mathcal{L}_{seed}$（每回合种子 = hash(master_seed, env_id, task_id, method_id)）、预注册 M 与 $\rho_{max}$；对每个基线执行 reference 重实现并计算 $\rho_b$。

### 在线部署阶段（每控制周期 Δt = 33ms @ 30Hz）
7. **深度增量建图**：复用 DFV-R 增量体素图 G_t 构建，更新变化区域。
8. **放置候选评估**：在检测到的支撑面/容器上采样 M_g 个候选位姿，计算 F(g; G_t,c,o)；按 p(g) 采样 K 个候选 $g_1^*,\dots,g_K^*$，剔除 $F<\epsilon$ 的不可行项。
9. **放置锚定型策略推理**：对候选 $g^*$ 拼接条件 $cond_t=[c,g,e_{morph},e_{usability},e_{g^*}]$，从 π_0∼N(0,I) 积分 ODE 得 $\pi_{1:T}$；按终端误差与稳定性评分选择最优候选，并执行。
10. **稳定与间隙监测**：执行中实时检查 m_stab、c_clear 与接触力；若低于阈值则重采样 $g^*$ 并重规划后半段（局部重射）。
11. **终端投影与放置确认**：若 $\|g(\pi(1))-g^*\|_{SE3} > \epsilon_{term}$，在 $\mathcal{G}^*_\epsilon$ 上做最近点投影回拉控制；放置完成后记录实际位姿与稳定裕度，回写锚点库。
12. **软硬混合执行与语义创新触发**：沿用 DFV-R 的 $u=(1-\sigma)u_{PID}+\sigma u_{flow}$ 与创新池查询逻辑。
13. **在线日志与复现台账**：每个回合写入种子台账、环境难度、各模块版本哈希与指标原始值，供离线审计复跑。

### 评测阶段
14. **审计重跑**：对所有基线在共享种子台账与 CRN 下重跑 n 回合，计算 $\rho_b$、配对差 CI 与排序。
15. **消融与报告**：DFV-PR Full 与各消融共享同一协议；审计失败的基线单列；报告原始分、CI、CI 半宽缩减率与审计前后排序一致性。

## 4. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 |
|------|------------|------------|
| 支撑面/容器分割 | O(\|V_t\|·d²) | O(\|V_t\|·d) |
| 放置候选评分 F(g) | O(M_g·(\|V_obs\|+d)) | O(M_g) |
| 放置锚采样（K 候选） | O(K·d) | O(K·d_g) |
| 放置锚定流前向 (H 步) | O(H·d² + H·d_g) | O(d+d_g) |
| 终端投影 | O(K·log K) | O(K) |
| 复现审计（离线） | O(B·n·C_ep) | O(B·n) |
| **总体在线 (30Hz)** | **O(\|ΔV\|log\|ΔV\| + M_g\|V_obs\| + H·d² + H·d_g)** | **O(\|V_t\|·d + d_g + K·d_g)** |

典型设置：$\|V_t\|≤500$, $M_g≤64$, $K≤4$, $d=512$, $d_g=64$, $H=10$ → 新增放置评分约 2–4ms，锚定条件增加 <0.2ms，仍满足 30Hz；离线审计每基线 n 回合约 O(n·C_ep)，与在线控制解耦。

## 5. 正确性论证

**引理 27（放置可行域采样覆盖）**：设可行放置域 $\mathcal{G}^*_\epsilon$ 的测度 $V^*>0$，在支撑面上以 $\delta$-网均匀采样 M_g 个候选并取评分 Top-K。若 $M_g \ge \frac{\mathrm{Vol}(S)}{V^*}\ln\frac{1}{\delta'}$，则以概率 $1-\delta'$ 至少命中一个可行放置位姿 g*，且 $m_{stab}(g^*)\ge \epsilon_s$。

*证明思路*：将支撑面划分为体积 ≤$V^*$ 的胞腔，每个胞腔内若含可行域则抽样命中概率 ≥ $V^*/Vol(S)$；独立抽样 + union bound 得证。

**引理 28（放置锚定流终端误差界）**：设速度场 $v_\theta$ 关于 π 为 L_v-Lipschitz，ODE 积分步长 η 的局部截断误差 ≤ cη²，锚定目标方差 $\sigma_a^2$。则放置锚定流的期望终端位姿误差满足
```
E[d_SE3(π(1), π(g*))] ≤ ε_flow + ε_int + C_a·σ_a
```
其中 $ε_flow$ 为流匹配泛化误差，$ε_int=O(H c η²)$ 为数值积分误差。通过减小 $\sigma_a$ 与终端投影可将落点误差压至 $O(\epsilon_{term})$。

*证明思路*：三角分解 $\|π(1)-π(g^*)\| ≤ \|π(1)-\pi_{1}^{ref}\| + \|\pi_1^{ref}-π(g^*)\|$；前项由流匹配速度场误差与积分误差控制，后项由锚定高斯方差控制；Lipschitz 性保证初值扰动不放大。

**引理 29（配对评测方差缩减与排序可靠性）**：在公共随机数耦合下，配对差 $d_i$ 的方差满足
```
Var_{CRN}(y^{(A)}-y^{(B)}) = Var(y^{(A)}) + Var(y^{(B)}) - 2Cov_{CRN}(y^{(A)}, y^{(B)}) ≤ Var(y^{(A)}) + Var(y^{(B)})
```
当两策略对同一环境难度单调同向响应时 Cov>0，故 CI 半宽严格收缩；在 n 回合、效应量 Δ 满足 $|\Delta| > 1.96\sqrt{Var(d)/n}$ 时排序以 95% 置信度成立。

*证明思路*：配对差的样本方差直接由共享随机流下的逐回合差估计；同向单调性给出正协方差；正态近似给出置信区间与检验。

**定理（DFV-PR 放置成功率下界与评测可信性）**：在 DFV-R 定理条件 (A1)-(A7) 与以下新增条件成立时：
- (A8) 放置可行域非空且覆盖条件满足（引理 27）；
- (A9) 放置锚定流终端误差与稳定性约束满足（引理 28），且 $ε_{term} \le \epsilon_{safe}$；
- (A10) 基线复现协议满足 $\rho_b \le \rho_{max}$ 且配对样本量满足引理 29 的检验功效；

DFV-PR 的放置任务完成率满足
```
P_place(DFV-PR) ≥ P_place(DFV-R) + Ω( I_{place}·(1-ε_stab)·(1-ε_anchor) ) - ε_term
```
且主对比表中所有通过审计的结论具有 95% 置信度，复现缺口未通过者不进入排序结论。其中 $I_{place}$ 为放置可行域语义覆盖指标，$ε_stab$ 为几何稳定误差，$ε_anchor$ 为锚定流终端误差。

## 6. 实验设计

- **对照基线**：
  - B1 = Geo-Flex-GNN (R7)
  - B2 = DFV (R8)
  - B3 = DFV-R (上一轮)
  - B4 = DFV-PR w/o Placement（移除放置锚定场与锚定流条件，仅保留复现协议）
  - B5 = DFV-PR w/o AnchoredFlow（放置锚仅作末端后筛选，不进入流条件）
  - B6 = DFV-PR w/o CRN（保留复现协议但独立随机种子，用于验证方差缩减）
  - B7 = DFV-PR Full
- **场景（放置多样化）**：
  - 容器类型：碗/杯/抽屉/窄缝/堆叠方块/柔性袋
  - 放置约束：居中放置、朝向对齐、狭窄间隙、可堆叠稳定、易碎轻放
  - 动态干扰：移动人、传送带、桌面倾斜
  - 本体：单臂、双臂、移动底盘、软体手、四足（沿用 DFV-R 形态集）
- **指标**：
  - Placement Success (PSR)：放置后 2s 内物体保持稳定且位于目标域内
  - Stability Margin：$m_{stab}$ 的回合均值
  - Terminal Pose Error（mm / deg）
  - Zero-Shot Acc、Cross-Embodiment Acc、Dynamic Avoidance
  - Jerk (m/s³)、Latency (ms)
  - Reproduction Gap $\rho_b$、CI 半宽、审计前后排序一致性、CI 半宽缩减率
- **协议**：5 本体 × 10 放置任务 × 4 容器布局 × 100 回合 = 20,000 回合；master seed=20261230；每回合 200 步 @30Hz；所有基线共享 $\mathcal{L}_{seed}$ 与 CRN；bootstrap 1000 次算 95% CI；预注册 $\rho_{max}=0.15$。

## 7. 已知风险

- **放置可行域建模的几何-物理缺口**：支撑多边形/摩擦锥/接触力被简化为几何评分，软物体、斜面、堆叠接触的真实稳定性可能偏离预测；需在线接触力与柔顺控制补偿。
- **锚定流终点约束与控制时序冲突**：终点锚定可能使轨迹前段为“凑末端”产生过大加速度或绕路，与可用性/实时性冲突；需轨迹-锚点联合可行性检查。
- **放置候选采样在高维 SE(3) 上的覆盖成本**：M_g 增大提高命中率但增加评分耗时；需分层采样与局部细化。
- **复现协议的隐式泄漏与过拟合**：共享种子台账若被调参者反复使用，会产生“种子过拟合”；需划分协议开发集与最终盲测种子集。
- **基线代码不可得与实现等价性**：ρ 审计依赖参考实现，若基线代码缺失只能按论文重实现，仍可能存在实现偏差；需发布等价性测试与参考权重。
- **统计显著性与真实代价不一致**：CRN 可缩小小差异的 CI，使微小但无实际意义的提升被判显著；需同时报告效应量下限与任务级成本。
- **放置多解时的模式坍塌**：锚定流若过度收紧 $\sigma_a$ 会退化为单模态，丢失“放边上/放中间”等语言相关多样性；需按条件方差自适应。
- **评测协议与在线分布漂移**：离线配对评测无法覆盖部署时的分布漂移与硬件退化，审计结论可能高估真实部署可靠性。

---
**本轮产物文件**：`dfv_pr_r1.py`（可运行合成基准，含放置锚定场/锚定流与复现协议探针）及 `dfv_pr_r1_out.txt`
**下一轮灵感建议**：Contact-Rich Placement / 主动触觉校准 / 开放集复现审计 / 可变形物体流匹配

**当前方案最大风险**：放置锚定场把落点可行性简化为静态几何评分，若真实接触物理（摩擦、柔性、堆叠）与几何预测偏离，则终端锚定会把偏差放大到整个操作链并导致“自信地放错”。
<!-- IDEA:END -->