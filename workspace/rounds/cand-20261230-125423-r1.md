# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 第 1 轮迭代 B（UniBot-V1 参赛策略研究；灵感词：人机协作 / 快速原型 / 数据质量）

> 检索日期：2026-12-30。上一迭代（灵感词：结构优化/预训练/传感器标定）确立的「证据 → 假设 → 创新清单 → 押注」格式与 I1 主押注结论**保留并深化**；本轮按新灵感词扩展 I8/I9/I10 三个创新点，修剪 I4。前序 DIM-MW/Geo-Flex-GNN（多机意图协同、软组织 GNN）继续维持删除。

## 1. 赛事情报核实（截至 2026-12-30，本轮全部直读或交叉核对）

### 1.1 官方设定（官网本轮直读成功）

- **平台与规模**：Unitree G1 + Dex1 夹爪；32 项真实桌面任务（抓取/放置/双手协调）；官方口径 32,000 演示 / 169 小时。数据集 2026-10-15 开源（[Superdata 数据卡](https://superdata-robotai.com/en/datasets/unibot-v1-challenge/)，检索 2026-12-30），HF 合集 32 个 LeRobot v3 仓库，第三方汇总约 33,276 episodes / ~811 GB。
  来源：[挑战赛页](https://unibot.unitree.com/challenges.html)（本轮直读，页脚 © 2026）、[HF 合集](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset)、[Kinetic Blocks 数据卡](https://kineticblocks.com/open-data/unitree-unibot-v1-challenge)（均检索 2026-12-30）。
- **5 类泛化的英文原文（TabTabTab 博客引用规则原文）**："object position, distractors, background, unseen objects and **a human interfering mid-task**"——确认人为干扰 = **任务中途**的人为干预，是 5 类中唯一的**动态**事件；每任务 10 次 × 180 s 分布在这 5 类上（若均分，干扰类约占 2/10 ≈ 20% 权重）。评分 = 平均成功率（主）+ 步骤分（次），单模型完成全部 32 任务。
  来源：[TabTabTab 2026-12-18](https://tabtabtab.ai/blog/unibot-challenge)（本轮全文直读，检索 2026-12-30）。
- **提交流程（官网 8 步）**：邮件注册 → 登录 → 「提交模型」登记 → 「提交测试」预约时段 → 本地部署 observation→action API → 评测系统自动连真机 → 成功率/步骤分自动计算并实时上榜。真机评测：N 台机器人并行（TabTabTab 场次为 8 台、约 4 小时），提交方须从 **8765 起暴露 N 个连续端口**，端口数必须精确等于 N；两种部署模式：每端口独立进程（最稳）或多端口共享推理（须自己实现并发调度与 **reset/历史状态隔离**）。
  来源：[挑战赛页](https://unibot.unitree.com/challenges.html)、[unibot_submission README §5](https://github.com/unitreerobotics/unibot_submission)（本轮全文直读，检索 2026-12-30）。
- **接口（README §1–§3 本轮逐字核实）**：`metadata` 必须含 `control_space`（joint/ee 互斥）、`obs_delta_indices`（键决定发送哪些 obs，值决定时间堆叠，偏移 ≤0 且严格递增，language 必须 [0]）、`image_resize`（cv2.resize）、`action_chunk_size`（每次返回的步数）、`token`（握手 + 每步 `meta.token` 双重校验）。观测含 4 相机（480×640 RGB）+ 双臂 7 维 + 双 EE pose 6 维（base 系）+ 双 gripper + lower_body 15 维 + language。**API 相机键名（cam_left_high 等）与数据集键名（head_stereo_left/right、wrist_left/right）不同**。
- **可信度评分（README §6）**：评测记录每步 `get_action` 延迟及其**波动**、返回动作的**统计规律**，可随成绩一并展示——实时性与动作正常性本身是被评维度。
- **官方将公开全部评测视频**：[Runs 页](https://unibot.unitree.com/runs.html)（本轮直读，页面当前 Coming Soon）声明"所有模型在 UniBot-V1 挑战赛任务上的运行记录……点击详情查看**完整评测视频**"——一旦上线，可免费研究头部模型在各泛化场景（尤其人为干扰）下的真实失败模式。
- **排行榜/Runs 动态渲染**：本轮 curl 探测常见 API 路径均 404、页面表格由 JS 加载；榜单数字仍只能引用搜索引擎索引快照：MolmoAct/DexHacker **29.7%**/39.0、WALLOSS 28.5%/38.9、DreamZero 27.9%。来源：[排行榜](https://unibot.unitree.com/leaderboard.html)索引摘要（检索 2026-12-30，需以官方实时页为准）。

### 1.2 TabTabTab 13 周全文本轮新增细节（此前未入库）

- **训练经济学（附录 E）**：sqrt 采样下最小任务 HangCup 3.18 epoch、最大任务 ToolboxStorage 1.23 epoch（差距 2.6×；均匀采样 6.6×）；global batch 256，14.3 s/step（8×H100），128k steps ≈ 508 h ≈ 21 天，伦敦现货价约 **$6,700**；数据 1,830 万帧 / 667 GB 视频；提交 81k checkpoint。
- **子任务对比是 like-for-like（附录 D）**：32 任务 whole vs subtask 两次 run 同训练步数/batch/lr/sqrt 采样；且**每个 subtask run 有脚本喂正确的子任务序列**（orchestrator 在评测时的作用）。
- **sim replay 筛选率**：872 episodes 一夜生成 → 299 通过严格检查（**34% 通过率**）——数据质量过滤的直接案例。
- **sim-real 嵌入差距**：真机帧 vs 其自身 sim replay 余弦 0.67，**低于**两个不同真机 episode 的 0.77；约一半差距来自相机位置；相机仅移 5% 即降到 0.83。开环误差小（UniFoLM-VLA 10.4 mm）**不预测**闭环成功；闭环执行 <16 步 UniFoLM-VLA 直接失败。
- **平滑滤波指纹**：Unitree `xr_teleoperate`/`unitree_IL_lerobot` 对每条 IK 解做 4 抽头加权滑动平均 `[0.4,0.3,0.2,0.1]`（最新优先）+ IK 大关节变化惩罚；30 Hz 下保留 92% 的 2 Hz 运动、仅 20–32% 的 7–15 Hz 抖动。策略方向反转率 61–69% vs 遥操 <1%。
- **评测现场**：8 机器人并行约 4 小时；部署在阿里云杭州，每台 2×H20（策略）+ 1×H20（orchestrator）= 24 卡；策略调用约 1 s 端到端；live monitor 实时镜像每帧到伦敦，靠它发现右夹爪硬件故障（命令闭合但观测不动）并促成官方修复重测。
- **LLM agentic 路线被否**：推理/泛化令人印象深刻，但思考时间吃掉 180 s 墙钟。
  来源：以上全部 [TabTabTab](https://tabtabtab.ai/blog/unibot-challenge)（检索 2026-12-30）。

### 1.3 found34（palontologist/unibot-muscle-memory）2026-12-22 更新

- 现为 32 任务 **Brain Router**：phase engrams（3 阶段/任务）+ 双臂夹爪接触/宽度监督器 + T06 HSV 颜色伺服闭环（occlusion velocity-coasting、workspace-calibrated slots、explicit visual subgoals）。
- 真机 T06 单任务 slot 修 4 bug 后 7 个长 episode：**2×100、4×60、1×30**（官方步骤分 red 30/green 30/yellow 40）。
- 32 任务监督器审计：**10 任务从未发闭爪**（`close_cmd_max=0.5` vs 策略命令 1.15–4.75）、3 任务有闭爪但 0 次验证保持、6 任务 held-width 尺度不匹配、9 任务 percentile 分段退化（最高 99.9%）、13 任务盲 phase-1/2。修复参数：`close_cmd_max` 用观测命令 2-means 切分、`verified_frames=6`、`gap_on=0.15`、`max_stall_width=4.8`。
- 发布：HF 模型 [found34-muscle-memory](https://huggingface.co/palontologist/found34-muscle-memory) + 真机飞行数据集 [found34-unibot-live-flights](https://huggingface.co/datasets/palontologist/found34-unibot-live-flights)（31 episodes 帧+遥测+MCAP）。
- **其 next 清单（原文）**：contact-event 重分段重训；盲任务加视觉；把颜色伺服泛化为任务无关的 object/target 检测+放置验证；**"Local closed-loop replay evaluator over archived flights before spending live slots"**；数据多样性候选 [HubEgo-100K](https://arxiv.org/abs/2611.21938)。
  来源：[PROGRESS.md](https://github.com/palontologist/unibot-muscle-memory/blob/main/PROGRESS.md)（检索 2026-12-30）。

### 1.4 外部证据（本轮新增，支撑灵感词落点）

- **HubEgo-100K**（arXiv 2611.21938，2026-11-16）：10,124 h 1080p 自我中心视频 + 同步 100 Hz IMU；12,227 贡献者、15,548 环境、11 场景类型、30 工作类别、56 任务类型、35 动作族；72,754 episodes 带机器生成动作/语言标注，**LeRobot + MCAP 格式，CC BY 4.0**。核心发现：**模仿泛化随训练环境/物体多样性增长，而非每环境更多演示**。→ 「数据质量=多样性结构」的外部标度证据 + 免费表征预训练语料候选。
- **InterventionBench**（[EMNLP 2026 Findings](https://aclanthology.org/2026.findings-emnlp.698/)）：mid-task intervention 适应能力是公认评测缺口（LLM agent 域）——具身域同样成立且 UniBot 官方已把它纳入泛化维度，但无公开方案专门处理。
- **Science Robotics**（[adv7594](https://www.science.org/doi/10.1126/scirobotics.adv7594)）：把操作轨迹分解为 **sequential alignment 与 interaction 两阶段** + 检索式泛化，一天学千任务——阶段分解作为学习先验的一级证据。
- **arXiv 2610.15425**：VLA 组合泛化研究——全指令长程模仿在有限技能组合上只有 40.0% ordered 成功，技能重组是长程瓶颈——支持 I1 的子任务/阶段重组路线。
- **干预-恢复的方法先例**：DAgger 类交互式纠错、RL 的 reset-from-failure、以及遥操数据中的隐式重试片段挖掘，均支持 I8 的恢复语料思路（方法学常识，无单一定向来源）。

## 2. 头部瓶颈拆解（更新版：在上一轮 5 条之上新增 2 条，并重排）

1. **多任务提示/长程阶段塌缩**（不变）：whole-task 0/100 vs subtask 31/100；切换时机 17%→90% 才是难点。
2. **训练/评测分布错配（本轮新增，最被低估）**：33k 遥操演示是**干净、基本成功**的轨迹；评测现场一半以上时间处于**失败/被干扰状态**。策略从未学过「抓空了怎么办」「物体被拿走怎么办」「被推了一下怎么办」——这是成功率 30% 天花板的结构性原因之一，尤其在 mid-task 干扰场景（约 20% episode 权重）。
3. **180 s 墙钟 + 远程 API + 8 机并发**（不变）：1 s/调用；chunk 长则开环、短则延迟放大；延迟波动本身被记录为可信度维度。
4. **相机/外观域偏移**（不变，证据加强）：相机位置占 sim-real 嵌入差距一半；FOV 不同→策略几乎不可用。
5. **执行器标定与接触精度**（不变，证据加强）：found34 审计证明是系统性问题，且修复后 T06 步骤分立即可观（2×100）。
6. **数据标注粒度粗 + 质量不均**（合并原第 5 条）：无阶段/接触/成功标签；任务间 2–11 h 不均；percentile 标签 9/32 退化；sqrt 采样只解决数量不均、不解决质量不均。
7. **干扰恢复缺失（本轮单列）**：5 类泛化中唯一动态维度无人公开处理；官方 Runs 页将公开评测视频，届时可量化头部方案在干扰下的崩溃率。

## 3. 灵感词落点与本轮假设

- **人机协作** → 评测语境下具体化为 "human interfering mid-task"：I8 干扰反射层（检测→分类→回退→重捕获）+ 从遥操数据挖掘隐式失败-恢复语料；与 I1 phase 头、I3 接触状态机、I5 重规划调度共享骨架。
- **快速原型** → I10 快速原型回路：回放评估器（先于真机 slot）、N=8 端口 mock + 延迟/干扰注入、CI 式接口门禁、功效分析标准化——评估基础设施是所有创新点的乘数。
- **数据质量** → I9 数据质量飞轮：episode 质量打分 → q-weighted sqrt 采样 → 失败/恢复片段挖掘 → 评测观测飞轮（服务端记录每步 obs）；HubEgo-100K 作为多样性预训练候选（只做表征，不直接混训动作）。

**可证伪假设（H1–H4 保留，H5–H7 新增）：**
- **H1**（保留）：自动阶段标注 + 子任务 prompt 相比 whole-task prompt，32 任务平均成功率 +≥5 pt。
- **H2**（保留）：内置 phase/progress/contact 头替代外部 orchestrator：选择准确率降 ≤5 pt、p95 延迟降 ≥30%、步骤分不降。
- **H3**（保留）：标定感知增强/规范化使 FOV/位姿扰动下成功率降幅 <20%。
- **H4**（保留）：夹爪量纲校准 + 卡死检测使未闭爪/空抓错误率 −50%，细活步骤分 +≥3。
- **H5**（新，人机协作）：干扰增强 + 恢复语料训练后，mid-task 干扰场景成功率从基线（预计 <10%）提升至 ≥25%（或相对 ≥2×）；纯客户端反射版先验证干扰**检测率 ≥80%、误报率 <10%**、检测→重规划延迟 ≤1 s。
- **H6**（新，数据质量）：q-weighted sqrt 采样 vs 纯 sqrt（同底座、同算力、同步数），held-out 场景成功率 +≥3 pt。
- **H7**（新，快速原型）：回放评估器分数与真机 slot 结果在任务级秩相关 ≥0.7；N=8 端口 mock 下 p95 延迟与单端口偏差 <20%。

## 4. 本轮创新清单（深化版；详版见产物区）

| ID | 创新点 | 灵感词/维度 | 优先级 | 本轮变化 |
|---|---|---|---|---|
| I1 | **Phase+Intervention Policy**：阶段语料 + phase/progress/contact 头 + **干预回退语义**（由「Phase-Integrated Policy」升级） | 结构+预训练+人机协作 | **P0 主押注** | 升级：phase 头增加「回退到上一安全阶段/目标重捕获」转移；Science Robotics 与 2610.15425 新证据入库 |
| I3 | 动作/夹爪量纲校准 + 接触状态机 | 标定+接口 | **P0 必做兜底** | 采纳 found34 修复参数（2-means close_cmd_max、verified_frames=6、gap_on=0.15、max_stall_width=4.8） |
| I10 | **Rapid Prototyping Loop**：回放评估器 + 8 端口 mock/延迟注入 + CI 门禁 + 功效分析 | 快速原型 | **P0（新，提前）** | 新增；TabTabTab 首月 0% 惨案与 found34 replay evaluator 计划双佐证；官方 example_env.py 为基座 |
| **I8** | **Mid-task Intervention Reflex**：干扰检测（视觉差分+本体异常+夹爪突变）→分类→阶段回退→重捕获伺服；干扰增强+恢复语料 | 人机协作 | **P1（新，高杠杆）** | 新增；5 类泛化唯一动态维度、~20% 权重、客户端零训练版可先部署 |
| I5 | 固定声明+内部自适应分块 + 多端口共享推理 | 结构+接口 | P1 | 确认调度参数：内部规划 32、服务 16、隔次重算（TabTabTab 实测）；补 reset/状态隔离要求（README §5） |
| I9 | **Data Quality Flywheel**：质量打分→q-weighted sqrt 采样→失败片段挖掘→评测观测飞轮 | 数据质量 | **P1（新）** | 新增；HubEgo-100K 标度证据 + sim replay 34% 通过率案例 |
| I2 | Calib-Canvas 运行时相机几何规范化/自标定 | 传感器标定 | P2 | 保留；cosine 0.67 vs 0.77 与「相机移 5%→0.83」量化入库 |
| I7 | 标定立体深度 token + 3D 阶段验证 | 标定+结构 | P2 | 保留（服务 I1/I8 的完成确认） |
| I6 | 动力学/视频联合继续预训练（轻量 adapter） | 预训练 | P2 | 保留；新增 HubEgo-100K 作为表征预训练候选（仅 IMU/视觉对齐，不混训动作） |
| I4 | 双流双臂 + 双时间尺度 MoT 动作专家 | 结构 | **P2→P3（降级）** | 让位 I8：评测直接维度 > 架构赌注；仅当 I8/I9 完成且离线消融显著才启动 |

**建议组合**：`I3 + I10（立即，互相成就）→ I1（主押注，含干预回退）→ I8（客户端反射版→训练版）→ I5/I9（并行工程）→ I2/I7/I6（第二阶段）→ I4（探索性）`。

## 5. 修剪记录（本轮增量）

- **降级 I4**（双流双臂）：I8 的干扰反射直接作用于评测权重的 1/5，且首版零训练；I4 是多周架构赌注。仅当 P0/P1 完成且离线消融显示双时间尺度显著优于 I1 单头，才重启。
- **修剪「外部视频数据直接混训」的诱惑**：HubEgo-100K 是人手/自我中心视频，与 G1 双臂动作空间差距大；只允许做视觉/表征预训练与多样性增强佐证，不做动作模仿混训。
- **修剪「评测数据立刻回灌训练」**：官方未公布评测观测数据所有权/使用条款；I9 的飞轮第一版只做**诊断**（失败回放、干扰统计），训练用途待条款确认。
- **保留上轮修剪**：不做从零 14B WAM；不做 9B LLM 进 30 Hz 主循环；不做纯 sim 混训主提升；不做固定 32 步开环；不依赖现场标定板。

## 6. 下轮迭代入口（留给下一灵感词）

1. I8 检测器的最小可行版本（视觉差分 + 夹爪宽度异常）在回放评估器上的检测率/误报率数字。
2. I9 质量打分的分布报告（32 任务 × 质量分位数）与 q-weighted 采样权重表。
3. I10 回放评估器 vs TabTabTab 开环 sanity check 的差异论证（开环不预测闭环——如何补上闭环成分）。
4. 若官方 Runs 页上线评测视频：按任务×泛化场景统计头部模型干扰场景崩溃率，验证 ~20% 权重假设。

## 7. 来源汇总（检索日期均为 2026-12-30）

**官方/规则/接口**
- 挑战页（本轮直读）：https://unibot.unitree.com/challenges.html ；Runs 页（声明公开评测视频）：https://unibot.unitree.com/runs.html ；排行榜（JS 渲染，索引快照）：https://unibot.unitree.com/leaderboard.html
- 提交接口（全文直读）：https://github.com/unitreerobotics/unibot_submission （§1–§6；example/example_env.py 为本地评测 stub）
- 数据集开源日期：https://superdata-robotai.com/en/datasets/unibot-v1-challenge/

**一手/第三方实践**
- TabTabTab 13 周全文本轮全文直读（2026-12-18）：https://tabtabtab.ai/blog/unibot-challenge （附录 A–E 全部入库）
- found34（2026-12-22）：https://github.com/palontologist/unibot-muscle-memory/blob/main/PROGRESS.md ；HF：https://huggingface.co/palontologist/found34-muscle-memory ；https://huggingface.co/datasets/palontologist/found34-unibot-live-flights
- 官方标定工具（沿用）：https://github.com/unitreerobotics/uni_calib ；https://github.com/unitreerobotics/unitree_sim_isaaclab/blob/main/doc/camera_calibration.md

**外部证据（本轮新增）**
- HubEgo-100K：https://arxiv.org/abs/2611.21938 ；数据：https://huggingface.co/datasets/HubLabs/HubEgo-100K （CC BY 4.0）
- InterventionBench：https://aclanthology.org/2026.findings-emnlp.698/
- Science Robotics 阶段分解先验：https://www.science.org/doi/10.1126/scirobotics.adv7594
- 组合泛化：https://arxiv.org/abs/2610.15425
- Unitree 平滑滤波出处：https://github.com/unitreerobotics/xr_teleoperate/blob/main/teleop/utils/weighted_moving_filter.py ；https://github.com/unitreerobotics/unitree_IL_lerobot/blob/main/unitree_lerobot/eval_robot/robot_control/robot_arm_ik.py

**底座模型资料（沿用）**
- UnifoLM-VLA-0：https://github.com/unitreerobotics/unifolm-vla ；MolmoAct 2：https://allenai.org/papers/molmoact2 ；WALL-OSS-1.0：https://x2robot.com/blogs/wall-oss-1-en ；DreamZero：https://arxiv.org/abs/2602.15922 ；FLUX 3 Action：https://docs.bfl.ai/flux_3/flux3_action_overview
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · 第 1 轮迭代 B（UniBot World Challenge 策略产物）

> 与想法区（迭代 B）配套；来源与检索日期见想法区 §1/§7（均为 2026-12-30 直读或交叉核对的公开信息）。  
> 结论先行：**立即并行做 I3（夹爪量纲校准，含 found34 修复参数）与 I10（快速原型回路：回放评估器 + 8 端口 mock）；主押注 I1（Phase+Intervention Policy）；随后用零训练客户端版 I8（干扰反射）吃 5 类泛化中 ~20% 的 mid-task 干扰权重；I9（数据质量飞轮）与 I5（自适应分块）并行；I2/I7/I6 第二阶段，I4 降级。**

## 1. 基线事实卡（更新版）

| 项目 | 公开数字/事实 | 口径与注意点 |
|---|---|---|
| 任务与数据 | 32 任务；32,000 演示 / 169 h（官网直读）；HF 32 个 LeRobot v3 仓库 ≈ 33,276 eps / ~811 GB；每任务 2–11 h；开源日 2026-10-15（G1 + Dex1） | 4 相机 480×640@30 AV1；任务间数量与质量均不均 |
| 泛化与评分 | 5 类：position / distractors / background / unseen objects / **human interfering mid-task**（规则原文）；成功率主 + 步骤分次；单模型；10 次 × 180 s | 若 5 类均分，干扰类 ≈ 2/10 episode（~20% 权重）——本轮关键假设，待官方 Runs 视频验证 |
| 评测现场 | 8 真机并行约 4 h（TabTabTab 场次）；N 连续端口 8765+；端口数须精确 = N；延迟波动与动作统计被记录为可信度维度 | 两种部署：独立进程/共享推理（须处理并发与 reset 隔离） |
| 榜首（索引快照） | MolmoAct 29.7%/39.0；WALLOSS 28.5%/38.9；DreamZero 27.9% | 排行榜/Runs JS 渲染，本轮 curl 404；以官方实时页为准 |
| TabTabTab 终绩 | 进度 52.1 / 成功率 31.6%（19/32 任务至少成功 1 次）；24 GPU（2×H20 策略+1×H20 orchestrator）/机；调用约 1 s | 其 progress ≠ 官方 step score，勿直接比较 |
| TabTabTab 消融 | 32 任务 whole 0/100 vs subtask 31/100（like-for-like）；切换时机 17%→90%；sqrt 采样下任务 epoch 差 2.6×；128k steps≈$6,700/21 天（8×H100） | subtask run 有脚本喂正确子任务序列 |
| sim replay 质量筛选 | 872→299 通过（34%）；真机帧 vs 自身 sim replay 余弦 0.67 < 不同真机 episode 0.77；相机位置占差距一半；相机移 5%→0.83 | 开环误差（10.4 mm）不预测闭环；闭环 <16 步直接失败 |
| 平滑滤波 | Unitree 4 抽头 `[0.4,0.3,0.2,0.1]` + IK 惩罚；30 Hz 保留 92%@2Hz、20–32%@7–15Hz；策略反转率 61–69% vs 遥操 <1% | 仿真须移植同一滤波（TabTabTab 已验证） |
| found34 审计（12-22） | 10 任务无闭爪、3 任务 0 验证保持、6 任务宽度尺度不匹配、9 任务 percentile 退化、13 任务盲 phase；T06 修复后 2×100/4×60/1×30 | 第三方审计；修复参数可直接借鉴 |
| 外部标度证据 | HubEgo-100K：10,124h/15,548 环境/72,754 eps，LeRobot+MCAP，CC BY 4.0；泛化随环境/物体多样性增长 | 仅作视觉/表征预训练候选，不混训动作 |
| 官方视频管道 | Runs 页声明公开所有模型完整评测视频（当前 Coming Soon） | 上线后验证干扰权重假设 + 头部失败模式 |

> 风险提示：榜单数字仍来自索引快照；「干扰占 20%」是均分假设；实验统一记录「成功率+步骤分+每步延迟」，小样本只做方向判断（100 eps ≈ 12 pt 可信差异）。

## 2. 创新清单与评分（迭代 B）

| ID | 创新点 | 灵感词 | 优先级 | 预估收益 | 成本/周期 | 主要风险 | 结论 |
|---|---|---|---|---|---|---|---|
| **I3** | 夹爪量纲校准 + 接触/卡死状态机 | 标定+接口 | **P0** | 细活步骤分 +3–8；未闭爪/空抓 −50% | 3–5 天，零 GPU | 阈值跨任务漂移；硬件真故障 | 立即做，found34 参数直接复用 |
| **I10** | **Rapid Prototyping Loop**：回放评估器+8 端口 mock+CI 门禁+功效分析 | 快速原型 | **P0（新）** | 迭代速度 ×3–5；拦截 0% 惨案；节省真机 slot | 1–1.5 周，1 GPU | 回放分数与真机秩相关不足 | 立即做，是所有 I 的乘数 |
| **I1** | **Phase+Intervention Policy**（阶段+干预双反射） | 结构+预训练+人机协作 | **P0 主押注** | 成功率 +5–10 pt；步骤分 +5–10；省 orchestrator GPU | 1–2 卡，2–3 周 | 阶段标签噪声；回退语义过触发 | 主押注，升级见 §3.1 |
| **I8** | **Mid-task Intervention Reflex**（干扰检测→分类→回退→重捕获） | 人机协作 | **P1（新）** | 干扰场景成功率 <10%→≥25%；整体 +3–6 pt | 客户端版 3–5 天零训练；训练版 1–2 周 | 误报打断正常执行；增强域外 | P1 首位：唯一无人占据的官方维度 |
| I5 | 固定声明+内部自适应分块+多端口共享 | 结构+接口 | P1 | p95 −30%；干扰响应 ≤1 s | 1 周 | 重算抖动；并发尾延迟 | 并行工程，参数已核实 |
| **I9** | **Data Quality Flywheel**：质量打分→q-weighted sqrt→失败片段挖掘→评测观测飞轮 | 数据质量 | **P1（新）** | held-out +≥3 pt；为 I1/I8 供语料 | 1 周 CPU+1 卡 | 质量代理与真值脱节；评测数据条款 | 与 E0 审计合并执行 |
| I2 | Calib-Canvas 相机几何规范化/自标定 | 标定 | P2 | 扰动降幅 <20% | 1 卡 2 周 | 标定不可观；在线漂移 | 第二阶段 |
| I7 | 立体深度 token + 3D 阶段验证 | 标定+结构 | P2 | 干扰物/背景泛化；完成确认 | 1–2 卡 2 周 | 透明物体；标定未知 | 可选增强 |
| I6 | 动力学/视频辅助预训练（+HubEgo 表征候选） | 预训练 | P2 | 物理一致性/接触理解 | 4–8 卡多周 | 周期不匹配；学背景 | 第二阶段小规模验证 |
| I4 | 双流双臂+双时间尺度专家 | 结构 | **P3（降级）** | 双臂/细活 | 多卡 3–6 周 | 算力挤占 I8 | 探索性，仅离线消融 |

**组合**：`I3+I10（第 1 周）→ I1（第 2–4 周）→ I8 客户端版（第 3 周起）→ I5+I9（并行）→ I2/I7/I6 → I4`。若只能押一个：**I1（含干预回退）**，但 I3+I10 是其落地底座。

## 3. 创新点详述（本轮聚焦新增/升级项）

### 3.1 I1 升级：Phase + Intervention 双反射（主押注，深化而非重做）

**在上一轮 Phase-Integrated Policy 基础上升级两点：**
1. **phase 头增加干预回退转移**：阶段图从单向链改为带回退边的图——`{target_lost → re-detect → re-approach(上一阶段)}`、`{grasp_failed → pre-grasp}`、`{pose_displaced → safe-pause → re-approach}`。回退由 I8 检测器触发、由 phase 头执行，滞回+最小停留时间防抖（沿用上轮伪代码）。
2. **恢复语料并入训练**：I9 挖掘的「失败→重试」片段直接作为 phase 转移监督（contact/phase 双标签），而不是丢弃或当噪声过滤。

**新证据**：Science Robotics adv7594 把轨迹分解为 alignment/interaction 两阶段作为学习先验（一天千任务）；arXiv 2610.15425 证明技能重组是长程瓶颈（全指令仅 40% ordered）。阶段化不是工程技巧而是有文献支撑的归纳偏置。

**门禁不变**（H1/H2），新增：回退语义不得降低无干扰场景成功率（配对 A/B，降幅 ≤2 pt）。

### 3.2 I8 Mid-task Intervention Reflex（新，P1 首位）

**动机**
- 官方泛化维度原文 "a human interfering mid-task"；5 类中唯一动态事件，估计 ~20% episode 权重。
- 训练数据是干净成功演示——策略没见过「被干扰后怎么办」；评测现场大部分时间处于失败/被干扰状态（分布错配，见想法区 §2.2）。
- 头部方案（TabTabTab/榜单前二）无公开干扰机制；InterventionBench 证明 mid-task 适应是公认缺口；官方 Runs 视频上线后可免费研究干扰形态。

**干扰分类与响应表（设计核心）**

| 检测信号 | 干扰类型 | 判据（客户端可实现） | 响应 |
|---|---|---|---|
| 目标区域外观差分超阈 | 物体被移走/调换 | 帧差 + 目标检测框消失（连续 k 帧） | `target_lost`：phase 回退 → re-detect（扩展搜索窗重捕获）→ 请求重规划（I5） |
| 夹持物位移但夹爪宽度不变 | 手中物体被抽走 | EE-物体相对位移 > ε 且宽度仍闭合 | `grasp_lost`：松爪 → pre-grasp 回退 |
| 夹爪宽度骤变 | 物体被抽走/掉落 | dw > ε 且非命令引起 | 同上 |
| EE/关节位置被外推 | 手臂被推/拉 | 实际位姿偏离规划轨迹 > δ（用 obs_delta_indices 历史） | `pose_displaced`：安全暂停 0.5–1 s → 重规划（人为干扰常为试探性，等待优于抢动） |
| 相机大面积帧差 | 视线被挡 | 有效像素比例骤降/模糊度上升 | `occluded`：velocity-coasting（found34 T06 已验证）+ 短暂保持，恢复后重规划 |
| 桌面布局整体变化 | 物体被重摆 | 多目标框位置突变 | 全阶段回退到 re-detect，不硬执行旧计划 |

**两条落地路径**
- **客户端反射版（第 3 周，零训练）**：检测+响应全部在 `get_action` 外壳（与 I3/I5 共用）；不改模型，只决定「缓存作废/请求重算/阶段回退/安全暂停」。门禁：检测率 ≥80%、误报 <10%、检测→重规划 ≤1 s（H5 前半）。
- **训练版（第 4 周起）**：(a) 视频级干扰增强——对 4 路相机做物体裁剪粘贴移动、遮挡带注入、静态增强；(b) I9 挖掘的隐式失败-重试片段作恢复演示；(c) phase 图回退边监督。门禁：干扰场景成功率 ≥25% 或相对 2×（H5 后半）。

**与现有做法的差异**：RTC/重规划解决「chunk 边界平滑」，不处理外部事件；干预-回退把「人为干扰」当作一等状态转移建模（与 LLM agent 的 InterventionBench 思想同构，但落到 30 Hz 控制层）。评测机无力/力矩传感器——全部信号来自 API 已有观测（4 相机+本体感受+夹爪宽度），零额外硬件。

**风险与缓解**：误报（正常遮挡/反光触发回退）→ 多信号合取 + 滞回 + 每类最小间隔；回退风暴 → 每 episode 回退次数上限，超限转安全暂停；增强域外（真实干扰是人手而非贴图）→ 用官方评测视频校准增强分布（Runs 上线后）。

### 3.3 I10 Rapid Prototyping Loop（新，P0 乘数）

**动机**：TabTabTab 首月所有策略 0%（接口/标定/归一化链式 bug，「不能信任 coding agent 处理这些细节」）；其 13 周速度源自评估基础设施（统一查看器、双基准、功效分析：17% 翻转率→100 eps 只可信 12 pt）；found34 把「本地闭环回放评估器（先于消耗真机 slot）」列为 next；官方 `example_env.py` 就是评测 stub。**评估基础设施是所有创新点的乘数，且是真机 slot 稀缺下的唯一迭代手段。**

**四个组件**
1. **ReplayEvaluator（回放评估器）**：输入 = HF 数据集帧 + 保存的 flight JSONL（found34 已示范该格式并开源 31 episodes 真机遥测）；输出 = 开环动作误差（TabTabTab 8/24 步口径）+ **闭环成分补偿**：TabTabTab 证明纯开环不预测闭环——补偿办法是把预测 action 喂给「状态前向模拟」（用官方数据学一个轻量状态转移近似，或在 sim 中执行），对比关键状态（物体位置/夹爪宽度）与真值轨迹。门禁 H7：任务级与真机秩相关 ≥0.7。
2. **MockEvalFarm（N=8 端口 mock）**：基于官方 `run_server.py`/`run_client.py`/`example_env.py`；注入可配置延迟（p50/p95/抖动）、超时、断连、干扰事件；验证多端口共享推理的并发调度与 **reset/状态隔离**（README §5 明确要求）。门禁：8 并发 p95 与单端口偏差 <20%。
3. **CI 门禁（防 0% 惨案）**：每次提交自动跑——键名/形状/dtype 审计、API 键↔数据集键映射（cam_left_high↔head_stereo_left 等左右与翻转）、归一化统计 key 检查、动作统计 sanity（幅度/反转率/NaN）、token 双校验、`action_chunk_size` 一致性。
4. **功效分析标准化**：沿用 TabTabTab 口径（17% 翻转率、5% 假阳性、80% 功效）生成样本量-可信差距表（100 eps≈12 pt、200≈8.2、400≈5.8）；所有 A/B 预注册指标，差异小于可信差距时**重跑或拒绝结论**。

**成本**：1–1.5 周、1 GPU（状态前向模拟可选）；之后每个新想法的验证周期从「预约 slot 等 1–2 周」压到「回放分钟级 + 仿真小时级」。

### 3.4 I9 Data Quality Flywheel（新，P1）

**动机**：33k episodes ≠ 33k 好演示（2–11 h/任务不均；遥操伪影；9/32 percentile 标签退化）；sim replay 34% 通过率证明筛选有效；HubEgo-100K 给出「多样性 > 重复」的标度证据；评测现场服务端能记录每步 obs（4 相机+本体）——**选手能接触到的最接近评测分布的数据**。

**四个组件**
1. **质量打分**：`quality(ep) = w1·完成度(阶段模型预测可达进度) + w2·平滑度(反转率/加速度分布 vs 遥操指纹) + w3·接触有效性(闭爪后宽度保持率) + w4·无伪影(停顿/抖动/异常帧)`；权重在 500–1,000 人工抽检 episodes 上校准。
2. **q-weighted sqrt 采样**：`p_task ∝ sqrt(n_task) · mean_quality(task)^γ`（γ≈0.5 起步）；替代 TabTabTab 纯 sqrt——sqrt 解决数量不均，质量权重解决质量不均。门禁 H6：held-out +≥3 pt。
3. **失败-恢复片段挖掘（喂 I8/I1）**：事件检测器找「抓空（闭爪后宽度≈全开+继续接近）、掉落（宽度复开+高度损失）、长时间停顿后重启」模式，切 `(失败前, 失败, 恢复)` 三元组；恢复段**不过滤**，作为 phase 回退边的正样本。
4. **评测观测飞轮（仅诊断版）**：服务端把每步 obs+动作+延迟落盘（重采样存储控制体量）；用于失败回放、干扰事件统计、下一步 slot 选题。**训练回灌前必须核对官方数据条款**（已列为开放问题）。

**与 I1 的关系**：I1 的阶段伪标签质量检查（E0-2）并入本 pipeline——阶段标注质量就是数据质量的子集。

### 3.5 承上（I3/I5 参数更新，详版沿用上轮并修订）

- **I3**：采纳 found34 修复参数——`close_cmd_max` 用观测命令分布 2-means 切分（而非固定 0.5）、`verified_frames=6`、`gap_on=0.15`、`max_stall_width=4.8`；按左右侧分开统计；开局自检（开合一次读宽度范围）+ 异常退化保守阈值；检测到真硬件故障（如 TabTabTab 评测日右夹爪）→ 告警并请求官方修复重测，不假装修复。
- **I5**：调度参数核实自 TabTabTab——模型内部规划 H=32（约 1 s），服务端声明/返回 16 步，机器人每 0.5 s 请求，隔次重算+缓存；干扰/接触异常/阶段回退（I8/I1 触发）强制新鲜计算；多端口共享须处理并发与 reset 隔离（README §5）；8 端口 mock（I10 组件 2）是其开发环境。

### 3.6 暂缓项（I2/I4/I6/I7，维持上轮详版，本轮仅修订）

- I2：补充量化锚点——「相机移 5% → VLM 嵌入余弦 0.83」「相机位置占 sim-real 差距一半」；增强采样强度以此为参照。
- I4：降级 P3。仅当 I8/I9 完成且离线消融显著才重启。
- I6：新增 HubEgo-100K 表征预训练候选（IMU 100 Hz 与臂动力学可对齐；仅视觉/表征，不混训动作；CC BY 4.0 许可友好）。
- I7：维持可选；其 3D 验证器可直接服务 I8 的 `target_lost`/`grasp_lost` 确认。

## 4. 关键伪代码（新增/修订）

### 4.1 统一反射层架构（I3/I8/I1/I5 共用外壳）

```python
# get_action 外壳：三层反射共享一个异常总线，按优先级仲裁
class ReflexShell:
    def get_action(self, obs):
        events = []
        events += self.gripper_reflex(obs)       # L1 I3: 闭爪/卡死/空抓（最高优先）
        events += self.intervention_reflex(obs)  # L2 I8: 干扰检测/分类
        events += self.phase_reflex(obs)         # L3 I1: 阶段推进/回退（消费 L2 事件）
        act = self.scheduler.serve(obs, events)  # I5: 缓存/重算仲裁（消费 L1–L3）
        self.logger.log(obs, act, events)        # I9: 评测观测飞轮（诊断版）
        return act
```

### 4.2 干扰检测与响应（I8 客户端版）

```python
def intervention_reflex(self, obs):
    ev = []
    # 1) 视觉：目标区域差分（降采样灰度 + 感兴趣区，CPU 可实时）
    diff = region_diff(obs.images, self.last_frames, roi=self.current_roi)
    target_gone = diff > tau_v and not detector.target_visible(obs, k_frames=3)
    # 2) 本体：EE 实际位姿偏离规划轨迹（利用 obs_delta_indices 历史）
    pose_dev = norm(obs.state.ee_pose - self.planned_ee_history[-1]) > delta_p
    # 3) 夹爪：宽度无命令骤变 / 持物中宽度复开
    grip_anom = (abs(obs.gripper.w - self.last_w) > tau_w and not self.close_cmd_pending) \
                or (self.holding and obs.gripper.w > self.held_width + eps_slip)
    # 合取 + 滞回，防误报
    if target_gone and grip_anom:    ev.append(Ev("target_lost"))
    elif grip_anom and self.holding: ev.append(Ev("grasp_lost"))
    elif pose_dev:                   ev.append(Ev("pose_displaced"))
    elif occlusion_score(obs) > tau_occ: ev.append(Ev("occluded"))
    self.last_frames, self.last_w = obs.images, obs.gripper.w
    return ev

RESPONSE = {
    "target_lost":    lambda: (self.phase.rollback_to("re_detect"), self.scheduler.invalidate()),
    "grasp_lost":     lambda: (self.phase.rollback_to("pre_grasp"),  self.scheduler.invalidate()),
    "pose_displaced": lambda: self.safe_pause(0.5),    # 人为干扰多为试探：等待优于抢动
    "occluded":       lambda: self.coast(max_ticks=8), # velocity-coasting（found34 验证）
}
# 每 episode 回退次数上限 R=4，超限转 safe_pause；每类事件最小间隔 1 s
```

### 4.3 数据质量打分与 q-weighted sqrt 采样（I9）

```python
def quality(ep, phase_model):
    prog  = phase_model.predicted_progress(ep)          # 完成度 0–1
    rev   = direction_reversal_rate(ep.actions)         # 遥操指纹 <1%；>20% 扣分
    hold  = grasp_hold_rate(ep.gripper)                 # 闭爪后宽度保持率
    art   = artifact_score(ep)                          # 停顿/抖动/异常帧比例
    q = 0.4*prog + 0.25*(1-rev) + 0.2*hold + 0.15*(1-art)
    return q                                            # 500–1,000 人工抽检校准权重

def sample_weights(tasks, gamma=0.5):
    return {t: sqrt(n_t) * mean_quality(t)**gamma for t in tasks}   # H6 门禁

def mine_recovery(ep):   # 失败-恢复三元组 → I1 回退边 / I8 恢复语料
    evs = detect_events(ep, modes=["empty_grasp", "drop", "long_pause_restart"])
    return [(pre(ep, e), fail(ep, e), recover(ep, e)) for e in evs]  # 恢复段不过滤
```

### 4.4 回放评估器（I10，含闭环成分补偿）

```python
class ReplayEvaluator:
    def run(self, ep_frames, policy):
        errs = {"open8": [], "open24": [], "state_rollout": []}
        for t in anchor_ticks(ep_frames):
            chunk = policy.get_action(pack_obs(ep_frames, t))   # 与线上同外壳
            errs["open8"].append(l2(chunk[:8],  ep_frames.actions[t:t+8]))
            errs["open24"].append(l2(chunk[:24], ep_frames.actions[t:t+24]))
        # 闭环补偿：预测动作喂轻量状态前向（或 sim），对比关键状态而非仅动作
        final_state = state_forward_model.rollout(ep_frames.state0, policy, T=60)
        errs["state_rollout"] = key_state_err(final_state, ep_frames.gt_states)
        return aggregate(errs)   # 门禁 H7：与真机 slot 结果任务级秩相关 >= 0.7

class MockEvalFarm:   # N=8 端口并发 + 延迟/超时/干扰注入
    def __init__(self, policy_cls, n=8, latency=(0.4, 1.2, 0.2)):  # p50, p95, jitter
        self.servers = [serve(policy_cls(), 8765 + i) for i in range(n)]
        self.chaos   = Chaos(delay=self.latency, timeout_rate=0.01,
                             interventions=[target_moved, occlusion, gripper_jolt])
    def run(self):  # 并发调用 8 端口；记录 p50/p95、reset 隔离校验、动作统计
        ...
```

## 5. 实验设计与门禁（迭代 B）

### 5.1 阶段 0：离线审计与基础设施（第 1 周，I3+I10+I9 起点）

| 编号 | 内容 | 产出 | 通过标准 |
|---|---|---|---|
| E0-1 | 32 仓库夹爪/接触分布审计（复现 found34 10/3/6/9/13 五类数字） | 校准统计表 + 2-means close_cmd_max | 数字可复现；脚本入库 |
| E0-2 | 阶段切分 + 统一本体（含**回退边**定义） | 伪标签 + 抽检 F1 | 无任务退化为单段；回退边有正样本 |
| E0-3 | 接口 CI 门禁（键名/形状/归一化/动作统计/token） | CI 脚本 | 官方 run_client 全绿 |
| E0-4（新） | 干扰/失败片段挖掘统计：遥操数据中抓空/掉落/停顿重启的比例与形态 | 失败-恢复片段库 + 分布报告 | ≥3 类事件有足量样本（每类 ≥500 段） |
| E0-5（新） | ReplayEvaluator v1 + MockEvalFarm v1 | 回放分数 + 8 端口并发报告 | 跑通 3 个代表任务；无隔离泄漏 |

### 5.2 阶段 1：机制验证（第 2–4 周）

- **H5 前半（I8 客户端版）**：在 MockEvalFarm 注入 4 类干扰 × 3 任务；*门禁：检测率 ≥80%、误报 <10%、检测→重规划 ≤1 s、回退不降低无干扰成功率（≤2 pt）。*
- **H1/H2（I1）**：whole vs subtask vs phase+回退（同底座同数据）；*门禁：不低于 subtask prompt 基线，p95 −30%。*
- **H6（I9）**：q-weighted sqrt vs 纯 sqrt，同算力同步数；*门禁：held-out +≥3 pt。*
- **H4（I3）**：*门禁不变：未闭爪/空抓 −50%，细活步骤分 +3。*
- **I5 负载**：*门禁不变：p95 −30%，无隔离泄漏。*

### 5.3 阶段 2：真机与官方评测（第 4–8 周，按 slot 预约）

- 优先 T06（官方步骤分 30/30/40 已知）+ 1–2 个细活任务；配对/交叉 A/B；预注册指标。
- **干扰场景专项**：请求含人为干扰的 slot（若可选）；记录干扰事件→响应延迟、恢复成功率、回退次数。
- Runs 页评测视频上线后：按任务×场景统计头部模型干扰崩溃率，校准 ~20% 权重假设与增强分布。
- 停止/回退规则沿用：p95 恶化或步骤分降 >2 立即回退；不伪造成功。

## 6. 资源、许可与时间表（更新）

| 项目 | 需求 | 说明 |
|---|---|---|
| 数据 | 官方 811 GB + found34-unibot-live-flights（31 eps 真机遥测）+（可选）HubEgo-100K 表征子集 | found34 live-flights 是罕见的外部真机分布参照；HubEgo 为 CC BY 4.0 |
| 计算 | 第 1 周：1 GPU（E0/I10）+CPU；第 2–4 周：1–2×H20/A100（I1/I8 训练版）；I5/I9 以 CPU/工程为主 | 全量 128k steps 参考价 $6,700/21 天（8×H100），非首轮必需 |
| 接口 | 官方 run_server/run_client/example_env + 自建 MockEvalFarm；N 端口=机器人数，须精确匹配 | README §5 reset/状态隔离为硬要求 |
| 许可 | 底座（MolmoAct2/WALL-OSS/FLUX 3 Action/UnifoLM-VLA-0）逐一核对；**评测观测数据的训练使用条款待官方确认** | 飞轮诊断版不受限 |
| 时间 | 第 1 周 I3+I10+E0；第 2–4 周 I1+I8 客户端版+I5+I9；第 4–8 周 I8 训练版+真机验证 | 每阶段设门禁 |

## 7. 风险登记（增量）

| 风险 | 影响 | 应对 |
|---|---|---|
| 「干扰占 20%」是均分假设 | 收益估计偏差 | Runs 视频上线后校准；实验按「干扰子集成功率」单列报告 |
| I8 误报打断正常执行 | 成功率反降 | 多信号合取+滞回+回退次数上限；先在 mock/回放上过门禁再上真机 |
| 干扰增强与真实人手干扰分布不符 | 训练版收益落空 | 用官方评测视频校准增强；客户端反射版不依赖增强，保底 |
| 回放评估器与真机秩相关不足 | 迭代方向错误 | 状态前向补偿闭环成分；H7 门禁不达标则降级为 sanity check（TabTabTab 同款处理） |
| 评测观测数据训练使用条款未确认 | 飞轮合规风险 | 诊断版先行；训练回灌前取得官方书面确认 |
| found34 参数跨机漂移 | 校准失效 | 开局自检+按侧统计+退化保守阈值；现场故障走官方重测 |
| 榜单/规则未直读部分 | 口径偏差 | 关键决策前再核对官方实时页/规则手册 |

## 8. 本轮押注（一句话）

**本轮最值得押注的创新点：把官方 5 类泛化中唯一动态、权重约五分之一、且头部方案全部留白的 "human interfering mid-task" 做成「I8 干扰反射层 + I1 阶段回退」——先用零训练客户端版（检测→回退→重规划 ≤1 s）直接保住干扰场景分数，再用 I9 从 33k 遥操演示里免费挖掘的「抓空-重试」恢复片段与干扰增强喂养训练版；这一切跑在 I10 回放评估器与 8 端口 mock 之上，使每个想法的验证周期从等两周真机 slot 压缩到分钟级回放。**
<!-- ARTIFACT:END -->
