# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
### 第 1 轮灵感驱动研究记录（新循环启动；按任务要求整体覆盖旧 EFA-v11 记录）

**灵感词**：闭环控制、多轮对话、开源软件

**继承与修剪声明**：本文件上一版为旧循环第 10 轮的 EFA-v11（IP-517~521：SVP 契约流水线 / MMUF 不确定性代数 / SCMP 安全证书 / PPEV 物理探测闭环 / 七硬门体系）。本轮整体覆盖：EFA 体系的重武器（CBF 安全证书、PPEV 主动接触探测、MMUF 全链路协方差传播）依赖力/触觉传感与块内执行权，而本轮核实的 UniBot 标准接口恰恰不提供这些（无 F/T、无触觉、整块顺序执行 action chunk）。故仅保留其「证据化验证 + fail-closed 回退」的方法论内核，降维落地为「进度监视器 + 块间残差反馈 + 保守回退」；其余战术层全部修剪，从真实赛事接口重新出发。创新点编号启用新前缀 UB-1xx，避免与旧 IP-5xx 混淆。

**检索核实（2026-11-29，一手来源，详产物区 §0/§8）**：

1. **官网 unibot.unitree.com**：UniBot-V1 挑战赛 = 32 项真机桌面操作任务（抓取/放置/双手协调），32,000 演示样本、169 小时数据，按平均成功率 + 步骤分综合排序；每任务页展示「得分点（满分 100）Scoring Steps」→ 步骤分 = 逐段部分分。
2. **排行榜页截至检索日仍为「即将发布」** → 「榜首成功率<30%」目前是用户前提/社群信息，官方公开数据尚不可核验（已如实标注，不作为已证事实使用）。
3. **github unitreerobotics/unibot_submission**：完整 API 规范——4 路 RGB 相机（双高位 + 双腕）、双臂 7 关节位姿、双 EE 位姿、1 维 Dex1 夹爪开度、下半身 15 维、指令每回合固定一条；get_action 返回 action chunk，评测器整块顺序执行后才再次调用；逐步响应时延被记录并计入结果可信度；N 台真机需暴露 8765 起 N 个连续端口并保证并发与状态隔离。
4. **HF collection「UniBot-V1 Challenge Dataset」**：32 个 G1_Dex1_* 数据集（每集约 1k episodes，LeRobot v3.0，AV1 480×640@30fps，head 双目 + 双腕相机，Dex1 夹爪开度 5.5→0.0 开→合，apache-2.0），32 个任务名全部核实（HangCup … PourOutMedicine）。
5. **宇树自研开源家族**：UnifoLM-VLA-0（Qwen2.5-VL-7B 续训 + 动作头，340h 真机数据，LIBERO 均值 98.7，G1 十二类任务单策略 + 抗干扰验证）、UnifoLM-WMA-0（世界模型-动作框架：仿真引擎 + 策略增强双模式）、UnifoLM-VLM-Base 8B（2D/3D 接地、分割、轨迹、可供性头）、UnifoLM-WLA-1.0-Base（2026-09-28 更新，模型卡暂空）。
6. **歧义说明**：存在其他同名「UniBot」（LLM Bot 搭建平台、交易机器人等），但按用户给定 repo（unitreerobotics/unibot_submission）与数据集路径确认本循环所指为宇树赛事，按此展开。

**直觉与动机（三个灵感词 → 三条结构性洞见）**：

1. **闭环控制的真正约束在接口，不在算法**。细读 API 规范发现两条容易被忽视的硬约束：(a) 评测器把整个 action chunk 顺序执行完才再次调用 get_action——块内是纯开环，「闭环」只能设计在块的粒度上，T_a（action_chunk_size）就是闭环粒度旋钮；(b) 无任何力/触觉/速度传感，闭环信号只剩视觉与运动学。由此得出三个具体抓手：**可验证分块**（在不可逆动作——合爪、提起、下放——前注入近零速 dwell 观察步，把「感知时间」显式编入开环块，使下一次 get_action 拿到信息量最大的观测）；**块间残差反馈**（用 obs_delta_indices 免费堆叠 EE 位姿历史，把「上块期望末端轨迹 vs 实测末端位姿」的残差作为下一块的条件输入与故障信号）；**T_a-时延联合设计**（HangCup 约 187 帧/集≈6.2s，T_a=8 时每块约 267ms，若推理 300ms/块则 6s 任务纯推理即 +7s——时延既是时间成本又是可信度扣分项，小快模型反而可能是榜单优势）。

2. **多轮对话的对象不是裁判，是环境与自身**。接口每回合只给一条固定指令、reset 一次——「澄清式多轮」在协议上不存在。多轮的正确内化有二：**内部独白**（慢速 VLM 监督者每 K 块或事件触发时回看帧序列 + 自我记忆，产出结构化独白 {subgoal, progress, diagnose, mode}，驱动快速 VLA 执行者——层次化管理者-执行者把「多轮」变成架构）；**与环境对话**（每次 obs 都是环境的「回答」；人为干扰 = 环境突然插话，需要「冻结→重接地→续行」状态机，直接对位 5 类泛化场景中的人为干扰轴）。附带红利：挑战页逐任务列出得分点，多轮子目标分解天然与步骤分的逐段计分对齐——宁可稳拿下一段，不赌整段长程。

3. **开源软件是这条路的最短路径，而且宇树把路修好了一半**。赛事数据是 LeRobot v3.0（LeRobot 训练栈原生可读），宇树自家开源了同本体（G1）的 VLA-0 / WMA-0 / VLM-8B 与 110 项的 G1_Dex1 泛化数据集集合。合理打法不是从零造模型，而是「开源基线 + 自有闭环/多轮层 + 推理工程」：先 LeRobot 栈小模型微调 32k 演示摸清评测，再 UnifoLM-VLA-0 迁移 + Dex1 大集合共训补泛化轴，WMA-0 世界模型做视频域随机化（干扰物/背景/未见物品三轴合成增强）与候选块心理推演打分。推理工程（量化、KV 前缀复用、N 端口并发隔离）直接转化为榜单分数（时延均值与波动计入可信度）。

**创新点清单 v1（详产物区 §3）**：UB-101 可验证分块闭环；UB-102 抓持状态视觉微闭环（腕相机滑移检测→重抓）；UB-103 躯干/底盘位姿闭环（action.pivot 可达性）；UB-104 内部独白监督者（管理者-执行者分层多轮）；UB-105 干扰重接地状态机；UB-106 步骤分对齐的子目标规划；UB-107 开源基线栈 + 世界模型增强；UB-108 推理与部署工程。八点按「先工程后智能」分三批提交，清单将在后续轮次迭代修剪。

**本轮最大风险**：**闭环层的时间成本 vs 未知的计分时间结构**——dwell 观察步、重试、监督者调用都会拉长回合；若评测存在单回合时限或步骤分随时间衰减，闭环收益会被时间成本吃掉甚至为负。缓解：首次提交用最小可行组合（UB-107+108）摸清计分规则与回合时限，闭环层分批叠加并逐项验证净增益。

**一句话押注**：最值得押注 UB-101「可验证分块闭环」——零新增传感与数据成本、直击头部<30%成功率背后块内开环的滑落/放偏/碰撞失败模式、且两周内可用本地 stub 完成验证的首个高杠杆创新点。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot-V1 参赛创新研究 v1（第 1 轮：闭环控制 × 多轮对话 × 开源软件）

检索日期：2026-11-29。凡未标注「待核实」的均为一手来源直接核实；本产物区为创新点清单 v1，后续轮次在其上深化与修剪，不推倒重来。

## 0. 赛事情报核实表

| # | 事实 | 来源 | 状态 |
|---|---|---|---|
| F1 | UniBot-V1：32 项真机桌面操作任务（抓取/放置/双手协调），32,000 演示、169 小时；按平均成功率+步骤分综合排序；账号邮件申请、平台预约评测、选手本地部署 obs→action API、评测系统远程连真机测试、结果实时上榜单 | unibot.unitree.com（Home/Challenges 页），2026-11-29 | 已核实 |
| F2 | 每任务页含「得分点（满分 100）Scoring Steps」与示例 → 步骤分为逐段部分分 | 同上 challenges 页 | 已核实（各任务得分点明细需 JS 渲染，待人工补齐） |
| F3 | 公开排行榜截至检索日为「即将发布」，无数据；「榜首<30%」为用户前提/社群信息 | unibot.unitree.com/leaderboard.html | 官方未发布，待榜单公开核实 |
| F4 | 5 类泛化场景（位置/干扰物/背景/未见物品/人为干扰） | 用户前提；与官网「跨任务、跨物品、抗干扰的泛化操作」表述一致；规则正文在飞书文档 | 待核实（飞书 JS 渲染抓不到正文） |
| F5 | 提交接口完整规范：metadata（control_space/obs_delta_indices/image_resize/action_chunk_size/token）+ get_action(obs)→action chunk + reset()；token 双重校验；N 台真机随机顺序评测需暴露 8765..8765+N-1；逐步时延记录并计入可信度 | github.com/unitreerobotics/unibot_submission README | 已核实 |
| F6 | 数据：HF collection「UniBot-V1 Challenge Dataset」32 个 G1_Dex1_* 数据集，每个约 0.97k~1.53k episodes；LeRobot v3.0；AV1 480×640@30fps；4 相机（head_stereo L/R + wrist L/R）；Dex1 夹爪开度 5.5→0.0（开→合）；apache-2.0；HangCup 样例 1.04k 集/194,564 帧≈187 帧/集≈6.2s | huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset 及 G1_Dex1_HangCup 卡片 | 已核实 |
| F7 | 32 任务清单（=32 数据集名）：HangCup, ArrangePlates, ArrangeTestTubes, ZipUp, ColorArrangement, Unlock, DisconnectEthernet, ConveyorSorting, FruitCollection, FoldTowel, OrganizeBookshelf, FruitSorting, SpellRobot, OrganizePencilCase, OrganizeStationery, StackBowls, StoreCups, OrganizeTools, PackDoll, PackBag, PackPhone, StoreEarphones, StorePaddle, PaperCupStacking, PickOutBatteries, ToolboxStorage, PlugCharger, SyringeWaterTransfer, PlugInEthernet, PlacePhotoFrame, RemovePinnedNote, PourOutMedicine | 同 F6 | 已核实 |
| F8 | 宇树开源模型家族：UnifoLM-VLA-0（Qwen2.5-VL-7B 续训+动作头；约 340h 真机数据；LIBERO avg 98.7 超过 EO-1/π0.5/OpenVLA-OFT；G1 12 类任务单策略+抗干扰）；UnifoLM-WMA-0（世界模型双模式：仿真引擎+策略增强，Open-X 微调+宇树 5 开源数据集动作可控生成）；UnifoLM-VLM-Base 8B（2D/3D 接地、分割、轨迹预测、可供性，空间基准对标 Gemini-Robotics-ER 1.5 no-thinking）；UnifoLM-WLA-1.0-Base（2026-09-28 更新，卡文暂空） | unigen-x.github.io/unifolm-vla.github.io、unigen-x.github.io/unifolm-world-model-action.github.io、huggingface.co/unitreerobotics | 已核实 |
| F9 | 赛事于 2026-07-10 以「物理AI UniBot 世界挑战赛」名义启动 | 新浪财经/凤凰科技 2026-07-10 | 已核实 |
| F10 | UniBot 名称歧义：存在同名 LLM Bot 平台/交易工具；按用户给定 repo 与数据集路径确认指宇树赛事 | 综合 | 已澄清 |

## 1. 接口深读：八条对策略设计的硬约束（来源 F5/F6）

- **C1 整块执行、块内开环**：评测器按序执行完 T_a 步才再次调用 get_action。块内不可响应任何变化；「闭环粒度」=T_a，且 T_a 在 metadata 声明、返回形状必须匹配。
- **C2 语言固定、每回合 reset 一次**：observation.language 为每回合一条固定字符串（如 "move the block to the target position."）——协议上不存在追问/澄清轮次；「多轮」只能内化为策略内部状态（策略对象在回合内跨调用持久，reset 才清空）。
- **C3 传感面窄**：obs 可选键 = 4×RGB 480×640（左上/右上高位 + 双腕）、双臂 7 关节位、双 EE 位姿（base 系 xyz+rpy）、双夹爪开度（1 维）、下半身 15 维。**无 F/T、无触觉、无关节速度与力矩**。闭环可用信号 = 视觉 + 运动学 + 夹爪开度。
- **C4 obs_delta_indices = 免费记忆通道**：每个键可声明帧偏移列表（≤0、严格递增、缺帧首帧填充），同时决定传哪些键与历史堆叠深度——策略可免费获得任意键的短历史（如 EE 位姿 [-10,-5,-2,0]），是块间残差估计的原材料。
- **C5 时延即信用**：逐步响应时延及其波动被记录，组织方可能将其统计规律与结果一并展示 → 时延的均值与方差都是得分面。
- **C6 多机评测与并发**：N 台真机随机顺序评测，需暴露 8765 起 N 个连续端口；N 独立实例或共享后端+自研调度均可，但必须并发不互阻、每回合状态隔离。
- **C7 控制空间二选一 + pivot 自由度**：joint 或 ee 对整个提交统一；共享动作键含 action.left/right_gripper 与 action.pivot[7]（下半身/腰部目标；数据集中 pivot=vx,vy,angle_z,…,height）——躯干/底盘是常被忽视的合法输出。
- **C8 回合尺度**：以 HangCup 推算约 187 帧≈6.2s@30fps；若控制频率与数据一致，T_a=8 → 每块约 267ms，6s 任务≈23 块；推理 300ms/块则纯推理 +7s，超过任务本身时长。时延与 T_a 的联合设计直接决定回合墙钟。

## 2. 头部方案画像与瓶颈（推断 + 待核实）

榜单未公开（F3）。按「榜首<30%」的用户前提与同类赛事经验，画像：开源 VLA（OpenVLA-OFT/π0 系/RDT/UnifoLM-VLA-0 系）在 32k 演示上微调，T_a=8~32，推理 300ms~1s，块间少反馈或无反馈。瓶颈假设：

- **B1** 块内开环 → 滑落、碰撞、放偏、插头对不准不可恢复，是成功率主损（对应 C1）。
- **B2** 泛化轴掉点：未见物品/干扰物/背景 → 对 32 任务外观过拟合（仅 32 任务×~1k 集）。
- **B3** 人为干扰无恢复机制 → 一次性失败计零（对应 C2：无重试语言通道）。
- **B4** 长程任务（FoldTowel/PackBag/PlugCharger/ToolboxStorage）相位漂移、错误累积 → 步骤分丢弃。
- **B5** 推理慢/抖 → 回合超时 + 可信度打折（对应 C5/C8）。

（B1~B5 均为假设，待 Runs 页与榜单公开后以失败分布核实。）

## 3. 创新点清单 v1（UB-101~UB-108）

每点含：动机 / 与现有方案差异 / 技术可行性 / 所需资源 / 落地步骤 / 风险。

### UB-101 可验证分块闭环（Verifiable Chunking）★本轮押注
- **动机**：C1 使 VLA 在块内开环；滑落/放偏/碰撞多发生在合爪、提起、下放三个不可逆相位。在不可逆相位前注入 2~4 步近零速 dwell，则下一次观测（腕相机 + EE 位姿 + 夹爪开度）携带「合爪前/提起前」的关键确认信息，块间决策等价于带确认的闭环。
- **形式化**：块 b 的计划末端轨迹 P_b={p̂_t}（由策略输出的 ee 目标序列自推），实测 E_b={e_t}（C4 堆叠的 EE 历史）。残差 r_b = mean_t‖e_t − p̂_t‖_Σ，Σ 为演示残差协方差；r_b 超演示分布 99 分位 → 故障信号。dwell 的信息价值：合爪后「物-爪相对位姿」只有后续帧可观测，dwell≥k 帧把不可逆判定从开环猜测变为闭环确认。
- **差异**：现有 VLA chunk 是纯运动序列；本方案把「感知动作」显式编入动作块（主动感知的动作化），并以残差在块间条件化修正——无人利用「dwell=免费传感时间」这一接口性质。
- **可行性**：高。dwell=当前位姿微步进/零增量；残差=策略侧前向缓存自算；不需新传感，微调时在 dwell 段加保持增强即可适配。
- **资源**：1~2 GPU 日微调适配；无新增数据。
- **步骤**：①演示上按夹爪开合事件切出三不可逆相位；②chunk 模板 [接近→dwell→合爪→dwell→提起]；③微调 30% 概率 dwell 段保持；④example stub 验证形状/时延；⑤消融 dwell 位置与步数 {0,2,4}。
- **风险**：拉长回合（R1-1 主风险）；dwell 若被视为无进展影响步骤分计时——首提交实测。

### UB-102 抓持状态视觉微闭环（腕相机滑移检测→重抓）
- **动机**：无 F/T（C3）下滑落只能视觉检测：合爪后目标物在夹爪坐标系中的相对位姿漂移=滑移信号。检出→立即输出「放回-重接近-重合爪」恢复块。
- **差异**：现有方案滑落后通常继续执行导致整段失败；本方案把滑移变为块间可观测事件并触发结构化恢复，直攻 B1。
- **可行性**：中高。轻量跟踪（CoTracker/自训小 CNN）<10ms；训练信号可从演示自动挖掘（合爪后目标物消失/位移帧=负样本）。
- **资源**：0.5~1 GPU 日训检测器；推理占用可忽略。
- **步骤**：①自动挖掘成功抓持段做正样本；②训滑移分类器（2~4 帧腕图堆叠输入）；③每块后运行；④触发恢复块模板；⑤消融阈值。
- **风险**：合爪瞬间腕相机遮挡、桌面纹理误报 → 与夹爪开度+EE 位姿做多模态合取降误报。

### UB-103 躯干/底盘位姿闭环（action.pivot 可达性）
- **动机**：C7：pivot[7] 合法但多数 VLA 照抄当前值；远端物体（OrganizeBookshelf、PlacePhotoFrame）可达性不足时，腰转/躯干高度是「白捡」自由度。
- **差异**：现有方案基本忽略下半身；本方案在 IK 失败/肘伸直率超阈值时闭环调 pivot 再重求解。
- **可行性**：中。演示中 pivot 有变化样本可学；躯干移动有稳定性风险，评测是否允许位移未知。
- **资源**：复用演示数据；少量仿真验证。
- **步骤**：①统计演示 pivot 使用分布；②规则版（IK 失败→waist yaw ±15° 重试）；③有正增益再上学习版。
- **风险**：真机安全约束/被判异常动作 → 规则版小幅度先行。

### UB-104 内部独白监督者（管理者-执行者分层多轮）
- **动机**：C2 协议无对话轮次 → 多轮内化：慢速 VLM（UnifoLM-VLM-Base 8B 或其量化版）每 K 块或事件触发时回看最近帧+指令+自我记忆，输出结构化独白 {subgoal, progress, diagnose, mode}，驱动 VLA 执行者；记忆=策略内跨 get_action 持久状态。
- **差异**：端到端 VLA 无显式子目标与故障诊断；Inner Monologue 类方法依赖外部重指令，本方案完全内化并适配「语言固定」协议；与 Inner Monologue 的本质区别是「独白由管理者生成且经接地验证后下发」。
- **可行性**：中高。子目标标注由 UB-106 自动切段获得；VLM 用现成开源权重；每次 150~300ms，K≥4 摊销可接受。
- **资源**：1 张 24G 卡跑量化 VLM；可选微调 2~4 GPU 日。
- **步骤**：①定义独白 JSON schema；②K=8 周期 + 残差/滑移事件触发；③mode∈{continue,regrasp,reground,wait}；④wait=dwell 块（与 UB-101 协同）；⑤消融 K 与触发条件。
- **风险**：VLM 幻觉子目标 → 门控（子目标须过接地检测才下发）；时延叠加 → 量化+低频。

### UB-105 干扰重接地状态机（人为干扰轴专项）
- **动机**：人为干扰=环境「插话」。检测：块间场景一致性检查（manager 首帧标定目标物 bbox，廉价跟踪；不能被自身运动解释的位移→判干扰）。响应：freeze（dwell 块）→ reground（重检测、重分配子目标）→ continue。
- **差异**：现有方案对场景突变无检测无恢复；本方案给干扰显式「对话回合」处理流程，直接对位 5 类泛化场景之一（F4，待核实）。
- **可行性**：高（规则版）/中（学习版）；检测器工程量小；恢复由 UB-104 reground 模式承载。
- **资源**：工程为主；测试需自造扰动视频/仿真注入。
- **步骤**：①首帧标定场景对象；②每块后一致性跟踪；③状态机 {NORMAL→SUSPECT→FROZEN→REGROUND→NORMAL}；④本地扰动回放测试集；⑤真机版本默认低灵敏度档。
- **风险**：误报频繁冻结丢步骤分 → 冻结上限（≤2 次/回合）+ 保守阈值。

### UB-106 步骤分对齐的子目标规划（对齐每任务「得分点」）
- **动机**：F2：逐段计分 → 优化目标是期望步骤分而非整段成功率。多阶段任务中途失败时已完成相位应锁定收益；决策应选「边际步骤分/风险」最大者。
- **差异**：通用 VLA 以整段模仿学习训练、无计分结构意识；本方案从演示自动切相位（夹爪开合+物体位移事件→相位边界≈得分点代理），训 progress 头，在危险相位（放置/插入）自动降速加密确认。
- **可行性**：高。切相位纯离线；progress 头是小模型；各任务得分点明细需从官网 JS 页/规则文档补齐（已登记待办）。
- **资源**：1 GPU 日；浏览器渲染或人工转录 32 任务得分点。
- **步骤**：①32 任务演示自动切相位 + 人工抽查；②训帧级 phase/progress 分类头；③推理时 progress 回退=故障信号（与 UB-104 diagnose 共享）；④按得分点权重调危险相位 dwell 与速度。
- **风险**：得分点与演示相位不对齐 → 以实测提交结果回归校准。

### UB-107 开源基线栈 + 世界模型增强
- **动机**：F6/F8：数据是 LeRobot v3.0（LeRobot 训练栈原生可读），宇树开源同本体 VLA-0/WMA-0/VLM-8B 与 110 项 G1_Dex1 泛化数据——「开源起步 + 自有层」远快于从零训练。
- **差异**：多数参赛者大概率先做「32k 演示微调单模型」；本方案叠加两条泛化增强：(a) 共训 UnifoLM_G1_Dex1 110 集合（同本体同相机布局）补未见物品/背景轴；(b) WMA-0 做视频域随机化（对演示重渲染干扰物/背景/物品外观）与候选块心理推演打分（决策模式）。
- **可行性**：高（a 与 b 前半）/中（WMA-0 在线打分：视频生成慢，需蒸馏为轻量价值头或低频使用）。
- **资源**：7B 级 LoRA 微调约 8×A100×2~4 天（可减半）；世界模型增强另计 4~8 GPU 日；存储约 300GB。
- **步骤**：①LeRobot 栈 SmolVLA/π0 级基线复现 32 任务（第一提交）；②UnifoLM-VLA-0 LoRA 迁移 + Dex1 共训（比例 1:0.5 起步）；③WMA-0 在 challenge 数据微调→生成三轴变体回灌；④候选打分蒸馏为价值头。
- **风险**：共训分布冲突拉低 32 任务拟合 → 采样比例与任务词表隔离；WMA-0 域差 → 合成:真实≤1:1 课程化。

### UB-108 推理与部署工程（时延=得分面）
- **动机**：C5/C6/C8：时延均值与波动计入可信度；N 端口并发与状态隔离是硬工程；回合时间预算被推理吃掉。
- **差异**：多数队伍把推理当黑盒；本方案把它当可优化得分项：FP8/AWQ 量化、KV 前缀复用（固定指令+系统前缀）、骨干与动作头解耦（骨干低频、动作头高频插值）、speculative decoding、每端口独立进程+共享只读权重、watchdog 与降级热备。
- **可行性**：高，纯工程。
- **资源**：部署机 ≥N×24G 显存（N 待官方公布）；3~5 人日。
- **步骤**：①压测单块时延（目标 p50<150ms、p99<300ms）；②量化消融（fp16/fp8/awq 成功率差）；③端口架构按 N≤8 弹性设计；④异常恢复（ws 断线重连；超时降级到缓存安全停驻块——注意不得违反协议，本地 run_client 全量校验）；⑤时延遥测自检脚本随提交包交付。
- **风险**：量化掉点 → 成功率-时延帕累托选点；官方 N 未公布 → 弹性架构+压测。

## 4. 主打组合 CLMD-1（Closed-Loop Multi-turn Dialogue stack, v1）

分层：L0 执行者 = UB-107 微调 VLA（先 SmolVLA 级后 UnifoLM-VLA-0），T_a=4（闭环粒度与时延折中，消融定）；L1 块间闭环 = UB-101 dwell 模板 + EE 残差条件化 + UB-102 滑移恢复；L2 管理者 = UB-104 VLM 监督者（K=8+事件触发）+ UB-105 状态机 + UB-106 progress 头；L3 工程底座 = UB-108。

```python
class CLMD1Policy:
    def __init__(self):
        self.vla = load_vla_quantized()            # UB-107/108
        self.manager = VLMManager(interval=8)      # UB-104
        self.slip = SlipDetector()                 # UB-102
        self.sm = StateMachine()                   # UB-105
        self.mem = EpisodeMemory()                 # 跨调用持久, reset() 清空

    def reset(self):
        self.mem.clear(); self.sm.reset(); self.manager.reset()

    def get_action(self, obs):
        self.mem.update(obs)                       # EE 残差 / 夹爪开度 / 帧缓存
        if self.sm.disturbance_suspected(self.mem):          # UB-105
            self.sm.to_frozen()
        m = self.manager.maybe_step(obs, self.mem, self.sm)  # UB-104 独白
        if m.mode == 'wait':    return dwell_chunk(obs, 4)   # UB-101
        if m.mode == 'regrasp': return recover_chunk(self.mem)
        if m.mode == 'reground':
            self.mem.reground(m.targets); self.sm.to_normal()
        chunk = self.vla.act(obs, self.mem.residual, m.subgoal)
        return self.sm.guard(chunk, self.mem)      # 安全裁剪 + 异常降级停驻
```

dwell 块模板：`[approach Δ,Δ,Δ, dwell×3(当前位姿±1e-3), close, dwell×3, lift, ...]`——保证下一次 get_action 前有 ≥3 帧合爪后观测。fail-closed 回退（继承旧 EFA 内核）：滑移→恢复块；残差超界→manager 诊断；干扰→冻结重接地；管理者失效→continue-only 纯执行者模式。

## 5. 训练与数据管线（四阶段）

- **阶段 0（第 1~2 周）**：LeRobot 栈基线（SmolVLA/π0 级）在 32 任务 32k 集微调；example stub 联调；**首次提交**（摸计分/时限/基线分）。
- **阶段 1（第 3~5 周）**：UB-106 相位切分+progress 头；UB-101 dwell 适配微调；UB-102 滑移检测器；**第二次提交**（+闭环层）。
- **阶段 2（第 6~9 周）**：UnifoLM-VLA-0 LoRA + Dex1-110 共训；UB-104 管理者接入；UB-105 状态机；**第三次提交**。
- **阶段 3（持续）**：WMA-0 域随机化数据回灌 + 价值头蒸馏；UB-103 pivot 规则版试验；自举数据（须先确认 Runs 轨迹权属，见 R1-8）。

## 6. 实验设计

- **本地仿真**：MuJoCo/Isaac 复刻 3 个代理任务（pick-place / stack-bowls / peg-insert 分别代理抓放、堆叠、插头），注入五轴扰动（位置随机化/干扰物/背景替换/新物品/人为拖拽）。
- **消融矩阵**：T_a∈{1,2,4,8}；dwell∈{0,2,4}步；残差条件化 on/off；管理者 K∈{off,4,8,16}；滑移检测 on/off；量化 {fp16,fp8,awq}。
- **指标**：整段成功率、期望步骤分、每回合块数与墙钟、推理 p50/p99、滑移检出率/误报率、干扰恢复率（恢复成功/受扰次数）、平均重抓次数。
- **提交计划**：第 1 次 = UB-107+108 最小可行；第 2 次 = +UB-101/102/106；第 3 次 = +UB-104/105（按前两次实测的计分与时间预算调整）。
- **假设**：H1 dwell+残差使代理任务成功率 +8~15pt；H2 滑移恢复使「抓住即失败」型回合减半；H3 管理者使长程任务步骤分 +10~20%；H4 干扰恢复率 ≥60%（基线≈0）；H5 p99 时延 <300ms 且方差可接受。

## 7. 风险表（R1-1~R1-8）

| 编号 | 风险 | 缓解 |
|---|---|---|
| R1-1 | dwell/重试/管理者拉长回合；若存在回合时限或步骤分时间衰减，闭环净收益为负 | 首提交摸底计分与时限；dwell 只放不可逆相位前；管理者事件触发为主 |
| R1-2 | chunk 形状/键与 metadata 不一致被评测器拒绝 | 全部经 run_client 逐项校验后再提交 |
| R1-3 | 管理者 VLM 幻觉子目标带偏执行者 | 子目标须过接地检测；异常时回退 continue-only 模式 |
| R1-4 | 量化掉点 | 成功率-时延帕累托选点；关键路径保留 fp16 |
| R1-5 | 世界模型合成数据域差 | 合成:真实≤1:1 课程化；仅用于泛化轴不用于核心动作分布 |
| R1-6 | N 端口并发 OOM/阻塞 | 每端口独立进程 + 显存预算表；MIG 或多卡；按 N=8 压测 |
| R1-7 | joint/ee 控制空间选择失配 | 两版各自微调，本地对比后单选提交 |
| R1-8 | 自举数据（Runs 轨迹）权属与规则限制 | 使用前向组委会确认；不确认则仅用本地数据 |

**本轮最大风险**：R1-1——闭环层的时间成本 vs 未知的计分时间结构。

## 8. 来源列表（检索日期均为 2026-11-29）

1. UniBot 官网 首页/挑战赛页/排行榜页：https://unibot.unitree.com（index/challenges/leaderboard.html）
2. 提交模板与接口规范：https://github.com/unitreerobotics/unibot_submission（README）
3. 数据集集合：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ；样例卡片：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup
4. UnifoLM-VLA-0 项目页：https://unigen-x.github.io/unifolm-vla.github.io/ ；代码：https://github.com/unitreerobotics/unifolm-vla
5. UnifoLM-WMA-0 项目页：https://unigen-x.github.io/unifolm-world-model-action.github.io/ ；代码：https://github.com/unitreerobotics/unifolm-world-model-action
6. 宇树 HF 组织（模型/数据集总览）：https://huggingface.co/unitreerobotics
7. 赛事启动报道（2026-07-10）：新浪财经 https://finance.sina.com.cn/tech/it/2026-07-10/doc-inihinfx8458209.shtml ；凤凰网科技同日电讯（news.qq.com/rain/a/20260710A09S2Q00）
8. 规则文档（飞书，JS 渲染未能抓取正文，待人工阅读）：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh （中文版）/ Uz7OdFBcDoqP1dxgH62cHW1CnMh（英文版）

**一句话押注**：最值得押注 UB-101「可验证分块闭环」——零新增传感与数据成本、直击头部<30%成功率背后块内开环的滑落/放偏/碰撞失败模式、两周内可用本地 stub 完成验证的首个高杠杆创新点。
<!-- ARTIFACT:END -->