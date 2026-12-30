# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 迭代 C（UniBot-V1 参赛策略研究；灵感词：工具调用 / 运动规划 / 强化学习训练）

> 检索日期：2026-12-30。迭代 A/B 确立的「证据 → 假设 → 创新清单 → 押注」格式、I1 主押注与 I3+I10 底座**保留并深化**；本轮按新灵感词新增 I11/I12/I13 三个创新点，I7 工具化降格，并正式修剪「LLM 实时路由」与「全任务 sim RL」。前序 DIM-MW/Geo-Flex-GNN 继续维持删除。

## 1. 赛事情报核实（截至 2026-12-30，本轮全部直读或交叉核对）

### 1.1 官方设定复核（不变项与新增确认）

- **不变**：32 任务 / 32,000 演示 / 169 h（[挑战页](https://unibot.unitree.com/challenges.html)本轮直读）；5 类泛化含 "human interfering mid-task"（TabTabTab 2026-12-18 引规则原文，迭代 B 已全文直读）；提交接口 §1–§6 全部复核无变化（[unibot_submission README](https://github.com/unitreerobotics/unibot_submission) 本轮再直读）。
- **本轮再确认（README §6，对本轮新点关键）**：可信度评分明确包含「每步延迟及其波动」+「返回动作的**统计规律**」——动作平滑性/规律性本身是被评维度，而 Unitree 的 4 抽头平滑滤波只存在于遥操数据管线（xr_teleoperate），**提交侧返回的动作被原样执行**。→ I12 的直接锚点。
- **排行榜/Runs 页**：原始 HTML 仍为 JS 渲染 + "Coming Soon"（本轮直读）；DDG/Bing 复检榜单数字被限流失败，沿用迭代 B 的索引快照（MolmoAct/DexHacker 29.7%/39.0、WALLOSS 28.5%/38.9、DreamZero 27.9%，检索 2026-12-30，以官方实时页为准）。规则手册为飞书文档（JS），本轮未直读，沿用迭代 B 转引。
- **HF 数据集合集复核**（[合集页](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset)本轮直读）：32 仓库全部 Updated Oct 14，单任务 episode 数 **969–1,530**（ColorArrangement 1.53k 最多；StackBowls/PaperCupStacking 969、Unlock 970、StoreEarphones 982 最少），合集 Updated Sep 11。

### 1.2 本轮重大新发现（全部直读）

- **官方 Isaac Lab 仿真 [unitree_sim_isaaclab](https://github.com/unitreerobotics/unitree_sim_isaaclab)**（590 stars；Isaac Sim 6.2 / Isaac Lab 3.0 / Python 3.12 / Docker 一键；资产在 [HF](https://huggingface.co/datasets/unitreerobotics/unitree_sim_isaaclab_usds)）：
  1. 支持 `--robot_type g1d` + **Dex1**（`--enable_dex1_dds`）——与比赛平台同构；任务命名 `Isaac-<Scene>-<Robot>-<EndEffector>[-Table]-Joint`，覆盖 home/supermarket/factory 场景；
  2. **Sim 控制 API**：暂停/步进/**种子化 reset**/**同步 joint / object / reward 状态**——可编程注入干扰（传送物体、拽手臂、放遮挡物），即 I13 的现成训练场与 I10 的干扰注入参照；
  3. **真机系统辨识管线**：臂激励 → 关节延迟/armature/摩擦/偏置辨识 → 写入 `robots/sysid/<robot>.py` → **仿真回放验证**——官方工具直接缩小 sim-real 差距（喂 I13 随机化范围与 I12 限制参数）；
  4. **DDS 通信与真机完全一致**——策略代码真机/仿真零改动；
  5. Sim Launcher 自带 **MCP server + agent_tools**（官方支持 Claude Code/Codex 以工具调用方式驱动仿真）——「工具调用」是官方生态自身的演进方向。
- **[cuRoboV2](https://github.com/NVlabs/curobo)**（NVlabs，[arXiv 2611.06913](https://arxiv.org/abs/2611.06913)，2026）：GPU 并行 IK/碰撞检查/轨迹优化；B-spline **力矩受限平滑**轨迹；深度图→ESDF；「单臂到高自由度人形」；C++ 运行时含 grasp approach/insertion/lift goalset；**官方捆绑 G1 资产**（`curobo/content/assets/robot/g1`，BSD-3）；Apache-2.0。→ I12 的现成引擎。
- **[ReKep](https://rekep-robot.github.io/)**（斯坦福，[arXiv 2409.01652](https://arxiv.org/abs/2409.01652)，2024）：关系关键点约束 + 实时约束优化器（SE(3) 动作序列），演示「**操作者随机扰动桌面上物体与机器人 → 系统快速闭环反应**」，双臂、无任务特定训练。→ 「规划器在环」可同时抗人为干扰与执行精确动作的一级先例。
- **[Humanoid World](https://humanoidworld.github.io/)**（NTU MARS，[arXiv 2612.11498](https://arxiv.org/abs/2612.11498)）：Isaac Lab 的 G1 全身基准（22 任务 / 7,120 cases，泛化 = **随机化评测**，4 个真机 G1 迁移任务）。**不是 UniBot**（勿混淆），但证明「Isaac Lab + G1 + 随机化」研究闭环已成立——I13 的方法论与生态参照。
- **VLA+RL 最新文献（arXiv API 本轮核验）**：
  - [SimpleVLA-RL](https://arxiv.org/abs/2509.09674)（2509.09674）：RL 扩展 VLA 训练、改善分布偏移泛化；
  - [iRe-VLA](https://arxiv.org/abs/2501.16664)（2501.16664）：**直接对大 VLA 在线 RL 不稳定**——训练/推理交替的折中方案；→ 支持 I13「RL 只训小专科网络」。
  - [FARVLA](https://arxiv.org/abs/2612.43532)（2026-12-27）：Real2Sim2Real + **底座冻结、纯仿真训练门控残差策略**——I13 架构模板。
  - [XMan-VLA](https://arxiv.org/abs/2612.44350)（2026-12-28）：人形操作三阶段配方（运动数据对齐运动学 → 目标区域监督微调 → chunk-观测时间戳对齐 + **DAgger 专家纠正** + **抓取专家在线 RL**）——I13 的同构先例。
  - [CAPO](https://arxiv.org/abs/2612.44465)（2026-12-28）：**人在环真机 RL**——把「任务中途的人为纠正」当作价值学习与策略更新信号——I8 检测到的干扰事件可反哺 RL 的直接依据。
  - [PlanSpan](https://arxiv.org/abs/2612.36206)（2026-12-22）：RL 训练的**自适应执行时域**策略（短时域及时纠错 vs 长时域协调少推理）——I5 自适应分块的学术支撑。
  - [Thinker-RSI](https://arxiv.org/abs/2612.18668)（2612.18668）：人形桌面操作的自提升 agentic 框架，三系统架构（S2 推理 agent / S1 异构技能库 / S0 实时控制），融合 VLA、世界-动作模型、**几何条件运动生成与直接 IK**——I11+I12 混合架构的人形级先例。
  - [VLA-GAUGE](https://arxiv.org/abs/2610.16567)（2610.16567）：ID/OOD 配对 + 单因素敏感性 + 组合扰动的 VLA 泛化诊断框架——I10 评估器与 I8 干扰套件的方法学模板。
- **found34 无新进展**：PROGRESS.md 仍为 2026-12-22 版（本轮 raw 直读比对），项目分叉出 found34-assembly（接触验证连接器插入）与 found34-signs，UniBot 主线未更新。
- **避免混淆**：Unitree 另有 [World Physical AI Competition](https://www.unitree.com/challenge/World_Physical_AI_Competition/)，与 UniBot 非同一赛事。

### 1.3 勘误与诚实记录

- 上轮外部记忆中的 SimpleVLA-RL 编号 2505.19604 **错误**（该号实为机器翻译论文，本轮 arXiv 抓取核实）；正确编号 2509.09674。教训：文献一律走 arXiv API 核验后再入库。
- DDG/Bing 本轮多次限流；榜单快照复检未成——所有榜单数字继续标注「索引快照，需以官方实时页为准」。

## 2. 头部瓶颈拆解（C 版：迭代 B 七条保留，两条升级/新增）

1. **多任务提示/长程阶段塌缩**（不变）：whole 0/100 vs subtask 31/100；切换时机 17%→90%。
2. **训练/评测分布错配**（不变）：33k 干净成功演示 vs 现场大量失败/被干扰状态。
3. **180 s 墙钟 + 远程 API + 8 机并发**（不变）：~1 s/调用；延迟波动被记录为可信度维度。
4. **相机/外观域偏移**（不变）：相机位置占 sim-real 嵌入差距一半；移 5% → 余弦 0.83。
5. **执行器标定与接触精度**（不变）：found34 审计五类问题；其新分叉 found34-assembly 把「接触验证的插入」单独立项，佐证这是值得专项解决的问题。
6. **数据标注粒度粗 + 质量不均**（不变）：9/32 percentile 标签退化；sqrt 采样不解决质量不均。
7. **干扰恢复缺失**（不变）：5 类泛化唯一动态维度无人公开处理。
8. **（本轮升格单列）chunk 边界与原始输出的运动学病理**：策略方向反转率 61–69% vs 遥操 <1%；平滑滤波只在遥操管线，提交动作原样执行；高频抖动 + 边界不连续同时浪费步骤分/可信度分并造成物理抓取偏差。纯工程层问题，公开方案均未处理。
9. **（本轮新增）0.5–1 s 响应窗口没有「响应动作」**：I8 检测到干扰后重查询 VLA 需 ~1 s，现设计只有安全暂停/velocity-coasting——窗口内缺少既安全又不白白浪费时间的轨迹生成手段（运动规划层的空白）。

## 3. 灵感词落点与本轮假设

- **工具调用** → **I11 工具路由控制平面**：把迭代 B 的 ReflexShell 从「三层反射共用外壳」升格为显式的**工具注册表 + 确定性路由器 + 延迟预算表**。VLA 降格为工具之一（reach/approach 提供者），phase 头（I1）即路由器，干扰响应（I8）、恢复专科（I13）、夹爪监督（I3）、深度/3D 验证（原 I7）皆为可调用工具。与 TabTabTab 被否的 LLM agent 的本质区别：**30 Hz 回路内无 LLM、路由是编译期映射表、开销 <10 ms**；与其 orchestrator 的区别：进程内、省 1×H20/机、按阶段可选启用且受预算仲裁。官方 sim 的 MCP/agent 接口与 Thinker-RSI 三系统架构佐证该形态是生态方向。
- **运动规划** → **I12 规划器在环轨迹层**，三级递进、全部零训练可增量上线：
  (a) **提交侧输出整形**：对 VLA chunk 做时间重参数化（样条/短时域 trajopt 过路点，速度/加速度受限，30 Hz 重采样），修反转率与边界 jerk；
  (b) **航路点跟踪**：chunk 降格为 EE 航路点，cuRobo/局部 MPC 高频跟踪执行（桌面平面 + 双臂自碰撞约束），跟随失败回退样条；
  (c) **干扰响应轨迹生成**：I8 事件触发安全撤退/悬停/结构化重捕获搜索轨迹，填充 0.5–1 s 响应窗口（ReKep 式反应式重规划，但由确定性事件触发而非 VLM 生成约束）。
- **强化学习训练** → **I13 RL 恢复专科**：RL 的管辖范围从「一切」收缩到「恢复」——正是模仿学习结构性缺失（数据全是成功演示）、而 RL 天然擅长（失败状态免费无限、成功可自动判定）的部分。仿真即官方 unitree_sim_isaaclab（g1d+Dex1 + sim 控制 API 注入干扰 + sysid 缩小差距）；形态为 FARVLA 式「底座冻结 + 小残差/专科网络」，最终作为 I11 注册表中的一个工具被 I8 事件调用。iRe-VLA 的不稳定性结论与 sim-real 0.67 共同决定了「不 RL 大 VLA」。

**可证伪假设（H1–H7 保留，H8–H10 新增）：**
- **H8**（工具调用/I11）：路由控制面每步额外开销 <10 ms；8 端口 mock 下 p95 与单端口偏差 <20%；回放评估上路由决策与 phase 头离线真值一致率 ≥95%；不引入任何接口违例（CI 门禁全绿）。
- **H9**（运动规划/I12）：输出整形后动作方向反转率 61–69% → **<10%**（遥操指纹 <1% 为上限参照）；chunk 边界加速度尖峰 −80%；(b) 级航路点跟踪在无干扰场景成功率降幅 ≤2 pt 且步骤分代理 +≥3；mock 场景碰撞事件 0。
- **H10**（强化学习/I13）：仿真内 5 类干扰套件（3 任务）恢复成功率 ≥60%；经 MockEvalFarm chaos 注入后「干扰→恢复成功」从基线 0% 提升到 ≥50%；迁移客户端阈值后回放 flights 上干扰检测率 ≥80%、误报 <10%（与 H5 前半闭环）。

## 4. 本轮创新清单（C 版）

| ID | 创新点 | 灵感词/维度 | 优先级 | 本轮变化 |
|---|---|---|---|---|
| I1 | Phase+Intervention Policy | 结构+预训练+人机协作 | **P0 主押注** | 保留；phase 头升格为 I11 的路由器，I13 供给恢复语料/专科 |
| I3 | 夹爪量纲校准 + 接触状态机 | 标定+接口 | **P0 必做兜底** | 保留；注册为 I11 工具（最高优先级反射） |
| I10 | Rapid Prototyping Loop | 快速原型 | **P0** | 保留；MockEvalFarm chaos 套件成为 I13 验收环境；ReplayEvaluator 新增「测整形层反转率」职责 |
| **I11** | **Tool-Routed Control Plane**（工具注册表+确定性路由+延迟预算） | 工具调用 | **P1（新，低成本）** | 新增；ReflexShell 的正式化 |
| **I12** | **Planner-in-the-Loop Trajectory Layer**（整形→跟踪→响应） | 运动规划 | **P1（新，高杠杆）** | 新增；零训练，直指评分维度与两条病理 |
| **I13** | **RL Recovery Specialist**（Isaac Lab 干扰 RL + 离线 RFT） | 强化学习训练 | **P2（新，sim 基建提前启动）** | 新增；RL 管辖收缩为「恢复」 |
| I8 | Mid-task Intervention Reflex | 人机协作 | P1 | 保留；客户端版响应动作由 I12(c) 提供，训练版由 I13 提供 |
| I5 | 固定声明+内部自适应分块 | 结构+接口 | P1 | 保留；PlanSpan（2612.36206）为其学术支撑；调度参数不变 |
| I9 | Data Quality Flywheel | 数据质量 | P1 | 保留；挖掘的恢复片段成为 I13 离线 RFT 起点 |
| I2 | Calib-Canvas 相机规范化/自标定 | 标定 | P2 | 保留；官方 sysid 管线（激励→辨识→回放验证）为其动力学侧的现成路径 |
| I7 | 立体深度 token + 3D 验证 | 标定+结构 | P2（工具化） | **降格**：深度/3D 验证从「嵌进 VLA」改为 I11 注册表内可调用工具 |
| I6 | 动力学/视频辅助预训练 | 预训练 | P2 | 保留 |
| I4 | 双流双臂+双时间尺度专家 | 结构 | P3 | 保留降级 |

**建议组合**：`I3+I10（第 1 周）→ I12(a)+E0-7（第 2 周内）→ I1 训练 + I11 重构（第 2–3 周）→ I12(b)(c) + I8 客户端版（第 3–4 周）→ I5+I9（并行）→ I13 sim 基建（第 2–6 周后台）→ I2（含 sysid）/I6 → I4`。

## 5. 修剪记录（本轮增量）

- **正式修剪「LLM 作为实时路由器/orchestrator」**：TabTabTab 以 180 s 墙钟实测否决（思考时间吃光预算）；I11 的回应是把路由**确定性化**（phase→工具编译期映射表），LLM 只在离线做阶段库/约束生成（ReKep 的 VLM 用法即「离线生成、在线求解」）。此修剪升格为架构原则。
- **正式修剪「全任务端到端 sim RL」**：sim-real 余弦 0.67 < 不同真机 episode 间 0.77，任务外观/物理差距大且 32 任务奖励难以可信设定；RL 管辖收缩为 I13 恢复专科（短时域、本体感知为主、域随机化兜底）。
- **I7 工具化降格**：有了 I11 预算仲裁后，深度/3D 验证作为按需工具比嵌入基座模型更便宜、可独立升级、失败可回退。
- **保留迭代 B 全部修剪**：不做从零 14B WAM；不做 9B LLM 进 30 Hz 主循环；不做纯 sim 混训主提升；不做固定 32 步开环；不依赖现场标定板；外部视频不混训动作。

## 6. 下轮迭代入口（留给下一灵感词）

1. I12(a) 数字：回放 flights 上「我们的策略原始输出 vs 整形后」的方向反转率、边界加速度尖峰，对照遥操指纹（E0-7）。
2. I11 延迟预算实测表：各工具在 1 GPU+CPU 上的 p50/p95 与合成后总预算（E0-6）。
3. I13 最小闭环：sim 控制 API 注入「物体传送 + 臂部冲击」两种事件，随机 PPO v0 在 1 任务的恢复成功率（E0-8）。
4. 若官方 Runs 页上线：统计头部模型干扰场景崩溃率（验证 ~20% 权重）+ **其输出动作是否同样高反转率**——若头部亦然，I12 的差异化空间更大。

## 7. 来源汇总（检索日期均为 2026-12-30）

**官方/规则/接口（本轮直读复核）**
- 挑战页 https://unibot.unitree.com/challenges.html ；排行榜 https://unibot.unitree.com/leaderboard.html ；Runs https://unibot.unitree.com/runs.html （后两者 JS 渲染，快照沿用迭代 B）
- 提交接口（再直读）：https://github.com/unitreerobotics/unibot_submission ；规则手册（飞书，未直读）：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh
- HF 合集（直读，32 仓库 969–1,530 eps/任务）：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
- 数据卡沿用：https://superdata-robotai.com/en/datasets/unibot-v1-challenge/

**本轮新增（全部直读/arXiv API 核验）**
- 官方 Isaac Lab 仿真：https://github.com/unitreerobotics/unitree_sim_isaaclab （g1d+Dex1、sim 控制 API、sysid、MCP/agent）；资产 https://huggingface.co/datasets/unitreerobotics/unitree_sim_isaaclab_usds
- cuRoboV2：https://github.com/NVlabs/curobo ；https://arxiv.org/abs/2611.06913 （捆绑 G1 资产）
- ReKep：https://rekep-robot.github.io/ ；https://arxiv.org/abs/2409.01652
- Humanoid World（非 UniBot）：https://humanoidworld.github.io/ ；https://arxiv.org/abs/2612.11498
- RL×VLA（arXiv API 核验）：SimpleVLA-RL https://arxiv.org/abs/2509.09674 ；iRe-VLA https://arxiv.org/abs/2501.16664 ；FARVLA https://arxiv.org/abs/2612.43532 ；XMan-VLA https://arxiv.org/abs/2612.44350 ；CAPO https://arxiv.org/abs/2612.44465 ；PlanSpan https://arxiv.org/abs/2612.36206 ；Thinker-RSI https://arxiv.org/abs/2612.18668 ；VLA-GAUGE https://arxiv.org/abs/2610.16567
- found34（无新进展）：https://github.com/palontologist/unibot-muscle-memory/blob/main/PROGRESS.md
- 勿混淆：https://www.unitree.com/challenge/World_Physical_AI_Competition/

**沿用（迭代 A/B 已入库，本轮未变）**
- TabTabTab 13 周全文本：https://tabtabtab.ai/blog/unibot-challenge ；HubEgo-100K：https://arxiv.org/abs/2611.21938 ；InterventionBench：https://aclanthology.org/2026.findings-emnlp.698/ ；Science Robotics adv7594：https://www.science.org/doi/10.1126/scirobotics.adv7594 ；组合泛化：https://arxiv.org/abs/2610.15425 ；Unitree 平滑滤波：https://github.com/unitreerobotics/xr_teleoperate/blob/main/teleop/utils/weighted_moving_filter.py ；底座：UnifoLM-VLA-0 / MolmoAct2 / WALL-OSS-1.0 / DreamZero / FLUX 3 Action
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · 迭代 C（UniBot World Challenge 策略产物）

> 与想法区（迭代 C）配套；来源与检索日期见想法区 §1/§7（2026-12-30 直读或 arXiv API 核验）。
> 结论先行：**保留 I3+I10（第 1 周）与 I1 主押注；本轮新增三个零/低训练杠杆——I11 工具路由控制平面（把反射外壳正式化，路由开销 <10 ms）、I12 规划器在环轨迹层（输出整形 / 航路点跟踪 / 干扰响应轨迹三级，直指「动作统计规律」评分维度与反转率病理）、I13 RL 恢复专科（官方 Isaac Lab g1d+Dex1 仿真 + sim 控制 API 注入干扰，RL 只管「恢复」不管「一切」）。本轮单点最值得押注：I12 的 (a)+(c) 两级——零训练、数天可用、直接改善被官方明示的评分维度，并填补 I8 检测后 0.5–1 s 响应窗口的执行空白。**

## 1. 基线事实卡（增量 C；未列出的沿用迭代 B）

| 项目 | 公开数字/事实 | 口径与注意点 |
|---|---|---|
| 接口（复核） | README §1–§6 无变化；§6 可信度=每步延迟+波动+**返回动作统计规律** | 平滑滤波只在遥操管线；**提交动作原样执行**——I12 的制度性空档 |
| HF 数据（复核） | 32 仓库全部 Updated Oct 14；单任务 969–1,530 eps（ColorArrangement 1.53k 最多） | 任务间数量差 1.6×，叠加质量不均 |
| 官方仿真（新） | unitree_sim_isaaclab：`g1d`+Dex1（`--enable_dex1_dds`）；Isaac Sim 6.2/Isaac Lab 3.0/Py 3.12/CUDA 13；Docker；资产在 HF | sim 控制 API：种子化 reset、**同步 object/reward 状态**（=可编程注入干扰）；DDS 与真机一致；MCP/agent 工具接口；sysid：臂激励→关节延迟/armature/摩擦/偏置→仿真回放验证 |
| cuRoboV2（新） | GPU 并行 IK/碰撞/轨迹优化；B-spline 力矩受限平滑；深度→ESDF；**捆绑 G1 资产**（BSD-3）；Apache-2.0；C++ 运行时含 grasp approach/insertion/lift goalset | 捆绑的 g1 未必含 Dex1——需用 unitree_sim_isaaclab 的 `g1_d_with_dex1_1.urdf` 自组碰撞球/URDF 配置 |
| ReKep（新） | 关键点约束 + 实时 SE(3) 约束优化；演示**人随机扰动桌物与机器人→闭环反应**；双臂；无任务训练 | VLM 只在离线/上层生成约束，回路内是求解器——I11「离线生成、在线确定性执行」的同构 |
| Humanoid World（新，非 UniBot） | G1 全身基准：22 任务/7,120 cases，泛化=随机化评测，4 真机迁移（arXiv 2612.11498） | 证明 Isaac Lab+G1+随机化闭环可行；勿与 UniBot 榜单混淆 |
| RL×VLA 文献（新，arXiv API 核验） | SimpleVLA-RL 2509.09674；iRe-VLA 2501.16664（**大 VLA 在线 RL 不稳定**）；FARVLA 2612.43532（**底座冻结+仿真残差 RL**）；XMan-VLA 2612.44350（**抓取专家在线 RL**+DAgger）；CAPO 2612.44465（**人为纠正作 RL 信号**）；PlanSpan 2612.36206（**RL 学自适应执行时域**）；Thinker-RSI 2612.18668（推理/技能库/实时控制三系统）；VLA-GAUGE 2610.16567（单因素+组合扰动诊断） | 全部仅摘要级核验；采用其**形态结论**而非数字 |
| 病理数字（沿用，I12 锚点） | 策略方向反转率 61–69% vs 遥操 <1%；滤波 30 Hz 保 92%@2 Hz、20–32%@7–15 Hz | 目标：整形后 <10%，向 <1% 逼近 |
| found34 | PROGRESS.md 无新进展（2026-12-22）；分叉 found34-assembly/signs | 其 T06 修复参数（I3）继续有效 |
| 榜单 | 快照沿用（MolmoAct 29.7/39.0、WALLOSS 28.5/38.9、DreamZero 27.9）；本轮复检被限流失败 | JS 渲染；以官方实时页为准 |

## 2. 创新清单与评分（迭代 C）

| ID | 创新点 | 灵感词 | 优先级 | 预估收益 | 成本/周期 | 主要风险 | 结论 |
|---|---|---|---|---|---|---|---|
| **I12** | 规划器在环轨迹层（整形→跟踪→响应） | 运动规划 | **P1 高杠杆（新）** | 反转率 61–69%→<10%；边界 jerk −80%；步骤分代理 +3；干扰窗口安全执行 | (a) 3–5 天；(b)(c) 1–2 周；零训练 | 过平滑伤接触精度；cuRobo G1+Dex1 配置工作 | **本轮单点押注**，(a) 立即 |
| **I11** | 工具路由控制平面 | 工具调用 | **P1（新，低成本）** | 架构复利：所有反射/工具统一预算与仲裁；省 orchestrator GPU | 3–5 天（重构现有设计） | 预算失真；并发状态泄漏 | 第 2–3 周与 I1 同步重构 |
| **I13** | RL 恢复专科（Isaac Lab 干扰 RL + 离线 RFT） | 强化学习训练 | **P2（新，基建提前）** | 干扰→恢复 0%→≥50%（mock 口径）；I8 训练版的核心供给 | sim 基建 1–2 周；训练 v0–v2 2–3 周；1×24GB+ GPU | sim-real 差距；奖励 hack；Isaac 许可 | 第 2 周起后台；E0-8 先行 |
| I3 | 夹爪量纲校准+接触状态机 | 标定+接口 | **P0** | 未闭爪/空抓 −50%；细活步骤分 +3–8 | 3–5 天零 GPU | 阈值跨任务漂移 | 立即；注册为 I11 工具 |
| I10 | Rapid Prototyping Loop | 快速原型 | **P0** | 迭代 ×3–5；拦截 0% 惨案 | 1–1.5 周，1 GPU | 回放秩相关不足 | 立即；chaos 套件即 I13 验收环境 |
| I1 | Phase+Intervention Policy | 结构+协作 | **P0 主押注** | 成功率 +5–10 pt | 1–2 卡 2–3 周 | 阶段标签噪声 | 主押注；phase 头即 I11 路由器 |
| I8 | 干扰反射层 | 人机协作 | P1 | 干扰场景 <10%→≥25% | 客户端版 3–5 天 | 误报打断 | 保留；响应动作由 I12(c)/I13 供给 |
| I5 | 自适应分块+多端口共享 | 结构+接口 | P1 | p95 −30% | 1 周 | 并发尾延迟 | 保留；PlanSpan 为学术支撑 |
| I9 | 数据质量飞轮 | 数据质量 | P1 | held-out +≥3 pt | 1 周 CPU+1 卡 | 质量代理脱节 | 保留；产出喂 I13 RFT |
| I2 | Calib-Canvas | 标定 | P2 | 扰动降幅 <20% | 1 卡 2 周 | 标定不可观 | 保留；动力学侧可走官方 sysid |
| I7 | 深度/3D 验证 | 标定+结构 | **P2 工具化（降格）** | 完成确认/干扰物分辨 | 按需 | 透明物体 | 改为 I11 注册表内可调用工具 |
| I6 | 辅助预训练 | 预训练 | P2 | 表征/物理一致性 | 4–8 卡多周 | 周期不匹配 | 保留第二阶段 |
| I4 | 双流双臂专家 | 结构 | P3 | 双臂细活 | 多卡 3–6 周 | 挤占算力 | 维持降级 |

**组合**：`I3+I10（W1）→ I12(a)+E0-7（W2 内）→ I1 训练+I11 重构（W2–3）→ I12(b)(c)+I8 客户端（W3–4）→ I5+I9（并行）→ I13 sim（W2–6 后台）→ I2/I6 → I4`。

## 3. 新增创新点详述

### 3.1 I11 Tool-Routed Control Plane（工具路由控制平面，P1）

**动机**：迭代 B 的 ReflexShell 已隐含「多层反射 + 调度」结构，但反射层、I13 专科、原 I7 深度验证、I12 规划层各自为政会重新长出隐式耦合。工具调用隐喻给出的工程纪律：**显式注册、显式预算、显式仲裁、显式回退**。同时 README §6 把交互延迟与动作统计作为可信度维度——每次工具调用的延迟都必须可记录、可归因。

**与现有做法的差异**：
- vs TabTabTab LLM agent：其在 180 s 墙钟下被实测否决；I11 回路内**无 LLM**，路由是编译期映射表（phase → 工具序列），开销 <10 ms。
- vs TabTabTab orchestrator（独立 H20 进程喂子任务序列）：I11 是进程内路由，省 1×H20/机（24 卡场景省 8 卡）且工具可按 phase 选择性启用。
- vs ReKep：ReKep 用 VLM 离线生成约束、在线求解——同构思想，但 I11 的「约束/阶段库」来自 I1 阶段头与离线挖掘，而非现场 VLM。
- 官方佐证：unitree_sim_isaaclab 自带 MCP server/agent_tools；Thinker-RSI 的 S2/S1/S0 三系统是同一形态的人形级先例。

**工具注册表（v1，延迟预算为目标值，E0-6 实测校准）**：

| 工具 | 职责 | 预算 p95 | 回退 | 来源 |
|---|---|---|---|---|
| `vla_chunk` | 常规 reach/approach/grasp 动作 chunk | 650 ms | 上次缓存 chunk + coasting | I1 底座 VLA |
| `gripper_sup` | 闭爪/卡死/空抓监督（最高优先级反射） | 2 ms | 保守阈值 | I3 |
| `interv_det` | 干扰检测+分类 | 8 ms | 只用本体信号 | I8 |
| `traj_shaper` | chunk 时间重参数化/边界融合 | 6 ms | 直通（退化为原始 chunk） | I12(a) |
| `wp_tracker` | 航路点跟踪（局部 MPC/样条+IK+碰撞） | 80 ms | 样条直出 | I12(b) |
| `react_traj` | 干扰响应轨迹（撤退/悬停/搜索） | 15 ms（解析样条） | safe-pause | I12(c) |
| `recovery` | 恢复专科策略 | 10 ms | react_traj | I13 |
| `depth_ver` | 深度/3D 完成确认（按需） | 120 ms | 跳过验证 | 原 I7 |
| `logger` | 逐步落盘（obs/动作/事件/延迟） | 1 ms | 丢弃 | I9 |

**路由语义与仲裁**：phase 头输出当前阶段+置信度 → 查映射表得默认工具序列；L1（夹爪）事件可**抢占**；预算仲裁按序列 Σp95 ≤ 700 ms 软限 / 900 ms 硬限，超限先降 `depth_ver`、再降 `wp_tracker`→样条；每类事件最小间隔 1 s、每 episode 回退上限 R=4（沿用 I8 防抖）。

**落地步骤**：① 把迭代 B 的 `ReflexShell` 三个方法重构为注册表+路由器（1 天）；② 接入 I3/I8/I12(a)；③ 预算仲裁+回退链；④ 8 端口并发与 reset 隔离验证（README §5 硬要求：每端口独立实例，注册表全局无状态、线程安全）。
**门禁（H8）**：路由开销 <10 ms p95；8 端口 p95 偏差 <20%；路由决策与 phase 头离线真值一致率 ≥95%；CI 门禁全绿。
**风险**：预算表失真（E0-6 实测校准）；多端口下实例状态泄漏（mock 验证）；工程复杂度（严格限定 v1 只收纳已有反射，不为收纳而收纳）。

### 3.2 I12 Planner-in-the-Loop Trajectory Layer（规划器在环轨迹层，P1，本轮单点押注）

**动机**：(i) 策略原始输出方向反转率 61–69%（遥操 <1%）且提交动作原样执行——反转率与动作统计规律是 README §6 明示的可信度维度，也是物理抖动来源；(ii) TabTabTab 证明开环误差不预测闭环、其缓解手段只有「移植同一滤波」；(iii) I8 检测到干扰后的 0.5–1 s 窗口目前只有安全暂停/velocity-coasting，缺少**既安全又推进**的执行手段。三者都是运动规划的教科书领地，且公开方案（含头部）全部留白。

**三级递进（每级独立上线、独立收益）**：
- **(a) 提交侧输出整形（3–5 天，零训练）**：对每个返回 chunk 做时间重参数化——以 chunk 动作为路点拟合速度/加速度受限的五次样条（或短时域 trajopt），30 Hz 重采样；chunk 边界用上一 chunk 尾部 4–6 tick 做位置/速度连续的 C1/C2 融合。**不改变路点语义（平均路径偏差 <5 mm），只改时间参数化与边界连续性**；接触敏感阶段（phase1 grasp）用保守 profile（更短的融合窗）防过平滑伤精度。
- **(b) 航路点跟踪（1–2 周）**：chunk → EE 航路点（FK），局部 MPC/cuRobo 跟踪执行：约束=桌面平面碰撞+双臂自碰撞+关节限速；跟丢/超时回退 (a) 样条。cuRobo 捆绑 G1 但需用 `g1_d_with_dex1_1.urdf` 自组 Dex1 碰撞球；Apache-2.0 友好。
- **(c) 干扰响应轨迹（1 周内，解析版可更早）**：`pose_displaced` → 沿远离扰动源方向的平滑撤退样条（升 8 cm + 退 10 cm，200 ms 内生成）；`occluded` → 减速悬停（found34 velocity-coasting 的样条版）；`target_lost` → 工作区内结构化螺旋/扫掠重捕获搜索，与 VLA 重查询并行。事件→轨迹 ≤200 ms，由 `react_traj` 工具执行。

**证据链**：Unitree 滤波通带数据（30 Hz 下 7–15 Hz 仅存 20–32%——说明系统对抖动敏感且滤波是惯例）；ReKep 反应式重规划演示；XMan-VLA 的 chunk-观测时间戳对齐配方；cuRoboV2 B-spline 力矩受限平滑。
**门禁（H9）**：反转率 <10%、边界 jerk −80%、无干扰成功率降幅 ≤2 pt、步骤分代理 +≥3、碰撞 0（全部在 MockEvalFarm/回放口径）。
**风险与缓解**：过平滑伤接触相位 → 按阶段 profile + 接触阶段旁路；EE/joint 空间不一致 → 全栈统一 joint 声明、EE 仅内部；cuRobo G1+Dex1 配置缺位 → (a)(c) 纯解析不依赖 cuRobo，(b) 后置。

### 3.3 I13 RL Recovery Specialist（RL 恢复专科，P2，基建提前）

**动机**：模仿数据全是成功演示，恢复行为结构性缺失（瓶颈 2/7/9）；RL 恰擅长「失败状态免费、成功可自动判定、大量并行试验」。RL 收缩到恢复专科的三重理由：(i) iRe-VLA 证明大 VLA 在线 RL 不稳定；(ii) sim-real 余弦 0.67 决定只能迁移**短时域、本体主导**的行为；(iii) 恢复行为的成功判据（重新抓住/回到参考轨迹）在仿真中可严格判定，而 32 任务的通用奖励不可信。

**仿真与基建（全部官方件）**：unitree_sim_isaaclab，`--robot_type g1d --enable_dex1_dds` + 桌面 pick-place 场景；**sim 控制 API** 实现干扰注入套件（种子化 reset + 同步 object/reward 状态）：

| 注入事件 | 对应官方泛化类 | 参数化 |
|---|---|---|
| 目标/干扰物传送、移除、换物 | position / distractors / unseen | 位置随机游走、瞬间换 mesh |
| 臂部冲击（EE 施加冲量/持续力） | **human interfering mid-task** | 冲量 2–8 N·s、方向随机、相位随机 |
| 工作区上方遮挡板 | background/视线 | 面积 20–60%、时长 0.5–2 s |
| 夹爪宽度/延迟扰动 | 接口鲁棒 | 命令-实际偏差、控制延迟 0–100 ms（范围来自官方 sysid 辨识） |

**策略与训练**：v1 观测=双臂 joint+EE pose+夹爪宽度+最近 k 动作+（I8 事件 one-hot+phase id），动作=EE 增量序列（≤2 s 视野），网络=2–4 层 MLP/小 transformer（<5 M），30 Hz 输出；v2 加 96 px 腕部裁剪图。算法：Isaac Lab 内 PPO（RSL-RL）；奖励 = +2 抓取成功（宽度<阈值且保持）+3 放置成功（区域+静止判定）+0.5·EE→目标进度 −0.1 jerk −1 掉落 −0.05 碰撞 −0.02/步时间惩罚 +1 干扰后再抓成功；域随机化=质量/摩擦/armature（sysid 范围）/相机位姿抖动/控制延迟。**底座 VLA 全程冻结**（FARVLA 式残差：仅当路由器激活 `recovery` 时接管 ≤2 s，然后交还）。课程：干扰概率 0→1、幅值递增；离线起点=I9 挖掘的恢复片段 AWR 预热。
**部署**：注册为 I11 工具，被 I8 事件调用；可选把转移蒸馏进 I1 phase 头回退边监督。CAPO 提示的第二条路（把真机评测中的人为纠正直接作 RL 信号）暂列为观察项——依赖官方数据条款，不进本轮计划。
**门禁（H10）**：仿真 5 类干扰套件恢复 ≥60%；MockEvalFarm chaos 注入下「干扰→恢复」0%→≥50%；阈值迁移后回放 flights 检测率 ≥80%/误报 <10%。
**风险与缓解**：sim-real 差距 → 本体主导 v1 + sysid 域随机化 + 只做 ≤2 s 短时域行为；奖励 hack → 成功判据全部用可验证状态（接触/区域/静止）而非奖励整形；Isaac Sim 许可 → 部署前核验 NVIDIA EULA 对参赛使用的条款（只影响训练侧，部署侧不需要 sim）；RL 不稳 → 小网络+保守 LR+PPO，不做大 VLA 在线 RL。

## 4. 关键伪代码（新增）

### 4.1 I11 工具注册表与确定性路由

```python
@dataclass
class Tool:
    name: str; fn: Callable; p95_ms: float; fallback: str | None; priority: int

REGISTRY = {t.name: t for t in [
    Tool("vla_chunk",    vla.get_chunk,      650, "cached_chunk+coast",  3),
    Tool("gripper_sup",  gripper.check,        2, "conservative",        9),  # 可抢占
    Tool("interv_det",   intervent.detect,     8, "proprio_only",        8),
    Tool("traj_shaper",  traj.shape,           6, "passthrough",         5),
    Tool("wp_tracker",   mpc.track,           80, "spline",              5),
    Tool("react_traj",   traj.react,          15, "safe_pause",          7),
    Tool("recovery",     rec.policy,          10, "react_traj",          6),
    Tool("depth_ver",    d3d.verify,         120, None,                  2),  # 先降级
    Tool("logger",       logger.log,           1, None,                  0),
]}

PHASE_TOOLS = {   # 编译期映射表：路由即查表，无 LLM
    "phase0_approach": ["vla_chunk", "traj_shaper"],
    "phase1_grasp":    ["vla_chunk", "traj_shaper", "gripper_sup"],
    "phase2_place":    ["vla_chunk", "traj_shaper", "depth_ver"],
}
EVENT_TOOLS = {"pose_displaced": ["react_traj"], "occluded": ["react_traj"],
               "grasp_lost": ["recovery"], "target_lost": ["react_traj"]}

class Router:
    def get_action(self, obs):
        seq = list(PHASE_TOOLS.get(self.phase.current(obs), ["vla_chunk", "traj_shaper"]))
        evs = self.budgeted(REGISTRY["interv_det"], obs)
        seq += [t for e in evs for t in EVENT_TOOLS[e.kind]]          # 事件注入
        seq.sort(key=lambda n: -REGISTRY[n].priority)
        while sum(REGISTRY[n].p95_ms for n in seq) > 700 and len(seq) > 1:
            seq.remove(min((n for n in seq if REGISTRY[n].priority < 5),
                           key=lambda n: REGISTRY[n].p95_ms))          # 预算仲裁
        act, trace = self.exec_chain(seq, obs)                        # 逐级回退
        self.logger.log(obs, act, evs, trace)                         # §6 可信度留痕
        return act
```

### 4.2 I12(a) 输出整形 + (c) 响应轨迹

```python
def shape_chunk(chunk, tail, dt=1/30, vlim=None, alim=None, blend=5, profile="free"):
    wp = (tail[-blend:] if tail is not None else []) + list(chunk)    # 边界融合窗
    t0 = fit_quintic_spline(wp, vlim, alim, phase_profile=profile)    # 时间重参数化
    out = t0.resample(dt)                                             # C2 连续，路点语义不变
    assert max(|out.mean - chunk.mean|) < 5e-3                        # 路径偏差门禁
    return out[:len(chunk)]

def react_traj(event, obs, home):
    if event.kind == "pose_displaced":                                # 人为干扰：安全撤退
        d = lift(0.08) + retreat_away_from(diff_centroid(obs.images), 0.10)
        return quintic(obs.ee, obs.ee + d, T=0.8)                     # 200 ms 内生成
    if event.kind == "occluded":
        return decelerate_hold(obs, v_end=0, T=0.5)                   # coasting 样条版
    if event.kind == "target_lost":
        return spiral_search(center=obs.roi, r0=0.05, r1=0.25, T=2.0) # 与 VLA 重查询并行
    return safe_pause(0.5)
```

### 4.3 I13 仿真干扰 RL 主循环

```python
env = SimEnv("Isaac-PickPlace-G1D-Dex1-Table-Joint", robot="g1d",
             sim_api=dict(seed_reset=True, sync_object_state=True, sync_reward_state=True))
CHAOS = [teleport(target, sigma=0.05), remove(target), swap(grasped, distractor),
         ee_impulse(mag=U(2, 8), dir=rand, phase=rand), occluder(area=U(.2, .6)),
         ctrl_delay(U(0, 100)), gripper_jolt(U(0.5, 2.0))]

def reward(s):
    r  = 2.0 * grasp_ok(s) + 3.0 * place_ok(s) + 0.5 * progress(s)
    r += (-1.0 * dropped(s) - 0.05 * collision(s) - 0.02 - 0.1 * jerk(s))
    r += 1.0 * (s.chaos_fired and regrip_ok(s))                      # 恢复专项奖励
    return r

pi = SmallMLP(obs=proprio+k+evt, act=ee_delta, T<=2s)                 # <5M 参数
pi.awr_warmstart(mine_recovery(I9_segments))                          # 离线起点
for it in ppo(pi, env, chaos=CHAOS, p_interv=curriculum(0, 1), dr=sysid_ranges()):
    pi.update(...)                                                    # 底座 VLA 全程冻结
deploy: REGISTRY["recovery"] = pi                                     # I11 工具化
```

## 5. 实验设计与门禁（增量 C）

### 5.1 阶段 0 增补（第 1–2 周）

| 编号 | 内容 | 产出 | 通过标准 |
|---|---|---|---|
| E0-6（新） | I11 延迟预算审计：各工具隔离实测 p50/p95（1 GPU+CPU）与合成预算 | 预算表 v2 | Σp95 ≤700 ms；路由开销 <10 ms |
| E0-7（新） | 反转率/边界 jerk 基线：数据集遥操指纹 vs 我们策略原始输出 vs 整形后（回放口径） | 三组分布报告 | 整形后 <10%；路径偏差 <5 mm |
| E0-8（新） | sim 冒烟：unitree_sim_isaaclab g1d+Dex1 启动；控制 API 种子 reset+传送+冲击事件录制；随机 PPO v0 训 1 任务 | 事件回放集 + v0 恢复率 | v0 仿真内恢复 ≥60%（无视觉） |

### 5.2 阶段 1 机制验证（第 2–4 周，全部在回放/mock 口径）

- **H8（I11）**：8 端口 mock 下 p95 偏差 <20%、reset 隔离零泄漏、路由一致率 ≥95%。
- **H9（I12）**：E0-7 三组对比 + MockEvalFarm 无干扰 A/B（成功率降幅 ≤2 pt、步骤分代理 +≥3）+ 碰撞 0。
- **H10（I13）**：chaos 注入下「干扰→恢复」0%→≥50%；阈值迁移回放 flights 检测率 ≥80%/误报 <10%。
- H1–H7 门禁不变（迭代 B §5.2）。

### 5.3 阶段 2 真机（第 4–8 周）

- slot A/B：I12 整形 on/off（预注册：成功率、步骤分、每步延迟、反转率）；干扰场景专项 slot：I8+I12(c) 与 I13 上/下线对比。
- Runs 页上线后：头部模型动作反转率统计（若头部亦高反转，I12 差异化扩大）+ 干扰崩溃率（校准 ~20% 权重）。
- 停止/回退规则沿用：p95 恶化或步骤分降 >2 立即回退；整形层设一键旁路（passthrough）。

## 6. 资源、许可与时间表（增量）

| 项目 | 需求 | 说明 |
|---|---|---|
| 数据 | 沿用迭代 B；新增 E0-8 事件回放集（自产） | I13 离线起点用 I9 挖掘片段 |
| 计算 | W1–2：1 GPU（E0-6/7/8）；I13 训练：1×24GB+（Isaac Sim 6.2 需驱动 ≥580，Py3.12/CUDA13 环境，Docker）；I1/I12 不新增 | cuRobo/IsaacLab 均 Apache/BSD 生态，Isaac Sim 部署侧不依赖 |
| 许可 | cuRobo Apache-2.0、g1 资产 BSD-3、unitree_sim_isaaclab 见仓库 LICENSE；**Isaac Sim EULA 参赛训练使用条款待核**；评测观测训练回灌条款仍开放 | 部署侧无 sim 依赖，许可风险限于训练环境 |
| 时间 | W1：I3+I10+E0-6/7；W2：I12(a) 上线+E0-8+I13 基建启动；W2–3：I1 训练+I11 重构；W3–4：I12(b)(c)+I8 客户端；W4–8：I13 v1–v2+真机 slot | 每阶段门禁见 §5 |

## 7. 风险登记（增量）

| 风险 | 影响 | 应对 |
|---|---|---|
| I12 过平滑伤接触精度 | 抓取/插入成功率反降 | 按阶段 profile、接触相位旁路、路径偏差 <5 mm 硬门禁；一键 passthrough |
| cuRobo 无现成 G1+Dex1 碰撞配置 | (b) 级延期 | (a)(c) 纯解析不依赖 cuRobo；用 g1_d_with_dex1_1.urdf 自组；mock 先行 |
| sim-real 迁移失败（0.67 差距） | I13 训练版收益落空 | v1 本体主导+短时域；sysid 域随机化；客户端反射版（I8+I12(c)）保底 |
| Isaac Sim EULA 限制 | 训练合规风险 | 上线前核验条款；必要时迁移 Isaac Lab 开源核/其他 G1 仿真 |
| I13 奖励 hack | 学会骗判据 | 成功判据只用品等可验证状态；mock+真机双重验收 |
| 路由预算失真/多端口状态泄漏 | 可信度分反噬 | E0-6 实测校准；8 端口 mock 隔离测试为提交前置门禁 |
| 榜单/规则未直读部分 | 口径偏差 | 关键决策前再核对官方实时页/飞书规则手册 |

## 8. 本轮押注（一句话）

**本轮最值得押注的创新点：I12 规划器在环轨迹层的 (a)+(c) 两级——用零训练的提交侧输出整形把「动作统计规律」这一被官方明示的评分维度从病理（反转率 61–69%）变成得分项，并用解析响应轨迹填补干扰检测后 0.5–1 s 的执行空白；它与 I8/I1/I13 以 I11 工具路由平面无缝组装，数天内即可在回放与 mock 上验证（E0-7），是当前风险收益比最高的新杠杆，而主押注 I1 与 RL 恢复专科 I13 均以此为执行底座。**
<!-- ARTIFACT:END -->
