# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UB-V2-RL1 参赛创新研究（灵感循环 · 单模型多任务 / 数据标注 / 推理延迟）· session r3 · 第 2 轮

**本轮随机灵感词**：服务设计、移动底盘、世界模型
**上一轮基础**：SC2M-6（TEMPO-SCOPE+ / UniBot-V2）——HTD 分层任务分解器（阶段级信用分配）、SPAC 仿真引导预测性避障、VSEC 虚实融合持续进化回路；底盘 AFW+SRA 飞轮、LAX+CBF 预算早退、SCB-Sparse-Material-Stage 主干、E-Front-Stage 后验、Scene-Ont-Stage 本体、JOE-SPAC 观测器组全部继承。本轮**不推倒重来**：在 UniBot-V2 骨架上做三件事——把**隐式延迟预算升级为服务蓝图级的可靠性骨架（SLA-Ladder，服务设计）**，把**未使用的下身枢轴接口纳入全身移动-操作协同（MOSA，移动底盘）**，把**手工意图模型 + 纯物理反事实升级为物理×学习混合世界模型（HWM，世界模型）**；三者打包为 **UniBot-V3**（SC2M-7 / SERVE-WM）。

## 0. 继承声明：上一轮遗留问题 → 本轮灵感词的接法

| SC2M-6 遗留 | 上轮自报风险 | 本轮接法 |
|---|---|---|
| SPAC 障碍物意图采样是**手工高斯混合**（直线/转弯/停停走走），对非马尔可夫干扰覆盖不足 | F21（未见动态轨迹模式）+ R-T21 | 「世界模型」：**HWM 混合世界模型**——潜空间行为 latent 学出干扰物行为分布，替代手工意图库；传送带任务（F25）正是非马尔可夫动态的实证 |
| 上轮最大风险：SPAC 在 1kHz 关节环内的**时延抖动（R-T18）**，频繁退回 CBF-QP 会使预测避障形同虚设 | R-T18 | 「服务设计」：**SLA-Ladder 服务蓝图**——官方 §6 明确「每步响应延迟及其波动被记录、可能随结果公布」（F29），延迟治理从工程风险升级为**评分因素**；触点级 SLA 承诺 + 有状态断路器 + 降级阶梯，把上轮静态回退链升级为运行时自动仲裁 |
| HTD 阶段后验靠观测分类，边界模糊时信用分配漂移（R-T17）；VSEC 反事实只有物理回放、无语义/视觉层（R-T20） | R-T17、R-T20 | 「世界模型」：HWM 的进度估计头直接给出**潜状态级阶段进度**（不靠离散分类的边界检测）；反事实升级为**物理（快变量）×潜空间（慢变量/语义）混合 rollout** |
| **新发现**：官方动作接口含 `action.pivot [7]`（下身/枢轴目标，joint/ee 双模式都必须返回）+ 观测含 `observation.state.lower_body [15]`（F26）——**下身自由度至今无任何组件消费** | — | 「移动底盘」：**MOSA 全身移动-操作状态机**——躯干枢轴扩展可达域、高位任务（挂杯/书架类，F25）直接受益；行走/躯干冲击作为已知扰动模式注入 JOE |

一句话：UniBot-V2 回答「阶段级信用分配、仿真预测避障、虚实融合进化」，SC2M-7 回答「服务级延迟治理与降级仲裁、全身枢轴参与的移动-操作协同、物理×学习混合世界模型的三路预测」。

## 1. 赛事核实增量 v7（2026-12-07，继承 F1–F22）

| # | 本轮新增事实 | 来源（检索日期 2026-12-07） | 与本轮的关联 |
|---|---|---|---|
| F23 | 32 项真实桌面任务、**32000 演示样本、169 小时数据**；每任务有**得分点（满分 100）**的步骤分机制；参赛流程 = 注册→提交模型→预约测试→本地部署 observation→action API→评测系统自动连接真机测试→成功率与步骤分实时上榜；比赛规则位于飞书文档 | challenges.html（unibot.unitree.com/challenges.html） | 步骤分=长程得分点 → chunk 级失败预警（HWM 用途 d）有直接分值回报；演示规模（32k）足以支撑世界模型训练（HWM） |
| F24 | 排行榜与运行记录页面均显示 **Coming Soon**——榜单尚未发布；用户口径「榜首成功率不到 30%」标注为**用户提供、待榜单发布核实** | leaderboard.html、runs.html | 头部方案瓶颈分析暂以用户描述为准；SLA/延迟可信度条款（F29）成为榜单发布前唯一可操作的排名护城河 |
| F25 | 数据集为 **32 个单任务数据集**（G1_Dex1_* 系列），每任务 969–1.53k episodes（2026-10-14 更新），任务含 ConveyorSorting（传送带分拣）、PlugInEthernet/DisconnectEthernet、HangCup、FoldTowel、PourOutMedicine、ZipUp、PaperCupStacking 等 | huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset | ConveyorSorting 证实任务集中存在**持续动态干扰源**；HangCup/Bookshelf 类任务暗示**高位/大范围可达需求**（MOSA 的用武之地） |
| F26 | 观测目录含 `observation.state.lower_body [15]`（下身本体感受）；动作目录含**共享键 `action.pivot [7]`（Lower-body / pivot target，joint 与 ee 两种模式都必须返回）** | github.com/unitreerobotics/unibot_submission §2/§3 | **下身/枢轴状态可观测、目标可控制**——「移动底盘」灵感词的官方接口锚点；不消费 pivot=浪费 7 维自由度 |
| F27 | `control_space` joint/ee **互斥**；`obs_delta_indices` 声明观测键 + 任意历史帧堆叠（偏移≤0、严格递增、不足用首帧填充）；`image_resize` 可降采样至如 240×320；`action_chunk_size` 自定义 ≥1 | 同上 §1–§3 | 历史堆叠接口直接支撑**世界模型的时序输入**；chunk 长度自定义支撑 SLA 分级 chunk 策略 |
| F28 | 评测在 **N 台机器人随机顺序**进行，每台对应一个端口，提交方须开放 **8765 起 N 个连续端口且端口数精确等于 N**；两种部署：每端口独立进程（最稳）或**共享模型（须自行处理并发与每端口状态隔离）** | 同上 §5 | 共享模型的并发/状态隔离正是「服务设计」的工程命题；SLA-Ladder 的容量规划直接对接 |
| F29 | **交互质量与结果可信度**：评测全程记录每步响应延迟及其波动、返回动作的统计规律，**可能随结果一同公布**；官方建议保持每步推理延迟稳定、动作格式良好、避免不规则交互模式 | 同上 §6 | 「服务设计」的最强依据——延迟稳定性不只是体验，是**可信度评分项**；SLA-Ladder 从「好习惯」升级为「得分点」 |
| F30 | 比赛规则文档位于飞书（scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh），Web 抓取仅返回空壳（JS 渲染），**细则待登录后人工查阅**（标注：本轮未能核实规则全文） | 飞书链接（challenges.html 提供） | 泛化场景 5 类的官方细则仍以用户描述+上轮 F1–F18 为准，存在被规则文档修正的风险 |

## 2. 痛点继承与新瓶颈

| 瓶颈 | 继承自 | 本轮刻画 |
|---|---|---|
| **B1'''''' 干扰行为模型手工化** | R-T21、F21、F25 | SPAC 意图采样 = 手工 GMM（直线/转弯/停停走走），参数靠历史 EM 在线拟合；对 ConveyorSorting 类**持续动态源**与非马尔可夫人为干扰，手工模式库注定欠覆盖——预测窗口 50-100ms 内的意图分布误差直接转化为碰撞代价估计误差 |
| **B2'''''' 延迟治理缺服务化体系** | R-T18（上轮最大风险）、F29 | 上轮对延迟只有「硬超时截断 + 回退」两点式防御；F29 表明延迟波动被记录并可能公布，延迟问题从内部工程风险升级为**对外可信度指标**；缺：触点级 SLA 承诺、有状态断路器、单调降级阶梯、抖动审计 |
| **B3'''''' 反事实与进度估计缺语义层** | R-T17、R-T20 | 物理回放反事实只覆盖「若换组合，力学上会怎样」，不覆盖「语义/场景层会怎样」；HTD 阶段后验是**离散分类**，边界模糊时进度估计突变；两处都缺一个连续的潜状态表征 |
| **B4''''''（延续）监督稀缺 + 组合爆炸** | B4''''' | 不变；HWM 训练消耗 32k 演示（F23/F25），与主干共享视觉编码，无新增标注 |
| **B5（新）下身自由度闲置** | F26 | pivot [7] 是必须返回的共享动作键，但零消费等于「恒零策略」；挂杯/书架/插网线类任务中，躯干升降/前倾对可达域与抓取姿态的改善是**免费的物理增益**；但移动引入冲击与安全风险，需状态机治理 |
| **B6（新）N 端口并发与状态隔离** | F28 | 共享模型部署下并发请求互相阻塞 → 延迟膨胀 → F29 可信度受损；每端口 reset/历史必须隔离；当前架构（单实例记账+共享缓冲）需服务化重构（请求队列、会话隔离、容量规划） |

## 3. 灵感词交叉分析（直觉 → 形式化雏形）

### 灵感 1「服务设计」→ SLA-Ladder 服务蓝图可靠性骨架（系统层）
**直觉**：把参赛系统当作一个**面向评测器的服务**设计（服务蓝图的「前台/后台/支持过程/基础设施」四层）：前台 = get_action/reset/handshake 触点，后台 = VLA 前向+锦标赛+检索，支持过程 = VSEC 辨识+HWM 校准+账本更新，基础设施 = GPU/仿真内核/网络。F29 把「延迟稳定」写进了可信度评估，F28 把「并发+状态隔离」写进了部署要求——这正对应服务设计的三件套：**SLA（承诺）、降级阶梯（优雅降级）、断路器（故障自动化）**。上轮的静态回退链是「编译期决定」，断路器是「运行时有状态仲裁」。
**雏形**：触点集合 $\mathcal C$，每触点 $c$ 有 SLA 描述符 $(B_c^{\rm budget}, B_c^{p50}, B_c^{p99}, \text{degrade}_c)$；延迟审计量 $\text{CV}_c = \sigma_c/\mu_c$（EWMA）；断路器状态机 closed →（连续 $k$ 次违约）→ open →（冷却 $T_c$ 后）→ half-open →（探测成功）→ closed，带迟滞防抖；降级阶梯 $L_0 \succ L_1 \succ L_2 \succ L_3$（全功能→浅推理→固定组合→安全保持），阶梯切换保证**指令连续性**（保持最后有效参考 + 插值，无跳变）。可信度代理指标：延迟 CV、p99、异常动作率——赛前混沌演练把它们压进承诺域。

### 灵感 2「移动底盘」→ MOSA 全身移动-操作状态机（具身层）
**直觉**：F26 证实 `action.pivot [7]` 是每步必须返回的下身/枢轴目标。桌面操作中，躯干升降/前倾 = **工作空间重定位**：挂杯（高处挂钩）、书架整理、插网线（低位/侧面网口）这类任务，固定站姿下臂展/姿态别扭是真实失败源；人类策略是「走近一步/直起腰」而不是「把手臂伸到极限」。但无人值守评测中移动是双刃剑——冲击扰动、桌椅碰撞、越界风险。所以 MOSA 必须是**保守状态机 + 几何围栏 + 最小移动模式**，且 pivot≡0 必须一键等价回退到 UniBot-V2 行为。
**雏形**：状态 $\sigma_t \in \{\text{HOME}, \text{TRACK}, \text{RELOCATE}, \text{SETTLE}, \text{OPERATE}, \text{SAFE}\}$；可达性检测：目标点 $x_g$ 到当前姿态 EE 可达集 $\mathcal A(\sigma_t)$ 的余距 $d_{\rm reach}(x_g,\sigma_t) > m_{\rm reach}$ 时触发 RELOCATE；pivot 目标 $u_{\rm pivot} = \arg\max_u \big[\Delta d_{\rm reach}(u) - \lambda_c \|\Delta \text{CoM}(u)\| - \lambda_s \mathbb 1[\text{collision}(u)]\big]$，受硬界约束 $u \in \mathcal U_{\rm fence}$；SETTLE 判据：末端振动能量 $\sum\|\dot{\hat x}\|^2 < \epsilon_s$ 连续 $k$ 帧后才进入 OPERATE；行走/枢轴冲击作为**已知扰动模式**预注入 JOE 观测器（模式库，非未知扰动）。与 HTD 联动：阶段机新增 approach/relocate 阶段，阶段后验决定允许状态集（如 insert 阶段禁止 RELOCATE）。

### 灵感 3「世界模型」→ HWM 物理×学习混合世界模型（认知层）
**直觉**：上轮 VSEC 的可微物理仿真是**参数化物理世界模型**（只覆盖快变量：关节/接触/摩擦），缺**学习型潜空间层**（慢变量：干扰物意图、传送带速度变化、任务进度、物体被推动后的状态）。世界模型落地的正确姿势不是替代策略网络，而是作为**共享预测内核**喂给三个已有消费点：(a) SPAC 意图先验——手工 GMM → HWM 行为 latent rollout（正面攻 F21/F25）；(b) VSEC 反事实——纯物理回放 → 物理×语义混合 rollout（攻 R-T20 的覆盖面）；(c) HTD 进度——离散阶段分类 → 潜状态连续进度 + chunk 级失败预警（攻 R-T17，且有步骤分回报，F23）。训练用 32k 演示（F23/F25）离线完成，**评测期参数冻结、仅前向**——合法性同上轮记账原则。
**雏形**：潜层 RSSM：$h_t = f(h_{t-1}, z_{t-1}, a_{t-1}),\; z_t \sim q_\phi(z\mid h_t, e_t)$，观测嵌入 $e_t = \text{Enc}(o_t)$（复用主干视觉编码器，冻结）；训练目标 $\mathcal L_{\rm WM} = \text{ELBO}(\text{重建}+\text{KL}) + \lambda_\omega \text{NLL}(\omega_{t+1:t+K}) + \lambda_p \text{CE}(\text{进度}) + \lambda_f \text{BCE}(\text{chunk 失败})$；OOD 门控：滚动预测误差 EWMA $e_{\rm wm} > \theta_{\rm wm}$ 时**三路 advisory 各自独立降权**（不是一起关），回退到物理层/手工先验。

### 三词交汇
MOSA 的每次状态迁移（RELOCATE→SETTLE→OPERATE）由 **HWM 前瞻验证**（pivot 后可达性改善预测 + 冲击扰动预测），由 **SLA-Ladder 保障时限**（RELOCATE 决策超时则放弃移动回 TRACK），由 **HTD 阶段机编排**（哪个阶段允许哪个状态）。世界模型是三者的公共依赖：SLA 的延迟预算表要为 HWM 前瞻留预算；MOSA 的安全围栏用 HWM 的碰撞预测做软约束。

## 4. 统一命题（SC2M-7 / SERVE-WM / UniBot-V3）

$$\boxed{\text{SCB-Sparse-Material-Stage 一个模型} \xrightarrow{\ \text{AFW+SRA 一种监督}\ } \text{E-Front-Stage+JOE-SPAC+VSEC（V2 继承）} \xrightarrow{\ \text{HWM 混合世界模型 + MOSA 全身移动-操作 + SLA-Ladder 服务蓝图}\ } \text{三路预测·全身枢轴·服务级延迟治理的 10Hz/1kHz 双环闭环}}$$

四句话：主干/监督/后验/控制全继承；**认知层新增 HWM**——一个物理×学习混合世界模型同时服务意图先验、混合反事实、进度前瞻三路消费（世界模型）；**具身层新增 MOSA**——下身枢轴纳入操作闭环，可达域扩展 + 冲击模式预注入 + 几何围栏（移动底盘）；**系统层新增 SLA-Ladder**——触点级 SLA + 断路器 + 单调降级阶梯，直接回应 F29 可信度条款与 R-T18 时延风险（服务设计）；整体以 **UniBot-V3** 版本化交付（参数集 + HWM 权重 + 仿真副本 hash 审计 + 延迟审计日志）。

## 5. 组件设计（继承映射 + 本轮增量）

| 组件 | 动机 | 一句话设计 | 资源（增量） |
|---|---|---|---|
| P-12 SLA-Ladder 服务蓝图可靠性骨架【新】 | B2''''''、F29、F28、R-T18 | 触点级 SLA 描述符 + 延迟 EWMA/CV 审计 + 有状态断路器（closed/open/half-open 带迟滞）+ 四级单调降级阶梯（L0 全功能 / L1 浅推理短 chunk / L2 固定组合跳过锦标赛检索 / L3 EE 保持+CBF 兜底）+ N 端口共享后端的请求队列与会话隔离 + 赛前混沌演练清单 | 0.8 人周 + 0 GPU（纯工程，零参数） |
| P-13 MOSA 全身移动-操作状态机【新】 | B5、F26、F25 | HOME/TRACK/RELOCATE/SETTLE/OPERATE/SAFE 六态；可达性余距触发 RELOCATE；pivot 目标 = 可达性改善 − 重心偏移 − 碰撞风险的 argmax，几何围栏硬界；SETTLE 振动能量判据；枢轴冲击模式预注入 JOE；HTD 阶段门控允许状态集；**pivot≡0 一键回退 UniBot-V2** | 0.6 人周 + 1 GPU·0.5 天（可达集近似 + Gazebo/MuJoCo 验证） |
| P-14 HWM 物理×学习混合世界模型【新】 | B1''''''、B3''''''、F21、F23 | 潜层 RSSM（视觉嵌入复用主干冻结编码器）+ 物理层（VSEC 仿真）；输出：干扰物行为分布 rollout / 连续任务进度 / chunk 失败概率 / 混合反事实；离线 32k 演示 + 仿真数据训练（ELBO+NLL+CE+BCE），蒸馏轻量版进 10Hz 环；评测期**参数冻结仅前向**；wm-gap 门控 + 三路独立降权 | 1.2 人周 + 4 GPU·2 天（训练+蒸馏） |
| P-04''''' SCB-Sparse-Material-Stage-GB 主干 | B4''''''、B5 | 继承 P-04''''；路由键注入 **MOSA 状态 + 躯干位姿嵌入**（RELOCATE/SETTLE 期动作风格不同，路由需感知全身构型） | 0.1 人周 |
| P-07''' E-Front-Stage-WM 排行榜后验 | B3'''''' | 继承 P-07''；反事实来源升级：物理回放 → **HWM 混合 rollout**（伪计数权重 α_cf 不变 0.3，仅 wm-gap 通过时启用） | 0.1 人周 |
| P-08''' JIC-Null-SPAC-WM 关节控制器 | B1''''''、F26 | 继承 P-08''；SPAC 意图采样升级为 HWM 行为 latent 先验（保留手工 GMM 为回退）；**新增躯干通道**：RELOCATE/TRACK 期 JIC 输出与 pivot 目标协同（全身雅可比 $J_{\rm wb}$） | 0.3 人周 |
| P-09'' Scene-Ont-Stage-WM 本体 | B3'''''' | 继承 P-09'；阶段后验融合 HWM 连续进度（代替纯离散分类边界）；失败预警作为组合切换的额外证据 | 0.2 人周 |
| P-10'' JOE-SPAC-WM 观测器组 | B5、B2'''''' | 继承 P-10'；新增**枢轴/行走冲击模式库**（已知扰动先验，降低 DOB 误报）；Q/R 继续由 VSEC 辨识参数生成 | 0.2 人周 |
| P-11' VSEC-WM 进化回路 | B3'''''' | 继承 P-11；新增职责：HWM 潜层的**在线偏差监控**（wm-gap 计算，无梯度校准——仅统计门控）；辨识参数继续三路同步 | 0.2 人周 |

**零等价回退链**（延长 SC2M-6）：HWM 门控失败/蒸馏超预算 → 关闭三路 advisory，退回 SC2M-6（手工 GMM + 物理反事实 + 离散阶段）；MOSA 围栏触发/评测规则疑义 → pivot≡0，退回 UniBot-V2 固定站姿；SLA-Ladder 断路器异常 → 固定 L0/L1 级别运行，退回静态回退链（SC2M-6）；VSEC 辨识发散 → 冻结仿真参数（同上轮）。

## 6. 风险表（继承 + 升级）

| 编号 | 继承 | 风险 | 缓解 | 回退 |
|---|---|---|---|---|
| R-T1–R-T21 | R-T1–R-T21 | 同 SC2M-6（含阶段后验模糊/SPAC 时延/辨识发散/反事实偏差/组合爆炸） | 继承缓解；R-T18 另得 SLA-Ladder 断路器自动仲裁；R-T20 另得 HWM 门控加强；R-T21 另得 HWM 行为 latent 替代手工模式 | 继承回退链 |
| R-T22 | **新** | **HWM OOD 三路放大偏差**：未见物品/人为干扰下潜空间 rollout 系统性偏差，同源污染意图先验+反事实+前瞻三路消费点 | **advisory-only**（HWM 不直接产生控制指令，仅调整权重/先验/预警）；三路**独立**门控与权重；wm-gap 滚动误差门控；单路失效不传染（命题 16） | 一键关闭 HWM，退回 SC2M-6 三路原始链路 |
| R-T23 | **新** | **MOSA 无人评测安全边界**：枢轴运动碰撞桌椅、越出允许区域、评测规则不允许自主移动（F30 未核实细则） | 几何围栏硬界 + 最小移动模式（默认 TRACK 微调、RELOCATE 需高置信可达性证据）+ 任务内移动预算 + **规则人工确认后再启用 RELOCATE**；规则未明时仅启用 TRACK 级微调 | pivot≡0 恒零（UniBot-V2 行为），功能完全等价回退 |
| R-T24 | **新** | **断路器抖动（flapping）**：延迟在承诺边界波动导致 L 级频繁切换、chunk 长度震荡、动作统计规律反被 F29 扣分 | 状态切换迟滞（open 需连续违约 k=3，恢复需 half-open 探测 2 次成功）+ 冷却时间 + 切换率上限 + 级间指令连续性插值 | 固定单级运行（L1），退回 SC2M-6 静态预算 |
| R-T25 | **新** | **HWM 训练数据不足/蒸馏失真**：32k 演示对 5 类泛化场景覆盖有限；轻量蒸馏版前瞻精度不足 | 与主干共享冻结视觉编码（增广数据效率）；仿真数据混合训练（域随机化）；蒸馏版只承担进度/失败预警（低精度容忍），行为 rollout 用大版（10Hz 环内异步） | 关闭蒸馏头，行为 rollout 大版降频（每 2-3 tick 一次） |
| R-T26 | **新** | **N 端口共享后端排队膨胀**：并发请求相互阻塞 → p99 破线 → F29 可信度受损（F28 Approach 2 的固有风险） | M/M/c 容量规划（按 p99 预算反推并发上限）+ 请求级超时 + 每端口会话隔离（reset/历史/账本读写按端口分片）+ 独立进程模式备选 | 退回 F28 Approach 1（每端口独立进程，N 副本显存换稳定） |

## 7. 本轮最大风险

**一句话**：HWM 的 **OOD 三路放大偏差（R-T22）**——世界模型的三路 advisory（意图先验/混合反事实/进度前瞻）共享同一个潜空间，一旦在未见干扰模式下产生系统性偏差，三路消费点会同源共振地错误加权和误预警（比上轮 R-T20 单通道污染影响面大三倍），且偏差在评测现场难以及时归因；唯一根本缓解是 advisory-only 架构（HWM 永远不直接产生控制指令）+ 三路独立门控，但这意味着 HWM 的全部收益都建立在「预测质量门控」这个单点之上——门控本身失准（wm-gap 阈值不当）时，要么浪费全部 HWM 收益（过严），要么放行污染（过松）。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V2-RL1 产物：SC2M-7（SERVE-WM / UniBot-V3）完整算法设计

## 1. 算法名称
**SERVE-WM**：**S**ervice-tiered **E**mbodied **R**easoning with **V**iew-independent whole-body control and hybrid **W**orld **M**odel（服务分层具身推理 × 全身枢轴控制 × 混合世界模型）；发布名 **UniBot-V3**（统一单模型系统第三个版本化交付）。
= SC2M-6 (TEMPO-SCOPE+ / UniBot-V2) 的三维增强：**SLA-Ladder**（服务蓝图可靠性骨架，服务设计）× **MOSA**（全身移动-操作状态机，移动底盘）× **HWM**（物理×学习混合世界模型，世界模型）；AFW+SRA 飞轮、LAX+CBF 预算早退、SCB-Sparse-Material-Stage 主干、E-Front-Stage/Scene-Ont-Stage/JOE-SPAC/VSEC 全部继承并升级。

## 2. 核心思想（五句）
1. **服务设计 → 延迟治理升级为评分资产**：官方明确「每步响应延迟及波动被记录、可能随结果公布」（F29），N 端口共享后端的并发与状态隔离是硬要求（F28）——把参赛系统按服务蓝图重构为「触点/后台/支持过程/基础设施」四层，触点级 SLA + 有状态断路器 + 四级单调降级阶梯，把上轮静态回退链升级为运行时自动仲裁（服务设计）；
2. **移动底盘 → 下身枢轴纳入操作闭环**：`action.pivot [7]` 与 `lower_body [15]` 是官方接口中至今无人消费的 7 维自由度（F26）——MOSA 六态状态机在可达性余距超限时生成枢轴目标扩展工作空间（挂杯/书架类高位任务，F25），枢轴冲击作为已知扰动模式预注入 JOE，几何围栏 + 移动预算 + pivot≡0 一键回退保证安全（移动底盘）；
3. **世界模型 → 三路预测的公共内核**：物理仿真只覆盖快变量，学习型潜空间覆盖慢变量（干扰物行为/传送带速度/任务进度）——HWM 的潜空间 rollout 同时喂给 SPAC 意图先验（替代手工 GMM）、VSEC 混合反事实（物理×语义）、HTD 连续进度 + chunk 失败预警（有步骤分回报，F23），训练用 32k 演示（F23/F25）离线完成、评测期冻结仅前向（世界模型）；
4. 早退判据、SRA 飞轮、预算感知、VLA 语言条件、Small-Shot 元学习、Role Consistency（五角色含 Planner）全部继承；HWM/MOSA/SLA-Ladder 均不改变主干参数集——HWM 离线训练冻结、MOSA 零参数、SLA-Ladder 零参数，评测全程记账合法；
5. 三者打包为 **UniBot-V3**：单一权重集合 + 阶段条件账本 + 仿真内核 + HWM 权重 + SLA 审计日志，版本门槛 = 合法性审计（参数集 + 仿真副本 + HWM hash 前后一致）+ 确定性模式 + 全链零等价回退（含 pivot≡0 与 HWM 关闭两把总闸）。

## 3. 形式化定义

### 定义 13（SLA-Ladder：服务蓝图可靠性骨架）【核心新增】
**服务蓝图四层**：触点层 $\mathcal C = \{\text{handshake}, \text{reset}, \text{get\_action}\}$（评测器直接接触，F28 接口）；后台层 = VLA 前向 / E-Front-Stage 锦标赛 / 检索；支持过程层 = VSEC 辨识 / HWM 校准 / 账本更新（异步）；基础设施层 = GPU / SPAC 仿真内核 / 网络端口（8765..8765+N−1）。
**SLA 描述符**：每触点 $c \in \mathcal C$：$(B_c^{\rm budget}, B_c^{p50}, B_c^{p99}, \text{degrade}_c)$，评测可信度代理指标：
$$\text{CV}_c = \frac{\text{EWMA}_\beta[\sigma_c]}{\text{EWMA}_\beta[\mu_c]},\qquad \text{Viol}_c(t) = \mathbb 1[t_{\rm resp} > B_c^{\rm budget}]$$
**断路器状态机**（每关键后台组件一个实例，如 SPAC/HWM/检索/锦标赛）：closed →（连续 $k=3$ 违约）→ open →（冷却 $T_{\rm cool}$）→ half-open →（2 次探测成功）→ closed；迟滞防抖 + 切换率上限 $f_{\rm sw}^{\max}$；切换时指令连续性保证：保持最后有效参考 + 线性插值，无跳变。
**四级单调降级阶梯**（全系统级，延迟严格递减、期望分数严格递减）：
| 级 | 触发 | 行为 |
|---|---|---|
| L0 | 正常（CV < θ_cv） | 全功能：chunk=8、SPAC 预测、HWM 三路、检索 |
| L1 | 触点接近预算（p99 裕度 < 20%） | 浅推理：早退深度 cap −2、chunk 8→4、HWM 降频（每 2 tick） |
| L2 | 断路器 open（任一组件） | 固定组合 = 后验 Top-1、跳过锦标赛与检索、chunk=2、SPAC→CBF-QP |
| L3 | 连续违约或安全事件 | EE 保持 + 夹爪保位 + CBF 兜底，等评测器推进 |
**容量规划**（F28 Approach 2 共享后端）：M/M/c 排队估计，并发上限 $c^\ast$ 由 $B^{p99}$ 反推；每端口会话隔离（reset/历史/账本读写按端口分片，互斥锁粒度 = 端口）。
**合法性**：零参数、纯运行时状态机；审计日志（每触点延迟直方图 + 断路器事件流）纳入版本交付。

### 定义 14（MOSA：全身移动-操作状态机）【核心新增】
**接口依据**：`action.pivot [7]`（每步必须返回的共享动作键）、`observation.state.lower_body [15]`（F26）。
**状态集合**：$\sigma_t \in \{\text{HOME}, \text{TRACK}, \text{RELOCATE}, \text{SETTLE}, \text{OPERATE}, \text{SAFE}\}$；HTD 阶段门控：阶段后验决定允许状态集（如 insert/装配阶段禁 RELOCATE；reach/approach 阶段允许全状态）。
**可达性检测**：EE 可达集近似 $\mathcal A(\sigma) = \{x : \|x - o_{\rm sh}(\sigma)\| \le r_{\rm arm} + \Delta_{\rm pivot}(u)\} \cap \text{锥}(方向)$；触发条件：目标点 $x_g$ 的余距
$$d_{\rm reach}(x_g, \sigma_t) = \min_{x \in \mathcal A(\sigma_t)} \|x - x_g\| > m_{\rm reach} \quad \Rightarrow \quad \text{RELOCATE}$$
**枢轴目标生成**：
$$u_{\rm pivot} = \arg\max_{u \in \mathcal U_{\rm fence}} \Big[ \underbrace{\Delta d_{\rm reach}(u)}_{\text{可达改善}} - \lambda_c \|\Delta \text{CoM}(u)\| - \lambda_s\, p_{\rm coll}^{\rm HWM}(u) \Big],\qquad |\Delta d_{\rm reach}| < \delta_{\min} \Rightarrow \text{不移动}$$
$\mathcal U_{\rm fence}$：几何围栏（桌面/桌腿/周边物体的 SFBC 距离场检查 + 枢轴角度硬界）；HWM 碰撞预测作为软约束（三路消费的第四路，同受门控）。
**SETTLE 判据**：末端振动能量 $\frac{1}{k}\sum_{i=1}^{k}\|\dot{\hat x}_{t-i}\|^2 < \epsilon_s$ 连续 $k=5$ 帧 → OPERATE；超时（$>1.5$ s）→ 降阻抗重试一次 → 仍失败回 TRACK。
**冲击模式预注入**：枢轴/移动的加速度剖面 $a_{\rm pivot}(t)$ 已知 → JOE 动量观测器的基线补偿 $\bar r \leftarrow \bar r + M(q) J^{-1} a_{\rm pivot}$（已知扰动，不算异常）。
**移动预算**：每任务回合 RELOCATE 次数 $\le 2$、单次枢轴幅度 $\le \Delta u_{\max}$、超预算冻结在 TRACK。
**零移动等价回退**：$u_{\rm pivot} \equiv 0$ 时动作序列与 UniBot-V2 完全一致（pivot 键照常返回零向量，合法）。

### 定义 15（HWM：物理×学习混合世界模型）【核心新增】
**双层结构**：
- 物理层：VSEC 辨识的可微仿真 $f_{\rm sim}(\hat\theta)$（快变量：关节/接触/摩擦，覆盖 <100ms）；
- 潜层：RSSM $h_t = f(h_{t-1}, z_{t-1}, a_{t-1})$，$z_t \sim q_\phi(z \mid h_t, e_t)$，观测嵌入 $e_t = \text{Enc}_{\rm frozen}(o_t)$（复用主干视觉编码器，冻结共享）；语言条件 $[e_t; l]$。
**训练目标**（离线，32k 演示 F23/F25 + 域随机化仿真数据混合）：
$$\mathcal L_{\rm WM} = \underbrace{\text{ELBO}(\text{重建} + \beta\,\text{KL})}_{\text{潜动力学}} + \lambda_\omega \underbrace{-\log p_\psi(\omega_{t+1:t+K} \mid h_t)}_{\text{干扰行为 rollout}} + \lambda_p\, \text{CE}(\text{连续进度}) + \lambda_f\, \text{BCE}(\text{chunk 失败})$$
干扰行为头 $\omega = \{(\Delta p_j, \Delta v_j)\}_{j=1}^{N_{\rm obs}}$（障碍物/传送带/人为干扰的位移速度分布）；进度头输出 $\hat s_{\rm prog} \in [0,1]^ {S_k}$（各阶段完成度，连续、替代离散边界检测）；失败头输出 $p_{\rm fail}(h_t, a_{\rm chunk})$（当前 chunk 若执行，任务失败概率）。
**四路消费（全部 advisory-only，各自独立门控）**：
1. **SPAC 意图先验**：手工 GMM → $p(\omega \mid h_t)$ rollout（保留 GMM 为门控失败回退）；
2. **VSEC 混合反事实**：物理回放 + 潜空间条件化（E-Front-Stage 伪计数 α_cf=0.3 不变，仅 wm-gap 通过时启用）；
3. **HTD 进度融合**：阶段后验 $\gamma_t(s) \propto p_{\rm head}(s_t) \cdot p_{\rm HWM}(\hat s_{\rm prog})$；失败预警 $p_{\rm fail} > \theta_f$ → 组合切换证据（步骤分回报，F23）；
4. **MOSA 软约束**：枢轴目标碰撞预测 $p_{\rm coll}^{\rm HWM}(u)$。
**OOD 门控**：滚动预测误差 EWMA $e_{\rm wm} = \text{EWMA}[\|e_{t+1} - \hat e_{t+1}\|]$；$e_{\rm wm} > \theta_{\rm wm}$ 时**四路独立降权** $w_r \leftarrow w_r \cdot \sigma\big((\theta_{\rm wm} - e_{\rm wm})/\tau_{\rm wm}\big)$（单路失效不传染）。
**推理期形态**：大版（行为 rollout，10Hz 环异步，~15ms/前瞻，每 2-3 tick 一次）；蒸馏轻量版（进度/失败头，10Hz 环内 ~4ms）；**参数冻结，仅前向**——合法性同 VSEC 记账原则。

### 定义 16（继承升级集）
- **SCB-Sparse-Material-Stage-GB**（P-04'''''）：主干/微专家/板内 Top-2 路由不变；路由键 $e_k$ 注入 **MOSA 状态嵌入 + 躯干位姿**（RELOCATE/SETTLE 期动作风格不同）；
- **E-Front-Stage-WM**（P-07'''）：账本 Ledger[k][i][s] 与锦标赛决策不变；反事实来源升级为 HWM 混合 rollout；
- **JIC-Null-SPAC-WM**（P-08'''）：SPAC 滚动预测 + CBF 兜底结构不变；意图采样升级；**新增全身通道**：RELOCATE/TRACK 期任务空间阻抗改用全身雅可比 $J_{\rm wb} = [\partial x_{\rm ee}/\partial(q_{\rm arm}, u_{\rm pivot})]$，枢轴与手臂协同避障；
- **Scene-Ont-Stage-WM**（P-09''）：场景聚类/阶段原型不变；阶段后验融合 HWM 进度（连续 × 离散双证据）；
- **JOE-SPAC-WM**（P-10''）：EKF/DOB 参数由 VSEC 同步不变；新增枢轴冲击模式库（已知扰动补偿，降低 FPR）；
- **VSEC-WM**（P-11'）：在线辨识三路同步不变；新增 HWM 偏差监控职责（wm-gap 统计，无梯度校准）。

## 4. 算法步骤

### 训练阶段（离线，评测前）
```python
# T1–T2 飞轮冷启动 + 联合训练（同 SC2M-6 T1–T2，含阶段头 L_stage）
# T3 场景×阶段分层材料板搜索 + 排行榜构建（同 SC2M-6 T3）
# T3.5 E-Front-Stage 账本初始化（同 SC2M-6 T3.5）
# T4 场景×阶段收缩阈值校准（同 SC2M-6 T4）
# T5 经验库构建（同 SC2M-6 T5）

# T6 HWM 训练【核心新增】
wm_data = mix(demos_32k, sim_rollouts_domain_randomized)        # F23/F25 + 域随机化
train_rssm(wm_data, frozen_encoder=trunk.visual_encoder,        # 视觉编码共享冻结
           heads=[recon, kl, behavior_rollout, progress, chunk_fail])
distill_light(wm_large, wm_light, heads=[progress, chunk_fail]) # 蒸馏轻量版进 10Hz 环
validate_wm_gap(wm, val_set, theta_wm)                          # 校准 OOD 门控阈值

# T7 MOSA 验证【核心新增】
calib_reach_set(A_sigma, demos_poses)                           # 可达集近似标定
fence_build(scene_sdf, pivot_bounds)                            # 几何围栏构建
chaos_drill_mosa(sim_env)  # 枢轴冲击注入 JOE 验证 FPR 不升；pivot=0 等价性回归测试

# T8 SLA-Ladder 部署【核心新增】
latency_budget_table = build_sla(C, B_p50, B_p99)               # 触点 SLA 表（F29）
mmcc_capacity_plan(B_p99, model_mem, N_ports)                   # F28 Approach 2 容量规划
chaos_drill_sla(fault_list=[gpu_preempt, net_jitter, oom, hwm_slow])

# T9 UniBot-V3 版本审计
audit_hash(params + sim_replica + hwm_weights)                  # 三 hash 一致
```

### 推理阶段（每 tick：策略环 10Hz + 关节环 1kHz + 异步支持层）

```python
# === 策略推理环 (10Hz) ===
def policy_tick(batch, N):
    sla = sla_ladder.current_level()          # L0/L1/L2/L3（断路器 + 延迟审计驱动）
    if sla == L3: return emit_hold_reference()            # EE 保持 + 夹爪保位
    lcap, chunk, hwm_rate, use_search = sla.degrade(lcap0, chunk0, hwm_rate0, True)

    for o, k, session in batch:                # session = 端口隔离会话（F28）
        l = clip_text_encoder(o.language)
        o_tilde = concat(o, l)

        # 1. MOSA 状态机【新】
        sigma = mosa_step(o_tilde, x_g, stage_posterior, move_budget)
        #   RELOCATE 触发时：u_pivot = argmax(可达改善 - CoM - HWM碰撞软约束)
        #   SETTLE 未通过 → 降低阻抗、暂缓精细动作

        # 2. CBF 裕度 + JOE 状态（含枢轴冲击补偿）
        h_cbf, F_avoid = compute_cbf(o_tilde, x_hat_joe, d_hat)

        # 3. HWM 前瞻（advisory，四路独立门控）【新】
        if tick % hwm_rate == 0 and wm_gate.pass_all():
            hwm_out = hwm_light.rollout(h_t, o_tilde, sigma)
            # → p_fail(chunk)（组合切换证据）、progress（阶段融合）、
        hwm_behavior = hwm_large.rollout_behavior(...) if hwm_gate.pass_behavior() else gmm_prior

        # 4. 场景×阶段后验（HWM 进度融合）+ 收缩 β
        p_s, p_u = scenario_stage_head(o_tilde, hwm_out.progress)
        beta = shrink(context_head(o_tilde, sigma_embed), scenario_stage_beta[s_hat][u_hat], lam)

        # 5. E-Front-Stage 组合选择（L2 级跳过：固定后验 Top-1）
        i_star = ucb_tournament_stage(ledger[k], beta, gamma_bar) if use_search else ledger[k].top1
        S_star, w_prior = material_board[k][i_star]

        # 6. 主干前向 + 早退（SLA 深度 cap）
        h, l = trunk(o_tilde, k, adapters=gated_mixture(k, o_tilde, S_star, w_prior, u_hat, sigma))
        while l < min(L, lcap):
            if min(q_l(l), q_succ_l(l)) >= tau[l][u_hat]: break
            h = block(l+1); l += 1

        # 7. 输出动作 chunk（含 pivot 通道）【新】
        x_d = head_pose(h)
        chunk_out = assemble_actions(x_d, u_pivot=sigma.pivot_target,
                                     chunk=chunk, k=i_star, sigma=sigma)
        shared_buffer.write(chunk_out, ...); emit_chunk(chunk_out)
        sla.audit('get_action', t_resp)        # 延迟审计（F29）

    # 8. 回合末：账本更新（HWM 混合反事实，门控）+ VSEC 辨识 + 断路器半开探测
    efront_update_with_counterfactual(ledger, source='hwm' if hwm_gate.pass_cf() else 'physics')
    vsec_trigger_identification(finished_episodes)
    circuit_breakers.half_open_probe()
```

```python
# === 关节控制环 (1kHz, SCHED_FIFO) ===
def joint_control_loop():
    while running:
        chunk, theta_hat, spac_ref = shared_buffer.read_latest()
        q, qd, tau_meas = robot.get_joint_state()
        ekf_step(...); dob_step(...)           # 含枢轴冲击模式补偿（P-10''）

        if mosa_state == RELOCATE:
            tau_cmd = whole_body_impedance(J_wb, u_pivot_traj, qd)   # 全身雅可比【新】
        elif mosa_state in (SETTLE, TRACK):
            tau_cmd = low_gain_impedance(x_ref, Kp_lo, Kd_hi)        # 低刚度等待稳定
        else:  # OPERATE —— SC2M-6 原链路
            spac_ref = spac_rollout(hwm_behavior, ...) if sla.allows_spac() else None
            tau_cmd = jic_null_spac(spac_ref, Kp_t, Kd_t) if spac_ref else cbf_qp_fallback()
        if h_cbf < eps_crit: tau_cmd = solve_cbf_qp(...)             # 兜底不变
        send_pivot_action(u_pivot); send_torque(tau_cmd)             # pivot 每步必发（F26）
        precise_sleep(1ms)
```

```python
# === 支持过程层（异步：VSEC / HWM 校准 / 断路器） ===
def support_worker():
    while running:
        ep = queue.get()
        theta = vsec_identify(ep)                       # L-BFGS-B（同 SC2M-6）
        vsec_publish(theta)                             # 三路同步（SPAC/JOE/E-Front）
        wm_gap_monitor.update(ep, hwm_large)            # 无梯度，仅统计门控
        sla_reports.flush()                             # 延迟直方图 + 断路器事件流审计
```

## 5. 复杂度分析

| 项 | 量级 | 说明 |
|---|---|---|
| 参数/显存 | 主干 P + ≈0.95M（V2 继承）+ **HWM 大版 ≈ 45M + 轻量版 ≈ 8M**；MOSA/SLA-Ladder **零参数** | 单实例服务 32 任务；轻量版常驻 10Hz 环，大版异步 |
| 训练 FLOPs/epoch | +20%（HWM 训练与主干共享编码器、不反向传播过主干） | HWM 独立优化器 |
| HWM 推理延迟 | 轻量版 ~4ms/前瞻（10Hz 环内，L0 级每 tick）；大版 ~15ms（异步，每 2-3 tick） | L1 降频、L2 关闭 |
| MOSA 开销 | 可达集检测 <0.5ms（预计算 SDF + 球锥近似）；状态机零开销 | RELOCATE 决策含 HWM 软约束查询 |
| SLA-Ladder 开销 | 延迟审计 EWMA O(1)；断路器 O(1)；审计日志 ~2MB/回合 | 零 GPU |
| 关节环（1kHz） | EKF/DOB 0.03ms + SPAC 0.4-0.7ms + JIC 0.3ms（不变）；RELOCATE 期全身阻抗 0.25ms（替代 SPAC，更轻） | 枢轴冲击补偿降低 DOB 误报 |
| N 端口部署 | 共享后端 M/M/c：p99 预算下并发上限 $c^\ast \approx 2$（8M 模型×N 副本 vs 共享+排队，按显存实测选定）；备选独立进程 N 副本（F28 Approach 1） | 会话隔离按端口分片 |
| 训练人力 | HWM 1.2 人周 + MOSA 0.6 + SLA 0.8 + 继承升级 0.9 ≈ 3.5 人周 | 评测演示自动分流，无新增标注 |
| 版本审计 | 三 hash（参数 + 仿真副本 + HWM 权重）+ SLA 审计日志 | UniBot-V3 交付物 |

## 6. 正确性论证（命题 + 论证 + 实测门）

- **命题 1–12（SC2M-6 全部继承）**：联合早退/SRA/分层验证/E-Front 一致性/JIC 解耦/刚度安全/阶段归因/SPAC 最优性/VSEC 收敛/反事实无偏/双环稳定/语言小样本角色——同上轮，实测门 E1'–E21' 继承。
- **命题 13（SLA 单调降级安全性）**：降级阶梯 $L_0 \to L_3$ 每级输出有界、每触点延迟期望严格递减（浅推理/短 chunk/跳过组件均单调缩减计算图）；断路器切换保持指令连续性（最后有效参考 + 插值），不产生力矩跳变，小增益条件保持（命题 11 不破坏）。实测门：E26 混沌演练下 L 级切换后无指令跳变（力矩突变量 < 5% 额定）、p99 达成率 ≥ 99%。
- **命题 14（MOSA 可达性单调改善与稳定过渡）**：枢轴目标定义使 $d_{\rm reach}$ 单调不增（argmax 改善项）；SETTLE 判据保证 OPERATE 初始振动能量 < ε_s，精细操作初始条件不劣于固定站姿（能量界等价）；冲击预注入使 DOB 残差 $\|r - \bar r\|$ 在枢轴期不超阈值（FPR 不升）。实测门：E25 可达改善 ≥ 15% 目标点、E29 枢轴期 DOB FPR ≤ 1.5%。
- **命题 15（HWM 门控无偏性）**：advisory 权重 $w_r \cdot \sigma((\theta_{\rm wm}-e_{\rm wm})/\tau_{\rm wm})$ 使四路消费各自等效于「在预测质量高时采纳、低时退回原始链路」；当 HWM 无偏时后验均值不偏（命题 10 推广），有偏时门控使污染权重随偏差单调衰减。实测门：E22 干扰轨迹 ADE/FDE 优于手工 GMM ≥ 25%；E24 混合反事实纠偏速度 ↑ ≥ 30% 且 sim-gap 超限时无退化。
- **命题 16（四路消费独立性）**：四路 advisory 使用独立门控变量与独立权重，任一路失效（门控关闭）时其余三路行为不变——污染不传染（构造性：门控函数各自独立计算）。实测门：E24 单路注入偏差后其余三路输出 KL 散度 < 0.05。
- **命题 17（端到端合法性）**：评测期参数集 + HWM 权重 + 仿真副本 hash 不变（HWM 冻结仅前向、MOSA/SLA 零参数、其余纯记账）——F16 合法性结论保持；pivot 键每步照常返回（F26 协议要求），pivot≡0 时动作序列与 UniBot-V2 逐位一致。实测门：E13 扩展（三 hash + 两模式分数差 ≤ 1%）+ E29 等价性回归（pivot=0 与 V2 输出逐位一致）。

## 7. 实验设计（E0'–E29，判定门）

| 编号 | 实验 | 目标 | 判定门 |
|---|---|---|---|
| E0' | 完整消融（SLA/MOSA/HWM/继承项） | 单独贡献度量 | 各组件单独开启均有正增益 |
| E1'–E21' | SC2M-6 全部继承门 | 同上轮 | 继承 |
| E22 | **HWM 干扰行为预测** | ConveyorSorting/人为干扰下轨迹预测 ADE/FDE vs 手工 GMM | ADE/FDE 优 ≥ 25%；未见干扰模式 ADE 退化 ≤ 40%（门控生效） |
| E23 | **SPAC-WM vs SPAC（手工意图）** | 非马尔可夫动态障碍避障 | 碰撞率 ≤ 0.5%（vs 1%）；完成率 ≥ 96% |
| E24 | **混合反事实 + 四路独立性** | E-Front 纠偏速度；单路偏差注入 | 纠偏回合数 ↓ ≥ 30%；单路污染不传染（KL < 0.05） |
| E25 | **MOSA 可达域扩展** | 高位/低位任务（HangCup/PlugInEthernet 类）SR 与可达改善 | 目标点可达改善 ≥ 15%；该类任务 SR + ≥ 6pp |
| E26 | **SLA-Ladder 混沌演练** | 故障注入（GPU 抢占/网络抖动/组件超时）下 SLA 达成与可信度代理指标 | p99 达成 ≥ 99%；延迟 CV ≤ 0.15；切换无指令跳变；L 级切换率 ≤ 0.5/min |
| E27 | **chunk 失败预警** | HWM 失败头的 precision/recall 与步骤分收益 | P ≥ 0.7 / R ≥ 0.6；预警触发换组合后步骤分 + ≥ 3% |
| E28 | **端到端 UniBot-V3 vs V2** | 官方加权分 | + ≥ 5%；任一单指标回退 ≤ 1pp |
| E29 | **MOSA 安全与等价性审计** | 枢轴越界/碰撞/预算遵守/pivot≡0 等价 | 越界 0 次；预算遵守 100%；pivot≡0 与 V2 输出逐位一致 |

## 8. 风险表与回退（继承 + 升级）

| 编号 | 继承 | 风险 | 缓解 | 回退 |
|---|---|---|---|---|
| R-T1–R-T21 | 同 SC2M-6 | 继承 | 继承；R-T18 另得 SLA 断路器；R-T20 另得 HWM 门控；R-T21 另得行为 latent | 继承回退链 |
| R-T22 | **新** | HWM OOD 三路放大偏差（同源共振） | advisory-only + 四路独立门控 + wm-gap 门控 + 命题 16 构造性独立 | 一键关闭 HWM → SC2M-6 原始三路链路 |
| R-T23 | **新** | MOSA 无人评测安全边界 / 规则未明（F30） | 几何围栏 + 最小移动模式 + 移动预算 + 规则人工确认后才启用 RELOCATE（未明时仅 TRACK 微调） | pivot≡0 → UniBot-V2 等价行为 |
| R-T24 | **新** | 断路器抖动（flapping）→ chunk 震荡反扣 F29 分 | 迟滞（k=3 违约 / 2 次探测）+ 冷却 + 切换率上限 + 级间插值 | 固定 L1 单级 → SC2M-6 静态预算 |
| R-T25 | **新** | HWM 训练数据不足 / 蒸馏失真 | 共享冻结编码器 + 仿真域随机化混合 + 蒸馏头只承担低精度容忍任务 | 大版降频（每 2-3 tick）/ 关闭蒸馏头 |
| R-T26 | **新** | N 端口共享后端排队膨胀破 p99（F28/F29） | M/M/c 容量规划 + 请求级超时 + 端口会话分片 | F28 Approach 1 独立进程 N 副本 |

## 9. 本轮最大风险

**一句话**：HWM 的 **OOD 三路放大偏差（R-T22）**——四路 advisory 共享同一潜空间，未见干扰模式下偏差同源共振、影响面是上轮单通道反事实的三倍，且评测现场难以实时归因；根本缓解只有 advisory-only 架构 + 四路独立门控这一单点机制，门控阈值（wm-gap）本身失准时要么过严浪费全部 HWM 收益、要么过松放行污染——因此 E22/E24 的门控校准实验必须先于任何端到端集成完成。
<!-- ARTIFACT:END -->