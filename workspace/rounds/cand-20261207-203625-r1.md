# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UB-V4-RL1 参赛创新研究（灵感循环 · session r5 · 第 1 轮）

**本轮随机灵感词**：传感器标定、数据标注、行为克隆
**上一轮基础**：SC2M-7（TEMPO-FUSE / UniBot-V3）——P-VCFE 指令差虚拟力觉、CGP 接触门控原语、UXB 交互质量治理、Usab-Serve N 端口服务架构、LGO 语言计划/验证/恢复，底盘继承 SC2M-6（HTD 分层任务分解器、SPAC chunk 级仿真筛选、E-Front-Stage 阶段条件后验、Scene-Ont 场景本体、材料板+AFW+SRA 飞轮、LAX 预算早退、Small-Shot、Role Consistency）。本轮**不推倒重来**，新增三支柱 **CAL（传感器标定）× ANNO（数据标注）× BCR（行为克隆重构）**，打包为 **UniBot-V4**。上一轮全部是「零梯度记账层」，本轮**首次给主干策略训练本身提供增量**（BCR），并用 CAL 系统性拆除上轮最大风险 R-V1。

**歧义排查**：联网复核确认「UniBot」唯一成体系赛事语境仍为宇树 UniBot 世界挑战赛（unibot.unitree.com 官网、HF 数据集 collection、github.com/unitreerobotics/unibot_submission 三处互证，检索日期 2026-12-07），无更可能的同名替代指向，按此展开。

## 0. 赛事核实增量 v8（2026-12-07，继承 F1–F30）

| # | 本轮新增事实（均联网核实，检索日期 2026-12-07） | 与本轮的关联 |
|---|---|---|
| F31 | 数据集卡片键集全表核实（huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugCharger）：LeRobot v3.0、AV1 480×640×3@30fps、1.02k episodes / 463,451 rows / 12.9GB；**数据集观测键集显著富于评测接口键集**——额外含 `*_ee_pose_gripper_torso`（躯干系 EE 位姿）、`state_torso`、`state_d435`（D435 相机位姿）、`waist_state_joint`、`recomputed_ee_valid`（EE 重算有效性标记）；**观测侧同样零力觉/力矩/effort 通道** | ① 数据集与接口的「富-贫观测差」支持离线富特征教师→在线贫观测学生的蒸馏结构；② `state_d435`/`recomputed_ee_valid` 可作标注管线的几何一致性校验器；③ 力觉真空再次确认，P-VCFE 路线不变 |
| F32 | 数据集动作键集核实：除双臂/夹爪/下肢外还含 `base_command`[4]、`pivot`[7]、`gripper_controls`[4]（trigger/squeeze 遥操作原始信号）、`action_torso`/`action_d435`——数据为**遥操作采集**；接口 `action.pivot`[7] 与数据集 pivot 对应 | 遥操作痕迹（时滞、超调、修正性抖动、犹豫停顿）是**演示质量分层的天然信号源**，零额外采集成本 |
| F33 | 32 任务数据集规模不均（HF collection 检索）：每任务 969–1530 episodes（PlugCharger 1.02k、ColorArrangement 1.53k、Unlock 970…），episode ≈450 帧（≈15s@30fps），全库 ≈1440 万帧级样本；官网首页复核 32 tasks / 32000 episodes / 169 小时 | 数据规模足以支撑**统计学习型自动标注**（HMM 分段/教师蒸馏）；episode 短（≈15s）意味着步数分与时间效率高度敏感，Verified-Stop 价值进一步确认 |
| F34 | 官网 challenges 页「得分点（满分 100）Scoring Steps」区块为动态加载（加载中…），步骤分精确定义仍未获取；排行榜页仍「Coming Soon」（2026-12-07 检索） | 「榜首 <30%」继续按组织方简报采信（F29 维持）；步骤分细节继续标记「待人工查阅飞书手册」（F30 维持），本轮设计不依赖其未证实细节 |

一句话：**「富-贫观测差」（F31）+ 遥操作痕迹（F32）+ 1440 万帧无标签数据（F33），正是本轮「标定/标注/克隆」三个灵感词共同指向的原材料。**

## 1. 继承与修剪动作（本轮方法论动作）

本轮**无接口级事实修正**（F23–F27 接口规范逐字复核无变化），动作集中在组件深化与修剪：

| 继承组件 | 处置 | 理由与去向 |
|---|---|---|
| P-VCFE（IL-1） | **深化 → CAL 化** | R-V1（基线漂移级联）本质是**虚拟传感器的标定缺失**；本轮以传感器标定方法论系统重建（零点/增益/时间/个体/漂移五维，IL-5），R-V1 从「最大风险」降级为「可管理工程问题」 |
| CGP（IL-2） | **保持**（PourWatch 子项降级） | 门控消费 CAL 化后更可信的 $c_t$；PourWatch 降为诊断监控（见下） |
| UXB + Usab-Serve（IL-3） | **保持+深化** | N 端口状态槽新增 **unit profile 档位**（跨个体标定档案，IL-5） |
| LGO（IL-4） | **保持+深化** | 计划图先验从「LLM 挖掘的纯结构」升级为「ANNO-L1 阶段统计填充的**定量先验**」 |
| VSEC 仿真副本 | **正式并入 ANNO** | 回放合成 command-gap 线成为标注工厂 L2 的旁路监督（不再单列） |
| **PourWatch 倾倒监护** | **✂ 降级为诊断性监控** | 液体任务（SyringeWaterTransfer/PourOutMedicine）的腕相机液面特征受反光/遮挡/透明容器影响，误报率不可控，驱动控制会污染账本；液体任务改由「阶段门+限速+验证器」保守组合保护，PourWatch 输出只入 E-Front-Stage 证据、不入控制 |

一句话：**本轮修剪把「看似能驱动控制但证据不可靠」的组件降级（PourWatch），把「信号可信但缺工程化」的组件升级（P-VCFE→CAL），并首次打开主干训练的增量通道（BCR）。**

## 2. 痛点继承与新瓶颈

| 瓶颈 | 来源 | 本轮刻画 |
|---|---|---|
| **B-CA 虚拟传感器缺标定学** | R-V1 继承 | 上轮用「逐速度×位姿桶基线+conformal」堵漏，但那是**防御**不是**标定**——没有零点漂移的重估触发协议、没有跨个体一致性档案、没有标定失效的显式监控。虚拟传感器要达到「可依赖」级别，必须补齐标定学五件套 |
| **B-AN 32k episodes 的标签真空** | F31/F33 | 官方给了 ≈1440 万帧数据但只有 `task_index` 一个语义标签；头部方案直接拿原始演示做 BC——**数据资产利用率低下**。成功判据、阶段结构、接触状态、演示质量、失败恢复模式、语言-视觉绑定全部无标签，而这些恰是 P-VCFE/LGO/E-Front-Stage/BC 共同的监督瓶颈 |
| **B-BC BC 三病灶在真机评测中全额兑现** | F33 + 头部方案推断 | 行为克隆的 compounding error（分布漂移级联）、causal confusion/copycat（历史动作捷径）、多模态平均（遥操作时滞与修正被平均）——在 ≈15s 短 episode、高精度插拔任务上被放大。上轮零梯度层治不了这三病灶，只有**重训主干**能治 |
| B-F/B-U/B-L/B-C/B-E（继承） | 保持 | P-VCFE/CGP/UXB/LGO 继续承载；本轮 CAL/ANNO/BCR 分别加固 B-F（信号质量）、B-L+B-E（标注先验）、B-BC（主干） |

## 3. 灵感词交叉分析（直觉 → 形式化雏形）

### 灵感 1「传感器标定」→ CAL-Kit 虚拟传感器自标定套件
**直觉**：P-VCFE 是一颗「软件定义的力传感器」，而任何传感器的可信度都不来自模型、来自**标定**——零点、增益、时间同步、个体差异、漂移监控。上轮的基线网格只是零点标定的雏形。标定学五件套逐一映射：
- **零点标定**：自由运动基线 $b_u(v,\text{pose})$——离线 32k 全库统计 + **回合内顺路刷新**（approach 第一段正常运动本身即激励，零额外步数，治「标定激励耗步数」之虑）；
- **增益标定**：力代理尺度依赖负载——抓取稳定后从加速段「指令差-加速度」关系反推负载比 $\hat\mu$，归一化力代理（跨任务统一阈值的唯一途径：抓纸杯与抓工具箱的指令差幅度差数倍）；
- **时间标定**：$\hat\tau_d$ 互相关估计升级为**持续漂移监控**（网络节拍阶跃检测→特征窗口对齐修正）——恰好把官方监控的延迟波动（F26）变成我方标定对象，双向利用；
- **跨个体标定**：N 台测试机个体差异（伺服参数/摩擦/间隙）→ 首回合构建 **unit profile**，存入 Usab-Serve 状态槽逐端口隔离（F27 架构正好承载）；
- **漂移监控与重标定触发**：free 误报率/置信集覆盖率的在线 PSI 监控，超阈→回合内重标定→仍失效→降级纯视觉检测。
**雏形**：$\tilde e_t = \big(e_{t-\hat\tau_d} - b_u(\hat v_t,\text{pose}_t)\big)/\kappa_u(\hat\mu_t)$，五维标定参数打包 $\Theta_{\rm cal}^{(u)}$，回合级 hash 入审计。

### 灵感 2「数据标注」→ ANNO 六级标注工厂
**直觉**：1440 万帧（F33）是本赛事最大资产，但头部方案把它当「原始演示」直接 BC——利用率极低。把「标注」当**工程管线**而非「人工打标」：六级自动标注，每级产出（标签, 置信度, 版本）：
- **L0 回合级成功判据**：任务特定末状态判据模板（插拔类=插入位姿+对齐阈值；放置类=目标区域内+离手）+ VLM 关键帧双视角核验 → {success/fail/partial}；
- **L1 阶段分段**：指令差特征+视觉嵌入的 HMM/Viterbi 弱监督分段（状态集=LGO 计划图阶段模板）→ 每条轨迹的阶段序列 → 直接训练 E-Front-Stage、填充 LGO 计划图的定量先验；
- **L2 接触状态序列**：腕相机教师规则+VLM 弱监督+VSEC 回放合成旁路（上轮资产正式并入）；
- **L3 演示质量分层**：遥操作痕迹挖掘（F32）——犹豫停顿、修正抖动、超调回撤、无效 dwell → 质量分 $w_q$ → BC 加权/过滤；
- **L4 失败-恢复对挖掘**：「滑落→再夹」「插偏→回撤重对准」模式检测 → (失败状态, 恢复动作) 对 → 恢复菜单监督 + RDA 纠正库种子；
- **L5 语言-视觉指代绑定**：指令名词 ↔ GroundingDINO+SAM 轨迹跟踪 → 验证器训练数据。
**工程三原则**：多规则投票一致性（分歧入审计队列）、schema 版本化（标注 hash 入 UniBot 审计）、主动审计（不确定性采样，200→2000 条人工预算花在刀刃上）。数据集富键集（F31）标注期可用（`state_d435` 做手眼一致性校验、`recomputed_ee_valid` 做动作有效性过滤），**标注产物只含接口键集可导出的特征**，保证「离线富、在线贫」的蒸馏一致性。

### 灵感 3「行为克隆」→ BCR：BC 三病灶的针对性修复 + RDA
**直觉**：头部方案几乎必然是 VLA+BC（LeRobot 生态 ACT/Diffusion/Pi0 风格）。不换更大骨干，而是修 BC 三个已知病灶（文献知识，非本轮检索：compounding error——Ross et al. 2011 DAgger；causal confusion——de Haan et al. 2019 Copycat；多模态平均——ACT/diffusion 头为通行缓解）：
- **SC-BC 成功/质量条件化**：L0/L3 标签做条件 token（Decision Transformer/RCBC 式 return-conditioning 的赛事版），推理条件固定「高质量成功」；若 L0 全为 succ（数据可能无失败演示），退化为 L3 质量+阶段进度条件（先验证 L0 分布再定）；
- **DeConf 因果去混淆**：训练时对历史动作输入随机扰动/mask（迫使模型依赖观测而非动作惯性），与 P-VCFE 指令差通道协同（指令差是「非惯性」观测源，结构性打破 shortcut）；
- **RDA 检索式 DAgger**：无人类纠正条件下的 DAgger 数据集版（NDAgger, Kelly et al. 2019 先例）——数据集状态回放（任意中间状态启动，KNN 支撑集门控分布外）→ 当前策略 rollout → 与该状态后续专家动作的分歧度量 → 高分歧状态入纠正集 → 增量 BC 微调，2–3 轮。**完全离线、接口外、无实机**。
- （辅助）**chunk 一致性正则**：重叠区间一致性损失，与 UXB slew 契约协同——训练端减抖动而非仅推理端限幅。

### 三灵感合流：CAC 飞轮
$$\text{CAL（信号可信）}\xrightarrow{\ \text{L1/L2 标签}\ }\text{ANNO（监督资产）}\xrightarrow{\ \text{SC-BC/DeConf/RDA}\ }\text{BCR（主干变强）}\xrightarrow{\ \text{更干净的回放}\ }\text{CAL/ANNO 更新}$$
三者互为前提：无 CAL 则 L2 噪声→学生学错→BCR 吃毒；无 ANNO 则 BCR 无增量数据；无 BCR 则标注资产只喂记账层不喂主干。**飞轮的轮毂是 ANNO**——所有组件的监督都从它流出。

## 4. 统一命题（SC2M-8 / TEMPO-FORGE / UniBot-V4）

$$\boxed{\text{UniBot-V3 底座} \xrightarrow{\ \text{CAL 自标定}\ } \text{虚拟力觉「可用→可依赖」} \xrightarrow{\ \text{ANNO 六级标注}\ } \text{32k 数据资产化} \xrightarrow{\ \text{BCR 三修复+RDA}\ } \text{主干首次换代}}$$

四句话：**CAL 把上轮最大风险 R-V1 从风险清单搬进工程清单**（传感器标定）；**ANNO 把 ≈1440 万帧无标签数据变成六级监督资产，是全部组件的监督轮毂**（数据标注）；**BCR 首次打开主干训练增量，用 SC-BC/DeConf/RDA 治 BC 三病灶**（行为克隆）；三者构成 CAC 飞轮，迭代协议含锚定回测硬门与级间置信传播，全部离线、接口合法，打包为 UniBot-V4。

## 5. 持续迭代创新点清单（深化与修剪，非推倒）

### 5.0 继承清单状态表

| 清单项 | 状态 | 本轮动作 |
|---|---|---|
| IL-1 P-VCFE 指令差虚拟力觉 | **深化→CAL 化** | 零点/增益/时间/个体/漂移五维标定（IL-5），R-V1 降级 |
| IL-2 CGP 接触门控原语 | **保持**（PourWatch 子项降级） | 门控消费 CAL 化 $c_t$；PourWatch 降为诊断监控 |
| IL-3 UXB + Usab-Serve | **保持+深化** | 状态槽新增 unit profile 档位 |
| IL-4 LGO 语言地面化执行 | **保持+深化** | 计划图获 ANNO-L1 定量先验 |
| IL-A~F（SC2M-5/6 底盘） | **保持** | HTD/E-Front-Stage 获 L1/L5 强监督（从弱监督升级） |
| VSEC 仿真副本 | **并入 ANNO** | 成为 L2 旁路监督线 |
| **IL-5 CAL-Kit（传感器标定）** | **新增** | 见 5.1 |
| **IL-6 ANNO 标注工厂（数据标注）** | **新增** | 见 5.2，飞轮轮毂 |
| **IL-7 BCR 主干重构（行为克隆）** | **新增** | 见 5.3，SC-BC/DeConf/RDA |

### 5.1 IL-5 CAL-Kit（传感器标定）
- **动机**：R-V1 的三重混淆（伺服带宽/网络节拍/位姿负载漂移）无法靠单一基线网格堵死；传感器「可依赖」必须系统化标定。
- **与现有方案差异**：学界虚拟传感工作止步于「特征+网络+离线评估」；无人在在线部署做零点漂移重估触发、跨个体档案与标定失效监控；头部 VLA 方案根本不建显式接触通道。
- **技术可行性**：高。特征全部接口免费（F23/F24）；顺路标定零步数成本；unit profile 与 F27 状态槽架构天然契合。
- **所需资源**：离线基线网格 0.5 GPU·天；0.5 人周。
- **落地步骤**：①全库自由运动段基线统计 → ②回合内顺路刷新协议 → ③负载自适应增益 → ④τ_d 漂移监控（CUSUM）→ ⑤unit profile 入槽 → ⑥PSI 漂移监控与重标定触发。
- **风险**：低速段信噪比不足→approach 段速度分位数下限保护；个体档案冷启动→全局默认档案兜底。

### 5.2 IL-6 ANNO 标注工厂（数据标注）
- **动机**：F31/F33——≈1440 万帧零语义标签；P-VCFE/LGO/E-Front-Stage/BCR 的监督瓶颈同源。
- **与现有方案差异**：头部方案直接 BC 原始演示；学界自动标注多止步「VLM 加语言描述」，无人做六级结构化标注+版本化+主动审计的赛事工程；L4 失败-恢复对挖掘是全部方案空白。
- **技术可行性**：高。规则+VLM+检测跟踪全成熟；episode 仅 ≈15s，关键帧数量可控。
- **所需资源**：≈8–10 GPU·天（L0 VLM 1–2、L1 HMM 1、L2 教师挖掘 2–3 复用上轮、L5 跟踪 2–3）；1.5 人周。
- **落地步骤**：①L0 判据模板+双视角核验 → ②L2 教师标签（复用）→ ③L1 HMM 分段 → ④L3 质量分层 → ⑤L4 恢复对挖掘 → ⑥L5 绑定 → ⑦主动审计+schema 版本化。
- **风险**：L0 判据模板覆盖不全→指令驱动判据生成+人工兜底；标注噪声传染→多规则投票+置信加权+锚定集回测。

### 5.3 IL-7 BCR 主干重构（行为克隆）
- **动机**：B-BC——BC 三病灶在短 episode/高精度插拔任务上被放大；上轮零梯度层治不了。
- **与现有方案差异**：不换骨干，做「同骨干、更好监督」：SC-BC 条件 token（DT/RCBC 先例）、DeConf 历史扰动（Copycat 反向工程）、RDA（NDAgger 数据集版）。RDA 的「回放起点采样+分歧度量」在 LeRobot v3.0 完整状态数据上直接可行。
- **技术可行性**：中高。主干重训算力是主要成本；RDA 分布外风险由 KNN 支撑集门控制。
- **所需资源**：重训 5–8 GPU·天；RDA ≈1 GPU·天/轮×2–3 轮；1.5 人周。
- **落地步骤**：①L0 分布验证（定 SC-BC 条件形态）→ ②SC-BC+DeConf 重训 → ③RDA 第一轮 → ④锚定回测 → ⑤第二轮/停止准则。
- **风险**：SC-BC 条件失配→L3 质量+阶段进度条件替代；DeConf 扰动过强→强度调度+消融门；RDA 分布外→支撑集门。

## 6. 风险表（新增强化）

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| **R-CA1** | **飞轮误差传染**：CAL 标定误差→L2 标签噪声→学生学错→BCR 吃毒→主干退化，沿飞轮复利放大 | 每级标注带置信度；**锚定回测硬门**（固定 500 条人工审计集，任一指标退化 >1pp 即回滚本迭代）；级间置信传播（低置信标签降权） | 关闭飞轮回路（单轮标注+单轮 RDA，不迭代） |
| R-CA2 | 顺路标定激励不足→基线估不准 | approach 段速度分位数下限；静止段采样兜底 | 全局默认档案 |
| R-AN1 | L0 判据模板对部分任务失效 | 指令驱动判据生成+人工兜底；VLM 双视角核验 | 该任务 L0 置信置零，SC-BC 退化为质量条件 |
| R-AN2 | 标注噪声→学生/BCR 退化 | 多规则投票+不确定性审计+置信加权 | 该级标签降权至 0（停用） |
| R-BC1 | SC-BC 条件失配（数据集可能全成功） | 先验证 L0 分布；L3 质量+阶段进度条件替代 | 无条件 BC（上轮基线） |
| R-BC2 | DeConf 历史扰动过强伤主干 | 扰动强度调度+消融门（E-BC2） | 关闭扰动 |
| R-BC3 | RDA rollout 分布外→纠正标签质量差 | KNN 支撑集门（回放状态与训练状态最近邻距离 ≤ d_max 才采样） | 回退纯 BC |
| R-V1/R-V2/R-U1/R-U2/R-L1/R-L2（上轮） | 继承 | **R-V1 因 CAL 化降级**；其余继承 | 继承回退链 |
| R-T1–R-T21（更早） | 继承 | 继承缓解 | 继承回退链 |

## 7. 本轮最大风险

**一句话**：R-CA1——CAC 飞轮的价值在「相互增强」，风险也在「相互传染」：CAL 的标定残差以标签噪声形式流入 ANNO-L2，再经 BCR 的训练目标流入主干权重，**误差不再是一次性损失而是沿飞轮复利放大**；唯一可靠解是「锚定回测不放行」的硬门（每轮迭代必须在固定人工审计集上不退化），但这会把迭代速度锁死在审计吞吐上——飞轮转速与质量保证存在结构性张力。

## 8. 一句话押注

**当前最值得押注的创新点：ANNO 六级标注工厂（尤其 L4 失败-恢复对）× RDA 检索式 DAgger——它是唯一同时改善数据利用率与分布漂移的支柱，产物反哺 CAL/BCR 及全部记账层，且头部团队靠堆参数无法复制「同样的 32k 数据、更高级的监督」。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V4-RL1 产物：SC2M-8（TEMPO-FORGE / UniBot-V4）完整算法设计

## 1. 算法名称
**TEMPO-FORGE**：标定-标注-克隆**锻造飞轮**（**C**alibrate × **A**nnotate × **C**lone，CAC-Flywheel）；发布名 **UniBot-V4**（第四版版本化交付）。
= SC2M-7（UniBot-V3）底座完整继承（P-VCFE/CGP/UXB/Usab-Serve/LGO + HTD/E-Front-Stage/Scene-Ont/材料板/AFW+SRA/Small-Shot/Role Consistency/chunk 级安全筛选），本轮新增：**CAL-Kit**（虚拟传感器五维自标定）、**ANNO**（六级自动标注工厂）、**BCR**（SC-BC 成功条件化 + DeConf 因果去混淆 + RDA 检索式 DAgger + chunk 一致性正则）、**CAC 迭代协议**（锚定回测硬门的飞轮）。修剪：PourWatch 降级为诊断性监控；VSEC 仿真副本正式并入 ANNO。

## 2. 核心思想（五句）
1. **虚拟传感器的可信度来自标定而非模型**：CAL-Kit 五维标定（零点/增益/时间/个体/漂移）把 P-VCFE 从「可用」升级为「可依赖」，上轮最大风险 R-V1 从风险清单搬进工程清单；
2. **≈1440 万帧无标签数据是最大资产也是最大浪费**（F31/F33）：ANNO 六级自动标注（成功判据/阶段分段/接触状态/质量分层/恢复对/指代绑定）把它变成全部组件的监督轮毂；标注期用数据集富键集、产物只含接口键集特征，保证「离线富、在线贫」蒸馏一致性；
3. **BC 三病灶只有重训主干能治**：SC-BC 成功条件化 + DeConf 历史去混淆 + RDA 检索式 DAgger（数据集状态回放 rollout，与专家后续真值的分歧构造纠正集）——同骨干、更好监督，主干首次换代；
4. **三支柱构成 CAC 飞轮**：标定让标签可信→标注让训练有料→克隆让主干变强→更强的策略产生更干净的回放→更新标定与标注；飞轮以「锚定回测硬门」防误差传染，以级间置信传播防噪声下渗；
5. **全部新增离线完成**（训练/标注/标定档案），在线仍零梯度；合法性 = 上轮契约不变 + 标注 schema hash、CAL 档案 hash 申报入 UniBot-V4 审计。

## 3. 形式化定义

### 定义 0（继承与修剪声明）
继承 SC2M-7 全部组件与合法性框架（F23 观测键集逐项申报、输出契约、Verified-Stop、Usab-Serve 状态槽、chunk 目标安全筛选器）。修剪：**PourWatch** 降级为诊断性监控（输出只入 E-Front-Stage 证据流，不驱动控制）；液体任务由「阶段门 + UXB 限速 + LGO 验证器」保守组合保护。P-VCFE 特征升级为 CAL 化形式（定义 1），监督来源升级为 ANNO（定义 2），主干训练升级为 BCR（定义 3）。

### 定义 1（CAL-Kit：虚拟传感器五维标定）
- **零点**：自由运动基线 $b_u(v,\text{pose})$ 按（速度分位 × 位姿桶）二维网格，离线全库统计 + 回合内 EMA；**顺路刷新**：approach 段 $\hat v_t \ge v_{\min}$ 视为有效激励样本（零额外步数）；低速段样本按信噪比加权拒绝；
- **增益**：负载比 $\hat\mu_t$ 由抓取后加速段回归 $\tilde e \approx \kappa(\hat\mu)\hat{\dot v}$ 估计，力代理归一化 $\tilde f_t=\hat f_t/\kappa_u(\hat\mu_t)$；
- **时间**：$\hat\tau_d$ 互相关估计 + CUSUM 阶跃检测；节拍漂移 → 特征窗口对齐修正；
- **个体**：unit profile $\Theta_{\rm cal}^{(u)}=\{b_u,\hat\tau_d^{(u)},\kappa_u\}$，首回合构建后存 Usab-Serve 状态槽（F27 逐端口隔离语义），跨回合增量更新；冷启动用全局默认档案；
- **漂移监控**：free 误报率与置信集覆盖率的在线 PSI 监控；超阈 → 回合内重标定（重采样基线）→ 仍失效 → 降级纯视觉接触检测（回退链）。
**CAL 化特征**：$\tilde e_t = \big(e_{t-\hat\tau_d} - b_u(\hat v_t,\text{pose}_t)\big)/\kappa_u(\hat\mu_t)$，进入 P-VCFE 学生输入 $z_t$（结构同上轮定义 1）。

### 定义 2（ANNO：六级标注工厂）
每级产出（标签, 置信度, 版本 hash）；多规则投票，分歧样本入审计队列；schema hash 入 UniBot-V4 审计。
- **L0**：判据函数集 $\{\Gamma_k\}_{k=1}^{32}$（任务特定末状态模板：插入完成位姿+对齐阈值 / 目标区域内+离手 / 容器内容物转移等），VLM 关键帧**双视角**核验 → $y_{\rm ep}\in\{\rm succ,fail,partial\}$ + 置信 $\rho_0$；
- **L1**：HMM/Viterbi 分段，状态集 = LGO 计划图阶段模板 $V_{\rm stage}$，发射概率 = 指令差统计特征 × 视觉嵌入；产出 $\hat s_{1:T}$ → E-Front-Stage 训练监督 + LGO 计划图**定量先验**（各阶段时长分位数、关键位姿统计）；
- **L2**：接触状态序列（腕相机教师规则 + VLM 弱监督 + VSEC 回放 PD 伺服合成旁路），CAL 化置信加权；
- **L3**：质量分 $w_q$ = 加权组合（犹豫停顿率、修正性抖动能量、超调次数、无效 dwell 比例；信号源 = F32 遥操作痕迹与 `gripper_controls`）；
- **L4**：失败-恢复对 $\mathcal D_{\rm rec}=\{(o_s, a_{\rm rec})\}$：滑落→再夹、插偏→回撤重对准、掉落→重接近等模式规则检测（输入 = L1 阶段序列 + L2 接触状态）；
- **L5**：指代绑定：指令名词槽 ↔ GroundingDINO+SAM 实例轨迹（跨视角关联），产出验证器训练数据。
**富-贫一致性**：标注期可用 `state_d435` 位姿做手眼一致性校验、`recomputed_ee_valid` 做动作有效性过滤（F31），但**所有标注特征经投影只保留接口键集可导出的部分**，防止学生/BCR 在部署时吃到接口不存在的输入。

### 定义 3（BCR：BC 三修复）
- **SC-BC**：$\pi_\theta(a\mid o,c_{\rm ep})$，条件 $c_{\rm ep}$ = L0 成败 token（若 $\mathrm{Var}(y_{\rm ep})$ 足够）∪ L3 质量分位 token ∪ L1 阶段进度 token；训练 $\mathcal L_{\rm BC}=\mathbb E_{\mathcal D}[-\log\pi_\theta(a^*\mid o,c_{\rm ep})]$（低质量段按 $w_q$ 降权）；推理条件固定「高质量·成功」；**条件失配监控**：若 L0 全 succ 则 drop 该 token（R-BC1）；
- **DeConf**：训练时以概率 $p_{\rm aug}$ 对历史动作/历史 chunk 输入施加扰动（跨轨迹替换 / 加噪 / mask 三选一），强迫观测依赖；**观测依赖度** = 遮挡测试（推理时 mask 观测后的性能下降幅度），目标 ≥2× 基线；
- **RDA**：回放状态分布 $\rho_j$ = 数据集中间状态，**KNN 支撑集门**（与训练状态最近邻距离 ≤ $d_{\max}$ 才采样）；第 $j$ 轮：策略 $\pi_j$ 在 $\rho_j$ 上 rollout，分歧 $\Delta(s)=\mathbb E_{t\in {\rm rollout}}\big[\|\pi_j(a\mid s)-a^*_{\rm expert}(s)\|\big]$（专家动作 = 数据集该状态后续真值）；高分歧状态入 $\mathcal D_{\rm corr}^{(j)}$，$\pi_{j+1}=\arg\min_\theta\ \mathcal L_{\rm BC}+\lambda\,\mathbb E_{\mathcal D_{\rm corr}^{(j)}}[-\log\pi_\theta(a^*_{\rm expert}\mid o)]$；L4 恢复对作为 $\mathcal D_{\rm corr}$ 的种子（真实失败-恢复演示）；
- **chunk 一致性正则**：$\mathcal L_{\rm cons}=\big\|\pi_\theta(o_t)[i{>}0]-\pi_\theta(o_{t'})[i{+}\delta{>}0]\big\|$（同一执行时刻由两次调用预测的值应一致），与 UXB slew 契约协同，训练端减抖动。

### 定义 4（CAC 迭代协议）
第 $n$ 轮迭代：①CAL 档案更新（含上轮 rollout 的自由运动段并入基线统计）→ ②ANNO 增量标注（rollout 段 L2/L4）→ ③BCR 增量训练 → ④**锚定回测** $\mathcal A$（固定 500 条人工审计集上的 L0/L1/L2 一致率 + 真机回放分歧度量）：任一指标退化 >1pp → **本轮回滚**；⑤停止准则：连续 2 轮锚定增益 <0.5pp → 冻结。

### 定义 5（合法性统一声明）
训练/标注/标定全部离线（接口外），在线零梯度；参数集合 = 主干+微专家+头（离线冻结）+ P-VCFE 学生 + 验证器 + 条件 embedding；CAL 基线网格/conformal 分位数/unit profile 均为**统计记账**（非梯度），unit profile 以逐端口状态槽承载（F27 reset/隔离语义合规）；F23 观测键集逐项申报（含 `observation.language` [0] 规则）；UniBot-V4 审计 = params_hash + 契约配置 hash + 标注 schema hash + CAL 档案 hash + 账本一致性校验。

## 4. 算法步骤

### 训练阶段（离线：标注工厂 → 标定 → 重训 → RDA）
```python
# F1 CAL 离线标定（0.5 GPU·天）
base_grid[global] = fit_free_motion_baseline(dsets_32k, vel_decile, pose_bucket,
                                             snr_weight_reject=True)
# F2 ANNO 六级标注（≈8–10 GPU·天，一次性）
L0 = verify_terminal(dsets_32k, criteria_templates_32, vlm_dual_view)      # + 置信 rho0
L2 = mine_contact(dsets_32k, wrist_teacher_rules, vlm_weak,
                  aux=vsec_replay_pd_servo(dsets_32k))                     # 上轮资产并入
L1 = hmm_segment(feats=L2_stat, vis_emb=head_wrist_embed,
                 stages=lgo_plan_templates_32)                             # → E-Front-Stage 监督
L3 = quality_score(teleop_artifacts, gripper_controls)                     # 犹豫/抖动/超调/dwell
L4 = mine_recovery_pairs(L1, L2)                                           # 滑落→再夹 / 插偏→回撤
L5 = ground_nouns(instructions, grounding_dino_sam)                        # 验证器数据
audit = active_select(disagreements, budget=2000); schema_hash = h(L0..L5)
# F3 BCR 重训（5–8 GPU·天）
if var(L0) > tau: cond = cond_token(L0, L3, L1.progress) else: cond = cond_token(L3, L1.progress)
policy = train_vla(dsets_32k, weights=L3, condition=cond,
                   hist_augment=('replace','noise','mask', p_deconf),
                   chunk_consistency=True)                                 # SC-BC + DeConf + 正则
# F4 RDA 循环（≈1 GPU·天/轮 × 2–3）+ CAC 迭代协议
for j in range(2):
    rho  = replay_states(dsets_32k, knn_gate(d_max))                       # 支撑集门
    div  = rollout_divergence(policy, rho, expert_true_future)             # Δ(s)
    D_corr = topk(div) ∪ D_rec(L4)                                         # 种子=真实恢复对
    policy = finetune(policy, D_corr, lam=lam_rda)
    if not anchor_backtest(A500, tol=1pp): rollback()                      # 锚定硬门
    if gain_two_rounds < 0.5pp: freeze(); break
# F5 UniBot-V4 版本审计
emit_audit(params_hash, contract_hash, schema_hash, cal_profile_hash)
```

### 推理阶段（每 tick：继承上轮三段式 + CAL 钩子）
```python
def get_action(obs):                                       # PolicyService 按端口调用
    # —— 段1 感知与信念（<15ms）——
    u = unit_profile_or_default(port)                      # CAL 跨个体档案（状态槽承载）
    z = build_cal_features(obs, my_cmd_history, u, tau_hat=u.tau, kappa=u.kappa)
    c_t, f_t, C_t = pv_cfe.step(z)                         # CAL 化 P-VCFE（五维标定后）
    if psi_drift_exceeds(u, c_t):                          # 漂移监控
        u.recalibrate(obs_window)                          # 回合内重标定
        if psi_still_bad(): fallback_visual_only()         # 降级链
    if first_tick_of_episode: plan = retrieve_plan(obs['observation.language'])  # LGO（继承）
    p_s = htd_stage_posterior(obs, plan_prior=plan_with_anno_quant(L1), contact_prior=c_t)
    ups = verifier_async.poll(); p_succ = calibrated_success_prob(p_s, ups, c_t)
    style = map_style(p_succ)                              # UXB 风格调制（继承）
    # —— 段2 决策与生成（≤100ms p99，继承）——
    i_star = efront_tournament(ledger[k], p_s)             # E-Front-Stage（L1 强监督后）
    a_chunk = policy(obs, condition=HQ_SUCCESS_TOKEN,      # SC-BC 推理条件
                     board_route=..., early_exit_budget=style.budget)
    a_chunk = cgp_gate(a_chunk, c_t, f_t, plan.primitives) # CGP（继承；无 PourWatch 控制权）
    a_chunk = safety_screen(a_chunk); a_chunk = contract_enforce(a_chunk, style.sigma)
    # —— 段3 记账与发射（继承 + CAL 记账）——
    my_cmd_history.append(a_chunk[:1])
    base_grid[u].update_ema(free_motion_samples(obs, my_cmd_history))   # 零点顺路刷新
    if ups == 'verified' and double_check(): emit_hold_chunk(grace=True)  # Verified-Stop
    if ups in fail_signature and recovery_budget > 0: a_chunk = recovery_menu(plan, ups)
    if hopeless_evidence(ups, c_t, p_succ): a_chunk = safe_hold(contain=True)
    return {token, a_chunk}
```

## 5. 复杂度分析

| 项 | 量级 | 说明 |
|---|---|---|
| ANNO 标注工厂 | ≈8–10 GPU·天（一次性） | L0 VLM 1–2、L1 HMM 1、L2 教师挖掘 2–3（复用上轮）、L5 跟踪 2–3；L3/L4 以规则为主 |
| CAL 离线/在线 | 0.5 GPU·天；在线 <0.2ms/tick | 基线查表+EMA+PSI，无网络前向 |
| BCR 重训 | 5–8 GPU·天 | 同骨干重训（SC-BC+DeConf+一致性正则），对比换大骨干（≥50 GPU·天）是数量级节省 |
| RDA | ≈1 GPU·天/轮 × 2–3 | 回放 rollout + 增量微调；无实机 |
| 显存/服务 | 主干不变 + 条件 embedding <10MB + unit profile ≈50KB/端口 | 单模型服务 32 任务与 N 端口架构不变（F27） |
| 在线延迟 | CAL <0.2ms + 继承各段 | p99 ≤100ms 预算不变；标注/训练零在线开销 |
| 人力 | CAL 0.5 + ANNO 1.5 + BCR 1.5 ≈ 3.5 人周 | |

## 6. 正确性论证（命题 + 实测门）

- **命题 1（零点可辨识性与 CAL 降误报）**：自由运动段在（速度×位姿）桶内指令差残差集中于 $\sigma_0$ 邻域；五维标定后接触分类 free 误报率 ≤2%，且在注入 50ms 延迟阶跃、20% 负载变化、位姿外推三重漂移下退化 ≤1pp（无 CAL 对照预期 ≥5pp）。**门 E-CA1/E-CA3**。
- **命题 2（增益归一化跨任务一致）**：负载比归一化后 jam 阈值跨任务方差 ↓≥50%，单阈值泛化全部插拔任务。**门 E-CA2**。
- **命题 3（L1 分段质量→阶段后验增益）**：HMM 分段与人工标注一致率 ≥0.85；E-Front-Stage 以 L1 强监督后在审计集上阶段归因 KL 达标率提升。**门 E-AN1**。
- **命题 4（L0 判据精度）**：VLM 双视角核验 precision ≥0.95 / recall ≥0.9（锚定集）。**门 E-AN0**。
- **命题 5（SC-BC 条件增益）**：条件 token 使回放分歧度量相对无条件 BC ↓≥10%；条件失配监控在 L0 无方差时自动退化。**门 E-BC1**。
- **命题 6（DeConf 观测依赖）**：历史扰动训练后遮挡测试的观测依赖度 ≥2×（动作捷径减少），SR 不降（±1pp）。**门 E-BC2**。
- **命题 7（RDA 收敛）**：一轮后高分歧状态动作误差 ↓≥15%，两轮饱和；L4 种子使恢复菜单成功率可测提升。**门 E-BC3/E-AN4**。
- **命题 8（飞轮稳定性与合法性）**：CAC 迭代锚定指标单调不降（硬门回滚保证）；UniBot-V4 审计通过、两确定性模式分差 ≤1%。**门 E-CAC1/E-X2**。

## 7. 实验设计（判定门）

| 编号 | 实验 | 判定门 |
|---|---|---|
| E-CA1 | CAL 化前后接触分类对比 + 漂移注入（延迟阶跃 50ms / 负载变化 20% / 位姿外推） | free 误报 ≤2%；漂移下退化 ≤1pp |
| E-CA2 | 负载自适应增益跨任务一致性（插拔/抓取/柔性任务分组） | jam 阈值跨任务方差 ↓≥50% |
| E-CA3 | unit profile 消融（全局档案 vs 个体档案，N=3 模拟端口） | 个体档案误报再 ↓≥30%；状态零串台（继承 E-U3） |
| E-AN0 | L0 成功判据（锚定集 500 条） | precision ≥0.95 / recall ≥0.9 |
| E-AN1 | L1 阶段分段（人工标注 200 轨迹对照） | 一致率 ≥0.85；E-Front-Stage 审计达标率提升 |
| E-AN4 | L4 失败-恢复对 | 模式检出 precision ≥0.9；恢复菜单成功率可测提升 |
| E-BC1 | SC-BC 消融（无条件 vs 质量 vs 成功条件） | 回放分歧 ↓≥10% |
| E-BC2 | DeConf 消融（遮挡测试） | 观测依赖度 ≥2×；SR ±1pp |
| E-BC3 | RDA 轮次曲线（0/1/2/3 轮） | 一轮 ↓15% 分歧；两轮饱和；支撑集门外的纠正样本占比 <5% |
| E-CAC1 | CAC 飞轮 3 轮迭代 | 锚定指标单调不降；停止准则触发；回滚机制演练 1 次 |
| E-X1 | 端到端 UniBot-V4 vs UniBot-V3 | 平均 SR +≥6pp；接触富集子集 +≥15pp；交互质量指标不劣化 |
| E-X2 | 合法性/确定性审计（继承） | V4 审计通过；两模式分差 ≤1% |
| E-X3 | 数据效率曲线（25/50/100% 标注资产训练） | 标注杠杆可量化：100% 资产的 SR 相对 25% 提升 ≥2×斜率于无标注对照 |

## 8. 风险表与回退（继承 + 新增）

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| **R-CA1** | 飞轮误差传染（标定误差→标签噪声→主干退化复利放大） | 每级标注置信度 + 锚定回测硬门（退化 >1pp 回滚）+ 级间置信传播 | 关闭飞轮回路（单轮标注+单轮 RDA） |
| R-CA2 | 顺路标定激励不足 | approach 速度分位数下限 + 静止段采样兜底 | 全局默认档案 |
| R-AN1 | L0 判据模板覆盖不全 | 指令驱动判据生成 + VLM 双视角 + 人工兜底 | 该任务 L0 置信置零，SC-BC 退化质量条件 |
| R-AN2 | 标注噪声下渗 | 多规则投票 + 不确定性审计 + 置信加权 | 该级标签降权至 0 |
| R-BC1 | SC-BC 条件失配（全成功数据） | 先验证 L0 分布（F3 步骤） | 无条件 BC（上轮基线） |
| R-BC2 | DeConf 扰动过强伤主干 | 扰动强度调度 + E-BC2 消融门 | 关闭扰动 |
| R-BC3 | RDA 分布外纠正 | KNN 支撑集门（d_max） | 回退纯 BC |
| R-V1 | 指令差基线漂移（上轮最大风险） | **CAL 五维标定（本轮降级为工程问题）**：网格+顺路刷新+漂移监控+个体档案 | 纯视觉接触检测 + 超保守门控 |
| R-V2/R-U1/R-U2/R-L1/R-L2（上轮） | 继承 | 继承缓解 | 继承回退链 |
| R-T1–R-T21（更早） | 继承 | 继承缓解（SPAC 降级/JOE 剪除的消解维持） | 继承回退链 |

## 9. 本轮最大风险
**一句话**：R-CA1——CAC 飞轮使误差「复利化」：CAL 标定残差以标签噪声流入 ANNO-L2、经 BCR 训练目标写入主干权重，任何一环的系统性偏差都会被下一轮迭代放大而非稀释；唯一硬解是锚定回测放行门，但这把飞轮转速锁死在 500 条审计集的吞吐上——迭代速度与质量保证的结构性张力是本方案能否兑现的关键约束。

## 10. 一句话押注
**当前最值得押注：ANNO 六级标注工厂（尤其 L4 失败-恢复对）× RDA 检索式 DAgger——同样的 32k 数据、更高级的监督，是头部团队靠堆参数无法复制的杠杆，且其产物反哺 CAL/BCR 与全部记账层，是 CAC 飞轮的轮毂。**
<!-- ARTIFACT:END -->