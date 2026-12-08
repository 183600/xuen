# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UB-V3-RL1 参赛创新研究（灵感循环 R1 · 数据标注 / 任务分解 / 本体感知）· session v3 · 第 1 轮

**本轮随机灵感词**：数据标注、任务分解、本体感知
**上一轮基础**：无（新循环第 1 轮；旧循环 r7 的 UniBot-V9 全文已归档至 `workspace/research_r7_snapshot.md`）。

**对旧循环的诚实清算**：旧循环的"事实库"F49–F51（外部工具调用接口 `verify_tool`、能量效率评分 E_score、移动基座里程计/电量）在本次联网核查中**均未找到对应物**——真实提交规范（下表 F3）的观测/动作目录里不存在任何工具调用、能量或地形字段。旧循环是在未核实假设上推演的完整设计，其"继承声明"链失效。本轮以"先联网核实、再推演"为铁律重启；旧思想中可迁移的内核（阶段化决策、接触状态缺失的补偿、延迟管理）在新事实地基上重新推导，而不是继承其结论。

## 0. 本轮方法

1. **核实**：抓取官网四个页面、提交仓库（README + 源码）、HF 数据集合页与数据集卡片、宇树自家模型卡（VLA-0 / WMA-0），尝试搜索引擎与飞书规则文档（后者被 JS/登录墙挡住，如实标注）。
2. **痛点推导**：只从已核实事实出发列痛点，未核实的一律标记为「假设（用户/推测）」。
3. **灵感词交叉**：三个灵感词各自映射到已核实的结构性缺口，产出 8 个创新点候选。
4. **修剪**：按「确定性 × 影响面 × 资源门槛」排序，砍掉/延后不能在本周期内验证的项。

## 1. 赛事核实事实库 v1（检索日期 2026-12-08）

| # | 已核实事实 | 来源 |
|---|---|---|
| F1 | 赛事定位：真实硬件上的单模型多任务泛化评测，围绕抓取/放置/双手协调；排行榜页与运行记录页均显示「即将发布 Coming Soon」 | [unibot.unitree.com/index.html](https://unibot.unitree.com/index.html)、[leaderboard.html](https://unibot.unitree.com/leaderboard.html)、[runs.html](https://unibot.unitree.com/runs.html) |
| F2 | UniBot-V1：**32 项真实桌面任务**、**32000 演示 episodes**、**169 小时**数据；每任务有「得分点（满分 100）」即检查点式计分；参赛流程：注册→提交模型→预约测试→本地部署 observation→action API→评测系统自动连接真机测试；详细规则在飞书文档（中文/英文两个链接） | [challenges.html](https://unibot.unitree.com/challenges.html) |
| F3 | 提交接口完整规范：`metadata`（`control_space` joint/ee 二选一互斥；`obs_delta_indices` 同时决定**发送哪些观测**与**时间堆叠帧**；`image_resize` 由评测器端完成缩放；`action_chunk_size`≥1；token）；观测目录（4×480×640 RGB 相机、左右臂 [7]、左右末端位姿(base系) [6]、夹爪 [1]、**lower_body [15]**、语言指令 str）；动作目录（共享：左右夹爪 [1]、**pivot [7]**、meta.token；joint 模式：左右臂 [7]；ee 模式：左右末端位姿 [6]）；**评测用 N 台机器人随机顺序，提交方需从 8765 起暴露 N 个连续端口**，可每端口独立进程或共享后端（需并发 + 每端口状态隔离）；**§6：评测方记录每步 get_action 延迟及其波动、动作统计规律，用于结果可信度评估并可能随成绩公布** | [github.com/unitreerobotics/unibot_submission](https://github.com/unitreerobotics/unibot_submission) |
| F4 | HF 数据集合：32 个数据集 `unitreerobotics/G1_Dex1_*`（HangCup、ArrangePlates、ArrangeTestTubes、ZipUp、ColorArrangement、Unlock、DisconnectEthernet、ConveyorSorting、FruitCollection、FoldTowel、OrganizeBookshelf、FruitSorting、SpellRobot、OrganizePencilCase、OrganizeStationery、StackBowls、StoreCups、OrganizeTools、PackDoll、PackBag、PackPhone、StoreEarphones、StorePaddle、PaperCupStacking、PickOutBatteries、ToolboxStorage、PlugCharger、SyringeWaterTransfer、PlugInEthernet、PlacePhotoFrame、RemovePinnedNote、PourOutMedicine），每个约 1k episodes，apache-2.0，LeRobot 格式 | [HF collection: unibot-v1-challenge-dataset](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset) |
| F5 | 数据集卡片（以 HangCup 为例）：LeRobot v3.0，parquet+AV1，30fps，640×480；相机 head_stereo_left/right + wrist_left/right；观测含 lower_body[15]、legs[6]、末端位姿 base/torso 系、state_torso[6]、waist[3]；**动作含 base_command[4]（vx,vy,angle_z,height）、pivot[7]、action_torso[6]**；Dex1 夹爪开合范围 5.5→0.0（开→闭）单通道；HangCup 1040 episodes / 194,564 帧 / 8.8GB（推算平均每条约 187 帧 ≈ 6.2s） | [HF: G1_Dex1_HangCup](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup) |
| F6 | 官方示例策略：观测堆叠示例（图像 [-10,-5,-2,0]、状态 [-4,-2,0]）、image_resize 示例（头部相机→240×320、腕部→128×128）、动作块 T=8；明确建议"只声明模型需要的最小观测子集" | [example_policy.py](https://github.com/unitreerobotics/unibot_submission/blob/main/example/example_policy.py) |
| F7 | 宇树自家基线 UnifoLM-VLA-0：Qwen2.5-VL 底座（代码继承 Isaac-GR00T / openvla-oft / InternVLA-M1）；`UnifoLM-VLA-Base` 就是在宇树开源 G1_Dex1 数据集上微调的；单策略完成 12 类操作任务；训练代码含动作块常量（NUM_ACTIONS_CHUNK、G1_CONSTANTS、PROPRIO_DIM）；LeRobot→HDF5→RLDS 流水线；训练/推理/权重 2026-01-29 全开源；**CC BY-NC-SA 4.0**；有 LIBERO 仿真评测脚本与真机 server/client 部署参考 | [github.com/unitreerobotics/unifolm-vla](https://github.com/unitreerobotics/unifolm-vla)、[HF: UnifoLM-VLA-Base](https://huggingface.co/unitreerobotics/UnifoLM-VLA-Base) |
| F8 | UnifoLM-WMA-0：世界模型-动作框架，世界模型双重用途——(a) 交互式仿真引擎生成合成数据、(b) 策略增强（预测未来交互优化决策）；代码开源，**权重需 HF 账号同意条款后访问（gated）** | [HF: UnifoLM-WMA-0-Base](https://huggingface.co/unitreerobotics/UnifoLM-WMA-0-Base) |
| F9 | 飞书规则文档两篇（中/英）均为 JS 渲染 + 登录态，正文抓取失败 | [规则(中)](https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh)、[Rules(EN)](https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh) |

**假设区（未经核实，仅作推演输入）**：
- A1：5 类泛化场景（位置/干扰物/背景/未见物品/人为干扰）——来自用户简报，规则正文未读到（F9）。
- A2：榜首平均成功率 < 30%——来自用户简报；当前榜单「即将发布」（F1），**今日无法核实**，榜单公布后必须重校。
- A3：评测控制频率与数据一致为 30fps、episode 时长与数据近似（数秒到数十秒）。
- A4：相机键映射：数据集 `head_stereo_left/right` ↔ API `cam_left_high/cam_right_high`（命名不一致但数量/位置吻合）。

## 2. 从事实到痛点的推导

| 痛点 | 依据事实 | 刻画 |
|---|---|---|
| **P-1 标注粒度与计分结构错位** | F2（检查点计分）+ F4/F5（数据只有 episode 级任务指令与 task_index） | 官方按「得分点」给部分分，训练数据却只有整条轨迹 + 一句指令。模型学的是"整段模仿"，评测奖励的是"分段达成"。失败episode里没有任何阶段级/失败原因标签可用。 |
| **P-2 每任务仅 ~1k 条演示，单一场景布局** | F4/F5 | 对 5 类泛化场景（A1）而言，1k 条同背景同布局数据远不够；真机数据采集是主办方的事，选手只能靠数据侧增强。 |
| **P-3 触觉缺失，接触状态不可观测** | F3（观测目录无任何力/触觉传感器） | 抓没抓住、滑没滑、插没插进，只能从 7-DoF 关节 + 夹爪开度的时间序列间接推断。大多数队伍会把本体感知当被动输入喂进网络，不做显式解码。 |
| **P-4 长时程/多阶段任务在单体策略下脆弱** | F4 任务名（PackBag、FoldTowel、SyringeWaterTransfer、PlugInEthernet…）+ P-1 | 检查点计分意味着"做到一半"也有分；端到端单体模型在中途失败后没有恢复机制，白丢检查点分。 |
| **P-5 延迟与动作平稳性被官方列为可信度指标** | F3 §6 + F6 | 延迟抖动大、动作突变的提交即使成功率相同也可能被降信/降权；N 端口共享 GPU 的并发部署是工程硬题。多数队伍会按每端口一份模型的最省事方案走（F3 明说这很贵）。 |
| **P-6 观测带宽默认配置浪费** | F3/F6 | 4 路 640×480 RGB 原始带宽极高；`obs_delta_indices` + `image_resize` 是免费的延迟杠杆，但也决定模型能看见什么——裁剪过度会伤泛化场景。 |
| **P-7 动作块开环执行的固有不反应窗口** | F3（评测器把整个 chunk 顺序执行完才再次调用 get_action） | chunk 越长越省推理、延迟越稳，但扰动（人为干扰场景 A1）后最长 T_a 帧内无法纠正；这个折衷是每个提交必须显式设计的。 |

## 3. 灵感词交叉分析（直觉 → 形式化雏形）

### 灵感 1「数据标注」→ I-1 阶段化再标注 + I-2 泛化导向合成增强
**直觉**：P-1 与 P-2 都是"数据被低估使用"的问题。32k 条数据本身是资产，但其标注（一句指令 + task_index）与计分结构（检查点）不对齐；同时 1k/任务的场景多样性撑不起泛化评测。标注创新有两条线：(a) **纵向加深**——把 episode 打成阶段/检查点对齐的标签（含从失败段自动挖掘失败原因），让训练损失与评测计分同构；(b) **横向加宽**——用图像编辑/世界模型把已有 1k 条扩充出位置抖动、干扰物、背景、未见物品的变体，直指泛化场景。纵向线便宜且确定，横向线昂贵且带域差风险——先纵后横。
**雏形**：`label(ep) = {phase boundaries b_1..b_k, phase tags, failure tags f}`；阶段边界由本体感知关键事件（夹爪开度导数过零、末端速度拐点）+ VLM 视频抽帧确认联合产生，人工抽检 5%。

### 灵感 2「任务分解」→ I-4 检查点感知的单模型分层 + I-7 分块尾部阻尼
**直觉**：P-4 的正解不是"拆成多个模型"（赛道要求单模型），而是**单模型内部的分解**：reset 时用同一模型的大脑（VLM 头）把指令解码成有序子目标集合，运行时按子目标生成动作块，并用进度头判断当前处于哪个检查点——进度回退（物体掉了、插偏了）时改发恢复性 chunk。P-7 则是分解在**时间轴**上的对偶：chunk 的最后几步主动减速/保持，把开环窗口的破坏力封顶，把"反应性"从 chunk 间挪进 chunk 内。
**雏形**：`plan = VLM(instruction, obs_0) → [g_1..g_K]`；`chunk_t = π(obs_t, g_next, progress_head)`；`if progress drops: chunk_t = π_recover(obs_t)`；chunk 尾部：`a_{T-2..T-1} ← damp(a)`（对接触富集阶段启用）。

### 灵感 3「本体感知」→ I-3 本体接触推断器 + I-6 观测预算工程
**直觉**：P-3 是本轮最锋利的发现——**评测接口里没有任何触觉/力传感**，本体感知是接触状态的唯一载体，而 32k 条演示里蕴含着全部监督信号（夹爪闭合 + 末端位移停止 + 关节速度骤降 = 接触/抓取事件的天然标签）。把它显式解码成一个辅助头，等于"零成本给机器人装了软触觉"，直接服务重抓、滑移恢复、插入到位判断。同时本体感知史（F6 的堆叠帧）决定速度/加速度感知，观测预算（P-6）本质是"本体+视觉信息在带宽约束下的最优配置"问题。
**雏形**：`c_t = f_contact(Δq_{t-h..t}, gripper_{t-h..t}, Δee_{t-h..t}) ∈ {free, contact, grasp, hold, slip}`（1D-CNN/GRU，<1ms）；训练标签从演示统计自动挖掘；`c_t` 作为策略辅助输入 + 运行时监视器（重抓触发器）。

## 4. 修剪记录

- **保留（本轮入清单）**：I-1 阶段化再标注、I-2 合成增强（降级为 P2 先做 2D 增强）、I-3 本体接触推断器、I-4 检查点分层、I-5 延迟稳定服务、I-6 观测预算、I-7 分块尾部阻尼。
- **延后（I-8 世界模型混合，backlog）**：WMA-0 权重 gated + 推理预算大，且榜单独上未出、不知道瓶颈是否在"想象未来"上；等榜单与规则正文核实后再决定是否投入。
- **否决**：旧循环的 TOC 工具预言机 / BAM 能量管理 / MMP 移动原语——接口中不存在对应物（F3），整体废弃；其中"外部信号兜底内部不确定性"的思想精神上由 I-3（用本体感知兜底视觉不确定性）继承。

## 5. 下轮计划

1. 深化 I-1 + I-3：阶段标注本体的 schema 设计、接触事件挖掘规则的形式化与在 HangCup/PlugCharger 两个数据集上的离线验证协议。
2. 若榜单/规则正文释出：用真实成功率分布重排清单优先级，检验 A1/A2 假设。
3. 修剪：依据离线验证结果砍掉 I-2 的世界模型支线或 I-7 的阻尼方案（择一）。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V3-RL1 产物：UniBot-V1 参赛创新点清单 v1（R1 建立）

## 1. 赛事核实事实库（检索日期 2026-12-08，跨轮维护）

- **F1** 官网：真实硬件、单模型多任务泛化评测；排行榜/运行记录页均「即将发布」。来源：[unibot.unitree.com](https://unibot.unitree.com/index.html)、[leaderboard.html](https://unibot.unitree.com/leaderboard.html)
- **F2** 32 项真实桌面任务（抓取/放置/双手协调）、32000 episodes、169 小时；**每任务「得分点满分 100」检查点式计分**；流程：注册→提交模型→预约测试→本地部署 API→评测系统自动连真机。来源：[challenges.html](https://unibot.unitree.com/challenges.html)
- **F3** 提交接口：`control_space` joint/ee 互斥；`obs_delta_indices` 决定发送哪些观测 + 时间堆叠；`image_resize` 评测器端缩放；`action_chunk_size`≥1（评测器**整块顺序执行完才再次调用**）；观测 = 4×480×640 RGB + 双臂[7] + 末端位姿[6] + 夹爪[1] + lower_body[15] + 语言指令；动作 = 夹爪[1] + pivot[7] + (臂[7] 或 末端位姿[6])；token 握手+每步校验；**N 台真机 → 从 8765 起 N 个连续端口，可共享后端（并发 + 状态隔离）**；**§6：每步延迟与波动、动作统计规律计入可信度评估，可能随成绩公布**。来源：[unibot_submission](https://github.com/unitreerobotics/unibot_submission)
- **F4** 32 个数据集 `G1_Dex1_*`（HangCup…PourOutMedicine，全列见想法区），每任务约 1k episodes，apache-2.0，LeRobot 格式。来源：[HF collection](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset)
- **F5** 数据细节：LeRobot v3.0 / parquet / AV1 / 30fps / 640×480；动作含 base_command[4]、pivot[7]、action_torso[6]；Dex1 夹爪 5.5→0.0（开→闭）；HangCup 1040 条/19.5 万帧/8.8GB（≈6.2s/条）。来源：[G1_Dex1_HangCup](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup)
- **F6** 示例策略：图像堆叠 [-10,-5,-2,0]、状态 [-4,-2,0]；resize 示例（高相机→240×320、腕→128×128）；chunk=8；官方建议最小观测子集。来源：[example_policy.py](https://github.com/unitreerobotics/unibot_submission/blob/main/example/example_policy.py)
- **F7** UnifoLM-VLA-0（Qwen2.5-VL 底座，继承 Isaac-GR00T/openvla-oft/InternVLA-M1）：`UnifoLM-VLA-Base` 即在同族 G1_Dex1 数据上微调；单策略 12 类任务；chunk 训练常量齐全；LeRobot→HDF5→RLDS；LIBERO 评测脚本 + 真机 server/client 参考；2026-01-29 全开源；CC BY-NC-SA 4.0。来源：[unifolm-vla](https://github.com/unitreerobotics/unifolm-vla)
- **F8** UnifoLM-WMA-0：世界模型 = 仿真引擎 + 策略增强；权重 gated。来源：[HF](https://huggingface.co/unitreerobotics/UnifoLM-WMA-0-Base)
- **F9** 飞书规则正文未能抓取（JS/登录墙）。来源：[规则(中)](https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh)

**假设区**：A1 五类泛化场景（用户简报，未独立核实）；A2 榜首 <30%（用户简报，榜单未发布不可核实）；A3 评测 30fps；A4 head_stereo ↔ cam_*_high 键映射。以上任何一条被新证据推翻时，清单需重排。

## 2. 「现有方案」基线定义

榜单未发布（F1），无法分析头部方案；以**可确认的默认路线**为对照基线：
- **BL-1**：UnifoLM-VLA-Base / π0 / RDT-1B / GR00T-N1 等开源 VLA 在 32 个数据集上直接微调，episode 级监督；
- **BL-2**：每端口独立进程加载一份模型（F3 提到的"最稳但最贵"方案）；
- **BL-3**：默认/抄示例的 metadata（全量观测、示例分辨率、chunk=8）；
- **BL-4**：宇树官方开源件（VLA-0 微调、WMA-0 数据引擎）按原样使用。

清单中「与现有方案差异」均相对 BL-1~BL-4。

## 3. 创新点清单 v1（8 项；每项：动机 / 差异 / 可行性 / 资源 / 步骤 / 风险）

### I-1 阶段化再标注（Phase Re-Annotation）【P1 · 灵感词：数据标注】
- **动机**：P-1——计分是检查点制（F2），数据只有 episode 级指令。阶段标签使训练目标与计分结构同构，且为 I-3 提供事件监督、为 I-4 提供子目标词表、为失败分析提供分段诊断（哪个阶段在哪种泛化场景下崩）。
- **差异**：BL-1 用整条轨迹 + 单指令训练；无人做阶段级标签挖掘。
- **可行性**：高。纯离线；本体感知关键事件（夹爪导数过零、末端速度拐点）提供 80% 边界，VLM 抽帧确认余下 20%。
- **资源**：2 人日 schema 设计；~2 GPU·天（VLM 抽帧推理，200k 采样帧）；标签存储 <50GB。
- **步骤**：① 定义 6+K 阶段本体（approach/grasp/transport/place/release/retract + 任务专属）；② 从 32 数据集挖掘候选边界；③ VLM 确认 + 5% 人工抽检；④ 以附加列写回 LeRobot parquet；⑤ 发布阶段分类器作 I-3/I-4 底座。
- **风险**：阶段体系与官方得分点不完全对齐（规则正文未读，F9）→ 保持 canonical 6 阶段 + 任务专属扩展，规则释出后重映射。

### I-2 泛化导向合成增强（Synthetic Generalization Augmentation）【P2 · 灵感词：数据标注】
- **动机**：P-2——1k 条/任务、单一布局撑不起 5 类泛化场景（A1）；真机采集不可行。
- **差异**：BL-1 只用原始数据；本点用 2D 编辑（分割 + 干扰物粘贴 + 背景替换 + 位置抖动重渲染）与（二期）世界模型 rollout 定向扩充。
- **可行性**：中。2D 增强确定性高；视频级合成物理易穿帮，必须配质量过滤器（WMA-0 一致性分数或光流/接触合理性检查）。
- **资源**：一期 1 GPU·周 + SAM2/GroundingDINO（开源）；二期 +1~2 GPU·周 + WMA-0 gated 权重（F8）。
- **步骤**：① 分割前景物体/手臂；② 生成位置抖动 ±10cm、干扰物 0–3 个、背景替换、未见物品（留出集外物体）四类变体；③ 混合比 ≤20% 训练；④ 消融验证不伤同分布成功率。
- **风险**：合成伪影教坏策略（快捷特征）→ 域随机化式混合 + 消融闸门（同分布掉点 >1% 即回滚）。

### I-3 本体接触推断器（Proprioceptive Contact Inference）【P0 · 灵感词：本体感知】
- **动机**：P-3——接口无任何触觉/力觉（F3），本体感知是接触状态唯一载体；32k 条演示自带监督信号；输出直接驱动重抓、滑移恢复、插入到位判断，并为 I-4 提供进度证据、为 I-7 提供阶段门控。
- **差异**：BL-1 把关节/夹爪当被动输入；本点显式解码 `{free, contact, grasp, hold, slip}` 五态，等于零成本"软触觉"。
- **可行性**：高。1D-CNN/GRU（输入：Δq 双臂 7×2 + 夹爪 2 + 末端位移的时间窗 ~1s，含差分特征），<1ms 延迟；标签从演示统计自动挖掘（夹爪闭合 ∧ 末端位移停止 → grasp）。
- **资源**：0.5 GPU·天训练；1–2 人日；无新数据。
- **步骤**：① 在 3 个代表性任务（HangCup 抓放 / PlugCharger 插入 / FoldTowel 形变）上挖掘伪标签；② 训练 + 与人工标注 200 段对齐验证（目标 F1 ≥0.85）；③ 蒸馏进主模型辅助头（保单模型）；④ 作为运行时监视器接重抓触发。
- **风险**：跨物体泛化（软硬物体夹爪形变不同）→ 按 Dex1 行程归一化 + 每任务族校准 + 低置信度退回开环（不发触发）。

### I-4 检查点感知的单模型分层（Checkpoint-aware Decomposition in One Model）【P1 · 灵感词：任务分解】
- **动机**：P-4——检查点计分（F2）下"做到一半"也值钱；单体端到端在中途失败后无恢复。reset 钩子（F3）允许每条 episode 开局做一次重规划，成本摊薄。
- **差异**：BL-1 端到端模仿；本点单模型内做「VLM 头 reset 时解码子目标序列 + 运行时进度头 + 回退恢复 chunk」，结构上与得分点对齐。
- **可行性**：中高。子目标词表由 I-1 阶段体系提供；进度头可从 I-1 标签监督；训练管线复用 F7（已支持 chunk + RLDS）。
- **资源**：3–4 GPU·天（32 任务混合微调 + 辅助头）；schema 设计 3 人日（依赖 I-1）。
- **步骤**：① 子目标词表 = I-1 阶段 × 物体槽位；② 训练：chunk 预测 + 进度分类 + 失败检测三头共享底座；③ 推理：reset 生成计划 → 按 chunk 执行 → 进度回退时切恢复 chunk；④ 消融：有/无子目标条件在留出集上的成功率与检查点得分。
- **风险**：子目标错误引发级联失败 → 软条件设计：进度头低置信时丢弃子目标 token，退化为 BL-1 行为（保底）。

### I-5 延迟稳定服务工程（Latency-stable N-port Serving）【P0 · 灵感词：接口工程（事实驱动）】
- **动机**：P-5——官方明文记录每步延迟与波动并计入可信度（F3 §6）；N 端口共享后端可省 N-1 份显存，省下的钱换更大模型。
- **差异**：BL-2 每端口一份模型；本点：共享 trunk + 连续批处理（N 端口并发）、定长张量/预分配/热路径无 GC、chunk 边界时间集成平滑动作（兼顾"动作统计规律"）、FP8 量化、推理超时看门狗（超时发上一 chunk 的延续而非阻塞）。
- **可行性**：高，纯工程；官方 run_client.py 即为现成的延迟基准工具。
- **资源**：1 台 GPU 服务器（N≈3–8 端口）；1–2 人周。
- **步骤**：① run_client 基准 BL-2 的延迟分布；② 实现共享批处理服务 + 每端口状态注册表（reset 隔离单元测试）；③ 时间集成与量化消融；④ 72 小时稳定性压测（p99 延迟、动作突变率对比 BL-2）。
- **风险**：批处理造成跨端口尾延迟耦合 → 每端口独立小批次预算；状态串 episode（灾难级）→ reset 注册表 + 集成测试全绿才算过。

### I-6 观测预算工程（Observation Budget Engineering）【P0 · 灵感词：本体感知 × 接口工程】
- **动机**：P-6——`obs_delta_indices`/`image_resize` 是免费延迟杠杆（F6），同时决定泛化场景下模型看得见什么；带宽是 30fps×4 相机的硬约束。
- **差异**：BL-3 抄示例配置；本点按任务族做消融最优：插接类（PlugCharger/PlugInEthernet/ZipUp）保腕部相机高分辨率 + 本体堆叠密集；布局类（ColorArrangement/ArrangePlates）保高相机；干扰物/背景场景保高相机冗余视野。
- **可行性**：高；配置 + 训练消融即可。
- **资源**：2–3 GPU·天消融训练；0.5 人日分析。
- **步骤**：① 离线测各配置带宽/编码延迟；② 训练 2×3 配置矩阵（相机子集 × 堆叠密度）在留出集评测；③ 按任务族选配 metadata（单模型多 metadata 不允许——metadata 全局唯一，故选全局折衷 + 关键堆叠）；④ 复测延迟分布。
- **风险**：裁剪过度伤未见场景 → 保留高相机全视野冗余；分辨率低于 224 损伤小物体检测。

### I-7 分块尾部阻尼（Chunk-tail Damping）【P1 · 灵感词：任务分解（时间轴）】
- **动机**：P-7——评测器整块执行完才给下一观测（F3），开环窗口内扰动无法纠正；人为干扰场景（A1）下 chunk 末段漂移是主要失败源之一；步骤分奖励快，全 chunk 减速不可取。
- **差异**：BL-1 不处理 chunk 边界动力学（ACT 式时间集成假设客户端可集成，此处不可）；本点把反应性内嵌进 chunk：末 2–3 步速度阻尼/位姿保持，仅对 I-3 判定的接触富集阶段启用。
- **可行性**：高；推理期变换或微调期风格化，零新数据。
- **资源**：0.5 GPU·天消融；0.5 人日实现。
- **步骤**：① 离线回放：对留出集注入遮挡/位姿扰动，比较阻尼前后的检查点损失；② 按任务族调节阻尼窗口；③ 与 I-5 的时间集成兼容性验证。
- **风险**：阻尼拖慢任务（步骤分损）→ 仅接触阶段启用 + 阻尼系数可调度。

### I-8 世界模型混合策略（WMA-style Policy Enhancement）【backlog，本轮不投入】
- **动机**：F8 证明世界模型可作策略增强；若榜单显示瓶颈集中在插入/折叠等接触富集任务（开环 chunk 内预测未来可救），此点价值升格。
- **差异**：BL-1 无想象机制；本点在检查点边界（I-4）对 K 个候选 chunk 做世界模型滚动预测择优。
- **延后理由**：WMA-0 权重 gated（F8）、推理预算大、榜单独上无法定位真实瓶颈；触发条件：榜单公布且插入类任务显著落后。

## 4. 优先级矩阵（确定性 × 影响 × 资源）

| 优先级 | 创新点 | 确定性 | 预期影响 | 资源 |
|---|---|---|---|---|
| P0 | I-3 本体接触推断器 | 高 | 高（接触类任务的通底座） | 极低 |
| P0 | I-5 延迟稳定服务 | 高 | 中高（可信度 + 显存换模型） | 低 |
| P0 | I-6 观测预算 | 高 | 中（延迟 + 观测质量） | 低 |
| P1 | I-1 阶段化再标注 | 高 | 高（计分同构 + 底座） | 低 |
| P1 | I-4 检查点分层 | 中高 | 高（长时程 + 部分分） | 中 |
| P1 | I-7 尾部阻尼 | 高 | 中（人为干扰场景） | 极低 |
| P2 | I-2 合成增强 | 中 | 中高（泛化场景直攻） | 中 |
| backlog | I-8 世界模型混合 | 中低 | 未知（待榜单定位） | 高 |

## 5. 无真机条件下的验证协议

1. **模仿质量**：每任务留出最后 50 episodes，报 chunk 动作 MSE / 检查点到达率（I-1 标签定义的检查点）。
2. **跨任务泛化代理**：LIBERO 套件（F7 有现成脚本）验证训练配方不退化。
3. **接口与延迟**：官方 run_client.py 双端基准：p50/p99 延迟、抖动、动作突变率（对照 F3 §6 指标口径）；N=3 端口并发压测 72h。
4. **I-3 验证**：伪标签 vs 200 段人工标注 F1；跨任务零样本分类一致率。
5. **I-2 验证**：同分布留出集消融（合成数据 ≤20% 不掉点）+ 人为视觉扰动集（遮挡/换背景的留出集图像编辑版）上的相对提升。
6. **I-7 验证**：扰动回放（观测噪声/遮挡注入）下检查点损失对比。

## 6. 风险登记簿

| 风险 | 影响 | 缓解 |
|---|---|---|
| 规则正文未读（F9）：计分公式/泛化场景/评测时长均按假设 | 清单可能整体错位 | 持续尝试获取（联系 support 邮箱/Discord）；schema 设计保持可重映射 |
| 榜单未发布：竞争格局未知 | 优先级排序依据不足 | 以"确定性优先"配置 P0 三项（无论榜单如何都成立） |
| WMA-0 gated、VLA-0 CC BY-NC-SA 许可 | 二次训练/发布受限 | 赛事用途预计可接受；发布成果需注意许可链 |
| N 未知（端口数） | 部署方案留余量 | 服务端按 N=3–8 弹性设计，启动参数化 |
| A1–A4 假设被推翻 | 相应创新点重排 | 每轮核实增量更新本清单 |

## 7. 下轮迭代议程

1. **深化**：I-1 schema 形式化 + I-3 挖掘规则伪代码 + 在 HangCup / PlugCharger 上的验证实验设计与（可行时的）离线结果。
2. **核实增量**：规则正文、榜单、任何队伍公开复盘；据此检验 A1/A2，重排 P0/P1。
3. **修剪**：I-2 世界模型支线 vs I-7 阻尼，二选一深入、另一个降级；I-8 触发条件评估。

---

**本轮结论（最值得押注的一句话）**：当前最值得押注的创新点是 **I-3 本体接触推断器（与 I-1 阶段化再标注联动）**——在评测接口明确没有任何触觉/力觉传感（F3）而 32k 条演示自带接触监督信号的前提下，用本体感知显式解码接触/抓取/滑移状态是唯一"零数据成本、极高确定性、直击抓取类任务成功率"的杠杆，且它同时是任务分解（I-4 进度证据）与分块阻尼（I-7 阶段门控）的底座。
<!-- ARTIFACT:END -->