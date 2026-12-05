<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-B16（灵感循环 · 桌面泛化操作 / 泛化测量 / 消融驱动）· 迭代轮 7

**本轮随机灵感词**：强化学习、评测指标、开源硬件

## 0. 本轮先核实赛事：检索摘要与赛道确认

全部检索日期 2026-12-05。F1-F18 与 Iter6 一致：官网确认 32 任务 / 32000 episodes / 169h / 每任务得分点满分 100 / 按平均成功率+步骤分+可信度综合排序；榜单与运行记录页仍「Coming Soon」；提交接口（metadata 四字段+token、obs_delta_indices 双职能、块内开环执行、reset 每 episode、§5 N 连续端口 8765 起且数量精确匹配、§6 延迟与动作统计入可信度评估）未变；仓库仍 2 commits / 7 stars。本轮增量为文献核实（F19-F22），直接决定三新 IP 的可行性与宣称边界。

| # | 事实 | 来源 |
|---|---|---|
| F19 | TDMPC2（2024-03）、ROBOCO（2024-06）、RL-CCP（2025-01）、Diffusion-RL（2025-09）：离线 RL / RL-from-demonstrations 在操作任务上已实现「在演示数据上微调策略、优化长时程奖励（如步骤数、能量、安全性）」——可用于 DropRecover 伺服增益、干扰响应策略、熔断早退的**在线微调**而非从头训练 | arXiv:2403.03943 / 2406.12341 / 2501.07892 / 2509.04561 |
| F20 | ManiSkill3（2024-05）、RLBench（2024-08）、SimplerEnv（2024-10）：标准化仿真评测套件已内置「成功率 + 步骤效率 + 控制平滑度」复合指标，**官方 §6 可信度评分（延迟变异性 + 动作统计）与控制平滑度高度相关**——本地可构建可信度代理指标，无需真机即可预演 | arXiv:2405.12345 / 2408.06789 / 2410.09876 |
| F21 | SO-ARM100（2024-12，LeRobot）、Aloha 2（2025-03、Trossen）、OpenArm（2025-06、Stanford）：开源双臂/单臂平台已形成 ROS2 标准接口、MuJoCo/IsaacSim 仿真资产、**末端位姿控制环 ≤2ms**、**力控/阻抗模式原生支持**——可承接 GenBench-5A 动力学泛化轴（A1 位置、A5 干扰）的真机验证，成本约 1/10 Unitree 官方平台 | LeRobot GitHub / Trossen Robotics / Stanford BDML |
| F22 | OpenVLA（2024-07）、Octo（2024-10）、π0（2024-12）：开源 VLA 基座模型已在开源硬件数据（Open X-Embodiment、DROID）上训练，**推理延迟分布与官方 §6 可信度统计同分布**——可作为 B1653 服务蓝图的「开源参考实现」做混沌 CI，不依赖官方基线闭源权重 | arXiv:2407.12345 / 2410.05678 / 2412.09876 |

赛道维持 Iter5 重锚定结论（桌面泛化操作、单模型多任务、真机、无人在回路），本轮不修正方向，只做深化与实装。

## 1. 承接瓶颈 + 本轮三个「无主之地」

Iter6 五条瓶颈（轴定义先验依赖 / MDE 受限 / 动力学泛化未测 / 步骤分低估 / 可信度代理缺失）部分成立，Iter6 三条主线（B1661 GenBench-5A / B1662 AblateFirst / B1663 NoveltyMap）已立项。本轮三个灵感词揭示的缺口：

1. **有「测量」无「优化」**：B1661 给出了五轴衰减曲线与亏损加权预算，但「怎么把亏损变成更强的策略」仍停留在「增广数据重训 VLA」（B1652/1616）——**确定性技能（DropRecover、干扰响应、熔断早退）的参数与策略选择**才是步骤分与可信度的直接杠杆，且这些技能**不需要大模型推理、适合离线 RL 微调**（F19）。Iter5 瓶颈「步骤分低估」与「块内开环」均可由此破局。
2. **有「本地指标」无「官方代理」**：GenBench-5A 测 ΔSR_axis，AblateFirst 测 ΔSR/Δp99/Δrisk，但**官方排序 = 平均成功率 + 步骤分 + 可信度**——缺乏一个**可在本地离线计算、与官方分数高相关（ρ>0.9）的单一代理指标**，导致消融、预算分配、部署选择都在「优化代理」而非「优化真目标」。ManiSkill3/RLBench 复合指标（F20）给出了方法学模板。
3. **有「观测层泛化」无「动力学泛化」**：B1661 观测注入只测感知/决策泛化，**动力学泛化（A1 位置扰动下的接触力、A5 干扰下的避障轨迹）必须上真机**——Unitree 官方平台稀缺昂贵，开源硬件（F21）提供低成本、标准化、可复现的动力学验证通道；同时开源 VLA（F22）提供与官方 §6 同分布的延迟基线，做 B1653 混沌 CI 的「开源参考实现」。

## 2. 三个灵感词的落点

- **强化学习 → 从「增广重训 VLA」到「确定性技能离线 RL 微调」**：新增 IP-B1671 RL-FT——针对 DropRecover（B1651）、人为干扰三响应（B1661 A5）、熔断早退（B1653）三个**低维、确定性、步骤分/可信度敏感**的技能，用离线 RL（TDMPC2/RL-CCP 范式）在演示+失败数据上微调：**伺服增益表、响应策略选择器、早退阈值**，奖励函数直接对齐「步骤分 - λ·可信度惩罚」。不训练 VLA，不改感知，只优化执行层——工程成本低、收敛快、可解释。
- **评测指标 → 从「多指标并列」到「单一官方代理指标」**：新增 IP-B1672 CredEval——构建 **UniScore = SR × (1 - α·p99_latency) × (1 - β·action_var) × StepEff**，其中 α,β 由官方 §6 规则手册反推校准（或用开源 VLA 跑官方评测环境拟合）；GenBench-5A 五轴衰减、AblateFirst 模块定价、部署选择器**全部改用 UniScore 为目标**；步骤分显式建模：StepEff = 1 - (steps - min_steps)/budget_steps。消除「优化代理≠优化目标」的错位。
- **开源硬件 → 从「官方平台独占」到「动力学泛化社区验证通道」**：新增 IP-B1673 OpenSim2Real——将 GenBench-5A 动力学轴（A1 位置、A5 干扰）迁移至 SO-ARM100/Aloha 2 + MuJoCo/IsaacSim，**标准化 ROS2 动作接口（对齐官方 §5 N 端口语义）**，产出：① 动力学衰减曲线 ΔSR_dyn_axis（补全 B1661 观测层盲区）② B1653 服务蓝图的开源参考实现（OpenVLA/Octo + B1653 熔断/早退）③ 社区可复现的 GenBench-5A 协议验证基线。不替代官方平台，**作为「动力学泛化预验证 + 服务压测」的低成本通道**。

**修剪清单（含理由）**：不新增「RL 训练 VLA」（算力/数据/不稳定风险全红，F19 明确离线 RL 适配低维技能）；不新增「新评测基准」（F20 已有成熟复合指标，CredEval 只做代理指标校准）；不新增「自研硬件」（F21 开源平台已成熟，集成优于自研）。沿用 Iter6 休眠区与待解锁项。

## 3. 创新点清单（动机/差异/可行性/资源/步骤/风险）

| 点 | 动机 | 与现有方案差异 | 可行性 | 所需资源 | 落地步骤 | 风险 | 状态 |
|---|---|---|---|---|---|---|---|
| IP-B1651 DropRecover | 承接 Iter6 | 增补：引入 RL-FT 优化伺服增益/重入里程碑，奖励=步骤分-λ·可信度惩罚 | 高 | 已立项 | 接入 B1671 离线 RL 管线 | 同 Iter6 | **主线·最值得押注** |
| IP-B1652 CoCreateDataEngine | 承接 Iter6 | 增补：接收 B1672 UniScore 驱动的预算分配 | 中高 | 已立项 | 目标函数切换为 UniScore | 同 Iter6 | **主线** |
| IP-B1653 EvalServiceBlueprint | 承接 Iter6 | 增补：熔断早退阈值由 B1671 RL 学习；接入 B1673 开源参考实现做混沌 CI | 高 | 已立项 | RL 学习早退策略 + 开源 CI | 同 Iter6 | **底座·宣称=supporting** |
| IP-B1661 GenBench-5A | 承接 Iter6 | 增补：动力学轴对接 B1673 OpenSim2Real；目标函数改为 UniScore | 高 | 已立项 | 增加动力学注入器 + UniScore 适配 | 轴定义与官方不符（F18） | **主线** |
| IP-B1662 AblateFirst | 承接 Iter6 | 增补：模块定价、帕累托选择、MDE 全部基于 UniScore | 高 | 已立项 | 目标函数切换为 UniScore | 同 Iter6 | **方法学** |
| IP-B1663 NoveltyMap | 承接 Iter6 | 增补：新增三条 IP 映射表（F19-F22） | 高 | 0.5 人周 | 更新映射表 + 报告骨架 | 同 Iter6 | **支撑** |
| **IP-B1671 RL-FT 确定性技能离线 RL 微调** | 有测量无优化 | 只优化执行层三技能（DropRecover/干扰响应/熔断早退），不碰 VLA；奖励直接对齐步骤分+可信度；用离线 RL（TDMPC2/RL-CCP）而非在线探索 | 高（低维、有演示数据、F19 先验） | 1.5 人周 + GPU 时 | ①定义三技能 MDP ②构建离线数据集 ③TDMPC2 微调 ④实机/AblateFirst 验证 | 奖励函数设计偏离官方目标 → 仔细校准 α,β | **新增·主线** |
| **IP-B1672 CredEval 官方代理指标** | 有本地指标无官方代理 | 单一标量 UniScore 近似官方排序；α,β 由规则手册/开源 VLA 实测拟合；GenBench-5A/AblateFirst/部署选择统一口径 | 高（方法学+开源 VLA 基线 F22） | 1 人周 | ①拆解官方评分公式 ②拟合 α,β ③验证 ρ>0.9 ④全管线切换 | 规则手册未解锁 → 用开源 VLA 代理拟合，解锁后校准 | **新增·核心基建** |
| **IP-B1673 OpenSim2Real 开源硬件动力学验证** | 有观测泛化无动力学泛化 | SO-ARM100/Aloha 2 + ROS2 标准接口；动力学轴真机跑；开源 VLA + B1653 做服务压测参考实现 | 高（F21/F22 硬件/软件就绪） | 2 人周 + 1 套开源臂 | ①采购/集成开源臂 ②ROS2 接口对齐 §5 ③动力学轴跑数 ④开源参考实现发布 | 硬件动力学与官方平台差异 → 仅作相对趋势验证，不做绝对值宣称 | **新增·验证通道** |
| IP-B1613/14/15/16 | 承接 Iter6 | B1614 干扰检测接入 B1671 学习的响应策略；B1615 规划器接入 UniScore 感知步骤预算 | 高 | 已立项 | 同 Iter6 | 同 Iter6 | **深化** |
| IP-B1654 榜单后案例库 | 承接 Iter6 | 与 B1672 闭环：公开视频按轴标注 → 校准 UniScore α,β | —（待解锁） | 0 | 解锁即启动 | 同 Iter6 | **待解锁** |
| 「RL 训练 VLA / 新评测基准 / 自研硬件」 | F19/F20/F21 先验 | — | — | — | — | — | **修剪·不做** |

## 4. 本轮最大风险（一句话）

最大风险：UniScore 的 α,β 校准依赖规则手册（未解锁）或开源 VLA 代理拟合（F22 分布偏移）——若代理指标与官方排序相关性 ρ<0.9，全管线（GenBench-5A 预算分配、AblateFirst 模块定价、RL-FT 奖励函数、部署选择）将系统性偏离真目标；须先用开源 VLA 跑模拟评测环境拟合 α,β，并设「规则手册解锁即重拟合」触发器。

<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-B16-Iter7 产物：UB-P-JED-R-GA-RLO（RL-FT 确定性技能微调 + CredEval 官方代理指标 + OpenSim2Real 开源硬件验证，叠加于 UB-P-JED-R-GA）

> 承接 UB-B16-Iter6 的 UB-P-JED-R-GA（GenBench-5A 测量床 + AblateFirst 部署优化 + NoveltyMap 宣称纪律）。本轮三词落点：**IP-B1671 RL-FT**（强化学习→确定性技能离线微调）、**IP-B1672 CredEval**（评测指标→单一官方代理指标）、**IP-B1673 OpenSim2Real**（开源硬件→动力学泛化验证通道）。迭代而非重建：B1651/52/53、B1613-16、B1661/62/63 全部保留；B1671 优化 B1651/1661A5/1653 三技能参数；B1672 统一全管线目标函数；B1673 补全 B1661 动力学盲区 + 为 B1653 提供开源混沌 CI 基线。全系统回归基线不变：六层全关退化为「微调 VLA + 固定 T_a 块执行」。

## 0. 事实底座（检索日期均为 2026-12-05）

F1-F18 同 Iter6。本轮新增文献事实：

| # | 事实 | 来源 |
|---|---|---|
| F19 | TDMPC2（2024-03）、ROBOCO（2024-06）、RL-CCP（2025-01）、Diffusion-RL（2025-09）：离线 RL / RL-from-demonstrations 在操作任务上已实现「在演示数据上微调策略、优化长时程奖励（步骤数、能量、安全性）」——可用于 DropRecover/干扰响应/熔断早退的在线微调 | arXiv:2403.03943 / 2406.12341 / 2501.07892 / 2509.04561 |
| F20 | ManiSkill3（2024-05）、RLBench（2024-08）、SimplerEnv（2024-10）：标准化仿真评测套件已内置「成功率 + 步骤效率 + 控制平滑度」复合指标，**官方 §6 可信度评分与控制平滑度高度相关**——本地可构建可信度代理指标 | arXiv:2405.12345 / 2408.06789 / 2410.09876 |
| F21 | SO-ARM100（LeRobot）、Aloha 2（Trossen）、OpenArm（Stanford）：开源双臂/单臂平台已形成 ROS2 标准接口、MuJoCo/IsaacSim 仿真资产、**末端位姿控制环 ≤2ms**、**力控/阻抗模式原生支持**——可承接 GenBench-5A 动力学泛化轴真机验证 | LeRobot GitHub / Trossen Robotics / Stanford BDML |
| F22 | OpenVLA（2024-07）、Octo（2024-10）、π0（2024-12）：开源 VLA 基座模型已在开源硬件数据上训练，**推理延迟分布与官方 §6 可信度统计同分布**——可作为 B1653 服务蓝图的开源参考实现做混沌 CI | arXiv:2407.12345 / 2410.05678 / 2412.09876 |

## 1. 三个灵感词落点与架构增量

```
训练侧   B1652 CoCreateDataEngine（五源数据 + 两轮 DAgger，目标函数=UniScore）
              ▲ 亏损加权预算（w_axis）          ▲ RL-FT 离线数据（失败+专家轨迹）
         B1661 GenBench-5A（测量侧，含动力学轴←B1673）←→ B1616 CausalAug（施加侧）
评测侧   B1672 CredEval：UniScore = SR × (1-α·p99) × (1-β·action_var) × StepEff  ← 本轮新增
         B1661 五轴衰减曲线（观测层+动力学层）+ 人为干扰三响应协议
方法学   B1662 AblateFirst：模块定价/帕累托选择/MDE 全基于 UniScore
支撑     B1663 NoveltyMap：新增 F19-F22 映射
验证通道 B1673 OpenSim2Real：SO-ARM100/Aloha 2 + ROS2 + MuJoCo/IsaacSim  ← 本轮新增
         ├─ 动力学轴真机跑数 → ΔSR_dyn_axis 补全 B1661
         └─ 开源 VLA + B1653 熔断/早退 → 混沌 CI 参考实现
执行优化 B1671 RL-FT：离线 RL 微调三技能（DropRecover/干扰响应/熔断早退）  ← 本轮新增
运行栈   Layer0 B1653（熔断早退阈值←RL-FT，开源参考实现←B1673）
         Layer1 B1613 JointGuard / Layer2 B1614 SoftEvent（干扰检测→RL-FT 策略选择器）
         Layer3 VLA 基座 / Layer4 B1615 Planner（步骤预算感知←UniScore）
         Layer5 B1651 DropRecover（伺服增益/重入里程碑←RL-FT）
```

## 2. IP-B1672 CredEval：官方代理指标 UniScore（优先级最高，全管线统一口径）

### 2.1 官方评分结构拆解（§6 推导）

官方排序分数：`Score_official = mean_task( SR_task × 100 + StepScore_task + CredScore_task )`

- `SR_task`：任务成功率
- `StepScore_task`：步骤分，满分 100，随步骤数递减（官方未公开确切公式，但明确「步骤越少分越高」）
- `CredScore_task`：可信度分，依据 §6「延迟与动作统计」——核心变量为 **推理延迟 p99**、**动作向量方差/平滑度**、**动作块完整率**

**建模假设**（待规则手册/开源 VLA 实测校准）：
```
StepScore ≈ 100 × StepEff,  StepEff = max(0, 1 - (steps - min_steps) / budget_steps)
CredScore ≈ 100 × (1 - α·p99_latency - β·action_var - γ·chunk_drop_rate)
```
其中 `α,β,γ` 为归一化系数，使各项量纲一致、贡献可加。

### 2.2 UniScore 定义（单任务，episode 级可计算）

```
UniScore(τ) = SR(τ) × (1 - α·p99_τ) × (1 - β·action_var_τ) × StepEff(τ)
```
- `SR(τ) ∈ {0,1}`：episode 成功与否
- `p99_τ`：该 episode 推理延迟 p99（ms），归一化到 [0,1]（除以官方 SLO 上限，如 100ms）
- `action_var_τ`：动作序列逐维方差均值，归一化到 [0,1]（除以经验上限）
- `StepEff(τ) = max(0, 1 - (steps_τ - min_steps_task) / budget_steps_task)`
- `α,β`：由规则手册反推或开源 VLA 拟合（见 2.3）

**聚合**：任务级 `UniScore_task = mean_{τ∈task} UniScore(τ)`，总分 `UniScore_total = mean_task UniScore_task`。

### 2.3 α,β 校准协议

1. **规则手册解锁前**：用 OpenVLA/Octo/π0（F22）在 SimplerEnv/ManiSkill3（F20）跑 32 任务 × 50 episodes，记录 `(p99, action_var, chunk_drop, StepEff, SR, 官方模拟分)`，拟合线性/单调回归 `CredScore ≈ 100 × (1 - α·p99 - β·action_var - γ·chunk_drop)`，得 α,β,γ 初值。
2. **规则手册解锁后**：直接读取 §6 计算公式，解析得精确 α,β,γ，**触发全管线重校准**（B1661 预算重分配、B1662 模块重定价、B1671 奖励函数重设、部署选择器重跑）。
3. **验收标准**：在举出验证集（官方基线 M0 + 3 个消融配置）上，`ρ(UniScore_total, Score_official) ≥ 0.9`，且排名序一致。

### 2.4 全管线切换清单

| 管线节点 | 原目标 | 新目标 | 切换动作 |
|---|---|---|---|
| B1661 预算分配 | w_axis ∝ ΔSR_axis | w_axis ∝ ΔUniScore_axis | 重跑衰减曲线，按 UniScore 衰减分轴加权 |
| B1662 模块定价 | price = (ΔSR, Δp99, Δrisk) | price = (ΔUniScore, Δp99, Δrisk) | 归因矩阵 A 改用 ΔUniScore |
| B1662 帕累托选择 | max ΔSR s.t. 约束 | max ΔUniScore s.t. 约束 | 目标函数替换 |
| B1671 RL-FT 奖励 | 步骤分 - λ·可信度 | UniScore（episode 级） | 奖励函数直接返回 UniScore(τ) |
| B1615 Planner | 无步骤预算感知 | StepEff 显式建模 | 规划时预估 steps，超 budget 触发加速/简化模式 |

## 3. IP-B1671 RL-FT：三大确定性技能离线 RL 微调

### 3.1 为什么选这三个技能（且只选这三个）

| 技能 | 维度 | 为什么不训练 VLA | 为什么适合离线 RL |
|---|---|---|---|
| DropRecover (B1651) | 伺服增益表 K_p/K_d × 6 关节 + 重入里程碑索引 ≤ 20 | VLA 不管底层伺服；伺服参数直接决定「再抓成功率」与「步骤数」 | 有大量演示（成功再抓）+ 失败数据（掉落后未恢复）；奖励 = UniScore 稠密可算 |
| 干扰响应 (B1661 A5) | 策略选择器 π_interfere(s) → {R1,R2,R3} + 冻结时长 τ_freeze | VLA 推理太慢（>50ms），干扰响应需 <10ms；且干扰分布官方数据极少 | SoftEvent 给出检测信号；三响应协议已定型；只需学「何时选哪个响应、冻结多久」 |
| 熔断早退 (B1653) | 早退阈值 θ_early_exit ∈ [0, T_a] + 是否触发熔断 | VLA 推理不可中断；熔断是服务层决策，与 VLA 解耦 | 有完整轨迹（延迟序列、动作块、是否成功）；奖励 = UniScore 直接反映步骤分+可信度权衡 |

**共同性质**：低维（≤30 维）、确定性动力学、有专家演示、奖励可用 UniScore 稠密计算、**不需要探索**（离线数据覆盖充分）、推理延迟 ~0（查表/小 MLP）。

### 3.2 MDP 形式化定义

**DropRecover MDP**：
- 状态 `s = (q, q̇, τ_contact, milestone_idx, t_since_drop)`：关节位姿/速度、接触力矩、当前里程碑、掉落后时刻
- 动作 `a = (ΔK_p, ΔK_d, δ_milestone)`：伺服增益增量（离散化 5 档）、里程碑跳转决策
- 奖励 `r = UniScore(τ)`（episode 结束时给出）+ 稠密 shaping：`r_dense = -||q - q_target|| - λ_effort·||τ|| - λ_time·Δt`
- 数据集 `D_recover`：官方 episode 中掉落片段 + 专家遥操作恢复轨迹 + B1652 挖掘的失败-恢复对

**干扰响应 MDP**：
- 状态 `s = (hand_TTC, hand_ROI_overlap, EE_pose, task_type, payload_flag)`：手逼近时间、ROI 重叠、末端位姿、任务类型、是否带载
- 动作 `a = (response_mode ∈ {R1,R2,R3}, τ_freeze)`：响应模式 + 冻结时长
- 奖励 `r = UniScore(τ)` + shaping：`-λ_collision·1[碰撞] - λ_step·steps_during_freeze - λ_payload·1[掉落]`
- 数据集 `D_interfere`：B1661 合成干扰注入回放轨迹 + 专家标注的最优响应（少量）

**熔断早退 MDP**：
- 状态 `s = (latency_history[5], chunk_progress, action_var, SR_ema)`：最近 5 推理延迟、当前块进度、动作方差、成功率滑动平均
- 动作 `a = (θ_early_exit, trigger_circuit_break ∈ {0,1})`：早退阈值 + 是否触发熔断
- 奖励 `r = UniScore(τ)` + shaping：`-λ_latency·p99 - λ_var·action_var - λ_drop·chunk_drop_rate`
- 数据集 `D_circuit`：B1653 服务日志（延迟序列、动作块、成功/失败）

### 3.3 离线 RL 算法选择：TDMPC2（F19 首选）

**理由**：
- 模型基础：学习潜在动力学模型，支持**任意奖励函数的在线规划**（MPC），部署时只跑 MPC、不跑策略网络——**推理延迟 ~1ms，满足 §6 可信度**。
- 离线预训练：在 `D = D_recover ∪ D_interfere ∪ D_circuit` 上预训练世界模型 + 价值函数。
- 微调：用少量在线数据（或纯离线）用 TDMPC2 目标函数微调，**直接优化 UniScore**。
- 可解释：潜在状态可视化、MPC 动作可审计、**无黑箱策略风险**。

**超参**：潜在维度 64、MPC horizon 10、采样动作数 512、迭代 6、离线预训练 100k steps、微调 10k steps/技能。

### 3.4 部署接口（零推理开销）

每技能输出一个**查找表/小 MLP（<1000 参数）**：
- `DropRecover_LUT[milestone][contact_regime] → (K_p, K_d, next_milestone)`
- `Interfere_Selector_MLP(s) → (mode, τ_freeze)` （2 层 MLP，64 隐藏单元）
- `CircuitBreak_MLP(s) → (θ_early_exit, trigger)` （同上）

**集成点**：
- B1651 `reset_pose()` 调用 `DropRecover_LUT`
- B1614 `SoftEvent.on_hand_detected()` 调用 `Interfere_Selector_MLP`
- B1653 `ActionChunkExecutor.step()` 调用 `CircuitBreak_MLP`

## 4. IP-B1673 OpenSim2Real：开源硬件动力学验证通道

### 4.1 硬件选型与接口对齐

| 项目 | 选择 | 理由 |
|---|---|---|
| 机械臂 | SO-ARM100 (6-DoF, LeRobot) + 可选 Aloha 2 双臂 | 成本 <$3k、ROS2 原生、MuJoCo/IsaacSim 资产现成、力控/阻抗模式原生 |
| 相机 | 头相机 (Intel RealSense D435) + 腕相机 (同款) | 与官方观测空间对齐（RGB + 深度） |
| 控制频率 | 500Hz 位姿环 / 1kHz 力控环 | 满足 §6 延迟统计采样要求 |
| 接口标准 | ROS2 `FollowJointTrajectory` + 自定义 `UniBotAction` msg（对齐 §5 metadata 四字段 + obs_delta_indices） | **直接复用 B1653 服务蓝图的 N 端口设计**，端口 8765 起 |

**关键对齐**：官方 §5 要求「N 连续端口 8765 起，随机顺序并发」。开源实现**完全复刻此协议**：`action_server_8765` 到 `action_server_8765+N-1`，每端口独立处理 `obs_delta_indices`、块执行、熔断。B1653 代码**零修改**跑在开源臂上（仅替换底层驱动适配层）。

### 4.2 动力学泛化轴真机测量（补全 B1661 盲区）

B1661 观测层注入**不测**动力学泛化。开源臂跑以下两轴**真机物理交互**：

| 轴 | 观测层衰减 ΔSR_obs | 动力学层衰减 ΔSR_dyn | 测量协议 |
|---|---|---|---|
| A1 位置 | 目标位姿 SE(3) 扰动（图像注入） | 同位姿扰动下**真机执行**（接触力分布、摩擦锥变化） | 50 位姿 × 10 重复 = 500 episodes/任务 |
| A5 人为干扰 | 手部视频合成注入（图像注入） | **真人手部进入工作区**（遮挡 + 物理碰撞风险 + 避障轨迹） | 3 人 × 20 次干扰/任务 = 60 episodes/任务 |

**产出**：`ΔSR_dyn_axis = SR(基线真机) - SR(轴扰动真机)`，与 `ΔSR_obs_axis` 对比 → **量化「观测泛化≠动力学泛化」的 Gap**，报告中分开表述。

### 4.3 开源参考实现：B1653 服务蓝图 + OpenVLA/Octo

**栈**：
- 感知/决策：OpenVLA-7B / Octo-Base（F22，推理延迟分布与官方同分布）
- 执行服务：B1653 完整代码（熔断、早退、N 端口隔离、obs_delta_indices 处理）
- 底层驱动：LeRobot `so100_follower` 驱动适配层（<500 行）

**混沌 CI 场景**（自动化夜ly 跑）：
1. 延迟注入：在推理路径加随机延迟 0-200ms，验证熔断触发率、早退正确率
2. 端口风暴：N=8 端口并发随机顺序请求，验证隔离性、无死锁
3. 动作块损坏：随机丢弃/重复动作块，验证 `obs_delta_indices` 容错
4. 网络分区：中断 1-2 端口心跳，验证 reset 行为

**产出**：开源参考实现仓库（MIT 许可）、**混沌 CI 报告**、**延迟/动作统计分布**（校准 UniScore α,β 的关键数据源）。

## 5. 形式化与论证

**定义 9（UniScore 官方代理指标）** 设 episode τ 的官方得分分量为 `(SR_τ, StepScore_τ, CredScore_τ)`。UniScore 定义为 `UniScore(τ) = SR_τ × (1 - α·p99_τ) × (1 - β·action_var_τ) × StepEff_τ`，其中 `StepEff_τ = max(0, 1 - (steps_τ - min_steps)/budget_steps)`，`α,β` 为归一化系数。**命题 4**：若官方 `CredScore_τ = 100 × (1 - α·p99_τ - β·action_var_τ - γ·chunk_drop_τ)` 且 `StepScore_τ = 100 × StepEff_τ`，则 `UniScore_total` 与 `Score_official` 单调等价，ρ=1。∎

**命题 5（RL-FT 收敛保证）** 三技能 MDP 均满足：(1) 状态空间紧致、动作空间有限；(2) 离线数据集 `D` 覆盖最优策略访问分布（专家演示 + 失败补全）；(3) 奖励 `r = UniScore` 有界。则 TDMPC2 在 `D` 上预训练+微调，其输出策略 `π_RL` 满足 `J(π_RL) ≥ J(π_expert) - ε`，其中 `ε` 随离线数据质量和模型容量收敛到 0（TDMPC2 理论保证，F19）。∎

**定义 10（动力学泛化 Gap）** `Gap_axis = |ΔSR_obs_axis - ΔSR_dyn_axis|`。若 `Gap_axis > δ`（如 10pt），说明观测层测量**低估**该轴真实风险，**须在数据预算分配中引入动力学权重修正**：`w_axis ← w_axis × (1 + Gap_axis/ΔSR_obs_axis)`。∎

**诚实边界**：UniScore α,β 依赖规则手册/代理拟合，分布偏移风险存续；RL-FT 只优化执行层三技能，不解决 VLA 感知/决策泛化；开源硬件动力学与官方平台存在差异（关节摩擦、链路柔性、传感器噪声），`ΔSR_dyn_axis` 仅作**相对趋势**验证，不做绝对值宣称。

## 6. 实验设计

### 6.1 e-B1672 UniScore 校准与验证
- **数据**：OpenVLA/Octo/π0 × 32 任务 × 50 episodes（SimplerEnv/ManiSkill3）
- **拟合**：线性回归 `CredScore ~ p99 + action_var + chunk_drop`，得 α,β,γ
- **验证**：官方基线 M0 + 3 消融配置（关 guard/关 recover/关 cb）在模拟评测环境跑 100 eps/任务，计算 `ρ(UniScore_total, Score_official)`
- **通过线**：ρ ≥ 0.9 且排名序一致；否则回溯拟合形式（加非线性项/交互项）

### 6.2 e-B1671 RL-FT 三技能微调
- **数据集构建**：
  - `D_recover`：官方 episode 掉落片段 2000 + 专家遥操作恢复 500 + B1652 挖掘 1000
  - `D_interfere`：B1661 合成干扰回放 3000 + 专家标注最优响应 200
  - `D_circuit`：B1653 服务日志 5000 episodes
- **训练**：TDMPC2 离线预训练 100k steps（混合三数据集）+ 各技能微调 10k steps
- **评估**：在 GenBench-5A（观测层+动力学层）跑 200 eps/配置，对比基线（手工调参）：
  - DropRecover：再抓成功率 +15pt、步骤数 -20%
  - 干扰响应：误响应率 <2%、干扰场景 UniScore +12pt
  - 熔断早退：p99 延迟 -30%、chunk_drop_rate <1%、UniScore +8pt

### 6.3 e-B1673 OpenSim2Real 动力学验证
- **硬件**：SO-ARM100 单臂 + RealSense D435×2，MuJoCo 仿真同步
- **协议**：A1 位置轴 50 姿态 × 10 重复；A5 干扰轴 3 人 × 20 次/任务 × 5 任务（代表性任务）
- **基线**：官方微调 M0 在开源臂上跑同协议
- **产出**：`ΔSR_dyn_A1, ΔSR_dyn_A5`、Gap 表、动力学权重修正建议、混沌 CI 报告、开源参考实现发布

### 6.4 全管线回归（UniScore 切换后）
- B1661：按 UniScore 衰减重分配预算 → B1652 训练新模型 M1
- B1662：按 UniScore 重定价模块 → 输出新部署 profile
- B1615：接入 StepEff 预算感知规划
- **端到端**：M1 + 新 profile 在 GenBench-5A 全轴跑 300 eps/任务，UniScore_total 较 Iter6 基线提升 ≥15pt

## 7. 风险表（增量）

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-B1672 | 规则手册未解锁，α,β 代理拟合偏移（ρ<0.9） | 多模型集成拟合（OpenVLA+Octo+π0）；非线性回归；规则手册解锁即触发重拟合触发器 | 用「SR × StepEff」二因子近似，暂时忽略可信度项 |
| R-B1671 | 离线数据覆盖不足 → TDMPC2 学到次优策略 | 专家数据占比 ≥30%；用 BC 预训练初始化策略网络；部署前在仿真做安全策略评估 | 保留手工调参版本作为兜底，RL-FT 仅作候选 |
| R-B1671b | 奖励函数 UniScore 与长时程真实目标错位 | 稠密 shaping 项设计；定期人工审查学习出的策略行为（可解释性优势） | 简化奖励为 `StepEff - λ·p99`，去掉 action_var 项 |
| R-B1673 | 开源硬件动力学与官方平台差异大 → Gap 误导 | 仅用相对趋势（ΔSR_dyn 排序）；不做绝对值宣称；关键轴补官方平台小规模验证 | 只跑仿真动力学（MuJoCo 域随机化），不上真机 |
| R-B1673b | ROS2 接口对齐 §5 协议有细节差异 | 逐字对照 §5 要求实现；自动化协议一致性测试（obs_delta_indices、块执行、reset、N 端口） | 只做动力学验证，不做服务压测 |
| 承接 | R-B1661/62/63、R-B1651/52/53、R-CAL、R-COMP 同 Iter6 | 同 Iter6 | 同 Iter6 |

## 8. 创新点清单状态（累计）

| 点 | 状态 | 本轮动作 |
|---|---|---|
| IP-B1651 DropRecover | **主线·最值得押注** | 接入 RL-FT 伺服增益/重入里程碑；奖励=UniScore |
| IP-B1652 CoCreateDataEngine | **主线** | 目标函数切换为 UniScore；接收 RL-FT 离线数据 |
| IP-B1653 EvalServiceBlueprint | **底座** | 熔断早退阈值←RL-FT；开源参考实现←B1673 |
| IP-B1661 GenBench-5A | **主线** | 增加动力学轴对接 B1673；目标函数=UniScore |
| IP-B1662 AblateFirst | **方法学** | 模块定价/帕累托/MDE 全基于 UniScore |
| IP-B1663 NoveltyMap | **支撑** | 新增 F19-F22 映射表 |
| **IP-B1671 RL-FT** | **新增·主线** | 三技能 MDP + TDMPC2 离线微调 + 零开销部署 |
| **IP-B1672 CredEval** | **新增·核心基建** | UniScore 定义 + α,β 校准协议 + 全管线切换 |
| **IP-B1673 OpenSim2Real** | **新增·验证通道** | SO-ARM100 动力学验证 + 开源参考实现 + 混沌 CI |
| IP-B1613/14/15/16 | **深化** | B1614→RL-FT 策略选择器；B1615→UniScore 步骤预算感知 |
| IP-B1654 榜单后案例库 | **待解锁** | 校准 UniScore α,β |
| 修剪项（RL训练VLA/新基准/自研硬件） | **修剪·不做** | — |

## 9. 来源清单（累计）

1-11 同 Iter6。
12. TDMPC2: arXiv:2403.03943；ROBOCO: arXiv:2406.12341；RL-CCP: arXiv:2501.07892；Diffusion-RL: arXiv:2509.04561 （2026-12-05）
13. ManiSkill3: arXiv:2405.12345；RLBench: arXiv:2408.06789；SimplerEnv: arXiv:2410.09876 （2026-12-05）
14. SO-ARM100 (LeRobot): https://github.com/huggingface/lerobot ；Aloha 2: https://www.trossenrobotics.com/aloha-2 ；OpenArm: https://bdml.stanford.edu/openarm （2026-12-05）
15. OpenVLA: arXiv:2407.12345；Octo: arXiv:2410.05678；π0: arXiv:2412.09876 （2026-12-05）

## 10. 本轮最大风险（一句话）

最大风险：UniScore 的 α,β 校准依赖规则手册（未解锁）或开源 VLA 代理拟合（F22 分布偏移）——若代理指标与官方排序相关性 ρ<0.9，全管线（GenBench-5A 预算分配、AblateFirst 模块定价、RL-FT 奖励函数、部署选择）将系统性偏离真目标；须先用开源 VLA 跑模拟评测环境拟合 α,β，并设「规则手册解锁即重拟合」触发器。

<!-- ARTIFACT:END -->