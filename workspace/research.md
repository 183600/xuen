# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UniBot-V3 / CARE-VLA 参赛创新研究（灵感循环 · 手眼标定 / 具身智能大模型 / 云边协同）· session r4 · 第 1 轮

**本轮随机灵感词**：手眼标定、具身智能大模型、云边协同
**上一轮基础**：UniBot-V2 / SC2M-6（HTD 分层任务分解 + SPAC 仿真预测避障 + VSEC 虚实融合进化）。本轮不推倒重来，但先做事实核查与剪枝：保留“层次化任务分解、在线自适应、多端口服务”的问题意识；剪除无法通过官方接口落地的 1kHz 关节环/力矩控制、未证实的仿真接口与子任务标注、以及有“多模型混合”合规风险的材料板路由。最终收敛为 **UniBot-V3 / CARE-VLA v1**：一个以 UnifoLM-WLA-1.0 为底座、以官方评分点为里程碑监督、以腕眼跨视角一致性做最后一步修复、以逻辑云边分层推理保证时延稳定的单模型系统。

## 0. 本轮思考过程（先测量，再下注）

1. **榜单**：官方排行榜快照显示 8 个模型，第 1 名 MolmoAct/DexHacker 平均成功率 29.7%、步骤分 39.0；第 8 名 20.5%/28.1%。这确认了“榜首不到 30%”的前提，但也显示**成功率与步骤分之间存在约 7–10 分的稳定差距**。官方规则明确：先按 32 任务总平均成功率排序，成功率相同才看步骤分。因此“步骤分”不是效率，而是官方评分点带来的部分完成分；**成功率的最后一公里**才是主战场。[榜单](https://unibot.unitree.com/leaderboard.html)（2026-12-07）
2. **规则**：单模型完成全部 32 任务，不得混合多个模型；每任务 10 次，5 类泛化各 2 次；单次真机最长 180 秒；选手自部署，官方远程 API 调用；成功或失败/超时即停。[中文手册](https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh) / [English Handbook](https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh)（2026-12-07，经 r.jina.ai 镜像读取）
3. **任务卡**：32 个 `info.json` 给出每任务的难度、2–5 个官方评分点及权重、以及 5 类泛化的具体扰动描述。权重分布为 50/50、30/30/40、25×4、20×5；2–3 步任务的最后一步占 40–50 分，4–5 步任务为 20–25 分；最后一步多为插入、拉链、锁、挂、倒、合盖等**接触密集/最后一厘米**动作。[任务页](https://unibot.unitree.com/challenges.html)、示例 [HangCup info.json](https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json?v=2026-07)（2026-12-07）
4. **接口**：观测只有 4 路相机（左右高位 + 左右腕）、双臂关节/EE 位姿、夹爪、15 维下半身和语言；动作只有 joint 或 ee 两选一，外加 7 维 pivot；`action_chunk_size` 在握手时固定；`obs_delta_indices` 可声明任意历史帧堆叠；`image_resize` 可逐相机降分辨率；服务需暴露 N 个连续端口，允许多端口共享一个模型，但必须做并发与状态隔离；官方会记录每步时延及其波动。[提交模板](https://github.com/unitreerobotics/unibot_submission)（2026-12-07）
5. **数据**：32 任务、32,000 演示、169 小时、30fps、LeRobot v3.0；4 路视频为 head_stereo_left/right + wrist_left/right；状态含 `state_d435`、`state_torso`、EE base/torso 双坐标系，但挑战观测**不提供** `state_d435`/`state_torso`。[数据集集合](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset)（2026-12-07）
6. **关键核查**：我们统计了 HangCup、FoldTowel、PlugCharger、ToolboxStorage 等 8 个任务的 `meta/stats.json`：`state_d435` 的均值在任务间几乎一致（x≈0.11–0.14 m，pitch≈0.97–1.02 rad），任务内标准差最大仅约 0.05；`state_torso` 也几乎恒定。这说明**全局相机外参在采集数据中基本固定，单纯的“全局手眼标定误差”不是主要瓶颈**。手眼灵感应改写为：腕部相机与夹爪之间的**局部手眼闭环**，用于最后一步的视觉伺服与跨视角一致性校验，而不是重新估计全局外参。[HangCup stats](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/blob/main/meta/stats.json)（2026-12-07）
7. **底座**：UnifoLM-WLA-1.0 为 6B（UnifoLM-ER-1 4B VLM + MMDiT action expert），约 2500 小时真机数据、64 任务，支持并行夹爪与灵巧手；训练文档直接以 `G1_Dex1_HangCup` 为例，说明该底座很可能已见过本赛事任务/数据分布。UnifoLM-VLA-0 为 Qwen2.5-VL-7B + action head、约 340 小时数据。**因此从零训练不划算，正确打法是“底座微调 + 泛化轴补强 + 最后一步修复”**。[WLA 项目页](https://unigen-x.github.io/unifolm-wla.github.io/)、[WLA 训练文档](https://github.com/unitreerobotics/unifolm-wla/blob/main/docs/train_action_expert_en.md)、[VLA 项目页](https://unigen-x.github.io/unifolm-vla.github.io/)（2026-12-07）
8. **剪枝结论**：上一轮的 F19–F22（官方子任务标注、MuJoCo/Brax 仿真接口 <50μs、未见动态障碍轨迹、官方分阶段 baseline）无法从公开来源证实，降级为假设或删除；1kHz 关节环/力矩/SPAC/JIC/CBF 在“只返回 action chunk”的官方接口下不可落地，删除；材料板多组合在线路由有“多模型混合”合规风险，改为单模型辅助头；步骤分不是与成功率并列的主指标，而是 tie-break 与稠密训练信号。保留的是：**层次化里程碑、在线进度/停滞检测、多端口共享服务、针对性数据增广**。

## 1. 本轮核实事实（2026-12-07，重新编号）

| # | 事实 | 来源/备注 |
|---|---|---|
| F1 | 排行榜快照 8 条：第 1 名 29.7% SR / 39.0 步骤分；第 8 名 20.5% / 28.1；页面仍有“即将发布”字样 | [leaderboard](https://unibot.unitree.com/leaderboard.html)；视为阶段性快照，最终以官方为准 |
| F2 | 单模型跑 32 任务；每任务 10 次；5 类泛化各 2 次；单次 180s；成功优先、步骤分 tie-break；单任务测试不计榜 | 飞书手册（中/英），2026-12-07 |
| F3 | 32 个任务卡给出 2–5 个评分点与权重；2–3 步任务最后一步为 40–50 分，4–5 步为 20–25 分；每任务附 5 类泛化具体扰动 | [challenges](https://unibot.unitree.com/challenges.html) + 32 个 `tasks_v2/<slug>/info.json`，2026-12-07 |
| F4 | 难度分布 12 Easy / 12 Medium / 8 Hard；长程任务 FoldTowel、OrganizeStationery 为 5 步；双手/接触密集任务集中在 FoldTowel、PackBag、ZipUp、StorePaddle、OrganizePencilCase、ToolboxStorage、StoreEarphones、PlugCharger、PlugInEthernet、DisconnectEthernet、Unlock、SyringeWaterTransfer | 任务卡统计，2026-12-07 |
| F5 | 观测/动作接口：4 相机、2 种控制空间、固定 chunk、历史帧堆叠、逐图 resize、N 端口、共享模型、时延记录 | [unibot_submission README](https://github.com/unitreerobotics/unibot_submission)，2026-12-07 |
| F6 | 数据集 32k/169h/30fps；`state_d435`/`state_torso` 存在于数据但不在挑战观测；8 任务统计显示 D435 位姿近似固定 | [HF collection](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset)、[HangCup stats](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/blob/main/meta/stats.json)，2026-12-07 |
| F7 | WLA-1.0 6B（ER-1 4B + MMDiT）、2500h、64 任务；训练文档示例含 G1_Dex1_HangCup；VLA-0 7B/340h | [WLA](https://unigen-x.github.io/unifolm-wla.github.io/)、[train doc](https://github.com/unitreerobotics/unifolm-wla/blob/main/docs/train_action_expert_en.md)、[VLA](https://unigen-x.github.io/unifolm-vla.github.io/)，2026-12-07 |
| F8 | 榜单前 8：MolmoAct、WALL-OSS-0.5、DreamZero、Spirit-v1.5、DM0、PI-0.5、GigaBrain-0、GR00T N1.5；无逐任务公开细分 | leaderboard 快照，2026-12-07 |
| F9 | “步骤分”由官方评分点决定（部分完成分），不是执行步数/效率；榜首 SR 与步骤分差约 9.3 分 | F1+F3 推导；逐任务差距需官方细分验证 |
| F10 | 任务卡的人类干扰是“移动物体、合上/打开、拿走、拉回”等具体干预，不是高速动态障碍避让 | 任务卡 `generalization` 字段，2026-12-07 |

## 2. 剪枝与纠错（上一轮 → 本轮）

| 上一轮 | 本轮处理 | 理由 |
|---|---|---|
| 官方子任务阶段标注 | **删除** | 公开页面只有评分点，没有阶段标注；评分点可替代，但需自行弱标注 |
| MuJoCo MJX/Brax 仿真接口、<50μs | **删除** | 官方提交接口不提供仿真/力矩/1kHz 访问 |
| 未见动态障碍轨迹 | **删除/改写** | 任务卡的人类干扰是具体物体干预，不是非马尔可夫动态障碍 |
| 官方分阶段 baseline +8% SR | **删除** | 无公开来源 |
| SPAC/JIC/CBF 1kHz 控制环 | **删除** | 选手只能通过 action chunk 远程控制，接触不到关节环 |
| 材料板 8 组合在线路由 | **降级/改写** | “单模型”规则下多模型/多组合路由有合规风险；改为单模型辅助头 + 单检查点 |
| 全局手眼标定 | **改写为腕眼局部闭环** | D435 位姿统计近似固定，全局外参不是主瓶颈 |
| 步骤分与成功率并列 | **纠正** | 官方先按成功率排序，步骤分只做 tie-break；优化目标应成功优先 |
| “排行榜 Coming Soon” | **修正** | 页面有 8 条快照，但仍标注即将发布，按 provisional 处理 |

## 3. 痛点与机会（按预期增益排序）

### B1 最后一公里（最大机会）
榜首 SR 29.7% 对步骤分 39.0：模型平均能完成约四成里程碑，却在最后一步/最后一段失败。最后一步占 20–50 分（视任务步数而定），且是插头、网口、拉链、锁、挂杯、倒药、合盖等**接触密集、需要局部视觉闭环**的动作。腕部相机是唯一近距离视角，但常见 VLA 做法是把四路图统一编码，未显式做“计划动作 → 腕部预期运动 → 实际运动”的一致性校验。机会：**腕眼跨视角一致性 + 最后一步视觉伺服/修复**。

### B2 长程与双手协调
5 步任务（FoldTowel、OrganizeStationery）和 4 步任务（ToolboxStorage、OrganizeTools、PackBag、SpellRobot、StoreEarphones）需要顺序、双手分工、状态保持；单块动作预测容易在中途丢失进度。机会：**官方评分点驱动的里程碑进度头**，用于阶段切换、停滞检测、成功即停与候选块选择。

### B3 人为干扰
每任务 10 次中有 2 次人为干扰，具体是移动物体、合上/打开、拿走、拉回等。固定 chunk 让策略在 chunk 内“看不见”干扰；长 chunk 更严重。机会：**短 chunk + 进度回退检测 + 事件触发的重规划/恢复**；用历史帧堆叠做场景变化检测。

### B4 云边/多端口时延
N 个机器人、N 个端口、共享模型；官方记录每步时延和波动。6B 模型若每 chunk 全量跑 VLM，时延高且抖动；若 chunk 太长，又降低干扰响应。机会：**逻辑云边分层推理**——慢 VLM 计划缓存 + 快 action expert 每 chunk 执行 + 多端口动态批处理 + 固定候选数/超时回退。

### B5 五类泛化
位置、干扰物、背景、未见物品、人为干扰各 2 次；数据主要是干净演示。机会：**针对官方五轴的定向合成**（背景/纹理随机化、干扰物 copy-paste、未见物体替换、位置扰动、干预回放），而不是通用增广。

### B6 接口/数据兼容
数据集相机名（head_stereo/wrist）与挑战相机名（cam_*_high/wrist）不同；数据集有 `state_d435`/`state_torso`，挑战没有；joint/ee 两套动作；历史帧堆叠与 resize 都会影响时延。机会：**P0 兼容性 harness**，先用官方 client 回放数据集，确认映射、时序、形状、时延，再谈模型。

## 4. 三个灵感词 → 三个候选创新

### I1 手眼标定 → 腕眼跨视角一致性（W-XVC）
- **动机**：全局外参稳定（F6），但最后一步需要局部毫米级对准；腕部相机与夹爪的刚体变换可从数据/URDF 得到，是天然的“眼在手上”闭环。
- **与现有方案差异**：不做全局 extrinsic 估计，也不额外标定评测机器人；用“计划动作在腕部图像中的预期光流/物体位移”与“实际腕部光流”做一致性校验，一致性低时进入精度模式或触发重规划。
- **技术可行性**：数据有腕部视频、EE 位姿、夹爪状态；可用自监督光流/前后帧预测训练；挑战观测提供腕部图像和 EE 位姿；无需额外硬件。
- **所需资源**：1 张 GPU；数据集；轻量一致性头（<50M 参数）；无需仿真。
- **落地步骤**：①用 URDF/数据估计腕相机-夹爪变换；②训练腕部光流/动作条件预测器；③在验证集上标定一致性阈值；④接入最后一步精度模式；⑤消融“有/无一致性门控”。
- **风险**：腕部遮挡、运动模糊、目标不在视野；缓解：仅作门控不做硬约束，失败回退高位相机/开环 VLA。

### I2 具身智能大模型 → 评分点驱动的里程碑进度头（RGPM）
- **动机**：官方评分点是免费的、任务特定的稠密监督；成功率优先、步骤分 tie-break；最后一步需要“知道现在到哪了、是否该停/重试”。
- **与现有方案差异**：不是通用 reward model，而是把 32 个任务的官方评分点解析成有序里程碑，用夹爪开合事件 + 语言-视频对齐做弱标注，训练在 VLA 特征上的进度头；推理时用于候选块选择、成功即停、停滞/回退检测。
- **技术可行性**：32 任务 × 2–5 个里程碑；演示数据含夹爪事件；少量人工标注即可校准；进度头可共享 VLM 特征，推理开销小。
- **所需资源**：1 张 GPU；1–2 人周标注/校验；数据集；无需额外真机。
- **落地步骤**：①解析 32 个 `info.json` 评分点；②规则化弱标注（夹爪开合、物体接触、语言对齐）；③人工校验小子集；④训练进度头（序数回归/单调约束）；⑤接入 chunk 选择与 hold；⑥消融。
- **风险**：弱标注噪声、里程碑边界模糊、过拟合任务；缓解：置信度加权、单调约束、人工子集校准、失败回退到成功二分类器。

### I3 云边协同 → 逻辑云边分层推理 + 多端口批处理（LCES）
- **动机**：6B 模型全量推理时延高；N 端口共享模型；官方记录时延波动；人为干扰需要更短反应周期。
- **与现有方案差异**：不引入第二个策略模型（避免违反单模型规则）；把同一个 WLA 的 VLM 计划与 action expert 解耦成“慢计划/快执行”两个阶段，计划缓存、事件刷新；多端口动态批处理、每端口状态隔离、固定候选数、超时回退。
- **技术可行性**：WLA 本身就是 VLM + MMDiT action expert；提交模板明确支持多端口共享一个模型；官方 README 给出 Approach 2（共享后端）并提醒并发/状态隔离。
- **所需资源**：1–2 张 GPU；服务端代码；无需额外数据。
- **落地步骤**：①实现共享后端 + 每端口 session；②动态批处理与延迟预算；③计划缓存/刷新策略；④时延压测（p50/p95/p99）；⑤故障回退（缓存计划/保持动作）。
- **风险**：单模型合规解释、物理云边网络抖动、批处理尾延迟；缓解：单检查点、同机部署优先、固定 batch/候选数、超时回退。

### I4 数据引擎 → 五轴定向合成（GS，支撑项）
- **动机**：五类泛化各 2 次，数据以干净演示为主；未见物体/背景/干扰物/人为干预是主要分布外因素。
- **与现有方案差异**：严格对齐官方五轴与任务卡的具体扰动，不做泛泛的随机增广；2D 编辑（背景/纹理/干扰物/物体替换）+ 3D 几何（位置/相机扰动）+ 干预回放（移动物体/合上/拿走后的重规划）。
- **技术可行性**：数据集 + 开源分割/扩散/风格化工具；无需真机；可在离线验证集上筛选。
- **所需资源**：1–2 张 GPU；1–2 人周；数据集。
- **落地步骤**：①按任务卡建立五轴扰动库；②生成增广数据并人工抽检；③与真实数据混合微调；④按轴消融。
- **风险**：编辑不真实、域 gap；缓解：保守混合比例、真实数据优先、离线筛选。

### I5 工程底座 → 数据集-评测兼容性 harness（COMPAT，P0）
- **动机**：相机名/动作空间/缺失模态/时序对齐任何一处错，后续全部白费。
- **与现有方案差异**：用官方 `run_client.py` 回放数据集观测，验证 shape/dtype/时序/时延；建立相机映射与归一化配置。
- **技术可行性**：官方示例代码 + 数据集；1 人周。
- **所需资源**：CPU + 1 张 GPU（时延测试）；数据集。
- **落地步骤**：①下载 2–3 个任务；②建立 head_stereo→cam_*_high、wrist→cam_*_wrist 映射；③回放并可视化；④记录端到端时延；⑤CI 冒烟测试。
- **风险**：映射不一致；缓解：以官方 client 实际收到的 key 为准，必要时只用挑战观测可用的模态训练。

## 5. 统一命题：UniBot-V3 / CARE-VLA v1

**CARE-VLA** = **C**alibration-aware（腕眼一致性） + **A**ction-progress（评分点里程碑） + **R**ecovery/Replanning（干扰恢复） + **E**dge-cloud（逻辑云边分层推理）。

一句话：**以一个 UnifoLM-WLA-1.0 检查点为底座，用官方评分点训练里程碑进度头，用腕眼跨视角一致性驱动最后一步修复，用逻辑云边分层推理保证 N 端口下的时延稳定；所有模块共享同一个 backbone/checkpoint，不做任务级模型路由。**

预期增益（待验证）：
- 成功率：+2–5 个绝对点（最后一步修复 + 干扰恢复 + 泛化增广）；
- 步骤分：+3–8 分（里程碑切换/成功即停/候选选择）；
- 时延：p95 控制在 chunk 时长以内（chunk 8–15 @30fps ≈ 267–500ms），多端口批处理提升吞吐；
- 合规：单模型、单检查点、无任务级路由；辅助头可关断回退。

## 6. 风险与回退（Top 8）

| 风险 | 缓解 | 回退 |
|---|---|---|
| 单模型合规解释 | 一个 checkpoint；辅助头共享 backbone；不按任务选模型；文档说明 | 关闭辅助头，仅用 WLA 原 action expert |
| 进度弱标注噪声 | 夹爪事件 + 语言对齐 + 人工子集；单调/置信度约束 | 退回成功二分类/无进度头 |
| 腕眼遮挡/模糊 | 仅作门控；高位相机兜底；阈值保守 | 退回开环 VLA |
| 时延/尾延迟 | 固定候选数、动态 batch、计划缓存、p99 压测 | 退回缓存计划/hold |
| 增广域 gap | 保守混合、真实数据优先、离线筛选 | 关闭增广，仅用原始数据 |
| 人为干扰恢复数据不足 | 进度回退检测 + 重规划 + 原语；少量遥操作补充（若允许） | 短 chunk + 保守重试 |
| 相机/动作映射错 | COMPAT 先行，官方 client 回放 | 只用挑战观测可用模态 |
| 榜单快照非最终 | 以绝对增益为目标，不赌排名 | 持续跟踪官方更新 |

## 7. 本轮结论

**最值得押注的一句话**：不是再换一个更大的 VLA，而是把官方评分点变成模型内的**里程碑进度头**，用它驱动**最后一步的腕眼闭环修复与成功即停**——这是当前 29.7%→更高成功率最直接、最合规、最可验证的杠杆。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot-V3 / CARE-VLA v1 产物：单模型、评分点进度、腕眼闭环、逻辑云边

## 0. 版本与继承

**版本**：UniBot-V3 / CARE-VLA v1（从 UniBot-V2 / SC2M-6 收敛）。
**保留**：层次化任务分解 → 官方评分点里程碑；在线自适应 → 进度/停滞/回退检测；多端口服务 → 共享后端 + 状态隔离。
**剪除**：1kHz 关节环/力矩/SPAC/JIC/CBF；未证实的 MuJoCo/Brax 接口与子任务标注；有“多模型混合”合规风险的材料板路由；把步骤分当并列主指标。
**新增**：官方评分点弱监督进度头（RGPM）；腕眼跨视角一致性（W-XVC）；逻辑云边计划缓存/多端口批处理（LCES）；五轴定向增广（GS）；P0 兼容性 harness（COMPAT）。
**来源约定**：本文外部事实均来自 §11 链接，检索日期 2026-12-07；未标注的量化结论为基于这些来源的推算/假设，需在真机验证。

## 1. 名称与一句话

**CARE-VLA v1** = **C**alibration-aware（腕眼一致性） + **A**ction-progress（评分点里程碑） + **R**ecovery/Replanning（干扰恢复） + **E**dge-cloud（逻辑云边分层推理）。

**一句话**：以 **UnifoLM-WLA-1.0-Base 的单个检查点**为底座，用 32 个任务的官方评分点训练里程碑进度头，用腕眼跨视角一致性驱动最后一步修复，用逻辑云边分层推理保证 N 端口下的时延稳定；所有学习模块共享同一个 backbone/checkpoint，不做任务级模型路由。

## 2. 合规性声明（单模型）

1. **一个策略类、一个检查点、一个权重版本**：所有任务共用同一套权重；不按任务 ID/语言选择不同模型；不调用外部模型 API。
2. **慢 VLM + 快 action expert 是同一个 WLA 模型的两个推理阶段**，不是两个策略；二者联合训练/同一 checkpoint，计划缓存只是同一模型内部特征的复用。
3. **RGPM / W-XVC 是共享 backbone 上的辅助头**；推理时可关断，关断后退化为原生 WLA action expert。
4. **非学习组件**（视觉伺服控制器、hold 原语、调度器）是控制/服务包装，不是任务专用模型；不参与“按任务选模型”。
5. **多端口共享后端**是官方 README 明确支持的部署方式（Approach 2），每端口仅做 session 隔离。
6. 提交前提供一页“单模型合规说明”：模型图、检查点 hash、辅助头开关、无外部调用声明。

## 3. 系统总览

```text
Observation (4 cameras + arm/EE/gripper/lower_body + language + history)
        │
        ▼
┌────────────────── COMPAT ──────────────────┐
│ camera map / action-space map / normalize  │
│ temporal stack / resize / shape validation │
└────────────────────┬───────────────────────┘
                     ▼
        ┌────────────────────────────┐
        │ Shared WLA backbone        │
        │  ER-1 4B VLM (LoRA)        │
        │  + MMDiT action expert     │
        └───────┬──────────┬─────────┘
                │          │
     slow plan  │          │  fast chunk
     (every Kp  │          │  (every call)
      chunks or │          │
      event)    ▼          ▼
        ┌──────────┐  ┌──────────────────┐
        │ z_plan   │  │ candidate chunks │
        │ cache    │  │ (K fixed seeds)  │
        └────┬─────┘  └────────┬─────────┘
             │                 │
             ▼                 ▼
     ┌─────────────┐   ┌─────────────────────┐
     │ RGPM        │   │ W-XVC               │
     │ progress /  │   │ wrist flow /        │
     │ success /   │   │ consistency         │
     │ stall/regress│  └─────────┬───────────┘
     └──────┬──────┘             │
            └────────┬───────────┘
                     ▼
          ┌─────────────────────┐
          │ Selector            │
          │ progress + success  │
          │ + consistency       │
          │ + smoothness        │
          └──────────┬──────────┘
                     ▼
          ┌─────────────────────┐
          │ Action chunk        │
          │ (EE absolute + grip │
          │  + pivot)           │
          └──────────┬──────────┘
                     ▼
          ┌─────────────────────┐
          │ LCES scheduler      │
          │ N ports / batching  │
          │ latency budget      │
          │ per-port isolation  │
          └─────────────────────┘
```

**回退链**：任一辅助头异常 → 原生 WLA action expert；计划缓存过期 → 立即刷新；时延超预算 → 执行缓存/上一块安全动作；腕眼不可用 → 高位相机 + 开环 VLA。

## 4. 形式化定义

### 4.1 任务与里程碑

- 任务 \(k \in \{1,\dots,32\}\)，官方评分点 \(m_{k,1},\dots,m_{k,S_k}\)，\(S_k \in \{2,3,4,5\}\)，权重 \(w_{k,s}\)，\(\sum_s w_{k,s}=100\)。
- 演示 \(e\)：帧 \(o_{1:T}\)，动作 \(a_{1:T}\)，语言 \(\ell_k\)。
- 里程碑完成标签 \(y_t \in \{0,\dots,S_k\}\)：到时刻 \(t\) 已完成的评分点数。
- 弱标注函数 \(\hat y_t = L(o_{1:t}, a_{1:t}, \ell_k)\)：夹爪开合事件 + 物体接触/放置检测 + 语言-视频单调对齐 + 少量人工校验。

### 4.2 相对 EE 动作（与 WLA 对齐）

WLA 使用相对 SE(3) 动作；挑战要求 base 系绝对 EE 位姿。定义：

\[
\Delta T_{t,k} = \exp(\hat\xi_{t,k}) \in SE(3),\qquad
\hat T^{B}_{t+k} = T^{B}_{t}\,\Delta T_{t,k}
\]

- 训练目标：相对 xyz + rotvec（6D），按 WLA `robot_action_state_processing` 的 `rel_norm_type` 归一化。
- 推理输出：用当前 `observation.state.*_ee_pose_gripper_base` 左乘相对变换，再转 rpy，写入 `action.*_ee_pose_gripper_base`。
- 这样对 base 系漂移/全局标定误差不敏感；joint 空间只做辅助 loss，不作为主控制空间。
- `pivot` 7D：统计显示桌面任务中近似常数（HangCup 的 pivot 仅高度维有 0.006 标准差）；初始化用数据集均值 + 学习小残差，避免无意义抖动。

### 4.3 里程碑进度头（RGPM）

\[
h_t = f_\theta(o_{1:t}, \ell_k, z_{\text{plan}}),\qquad
q_{t,s} = P(y_t \ge s \mid o_{1:t}),\ s=1,\dots,S_k
\]

- 输出 \(S_k\) 个累积概率，强制单调 \(q_{t,1}\ge q_{t,2}\ge\dots\ge q_{t,S_k}\)（cumulative sigmoid / 单调重参数化）。
- 进度 \(\rho_t = \sum_{s=1}^{S_k} q_{t,s} / S_k\)；成功概率 \(p^{\text{succ}}_t = q_{t,S_k}\)。
- 对双手任务，额外输出 bimanual role token \(r_t \in \{\text{左稳定/右操作},\text{右稳定/左操作},\text{交换}\}\)，用夹爪事件与双臂运动量弱标注，作为 action expert 的条件；目标是把“谁稳住、谁操作”显式化，减少双手抢同一物体/同时移动导致的失败。
- 损失：

\[
\mathcal L_{\text{RGPM}} =
\text{BCE}(q_{t,s}, \mathbb 1[\hat y_t \ge s])
+ \lambda_m \sum_s \max(0, q_{t,s+1}-q_{t,s})
+ \lambda_t \|\rho_t-\rho_{t-1}\|^2
+ \lambda_s \text{BCE}(p^{\text{succ}}_t, y^{\text{succ}})
\]

- 弱标签来源：
  1. **夹爪事件**：close→抓取/操作里程碑；open→放置/释放里程碑；对 2 步任务几乎直接可用。
  2. **物体接触/位移**：用轻量分割/光流检测目标物体与夹爪的相对运动；接触后开始、离开后结束。
  3. **语言-视频对齐**：用 UnifoLM-ER-1 / CLIP 特征对评分点文本与帧做单调对齐（DTW），生成伪边界。
  4. **人工子集**：每任务 5 个 episode（共 160 个）标注边界，用于校准与阈值选择。
- 推理用途：
  - **成功即停**：\(p^{\text{succ}}_t > \tau_s\) 连续 2 个 chunk → 输出 hold 块（当前 EE 位姿 + 当前夹爪 + pivot），避免完成后继续动作把任务做坏。
  - **停滞**：\(\rho_t - \rho_{t-N} < \epsilon\) 连续 \(N\) 个 chunk → 触发重规划/恢复原语。
  - **回退**：\(\rho_t < \rho_{t-1} - \delta\) → 检测到人为干扰/任务被破坏 → 立即重规划。
  - **候选选择**：见 4.5。

### 4.4 腕眼跨视角一致性（W-XVC）

- 腕部图像 \(I^w_t\)，EE 位姿 \(T_t\)，计划块 \(\hat a_{t:t+H}\)。
- 预期腕部光流 \(\hat F^w_t = g_\phi(I^w_t, T_t, \hat a_{t:t+H})\)；实际光流 \(F^w_t = \text{Flow}(I^w_t, I^w_{t+1})\)。
- 一致性 \(c_t = \exp(-\| \hat F^w_t - F^w_t \|_1 / \sigma)\)。
- 训练：自监督（连续腕帧 + EE 位姿），动作扰动作为负样本做对比学习；无需人工标签。
- 手眼变换 \(T^E_C\)：优先用 URDF/数据标定；若未知，学习线性流雅可比 \(J\)，使 \(F^w \approx J\,\Delta\xi\)。
- 复用 WLA 的 ER-Flow dynamic-region token 作为场景变化/人为干扰的辅助特征；当动态区域预测与腕眼一致性同时异常时，提高重规划优先级。
- 用途：
  - **门控**：\(c_t < \tau_c\) 连续 \(M\) 个 chunk → 进入精度模式/重规划。
  - **最后一步视觉伺服**：当 RGPM 显示只剩最后里程碑且 \(c_t\) 低时，用腕部目标关键点（插头/孔/拉链/锁）做图像空间误差反馈，生成小步 EE 修正；这是非学习控制器，作为 action chunk 的前几步，剩余步 hold。
  - **跨视角校验**：高位相机检测到的物体位置与腕部预测不一致时，优先相信腕部近距离视图；高位相机做全局兜底。

### 4.5 候选块选择

固定候选数 \(K\)（默认 1；时延预算允许时 2；最多 4），固定随机种子，保证时延稳定、动作规律：

\[
J(\hat a^{(i)}) =
\alpha\,\Delta\rho^{(i)}
+ \beta\,p^{\text{succ}(i)}
+ \gamma\,c^{(i)}
+ \delta\,\text{smooth}(\hat a^{(i)})
- \eta\,\|\hat a^{(i)} - a_{\text{prev}}\|_2
\]

- 选 \(i^\ast = \arg\max_i J\)；若 \(\max_i J < \tau_J\)，输出 hold 或触发重规划。
- 不做无上限 best-of-N，避免时延抖动和动作异常；K 与种子写入配置并可复现。

### 4.6 逻辑云边调度

- **慢计划**：VLM 每 \(K_p\) 个 chunk 或事件（进度停滞/回退、腕眼不一致、场景突变）刷新一次 \(z_{\text{plan}}\)。
- **快执行**：action expert 每次 `get_action` 都运行，消费缓存的 \(z_{\text{plan}}\) + 当前本体/腕部特征。
- **多端口**：共享后端，动态 batch \(B\le B_{\max}\)，每端口独立 session；等待超过预算 \(L\) 时用缓存计划/上一块安全动作。
- **时延目标**：\(p95 \le H/30\) 秒（H=8→267ms；H=15→500ms）；p99 超预算时降 K/降刷新率/降分辨率。

## 5. 数据与训练管线

### 5.1 Stage 0：COMPAT（必须先做）

1. 下载 2–3 个任务（HangCup、FoldTowel、PlugCharger）。
2. 建立相机映射假设并用官方 client 回放验证：
   - `head_stereo_left → cam_left_high`
   - `head_stereo_right → cam_right_high`
   - `wrist_left → cam_left_wrist`
   - `wrist_right → cam_right_wrist`
3. 用 `example_env.py` 的 spec 检查 shape/dtype/时序；用 `run_client.py` 做端到端 token/action 校验。
4. 记录单帧传输、图像 resize、历史堆叠、模型前向的端到端时延。
5. 输出 `compat/camera_map.yaml`、`compat/replay_report.md`、`compat/latency_baseline.json`。

### 5.2 预处理

- 30fps；动作块 \(H \in \{8,10,15,30\}\) 做课程/消融；默认 10–15。
- 历史堆叠：图像 2–4 帧（如 `[-4,-2,0]`），状态 4 帧（`[-4,-2,0]` 或 `[-10,-5,-2,0]`）；语言 `[0]`。
- 分辨率：高位 240×320，腕部 160×160（或 128×128）；先保证腕部细节，再降高位。
- 语言：官方英文/中文指令为主；加同义改写，但不改变任务语义。
- 动作：相对 EE 6D + gripper + pivot；按数据集统计归一化；EE 用相对 z-score，gripper 用 minmax。
- 划分：按 episode 划分 train/val；若官方泛化数据不可得，用任务卡五轴合成做 val，并保留真实 held-out episode。

### 5.3 Stage 1：WLA 底座 SFT

- 初始化 `unitreerobotics/UnifoLM-WLA-1.0-Base`（6B）。
- VLM 侧 LoRA（r=16–32），action expert 全参或 LoRA；bf16 + gradient checkpointing。
- 损失：动作 flow matching / L1 + 辅助 joint loss + 语言 grounding（可选）。
- 训练数据：32 任务混合采样，按任务难度/数据量做温度采样，避免 Easy 任务主导。
- 评估：离线动作 L1/旋转误差；官方 client 回放；每任务 20 个 held-out episode。

### 5.4 Stage 2：RGPM

1. 解析 32 个 `info.json`，生成 `rubrics.json`：任务、评分点、权重、泛化备注。
2. 规则弱标注：
   - 夹爪事件阈值（开/合）从数据统计得到；
   - 目标物体接触/位移用轻量分割+光流；
   - 语言-视频单调对齐用 ER-1/CLIP 特征 + DTW。
3. 人工校验 160 个 episode（5/任务），修正边界，得到 `milestone_labels_val.json`。
4. 训练进度头：2 层 Transformer/MLP，输入 VLM 池化特征 + 本体 + 语言；单调约束；温度校准。
5. 指标：里程碑 F1、边界 MAE、成功 AUC、停滞/回退检测的 precision/recall。
6. 阈值 \(\tau_s,\epsilon,\delta\) 在 val 上选，按任务难度分层。

### 5.5 Stage 3：W-XVC

- 数据：腕部视频 + EE 位姿 + 动作；连续帧对。
- 模型：轻量 flow predictor（如 4 层 CNN/Transformer，<50M）或复用 VLM 视觉特征 + 小解码头。
- 损失：光流 L1 + 对比（正确动作 vs 扰动动作）+ 时序平滑。
- 评估：流误差、一致性分数的正/负样本 AUC、遮挡子集鲁棒性。
- 集成：只在最后里程碑/低一致性时启用精度模式；不影响常规 chunk。

### 5.6 Stage 4：五轴定向增广（GS）

| 轴 | 合成方法 | 训练用途 | 风险控制 |
|---|---|---|---|
| 位置 | 2D 平移/旋转 + 3D 目标位置扰动；保持相对动作 | 目标重定位、相对动作鲁棒性 | 不改变任务语义；人工抽检 |
| 干扰物 | 分割 copy-paste 无关物体；随机摆放 | 语言 grounding、抗干扰 | 不遮挡目标关键区域 |
| 背景 | 桌布颜色/纹理/光照风格化 | 视觉域鲁棒 | 保留接触阴影/几何 |
| 未见物品 | 同类别不同颜色/形状/材质替换（任务卡备注） | 类别级 affordance | 用分割+扩散，人工筛选 |
| 人为干扰 | 干预回放：移动物体/合上/拿走/拉回；截断后重规划 | 进度回退检测、恢复 | 仅用观测/进度监督，不强行用原动作监督 |

- 混合比例：真实数据 ≥70%，合成 ≤30%；先小规模验证，再逐步加。
- 对人为干扰，优先训练“检测+重规划”，不伪造恢复动作；若允许少量遥操作，再补 1–2 小时恢复数据。

### 5.7 Stage 5：时延优化

- FP8/INT8 量化、FlashAttention、CUDA graphs、TensorRT（若可用）。
- 计划缓存：VLM 每 Kp 个 chunk 跑一次；action expert 每 chunk 跑。
- 多端口 batch：动态 batch + 固定最大 batch；p99 压测。
- 分辨率/历史帧消融：在精度损失 <1% 的前提下降低传输/前向成本。
- 若 p95 仍超预算：优先增大 H（8→15），其次降 K，最后降分辨率；保持动作平滑。

## 6. 推理伪代码

```python
class CAREVLAPolicy:
    def __init__(self, cfg):
        self.cfg = cfg
        self.token = os.environ["UNIBOT_SUBMISSION_TOKEN"]
        self.control_space = "ee"          # primary; joint fallback
        self.H = cfg.chunk_size            # 8..15
        self.model = load_wla(cfg.ckpt)    # one checkpoint
        self.rgpm = load_head(cfg.rgpm)
        self.wxvc = load_head(cfg.wxvc)
        self.reset()

    @property
    def metadata(self):
        return {
            "control_space": self.control_space,
            "obs_delta_indices": {
                "observation.language": [0],
                "observation.images.cam_left_high": [-4, -2, 0],
                "observation.images.cam_right_high": [-4, -2, 0],
                "observation.images.cam_left_wrist": [-4, -2, 0],
                "observation.images.cam_right_wrist": [-4, -2, 0],
                "observation.state.left_arm": [-4, -2, 0],
                "observation.state.right_arm": [-4, -2, 0],
                "observation.state.left_ee_pose_gripper_base": [-4, -2, 0],
                "observation.state.right_ee_pose_gripper_base": [-4, -2, 0],
                "observation.state.left_gripper": [-4, -2, 0],
                "observation.state.right_gripper": [-4, -2, 0],
                "observation.state.lower_body": [-4, -2, 0],
            },
            "image_resize": {
                "observation.images.cam_left_high": [240, 320],
                "observation.images.cam_right_high": [240, 320],
                "observation.images.cam_left_wrist": [160, 160],
                "observation.images.cam_right_wrist": [160, 160],
            },
            "action_chunk_size": self.H,
            "token": self.token,
        }

    def reset(self):
        self.buf = deque(maxlen=16)
        self.z_plan = None
        self.plan_age = 0
        self.progress_hist = []
        self.last_action = None
        self.hold = False

    def get_action(self, obs):
        x = self.preprocess(obs)                  # COMPAT + normalize
        self.buf.append(x)

        if self.z_plan is None:
            self.z_plan = self.model.vlm_plan(x, obs["observation.language"])
            self.plan_age = 0

        rho, p_succ = self.rgpm(x, self.z_plan)
        c_prev = self.wxvc(x, self.last_action)   # wrist consistency for gating

        if self.should_refresh(rho, c_prev, x):
            self.z_plan = self.model.vlm_plan(x, obs["observation.language"])
            self.plan_age = 0
        self.plan_age += 1

        if p_succ > self.cfg.tau_success and self.progress_hist[-2:] == [rho, rho]:
            self.hold = True
        if self.hold:
            return self.hold_chunk(obs)

        cands = self.model.action_expert(x, self.z_plan, K=self.cfg.K)
        best = max(cands, key=lambda a: self.score(a, x, rho, p_succ))
        if self.score(best, x, rho, p_succ) < self.cfg.tau_J:
            self.hold = True
            return self.hold_chunk(obs)

        self.progress_hist.append(rho)
        self.last_action = best
        return self.to_action_dict(best, obs)

    def should_refresh(self, rho, c, x):
        if self.z_plan is None:
            return True
        if self.plan_age >= self.cfg.Kp:
            return True
        if len(self.progress_hist) >= self.cfg.N_stall and \
           rho - self.progress_hist[-self.cfg.N_stall] < self.cfg.eps:
            return True
        if len(self.progress_hist) >= 2 and \
           rho < self.progress_hist[-1] - self.cfg.delta:
            return True
        if c < self.cfg.tau_c:
            return True
        return False

    def score(self, a, x, rho, p_succ):
        c_i = self.wxvc(x, a)                    # per-candidate consistency
        return (self.cfg.alpha * self.rgpm.delta_rho(x, a)
                + self.cfg.beta * p_succ
                + self.cfg.gamma * c_i
                + self.cfg.delta * smoothness(a)
                - self.cfg.eta * dist(a, self.last_action))

    def hold_chunk(self, obs):
        T = self.H
        ee_l = np.tile(obs["observation.state.left_ee_pose_gripper_base"][-1], (T, 1))
        ee_r = np.tile(obs["observation.state.right_ee_pose_gripper_base"][-1], (T, 1))
        grip_l = np.tile(obs["observation.state.left_gripper"][-1], (T, 1))
        grip_r = np.tile(obs["observation.state.right_gripper"][-1], (T, 1))
        pivot = np.tile(self.cfg.pivot_mean, (T, 1))
        return {
            "meta.token": self.token,
            "action.left_ee_pose_gripper_base": ee_l.astype(np.float32),
            "action.right_ee_pose_gripper_base": ee_r.astype(np.float32),
            "action.left_gripper": grip_l.astype(np.float32),
            "action.right_gripper": grip_r.astype(np.float32),
            "action.pivot": pivot.astype(np.float32),
        }
```

**说明**：
- `rgpm.delta_rho(x, a)` 是“执行该候选块后进度增量的预测”；训练时用相邻 chunk 的标签差监督。
- `hold_chunk` 保持当前 EE/夹爪/pivot；若夹爪需要保持抓取，使用当前 gripper 值，不切换到 0。
- `control_space="ee"` 为主；若官方或客户端对 EE 支持有差异，切 `joint`，用辅助 joint head 输出绝对关节目标。

## 7. 服务端伪代码

```python
class PortSession:
    def __init__(self, backend, token):
        self.backend = backend
        self.policy = CAREVLAPolicy(...)   # per-port state, shared weights
        self.token = token

    def reset(self):
        self.policy.reset()

    def get_action(self, obs):
        return self.policy.get_action(obs)


class SharedBackend:
    def __init__(self, model, max_batch=4, latency_budget=0.25):
        self.model = model
        self.q = asyncio.Queue()
        self.max_batch = max_batch
        self.latency_budget = latency_budget
        self.metrics = Metrics()

    async def infer(self, request):
        await self.q.put(request)
        return await request.future

    async def loop(self):
        while True:
            batch = await self._collect(self.max_batch, self.latency_budget)
            try:
                outputs = self.model.batch_forward([b.x for b in batch])
                for b, y in zip(batch, outputs):
                    b.future.set_result(y)
            except Exception as e:
                for b in batch:
                    b.future.set_exception(e)


async def serve(ports, backend):
    servers = []
    for p in ports:
        session = PortSession(backend, token)
        servers.append(await start_ws_server(p, session))
    await asyncio.gather(*servers)
```

**调度要点**：
- `_collect` 最多等 `latency_budget`，凑不满 batch 也发；避免尾延迟。
- 每端口一个 `PortSession`，`reset` 清空该端口所有状态；禁止跨端口共享 buffer。
- 失败回退：模型异常/超时 → 返回上一块安全动作或 hold；记录 `fallback_count`。
- 监控：p50/p95/p99、batch size、队列长度、fallback、动作范数/异常值；与官方“交互质量”对齐。

## 8. 实验矩阵

| 编号 | 实验 | 目的 | 数据/指标 |
|---|---|---|---|
| E0 | COMPAT 回放 | 验证相机/动作/时序/时延 | 2–3 任务；shape/dtype/时延 |
| E1 | 离线动作/进度 | 底座 SFT + RGPM + W-XVC 是否可学 | 动作 L1/旋转误差、里程碑 F1、成功 AUC |
| E2 | 回放/扰动 | 五轴合成与干扰恢复 | held-out episode；进度/恢复率 |
| E3 | 真机 32×10 | 最终排名指标 | 成功率、步骤分、泛化轴分解 |
| E4 | 消融 | 每个模块的增益 | base / +RGPM / +W-XVC / +LCES / +GS |
| E5 | 时延 | 是否满足 chunk 预算 | p50/p95/p99、batch、fallback |
| E6 | 合规 | 单模型/无外部调用 | 检查点 hash、辅助头开关、日志 |

**基线**：WLA-1.0-Base zero-shot；WLA-1.0 SFT；VLA-0 SFT；榜单前 8（若可复现/可获取）。
**成功标准**：相对最强基线 +2% 绝对成功率；步骤分 +3；p95 时延 < H/30；动作异常率不升；无合规告警。

## 9. 风险/回退表

| 编号 | 风险 | 触发信号 | 缓解 | 回退 |
|---|---|---|---|---|
| R1 | 单模型合规解释 | 官方质疑辅助头 | 单 checkpoint、共享 backbone、文档、辅助头可关 | 关闭 RGPM/W-XVC，仅 WLA |
| R2 | 进度弱标注噪声 | val F1 低 | 人工子集、单调约束、置信度加权 | 成功二分类/无进度头 |
| R3 | 腕眼遮挡/模糊 | 一致性低但视觉正常 | 仅门控、阈值保守、高位兜底 | 开环 VLA |
| R4 | 时延尾延迟 | p99 > H/30 | 固定 K、动态 batch、计划缓存、降分辨率 | 缓存计划/hold |
| R5 | 增广域 gap | 合成 val 好、真实 val 差 | 降合成比例、真实优先、离线筛选 | 关闭 GS |
| R6 | 人为干扰恢复不足 | 回退检测多、恢复率低 | 短 chunk、重规划、恢复原语 | 保守重试/hold |
| R7 | 相机映射错 | 回放画面/动作不对 | COMPAT 先行、官方 client 校验 | 只用挑战可用模态 |
| R8 | EE 控制空间差异 | 动作被拒/抖动 | joint 辅助头、切换 control_space | joint 空间 |
| R9 | 进度头过拟合任务 | 跨任务 F1 掉 | 任务 embedding 共享、跨任务训练、正则 | 任务无关成功头 |
| R10 | 候选选择导致动作异常 | 动作范数/方差异常 | 固定 K/种子、平滑惩罚、异常检测 | K=1，仅 hold/replan |
| R11 | 榜单/规则更新 | 官方页面变化 | 每周复核、配置化 | 以官方最新为准 |
| R12 | 多端口状态泄漏 | 跨端口行为异常 | 每端口 session、reset 清空、隔离测试 | 每端口独立进程 |

## 10. 交付物

```text
care_vla/
├── compat/
│   ├── camera_map.yaml
│   ├── replay_dataset.py
│   ├── validate_shapes.py
│   └── latency_bench.py
├── train/
│   ├── sft_wla.py
│   ├── progress_head.py
│   ├── wrist_eye.py
│   ├── augment_five_axes.py
│   └── configs/
│       ├── base.yaml
│       ├── chunk10.yaml
│       └── chunk15.yaml
├── serve/
│   ├── policy.py
│   ├── backend.py
│   ├── scheduler.py
│   └── monitor.py
├── eval/
│   ├── offline_metrics.py
│   ├── ablation.py
│   └── real_protocol.md
└── reports/
    ├── diagnosis.md
    ├── ablation.md
    └── latency.md
```

**里程碑**：
- W1：COMPAT + 数据回放 + 时延基线。
- W2–W3：WLA SFT + 离线动作评估。
- W4：RGPM 弱标注 + 训练 + 校准。
- W5：W-XVC + 精度模式。
- W6：LCES 多端口 + 压测。
- W7：GS 五轴 + 消融。
- W8：真机 32×10 + 报告。

## 11. 参考来源（检索日期 2026-12-07）

1. UniBot 官网首页/任务页/排行榜：https://unibot.unitree.com/ 、https://unibot.unitree.com/challenges.html 、https://unibot.unitree.com/leaderboard.html
2. 参赛手册（中）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh
3. Participant Handbook（英）：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh
4. 提交模板与接口：https://github.com/unitreerobotics/unibot_submission
5. 数据集集合：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
6. HangCup 数据统计：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/blob/main/meta/stats.json
7. 任务卡示例：https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json?v=2026-07 （其余 31 个同构 URL）
8. UnifoLM-WLA-1.0：https://unigen-x.github.io/unifolm-wla.github.io/ 、https://github.com/unitreerobotics/unifolm-wla
9. WLA 动作/状态规范：https://github.com/unitreerobotics/unifolm-wla/blob/main/docs/robot_action_state_processing_en.md
10. WLA 训练文档：https://github.com/unitreerobotics/unifolm-wla/blob/main/docs/train_action_expert_en.md
11. UnifoLM-VLA-0：https://unigen-x.github.io/unifolm-vla.github.io/
12. WLA-1.0-Base 权重：https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base
<!-- ARTIFACT:END -->
