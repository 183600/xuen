<!-- IDEA:START -->
# 灵感循环 · 第 1 轮（UniBot 世界挑战赛；灵感词：价值对齐 / 通用机器人 / 安全对齐）

> 说明：原想法区为无关旧项目（GFA-FedDHAS 2.4），本轮按 UniBot 主题整体覆盖，作为 UniBot 创新清单的第 1 轮基线；后续轮次在本清单上深化与修剪。检索日期：2026-12-27。来源编号 `[S1]-[S17]` 的链接与访问说明见产物区第 0 节。

## 1. 检索摘要与事实边界

- **赛事规模与指标**：官网与官媒确认 UniBot-V1 为 Unitree G1 单一模型、多任务真实桌面操作评测，32 项任务、32,000 条演示、169 小时数据，覆盖五类泛化（位置变化、干扰物、背景差异、未见物品、人为干扰），按平均成功率与步骤分双指标评分 `[S1][S2][S16]`。
- **任务集**：详情页列出 32 个英文任务名（Hang the Cup、Fruit Basket Collection、Open Pill Bottle、Store Racket、Clear Plates 等）`[S5]`；与 HF 数据集 repo 名（HangCup、FruitCollection、PourOutMedicine、StorePaddle、ArrangePlates 等）存在命名差异 `[S5][S9]`。
- **数据集**：官方口径 32,000 条/169h `[S2]`，第三方汇总为 33,276 episodes、LeRobot v3.0 + AV1、单 repo 平均约 25GB `[S13]`；含头部/腕部多视角、关节状态、末端位姿与动作流 `[S9][S13]`。
- **排行榜快照**：实时榜单页未登录时被 EdgeOne 拦截或显示「即将发布 Coming Soon」`[S3][S4]`；搜索引擎索引快照可见前 3：**#1 MolmoAct/DexHacker 29.7%、#2 WALLOSS/Generalist Robotics 28.5%、#3 DreamZero/World Model Lab 27.9%**，第 4 名仅露出 `spirit/...` `[S3]`。详情 URL 参数确认 #1 为 `model=MolmoAct2&user=DexHacker` `[S5]`、#2 为 `model=WALL-OSS-0.5&user=Generalist Robotics` `[S6]`。**完整榜单与步骤分未取得**；前 3 名均低于 30%，与用户给定前提一致。
- **规则正文缺口**：中英文规则均在 Feishu 文档 `[S7][S8]`，抓取仅得 JS 壳、无正文。前期调研记录中的「每任务 10 次、单次 180s」写成**待复核**；五类泛化、双指标已有官网/官媒交叉确认 `[S1][S16]`。
- **头部技术样本**：
  - TabTabTab 博客（2026-12-18）自报平均成功率 31.6%、平均任务进度分 52.1，19/32 任务至少成功一次；2026-10-23 在杭州同时控制 8 台 G1 现场评分。方案为 **FLUX 3 Action（World Action Model）+ Qwen3.5-9B LoRA orchestrator**，每 16 个 tick 规划一次；训练 8×H100 约 21 天、约 1,830 万帧/667GB；突出结论：**subtask prompt 极关键**（整任务 prompt 可到 0% 成功率，子任务 prompt 任务进度约 0.76）、**动作 chunk 执行长度关键、归一化与相机对齐关键、orchestrator 的步骤完成检测是主瓶颈（从 17% 可提升到 90%）** `[S11]`。
  - #1 的 MolmoAct2：Molmo2-ER 具身推理 VLM 主干 + flow-matching 连续动作专家、逐层 KV 条件 `[S14]`；#3 的 DreamZero：14B 级 Wan2.1-I2V-14B 视频扩散 WAM，联合预测未来视频与动作 `[S15]`。
  - 低参数反例 `found34-muscle-memory`：800,513 参数、仅 hash 语言 token + 本体状态、无视觉、CPU 3-5ms，自认成功率近零，目标只是吃部分步骤分；审计发现百分位分段导致 10 个任务未见 close 命令、3 个任务零 hold、6 处尺度失配 `[S12]`。
- **提交接口**：`PolicyService` 要求 `metadata`、`get_action(obs)` 返回 action chunk、每 episode `reset()`，token 双处校验（`metadata.token` 与 `meta.token`），websocket + msgpack/NumPy，多端口隔离；社区 PR #1 专门补充 conformance tests，动机是真实集成故障 `[S10]`。
- **待复核**：规则正文细节（每任务次数/超时/外部模型与数据许可/步骤分计算与 tie-break/人为干扰实施方式）；公开榜单完整行与步骤分；`MolmoAct` 与 `MolmoAct2` 显示名差异；TabTabTab 成绩是否进入官方榜单及与官方协议是否完全一致。

## 2. 竞品拆解与真正瓶颈

1. **模型底座分两派**：VLA（#1 MolmoAct2、#2 WALL-OSS-0.5）与 WAM（#3 DreamZero、TabTabTab 的 FLUX 3 Action）。两者在快照中差距仅 1.8 个百分点（29.7% vs 27.9%），说明**底座并非唯一决定因素**；但 TabTabTab 也显示从零自研几乎不可行，必须在开源/可微调强底座上做数据与系统。
2. **长程步骤与完成检测是最大杠杆**：32 任务多为多步链条（拿取—移动—插/放/折叠/拉链等），端到端 VLA 的弱点是子任务边界与错误恢复；TabTabTab 证明子任务 prompt 能从 0% 拉到有效进度，且完成检测可从 17% 到 90% `[S11]`。这指向**价值对齐 / 显式进度状态**，不是单纯换更大主干。
3. **步骤分是第二战场**：成功率不到 30%，但 TabTabTab 的 52.1 进度分说明大量评测价值在「做对一部分」；未完成任务的可用动作、早停/重试/放弃策略都能改变步骤分。`found34` 的无视觉方案正是极端押注步骤分的案例，但其百分位分段暴露出标注不可靠 `[S12]`。
4. **安全与人为干扰是低竞争高差异面**：五类泛化明确包含人为干扰 `[S1][S16]`，而当前头部方案公开材料几乎都围绕任务成功率与推理延迟，未见系统化人机安全层；在 <30% 成功率阶段，**避免撞人/夹人、被干扰后能暂停与恢复**既对应「安全对齐」灵感词，也可能直接保住评测分。
5. **工程与预算约束决定可行性**：TabTabTab 用 8 卡 H100 训练 21 天、每路 2×H20 跑 FLUX 3 Action，总成本约 $6,700（spot）`[S11]`；DreamZero 14B WAM 推理资源高 `[S15]`。因此独立团队不宜把主赌注放在从零训练 WAM，而应在**开放 VLA 微调 + 轻量价值/安全外环 + 严格接口**上拿确定性收益，WAM 作为 P2 探索。
6. **数据标签与评测对齐是隐形坑**：数据集无显式稠密 value/progress 标签，命名与 prompt 存在差异，相机/归一化/动作 chunk 的工程细节能直接决定 0% 或可用 `[S9][S11][S12]`。这催生「接触事件驱动的进度标注」「任务名规范化」两个低成本底座创新。

## 3. 灵感词 → 创新方向映射

- **价值对齐**：把「平均成功率 + 步骤分」显式建模为分层价值，做进度/完成判定、候选动作重排、偏好微调与时间预算调度；核心是让策略知道「当前做到哪、还值不值得做、哪条动作 chunk 更接近目标」。
- **通用机器人**：面向 32 任务单一模型，做接触事件驱动的跨任务进度标注、任务本体/原语规范化、检索增强的 demo memory，以及在 WAM/VLA 上挂价值头；核心是跨任务、跨物体、跨背景共享技能与记忆。
- **安全对齐**：做多视角人机安全屏蔽（HASS）与校准弃权/恢复，显式处理人为干扰、OOD 与动作安全约束；核心是「该停就停、该退就退、安全后能续」，与任务价值统一成一个带约束的决策问题。

## 4. 创新点清单（第 1 轮精简版）

| 编号 | 名称 | 灵感词 | 优先级 | 一句话假设 | 核心指标 |
|---|---|---|---|---|---|
| N1 | **VAO：价值对齐分层主控（Value-Aligned Orchestrator）** | 价值对齐 / 通用机器人 | P0 | 用「子任务 prompt + 接触/夹爪事件完成判定 + rubric 价值 + 单集时间预算调度（前期记录 180s，待复核）」取代纯 LLM 监控，提升整体进度分并降低不可恢复错误 | 任务成功率、步骤分、完成检测 P/R/F1、平均干预次数 |
| N2 | **接触事件驱动的进度/价值标注管线（Contact-Grounded Value Labels）** | 价值对齐 / 通用机器人 | P0 | 用夹爪开合、末端位姿/速度、动作突变与视觉差分替代百分位分段，生成可靠 subtask 边界与稠密 progress/value 标签 | 分段与人工一致性、下游 value head 校准误差 |
| N3 | **Rubric Value Head + 候选动作重排（VA-Rerank）** | 价值对齐 | P1 | 在关键帧对 K 个候选 chunk 用轻量价值/安全头重排，优先选更接近目标且更安全的 chunk；K 小、确定性、只作外环 | 成功率/步骤分增益、p95 延迟、候选胜率 |
| N4 | **价值对齐的偏好微调（VA-Preference Tuning）** | 价值对齐 | P1 | 用演示构造「正确 vs 扰动/错序/不安全」段级偏好对，做 DPO/GRPO/LoRA，把步骤分与安全代价写进策略 | 离线偏好准确率、闭环成功率、遗忘/保守化程度 |
| N5 | **HASS：人机安全屏蔽（Human-Aware Safety Shield）** | 安全对齐 | P0 | 4 路相机人/手入侵检测 + 本体/夹爪异常 + 校准安全 critic，覆盖 pause/yield/retreat/hold/resume，专打人为干扰与安全失败 | 碰撞/夹人次数、反应时延、误停率、恢复成功率、任务分变化 |
| N6 | **VA-WAM：价值对齐世界动作模型** | 价值对齐 / 通用机器人 | P2 | 在 WAM 上挂 progress/value 与 safety cost 头，用未来 rollout 做价值/安全选择；可再蒸馏回 VLA | 同算力下成功率/步骤分、推理延迟、rollout 价值相关性 |
| N7 | **RAG-VLA：演示记忆检索增强** | 通用机器人 | P1 | 从 33k 演示检索任务/子任务最近的视觉关键帧、抓取位姿与动作 chunk，给未见物体/背景/位置提供非参数记忆 | 未见物体/背景成功率、检索命中率、端到端延迟 |
| N8 | **跨任务规范化与原语分解（Canonical Task/Primitive Schema）** | 通用机器人 | P0 | 统一 32 任务名的官方/数据集/prompt 别名，建立共享原语与对象中心子任务 JSON，消除 prompt 与评测错配 | 任务名映射覆盖率、prompt 鲁棒性、集成冒烟通过率 |
| N9 | **提交接口加固与确定性运行时（Submission Hardening）** | 通用机器人 / 安全对齐 | P0 | 以 conformance tests、状态隔离、双 token/shape/dtype 校验、deadman switch、延迟 SLO、预热与降级，消除「模型没错但集成拿 0 分」 | 契约测试通过率、p95 延迟、连续 episode 状态泄漏率 |

> 清单维护规则：第 1 轮保留 9 项；后续每轮优先合并重复项（例如 N2 可并入 N1/N3 的数据底座、N8 与 N9 可合并为集成层），只保留能被离线/闭环实验证伪的假设，并新增有检索证据的条目。

## 5. 本轮取舍（为什么先做这些）

- **选 P0 的理由**：N9 防止集成归零；N8 消除任务名/prompt 错配；N2 是 N1/N3/N4/N6 的标签底座；N1 直接攻击 TabTabTab 已公开证实的步骤完成检测瓶颈；N5 对应五类泛化中竞争最弱的人为干扰且可包裹任意底座。这五项不依赖昂贵大模型重训，投入产出比最高。
- **暂缓重训 WAM（N6 放 P2）**：11 个基点的榜首优势并不支持从零训练 14B 级 WAM；TabTabTab 的 21 天 8×H100 也说明训练与推理预算风险高。先用开源 VLA + VAO/HASS 拿到可测增益，若后续获得开源 WAM 权重与充足显卡，再把 N6 作为「价值头 + rollout 选择」增量。
- **不押注无视觉捷径**：`found34` 证明步骤分存在，但其审计问题（未学 close、零 hold、尺度失配、百分位分段）说明纯本体记忆无法泛化到五类扰动，且会牺牲上限；只把其「保步骤分」思想纳入 VAO 的放弃/保底策略。
- **不先做纯 DPO 大改（N4 放 P1）**：在 33k 干净演示上合成偏好对存在分布偏差与遗忘风险；应先有 N2 的可靠段标签与 N1 的在线验证，再做小学习率偏好微调，并保留冻结底座的 fallback。
- **价值对齐不是「加一个 LLM 看视频」**：TabTabTab 的 LLM orchestrator 已显示下一步命名 93.7% 准确但完成检测弱 `[S11]`，因此 N1 的主判定优先用物理/接触事件与本体信号，VLM 只作二级确认和语义恢复；这样也控延迟。

## 6. 本轮可证伪假设

- H1：在相同冻结 VLA 底座上，加入 N1+N2 后，离线子任务完成检测 F1 显著高于 LLM-only 监控，且闭环步骤分提升 ≥ 3–5 个点（小样本先导）。
- H2：N5 在人为干扰子集上降低碰撞/夹人事件 ≥ 50%，同时总任务分下降不超过 2 个点（误停代价可控）。
- H3：N8+N9 使 32 任务冒烟测试通过率达到 100%，消除任务名/prompt 与 reset/token 类集成失败。
- H4：N3 在 K≤4 时以 p95 延迟增加 <300ms 换取关键抓取/放置子任务成功率提升，否则剪掉。
- H5：N7 对未见物体/背景子集的增益大于对已见任务的增益，否则说明只是记忆过拟合。

## 7. 本轮最值得押注

**当前最值得押注的创新点是「安全对齐的分层主控（VAO + HASS）」**：用接触事件驱动的价值/完成判定在单集时间预算内（前期记录 180s，待复核）最大化成功率与步骤分，同时以多视角人机安全屏蔽兜住人为干扰与 OOD 场景；它直击公开证据中的主瓶颈、可在接口层落地、不依赖重训超大模型。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot 世界挑战赛 · 第 1 轮产物：事实核查、头部方案拆解与创新点清单

> 对应想法区 N1-N9。检索日期：**2026-12-27**。本产物区原为无关旧项目 GFA-FedDHAS 2.4，本轮整体覆盖。外部信息均按下表编号标注；未能读取正文或仅来自搜索索引的信息标为「快照/待复核」，不作为官方规则定论。

## 0. 来源、检索日期与访问说明

| 编号 | 来源链接 | 用途与访问情况（检索日期均为 2026-12-27） |
|---|---|---|
| S1 | https://unibot.unitree.com/ | 官网首页；赛事愿景、单模型多任务泛化、双指标、榜单入口。直接 curl 受 EdgeOne 限制；搜索索引摘录与页面渲染可见「Coming Soon」。 |
| S2 | https://unibot.unitree.com/challenges.html | 挑战页；32 任务、32,000 演示、169 小时、规则/数据集链接。 |
| S3 | https://unibot.unitree.com/leaderboard.html | 排行榜；未登录渲染为「即将发布 Coming Soon」；**搜索索引快照**可见前 4 行（第 4 行截断）。完整榜单与步骤分未取得。 |
| S4 | https://unibot.unitree.com/runs.html | 运行记录页；当前同样显示「Coming Soon」，无逐 run 数据。 |
| S5 | https://unibot.unitree.com/details.html?model=MolmoAct2&user=DexHacker | 通过 `r.jina.ai` 渲染可读；确认 #1 的模型/用户参数，并列出 32 个任务英文名；评测视频为占位文本，无分数。 |
| S6 | https://unibot.unitree.com/details.html?model=WALL-OSS-0.5&user=Generalist%20Robotics | 搜索索引可见；确认 #2 的模型/用户参数，正文未展开逐任务分数。 |
| S7 | https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh | 官方中文规则（挑战页链接）；抓取仅 JS 壳，无正文。 |
| S8 | https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh | 官方英文规则（挑战页链接）；同样仅 JS 壳，无正文。 |
| S9 | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset | 官方 HF 数据集集合；32 个 G1_Dex1 任务 repo，LeRobot 格式。 |
| S10 | https://github.com/unitreerobotics/unibot_submission | 官方提交模板；`PolicyService`、metadata、action chunk、reset、token、websocket+msgpack、多端口隔离；社区 PR #1 为 conformance tests（https://github.com/unitreerobotics/unibot_submission/pull/1）。 |
| S11 | https://tabtabtab.ai/blog/unibot-challenge | TabTabTab 参赛复盘（2026-12-18）：自报 31.6%/52.1、FLUX 3 Action + Qwen3.5-9B LoRA orchestrator、训练/推理成本、subtask prompt 与完成检测瓶颈。**自报成绩，非官方榜单快照**。 |
| S12 | https://huggingface.co/palontologist/found34-muscle-memory 与 https://github.com/palontologist/unibot-muscle-memory | 800,513 参数无视觉 muscle-memory 模型卡与代码；自认成功率近零、审计出的分段/标签/尺度问题。 |
| S13 | https://kineticblocks.com/open-data/unitree-unibot-v1-challenge | 数据集第三方汇总：33,276 episodes、约 25GB/repo、LeRobot v3.0+AV1、Dex1、Apache-2.0；与官方 32,000/169h 口径有差异。 |
| S14 | https://allenai.org/blog/molmoact2 与 https://github.com/allenai/molmoact2 | MolmoAct2 公开架构说明：Molmo2-ER 具身推理 VLM 主干 + flow-matching 连续动作专家、逐层 KV 条件；用于解释 #1 模型家族，不代表 DexHacker 具体训练配方。 |
| S15 | https://dreamzero0.github.io/ 与 https://arxiv.org/abs/2602.15922 | DreamZero 公开资料：14B 级 Wan2.1-I2V-14B 视频扩散 WAM，联合预测视频与动作，宣称 7Hz 闭环；用于解释 #3 模型家族。 |
| S16 | https://finance.sina.com.cn/tech/it/2026-07-10/doc-inihinfx8458209.shtml ；https://tech.ifeng.com/c/8ueO0H1KMK7 ；https://post.smzdm.com/p/aom7nmp7 ；https://www.zhizaozx.cn/articles/2qv-unitree-unibot-physical-ai-world-challenge.html ；https://ai.zol.com.cn/1213/12132097.html | 2026-07-10 赛事发布媒体交叉报道：32 任务、32,000 演示、169h、五类泛化、平均成功率+步骤分；其中 smzdm 转述「禁止逐任务单独调优后拼接」，需以规则原文复核。 |
| S17 | https://research.nvidia.com/labs/srl/projects/robolab/leaderboard.html | 搜索索引摘录的 RoboLab 榜单数据（不同评测协议）：DreamZero 约 14B、160GB VRAM、2.41s 推理；仅用于量级参考。 |

**本产物的事实强度标记**：
- 「官方确认」：官网/提交模板/数据集集合可直接核对。
- 「搜索快照」：仅由搜索引擎索引的页面摘录看到，实时页面未登录不可见（尤其 S3 排行榜）。
- 「自报/第三方」：TabTabTab、found34、Kinetic Blocks、媒体转述。
- 「待复核」：Feishu 规则正文细节、榜单完整行与步骤分、评测 prompt 的任务名映射、外部模型/数据许可。

## 1. 赛事事实核查

### 1.1 赛制与评分

- **平台与目标**：Unitree G1 人形机器人 + Dex1 末端执行器，真实桌面操作；考察单一模型的多任务、真实世界泛化能力 `[S1][S2][S13]`。
- **规模**：32 项任务；官方口径 32,000 条演示、169 小时 `[S2][S16]`；第三方派生口径 33,276 episodes、约 160+ 小时 `[S13]`。两者不矛盾但需统一口径。
- **五类泛化**：位置变化、干扰物存在、桌面背景差异、未见物品、人为干扰 `[S1][S16]`。
- **评分**：平均成功率 + 平均步骤分 `[S1][S16]`；榜单说明称按两者综合排序，具体优先级/tie-break/步骤分定义在 Feishu 规则 `[S7][S8]`，本轮未读到正文。
- **待复核协议**：前期检索记录显示「每任务 10 次、单次 180 秒」，但 Feishu 正文不可读，因此不作为已核实事实；负责人应在参赛前从官方规则/评测端确认次数、超时、并发、重启、网络时延与动作频率限制。
- **单一模型限制**：官网强调 single-model multi-task general performance `[S1]`；媒体转述称禁止逐任务单独调优后组合 `[S16]`；规则原文待复核。
- **阶段状态**：赛事于 2026-07-10 发布 `[S16]`；TabTabTab 称 2026-10-23 在杭州现场评分 `[S11]`；榜单页在 2026-12-27 登录外仍显示 Coming Soon，但搜索索引已有成绩行 `[S3]`，说明公开可见性/登录状态可能影响读取，不影响参赛者在评测端的结果。

### 1.2 32 项任务（以详情页 S5 的英文展示名为准）

1. Hang the Cup
2. Fruit Basket Collection
3. Pack the Doll
4. Fruit Sorting
5. Disconnect Ethernet
6. Color Arrangement
7. Place Photo Frames
8. Organize Bookshelf
9. Toolbox Storage
10. Plug Charger
11. Pick Out Battery
12. Unlock
13. Arrange Test Tubes
14. Open Pill Bottle
15. Organize Tools
16. Fold Towel
17. Organize Stationery
18. Pack Bag
19. Zip Up
20. Paper Cup Stacking
21. Clear Plates
22. Spell robot
23. Store Racket
24. Conveyor Food Sorting
25. Stack Cups
26. Plug In Ethernet
27. Stack Bowls
28. Store Earphones
29. Pack Phone
30. Remove Pinned Note
31. Organize Pencil Case
32. Syringe Water Transfer

**命名差异（重要工程点）**：HF 数据集 repo 名为 HangCup、FruitCollection、PourOutMedicine、StorePaddle、ArrangePlates、ConveyorSorting、PlacePhotoFrame 等 `[S9]`，与详情页展示名不完全一致；例如详情页有 `Open Pill Bottle` / `Store Racket` / `Clear Plates`，数据集 repo 对应常见名为 `PourOutMedicine` / `StorePaddle` / `ArrangePlates`（映射需以官方评测 prompt 为准）。这直接支撑 N8。

### 1.3 数据集与提交接口

- **数据**：32 个任务各一个 HF repo；派生统计显示单 repo 平均约 25GB、LeRobot v3.0 + AV1、Dex1、Apache-2.0 `[S13]`；包含多视角相机（头部/腕部）、关节状态、末端位姿与动作流 `[S9][S13]`。AV1 需要支持 AV1 的解码器。
- **可复现缺口**：官方数据以人类遥操作成功演示为主，未附带显式 subtask 边界、稠密 value/progress 标签或人为干扰负样本；需要自行构造（见 N2/N5）。
- **提交接口**（`unibot_submission` README `[S10]`）：
  - `PolicyService`：`metadata` 属性声明观测键、控制空间、图像缩放、时序堆叠、action chunk 长度、token 等；`get_action(obs)` 返回动作 chunk；`reset()` 在每个 episode 开始时清理状态。
  - 通信：websocket + msgpack/NumPy，多端口并行评测；要求不同端口/进程状态隔离。
  - 认证：token 同时出现在 `metadata.token` 与每步返回的 `meta.token`。
  - 验收缺口：社区 PR #1 专门增加 conformance tests，动机是真实集成故障 `[S10]`；这支撑 N9 的高优先级。
- **评测侧风险**：接口文档与示例是「最低契约（minimal contract）」，不是完整运行时；归一化、相机预处理、chunk 执行长度、超时/重试、内存与并发隔离都可能造成非模型原因的 0 分 `[S10][S11]`。

### 1.4 排行榜可见性、快照与解读

- **实时页**：`leaderboard.html`、`runs.html` 直接抓取受 EdgeOne 拦截；`r.jina.ai` 渲染显示「即将发布 Coming Soon」`[S3][S4]`。
- **搜索索引快照**（2026-12-27 检索）：
  1. MolmoAct/DexHacker — **29.7%**
  2. WALLOSS/Generalist Robotics — **28.5%**
  3. DreamZero/World Model Lab — **27.9%**
  4. `spirit/...` — 仅露出开头，后续截断
- **身份交叉核对**：详情 URL 的 query 参数为 `model=MolmoAct2&user=DexHacker` `[S5]` 与 `model=WALL-OSS-0.5&user=Generalist Robotics` `[S6]`；排行榜展示名可能有缩写（MolmoAct vs MolmoAct2、WALLOSS vs WALL-OSS-0.5），以官方页面为准。
- **可确认前提**：快照前 3 名成功率均 <30%，与「榜首成功率也不到 30%」一致；**步骤分未在快照中显示**，不能假设榜首步骤分排序，也不能把步骤分与成功率简单相加。
- **TabTabTab 信号**：其博客自报平均成功率 31.6%、进度分 52.1、19/32 任务成功 `[S11]`。若严格按成功率，该自报值高于快照 #1 的 29.7%，但它描述的是 2026-10-23 杭州现场 8 机单次/任务的展示/评分，且不在可访问的官方榜单快照中；**不能据此重排官方榜单**，只能作为技术路线与指标量级的强参考。

### 1.5 规则与信息待复核清单

1. Feishu 规则正文：每任务评测次数、单次超时、并发模型数、是否允许重试/热切换、步骤分公式、人为干扰如何注入。
2. 排行榜实时行、步骤分、是否按 `成功率>` 或加权综合排序、tie-break。
3. 评测 prompt 的精确任务 ID/字符串；详情页英文名、HF repo 名与评测端名称的映射。
4. 外部模型/数据/工具的许可与允许范围：是否可使用公开预训练权重（MolmoAct2/WALL-OSS/DreamZero/FLUX 等）、是否允许额外外部数据、在线 API 是否允许。
5. 控制空间与频率：joint/EE 动作维度、归一化、最大速度/力限制、动作 chunk 执行机制、状态观测频率。
6. 数据规模/时长口径差异：32,000/169h（官方）vs 33,276 episodes（第三方派生）。

## 2. 头部方案拆解与共性瓶颈

### 2.1 #1 MolmoAct2 / DexHacker（快照 29.7%）

- **公开模型家族**：MolmoAct2 是开放的动作推理 VLA，主干为 Molmo2-ER 具身推理 VLM，通过逐层 KV 条件连接到 flow-matching 连续动作专家；官方开源权重、代码与数据 `[S14]`。这解释了其可迁移性：强语义/空间 grounding + 连续动作生成。
- **榜单观测**：快照第 1，29.7%；详情页模型参数为 MolmoAct2、用户 DexHacker `[S5]`。
- **可借鉴**：开放底座 + 32 任务微调是当前最现实的强基线；对空间关系、物体语义和长指令理解有优势；需要重点补足的是长程子任务状态、完成判定与安全/人为干扰处理。
- **未知**：团队具体微调数据配方、是否使用 RL、动作 chunk 与相机融合细节、推理硬件；不能从模型卡推断其提交实现。

### 2.2 #2 WALLOSS / Generalist Robotics（快照 28.5%）

- **身份**：搜索快照显示 WALLOSS/Generalist Robotics；详情 URL 为 `WALL-OSS-0.5` / `Generalist Robotics` `[S6]`，说明是 WALL-OSS 系列 0.5 版本 VLA 的微调/适配。
- **可借鉴**：与 #1 仅差 1.2 个百分点，说明 VLA 路线在 UniBot 这种 32 任务桌面操作上仍非常强；模型体量/成本可能更友好（0.5 系列）；具体架构与数据配方本轮未取得可靠公开材料，保持观察。
- **风险**：未公开配方不可复制，只能作为基线对照；其步骤分与逐任务分布不可见。

### 2.3 #3 DreamZero / World Model Lab（快照 27.9%）

- **公开模型家族**：DreamZero 是 World Action Model（WAM），基于 Wan2.1-I2V-14B 视频扩散主干，联合预测未来视频状态与动作；论文强调新任务/新环境泛化与实时控制 `[S15]`。公开 RoboLab 榜单记录其约 14B、160GB VRAM、2.41s 推理（不同协议，仅作量级参考）`[S17]`。
- **榜单观测**：快照第 3，27.9%，与 VLA 头部差距仅 1.8 个百分点，说明 WAM 路线在高难泛化上可能更强，但受到推理延迟/算力/数据成本约束。
- **可借鉴**：视频预测提供密集未来监督，对未见物体和物理动力学有潜力；TabTabTab 用 FLUX 3 Action 走通 WAM 路线也佐证此点 `[S11]`。
- **风险**：14B 级推理对单卡/多端口评测极不友好；训练需要大 GPU 集群；若没有充足算力，应优先做价值头/选择器或蒸馏，而非端到端训练（见 N6，P2）。

### 2.4 TabTabTab（自报 31.6% / 52.1，非官方快照）

TabTabTab 复盘是当前最有信息量的技术材料 `[S11]`：

- **架构**：旗舰 `FLUX 3 Action`（World Action Model）在 32 任务上微调；外层 `Qwen3.5-9B` LoRA orchestrator 每 16 ticks（约 0.5s）调用一次，生成下一步子任务 prompt/决策。
- **训练**：约 1,830 万帧/667GB；相对均匀采样用 sqrt 采样平衡任务（最大/最小 epoch 差 2.6×）；128k 计划步数、提交 81k checkpoint、global batch 256、14.3s/step；峰值 LR 持续到 107,520 步后 20,480 步 cooldown；8×H100 约 21 天、跨 4 台机器 3 次迁移、伦敦 spot 约 $6,700。推理每 lane 2×H20 跑 policy + 1×H20 跑 orchestrator（8 lanes = 24 GPU），端到端约 1s/policy 调用。
- **最关键的发现**：
  1. **subtask prompt 比整任务 prompt 强得多**：整任务 prompt 在 32 任务可到 0% 成功率；子任务 prompt 下任务进度可达约 0.76（其特定实验口径）。
  2. **完成检测是 orchestrator 瓶颈**：下一步命名准确率 93.7%，但判断步骤是否完成/切换的准确率可从 17% 提升到 90%，是主要收益点。
  3. **动作 chunk 执行长度很关键**；绝对/相对动作差异较小；joint vs hand 取决于预训练；归一化关键；仿真数据在仿真有效但真实不迁移。
  4. **工程与环境**：真机加 WeightedMovingFilter (0.4,0.3,0.2,0.1) 平滑与 IK penalty；policy dither；相机差异、道具变化、紧延迟都造成显著影响。
- **对创新的启示**：N1（接触事件驱动的完成判定/价值编排）直接对症；N8（任务名/prompt 规范化）和 N9（接口/延迟）是低成本底座；N5（安全屏蔽）补足其未见的人为干扰面。

### 2.5 found34-muscle-memory（极端步骤分对照）

- 800,513 参数、1 个 transformer block 循环 4 次；输入 12 个 hash 语言 token + 4 帧堆叠本体（16 维）；输出 8×16 chunk + 标量 confidence gate；仅关节控制、无视觉、CPU 3-5ms、确定性 `[S12]`。
- 自认成功率近零，目标是用确定性低成本行为拿部分步骤分。
- 审计问题：仅训练 17/32 任务；10 个任务未见过 close 命令；3 个任务零 hold；6 处宽度尺度失配；9 个 phase-split 标签差；13 个非视觉 phase engrams；百分位分段而非接触事件导致子任务标签不可靠 `[S12]`。
- **启示**：步骤分确实有可拿空间，但没有视觉的纯本体记忆无法应对五类泛化；其最大教训是**分段/标注必须绑定物理事件**（N2 的直接证据）。

### 2.6 共性瓶颈归纳

| 瓶颈 | 证据 | 对应创新 |
|---|---|---|
| 长程子任务状态与步骤完成检测弱 | TabTabTab：整任务 prompt 0%、完成检测 17%→90% `[S11]`；found34 分段错误 `[S12]` | N1、N2 |
| 成功率 <30%，步骤分价值未充分挖掘 | 排行榜快照前 3：29.7/28.5/27.9 `[S3]`；TabTabTab 52.1 进度 `[S11]` | N1、N3、N4 |
| 未见物体/背景/位置泛化不足 | 五类泛化官方设定 `[S1][S16]`；TabTabTab 相机差异/道具变化 `[S11]` | N7、N8 |
| 人为干扰与安全对齐缺位 | 五类泛化含人为干扰 `[S1][S16]`；头部公开材料几乎只谈成功率 | N5 |
| 任务名/prompt/接口集成风险 | 详情页 vs 数据集命名差异 `[S5][S9]`；PR #1 conformance tests `[S10]`；TabTabTab 初期 setup bug 导致 0% `[S11]` | N8、N9 |
| WAM 算力/延迟门槛高 | DreamZero 14B/160GB/2.41s 量级 `[S15][S17]`；TabTabTab 8×H100 21 天、每 lane 3×H20 `[S11]` | N6（P2），优先 VLA+外环 |
| 数据标签匮乏与口径差异 | 无官方稠密 value 标签；官方 32k vs 派生 33,276 `[S2][S13][S12]` | N2、N8 |

## 3. 创新点总览（第 1 轮，共 9 项）

| 编号 | 创新点 | 灵感词 | 优先级 | 研究问题 | 最小可证伪指标 | 依赖 |
|---|---|---|---|---|---|---|
| N1 | VAO 价值对齐分层主控 | 价值对齐/通用 | P0 | 子任务 prompt + 物理完成判定 + 预算调度能否显著提升步骤分与成功率？ | offline 完成检测 F1、闭环步骤分、平均子任务数 | N2、N8、N9 |
| N2 | 接触事件驱动的进度/价值标注 | 价值对齐/通用 | P0 | 物理事件能否生成比百分位更可靠的 subtask/progress/value 标签？ | 边界 F1、人工一致率、value 校准误差 | 数据、S9、S12 |
| N3 | Rubric Value Head + 候选重排 | 价值对齐 | P1 | 关键帧 best-of-K 价值/安全重排是否值得延迟成本？ | 成功率/步骤分增益 vs p95 延迟 | N2、N1 |
| N4 | 价值对齐偏好微调 | 价值对齐 | P1 | 段级合成偏好能否让 VLA 更符合步骤分与安全约束？ | 离线偏好准确率、闭环增益、遗忘率 | N2、N3、算力 |
| N5 | HASS 人机安全屏蔽 | 安全对齐 | P0 | 多视角 + 本体安全状态机能否降低碰撞并保住任务分？ | 碰撞/夹人、反应时延、误停率、恢复成功 | S10、S11、S17 |
| N6 | VA-WAM 价值对齐世界动作模型 | 价值对齐/通用 | P2 | WAM 加价值/安全头是否优于纯 WAM 或蒸馏到 VLA？ | 同算力成功率/步骤分、延迟、价值相关性 | S15、大算力 |
| N7 | RAG-VLA 演示记忆检索 | 通用机器人 | P1 | 检索 33k 演示的视觉/动作记忆能否提升未见物体/背景？ | 未见轴增益、检索命中率、p95 延迟 | S9、N2、N8 |
| N8 | 任务本体与共享原语规范化 | 通用机器人 | P0 | 统一命名/子任务/原语能否消除 prompt 与集成错配？ | 映射覆盖率、prompt 鲁棒性、冒烟通过率 | S5、S9、S10 |
| N9 | 提交接口加固与确定性运行时 | 通用/安全 | P0 | 运行时加固能否避免「模型可用但集成 0 分」？ | 契约测试、p95 延迟、状态泄漏率、恢复成功 | S10、S11 |

## 4. 创新点详细卡片

### N1 VAO：价值对齐分层主控（Value-Aligned Orchestrator）

- **动机**：32 项任务多为 3-10+ 步的长程链条；当前快照榜首仅 29.7% `[S3]`，但任务进度/步骤分有明显空间 `[S11]`。TabTabTab 公开证据显示整任务 prompt 可到 0% 成功率而子任务 prompt 有效，且完成检测从 17% 提到 90% 是主要收益点 `[S11]`；found34 的失败也来自子任务分段/状态缺失 `[S12]`。因此需要一个显式的、物理可验证的价值/状态主控，而不是单纯端到端 VLA。
- **与现有方案的差异**：
  - 对比端到端 VLA（MolmoAct2/WALL-OSS）：VAO 不改变底座动作生成，只在外层维护「当前子任务—值—预算—恢复」状态，把长程信用分配显式化；可包裹任意底座。
  - 对比 DreamZero/FLUX 3 Action WAM：不依赖大视频扩散模型；以物理事件和轻量价值头做状态推进，成本低，能处理部分失败与重试。
  - 对比 TabTabTab 的 Qwen orchestrator：以接触/夹爪/位姿事件为主判定，VLM 仅作二级确认与语义恢复；显式加入单集时间预算（前期记录 180s，规则待复核）、rubric 价值与安全约束；目标是把完成检测从「LLM 看视频」升级为「物理谓词 + 价值校准」。
- **技术可行性**：高。可在 `PolicyService` 包装层实现，无需重训基础模型；先用规则/状态机 + 轻量分类器（MLP/GRU/小 VLM）即可；可逐任务灰度上线。主要难点是每个任务的子任务模板与完成谓词设计，需人工+数据驱动，但 32 个任务规模可控。
- **所需资源**：
  - 数据：33k 演示经 N2 分段得到的 subtask 边界/标签；32 个任务的子任务模板与对象列表；约 50-100 条真实失败/恢复轨迹用于调阈值。
  - 算力：1 张小 GPU（或 CPU 量化）跑轻量 VLM/事件检测；策略底座推理不变；需 profiling 保证 orchestrator 增量延迟 ≤0.5s/次，p95 总延迟满足评测；若用在线 LLM 需评估网络时延与规则允许性。
  - 接口：`get_action(obs)` 外环；`reset()` 清空 episode 状态；观测键/图像 resize 与 policy 预处理一致；token 处理；动作 chunk 输出必须遵守 metadata 声明；超时/异常时返回安全保持/保守 chunk。
- **落地步骤**：
  1. 用 N8 规范化 32 任务与子任务 JSON；为每类任务定义 2-6 个可观察完成谓词（夹爪开合、EE 位姿相对阈值、目标物体位移/放置区、插头/拉链/瓶盖等状态）。
  2. 用 N2 在离线演示上自动生成伪标签并抽检，建立事件序列与进度估计器。
  3. 冻结底座 VLA，在离线回放/仿真或真机小样本上比较「整任务 prompt vs 子任务 prompt」；固定 chunk 执行长度与相机预处理。
  4. 上线在线 VAO：`进度→完成/重试/切换/放弃`；引入期望收益 = 成功概率 × 剩余价值 / 预计耗时；截止预算前进入保步骤分策略（具体超时以官方规则为准，优雅收尾/保持已放置状态）。
  5. A/B 消融（底座、+VAO、+VAO+N2、+VLM 确认），报告逐任务与五类泛化轴结果。
  6. 失败挖掘：记录失败恢复、重试次数、误切换，迭代谓词与阈值；把成功轨迹回灌 N2/N7。
- **风险与缓解**：
  - VLM 延迟/幻觉 → 物理谓词优先、VLM 降级为确认；全链路 p95 预算硬门槛。
  - 谓词误判导致过早切换/重复操作 → 置信度阈值 + 视觉差分/接触一致性 + 回退到当前子任务；对关键放置类任务使用更严格多帧确认。
  - 子任务模板与真实泛化不匹配 → 模板只作为提示与粗略状态，允许 VLM 提出新子任务但需经过允许集合与安全校验。
  - prompt 过拟合到演示措辞 → 别名/鲁棒性测试（N8）；保留原任务 prompt 作为 fallback。
  - 预算误判导致提前放弃 → 仅在低价值/不可恢复且时间不足时放弃；优先保住已完成步骤与安全状态。

### N2 接触事件驱动的进度/价值标注管线（Contact-Grounded Value Labels）

- **动机**：官方数据没有稠密 value/progress 标签，而 N1/N3/N4/N6 都需要；found34 使用「轨迹百分位分段」已暴露严重标签错误（任务未见 close、零 hold、尺度失配等）`[S12]`；TabTabTab 也指出完成检测是主要瓶颈 `[S11]`。因此高质量的事件级标注是最高性价比底座。
- **与现有方案的差异**：
  - 不用轨迹长度百分位或固定帧数分段；改用物理事件：夹爪开/合/夹持宽度变化、EE 速度/加速度/停留、动作突变、目标物体视觉位移/放置、可选电流/力矩代理。
  - 输出的不是单一 phase id，而是 `(event_type, start/end, object, subtask, progress, quality)`；支持同一演示多种切分假设与不确定性。
  - 面向价值对齐：每个子任务边界给出 progress 增量，可用于训练 value head、完成检测器、候选重排与偏好对。
- **技术可行性**：高。LeRobot 数据可直接离线读取；夹爪命令/状态、EE pose、关节状态与动作均可用；视觉差分用于验证抓取/放置/插入；初期用规则+DTW/HMM，必要时用 VLM 离线复核。无强制力传感器，需用夹爪宽度/闭合速度/位姿停滞等代理，并明确置信度。
- **所需资源**：
  - 数据：32 个 repo（约 25GB/repo）或抽样帧；全量元数据/本体信号可先下载；视频解码需要 AV1；每任务 20-50 条人工抽检（合计约 640-1600 条）。
  - 算力：CPU 多核处理 parquet/元数据；1 张 GPU 用于抽帧/视觉特征/VLM 离线抽查（可选）；无需训练大模型。
  - 接口：离线管线输出 Parquet/JSON（episode_id、frame、event、subtask、progress、confidence、quality_flags）；在线事件检测器需在 `get_action` 频率内运行（轻量）。
- **落地步骤**：
  1. 读取 LeRobot v3 schema，确认字段、频率、动作维度、夹爪/EE 表示（需核对评测端控制空间）。
  2. 规则检测基础事件：夹爪开合、稳定夹持、释放、EE 停止/移动、物体消失/出现/位置变化；用平滑与滞回避免抖动。
  3. 按任务模板对齐子任务序列，用 DTW/HMM 处理速度差异；对缺失事件/多物体交互标记歧义。
  4. 生成稠密 progress 标签（子任务内归一化）与 episode 质量分数（成功/失败、无效段、异常中断）。
  5. 分层抽检与一致性统计；对 found34 类似错误做专项审计（close/hold/尺度）。
  6. 发布数据集卡与可视化工具，供 N1/N3/N4/N6 共享；预留版本号避免训练/评测泄漏。
- **风险与缓解**：
  - 无真实力/触觉 → 使用多信号代理与置信度；不把单帧夹爪闭合等同于成功抓取，需视觉验证物体随动。
  - 标注规则在任务间不一致 → 统一事件本体 + 每任务模板评审；评审失败退回人工/放宽标签。
  - 长尾演示/遥操作抖动 → 平滑、滞回、最小持续时间；人工抽检边界。
  - 数据泄漏：测试集/阈值调参分离；hold-out 未见物体与背景轴。
- **备注**：该管线可先在 3 个代表任务（如 Hang the Cup、Fold Towel、Zip Up）验证，再扩到 32 任务；不要一开始全量人工标注。

### N3 Rubric Value Head + 候选动作重排（VA-Rerank）

- **动机**：策略输出的单个 action chunk 可能选错抓取/放置/插入方向；在成功率不到 30% 阶段，关键帧选错代价极大 `[S3]`。价值对齐提供显式的「哪个候选更接近 rubric 成功」判别器；相比重训大模型，外环重排成本低、可解释、可回滚。
- **与现有方案的差异**：
  - 标准 VLA（MolmoAct2/WALL-OSS）输出单条 chunk；WAM（DreamZero/FLUX 3 Action）预测未来视频/动作但计算重 `[S11][S14][S15]`；VA-Rerank 仅在关键帧（接近抓取/放置/插入前）生成 K=2-4 个候选，用轻量 value/safety head 重排，不改变底座架构。
  - 候选来源：低噪声 level 的 flow matching 多采样、动作扰动、或同一观测的多次查询（确定性 seed 管理）；安全头直接拒绝高风险候选。
  - 与纯 best-of-N LLM 不同：value 头训练于 N2 的物理进度标签，且输出可校准、可通过离线数据验证；安全约束作为硬 mask。
- **技术可行性**：中等。需要在评测延迟预算内完成 K 次候选与轻量打分；候选多样性需验证（如果候选几乎相同则无收益）。可从离线状态回放与扰动演示中训练/评估 value 头，先在关键帧子集上线。
- **所需资源**：
  - 数据：N2 的 progress/event 标签；离线候选-价值对（成功/失败、扰动）；若底座采样不可控，则用动作 chunk 扰动生成。
  - 算力：value/safety 头（小型 MLP/GRU/Transformer，单 GPU 或与 policy 共卡）；候选推理增加 K 倍策略计算，需用 batching 或只在关键帧触发；严格 profiling。
  - 接口：动作 chunk 形状/时间步需符合 `metadata`；返回 `meta` 可加诊断字段（不改变必需字段）；保证 token 与 `reset()`；延迟不得触发评测超时。
- **落地步骤**：
  1. 离线构建关键帧与候选集：正/负候选（正确 action chunk vs 时间错位/物体错配/扰动/提前闭爪等）。
  2. 训练 value head 预测剩余进度/成功概率与 safety cost；校准（温度缩放/分桶）并报告 ECE。
  3. 离线评估重排 top-1 提升与候选多样性；若 K 个候选无差异化，剪掉或改为其他候选生成方式。
  4. 在 N1 上仅对关键子任务启用 Rerank；设 p95 延迟阈值与降级开关（超时直接用原 chunk）。
  5. 在线 A/B 与逐任务报告；与 N4 二选一或顺序推进。
- **风险与缓解**：
  - 奖励 hacking（value 头偏好看起来接近但物理不可达的动作）→ 加入物理可行性/安全 mask、多模型集成、只作候选排序不做生成。
  - 延迟爆炸 → K≤4，关键帧触发，异步预取候选，超时回退；p95 硬门槛。
  - 候选分布偏移 → 在真实底座输出上微调 value 头；监控在线分布漂移（置信度/方差）。
  - 与规则/步骤分不一致 → 用 N1 的 rubric 权重训练目标，离线用真实步骤分校准。

### N4 价值对齐偏好微调（Value-Aligned Preference Tuning）

- **动机**：行为克隆对所有演示帧等权，模型不知道「让物体落入目标」「不要中途松开」「避免撞人手」在步骤分/安全上价值不同；而官方数据只有成功演示，缺少显式负样本 `[S9]`。可以合成段级偏好对，以低成本把步骤分与安全代价注入策略/适配器。
- **与现有方案的差异**：
  - 对比标准 flow matching/BC：引入段级偏好目标（正确子任务段 > 错序/漏步/无操作/不安全接近），可对动作专家做 LoRA-DPO，或对 orchestrator/value head 做偏好学习。
  - 对比端到端 RL：无需真机交互即可离线构造偏好；先避免高方差在线 RL；若后续有仿真/真机再引入 GRPO。
  - 偏好来源不仅是「成功/失败」，而是 N2 的物理事件链：漏掉 close、提前释放、错对象、顺序错误、靠近人手等都是硬负例。
- **技术可行性**：中等。需要底座可训练（LoRA/适配器），并控制记忆/算力；合成负例可能与真实失败分布有差距。建议先训练 value/orchestrator（N1/N3），再做小规模 VLA LoRA-DPO，保留冻结底座 fallback。
- **所需资源**：
  - 数据：33k 演示 + N2 事件标签；合成负例策略（删段、错序、扰动动作、提前开爪、错误目标）；约 5-10% hold-out 任务/场景做遗忘监控。
  - 算力：视底座而定；LoRA 1-8 张 24-80GB GPU（MolmoAct2/WALL-OSS 量级）；若全量微调需多卡 H100 级别；参考 TabTabTab 8×H100 21 天 `[S11]`，独立团队应限定 LoRA/短程。
  - 接口：训练后仍遵守同一 `PolicyService`；推理时可选候选/偏好；保留安全层优先级高于策略偏好；版本可回滚。
- **落地步骤**：
  1. 用 N2 生成段级正负样本；负例分难度（轻微扰动 vs 严重错序/不安全），避免全是简单负例。
  2. 离线评估偏好模型/策略的排序准确率与校准；检查对 32 任务逐任务影响，防止少数任务退化。
  3. 小规模 LoRA-DPO（或对 orchestrator 做 SFT/DPO）先跑，KL 约束到参考模型，监控输出分布/动作幅度。
  4. 与 N5 联动：安全相关偏好交给 HASS 硬约束，策略只学任务价值偏好；在线先 shadow/A/B。
  5. 报告各泛化轴、遗忘率、保守化指标（平均动作幅度、子任务耗时、放弃率）。
- **风险与缓解**：
  - 合成负例不真实 → 从真实失败/恢复轨迹（N1 线上日志）补充；逐步提升负例难度。
  - DPO 不稳定/遗忘 → 小学习率、KL 正则、混合原任务 BC loss、逐任务回归测试。
  - 过度保守降低步骤分 → 偏好目标加入进度项；安全只做硬约束而非全部惩罚；A/B 检查进度分。
  - 算力超支 → 先做 value/orchestrator 偏好（小模型），大模型微调仅在 N1/N3 验证后投入；设 kill criteria。

### N5 HASS：人机安全屏蔽（Human-Aware Safety Shield）

- **动机**：五类泛化明确包含人为干扰 `[S1][S16]`，真实工作空间中人手/身体可能进入、拿走物体、递物或阻挡；当前头部方案公开材料几乎只追成功率与速度，缺少显式的安全对齐。安全失败不仅危险，也会直接毁掉任务/评测；同时可作为 OOD 监测的保守兜底。
- **与现有方案的差异**：
  - 不是只做通用避障/急停：HASS 融合 4 路相机 + 本体（关节/EE 位姿）+ 夹爪状态 + 时序运动，区分「人靠近」「人伸手取物」「人挡路」「人递物」等场景，状态机决定 pause/yield/retreat/hold/resume。
  - 不是纯视觉碰撞检测：用校准安全 critic + 风险区（基于工作空间/相机几何）+ 动作安全投影（速度/加速度/工作空间限制）；阈值按误停/漏检代价校准（conformal/风险预算）。
  - 任务无关外环：可包裹 MolmoAct2/WALL-OSS/FLUX 3 Action 等任意底座；与 N1 共享进度/恢复状态；不像端到端模型把安全学习混在任务奖励里，可审计、可单独测试。
- **技术可行性**：高。输入已有多相机与本体状态 `[S9][S13]`；可用开源人体手/臂检测/分割（轻量 YOLO/RT-DETR/剪枝模型 + 光流/深度）实现 30Hz 级检测；安全 critic 可用少量标注训练 MLP/GBM；状态机与动作投影在 CPU/GPU 均可。难点是真实相机标定、遮挡、不同人外观与低延迟。
- **所需资源**：
  - 数据：官方 33k 演示无人类干扰样本；需采集 100-200 条人为干扰/恢复轨迹（5 种脚本：手进入工作区、拿走物体、放回/递物、挡住目标、突然伸向夹爪），并做合成遮挡/人体贴图/运动模糊增强；可先用实验室人员 + 相机录制，不必真机全量（安全策略先离线回放）。
  - 算力：1 张小 GPU 运行检测/分割 + 风险评估（或 CPU 量化）；动作投影/状态机在 CPU；主策略 GPU 不变；目标增量延迟 <100ms，急停路径 <50ms。
  - 接口：`get_action(obs)` 最先调用；输出覆盖为安全动作 chunk（遵守控制空间/metadata）；`reset()` 清空 HASS 状态；记录事件日志；与评测端急停/超时机制对齐（需核对规则）。
- **落地步骤**：
  1. 标定头部/腕部相机与 G1 工作空间，定义红/黄/绿风险区与最小安全距离；测量动作执行延迟与制动距离。
  2. 训练/集成轻量人手/臂检测与运动预测；在离线视频与合成增强上评估不同光照、遮挡、未见人员。
  3. 实现状态机：`NORMAL → YIELD（检测到人意图接触物体/进入红区）→ RETREAT/HOLD（靠近夹爪/碰撞高风险）→ RECOVER（人离开/物体稳定）→ NORMAL`；与 N1 交互（物体被移动则重新规划）。
  4. 风险 critic 校准：控制误停率（如 <5% 正常交互）与漏检率（目标 0 碰撞）；用温度/共形阈值校准，按风险场景分层。
  5. 集成到 PolicyService 包装层，离线回放验证；再在真机/影子模式做红队测试（未见人员、快速伸手、遮挡、多人）。
  6. 评估：碰撞/夹人次数、最小距离、反应时延（p50/p95）、任务分变化、恢复成功率、误停率；与无 HASS 基线 A/B。
- **风险与缓解**：
  - 遮挡/误检/未见人员 → 多视角融合 + 时序 + 深度/几何验证；保守 fail-safe（高置信才急停，低置信减速/保持）；持续收集负样本再训练。
  - 误停拉低任务分 → 分级响应（减速/暂停/退回），设超时与置信恢复；只在真实碰撞风险时硬停；A/B 量化。
  - 延迟不达标 → 检测模型剪枝/量化/低分辨率 ROI；急停路径独立线程/看门狗；控制层安全包络不依赖视觉。
  - 相机/坐标漂移 → 启动自检与标定校验；在线检测到异常时降级为低速/保持。
  - 规则不允许主动安全覆盖/急停 → 先核对官方规则与评测端机制；把 HASS 输出限制在合法动作空间内。
  - 安全与价值观对齐的边界 → 安全策略优先于任务策略且可审计；明确人优先、可撤销、可解释日志。

### N6 VA-WAM：价值对齐世界动作模型（Value-Aligned World Action Model）

- **动机**：DreamZero（#3，27.9%）与 TabTabTab 的 FLUX 3 Action 证明 WAM 范式在泛化/物理预测上有潜力 `[S11][S15]`；但标准 WAM 只做视频/动作联合预测，不显式建模「任务价值/进度」与「安全代价」，并且 14B 级模型推理成本高 `[S17]`。在 WAM 上增加价值/安全头，可把预测能力转为决策与早停/恢复能力。
- **与现有方案的差异**：
  - 标准 WAM（DreamZero/FLUX 3 Action）：联合生成未来视频 + 动作，靠生成分布隐式决策；VA-WAM 用显式 progress/value/safety 头对候选未来 rollout 打分，再做动作选择或安全否决。
  - 对比 VLA+value head（N3）：VA-WAM 的未来预测可提供物理后果模拟（例如碰撞、物体滑落、插头未对准），但计算更重；二者可互相蒸馏（VA-WAM 离线评分增强 VLA）。
  - 与 TabTabTab 的 orchestrator + WAM：把价值头与 orchestrator 做联合/共享（论文已建议 orchestrator 与 policy 联合训练 `[S11]`），在潜空间而非纯文本监控。
- **技术可行性**：低-中。需要大 GPU 与大视频数据；小团队难以从零训练。可行起步是使用开源 WAM/视频主干 checkpoint（注意许可），冻结主干只训练低秩适配器 + value/safety head；或仅离线用 WAM rollout 给 N3/N4 生成偏好标签，再蒸馏到 VLA。应作为 P2，只有在获得算力/权重后启动。
- **所需资源**：
  - 数据：33k 演示/169h + N2 的进度/事件/安全标签；若有仿真或额外视频数据需确认规则允许；离线候选 rollout 数据。
  - 算力：14B 级 WAM 微调/推理需多卡高显存（参考公开 RoboLab 约 160GB VRAM、2.41s 推理 `[S17]`；TabTabTab 8×H100 21 天、每 lane 3×H20 `[S11]`）；建议 8×H100/H20 级或云端租用，并做显存优化/量化/蒸馏。
  - 接口：推理延迟可能超过评测预算；需要异步生成/缓存/降频调用、较短 video rollout、动作 chunk 执行；接口仍为 `PolicyService`，需监测 p95 与超时降级。
- **落地步骤**：
  1. 核对可用开源 WAM 权重/许可与规则允许性；选较小视频主干或蒸馏版先验证价值头。
  2. 复用 N2 标签，为 WAM 潜状态添加 progress/成功概率/安全代价预测头；冻结大部分主干，先训练头。
  3. 离线评估未来视频/动作预测与价值/安全相关性；与 N1/N3 的 value head 做对照。
  4. 若资源允许，LoRA 微调动作专家；用 best-of-N rollout 价值选择；测量延迟/显存/成功率。
  5. 将 VA-WAM 的评分能力蒸馏回 VLA/VAO（更现实的部署路径）；或仅保留离线数据生成作用。
- **风险与缓解**：
  - 算力/时间不可承受 → P2，设算力门槛与 kill criteria；优先蒸馏与离线数据用途。
  - 推理延迟超预算 → 减少漂移步数/分辨率、缓存、分层调用、动作 chunk；超时降级到 VLA/VAO。
  - 视频幻觉/动作-视频不一致 → 价值头以真实本体/接触事件监督；多步一致性校验；不直接执行视频预测动作。
  - 过拟合 32 任务/数据泄漏 → 留出未见物体/背景；对比 N7/基线；数据许可审查。
  - 开源权重许可/评测限制 → 提前法务/规则确认；准备无 WAM 的 fallback 方案。

### N7 RAG-VLA：演示记忆检索增强（Retrieval-Augmented Generalist Policy）

- **动机**：五类泛化包含未见物品、背景、位置变化 `[S1][S16]`；33k 演示覆盖 32 任务多种物体与布局 `[S2][S9][S13]`，但全部压进模型参数成本高且更新慢；检索最近演示的视觉关键帧、抓取位姿与动作 chunk 可作为非参数记忆，快速适应新物体/新布局。
- **与现有方案的差异**：
  - 标准 VLA 微调把记忆固化在权重；RAG-VLA 在推理时按任务/子任务/视觉相似度检索 top-k 演示关键帧或片段，作为视觉提示、抓取姿态先验或候选动作 chunk，再由 N3 价值头/几何验证重排。
  - 与简单最近邻复制不同：用对象中心关键帧（物体掩码/抓取姿态/EE 相对位姿）做几何校验与相机坐标对齐；同 embodiment（G1+Dex1）降低跨本体差距；支持在线上传成功轨迹形成持续记忆。
  - 与 N2/N8 联动：检索单元按 event/subtask 对齐，而不是整条视频。
- **技术可行性**：中-高。离线提取 33k 演示关键帧（如每子任务 1-3 帧）与 DINOv2/CLIP/SigLIP 特征，FAISS 检索延迟可做到 <100ms；存储约数 GB-数十 GB；无需训练大模型。需要解决相机视角差异、物体尺度、检索错误与延迟。
- **所需资源**：
  - 数据：官方 33k 演示的帧/本体/动作（Instruct 与 N2 事件标签）；可选收集自身成功轨迹；未见物体/背景验证集。
  - 算力：1 张 GPU 做离线特征提取（可复用策略 GPU 闲时）；向量索引 CPU/GPU；推理时特征提取轻量（可复用 policy vision encoder 或独立小模型）。
  - 接口：PolicyService 包装层增加检索模块；观测图像 resize/相机键必须对齐；延迟预算（目标检索+融合 <100-200ms）；reset 只清 session 不删全局索引。
- **落地步骤**：
  1. 基于 N2 对演示切分关键帧/子任务片段，提取头部/腕部图像特征、物体/EE 相对位姿、动作 chunk 与任务/子任务元数据。
  2. 建 FAISS/向量库；按任务/子任务/相机视角分桶或分层检索；保存版本与索引构建脚本。
  3. 在留出未见物体/背景/位置上评估检索命中率（top-k 中是否有同子任务/可迁移动作）；与基线对比。
  4. 将检索结果用于三类融合之一：视觉/文本 prompt 提示、抓取位姿/动作 chunk 先验、N3 重排候选；逐项消融。
  5. 在线灰度：监控检索相似度、分布外检测（无相似样本则不使用）、延迟；错误案例回灌。
- **风险与缓解**：
  - 检索到相似背景但错误对象/动作 → 对象中心/几何验证 + 价值头重排；设相似度阈值，低置信回退到底座。
  - 相机/画面差异导致特征失配 → 使用多视角/相对位姿/掩码；相机键与预处理严格对齐；数据增强。
  - 延迟 → 索引量化/IVF、缓存同任务 top-k、异步检索；p95 超限关闭。
  - 在线成功轨迹污染/错误累积 → 只入库经过验证的成功轨迹；版本化与回滚；人工抽检。
  - 过拟合已见任务 → 区分 seen/unseen 指标；只有未见轴增益才保留。

### N8 跨任务规范化与共享原语本体（Canonical Task/Primitive Schema）

- **动机**：32 任务单模型要求统一语义空间；详情页任务名与 HF repo 名存在差异 `[S5][S9]`，TabTabTab 也显示 prompt 措辞能导致 0% vs 可用进度的巨大差距 `[S11]`；评测端实际传入的任务字符串若与训练/子任务 prompt 不匹配，会造成低成本但致命的失败。found34 的子任务错误也说明任务/阶段 schema 必须显式化 `[S12]`。
- **与现有方案的差异**：
  - 不是简单把任务名塞进 prompt；建立版本化 JSON 本体：`task_id`、官方展示名、HF repo 名、评测别名、对象/颜色/数量、子任务序列、完成谓词、共享原语（reach/grasp/lift/move/place/insert/pour/fold/zip/plug 等）、安全约束。
  - 训练端用规范化 prompt + 原语辅助标签（多任务辅助头/文本条件）；推理端对输入任务名做别名归一化并对未知字符串告警；评测端按官方映射做单元测试。
  - 与 N2/N1/N7 共享同一事件/对象词汇，避免数据、训练、主控、检索各自命名。
- **技术可行性**：高。纯工程 + 少量数据驱动校验；可先手工建立 32 任务 schema，再用 VLM/脚本从演示验证；不需要 GPU 训练。需与官方评测端确认别名。
- **所需资源**：
  - 数据：32 任务详情页名称 `[S5]`、HF 集合 repo 名 `[S9]`、官方规则/评测 prompt 示例 `[S7][S8][S10]`；N2 生成的子任务片段用于验证。
  - 算力：几乎为零；可复用任何 CPU/开发机；若用 VLM 批量抽取对象/子任务，需少量 GPU 时。
  - 接口：与 `PolicyService.metadata` 和观测键对齐；确保任务 prompt 生成不破坏 token/shape；输出日志包含 task_id 规范化结果。
- **落地步骤**：
  1. 汇总 32 任务全部名称来源（详情页、HF、挑战页/规则、提交模板/评测反馈），标注差异。
  2. 建 canonical schema（JSON/YAML）：任务 ID、别名、对象词表、子任务模板、完成谓词、共享原语、安全相关对象/动作。
  3. 用 N2 在 2-3 个任务验证 schema 覆盖率与歧义；再扩到 32 任务。
  4. 训练/微调时使用规范化 prompt 与辅助原语标签；做 prompt 别名鲁棒性测试（同义改写/大小写/下划线/顺序）。
  5. 集成到 N1/N7/N9；对未知任务字符串记录并安全回退；把映射表纳入回归测试。
- **风险与缓解**：
  - 映射错误/评测端用不同名称 → 以官方评测端为准，不凭猜测删除原名；别名表保留并记录来源；冒烟测试覆盖每个任务。
  - 本体过细过度约束策略 → 本体只作提示/辅助监督，不替代视觉端到端能力；保留原始指令拼接。
  - 版本漂移 → schema 版本化，评测前重新核对；未知 prompt 告警并 fallback。

### N9 提交接口加固与确定性运行时（Submission Hardening）

- **动机**：评测是远程真机 + 网络 + 多端口并行，接口/状态/延迟错误可直接导致 0 分；官方 PR #1 专门补 conformance tests 正是因真实集成故障 `[S10]`；TabTabTab 也提到初期多个模型 0% 来自自身 setup/代码 bug `[S11]`。在 30% 成功率阶段，工程可靠性收益不低于模型改进。
- **与现有方案的差异**：
  - 超越「能返回动作」的示例服务：提供契约测试、episode 状态隔离、双 token 校验、shape/dtype/keys 断言、图像 resize/chunk 长度一致性、固定 seed/确定性、预热、p50/p95 延迟监控、超时/异常安全回退、deadman switch、连续 episode 压力测试、版本锁定与回滚。
  - 将安全层（N5）与价值主控（N1）纳入统一运行时，但保持可关闭/回滚开关，避免外环 bug 破坏基础可用性。
  - 部署层：推理服务尽量靠近评测集群（TabTabTab 使用阿里云等中国节点 `[S11]`），减少网络 RTT；多端口进程/容器隔离显存与缓存；共享只读模型权重、每连接独立状态。
- **技术可行性**：高。纯软件工程；按 README 实现 `PolicyService` 并封装；一小团队 1-2 周可完成测试与加固；无需新数据。
- **所需资源**：
  - 数据：无训练数据；使用官方 example/接口文档 `[S10]` 与自造契约测试用例；可选录 1-2 条观测回放做回归。
  - 算力：1-2 张推理 GPU（按底座）；CPU 用于 websocket/msgpack/断言；测试用开发机；中国区云主机/容器用于部署。
  - 接口：完全遵循 `unibot_submission`：metadata/token/reset/get_action/action chunk/图像键；多端口；msgpack/NumPy；记录 meta.token；处理并发连接与异常断开。
- **落地步骤**：
  1. 实现薄包装层：输入校验（obs keys、shape、dtype、图像 resize、token）、policy 调用、动作后处理（归一化反变换、平滑、安全投影）、输出契约校验。
  2. 编写 conformance/contract tests 并接入 CI：metadata 完整性、token 双处、reset 隔离（连续多 episode 状态不串）、多端口并发、超时/异常返回、NaN/Inf 检查、chunk 长度与动作维度。
  3. 性能剖析：预热后测 p50/p95/p99 调用延迟与显存峰值；超时则降级（关闭 Rerank/VLM、缩短 chunk 或安全保持）；监控队列积压。
  4. 部署拓扑：中国区节点、进程/容器隔离、只读共享权重、日志与告警、deadman switch（主循环异常/超时触发保守动作）。
  5. 32 任务冒烟测试 + 录像回放；模拟网络抖动/断开/多评测端口；准备上一稳定版本立即回滚。
- **风险与缓解**：
  - 包装层增加延迟 → 测量各阶段耗时，异步/缓存/量化；外环超时直接旁路。
  - 并发状态泄漏 → 每连接/每 episode 独立对象；reset 清理；压力测试覆盖。
  - 归一化/相机/动作空间不匹配 → 用官方 example 回放校验；记录输入输出统计；启动自检。
  - 网络/地域时延 → 就近部署；超时重连与保守 fallback；避免在线依赖（如非必要不调用外部 API）。
  - token/协议细节变更 → 版本化配置；以官方 README/PR 为准；评测前 dry-run。

## 5. 系统架构与接口伪代码（概念级）

> 以下为设计伪代码，不替代官方 README；字段名/响应格式以 `unibot_submission` 示例与 `PolicyService` 接口为准 `[S10]`。所有外环模块必须可在超时/异常时旁路回退到底座策略。

### 5.1 PolicyService 包装层

```python
class UniBotPolicyService:
    def __init__(self, policy, value_model, hass, vao, token):
        self.policy = policy
        self.value_model = value_model
        self.hass = hass
        self.vao = vao
        self.token = token

    @property
    def metadata(self):
        return self.policy.metadata_with_token(self.token)  # 按官方格式声明 obs keys/action chunk/token

    def reset(self):
        self.hass.reset()
        self.vao.reset()
        self.policy.reset()

    def get_action(self, obs):
        validate_obs_contract(obs, self.metadata)
        frames = preprocess_cameras(obs.images, self.metadata)

        risk = self.hass.assess(frames, obs.proprio, obs.gripper)
        if risk.level >= "STOP":
            action = self.hass.safe_action(risk, obs)
            return pack(action, token=self.token, meta={"mode": "hass_stop"})

        state = self.vao.update(obs, frames, self.value_model)
        if state.need_safe_hold:
            action = hold_or_retreat(obs)
            return pack(action, token=self.token, meta={"mode": "vao_hold"})

        prompt = self.vao.canonical_subtask_prompt(state)
        candidates = self.policy.sample_chunks(obs, prompt, frames, k=state.k)
        if state.use_value_rerank and len(candidates) > 1:
            candidates = self.value_model.rerank(candidates, obs, state)
        action = project_safe(candidates[0], obs, self.metadata)
        self.vao.on_chunk_sent(action, state)
        return pack(action, token=self.token, meta={"mode": "policy", "subtask": state.subtask_id})
```

### 5.2 HASS 状态机

```text
states: NORMAL, YIELD, RETREAT, HOLD, RECOVER

每帧/每个 get_action:
  humans, hands = detector(frames) + optical_flow + geometric_zone_projection
  risk = safety_critic(humans/hands, obs.proprio, gripper, predicted_action_chunk)
  if risk.collision_prob > tau_red:
      enter RETREAT or HOLD; output brake/retreat chunk; log event
  elif risk.human_reaching_object or caller_blocks_workspace:
      enter YIELD; hold current object safely / pause; do not fight human
  elif risk.uncertain_but_high:
      slow down / hold; request multi-frame confirmation
  if state in {RETREAT, HOLD, YIELD}:
      when human clear and scene stable for T_clear:
          enter RECOVER -> ask VAO to verify object/goal state
          if object moved/missing: replan; else resume current subtask
  timeout_exceeded: fail-safe hold + alert; never silently continue into collision
```

关键设计：安全状态机优先级高于任务策略；阈值用风险预算/共形校准；急停路径独立于大模型推理；所有事件日志可回放审计。

### 5.3 VAO 决策循环

```python
def vao_step(obs, state, now_s):
    g = value_model.estimate_progress(obs, state.subtask, state.goal)
    done = check_completion_predicates(obs, state.subtask, g)  # 物理事件优先
    if done.confident:
        state.advance_subtask(g)
        return state

    remaining = deadline_s - now_s
    expected_gain = g.remaining_value * g.success_prob / max(1.0, state.estimated_steps_to_go)
    if g.uncertain or state.in_failure_loop:
        action = choose_recovery(state)
    elif remaining < risk_margin(remaining, g) (<= low_budget) and expected_gain < threshold:
        action = bank_progress_safely(obs, state)
    else:
        action = keep_current_subtask()
    return state.with_action(action)
```

`deadline_s`、`risk_margin`、`threshold` 需按规则中真实超时（待复核）设置，并预留网络/推理/制动余量；在 180s 假设下也须以官方规则为准。

### 5.4 候选重排与安全投影

```python
def rerank_and_project(candidates, obs, state, value_model, safety_model):
    scored = []
    for chunk in candidates[:K_MAX]:
        v = value_model.score(chunk, obs, state)         # progress + success
        c = safety_model.cost(chunk, obs)                # collision/limit/unsafe
        if c.hard_violation:
            continue
        scored.append((v - lambda_safety * c, chunk))
    if not scored:
        return fallback_conservative_chunk(obs)
    return project_action_envelope(max(scored, key=lambda x: x[0])[1], obs)
```

## 6. 数据与训练/验证实验设计

### 6.1 N2 标注算法（离线）

```python
def segment_episode(ep, task_schema):
    signals = extract(ep)  # gripper cmd/width, ee_pose/vel, joints, action deltas, camera diffs
    events = detect_physical_events(signals, task_schema)  # open/close/hold/place/insert/stabilize
    seq = align_to_subtask_template(events, task_schema)   # DTW/HMM + allow missing/extra
    labels = assign_progress(seq, task_schema)             # dense progress in [0,1] + confidence
    flags = audit_quality(labels, found34_failure_modes)    # no close/no hold/scale mismatch/phase-only
    return labels, flags
```

验证：
- 边界 F1（±0.5s）、事件类型准确率、progress 与人工排序的 Spearman/单调性；
- 专项审计：每个任务必须出现关键事件（如 close/hold/release），否则标记而非静默丢弃；
- 人工抽检：每任务 20-50 条分层样本，双人标注计算一致性；分歧案例回写规则。

### 6.2 训练/推理数据流

1. 原始 LeRobot repo（32 任务）→ 元数据/本体/视频解码（AV1）→ N2 分段与进度标签。
2. N8 任务本体 + 子任务 prompt 模板 + 别名表。
3. 底座微调：优先 MolmoAct2 或 WALL-OSS 类开源 VLA（先核对许可/权重可得性）；以任务/子任务 prompt + 规范化动作/相机预处理训练；若预算有限先冻结底座仅训外环。
4. 构建 value/safety 头：输入视觉特征/本体/事件状态，输出 progress、成功概率、安全代价；用 N2 与合成/真实干扰数据校准。
5. 集成 N1/N3/N5/N7/N9：先离线回放与 shadow，再真机小规模 A/B；所有成功/失败/安全事件入库用于迭代。

### 6.3 实验矩阵与指标

| 实验 | 变量 | 对照 | 主指标 | 先导规模/判据 |
|---|---|---|---|---|
| E1 N9 契约 | 包装层/测试 | 官方 example | 契约通过率、p95 延迟、状态泄漏 | 32 任务×2 episode 冒烟 100% 通过；p95 达标 |
| E2 N8 prompt | 规范化/别名 | 原始字符串 | 冒烟通过率、prompt 鲁棒性 | 覆盖 32/32；未知 prompt 告警 |
| E3 N2 标注 | 物理事件 vs 百分位 | found34 式分段 | 边界 F1、关键事件召回、一致性 | 3 任务先导；边界 F1 显著优于百分位 |
| E4 N1 VAO | 底座 / +VAO / +VAO+N2 | 整任务 prompt | 成功率、步骤分、完成检测 P/R/F1 | 先导子集，按官方次数（待复核） |
| E5 N5 HASS | 无/有安全层 | 正常 + 5 类干扰脚本 | 碰撞/夹人、反应延迟、误停率、恢复成功、任务分 | 离线回放+真机红队；安全硬指标零碰撞 |
| E6 N3 Rerank | K=1/2/4、触发点 | 单 chunk | 关键子任务成功率、p95 延迟 | 只有增益覆盖延迟成本才保留 |
| E7 N7 RAG | 检索开/关 | 底座 | 未见物体/背景轴增益、检索命中率 | seen vs unseen 差异检验 |
| E8 N4 偏好 | LoRA-DPO vs 底座 | 冻结底座 | 离线偏好、闭环分、遗忘率 | 小学习率先导，退化即回滚 |
| E9 N6 VA-WAM | 价值头/rollout 选择 | WAM/VLA 基线 | 同算力成功率/步骤分、延迟 | 仅当算力/权重满足，否则仅离线蒸馏 |

**统计与公平性**：
- 按任务与五类泛化轴分层报告，不只报总平均；给出 Wilson 置信区间；小样本先导不宣称显著优于榜首。
- 离线回放与真机闭环分开报告；检索/标签/阈值调参集与测试集严格分离。
- 延迟同时报 p50/p95/p99 与最大；安全指标单列，不与任务分混为一谈。
- 所有结果标注底座、checkpoint、代码版本、随机种子、规则版本与日期。

### 6.4 算力/延迟预算（量级估计，需实测）

| 模块 | 训练 | 推理 | 延迟风险 | 降级策略 |
|---|---|---|---|---|
| 底座 VLA（开源微调） | LoRA/短程 1-8×24-80GB GPU；全量需多卡集群 | 1 GPU（视模型） | 主延迟来源 | 量化/缩短 chunk/减少相机 |
| 外环 VLM/事件分类 | 小模型或无需训练 | 单张小 GPU/CPU | 每 0.5-1s 调用 | VLM 关闭，规则/事件优先 |
| HASS 检测/安全 critic | 轻量训练 | 小 GPU/CPU | 目标 <100ms | 降级保持/减速，独立看门狗 |
| RAG 索引 | 1 GPU 离线嵌入 | CPU/GPU + FAISS | <100ms | 缓存/关闭检索 |
| VA-WAM（可选 P2） | 8×H100/H20 级（参考 S11/S17） | 多卡/大显存，延迟高 | 超过预算 | 蒸馏回 VLA 或离线生成偏好 |

> 参考：TabTabTab 8×H100 约 21 天（约 $6,700 spot）训练 WAM+orchestrator，8 lanes 共 24×H20 推理 `[S11]`；DreamZero 级 WAM 公开 RoboLab 量级约 14B/160GB/2.41s `[S17]`。这些是不同协议/硬件数据，仅用于预算量级判断。

## 7. 12 周落地里程碑（建议）

| 阶段 | 周 | 交付物 | 退出条件 |
|---|---|---|---|
| M0 规则与契约 | 0-1 | 官方规则核对表；N9 包装层 + conformance tests；N8 32 任务 schema | 32 任务冒烟全过；p95 实测；规则待复核项闭环 |
| M1 数据底座 | 1-3 | N2 标注管线；3 任务先导 + 全 32 任务标签；人工抽检报告 | 关键事件召回达标；无 found34 类标签错误 |
| M2 主控先导 | 3-5 | N1 VAO（物理谓词 + 预算调度）；冻结底座离线/回放 A/B | 完成检测与步骤分优于基线；p95 可控 |
| M3 安全层 | 4-6 | N5 HASS 检测/状态机/校准；合成+真机干扰测试 | 红队零碰撞；误停/恢复指标达标 |
| M4 选择性增益 | 6-8 | N7 检索先导；N3 Rerank 先导；若算力允许 N4 小规模 LoRA | 至少一项在未见轴/步骤分显著；否则剪掉 |
| M5 全链路 | 8-10 | N1+N2+N5+N8+N9 集成；32 任务 A/B；失败分析 | 全任务冒烟；延迟/安全/状态隔离达标 |
| M6 冻结与提交 | 10-12 | 版本冻结、回滚包、监控、最终报告（含待复核规则） | 可复现提交与应急降级预案 |

**N6（VA-WAM）触发条件**：只有在获得合规开源权重 + 至少 8×H100/H20 级算力 + N1/N3 价值头已验证时才投入；否则只做离线蒸馏/偏好数据，不进在线路径。

## 8. 风险登记与待复核清单

### 8.1 主要风险（跨创新点）

1. **规则不确定性**：Feishu 正文不可读、评测任务名映射/每次次数/超时/外部模型许可未确认 → 先以官方评测端和规则文档复核；所有假设写入版本化配置。
2. **算力/时间超支**：WAM/大 VLA 微调成本高 `[S11][S17]` → P0 全部选择轻量外环 + 开放底座 LoRA/量化；N6 严格设门槛。
3. **步骤分/成功率权衡**：过度安全暂停或保守偏好降低进度分 → 所有改动以步骤分与任务分双指标 A/B；安全只做硬约束，不用来全面惩罚动作。
4. **标签噪声**：N2 无真实力/触觉、遥操作抖动 → 多信号代理 + 置信度 + 人工抽检；不把单帧闭合当成功。
5. **幻觉/误判**：VLM 监控/完成检测出错 → 物理谓词优先、置信门控、回退与多帧确认；p95 延迟降级。
6. **安全误停/漏检**：遮挡/未见人员/相机漂移 → 多视角+几何+时序；高置信才硬停；fail-safe 与日志审计；持续红队。
7. **集成/状态泄漏**：多端口、reset、token、归一化、相机键 → N9 契约测试、连续多 episode 压力、官方 example 回放、版本锁定。
8. **数据泄漏/过拟合**：用测试场景调阈值或检索命中不真实 → 按泛化轴分层 hold-out；seen vs unseen 分开报告。
9. **合规/许可**：外部模型权重、数据集、在线 API 与额外数据是否允许 → 赛前核对规则；准备纯官方数据 + 自训外环的 fallback。

### 8.2 待复核清单（再次强调）

- Feishu 中英文规则正文的所有未读条款 `[S7][S8]`；
- 官方排行榜完整行/步骤分与实时快照 `[S3]`；
- 详情页任务名与评测端 prompt/数据集 repo 名的精确映射 `[S5][S9]`；
- 外部模型（MolmoAct2/WALL-OSS/DreamZero/FLUX 等）与数据的许可、评测机器可访问性；
- 公开材料中 `MolmoAct`/`MolmoAct2`、`WALLOSS`/`WALL-OSS-0.5` 的显示差异；
- TabTabTab 自报成绩的官方榜单对应关系与协议差异 `[S11]`；
- 评测真实动作空间/频率/归一化/最大速度/力限制/急停机制 `[S10]`。

## 9. 本轮最值得押注（一句话）

**当前最值得押注的创新点是「安全对齐的分层主控（VAO + HASS）」：以接触事件驱动的价值/完成判定在单集时间预算内（前期记录为 180 秒，待复核）最大化成功率与步骤分，并用多视角人机安全屏蔽兜住人为干扰与 OOD 场景——它直击公开证据中的主瓶颈、可在 PolicyService 接口层落地，且不依赖重训超大模型。**
<!-- ARTIFACT:END -->
