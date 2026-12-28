<!-- IDEA:START -->
# 灵感循环 · UniBot 参赛创新研究 · 第 1 轮（新赛道启动；灵感词：视觉语言动作模型 / 长期记忆 / 动力学）

> 检索日期：2026-12-28。本轮为 UniBot 参赛研究循环第 1 轮：旧赛道（GFA-FedDHAS 热管理，定义 1-1024）完结归档；想法区自此切换为 **UniBot 世界挑战赛创新点清单**，后续轮次在本清单上深化与修剪，不推倒重来。

## 0. 本轮检索核实（均为 2026-12-28 检索）

| # | 事实 | 来源 |
|---|---|---|
| F1 | 赛事定位：UniBot 世界挑战赛（Embodied AI · Manipulation · 2026），基于 Unitree G1 的真实硬件泛化评测，围绕抓取/放置/双手协调，检验**单模型多任务通才性能** | [unibot.unitree.com](https://unibot.unitree.com) |
| F2 | UniBot-V1：32 项真实桌面任务、32000 episodes、169 小时数据 | [challenges.html](https://unibot.unitree.com/challenges.html) |
| F3 | 参赛流程：邮件注册 → 平台提交模型 → 预约评测时段 → 本地部署 observation→action API → 评测系统连真机测试 → 成功率与步骤分实时上榜 | challenges.html「参赛方式」；规则全文在飞书文档（JS 渲染，本轮未取到全文） |
| F4 | 接口：PolicyService（websocket+msgpack）；metadata 声明 control_space（joint/ee 互斥）、obs_delta_indices（决定传哪些观测键 **并声明历史帧堆叠**，负偏移取过去帧）、image_resize、action_chunk_size≥1、token | [github.com/unitreerobotics/unibot_submission](https://github.com/unitreerobotics/unibot_submission) README §1-3 |
| F5 | 观测目录：4 路 RGB 相机（左/右高位、左/右腕，480×640）、双臂 7-DoF 关节、双 EE 位姿 xyz+rpy、双夹爪开度、下半身 15 维、自然语言指令（无时间轴） | 同上 §2 |
| F6 | 评测可信度条款：评测器**记录每步 get_action 延迟及其波动、返回动作的统计规律**，可能随成绩一并公布；官方建议延迟平稳、动作规范 | 同上 §6 |
| F7 | 多机评测：N 台机器人随机顺序并行，须暴露 8765 起的 N 个连续端口；可每端口独立进程，或共享推理后端（须自行处理并发与逐端口状态隔离） | 同上 §5 |
| F8 | `reset()` 在每回合开始调用一次、清除回合内状态 ⇒ **回合内持久状态（记忆）合法，跨回合记忆不可用** | 同上 §1 |
| F9 | 数据集：HF collection「unibot-v1-challenge-dataset」，每任务一个 repo 共 32 个，LeRobot v3.0（AV1 视频，640×480@30fps，Apache-2.0），约 811 GB / 33276 episodes；任务域含挂杯、摆盘/试管、拉链、解锁、拔/插网线、插充电器、传送带分拣、收水果、折毛巾、整理书架/文具、针筒注水等；本体为 G1+Dex1 平行夹爪 | [HF collection](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset)；[kineticblocks.com 索引](https://kineticblocks.com/open-data/unitree-unibot-v1-challenge) |
| F10 | unitreerobotics 同时公开发布约 40 个同构 G1_Dex1_* 任务数据集（免登录可取）；官方对 DiverseManip 系列的定位明确写着「可用于视频生成模型、**世界模型**等应用」 | [G1_Dex1_DiverseManip_SingleArm_256x256](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_DiverseManip_SingleArm_256x256) |
| F11 | 截至今日，官网排行榜与运行记录页均显示「即将发布 / Coming Soon」，公开渠道查不到任何已发布名次与成功率 | [leaderboard.html](https://unibot.unitree.com/leaderboard.html)、[runs.html](https://unibot.unitree.com/runs.html) |

> **关于「榜首成功率不到 30%」**：该说法来自用户提供/主办方内部信息，公开渠道无法核实（F11）。本轮记为工作假设 **W1**：通才 VLA 在 32 任务真机评测上的平均成功率显著低于 30%，据此做瓶颈分解；榜单公开后第一件事即回头校准 W1。

## 1. 赛事本质：从接口规则反推的五个设计自由度

这场比赛不是「交模型等分数」，而是「自建一台低延迟推理服务器与真机评测器对话」。逐条读 F4-F8，可得五个多数队伍容易忽略的自由度：

- **D1 动作空间选择**：joint 与 ee 互斥。ee 空间输出目标位姿、由机器人端伺服，对泛化到新物品更友好（位姿可由视觉锚定、与具体臂构型解耦）；joint 表达力强但跨任务迁移差。**默认押 ee**，joint 留作备选分支。
- **D2 时间堆叠即内建记忆通道**：obs_delta_indices 可免费取过去帧（如 [-9,-4,0]）。多数队伍可能只传 [0]，丢掉全部运动信息——速度/接触瞬间的线索都在历史帧里。
- **D3 chunk 长度是自由变量**：action_chunk_size 自声明。大 chunk = 低延迟暴露 + 高开环盲区；小 chunk = 强闭环 + 高延迟方差。且**不必恒定**——不同阶段返回不同长度完全合法。
- **D4 回合内状态合法**：reset() 边界清晰 ⇒ 回合内可维护任意记忆/状态机/KV cache/关键帧库，只要不跨回合泄漏（F8）。
- **D5 服务拓扑自选，延迟稳定性被官方记录**（F6）：推理工程直接是得分项，不是纯工程杂务。

## 2. 瓶颈分解（W1 下的失分来源假设）

- **B1 长时程进度漂移**：多物品任务（整理书架、收水果）后半段重复抓取/漏抓——单帧观测不知道「已经做了什么、还剩什么」。
- **B2 干扰物/背景误绑**：5 类泛化场景（位置/干扰物/背景/未见物品/人为干扰）中，指令→物品绑定直接受考验。
- **B3 接触密集任务的毫米级精度**：插充电器、插网线、拉链、针筒注水——开环 chunk 在接触瞬间必须转闭环。
- **B4 失败后不恢复**：掉落/碰倒后不会重试，一回合一次机会用完即败。
- **B5 延迟抖动→执行振荡**：远程逐步调用，延迟尖峰令动作播放节奏失稳，且被可信度记录盯上（F6）。

## 3. 创新点清单（v0.1 初始版，跨轮迭代对象）

每个条目六要素：动机 / 与现有方案差异 / 可行性 / 资源 / 落地步骤 / 风险。

### C1 基座：开源 VLA 在 32 任务数据上微调（地板项，非创新但必须）
- **动机**：F9/F10 数据充足且与评测接口同构（同相机布局、同本体），直接微调是所有后续创新的承载面。
- **差异**：无；这是 baseline。
- **可行性**：高。LeRobot 生态 + 开源 VLA（π0 / GR00T N1.5 / RDT 风格，flow-matching 或扩散动作头）。
- **资源**：1-2 张 A100/H100 × 数天微调；数据需同意 gated 条款后下载（约 811 GB，选代表性子集即可起步）。
- **步骤**：下载 3-4 个代表性任务 repo 验证管线 → 全量 32 任务 → 离线评测（E2）→ 接入 PolicyService。
- **风险**：gated 数据审批周期不可控——先用 F10 的公开 G1_Dex1_* 同构数据暖启动。

### C2 回合内情景记忆：关键帧库 + 阶段状态机 + 进度文本注入（长期记忆 × VLA）★本轮主押
- **动机**：B1。单帧 VLA 无「已做/未做」概念；接口允许回合内状态（D4/F8）与历史帧（D2），记忆合法且便宜。
- **差异**：现有 VLA 提交通用做法是「指令 + 当前帧 → chunk」；本方案把**回合内事件记忆**转成两路条件：(a) 剩余子目标文本 R_t 注入语言通道（比向量检索更稳、可解释）；(b) 关键帧库做轻量检索增强。
- **可行性**：高。事件检测（夹爪开合沿、EE 速度峰、视觉突变）是毫秒级启发式；阶段估计用小型 VLM 头或规则，滞回防抖。
- **资源**：+1 个小 VLM 头（2B 级）或纯规则；无额外数据需求（F9 自带多阶段任务）。
- **步骤**：定义事件触发写入准则 → 阶段头离线训练（用数据集 episodes 的分段时间戳标注）→ 消融 E3 → 合入。
- **风险**：阶段估计错误会注入误导性提示——用滞回 + 置信门控兜底；延迟敏感——事件检测必须 O(1) 且异步。

### C3 动力学一致动作投影：数据标定的可行性滤波（动力学 × VLA）★本轮次押
- **动机**：B3/B5。VLA 输出的 chunk 常含物理不可行段（速度/加速度尖峰），机器人端伺服跟踪失败即振荡或丢步；且 jerk 尖峰正是官方可信度统计会捕捉的「异常动作模式」（F6）。
- **差异**：现有方案把动作头输出直接交服务器；本方案在**提交侧**加一个无需精确动力学参数的投影层：界限从 F9 数据的动作流统计标定（P99 分位每步 EE 位移/旋转/二阶差分），超速段用**重定时（等比放慢、拉长 chunk）**而非硬截断，避免位置误差累积。
- **可行性**：高。纯 CPU、O(chunk 长度)、无模型依赖；chunk 长度是接口自由度（D3），拉长合法。
- **资源**：零训练成本；一次离线统计。
- **步骤**：统计标定 → 投影器实现 → E4 消融（jerk/超速步比例）→ 合入。
- **风险**：重定时改变时间轴，若评测器对步数有隐含预期需实测确认；界限过紧会拖慢任务节奏，伤步骤分——界限取分位数而非硬编码保守值。

### C4 轻量 world model 测试时重排（World Model × VLA）
- **动机**：B2/B3。对 chunk 做潜在 rollout 打分、多候选重排，可在不重训策略的情况下提升鲁棒性。
- **差异**：官方 DiverseManip 数据明示 world model 用途（F10），但「rollout 打分做 test-time search」在真机赛场上少有人做（延迟约束下）。
- **可行性**：中。轻量 latent 动力学模型（几百帧视频训练）推理需 <10ms/候选；候选数受延迟预算限制。
- **资源**：+1 次模型训练；推理延迟预算。
- **步骤**：latent world model 训练 → 与 C1 动作头 latent 对齐 → 只在接触前关键步启用重排。
- **风险**：延迟翻倍触发 F6 可信度惩罚；打分域漂移（训练数据≠真机扰动分布）。**观察榜单后决定是否启动。**

### C5 自适应 chunk 与延迟工程（接口工程）
- **动机**：B5 + F6。平稳阶段大 chunk 平摊延迟，接触/干扰阶段小 chunk 强闭环；同时保障逐步延迟平稳。
- **差异**：通用提交用固定 chunk；自适应 chunk 把「开环度」变成随状态调度的资源。
- **可行性**：高，纯系统侧。
- **资源**：无 GPU 成本。
- **步骤**：延迟 EMA 监测 → 阶段/视觉变化率驱动的 chunk 调度 → E5 并发压测（N=3 共享后端，KV cache 按 episode 隔离，F7）。
- **风险**：低。主要风险是调度抖动本身引入延迟方差——调度决策要做平滑。

### C6 视频生成 / 跨任务数据增广（数据工程）
- **动机**：B2。未见物品/背景类泛化靠数据多样性；F10 官方暗示视频生成模型可用。
- **差异**：真机数据采集贵的替代路线。
- **可行性**：中。视频生成一致性、动作-视频配对生成仍是开放问题。
- **步骤**：先用 DiverseManip 全量 + 公开 40 repo 做表征预训练（便宜且已被低估）→ 视频生成增广列为二期。
- **风险**：生成数据与真机分布的 sim-to-real 缝隙。**排序靠后。**

### C7 干扰检测-回退重试回路（人为干扰场景）
- **动机**：B4。干扰发生后立刻检测（视觉变化率 + 夹爪命令-反馈残差）并执行结构化重试子程序（回退→重接近→重抓）。
- **差异**：多数策略失败后只会继续盲走；显式重试子程序把一次失败从「回合失败」降级为「步失败」，直击步骤分与成功率双指标。
- **可行性**：高，规则级即可先行。
- **步骤**：异常检测器 → 重试子 chunk 生成器 → 回放数据上统计触发准确率。
- **风险**：误触发打断正常执行——设置冷却窗口与置信门控。

### C8 双系统：VLM 慢规划 + VLA 快控制（System 2 / System 1）
- **动机**：32 任务异质性强，纯反应式策略在长指令上漂移。
- **差异**：C2 的阶段头可视为 C8 的最小形态；完整 C8（离线子目标分解 + 在线执行）在其之上。
- **可行性**：中。VLM 慢速推理放在回合开始与阶段切换处（低频），不占控制周期。
- **风险**：两系统接口（子目标语言→VLA 条件）的语义对齐；**与 C2 合并演进，不单列排期。**

### 优先级与押注顺序

| 排序 | 条目 | 理由 |
|---|---|---|
| P0 | C1 + C5 | 地板与可信度保障，先上榜单 |
| P1 | C2（吸收 C8 最小形态）+ C3 | 直击 B1/B3/B5，接口内合法、工程可控、无需新数据 |
| P2 | C7 | 规则级先行，随 C2 合入 |
| P3 | C4 / C6 | 待榜单公开、瓶颈校准（W1→真实）后再启动 |

## 4. 已知风险（清单级）

- W1 未校准：瓶颈分解 B1-B5 的权重是猜的，P1 押注可能错配（若真实瓶颈是 B3 接触精度，C2 边际收益被高估）。
- gated 数据审批与 811 GB 下载周期可能挤压排期。
- 飞书规则全文未取到：计分细节（步骤分精确定义、回合超时、重试是否允许）存在盲区，可能推翻 C7/C3 的部分设计。
- F6 可信度条款的具体算法未知：延迟与动作统计的惩罚阈值只能保守估计。

## 5. 本轮最大风险（一句话）

**榜单尚未公开，本轮全部瓶颈分解建立在 W1 工作假设上——若榜首真实瓶颈是接触密集任务的毫米级精度（B3）而非长时程记忆（B1），P1 主押的 C2 记忆模块将收益减半，必须在榜单公开后第一时间用真实失分结构重排 C1-C8。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot 产物 v0.1：MemDyn-VLA —— 记忆-动力学增强的提交服务（对应想法区 C1/C2/C3/C5/C7）

> 检索日期：2026-12-28。事实基座：想法区 F1-F11；工作假设 W1（榜首 <30%，未核实）。本轮交付：系统架构、形式化定义 U1-U16、贴合官方接口的伪代码、动力学投影推导、实验设计、创新点清单表。

## 1. 事实基座摘要（详见想法区 §0）

- 32 任务真机评测，单模型通才；G1 + Dex1 平行夹爪（F1/F2/F9）
- 提交 = 自建 PolicyService 服务器，评测器经 websocket/msgpack 逐步调用 `get_action`（F4）
- 观测 4 相机 + 双臂/EE/夹爪/下半身本体 + 语言指令；动作 joint 或 ee 互斥；chunk 长度自声明（F4/F5）
- 回合内状态合法（reset 边界，F8）；逐步延迟与动作统计被记录并可能影响可信度（F6）；N 端口并行评测（F7）
- 官方数据：32 repo / 33276 episodes / 169 h / LeRobot v3 / Apache-2.0（F9）；另有 ~40 个免登录同构 G1_Dex1_* 数据集（F10）

## 2. 系统总体架构

```
评测器(真机 ×N, 随机顺序)
   │ websocket+msgpack, 端口 8765..8765+N-1 (F7)
   ▼
┌────────────────── 提交侧（我们的机器）──────────────────┐
│ EpisodeWorker ×N（每端口一个, 轻进程）                    │
│   ├ obs 环形缓冲（支持 obs_delta_indices 历史帧, D2）     │
│   ├ 回合记忆 M_t（关键帧库+阶段状态机, C2/U1-U6）          │
│   ├ 动力学投影层（纯 CPU O(T), C3/U7-U8）                │
│   ├ 异常检测与重试子程序（C7/U10）                        │
│   └ chunk 流水线（执行第 k 块时预取第 k+1 块, C5/U11）     │
│          │ 请求(port_id, episode_id)                     │
│          ▼                                               │
│ 共享推理后端（1 个重进程）                                 │
│   ├ VLA 主干（C1: 开源 VLA 在 F9/F10 数据微调）           │
│   ├ 阶段头（小型 VLM/规则, C2）                           │
│   └ KV cache 按 episode_id 隔离（F7 状态隔离要求）        │
└──────────────────────────────────────────────────────────┘
```

设计原则：**轻进程做一切毫秒级决策（记忆/投影/调度），重进程只做模型前向**；两者之间只有一个推理请求队列，避免 Python 锁竞争放大延迟方差。

## 3. 形式化定义（U 系列，新编号空间）

记当前观测 $\mathbf{o}_t$（含图像 $\mathbf{v}_t$、本体 $\mathbf{q}_t$、指令 $\ell$），VLA 输出 chunk $\mathbf{A}=(a_1,\dots,a_T)$，ee 模式下 $a_i=(p_i, R_i)\in\mathbb{R}^3\times SO(3)$ 为目标 EE 位姿。

- **U1 回合内情景记忆**：$\mathcal{M}_t=\{(k_j, \bar{\mathbf{v}}_j, s_j, \tau_j)\}_{j\le n_t}$，$k_j$ 为检索键（视觉嵌入+事件类型），$\bar{\mathbf{v}}_j$ 为缩略帧与数值摘要，$s_j$ 为阶段标签，$\tau_j$ 为步号；`reset()` 时 $\mathcal{M}\leftarrow\emptyset$。
- **U2 关键帧写入准则**：事件触发（夹爪开→合沿、$\|\dot p_t\|$ 峰值、视觉残差 $\|\mathbf{v}_t-\mathbf{v}_{t-1}\|$ 超阈）∪ 周期（每 $H$ 步），事件帧优先保留，容量 $n_{max}$ 用 FIFO 淘汰。
- **U3 阶段估计**：指令 $\ell$ 先由 VLM 离线分解为子目标序列 $g=(g_1,\dots,g_K)$（回合开始执行一次，低频）；在线阶段头输出 $p_t=\mathrm{Softmax}(f_\phi(\mathbf{v}_t, g))\in\Delta^{K+1}$（含「失败/其他」态）。
- **U4 滞回状态机**：$\hat\pi_t=\hat\pi_{t-1}$，除非 $p_t[\hat\pi_{t-1}+1]>\theta_{adv}$ 连续 $m$ 步；防止阶段抖动注入矛盾提示。
- **U5/U6 进度注入**：剩余目标文本 $R_t=\text{"done: }g_{1..\hat\pi_t}\text{; next: }g_{\hat\pi_t+1}\text{"}$，与原指令拼接为条件语言 $\ell'_t=[\ell; R_t]$——**把记忆转成文本条件**，避免向量检索的训练-推理失配。
- **U7 动力学投影（C3 核心）**：从 F9/F10 数据统计标定界限 $(v_{max}, \omega_{max}, a_{max})$（每步 EE 平移/旋转/二阶差分的 P99 分位）；投影算子
  $$\mathrm{Proj}(\mathbf{A})=\operatorname*{argmin}_{\mathbf{A}'\ \text{可行},\ \text{终点}} J(\mathbf{A}'),\qquad J(\mathbf{A})=\frac1T\sum_i\|a_{i+1}-2a_i+a_{i-1}\|_2$$
  即在满足速度/加速度界限与终点不变的约束下最小化 jerk（U8）；实现上用**重定时**（超速段等比放慢、chunk 拉长，D3 保证合法）+ 两次滑动平均（等效低通）。
- **U9 自适应 chunk**：$T_t = \sigma(\underbrace{1-p_t[\hat\pi_t]}_{\text{阶段不确定}},\ \underbrace{\|\mathbf{v}_t-\mathbf{v}_{t-1}\|}_{\text{视觉变化}},\ \underbrace{\mathrm{EMA}(\delta_{lat})}_{\text{延迟}})$：平稳→$T{=}16$，接触/干扰/高不确定→$T{\le}4$。
- **U10 异常检测与重试**：触发条件 $\mathbb{1}[\text{视觉突变} \lor (\text{夹爪命令}-\text{反馈残差}>\epsilon_{grip})]$，且过冷却窗口；触发后插入固定子程序 chunk 序列：暂停→回退 $\Delta=5$ cm→重新接近→重抓。
- **U11 延迟预算**：$T_{cycle}=t_{net}+t_{queue}+t_{infer}+t_{pack}$；目标 P99 $<100$ ms 且方差受控（F6）；chunk 流水线：执行第 $k$ 块时预取第 $k{+}1$ 块，把 $t_{infer}$ 藏进执行时间。
- **U12 N 端口调度**：每端口 worker 轻进程；共享后端按 (port_id, episode_id) 路由，KV cache 逐 episode 隔离（F7）。
- **U13/U14 观测带宽裁剪**：ee 模式下不传关节角（与 EE 位姿冗余）；image_resize：高位相机 320×240（全局语义够用），腕部相机保持原生（精细操作）——按任务角色分配带宽。
- **U15 计分对齐**：步骤分奖励完成度 ⇒ 策略「尽早闭合夹爪、尽早满足判定」；双手可并行动作排为同时执行。
- **U16 版本化**：每次提交绑定 (模型 sha, 数据集 sha, metadata json, 延迟 profile)，保证榜单成绩可复现可归因。

## 4. 伪代码（严格贴合 unibot_submission 接口）

```python
import os, numpy as np

class MemDynPolicy:
    """回合内记忆 + 动力学投影的 UniBot 提交策略 (C2+C3+C5+C7)。"""

    def __init__(self):
        self._token = os.environ["UNIBOT_SUBMISSION_TOKEN"]
        self.backend = load_shared_backend()        # 共享 VLA + 阶段头 (U12)
        self.proj = KinematicProjector.from_dataset_stats()  # U7, 离线标定
        self.detector = AnomalyDetector()           # U10
        self._episode = None

    @property
    def metadata(self):
        return {
            "control_space": "ee",                  # D1: 押 ee
            "obs_delta_indices": {                  # D2: 免费取历史帧
                "observation.language": [0],
                "observation.images.cam_left_high":  [-3, 0],
                "observation.images.cam_right_high": [-3, 0],
                "observation.images.cam_left_wrist": [-1, 0],
                "observation.images.cam_right_wrist":[-1, 0],
                "observation.state.left_ee_pose_gripper_base":  [-3, -1, 0],
                "observation.state.right_ee_pose_gripper_base": [-3, -1, 0],
                "observation.state.left_gripper":  [-2, 0],
                "observation.state.right_gripper": [-2, 0],
            },
            "image_resize": {                       # U14
                "observation.images.cam_left_high":  [240, 320],
                "observation.images.cam_right_high": [240, 320],
            },
            "action_chunk_size": 16,                # 名义值; 返回长度可 < 16 (U9)
            "token": self._token,
        }

    def reset(self):
        # F8: 每回合清空全部回合内状态 —— 记忆合法性的边界
        self._episode = EpisodeState(mem=[], stage=0, cooldown=0,
                                     kv_id=self.backend.new_kv())

    def get_action(self, obs):
        st = self._episode
        # 1) 事件检测 → 记忆写入 (U2), O(1) 启发式, 不进模型
        events = detect_events(obs, st)             # 夹爪沿/EE速度峰/视觉突变
        for e in events:
            st.mem.append(keyframe(e, obs))

        # 2) 阶段估计 (U3/U4) → 剩余目标文本 (U6)
        p = self.backend.stage_head(obs, st.plan)   # 低频小模型
        st.advance_stage(p, theta_adv=0.6, m=3)     # 滞回防抖
        lang = stitch(st.plan.text, st.plan.goals, st.stage)  # [ℓ; R_t]

        # 3) VLA 前向 → chunk (C1)
        A = self.backend.act(obs, lang, st.kv_id)   # (T_max, 12) ee pose

        # 4) 动力学投影 (C3/U7): 速度/加速度界限 + 重定时 + 低通, 纯 CPU
        A, T_eff = self.proj(A)                     # 返回可行 chunk 与有效长度

        # 5) 异常检测 → 插入重试子程序 (C7/U10), 冷却窗口防误触发
        if st.cooldown == 0 and self.detector(obs, st):
            A = np.concatenate([retry_subchunk(st), A[:max(0, T_eff - RETRY_LEN)]])
            st.cooldown = COOLDOWN_STEPS
        st.cooldown = max(0, st.cooldown - 1)

        # 6) 自适应截断 (C5/U9): 平稳=16, 接触/干扰=小 chunk
        T_t = adaptive_chunk_len(st, p, A)
        return {
            "meta.token": self._token,
            "action.left_ee_pose_gripper_base":  A[:T_t, :6].astype(np.float32),
            "action.right_ee_pose_gripper_base": A[:T_t, 6:].astype(np.float32),
            "action.left_gripper":  st.gripper_cmd[:T_t],   # 与阶段/抓取事件联动
            "action.right_gripper": st.gripper_cmd[:T_t],
            "action.pivot":         st.pivot_cmd[:T_t],     # 下半身/腰部目标
        }
```

## 5. 动力学投影推导（C3 细节）

**问题**：VLA 动作头按数据分布生成 chunk，但采样尾部会出现相对真实遥操作更陡的段；机器人端伺服跟踪不了就表现为丢步/振荡，且 jerk 尖峰正是官方可信度统计会捕捉的「异常动作规律」（F6）。

**标定**：对 F9/F10 数据（30 fps 遥操作动作流）计算每步
$$\Delta p_i = p_{i+1}-p_i,\quad \Delta\theta_i = \log(R_{i+1}^\top R_i),\quad \Delta^2_i = a_{i+1}-2a_i+a_{i-1}$$
取 P99 分位得 $(v_{max}, \omega_{max}, a_{max})$——**用官方数据的动作统计当动力学的代理先验**，无需 G1 臂质量/惯量参数。

**投影**（顺序扫描，O(T)）：
1. 逐段检查 $\|\Delta p_i\| \le v_{max}\Delta t$、$\|\Delta\theta_i\|\le \omega_{max}\Delta t$、$\|\Delta^2_i\|\le a_{max}\Delta t^2$；
2. 超限段**重定时**：将超限段及其后所有时间戳等比拉长 $\lambda_i=\|\Delta p_i\|/(v_{max}\Delta t)$（等效整体降速，终点保持），chunk 长度变为 $T'=\sum_i \lceil\lambda_i\rceil$——合法，因为 chunk 长度是接口自由度（D3）；
3. 对拉长后的序列做两次滑动平均（窗口 2）以压 $\Delta^2$，再微调末段保证终点精确；
4. 腕部相机与 EE 的相对运动一致性作为可选校验（视觉-动力学交叉验证）。

**与硬截断的差异**：截断产生位置误差并逐回合累积；重定时保持轨迹几何、只改时间参数化，代价是局部变慢（伤步骤分的量远小于跟踪失败的量）。

## 6. 实验设计

| 编号 | 实验 | 设置 | 指标 | 验证对象 |
|---|---|---|---|---|
| E1 | 接口冒烟 | 官方 run_server + run_client 双终端流程（README §5） | token 校验通过、无 ACTION REJECTED | U12/接口合规 |
| E2 | 离线动作预测 | HF 公开 G1_Dex1_* train/val 切分，C1 微调 | chunk MSE、终点误差、jerk | C1 基线质量 |
| E3 | 记忆消融 | 多阶段任务回放（整理/收水果类），有/无 U6 进度提示 | 子目标切换准确率（VLM 裁判）、重复抓取率 | C2 |
| E4 | 投影消融 | 投影 on/off | jerk 分布、超速步比例、终点偏差 | C3 |
| E5 | 延迟压测 | 1×H100 模拟 N=3 并发端口共享后端 | P50/P99 延迟、队列积压、KV 隔离正确性 | C5/U11/U12 |
| E6 | 真机小步快跑 | 先提交 C1+C5（v0），榜单公开后叠加 C2/C3 | 榜单成功率/步骤分增量 | 全链路 |

**排期**（ 周）：W1-2 数据下载+管线（E2 前半）；W3-4 C1 微调+E1；W5 C5 压测（E5）；W6 提交 v0；W7-8 C2/C3 合入 + E3/E4；W9 提交 v1。

## 7. 创新点清单（跨轮迭代表，v0.1 初始版）

| 编号 | 名称 | 一句话 | 增益轴 | 成本 | 主要风险 | 状态 |
|---|---|---|---|---|---|---|
| C1 | VLA 基座微调 | 开源 VLA 在 32 任务 LeRobot 数据上微调 | 全部 | 2×GPU×周 | gated 审批 | **进行中** |
| C2 | 回合内情景记忆 | 事件记忆→阶段状态机→剩余目标文本注入 | B1 成功率 | 低 | 阶段误估 | **设计完成** |
| C3 | 动力学投影 | 数据标定界限+重定时的可行性滤波 | B3/B5 步骤分+可信度 | 极低 | 界限过紧 | **设计完成** |
| C4 | world model 重排 | 潜在 rollout 打分选 chunk | B2/B3 | 中 | 延迟惩罚 | 观望（待榜单） |
| C5 | 自适应 chunk+延迟工程 | 开环度随状态调度；流水线藏推理 | B5 可信度 | 低 | 调度抖动 | **进行中** |
| C6 | 视频生成数据增广 | 生成数据补未见物品/背景 | B2 | 高 | sim-to-real 缝隙 | 观望 |
| C7 | 干扰检测重试回路 | 异常检测→结构化重试子程序 | B4 成功率+步骤分 | 低 | 误触发 | 设计完成（随 C2 合入） |
| C8 | 双系统规划 | VLM 慢分解 + VLA 快执行 | B1 | 中 | 语义对齐 | 并入 C2 演进 |

## 8. 下轮迭代入口

1. 榜单公开（F11 解除）→ 用真实头部成绩校准 W1 与 B1-B5 权重，重排 C1-C8。
2. 深化 C2：检索键设计（视觉嵌入 vs 语言 vs 事件）与阶段头的标注来源（episodes 分段时间戳）。
3. 深化 C3：从统计界限升级为解析动力学（若拿到 G1 臂 URDF/质量参数），并量化重定时的步骤分代价。
4. 修剪候补：C4/C6 若工程成本超预算则冻结；补齐飞书规则全文中的计分细节盲区。
<!-- ARTIFACT:END -->
