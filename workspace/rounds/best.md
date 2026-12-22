# 灵感循环 · 跨轮保留文件（想法区、产物区整体覆盖写入）

> 本文件由 xuen 维护：『想法区」「产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 本轮（灵感词：UniBot世界挑战赛 / 续航能力 / 双臂协作）

> 检索日期：2026-12-22。目标赛事：Unitree **UniBot World Challenge（UniBot-V1，G1 桌面泛化操作）**，无歧义（官方站确认）。本轮定位：**深化与修剪**上一版 RAPID-SKILL v2，不推倒重来。三个灵感词的产出：v2 的 VAMC「预算元控制」升级为 **EPC 配速-续航控制器**；新增 **SUS 系统续航/状态卫生**与 **BIC 双臂角色化协调**；v2 的 9 个创新点全部保留，净增 3 项并设冻结线。

## 一、本轮核实到的关键事实（相对 v2 的增量）

### 1.1 官方：双手协调是 32 任务的三大支柱之一

- 官方挑战页本轮复验：**“32 项真实世界桌面操作任务，涵盖抓取、放置与双手协调”**（32 real-world tabletop manipulation tasks — grasping, placement and bimanual coordination）。即官方自己把任务集定义为 grasp / place / **bimanual** 三大类——「双臂协作」不是我们外加的视角，是官方任务集的一等公民（https://unibot.unitree.com/challenges.html，检索 2026-12-22）。
- 参赛流程七步（注册→登录→提交模型→预约测试时段→本地部署 observation→action API→评测系统按时段自动连真机→成功率/步骤分自动上榜）：排行榜页面宣称“结果实时反映到排行榜”，但 leaderboard 仍显示 Coming Soon（https://unibot.unitree.com/leaderboard.html，检索 2026-12-22）。评测是**预约时段制**，意味着选手会经历多次会话，长会话稳定性重要性上升。

### 1.2 接口复验：三个 v2 未写透的细节

（https://github.com/unitreerobotics/unibot_submission，检索 2026-12-22）

- **动作目录含 `action.pivot[7]`（shared）**：joint/ee 两种模式都必须返回下肢/pivot 目标。G1 桌面操作里腰部 1 DOF + 下肢 pivot 是双臂工作空间补偿的关键自由度——双臂够不着/姿态歪，第一补偿源是 pivot 而不是手臂。
- **评测机器人数量 N 由主办方另行公布、随机顺序评测；端口必须精确等于 N**。官方给两种部署方案：①每端口独立进程（最稳，N 份模型显存）；②共享模型 + 自实现调度（必须并发 + 每端口状态隔离）。这把「服务架构」从加分项变成规则的一部分。
- **token 三重校验**（metadata 握手 + 每步 `meta.token` + 环境变量）；**§6 可信度条款**明确：逐步响应延迟及其波动、返回动作的统计规律，可能随成绩一起公示。

### 1.3 双臂任务 rubric 实证（本轮新抓）

- **T16 叠毛巾（Hard）**：挥正(20)→上下对折(20)→抓左边对折(20)→抓右边对折(20)→放旁边(20)；human_1/human_4 都会“将叠完的毛巾翻开”（双边回滚干扰）。
- **T19 拉上拉链（Medium）**：摆正收纳包(50)→拉上拉链(50)；human_4 “拉上拉链之后拉开”。
- **T18 收拾书包（Medium）**：抓文具盒(25)→**抓书包并拉过来(25)**→把文具盒放入书包(25)→拉上书包拉链(25)；human_1/human_4 分别移动文具盒/书包。
- 关键观察：T18 的步骤 2+3 在演示里极可能是**“一臂拉书包靠近 + 另一臂放文具盒”的时间重叠**——官方按两个 25 分子目标计分，但执行上是 stabilize–manipulate 配对。T19/T16 的拉链、对折同理。这是本轮 BIC 的实证起点（https://unibot.unitree.com/tasks_v2/fold_towel/info.json；/zip_up/info.json；/pack_bag/info.json，检索 2026-12-22）。

### 1.4 G1 本体参数：「续航」的物理底座

（https://www.unitree.com/cn/g1，检索 2026-12-22）

- **续航约 2h**，9000mAh **快拆**智能电池，充电器 54V/5A（≈270W，9Ah×54V≈486Wh → 理论约 1.8h 充满，估）。
- 单臂 5 DOF（标准版无腕部自由度，EDU 可选 +2 腕 + Dex3-1 灵巧手）；手臂最大负载约 2–3kg；臂展 0.45m；带电池约 35kg。
- 推论：评测日每台 G1 连续工作约 2h 必换电；换电=重上电=零位/相机/夹爪状态可能微漂移。TabTabTab 自报 8 台 × 约 4h（2026-12-18 复盘，本轮其博客为 SPA 无法重抓正文，引用上一轮 2026-12-22 检索记录），意味着**换电是评测日的必然事件而非例外**。

### 1.5 相关研究（本轮新增）

- **Time-Aligned Sim-Real Co-Training and Guarded Execution for Dual-Arm Manipulation**（arXiv:2612.27965，2026-12）：双臂时间对齐 + 护栏执行，佐证“双臂计划的时间对齐”是公认难点（https://arxiv.org/abs/2612.27965，经 export.arxiv.org 查询，检索 2026-12-22）。
- 其余低延迟/动作块工作（RTC、REMAC、AAC、RACE、PTS、ChunkAct）沿用 v2 已核来源（检索 2026-12-22）。

### 1.6 排行榜与头部证据现状

- 官方排行榜/Runs 仍 Coming Soon；**不引用任何官方榜单名次**。TabTabTab 31.6% 成功率 / 52.1 步骤分为团队自报（2026-12-18），继续作为“强队公开证据”而非榜单事实。

## 二、头部方案瓶颈再分析（v2 结论 + 本轮两个新推断）

v2 已确认的四个瓶颈（终止检测 17%→90%、1s 级延迟/3 GPU 每机器人、纯真机数据、感知/接口一票否决）继续有效。本轮新增两个**架构推断**（来源是我们自己的分析，非 TabTabTab 报告，须标注为推断）：

- **推断 1：双臂任务的“计划代际撕裂”**。TabTabTab 式 16/32 缓存切片是单臂思维：若左右臂独立走缓存/重规划流水线，两臂可能拿到**不同代际**的计划（左臂新计划、右臂三秒前缓存），在 fold/zip 这类需要亚秒级相位配合的任务上直接撕裂协调。16 步服务粒度（≈0.53s）下，一次撕裂就是一次对折失败。接口本身不阻止这一点——`get_action` 一次返回双臂动作，是否同步取决于选手实现。
- **推断 2：长会话性能漂移**。N 端口 × 4h+ × 数千 episodes 的 Python 推理服务，内存泄漏（SPT 时序窗口、缓存字典、日志、websocket 队列）、reset() 不彻底导致跨 episode 状态污染、GPU 热降频/显存碎片、批处理队列退化，都会让后段评测的 p95 与成功率悄悄劣化——而官方 §6 恰恰把延迟波动计入可信度并可能公示。TabTabTab 未报告此类问题（未知风险区），但评测预约时段制 + 随机顺序意味着任何人都会暴露在这类风险下。

## 三、灵感词映射

### 3.1 「续航能力」→ 三层展开（本轮主轴）

1. **episode 内：180s 是“操作续航”，不是“冲刺时间”**。32 任务 × 10 次的排名比的是**总量与稳定性**，不比单次极限速度。TabTabTab 的“在完成姿势上停留 >1 分钟”就是续航浪费——把 180s 建模为可分配预算，做**任务级配速计划 + 在线重配速**：rubric 权重 × 演示统计耗时 → 每技能时间配额，SPT 进度对照配速曲线，落后则提速/降级低权重步骤，超前则换稳定执行。新增一等指标 **active-time ratio**（有效操作时间占比）。→ **I10 EPC**。
2. **会话间：系统续航（长会话稳定性）**。4h+ 服务马拉松的内存/状态/GPU 漂移治理：泄漏审计、reset() 全量自检、episode id 唯一性、episode 边界滚动重启 worker、soak test ≥8h、p95 滑窗漂移告警。→ **I11 SUS**。
3. **本体侧：约 2h 电池与换电事件**。快拆电池 + 换电后自动 60s 自检（零位回归、夹爪命令-观测一致性、相机 FOV/曝光 vs 基准帧、dry-run），不占用评测时段；备双电池/多充。→ 并入 I11 的 **BRS（Bot-Readiness SOP）** 小节。
- （能耗/GPU·h 维度已在 v2 LSS 成本模型覆盖，不单列。）

### 3.2 「双臂协作」→ BIC：角色化双臂技能

- 官方三大支柱之一（1.1）+ T16/T18/T19 rubric 实证（1.3）+ G1 单臂 5 DOF/负载 2kg 的本体约束（1.4）+ 双臂时间对齐是公认难点（1.5）。
- 方案四件事：①技能 schema 增加 **lead/support 角色 + 协调模式**（symmetric / leader-follower / sequenced）；②数据侧从 32k 演示自动统计**双臂并动率**与模式谱；③执行侧 **support 臂长周期保持**（低频重规划、高刚度、drift 谓词）——双臂任务里一半的“手”不必每 0.5s 重规划，直接省 LSS 慢调用预算；④**双臂同步切片**：同一 get_action 双臂同源计划、缓存切片带版本号同步推进，禁止一臂新计划一臂旧缓存。→ **I12 BIC**。

### 3.3 「UniBot世界挑战赛」→ 把 1.2 的接口细节落进服务架构

- N 随机 + 双部署方案 + §6 可信度条款，直接决定 LSS 的共享后端设计（每端口独立 KV/队列 + 共享推理后端批处理 + 每 episode 断言）与 SUS 的验收标准。BRS/自检流程围绕“预约时段 + 随机顺序”组织。

## 四、对 v2 清单的修剪与深化

| v2 条目 | 本轮处理 | 理由 |
|---|---|---|
| I1 SKT / I2 SPT / I3 LSS（P0 三件套） | **保留，冻结**：P0 不再新增模块，只允许吸收新需求 | LSS 吸收“双臂同步切片”约束；SKT/SPT 吸收双臂特征与模式谱 |
| VAMC 预算/元控制 | **升级为 I10 EPC（配速-续航控制器）**：任务级配速计划 + 在线重配速 + active-time ratio | 灵感词“续航”核心洞察：耐力赛靠配速不靠冲刺 |
| RDE（已裁剪）/ 其余 v2 条目 | 保留 | — |
| 新增 I11 SUS（系统续航+状态卫生+BRS） | 本轮新增 P1 | 评测预约时段制 + §6 可信度 + 2h 电池，官方证据链完整 |
| 新增 I12 BIC（双臂角色化+同步切片） | 本轮新增 P1 | 官方三大支柱 + rubric 实证 + 时间对齐文献 |
| **冻结线** | 清单 12 项封顶：P0=3，P1=6，P2=3；下一轮只允许换血/深化，不允许净增 | 防止清单膨胀失去焦点 |

## 五、创新点清单（摘要；完整字段见产物区）

- I1 SKT（P0）技能分类与共享 SkillGraph —— 不变，吸收 bimanual 模式谱标注。
- I2 SPT（P0）技能进度/终止头 —— 不变，输入增加双臂差分特征，输出可加“物体-支撑臂相对位姿保持”谓词。
- I3 LSS（P0）延迟/成本感知服务 —— 不变，新增“双臂同步切片”硬约束。
- I10 EPC（P1）配速-续航控制器 —— 任务级时间配额 + 在线重配速 + active-time ratio ≥85% 目标。
- I11 SUS（P1）系统续航与状态卫生 —— soak ≥8h、泄漏审计、滚动重启、BRS 换电自检。
- I12 BIC（P1）双臂角色化协调 —— lead/support + 三种协调模式 + support 臂低频保持 + 同步切片。
- I4 JSP / I5 RFR / I6 SBD（P1）不变；I7 PCG / I8 EVA / I9 ASA（P2）不变。

## 六、本轮一句话下注

**押注：把「续航」当一等约束来做——EPC 用任务级配速把 180s 的有效操作时间占比提到 ≥85%，SUS 保证 4h 服务马拉松零状态污染、p95 不漂移，BIC 用 lead/support 角色化 + 双臂同步切片吃下官方三大支柱里的“双手协调”；三者全部复用 v2 的 SPT/LSS 基础设施，几乎纯软件、无需新真机数据即可先验证 EPC 与 SUS。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# RAPID-SKILL v3: 技能中心 · 配速与续航感知 · 双臂角色化的 UniBot-V1 通用操作方案

> 检索日期：2026-12-22。基于 v2 迭代：P0 三件套（SKT/SPT/LSS）冻结；VAMC 升级为 **EPC 配速-续航控制器**；新增 **SUS 系统续航/状态卫生**与 **BIC 双臂角色化协调**；v2 的 9 个创新点全部保留，清单 12 项封顶并设冻结线。灵感词：UniBot世界挑战赛 / 续航能力 / 双臂协作。所有外部信息见 §16。

## 0. 本轮更新摘要（v2 → v3）

| 维度 | v2 | v3（本轮） | 依据 |
|---|---|---|---|
| 元控制 | VAMC 预算/元控制器 | **I10 EPC**：任务级配速计划 + 在线重配速 + active-time ratio | 180s×32 任务×10 次的排名比总量与稳定性；TabTabTab“完成姿势停留 >1 分钟”是续航浪费（2026-12-18 复盘） |
| 系统工程 | 接口检查清单 | **I11 SUS**：长会话续航（泄漏审计/滚动重启/soak ≥8h）+ BRS 换电自检 | G1 官方续航约 2h、快拆电池（官网参数页，2026-12-22）；官方 §6 延迟波动计入可信度；评测为预约时段制 |
| 双臂 | `bimanual` 仅作技能 token | **I12 BIC**：lead/support 角色 + 三种协调模式 + support 臂低频保持 + 双臂同步切片 | 官方“抓取、放置与双手协调”三大支柱（challenges 页，2026-12-22）；T16/T18/T19 rubric 实证 stabilize–manipulate 配对；arXiv:2612.27965 时间对齐 |
| 接口认知 | 基本一致 | 新增：`action.pivot[7]` 必返、token 三重校验、N 台随机顺序评测（N 另行公布）、官方双部署方案 | https://github.com/unitreerobotics/unibot_submission（检索 2026-12-22） |
| 排行榜 | Coming Soon | 仍 Coming Soon；TabTabTab 31.6%/52.1 维持“团队自报”定位 | leaderboard.html（检索 2026-12-22）；其博客本轮为 SPA 空壳，正文沿用 2026-12-22 早前检索 |

**一句话**：v3 不改 v2 的骨架，而是把三个灵感词变成三块“复用 SPT/LSS 基础设施、几乎纯软件”的增量——配速（EPC）管 180 秒怎么花，SUS 管 4 小时会不会漂，BIC 管双手怎么不打架。

## 1. 赛事、接口与预算（v3 复验版）

### 1.1 任务集与排名

- 官方定义：**32 项真实世界桌面操作任务，涵盖抓取、放置与双手协调**（grasping, placement and bimanual coordination）（https://unibot.unitree.com/challenges.html，检索 2026-12-22）。32,000 演示 / 169 小时，5 类泛化（位置变化、干扰物、背景差异、未见物体、人为干扰），通才赛道单模型，按平均成功率（首要）与步骤分（次要）排名。
- 排名目标（字典序）：$\max \mathbb E[S_{\text{succ}}]$，$\mathbb E[S_{\text{step}}]$ 作 tiebreaker；训练用 SPT 进度估计构造可微代理（同 v2）。
- 官方排行榜/Runs 仍 Coming Soon（检索 2026-12-22）；TabTabTab 自报 31.6% / 52.1（2026-12-18）仅作强队证据。

### 1.2 接口要点（复验 https://github.com/unitreerobotics/unibot_submission，检索 2026-12-22）

- policy 类：`metadata`（control_space / obs_delta_indices / image_resize / action_chunk_size / token）+ `get_action(obs)` + `reset()`。
- 观测 4 相机（480×640 RGB）+ 双臂 7+7 + 双 EE 位姿 6+6 + 双夹爪 1+1 + 下肢 15 + language；动作 `action.pivot[7]`（shared，joint/ee 都必须返回）+ 双臂 joint 或 ee + 双夹爪 + `meta.token`（握手 + **每步**校验）。
- `action_chunk_size` $T_a$ 在 metadata 固定；`get_action` 一次返回双臂同步的 $T_a$ 步。
- **评测机器人数量 N 由主办方另行公布、随机顺序**；端口 8765 起、数量精确等于 N；官方推荐两种部署：①每端口独立进程（N 份显存）②共享模型 + 自实现调度（必须并发 + 每端口状态隔离）。
- **§6 可信度**：逐步响应延迟及波动、动作统计规律可能随成绩公示。
- 数据集：HF collection 32 repo / ~33,276 episodes / LeRobot v3 / Apache-2.0（https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset，检索 2026-12-22）。

### 1.3 双臂任务 rubric 实证（检索 2026-12-22）

| 任务 | rubric | human 干扰 | 双臂解读 |
|---|---|---|---|
| T16 叠毛巾 (Hard) | 挥正 20→上下对折 20→抓左对折 20→抓右对折 20→放旁边 20 | 双人注记均为“将叠完的毛巾翻开”（双边回滚） | 挥正/对折是 symmetric 双臂；后半段可 sequenced |
| T19 拉上拉链 (Medium) | 摆正收纳包 50→拉上拉链 50 | “拉上拉链之后拉开” | 拉链 = 一手固定布料/拉链座（support）+ 一手拉头（lead） |
| T18 收拾书包 (Medium) | 抓文具盒 25→抓书包拉过来 25→放入 25→拉上拉链 25 | 分别移动文具盒/书包 | 步骤 2+3 天然是“一臂拉书包 + 一臂放盒”的时间重叠（stabilize–manipulate） |

推论：官方把重叠的双手动作拆成独立计分子目标——**评分上可分解、执行上必须协调**。这正是 rubric 感知技能分解（SKT）+ 双臂角色化（BIC）的用武之地。

### 1.4 G1 本体约束（https://www.unitree.com/cn/g1，检索 2026-12-22）

- **续航约 2h**；9000mAh 快拆电池；充电器 54V/5A（≈270W；9Ah×54V≈486Wh → 理论充满约 1.8h，估算）。
- 单臂 5 DOF（标准版无腕部自由度；EDU 可选 +2 腕 / Dex3-1 灵巧手）；手臂负载约 2–3kg；臂展 0.45m；腰部 1 DOF；下肢通过 `action.pivot[7]` 补偿。
- 推论：评测日每台约 2h 必换电 → 换电 = 重上电 = 零位/相机/夹爪可能微漂移 → 需要标准化自检（见 I11·BRS）。双臂协调的工作空间补偿第一来源是 pivot/腰部，而非腕部。

## 2. 头部证据与瓶颈（v2 结论 + 两个新推断）

### 2.1 TabTabTab 公开证据（自报，非官方榜单）

沿用 v2（2026-12-18 复盘，本轮重抓其博客为 SPA 空壳、正文无法复核，引用上一轮 2026-12-22 检索）：31.6% 成功率 / 52.1 步骤分；FLUX 3 Action 主模型 + Qwen3.5-9B LoRA orchestrator（每 0.5s 看相机）；整任务 prompt 0.19 progress/0% 成功 → 子任务 prompt 0.76/31%；orchestrator 选步 93.7%、终止检测早期 17%→最终 90%；32 步计划按 16 步服务、隔次真跑其余缓存；8 台 × 3 张 H20；纯真机数据（sim 数据真机不迁移、放弃 RL）；相机 FOV 不匹配一票否决；夹爪故障靠 live monitor 发现；同 checkpoint 同场景 17% 翻转、100 episodes 可分辨约 12 个百分点。

### 2.2 本轮两个新推断（来源：我们自己的架构分析，非 TabTabTab 报告）

- **推断 1｜双臂“计划代际撕裂”**：16/32 缓存切片是单臂思维。若左右臂独立走缓存/重规划（或级联只对一臂触发），两臂会拿到不同代际的计划；在 fold/zip 需要亚秒级相位配合时，一次撕裂 ≈ 一次对折/拉链失败。$T_a=16\approx0.53$s 的服务粒度下这必然发生，除非**显式保证双臂同源同步**（接口不阻止，取决于选手实现）。
- **推断 2｜长会话性能漂移**：N 端口 × 4h+ × 数千 episodes 的 Python 服务，存在内存泄漏（SPT 时序窗口、缓存字典、日志、websocket 队列）、`reset()` 不彻底的跨 episode 状态污染、GPU 热降频/显存碎片、批处理队列退化；后段评测的 p95 与成功率悄悄劣化，而官方 §6 恰把延迟波动计入可信度。评测预约时段制 + N 随机顺序意味着无人豁免。

### 2.3 可攻击缺口（v3 视图）

G1 技能终止/进度（SPT）；G2 延迟/成本（LSS）；G3 技能共享（SKT/SBD）；G4 真机失败恢复（RFR）；G5 感知/接口鲁棒（PCG）；**G6 时间预算治理（新，EPC）；G7 长会话稳定性（新，SUS）；G8 双臂协调（新，BIC）**。

## 3. 系统总览（v3）

```
4 相机 + 双臂/夹爪/下肢状态 + 指令 l（无 task id）
        │
        ▼
[PCG 感知规范化：FOV/裁剪/色彩/背景] → [技能参数 grounding：对象/部件/3D/缺失检测]
        │
        ├──────────────► [SPT 技能进度/终止头] ──► p_done, p_boundary, ρ_t, 熵, 停滞/回滚
        │                   ▲ 双臂差分特征 + 支撑保持谓词（v3）
        ▼                   │
[技能选择器：指令 → 技能序列 + 参数（含 BIC 角色标注）]
        │
        ▼
[EPC 配速-续航控制器（v3，原 VAMC 升级）] ──► 每技能时间配额 c_k / 在线重配速 / SECURE-YIELD
        │                        │
        ▼                        ▼
[技能条件策略：WAM/VLA，技能边界/OOD/停滞时调用]        [元动作：CONTINUE/SWITCH/RECOVER/REPLAN/SECURE/YIELD]
        │
        ▼
[LSS：技能级缓存 + 投机执行 + 级联 + deadline 调度]
        │  （v3 硬约束：双臂同源计划 + 缓存切片版本号同步推进）
        ▼
[快技能控制器执行 30–50Hz] ──► [RFR 故障监控] ──► [SUS 状态卫生断言/泄漏审计（v3）]
        ▲
        └── SKT 技能库 / SBD 技能均衡 / 真机失败飞轮 / BIC 模式谱（离线）
```

## 4. SKT：Rubric-Derived Skill Taxonomy & SkillGraph（P0，冻结）

- 32 个 `info.json` 的 `score_steps`（约 100 个子目标）→ 约 12 个共享技能 token + 参数 schema + SkillGraph（任务 × 子目标 × 技能 × 权重 × 演示帧区间）。技能词表、schema、标注流程同 v2（grasp/place/insert/extract/stack/fold/zip/rotate/pour/sort/pack/bimanual）。
- **v3 增量（吸收 BIC）**：每个子目标标注双臂模式谱：`symmetric`（对称同时动，如抖毛巾）/ `leader-follower`（主从，如一臂拉书包一臂放盒）/ `sequenced`（序贯）。标注方法：演示中左右臂 EE 速度同时超阈值的时间占比自动统计 + VLM 抽检 10%。
- 指令 → 技能序列映射不依赖 task id（句向量/LLM + rubric 关键词回退 + SPT 停滞重规划）。
- 风险与缓解同 v2：rubric 歧义（折叠/倾倒边界模糊）→ 人工抽检、复合技能、SPT 闭环校验。

## 5. SPT：Skill Progress & Termination Head（P0，冻结）

- 10–50M 轻量时序头（冻结 DINOv2/SigLIP + 时序 Transformer/GRU；<20ms，每 8–16 tick 推理一次），输入 $o_{t-L:t}$、本体状态、技能 token/参数，输出 $p_{\text{done}}, p_{\text{boundary}}, \{p_k\}, \rho_t, u_t$、stall、rollback。损失：focal BCE + 边界 + 顺序/单调/时序/校准正则；共形校准 + 滞回（$\tau_{\text{done}}\approx0.85$–0.9，$N_{\text{on}}=2$–3）。标签：rubric 顺序 + VLM 伪标注 + 变化点（夹爪开合/位移/光流）+ DTW + 人工抽检 10%。打 TabTabTab 终止 17%→90% 的痛点。
- **v3 增量（吸收 BIC/EPC）**：
  - 输入加入**双臂差分特征**：左右 EE 相对位姿、双夹爪状态差、（对 fold）两臂间距收敛趋势；谓词如“对折完成 = 两臂间距 < d 且毛巾角点聚拢”。
  - 输出加 **support 保持谓词** $p_{\text{hold}}$（支撑物体/姿势未漂移的概率），供 BIC 的 support 臂 drift 检测。
  - $\rho_t$ 同时喂给 EPC 做配速对照（见 §7）。
- 风险与 kill criteria 同 v2：边界 F1 < 0.8 或优于不了 VLM 终止 → 回退子任务 prompt + VLM 终止，SPT 仅监控。

## 6. LSS：Latency- & Cost-Aware Skill Serving（P0，冻结）

- 技能级计划缓存（键：技能+参数+状态桶+指令哈希；失效：技能切换/停滞/回滚/OOD/故障）、投机执行（$T_a$ 固定、内部 $H_{\text{plan}}=kT_a$，慢模型每 $k$ 次请求跑一次）、级联路由（不确定性 $u_t$ 门控慢调用）、deadline 调度、共享后端批处理、p95/动作规律性监控。目标：慢调用 -50%、GPU/机器人 ≤1（TabTabTab 式基线约 3 张 H20/台，检索 2026-12-22 复核）。RTC/REMAC 式 chunk 拼接防边界跳变。
- **v3 增量（吸收 BIC）——双臂同步切片硬约束**：
  1. 一次 `get_action` 返回的双臂动作必须**同源同代**：同一计划生成、同一版本号；
  2. 缓存切片推进时双臂计数器同步（禁止“左臂新计划右臂旧缓存”）；
  3. 级联触发时**成对失效**：任一臂触发重规划 → 双臂计划整体重生成（support 臂的重规划由 BIC 单独低频处理，见 §8）；
  4. 元数据与监控按“双臂计划代差”新增指标：`plan_generation_gap`（应恒为 0）。
- 成本模型同 v2：$C_{\text{ep}}=N_{\text{slow}}T_{\text{slow}}+N_{\text{fast}}T_{\text{fast}}+N_{\text{orc}}T_{\text{orc}}$（GPU·s），success per GPU·h 与 $/100 episodes 作一等指标。
- 风险与回退同 v2：缓存陈旧→状态偏差检查/短有效期；动作异常→退回每 chunk 调慢模型的安全模式。

## 7. EPC：Endurance-Pacing Controller（P1，新，由 VAMC 升级）

### 7.1 动机

- 排名按 32 任务 × 10 次 × 5 类泛化的**平均**成功率/步骤分——耐力赛逻辑：拼的是每集 180s 的稳定产出，不是单集极限。TabTabTab 自述机器人在完成姿势上停留 >1 分钟（2026-12-18）——这就是“续航浪费”的直接证据。
- v2 的 VAMC 只有“剩余时间/慢调用预算”两个标量；v3 把预算治理提升为**配速（pacing）**：像马拉松一样按赛段分配体力，而不是靠体感冲刺。

### 7.2 任务级配速计划（离线）

对任务 $i$，rubric 步骤 $k$（权重 $w_k$，技能 token $s_k$）：

- 演示统计耗时 $\bar t_k$（SkillGraph 帧区间）与方差；SPT 上线后用真实 episode 校准。
- 配额 $c_k=\bar t_k \cdot \gamma_k$，$\gamma_k$ 为难度系数（接触丰富/变形体技能放宽：插入/折叠/倾倒 $\gamma\in[1.3,1.6]$；简单抓放 $\gamma\in[0.8,1.0]$）。
- 约束 $\sum_k c_k \le 180 - t_{\text{reserve}}$，预留 $t_{\text{reserve}}\approx 20$–30s 给恢复/重试/SECURE。
- 输出：配速曲线 $V_i(t)$（$t$ 时刻应达到的累计 rubric 分）。

### 7.3 在线重配速（每 SPT 周期）

- 进度偏差 $e_t=\rho_t - V_i(t)$（SPT 的在线步骤分估计 vs 配速曲线）：
  - $e_t > 0$（超前）：允许更稳执行；对接触技能降低速度/提高确认帧数；
  - $e_t < -\theta_{\text{slow}}$（落后）：提高慢调用频率、启用更激进重定时（RACE/PTS 式把 chunk 时间参数压向物理极限，接触技能除外）、对当前步骤判“低权重且难”则**降级执行**（快速完成拿部分分，不追求完美）；
  - $e_t < -\theta_{\text{skip}}$（严重落后）：SECURE——跳到剩余可达子目标中“成功概率 × 权重”最大者，或直接 SECURE 已完成部分。
- 元动作表（继承 VAMC 并参数化）：CONTINUE / SWITCH / RECOVER / REPLAN / **PACE-DOWN（超前，求稳）** / **PACE-UP（落后，提速或降级）** / SECURE / YIELD。
- 决策规则：$\max_a \mathbb E[\hat P_{\text{succ}}(t+\Delta)\mid a]$ s.t. $\tau_{\text{rem}}\ge0, B_{\text{slow}}\ge0$；慢调用性价比 $\Delta\hat P_{\text{succ}}/\Delta t_{\text{slow}} > \lambda_{\text{time}}(e_t)$，$\lambda_{\text{time}}$ 随落后程度自适应下调（落后时更愿意花时间换成功）。

### 7.4 新一等指标：active-time ratio

$$
\text{ATR} = 1 - \frac{t_{\text{stall}} + t_{\text{wait}} + t_{\text{redundant}}}{180},
$$

- $t_{\text{stall}}$：SPT 判停滞的时长；$t_{\text{wait}}$：等待慢模型/缓存的空转；$t_{\text{redundant}}$：已完成子目标上的残留执行（TabTabTab 的“停留 >1 分钟”属于此类）。
- **目标 ATR ≥ 0.85**（对照：若停留 1 分钟 + 空转 20s，ATR ≈ 0.33——按 TabTabTab 自述行为推算的示意下界，非其官方数据）。
- 报告口径：ATR 与成功率/步骤分同报；EPC 消融（on/off）看 ATR 与“完成子目标数/集”。

### 7.5 与其他模块的耦合

- SPT：提供 $\rho_t$、stall、rollback 与每技能完成事件（配速计账的输入）。
- LSS：EPC 的 PACE-UP 提高 $\tau_{\text{slow}}$ 通过率（更愿意慢调用）；SECURE 减少“高成本低回报”技能的慢调用。
- RFR：RECOVER 的重试上限由剩余配额 $c_k - t_k^{\text{used}}$ 决定（时间不够就不重试，转 SECURE）。
- 评测自检：每集记录配速偏差曲线，离线校准 $\gamma_k$ 与 $\bar t_k$。

### 7.6 风险与 kill criteria

- 配速计划过拟合演示时长（真实 episode 分布漂移）→ 在线校准 + 温和的 $\theta$ 阈值；EPC 只建议不强制（最终决策仍过元控制器安全性检查）。
- 降级执行可能破坏后续子目标前提 → 降级仅对“无后续依赖”的步骤（查 SkillGraph 依赖）。
- **Kill**：EPC on 使成功率下降 >2 个百分点（配对 100 episodes）→ 关闭 PACE-UP 降级路径，只保留 ATR 监控与 SECURE。

## 8. SUS：System Endurance & State Hygiene（P1，新）

### 8.1 动机

- 评测为**预约时段制**、N 台随机顺序、服务需在线数小时（challenges 页流程 4–6 步；README §5，检索 2026-12-22）；官方 §6 将逐步延迟波动与动作统计规律计入可信度并可能公示。
- 推断 2（§2.2）：数千 episodes 的 Python 服务必然面临泄漏/污染/漂移。这类故障不响铃——只是后段成绩变差。
- 本体侧：G1 续航约 2h + 快拆电池（官网，检索 2026-12-22）→ 换电是评测日必然事件；换电后零位/相机/夹爪微漂移会让“手感”悄悄变化（TabTabTab 的 FOV/夹爪教训同源）。

### 8.2 威胁模型与对策

| 威胁 | 典型来源 | 对策 |
|---|---|---|
| 内存泄漏 | SPT 时序窗口累积、缓存字典无淘汰、日志无轮转、msgpack/websocket 缓冲 | 每 episode 边界断言：RSS 增量、缓存条目数、待处理队列深度均在界内；超界告警并强制 GC/清理 |
| 状态污染 | `reset()` 清理不全（SPT 历史、技能进度、EPC 配额、缓存版本、故障标志、RFR 计数器）、episode id 混淆 | reset() 全量自检清单 + **episode 唯一 id 校验**（每步核对 obs 期号）；单测覆盖“连续两集状态零残留” |
| 计划代差 | 双臂/多模块缓存不同步 | 见 LSS 同步切片；`plan_generation_gap==0` 断言 |
| GPU 漂移 | 显存碎片、热降频、批处理队列积压 | 启动预分配（torch.cuda.memory 预留）、worker 温度/利用采样、批处理窗口恒定 |
| 吞吐漂移 | 句柄泄漏、连接半开、日志 IO 阻塞 | 滑动窗口 p50/p95 监控 + 漂移告警（p95 相对会话开始 >10% 即告警）；日志异步轮转 |
| 服务崩溃 | 任何未捕获异常 | episode 边界**滚动重启 worker**（每 K 集或内存阈值触发，代价 <2s，发生在 `reset()` 语义内）；崩溃后端口自动拉起 |
| 本体漂移 | 换电/碰撞/夹爪老化 | 见 BRS |

### 8.3 验收标准（提交门槛）

- **Soak test ≥8h**：N 端口全并发 + 32 任务观测回放（example_env stub 扩展），通过标准：零 OOM、零未处理异常、p95 漂移 <10%、每集断言零违约、动作有效性 100%。
- 状态卫生单测：同一端口连续 1000 集，第 1 集与第 1000 集对相同观测序列输出动作分布一致（固定种子、无历史依赖模块关断时逐位一致）。
- 恢复演练：kill -9 worker → 端口 <5s 恢复、当前集判负但后续集无残留。

### 8.4 BRS：Bot-Readiness SOP（本体侧续航）

- 换电 SOP：快拆电池（官网）→ 上电 → **60s 自动自检**：①零位/关节回归（与基准帧比对）；②夹爪命令-观测一致性（各 3 次开合）；③4 相机 FOV/曝光/视角 vs 基准帧（PCG 的 canonical check 复用）；④一次 dry-run 指令序列（安全空载）。
- 自检不过 → 该端口标记待修，不投入评测；自检通过 → 端口 ready。全程留档，若评测中遇硬件故障（TabTabTab 夹爪先例），有自检记录支撑申诉/重跑。
- 电池后勤：每台 ≥2 块电池 + 充电位（54V/5A 约 1.8h/块，估算）→ 8 台 × 4h 会话约需 8–12 块循环（估算）。

### 8.5 风险

- 滚动重启若时序不严会撞上正在进行的 get_action → 只在 episode 边界（reset() 后、首次 get_action 前）执行，加互斥。
- Soak 场景与真实评测分布不一致 → 回放覆盖全部 32 任务 + 人为注入慢客户端/断连重连。
- **Kill**：soak 无法达标且修复成本高 → 回退官方方案①（每端口独立进程，N 份显存换稳定性），牺牲成本目标保可信度。

## 9. BIC：Bimanual Coordination（P1，新）

### 9.1 动机

- 官方三大支柱之一（“grasping, placement and bimanual coordination”，challenges 页，检索 2026-12-22）。
- T16/T18/T19 rubric 实证 stabilize–manipulate 配对与双边回滚干扰（§1.3）；arXiv:2612.27965 表明双臂**时间对齐**本身是公认难点（2026-12）。
- 推断 1（§2.2）：现役头部架构（缓存切片 + 独立 orchestrator）在双臂任务上有“计划代际撕裂”风险。
- G1 本体：单臂 5 DOF 无腕部（标准版）→ 双臂协调依赖腰部/pivot 补偿；负载 2–3kg 意味着毛巾/书包不是力气问题而是**稳定与协调**问题。

### 9.2 双臂模式谱与角色标注

- 三种协调模式（SKT 标注管线产出）：
  - `symmetric`：对称同时动（抖平毛巾、双手对折）；
  - `leader-follower`：一臂操作（lead）、一臂稳定（support）（拉书包放文具盒、扶杯倒药、按布料拉拉链）；
  - `sequenced`：序贯交替（左手按住→右手拉→换手）。
- 技能 schema 扩展：

```python
skill = {
  \"name\": \"place_into\",
  \"args\": {\"held\": \"pencil_case\", \"target\": \"backpack\"},
  \"bimanual\": {
     \"mode\": \"leader-follower\",
     \"lead\": \"R\", \"support\": \"L\",
     \"support_anchor\": {\"obj\": \"backpack\", \"pose\": \"pulled_close\"},
     \"sync\": \"phase\"        # 双臂 chunk 相位对齐
  },
  \"horizon\": 16, ...
}
```

- 数据侧：对 32k 演示自动统计**双臂并动率**（左右 EE 速度同时超阈的时间占比）与模式分布，VLM 抽检 10%；产出“UniBot 双臂模式谱”作为开放标注（并入 SkillGraph 资产）。

### 9.3 执行机制

- **support 臂长周期保持**：support 臂不进 LSS 的常规慢调用流水线——以低频（每 2–4s 或 SPT 的 $p_{\text{hold}}$ 谓词触发）重规划，期间输出高刚度保持/微修正 chunk；lead 臂正常走 LSS。收益：双臂任务的慢调用预算近似减半，且 support 更稳（不是每 0.53s 都可能被新计划扰动）。
- **双臂同步切片**：继承 LSS v3 硬约束（同源计划、版本号、成对失效、`plan_generation_gap==0`）。
- **相位对齐**：两臂 chunk 起点对齐；lead 臂提前到达边界时，support 侧按 anchor 微调而非独立重规划。
- **pivot 补偿**：双臂工作空间不足时优先腰部/pivot（`action.pivot[7]`）而非伸展手臂（负载/奇异规避）。
- **冲突避免**：双臂 EE 轨迹采样 + 简单工作空间干涉检查（轻量几何，不需全场景碰撞模型）。
- **终止谓词**：SPT 双臂差分特征（§5）；`sequenced` 模式下的交接点（哪只手接）由技能参数声明 + SPT 验证。

### 9.4 训练

- 双臂任务清单（按 rubric/任务描述初判）：T16 叠毛巾、T19 拉上拉链、T18 收拾书包、ToolboxStorage、SyringeWaterTransfer、StoreEarphones、PackDoll 等（待对 32 个 info.json 逐项核验）；SBD 采样对 bimanual 模式设下限。
- 消融：显式角色 token（lead/support 标注）vs 端到端无标注；support 臂低频保持 vs 双臂同频；同步切片 vs 独立切片（预期独立切片显著更差——直接验证推断 1）。
- 目标（假设）：双臂任务分项成功率 +5–15 个百分点；`plan_generation_gap` 恒 0。

### 9.5 风险

- 模式标注噪声 → 自动统计 + VLM 抽检 + 允许“未标注回退端到端”。
- 过度结构化限制策略 → 保留端到端 fallback：角色标注作为条件信息而非硬分区，策略头仍输出双臂联合动作。
- **Kill**：显式角色化在配对评测中不优于端到端双臂（100 episodes）→ BIC 降级为“同步切片 + support 保持”两个纯执行层机制。

## 10. 其余模块（继承 v2，摘要）

- **JSP（I4，P1）**：共享骨干 + selector/SPT/action 三头联合训练；教师（Qwen3.5-9B 级）蒸馏到 1–3B；DAgger 闭环；分阶段防不稳。
- **RFR（I5，P1）**：命令-观测夹爪一致性、跟踪误差、反向率（TabTabTab：policy 61–69% vs 人类 <1%）、SPT 停滞/回滚、人手检测 → re_grasp/re_align/re_insert/re_fold/yield；真机失败飞轮，仿真只做压力测试。
- **SBD（I6，P1）**：技能级采样 $p(s)\propto N_s^\alpha$（$\alpha\in[0.3,0.5]$）+ rubric 权重 + 课程；v3 加 bimanual 模式下限。
- **PCG（I7，P2）**：FOV/裁剪/色彩/背景规范化（TabTabTab FOV 教训）+ 技能参数 grounding + 缺失对象检测；v3 的 BRS 相机自检复用其 canonical check。
- **ASA（I9，P2）**：动作反向/抖动惩罚 + 时序集成 + RTC/REMAC 拼接；按技能调平滑强度。
- **EVA（I8，P2）**：冻结基准 + 配对种子 + 3 seeds 95% CI + 失败分类 + 功效分析（17% 翻转 / 100 episodes ≈ 12pp 分辨率）；v3 新增 ATR、配速偏差、`plan_generation_gap`、soak 指标的报表口径。

## 11. 训练与服务流程（v3）

| 阶段 | 内容 | 新增 |
|---|---|---|
| S0 | 基线复现（UnifoLM-WLA-1.0 / Pi0.5 / FLUX 3 Action / OpenWAM）+ 修工程坑 + p95 画像 | + SUS 断言框架与 soak 骨架 |
| S1 | SkillGraph + SPT 离线训练 + 共形校准 | + 双臂模式谱标注 + 配速曲线 $V_i$ 统计 |
| S2 | 技能条件策略 SFT（SBD） | + bimanual 角色条件 |
| S3 | JSP 联合训练/蒸馏 | — |
| S4 | 闭环 DAgger + RFR 真机恢复 | — |
| S5 | LSS 全量（缓存/级联/deadline）+ EPC + SUS + BIC 上线 | + 双臂同步切片、BRS 自检、soak 验收 |
| S6 | 全 32 任务评测 + 消融 + 报告 | + ATR/漂移/代差报表 |

算力预算同 v2（参考 TabTabTab：32 任务 FLUX 128k steps / 8 卡 / 21 天；LoRA 可先验证）；2–3 人分工不变。

## 12. 实验设计（v3 增量）

### 12.1 新指标

| 指标 | 定义 | 目标（假设） |
|---|---|---|
| ATR | 有效操作时间占比 | ≥0.85 |
| 配速偏差 | $\rho_t - V_i(t)$ 的终值分布 | 终值 > -10 分 |
| p95 漂移 | 会话内滑动 p95 相对初值 | <10%（8h soak） |
| plan_generation_gap | 双臂计划版本差 | 恒 0 |
| 双臂分项 | T16/T18/T19/Toolbox 等成功率 | 相对基线 +5–15pp |
| 支撑保持失败率 | $p_{\text{hold}}$ 漏检导致的 support 漂移 | <5% |

### 12.2 新消融

- EPC on/off（及 PACE-UP 降级路径单开/单关）；
- BIC 显式角色 vs 端到端；同步切片 vs 独立切片；support 低频 vs 同频；
- SUS 断言/滚动重启的注入测试（人为制造泄漏/慢客户端，验证告警与恢复）。

### 12.3 基线与功效

基线同 v2（UnifoLM-WLA-1.0 / Pi0.5 / GR00T N1.7 / FLUX 3 Action / TabTabTab-style 复现 / BC 整任务）；配对 100 episodes 起步、3 seeds、Wilcoxon p<0.05；双臂小节允许先在 4 个双臂任务上 200 episodes 高功效对比（官方 10 次/任务噪声大，不能单次解读）。

## 13. 创新点清单（完整字段，v3 共 12 项）

### I1. SKT（P0，冻结）——见 §4。动机/差异/可行性/资源/步骤/风险同 v2；v3 吸收双臂模式谱标注。
### I2. SPT（P0，冻结）——见 §5。同 v2；v3 加双臂差分特征、$p_{\text{hold}}$ 谓词、喂 EPC。
### I3. LSS（P0，冻结）——见 §6。同 v2；v3 加双臂同步切片硬约束与代差监控。
### I10. EPC（P1，新）
- **动机**：排名=32×10 平均；TabTabTab“停留 >1 分钟”是续航浪费；v2 的 VAMC 只有两个标量预算，无任务级配速。
- **差异**：把 180s 建成“配速曲线 + 在线重配速 + ATR”的马拉松模型，而非标量倒计时；降级/SECURE 有 SkillGraph 依赖检查兜底。
- **可行性**：高——纯软件，全部输入来自 SPT/SkillGraph；无需新数据/新模型。
- **资源**：演示耗时统计（已有数据）；在线计算 <1ms/周期。
- **步骤**：离线 $\bar t_k/\gamma_k/c_k$ → SPT 接 $\rho_t$ → 阈值 $\theta_{\text{slow}}/\theta_{\text{skip}}$ 共形校准 → PACE-UP/DOWN/SECURE 接元控制器 → 消融。
- **风险**：配速过拟合、降级破坏依赖、与 RFR 争时间预算 → 在线校准、依赖检查、RECOVER 重试上限与剩余配额挂钩。
### I11. SUS（P1，新）
- **动机**：预约时段制 + N 随机 + §6 可信度公示 + 2h 电池；推断 2 的长会话漂移无人设防。
- **差异**：现有公开方案（含 TabTabTab 复盘）未把“4h 服务马拉松的状态卫生”当一等工程；本项给出威胁模型、断言、soak 验收、滚动重启与 BRS 的完整闭环。
- **可行性**：高——纯工程；soak 骨架基于官方 example_env 扩展。
- **资源**：无新数据；一台带 GPU 的 soaker 机器 + 评测日电池后勤（8–12 块，估算）。
- **步骤**：断言/审计 → soak ≥8h → 注入测试 → 滚动重启 → BRS 自检脚本 → 提交门槛。
- **风险**：soak 分布偏差、重启撞调用 → 全任务回放 + 互斥窗口；不行就回退每端口独立进程（kill criterion）。
### I12. BIC（P1，新）
- **动机**：官方三大支柱 + T16/T18/T19 实证 + 时间对齐文献（arXiv:2612.27965）+ 推断 1 代际撕裂。
- **差异**：把双臂从“技能 token”提升为“角色 + 模式 + 同步切片 + 低频支撑保持”的执行层机制；support 臂慢调用预算减半。
- **可行性**：中高——标注管线复用 SKT；同步切片是 LSS 内改造；G1 双臂接口天然同步（单次 get_action 返回双臂）。
- **资源**：32k 演示统计 + VLM 抽检；无新采集。
- **步骤**：并动率统计 → 模式谱标注 → schema 扩展 → support 低频保持 + 同步切片实现 → 消融（角色/端到端、同步/独立）。
- **风险**：标注噪声、过度结构化 → 端到端 fallback；kill criterion 见 §9.5。
### I4 JSP / I5 RFR / I6 SBD（P1）/ I7 PCG / I8 EVA / I9 ASA（P2）——同 v2，增量见 §5/§6/§10。

**冻结线**：12 项封顶（P0=3，P1=6，P2=3）。下一轮只允许换血/深化，不允许净增。

## 14. 资源、成本与计划（v3 增量）

- 资源：同 v2（32k 官方演示 Apache-2.0 + SkillGraph/模式谱标注 + 少量真机失败日志；训练 8×A100/H100 量级参考；服务 ≤1 GPU/机器人目标）。EPC/SUS/BIC 均不新增数据/算力需求。
- 计划（MVP 6 周 / 完整 11 周）：W1–W6 同 v2 MVP（SKT+SPT+LSS 固定 $T_a$/缓存），**v3 追加**：W2 并入双臂模式谱标注与配速统计；W5 EPC 阈值校准 + SUS soak 首跑；W6–W7 BIC 上线 + 双臂分项消融；W8–W9 注入测试 + BRS 演练 + 11 周完整评测与报告。
- 单位经济：同 v2（8 台 × ≤1 GPU ≈ ≤32 GPU·h vs TabTabTab 式 ≈96 GPU·h；success per GPU·h ≥2× 目标）；新增非货币成本指标：**人力值守时长/评测时段**（BRS/自检自动化降低人为失误）。

## 15. 风险、诚实边界与 kill criteria（v3 增量）

- 规则边界同 v2：官方手册（Feishu）截至检索日不可访问；“允许公开预训练权重 + 服务内多模块”为乐观假设（TabTabTab 实际通过评测），规则可访问后立即核验。
- 排行榜未上线；TabTabTab 数据为自报；本轮其博客无法重抓正文（SPA），相关引用沿用上一轮检索记录，已在 §16 标注。
- 推断 1/2 为我们自己的架构分析，非 TabTabTab 报告——用于指导设计，不作为“头部已失败”的证据。
- **新增 kill criteria**：
  7. EPC 使成功率下降 >2pp → 关闭 PACE-UP 降级，仅保留 ATR 监控与 SECURE。
  8. soak 8h 不能达标 → 回退每端口独立进程部署（牺牲成本保可信度）。
  9. BIC 显式角色化不优于端到端双臂 → 降级为同步切片 + support 保持两个执行层机制。

## 16. 来源（检索日期 2026-12-22，本轮复验与新增）

1. 官方挑战页（**“32 项…涵盖抓取、放置与双手协调”**、参赛七步、预约时段制）：https://unibot.unitree.com/challenges.html
2. 排行榜（仍 Coming Soon；宣称“结果实时反映到排行榜”）：https://unibot.unitree.com/leaderboard.html
3. 提交模板（`action.pivot[7]`、token 每步校验、N 随机/端口精确匹配、双部署方案、§6 可信度条款）：https://github.com/unitreerobotics/unibot_submission
4. 双臂任务 rubric：https://unibot.unitree.com/tasks_v2/fold_towel/info.json ；https://unibot.unitree.com/tasks_v2/zip_up/info.json ；https://unibot.unitree.com/tasks_v2/pack_bag/info.json
5. G1 官方参数（续航约 2h、9000mAh 快拆、54V/5A、单臂 5 DOF、负载 2–3kg、臂展 0.45m、腰部 1 DOF）：https://www.unitree.com/cn/g1
6. TabTabTab 复盘（2026-12-18；本轮重抓为 SPA 空壳，正文沿用 2026-12-22 早前检索记录）：https://tabtabtab.ai/blog/unibot-challenge
7. 双臂时间对齐/护栏执行：Time-Aligned Sim-Real Co-Training and Guarded Execution for Dual-Arm Manipulation，arXiv:2612.27965（经 export.arxiv.org 查询）
8. 数据集 collection：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset （32 repo / ~33,276 episodes / LeRobot v3 / Apache-2.0）
9. 同源基线：https://github.com/unitreerobotics/unifolm-wla ；https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base
10. 低延迟/动作块（v2 已核）：RTC arXiv:2506.07339；REMAC/AAC/RACE/PTS/ChunkAct 见 v2 来源
11. 参赛手册（Feishu，当前不可访问，待核验）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh （中）；https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh （英）

## 17. 一句话下注

**押注：把「续航」当一等约束——EPC 用任务级配速把 180s 的有效操作时间占比（ATR）提到 ≥85%，SUS 用状态卫生 + 8h soak 保证 4 小时评测马拉松零污染、p95 不漂移，BIC 用 lead/support 角色化 + 双臂同步切片吃下官方三大支柱里的“双手协调”；三者全部复用 v2 的 SPT/LSS 基础设施，几乎纯软件、无需新真机数据即可先验证 EPC 与 SUS。**
<!-- ARTIFACT:END -->
