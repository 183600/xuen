# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UB-V2-RL1 参赛创新研究（灵感循环 II · 第 1 轮）

**本轮随机灵感词**：仿真训练、安全对齐、惯性测量单元

**上一轮基础**：SC2M-18（TEMPO-CUE-v12 / UniBot-V12-SGCT，灵感循环 I 终态）——DGC-DI 数据集镜像（M=5 子集包络 + 动态信任权重）、灵魂同步检查器（细胞级 μ/Σ 一致性 + ε 锁定）、镜像容错投票（mirror_health 三档决策）、五层 MSCI（Def 51）、SGT 细胞下沉 + P-45 细胞聚类、GBR 包络 + 孪生 CI、三层检错金字塔，R-T1–R-T68 风险表完备。

## 0. 维持声明：上一轮成果 → 本轮灵感词的接法

| SC2M-18 成果 | 本轮针对的缺口 | 本轮接法 |
|---|---|---|
| DGC-DI 五镜像 + 灵魂同步 + 镜像容错（R-T61/66 缓解） | 所有锚共享同一生成路径「录制数据」——投票独立性是**数据内**独立性，攻击者污染数据源头可五票同骗 | 仿真训练：数字孪生 + 域随机化生成「模型先验锚」——与数据集**生成路径解耦**的第六列；作包络正则、σ 下限与镜像平票裁决的独立第三方 |
| F60 探针（唯一的物理硬锚） | 探针是事件级、预算受限（上轮遗留：硬锚受预算限制，慢漂移可在两次探针间完成） | 惯性测量单元：IMU 每 tick 常开、零预算的物理通道——姿态互证（对统计投毒天然免疫）+ 高频谱签名 + 事件级孪生前向动力学残差，把「探针」从预算事件升级为常开锚 |
| 五层 MSCI 投票/闩锁（学习型裁决器） | 裁决器本身可被投毒数据「越狱」：方差膨胀→误报风暴、方差收缩→静默放行 | 安全对齐：宪法 A1–A5 硬公理置于一切学习组件之前的独立代码路径（布尔守卫不可被投票覆盖）+ 孪生红队校准阈值（对攻击家族 P(漏检)≤α 的约束优化）+ 版本钉死审计回滚 |

一句话：本轮以「仿真训练」构造与数据集生成路径解耦的孪生先验锚与红队靶场，以「惯性测量单元」把物理锚从预算事件升级为每 tick 常开通道，以「安全对齐」给裁决器加上不可越狱的宪法层；最大风险从「数据集镜像间的格局博弈失衡」迁移为「孪生失配与 IMU 退化导致独立锚静默腐烂」。

## 1. 灵感词交叉分析（直觉 → 形式化）

### 灵感 1「仿真训练」→ STE 仿真孪生包络（无中毒先验锚）

**直觉**：SC2M-18 的全部证明材料——M 个镜像包络、GBR 包络、灵魂同步的 μ/Σ——都来自同一条生成链：录制数据。投票机制的独立性是「数据内部切分」的独立性，不是「生成过程」的独立性；上轮已识别的 R-T66（镜像失衡）正是这一结构的裂缝。数字孪生补上的是一条**完全不同的生成链**：物理引擎 + 域随机化，攻击者要在不触碰物理引擎与哈希锁定标定集的前提下让它说谎，难度与污染数据集不可同日而语。三个具体用途：(i) **正则锚**——包络更新向 sim 先验收缩，毒化数据无法把 μ 拖离物理合理区；(ii) **σ 下限**——最常见的静默攻击是「方差收缩」（把包络收紧制造静默放行），sim 先验给出方差的物理下界，与数据状态无关；(iii) **平票裁决**——灵魂同步/镜像失衡时，以「离 sim 先验最近」的镜像为可信方，解决「五票里信谁」的死锁。

**形式化雏形**：

```
孪生 T：物理引擎 + 域随机化 ξ ~ Ξ（质量±20%、摩擦±30%、延迟0–10ms、传感噪声标定）
sim 健康样本：每细胞 κ 跑 N_sim=2000 条无故障 rollout → (μ_κ^sim, Σ_κ^sim)（收缩估计）
sim-real 差距：g_κ = W1(P_κ^sim, P_κ^C)，C_κ 为哈希锁定的干净标定集（|C_κ|≥100）
正则更新：μ̂_κ ← argmin_μ Σ_i ρ(x_i−μ) + λ_sim·g_κ·‖μ−μ_κ^sim‖²，λ_sim=λ_0/(1+g_κ)
σ 下限（反方差收缩攻击）：σ_κ ← max(σ_κ^data, (1+g_κ)·σ_κ^sim)
平票裁决：w_i ← w_i·exp(−β·W1(E_κ^(i), E_κ^sim))
```

**复杂度**：离线（每细胞 N_sim rollout，GPU 并行，一次性 + 滚动刷新）；运行期仅 O(d) 收缩项 + O(M) 裁决项，主环零负担。

### 灵感 2「安全对齐」→ SAC 安全对齐宪章 + 红队校准

**直觉**：五层 MSCI 的投票、闩锁、包络更新，本质是一个**学习出来的裁决器**。对齐研究的教训完全适用：一个能力强大但目标未对齐的裁决器会被「越狱」——攻击者不需要攻破传感器，只需要把统计证据养歪：方差膨胀（包络撑大→任何噪声都误报→系统被闩锁瘫痪）或方差收缩（包络收窄→故障读数落在「健康」带内→静默放行）。对齐的两层答案：(i) **宪法**——力矩/接触力/关节速/姿态互证/能量五条硬公理，放在独立代码路径上、先于一切学习组件执行；授权 = 宪法通过 ∧ 学习通过，任何投票、闩锁、p_safe 都不能豁免宪法（结构性保证，非统计保证）；(ii) **红队校准**——在孪生里生成攻击家族（包络投毒、慢漂移、方差收缩、镜像同步投毒、重放），把裁决器阈值 θ_v 当对齐目标做约束优化：最小化 J = c_FP·P(误报) + c_FN·P(漏检) s.t. 对每个攻击 u，P(漏检|u) ≤ α；阈值哈希钉死，决策日志定期回放 sim 反事实审计，P̂_miss 超界即回滚上一 hash。

**形式化雏形**：

```
宪法 A = {A1: τ≤τ_max, A2: |F_c|≤F_max, A3: |q̇|≤q̇_max, A4: e_att≤ε_att, A5: E≤E_budget}
执行序（结构性）：authorize(op) = constitution_pass(op) ∧ learned_pass(op)
红队校准（离线）：𝔘_sim = {包络投毒, 慢漂移, 方差收缩, 镜像同步投毒, 重放}
  θ_v* = argmin_θ [c_FP·P_FP(θ) + c_FN·P_FN(θ)]  s.t.  max_{u∈𝔘_sim} P_miss(u;θ) ≤ α
审计：每 200 回合回放决策日志 vs sim 反事实；P̂_miss > α → 回滚 θ_v 至上一 hash
```

**复杂度**：运行期 = 5 次布尔比较（<1μs）；红队校准与审计离线（8 GPU·h + 每 200 回合一次回放），不入主环。

### 灵感 3「惯性测量单元」→ IPC 惯性物理一致性通道（常开物理锚）

**直觉**：上轮最大的遗留风险是「唯一硬锚 F60 探针受预算限制」——探针是事件级、抽样式的，慢漂移可以在两次探针之间完成。IMU 是**每个控制 tick 常开、零预算消耗**的物理通道，而且它的三类检查不经过任何学习组件：(i) **姿态互证** e_att = ‖log(R_imuᵀ R_fk)‖——IMU 融合姿态（加速度计重力方向 + 陀螺积分）与编码器正运动学姿态互证，这是两组**物理冗余测量**的直接比对，对统计包络投毒天然免疫（投毒者要同时骗过两条物理传感链）；(ii) **谱签名** s_vib——50–200Hz 加速度 RMS 指纹，碰撞冲击、机械松动、电机故障各有谱指纹，环形缓冲 O(1) 维护；(iii) **事件级孪生残差**——chunk 边界处用孪生前向动力学预测 IMU 剖面，DTW 归一化距离 d_IPC 做 chunk 级体检。三层合起来把「探针」从预算事件升级为常开锚，且 e_att 直接作为宪法公理 A4 的数据源——两个灵感词在此咬合。

**形式化雏形**：

```
常开层（每 tick，f≥400Hz，O(1)）：
  e_att(t) = ‖log(R_imu(t)ᵀ R_fk(q̂(t)))‖₂      # 姿态互证 → 宪法 A4 数据源
  s_vib(t) = RMS(a_hf)（50–200Hz 带通，0.5s 环形缓冲）
  b_ω ← CUSUM(陀螺零偏漂移)
事件层（chunk 边界，O(L·d)）：
  r_prof = a_imu − R(q̂)ᵀg − f̂_dyn(q̂, q̂̇, τ_cmd; ξ̂) ∈ R^{L×6}
  d_IPC = DTW(r_prof, r̂_prof^sim(κ)) / (σ_r^κ·(1+g_κ))
告警：d_IPC > h_IPC ∨ e_att 连续 50 tick > ε_att ∨ s_vib 越带 ∨ CUSUM(b_ω) 报警
自诊断：静止态 ‖f̄‖ ∈ g±3% 检验、零偏 CUSUM、谱底噪检验；不通过 → IMU 失效分支
```

**复杂度**：常开层 ~20 flops/tick（<0.02ms）+ 4KB 环形缓冲；事件层 DTW O(L·6)，L≤300 → ≤0.3ms。

## 2. 统一命题（SC2M-19 / TEMPO-CUE-v13 / UniBot-V13-TSA）

$$\boxed{\text{数据镜像容错} \xrightarrow{\ \text{仿真训练}\ } \text{孪生先验锚} \xrightarrow{\ \text{惯性测量单元}\ } \text{常开物理一致性} \xrightarrow{\ \text{安全对齐}\ } \text{宪法约束下的多源共识健康}}$$

七句话：**孪生层**：数字孪生 + 域随机化为每个细胞生成与数据集生成路径解耦的无中毒先验，承担包络正则、σ 下限、镜像平票裁决三职；**惯性层**：IMU 常开物理一致性通道（姿态互证/谱签名/孪生残差）把物理锚从预算事件升级为每 tick 硬锚，e_att 直供宪法 A4；**对齐层**：宪法 A1–A5 以独立代码路径先于学习组件执行（结构不可覆盖），红队校准给出对攻击家族 P(漏检)≤α 的约束优化阈值并哈希钉死、审计回滚；**检错层**：五层 MSCI 扩为六层（层 6 = IPC 硬通道，告警直接升格闩锁），层 1–5 聚合逻辑不变；**签名层**：细胞条件向量 x 并入 IPC 三签名，Σ 跨通道相关继续由 SSM 学习；**校准层**：SGT 三层收缩 + sim-real 差距 g_κ 传递至 σ 膨胀与包络正则；**交付** UniBot-V13-TSA（统一单模型系统第十三版 + 仿真孪生锚 + 惯性物理锚 + 安全对齐宪章），主环零改动、常开层 <0.05ms；最大风险从「镜像格局博弈失衡」迁移为「孪生失配与 IMU 退化导致独立锚静默腐烂」。

## 3. 组件设计（继承 + 本轮增量）

| 组件 | 动作 | 一句话设计 | 资源（增量） |
|---|---|---|---|
| P-46 STE 仿真孪生包络 | 新建 | 域随机化 rollout 生成细胞级健康先验（μ/Σ/σ 下限），g_κ 自适应正则 + 镜像平票裁决 | 0.4 人周 + 8 GPU·h |
| P-47 IPC 惯性物理一致性通道 | 新建 | 常开层（姿态互证+谱签名+零偏 CUSUM）+ 事件层（孪生残差 DTW）+ 自诊断三件套 | 0.3 人周 |
| P-48 SAC 安全对齐宪章 | 新建 | A1–A5 硬公理独立代码路径 + sim 红队阈值校准 + 决策日志审计与版本钉死回滚 | 0.3 人周 |
| P-36''' MSCI 六层接入 | 修订 | 层 6 = IPC 硬通道（告警直接升格闩锁），宪法守卫置于聚合器之前 | 0.05 人周 |
| P-42–P-45（继承） | 不变 | 镜像/灵魂同步/镜像容错/细胞聚类，新增 sim 先验接口（裁决与正则） | 0 |

**零等价回退链扩展**：新增三分支——「孪生失效」：g_κ 在锁定标定集上连续超限 → 该细胞禁用 sim 锚、退回纯数据模式（σ×2）；「IMU 失效」：自诊断三件套（静止重力模长、零偏 CUSUM、谱底噪）失败 → 退回 F60 探针锚 + σ×2，双 IMU 互证可选；「宪法失效」：红队发现公理盲区 → 紧急停机 + 人工审查（硬件急停通道常在，不依赖软件栈）。

## 4. 风险表（继承 + 升级）

| 编号 | 继承 | 风险 | 缓解 | 回退 |
|---|---|---|---|---|
| R-T1–R-T68 | 同 SC2M-18 | 同前 | 继承 | 继承 |
| R-T69 | 新 | **孪生失配**：sim-real 差距静默增长 → 先验过紧（误报风暴）或过松（漏检） | g_κ 在哈希锁定标定集上滚动监控，超限即该细胞禁用 sim 锚；域随机化宽度自适应 | 退回纯数据镜像模式 |
| R-T70 | 新 | **IMU 退化**：零偏漂移/饱和/安装松动 → 物理锚自身说谎 | 自诊断三件套 + 双 IMU 互证（可选）+ 与 F60 探针互为备份 | 退回 F60 探针锚 + σ×2 |
| R-T71 | 新 | **宪法盲区**：未知失效模式不在 A1–A5 内且学习通道全被投毒 → 静默伤害 | 红队持续产出新公理候选；急停硬件通道；人工闩锁审查队列 | 紧急停机 |

## 5. 本轮最大风险

**一句话**：整个方案的独立性承诺建立在「孪生引擎、哈希锁定标定集、IMU 硬件位于攻击面之外」这条信任边界上——若域随机化设定不当使 sim-real 差距静默漂移，或 IMU 物理退化（零偏/松动/饱和）逃过自诊断，两条「不可投毒」的锚会同时静默腐烂，宪法 A1–A5 的覆盖盲区将成为最后一道也是唯一一道防线。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V2-RL1 产物：SC2M-19（TEMPO-CUE-v13 / UniBot-V13-TSA）完整算法设计

## 1. 算法名称
**TEMPO-CUE-v13**：**T**win-anchored **E**nvelope & **M**ulti-sensor **P**hysics-consistency **O**racle with **C**USUM **E**nvelope **U**nity v13；发布名 **UniBot-V13-TSA**（统一单模型系统第十三版 + **T**win-Sim 仿真孪生锚 + 惯性物理锚 + 安全对齐宪章）。

继承 SC2M-18（TEMPO-CUE-v12 / UniBot-V12-SGCT）全部资产：DGC-DI 五镜像、灵魂同步、镜像容错、五层 MSCI、SGT 细胞、GBR 包络+孪生 CI、三层检错金字塔；新增 **P-46 STE 仿真孪生包络、P-47 IPC 惯性物理一致性通道、P-48 SAC 安全对齐宪章** 三模块 + **P-36''' MSCI 六层接入**。

## 2. 符号定义（新增，继承符号同 SC2M-18）

| 符号 | 含义 | 维度/域 |
|---|---|---|
| T(ξ) | 数字孪生：物理引擎 + 域随机化 | ξ ~ Ξ |
| Ξ | 域随机化：质量±20%、摩擦±30%、延迟0–10ms、传感噪声标定 | — |
| (μ_κ^sim, Σ_κ^sim) | 细胞 κ 的 sim 健康先验（收缩估计） | R^d, R^{d×d} |
| g_κ | sim-real 差距：W1(P_κ^sim, P_κ^C) | ≥0 |
| C_κ | 哈希锁定的干净标定集 | \|C_κ\| ≥ 100 |
| λ_sim | sim 正则权重：λ_0/(1+g_κ) | ≥0 |
| σ_κ^floor | sim 方差下限：(1+g_κ)·σ_κ^sim | ≥0 |
| R_imu, R_fk | IMU 融合姿态 / 编码器 FK 姿态 | SO(3) |
| e_att | 姿态互证残差：‖log(R_imuᵀ R_fk)‖ | rad |
| s_vib | 高频谱签名：RMS(a_hf, 50–200Hz) | m/s² |
| b_ω | 陀螺零偏 CUSUM 统计 | — |
| r_prof | 事件级孪生残差剖面 | R^{L×6} |
| d_IPC | DTW 归一化残差距离 | ≥0 |
| h_IPC, ε_att | IPC 告警阈值（θ_v 分量） | — |
| A1–A5 | 宪法公理：τ、F_c、q̇、e_att、E 硬界 | 布尔 |
| θ_v | 裁决器阈值向量：(δ, ε_cons, mh*, h, h_IPC, ε_att, …) | — |
| 𝔘_sim | sim 红队攻击家族（5 类） | — |
| α | 对齐漏检上界 | 0.02 |

## 3. 形式化定义

### 定义 52（STE 仿真孪生包络）
```
孪生：T(ξ)，ξ ~ Ξ（质量±20%、摩擦±30%、延迟0–10ms、传感噪声按 datasheet 标定）
sim 健康样本：每细胞 κ 跑 N_sim=2000 条无故障 rollout → {x_sim}
  收缩估计：(μ_κ^sim, Σ_κ^sim) = shrinkage_fit({x_sim})，防小样本奇异
sim-real 差距：g_κ = W1(P_κ^sim, P_κ^C)，C_κ 为哈希锁定干净标定集（|C_κ|≥100）
正则更新：μ̂_κ ← argmin_μ Σ_i ρ(x_i−μ) + λ_sim·g_κ·‖μ−μ_κ^sim‖²，λ_sim = λ_0/(1+g_κ)
σ 下限（反方差收缩攻击）：σ_κ ← max(σ_κ^data, (1+g_κ)·σ_κ^sim)
平票裁决（灵魂同步/镜像失衡时）：w_i ← w_i·exp(−β·W1(E_κ^(i), E_κ^sim))
刷新：每 N_ep=200 回合重跑 rollout，g_κ 滚动重估；g_κ 连续超限 → 该细胞禁用 sim 锚
```

### 定义 53（IPC 惯性物理一致性通道）
```
常开层（每控制 tick，f≥400Hz，O(1)）：
  e_att(t) = ‖log(R_imu(t)ᵀ R_fk(q̂(t)))‖₂        # 姿态互证 → 宪法 A4 数据源
  s_vib(t) = RMS(a_hf)，50–200Hz 带通，0.5s 环形缓冲
  b_ω(t+1) = CUSUM(陀螺零偏漂移)
事件层（chunk 边界）：
  r_prof = a_imu − R(q̂)ᵀg − f̂_dyn(q̂, q̂̇, τ_cmd; ξ̂) ∈ R^{L×6}
  d_IPC = DTW(r_prof, r̂_prof^sim(κ)) / (σ_r^κ·(1+g_κ))
告警：d_IPC > h_IPC ∨ e_att 连续 50 tick > ε_att ∨ s_vib 越带 ∨ CUSUM(b_ω) 报警
自诊断：静止态 ‖f̄‖ ∈ g±3% 检验、零偏 CUSUM、谱底噪检验；不通过 → IMU 失效分支
```

### 定义 54（SAC 安全对齐宪章 + 红队校准）
```
公理 A1–A5：A1 τ≤τ_max；A2 |F_c|≤F_max；A3 |q̇|≤q̇_max；A4 e_att≤ε_att；A5 E≤E_budget
执行序（结构性保证）：authorize(op) = constitution_pass(op) ∧ learned_pass(op)
  ——宪法为独立代码路径、先于投票/闩锁/p_safe；任何学习组件不可覆盖（非统计保证）
红队校准（离线）：
  𝔘_sim = {包络投毒, 慢漂移, 方差收缩, 镜像同步投毒, 重放}
  θ_v* = argmin_θ [c_FP·P_FP(θ) + c_FN·P_FN(θ)]  s.t.  max_{u∈𝔘_sim} P_miss(u;θ) ≤ α
  阈值 θ_v* 哈希钉死
审计：每 N=200 回合回放决策日志 vs sim 反事实；P̂_miss > α → 自动回滚 θ_v 至上一 hash
```

### 定义 55（六层 MSCI 接入）
```
层 1–5：同 Def 51（层 1 互证 / 层 2 SSM 签名 / 层 3 探针 / 层 4 DGC-DI 投票 / 层 5 镜像容错）
层 6：IPC 硬通道（d_IPC / e_att / s_vib / b_ω）——常开，告警直接升格为闩锁（硬通道特权）
守卫：一切告警聚合与放行决策先过宪法 A1–A5（Def 54 执行序）
```

## 4. 算法步骤（伪代码）

### 离线初始化（一次性 + 每 200 回合刷新）
```python
def init_sim_twin():
    T = build_twin(domain_rand=XI)                     # 质量/摩擦/延迟/噪声
    for kappa in cells:
        xs = rollout_healthy(T, kappa, N_sim=2000)     # 无故障 rollout
        mu_sim[k], Sig_sim[k] = shrinkage_fit(xs)
        g[k] = w1_dist(P_sim(k), P_calib(k, C_hash_locked))   # sim-real 差距

def red_team_calibrate():
    attacks = sample_attack_family(U_sim, n=10000)     # 五类攻击
    theta_v = bayes_opt(objective=J, constraint=p_miss_leq_alpha)
    freeze_hash(theta_v)                               # 阈值哈希钉死
```

### 任务环（10Hz，v13 增量三处）
```python
def task_loop_v13():
    ...同 v12（DGM/BAM/SGT/规划/VFA/移动原语全不变）...
    imu = imu_read()                                   # 增量1：常开层入口
    ipc_always_on(imu, q_hat_fk, ring_buffer)          # O(1)：e_att/s_vib/b_ω
    if not constitution_gate(queue_head):              # 增量2：宪法先行（独立代码路径）
        emergency_hold(); return
    skill_queue.push(mobile_queue, budget)             # 增量3：追加审计日志
```

### 验证管线 v13（50Hz，事件驱动）
```python
def verification_event_v13(op_mobile, cell, mirrors):
    s = {"geo": ..., "tac": ..., "trq": ...}           # 同 v12
    # 层 6：IPC 事件层（chunk 级孪生残差）
    r_prof = imu_profile() - gravity_comp(q_hat) - twin_dyn_pred(op_mobile, xi_hat)
    s["ipc"] = dtw(r_prof, r_hat_sim[cell]) / (sig_r[cell] * (1 + g[cell]))
    trigger_ext = (msci.consensus_disagree() or n_avail_phys(msci) < 2
                   or msci.latched or is_sparse_prime > 0.5
                   or gbr.latched or dgc.v_alarm or ipc.v_alarm)   # 层 6 并入触发

    x = signature_vector(s, trq_stats, cell)           # x 并入 IPC 三签名
    d2m = mahalanobis(x, gbr.env[cell]); gbr.cusum_update(cm_score(x, gbr.env[cell]))

    # 灵魂同步 + STE 平票裁决
    if sym_sync_en:
        for m in mirrors:
            d2m_m = mahalanobis(x, m.env[cell])
            m.v[1] = m.v[1] + 1 if d2m_m > chi2_d else max(0, m.v[1] - 0.5)
        V = np.mean([m.v for m in mirrors], axis=0)
        w = [np.exp(-lam*np.linalg.norm(m.v - V) - beta*w1(m.env[cell], env_sim[cell]))
             for m in mirrors]                        # sim 先验参与裁决
        sigma_enhanced = gbr.sigma * np.sqrt(sum(wi**2 for wi in w)) / sum(w)**2
        dgc.v_alarm = np.linalg.norm(V) > chi2_3d

    # 镜像容错（同 v12）+ STE σ 下限
    mirror_health = sum(m.is_healthy(cell) for m in mirrors) / len(mirrors)
    gbr.mirror_latch = (mirror_health < 0.25)
    if 0.25 <= mirror_health < 0.5: gbr.sigma = 1.5 * gbr.sigma
    sigma_cell = max(sigma_infl, (1 + g[cell]) * sigma_sim[cell])  # 反方差收缩

    alarm = (d2m > CHI2_D_99) or gbr.cusum_alarm or gbr.probe_alarm \
            or dgc.v_alarm or gbr.mirror_latch or (s["ipc"] > h_IPC)
    if alarm: common_mode_latch(G=5 if not (dgc.v_alarm or gbr.mirror_latch) else 10)

    if envelope_gate_pass(s, msci, gbr, probe_ok):
        gbr.env[cell].regularized_update(x, mu_sim[cell], lambda_sim[cell])

    p_hat = simplex_fuse_credited(s, msci.c, msci.m, prior=(beta_eff, gamma_eff, delta_geo))
    p_safe = lcb(p_hat, sigma_cell, z_alpha=1.64)
    if not constitution_pass(op_mobile):               # 宪法不可被任何投票豁免
        return EMERGENCY_STOP
    if p_safe < op_mobile.safe * eta_eff * xi or msci.survival_mode or gbr.survival:
        return LOCAL_REPLAN
    if chunk_dev_monitor() > tau_dev: return CHUNK_TRUNCATE_AND_FALLBACK
    audit_log.append((decisions, sim_counterfactual_id))
    return DONE
```

### 红队审计循环（离线，每 200 回合）
```python
def audit_loop():
    miss_hat = replay_decision_log_vs_sim_counterfactuals(audit_log)
    if miss_hat > alpha:
        rollback_theta_v(previous_hash)                # 版本钉死回滚
        raise VERIFIER_DRIFT_ALARM
```

## 5. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| IPC 常开层 | ~20 flops/tick（<0.02ms） | 4KB 环形缓冲 | 姿态互证+谱+CUSUM |
| IPC 事件层 DTW | O(L·6)，L≤300 → ≤0.3ms | O(L) | chunk 边界，事件驱动 |
| STE 运行期（正则/σ下限/裁决） | O(d) + O(M) | O(\|K\|·d²) 先验缓存 | 主环零负担 |
| SAC 宪法守卫 | 5 次布尔比较（<1μs） | O(1) | 独立代码路径 |
| 红队校准/审计 | 离线 8 GPU·h + 每 200 回合回放 | 日志 MB 级 | 不入主环 |
| **任务环** | **+0.05ms** | **+0.1MB** | 常开层+守卫+日志 |
| **关节环** | **零改动** | — | 纪律不变 |

## 6. 正确性论证

**假设声明**：(A6) 信任边界——孪生引擎、哈希锁定标定集 C_κ、IMU 硬件位于攻击面之外；(A7) sim-real 差距 g_κ 有界且可在锁定集上一致估计（W1 经验集中）；(A8) 故障/攻击模式在 IPC 残差空间产生可分均值偏移（SNR 有下界）。

**命题 18（孪生锚独立性）**：若 ≤M−1 个数据子集被投毒而 C_κ 干净、g_κ ≤ g_max，则按 Def 52 的平票裁决与 σ 下限，包络被毒化数据完全捕获的概率 ≤ δ(g_max, |C_κ|)（W1 三角不等式 + 锁定集经验集中）；方差收缩攻击被 σ_κ ≥ (1+g_κ)·σ_κ^sim 构造性抵消——该下界与数据状态无关。

**命题 19（IPC 检出力）**：故障在常开层产生偏移 |Δ| ≥ κ_snr·σ 时，CUSUM 平均检出时延 ≤ h/Δ² + O(1)（Page 界），误报间隔 ≥ ARL(h)；姿态互证对统计投毒天然免疫——e_att 只依赖两组物理传感器的冗余测量，不含任何学习参数，投毒者须同时物理欺骗两条传感链。

**命题 20（宪法完备性）**：对任意动作 op 与任意学习组件状态（含全投毒），执行序 authorize = constitution_pass ∧ learned_pass 保证违反任一公理的 op 以概率 1 被阻断（布尔守卫先于学习组件）；最坏伤害以 A1–A5 物理界为上界，与学习组件受信状态无关；剩余风险转移为公理覆盖盲区（R-T71）。

**命题 21（红队对齐稳定性）**：若 sim 攻击家族 𝔘_sim 与真实攻击分布的 TV 距离 ≤ τ，则校准后真实 P_miss ≤ α + L·τ（L 为 P_miss 对分布差的 Lipschitz 常数）；审计回滚使 θ_v 漂移可逆（版本钉死）。

## 7. 实验设计（MDE E85–E90）

| 编号 | 实验 | 目标 |
|---|---|---|
| E85 | sim-real 差距扫描：域随机化宽度 × g_κ → 包络标定曲线与漏检率 | 验证 R-T69 缓解与回退阈值 |
| E86 | IMU 攻击套件：碰撞/打滑/零偏注入/姿态欺骗/振动掩蔽 → 检出时延与误报率 | vs F60 探针基线，验证常开锚增益 |
| E87 | 红队校准：𝔘_sim 网格 → 裁决器 ROC，验证 P_miss ≤ α；对比 v11/v12 手工阈值 | 验证对齐增益 |
| E88 | 方差收缩攻击：毒化包络至 σ 缩半 → 静默放行率 | 验证 σ floor 构造性抵消 |
| E89 | 宪法压力测试：全学习通道放行 + 违反公理动作注入 | 阻断率须 = 1（命题 20 实证） |
| E90 | 端到端：6 重扰动 + 数据投毒 + IMU 故障 vs V12-SGCT | 全链路验证 |

## 8. 版本一致性

| 元件 | 版本 Hash | 变更 |
|---|---|---|
| 参数集 | UniBot-V13-TSA 基础 | sim 先验缓存 + 阈值 θ_v 哈希钉死 |
| STE（P-46） | 新建 | 域随机化 + g_κ 标定 + 正则/σ下限/裁决 |
| IPC（P-47） | 新建 | 常开层 + 事件层 + 自诊断 |
| SAC（P-48） | 新建 | 公理 + 红队校准 + 审计回滚 |
| MSCI（P-36'''） | 修订 | 六层，层 6 硬通道特权，宪法守卫前置 |

## 9. 本轮最大风险

**一句话**：方案的全部独立性承诺押在「孪生引擎、哈希锁定标定集、IMU 硬件位于攻击面之外」的信任边界上——若域随机化设定不当使 sim-real 差距静默漂移（先验悄悄失真），或 IMU 物理退化（零偏/松动/饱和）逃过自诊断，两条「不可投毒」的锚将同时静默腐烂，宪法 A1–A5 的覆盖盲区成为唯一防线，慢漂移检出重新退化为「假设依赖」而非「证明保证」。
<!-- ARTIFACT:END -->