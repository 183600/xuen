<!-- IDEA:START -->
# 灵感循环 · 第 1 轮：UniBot 世界挑战赛创新机会（灵感词：差异化定位 / 轮足机器人 / 机器人竞赛）

> 检索日期：2026-12-27。本轮围绕宇树 **UniBot-V1 世界挑战赛**（Unitree G1 真机桌面操作泛化评测）启动新的研究循环，整体覆盖此前无关主题（GFA-FedDHAS）。核心判断：**不要去卷“再训练一个更大的通用 VLA”，而是用开源强基线 + 竞赛原生闭环，直接最大化「平均成功率 + 平均步骤分」并做差异化定位。**

## 0. 本轮核实的事实基线

- **赛事与评测**：32 项真实桌面操作任务（抓取/放置/双手协调），官方口径 32,000 演示、169 小时；按 5 类泛化场景（位置变化、干扰物、桌面背景、未见物品、人为干扰）评测，指标为平均成功率与平均步骤分（来源：[challenges.html](https://unibot.unitree.com/challenges.html)、[智造在线报道](https://zhizaozx.cn/articles/2qv-unitree-unibot-physical-ai-world-challenge.html)，检索 2026-12-27）。
- **排行榜现状**：公开榜单 8 个通才模型平均成功率 20.5%–29.7%（均值 25.2%），最高 MolmoAct2 29.7%/39.0 分；逐任务“选最优模型”的上界仅 34.0% 成功率 / 45.5 步骤分，说明任务间互补性强、单一模型仍有明显空间（来源：[leaderboard.html](https://unibot.unitree.com/leaderboard.html)、`leaderboard_data.json`，检索 2026-12-27）。逐任务冠军分散：MolmoAct2 8 项、WALL-OSS-0.5 7 项、DreamZero 6 项、Spirit-v1.5 5 项。
- **步骤分是隐性抓手**：8 个模型平均步骤分 36.4，比平均成功率高 11.2 分（逐任务高 6–10 分），失败也能拿部分分，且每项任务的计分步骤公开（如 Hang the Cup 抓杯把 50+挂上 50；Fold Towel 5×20 分）；来源：[tasks_v2/hang_the_cup/info.json](https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json)、[fold_towel](https://unibot.unitree.com/tasks_v2/fold_towel/info.json)，检索 2026-12-27。
- **数据充足且公开**：HF 集合 32 个 LeRobot v3 数据集，各任务 969–1533 条演示，合计 **33,276 episodes / 1828 万帧 / 169.3 小时 @30fps**；四路 480×640 相机（头双目 + 双腕），含 `action.pivot[7]`、`lower_body[15]`、`waist_state_joint[3]` 等；仓库另有大量同平台辅助数据（DiverseManip、Wipe_Table、WBT 等）（来源：[HF 集合](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset)、[G1_Dex1_ToolboxStorage meta](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_ToolboxStorage)，检索 2026-12-27）。
- **接口与竞赛约束**：提交为单个 Policy（`metadata` / `get_action` / `reset`），支持 `joint` 或 `ee` 二选一控制空间，观测与历史帧由 `obs_delta_indices` 声明，`action_chunk_size≥1`，所有动作必须返回 shared 键 `action.left/right_gripper` 与 **`action.pivot[7]`（Lower-body / pivot target）**；评测有多台真机 N 机器人，要求暴露从 8765 起的 N 个连续端口并并发运行、状态隔离，且评测会记录每步响应时延/波动与动作统计规律；另有“计分多任务（全 32 项）”与“不计分单任务调试”两种预约模式（来源：[unibot_submission README](https://github.com/unitreerobotics/unibot_submission)、[profile.html](https://unibot.unitree.com/profile.html)，检索 2026-12-27）。
- **头部方案均为开源基座微调**：MolmoAct2（[arXiv:2605.02881](https://arxiv.org/abs/2605.02881)）、WALL-OSS-0.5（[arXiv:2605.30877](https://arxiv.org/abs/2605.30877)）、DreamZero 14B 视频扩散世界动作模型（[arXiv:2602.15922](https://arxiv.org/abs/2602.15922)）、Spirit-v1.5（[HF](https://huggingface.co/Spirit-AI-robotics/Spirit-v1.5)）、DM0（[arXiv:2602.14974](https://arxiv.org/abs/2602.14974)）、GR00T N1.5 等（检索 2026-12-27）。
- **演示数据的自由度统计**：ToolboxStorage 中 `action.pivot` 标准差约 `[0.0001, 7e-6, 0.008, 0, 0.0001, 0, 0.010]`，HangCup/FoldTowel 的 pivot 与 waist 也几乎恒定（waist 三轴 std 仅 0.007–0.05 rad）；说明**公开演示是“固定下肢+几乎不动腰”的纯手臂数据**，`pivot`/腰/下肢这一整块动作维度被严重低利用（来源：各数据集 `meta/stats.json`，检索 2026-12-27）。
- **待核实**：飞书参赛手册（[中文](https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh) / [英文](https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh)）抓取被拦截（仅返回跟踪像素），其中关于是否允许外部数据/开源基座微调、单模型定义、pivot 使用限制、评测次数与 N 的规定仍待人工确认（检索 2026-12-27）。

## 1. 差异化定位：竞赛得分最大化，而非再造通才基座

- **直觉**：榜单前 8 已经是 MolmoAct2/WALL/DreamZero/Spirit/DM0/PI/GigaBrain/GR00T 等强基座的微调。我们从零预训练一个通用 VLA 既缺算力也无差异化；但在同一基座上做「评分细则感知的闭环与可靠性」，是现有榜单模型（多为开环 action chunk 模仿）共同薄弱的部分。
- **定位选择**：以开源强基线（优先 Spirit-v1.5 / MolmoAct2 / WALL-OSS-0.5 中权重可得、推理成本可控者）做 32 任务联合微调，叠加三大竞赛原生模块：① 步骤分感知的里程碑自验证-恢复；② 五大泛化因子定向数据引擎；③ 多机并发、时延稳定与动作可信的服务层。目标是把成功率和步骤分一起推高，而不是只追任务终态成功率。
- **任务优先级**：平均分意味着每个任务都计权，但应把迭代预算放在 **高方差/接触密集/可恢复** 的任务：Plug In Ethernet（均 17.7%，最高 27.5）、Unlock（20.1）、Spell robot（21.8）、Organize Stationery（22.5）、Open Pill Bottle（22.7）、Hang the Cup（23.0，模型间差 29.4 分）；模型间任务名次相关性低，单一基座无法通吃（分析见产物区）。

## 2. 创新点清单（按优先级，含修剪记录）

### I1【P0，主押注】步骤分感知的里程碑自验证 + 闭环恢复层（Milestone-Aware Recovery Policy）

- **动机**：官方按 score_steps 逐步给分（失败仍拿部分分，均值 36.4 vs 成功率 25.2），而榜单模型基本是“给定观测直接吐 chunk”；一旦抓偏、物体掉落、遮挡或人被干扰，往往陷入无效重复直到超时，丢分且拉低成功率。恢复一次抓取或把已完成的步骤保住，能同时提升成功率和步骤分。
- **与现有方案差异**：不改基座架构，也不做重型世界模型；用任务计分细则构造**子目标进度验证器**（视觉进度/阶段分类）与**受限恢复动作库**（重抓、重放、推开遮挡、pivot 抬头再看、回到安全位），在动作块之间做门控与切换。把评测 rubric 直接变成训练/推理信号，这是榜单 VLA 没做的“竞赛工程闭环”。
- **技术可行性**：高。`tasks_v2/{slug}/info.json` 给出每任务 score_steps 与中英描述，可用于解析子目标；33k 演示可自动对齐阶段标签（动作阶段/夹爪开合/关键帧 + VLM 伪标注）；验证器可轻量化（共享视觉编码器 + 小头）或调用晚期融合 token，推理增量可控；恢复原语可用规则 + 少量合成/真实失败数据训练。单 Policy 内可实现，仍符合 `get_action`/`reset` 接口。
- **所需资源**：数据——32 任务 score_steps、33k 演示、按任务构造的失败/恢复数据（可从扰动增强、辅助数据集、评测调试轮收集）；算力——1 个基座微调（LoRA/全量视尺寸）+ 1 个轻量验证器，服务时与基座共享 GPU；接口——四路图像、`observation.language`、双腕/双臂状态、`action_chunk_size`、`meta.token`；需确认规则允许状态机式封装与中间不连续动作。
- **落地步骤**：(1) 抓齐 32 个任务 info.json 并解析 score_steps 为阶段图；(2) 在演示上自动标注阶段转换，训练/评测进度验证器（离线准确率、误触发率）；(3) 定义每阶段恢复原语与切换条件（失败题面、进度停滞、物体位移、遮挡），加入动作异常/安全钳制；(4) 用回放与仿真做离线消融，优先 Plug In Ethernet/Unlock/Hang the Cup 等高方差任务；(5) 申请不计分单任务调试验证，再进计分多任务排期；(6) 版本迭代恢复阈值与阶段权重。
- **风险**：验证器误判会打断正在成功的操作（需低误触发 + 滞回/冷却）；恢复数据覆盖不足会二次损坏场景；评测是外部真机、调试轮次数少；规则可能限制中途重置/大幅切换动作；rubric 的中间分由人工/视觉裁判判定，验证器只能近似。

### I2【P1，高差异化】Pivot / 下肢主动参与：把 `action.pivot[7]` 当作主动感知与扰动恢复自由度

- **动机**：接口强制所有提交返回 shared 的 `action.pivot[7]`（Lower-body / pivot target），且提供 `observation.state.lower_body[15]`；但演示统计显示 pivot 与腰几乎恒定（详见产物区），榜单模型大概率只控双臂。评测专门加入人为干扰、遮挡、未见物体与位置变化；固定视角/固定站姿在遮挡、高/低目标、被推偏时天然吃亏。轮足灵感的可迁移内核是**移动/支撑自由度作为操作与观察资源**，而非真要在 G1 上做出轮足结构（G1 是双足人形）。
- **与现有方案差异**：在演示流形附近学习一个**小范围 pivot 残差策略**（微小躯干/腰/高度/转向调节），只在验证器判定遮挡/够不到/被扰动/需要换视角时触发；不做全身行走，不追求复杂运动，风险可控。这能把“主动视角+扩展工作空间+恢复”做成与纯 arm-VLA 的架构差异。
- **技术可行性**：中高但必须先核实。需确认 `action.pivot` 7 维语义（`[vx, vy, angle_z, pivot_3, pivot_4, pivot_5, height]` 在数据集中命名，是否直接驱动腰/底盘/高度）、训练/评测是否允许使用以及安全范围；公开演示几乎无变化，需借助同平台辅助数据（如 Wipe_Table、WBT 全身数据）或 `unitree_sim_isaaclab_usds` 仿真/少量真实调试来生成 pivot 变化数据；初期可只做「高度/俯仰微调 + 慢速转向」1–2 维，采用保守限幅、回关节状态的双层控制。
- **所需资源**：数据——辅助 G1 数据集、仿真或调试采集的小范围 pivot 轨迹、遮挡/干扰场景；算力——残差策略训练与仿真评估（中等）；接口——`action.pivot[7]`、`observation.state.lower_body[15]`、头/腕图像；安全——限幅、速度/加速度约束、失稳回退。
- **落地步骤**：(1) 读提交模板示例与规则/代码，确认 pivot 执行器、单位、限幅与是否在 joint/ee 模式都生效；(2) 统计全 32 数据集 pivot/waist 分布与辅助数据中可用变化范围；(3) 在仿真中验证“抬头看遮挡—操作—复位”与小高度调节的收益与稳定性；(4) 训练条件化残差策略或有限状态 primitives，用 I1 的验证器触发；(5) 与固定 pivot 基线做 AB 消融，只在确认正收益的任务启用；(6) 设置硬安全边界与快速回退。
- **风险**：规则可能禁止/惩罚底盘或大幅腰动；大幅 pivot 引发失稳、碰撞、相机抖动反而掉分；桌面任务收益可能小于预期；语义误读会导致模型输出非法动作；数据极少造成过拟合；多机并发下状态管理复杂。

### I3【P1】五大泛化因子定向数据引擎与课程（Perturbation-Factor Curriculum）

- **动机**：评测明确围绕位置/干扰物/背景/未见物品/人为干扰五类泛化，而 32 个公开数据集是各任务约 1k 条常规演示，未附带显式扰动标签；榜单 30% 天花板说明对扰动的鲁棒性不足。我们不需要更多“同分布”数据，而需要**因子可控的难例分布**。
- **与现有方案差异**：不是泛泛做数据增强，而是按评测五因子建立可控增强/采样/留出体系：背景替换与纹理随机化、干扰物合成叠加、目标位置/相机视角扰动、物体替换与未见类别留出、以及人-手干扰/推拉/遮挡模拟（可结合腕部视角与目标被移动后的恢复标签）；同时用辅助数据集扩大物体/场景多样性。对接触密集任务谨慎使用几何增广，侧重外观/背景/干扰与恢复轨迹。
- **技术可行性**：高（2D 合成与渲染成熟；仿真环境与资产公开可用），但真实接触动力学迁移有限；未见物品要求真正泛化，不能用评测集物品训练（公开数据可能也不含）。可通过保持手眼几何一致的外观随机化 + 遮挡/干扰模拟 + 多任务混训提升鲁棒性；用留出的物体/背景做离线鲁棒基准。
- **所需资源**：数据——32 演示 + 辅助 G1 数据集 + 自动生成的因子标签/增强数据；算力——增强离线生成 + 微调（中等）；接口——无特殊要求，图像与语言/状态即可。
- **落地步骤**：(1) 数据审计：统计各任务时长、夹爪事件、视角、物体类别与 5 因子覆盖；(2) 建立离线鲁棒评测集（背景/干扰/位置/遮挡留出）与指标；(3) 实现可控增强管线与因子平衡采样，先生成 1–2 个难任务的增强版本验证；(4) 联合微调/课程学习并在离线基准上选型；(5) 用单任务调试验证真机增益，防止增广过拟合到合成纹理。
- **风险**：仿真/合成到真机差距；过度增广破坏精细操作与夹爪时序；人为干扰与物体被移动的恢复行为很难只靠离线增强学到（应与 I1 结合）；数据量和训练成本上升。

### I4【P1】单模型内的任务簇条件化与难任务专家化（Task-Cluster Conditioning）

- **动机**：8 个模型逐任务排名相关性低、逐任务最优上界 34% vs 均值 25.2%；任务差异巨大（接触精密插拔/旋转 vs 柔性折叠 vs 多步收纳/传送带），均匀混训容易被容易任务主导、难任务尾部欠拟合。
- **与现有方案差异**：不训 32 个独立模型（违反通才定位且服务成本高），而是在一个 checkpoint 内做任务簇提示/任务嵌入 + 平衡采样/难例加权；在规则允许时加入少量任务簇 LoRA/专家（服务时仍单进程按任务路由），重点抬升 Plug In Ethernet、Unlock、Spell robot、Organize Stationery、Open Pill Bottle 等长尾。
- **技术可行性**：高（基座微调 + 数据重采样即可起步；LoRA/专家路由工程成熟）；关键不确定性是规则对“单模型/单 checkpoint”的定义。语言指令已作为 observation 提供，可直接做任务条件。
- **所需资源**：数据——32 数据集及任务簇标签；算力——LoRA/全量微调与多任务评估；接口——`observation.language`、`obs_delta_indices`（language 必须 `[0]`）。
- **落地步骤**：按技能/时长/计分步骤聚类 32 任务；训练统一基线与平衡采样基线；加入任务簇提示/损失重加权；小规模尝试 LoRA 专家并量化服务开销；逐任务对比榜单与上界，设定保留/回退。
- **风险**：任务名/指令改写导致条件失效（需用语义嵌入或文本增强）；专家增加显存/时延，多机并发放大；过拟合任务 ID 而不改善技能；规则限制。

### I5【P2】竞赛级服务与动作可靠性层（Competition Serving & Action Reliability）

- **动机**：提交要求 N 个并发端口（8765 起，每机器人一个）、独立状态与 reset；评测记录每步响应时延及其波动、动作统计规律并可能与成绩一同展示。服务抖动/超时/动作毛刺会直接损失机会并影响可信度。
- **与现有方案差异**：把模型包装当一等工程：共享推理后端 + 每端口轻量会话（满足资源受限下 N 并发），请求批处理/令牌锁步、动作块缓存与超时预算、p95/p99 时延监控、动作格式校验与速率/幅值平滑（避免过度平滑损伤接触阶段）、按任务/端口隔离的 history/reset、确定性随机种子与日志回放。
- **技术可行性**：高、低风险、可立即做；不需训练数据。需按官方 `obsworker`/示例模板实现并压测。
- **所需资源**：服务代码、N 端口/GPU 或共享后端、压测脚本、日志；接口全部 metadata 字段与 `meta.token`。
- **落地步骤**：实现/复用模板多端口服务；并发压测与故障注入（端口独立 reset、并发请求、长 episode）；固定推理预算与动作块长度；加入动作合法性与平滑策略并做 A/B；上线前检查 token 双处携带与 obs 裁剪。
- **风险**：平滑过度导致接触任务延迟/失败；共享后端并发阻塞；隐藏的评测超时/违规判定；N 未知需弹性部署（按 N 个端口自适配）。

### I6【P2】轻量进度/价值重排器（Latent Value Reranker，世界模型思想的轻量版）

- **动机**：DreamZero（14B 自回归视频扩散 WAM，7Hz 闭环，跨本体）能进前三，说明“预演后果”有价值；但全尺寸视频世界模型部署重、训练贵。可只学一个**动作块后果/进度价值模型**用于候选重排。
- **与现有方案差异**：不做像素级视频生成，而是从基座多候选/随机头采样 K 个 action chunk，用轻量潜空间价值/进度预测器打分（任务进度变化、是否接近 score_steps、风险/碰撞/掉物倾向），选最优执行；可与 I1 共用进度特征。
- **技术可行性**：中。需要构造候选动作分布与价值标签（演示进度、扰动失败回放），多候选推理会乘时延；离线 replay 可先验证；真机闭环反馈有限。
- **所需资源**：数据——33k 演示 + 合成失败/候选对比；算力——基座 K 次采样或额外头 + 轻量价值模型；接口——需控制 `action_chunk_size` 与延迟预算。
- **落地步骤**：先在少量任务离线比较“单候选 vs K 候选重排”的进度增益；验证推理时延是否在预算内；再考虑蒸馏回单前向以消除推理开销。
- **风险**：候选多样性不足时无增益；价值模型分布外失效；时延与多机并发压力；收益可能被 I1 覆盖，故靠后。

### 修剪记录（本轮明确不做/暂缓）

- **从零预训练通用 VLA/大规模视频世界模型**：算力与数据成本不匹配，且榜单已有强基座；暂缓。
- **32 个任务各训一个 specialist 并逐任务切换**：与“单模型通才”定位和单提交要求冲突，服务成本高；仅在规则明确允许且作为对照实验时考虑。
- **纯扩大公开数据规模**：公开数据已达 33,276 条/169 小时，且每任务约 1k，边际收益低；重点转向因子覆盖、难例与闭环。
- **只优化整体语言条件、不做恢复/验证**：难以打破 30% 上限；作为 I4 的子实验保留。

## 3. 本轮最值得押注的创新点

**以开源强基线 VLA 为底座，叠加“按任务计分细则的里程碑自验证 + 闭环恢复”层（必要时用小范围 `action.pivot` 主动视角作为恢复原语），并对接触密集/高方差任务定向增强——这是当前最值得押注、能同时提高成功率与步骤分且与榜单方案形成差异化的创新点。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 第 1 轮产物：UniBot-V1 竞赛创新清单、证据基线与实验路线

> 对应想法区「灵感循环 · 第 1 轮」。检索日期：2026-12-27。目标：在不重建通用基础模型的前提下，用开源基座 + 竞赛原生闭环（步骤分感知恢复、泛化因子数据、全身/底盘自由度、服务可靠性）冲击排行榜并形成差异化。

## 1. 事实基线（含来源与检索日期）

| 项 | 核实结果 | 来源（检索 2026-12-27） |
|---|---|---|
| 赛事/平台 | UniBot-V1，Unitree G1，32 项真机桌面操作；抓取/放置/双手协调；5 类泛化（位置/干扰物/背景/未见物品/人为干扰）；指标=平均成功率+平均步骤分 | https://unibot.unitree.com/challenges.html ；https://zhizaozx.cn/articles/2qv-unitree-unibot-physical-ai-world-challenge.html |
| 排行榜 | 8 个通才模型，成功率 20.5%–29.7%，均值 25.2%；逐任务最优上界 34.0%/45.5 分；top2 均值 32.2% | https://unibot.unitree.com/leaderboard.html ；https://unibot.unitree.com/leaderboard_data.json |
| 步骤分 | 每任务 score_steps 公开，如 Hang the Cup 抓把 50 + 挂架 50；Fold Towel 5×20；失败可得部分分（均分差 6–10） | https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json ；https://unibot.unitree.com/tasks_v2/fold_towel/info.json |
| 公开数据 | 32 repo 合计 33,276 episodes / 18,282,246 帧 / 169.3h@30fps；每任务 969–1533 eps；4 路 480×640 AV1 相机（头双目+双腕），LeRobot v3.0 | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ；各 repo `meta/info.json` |
| 辅助数据 | unitreerobotics 另有 200+ 数据集（DiverseManip 双/单臂 256：525/468 eps；Wipe_Table 930 eps；WBT 全身数据；Z1 数据等），同属 G1 Dex1 体系，可做混训/增广 | https://huggingface.co/unitreerobotics |
| 提交接口 | 单 Policy：`metadata`/`get_action`/`reset`；`control_space`="joint"|"ee"；`obs_delta_indices` 决定观测键与历史；`image_resize`；`action_chunk_size`；shared 动作键 `left/right_gripper[1]` + `action.pivot[7]`；`meta.token` | https://github.com/unitreerobotics/unibot_submission |
| 观测目录 | 头/双腕四图 480×640x3、双臂 7+7、左右夹爪 1+1、EE pose 6+6、`lower_body[15]`、`observation.language`（仅 `[0]`） | 同上 README §2 |
| 多机评测 | N 台机器人随机顺序；需暴露 8765..8765+N-1 连续端口；并发调用、模型共享时须独立状态隔离；记录每步时延/波动与动作统计规律并可能公示 | 同上 README §4–6；https://unibot.unitree.com/profile.html |
| 预约模式 | ①计分多任务（全 32 项、计榜）；②不计分单任务调试（1 任务、不计榜）；排期需管理员确认 | https://unibot.unitree.com/profile.html |
| 头部方案 | MolmoAct2 arXiv:2605.02881；WALL-OSS-0.5 arXiv:2605.30877；DreamZero arXiv:2602.15922（14B 自回归视频扩散 WAM，7Hz/150ms）；Spirit-v1.5（Qwen3-VL-4B+DiT，5B，RoboChallenge Table30 榜首）；DM0 arXiv:2602.14974；GR00T N1.5 | 各论文/模型卡（检索 2026-12-27） |
| 规则手册 | 飞书中文/英文文档 webfetch 仅返回跟踪像素，未读到正文；规则待人工核实 | https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh ；.../ZNHIdaGx0oPOlBxNVxkcswqqnnh |

### 1.1 G1 数据集字段（来自 G1_Dex1_ToolboxStorage meta/info.json + README）

- 视频：`observation.images.head_stereo_left/right`、`wrist_left/right`，480×640×3，AV1，30fps。
- 本体：`left_arm[7]`、`right_arm[7]`、`left/right_gripper[1]`、`lower_body[15]`（双腿 6+6 + 腰 3：yaw/roll/pitch）、`waist_state_joint[3]`、`state_torso[6]`、`state_d435[6]`、左右 EE pose（base/torso 两套 6 维）。
- 动作：`left/right_arm[7]`、`left/right_gripper[1]`、`action.pivot[7]`（数据列名 `vx,vy,angle_z,pivot_3,pivot_4,pivot_5,height`）、`action.lower_body[15]`、`action.base_command[4]`（vx,vy,angle_z,height）、`action.waist_action_joint[3]`、`action.action_torso[6]`、`action.action_d435[6]`、`gripper_controls[4]` 等。
- 提交层只要求 `action.pivot[7]` 作为 shared 动作；其精确执行语义/限幅需看 `example_policy`、服务端代码与规则。

### 1.2 演示数据中 pivot / 下半身自由度几乎未被使用（关键差异化证据）

以 `meta/stats.json` 统计（来源各 HF dataset repo，检索 2026-12-27）：

| 数据集 | `action.pivot` std（vx,vy,yaw,z,p4,p5,h） | `action.waist_action_joint` std | 解读 |
|---|---|---|---|
| G1_Dex1_ToolboxStorage | ≈0.00014, 7e-6, 0.0083, 0, 0.00015, 0, 0.010 | 0.0213, 0.0118, 0.0146 | 基座/高度/腰几乎静止 |
| G1_Dex1_HangCup | 0.0000, 0.0000, 0.0072, 0, 0.0003, 0, 0.0064 | 0.0146, 0.0074, 0.0179 | 同上 |
| G1_Dex1_FoldTowel | 0.0004, 0.0002, 0.0069, 0, 0.0602, 0, 0.0120 | 0.0307, 0.0100, 0.0495 | 仅 pivot_4/腰有小幅变化（std 0.06/0.05 rad） |

结论：数据是“固定站姿 + 双臂操作”，腰/腿/pivot 是可挖掘的未用自由度；但必须先在规则与仿真中确认允许范围与安全性（见 I2）。

## 2. 排行榜与任务机会分析

### 2.1 模型总览（leaderboard_data.json，检索 2026-12-27）

| 排名 | 模型 / 队伍 | 平均成功率 | 平均步骤分 | 平均时长 |
|---|---|---|---|---|
| 1 | MolmoAct2 / DexHacker | 29.7% | 39.0 | 44.0s |
| 2 | WALL-OSS-0.5 / Generalist Robotics | 28.5% | 38.9 | 43.7s |
| 3 | DreamZero / World Model Lab | 27.9% | 37.9 | 44.6s |
| 4 | Spirit-v1.5 / VLAGO | 25.9% | 34.4 | — |
| 5 | DM0 / Embodied AI Institute | 23.5% | 31.7 | — |
| 6 | PI-0.5 / RoboReasoner | 22.8% | 30.6 | — |
| 7 | GigaBrain-0 / xembody | 22.6% | 29.5 | — |
| 8 | GR00T N1.5 / Humanoid Dynamics | 20.5% | 28.1 | — |

- 逐任务冠军数量：MolmoAct2 8 / WALL-OSS-0.5 7 / DreamZero 6 / Spirit-v1.5 5 / DM0 2 / PI-0.5 2 / GigaBrain-0 1 / GR00T N1.5 1 → **没有通吃模型，存在任务互补与路由/专家化空间**。
- 逐任务最优 Oracle：成功率 34.0%、步骤分 45.5；top2 均值 32.2% —— 相比最佳单模型 +4.3%/+8.8% 的上界差，说明**单个基座上的恢复/集成/条件化**有实际增益空间。

### 2.2 最难/最易/最大方差任务（同源计算）

| 任务 | 均成功率 | 最高 | 最低 | 模型差 | 均步骤分 | 步骤分-成功率 | 均时长 |
|---|---|---|---|---|---|---|---|
| Plug In Ethernet | 17.7 | 27.5 | 9.2 | 18.3 | 23.7 | +6.0 | 48.9 |
| Unlock | 20.1 | 28.2 | 6.3 | 21.9 | 26.9 | +6.8 | 39.0 |
| Spell robot | 21.8 | 34.0 | 14.4 | 19.6 | 29.3 | +7.5 | 31.9 |
| Organize Stationery | 22.5 | 33.1 | 9.1 | 24.0 | 30.1 | +7.6 | 33.7 |
| Open Pill Bottle | 22.7 | 30.1 | 11.7 | 18.4 | 30.5 | +7.8 | 29.9 |
| Hang the Cup | 23.0 | 38.4 | 9.0 | 29.4 | 30.8 | +7.9 | 29.3 |
| Pick Out Battery | 23.3 | 30.0 | 16.2 | 13.9 | 31.2 | +7.9 | 56.5 |
| Zip Up | 23.4 | 33.4 | 13.6 | 19.8 | 31.3 | +7.9 | 59.2 |
| Pack Phone | 23.9 | 31.9 | 16.9 | 14.9 | 32.1 | +8.2 | 55.7 |
| Arrange Test Tubes | 24.1 | 34.4 | 14.7 | 19.7 | 32.4 | +8.2 | 49.7 |
| Stack Cups（最易） | 30.3 | 35.5 | 19.9 | 15.6 | 40.6 | +10.3 | 37.0 |
| Conveyor Food Sorting | 29.1 | 37.5 | 17.1 | 20.5 | 39.0 | +9.9 | 58.2 |
| Place Photo Frames | 28.0 | 42.0 | 17.6 | 24.4 | 37.5 | +9.5 | 38.6 |
| Remove Pinned Note（最大差之一） | 27.3 | 40.3 | 13.3 | 27.0 | 36.7 | +9.4 | 32.6 |
| Color Arrangement（大差） | 27.1 | 37.3 | 11.4 | 25.9 | 36.3 | +9.2 | 59.7 |

**机会解读**：
1. 长尾任务（Plug In Ethernet、Unlock、Open Pill Bottle、Zip Up）是成功率与步骤分双低区，改进收益最大；Hang the Cup 模型间差 29.4 分，说明模型能力/恢复策略差异远大于任务难度本身。
2. 步骤分与成功率差值在 6–10 分，**过程性得分（阶段完成）比终态更容易拿**；恢复/重试/防回退可显著抬步骤分。
3. 时长 30–60s 不等，多步任务（Zip Up 59s、Pack Phone 56s、Pick Out Battery 56s）对超时与中途卡死敏感，需要进度监控与早期重试。

## 3. 公开任务数据清单与派生资产

### 3.1 32 个挑战数据集（HF 集合）→ 任务映射（部分按名称推断，待 info.json 核对）

| HF repo（unitreerobotics/ 前缀省略） | episodes | 对应任务（榜单名） |
|---|---|---|
| G1_Dex1_HangCup | 1043 | Hang the Cup |
| G1_Dex1_ArrangePlates | 1069 | Clear Plates（推断） |
| G1_Dex1_ArrangeTestTubes | 1004 | Arrange Test Tubes |
| G1_Dex1_ZipUp | 1006 | Zip Up |
| G1_Dex1_ColorArrangement | 1533 | Color Arrangement |
| G1_Dex1_Unlock | 970 | Unlock |
| G1_Dex1_DisconnectEthernet | 1025 | Disconnect Ethernet |
| G1_Dex1_ConveyorSorting | 1049 | Conveyor Food Sorting |
| G1_Dex1_FruitCollection | 1050 | Fruit Basket Collection |
| G1_Dex1_FoldTowel | 1053 | Fold Towel |
| G1_Dex1_OrganizeBookshelf | 1027 | Organize Bookshelf |
| G1_Dex1_FruitSorting | 1032 | Fruit Sorting |
| G1_Dex1_SpellRobot | 1018 | Spell robot |
| G1_Dex1_OrganizePencilCase | 1024 | Organize Pencil Case |
| G1_Dex1_OrganizeStationery | 1028 | Organize Stationery |
| G1_Dex1_StackBowls | 979 | Stack Bowls |
| G1_Dex1_StoreCups | 1025 | Stack Cups（推断） |
| G1_Dex1_OrganizeTools | 1032 | Organize Tools |
| G1_Dex1_PackDoll | 1060 | Pack the Doll |
| G1_Dex1_PackBag | 1067 | Pack Bag |
| G1_Dex1_PackPhone | 1016 | Pack Phone |
| G1_Dex1_StoreEarphones | 982 | Store Earphones |
| G1_Dex1_StorePaddle | 1047 | Store Racket |
| G1_Dex1_PaperCupStacking | 969 | Paper Cup Stacking |
| G1_Dex1_PickOutBatteries | 993 | Pick Out Battery |
| G1_Dex1_ToolboxStorage | 1064 | Toolbox Storage |
| G1_Dex1_PlugCharger | 1022 | Plug Charger |
| G1_Dex1_SyringeWaterTransfer | 1034 | Syringe Water Transfer |
| G1_Dex1_PlugInEthernet | 1009 | Plug In Ethernet |
| G1_Dex1_PlacePhotoFrame | 1041 | Place Photo Frames |
| G1_Dex1_RemovePinnedNote | 1026 | Remove Pinned Note |
| G1_Dex1_PourOutMedicine | 979 | Open Pill Bottle（推断） |
| **合计** | **33,276** | 169.3h / 18.28M 帧 |

- 审计结论：每任务约 1k 条，量级均衡；但**无显式五因子标签**，需要自建。公开“较小数据集”说法与当前实测不符（已全量公开）。
- 可补充混训数据：`G1_Dex1_DiverseManip_*256`（525+468 eps）、`G1_Dex1_Wipe_Table`（930 eps）、`G1_WBT_*`/`G1_Brainco_*`/`G1_Dex3_*` 等；`Z1_*` 与 `RoboCupFootball_Dataset` 属不同本体/场景，仅作视觉/技能正则或跨本体对照，谨慎直接用。
- 仿真资产：`unitreerobotics/unitree_sim_isaaclab_usds` 可用于 pivot/扰动/恢复原型（需验证物理与视觉保真度）。

### 3.2 每任务派生数据（I1 的核心资产）

1. **阶段图**：解析 `tasks_v2/{slug}/info.json` 的 `score_steps`（步骤名+分值）与 `generalization` 备注（human_1_note/human_4_note/unseen_object_note 等），生成任务阶段 DAG（如 HangCup: grasp_handle(50)→hang_on_mark(50)）。
2. **演示阶段标签**：用夹爪开合、EE 轨迹/速度、接触时长、视频关键帧 + VLM 伪标注，自动给 33k 演示打阶段时间戳，人工抽检 50 条/任务校准；产出 `(obs, task, stage, progress)` 数据集。
3. **失败/恢复片段**：从演示中的掉落/重抓/重放片段挖掘；用视频/状态做扰动合成（遮挡、物体位移、人手进入/推开）；配合辅助数据集和少量真机调试采集。
4. **离线鲁棒基准**：按五因子留出：①位置随机化；②叠加干扰物（从不相关物品库/辅助数据集采样）；③背景替换；④留出物体类别；⑤人为干扰回放/模拟（遮挡、推拉、手入镜）。
5. **动作统计画像**：每任务统计 pivot/腰/腿/腕变化幅度、夹爪事件频率、动作块平滑度，作为“哪些任务适合启用 pivot 残差/长 chunk”的依据。

## 4. 创新清单（总表，含优先级与停止条件）

| ID | 创新点 | 直接攻击的指标 | 证据锚点 | 实现成本 | 风险 | 优先级 | Kill / 继续判据 |
|---|---|---|---|---|---|---|---|
| I1 | 里程碑自验证 + 闭环恢复层（Milestone-Aware Recovery） | 成功率、步骤分、恢复率 | 步骤分高 6–10 分；长尾任务卡死；rubric 全公开；榜单静态 chunker | 中（基座微调 + 轻量验证器 + 规则/小模型恢复） | 验证器误触发、恢复数据不足、评测轮次少 | **P0** | 离线进度判别 AUC<0.85 或调试轮误触发导致下降>2% → 退回纯停滞检测+固定重试 |
| I2 | Pivot/下半身主动视角与扰动恢复（Active-Pivot） | 遮挡/未见识/干扰场景；Hang Cup、Organize 等 | `action.pivot[7]` shared；演示 pivot/waist 几乎恒定；遮挡泛化因子 | 中高（需确认语义+数据+安全约束） | 规则/安全/失稳；收益不确定 | **P1** | 规则不允许或仿真/调试无正收益 → 仅保留抬头微调或放弃 |
| I3 | 五因子定向数据引擎与课程 | 五类泛化场景总体 | 评测 5 因子；公开数据无因子标签；辅助数据充足 | 中 | sim-to-real gap、过增广 | **P1** | 离线鲁棒集提升但真机调试不升 → 收缩为背景/位置/干扰三类 |
| I4 | 单模型任务簇条件化/难任务专家化 | 长尾任务、平均分 | 模型逐任务冠军分散；Oracle +8.8；任务差异大 | 中（LoRA/采样/提示） | 规则单模型定义、过拟合任务名 | **P1** | 若需多模型/多端口加载专家且规则不允许 → 降级为平衡采样+任务提示 |
| I5 | 竞赛级服务与动作可靠性层 | 有效执行率、可信度、避免异常 | N 端口并发、状态隔离、时延波动/动作统计被记录 | 低 | 过度平滑、并发阻塞 | **P2（立即做）** | p95 时延超预算或平滑致成功率下降 → 关闭平滑仅保留校验/缓存 |
| I6 | 轻量进度/价值重排器 K-candidate Reranker | 步骤分、抗卡死 | DreamZero 世界模型第 3；候选重排成本可控 | 中高 | 时延倍增、分布外失效 | **P2** | 离线增益<1% 或时延超预算 → 蒸馏回单前向或放弃 |

后续轮次按「I5/I3（低成本）→ I4（基座）→ I1（主押注）→ I2（高差异化探索）→ I6（后置）」推进；每轮只深化/修剪，不推倒重来。

## 5. 三个重点创新的落地设计

### 5.1 I1：Milestone-Aware Recovery 规格

- **输入**：当前观测（头图+双腕图+状态）、任务 `language`（或从任务名映射的阶段图）、历史动作块与阶段置信度。
- **进度验证器**：小模型/共享编码器输出 32 任务 × 各自阶段的多标签状态：`p_stage[k]`（已完成置信度）、`p_fail`（卡死/掉落/偏离）、`p_occluded`（遮挡，供 I2 触发）。训练标签来自演示阶段对齐 + 失败合成；用多帧（如 `obs_delta_indices` 给 2–4 帧）提升时序判断。
- **控制逻辑**：
  - 正常运行：执行基座 `get_action` 返回的 action chunk（长度 T_a 按离线评测选）。
  - 触发条件（满足其一）：阶段在窗口 W 内无正进度且 `p_fail` 高；物体掉落/离开工作区；连续两个 chunk 动作方差过小（卡滞）；`p_occluded` 高且能见度阈值不满足。
  - 恢复动作：从恢复库选最小代价原语：① 重新接近/重抓（从演示检索相似成功片段初始化或策略条件化）；② 已抓取但放偏 → 抬起重放；③ 物体掉落 → 追踪检测并重置到桌面可达区；④ 遮挡 → I2 的抬头/侧倾或换腕相机；⑤ 不可恢复 → 保持/复位到安全位减少损坏并保住已有阶段分。
  - 保护：滞回（触发需连续 k 帧/多次确认）、冷却时间（触发后 N 步不重复打断）、动作幅值/速度限制、成功后强制回到基础策略。
- **训练/评估**：
  - 离线：阶段分类准确率/召回、误触发率（在成功演示上的假阳性）、恢复片段成功率、每任务期望步骤分。
  - 真机：先不计分单任务调试（优先 Plug In Ethernet / Hang the Cup / Unlock / Organize Stationery），再计分全任务。
  - 指标：平均成功率、平均步骤分、恢复触发率、恢复后成功率、每步时延 p50/p95/p99、动作异常率（范数/跳变/NaN）。
- **最小可行版本（1 周内）**：不做训练，先用规则检测（夹爪空抓检测 + 腕部目标丢失 + 长时无进展）+ 固定重试原语；确认在调试轮有效后再上学习型验证器。

### 5.2 I2：Active-Pivot 规格（先核实再投入）

1. **核实清单**：`example/example_policy.py` 如何填充 `action.pivot`；服务端是否执行 pivot；`control_space` 是否影响；仿真/真机限幅；规则是否允许移动/弯腰；G1 是否固定底座或带移动底盘（当前证据显示 G1 双足，`lower_body`=双腿+腰；pivot 的 `vx/vy/angle_z/height` 更像基座/高度/姿态目标，需以代码为准）。
2. **可用自由度评估**：统计 32 数据集与辅助数据（Wipe_Table、WBT）中 pivot/waist/base 的有效范围；若公开数据几乎为 0，则先在 `unitree_sim_isaaclab_usds` 中做小范围俯仰/高度/转向，再决定是否投入真机调试。
3. **最小原语**：`look_up(delta_pitch)`（腕部/头部视角补盲）、`lean_side(delta_roll)`（扩展可达/避遮挡）、`adjust_height(delta_z)`（桌面高/低目标）、`yaw_view(delta_yaw)`（侧向观察）；全部带软限幅、速率限制、回正与失稳监测（`lower_body` 姿态偏差/速度）。
4. **触发与安全**：只由 I1 的遮挡/够不到/扰动标志触发；默认 0 动作（保持演示分布）；连续执行不超过 H 步后强制回正；若关节/姿态超阈值立即回退到零残差。
5. **AB 评估**：固定 pivot vs 仅通过腰微调 vs 完整 pivot 原语；在遮挡/位置变化/人为干扰任务上比较成功率、步骤分、碰撞/倾倒率、时延。

### 5.3 I3：五因子数据引擎规格

- **因子标签 schema**：`{task, factor: [position, distractor, background, unseen_object, human], level, source}`。
- **增强算子**：
  - position：相机/物体位置裁剪平移（需保持手眼一致性，避免破坏接触帧）；
  - distractor：合成/贴图干扰物（从不相关物体库，避开关联语义）；
  - background：桌面/背景纹理与光照替换（保持阴影方向合理）；
  - unseen object：物体外观替换/类别留出（跨任务物体库 + 辅助数据集）；
  - human disturbance：视频手部遮挡贴片、物体被推开/旋转后的恢复片段（与 I1 恢复数据联合制作）。
- **课程**：先在原始演示训练，再按因子难度逐步混入；每任务保持至少 70% 原始数据，避免分布漂移。
- **评测**：离线按因子留出集 + 真机单任务调试（每因子优先挑 1–2 个高方差任务）。

## 6. 接口工程 Checklist（来自 unibot_submission README，检索 2026-12-27）

- [ ] 只声明模型真正需要的观测键（`obs_delta_indices` 同时决定传输键与历史帧）；`observation.language` 必须为 `[0]`；偏移为严格递增的 ≤0 整数；长度 1 也保留时间轴。
- [ ] `image_resize` 仅对 `obs_delta_indices` 中已声明的图像键设置，原生 [480,640]；非必要不放大，控制传输/预处理开销。
- [ ] `control_space` 二选一并只返回对应臂动作键；shared 键必须齐全：`meta.token`、`action.left_gripper`、`action.right_gripper`、`action.pivot`；数组带长度 T_a 的时间轴（除 token 外）。
- [ ] `action_chunk_size ≥ 1` 全网一致（token 无时间轴）；所有数组 dtype/形状/no NaN/无异常跳变。
- [ ] token 同时放 `metadata["token"]` 与每次 `get_action` 的 `meta.token`。
- [ ] 暴露 8765..8765+N−1 恰好 N 个端口；并发压测；每端口独立 `reset()` 与历史/缓存/随机状态；共享推理后端时做并发调度与请求隔离。
- [ ] 服务时延稳定：固定计算图/输入尺寸/批策略；监控 p50/p95/p99；必要时缓存/预热；避免首次调用冷启动拖尾。
- [ ] 动作可信：限幅、速率限制、异常裁剪（在不破坏接触阶段前提下）；避免统计上异常的动作分布（评测会记录并可能展示）。
- [ ] 版本与回放：确定随机种子；保存每 episode 观测键/动作块/阶段判定日志用于事后归因。

## 7. 参考实现草图（伪代码，非最终代码）

```python
# 1) 提交 metadata（示例，按实际模型裁剪）
metadata = {
    "control_space": "joint",  # 或 "ee"
    "obs_delta_indices": {
        "observation.images.cam_left_high": [0],
        "observation.images.cam_right_high": [0],
        "observation.images.cam_left_wrist": [-2, 0],
        "observation.images.cam_right_wrist": [-2, 0],
        "observation.state.left_arm": [-2, 0],
        "observation.state.right_arm": [-2, 0],
        "observation.state.left_gripper": [-2, 0],
        "observation.state.right_gripper": [-2, 0],
        "observation.state.left_ee_pose_gripper_base": [0],
        "observation.state.right_ee_pose_gripper_base": [0],
        "observation.state.lower_body": [0],
        "observation.language": [0],
    },
    "image_resize": {"observation.images.cam_left_high": [240, 320],
                     "observation.images.cam_right_high": [240, 320],
                     "observation.images.cam_left_wrist": [240, 320],
                     "observation.images.cam_right_wrist": [240, 320]},
    "action_chunk_size": 10,
    "token": TOKEN,
}

class MilestoneRecoveryPolicy:
    def reset(self):
        self.stage_conf = None
        self.recovery = None
        self.last_progress_t = 0
        self.cool_down = 0
        self.prev_chunk = None
        self.pivot_residual = zeros(7)
        self.t = 0

    def get_action(self, obs):
        task = obs["observation.language"]
        self.t += 1
        # 0) 基础策略：优先复用/批量前向（服务层保证时延稳定）
        base = self.base_policy.get_action(obs)  # 含 meta.token/shared keys
        if self.recovery is not None and self.recovery.active:
            action = self.recovery.step(obs)
        else:
            # 1) 进度验证（轻量头；可每 K 步执行一次或用缓存）
            prog = self.verifier(obs, task)  # {p_stage, p_fail, p_occluded}
            if self._stuck(prog, base):
                self.recovery = self._choose_recovery(prog, task, obs)
                action = self.recovery.step(obs)
            else:
                action = base
        # 2) 可选 I2：仅在遮挡/够不到时施加小范围 pivot 残差（需先确认规则/限幅）
        action = self._apply_pivot_residual(action, obs)
        # 3) 动作合法性/限幅/速率平滑 + token
        return self._sanitize(action, meta_token=TOKEN)
```

```python
# 多端口服务草图：共享权重，每端口独立会话
def serve(ports_8765_to_8765_plus_N_minus_1, weights):
    model = load_weights_once(weights)  # 固定图形/输入尺寸，预热
    sessions = {p: IsolatedSession(model) for p in ports}
    for p, session in sessions.items():
        start_thread(listen_on(p), handler=lambda obs, s=session: s.reset_if_new_episode(obs) or s.get_action(obs))
    # 并发注意：每个 session 的 history/reset/rng 互不相干；后端按需互斥/批处理；
    # 监控 p95/p99 与动作统计，日志按 port + episode 落盘。
```

```python
# I1 触发条件（最小规则版，后续用学习验证器替换/融合）
def is_stuck(prog, base_chunk, t, state):
    no_progress = (t - state.last_progress_t) > W_no_progress
    low_conf_fail = prog["p_fail"] > tau_fail and prog["p_stage_max"] < tau_progress
    small_motion = action_norm(base_chunk) < eps_motion  # 卡滞
    dropped = prog["p_drop"] > tau_drop
    return (no_progress and (low_conf_fail or small_motion)) or dropped
# 恢复动作优先级：重抓 > 重放 > 找回掉落物 > 抬头/换视角(I2) > 安全保持
# 触发需滞回：连续 k 次命中 + 冷却 N 步；成功后自动回基础策略。
```

## 8. 分阶段路线图与实验矩阵

| 阶段 | 时间 | 工作 | 交付/验收 |
|---|---|---|---|
| P0 规则与接口审计 | 第 1 周 | 人工读飞书规则；跑 `example_policy` 本地回环；确认 pivot/动作语义与限幅；抓齐 32 任务 info.json | 规则疑点清单关闭；32×score_steps 结构化 JSON；离线 obs/action 校验器 |
| P1 基线与评测壳 | 第 1–2 周 | 部署 1 个开源基座（优先权重可得且 5B 级可并发者）；实现自测 harness（离线演示回放 + 扰动留出集 + 动作/时延统计）；申请 1 个不计分单任务调试名额 | 基线逐任务成功率估计；服务 p95 时延；动作分布画像 |
| P2 数据引擎与条件化（I3/I4） | 第 2–4 周 | 阶段标签自动对齐；五因子增强/留出基准；平衡采样 + 任务簇提示/LoRA | 离线鲁棒基准提升；单任务调试验证 ≥1 个高方差任务 |
| P3 恢复层 MVP（I1） | 第 3–5 周 | 规则版卡死/掉落检测 + 重试原语；接入主服务；高方差任务优先 | 恢复触发率/误触发率；调试轮成功率/步骤分提升 |
| P4 学习型验证器 + pivot 探索（I1/I2） | 第 4–6 周 | 阶段验证器训练/蒸馏；仿真中验证 active-pivot；小范围残差 | 验证器 AUC/误触发；pivot AB 结果；安全边界压测 |
| P5 计分多任务冲刺（I5/I6） | 第 6 周+ | 全 32 项集成、并发压测、时延/动作平滑调参；评估是否加轻量 reranker | 计分榜提交；逐任务归因与下一轮修剪 |

**实验矩阵（逐项加消融，均记录平均成功率/步骤分/时延 p95/动作异常率/触发率）**：
1. B0：开源基座直接微调（32 任务联合）；
2. B1：B0 + 平衡采样/任务提示（I4 基础版）；
3. B2：B1 + 五因子增强课程（I3）；
4. B3：B2 + 规则版进度/恢复 MVP（I1-lite）；
5. B4：B3 + 学习型验证器与恢复策略（I1-full）；
6. B5：B4 + 小范围 pivot 主动视角（I2，条件启用）；
7. B6：B5 + 候选动作重排（I6，离线优先）；
8. 服务层 I5 作为公共底座贯穿所有版本，单独做“无平滑/有校验/有缓存”对比。

## 9. 风险登记与待核实问题

### 9.1 风险登记

| 风险 | 影响 | 缓解 | 触发回退 |
|---|---|---|---|
| 规则禁止 pivot/外部数据/多适配器/状态机封装 | 方案不可提交或判违规 | 先人工核实规则与示例；核心 I1 保持单 Policy 纯封装、不新增端口；I2/I4 设开关 | 关闭违规模块，仅保留纯基座+服务层 |
| 验证器误判打断成功流程 | 成功率下降 | 低误触发阈值、滞回/冷却、只在停滞/掉落多帧确认后触发；成功演示假阳性离线门禁 | 降到规则版最小恢复或关闭 |
| 恢复动作损坏场景/物体 | 当前与后续步骤分丢失 | 恢复库限幅/慢速接近/安全位；不可恢复时保分 | 仅保留“保阶段分”安全保持 |
| Pivot 失稳/碰撞/相机抖动 | 真机故障或分数下降 | 小残差+速率/姿态限幅+回正；先仿真后真机；默认零残差 | 完全禁用 pivot，保持演示分布 |
| 合成增广 sim-to-real 差距 | 离线好真机差 | 因子留出评测、原始数据≥70%、优先外观/背景/干扰类增广 | 收缩增广范围 |
| 多机并发时延抖动/状态串扰 | 超时、结果不可信 | 独立会话状态、后端并发队列、固定输入预算、压测与 p95 门禁 | 降 chunk 计算/共享缓存策略，回退到每端口独立进程 |
| 任务名/语言改写导致条件失效 | 路由/阶段图错配 | 语义相似度映射到 32 任务而非精确字符串；文本增强 | 退化为无任务条件统一策略 |
| 真机调试轮次有限 | 无法充分迭代 | 先离线/仿真筛选，再申请不计分单任务调试；日志复用 | 聚焦 3–5 个高方差任务验证再全量 |

### 9.2 必须人工/官方确认的问题（阻塞项）

1. 飞书参赛手册正文：是否允许使用开源预训练基座与外部/辅助数据？是否允许对基座做微调并提交权重的远程服务？
2. “单个 Policy/单模型”的边界：任务条件化、LoRA 专家路由、动作重排器、验证器是否视为同一模型？是否允许多 checkpoint？
3. `action.pivot[7]` 的真实语义、单位、限幅、是否真的执行；joint/ee 两种控制空间下 pivot 行为是否相同；G1 是固定站姿还是可移动底座。
4. 计分多任务评测次数/排期规则；不计分单任务调试次数；N（测试机器人数量）与单 episode 超时/步数上限。
5. 评测对时延/动作统计的硬性门槛与异常判定规则（README 只说可能记录并展示）。
6. 五类泛化场景在测试中的具体比例与任务分配；是否存在 specialist 榜单（leaderboard_data.json 有 `specialist: []` 字段）。
7. 32 任务 info.json 的 slug 全表与 score_steps 完整抓取（当前仅 toolbox_storage、hang_the_cup、fold_towel 成功；部分请求被 WAF/522 拦截）。

## 10. 下一轮（第 2 轮）具体动作

1. 解决规则阻塞：用浏览器/人工读取飞书手册与 GitHub `example_policy.py`/服务端代码，把 9.2 的 1–6 项变成明确结论并更新本清单（必要时剪掉 I2/I4 违规部分）。
2. 抓齐 32 个任务 `info.json`（WebFetch/换 UA/离线镜像），产出 `task_rubric.json`（阶段、分值、泛化备注、示例视频）。
3. 选型基座：按权重可得性、许可、显存/时延（N 并发）对比 Spirit-v1.5、MolmoAct2、WALL-OSS-0.5、GR00T N1.5，锁定 1 主 1 备。
4. 启动 P1 基线：本地 `example_policy` 回环 + 自测 harness + 离线阶段标注原型（先做 Hang the Cup / Plug In Ethernet / Unlock 三个任务）。
5. 评估 I1 MVP：构造规则版卡死/空抓/掉落检测与恢复原语，测离线假阳性率，为首次不计分单任务调试做准备。
<!-- ARTIFACT:END -->
