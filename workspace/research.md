# 灵感循环 · 跨轮保留文件（想法区、产物区整体覆盖写入）

> 本文件由 xuen 维护：『想法区」「产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 第1轮（灵感词：技术融合 / ROS / 边缘计算）

> 检索日期：2026-12-23。新循环首轮，对象为「宇树 UniBot 世界挑战赛」（unibot.unitree.com）。
> 本轮提出 **UNIBOT-REFLEX-EDGE-ROS**（简称 U-RER）：以「跨任务通用闭环反射层 + 大小脑融合 + DDS/ROS 边缘基础设施」为主轴的参赛总体架构与创新点清单 C1–C6（详见产物区）。
> 诚实声明：官网挑战详情页被 WAF 拦截（HTTP 567）、官方榜单截至检索日显示「即将发布」，故「5 类泛化场景」「榜首成功率 < 30%」两项按用户提供口径作为**工作假设**，未能独立核实；其余关键事实均已核实（来源与日期见产物区 0.1）。

## 检索如何改写了我对本题的理解

- **检索前的想象**：通才 VLA 端到端微调 + 海量遥操作数据是唯一正道；比拼的是模型规模与数据管线。
- **检索后的修正**：目前唯一公开的选手全流程数据（found34 / Muscle Memory，2026-12-22 发布于 HF/GitHub）讲了一个相反的故事——一个 **800,513 参数、CPU-only、单任务毫秒级**的循环 Transformer 行为克隆栈，在补上「接触验证 + 视觉闭环」两层之后，T06 ColorArrangement **实机单任务槽拿到 100/100（2 次最好）、60/100（4 次典型）**（自报视觉门控计分，非官方分）；而其 32 任务回放审计暴露的失败几乎全是**机械层 bug**：
  - 10 个任务 supervisor 从未收到闭合指令（完全失效）；
  - 3 个任务有闭合但 0 次验证成功夹持；
  - 6 个任务夹持宽度标定与测量尺度错配；
  - 9 个任务相位标签用百分位切分导致抓取/释放边界错分（最高 99.9%）；
  - 根因级别：`close_cmd_max=0.5` 而策略夹爪指令实际范围 1.15–4.75——一行校准错误使整个接触验证层"永不触发"，但启发式计分仍报 100/100。
- **这把竞争瓶颈从「算力与数据规模」重新定位到「闭环验证与系统集成质量」**——恰好落在本轮三个灵感词的交汇处：融合发生在控制层与事件上，ROS 解决的是集成与可观测性，边缘计算解决的是多 port 并发下的延迟与算力映射。

## 直觉解释（先给画面，再给定义）

- **技术融合**：不是把三个大模型缝在一起，而是把**三种时间尺度的控制律**缝在一起——大脑（≈1Hz：语言 → 任务/子目标/异常决策，重模型，事件触发）、小脑（≈10–20Hz：跨任务共享的 phase-conditioned chunk 策略，中模型）、反射（≈100Hz：接触签名、颜色/位姿伺服、到达确认，CPU 微模型）。融合发生在**事件**上：反射层说"接触已建立/已失败"，小脑据此截断或续播动作 chunk；大脑只在反射层报告"不可恢复分歧"时被唤醒。found34 证明了这个画面的下限能打到单任务满分，但它只有 T06 装了眼睛、其余 31 个任务仍在盲飞。
- **ROS**：G1 官方 SDK（unitree_sdk2）运行在 CycloneDDS 上，而 ROS 2 的默认 rmw 同属 DDS 家族——两个世界之间隔着一条天然桥。ROS 2 在本赛题里的价值**不在运行时本身**（官方接口仍是裸 websocket+msgpack，必须原样保留），而在于它把"评测-部署-调试"基础设施标准化：4 路相机、proprio、动作 chunk、验证事件、N-port 会话全部成为可观测、可录制（rosbag2）、可回放的一等公民。found34 实机调试中暴露的 4 个 bug 有 3 个属于这一集成层——他们自己列出的"下一步最高杠杆"第 4 条（本地闭环回放评测器）就是一个微型 ROSbag。
- **边缘计算**：官方部署形态是 N 个 port（8765 起）同时在线、并发调用、状态严格隔离；§6 明说会记录**每步响应延迟及其波动**与**返回动作的统计规律**并可能随成绩公布。这决定了两件事：(a) 模型必须按层拆到异构算力（反射 100% CPU——found34 已证明 0.8M 参数可做到个位数毫秒；小脑量化后单 GPU 多会话；大脑事件触发批处理）；(b) **长 chunk + 事件截断**是延迟暴露面的最小化策略——无异常时连续执行长 chunk（减少网络往返次数），验证器报警立即截断重推理。

## 本轮动机（每条有据）

1. **榜首（依用户口径 <30%）与 found34 T06=100/100 之间的差距，指向的是"跨任务可复制的闭环验证层"缺失**：found34 只有 T06 有视觉闭环，其余 31 任务靠盲定时器推进相位；审计中 13 个任务仍是"盲"相位 1/2。这个层的通用化是当前可见的最高杠杆。
2. **数据分段质量是第一数据瓶颈**：9 个任务相位标签错分（最高 99.9%）不是标注员手滑，是"百分位切分"这种自动管线的系统性缺陷；用夹爪 cmd/meas 信号做接触事件分割可以机械化修复，且是可复用的资产。
3. **接口工程杠杆被普遍低估**：joint/ee 双空间互斥、chunk 执行语义、token 双重校验、N-port 并发与隔离、延迟与动作统计被记录——这些规则共同构成一个"隐藏计分维度"（官方 §6 称 interaction quality / result credibility）。
4. **步骤分奖励"少而准的动作步"**：长 chunk + 早期成功判定直接对应得分函数；反之，验证器设计不当会增加步数损失（见本轮最大风险）。

## 本轮核心判断

1. **反射层通用化（C1）**：把 found34 的"T06 专属 HSV servo + 手工校准"升级为"跨任务自动校准 + 事件驱动"的通用反射层——接触阈值自举（2-means 分裂观测指令分布）、视觉锚点自动注册（语言指令 → 目标/槽位检测）、per-task 阈值自举入库。found34 的审计文档就是我们的免费 bug 清单。
2. **相位标签重建 + 共享小脑（C2）**：用接触事件重建 32 任务统一相位标签，训练**共享的 phase-conditioned 跨任务策略**，而不是 32×3 个孤立 engram——共享结构是小脑泛化到"未见物品"场景的唯一途径。
3. **三层融合架构（C3）**：大脑-小脑-反射由事件总线连接；大脑低频/事件触发，输出的是"子目标修正/参数权重"而非每步动作。
4. **异构推理编排（C4）**：反射 100% CPU、小脑 INT8 多会话、大脑按需批处理 + KV-cache 复用；自适应 chunk 长度（扰动场景缩短，稳态拉长）。
5. **ROS 2/DDS 基础设施（C5）**：N-port 部署模板 + rosbag2 记录回放评测器 + 延迟监控——直接对齐官方 §6 的可信度指标；对官方接口仍用裸 websocket 适配层（ROS 层只做内部）。
6. **计分诚实与本地评测器（C6）**：视觉门控的本地判分纪律（found34 的 heuristic 误报 100/100 是前车之鉴——但注意其官方评分独立，此条对我们是"别自欺+少浪费实机槽位"的工程纪律）：先离线回放校准，再花实机槽位。

## 形式化框架（U-RER，新循环编号 1–12）

F1. **三层时间尺度**：策略 $\pi = \pi_{brain}(\text{事件}) \circ \pi_{cere}(\text{10–20Hz}) \circ \pi_{reflex}(\text{100Hz})$；$\pi_{brain}$ 仅在事件集 $E$ 上调用。

F2. **接触事件签名**：$e^{contact}_t = \sigma(w_1 \mathbb{1}[c^{cmd}_t > \hat\tau_{close}] + w_2 \mathbb{1}[|g^{meas}_t - g^{cmd}_t| < \hat\tau_{gap}] + w_3 \dot g^{meas}_t)$，阈值 $\hat\tau$ 由 per-task 指令分布 2-means 自举（found34 方法论的形式化）。

F3. **事件总线语义**：topic 集合 $\mathcal{T} = \{\text{obs/img}, \text{proprio}, \text{chunk}, \text{reflex\_event}, \text{brain\_query}, \text{latency}\}$；QoS：图像 best-effort、动作 reliable、事件 reliable-bounded。

F4. **chunk 截断算子**：执行中若 $\exists\, e \in E^{alarm}$（接触丢失/视觉锚点偏离/进度停滞），立即以剩余 chunk 换新推理：$a_{t:t+k} \leftarrow \pi(\text{obs}_t),\ k = \min(k_{chunk}, t_{alarm} - t)$。

F5. **进度监测器**：轻量网络 $p^{prog}_\phi(\text{obs}_{t-H:t}, \ell) \in [0,1]$ 预测任务完成度；$\Delta p^{prog} < \epsilon$ 持续 $T$ 步 → 触发 `stall` 事件（对齐 found34 的"盲飞"问题）。

F6. **异构映射**：$\pi_{reflex} \mapsto \text{CPU}$（$\le 5$ms/chunk）、$\pi_{cere} \mapsto \text{GPU}^{INT8}$ 多会话（动态 batching by port）、$\pi_{brain} \mapsto \text{GPU}^{bf16}$ 事件触发（KV-cache 复用）。

F7. **自适应 chunk**：$k^*_t = k_{max} \cdot \mathbb{1}[\text{稳态}] + k_{min} \cdot \mathbb{1}[\text{扰动}]$；扰动检测来自反射层事件频率 $f^{alarm}_{t-T:t}$。

F8. **延迟预算**：每步推理延迟 $L_t$ 须满足 $L_t < \mu_L + 3\sigma_L$ 且 $E[L_t] < k \cdot T_{ctrl}$；超标触发预热/降级（对齐官方 §6 记录口径）。

F9. **本地回放等价性**：回放评测器 $\mathcal{V}_{replay}$ 与官方 $\mathcal{V}_{official}$ 在动作校验上的差异集 $\Delta(\mathcal{V}) \to \emptyset$（用官方 run_client.py 做金标准回归测试）。

F10. **相位标签重建**：$\{(phase_t)\} = \text{segment}(g^{cmd}_{1:T}, g^{meas}_{1:T})$；以接触事件（而非百分位）为边界，重建 32 任务统一标签后训练 $p(phase \mid obs)$ 与 $\pi_{cere}(a \mid obs, phase)$。

F11. **总评分模型**：$\text{Score} \approx \sum_{i=1}^{32} s_i \cdot P_i(\text{success}) + \beta \cdot \text{steps}^{-1}$；C1/C2 提升 $P_i$，C4/C6 提升 $\text{steps}^{-1}$ 与可信度项。

F12. **风险分解**：$\text{Risk} = \underbrace{P(\text{反射误报}) \cdot \Delta_{steps}}_{C1} + \underbrace{P(\text{量化掉点})}_{C4} + \underbrace{P(\text{跨层状态不一致})}_{C3/C5}$。

## 下轮遗留

- 世界模型 rollout 验证（C4 的观察项；若下轮灵感词涉及"世界模型/视频预测"则深化）；
- 大脑层具体选型：UnifoLM-VLA-Base / 开源 VLA 微调 vs 纯 VLM+工具调用，量化掉点需实测；
- 人为干扰场景（第 5 类泛化，未核实口径）下自适应 chunk 的鲁棒性边界；
- 官方 gated 数据集 `unitreerobotics/unibot-v1-challenge` 的获取流程与许可边界；
- 官方榜单发布后的头部方案拆解（当前仅有 found34 一家公开全流程，样本偏小）。

## 本轮最大风险（一句话）

**反射层的"误报打断"风险**——通用化的接触/视觉验证器若阈值过紧，会在正常执行中频繁截断 chunk，直接拉高步数损失并放大延迟抖动（而这两者正是官方 §6 记录并可能公布的可信度指标）；found34 的教训是校准错位使 supervisor"从不触发"（假阴性），而通用化的对称错误是"到处触发"（假阳性），两者之间的窗口必须靠 32 任务的离线回放自动校准（F9/F2 的自举阈值）来守住，否则 C1 的收益会被 C6 的可信度惩罚反噬。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot 参赛创新点清单 · 新循环 R1 / U-RER v2（灵感词：UniBot-V1 / 机器人操作系统 / 数据规模）

> 赛事对象：宇树 UniBot 世界挑战赛（UniBot-V1）——Unitree G1 + Dex1 夹爪，32 项真机桌面任务，通才单模型赛道，按平均成功率 + 平均步骤分综合排序。
> 迭代基线：上一循环 U-RER C1–C6（技术融合 / ROS / 边缘计算）；本轮按「深化与修剪」升级为 **U-RER v2**，不推倒重来。
> 检索日期均为 **2026-12-23**。榜单/Runs 为搜索引擎缓存快照（官网动态接口反爬）；规则文档飞书不可直抓，相关项明确标注核实状态。

## 0.1 赛事情报核实

### 0.1.1 赛事规则、榜单与运行记录

| # | 事实 | 来源 | 核实状态 |
|---|---|---|---|
| 1 | 官方挑战页：**32 项任务、32,000 演示样本、169 小时**；账号需邮件至 `challenge_support@unitree.com` 申请 | https://unibot.unitree.com/challenges.html | ✅ 已核实 |
| 2 | 赛事基于 G1，使用 **DAPTO 2** 任务集，覆盖抓取、放置、双手协调；评分含五类泛化场景：位置变化、干扰物存在、桌面背景差异、未见物品、人为干扰；双指标为**平均成功率 + 平均步骤分** | 2026-07-10 凤凰网/财经中国转载：https://www.cjcn.com.cn/news/show-471398.html ；搜狐转载：https://www.sohu.com/a/1048649291_122066678 ；智造在线 2026-07-11：https://zhizaozx.cn/articles/2qv-unitree-unibot-physical-ai-world-challenge.html | ✅ 多来源交叉核实 |
| 3 | 官方任务资产 `tasks_v2/<slug>/info.json?v=2026-07` 全部可读：**T01–T32，共 76 个 score_steps**，每任务 2–5 步，单步 20/25/30/40/50 分；难度分布 **容易 12 / 中等 12 / 困难 8** | https://unibot.unitree.com/tasks_v2/clear_plates/info.json?v=2026-07 等 32 个 JSON（已保存 `/tmp/opencode/tasks/`） | ✅ 已核实 |
| 4 | 任务 JSON 的 `generalization` 字段：`unseen_object_3` 23/32，`human_1_note` 与 `human_4_note` 各 30/32，T31 `pencil_case`、T32 `syring_water` 无 notes；JSON 未包含位置/背景/干扰物字段 | 同上 32 个 `info.json` | ✅ 已核实（覆盖缺口） |
| 5 | 榜单 Top 8（搜索缓存）：MolmoAct/DexHacker 29.7%/39.0；WALLOSS/Generalist Robotics 28.5%/38.9；DreamZero/World Model Lab 27.9%/37.9；spirit/VLAGO 25.9%/34.4；DM/Embodied AI Institute 23.5%/31.7；PI/RoboReasoner 22.8%/30.6；GigaBrain/xembody 22.6%/29.5；gr00t/Humanoid Dynamics 20.5%/28.1 | https://unibot.unitree.com/leaderboard.html （搜索缓存快照） | ⚠️ 部分核实（直接页显示 Coming Soon） |
| 6 | Runs 缓存 8 条：WALLOSS/Spell robot 34.0/46.4；MolmoAct/Toolbox Storage 30.7/40.3；PI RoboReasoner/Spell robot 18.9/25.4；gr00t/Plug Charger 16.5/22.6；DM/Store Earphones 25.6/34.5；spirit/Toolbox Storage 23.6/31.4；GigaBrain/Unlock 14.4/18.8；spirit/Store Racket 20.4/27.2 | https://unibot.unitree.com/runs.html （搜索缓存快照） | ⚠️ 部分核实 |
| 7 | 直接抓取榜单页显示「即将发布 Coming Soon」；`leaderboard_data.json`、`details.html`、`auth.js`、站点 JS 被反爬替换为通用 HTML challenge；上轮曾遇 WAF HTTP 567 | 站点抓取记录（`/tmp/opencode/lb.html`、`shared.js` 等为挑战 HTML） | ✅ 已核实（访问受限） |
| 8 | 官方参赛手册/规则为飞书文档，直抓只返回 `px.ads.linkedin.com/collect` 跟踪像素，无法读取正文 | https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh （中）；https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh （英） | ⚠️ 未能读取 |
| 9 | 前轮已核实提交接口：`metadata` / `get_action(obs)` / `reset()`；websocket + msgpack；N 端口 8765 起；token 双校验；记录每步响应延迟及波动、返回动作统计规律 | https://github.com/unitreerobotics/unibot_submission （README） | ✅ 已核实 |
| 10 | found34 公开审计：0.8M 参数 CPU 方案 T06 自报 100/100 ×2；32 任务中 10 个 supervisor 从未收到闭合指令、3 个 0 次验证夹持、6 个宽度标定错配、9 个相位标签错分（最高 99.9%）；根因 `close_cmd_max=0.5` vs 实际指令 1.15–4.75 | https://huggingface.co/palontologist/found34-muscle-memory ；https://github.com/palontologist/unibot-muscle-memory | ✅ 已核实（前轮） |

**榜单缓存快照（2026-12-23 检索，部分核实）**

| 排名 | 模型 / 队伍 | 平均成功率* | 第二指标* |
|---:|---|---:|---:|
| 1 | MolmoAct / DexHacker | 29.7% | 39.0 |
| 2 | WALLOSS / Generalist Robotics | 28.5% | 38.9 |
| 3 | DreamZero / World Model Lab | 27.9% | 37.9 |
| 4 | spirit / VLAGO | 25.9% | 34.4 |
| 5 | DM / Embodied AI Institute | 23.5% | 31.7 |
| 6 | PI / RoboReasoner | 22.8% | 30.6 |
| 7 | GigaBrain / xembody | 22.6% | 29.5 |
| 8 | gr00t / Humanoid Dynamics | 20.5% | 28.1 |

\* 第二列按官方「平均成功率 + 平均步骤分」口径理解；因反爬无法直接核对列名，待官方榜单开放后复核。

### 0.1.2 数据资产、统一动作空间与 OS/模型生态

| # | 事实 | 来源 | 核实状态 |
|---|---|---|---|
| 11 | **修正上一循环**：官方数据不是单个 gated 仓库；HF collection `unitreerobotics/unibot-v1-challenge-dataset` 为 **32 个公开数据集**（gating=false），对应 `G1_Dex1_*` 32 个 repo | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset | ✅ 已核实 |
| 12 | 32 集合计：**33,276 episodes、18,282,246 frames、169.28 小时（30fps）**，平均 episode 18.31s；每任务 969–1,533 episodes（最少 T20 PaperCupStacking 969，最多 T06 ColorArrangement 1533）；LeRobot v3.0、Apache-2.0；搜索/聚合页称约 **811GB** | HF collection 元数据与 `meta/info.json` 汇总；https://kineticblocks.com/open-data/unitree-unibot-v1-challenge | ✅ 已核实（2026-12-23 计算/交叉） |
| 13 | **口径差**：挑战页称 32,000 演示样本，公开集合合计 33,276 episodes；需在后续核对差集与评测用版本 | 挑战页 vs HF collection | ⚠️ 待核对 |
| 14 | 单数据集规格（`G1_Dex1_ColorArrangement` README）：LeRobot v3.0；4 路 AV1 480×640×3 视频 30fps：`head_stereo_left/head_stereo_right/wrist_left/wrist_right`；观测含 `left_arm/right_arm` 7D、`left_gripper/right_gripper` 1D、`lower_body` 15D、`left_leg/right_leg` 6D、`*_ee_pose_gripper_base/torso` 6D、torso/d435/waist 等；动作含 arm/gripper/lower_body/ee_pose/waist/base_command/pivot/gripper_controls；**Dex1 夹爪范围 5.5→0.0 = open→close** | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_ColorArrangement （README）；https://datasets-server.huggingface.co/rows?... | ✅ 已核实 |
| 15 | 任务 slug、官方英文名、HF repo 名不一致：如 `clear_plates`→ArrangePlates→`G1_Dex1_ArrangePlates`；`organize_test_cube`→ArrangeTestTubes；`open_pill_bottle`→PourOutMedicine；`stack_cups`→StoreCups；`store_racket`→StorePaddle；`pack_iphone`→PackPhone；`pencil_case`→OrganizePencilCase；`syring_water`→SyringeWaterTransfer | 32 个 `info.json` 与 HF collection | ✅ 已核实 |
| 16 | UnifoLM-WLA-1.0：**6B** 通用人形基座；约 **2,500 小时**高质量真机数据；单模型协调 **64 任务**（桌面 + 全身）；支持两指/五指；2026-09-11 开源 ER-1/ER-Flow，2026-09-28 开源 WLA-1.0-Base 与微调代码；仓库 Apache-2.0 | https://github.com/unitreerobotics/unifolm-wla ；https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base | ✅ 已核实 |
| 17 | UnifoLM-WLA 动作/状态规范：动作 **54 维**、状态 **60 维**；状态 mask 60 维拼成 **120 维** projector 输入；默认 `target_fps=30, chunk_size=30`；EE/底座相对动作 $T_t^{-1}T_{t+k}$（xyz+旋转向量）；相对动作全局 Z-score、其余 q01/q99 minmax、夹爪可二值化（±0.9）；仅 EE xyz 归一化、rotation-6D 保持几何；29-DoF G1 腿序 `hip_pitch, hip_roll, hip_yaw, knee, ankle_pitch, ankle_roll`；同本体跨任务统计**等任务权重**合并、左右臂统计可合并 | https://raw.githubusercontent.com/unitreerobotics/unifolm-wla/main/docs/robot_action_state_processing_en.md | ✅ 已核实 |
| 18 | 训练/评估指南：支持冻结 VLM（`qwen_vl_interface`）仅训练 DiT 动作专家 + 状态 projector，默认面向**单张 24GB GPU**；支持 VLM/action head 的 LoRA；从零训练需 UnifoLM-ER-1 / ER-Flow；多源采样按各源样本数比例，**配置的 `weight` 未生效**；首次加载生成 Arrow cache | https://raw.githubusercontent.com/unitreerobotics/unifolm-wla/main/docs/train_action_expert_en.md | ✅ 已核实 |
| 19 | UnifoLM 自带 model server：`action_server_wbc_msgpack_unitree.py`，websocket/msgpack，示例端口 8600；但 `_ACTIVE_SLOT_SPECS` 与协议**仅覆盖 Dex1**（无 `left_fig6d/right_fig6d/base_pose`），不能直接作为 UniBot 官方提交接口 | 同上 `train_action_expert_en.md`（Model Server 段） | ✅ 已核实 |
| 20 | 开源基座线索（用于 C3 选型）：MolmoAct2（Ai2，2026-05-05，代码/训练数据/LeRobot 集成 05-28，Molmo2-ER + flow-matching action expert，Bimanual YAM 数据 >720h）；Wall-OSS-0.5（4B，Qwen2.5-VL-3B + MoT action expert，>1M 轨迹/epoch，20+ 本体，flow matching，2026-05/06）；Spirit-v1.5（5B，Qwen3-VL-4B + DiT，2026-01，RoboChallenge 成绩）；DM0（约 2B，Dexmal & StepFun，三阶段预训练，arXiv 2602.14974，2026-02-16）；DreamZero（14B WAM，arXiv 2602.15922，7Hz 实时闭环）；GigaBrain-0.7（3.5B base/三系统，>37,000h，arXiv 2608.15875，2026-08-16）；π0.5、GR00T N1.5（榜单常客） | https://allenai.org/blog/molmoact2 ；https://github.com/allenai/MolmoAct2 ；https://huggingface.co/x-square-robot/wall-oss-0.5 ；https://arxiv.org/abs/2605.30877 ；https://huggingface.co/Spirit-AI-robotics/Spirit-v1.5 ；https://arxiv.org/abs/2602.14974 ；https://arxiv.org/abs/2602.15922 ；https://huggingface.co/open-gigaai/GigaBrain-0.7-3.5B-Base ；https://arxiv.org/abs/2608.15875 | ✅ 已核实（榜单身份映射部分为推断） |

## 0.2 官方 32 任务与数据资产总表

| T-ID | 官方 slug | 中文名 / 官方英文名 | 难度 | HF repo（episodes） | score_steps |
|---|---|---|---|---|---:|
| T01 | hang_the_cup | 挂杯子 / HangCup | 容易 | G1_Dex1_HangCup (1043) | 50/50 |
| T02 | fruit_basket_collection | 水果收集 / FruitCollection | 容易 | G1_Dex1_FruitCollection (1050) | 50/50 |
| T03 | pack_the_doll | 装娃娃 / PackDoll | 容易 | G1_Dex1_PackDoll (1060) | 50/50 |
| T04 | sort_fruit | 水果分类 / FruitSorting | 容易 | G1_Dex1_FruitSorting (1032) | 30/30/40 |
| T05 | disconnect_ethernet | 拔网线 / DisconnectEthernet | 困难 | G1_Dex1_DisconnectEthernet (1025) | 50/50 |
| T06 | color_arrangement | 颜色排列 / ColorArrangement | 容易 | G1_Dex1_ColorArrangement (1533) | 30/30/40 |
| T07 | place_photo_frames | 摆放相框 / PlacePhotoFrame | 中等 | G1_Dex1_PlacePhotoFrame (1041) | 30/30/40 |
| T08 | organize_bookshelf | 整理书架 / OrganizeBookshelf | 容易 | G1_Dex1_OrganizeBookshelf (1027) | 50/50 |
| T09 | toolbox_storage | 工具箱收纳 / ToolboxStorage | 困难 | G1_Dex1_ToolboxStorage (1064) | 25/25/25/25 |
| T10 | plug_charger | 插插头 / PlugCharger | 困难 | G1_Dex1_PlugCharger (1022) | 30/30/40 |
| T11 | pick_out_battery | 挑出电池 / PickOutBatteries | 中等 | G1_Dex1_PickOutBatteries (993) | 30/30/40 |
| T12 | unlock | 开锁 / Unlock | 困难 | G1_Dex1_Unlock (970) | 30/30/40 |
| T13 | organize_test_cube | 整理试管 / ArrangeTestTubes | 容易 | G1_Dex1_ArrangeTestTubes (1004) | 30/30/40 |
| T14 | open_pill_bottle | 倒出药品 / PourOutMedicine | 困难 | G1_Dex1_PourOutMedicine (979) | 50/50 |
| T15 | organize_tools | 整理工具 / OrganizeTools | 中等 | G1_Dex1_OrganizeTools (1032) | 25/25/25/25 |
| T16 | fold_towel | 叠毛巾 / FoldTowel | 困难 | G1_Dex1_FoldTowel (1053) | 20×5 |
| T17 | organize_stationery | 整理文具 / OrganizeStationery | 容易 | G1_Dex1_OrganizeStationery (1028) | 20×5 |
| T18 | pack_bag | 收拾书包 / PackBag | 中等 | G1_Dex1_PackBag (1067) | 25/25/25/25 |
| T19 | zip_up | 拉上拉链 / ZipUp | 中等 | G1_Dex1_ZipUp (1006) | 50/50 |
| T20 | paper_cup_stacking | 纸杯堆叠 / PaperCupStacking | 容易 | G1_Dex1_PaperCupStacking (969) | 30/30/40 |
| T21 | clear_plates | 餐盘排列 / ArrangePlates | 容易 | G1_Dex1_ArrangePlates (1069) | 30/30/40 |
| T22 | spell_robot | 字母拼写 / SpellRobot | 中等 | G1_Dex1_SpellRobot (1018) | 25/25/25/25 |
| T23 | store_racket | 球拍收纳 / StorePaddle | 中等 | G1_Dex1_StorePaddle (1047) | 50/50 |
| T24 | sort_food_conveyor | 传送带分拣 / ConveyorSorting | 中等 | G1_Dex1_ConveyorSorting (1049) | 50/50 |
| T25 | stack_cups | 整理纸杯 / StoreCups | 容易 | G1_Dex1_StoreCups (1025) | 30/30/40 |
| T26 | plug_in_ethernet | 插网线 / PlugInEthernet | 中等 | G1_Dex1_PlugInEthernet (1009) | 30/30/40 |
| T27 | stack_bowls_three | 碗具堆叠 / StackBowls | 容易 | G1_Dex1_StackBowls (979) | 30/30/40 |
| T28 | store_earphones | 装耳机 / StoreEarphones | 困难 | G1_Dex1_StoreEarphones (982) | 25/25/25/25 |
| T29 | pack_iphone | 装手机 / PackPhone | 困难 | G1_Dex1_PackPhone (1016) | 30/30/40 |
| T30 | remove_pinned_note | 移除固定便签 / RemovePinnedNote | 中等 | G1_Dex1_RemovePinnedNote (1026) | 50/50 |
| T31 | pencil_case | 整理文具袋 / OrganizePencilCase | 中等 | G1_Dex1_OrganizePencilCase (1024) | 30/30/40 |
| T32 | syring_water | 针管转移液体 / SyringeWaterTransfer | 中等 | G1_Dex1_SyringeWaterTransfer (1034) | 50/50 |

**规模与结构小结**

- **32 任务 × 33,276 episodes × 18,282,246 frames × 169.28h**；平均每任务约 1,040 episodes、5.29 小时；episode 平均 18.31 秒；4 相机/30fps/AV1；约 811GB。
- **评分结构**：76 个 score_steps；2 步任务 11 个、3 步 14 个、4 步 5 个、5 步 2 个；分值模式：`50/50`、`30/30/40`、`25×4`、`20×5`。可直接作为阶段/进度监督。
- **难度结构**：易 12 / 中 12 / 难 8；困难任务集中在拔网线、工具箱、插插头、开锁、倒药、叠毛巾、装耳机、装手机。
- **泛化 notes 覆盖**：`unseen_object_3` 23/32（例如 T21「缺少不同类型的盘子」、T06「没有其他积木，只有塑料积木」、T26「不同的网线跟端口」）；`human_1/4` 30/32；T31/T32 无 notes。位置/背景/干扰物五类只在赛事说明中，需要自建代理评测。
- **数据规模对照**：UniBot-V1 169.28h / 32 任务；UnifoLM-WLA ~2,500h / 64 任务；MolmoAct2 Bimanual YAM >720h；WALL-OSS-0.5 >100 万轨迹/epoch、20+ 本体；GigaBrain-0.7 >37,000h 异构数据。结论：**169h 用于微调，不用于从零预训练**。

## 0.3 创新点清单 · U-RER v2（C1–C6 深化版）

### C1 · Rubric-32：官方 score_steps 驱动的可验证反射/进度层（本轮主押注）

- **动机**：官方 32 个任务共 76 个评分步骤，每步有明确语义与 20–50 分权重；found34 审计证明自建阶段标签和 supervisor 可系统性失效（9 任务相位错分最高 99.9%、10 任务 supervisor 从不触发）；Top 8 成功率仅 20.5%–29.7%，需要比终态二值判定更密的闭环信号。
- **与现有方案差异**：found34 是 per-task 手工校准 + T06 HSV 单任务闭环；纯 VLA 基座多为开环 chunk 输出。我们做**任务注册表驱动**：T01–T32 的 `zh_desc/en_desc` 编译为子目标 checklist，接触事件（夹爪 cmd/meas 自举阈值）+ 视觉关系验证器（小模型/VLM 局部裁剪）+ 官方分值权重，输出 `step_done/stalled/regressed` 事件；CPU 常驻、跨任务共享接口，仅按任务 per-step 配置验证器。
- **技术可行性**：高。32 JSON 可离线解析；每个任务只有 2–5 个里程碑，易于构造离线真值（用公开示教末端状态/夹爪信号 + 关键帧人工抽检）；found34 已证明 CPU 接触状态机可行；未见物体场景用 VLM/学习验证器补充规则。
- **所需资源**：数据：32 个公开数据集（33,276 eps）离线回放；算力：CPU + 轻量 GPU 验证器（可与基座共享/错峰）；接口：不改官方 websocket，事件在内部 OS 层处理。
- **落地步骤**：① 解析 32 任务注册表与 76 score_steps；② 在公开数据上做接触/夹爪事件分段并对齐评分步骤；③ 每步建立验证器（视觉关系 + 接触/状态条件），先规则后学习；④ 接入 C3 chunk 截断与重规划；⑤ 用 found34 作为负样本、公开示教做正样本评估 FP/FN。
- **风险**：验证器误报打断正常执行（增加步数/延迟损失）或漏报导致错误继续；未见物品下规则失效。对策：官方步骤置信度门控、离线回放阈值校准、优先采用学习验证器并保留 VLM fallback。

### C2 · Unified-54/60 数据引擎：统一表示 + 事件重分段 + 任务均衡采样

- **动机**：169.28h/33,276 eps 是公开训练起点，但 32 个 repo 的字段、相机键、夹爪范围、任务/英文名命名不统一；found34 9 任务相位错分说明百分位自动标签有害；UnifoLM 文档给出官方级 54 动作/60 状态规范和等任务权重统计合并，但训练代码实际按样本数采样且忽略 `weight`。
- **与现有方案差异**：只做 HF 原始 LeRobot 数据加载的方案没有统一动作空间；只按样本数采样会偏向长/多数据集；我们实现**注册表 → 54/60 规范化 → 官方 score_steps/接触事件重分段 → 等任务采样 → Arrow 缓存/统计文件**全流水线，兼容 G1 Dex1 与 WBT/其他本体数据。
- **技术可行性**：高。规范完整公开（54/60 布局、SE3 相对动作、归一化、二值化、resampling、leg 顺序、跨任务统计合并公式）；已有 LeRobot v3 数据集和 UnifoLM 训练代码。
- **所需资源**：存储：约 811GB 原始数据 + Arrow cache（需大容量 SSD）；算力：CPU 预处理 + 单卡训练；数据：官方 32 集，可选 UnifoLM-WBT/Dex1 辅助。
- **落地步骤**：① 建立 T01–T32 slug/官方名/repo 映射与校验；② 实现 54/60 转换（注意 `left_leg` 在动作 [42:48] 与状态 [48:54] 槽位含义不同、EE state 用旋转 6D、EE action 用相对旋转向量）；③ 事件/评分对齐重分段 + 人工抽检；④ 自建 task-balanced sampler（覆盖官方代码 `weight` 未生效问题）；⑤ 输出统计与缓存并做重建/一致性测试。
- **风险**：schema 转换细节错误（坐标/旋转/夹爪方向/归一化）会静默污染训练；存储/IO 成本高。对策：单元测试逐维断言、与 UnifoLM eval 脚本对齐、抽检渲染/动作回放。

### C3 · Backbone-first：开放 4B–14B VLA/WAM 基座 + 动作专家/LoRA（P1 升格为新主策略）

- **动机**：Top 8 全部指向预训练 VLA/WAM；169h 与 2,500h/37,000h 的规模差决定从零训不可取；UnifoLM-WLA-1.0-Base 与 G1 Dex1/54-60 规范同源且可单卡 24GB 微调动作专家；MolmoAct2/WALL-OSS-0.5/Spirit-v1.5 等已开放权重与 LeRobot/微调生态。
- **与现有方案差异**：上一循环把 P1「纯 8B 全量微调」降级为大脑备选；本轮改为「**开放预训练基座（冻结 VLM + 动作专家/ LoRA）+ C1 Rubric 验证层 + C5 OS 适配**」，不押注纯黑盒端到端，也不从零训练。
- **可行性与候选对比**：

| 候选 | 规模 / 预训练 | 与 UniBot 匹配点 | 风险/备注 |
|---|---|---|---|
| **UnifoLM-WLA-1.0-Base** | 6B；~2,500h 真机；64 任务；Apache-2.0 | 原生 G1 Dex1、54/60 动作状态规范、冻结 VLM 动作专家微调、LoRA、单 24GB GPU、已有 model server | 自带 server 仅 Dex1 且非官方协议，必须经 C5 适配；权重需下载并验证 |
| **MolmoAct2** | Molmo2-ER VLM + flow-matching action expert；开源训练数据/脚本 | 官方 LeRobot policy 集成；Top1 模型名 MolmoAct 可能对应（推断） | 需适配 G1 动作空间/相机；许可证与推理延迟待核实 |
| **WALL-OSS-0.5** | 4B（Qwen2.5-VL-3B + MoT action expert）；>1M 轨迹/epoch；20+ 本体；flow matching + FAST | Top2 模型名 WALLOSS 可能对应（推断）；零样本/微调证据强 | 固定 26-D 动作表示，适配 G1 54/60 需动作头改造 |
| **Spirit-v1.5** | 5B（Qwen3-VL-4B + DiT）；2026-01 | Top4 `spirit` 可能对应（推断）；RoboChallenge Table30 强 | 需检查 RoboChallenge wrapper 到官方 websocket 的适配 |
| **DM0** | 约 2B（部分口径 2.4B）；Dexmal & StepFun；三阶段预训练 | Top5 `DM` 可能对应（推断）；小参数高效 | 图像分辨率 728、动作空间/推理栈适配成本 |
| **DreamZero** | 14B WAM（Wan2.1-I2V-14B）；7Hz 实时闭环 | Top3 同名；世界动作模型泛化证据强 | 14B 显存/延迟成本高；先作研究备选 |
| **GigaBrain-0.7 / π0.5 / GR00T N1.5** | 3.5B+ / ~3B / 3B 级 | Top6–8 线索；GigaBrain 三系统含世界价值模型 | 部分权重/接口需核实；先作备选 |

- **所需资源**：至少 1×24GB GPU（冻结 VLM + 动作专家）或 1×48GB+（LoRA/部分解冻）；811GB 数据存储；优先评估已有开源权重和微调脚本。
- **落地步骤**：① 以 UnifoLM-WLA-1.0-Base 跑通官方 32 任务 54/60 数据微调 smoke test；② 并行对 MolmoAct2/WALL-OSS-0.5/Spirit-v1.5 做同数据同指标 bake-off；③ 比较冻结 VLM + action expert、action head LoRA、VLM LoRA 三档；④ 输出统一 chunk 接口接入 C1/C4/C5；⑤ 失败后回退到规则大脑/较小基座。
- **风险**：显存/延迟不达标（14B WAM 尤甚）；小数据过拟合与灾难性遗忘；预训练数据与题库潜在重叠或分布偏差；许可证与权重可用性；动作空间适配错误。对策：LoRA/冻结优先、分层留出、多候选小规模先筛。

### C4 · OS 感知的推理编排与 chunk 调度

- **动机**：官方 N 端口并发、状态隔离、逐 step 延迟/动作统计可被记录；UnifoLM 规范默认 chunk=30@30fps（约 1s）；官方提交协议与 UnifoLM model server（8600、Dex1-only）不同；found34 集成层 bug 占多数。
- **与现有方案差异**：普通单进程单模型服务无法通过 N 端口并发隔离；直接套 UnifoLM server 接口不兼容。我们做**权重共享 + per-port 会话/KV/状态隔离 + CPU Rubric/GPU 动作专家异构分工 + 事件触发 chunk 截断 + 预热/降级**，并把延迟与动作分布做成运行时指标。
- **技术可行性**：高，工程为主；风险在显存与并发 p99。
- **所需资源**：GPU 显存预算（冻结 VLM + action head 多会话）、多核 CPU、N 端口进程/线程池；自包含部署包。
- **落地步骤**：① 官方 `metadata/get_action/reset` 适配器 + per-port 状态对象；② 动作 chunk 队列与 Rubric 截断；③ 动态批处理/共享权重评估与显存压测；④ p50/p95/p99 与动作直方图监控；⑤ 故障降级（较小 chunk/CPU reflex/保守策略）。
- **风险**：多 port 共享 GPU 时显存/延迟抖动；量化掉点；截断频繁导致步数损失。对策：限制同时活跃会话、预热、缓存观测编码、事件合并与阈值置信度。

### C5 · UniBot-OS：任务注册表 + 数据/动作适配层 + N 端口服务运行时

- **动机**：`UniBot-V1` 的资产/协议分布在官网任务 JSON、HF 32 数据集、LeRobot v3、UnifoLM 54/60 规范、官方提交 websocket+msgpack、G1 SDK/CycloneDDS 多处；任何 schema 错配都会静默失败（相机键、夹爪 5.5→0、joint/ee 互斥、任务映射）。
- **与现有方案差异**：原 C5 的 `unibot-edge-ros` 以 ROS 2/DDS 为中心；本轮扩展为「**OS 化四层**」——任务注册表 / 数据+动作适配器 / 推理服务运行时 / 回放判分与可观测性；ROS 2/CycloneDDS 降为可选内部总线（环境受限时可零依赖 Python 事件总线）。
- **技术可行性**：高；纯工程，MVP 可先用 Python 单进程实现，再按需接入 ROS 2。
- **所需资源**：1–2 人周工程 + 自包含 wheel/docker；与 C1/C2/C4 共用接口。
- **落地步骤**：① MVP-0：任务注册表（T01–T32/76 steps/repo 映射）+ 54/60 适配器 + 官方 websocket N 端口包装 + 本地回放；② 延迟/动作指标面板；③ 官方 `unibot_submission` 模板回归测试；④ 可选 ROS 2/DDS 桥与 rosbag2；⑤ 打包部署。
- **风险**：过度工程/依赖重；MVP 未验证就引入 ROS 2 拖慢进度。对策：先零依赖跑通 N 端口与回放，ROS 2 只作内部增强。

### C6 · Rubric-grounded 计分诚实与分层评测

- **动机**：found34 启发式自报 100/100 而实际夹持为 0 的案例；官方双指标和 76 分步评分点已公开；五类泛化场景与数据 notes 要求分层报告，否则离线平均分会掩盖弱项。
- **与现有方案差异**：不做单次启发式总分；输出每任务每 score_step 的完成状态、证据与置信度，分别汇总「平均成功率代理」「平均步骤分代理」；按难度（易/中/难）与泛化层（未见物品 notes、人为干扰 notes、位置/背景/干扰物代理）切片报告；本地回放先验证再上实机。
- **技术可行性**：高；离线回放可复用公开示教关键帧/状态，实机槽位只做最终校准。
- **所需资源**：离线回放评测器 + CPU/轻量 GPU；实机槽位稀缺，仅用于最终验证。
- **落地步骤**：① 定义 score_step 判分与证据格式；② found34 负样本回放 + 公开数据正样本校准；③ 与官方真实结果对齐（若有槽位）；④ CI 化每次提交前全量回放与分层报告。
- **风险**：本地代理与官方隐藏判分口径不一致；视觉验证器在遮挡/未见物品下错误；对策：保留人工抽检、标注代理而非官方分、逐步用实机结果校准。

## 0.4 修剪与观察清单（本轮更新）

| 项 | 上轮处置 | 本轮处置 | 理由 |
|---|---|---|---|
| P1 纯端到端 8B VLA 全量微调 | 降级为 C3 大脑备选 | **升格为 C3 主策略（基座 + 动作专家/LoRA + 验证层）** | 榜单 Top 8 全指向预训练 4B–14B VLA/WAM；UnifoLM-WLA 单卡 24GB 可微调；169h 不适合从零 |
| P2 世界模型 rollout 验证 | 观察 | **观察+（保留轻量验证器/备选）** | DreamZero（14B WAM）Top3、GigaBrain-0.7 System 3 世界价值模型证明方向有效；但 14B 成本高，先做轻量价值/进度预测，优先级低于 C1/C3 |
| P3 复制 found34 的 per-task engram 扩展 | 不采纳 | 维持不采纳 | 同质化、共享差、难泛化未见物品；保留其接触事件/supervisor 审计方法论 |
| P4 sim2real RL / 域随机化 | 观察 | 维持观察 | 官方数据为真机数据；仿真保真度/时间成本不确定；优先真实数据微调 + 留出评测 |
| P5 从零训练大 VLA 或全参数训练视觉语言层 | 未单列 | **明确修剪** | 169.28h vs 2,500h/37,000h 预训练差距；冻结 VLM/动作专家/LoRA 更可行；防止遗忘与过拟合 |
| P6 全任务手工 HSV/规则视觉伺服 | 隐含在 C1 | **修剪为轻量辅助** | 规则在未见物品/背景变化下脆弱；主验证器改为学习型/ VLM 辅助，规则只保底且需置信度门控 |
| P7 直接复用 UnifoLM model server | 未列 | **不采纳（仅复用代码思路）** | 端口 8600、Dex1-only action adapter、协议与官方 `metadata/get_action/reset` 不同；必须经 C5 自建适配 |

## 0.5 集成架构与伪代码

```
                官方评测器 ×N robots (websocket+msgpack, ports 8765..)
                                  │
                                  ▼
        ┌──────────────────── UniBot-OS (C5) ────────────────────┐
        │  ws-adapter: token双校验 / reset / per-port 会话隔离     │
        │  latency tap + action histogram + rubric events         │
        │                                                        │
        │  ┌──────────────┐   ┌──────────────────────────────┐   │
        │  │ Task Registry│   │ 54/60 Schema Adapter (C2)     │   │
        │  │ T01–T32      │◄──┤ LeRobot v3 ↔ WLA 54/60       │   │
        │  │ 76 score_steps│   │ ↔ 官方 joint/ee action       │   │
        │  │ gen notes    │   └──────────────────────────────┘   │
        │  └──────┬───────┘                                      │
        │         │ task_spec / rubric_targets                   │
        │         ▼                                              │
        │  ┌─────────────────────────────────────────────┐       │
        │  │ C3 Backbone: 4B–14B 预训练 VLA/WLA 基座      │       │
        │  │ UnifoLM-WLA-1.0-Base / MolmoAct2 / ...       │       │
        │  │ 冻结 VLM + DiT action expert / LoRA          │       │
        │  └───────────────┬─────────────────────────────┘       │
        │                  │ action chunk (k≤30)                │
        │        ┌─────────▼──────────┐    ┌────────────────┐    │
        │        │ C1 Rubric-32 (CPU) │───►│ C4 截断/重规划  │    │
        │        │ contact+visual+step│    │ stall/regress  │    │
        │        └─────────┬──────────┘    └───────┬────────┘    │
        │                  │ unrecoverable         │             │
        │                  ▼                       ▼             │
        │        ┌──────────────────┐   ┌────────────────────┐   │
        │        │ VLM Brain 事件触发│   │ C6 本地回放/Rubric │   │
        │        │ 子目标/恢复规划   │   │ 判分 + 分层报告    │   │
        │        └──────────────────┘   └────────────────────┘   │
        └────────────────────────────────────────────────────────┘
                        │ 可选内部总线：ROS 2 / CycloneDDS
                        ▼
        32× LeRobot v3 数据 → C2 规范化/重分段/等任务采样 → 缓存在线训练
```

```python
class UniBotOSPolicy:
    # 对官方模板接口零改动：metadata / get_action / reset
    def __init__(self, task_registry, backbone, rubric, port):
        self.task = task_registry.by_instruction()
        self.backbone = backbone
        self.rubric = rubric
        self.port_state = PortState(port)  # 每端口独立状态/KV/队列

    def get_action(self, obs):
        obs_u = self.adapter.to_unified(obs, self.task)          # C2/C5: 4相机+proprio+语言
        chunk = self.backbone.predict(obs_u, self.port_state)   # C3: 30步 chunk (54维/或官方空间)
        k = self.rubric.admit(chunk, obs_u, self.task)          # C1: 按官方步骤置信度截断
        return self.adapter.to_official(chunk[:k])              # C5: joint/ee/夹爪/动作校验

    def on_rubric_event(self, ev):
        if ev.type in ("step_stalled", "step_regressed", "contact_lost"):
            self.backbone.interrupt(self.port_state)
            self.backbone.replan_from(ev.snapshot)
        elif ev.type == "unrecoverable":
            self.brain.wake(ev.snapshot, self.task)             # 仅此时唤醒 VLM
```

## 0.6 实验设计（E1–E8）

| 实验 | 说明 | 指标 | 验证对象 |
|---|---|---|---|
| E1 | 解析 T01–T32 注册表与 76 score_steps；在 32 个公开数据集上做接触事件重分段 + 评分步骤对齐 | 映射正确率、相位/步骤标签准确率（人工抽检）、found34 错分复现率 | C1/C2/C6 |
| E2 | 54/60 数据引擎一致性测试：相对 SE3、旋转 6D、夹爪方向/二值化、leg 槽位、归一化、任务均衡采样 | 逐维重建误差、统计合并误差、任务采样分布 | C2 |
| E3 | 基座 bake-off：UnifoLM-WLA-1.0-Base vs MolmoAct2 vs WALL-OSS-0.5 vs Spirit-v1.5（+DM0 小规模） | 同数据离线动作误差/成功率、显存、p95 延迟、微调成本 | C3 |
| E4 | Rubric 验证器 + chunk 截断回放：有/无 C1、阈值扫描 | FP/FNR、步骤分代理、额外步数/延迟、对 found34 负样本检出 | C1/C4/C6 |
| E5 | N 端口并发隔离压测（官方模板作金标准） | p50/p95/p99 延迟、跨 port 状态污染检测、并发正确率 | C4/C5 |
| E6 | 五类泛化代理评测：按 notes 构造未见物品/人为干扰，位置/背景/干扰物可控变化；按难度分层 | 分场景成功率/步骤分、泛化差、置信区间 | C6/C3 |
| E7 | 本地 Rubric 判分 vs 官方实机结果校准（有槽位时） | 分步判分一致率、总分偏差、假阳性率 | C6 |
| E8 | 端到端消融：仅 backbone / +C1 Rubric / +C1+VLM Brain / +C5 OS 多端口 | 成功率 × 步骤分 × 延迟稳定性 × 并发 | 全部 |

## 0.7 下轮迭代指引

- **深化**：C1 的 76 步验证器具体实现；C2 的 54/60 转换与均衡采样；C3 的 UnifoLM-WLA-1.0-Base 先导微调与多基座 bake-off；C5 MVP-0。
- **修剪**：暂不投入 14B WAM 全量训练、从零大模型训练、全参数视觉语言层训练、纯手工规则覆盖全部任务。
- **待核实**：飞书规则文档的完整评分公式与提交细节；官方榜单全矩阵；32,000 vs 33,276 差集；官方评估是否使用 32 个公开 repo 的子集；各候选模型许可证与 G1 适配成本。
- **跟踪**：官网反爬解除/榜单正式发布；UnifoLM-WLA 训练脚本与 model server 更新；UniBot 官方是否发布统一评测工具链或更多官方基线。

## 0.8 本轮最大风险

**同分布数据上的高代理分会掩盖五类泛化域偏移**：169.28h 公开数据主要是 32 个任务的固定场景遥操作；冻结 VLM + 动作专家在训练任务上可能过拟合到特定物体/颜色/背景，Rubric 验证器也可能只认训练分布。若本地评测不按官方 notes 构建未见物品/人为干扰/位置/背景/干扰物分层留出，就会重演「启发式满分、实机失败」；对策是冻结/ LoRA 抑制过拟合、任务均衡采样、Rubric 验证器置信度门控与分层代理评测，实机槽位前必须通过离线校准。

---

**当前最值得押注（一句话）**：把官方 32 任务、76 个 `score_steps` 编译成可验证的阶段监督层，接到开源 4B–14B 预训练 VLA（首选 UnifoLM-WLA-1.0-Base）的动作专家/LoRA 微调主干上，并用 UniBot-OS 统一 54/60 数据/动作/N 端口服务适配——这是当前规模、榜单证据与可执行算力三者交汇处的最高性价比路线。
<!-- ARTIFACT:END -->
