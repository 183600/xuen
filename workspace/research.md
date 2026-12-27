<!-- IDEA:START -->
# 灵感驱动研究 · 第 1 轮：物理AI UniBot 世界挑战赛

> 检索日期：2026-12-27（所有网络来源均在该日核验/抓取）
> 本轮灵感词：**迭代验证、传感器融合、原型验证**
> 轮次切换说明：工作区原内容为前序 32 轮的「GFA-FedDHAS 2.4」（热管理/奖励设计/实时因果意图控制，原定义 825-882 行），与 UniBot 无关。本轮按要求整体覆盖想法区与产物区，切换到 **UniBot-V1 世界挑战赛**；只保留“迭代验证”的方法论，不复用 GFA 的结论。

## 0. 最值得押注的一句话

> **最值得押注：I1「接触门控的双臂阶段状态机」**——把官方接口里已有的夹爪实测开口、双臂关节/末端位姿，与立体/腕部视觉融成显式的接触与抓-抬-放阶段信号，用来门控任意 VLA 基座的动作块；它省钱、可消融、直接命中失分最集中的接触阶段，并同时服务成功率与步骤分。

## 1. 事实基线（2026-12-27 核验）

### 1.1 赛事、规则与评测方式

- 统一平台为 Unitree G1 人形机器人；官网任务页写明 32 项真实桌面操作任务（抓取、放置、双手协调），**32,000 个演示样本、169 小时**；评分维度为 **平均成功率 + 平均步骤分**；五类泛化场景 = **位置变化、干扰物存在、桌面背景差异、未见物品、人为干扰**。[S1][S3][S15]
- 官网任务页目前没有逐任务明细（动态区未渲染）；HF 集合逐 repo 给出完整 32 项任务：HangCup、ArrangePlates、ArrangeTestTubes、ZipUp、ColorArrangement、Unlock、DisconnectEthernet、ConveyorSorting、FruitCollection、FoldTowel、OrganizeBookshelf、FruitSorting、SpellRobot、OrganizePencilCase、OrganizeStationery、StackBowls、StoreCups、OrganizeTools、PackDoll、PackBag、PackPhone、StoreEarphones、StorePaddle、PaperCupStacking、PickOutBatteries、ToolboxStorage、PlugCharger、SyringeWaterTransfer、PlugInEthernet、PlacePhotoFrame、RemovePinnedNote、PourOutMedicine。[S3][S6]
- 第三方 Kinetic Blocks 索引写 33,276 episodes，官网写 32,000；两者口径略有差异，以官方手册/平台为准，不影响本轮方法设计。[S3][S16]
- 平台 `profile.html` 提供两种评测模式：①**计分多任务**（全部 32 任务、计排行榜）；②**不计分单任务调试**（只测 1 个任务、仅供摸能力）；均需预约时段。[S4]
- 官网要求通过邮件 `challenge_support@unitree.com` 申请注册；提交 token 由组委会发放，握手时校验一次、每一步动作再校验。[S3][S5]
- 榜单与单任务运行记录见 [S1][S2]；详情页的视频目前是占位（“测试视频占位，后续可替换为真实视频文件”），所以暂时无法从官网公开视频挖掘失败案例。[S17]

### 1.2 榜单与单任务运行（摘录）

| 排名 | 模型/用户 | 平均成功率 | 步骤分 |
|---|---|---|---|
| 1 | MolmoAct / DexHacker | 29.7% | 39.0 |
| 2 | WALLOSS / Generalist Robotics | 28.5% | 38.9 |
| 3 | DreamZero / World Model Lab | 27.9% | 37.9 |
| 4 | spirit / VLAGO | 25.9% | 34.4 |
| 5 | DM / Embodied AI Institute | 23.5% | 31.7 |
| 6 | PI / RoboReasoner | 22.8% | 30.6 |
| 7 | GigaBrain / xembody | 22.6% | 29.5 |
| 8 | gr00t / Humanoid Dynamics | 20.5% | 28.1 |

[S1]

| 模型/用户 | 任务 | 成功率 | 步骤分 |
|---|---|---|---|
| GigaBrain / xembody | Stack Cups | 32.4% | 42.3 |
| DreamZero / World Model Lab | Clear Plates | 23.5% | 32.0 |
| MolmoAct / DexHacker | Arrange Test Tubes | 28.9% | 38.0 |
| MolmoAct / DexHacker | Toolbox Storage | 30.7% | 40.3 |
| GigaBrain / xembody | Remove Pinned Note | 18.9% | 24.6 |
| GigaBrain / xembody | Spell robot | 17.0% | 22.2 |
| spirit / VLAGO | Pack Phone | 22.3% | 29.6 |
| DM / Embodied AI Institute | Plug Charger | 18.5% | 25.0 |

[S2]

**从数字能读出的三件事：**

1. **成功率上限仍低（29.7%）**，但步骤分（39.0）系统性高于成功率，前八名的步骤分/成功率约 1.31–1.42；说明“部分完成/阶段推进”确实被单独计量，任务中段失败并非零分。官方步骤分公式未公开，不能据此反推精确 rubric。
2. 前八名全部是通用/大规模具身模型或基于其改造的方案（MolmoAct、WALLOSS、DreamZero、VLAGO、Gr00t 等）；公开材料只显示名字，**不披露它们是否用了接触门控、几何融合、步骤分优化或时延稳定设计**。因此“换一个更大的基座”不构成可防守的创新点，收益必须靠消融和官方调试槽验证。
3. 单任务成绩（如 Stack Cups 32.4%、Toolbox Storage 30.7%）与总榜差距不大，任务难度与接触密集度差异明显；**接触密集、需要双手配合的任务（Arrange Test Tubes、Toolbox Storage、Plug Charger 等）是首选验证场景**。

### 1.3 数据集与评测接口（关键约束）

- **数据集**：[S6][S7] HF 集合 `unitreerobotics/unibot-v1-challenge-dataset` 共 32 个 repo，LeRobot v3.0；ColorArrangement 单 repo 有 1533 episodes / 625,771 frames / 30 fps；4 路 640×480 视频为 AV1（yuv420p）；视角为 `head_stereo_left`、`head_stereo_right`、`wrist_left`、`wrist_right`。[S6][S7]
- **标定信息**：ColorArrangement 的 `meta/info.json` 含 `camera_params`：head_stereo 为已校正（`rectified: true`）的立体对，|T_x|≈56.48 mm，含左右 K、R/T；两腕相机含 color 内参与畸变；**未直接给出腕相机→EE 的外参**（需离线标定/估计）。标定信息是否在 32 个 repo 中完全一致，需抽样核验。[S7]
- **评测端观测目录**（官方提交模板）只有 12 个 key：`observation.images.cam_left_high`、`cam_right_high`、`cam_left_wrist`、`cam_right_wrist`；`left_arm`(7)、`right_arm`(7)、`left_ee_pose_gripper_base`(6)、`right_ee_pose_gripper_base`(6)、`left_gripper`(1)、`right_gripper`(1)、`lower_body`(15)；`observation.language`(str)。[S5]
- **评测端动作**：`metadata.control_space` 只能固定为 `"joint"` 或 `"ee"`（互斥）；两种模式都必须返回 `action.left_gripper`、`action.right_gripper`、`action.pivot`(7)、`meta.token`；joint 另返回 `action.left_arm`、`action.right_arm`(7)，ee 另返回 `action.left_ee_pose_gripper_base`、`action.right_ee_pose_gripper_base`(6)。`action_chunk_size=T_a≥1`，所有动作数组前置时间维 `(T_a, …)`，`numpy.float32`。[S5]
- **观测时序叠帧**：`obs_delta_indices` 同时决定“发送哪些观测”（只传声明的 key）和每个 key 的过去帧偏移列表：≤0 的 int、严格递增；0=当前；缺历史时用第一帧补齐；`observation.language` 必须恰为 `[0]`；`image_resize` 可指定每个图像 key 的 `[高, 宽]`，仅能对出现在 `obs_delta_indices` 的图像 key 设置。[S5]
- **调用与可信度**：评测端逐步调用 `get_action`，记录每次响应时延与内容；可能结合每步时延、时延波动与返回动作的统计规律判断成绩可信度；建议保持每步推理时延稳定、动作格式规范、避免离群/不规律行为。[S5]
- **服务与端口**：`PolicyService`/`RemotePolicy` 以 WebSocket + msgpack 通信，图像另做 JPEG 压缩（本地 clone 的 `policy/web_policy.py` 默认 `quality=95`、`subsampling=0`）；评测覆盖 **N 台机器人**（随机顺序），必须暴露从 `8765` 开始的**连续 N 个端口**，端口数必须等于 N，各端口状态相互隔离；N 由组委会另行通知。[S5]
- **训练/评测 schema 不一致（重要）**：
  - 数据集相机 key（`head_stereo_left/right`、`wrist_left/right`）与评测端 key（`cam_left_high/right_high`、`cam_left_wrist/right_wrist`）不同；自然映射是 head↔high、wrist↔wrist，但**必须首次调试确认**。[S5][S7]
  - 评测端观测是数据集特征的真子集：数据集还含 `left_leg/right_leg`(6+6)、`state_d435`、`state_torso`、`waist_state_joint`、`ee_pose_gripper_torso`、`recomputed_ee_valid` 等；**模型只能依赖评测可见 key**，否则训练/推理 skew。[S5][S7]
  - 数据集动作也多于评测动作：`action.left/right_gripper`、`action.pivot`(7)、`action.lower_body`(15)、`action.left/right_leg`(6)、`action.gripper_controls`(4)、双空间臂动作等；评测只消费 joint 或 ee 之一 + 夹爪 + pivot。动作语义/单位需要 schema 校验，不能直接照搬全部字段。[S5][S7]
- **ColorArrangement 数值统计（仅该任务）**：[S8]
  - 夹爪实测 `left_gripper` 范围约 -0.03–4.79、`right_gripper` -0.05–4.78；动作 `action.left_gripper` 0–4.5；实测与控制目标并非同一个量，存在偏置/噪声，且“0 与 4.5 哪端是闭合”需由数据核验（本文件不假设方向）。
  - `action.pivot`：dim4≈0.15 恒定，dim6（height）0.692–0.740、均值 0.7378，dim0–3/5≈0；因此**示例里的全零 pivot（height=0）不是安全默认**，要用数据统计得到的安全先验并核验 pivot 的实际语义。
- **未获取的官方规则**：飞书参赛手册链接本轮只返回 JS 壳/空内容，未获得官方**步骤分公式、控制频率、调用调度细节、完整任务语言模板**；这些在产物区列为假设/阻断项。[S3][S5]

### 1.4 社区线索与公开模型

- **社区 found34**：[S9] `github.com/palontologist/unibot-muscle-memory` 报告 “muscle-memory-17t”：loop-transformer 多任务 BC，覆盖 17/32 任务，用本体感知+语言，含接触验证抓取；HF 有模型 `palontologist/found34-muscle-memory` 和现场 flight 数据集 `found34-unibot-live-flights`（~31 episodes、~3.5k 步、128×128 前视、每步 phase/sign 含 `PRE_CONTACT`/`CONTACT_VERIFIED`/`PLACE_AND_RELEASE`、夹爪**指令+实测开口**、16 维 joint 目标动作块、MCAP；2026-12-22 在 T06 ColorArrangement 的现场评测，出现 30/30/40 的子目标拆分）。这是**社区材料，不是官方规则**；它验证了“夹爪指令-实测差 + 阶段标签”这条路在 UniBot 现场是可观测、可用的。
- **公开基座**：
  - MolmoAct（7B VLA）；MolmoAct2 系列（MolmoAct2 / MolmoAct2-Think / MolmoAct2-Pretrain；Molmo2-ER 骨干 + flow-matching action expert；Apache 2.0；Think 变体用 depth token 推理）。[S10]
  - DreamZero：14B 自回归视频扩散 World Action Model，实时 7 Hz，2× 泛化，跨本体视频演示 +42%，30 分钟新本体少样本适配。[S11]
  - Wall-OSS-0.5：4B VLA，20+ 本体，每 epoch >1M 轨迹，梯度桥接联合训练（离散动作预测 + 多模态预测 + 连续 flow matching）。[S12]
  - Unitree 自家：UnifoLM-VLA-0（单策略 12 类复杂真机任务）；UnifoLM-WLA-1.0（6B，约 2500 小时真机数据，64 任务，两指/五指，含 LoRA 微调）。[S13]
  - π0.5、GR00T N1（详情页还出现 GR00T N1.5）。[S14][S17]
- 这些基座的共同现实：参数 4B–14B，推理成本/时延与稳定性是原型落地必须验证的硬约束；DreamZero 的 7 Hz 与 14B 规模，尤其需要 **T_a、单步时延、chunk 队列语义** 的实测，不能直接假设能稳定接入。

## 2. 从事实推出的机会与约束

1. **接触阶段是最大失分区**：抓取/抬升/放置/插入依赖毫米级接触与力反馈，但官方接口没有力觉；唯一可用的物理接触代理是**夹爪指令 vs 实测开口**与**双臂/末端运动学**。把这两者显式化，成本极低。
2. **几何泛化优先于外观拟合**：五类泛化轴中的位置、背景、干扰物、未见物品，本质要求“看清 3D 桌面与物体关系”；官方数据恰好给了已校正的双目对 + 腕部近景 + 相机标定，不用是浪费。
3. **步骤分要求“部分完成”**：成功率只有 29.7% 而步骤分 39.0；任何能在中段保持进度、不把已完成阶段清零的策略都可能同时抬升两项指标。但步骤分定义未公开，不能做针对性 reward hacking；应做**自监督阶段进度估计**，用于检查点选择与保守恢复。
4. **交互时延本身计可信度**：评测记录每步时延及波动。动态计算/贪心早停/不稳定的 GPU 并发都会拉低可信度；固定形状、固定 chunk、预热的确定性推理图是必须的工程约束。
5. **迭代验证带宽有限**：全 32 任务计分运行成本高；但平台提供**不计分单任务调试**时段。需要本地冻结的代理基准 + 单任务调试确认的闭环，而不是每次改完直接冲全量榜单。
6. **schema 与观测/动作空间错位是第一批原型必须消除的风险**：相机 key 名、观测子集、pivot 语义、control_space 固定、chunk 队列调度、N 端口数量，任何一项搞错都会让离线好成绩在评测端归零。

## 3. 灵感词 → 创新点映射

| 灵感词 | 对应创新点 |
|---|---|
| 迭代验证 | I3（阶段/进度验证器）、I5（本地泛化阶梯+官方调试闭环）、I6（阶段平衡数据课程） |
| 传感器融合 | I1（夹爪开口+运动学+视觉）、I2（双目立体+腕部几何）、I7（时序场景变化+本体残差） |
| 原型验证 | I4（双速率叠帧+确定性时延+动作块）、I6（schema 对齐与双空间训练）、I1（先在单任务调试槽做消融） |

## 4. 创新点清单（7 点）

> 每点均按“动机 / 与现有方案差异 / 技术可行性 / 所需资源 / 落地步骤 / 风险”给出。所有定量门槛都是待检验假设，不是已得结果。

### I1 · 接触门控的双臂阶段状态机（夹爪指令-实测开口 × 运动学 × 视觉）【传感器融合 + 原型验证】

- **动机**：榜单成功率仅 29.7%，失败高度集中在抓空、滑脱、抬升过早、放置未到位；官方观测同时包含夹爪**实测开口**、臂关节、末端位姿，动作里包含夹爪指令；社区 found34 现场 flight 用“指令+实测开口+phase”记录到 contact-verified 阶段。[S1][S5][S9]
- **与现有方案的差异**：通用 VLA 通常把夹爪开合当做普通状态通道，动作块端到端输出；本点把 `夹爪指令 vs 实测开口` 的残差/停滞、抬升运动学与腕部视觉一起送入一个显式的阶段状态机（PRE_CONTACT → CLOSE → CONTACT_SUSPECTED → GRASP_VERIFIED → TRANSFER → PLACE → RELEASE），并用它门控/修正任意基座的动作块（提前抬升要验证、转移中防松手、失败要重夹）。不依赖额外触觉传感器，不需要私有硬件；found34 是社区证据而非官方规则。
- **技术可行性**：输入全部来自评测目录；离线可先用规则+轻量 TCN/GRU 拟合阶段；规则状态机可解释、可回退。核心信号（指令-实测残差、开口停滞、抬升时开口保持）不靠大模型。需注意实测夹爪可能超出指令范围（ColorArrangement 实测最大≈4.79 vs 指令最大 4.5），阈值要留噪声裕量/按机器人标定。[S5][S8]
- **所需资源**：数据=官方 32 任务演示（先选 2–4 个接触密集任务）；算力=离线特征/小模型（CPU 或共享 GPU 的毫秒级）；接口=`left/right_gripper`、`left/right_arm`、`left/right_ee_pose_gripper_base`、`language`、双腕图像与夹爪动作 key。
- **落地步骤**：① 在 ColorArrangement 等任务上导出指令/实测开口序列，确定方向、单位、阈值与闭合基线；② 用启发式弱标签训练/校准阶段分类器；③ 包一层动作 wrapper：未验证抬升→限幅/保持夹紧，验证后放行，失败→重夹/回退；④ 用官方 `run_server.py`+`run_client.py` 做 schema/动作合法性验证；⑤ 先在不计分单任务调试槽对比“基座 vs 基座+I1”；⑥ 只在接触密集子集稳定后才进计分多任务。[S4][S5]
- **风险**：夹爪实测有噪声/标定漂移，误判接触会阻碍正常动作；步骤分规则不公开，不能保证 wrapper 符合隐藏评分；块内若无法获取逐步观测，状态机只能在块边界生效（见 I4）。缓解：滞回阈值、置信度门控、仅在高置信时覆盖基座、任何异常时回退基座并允许张开，永远不做不可逆的大幅突跳。

### I2 · 双目立体 + 腕部近景的物体中心 3D 融合适配器【传感器融合】

- **动机**：五类泛化轴直接针对位置/背景/干扰物/未见物体；数据集给的是**已校正 head stereo**（rectified=true，基线约 56.48 mm，左右内参）与腕部 RGB，不用几何信息只能靠外观记忆。[S3][S7]
- **与现有方案的差异**：常规 RGB-VLA 或纯单目深度容易受背景/位置变化影响；本点利用官方标定直接计算度量深度，把 head 深度与两腕近景、EE 位姿投到统一坐标，形成物体中心/夹爪附近的 3D token（或用于阶段验证器），属于**校准感知的几何 adapter**，而不是通用 depth prompting。可复用 MolmoAct2-Think 的 depth-token 思路，但我们是针对 UniBot 标定与评测可见输入。[S10]
- **技术可行性**：head 标定已在 info.json 中，可直接计算视差/深度；腕部只有 color 内参，**腕相机→EE 外参未给出**，需离线标定/估计后冻结；立体对透明/反光物体（试管、杯子、注射器）会失败，需置信度门控与 RGB 回退；可在低频率（如 5–10 Hz 或每个 chunk 边界）计算，缓存结果以控制时延。[S7][S8]
- **所需资源**：数据=官方多视角数据与 `camera_params`；算力=GPU/CPU 立体匹配或小型深度模型（可离线）；接口=4 路图像 key、`image_resize`、时序叠帧；无新增传感器。
- **落地步骤**：① 确认评测端 `cam_left_high/cam_right_high` 就是数据集的 head stereo 对；② 实现校正视差→深度→相机/基座坐标投影；③ 离线标定腕→EE 外参并冻结；④ 加 ROI/物体中心 token 或作为 I3 的几何输入；⑤ 用位置/背景/干扰物代理切片做消融；⑥ 只有收益超过时延成本才保留。[S5][S7]
- **风险**：标定在评测环境不一致；JPEG/resize 改变视差精度；透明反光失败；额外时延拉高 p99。缓解：用高置信视差+回退 RGB、低频率运行、缓存、先离线验证再上真机。

### I3 · 面向步骤分的自监督阶段/进度验证器与检查点选择【迭代验证】

- **动机**：步骤分均值 39.0 高于成功率 29.7，说明中段进度被计量；官方公式未知，公开视频是占位；found34 社区记录出现 30/30/40 子目标拆分（非官方），表明阶段拆分在真实任务中可观察。[S1][S9][S17]
- **与现有方案的差异**：不直接把隐藏步骤分当 reward（无法验证、易 reward hacking）；而是从夹爪残差、末端抬升、运动方向、腕部视觉变化生成**自监督阶段/进度弱标签**，训练一个小型进度估计器，用于①离线挑选 checkpoint（避免只看最终成功率的噪声）、②推理时触发恢复/保持、③挑出最有信息量的失败片段做迭代。与 found34 的人工 phase 标签不同，本点是可自动扩展、只用评测可见信号的弱监督。
- **技术可行性**：阶段标签可用运动学阈值从官方数据自动生成，再人工抽检少量视频校准；模型小（GRU/TCN/MLP，毫秒级）；不要求额外传感器；但**与官方步骤分对齐度未知**，所以只作代理指标，不作最终优化目标。
- **所需资源**：数据=官方轨迹 + 可选社区 flight 阶段标签（需看许可证）；算力=轻量时序模型；接口=评测可见观测、`reset()` 清理每 episode 状态；官方调试槽做外部效度。
- **落地步骤**：① 定义 5–7 个可观测阶段与弱标签；② 训练阶段/进度模型，在留出 episode 测阶段一致性与接触检测延迟；③ 离线对比 checkpoint 的选择效果；④ 推理时仅在高置信/不确定时触发 wrapper 的恢复规则；⑤ 与 I1 一同在单任务调试槽验证，若不能提升则不进入计分运行。
- **风险**：与隐藏步骤分定义错位；弱标签噪声导致“看起来进步、官方分数不涨”；误触发恢复伤害正常执行。缓解：只做检查点选择与高置信恢复；不做直接 proxy 最大化；保留均匀训练目标；官方调试槽冻结对比；持续记录失败类型。

### I4 · 双速率叠帧 + 确定性时延/抖动抑制 + 动作块协议【原型验证】

- **动机**：评测记录每步 `get_action` 时延与波动，并可能把时延稳定性与其他统计一起展示；官方 metadata 支持逐 key 的非连续时序叠帧、图像 resize 和动作块长度，但模板只给出示例；4 路 640×480 图像与 JPEG 通路会带来带宽/解码成本。[S5]
- **与现有方案的差异**：常见做法对所有观测用同一叠帧长度、使用自适应 batch/动态早停；本点按信息时效分工——**头相机低速率（如 [-10,-5,0]）、腕相机/夹爪/末端高速率（如 [-2,-1,0]、[-8,-4,-2,-1,0]）**——并用固定计算图、预热、固定 dtype/shape、动作块平滑处理来最小化 p99/p50，同时减少不必要的 key 传输和 resize 以降低负载。它优化的是“成绩可信度与实时性”，不是单纯换模型。
- **技术可行性**：`obs_delta_indices` 支持任意 ≤0 严格递增偏移；`image_resize` 把 resize 放在评测端；`action_chunk_size` 可在 metadata 声明；本地 `run_client.py` 可量测时延分布。注意：动作块 `T_a` 会决定曝光给新 `get_action` 的频率（README 写“索引 0 先执行，随后依次执行，直至评测端再次调用”），块内可能拿不到新观测；**接触门控的实时性依赖 T_a 与评测调度**，需用 1/2/4/8 做消融并等待官方手册确认。[S5]
- **所需资源**：数据=无额外数据；算力=单卡/多端口部署资源；接口=WebSocket/msgpack/JPEG 与 `metadata` 全部字段；需测量 p50/p95/p99、每步 payload、动作平滑度。
- **落地步骤**：① 用官方模板搭最小服务，量测空载与模型推理时延；② 设计 2–3 套叠帧/resize/T_a 配置；③ 固定形状并预热，禁止动态重编译/早停；④ 测 chunk 边界动作抖动与队列语义；⑤ 测试 N 端口（至少 2–3 个本地客户端并发）的状态隔离与并发时延；⑥ 按“p99/p50、时延是否落在 chunk/控制周期预算内、动作 outlier 比例”选配置。
- **风险**：大基座（如 14B DreamZero）可能无法在控制周期内完成，实时性/时延波动会伤害可信度；JPEG quality=95 且多帧可能使传输大于预期；长 chunk 会降低闭环频率；N 个端口共享 GPU 会互相抖动。缓解：优先 4B–7B/可量化/LoRA 方案；减少叠帧与 resize；先测量再选 T_a；共享后端时做严格并发隔离/确定性调度；失败则切小模型或异步队列并验证不增抖动。

### I5 · 五轴泛化本地阶梯 + 官方「单任务调试」迭代验证闭环【迭代验证】

- **动机**：五类官方泛化轴隐藏且没有公开逐轴得分；全量 32 任务计分运行昂贵；但平台明确有不计分单任务调试时段，且数据按 episode 组织；如果不建立冻结本地基准，调参会变成“对着模型猜测”。[S3][S4][S6]
- **与现有方案的差异**：不是只报一个总体平均分，而是建立**分任务/分阶段的误差分类账本**与可复现代理切片——episode 级留出、位置/背景/干扰物聚类切片、跨任务留出、以及合成人为遮挡压力测试（明确标注为代理，不等价官方五轴）；**只在本地门槛通过后用单任务调试槽做确认性检验**，每次调试冻结配置、记录假设与版本。
- **技术可行性**：数据有 `episode_index`、图像与状态，可做 episode 级划分和视觉聚类；无需官方隐藏标签；但代理切片无法复制官方未见物品/人工干扰/现场标定漂移，必须用官方调试与最终计分运行做外部效度。公开数据集本身很可能被参赛基座预训练过，本地分数有污染风险，不能当成无偏泛化。[S6]
- **所需资源**：数据=按任务/视角选择性下载的 HF 子集（全量体量大，避免一次性拉全）；算力=离线推理/训练验证；接口=平台账号、提交 token、预约时段；官方手册与规则需通过邮件/平台获取；日志/版本管理。
- **落地步骤**：① 申请账号/token，读取官方手册，确认 N、控制频率、调度与步骤分说明；② 建 episode 级划分与代理五轴；③ 建统一离线 harness（只处理非闭环项如 schema/时延/阶段检测；闭环结果需真机/调试槽）；④ 登记基线与每次改动的假设-指标-结论；⑤ 选 2 个接触密集任务做单任务调试对比；⑥ 通过后才申请 32 任务计分运行；⑦ 用 runs/榜单回填错误分类。
- **风险**：本地代理与官方五轴分布偏移；公开数据污染导致本地过拟合；单任务调试时段有限或排期不确定；小样本噪声。缓解：多个 seed、固定留出、预注册门槛、只在高置信假设上花调试槽、以官方结果为准、不针对未公开 rubric 调参。

### I6 · 阶段平衡数据课程 + 评测 schema 对齐 + 安全先验【迭代验证 + 原型验证】

- **动机**：32 任务 × 约千条 30fps 轨迹中，大量帧是移动/等待，真正决定成败的接触过渡帧占比小；官方数据同时提供 joint/ee 两套动作和丰富状态，但评测只接受 12 个观测 key 与固定 control_space；ColorArrangement 的 pivot 统计显示 height≈0.7 而示例全零动作可能给出 height=0。[S5][S7][S8]
- **与现有方案的差异**：不是把 parquet 所有字段直接喂给大模型，而是先建立 **dataset→eval schema 适配层**：只用评测可见 key，删除/降权评测端不存在的信息；训练目标映射到评测动作；对接触过渡帧做 phase-balanced 采样与课程；joint/ee 双空间可共享表示或做辅助头，但提交时只输出 metadata 声明的单一空间；pivot 使用按任务统计的安全先验而非全零。这是以数据为中心的“防 skew”训练配方。
- **技术可行性**：数据可直接解析动作/状态；ColorArrangement `action.pivot`、`left/right_gripper` 统计已验证（其它任务需抽样）；阶段可由 I1 弱标签生成；小模型/适配器（LoRA）可在有限算力内完成；训练/回放端需自己写转换与校验。
- **所需资源**：数据=官方多任务数据（可先挑选 4–8 个任务）；算力=微调/适配器训练（6B 级可用 LoRA/多卡，时间预算高时不建议从头训大模型）；接口=全套评测 key 与动作 shape；本地 `run_client`/`run_server` 验证器。
- **落地步骤**：① 解析 `tasks.parquet`（需安装 pyarrow）并核对 32 个任务名/语言模板；② 写 dataset→eval 转换器（相机重命名、观测子集、动作映射、pivot 安全先验、归一化统计）；③ 生成阶段弱标签并做 phase-balanced 采样；④ 先训/适配基座，做 uniform vs balanced 对照；⑤ 检查 pivot/夹爪动作范围、clip、outlier；⑥ 本地验证 schema 与动作合法性，再进单任务调试。
- **风险**：重加权导致长尾任务/非接触阶段退化；动作/语言模板映射错误；数据集与评测图像分辨率、标定差异；训练算力不足导致大模型无法收敛。缓解：保留 uniform 混合比例、按任务分层评测、用官方调试槽检查真实分布、先做规则/小模型 baseline。

### I7 · 测试时几何/本体残差校正与人为干扰安全退让【传感器融合】

- **动机**：官方五轴包括人为干扰和干扰物；动作块开环执行期间若出现人手/新物体或实际末端偏离目标，基座可能继续撞上去；终端位姿与关节状态、双目深度和腕部时序变化可提供低成本的“意外变化”信号。[S3][S5]
- **与现有方案的差异**：多数策略不对“第三方动态进入工作区”和“测量-指令残差增大”做显式处理；本点在 chunk 边界/低频率层次估计：①命令 EE 与实测 EE 的残差、关节跟踪误差；②头双目 3D 与腕部图像时序差分/新进入区域；③语言目标物体定位，避免把干扰物当目标；高置信时触发**保守 hold/微退/重新规划**，并保持动作变化平滑。它不替代基座，只是安全/稳健外层。
- **技术可行性**：所有信号来自评测观测；可离线做合成遮挡/人为干扰压力测试；真实人机干扰数据缺失是主要限制；立体深度可给工作区 3D ROI，也可只用 2D 光流/帧差先做原型。
- **所需资源**：数据=官方数据 + 合成干扰测试，理想情况有真机测试；算力=轻量检测/帧差（低频率）；接口=图像、EE/关节状态、动作块；如用立体需 I2。
- **落地步骤**：① 在正常数据上估计残差/帧差基线，定保守阈值；② 合成人手遮挡/新物体进入，测误报与延迟；③ 设计动作层保守规则（限速、hold、微退、重新对准，禁止大跳变）；④ 在真机/调试槽开环测试，记录误触发；⑤ 只有误报足够低才启用。
- **风险**：误报会打断正常任务、降低成功率/步骤分；合成干扰与真实现场差距大；安全退让可能被当成任务失败；缺少人工干扰标注。缓解：高置信阈值、默认仅记录不接管、仅在明显碰撞/跟踪失败时接管、与 I1 共享状态机、把 hold 限制为小幅平滑动作。

## 5. 优先级与暂缓项

| 优先级 | 创新点 | 本轮判断 |
|---|---|---|
| 1 | I1 接触门控状态机 | 最值得押注：直接用官方已有信号、成本低、可消融、命中接触失分区 |
| 2 | I5 五轴本地阶梯 + 官方调试闭环 | 迭代验证的“过程基础设施”；不做它，后续所有点都容易在噪声上决策；几乎不耗模型算力 |
| 3 | I4 双速率叠帧/确定性时延/动作块 | 评测明确记录时延与稳定性；不做实时性与可信度，再高离线分也危险 |
| 4 | I2 立体+腕几何融合 | 理论上最贴五轴泛化，但标定/时延成本高，需在 I1 后做消融 |
| 5 | I6 阶段平衡+ schema 对齐 | 是 I1/I2/I5 的训练底座，单独创新性一般；先做 CSV/转换校验再谈模型 |
| 6 | I3 自监督阶段/进度验证器 | 对步骤分有潜在价值，但隐藏 rubric 风险高；仅作弱监督辅助/检查点选择 |
| 7 | I7 人为干扰/残差安全退让 | 覆盖正式泛化轴，但缺真实人工干扰数据、误报代价高；待 I1/I2 稳定后再试 |

**本轮暂缓/不做：**

- 从头训练 14B 级视频世界模型或大规模全参数微调（算力/时延/复现成本过高；先用公开基座+适配器）。
- 直接最大化未公开“步骤分”的代理 reward（不可验证，且可能偏离真实任务目标）。
- 只换榜单同款基座、不做任何接触/几何/时延消融（无法形成可辩护的差异）。
- 依赖评测端未公开 key 或真机私有触觉（违反或超出接口假设）。

## 6. 来源（检索日期均为 2026-12-27）

- [S1] UniBot 官网首页与榜单：https://unibot.unitree.com/ ，https://unibot.unitree.com/leaderboard.html
- [S2] UniBot 运行记录：https://unibot.unitree.com/runs.html
- [S3] UniBot 挑战赛任务页：https://unibot.unitree.com/challenges.html
- [S4] 平台 profile 页（计分多任务 / 不计分单任务调试说明）：https://unibot.unitree.com/profile.html
- [S5] 官方提交模板 README（接口、metadata、观测/动作格式、端口、交互可信度）：https://github.com/unitreerobotics/unibot_submission/blob/main/README.md ；本地 clone 于 `/tmp/opencode/unibot_submission`（含 `README.zh.md`、`example/`、`policy/web_policy.py`、`requirements.txt`）
- [S6] HF 数据集集合 `unitreerobotics/unibot-v1-challenge-dataset`：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
- [S7] `G1_Dex1_ColorArrangement` 元数据 `meta/info.json`（features、camera_params、fps、episodes/frames）：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_ColorArrangement/resolve/main/meta/info.json
- [S8] `G1_Dex1_ColorArrangement` 统计 `meta/stats.json`：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_ColorArrangement/resolve/main/meta/stats.json
- [S9] 社区 found34 线索：https://github.com/palontologist/unibot-muscle-memory ；模型 https://huggingface.co/palontologist/found34-muscle-memory ；live-flights 数据集 https://huggingface.co/datasets/palontologist/found34-unibot-live-flights （社区材料，非官方规则；引用前核对许可证与原始记录）
- [S10] MolmoAct 论文：https://arxiv.org/abs/2508.07917 ；MolmoAct2 代码：https://github.com/allenai/molmoact2 （Apache 2.0）；MolmoAct2 相关预印本：https://arxiv.org/abs/2605.02881
- [S11] DreamZero 论文：https://arxiv.org/abs/2602.15922
- [S12] Wall-OSS-0.5 论文：https://arxiv.org/abs/2605.30877
- [S13] UnifoLM-VLA-0：https://github.com/unitreerobotics/unifolm-vla ；UnifoLM-WLA-1.0：https://github.com/unitreerobotics/unifolm-wla
- [S14] π0.5 论文：https://arxiv.org/abs/2504.16054 ；GR00T N1 论文：https://arxiv.org/abs/2503.14734
- [S15] 凤凰网科技报道（2026-07-10）：https://tech.ifeng.com/c/8ueO0H1KMK7
- [S16] Kinetic Blocks 数据集索引：https://www.kineticblocks.com/open-data/unitree-unibot-v1-challenge
- [S17] 官网详情页示例（目前视频为占位）：https://unibot.unitree.com/details.html?model=GR00T+N1.5&user=Humanoid+Dynamics
- 未获取：页面指向的飞书参赛手册文档（本轮返回 JS 壳/空内容）；官方步骤分公式、控制频率、调用调度与 N 值尚未核实。论文/模型细节来自检索摘要，落地前需核对原文与许可证。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot 第 1 轮产物：原型规格、接口校准与迭代验证计划

> 对应想法区 I1–I7；检索/核验日期 2026-12-27。
> **产物状态：设计规格与可执行验证计划，尚未在真机或官方评测中运行。** 所有通过门槛/时延数字均为待检验假设，不是已得结论。引用来源编号沿用想法区 [S1]–[S17]。

## 0. 现有资产、缺口与先决动作

**工作区已有（本轮核实）**

- 官方提交模板 clone：`/tmp/opencode/unibot_submission`（README.md、README.zh.md、`example/example_env.py`、`example/example_policy.py`、`example/run_server.py`、`example/run_client.py`、`policy/web_policy.py`、`requirements.txt`）。[S5]
- 官方页面快照/搜索核验：leaderboard、runs、challenges、profile 说明、HF 数据集合及 ColorArrangement `meta/info.json`、`meta/stats.json`。[S1]–[S8]
- `policy/web_policy.py` 本地核实：图像经 msgpack 自定义 hook 以 JPEG 传输，默认 `quality=95`、`subsampling=0`；`max_size=None`。
- `example_env.py` 本地核实：客户端观测 spec 为 12 个 key（4 图像 + 6 状态 + language）；动作 shape/dtype/token 校验逻辑与正式端“同一套检查”的模板说明一致。[S5]

**当前缺口（阻断/待核实）**

1. 无参赛账号、提交 token、官方飞书参赛手册；飞书规则页本轮不可读 → 无法确认**官方步骤分公式、控制频率、`get_action` 调用/动作块队列调度、N 值**。
2. 无 G1 真机与官方仿真环境；纯离线无法测闭环成功率，只能测 schema、推理时延、动作分布、阶段检测一致性等非闭环项；闭环结果必须依赖真机/官方单任务调试槽。
3. `meta/tasks.parquet` 尚未解析（环境缺 `pyarrow`）；任务语言模板与任务别名的精确措辞未核实（官网、详情页、HF 的任务命名已有差异，如 StackCups/Stack Cups、StorePaddle/Store Racket）。
4. 数据集相机 key 与评测端相机 key 不同；两者对应关系是**工作假设**，必须在第一次本地回放/官方调试中确认。
5. 官方步骤分没有公开定义；found34 的 30/30/40 拆分是社区材料，不是官方规则。[S9]

**先决动作（按顺序）**：安装 `pyarrow` 解析任务与语言 → 完成 E0 接口校准 → 取得官方手册/账号/token → 用 E1 量时延选 T_a → 才投入 I1/I2 训练与调试槽。

## 1. 接口校准与本地产物设计（E0）

### 1.1 已核实的训练/评测 schema 差异

| 语义 | 评测端观测/动作（官方模板）[S5] | HF 数据集（LeRobot v3）[S7] | 本轮处理 |
|---|---|---|---|
| 左/右头相机 | `observation.images.cam_left_high` / `cam_right_high` | `observation.images.head_stereo_left` / `head_stereo_right` | 训练用别名表映射；**先验证**是否就是校正立体对 |
| 左/右腕相机 | `cam_left_wrist` / `cam_right_wrist` | `wrist_left` / `wrist_right` | 同上；腕内参在 info.json，腕→EE 外参缺失 |
| 双臂关节 | `observation.state.left_arm/right_arm` (7) | 同名 (7) | 直接映射；检查时序对齐/帧率 |
| 双臂末端 | `left_ee_pose_gripper_base` / `right_*` (6) | 同名 (6) | 直接映射（xyz+rpy），核对坐标系/顺序 |
| 夹爪状态 | `left_gripper/right_gripper` (1) | 同名 (1) | 直接映射；采样范围/闭合方向必须核验 |
| 下身 | `lower_body` (15) | 同名 (15) | 评测可见；只作为可选输入 |
| 额外状态 | **不发送** | `left_leg/right_leg`(6+6)、`state_d435`、`state_torso`、`waist_state_joint`、`ee_pose_gripper_torso`、`recomputed_ee_valid` 等 | 推理**不可依赖**；只用于离线标定/辅助标签 |
| 臂动作 joint 模式 | `action.left_arm/right_arm` (7) | 同名 (7) | control_space=joint 时使用 |
| 臂动作 ee 模式 | `action.left/right_ee_pose_gripper_base` (6) | 同名 (6) | control_space=ee 时使用 |
| 夹爪动作 | `action.left_gripper/right_gripper` (1) | 同名 (1) | 直接映射；`action.gripper_controls`(4) 不在评测接口 |
| 下身动作 | `action.pivot` (7) | `action.pivot`(7)、`action.lower_body`(15)、`action.base_command`(4)、`action.*_leg`(6) | 不假设映射；先用本地端/调试确认；不得输出未核验全零 pivot |
| 任务指令 | `observation.language` (str，必须 `[0]`) | 训练时的任务指令（待解析 tasks.parquet） | 归一化/同义增强；评测措辞以官方为准 |

### 1.2 ColorArrangement 的具体数值校验（仅此任务，[S8]）

- 实测夹爪：`left_gripper` ∈ [-0.0302, 4.7867]，`right_gripper` ∈ [-0.0476, 4.7798]；动作夹爪：`action.left_gripper` ∈ [0, 4.5]。**实测与指令不是同一量**（有偏置、噪声，实测甚至超过动作上限），说明接触检测必须用相对残差/停滞 + 滞回，不可用单点硬阈值；闭合方向（0=开还是闭）需从数据核验。
- `action.pivot`：dim4 恒为 0.15；dim6（height）∈ [0.6921, 0.7400]，均值 0.7378；dim0–3、5 除 `angle_z` 最大 0.8（均值≈5e-5）外基本≈0。**模板示例的全零动作意味着 height=0，不能当安全起点**。先按任务/全局训练集统计求出安全 pivot 先验（如 ColorArrangement 的 dim4≈0.15、height≈0.738），再在调试槽核验语义。
- 上述只核验了一个任务的一个 repo；动工前对全部 32 repo 抽样/批量核验 `camera_params`、动作范围、pivot 取值、episode 数。

### 1.3 原型 metadata 候选（可过本地校验，非最终配置）

官方约束：`obs_delta_indices` 偏移均为 ≤0 的 int 且严格递增，0=当前；`language` 必须 `[0]`；`image_resize` 的 key 必须已在 `obs_delta_indices` 中；`action_chunk_size ≥ 1`。[S5]

```python
OBS_DELTA_INDICES = {
    "observation.language": [0],
    "observation.images.cam_left_high": [-10, -5, 0],
    "observation.images.cam_right_high": [-10, -5, 0],
    "observation.images.cam_left_wrist": [-2, -1, 0],
    "observation.images.cam_right_wrist": [-2, -1, 0],
    "observation.state.left_arm": [-4, -2, 0],
    "observation.state.right_arm": [-4, -2, 0],
    "observation.state.left_ee_pose_gripper_base": [-4, -2, 0],
    "observation.state.right_ee_pose_gripper_base": [-4, -2, 0],
    "observation.state.left_gripper": [-8, -4, -2, -1, 0],
    "observation.state.right_gripper": [-8, -4, -2, -1, 0],
    "observation.state.lower_body": [-4, -2, 0],
}
IMAGE_RESIZE = {
    "observation.images.cam_left_high": [240, 320],
    "observation.images.cam_right_high": [240, 320],
    "observation.images.cam_left_wrist": [160, 160],
    "observation.images.cam_right_wrist": [160, 160],
}
ACTION_CHUNK_SIZE = 4
```

说明：这是 **E1 消融的起点**（双速率叠帧，共 12 帧图像/次调用），不是定稿。`T_a` 在 1/2/4/8 间实测选择；若模型时延允许，优先更小 `T_a` 以缩短接触门控的块间盲区，或把块内动作设计成保守慢速。是否叠 3 帧头图/4 帧夹爪等，全由 E1/E3 的收益/时延/带宽数据决定。每次返回动作必须为 `(T_a, dim)` 的 `numpy.float32`，并携带 `meta.token`。

### 1.4 本地验证流程（必须先于模型接入）

```bash
pip install -r /tmp/opencode/unibot_submission/requirements.txt
# 终端 A（2026-12-27 模板示例，替换为实际端口时按 N 递增）
UNIBOT_SUBMISSION_TOKEN=dev-token UNIBOT_CONTROL_SPACE=joint \
  python /tmp/opencode/unibot_submission/example/run_server.py 8765
# 终端 B
UNIBOT_SUBMISSION_TOKEN=dev-token \
  python /tmp/opencode/unibot_submission/example/run_client.py
```

扩展到 2–3 个端口时，同时跑多个 `policy` 进程/客户端，验证各端口 `reset()` 互不污染；`ExampleEnv` 的 ActionError 必须为零。测试的 `control_space` 分别取 `joint` 与 `ee`，并对动作形状、dtype、token、NaN/Inf、pivot 先验、时间维连续性做自定义校验（在模板校验之上）。

## 2. 原型总架构（v0，对应 I1/I3/I4/I6）

```text
评测 obs（12 个可见 key，双速率叠帧）
   │
   ├─ schema adapter（相机别名、尺寸、时序检查、pivot/夹爪归一化）
   │
   ├─ 基座策略（I6：VLA/适配器；control_space 固定为 joint 或 ee）
   │       └─ 输出 T_a 步动作块
   │
   ├─ I1 接触/阶段头（夹爪指令 vs 实测开口、双臂关节/末端差分、腕部视觉）
   │       └─ 阶段：APPROACH→CLOSE→CONTACT_SUSPECTED→GRASP_VERIFIED→TRANSFER→PLACE→RELEASE
   │
   ├─ I2（可选，门控开关）双目深度 + 腕部近景几何 token → 阶段/基座/残差特征
   │
   ├─ I3 进度验证器（弱监督，仅检查点选择/高置信恢复；不直接当 reward）
   │
   ├─ I7（可选，默认只记录）残差/场景突变检测 → 高置信 hold/微退
   │
   ▼
动作 wrapper：安全 pivot 先验 → 接触门控 → 动作限幅/块边界平滑 → 干扰守卫
   │
   ▼
返回合法动作 dict（含 meta.token、夹爪、pivot、臂 joint 或 ee pose）
   │
   ▼
PolicyService（每端口独立状态，WebSocket+msgpack+JPEG）
```

**原型模块清单（建议代码目录，尚未创建）**

```text
unibot_proto/
  adapters/schema.py          # eval↔dataset key/动作映射、校验
  adapters/stereo.py          # camera_params 读取、深度/投影（I2）
  contact/signals.py          # 夹爪/末端特征与弱标签生成
  contact/state_machine.py    # I1 状态机与动作门控
  policies/unibot_policy.py   # metadata/get_action/reset，包装基座
  eval/replay.py              # HF 数据→评测格式，离线非闭环测试
  eval/latency.py             # get_action 时延、payload、平滑度统计
  serving/ports.py            # 多端口/N 端口，状态隔离
  experiments/log.md          # 版本化实验账本（I5）
```

## 3. I1 接触门控双臂状态机（核心原型）

### 3.1 可用信号与特征（只用评测端可见 key）

在每个 `get_action` 调用（块边界 k）可从 obs 历史计算：

- 夹爪：`gL_meas, gR_meas`（`observation.state.left/right_gripper`）；上一动作块中对应执行时刻的指令 `g*_cmd`（需按执行步索引跟踪；若块尚未执行完，使用对应步的指令）；一阶/二阶差分 `dg_meas`、指令-实测残差 `r = g_meas - g*_cmd`（方向待数据核验）、残差变化、停滞计数（连续 |dg| 小）。
- 双臂/末端：`qL, qR`、`pL, pR = (xyz, rpy)`；`Δp`、竖直位移、速度、夹爪间距变化、关节跟踪误差。
- 视觉：双腕 `cam_left/right_wrist` 的帧差/光流/接触区变化（及可选 I2 深度）；头相机用于场景/目标定位。
- 语言：当前任务指令（供目标/阶段先验，非关键）。
- 外部：若用 I2，则夹爪附近的立体深度/目标物体 ROI 置信度。

### 3.2 阶段与动作门控规则（设计稿）

| 阶段 | 进入条件（弱监督，最终以 E2 校准） | 对动作块的限制/修正 |
|---|---|---|
| APPROACH | 空闲/夹爪打开，EE 朝目标移动 | 放行基座；末端速度超训练分位数时限幅 |
| CLOSE/PRE_CONTACT | 基座给出闭合指令，夹爪开始闭合，尚未出现接触停滞 | 放行闭合；抑制大幅抬升/横移（按任务允许的接近速度） |
| CONTACT_SUSPECTED | 闭合过程中实测开口停滞、`g_meas - g_cmd` 偏离、腕部视觉变化 | 保持闭合目标；禁止大于阈值的抬升/旋转 |
| GRASP_VERIFIED | CONTACT_SUSPECTED 后抬升/移动时实测开口仍保持（未塌回闭合基线）+ 双腕视觉保持夹持 | 允许基座转移动作；持续夹紧门控，禁止提前张开 |
| TRANSFER/PLACE | 阶段分类器置信度高，EE 接近目标位姿 | 放行；限制异常大幅加速 |
| RELEASE | 到位信号（深度/视觉/基座输出一致）+ 稳定 | 允许张开；若置信度低则保持并等待下一块 |
| MISS/RETRY | 抬升时开口塌回空夹基线或夹持丢失 | 停止抬升、重开/微退/重试（或交回基座）；禁止输出全零动作 |
| HOLD/RETREAT | I7 高置信干扰/跟踪残差超阈 | 限速保持/小幅回退，保持已取得进度；动作连续平滑 |

阶段分类器：先用规则（滞回 + 连续 N 帧确认）做 v0，再训练轻量 GRU/TCN 输出阶段概率（输入窗口≈1–2 秒；可用 5 帧夹爪/4 帧运动学）；与规则做一致性检查。阈值需在数据中按任务/夹爪校准：每只夹爪标定“空载闭合基线”与“夹持不同物体宽度范围的分布”；噪声下要求高置信才门控，否则默认放行基座（fail-open），防止误阻断。

### 3.3 伪代码（策略 wrapper 逻辑）

```python
class UniBotPolicy:
    def reset(self):
        self.contact = ContactStateMachine()
        self.progress = ProgressVerifier()
        self.interference = InterferenceGuard(enabled=False)
        self.last_action = None
        self.last_chunk_cmd_grippers = None

    def get_action(self, obs):
        self.validate_obs(obs)
        feats = contact_features(obs, self.last_chunk_cmd_grippers)
        contact = self.contact.update(feats, obs)
        kinematics = kinematics_features(obs)
        block = self.base_policy.predict(obs)        # 形状 (T_a, dim)
        block = apply_safe_pivot_and_gripper_prior(block)
        block = self.contact_gate(block, contact, kinematics)
        block = self.progress_guard(block, obs, contact, self.progress)
        block = self.interference.guard(block, obs) if self.interference.enabled else block
        block = smooth_block_boundary(block, self.last_action)
        block = clip_to_training_ranges_and_finite(block)
        self.last_action = block[-1]
        self.last_chunk_cmd_grippers = extract_gripper_commands(block)
        return wrap_with_token(block)
```

说明：`self.base_policy` 只依赖评测可见 key；`apply_safe_pivot_and_gripper_prior` 绝不能输出未核验的全零 pivot；`smooth_block_boundary` 主要限制块首相对上次末步的跳变，而不是把动作平均到失去接触力。块内（T_a>1 且无逐步观测）的修正在块边界做**下一块**的门控，当前块内只通过保守轨迹（慢速接近、闭合后才小幅抬升在下一块执行）间接实现；这是 T_a 取 1–4 的主要理由。

### 3.4 映射到官方接口与复盘点

- 输入 key 全部合法；夹爪动作 key 为 `action.left_gripper`、`action.right_gripper`；若 `control_space=joint`，修改 `action.left_arm/right_arm` 的块；若 `ee`，修改对应 `*_ee_pose_gripper_base`；`action.pivot` 写入安全先验；每步返回 `meta.token`。
- `reset()` 必须清空状态机、进度缓存、视觉帧差缓存、last_action，确保 N 端口互不污染。[S5]
- 复盘日志：每 episode 记录阶段序列、门控触发次数、suppress 抬升/张开次数、误触发、最终动作与观测的残差、是否出现 NaN/越界。

## 4. I4 时延、抖动、动作块与端口服务设计

### 4.1 约束与测量项

- 接口逐次调用并记录响应时延与内容；组委会可能同时看时延波动/动作统计。[S5]
- 实际**控制频率未公开**。数据为 30 fps（单步 33.3 ms）；在 30 Hz 假设下，`T_a=8` 对应 8 帧≈267 ms，`T_a=4`≈133 ms。若评测端每步都调用 `get_action`，单次预算仅≈33 ms。**必须以官方手册/首次调试实测确认调度**，不能把 30 Hz 当已核实规则。[S7][S5]
- 本地测量项：每次 `get_action` 的 wall-clock p50/p95/p99、p99/p50、max、payload bytes、msgpack/JPEG 解码耗时、推理耗时、动作块相邻事件抖动、跨 chunk 首步跳变、NaN/Inf/离群比例。
- 暂定选择条件（待基线后校准）：①在确认的调用预算内 `p99 ≤ 0.8 × 预算`；②`p99/p50 ≤ 1.3`；③无超时/断连；④动作跨块跳变不超过训练动作分位数阈值；⑤多条端口并发时每端口 `reset` 隔离且无互相阻塞。
- 如果使用重型基座（如 14B DreamZero 7Hz 的公开设定[S11]）超出预算：先降到 4B–7B/量化/LoRA 可承受方案，或缩小输入叠帧/resize，而不是用动态早停/可变 batch 制造抖动。

### 4.2 减小抖动与带宽的具体做法

- 固定输入形状、固定计算图（TorchScript/ONNX/TensorRT/编译后模型），启动时预热充分；禁止按观测动态改变 batch、动态选择分支、运行时重新编译；模型/权重/token 在服务启动时加载。
- 用 `obs_delta_indices` 选择最小 key，及时分组：头相机低频叠帧（如 3 帧）、腕相机/夹爪高频（3–5 帧）；`image_resize` 减少解码/计算/传输（头 240×320、腕 160×160 起步，消融 128–224）。
- `action_chunk_size`：小 `T_a` 缩短闭环盲区但增加请求频率；候选 1/2/4/8 逐一测。若控制调度是“队列执行块，随后调用”，增大 T_a 可摊薄推理成本；若评测端仍频繁轮询，则需压单次推理时延。两种情形均以实测为准。
- 动作块边界：只做保守限幅/线性过渡，禁止对关节/夹爪做重度平滑导致抓取延迟；检查动作向量各维度的量纲/范围，防止异常值污染动作统计。
- 多端口：原型先用**每端口独立进程**（最稳、但占 N 份显存）；若显存不够，共享推理后端时必须：独立每端口连接/状态对象、每端口 `reset` 隔离、公平并发队列、预热后不做动态 batch 或 batch 仅做确定性小集合；压测 N=2/3 并发并看 p99 是否暴涨。端口数按官方最终给出的 N 配置（`8765..8765+N-1`），不能在 N 未明时少开/多开。

### 4.3 本地时延基准协议（E1）

1. 先用模板 `ExamplePolicy` + `run_client.py` 建立网络/编解码基线（JPEG 解码、msgpack）。
2. 接入真实基座（无动作执行/随机离线 obs），用本地回放循环喂固定 obs 形状与帧栈，测 200+ 次调用（含冷启动前 10 次单列）。
3. 扫描 `T_a ∈ {1,2,4,8}` 与两套叠帧/resize；记录 payload、p50/p95/p99、p99/p50、首步/稳态差。
4. 2–3 端口并发重复；报告各端口隔离性；选配置进入 E3/E7。
5. 真机/官方调试时复测并回填（GPU/网络/负载会变）。

## 5. I2 立体 + 腕部几何融合规格（可开关、后置投入）

### 5.1 标定与坐标

- ColorArrangement `info.json` 提供 `head_stereo`：`rectified: true`、左右 `camera_matrix_*`、`dist_coeffs_*`、`R`、`T`（T≈[-56.48, 1.42, -1.41] mm → 基线≈56.48 mm）。这不是“任意两个 RGB 相机”，而是已校正双目对；[S7]
- 评测观测 `cam_left_high/cam_right_high` 是否就是这对图像，必须先用样本比对/首次调试确认。
- 深度：按 info.json 的 K/R/T 做校正/视差（推荐用 `cv2.stereoRectify`/`reprojectImageTo3D` 或等价方法，用置信度掩码过滤）；透明/反光/低纹理物体（注射器、杯子、耳塞等）会失效，输出深度置信度，低置信回退 RGB/单目特征。
- 腕部：info.json 有 color 内参与畸变，但**没有腕相机→EE 的外参**；需离线手眼标定或从数据 `state_d435`/EE/torso 状态估计（这些状态在评测端不发送，只用于离线）；标定完成后冻结，不在线自更新。
- 头相机→基座外参也不在评测观测中；需离线标定冻结。评测端只给状态（臂/EE/lower_body），不要依赖 `state_d435`。

### 5.2 融合产物与落点

- 方案 A（低风险）：深度+置信度图缩到低分辨率，与腕部近景在夹爪 ROI 生成 3D 点/物体中心/接触高度特征，送入 I1 阶段头或 I3 进度头，不改变基座输入格式。
- 方案 B（中风险）：把 3D token/深度 token 作为基座额外输入（可复用 MolmoAct2-Think 的 depth-token 推理思路[S10]），需训练/适配、改动视觉编码器。
- 先做 A 并做 E4 消融，只有 A 有收益/成本可控才考虑 B。
- 频率：每 chunk 边界或每 2–3 步更新一次，缓存；避免每步对 4 路图像都跑深度。
- 评估：位置/背景/干扰物代理切片上的阶段检测与成功代理（无真机时只作非闭环验证），并记录时延增量。

## 6. I3 弱监督进度验证器规格

- 目标输出：阶段概率（6–8 类）+ 粗粒度进度（0–1，或已完成阶段比例），输入只用评测可见 key（夹爪/臂/EE/lower_body/腕部低维特征，可选 I2 几何）。
- 弱标签构造：从演示轨迹的夹爪指令-实测差、EE 垂直位移、腕部帧差/光流、任务阶段规则生成阶段标签；小样本人工抽检/视频校对；found34 社区 phase 标签仅作外部定性对照（先确认许可证/时效），不作为官方真值。[S9]
- 训练：小 GRU/TCN/MLP（≤1–5M 参数），episode 级划分；输出校准后的置信度。
- 使用边界：
  - **允许**：离线选择 checkpoint、选出信息量大的失败片段、在推理中触发高置信的“等待/重夹/不要提前松开”规则、验证器用于 E7 调试切片。
  - **禁止/避免**：把进度 proxy 直接当训练 reward 去最大化；按隐藏步骤分猜测调参；让验证器单独覆盖基座。
- 评估：留出 episode 阶段一致率/接触检测延迟/误报、与动作分布检查；只有 E7 确认对官方成功/步骤分至少不伤害、且有增益才保留。

## 7. I6 训练配方与数据管线

### 7.1 基座候选与算力分层

- 第一候选（若资源允许）：Unitree 自家 G1 相关开源基座 UnifoLM-VLA-0 / UnifoLM-WLA-1.0 + LoRA/适配器，先验证 G1/Dex1 接口与本任务数据。[S13]
- 第二候选：MolmoAct2（Apache 2.0；公开代码/权重需核对版本与显存）；其部署形态/图像输入与双腕+头四路相机的适配需改造。[S10]
- 第三候选：Wall-OSS-0.5（4B 级）、π0.5、GR00T N1 系列作为对照或备选；DreamZero（14B、7Hz 公开数字）暂不作为第一原型，除非 E1 实测时延/显存/稳定性均过关。[S11][S12][S14]
- 算力未知：先跑通小规模 LoRA/适配器与 schema，再决定是否全参微调；没有算力时不从零训练大模型；记录每个基座的权重许可证与版本。

### 7.2 训练数据与动作映射

- 读取 HF 32 任务 LeRobot v3（先下 4–8 个代表性任务：2 个接触密集 + 1 个放置/堆叠 + 1 个插拔/精细；按任务/视角下载，勿盲拉全量）。
- 只用评测可见观测 key 作为策略输入（相机别名重命名后）；额外 key 只作离线标定/弱标签。
- 标签：
  - `control_space=joint`：目标为 `action.left_arm/right_arm`(7+7)、`action.left/right_gripper`、`action.pivot`（安全先验/验证后目标）；
  - `control_space=ee`：目标为 `action.left/right_ee_pose_gripper_base`(6+6)、夹爪、pivot；
  - 不直接使用 `action.gripper_controls`、`action.lower_body` 作为评测动作，除非确认与评测 pivot/gripper 的映射；
  - 夹爪动作范围/方向先统计核验；pivot 每任务统计（例：ColorArrangement dim4≈0.15、height≈0.738）作为安全先验与越界裁剪参考。
- 数据课程（I6）：以 I1 弱标签或规则分段；对接触过渡/闭合/抬升/释放帧重采样（phase-balanced），同时保留至少 30–50% 均匀采样与长时任务片段，防分布偏移；任务级上采样稀有/低分任务（如 PlugCharger、SyringeWaterTransfer、RemovePinnedNote），每任务最大权重封顶防过拟合。
- 语言：安装 pyarrow 解析 tasks.parquet；收集同义指令模板（名称变体已知：StackCups/Stack Cups、StorePaddle/Store Racket 等）；训练时做同义替换/扰动，避免只记固定字符串；评测指令措辞未知，以鲁棒为目标。
- 归一化/裁剪：统计量只在训练集算（逐任务或全局），推理端保存；动作 clip 至训练分位数（如 1%–99%），pivot 用统计安全值；输出严格 float32、有限值。
- 划分：按 episode 做整体留出（episode 级，禁止帧级泄漏）；多 seed；若基座可能见过公开挑战数据，明确本地分数有污染，不当官方泛化证据。[S6]

### 7.3 第一阶段原型基线（建议）

- B0：直接回放/基座零样本（只做 schema 映射与动作校验，不执行真机）。
- B1：B0 + 安全 pivot 先验/夹爪限幅/动作合理性检查。
- B2：B1 + I1 规则状态机 wrapper（零训练，先验证接口）。
- B3：B2 + 轻量阶段分类器（I1）与小规模 LoRA（I6）。
- 每级只改一个变量，用 E3/E7 对比；若接口/时延不允许，回退到简单版本。

## 8. I5 迭代验证协议与实验矩阵

### 8.1 评测层次与门槛

| 层 | 测什么 | 前置 | 通过/停止条件（暂定） |
|---|---|---|---|
| L0 本地 schema | 观测/动作/key/token/shape/dtype/端口隔离 | 无 | 两个 control_space 均零 ActionError；reset 无串状态 |
| L1 时延/传输 | p50/p95/p99、p99/p50、payload、并发 | L0 | 落入确认的控制预算；p99/p50≤1.3；无超时；否则换配置/降模型 |
| L2 离线非闭环 | 阶段检测/动作分布/检查点/几何消融/动作平滑 | L0+L1 | 至少 2 个非闭环指标有稳定收益且不退化；不宣称闭环成功 |
| L3 官方单任务调试 | 不计分单任务闭环成功/步骤分/失败视频 | L0–L2 + 账号/token/时段 | 2 个代表性任务上相对基线稳定增益或至少无损；冻结配置复现 |
| L4 计分多任务 | 32 任务排行榜成功率+步骤分 | L3 + 官方排期 | 只在 L3 通过后申请；结果回填并驱动下一轮假设 |

### 8.2 实验表

| ID | 假设 | 对照/变量 | 环境与数据 | 指标 | 通过条件（暂定） | 失败后动作 |
|---|---|---|---|---|---|---|
| E0 | 评测 schema 可被完整映射与校验 | 模板空策略→回放策略；joint/ee | 本地 `run_server`/`run_client` + 数据 obs 适配器 | ActionError 数、shape/dtype、key 集合、reset 隔离 | 零拒绝；动作/观测完全符合模板；相机映射经首批样本确认 | 修适配器；不训练 |
| E1 | 小 `T_a` 与双速率叠帧能在预算内稳定时延 | T_a∈{1,2,4,8}；叠帧/分辨率；统一 vs 双速率 | 本地服务，真实/回放 obs | p50/p95/p99、p99/p50、payload、动作块跳变、显存/端口数 | 满足预算样例与 p99/p50≤1.3；确定 1 个默认配置 | 降规模/换基座/减小 resize/降低 T_a 频率 |
| E2 | 接触阶段可从可见信号估计 | 规则阈值 vs 轻量 TCN/GRU；参数消融 | 4–8 任务数据 + 社区标签定性对照 | 阶段一致率、接触检测延迟、误报率、每任务方差 | 留出 episode 上阶段/接触指标稳定且误报可控；阈值校准 | 保持规则/仅用于离线检查点 |
| E3 | I1 门控能减少接触失败、提升任务进度 | 基座 vs +I1 规则 vs +I1 学习头；多 seed | 真机/官方单任务调试（首选） | 成功率/步骤分、抓空/滑脱/提前抬升计数、视频复核 | 在 2 个接触密集任务上相对基座有方向一致增益（统计上非偶然） | 关闭学习头/退规则；只保留离线 |
| E4 | 立体+腕几何在位置/背景/干扰物上优于 RGB | RGB vs RGB+深度特征 vs 不同频率 | 离线代理切片 + 可选调试 | 阶段/定位误差、切片差异、时延增量、深度置信度分布 | 在至少 1 个泛化代理轴上稳定增益且时延可承受 | 放弃 I2 或仅保留低置信辅助 |
| E5 | 阶段平衡课程/schema 对齐优于均匀训练 | uniform vs phase-balanced；pivot 先验；LoRA 规模 | 留出 episodes；先非闭环动作/阶段 | 动作误差、接触阶段指标、无退化检查 | 不伤害均匀/长时任务，有增益 | 调回均匀采样比例；先修 schema |
| E6 | 干扰检测可降碰撞且低误报 | 无检测 vs 合成遮挡/目标准入 | 合成干扰 + 正常数据 | 误报率、检测延迟、伪 hold 比例 | 正常数据误报近零、干扰可检出 | 默认仅记录不接管（I7 暂缓） |
| E7 | I1/I3 在官方调试槽上有效 | 冻结的基座 vs 候选（同任务、同 seed/设置） | 平台不计分单任务调试（2 个任务） | 官方成功率、步骤分、失败类型、交互时延 | 至少不降且 1 项有增益/失败类型显著减少；接口零错误 | 回到离线分析；不冲 32 任务 |

### 8.3 官方调试槽使用纪律（I5）

1. 通过 `challenge_support@unitree.com` 完成注册、获取 token 与参赛手册；确认 N、频率、调度与步骤分/失败判定（当前不可达）。[S3][S5]
2. 官方**不计分单任务调试**时段仅用于“冻结配置 + 明确假设”的确认性实验；不用于随机搜索；不在未过 E0/E1 时浪费时段。[S4]
3. 每次槽位前后记录：任务、模型/配置 hash、代码版本、输入叠帧、T_a、种子、时长、成功率/步骤分、失败视频要点（若可见）、交互时延；调试结果进入实验账本。
4. 选 2 个接触密集/代表任务（如 ArrangeTestTubes、ToolboxStorage/PlugCharger；以平台可预约任务为准）；先基座后候选，避免同槽互相污染。
5. 只有 E7 通过后再预约 32 任务计分；不得把未复核的本地代理提升当作官方提升。

### 8.4 五轴代理切片（明确定位为近似）

官方五轴无公开逐 episode 标签；只能做代理，**不得声称等价于官方评测**：

- 位置变化：从立体深度/EE 轨迹估计物体/末端工作空间位置，按分位数分层留出（需 I2 标定或可用图像检测近似）。
- 桌面背景差异：对头相机首帧做颜色/纹理/嵌入聚类，留出整簇；评估背景鲁棒性。
- 干扰物存在：选择/合成更高物体密度画面（复制粘贴/遮挡增强）做鲁棒性探针；注意合成分布偏移。
- 未见物品：跨任务留出（如留出某些杯子/瓶类任务），只能部分代表“未见物品”。
- 人为干扰：合成手部/新物体进入工作区（时序遮挡）；只测 I7 检测/安全，不代表真实人机交互。
- 数据来源注意：公开数据很可能被参赛基座训练过；本地分数用于工程健全性与相对消融，不作为官方泛化结论。[S6]

## 9. 风险登记与缓解

| 风险 | 证据/触发 | 影响 | 缓解/回退 |
|---|---|---|---|
| 评测相机 key 与训练 key 映射错误 | 模板 key 名 vs HF key 名不同[S5][S7] | 模型输出垃圾/直接失败 | E0 样本比对与首次调试确认；别名适配层；图像检查 |
| 观测/动作 schema 错位 | 数据集多出 state/action key；pivot 语义未公开 | train-serve skew、动作格式拒收 | 只用 12 个可见 obs key；转换层；本地 ExampleEnv 校验；动作范围统计 |
| pivot 全零/错误先验 | ColorArrangement pivot height≈0.7；示例零动作[S5][S8] | 下肢/姿态异常、失败/安全 | 每任务统计 safe prior；永不输出未核验全零；调试确认 |
| 控制频率/调用调度未知 | README 未写频率；本地 client 与生产调度可能不同[S5] | chunk 长度/T_a 选错、门控延迟 | 手册/调试实测；E1 扫 T_a；块内保守轨迹；可随时改 T_a |
| 步骤分规则不公开 | 官网只给平均步骤分；飞书不可达 | 优化错目标、误报提升 | 不把代理当官方；只做阶段/检查点/安全；E7 官方确认 |
| 夹爪接触误判/噪声 | 实测范围超指令、噪声、不同物体宽度[S8] | 误阻断/提前松手 | 滞回+多帧确认+高置信才门控；默认放行回退；重夹策略；每夹爪标定 |
| 块内无观测导致闭环延迟 | T_a>1 时评测端执行完整块后再调用[S5] | 接触响应滞后一步或多步 | T_a 取小（1–4）优先；测队列；块内动作保守；避免大抬升 |
| 立体透明/反光/低纹理失败 | 任务含杯子/试管/注射器/透明物 | 深度错→错误位姿 | 置信度掩码、RGB 回退、只用高置信 ROI；先 E4 消融；必要时不用 I2 |
| 腕/头外参缺失或漂移 | info.json 无腕→EE 外参；评测端无标定 key[S7] | 3D 投影错 | 离线手眼标定并冻结；只用腕部 2D+近似深度；不依赖在线标定 |
| 时延抖动/显存不足/N 端口 | 评测记录时延波动；N 未知；重模型 | 可信度受损/超时 | 固定图/预热/固定 shape；测 p99/p50；每端口独立进程或确定性共享后端；先小模型/LoRA |
| 公开基座/数据污染与许可证 | HF 数据集公开；模型许可证各异[S6][S10][S13] | 本地分数虚高/合规风险 | 只用公开合法权重；记录版本；本地视为工程验证；最终以隐藏评测为准 |
| 重加权/阶段课程过拟合 | 接触帧重采样改变分布 | 非接触/长任务退化 | 保留均匀混合比例；任务级上限；留出 episode + 多 seed；E7 复核 |
| 官方视频/调试时段不可用 | 详情页视频占位；槽位时段有限[S4][S17] | 错误挖掘/验证缓慢 | 本地先做 L0–L2；提前预约；一次槽位只验证一个假设；冻结配置 |
| 人为干扰数据缺失 | 官方五轴含人为干扰但无公开标注 | I7 无法充分验证 | 默认不接管/只记录；合成压力测试；等 I1/I2 稳定后再投入 |

## 10. 首轮落地顺序（建议 72 小时工作流）

1. **第 0 步（接口/资产）**：安装 `pyarrow`，解析 tasks.parquet；抽样核验 32 repo 的 `camera_params`/动作范围/pivot 统计；写 `adapters/schema.py`；本地跑通 ExampleEnv/run_client（joint、ee）；确认端口配置可参数化 N。
2. **第 1 步（本地时延/传输）**：实现 `eval/latency.py`；用空策略+一版真实基座测 E1；扫描叠帧/resize/T_a；选定默认配置并记录 payload/p99。
3. **第 2 步（I1 v0）**：导出夹爪指令-实测/EE 轨迹；写规则状态机+安全 pivot 先验；做 E2 弱标签与离线阶段检查；在有真机/仿真时做 E3 粗测（否则准备官方调试）。
4. **第 3 步（官方闭环）**：注册/取 token/读手册/预约；在不计分单任务调试槽做 E7（2 个任务、冻结配置）；依据结果决定是否投入 I2/I6 LoRA 训练。
5. **第 4 步（可选增强）**：仅当 E3/E7 通过且时延有余量，再投入 I2 立体/腕几何、I3 进度头、I6 阶段平衡训练；I7 最后，先默认关闭。

## 11. 本轮产物结论

本轮把研究从无关的 GFA-FedDHAS 线切换到 UniBot 真实评测约束：官方接口、数据标定与易错位空间（观测子集/相机 key/pivot/夹爪实测与指令）已明确，方案收敛为「**以 I1 接触门控状态机为核心，先过 E0 接口校准与 E1 时延门槛，再用 I5 本地阶梯与官方单任务调试槽做迭代验证**」。在官方步骤分公式、控制频率与真实闭环结果取得前，所有增益均只是待验证假设。
<!-- ARTIFACT:END -->
