<!-- IDEA:START -->
# IDEA — 第 5 轮研究日志（v5，2026-12-19）

**本轮灵感词**：6D 位姿估计 × 多模态大模型 × 意图理解
**研究对象**：宇树 **UniBot World Challenge**（已核实为 unitree 的 G1 桌面操作挑战，不是其他同名 UniBot）
**方法**：先检索/复核事实与论文，再做证据分级；与 v4 清单逐条对照，新增/修正/剪枝；最后给出本轮最值得押注的一点。

---

## 0. 本轮结论摘要

1. **官方榜仍是预览，不是真实榜**：页面现有 8 条记录，最高 MolmoAct2/DexHacker 29.7%/39.0，全部成功率<30%；但 `leaderboard_data.json` 明确 `generated_from: gen_leaderboard.py`、时间戳 2026-10-08，逐任务 `step_score` 近似 `k × success_rate`（k=1.3053–1.3707，最大残差<0.006），runs 256/256（8×32），详情页需登录且无视频，页面底部仍“即将发布”。这 8 条是合成预览/基线占位，不能当真实提交，也不能用来推断“头部方法”。
2. **真实第一手仍是 TabTabTab 第三方自报**：2026-12-18 博客、现场 2026-10-23 杭州、8 台 G1，31.6% 成功率/52.1 进度分；其旗舰是 **FLUX 3 Action 7B WAM**，外加 **Qwen3.5-9B orchestrator**（每 16 ticks 约 0.5s）。它证明“WAM+子任务编排”可行，也暴露了完成检测、相机位置、延迟、真机数据依赖四个瓶颈。
3. **6D 位姿估计的正确用法是“训练期教师”，不是测试时外挂**：UniBot 有已校正双目 `head_stereo_left/right`，但 API 不给深度/内参/物体 6D pose/CAD；32 任务里约一半是刚性物体，另一半含铰接/变形/透明/动态，6D pose 不能包打天下。用离线 6D pose/立体几何教师蒸馏出对象中心 token、SE(3) 辅助头和目标位姿残差，推理仍是单一 RGB VLA；测试时外挂 6D pose 管线（C20）剪掉。
4. **多模态大模型的正确用法是“离线教师 + 低频率意图头”**：TabTabTab 的 agentic LLM 思考>3min 太慢；Qwen3.5-9B orchestrator 虽把完成检测从 17% 提到 90%，但每机器人多 1 张 GPU、且是第二个模型，规则上处于“单模型”灰区。Indi（arXiv:2608.23478）证明把冻结 VLM 的 intent 蒸馏进 action decoder，测试时不需要教师，仍能 +20.4pp SimplerEnv、+6.2pp RoboCasa、+6.7pp real。故 v5 主路线是 **C15 意图蒸馏子任务/完成头**，不是每步调用 MLLM。
5. **意图理解分三层，最被低估的是第 5 泛化轴“人为干扰”**：指令意图（5 条改述）低成本；进度意图（子任务完成）是 TabTabTab 的最大瓶颈；人类意图（推/拍/挡、移走物体、协助）在官方 5 类泛化中单列，但现有 VLA 方案几乎没专门处理。HARP-Bench（arXiv:2611.11123）显示人在场会让 20 个方法最佳只有 62.0%、约 3× 退化；SocialVLA（arXiv:2610.02360）在 G1 上做音视频人类反应，但 UniBot 无音频，需视觉-only 状态机。**C16 人类干扰意图状态机是最有赛题特异性的差异化点。**
6. **v5 主押注**：在 FLUX 3 Action / UnifoLM-WLA 单一策略上，把 **6D 位姿/立体几何教师** 与 **MLLM 意图教师** 都蒸馏进同一个模型：对象中心几何 token + 子任务/完成意图头 + 人类干扰恢复；推理零外挂。优先级上 **C15（完成/意图）≥ C16（人为干扰）> C14（6D 几何）> C17/C18/C19**。
7. **必须修正 v4 的两个口径**：① 官方榜不是“仍 Coming Soon”那么简单——已有 8 条预览，但仍是合成占位；② v4 对颜色增强“一刀切禁用”过严——TabTabTab 证明“换块颜色+同步改指令/目标”有效；应改为“标签保持的颜色置换允许，任意 hue-shift 且不同步重标注禁止”。

---

## 1. 本轮检索与证据分级

### 1.1 官方榜：8 条预览的定量证据

| 排名 | 预览条目 | 成功率 | 步骤分 | 备注 |
| --- | --- | --- | --- | --- |
| 1 | MolmoAct2 / DexHacker | 29.7% | 39.0 | 预览 JSON，非真实提交 |
| 2 | WALL-OSS-0.5 / ... | 28.5% | 38.9 | 步骤分高于第 1，但排序先看成功率 |
| 3 | DreamZero / ... | 27.9% | 37.9 | 预览 |
| 4 | Spirit-v1.5 / ... | 25.9% | 34.4 | 预览 |
| 5 | DM0 / ... | 23.5% | 31.7 | 预览 |
| 6 | PI-0.5 / ... | 22.8% | 30.6 | 预览 |
| 7 | GigaBrain-0 / ... | 22.6% | 29.5 | 预览 |
| 8 | GR00T N1.5 / ... | 20.5% | 28.1 | 预览 |

**判定为合成预览的证据**：

- `leaderboard_data.json` 的 `generated_from` 为 `gen_leaderboard.py`，Jina 时间戳为 **2026-10-08**；页面底部仍写“即将发布”。
- 对每个模型、每个任务做线性拟合：`step_score ≈ k_model × success_rate`，k 在 1.3053–1.3707，最大残差<0.006；真实评测不可能如此干净。
- `runs` 为 256/256（8 模型×32 任务），但详情页要求登录、没有视频/逐局记录；首页/Leaderboard/Runs 仍 Coming Soon。
- 8 个“用户”都是开源模型名，不是实际参赛队；这是官方预填的基线展示。

**结论**：用户说“目前榜首成功率不到 30%”对预览榜成立（29.7%），但不能据此说“真实比赛头部<30%”；真实第一手只有 TabTabTab 的 31.6%。本报告所有“头部方法分析”以 TabTabTab 为主，预览榜只用于说明基线区间。

### 1.2 TabTabTab 现场复盘：目前唯一可用的真实方法证据

来源：https://tabtabtab.ai/blog/unibot-challenge ，2026-12-18 发布，现场 2026-10-23 杭州；2026-12-19 重访被限流，以下来自上轮成功抓取（`/tmp/unibot/tab.md`，661 行）。第三方自报，未复现。

关键事实：

- 8 台 G1 并行 4 小时；32 任务、每任务 10 次、每次≤180s；官方现场计分；自报平均 **31.6% 成功率、52.1 进度分**。
- 旗舰模型 **FLUX 3 Action 7B WAM**（32 步计划）；另有 **Qwen3.5-9B orchestrator**，每 16 ticks（约 0.5s）调用一次，负责子任务选择/完成判断。
- 服务技巧：模型内部规划 32 步，但服务端只向机器人返回 16 步，剩余计划缓存；机器人每 16 ticks 请求一次；策略调用约 1s。
- 8 台机器人 ×（2×H20 + 1 orchestrator）= **24 张 GPU**；32 任务训练 128k steps、8×H100 21 天、约 $6,700；18.3M frames/667GB。
- 数据：33k 演示、每任务 2–11 小时；**仿真数据完全不迁移**；相机位置/FOV 约解释一半 sim-real 视觉差距。
- 有效技巧：子任务 prompt（“pick up red block”）远好于整任务指令；换块颜色+移动起始位置帮助大；真机对动作做 4-tap 滑动平均；completion 从 17%→90% 是最大提升；agentic LLM 思考>3min 太慢；Pi0.5 最佳执行 chunk 10–16/25，UniFoLM 全 25。
- 未提人类干扰；其 orchestrator 是第二个模型，规则上处于灰区（见 1.3）。

### 1.3 规则与接口：单模型、固定 chunk、远程 API

来源：飞书规则文档英文版/中文版、`unibot_submission` README、`example_policy.py`，检索 2026-12-19。

- 32 任务、每任务 10 次=5 类泛化×2、单次≤180s；排序：平均成功率→平均步骤分→更早提交。
- 主赛道必须用**单一模型**完成所有任务；“为不同任务混用多个模型”被明确禁止；不限制架构。规则文档在 2.1 后经 Jina 截断，完整评分程序/单模型边界待确认。
- 选手自部署，官方通过远程 API 调用；现场 N 台机器人/端口，端口状态隔离，`reset()` 清空 episode 状态。
- 提交接口：一个 Policy 类；`metadata` 含 `control_space`（joint/ee）、`obs_delta_indices`、`image_resize`、固定 `action_chunk_size`、`token`；`get_action` 返回固定长度 chunk，每个动作带 `meta.token`。
- 观测：4 路 RGB（`cam_left_high`、`cam_right_high`、`cam_left_wrist`、`cam_right_wrist`）、双臂/夹爪/EE/lower_body 状态、语言；**无深度、无相机内参、无物体 pose/CAD**。数据集里有 `state_d435`/`state_torso`，但 API 不发送，不能依赖。
- 现场端到端策略调用约 1s；`action_chunk_size` 是全局固定元数据，不能按任务/按调用动态改。

**单模型灰区判断**：规则原文只禁止“为不同任务混用多个模型”，没有明确禁止任务无关的共享 orchestrator/pose 模型；TabTabTab 用 Qwen3.5-9B orchestrator 仍获 31.6%，说明至少未被取消资格。但为降低规则风险，v5 主路线是**把教师蒸馏进策略**；若保留外挂，只作为任务无关共享模块，并向 `challenge_support@unitree.com` 书面确认。

### 1.4 数据审计：有双目，但没有 6D pose 标签

来源：HF collection 32 个 `G1_Dex1_*` 仓库、`meta/info.json`、`meta/tasks.parquet`、`meta/stats.json`，检索 2026-12-19。

- 32 个仓库；官方口径 32,000 条演示、169h；第三方统计 33,276 episodes、18.28M frames、约 811GB；Apache-2.0；LeRobot v3.0。
- 4 相机：`head_stereo_left/right`（已校正双目）+ `wrist_left/right`；480×640×3、30fps、AV1。
- 状态：双臂 7 维、夹爪 1 维、lower_body 15、legs 6、EE pose base/torso、`state_d435`、waist 3；动作：双臂/夹爪/pivot/base；`action.pivot` 7 维 `vx,vy,angle_z,pivot_3,pivot_4,pivot_5,height`。
- 语言：32 任务各有 5 条 `@` 连接的同义改述；含颜色顺序/匹配语义（ArrangePlates、ColorArrangement、FruitSorting、StackBowls）。
- **没有物体 6D pose、CAD、深度图、相机内参**；双目只是“有立体图像”，不等于“有可用几何标签”。6D pose 必须离线估计/伪标注，且透明/反光/变形物体很不可靠。

**32 任务按 6D pose 适用性分组（人工初判，需复核）**：

| 组别 | 任务 | 对 C14 的含义 |
| --- | --- | --- |
| 刚性物体、位姿友好（约 16–18 个） | HangCup、FruitBasket、FruitSorting、ColorArrangement、PlacePhotoFrames、OrganizeBookshelf、ToolboxStorage、PickOutBatteries、OrganizeTools、OrganizeStationery、PaperCupStacking、ClearPlates、SpellRobot、StorePaddle、StackCups、StackBowls、PackPhone、OrganizePencilCase | C14 先做这一组，收益最可能 |
| 铰接/精细插入（约 6–7 个） | DisconnectEthernet、PlugCharger、Unlock、OpenPillBottle、ZipUp、PlugInEthernet、RemovePinnedNote | 6D pose 只做粗定位，精细接触靠闭环/力觉/视觉伺服 |
| 变形/透明/动态（约 7 个） | PackDoll、FoldTowel、PackBag、ConveyorFoodSorting、StoreEarphones、SyringeWaterTransfer、ArrangeTestTubes | 6D pose 不可靠，C14 只做辅助，不能作为主监督 |

### 1.5 论文/模型证据分级

| 级别 | 证据 | 用途 |
| --- | --- | --- |
| A：官方/第一手 | 官网、规则、README、HF `info.json/tasks/stats`、TabTabTab 现场复盘（第三方但第一手） | 事实约束 |
| B：同任务/同平台论文 | Pose-VLA、OASIS、SAM3D-VLA、Metric-VLA、ObjDream、Pose6DAug、Indi、RoboOmni、HARP-Bench、SocialVLA、ROVE、EgoRecovery、MPVI、SeqVLA、StreamVLA、RePlan-VLA | 方法先验，需在 UniBot 复现 |
| C：其他平台/仿真 | The Moving Eye、MobileVISTA、VersaCamVLA、AnyCamVLA、MOVE、INVAR、REMAC、DASH、DirectAct、Spec-WAM | 只借思路，不直接外推 |
| D：模型宣传/第三方博客 | FLUX 3 Action、UnifoLM-WLA、DreamZero、MolmoAct2、WALL-OSS | 候选/延迟/许可证，需实测 |

**6D pose 论文线索**：

- OMNI-PoseX（arXiv:2604.02759，2026-04-03）：面向具身任务的快速 6D pose 模型。
- G6D（arXiv:2609.23566，2026-09-20）：无需几何学习的 RGB-D 6D pose 求解器。
- Flow6D（arXiv:2606.23293，2026-06-22）：离散到连续 flow matching 的类别级 6D pose。
- AlignPose（arXiv:2512.20538，2025-12-23）：多视角特征度量对齐的泛化 6D pose。
- SCCV-6D（arXiv:2611.25819，2026-11-19）：多视角 RGB-D、料箱抓取。
- Pose-VLA（arXiv:2602.19710，2026-02-23）：通用位姿预训练，RoboTwin 79.5、LIBERO 96.0。
- OASIS（arXiv:2605.25829，2026-05-25）：用 SE(3) 轨迹预测对齐观测-动作空间，和 Metric-VLA 同属“位姿→动作”闭环。
- SAM3D-VLA（arXiv:2607.25912，2026-07-12）：冻结 SAM3D 教师，测试时无需深度/掩码，LIBERO 99.1、CALVIN 4.11，长程增益。
- ObjDream（arXiv:2610.20223，2026-10-14）：对象级理解+未来状态预测引导 VLA。
- Pose6DAug（arXiv:2606.20118，2026-06-18）：物理合理的多视角物体替换，+16.5%。
- **Metric-VLA（arXiv:2611.37830，2026-11-27）**：3D 物体位姿与动作闭环，pose token + CAD-free tracker，补偿滑移/扰动；基于 π0.5，和 UniBot 的 EE/关节控制最接近。

**MLLM/意图论文线索**：

- Indi “Act with Intent”（arXiv:2608.23478，2026-08-30）：冻结 VLM 教师蒸馏 intent 到 action decoder，测试时无教师；+20.4pp SimplerEnv、+6.2pp RoboCasa、+6.7pp real。
- RoboOmni（arXiv:2510.23763，ICLR 2026）：主动机器人操作的多模态意图，OmniAction 140k。
- IntenBot（arXiv:2605.04585，2026-05-06）：不精确多模态输入下的用户意图理解。
- HARP-Bench（arXiv:2611.11123，2026-11-17）：人在场分类 Cueing/Contribution/Interruption/Co-presence；7,000 demos、20 方法、最佳 62.0%、约 3× 退化。
- SocialVLA（arXiv:2610.02360，2026-10-02）：Unitree G1 音视频人类反应；recall 54.6/precision 69.5、47.9ms；UniBot 无音频，只能借视觉/状态机。
- ROVE（arXiv:2606.17011，2026-06-16）：人在回路的价值/恢复。
- EgoRecovery（arXiv:2607.19745，2026-07-22）：人类失败恢复示范，和 C16 的恢复数据思路一致。
- UniIntervene（arXiv:2606.12372，2026-06-10）：自主干预/接管。
- MPVI（arXiv:2606.00985，2026-06-01）：VLM 完成检查+本体触发，进度 +113%。
- SeqVLA（arXiv:2509.14138，2025-09-17）：完成感知的序列操作，完成头 100%/60% vs 30%/20%。
- StreamVLA（arXiv:2602.01100，2026-02-01）：完成状态门控，降低 48% 延迟并处理干扰。
- RePlan-VLA（arXiv:2611.23843，2026-11-18）：进度感知重规划，+21.9%/+10.4%。
- Waymark（arXiv:2609.36352，2026-09-28）：长程里程碑奖励。

**模型线索**：

- FLUX 3 Action 7B：open weights，32 actions，约 41ms B200，32GB BF16；代码 Apache-2.0，权重 HF 标签 `license: other` 且需申请访问；商用/竞赛条款需核。TabTabTab 实测真机可用，但仿真 ColorArrangement 100% 未迁移。
- UnifoLM-WLA-1.0：6B、64 任务、约 2500h 真机、Apache-2.0、2026-09-28 发布 base+微调代码、支持 LoRA/action expert；默认单卡 24GB 微调（冻结 VLM），12.5GB checkpoint；无公开成功率；包含 UniBot 数据。**是 UniBot 最自然的强基线**。
- π0.5：TabTabTab 发现关节空间更适合 π0.5、EE 更适合 UniFoLM；动作空间匹配比模型大小更重要。
- WALL-OSS-0.5、MolmoAct2、DreamZero：P2 备选/对照；DreamZero 14B 延迟过高，不作 180s 同步协议主线。

---

## 2. 三个灵感词的核实结论

### 2.1 6D 位姿估计：从“测试时外挂”改为“训练期几何教师”

**动机**：位置/未见物体/背景/人为干扰四个泛化轴都和“物体在哪里、手在哪里、目标在哪里”有关；6D pose 是最直接的空间表征。

**为什么不能直接外挂**：

- API 无深度/内参/物体 pose/CAD；双目虽已校正，但测试机器人/相机安装可能变化，外参需现场标定；外挂检测+分割+6D pose 会引入 100–300ms 延迟和第二个模型，触碰单模型灰区。
- 透明/反光/变形/铰接物体（试管、注射器、毛巾、拉链、袋子）6D pose 不可靠；32 任务里至少 7 个不适合把 6D pose 当主监督。
- 现场 1s 策略调用 + 180s 限制下，每步外挂几何模型不划算；TabTabTab 的 24 GPU 已是重资产。

**正确用法**：

1. 离线用双目/多视角/SAM3D/FoundationPose/Metric-VLA 式 CAD-free tracker 生成伪 6D pose、深度、物体 mask、EE-目标相对位姿；
2. 只保留高置信帧（重投影误差小、mask 稳定、物体刚性）；
3. 把几何信息蒸馏成 VLA 内部的对象中心 token / SE(3) 辅助头 / 目标位姿残差；
4. 推理只输入 RGB+状态，不调用任何几何模型；
5. 在 10–12 个刚性任务上先验证，再推广。

**与现有方案的差异**：Pose-VLA 做通用位姿预训练；OASIS 做 SE(3) 轨迹预测；SAM3D-VLA 用冻结 3D 教师；Metric-VLA 做 pose token + 动作闭环；ObjDream 做对象级未来状态。C14 的差异是：**面向 UniBot 的已校正双目 + 无 CAD/无深度 API，做“离线伪标签→单模型蒸馏”，并把几何 token 与子任务/完成意图、人类干扰恢复联合训练**；不是再训练一个 6D pose 模型。

**可行性**：中高。刚性物体任务可做；透明/变形任务只做辅助；伪标签噪声是主要风险；8×H100 可完成离线标注与微调。

### 2.2 多模态大模型：从“每步 agent”改为“离线教师 + 低频率意图头”

**动机**：MLLM 擅长读指令、拆子任务、判断完成/失败、解释人类行为；但现场延迟和单模型规则不允许每步调用。

**证据**：

- TabTabTab：agentic LLM 思考>3min，不可用；Qwen3.5-9B orchestrator 每 16 ticks 0.5s，完成检测 17%→90%，但每机器人多 1 GPU，且是第二模型。
- Indi：冻结 VLM 教师 → intent 表示 → 学生 VLA；测试时无教师；+20.4pp SimplerEnv、+6.2pp RoboCasa、+6.7pp real。
- SeqVLA/StreamVLA/RePlan-VLA/MPVI/Waymark：完成头/进度门控/重规划/里程碑奖励都能在策略内部做，不需要每步大模型。

**正确用法**：

- 离线用 MLLM 给 33k 演示打子任务边界、目标约束、完成/失败标签、人类干扰类型；
- 训练一个轻量 intent head（子任务分类 + 完成 BCE + 失败/干扰分类），接在 VLA 视觉-语言特征上；
- 推理每 chunk 或每 N chunks 跑一次 head（毫秒级），只在完成/异常/干扰时触发重规划；
- 可选：用 Indi 式表示蒸馏，把教师 intent 向量作为辅助目标，而非只做硬标签。

**与现有方案的差异**：TabTabTab 用外挂 9B orchestrator；C15 把它蒸馏进策略，保持单模型/低延迟；Indi 是通用表示蒸馏，C15 针对 UniBot 的 32 任务子任务本体、完成判定和人为干扰做结构化设计。

**可行性**：高。教师可离线跑；学生头很小；主要成本是标签质量与子任务本体设计。

### 2.3 意图理解：指令、进度、人类三层

| 层次 | 内容 | 现有做法 | v5 做法 | 价值 |
| --- | --- | --- | --- | --- |
| 指令意图 | 32 任务、5 条改述、颜色/顺序/空间约束 | 整任务 prompt；TabTabTab 子任务 prompt | C1 子任务语法 + 5 改述；C17 目标约束解析 | 低成本、稳定 |
| 进度意图 | 当前子任务、是否完成、是否卡住、剩余步骤 | 外挂 orchestrator；完成头 | C15 intent/completion head + C3 监控 | 最大瓶颈，直接提升成功率/进度 |
| 人类意图 | 推/拍/挡、移走物体、协助、旁观 | 几乎无专门处理；SocialVLA 用音频 | C16 视觉-only 状态机 + 恢复数据 | 第 5 泛化轴差异化 |

**人类干扰的赛题特异性**：

- 官方 5 类泛化明确含“人为干扰”；中文媒体（smzdm，2026-07-13，二级来源）描述为“测试中有人推/拍/挡”。
- HARP-Bench 把人在场分为 Cueing/Contribution/Interruption/Co-presence；最佳方法 62.0%，约 3× 退化。
- SocialVLA 在 G1 上用音频+视觉做人类反应，但 UniBot 无音频；我们只能用视觉（人手/物体位移/遮挡）+ 本体（关节电流/速度突变）。
- C16 设计：检测人手/物体突然移动→分类“移动/阻挡/拿走/协助”→暂停/让行/重定位/恢复/跳过；安全限速；人手离开 N 帧后恢复。用不计分单任务通道采集 100–200 条真实干扰数据；公开人手/ego 数据预训练。

**与现有方案的差异**：HARP-Bench 是评测基准，不是方法；SocialVLA 依赖音频；ROVE/EgoRecovery/UniIntervene 侧重恢复/干预数据；C16 把“人类意图分类 + 6D 物体重定位 + 子任务恢复”合成一个轻量状态机，且不引入第二个大模型。

**可行性**：中。数据少、评测细节未知是主要风险；但规则/安全兜底可先上线，学习模块后置。

---

## 3. 头部方案与瓶颈分析

### 3.1 预览榜不能当“头部方法”

8 条预览的步骤分与成功率线性关系过强，说明没有真实逐任务失败分布；模型名是开源基线，不是参赛队方法。能说的只有：**当前公开基线的成功率区间约 20–30%，步骤分约 28–39；离“稳定完成 32 任务”很远**。不能从预览榜推断“MolmoAct2 为什么第一”。

### 3.2 TabTabTab 的真实瓶颈（按杠杆排序）

| 瓶颈 | 证据 | 对本方案的含义 |
| --- | --- | --- |
| 完成检测/子任务切换 | 17%→90% 是最大提升；仍需 orchestrator | C15 完成头是最高杠杆；C3 兜底 |
| 相机位置/FOV/视觉域差距 | 约一半 sim-real 差距；换色/移起始位有效 | C4 相机预检+标签保持增强；C14 几何辅助 |
| 延迟/有效运动时间 | 1s 策略调用；0.5s orchestrator；180s 上限 | C2 计划缓存；C15 头毫秒级；不外挂大模型 |
| 真机数据依赖/仿真不迁移 | 33k 演示、2–11h/任务；仿真 0 迁移 | 只用官方真机+增强；不押仿真 |
| 单模型/规则灰区 | 外挂 9B orchestrator | 蒸馏进策略；外挂需书面确认 |
| 人类干扰 | TabTabTab 未提；官方单列 | C16 差异化 |

### 3.3 为什么 6D pose 不是第一优先

- 6D pose 解决“物体在哪”，但 TabTabTab 的最大瓶颈是“什么时候算完成/下一步做什么”；完成头比位姿精度更能直接提升成功率。
- 6D pose 在透明/变形/铰接任务上不可靠；32 任务里只有约一半适合。
- 测试时外挂 6D pose 触碰单模型/延迟风险；训练期蒸馏更稳。
- 因此 C14 是“支撑层”，C15/C16 是“收益层”；最终押注应把三者打包，但优先级明确。

---

## 4. 对 v4 判断的冲击与修正

| v4 判断 | v5 新证据 | v5 修正 |
| --- | --- | --- |
| 官方榜 Coming Soon，预览 JSON 是占位 | 页面已有 8 条预览，但 JSON 仍 `generated_from`、时间戳 2026-10-08、步骤分线性 | 改为“8 条合成预览，不是真实榜”；真实第一手仅 TabTabTab 31.6% |
| 主押注：子任务 prompt+监控+延迟服务 | TabTabTab 32 任务验证；完成检测 17%→90% | 保留，升级为 C15 意图蒸馏完成头；外挂 orchestrator 降为对照 |
| C4 颜色随机化按任务禁用 | TabTabTab 换色+同步改标签有效 | 改为“标签保持的颜色置换允许；不同步改标签的 hue-shift 禁止”；颜色顺序任务仍要同步改指令/目标 |
| C5 有状态接缝/计划缓存 | TabTabTab 外部 16 步/内部 32 步缓存 | 增补“外部 T_a=16、内部 H=32、K=2 缓存”作为实测配置 |
| C9 模型候选 | FLUX 3 Action 7B 真机可用；UnifoLM-WLA 6B Apache-2.0/24GB 微调 | FLUX 升为第一候选；UnifoLM-WLA 为最自然强基线；π0.5 对照 |
| C13 微移动 | 仍无底座平移证据 | 保留 P2；C14/C15/C16 优先 |
| 单模型规则 | TabTabTab 用 orchestrator 仍参赛 | 外挂是灰区；主路线蒸馏，外挂需书面确认 |
| 6D pose/MLLM 未入清单 | Metric-VLA/Indi/SAM3D-VLA 等强证据 | 新增 C14/C15/C16/C17/C18/C19；剪掉测试时外挂 6D pose/每步 agentic LLM |

---

## 5. 清单继承、合并与修剪（v5）

### 5.1 总表

| ID | 优先级 | 一句话 | v5 状态 |
| --- | --- | --- | --- |
| C0 | P0 | 协议/CI/pivot 安全层 | 继承，新增每任务截尾先验+限幅 |
| C1 | P0 | 子任务语法 + 5 条改述 + 轻量意图模板 | 升级，接 C15 |
| C2 | P0 | 延迟感知服务 + K=2 计划缓存 + N 端口微批 | 升级，吸收 TabTabTab 服务技巧 |
| C3 | P0 | 进度/完成/卡死监控 | 升级，接 C15 完成头 |
| C4 | P1 | 标签保持真实域随机化 + 相机鲁棒性 | 修正颜色口径 |
| C5 | P1 | 有状态接缝一致动作分块 | 升级，外部 T_a 固定/内部 H |
| C6 | P1 | 进度辅助目标 + 双指标评测 | 继承 |
| C7 | P2 | verifier/固定 N BoN | 继承，延迟高 |
| C8 | P2 | 检索/恢复数据/演示拼接 | 继承，接 C16 |
| C9 | P1 | 模型族/动作空间匹配 | 升级，FLUX 3 Action/UnifoLM-WLA |
| C10 | P2 | 动作平滑 | 并入 C5，不单列 |
| C11 | P2 | 离散 token/其他动作头 | 继承 |
| C12 | P2 | TTA/测试时视角适配 | 继承 |
| C13 | P2 | height/waist 微移动先验 | 继承 |
| C14 | P1 | 6D pose/立体几何教师 → 对象中心 VLA | **新增** |
| C15 | P1（最高） | MLLM 意图蒸馏 → 子任务/完成头 | **新增** |
| C16 | P1 | 人类干扰意图状态机 | **新增** |
| C17 | P2 | 目标约束解析 + 符号/视觉 verifier | **新增** |
| C18 | P2 | 6D pose 驱动物体替换增强 | **新增** |
| C19 | P2 | 立体深度/点云 token 输入 | **新增** |
| C20 | Cut | 测试时外挂 6D pose 模型/每步 agentic MLLM | **剪掉** |

### 5.2 新增点卡片（完整版见 ARTIFACT）

#### C14 6D pose/立体几何教师 → 对象中心 VLA（P1）

- **动机**：位置/未见物体/背景/人为干扰都依赖空间关系；双目可用但无几何标签；测试时外挂不可行。
- **与现有方案差异**：不是训练另一个 6D pose 模型；用离线伪标签/冻结教师，把对象中心 token、SE(3) 辅助头、目标位姿残差蒸馏进单一 VLA；针对 UniBot 的 32 任务和双目。
- **技术可行性**：中高；刚性任务先做；透明/变形/铰接只做辅助；伪标签噪声可控（高置信筛选）。
- **所需资源**：33k episodes；SAM3D/FoundationPose/OMNI-PoseX/G6D 等离线教师；8×H100 标注+微调；1–2×H20 推理；2–3 周。
- **落地步骤**：选 10–12 个刚性任务→离线双目深度/分割/6D pose→高置信筛选→在 π0.5/UnifoLM-WLA/FLUX 上加对象 token/SE(3) 辅助头→100-ep 配对 A/B→再推广。
- **风险**：无内参/测试相机变化；透明/反光/变形；伪标签误差；单模型规则；几何 token 可能挤占语言/动作容量。

#### C15 MLLM 意图蒸馏 → 子任务/完成头（P1，最高优先）

- **动机**：TabTabTab 完成检测 17%→90% 是最大提升；外挂 9B orchestrator 太贵/灰区；Indi 证明 intent 可蒸馏。
- **与现有方案差异**：把子任务选择/完成判断/失败检测做成策略内轻量头；不每步调用 MLLM；单模型、毫秒级；用 32 任务子任务本体和 5 条改述。
- **技术可行性**：高；教师离线标注；学生头小；主要成本是标签/本体。
- **所需资源**：33k 演示；Qwen3.5-VL/Gemini 等离线教师；8×H100 标注+微调；1×H20 推理；1–2 周。
- **落地步骤**：定义 5–8 步子任务本体→用夹爪状态变化+VLM 标边界→训子任务/完成/失败头→接 C3/C2 重规划→与整任务 prompt、外挂 orchestrator、oracle 子任务 prompt 做 100-ep A/B。
- **风险**：教师标签噪声；子任务本体与评分步不一致；完成头假阳性导致提前终止；单模型规则；长尾任务标签少。

#### C16 人类干扰意图状态机（P1）

- **动机**：第 5 泛化轴单列；现有 VLA 几乎不处理；HARP-Bench 显示人在场大幅退化；SocialVLA 证明 G1 上可做但依赖音频。
- **与现有方案差异**：视觉-only（人手/物体位移/遮挡）+本体突变；分类移动/阻挡/拿走/协助；接 C14 重定位、C15 恢复；不引入第二个大模型。
- **技术可行性**：中；先用规则/轻量检测器；真实干扰数据 100–200 条；公开人手/ego 数据预训练。
- **所需资源**：不计分单任务通道；100–200 条真实干扰 episode；1–2 GPU；2–3 周；人类演员。
- **落地步骤**：定义干扰分类→采集数据→训轻量检测/分类→接状态机（暂停/让行/重定位/恢复/跳过）→在单任务通道做 50–100 ep A/B→再上 32 任务。
- **风险**：评测干扰形式未知；过度暂停降低进度；人手误检；恢复策略可能碰撞；数据少。

#### C17 目标约束解析 + 符号/视觉 verifier（P2）

- **动机**：颜色顺序/水果匹配/拼写/计数等任务需要显式目标约束；完成头不够解释“是否满足约束”。
- **与现有方案差异**：MLLM 离线把指令解析成符号约束（颜色顺序、空间关系、数量、目标容器），轻量 verifier 检查；低频触发重规划；不每步调用大模型。
- **技术可行性**：中；32 任务约束明确；需要物体检测/位姿；可用成功演示自动生成标签。
- **所需资源**：32 任务规格；MLLM 离线；1–2 GPU；1 周。
- **落地步骤**：写 32 任务约束模板→生成 verifier 训练数据→训轻量 verifier→接 C15→在 ColorArrangement/FruitSorting/SpellRobot 等 A/B。
- **风险**：感知错误；任务特化工程；verifier 假阳性；与完成头冲突。

#### C18 6D pose 驱动物体替换增强（P2）

- **动机**：未见物体泛化；TabTabTab 换色/移起始位有效；Pose6DAug +16.5%；v4 对颜色增强过严。
- **与现有方案差异**：用 6D pose/多视角做物理合理的物体替换，保持接触/动作标签；颜色置换仅做标签保持版本；不是随机 hue-shift。
- **技术可行性**：中；需要 mesh/6D pose；离线渲染；重物/透明物体难。
- **所需资源**：SAM3D/mesh 重建；8×H100；2–3 周。
- **落地步骤**：选刚性任务→重建/收集 mesh→跟踪 6D pose→替换物体/颜色→同步改指令/目标→微调→ID/OOD A/B。
- **风险**：渲染伪影；物理不合理；mesh 质量；标签错误；sim-real gap。

#### C19 立体深度/点云 token 输入（P2）

- **动机**：双目可用；深度对背景/干扰物/位置泛化有帮助；OASIS/3DVLA/G3VLA 支持 3D 输入。
- **与现有方案差异**：不引入外部深度相机；用已校正双目估计深度/点云，编码成 token；与 C14 二选一或互补。
- **技术可行性**：中；内参/基线未知，需离线标定；透明/反光深度差；增加延迟。
- **所需资源**：双目标定；深度估计/点云编码；8×H100；2 周。
- **落地步骤**：标定→双目深度→点云 token→与 RGB-only 做 100-ep A/B→与 C14 蒸馏对比。
- **风险**：测试相机变化；标定误差；延迟；深度噪声；单模型容量。

#### C20 剪掉：测试时外挂 6D pose/每步 agentic MLLM

- **动机**：看起来直接，但规则/延迟/工程风险高。
- **差异**：不做。
- **可行性**：低。
- **资源**：省下。
- **步骤**：只在离线教师/对照实验中使用。
- **风险**：若主路线失败，可回退到“低频外挂+书面确认”，但不作为默认。

---

## 6. 实验矩阵（v5 增量）

| ID | 问题 | 自变量 | 指标 | 判据 |
| --- | --- | --- | --- | --- |
| E8 | 6D 几何教师是否有效 | baseline vs 对象 token vs SE(3) 辅助 vs 两者；C14 | 成功率、进度、位置/未见物体 OOD、伪标签 ADD/ADD-S、延迟 | 刚性任务≥100ep；延迟不升；OOD 提升≥12pt 才进主线 |
| E9 | 意图蒸馏是否替代 orchestrator | 整任务 prompt vs oracle 子任务 prompt vs 外挂 Qwen3.5-9B vs C15 头 | 成功率、进度、完成准确率、提前/延迟切换率、延迟 | C15 接近/超过外挂且延迟低；完成假阳性<5% |
| E10 | 人类干扰状态机 | 无处理 vs 规则暂停 vs C16 分类状态机 | 成功率、进度、碰撞、暂停时长、误暂停率 | 单任务通道 50–100ep；干扰场景提升≥15pt |
| E11 | 颜色/位置增强 | 无增强 vs 颜色置换+同步改标签 vs 位置增强 vs C18 物体替换 | ID/OOD 成功率、进度 | 颜色语义任务必须同步改指令；ID 掉>5pp 且 OOD 不升则剪 |
| E12 | 模型 pilot | π0.5 vs UnifoLM-WLA LoRA vs FLUX 3 Action vs WALL-OSS | 延迟、显存、成功率、许可证 | 先延迟/合规，再微调；现场 1s 预算 |
| E13 | 外挂 6D pose vs 蒸馏 | 外挂检测+pose vs C14 蒸馏 | 延迟、成功率、规则风险 | 外挂若延迟/规则不可接受则淘汰 |
| E14 | 立体深度 token | RGB vs RGB+双目深度/点云 | OOD、延迟、显存 | 与 C14 对比，选更稳的 |

**统计口径**：每条件≥100 episodes 配对；按 17% 翻转、5% 假阳、80% 功效，约分辨 12pt；官方每任务 10 次只作方向验证。记录成功率（主）、进度分（次）、完成/切换、干扰恢复、seam jerk、限幅、P50/P95 延迟。

---

## 7. 落地路线（v5）

- **MVP-0（1 周）**：协议/CI/pivot 安全层 + mock 重放 + 延迟日志；0 协议错误、0 pivot 越界。
- **MVP-1（2–3 周）**：不计分单任务通道（ColorArrangement 或 HangCup）；C1 子任务 prompt + 5 改述；C15 完成头最小版；C16 规则状态机最小版；100-ep 本地/排队 A/B。
- **MVP-2（4–6 周）**：UnifoLM-WLA/FLUX pilot + C14 刚性任务几何蒸馏 + C15 全量意图头；32 任务单模型初版合法提交。
- **MVP-3（6–8 周）**：C16 真实干扰数据 + C2 缓存/批处理 + C4 相机增强；按 E8–E14 结果上线。
- **MVP-4（冲刺）**：C17/C18/C19 只在有明确增益时加入；保持单模型/低延迟/可回退。

---

## 8. 风险与待确认

1. **单模型边界**：外挂 orchestrator/pose 模型是否算多模型；需邮件 `challenge_support@unitree.com` 确认，并保留书面回复。
2. **官方信息缺口**：规则 2.2 后截断；N 端口数、单任务通道配额、步骤分定义、截止日期、权重许可证待确认。
3. **真实榜缺失**：8 条预览是合成；TabTabTab 31.6% 是第三方自报；不能把两者混为官方结论。
4. **6D pose 数据风险**：无内参/深度/物体 pose/CAD；双目标定/测试相机变化；透明/反光/变形/铰接不可靠；伪标签噪声。
5. **意图标签风险**：子任务本体与评分步不一致；MLLM 教师幻觉；完成头假阳性；长尾任务标签少。
6. **人类干扰数据风险**：评测干扰形式未知；真实数据采集配额；过度暂停降低进度；安全风险。
7. **模型/许可证风险**：FLUX 权重 `license: other`/需申请；UnifoLM-WLA 无公开成功率；6B 模型现场延迟/显存需实测。
8. **证据风险**：多数论文是其他平台/仿真；TabTabTab 当前限流；官方预览榜不可当真实数据。

---

## 9. 本轮押注（一句话）

**在 FLUX 3 Action / UnifoLM-WLA 单一策略上，押注“训练期 6D 位姿/立体几何教师 + MLLM 意图教师”双蒸馏：把对象中心几何 token、子任务/完成意图头和人类干扰恢复都内化进一个模型，推理零外挂；其中 C15 完成头与 C16 人为干扰状态机优先于 C14 纯位姿精度。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# ARTIFACT — UniBot World Challenge 策略研究产物（v5，2026-12-19）

## 结论（先看这里）

- **核实对象**：宇树 **UniBot World Challenge**，G1 人形、32 个桌面操作任务、5 类泛化（位置/干扰物/背景/未见物体/人为干扰）、每任务 10 次×180s、单一通才模型、官方远程 API。不是其他同名 UniBot。
- **官方榜仍是合成预览**：页面 8 条记录最高 MolmoAct2 29.7%/39.0，但 `leaderboard_data.json` 为 `generated_from: gen_leaderboard.py`、时间戳 2026-10-08，`step_score ≈ k × success_rate`（k=1.3053–1.3707，最大残差<0.006），runs 256/256，详情需登录且无视频，底部仍“即将发布”。不能当真实榜，也不能据此分析“头部方法”。
- **真实第一手是 TabTabTab 第三方自报**：2026-12-18 博客、现场 2026-10-23、8 台 G1，31.6% 成功率/52.1 进度分；FLUX 3 Action 7B WAM + Qwen3.5-9B orchestrator；完成检测 17%→90%；1s 策略调用；24 GPU；仿真不迁移；相机位置约解释一半 sim-real 差距。
- **v5 主押注**：在 FLUX 3 Action / UnifoLM-WLA 单一策略上，把 **6D 位姿/立体几何教师** 与 **MLLM 意图教师** 双蒸馏进同一模型：对象中心几何 token + 子任务/完成意图头 + 人类干扰恢复；推理零外挂。
- **优先级**：C15（意图/完成头）≥ C16（人为干扰）> C14（6D 几何）> C17/C18/C19；C0–C5 仍是工程底座。
- **两个修正**：① 官方榜已有 8 条预览，但仍是合成占位；② 颜色增强不能一刀切禁用——**颜色置换+同步改指令/目标**是标签保持的，TabTabTab 已证明有效；任意 hue-shift 且不同步重标注仍禁止。

---

## 1. 赛事、榜单与接口事实

### 1.1 官方预览榜：8 条记录，全部<30%

| 排名 | 条目 | 成功率 | 步骤分 | 说明 |
| --- | --- | --- | --- | --- |
| 1 | MolmoAct2 / DexHacker | 29.7% | 39.0 | 预览 |
| 2 | WALL-OSS-0.5 / ... | 28.5% | 38.9 | 步骤分高于第 1，排序先看成功率 |
| 3 | DreamZero / ... | 27.9% | 37.9 | 预览 |
| 4 | Spirit-v1.5 / ... | 25.9% | 34.4 | 预览 |
| 5 | DM0 / ... | 23.5% | 31.7 | 预览 |
| 6 | PI-0.5 / ... | 22.8% | 30.6 | 预览 |
| 7 | GigaBrain-0 / ... | 22.6% | 29.5 | 预览 |
| 8 | GR00T N1.5 / ... | 20.5% | 28.1 | 预览 |

**合成证据**：

- `generated_from: gen_leaderboard.py`；Jina 时间戳 2026-10-08；首页/Leaderboard/Runs 仍 Coming Soon；页面底部“即将发布”。
- 每个模型 32 个任务的 step score 与 success rate 近似线性，k 在 1.3053–1.3707，最大残差<0.006；真实评测不会这么干净。
- runs 256/256（8×32）但详情页需登录、无视频/逐局记录；8 个“用户”都是开源模型名，不是实际参赛队。
- 结论：**用户“榜首<30%”对预览成立（29.7%），但不能当真实比赛头部**；真实第一手只有 TabTabTab 31.6%。

### 1.2 TabTabTab 现场复盘（第三方自报，未复现）

来源：https://tabtabtab.ai/blog/unibot-challenge ，2026-12-18；现场 2026-10-23 杭州；上轮抓取 `/tmp/unibot/tab.md`（661 行），2026-12-19 重访被限流。

| 维度 | 事实 |
| --- | --- |
| 规模 | 8 台 G1 并行 4 小时；32 任务×10 次×180s；官方现场计分 |
| 成绩 | 自报平均 31.6% 成功率、52.1 进度分 |
| 旗舰 | FLUX 3 Action 7B WAM；32 步计划 |
| 编排 | Qwen3.5-9B orchestrator，每 16 ticks（约 0.5s） |
| 服务 | 内部规划 32 步、外部只返回 16 步，剩余缓存；策略调用约 1s |
| 算力 | 8 机器人×（2×H20+1 orchestrator）=24 GPU；训练 8×H100 21 天，约 $6,700 |
| 数据 | 33k 演示，2–11h/任务；18.3M frames/667GB；真机 only |
| 关键提升 | 完成检测 17%→90%；子任务 prompt 远好于整任务指令；换色+移起始位有效；4-tap 平滑 |
| 关键失败 | 仿真完全不迁移；相机位置/FOV 约一半视觉差距；agentic LLM 思考>3min 太慢；Pi0.5 最佳 chunk 10–16/25，UniFoLM 全 25 |
| 规则灰区 | 外挂 9B orchestrator 是第二个模型；规则只禁止“按任务混用多模型”，未明确禁止任务无关共享模块 |

### 1.3 规则与接口

来源：飞书规则英文/中文文档、`unibot_submission` README、`example_policy.py`，检索 2026-12-19；规则 2.1 后经 Jina 截断。

- 32 任务；每任务 10 次=5 类泛化×2；单次≤180s；排序：平均成功率→平均步骤分→更早提交。
- 主赛道必须用**单一模型**完成所有任务；“为不同任务混用多个模型”禁止；不限制架构。
- 选手自部署，官方远程 API 调用；N 台机器人/端口；每端口状态隔离；`reset()` 清空 episode 状态。
- 一个 Policy 类；`metadata`：`control_space`（joint/ee）、`obs_delta_indices`、`image_resize`、固定 `action_chunk_size`、`token`。
- `get_action` 返回固定长度 chunk；每个动作带 `meta.token`；`action_chunk_size` 全局固定，不能动态改。
- 观测：4 路 RGB（左右高/左右腕）、双臂/夹爪/EE/lower_body 状态、语言；**无深度、无内参、无物体 pose/CAD**。数据集有 `state_d435`/`state_torso`，API 不发。
- 现场策略调用约 1s；N 官方待定，TabTabTab 用 8。

**单模型判断**：外挂 orchestrator/pose 模型是否算“多模型”未明确；TabTabTab 用 9B orchestrator 仍获 31.6%，说明至少未被取消资格。但 v5 主路线是**蒸馏进策略**；若保留外挂，只作为任务无关共享模块，并邮件 `challenge_support@unitree.com` 确认。

### 1.4 数据审计

来源：HF collection 32 个 `G1_Dex1_*`、`meta/info.json`、`meta/tasks.parquet`、`meta/stats.json`，检索 2026-12-19。

- 32 仓库；官方 32,000 条/169h；第三方统计 33,276 episodes、18.28M frames、约 811GB；Apache-2.0；LeRobot v3.0。
- 4 相机：`head_stereo_left/right`（已校正双目）+ `wrist_left/right`；480×640×3、30fps、AV1。
- 状态：双臂 7、夹爪 1、lower_body 15、legs 6、EE pose base/torso、`state_d435`、waist 3；动作：双臂/夹爪/pivot/base。
- `action.pivot` 7 维：`vx, vy, angle_z, pivot_3, pivot_4, pivot_5, height`。
- 语言：32 任务各 5 条 `@` 同义改述；含颜色顺序/匹配语义（ArrangePlates、ColorArrangement、FruitSorting、StackBowls）。
- **无物体 6D pose、CAD、深度、相机内参**；双目只是“有立体图像”，不是“有几何标签”。

**pivot 关键统计（v4 审计，v5 沿用）**：

- 底座 `vx/vy` 均值≈0、std≤0.003；`angle_z` std≤0.012；无持续移动。
- `height` 均值 0.727–0.740，最低帧 0.608，最高 0.74；可用垂直范围约 13cm。
- `pivot_4` 多数任务恒 0.15；FoldTowel≈0.12、StorePaddle≈0.113、OrganizeTools≈0.214 且变化大；`pivot_5`≈0；`pivot_3` 多数≈0，OrganizeTools 例外。
- **全零不是中性**：height=0 偏离约 0.74m；pivot_4=0 偏离多数任务 0.15。必须每任务截尾中位数先验+限幅。

**32 任务按 6D pose 适用性分组（人工初判）**：

| 组别 | 任务 | 含义 |
| --- | --- | --- |
| 刚性/位姿友好（约 16–18） | HangCup、FruitBasket、FruitSorting、ColorArrangement、PlacePhotoFrames、OrganizeBookshelf、ToolboxStorage、PickOutBatteries、OrganizeTools、OrganizeStationery、PaperCupStacking、ClearPlates、SpellRobot、StorePaddle、StackCups、StackBowls、PackPhone、OrganizePencilCase | C14 先做这一组 |
| 铰接/精细插入（约 6–7） | DisconnectEthernet、PlugCharger、Unlock、OpenPillBottle、ZipUp、PlugInEthernet、RemovePinnedNote | 6D pose 只做粗定位 |
| 变形/透明/动态（约 7） | PackDoll、FoldTowel、PackBag、ConveyorFoodSorting、StoreEarphones、SyringeWaterTransfer、ArrangeTestTubes | 6D pose 不可靠，只做辅助 |

---

## 2. 三个灵感词的技术推导

### 2.1 6D 位姿：从教师到对象中心 VLA

**可用信号**：

- 双目已校正：可离线算深度/点云；但无内参/基线，需标定；测试相机安装可能变化。
- 腕部相机：近距离物体细节；但视野小、遮挡多。
- EE pose/关节状态：手-物相对位姿的强先验；比纯视觉 6D pose 更稳。
- 无物体 pose/CAD：需 SAM3D/多视角重建 mesh，或 FoundationPose/Metric-VLA 式 CAD-free tracker。

**适用性**：

- 刚性、纹理丰富、非透明：6D pose 可信。
- 透明/反光（试管、注射器、杯子）：深度/pose 噪声大，只做高置信筛选。
- 变形（毛巾、袋子、玩偶）：6D pose 定义不唯一，不做主监督。
- 铰接（锁、拉链、瓶盖）：物体整体 pose 不够，需要部件 pose/交互点；C14 只做辅助。

**蒸馏设计**：

```
离线：
  for task in rigid_tasks:
    for episode in demos:
      for frame in episode:
        mask = open_vocab_seg(frame, target_object)
        depth = stereo_depth(frame.left, frame.right)   # 需离线标定
        mesh = SAM3D_reconstruct(target_object)          # 或已知 CAD
        pose = FoundationPose(mask, depth, mesh)         # 或 Metric-VLA tracker
        if reproj_error < eps and mask_iou > tau:
          keep(frame, mask, depth, pose, ee_pose)
  train:
    L = L_action + λ1 L_object_pose + λ2 L_se3 + λ3 L_depth + λ4 L_goal_residual
```

- **对象中心 token**：把目标物体 mask/pose 编码成少量 token，注入 VLA 视觉-语言序列；动作 expert 通过 cross-attention 读取。
- **SE(3) 辅助头**：从 VLA 特征预测 EE→目标相对位姿/下一关键位姿；只在训练期有监督，推理可不用。
- **目标位姿残差**：对放置/插入任务，预测相对目标 pose 的残差，类似 Metric-VLA 的闭环；比绝对 6D pose 更稳。
- **推理**：只输入 RGB+状态；不调用分割/深度/pose 模型；对象 token 由 VLA 内部生成。

**为什么不是测试时外挂**：

- 单模型规则灰区；第二个模型增加 100–300ms 延迟；现场 1s 预算/8 端口不划算。
- 无内参/深度；测试相机变化；透明/变形不可靠。
- TabTabTab 24 GPU 已是重资产；外挂几何模型会进一步加重。

**与现有方案差异**：

- Pose-VLA：通用位姿预训练；C14 用离线伪标签蒸馏，不要求测试时 pose 输入。
- OASIS：SE(3) 轨迹预测；C14 把 SE(3) 作为辅助头，不替代动作。
- SAM3D-VLA：冻结 3D 教师；C14 面向 UniBot 双目/无 CAD，且与意图/干扰联合。
- Metric-VLA：pose token + CAD-free tracker；C14 借其闭环思想，但推理零外挂。
- ObjDream：对象级未来状态；C14 只做几何 token/辅助头，降低复杂度。

**可行性**：中高。刚性任务先做；伪标签噪声可控；8×H100 可完成；透明/变形任务只做辅助。

### 2.2 MLLM：从每步 agent 到离线教师 + 意图头

**延迟预算**：

- 现场策略调用约 1s；180s/任务；T_a=16 时每 0.53s 一次调用。
- 外挂 9B orchestrator 每 16 ticks 0.5s，已占约一半延迟预算；agentic LLM>3min 不可用。
- 策略内 intent head 应为毫秒级；每 chunk 或每 N chunks 一次。

**蒸馏设计**：

```
离线教师：
  subtask_label = MLLM(frame, instruction, gripper_state, history)
  completion_label = MLLM(frame_before, frame_after, instruction, subtask)
  failure_label = MLLM(...)
  constraint = MLLM(instruction)   # 颜色顺序/空间/数量/目标容器
学生：
  intent_token = IntentHead(VLA_features)
  L = L_action + λ_sub L_subtask + λ_comp L_completion + λ_fail L_failure + λ_con L_constraint
推理：
  every chunk: intent_token -> subtask/completion/failure
  if completion > τ and proprio_trigger: advance subtask
  if failure/stuck: replan
```

- **子任务本体**：reach/grasp/lift/transport/align/insert/place/release/open/close/pour/fold/zip/wipe；每任务 5–8 步，和评分步尽量对齐。
- **完成判定**：视觉完成头 + 本体触发（夹爪状态稳定、EE 速度低、接触力/电流特征）；避免 VLM 幻觉导致提前终止。
- **失败检测**：滑落、未抓住、碰撞、物体掉落、卡住、错物体；触发 C3 重规划。
- **约束解析**：颜色顺序、水果-盘子匹配、拼写、计数、目标容器；C17 单独做 verifier。

**与现有方案差异**：

- TabTabTab：外挂 Qwen3.5-9B orchestrator；C15 蒸馏进策略，单模型/低延迟。
- Indi：通用 intent 表示蒸馏；C15 用结构化子任务/完成/失败标签，适合 32 任务。
- SeqVLA/StreamVLA/RePlan-VLA/MPVI：完成头/门控/重规划；C15 把它们合成一个多任务头，并与 C14/C16 联合。
- RoboOmni/IntenBot：多模态意图；UniBot 只有语言+4 RGB，C15 用视觉-语言意图。

**可行性**：高。教师离线；学生头小；主要成本是标签质量/子任务本体。

### 2.3 意图理解：指令、进度、人类

| 层次 | 输入 | 输出 | 方法 | 价值 |
| --- | --- | --- | --- | --- |
| 指令意图 | 语言（5 改述） | 任务 ID、目标约束 | C1 子任务语法；C17 约束解析 | 低成本稳定 |
| 进度意图 | RGB、状态、历史 | 当前子任务、完成/失败 | C15 intent/completion head；C3 监控 | 最大瓶颈 |
| 人类意图 | RGB、物体位移、本体突变 | 无/移动/阻挡/拿走/协助/推 | C16 状态机 | 第 5 泛化轴差异化 |

**人类干扰设计**：

- 官方 5 类泛化含“人为干扰”；中文媒体（smzdm，2026-07-13，二级来源）描述“推/拍/挡”。
- HARP-Bench（arXiv:2611.11123）：Cueing/Contribution/Interruption/Co-presence；7,000 demos、20 方法、最佳 62.0%、约 3× 退化。
- SocialVLA（arXiv:2610.02360）：G1 音视频人类反应，报告毫秒级推理；UniBot 无音频，只借视觉/状态机思路。
- ROVE（arXiv:2606.17011）、EgoRecovery（arXiv:2607.19745）、UniIntervene（arXiv:2606.12372）：恢复/干预数据/人在回路；C16 借其恢复训练。
- 设计：人手/物体位移检测→分类→暂停/让行/重定位/恢复/跳过；安全限速；人手离开 N 帧后恢复；规则兜底先上线。

**与现有方案差异**：HARP-Bench 是基准；SocialVLA 依赖音频；C16 是视觉-only、单模型、与 C14 重定位/C15 子任务恢复联动。

### 2.4 单模型打包

- 一个 Policy 类；C14 对象 token/SE(3) 辅助头、C15 intent head、C16 状态机都在同一网络/同一进程内；不调用外部大模型。
- 训练期教师（6D pose/MLLM）只在离线；推理图不含教师。
- 服务端：每端口状态、K=2 计划缓存、fresh-obs 门控、接缝混合、pivot 限幅、`meta.token`。
- 若 C16 用独立小检测器，也算“辅助模块”；为降低规则风险，优先把检测特征蒸馏进策略，或使用极轻量规则/共享视觉 backbone。

---

## 3. 创新点清单（v5）

### 3.1 全清单六字段矩阵（简版）

| ID | 优先级 | 动机 | 与现有方案差异 | 可行性 | 所需资源 | 落地步骤 | 风险 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C0 协议/pivot 安全 | P0 | 协议错误/零动作会直接失败 | 每任务截尾先验+限幅，非全局 zeros | 高 | 32 任务 stats/parquet；CPU | 建 prior→限幅→mock 重放→单元测试 | 离群值污染；测试分布变化 |
| C1 子任务语法+5 改述 | P0 | 整任务 prompt 太粗；5 改述免费 | 评分步对齐的子任务模板；语言增强 | 高 | 32 tasks.parquet；训练 | 写模板→混 5 改述→A/B | 子任务与评分步不一致 |
| C2 延迟服务+缓存 | P0 | 1s 调用/180s 限制 | K=2 缓存+fresh-obs 门控+N 端口微批 | 高 | 服务代码；N 端口 | 缓存→门控→压测→回退 K=1 | 门控误报/缓存过期 |
| C3 进度/完成监控 | P0 | 卡死/提前终止 | 规则+同模型头；接 C15 | 高 | 演示；轻量头 | 规则→头→重规划 | 假阳性/假阴性 |
| C4 标签保持 DR | P1 | 背景/位置/外观泛化 | 颜色置换需同步改标签；相机预检 | 中高 | 真实数据；增强管线 | 白名单→配比→100ep A/B | 颜色语义破坏；视角无重定向 |
| C5 接缝一致分块 | P1 | 块边界抖动/延迟 | 外部 T_a 固定，内部 H/缓存/混合 | 高 | 服务代码；动作日志 | m/alpha 扫描→动态任务单列 | 混合破坏接触 |
| C6 进度辅助+双指标 | P1 | 只看成功率噪声大 | 进度分+seam/延迟/饱和 | 高 | 评测脚本 | 冻结基准→日志→统计 | 指标过拟合 |
| C7 verifier/BoN | P2 | 提升选择 | 固定 N，零额外调用才考虑 | 中 | 候选动作；延迟 | 离线评估→小规模 | 延迟高 |
| C8 检索/恢复数据 | P2 | 长尾/恢复 | 真实演示检索/拼接 | 中 | 数据管线 | 先证增量→再上线 | 分布错配 |
| C9 模型/动作空间 | P1 | 模型强但接口不匹配 | joint/EE 按预训练选；FLUX/UnifoLM | 高 | GPU；权重 | pilot→延迟→微调 | 许可证/显存/延迟 |
| C10 动作平滑 | P2 | 抖动 | 并入 C5 | 高 | 无 | 不单列 | 过度平滑 |
| C11 离散 token/动作头 | P2 | 动作表示 | 备选 | 中 | 训练 | 小规模 | 精度/延迟 |
| C12 TTA/视角适配 | P2 | 测试视角变化 | 测试时轻量适配 | 中 | 无标签测试 | 离线验证 | 规则/延迟 |
| C13 height/waist 微移动 | P2 | 可达/放置高度 | 先验+残差，不做底座平移 | 中 | pivot 统计 | 5 任务 A/B | 越界/碰撞 |
| C14 6D 几何教师 | P1 | 空间泛化 | 离线伪标签→对象 token/SE(3)；零外挂 | 中高 | 8×H100；双目；教师 | 刚性任务→蒸馏→A/B | 伪标签/透明/内参 |
| C15 意图蒸馏 | P1 | 完成检测最大瓶颈 | 单模型 intent/completion head；替代 9B orchestrator | 高 | 8×H100；MLLM 教师 | 本体→标注→头→A/B | 标签噪声/假阳性 |
| C16 人类干扰状态机 | P1 | 第 5 泛化轴 | 视觉-only 分类+恢复；非音频 | 中 | 单任务通道；100–200ep | 分类→采集→状态机→A/B | 数据少/评测未知 |
| C17 约束 verifier | P2 | 颜色/顺序/计数 | 符号约束+轻量 verifier | 中 | 32 任务规格；MLLM | 模板→标签→verifier→A/B | 感知错误/特化 |
| C18 物体替换增强 | P2 | 未见物体 | 6D pose 物理合理替换；标签保持 | 中 | mesh；8×H100 | 重建→替换→微调→A/B | 伪影/物理不合理 |
| C19 立体深度 token | P2 | 背景/干扰物 | 双目深度/点云 token；无外接传感器 | 中 | 标定；8×H100 | 标定→深度→token→A/B | 标定/延迟/噪声 |
| C20 测试时外挂 6D/agentic | Cut | 看似直接 | 不做主路线 | 低 | 省 | 仅离线/对照 | 单模型/延迟 |

### 3.2 新增点详细卡

#### C14 6D pose/立体几何教师 → 对象中心 VLA（P1）

- **动机**：位置/未见物体/背景/人为干扰都需要空间关系；双目可用但无几何标签；测试时外挂不可行。
- **差异**：不是训练另一个 6D pose 模型；用离线伪标签/冻结教师，把对象中心 token、SE(3) 辅助头、目标位姿残差蒸馏进单一 VLA；针对 UniBot 双目/32 任务。
- **可行性**：中高；刚性任务先做；透明/变形/铰接只做辅助；高置信筛选可控。
- **资源**：33k episodes；SAM3D/FoundationPose/OMNI-PoseX/G6D 等；8×H100 标注+微调；1–2×H20 推理；2–3 周。
- **步骤**：选 10–12 刚性任务→离线深度/分割/6D pose→高置信筛选→加对象 token/SE(3) 头→100-ep A/B→推广。
- **风险**：无内参/测试相机变化；透明/反光/变形；伪标签误差；单模型规则；几何 token 挤占容量。

#### C15 MLLM 意图蒸馏 → 子任务/完成头（P1，最高）

- **动机**：TabTabTab 完成检测 17%→90% 是最大提升；外挂 9B orchestrator 太贵/灰区；Indi 证明 intent 可蒸馏。
- **差异**：子任务选择/完成/失败做成策略内轻量头；不每步调用 MLLM；单模型、毫秒级；32 任务本体+5 改述。
- **可行性**：高；教师离线；学生头小；主要成本标签/本体。
- **资源**：33k 演示；Qwen3.5-VL/Gemini 等离线教师；8×H100；1×H20 推理；1–2 周。
- **步骤**：定义 5–8 步本体→夹爪状态+VLM 标边界→训子任务/完成/失败头→接 C3/C2→与整任务 prompt、外挂 orchestrator、oracle 子任务 prompt 做 100-ep A/B。
- **风险**：教师标签噪声；本体与评分步不一致；完成假阳性；单模型规则；长尾标签少。

#### C16 人类干扰意图状态机（P1）

- **动机**：第 5 泛化轴单列；现有 VLA 几乎不处理；HARP-Bench 显示人在场大幅退化；SocialVLA 证明 G1 可做但依赖音频。
- **差异**：视觉-only（人手/物体位移/遮挡）+本体突变；分类移动/阻挡/拿走/协助/推；接 C14 重定位、C15 恢复；不引入第二个大模型。
- **可行性**：中；规则/轻量检测器先上线；100–200 条真实干扰数据；公开人手/ego 数据预训练。
- **资源**：不计分单任务通道；100–200 episode；1–2 GPU；2–3 周；人类演员。
- **步骤**：定义分类→采集→训检测/分类→状态机（暂停/让行/重定位/恢复/跳过）→单任务 50–100ep A/B→32 任务。
- **风险**：评测干扰形式未知；过度暂停降低进度；人手误检；恢复碰撞；数据少。

#### C17 目标约束解析 + 符号/视觉 verifier（P2）

- **动机**：颜色顺序/水果匹配/拼写/计数需要显式约束；完成头不解释“是否满足约束”。
- **差异**：MLLM 离线解析符号约束；轻量 verifier 检查；低频触发重规划；不每步调用大模型。
- **可行性**：中；32 任务约束明确；需物体检测/位姿；成功演示可自动生成标签。
- **资源**：32 任务规格；MLLM 离线；1–2 GPU；1 周。
- **步骤**：写 32 任务约束模板→生成 verifier 数据→训轻量 verifier→接 C15→ColorArrangement/FruitSorting/SpellRobot A/B。
- **风险**：感知错误；任务特化工程；verifier 假阳性；与完成头冲突。

#### C18 6D pose 驱动物体替换增强（P2）

- **动机**：未见物体泛化；TabTabTab 换色/移起始位有效；Pose6DAug +16.5%；v4 对颜色增强过严。
- **差异**：6D pose/多视角物理合理替换，保持接触/动作标签；颜色置换只做标签保持版本；非随机 hue-shift。
- **可行性**：中；需 mesh/6D pose；离线渲染；重物/透明难。
- **资源**：SAM3D/mesh；8×H100；2–3 周。
- **步骤**：选刚性任务→重建/收集 mesh→跟踪 6D pose→替换物体/颜色→同步改指令/目标→微调→ID/OOD A/B。
- **风险**：渲染伪影；物理不合理；mesh 质量；标签错误；sim-real gap。

#### C19 立体深度/点云 token 输入（P2）

- **动机**：双目可用；深度对背景/干扰物/位置泛化有帮助；3DVLA/OASIS 支持 3D 输入。
- **差异**：不引入外部深度相机；用已校正双目估计深度/点云，编码 token；与 C14 二选一/互补。
- **可行性**：中；内参/基线未知需标定；透明/反光深度差；增加延迟。
- **资源**：双目标定；深度/点云编码；8×H100；2 周。
- **步骤**：标定→双目深度→点云 token→与 RGB-only 100ep A/B→与 C14 对比。
- **风险**：测试相机变化；标定误差；延迟；深度噪声；容量。

### 3.3 继承点 v5 更新

| ID | v5 更新 |
| --- | --- |
| C0 | 每任务 `prior=median(trimmed pivot)`、`lo/hi=p0.5/p99.5`；模式 A 裁剪/模式 B 残差；禁止 zeros 回退；height 下限。 |
| C1 | 子任务模板与评分步对齐；32 任务 5 条改述混入 prompt/训练；接 C15 意图头。 |
| C2 | 外部 T_a 固定；内部 H=K·T_a；K=2 计划缓存；fresh-obs 门控；N=8 微批；缓存未 ready 时 K=1 回退。 |
| C3 | 规则/轻量头；完成/失败/卡死；接 C15；触发重规划。 |
| C4 | 语言/外观/裁切/背景增强；颜色置换必须同步改指令/目标；相机/FOV 大偏移需重定向，不做朴素 2D 伪造；仿真不做主线。 |
| C5 | 上一块尾部锚定前 m 步（m=2 默认）；alpha 衰减；pivot 再限幅；动态任务单列；不改 T_a。 |
| C6 | 100-ep 配对；成功率主、进度分次；记录 seam jerk/饱和/延迟/有效运动时间。 |
| C9 | 候选：FLUX 3 Action 7B、UnifoLM-WLA 6B LoRA、π0.5、WALL-OSS；joint/EE 按预训练匹配；先测延迟/许可证。 |
| C13 | height/pivot_4 先验+残差；只在 5 个任务 A/B；不做底座平移。 |

### 3.4 Cut

- 测试时外挂 6D pose 模型/每步 agentic MLLM 作为主路线；
- 主动移动底座/步行/全身 loco-manipulation 主线；
- 仿真数据/回放作为主训练数据；
- 任意 hue-shift 且不同步改指令/目标的颜色增强；
- 动态 `action_chunk_size`、跨 episode 在线记忆、自适应 N、尾任务多模型路由、步骤分当第一目标。

---

## 4. 实验矩阵

### 4.1 继承实验（E0–E7，v4 细化）

| ID | 问题 | 自变量 | 指标 | 判据 |
| --- | --- | --- | --- | --- |
| E0 | 协议/安全件 | token/隔离/reset/pivot/mock | 协议错误、越界、日志 | 0 错误 |
| E1 | pivot 先验 | zeros vs mean vs 截尾先验；A/B 模式 | 成功率、进度、饱和/碰撞 | 4 任务≥100ep |
| E2 | 子任务/语言 | 整任务 vs 子任务×单模板/5 改述；监控 | 成功率、进度、切换/卡死 | 跨 12pt 噪声 |
| E3 | 域随机化 | 裁切/外观/背景/语言；配比；颜色白名单 | ID/OOD 成功率 | 颜色语义同步改标签 |
| E4 | 接缝/历史 | m/alpha；短/长历史；静态/动态 | seam jerk、成功率、延迟 | 动态任务单列 |
| E5 | 缓存/批处理 | T_a×K×门控；N=8 | 停顿、P95、成功率 | 门控误报则 K=1 |
| E6 | 模型 pilot | π0.5/UnifoLM/FLUX/WALL-OSS | 延迟、显存、成功率、许可证 | 先延迟/合规 |
| E7 | 微移动 | 固定 vs height/pivot_4 残差 | 成功率、碰撞/饱和 | 5 任务 A/B |

### 4.2 新增实验（E8–E14）

| ID | 问题 | 自变量 | 指标 | 判据 |
| --- | --- | --- | --- | --- |
| E8 | 6D 几何教师 | baseline vs 对象 token vs SE(3) vs 两者 | 成功率、进度、位置/未见物体 OOD、ADD/ADD-S、延迟 | 刚性≥100ep；OOD≥12pt |
| E9 | 意图蒸馏 | 整任务 vs oracle 子任务 vs 外挂 9B vs C15 | 成功率、进度、完成准确率、切换率、延迟 | C15 接近/超过外挂；假阳<5% |
| E10 | 人类干扰 | 无 vs 规则暂停 vs C16 | 成功率、进度、碰撞、暂停/误暂停 | 单任务 50–100ep；+15pt |
| E11 | 颜色/位置/物体替换 | 无 vs 颜色置换+同步标签 vs 位置 vs C18 | ID/OOD | 颜色任务必须同步；ID 掉>5pp 且 OOD 不升则剪 |
| E12 | 模型 pilot | π0.5/UnifoLM/FLUX/WALL-OSS | 延迟/显存/成功率/许可证 | 1s 预算 |
| E13 | 外挂 vs 蒸馏 | 外挂检测+pose vs C14 | 延迟/成功率/规则 | 外挂不可接受则淘汰 |
| E14 | 立体深度 | RGB vs RGB+深度/点云 | OOD/延迟/显存 | 与 C14 对比 |

**统计**：≥100 episodes/条件配对；17% 翻转、5% 假阳、80% 功效→约 12pt；官方 10 次/任务只作方向。日志：JSONL（时间、端口、任务、T_a、延迟、缓存命中、pivot 限幅、seam jerk、进度、完成、终止原因、视频）。

---

## 5. 伪代码

### 5.1 6D 几何教师（离线）

```python
# 只对刚性/高置信任务启用；不进入推理图
for task in RIGID_TASKS:
    for ep in load_episodes(task):
        for frame in ep:
            mask = open_vocab_seg(frame.rgb, task.target)
            depth = stereo_depth(frame.left, frame.right, calib)
            mesh = sam3d_reconstruct(frame, mask)  # 或已知 CAD
            pose = foundation_pose(mask, depth, mesh)
            if reproj_error(pose, mask, depth) < EPS and mask_iou > TAU:
                dataset.add(frame, mask, depth, pose, ep.ee_pose)

# 学生：单一 VLA + 对象 token/SE(3) 辅助头
loss = action_loss(pred_action, gt_action)
loss += LAMBDA_POSE * pose_loss(pred_pose_token, gt_pose)
loss += LAMBDA_SE3  * se3_loss(pred_se3, gt_ee_to_object)
loss += LAMBDA_DEPTH * depth_loss(pred_depth_token, gt_depth)
# 推理：只输入 RGB + state；不调用任何教师
```

### 5.2 意图蒸馏（离线教师 + 策略内头）

```python
# 教师：离线 MLLM；只标关键帧/边界
for ep in demos:
    for seg in segment_by_gripper_and_vlm(ep):
        subtask = teacher.subtask(seg.frames, ep.instruction)
        completion = teacher.completion(seg)
        failure = teacher.failure(seg)
        constraint = teacher.constraints(ep.instruction)
        labels.add(subtask, completion, failure, constraint)

# 学生：VLA 特征 -> intent token -> 多头
intent = IntentHead(vla_features)
loss = action_loss + L_SUB * ce(intent.subtask, subtask)
loss += L_COMP * bce(intent.completion, completion)
loss += L_FAIL * ce(intent.failure, failure)
loss += L_CON * constraint_loss(intent.constraint, constraint)

# 推理：每 chunk 一次；完成需本体触发，防 VLM 幻觉
if intent.completion > TAU and proprio_stable(obs):
    advance_subtask()
if intent.failure != NONE or stuck(obs):
    replan()
```

### 5.3 人类干扰状态机

```python
def interference_step(obs, state):
    hand = detect_hand(obs.rgb)
    obj_jump = object_pose_jump(obs, state.last_object_pose)
    if not hand and not obj_jump:
        return RESUME if state.paused else NONE

    kind = classify_interference(obs, hand, obj_jump)
    if kind == MOVE:
        state.pause()
        state.goal = relocalize_object(obs)   # C14 对象 token/tracker
        return REPLAN
    if kind == TAKE:
        state.pause()
        return REPLAN_REMAINING
    if kind == BLOCK:
        state.yield_way()
        return WAIT
    if kind == ASSIST:
        state.wait_and_verify()
        return SKIP_IF_DONE
    if kind == PUSH:
        state.compliance_recover()
        return RECOVER
```

### 5.4 单模型服务（每端口状态）

```python
T_A = 16          # 以官方 metadata 为准
K_PLAN = 2
SEAM_M = 2

class Policy:
    metadata = {
        "control_space": "joint",   # 或 "ee"
        "obs_delta_indices": {
            "language": [0],
            "cam_left_high": [-10, -5, -2, 0],
            "cam_left_wrist": [-10, -5, -2, 0],
            "cam_right_wrist": [-10, -5, -2, 0],
            "left_arm": [-4, -2, 0], "right_arm": [-4, -2, 0],
            "left_ee_pose": [-4, -2, 0], "right_ee_pose": [-4, -2, 0],
            "left_gripper": [-4, -2, 0], "right_gripper": [-4, -2, 0],
            "lower_body": [-4, -2, 0],
        },
        "image_resize": {...},
        "action_chunk_size": T_A,
        "token": TOKEN,
    }

    def reset(self):
        self.port_state.clear()

    def get_action(self, obs):
        port = identify_port(obs)
        task = infer_task(obs.language)
        prior, lo, hi = PIVOT_PRIOR[task]
        st = self.port_state[port]

        gate = light_gate(obs, st)   # C15 head/C3 rules/C16 hand; 毫秒级
        if not st.plan or gate.replan:
            raw = self.model.predict(build_history_obs(obs, self.metadata))
            st.plan = make_K_chunks(raw, K_PLAN)
            st.plan_idx = 0

        chunk = st.plan[st.plan_idx % len(st.plan)]
        st.plan_idx += 1
        chunk = [safe_pivot(a, task, prior, lo, hi) for a in chunk]
        if st.last_chunk is not None:
            chunk = seam_blend(st.last_chunk[-1], chunk, m=SEAM_M)
        for a in chunk:
            a["meta"] = {"token": TOKEN}
        st.last_chunk = chunk
        return chunk[:T_A]
```

### 5.5 pivot 先验

```python
# 每任务：
# prior = median(trimmed pivot, 0.5%)
# lo, hi = quantile(pivot, [0.005, 0.995])
# 模式 A：clip(model, lo, hi)
# 模式 B：prior + clip(residual, r_lo, r_hi)，再 clip 到 [lo, hi]
# 校验：height ∈ [0.60, 0.74]；pivot_4 多数≈0.15；
# FoldTowel/OrganizeTools/StorePaddle 保留真实变化范围。
```

---

## 6. MVP 路线与资源预算

| 阶段 | 时间 | 交付物 | 退出标准 |
| --- | --- | --- | --- |
| MVP-0 | 1 周 | 协议/CI/pivot 安全/mock/日志 | 0 协议错误、0 越界 |
| MVP-1 | 2–3 周 | 单任务通道：C1 子任务+5 改述；C15 最小完成头；C16 规则状态机 | 100ep A/B 可判 |
| MVP-2 | 4–6 周 | UnifoLM-WLA/FLUX pilot；C14 刚性任务几何蒸馏；C15 全量；32 任务初版 | 合法提交、延迟达标 |
| MVP-3 | 6–8 周 | C16 真实干扰数据；C2 缓存/批处理；C4 相机增强 | E8–E14 门槛 |
| MVP-4 | 冲刺 | C17/C18/C19 有增益才加 | 单模型/低延迟/可回退 |

**算力粗估**：

- C14 离线标注/微调：8×H100 2–3 周（可与 C15 共享）。
- C15 教师标注/微调：8×H100 1–2 周。
- C16 数据/小模型：1–2×H20 1–2 周。
- 推理：UnifoLM-WLA 6B 12.5GB，24GB 可微调；FLUX 7B BF16 约 32GB，需 FP8/多卡；现场 8 端口需压测。
- 若预算有限：先 UnifoLM-WLA LoRA（Apache-2.0、24GB 微调）做 C15/C16，FLUX 只做对照。

---

## 7. 风险台账

| 风险 | 概率/影响 | 缓解 |
| --- | --- | --- |
| 单模型规则禁止外挂 | 中/高 | 主路线蒸馏；外挂书面确认；保留单模型回退 |
| 官方榜/评分信息缺失 | 高/中 | 邮件确认；以预览/TabTabTab 为方向，不作最终承诺 |
| 6D pose 伪标签噪声 | 高/中 | 高置信筛选；刚性任务先做；透明/变形只做辅助 |
| 无内参/测试相机变化 | 高/中 | 离线标定；相机预检；C4 增强；不依赖绝对 pose |
| 意图标签噪声/本体不一致 | 中/高 | 人工审 10%；与评分步对齐；完成头+本体触发 |
| 完成头假阳性 | 中/高 | 双阈值/本体触发/回退规则；A/B 监控提前终止率 |
| 人类干扰数据少/评测未知 | 高/中 | 规则兜底；单任务通道采集；公开数据预训练；安全限速 |
| FLUX 许可证/权重访问 | 中/中 | 先核 license；备选 UnifoLM-WLA Apache-2.0 |
| 6B/7B 现场延迟/显存 | 中/高 | pilot；FP8/LoRA；K=2 缓存；必要时换小模型 |
| 颜色增强破坏语义 | 中/高 | 同步改指令/目标；颜色任务白名单；A/B |
| 论文外推 | 高/中 | 只作先验；UniBot 100ep 复现；证据分级 |

**待确认清单（邮件 `challenge_support@unitree.com`）**：

1. 单模型定义：任务无关的共享 orchestrator/6D pose/意图头是否算多模型？
2. N 端口数、单任务不计分通道配额、步骤分定义、截止日期。
3. 人为干扰的具体形式（推/拍/挡/移物/协助）与评分。
4. 是否允许使用开源预训练权重/FLUX/UnifoLM；许可证要求。
5. 测试相机内参/安装是否固定；是否提供标定。
6. 官方榜 8 条预览何时转真实；是否公布逐任务/视频。

---

## 8. 来源清单（检索/复核 2026-12-19）

**官方/规则/第三方**

- UniBot 官网：https://unibot.unitree.com/
- Leaderboard：https://unibot.unitree.com/leaderboard
- Runs：https://unibot.unitree.com/runs
- 预览 JSON：https://unibot.unitree.com/leaderboard_data.json （`generated_from: gen_leaderboard.py`；2026-10-08；合成预览）
- 规则英文：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh
- 规则中文：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh
- 任务文档：https://scnhkkqlu12w.feishu.cn/wiki/XoHWwZq3Hi4yVlkX22ucWrmunOg
- TabTabTab：https://tabtabtab.ai/blog/unibot-challenge （2026-12-18；第三方自报；上轮抓取 `/tmp/unibot/tab.md`）
- 中文媒体（二级）：https://post.smzdm.com/p/aomr7e9n/ （2026-07-13；32 任务/5 泛化/人为干扰描述）

**数据/代码/模型**

- HF collection：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
- 示例仓库：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup
- 提交仓库：https://github.com/unitreerobotics/unibot_submission （最新提交 2026-08-21，README version 2）
- 示例策略：https://github.com/unitreerobotics/unibot_submission/blob/main/example_policy.py
- UnifoLM-WLA：https://github.com/unitreerobotics/unifolm-wla （仓库 pushed 2026-09-29；Apache-2.0）
- UnifoLM-WLA-1.0-Base：https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base
- FLUX 3 Action：https://github.com/black-forest-labs/flux-action （pushed 2026-12-17）；https://bfl.ai/models/flux-3-action ；权重 https://huggingface.co/collections/black-forest-labs/flux-3-action （代码 Apache-2.0；权重 `license: other`，需申请/核商用条款）
- WALL-OSS：https://arxiv.org/abs/2605.30877
- MolmoAct2：https://arxiv.org/abs/2605.02881
- DreamZero：https://dreamzero0.github.io/

**6D pose / 几何 / 位姿-VLA**

- OMNI-PoseX：https://arxiv.org/abs/2604.02759
- G6D：https://arxiv.org/abs/2609.23566
- Flow6D：https://arxiv.org/abs/2606.23293
- AlignPose：https://arxiv.org/abs/2512.20538
- SCCV-6D：https://arxiv.org/abs/2611.25819
- Pose-VLA：https://arxiv.org/abs/2602.19710
- OASIS：https://arxiv.org/abs/2605.25829
- SAM3D-VLA：https://arxiv.org/abs/2607.25912
- ObjDream：https://arxiv.org/abs/2610.20223
- Pose6DAug：https://arxiv.org/abs/2606.20118
- Metric-VLA：https://arxiv.org/abs/2611.37830
- 3DVLA：https://arxiv.org/abs/2605.29416

**意图 / MLLM / 完成 / 人机**

- Indi (Act with Intent)：https://arxiv.org/abs/2608.23478
- RoboOmni：https://arxiv.org/abs/2510.23763
- IntenBot：https://arxiv.org/abs/2605.04585
- HARP-Bench：https://arxiv.org/abs/2611.11123
- SocialVLA：https://arxiv.org/abs/2610.02360
- ROVE：https://arxiv.org/abs/2606.17011
- EgoRecovery：https://arxiv.org/abs/2607.19745
- UniIntervene：https://arxiv.org/abs/2606.12372
- MPVI：https://arxiv.org/abs/2606.00985
- SeqVLA：https://arxiv.org/abs/2509.14138
- StreamVLA：https://arxiv.org/abs/2602.01100
- RePlan-VLA：https://arxiv.org/abs/2611.23843
- Waymark：https://arxiv.org/abs/2609.36352

**域随机化/视角/动作分块（v4 继承）**

- The Moving Eye：https://arxiv.org/abs/2607.02322
- MobileVISTA：https://arxiv.org/abs/2610.07511
- VersaCamVLA：https://arxiv.org/abs/2610.12451
- AnyCamVLA：https://arxiv.org/abs/2603.05868
- GenSplat：https://arxiv.org/abs/2603.29192
- MOVE：https://arxiv.org/abs/2512.04813
- INVAR：https://arxiv.org/abs/2612.23888
- RoboRAS：https://arxiv.org/abs/2612.12589
- Revisiting Open-Loop Execution：https://arxiv.org/abs/2608.15938
- DASH：https://arxiv.org/abs/2611.11854
- DirectAct：https://arxiv.org/abs/2612.29037
- Spec-WAM：https://arxiv.org/abs/2612.29141
- CoLa-WAM：https://arxiv.org/abs/2612.26488
- Action Chunk Scheduling：https://arxiv.org/abs/2608.00337
- UAD：https://arxiv.org/abs/2609.37772
- DREAM-Chunk：https://arxiv.org/abs/2606.18589
- REMAC (ICLR 2026)：https://proceedings.iclr.cc/paper_files/paper/2026/file/c35834443b7881e782e52b3519fe27c7-Paper-Conference.pdf

---

## 9. 本轮一句话押注

**在 FLUX 3 Action / UnifoLM-WLA 单一策略上，押注“训练期 6D 位姿/立体几何教师 + MLLM 意图教师”双蒸馏：把对象中心几何 token、子任务/完成意图头和人类干扰恢复都内化进一个模型，推理零外挂；其中 C15 完成头与 C16 人为干扰状态机优先于 C14 纯位姿精度。**
<!-- ARTIFACT:END -->