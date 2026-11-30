<!-- IDEA:START -->
**灵感词**：最小可行产品、数据集构建、语义地图

**继承关系**：本轮是「UniBot 创新点研究」的第 1 轮。旧想法区（DVR-v21 的 IP-554~IP-565「隐私-力-位姿公证层」）针对的是评估反作弊/仿真内核共谋问题，与 UniBot 真机泛化评测的任务定义不匹配，本轮整体修剪。移植三个内核：(1) 力/接触物理锚 → 并入 IP-U-06 的接触可观测性；(2) 刚性变换残差一致性 → 并入 IP-U-02 槽位跟踪的位姿自检；(3) 跨锚点审计思想 → 弱化为 IP-U-04 干扰检测的「多信号互证」。其余（隐私投影、公证账本、硬门体系）在本赛题无收益，裁撤。创新点以 IP-U-xx 重新编号，后续轮次在此清单上深化与修剪，不推倒重来。

**直觉与动机**：

1. **「最小可行产品」→ 步分套利**：本轮核实发现每任务的得分点（2~5 步、合计 100 分）在官网 tasks_v2 JSON 中完全公开，且 11/32 任务首步≥50 分（首步多为「抓住X」）。榜单按平均成功率与步骤分综合排序——这意味着「稳定 reach-grasp」能兜住一个分数地板，期望分最大化≠任务成功率最大化。MVP 战略 = 先用一个「单模型、抓取优先、接口达标」的最小系统上榜，用 32 任务×得分点的公开漏斗定位 ROI 最高的短板，再决定数据与算力投向。参赛从一次豪赌变成带真实反馈的爬山。

2. **「数据集构建」→ 评测对齐的数据闭环**：官方 32K 演示（每任务约 1000 条、30fps、LeRobot v3.0、AV1 视频）是成功轨迹的静态快照，而评测刻意在 5 个泛化轴上偏离训练分布（unseen_object 变体如「缺少红色杯子和塑料架子」，human 干扰如「把叠完的毛巾翻开」「将插头拔起」）。两个非对称数据杠杆：(a) 失败挖掘——runs 页提供每次评测视频，把失败 episode 按得分点切段归因、定向增广；(b) 语言不变性——observation.language 原样进模型，指令改写增广是近乎免费的泛化分。

3. **「语义地图」→ 桌面语义槽位地图（SSM）**：五轴泛化（位置/干扰物/背景/未见物品/人为干扰）本质都是像素分布漂移，而任务结构高度规则：固定桌面、已知物体类别、2~5 个得分点。把观测抽象为以桌面为参照的槽位表（名称、6D 位姿、开合状态、抓取 affordance），策略条件于槽位而非像素——对背景/位置/干扰物天然不变，未见物品经「语言嵌入+几何描述」落入已知语义空间。两个被低估的模态杠杆：数据集 head_stereo_left/right 为已校正双目（免标定深度）；v21 移植的位姿一致性残差可作槽位跟踪自检。

**关键洞见**：这个榜单奖励「期望分」而非「炫技」。32×(2~5) 个公开得分点是一张稀疏但完全公开的奖励表——把它当第一等优化对象（训练目标、数据采样权重、模型路由依据）的参赛者不会多，这是本轮认定的信息差。

**本轮最大风险**：①榜单页仍是 "Coming Soon"，「榜首成功率不到 30%」的用户前提无法公开核实，瓶颈判断（H1 接触密集精细操作 / H2 干扰恢复 / H3 未见物品 / H4 指令措辞漂移）带推测成分；②排名公式中成功率与步骤分的权重写在飞书手册里，本轮抓取失败——若步骤分权重很低，IP-U-01 的前提被削弱。下轮优先通过注册账号、Discord/社区渠道补齐这两点。

**一句话押注**：把公开的得分点表当作第一等优化目标——IP-U-01 步分套利打底、IP-U-02 语义槽位地图扛五轴泛化，是当前最值得押注的组合。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot-V1 创新点研究 · 第 1 轮（灵感：MVP / 数据集构建 / 语义地图）

## 0. 赛事实况核查（以下链接均检索于 2026-11-30）

| # | 事实 | 来源 |
|---|---|---|
| F1 | UniBot-V1 挑战赛：Unitree G1 平台，32 项真实桌面任务（抓取/放置/双手协调），32000 条演示、169 小时数据；榜单按平均成功率+步骤分综合排序 | [官网首页](https://unibot.unitree.com) / [挑战赛页](https://unibot.unitree.com/challenges.html) |
| F2 | 任务难度分布 12 易 / 12 中 / 8 难；每任务 2~5 个得分点合计 100 分；32 任务 slug 与 info.json 完全公开（含双语指令、得分点、泛化变体注记） | [tasks_v2/{slug}/info.json](https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json)（自 challenges.html JS 提取，共 32 个） |
| F3 | 泛化标注：unseen_object 覆盖 23/32 任务（变体多为移除已训练物品，如 HangCup「缺少红色杯子和塑料架子」）；human 干扰覆盖 30/32 任务（human_1/human_4 有注记，行为含 mid-episode 移动目标物、撤销已完成步骤：拉链拉开/毛巾翻开/插头拔起/外壳盖移开） | 同 F2，32 个 info.json 聚合 |
| F4 | 提交接口：`control_space` joint/ee 互斥；观测含 4×RGB(480×640)+双臂 7-DoF+EE 位姿+夹爪 1-DoF+lower_body[15]+语言指令；`obs_delta_indices` 决定传哪些键与帧堆叠；`image_resize` 可降采样；`action_chunk_size`；N 台评测机器人=N 个连续端口(8765+)；每步响应延迟与动作统计被记录并可能随结果公布（「信用分」） | [github.com/unitreerobotics/unibot_submission README](https://github.com/unitreerobotics/unibot_submission) |
| F5 | 数据集：LeRobot v3.0，AV1 视频 30fps；每任务约 1000 episodes（PlugCharger 实测 1022 条 / 463,451 帧 ≈ 15s/条）；**head_stereo_left/right 为已校正双目**；Dex1 夹爪（1-DoF，开合范围 5.5→0.0）；另有 torso/D435 位姿、base_command、pivot 等扩展状态 | [HF Collection](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset) / [G1_Dex1_PlugCharger meta/info.json](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugCharger/blob/main/meta/info.json) |
| F6 | 排行榜页与运行记录页当前均为 "Coming Soon"，尚无公开成绩 | [leaderboard](https://unibot.unitree.com/leaderboard.html) / [runs](https://unibot.unitree.com/runs.html) |
| F7 | 详细规则在飞书手册（中/英两版），JS 渲染导致本轮未抓到正文；**排名公式权重未知** | challenges.html 内链：scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh（中）/ ZNHIdaGx0oPOlBxNVxkcswqqnnh（英） |

> 注：用户前提「榜首成功率不到 30%」目前无法公开核实（F6），本轮按「待验证前提」使用；瓶颈判断均为推断并标注强度。

## 1. 计分结构拆解（IP-U-01 的证据基础）

32 任务得分点聚合（来自 F2）：

- 步数分布：2 步×11 任务、3 步×14、4 步×5、5 步×2；
- **11/32 任务首步≥50 分**，且首步几乎都是「抓住/拿起目标物」：HangCup(50)、PackDoll(50)、OrganizeBookshelf(50)、ZipUp(50)、StorePaddle(50)、ConveyorSorting(50)、RemovePinnedNote(50)、SyringeWaterTransfer(50)、PourOutMedicine(50)、DisconnectEthernet(50)、FruitCollection(50)；
- 硬任务（8 个）步数更多、后置步骤（插入/对准/折叠）分值占优：ToolboxStorage(4 步)、FoldTowel(5 步)、StoreEarphones(4 步)、PackBag(4 步)。

**推论**：若排名公式对步骤分有实质权重，则「全任务稳定 reach-grasp + 尽力后置步骤」的策略存在一个可计算的分数地板；IP-U-01 的 MVP 就是为占据这个地板设计的。

瓶颈假说（推断，待榜单公开后校准）：
- H1 接触密集精细操作是丢分主因：PlugCharger/PlugInEthernet/Unlock/ZipUp/FoldTowel/OpenPillBottle/SyringeWaterTransfer/StoreEarphones 等 Hard 任务需要插拔、拉链、拧盖、折叠，SFT 策略通常在此类任务上成功率骤降；
- H2 人为干扰恢复：human 变体含「撤销已完成步骤」，开环执行 action chunk 期间世界已变（F3+F4 的 chunk 机制放大该弱点）；
- H3 未见物品：unseen 变体是「移除已训练物品」→ 模型必须对缺失/替代物品重识别与重规划，而非仅识别新物体；
- H4 语言措辞漂移：评测指令与训练指令措辞可能不同（手册未核实）。

## 2. 创新点清单（持续迭代；本轮 v1 建 7 项，★=本轮灵感词直接驱动）

### IP-U-01 ★ MVP 步分套利与任务分层
- **动机**：F2 的公开得分点表 + F1 的综合排序 → 步骤分存在地板；先上榜收集真实「任务×得分点」漏斗，是唯一能校准一切后续投入的信息源（F6：榜单未公开，先发占位有信息价值）。
- **与现有方案差异**：常规打法是全任务端到端 SFT 后一次豪赌；本方案把 32×(2~5) 得分点表当奖励塑形（reward shaping）与资源分配依据，按「步分增益/工程小时」排序 backlog。
- **技术可行性**：高，纯工程。最小系统 = 小型 VLA（0.5B~3B 级，如微调 OpenVLA/pi0-mini/ACT 系）+ 指令分段 + 共享 reach-grasp 技能先验。
- **所需资源**：官方 32K 演示、参赛 token、1×A100/4090 级节点、F4 接口实现。
- **落地步骤**：① 用 32 个 info.json 生成得分点表与任务画像；② 训练 MVP（优先含 11 个「首步 50 分」任务的成功轨迹）；③ run_server/run_client 全链路验证（含 N 端口方案）；④ 上榜，从 runs 页导出步分漏斗；⑤ 重排 backlog。
- **风险**：排名公式若以成功率为主，地板价值下降（缓解：MVP 本身也是成功率基线，不浪费）；MVP 触顶后需无缝升级为完整 VLA。

### IP-U-02 ★ 桌面语义槽位地图（Semantic Slot Map, SSM）
- **动机**：五轴泛化=像素分布漂移（H3 的 unseen 变体甚至是「物品消失」）；任务结构规则（固定桌面、类别已知、2~5 步），中间表示的收益/成本比极高。策略条件于槽位而非像素，对背景/位置/干扰物天然不变。
- **与现有方案差异**：主流 VLA（π0/GR00T/OpenVLA 系）直接条件于 RGB；本方案在「通才单模型」约束内加一个显式场景中间层，属于 VLA+结构化表示的混合路线，而非纯端到端。
- **技术可行性**：中高。开集分割（Grounded-SAM2 级）+ 双目深度（F5：head_stereo 已校正，SGBM/轻量 RAFT-Stereo 免标定）+ 桌面坐标系配准 → 槽位表；6D 位姿用跟踪式方法（如 FoundationPose 级或 ICP 精化）。v21 移植内核：跨帧位姿一致性残差作跟踪自检。
- **所需资源**：数据集回放即可离线训练/标定；SSM 增量更新预算 ≤30ms/帧（异步 1~5Hz，不必每帧全量）。
- **落地步骤**：① 离线在 32K episodes 上验证槽位跟踪精度；② 槽位 token 化（[名称嵌入, xyz, 状态, affordance]）经 cross-attention/prefix 拼入 VLA 条件；③ 消融：像素-only vs +SSM 在 5 泛化轴的成绩。
- **风险**：透明/细长物体（试管、注射器、充电线）分割与深度失败（缓解：SSM 与像素通路并行、可学习门控融合，SSM 失效时退化回端到端）；模块误差传播（缓解：位姿一致性自检 + 置信度输出）。

### IP-U-03 ★ 失败挖掘 + 语言改写数据引擎
- **动机**：评测分布刻意偏离训练分布（F3）；官方数据只有成功轨迹与固定话术。两个杠杆：(a) 失败挖掘——每次预约评测的 runs 视频按得分点切段、归因（卡在哪个得分点）、定向增广/上采样；(b) 语言不变性——`observation.language` 原样进模型，用 VLM 对 32 条 en_desc 做规模化改写（同义、口语化、中文混入等），训练时随机采样。
- **与现有方案差异**：多数参赛者直接 SFT 官方数据；本方案构造「评测对齐」的数据闭环：失败模式驱动采样权重 + 指令不变性增广，把有限的评测配额变成数据资产。
- **技术可行性**：高（数据工程 + 少量 VLM API 调用）。
- **所需资源**：评测配额（需预约，F4 流程）、runs 视频、VLM API。
- **落地步骤**：① 搭 episode 记录与得分点切分器；② 建失败归因表（任务×得分点×失败模式）；③ 语言增广管线（32 条种子指令→数百变体）；④ 数据混合比例随榜单漏斗动态调整。
- **风险**：评测配额有限→失败样本积累慢（缓解：本地 LeRobot 回放 + Dex1 近似仿真预筛失败模式）；增广指令若与评测指令分布不符则收益有限。

### IP-U-04 SSM 驱动的干扰检测与 chunk 中断重规划
- **动机**：F3 证实 human 变体含 mid-episode 物体移动与已完成步骤撤销；F4 的 action chunk 机制（一次返回 T_a 步顺序执行）使开环执行对干扰钝感。SSM 槽位变化检测 → 立即截断当前 chunk、重估子目标、重规划。
- **与现有方案差异**：端到端 VLA 只能等下一轮观测被动纠偏；显式「预期槽位 vs 观测槽位」差分给出可解释、低延迟的中断信号，且不增加接口负担（仍在 get_action 内）。
- **技术可行性**：中高。检测器即 SSM 本体（复用 IP-U-02）；需区分「人手在场」与「槽位异常变化」（人手分割 + 变化持续时间窗）。
- **所需资源**：同 IP-U-02；本地用 run_client 改造的干扰注入桩即可验证。
- **落地步骤**：① 定义槽位状态转移预期（子目标相关槽位才监控）；② 中断条件 = 槽位位移>阈值 ∨ 已完成子目标被撤销 ∨ 人手入镜且目标槽位变化；③ 重规划 = 重新分段指令 + 从当前子目标恢复。
- **风险**：误触发打断正常执行（缓解：变化持续性窗口 + 与子目标相关性过滤）；重规划本身引入延迟（缓解：仅在 chunk 边界或异常时全量重规划）。

### IP-U-05 接口 / 延迟 / 信用分工程
- **动机**：F4 每步延迟与动作统计被记录并可能随结果公布；带宽是硬约束——4×(640×480×3) 原始帧 ≈3.7MB/步，`image_resize` 降到 240×320 省 4 倍，`obs_delta_indices` 只传必需键；N 机器人=N 端口，重模型需共享后端（并发 + 按端口状态隔离）。
- **与现有方案差异**：多数队伍把接口当「跑通就行」；本方案把延迟预算当一等设计约束，反向决定模型选型（如每步前向 >500ms 的 7B 模型可能不可用）与 chunk 大小调度。
- **技术可行性**：高，纯工程。步骤分不受影响的前提下，信用分稳定性可能成为同分裁决项。
- **所需资源**：1 台推理机；msgpack/websockets 栈（F4 requirements）。
- **落地步骤**：① 延迟预算表（传输/编码/前向/执行）；② 模型量化与 chunk 尺寸扫描；③ N 端口共享后端（异步批处理 + per-port 状态字典）；④ 长稳测试（延迟 p50/p95、异常率）。
- **风险**：低。唯一风险是过度工程挤占模型侧时间（缓解：IP-U-01 的 backlog 排序约束）。

### IP-U-06 双通路混合：VLA 语义策略 + 位姿伺服抓取兜底
- **动机**：11/32 任务首步=「抓住X」（≥50 分）；Dex1 是 1-DoF 开合夹爪（F5），抓取无需灵巧手内操作——「SSM 6D 位姿 + 预定义抓取元语 + 视觉伺服」可把这类子步骤做成高可靠兜底，把 VLA 容量留给长尾（插拔/拉链/折叠）。
- **与现有方案差异**：通才赛道要求单模型，但「单模型≠单一前向路径」：一个策略类内部可按置信度路由（VLA 主路 / 伺服兜底路），对外仍是同一 policy 类。
- **技术可行性**：中。需要真机标定或数据集驱动的相机-臂标定（若自建 G1 开发环境则更稳）；路由错误比单一端到端更糟，需置信度门控与超时回退。
- **所需资源**：自建 G1 或与主办方沟通的标定途径（开放问题）；SSM（IP-U-02）。
- **落地步骤**：① 用数据集 episodes 回放标定 head/wrist 相机与臂的变换；② 实现抓取元语（reach→pre-grasp→close→lift）；③ 置信度路由（VLA 输出与 SSM 几何一致性作为门控信号——吸收 v21 刚性残差内核）；④ 仅对「抓取型得分点」启用兜底。
- **风险**：标定误差直接变成抓取误差；与「通才」评审口径的相容性需确认（接口层面完全合规，F4）。

### IP-U-07（预留槽位，低优先）基于 SSM 槽位转移的步分自评估器
- **动机**：若能自评估当前 episode 的得分点完成状态，就能驱动 IP-U-03 的自动归因与 IP-U-04 的恢复决策，未来还可做测试时搜索（best-of-n 按步分期望重采样）。
- **差异**：把「得分点表」（公开信息）变成模型可学习的进度判别器——目前未见有队伍公开此做法。
- **可行性**：中；需得分点级标注（可从演示轨迹按规则自动切分）。
- **下轮展开**：与「奖励模型/过程奖励」类灵感词天然衔接。

## 3. 核心算法骨架（IP-U-02 + IP-U-04）

```
Algorithm: SSM_Update（异步，1~5Hz）
Input: I_head_L/R（已校正双目）, I_wrist_L/R, s_arm, l_instr, SSM_{t-1}
Output: SSM_t（槽位表）, alert（干扰告警）
1.  D ← StereoDepth(I_head_L, I_head_R)              # 免标定深度
2.  M ← OpenVocabSeg(I_head_L, l_instr_objects)      # 开集分割（指令相关类别优先）
3.  for each slot k in SSM_{t-1}:
4.      p_k ← Track(M, D, s_arm)                     # 跟踪 + 深度反投影 → 6D
5.      ε_k ← ||p_k - Pred(SSM_{t-1}.k)||            # v21 移植：位姿一致性自检
6.  new ← Reconcile(M, SSM_{t-1}, l_instr)           # 未见/缺失物品重识别（H3）
7.  SSM_t ← AssignSlots(M, D, new, ε_k < τ_pose)
8.  alert ← InterferenceDetect(SSM_t, SSM_{t-1}, current_subgoal)
     # 条件：目标槽位位移>τ_d 持续 W 帧 ∨ 已完成子目标被撤销 ∨ 人手分割∩目标槽位变化
9.  return SSM_t, alert

Algorithm: Policy_Step（每步 get_action）
Input: obs, SSM, chunk_buffer
Output: action chunk
1.  if chunk_buffer 非空 且 ¬alert: return chunk_buffer.next()   # 低延迟快路
2.  tokens ← SlotTokens(SSM)                          # [名称嵌入, xyz, 状态, affordance]
3.  z ← VLA_Backbone(obs.images_wrist, tokens, obs.language)
4.  if ConfRoute(z, SSM) ≥ τ_conf:                    # VLA 主路
5.      chunk ← VLA_Head(z)
6.  elif subgoal ∈ GraspType:                         # 伺服兜底路（IP-U-06）
7.      chunk ← GraspPrimitive(SSM.target_pose, s_arm)
8.  else: chunk ← VLA_Head(z, fallback=True)
9.  return chunk
```

复杂度：SSM 异步更新与策略前向解耦；快路（chunk 复用）<1ms；兜底路为几何计算 <5ms；全链路延迟由 VLA 前向决定（IP-U-05 预算管理）。

## 4. 实验设计（本地可执行验证路径）

| 实验 | 方法 | 指标 | 通过判据 |
|---|---|---|---|
| E1 SSM 离线精度 | 32K episodes 回放（head 双目+腕相机+状态），人工抽检 32 任务×10 条 | 槽位 6D 误差、身份切换率、缺失物品重识别率 | 6D 误差 <2cm/10°；重识别率 >80% |
| E2 干扰恢复 | 改造 run_client 作干扰注入桩（mid-episode 槽位平移、撤销子目标），对比 开环 chunk vs IP-U-04 | 每任务步分达成率、恢复成功率、误触发率 | 干扰场景步分提升 ≥15%，误触发 <5% |
| E3 MVP 基线 | 小型 VLA（0.5B~3B）SFT 官方数据 → run_server/run_client 全链路 | 32 任务步分漏斗、每步延迟 p50/p95 | 首步≥50 分的 11 任务首步达成率 >70% |
| E4 语言鲁棒性 | 指令改写集（IP-U-03）上评测 MVP | 改写指令 vs 原指令成功率差 | 差距 <5% |
| E5 路由消融 | VLA-only vs +伺服兜底（IP-U-06） | 抓取型得分点成功率、路由错误率 | 抓取得分点 +10%，路由错误 <2% |

## 5. 风险表

| 编号 | 风险 | 等级 | 缓解 |
|---|---|---|---|
| R-U-01 | 排名公式中步骤分权重未知（F7 手册未抓到），IP-U-01 前提可能被削弱 | 高 | 下轮经注册账号/社区核实；MVP 同时是成功率基线，不浪费 |
| R-U-02 | 榜单未公开，「榜首<30%」前提未核实，瓶颈 H1~H4 可能错位 | 高 | 先发 MVP 收集真实漏斗；每轮用 runs 数据校准假说 |
| R-U-03 | 透明/细长物体（试管、注射器、线缆）致 SSM 失败 | 中 | SSM 与像素通路门控融合，失效退化回端到端 |
| R-U-04 | 干扰检测误触发打断正常执行 | 中 | 持续性窗口 + 子目标相关性过滤（E2 验证） |
| R-U-05 | 评测配额有限，失败挖掘数据积累慢 | 中 | 本地回放+近似仿真预筛；每次评测最大化信息收益 |
| R-U-06 | 无自建 G1，IP-U-06 标定困难 | 中 | 数据集回放标定；或申请/租借真机（开放问题） |
| R-U-07 | 服务器 N 端口并发下延迟抖动伤信用分 | 低 | IP-U-05 共享后端 + 长稳测试 |

## 6. 开放问题（下轮验证钩子）

1. 排名公式：成功率与步骤分权重、是否按任务难度加权（来源：飞书手册，需账号或社区渠道）；
2. 评测配额与频次（每模型可预约次数）、每次评测的任务抽样方式；
3. 评测指令措辞与训练数据指令的一致性（H4）；
4. 通用 VLA 基线（π0/OpenVLA/GR00T 系）在该数据集上的公开复现成绩——下轮检索 Discord/GitHub/论文；
5. 「通才」评审口径对混合路由（IP-U-06）的接受度；
6. 任务 T13 slug(organize_test_cube) 与英名(ArrangeTestTubes)不一致等数据细节，构建任务画像时需人工校对。

## 7. 信息来源汇总（检索日期均为 2026-11-30）

- 官网首页/挑战赛/榜单/运行记录：https://unibot.unitree.com（index/challenges/leaderboard/runs.html）
- 32 个任务详情 JSON：https://unibot.unitree.com/tasks_v2/{slug}/info.json（slug 清单提取自 challenges.html 内嵌 JS）
- 提交接口模板：https://github.com/unitreerobotics/unibot_submission（README + example/）
- 数据集合集：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset（32 个 G1_Dex1_* 数据集）
- 数据格式样例：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugCharger（README.md、meta/info.json）
- 规则手册（未能抓取正文）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh（中）、https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh（英）

**本轮一句话押注**：把公开的 32×(2~5) 得分点表当第一等优化目标——IP-U-01 步分套利打底、IP-U-02 语义槽位地图扛五轴泛化，是当前最值得押注的组合。
<!-- ARTIFACT:END -->