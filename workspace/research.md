# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛专题 · 第 1 轮（灵感词：协同控制 / 灵巧手 / 强化学习）

> 检索日期：2026-12-31（环境日期；以下外部事实均注明来源与检索日期）。本轮为 UniBot 专题新一轮第 1 轮。上一版 research.md 为第 4 轮（CEPH-G-H-S / ST-Reasoner / ExplainRecovery / UDM，面向跌倒恢复/社会规范/VQA），其观测-动作接口与 UniBot-V1 的 G1 + Dex1 桌面操作任务不对齐；按“优先深化与修剪、不推倒重来”的要求，本轮仅继承三条可迁移原则——显式阶段/意图层级、失败检测与恢复触发器、解释-行动一致性作为辅助校验——其余框架性公式剪除，并将创新清单重建为与官方规则、数据集、提交接口对齐的版本。

## 0. 一句话判断

**UniBot-V1 当前的真实上限是“单模型在 32 项真实桌面任务上的通用可靠性”而非单项任务能力：榜首 29.7% 仍低，任务间没有明显短板孤岛，头部 VLA/WAM 与 30% 之间也没有架构级鸿沟；最值得押注的不是更大模型或端到端 RL，而是把“双臂阶段-角色协同 + Dex1 夹爪接触状态机 + 值函数 Critic 引导的 chunk 选择/阶段终止”做进同一个单模型与同一套低延迟多机服务中（C3-VLA）。**

## 1. 本轮事实底稿（检索日期：2026-12-31）

### 1.1 赛事、接口与评测协议

- 官方挑战赛主页与任务页（https://unibot.unitree.com/ ， https://unibot.unitree.com/challenges.html ）：UniBot-V1 为 Unitree G1 真机桌面操作基准，32 项任务，官方口径 32,000 条演示、169 小时；任务覆盖抓取、放置与**双手协调**；按平均成功率与步骤分排序。
- 规则手册（中文 https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh ，英文 https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh ）关键约束：① 仅设多任务通才模型赛道，必须**同一模型完成全部 32 项任务**，不得混用多个任务专用模型；② 模型架构不限（VLA / World Model / 混合均可）；③ 每任务 10 次运行，覆盖五类泛化（位置变化、干扰物、桌面背景差异、未见物品、人为干扰），每类 2 次；④ 每任务限时 180 秒；⑤ 按 32 任务平均成功率排序，同分看步骤分；⑥ 提交服务自行部署，组委会远程调用。说明：规则页经公开代理仅能读取前段，以上与官方网站及 TabTabTab 博客（2026-12-18）相互印证；英文手册要点见 https://r.jina.ai/https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh 。
- 提交接口（https://github.com/unitreerobotics/unibot_submission README，检索 2026-12-31）：单个 policy 类暴露 `metadata`、`get_action(obs)`、`reset()`；`metadata` 含 `control_space`（`"joint"` 或 `"ee"`，互斥）、`obs_delta_indices`（其**键**决定 Evaluator 发送哪些观测，值决定帧级时间堆叠）、`image_resize`、`action_chunk_size`（记为 $T_a \ge 1$）、`token`；每次返回必须携带 `meta.token`；`control_space="joint"` 返回 `action.left_arm` / `action.right_arm` 各 7 维，`"ee"` 返回左右 `*_gripper_base` 6 维位姿；无论哪种模式都必须返回 `action.left_gripper`、`action.right_gripper`、`action.pivot`（7 维），且各动作数组首维为 $T_a$。
- 观测目录（README）：4 路 480×640 RGB（`cam_left_high`、`cam_right_high`、`cam_left_wrist`、`cam_right_wrist`；对应数据集键名为 `head_stereo_left/right` 与 `wrist_left/right`）、左右臂 7 关节、左右夹爪开度、左右 EE 在 base 系下的 6D 位姿、`lower_body` 15 维、`observation.language`（episode 级任务字符串，无时间轴）。注意：`obs_delta_indices` 必须显式声明才会传输，且每个键给的是相对帧偏移（≤0、严格递增）。
- 多机评测：评测使用 $N$ 台机器人（$N$ 另行公布），每台对应一个固定端口，提交方必须在 `8765` 起连续暴露恰好 $N$ 个端口（`8765..8765+N-1`）；不同端口并发调用且各自是独立 episode，`reset` 与历史状态必须隔离。官方明确记录每次 `get_action` 的时延、时延波动与动作统计规律，并可能随成绩展示；要求动作形状正确、无异常离群值（README §5–§6）。

### 1.2 数据集事实（Hugging Face 集合与 `meta/info.json`、`meta/stats.json`，检索 2026-12-31）

- 集合：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ，共 32 个 `unitreerobotics/G1_Dex1_*` 数据集，均最后更新于 2026-10-14。逐数据集 `meta/info.json` 汇总：**32 任务、33,276 条 episode、18,282,246 帧、169.28 小时 @30 fps**（官方主页取整为 32,000 条 / 169 小时）。
- 数据特征（以 `G1_Dex1_HangCup` 的 `meta/info.json` 为例）：`robot_type=unitree_g1`，fps=30，4 路视频 [480,640,3]；观测含左右臂 7 关节、左右夹爪 1 维开度、`lower_body` 15 维、左右腿 6 维、左右 `ee_pose_gripper_base` 6D、`state_torso`、`state_d435`、`ee_pose_gripper_torso`、`waist_state_joint`；动作除左右臂/夹爪外还含 `lower_body` 15、`pivot` 7、`ee_pose_gripper_base` 6D、`gripper_controls` 4、`base_command` 4 等。提交接口只要求其中一部分动作键（见 1.1），训练时可使用全部监督信号。
- Episode 数近似均衡但帧时长高度不均衡：多数任务 970–1,069 条；异常值 `ColorArrangement` 1,533 条；而累计帧数从 `HangCup` 1.80h（1,043 条 / 194,564 帧）到 `ToolboxStorage` 11.10h（1,064 条 / 1,199,136 帧）相差 **6.2 倍**；其后为 `StorePaddle` 9.93h、`SpellRobot` 8.81h、`PackPhone` 8.23h、`FoldTowel` 7.54h；最短组为 `HangCup` 1.80h、`StackBowls` 2.74h、`OrganizeBookshelf` 2.93h、`DisconnectEthernet` 3.00h。
- `stats.json` 抽查 `HangCup` / `Unlock` / `ToolboxStorage`：夹爪动作通道范围约 0–4.5，观测夹爪开度约 0–4.8；`action.pivot` 的 `vx`、`vy`、`pivot_3`、`pivot_5` 均值≈0、std≈0，`pivot_4`≈0.15、`height`≈0.73 近乎恒定，`angle_z` 仅偶发 ±0.8（std≈0.004–0.008）。也就是说：**官方数据几乎不使用 pivot 做躯干/底盘的动态协同**；须对全部 32 数据集确认后再决定 pivot 的恒值输出（见产物区）。
- 训练/评测相机与键名需映射：数据集视频键为 `head_stereo_left`、`head_stereo_right`、`wrist_left`、`wrist_right`；评测观测键为 `cam_left_high`、`cam_right_high`、`cam_left_wrist`、`cam_right_wrist`。TabTabTab 团队实测：换了不同相机/FOV 后策略“几乎不可用”，约一半 sim-to-real 表征差距来自相机位置差异（https://tabtabtab.ai/blog/unibot-challenge ，2026-12-18）。

### 1.3 官方榜单审计（`https://unibot.unitree.com/leaderboard_data.json`，检索 2026-12-31；共 8 个 generalist 模型、0 个 specialist 条目）

| 排名 | 模型 / 用户 | 平均成功率 | 步骤分 | 平均时长(s) |
|---|---|---|---|---|
| 1 | MolmoAct2 / DexHacker | 29.7% | 39.0 | 44.02 |
| 2 | WALL-OSS-0.5 / Generalist Robotics | 28.5% | 38.9 | 43.74 |
| 3 | DreamZero / World Model Lab | 27.9% | 37.9 | 44.59 |
| 4 | Spirit-v1.5 / VLAGO | 25.9% | 34.4 | 45.2 |
| 5 | DM0 / Embodied AI Institute | 23.5% | 31.7 | 45.1 |
| 6 | PI-0.5 / RoboReasoner | 22.8% | 30.6 | 43.9 |
| 7 | GigaBrain-0 / xembody | 22.6% | 29.5 | 43.8 |
| 8 | GR00T N1.5 / Humanoid Dynamics | 20.5% | 28.1 | 44.7 |

- **模型间任务排名互补**：逐任务“最优模型”的获胜次数为 MolmoAct2 8 次、WALL-OSS-0.5 7 次、DreamZero 6 次、Spirit-v1.5 5 次、DM0 2 次、PI-0.5 2 次、GR00T N1.5 1 次、GigaBrain-0 1 次。没有一种架构通吃全部任务。
- **任务均值全部落在中低区间**：32 项任务的成功率均值从 **17.7%（Plug In Ethernet）到 30.3%（Stack Cups）**；最难的前列是 Plug In Ethernet 17.7、Unlock 20.1、Spell robot 21.8、Organize Stationery 22.5、Open Pill Bottle 22.7、Hang the Cup 23.0、Pick Out Battery 23.3、Zip Up 23.4、Pack Phone 23.9、Organize Pencil Case / Fold Towel / Stack Bowls / Arrange Test Tubes 24.1。最弱与最强任务均值只差 12.6pp。
- **任务时长与难度几乎不相关**：32 任务均值时长 29.3–59.7s，任务平均时长与任务平均成功率的相关系数 r≈0.04；最短的 Unlock（39.0s 均值）和较长的 Syringe Water Transfer（59.4s）都难，而最长的 Color Arrangement（59.7s）成功率 27.1% 属中游。不能把失败简单归因于“任务太长”。
- **任务间模型方差大，但任务专家化收益很有限**：同一任务上 8 个模型的成功率跨度平均 17.9pp（任务内标准差均值 5.6pp）；若“每个任务都挑该任务最强模型”组成 oracle 组合，32 任务平均成功率也只有 **34.0%**，比榜首 29.7% 高 4.3pp，且这种分模型组合违反单模型规则。这说明瓶颈更多是每个模型共享的通用能力上限，而不是缺少任务特化。
- **步骤分在当前快照中与成功率几乎共线**：每个模型内部 `step_score / success_rate` 几乎严格恒定（MolmoAct2≈1.3131、WALL-OSS-0.5≈1.3649、DreamZero≈1.3584、Spirit-v1.5≈1.3281、DM0≈1.3489、PI-0.5≈1.3421、GigaBrain-0≈1.3053、GR00T N1.5≈1.3707），全表 256 个(任务,模型)点的总体相关系数 r=0.9977（线性拟合约为 step≈1.337×success+0.093）。这可能来自榜单的二阶段归一/派生口径，需向主办方确认；**在开发上不应把步骤分当作独立优化目标，只用它做更稠密的诊断信号**。
- **榜首差距的统计含义**：官方每任务 10 次、共 32×10=320 个 episode；若把成功率近似为 320 次伯努利试验，p=0.30 时标准误约 2.56pp，95% 置信区间约 ±5pp；榜首 29.7 与第二 28.5、第三 27.9 的差距落入噪声量级。应把前三视为同一梯队，不能依据 1–2pp 的榜差判断某个架构绝对领先。
- 头部模型公开资料（用于选基座/设计，不作为本轮实测）：MolmoAct2（https://allenai.org/papers/molmoact2 ，2026-05-05）是 Molmo2-ER 视觉语言骨架 + per-layer KV conditioning 的 flow-matching 连续动作专家，使用 720h 双臂 YAM + DROID/SO100 过滤数据、3.3M 样本与 FAST action tokenizer，并有自适应深度 thinking 版本；WALL-OSS-0.5（https://arxiv.org/html/2605.30877v2 ， https://huggingface.co/x-square-robot/wall-oss-0.5 ）是 4B VLA（3B VLM 底座），>20 种本体、每 epoch >1M 机器人轨迹预训练，采用“离散动作预测 + 多模态预测 + 连续 flow matching”的 gradient-bridged co-training，真机微调后 15 任务平均 task progress 60.5%（比 π0.5 高 17.5pp）；DreamZero（https://dreamzero0.github.io/ ， https://arxiv.org/abs/2602.15922 ，2026-02-17）是 14B 自回归视频扩散 World Action Model，联合预测未来世界状态与动作，7Hz 实时闭环，声称新任务/新环境泛化较 VLA 提升 >2x。三者恰对应榜单前三：VLA、VLA、WAM。

### 1.4 第三方工程证据（TabTabTab 博客，2026-12-18；非官方榜，需区分口径）

- 来源：https://tabtabtab.ai/blog/unibot-challenge 。作者称 2026-10-23 在杭州用 8 台 G1 评测约 4 小时，32 任务各跑 1 次（其余未完成或取最佳部分运行），自报平均 task progress 52.1、overall success 31.6%。**该结果不是官方 32×10 次协议下的榜单成绩，且“progress”口径与官方 step score 可能不同；只作工程证据，不与官方 29.7% 直接比较。**
- 方案组合：以 FLUX 3 Action（World Action Model）为 32 任务主策略 + Qwen3.5-9B LoRA 的 orchestrator 选择子任务；仅用真实演示训练，不用仿真数据；32 任务共 128,000 步、最终提交 81,000 步 checkpoint；采样按任务数据量平方根加权；8×H100 约 21 天，18.3M 帧 / 667GB 视频，按 spot 估价约 $6,700。
- 关键实验：在 32 任务 Pi0.5 真实数据训练上，整任务提示只得到 0.19 progress、0/100 成功；**子任务提示得到 0.76 progress、31/100 成功**。在 10 任务时整任务提示反而更好（0.76 vs 0.60），说明“把任务拆成共享子步骤”的收益随任务数增加而放大。
- 关键运维发现：orchestrator 选对子步骤的准确率 93.7%，但早期版本“判断当前步骤已完成”只有 17%，导致机器人保持完成姿态超过一分钟；改为每 16 步（约 0.5s）检查并用缓存计划服务后，完成检测升到 90%。FLUX 计划 32 步（约 1s）但服务器每次先回 16 步，机器人每半秒可重新询问，FLUX 隔次重算。8 机器人并发时每台配 2×H20 策略 + 1×H20 orchestrator（共 24 GPU），单次策略调用约 1 秒。
- 仿真/RL 失利：仿真数据混合在仿真中把成功率抬到约 80%，但在真机没有转化；团队因此放弃“全 32 任务建仿真 + RL”的计划，最终只用真实数据。另发现所有演示及真实部署经过了 Unitree 的 4-tap 加权滑动滤波（权重 0.4/0.3/0.2/0.1，见 https://github.com/unitreerobotics/xr_teleoperate/blob/main/teleop/utils/weighted_moving_filter.py 与 https://github.com/unitreerobotics/unitree_IL_lerobot/blob/main/unitree_lerobot/eval_robot/robot_control/robot_arm_ik.py ），策略输出抖动率 61–69%/步 vs 人类演示 0.3–0.7%/步，真机滤波滤掉了大部分抖动但带来约 1 帧延迟。
- 评测方差：该团队报告了不同评测规模下可分辨的最小差距（20 episodes→25.8pp、50→16.3、100→11.5、200→8.2、400→5.8），并观察到同一策略同一场景重复运行的翻转。它进一步说明官方 10 次/任务的数据不足以支撑细小榜差的技术结论。

## 2. 从事实到判断：真正的瓶颈在哪里

1. **这是“广谱低成功率”问题，不是少数任务拖后腿**：32 任务均值 17.7%–30.3%，榜首 29.7%，没有一项超过 31%。因此只优化 Plug In Ethernet/Unlock 等最弱项对总分贡献有限，必须找跨任务共享的失效机制。
2. **阶段与接触丰富的精确操作最可疑**：最弱任务集中在插接/解锁/开瓶/整理文具/拉拉链/装手机等需要“对准-接触-夹持-双手配合-释放”的连续阶段；同时任务时长与成功率几乎无关，说明不是单纯长程规划问题，而是**阶段转换时的接触/夹持/对齐可靠性**问题。TabTabTab 的 phase/subtask 实验也从另一侧支持：显式说出当前子任务可以将 32 任务上的成功率从 0/100 提到 31/100。
3. **双臂协调没有在通用 VLA 中被显式建模，官方又把它列为三大能力之一**：观测/动作包含双臂关节、EE 位姿、夹爪，但通用 VLA/WAM 通常把所有动作维度当作一个拼接向量回归；任务中大量“一手固定/一手操作、交接、同步松开/闭合”需要相对位姿和角色约束。显式角色/阶段结构是低成本、可证伪的归纳偏置。
4. **Dex1 是 1-DOF 夹爪且无触觉，不能做“五指手”幻想**：接口和数据集里每只手只有 1 维夹爪开度/命令，没有触觉、没有多指关节。所谓“灵巧手”在这个赛道必须重新定义为：(a) 夹爪开合的**时机**与事件序列；(b) 由“命令开度 vs 实测开度 + 腕部视觉”推断接触/滑移/空抓/卡住；(c) 失败后的重抓、换手、柔顺插接。夹爪维度虽小，却决定抓取与插接成败。
5. **数据不缺口径，缺“接触阶段覆盖”与“动作/相机规范化”**：Episode 数量近似均衡，但帧数相差 6.2 倍，接触密集阶段在 30Hz 轨迹中占比更小；动作归一化错误会静默毁掉策略（TabTabTab 原文）；相机/FOV 变化会让策略近乎失效；pivot 在演示中近乎恒定。这些是数据工程的直接抓手。
6. **RL 的合理位置是“评论家/验证器/残差”，不是端到端从零 RL**：TabTabTab 仿真 RL/仿真数据未迁移到真机；但头部的 flow-matching VLA 每次可生成多个候选 chunk，阶段完成检测/选择与失败恢复天然适合用轻量值函数/进度模型做测试时验证。端到端 RL 需要环境、奖励与大量真机交互，风险/代价远高于收益。
7. **接口与舰队服务是同等重要的“协同控制”**：官方要求 N 个连续端口、并发独立 episode、低时延且稳定、动作统计规律可被审核；TabTabTab 的单次约 1s 调用、缓存计划、8 机器人并发与夹爪故障监控直接说明了部署层对 180 秒内完成任务和结果可信度的影响。

## 3. 三个灵感词到可证伪机制的翻译

| 灵感词 | 本赛道中的具体含义 | 不做什么（修剪） | 落地抓手 |
|---|---|---|---|
| 协同控制 | ① 单机内：双臂阶段-角色协同、共享锚点/相对位姿、夹爪事件同步；② 系统内：多机器人多端口并发推理与共享后端调度 | 不做基于 pivot 的躯干/地盘协同（演示几乎恒值，无监督信号）；不做任务专用多模型路由（规则风险 + oracle 仅 +4.3pp） | C1 阶段-角色协同头；FleetServ 多端口服务 |
| 灵巧手 | Dex1 1-DOF 夹爪的接触丰富“灵巧”：夹爪事件时序、命令-实测开度接触推断、空抓/滑移/卡住检测、重抓/换手、柔顺插接微搜索 | 不假设五指/触觉/力传感器；不修改硬件 | C2 夹爪时序头 + 接触状态机 + 阶段门控反射 |
| 强化学习 | ① 离线/值函数 Critic 对候选 chunk 做选择与阶段终止；② 阶段门控的可选残差 RL 学少量接触原语 | 不做端到端从零 RL；不做纯仿真 RL 作为主路线；不把步骤分当独立奖励 | C3 CriticRL；IQL/AWR 为第二阶段选项 |

## 4. 对上一轮的继承、修剪与新建

- **继承（三条）**：① 显式层级/阶段分解（原 ST-Reasoner 的时序推理思想 → 共享子任务阶段文法 + 阶段完成概率）；② 失败检测与恢复（原 ExplainRecovery 的恢复触发 → 夹爪空抓/滑移检测与阶段回退/重试）；③ 解释-行动一致性作为辅助校验（原 UDM/解释一致性 → 阶段/角色/接触辅助预测与动作一致性辅助损失，而非测试时生成解释文本）。
- **剪除（归档不沿用）**：跌倒姿态恢复、社会规范图、VQA/CoT 解释链、用户需求加权、CEPH 姿态公式；它们对应的观测/动作与 G1 桌面操作不匹配。
- **本轮剪掉/暂缓的候选方向**（有依据的“修剪清单”）：

| 方向 | 处理 | 依据 |
|---|---|---|
| 基于 pivot 的臂-躯干/底盘协同 | **剪掉（除非全量统计推翻）** | 抽查 3 数据集 pivot 几乎恒定；演示无动态躯干协同监督 |
| 端到端 RL / 纯仿真预训练作为主路线 | **剪掉** | TabTabTab 实测仿真增益未迁移真机；真机交互昂贵 |
| 分任务多模型/任务专家路由 | **剪掉（合规风险）** | 规则禁止混用多模型；oracle 任务上界仅比榜首高 4.3pp |
| 在线大 LLM 深度思考/CoT 作为动作策略 | **剪掉在线使用，保留离线标注** | TabTabTab LLM 方案推理时间超过 180s 预算；单次调用约 1s 已是瓶颈 |
| 单独优化步骤分 | **剪掉** | 当前榜单中步骤分与成功率近似线性共线（r=0.9977） |
| 广义仿真数据混合 | **暂缓** | 同一团队仿真数据在真机无收益；仅用于接触标签/残差验证的校准小规模实验 |
| 五指灵巧手/触觉策略 | **不可行（本平台）** | 官方是 Dex1 1-DOF 夹爪，观测/动作无触觉与手指关节 |

## 5. 创新清单（按优先级；每项均给出动机、差异、可行性、资源、落地步骤、风险）

### I1（核心，优先级最高）BiCoord：双臂阶段-角色协同头
- **动机**：32 任务核心能力之一是双手协调，但通用 VLA/WAM 把双臂动作当作拼接向量；抓取/固定/交接/插接/释放的失败往往发生在双臂角色与阶段切换处。TabTabTab 证明“按当前子步骤提示”在 32 任务上从 0/100 提升到 31/100 成功。
- **与现有方案的差异**：在基座策略内部加入共享阶段文法 token $z_t$、双臂角色掩码 $m_t\in\{\text{L-fix/R-act},\text{R-fix/L-act},\text{dual-sync},\text{single-arm}\}$、左右 EE 相对位姿 $\Delta_t=(T^L_t)^{-1}T^R_t$ 的辅助重建/预测与跨臂注意力；输出阶段完成概率 $p_{\text{done}}$。不依赖外部 9B LLM orchestrator，也不做任务专用子网络。
- **技术可行性**：高。数据集已有左右臂 7 关节、左右夹爪、左右 EE 6D 位姿；阶段标签可由夹爪事件 + EE 轨迹变点 + 官方任务步骤文本/离线 VLM 自动弱标注；WALL-OSS-0.5/MolmoAct2 等开放基座可接辅助头。
- **所需资源**：现有 33,276 条演示，无需新增本体数据；8×H100 量级微调 1–3 周（若用 LoRA/冻骨干可缩到数天）；新增头 <1 亿参数；阶段标注离线处理 1–2 GPU-day。
- **落地步骤**：① 定义 8–10 个跨任务共享阶段（approach / pre-shape-grasp / lift-transport / bimanual-align-fixture / insert-place / release / retreat / recover），自动生成并抽查 32×3 条 episode；② 在基座 hidden state 上接阶段头、角色/相对位姿辅助头与跨臂 attention；③ 在 6 个先行任务（3 个双手、3 个接触密集）对比基线；④ 通过后扩到 32 任务做消融。
- **风险**：阶段弱标签噪声；显式角色约束可能限制合法单臂策略；新增辅助损失可能拖累主任务。缓解：角色掩码用门控而非硬约束；辅助损失小权重并消融；标签错误率高时回退到仅使用语言子任务提示。

### I2（核心）DexContact：Dex1 夹爪时序头与接触状态机
- **动机**：最弱任务 Plug In Ethernet 17.7、Unlock 20.1、Open Pill Bottle 22.7、Zip Up 23.4 等均依赖夹爪开合时序与接触保持；Dex1 无触觉、只有 1 维开度，夹爪命令/实测差异与腕部视觉是唯一接触线索。TabTabTab 现场就遇到夹爪命令闭合但实测不动（硬件故障）与步骤完成后不推进的问题。
- **差异**：把夹爪动作从 32 维动作向量中的 2 维提升为独立事件预测任务：预测 close/open 事件时刻、夹持后保持、夹爪开度轨迹；从“命令 vs 实测开度差 + 腕部视觉光流 + EE 速度”推断接触状态 $c_t\in\{\text{free, approach, contact, grasped, slip, empty, wedge, released}\}$；在空抓/滑移/卡住时触发下一 chunk 的重抓/退让或阶段回退；对插接/解锁阶段加小幅度螺旋/之字柔顺微搜索（仅当进度停滞）。
- **技术可行性**：中高。可直接从已有 30Hz 轨迹挖掘空抓/滑移/闭合事件伪标签；规则反射层可先上线，无需新模型；柔顺微搜索的实现依赖 `control_space`（EE 空间更易做小位移搜索，joint 空间需 IK/雅可比，须先选定 control_space 做对照）。
- **所需资源**：现有数据；少量真实失败 episode（建议 50–100 条硬任务失败记录用于验证检测器与阈值）；接触检测器/头训练 1–3 GPU-day；无需触觉硬件。
- **落地步骤**：① 统计全部 32 任务的夹爪命令/实测统计与空抓率；② 提取事件标签与接触伪标签并训练轻量头，在 held-out episode 上评估空抓/滑移检测的 precision/recall；③ 实现阶段门控反射（只在 grasp/insert/place 阶段触发，带最大重试次数与回退）；④ 在 8 个接触密集任务上与基座做配对消融，再推广。
- **风险**：无触觉使滑移/卡住判别有歧义；反射阈值可能误触发导致动作抖动；柔顺搜索可能加剧碰撞。缓解：置信度门控；默认只做“重抓/重试/阶段回退”不做自由搜索；限制幅度/时长；保留基座动作作为主路径。

### I3（核心押注，RL 的正确落点）CriticRL：值函数/进度 Critic 引导的 chunk 选择与阶段终止
- **动机**：流匹配/扩散策略每次可生成多个候选动作 chunk，但只执行其中一个；多阶段任务的“何时进入下一阶段”和“哪个候选更可能成功”在纯模仿学习中无显式监督。RL 的价值函数/动作价值函数恰好是学习者，且只在测试时做选择/终止，工程风险可控。TabTabTab 将步骤完成检测从 17% 提到 90% 的部分，本质是阶段终止控制。
- **差异**：不训练端到端 RL 策略，而是训练一个与策略共享特征/同一 checkpoint 的轻量进度-价值头 $Q_\phi(s_t,a_{t:t+H})$ 与阶段完成头 $p_{\text{done}}$；离线用成功演示作正样本、时间打乱/动作扰动/错臂/冻结/错误夹爪时序等作负样本，并可用真实失败 rollout 校准；测试时 $K$ 个候选 chunk 由 Critic 排序选最优且带不确定性门控，同时用 $p_{\text{done}}$ 触发阶段切换/重规划。第二阶段可在校准条件满足时尝试 IQL/AWR（或仅对 2–3 个接触原语做阶段门控残差 RL）。
- **技术可行性**：中。基座若是 flow matching（WALL-OSS-0.5、MolmoAct2、FLUX 类）可低成本采 $K$ 个候选；Critic 头参数量小；难点是需要负样本分布与不确定性校准，且“同一模型”合规要求下 Critic 应作为同一 checkpoint 的共享头，不能变成按任务选择的模型集合。
- **所需资源**：现有演示 + 合成负样本；Critic 训练 1–3 GPU-day；若采样 $K=4$，动作专家解码开销约增至 $O(K)$（前缀编码可缓存）；补充真实失败数据 50–100 条更佳；评测需额外延迟预算（目标 p95 单次完整调用 ≤1s，缓存调用 ≤0.2s）。
- **落地步骤**：① 构造负样本并验证 Critic 在 held-out 上能区分正/负；② 离线评估候选选择相对随机候选的 oracle gap；③ 接入测试时重排与阶段终止，先固定阈值；④ 用真实失败/成功日志校准阈值与不确定性；⑤ 如收益稳定，再评估离线 IQL/AWR；端到端 RL 仅在 I1–I3 完成后按需启动。
- **风险**：Critic 分布外失效或“奖励黑客”；合成负样本与真实失败分布不匹配；多候选增加时延；阶段切换过早/过晚。缓解：不确定性门控 + 不确定时回退基座首样本；只在已有把握的 chunk 上重排；限制 $K$ 并批处理；阶段切换需满足最短持续时间约束。

### I4（数据基础）PhaseContact-Balanced 数据与规范化引擎
- **动机**：Episode 数量近似均衡但帧数差 6.2 倍（HangCup 1.80h vs ToolboxStorage 11.10h）；接触/夹爪事件是稀疏关键帧，自由空间运动帧占多数；TabTabTab 证明数据量平方根采样比均分任务更稳（小任务 epoch 5.65→3.18、大任务 0.85→1.23），且归一化错误会静默失败。
- **差异**：在任务级 sqrt 采样基础上增加**阶段/接触分层采样**（对 grasp、align、insert、release 等稀有阶段适度上采样，而非只按帧数），同时建立逐键鲁棒归一化、夹爪事件保留、动作平滑感知与相机键映射/增强规范。
- **技术可行性**：高，纯离线工程；不引入新数据。
- **所需资源**：离线处理 1–2 GPU-day，原始数据约 667GB 视频/需要 1–2TB 暂存；CPU 标签管线。
- **落地步骤**：① 统计全 32 任务逐 phase 帧占比与夹爪事件统计；② 实施任务级 sqrt + 阶段级 $(n_{\text{phase}})^{-\alpha}$ 采样（初值 $\alpha=0.5$），保留自由空间阶段下限防灾难性遗忘；③ 建立每维动作/状态归一化统计并验证反归一化误差 <1e-3；④ 做相机/背景/光照增强与评测相机键名映射测试；⑤ 消融数据策略。
- **风险**：稀有阶段上采样过强导致过拟合或阶段先验破坏；颜色/背景增强改变接触外观；错误归一化静默破坏策略。缓解：设采样上限与自由空间配额；几何一致性增强优先（裁切/背景替换需谨慎）；持续监控每阶段 loss 与成功率。

### I5（模型/感知支撑）StereoAnchor：立体几何锚定与相机鲁棒增强
- **动机**：官方观测有两路头部相机（数据集名 `head_stereo_left/right`）和两路腕部相机，具有立体/多视角几何信息；泛化五类中“位置、背景、干扰物、未见物品”都要求 3D 定位与抗外观变化；TabTabTab 实测换相机/FOV 策略近乎不可用，约一半 sim-to-real 表征差距来自相机位置。
- **差异**：在 VLA 视觉编码中显式加入左右头相机的立体/相对几何 token（有标定用深度/视差，无标定用双目自监督或相对位置编码作为回退）、腕部局部裁切/夹持区域 token，并在训练中做相机位姿/FOV/背景/干扰物增强；让双臂相对位姿预测共享 3D 锚点。该模块是 I1/I2 的感知底座，不单独追求大而全的 3D 世界模型。
- **技术可行性**：中。`meta/info.json` 含 `camera_params`；但评测机器人相机外参/FOV 可能与数据不完全一致，需验证可用性；若立体标定不可靠，退化为双目作为两个独立视角 + 相对几何辅助损失。
- **所需资源**：现有 4 路视频；质量较好的 3D/几何编码器或轻量深度/视差头；训练增加约 10–30% 视觉侧计算；额外数据增强 1–2 GPU-day。
- **落地步骤**：① 核查 32 数据集 `camera_params` 与评测相机一致性，建立键名/分辨率/内参映射；② 选择轻量 stereo/几何 token 方案并与纯 VLM 基线对照；③ 加入结构保持的相机/背景增强；④ 在位置/背景/未见物品泛化上做消融。
- **风险**：仿真/数据相机参数与评测不一致；立体匹配在透明/反光/小物体上失败；视觉改造拖慢推理。缓解：保留原始 RGB 视觉通路并联；用相对几何 + 增强而非硬深度；严格控制额外时延。

### I6（工程必需）FleetServ：多机器人多端口协同推理与动作异常守护
- **动机**：README 要求 $N$ 个连续端口、并发独立 episode、reset 隔离；所有调用时延、时延波动与动作统计规律都会被记录并可能随成绩公示；TabTabTab 在 8 机器人并发时使用 24 GPU 与约 1s/次调用、并用“计划 32 步/每次服务 16 步”减少等待。
- **差异**：一个共享后端服务所有端口，按端口/回合维护独立 session（观察历史、阶段状态、候选计划缓存、Critic 特征、动作直方图）；实现请求批处理/候选批处理、计划缓存（$T_a=16$，内部规划 32 步，隔次重算并做阶段检查）、截止时间调度与超时回退；动作守护对 jerk/离群/夹爪突变做检测并保守回退到上一个合法 chunk，不输出随机零动作。
- **技术可行性**：高；纯系统工程，可与模型开发并行。
- **所需资源**：开发 2–4 周；评测服务参考 TabTabTab：8 机器人 ×(2 策略 + 1 orchestrator) H20 级别；我们轻量 phase/critic 可省独立 orchestrator GPU，目标 N×2 GPU 或等效批处理；需外部可达的连续 N 端口。
- **落地步骤**：① 用官方 `example/run_server.py`/`run_client.py` 打通单端口，再验证 N 端口并发与 reset 隔离；② 加入 per-port session 字典与互斥/异步调度；③ 加入计划缓存与截止时间；④ 加入延迟/动作遥测、异常回退与故障记录；⑤ 压力测试 N=8 并发与慢请求。
- **风险**：跨端口状态泄漏；并发下时延抖动或排队；缓存计划与新观测不一致；超时回退导致动作不连续。缓解：session 显式 key 与单测；每个 episode `reset` 清空全部缓存；缓存只在阶段完成概率低时复用；超时回退用最后合法动作并记录。

### I7（后置备选，暂缓）阶段门控残差 RL 接触原语
- **动机**：若 I2/I3 证明剩余误差主要是插入/解锁等连续接触控制，可在 3 个最难原语（Plug In Ethernet、Unlock、Open Pill Bottle/Zip Up）用有界残差 RL 改善柔顺/对准。
- **差异**：残差策略只输出小幅修正（例如 EE 空间 ±2cm/±5°以内），以冻结的 VLA/WAM 为主策略；先在经真实数据校准的仿真中训练 SAC/PPO（域随机化 + Unitree 滤波/IK 约束），再以少量真机数据微调；不是端到端 RL。
- **技术可行性**：中低。TabTabTab 表明未校准仿真迁移差，需真实数据与精确奖励；收益可能只影响少数任务（对 32 任务总分贡献有限）。
- **所需资源**：仿真/数字孪生搭建、1–2 周工程；真机 100+ 次原语尝试；GPU 训练与评测资源；明显高于 I1–I3。
- **落地步骤**：仅在 I1–I3 达标且错误分析显示接触残差为主因时启动；先单任务离线回放验证，再做真机小样本试验；设严格安全边界。
- **风险**：sim-to-real 失败、奖励投机、硬件磨损/安全、拖慢主进度。**默认决策：本轮不启动，写入备选清单待数据触发。**

## 6. C3-VLA 形式化定义（供后续轮次持续深化）

### 6.1 策略与阶段/接触变量

- 观测：$o_t=(I^{hl}_t,I^{hr}_t,I^{wl}_t,I^{wr}_t,s_t,\ell)$，其中 $\ell$ 为 episode 任务语言，$s_t$ 为所选本体状态（双臂关节、夹爪开度、EE 位姿、lower_body 等）。
- 共享阶段文法：$z_t\in\{1,\ldots,K\}$（K≈8–10；由任务步骤文本+轨迹事件弱监督得到），阶段提示空间句为 $u(z_t)$；阶段由策略内部预测，不依赖评测端提供子任务文本。
- 角色/协同变量：$m_t=(m^L_t,m^R_t)\in\{0,1\}^2$（谁固定、谁操作、是否同步），相对位姿 $\Delta_t=(T^L_t)^{-1}T^R_t\in SE(3)$。
- 接触/夹爪变量：夹爪命令 $a^g_t\in\mathbb{R}^2$，实测 $g_t\in\mathbb{R}^2$，接触状态 $c_t\in\{1,\ldots,C\}$，夹爪事件 $e_t\in\{0,1\}^{2\times\{close,open\}}$。
- 策略一次输出 $T_a$ 步动作 chunk：$a_{t:t+T_a}=\pi_\theta(o_t,\ell,z_t,m_t)$；目标联合分布用基座原生流匹配/扩散损失拟合，附加辅助头。

### 6.2 动作与双臂协同参数化

- 控制空间二选一：`joint` 时 $a^{arm}_t\in\mathbb{R}^{14}$（左右各 7 关节）；`ee` 时 $a^{arm}_t\in\mathbb{R}^{12}$（左右各 6D 位姿）。两种模式均输出 $a^g_t\in\mathbb{R}^2$ 与安全 `pivot` 恒值（从全部演示统计得到；见产物区）。
- 协同辅助损失不强行改写主输出：默认保留左右独立动作输出，同时用辅助头从共享 hidden state 预测 $\hat m_t$、$\hat \Delta_t$、$\hat z_t$；若消融证明相对参数化更优，再切换为“共享锚点 + 相对位姿”参数化（双臂共享中间目标，单臂任务由角色掩码关闭）。
- 阶段门控的接触动作只在阶段 $z_t\in\{\text{grasp},\text{align},\text{insert/place}\}$ 时才允许触发夹爪重试/微搜索，避免自由运动阶段被扰动。

### 6.3 目标函数

$$\mathcal{L} = \lambda_{act}\mathcal{L}_{act} + \lambda_{z}\mathcal{L}_{CE}(z_t,\hat z_t) + \lambda_{m}\mathcal{L}_{BCE}(m_t,\hat m_t) + \lambda_{\Delta}\|\Delta_t-\hat\Delta_t\|^2 + \lambda_{g}\mathcal{L}_{grip} + \lambda_{c}\mathcal{L}_{CE}(c_t,\hat c_t) + \lambda_{Q}\mathcal{L}_{critic} + \lambda_{jerk}\mathcal{L}_{jerk}$$

其中 $\mathcal{L}_{act}$ 使用所选基座的原生损失（flow matching 时为速度场回归 / 连续动作专家损失；joint 或 ee 对应相应动作键），$\mathcal{L}_{grip}$ 为夹爪事件 BCE + 掩码后的夹爪位置回归，$\mathcal{L}_{jerk}$ 为预测轨迹的离散加加速度惩罚（权重小，且需验证不与 Unitree 平滑滤波重复造成延迟）。

### 6.4 Critic 与 RL 目标

- 第一阶段（监督式进度/价值 Critic，稳定优先）：$Q_\phi(s_t,z_t,a_{t:t+H})$ 输出预期任务进度/成功分数；同时输出 $\hat p_{\text{done}}$、不确定性 $\hat\sigma$。训练数据：正样本=成功演示窗口；负样本=时间错配 chunk、加噪动作、左右臂交换、冻结 chunk、错误夹爪事件、可选真实失败 rollout。损失为成对排序 + 进度回归 + 阶段完成 BCE：

$$\mathcal{L}_{rank}=\max(0, \gamma - (Q(s,a^+) - Q(s,a^-))), \quad \mathcal{L}_{prog}=(Q(s,a)-y_{prog})^2, \quad \mathcal{L}_{done}=BCE(p_{done},\mathbf{1}[\text{阶段结束}])$$

- 测试时选候选与阶段控制：
$$a^*=\arg\max_{k\in\{1..K\}}\left[\min_{\text{unc}} Q_\phi(s_t,z_t,a^{(k)}) - \beta\hat\sigma_k\right], \qquad \text{if } \hat p_{\text{done}}>\tau_{\text{done}} \text{ and duration}\ge d_{\min}: z_t\leftarrow next(z_t) \text{ 或重规划}$$
  当 Critic 不确定性超过阈值、候选得分低于保守门限或动作异常时回退基座首样本/上一合法 chunk。
- 第二阶段（可选，离线 RL）：若 Critic 在 held-out 任务上稳定，可在 chunk 级定义代理奖励 $r_t=\alpha\Delta z_t+\beta\cdot\mathbf{1}_{success}$（真实成功标签在离线数据中已知，在线不可用），用 IQL/AWR 优化值函数与策略加权；只有在离线评估和无真机安全风险验证通过后才考虑。端到端 RL 不作为本轮主线。

### 6.5 接触反射与柔顺插入（规则优先，RL 可选）

- 从历史 $a^g_{\tau-1}$、$g_\tau$ 与腕部视觉光流计算空抓/滑移/卡住指标：若命令持续闭合但实测开度持续逼近闭合（无阻挡）且腕部物体目标未随夹爪移动 → 判空抓；若夹持后命令不变而实测开度变化/腕部目标滑移 → 判滑移；若命令与实测持续大偏差 → 判卡住；在下一 chunk 边界触发“微退-重抓/阶段回退”。
- 插接停滞（EE 位移/阶段进度低于阈值超过 $T_{stall}$）时，在 `insert/align` 阶段对 EE 目标叠加有界螺旋/之字小扰动（幅度与频率需按任务整定，且不得持续超过冷却时间），一旦 Critic 进度回升即关闭；joint 模式下需通过 IK/雅可比或改选 ee 模式实现。

### 6.6 单模型合规性

- 全部 32 任务共用同一基座权重与同一组共享辅助头/Critic 头；任务差异只通过 `observation.language` 与阶段/角色条件输入；不训练任务专用网络、不做任务 ID 路由的多模型混合、不在评测端运行额外大模型；$K$ 候选来自**同一模型**不同噪声样本，不是多模型集成。若 Critic/phase 头无法与基座共训，须先向主办方确认辅助组件口径，最保守做法是全部蒸进同一 checkpoint。

## 7. 核心假设、指标与停止规则（可证伪）

| 编号 | 假设 | 主要指标 | 停止/回退规则 |
|---|---|---|---|
| H1 | 显式阶段-角色协同头优于“仅加子任务提示”的基座 | 6 任务 pilot 的 macro success、阶段完成率；32 任务消融 | pilot <+1pp 或阶段预测 held-out 准确率 <70% 时剪掉显式头，仅保留提示 |
| H2 | Dex1 接触状态机+夹爪事件头减少空抓/滑移并提升接触任务 | 空抓率、滑移检测 F1、插接/抓取阶段成功率 | 检测 F1<0.6 或误触发导致成功率下降则只保留夹爪事件头 |
| H3 | Critic 重排候选与阶段终止优于随机/首样本 | 候选选择相对 oracle 的 gap、成功任务数、阶段完成检测 acc/latency | 相对随机候选无增益或时延超预算（p95 完整调用 >1.5s）则回退首样本 |
| H4 | 阶段均衡采样提升接触任务且不损伤自由运动 | 各阶段 loss/成功率、32 任务 macro success | 总体下降 >1pp 或自由运动失败增加则降低 $\alpha$ 或回退 sqrt(task) |
| H5 | FleetServ 在 N 并发下无状态泄漏且满足时延/动作规范 | p95/p99 时延、超时率、动作异常率、端口隔离测试 | 任一端口串话/状态泄漏即阻断上线；p95 超预算先降级为独立进程 |

**当前最大风险**：I1/I3 的显式阶段/Critic 结构在强 4B 级 VLA/WAM 上可能没有超过基座隐式能力的增量，或阶段弱标签噪声导致负迁移；因此本轮不先投入 3 周全量训练，而是先做标签质量审计与 6 任务 pilot，按上表 gate 决定是否扩展。其次是官方只允许单模型与 320 episode 噪声大，任何小于 ~1–2pp 的消融差异都不应作为架构决策依据。

## 8. 风险表（本轮方案层面）

| 风险 | 概率 | 影响 | 缓解/触发器 |
|---|---|---|---|
| 阶段/接触伪标签噪声导致辅助监督无益或负迁移 | 高 | 中高 | 抽查 96 条 episode；弱权重、置信度过滤；pilot 先验证；回退仅保留语言子任务提示 |
| Critic 分布外/奖励黑客，选到看似高价值实则失败动作 | 高 | 高 | 合成负样本+真实失败校准；不确定性门控；不确定回退首样本；只做候选选择不做自由优化 |
| 多候选/辅助头使时延超 180s 预算或触发时延异常审查 | 中 | 高 | 缓存计划、K≤4、共享 backbone、批处理、目标 p95≤1s；异常即降级 |
| 单模型规则对 Critic/orchestrator 口径的解释风险 | 中 | 高 | 全部纳入同一 checkpoint；不按任务路由；必要时书面确认；保留纯单模型回退 |
| 相机/FOV/机器人间差异导致策略在评测真机退化 | 高 | 高 | 键名/内参审计；相机鲁棒增强；至少两套相机验证；保留原始 RGB 直通 |
| 仿真/RL 迁移失败（若误启动 I7） | 高 | 中 | I7 默认不做；只做阶段门控小残差 + 真实微调；严格预算/安全边界 |
| 数据/算力/时间不足，全量重训拖期 | 中 | 中 | 先用开放基座+LoRA/辅助头；复用官方数据；TabTabTab 21 天全量训练仅作上限参考 |
| 官方榜噪声大导致误判改进 | 中 | 中 | 内部重复配对评测；≥100 episodes/任务级决策；关注多任务均值；不追 1–2pp |
| 夹爪/相机等硬件故障被误判为策略失败 | 中 | 中 | 对照命令-实测夹爪开度监控、动作异常日志、现场故障记录（TabTabTab 经验） |

## 9. 本轮结论与最值得押注的一句话

- 本轮审计确认：官方榜已进入“约 30% 的广谱瓶颈期”，前三名差距在统计噪声内；瓶颈不是某一项任务或单纯长程，而是 32 项真实任务共享的**阶段协调、夹爪接触时序与可部署可靠性**；数据集/接口提供了做显式结构与轻量 RL Critic 的全部必要条件，但仿真端到端 RL 与任务专用多模型应剪掉。
- **最值得押注的一句话：把“阶段-角色双臂协同 + Dex1 接触状态机 + 值函数 Critic 引导的 chunk 选择/阶段终止”作为同一个单模型的共享核心（C3-VLA），用 6 任务 pilot 先证伪 H1–H3，再扩展到全部 32 任务。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · 第 1 轮设计产物（C3-VLA：协同–接触–评论家单模型框架）

> 检索日期：2026-12-31。**状态声明**：本区是设计方案、数据审计与可执行实验计划；本轮未训练模型、未跑真机/官方评测，所有提升幅度均为待验证假设，不是已获得结果。已核实的事实与来源见想法区及文末链接。

## 0. 总体架构与合规边界

```
Evaluator: N robots, ports 8765..8765+N-1
  obs (selected via obs_delta_indices; 4 cams + language + proprio)
        │
        ▼
FleetServ 共享/隔离后端（per-port session：history, phase, cache, telemetry）
        │  reset(port) 清空 session
        ▼
视觉/语言编码器（VLA 或 WAM 基座；可选 stereo/腕部几何 token）
        │  shared hidden state H_t
        ├── Action head（flow matching / diffusion；T_a=16）──► K 个候选 chunk
        ├── Phase/Role head：z_t, m_t, p_done
        ├── Relative-pose head：Δ_t = (T_L)^{-1} T_R
        ├── Gripper/Contact head：事件 e_t, 接触状态 c_t
        └── Critic head：Q_φ, uncertainty σ
        ▼
Critic 重排 → 阶段门控 → 接触反射 → 动作规范守护 → 选出 1 个 chunk
        │
        ▼
返回 action.*（arm + gripper + 安全 pivot）+ meta.token
```

- **单模型合规**：全部 32 任务共用同一基座权重与同一组共享头；条件输入只有 `observation.language` 与观测/历史；不做任务 ID 路由、不做任务专用权重集合、不在评测时调用外部 LLM/VLM。$K$ 候选是**同一模型**的不同 flow/noise 样本，不是多模型集成。
- **辅助头归属**：Phase/Role/Contact/Critic 头与基座联合训练或蒸馏进同一 checkpoint；若因工程实现需要独立进程，则导出为单权重加载路径并在提交说明中确认主办方口径。
- **保守回退路径**：任何新模块未通过消融 gate 时，可退回“基座 + 子任务提示 + FleetServ + 动作守护”，仍保持完整提交能力。

## 1. 算法伪代码

### 算法 1：数据审计、伪标签与数据构造（离线）

```
输入: 32 个 G1_Dex1_* 数据集 (33,276 episodes / 18,282,246 frames / 30fps)
输出: phase/contact/event 伪标签, 训练样本权重, 归一化统计, 负样本池

1  task_stat[t] ← 统计 episodes/frames/actions/gripper/pivot (全部32任务)
2  key_map ← {head_stereo_left→cam_left_high, head_stereo_right→cam_right_high,
              wrist_left→cam_left_wrist, wrist_right→cam_right_wrist}
3  for each episode:
4      ee_L, ee_R, g_cmd_L, g_cmd_R, g_obs_L, g_obs_R ← extract(action, state)
5      【夹爪事件】在 g_cmd 上检测 close/open onset，标记事件时刻与保持段
6      【阶段分段】基于 phase 模板 + 夹爪事件 + EE 轨迹变点（速度/加速度/高度变化）
7                  + 腕部视觉目标运动，切分为共享阶段 z∈{reach,grasp,transport,
                     align/fixture,insert/place,release,retreat,recover}
8      【接触伪标签】
9          empty_grasp: 闭合命令达到闭合极限而实测开度低于阈值（无阻挡）
10         grasped:     闭合命令下实测开度停滞在阈值以上（有阻挡）
11         slip:        闭合命令近似不变而实测开度增大，或腕部目标相对夹爪滑移
12         wedge:       |g_cmd - g_obs| 持续大于阈值超过 k 帧
13         其他: free/approach/contact/released 按事件与阶段规则标注
14  人工/VLM 抽查 32×3=96 条 episode 的 phase/contact 标签，估计错误率
15  若错误率 > 10%：合并易混阶段、降低辅助损失权重或只保留高置信标签
16
17  【采样权重】
18  p_task(t) ∝ sqrt(n_frames(t))                    # 对照 TabTabTab sqrt 采样
19  p_phase(t,p) ∝ max(n_frame(t,p),1)^(-α) / Z     # 初值 α=0.3~0.5，设 minimum floor
20  对稀有接触阶段设最大上采样倍数（初值 4×），保留自由运动阶段下限
21
22  【归一化】
23  对每个动作/状态键分别计算 train 集 q01/q99 与均值方差；夹爪单独归一化
24  pivot 逐维从全 32 任务统计：当前3任务抽查显示 vx,vy,angle_z≈0, pivot_4≈0.15,
25       height≈0.73 且近似恒定 → 输出恒值安全 pivot；全部32任务复核后再冻结
26
27  【负样本池】
28  每个 (s_t, a_{t:t+H}^+) 构造:
29      (a) 时间错配：同 episode 间隔 ≥ Δ 的 chunk
30      (b) 动作高斯噪声：σ_normalized ∈ {0.05, 0.1, 0.2, 0.3}
31      (c) 左右臂动作交换；夹爪提前/延后 ±k 帧闭合；
32      (d) 冻结 chunk（重复末帧）；错阶段 chunk（跨 phase 取动作）
33      (e) 可选：真实 rollout 失败片段（若获得）
34  return 伪标签、权重、归一化统计、负样本池
```

### 算法 2：C3-VLA 主模型训练

```
输入: 基座 π_θ0 (WALL-OSS-0.5 / MolmoAct2 / DreamZero 选型), 标注数据, 权重
输出: 联合模型 π_θ (含 phase/role/relpose/gripper/contact heads)

1  repeat:
2      sample task t ~ p_task(t); episode e ~ D_t
3      sample window [t0, t0+H) with phase-balanced weight;
4      a_chunk, obs, language, z, m, Δ, e_event, c ← batch
5      H = Encode(obs, language)                     # 可用 LoRA/冻结策略
6      a_hat = ActionHead(H, z, m)                  # baseline native loss
7      L_act = FlowMatchingLoss(a_hat, a_chunk)      # 或基座原生动作损失
8      L_z = CE(PhaseHead(H), z); L_m = BCE(RoleHead(H), m)
9      L_Δ = RobustLoss(RelPoseHead(H), Δ)
10     L_g = BCE(GripEventHead(H), e_event) + MaskedL1(GripTrajHead(H), a_g)
11     L_c = CE(ContactHead(H), c) with confidence mask
12     L_jerk = JerkPenalty(a_hat)
13     L = λ_act L_act + λ_z L_z + λ_m L_m + λ_Δ L_Δ + λ_g L_g + λ_c L_c + λ_jerk L_jerk
14     update θ (shared heads; base 可选全参/LoRA)
15  return π_θ
```

### 算法 3：Critic（第一阶段监督式价值/进度评论家）

```
输入: 训练好的/联合训练的 shared encoder, 正样本 D+, 负样本 D-, 阶段完成标签
输出: Q_φ(s,z,chunk), p_done_φ, uncertainty σ

1  for each batch (s, z, a+, a-, y_prog, phase_end):
2      Q+ ← Critic(H, z, a+); Q- ← Critic(H, z, a-)
3      L_rank = max(0, margin - (Q+ - Q-))
4      L_prog = Huber(Q+ - y_prog) + Huber(Q- - 0)   # 或用相对进度标签
5      p_done ← PhaseDoneHead(H)
6      L_done = BCE(p_done, phase_end)
7      L = L_rank + η_prog L_prog + η_done L_done
8      update φ（encoder 可冻结）
9  held-out 验证: 正负排序 AUC、进度回归 MAE、calibration、p_done Brier
10 校准 τ_done / Q 阈值 / 不确定度阈值；保存负样本与失败案例集
```

### 算法 4：在线推理与舰队服务

```
初始化: 对每个端口 p∈{8765..8765+N-1} 创建独立 session[p]
        session[p] = {history, phase_state, cache_plan, last_valid_chunk, telemetry}

reset(port):
    session[port] ← 清空全部状态；phase ← initial(language)；cache ← None

get_action(obs, port):
    token 校验(meta.token == metadata.token) → 失败则返回格式合法错误处理
    append obs to session[port].history（按 obs_delta_indices 解释）
    H ← Encode(obs, language)                         # 若使用 cache 可跳过
    z, m, p_done, c, contact_conf ← shared heads(H)
    if session[port].cache 存在 and not phase_trigger and not stall_trigger:
        chunk ← pop_next_half(cache)                  # 轻量检查后直接返回
    else:
        candidates ← [ActionHead(H, z, m, noise_i) for i in 1..K]   # 同一模型
        scores ← Critic(H, z, candidates) + uncertainty penalty
        if max_score < Q_min or σ > σ_max: candidates ← [candidate_0]
        chosen ← argmax(scores)
        cache ← chosen 的 32 步计划；取前 16 步返回
    chunk ← ContactReflex(chunk, history, c, z)       # 仅接触阶段、有限振幅
    chunk ← ActionGuard(chunk)                        # jerk/范围/形状/NaN 检查
    update phase if p_done > τ_done and phase_duration ≥ d_min
    log latency, candidate count, cache_hit, p_done, contact_state, action_stats
    return {"meta.token": token, arm actions T_a×7 或 T_a×6, grippers T_a×1,
            pivot: neutral_pivot, ...}
```

### 算法 5：Dex1 接触反射（规则优先；阈值由数据整定）

```
输入: 当前测量夹爪 g_obs[2], 历史命令 g_cmd[2]; 腕部视觉特征; 当前阶段 z
输出: 修改后的 gripper 子命令 / 触发重规划或阶段回退

1  residual_LR = |g_cmd - g_obs| 的滑动统计；close_cmd ⇔ g_cmd 朝闭合端移动
2  empty_grasp ⇔ close_cmd 持续 T_e 帧且 g_obs 继续逼近关闭极限（无阻挡）
3  slip ⇔ 之前已 grasped，闭合命令近似不变但 g_obs 增大 / 腕部目标光流相对夹爪滑移
4  wedge ⇔ residual_LR > θ_w 持续 T_w 帧
5  if 检测到 empty_grasp 或 slip，且 z ∈ {grasp, align/fixture}:
6      下一 chunk 触发 micro-retreat + 重闭合；累计重试 ≥ R_max 则阶段回退
7  if z ∈ {insert/place} 且 EE 位移/ Critic 进度低于阈值超过 T_stall:
8      在 EE 目标叠加有界螺旋/之字微搜索（幅度/频率按任务整定）
9      若 Critic 进度恢复或超时 T_search → 立即关闭微搜索
10 所有修改限制在安全盒内，并写 telemetry；异常时回退基座动作
```

## 2. 关键公式与损失

### 2.1 观测/动作条件与阶段文法

- 观测：$o_t=(I^{high}_L,I^{high}_R,I^{wrist}_L,I^{wrist}_R,s_t,\ell)$；其中 $s_t$ 是策略所选的状态子集（建议初版：左右臂 7 关节、左右夹爪开度、左右 EE 6D 位姿、lower_body 15 维；是否加入全部本体状态以带宽/收益消融决定）。
- 共享阶段：$z_t\in\{1,\ldots,8\}$；阶段语言提示 $u_t=u(z_t)$；阶段由内部头预测，初值是官方任务步骤文本与夹爪/轨迹事件的弱标签。
- 双臂角色掩码：$m_t=(m^L_t,m^R_t)\in\{0,1\}^2$，对应 anchor/active 与 dual-sync 的软门控；预测 $ \hat m_t=\sigma(h_m(H_t))$。
- 相对位姿：$\Delta_t=(T^L_t)^{-1}T^R_t$（$T^L_t,T^R_t$ 来自 EE 位姿；joint 模式下可用 FK 得到辅助目标）。辅助头预测 $\hat\Delta_t$，不强制改写主动作参数化；参数化切换由消融 A1 决定。
- 夹爪事件：$e_t=(e^{\text{close}}_t,e^{\text{open}}_t)\in\{0,1\}^2$，为 chunk 内事件 onset 序列；夹爪轨迹 $a^{g}_{t:t+T_a}\in\mathbb{R}^{T_a\times 2}$。
- 接触状态：$c_t\in\{free,approach,contact,grasped,slip,empty,wedge,released\}$，置信度掩码 $w^c_t$。

### 2.2 训练损失（记法见想法区 §6.3）

$$
\mathcal{L} =
\lambda_{act}\mathcal{L}_{act}
+\lambda_z \mathrm{CE}(z_t,\hat z_t)
+\lambda_m \mathrm{BCE}(m_t,\hat m_t)
+\lambda_\Delta \|\Delta_t-\hat\Delta_t\|_F^2
+\lambda_g\big[\mathrm{BCE}(e_t,\hat e_t)+\mathrm{MaskedL1}(a^g_t,\hat a^g_t)\big]
+\lambda_c w^c_t\mathrm{CE}(c_t,\hat c_t)
+\lambda_{jerk}\mathcal{L}_{jerk}.
$$

- $\mathcal{L}_{act}$：若基座为 flow matching，则为其原生的条件流匹配/速度场回归损失；若基座为离散动作或扩散模型，则用其原始损失。**不要为了加辅助头破坏基座预训练动作头**；先冻结/低学习率微调动作头。
- $\mathcal{L}_{jerk}$：对连续动作 chunk 的二阶差分惩罚（按维归一化），权重小；由于真机已有 Unitree 4-tap 平滑滤波器（0.4/0.3/0.2/0.1，约 1 帧延迟），需模拟该滤波器验证训练目标与执行轨迹一致，避免叠加过多平滑。
- Critic：
$$
\mathcal{L}_{rank}=\max(0,\gamma-(Q_\phi(s,z,a^+)-Q_\phi(s,z,a^-))),\quad
\mathcal{L}_{prog}=\mathrm{Huber}(Q_\phi(s,z,a^+)-y_{prog}),
$$
$$
\mathcal{L}_{critic}=\mathcal{L}_{rank}+\eta_{prog}\mathcal{L}_{prog}+\eta_{done}\mathrm{BCE}(p_{done},\mathbf{1}_{\text{phase end}}).
$$
- 备选离线 RL（仅在 Critic 稳定后评估）：对 chunk 级 transitions 定义代理奖励 $r_t=\alpha\Delta z_t+\beta\mathbf{1}_{success}$（仅离线数据可得），IQL 的 expectile 值函数与 Q 回归：
$$
\mathcal{L}_V=\mathbb{E}\big[L_2^\tau(Q_{\bar\phi}(s,a)-V_\psi(s))\big],\quad
\mathcal{L}_Q=\mathbb{E}\big[(r+\gamma V_\psi(s')-Q_\phi(s,a))^2\big],
$$
策略加权可选 AWR：$\mathcal{L}_\pi=-\mathbb{E}[\exp(\beta(Q_\phi(s,a)-V_\psi(s)))\log\pi_\theta(a|s)]$。不作为本轮必选路径；如果启用，必须在 held-out 任务和真实失败案例上验证，不可用仿真分数代替真机。

### 2.3 推理选择与阶段门控

$$
a^* = \arg\max_{k=1..K}\Big[\min\nolimits_{\text{unc}} Q_\phi(s_t,z_t,a^{(k)})-\beta\hat\sigma_k\Big],
\quad
\text{switch phase if } \hat p_{done}>\tau_{done}\ \wedge\ \text{duration}\ge d_{\min}.
$$

- 默认 $K=4$（消融 $K\in\{1,2,4,8\}$）；同一模型，不同初始噪声/采样种子。
- 若 $\max_k$ 分数低于 $Q_{\min}$ 或估计不确定度超阈值，回退候选 0（基座首样本）；只在 $\hat p_{done}$ 高置信且不处于安全关键动作时切换阶段。
- `action_chunk_size` 初值 16；内部可规划 32 步并缓存后半段（服务层每次仅返回 16 步，下一次优先轻量检查后消费缓存），该策略与接口 $T_a$ 定义兼容；需要消融 10/16/32。

## 3. 数据与标签工程（本轮已核实的数字）

### 3.1 已核实数据画像

| 项目 | 数值/说明 | 来源 |
|---|---|---|
| 任务/数据集 | 32 项；HF 集合 32 个 `G1_Dex1_*` 数据集（2026-10-14 更新） | Hugging Face 集合 / `meta/info.json`（2026-12-31 读取） |
| Episode 总量 | 33,276（官方页面取整 32,000） | 各数据集 `meta/info.json` 汇总 |
| 帧/时长 | 18,282,246 帧；30 fps；169.28 小时（官方页面 169h） | 同上 |
| 视频/相机 | 4 路 [480,640,3]：`head_stereo_left/right`、`wrist_left/right`；fps=30 | `G1_Dex1_HangCup/meta/info.json` |
| Episode 分布 | 多数任务 970–1,069 条；`ColorArrangement` 1,533 条（异常高） | 逐数据集 info 汇总 |
| 帧数极端 | 最少 `HangCup` 1,043 集/1.80h；最多 `ToolboxStorage` 1,064 集/11.10h；差 6.2× | 同上 |
| 其他长任务 | StorePaddle 9.93h；SpellRobot 8.81h；PackPhone 8.23h；FoldTowel 7.54h | 同上 |
| 其他短任务 | StackBowls 2.74h；OrganizeBookshelf 2.93h；DisconnectEthernet 3.00h | 同上 |
| 夹爪范围 | 动作约 0–4.5；观测开度约 0–4.8；需单独归一化 | `G1_Dex1_HangCup/meta/stats.json` |
| pivot 抽查 | `vx,vy,pivot_3,pivot_5≈0`；`pivot_4≈0.15`、`height≈0.73` 近似恒定；`angle_z` 偶发 ±0.8（std≈0.004–0.008） | HangCup/Unlock/ToolboxStorage 的 `stats.json` 抽查 |
| 官方榜快照 | 8 个 generalist 模型；Top1 MolmoAct2 29.7%、Top2 WALL-OSS-0.5 28.5%、Top3 DreamZero 27.9%；步骤分与成功率高度共线 | `https://unibot.unitree.com/leaderboard_data.json`（2026-12-31 读取） |

- **动作键对应**：`action.left_arm`/`right_arm`（7 关节，joint 模式）、`action.left_ee_pose_gripper_base`/`right_...`（6D，ee 模式）、`action.left_gripper`/`right_gripper`（1D）、`action.pivot`（7D，shared）。训练可用数据集中更丰富的动作监督，但提交 `get_action` 只需返回接口要求键，且形状首维必须是 $T_a$。
- **观测键映射**：训练数据 `observation.images.head_stereo_left/right` → 评测 `observation.images.cam_left_high/right_high`；`wrist_left/right` → `cam_left_wrist`/`cam_right_wrist`。状态键在 README 目录中给出了可用子集（左右臂、左右夹爪、左右 EE 位姿、lower_body、language、4 路图像）；`obs_delta_indices` 只能声明这些实际可发的键。数据集里的额外状态（torso/d435 等）不假设评测发送，除非 README 目录包含。
- **数据划分与防泄漏**：按 episode 划分训练/验证；若做任务级 leave-one-task-out 评估，需确保阶段标签/归一化统计只用训练任务；可做 held-out episode 与 held-out 任务两种验证（后者只作为泛化诊断，不替代官方 32 任务评测）。

### 3.2 阶段/接触伪标签明细与质控

1. **阶段模板库**：为 8 个共享阶段定义跨任务语义（reach / pre-shape-grasp / lift-transport / bimanual-align-fixture / insert-place-pour / release / retreat / recover）；由任务步骤文本、夹爪事件和 EE 轨迹变点生成候选分段。
2. **事件触发**：夹爪命令/状态的闭合/打开 onset、EE 高度变化（lift）、双臂距离变化、腕部目标是否随夹爪运动；滑动窗口变点检测需按任务速度归一化。
3. **人工质控**：抽 32 个任务×3 条 episode（96 条）标注 phase 边界和 100 个夹爪事件；估计错误率与混淆矩阵；>10% 错误时合并阶段或降低 $\lambda_z,\lambda_c$。
4. **接触状态标签**：只需相对顺序与少量阈值，不声称是真值力标签；用命令-实测残差和腕部光流的一致性过滤高置信样本，置信度喂给损失权重 $w^c_t$。
5. **标签保存**：`{episode_id, frame_idx, phase_id, contact_id, gripper_event, confidence, source}`，可离线重建；禁止在评测时依赖这些标签。

### 3.3 采样、归一化与增强

- **任务采样**：$p(t)\propto\sqrt{n_{\text{frames}}(t)}$（参考 TabTabTab 对 32 任务的平方根采样；他们报告该策略使小任务 HangCup 到大任务 ToolboxStorage 的 epoch 差异从 6.6× 降到 2.6×，均在冷却前完成至少一个 epoch）。训练后记录每任务实际 epoch，防止小任务被饿死或大任务过拟合。
- **阶段采样**：初值 $\alpha=0.5$，权重 $w_p\propto n_p^{-\alpha}$，归一化后与任务权重相乘；稀有接触阶段最大放大 4×，自由运动阶段保留至少 20% 采样占比（参数可调）；消融 $\alpha\in\{0,0.5,1.0\}$。
- **归一化单元测试**：每个动作/状态键独立统计 q01/q99（或稳健 mean/std），反归一化误差 <1e-3；检查每个 chunk 所有维度在训练分布范围内、无 NaN/Inf；`pivot` 恒值须在反归一化后仍处于数据范围；夹爪命令/观测分别归一化，避免“动作 0–4.5 / 观测 0–4.8”错配。
- **增强**：背景替换/颜色抖动/干扰物 overlay/裁剪与轻度缩放（需保持腕部接触区域几何与夹爪可见性）；模拟相机 FOV 与位置偏移的轻度重投影（若标定可用）；不要做破坏腕部物体的强 MixUp；训练/验证用一致的键名映射。
- **动作平滑一致性**：仿真/离线回放时复现 Unitree 4-tap 加权滤波（[0.4,0.3,0.2,0.1]）与 IK 平滑惩罚，验证 choke 点（chunk 边界）轨迹；记录训练目标与执行动作的差异。真机部署时不额外叠加显著低通滤波（避免额外延迟），只对异常 jerk 做守护。

## 4. 接口与部署工程

### 4.1 政策接口实现要点（README，2026-12-31）

- `metadata` 示例结构（字段值需按最终模型与接口约定填写）：

```python
metadata = {
    "control_space": "joint",          # 或 "ee"，二者互斥且全局固定
    "obs_delta_indices": {
        "observation.language": [0],
        "observation.images.cam_left_high": [-2, -1, 0],     # 示例，按需选择
        "observation.images.cam_right_high": [-2, -1, 0],
        "observation.images.cam_left_wrist": [-2, -1, 0],
        "observation.images.cam_right_wrist": [-2, -1, 0],
        "observation.state.left_arm": [0],
        "observation.state.right_arm": [0],
        "observation.state.left_gripper": [-2, 0],
        "observation.state.right_gripper": [-2, 0],
        "observation.state.left_ee_pose_gripper_base": [0],
        "observation.state.right_ee_pose_gripper_base": [0],
        # ... 只声明基座实际使用且 README 目录允许的键
    },
    "image_resize": {"observation.images.cam_left_high": [240, 320]},  # 可选
    "action_chunk_size": 16,
    "token": os.environ["UNIBOT_SUBMISSION_TOKEN"],
}
```

- `get_action(obs)` 返回必须包含：`meta.token`（字符串）、左右夹爪 `(T_a,1)`、`pivot` `(T_a,7)`、以及所选 control_space 的双臂键（joint 为各 `(T_a,7)`；ee 为各 `(T_a,6)`）；dtype 为 `float32`；不得缺键或出现错误首维。`reset()` 清理 session 状态。`obs_delta_indices` 的每个偏移列表必须严格递增且 ≤0；`language` 必须 `[0]`；图像形状遵循 `image_resize`。
- 端口/进程：评测 $N$ 台机器人时，必须在 `8765..8765+N-1` 暴露恰好 $N$ 个可达端口；每端口独立完成交互。参考 `example/run_server.py` 与 `run_client.py` 本地自测；`UNIBOT_CONTROL_SPACE` 与 `metadata.control_space` 一致。
- 两种部署模式：① 每端口独立进程（隔离最好、显存 $N$ 份）；② 共享推理后端 + $N$ 个轻量端口转发（推荐，需请求调度与每端口状态隔离）。无论哪种，必须支持并发请求、超时、取消与 `reset` 隔离；session key = port（或 port+episode_id），不得把历史/Prompt 缓存串到另一端口。

### 4.2 FleetServ 运行细节

| 项目 | 设计 |
|---|---|
| 计划/缓存 | 完整策略生成 32 步计划；`action_chunk_size=16`；第二次请求默认先跑轻量 Phase/Contact/Critic 检查，再返回缓存后半；若 $p_{done}$ 高、检测到滑移/空抓或超时，则强制重算 |
| 并发调度 | 多端口请求在共享后端排队/批处理；候选 $K$ 也可批处理；优先级：截止时间 + stale session；记录每端口队列延迟 |
| 时延预算（建议目标，待实测） | 缓存响应 p95 ≤0.2s；完整生成 p95 ≤1.0s（参考 TabTabTab 8 机约 1s/次）；超时触发保守回退并增加日志；N 并发下不得出现一个端口饿死 |
| 超时/回退 | 返回最近一次合法的 16 步 chunk 的后半或基座首样本；不做随机动作；如果超时持续，降低候选数 $K\to1$ 或减少历史帧 |
| 动作守护 | 检查形状/dtype/NaN/Inf/范围/每步 jerk/夹爪命令突变；超阈值先重采样/夹取到安全范围，再回退上一合法 chunk；保留原始输出日志用于复盘 |
| 动作统计遥测 | 每步/每 chunk 记录均值/方差/反转率/jerk/夹爪命令-实测残差；对应 README 的时延与动作规律审查要求 |
| 夹爪故障监控 | 若命令闭合而实测开度长期不动/不逼近，标记硬件疑似故障（TabTabTab 的 Syringe 任务案例），输出日志供现场团队排查而非继续让策略空转 |
| 热启动/资源 | 服务启动后预热一次模型；固定端口绑定；评测期间保持进程存活；显存不足时优先共享后端而非每端口复制大模型 |
| 隔离自测 | 两个端口同时注入不同 language/图像，检查返回 chunk 与缓存无交叉；在每个 `reset` 后注入随机噪声历史，确认不影响新 episode |

### 4.3 评测端到端联调清单

1. 先跑通官方 `example/run_server.py + run_client.py`（`token verified`，无 `ACTION REJECTED`）。
2. 接入策略后逐键校验返回动作（含 `meta.token`、pivot、双臂/gripper 形状）。
3. 用官方观测 stub 验证 `obs_delta_indices` 缺失帧 padding、`image_resize` 方向（先 resize 为 `(w,h)`，输出 [h,w]）。
4. 验证 `control_space` 二选一：分别测 joint 与 ee 的解析/执行路径；不要在同一提交里混用返回键。
5. 多端口并发压测（含慢请求、断连重连、reset 并发）；记录 p50/p95/p99 时延与失败率。
6. 确认 `UNIBOT_SUBMISSION_TOKEN` 同时出现在 metadata 与每次 `meta.token`；日志脱敏，不打印 token。

## 5. 实验设计与消融计划

### 5.1 基线与对照（所有比较固定官方数据、观测键、相机与评测协议）

| 编号 | 方案 | 目的 |
|---|---|---|
| B0 | 开放基座（WALL-OSS-0.5 或 MolmoAct2 或 FLUX/WAM 同类）+ 整任务语言 | 最低合规基线 |
| B1 | 基座 + 官方/模板子任务提示（oracle 阶段序列） | 分离“提示收益”的上界；TabTabTab 报告 32 任务 Pi0.5：0.76/100 步内成功 31/100 vs 0.19/0/100（仅供参考，不是我们的结果） |
| B2 | 基座 + 学到的 Phase/Role head（无 oracle 阶段） | 检验自动阶段估计是否接近 B1 |
| B3 | B2 + DexContact 头与反射（I2） | 检验接触/夹爪模块增量 |
| B4 | B3 + Critic 重排与阶段终止（I3） | 检验 RL/值函数模块增量 |
| B5 | B4 + 数据采样/增强（I4/I5） | 检验数据底座 |
| 对照 | K=1 vs K=4 vs K=8；joint vs ee；chunk 10/16/32；无/有动作平滑 | 工程关键旋钮 |

- 基座选型理由（文献事实，不等于本轮实测）：WALL-OSS-0.5 4B 开源、流匹配、有真机微调结果；MolmoAct2 当前榜首但开放权重/推理速度需确认；DreamZero 14B WAM 7Hz、WAM 思路适合与视频预测对照。**第一轮不建议同时全量微调多套大模型**：先选一套开源权重 + LoRA/头微调做 pilot，节省资源。

### 5.2 主实验阶段与 gate

| 阶段 | 内容 | 成功标准（预注册） | 不通过时 |
|---|---|---|---|
| E0 数据/接口审计 | 全 32 任务 pivot/夹爪/时长统计；键映射；run_server/run_client；N=8 空载延迟 | 统计无 NaN；接口 100% 通过校验；latency 基线记录 | 先修管线，不训练 |
| E1 6 任务 pilot（Plug In Ethernet, Unlock, Zip Up, Arrange Test Tubes, Open Pill Bottle, Hang the Cup） | B0/B1/B2/B3/B4 消融；优先小规模/冻结骨干 | 相对 B1：完整方案 macro success ≥ +3pp 且至少 3/6 任务提升；或阶段/接触诊断显著改善且无害 | 归因到具体模块，回退未通过模块；不扩 32 任务 |
| E2 32 任务扩展 | 通过 E1 的模块在全部 32 任务训练/微调 | 相对 B0 macro success 提升 ≥3pp 且无任务显著退化；p95 时延在预算内 | 仅保留有效模块；准备保守提交 |
| E3 泛化压测 | 5 类泛化分别报告；相机/背景/人为干扰子集 | 各泛化子集不低于基线，且总体提升 | 增加增强/调整阶段条件；暂停新模块 |
| E4 官方/完整评测 | 32 任务×10 次，多轮重复；记录动作/时延审计 | 官方成功率和步骤分均优于基线；接口/动作异常率达标；无状态泄漏 | 回退保守版本并定位 |

- **样本量警示**：TabTabTab 给出的测量噪声表（不同 episode 数可分辨的最小差距）：20→25.8pp、50→16.3、100→11.5、200→8.2、400→5.8（针对其单任务场景；仅作量级参考）。官方 32×10=320 试次在 p≈0.3 时二项标准误约 2.6pp、95% CI 约 ±5pp（近似，任务间相关会改变有效样本量）；Top1/2/3 差距 1.2/1.8pp 不可靠。任何 pilot 若每任务只有几十次，只能看大效应（>15pp）；否则应聚合多任务或做配对重复。报告均值时同时给出 Wilson/bootstrap 置信区间与逐任务配对差值。

### 5.3 消融矩阵（建议按此顺序跑，控制变量）

| ID | 变更 | 主要观测指标 | 判定 |
|---|---|---|---|
| A1 | +Phase/Role/RelPose 辅助头（无 Critic） | 阶段完成率、macro success、phase 迁移准确率 | 对应 H1 |
| A2 | 仅替换为 oracle phase prompt | 上限/对标 B1 | 判断 phase 估计是否足够好 |
| A3 | +GripperEvent/Contact head（无反射） | 夹爪事件 F1、接触状态 F1、抓取成功率 | 判断表征是否学到 |
| A4 | A3 + 接触反射（重试/回退） | 空抓率、滑移后恢复率、hard-task success | 对应 H2 |
| A5 | +Phase-balanced 采样 + 归一化修复 | 每阶段 loss、接触任务成功率、总体回归 | 对应 H4 |
| A6 | +Critic rerank（K=4），无 phase termination | 相对首样本的选中率/oracle gap、成功任务数、延迟 | 对应 H3 |
| A7 | +Critic/PhaseDone 阶段终止 | 步骤完成检测 F1/延迟、stall 时间、成功率 | 对应 H3 |
| A8 | +Stereo/几何 token 与相机增强（如采用） | 位置/背景/未见物品泛化子集 | 对应 I5 |
| A9 | +柔顺微搜索（仅 insert/align 阶段） | PlugEthernet/Unlock/插接成功率、异常动作率 | 风险门控 |
| A10 | 工程旋钮：joint vs ee；T_a=10/16/32；缓存 32/服务 16；K=1/2/4/8 | 成功率-延迟 Pareto | 选最终配置 |

- **诊断指标定义（建议）**：
  - `empty_grasp_rate`：闭合命令无阻挡事件数 / 总抓取尝试数；
  - `slip_recovery_rate`：检测到滑移后 2 个 chunk 内恢复目标运动或抓取成功的比例；
  - `phase_done_F1`：阶段结束预测与伪标签/人工标注的 F1；同时报告提前切换与延迟切换的代价；
  - `candidate_oracle_gap`：K 候选里 Critic 所选成功率相对理想候选与随机/首候选的差距（离线或 held-out rollout）；
  - `latency_p95`：按端口统计 `get_action` 往返时延，区分 cache hit 与 full compute；
  - `action_anomaly_rate`：超范围/NaN/高 jerk/夹爪突变比例；
  - `episode_success_ci`：Wilson 区间与逐任务配对差异。

### 5.4 当前结果台账（本轮只填已核实事实；模型结果均为 TBD）

| 项目 | 当前数值/状态 | 备注 |
|---|---|---|
| 官方榜 Top1 成功率 | 29.7%（MolmoAct2），步骤分 39.0 | `leaderboard_data.json`，2026-12-31 |
| Top1–Top3 差 | 1.8pp（29.7/28.5/27.9） | 约在评测噪声内，不宜过度解读 |
| 32 任务均值范围 | 17.7%–30.3% | 全部任务都低，非单点问题 |
| 任务时长-成功率相关 | r≈0.04 | 长任务不等于低成功率 |
| 任务间模型 oracle 上界 | 34.0%（+4.3pp vs Top1） | 分模型组合且违反单模型规则，仅作上界 |
| 步骤分-成功率相关 | r=0.9977（模型内近似常数比） | 步骤分当前不是独立排序信号 |
| 数据集规模 | 33,276 episodes / 18,282,246 frames / 169.28h | 逐数据集 info 汇总；官方页面 32,000/169h |
| 帧数不均衡 | HangCup 1.80h vs ToolboxStorage 11.10h（6.2×） | 支持 phase/数据平衡采样 |
| pivot 使用 | 抽查 3 任务近似恒定 | 需全 32 任务复核后再冻结恒值 |
| 接口自测 | **TBD**（本轮未运行 run_server/run_client） | 下一轮第一步 |
| C3-VLA 训练/评测 | **TBD**（未训练、未评测） | 计划见 §5.2–5.3 |

## 6. 复杂度、资源与风险

### 6.1 计算/时延分析（符号化，待实测标定）

- 一次完整推理：视觉/语言编码 $T_{\text{enc}}$ + $K$ 个候选动作 chunk 解码 $K\cdot T_{\text{head}}$ + Critic/辅助头 $T_{\text{critic}}$（可与编码并行/共享特征）；单步控制 30Hz，$T_a=16$ 对应约 0.53s 动作跨度。
- 缓存策略下：完整调用每两回执行一次（或按阶段触发），中间请求只跑轻量 Phase/Contact/Critic 检查；设计目标完整调用 p95≤1.0s、缓存调用 p95≤0.2s；若 $K=4$ 导致超预算，按 $K\to2\to1$ 降级并记录。
- 多端口：显存主要被基座权重与每端口 KV/历史缓存占用；共享后端可减少权重副本，但需批处理与 session 隔离。若显存足够，独立进程优先保证隔离（README Approach 1）；否则共享推理+独立 session（Approach 2，推荐本方案）。
- 训练显存：4B 级 VLA 全参微调 + 优化器需要数十 GB 级；LoRA/冻结骨干 + 辅助头可显著降低。具体配置需按所选基座确认，不在本轮虚构数字。

### 6.2 资源预算（粗略量级；标注为估计）

| 阶段 | 资源估计 | 依据/备注 |
|---|---|---|
| 数据审计/伪标签/归一化 | 1–2 GPU-day + CPU 管线；数据约 667GB 视频需 1–2TB 暂存 | 33,276 集逐帧处理；标签生成以 CPU/轻量 GPU 为主 |
| 6 任务 pilot（头部/LoRA/小规模微调） | 8×H100 级 3–7 天（全参微调更久） | 取决于基座与步数；先冻结大部分参数 |
| 32 任务全量微调（参考上限） | 8×H100 约 21 天（TabTabTab FLUX 32 任务参考：128k 步、batch 256、14.3s/step、约 508h、18.3M 帧/667GB、spot 估价约 $6,700） | 仅作参考；不一定重复同等规模训练，优先 LoRA/头 + 少量步数 |
| Critic 头训练/校准 | 1–3 GPU-day | 正负样本已有，特征可缓存 |
| 多机评测服务 | 参考 8 机器人：8×(2 策略 + 1 orchestrator) H20；本方案轻量头预计可省独立 orchestrator 或 16–24 H20 等效 | TabTabTab 2026-10-23 现场约 1s/策略调用 |
| 真机失败数据/验证 | 建议 50–100 条硬任务失败 + 100+ 条/任务的 pilot 比较（若资源有限，优先配对多任务均值） | TabTabTab 的评测日与噪声数据说明单次少量试次不足以支撑细粒度结论 |

### 6.3 风险与回退（补充想法区风险表）

| 触发条件 | 立即动作 | 回退版本 |
|---|---|---|
| phase/contact 伪标签错误率 >10% 或 pilot 无益 | 降低/关闭辅助损失，仅保留子任务语言提示 | B1/B2-lite |
| Critic 在 held-out 上正负 AUC<0.65 或重排无增益 | 停用重排与阶段终止，回退首样本；清理 Critic 相关延迟 | B3 |
| 候选 K 导致 p95 时延超预算 | 降 K、开启/扩大计划缓存、批处理；必要时把 phase 检查与全模型调用分离 | K=1 + FleetServ |
| 任一端口状态串话/超时 | 阻断上线，切回每端口独立进程；全量 session 单测 | 独立进程部署 |
| 相机变化/真机退化 | 检查键映射/FOV/内参；加相机增强；回退到与数据匹配的相机设置再采集/微调 | 固定相机基线 |
| 动作异常率上升或触发官方审查 | 严格动作范围/jerk 守护与日志；关闭微搜索/重排，只输出基座平滑动作 | 基座 + guard |
| 夹爪命令-实测长期不匹配 | 判硬件疑似故障并上报现场，不将其当策略失败；重跑受影响 episode | 记录并重跑 |
| 进度落后于时间线 | 冻结 I5/I7；只做 B1 + I2 轻量检测 + FleetServ，确保可提交基线 | 最小可用提交 |

## 7. 实施清单（按周/阶段）

- [ ] **W0** 全 32 任务数据统计：逐任务 episodes/frames/时长、夹爪事件、pivot 全维统计；键映射与归一化脚本；官方 `run_server/run_client` 打通；N 端口隔离自测。
- [ ] **W1** 阶段/接触伪标签 v0 自动生成；抽查 96 条 episode；统计标签错误率；产出负样本池 v0；建立 base B0/B1 的关闭循环评测流程与噪声基线。
- [ ] **W2** 选定基座（先 WALL-OSS-0.5 或 MolmoAct2 中一套），接入辅助头（Phase/Role/RelativePose/Gripper/Contact），在 6 任务 pilot 做 A1/A3。
- [ ] **W3** 加入 Critic 与候选重排（A6）及阶段终止（A7）；在线服务接缓存与遥测；完成 K/时延 trade-off。
- [ ] **W4** 接触反射/微搜索（A4/A9）与数据采样/增强（A5/A8）消融；按 gate 决定是否扩 32 任务。
- [ ] **W5+** E2 32 任务扩展、泛化压测、官方评测与回退版本准备；仅在证据触发下评估 I7 残差 RL。

## 8. 证据来源与可复现入口（检索日期均为 2026-12-31）

- 官方主页：https://unibot.unitree.com/
- 任务页：https://unibot.unitree.com/challenges.html （32 tasks / 32,000 demos / 169h；抓取、放置、双手协调）
- 排行榜与原始数据：https://unibot.unitree.com/leaderboard.html ；https://unibot.unitree.com/leaderboard_data.json （8 个 generalist 模型；32 任务指标；本区统计来源）
- 规则（中文）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh
- 规则（英文）：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh
- 任务清单 wiki：https://scnhkkqlu12w.feishu.cn/wiki/XoHWwZq3Hi4yVlkX22ucWrmunOg （表格无公开读取权限，任务/数据对应以官方榜与 HF 集合交叉核对）
- 提交模板与接口规范：https://github.com/unitreerobotics/unibot_submission
- 数据集集合：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
- 数据样例 info/stats：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup （以及集合中 32 个 `G1_Dex1_*` 数据集的 `meta/info.json`、`meta/stats.json`）
- TabTabTab 工程博客（2026-12-18）：https://tabtabtab.ai/blog/unibot-challenge （第三方，2026-10-23 评测自报 31.6% success / 52.1 progress；非官方榜；用于工程/噪声/接口经验）
- Unitree 平滑滤波与 IK 参考：https://github.com/unitreerobotics/xr_teleoperate/blob/main/teleop/utils/weighted_moving_filter.py ；https://github.com/unitreerobotics/unitree_IL_lerobot/blob/main/unitree_lerobot/eval_robot/robot_control/robot_arm_ik.py
- MolmoAct2：https://allenai.org/papers/molmoact2 （2026-05-05）
- WALL-OSS-0.5：https://arxiv.org/html/2605.30877v2 ；https://huggingface.co/x-square-robot/wall-oss-0.5
- DreamZero：https://dreamzero0.github.io/ ；https://arxiv.org/abs/2602.15922 （2026-02-17）
<!-- ARTIFACT:END -->