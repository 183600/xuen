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
# UniBot 参赛创新点清单 · R1（灵感词：技术融合 / ROS / 边缘计算）

> 赛事对象：宇树 UniBot 世界挑战赛（unibot.unitree.com）——基于 Unitree G1（Dex1 夹爪）的具身智能泛化操作评测，32 项真机桌面任务，通才单模型赛道，按平均成功率 + 步骤分综合排序。
> 本清单为**新循环第 1 轮**的创始版；后续轮次按「深化与修剪」原则迭代，不推倒重来。
> 检索日期均为 **2026-12-23**。

## 0.1 赛事情报核实（事实 | 来源 | 核实状态）

| # | 事实 | 来源 | 状态 |
|---|---|---|---|
| 1 | 赛事定位：单模型多任务、桌面任务（抓取/放置/双手协调）、真机统一评测；榜单按平均成功率与步骤分综合排序；榜单页面显示「即将发布 Coming Soon」 | https://unibot.unitree.com （首页） | ✅ 已核实 |
| 2 | 提交接口：类暴露 `metadata` / `get_action(obs)` / `reset()`；PolicyService 以 websocket + msgpack 服务化；评测器作为 client 连接 | https://github.com/unitreerobotics/unibot_submission （README §1/§5） | ✅ 已核实 |
| 3 | 观测目录：4 路 RGB 相机 480×640（左右高位 + 左右腕）、双臂 7-DOF 关节、双 EE 位姿（xyz+rpy）、双夹爪开度、下半身 15 维、自然语言任务指令（无时间轴）；`obs_delta_indices` 同时决定"传哪些键"与"每键堆叠哪些历史帧" | 同上 §2 | ✅ 已核实 |
| 4 | 动作目录：`control_space` joint/ee **互斥**；共享键 = 双夹爪目标 + `pivot[7]`；joint 返回双臂 7 维、ee 返回双 EE 6 维；`action_chunk_size ≥ 1`，index 0 先执行、顺序播完才再次调用 | 同上 §3 | ✅ 已核实 |
| 5 | Token 双重校验：`metadata.token`（握手一次）+ 每步 `meta.token`；环境变量 `UNIBOT_SUBMISSION_TOKEN` | 同上 §4 | ✅ 已核实 |
| 6 | 部署形态：N 台测试机器人随机顺序评测；须暴露 8765 起的 N 个连续端口；官方点名两个坑：**并发**与**跨 port 状态隔离** | 同上 §5 | ✅ 已核实 |
| 7 | 交互质量：逐 step 记录响应延迟及其波动、返回动作统计规律；这些指标可能随成绩一并公布；官方建议保持推理延迟稳定、动作良构、无异常离群 | 同上 §6 | ✅ 已核实 |
| 8 | 官方 HF org：478 个数据集（其中 `Dex1` 匹配 172 个，含 32 任务对应集如 `G1_Dex1_ColorArrangement`）；UnifoLM 模型线：UnifoLM-VLM-Base(8B)、UnifoLM-VLA-Base、UnifoLM-ER-1(4B)、UnifoLM-WMA-0、UnifoLM-WLA-1.0-Base(Apache-2.0)；UnifoLM-WBT 全身操作数据集 V3.0（300+ 小时） | https://huggingface.co/unitreerobotics | ✅ 已核实 |
| 9 | 官方挑战数据集 `unitreerobotics/unibot-v1-challenge` **存在但 gated**（匿名 API 访问返回 401 "Invalid username or password"） | https://huggingface.co/datasets/unitreerobotics/unibot-v1-challenge | ✅ 已核实（gated） |
| 10 | `unitree_sdk2` 运行时基于 **CycloneDDS**（thirdparty 预装 0.10.2） | https://github.com/unitreerobotics/unitree_sdk2 （README） | ✅ 已核实 |
| 11 | G1 EDU 版机载算力含 **Jetson Orin** | https://www.unitree.com/g1 （页面 JS 渲染字段 "Orin, etc."） | ✅ 已核实（粒度较粗） |
| 12 | 32 任务清单（高置信推断）：ArrangePlates, ArrangeTestTubes, ColorArrangement, ConveyorSorting, DisconnectEthernet, FoldTowel, FruitCollection, FruitSorting, HangCup, OrganizeBookshelf, OrganizePencilCase, OrganizeStationery, OrganizeTools, PackBag, PackDoll, PackPhone, PaperCupStacking, PickOutBatteries, PlacePhotoFrame, PlugCharger, PlugInEthernet, PourOutMedicine, RemovePinnedNote, SpellRobot, StackBowls, StoreCups, StoreEarphones, StorePaddle, SyringeWaterTransfer, ToolboxStorage, Unlock, ZipUp（与官方 org 的 G1_Dex1_* 公开数据集一一对应） | https://github.com/palontologist/unibot-muscle-memory （artifacts/unibot/brain/tasks/，32 个 bundle） | ✅ 已核实（间接） |
| 13 | 「5 类泛化场景（位置/干扰物/背景/未见物品/人为干扰）」与「榜首成功率 < 30%」 | 官网挑战详情页被 WAF 拦截（HTTP 567, TencentEdgeOne）；官方榜单未发布 | ⚠️ **未能独立核实**，按用户提供口径作为工作假设 |

## 0.2 公开方案与瓶颈：found34 / Muscle Memory 案例研究

目前唯一公开"完整走通官方接口 + 实机评测 + 证据留档"的选手（2026-12-22 发布）：

| 维度 | 内容 |
|---|---|
| 架构 v1（legacy） | 循环 Transformer BC，**800,513 参数**，17/32 任务，纯 proprio+语言（无视觉），joint 控制，chunk=8；自述"expect low success rate" |
| 架构 v2（现行） | 32 任务 Brain Router：语言指令 → 路由表（32 任务+改写）→ 每任务 3 个 phase engram（approach / grasp&lift / place&release，各 ≈0.8M 参数，4 loops, embed 64，重训任务带视觉 patch 编码）；夹爪 cmd/meas 符号驱动的接触状态机（PRE_CONTACT → CONTACT_VERIFIED → PLACE_AND_RELEASE，盲定时器升级兜底）；**仅 T06** 有 HSV 颜色伺服闭环（遮挡时速度滑行、槽位标定、重抓/漂移门控） |
| 部署 | **CPU-only**，单 chunk 个位数毫秒；官方 websocket 模板接口；N port 每端口独立进程 |
| 实测（T06 实机槽，自报视觉门控计分） | 修复前 0–30/100（启发式误报 100/100，实际 holds=0）；修复后最好 100/100×2、典型 60/100×4、最差 30/100×1 |
| 32 任务回放审计 | 10 任务 supervisor 从未触发；3 任务 0 次验证夹持；6 任务宽度标定尺度错配；9 任务相位标签错分（最高 99.9%，ColorArrangement 95.2%）；13 任务相位 1/2 仍是盲（无视觉） |
| 根因 | `close_cmd_max=0.5` vs 实际指令范围 1.15–4.75（一行校准错 → 接触验证层永久失效）；`gap_on` 未生效；恢复指令用了闭合阈值而非张开指令 |
| 自认下一步 | ① 接触事件重分段重训；② 盲任务补视觉 engram；③ 视觉 grounding/servo 跨任务通用化；④ 本地闭环回放评测器；⑤ 数据多样性（引用 HubEgo-100K） |

**战略解读**：公开证据显示当前瓶颈排序为 ①**闭环验证层**（接触/视觉/进度确认，跨任务通用化）> ②**数据分段/标签质量** > ③**语义 grounding**（语言 → 目标/槽位）> ④模型容量。榜首 <30% 的口径（若成立）与"31/32 任务盲飞"的现状一致：这不是能力天花板，是工程结构问题。

来源：https://huggingface.co/palontologist/found34-muscle-memory （模型卡，2026-12-22）；https://github.com/palontologist/unibot-muscle-memory （PROGRESS.md / docs/supervisor-audit-20261222.md，2026-12-22）；https://huggingface.co/datasets/palontologist/found34-unibot-live-flights （31 episodes 实测留档，2026-12-22）。

## 0.3 创新点清单（创始版 C1–C6）

### C1 · Reflex-32：跨任务通用闭环反射层（本轮主押注；灵感词：技术融合 × 边缘计算）

| 要素 | 内容 |
|---|---|
| **动机** | 榜首 <30%（工作假设）与 found34 T06=100/100 的差距几乎全在闭环验证；found34 仅 T06 有视觉闭环，31 任务盲飞；其审计暴露的接触验证失效/相位错分属系统性缺陷，可机械化修复并跨任务复制 |
| **与现有方案差异** | found34：per-task 手工校准 + 单任务 HSV servo；纯 VLA 头部（工作假设）：开环出 chunk 无显式验证。我们做**跨任务自动校准**（per-task 阈值自举入库）+ **事件驱动**（接触/视觉/进度三类事件）+ 视觉锚点自动注册（语言指令 → 目标与槽位检测模板） |
| **技术可行性** | 高：全部组件有公开先例（found34 的 2-means 阈值自举、HSV 伺服、接触状态机）；CPU 实时性已被证明（0.8M 参数、个位数 ms） |
| **所需资源** | 数据：官方 32 任务 G1_Dex1_* 公开数据集（夹爪 cmd/meas 信号）；算力：CPU（反射层 0 成本）+ 1×GPU（复用小脑）；接口：官方 websocket 模板原样保留 |
| **落地步骤** | ① 复现 found34 审计脚本（接触事件回放）→ ② 对 32 任务自举 `close_cmd_max / open_cmd / verified_frames / gap_on` → ③ 训练轻量 phase/progress 分类器（CPU）→ ④ 视觉锚点注册器（颜色+几何模板，语言条件化）→ ⑤ 事件总线接入截断算子（F4） |
| **风险** | 误报打断正常执行 → 步数损失 + 延迟抖动（官方 §6 可见）；对策：离线回放校准（F9）+ 分任务阈值置信度门控 |

### C2 · 接触事件相位重建 + 共享 phase-conditioned 小脑（灵感词：技术融合）

| 要素 | 内容 |
|---|---|
| **动机** | found34 审计：9 任务相位标签错分最高 99.9%（百分位切分系统性缺陷）；per-task engram（32×3 个孤立小模型）共享结构差，难以泛化到"未见物品"场景 |
| **与现有方案差异** | found34：per-task 3 engram、百分位标签；我们：接触事件自动分割重建统一相位标签（F10）+ **单一共享主干、相位作为条件输入**的跨任务 chunk 策略 |
| **技术可行性** | 高：夹爪 cmd/meas 信号分割是确定性问题；phase-conditioned 多任务 BC 是成熟做法 |
| **所需资源** | 数据：32 任务官方数据集（公开可下；官方 gated 集需另行获取）；算力：单 GPU 训练（模型规模可控制在 10–100M 级）；接口：joint/ee 双空间需分别适配（先 joint） |
| **落地步骤** | ① 分割脚本（2-means + 滞回）→ ② 重建 32 任务相位标签 + 人工抽检 10% → ③ 训练共享 phase-conditioned chunk 模型 → ④ 与 per-task engram 消融对比 |
| **风险** | Dex1 夹爪信号噪声；ZipUp/Unlock 等任务的接触事件定义复杂；对策：复杂任务回退到视觉相位分类器 |

### C3 · 大脑-小脑-反射三层融合，大脑事件触发（灵感词：技术融合）

| 要素 | 内容 |
|---|---|
| **动机** | 单一端到端 VLA 每步推理延迟高且慢错误不可恢复；纯小模型语义 grounding 弱。三种时间尺度各取所长 |
| **与现有方案差异** | found34：路由表 + engram，无重模型大脑；纯 VLA：单层端到端。我们：大脑（VLM/VLA，≈1Hz 或事件触发）输出**子目标修正与参数**而非每步动作；反射层保持 100Hz 闭环 |
| **技术可行性** | 中高：分层架构（LLM+策略）在机器人领域有先例；难点在跨层状态一致性与切换抖动 |
| **所需资源** | 算力：+1 张 GPU（或与小脑共享，bf16 事件批处理）；数据：无需新增（大脑做零样本/少样本 grounding）；接口：语言指令仅 episode 开始给定 → 大脑负责将其编译为视觉锚点与子目标序列 |
| **落地步骤** | ① 先以"规则大脑"占位（路由表+参数模板）跑通三层 → ② 替换为 VLM（UnifoLM-VLM-Base 或开源 8B 级）做锚点编译 → ③ 事件触发策略与 KV-cache 复用 → ④ 消融：有/无大脑层 |
| **风险** | 大脑误判子目标会连锁污染小脑；对策：子目标置信度门控 + 反射层否决权 |

### C4 · 异构推理编排 + 自适应 chunk 长度（灵感词：边缘计算）

| 要素 | 内容 |
|---|---|
| **动机** | 官方点名 N-port **并发**与**状态隔离**两个坑；§6 记录每步延迟与动作统计。长 chunk 减少网络往返 = 减少延迟暴露面 + 步骤分友好；扰动场景（人为干扰，工作假设）需短 chunk 快纠偏 |
| **与现有方案差异** | 官方模板只给两个粗暴选项（每 port 独立模型 / 自写 dispatch）；我们给出"层-算力映射"（F6：反射=CPU、小脑=INT8 单 GPU 多会话动态 batching、大脑=事件批处理）+ 自适应 chunk（F7）+ 延迟预算（F8） |
| **技术可行性** | 高：ONNX Runtime / TensorRT 多会话与动态 batching 是成熟工程 |
| **所需资源** | 算力：1×GPU（≥24GB）+ 多核 CPU；无新增数据；接口：须自建并发 dispatch（每 port 独立会话状态，官方 §5 Approach 2 的坑位清单即验收标准） |
| **落地步骤** | ① 反射层 CPU 化（照搬 found34 量级）→ ② 小脑 INT8 导出 + 多会话压测 → ③ 自适应 chunk 状态机 → ④ N-port 并发隔离测试（官方 run_client.py 金标准） |
| **风险** | 量化掉点；长 chunk 在扰动下劣化（自适应缓解）；GPU 单点故障 → 端口级降级策略（小脑回退 CPU FP32） |

### C5 · unibot-edge-ros：DDS 事件总线 + 回放评测器 + N-port 部署模板（灵感词：ROS）

| 要素 | 内容 |
|---|---|
| **动机** | found34 实机 4 bug 有 3 个属集成层；其"下一步"第 4 条（本地回放评测器）正是我们的 C5 一部分；unitree_sdk2 与 ROS 2 同属 DDS 家族，桥接自然；官方 §6 的延迟/动作统计监控需要基础设施级支持 |
| **与现有方案差异** | found34：裸 python/websocket + 手写 monitor 脚本；我们：ROS 2 作为内部总线（相机/proprio/chunk/事件/延迟 topic 化，QoS 分级），rosbag2 记录 → 离线回放校准（F9），launch 模板一键起 N port；**对官方接口仍用裸 websocket 适配层**（不动官方协议） |
| **技术可行性** | 高：纯工程；风险在部署机环境（依赖需自包含：wheel/docker 离线包） |
| **所需资源** | 无 GPU；工程人力 1–2 人周；接口：与 C4 共享 dispatch 层 |
| **落地步骤** | ① topic/消息定义（对齐官方 §2/§3 schema）→ ② websocket↔ROS 桥 + 官方模板回归测试（F9）→ ③ rosbag2 记录回放 → ④ 延迟监控面板（对齐 §6 指标）→ ⑤ N-port launch 模板 |
| **风险** | ROS 2 依赖重、版本碎片；对策：仅内部使用 + 全自包含打包；若环境受限可降级为"零依赖 python 事件总线"（保留架构不变） |

### C6 · 可信度工程：延迟稳定 + 计分诚实 + 视觉门控判分（灵感词：边缘计算 × 接口工程）

| 要素 | 内容 |
|---|---|
| **动机** | 官方 §6 明说逐 step 延迟与动作统计规律会被记录、可能随成绩公布；found34 的"启发式 100/100 vs 实际 holds=0"说明本地计分自欺是真实风险，浪费实机槽位 |
| **与现有方案差异** | 现有公开方案无可信度工程；我们把延迟预算（F8）、动作直方图离群监测、预热/降级、本地视觉门控判分做成 CI 一等公民 |
| **技术可行性** | 高，纯收益 |
| **所需资源** | 低：CPU + 监控脚本；接口：官方 run_client.py 做金标准回归 |
| **落地步骤** | ① 延迟基线测量（p50/p95/p99）→ ② 预热与稳态保障 → ③ 动作统计离群告警 → ④ 本地判分器（视觉门控，禁止启发式自评分）→ ⑤ 每次提交前全量回放 CI |
| **风险** | 无直接风险；机会成本极低 |

## 0.4 修剪与观察清单（本轮明确不押注）

| 项 | 处置 | 理由 |
|---|---|---|
| P1 纯端到端 8B VLA 全量微调 32 任务 | **降级**为 C3 大脑层备选 | 算力成本高；公开数据为 per-task 窄分布，跨任务泛化证据不足；每步推理延迟与 §6 可信度压力；保留为"大脑"角色而非主策略 |
| P2 世界模型 rollout 验证 | **观察**（下轮灵感词触发再深化） | 计算贵；当前公开证据未显示其为瓶颈；C1 的确定性验证器性价比更高 |
| P3 复制 found34 的 per-task engram 扩展路线 | **不采纳**（借鉴其 supervisor 方法论） | 同质化、差异化价值低；32×3 小模型共享差；我们取"共享主干 + 相位条件"的中间态（C2） |
| P4 sim2real RL / 域随机化 | **观察** | 官方数据为真机数据；时间预算内搭仿真收益不确定；Dex1 夹爪仿真保真度存疑 |

## 0.5 集成架构与伪代码

```
                        ┌────────────────────────────────────────────┐
   官方评测器(×N robots) │  参赛侧 (self-hosted, N ports 8765..8765+N-1)│
   websocket+msgpack ──▶│                                            │
                        │  [port k] ws-adapter ─┐                    │
                        │                       ▼                    │
                        │        ROS 2 / DDS 事件总线（C5）           │
                        │   obs │ chunk │ reflex_event │ latency     │
                        │        │            │                      │
                        │  ┌───────▼──────┐  ┌──▼─────────────┐      │
                        │  │ 反射层 (CPU) │  │ 进度监测器(CPU) │      │
                        │  │ 接触签名/HSV/ │  └──┬─────────────┘      │
                        │  │ 到达确认 100Hz│     │ stall/alarm        │
                        │  └───────┬──────┘     ▼                     │
                        │       截断/续播 ▶ 小脑 chunk 策略 (GPU INT8, │
                        │                 多会话 by port, C2/C4)      │
                        │                       ▲                    │
                        │   事件触发(分歧时) ▶ 大脑 VLM 子目标编译     │
                        │                 (bf16, KV-cache, C3)       │
                        └────────────────────────────────────────────┘
```

```python
class UniBotEdgePolicy:
    # 对官方模板接口零改动：metadata / get_action / reset
    def get_action(self, obs):
        task = self.brain.route(obs["observation.language"])        # C3：路由+锚点编译（事件触发缓存）
        chunk = self.cerebellum(obs, task.phase, task.anchors)      # C2：共享 phase-conditioned chunk（INT8 多会话）
        n_exec = self.reflex.adaptive_chunk_len(task)               # C4：稳态拉长/扰动缩短
        return self.ws_bridge.emit(chunk[:n_exec])                  # C5：官方裸 websocket 适配

    def on_reflex_event(self, ev):                                  # C1：事件驱动截断（F4）
        if ev.type in ("contact_lost", "anchor_drift", "stall"):
            self.cerebellum.interrupt()
            self.cerebellum.replan_from(ev.snapshot)                # 恢复原语：regrasp / 抖动 / 半步回退
        elif ev.type == "unrecoverable":
            self.brain.wake(ev.snapshot)                            # 仅此时唤醒大脑
```

## 0.6 实验设计（E1–E7）

| 实验 | 说明 | 指标 | 验证对象 |
|---|---|---|---|
| E1 | 32 任务接触事件回放审计（复现+扩展 found34 方法） | 每任务阈值自举成功率、相位标签重建准确率（人工抽检 10%） | C1/C2 |
| E2 | 共享 phase-conditioned 小脑 vs per-task engram 消融 | 32 任务离线成功率、参数量、未见扰动鲁棒性 | C2 |
| E3 | 反射层误报/漏报曲线 | 32 任务回放上的 FP/FPR、因误报增加的步数损失 | C1 风险 |
| E4 | N-port 并发隔离压测 | p50/p95/p99 每步延迟、跨 port 状态污染检测（官方 run_client 金标准） | C4/C5/C6 |
| E5 | 自适应 chunk vs 固定 chunk | 离线步数分、扰动注入（视觉/位置/人为干扰代理）下的成功率 | C4 |
| E6 | 三层融合端到端消融（有/无大脑层、有/无反射层） | 实机槽位（稀缺，仅终验）：任务成功率 × 步骤分 × 延迟稳定性 | C1/C3 |
| E7 | 本地判分器 vs 启发式判分一致性 | 判分误报率（found34 案例复现为负样本） | C6 |

## 0.7 下轮迭代指引

- **深化**：C1（若新证据显示 grounding 是更大瓶颈，则 C1 与视觉锚点注册合并深化）；C2 的 ee 控制空间适配（当前仅 joint）。
- **修剪**：视官方榜单发布情况，若头部方案均为大 VLA 端到端，则重估 C3 大脑层选型；若 P2（世界模型）在下轮灵感词中命中，则升级为正式创新点。
- **待办**：获取 gated 数据集 `unibot-v1-challenge`；跟踪官方 Discord/排行榜；若获得实机槽位，按 E6 顺序消耗。

## 0.8 本轮最大风险

**C1 反射层"误报打断"反噬可信度**：过紧阈值 → 频繁截断 → 步数损失 + 延迟抖动（均为官方 §6 记录项）；过松阈值 → 重蹈 found34 supervisor"从不触发"覆辙。窗口守恒依赖 E1/E3 的离线回放自动校准闭环，未完成前不进入实机验证。

---

**当前最值得押注（一句话）**：把「跨任务通用的 CPU 闭环反射层（接触/视觉/进度三事件 + 自动校准）」作为第一优先——它是公开证据中榜首 30% 瓶颈的最直接杠杆（found34 证明单任务 100/100 的差距几乎全在这层），且与共享相位小脑、ROS 事件总线和异构推理编排天然兼容。
<!-- ARTIFACT:END -->
