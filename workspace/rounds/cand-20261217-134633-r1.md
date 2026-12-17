<!-- IDEA:START -->
# 想法区 · U56（灵感词：多模态交互 / 数据增强 / 力控）

> 灵感驱动研究循环 · 本轮（2026-12-17）· 模拟人类研究者思考过程 · 承接 U55 · 赛事锚定：UniBot-V1 世界挑战赛（宇树科技）

## 先核查，后推进（检索核查 2026-12-17；完整证据表见产物区 §0）

- 官方站 unibot.unitree.com：赛事定位（真实硬件泛化评测、抓取/放置/双手协调）与双指标（平均成功率 + 步骤分）已核实。
- challenges 页：32 项真机桌面任务、32000 演示样本、169 小时数据、每任务有「得分点（满分 100）Scoring Steps」、参赛方式=本地部署 observation→action API；详细规则在飞书文档（抓取被 JS 阻断，五类泛化场景与步骤分公式标注为「官方文档待人工核读」）。
- leaderboard / runs 页：均显示「即将发布 Coming Soon」——「榜首成功率不到 30%」为用户给定信息，公开榜单暂无法核实，按工作假设处理。
- unibot_submission 仓库：**完整策略接口已核实**。观测目录仅 4 路 RGB 相机 + 双臂关节/EE 位姿 + 夹爪开度 + 下半身 15 维 + 语言指令；**没有力矩/电流/力传感观测**。动作块长度 T_a 在提交时固定、整块顺序执行完才再次调用 get_action。§6 明确会记录逐步延迟、延迟波动与动作统计规律并可能公示。
- HF collection（unibot-v1-challenge-dataset）：32 个任务各一个 LeRobot 数据集（`G1_Dex1_<Task>`，约 970–1533 episodes/任务、30fps、4×640×480 AV1）；任务名含大量接触富任务（PlugCharger、PlugInEthernet、DisconnectEthernet、SyringeWaterTransfer、PourOutMedicine、ZipUp、Unlock、RemovePinnedNote、FoldTowel、StackBowls 等）。

## 直觉驱动（诚实的自查与转向）

U47→U55 九轮造了一座信任机器（证书/联邦/供应链/账本/热力学预算），但本轮核查后必须承认：评分函数只有两项——平均成功率与步骤分，那座机器没有一项直接推动它。这是整条 U 系列最大的系统性漂移：**优化了一个竞赛不评分的目标**。

本轮灵感词「多模态交互 / 数据增强 / 力控」第一次全部命中评分核心的三大死因：

1. 接触不可见（缺力控）——而接口规范给出一个决定性事实：**官方观测里没有力**。所以「力控」必须重新发明：位置控制下，**指令-状态残差就是外力残差**（tracking error ≈ external disturbance proxy），夹爪指令-开度残差就是接触状态代理。这不是退而求其次，而是差异化机会：数据集以 LeRobot 原生观测发布，头部方案大概率照喂数据集原生键，没人做残差反演。
2. 长尾无数据（缺增强）——官方五类泛化场景本身就是增强参数空间的说明书，增强可以对轴配方。
3. 人一碰就崩（缺交互语义）——VLA 没有「暂停-评估-恢复」概念，需要 FSM 包裹，且冻结本身要有预算控制（冻结也扣步骤分）。

本轮做**修剪式深化**（承接「每轮迭代优先深化与修剪」）：显式冻结 U48–U55 的证书/联邦/供应链/账本机器（竞赛无机队、无中心认证、评分不含这些项），把三条对分数有直接贡献的线降维保留：开放集故障检测→残差接触判别器；事务回滚→动作块内风险塑形；覆盖审计→任务×轴覆盖带机。

## 三个灵感词的修正路径

**1. 力控 → 指令-状态残差力觉代理（I562/I567）**

位置控制机器人的动力学里藏着免费的力传感器。定义残差
$$e^{arm}_t = a^{cmd}_{t-1} - s^{arm}_t,\qquad e^{grip}_t = a^{grip}_{t-1} - s^{grip}_t,$$
（关节或 EE 空间同构可得）。数据集动作平滑（30fps 示教），故小加速度段内 $\|e^{arm}\|$ 的突增 ≈ 外部接触/受阻；$\|e^{grip}\|$ 的模式可区分离接触四态：手臂未到位 / 稳定抓握（开度停驻在物体宽度）/ 滑移（运输中开度周期性回张）/ 空抓（开度收满但目标仍在桌上）。API 的 obs_delta_indices 显式支持时间堆叠（如 $[-10,-5,-2,0]$），就是为这类估计器准备的接口位。其上挂四件东西：接触四态判别器、动作块内风险塑形（I566）、关节级柔顺限速（I567）、失败自动标注（I564）。

**2. 数据增强 → 五轴对齐增强算子族（I561/I564）**

官方 32×~1000 episodes 是种子不是全部：泛化评测考的恰是数据集没覆盖的方向。增强算子族 $g_{pos}/g_{dist}/g_{bg}/g_{novel}/g_{human}$ 直接参数化官方五类泛化轴（位置/干扰物/背景/未见物品/人为干扰）；采样分布
$$\pi_t(a)\propto(\hat\Delta_a(t)+\epsilon)^{\kappa},$$
由覆盖带机（32 任务 × 5 轴单元的置信下界矩阵）驱动——这是 U47 覆盖图/U48 定价思想的降维落地：把数据预算花在最弱的轴上。失败样本（I562 自动标注）回灌为 $g_a$ 的新参数：哪个物体、哪种抓取角、哪种扰动杀死了模型，就增强什么。

**3. 多模态交互 → 干扰韧性状态机（I565/I566）**

VLA 不重训，外面套 FSM：EXEC→FREEZE（零速保持）→ASSESS（腕/头相机重新定位目标）→REPLAN/RESUME。触发证据 = 残差尖峰 ∨ 视觉人手检测 ∨ 时间堆叠历史的异常模式（API 无音频观测，「多模态」在此落地为视觉+本体残差+历史的融合，而非想象中的麦克风）。冻结预算 $B_{freeze}$ 控制误冻结的步骤分损失；块内塑形保证 FREEZE 不会发生在「块尾还在猛冲」的半路上。

## 问题归纳（新增 1–8；U55 R556–R580 随证书线一并冻结）

1. **评分错配**：U48–U55 优化信任而非成功率与步骤分（本轮主修正）。
2. **接触不可见**：观测目录无力矩，纯视觉 VLA 对 slip/empty/blocked 全盲；插拔/倒液/拉链类任务（已核实存在于 32 任务集）首当其冲。
3. **动作块盲执行**：T_a 提交时固定、整块顺序执行，世界变了块尾照旧。
4. **五轴失衡**：均匀增强会过拟合易轴，novel/human 轴饿死。
5. **人为干扰无行为语义**：VLA 没有暂停/恢复概念，被推之后继续执行过期轨迹。
6. **失败蒸发**：官方 Runs 页记录每次评测（含完整视频），但没人把它变成数据。
7. **增强负迁移**：域随机化过强伤真机表现，需保真度审计与顺序早停。
8. **接口工程**：N 端口并发、共享后端、延迟稳定性、动作统计规律（§6 会被审计并可能公示）。

## 解法构想（一行版；完整清单见产物区 §4）

- I561 AxisAlignedAugmentation 五轴对齐增强算子族
- I562 ResidualForceProxy 指令-状态残差力觉代理与接触四态判别
- I563 ContactConditionedVLA 接触条件化 VLA（残差 token 入流）
- I564 FailureDataEngine 失败即数据引擎（覆盖带机 + 困难样本回灌）
- I565 InteractionResilienceFSM 人为干扰韧性状态机
- I566 IntraChunkRiskShaping 动作块内风险塑形
- I567 JointLevelCompliance 关节级柔顺限速（无力矩接口的类柔顺）
- I568 InferenceServing 推理服务工程（N 端口 / 共享后端 / 延迟感知降级）

## 修剪清单（显式冻结/保留映射）

- **冻结**（转 backlog，除非后续轮灵感词再触达）：CertV9/V10/V11、联邦/互验/驱逐、SBOM/供应链/公告撤销、账本/结算/权威阶梯、热力学预算分配、$\Delta\mu^{sim}$ 机制、真机试验台认证。
- **保留映射**：U53 开放集检测→I562；U52 事务回滚→I566；U47/U54 覆盖审计与顺序下界→I564；U52 CBF→I567（关节级限速，无证书）；U48 定价/分配→I564 采样分布。

## 最值得押注（一句话）

I562+I566「指令-状态残差力觉代理 + 动作块内风险塑形」：零额外硬件、完全 API 合法、不重训大模型即可把滑移/空抓从「注定失败」变成「当场重抓」，同时为五轴数据引擎持续生产最稀缺的接触困难样本。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 56. 力锚引擎与干扰韧性策略 · Residual-Force-Anchored Data Engine & Interaction-Resilient Policy（RFA-IRP，简称「力锚引擎」）· UniBot-V1 竞赛特化 · 指令-状态残差力觉代理 · 接触条件化 VLA · 五轴对齐增强 · 动作块内风险塑形 · 人为干扰韧性状态机 · 失败即数据引擎

### 0. 检索核查（全部检索日期：2026-12-17）

| # | 来源 | 链接 | 核实结果 |
|---|---|---|---|
| S1 | UniBot 官方首页 | https://unibot.unitree.com | 已核实：赛事定位（真实硬件泛化评测；抓取/放置/双手协调；单模型多任务）；榜单按平均成功率+步骤分综合排序；官方渠道（邮箱/GitHub/HF/Discord） |
| S2 | 挑战赛页 | https://unibot.unitree.com/challenges.html | 已核实：32 项真机桌面任务；32000 演示样本；169 小时数据；每任务「得分点（满分 100）Scoring Steps」（T00…，页面 JS 动态加载，逐任务明细未抓全）；参赛流程（注册→提交模型→预约测试→本地部署 observation→action API→平台自动连接真机评测→实时计分）；规则全文在飞书文档（中/英），抓取被 JS 阻断 |
| S3 | 排行榜页 / 运行记录页 | https://unibot.unitree.com/leaderboard.html ；https://unibot.unitree.com/runs.html | 已核实：两页均「即将发布 Coming Soon」；Runs 页承诺记录所有模型每次运行（可按任务过滤、附完整评测视频） |
| S4 | 提交仓库 README | https://github.com/unitreerobotics/unibot_submission | 已核实（2 commits，7 stars）：完整接口规范 §1–§6，详见本节「事实底座」 |
| S5 | HF 数据集 collection | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset | 已核实（collection API）：32 个数据集 `unitreerobotics/G1_Dex1_*`（position 0–31），LeRobot 格式，robotType=Unitree G1，约 970–1533 episodes/任务，30fps，4 相机（head_stereo_left/right、wrist_left/right，640×480 AV1）；任务名：HangCup, ArrangePlates, ArrangeTestTubes, ZipUp, ColorArrangement, Unlock, DisconnectEthernet, ConveyorSorting, FruitCollection, FoldTowel, OrganizeBookshelf, FruitSorting, SpellRobot, OrganizePencilCase, OrganizeStationery, StackBowls, StoreCups, OrganizeTools, PackDoll, PackBag, PackPhone, StoreEarphones, StorePaddle, PaperCupStacking, PickOutBatteries, ToolboxStorage, PlugCharger, SyringeWaterTransfer, PlugInEthernet, PlacePhotoFrame, RemovePinnedNote, PourOutMedicine |
| S6 | 规则文档（飞书） | https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh （英）；https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh （中） | **未核实**（JS 渲染，仅取到空壳）。五类泛化场景命名、步骤分公式、评测次数等以人工核读为准 |
| S7 | 「榜首成功率<30%」 | （用户给定） | **未核实**：公开榜单未发布（S3），按工作假设处理；与 S5 的接触富任务密度方向一致 |
| S8 | 文献锚点（凭既有知识列出，未逐条抓取） | π0: arXiv:2410.24164；OpenVLA: arXiv:2406.09246；ACT/ALOHA: arXiv:2304.13705；Domain Randomization: arXiv:1703.06907 | 用于说明头部方案典型形态，非赛事事实 |

**S4 事实底座（接口规范要点）**：
- 策略三要素：`metadata`（control_space / obs_delta_indices / image_resize / action_chunk_size / token）、`get_action(obs)`、`reset()`（每 episode 一次）。
- 观测目录（仅声明键才传输）：4 路 RGB（cam_left_high / cam_right_high / cam_left_wrist / cam_right_wrist，原生 480×640）；`state.left_arm/right_arm`[7]；`left/right_ee_pose_gripper_base`[6]=xyz+rpy；`left/right_gripper`[1]（开度）；`lower_body`[15]；`observation.language`（每 episode 一条任务指令，无时间轴）。**目录中无力矩/电流/力传感键**。
- `obs_delta_indices`：键决定发送哪些观测，值是帧偏移列表（≤0，严格递增，如 `[-10,-5,-2,0]`），历史不足用首帧填充——**官方原生支持时间堆叠**。
- 动作：joint 或 ee 二选一（互斥）；共享键 `left/right_gripper`[1]、`pivot`[7]（下半身）；`action_chunk_size`=T_a≥1 提交时固定，**整块按序执行完才再次调用 get_action**。
- 部署：N 台评测机器人随机顺序，选手须暴露 8765 起 N 个连续端口；方案一=每端口独立进程各载一份模型，方案二=共享一个推理后端（须处理并发与**每端口状态隔离**）。
- §6 可信度：逐步响应延迟及其波动、动作统计规律会被记录并可能与结果一起公示。

**关键推论（事实→策略）**：
- C1：无力观测 ⇒「力控」唯一 API 合法形态是**从指令-状态残差反演接触**（位置控制下 tracking error ≈ 外力代理；夹爪指令-开度残差 ≈ 接触代理）。
- C2：块固定且整块执行 ⇒ 无法中途截断 ⇒「回滚」只能做成**块内塑形**（块尾保守化）+ 块边界重规划，以及调小 T_a 换响应性（与 §6 延迟稳定要求权衡）。
- C3：每任务有得分点（满分 100）⇒ 步骤分奖励部分进展 ⇒ 「从失败里捞回部分进展」（重抓、重放）有直接计分价值。
- C4：N 端口 + 共享后端是必答题 ⇒ 推理服务工程本身是得分保障项（延迟抖动会被审计）。
- C5：数据集相机命名（head_stereo_left/right）与 API 观测键（cam_left_high/cam_right_high）不同名 ⇒ 训练/评测之间存在**键名与传感器布局对齐工程**（P0 核查项：head_stereo ↔ cam_*_high 映射）。

### 1. 头部方案形态与瓶颈分析

榜单未发布（S3），以下形态判断为**基于接口与数据生态的推断**（标注[推断]）：

- **[推断] 典型头部形态**：LeRobot 数据集 + chunked action 接口 + 「4 相机+双臂状态」观测 ⇒ 大多数队伍会用 ACT / Diffusion Policy / π0 / OpenVLA / GR00T 类模仿学习或 VLA 微调，输入即数据集原生观测，固定 T_a（8–32），不做任何残差/接触工程。文献锚点见 S8。
- **瓶颈 B1 接触盲**：插拔（PlugCharger/PlugInEthernet/DisconnectEthernet）、倒液（PourOutMedicine/SyringeWaterTransfer）、拉链/解锁（ZipUp/Unlock）类任务，抓取阶段 slip/empty/blocked 对纯视觉不可见；用户给定「榜首<30%」若属实，平均成功率大概率正被这类任务拖垮。
- **瓶颈 B2 长尾**：五类泛化轴中「未见物品」「人为干扰」在 32000 条示教里覆盖最稀。
- **瓶颈 B3 干扰即死**：人一推，VLA 继续执行过期轨迹，整段归零（步骤分也归零）。
- **瓶颈 B4 块盲执行**：世界变了块尾照旧，浪费 T_a−k 步。
- **瓶颈 B5 失败不回收**：每次评测视频进 Runs 页就结束了，没有变成训练信号。

### 2. 方案总体架构（RFA-IRP）

```
                ┌──────────────── 离线：力锚数据引擎 ────────────────┐
                │ 五轴增强算子族 g_pos/g_dist/g_bg/g_novel/g_human    │
                │  ← 困难样本回灌(失败自动标注)   保真度审计(顺序早停) │
                └───────▲───────────────────────────────┬───────────┘
                        │ 算子参数更新 / 轴采样权重 π(a)   │ 新 ckpt（轴均衡混合训练）
┌─────────── 在线：PolicyService（8765..8765+N-1）──────────────▼──────────┐
│ get_action(obs):                                                        │
│   ① 残差力觉代理 e_arm, e_grip（时间堆叠窗口）→ 接触四态 q_t             │
│   ② 干扰证据 e_hum = 视觉人手/物体位移 ∨ 残差尖峰 → FSM 调度             │
│   ③ VLA(+接触token) 出块 c=(a_0..a_{T_a-1}) → 块内风险塑形（块尾保守化） │
│   ④ 关节级柔顺限速（率限/平滑/幅值夹紧）→ 返回                           │
│ FSM: EXEC → FREEZE → ASSESS → REPLAN → RESUME → (FAILSAFE)              │
└───────┬─────────────────────────────────────────────────────────────────┘
        │ 每 episode 证据 (task, axis, q 序列, e_hum, 结局, 步骤分)
        ▼
   覆盖带机 R̂[32×5]（Wilson 顺序下界）→ 弱轴采样分配 → 下一轮采集/增强
```

三层职责：**数据层**（I561/I564）管「练什么」；**模型层**（I563）管「看什么」；**运行时层**（I562/I565/I566/I567/I568）管「怎么把一次推理变成一次可恢复的交互」。与评分的对齐：成功率靠 B1/B2/B3 的修复，步骤分靠 C3 的部分进展回收。

### 3. 创新点清单（动机 / 与现有方案的差异 / 技术可行性 / 所需资源 / 落地步骤 / 风险）

**I561 AxisAlignedAugmentation 五轴对齐增强算子族**
- 动机：官方五类泛化场景就是评分维度，增强应逐轴配方而非均匀随机。
- 差异：现有做法（若做增强）多为全域域随机化；本方案把算子参数空间与评测轴一一对应，且按弱点分配采样预算。
- 可行性：视觉增强（背景替换/纹理光照/干扰物贴图）成熟；物体形状族可用网格重组；人为干扰可用剧本化重放（记录人手轨迹回放为观测扰动+本体扰动）。
- 资源：渲染/图像管线 CPU 集群即可；无真机依赖。
- 步骤：①从 32 任务数据集统计物体/场景先验；②实现 5 算子；③在冻结基线上做逐轴 A/B；④纳入混合训练。
- 风险：负迁移（→定义 193 保真度审计顺序早停）；增强分布与真实评测分布错位（→每轮官方 Runs 视频校准）。

**I562 ResidualForceProxy 指令-状态残差力觉代理与接触四态判别**
- 动机：观测目录无力（S4），但位置控制的跟踪误差就是外力残差；接触状态是插拔类任务成败的第一变量。
- 差异：榜单典型方案不利用指令-状态残差；本方案把它变成一等输入特征。
- 可行性：残差计算 O(维数)；四态判别器（MLP/GRU）在自标注数据上训练；`obs_delta_indices` 原生支持所需历史窗口。
- 资源：无新硬件；训练用现有真机/数据集片段自标注（定义 188）。
- 步骤：①P0 核查 `state.*_arm` 的语义（关节角 or 含电流，若含电流则升级为直接力代理）；②实现残差窗口特征；③自标注四态；④训练+真机验证 F1。
- 风险：状态语义不清（P0 核查）；纯位置残差在跟踪器内环补偿下不敏感（→用 EE 位姿残差与夹爪残差兜底；判别器特征加入视觉通道）。

**I563 ContactConditionedVLA 接触条件化 VLA**
- 动机：让策略「知道」自己抓没抓住，行为随接触态改变（如运输段加速、放置段放缓）。
- 差异：主流微调只给原生观测；本方案把 q_t 与残差统计做成 token 拼入观测序列。
- 可行性：对微调型 VLA 是纯输入工程；对 ACT/DP 类同样适用。
- 资源：1–2 张推理级 GPU 训练微调；数据集+增强数据。
- 步骤：①基线微调；②+接触 token 消融；③分任务组评估（插拔组 vs 摆放组）。
- 风险：token 引入分布偏移（→先用 I562 的输出做后验校准再入流；保留无 token 回退权重）。

**I564 FailureDataEngine 失败即数据引擎（覆盖带机）**
- 动机：Runs 页存有全部评测视频（S3）；失败是最稀缺的数据。
- 差异：U47/U54 的覆盖审计在此降维为「32×5 单元 + Wilson 下界 + 弱轴优先采样」，可在竞赛周期内真正运转。
- 可行性：官方评测后即可拉视频自标；本地自建评测台补采样。
- 资源：存储与人工/半自动标注；自建 1–2 套复现任务台。
- 步骤：①本地评测台跑满 32×5 矩阵；②每轮官方评测后更新矩阵；③失败片段→I562 自动标注→回灌 I561 算子参数与采集任务单。
- 风险：官方 Runs 视频不可下载/延迟（→以本地评测台为主，官方为校准）；过拟合评测台（→留出轴随机化）。

**I565 InteractionResilienceFSM 人为干扰韧性状态机**
- 动机：人为干扰轴上，VLA 无暂停语义，一推全崩。
- 差异：把「交互韧性」做成大模型外层的经典控制结构（不重训），可审计、可回归测试。
- 可行性：触发证据=残差尖峰+视觉人手检测（wrist/head 相机即可）；恢复=重感知+重定位+续段。
- 资源：CPU 即可；人手检测器用现成轻量模型。
- 步骤：①剧本化扰动台（推臂/挡视线/抽物）；②FSM 参数整定（触发阈值、冻结时长、B_freeze）；③步骤分回归测试。
- 风险：误冻结扣步骤分（→持续 m 帧 + 冻结预算）；恢复后语言指令仍指旧目标（→ASSESS 里重定位目标实体）。

**I566 IntraChunkRiskShaping 动作块内风险塑形**
- 动机：块固定且整块执行（S4），中途变故只能靠「出块前预测」。
- 差异：U52 事务思想的 API 合法形态：块尾动作按风险条件化（降速/保持/回退到安全姿态），块边界必然重规划。
- 可行性：纯出侧逻辑，零接口改动；T_a 调小换响应性与 §6 延迟稳定做权衡。
- 资源：无新资源。
- 步骤：①风险预测器（q_t 序列→块内滑移概率）；②块尾塑形模板（保持/缓降/微退）；③T_a ∈ {4,8,16} 扫描。
- 风险：过保守拖慢节奏扣步骤分（→塑形只作用于块尾 k 步）；风险预测漏检（→与 I565 FSM 联动兜底）。

**I567 JointLevelCompliance 关节级柔顺限速**
- 动机：无力矩接口，也要有「类柔顺」：限幅+平滑降低有效刚度，既保护硬件又降低 §6 动作统计异常风险。
- 差异：U52 CBF 的最小可部署残留：只有率限/平滑/幅值夹紧，无证书、无 QP。
- 可行性：一行后处理；延迟代价 <0.1ms。
- 资源：无。
- 步骤：①δ_max 与平滑窗扫描；②与 I566 共享同一份出侧管线。
- 风险：过强平滑引入滞后（→按控制空间 joint/ee 分别整定）。

**I568 InferenceServing 推理服务工程**
- 动机：N 端口必答（S4）；延迟波动会被公示（§6）。
- 差异：把「部署形态」当作显式创新项：共享后端+并发调度+每端口状态隔离+延迟感知降级（VLA 超时→上一块延续的限速缓冲动作，保证动作良构）。
- 可行性：标准服务工程；msgpack/websockets 依 requirements.txt。
- 资源：按 N 台机器人预留 GPU（每份模型 ~几 GB–十几 GB，共享后端更省）。
- 步骤：①run_server/run_client 全链路演练（官方工作流）；②N=3 并发压测（延迟 p99、状态隔离测试）；③超时降级演练。
- 风险：共享后端互相阻塞（→异步队列+背压）；降级动作被判异常（→降级动作也过 I567 平滑并保持块形良构）。

### 4. 形式化定义（U56 定义 187–195；继承 U55 171–186 等编号序列，继承内容按「修剪清单」冻结）

**定义 187（五轴对齐增强算子族）**：轴集 $\mathcal A=\{pos,dist,bg,novel,human\}$（按官方五类泛化场景命名，以 S6 人工核读为准，命名不同则一一映射）。算子 $g_a(\cdot;\theta_a)$ 作用于一条 episode（视觉+动作标签+状态）：$g_{pos}$ 对物体/目标位姿做工作空间有效 SE(3) 抖动；$g_{dist}$ 注入无碰撞干扰物；$g_{bg}$ 替换背景/纹理/光照；$g_{novel}$ 做物体形状族插值/重组生成未见实例；$g_{human}$ 回放剧本化人手扰动（观测遮挡+本体扰动+标签保持的停顿）。训练混合分布
$$\pi_t(a)\propto(\hat\Delta_a(t)+\epsilon)^{\kappa},$$
其中 $\hat\Delta_a(t)$ 为覆盖带机（定义 192）给出的轴级成功率缺口，$\kappa\ge0$ 为集中系数（$\kappa=0$ 退化为均匀）。

**定义 188（指令-状态残差与接触四态）**：以上一拍命令与本拍状态定义残差
$$e^{arm}_t = a^{cmd}_{t-1} - s^{arm}_t\in\mathbb R^{7}\text{（或 EE 空间 }\mathbb R^{6}\text{）},\qquad e^{grip}_t = a^{grip}_{t-1} - s^{grip}_t\in\mathbb R.$$
接触四态 $q_t\in\mathcal Q=\{\text{open},\text{stable},\text{slip},\text{blocked}\}$ 由判别器
$$P_\phi\big(q_t\mid \mathrm{stat}(e^{arm}_{t-L:t}),\ \mathrm{stat}(e^{grip}_{t-L:t}),\ s^{grip}_{t-L:t},\ v^{arm}_{t-L:t},\ \text{wrist-cam 特征}\big)$$
给出。自标注规则：commanded close 且开度收满但 wrist-cam 显示目标仍在原位→empty（记 open 类）；运输段开度停驻于 $w\in[w_{min},w_{max}]$ 且 $\|e^{arm}\|$ 小→stable；运输段开度回张 $>\delta$ 或周期振荡→slip；命令持续但 $\|e^{arm}\|$ 持续大且开度不变→blocked。若 P0 核查发现 state 键含电流/力矩，则 $e^{arm}$ 直接升级为力矩残差 $\tau^{meas}-\hat\tau^{model}$，本定义不变。

**定义 189（动作块内风险塑形）**：块 $c=(a_0,\dots,a_{T_a-1})$ 出块时由风险预测器 $\hat\rho=\Pr(\exists k< T_a:\ q_{t+k}\ne\text{open 前状态恶化})$ 决定块尾 $k_{sh}\in\{0,\dots,T_a-1\}$ 步替换为塑形模板：降速插值 / 原位保持 / 微退到上拍位姿。期望收益：设块内中途状态恶化概率 $\rho$，恶化后盲目执行损失 $\Delta S$（丢失的步骤分+进度），塑形代价 $c_{hold}$（节奏损失），塑形后经重抓挽回概率 $p_r$，则
$$\mathbb E[\text{shaped}]-\mathbb E[\text{blind}]=\rho\,(p_r\,\Delta S-c_{hold})\ \ge 0\iff p_r\Delta S\ge c_{hold}.$$
由 C3（部分进展计分）与 $c_{hold}$ 仅为一小段节奏损失，该条件在插拔/易滑任务上成立；在低风险任务上 $\rho\approx0$，塑形自动退化为盲执行。

**定义 190（干扰韧性状态机）**：状态集 $\{$EXEC, FREEZE, ASSESS, REPLAN, RESUME, FAILSAFE$\}$。触发证据
$$e^{hum}_t=\big[\text{人手/人形进 ROI}\big]\vee\big[\|e^{arm}_t\|>\tau_{int}\text{ 持续 }m\text{ 帧}\big]\vee\big[\text{目标实体位移}>\epsilon_{disp}\big].$$
EXEC→(e^hum)→FREEZE（零速保持+限速）；FREEZE→ASSESS（腕/头相机重定位目标与手爪状态）；ASSESS→REPLAN（目标丢失/抓握失效，触发重抓子策略）或 →RESUME（场景一致性 $\|T_{obj}^{new}-T_{obj}^{old}\|\le\epsilon_{scene}$）；REPLAN→RESUME→EXEC；总冻结时长超预算 $B_{freeze}$ 或恢复失败→FAILSAFE（安全收势，保留已得步骤分）。误冻结控制：触发需持续 m 帧 + 每 episode 冻结预算 $B_{freeze}$。

**定义 191（关节级柔顺限速）**：出侧后处理
$$\tilde a_t=\mathrm{clip}\big(\mathrm{smooth}(a_t),\ a_{t-1}\pm\delta_{max}\big),$$
平滑窗与 $\delta_{max}$ 按 joint/ee 分别整定；无学习成分、无证书。作用：降低有效刚度（外力下让位）、保护硬件、降低 §6 动作统计异常风险。

**定义 192（失败即数据与覆盖带机）**：单元矩阵 $\hat R\in[0,1]^{32\times5}$，每单元维护成功/失败计数与 Wilson 下界 $L_{n}^{(t,a)}$（顺序更新，继承 U54 顺序统计思想）。轴缺口 $\hat\Delta_a=\frac1{32}\sum_{t}(1-L_n^{(t,a)})$。采样分配按定义 187。失败片段自动标注（定义 188 规则 + wrist-cam 复核）后：其（物体、抓取位姿、扰动类型）三元组回灌为 $g_a$ 的新参数 $\theta_a$，并生成下一轮采集任务单。

**定义 193（增强保真度审计）**：对每个算子 $g_a$，在冻结数据预算上做「含/不含」A/B（顺序早停，Type-I ≤ α），以真实代理评测（自建台或官方 Runs 回放轴）为准；$g_a$ 保留当且仅当其目标轴弱单元改善且其他单元不降超过容忍 $\tau_{nt}$。这是对 U54 $\Delta\mu^{sim}$ 机制的竞赛化替代：用受控 A/B 代替仿真裕度修正。

**定义 194（分层采样优势）**：设各轴单元的边际收益 $u_a(d)$ 对数据量 $d$ 单调递减且凹，总期望分为 $\sum_a u_a(d_a)$（可加近似）。预算约束下最优分配满足 $u_a'(d_a)=\lambda$；线性化 $u_a(d)\approx u_a(0)+u_a'(0)d$ 且 $u_a'(0)\propto\hat\Delta_a$ 时，最优解为缺口比例分配 $\hat\Delta_a$-proportional；均匀分配仅在 $\hat\Delta_a$ 无离散度时最优。故只要各轴缺口存在差异（S7 与 B2 的推断成立），轴均衡分配严格优于均匀。证：拉格朗日/KKT。□

**定义 195（接触条件化 VLA）**：把 $z^f_t=\mathrm{MLP}(\mathrm{stat}(e^{arm}_{t-L:t}),\mathrm{stat}(e^{grip}_{t-L:t}),\hat q_t)$ 作为附加观测 token 拼入 VLA 输入序列；`observation.language` 保持原样入流。消融协议：基线（无 token） vs +token，在插拔组 vs 摆放组分别报告。

### 5. 算法伪代码

```python
# ── U56-A 运行时：PolicyService 内的 get_action / reset（单端口视角）──
class RFAIRP:
    def __init__(self, vla_ckpt, shape_cfg):
        self.vla = load_vla(vla_ckpt)            # 微调型 VLA/ACT/DP 皆可
        self.phi = load_contact_classifier()      # 定义188 四态判别器
        self.risk = load_chunk_risk_predictor()   # 定义189
        self.det  = load_hand_detector()          # 人手/人形 ROI
        self.reset()

    def reset(self):                              # 每 episode 一次（§1）
        self.fsm, self.freeze_left = "EXEC", 0
        self.B_freeze = shape_cfg["B_freeze"]
        self.hist = RingBuffer(keys=self.declared_obs_keys, offsets=self.obs_delta_indices)
        self.prev_cmd = None                      # 上拍命令（残差用）

    def get_action(self, obs):
        self.hist.push(obs)                       # 时间堆叠窗口（API 原生支持）
        e_arm  = self.prev_cmd.arm - obs.state.arm if self.prev_cmd else 0   # 定义188
        e_grip = self.prev_cmd.grip - obs.state.gripper if self.prev_cmd else 0
        q = self.phi(e_arm, e_grip, obs)          # open/stable/slip/blocked
        e_hum = (self.det(obs.images) or
                 norm(e_arm) > tau_int_persistent(m) or
                 object_displaced(self.hist, obs)) # 定义190

        if self.fsm == "EXEC":
            if e_hum and self.B_freeze > 0:
                self.fsm, self.freeze_left = "FREEZE", max_freeze_steps
            else:
                z_f = force_token(e_arm, e_grip, q)                    # 定义195
                chunk = self.vla.infer(self.hist.stacked(), obs.language, z_f)
                rho = self.risk(chunk, q, e_arm)                        # 定义189
                if rho > beta_sh:
                    chunk = shape_tail(chunk, mode=risk_template(q))    # 块尾保守化
                chunk = compliance_clip(chunk, delta_max)               # 定义191
                self.prev_cmd = chunk.tail()
                return chunk                                            # 整块返回（§3）

        elif self.fsm == "FREEZE":
            self.B_freeze -= 1
            if still_disturbed():
                return hold_chunk(compliance=True)                      # 零速保持
            self.fsm = "ASSESS"

        elif self.fsm == "ASSESS":
            T_obj = self.relocate(obs)                                  # 重定位目标
            if T_obj is None or q in ("slip", "open"):
                self.fsm = "REPLAN"
            elif scene_consistent(T_obj):
                self.fsm = "RESUME"
            elif self.B_freeze <= 0:
                self.fsm = "FAILSAFE"

        elif self.fsm == "REPLAN":
            self.fsm = "RESUME" if self.re_grasp(obs, T_obj) else "FAILSAFE"

        elif self.fsm == "RESUME":
            self.fsm = "EXEC"
            return self.resume_chunk(obs, T_obj)                        # 续段，重入 EXEC

        elif self.fsm == "FAILSAFE":
            return safe_park_chunk()                                    # 收势，保住已得步骤分

        self.ledger.append(dict(task=self.task_id, q=q, e_hum=e_hum,
                                fsm=self.fsm, axis=self.axis))          # 定义192 证据

# ── U56-B 数据引擎（离线循环）──
def U56_data_engine(matrix, ops, ckpt, budget):
    while budget.left():
        a = sample_axis(matrix, kappa)              # 定义187/192：缺口比例分配
        jobs = propose_collection(a, ops[a].theta, hard_case_seeds)
        episodes = collect_local_arena(jobs) + replay_official_runs(axis=a)
        labeled = auto_label(episodes, phi=self.phi, vis_check=True)   # 定义188
        ckpt = finetune(ckpt, labeled, mixture=axis_balanced(matrix))  # 定义187
        for g in ops:
            g.theta = update_from_failures(g.theta, labeled.failures)  # 定义192
            g.keep = ab_audit(g, ckpt, early_stop=True)                # 定义193
        matrix.update(eval_suite(ckpt, cells=32*5, holdout=True))      # Wilson 下界
    return ckpt, ops, matrix

# ── U56-C 部署：N 端口共享后端（I568）──
# for p in range(N): spawn(listener(8765+p) -> session_isolated_dispatch(backend))
# backend: 异步队列 + 背压 + 每端口独立 RingBuffer/reset 状态
# watchdog: VLA 超时 → 返回上一块的限速延续块（过 compliance_clip，保证动作良构）
```

### 6. 复杂度与资源

| 项 | 复杂度/开销 | 说明 |
|---|---|---|
| 残差与四态判别 | O(维数)+GRU 前向，<1ms/次 get_action | 纯 CPU；无新观测依赖 |
| 块内塑形/柔顺限速 | O(T_a)，<0.1ms | 出侧后处理 |
| FSM | O(1) | 状态数 6 |
| VLA 推理 | 主导项（模型而定） | 服务工程见 I568；T_a 与延迟稳定权衡 |
| 数据引擎 | 离线；微调 1–2 张推理级 GPU/轮 | 增强管线 CPU 集群 |
| 标注 | 自动为主，人工抽检 | 定义 188 自标注规则 |

### 7. 实验设计

- **E0（P0）接口与语义核查**：跑通官方 run_server/run_client 全链路；核查 `state.*_arm` 是否含电流/力矩（决定 I562 是「升级」还是「维持代理」）；核查 head_stereo ↔ cam_*_high 相机映射（C5）。产出：对齐报告。
- **E1 基线矩阵**：32 任务数据微调基线，在自建 32×5 抽样评测上测出轴缺口向量 $\hat\Delta_a$。假设：novel/human 轴显著弱于 pos/bg 轴（差距 ≥15 个百分点），插拔类任务成功率最低——若 S7「<30%」属实，该分布是主因候选。
- **E2 残差代理判别器**：真机日志自标注 + 人工抽检。假设：力矩可得时 slip/blocked F1 ≥0.85；纯位置残差代理 F1 ≥0.70；wrist-cam 复核再 +0.05。
- **E3 块内塑形开/关对照**：同 ckpt 各 100 episodes。假设：步骤分 +≥5%、成功率 +≥3pp、节奏损失 <8%。
- **E4 人为干扰 FSM**：推臂/挡视线/抽物 × 30 episodes。假设：检出延迟 <0.5s、误冻结率 <5%、恢复成功率 ≥60%、FAILSAFE 保底步骤分 >0。
- **E5 五轴增强消融**：uniform vs 轴均衡（定义 187/194），同数据量。假设：最弱轴 +≥8pp，其他轴回退 ≤2pp；保真度审计剔除 ≥1 个负迁移算子。
- **E6 接触 token**：定义 195 消融。假设：插拔组 +≥4pp，摆放组不降。
- **E7 端到端提测**：官方评测（成功率+步骤分，实时榜单）。假设：相对纯基线平均成功率相对提升 ≥10%（如 28%→31%+），步骤分因部分进展回收显著提升；若首轮回测未达标，按 E1 矩阵回灌定位弱单元。

### 8. 风险登记（R581–R593；U55 R556–R580 随证书线冻结）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R581 state 键无电流且位置残差不敏感 | I562 失效 | 中 | wrist-cam 视觉复核兜底；EE 残差；夹爪残差独立可用 |
| R582 相机映射不清（C5） | 训练/评测分布错位 | 高 | E0 P0 核查；对齐适配层 + 颜色标定校验 |
| R583 增强负迁移 | 白烧预算 | 中 | 定义 193 顺序早停审计 |
| R584 误冻结扣步骤分 | 步骤分回退 | 中 | m 帧持续 + B_freeze 预算 + 回归测试 |
| R585 塑形过保守 | 节奏慢扣分 | 中 | 只塑形块尾 k 步；rho 阈值自校准 |
| R586 共享后端阻塞/状态串扰 | 评测异常/失信 | 中 | 异步队列+背压；每端口隔离会话；E0 演练 |
| R587 延迟抖动被 §6 公示 | 可信度扣分 | 中 | T_a 扫描；watchdog+限速降级块 |
| R588 官方 Runs 视频不可得 | I564 缺料 | 中 | 以本地评测台为主，官方仅校准 |
| R589 规则细节与假设不符（五轴命名/步骤分公式） | 策略错轴 | 中 | S6 人工核读后重映射（定义 187 可无损换名） |
| R590 VLA 超时/崩溃 | 单集归零 | 低 | watchdog 降级块；FAILSAFE |
| R591 过拟合本地评测台 | 榜单不涨 | 中 | 留出轴随机化；官方回放校准 |
| R592 干扰动作触发赛会安全判罚 | 取消成绩 | 低 | I567 限速+零反作用行为（只让不让打） |
| R593 榜单「<30%」为误传 | 预期校准偏差 | 低 | 以 E1 本地矩阵为准，不赌榜单数 |

**最大风险**：**力觉代理的信号可得性（R581+R582 联合）**——整条「力控」线建立在「位置残差/夹爪残差确实携带接触信息」之上；若 G1 内环跟踪器对接触做了强补偿、或 state 语义与预期不符，I562/I563 退化为纯视觉方案，本轮最大差异化随之蒸发。缓解：E0/E2 前置为 P0；视觉兜底路径（wrist-cam 接触特征 + 物体位姿一致性）在架构上常开，保证「力锚不在，引擎仍转」。

### 9. 修剪与继承表（U47→U56）

| U 系列 | 处置 | U56 去向 |
|---|---|---|
| U47 活体地图/缺口侦察 | 保留（降维） | I564 覆盖带机 |
| U48 金融定价/预算分配 | 保留（降维） | 定义 187 采样分布 |
| U49 三层验证 | 冻结 | — |
| U50 场景图迁移界 | 冻结 | — |
| U51 流式证书 | 冻结 | — |
| U52 安全契约/CBF/事务 | 保留（降维） | I566 块内塑形；I567 限速 |
| U53 开放集检测/屏蔽恢复 | 保留（降维） | I562 残差判别；I565 FSM |
| U54 真机认证/顺序统计/Δμ^sim | 部分保留 | Wilson 下界入 I564；A/B 保真度审计替代 Δμ^sim |
| U55 联邦/手眼互验/分布式 CBF/账本 | 冻结 | —（竞赛无机队场景） |

### 10. 一句话押注

最值得押注的创新点：**「指令-状态残差力觉代理 + 动作块内风险塑形」（I562+I566）**——它是唯一同时满足「零新硬件、完全 API 合法、不重训大模型、直接兑换成功率与步骤分、并为数据引擎持续生产接触困难样本」五项约束的切入点；其余创新点都建立在它的证据之上。
<!-- ARTIFACT:END -->

