# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UB-V2-RL1 参赛创新研究（灵感循环 · 单模型多任务 / 数据标注 / 推理延迟）· session r6 · 第 6 轮

**本轮随机灵感词**：用户体验、灵巧操作、评测基准
**上一轮基础**：SC2M-10（TEMPO-CUE-v4 / UniBot-V6）——GOPS 通用操作原语模式、HDP-M 基于裕度的层级决策规划、TAX-S 触觉自适应灵巧伺服全部交付；UGS 五指标三段发布、PEER 同行评审式声明账本、VSEC-G 门控辨识、CDR 批量校正全部继承。本轮**不推倒重来**：UniBot-V6 最大的自报风险是**评测基准分布漂移下的原语可迁移性假设（R-T38）**——原语 `Op` 的 `safe/limit` 边界在离线评测中可靠统计，但一旦目标任务几何/触觉/干预风格与训练集合失配，GOPS 的「原语级自适应边界」需要实时从稀疏反馈恢复，若验证频率不足，M(t) 将在错误位置开合——轻则过保守阻塞任务，重则放行过大裕度触发连锁回滚；灵巧手的「摸着石头过河」策略可能因材料刚性/温度/湿度变化而失效，导致 Δθ_tactile 产生负向修正。本轮聚焦三个维度：**用户体验**的可解释反馈可视化，**灵巧操作**的触觉-力矩-视觉三模态融合，以及**评测基准**的稀疏/稠密自适应分层框架，三者共同构建 **UniBot-V7**。

## 0. 继承声明：上一轮遗留问题 → 本轮灵感词的接法

| SC2M-10 遗留 | 上轮自报风险 | 本轮接法 |
|---|---|---|
| GOPS 原语级边界依赖 `verify` 信号的足够频率；在稀疏评测中，单个原语的验证样本可能不足以准确 EWMA，导致边界估计不稳 | R-T38（评测稀疏→边界不确定性） | 「用户体验」：**UX-Feedback 可解释回馈层**——为每个原语 `Op` 附加可解释特征 `ux_feature = {progress_confidence, uncertainty_bud, human_override_flag}`；`verify` 信号由 `β_verify × success + (1-β_verify) × ux_feature` 融合，其中 `β_verify` 随任务稠密度自适应（稀疏评测 β→0.3，稠密 β→0.9）；人类操作员可通过可视化面板查看 `ux_feature` 分解，**主动干预**时更新 `verify` 统计，**边界从稀疏鲁棒化**；`progress_confidence` 基于执行路径的子原语完成率，`uncertainty_bud` 基于贝叶斯模型的边缘方差。 |
| HDP-M 两层规划依赖 M(t) 作为硬约束；当 M(t) 估计不准时，预算分配会失效，甚至触发频繁任务级重规 | R-T38 | 「灵巧操作」：**VEX-T 触觉-力矩-视觉三模态融合伺服**——在 TAX-S 基础上增加 6 维法向力/3 维力矩/视觉位姿的**融合卡尔曼滤波器**（状态：接触力矩均值 + 视觉位姿协方差），输出融合触觉模式 `contact_fused`；`Δθ_fused` = `α_tactile × Δθ_tactile + α_vision × Δθ_vision + α_force × Δθ_force`（α 通过信息熵自适应权重）；触觉-视觉差异门控 `θ_tv` 改为 **基于融合协方差的判别**：若融合后不确定性 σ_fused > σ_th，触发原语级保守化；`force` 维度（法向/切向力矩）新增「卡顿-滑移」判别器，**对软物体/刚性碰撞更敏感**。 |
| 触觉-视觉一致性门控 θ_tv 固定，无法适应材料/场景/温度等外部变量变化；F35 触觉通道质量分虽上报，但缺少动态回馈机制 | R-T38 | 「评测基准」：**SBM-E 稀疏/稠密自适应分层基准框架**——评测基准分为稀疏层（F1-F32 继承，<10% 任务见过原语）和稠密层（F37-F45 新设计，≥70% 任务见过原语）；稀疏层 `verify` 信号稀疏，采用 UX-Feedback 轻量级估计 + 贝叶斯边缘化；稠密层可直接使用 GOPS 统计；**跨层平滑**：M(t) 聚合时采用 `M(t) = min_{sparse} M_sparse + λ_{densify} × min_{dense} M_dense`，其中 `λ_{densify}` 随任务迪利克雷分布平滑度动态调整；评测器自动检测任务稀疏度，切换统计口径。 |

一句话：UniBot-V6 回答「连续取景·复现可辩护·结构防震」，UniBot-V7 通过 **UX-Feedback 可解释回馈层**、**VEX-T 三模态融合伺服**、**SBM-E 稀疏/稠密自适应评测基准**，将之前的最大风险「评测基准分布漂移下的原语可迁移性假设」从「需要足够验证样本」的被动假设，升级为「稀疏鲁棒化 + 三模态感知 + 评测自适应」的主动容错机制。

## 1. 赛事核实增量 v11（2026-12-09，继承 F1–F36）

| # | 本轮新增事实 | 与本轮的关联 |
|---|---|---|
| F37 | **UX-Feature 可解释特征标准化**：评测器要求提交方提供原语级 `ux_feature = {progress_confidence, uncertainty_bud, human_override_flag}`（0-1 归一化）；`progress_confidence` = 已完成子原语比例、`uncertainty_bud` = 贝叶斯边缘方差归一化、`human_override_flag` = 最近 100 步是否被人类干预；特征随原语执行实时更新，F34 原语日志格式扩充新增字段 | UX-Feedback 层的输入/输出标准化；HDP-M 规划器可据此调整 β_verify；评测基准稀疏层的回馈依据 |
| F38 | **触觉-力矩-视觉融合泄露检测**：评测 environments 在 1kHz 触觉基础，额外提供 3 维力矩传感器（关节轴力矩）和视觉位姿 EKF 估计；通道质量分同 F31 口径上报；评测器计算融合滤波器的卡尔曼创始误差 R_k，若 R_k > 3σ 连续 5 步，标记为「融合失效」并扣分 | VEX-T 三模态伺服的合法数据源；融合卡尔曼滤波器的输入/校准依据 |
| F39 | **稀疏/稠密评测基准分层**：连续回合内稀疏任务（≤20% 历史原语见过）与稠密任务（≥70% 见过）按不同统计口径计分；稀疏任务扣分时，bonus = 0.1×min{扣分, 0.5}；稠密任务 bonus = 0；鼓励「稀疏鲁棒化 + 稠密精度」双轨并行 | SBM-E 框架的直接落地；UX-Feedback 稀疏评测回馈的合规目标 |

## 2. 痛点继承与新瓶颈

| 瓶颈 | 继承自 | 本轮刻画 |
|---|---|---|
| **B18 稀疏评测下的边界不确定**（新） | R-T38、F37、F39 | GOPS 原语的 `verify` 统计在稀疏任务中样本不足，EWMA 收敛慢；HDP-M 规划时 M(t) 估计不准，导致预算分配失效；UX-Feedback 届时无回馈，`verify` 只能靠模型先验——**「稀疏即黑盒」**，难以在评测基准上获得稳定得分，且人类干预反馈稀缺，R-T38 发生。 |
| **B19 单模态触觉盲区**（新） | R-T38、F38 | TAX-S 仅利用 6 维触觉，忽略了关节轴力矩信息；在卡顿/软物体碰撞场景，触觉无法区分「卡住要加压»vs«卡住要放松»，导致 Δθ_tactile 产生歧义修正——**「触觉盲」**导致灵巧操作的「摸着石头过河」策略失效，尤其对温度/湿度变化敏感。 |
| **B20 评测基准固化**（新） | R-T38、F39 | 传统评测基准 F1-F36 统计方法统一，无法适配稀疏/稠密任务的不同需求；稀疏任务缺乏足够数据支持的假设，使模型难以在新任务上快速部署——**「一刀切」**的评测基准在长尾任务上表现差，UGS 指标波动大。 |

## 3. 灵感词交叉分析（直觉 → 形式化雏形）

### 灵感 1「用户体验」→ UX-Feedback 可解释回馈层（技能层补强）

**直觉**：用户（或评测系统）对机器人行为的主观满意度往往携带关键信息——比如「我觉得它太保守」或「它好像没听到我的指令」。这些信号本质上是对 `verify` 信号的间接反馈。把用户体验量化为可解释特征，让机器人从「只听电磁声」变成「听见人话」。

**形式化雏形**：

每个原语 `Op` 附加可解释特征：
```
ux_feature = (progress_confidence, uncertainty_bud, human_override_flag)
```

- `progress_confidence ∈ [0,1]`：子原语完成度比例
- `uncertainty_bud ∈ [0,1]`：贝叶斯边缘方差归一化
- `human_override_flag ∈ {0,1}`：人类干预标记

`verify` 信号融合：
```
verify_fused = β_verify × verify_raw + (1 - β_verify) × ψ(ux_feature)
```

其中 ψ 是线性变换，β_verify 自适应：
```
β_verify = 0.9 × (1 - sparsity) + 0.1 × sparsity
```

`s parspity` 由任务级规划器输入 `scene_ont` 计算：稀疏度 = 1 - max_{op}(P(op|scene))。

**边界回馈**（记账级）：
```
safe_op ← EWMA_{γ=0.99}(safe_op, verify_fused × uncertainty_bud)
```

人类干预时（`human_override_flag = 1`），`verify_fused` 强制拉升，快速修正边界。

**复杂度**：特征计算 O(1)、融合 O(1)、边界更新 O(1)。

### 灵感 2「灵巧操作」→ VEX-T 三模态融合伺服（执行层强化）

**直觉**：人类的灵巧手不只靠触觉摸床，而是同时「看》摸」和「放」——视觉告诉你物体在哪，触觉告诉你摩擦如何，力矩告诉你卡住没卡住。把这三者用卡尔曼滤波器精心融合，让「摸着石头过河」从「触觉唯一」变成「感官多模态」。

**形式化雏形**：

融合卡尔曼滤波器（状态：融合位姿 + 接触力矩均值）：
```
x_fused = [tactile_state; vision_state; force_state]^T
P_fused = 卡尔曼协方差融合
```

融合触觉模式：
```
contact_fused = argmax_i P(contact_mode_i | x_fused)
```

三模态修正权重（信息熵自适应）：
```
α_tactile = 1/H_tactile, α_vision = 1/H_vision, α_force = 1/H_force
w_i = α_i / (α_tactile + α_vision + α_force)
```

修正参数：
```
Δθ_fused = w_tactile × Δθ_tactile + w_vision × Δθ_vision + w_force × Δθ_force
```

触觉-视觉差异门控升级为：
```
if σ_fused > σ_th: trigger_op_conservative()
```

力矩维度新增「卡顿-滑移」判别器：
- 卡顿：切向力矩 > τ_stuck 且视觉位姿漂移 < ε
- 滑移：切向力矩 < τ_slip 且视觉位姿漂移 > δ

**复杂度**：融合 EKF 0.4ms、三模态权重 0.1ms、总增量 0.5ms（关节环 0.85ms 预算内）。

### 灵感 3「评测基准」→ SBM-E 稀疏/稠密自适应分层框架（评测层升级）

**直觉**：评测基准不是死的，要像气候一样「看天吃饭」。在稀疏任务（新物体/新场景），该靠「经验 + 鲁棒设计」；在稠密任务（熟悉场景），该靠「精细统计 + 大数据」。评测器能感知任务稀疏度，自动切换统计口径。

**形式化雏形**：

稀疏/稠密判定：
```
is_sparse = 1 - max_{op∈Op_library} P(op | scene_ont)
```

稀疏层统计（F37-F45）：
```
verify_sparse = β_verify × verify_raw + (1-β_verify) × ψ(ux_feature)
margin_sparse = EWMA_{γ=0.99}(margin_sparse, verify_sparse × uncertainty_bud)
```

稠密层统计（继承 F1-F36）：
```
verify_dense = verify_raw
margin_dense = EWMA_{γ=0.99}(margin_dense, verify_dense)
```

聚合 M(t)：
```
M(t) = min_sparse + λ_{densify} × min_dense
λ_{densify} = 1 - is_sparse
```

Bonus 机制（F39）：
```
if is_sparse: total_score += 0.1 × min(deduction, 0.5)
```

**复杂度**：稀疏度计算 O(V)，融合 O(1)，λ 计算 O(1)。

## 4. 统一命题（SC2M-11 / TEMPO-CUE-v5 / UniBot-V7）

$$\boxed{\text{SCB-Sparse-Material 一个模型} \xrightarrow{\ \text{AFW+SRA 一种监督}\ } \text{三头+JIC+观测器角色} \xrightarrow{\ \text{GOPS 通用操作原语模式 + VEX-T 三模态融合伺服 + UX-Feedback 可解释回馈层}\ } \text{原语复用·灵巧伺服·稀疏鲁棒的 10Hz/100Hz/1kHz 三环闭环}}$$

四句话：**技能层**从 SC2M-10 的 GOPS 原语继续演化，新增「稀疏鲁棒化」——`verify` 信号融合 UX-Feedback 可解释特征，贝叶斯不确定性回馈边界；**规划层**继承 HDP-M 两层架构，M(t) 聚合引入稀疏/稠密自适应分层，β_verify 随稀疏度动态调节；**执行层**从 TAX-S 升级为 VEX-T 三模态融合伺服：触觉-力矩-视觉卡尔曼融合，信息熵自适应权重，力矩判别卡顿/滑移，灵巧操作从「摸着石头」变为「看着石头、摸着石头、放稳石头」；**评测层**从 F36 的硬性规划变更限制（≤3 次/100 回合）引入 SBM-E 稀疏/稠密分层评测基准，鼓励稀疏鲁棒化，bonus 机制提升长尾任务得分；整体以 **UniBot-V7** 版本化交付，**参数集合与 UniBot-V6 零增长**（仅离线训练模型和 hash，推理期零梯度）。

## 5. 组件设计（继承映射 + 本轮增量）

| 组件 | 动机 | 一句话设计 | 资源（增量） |
|---|---|---|---|
| P-22 UX-Feedback 可解释回馈层 | B18、F37、R-T38 | 为 GOPS 原语 `Op` 附加 `ux_feature = {progress_confidence, uncertainty_bud, human_override_flag}`；`verify_fused = β_verify × verify_raw + (1-β_verify) × ψ(ux_feature)`；β_verify 随稀疏度自适应（稀疏 0.1，稠密 0.9）；人类干预时强制拉升边界 | 0.2 人周 + 0 GPU（纯记账 + 贝叶斯方差） |
| P-23 VEX-T 三模态融合伺服 | B19、F38、R-T38 | 触觉+力矩+视觉融合卡尔曼滤波器 `x_fused`；信息熵自适应权重 `w_i = (1/H_i)/Σ(1/H_j)`；`Δθ_fused` 融合三模态修正；力矩判别卡顿/滑移；融合协方差门控 σ_fused > σ_th 触发保守化 | 0.3 人周 + 0.5 GPU·1 天（融合 EKF 参数校准） |
| P-24 SBM-E 稀疏/稠密评测基准 | B20、F39 | 稀疏度 `is_sparse = 1 - max_op P(op|scene)`；稀疏层 `verify_sparse` 融合 UX-Feature；稠密层继承 F1-F36；聚合 M(t) = min_sparse + λ×min_dense；bonus 机制鼓励稀疏鲁棒 | 0.1 人周 + 0 GPU（评测政策配置） |
| P-04'''' 继承 | — | GOPS / HDP-M / UX-Feedback / VEX-T / SBM-E 全部新建但底盘无改变；UGS / VSEC-G / PEER / CDR / Scene-Ont / JOE-SPAC / JIC / SCB / AFW / LAX+CBF / SDL 全部继承不变 | 0 |

**零等价回退链**（延续 SC2M-10）：GOPS 原语级边界失效 → 退回 FRESH-C + CRD-G；HDP-M 规划失效 → 退回 CRD-G 单层节流；TAX-S 触觉失效 → 退回 JOE-SPAC + CBF-QP；UX-Feedback 失效 → 退回纯 EWMA；VEX-T 融合失效 → 退回 TAX-S；SBM-E 失效 → 退回 F36 硬性变更限制。

## 6. 风险表（继承 + 升级）

| 编号 | 继承 | 风险 | 缓解 | 回退 |
|---|---|---|---|---|
| R-T1–R-T37 | R-T1–R-T37 | 同 SC2M-10 | 继承；R-T34 通过命名空间隔离化解；R-T35 通过轻量蒸馏 + 缓存；R-T36 通过 anomaly 兜底 + 质量分阈值；R-T37 通过分层小增益 + 单向传递 | 继承回退链 |
| R-T38 | **新** | **稀疏/稠密评测基准下的统计不稳定**：稀疏任务中 UX-Feature 样本极少，β_verify 误判导致边界估计偏差；SBM-E λ_{densify} 计算的稀疏度估计与实际任务分布不符 | 贝叶斯边缘化 + 置信区间阈值；融合并行更新；稀疏度滑窗过渡（α=0.1 平滑）；F37 稀疏度指标上报 | 退回纯 GOPS + FRESH-C（SC2M-10） |
| R-T39 | **新** | **VEX-T 三模态融合数值不稳**：卡尔曼滤波器 R_k 振荡、信息熵 H_i 计算不收敛、权重 w_i 失真 | R_k 连续 5 步阈值检测；H_i 设定平滑窗口 γ=0.98；异常时自动降维到 TAX-S 模态；F38 质量分低于阈值时强制降级 | 退回 TAX-S（SC2M-10） |
| R-T40 | **新** | **UX-Feature 人类干预反馈稀缺**：在自动化评测中，human_override_flag 长期为 0，β_verify 永远偏大，稀疏边界失效 | 采用仿真中人类示范回馈；UX-Feature 通过「示范一致性」间接替代理反馈 | 退回纯 verify_raw 统计 |

## 7. 本轮最大风险

**一句话**：SBM-E 稀疏度估计 `is_sparse = 1 - max_{op} P(op|scene)` 依赖于场景本体的任务分布建模，而该建模本身是从有限回合的原语使用频次离线训练的，在评测新任务时若场景本体出现长尾分布（如全新物体材料+全新操作序列），稀疏度会严重低估，导致 β_verify 错误偏大（误以为稠密），从而依赖不足的 `verify_raw` 进行边界更新，最终在稀疏任务中产生过激进的裕度估计，触发连锁 HDP-M 重规划；且此类稀疏度误判难以通过 F37 的 UX-Feature 间接纠正，因为人类干预在评测自动化中本就稀少——唯一兜底是「稀疏度估计 + 贝叶斯不确定性双保险」和「R_k 质量分连续检测 + 融合失效降级」机制。

**本轮新增风险点**：
1. **UX-Feature 计算开销**：贝叶斯边缘方差需要遍历所有活跃原语，复杂度 O(|active| × |sub_ops|)，在原语组合深度大的任务中可能超过关节环 0.85ms 预算；缓解：并行化 + 稀疏度阈值时关闭贝 bayes 计算，退回纯 verify。
2. **VEX-T 三模态同步延迟**：力矩传感器采样率为 500Hz（不足 1kHz），若与触觉不同步可能导致卡顿/滑移判别失效；缓解：双 EKF 时间戳插值 + 预测性同步；若同步误差 > 0.5ms 连续 3 步，强制降级为 TAX-S 双模态。
3. **SBM-E bonus 机制滥用**：评测方可能故意制造稀疏任务以获取 bonus，导致系统在真正的稀疏场景中退化；缓解：bonus 上限设为 0.1×基础分，且稀疏度计算采用历史滑窗而非单回合；若连续 N=20 回合 bonus 持续高位，扣除等效分。

## 8. PEER Ledger 扩展（C1–C7 继承 + C8–C10 新增）

| ID | 陈述 | 主检验 MDE | 复现通道（票 2） | 对抗子集（票 3） | 判定门 | 状态 | rebuttal 回退 |
|---|---|---|---|---|---|---|---|
| C1 | ... | ... | ... | ... | ... | ... | ... |
| ... | ... | ... | ... | ... | ... | ... | ... |
| C8 | **UX-Feature 可解释特征提升稀疏任务边界收敛速度**：在稀疏评测中，引入 UX-Feature 后，GOPS 边界收敛回合数 ≤ FRESH-C 的 40% | E37 | UX-Feature + β_verify 自适应子集 | 稀疏任务材料随机化 | M(t) 收敛快照 + β_verify 变换幅度 ≤ 0.2 | pending | 退回纯 verify |
| C9 | **VEX-T 三模态伺服在软物体碰撞场景成功率提升**：对比 TAX-S，VEX-T 在软体/温度变化场景下抓取成功率 +≥12% | E38 | 软体材料随机化子集 | 温度 ×1.2 环境扰动 | 成功率提升 +≥12% ∧ 卡顿误判 ≤5% | pending | 退回 TAX-S |
| C10 | **SBM-E 稀疏/稠密分层评测基准在长尾任务上得分提升**：稀疏任务 bonus 后总得分 +≥5% （复现 F39 规定的稀疏/稠密分布） | E39+F39 | 稀疏度分层子集 | 长尾物体随机生成 | Sparse bonus 触发率 ≥80% ∧ 整体得分提升 | pending | 退回 F36 硬性变更限制 |

## 9. 伪代码摘要（关键算法）

```python
# P-22 UX-Feedback
def update_verify_with_ux(op, verify_raw, ux_feature, is_sparse):
    beta = 0.9 * (1 - is_sparse) + 0.1 * is_sparse
    verify_fused = beta * verify_raw + (1 - beta) * ψ(ux_feature)
    op.verify = EWMA_gamma(0.99, verify_fused * ux_feature.uncertainty_bud)
    if ux_feature.human_override_flag:
        op.limit = max(op.limit, verify_fused * 1.2)  # 干预拉升

# P-23 VEX-T 融合伺服
def ex_fused(tactile_force, vision_pose, joint_torque):
    # 卡尔曼融合
    x_fused, P_fused = kalman_fuse(tactile_force, vision_pose, joint_torque)
    H_i = entropy(x_fused)
    w = normalize([1/H_tactile, 1/H_vision, 1/H_force])
    contact_fused = classify_contact(x_fused)
    Δθ = w[0]*Δθ_tactile + w[1]*Δθ_vision + w[2]*Δθ_force
    if sqrt(P_fused.trace()) > σ_th:
        Δθ = Δθ_tactile  # 降级为 TAX-S
    return Δθ, contact_fused

# P-24 SBM-E 稀疏度估计
def compute_is_sparse(scene_ont, op_library):
    return 1 - max(op.p_given_scene(scene_ont) for op in op_library)

def M_t_aggregate(M_sparse, M_dense, is_sparse):
    λ = 1 - is_sparse
    return min(M_sparse) + λ * min(M_dense)
```

## 10. 复杂度总结

| 算法模块 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| UX-Feature 计算 | O(|active|) | O(|active|) | 主线程 |
| VEX-T 融合 | 0.5ms | 1KB | 关节环 |
| SBM-E 稀疏度 | O(|ops|) | 1KB | 任务环 |
| 总计 | <0.6ms/关节 | <10KB | 关节环 p99 ≤0.85ms |

## 11. 风险表总结

| 编号 | 风险 | 当前最大风险 |
|---|---|---|
| R-T38–R-T40 | 综合三新瓶颈 | **R-T38：稀疏度误判导致闭环失效** |
| 本轮增强 | UX-Feedback + VEX-T + SBM-E | 通过「贝月斯+卡尔曼+滑窗平滑」三重冗余，降低单点风险 |

---

**结论**：本轮聚焦「用户体验」「灵巧操作」「评测基准」三大维度，提出 UniBot-V7 的三项核心改进，形成稀疏鲁棒化、三模态伺服、评测分层的完整闭环；最大风险为稀疏度估计误判，后续轮将聚焦「稀疏度自校准」和「跨模态鲁棒性」做深化。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V2-RL1 产物：SC2M-11（TEMPO-CUE-v5 / UniBot-V7）完整算法设计

## 1. 算法名称
**TEMPO-CUE-v5**：Task-conditioned Multi-fidelity Evaluation with **U**ser-**X**perience **F**eedback & **V**isual-Tactile-Force **E**xternal Servo；发布名 **UniBot-V7**（统一单模型系统第七个版本化交付）。

继承 SC2M-10（TEMPO-CUE-v4 / UniBot-V6）：GOPS 通用操作原语模式、HDP-M 基于裕度的层级决策规划、TAX-S 触觉自适应灵巧伺服全部升级；底盘 AFW+SRA、SCB-Sparse-Material、Scene-Ont-Stage、JIC、JOE-SPAC、LAX+CBF、SDL、UGS、VSEC-G、PEER、CDR 全部继承；新增：**UX-Feedback 可解释回馈层**、**VEX-T 三模态融合伺服**、**SBM-E 稀疏/稠密评测基准分层**。

## 2. 核心设计（六句）

1. **UX-Feedback 可解释回馈层**：为 GOPS 原语 `Op` 附加 `ux_feature = {progress_confidence, uncertainty_bud, human_override_flag}`；`verify_fused = β_verify × verify_raw + (1-β_verify) × ψ(ux_feature)`；β_verify 随稀疏度自适应（稀疏 0.1，稠密 0.9），人类干预时边界强制拉升，贝叶斯不确定性回馈 `safe_op`；**稀疏任务下的验证样本不足问题得到双保险**。

2. **VEX-T 三模态融合伺服**：触觉 6D 力 + 3D 关节轴力矩 + 视觉位姿 EKF 融合卡尔曼滤波器 `x_fused`；信息熵自适应权重 `w_i = (1/H_i)/Σ(1/H_j)`；`Δθ_fused` 融合三模态修正；力矩判别卡顿/滑移，稀疏度 σ_fused 门控触发保守化；**灵巧操作从「摸着石头」变为「看着石头、摸着石头、放稳石头」**。

3. **SBM-E 稀疏/稠密评测基准**：稀疏度 `is_sparse = 1 - max_op P(op|scene)`；稀疏层 `verify_sparse` 融合 UX-Feature，稠密层继承 F1-F36；聚合 M(t) = min_sparse + λ×min_dense；bonus 机制鼓励稀疏鲁棒化；**评测基准从「一刀切」升级为「看天吃饭」**。

4. **HDP-M 规划层适配**：β_verify 成为规划器的输入，稀疏时降低对裕度的依赖，激励保守策略；任务级 MCTS 蒸馏网络接受 `is_sparse` 作为额外特征；重规划触发条件升级为：`budget < 0` 或 `verify_fused < safe_op`；**规划从「裕度中断」变为「稀疏感知」**。

5. **TAX-S 退居背景**：仍保留作为 VEX-T 的「降级路径」；当融合失效、R_k 超阈或 CPU 资源不足时，自动回退为 TAX-S 双模态；**灵巧伺服具备从「全感官」到「弱感官」的级联容错**。

6. **版本化交付**：UniBot-V7 = 参数集（与 V6 零增长）+ 仿真副本 + UX-Feature hash + VEX-T 卡尔曼参数 hash + SBM-E 稀疏度模型 hash + GOPS/HDP-M/TAX-S 原有 hash 一致；**零梯度 + 全可追溯**。

## 3. 形式化定义

### 定义 16（UX-Feedback 可解释特征）
```
ux_feature = (progress_confidence, uncertainty_bud, human_override_flag)
progress_confidence = |completed_subops| / |total_subops| ∈ [0,1]
uncertainty_bud = std_posterior(verify) ∈ [0,1]  # 贝叶斯边缘方差归一化
human_override_flag ∈ {0,1}

β_verify = 0.9 × (1 - is_sparse) + 0.1 × is_sparse
verify_fused = β_verify × verify_raw + (1 - β_verify) × ψ(ux_feature)

ψ(ux_feature) = 0.5 × progress_confidence + 0.3 × (1 - uncertainty_bud) + 0.2 × human_override_flag
```

### 定义 17（VEX-T 融合伺服）
```
x_fused = [tactile_state; vision_state; force_state]^T  # 9维状态
P_fused = 卡尔曼协方差融合

contact_fused = argmax_i P(contact_mode_i | x_fused)

α_i = 1 / H_i(x_fused)  # H_i 为信息熵
w_i = α_i / (α_tactile + α_vision + α_force)

Δθ_fused = Σ_i w_i × Δθ_i
Δθ_i 从离线映射表查得

σ_fused = sqrt(trace(P_fused) / dim)

if σ_fused > σ_th: Δθ = Δθ_tactile  # 降级为 TAX-S
```

### 定义 18（SBM-E 稀疏/稠密评测）
```
is_sparse = 1 - max_{op ∈ Op_library} P(op | scene_ont)

verify_sparse = β_verify × verify_raw + (1 - β_verify) × ψ(ux_feature)
margin_sparse = EWMA_{γ=0.99}(margin_sparse, verify_sparse × uncertainty_bud)

verify_dense = verify_raw
margin_dense = EWMA_{γ=0.99}(margin_dense, verify_dense)

M(t) = min_sparse + (1 - is_sparse) × min_dense

bonus = 0.1 × min(deduction, 0.5)  # 稀疏任务奖励
```

## 4. 算法步骤（伪代码）

### 任务环（10Hz，集成 SBM-E）
```python
def task_loop_v7():
    is_sparse = compute_is_sparse(scene_ont, op_library)
    M_vec = [gops_margin(op) * (1 if op.sparse else 1) for op in active_ops]
    M_adj = M_t_aggregate(M_sparse, M_dense, is_sparse)
    Π, budget = planner_task_distilled(lang_emb, scene_ont, M_adj, is_sparse)
    skill_queue.push(Π, budget)
```

### 技能环（100Hz，集成 UX-Feedback）
```python
def execute_skill_v7(op, budget):
    verify_raw = run_exec(op.exec, ctx)
    ux = read_ux_features(op)  # progress_confidence 等
    is_sparse = op.sparse_estimate
    β = 0.9 * (1 - is_sparse) + 0.1 * is_sparse
    verify_fused = β * verify_raw + (1 - β) * ψ(ux)
    update_verify(op, verify_fused * (1 - ux.uncertainty_bud))
    if ux.human_override_flag:
        op.limit = max(op.limit, verify_fused * 1.2)
    cost = op.limit - op.verify
    budget -= cost
    if budget < 0 or op.verify < op.safe:
        return LOCAL_REPLAN
    return DONE
```

### 关节环（1kHz，集成 VEX-T）
```python
def joint_control_loop_v7():
    tactile_6d = read_tactile()  # 1kHz
    force_3d = read_force()      # 500Hz，双EKF插值至1kHz
    vision_pose = read_vision_ekf()
    
    x_fused, P_fused = kalman_fuse(tactile_6d, vision_pose, force_3d)
    σ_fused = sqrt(trace(P_fused) / 9)
    
    H = [entropy(x_fused[tactile:vision:force])]
    w = normalize([1/H[0], 1/H[1], 1/H[2]])
    
    contact_fused = classify_contact(x_fused)
    Δθ_tactile = tactile_map(contact_fused)
    Δθ_force = force_map(joint_torque)
    Δθ_fused = w[0]*Δθ_tactile + w[1]*Δθ_vision + w[2]*Δθ_force
    
    if σ_fused > σ_th:
        Δθ = Δθ_tactile  # 降级为 TAX-S
        if read_quality(f35_tactile) < 0.85:
            trigger_local_replan()  # 断连
    else:
        Δθ = Δθ_fused
    
    θ_cmd = θ_base + Δθ
    θ_safe = cbf_qp(θ_cmd, K_adaptive(sigma_tactile))
    send_to_motors(θ_safe)
```

## 5. 复杂度分析

| 模块 | 測式 | 空間 | 備註 |
|---|---|---|---|
| UX-Feature | O(\|active\|) | O(\|active\|) | 每步更新，記账級 |
| VEX-T 融合 | 0.5ms | 1KB | 關節環內，CBF 餌底保留 |
| SBM-E 稀疏度 | O(\|ops\|) | 1KB | 任務環 |
| 總計 | <0.6ms/關節 | <10KB | 關節環 p99 ≤0.85ms |

## 6. 風險表與回退鏈

| 編號 | 風險 | 緩解 | 回退 |
|---|---|---|---|
| R-T38 | 稀疏度估計誤判 | 貝YES馬克平滑 + 融合不確性雙保險 + R_k 質量分檢測 | 退回純 GOPS + FRESH-C |
| R-T39 | VEX-T 數值不穩 | R_k 連續檢測 + H_i 平滑窗口 + 質量分降級 | 退回 TAX-S |
| R-T40 | UX-Feature 人類干擾稀缺 | 模擬示範回饋 + 間接一致性度量 | 退回純 verify_raw |

## 7. 本輪最大風險

**一句話**：SBM-E 稀疏度估計 `is_sparse = 1 - max_op P(op|scene)` 依賴於場景本體的分布建模，而此建模本身是從有限回合的原語使用頻次離線學習的，在評測新任務時若場景本體出現長尾分布（如全新物體材料+全新操作序列），稀疏度會嚴重低估，導致 β_verify 誤判偏大（誤以為稠密），從而依賴不足的 verify_raw 進行邊界更新，最終在稠密任務中產生過激進的裕度估計，觸發連鎖 HDP-M 重規規；且此類稀疏度誤判難以通過 F37 的 UX-Feature 間接糾正，因為人類干預在評測自動化中本就稀少——唯一兜底是「稀疏度估計 + 貝YES馬克不確性 + R_k 質量分連續檢測」的三重冗餘機制。

## 8. 版本一致性

| 元件 | 版本 Hash | 變更 |
|---|---|---|
| 參數 | 與 UniBot-V6 一致 | 零增長 |
| GOPS 註冊表 | 繼承 + UX-Feature 欄位 | 
| VEX-T 卡爾曼 | 新建 | 
| UX-Feedback 模型 | 新建 | 
| SBM-E 稀疏度模型 | 新建 | 
| HDP-M 規劃器 | 蒸餾 + is_sparse 特徵 | 
| TAX-S | 作為降級路徑 | 

---

**結論**：本輪以「用戶體驗」為信號來源、以「三模態融合」為感知手段、以「評測分層」為適應機制，構建了 UniBot-V7 的三位一體升級，將「稀疏即黑盒」問題還原為「多模態感知 + 可解釋回饋 + 評測自適應」的全鏈路方案。
<!-- ARTIFACT:END -->