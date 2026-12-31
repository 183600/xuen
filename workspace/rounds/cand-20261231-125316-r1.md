# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- ARTIFACT:START -->
# 产物区 · 本轮设计产物（DTMC，承接 MVG-Sitdown）

## 0. 整体架构

```
┌─────────────────────────────────────────────────────────────────────────┐
│  OFFLINE（承接 MVG-Sitdown + D-SKILL/ENDURE）                               │
│  1. SGM-Pretrain: 4 路视觉 + 30Hz EE → 3D 语义锚点 (MVG-Sitdown 复用)         │
│  2. DT-Skill: 接触事件分段 → 跨任务灵巧原语库 (insert/twist/pour/fold/zip)   │
│      - 任务无关嵌入 φ_m (对比学习), 阻抗参数 ψ_m, 操作流形 M_m                  │
│  3. Kinematic Ground: 关节限/碰撞/可达性滤镜 (MVG-Sitdown 复用)                │
└───────────────────────────────────────────────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────────────────┐
│  ON-LINE 推理                                                              │
│  1. MultiViewFusion + SemanticGrounding → 锚点 F_o (MVG-Sitdown 复用)        │
│  2. DT-Skill Select: 指令 ℓ + F_o → 原语 σ* (迁移学习检索 + 少样本适配)        │
│  3. DT-Motion: 操作空间阻抗控制 (位置伺服 ↔ 力/阻抗伺服，接触开关)            │
│  4. DT-Exec: 在 F_o 下沿功能轴展开灵巧轨迹，ENDURE critic + 接触代理判定进度│
│  5. FrameGuard-Kinematic + 接触回退：力过大回退、软化阻抗、重新落地            │
└───────────────────────────┬─────────────────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────────────────┐
│  ACTION OUTPUT                                                             │
│  关节力矩 τ_t（操作空间阻抗控制）+ 可选 6D 末端位姿 + 夹爪状态                │
└───────────────────────────────────────────────────────────────────────────┘
```

---

## 1. 符号定义（新增；承接 MVG-Sitdown 表）

| 符号 | 定义 | 备注 |
|---|---|---|
| $\mathcal{L}=\{\sigma_m\}_{m=1}^{M}$ | 跨任务灵巧技能库 | $M$ 个原语（insert/twist/pour/fold/zip/slide/press） |
| $\sigma_m=(\phi_m,\psi_m,\mathcal{M}_m)$ | 第 $m$ 个技能 | 见下表拆分 |
| $\phi_m\in\mathbb{R}^{d}$ | 任务无关技能嵌入 | 迁移学习对比学习产出 |
| $\psi_m=(K_p,K_d,M_d,D_d,F_{\text{th}})$ | 阻抗参数与接触阈值 | 每原语预设，运行时自适应 |
| $\mathcal{M}_m\subset SE(3)$ | 操作约束流形 | 插入沿 $z_f$ 线、旋转绕 $z_f$ 转等 |
| $\sigma^*=\arg\max_m\text{sim}(\text{Emb}(\ell),\phi_m)$ | 语言驱动的技能选择 | 迁移检索 |
| $x, x_d\in\mathbb{R}^3$ / $R,R_d\in SO(3)$ | 末端位置/姿态与期望 | 操作空间 |
| $J(q)\in\mathbb{R}^{6\times n}$ | 末端雅可比 | $n=7$ (G1 单臂) |
| $\tau\in\mathbb{R}^{n}$ | 关节力矩 | DT-Motion 输出，取代纯位置指令 |
| $F_{\text{ext}}\in\mathbb{R}^{6}$ | 末端外力/力矩 | $J^{-\top}\tau_{\text{cur}}$ 电流代理（G1 无力传感器，置信度中） |
| $\tau_f, F_{\max}$ | 接触检测阈值 / 最大允许力 | 原语 $\psi_m$ 中 $F_{\text{th}}$ |
| $\text{mode}\in\{\text{pos},\text{imp},\text{retreat}\}$ | 控制模式 | 位置伺服 / 阻抗伺服 / 回退 |
| $p_t=\text{ProgressCritic}\oplus\mathbb{1}[\|F_{\text{ext}}\|>\tau_f]$ | 进度判定 | 承接 ENDURE critic，并入接触代理 |

---

## 2. 关键算法步骤

### 2.1 DT-Skill：跨任务灵巧技能库构建（离线；迁移学习）

**输入**：33k 演示（4 路图像 + 本体状态 + 关节电流），D-SKILL 片段边界。

**输出**：技能库 $\mathcal{L}=\{\sigma_m\}$。

**步骤**：

1. **接触事件分段**：在每条演示上检测接触事件——夹爪命令-宽度差突变、关节电流 $\tau_{\text{cur}}$ 突变、末端位置跟踪残差 $\|\tilde{x}\|$ 突变。以这些事件为边界做细粒度分段（比 D-SKILL 更细，聚焦接触相位）。

2. **跨任务聚类**：对每段接触相位提取特征（末端速度方向、功能轴对齐度、力/位置比、接触持续时长），在 32 任务间聚类，对齐到种子原语 $\{\text{insert},\text{twist},\text{pour},\text{fold},\text{zip},\text{slide},\text{press}\}$，形成共享词表（承接 D-SKILL 共享词表，不新增任务专家）。

3. **任务无关嵌入 $\phi_m$**：用对比学习（InfoNCE）训练技能编码器，使同原语不同任务的段落嵌入拉近，不同原语推远。$\phi_m=\text{MeanPool}(\text{Encoder}(\text{段落段 }))$。

4. **阻抗参数 $\psi_m$ 与流形 $\mathcal{M}_m$**：每原语预设阻抗刚度与接触阈值（如 insert：高 $K_p$ 沿 $z_f$、低 $K_p$ 沿 $x_f,y_f$；twist：绕 $z_f$ 转动阻抗）；$\mathcal{M}_m$ 定义允许的运动流形（线/面/旋转）。

5. **复用锚点**：每技能段关联 MVG-Sitdown 的语义锚点 $F_o$，建立 $\sigma_m \leftrightarrow F_o$ 映射，在线检索时直接落地。

### 2.2 DT-Skill Select：在线技能检索与少样本适配（迁移学习）

**输入**：语言指令 $\ell$，锚点 $F_o$（来自 MVG-Sitdown），技能库 $\mathcal{L}$。

**输出**：选定技能 $\hat{\sigma}^*$ 及其适配后参数。

**步骤**：

1. **语言-技能相似度**：$s_m=\text{sim}(\text{Emb}_{\text{lang}}(\ell),\phi_m)$，$\sigma^*=\arg\max_m s_m$。

2. **锚点一致性过滤**：仅保留 $\mathcal{M}_m$ 与 $F_o$ 功能轴 $z_f$ 兼容的候选（如 insert 要求 $z_f$ 为插入轴），剔除不兼容原语。

3. **少样本适配 $\text{Adapt}$**：若当前任务在 held-out 五轴泛化中偏移大，用当前 episode 的前 $k$ 步（$k\le 3$）微调末端偏置 $\Delta o$ 与阻抗刚度 $\Delta K_p$，保持 $\phi_m$ 冻结（仅适配少量参数，体现迁移）。

4. **输出**：$\hat{\sigma}^*=(\phi_{m^*},\psi_{m^*}+\Delta\psi,\mathcal{M}_{m^*},\Delta o)$。

### 2.3 DT-Motion：操作空间阻抗运动控制（运动控制）

**输入**：期望末端轨迹 $x_d(t)$（由 $\hat{\sigma}^*$ 的 $\mathcal{M}_{m^*}$ 在 $F_o$ 下生成），当前状态 $(q,\dot{q})$，关节电流 $\tau_{\text{cur}}$。

**输出**：关节力矩 $\tau$。

**步骤**：

1. **正向运动学与雅可比**：$x=\text{FK}(q)$，$J=J(q)$。

2. **外力估计**：$F_{\text{ext}}=J^{-\top}(q)\,\tau_{\text{cur}}$（6D 外力/力矩，电流代理）。

3. **模式判定**：
   - $\|F_{\text{ext}}\|<\tau_f \land \|\tilde{x}\|>\tau_x \to \text{pos}$（位置伺服，快速接近）；
   - $\|F_{\text{ext}}\|\ge\tau_f \to \text{imp}$（阻抗/力伺服，柔顺接触）；
   - $\|F_{\text{ext}}\|>F_{\max}\to\text{retreat}$（沟 $-z_f$ 回退）。

4. **力矩合成**：
   $$
   \tau = J^\top\Big[K_p\tilde{x}+K_d\dot{\tilde{x}}+F_{\text{imp}}\Big]+\tau_g(q)+\tau_{\text{null}}
   $$
   $$
   F_{\text{imp}}=M_d(\ddot{x}_d-\ddot{x})+D_d(\dot{x}_d-\dot{x})+K_d(x_d-x)-F_{\text{ext}}
   $$
   各模式下 $(K_p,K_d,M_d,D_d)$ 取 $\psi_{m^*}$，retreat 时 $K_p\to0$、沿 $-z_f$ 位移。

5. **力矩饱和与空投影**：$\tau\leftarrow\text{clip}(\tau,\tau_{\min},\tau_{\max})$，$\tau_{\text{null}}$ 在零空间保持姿态/避开关节限（承接 MVG-Sitdown $\mathcal{Q}$）。

### 2.4 DT-Exec：锚点相对灵巧操作执行与进度判定

**输入**：锚点 $F_o$，选定技能 $\hat{\sigma}^*$，当前观测。

**输出**：$x_d(t)$ 轨迹、进度 $p_t$、模式切换信号。

**步骤**：

1. **流形轨迹生成**：在 $F_o$ 下按 $\mathcal{M}_{m^*}$ 生成 $x_d(s)$：
   - insert/twist：$x_d(s)=o^*+s\cdot z_f$，$s\in[0,s_{\max}]$（插入深度）；
   - pour：绕 $x_f$ 或 $y_f$ 旋转角 $\alpha(s)$；
   - fold/zip：沿槽轴滑动 $s$。

2. **进度判定**：$p_t=\text{ProgressCritic}(o_{\le t},s)\oplus\mathbb{1}[\|F_{\text{ext}}\|>\tau_f\land\text{持续}>\delta t]$（承接 ENDURE critic，并入接触确认）。

3. **完成与切换**：$p_t\ge\eta_s$ 连续 $m$ 帧 → 结束当前技能，ENDURE 编排器选下一技能；接触力持续超标 → 触发 FrameGuard 回退并重落地。

### 2.5 FrameGuard-DTMC（接触感知的动态监控）

- 接触前：$F_o$ 固定，视觉残差 $>\tau_r$ 触发重锚（MVG-Sitdown 复用）。
- 接触中：以 $F_{\text{ext}}$ 代理修正 $x_d$ 沿接触流形微调；力 $>F_{\max}$ 即退回 retreat 模式，沟 $-z_f$ 后重试，阻抗软化 $\times 0.5$。
- 被抓/操作物：$F_{\text{held}}(t)=F_o\oplus\text{Offset}_{\text{skill}}$，放置时切回目标槽位。

---

## 3. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| DT-Skill (离线) | $O(N_{\text{seg}}\cdot d + M^2 d)$ | $O(M d)$ | 聚类与对比学习，离线一次 |
| DT-Skill Select | $O(M d)$ | $O(d)$ | 在线 $M\le 10$，可忽略 |
| DT-Motion (每步) | $O(n^3)$ | $O(n^2)$ | $n=7$，雅可比伪逆 $O(n^3)$，< 1 ms |
| DT-Exec + FrameGuard | $O(T)$ | $O(1)$ | 实时 |
| MVG-Sitdown 前端 | 见上轮 | 见上轮 | 复用，不增加在线开销 |

**总在线时延**：DT-Motion < 1 ms/步，DT-Skill Select < 2 ms，整体远低于 180s/任务与 1s 推理预算；不增加模型推理轮次（承接 ENDURE 缓存技巧，同一观测复用）。

---

## 4. 正确性论证

**命题 1（技能选择一致性）**：若语言嵌入 $\text{Emb}_{\text{lang}}$ 对同原语指令相似度 $>\gamma$，且锚点一致性过滤正确，则选定技能 $\sigma^*$ 与指令意图匹配概率 $P(\text{match})\ge \gamma\cdot P(\text{anchor-consistent})$。

**命题 2（阻抗控制稳定性）**：在 $\text{imp}$ 模式下，若 $M_d,D_d,K_d\succ0$ 且 $F_{\text{ext}}$ 有界，则闭环位置误差 $\tilde{x}$ 均匀最终有界，$\|\tilde{x}\|\le \|F_{\text{ext}}\|/\lambda_{\min}(K_d)$（标准阻抗控制 Lyapunov 结论）。

**命题 3（接触回退收敛）**：retreat 模式沿 $-z_f$ 位移并软化阻抗，接触力单调递减（刚性环境下），在有限步内回到 $\|F_{\text{ext}}\|<\tau_f$ 后可重新尝试；重试次数上界 $N_{\max}$ 由 ENDURE 剩余时间 $B_t$ 限定，避免无限循环。

**命题 4（与 MVG-Sitdown 兼容）**：DT-Motion 输出的 $\tau$ 通过正向运动学对应的末端轨迹 $x(t)$ 满足 MVG-Sitdown 的运动学可行性 $\mathcal{Q}(q)$（空投影 $\tau_{\text{null}}$ 显式保持），因此不破坏上轮已证的可达性与碰撞约束。

---

## 5. 已知风险

| 风险 | 触发条件 | 缓解措施 |
|---|---|---|
| G1 无力/触觉传感器 | $F_{\text{ext}}=J^{-\top}\tau_{\text{cur}}$ 受摩擦/回差/传动损耗偏差，接触检测误判 | 电流代理 + 位置跟踪残差 $\|\tilde{x}\|$ 双重确认；保守设 $\tau_f$；接触后以位置残差为主 |
| 阻抗参数不匹配 | 未见任务/未见物体刚度不同，预设 $\psi_m$ 过硬导致挤压或过软导致滑移 | 运行时按接触力幅值自适应软化；少样本适配 $\Delta\psi$；保守初始刚度 |
| 技能库覆盖空隙 | 某任务（如 FoldTowel 柔性物体）无对应刚体原语 | 回退到 MVG-Sitdown 纯位置轨迹；标记为「非接触任务」跳过 DT-Motion |
| 迁移负迁移 | 相似指令映射到错误原语（如 pour vs insert） | 锚点一致性过滤硬约束；相似度低于阈值时回退整任务 VLA |
| 电流噪声导致频繁模式切换 | $\tau_{\text{cur}}$ 高频抖动触发 pos↔imp 切换 | 对 $F_{\text{ext}}$ 做滑动窗口平滑（承接 Unitree 四抽头加权）；加模式迟滞 |

---

## 6. 与旧轮的复用（承接而非推翻）

| 旧轮组件 | 本轮复用方式 |
|---|---|
| MVG-Sitdown (本轮前身) | 3D 语义锚点 $F_o$、运动学可行性 $\mathcal{Q}$、FrameGuard 作为 DTMC 的基础层 |
| D-SKILL 共享词表 | 灵巧原语词表的种子（insert/twist/... 映射到 reach/grasp/place 之上的接触细分） |
| ENDURE 进度 critic | DT-Exec 进度判定的基础 $p_t$，并入接触代理 |
| LATENT-PLAN VIT | DT-Skill 段落特征编码器的骨干网络 |
| PACE-32 接口/LEDT | 动作输出从 6D 位姿扩展为 关节力矩 $\tau$，需 LEDT 契约测试覆盖力矩通道 |
| Unitree IK / xr_teleoperate 平滑 | 正向运动学、雅可比、关节限、滑动平滑（四抽头）直接复用 |

---

## 7. 下轮计划

1. 在 33k 演示上构建 DT-Skill 离线原型，测量跨任务原语聚类纯度与 $\phi_m$ 对比损失。
2. 单任务真机（HangCup/PlugInEthernet/Unlock）验证 DT-Motion 阻抗控制 vs 纯位置控制的成功率与接触力。
3. 在 5 个接触密集任务上跑 DTMC 端到端，消融：(a) 无迁移（每任务独立）、(b) 无阻抗（纯位置）、(c) 完整 DTMC。
4. LEDT 契约测试新增关节力矩输出通道，确保 8 路并发下力矩指令不串状态。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 本轮（灵感词：迁移学习 / 运动控制 / 灵巧操作）

> 检索日期：2026-12-31。本轮承接上轮 MVG-Sitdown（多视角视觉 + 场景语义落地 + 运动学一致轨迹）。不推翻 MVG-Sitdown，只在其之上叠加与三个新灵感词直接相关的层：**跨任务灵巧技能迁移（DT-Skill）、触觉/力反馈的操作空间运动控制（DT-Motion）、以及基于语义锚点的灵巧操作执行器（DT-Exec）**。三者合称 DTMC（Dexterous Transfer Motion-Control）。所有外部事实给出链接，存疑处标注置信度。

## 0. 一句话判断

**最值得押注：DTMC——在 MVG-Sitdown 的 3D 语义锚点与运动学可行轨迹之上，叠加跨任务灵巧技能库（迁移学习）与操作空间阻抗运动控制（运动控制），把「到哪里去」的问题扩展为「以什么力/姿态灵巧操作」的闭环，专门攻克 32 任务中接触密集的拉链、解锁、插拔、倾倒、折叠类任务。** MVG-Sitdown 解决几何可达，DTMC 解决接触可控与技能复用。

---

## 1. 思考过程（可审计摘要）

### 1.1 先看问题：为什么 MVG-Sitdown 仍会在灵巧操作上崩溃？

MVG-Sitdown 的输出是锚点坐标系下的 6D 末端目标位姿 $E^{\text{target}} = F_o \cdot K^*$ 及其运动学可行性。这对 HangCup、StackBowls 等「抓取→放置」任务足够，但对以下任务失效：

- **接触丰富**：ZipUp（拉链咬合）、Unlock（钥匙转动）、PlugInEthernet（插口对正与插入力）、PourOutMedicine（倾倒流体）、SyringeWaterTransfer（注射器活塞）等任务，末端位姿到位不代表任务完成，必须控制**接触力、沿制约流形的滑动、力/位置混合**。
- **跨任务技能复用差**：32 任务中大量技能同构（插入插口 ≈ 插拔网线 ≈ 插入 USB；倾倒药水 ≈ 倒注注射器；转动旋钮 ≈ 绕轴旋转）。若每个任务独立学，样本效率低，未见任务泛化差。
- **运动控制粗糙**：现有方案以位置/速度开环追踪，缺乏力反馈闭环，遇到刚性接触易产生振荡或挤压损坏（G1 无直接力/触觉，只能电流/位置代理）。

结论：MVG-Sitdown 只解决「几何落地 + 运动学可行」，还需一层「技能迁移 + 接触运动控制」才能覆盖灵巧操作任务。

### 1.2 三个新灵感词的缺口

- **迁移学习**：建立跨 32 任务的任务无关灵巧技能嵌入，使同类技能（insert/twist/pour/fold/zip）在任务间迁移，少样本适配未见任务；承接 D-SKILL 共享词表与 ENDURE 进度 critic。
- **运动控制**：由纯位置跟踪改为操作空间（operational space）阻抗/力位混合控制，在接触前位置伺服、接触后力伺服，保持柔顺；用 G1 的关节电流作为外力代理（G1 无力传感器，置信度中）。
- **灵巧操作**：以语义锚点 $F_o$ 为操作原点，沿功能主轴 $z_f$ 做受控滑动/旋转/倾倒，而非单点到达；输出联合力矩而非仅 6D 位姿。

### 1.3 创意生成（在 MVG-Sitdown 基础上改进，不推翻）

1. **DT-Skill：跨任务灵巧技能库（迁移学习层）**
   - 从 33k 演示中按接触事件（夹爪 stall、电流突变、末端接触代理）分段，聚类出跨任务共享灵巧原语：`insert`, `twist`, `pour`, `fold`, `zip`, `slide`, `press`。
   - 每个原语学一个任务无关嵌入 $\phi_m \in \mathbb{R}^d$（对比学习，拉近同原语不同任务、推远不同原语），建立技能库 $\mathcal{L}$。
   - 在线推理：语言指令 $\ell$ 与锚点 $F_o$ 共同检索原语 $\sigma^* = \arg\max_m \text{sim}(\text{Emb}(\ell), \phi_m)$，再做少量步适配（微调末端偏置与阻抗参数）。

2. **DT-Motion：操作空间阻抗运动控制（运动控制层）**
   - 末端任务空间位置误差 $\tilde{x} = x_d - x$；接触前用 PD 位置伺服；检测到接触（电流/位置跟踪误差突变）后切换到阻抗控制：
     $$
     \tau = J^\top\left[K_p\tilde{x} + K_d\dot{\tilde{x}} + F_{\text{imp}}\right] + \tau_g + \tau_{\text{null}}, \quad F_{\text{imp}} = M_d(\ddot{x}_d - \ddot{x}) + D_d(\dot{x}_d - \dot{x}) + K_d(x_d - x) - F_{\text{ext}}
     $$
   - 外力 $F_{\text{ext}}$ 由关节电流映射到末端空间：$F_{\text{ext}} = J^{-\top}\tau_{\text{current}}$（置信度中，G1 无力传感器）。
   - 空间阻抗参数按原语 $\sigma_m$ 的 $\psi_m$ 预设，运行时按接触力幅值自适应软化。

3. **DT-Exec：基于语义锚点的灵巧操作执行器**
   - 技能执行在锚点坐标系 $F_o$ 下展开：目标不是静态 $E^{\text{target}}$，而是沿功能轴 $z_f$ 的轨迹 $x(s) = o^* + s\cdot z_f$（插入深度 $s$、旋转角 $\theta$、倾倒角度 $\alpha$），由原语 $\sigma_m$ 的参数空间决定。
   - 进度由 ENDURE critic + 接触代理共同判定：$p_t = \text{ProgressCritic} \oplus \mathbb{1}[\text{接触力持续} > \tau_f]$。
   - 失败恢复：接触力过大时沟 $-z_f$ 回退并重试；阻抗参数软化后再接触。

### 1.4 形式化定义

承接 MVG-Sitdown 符号，新增：

- 技能库 $\mathcal{L} = \{\sigma_m\}_{m=1}^M$，$\sigma_m = (\phi_m, \psi_m, \mathcal{M}_m)$
  - $\phi_m \in \mathbb{R}^d$：任务无关技能嵌入（迁移学习产出）
  - $\psi_m = (K_p, K_d, M_d, D_d, F_{\text{th}})$：阻抗参数与接触阈值
  - $\mathcal{M}_m \subset SE(3)$：操作流形（如插入沿 $z_f$ 线、旋转绕 $z_f$ 转）

- 技能选择与迁移：
  $$
  \sigma^* = \arg\max_{m}\;\text{sim}\!\left(\text{Emb}_{\text{lang}}(\ell),\;\phi_m\right),\quad
  \hat{\sigma}^* = \text{Adapt}(\sigma^*,\, o^*,\, \text{少量演示})
  $$

- 操作空间运动控制（末端位置 $x$，期望 $x_d$）：
  $$
  \tau = J^\top(q)\Big[K_p(x_d-x) + K_d(\dot{x}_d-\dot{x}) + F_{\text{imp}}\Big] + \tau_g(q) + \tau_{\text{null}}
  $$
  $$
  F_{\text{imp}} = M_d(\ddot{x}_d-\ddot{x}) + D_d(\dot{x}_d-\dot{x}) + K_d(x_d-x) - F_{\text{ext}},\quad
  F_{\text{ext}} = J^{-\top}(q)\,\tau_{\text{cur}}
  $$

- 接触模式开关：
  $$
  \text{mode} = 
  \begin{cases}
  \text{位置伺服}, & \|F_{\text{ext}}\| < \tau_f \land \|\tilde{x}\| > \tau_x\\
  \text{阻抗/力伺服}, & \|F_{\text{ext}}\| \ge \tau_f\\
  \text{回退重试}, & \|F_{\text{ext}}\| > F_{\max}
  \end{cases}
  $$

- 整体目标（保留 MVG-Sitdown 运动学项，新增接触项）：
  $$
  \min_{q_{0:T}} \sum_t \Big[\|x_t - x_d(t)\|_{W_x}^2 + \|q_t - q_{\text{ref}}\|_{W_q}^2 + \lambda_f \|F_{\text{ext},t} - F_d(t)\|^2\Big]
  \quad \text{s.t.}\;\mathcal{Q}(q_t),\;\tau_{\min}\le\tau_t\le\tau_{\max}
  $$

---

## 2. 当前最大风险

**G1 无直接力/触觉传感器**：$F_{\text{ext}}$ 经关节电流映射存在摩擦、齿轮回差与传动损耗带来的系统性偏差，接触检测与阻抗控制的基准不准，可能导致误判接触或过度挤压；必须以电流代理 + 位置跟踪残差双重确认，并保守设定接触阈值。
<!-- IDEA:END -->

## 0. 本轮产物概览

本轮（UniBot 世界挑战赛，灵感词：需求洞察 / 演示方案 / 续航能力）输出四类产物：

1. **证据台账**：规则、接口、数据、榜单快照、公开团队实践与物理续航约束；
2. **问题形式化**：32 任务通才策略在 180 秒、单模型、五类泛化轴、自托管推理下的优化目标；
3. **旗舰方案 PACE-32**：U1 D-SKILL（演示驱动的共享子技能与进度编译器）+ U2 ENDURE（时限感知运行时），配套 U5 LEDT（本地评测数字孪生）；
4. **验证与路线图**：离线/回放/单任务真机/全量评测门禁、消融矩阵、12 周计划与风险登记。

> 说明：本题按新赛道第 1 轮重新立项，不继承旧 R7-CFV-SR 的定义与编号。所有外部信息检索日期均为 2026-12-31；对无法在官方实时页面复核的数字明确标注置信度。

---

## 1. 证据台账

### 1.1 赛制、接口与数据

| 事实 | 数值/细节 | 来源 | 置信度/备注 |
|---|---|---|---|
| 赛题与赛道 | 32 个桌面操作任务；仅多任务通才模型赛道；单一模型完成全部 32 任务，禁止按任务混用多个模型；架构不限；单任务测试通道不计分 | 规则手册（中/英） | 高；官方文档 |
| 评测次数与泛化 | 每任务 10 次；五类泛化各 2 次：位置 / 干扰物 / 桌面背景 / 未见物品 / 人为干扰 | 规则手册 | 高 |
| 时间与排序 | 单次最大 180 秒，超时失败；按 32 任务平均成功率排序，其次平均步骤分，再按提交时间早者靠前 | 规则手册 | 高 |
| 部署与接口 | 选手自托管推理服务；官方通过远程 API 调用；官方提供 `unibot_submission` 模板与文档；在线推理需稳定 | 规则手册 + 官方提交仓库 | 高 |
| 接口形状 | 提交 policy 类提供 `metadata`、`get_action(obs)`、`reset()`；观测含 4 路相机（head stereo L/R、wrist L/R）与关节/末端状态等；可配置 resize、temporal stacking、action chunk length；评测器从连续端口起服、共享模型后端但状态隔离 | `unibot_submission` README 与公开摘要 | 中高；实现前需以最新模板复核字段名与端口 |
| 数据规模 | 32 任务集合；33,276 episodes；约 18.28M frames；官方口径约 32,000 episodes / 169 小时遥操作 | Hugging Face 集合与数据卡 | 中高；集合汇总口径，单任务卡如 HangCup 为 1043 episodes / 194,564 frames |
| 数据格式 | LeRobot v3.0；4 路相机 640×480×3、30fps、AV1；Apache-2.0 | 数据卡/`meta/info.json` | 高 |
| 任务清单 | HangCup, ArrangePlates, ArrangeTestTubes, ZipUp, ColorArrangement, Unlock, DisconnectEthernet, ConveyorSorting, FruitCollection, FoldTowel, OrganizeBookshelf, FruitSorting, SpellRobot, OrganizePencilCase, OrganizeStationery, StackBowls, StoreCups, OrganizeTools, PackDoll, PackBag, PackPhone, StoreEarphones, StorePaddle, PaperCupStacking, PickOutBatteries, ToolboxStorage, PlugCharger, SyringeWaterTransfer, PlugInEthernet, PlacePhotoFrame, RemovePinnedNote, PourOutMedicine | 赛事页/规则 | 高；32 项 |
| 步骤分细则 | 官方称按执行情况计算步骤分并计入排名；每任务细则在任务介绍 wiki | 规则手册 + 任务 wiki | 低–中；本轮未读全 100 分细则，需下轮补齐 |

### 1.2 榜单与公开实践

| 事实 | 数值/细节 | 来源 | 置信度/备注 |
|---|---|---|---|
| 榜单快照 | 搜索索引摘录：#1 MolmoAct/DexHacker 29.7%（步骤分 39.0）；#2 WALLOSS/Generalist Robotics 28.5%；#3 DreamZero/World Model Lab 27.9% | 官方排行榜页（静态页显示 Coming Soon；名次来自搜索索引） | 低–中；实时页需 JS/登录，必须复核 |
| TabTabTab 成绩 | 自报平均成功率 31.6%、平均步骤分 52.1；32 任务中 19 个至少成功一次，其余 13 个展示最佳部分运行 | TabTabTab 博客（2026-12-18） | 中；自报，且博客口径与官方 10 次/任务需区分 |
| 评测规模 | 8 台 G1 并行约 4 小时；每台调用其远程推理；曾用 24 张 H20 服务 8 台（每条 lane：策略 2 张 + 编排器 1 张）；单次策略调用约 1 秒 | TabTabTab 博客 | 中高；自报但细节具体 |
| 模型组合 | FLUX 3 Action（7B WAM，开放权重）+ Qwen3.5-9B LoRA 编排器；编排器每 16 control ticks（约 0.5 秒）看相机并选择下一个子任务 | TabTabTab 博客 | 中高 |
| 训练成本 | FLUX 训练 128k steps；8×H100 约 21 天（508 小时，约 $6,700 spot）；18.3M frames / 约 667GB 视频；提交 81k checkpoint；最终只用真实演示，sim replay 增益未迁移到真机 | TabTabTab 博客 | 中；自报成本与配置 |
| 子任务提示消融 | 32 任务下：整任务提示 0/100 完成 ColorArrangement，子任务提示 31/100；10 任务下整任务 53/109 vs 子任务 16/99（不同 checkpoint，非严格同条件）；32 任务 FLUX+子任务在 ColorArrangement 达 1.00 | TabTabTab 博客 | 中高；注意 10 任务对照不完全对等 |
| 编排器瓶颈 | 选对下一步 93.7%；早期版本仅 17% 会离开已完成步骤（机器人会保持完成姿态超过一分钟），最终版 90%；策略每 32 步规划约 1 秒，但向评测器报 16 步，使机器人每 0.5 秒重问，FLUX 隔次运行、其余用缓存计划 | TabTabTab 博客 | 中高；重要工程技巧 |
| 抖动与平滑 | 策略指令方向反转率 61–69%，人类遥操 0.3–0.7%；真机仍有约 97% 净运动，因 Unitree 遥操/部署栈有四抽头加权移动平均（0.4,0.3,0.2,0.1）与 IK 平滑；仿真加回平滑后关节加速度从 979–1582 降到 310–489 deg/s² | TabTabTab 博客 + `xr_teleoperate` / `unitree_IL_lerobot` 代码 | 中高；代码可查，官方评测栈仍以实际为准 |
| 评测波动 | 相同 checkpoint/场景重复运行约 17% 场景成功/失败翻转；需要约 100 episodes 的冻结基准才能可靠区分约 12 个百分点差异 | TabTabTab 博客 | 中高；统计设计必须考虑 |
| 仿真差距 | 模型视角下真实帧与其同刻仿真回放余弦相似度 0.67，低于两个不同真实 episode 的 0.77；约一半差距来自相机位置 | TabTabTab 博客 | 中；单模型/单任务测量 |
| LLM agent | Agentic LLM 推理/思考时间过长，无法在 180 秒内完成真机任务，被放弃 | TabTabTab 博客 | 中高；定性结论 |
| 低成本基线 | `ezhoureal/lingbot-vla-v2-unibot-lora`：LingBot-VLA 2.0（约 6.3B，Qwen3-VL-4B + action expert MoE），LoRA rank 64（q/v/o），10k steps，单张 RTX 4090，val loss 0.085；约 0.35s/50-step chunk；含 UniBot 提交 wrapper | Hugging Face 模型卡 | 中；需实测复现 |
| 社区失败审计 | `palontologist/unibot-muscle-memory` 首交 `muscle-memory-17t` 为纯本体 17/32 部分完成；32 任务 Brain Router 每任务 3 阶段（approach / grasp&lift / place&release）；审计发现 10 个任务 supervisor 从未触发 close、9 个任务用分位数切阶段导致标签错误、13 个任务后两阶段无视觉；T06 ColorArrangement 7 次长跑 2×100、4×60、1×30 | GitHub `PROGRESS.md`（2026-12-22） | 中高；公开自报，可作负面证据 |
| 公开 live 数据 | 31 条真机飞行记录（frames + telemetry + MCAP + tools）已开源 | Hugging Face `found34-unibot-live-flights` | 中高 |

### 1.3 续航与运行条件

| 事实 | 数值/细节 | 来源 | 置信度/备注 |
|---|---|---|---|
| G1 电池 | 官方标称约 2 小时；9000mAh 快拆电池；54V 5A 充电 | Unitree G1 官网/支持页 | 中高；具体评测机配置/换电流程未在已读规则中说明 |
| 第三方实测 | 混合使用约 1 小时 49 分，站立约 2 小时 49 分 | 第三方评测（二手来源） | 低–中；仅作量级参考 |
| 执行器热约束 | 社区讨论称连续主动工作约 5–15 分钟后需 10–30 分钟冷却 | 社区来源（二手） | 低；需以真机/官方手册复核 |
| 评测节奏 | 8 台并行约 4 小时；按 32 任务×10 次×最长 180 秒估算，单台累计主动操作时间可达小时级，换电/充电/轮换不可避免 | TabTabTab + 规则推算 | 中；换电细节待核实 |
| 推理能耗 | 头部 8 路并发用 24×H20；若以 8×H100 训 FLUX 约 21 天，算力成本与电力成本必须计入方案可行性 | TabTabTab 博客 | 中；自报成本 |

> **外部数据规则**：规则明确提供官方 33k 演示，但未在已读章节说明是否允许额外外部数据（如 2026-09 Unitree 额外 Dex1 数据、HubEgo-100K、UnifoLM-WLA 预训练权重）。在未确认前，不把外部数据作为主方案前提，只列为 U4 的条件性增强。

---

## 2. 问题形式化

### 2.1 基本对象

- 任务集合 $\mathcal{T}=\{1,\dots,32\}$，每个任务 $\tau$ 的评测场景来自五类泛化 $g\in\{\text{pos},\text{distract},\text{bg},\text{unseen},\text{human}\}$，每类 2 次，共 10 次。
- 一条演示轨迹 $D_i=\{(o_t,a_t)\}_{t=0}^{T_i}$，其中 $o_t=(I^h_L,I^h_R,I^w_L,I^w_R,s_t)$ 为 4 路图像与本体状态（关节、夹爪宽度/命令、末端位姿等），$a_t$ 为动作/动作块。原始演示只有任务标签，没有步骤标签。
- 单任务时间预算 $T_{\max}=180$ 秒；一次运行的成功收益为 $y\in\{0,1\}$，步骤分为 $r_{\text{step}}\in[0,100]$（细则待补）。
- 策略 $\pi_\theta(a_{t:t+K-1}\mid o_{\le t}, c_t)$ 输出长度为 $K$ 的动作块；$c_t$ 为任务/子任务上下文。

### 2.2 D-SKILL 分段与共享技能

对每类任务演示做事件分段：

$$
\mathcal{S}(D_i)=\{(l_{ik},r_{ik},s_{ik})\}_{k=1}^{K_i},\qquad s_{ik}\in\mathcal{V}
$$

其中 $l,r$ 为片段起止，$\mathcal{V}$ 为跨 32 任务共享技能词表（初始种子如 reach、grasp、lift、transport、place、release、turn、insert、pour、fold，可由聚类与 VLM 约束标注扩展）。分段器使用可观测事件特征：

- 夹爪命令/宽度变化与 stall（闭合、持续夹持、释放）；
- 末端速度/高度/姿态变化、抬升事件；
- 双臂协调/物体位移代理（光流或分割变化）；
- 接触代理（夹爪宽度与命令差、位置误差、参考电流若可得）。

对新演示或在线观测，边界检测器给出候选边界；分类器将其映射到 $\mathcal{V}$。目标是在 held-out 演示上最大化边界 F1 与片段标签一致性。

### 2.3 进度 critic 与终止

对当前子任务 $s$，进度 critic 输出

$$
p_t = P_\phi(\text{子任务 }s\text{ 已完成}\mid o_{\le t}, s)\in[0,1]
$$

完成判定为 $\hat{y}_t=\mathbb{1}[p_t\ge \eta_s]$，并以连续多帧确认避免抖动。其监督来自 D-SKILL 片段边界（片段末端为正，起始/中段为负），在 held-out 任务上以 ECE 与完成时刻误差评估。下游使用方式：

- 作为编排器/策略的子任务切换信号（「何时换」），而非只做「下一步选什么」；
- 作为运行时时间预算估计与安全收尾依据。

### 2.4 运行时约束与目标

在线时刻 $t$ 的剩余时间为 $B_t=180-t$。运行时观测延迟历史 $\hat{\ell}$、动作块缓存年龄 $a_{\text{cache}}$、场景变化分数 $d_{\text{scene}}$（检测人为干扰/物体被移动）。优化目标可写为

$$
\max_{\pi,\text{exec}} \; \mathbb{E}\left[\sum_{\tau=1}^{32}\frac{1}{10}\sum_{j=1}^{10}\Big(y_{\tau j}+\lambda\, r_{\text{step},\tau j}\Big)\right]
\quad \text{s.t.}\quad t_{\text{episode}}\le 180,\; \ell_{p95}\le L_{\text{SLA}},\; \text{单通才系统}.
$$

其中 $\lambda$ 由排行榜「先成功率、后步骤分」的字典序近似为小权重；$L_{\text{SLA}}$ 由自托管服务与官方调用超时决定（目标 P95 端到端约 1 秒级，需按实测调整）。

### 2.5 时间预算估计

对当前子任务 $s$ 与进度 $p_t$，用历史片段时长分布估计剩余时间：

$$
\hat{T}_{\text{rem}}(t)=\big(1-p_t\big)\,\hat{\mu}_{s}+\hat{\sigma}_{s}
$$

若 $B_t<\hat{T}_{\text{rem}}(t)+m_{\text{safe}}$，ENDURE 触发：切换到「可完成的最后子步骤/安全收尾」、降低重规划频率或启用更快动作块；若 $d_{\text{scene}}$ 超过阈值或缓存过期，则立即作废缓存并重规划。

---

## 3. 旗舰架构 PACE-32

```
离线：33k 演示
  └─ D-SKILL：事件分段 → 共享技能词表 → 片段标签 → 进度 critic
         ├─ 训练/提示：子任务条件策略（单一通才底座）
         └─ 评测资产：冻结基准 + 失败分类

在线：观测（4 相机 + 本体）
  └─ ENDURE Executive
        ├─ 编排器/缓存：任务→下一共享技能
        ├─ 策略：子任务提示 → action chunk
        ├─ 进度 critic：p_t / 完成确认 → 切换
        ├─ Deadline Scheduler：剩余时间/延迟/缓存/干扰 → continue|replan|switch|fallback|finalize
        └─ 安全门控：夹爪 stall / 场景突变 / 超时前收尾
  └─ 动作 → 真机或 LEDT 回放
```

### 3.1 D-SKILL 算法步骤

```text
输入：32 任务演示 D（4 相机 + 本体状态 + 动作），可选小规模人工种子词表 V0
1. 预处理：统一 30fps、相机键顺序与分辨率；计算夹爪宽度/命令、
   末端速度/高度、关节速度、图像嵌入（降采样）与物体运动代理。
2. 事件检测：对每条轨迹检测夹爪 close/open/stall、抬升、释放、
   运输起止、接触异常候选边界；合并过短片段（<0.4s），去除抖动边界。
3. 片段切分：在每个候选边界处切分，得到片段集合；记录切分置信度。
4. 跨任务聚类：用片段视觉/运动/状态特征聚类；按 V0 种子对齐，
   形成共享技能词表 V（每个技能可有任务相关别名但共享底层提示模板）。
5. 约束标注：用 VLM 对小批代表片段生成候选标签，限制在 V 内；
   人工抽检高置信片段，纠正系统性错误（尤其接触密集任务）。
6. 训练进度 critic：以片段边界构造正负样本；轻量视觉编码器 +
   本体 MLP/时序头，输出完成概率；做温度校准与多帧确认。
7. 下游打包：为每条演示生成子任务提示序列与进度标签；
   产出冻结的 held-out 分段基准与边界/进度评估脚本。
```

**关键实现约束**：

- 不在 32 个任务上各训一个专家策略；共享词表与单一底座策略是满足「通才模型」约束的核心；
- 对比例/位置/背景/未见物品/人为干扰五轴分别留出 held-out 演示，避免 D-SKILL 只在同分布上自嗨；
- 对 palontologist 暴露的失败模式（分位数切阶段导致 99.9% 标签集中）设置审计：每任务片段时长分布、夹爪事件覆盖率、阶段标签熵必须单独打印。

### 3.2 ENDURE 在线运行时

```text
输入：obs, session_state, model_serving_metrics
状态：当前任务 τ、当前技能 s、进度 p、剩余时间 B=180-t、
      缓存动作计划 C（age, chunk_len, 场景快照）、延迟历史
1. 场景变化检测：
   用低维图像嵌入/物体区域变化比较当前帧与缓存快照；
   若 d_scene > θ_scene（疑似人为干扰/物体被移动）→ 清空缓存，置 replan。
2. 子任务选择：
   若尚无技能或 p ≥ η_s 连续 m 帧已确认完成 → 调编排器选下一个技能；
   否则保持当前技能。编排器可每 h 个 control ticks 调用一次，
   其余请求复用当前技能/缓存计划。
3. 策略请求：
   按技能提示生成动作块；若模型一次规划 K 步而评测器期望较小 chunk，
   可向评测器只暴露 h<K 步并在内部缓存 K 步计划，
   仅在缓存未过期且无场景变化时复用（模拟头部 16/32 步技巧）。
4. Deadline 调度：
   计算 T_rem_hat = (1-p)*mu_s + sigma_s；
   若 B < T_rem_hat + m_safe：
     若任务有可独立得分的后续子步骤，切换到最短/最高价值步骤；
     否则进入 finalize（完成当前抓取/放置/释放并安全停止）；
   若预测延迟 p95 > L_SLA 或连续调用超时 → 降低重规划频率/
     启用更快缓存/备用轻量策略（若规则允许且仍为同一系统）。
5. 动作与安全门控：
   输出动作 chunk；监测夹爪命令-宽度差与位置误差，
   检测到 stall（夹住/卡住）时有限次微调/重试，超限则进入下一阶段或结束。
6. 记录：每步动作、p、缓存命中、重规划原因、延迟、
   预估剩余时间、实际结果，用于回放与失败分类。
```

### 3.3 接口与测试清单（LEDT）

以下清单基于官方模板与公开 README，提交前以最新仓库版本为准：

- 模型类：`metadata`（观测/动作空间、图像 resize、temporal stacking、chunk length 等）、`get_action(obs)`、`reset()`；
- 观测键：`head_stereo_left/right`、`wrist_left/right` 相机与关节/末端/夹爪状态；确认键名、顺序、单位与归一化；
- 服务：连续端口起服（公开信息为从 8765 起，具体以模板为准）；共享模型后端、每 session 隔离状态；msgpack 编解码；
- 并发：N 路同时请求、独立 reset、不串状态；超时/重试/健康检查；
- 代码契约：输入 dtype/shape、NULL/缺帧处理、动作裁剪、异常不崩溃；
- 回放：本地录制观测 → 请求 → 记录动作与延迟；8 路并发 4 小时 soak；
- 可信度：记录延迟分布、动作规律性/抖动指标与异常原因，不能通过刷异常请求规避评测。

---

## 4. 创新点卡片（详细版）

### U1 D-SKILL（P0，旗舰）

- **要解决的问题**：整任务提示在 32 任务下退化；步骤切换和终止判定是公开瓶颈；已有分段存在错误标签。
- **可证伪假设**：自动事件分段 + 共享技能词表 + 进度 critic，能比整任务提示/人工粗分段显著提高下游任务步骤分与完成率。
- **实验**：同一底座、同一训练预算下比较 B1 整任务提示、B2 人工固定子任务脚本、B3 D-SKILL 提示、B4 D-SKILL + 进度 critic。
- **成功门槛**：held-out 边界 F1 ≥0.80；片段标签审计通过；下游在固定基准上步骤分提升 ≥3 分或完成率提升 ≥3 个百分点，且不显著增加延迟。
- **失败回退**：保留人工种子词表与规则分段；只把 D-SKILL 用作数据审计工具。

### U2 ENDURE（P0）

- **要解决的问题**：180 秒超时、8 路并发延迟、步骤切换/缓存过期、无效绕路。
- **可证伪假设**：显式时间预算+进度估计+场景变化缓存失效，可降低超时率并提高步骤分，同时保持/提升成功率。
- **实验**：固定策略下开/关 ENDURE；压测 8 路 4h；注入人为干扰与延迟抖动；A/B 缓存策略。
- **成功门槛**：超时率下降 ≥30%；P95 ≤1.2s 或满足官方预算；8 路无状态串扰/崩溃；成功率不降。
- **风险**：过早 finalize 丢步骤分；缓存遇到人为干扰会错；保守调度可能降低探索。

### U3 RETRO（P1）

- **机制**：基于 D-SKILL 片段的检索记忆，为当前观测检索最近/最相似片段，提供子目标、下一步技能建议或失败恢复候选；仅作为提示/重排/回退，不做低层动作硬混合。
- **评估**：top-k 技能纯度、OOD 检索校准、步骤分增益、额外延迟 <50ms。
- **风险与门禁**：OOD 检索自信错误；若检索在 held-out 五轴上无稳定增益或延迟超预算，则不进主路径。

### U4 AXIS（P1）

- **机制**：按五类泛化轴审计演示覆盖，生成定向增广（背景替换、干扰物、颜色/材质/形状扰动、手部遮挡/移动模拟），对缺口任务重采样；不改变评测协议。
- **评估**：分轴成功率、每轴覆盖率、合成伪影检测；与标准训练同预算对比。
- **风险与门禁**：物理不真实的增广可能伤接触任务；先只做视觉增广，接触类增广需真机小样本验证。

### U5 LEDT（P0 先决设施）

- **机制**：本地评测数字孪生 + 接口契约测试 + 冻结回放基准 + 8 路并发压测；把「服务/配置错误」与「模型错误」分离。
- **评估**：契约测试通过率、回放-真机排序相关性、配置错误拦截率、8 路稳定性。
- **风险**：代理指标偏差；需持续用真机 slot 校准。

### U6 CONTACT（P2）

- **机制**：任务无关的接触/夹爪 stall/抬升/滑移监测与释放门控，覆盖 Unlock、PlugInEthernet、SyringeWaterTransfer、ZipUp、PickOutBatteries 等接触密集任务。
- **评估**：接触任务成功率、stall 恢复率、误触发率；全系统仍为单一通才模型+通用运行时。
- **风险与门禁**：G1 无直接力/触觉；需先确认规则接受「通用反射层」；若只能靠任务硬编码则放弃。

---

## 5. 实验设计与门禁

### 5.1 基线与消融

| 编号 | 系统 | 目的 |
|---|---|---|
| B0 | 公开低成本基线（LingBot-VLA LoRA / 可达底座） | 建立可复现基线 |
| B1 | 整任务提示 | 验证指令粒度瓶颈 |
| B2 | 人工/规则固定子任务脚本 | 上界参考与无自动分段对照 |
| B3 | D-SKILL 子任务提示（无进度 critic） | 验证自动分段/共享词表价值 |
| B4 | B3 + 进度 critic | 验证「何时切换」价值 |
| B5 | B4 + ENDURE | 验证时间预算/缓存/并发价值 |
| B6 | B5 + RETRO / AXIS / CONTACT（按失败分类逐个加） | 增益模块消融 |

### 5.2 指标

- **离线**：边界 F1/精度/召回、片段标签一致率、跨任务聚类 NMI/纯度、下一步子任务准确率、进度 ECE/Brier、预计完成时刻误差、每任务事件覆盖率。
- **在线**：平均成功率、平均步骤分、超时率、任务完成时间、时间-进度曲线下面积、重规划次数、缓存命中率、P50/P95/P99 延迟、动作方向反转率/急动度、invalid action 率。
- **系统**：8 路并发 4h 掉线率、超时错误率、session 状态串扰、内存/显存增长、重启恢复。
- **统计**：按 TabTabTab 的 17% flip rate 教训，冻结基准至少 ~100 episodes/配置；配对同场景/多种子；报告置信区间，不用单次跑分下结论。

### 5.3 分阶段 Go/No-Go

| 门禁 | 内容 | 通过标准 | 失败动作 |
|---|---|---|---|
| G0 | LEDT 契约与回放 | 官方模板契约测试全过；8 路 4h 稳定；配置错误可拦截 | 先修基础设施，不训模型 |
| G1 | D-SKILL 离线 | held-out 边界 F1 ≥0.80；5 个代表任务进度 ECE 达标；标签审计无系统性错误 | 回退人工词表/规则分段 |
| G2 | 回放/仿真/小样本 | 相对 B1/B2 步骤分 +3 或完成率 +3pp；超时率下降 | 分析失败分类，缩到 5 任务迭代 |
| G3 | 单任务真机 slot | 至少 2 个代表任务（如 HangCup + ColorArrangement/Unlock）复现方向正确；无工程致命 bug | 不放行全量 |
| G4 | 32 任务评测 | 成功率/步骤分相对基线提升且无超时/稳定性回归；消融可解释 | 只提交已验证版本，保留回退 |

---

## 6. 路线图与算力档位

### 6.1 12 周路线图（可按赛程压缩）

| 阶段 | 周 | 任务 | 产物 |
|---|---|---|---|
| P0 | W1–2 | 规则/任务 wiki/模板审计；跑通官方接口；复现低成本基线；搭 LEDT 最小闭环 | 契约测试、回放基准、基线分数 |
| P1 | W3–5 | D-SKILL 事件分段原型（先 5 任务：HangCup、ColorArrangement、Unlock、PlugInEthernet、SyringeWaterTransfer）；审计片段；训练进度 critic | 分段数据、词表、critic、G1 报告 |
| P2 | W6–8 | 子任务提示/策略适配；ENDURE 调度、缓存与 8 路压测；A/B 固定检查点 | B3/B4/B5 对比结果 |
| P3 | W9–10 | 按失败分类决定 RETRO/AXIS/CONTACT；真机单任务 slot 校准 | 选中的增益模块与真机报告 |
| P4 | W11–12 | 全量 32 任务评测、消融、稳定性复测、提交包与回退清单 | 最终提交与复现报告 |

### 6.2 算力与「算力续航」

- **低算力档（推荐先做）**：1–8 张 4090/H20；用于 LoRA 微调、片段编码器、进度 critic、LEDT 并发；重点验证 U1/U2/U5。
- **中算力档**：8×H100 级别才考虑 WAM 全量训练（参考 TabTabTab 21 天/$6.7k）；必须先有离线/回放证据再投入。
- **能耗记录**：每次训练/评测记录 GPU 小时与峰值显存；把推理延迟、并发数与单位任务算力成本纳入「续航」指标，避免只追模型规模。

---

## 7. 风险登记

| 风险 | 概率/影响 | 触发信号 | 缓解 |
|---|---|---|---|
| D-SKILL 边界标签在接触密集任务上不可靠 | 中/高 | 5 任务 F1 <0.75；片段时长/标签熵异常 | 事件阈值按任务校准；仅对高置信段用自动标签；回退人工词表 |
| 进度 critic 过/欠切换 | 中/高 | 完成前切换率或完成后 stall 率高；步骤分低 | 多帧确认、温度校准、按任务设定 η_s 下限/上限；用回放调参 |
| 真机评测波动淹没增益 | 高/中 | 同检查点翻转率约 17%；小样本 CI 过宽 | 冻结基准、配对场景、~100 episodes、预注册阈值；不因单次好运冒进 |
| 缓存被干扰/场景变化污染 | 中/高 | 人为干扰轴成功率掉；场景变化分数上升 | 场景嵌入变化检测 + 缓存立即失效；保守时直接重规划 |
| 接口/服务 bug 造成假 0% | 中/高 | 本地成功、远程失败；动作/相机不匹配 | LEDT 契约测试 + 8 路 soak + 提交前 dry-run |
| 过度保守 finalize 丢步骤分 | 中/中 | 超时少但步骤分下降 | 用步骤分-超时联合目标调阈值；保留探索预算 |
| 规则不接受多组件/外部数据 | 低–中/高 | 官方答复或审核拒绝 | 以单一通才策略为核心；外部数据仅作可选实验；提前向官方确认 |
| 物理续航/热限制影响长测 | 中/中 | 单台 4h 评测中出现降频/掉电/夹爪异常 | 缩短单次空闲/无效动作；监控温度/电量（若接口可见）；准备轮换与冷却计划 |
| 算力成本失控 | 中/中 | 单次训练超过预算仍无离线增益 | 门槛制：G1/G2 未过不跑大训练；优先 LoRA/小模型/缓存 |

---

## 8. 未决问题（下轮补齐）

1. **官方步骤分细则**：每任务 100 分如何拆分？是否存在可独立得分的中间步骤？需读全任务介绍 wiki 与挑战页。
2. **完整榜单与头部方法**：4–10 名是谁？头部是否已自动分段/共享子任务？需登录态/公开技术报告核实。
3. **接口精确字段**：相机键、状态维度、单位、归一化、动作 chunk 语义、端口与超时、metadata 字段；以最新 `unibot_submission` 为准。
4. **规则边界**：外部数据/预训练权重是否允许；通用底座 + 通用编排器 + 通用反射层是否算「单一模型」；多进程/多服务如何计。
5. **评测运行时序**：换电/充电/复位耗时是否计入 180 秒；人为干扰的具体触发方式；任务失败判定与允许重试次数。
6. **物理续航与热数据**：G1 实测电池/热节流/夹爪故障率；官方是否允许模型读取电量/温度并影响策略。

---

## 9. 参考来源

1. 赛事主页：https://unibot.unitree.com/index.html
2. 挑战页（32 任务）：https://unibot.unitree.com/challenges.html
3. 排行榜：https://unibot.unitree.com/leaderboard.html
4. 参赛手册中文：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh
5. 参赛手册英文：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh
6. UniBot-V1 任务介绍 wiki：https://scnhkkqlu12w.feishu.cn/wiki/XoHWwZq3Hi4yVlkX22ucWrmunOg
7. 官方提交模板：https://github.com/unitreerobotics/unibot_submission
8. 数据集合：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
9. 示例任务数据卡：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup
10. TabTabTab 参赛复盘：https://tabtabtab.ai/blog/unibot-challenge
11. palontologist 实践与审计：https://github.com/palontologist/unibot-muscle-memory
12. palontologist 公开真机数据：https://huggingface.co/datasets/palontologist/found34-unibot-live-flights
13. LingBot-VLA UniBot LoRA 基线：https://huggingface.co/ezhoureal/lingbot-vla-v2-unibot-lora
14. Unitree G1 产品页：https://www.unitree.com/g1
15. Unitree G1 开发者支持：https://support.unitree.com/home/en/G1_developer
16. Unitree 遥操作平滑实现：https://github.com/unitreerobotics/xr_teleoperate/blob/main/teleop/utils/weighted_moving_filter.py
17. Unitree 真机策略运行栈：https://github.com/unitreerobotics/unitree_IL_lerobot
18. MolmoAct：https://github.com/allenai/molmoact
19. WALL-OSS：https://github.com/X-Square-Robot/wall-oss
20. DreamZero：https://dreamzero0.github.io/

## 10. 新产物：Tool Call / End-Effector Pose / Concurrent Inference 实物卡

### 10.1 问题形式化扩展

#### 10.1.1 技能函数契约

每个共享技能 \(v \in \mathcal{V}\) 对应一个函数契约：

$$
\text{SkillFunc}(v) = (\text{name}_v,\; \mathcal{I}_v,\; \mathcal{O}_v,\; T^{\max}_v,\; \mathcal{P}_v)
$$

其中：
- \(\text{name}_v\)：技能名称（如 `grasp_lift`）
- \(\mathcal{I}_v = (o_{\text{init}}, g_{\text{pose}})\)：输入，初始末端位姿 \(o_{\text{init}}\) 与目标抓取位姿 \(g_{\text{pose}} \in SE(3)\)
- \(\mathcal{O}_v = (s_{\text{grasp}}, s_{\text{release}})\)：输出，夹爪闭合状态与释放状态的标志位
- \(T^{\max}_v\)：最大可接受时长（秒），由 D-SKILL 片段时长分布的 p95 估计
- \(\mathcal{P}_v\)：前置条件，如「夹爪当前张开」、「当前高度在 \(h \pm \delta\)」等

在编排器输出时强制使用 JSON 函数调用格式：

```json
{
  "name": "grasp_lift",
  "arguments": {
    "target_pose": [x, y, z, roll, pitch, yaw],
    "max_duration": 8.0
  }
}
```

运行时工具调用成功标记为 \(\mathbb{1}[\text{pose_residual} < \theta_{\text{pose}} \land \text{time} < T^{\max}_v]\)。

#### 10.1.2 末端位姿反射

对当前 skill chunk \(k\) 的最后一帧，使用正向运动学从本体关节状态 \(s_t\) 计算末端位姿 \(p_t = \text{FK}(s_t)\)。与目标位姿 \(g_k\) 比较：

$$
\Delta p_k = \| p_t - g_k \|_{SE(3)} = \sqrt{ \|\mathbf{p}_t - \mathbf{p}_g\|^2 + \lambda_{\text{rot}} \cdot \arccos^2(|\mathbf{R}_t \cdot \mathbf{R}_g^\top|) }
$$

若 \(\Delta p_k > \theta_k\)（任务自适应阈值），则触发反射事件 \(r_k = \text{true}\)，原因分类：
- ** overshoot**：位姿超前，加速减速平滑
- ** undershoot**：位姿滞后，重试或切换至相邻skill
- ** drift**：累计偏差超过阈值，请求编排器重规划

#### 10.1.3 并行技能假设管理

在运行时 \(t\)，为当前子任务 \(s\) 维持 \(K\) 个并行假设 \(H_{t}^{1:K}\)。每个假设独立观测、决策和执行：

- 假设 \(k\) 的状态：\((\pi_k, p_t^{(k)}, a_t^{(k)}, \text{cache}_k, \text{age}_k)\)
- 假设融合：\(p_t^{\text{fused}} = \text{softmax}_k(w_k \cdot p_t^{(k)})\)，权重 \(w_k \propto \exp(-\text{age}_k / \tau)\)
- Any-time 输出：在截止时间 \(B_t\) 前，输出置信度最高的假设的当前动作块；若无假设达标，输出「安全收尾」动作。

### 10.2 算法伪码：集成的 ENDURE + I1–I3

```text
输入：当前观测 obs_t, 当前子任务 s, K 并行假设, 技能函数词典 SkillFuncDict
状态：当前假设集 {H_t^k}_{k=1}^K, 每个假设的进度 p_t^{(k)}, pose残差 Δp^{(k)}

1. // Tool call 输出（I1）
   func_output = Encoder(obs_t, s) → JSON {name, arguments}
   校验：若 func_output.name ∉ SkillFuncDict → 置为 'noop'，返回上一动作块

2. // Pose-Reflect 校验（I2）
   forall k ∈ {1..K} 并行：
     p_k = FK(joint_state_from_obs(obs_t))
     Δp_k = SE3_dist(p_k, func_output.arguments.target_pose)
     if Δp_k > θ_{func_output.name}:
       reflection_k = true; reason_k = classify(Δp_k)
     else:
       reflection_k = false

3. // 假设更新与融合（I3）
   forall k:
     if reflection_k:
       // 当前假设失败，基于残差决定重试/切换
       if reason_k == "overshoot": age_k += 1; w_k *= 0.9
       elif reason_k == "undershoot": 
         if age_k < max_retries: 重试当前技能；else: 标记假设淘汰
       elif reason_k == "drift": 标记假设淘汰
     else:
       // 进度 critic 更新
       p_t^{(k)} = ProgressCritic(obs_t, s)
       age_k = 0; w_k = 1.0 (重置权重)

   w_k ← exp(-age_k/τ) / Σ_j exp(-age_j/τ)  // 融合权重

4. // Any-time 输出决策
   if Σ_k w_k · 𝟙[p_t^{(k)} ≥ η_s] > 0:
     // 至少有一个假设认为当前子任务完成
     选择置信度最高的已完成假设 k* → 输出生动作块 a_t = a_t^{k*}
   else:
     // 无假设完成，进入 deadline scheduler（ENDURE）
     计算 T_rem_hat = (1 - p_t^{fused})·μ_s + σ_s
     若 B_t < T_rem_hat + m_safe: finalize / 安全收尾
     否则: 继续当前 chunk

5. // 动作输出与安全门控
   输出 a_t；监测夹爪 stall / pose drift；若连续 m 帧 reflection 触发 → 请求编排器重规划
```

### 10.3 实验设计：I1–I3 原型验证矩阵

| 编号 | 组合 | 目的 | 指标 |
|---|---|---|---|
| I0 | B4 (D-SKILL+progress critic) | 基线 | 边界 F1、ECE、成功率、步骤分 |
| I1 | B4 + ToolCall-Skill 输出格式 | 验证函数契约可执行性 | 函数调用正确率、Pose 误差 |
| I2 | B4 + Pose-Reflect 校验 | 验证物理反射回路 | Pose残差 p95、反射触发后成功率恢复、额外延迟 |
| I3 | B4 + Concurrent-Skill (K=3) | 验证并行假设 any-time 保证 | P95 延迟、并行覆盖率、相对成功率提升 |
| I12 | I1 + I2 | 工具+反射联合 | 同上，检查契约是否降低反射误触发 |
| I13 | I1 + I3 | 工具+并行联合 | 同上，检查函数契约是否缩短 any-time 收尾 |
| I23 | I2 + I3 | 反射+并行联合 | 同上，检查 pose 校验是否提高并行假设质量 |
| I123 | I1 + I2 + I3 | 完整集成 | 目标：成功率 ≥ 基线 + 5pp，步骤分 + 5，P95 ≤ 1.2s |

> **验证路线图**：
> 1. 在公开 33k 演示的 5 任务原型（HangCup、ColorArrangement、Unlock、PlugInEthernet、SyringeWaterTransfer）上分别跑 I0–I123；
> 2. 量化每个指标的分布；通过 Go/No-Go 门禁（见下文）决定哪些进入旗舰 PACE-32；
> 3. 保留可复用的资产：SkillFuncDict、pose阈值库、并行假设管理器代码，供后续全量 32 任务评测使用。

### 10.4 Go/No-Go 门禁（针对 I1–I3）

| 门禁 | 内容 | 通过标准 | 失败动作 |
|---|---|---|---|
| G5 | ToolCall-Skill 契约 | 函数调用正确率 ≥ 95%；5 任务上 Pose 误差 p95 < 解析度阈值（抓取 50mm，置位 30deg） | 回退到纯文本自然语言提示 |
| G6 | Pose-Reflect 校验 | Pose残差 p95 < 任务自适应阈值；反射触发后任务成功率不低于 80% 的情况下保持；额外延迟 < 20ms/步 | 移除 pose 校验，仅依赖策略提示 |
| G7 | Concurrent-Skill any-time | 8路并发 4h 压测中 P95 ≤ 1.2s；任务覆盖率（至少 1 个假设在截止前完成） ≥ 70%；相对 B4 成功率提升 ≥ 2pp | K 缩减至 2，或回退到单假设线性调度 |

> **合规提醒**：三者均在单通才底座下实现，不额外训练 7B/32B 底座；ToolCall 仅通过提示工程强制函数格式；Pose-Reflect 使用已有正向运动学库（Unitree IK 已开源）；Concurrent-Skill 通过状态机复用相同观测，不增加推理轮次。

> **资产产出**：
> - `SkillFuncDict.json`：跨 32 任务的技能函数契约词典
> - `pose_thresholds.json`：任务自适应的 SE(3) 距离阈值
> - `concurrent_hypothesis_manager.py`：并行假设状态机实现
> - `integrated_endure_pseudo.py`：伪码中的集成 ENDURE + I1–I3 实现
> - `i123_experiment_matrix.md`：实验设计与门禁报告