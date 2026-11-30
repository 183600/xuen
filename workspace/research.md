<!-- IDEA:START -->
**灵感词**：实时性、边缘计算、云边协同

**继承关系**：状态文件上一轮为第 5 轮（灵感词：大语言模型/结构优化/小样本学习，IP-U-01~19 有效 17 项）。本轮为第 6 轮，在其上「深化+修剪」：

1. **IP-U-19 升格改名**：「异步双速适配层」→「云边协同双速服务架构」，升 P0——本轮三个灵感词全部收敛到这一个提交级模块：滚动计划队列、陈旧度预算、事件失效协议、deadline 兜底、≤10ms 边缘核。
2. **IP-U-04 获得实时性下界**：反应时延界 L_react 推导证明「反应式防御」在情景 A（Δ≈T_a）下物理上不可能——防御设计从「反应」重构为「预测」（SSM 外推+保护行为原语）。
3. **IP-U-15 改执行模式**：在线孪生预演每步执行因时延出局，改为「云侧离线剧本 + 边侧查表」。
4. **IP-U-16 明确在线 VLM 云边分工**：VLM 属性抽取只在「新物体出现」事件触发（低频），结果写缓存、运行时 μs 级查表——小样本检索路径与时延预算兼容。
5. **修剪清单（无新增项、无退役，有效仍 17 项）**：三个设计选项因时延账出局——在线 LLM/VLM 每步推理、在线孪生预演每步执行、骨干每步前向（Δ<100ms 情景）——分别退到离线编译、离线剧本、缓存/滚动计划。

**直觉与动机**：

1. **「实时性」→ 本轮把「快」从形容词变成三个可计算的量。** (a) **反应时延界** L_react = chunk 剩余时间 + Δ + T_infer：若评测按整 chunk 执行（Δ≈T_a，WLA 默认 chunk 30@30fps=1s），干扰发生后最坏约 2.3s 新动作才落地——而人类干扰（拨/推/拿走）在 0.3~0.8s 内完成，**反应式防御物理上不可能**，必须预测（SSM 轨迹外推 + IP-U-16 的 human_note 规则模板触发保护行为）；(b) **陈旧度** τ_stale：静态任务（27/32）对 τ_stale 不敏感（物体不动），human 轴致命——θ_serve 成为防御正确性核心参数，E26 用孪生校准；(c) **边缘核预算**：SSM 增量更新+KG 查表+双护栏+重采样合计 ≤10ms——**反射弧不需要穿过 6B**，这是本轮最重要的工程定理（§2.12）：骨干可缓存、可陈旧、可失败，反射弧失败时边缘核降级运行（SafeHold+尾段继续），不会零分。

2. **「边缘计算」→ 选手侧服务就是「边」，官方底座/LLM/世界模型都是「云」。** 官方 challenges 页确认提交模式：「评测系统自动连接你的模型服务」（F46）——我们的 API 被评测端调用，**Δ 分布从自家服务日志直接可测**（不再依赖手册，E25 首日即可做，这是全赛题信息价值最高的一次测量）；而 unifolm-wla 的 docs 目录只有 4 份文档（动作规范×2+训练×2），**没有任何部署/推理/时延文档**（F50）——官方把「底座→提交服务」一段完全留白。arXiv 本轮检索显示这条线是 2026-11 热点（SR-VLA 2611.22356 预测输入前瞻+KV 缓存修复、JEPA-Tuner 2611.29096 训练策略容忍异步执行、2611.36267 闭环时延预算分析、2608.00569 时延容忍云边协同 VLA、DelayOPSD 2611.30534 同步教师自蒸馏→实时异步策略），但没有任何一篇在「固定 T_a 形状+评测方调度节奏未知」的评测 API 约束下做提交级服务——矩阵 v3 的第二空白格（§3），属于 IP-U-19，先做先得。

3. **「云边协同」→ 官方生态自己就在云边化，而且「云」的半边免费开放。** 本轮三个官方新事实：①WMA-0-Base 的 gate 变为 **auto**（接受条款自动放行，F48）——开放问题 18 部分解除，IP-U-15 供给链第①级通；②HF 上 UnifoLM_G1_Dex1_Dataset 集合扩到 **110 项**，约 40 项为 11 月 12~20 日新建（Assemble_Stool 1000ep/2.84M 帧/26.3h、Wash_Cherries 等，全是 G1+Dex1、640×480、30Hz、头双目+腕单目——与挑战同模态，F47a）；新 schema v3.0 给出 ee_pose（base/torso 双参考系）、state_torso/state_d435、IR 腕相机，且官方用 **VLM 末帧质检**筛数据（F47b，既是质量信号也是「官方认可 VLM 做数据 QC」的范式背书）；③新官方仓库 unitree_robotskills（今天仍在推送，F49）：GPT-6 Astra 云脑+SKILL.md+SDK2/DDS 边侧工具的技能框架（五子棋/象棋/三明治/导航），其 r1d_chess 的标定工具、r1d_sandwich 的 planner 预览/shadow 模式/run-metrics 与我们孪生预演思路同构，可白嫖工程模式；但其 LLM 循环时延（demo 注明「已剪掉推理与网络等待」）在评测不可行——反而反证我们的分工：**云侧只做离线编译与预演，边侧跑确定性反射弧**。

**关键洞见**：三个词指向同一条提交级不等式链——**T_infer ≤ T_chunk（流水线隐藏）→ τ_stale ≤ θ_serve（陈旧度预算）→ 反射弧 ≤10ms（边缘核）→ L_react 由「反应」退到「预测」（防御重构）**。第 5 轮的「谁先把 6B 适配进 23 维接口」本轮升级为「**谁先把 6B 藏进流水线、把反射弧留在边侧**」：权重人人相同之后，服务架构就是模型。

**本轮最大风险**：①**chunk 替换语义未知**：评测是否采纳 chunk 执行期间新提交的动作（同块替换）只能孪生模拟+赛末低风险探测（E25），预测式防御的「同块替换」路径可能不存在；②**流水线饥饿**：T_infer > T_chunk 时滚动计划失效退 expert-only——ER-1 小头备臂地位上升（E22 B 臂）；③**过度失效**：human 干扰频发→队列反复作废→SafeHold 死循环零分，需滞后阈值+尾段继续降级（R-U-34）；④时延数字全部仍是估计（6B fp16 100~500ms 未实测，官方无文档 F50）——E27 必须先跑 mock 网格，E25 首日实测校准。

**一句话押注**：押 **IP-U-19（云边协同双速服务架构）× IP-U-14（官方底座门）**：权重公开后模型不再稀缺，稀缺的是把 6B 藏进滚动计划（T_infer≤T_chunk ⇒ 服务时延≈0）、把反射弧压进 ≤10ms 边缘核、把干扰防御从反应改预测的服务工程；官方连部署文档都没写（F50），这段空白就是榜差。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot-V1 创新点研究 · 第 6 轮（灵感：实时性 / 边缘计算 / 云边协同）

> 轮次说明：状态文件上一轮为第 5 轮（灵感词：大语言模型/结构优化/小样本学习，IP-U-01~19 有效 17 项）。本轮在其上「深化+修剪」：IP-U-19 升格改名「云边协同双速服务架构」并升 P0、IP-U-04 获反应时延界（防御重构为预测式）、IP-U-15 改离线剧本模式、IP-U-16 明确在线 VLM 云边分工、IP-U-17 增轨迹实时预算；无新增项、无退役，有效 17 项。§2.1~2.9、E1~E24、R-U-01~31 承前有效，不再重述。

## 0. 本轮核查更新（新增 F45~F53，均检索于 2026-11-30）

| # | 事实 | 来源 |
|---|---|---|
| F45 | **榜单/runs 复查仍「Coming Soon」**（榜首成功率仍无法从官网验证）；官方语义确认：unibot.unitree.com 挑战页自题「UniBot-V1 Challenge」，宇树手册/数据集/SDK 链接齐全——无其他 UniBot 歧义 | leaderboard.html / runs.html / challenges.html |
| F46 | **challenges 页官方读数：32 任务 / 32000 episodes / 169 小时**；七步参赛流程明确「评测系统自动连接你的模型服务」（选手自部署 observation→action API，预约时段真机评测）；手册新链接 scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh（中）/ ZNHIdaGx0oPOlBxNVxkcswqqnnh（英） | https://unibot.unitree.com/challenges.html |
| F47 | **挑战赛数据集集合 32 项全名单核获**（unibot-v1-challenge-dataset）：HangCup、ArrangePlates、ArrangeTestTubes、ZipUp、ColorArrangement、Unlock、DisconnectEthernet、ConveyorSorting、FruitCollection、FoldTowel、OrganizeBookshelf、FruitSorting、SpellRobot、OrganizePencilCase、OrganizeStationery、StackBowls、StoreCups、OrganizeTools、PackDoll、PackBag、PackPhone、StoreEarphones、StorePaddle、PaperCupStacking、PickOutBatteries、ToolboxStorage、PlugCharger、SyringeWaterTransfer、PlugInEthernet、PlacePhotoFrame、RemovePinnedNote、PourOutMedicine | HF collections API |
| F47a | **UnifoLM_G1_Dex1_Dataset 集合扩至 110 项，约 40 项为 2026-11-12~20 新建**（Assemble_Stool、Fold_Clothes、Wash_Cherries、Pink_Tool_Storage_Hard、Make_Sandwich 等）。抽查规格：Assemble_Stool=1000ep/2,837,242 帧/26.3h/30Hz/640×480/头双目+腕单目/Dex1 双臂/物体随机摆放——**与挑战接口同模态同构**；官方 collections 另有 WBT/WBT_SMPL/DiverseManip/Dex3/Brainco/R1_Dex1/Z1_Arm 等 13 个集合 | HF datasets/collections API |
| F47b | **新数据 schema v3.0**：observation 增 ee_pose_gripper_base/torso（双参考系 EE 位姿）、state_torso、state_d435、infrared_valid、腕部 IR 相机；action 增 action_torso/action_d435/EE 目标位姿（base/torso）；编码 H.264 或 AV1。**官方用 VLM 对末帧质检筛除未完成 episode**（Assemble_Stool 卡 Curation 节）——pivot(7) 的候选映射新增 action_torso（6 维，E23 备选） | G1_Dex1_Assemble_Stool / G1_Dex1_Pink_Tool_Storage_Hard 数据卡 |
| F48 | **WMA-0-Base 详情 API 显示 gated: auto + license: apache-2.0**（列表 API 的 gated 字段为空导致上轮误读为完全开放）——接受条款即自动放行，开放问题 18 部分解除 | https://huggingface.co/api/models/unitreerobotics/UnifoLM-WMA-0-Base |
| F49 | **新官方仓库 unitree_robotskills**（12 commits，pushed 2026-11-30，Apache-2.0，33 星）：agent（GPT-6 Astra/Codex/Claude Code）+ SKILL.md + SDK2/DDS 工具的技能框架；G1-D/R1-D 技能含画画/五子棋/象棋/三明治/导航/马克笔分拣；r1d_chess 含相机/臂精度/场景标定工具，r1d_sandwich 含 planner 预览、shadow 模式、run-metrics；demo 视频注明「已剪掉模型推理与网络请求等待时间」 | https://github.com/unitreerobotics/unitree_robotskills |
| F50 | **unifolm-wla docs 目录仅 4 份文档**（动作规范 zh/en + 训练 zh/en），README 无 deploy/inference/GPU/latency 关键词——**官方底座的部署与推理服务化完全留白** | https://github.com/unitreerobotics/unifolm-wla |
| F51 | **arXiv 实时性/云边新论文**（id 已核实）：2611.36267（闭环中推理优化存活性：跨层时延预算分析）、2611.36064 TrailBlazer-R（VLA 自回归推测解码）、2611.36009（WAM 推测动作生成）、2611.30534 DelayOPSD（同步教师自蒸馏→实时异步策略）、2611.29096 JEPA-Tuner（预测微调→异步执行）、2611.28585 AsyncMixVLA（运行时异步策略切换）、2611.22356 SR-VLA（预测输入前瞻+选择性 KV 缓存修复降 stall）、2611.19131（无线边缘辅助自适应潜推理 VLA）、2611.27255 AceVLN（云边异步部署：潜调度+补偿）、2608.00569（时延容忍云边协同 VLA）、2611.11098（检索式推测+硬件加速）、2608.08725 WA-SpecDec、2603.17573 HeiSD、2603.01581 KERV（运动学感知推测解码）、2611.28616 Fast World Planner、2611.24178（流场不确定性自适应 horizon）、2611.31954（尺度自适应 token 剪枝）、2611.29813（小 VLA 分层推理头）、2611.30111 RoboThink、2610.01856 ChunkVLA-AM（并行分块）、2610.14038（具身 AI 跨层安全综述）、2611.35507 SteerUMI | arXiv API |
| F52 | unibot_submission 复查仍 v2（2026-08-21，7 星），无新提交 | GitHub commits API |
| F53 | 手册（英文）复查仍 302 登录墙（scnhkkqlu12w.feishu.cn → accounts.feishu.cn 登录跳转） | curl -I |

**上一轮结论存废**：F33→F45/F53 复查仍成立；F36~F44 承前有效；**开放问题 18 部分解除**（WMA-0 auto gate，F48）。**新增开放问题** 21~23（§7）。

## 1. 三个灵感词 → 赛题内可优化对象

| 灵感词 | 本轮新事实 | 赛题内的真实含义 | 本轮落点 |
|---|---|---|---|
| 实时性 | 评测连接自部署 API（F46）；T_a 形状固定（F15）；LLM demo 需剪掉推理等待（F49） | 实时性=三个可计算量：反应时延界 L_react、陈旧度 τ_stale、边缘核 ≤10ms | §2.10~2.12；IP-U-04 预测式重构 |
| 边缘计算 | 官方底座无部署文档（F50）；SSM/护栏/查表全是小算子；robotskills 的边侧工具集（F49） | 选手服务内部分层：确定性边缘核（反射弧）与尽力而为云层（骨干+expert） | IP-U-19 升 P0 |
| 云边协同 | 官方生态云边化（云脑+边执行，F49）；WMA-0 auto gate（F48）；域内数据 110 项（F47a）；云边 VLA 文献批量出现（F51） | 云=离线编译/预演/训练；边=运行时确定路径；协同协议=滚动计划+事件失效+deadline 兜底 | IP-U-19/15/16/14 |

## 2. 定量推导（§2.1~2.9 承前有效；本轮新增 §2.10~2.12）

### 2.10 反应时延界（IP-U-04 的物理下界）

```text
L_react = T_chunk_remaining + Δ_next + T_infer + T_first_step
情景 A（评测整 chunk 执行，Δ≈T_a；WLA 默认 chunk 30@30fps = 1.0s）：
  最坏 L_react ≈ T_a(剩余) + T_a + T_infer ≈ 2.3s（T_infer=300ms 时）
  人类干扰时标 0.3~0.8s（拨/推/拿走，承前 human_note 注解）
  ⇒ 反应式防御在新 chunk 落地前干扰已完成 ⇒ 情景 A 下防御必须预测式：
    SSM 轨迹外推 + human_note 规则模板（IP-U-16 干扰规则库）触发保护行为
    （护物/减速/暂停伸取/回中线），而非等干扰发生再改
情景 B（评测逐步调用，Δ≈33ms）：
  L_react ≈ 33ms + T_infer；滚动计划命中时 ≈ 33ms + 0 ⇒ 准反应式可行
⇒ E25 首日 Δ 分布观测同时决定防御设计（预测式/准反应式）与服务架构（§2.11）。
```

### 2.11 陈旧度预算与滚动计划（IP-U-19 的协同协议）

```text
定义 τ_stale = t_serve − t_obs(chunk 背后观测的时间戳)
静态任务（27/32）：成功率对 τ_stale 不敏感（物体不动），θ_serve 可宽至数秒
human 轴任务（5 项）：τ_stale = 干扰暴露窗，θ_serve 必须紧（E26 校准）
滚动计划协议：
  worker 在 chunk k 执行期间，用 SSM 预测的「chunk 末状态」生成 chunk k+1；
  chunk k 结束、真实观测到达 → SSM diff(预测, 实际) < ε ？入队 : 作废重算
  ⇒ T_infer ≤ T_chunk 时推理时延完全隐藏，均摊公式（§2.8）升级为：
     L_amortized = max(0, T_infer − T_chunk) + T_edge_kernel
  数字：T_chunk=1.0s、T_infer=300ms ⇒ L ≈ 0 + 10ms；T_infer=1.5s ⇒ 饥饿
     （每块净 stalled 0.5s）⇒ 退 expert-only（ER 头 15ms，R-U-33）
事件失效：SSM 检出干扰/位移 → 队列全作废 → 新观测重算 + 临时 SafeHold；
  滞后阈值 θ_event±h 防抖；SafeHold 连续 >2 chunk 触发降级
  （TailContinue：继续当前 chunk 尾段而非冻结）——防 SafeHold 死循环零分（R-U-34）
```

### 2.12 边缘核时间预算（「反射弧不穿过 6B」定理）

```text
每个 get_action 必做（确定性、无骨干依赖）：
  SSM 增量更新（点跟踪+槽位匹配，GPU）                ≈ 2–4ms
  KG 查表（程序/属性卡/干扰规则；embedding NN ≤1k 条）  < 0.5ms
  原型检索（unseen 物体→类别原型）                     < 0.2ms
  CollisionShield（chunk 笛卡尔球-AABB 校验，IP-U-13）  ≈ 1–2ms
  JointValidity（23 维×T_a 限位/速度/jerk，IP-U-17）    < 1ms
  MinJerkResample + 接缝拼接 + 出队                    < 1ms
  合计                                                 ≤ 10ms < 33ms（30Hz 预算）✓
⇒ 防御/安全/符号系统全部驻留边缘核；骨干/expert 是「云层」：可缓存、可陈旧、
   可失败——云层失败时边缘核降级运行（SafeHold+TailContinue），不会零分。
文献对照：2611.36267 正是「推理优化必须在闭环里重新计账」的警告——
   E27 用孪生 mock 客户端对服务架构做同样的闭环验证。
```

## 3. 研究空白矩阵 v3（新增 9 篇；承前结论不变：无 ≥3 命中）

约束口径承前：**C1** 固定 T_a 开环 chunk；**C2** 无力/触觉；**C3** 桌面人形+pivot 通道；**C4** 官方 32 任务五轴泛化协议；**C5** 真机配额稀缺。◐=部分相关。

| 论文 | C1 | C2 | C3 | C4 | C5 | 一句话 |
|---|:--:|:--:|:--:|:--:|:--:|---|
| 2611.36267 闭环时延预算分析 | ◐ | ✗ | ✗ | ✗ | ◐ | 推理优化要在闭环重新计账——方法论背书 E27，但无评测 API 约束 |
| 2611.22356 SR-VLA 降 stall | ◐ | ✗ | ✗ | ✗ | ◐ | 预测输入前瞻+KV 修复——与滚动计划同构，但其调度假设自控 |
| 2611.29096 JEPA-Tuner | ◐ | ✗ | ✗ | ✗ | ◐ | 训练策略容忍异步/陈旧输入——比工程缓存更深的「陈旧度鲁棒」路线 |
| 2611.30534 DelayOPSD | ◐ | ✗ | ✗ | ✗ | ◐ | 同步教师→实时异步学生的自蒸馏——6B→小头蒸馏的配方参照 |
| 2611.28585 AsyncMixVLA | ◐ | ✗ | ✗ | ✗ | ◐ | 运行时策略切换（动态环境）——防御降级切换的参照 |
| 2611.36064 / 2611.36009 / 2608.08725 / 2603.01581（推测解码族） | ✗ | ✗ | ✗ | ✗ | ◐ | 面向自回归解码器；ER-Flow 流头若改自回归可借，暂观察 |
| 2608.00569 时延容忍云边 VLA | ✗ | ✗ | ✗ | ✗ | ◐ | 「 emergent 表征容忍时延」——云边表征层设计参照 |
| 2611.19131 无线边缘辅助 VLA | ✗ | ✗ | ✗ | ✗ | ◐ | 网络受限下潜推理自适应——非赛题约束，观察 |
| 2611.24178 自适应 horizon | ✗ | ✗ | ✗ | ✗ | ◐ | 变长 horizon 与 T_a 固定冲突——反向印证「chunk 内置信分段」（ρ_t 用途） |
| 2611.29813 小 VLA 分层推理头 / 2611.30111 RoboThink / 2610.01856 ChunkVLA-AM | ✗/✗/◐ | ✗ | ✗ | ✗ | ◐ | 小模型分层推理 / agent 思考+策略执行 / 并行分块——各自单一维度借鉴 |

**矩阵结论 v3**：仍无新增 ≥3 命中；**C3∩C4、C1∩C4 依然为空**。空白格更新为两个：①「官方开源底座→挑战赛接口适配」（承前，IP-U-14/19）；②**「评测 API 调度节奏未知下的提交级服务架构」（滚动计划+陈旧度预算+deadline 兜底）**——2611.36267 做闭环计账但不在评测约束下，2611.22356 做 stall 削减但假设自调度，F50 证明官方也没有给：两格都属于 IP-U-19，是「我们先做先得」的工程空白。

## 4. 创新点清单 v6（17 项有效；★=本轮深化/改写）

**优先级**：P0 = 本轮必须做；P1 = 验证后做；P2 = 储备。

| 编号 | 名称 | 优先级 | v6 变化 |
|---|---|---|---|
| IP-U-01 | MVP 步分套利与任务分层 | P0 | 不变（metadata 决策沿用 §2.5/E21） |
| IP-U-02 | 桌面语义槽位地图 SSM | P1 | ★ 驻留边缘核 5–10Hz 独立节奏（§2.12）；末态预测供滚动计划（§2.11） |
| IP-U-03 | 失败挖掘 + 语言改写数据引擎 | P0 | 不变 |
| IP-U-04 | SSM 驱动干扰检测与内容级防御 | P1 | ★ 反应时延界（§2.10）：情景 A 强制预测式防御；新增保护行为原语库（护物/减速/暂停伸取/回中线），由 human_note 规则模板触发；事件失效协议+滞后阈值 |
| IP-U-05 | 接口/延迟/信用分工程 | P1 | ★ Δ 观测从「推断」变「直读自家服务日志」（F46）；首日实测清单：Δ 分布、超时行为、替换语义探测（赛末低风险） |
| IP-U-07 | 子目标进度判别器 | P2 | 不变 |
| IP-U-08 | 排行榜贝叶斯估计与预算分配 | P0 | 不变 |
| IP-U-09 | 可回放数字孪生与多保真阶梯 | P1 | ★ 新增职责：E26/E27 服务架构与陈旧度验证平台 |
| IP-U-10 | sim-to-real 排序风险控制与提交策略 | P1 | 不变 |
| IP-U-12 | 暴露时间最小化 + 步效塑形 | P1 | 不变（与 §2.10 预测式防御衔接：提前进入保护行为=另一种暴露最小化） |
| IP-U-13 | 意图感知碰撞护栏 | P1 | 边缘核成员，≤2ms 预算（§2.12） |
| IP-U-14 | 官方 UnifoLM 底座栈利用 | P0（门） | ★ 共训配比更新：挑战 32（官方）+ Dex1 族 110 项（同模态随机摆放，F47a）为主 + DiverseManip 多样性 + WBT 全身辅助；Brainco/Dex3/Z1 仅跨端辅助；E22 照旧 |
| IP-U-15 | 孪生内预演：可行性过滤 + 价值重排 | P2 | ★ 执行模式改「云侧离线剧本 + 边侧查表」：预演全部离线批量跑（任务×干扰场景×策略候选→剧本库），运行时 SSM 状态→查表→top-k，**在线零 rollout**；供给链第①级 WMA-0 已通（auto gate，F48） |
| IP-U-16 | 跨任务操作知识图谱 OG-KG | P1 | ★ 在线 VLM 云边分工：仅「新物体出现」事件触发 VLM 属性抽取→写属性原型库缓存→μs 查表（§2.12）；离线 LLM 编译器承前；官方 VLM 质数范式背书（F47b） |
| IP-U-17 | 关节空间优先的混合执行层 | P1 | ★ 轨迹实时预算：resample 后 jerk/速度校验纳入边缘核（<1ms）；pivot 候选映射新增 action_torso（F47b，E23 备选） |
| IP-U-18 | 研究空白测绘与对标 | P0（方法） | ★ 矩阵 v3（§3）：新增 9 篇；第二空白格（评测 API 下的服务架构） |
| IP-U-19 | ★ 云边协同双速服务架构（原：异步双速适配层） | **P0（升格）** | 重写见下 |
| ~~IP-U-06~~（并入 17） / ~~IP-U-11~~（退役） | — | — | 承前 |

### IP-U-19 ★ 云边协同双速服务架构（升格 P0，重写）

- **动机**：F46（评测连接自部署 API→Δ 可自测）+ F50（官方无部署文档→全赛道留白）+ §2.10~2.12 三笔账 + F51（文献热点但无一篇落在评测 API 约束下）。权重公开后（F36/F38），**服务架构就是模型**。
- **与现有方案差异**：第 5 轮的「异步双速+缓存+54→23 投影」只是本项一角；本版是完整提交服务操作系统：**边缘核**（≤10ms 确定路径：SSM/查表/双护栏/重采样/出队）+ **云层**（骨干+expert 异步 worker）+ **滚动计划队列**（T_infer≤T_chunk 时零时延）+ **陈旧度预算**（θ_serve 按任务轴分档）+ **事件失效协议**（滞后阈值+TailContinue 降级）+ **deadline 兜底**（超时→出队陈旧块或 SafeHold）。
- **技术可行性**：高（纯工程，无新模型；robotskills 的 shadow/run-metrics 工程模式可借，F49）；核心不确定 = Δ 分布与 chunk 替换语义（E25）。
- **所需资源**：IP-U-09 孪生（E26/E27）、WLA 推理代码、1~2 张 24GB+ GPU（骨干/边缘核分进程或分卡）、服务日志。
- **落地步骤**：①EdgeKernel 实现（§4）；②AsyncWorker+滚动计划队列；③事件失效协议（滞后阈值）；④E27 mock 负载网格锁定 §2.8 情景；⑤E25 首日实测校准 θ_serve/ε；⑥与 IP-U-17 执行链串联验收。
- **风险**：R-U-30/31 承前；R-U-32（替换语义）；R-U-33（饥饿）；R-U-34（过度失效）。

### 其余项 v6 修订摘要

- **IP-U-14（P0 门）**：官方栈主臂承前（F40 冻结骨干微调配方）；数据配比升级为「挑战 32 + Dex1 族（110 项，含 11 月新建，同模态）」为主共训语料，DiverseManip 做多样性缓冲，WBT 做全身辅助；跨端数据（Brainco/Dex3/Z1/R1）仅作表征辅助。官方 VLM 质检范式（F47b）提示数据清洗管线可复用其思路。
- **IP-U-04（P1）**：预测式防御三件套——①SSM 轨迹外推（0.5s 窗口）× human_note 模板匹配；②保护行为原语库（护物=夹爪回中+臂收拢、减速、暂停伸取、回中线）；③失效协议（§2.11）。情景 B 才允许准反应式。
- **IP-U-15（P2）**：离线剧本 = 孪生批量预演生成「任务 × 干扰场景 × 策略候选 → 可行性+价值分」查表库；运行时 SSM 状态向量化→最近邻查表→top-k 可行 chunk 进 IP-U-15 原有的重排接口。在线孪生 rollout 选项正式剪除（时延出局）。
- **IP-U-16（P1）**：在线路径只有 VLM 属性抽取（事件触发、每物体一次、结果终身缓存）；其余全部离线编译（LLM 编译器承前）或 μs 查表。
- **IP-U-05（P1）**：首日实测清单更新——Δ 分布（直读日志）、get_action 超时行为（客户端断开/重试/判负？）、替换语义探测（赛末低风险 episode，谨慎门控）。

## 5. 算法骨架（Policy_Step v6；★=本轮新增/改写）

```text
Algorithm: ★EdgeKernel_v6（每个 get_action；确定路径 ≤10ms）
Input: obs, SSM_t, ρ_t, plan_queue, feat_cache, Δ_hist
1.  Δ_hist.append(Δ_last)                          # 自家服务日志直读（F46/E25）
2.  SSM_t, ρ_t, p_t ← SSM_Update_v4(obs, ...)      # 边缘核 5–10Hz，独立于骨干节奏
3.  if SSM_event(干扰/位移) and not debounced(θ_event±h):
4.      plan_queue.void_all(); priority_recompute(fresh obs); mode ← protected
5.  if plan_queue.fresh(θ_serve) and ρ_t < ρ_hi: chunk ← plan_queue.pop()
6.  else: chunk ← SafeHold ⊕ TailContinue          # 降级：先尾段后冻结（R-U-34）
7.  chunk ← CollisionShield(chunk)                 # IP-U-13（≤2ms）
8.  chunk ← JointValidity(chunk, s0, F27, prev_tail)   # IP-U-17（<1ms）
9.  chunk ← Resample(chunk, T_a)                   # MinJerk+接缝（<1ms）
10. LogStep(Δ, τ_stale, cache_hit, shield_events, action_stats)   # IP-U-05/08
11. return chunk

Algorithm: ★AsyncWorker_v6（云层；异步循环）
Input: latest_obs, plan_queue, prog, rules, priors, feat_cache
1.  while running:
2.    if plan_queue.low() or void_flag:
3.        obs_hat ← (pipelining ? SSM_Predict(chunk_end_state) : latest_obs)
4.        f ← WLA_Backbone(obs_hat, l_instr) unless feat_cache.fresh(Δ, θ)  # §2.8
5.        a54 ← Expert(f, prog_tokens, priors)       # ER-Flow/ER-1 头
6.        a_ee, a_piv ← Project_54_to_23(a54)        # 承前 §2.7（E23 验证）
7.        chunk ← Resample(a_ee ⊕ a_piv, T_a)
8.        plan_queue.push(chunk, obs_age=0, predicted=(obs_hat is not latest_obs))
9.    on new obs: verify queued chunks (SSM diff < ε) else void_and_recompute
# KG_Load_v5 / WLA_Adapter_v5 承前不变；Policy_Step_v6 = EdgeKernel_v6 ∥ AsyncWorker_v6
```

## 6. 实验设计（E1~E24 承前；本轮新增 E25~E27）

| 实验 | 对应 | 方法 | 指标 | 通过判据 |
|---|---|---|---|---|
| E25 首日实测 | IP-U-05/19 | 第 1 次预约测试以观测为主：自家服务日志记录 Δ 分布与超时行为；赛末低风险 episode 做替换语义探测（提交 SafeHold 后突变 chunk，观察轨迹是否采纳首步），仅当分数缓冲允许时执行 | Δ 直方图、替换语义（是/否）、超时阈值 | Δ 落入 §2.8 三情景之一；替换语义判定 → 锁定防御模式（预测式/准反应式）与 θ_serve 初值 |
| E26 陈旧度压力 | IP-U-19/04/09 | 孪生内注入干扰（发生相位均匀分布于 chunk 内），对比服务策略 {透传陈旧 chunk / 失效+SafeHold / 失效+重算+TailContinue} × θ_serve 梯度 | 成功率 vs τ_stale 曲线、SafeHold 占空比、零分 episode 占比 | 选出 θ_serve*；human 轴成功率损失 <8%（相对透传基线）；无 SafeHold 死循环 |
| E27 服务负载 | IP-U-19 | mock 评测客户端网格：Δ∈{33ms,100ms,500ms,1s} × T_infer∈{15,75,300,600ms}；边缘核与云层分进程部署实测 | p95 serve 时延、deadline miss 率、饥饿比例、队列命中率 | 边缘核 p95<10ms 全网格成立；T_infer≤T_chunk 网格零 stall；验证 §2.11/§2.12 不等式与 §2.8 情景分支 |

## 7. 风险表 v6（R-U-01~31 承前；新增 R-U-32~34）

| 编号 | 风险 | 等级 | 缓解 |
|---|---|---|---|
| R-U-32 | **chunk 替换语义未知**：评测可能不采纳 chunk 执行期间新提交的动作，「同块替换」防御路径不存在，反应时延界回到块边界 | 中高 | E25 赛末低风险探测（分数缓冲门控）；默认按块边界设计（保守）；手册核实（开放问题 21） |
| R-U-33 | **流水线饥饿**：T_infer > T_chunk 时滚动计划失效，服务时延回到裸骨干水平（100~500ms+） | 中 | E22 保留 ER-1 小头备臂；E27 网格提前定位饥饿区；int8/量化降 T_infer；§2.8 决策规则兜底 |
| R-U-34 | **过度失效→SafeHold 死循环**：human 干扰频发导致队列反复作废、全程冻结、零分 | 中 | 滞后阈值防抖 + TailContinue 降级（冻结前先继续尾段）；E26 校准触发参数 |

## 8. 开放问题（下轮验证钩子；承前 1~20 不变，其中 18 部分解除；新增 21~23 按 ROI 排序）

21. **chunk 替换语义**：评测是否采纳 chunk 执行期间新提交的动作（同块替换）？决定防御设计上限——E25 赛末探测 + 手册。
22. **get_action 超时/违约行为**：响应过慢时评测端行为（等待/跳过/判负/重试）与隐性 deadline 数值——手册 + 首日服务日志（E25）。
23. **部署规格官方口径**：「本地部署」允许云主机还是要求选手机房？GPU 型号/网络位置/带宽有无推荐或限制——决定 §2.11 流水线参数的硬件上界（手册+社区渠道）。

## 9. 信息来源汇总（检索日期均为 2026-11-30；★=本轮新增）

- ★ 官网三页复查+新读数：https://unibot.unitree.com/leaderboard.html · runs.html · challenges.html（32 任务/32000 episodes/169 小时；七步参赛流程；手册新域名链接 scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh 与 ZNHIdaGx0oPOlBxNVxkcswqqnnh）
- ★ HF collections API（13 个集合全览；挑战集 32 项全名单；Dex1 族 110 项）：https://huggingface.co/api/collections?owner=unitreerobotics
- ★ HF datasets API（11-12~20 新建约 40 项）：unitreerobotics/G1_Dex1_Assemble_Stool（1000ep/2.84M 帧/26.3h/VLM 质检说明）· G1_Brainco_Make_Sandwich（BrainCo Revo2 6DoF×2、头部双目）· G1_Dex1_Pink_Tool_Storage_Hard（v3.0 schema：ee_pose base/torso、torso/D435、IR 腕相机）
- ★ HF models API：UnifoLM-WMA-0-Base 详情 gated=auto、license apache-2.0
- ★ unitree_robotskills 仓库+README：https://github.com/unitreerobotics/unitree_robotskills（pushed 2026-11-30；SKILL.md 框架、标定/shadow/run-metrics 工程模式、GPT-6 Astra 云脑）
- ★ unifolm-wla docs 目录复查（仅 4 份，无部署/推理文档）：https://github.com/unitreerobotics/unifolm-wla
- ★ arXiv（id 已核实，2026-11-30 检索）：2611.36267 · 2611.36064 · 2611.36009 · 2611.30534 · 2611.29096 · 2611.28585 · 2611.22356 · 2611.19131 · 2611.27255 · 2608.00569 · 2611.11098 · 2608.08725 · 2603.17573 · 2603.01581 · 2611.28616 · 2611.24178 · 2611.31954 · 2611.29813 · 2611.30111 · 2610.01856 · 2610.14038 · 2611.35507
- 复查：unibot_submission commits API（仍 v2）；手册 302（→accounts.feishu.cn 登录跳转）
- 承前：官网四页、tasks_v2 info.json ×10、README.zh §3、PlugCharger 数据、g1_29dof.xml、HF collections、arXiv F32/F43

**本轮一句话押注**：押 **IP-U-19（云边协同双速服务架构）× IP-U-14（官方底座门）**——权重公开后模型不再稀缺，稀缺的是把 6B 藏进滚动计划（T_infer≤T_chunk ⇒ 服务时延≈0）、把反射弧压进 ≤10ms 边缘核、把干扰防御从「反应」改为「预测」的服务工程；官方连部署文档都没写（F50），这段空白就是榜差。
<!-- ARTIFACT:END -->