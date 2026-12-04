# 玄 · 

> 本文件由 xuen 维护：「想法区」「产物区」跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-B16（UniBot-V1 挑战赛 · G1 桌面泛化操作）· 灵感循环轮 1（对齐轮）

**本轮随机灵感词**：可重构机构、文化适应性、传感器融合

## 0. 赛事核实与战略再定位

### 0.1 检索事实底座（检索日期均为 2026-12-04）

| # | 事实 | 来源 | 备注 |
|---|---|---|---|
| F1 | UniBot-V1 挑战赛：32 项真实桌面任务（抓取/放置/双手协调），32000 演示样本，169 小时数据，G1 平台 | unibot.unitree.com 首页/challenges 页 | 与任务描述一致，确认为宇树赛事 |
| F2 | 官方榜单页显示「即将发布 Coming Soon」；DDG/Bing 检索未获公开头部成绩 | leaderboard.html；两轮搜索 | **「榜首<30%」无法在线核实**，按用户口径处理并标注 |
| F3 | 评测观测目录：4 路 RGB（cam_left/right_high=头部双目、cam_left/right_wrist）+ 双臂 7 关节 + EE 位姿 6 维 + 夹爪开度 1 维 + lower_body 15 维 + 语言指令字符串；**无深度、无力/触觉、无电流** | github unitreerobotics/unibot_submission §2 | 「贫传感器」配置是本轮最重要的公开约束 |
| F4 | 评测记录每步响应延迟及其波动、返回动作统计规律，用于结果可信度评估，可能与成绩一并展示 | 同上 §6 | 延迟稳定性是**显式评分维度** |
| F5 | control_space joint/ee 互斥（metadata 全局声明）；action_chunk_size≥1，chunk 依序执行完才再次调用 get_action | 同上 §1/§3 | 闭环率由 chunk 大小决定 |
| F6 | 评测时 N 台机器人随机顺序，需暴露 8765 起 N 个连续端口；共享单模型时须自行处理并发与逐回合状态隔离 | 同上 §5 | 旧主线「并发推理」直接命中 |
| F7 | 数据集为 32 个 LeRobot v3.0 数据集（unitreerobotics/G1_Dex1_*），每任务约 1000 episodes，AV1 480×640@30fps 4 相机 | HF collection 页 | 训练数据与评测观测同构 |
| F8 | 数据集卡片证实：head_stereo_left/right 为**已校正立体对**；state_d435 存在（头部 D435 硬件存在，但评测 API 只发 RGB）；Dex1 夹爪开度连续 5.5→0（open→close）；action 含 pivot[7] 下身 | HF G1_Dex1_HangCup 卡片 | 双目深度可**纯软件重建**，合规 |
| F9 | 每任务有「得分点（满分 100）Scoring Steps」分步评分结构；参赛流程为注册→提交模型→预约时段→评测系统自动连真机→成功率与步骤分自动计算上榜 | challenges.html | 任务级 info.json 被防站墙拦截，得分点明细未获取 |
| F10 | 规则手册在飞书（scnhkkqlu12w.feishu.cn/docx/...），JS 渲染无法抓取正文 | challenges.html 链接 | 泛化场景 5 类的官方措辞待后续轮次补核 |

### 0.2 战略再定位（为什么不对标头部方案）

F2 表明头部方案细节公开不可得。继续围绕「榜首怎么做」做文章是空中楼阁。但 F3-F6 是**公开且确定**的，评测机制本身已推出四个瓶颈：①单模型通才约束下 32 任务平均成功率被长尾任务拖累（偏科即出局）；②步骤分激励「快而稳」；③延迟波动直接进可信度审查；④贫观测配置下，抓-放失败与滑落没有任何触觉兜底。本轮全部创新围绕这四点展开。

## 1. 修剪记录（先做减法：Iter3 遗产在赛事形态下的处置）

赛事形态三个硬约束：**无人协作在环**（远程自动评测）、**reset() 清回合态**（逐回合隔离是明文要求）、**真机时段稀缺**（预约制）。据此处置：

| 模块（Iter3） | 处置 | 理由 |
|---|---|---|
| IP-B1612 表情感知门控 | **剪除** | 评测无协作对象；干扰者非协作方，读其表情既无收益又有隐私/伦理风险 |
| IP-B1611 LLM 实时反馈解析 | **剪除在线形态** | 评测中唯一语言是 episode 指令（observation.language，逐回合固定）；保留其「指令多样性」思想，转入 IP-B1616 |
| IP-B1610 在线 do-探针 | **降级为离线因果审计** | 真机时段稀缺，在线干预不经济；训练前对 32k episodes 做混杂审计（相关性≠因果），成本为零 |
| IP-B1609 v3 因果记忆（跨回合学习） | **收编** | 跨回合记忆有可信度审查风险且任务随机分配价值有限；其「失败检测→恢复」内核并入 IP-B1614 的回合内使用 |
| 并发推理/延迟预算主线 | **保留并升格为主线 IP-B1613** | 直接命中 F4/F6：延迟稳定性是显式评分维度，N 端口部署是明文要求 |
| DecGraspPlannerV2 不确定性抓取 | **保留，并入 IP-B1614** | 伪触觉为其提供其设计时就缺的接触证据 |

## 2. 三个灵感词的映射（直觉）

### 2.1 传感器融合 → 贫观测下的伪触觉栈（最大机会）

评测只给 RGB+本体（F3），而 32 任务中杯/碗/盘/瓶类易滑物体密集。市面 VLA 在无触觉时对「抓没抓住、是否在滑、压没压翻」全靠端到端隐式估计。创新：**把融合做在信号层而非特征层**——头部双目（F8 证实为校正立体对）在线重建稀疏深度；指令-状态残差（EE 目标 vs 实际、夹爪指令 vs 开度）构成伪力觉；腕部相机帧间光流+夹爪状态构成滑移检测。三路证据全部来自评测免费发放的信号，零硬件改动、完全合规，输出接触置信度/滑移风险/深度不确定度三个标量级证据，馈给抓取规划与失败检测。

### 2.2 可重构机构 → 「软机构」三层重构

硬件机构不可改（统一评测机器人），但「机构可重构」可严格转译为三个算法自由度：**(a) 控制构型**：joint/ee 互斥下，在选定空间内做任务条件化约束整形（EE 空间任务轴虚拟导轨、关节空间限幅）——等效于运行时可变的运动学机构；**(b) 端构型**：Dex1 开度是全系统唯一连续可编程机构自由度（F8：5.5→0），预开度剖面+闭合速率轨迹本身就是「可编程夹具」；**(c) 双手角色构型**：主手/夹具手/包抄构型的角色分配（syring_water、zip_up、plug_in_ethernet 等任务双手角色本质不同）。32 任务按 affordance 聚成构型族，一个路由器+共享骨干满足「单模型通才」约束（F1）。

### 2.3 文化适应性 → 人为干扰=人因行为分布覆盖度

赛事评的不是文化，是 5 类泛化场景中的「人为干扰」（任务描述+F10）。文化差异在评测中的可操作形态是**人因行为分布**：干扰者的接近距离、速度、打断时机、肢体幅度、指令表达风格（口语/指代/中英混杂）的分布差异。训练侧做参数化人因分布增强（干扰行为模板+参数随机化+指令改写），策略侧做干扰感知调度（检测→分类→保守恢复）。转译声明：文化适应性被严格操作化为「人因分布覆盖度」，可测、可控、与评分直接挂钩。

## 3. 新主线直觉与动机

### 3.1 IP-B1613：延迟确定性服务层（Latency-Deterministic Serving）

直觉：F4 让「每步延迟的均值与方差」进入可信度审查，F6 让 N 端口并发成为部署前提。chunk 大小 T_a 决定重规划周期 T_a·h（h=33ms@30fps），即每次 get_action 的延迟预算；T_a 大→延迟风险小但开环偏移大（成功率受损），T_a 小→闭环好但延迟违约概率升。给出 T_a 的显式折中公式而非拍脑袋。服务层：N 端口共享单模型（显存 1/N），逐回合状态按连接隔离，全链路固定预算调度（图像解码→推理→后处理），延迟抖动来源逐项消除（预解码、常驻显存、无 GC 抖动的推理路径）。

### 3.2 IP-B1614：立体-本体伪触觉感知栈（StereoProprioStack）

直觉见 2.1。关键纪律：**所有证据计算必须活在 chunk 预算内**——立体匹配只算目标 ROI 内稀疏点（≤1/8 分辨率），残差是纯 CPU 减法，光流只在腕部 ROI。失败检测触发回合内恢复（重抓/换构型），不跨回合。动机：把「成功率的最大损失源」（抓-放-滑）从端到端黑箱变为显式证据驱动，这正是无触觉平台与有触觉平台之间的可软件化差距。

### 3.3 IP-B1615：任务条件化软机构库（ReconfigSoftMechanism）

直觉见 2.2。路由器 L(指令 embedding, 视觉场景) → 构型族 k*，族内轻量适配（LoRA/前缀）+共享骨干；开度剖面 g_o 由族参数化；双手角色 ρ ∈ {主手, 夹具手, 包抄}。兜底：路由置信度低时退回通用 pick-place 构型。动机：32 任务平均分的分母惩罚偏科——构型族让每个任务族拿到「像专用机」的行为先验，同时保持单模型合规。

### 3.4 IP-B1616：人因多样性引擎（HumanFactorDiversity）

直觉见 2.3。训练侧：干扰行为模板库（接近/挥手/推挤/遮挡/拿走目标物）× 参数分布（距离、速度、相位、幅度）合成增强；指令改写（同义、口语化、指代变体、双语混排）对齐语言多样性。策略侧：干扰指示 d_t（视觉显著变化∧目标区域遮挡）→ 检测后动作缩放/短时冻结，恢复策略按干扰类型分流。动机：人为干扰是 5 类泛化中唯一「分布外的是人而非物」的场景，数据增强是最便宜的覆盖度来源。

### 一句话动机

把三个灵感词全部压进评测机制的四个瓶颈里：伪触觉攻成功率、软机构攻任务均衡、延迟服务攻步骤分与可信度、人因分布攻干扰泛化——每条都有公开事实背书，不依赖无法核实的榜单情报。

## 4. 风险表（新主线级，模块级见产物区）

| 编号 | 风险 | 缓解 |
|---|---|---|
| R-C1 | 伪触觉误检引发误重试，反噬成功率与步骤分 | CUSUM 低误报率设计+残差/视觉双证据与门；离线回放先校准 |
| R-C2 | 立体匹配延迟抖动破坏延迟确定性 | 稀疏点预算+固定算子形态+超时降级单目 |
| R-C3 | 构型路由错分导致行为突变 | 置信度门控+通用构型兜底+路由混淆矩阵离线评估 |
| R-C4 | 共享后端状态串扰（F6 明文警告） | 逐连接状态字典+端口-回合绑定单测+并发压测 |
| R-C5 | 人因增强分布与真实干扰失配 | 参数网格覆盖度评估+保守恢复兜底（增强只影响训练分布） |
| R-C6 | 榜单信息缺失导致方向误判 | 所有创新绑定公开评测机制而非榜单传闻；榜单发布后立即校准 |

## 5. 实验设计（三线）

- **E1 离线回放**：32 个 LeRobot 数据集上回放 episodes，构造接触/滑移伪标签（开度-位移一致性+人工标注子集 500 段），测伪触觉三证据的检测 AUC 与误报率。
- **E2 仿真 A/B**：G1 桌面仿真（Isaac/MuJoCo）注入干扰与未见物体，测软机构库路由准确率、干扰调度对成功率的净效应、chunk 大小 T_a 扫描验证延迟-闭环折中公式。
- **E3 接口压测**：example_env/run_client 多客户端并发 N=3 端口共享后端，测 p50/p99 延迟、方差、状态隔离正确性（F6 场景完整复现）。

## 6. 创新点清单状态（持续迭代表，本轮：剪 2、降级 1、收编 1、升格 1、新增 4）

| 点 | 动机 | 与现有差异 | 可行性 | 资源 | 落地步骤 | 风险 | 状态 |
|---|---|---|---|---|---|---|---|
| IP-B1613 延迟确定性服务层 | F4/F6：延迟稳定性是显式评分维度 | 从「模型快」到「延迟分布确定+N端口共享」 | 高 | 0.5 人日+1 GPU | ①共享后端 ②状态隔离 ③预算调度 | R-C4 | **升格·主线** |
| IP-B1614 立体-本体伪触觉栈 | F3：无触觉平台的抓-滑失分 | 从「端到端隐式估计」到「信号层三路显式证据」 | 中-高 | 2 GPU 8h | ①稀疏立体 ②残差伪力觉 ③滑移光流 ④CUSUM | R-C1/R-C2 | **新增·主线** |
| IP-B1615 任务条件化软机构库 | 32 任务平均分惩罚偏科 | 从「一个策略硬吃全任务」到「构型族+路由+兜底」 | 中 | 2 GPU 10h | ①affordance 聚族 ②路由器 ③开度剖面 ④双手角色 | R-C3 | **新增·主线** |
| IP-B1616 人因多样性引擎 | 人为干扰=人因分布覆盖度 | 从「被动鲁棒」到「分布增强+干扰感知调度」 | 中 | 1.5 GPU 6h | ①干扰模板库 ②参数化增强 ③指令改写 ④干扰调度 | R-C5 | **新增·主线** |
| IP-B1610 因果审计（离线版） | 训练前混杂检测成本为零 | 从「在线 do-探针」到「离线因果审计」 | 高 | 0.5 GPU 2h | ①混杂探测 ②数据清洗建议 | 继承 R-B1610 | **降级·保留** |
| IP-B1609 失败恢复内核 | 回合内重试价值 | 跨回合记忆→回合内恢复 | 高 | 0.3 人日 | 并入 1614 | - | **收编** |
| IP-B1611/1612 | - | - | - | - | - | - | **剪除**（理由见 §1） |
| DecGraspPlannerV2 | 不确定性抓取 | 由伪触觉供证据 | 高 | 0.5 人日 | 并入 1614 | 继承 | **保留·并入** |

## 7. 来源清单（检索日期 2026-12-04）

1. UniBot 官网首页（任务规模/愿景）: https://unibot.unitree.com
2. Challenges 页（32 任务 slug 清单/得分点结构/参赛流程）: https://unibot.unitree.com/challenges.html
3. Leaderboard 页（榜单 Coming Soon）: https://unibot.unitree.com/leaderboard.html
4. 提交模板仓库（接口/观测/动作/端口/可信度条款）: https://github.com/unitreerobotics/unibot_submission
5. HF Collection（32 个 LeRobot 数据集）: https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
6. G1_Dex1_HangCup 数据集卡片（校正立体对/state_d435/Dex1 开度/pivot）: https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup
7. 参赛规则手册（JS 渲染未抓取正文，待补）: https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh
8. 「榜首<30%」：用户提供口径，公开渠道截至检索日未能核实（见 F2）
9. 继承 Iter2/3 来源（GraspNet/主动学习/记忆/CUSUM 前置文献等）

## 8. 本轮最大风险（一句话）

最大风险：伪触觉证据栈的误检与立体匹配的延迟抖动叠加——在延迟被记入可信度审查（F4）的赛制下，一个「为了多抓 2% 成功率而引入延迟方差」的感知模块可能整体上净亏分。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-B16-C1 产物：UniBot-V1 贫观测参赛系统方案（UB-P-LPS：Latency-deterministic Pseudo-haptic Soft-mechanism system）

> 承接 UB-B16-Iter3。本轮修剪：IP-B1611/1612 剪除、IP-B1610 降级离线、IP-B1609 收编为回合内失败恢复。新增主线：IP-B1613 延迟确定性服务层 / IP-B1614 立体-本体伪触觉栈 / IP-B1615 任务条件化软机构库 / IP-B1616 人因多样性引擎（训练侧）。全部设计以 2026-12-04 检索的公开评测机制（GitHub 接口规范 §1-§6）为约束基准。

## 0. 事实底座（检索日期 2026-12-04）

| # | 事实 | 来源 |
|---|---|---|
| F1 | 32 任务/32000 eps/169h，G1+Dex1，抓取/放置/双手协调 | unibot.unitree.com |
| F2 | 榜单 Coming Soon；「榜首<30%」为用户口径，未能在线核实 | leaderboard.html + 检索 |
| F3 | 观测=4×RGB（头部双目+双腕）+双臂7关节+EE6维+夹爪1维+下身15维+指令字符串；无深度/力/触觉/电流 | unibot_submission §2 |
| F4 | 每步响应延迟及波动、动作统计规律被记录并计入可信度，可能与成绩一并展示 | unibot_submission §6 |
| F5 | control_space joint/ee 互斥；action_chunk_size≥1，chunk 执行完才再次调用 | unibot_submission §1/§3 |
| F6 | N 台机器人随机顺序，8765 起 N 连续端口；共享模型须自处理并发+状态隔离 | unibot_submission §5 |
| F7 | 32 个 LeRobot v3.0 数据集，AV1 480×640@30fps 4 相机 | HF collection |
| F8 | head_stereo_left/right 为校正立体对；state_d435 存在但评测不发深度；Dex1 开度连续 5.5→0；action 含 pivot[7] | G1_Dex1_HangCup 卡片 |
| F9 | 每任务「得分点（满分100）Scoring Steps」分步评分；成功率+步骤分自动计算 | challenges.html |
| F10 | 规则手册在飞书，正文未抓取；5 类泛化场景细节待补核 | challenges.html 链接 |

**评测形态→设计约束直译表**：

| 评测事实 | 设计约束 | 对应模块 |
|---|---|---|
| F3 贫观测 | 触觉信息必须从 RGB+本体「构造」 | IP-B1614 |
| F4 延迟进可信度 | 延迟均值与方差同为优化目标 | IP-B1613 |
| F5 chunk 决定闭环率 | T_a 需显式折中而非默认 | IP-B1613 定理 2 |
| F6 N 端口并发 | 共享后端+逐回合状态隔离 | IP-B1613 |
| F1/F9 通才+分步得分 | 任务族均衡，禁偏科 | IP-B1615 |
| 任务描述：人为干扰泛化 | 人因分布覆盖度 | IP-B1616 |
| F8 双目为校正立体对 | 纯软件深度重建合规 | IP-B1614 |

## 1. 符号总表（本轮）

| 符号 | 含义 | 备注 |
|---|---|---|
| h | 执行节拍（30fps → 33ms） | 数据集帧率 F7 |
| T_a | action_chunk_size | F5；决策变量 |
| D | 单次 get_action 端到端延迟 | F4 被记录 |
| B = T_a·h | 延迟预算（两次调用间隔） | 推理须在 B 内 |
| I_L, I_R | 头部双目 RGB（校正对） | F8 |
| Z_s(p) | 稀疏立体深度（ROI 内） | 新增 |
| r^ee_t = ‖a_target − s_ee‖ | EE 指令-状态残差 | 伪力觉 |
| r^g_t = ‖g_cmd − g_state‖ | 夹爪指令-开度残差 | 伪触觉 |
| ĉ_t, ŝ_t, u^z_t | 接触置信 / 滑移风险 / 深度不确定度 | 三证据 |
| K, G_k | 构型族数 / 第 k 族（开度剖面 g_o^k、接近模板、闭合速率 v_c^k、双手角色 ρ^k） | IP-B1615 |
| L(τ, v) | 路由器：指令 embedding × 视觉场景 → k* | 置信度门控 |
| d_t | 干扰指示（显著变化∧目标遮挡） | IP-B1616 |
| κ_t ∈ [0,1] | 干扰感知动作缩放 | 保守调度 |
| Λ_N | N 端口共享推理后端 | F6 |

## 2. 核心设计

### 2.1 IP-B1613 延迟确定性服务层

**预算分析**：F5 下 get_action 的间隔为 B=T_a·h。30fps 数据分布下 T_a=8 → B≈267ms。延迟违约（>B）意味着机器人等待，直接伤步骤分并放大波动；延迟方差本身进 F4 审查。因此优化目标是「分布尾部」而非均值。

**T_a 折中（定理 2 预告）**：开环 chunk 的跟踪偏移以 E(T_a) ≈ ½·a_max·(T_a·h)² 增长（匀加速最坏情形近似），延迟违约概率 p_to(T_a)=P(D+B_exec>T_a·h) 随 T_a 增大而下降；取 T_a* = argmin_T [λ_s·E(T) + λ_r·p_to(T)·C_miss]，其中 C_miss 为一次违约的回合级代价。D 的分布由 E3 压测校准，参数可实证。

```
Algorithm ServeStep(obs, episode_state):        # 目标 p99(D) < 0.9·B
  1. decode: image_resize 由 metadata 声明（头部双目 240×320，腕部 192×256）
     —— 传输量降 75%，解码耗时固定（evaluator 端 resize，见 F5 image_resize 语义）
  2. evidence: StereoProprioStack(obs, episode_state)   # ≤8ms，见 2.2
  3. route: k* ← L(lang_emb, visual_scene)             # ≤1ms；conf<τ_r → 兜底构型 G_0
  4. infer: chunk ← Policy(obs_small, k*_adapter, evidence_scalars)
  5. post: 机构整形（2.3）+ 干扰调度（2.4）作用于 chunk 的每步动作
  6. return chunk  # T_a 步，首步立即执行
部署（F6 合规）：
  - 主进程 1 个推理后端 Λ_N，常驻显存、CUDA graph 固定算子形态
  - 8765..8765+N-1 各起轻量 ws 端点，转发至 Λ_N；请求带 port_id
  - episode_state 按 (port, episode) 键隔离存字典；reset(port) 只清该键
  - 全链路无动态内存分配热路径；GC 预算外预触发
```

**改进动机**：把「延迟」从工程附属品升格为与成功率并列的优化目标；显存 1/N 化使 N 台机器人评测（F6）在单卡内可行，N 份独立模型方案在此预算下不可行。

### 2.2 IP-B1614 立体-本体伪触觉感知栈（StereoProprioStack）

```
Algorithm StereoProprioStack(obs, st):
  # A. 稀疏立体深度（≤6ms GPU）
  ROI ← 由上一步抓取目标 bbox 扩张 1.5×（无目标时全桌 1/8 分辨率网格）
  (u,v) ← ShiTomasi(ROI, N≤120 点)
  Z_s ← StereoMatch(I_L, I_R, (u,v), window=9, SAD+左右一致性)
  u^z ← 一致性失败点占比；目标表面平面拟合残差 → 支撑面高度估计
  # B. 指令-状态伪力觉（<0.1ms CPU）
  r^ee_t ← ‖a_target(t-1) − s_ee(t)‖_xyz ；r^g_t ← ‖g_cmd(t-1) − g_state(t)‖
  # C. 滑移检测（≤2ms CPU，腕部 ROI 160×120）
  flow ← LK(I_wrist(t-1), I_wrist(t))
  ŝ_t ← P(slip | flow_mag_in_gripper_mask, r^g_t, ĝ_state 速率)   # 逻辑回归，离线校准
  # D. 接触检测（CUSUM，单边，α=0.01）
  H0: r^ee ~ 亚高斯(μ_0, σ_0)（自由空间执行器跟踪误差，离线按任务族校准）
  S_t ← max(0, S_{t-1} + r^ee_t − μ_0 − k_c)  ；ĉ_t ← 1{S_t > τ_S}
  证据与门: contact ⟺ ĉ_t ∧ ŝ_t < 0.5 ∧ 视觉夹爪-物体间距 < ε_c
  输出: (Z_s, u^z, ĉ_t, ŝ_t) → 标量级注入 policy token + 抓取规划器
失败恢复（回合内，收编自 IP-B1609 内核）:
  if grasp_attempt ∧ ¬contact(T_a·h 内) or ŝ_t > 0.8:
      触发重抓原语（退 3cm→调 g_o^k ±0.5→再闭合，限 2 次）；
      恢复失败 → 冻结进保守持握，等待回合超时（避免甩飞物体伤步骤分）
```

**改进动机**：Iter2/3 的不确定性抓取只有协方差先验、无接触证据；本模块补上「闭合瞬间到底发生了什么」的显式观测——无触觉硬件下此差距的可软件化部分全部在此。

### 2.3 IP-B1615 任务条件化软机构库（ReconfigSoftMechanism）

```
构型族构造（训练期离线）:
  1. 32 任务按 affordance 标注聚族：
     K1 通用 pick-place（organize_*/pack_*/store_*  ~14 任务）
     K2 易滑容器（stack_cups/stack_bowls_three/clear_plates/paper_cup_stacking）
     K3 轴孔/插拔（plug_charger/plug_in_ethernet/disconnect_ethernet/unlock）
     K4 双手角色分工（syring_water/zip_up/fold_towel/hang_the_cup/…）
     K5 柔体/精细（fold_towel, remove_pinned_note, open_pill_bottle）
     （族划分是先验，落地时用路由混淆矩阵迭代修正）
  2. 每族参数：预开度剖面 g_o^k(o_class)（按物体类别查表，Dex1 量程 5.5→0），
     闭合速率 v_c^k（易滑族低速+接触后力限速），接近模板（直插/弧线/绕背），
     双手角色 ρ^k ∈ {single, main+fixture, bimanual-symmetric}
运行期:
  k* ← L(lang_emb τ, scene_emb v)；conf < τ_r → G_0（通用兜底）
  chunk 整形:
    ee 空间（选定 control_space=ee，理由：与数据集 action.ee_pose 同构 F7/F8）：
      任务轴约束 A_k：K3 族把主轴对齐偏差限幅（虚拟导轨，偏差>θ_lat 时侧向分量衰减 η=0.2）
      关节限幅整形：EE→IK 解算后对各关节做任务族限幅，防奇异位形突变
    开度轨迹: g(t) 按 g_o^k 剖面 + 接触后 v_c^k 力限速（r^g 增速超阈→闭合力封顶）
    双手角色: ρ^k=main+fixture 时，fixture 手只输出位姿保持项（低增益），释放主手自由度
训练: 共享骨干 + 族 LoRA 适配器（rank=8），路由器 2 层 MLP；
     单模型单进程（F1 通才约束合规），适配器以 bit-mask 融合，零额外进程
```

**改进动机**：市面通才 VLA 用同一个行为先验硬吃 32 任务，长尾任务（插拔/柔体/双手）拿不到专用机先验；构型族以「机构参数」而非「多模型」的方式实现专用化，保持通才合规。

### 2.4 IP-B1616 人因多样性引擎（训练侧为主）

```
数据增强（训练前离线，零真机成本）:
  1. 干扰行为模板库 T_int = {接近停驻, 挥手掠过, 轻推桌面, 拿走目标物, 遮挡镜头路径}
     参数分布: 距离 d~U(15,60)cm，速度 v~U(5,40)cm/s，相位 φ~U(0,2π)（相对抓取节奏），
     幅度 A~U(小,大)，个体习惯参数（左右手偏好、节奏规律性）→ 文化/个体差异的算子化
  2. 合成途径: 仿真人在环注入 + 真实干扰片段视频合成叠加（抠像/扩播）
  3. 指令改写: 每任务指令模板 × {同义词, 口语化, 指代变体(那个/左边/红色那个), 中英混排}
     → 语言多样性覆盖（吸收被剪除的 IP-B1611 思想）
策略侧（在线，极轻）:
  d_t ← 1{视觉显著变化 ∧ 目标区域遮挡概率>0.5}      # ~1ms，复用腕部/头部特征
  κ_t ← 1 − κ_max·d_t·1{阶段∈{transport,insert}}     # 运送/插入阶段减速
  被拿走目标物 → 检测目标消失 → 回合内重搜索（≤1 次）→ 报告失败
```

**改进动机**：人为干扰是 5 类泛化中唯一「分布外的是人」的场景；行为分布的覆盖度（而非模型容量）是该场景成功率的一阶因子，且增强成本近零。文化差异被严格操作化为行为/语言分布的参数差异（转译声明，见想法区 §2.3）。

## 3. 集成：UnibotPolicyWrapper（与官方接口逐字段对齐）

```python
class UnibotPolicy:
    def __init__(self):
        self.token = os.environ["UNIBOT_SUBMISSION_TOKEN"]
        self.backend = SharedInferenceBackend()   # Λ_N：常驻模型+族适配器
        self.stacks = PseudoHapticStack()         # IP-B1614
        self.mech = SoftMechanismLibrary()        # IP-B1615
        self.sched = InterferenceScheduler()      # IP-B1616

    @property
    def metadata(self):
        return {
            "control_space": "ee",                # F5 互斥；与数据集 ee_pose 同构
            "obs_delta_indices": {
                "observation.language": [0],
                "observation.images.cam_left_high":  [0],
                "observation.images.cam_right_high": [0],
                "observation.images.cam_left_wrist": [0],
                "observation.images.cam_right_wrist":[0],
                "observation.state.left_ee_pose_gripper_base":  [-4, -2, 0],
                "observation.state.right_ee_pose_gripper_base": [-4, -2, 0],
                "observation.state.left_gripper":  [-4, -2, 0],
                "observation.state.right_gripper": [-4, -2, 0],
                "observation.state.lower_body":    [0],
            },
            "image_resize": {                      # 传输量降 75%，解码耗时固定
                "observation.images.cam_left_high":  [240, 320],
                "observation.images.cam_right_high": [240, 320],
                "observation.images.cam_left_wrist": [192, 256],
                "observation.images.cam_right_wrist":[192, 256],
            },
            "action_chunk_size": 8,                # 定理 2 实证校准后调整
            "token": self.token,
        }

    def get_action(self, obs):
        st = self.stacks.get(obs)                  # (Z_s, u^z, ĉ, ŝ) ≤8ms
        k, conf = self.mech.route(obs["observation.language"], st.scene)
        chunk = self.backend.infer(obs, k, st.scalars)   # 常驻后端，无冷启动
        chunk = self.mech.shape(chunk, k, st)            # 轴约束/开度剖面/角色
        chunk = self.sched.scale(chunk, st)              # 干扰调度 κ_t
        return {"meta.token": self.token,
                "action.left_ee_pose_gripper_base":  chunk.left_ee,
                "action.right_ee_pose_gripper_base": chunk.right_ee,
                "action.left_gripper":  chunk.left_g,
                "action.right_gripper": chunk.right_g,
                "action.pivot":         chunk.pivot}

    def reset(self):
        self.stacks.reset(); self.mech.reset(); self.sched.reset()
        return {"ok": True}
```

## 4. 形式化与论证

**定义 1（伪触觉三证据）**
```
Z_s: ROI 稀疏立体深度（左右一致性筛选）
r^ee_t = ‖a_target(t−1) − s_ee(t)‖_xyz,  r^g_t = ‖g_cmd(t−1) − g_state(t)‖
(ĉ_t, ŝ_t, u^z_t): 接触置信 / 滑移风险 / 深度不确定度
contact ⟺ ĉ_t ∧ ŝ_t < 0.5 ∧ visual_gap < ε_c（三证据与门）
```

**定理 1（接触检测误报控制）** 设自由空间下残差 r^ee 服从独立亚高斯分布（参数 μ_0, σ_0 由离线数据按任务族校准），单步 CUSUM 增量 S_t = max(0, S_{t-1} + r^ee_t − μ_0 − k_c)。取阈值 τ_S = c·σ_0，则无接触下首次误报的平均运行长度 ARL ≥ exp(c²/2)·(τ_S/k_c) 量级（Page 1954 的标准 CUSUM ARL 结果在亚高斯尾界下的推广）；故 α=0.01 水平下回合内误报概率 ≤ T_ep/ARL，T_ep 为回合步数。∎

**定义 2（软机构构型族）** G_k = (g_o^k: 物体类→开度剖面, A_k: 任务轴约束, v_c^k: 闭合速率, ρ^k: 双手角色)；路由 L(τ,v)→argmax_k P(k|τ,v)，conf = max_k P，conf<τ_r → G_0。

**定理 2（chunk 大小折中）** 设执行节拍 h、最坏加速度 a_max、单次推理延迟 D 与超时阈值 B=T_a·h。开环段跟踪偏移上界 E(T_a) ≤ ½·a_max·(T_a·h)²（匀加速最坏近似）；超时概率 p_to(T_a) = P(D + B_exec > T_a·h) 随 T_a 单调不增。回合期望损失 J(T_a) = λ_s·E(T_a) + λ_r·p_to(T_a)·C_miss 为两单调反向项之和，存在有限最优 T_a*；由 E3 压测所得 D 的经验分布可数值求解。T_a→∞ 退化为纯开环（E 项发散），T_a→1 退化为逐步闭环（p_to 项发散），两端均劣。∎

**诚实边界**：(i) 定理 1 的亚高斯假设在执行器饱和/打滑时失真，故加视觉证据与门兜底；(ii) 定理 2 的偏移近似仅一阶有效，不替代实证扫描；(iii) 立体深度在弱纹理桌面场景可能失效，u^z 高时自动降级单目+平面先验。

**回退单调性（回归测试项）**：伪触觉全关→行为等价纯 VLA 基线；路由 conf 恒低→恒用 G_0；干扰调度关闭→κ_t≡1；共享后端退化为每端口独立进程（F6 方案一）。四项全关与基线逐位一致。

## 5. 复杂度分析（延迟预算 B≈267ms @ T_a=8）

| 模块 | 耗时 | 硬件 | 备注 |
|---|---|---|---|
| 图像解码+resize 校验 | 2-4ms | CPU | evaluator 已按 metadata resize（F5） |
| 稀疏立体（120 点 ROI） | 4-6ms | GPU | 失败降级单目 |
| 残差+CUSUM+滑移 LK | 1-2ms | CPU | 纯标量/稀疏光流 |
| 路由器 | <1ms | GPU | 2 层 MLP |
| 主干推理（chunk=8） | 60-150ms | GPU | 常驻显存+CUDA graph，方差控制重点 |
| 机构整形+干扰调度 | <1ms | CPU | 逐步标量运算 |
| 端到端 D（p99 目标） | **<240ms** | - | 预算 267ms，留 10% 余量 |
| 显存（N=3 共享） | 1×模型 | 1 GPU | F6 方案二；独立模型方案需 3× |

## 6. 风险表

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-C1 | 伪触觉误检→误重试伤步骤分 | CUSUM α=0.01+三证据与门；离线回放校准 | 关闭恢复原语，等价基线 |
| R-C2 | 立体匹配延迟抖动 | 稀疏点预算+固定算子+u^z 降级 | 单目+平面先验 |
| R-C3 | 构型路由错分 | conf 门控+G_0 兜底+混淆矩阵迭代 | 恒用 G_0 |
| R-C4 | 共享后端状态串扰（F6 明文警告） | (port,episode) 键隔离+隔离单测+并发压测 | 每端口独立进程（F6 方案一） |
| R-C5 | 人因增强分布失配 | 参数网格覆盖度评估；增强只进训练分布 | 去增强训练 |
| R-C6 | T_a 选取失当 | 定理 2+E3 实证扫描定标 | T_a=8（示例值） |
| R-C7 | ee 空间选择与数据/评测不匹配 | E3 桩上双空间跑通验证 | 切 joint 空间（互斥重声明） |

## 7. 实验设计

- **E1 离线回放（伪触觉有效性）**：32 数据集回放+500 段人工标注接触/滑移伪标签；指标：接触检测 AUC≥0.90、滑移检测 AUC≥0.85、CUSUM 误报率≤1%/回合、单任务族校准参数迁移退化≤5pt。
- **E2 仿真 A/B（构型与干扰）**：G1 桌面仿真， unseen 物体×干扰模板网格；指标：G_k 路由准确率≥90%、K3/K4 族任务成功率 vs 通用构型 +8pt、干扰场景成功率净变化（增强训练 vs 无增强）、T_a∈{1,4,8,16} 扫描验证 J(T_a) 形状。
- **E3 接口压测（延迟确定性）**：run_server+run_client×N=3 并发；指标：p50≤120ms、p99≤240ms、延迟标准差≤15ms、状态隔离零串扰（断言测试）、显存占用 1×模型。
- **消融**：去伪触觉 / 去构型库（恒 G_0）/ 去干扰增强 / 独立 N 进程 vs 共享后端——四项贡献可分离；全关与基线逐位一致。
- **真机验证（预约时段）**：按 F9 流程提交，首轮仅跑基线+伪触觉（风险最低组合），按真实得分反哺 T_a 与 α 校准。

## 8. 创新点清单状态

| 点 | 动机 | 与现有差异 | 可行性 | 资源 | 落地步骤 | 风险 | 状态 |
|---|---|---|---|---|---|---|---|
| IP-B1613 延迟确定性服务层 | F4/F6 显式评分维度 | 延迟分布为优化目标；N 端口共享 | 高 | 0.5 人日 | ①共享后端 ②隔离 ③压测定 T_a | R-C4/C6 | 主线 |
| IP-B1614 StereoProprioStack | F3 贫观测抓-滑失分 | 信号层三路显式证据 vs 端到端隐式 | 中-高 | 2 GPU 8h | ①立体 ②残差 ③滑移 ④CUSUM ⑤恢复 | R-C1/C2 | **新增·主线** |
| IP-B1615 软机构库 | 32 任务平均分禁偏科 | 机构参数级专用化 vs 多模型 | 中 | 2 GPU 10h | ①聚族 ②路由 ③开度剖面 ④角色 | R-C3 | **新增·主线** |
| IP-B1616 人因多样性引擎 | 干扰泛化=分布覆盖度 | 参数化人因增强+在线调度 | 中 | 1.5 GPU 6h | ①模板库 ②增强 ③改写 ④调度 | R-C5 | **新增·主线** |
| IP-B1610 离线因果审计 | 训练数据混杂零成本检测 | 在线 do→离线审计 | 高 | 0.5 GPU 2h | 混杂探测+清洗建议 | 继承 | 降级·保留 |
| IP-B1609 回合内恢复 | 重抓价值 | 跨回合记忆→回合内恢复 | 高 | 0.3 人日 | 并入 1614 | - | 收编 |
| DecGraspPlannerV2 | 不确定性抓取 | 由伪触觉供证据 | 高 | 0.5 人日 | 并入 1614 | 继承 | 保留·并入 |
| IP-B1611 / IP-B1612 | - | - | - | - | - | - | **剪除** |

## 9. 来源清单（检索日期 2026-12-04）

1. UniBot 官网首页: https://unibot.unitree.com
2. Challenges 页（任务 slug/得分点结构/流程）: https://unibot.unitree.com/challenges.html
3. Leaderboard 页（Coming Soon）: https://unibot.unitree.com/leaderboard.html
4. 提交模板仓库（接口/观测/动作/端口/可信度）: https://github.com/unitreerobotics/unibot_submission
5. HF Collection: https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
6. G1_Dex1_HangCup 数据集卡片: https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup
7. 参赛规则手册（未抓取正文，待补）: https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh
8. Page, E. S. (1954). Continuous inspection schemes. Biometrika 41(1-2), 100-115（CUSUM ARL）
9. RAFT-Stereo（稀疏立体匹配参照）: https://arxiv.org/abs/2109.07547
10. 「榜首<30%」为用户口径，公开渠道截至检索日未能核实（见 F2）
11. 继承 Iter2/3 来源 1-9

## 10. 本轮最大风险（一句话）

最大风险：伪触觉误检与立体匹配延迟抖动在 F4 可信度审查下叠加净亏分——必须先用 E1/E3 离线把误报率与延迟方差压到阈值以下，再上真机时段。

## 11. 押注结论（一句话）

当前最值得押注的创新点：**IP-B1614 立体-本体伪触觉感知栈**——它直击贫观测赛制下成功率的最大损失源（抓-放-滑），完全合规零硬件改动，且与延迟预算兼容（≤8ms），是唯一同时改善成功率和步骤分的新增主线。
<!-- ARTIFACT:END -->