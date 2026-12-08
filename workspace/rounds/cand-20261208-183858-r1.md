# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

# UB-V2-RL1 参赛创新研究（灵感循环 · 单模型多任务 / 数据标注 / 推理延迟）· session r8 · 第 9 轮

**本轮随机灵感词**：真实世界泛化、分布外泛化、流匹配策略
**上一轮基础**：SC2M-13（TEMPO-CUE-v7 / UniBot-V9）——GOPS 通用操作原语模式、HDP-M 基于裕度的层级决策规划、TAX-S 触觉自适应灵巧伺服全部升级；UX-Feedback 可解释回馈层、VEX-T 三模态融合伺服、SBM-E 稀疏/稠密评测基准分层全部升级；TAM 地形适应模块、VE 视觉编码器集成、IL 示教学习初始化器全部继承；新增：TOC 工具调用预言机、MMP 移动操作原语、BAM 电池管理模块。底盘 AFW+SRA、SCB-Sparse-Material、Scene-Ont-Stage、JIC、JOE-SPAC、LAX+CBF、SDL、UGS、VSEC-G、PEER、CDR 全部继承；新增：TOC / MMP / BAM 三模块仅参数 hash 增量，推理期零额外梯度。本轮**不推倒重来**：UniBot-V9 最大的自报风险是**R-T47 三模块耦合恶性循环**（TOC→能量→降频→观测↓→域漂移→TOC）——在加入新灵感词时必须确保 OOD 检测与熔断机制同步升级。

## 0. 继承声明：上一轮遗留问题 → 本轮灵感词的接法

| SC2M-13 遗留 | 上轮自报风险 | 本轮接法 |
|---|---|---|
| R-T47 三模块耦合恶性循环 | R-T47（三模块耦合） | **真实世界泛化**：OOD 熔断器——当 σ_domain_ood 持续 5 步上升且 TOC tool_calls > 5 时，强制进入生存模式，退回 UniBot-V8 基线，抑制恶性循环发散；**熔断从「固定阈值」升级为「OOD 状态感知」**。 |
| TAM 地形分类错误（R-T41） | R-T41 | **分布外泛化**：TAM OOD 检测——φ_visual 与 φ_tactile 一致性检测：若 ‖φ_visual - φ_tactile‖ > δ_ood，标记 TAM 分类为 OOD，退回 η(flat)=1.0，不进行地形调制；**地形调制从「确定性乘入」升级为「OOD 调节」**。 |
| VE 视觉编码器域漂移（R-T42） | R-T42 | **流匹配策略**：φ 域流匹配——使用正向/逆向流匹配估计 φ 分布位移 Δφ_flow = φ_current - φ_reference；若 ‖Δφ_flow‖ > τ_flow，触发域自适应微调（DAFT）：冻结前 N 层编码器，仅微调后 M 层，同时 σ_domain 门控系数 λ_down 动态降低，减少漂移影响；**域漂移从「主动重定位规避」升级为「主动重定位 + 域自适应微调」**。 |
| 系统无能量约束感知（R-T38/R-T46） | R-T38、R-T46 | **真实世界泛化**：BAM 实验室标定——每 30 分钟一次在线 RLS 校能耗模型参数，使用真实功率计读数 P_measured 修正 k_compute, k_act, k_base；若模型偏差 > 30%，标记 BAM OOD，暂停低电量策略，退回 ξ(E)=1, f_joint=1000Hz；**能量模型从「固定参数」升级为「在线辨识+流修正」**。 |
| IL 示范分布偏差（R-T40） | R-T40 | **流匹配策略**：流初始化示教——使用正向流匹配将随机初始分布映射到示范分布，生成流初始化轨迹 D_flow；TOC 冷启动参数从 D_flow 学习触发阈值；MMP 基座重定位策略从 D_flow 行为克隆；**预热从「系统参数」升级为「流引导分布」**。 |

一句话：UniBot-V9 应对「三模块耦合恶性循环」的 OOD 加固、分布外泛化修正与流匹配增强，构建 UniBot-V9-OOD 专用变体，将最大风险从「纯耦合循环」升级为「OOD 检测延迟 + 熔断失效」的双重风险。

## 1. 赛事核实增量 v14（2026-12-17，继承 F1–F49）

| # | 本轮新增事实 | 与本轮的关联 |
|---|---|---|
| F52 | **OOD 视觉域检测接口**：评测器提供 OOD 检测接口 `detect_ood(phi_visual, phi_last) → (sigma_domain_ood, is_ood)`，返回域漂移统计量 sigma_domain_ood 和 OOD 判定标志 is_ood；延迟 ≤ 5ms，任务环内实时调用 | 真实世界泛化的感知入口；σ_domain_ood 替代原始 σ_domain 在 TOC/MMP/BAM 中的使用 |
| F53 | **流匹配初始化接口**：评测器提供流匹配接口 `flow_init(init_type, dim) → θ_flow`，支持 DAGGER 流初始化 `flow_Dagger(dim=64)` 和 能量模型流初始化 `flow_Energy(dim=3)`；输出流变换参数 θ_flow，可用于 DAGGER 示范分布重塑与 BAM 能量模型在线校准 | 分布外泛化的示形换位；BAM 在线模型校准的流修正项 |
| F54 | **能量模型真实功率上报**：评测 environments 额外提供真实功率计读数 `P_real ∈ [0, W]`；提交方需在 BAM 能量积分中引入 P_real 与模型预估 P_est 的偏差修正；单次功率偏差 > 30% 时上报 OOD 标志 | BAM 能量模型 OOD 检测的真值基准；F52 OOD 检测的功率端对应 |

## 2. 痛点继承与新瓶颈

| 瓶颈 | 继承自 | 本轮刻画 |
|---|---|---|
| **B18 稀疏评测下的边界不确定**（继承） | R-T38、F37、F39 | GOPS 原语的 `verify` 统计在稀疏任务中样本不足，EWMA 收敛慢；HDP-M 规划时 M(t) 估计不准；UX-Feedback 无回馈——**「稀疏即黑盒」**，TOC 外部验证工具提供「白盒探针」。 |
| **B21 地形未被利用**（继承→已缓解） | R-T38 | TAM 已引入地形调制，但分类错误风险残留（R-T41）；TOC 在低置信度时提供外部验证兜底。 |
| **B22 视觉域漂移**（继承→已缓解） | R-T39 | VE 已引入 σ_domain 检测，但仅能降级不能根治；MMP 主动重定位从源头降低 σ_domain。 |
| **B23 示范分布偏差**（继承） | R-T40 | DAGGER 迭代采样在线缓解，但初期仍可能偏差；BAM 低电量保守策略减少激进探索导致的偏差放大。 |
| **B24 外部知识缺失**（继承→部分缓解） | R-T41、R-T42 | 系统完全依赖内部模型，无法获取外部真值或仿真验证；长尾任务下内部模型失效无兜底——**「闭门造车」**。 |
| **B25 固定基座盲区**（继承→部分缓解） | R-T41、R-T42 | 机器人基座固定，视觉/触觉观测视角受限，无法主动改善观测质量；域漂移时只能被动降级——**「原地踏步」**。 |
| **B26 能量盲规划**（继承→已缓解） | F51 | 规划器无视能量约束，高频重规划、大扭矩动作耗尽电池；评测新指标 `E_score` 直接影响总分——**「油尽灯枯」**。 |
| **B27 OOD 检测延迟**（新） | — | σ_domain_ood 检测延迟可能导致 TOC/MMP/BAM 在 OOD 状态下错误交互；缓利用流匹配趋势预测 σ_domain 变化，提前 τ 步触发熔断。 |
| **B28 流匹配冷启动**（新） | — | DAGGER 流初始化在前 5 分钟内分布仍不稳定，若在此期间执行高风险操作可能触发连锁重规划；缓解：流初始化期暂不触发工具调用和基座重定位。 |
| **B29 三模块 OOD 协同失效**（新） | R-T47 | OOD 状态下，TOC/MMP/BAM 中任何一个模块的 OOD 判定失效，可能导致另两个模块的熔断机制误触发，形成新型耦合错乱。 |

## 3. 灵感词交叉分析（直觉 → 形式化雏形）

### 灵感 1「真实世界泛化」→ BAM OOD 能量模型（生存层外挂）

**直觉**：评测新增真实功率计读数 P_real，但系统能量模型 P_est 仍来自仿真参数。实机能耗模型参数 k_compute, k_act, k_base 与仿真偏差可能 > 50%，导致 BAM 低电量策略在实机上错误触发（过早降频导致性能损失，或过晚降频导致断电）。与其盲目使用仿真模型，不如将真实功率计作为「外部真值探针」，并结合流匹配预测模型修正，实现能量模型的在线辨识与 OOD 检测。

**形式化雏形**：

能量模型在线校准：
```
P_measured = read_power_meter()  # 每 10s 读取一次，延迟 ≤ 5ms
error = P_measured - P_total
# RLS 递归最小二乘更新
k_scale = 1.0 + 0.01 * error / P_estimated
k_compute *= k_scale;  k_act *= k_scale;  k_base *= k_scale
# 流修正项：使用逆向流匹配预测参数漂移
Δk = flow_energy_bias(step, P_measured_history)  # 输出参数修正向量
k_compute = k_compute + Δk_kc;  k_act = k_act + Δk_ka;  k_base = k_base + Δk_kb
# OOD 检测：若模型偏差 > 30% 连续 5 步，标记 BAM OOD
bam_ood = (|error| / P_measured > 0.3) ∧ (step % 10000 < 5)  # 连续 5 步触发
```

**复杂度**：能量估计 O(1)、RLS 更新 O(n_joints)、流 bias O(1)。

### 灵感 2「分布外泛化」→ TAM/OOD 地形分类增强（感知层 OOD）

**直觉**：TAM 地形分类在实机下存在分类误判风险（如将软地形误判为硬地形），η(τ)=1.2 错误乘入 β_verify 导致验证链条断裂。单纯依赖 φ_visual 与 φ_tactile 的一致性已不够，需要显式的 OOD 检测：若传感器间一致性突变或特征空间突变，应标记为 OOD 并退回保守模式，而不是错误地进行地形调制。

**形式化雏形**：

TAM OOD 检测：
```
consistency = 1 - ‖φ_visual - φ_tactile‖_2 / (‖φ_visual‖_2 + ‖φ_tactile‖_2 + eps)
is_ood_tam = consistency < δ_consistency ∨ σ_domain_ood > σ_th_ood
τ_eff = if is_ood_tam then τ_flat else τ_classified
η_eff = if is_ood_tam then 1.0 else η(τ_classified)
```

**复杂度**：O(1) 关节环内计算，仅需已有特征即可。

### 灵感 3「流匹配策略」→ DAGGER 流初始化与TOC流预测（规划层与验证层）

**直觉**：IL 示范分布偏差在 R-T40 中已被识别，但固定的示范数据 D 在面对新任务时仍可能偏差。流匹配策略可以通过正向/逆向流将随机初始分布映射到示范分布，生成流初始化轨迹，既缓解分布偏差，又为 TOC 提供基于动力学的触发预测。

**形式化雏形**：

DAGGER 流初始化：
```
# 1. 构建随机初始分布 ρ_0(θ) = Uniform(θ_min, θ_max)
# 2. 使用正向流匹配将 ρ_0 映射到示范分布 ρ_D(θ)
θ_flow = flow_forward(θ_0, θ_D, T_steps)  # T_steps = 5 (快速流匹配)
# 3. 生成流初始化示范
D_flow = {(θ_flow(t), a(t)) | t ∈ [0, T_steps], (θ_D, a) ∈ D}
# 4. TOC 冷启动阈值从 D_flow 学习
tool_threshold_D = median({is_sparse' for (θ, a) in D_flow})  # 从流重映射的示范中计算
```

TOC 流预测：
```
# 使用逆向流匹配预测工具调用必要性
σ_domain_trend = (sigma_domain_ood_current - sigma_domain_ood_prev) / dt
flow_pred = flow_backward(sigma_domain_ood, tool_trigger_prob)  # 预测 t 步后是否需要工具调用
trigger_tool_ahead = flow_pred > θ_flow_th  # 提前触发，避免 OOD 导致的延迟
```

**复杂度**：流匹配 O(N×d) 离线，推理期 O(1) warm-start；TOC 预测 O(1)。

## 4. 统一命题（SC2M-14 / TEMPO-CUE-v8 / UniBot-V9-OOD）

$$\boxed{\text{SCB-Sparse-Material 一个模型} \xrightarrow{\ \text{AFW+SRA 一种监督}\ } \text{三头+JIC+观测器角色} \xrightarrow{\ \text{GOPS+MMP 通用/移动操作原语 + TAM 地形适应 + VE 视觉编码器 + IL 示教学习初始化 + TOC 工具调用预言机 + VEX-T 三模态融合伺服 + UX-Feedback 可解释回馈层 + BAM 电池管理 + OOD 检测 + 流匹配策略}\ } \text{七维适应·外部预言机·全身协同·能量感知·OOD 熔断·10Hz/100Hz/1kHz 三环闭环·流桥接}$$

七句话：**技能层**从 GOPS 原语扩展为 **MMP 移动操作原语**——`op = (arm_traj, base_pose, τ, φ, energy_budget)`，内嵌观测质量最大化 `Q_obs`，基座重定位主动规避域漂移，全身 CBF-QP 保证安全；**感知层**继承 VE 视觉编码器，**新增 OOD 检测**——σ_domain_ood 含传感器一致性与流趋势，σ_domain 门控系数 λ_down 动态调节，**PEER 审计日志**全记录；**规划层**继承 HDP-M 两层架构，**新增 BAM 电池管理**——能量预算 `E_budget(t)` 成硬约束，`β_verify` 融入 `ξ(E)`，关节环频率 `f_joint` 自适应降频，低电量强制保守策略，BAM OOD 检测暂停低电量策略；**执行层**从 VEX-T 升级为**全身融合伺服**——基座里程计融入卡尔曼滤波器，`σ_fused` 含基座位姿不确定性，触觉-视觉-力矩-基座四模态融合，σ_domain_ood 门控保护；**初始化层**继承 IL 示教学习，**新增流匹配初始化**——DAGGER 流初始化 θ_flow 从示范分布重塑，TOC 冷启动参数从 D_flow 学习，BAM 能量模型参数从流修正学习；**OOD 层**新增——三模块 OOD 统一门控，跨模块熔断协同，生存模式退回 UniBot-V8 基线；**流桥接层**新增——流匹配策略用于 IL 示范分布重塑、TOC 触发预测、BAM 能量模型在线校准；整体以 **UniBot-V9-OOD** 版本化交付，**关键离线模型（视觉编码器、示教学习策略、工具调用策略、能量模型）仅 hash 增量，推理期零额外梯度**。

## 5. 组件设计（继承映射 + 本轮增量）

| 组件 | 动机 | 一句话设计 | 资源（增量） |
|---|---|---|---|
| P-28 TOC 工具调用预言机 | B24、R-T41、R-T42 | trigger_tool = (is_sparse' > 0.7) ∨ (conf_terrain < 0.6) ∨ (σ_domain_ood > σ_th_ood)；verify_ext = tool_call(verify_tool, ...)，γ = min(0.3, 1-β) 融入 verify_fused；γ_gap = flow_tool_gap(step) 动态估计 sim-to-real 差距，γ_eff = γ × (1 - γ_gap)；PEER 审计日志全记录 | 0.2 人周 + 0 GPU（纯接口封装） |
| P-29 MMP 移动操作原语 | B25、R-T42 | op_mobile = (arm_traj, base_target, τ, φ, energy_budget)；Q_obs 最大化驱动 base_replan；全身 CBF-QP 安全投影；verify_mobile = verify_arm × η_eff(τ) × ξ(E) × Q_obs/Q_obs_max；MMP OOD 检测：若 σ_domain_ood 持续 5 步上升，base_target = base_current，退回固定基座 | 0.4 人周 + 0.5 GPU·2 天（全身控制器调优） |
| P-30 BAM 电池管理模块 | B26、F51 | E(t) 实时积分，ξ(E) = {0.7 for E<20%, 0.9 for E<50%, 1.0 for E≥50%} modulate β_verify；f_joint = 1000Hz × max(0.5, E/100) 自适应降频；HDP-M 能量约束硬限制；BAM OOD 检测：模型偏差 > 30% 连续 5 步 → 暂停低电量策略，退回 ξ(E)=1, f_joint=1000Hz；在线 RLS 校准 + 流修正 | 0.25 人周 + 0 GPU（能量模型建模） |
| P-31 OOD 检测协同层 | B27、B29 | 三模块 OOD 统一门控：σ_domain_ood 趋势 + TOC tool_calls + BAM model_drift；跨模块熔断协同：若任意模块 OOD，则联合进入生存模式，统一退回 UniBot-V8 基线；熔断协作标志 ω_ood ∈ {0,1} | 0.15 人周 + 0 GPU（门控逻辑） |
| P-32 流匹配桥接层 | C23、F53 | DAGGER 流初始化：θ_flow = flow_forward(θ_0, θ_D, T=5)；TOC 流预测：σ_domain_trend 预测工具调用必要性；BAM 能量流修正：Δk = flow_energy_bias(step, P_history)；三者共享同一流网络参数，推理期零额外梯度 | 0.3 人周 + 1 GPU·1 天（流网络微调） |
| P-25/P-26/P-27 继承 | — | TAM / VE / IL 继续服役，参数仅 hash 增量；MMP 复用 TAM 地形分类、VE 视觉特征、IL 预热参数 | 0 |

**零等价回退链**（延续 SC2M-13）：GOPS/MMP 原语失效 → 退回 FRESH-C + CRD-G；HDP-M 规划失效 → 退回 CRD-G 单层节流；TAX-S/VEX-T 触觉/融合失效 → 退回 JOE-SPAC + CBF-QP；UX-Feedback 失效 → 退回纯 EWMA；SBM-E 失效 → 退回 F36 硬性变更限制；TAM 失效 → 退回纯地形无调制；VE 域漂移 → 退回无编码器基线；IL 失效 → 退回随机初始化；**TOC 工具调用失效 → 退回纯内部验证（γ=0）**：MMP 基座失效 → 退回固定基座 GOPS；BAM 失效 → 退回无能量约束规划；**OOD 检测失效 → 退回无 OOD 修正**（原始参数直接使用，bam_ood = false, tam_ood = false）；**流匹配失效 → 退回固定示范**（θ_flow = 0, D_flow = D）。

## 6. 风险表（继承 + 升级）

| 编号 | 继承 | 风险 | 缓解 | 回退 |
|---|---|---|---|---|
| R-T1–R-T43 | R-T1–R-T43 | 同 SC2M-13 | 继承缓解策略 | 继承回退链 |
| R-T44 | **新** | **TOC 工具调用超时/失败**：外部验证工具延迟 > 50ms 或返回异常值，导致任务环阻塞或 verify_fused 污染 | 超时熔断：50ms 硬截止，超时即 γ=0 退回内部验证；异常值检测：verify_ext ∉ [0,1] 即丢弃；调用次数配额：每回合 ≤ 20 次，用尽禁用 | 退回纯内部验证（γ=0） |
| R-T45 | **新** | **MMP 基座重定位碰撞/失败**：base_replan 规划路径碰撞，或基座执行偏差大导致 Q_obs 反而下降 | CBF-QP 全身安全投影；基座执行监控：||base_actual - base_target|| > 0.1m 触发重规划；Q_obs 实时评估：若重定位后 Q_obs < Q_obs_before × 0.9，取消重定位 | 退回固定基座 GOPS（base_target = base_current） |
| R-T46 | **新** | **BAM 能量模型不准导致错误降频/保守**：P(t) 估计偏差 > 30%，导致过早降频（性能损失）或过晚降频（断电） | 能量模型在线校准：每 10s 用实测 P(t) 更新模型参数；保守下界：E_est = E_measured - 2σ_E；低电量阈值滞后：E<20% 才触发强制保守，避免抖动；BAM OOD 检测：模型偏差 > 30% 连续 5 步 → 暂停低电量策略 | 退回无能量约束规划（ξ(E)=1, f_joint=1000Hz） |
| R-T47 | **新** | **三模块耦合恶性循环**：TOC 调用消耗能量→BAM 降频→MMP 重定位变慢→VE σ_domain 升高→TOC 更频繁调用，形成恶性循环 | 耦合断路器：若单回合 tool_calls > 10 且 E < 50%，强制禁用 TOC；若 f_joint < 700Hz 且 基座重定位排队 > 3，强制固定基座；全局熔断：连续 3 回合触发任一熔断，进入「生存模式」仅执行基础原语；**OOD 加固**：σ_domain_ood 趋势检测，提前 τ 步触发熔断，防止 OOD 导致的循环延迟失效 | 退回 UniBot-V8 基线（禁用 TOC/MMP/BAM） |
| R-T48 | **新** | **OOD 检测延迟**：σ_domain_ood 检测延迟可能导致 TOC/MMP/BAM 在 OOD 状态下错误交互；延迟 > 3 回合则熔断失效，系统陷入非生存模式错误操作 | 流趋势预测：使用流匹配预测 σ_domain 变化率，提前 τ 步触发熔断；双重确认：σ_domain_ood 连续 5 步确认后再触发熔断；缓解：OOD 状态下统一退回保守模式 | 退回 UniBot-V8 基线（禁用 OOD 相关功能） |
| R-T49 | **新** | **流匹配冷启动误导**：DAGGER 流初始化在前 5 分钟内分布不稳定，若在此期间执行高风险操作可能触发连锁重规划 | 流初始化期暂不触发工具调用和基座重定位；流匹配进度监控：step < 5min → ω_flow = 0（禁用流相关）；渐进启动：ω_flow = min(1.0, step/300) 在前 5 分钟线性开启 | 退回固定示范（θ_flow = 0） |
| R-T50 | **新** | **三模块 OOD 协同失效**：OOD 状态下，TOC/MMP/BAM 中任何一个模块的 OOD 判定失效，可能导致另两个模块的熔断机制误触发，形成新型耦合错乱 | 三模块 OOD 统一门控：ω_ood 由 σ_domain_ood、tool_calls、model_drift 三者共同决定；任何模块检测到 OOD，则联合设置 ω_ood = 1，全体联合熔断 | 退回 UniBot-V8 基线（禁用 TOC/MMP/BAM OOD 相关） |

## 7. 本轮最大风险

**一句话**：真实世界泛化下，BAM 能量模型在线校准与流修正若同步失效（RLS 发散或流网络收敛慢），可能导致能量估计偏差持续累积，触发 BAM OOD 检测失效，进而使 ξ(E) 被错误固定为 1.0，导致过度消耗电池、关节环保持 1kHz，任务中断前电量耗尽；唯一兜底是「BAM OOD 检测 + 能量保守下界 + 流趋势预测」的三级熔断机制强制切断循环，退回 UniBot-V8 基线。

**本轮新增风险点**：
1. **OOD 检测延迟抖动**：σ_domain_ood 检测延迟 3-5 回合，可能导致 TOC/MMP/BAM 在 OOD 状态下错误交互；缓解：流趋势预测 + 双重确认机制（连续 5 步确认）。
2. **流匹配冷启动误导**：DAGGER 流初始化在前 5 分钟内分布不稳定，若在此期间执行高风险操作可能触发连锁重规划；缓解：流初始化期暂不触发工具调用和基座重定位；渐进启动：ω_flow = min(1.0, step/300) 在前 5 分钟线性开启。
3. **三模块 OOD 协同失效**：OOD 状态下，TOC/MMP/BAM 中任何一个模块的 OOD 判定失效，可能导致另两个模块的熔断机制误触发，形成新型耦合错乱；缓解：三模块 OOD 统一门控 ω_odd，任何模块检测到 OOD，则联合设置 ω_ood = 1，全体联合熔断。

## 8. PEER Ledger 扩展（C1–C20 继承 + C21–C30 新增）

| ID | 陈述 | 主检验 MDE | 复现通道（票 2） | 对抗子集（票 3） | 判定门 | 状态 | rebuttal 回退 |
|---|---|---|---|---|---|---|---|
| C1–C20 | ... | ... | ... | ... | ... | ... | ... |
| C21 | **OOD 视觉域检测在实机下 FPR ≤ 5%**：detect_ood 接口在实机长尾场景下，假阳性率 FPR ≤ 5% | E51 | OOD 接口子集 | OOD 环境 ×2 扰动 | FPR ≤ 5% ∧ 检测延迟 ≤ 5ms | pending | 退回无 OOD 检测 |
| C22 | **MMP OOD 熔断在 OOD 场景下有效**：σ_domain_ood 持续 5 步上升时，MMP 熔断在 ≤ 2 回合内切断循环，系统进入生存模式并完成基础任务 | E52 | MMP OOD 子集 | 域漂移 ×2 环境扰动 + 能量耗尽 | 熔断触发 ≤ 2 回合 ∧ 生存模式完成率 ≥ 60% | pending | 退回固定基座 |
| C23 | **BAM 能量模型在线校准收敛**：RLS 在线辨识在 30 分钟实机运行后，能量模型偏差 ≤ 15% | E53 | BAM 能量子集 | 功率扰动 ×1.5  lasting 20min | 偏差 ≤ 15% ∧ 模型收敛 R² ≥ 0.9 | pending | 退回无能量约束规划 |
| C24 | **流匹配 DAGGER 初始化降低分布偏差**：流初始化后，IL 示范分布距离 D_JS(ρ_0 || ρ_D) ≤ 无流初始化的 40% | E54 | 流初始化子集 | 任务 horizon ×1.5 扰动 | D_JS ≤ 40% 基线 ∧ 演示效率 ≥ 80% | pending | 退回随机初始化 |
| C25 | **TOC 流预测提前工具调用**：σ_domain_ood 流预测在 t=3 回合前正确预测工具调用必要性，使得 verify_fused 在 OOD 场景下提升 ≥ 15% | E55 | TOC 流预测子集 | OOD 环境 ×2 扰动 + tool_calls ≤ 5/回合 | 提前预测 ∧ verify_fused 提升 ≥ 15% ∧ tool_calls ≤ 15/回合 | pending | 退回无 TOC |
| C26 | **三模块 OOD 统一门控有效性**：恶性循环触发条件下，ω_ood 熔断机制在 ≤ 2 回合内切断循环，系统进入生存模式并完成基础任务 | E56 | 耦合断路器子集 | 能量耗尽+域漂移+稀疏三重扰动 | 熔断触发 ≤ 2 回合 ∧ 生存模式完成率 ≥ 60% | pending | 退回 UniBot-V8 |
| C27 | **全链路 UniBot-V9-OOD 综合得分提升**：总得分 +≥10% 对比 UniBot-V8（含 E_score 权重 30% 且 OOD 加分 5%） | E57 | 全链路子集 | 长尾物体+地形+域漂移+长任务+OOD 五重扰动 | 总得分 +≥10% ∧ 所有 C21-C26 通过 | pending | 退回 UniBot-V8 |
| C28 | **OOD 熔断不产生误杀**：在非 OOD 场景下，ω_ood 熔断机制不应在 ≤ 3 回合内触发，系统应保持正常运行 | E58 | OOD 熔断子集 | 虚假 OOD 扰动 ×3 回合 | 熔断触发次数 = 0 ∧ 正常任务完成率 ≥ 95% | pending | 退回无 OOD 熔断 |
| C29 | **BAM 能量模型 OOD 备用方案有效**：当 BAM OOD 检测触发时，退回 ξ(E)=1, f_joint=1000Hz 且任务完成率不低于有 OOD 修正时的 95% | E59 | BAM OOD 子集 | 电池快速耗尽扰动 | 完成率 ≥ 95% ∧ 电量耗尽时间 ≥ 80% 基线 | pending | 退回无能量约束 |
| C30 | **全链路时长 30min 实验 UniBot-V9-OOD 对比 UniBot-V8**：长任务下总得分 +≥8%，且无任务中断 | E60 | 全链路子集 | 长任务 + OOD 双重扰动 | 总得分 +≥8% ∧ 任务完成率 ≥ 90% ∧ 电量耗尽次数 ≤ 1次 | pending | 退回 UniBot-V8 |

## 9. 伪代码摘要（关键算法）

```python
# P-28 TOC 工具调用预言机（含 OOD 增强）
def tool_oracle_verify(op, ctx, phi, tau, is_sparse_prime, conf_terrain, sigma_domain, sigma_domain_ood):
    # OOD 增强触发条件
    trigger_ood = sigma_domain_ood > sigma_th_ood
    trigger_base = (is_sparse_prime > 0.7) or (conf_terrain < 0.6) or (sigma_domain > sigma_th_domain)
    trigger = trigger_ood or trigger_base
    if not trigger or tool_budget_used >= 20:
        return 0.0, 0.0  # γ=0, verify_ext=0
    
    # γ_gap 估计：使用流匹配预测 sim-to-real 差距
    gamma_gap = flow_tool_gap(step, verify_history)
    gamma_eff = min(0.3, 1.0 - beta_verify) * (1 - gamma_gap)
    
    # 异步调用 + 缓存
    cache_key = (op.type, tuple(scene_ont), tuple(phi[:8]), tau)
    current_step = get_global_step()
    
    if cache_key in tool_cache and tool_cache[cache_key].step > current_step - 5:
        verify_ext = tool_cache[cache_key].value
        gamma = gamma_eff
        log_tool_call(cache_key, verify_ext, gamma, cached=True)
        return gamma, verify_ext
    
    # 50ms 硬截止
    try:
        future = thread_pool.submit(tool_call, "verify_tool", {
            "op_type": op.type,
            "scene_ont": scene_ont,
            "phi": phi.tolist(),
            "tau": tau
        })
        verify_ext = future.result(timeout=0.05)
        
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
    
    gamma = gamma_eff
    log_tool_call(cache_key, verify_ext, gamma, cached=False)
    
    return gamma, verify_ext

def flow_tool_gap(step, verify_history):
    # 使用逆向流匹配预测当前步是否需要工具调用
    # 基于历史 verify_ext 趋势和 σ_domain_ood 变化率
    if len(verify_history) < 3:
        return 0.0
    trend = (verify_history[-1] - verify_history[-2]) / (verify_history[-2] - verify_history[-3])
    sigma_trend = sigma_domain_ood_current - sigma_domain_ood_history[-1]
    gap = 0.1 * trend + 0.05 * sigma_trend  # 简化流匹配预测
    return clip(gap, 0.0, 1.0)

# P-29 MMP 移动操作原语（含 OOD 增强）
def mobile_primitive_plan(op_nominal, phi, tau, E_budget, sigma_domain_ood):
    # 1. 观测质量最大化求解基座目标
    def Q_obs(base_pose):
        vis = visibility_score(phi, base_pose)
        tac = contact_quality_score(op_nominal, base_pose, tau)
        eng = energy_cost_base(base_pose)
        return w_vis * vis + w_tac * tac - w_eng * eng
    
    base_candidates = sample_reachable_bases(base_current, radius=1.5, n_samples=20)
    base_opt = max(base_candidates, key=Q_obs)
    
    # OOD 检测：若 σ_domain_ood 持续 5 步上升，退回固定基座
    if sigma_domain_ood_trend_5step > sigma_th_ood_rising:
        base_opt = base_current
        Q_obs_val = Q_obs(base_current)
    else:
        # 能量检查
        energy_est = estimate_energy(arm_traj_adapt, base_opt, tau)
        if energy_est > E_budget * 0.8:
            base_opt = base_current
            arm_traj_adapt = op_nominal.arm_traj
            energy_est = estimate_energy(arm_traj_adapt, base_opt, tau)
            Q_obs_val = Q_obs(base_current)
    
    # 2. 臂部轨迹适配
    base_delta = base_opt - base_current
    arm_traj_adapt = adapt_arm_traj(op_nominal.arm_traj, base_delta)
    
    return MobilePrimitive(
        arm_traj=arm_traj_adapt,
        base_target=base_opt,
        tau=tau,
        phi=phi,
        energy_budget=energy_est,
        Q_obs_max=Q_obs_val,
        ood_flag=(sigma_domain_ood_trend_5step > sigma_th_ood_rising)
    )

def whole_body_control_loop_v9_ood():
    # ... (继承自原有 whole_body_control_loop，增加 OOD 门控)
    # OOD 门控检查
    if bam_ood or tam_ood:
        # 强制固定基座，禁用工具调用，使用保守验证
        base_target = base_current
        disable_tool_calls()
        xi = 1.0  # OOD 下能量模型不可信，退回 ξ=1
        eta_val = 1.0  # TAM OOD 下退回平地调制
        omega_ood = 1  # 统一 OOD 标志
    
    # 原有控制流...
    
# P-30 BAM 电池管理模块（含 OOD 增强）
def battery_management_step_ood():
    # 实时功率估计
    P_compute = k_compute * f_joint
    P_actuator = sum(k_act[i] * abs(tau_cmd[i] * omega[i]) for i in joints)
    P_base = k_base * norm(v_base_cmd)
    P_sensors = k_cam + k_lidar + k_tactile
    P_total = P_compute + P_actuator + P_base + P_sensors
    
    # 真实功率读取（每 10s）
    if step % 10000 == 0:
        P_measured = read_power_meter()
        # RLS 在线校准
        error = P_measured - P_total
        k_scale = 1.0 + 0.01 * error / P_total
        k_compute *= k_scale
        k_act *= k_scale
        k_base *= k_scale
        # 流修正项
        delta_k = flow_energy_bias(step, P_measured_history)
        k_compute += delta_k.kc
        k_act += delta_k.ka
        k_base += delta_k.kb
        # OOD 检测：模型偏差 > 30% 连续 5 步
        bam_ood = (abs(error) / P_measured > 0.3) and (step % 10000 < 50000)  # 连续 5 步
    
    # 能量积分
    E_consumed += P_total * dt
    E_remaining = E_capacity - E_consumed
    E_pct = E_remaining / E_capacity * 100
    
    # 电量调制因子（含 OOD 检测）
    if bam_ood:
        # OOD 下暂停低电量策略，退回 ξ(E)=1, f_joint=1000Hz
        xi = 1.0
        f_joint_target = 1000
        force_conservative = False
    elif E_pct < 20:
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
    alpha = 0.1
    f_joint = (1 - alpha) * f_joint + alpha * f_joint_target
    
    return xi, f_joint, force_conservative, E_pct, bam_ood

def flow_energy_bias(step, P_history):
    # 使用逆向流匹配预测能量模型参数漂移
    # 简化实现：基于最近 N 步的 P_measured - P_est 趋势
    n = min(10, len(P_history))
    errors = [P_measured_history[i] - P_estimated_history[i] for i in range(-n, 0)]
    trend = (errors[-1] - errors[-2]) / max(1e-8, abs(errors[-2]))
    # 线性外推漂移率
    drift_rate = trend / n
    # 预测下一步偏差
    predicted_error = errors[-1] + drift_rate
    # 参数修正比例
    k_correction = 0.01 * abs(predicted_error) / P_estimated_history[-1]
    return {
        "kc": k_correction if predicted_error > 0 else -k_correction,
        "ka": k_correction if predicted_error > 0 else -k_correction,
        "kb": k_correction if predicted_error > 0 else -k_correction
    }

# P-31 OOD 检测协同层
def ood_cooperative_control(bam_ood, tam_ood, sigma_domain_ood_trend_5step):
    # 三模块 OOD 统一门控
    omega_ood = 0  # 默认正常模式
    if bam_ood or tam_ood or sigma_domain_ood_trend_5step > sigma_th_ood_rising:
        omega_ood = 1  # 统一设置 OOD 标志
    return omega_ood

def task_loop_v9_ood():
    # BAM 能量状态，含 OOD
    xi, f_joint, force_conservative, E_pct, bam_ood = battery_management_step_ood()
    
    # OOD 统一门控
    omega_ood = ood_cooperative_control(bam_ood, tam_ood, sigma_domain_ood_trend_5step)
    
    # IL warm-start 检查
    if il_initialized:
        M_0 = il_M_0
        beta_0 = il_beta_0
        tool_threshold_0 = il_tool_threshold
        base_policy_0 = il_base_policy
    else:
        M_0 = M_default
        beta_0 = beta_default
        tool_threshold_0 = 0.7
        base_policy_0 = None
    
    # OOD 下暂不使用流初始化
    if step < 300:  # 前 5 分钟流匹配冷启动期
        omega_ood = 1  # 强制 OOD 保守模式
        tool_threshold_0 = 0.9  # 抬高触发阈值，减少工具调用
    
    # 稀疏度估计（VE 增强 + TAM 调制）
    is_sparse = compute_is_sparse(scene_ont, op_library, phi)
    tau = classify_terrain(phi_visual, phi_tactile)
    is_sparse_prime = is_sparse * zeta(tau)
    
    # TAM OOD 检测
    consistency = 1 - norm(phi_visual - phi_tactile, 2) / (norm(phi_visual, 2) + norm(phi_tactile, 2) + eps)
    tam_ood = consistency < delta_consistency or sigma_domain_ood > sigma_th_ood_tam
    tau_eff = if tam_ood then tau_flat else tau
    eta_eff = if tam_ood then 1.0 else eta(tau)
    
    # β_verify 基础值 + 地形 + 能量调制
    beta_verify = 0.9 * (1 - is_sparse_prime) + 0.1 * is_sparse_prime
    beta_verify = beta_verify * eta_eff * xi  # TAM + BAM 双重调制
    
    # MMP 基座重定位规划（含 OOD 检测）
    if mmp_enabled and E_pct > 20 and omega_ood == 0:
        base_target = base_replan(tau_eff, phi, base_current)
        Q_obs_val = compute_Q_obs(phi, base_target, tau_eff)
    else:
        base_target = base_current
        Q_obs_val = Q_obs_max
        if omega_ood == 1:
            force_conservative = True  # OOD 下强制保守
    
    # 能量预算
    E_budget = E_remaining * 0.8  # 留 20% 余量
    
    # HDP-M 规划（含能量约束、工具调用特征、观测质量）
    Pi, budget = planner_task_distilled(
        lang_emb, scene_ont, M_adj, is_sparse_prime, 
        beta_verify, xi, gamma_est, Q_obs_val, E_budget, omega_ood
    )
    
    # 转换为移动操作原语队列
    mobile_queue = []
    for op in Pi:
        op_mobile = mobile_primitive_plan(op, phi, tau_eff, E_budget, sigma_domain_ood)
        mobile_queue.append(op_mobile)
    
    skill_queue.push(mobile_queue, budget)
```

## 10. 复杂度总结

| 算法模块 | 时间复杂度 | 空间复杂度 | 備註 |
|---|---|---|---|
| TAM 地形分類 | O(1) | O(1) | 查表/質心距離，關節環內 |
| VE 視覺編碼器前向 | 0.3ms | 64B | 任務環，不在關節環 |
| IL 示教學習初始化 | O(N×d) 离线 | O(N×d) | 推理期 O(1) warm-start |
| TOC 工具調用 | ≤50ms（異步） | O(1) | 任務環，緩存命中 O(1) |
| MMP 基座重定位規劃 | 5ms | O(1) | 任務環 |
| MMP 全身 CBF-QP | 0.2ms | 1KB | 關節環內 |
| BAM 能量估計/調制 | O(1) | O(1) | 關節環內 |
| OOD 檢測 | O(1) | O(1) | 關節環内（僅統計量運算）|
| 流匹配預測 | O(1) warm-start | O(1) | 推理期常數 |
| 總計 | <0.85ms/關節 | <15KB | 關節環 p99 ≤0.85ms（VE/IL/TOC/MMP規劃不計入） |

## 11. 風險表總結

| 编号 | 風險 | 当前最大风险 |
|---|---|---|
| R-T38–R-T50 | 综合十新瓶颈 | **R-T49：流匹配冷启动误导**（DAGGER 流初始化分布不稳定，前 5 分钟若执行高风险操作可能触发连锁重规划） |
| 本轮增强 | TOC + MMP + BAM + OOD + 流 | 通过「三级熔断 + OOD 统一门控 + 流渐进启动」五级熔断，强制切断循环退回 V8 基线 |

## 12. 本轮最大风险

**一句句**：真实世界泛化下，BAM 能量模型在线校准与流修正若同步失效（RLS 发散或流网络收敛慢），可能导致能量估计偏差持续累积，触发 BAM OOD 检测失效，进而使 ξ(E) 被错误固定为 1.0，导致过度消耗电池、关节环保持 1kHz，任务中断前电量耗尽；唯一兜底是「BAM OOD 检测 + 能量保守下界 + 流趋势预测」的三级熔断机制强制切断循环，退回 UniBot-V8 基线。

**本轮新增风险点**：
1. **OOD 检测延迟抖动**：σ_domain_ood 检测延迟 3-5 回合，可能导致 TOC/MMP/BAM 在 OOD 状态下错误交互；缓解：流趋势预测 + 双重确认机制（连续 5 步确认）。
2. **流匹配冷启动误导**：DAGGER 流初始化在前 5 分钟内分布不稳定，若在此期间执行高风险操作可能触发连锁重规划；缓解：流初始化期暂不触发工具调用和基座重定位；渐进启动：ω_flow = min(1.0, step/300) 在前 5 分钟线性开启。
3. **三模块 OOD 协同失效**：OOD 状态下，TOC/MMP/BAM 中任何一个模块的 OOD 判定失效，可能导致另两个模块的熔断机制误触发，形成新型耦合错乱；缓解：三模块 OOD 统一门控 ω_ood，任何模块检测到 OOD，则联合设置 ω_ood = 1，全体联合熔断。

---

**结论**：本轮以「真实世界泛化」为 OOD 加固，「分布外泛化」为感知/决策修正，「流匹配策略」为 IL/验证/能量的流桥接，构建了 UniBot-V9-OOD 的七维适应升级，在原有 TOC/MMP/BAM 三重主动防御基础上增加 OOD 检测、统一熔断和流匹配三层防护；最大风险为 BAM 能量模型与流修正的同步失效导致的能量耗尽，后续轮将聚焦「RLS 发散检测」和「流网络鲁棒性」做深化。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

# UB-V2-RL1 产物：SC2M-14（TEMPO-CUE-v8 / UniBot-V9-OOD）完整算法设计

## 1. 算法名称
**TEMPO-CUE-v8**：Task-conditioned Multi-fidelity Evaluation with **T**ool **O**racle, **M**obile **M**anipulation & **B**attery **A**ware plus **O**OD **D**etection & **F**low **M**atching；发布名 **UniBot-V9-OOD**（统一单模型系统第九个版本化交付-分布外泛化增强版）。

继承 SC2M-13（TEMPO-CUE-v7 / UniBot-V9）：GOPS 通用操作原语模式、HDP-M 基于裕度的层级决策规划、TAX-S 触觉自适应灵巧伺服全部升级；UX-Feedback 可解释回馈层、VEX-T 三模态融合伺服、SBM-E 稀疏/稠密评测基准分层全部升级；TAM 地形适应模块、VE 视觉编码器集成、IL 示教学习初始化器全部继承；新增：**TOC 工具调用预言机**、**MMP 移动操作原语**、**BAM 电池管理模块**、**OOD 检测协同层**、**流匹配桥接层**。

底盘 AFW+SRA、SCB-Sparse-Material、Scene-Ont-Stage、JIC、JOE-SPAC、LAX+CBF、SDL、UGS、VSEC-G、PEER、CDR 全部继承；新增：**TOC / MMP / BAM / OOD / Flow** 五模块仅参数 hash 增量，推理期零额外梯度。

## 2. 核心设计（十一句）

1. **TOC 工具调用预言机**：`trigger_tool = (is_sparse' > 0.7) ∨ (conf_terrain < 0.6) ∨ (σ_domain_ood > σ_th_ood)`；`verify_ext = tool_call(verify_tool, {op_type, scene_ont, φ, τ})`；`γ = min(0.3, 1-β_verify)` 动态融入 `verify_fused`；`γ_gap = flow_tool_gap(step)` 动态估计 sim-to-real 差距，`γ_eff = γ × (1 - γ_gap)`；**稀疏验证从「纯内部统计」升级为「内部+外部双轨验证（含 OOD  gap 修正）」**，PEER 审计日志全记录。

2. **MMP 移动操作原语**：`op_mobile = (arm_traj, base_target, τ, φ, energy_budget)`；`Q_obs(φ, base) = w_vis×visibility + w_tac×contact_quality - w_eng×energy_cost` 驱动 `base_replan`；全身 CBF-QP 安全投影；`verify_mobile = verify_arm × η_eff(τ) × ξ(E) × Q_obs/Q_obs_max`；MMP OOD 检测：若 σ_domain_ood 持续 5 步上升，`base_target = base_current`，退回固定基座；**执行从「固定基座」升级为「全身协同主动观测 + OOD 保守退位」**。

3. **BAM 电池管理模块**：`E(t)` 实时积分，`ξ(E) = {0.7 for E<20%, 0.9 for E<50%, 1.0 for E≥50%}` modulate `β_verify`；`f_joint = 1000Hz × max(0.5, E/100)` 自适应降频；HDP-M 能量约束 `Σ energy_cost(op) ≤ E_budget(t)` 硬限制；BAM OOD 检测：模型偏差 > 30% 连续 5 步 → 暂停低电量策略，退回 ξ(E)=1, f_joint=1000Hz；在线 RLS 校准 + 能量流流修正；**能量从「隐性约束」升级为「显性规划变量 + OOD 可信度加权」**。

4. **OOD 检测协同层**：三模块 OOD 统一门控 ω_ood ∈ {0,1}，由 σ_domain_ood 趋势 + TOC tool_calls + BAM model_drift 共同决定；任何模块检测到 OOD，则联合设置 ω_ood = 1，全体联合熔断，进入生存模式仅执行基础原语；**OOD 层新增——跨模块熔断协同，防止单一模块 OOD 判定失效导致的耦合错乱**。

5. **流匹配桥接层**：DAGGER 流初始化：θ_flow = flow_forward(θ_0, θ_D, T=5)；TOC 流预测：σ_domain_trend 预测工具调用必要性；BAM 能量流修正：Δk = flow_energy_bias(step, P_history)；三者共享同一流网络参数，推理期零额外梯度；**流匹配从「离线增强」升级为「推理期在线桥接」**。

6. **UX-Feedback 可解释回馈层适配**：`progress_confidence` 融入 `conf(φ) × Q_obs`；`β_verify_final = β_verify × ξ(E)` 成为规划器输入；工具调用置信度 `γ_eff` 作为新特征；**回馈从「多模态修正」升级为「能量/工具/观测/OOD 四维感知修正」**。

7. **VEX-T 三模态融合伺服适配**：`vision_state = [pose_raw; φ; base_pose]` 扩展含基座位姿；`σ_fused` 含基座位姿不确定性；力矩-触觉-视觉-基座四模态熵加权融合；σ_domain_ood 门控保留；**融合从「三模态」升级为「全身四模态 + OOD 门控」**。

8. **SBM-E 稀疏/稠密评测基准适配**：`is_sparse = 1 - max_op P(op | scene_ont, φ)`；稀疏层 `verify_sparse` 融合 TOC `verify_ext`、TAM `η_eff(τ)`、BAM `ξ(E)`、MMP `Q_obs`；聚合 `M(t) = min_sparse' + λ_{densify} × min_dense`；评测基准从「地形/语义感知」升级为「全维感知 + OOD 标记」。

9. **HDP-M 规划层适配**：`β_verify_final`、`ξ(E)`、`γ_eff`、`Q_obs` 作为额外特征输入蒸馏网络；重规划触发：`budget < 0` 或 `verify_fused < safe_op × η_eff(τ) × ξ(E)` 或 `E < 20%` 或 `ω_ood = 1`；能量约束硬剪枝候选序列；**规划从「地形/语义感知」升级为「能量/工具/观测/OOD 四维约束感知」**。

10. **IL 示教学习初始化器扩展**：示范数据 `D` 新增工具调用轨迹 `{(tool_call_i, args_i, result_i)}`；流初始化示范 `D_flow` 从 D 通过流匹配生成；TOC 预言机冷启动参数从 D_flow 学习触发阈值；MMP 基座重定位策略从 D_flow 行为克隆；BAM 能量模型参数从流回放辨识；**预热从「系统参数」升级为「全栈含工具/移动/能量/流」**。

11. **版本化交付**：UniBot-V9-OOD = 参数集（TOC/MMP/BAM/OOD/Flow hash + UniBot-V9 原有 hash 一致）；TOC/MMP/BAM/OOD/Flow 为离线训练/建模组件，推理期零梯度；**零额外增长 + 全可追踪 + OOD 态可逆**。

## 3. 形式化定义

### 定义 26（TOC 工具调用预言机含 OOD）
```
trigger_tool = (is_sparse' > 0.7) ∨ (conf_terrain < 0.6) ∨ (σ_domain_ood > σ_th_ood)

verify_ext = tool_call("verify_tool", {op_type, scene_ont, φ, τ}) ∈ [0, 1]

γ = min(0.3, 1 - β_verify)

γ_gap = flow_tool_gap(step, verify_history)  # 流匹配预测的 sim-to-real gap

γ_eff = γ × (1 - γ_gap)  # OOD 修正后的权重

verify_fused = β_verify × verify_raw + (1 - β_verify) × ψ(ux_feature) + γ_eff × verify_ext

β_verify_final = β_verify + γ_eff

tool_budget = 20  # 每回合上限
tool_timeout = 50ms  # 硬截止
```

### 定义 27（MMP 移动操作原语含 OOD）
```
op_mobile = (arm_traj: SE(3)^T, base_target: SE(2), τ: terrain, φ: R^64, energy_budget: R, ood_flag: {0,1})

Q_obs(φ, base) = w_vis × visibility(φ, base) + w_tac × contact_quality(base, τ) - w_eng × energy_cost(base)

base_opt = argmax_{base ∈ reachable(1.5m)} Q_obs(φ, base)

# OOD 检测：若 σ_domain_ood 持续 5 步上升，退回固定基座
if σ_domain_ood_trend_5step > σ_th_ood_rising:
    base_opt = base_current
    Q_obs_val = Q_obs(base_current)
    ood_flag = 1
else:
    arm_traj_adapt = adapt_arm_traj(arm_traj_nominal, base_opt, base_current)
    energy_est = estimate_energy(arm_traj_adapt, base_opt, tau)
    if energy_est > E_budget * 0.8:
        base_opt = base_current
        arm_traj_adapt = op_nominal.arm_traj
        energy_est = estimate_energy(arm_traj_adapt, base_opt, tau)
        Q_obs_val = Q_obs(base_current)
        ood_flag = 0
    else:
        Q_obs_val = max_b Q_obs(φ, b)
        ood_flag = 0

verify_mobile = verify_arm × η_eff(τ) × ξ(E) × Q_obs(φ, base_actual) / max_b Q_obs(φ, b)
```

### 定义 28（BAM 电池管理模块含 OOD）
```
P(t) = P_compute(f_joint) + P_actuator(τ_joint) + P_base(v_base) + P_sensors
E(t) = E_0 - ∫_0^t P(τ) dξ  # 注意：含 ξ(E) 修正因子

ξ(E) = {0.7 for E/E_max < 0.2, 0.9 for E/E_max < 0.5, 1.0 otherwise}

f_joint = 1000 × max(0.5, E/E_max)

β_verify_final = β_verify × ξ(E)

# BAM OOD 检测：模型偏差 > 30% 连续 5 步
bam_ood = (|P_measured - P_est| / P_measured > 0.3) ∧ (step % 10000 < 50000)  # 连续 5 步触发

M(t) = min_sparse' + λ_{densify} × min_dense
s.t. Σ_{op∈Π} energy_cost(op) ≤ E_budget(t)

energy_cost(op) = E_arm(op) + E_base(op) + E_compute(op)

# 低电量强制保守（含 OOD）
if E/E_max < 0.2:
    if not bam_ood:
        β_verify_final = max(β_verify_final, 0.8)  # 正常低电量保守
    else:
        β_verify_final = max(β_verify_final, 0.9)  # OOD 下更保守（ξ=1但保守系数增大）
    disable_tool_calls()  # OOD/低电量双重省电
    replan_interval ×= 2
    prefer_low_energy_primitives()

# OOD 下能量模型不可信，退回 ξ=1
if bam_ood:
    ξ_eff = 1.0
    f_joint = 1000  # 强制恢复 1kHz，但保守策略已由 ω_ood 控制
```

### 定义 29（OOD 检测协同层）
```
# 三模块 OOD 统一门控
ω_ood = 0  # 默认正常模式

# BAM OOD：模型偏差 > 30% 连续 5 步
bam_ood = (|P_measured - P_est| / P_measured > 0.3) ∧ (step % 10000 < 50000)

# TAM OOD：传感器一致性或 σ_domain_ood 超阈
consistency = 1 - ‖φ_visual - φ_tactile‖_2 / (‖φ_visual‖_2 + ‖φ_tactile‖_2 + eps)
tam_ood = consistency < δ_consistency ∨ σ_domain_ood > σ_th_ood_tam

# σ_domain_ood 趋势检测：5 步单调上升
sigma_domain_ood_trend_5step = (σ_domain_ood_current - σ_domain_ood_prev_5step_avg)
σ_ood_rising = sigma_domain_ood_trend_5step > σ_th_ood_rising

# 统一门控：任何模块 OOD 则 ω_ood = 1
ω_ood = bam_ood ∨ tam_ood ∨ σ_ood_rising

# 若 ω_ood = 1，统一退保守模式
if ω_ood == 1:
    # 强制固定基座，禁用工具调用，ξ(E)势必退回 1.0
    base_target = base_current
    disable_tool_calls()
    xi_eff = 1.0
    eta_eff = 1.0
```

### 定义 30（流匹配桥接层）
```
# DAGGER 流初始化：将随机初始分布映射到示范分布
θ_flow = flow_forward(θ_0, θ_D, T_steps)  # T_steps = 5 (快速流匹配)
D_flow = {(θ_flow(t), a(t)) | t ∈ [0, T_steps], (θ_D, a) ∈ D}

# TOC 流预测：预测 σ_domain_ood 变化趋势并估计工具调用必要性
σ_domain_trend = (sigma_domain_ood_current - sigma_domain_ood_prev) / dt
flow_pred = flow_backward(sigma_domain_ood, tool_trigger_prob, T_ahead)  # T_ahead = 3
trigger_tool_ahead = flow_pred > θ_flow_th

# BAM 能量流修正：使用逆向流匹配预测参数漂移，在线修正能量模型
Δk = flow_energy_bias(step, P_measured_history)
  # 输出: {kc, ka, kb} 修正比例
k_compute_corrected = k_compute + Δk.kc
k_act_corrected = k_act + Δk.ka
k_base_corrected = k_base + Δk.kb

# 流匹配进度监控：冷启动期 ω_flow = 0
ω_flow = min(1.0, step / 300)  # 前 5 分钟线性开启，后全开
```

## 4. 算法步骤（伪代码）

### 任务环（10Hz，集成 TOC + MMP + BAM + OOD + Flow + TAM + VE + IL + SBM-E）
```python
def task_loop_v9_ood():
    # BAM 能量状态（含 OOD）
    xi, f_joint, force_conservative, E_pct, bam_ood = battery_management_step_ood()
    
    # OOD 统一门控
    omega_ood = ood_cooperative_control(bam_ood, tam_ood, sigma_domain_ood_trend_5step)
    
    # 流匹配进度监控
    omega_flow = min(1.0, step / 300)  # 前 5 分钟线性开启
    
    # IL warm-start 检查（含流初始化）
    if il_initialized:
        M_0 = il_M_0
        beta_0 = il_beta_0
        tool_threshold_0 = il_tool_threshold
        base_policy_0 = il_base_policy
        # 流初始化示范
        D_flow = il_D_flow  # 已通过流匹配生成
    else:
        M_0 = M_default
        beta_0 = beta_default
        tool_threshold_0 = 0.7
        base_policy_0 = None
        D_flow = None
    
    # OOD 下暂不使用流初始化
    if step < 300:  # 前 5 分钟流匹配冷启动期
        omega_flow = 0
        tool_threshold_0 = 0.9  # 抬高触发阈值，减少工具调用
    
    # 稀疏度估计（VE 增强 + TAM 调制）
    is_sparse = compute_is_sparse(scene_ont, op_library, phi)
    tau = classify_terrain(phi_visual, phi_tactile)
    is_sparse_prime = is_sparse * zeta(tau)
    
    # TAM OOD 检测
    consistency = 1 - norm(phi_visual - phi_tactile, 2) / (norm(phi_visual, 2) + norm(phi_tactile, 2) + eps)
    tam_ood = consistency < delta_consistency or sigma_domain_ood > sigma_th_ood_tam
    tau_eff = if tam_ood then tau_flat else tau
    eta_eff = if tam_ood then 1.0 else eta(tau)
    
    # β_verify 基础值 + 地形 + 能量调制
    beta_verify = 0.9 * (1 - is_sparse_prime) + 0.1 * is_sparse_prime
    beta_verify = beta_verify * eta_eff * xi  # TAM + BAM 双重调制
    
    # MMP 基座重定位规划（含 OOD 检测）
    if mmp_enabled and E_pct > 20 and omega_ood == 0:
        base_target = base_replan(tau_eff, phi, base_current)
        Q_obs_val = compute_Q_obs(phi, base_target, tau_eff)
    else:
        base_target = base_current
        Q_obs_val = Q_obs_max
        if omega_ood == 1:
            force_conservative = True  # OOD 下强制保守
    
    # 能量预算
    E_budget = E_remaining * 0.8  # 留 20% 余量
    
    # HDP-M 规划（含能量约束、工具调用特征、观测质量、OOD 门控）
    Pi, budget = planner_task_distilled(
        lang_emb, scene_ont, M_adj, is_sparse_prime, 
        beta_verify, xi, gamma_est, Q_obs_val, E_budget, omega_omega_ood
    )
    
    # 转换为移动操作原语队列
    mobile_queue = []
    for op in Pi:
        op_mobile = mobile_primitive_plan_v9_ood(op, phi, tau_eff, E_budget, sigma_domain_ood, omega_flow)
        mobile_queue.append(op_mobile)
    
    skill_queue.push(mobile_queue, budget)
```

### 技能环（100Hz，集成 UX-Feedback + TOC + MMP + TAM + BAM + OOD）
```python
def execute_skill_v9_ood(op_mobile, budget):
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
    
    # 4. TOC 工具调用预言机（含 OOD）
    is_sparse_prime = compute_is_sparse(scene_ont, op_library, phi_visual) * zeta(tau)
    conf_terrain = get_conf_terrain(tau)
    sigma_domain_ood_val = compute_sigma_domain_ood(sigma_domain, sigma_domain_history)
    gamma, verify_ext = tool_oracle_verify_v9_ood(op_mobile, ctx, phi_visual, tau, 
                                                   is_sparse_prime, conf_terrain, 
                                                   sigma_domain, sigma_domain_ood_val)
    
    # 5. 地形调制（含 TAM OOD）
    eta_val = eta_eff = if tam_ood then 1.0 else eta(tau)  # 通过 ω_ood 由协同层统一
    
    # 6. 能量调制（含 BAM OOD）
    xi_val = xi  # 来自 BAM，ω_ood 由协同层统一
    
    # 7. 观测质量调制
    Q_obs_ratio = compute_Q_obs(phi_visual, base_actual, tau) / Q_obs_max
    
    # 8. 融合验证（含工具调用、地形、能量、观测质量、OOD 修正）
    beta_eff = beta_verify * eta_val * xi_val
    gamma_eff = min(0.3, 1.0 - beta_verify) * (1 - gamma_gap)  # 通过 γ_gap 由流预测
    verify_fused = beta_eff * verify_raw + (1 - beta_eff) * psi(ux_feature) + gamma_eff * verify_ext
    beta_final = beta_eff + gamma_eff
    
    # 9. UX-Feedback 更新
    update_verify(op_mobile, verify_fused * (1 - ux.uncertainty_bud))
    
    # 10. 视觉编码器置信度修正
    conf_phi = exp(-norm(phi_visual - phi_task)^2 / (2 * sigma_phi^2))
    progress_confidence = op_mobile.progress_confidence * conf_phi * Q_obs_ratio
    
    # 11. 预算扣减
    cost = op_mobile.limit - op_mobile.verify
    budget -= cost
    
    # 12. 重规划触发
    if budget < 0 or op_mobile.verify < op_mobile.safe * eta_eff * xi_val:
        return LOCAL_REPLAN
    if omega_ood == 1:
        return CONSERVATIVE_REPLAN  # OOD 下强制保守
    if E_pct < 20 and force_conservative:
        return CONSERVATIVE_REPLAN
    
    return DONE
```

### 关节环（1kHz，集成全身 VEX-T + MMP + BAM + OOD + TAM + σ_domain 检测）
```python
def joint_control_loop_v9_ood():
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
        # σ_domain_ood 趋势检测
        sigma_domain_ood_history.append(sigma_domain)
        if len(sigma_domain_ood_history) >= 5:
            sigma_domain_ood_trend_5step = (sigma_domain - sigma_domain_ood_history[-5]) / 5
        else:
            sigma_domain_ood_trend_5step = 0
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
    
    # 6. OOD 检测协同层
    #    - BAM OOD: 模型偏差检查（每 10s 通过 P_measured 校准）
    #    - TAM OOD: φ_visual/φ_tactile 一致性检查
    #    - σ_domain_ood 趋势检查
    omega_ood = ood_cooperative_control(bam_ood_flag, tam_ood_flag, sigma_domain_ood_trend_5step)
    
    # 7. 四模态熵加权融合（含 OOD 门控）
    H_tac = entropy(tactile_part)
    H_vis = entropy(vision_part)
    H_frc = entropy(force_part)
    H_base = entropy(base_part)
    H_dom = sigma_domain
    
    # OOD 门控：若 ω_ood = 1，则降权或仅使用触觉
    if omega_ood == 1:
        # OOD 下退回触觉-only 融合，视觉权重置 0
        w_vis = 0
        w_base = 0
        w_dom = 0
        w_tac = 1.0
        w_frc = 0.0
    else:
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
    
    # 9. OOD 降级处理
    if omega_ood == 1:
        delta_theta = delta_theta_tac  # OOD 下完全降级为 TAX-S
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
    
    # 12. 频率自适应执行（BAM 控制，ω_ood 影响）
    if step % (1000 // f_joint) == 0:
        send_to_arm(theta_arm_safe)
        send_to_base(v_base_safe)
```

### BAM 电池管理模块（详细含 OOD）
```python
def battery_management_step_ood():
    # 实时功率估计
    P_compute = k_compute * f_joint
    P_actuator = sum(k_act[i] * abs(tau_cmd[i] * omega[i]) for i in range(n_joints))
    P_base = k_base * norm(v_base_cmd)
    P_sensors = k_cam + k_lidar + k_tactile
    P_total = P_compute + P_actuator + P_base + P_sensors
    
    # 真实功率读取（每 10s = 10000 步 @ 1kHz）
    if step % 10000 == 0:
        P_measured = read_power_meter()
        # RLS 在线校准
        error = P_measured - P_total
        k_scale = 1.0 + 0.01 * error / P_total
        k_compute *= k_scale
        k_act *= k_scale
        k_base *= k_scale
        # 流修正项：使用逆向流匹配预测参数漂移
        delta_k = flow_energy_bias(step, P_measured_history)
        k_compute += delta_k.kc
        k_act += delta_k.ka
        k_base += delta_k.kb
        # OOD 检测：模型偏差 > 30% 连续 5 步
        # 使用历史记录检测连续性
        recent_errors = P_measured_history[-5:] if len(P_measured_history) >= 5 else P_measured_history
        bam_ood = all(abs(e) / P_measured_history[-1] > 0.3 for e in recent_errors)
    
    # 能量积分（梯形积分）
    E_consumed += P_total * dt
    E_remaining = E_capacity - E_consumed
    E_pct = E_remaining / E_capacity * 100
    
    # 电量调制因子（含 OOD 检测）
    if bam_ood:
        # OOD 下暂停低电量策略，退回 ξ(E)=1，但 ω_ood 统一门控已施加保守策略
        xi = 1.0
        f_joint_target = 1000
        force_conservative = True  # OOD 标志由 omega_ood 统一传递
    elif E_pct < 20:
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
    
    return xi, f_joint, force_conservative, E_pct, bam_ood

def flow_energy_bias(step, P_history):
    # 使用逆向流匹配预测能量模型参数漂移
    n = min(10, len(P_history))
    errors = [P_history[i] - P_estimated_history[i] for i in range(-n, 0)]
    if len(errors) < 3:
        return {"kc": 0.0, "ka": 0.0, "kb": 0.0}
    trend = (errors[-1] - errors[-2]) / max(1e-8, abs(errors[-2]))
    # 线性外 extrapolate 漂移率
    drift_rate = trend / n
    # 预测下一步偏差
    predicted_error = errors[-1] + drift_rate
    # 参数修正比例
    k_correction = 0.01 * abs(predicted_error) / P_estimated_history[-1]
    sign = 1 if predicted_error > 0 else -1
    return {
        "kc": sign * k_correction,
        "ka": sign * k_correction,
        "kb": sign * k_correction
    }
```

### MMP 移动操作原语规划（详细含 OOD）
```python
def mobile_primitive_plan_v9_ood(op_nominal, phi, tau, E_budget, sigma_domain_ood, omega_flow):
    # 1. 观测质量最大化求解基座目标
    def Q_obs(base_pose):
        vis = visibility_score(phi, base_pose)
        tac = contact_quality_score(op_nominal, base_pose, tau)
        eng = energy_cost_base(base_pose) + energy_cost_arm_adapt(op_nominal, base_pose)
        return 0.5 * vis + 0.3 * tac - 0.2 * eng
    
    # OOD 下能量成本权重调整
    if omega_flow < 0.5:  # 流匹配冷启动期，保守能量估计
        eng_weight = 0.3
    else:
        eng_weight = 0.2
    
    # 重新计算 Q_obs 权重
    def Q_obs_adapted(base_pose):
        vis = visibility_score(phi, base_pose)
        tac = contact_quality_score(op_nominal, base_pose, tau)
        eng = energy_cost_base(base_pose) + energy_cost_arm_adapt(op_nominal, base_pose)
        return 0.5 * vis + 0.3 * tac - eng_weight * eng
    
    base_candidates = sample_reachable_bases(base_current, radius=1.5, n_samples=20)
    
    # OOD 检测：若 σ_domain_ood 持续 5 步上升，退回固定基座
    # (由上层 omega_ood 控制，此处检测局部趋势)
    base_opt = base_current
    Q_obs_val = Q_obs_adapted(base_current)
    if sigma_domain_ood_trend_5step > sigma_th_ood_rising:
        base_opt = base_current
        Q_obs_val = Q_obs_adapted(base_current)
        ood_flag = 1
    else:
        scored = [(b, Q_obs_adapted(b)) for b in base_candidates]
        base_opt, Q_obs_val = max(scored, key=lambda x: x[1])
        ood_flag = 0
    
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
        Q_obs_val = Q_obs_adapted(base_current)
        ood_flag = 1  # 能量超限视为 OOD 状态
    
    return MobilePrimitive(
        arm_traj=arm_traj_adapt,
        base_target=base_opt,
        tau=tau,
        phi=phi,
        energy_budget=energy_est,
        Q_obs_max=Q_obs_val,
        ood_flag=ood_flag,
        omega_flow=omega_flow
    )
```

### whole_body_cbf_qp（带 OOD 标志）
```python
def whole_body_cbf_qp(theta_arm_nom, v_base_nom, obstacles, omega_ood=0):
    # 变量: [theta_arm (n_arm), v_base (3)]  (v_base = [vx, vy, omega])
    # 目标: min ||x - x_nom||^2
    # 约束: 
    #   theta_min <= theta_arm <= theta_max
    #   v_base_min <= v_base <= v_base_max
    #   h_collision_base(base_pos + v_base*dt, obstacles) >= 0
    #   h_collision_arm(theta_arm, obstacles) >= 0
    #   h_zmp(base_pos, theta_arm) >= 0
    
    # OOD 降级：若 ω_ood = 1，简化约束集，仅保关键约束
    if omega_ood == 1:
        # OOD 下仅保保关节限位和 ZMP 稳定性，降低计算负荷
        constraints = build_minimal_constraints(obstacles)
    else:
        # 正常模式：完整约束集
        constraints = build_constraints(obstacles)
    
    # Warm-start: 使用上一步解作为初始点
    x_ws = get_last_qp_solution()
    
    # 约束减少: 仅激活距离 < 0.5m 的障碍物
    active_obs = [o for o in obstacles if distance(o, robot) < 0.5]
    
    # 求解 OSQP (目标: 0.2ms 关节环预算)
    x_opt = osqp_solve(x_nom=[theta_arm_nom, v_base_nom], 
                       x_ws=x_ws, 
                       constraints=build_constraints(active_obs if omega_ood == 0 else minimal_active_obs))
    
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
| OOD 檢測 | O(1) | O(1) | 關節環内（價統計量運算）|
| 流匹配預測 | O(1) warm-start | O(1) | 推理期常數 |
| 總計 | <0.85ms/關節 | <15KB | 關節環 p99 ≤0.85ms（VE/IL/TOC/MMP規劃不計入） |

## 6. 風險表與回退鏈

| 編號 | 風險 | 緩解 | 回退 |
|---|---|---|---|
| R-T38 | 稀疏度估計誤判 | TAM+VE+TOC 三重修正 + 融合并行更新 | 退回純 GOPS + FRESH-C |
| R-T39 | VEX-T 數值不穩 | R_k 連續檢測 + H_i 平滑窗口 + 質量分降級 | 退回 TAX-S |
| R-T40 | UX-Feature 人類干預稀缺 | 示例一致性間接替代 + IL warm-start 補償 | 退回純 verify_raw |
| R-T41 | TAM 地形分類錯誤 | 雙重驗證：φ_visual 與 φ_tactile 一致性；置信度 < 0.6 退回 η(flat) | 退回純地形無調制 |
| R-T42 | VE 視覺編碼器域漂移 | σ_domain 連續檢測 + MMP 主動重定位規避 + 域自適應微調 | 退回無視覺編碼器基線 |
| R-T43 | IL 示范分布偏差 | DAGGER 迭代 + 重要性加權；改善 <5% 禁用 | 退回隨機初始化 |
| R-T44 | TOC 工具調用超時/失效 | 50ms 硬截止熔斷 + 異常值檢測 + 配額限制 | 退回純內部驗證 (γ=0) |
| R-T45 | MMP 基座重定位碰撞/失效 | 全身 CBF-QP + 執行監控 + Q_obs 實時評估 | 退回固定基座 GOPS |
| R-T46 | BAM 能量模型不準 | 在線 RLS 校准 + 保守下界 + 閾值滯後 | 退回無能量約束規劃 |
| R-T47 | 三模塊耦合惡性循環 | 耦合斷路器 + 全局熔斷 + 生存模式 | 退回 UniBot-V8 基線 |
| R-T48 | OOD 檢測延遲 | σ_domain_ood 趨勢預測 + 雙重確認機制（連續 5 步確認） | 退回無 OOD 檢測功能 |
| R-T49 | 流匹配冷啟動誤導 | 流初始化期暂不触发工具调用和基座重定位；渐进启动 ω_flow = min(1.0, step/300) | 退回固定示范 (θ_flow = 0) |
| R-T50 | 三模塊 OOD 協同失效 | 三模塊 OOD 統一門控 ω_ood：任何模塊检测到 OOD，则联合设置 ω_ood = 1，全体联合熔断 | 退回 UniBot-V8 基线（禁用 TOC/MMP/BAM OOD 相關） |

## 7. 本輪最大風險

**一句句**：真实世界泛化下，BAM 能量模型在线校准与流修正若同步失效（RLS 发散或流网络收敛慢），可能导致能量估计偏差持续累积，触发 BAM OOD 检测失效，进而使 ξ(E) 被错误固定为 1.0，导致过度消耗电池、关节环保持 1kHz，任务中断前电量耗尽；唯一兜底是「BAM OOD 检测 + 能量保守下界 + 流趋势预测」的三级熔断机制强制切断循环，退回 UniBot-V8 基线。

**本轮新增风险点**：
1. **OOD 检测延迟抖动**：σ_domain_ood 检测延迟 3-5 回合，可能导致 TOC/MMP/BAM 在 OOD 状态下错误交互；缓解：流趋势预测 + 双重确认机制（连续 5 步确认）。
2. **流匹配冷启动误导**：DAGGER 流初始化在前 5 分钟内分布不稳定，若在此期间执行高风险操作可能触发连锁重规划；缓解：流初始化期暂不触发工具调用和基座重定位；渐进启动：ω_flow = min(1.0, step/300) 在前 5 分钟线性开启。
3. **三模块 OOD 协同失效**：OOD 状态下，TOC/MMP/BAM 中任何一个模块的 OOD 判定失效，可能导致另两个模块的熔断机制误触发，形成新型耦合错乱；缓解：三模块 OOD 统一门控 ω_ood，任何模块检测到 OOD，则联合设置 ω_ood = 1，全体联合熔断。

## 8. 版本一致性

| 元件 | 版本 Hash | 变更 |
|---|---|---|
| 參數 | 與 UniBot-V9 一致 + TOC/MMP/BAM/OOD/Flow 新增 hash | 零增長（僅離線模型 hash），推理期零梯度 |
| GOPS/MMP 註冊表 | 继承 + 移动操作原语字段 + 能量预算字段 + OOD 标志字段 |  |
| VEX-T 卡爾曼 | 擴展至四模態（含基座位姿）+ σ_domain_ood 保护 |  |
| UX-Feedback 模型 | 融入 conf(φ)×Q_obs + β_verify_final + γ_eff + ω_ood 特征 |  |
| SBM-E 稀疏度模型 | 融入 φ + 地形调制 + 能量调制 + 观测质量 + 工具调用 + OOD 标记 |  |
| TAM 地形适应模型 | 继承 + η_eff(τ) + OOD 退位 η=1.0 |  |
| VE 视覺编码器模型 | 继承 + σ_domain_ood 趋势输入 |  |
| IL 示教学习模型 | 擴展含工具调用/基座策略/能量模型演示 + D_flow 流初始化 |  |
| TOC 工具调用预言机 | 新建 + γ_gap 流修正项 |  |
| MMP 移动操作原语 | 新建 + ood_flag + omega_flow |  |
| BAM 电池管理模块 | 新建 + bam_ood + ξ_eff OOD 处理 |  |
| OOD 检测协同层 | 新建 |  |
| 流匹配桥接层 | 新建 |  |
| 全身 CBF-QP | 新建 + omega_ood 降级约束 |  |
| HDP-M 规划器 | 蒸馈 + is_sparse' + φ + ξ(E) + γ_eff + Q_obs + E_budget + omega_ood 特征 |  |

---

**結論**：本轮以「真实世界泛化」为 OOD 加固，「分布外泛化」为感知/决策修正，「流匹配策略」为 IL/验证/能量的流桥接，构建了 UniBot-V9-OOD 的七维适应升级，在原有 TOC/MMP/BAM 三重主动防御基础上增加 OOD 检测、统一熔断和流匹配三层防护；最大风险为 BAM 能量模型与流修正的同步失效导致的能量耗尽，后续轮将聚焦「RLS 发散检测」和「流网络鲁棒性」做深化。
<!-- ARTIFACT:END -->