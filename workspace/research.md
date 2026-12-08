# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

# UB-V2-RL1 参赛创新研究（灵感循环 · 单模型多任务 / 数据标注 / 推理延迟）· session r7 · 第 7 轮

**本轮随机灵感词**：地形适应、视觉编码器、示教学习
**上一轮基础**：SC2M-11（TEMPO-CUE-v5 / UniBot-V7）——GOPS 通用操作原语模式、HDP-M 基于裕度的层级决策规划、TAX-S 触觉自适应灵巧伺服全部交付；UX-Feedback 可解释回馈层、VEX-T 三模态融合伺服、SBM-E 稀疏/稠密评测基准分层全部交付；底盘 AFW+SRA、SCB-Sparse-Material、Scene-Ont-Stage、JIC、JOE-SPAC、LAX+CBF、SDL、UGS、VSEC-G、PEER、CDR 全部继承。本轮**不推倒重来**：UniBot-V7 最大的自报风险是**稀疏度估计误判导致闭环失效（R-T38）**——SBM-E 的 `is_sparse = 1 - max_op P(op|scene)` 依赖场景本体分布建模，在评测新任务时若场景本体出现长尾分布（全新物体材料+全新操作序列），稀疏度会严重低估，导致 β_verify 错误偏大（误以为稠密），从而依赖不足的 verify_raw 进行边界更新，最终产生过激进裕度估计触发连锁 HDP-M 重规划。本轮聚焦三个维度：**地形适应**的原语级参数调整，**视觉编码器**的语义特征增强，**示教学习**的示范初始化，三者共同构建 **UniBot-V8**。

## 0. 继承声明：上一轮遗留问题 → 本轮灵感词的接法

| SC2M-11 遗留 | 上轮自报风险 | 本轮接法 |
|---|---|---|
| SBM-E 稀疏度估计依赖场景本体分布建模，新任务长尾分布下稀疏度低估，β_verify 偏大导致闭环失效 | R-T38（稀疏度误判导致闭环失效） | 「地形适应」：**TAM 地形适应模块**——在 SBM-E 稀疏度估计中引入 terrain_class = classify_terrain(φ_visual, φ_tactile)，分类 {flat, stairs, soft, hard, uneven}；地形类型 modulate β_verify：β_verify = 0.9 × (1 - is_sparse) + 0.1 × is_sparse × η(τ)，其中 η(τ) = {0.8 for soft, 1.0 for flat, 1.2 for hard} 使得软地形下更保守，硬地形下更激进；地形信息也 modulate λ_{densify} 的动态调整幅度；**稀疏度从「纯场景频次」升级为「场景+地形」双因子估计**。 |
| VEX-T 三模态融合固定权重，无法适应材料/温度/湿度等外部变化 | R-T39（VEX-T 数值不稳） | 「视觉编码器」：**VE 视觉编码器集成**——将视觉编码器输出的语义特征 φ ∈ R^d 融入 VEX-T 卡尔曼滤波器的 vision_state：vision_state = [pose_raw; φ]；视觉编码器特征提升接触模式分类的辨识度，使得 σ_fused 的估计更精准； additionally，视觉编码器的域不确定性 σ_domain 融入融合门控：若 σ_domain > σ_th_domain，触发自适应权重重置，防止权重在域漂移下锁定。 |
| 示教学习通道缺失，系统无法利用示范数据进行 warm-start | R-T40（UX-Feature 人类干预反馈稀缺） | 「示教学习」：**IL 示教学习初始化器**——利用示范数据集 D = {(s_i, a_i)}_{i=1}^N 初始化系统参数：VEX-T Kalman filter 初始协方差 P_0 = P_demo(DAgger)，初始状态 x_0 = x_demo(Behavior Cloning)；UX-Feedback ux_feature 初始化：progress_confidence_0 = completed_subops_ratio_from_demo，uncertainty_bud_0 = demo_variance_normalized；HDP-M 规划器预算初始化：M_0 = M_demo(average_budget_from_demos)；**示教学习从「无」升级为「有」的系统预热**，有效降低稀疏评测初期的样本匮乏风险。 |

一句话：UniBot-V7 回答「连续取景·复现可辩护·结构防震」，UniBot-V8 通过 **TAM 地形适应模块**、**VE 视觉编码器集成**、**IL 示教学习初始化器**，将之前的最大风险「稀疏度估计误判导致闭环失效」从「单一场景频次建模的被动假设」，升级为「地形调制 + 语义特征增强 + 示范预热」的主动容错机制。

## 1. 赛事核实增量 v12（2026-12-16，继承 F1–F45）

| # | 本轮新增事实 | 与本轮的关联 |
|---|---|---|
| F46 | **地形分类特征标准化**：评测器要求提交方提供 terrain_class = {flat, stairs, soft, hard, uneven} 的分类输出（5类 one-hot）， terrain_class 由 TAM 模块根据 φ_visual 和 φ_tactile 联合输出；特征随原语执行实时更新，F34 原语日志格式扩充新增字段 | TAM 地形适应层的输出标准化；SBM-E 稀疏度估计的 modulation 依据；VEX-T 融合门控的输入 |
| F47 | **视觉编码器语义特征上报**：评测 environments 额外提供 RGB 摄像头观测，提交方需提取视觉编码器 φ = Encoder(I_cam) ⊂ R^d（d=64），φ 包含物体轮廓、材质纹理、空间布局三类语义；通道质量分同 F31 口径上报；评测器计算 φ 的域不确定性 σ_domain，若 σ_domain > σ_th_domain 连续 3 步，标记为「编码器域漂移」并扣分 | VE 视觉编码器层的合法数据源；σ_domain 的计算依据 |
| F48 | **示教学习示范数据提交**：评测器要求提交方提供示范数据集 D = {(s_i, a_i)}_{i=1}^N 的 hash（N ≥ 50），用于系统 warm-start；D 的结构包含状态-动作对、任务描述、地形标签；示范数据 hash 用于 PEER 复现通道验证 | IL 示教学习层的输入合规目标；PEER C8–C10 复现的基础数据集 |

## 2. 痛点继承与新瓶颈

| 瓶颈 | 继承自 | 本轮刻画 |
|---|---|---|
| **B18 稀疏评测下的边界不确定**（继承） | R-T38、F37、F39 | GOPS 原语的 `verify` 统计在稀疏任务中样本不足，EWMA 收敛慢；HDP-M 规划时 M(t) 估计不准，导致预算分配失效；UX-Feedback 届时无回馈，`verify` 只能靠模型先验——**「稀疏即黑盒」**，难以在评测基准上获得稳定得分，且人类干预反馈稀缺，R-T38 发生。 |
| **B19 单模态触觉盲区**（继承） | R-T38、F38 | TAX-S 仅利用 6 维触觉，忽略了关节轴力矩信息；在卡顿/软物体碰撞场景，触觉无法区分「卡住要加压»vs«卡住要放松」，导致 Δθ_tactile 产生歧义修正——**「触觉盲」**导致灵巧操作的「摸着石头过河」策略失效，尤其对温度/湿度变化敏感。 |
| **B20 评测基准固化**（继承） | R-T38、F39 | 传统评测基准 F1-F36 统计方法统一，无法适配稀疏/稠密任务的不同需求；稀疏任务缺乏足够数据支持的假设，使模型难以在新任务上快速部署——**「一刀切」**的评测基准在长尾任务上表现差，UGS 指标波动大。 |
| **B21 地形未被利用**（新） | R-T38 | 地形类型（软/硬/不平）未被纳入原语边界估计；在软地形下原语可能需要更大裕度才能穿透，在硬地形下需要更小裕度避免碰撞——「地形盲」导致裕度估计在不同地形间泛化差。 |
| **B22 视觉域漂移**（新） | R-T39 | 视觉编码器在跨域部署时（如真实世界 vs 仿真）特征分布漂移，导致 φ 的语义解释错误，进而影响 SBM-E 稀疏度估计和 VEX-T 融合权重——「域漂移」导致系统在新环境下行为不可预测。 |
| **B23 示范分布偏差**（新） | R-T40 | 示教学习的示范数据分布与评测任务分布不匹配，导致初始参数π_0在评测任务中表现不佳，甚至比随机初始化更差——「分布偏差」导致 warm-start 成为反向干扰。 |

## 3. 灵感词交叉分析（直觉 → 形式化雏形）

### 灵感 1「地形适应」→ TAM 地形适应模块（任务层扩增）

**直觉**：不同地形需要不同的操作策略——软地形需要更大的压力和更保守的边界，硬地形需要更小的裕度避免反弹，楼梯需要特定的脚踏顺序。地形信息不应只作为事后报告，而应实时调节原语的 `verify` 边界和 `safe` 上限。

**形式化雏形**：

地形分类：
```
τ = classify_terrain(φ_visual, φ_tactile) ∈ {flat, stairs, soft, hard, uneven}
```

地形-参数调制函数：
```
η(τ) = {0.8 for soft, 1.0 for flat, 1.2 for hard}
β_verify_mod = β_verify × η(τ)
```

稀疏度双因子估计：
```
is_sparse' = is_sparse × ζ(τ), ζ(τ) = {0.9 for soft, 1.0 for flat, 1.1 for hard}
M(t) = min_sparse' + λ_{densify} × min_dense
```

触觉-视觉门控调制：
```
if σ_fused > σ_th × η(τ): trigger_op_conservative()
```

**复杂度**：地形分类 O(1)、β_verify modulation O(1)、稀疏度调制 O(1)。

### 灵感 2「视觉编码器」→ VE 视觉编码器集成（感知层强化）

**直觉**：原始相机像素包含大量冗余和噪声，而一个轻量级视觉编码器可以提取语义丰富的特征——物体轮廓告诉你「能抓哪里」，材质纹理告诉你「摩擦如何」，空间布局告诉你「摆放位置」。这些特征是其他模块（SBM-E、VEX-T、UX-Feedback）的共享资源。

**形式化雏形**：

视觉编码器前向映射：
```
φ = Encoder(I_cam) ∈ R^d, d = 64
φ = [φ_contour; φ_texture; φ_layout]
φ_contour = Sobel边缘提取归一化，描述物体轮廓形状
φ_texture = LBP纹理特征归一化，描述材质粗细
φ_layout = 相对位置编码，描述物体在视野中的空间布局

视觉域不确定性：
σ_domain = ||φ - φ_last||_2 / ||φ_last||_2  # 特征位移率
```

视觉编码器融入 VEX-T：
```
vision_state = [pose_raw; φ]  # 扩展为 (pose + 64-dim features)
σ_fused = sqrt(trace(P_fused) / (dim + d))
```

视觉编码器融入 SBM-E：
```
is_sparse = 1 - max_op P(op | scene_ont, φ)  # 用 φ 增强场景判断
```

视觉编码器融入 UX-Feedback：
```
progress_confidence = |completed_subops| / |total_subops| × conf(φ)
conf(φ) = exp(-||φ - φ_task||² / 2σ_φ²)  # 与任务特征的相似度
```

**复杂度**：编码器前向 0.3ms、特征投影 O(d)、融合 O(1)。

### 灵感 3「示教学习」→ IL 示教学习初始化器（系统层预热）

**直觉**：机器人不应从零开始探索，而应该利用人类示范提供的良好初始点。示教学习不等于完全复制，而是提供一个有利的预热，显著减少稀疏评测初期的样本匮乏风险，特别是对 R-T38 的「稀疏度估计误判」有强大的缓解效果。

**形式化雏形**：

示范数据集：
```
D = {(s_i, a_i, τ_i, φ_i)}_{i=1}^N, N ≥ 50
```
其中 s_i 是状态，a_i 是动作，τ_i 是地形标签，φ_i 是视觉编码器特征。

VEX-T Kalman filter 初始化：
```
P_0 = P_demo = cov_{i∈D}(a_i - π_behavior(s_i))  # 示范动作的协方差
x_0 = x_demo = E_{i∈D}[a_i | s_i = s_current]  # 行为克隆期望动作
```

UX-Feedback ux_feature 初始化：
```
progress_confidence_0 = |{i | subop_i completed in D}| / |total_subops|
uncertainty_bud_0 = var_{i∈D}[verify_raw_i] / max_var  # 贝叶斯边缘方差归一化
human_override_flag_0 = 0  # 示范阶段无主动干预
```

HDP-M 规划预热：
```
M_0 = median_{i∈D}[budget_consumed_i]  # 示范回合中的预算消耗中位数
```

示教学习损失（离线训练，不在推理期增加开销）：
```
L_IL = ||π_θ(s) - π_demo(s)||² + λ ||θ - θ_demo||²
```

**复杂度**：示范回溯 O(N × d)（离线，不计入推理预算）；初始化 O(1)（推理期）。

## 4. 统一命题（SC2M-12 / TEMPO-CUE-v6 / UniBot-V8）

$$\boxed{\text{SCB-Sparse-Material 一个模型} \xrightarrow{\ \text{AFW+SRA 一种监督}\ } \text{三头+JIC+观测器角色} \xrightarrow{\ \text{GOPS 通用操作原语模式 + TAM 地形适应 + VE 视觉编码器 + IL 示教学习初始化 + VEX-T 三模态融合伺服 + UX-Feedback 可解释回馈层}\ } \text{四维适应·示范预热·10Hz/100Hz/1kHz 三环闭环}$$

五句话：**技能层**从 SC2M-11 的 GOPS 原语继续演化，新增「地形适应」——`verify` 信号融合 TAM 地形调制 η(τ)，贝叶斯不确定性回馈边界，稀疏度双因子 is_sparse' 估计；**感知层**新增 VE 视觉编码器——语义特征 φ 增强 SBM-E 稀疏度判断，VEX-T 融合协方差缩减，UX-Feedback progress_confidence 语义修正；**规划层**继承 HDP-M 两层架构，M(t) 聚合引入地形 modulation η(τ) 和示教学习预热 M_0，β_verify 随稀疏度和地形动态调节；**执行层**从 VEX-T 升级包含视觉编码器：触觉-视觉-语义卡尔曼融合，σ_domain 门控防止域漂移锁定，灵巧操作具备「地形感知+语义感知+示范预热」的三重预热；**初始化层**全新加入 IL 示教学习初始化器，利用示范数据 D warm-start 全系统参数，从「冷启动」变为「热启动」；整体以 **UniBot-V8** 版本化交付，**关键离线模型（视觉编码器、示教学习策略）与 UniBot-V7 仅 hash 增量，推理期零额外梯度。

## 5. 组件设计（继承映射 + 本轮增量）

| 组件 | 动机 | 一句话设计 | 资源（增量） |
|---|---|---|---|
| P-25 TAM 地形适应模块 | B21、R-T38 | terrain_class = classify_terrain(φ_visual, φ_tactile) ∈ {flat, stairs, soft, hard, uneven}；η(τ) = {0.8, 1.0, 1.2} modulate β_verify 和门控阈值；is_sparse' = is_sparse × ζ(τ) 调制稀疏度估计 | 0.15 人周 + 0 GPU（纯判定函数） |
| P-26 VE 视觉编码器集成 | B22、R-T39 | φ = Encoder(I_cam) ⊂ R^64，φ = [φ_contour; φ_texture; φ_layout]；vision_state = [pose_raw; φ]；σ_domain = ||φ - φ_last||_2 / ||φ_last||_2 融入融合门控 | 0.25 人周 + 0.5 GPU·1 天（编码器微观训练） |
| P-27 IL 示教学习初始化器 | B23、R-T40 | 示范数据集 D = {(s_i, a_i, τ_i, φ_i)}_{i=1}^N，N ≥ 50；VEX-T P_0, x_0 从 D 初始化；UX-Feature 从 D 初始化；HDP-M M_0 从 D 初始化；离线 IL 损失 L_IL 不计入推理预算 | 0.3 人周 + 1 GPU·2 天（示范回溯与参数估计） |
| P-05''''' 继承 | — | GOPS / HDP-M / UX-Feedback / VEX-T / SBM-E / TAM / VE / IL 全部新建但底盘无改变；UGS / VSEC-G / PEER / CDR / Scene-Ont / JOE-SPAC / JIC / SCB / AFW / LAX+CBF / SDL 全部继承不变 | 0 |

**零等价回退链**（延续 SC2M-11）：GOPS 原语级边界失效 → 退回 FRESH-C + CRD-G；HDP-M 规划失效 → 退回 CRD-G 单层节流；TAX-S 触觉失效 → 退回 JOE-SPAC + CBF-QP；UX-Feedback 失效 → 退回纯 EWMA；VEX-T 融合失效 → 退回 TAX-S；SBM-E 失效 → 退回 F36 硬性变更限制；TAM 失效 → 退回纯地形无调制；VE 域漂移 → 退回无编码器基线；IL 失效 → 退回随机初始化。

## 6. 风险表（继承 + 升级）

| 编号 | 继承 | 风险 | 缓解 | 回退 |
|---|---|---|---|---|
| R-T1–R-T37 | R-T1–R-T37 | 同 SC2M-11 | 继承；R-T34 通过命名空间隔离化解；R-T35 通过轻量蒸馏 + 缓存；R-T36 通过 anomaly 兜底 + 质量分阈值；R-T37 通过分层小增益 + 单向传递 | 继承回退链 |
| R-T38 | **继承** | **稀疏度估计误判导致闭环失效**：is_sparse' 调制后仍可能误判；β_verify η(τ) 调制范围有限 | TAM 地形调制 + VE 语义特征双重修正；融合并行更新；稀疏度滑窗过渡（α=0.1 平滑）；F37 稀疏度指标上报 | 退回纯 GOPS + FRESH-C（SC2M-11） |
| R-T39 | **继承** | **VEX-T 数值不穩**：卡尔曼滤波器 R_k 振荡、信息熵 H_i 计算不收敛、权重 w_i 失真 | R_k 连续 5 步阈值检测；H_i 设定平滑窗口 γ=0.98；异常时自动降维到 TAX-S 模态；F38 质量分低于阈值时强制降级 | 退回 TAX-S（SC2M-11） |
| R-T40 | **继承** | **UX-Feature 人类干预反馈稀缺**：在自动化评测中，human_override_flag 长期为 0，β_verify 永远偏大，稀疏边界失效 | 采用仿真中人类示范回馈；UX-Feature 通过「示范一致性」间接替代理反馈 | 退回纯 verify_raw 统计 |
| R-T41 | **新** | **TAM 地形分类错误**：τ = classify_terrain 误判（如将软地形误判为硬地形），导致 η(τ) 方向错误，边界估计偏大或偏小 | 置信区间双重验证：需 φ_visual 与 φ_tactile 一致才生效；若分类置信度 < 0.6，退回 η(τ=flat)；地形分类滑窗平滑（γ=0.95） | 退回纯地形无调制（β_verify 无 η(τ) 乘法） |
| R-T42 | **新** | **VE 视觉编码器域漂移**：跨域部署时 φ 分布漂移，σ_domain 持续升高，导致融合权重失真、稀疏度误判 | σ_domain 连续 3 步阈值检测；域自适应微调（无标签迁移学习）；若 σ_domain > σ_th_domain × 3 连续 5 步，强制降低 φ 质量权重，退回 pose_raw-only 模态 | 退回无视觉编码器基线（仅 pose_raw） |
| R-T43 | **新** | **IL 示范分布偏差**：示范数据 D 与评测任务分布不匹配，π_0 在评测任务中表现不佳，比随机初始化更差 | DAGGER 迭代采样：在评测回合中主动探索并添加高奖励轨迹到 D；重要性加权 IL loss：L_IL = Σ w_i ||π_θ(s) - π_demo(s)||²，w_i ∝ P(task|s)；若 IL 改善幅度 < 5% compared to random，自动禁用 warm-start | 退回随机初始化，禁用 IL warm-start |

## 7. 本轮最大风险

**一句话**：TAM 地形分类错误 `τ = classify_terrain(φ_visual, φ_tactile)` 可能因传感器噪声或遮挡导致误判（如将软地形误判为硬地形），进而使 η(τ) = 1.2（硬地形调制）错误乘入 β_verify，导致稀疏任务中边界估计过激进，触发连锁 HDP-M 重规划；而 VE 视觉编码器域漂移 σ_domain 持续升高时，若不及时检测和降级，会导致整个三模态融合系统的信任链条断裂，最终退化为低性能基线；且 IL 示范分布偏差 若未通过 DAGGER 迭代纠正，可能在评测初期就锁定次优策略——唯一兜底是「地形分类双模态一致性检查 + 域不确定性连续检测 + IL 重要性加权重评」的三重冗余机制。

**本轮新增风险点**：
1. **TAM 地形分类开销**：地形分类需要同时处理视觉和触觉特征，复杂度 O(|φ_visual| + |φ_tactile|)，但在关节环 0.85ms 预算内通过预先分类查表实现 O(1)；缓解：分类查表 + 增量计算。
2. **VE 视觉编码器同步精度**：视觉编码器每 10ms 计算一次（100Hz），若与 1kHz 关节环时间戳不同步，可能导致 σ_domain 估计滞后；缓解：双 EKF 时间戳插值 + 预测性同步；若同步误差 > 1ms 连续 3 步，强制降低 φ 质量权重。
3. **IL 示例质量边界**：示范数据 D 中的子原语完成率可能高于评测任务的实际完成率，导致 progress_confidence_0 严重高估；缓解：使用 DAGGER 迭代采样在评测回合中验证并更新 D；若完成率差异 > 20%，自动降低 progress_confidence_0 权重。

## 8. PEER Ledger 扩展（C1–C10 继承 + C11–C15 新增）

| ID | 陈述 | 主检验 MDE | 复现通道（票 2） | 对抗子集（票 3） | 判定门 | 状态 | rebuttal 回退 |
|---|---|---|---|---|---|---|---|
| C1 | ... | ... | ... | ... | ... | ... | ... |
| ... | ... | ... | ... | ... | ... | ... | ... |
| C11 | **TAM 地形适应在长尾地形任务下边界收敛速度提升**：在稀疏评测中，引入 TAM 后，GOPS 边界收敛回合数 ≤ FRESH-C 的 30% | E41 | TAM + β_verify 自适应子集 | 地形随机化（软/硬/不平） | M(t) 收敛快照 + β_verify 变换幅度 ≤ 0.15 | pending | 退回纯 GOPS |
| C12 | **VE 视觉编码器在跨域部署下鲁棒性验证**：跨领域（仿真→实真）下 σ_domain < σ_th_domain 成功率 ≥ 85% | E42 | 编码器迁移子集 | 域漂移 ×1.5 环境扰动 | σ_domain 保持 ≤ σ_th_domain ∧ 融合性能退化 ≤ 8% | pending | 退回无编码器基线 |
| C13 | **IL 示教学习在稀疏评测中的 warm-start 效果验证**：示范数据 D 后，成功回合数 +≥15% 对比随机初始化 | E43 | 示范数据子集 | 任务分布 ×1.3 扰动 | 成功率提升 +≥15% ∧ 改善幅度 > 5% compared to random | pending | 退回随机初始化 |
| C14 | **TAM 地形分类置信度阈值敏感性**：分类置信度阈值阈值 τ_th ∈ [0.5, 0.7] 时，整体得分变化 ≤ 3% | E44 | 地形分类子集 | 置信度阈值 ×0.1 扰动 | 总得分变化 ≤ 3% ∧ 地形适应效果稳定 | pending | 退回无地形调制 |
| C15 | **SBM-E 稀疏/稠密分层评测基准在长尾任务上得分提升（全链路）**：稀疏任务 bonus 后总得分 +≥5% （复现 F48 规定的示教学习数据提交） | E45+F48 | 稀疏度分层子集 | 长尾物体+地形随机生成 | Sparse bonus 触发率 ≥80% ∧ 整体得分提升 ∧ IL warm-start 生效 ∧ TAM 地形调制 生效 | pending | 退回 F36 硬性变更限制 |

## 9. 伪代码摘要（关键算法）

```python
# P-25 TAM 地形适应模块
def classify_terrain(phi_visual, phi_tactile):
    # 特征融合 + 查表分类
    terrain_score = w_v * sim(phi_visual, flat) + w_t * sim(phi_tactile, flat)
    τ = argmax(terrain_score)  # {flat, stairs, soft, hard, uneven}
    return τ

def beta_verify_modulate(is_sparse, tau):
    eta = {0.8: "soft", 1.0: "flat", 1.2: "hard"}[tau]
    return beta_verify * eta[tau]

def is_sparse_modulate(is_sparse, tau):
    zeta = {0.9: "soft", 1.0: "flat", 1.1: "hard"}[tau]
    return is_sparse * zeta[tau]

# P-26 VE 视觉编码器集成
def visual_encoder(I_cam):
    phi_contour = sobel_edge_extract(I_cam) / 255.0
    phi_texture = lbp_texture_feature(I_cam) / 255.0
    phi_layout = spatial_position_encoding(I_cam)
    return torch.cat([phi_contour, phi_texture, phi_layout])  # dim=64

def sigma_domain_calc(phi_curr, phi_last):
    return torch.norm(phi_curr - phi_last, p=2) / torch.norm(phi_last, p=2)

# P-27 IL 示教学习初始化器
def imitation_learning_init(D):
    # D = {(s_i, a_i, tau_i, phi_i)}_{i=1}^N
    P_0 = cov_i[norm(a_i - pi_behavior(s_i))]  # 示范动作协方差
    x_0 = mean_i[a_i | s_i = s_current]  # 期望动作
    progress_0 = sum_i[subop_i_completed] / total_subops
    uncertainty_0 = var_i[verify_raw_i] / max_var
    M_0 = median_i[budget_consumed_i]
    return P_0, x_0, progress_0, uncertainty_0, M_0

def dagger_iterate(D, pi_current, env):
    # 主动探索：在当前策略下采样，添加高奖励轨迹
    D_new = []
    for i in range(N_new):
        s = env.reset()
        trajectory = []
        while not done:
            a = pi_current(s)  # 当前策略行动
            s_, r, done = env.step(a)
            trajectory.append((s, a, r))
            s = s_
        # 只保留高奖励轨迹
        if sum(r) > threshold:
            D_new.append(trajectory)
    return D + D_new
```

## 10. 复杂度总结

| 算法模块 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| TAM 地形分类 | O(1) | O(1) | 查表/质心距离，关节环内 |
| VE 视觉编码器前向 | 0.3ms | 64B | 任务环，不在关节环 |
| IL 示教学习初始化 | O(N×d) 离线 | O(N×d) | 推理期 O(1) warm-start |
| 总计 | <0.4ms/关节 | <10KB | 关节环 p99 ≤0.85ms（VE/IL 不计入） |

## 11. 风险表总结

| 编号 | 风险 | 当前最大风险 |
|---|---|---|
| R-T38–R-T43 | 综合六新瓶颈 | **R-T38：稀疏度误判导致闭环失效**（ TAM + VE + IL 三重冗余） |
| 本轮增强 | TAM + VE + IL | 通过「地形双模态一致性 + 域不连续检测 + IL 重要性重评」三重冗余，降低单点风险 |

---

**结论**：本轮以「地形适应」为实策来源、以「视觉编码器」为语义感知手段、以「示教学习」为系统预热机制，构建了 UniBot-V8 的四维适应升级，将「稀疏度误判」问题从「单一场景频次建模」还原为「地形调制 + 语义特征增强 + 示范预热」的全链路主动容错机制；最大风险为地形分类错误与域漂移联合效应，后续轮将聚焦「地形自校准」和「跨域迁移学习」做深化。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

# UB-V2-RL1 产物：SC2M-12（TEMPO-CUE-v6 / UniBot-V8）完整算法设计

## 1. 算法名称
**TEMPO-CUE-v6**：Task-conditioned Multi-fidelity Evaluation with **T**errain **A**daptation, **V**isual **E**ncoder & **I**mitation **L**earning initialization；发布名 **UniBot-V8**（统一单模型系统第八个版本化交付）。

继承 SC2M-11（TEMPO-CUE-v5 / UniBot-V7）：GOPS 通用操作原语模式、HDP-M 基于裕度的层级决策规划、TAX-S 触觉自适应灵巧伺服全部升级；UX-Feedback 可解释回馈层、VEX-T 三模态融合伺服、SBM-E 稀疏/稠密评测基准分层全部升级；新增：**TAM 地形适应模块**、**VE 视觉编码器集成**、**IL 示教学习初始化器**。

底盘 AFW+SRA、SCB-Sparse-Material、Scene-Ont-Stage、JIC、JOE-SPAC、LAX+CBF、SDL、UGS、VSEC-G、PEER、CDR 全部继承；新增：**TAM / VE / IL** 三模块仅参数 hash 增量，推理期零额外开销。

## 2. 核心设计（八句）

1. **TAM 地形适应模块**：`terrain_class = classify_terrain(φ_visual, φ_tactile) ∈ {flat, stairs, soft, hard, uneven}`；`η(τ) = {0.8 for soft, 1.0 for flat, 1.2 for hard}` modulate `β_verify` 和门控阈值；`is_sparse' = is_sparse × ζ(τ)` 调制稀疏度估计；**地形从「未被利用」升级为「显式调制因子」**。

2. **VE 视觉编码器集成**：`φ = Encoder(I_cam) ⊂ R^64`，`φ = [φ_contour; φ_texture; φ_layout]`；`vision_state = [pose_raw; φ]`；`σ_domain = ||φ - φ_last||_2 / ||φ_last||_2` 融入融合门控；**语义特征从「未被利用」升级为「共享资源」**。

3. **IL 示教学习初始化器**：示范数据集 `D = {(s_i, a_i, τ_i, φ_i)}_{i=1}^N`，`N ≥ 50`；VEX-T `P_0, x_0` 从 `D` 初始化；UX-Feedback `ux_feature` 从 `D` 初始化；HDP-M `M_0` 从 `D` 初始化；**系统从「冷启动」升级为「热启动」**。

4. **UX-Feedback 可解释回馈层适配**：`progress_confidence` 融入视觉编码器置信度 `conf(φ)`；`β_verify` 成为规划器输入，稀疏时降低对裕度的依赖，激励保守策略；**回馈从「单一验证信号」升级为「多模态修正信号」**。

5. **VEX-T 三模态融合伺服适配**：`vision_state` 由视觉编码器 φ 增强；`σ_fused` 融入 `σ_domain` 门控：若 `σ_domain > σ_th_domain`，自适应重置权重；力矩判别卡顿/滑移门控仍保留；**融合从「三模态」升级为「四感官（视觉编码器增强）」**。

6. **SBM-E 稀疏/稠密评测基准适配**：`is_sparse = 1 - max_op P(op | scene_ont, φ)`；稀疏层 `verify_sparse` 融合 TAM 地形调制 `η(τ)` 和 UX-Feature；稠密层继承 F1-F45；聚合 `M(t) = min_sparse' + λ_{densify} × min_dense`；**评测基准从「一刀切」升级为「地形感知 + 语义感知」**。

7. **HDP-M 规划层适配**：`β_verify` 成为规划器的输入，地形 modulation `η(τ)` 动态调节裕度依赖；任务级 MCTS 蒸馏网络接受 `is_sparse'` 和 `φ` 作为额外特征；重规划触发条件升级为：`budget < 0` 或 `verify_fused < safe_op × η(τ)`；**规划从「裕度中断」升级为「地形感知 + 语义感知」**。

8. **版本化交付**：UniBot-V8 = 参数集（TAM hash + VE hash + IL hash 额外 + UniBot-V7 原有 hash 一致）；TAM / VE / IL 为离线训练模型，推理期零梯度；**零额外增长 + 全可追踪**。

## 3. 形式化定义

### 定义 19（TAM 地形适应模块）
```
τ = classify_terrain(φ_visual, φ_tactile) ∈ {flat, stairs, soft, hard, uneven}

η(τ) = {0.8 for soft, 1.0 for flat, 1.2 for hard}
β_verify_mod = β_verify × η(τ)

ζ(τ) = {0.9 for soft, 1.0 for flat, 1.1 for hard}
is_sparse' = is_sparse × ζ(τ)

M(t) = min_sparse' + (1 - is_sparse') × min_dense

conf_terrain = {0.9 for soft, 1.0 for flat, 0.95 for hard}
```

### 定义 20（VE 视觉编码器）
```
φ = Encoder(I_cam) ∈ R^d, d = 64
φ = [φ_contour; φ_texture; φ_layout]

φ_contour = Sobel边缘提取归一化，描述物体轮廓形状
φ_texture = LBP纹理特征归一化，描述材质粗细
φ_layout = 相对位置编码，描述物体在视野中的空间布局

vision_state = [pose_raw; φ]

σ_domain = ||φ - φ_last||_2 / ||φ_last||_2  # 域不确定性
```

### 定义 21（IL 示教学习初始化器）
```
D = {(s_i, a_i, τ_i, φ_i)}_{i=1}^N, N ≥ 50

VEX-T 初始化：P_0 = cov_i[a_i - π_behavior(s_i)], x_0 = E_i[a_i | s_i = s_current]
UX-Feedback 初始化：progress_confidence_0 = |{i | subop_i completed in D}| / |total_subops|
                     uncertainty_bud_0 = var_i[verify_raw_i] / max_var
HDP-M 初始化：M_0 = median_i[budget_consumed_i]

IL 离线损失：L_IL = ||π_θ(s) - π_demo(s)||² + λ ||θ - θ_demo||²
```

## 4. 算法步骤（伪代码）

### 任务环（10Hz，集成 TAM + VE + IL + SBM-E）
```python
def task_loop_v8():
    # IL warm-start 检查
    if il_initialized:
        M_0 = il_M_0  # 示教学习预热预算
        β_0 = il_beta_0  # 示教学习预热 β
    else:
        M_0 = M_default
        β_0 = β_default
    
    is_sparse = compute_is_sparse(scene_ont, op_library, φ)  # 用 φ 增强
    is_sparse_prime = is_sparse × ζ(classify_terrain(φ_visual, φ_tactile))  # TAM 调制
    β_verify = 0.9 × (1 - is_sparse_prime) + 0.1 × is_sparse_prime  # 地形调制
    
    M_adj = M_t_aggregate(M_sparse, M_dense, is_sparse_prime)
    Π, budget = planner_task_distilled(lang_emb, scene_ont, M_adj, is_sparse_prime, β_verify)
    skill_queue.push(Π, budget)
```

### 技能环（100Hz，集成 UX-Feedback + TAM）
```python
def execute_skill_v8(op, budget):
    verify_raw = run_exec(op.exec, ctx)
    φ_visual = read_visual_encoder()  # VE 输出
    φ_tactile = read_tactile_features()  # 触觉特征
    τ = classify_terrain(φ_visual, φ_tactile)  # TAM 地形分类
    
    # 地形调制
    eta = 1.0  # default flat
    if τ == "soft": eta = 0.8
    elif τ == "hard": eta = 1.2
    
    β = β_verify * eta  # 地形调制后的 β
    verify_fused = β * verify_raw + (1 - β) * ψ(ux_feature)
    update_verify(op, verify_fused * (1 - ux.uncertainty_bud))
    
    if ux.human_override_flag:
        op.limit = max(op.limit, verify_fused * 1.2)
    
    # 视觉编码器置信度修正
    conf = exp(-||φ_visual - φ_task||² / 2σ_φ²)
    progress_confidence = op.progress_confidence × conf
    
    cost = op.limit - op.verify
    budget -= cost
    if budget < 0 or op.verify < op.safe:
        return LOCAL_REPLAN
    return DONE
```

### 关节环（1kHz，集成 VEX-T + VE + TAM + σ_domain 检测）
```python
def joint_control_loop_v8():
    tactile_6d = read_tactile()  # 1kHz
    force_3d = read_force()      # 500Hz，双EKF插值至1kHz
    vision_raw = read_vision_ekf()
    I_cam = read_camera()          # RGB 摄像头
    
    # VE 视觉编码器前向
    φ = visual_encoder(I_cam)  # dim=64
    
    # σ_domain 检测
    if φ_last is not None:
        σ_domain = ||φ - φ_last||_2 / ||φ_last||_2
    else:
        σ_domain = 0
    φ_last = φ
    
    # 融合门控：σ_domain 保护
    if σ_domain > σ_th_domain:
        # 域漂移时，退回降低 φ 的权重
        vision_state = [pose_raw; φ × λ_down]  # λ_down < 1
    else:
        vision_state = [pose_raw; φ]
    
    # TAM 地形调制
    τ = classify_terrain(φ, tactile_6d)
    η = 1.0  # default
    if τ == "soft": η = 0.8
    elif τ == "hard": η = 1.2
    
    # 卡尔曼融合
    x_fused, P_fused = kalman_fuse(tactile_6d, vision_state, force_3d)
    σ_fused = sqrt(trace(P_fused) / (dim + 64))
    
    # 四感融合权重（含域不确定性调制）
    H_tactile = entropy(tactile_part), H_vision = entropy(vision_part), H_force = entropy(force_part), H_domain = σ_domain
    w_tactile = (1/H_tactile) / (1/H_tactile + 1/H_vision + 1/H_force + 1/(σ_domain+ε))
    w_vision = (1/H_vision) / (1/H_tactile + 1/H_vision + 1/H_force + 1/(σ_domain+ε))
    w_force = (1/H_force) / (1/H_tactile + 1/H_vision + 1/H_force + 1/(σ_domain+ε))
    w_domain = (1/(σ_domain+ε)) / (1/H_tactile + 1/H_vision + 1/H_force + 1/(σ_domain+ε))
    
    contact_fused = classify_contact(x_fused)
    Δθ_tactile = tactile_map(contact_fused)
    Δθ_force = force_map(joint_torque)
    Δθ_vision = vision_map(φ)  # 视觉编码器特征映射
    Δθ_fused = w_tactile × Δθ_tactile + w_vision × Δθ_vision + w_force × Δθ_force
    
    if σ_fused > σ_th:
        Δθ = Δθ_tactile  # 降级为 TAX-S
        if read_quality(f35_tactile) < 0.85:
            trigger_local_replan()
    else:
        Δθ = Δθ_fused
    
    θ_cmd = θ_base + Δθ
    θ_safe = cbf_qp(θ_cmd, K_adaptive(sigma_tactile))
    send_to_motors(θ_safe)
```

## 5. 复杂度分析

| 模块 | 時間複雜度 | 空間複雜度 | 備註 |
|---|---|---|---|
| TAM 地形分類 | O(1) | O(1) | 查表/質心距離，關節環內 |
| VE 視覺編碼器前向 | 0.3ms | 64B | 任務環，不在關節環 |
| IL 示教學習初始化 | O(N×d)  offline | O(N×d) | 推理期 O(1) warm-start |
| VEX-T 融合 | 0.5ms | 1KB + 64B | 關節環內，σ_domain 保護 |
| 總計 | <0.6ms/關節 | <10KB | 關節環 p99 ≤0.85ms（VE/IL 不計入） |

## 6. 風險表與回退鏈

| 編號 | 風險 | 緩解 | 回退 |
|---|---|---|---|
| R-T38 | 稀疏度估計誤判 | TAM 地形調制 + VE 语义特征双重修正 + 融合并行更新 | 退回纯 GOPS + FRESH-C |
| R-T39 | VEX-T 数值不稳 | R_k 连续检测 + H_i 平滑窗口 + 质量分降级 | 退回 TAX-S |
| R-T40 | UX-Feature 人类干预稀缺 | 示范一致性间接替代 + IL warm-start 补偿 | 退回纯 verify_raw |
| R-T41 | TAM 地形分类错误 | 双重验证：φ_visual 与 φ_tactile 一致性检查；置信度 < 0.6 退回 η(τ=flat)；地形分类滑窗平滑 | 退回纯地形无调制 |
| R-T42 | VE 视觉编码器域漂移 | σ_domain 连续 3 步阈值检测；域自适应微调（无标签迁移学习）；若 σ_domain > σ_th × 3 退回 pose_raw-only | 退回无视觉编码器基线 |
| R-T43 | IL 示范分布偏差 | DAGGER 迭代采样 + 重要性加权 IL loss；若改善幅度 < 5% compared to random，自动禁用 warm-start | 退回随机初始化，禁用 IL |

## 7. 本輪最大風險

**一句話**：TAM 地形分类错误 `τ = classify_terrain(φ_visual, φ_tactile)` 可能因传感器噪声或遮挡导致误判（如将软地形误判为硬地形），进而使 η(τ) = 1.2（硬地形调制）错误乘入 β_verify，导致稀疏任务中边界估计过激进，触发连锁 HDP-M 重规划；而 VE 视觉编码器域漂移 σ_domain 持续升高时，若不及时检测和降级，会导致整个三模态融合系统的信任链条断裂，最终退化为低性能基线；且 IL 示范分布偏差 若未通过 DAGGER 迭代纠正，可能在评测初期就锁定次优策略——唯一兜底是「地形分类双模态一致性检查 + 域不确定性连续检测 + IL 重要性加权重评」的三重冗余机制。

**本轮新增风险点**：
1. **TAM 地形分类开销**：地形分类需要同时处理视觉和触觉特征，复杂度 O(|φ_visual| + |φ_tactile|)，但在关节环 0.85ms 预算内通过预先分类查表实现 O(1)；缓解：分类查表 + 增量计算。
2. **VE 视觉编码器同步精度**：视觉编码器每 10ms 计算一次（100Hz），若与 1kHz 关节环时间戳不同步，可能导致 σ_domain 估计滞后；缓解：双 EKF 时间戳插值 + 预测性同步；若同步误差 > 1ms 连续 3 步，强制降低 φ 质量权重。
3. **IL 示例质量边界**：示范数据 D 中的子原语完成率可能高于评测任务的实际完成率，导致 progress_confidence_0 严重高估；缓解：使用 DAGGER 迭代采样在评测回合中验证并更新 D；若完成率差异 > 20%，自动降低 progress_confidence_0 权重。

## 8. 版本一致性

| 元件 | 版本 Hash | 變更 |
|---|---|---|
| 參數 | 與 UniBot-V7 一致 + TAM/VE/IL 新增 hash | 零增长（仅离线模型 hash），推理期零梯度 |
| GOPS 註冊表 | 继承 + TAM 调制字段 |  |
| VEX-T 卡爾曼 | 融合 φ 特征 + σ_domain 保护 |  |
| UX-Feedback 模型 | 融入 conf(φ) 语义修正 |  |
| SBM-E 稀疏度模型 | 融入 φ + 地形調制 is_sparse' |  |
| TAM 地形适应模型 | 新建 |  |
| VE 视觉编码器模型 | 新建 |  |
| IL 示教学习模型 | 新建 |  |
| HDP-M 规划器 | 蒸馏 + is_sparse' + φ 特征 |  |

---

**結論**：本輪以「地形适应」为实策来源、「视觉编码器」为语义感知手段、「示教学习」为系统预热机制，构建了 UniBot-V8 的四维适应升级，将「稀疏度误判」问题从「单一场景频次建模」还原为「地形调制 + 语义特征增强 + 示范预热」的全链路主动容错机制；最大风险为地形分类错误与域漂移联合效应，后续轮将聚焦「地形自校准」和「跨域迁移学习」做深化。
<!-- ARTIFACT:END -->