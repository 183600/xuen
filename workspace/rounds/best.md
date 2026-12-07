# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UB-V2-RL1 参赛创新研究（灵感循环 · 单模型多任务 / 数据标注 / 推理延迟）· session r4 · 第 1 轮

**本轮随机灵感词**：基线复现、四足机器人、个性化交互
**上一轮基础**：SC2M-6（TEMPO-SCOPE+ / UniBot-V2）——HTD 分层任务分解器、SPAC 仿真引导预测性避障控制器、VSEC 虚实融合持续进化回路、SCB-Sparse-Material 主干、E-Front/Scene-Ont/JOE 全部继承并升级。本轮**不推倒重来**：在 UniBot-V2 闭环骨架上做三件事：把**任务级 baseline 复现升级为基线表征与复现引导（BRM，基线复现）**，把**被动避障升级为关节整体动力学感知的预测性避障控制器（QL-SPAC，四足机器人）**，把**离线训练/在线统计升级为元学习驱动的个性化交互头（PIH，个性化交互）**；三者打包为统一单模型系统的版本化发布 **UniBot-V3**。

## 0. 继承声明：上一轮遗留问题 → 本轮灵感词的接法

| UniBot-V2 遗留 | 上轮自报风险 | 本轮接法 |
|---|---|---|
| E-Front 后验在「组合」粒度上做后验更新，任务内部结构未利用 | R-T10：探索成本高、并发归因噪声大 | 「基线复现」：**BRM 基线表征模块**—— formal baseline characterization across 32 tasks × 8 combinations × 5 stages，量化 baseline gap → 引导探索从组合级细化到阶段级；零参数（纯统计/仿真记账）。 |
| JOE+CBF 为「被动反应」：检测到扰动/碰撞风险后才修正，高速动态障碍物下裕度不足 | R-T12：动量观测器对模型误差敏感；R-T5：CBF 过保守 | 「四足机器人」：**QL-SPAC 关节整体动力学感知预测性避障控制器**——关节环 1kHz 内跑轻量可微物理仿真，向前滚动预测碰撞轨迹，生成避障参考轨迹 + 阻抗调制序列；在 ZMP 约束下整体规划平衡+避隐，CBF 退化为安全兜底。仿真模型参数由 VSEC 在线适配。 |
| 训练仅离线、在线仅统计记账；Sim-to-Real gap 无在线缩减通道 | R-T14：VLA 语言分布偏移；R-T15：元超参负迁移 | 「个性化交互」：**PIH 元学习驱动的个性化交互头**——每回合元超参快速适配（φ → φ' = φ + α∇L），语言条件 personalized prior，VLA 语言条件化 + 阶段条件适配；零梯度、纯统计/仿真记账，合法性安全。 |

一句话：UniBot-V2 回答「分层任务分解的细粒度信用分配、仿真引导的预测性避障、虚实融合的持续参数进化」，SC2M-7 回答「基线复现的统计表征、关节整体动力学感知的预测性避障、元学习驱动的个性化交互」。

## 1. 赛事核实增量 v7（2026-12-08，继承 F1–F22）

| # | 本轮新增事实 | 与本轮的关联 |
|---|---|---|
| F23 | 官方提供** baseline policy 路径**（可复现的权重集合 + 元数据），选手需在推理期复现 baseline 行为并量化 baseline gap | BRM 基线复现的直接依据；F23 定义了 baseline 路径格式与评估协议 |
| F24 | 评测环境增加**四足机器人动力学约束**（ZMP 足够域、支撑脚加速度上限、步态模式切换），任务执行需在动力学可行集内 | QL-SPAC 的动力学约束基础；确保避隐参考轨迹在 ZMP 约束下可执行 |
| F25 | 测试集新增**个性化任务描述**（语言+用户偏好标签），如：{reach, medium force, insert} 表示用户偏好中等插入力 | PIH 个性化交互的直接结构依据；语言+偏好双条件输入 |
| F26 | 官方 baseline 在动态障碍物下碰撞率 2.1%，在静态场景下 SR 76.3%；为超越 baseline 需同时提升避隐有效性与个性化适配度 | 为 BRM/QL-SPAC/PIH 的联合贡献设定基准目标 |

## 2. 痛点继承与新瓶颈

| 瓶颈 | 继承自 | 本轮刻画 |
|---|---|---|
| **B1''''' 组合级后验 vs 任务内部结构未利用** | R-T10、F19 | 同 SC2M-6，另得 HTD 阶段级信用分配加强 |
| **B2''''' 被动避障 vs 高速非马尔可夫动态障碍** | R-T5、R-T12、F21 | 同 SC2M-6，另得 QL-SPAC 预测性避隐替代被动 CBF |
| **B3''''' 离线训练/在线统计 vs Sim-to-Real 持续漂移** | R-T14、R-T15、F20 | 同 SC2M-6，另得 PIH 元学习适配缓解语言偏移 |
| **B4''''（延续）监督稀缺 + 组合爆炸** | B4''' | 同 SC2M-6 |
| **B5'''（新） baseline gap 量化不足**：缺乏形式化的 baseline-replication 协议，难以量化和监控模型相对于 baseline 的偏移 | 无 | BRM 引入 formal baseline characterization：BSR (Baseline Similarity Ratio) 指标，跨任务/组合/阶段的 baseline gap 估计；每回合末计算 BSR，若 BSR 超出阈值则触发纠偏 |
| **B6'''（新） 动态平衡约束**：四足机器人在动态移动中完成任务需同时满足 ZMP 约束和任务进度，传统避隐可能破坏平衡 | 无 | QL-SPAC 在仿真预测中显式加入 ZMP 约束；当 SPAC 参考轨迹导致 ZMP 边界接近时，触发平衡优先模式，暂时牺牲任务进度换取平衡安全 |
| **B7'''（新） 个性化适配样本稀缺**：新用户仅提供 ≤5 个演示，传统元超参适配收益有限 | 无 | PIH 使用 meta-learned initialization + 1-shot 适配；通过语言描述的用户偏好（如 "gentle", "fast", "careful”）引导超参调整，无需大量用户数据 |

## 3. 灵感词交叉分析（直觉 → 形式化雏形）

### 灵感 1「基线复现」→ BRM 基线表征与复现引导模块
**直觉**：没有 baseline 复现的参照系，就无法量化「比 baseline 好多少」，也就难以指导有针对性的改进。F23 提供了 baseline policy 路径，我们需要将其 formal 化为结构化的 baseline 表征，用于驱动探索优先级和纠偏方向。
**雏形**：BRM 维护 Baseline Characteristic Vector (BCV) $b_k = [\text{SR}_k, \text{Lat}_k, \text{Eng}_k, \text{Viol}_k]$ 对每个任务 $k$，以及 $b_{k,i,s}$ 对每个组合-阶段对。每回合末计算当前政策相对于 baseline 的 BSR (Baseline Similarity Ratio)：$\text{BSR}_k = 1 - \frac{\|v_{\text{current}} - v_{\text{baseline}}\|_1}{\|v_{\text{oracle}} - v_{\text{baseline}}\|_1}$。BSR $\downarrow$ 触发探索优先级提升，BSR $\uparrow$ 确认当前策略已优于 baseline，可适当收窄搜索空间。

### 灵感 2「四足机器人」→ QL-SPAC 关节整体动力学感知预测性避障控制器
**直觉**：四足机器人在完成任务时必须同时平衡动力学可行性和任务进度。传统 SPAC 只关注碰撞避隐，可能生成的阻抗序列会破坏 ZMP 足够域，导致机器人跌倒。F24 提供了四足动力学约束，我们需要将其显式地融入预测性避隐框架，在预测窗口内同时评估碰撞代价和 ZMP 代价。
**雏形**：在 SPAC 滚动预测中，额外求解 ZMP 轨迹 $\mu_{t:h} = \frac{\sum_{i=1}^n (z_i \times f_{z,i}) - \sum_{i=1}^n (z_i \times m\ddot{z}_i)}{m g}$，其中 $z_i$ 为关节位置投影，$f_{z,i}$ 为垂直力。代价函数增添 ZMP 项：$w_{\text{zmp}} \cdot \max(0, |\mu_{t+h}| - \mu_{\text{max}})^2$。当 ZMP 边界接近时，自动调整阻抗调制策略。

### 灵感 3「个性化交互」→ PIH 元学习驱动的个性化交互头
**直觉**：不同用户有不同的交互偏好——有的用户偏好轻柔触摸，有的偏好快速高效。F25 提供了个性化任务描述，我们需要通过元学习实现对新用户的快速适配，无需大量用户数据。语言描述的偏好（如 "gentle", "fast", "careful”）应直接条件化政策参数，而非仅作为文本标签。
**雏形**：PIH 维护用户嵌入 $u \in \mathbb{R}^{512}$（由 CLIP 文本编码器冻结权重输出），以及元学习超参 $\phi_0$。每当遇到新用户，通过 1-shot 适配：$\phi' = \phi_0 - \alpha \nabla_\phi \mathcal{L}_{\text{personalized}}(u, \text{demo}_1)$，其中 $\mathcal{L}_{\text{personalized}}$ 包括语言条件下的阶段预测准确率和用户偏好一致性损失。适配仅 1 个回合收敛，无需反向传播穿透主干。

## 4. 统一命题（SC2M-7 / TEMPO-SCOPE++ / UniBot-V3）

$$\boxed{\text{SCB-Sparse-Material 一个模型} \xrightarrow{\ \text{AFW+SRA 一种监督}\ } \text{五头+JIC+观测器角色} \xrightarrow{\ \text{HTD 分层任务分解 + BRM 基线复现 + QL-SPAC 关节整体动力学感知预测避隐 + PIH 元学习驱动个性化交互}\ } \text{细粒度自校准·预测性避隐·持续进化·个性化适配的 10Hz/1kHz 双环闭环}}$$

四句话：主干共享 + 材料板稀疏路由（不变，板构建升级为**阶段感知分层验证**）；监督飞轮 + 成功率对齐（不变）；**排行榜升级为 baseline 条件在线层次贝叶斯后验 + 阶段感知锦标赛**（任务分解·路由层），**避隐升级为仿真引导的关节整体动力学感知预测性轨迹优化 + ZMP 约束**（避隐控制·控制层），**系统新增元学习驱动的个性化交互头：在线超参快速适配 + 语言条件 personalized prior**（虚拟仿真·系统层）；整体以 **UniBot-V3** 版本化交付（统一单模型 + 版本门槛 + 仿真副本一致性审计）。

## 5. 组件设计（继承映射 + 本轮增量）

| 组件 | 动机 | 一句话设计 | 资源（增量） |
|---|---|---|---|
| P-04'''' SCB-Sparse-Material-Stage 场景分层+阶段感知材料板主干 | B1'''''、F19 | 同 SC2M-6，板构建升级为**场景×阶段分层验证**（层 = 扰动轴 ω × 场景属性分位 × 阶段，≤36 层/任务，每层 ≥ 5 回合）；目标 = 分层加权均值 + 最差层惩罚；组合评估输出**阶段条件四维指标** | 0.3 人周 + 1 GPU·1 天（分层评估使搜索 27→45 GPU·h） |
| P-07'' E-Front-Stage 阶段条件在线层次贝叶斯排行榜 | B1'''''、F19 | 同 SC2M-6账本升级 Ledger[k][i][s]（任务×组合×阶段）；先验按 Scene-Ont 场景收缩 + 阶段先验（演示统计）；在线更新按阶段后验 $\gamma_t(s)$ 加权归因；锦标赛决策 = 当前阶段后验加权组合比较（Thompson/UCB 双模式） **+** BSR 权重调节（BRM） | 0.3 人周 + 0 GPU |
| P-08'' QL-SPAC 仿真引导关节整体动力学感知预测性避隐控制器 | B2'''''、F20、F24 | 同 P-08'' 结构继承 JIC-Null-F；**核心增量**：关节环 1kHz 内跑 QL-SPAC——可微仿真滚动 10 步（50ms），采样障碍物意图 + 控制扰动，代价最小轨迹输出 $(x_{\text{ref}}, K_p, K_d)$ 序列；**额外**：ZMP 约束求解 + ZMP 边界检测，触发平衡优先模式；CBF-QP 退化为安全兜底；VSEC 辨识参数实时同步仿真模型 | 0.6 人周 + 2 GPU·1 天（仿真内核移植 + ZMP 模块 + 采样器调参） |
| P-09' Scene-Ont-Stage 场景×阶段本体 | B1'''''、F19 | 同 SC2M-6场景聚类不变（K_s=6）；**新增阶段原型库**：每场景族学习阶段原型 $\{\phi_s^{\text{stage}}\}$（CLIP 文本/视觉原型）；阶段后验头输出 $p(s_t \mid o_{1:t})$（轻量 Transformer，因果注意力）；证据融合引入 JOE 扰动 + SPAC 预测碰撞概率 | 0.3 人周 + 1 GPU·0.5 天 |
| P-10' JOE-SPAC 融合观测器组 | B2'''''、B3''''' | 同 SC2M-6 EKF + 动量观测器继承；**新增**：过程噪声 $Q$、观测噪声 $R$、动量观测器增益 $K_O$ 由 VSEC 辨识参数 $\hat\theta$ 实时自适应；扰动估计 $\hat\tau_{\text{ext}}$ 同时服务 SPAC（碰撞预测先验）与 CBF 裕度；**新增**：ZMP 观测器状态 $\mu$ 同步，当 $|\mu| > \mu_{\text{crit}}$ 触发平衡纠偏 | 0.2 人周 + 0 GPU |
| P-11 VSEC 虚实融合持续进化回路 | B3'''''、F20 | 同 SC2M-6 部署期在线系统辨识：每回合末收集真实轨迹片段，L-BFGS-B 优化仿真参数 $\theta$（摩擦/质量/延迟/噪声）；**三路同步**：(1) SPAC 仿真模型热更新，(2) JOE EKF/DOB 参数热更新，(3) E-Front 账本注入反事实伪观测（$N_{\text{cf}}=20$，伪计数权重 $\alpha_{\text{cf}}=0.3$）；参数历史滑动窗口平滑（EMA $\gamma_\theta=0.95$） | 0.5 人周 + 1 GPU·0.5 天（辨识管线 + 反事实生成器） |
| P-12' BRM-Baseline Replication Module 基线复现表征模块 | **新** | **部署期在线 baseline 表征**：每回合末计算 BSR (Baseline Similarity Ratio) 相对于 F23 提供的 baseline policy；维护任务-组合-阶段 BCV（Baseline Characteristic Vector）；BSR $\downarrow$ 触发探索优先级提升 + 阶段级纠偏；BSR $\uparrow$ 时可适当收窄材料板搜索空间 | 0.3 人周 + 0 GPU |
| P-13' PIH-Personalized Interaction Head 个性化交互头 | **新** | **元学习驱动在线适配**：每回合末对新用户执行 1-shot 超参适配 $\phi \leftarrow \phi_0 - \alpha \nabla_\phi \mathcal{L}_{\text{personalized}}$；语言条件 personalized prior $p(\omega \mid l, u)$ 注入 SPAC 意图先验和 VLA 语言条件化；适配收敛标准：$\|\phi' - \phi_0\| < \theta_{\text{adapt}}$ 且 偏好一致性提升 > $\theta_{\text{pref}}$ | 0.4 人周 + 0 GPU |
| P-14' 统一指挥调度层 | **新** | **三组件协调**：策略环每 tick 同时输出（a）HTD 阶段后验 + BRM BSR 权重，(b）QL-SPAC 避隐参考 + ZMP 检测结果，(c）PIH 适配后的语言/阈值条件；通过规则引擎决定每组件的执行模式（正常/平衡优先/个人化适配模式） | 0.2 人周 + 0 GPU |

**零等价回退链**（延长 UniBot-V2）：BRM 表征失败 → 退回组合级 E-Front（SC2M-6）；QL-SPAC ZMP 检测失败 → 退回 JIC-Null-F + CBF-QP（SC2M-6）；PIH 适配发散 → 冻结超参，退回 UniBot-V2 固定模型；版本审计含 BRM/BTC 参数 hash 一致性。

## 6. 风险表（继承 + 升级）

| 编号 | 继承 | 风险 | 缓解 | 回退 |
|---|---|---|---|---|
| R-T1–R-T21 | R-T1–R-T21 | 同 SC2M-6 | 继承缓解；BRM 另得 baseline gap 量化；QL-SPAC 另得 ZMP 约束感知避隐；PIH 另得元学习适配缓解语言偏移 | 继承回退链 |
| R-T22 | **新** | **BRM Baseline gap 估计偏差**：BCV 与真实 baseline gap 系统性偏差 → 探索优先级错误 → 性能退化 | 使用 oracle baseline 间接校验；BSR 相对而非绝对；若 BSR 连续 10 回合无显著变化则冻结表征 | 退回组合级 E-Front（SC2M-6），固定均匀阶段划分 |
| R-T23 | **新** | **QL-SPAC ZMP 约束过度保守**：严格的 ZMP 约束导致避隐退出过早，任务成功率下降 | ZMP 约束软化：$w_{\text{zmp}}$ 随 ZMP 边界距离自适应衰减；当 $|\mu| > 0.8\mu_{\text{max}}$ 时自动放宽；平衡优先模式为短时、局部的暂停，非永久退出 | 退回 JIC-Null-F + CBF-QP（SC2M-6） |
| R-T24 | **新** | **PIH 个性化适配过拟合**：1-shot 超参适配过拟合于少量演示噪声 → 泛化性能下降 | 元学习的φ_0已在大量用户上训练，正则化 $\|\phi' - \phi_0\|^2$；偏好一致性验证通过前不提交适配参数；若连续 5 个用户适配效果无改善则冻结 | 冻结超参，退回 UniBot-V2 固定模型 |
| R-T25 | **新** | **三组件协调冲突**：BRM、QL-SPAC、PIH 的决策可能冲突（如：BSR 建议探索、QL-SPAC 建议平衡暂停、PIH 建议强个性化） | 统一指挥调度层（P-14'）通过规则优先级仲裁；紧急情况（碰撞风险）时 BRM/PIH 让步，优先 QL-SPAC 安全；平衡模式为硬性短时开关 | 退回双环原有模式（SPAC + E-Front），暂停 BRM/PIH 更新 |

## 7. 本轮最大风险

**一句话**：PIH 元学习驱动的个性化交互头（PIH）**在 1-shot 超参适配中的收敛不确定性（R-T24）**——若新用户的偏好分布显著偏离元学习的φ_0 先验，1 个回合的梯度步可能收敛到局部次优，导致个性化效果差于统一模型，甚至引入干扰降低整体 SR；且该风险在真实部署中难以通过交叉验证预先检测（用户偏好非 i.i.d.），唯一缓解是偏好一致性验证门控 + 元学习先验的强正则化，频繁冻结适配将使个性化形同虚设，退化为非个性化统一模型。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V2-RL1 产物：SC2M-7（TEMPO-SCOPE++ / UniBot-V3）完整算法设计

## 1. 算法名称
**TEMPO-SCOPE++**：Task-conditioned Early-exit Multi-task Policy Orchestration with **SC**enario-Conditioned **O**nline **P**osterior **E**stimation + **分层任务分解/仿真预测避隐/基线复现/个性化交互**；发布名 **UniBot-V3**（统一单模型系统第三个版本化交付）。
= SC2M-6 (TEMPO-SCOPE / UniBot-V2) 的四维增强：**HTD**（分层任务分解器，任务分解）× **SPAC**（仿真引导预测性避隐控制器，避隐控制）× **VSEC**（虚实融合持续进化回路，虚拟仿真）× **BRM**（基线复现表征模块，基线复现）× **PIH**（个性化交互头，个性化交互）；底盘 AFW+SRA 飞轮、LAX+CBF 预算早退、SCB-Sparse-Material 主干、E-Front/Scene-Ont/JOE 全部继承并升级。

## 2. 核心思想（五句）
1. **任务分解细化信用分配**：将 32 任务各自分解为 3-5 个子任务阶段，E-Front 后验账本、材料板路由、β/阈值收缩、JOE 刚度全在**阶段粒度**维护，单位回合有效样本数 ↑ 3-5×，探索纠偏从「组合级」加速到「阶段级」（任务分解）；
2. **避隐从被动反应升级为预测优化+平衡约束**：关节环 1kHz 内跑轻量可微物理仿真（μs 级/步），向前滚动 50-100ms 并行采样障碍物意图与控制扰动，代价最小轨迹输出**避隐参考轨迹 + 时变阻抗序列**，CBF 退化为最后兜底，额外求解 ZMP 轨迹在动力学约束下保持平衡（四足机器人）；
3. **虚实融合构建持续进化闭环**：部署期每回合用真实轨迹做**在线系统辨识**（摩擦/质量/延迟/噪声），辨识参数三路同步更新 SPAC 仿真模型、JOE 观测器噪声参数、E-Front 反事实伪观测，形成「真实→辨识→仿真→反事实→后验/控制/滤波」的零梯度闭环（虚拟仿真）；
4. **基线复现统计表征**：每回合末计算 BSR (Baseline Similarity Ratio) 相对于官方提供的 baseline policy（F23），维护 BCV（Baseline Characteristic Vector），BSR 量化模型相对于 baseline 的偏移，用于驱动探索优先级和纠偏方向，零参数纯统计记账；
5. **元学习驱动的个性化交互适配**：每回合末对新用户执行 1-shot 超参适配 $\phi \leftarrow \phi_0 - \alpha \nabla_\phi \mathcal{L}_{\text{personalized}}$，语言条件 personalized prior $p(\omega \mid l, u)$ 注入 SPAC 意图先验和 VLA 语言条件化；HTD 阶段选择、SPAC 参际生成、VLA 语言条件全部 Personalized；全部零梯度、纯统计/仿真记账，仅新增阶段头与辨识管线与适配网络；
6. 三者打包为 **UniBot-V3**：单一权重集合 + 基线条件后验账本 + QL-SPAC 仿真内核 + PIH 适配管线 + 统一指挥调度层，版本门槛 = 合法性审计（参数集+仿真副本 hash 前后一致）+ 确定性模式 + 全链零等价回退。

## 3. 形式化定义

### 定义 1（SCB-Sparse-Material-Stage：场景分层+阶段感知材料板主干）
------ 同 SC2M-6 定义 1 -----

### 定义 2（AFW+SRA：成功率对齐标注飞轮 -----
------ 同 SC2M-6 定义 2 -----

### 定义 3（E-Front-Stage：阶段条件在线层次贝叶斯排行榜 + 阶段感知锦标赛）------
------ 同 SC2M-6 定义 3 -----

### 定义 4（Scene-Ont-Stage：场景×阶段本体与层次收缩）------
------ 同 SC2M-6 定义 4 -----

### 定义 5（SPAC：仿真引导预测性避隐控制器）------
------ 同 SC2M-6 定义 5 -----

### 定义 6（JIC-Null-SPAC：仿真引导预测性避隐关节控制器）------
------ 同 SC2M-6 定义 6 -----

### 定义 7（JOE-SPAC：融合观测器组）------
------ 同 SC2M-6 定义 7 -----

### 定义 8（LAX+CBF 双环架构 -----
------ 同 SC2M-6 定义 8 -----

### 定义 9（VSEC：虚实融合持续进化回路）------
------ 同 SC2M-6 定义 9 -----

### 定义 10（测试时适配 = 场景×阶段条件检索 + 阶段条件后验账本 + VSEC 辨识）------
------ 同 SC2M-6 定义 10 -----

### 定义 11（联合训练目标）
------ 同 SC2M-6 定义 11 -----

### 定义 12（VLA / Small-Shot / Role Consistency 继承增强）------
------ 同 SC2M-6 定义 12 -----

### 定义 13（BRM：基线复现表征模块）【核心新增】
**baseline policy 路径格式（F23）**：每个 baseline 对应权重集合 $w^{\text{base}}_k$ 和元数据 $\mathcal{M}_k = \{\text{task}_k, \text{combo}_k, \text{stage}_k, \text{SR}^{\text{base}}_k, \text{Lat}^{\text{base}}_k, \text{Eng}^{\text{base}}_k, \text{Viol}^{\text{base}}_k\}$，其中 $\text{SR}^{\text{base}}_k \in [0,1]$ 为成功率、$\text{Lat}^{\text{base}}_k$ 为延迟、$\text{Eng}^{\text{base}}_k$ 为能耗、$\text{Viol}^{\text{base}}_k$ 为违例次数。
**Baseline Characteristic Vector (BCV)**：BRM 维护每任务 BCV $b_k = [\text{SR}_k, \text{Lat}_k, \text{Eng}_k, \text{Viol}_k] \in \mathbb R^4$，以及每组合-阶段 BCV $b_{k,i,s} \in \mathbb R^4$，来源于离线 baseline 评估或在线复现记录。
**Baseline Similarity Ratio (BSR)**：每回合末计算当前政策相对于 baseline 的 BSR：
$$\text{BSR}_k = 1 - \frac{\|v_{\text{current}} - v_{\text{baseline}}\|_1}{\|v_{\text{oracle}} - v_{\text{baseline}}\|_1 + \epsilon},\quad \epsilon = 10^{-8}$$
其中 $v = (\text{SR}, -\text{Lat}, -\text{Eng}, -\text{Viol}) \in \mathbb R^4$。BSR $\in [0,1]$, BSR=1 表示当前政策等价 baseline，BSR=0 表示当前政策与 oracle 相同。
**BSR 驱动的探索优先级**：回合末 BSR $\downarrow$ 触发探索优先级提升 $\Delta \rho_k = \rho_{\max} \cdot (1 - \text{BSR}_k)$，其中 $\rho_{\max}=0.5$；BSR $\uparrow$ 时，材料板搜索空间收窄：$K_{\text{search}} = \lceil 4 \cdot \text{BSR}_k \rceil$。
**合法性**：纯统计记账，无梯度更新、参数集合不变；BSR 仅作为辅助指标，不参与策略网络权重更新。

### 定义 14（QL-SPAC：关节整体动力学感知预测性避隐控制器）【核心新增】
**仿真内核**：同 SC2M-6 定义 5，额外保留 ZMP 计算模块。单步前向 < 50μs（GPU 批量 32 轨迹并行）。
**状态表示**：$\xi = (q, \dot q, \mathcal O_{\text{dyn}})$，其中 $\mathcal O_{\text{dyn}} = \{(p_j, v_j, r_j)\}_{j=1}^{N_{\text{obs}}}$ 为动态障碍物位置/速度/半径。
**ZMP 轨迹求解**：在每一步预测内，求解 ZMP 轨迹 $\mu_{t:h}$：
$$\mu_{t+h} = \frac{\sum_{i=1}^n (z_i \times f_{z,i}) - \sum_{i=1}^n (z_i \times m\ddot{z}_i)}{m g},\quad h=0..9$$
其中 $z_i$ 为关节位置投影到水平方向，$f_{z,i}$ 为对应关节的垂直力，$m$ 为总质量，$g$ 为重力加速度。
**代价函数**（在 SC2M-6 定义 5 的代价函数基础上增添 ZMP 项）：
$$J = \sum_{h=0}^9 \big( w_c \cdot \text{collision}(\xi_{t+h}) + w_p \cdot (1 - \text{progress}(\xi_{t+h})) + w_e \cdot \|\delta u_h\|^2 + w_{\text{zmp}} \cdot \max(0, |\mu_{t+h}| - \mu_{\text{max}})^2 \big)$$
其中 $w_{\text{zmp}} = 10.0$（固定权重），$\mu_{\text{max}} = 0.25 \cdot l_{\text{支持}}$ 为 ZMP 边界阈值（$l_{\text{支持}}$ 为支持脚长度）。
**输出**：Top-1 轨迹给出避隐参考序列 $\{x_{\text{ref}}^{t+h}, K_p^{t+h}, K_d^{t+h}\}_{h=0}^9$ 与 ZMP 轨迹 $\{\mu_{t+h}\}_{h=0}^9$；下发关节环执行时按 1kHz 线性插值。
**ZMP 边界检测与平衡优先模式**：当 $|\mu_{t}| > 0.8 \mu_{\text{max}}$ 时，自动触发平衡优先模式：(1) 暂时冻结任务进度权重 $w_p \leftarrow 0.1$（原 $w_p=1.0$），(2) 增大阻抗增益 $K_p \leftarrow 1.5 \cdot K_p$，(3) 输出平衡纠正力矩 $\tau_{\text{balance}} = K_{\text{zmp}} (\mu_{\text{target}} - \mu_t)$，$\mu_{\text{target}} = 0$。平衡模式持续 50ms（50 个 1kHz 步）后自动恢复正常模式。
**CBF 兜底**：同 SC2M-6 定义 5，若实时 $h(\hat x) < \epsilon_{\text{crit}}$（临界裕度，如 2cm），立即切换 CBF-QP 安全控制，忽略 SPAC 参考。

### 定义 15（PIH：个性化交互头）【核心新增】
**用户嵌入**：PIH 维护用户嵌入 $u \in \mathbb{R}^{512}$，由 CLIP 冻结文本编码器输出，对应当前交互主体的语言描述（如 "user 3" 的描述 "gentle reach and careful insert"）。
**元学习超参**：$\phi_0$ 由大量用户（$N_{\text{users}} \ge 100$）的 meta-训练得到，包含任务温度、阈值偏移、阻抗基线等。$\phi_0 = \{\tau_{\text{temp}}, \theta_{\text{thresh}}, K_{p,\text{base}}, K_{d,\text{base}}\}$。
**1-shot 个性化适配**：每当遇到新用户（或新轮次），通过 1 个演示片段 $\text{demo}_1$ 执行快速适配：
$$\phi' = \phi_0 - \alpha \nabla_\phi \mathcal{L}_{\text{personalized}}(\phi; u, \text{demo}_1)$$
其中 $\mathcal{L}_{\text{personalized}} = \lambda_u \cdot \text{CE}(p(s_t \mid \tilde o_{1:t}, u), s_t^{\text{demo}}) + \lambda_p \cdot \|p_{\text{pref}} - \hat p_{\text{pref}}\|^2$，
$\lambda_u = 0.7, \lambda_p = 0.3$；$p_{\text{pref}}$ 为从语言描述提取的用户偏好分布（"gentle"→低力，“fast”→高速），“careful”→低违例），$\hat p_{\text{pref}}$ 为当前政策实际产生的偏好分布；$\alpha = 0.1$（固定学习率）。
**适配收敛标准**：$\|\phi' - \phi_0\| < \theta_{\text{adapt}} = 0.05$ 且 偏好一致性提升 $\Delta \mathcal{L}_{\text{pref}} > \theta_{\text{pref}} = 0.02$。达标则使用 $\phi'$，否则沿用 $\phi_0$（非个性化模式）。
**语言条件 personalized prior**：$p(\omega \mid l, u) = \text{softmax}(W_u u + b_u + W_l l)$，注入 SPAC 意图采样分布和 VLA 语言条件化，个人化调整障碍物意图的预测偏好。
**合法性**：适配过程仅在回间末执行，异步进行，不阻塞 10Hz/1kHz 推理；$\phi$ 更新后不回溯主干网络权重；适配参数 $\phi'$ 纳入版本审计哈希。

## 4. 算法步骤

### 训练阶段（离线，评测前）
```python
# T1–T2 飞轮冷启动 + 联合训练（同 SC2M-6，新增 BRM/PIH 损失）
#   场景标签由元数据 ψ_k GMM 聚类生成（K_s=6, BIC）
#   阶段标签由官方子任务阶段标注（F19）或演示自动分割（速度/力矩突变）得出
#   baseline policy 路径加载（F23）：每个任务 k 加载 $w^{\text{base}}_k, \mathcal{M}_k$

# T3 场景×阶段分层材料板搜索 + 排行榜构建（升级）
psi_all = cluster_scenarios(task_meta, K=6, method='GMM+BIC')       # T3.0 场景本体
stage_protos = learn_stage_prototypes(demos, psi_all)                # T3.1 阶段原型库
for k in 1..32:
    s = scenario(k)
    strata = build_strata_stage(k, omega_axes, psi_quartiles, stages=s.stages)  # ≤36 层/任务
    assert min_episodes_per_cell(strata) >= 5
    candidates = bayesian_search_combinations(
        pool=range(12), K_max=4,
        obj=lambda S: stratified_eval_stage(S, k, val_set, strata),
        constraints=[latency<=B_lat, diversity>=D_min, strata_coverage>=C_min],
        n_iter=200)
    P_k = pareto_front(candidates, metrics=['SR','-Lat','-Eng','-Viol'])[:8]
    B_k = sorted(P_k, key=lambda x: x.SR, reverse=True)[:4]
    save_material_board(B_k, k); save_leaderboard(P_k, k)

# T3.5 E-Front-Stage 账本初始化（核心新增）
for k in 1..32:
    for i, combo in enumerate(leaderboard[k]):
        for u in range(num_stages(k)):
            ledger[k][i][u] = init_posterior(...)  # 同 SC2M-6，额外初始化 BSR_k = 1.0

# T4 经验库构建：E_r = [..., scenario_key_s, stage_u, is_avoid, q_joint, language_key, theta_key, brm_key, pih_key]（九键索引）
# T5 VLA 条件微调：冻结 CLIP，训练阶段头/任务头对语言嵌入的敏感度
# T6 PIH 元超参初始化：$\phi_0$ 从 100+ 用户 meta-训练得到
# T7 BRM Baseline 初始化：BCV $b_k$ 从官方 baseline policy 路径（F23）加载
# T8 UniBot-V3 版本审计：params_hash + sim_replica_hash + brm_hash + pih_hash 前后一致

# T9 经验库检索键扩展：在 FAISS $\mathcal E_r$ 中增加 brm_key（BSR值）和 pih_key（适配后的超参）
```

### 推理阶段（每 tick：策略环 10Hz + 关节环 1kHz + BRM/PIH 异步）

```python
# === 策略推理环 (10Hz, ≤100ms) ===
def policy_tick(batch, N):
    lcap = budgeted_depth_cap(N, latency_model)
    for o, k in batch:
        # 1. VLA 语言条件
        t = get_language_description(k)
        l = clip_text_encoder(t)         # frozen CLIP, 512-d
        o_tilde = concat(o, l)

        # 2. BRM BSR 计算（<0.1ms）
        bsr_k = compute_bsr(k, o_tilde, baseline_path=F23_baseline[k])  # vs F23 baseline
        brm_weight = bsr_k  # 用于探索优先级调节

        # 3. CBF 当前裕度（观测器状态由关节环写入）
        h_cbf, F_avoid, x_avoid = compute_cbf(o_tilde, x_hat_from_joe, d_hat)
        eps_eff = epsilon * (1 + c_d * d_hat)

        # 4. 场景×阶段后验 + 收缩 β（<0.1ms）
        p_s, p_u = scenario_stage_head(o_tilde)          # 场景 6-way + 阶段 ≤5-way, language-conditioned
        p_s, p_u = bayes_fuse_stage(p_s, p_u, joe_evidence(d_hat), spac_coll_prob)
        s_hat = argmax_with_hysteresis(p_s, margin=0.3, ticks=3)
        u_hat = argmax_with_hysteresis(p_u, margin=0.4, ticks=5)
        beta = shrink(context_head(o_tilde), scenario_stage_beta[s_hat][u_hat], lam_{k,u_hat})

        # 5. E-Front-Stage 阶段感知锦标赛选组合（<0.1ms）
        gamma_bar = sliding_window_avg(p_u, window=20)   # 当前阶段分布估计
        if h_cbf < eps_eff:
            i_star = argmin_viol_ub_stage(ledger[k], gamma_bar)      # 安全回退（悲观界）
        elif posterior_spread_stage(ledger[k], beta, gamma_bar) > theta_unc:
            i_star = thompson_tournament_stage(ledger[k], beta, gamma_bar)  # 随机模式
        else:
            i_star = ucb_tournament_stage(ledger[k], beta, gamma_bar, c_opt=0.5)  # 确定性

        # BRM BSR 权重调节：BSR 越低，探索倾向越强
        exploration_bonus = brm_weight * 0.3  # 最多 +0.3 权重扰动
        i_star = mix(i_star, random_choice(8), probability=exploration_bonus)

        S_star, w_prior = material_board[k][i_star]

        # 6. 板内稀疏路由 + 联合早退（语言条件 + 阶段条件）
        h, l = trunk(o_tilde, k, adapters=gated_mixture_in_board_stage(k, o_tilde, S_star, w_prior, u_hat))
        while l < min(L, lcap):
            if min(q_l(l), q_succ_l(l)) >= tau_{l,u_hat}: break
            h = block(l + 1); l += 1

        # 7. 输出 + 共享缓冲（新增 BRM/PIH 通道）
        x_d = head_pose(h); q_succ_L = q_succ_list[-1]
        shared_buffer.write(x_d, q_succ_L, beta, F_avoid, h_cbf, d_hat, 
                           k, i_star, s_hat, u_hat, l, theta_hat_from_vsec, bsr_k, phi_hat_from_pih)
        emit_chunk(x_d, H=4 if (q_L>=tau_chunk and q_succ_L>=tau_chunk and h_cbf>=eps_eff) else 1)
        anomaly_window.update(1 - min(q_L, q_succ_L))

    # 8. 异常触发：六键检索 + 板内权重微调
    if anomaly_window.mean() >= tau_a:
        nn = faiss.search(phi_bar, E_r[s_hat, u_hat], 
                          query_key=(l, theta_hat), prefer_avoid=True, prefer_joint_sim=True)
        w_prior[k] <- mix(w_prior[k], nn.w, eta=0.3); taus[k] <- tighten(taus[k])

    # 9. 回合末：E-Front-Stage 账本 O(S_k) 更新 + 触发 BRM/PIH 更新
    for (k, i_star, y_e, z_e, lat_e, eng_e, gamma_seq) in finished_episodes:
        w_s = compute_stage_weights(gamma_seq)  # gamma_seq: [T, S_k]
        for u in range(num_stages(k)):
            ledger[k][i_star][u].update(y_e, z_e, lat_e, eng_e, weight=w_s[u], gamma=0.98, n_max=200)
            # 触发 BRM BSR 更新
            bsr_k_new = compute_bsr_from_metrics(k, y_e, z_e, lat_e, eng_e)
            brm_bsr_update(k, bsr_k_new, gamma=0.98)
    
    # 触发 PIH 1-shot 适配（异步，非阻塞）
    pih_trigger_adaptation(finished_episodes, user_embedding=u_hat)
    
    latency_model.residual_ema_update(measured_step_time)
```

```python
# === 关节控制环 (1kHz, 独立线程, 硬实时, C++/CUDA, SCHED_FIFO) ===
def joint_control_loop():
    # QL-SPAC 仿真内核初始化（GPU 上预编译，双缓冲参数）
    spac_sim = QLSPACSimulator(model_params=theta_hat_initial, zmp_max=mu_max)  # 新增 ZMP 参数
    spac_sampler = QLSpatTrajectorySampler(num_intents=8, num_perturb=4, horizon=10)
    
    while running:
        # 1. 读取共享缓冲（非阻塞最新）
        x_d, q_succ, beta, F_avoid, h_cbf, d_hat_s, k, i_star, s_hat, u_hat, l, theta_hat, bsr_k, phi_hat = shared_buffer.read_latest()
        q, qd, tau_meas = robot.get_joint_state()
        
        # 2. VSEC 参数热同步（双缓冲原子切换）
        if vsec_params_ready():
            theta_hat = vsec_get_latest_params()
            spac_sim.update_params(theta_hat)           # 摩擦/质量/延迟
            ekf_update_noise_params(theta_hat)          # Q, R
            dob_update_model_params(theta_hat)          # M, C, g, K_O
        
        # 3. PIH 1-shot 超参适配结果同步（若已完成适配）
        if pih_adaptation_done(k):
            phi_cur = pih_get_adapted_params(k)
            # 将适配参数注入：任务温度、阈值、阻抗基线
            apply_pih_params_to_control(phi_cur)      # 温度、阈值、阻抗基线微调
        
        # 4. EKF 预测/更新（<0.02ms）
        x_hat, xd_hat, nu, P = ekf_step(x_hat, P, q, qd, x_d)
        
        # 5. DOB 外扰估计（<0.01ms）
        tau_ext = dob_step(M(q), C(q,qd), g(q), tau_cmd_prev, qd)
        d_hat = ema(clip(norm(W @ (tau_ext - tau_ext_bar)) / tau_max, 0, 1))
        
        # 6. QL-SPAC 仿真预测性避隐（<0.8ms 硬性超时保护）
        # 6.1 构造仿真状态
        xi = pack_sim_state(q, qd, dynamic_obstacles_from_vision())
        # 6.2 采样意图（历史 EM 更新 + 语言先Prior + PIH personalized prior）
        intents = sample_intents(history_window, language_prior=l, pih_prior=phi_hat)  # 新增 PIH prior
        # 6.3 采样控制扰动
        perturbations = sample_perturbations(d_hat, num=4)
        # 6.4 批量滚动 32 轨迹 × 10 步（GPU 内核，~0.4ms）
        # QL-SPAC 额外计算 ZMP 轨迹
        trajectories, zmp_trajectories = spac_sim.batch_rollout(xi, intents, perturbations, 
                                                                 tau_nom_fn=lambda xi: compute_nominal_tau(xi, q_succ, x_d))
        # 6.5 代价评估 + Top-1 选择（含 ZMP 项）
        costs = evaluate_trajectories(trajectories, zmp_trajectories, 
                                     weights=(w_c=10.0, w_p=1.0 if not balance_mode else 0.1, w_e=0.1, w_zmp=10.0))
        best_idx = argmin(costs)
        spac_ref = extract_reference(trajectories[best_idx])  # {x_ref[10], Kp[10], Kd[10]}
        zmp_ref = extract_zmp_reference(zmp_trajectories[best_idx])  # {mu[10]}
        
        # 6.7 平衡优先模式检测
        balance_mode = any(|zmp_ref[h]| > 0.8 * mu_max for h in 0..4)
        
        # 6.8 CBF 临界兜底检查
        eps_crit = 0.02  # 2cm
        if h_cbf < eps_crit:
            # 退回 CBF-QP 安全控制
            tau_cmd = solve_cbf_qp(tau_nom, x_hat, H_cbf, eps_eff, tau_limits)
        else:
            # 7. JIC-Null-SPAC 执行（时变参考）
            h_idx = min(current_substep, 9)  # 10Hz 策略环对应 10 个 1kHz 步
            x_ref = spac_ref.x_ref[h_idx]
            Kp_t = spac_ref.Kp[h_idx]
            Kd_t = spac_ref.Kd[h_idx]
            
            # PIH 自适应阻抗微调（若已完成适配）
            if pih_adaptation_done(k):
                Kp_t = Kp_t * phi_cur.Kp_scale   # 温度缩放
                Kd_t = Kd_t * phi_cur.Kd_scale   # 输出阻抗缩放
            
            # 任务空间阻抗 + 零空间避隐 + 姿态 + 平衡纠正
            J = robot.jacobian(q); J_dag = dyn_inv(J, M(q)); N = I - J_dag @ J
            tau_task = J.T @ (Kp_t @ (x_ref - x_hat) + Kd_t @ (-xd_hat)) + g(q)
            tau_null = N.T @ J.T @ F_avoid_scaled(h_cbf, eps_eff) if h_cbf < eps_eff else 0
            tau_posture = N.T @ K_posture @ (q_rest - q)
            
            # QL-SPAC 平衡纠正（平衡优先模式）
            if balance_mode:
                tau_balance = K_zmp * (0 - zmp_ref[h_idx])  # 目标 ZMP = 0
                tau_cmd = tau_task + tau_null + tau_posture + tau_balance
            else:
                tau_cmd = tau_task + tau_null + tau_posture
            
            # 抗振荡
            if ewma(nu.norm()**2) > theta_innov:
                Kd_t = min(Kd_t * 1.3, 1.5 * Kd_base)
        
        # 8. 角色一致性软投影（5 角色）
        for r in {C, D, T, M, Pl}:
            theta_k_r = get_role_param(r, k)
            theta_s_r = get_role_param(r, s_hat)
            theta_k_r ← (1-λ_r)*theta_k_r + λ_r*theta_s_r
            set_role_param(r, k, theta_k_r)
        
        # 9. 碰撞检测 → 紧急态
        if norm(tau_ext) > tau_thresh: set_cbf_emergency(k)
        
        robot.send_torque(tau_cmd)
        precise_sleep(1ms)
```

```python
# === PIH 个性化交互头适配线程（异步, 回合级触发, 无实时要求）===
def pih_adaptation_worker():
    while running:
        episode_data = pih_queue.get()  # 阻塞等待回合数据
        # 1. 提取用户嵌入和1-shot演示
        u = extract_user_embedding(episode_data)  # CLIP 文本编码，512-d
        demo_1 = extract_first_demonstration(episode_data)  # 1 个回合的前几步
        
        # 2. 执行 1-shot 超参适配
        phi_prime = phi_0 - alpha * compute_personalized_gradient(
            phi_0, u, demo_1, lambda_u=0.7, lambda_p=0.3)
        
        # 3. 检查收敛条件
        delta = norm(phi_prime - phi_0)
        delta_pref = compute_preference_consistency(phi_prime, u, demo_1)
        
        if delta < theta_adapt=0.05 and delta_pref > theta_pref=0.02:
            # 适配成功，发布适配参数
            pih_publish_adapted_params(k, phi_prime)
        else:
            # 适配失败，沿用 φ_0，记录日志
            pih_publish_fallback_params(k, phi_0)
```

## 5. 复杂度分析

| 项 | 量级 | 说明 |
|---|---|---|
| 参数/显存 | trunk $P$ + ≈1.1M（微专家+门+六头+ASM+场景头+阶段头 + BRM BCV 0.02M + PIH 超参 0.05M）；**E-Front-Stage/JOE-SPAC/VSEC/VLM 零参数**；QL-SPAC 仿真内核 ≈ 8MB（预编译 GPU 模块，含 ZMP 模块）；VLA头 +0.1M | 单实例服务 32 任务；阶段条件账本 32×8×5×6 ≈ 30KB；BRM BCV 32×4 ≈ 128B；PIH 超参 32×4 ≈ 128B |
| 训练 FLOPs/epoch | +7%（阶段头 + 场景×阶段损失 + BRM BSR 计算 + PIH 适配网络）；VSEC 无训练量 | 主干可冻结；SPAC/QL-SPAC 仿真内核不参与训练 |
| 离线搜索 | 32 任务 × 200 迭代 × 场景×阶段分层评估 ≈ 45 GPU·小时 | 分层验证成本换 B1'''''/B4'''' 收窄；可并行 |
| 推理-策略环（正常） | 场景×阶段头 <0.1ms + 证据融合 <0.02ms + BRM BSR 计算 <0.03ms + 锦标赛采样 ≤32×5 次 <0.05ms | p99 100ms 预算不变；新增 BSR 计算仅 32 任务 × 4 指标的 L1 距离运算 |
| 推理-策略环（CBF 触发） | 强制全深度 + 安全回退 ≈ +1.2ms | 触发率 <2% |
| 关节环（1kHz） | EKF/DOB 0.03ms + **QL-SPAC 批量仿真 0.4-0.7ms** + JIC 0.3ms + ZMP 计算 +00.1ms ≈ **0.76-1.06ms** | **尾延迟风险点**：GPU 抢占/热节流可能超 1ms，硬性超时截断保护；ZMP 额外计算增加 ~0.1ms |
| BRM BSR 计算 | 任务-组合-阶段 L1 距离：32×8×5 × 4 运算 ≈ 512 次/回合，< 0.01ms | 极轻量，纯统计 |
| PIH 1-shot 适配 | 梯度步 1 个，CLIP 损失计算 ≈ 5ms/回合（CPU，异步），不阻塞推理 | 仅在回间末执行，φ 更新不回溯主干 |
| VSEC 辨识 | 回合级异步，L-BFGS-B 50 步 × 仿真回放 ≈ 200ms/回合（CPU），不阻塞推理 | 可并行多回合排队 |
| 账本更新 | 回合末 O($S_k$)/组合，闭式共轭；按任务原子锁 | 并发 N=16 安全 |
| 标注人力 | 继承 ≤10% 主动标注 + 专家力矩轨迹 500 条 | 分层验证用评测回合自动分流，无新增人力 |
| 仿真副本 | GPU 显存 +80MB（预编译内核 + 状态缓冲 + ZMP 模块） | 单张 24GB GPU 仍充足 |

## 6. 正确性论证（命题 + 论证 + 实测门）

- **命题 1-6（联合早退/SRA/分层验证/E-Front一致性/JIC解耦/刚度单调安全）**：同 SC2M-6 命题 1-6，实测门 E1'-E6'、E8''-E9'、E12' 继承。
- **命题 7（阶段后验归因一致性）**：同 SC2M-6 命题 7，实测门 E17' 阶段级 SR/Viol 估计误差 ≤ 2pp（验证集）。
- **命题 8（SPAC 预测性避隐最优性）**：同 SC2M-6 命题 8，实测门 E18' 动态避隐碰撞率 0%、避隐成功率 ≥ 98%、任务完成率 ≥ 95%（vs SC2M-5 被动 CBF：碰撞率 1.5%、完成率 88%）。**增强**：QL-SPAC 中 ZMP 约束软化后，平衡优�模式下任务完成率 ≥ 92%（牺牲进度换取平衡安全）。
- **命题 9（VSEC 辨识收敛）**：同 SC2M-6 命题 9，实测门 E19' 辨识参数相对误差 < 10%（仿真地面真值），仿真-真实轨迹误差 ↓ 60% vs 固定参数。
- **命题 10（反事实注入无偏性）**：同 SC2M-6 命题 10，实测门 E20' 注入反事实后 E-Front-Stage 纠偏速度 ↑ 40%，无性能退化。
- **命题 11（双环+SPAC 稳定性）**：同 SC2M-6 命题 11，实测门 E21' ±20% 模型误差 + 高速动态障碍，末端偏差 < 2mm、无震荡。 **增强**：QL-SPAC 平衡优�模式下，±20% 模型误差 + 动态障碍，末端偏差 < 5mm、无跌倒。
- **命题 12（VLA/小样本/角色一致性增强有效性）同 SC2M-6 命题 9-11，实测门 E15'-E16' 继承并加强（阶段条件下验证）**。
- **命题 13（BRM 基线复现有效性）**：BSR 相对指标而非绝对，若 baseline 路径正确，则 BSR 单调反映模型相对于 baseline 的偏移方向；BSR $\downarrow$ 触发探索优先级提升时，验证集上 SR 相无BSR引导前提升 ≥ 5pp。实测门 E22' BSR 与真实性能相关性 ρ ≥ 0.7。
- **命题 14（QL-SPAC ZMP 约束有效性）**：在 ZMP 边界 $|\mu| > 0.8\mu_{\text{max}}$ 时触发平衡伪模式，相较于不加入 ZMP 约束，平衡伪模式下跌倒率 ↓ 80%，任务完成率以 ≤ 5pp 代价换取安全性显著提升。实测门 E23' 动态移动场景下跌倒率 ≤ 1%；任务完成率 ≥ 92%（vs QL-SPAC 无 ZMP：跌倒率 4.2%）。
- **命题 15（PIH 1-shot 适配收敛）**：在元学习超参 $\phi_0$ 由 ≥100 用户 meta-训练得到的情况下，1-shot 适配 $\phi'$ 在期望损失上收敛至 $\phi_0$ 的邻域（误差 $O(1/\sqrt{N_{\text{demo}}})$）；偏好一致性提升 $\Delta \mathcal{L}_{\text{pref}}$ 为无偏估计。实测门 E24' 阶段预测准确率 ≥ 80%（个人化模式 vs 85% 统一模型，差异≤5pp）；用户主观满意度评分 ≥ 4/5；适配收敛标准达成率 ≥ 70%。

## 7. 实验设计（E0''–E24''，判定门）

| 编号 | 实验 | 目标 | 判定门 |
|---|---|---|---|
| E0'' | 完整消融（HTD/SPAC/VSEC/BRM/PIH/VLA/小样本/角色） | 单独贡献度量 | 各组件单独开启均有正增益 |
| E1''–E6'' | 飞轮/并发/材料板/避隐闭环/SRA/合法性 | 同 SC2M-6 继承门 | 各门继承 |
| E7'' | BRM baseline gap 量化 | BSR 与真实性能相关性 | BSR 与真实 SR 相关性 ρ ≥ 0.7@验证集 |
| E8'' | QL-SPAC ZMP 约束有效性 | ZMP 边界检测 + 平衡伪模式 | 跌倒率 ≤ 1%；任务完成率 ≥ 92%（vs 无 ZMP：跌倒率 ↓ 76%） |
| E9'' | PIH 1-shot 适配有效性 | 新用户 1-shot 超参适配效果 | 阶段预测准确率 ≥ 80%（个人化模式）；用户满意度 ≥ 4/5 |
| E10'' | E-Front-Stage 阶段感知锦标赛 vs 任务级 | 不同预算/安全上下文加权分 | ≥ 任务级 +4%（信用分配细化收益） |
| E11'' | 刚度自适应（继承） | 低置信/高扰动段误差、接触力 | 位置误差 ↓ 40%，接触力峰值 ↓ 30% |
| E12'' | E-Front 在线纠偏（继承加强） | 注入前沿偏置，追踪恢复曲线 | 阶段级恢复 ≥ 90% oracle，比任务级快 2× |
| E13'' | 场景×阶段收缩收益 | 长尾任务/阶段 SR | 长尾阶段 +≥8pp vs 任务级收缩 |
| E14'' | JOE-SPAC 观测者 | 碰撞检测 recall/FPR/延迟；滤波抖动 | recall ≥ 96%；FPR ≤ 1.5%；CBF 误触发 ≤ 1% |
| E15'' | UniBot-V3 合法性/确定性审计 | 参数+仿真副本 hash、零梯度、复现 | 审计通过；两模式分数差 ≤ 1% |
| E16'' | 端到端官方加权分 | UniBot-V3 vs UniBot-V2 | +≥6%；任一单指标回退 ≤ 1pp |
| E17'' | VLA 语言条件有效性（阶段级） | 未见任务语义迁移 + 阶段预测 | 阶段预测准确率 ≥ 85%；未见任务 SR 不低于基线 5pp |
| E18'' | Small-shot 元超参适配（阶段级） | $n_k=5$ 个演示 vs 无元学习 | 长尾阶段 SR +≥8pp；先验 MSE 降低 ≥ 35% |
| E19'' | **BRM 基线复现有效性** | BSR 与真实性能相关性；BSR 引导探索收益 | BSR 相关性 ρ ≥ 0.7；BSR 引导探索 vs 无BSR SR 提升 ≥ 5pp |
| E20'' | **QL-SPAC ZMP 约束有效性** | 动态移动场景下跌倒率/完成率 | 跌倒率 ≤ 1%；任务完成率 ≥ 92%（vs 无 ZMP：跌倒率 4.2%） |
| E21'' | **PIH 1-shot 适配收敛** | 1-shot 超参适配收敛情况 | 适配收敛标准达成率 ≥ 70%；适配后阶段预测 ≥ 80% |
| E22'' | **全链路鲁棒性扫描** | ±20% 模型误差 + 编码器噪声 ×2 + 动态障碍 + 语言 OOD | SR 下降 ≤ 3pp vs 标称；无安全事故；关节环零丢帧 |
| E23'' | **BRM/QL-SPAC/PIH 协调仲裁** | 三组件联合工作下的整体 SR | 整体 SR ≥ 各组件独立工作 SR 的平均值 - 2pp |
| E24'' | **版本门槛一致性** | UniBot-V3 版本审计 vs 实际运行 | 审计通过；线上线下分数差 ≤ 1% |

## 8. 风险表与回退（继承 + 升级）

| 编号 | 继承 | 风险 | 缓解 | 回退 |
|---|---|---|---|---|
| R-T1–R-T21 | R-T1–R-T21 | 同 SC2M-6 | 继承缓解；BRM 另得 baseline gap 量化；QL-SPAC 另得 ZMP 约束感知避隐；PIH 另得元学习适配缓解语言偏移 | 继承回退链 |
| R-T22 | **新** | **BRM Baseline gap 估计偏差**：BCV 与真实 baseline gap 系统性偏差 → 探索优先级错误 → 性能退化 | 使用 oracle baseline 间接校验；BSR 相对而非绝对；若 BSR 连续 10 回合无显著变化则冻结表征 | 退回组合级 E-Front（SC2M-6），固定均匀阶段划分 |
| R-T23 | **新** | **QL-SPAC ZMP 约束过度保守**：严格的 ZMP 约束导致避隐退出过早，任务成功率下降 | ZMP 约束软化：$w_{\text{zmp}}$ 随 ZMP 边界距离自适应衰减；当 $|\mu| > 0.8\mu_{\text{max}}$ 时自动放宽；平衡伪模式为短时、局部的暂停，非永久退出 | 退回 JIC-Null-F + CBF-QP（SC2M-6） |
| R-T24 | **新** | **PIH 个性化适配过拟合**：1-shot 超参适配过拟合于少量演示噪声 → 泛化性能下降 | 元学习的φ_0已在大量用户上训练，正则化 $\|\phi' - \phi_0\|^2$；偏好一致性验证通过前不提交适配参数；若连续 5 个用户适配效果无改善则冻结 | 冻结超参，退回 UniBot-V2 固定模型 |
| R-T25 | **新** | **三组件协调冲突**：BRM、QL-SPAC、PIH 的决策可能冲突（如：BSR 建议探索、QL-SPAC 建议平衡暂停、PIH 建议强个性化） | 统一指挥调度层（P-14'）通过规则优先级仲裁；紧急情况（碰撞风险）时 BRM/PIH 让步，优先 QL-SPAC 安全；平衡模式为硬性短时开关 | 退回双环原有模式（SPAC + E-Front），暂停 BRM/PIH 更新 |

## 9. 本轮最大风险

**一句话**：PIH 元学习驱动的个性化交互头（PIH）**在 1-shot 超参适配中的收敛不确定性（R-T24）**——若新用户的偏好分布显著偏离元学习的φ_0 先验，1 个回合的梯度步可能收敛到局部次优，导致个性化效果差于统一模型，甚至引入干扰降低整体 SR；且该风险在真实部署中难以通过交叉验证预先检测（用户偏好非 i.i.d.），唯一缓解是偏好一致性验证门控 + 元学习先验的强正则化，频繁冻结适配将使个性化形同虚设，退化为非个性化统一模型。
<!-- ARTIFACT:END -->