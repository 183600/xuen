# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 迭代 D（UniBot-V1 参赛策略研究；灵感词：ROS / 真机评测 / 基准测试）

> 检索日期：2026-12-30。迭代 A/B/C 确立的「证据 → 假设 → 创新清单 → 押注」格式、I1 主押注、I3+I10 底座与 I11/I12/I13 全部**保留并深化**；本轮按新灵感词新增 I14/I15/I16 三个创新点，正式修剪「ROS 2 进 30 Hz 热路径」与「自建真机评测台」，I4 降入观察池，I5 获得本赛独有的定量深化（chunk 执行语义 + 观测预测推测执行）。前序 DIM-MW/Geo-Flex-GNN 维持删除。

## 1. 赛事情报核实（截至 2026-12-30，本轮全部直读或 API 核验）

### 1.1 官方设定复核（不变项与接口细节）

- **挑战页直读复核**：32 任务 / 32,000 演示 / 169 h 不变；参赛流程复核（注册→「提交模型」登记→「提交测试」预约时段→按示例仓库把模型部署为 observation→action API→预约时段评测系统**自动连接我方服务在真机上测试**→成功率与步骤分自动计算并实时上排行榜）。确认「评测机器人不可触」：真机评测完全发生在官方侧，我方只暴露端口（[挑战页](https://unibot.unitree.com/challenges.html)）。
- **排行榜/Runs**：仍 "Coming Soon"（本轮直读）；DDG 快照复检无有效命中 → 榜单数字继续沿用迭代 B 索引快照（MolmoAct 29.7%/39.0、WALLOSS 28.5%/38.9、DreamZero 27.9%，以官方实时页为准）。
- **HF 合集直读**：32 仓库仍 Updated Oct 14，单任务 969–1,530 eps（ColorArrangement 1.53k 最多、PaperCupStacking 969 最少），合集 Updated Sep 11——与迭代 C 一致。
- **unibot_submission 仓库历史（GitHub API 直读）**：全仓库仅 2 个 commit——2026-07-10 "first commit"、**2026-08-21 "version 2, support observation-based frame-skipping stacking, image sc…"**。即现 README 的 `obs_delta_indices` 任意偏移堆叠 + `image_resize` 均为 8 月版 v2 特性，12 月无接口变更（迭代 A–C 对 §1–§6 的复核结论继续成立；README 本轮 raw 直读全文无变化）。
- **unitree_sim_isaaclab**：最近 commit 2026-12-23 "Fixed known issues"（12-03 update README）——小修，无破坏性变化，迭代 C 的 g1d+Dex1/sim 控制 API/sysid 结论沿用。

### 1.2 本轮重大新发现（全部直读/API 核验）

1. **接口 chunk 执行语义（对本轮三个灵感词全部关键）**：README §3 明文——返回的动作数组「index 0 先执行、其余依序执行，**直到评测器再次调用 get_action**」。即评测器把我方返回的**整个 chunk 开环执行完**才发起下一次调用。两个一阶推论（待实测校准）：
   - (i) I12(a) 输出整形完全在我方手里：chunk 内部的时间参数化就是我方输出，执行侧无任何滤波（§6 只记录不修改）；
   - (ii) **干扰反应下界 = 当前 chunk 剩余步数 + 检测延迟**（T_a=8 @30 Hz ≈ 233–267 ms）；且若每步调用延迟 ~650–1000 ms（迭代 B 已录 ~1 s/调用量级），「chunk 覆盖 ~267 ms 运动 + 等待下一次调用」的占空比问题真实存在（一阶估算 21–29%，除非评测器在执行 chunk 期间并行等待下一次响应——README 未写明，`example/run_client.py` 源码可读，列 E0-6a 第一优先）。**`action_chunk_size` 是我方 metadata 里的设计旋钮**：它同时决定干扰反应下界与占空比，这是 I5 首次获得的定量权衡框架。
2. **数据集 = LeRobot v3.0 格式**（[G1_Dex1_ColorArrangement 数据卡](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_ColorArrangement)直读）：parquet + AV1 30 fps、4 相机（head stereo L/R + 双腕 480×640）、**Dex1 夹爪量程 5.5→0.0（开→闭）**、EE pose 有 `gripper_base`/`gripper_torso` 双参考系、含 `state_d435`、`recomputed_ee_valid`，动作含 `base_command`/`pivot`/`gripper_controls` 等；卡面注明 "Created using LeRobot" 并挂官方 visualize_dataset Space。→ LeRobot 生态工具链直接可用于 I9/I10/I16（加载/重放/可视化零适配）；Dex1 量程为 I3 提供权威锚（close≈0、open≈5.5）。
3. **found34 官方评测飞行数据以 MCAP 发布**（[found34-unibot-live-flights](https://huggingface.co/datasets/palontologist/found34-unibot-live-flights)直读：31 episodes，frames+telemetry+**MCAP**+tools）：官方评测的逐步 flight 记录可被完整留存，而 **MCAP 正是 rosbag2 的缺省容器格式**——非 ROS 运行时也能用 ROS 生态工具离线分析。found34 的 Next#4「先本地闭环回放评测器再花真机 slot」与我们 I10 同一结论（Field 验证）。→ I14 的格式先例与合法先例。
4. **真机评测方法论文献（arXiv API 全部核验）**：
   - [AutoEval](https://arxiv.org/abs/2503.24278)（2025-03）：真机评测吞吐问题的代表作（自动复位/24-7 大规模评测）——证明「自建评测台」是重资产方向；
   - [RoboArena](https://arxiv.org/abs/2506.18123)（2025-06）：分布式真机评测 + 成对双盲比较——**可重放性=可比性的核心**，MockEvalFarm 冻结种子设计与之同构；
   - [R2S-Eval](https://arxiv.org/abs/2609.03276)（2026-09）：**real-to-sim 校准 + VLM 偏好评估**，直指「真机评测不稳定、成功率信息量低、重复评测排名会变」——I10 的「回放评测器与官方口径对齐」的现成方法学；
   - [CI-MSE](https://arxiv.org/abs/2606.29898)（2026-06）：**离线验证指标**（zero-shot agent 定位任务关键段 + 动作对齐 MSE）与真机排名相关、优于验证损失——I9/I16「无 slot 时期用回放分数选相邻变体」的直接依据；
   - [Active Real-World Factor-Based Evaluation](https://arxiv.org/abs/2607.14439)（2026-07）：把评测当序贯实验设计、主动选信息量最大的任务因子——I15 的 slot 因子分配策略；
   - [ArmnetBench](https://arxiv.org/abs/2607.24481) / [RoboDojo](https://arxiv.org/abs/2607.04434) / [ATOM-Bench](https://arxiv.org/abs/2606.16826) / [UMI-Bench](https://arxiv.org/abs/2606.10382)：2026 年「真机评测/统一基准/原子技能-组合泛化」是领域主线——生态确认（只登记为方法学参照，不逐个展开）。
5. **ROS 2 实时性文献（arXiv API 核验）**：pub-sub 执行器回调顺序天然非确定（[2606.09203](https://arxiv.org/abs/2606.09203)）；DDS (de)序列化/拷贝/发现开销在共享算力下显著侵蚀时间预算（[2510.11448](https://arxiv.org/abs/2510.11448)）；executor 调度与经典实时调度不匹配（[2408.03696](https://arxiv.org/abs/2408.03696)）；ros2_tracing 提供低开销追踪（[2201.00393](https://arxiv.org/abs/2201.00393)）。→ 支持修剪「ROS 2 进热路径」，确立「ROS 2 = 外围遥测/回放/调试设施」定位（注：MCAP 有官方 python 库，**不装 ROS 也能写**）。
6. **[MolmoB0T](https://arxiv.org/abs/2603.16861)（2026-03）**：纯大规模仿真合成数据零样本迁移真机——对 I6（辅助预训练）与 I13 的域随机化路线是正向证据（本轮只登记，不动优先级）。

### 1.3 勘误与诚实记录

- DDG 复检榜单再次失败（返回页面无 snippet 命中）→ 榜单数字保持「索引快照」标注，所有榜单结论仍以官方实时页为准。
- AutoEval 首查词错误（`ti:AutoEval AND abs:manipulation` 返回空），改 `ti:"AutoEval"` 后命中 2503.24278——沿用迭代 C 教训：arXiv 查询要短、字段要准。
- 飞书规则手册仍未直读；README §3 的「chunk 执行与下一次推理是否流水线重叠」未写明——均列为开放项，不做断言。

## 2. 头部瓶颈拆解（D 版：迭代 C 的九条保留 + 一条升格）

1–9 保留（同迭代 C，不重述）：①多任务提示/长程阶段塌缩 ②训练/评测分布错配 ③180 s 墙钟+远程 API+8 机并发 ④相机/外观域偏移 ⑤执行器标定与接触精度 ⑥数据标注粒度粗+质量不均 ⑦干扰恢复缺失 ⑧chunk 边界与输出运动学病理 ⑨0.5–1 s 响应窗口没有响应动作。

10. **（本轮升格）评测标尺问题**：官方排行榜/runs 未开放、真机 slot 稀缺且机器人不可触（远程 API）、本地回放与官方口径未对齐。在「头部 <30%」的区间，迭代速度由标尺决定：TabTabTab 靠 13 周真机 slot 硬烧；found34 靠 flight 回放+审计自建标尺（其 T06 从 30→60/100 的每一步修复都来自本地诊断，且其 Next 列表把「回放评测器」排第 4）。**标尺已是参赛者之间拉开差距的显性变量，而公开方案无一把它当作一等研究对象。** 瓶颈 ⑧/⑨ 的验证（E0-7）、瓶颈 ⑦ 的验收（H10）、I1 的底座选择（E0-9）全部压在这一条上。

## 3. 灵感词落点与本轮假设

- **ROS** → **I14 ROS 2 外围遥测设施（MCAP/rosbag2 为骨架，热路径零 ROS）**：episode 遥测以 MCAP 落盘（官方 flight 数据即此格式，found34 已示范合法留存），ros2_tracing 式步级计时，Foxglove 离线重演；LeRobot v3.0（parquet+AV1）↔ MCAP 互转衔接数据侧。**「ROS 2 不进 30 Hz 热路径」正式修剪为架构原则第二条**（DDS 开销+执行器非确定性文献 + I11 进程内路由已覆盖其收益；提交镜像仅 README 列出的 numpy/msgpack/websockets/Pillow）。
- **真机评测** → **I15 真机 slot 纪律协议**：pre-flight 电池（token 握手/延迟冒烟/动作 schema/相机指纹/夹爪 FSM）、配对交错 A/B + 预注册功效、slot 内多假设承载（found34 单 slot 挖出 4 个 bug 的教训）、飞行记录全量留存（I14 格式）、任务因子按信息量排序（Active Eval）。**「自建真机评测台」正式修剪**（AutoEval/ArmnetBench 证明是重资产方向；且规则上机器人不可触）。
- **基准测试** → **I16 冻结基准与底座横评**：MockEvalFarm 固化 8 任务 × 20 eps 冻结种子（DARA 式可重放）、四指标（成功率/步骤分代理/动作反转率/延迟 p95）+ CI 回归门禁、E0-9 底座横评（LeRobot 直接加载 32 仓库，四底座统一配方）、R2S-Eval 式「官方场景复刻校准」、CI-MSE 作为无 slot 时期的相邻变体辅助判据。

**可证伪假设（H1–H10 保留，H14 新增，H11–H13 本轮新增）：**
- **H11**（ROS/I14）：遥测写入 <3 ms/步 p95；episode 100% 可重演（MCAP 重演与在线日志一致）；LeRobot↔MCAP 互转抽样无损；提交镜像无 ROS 依赖（干净容器直接跑）。
- **H12**（真机评测/I15）：pre-flight ≤5 分钟、注入故障（相机位移 5%、延迟尖峰、夹爪量纲错误）检出率 ≥90%；配对 A/B 在预注册功效模拟下 n=60 对对 ≥10 pt 差异功效 ≥80%（不足即停止判读）；每次 slot 预注册承载 ≥3 个假设。
- **H13**（基准/I16）：冻结套件在 ≥3 个底座上成功率极差 ≥10 pt（有区分度）；与官方快照可比处 Spearman ≥0.6；CI 门禁对人工注入的回归样本（成功率 −2 pt / 反转率 >10% / 延迟 p95 恶化）检出率 100%。
- **H14**（接口/I5 深化）：观测预测推测执行在回放口径下命中率 ≥70%、命中时每周期等效延迟 <50 ms；预测偏差超阈自动丢弃预计算结果重算，**绝不返回基于陈旧观测的动作**（动作正确性门禁不受影响）。

## 4. 本轮创新清单（D 版）

| ID | 创新点 | 灵感词/维度 | 优先级 | 本轮变化 |
|---|---|---|---|---|
| **I16** | **Frozen Benchmark & Substrate Sweep**（冻结套件+四指标 CI 门禁+底座横评+口径校准） | 基准测试 | **P1（新，本轮押注）** | 新增；I10 的标尺子系统，E0-9 决定 I1 底座 |
| **I15** | **Real-Robot Slot Discipline**（pre-flight+配对 A/B+干扰剧本+飞行留存） | 真机评测 | **P1（新）** | 新增；首个真机 slot 前一周落地 |
| **I14** | **MCAP/rosbag2 遥测设施（外围，热路径零 ROS）** | ROS | **P2（新，贯穿）** | 新增；架构原则第二条确立 |
| I5 | 固定声明+内部自适应分块 | 结构+接口 | P1 | **深化升格**：chunk 语义定量（占空比↔反应下界权衡）+ **观测预测推测执行**（H14）——本赛接口独有的免费延迟杠杆 |
| I12 | Planner-in-the-Loop Trajectory Layer | 运动规划 | P1 | 深化：§1.2-1 确认整形全在我方手里；(c) 响应窗口下界修正为「chunk 剩余步+检测延迟」 |
| I11 | Tool-Routed Control Plane | 工具调用 | P1 | 保留；并入架构原则第二条（热路径无 ROS） |
| I9 | Data Quality Flywheel | 数据质量 | P1 | 深化：CI-MSE 为离线质量代理的学术锚 |
| I10 | Rapid Prototyping Loop | 快速原型 | **P0** | 深化：吸收 R2S-Eval 校准法与 CI-MSE；found34 Next#4 独立印证 |
| I1 | Phase+Intervention Policy | 结构+预训练+协作 | **P0 主押注** | 保留；底座选择改由 E0-9 数据驱动 |
| I3 | 夹爪量纲校准+接触状态机 | 标定+接口 | **P0 必做兜底** | 保留；Dex1 量程 5.5→0.0 权威锚（数据卡直读） |
| I8 | Mid-task Intervention Reflex | 人机协作 | P1 | 保留；触发窗口与 I5/I12 联动重定量（E0-6a） |
| I13 | RL Recovery Specialist | 强化学习训练 | P2 | 保留；sim 基建后台推进（官方仓库 12-23 小修无碍） |
| I2 | Calib-Canvas 相机规范化/自标定 | 标定 | P2 | 保留 |
| I7 | 深度/3D 验证（工具化） | 标定+结构 | P2 | 保留（I11 注册表内） |
| I6 | 辅助预训练 | 预训练 | P2 | 保留；MolmoB0T 为域随机化路线正向证据 |
| I4 | 双流双臂专家 | 结构 | **观察池（降级）** | 连续三轮 P3 无新证据：保留 ID、冻结预算，除非双臂任务步骤分单独塌陷证据出现 |

**组合**：`I3+I10+I16 冻结套件（W1）→ E0-6a/E0-11（W1）→ I12(a)+E0-7+E0-9（W2 内）→ I1 训练+I11 重构（W2–3）→ I15 pre-flight v0（首个真机 slot 前一周）→ I12(b)(c)+I8 客户端（W3–4）→ I5 推测执行（W3 起，接口定版后）→ I9（并行）→ I13 sim（W2–6 后台）→ I2/I6 → I14 遥测自 W1 起小步接入 → I4 观察池`。

## 5. 修剪记录（本轮增量）

- **正式修剪「ROS 2 作为运行时/进入 30 Hz 热路径」（架构原则第二条）**：DDS (de)序列化/拷贝/发现开销侵蚀时间预算（2510.11448）+ pub-sub 执行器天然非确定（2606.09203）+ I11 进程内确定性路由已覆盖其全部收益；ROS 的价值收敛到 I14 的离线/外围设施（MCAP 写库有官方 python 实现且不依赖 ROS）。与迭代 C 的「LLM 不进回路」并列。
- **正式修剪「自建真机评测台」**：AutoEval/ArmnetBench 证明是重资产方向（机械臂复位、多工位、长期运维）；且本赛规则下评测机器人在官方侧，我方无法接触。真机评测收敛到 I15 的 slot 纪律 + 官方 flight 数据的离线挖掘。
- **I4 降入观察池**：保留 ID、不再分配时间/算力预算；重启条件=双臂任务步骤分单独塌陷的回放证据。
- 保留迭代 B/C 全部修剪：LLM 实时路由/orchestrator、全任务端到端 sim RL、从零 14B WAM、9B LLM 进 30 Hz 主循环、纯 sim 混训主提升、固定 32 步开环、现场标定板依赖、外部视频混训动作。

## 6. 下轮迭代入口（留给下一灵感词）

1. E0-9 结果：四底座 × 冻结套件四指标矩阵 → I1 训练底座定版（含各底座 license 与显存/延迟实测）。
2. E0-6a：run_client.py/PolicyService 源码级确认 chunk 执行时序（是否流水线、每步延迟结构、重询语义）→ I5 推测执行与 I12 参数定版。
3. R2S-Eval 式校准 v0：用已积累的官方 flight 场景在 sim/MockFarm 复刻 2 个，验证回放分与官方分的秩相关（I10 校准线）。
4. 官方 leaderboard/runs 上线后立即执行迭代 C §6.4（头部反转率统计 + 干扰崩溃率校准 ~20% 权重）。

## 7. 来源汇总（检索日期均为 2026-12-30）

**官方/接口/数据（本轮直读或 GitHub API）**
- 挑战页 https://unibot.unitree.com/challenges.html ；排行榜 https://unibot.unitree.com/leaderboard.html （仍 Coming Soon，直读）
- 提交接口 README raw 直读 + 仓库 commit 历史（GitHub API，仅 2 commits：2026-07-10 初版 / 2026-08-21 v2 观测堆叠+resize）：https://github.com/unitreerobotics/unibot_submission
- HF 合集（直读）：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
- LeRobot v3.0 数据卡（直读，Dex1 量程 5.5→0.0、双参考系 EE、visualize Space）：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_ColorArrangement
- found34（PROGRESS.md raw 直读，无新进展 2026-12-22）+ live-flights MCAP 数据集：https://github.com/palontologist/unibot-muscle-memory/blob/main/PROGRESS.md ；https://huggingface.co/datasets/palontologist/found34-unibot-live-flights
- unitree_sim_isaaclab commits（GitHub API，12-23 小修）：https://github.com/unitreerobotics/unitree_sim_isaaclab
- 规则手册（飞书，仍未直读）：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh

**本轮新增文献（arXiv API 核验）**
- 真机评测：AutoEval https://arxiv.org/abs/2503.24278 ；RoboArena https://arxiv.org/abs/2506.18123 ；R2S-Eval https://arxiv.org/abs/2609.03276 ；CI-MSE https://arxiv.org/abs/2606.29898 ；Active Factor Eval https://arxiv.org/abs/2607.14439
- 基准生态（登记）：ArmnetBench https://arxiv.org/abs/2607.24481 ；RoboDojo https://arxiv.org/abs/2607.04434 ；ATOM-Bench https://arxiv.org/abs/2606.16826 ；UMI-Bench https://arxiv.org/abs/2606.10382 ；MolmoB0T https://arxiv.org/abs/2603.16861
- ROS 2 实时性：https://arxiv.org/abs/2606.09203 ；https://arxiv.org/abs/2510.11448 ；https://arxiv.org/abs/2408.03696 ；https://arxiv.org/abs/2201.00393

**沿用（迭代 A/B/C 已入库，本轮未变）**
- TabTabTab 13 周全文本 https://tabtabtab.ai/blog/unibot-challenge ；HubEgo-100K https://arxiv.org/abs/2611.21938 ；InterventionBench https://aclanthology.org/2026.findings-emnlp.698/ ；Science Robotics adv7594 https://www.science.org/doi/10.1126/scirobotics.adv7594 ；组合泛化 https://arxiv.org/abs/2610.15425 ；Unitree 平滑滤波 https://github.com/unitreerobotics/xr_teleoperate/blob/main/teleop/utils/weighted_moving_filter.py ；cuRoboV2 https://github.com/NVlabs/curobo ；ReKep https://arxiv.org/abs/2409.01652 ；Humanoid World https://arxiv.org/abs/2612.11498 ；RL×VLA 八篇（SimpleVLA-RL/iRe-VLA/FARVLA/XMan-VLA/CAPO/PlanSpan/Thinker-RSI/VLA-GAUGE，见迭代 C §7）；VLA-GAUGE https://arxiv.org/abs/2610.16567 ；底座：UnifoLM-VLA-0 / MolmoAct(2) / WALL-OSS-1.0 / DreamZero / FLUX 3 Action
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · 迭代 D（UniBot World Challenge 策略产物）

> 与想法区（迭代 D）配套；来源与检索日期见想法区 §1/§7（2026-12-30 直读或 arXiv API 核验）。
> 结论先行：**保留 I3+I10（第 1 周）与 I1 主押注；本轮单点押注 I16「冻结基准与底座横评」——在排行榜未开放、真机 slot 稀缺、机器人不可触的当下，先用 LeRobot v3.0 数据与冻结种子建立「四指标（成功率/步骤分代理/动作反转率/延迟 p95）+ 与官方口径校准」的本地标尺（E0-9），让 I1 的底座选择与 I11/I12/I13 的每个门禁从「感觉变好」变成「标尺可测」——这是一切其他押注的乘数。同时新增 I15 真机 slot 纪律（首个 slot 前一周落地）与 I14 MCAP 遥测设施（W1 起贯穿，热路径零 ROS）；I5 获得本赛接口独有的深化：chunk 开环执行语义 → 占空比↔反应下界定量权衡 + 观测预测推测执行（H14，等效延迟 650 ms→<50 ms）。正式修剪「ROS 2 进热路径」与「自建真机评测台」。**

## 1. 基线事实卡（增量 D；未列出的沿用迭代 B/C）

| 项目 | 公开数字/事实 | 口径与注意点 |
|---|---|---|
| chunk 执行语义（新） | README §3：返回数组 index 0 先执行、其余依序执行，**直到评测器再次调用 get_action**——整 chunk 开环执行后重询 | 反应下界=chunk 剩余步（T_a=8@30 Hz≈233–267 ms）+检测延迟；`action_chunk_size` 是我方 metadata 旋钮（占空比↔反应性权衡）；是否流水线重叠未写明 → **E0-6a 读 run_client.py 源码定论** |
| 接口仓库历史（新） | 仅 2 commits：2026-07-10 初版、2026-08-21 v2（obs 偏移堆叠+image_resize）；12 月无变更 | 接口自 8 月起稳定；此前 §1–§6 复核结论继续有效 |
| LeRobot v3.0（新） | parquet+AV1 30 fps；4 相机 480×640；**Dex1 量程 5.5→0.0（开→闭）**；EE 双参考系（gripper_base/gripper_torso）；`state_d435`、`recomputed_ee_valid`；动作含 `base_command`/`pivot` | LeRobot 工具链零适配可用（I9/I16）；I3 阈值锚（close≈0/open≈5.5）；注意双参考系勿混用 |
| found34 flights（新） | found34-unibot-live-flights：31 eps，frames+telemetry+**MCAP**+tools；PROGRESS.md 无新进展（2026-12-22） | MCAP=rosbag2 缺省容器：官方 flight 数据可合法留存并离线分析（I14 先例）；其 Next#4 与 I10 同构 |
| 榜单（沿用） | 仍 "Coming Soon"（本轮直读）；DDG 复检失败 | 快照沿用（MolmoAct 29.7/39.0、WALLOSS 28.5/38.9、DreamZero 27.9）；以官方实时页为准 |
| 真机评测文献（新，arXiv API 核验） | AutoEval 2503.24278（自动复位大规模评测）；RoboArena 2506.18123（分布式+成对双盲，可重放=可比性核心）；R2S-Eval 2609.03276（real-to-sim 校准+VLM 偏好，指「真机评测不稳定/成功率信息量低」）；CI-MSE 2606.29898（离线指标与真机排名相关、优于验证损失）；Active Factor Eval 2607.14439（评测=序贯实验设计） | 采用其**方法学形态**而非数字；全部为摘要级核验 |
| ROS 2 文献（新） | pub-sub 执行器天然非确定（2606.09203）；DDS 序列化/拷贝/发现开销侵蚀预算（2510.11448）；executor≠经典实时调度（2408.03696）；ros2_tracing 低开销追踪（2201.00393） | 支撑「热路径零 ROS」修剪；MCAP 有官方 python 库、无 ROS 依赖 |
| 生态登记（新） | ArmnetBench/RoboDojo/ATOM-Bench/UMI-Bench（2026 真机/统一基准主线）；MolmoB0T 2603.16861（大规模 sim 合成数据零样本迁移） | MolmoB0T 为 I6/I13 域随机化正向证据；其余仅方法学参照 |
| 官方仿真（沿用） | unitree_sim_isaaclab 最近 commit 2026-12-23 "Fixed known issues" | 迭代 C 的 g1d+Dex1/sim 控制 API/sysid/MCP 结论不变 |

## 2. 创新清单与评分（迭代 D）

| ID | 创新点 | 灵感词 | 优先级 | 预估收益 | 成本/周期 | 主要风险 | 结论 |
|---|---|---|---|---|---|---|---|
| **I16** | 冻结基准与底座横评（四指标+CI 门禁+口径校准） | 基准测试 | **P1（新，本轮押注）** | 迭代速度 ×3–5；底座选择数据化；回归拦截 100%（注入样本） | 套件 2 天+管道 2 天+横评 3–4 GPU 日 | 套件代表性；mock 与官方口径脱节 | **本轮单点押注**；E0-9 |
| **I15** | 真机 slot 纪律（pre-flight+配对 A/B+干扰剧本） | 真机评测 | **P1（新）** | slot 利用率 ×3；伪结论归零 | 电池 v0 3 天+协议 1 周 | pre-flight 漏检；功效不足 | 首个真机 slot 前一周落地 |
| **I14** | MCAP/rosbag2 遥测设施（外围） | ROS | **P2（新，贯穿）** | 全链路可归因；I9/I10/I15 数据底座 | 写库 2 天+互转 2 天 | 写入抖动 | W1 起小步接入；热路径零 ROS |
| I5 | 自适应分块+**观测预测推测执行** | 结构+接口 | P1（升格） | 等效每周期延迟 650 ms→<50 ms（命中时）；步骤分代理 +3–6 | 1 周（接口定版后） | 预测偏差返回陈旧动作 | H14 硬门禁：偏差超阈必重算 |
| I3 | 夹爪量纲校准+接触状态机 | 标定+接口 | **P0** | 未闭爪/空抓 −50%；细活步骤分 +3–8 | 3–5 天零 GPU | 阈值跨任务漂移 | 立即；Dex1 量程权威锚已入库 |
| I10 | Rapid Prototyping Loop | 快速原型 | **P0** | 迭代 ×3–5；R2S-Eval 校准后回放分可信 | 1–1.5 周，1 GPU | 秩相关不足→校准兜底 | 立即；吸收 I16/I15 子系统 |
| I1 | Phase+Intervention Policy | 结构+协作 | **P0 主押注** | 成功率 +5–10 pt | 1–2 卡 2–3 周 | 阶段标签噪声 | 主押注；底座由 E0-9 定 |
| I11 | Tool-Routed Control Plane | 工具调用 | P1 | 架构复利；路由 <10 ms | 3–5 天 | 预算失真/并发泄漏 | W2–3 与 I1 同步重构 |
| I12 | Planner-in-the-Loop Trajectory Layer | 运动规划 | P1 | 反转率 61–69%→<10%；边界 jerk −80% | (a) 3–5 天零训练 | 过平滑伤接触 | (a) 立即；(b)(c) W3–4 |
| I8 | Mid-task Intervention Reflex | 人机协作 | P1 | 干扰场景 <10%→≥25% | 客户端版 3–5 天 | 误报打断 | 保留；窗口下界已修正（E0-6a 定量） |
| I9 | Data Quality Flywheel | 数据质量 | P1 | held-out +≥3 pt | 1 周 CPU+1 卡 | 质量代理脱节 | 保留；CI-MSE 为学术锚 |
| I13 | RL Recovery Specialist | 强化学习训练 | P2 | 干扰→恢复 0%→≥50%（mock 口径） | sim 基建 1–2 周+训练 2–3 周 | sim-real 差距 | W2 起后台；E0-8 先行 |
| I2 | Calib-Canvas | 标定 | P2 | 扰动降幅 <20% | 1 卡 2 周 | 标定不可观 | 保留 |
| I7 | 深度/3D 验证（工具化） | 标定+结构 | P2 | 完成确认/干扰物分辨 | 按需 | 透明物体 | I11 注册表内 |
| I6 | 辅助预训练 | 预训练 | P2 | 表征/物理一致性 | 4–8 卡多周 | 周期不匹配 | 保留；MolmoB0T 正向证据 |
| I4 | 双流双臂专家 | 结构 | **观察池** | 双臂细活 | 冻结预算 | 挤占算力 | 重启需双臂塌陷证据 |

**组合**：`I3+I10+I16 套件（W1）→ E0-6a/E0-11（W1）→ I12(a)+E0-7+E0-9（W2 内）→ I1 训练+I11 重构（W2–3）→ I15 pre-flight（首个 slot 前）→ I12(b)(c)+I8（W3–4）→ I5 推测执行（W3 起）→ I9（并行）→ I13 sim（W2–6 后台）→ I2/I6 → I14 贯穿 → I4 观察池`。

## 3. 新增创新点详述

### 3.1 I16 Frozen Benchmark & Substrate Sweep（冻结基准与底座横评，P1，本轮押注）

**动机**：瓶颈 10（评测标尺）。官方排行榜/runs 未开放、真机 slot 稀缺且机器人不可触；而 I1 底座选择、I11/I12/I13 的每个门禁都需要一把与官方口径强相关的本地标尺。CI-MSE 证明「验证损失与真机排名脱节」——不能拿 loss 选模型；R2S-Eval 证明「真机评测不稳定、成功率信息量低」——必须补步骤级指标；RoboArena 证明「可重放性=可比性核心」——冻结种子是前提。

**与现有做法的差异**：
- vs TabTabTab（公开团队）：其迭代靠大量真机 slot 硬烧，无公开本地基准；I16 用冻结回放套件把「相邻变体选择」从真机搬到本地（CI-MSE 的核心主张）。
- vs found34：其审计/回放脚本是专用化的（supervisor 审计、T06 视觉门控）；I16 是统一四指标、可跨版本回归的通用标尺，且增加「与官方口径校准」环节（R2S-Eval 式）。
- vs 学术基准（LIBERO/SimplerEnv 等）：任务集/接口/相机布置与本赛不同，不能直接充当标尺——必须自有套件，但**借用其方法学**（冻结种子、分层任务、指纹指标）。

**设计（四层）**：
1. **冻结套件**：8 任务分层覆盖难易谱（ColorArrangement/StackBowls/PaperCupStacking/PlugCharger/Unlock/StoreEarphones/ConveyorSorting/FoldTowel）× 20 eps × 冻结种子（任务/episode 双层哈希，DARA 式可重放）；每两周轮换 2 任务防过拟合套件本身。
2. **四指标**：成功率、步骤分代理（各任务得分点判定，复用 I10 ReplayEvaluator）、**动作反转率+jerk**（E0-7 指纹，对齐 README §6「返回动作统计规律」）、**延迟 p50/p95**（§6「每步延迟及波动」）。
3. **CI 门禁**：与上一版通过套件的 diff —— 成功率降 >2 pt 或反转率 >10% 或延迟 p95 >900 ms 或碰撞 >0 → 拒绝合并；全部指标写入版本库（每次提交一条基准记录，可画趋势）。
4. **口径校准**：(i) E0-9 底座横评——UnifoLM-VLA-0（同机器人家族）/ MolmoAct(2) / WALL-OSS-1.0 / DreamZero 经**统一 LoRA 配方**在 32 任务子集上微调后跑冻结套件，选底座；(ii) R2S-Eval 式复刻——官方 flight 场景（found34 已示范可留存为 MCAP）在 sim/MockFarm 复刻 ≥2 个，校准回放分与官方分的秩相关（目标 Spearman ≥0.6）；(iii) CI-MSE 作为无 slot 时期的相邻变体辅助判据（零 slot 成本）。

**落地步骤**：① 套件 v1 冻结（2 天）；② 四指标管道（复用 E0-7，2 天）；③ E0-9 横评（3–4 GPU 日）；④ CI 门禁接入（1 天）；⑤ 校准 v0（flight 数据积累后 1 周）。
**门禁（H13）**：区分度 ≥10 pt 极差；Spearman ≥0.6（可比处）；注入回归样本检出 100%。
**风险**：套件代表性不足 → 分层+轮换；mock 与官方差距 → 校准项兜底 + 关键决策以真机 slot 终审；底座许可 → 逐个核验 license（Apache/MIT/研究限制）。

### 3.2 I15 Real-Robot Slot Discipline（真机 slot 纪律协议，P1）

**动机**：真机评测是本赛最稀缺资源（预约制、机器人不可触、结果一次性），而 found34 单个 slot 挖出 4 个 bug 的经验证明：slot 的价值不在「跑得多」而在「每次带进去多少可判定的假设」。Active Factor Eval 给出因子排序框架；pre-flight 思想来自 SWE CI 与 AutoEval 的「评测自动化」。

**协议（五件套）**：
1. **pre-flight 电池（≤5 min，每次 slot 前必跑）**：token 握手（§4）→ 延迟冒烟（50 步 p95 <900 ms）→ 动作 schema 校验（`run_client` 同款逐项检查）→ 相机指纹（场景哈希+边缘密度：检出位移/遮挡/换场景）→ 夹爪 FSM 自检（Dex1 0–5.5 量纲往返）。
2. **配对交错 A/B**：同一 slot 内 base/cand 按任务配对交错；**预注册**：先跑 bootstrap 功效模拟定 n（n=60 对时对 ≥10 pt 差异目标功效 ≥80%，不足则不判读、只积累）。
3. **任务因子按信息量排序**（Active Eval 思想）：先测相机域偏移、干扰、未见物品等信息量大的因子组合，后测常规位形。
4. **干扰剧本**：`pose_displaced`/`occluded`/`touch-arm` 三剧本固定编排（幅度/相位/时长预注册），事件按钮打点入遥测——I8+I12(c)+I13 的真机验收全靠它。
5. **全量留存与事后归因**：flight JSONL→MCAP（I14）；phase 级失败分类（I1 阶段头+I11 trace 归因）；slot 复盘 ≥3 个预注册假设的判定结论。

**落地步骤**：① 电池 v0（3 天，与 E0-6 并行）；② 功效模拟器（1 天）；③ 剧本与打点（2 天）；④ 归因流水线（复用 I10，2 天）。
**门禁（H12）**：见想法区 §3。
**风险**：电池漏检（相机指纹盲区）→ 漏检案例回流注入库；slot 被官方临时改规则 → 每次开跑前重读规则手册差异。

### 3.3 I14 MCAP/rosbag2 Telemetry Facility（MCAP 遥测设施，P2，外围，贯穿）

**动机**：§6 可信度评分=「每步延迟+波动+动作统计规律」——我方必须对每一步都有自有记录才能归因与自证；官方 flight 数据已被 found34 证明可以 MCAP 形态完整留存；MCAP 有官方 python 库（mcap，Apache-2.0），**不依赖 ROS 运行时**。

**与现有做法的差异**：vs 裸 JSONL（found34 早期）：MCAP 自带时间索引、消息 schema、工具生态（Foxglove/PlotJuggler/rosbag2 离线读）；vs 直接上 ROS 2：无热路径依赖（架构原则第二条），写入异步 buffer 不占预算。

**设计**：
- topics：`/obs/{cam}`（降采样缩略+全帧哈希，省空间）、`/obs/state`（arm/gripper/lower_body）、`/action`（返回 chunk+实际执行步号）、`/router`（I11 trace：phase、工具链、每工具耗时）、`/events`（I8/I3 事件、I15 剧本打点）、`/latency`（每步 get_action 往返，§6 留痕）；
- 写入：异步双 buffer（先保 action/latency/events，丢帧优先级 obs>router），目标 <3 ms/步 p95；
- 互转：LeRobot v3.0（parquet+AV1）↔ MCAP 图像流（衔接 I9/I16；lerobot 库直读 32 仓库）；
- 消费：Foxglove 重演、I10 回放评测、E0-7 指纹、I9 挖掘、I15 归因。

**门禁（H11）**：<3 ms/步 p95；100% 可重演；互转抽样无损；提交镜像零 ROS 依赖。

## 4. 关键伪代码（新增）

### 4.1 I16 冻结基准与 CI 门禁

```python
FREEZE = dict(seed=20261230, tasks=SUBSET8, n_eps=20)          # DARA 式可重放
GATES = dict(success_drop=0.02, rev_rate_max=0.10,
             lat_p95_max=900, collisions_max=0)                 # 任一超限拒绝合并

def run_suite(policy_cls, suite=FREEZE):
    recs = []
    for t in suite.tasks:
        for ep in range(suite.n_eps):
            obs = mockfarm.reset(task=t, ep=ep,
                                 seed=hash2(suite.seed, t, ep))   # 冻结种子
            p = policy_cls(); p.reset()                           # §1 接口语义
            traj = rollout(mockfarm, p, deadline_s=180)           # 180 s 墙钟
            recs.append(dict(task=t, ep=ep,
                success=traj.success,
                step_proxy=step_score(traj),                      # 得分点判定
                rev_rate=fingerprint.rev(traj.actions),           # E0-7 指纹
                jerk=fingerprint.jerk(traj.actions),
                lat_p95=traj.latency_p95))                        # §6 留痕
    return report(recs)                                           # 四指标×任务矩阵

def ci_gate(cur, prev, gates=GATES):                              # 版本级回归判定
    fails = [k for k, v in gates.items() if violated(cur, prev, k, v)]
    benchlog.append(version=GIT_SHA, report=cur, fails=fails)     # 每次提交一条
    return not fails
```

### 4.2 I15 pre-flight 电池 + 配对 slot 规划

```python
def preflight(ep):
    checks = {
      "handshake":      token_ok(ep),                          # §4 token
      "latency_smoke":  p95(query_n(ep, 50)) < 900,            # 延迟冒烟
      "action_schema":  run_client_validate(ep),               # run_client 同款
      "camera_fp":      edge_density_hash(ep.observations)
                        in EXPECTED_BAND,                      # 相机位移/遮挡检出
      "gripper_fsm":    gripper_selftest(0.0, 5.5),            # Dex1 量程往返
    }
    return checks          # 任一 FAIL：slot 降级为冒烟或丢弃，不产判读结论

def paired_plan(tasks, delta=0.10, p0=0.25, target_power=0.8):
    n = 0
    while power_mcnemar(n, delta, p0, sim=2000) < target_power:   # 预注册功效模拟
        n += 10
    return interleave(tasks, n_pairs=n, models=("base", "cand"))  # 交错分配
```

### 4.3 I14 MCAP 遥测写入（异步，无 ROS 依赖）

```python
TOPICS = {"/obs/{cam}": thumb_or_hash,   # 省空间：缩略图+全帧哈希
          "/obs/state":  state_np,       # arm/gripper/lower_body
          "/action":     (chunk, executed_idx),
          "/router":     (phase, tool_chain, per_tool_ms),   # I11 trace
          "/events":     (kind, t, payload),                 # I8/I3/I15 打点
          "/latency":    rt_ms}                              # §6 留痕

class TelemetryWriter:                     # mcap-python，Apache-2.0
    def log(self, topic, payload, t): self.buf.append((topic, payload, t))
    def flush_async(self):                 # 双 buffer：<3 ms/步 p95
        swap(self.buf, self.sink); self.sink.write_to(mcap_file)   # 丢帧序：obs>router
# 离线消费：Foxglove 重演 / I10 回放 / E0-7 指纹 / I9 挖掘 / I15 归因
# 转换：lerobot_v3(parquet+AV1) <-> MCAP(image stream)
```

### 4.4 I5 深化：观测预测推测执行（predicted-obs prefetch）

```python
def cycle():                                        # 评测器执行 chunk[0..Ta) 期间
    obs_hat = predict_obs(last_obs, chunk)          # 短时域预测（本体+运动学即可）
    fut = vla.infer(obs_hat)                        # 预计算下一 chunk（不返回！）
    on_next_call(obs_real):                         # 真实 obs 到达时
        if deviate(obs_hat, obs_real) < THRESH:     # SSIM/本体偏差门
            return fut                              # 等效延迟 <50 ms（命中 ≥70%）
        return vla.infer(obs_real)                  # 超阈必重算：绝不返回陈旧动作
# 权衡旋钮（E0-6a 定版）：T_a ↑ → 占空比 ↑ 但反应下界 ↑（T_a=8→267 ms）
```

## 5. 实验设计与门禁（增量 D）

### 5.1 阶段 0 增补（第 1–2 周）

| 编号 | 内容 | 产出 | 通过标准 |
|---|---|---|---|
| E0-6a（新） | run_client.py/PolicyService 源码级确认 chunk 执行时序（流水线？每步延迟结构？重询语义？） | 时序备忘录 + I5/I12 参数草案 | 语义定论；含推测执行可行性结论 |
| E0-9（新） | 四底座（UnifoLM-VLA-0/MolmoAct/WALL-OSS/DreamZero）统一 LoRA 配方微调后跑冻结套件 | 底座×四指标矩阵 | 极差 ≥10 pt；输出 I1 底座决定 |
| E0-10（新） | pre-flight 电池故障注入（相机位移 5%/延迟尖峰/量纲错误） | 检出率报告 | ≥90%；<5 min |
| E0-11（新） | LeRobot↔MCAP 互转 + 重演一致性 | 一致性报告 | 抽样无损；写入 <3 ms/步 p95 |

### 5.2 阶段 1 门禁（第 2–4 周，回放/mock 口径）

- **H11（I14）**：可重演 100%、互转无损、镜像零 ROS。
- **H12（I15）**：检出率 ≥90%；功效模拟达 n=60/80%；slot 预注册 ≥3 假设。
- **H13（I16）**：区分度 ≥10 pt；Spearman ≥0.6（可比处）；回归样本检出 100%。
- **H14（I5）**：命中率 ≥70%、命中延迟 <50 ms、零陈旧动作。
- H1–H10 门禁不变（迭代 B/C §5）。

### 5.3 阶段 2 真机（第 4–8 周）

- slot 全部走 I15 协议（pre-flight→预注册 A/B→剧本→留存→归因）；I12 整形 on/off、I8+I12(c)+I13 上下线对比沿用迭代 C §5.3，判读一律以预注册功效为前提。
- Runs 页上线后：头部反转率统计 + 干扰崩溃率（迭代 C §6.4）。

## 6. 资源、许可与时间表（增量）

| 项目 | 需求 | 说明 |
|---|---|---|
| 数据 | 冻结套件自产（E0-9 消耗 ~4×LoRA SFT + 8×20 rollouts）；官方 flight 数据（found34 已示范可留存格式） | 校准 v0 依赖 flight 积累 |
| 计算 | E0-9：~3–4 GPU 日（1×24 GB+）；I14/E0-11：CPU 级；其余不新增 | 横评为一次性开销，换取 I1 底座决策 |
| 许可 | LeRobot Apache-2.0；mcap Apache-2.0；Foxglove 社区版条款核验；四底座 license 逐个核验；Isaac Sim EULA（沿用迭代 C） | 全部部署侧不依赖 sim/ROS |
| 时间 | W1：I3+I10+I16 套件+E0-6a/E0-11+I14 写库；W2：I12(a)+E0-7+E0-9+E0-10；W2–3：I1+I11；slot 前一周：I15 v0；W3 起：I5 推测执行；W2–6：I13 后台 | 每阶段门禁见 §5 |

## 7. 风险登记（增量）

| 风险 | 影响 | 应对 |
|---|---|---|
| 冻结套件与官方口径脱节 | 本地最优≠榜单最优 | R2S-Eval 式校准（flight 复刻+秩相关）；关键决策真机 slot 终审 |
| 底座横评被微调配方噪声主导 | 选错底座 | 统一配方+双种子方差报告；差异 <5 pt 视为平手再以效率/许可定 |
| pre-flight 漏检 | 带病 slot 浪费名额 | 漏检案例回流注入库；电池版本随规则更新 |
| 功效不足强行判读 | 伪结论误导方向 | 预注册功效模拟；不足即停止判读、只积累 |
| MCAP 写入抖动伤延迟 | §6 可信度反噬 | 异步双 buffer+丢帧序；<3 ms 门禁；一键关闭 |
| 推测执行返回陈旧动作 | 灾难性执行偏差 | H14 硬门禁：偏差超阈必重算；先在 mock 长跑验证 |
| ROS 2 外围设施被误引入热路径 | 架构原则破坏 | CI 检查提交镜像依赖清单（仅 numpy/msgpack/websockets/Pillow+mcap） |

## 8. 本轮押注（一句话）

**本轮最值得押注的创新点：I16「冻结基准与底座横评」——在排行榜未开放、真机 slot 稀缺、机器人不可触的当下，先用 LeRobot v3.0 数据与冻结种子把「四指标 + 与官方口径校准」的本地标尺立起来（E0-9/E0-6a），让 I1 的底座选择与 I11/I12/I13 的每个门禁都变成可测量的判定；它是其他所有押注的乘数，而 I12(a) 仍是其中最快兑现的得分杠杆、I5 推测执行是最便宜的延迟杠杆。**
<!-- ARTIFACT:END -->
