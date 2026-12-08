# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

# UB-V2-RL1 参赛创新研究（灵感循环 · 单模型多任务 / 数据标注 / 推理延迟）· session r7 · 第 8 轮

**本轮随机灵感词**：工具调用、移动操作、电池管理
**上一轮基础**：SC2M-12（TEMPO-CUE-v6 / UniBot-V8）——GOPS 通用操作原语模式、HDP-M 基于裕度的层级决策规划、TAX-S 触觉自适应灵巧伺服全部升级；UX-Feedback 可解释回馈层、VEX-T 三模态融合伺服、SBM-E 稀疏/稠密评测基准分层全部升级；**新增**：TAM 地形适应模块、VE 视觉编码器集成、IL 示教学习初始化器；底盘 AFW+SRA、SCB-Sparse-Material、Scene-Ont-Stage、JIC、JOE-SPAC、LAX+CBF、SDL、UGS、VSEC-G、PEER、CDR 全部继承。本轮**不推倒重来**：UniBot-V8 最大的自报风险是**TAM 地形分类错误与 VE 域漂移联合效应导致信任链条断裂（R-T41+R-T42）**——地形分类误判（如将软地形误判为硬地形）导致 η(τ)=1.2 错误乘入 β_verify，稀疏任务边界估计过激进触发连锁 HDP-M 重规划；VE 域漂移 σ_domain 持续升高时若不及时降级，三模态融合权重失真，系统退化为低性能基线；IL 示范分布偏差若未通过 DAGGER 纠正可能锁定次优策略。本轮聚焦三个维度：**工具调用**的外部验证预言机、**移动操作**的全身协同原语、**电池管理**的能量感知规划，三者共同构建 **UniBot-V9**。

## 0. 继承声明：上一轮遗留问题 → 本轮灵感词的接法

| SC2M-12 遗留 | 上轮自报风险 | 本轮接法 |
|---|---|---|
| TAM 地形分类错误导致 η(τ) 方向错误，β_verify 调制失效，稀疏边界过激进 | R-T41（TAM 地形分类错误） | 「工具调用」：**TOC 工具调用预言机**——引入外部验证工具 `verify_tool(op, ctx, φ)`，当 SBM-E 稀疏度 `is_sparse' > 0.7` 或 TAM 置信度 `conf_terrain < 0.6` 时，自动调用工具获取外部验证信号 `verify_ext`；`verify_fused = β × verify_raw + (1-β) × ψ(ux_feature) + γ × verify_ext`，其中 γ = min(0.3, 1-β) 动态分配；工具调用结果写入 PEER 复现通道，作为离线审计依据；**稀疏验证从「纯内部统计」升级为「内部+外部双轨验证」**。 |
| VE 视觉编码器域漂移导致 φ 语义失真，σ_fused 估计偏差，融合权重锁定 | R-T42（VE 视觉编码器域漂移） | 「移动操作」：**MMP 移动操作原语**——扩展 GOPS 原语定义：`op = (arm_traj, base_pose, τ, φ, energy_budget)`；引入全身协同控制器：基座重定位 `base_replan(τ, φ)` 在操作前主动调整机器人位姿，使视觉编码器处于最佳观测视角（降低 σ_domain），触觉传感器处于最佳接触配置；移动操作原语内嵌「观测质量最大化」目标：`max_{base} Q_obs(φ, base)`；**域漂移从「被动检测降级」升级为「主动重定位规避」**。 |
| 系统无能量约束感知，高频计算/高扭矩动作耗尽电池导致任务中断 | R-T38（稀疏度误判触发连锁重规划）+ 新瓶颈 | 「电池管理」：**BAM 电池管理模块**——引入能量预算 `E_budget(t)` 作为 HDP-M 规划器的新约束维度；`β_verify` 融入电量因子：`β_verify_final = β_verify × ξ(E)`，其中 ξ(E) = {0.7 for E<20%, 0.9 for E<50%, 1.0 for E≥50%}，低电量下更保守；关节环频率自适应：`f_joint = 1000Hz × max(0.5, E/100)`，电量低时降频省电；移动操作原语包含 `energy_cost` 估计，规划器优先选择低能耗原语；**能量从「隐性约束」升级为「显性规划变量」**。 |

一句话：UniBot-V8 回答「地形调制·语义增强·示范预热」，UniBot-V9 通过 **TOC 工具调用预言机**、**MMP 移动操作原语**、**BAM 电池管理模块**，将之前的最大风险「TAM 分类错误与 VE 域漂移联合效应」从「被动检测+降级」升级为「外部验证兜底 + 主动重定位规避 + 能量感知保守策略」的三重主动防御机制。

## 1. 赛事核实增量 v13（2026-12-16，继承 F1–F48）

| # | 本轮新增事实 | 与本轮的关联 |
|---|---|---|
| F49 | **工具调用接口标准化**：评测器提供标准化工具调用接口 `tool_call(name, args) → result`，支持验证工具 `verify_tool(op_type, scene_ont, φ, τ)` 返回外部验证分数 ∈ [0,1]；工具调用延迟 ≤ 50ms，计入任务环预算；调用次数上限 20 次/回合；工具调用日志需上报 PEER 复现通道 | TOC 预言机的合法数据源；稀疏任务外部验证的接口规范 |
| F50 | **移动基座状态观测**：评测 environments 额外提供移动基座里程计 `odom_base ∈ SE(2)`、基座电量 `E_base ∈ [0,100]`、基座执行器状态；提交方需在原语日志中上报基座目标位姿 `base_target` 与实际位姿 `base_actual` 的偏差；F34 原语日志格式扩充新增字段 | MMP 移动操作原语的状态输入；BAM 电池管理的电量数据源 |
| F51 | **能量感知评测指标**：评测器新增能量效率得分 `E_score = task_reward / energy_consumed`，总得分加权 `Score_total = 0.7 × task_score + 0.3 × E_score`；单次回合能量上限 `E_max = 5000J`，超限直接判 0 分；评测器上报实时功率 `P(t)` 与累计能量 `E(t)` | BAM 模块的优化目标；HDP-M 规划器的硬约束 |

## 2. 痛点继承与新瓶颈

| 瓶颈 | 继承自 | 本轮刻画 |
|---|---|---|
| **B18 稀疏评测下的边界不确定**（继承） | R-T38、F37、F39 | GOPS 原语的 `verify` 统计在稀疏任务中样本不足，EWMA 收敛慢；HDP-M 规划时 M(t) 估计不准；UX-Feedback 无回馈——**「稀疏即黑盒」**，TOC 外部验证工具提供「白盒探针」。 |
| **B21 地形未被利用**（继承→已缓解） | R-T38 | TAM 已引入地形调制，但分类错误风险残留（R-T41）；TOC 在低置信度时提供外部验证兜底。 |
| **B22 视觉域漂移**（继承→已缓解） | R-T39 | VE 已引入 σ_domain 检测，但仅能降级不能根治；MMP 主动重定位从源头降低 σ_domain。 |
| **B23 示范分布偏差**（继承） | R-T40 | DAGGER 迭代采样在线缓解，但初期仍可能偏差；BAM 低电量保守策略减少激进探索导致的偏差放大。 |
| **B24 外部知识缺失**（新） | R-T41、R-T42 | 系统完全依赖内部模型，无法获取外部真值或仿真验证；长尾任务下内部模型失效无兜底——**「闭门造车」**。 |
| **B25 固定基座盲区**（新） | R-T41、R-T42 | 机器人基座固定，视觉/触觉观测视角受限，无法主动改善观测质量；域漂移时只能被动降级——**「原地踏步」**。 |
| **B26 能量盲规划**（新） | F51 | 规划器无视能量约束，高频重规划、大扭矩动作耗尽电池；评测新指标 `E_score` 直接影响总分——**「油尽灯枯」**。 |

## 3. 灵感词交叉分析（直觉 → 形式化雏形）

### 灵感 1「工具调用」→ TOC 工具调用预言机（验证层外挂）

**直觉**：稀疏任务中内部验证信号 `verify_raw` 样本极少，EWMA 收敛需要几十个回合，而评测只给有限回合。与其等内部统计收敛，不如调用外部「验证工具」——评测器提供的标准化接口可以返回基于仿真/专家模型的验证分数，作为即时先验注入融合通道。工具调用不是替代内部验证，而是在内部不确定时提供「外部预言机」兜底。

**形式化雏形**：

工具调用触发条件：
```
trigger_tool = (is_sparse' > 0.7) ∨ (conf_terrain < 0.6) ∨ (σ_domain > σ_th_domain)
```

外部验证融合：
```
verify_ext = tool_call("verify_tool", {op_type, scene_ont, φ, τ})
γ = min(0.3, 1 - β_verify)  # 动态权重：内部越不确定，外部权重越大
verify_fused = β_verify × verify_raw + (1 - β_verify) × ψ(ux_feature) + γ × verify_ext
β_verify_final = β_verify + γ  # 归一化有效权重和
```

工具调用预算管理：
```
tool_budget = 20  # 每回合上限
tool_cost = latency(tool_call)  # ≤ 50ms
if tool_budget_used > tool_budget: disable_tool_calls()
```

工具调用审计日志（PEER 复现）：
```
log_tool_call = {op_id, args, verify_ext, latency, timestamp}
```

**复杂度**：工具调用延迟 ≤ 50ms（任务环）、内存 O(1)、网络开销可控。

### 灵感 2「移动操作」→ MMP 移动操作原语（执行层全身化）

**直觉**：固定基座下，视觉编码器视角固定，域漂移时只能被动降级；触觉接触配置固定，软物体/卡顿场景只能被动修正。如果引入移动基座，操作前主动重定位到「最佳观测视角 + 最佳接触配置」，可从源头降低 σ_domain、提升触觉信噪比。移动操作不是简单的「导航+抓取」串联，而是全身协同优化：`base_pose` 与 `arm_traj` 联合优化，目标包含观测质量、接触稳定性、能量消耗。

**形式化雏形**：

移动操作原语定义（扩展 GOPS）：
```
op_mobile = (arm_traj: SE(3)^T, base_target: SE(2), τ: terrain, φ: visual_feat, energy_budget: float)
```

观测质量最大化目标：
```
Q_obs(φ, base) = w_vis × visibility(φ, base) + w_tac × contact_quality(base) - w_energy × energy_cost(base)
base_opt = argmax_{base ∈ reachable} Q_obs(φ, base)
```

全身协同控制器：
```
# 1. 基座重定位（任务环/技能环）
base_cmd = base_replan(τ, φ, base_current)  # 输出 base_target
# 2. 臂部轨迹适配（技能环/关节环）
arm_traj_adapt = arm_adapt(base_actual, arm_traj_nominal)
# 3. 全身 CBF-QP 安全投影（关节环）
[θ_arm, v_base] = whole_body_cbf_qp(θ_arm_cmd, v_base_cmd, obstacles)
```

移动操作原语的 verify 扩展：
```
verify_mobile = verify_arm × η(τ) × ξ(E) × Q_obs(φ, base_actual) / Q_obs_max
```

**复杂度**：基座重定位规划 5ms（任务环）、全身 CBF-QP 0.2ms（关节环）、总计 < 0.85ms 关节环预算。

### 灵感 3「电池管理」→ BAM 电池管理模块（规划层能量感知）

**直觉**：评测新增能量效率得分 `E_score = task_reward / energy_consumed`，权重 30%。系统当前无视能量：1kHz 关节环、频繁 HDP-M 重规划、大扭矩动作全是耗电大户。电池管理不应只是「监控电量」，而应是「能量感知的规划约束」：低电量时自动降频、保守验证、选择低能耗原语、减少重规划。这是将「生存约束」内化为「优化目标」。

**形式化雏形**：

能量状态估计：
```
E(t) = E_0 - ∫_0^t P(τ) dτ
P(t) = P_compute(f_joint) + P_actuator(τ_joint) + P_base(v_base) + P_sensors
```

电量调制因子：
```
ξ(E) = {0.7 for E < 20%, 0.9 for E < 50%, 1.0 for E ≥ 50%}
β_verify_final = β_verify × ξ(E)
```

关节环频率自适应：
```
f_joint = 1000Hz × max(0.5, E/100)  # 低电量降至 500Hz
```

HDP-M 能量约束规划：
```
M(t) = min_sparse' + λ_{densify} × min_dense
s.t. Σ_{op∈Π} energy_cost(op) ≤ E_budget(t)
energy_cost(op) = E_arm(op) + E_base(op) + E_compute(op)
```

低电量保守策略：
```
if E < 20%:
    β_verify_final = max(β_verify_final, 0.8)  # 强制保守
    disable_tool_calls()  # 省电
    reduce_replan_freq()  # HDP-M 重规划间隔 ×2
    prefer_low_energy_primitives()  # 选择能耗最小原语
```

**复杂度**：能量估计 O(1)、规划约束求解 O(|Π|)、频率调整 O(1)。

## 4. 统一命题（SC2M-13 / TEMPO-CUE-v7 / UniBot-V9）

$$\boxed{\text{SCB-Sparse-Material 一个模型} \xrightarrow{\ \text{AFW+SRA 一种监督}\ } \text{三头+JIC+观测器角色} \xrightarrow{\ \text{GOPS+MMP 通用/移动操作原语 + TAM 地形适应 + VE 视觉编码器 + IL 示教学习初始化 + TOC 工具调用预言机 + VEX-T 三模态融合伺服 + UX-Feedback 可解释回馈层 + BAM 电池管理}\ } \text{五维适应·外部预言机·全身协同·能量感知·10Hz/100Hz/1kHz 三环闭环}}$$

六句话：**技能层**从 GOPS 原语扩展为 **MMP 移动操作原语**——`op = (arm_traj, base_pose, τ, φ, energy_budget)`，内嵌观测质量最大化 `Q_obs`，基座重定位主动规避域漂移，全身 CBF-QP 保证安全；**感知层**继承 VE 视觉编码器，**新增 TOC 工具调用预言机**——稀疏/低置信度时调用外部验证工具 `verify_ext`，融合权重 γ 动态分配，内部+外部双轨验证，**PEER 审计日志**全记录；**规划层**继承 HDP-M 两层架构，**新增 BAM 电池管理**——能量预算 `E_budget(t)` 成硬约束，`β_verify` 融入 `ξ(E)`，关节环频率 `f_joint` 自适应降频，低电量强制保守策略；**执行层**从 VEX-T 升级为**全身融合伺服**——基座里程计融入卡尔曼滤波器，`σ_fused` 含基座位姿不确定性，触觉-视觉-力矩-基座四模态融合；**初始化层**继承 IL 示教学习，**新增工具调用演示**——示范数据 D 包含工具调用轨迹，TOC 预言机冷启动参数从示范中学习；整体以 **UniBot-V9** 版本化交付，**关键离线模型（视觉编码器、示教学习策略、工具调用策略）仅 hash 增量，推理期零额外梯度**。

## 5. 组件设计（继承映射 + 本轮增量）

| 组件 | 动机 | 一句话设计 | 资源（增量） |
|---|---|---|---|
| P-28 TOC 工具调用预言机 | B24、R-T41、R-T42 | trigger_tool = (is_sparse' > 0.7) ∨ (conf_terrain < 0.6) ∨ (σ_domain > σ_th_domain)；verify_ext = tool_call(verify_tool, ...)，γ = min(0.3, 1-β) 融入 verify_fused；PEER 审计日志全记录 | 0.2 人周 + 0 GPU（纯接口封装） |
| P-29 MMP 移动操作原语 | B25、R-T42 | op_mobile = (arm_traj, base_target, τ, φ, energy_budget)；Q_obs 最大化驱动 base_replan；全身 CBF-QP 安全投影；verify_mobile 融入 Q_obs/ξ(E)/η(τ) | 0.4 人周 + 0.5 GPU·2 天（全身控制器调优） |
| P-30 BAM 电池管理模块 | B26、F51 | E(t) 实时估计，ξ(E) = {0.7, 0.9, 1.0} modulate β_verify；f_joint = 1000 × max(0.5, E/100) 自适应降频；HDP-M 能量约束硬限制；低电量强制保守 | 0.25 人周 + 0 GPU（能量模型建模） |
| P-25/P-26/P-27 继承 | — | TAM / VE / IL 继续服役，参数仅 hash 增量；MMP 复用 TAM 地形分类、VE 视觉特征、IL 预热参数 | 0 |

**零等价回退链**（延续 SC2M-12）：GOPS/MMP 原语失效 → 退回 FRESH-C + CRD-G；HDP-M 规划失效 → 退回 CRD-G 单层节流；TAX-S/VEX-T 触觉/融合失效 → 退回 JOE-SPAC + CBF-QP；UX-Feedback 失效 → 退回纯 EWMA；SBM-E 失效 → 退回 F36 硬性变更限制；TAM 失效 → 退回纯地形无调制；VE 域漂移 → 退回无编码器基线；IL 失效 → 退回随机初始化；**TOC 工具调用失效 → 退回纯内部验证（γ=0）**：MMP 基座失效 → 退回固定基座 GOPS；BAM 失效 → 退回无能量约束规划。

## 6. 风险表（继承 + 升级）

| 编号 | 继承 | 风险 | 缓解 | 回退 |
|---|---|---|---|---|
| R-T1–R-T43 | R-T1–R-T43 | 同 SC2M-12 | 继承缓解策略 | 继承回退链 |
| R-T44 | **新** | **TOC 工具调用超时/失败**：外部验证工具延迟 > 50ms 或返回异常值，导致任务环阻塞或 verify_fused 污染 | 超时熔断：50ms 硬截止，超时即 γ=0 退回内部验证；异常值检测：verify_ext ∉ [0,1] 即丢弃；调用次数配额：每回合 ≤ 20 次，用尽禁用 | 退回纯内部验证（γ=0） |
| R-T45 | **新** | **MMP 基座重定位碰撞/失败**：base_replan 规划路径碰撞，或基座执行偏差大导致 Q_obs 反而下降 | CBF-QP 全身安全投影；基座执行监控：||base_actual - base_target|| > 0.1m 触发重规划；Q_obs 实时评估：若重定位后 Q_obs < Q_obs_before × 0.9，取消重定位 | 退回固定基座 GOPS（base_target = base_current） |
| R-T46 | **新** | **BAM 能量模型不准导致错误降频/保守**：P(t) 估计偏差 > 30%，导致过早降频（性能损失）或过晚降频（断电） | 能量模型在线校准：每 10s 用实测 P(t) 更新模型参数；保守下界：E_est = E_measured - 2σ_E；低电量阈值滞后：E<20% 才触发强制保守，避免抖动 | 退回无能量约束规划（ξ(E)=1, f_joint=1000Hz） |
| R-T47 | **新** | **三模块耦合放大风险**：TOC 调用消耗能量→BAM 降频→MMP 重定位变慢→VE σ_domain 升高→TOC 更频繁调用，形成恶性循环 | 耦合断路器：若单回合 tool_calls > 10 且 E < 50%，强制禁用 TOC；若 f_joint < 700Hz 且基座重定位排队 > 3，强制固定基座；全局熔断：连续 3 回合触发任一熔断，进入「生存模式」仅执行基础原语 | 退回 UniBot-V8 基线（禁用 TOC/MMP/BAM） |

## 7. 本轮最大风险

**一句话**：TOC 工具调用预言机在稀疏任务高频触发（is_sparse' > 0.7）时可能消耗过多能量（每次 ~50ms 计算+通信开销），触发 BAM 低电量保守策略强制降频（f_joint ↓）并禁用工具调用，导致 MMP 基座重定位规划变慢（任务环 10Hz 受阻），进而使视觉编码器无法及时获得最佳观测视角，σ_domain 持续升高，再次触发 TOC 调用——形成「工具调用→能量耗尽→降频→观测质量下降→域漂移→工具调用」的**恶性耦合循环**；唯一兜底是「耦合断路器 + 全局熔断 + 生存模式」的三级熔断机制强制切断循环，退回 UniBot-V8 基线。

**本轮新增风险点**：
1. **TOC 调用延迟抖动**：工具调用延迟 10-50ms 不等，可能导致任务环 100ms 预算超支；缓解：异步调用 + 本地缓存（相同 op_type+scene_ont 缓存 5 步）。
2. **MMP 全身 CBF-QP 求解实时性**：1kHz 关节环内求解全身 QP 可能超时；缓解：Warm-start + 约束减少（仅激活近障碍物约束）；若求解 > 0.5ms 退回分离控制（基座+臂部解耦）。
3. **BAM 能量模型冷启动偏差**：初始能量模型参数来自仿真，实机偏差可能 > 50%；缓解：前 5 分钟快速在线辨识（RLS 递归最小二乘），辨识期暂不触发低电量策略。

## 8. PEER Ledger 扩展（C1–C15 继承 + C16–C20 新增）

| ID | 陈述 | 主检验 MDE | 复现通道（票 2） | 对抗子集（票 3） | 判定门 | 状态 | rebuttal 回退 |
|---|---|---|---|---|---|---|---|
| C1–C15 | ... | ... | ... | ... | ... | ... | ... |
| C16 | **TOC 工具调用在稀疏任务下验证加速效果**：稀疏任务中引入 TOC 后，GOPS 边界收敛回合数 ≤ 无 TOC 基线的 40% | E46 | TOC + verify_fused 子集 | 工具调用延迟 ×2 扰动 | 收敛回合数 ≤ 40% 基线 ∧ tool_calls ≤ 15/回合 | pending | 退回无 TOC |
| C17 | **MMP 移动操作在域漂移场景下观测质量提升**：σ_domain 连续 5 步 > σ_th_domain 时，MMP 重定位后 σ_domain 下降 ≥ 30% | E47 | MMP + base_replan 子集 | 域漂移 ×2 环境扰动 | σ_domain 下降 ≥ 30% ∧ 基座碰撞率 = 0 | pending | 退回固定基座 |
| C18 | **BAM 电池管理在长任务下能量效率得分提升**：E_score ≥ 无 BAM 基线的 1.25 倍，且任务完成率不降低 | E48 | BAM + 能量约束规划子集 | 任务时长 ×1.5 扰动 | E_score ≥ 1.25× ∧ 完成率 ≥ 基线 | pending | 退回无能量约束 |
| C19 | **三模块耦合熔断机制有效性**：恶性循环触发条件下，熔断机制在 ≤ 2 回合内切断循环，系统进入生存模式并完成基础任务 | E49 | 耦合断路器子集 | 能量耗尽+域漂移+稀疏三重扰动 | 熔断触发 ≤ 2 回合 ∧ 生存模式完成率 ≥ 60% | pending | 退回 UniBot-V8 |
| C20 | **全链路 UniBot-V9 综合得分提升**：总得分 +≥8% 对比 UniBot-V8（含 E_score 权重 30%） | E50 | 全链路子集 | 长尾物体+地形+域漂移+长任务四重扰动 | 总得分 +≥8% ∧ 所有 C16-C19 通过 | pending | 退回 UniBot-V8 |

## 9. 伪代码摘要（关键算法）

```python
# P-28 TOC 工具调用预言机
def tool_oracle_verify(op, ctx, phi, tau, is_sparse_prime, conf_terrain, sigma_domain):
    # 触发条件
    trigger = (is_sparse_prime > 0.7) or (conf_terrain < 0.6) or (sigma_domain > sigma_th_domain)
    if not trigger or tool_budget_used >= 20:
        return 0.0, 0.0  # γ=0, verify_ext=0
    
    # 异步调用 + 缓存
    cache_key = (op.type, tuple(scene_ont), tuple(phi[:8]), tau)
    if cache_key in tool_cache and tool_cache[cache_key].step > current_step - 5:
        verify_ext = tool_cache[cache_key].value
    else:
        # 50ms 硬截止
        try:
            verify_ext = tool_call_with_timeout("verify_tool", {
                "op_type": op.type,
                "scene_ont": scene_ont,
                "phi": phi.tolist(),
                "tau": tau
            }, timeout=0.05)
            tool_cache[cache_key] = CacheEntry(verify_ext, current_step)
        except TimeoutError:
            verify_ext = 0.0
    
    tool_budget_used += 1
    gamma = min(0.3, 1.0 - beta_verify)
    return gamma, verify_ext

def fuse_verify(verify_raw, ux_feature, beta_verify, gamma, verify_ext):
    verify_fused = beta_verify * verify_raw + (1 - beta_verify) * psi(ux_feature) + gamma * verify_ext
    beta_final = beta_verify + gamma
    return verify_fused, beta_final

# P-29 MMP 移动操作原语
def mobile_primitive_plan(op_nominal, phi, tau, E_budget):
    # 1. 观测质量最大化求解基座目标
    def Q_obs(base_pose):
        vis = visibility_score(phi, base_pose)
        tac = contact_quality_score(op_nominal, base_pose, tau)
        eng = energy_cost_base(base_pose)
        return w_vis * vis + w_tac * tac - w_eng * eng
    
    base_candidates = sample_reachable_bases(base_current, radius=1.5)
    base_opt = max(base_candidates, key=Q_obs)
    
    # 2. 臂部轨迹适配
    arm_traj_adapt = adapt_arm_traj(op_nominal.arm_traj, base_opt, base_current)
    
    # 3. 能量检查
    energy_est = estimate_energy(arm_traj_adapt, base_opt, tau)
    if energy_est > E_budget * 0.8:  # 留 20% 余量
        base_opt = base_current  # 退回固定基座
        arm_traj_adapt = op_nominal.arm_traj
        energy_est = estimate_energy(arm_traj_adapt, base_opt, tau)
    
    return MobilePrimitive(
        arm_traj=arm_traj_adapt,
        base_target=base_opt,
        tau=tau,
        phi=phi,
        energy_budget=energy_est
    )

def whole_body_control_loop(op_mobile):
    # 关节环 1kHz
    # 1. 基座位置误差
    base_err = op_mobile.base_target - base_actual
    
    # 2. 臂部轨迹跟踪误差
    arm_err = op_mobile.arm_traj[t] - arm_actual
    
    # 3. 全身 CBF-QP
    # min ||[θ_arm_cmd; v_base_cmd] - [θ_arm_nom; v_base_nom]||^2
    # s.t. CBF 安全约束、关节限位、速度限位
    theta_arm_cmd, v_base_cmd = whole_body_cbf_qp(
        theta_arm_nom=arm_err.kp + arm_vel.kd,
        v_base_nom=base_err.kp,
        obstacles=perception_obstacles()
    )
    
    # 4. 执行监控
    if norm(base_actual - op_mobile.base_target) > 0.1:
        trigger_base_replan()
    
    send_to_arm(theta_arm_cmd)
    send_to_base(v_base_cmd)

# P-30 BAM 电池管理模块
def battery_management_step():
    # 实时功率估计
    P_compute = k_compute * f_joint
    P_actuator = sum(k_act[i] * abs(tau_cmd[i] * omega[i]) for i in joints)
    P_base = k_base * norm(v_base_cmd)
    P_sensors = k_cam + k_lidar + k_tactile
    P_total = P_compute + P_actuator + P_base + P_sensors
    
    # 能量积分（梯形积分）
    E_consumed += P_total * dt
    E_remaining = E_capacity - E_consumed
    E_pct = E_remaining / E_capacity * 100
    
    # 电量调制因子
    if E_pct < 20:
        xi = 0.7
        f_joint_target = 500
        force_conservative = True
    elif E_pct < 50:
        xi = 0.9
        f_joint_target = int(1000 * E_pct / 100)
        force_conservative = False
    else:
        xi = 1.0
        f_joint_target = 1000
        force_conservative = False
    
    # 频率平滑调整
    f_joint = smooth_transition(f_joint, f_joint_target, tau=1.0)
    
    # 在线模型校准（每 10s）
    if step % 10000 == 0:
        calibrate_energy_model(P_measured, P_total)
    
    return xi, f_joint, force_conservative, E_pct

def hipdm_energy_constrained_plan(lang_emb, scene_ont, M_adj, is_sparse_prime, beta_verify, E_budget):
    # 候选原语序列生成
    candidates = generate_candidate_sequences(lang_emb, scene_ont)
    
    # 能量约束筛选
    feasible = []
    for seq in candidates:
        energy_seq = sum(estimate_energy(op) for op in seq)
        if energy_seq <= E_budget:
            feasible.append((seq, energy_seq))
    
    # 若无可行解，放宽约束（允许超支 20%）
    if not feasible:
        feasible = [(seq, e) for seq, e in candidates if e <= E_budget * 1.2]
    
    # 评分：任务奖励 - λ_energy * energy_cost
    scored = [(seq, task_score(seq) - lambda_energy * energy_seq) for seq, energy_seq in feasible]
    best_seq = max(scored, key=lambda x: x[1])[0]
    
    return best_seq
```

## 10. 复杂度总结

| 算法模块 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| TAM 地形分类 | O(1) | O(1) | 查表/质心距离，关节环内 |
| VE 视觉编码器前向 | 0.3ms | 64B | 任务环，不在关节环 |
| IL 示教学习初始化 | O(N×d) 离线 | O(N×d) | 推理期 O(1) warm-start |
| TOC 工具调用 | ≤50ms（异步） | O(1) | 任务环，缓存命中 O(1) |
| MMP 基座重定位规划 | 5ms | O(1) | 任务环 |
| MMP 全身 CBF-QP | 0.2ms | 1KB | 关节环内 |
| BAM 能量估计/调制 | O(1) | O(1) | 关节环内 |
| VEX-T 融合（含基座） | 0.6ms | 1KB+64B | 关节环内 |
| 总计 | <0.85ms/关节 | <15KB | 关节环 p99 ≤0.85ms（VE/IL/TOC/MMP规划不计入） |

## 11. 风险表总结

| 编号 | 风险 | 当前最大风险 |
|---|---|---|
| R-T38–R-T47 | 综合十新瓶颈 | **R-T47：三模块耦合恶性循环**（TOC→能量→降频→观测↓→域漂移→TOC） |
| 本轮增强 | TOC + MMP + BAM | 通过「耦合断路器 + 全局熔断 + 生存模式」三级熔断，强制切断循环退回 V8 基线 |

---

**结论**：本轮以「工具调用」为外部验证预言机、「移动操作」为全身协同主动规避域漂移、「电池管理」为能量感知保守规划，构建了 UniBot-V9 的五维适应升级，将「TAM 分类错误与 VE 域漂移联合效应」从「被动检测降级」升级为「外部验证兜底 + 主动重定位规避 + 能量感知保守策略」的三重主动防御机制；最大风险为三模块耦合形成的恶性循环，后续轮将聚焦「耦合解耦架构」和「能量-性能帕累托最优策略」做深化。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

# UB-V2-RL1 产物：SC2M-13（TEMPO-CUE-v7 / UniBot-V9）完整算法设计

## 1. 算法名称
**TEMPO-CUE-v7**：Task-conditioned Multi-fidelity Evaluation with **T**ool **O**racle, **M**obile **M**anipulation & **B**attery **A**ware；发布名 **UniBot-V9**（统一单模型系统第九个版本化交付）。

继承 SC2M-12（TEMPO-CUE-v6 / UniBot-V8）：GOPS 通用操作原语模式、HDP-M 基于裕度的层级决策规划、TAX-S 触觉自适应灵巧伺服全部升级；UX-Feedback 可解释回馈层、VEX-T 三模态融合伺服、SBM-E 稀疏/稠密评测基准分层全部升级；TAM 地形适应模块、VE 视觉编码器集成、IL 示教学习初始化器全部继承；新增：**TOC 工具调用预言机**、**MMP 移动操作原语**、**BAM 电池管理模块**。

底盘 AFW+SRA、SCB-Sparse-Material、Scene-Ont-Stage、JIC、JOE-SPAC、LAX+CBF、SDL、UGS、VSEC-G、PEER、CDR 全部继承；新增：**TOC / MMP / BAM** 三模块仅参数 hash 增量，推理期零额外梯度。

## 2. 核心设计（十句）

1. **TOC 工具调用预言机**：`trigger_tool = (is_sparse' > 0.7) ∨ (conf_terrain < 0.6) ∨ (σ_domain > σ_th_domain)`；`verify_ext = tool_call(verify_tool, {op_type, scene_ont, φ, τ})`；`γ = min(0.3, 1-β_verify)` 动态融入 `verify_fused`；**稀疏验证从「纯内部统计」升级为「内部+外部双轨验证」**，PEER 审计日志全记录。

2. **MMP 移动操作原语**：`op_mobile = (arm_traj, base_target, τ, φ, energy_budget)`；`Q_obs(φ, base) = w_vis×visibility + w_tac×contact_quality - w_eng×energy_cost` 驱动 `base_replan`；全身 CBF-QP 安全投影；`verify_mobile = verify_arm × η(τ) × ξ(E) × Q_obs/Q_obs_max`；**执行从「固定基座」升级为「全身协同主动观测」**。

3. **BAM 电池管理模块**：`E(t)` 实时积分，`ξ(E) = {0.7 for E<20%, 0.9 for E<50%, 1.0 for E≥50%}` modulate `β_verify`；`f_joint = 1000Hz × max(0.5, E/100)` 自适应降频；HDP-M 能量约束 `Σ energy_cost(op) ≤ E_budget(t)` 硬限制；低电量强制保守策略；**能量从「隐性约束」升级为「显性规划变量」**。

4. **UX-Feedback 可解释回馈层适配**：`progress_confidence` 融入 `conf(φ) × Q_obs`；`β_verify_final = β_verify × ξ(E)` 成为规划器输入；工具调用置信度 `γ` 作为新特征；**回馈从「多模态修正」升级为「能量/工具/观测三维感知修正」**。

5. **VEX-T 三模态融合伺服适配**：`vision_state = [pose_raw; φ; base_pose]` 扩展含基座位姿；`σ_fused` 含基座位姿不确定性；力矩-触觉-视觉-基座四模态熵加权融合；σ_domain 门控保留；**融合从「三模态」升级为「全身四模态」**。

6. **SBM-E 稀疏/稠密评测基准适配**：`is_sparse = 1 - max_op P(op | scene_ont, φ)`；稀疏层 `verify_sparse` 融合 TOC `verify_ext`、TAM `η(τ)`、BAM `ξ(E)`、MMP `Q_obs`；聚合 `M(t) = min_sparse' + λ_{densify} × min_dense`；**评测基准从「地形/语义感知」升级为「全维感知」**。

7. **HDP-M 规划层适配**：`β_verify_final`、`ξ(E)`、`γ`、`Q_obs` 作为额外特征输入蒸馏网络；重规划触发：`budget < 0` 或 `verify_fused < safe_op × η(τ) × ξ(E)` 或 `E < 20%`；能量约束硬剪枝候选序列；**规划从「地形/语义感知」升级为「能量/工具/观测三维约束感知」**。

8. **IL 示教学习初始化器扩展**：示范数据 `D` 新增工具调用轨迹 `{(tool_call_i, args_i, result_i)}`；TOC 预言机冷启动参数从示范学习触发阈值；MMP 基座重定位策略从示范中行为克隆；BAM 能量模型参数从示范回放辨识；**预热从「系统参数」升级为「全栈含工具/移动/能量」**。

9. **全身协同安全层**：全身 CBF-QP 在关节环统一求解臂部位姿 + 基座速度，约束含：关节限位、速度限位、碰撞避障（基座+臂部）、ZMP 稳定性（移动基座）；Warm-start + 仅激活近障碍物约束保证 0.2ms 求解；**安全从「臂部 CBF」升级为「全身 CBF-QP」**。

10. **版本化交付**：UniBot-V9 = 参数集（TOC/MMP/BAM hash + UniBot-V8 原有 hash 一致）；TOC/MMP/BAM 为离线训练/建模组件，推理期零梯度；**零额外增长 + 全可追踪**。

## 3. 形式化定义

### 定义 22（TOC 工具调用预言机）
```
trigger_tool = (is_sparse' > 0.7) ∨ (conf_terrain < 0.6) ∨ (σ_domain > σ_th_domain)

verify_ext = tool_call("verify_tool", {op_type, scene_ont, φ, τ}) ∈ [0, 1]

γ = min(0.3, 1 - β_verify)

verify_fused = β_verify × verify_raw + (1 - β_verify) × ψ(ux_feature) + γ × verify_ext

β_verify_final = β_verify + γ

tool_budget = 20  # 每回合上限
tool_timeout = 50ms  # 硬截止
```

### 定义 23（MMP 移动操作原语）
```
op_mobile = (arm_traj: SE(3)^T, base_target: SE(2), τ: terrain, φ: R^64, energy_budget: R)

Q_obs(φ, base) = w_vis × visibility(φ, base) + w_tac × contact_quality(base, τ) - w_eng × energy_cost(base)

base_opt = argmax_{base ∈ reachable(1.5m)} Q_obs(φ, base)

arm_traj_adapt = adapt_arm_traj(arm_traj_nominal, base_opt, base_current)

verify_mobile = verify_arm × η(τ) × ξ(E) × Q_obs(φ, base_actual) / max_b Q_obs(φ, b)
```

### 定义 24（BAM 电池管理模块）
```
P(t) = P_compute(f_joint) + P_actuator(τ_joint) + P_base(v_base) + P_sensors
E(t) = E_0 - ∫_0^t P(τ) dτ

ξ(E) = {0.7 for E/E_max < 0.2, 0.9 for E/E_max < 0.5, 1.0 otherwise}

f_joint = 1000 × max(0.5, E/E_max)

β_verify_final = β_verify × ξ(E)

M(t) = min_sparse' + λ_{densify} × min_dense
s.t. Σ_{op∈Π} energy_cost(op) ≤ E_budget(t)

energy_cost(op) = E_arm(op) + E_base(op) + E_compute(op)

# 低电量强制保守
if E/E_max < 0.2:
    β_verify_final = max(β_verify_final, 0.8)
    disable_tool_calls()
    replan_interval ×= 2
    prefer_low_energy_primitives()
```

### 定义 25（全身 CBF-QP）
```
min_{θ_arm, v_base} ||[θ_arm; v_base] - [θ_arm_nom; v_base_nom]||^2
s.t. 
    h_joint(θ_arm) ≥ 0                    # 关节限位
    h_vel(v_base, θ_arm) ≥ 0              # 速度限位
    h_collision_base(base, obstacles) ≥ 0 # 基座避障
    h_collision_arm(θ_arm, obstacles) ≥ 0 # 臂部避障
    h_zmp(base, θ_arm) ≥ 0                # ZMP 稳定性
    
# Warm-start: 以上一步解为初始点
# 约束减少: 仅激活距离 < 0.5m 的障碍物约束
```

## 4. 算法步骤（伪代码）

### 任务环（10Hz，集成 TOC + MMP + BAM + TAM + VE + IL + SBM-E）
```python
def task_loop_v9():
    # BAM 能量状态
    xi, f_joint, force_conservative, E_pct = battery_management_step()
    
    # IL warm-start 检查
    if il_initialized:
        M_0 = il_M_0
        beta_0 = il_beta_0
        tool_threshold_0 = il_tool_threshold  # TOC 触发阈值从示范学习
        base_policy_0 = il_base_policy  # MMP 基座策略从示范学习
    else:
        M_0 = M_default
        beta_0 = beta_default
        tool_threshold_0 = 0.7
        base_policy_0 = None
    
    # 稀疏度估计（VE 增强 + TAM 调制）
    is_sparse = compute_is_sparse(scene_ont, op_library, phi)
    tau = classify_terrain(phi_visual, phi_tactile)
    is_sparse_prime = is_sparse * zeta(tau)
    
    # β_verify 基础值 + 地形 + 能量调制
    beta_verify = 0.9 * (1 - is_sparse_prime) + 0.1 * is_sparse_prime
    beta_verify = beta_verify * eta(tau) * xi  # TAM + BAM 双重调制
    
    # MMP 基座重定位规划（若启用）
    if mmp_enabled and E_pct > 20:
        base_target = base_replan(tau, phi, base_current)
        Q_obs_val = compute_Q_obs(phi, base_target, tau)
    else:
        base_target = base_current
        Q_obs_val = Q_obs_max
    
    # 能量预算
    E_budget = E_remaining * 0.8  # 留 20% 余量
    
    # HDP-M 规划（含能量约束、工具调用特征、观测质量）
    Pi, budget = planner_task_distilled(
        lang_emb, scene_ont, M_adj, is_sparse_prime, 
        beta_verify, xi, gamma_est, Q_obs_val, E_budget
    )
    
    # 转换为移动操作原语队列
    mobile_queue = []
    for op in Pi:
        op_mobile = mobile_primitive_plan(op, phi, tau, E_budget)
        mobile_queue.append(op_mobile)
    
    skill_queue.push(mobile_queue, budget)
```

### 技能环（100Hz，集成 UX-Feedback + TOC + MMP + TAM + BAM）
```python
def execute_skill_v9(op_mobile, budget):
    # 1. 基座重定位执行监控
    base_err = norm(op_mobile.base_target - base_actual)
    if base_err > 0.1:
        trigger_base_replan()
        return BASE_REPLAN
    
    # 2. 臂部执行 + 原始验证
    verify_raw = run_exec(op_mobile.arm_traj.exec, ctx)
    
    # 3. 读取感知特征
    phi_visual = read_visual_encoder()
    phi_tactile = read_tactile_features()
    tau = classify_terrain(phi_visual, phi_tactile)
    sigma_domain = compute_sigma_domain(phi_visual, phi_last)
    phi_last = phi_visual
    
    # 4. TOC 工具调用预言机
    is_sparse_prime = compute_is_sparse(scene_ont, op_library, phi_visual) * zeta(tau)
    conf_terrain = get_conf_terrain(tau)
    gamma, verify_ext = tool_oracle_verify(op_mobile, ctx, phi_visual, tau, 
                                           is_sparse_prime, conf_terrain, sigma_domain)
    
    # 5. 地形调制
    eta_val = eta(tau)
    
    # 6. 能量调制
    xi_val = xi  # 来自 BAM
    
    # 7. 观测质量调制
    Q_obs_ratio = compute_Q_obs(phi_visual, base_actual, tau) / Q_obs_max
    
    # 8. 融合验证（含工具调用、地形、能量、观测质量）
    beta_eff = beta_verify * eta_val * xi_val
    verify_fused = beta_eff * verify_raw + (1 - beta_eff) * psi(ux_feature) + gamma * verify_ext
    beta_final = beta_eff + gamma
    
    # 9. UX-Feedback 更新
    update_verify(op_mobile, verify_fused * (1 - ux.uncertainty_bud))
    
    # 10. 视觉编码器置信度修正
    conf_phi = exp(-norm(phi_visual - phi_task)^2 / (2 * sigma_phi^2))
    progress_confidence = op_mobile.progress_confidence * conf_phi * Q_obs_ratio
    
    # 11. 预算扣减
    cost = op_mobile.limit - op_mobile.verify
    budget -= cost
    
    # 12. 重规划触发
    if budget < 0 or op_mobile.verify < op_mobile.safe * eta_val * xi_val:
        return LOCAL_REPLAN
    if E_pct < 20 and force_conservative:
        return CONSERVATIVE_REPLAN
    
    return DONE
```

### 关节环（1kHz，集成全身 VEX-T + MMP + BAM + TAM + σ_domain 检测）
```python
def joint_control_loop_v9():
    # 1. 传感器读取
    tactile_6d = read_tactile()        # 1kHz
    force_3d = read_force()            # 500Hz -> 双EKF插值至1kHz
    vision_raw = read_vision_ekf()
    base_odom = read_base_odom()       # 基座里程计 SE(2)
    I_cam = read_camera()              # RGB 摄像头
    
    # 2. VE 视觉编码器前向（任务环 10Hz 计算，此处读取缓存）
    if step % 100 == 0:  # 10Hz
        phi = visual_encoder(I_cam)    # dim=64
        # σ_domain 检测
        if phi_last is not None:
            sigma_domain = norm(phi - phi_last, 2) / norm(phi_last, 2)
        else:
            sigma_domain = 0
        phi_last = phi
    
    # 3. 融合门控：σ_domain 保护
    if sigma_domain > sigma_th_domain:
        vision_state = [pose_raw; phi * lambda_down; base_odom]  # lambda_down < 1
    else:
        vision_state = [pose_raw; phi; base_odom]
    
    # 4. TAM 地形调制
    tau = classify_terrain(phi, tactile_6d)
    eta_val = eta(tau)
    
    # 5. BAM 能量调制
    xi_val = xi  # 来自 BAM 模块
    
    # 6. 卡尔曼融合（四模态：触觉+视觉+力矩+基座）
    x_fused, P_fused = kalman_fuse_4modal(tactile_6d, vision_state, force_3d, base_odom)
    sigma_fused = sqrt(trace(P_fused) / (dim + 64 + 3))  # +3 for base pose
    
    # 7. 四模态熵加权融合（含域不确定性）
    H_tac = entropy(tactile_part)
    H_vis = entropy(vision_part)
    H_frc = entropy(force_part)
    H_base = entropy(base_part)
    H_dom = sigma_domain
    
    denom = 1/H_tac + 1/H_vis + 1/H_frc + 1/H_base + 1/(H_dom + eps)
    w_tac = (1/H_tac) / denom
    w_vis = (1/H_vis) / denom
    w_frc = (1/H_frc) / denom
    w_base = (1/H_base) / denom
    w_dom = (1/(H_dom + eps)) / denom
    
    # 8. 接触模式分类 + 修正映射
    contact_fused = classify_contact(x_fused)
    delta_theta_tac = tactile_map(contact_fused)
    delta_theta_frc = force_map(joint_torque)
    delta_theta_vis = vision_map(phi)
    delta_theta_base = base_map(base_odom)
    
    delta_theta_fused = (w_tac * delta_theta_tac + w_vis * delta_theta_vis + 
                         w_frc * delta_theta_frc + w_base * delta_theta_base)
    
    # 9. 融合异常降级
    if sigma_fused > sigma_th:
        delta_theta = delta_theta_tac  # 降级为 TAX-S
        if read_quality(f35_tactile) < 0.85:
            trigger_local_replan()
    else:
        delta_theta = delta_theta_fused
    
    # 10. 名义控制指令
    theta_arm_nom = theta_base + delta_theta
    v_base_nom = base_vel_cmd  # 来自基座重定位控制器
    
    # 11. 全身 CBF-QP 安全投影（关节环内求解）
    theta_arm_safe, v_base_safe = whole_body_cbf_qp(
        theta_arm_nom, v_base_nom, 
        obstacles=perception_obstacles()
    )
    
    # 12. 频率自适应执行（BAM 控制）
    if step % (1000 // f_joint) == 0:
        send_to_arm(theta_arm_safe)
        send_to_base(v_base_safe)
```

### BAM 电池管理模块（详细）
```python
def battery_management_step():
    # 实时功率估计
    P_compute = k_compute * f_joint
    P_actuator = sum(k_act[i] * abs(tau_cmd[i] * omega[i]) for i in range(n_joints))
    P_base = k_base * norm(v_base_cmd)
    P_sensors = k_cam + k_lidar + k_tactile
    P_total = P_compute + P_actuator + P_base + P_sensors
    
    # 能量积分（梯形积分）
    E_consumed += P_total * dt
    E_remaining = E_capacity - E_consumed
    E_pct = E_remaining / E_capacity * 100
    
    # 电量调制因子
    if E_pct < 20:
        xi = 0.7
        f_joint_target = 500
        force_conservative = True
    elif E_pct < 50:
        xi = 0.9
        f_joint_target = int(1000 * E_pct / 100)
        force_conservative = False
    else:
        xi = 1.0
        f_joint_target = 1000
        force_conservative = False
    
    # 频率平滑调整（一阶低通）
    alpha = 0.1
    f_joint = (1 - alpha) * f_joint + alpha * f_joint_target
    
    # 在线模型校准（每 10s = 10000 步 @ 1kHz）
    if step % 10000 == 0:
        P_measured = read_power_meter()
        calibrate_energy_model(P_measured, P_total)
    
    return xi, f_joint, force_conservative, E_pct

def calibrate_energy_model(P_measured, P_estimated):
    # RLS 递归最小二乘更新 k_compute, k_act, k_base
    error = P_measured - P_estimated
    # 简化：仅更新总比例因子
    k_scale = 1.0 + 0.01 * error / P_estimated
    k_compute *= k_scale
    k_act *= k_scale
    k_base *= k_scale
```

### TOC 工具调用预言机（详细）
```python
tool_cache = {}  # LRU 缓存，最大 100 条
tool_budget_used = 0

def tool_oracle_verify(op, ctx, phi, tau, is_sparse_prime, conf_terrain, sigma_domain):
    global tool_budget_used
    
    # 触发条件
    trigger = (is_sparse_prime > 0.7) or (conf_terrain < 0.6) or (sigma_domain > sigma_th_domain)
    if not trigger or tool_budget_used >= 20:
        return 0.0, 0.0
    
    # 缓存键（使用 phi 前 8 维作为场景指纹）
    cache_key = (op.type, tuple(scene_ont), tuple(phi[:8]), tau)
    current_step = get_global_step()
    
    if cache_key in tool_cache:
        entry = tool_cache[cache_key]
        if entry.step > current_step - 5:  # 5 步内有效
            verify_ext = entry.value
            gamma = min(0.3, 1.0 - beta_verify)
            log_tool_call(cache_key, verify_ext, gamma, cached=True)
            return gamma, verify_ext
    
    # 异步调用 + 50ms 硬截止
    try:
        # 使用线程池异步调用，主线程等待最多 50ms
        future = thread_pool.submit(tool_call, "verify_tool", {
            "op_type": op.type,
            "scene_ont": scene_ont,
            "phi": phi.tolist(),
            "tau": tau
        })
        verify_ext = future.result(timeout=0.05)  # 50ms
        
        # 校验返回值
        if not (0.0 <= verify_ext <= 1.0):
            verify_ext = 0.0
            
    except TimeoutError:
        verify_ext = 0.0
    except Exception:
        verify_ext = 0.0
    
    # 更新缓存
    tool_cache[cache_key] = CacheEntry(verify_ext, current_step)
    tool_budget_used += 1
    
    gamma = min(0.3, 1.0 - beta_verify)
    log_tool_call(cache_key, verify_ext, gamma, cached=False)
    
    return gamma, verify_ext

def log_tool_call(args, verify_ext, gamma, cached):
    # PEER 复现通道日志
    peer_log = {
        "timestamp": get_timestamp(),
        "step": get_global_step(),
        "args": args,
        "verify_ext": verify_ext,
        "gamma": gamma,
        "cached": cached,
        "tool_budget_remaining": 20 - tool_budget_used
    }
    write_peer_log("tool_calls", peer_log)
```

### MMP 移动操作原语规划（详细）
```python
def mobile_primitive_plan(op_nominal, phi, tau, E_budget):
    # 1. 观测质量最大化求解基座目标
    def Q_obs(base_pose):
        # 视觉可见性：物体在视野中心、大小适中、无遮挡
        vis = visibility_score(phi, base_pose)
        # 触觉接触质量：基座位置使末端接近最佳接触法线
        tac = contact_quality_score(op_nominal, base_pose, tau)
        # 能量成本：基座移动距离 + 臂部配置变化
        eng = energy_cost_base(base_pose) + energy_cost_arm_adapt(op_nominal, base_pose)
        return 0.5 * vis + 0.3 * tac - 0.2 * eng
    
    # 采样可达基座位姿（半径 1.5m，角度 360°）
    base_candidates = sample_reachable_bases(base_current, radius=1.5, n_samples=20)
    
    # 评分并选择最优
    scored = [(b, Q_obs(b)) for b in base_candidates]
    base_opt, Q_max = max(scored, key=lambda x: x[1])
    
    # 2. 臂部轨迹适配（基座位移补偿）
    base_delta = base_opt - base_current
    arm_traj_adapt = adapt_arm_traj(op_nominal.arm_traj, base_delta)
    
    # 3. 能量预估
    energy_est = estimate_energy(arm_traj_adapt, base_opt, tau)
    
    # 4. 能量约束检查
    if energy_est > E_budget * 0.8:  # 留 20% 余量
        base_opt = base_current
        arm_traj_adapt = op_nominal.arm_traj
        energy_est = estimate_energy(arm_traj_adapt, base_opt, tau)
        Q_max = Q_obs(base_current)
    
    return MobilePrimitive(
        arm_traj=arm_traj_adapt,
        base_target=base_opt,
        tau=tau,
        phi=phi,
        energy_budget=energy_est,
        Q_obs_max=Q_max
    )

def whole_body_cbf_qp(theta_arm_nom, v_base_nom, obstacles):
    # 变量: [theta_arm (n_arm), v_base (3)]  (v_base = [vx, vy, omega])
    # 目标: min ||x - x_nom||^2
    # 约束: 
    #   theta_min <= theta_arm <= theta_max
    #   v_base_min <= v_base <= v_base_max
    #   h_collision_base(base_pos + v_base*dt, obstacles) >= 0
    #   h_collision_arm(theta_arm, obstacles) >= 0
    #   h_zmp(base_pos, theta_arm) >= 0
    
    # Warm-start: 使用上一步解作为初始点
    x_ws = get_last_qp_solution()
    
    # 约束减少: 仅激活距离 < 0.5m 的障碍物
    active_obs = [o for o in obstacles if distance(o, robot) < 0.5]
    
    # 求解 OSQP (0.2ms 目标)
    x_opt = osqp_solve(x_nom=[theta_arm_nom, v_base_nom], 
                       x_ws=x_ws, 
                       constraints=build_constraints(active_obs))
    
    theta_arm_opt = x_opt[:n_arm]
    v_base_opt = x_opt[n_arm:]
    
    # 保存作下一步 warm-start
    save_qp_solution(x_opt)
    
    return theta_arm_opt, v_base_opt
```

## 5. 复杂度分析

| 模块 | 時間複雜度 | 空間複雜度 | 備註 |
|---|---|---|---|
| TAM 地形分類 | O(1) | O(1) | 查表/質心距離，關節環內 |
| VE 視覺編碼器前向 | 0.3ms | 64B | 任務環，不在關節環 |
| IL 示教學習初始化 | O(N×d) 離線 | O(N×d) | 推理期 O(1) warm-start |
| TOC 工具調用 | ≤50ms（異步） | O(1) | 任務環，緩存命中 O(1) |
| MMP 基座重定位規劃 | 5ms | O(1) | 任務環 |
| MMP 全身 CBF-QP | 0.2ms | 1KB | 關節環內 |
| BAM 能量估計/調制 | O(1) | O(1) | 關節環內 |
| VEX-T 融合（含基座） | 0.6ms | 1KB+64B | 關節環內 |
| 總計 | <0.85ms/關節 | <15KB | 關節環 p99 ≤0.85ms（VE/IL/TOC/MMP規劃不計入） |

## 6. 風險表與回退鏈

| 編號 | 風險 | 緩解 | 回退 |
|---|---|---|---|
| R-T38 | 稀疏度估計誤判 | TAM+VE+TOC 三重修正 + 融合并行更新 | 退回純 GOPS + FRESH-C |
| R-T39 | VEX-T 數值不穩 | R_k 連續檢測 + H_i 平滑窗口 + 質量分降級 | 退回 TAX-S |
| R-T40 | UX-Feature 人類干預稀缺 | 示范一致性間接替代 + IL warm-start 補償 | 退回純 verify_raw |
| R-T41 | TAM 地形分類錯誤 | 雙重驗證：φ_visual 與 φ_tactile 一致性；置信度 < 0.6 退回 η(flat) | 退回純地形無調制 |
| R-T42 | VE 視覺編碼器域漂移 | σ_domain 連續檢測 + MMP 主動重定位規避 + 域自適應微調 | 退回無視覺編碼器基線 |
| R-T43 | IL 示范分布偏差 | DAGGER 迭代 + 重要性加權；改善 <5% 禁用 | 退回隨機初始化 |
| R-T44 | TOC 工具調用超時/失效 | 50ms 硬截止熔斷 + 異常值檢測 + 配額限制 | 退回純內部驗證 (γ=0) |
| R-T45 | MMP 基座重定位碰撞/失效 | 全身 CBF-QP + 執行監控 + Q_obs 實時評估 | 退回固定基座 GOPS |
| R-T46 | BAM 能量模型不準 | 在線 RLS 校准 + 保守下界 + 閾值滯後 | 退回無能量約束規劃 |
| R-T47 | 三模塊耦合惡性循環 | 耦合斷路器 + 全局熔斷 + 生存模式 | 退回 UniBot-V8 基線 |

## 7. 本輪最大風險

**一句話**：TOC 工具調用預言機在稀疏任務高頻觸發（is_sparse' > 0.7）時可能消耗過多能量（每次 ~50ms 計算+通信開銷），觸發 BAM 低電量保守策略強制降頻（f_joint ↓）並禁用工具調用，導致 MMP 基座重定位規劃變慢（任務環 10Hz 受阻），進而使視覺編碼器無法及時獲得最佳觀測視角，σ_domain 持續升高，再次觸發 TOC 調用——形成「工具調用→能量耗盡→降頻→觀測質量下降→域漂移→工具調用」的**惡性耦合循環**；唯一兜底是「耦合斷路器 + 全局熔斷 + 生存模式」的三級熔斷機制強制切斷循環，退回 UniBot-V8 基線。

**本輪新增風險點**：
1. **TOC 調用延迟抖動**：工具調用延遲 10-50ms 不等，可能導致任務環 100ms 預算超支；緩解：異步調用 + 本地緩存（相同 op_type+scene_ont 緩存 5 步）。
2. **MMP 全身 CBF-QP 求解實時性**：1kHz 關節環內求解全身 QP 可能超時；緩解：Warm-start + 約束減少（僅激活近障礙物約束）；若求解 > 0.5ms 退回分離控制（基座+臂部解耦）。
3. **BAM 能量模型冷啟動偏差**：初始能量模型參數來自仿真，實機偏差可能 > 50%；緩解：前 5 分鐘快速在線辨識（RLS 遞歸最小二乘），辨識期暫不觸發低電量策略。

## 8. 版本一致性

| 元件 | 版本 Hash | 變更 |
|---|---|---|
| 參數 | 與 UniBot-V8 一致 + TOC/MMP/BAM 新增 hash | 零增長（僅離線模型 hash），推理期零梯度 |
| GOPS/MMP 註冊表 | 繼承 + 移動操作原語字段 + 能量預算字段 |  |
| VEX-T 卡爾曼 | 擴展至四模態（含基座位姿）+ σ_domain 保護 |  |
| UX-Feedback 模型 | 融入 conf(φ)×Q_obs + β_verify_final + γ 特征 |  |
| SBM-E 稀疏度模型 | 融入 φ + 地形調制 + 能量調制 + 觀測質量 + 工具調用 |  |
| TAM 地形適應模型 | 繼承 |  |
| VE 視覺編碼器模型 | 繼承 |  |
| IL 示教學習模型 | 擴展含工具調用/基座策略/能量模型演示 |  |
| TOC 工具調用預言機 | 新建 |  |
| MMP 移動操作原語 | 新建 |  |
| BAM 電池管理模塊 | 新建 |  |
| 全身 CBF-QP | 新建 |  |
| HDP-M 規劃器 | 蒸餾 + is_sparse' + φ + ξ(E) + γ + Q_obs + E_budget 特征 |  |

---

**結論**：本輪以「工具調用」為外部驗證預言機、「移動操作」為全身協同主動規避域漂移、「電池管理」為能量感知保守規劃，構建了 UniBot-V9 的五維適應升級，將「TAM 分類錯誤與 VE 域漂移聯合效應」從「被動檢測降級」升級為「外部驗證兜底 + 主動重定位規避 + 能量感知保守策略」的三重主動防禦機制；最大風險為三模塊耦合形成的惡性循環，後續輪將聚焦「耦合解耦架構」和「能量-性能帕累托最優策略」做深化。
<!-- ARTIFACT:END -->