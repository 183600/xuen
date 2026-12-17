<!-- IDEA:START -->
# 想法区 · U57（灵感词：真实世界泛化 / 创新点 / 任务规划）

> 灵感驱动研究循环 · 本轮（2026-12-17）· 模拟人类研究者思考过程 · 承接 U56 · 赛事锚定：UniBot-V1 世界挑战赛（宇树科技）

## 先核查，后推进（检索核查 2026-12-17；完整证据表见产物区 §0）

- 排行榜出现可核验快照（搜索索引，2026-12-17；直接抓 HTML 仍显示「Coming Soon」，待登录/前端二次确认）：前 8 名成功率 20.5%–29.7%，步骤分 28.1–39.0；榜首 MolmoAct/DexHacker 29.7% / 39.0，与用户给定「榜首<30%」一致；第三名 DreamZero 27.9% / 37.9。关键算术：前 8 名平均成功率 25.2%、平均步骤分 33.8%，步骤分高出成功率 8.6 分；按「成功=100 分、失败只有部分进展」反推，失败集平均仍拿到约 13–15 分（榜首约 13.2）。**步骤分不是成功率的附庸，失败救援有直接分数价值。**
- Runs 页搜索快照给出 8 条单任务记录（如 WALLOSS Remove Pinned Note 40.3% / 55.0；spirit Stack Cups 35.5% / 47.1；gr00t Fruit Basket Collection 24.5% / 33.6）。注意 Runs 任务名与 HF 数据集任务名不完全同名（Fruit Basket Collection↔FruitCollection 等），映射需人工核。
- 头部方案公开做法已核到：MolmoAct2（Molmo2-ER + flow-matching 动作专家 + depth token；自曝「一次规划 10–30 步整批盲执行」）；WALL-OSS-0.5（4B VLA、单帧输入、无时序记忆、固定 26 维动作）；DreamZero（14B 视频扩散 WAM、7Hz 闭环，但失败多来自视频生成误差）；Spirit-v1.5（Qwen3-VL-4B + DiT）；GigaBrain-0.7（三系统：动作/规划/世界价值模型，37k 小时、16 构型）；GR00T N1.6（Cosmos-2B + 32 层 DiT，相对动作误差累积）。
- 规则手册仍在飞书（未人工核读）；Profile 页直接核实：有「计分多任务（32 任务、入榜）」和「不计分单任务调试（1 任务、不入榜）」两种评测模式，可做低成本单任务消融；账号邮件申请、需预约时段。
- 接口硬约束仍在：4 路 RGB + 本体状态，无力矩/电流；`action_chunk_size=T_a` 提交时固定、整块执行完才再次调用 `get_action`；N 个连续端口；§6 会记录并可能公示逐步延迟、延迟波动与动作统计规律。
- 文献侧：RePlan-VLA（2026-11）已证「冻结 VLA + 规划器 + 进度估计器」可不重训提升长程任务；APE（2026-12）用多 VLM 代理诊断何时/为何/何处失败；PACE（2026-12）把进度内化进 VLA 并用 audit residual 检测失配；自适应 chunking（AAC/DVAC/SV-VLA/BCP 等）研究很多，但**本赛事 API 固定 T_a 且整块执行，不能直接套用**；位置控制机械臂的外力矩可由动量/EKF 观测器从跟踪残差估计，支持 I562 的物理可行性。

## 直觉驱动（从 U56 学到的，以及本轮转向）

U56 的「指令-状态残差力觉代理 + 块内塑形」方向对，但小看了两个更大的杠杆：

1. **步骤分是可运营的目标**：失败不是 0 分，失败集平均 13–15 分，且步骤分差 8.6 分。任何能在失败前保住已得进展、重试/跳过/收势的策略，都在直接加分——头部 VLA 只优化动作克隆，没有显式优化「最终步骤分」。
2. **任务规划必须锚定官方得分点，且在 chunk 边界闭环**：头部方案要么一次性执行 10–30 步（MolmoAct2 自曝盲区），要么单帧无时序（WALL-OSS-0.5），要么世界模型在接触段视频误差放大（DreamZero）。GigaBrain-0.7 有三系统规划，但仍未与「每任务得分点」对齐，也没有接触残差作为验证证据。
3. **API 约束反而定义新创新空间**：`T_a` 不能中途变，但可以在块内做「软截断安全尾」（前段有效动作 + 后段平滑保持/退回），牺牲一点时间换「不把已得步骤分打翻」；自适应 chunking 文献能提前重规划，本赛题不能，只能这样合法降损。

本轮**不推倒重来**：保留 U56 的 I562（残差接触证据）并降为「证据通道」而非唯一押注；把 I563 并入 I571、I565 并入 I572、I566 升级为 I575、I564 降为 I573/I574 的数据回路；冻结 I567/I568 为工程卫生项（必须做但不占创新点预算）。新增以「步骤锚规划」为主轴的 SCOPE 引擎。

## 三个灵感词的修正路径

**1. 真实世界泛化 → 目标条件化 + 五轴偏移监测（I571/I573/I561）**

头部 VLA 在五轴（位置/干扰物/背景/未见物品/人为干扰）上的退化，用「更鲁棒的表征 + 在线自检」而不是只堆数据：
- 从 32k 条成功示范切出「阶段关键帧原型」，策略输入不只当前图像+原语言，还带**下一子目标关键帧/航点** $g_t$（目标条件化），把「绝对位置/外观记忆」改成「相对目标推进」；
- 轴偏移监测 $\sigma_t$ 用当前图像嵌入到 demo 子目标原型的距离 + 人手/遮挡检测 + 残差尖峰；$\sigma_t$ 高时降低视觉信任、提高残差接触与验证权重、更早软截断；
- I561 五轴对齐增强只服务于验证器/目标条件化策略的**轴不变性训练**（背景/干扰物/位置变化保标签；未见物品用形状族；人为干扰用剧本回放），不再追求全量域随机化。

**2. 创新点 → 把「得分点」变成可计算的一等对象（I569/I572/I575）**

- 从每任务 ~970–1533 条示范自动分割阶段并聚类成**步骤锚图** $G_\tau=(V,E,w)$，作为官方 Scoring Steps 的代理（P0 人工核读飞书后对齐官方权重）；
- 在线维护进度信念 $p_t$ 与故障诊断（何时/为何/从哪里恢复），在 chunk 边界做**得分预算规划**：推进 / 重抓重试 / 跳过不可达子目标去拿后续分 / 安全收势保分；
- 固定 $T_a$ 下用**软截断安全尾**避免执行过期危险动作（不是提前重规划——下一次调用仍要等整块走完，必须诚实标明这个限制与空闲成本）。

**3. 任务规划 → 规划-验证-执行闭环（SCOPE，I569–I575）**

在线循环（每次 `get_action` = 一个 chunk 边界）：
$$\text{观测/历史}\to \text{残差接触状态 }q_t \to \text{进度信念 }p_t \to \text{轴偏移 }\sigma_t \to \text{得分预算规划}\to \text{目标条件化 VLA 出块}\to \text{软截断安全尾}.$$
规划不靠自由生成长文本（延迟与幻觉不可控），而靠**检索示范子目标图 + 轻量验证器 + 规则/价值阈值**，目标是把延迟压在 §6 可接受范围内。

## 问题归纳（U57 新增/更新 1–9）

1. **步骤分被浪费**：失败集平均仍拿 13–15 分（由榜首 29.7%/39.0 等反推），但头部策略没有针对最终步骤分的重试/跳过/保分机制。
2. **固定块盲执行 + 自适应 chunking 不可直接用**：T_a 固定、整块执行；文献的自适应 horizon 不能直接部署，只能全局选 T_a + 块内软截断。
3. **规划与得分点脱节**：MolmoAct2/DreamZero 等隐式规划，GigaBrain-0.7 有三系统但未对齐评分步骤；没有「哪一步失败、值多少分、是否可跳过」的结构化状态。
4. **接触阶段证据缺失**：WALL-OSS-0.5 单帧、DreamZero 视频误差、所有观测无力矩；接触失败在纯视觉下到下一块才知道。
5. **五轴分布偏移无在线自检**：固定推理参数，背景/未见物品/干扰物变化时不能调整验证信任度与保守度。
6. **32k 示范只用于动作克隆**：没有把成功轨迹转成「子目标条件化 + 进度监督 + 负例」数据。
7. **规则未核读**：官方 Scoring Steps 定义在飞书（未抓到）；得分点代理权重与五轴官方命名需 P0 人工审计。
8. **延迟/动作审计约束**：重型 VLM 规划器每步调用不可行；验证器必须缓存/分块运行，动作必须平滑、无异常离群值。
9. **榜单双源不一致**：搜索快照有 8 行、直接抓页是 Coming Soon；名称与分数需登录二次确认，不能只赌快照。

## 解法构想（一行版；完整清单见产物区 §3）

- I561 AxisAlignedAugmentation 五轴对齐增强（保留，收窄为子目标/验证器轴不变性训练）
- I562 ResidualForceProxy 指令-状态残差接触证据（保留深化，作为验证器证据通道）
- I569 ScoringStepGraph 示范派生的步骤锚图（新，主心骨）
- I570 ContactAwareProgressVerifier 接触感知进度验证器与故障诊断（新）
- I571 GoalConditionedVLA 目标条件化 + 进度/接触条件化 VLA（由 I563 合并升级）
- I572 ScoreBudgetedPlanner 步骤分预算规划器（新，吸收 I565 干扰恢复）
- I573 AxisShiftMonitor 五轴偏移监测与自适应信任（新）
- I574 HindsightSubgoalRelabeler 目标条件化回顾重标注数据引擎（新，吸收 I564 失败回灌）
- I575 SoftAbortTail 固定块长下的软截断安全尾（由 I566 升级）
- 工程卫生（不占创新点）：I567 平滑限速、I568 N 端口/共享后端/延迟看门狗

## 修剪清单（显式冻结/合并映射）

- **冻结/降级**：I567 JointLevelCompliance→部署平滑与安全约束（工程项）；I568 InferenceServing→必做部署卫生；U47–U55 全部信任机器继续冻结。
- **合并**：I563 ContactConditionedVLA→I571；I565 InteractionResilienceFSM→I572 的外部干扰触发行；I566 IntraChunkRiskShaping→I575（+被 I572 调用）；I564 FailureDataEngine→I574（示范重标注+失败回灌）与 I573 的实验标定。
- **保留强化**：I561、I562。
- **新增主轴**：I569、I570、I571、I572、I573、I574、I575。

## 最值得押注（一句话）

**I569+I570+I572+I575「步骤锚规划-接触验证-得分预算-软截断保分」**：它把「固定 chunk、无力矩、按步骤分计分」三条赛事特性同时变成设计输入，在不重训闭源大模型、不违纪的前提下，让执行从「整块盲走到死」变成「知道自己走到第几步、失败时先保分再重规划」。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 57. 步骤锚规划引擎 · SCOPE（Scoring-step-aligned Contact-aware Plan-and-Execute）· UniBot-V1 竞赛特化 · 步骤锚图 · 接触感知进度验证 · 目标条件化 VLA · 得分预算规划 · 五轴偏移监测 · 软截断安全尾

### 0. 检索核查（全部检索日期：2026-12-17）

| # | 来源 | 链接 | 核实结果 |
|---|---|---|---|
| S1 | 排行榜页（搜索索引快照；直接抓取 HTML 为 Coming Soon 占位） | https://unibot.unitree.com/leaderboard.html | 快照含 8 行：1 MolmoAct/DexHacker 29.7% / 39.0；2 WALLOSS/Generalist Robotics 28.5% / 38.9；3 DreamZero/World Model Lab 27.9% / 37.9；4 spirit/VLAGO 25.9% / 34.4；5 DM/Embodied AI Institute 23.5% / 31.7；6 PI/RoboReasoner 22.8% / 30.6；7 GigaBrain/xembody 22.6% / 29.5；8 gr00t/Humanoid Dynamics 20.5% / 28.1。**与用户「榜首<30%」一致**；待登录/前端二次确认 |
| S2 | 运行记录页（搜索索引快照；直接抓取为 Coming Soon 占位） | https://unibot.unitree.com/runs.html | 快照含 8 条单任务运行：WALLOSS Remove Pinned Note 40.3/55.0；Hang the Cup 32.9/44.9；Place Photo Frames 26.7/36.5；Organize Bookshelf 30.0/41.0；spirit Stack Cups 35.5/47.1；PI Store Earphones 29.9/40.1；DM Stack Bowls 26.2/35.3；gr00t Fruit Basket Collection 24.5/33.6。**任务名与 HF 任务名不完全同名，需映射** |
| S3 | 挑战赛页（直接抓取） | https://unibot.unitree.com/challenges.html | 已核实：32 任务、32000 演示、169 小时；每任务「得分点（满分 100）Scoring Steps」；示例 T00 由 JS 动态加载，逐任务评分点明细未抓全 |
| S4 | 我的主页（直接抓取） | https://unibot.unitree.com/profile.html | 已核实：账号邮件申请；两种评测模式——①计分多任务（32 任务、入榜）；②不计分单任务调试（1 任务、不入榜、仅供了解能力）；需预约时段 |
| S5 | 提交模板 README（直接抓取） | https://github.com/unitreerobotics/unibot_submission | 已核实：策略三要素 metadata / get_action / reset；观测仅 4 路 RGB（cam_left_high/right_high/left_wrist/right_wrist）+ 双臂状态/EE 位姿/夹爪/下身 15 维 + 语言；**无力矩/电流/力传感**；`action_chunk_size=T_a` 提交时固定且整块顺序执行完才再调用；joint/ee 互斥；N 个连续端口 8765 起；§6 记录并可能公示延迟及波动、动作统计规律 |
| S6 | HF 数据集 collection + Kinetic Blocks 索引 | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ；https://www.kineticblocks.com/open-data/unitree-unibot-v1-challenge | 已核实：32 个 `unitreerobotics/G1_Dex1_*` LeRobot v3 仓库；每任务约 970–1533 episodes（如 Unlock 970、ColorArrangement 1533、ArrangeTestTubes 1.0k）；30fps、4 相机 640×480、AV1；约 811 GB、18.28M 时间步；文件名含 HangCup/PlugCharger/PlugInEthernet/DisconnectEthernet/SyringeWaterTransfer/PourOutMedicine/ZipUp/Unlock/RemovePinnedNote/FoldTowel/StackBowls 等 |
| S7 | 规则文档（飞书） | https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh （英）；https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh （中） | **未核实**：JS 渲染/需登录；官方五轴名称、Scoring Steps 公式、评测次数等以人工核读参赛手册为准 |
| S8 | MolmoAct2 博客 + 论文 | https://allenai.org/blog/molmoact2 ；https://arxiv.org/html/2605.02881v2 | 已核实：Molmo2-ER VLM 骨干 + flow-matching 动作专家（KV-cache 桥接）+ 自适应深度 token；自曝局限「一次规划 10–30 步整批执行、不在批中重新推理，遇突发无法调整；块间过渡可能抖动」；需针对机器人平台微调 |
| S9 | WALL-OSS-0.5 论文 | https://arxiv.org/abs/2605.30877 | 已核实：4B VLA（3B VLM 骨干 + 动作组件）；三种梯度桥接共同训练（离散动作预测/多模态预测/连续 flow matching）；>20 构型、百万轨迹/epoch；自曝局限「单帧图像输入，长程任务缺时序记忆与持续状态追踪；动作表示固定 26 维」 |
| S10 | DreamZero 论文 | https://arxiv.org/abs/2602.15922 | 已核实：World Action Model（14B 视频扩散骨干联合建模未来视频与动作，7Hz 实时闭环）；自述多数失败来自视频生成误差——策略忠实执行了错误的想象轨迹 |
| S11 | Spirit-v1.5 HF + 官方博客 | https://huggingface.co/Spirit-AI-robotics/Spirit-v1.5 ；https://www.spirit-ai.com/en/research/spirit-v1-5 | 已核实：Qwen3-VL-4B + DiT 动作头，约 5B；主张多样化开放采集数据，RoboChallenge Table30 榜单（2026-01）曾列 #1 |
| S12 | GigaBrain-0.7 论文 | https://arxiv.org/html/2608.15875 | 已核实：三系统架构（S1 动作与控制 flow matching；S2 理解与规划 VLM；S3 世界价值模型/未来子目标）；37,000+ 小时、16 构型、约 2.7 亿视觉-语言样本；Soft Knowledge Insulation |
| S13 | GR00T N1.6 研究页 | https://research.nvidia.com/labs/gear/gr00t-n1_6/ | 已核实：Cosmos-2B VLM 变体 + 32 层 DiT；默认相对动作（小数据易误差累积）；RTC 测试时平滑；自述多任务语言跟随与 OOD 泛化仍困难 |
| S14 | π1 报道（行业趋势参考；不确认 PI/RoboReasoner 即 π1） | https://www.unite.ai/pi-1-puts-robot-actions-at-the-center-of-foundation-model-training/ | 已核实报道日期 2026-12-16：动作原生预训练、异步任务级/运动级推理与文本记忆、价值专家；作为「显式任务规划正在成为趋势」的外部佐证 |
| S15 | RePlan-VLA | https://arxiv.org/html/2611.23843 | 已核实（2026-11-18）：规划 VLM + 微调进度估计 VLM + 冻结 VLA，无需重训底层策略；按进度阈值推进/重规划；RoboCasa365/CALVIN 及真机验证 |
| S16 | APE（Agentic Progress Estimation） | https://arxiv.org/abs/2612.13848 | 已核实（2026-12-08）：GCT/OCT/Ego 三代理从夹爪运动、物体状态、接触证据估计进度，输出何时/为何/何处失败；合成失败用于诊断训练 |
| S17 | PACE | https://arxiv.org/html/2612.04051 | 已核实（2026-12-02）：把进度内化进 VLA，用承诺-实现 audit residual 检测滑移/外部扰动，无需额外模型；检测器延迟约 2ms |
| S18 | 自适应 action chunking 文献族（AAC / DVAC / SV-VLA / BCP / DEHP） | https://openaccess.thecvf.com/content/CVPR2026/html/Liang_Adaptive_Action_Chunking_at_Inference-time_for_Vision-Language-Action_Models_CVPR_2026_paper.html ；https://arxiv.org/html/2606.03847 ；https://doi.org/10.1145/3767308.3835299 ；https://arxiv.org/html/2608.03483 | 已核实：AAC 用动作熵/价值差选块长；DVAC 用去噪方差；SV-VLA 轻量验证器触发重规划；BCP continue-or-replan；DEHP 预测执行 horizon。**它们改变内部执行 horizon，无法直接套用到固定 T_a 且整块执行的 UniBot API** |
| S19 | 无力矩传感的外力/扰动观测器文献 | https://www.aimspress.com/aimspress-data/electreng/2024/2/PDF/electreng-08-02-011.pdf ；https://doi.org/10.1109/ur52253.2021.9494674 | 已核实：广义动量观测器与位置控制机械臂 EKF 外力矩观测器可从指令/位置/速度残差估计外力（依赖动力学模型与低频摩擦处理）；支持 I562 的可行性但也提示摩擦/内环会引入误差 |
| S20 | 子目标条件化与回顾重标注文献 | https://proceedings.iclr.cc/paper_files/paper/2024/file/8ea50bf458f6070548b11babbe0bf89b-Paper-Conference.pdf （SuSIE）；https://doi.org/10.1109/icra55743.2025.11128025 （GHIL-Glue）；https://roboticsproceedings.org/rss22/p015.pdf （Act2Goal） | 已核实：图像/视频子目标 + 目标条件低层策略可提升长程泛化；子目标分类器可过滤无效子目标；hindsight goal relabeling 可把成功轨迹转为目标条件数据 |
| S21 | 五类泛化场景报道（非官方规则） | https://tech.ifeng.com/c/8ueO0H1KMK7 ；https://ai.zol.com.cn/1213/12132097.html | 已核实（2026-07-10/11）：位置变化、干扰物存在、桌面背景差异、未见物品、人为干扰；平均成功率 + 平均步骤分；**与 S7 待对齐** |

**双源说明**：S1/S2 的表格行来自搜索引擎索引快照，直接 `webfetch` 页面显示「即将发布 Coming Soon」（前端动态渲染/缓存差异）。本报告将其作为工作证据并显式标注，所有策略均以自有基线与 P0 二次核验为准，不把快照数字当保证。

**关键核算（S1/S2，2026-12-17 检索）**：
- 前 8 名平均成功率 $\bar p=(29.7+28.5+27.9+25.9+23.5+22.8+22.6+20.5)/8=25.18\%$；平均步骤分 $\bar s=(39.0+38.9+37.9+34.4+31.7+30.6+29.5+28.1)/8=33.76$；平均差 $\bar s-\bar p=8.59$ 分。
- 设成功 episode 步骤分为 100，失败 episode 平均部分步骤分为 $s_f$，则 $s=100p+(1-p)s_f$。榜首反推 $s_f=(39.0-29.7)/70.3=13.2$；第二 $14.6$；第三 $13.9$。Runs 抽样中 Remove Pinned Note 40.3/55.0 反推失败部分约 24.6，Hang Cup 32.9/44.9 约 17.9。
- 结论：**失败不是零分；平均有 13–25 分的部分进展**。这给「失败诊断 + 重试 + 跳过 + 收势保分」提供直接计分空间；仅优化成功率会漏掉一个与成功率同量级的分数来源。

**S5 接口底座（不重复 U56 全部原文，仅列本轮用到的）**：
- 4 路 RGB + 双臂 7 维 + EE 位姿 6 维 + 夹爪 1 维 + lower_body 15 维 + language；无扭矩/电流/力。
- `obs_delta_indices` 支持每键最多任意帧偏移列表（≤0、严格递增），历史不足用首帧补齐 → 残差窗口、进度验证的历史窗口原生可传。
- `action_chunk_size=T_a` 固定；get_action 返回 `(T_a, d)` 数组；整块执行完才再次调用 → **不能在块内提前重规划，也不能改变 T_a**。
- N 连续端口、可独立进程或共享后端（需并发与状态隔离）；§6 审计延迟/波动/动作统计。

### 1. 头部方案做法与瓶颈分析（基于 S1/S2/S8–S14）

| 排名 | 模型/用户 | 成功率 / 步骤分 | 公开做法（检索所得） | 在 UniBot 场景中的可能瓶颈 |
|---|---|---|---|---|
| 1 | MolmoAct / DexHacker | 29.7% / 39.0 | MolmoAct2：Molmo2-ER 空间推理 VLM + flow-matching 动作专家（逐层 KV 条件）+ FAST 分词/自适应深度 token；THOR 式空间锚定 | 自曝一次规划 10–30 步**整批盲执行**、不在批中重推理；跨构型需微调；无接触残差输入 |
| 2 | WALLOSS / Generalist Robotics | 28.5% / 38.9 | WALL-OSS-0.5：4B VLA（3B VLM + 动作组件），离散动作/多模态/连续 flow 三目标梯度桥接，>20 构型百万轨迹 | 官方局限明写**单帧输入、长程缺时序记忆**；动作表示固定 26 维；接触与丢物难追踪 |
| 3 | DreamZero / World Model Lab | 27.9% / 37.9 | 14B 视频扩散 World Action Model，联合预测未来视频+动作，7Hz 闭环；跨构型/人类视频迁移强 | 论文自述多数失败源于**视频生成误差**，策略忠实执行错误想象；接触富/精细对齐段放大误差；算力/延迟重 |
| 4 | spirit / VLAGO | 25.9% / 34.4 | Spirit-v1.5：Qwen3-VL-4B 骨干 + DiT 动作头（约 5B）；强调开放式多样采集数据；开源权重 | [推断] 通用 VLA chunk 执行 + 无显式步骤进度/接触验证；长程失败无结构化恢复 |
| 5 | DM / Embodied AI Institute | 23.5% / 31.7 | 公开技术细节未检到 | [未知] 仅能从分数看处于中游 |
| 6 | PI / RoboReasoner | 22.8% / 30.6 | 公开资料未确认与 π1 的对应关系（S14 仅作行业趋势） | [推断] 推理/规划较强但延迟与物理闭环可能不匹配；不能替代核实 |
| 7 | GigaBrain / xembody | 22.6% / 29.5 | GigaBrain-0.7：三系统（动作 flow matching / VLM 规划 / 世界价值模型），37k 小时、16 构型 | 已有显式规划（System 2/3），但未与「每任务 Scoring Steps」对齐；无残差接触；系统复杂/延迟高；接触误差仍存 |
| 8 | gr00t / Humanoid Dynamics | 20.5% / 28.1 | GR00T N1.6：Cosmos-2B VLM + 32 层 DiT；默认**相对动作** + RTC 平滑；Isaac 仿真合成数据 | 相对动作小数据误差累积；官方自述多任务语言跟随与 OOD 泛化仍难；无显式评分步骤规划 |

**由榜单结构 + 公开局限归纳的瓶颈（B1–B6）**：
- **B1 固定块盲执行**：S5 固定 `T_a` 整块执行；MolmoAct2 自曝 10–30 步批中不重推理；WALL-OSS-0.5 单帧；DreamZero 视频误差在接触段被忠实执行。世界变了块尾照旧。
- **B2 进度/故障状态不可见**：头部方案没有显式输出「当前完成了哪个 Scoring Step、值多少分、为何失败、从哪里恢复」。GigaBrain-0.7 有三系统规划，但不与评分点/步骤分预算对齐。
- **B3 接触证据缺席**：观测目录无力矩/电流；所有头部方案均为视觉/本体/视频预测。插拔（PlugCharger/PlugInEthernet/DisconnectEthernet）、倒液（SyringeWaterTransfer/PourOutMedicine）、拉链/解锁（ZipUp/Unlock）、叠放/折叠（StackBowls/FoldTowel）在接触段 slip/empty/blocked 到下一块才暴露。
- **B4 步骤分未优化**：失败平均 13–15 分；头部没有针对「失败前保住已得步骤分」的 retry/skip/park 策略，也没有为步骤分做预算分配。
- **B5 五轴分布偏移下无在线自适应**：五轴（位置/干扰物/背景/未见物品/人为干扰，S21）下所有模型推理参数固定；背景/未见物品/干扰会同时破坏视觉策略与验证器可信度，需要在线估计并调整验证节奏。
- **B6 延迟与审计约束**：RePlan-VLA/APE 类重型 VLM 规划器逐步调用会引入高延迟与波动，§6 会记录并可能公示；需要轻量、缓存、低频、动作平滑的替代。

### 2. 方案总体架构（SCOPE）

```
                    ┌──────────── 离线：示范 → 步骤锚数据（S6 32 任务 × ~1k episodes）────────────┐
                    │ I569 ScoringStepGraphBuilder：阶段分割/关键帧聚类/技能标签 → G_τ          │
                    │ I574 HindsightSubgoalRelabeler：子目标条件化元组 + 方向负例 + 轴增强(I561) │
                    │   → 训练 I570 ContactAwareProgressVerifier（融合 I562 残差证据 q_t）        │
                    │   → 训练/适配 I571 GoalConditionedVLA（目标关键帧 + 进度/接触 token）        │
                    │ I573 AxisShiftMonitor：demo 子目标原型库 + 偏移阈值/检测器                 │
                    └───────────────▲──────────────────────────────────────┬───────────────────┘
                                    │ 图权重/训练权重/原型库               │ 本地评测台困难样本回灌
┌───────────────────────────────────┴──────────────────────────────────────▼───────────────────┐
│ 在线：PolicyService（每端口独立会话；N 端口共享/独立后端）                                   │
│ get_action(obs) @ chunk 边界：                                                              │
│  ① I562 残差/接触状态 e_arm, e_grip → q_t（时间堆叠窗口 [-L..0]）                            │
│  ② I570 进度信念 b_t, p_t + 故障诊断 (when, why, where)                                      │
│  ③ I573 五轴偏移 σ_t（嵌入距离 + 人手/遮挡检测 + 残差尖峰）→ 自适应信任                      │
│  ④ I572 ScoreBudgetedPlanner：advance / retry / skip / park；选择子目标 g_t 与有效前缀 h_t    │
│  ⑤ I571 GoalConditionedVLA：π_θ(A_t | h_t, L, g_t, z_t=[p_t,q_t,d_t,σ_t]) → 块 A_t          │
│  ⑥ I575 SoftAbortTail：前 h_t 个动作 + 平滑停稳/保持尾填充到固定 T_a；I567 平滑限速          │
│  ⑦ 返回动作 chunk（schema 不变；§6 延迟/动作统计在线看护）                                   │
│ 暴露/干扰事件（人手、残差尖峰、物体位移）→ 触发 I572 的 re-plan/avoid 分支（吸收 I565）       │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
```

**与评分对齐**：
- 成功率：接触证据 + 进度验证 + 目标条件化策略 + 五轴自适应。
- 步骤分：故障诊断 + retry/skip/park 的得分预算规划 + 软截断安全尾保住已得进展。
- 可信度：轻量 CPU/嵌入/小模型在 chunk 边界调用，缓存与降级保证延迟平滑；动作保持良构。

### 3. 创新点清单（动机 / 与现有方案的差异 / 技术可行性 / 所需资源 / 落地步骤 / 风险）

**I561 AxisAlignedAugmentation（保留，收窄为轴不变性训练）**
- 动机：五轴泛化（位置/干扰物/背景/未见物品/人为干扰，S21）是评分场景；验证器/目标条件化策略不应被背景/干扰/绝对位置骗过。
- 差异：不做全域随机化；只做「保标签」的轴定向变换，服务于 I570/I571 的鲁棒性，并按覆盖缺口分配算力。
- 可行性：背景替换/光照/纹理/位姿抖动等 2D/3D 视觉管线成熟；人为干扰可用人手轨迹脚本回放（观测遮挡+本体扰动）；未见物品用形状族/材质重组加语义一致性检查。
- 资源：离线 CPU 图像/数据管线；无真机依赖；不需要新接口。
- 步骤：①对 32 任务 demos 统计干净先验；②实现 5 算子并带标签保留；③轴 A/B 与保真度审计（原 U56 定义 193）；④只保留对 I570/I571 有正增益的算子与强度。
- 风险：增强伪影导致负迁移；与真实评测分布错位；→ 低强度混入、轴级早停、每轮用本地统一协议与官方 Runs 回放校准。

**I562 ResidualForceProxy（保留深化：接触证据通道）**
- 动机：观测无力矩/电流（S5）；接触是插拔/倒液/拉链等任务的成败第一变量；外力可用位置控制跟踪残差/动量观测器估计（S19）。
- 差异：头部方案不使用指令-状态残差；本方案将其降为 I570 的证据通道之一（不是唯一押注）：$e_t^{arm}=a^{cmd}_{t-1}-s^{arm}_t$，$e_t^{grip}=a^{grip}_{t-1}-s^{grip}_t$；定义接触状态 $q_t\in\{\text{free},\text{stable},\text{slip},\text{blocked},\text{empty}\}$。
- 可行性：O(7) 计算；用历史窗口统计（均值/方差/峰度/变化率）与 wrist 视觉特征融合；P0 需核查 `state` 语义与底层内环补偿强弱。
- 资源：无新硬件；离线自动标注 + 少量人工抽检；CPU 毫秒级前向。
- 步骤：①P0 核查状态是否含速度/电流/力矩或仅关节角；②真机/日志自标注四/五态；③训练轻量 GRU/MLP 判别器；④与纯视觉消融，确定可信权重；⑤接入 I570/I572。
- 风险：内环跟踪器强补偿或摩擦导致残差信号弱/漂移；state 语义误判；→ wrist 视觉与夹爪开度模式兜底，只在置信高时影响规划，永不作为唯一触发。

**I569 ScoringStepGraph（示范派生步骤锚图，新增，主心骨）**
- 动机：每任务有 Scoring Steps（满分 100，S3），失败亦有 13–15 分（S1/S2 反推）；32k 成功示范（S6）内含阶段结构，但头部只拿它做动作克隆。
- 差异：RePlan-VLA/APE 用自由 VLM 规划文本子任务；本方案从 32k 示范自动切阶段、聚类关键帧与状态原型、构造成带技能标签/依赖关系的加权图 $G_\tau$，并显式与官方 Scoring Steps 做映射（P0 人工核读后替换代理权重）。
- 可行性：夹爪开合/末端速度低谷/停顿可切分段；跨 episode 嵌入聚类得到阶段原型；每任务仅 32 个图；离线完成，推理只查表。
- 资源：LeRobot v3 流式读取（约 811GB 总量，按任务处理）；CPU 集群 + 可选嵌入 GPU；少量人工抽检；无接口改动。
- 步骤：①P0 拉取/人工核读飞书规则（Scoring Steps 定义与权重）；②每任务阶段分割 + 关键帧聚类 + 技能/子任务文案自动标注；③人工抽检每任务图拓扑；④把官方得分点映射到图节点/边，输出 $G_\tau$ JSON 与检索索引；⑤无官方权重时使用时长/频率代理并在报告标注。
- 风险：官方得分点定义/权重重合度低（R594）；阶段过分割/漏分割；→ 人工抽检、保留代理回退、图节点数自适应、上线前用不计分单任务调试模式（S4）验证。

**I570 ContactAwareProgressVerifier（接触感知进度验证器，新增）**
- 动机：头部不暴露「做到第几步/为何失败」；步骤分需要进度估计与故障诊断；接触阶段纯视觉不可见（B3）。
- 差异：相比 APE 的多 VLM 代理（S16）与 RePlan-VLA 的微调进度 VLM（S15），本方案是轻量、缓存、chunk 边界运行的验证器：融合（a）阶段关键帧嵌入相似度与物体状态变化；（b）I562 的残差接触状态序列；（c）动作/夹爪历史统计；输出进度信念 $b_t$、$p_t$ 与结构化诊断（when/why/where：slip/empty/blocked/drop/wrong-object/human/occlusion）。
- 可行性：冻结小视觉编码器 + 轻量时序头（GRU/MLP），参数量可在 ~10M–100M；标签来自示范阶段与 I561 扰动负例；PACE 的 audit residual 与 APE 的接触代理给出方法学支撑（S16/S17）。
- 资源：离线标注/负例生成；单张推理 GPU 或 CPU（量化）即可；每 chunk 目标 <50ms；`obs_delta_indices` 已支持历史窗口。
- 步骤：①用 I569 阶段标签构造进度监督；②加入打乱帧/反向帧/遮挡/滑移扰动负例；③训练进度回归 + 阶段分类 + 失败检测多任务头；④按校准集拟合温度/阈值，报告 ECE/AUROC/诊断 F1；⑤与无残差、无视觉的消融；⑥输出接口固定为 JSON 小对象供 I572 使用。
- 风险：验证器误判 → 错误重规划；偏移下置信度塌陷；残差信号弱；→ 置信门控 + 滞回 + 预算限制；不确定时默认按基础 VLA 推进；视觉/残差双通道至少一条可用。

**I571 GoalConditionedVLA（目标条件化 + 进度/接触条件化 VLA，合并升级 I563）**
- 动机：让策略「知道下一子目标是什么、当前处于哪个阶段、接触是否正常」，缓解五轴泛化与长程误差；直接利用 open VLA 基座而非从零训练。
- 差异：头部微调只喂原生观测+语言；本方案在输入侧加入子目标关键帧/航点 $g_t$（由图检索）与紧凑状态 token $z_t=[p_t,q_t,d_t,\sigma_t]$；用 I574 的目标条件化数据训练；并保留无权重的语言-only 路径以应对分布外目标。
- 可行性：开源 3–5B VLA 基座可 LoRA/适配器微调（如 Spirit-v1.5/WALL-OSS-0.5/GR00T N1.6/MolmoAct2 等公开权重；S8–S13）；图像目标可用额外图像 token/相机槽位或 cross-attention 适配器注入；训练时随机 dropout 目标/状态 token 保证退化安全。
- 资源：数据准备由 I574 完成；LoRA/部分解冻微调 3–5B 模型预估数百 GPU·h（视基座与实现，需基准实测）；推理需注意额外 token 的延迟。
- 步骤：①选定基座并复现自有基线（同数据同 T_a）；②实现目标/状态 token 注入适配器；③用 I574 数据与原始动作克隆混合训练（goal dropout 0.1–0.3）；④消融：+goal / +state / +both；⑤检查五轴留出集与延迟；⑥保留纯语言回退。
- 风险：目标图像/状态 token 引入分布偏移或过拟合关键帧；延迟升高；→ dropout、冻结部分权重、轻量投影、只在 chunk 边界注入、与基座 logits/动作融合前先离线验证。

**I572 ScoreBudgetedPlanner（得分预算规划器，新增，吸收 I565 干扰响应）**
- 动机：步骤分是第二指标且失败非零；头部未把 retry/skip/park 作为得分优化动作；外界干扰（人手/推物）也让固定轨迹失效。
- 差异：不是只做成功率最大化的自由语言 planner；以步骤锚图 $G_\tau$ 的权重与依赖为状态，在 chunk 边界做离散决策 $\{\text{advance},\text{retry},\text{skip},\text{park}\}$，以期望终端步骤分为目标，并受时间/步数预算与安全约束；外部干扰事件（人手检测/残差尖峰/物体位移，吸收 U56 I565）直接触发 retry/assess/park 分支而非独立 FSM。
- 可行性：输入来自 I570 的结构化进度与 I573 的偏移；决策逻辑是小型价值表/规则+轻量学习阈值；CPU 微秒级；不改变接口。
- 资源：无额外数据采集即可先上规则版；本地评测台用于阈值校准；CPU only。
- 步骤：①定义步骤分代理目标与依赖图；②实现规则版：停滞/滑移→retry（上限 1–2 次）；子目标不可达或依赖允许→skip 尝试后续得分点；预算/风险高→park；③接入干扰事件与人类检测；④在本地评测台做离线网格搜索与留出验证；⑤可选训练轻量 Q 表/分类器；⑥A/B：无规划 / 仅 retry / 全动作集。
- 风险：skip 破坏后续依赖导致更低分；进度误判引发过早放弃；budget 估计错误；→ 严格依赖约束（没有前置前置状态不允许 skip）、retry 次数上限、park 只在规则满足时启用、保留 advance 安全默认。

**I573 AxisShiftMonitor（五轴偏移监测与自适应信任，新增）**
- 动机：五轴真实世界泛化下推理分布会变；固定策略/验证器在背景、未见物品、干扰物、人为干扰下盲信视觉会放大错误。
- 差异：头部模型推理时固定；文献 OOD 检测多用于拒识；本方案把偏移分数变成**运行时调制信号**：调节 I570 的视觉/残差权重、I572 的保守度与 I575 是否软截断，且以 demo 子目标原型库为参照（任务/阶段条件化），而非全局无任务 OOD。
- 可行性：冻结 DINOv2/CLIP 类嵌入 + kNN/余弦距离到 I569 原型；人手/遮挡用轻量检测器；残差尖峰已有 I562；每 chunk 一次嵌入缓存即可。
- 资源：嵌入模型（约几十到几百 M，CPU/GPU 毫秒级）；原型库内存很小；无接口改动。
- 步骤：①构建每任务/每阶段原型库；②设计 $\sigma_t$（最小原型距离 + 人/遮挡标志 + 残差跳变）；③在 I561 加速五轴留出集上校准阈值与 ROC；④映射到信任权重与规划保守度；⑤真机/本地台验证五轴分组收益与误报率。
- 风险：误报导致过度保守/多停；原型覆盖不足；→ 阈值滞回、只调制在有限区间、记录误报并在本地回归；极端偏移时优先保分而不是强行完成。

**I574 HindsightSubgoalRelabeler（目标条件化回顾重标注数据引擎，新增，吸收 I564）**
- 动机：32k 示范只用于动作克隆；其实每个阶段边界都提供（当前状态 → 未来子目标 → 动作段）免费监督；还有官测/本地失败回放可做困难负例。
- 差异：类似 SuSIE/GHIL-Glue/Act2Goal 的子目标条件与 hindsight relabeling（S20），但面向本赛 32 任务、LeRobot 数据、固定 chunk API 与五轴扰动；同时为 I570 生成进度/诊断标签、为 I571 生成目标条件训练对；失效/干扰回放只作为验证器负例与重标注源，不用于未经验证的在线更新。
- 可行性：离线读取 demos，按 I569 边界切片；动作段按 chunk 对齐；无需新采集；失败视频若官方 Details 可获取则加入（S2 有 Details 入口，但视频抓取待核），否则本地评测台补。
- 资源：存储与 CPU 管线；离线 VLM 生成子任务文案（小规模）；训练算力并入 I570/I571；本地评测台可选。
- 步骤：①切分子目标转移元组（$o_t \to g_k$，含子任务文本与动作段）；②构造负例：反序、乱序、跨任务、扰动/错误目标；③执行 I561 轴增强；④生成 I570 进度/诊断标签与 I571 训练集；⑤每轮评测后把失败案例加入困难集并重训/校准；⑥审计离线标签噪声与泄漏。
- 风险：自动阶段标签噪声；跨任务负例可能语义合理却判负；增强伪影；→ 人工抽检，保留小比例干净数据，留出任务/轴，采用置信加权与 loss masking。

**I575 SoftAbortTail（固定块长下的软截断安全尾，升级 I566）**
- 动机：API 固定 T_a 且整块顺序执行（S5）；自适应 horizon 文献（S18）能改内部执行长度并提前重规划，本赛题不能；但可以在块内把高风险后的剩余动作替换成平滑停稳/保持/微退，避免把已得步骤分打翻（如撞倒、继续错抓、超程）。
- 差异：与普通动作平滑/限速不同，它由 I570/I572 的风险与故障诊断触发，只在块尾生效；与「提前重规划」不同，**它不会让下一次 get_action 提前到来**（评测仍等整块 T_a 走完），收益是减少危害与保持下次重规划时的干净状态，代价是浪费剩余块时间与可能被 §6 视为动作规律异常。论文/产品需诚实标注此限制。
- 可行性：纯输出后处理，计算 O(T_a)；把前 h_t 动作末端平滑收敛到停稳位姿/保持位姿；joint/ee 两种控制空间均可；无新硬件。
- 资源：无；<0.1ms；主要成本是时间预算与动作审计。
- 步骤：①定义安全尾模板（平滑减速停稳 / 保持 / 小步回撤）；②由 I570 置信与 I572 风险决定 h_t（默认 h_t=T_a）；③与 I567 率限/平滑串联；④做 T_a∈{4,8,16} 与阈值扫描，记录空闲比例、动作 TV/离群与步骤分；⑤线上看门狗限制每 episode 软截断比例。
- 风险：空闲浪费时间/步数导致分数下降；重复保持被 §6 动作统计标记；停稳不连续抖动；→ 仅高风险触发、设 idle 预算、平滑插值、评测日志审计、必要时回退全局小 T_a 方案。

**工程卫生（冻结为必须项，不占创新点预算）**：I567 JointLevelCompliance（率限/平滑/幅值夹紧，降低异常动作与硬件风险）；I568 InferenceServing（N 端口严格状态隔离、共享后端异步/背压、延迟 p99 看门狗、降级动作良构）。U56 的 I563/I565/I566/I564 已分别合并进 I571/I572/I575/I573+I574。

### 4. 形式化定义（U57 定义 196–203；U56 187–195 按修剪表继承/重映射）

**定义 196（步骤锚图）**：对任务 $\tau$ 构造加权有向图 $G_\tau=(V_\tau,E_\tau,w_\tau)$，节点
$$v_k=(I_k^{proto},\,s_k^{proto},\,\ell_k,\,\mathrm{skill}_k)$$
为阶段关键帧原型/关键状态/子任务文本/技能标签，边 $e_{kj}$ 表示阶段转移，$w_k\ge0$ 满足 $\sum_k w_k=100$。由 ~970–1533 条成功演示按夹爪开合、EE 速度低谷/停顿与视觉嵌入变化切段、聚类得到；$w_k$ 为官方 Scoring Steps 权重未核读前的代理（以阶段时长/频率估计，P0 后用官方值替换）。带依赖集合 $D\subseteq V\times V$：$k$ 的可尝试性可依赖前序状态完成；用于 I572 判定 skip 合法性。

**定义 197（进度信念与故障诊断）**：给定历史 $h_t$（多相机叠帧 + 本体 + 动作/残差），验证器输出阶段信念 $b_t\in\Delta^{K_\tau}$ 与进度
$$p_t=\sum_{j<k_t}w_j+b_t(k_t)\,w_{k_t},\qquad k_t=\arg\max_k b_t(k).$$
故障诊断 $d_t=(\tau_f,\text{why}_t,\text{where}_t)$：当 $\Delta_W p_t=p_t-p_{t-W}<\epsilon_p$（连续 W 个 chunk 无进展）或检测到回归，或 $q_t\in\{\text{slip},\text{blocked},\text{empty}\}$，或人手/遮挡/物体异常位移，触发诊断并输出 why（slip/empty/blocked/drop/wrong-object/human/occlusion）与 where（可恢复节点 $\mathrm{re}_t$）。监督 = Smooth-L1 进度回归 + 阶段交叉熵 + 失败/诊断分类；负例由倒序/乱序帧与扰动回放生成（S20 思路）。

**定义 198（残差接触证据，修订 U56 定义 188）**：以上一拍指令与本拍状态定义
$$e^{arm}_t=a^{cmd}_{t-1}-s^{arm}_t\in\mathbb R^{7}(\text{或 EE }\mathbb R^{6}),\qquad e^{grip}_t=a^{grip}_{t-1}-s^{grip}_t\in\mathbb R,$$
接触状态 $q_t\in\mathcal Q=\{\text{free},\text{stable},\text{slip},\text{blocked},\text{empty}\}$ 由
$$P_\phi(q_t\mid \mathrm{stat}(e^{arm}_{t-L:t}),\mathrm{stat}(e^{grip}_{t-L:t}),s^{grip}_{t-L:t},v^{arm}_{t-L:t},\text{wrist 特征})$$
给出（U56 的四态把 empty 归入 open，本轮显式拆出 empty 供规划诊断）。P0 若发现 state 含速度/电流/力矩，则升级为动量观测/外力矩残差（S19 方法）；否则保持位置残差代理并常开视觉兜底。

**定义 199（目标条件化块策略）**：在 chunk 边界策略为
$$\pi_\theta\big(A_t\mid h_t,L,g_t,z_t\big),\qquad A_t=(a_0,\dots,a_{T_a-1}),$$
其中 $g_t\in G_\tau$ 为 I572 选定的下一子目标关键帧/航点，$z_t=\mathrm{MLP}(p_t,q_t,d_t,\sigma_t)$ 为进度/接触/偏移压缩 token。训练包含目标 dropout 与语言-only 回退，保证 $g_t$ 或 $z_t$ 置信不足时退化为基础 VLA。

**定义 200（得分预算规划）**：chunk 边界状态 $s_t=(k_t,b_t,q_t,\mathrm{re}_t,B_t,\sigma_t)$，$B_t$ 为剩余步数/时间预算；动作集 $\mathcal A_t=\{\text{advance},\text{retry},\text{skip},\text{park}\}$。目标为期望终端步骤分（代理）
$$V^*(s_t)=\max_{a\in\mathcal A_t}\mathbb E\big[S_{\text{proxy}}(s_\tau)-c_{\text{step}}(a)-\lambda_{\text{lat}}\ell(a)-\mu_{\text{safe}}\mathbf 1_{\text{violation}}\mid s_t,a\big],$$
$S_{\text{proxy}}$ 由 $G_\tau$ 权重估计。规则化实现：$q_t\in\{\text{slip},\text{empty}\}$ 或停滞且预算足→retry（上限 $R_{\max}$）；当前节点被诊断不可达且 $D$ 满足后续节点可尝试→skip；$B_t$ 低或偏移/风险高且继续期望收益低于 park 保底→park；否则 advance。外部干扰事件并入同一状态触发（不再单列 FSM）。

**定义 201（五轴偏移监测与自适应信任）**：用视觉编码器 $\phi$ 与任务阶段原型库 $\{I_k^{proto}\}$ 定义
$$\sigma_t=1-\max_{\tau'\in\mathcal V_\tau}\langle \phi(I_t),\phi(I_{k}^{proto})\rangle^{+},$$
并并入人手/遮挡检测与残差跳变。偏移阈值 $\tau_\sigma$ 控制：验证器视觉权重下调、残差/接触证据权重上调、规划风险阈值下调、I575 软截断更易触发；所有调制限于预先标定的有界区间，并存证据日志以便回放。

**定义 202（目标条件化回顾重标注）**：由全部成功示范生成
$$\mathcal D^{goal}_\tau=\{(h_{t'}^{(e)},g_{k'},\ell_{k'},A_{t':t'+T_a}^{(e)},w_{k'})\}$$
其中 $g_{k'}$ 为当前片段之后的阶段关键帧（含相对偏移/状态原型），$\ell_{k'}$ 为技能/子任务文案；另生成负例对（倒序/乱序/跨任务/扰动）供 I570 与 I571 对比学习。按 I561 做保标签轴增强；失败回放样本记为困难集用于验证器诊断监督与重校准。

**定义 203（软截断安全尾）**：固定块长 $T_a$。选择有效前缀 $h_t\in\{1,\dots,T_a\}$，返回
$$\tilde A_t(h_t)=[a_0,\dots,a_{h_t-1},\,\mathrm{Settle}(a_{h_t-1}),\,\mathrm{Hold},\dots,\mathrm{Hold}]_{0:T_a-1},$$
默认 $h_t=T_a$。仅在触发风险时选择更小 $h_t$，其代价/收益判据
$$J(h)=\hat\rho_t(h)\,\Delta S_{\text{harm}}(h)+(T_a-h)c_{\text{idle}}+\lambda_{\text{TV}}\mathrm{TV}(\tilde A_t(h)),\qquad h_t^*=\arg\min_h J(h),$$
并加约束 $h_t^*=T_a$ 若风险低于阈值或本 episode 空闲比例超预算。**注意**：下一次 `get_action` 仍在完整 $T_a$ 步后到来；$\tilde A$ 不提前重规划，只阻止尾段继续错误动作并让状态在下次调用时稳定。

### 5. 算法伪代码

```python
# ── 离线：步骤锚图 & 数据 ─────────────────────────────────────────────
def build_step_graphs(demos_by_task, official_rubrics=None):
    graphs = {}
    for task, demos in demos_by_task.items():
        segs = segment_demos(demos)           # 夹爪开合 + EE 速度低谷/停顿 + 视觉变化
        protos = cluster_keyframes(segs)      # 每阶段关键帧/状态原型
        graph = make_graph(protos, segs)      # 节点头 + 技能/子任务文案（离线VLM/模板）
        graph.w = map_to_rubric(graph, official_rubrics.get(task)) \
                  if official_rubrics else duration_freq_proxy(graph)
        assert abs(sum(graph.w.values()) - 100) < 1e-6
        graphs[task] = graph
    return graphs

def build_subgoal_dataset(demos, graphs, aug_ops):
    tuples, negs = [], []
    for task, graph in graphs.items():
        for ep in demos[task]:
            segs = align_segments_to_graph(ep, graph)
            for s in segs:
                tuples.append(dict(obs=s.obs_hist, goal=s.next_keyframe,
                                   skill=s.skill_text, actions=s.actions_chunk,
                                   weight=s.w, progress=s.progress))
            negs += [reversed_pair(s) for s in segs] + shuffled_pairs(segs)
    augmented = apply_axis_ops(tuples, negs, aug_ops)   # I561 保标签
    return augmented

# ── 在线：每端口独立会话（reset 清空）──────────────────────────────────
class SCOPE:
    def __init__(self, base_vla, verifier, graph_bank, planner_cfg, emb, hand_det):
        self.vla, self.f_theta = base_vla, verifier
        self.bank, self.cfg = graph_bank, planner_cfg
        self.phi, self.hand = emb, hand_det
        self.reset()

    def reset(self):
        self.hist = RingBuffer(keys=OBS_KEYS, offsets=OBS_DELTA_INDICES)
        self.prev_chunk = None
        self.state = PlannerState(node=0, retries={}, budget=self.cfg.B0, sigma=0.0)
        self.idle_spent = 0

    def get_action(self, obs):
        self.hist.push(obs)
        task = map_language_to_task(obs.language, self.bank)   # 指令固定，开局可缓存

        # ① I562 残差与接触状态（用上拍实际命令与本拍状态/历史）
        e = residual(self.prev_chunk, obs, self.hist)
        q = self.f_theta.contact_head(e, obs, self.hist)

        # ② I570 进度信念与故障诊断
        b, p, diag = self.f_theta.progress(self.hist, task, q)

        # ③ I573 五轴偏移（嵌入距离 + 人手/遮挡 + 残差尖峰）
        sigma = axis_shift(obs, self.phi, self.hand, self.bank[task], e, self.hist)
        self.state.sigma = sigma

        # ④ I572 得分预算规划
        act, g, h = self.planner(task, b, p, q, diag, sigma, self.state)

        # ⑤ I571 目标条件化 VLA（默认回退：无 g/z 的纯语言基座）
        z = tokenize(p, q, diag, sigma)
        chunk = self.vla.infer(self.hist.window(obs), obs.language, goal=g, state=z)

        # ⑥ I575 软截断安全尾（仅高风险；保持固定 T_a schema）
        if act == "retry":
            chunk = self.vla.infer(self.hist.window(obs), obs.language,
                                   goal=self.regrasp_goal(task, diag), state=z)
        elif act == "park":
            chunk = self.park_chunk(obs)
        if act in ("retry", "park") or h < self.cfg.Ta:
            chunk = soft_abort_tail(chunk, h, self.cfg.Ta, self.idle_spent,
                                    self.cfg.idle_budget)
            self.idle_spent += self.cfg.Ta - h

        # I567 工程卫生：率限/平滑/幅值夹紧
        chunk = compliance_smooth(chunk, self.cfg.delta_max)
        self.prev_chunk = chunk
        self.ledger.append(dict(task=task, node=self.state.node, p=p, q=q,
                                diag=diag, sigma=sigma, act=act, h=h))
        return chunk

    def planner(self, task, b, p, q, diag, sigma, st):
        G = self.bank[task]
        # safe default: advance
        act, h, g = "advance", self.cfg.Ta, G.next_goal(st.node)
        if diag and q in ("slip", "empty") and st.retries.get(st.node, 0) < self.cfg.Rmax:
            act, g = "retry", G.recovery_goal(st.node)
            st.retries[st.node] = st.retries.get(st.node, 0) + 1
        elif diag and diag.unreachable and G.can_skip(st.node):
            act, g = "skip", G.next_independent_goal(st.node)
        elif (q == "blocked") or (st.budget < self.cfg.eps) or \
             (sigma > self.cfg.tau_sig and p < self.cfg.p_low):
            act = "park"
        # I575: high risk -> shrink active prefix (hold tail), never changes T_a
        if act in ("retry", "park") or (q in ("slip", "blocked") and sigma > self.cfg.tau_sig):
            h = choose_prefix(self.cfg.Ta, risk=diag.risk if diag else 0.5,
                              idle_left=max(0, self.cfg.idle_budget - self.idle_spent))
            st.budget -= h
        else:
            st.budget -= self.cfg.Ta
        return act, g, h
```

```python
# ── 训练/校准（离线）────────────────────────────────────────────────
def train_scope(base_ckpt, goal_tuples, verifier_data, cfg):
    verifier = train_verifier(verifier_data)          # 进度/阶段/故障多任务 + 接触通道
    calibrate_verifier(verifier, verifier_data.holdout)  # ECE/阈值/置信门控
    vla = lora_finetune(base_ckpt, mixture=[
        (goal_tuples, 0.5), (base_action_data, 0.5)   # 目标条件 + 动作克隆混合
    ], drop_goal=0.2, drop_state=0.2)
    planner = fit_planner_thresholds(local_arena, verifier, vla, cfg)
    return vla, verifier, planner

# ── Serving（I568 工程卫生，非创新点）────────────────────────────────
# N 个端口 8765..8765+N-1；每端口独立 scope.reset()/RingBuffer/ledger
# 共享后端：异步队列 + 背压 + 每端口隔离会话；watchdog 超时用安全保持块降级
```

### 6. 复杂度与资源预算

| 模块 | 离线 / 在线 | 计算/存储复杂度 | 资源假设 |
|---|---|---|---|
| I569 步骤锚图 | 离线一次 + 迭代 | 32 任务 × ~1k ep；阶段分割 O(帧)，聚类 O(段数) | CPU 集群；811GB 数据流式处理；少量人工核图 |
| I574 回顾重标注 | 离线 | 每 demo ~K 阶段 × chunk；负例 2–4× | CPU 存储 + 离线 VLM 文案（小规模）；可选本地台生成失败样本 |
| I570 验证器 | 训练 + 在线 | 轻量编码器/GRU；每 chunk 一次 | 1 张推理级 GPU 或 CPU 量化；目标 <50ms/chunk |
| I571 目标条件化 VLA | 训练 + 在线 | 3–5B 基座 LoRA/适配器；额外 token 少 | 预估数百 GPU·h（待基准）；推理延迟需与 §6 对齐 |
| I572 规划器 | 在线 | 规则/小表；O(动作集) | CPU 微秒级；阈值本地校准 |
| I573 偏移监测 | 在线 | 嵌入前向 + kNN；可缓存 | CPU/GPU 毫秒级；原型库内存小 |
| I575 软截断 | 在线 | O(T_a) 插值 | <0.1ms；成本是空闲时间与动作统计审计 |
| I562 残差 | 在线 | O(7·L) + 小判别器 | CPU；依赖 P0 state 语义核查 |
| 服务 (I568) | 在线 | N 端口状态隔离/并发 | 按 N 预留 GPU/CPU；watchdog 降级 |

**预算假设（需按队伍实际重估）**：离线处理 1 周内可完成；验证器训练 <1 GPU·天；VLA 适配 1–4 张 A100/H100 数天到数周；在线每 chunk 额外总开销目标 <100ms（通过缓存、只对关键 chunk 调 VLM 验证器、其余用轻量头）。

### 7. 实验设计

- **E0（P0，最先做）规则/接口/语义核查**：①人工核读飞书规则（S7），提取 32 任务 Scoring Steps 的准确名称/权重/满分定义、五轴官方命名、评测次数/时长；②核对 Runs 任务名与 HF 任务名映射（S2 vs S6）；③跑通官方示例 run_server/run_client（S5），确认 T_a、obs_delta_indices、N 端口、token；④检查 `state.*_arm` 是否含速度/电流/力矩；⑤核对 head_stereo ↔ cam_*_high 相机映射。产出：对齐报告与可执行配置。
- **E1 步骤锚图质量**：在 32 任务 demos 上做阶段分割/聚类；指标：阶段数分布、跨 episode 聚类一致性、边界对齐人工抽检准确率（目标 ≥80%），以及节点与官方 Scoring Steps 的匹配率（P0 后）。假设：每任务 3–10 个主阶段可稳定恢复；若匹配率低则改为官方 rubric 直接建图。
- **E2 进度验证器与接触证据**：hold-out 任务/episode + I561 扰动生成失败样本；指标：进度 MAE、阶段 Acc、失败检测 AUROC/AUPRC、诊断 F1、ECE；对比纯视觉 vs +残差 vs +历史。假设：+残差提升 failure F1 ≥0.05–0.10（若残差有效）；检测延迟 ≤1 chunk； envision 阈值误报率 <10%。
- **E3 得分预算规划 vs 固定块**：同一 I571 模型、同一本地评测台；A/B：无规划 / 仅 retry / 全动作（retry+skip+park）；指标：成功率、步骤分代理、失败平均部分分、重试次数、park 次数。假设：成功率 +3–6pp，步骤分 +6–10，失败部分分 +4–8；skip 只在依赖满足时启用。
- **E4 五轴偏移监测**：在位置/干扰物/背景/未见物品/人为干扰的本地留出集（I561 生成 + 真机小样本）；指标：偏移分数 AUROC、误报率、五轴分组成功率、与不启用调制对比。假设：偏移 AUROC ≥0.80；启用后在 novel/bg/dist 轴提升 ≥2–4pp，pos 轴不降 >1pp。
- **E5 目标条件化策略与回顾重标注**：消融 base VLA（语言） / +goal / +state / +both / +I561 增强；指标：32 任务平均成功率与步骤分、长程任务子集、接触富子集。假设：+both 相对 base +4–8pp；长程/接触组收益更大；goal dropout 保持回退性能。
- **E6 软截断安全尾**：固定 T_a ∈ {4,8,16} 与风险阈值/空闲预算网格；指标：成功率、步骤分、空闲步比例、动作 TV/离群值、§6 风格延迟 p99。假设：在接触富/易翻倒任务上避免 ≥3pp 的失败损失；空闲步比例 <10%；动作统计在安全范围。
- **E7 官方评测路径**：先注册模型（S4），用**不计分单任务调试**分别验证高接触任务（PlugCharger/Unlock/ZipUp/SyringeWaterTransfer）与长程任务（ArrangePlates/StackBowls/FoldTowel）各 1–2 个，校准 verifier/planner 阈值；再预约计分多任务，记录真实成功率/步骤分与 Runs 视频证据；若榜单快照可登录复核，则以其为准更新目标。最低目标：相对自有基线成功率 +5pp、步骤分 +8；冲榜目标：进入快照前 3 区间（27.9% / 37.9 以上，需按真实评测重设）。

### 8. 风险登记（R594–R607；U56 R581/R582 等仍适用；U55 及更早随信任线冻结）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R594 官方 Scoring Steps 定义/权重未核读，代理图错位 | 规划优化错目标 | 高 | P0 人工核读飞书；官方 rubric 直接建图；保留时长代理回退；单任务调试验证 |
| R595 进度验证器误判（假停滞/假故障） | 错重规划、浪费步骤分 | 中 | 置信门控 + 滞回 + retry 上限；默认 advance；留出集校准 ECE/AUROC |
| R596 在线延迟/波动被 §6 审计 | 成绩可信度/排名受损 | 中 | 轻量缓存验证器；仅 chunk 边界调用；watchdog 降级；延迟 p99 压测 |
| R597 残差代理在 G1 低层控制器下不敏感 | I562 通道失效 | 中 | 视觉/夹爪模式兜底；常开降级；只在置信高时并入证据 |
| R598 I571 对目标关键帧/状态 token 过拟合 | 泛化反降 | 中 | goal/state dropout；混合原始动作损失；跨任务/轴留出；回退纯语言 |
| R599 软截断空闲浪费步数/时间 | 分数下降 | 中 | 仅高风险触发；空闲预算上限；T_a 扫描；离线估计收益与代价 |
| R600 软截断/保持动作被动作统计审计标异常 | 可信度风险 | 中 | 平滑收敛模板、限速、低频触发、日志自查；必要时改用全局小 T_a |
| R601 五轴偏移监测误报过度保守 | 正常任务被拖慢 | 中 | 有界调制；阈值滞回；误报回归测试；pos 轴不退化约束 |
| R602 阶段分割/自动文案噪声 | 验证器/策略标签错 | 中 | 人工抽检；置信加权/loss mask；保留干净子集；每任务 <10 主阶段 |
| R603 官方 Runs 视频/Details 不可抓取 | 失败数据缺料 | 中 | 以本地评测台/自录为主；官方仅校准；S2 快照可作弱线索 |
| R604 榜单快照与直抓不一致（Coming Soon） | 目标/基线误设 | 中 | 登录复核；不赌单一名次；以自有基线与官方调试评测为准 |
| R605 与 RePlan-VLA/APE/PACE 等已有思路重合 | 新颖性弱 | 中 | 明确差异：步骤锚图对齐得分点、残差接触证据、固定块软截断、得分预算动作集、五轴偏移调制；按相关工作总结贡献 |
| R606 多端口共享后端并发/状态串扰 | 评测失败/异常 | 中 | 每端口独立会话与历史；异步队列+背压；并发压测与状态隔离测试 |
| R607 20%–30% 基线高波动，增量信号被噪声掩盖 | 结论不可靠 | 中 | 多随机种子/配对任务分析；本地与官方分层验证；先小样本消融再提测 |

**最大风险**：**官方 Scoring Steps 代理与验证器可信度联合失效（R594+R595）**——若 $G_\tau$ 与官方评分点严重错位，或验证器在真实硬件接触段误差过大，得分预算规划会优化错误目标并可能比盲执行更差。缓解：P0 第一优先人工核读官方 rubric/调试；规则版 planner 只做保守 retry/park，不做激进 skip；验证器置信不足时默认退回基础 VLA；所有增益必须先在本地配对留出集和单任务调试模式复现。

### 9. 修剪与继承表（U47→U57）

| 来源 | 处置 | U57 去向 |
|---|---|---|
| U47 活体地图/缺口侦察 | 冻结（降维保留概念） | 数据采集优先级仅作可选 |
| U48 定价/预算分配 | 保留（降维） | I572 得分预算；I569 权重代理 |
| U49 三层验证、U50 场景图迁移界、U51 流式证书、U54 认证/Δμ仿真、U55 联邦/互验/账本/分布式 CBF | 冻结 | —（竞赛无机队/无认证/评分不含） |
| U52 安全契约/CBF/事务 | 部分保留 | I572 park/安全动作；I575 软截断；I567 平滑（工程） |
| U53 开放集检测/屏蔽恢复 | 保留（降维） | I573 五轴偏移监测；I570 故障诊断 |
| U56 I561 AxisAlignedAugmentation | 保留收窄 | 服务于 I570/I571 的轴不变性训练 |
| U56 I562 ResidualForceProxy | 保留深化 | 降为 I570 接触证据通道（仍 P0 风险项） |
| U56 I563 ContactConditionedVLA | 合并 | I571 目标/状态条件化 VLA |
| U56 I564 FailureDataEngine | 合并 | I574 回顾重标注 + I573/I570 困难样本校准 |
| U56 I565 InteractionResilienceFSM | 合并 | I572 的干扰/恢复触发分支（不再独立 FSM） |
| U56 I566 IntraChunkRiskShaping | 升级 | I575 软截断安全尾 + I572 风险触发 |
| U56 I567 JointLevelCompliance | 冻结为工程卫生 | 部署平滑/限速（必须但不算创新点） |
| U56 I568 InferenceServing | 冻结为工程卫生 | N 端口/隔离/延迟看门狗（必须但不算创新点） |
| U57 新增 | — | I569 步骤锚图；I570 接触感知进度验证；I571 目标条件化 VLA；I572 得分预算规划；I573 五轴偏移监测；I574 回顾重标注；I575 软截断安全尾 |

### 10. 一句话押注

最值得押注的创新点：**I569+I570+I572+I575「步骤锚规划-接触验证-得分预算-软截断保分」**——在固定 chunk、无力矩观测、失败也有 13–15 分部分进展的赛题结构下，把示范切成得分点对齐的子目标图，用接触残差+视觉验证进度，在块边界按期望步骤分决定推进/重试/跳过/保分，并用 API 合法的软截断阻止错误动作继续伤害已得进展。
<!-- ARTIFACT:END -->
