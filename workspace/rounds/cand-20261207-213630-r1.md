# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UB 参赛创新研究（灵感循环 · 第 1 轮 · session r4）· 灵感词：双臂协调 × 零样本泛化 × 快速原型

**上一循环基础**：r3 会话两轮建立 SC2M-6/7（UniBot-V2/V3）骨架与已核实事实 F1–F30（2026-12-07 检索）：SCB-Sparse-Material-Stage 主干、AFW+SRA 监督飞轮、HTD 分层任务分解、E-Front-Stage 后验、JOE-SPAC 观测器、VSEC 进化回路、HWM 混合世界模型、MOSA 全身枢轴、SLA-Ladder 服务蓝图。本轮**不推倒重来**：以三个新灵感词重新扫描竞争格局，对继承创新集做「保留 / 修剪 / 冻结」处置，新增三条创新线 **BRA（双臂协调）、CANON（零样本泛化）、RH（快速原型）**，打包为 **UniBot-V3.1（SC2M-8 / BZR-SPRINT）**，并建立创新点清单 v1 供后续轮持续深化与修剪。

## 0. 继承声明：r3 遗留 → 本轮处置

| r3 资产 | r3 自报风险 | 本轮处置 | 依据 |
|---|---|---|---|
| HWM 四路消费（意图/反事实/进度/失败） | R-T22 OOD 同源放大、R-T25 数据不足 | **修剪**：只保留「进度 + chunk 失败预警」双头轻量版（步骤分直接回报，F23）；行为 rollout 与混合反事实冻结 | 榜单未发布（F32）、第三方信息为零（F37）：先落确定性收益；V-JEPA 2 证明潜空间路线可行但吃数据（F38） |
| MOSA RELOCATE | R-T23 规则未明 | **冻结**：pivot≡0 恒零回退（动作逐位等于 V2），待规则人工核实后解冻 | 飞书规则仍未核实（F30/F36） |
| SLA-Ladder | R-T24 断路器抖动 | **保留降维**：延迟审计 + 两级降级并入 RH 成为混沌套件一等功能 | F29/F34 §6 延迟与动作统计被记录、可能公布 |
| SCB 主干 / AFW+SRA / HTD / E-Front / JOE-SPAC / VSEC | 继承 | **保留**为骨架 | — |
| （无） | 双手任务无显式协调结构；泛化五景无针对性对策；真机迭代慢 | **新增**：BRA / CANON / RH | 本轮灵感词 + F33/F34/F35 |

## 1. 赛事核实增量 v8（2026-12-07，继承 F1–F30）

| # | 本轮新增事实 | 来源（检索日期 2026-12-07） | 与本轮的关联 |
|---|---|---|---|
| F31 | 官网确认赛事定位：单模型多任务、真实硬件统一评测，围绕「抓取、放置、双手协调」；参赛流程 = 注册（邮件开通）→登录→提交模型→预约测试→本地部署 observation→action API→评测系统自动连接真机→成功率与步骤分实时上榜；挑战页口径：32 任务 / 32000 演示 / 169 小时 | unibot.unitree.com（index/challenges.html） | 双手协调与抓放并列官方核心任务族——BRA 直接对标 |
| F32 | **leaderboard.html 与 runs.html 仍显示 Coming Soon**——榜单与运行记录未发布；用户口径「榜首成功率不到 30%」保持为待核实工作假设 H-L1 | leaderboard.html、runs.html | 头部方案做法无法检索：瓶颈分析靠接口/数据集第一性推理 + 用户口径；RH 的离线代理指标成为无榜期间唯一可优化目标 |
| F33 | HF collection 列出 32 个任务数据集全名（G1_Dex1_*，969–1.53k episodes，2026-10-14 更新）：HangCup、ArrangePlates、ArrangeTestTubes、ZipUp、ColorArrangement、Unlock、DisconnectEthernet、ConveyorSorting、FruitCollection、FoldTowel、OrganizeBookshelf、FruitSorting、SpellRobot、OrganizePencilCase、OrganizeStationery、StackBowls、StoreCups、OrganizeTools、PackDoll、PackBag、PackPhone、StoreEarphones、StorePaddle、PaperCupStacking、PickOutBatteries、ToolboxStorage、PlugCharger、SyringeWaterTransfer、PlugInEthernet、PlacePhotoFrame、RemovePinnedNote、PourOutMedicine | huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset | 命名学给出**双手任务候选子集**：FoldTowel、ZipUp、SyringeWaterTransfer、PackBag/PackPhone/PackDoll、PlugCharger、DisconnectEthernet、StackBowls 等（待逐任务视频核实）；CANON 的「未见物品」候选池 = 32 数据集物体库 |
| F34 | 提交仓库接口全文核实：观测 = 4 相机（cam_left/right_high + cam_left/right_wrist，480×640 RGB，**无深度**）+ left/right_arm[7] + left/right_ee_pose_gripper_base[6]（base 系 xyz+rpy）+ 双夹爪[1] + lower_body[15] + language（标量字符串，无时间轴）；动作 = 共享键 left/right_gripper[1] + **pivot[7]**（每步必返），joint 模式 left/right_arm[7] 或 ee 模式 left/right_ee_pose_gripper_base[6]（互斥）；obs_delta_indices 历史堆叠（偏移≤0、严格递增、不足首帧填充）；image_resize 可降采样；action_chunk_size 自定义；评测 = N 台机器人随机顺序、**8765 起 N 个连续端口且端口数精确等于 N**，两种部署（每端口独立进程 / 共享模型须自行并发 + 每端口状态隔离）；§6：每步响应延迟及波动、返回动作统计规律被记录、可能随结果公布 | github.com/unitreerobotics/unibot_submission §1–§6 | 双臂状态/动作**对称完整暴露**且 EE 位姿同在 base 系——BRA 的相对表征与协调后处理**无需任何接口变更**；无深度 → CANON 背景鲁棒只能靠视觉表征；历史堆叠 → 相位耦合有免费时序输入 |
| F35 | 仓库自带**本地评测桩**：example_env.py（按 §2 产出观测、按生产评测器同款校验返回动作）+ run_server.py / run_client.py（端到端校验）+ PolicyService（websockets + msgpack）+ ExamplePolicy；依赖仅 numpy/msgpack/websockets/Pillow | 同上 §5 | RH 快速原型台的**官方地基已存在**——扩展而非自建 |
| F36 | 规则文档为飞书（中文 scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh，英文 …/ZNHIdaGx0oPOlBxNVxkcswqqnnh），JS 渲染抓取仅得空壳——**泛化 5 类细则、评分权重、自主移动合法性仍未核实** | challenges.html 提供的飞书链接 | CANON 的五景对策与 MOSA 解冻条件都挂在「规则人工核实」上 |
| F37 | Bing 搜索「UniBot Unitree 世界挑战赛 排行榜」无任何第三方报道/榜单讨论（结果全为无关同名项目：unibot.app 交易终端、UbiBot 传感器、unibot.in 客服等）——赛事公开信息基本只有官方渠道，**无头部方案技术细节可查**；同时确认用户所指确为宇树 UniBot（unitreerobotics 的 HuggingFace/GitHub 链接与官网一致） | bing.com 搜索（2026-12-07） | 竞争分析只能做结构性推断；接口级/工程级创新无先例可抄，差异化本身成为策略 |
| F38 | 文献锚点核验：π0（arXiv:2410.24164，RSS 2025）——VLA flow matching，双臂平台折叠衣物等长程任务；RDT-1B（arXiv:2410.07864）——**明确以双手操作为出发点**，诊断「双手协调 → 动作分布多模态 + 数据稀缺」，zero-shot 到未见物体/场景、1–5 演示学新技能；V-JEPA 2 / V-JEPA 2-AC（arXiv:2506.09985）——自监督视频世界模型 + <62h 机器人数据后训练，**零样本**部署 Franka 抓放 | arxiv.org/abs/2410.24164、/2410.07864、/2506.09985 | BRA 的学术诊断与官方接口吻合；CANON 的两条被验证路径 = 大规模预训练特征与潜空间规划 |

## 2. 竞争格局与瓶颈刻画（H-L1 工作假设下）

H-L1（用户口径，待 F32 解除）：榜首平均成功率 < 30%。无榜单可查（F32/F37），做**结构性推断**而非抄作业：

- **失分面 1｜双手协调任务族**（F31 官方分类 + F33 命名学）：双手动作分布天然多模态（RDT-1B 诊断，F38），每任务仅 ~1k 演示（F33）不足以让通用 VLA 自行发现协调结构；对称输出双臂 chunk 时，「一臂等另一臂」的相位关系是隐式的，模仿学习最易在此失败。
- **失分面 2｜泛化五景**：32 个单任务数据集（F33）在固定机位/固定桌面收集，位置/干扰物/背景/未见物品/人为干扰五景在训练分布外；无深度输入（F34），背景/干扰鲁棒只能靠视觉表征；未见物品无直接监督。
- **失分面 3｜迭代基础设施**：真机评测须预约（F31），榜单未出、细则未核实（F32/F36）——在高频真机反馈缺失下，迭代速度与回归安全（每改一处不退步）是隐性排名因子；延迟稳定性条款（F34 §6）使「服务质量」也可失分。

推论：在 <30% 水位上，**消除方差（长尾任务、回归退步、延迟抖动）与挖掘结构（双臂协调、任务先验）的边际收益，可能高于堆更大的通用模型**——三个灵感词恰好分别覆盖三个失分面。

## 3. 痛点表（本轮重排 B1–B6）

| # | 痛点 | 证据 | 影响 |
|---|---|---|---|
| B1 | 双手任务无显式协调结构：角色分配、相位同步、跨臂避碰全靠策略网络从 ~1k 演示隐式学 | F31/F33/F38 | 双手任务族成功率结构性偏低（失分面 1） |
| B2 | 泛化五景缺针对性对策：位置/背景/干扰/未见物品在训练分布外，无深度兜底 | F33/F34/F36 | 泛化评测直接扣分（失分面 2） |
| B3 | 真机迭代慢 + 榜单/细则双盲：预约制评测、无榜可对标、规则未核实 | F31/F32/F36 | 改动风险不可控，错误迭代方向浪费真机时段（失分面 3） |
| B4 | 监督稀缺 + 组合爆炸（继承）：32 任务 × 5 泛化景 × 步骤分得分点 | F23/F33 | 单模型容量必须靠结构先验而非数据堆叠 |
| B5 | 延迟/动作统计被记录并可能公布（继承） | F29/F34 §6 | 服务质量是隐性得分项 |
| B6 | pivot[7] 与 lower_body[15] 仍无消费者（继承） | F26/F34 | 7 维自由度闲置（本轮维持冻结，挂规则核实） |

## 4. 灵感词交叉分析（直觉 → 形式化雏形）

### 灵感 1「双臂协调」→ BRA 双臂角色-锚点协调层（策略适配层）
**直觉**：F34 显示双臂状态/动作对称完整暴露、EE 位姿同在 base 系——协调结构可在**不改主干**的前提下作为 chunk 级适配层实现。人类双手操作天然不对称（Guiard 运动链：非利手稳定/利手操作）；RDT-1B 诊断（F38）说明双手难点在多模态动作分布与数据稀缺——把「角色 + 锚点 + 相位 + 自碰」四个结构先验显式化，正是用先验换数据；角色先验可从 32k 演示**离线免费提取**（速度能量/接触时序聚类），零标注。
**雏形**：角色先验 ρ_k（任务 k 双臂角色分布，离线提取）+ 锚点系相对表征 + 相位耦合软约束（演示统计导出的相位滞后）+ 双臂自碰 CBF；全部适配级、可一键旁路（BRA off = 原样透传，逐位一致）。

### 灵感 2「零样本泛化」→ CANON 规范化观测与语义原型映射栈（表征层）
**直觉**：五景中「位置」用规范化（相对桌面锚点表征）+ 演示轨迹重定向增广压掉；「背景/干扰物」用冻结基础模型特征 + 强光度增广 + 显著性掩码（无深度输入，F34，只能靠表征）；「未见物品」用语义原型映射——32k 演示物体库（F33）构成原型池，未见物体映射到最近原型迁移任务参数（抓取偏移/接近方向/夹爪开度），RDT-1B 与 V-JEPA 2-AC 的零样本结果（F38）佐证路线；「人为干扰」继承上一循环 SPAC/HWM 双头线。关键约束：评测期参数冻结，零样本必须**烘焙在权重与预处理里**，不能在线适应。
**雏形**：CANON-P（位置规范化 + 轨迹重定向增广，训练期）、CANON-V（冻结基础特征 + 光度增广 + 目标显著性掩码）、CANON-S（未见物体 → 原型检索 → 参数迁移 + 几何校验），各景独立开关。

### 灵感 3「快速原型」→ RH 快速原型评测台 + 任务分诊（基础设施层）
**直觉**：官方已给本地评测桩（example_env.py 按生产评测器同款校验，F35）——RH 不是自建仿真器，而是把官方桩扩展成**全链路离线迭代台**：N 端口 mock 评测器（含延迟审计，对齐 F34 §6/F28 并发与隔离）、32k 演示回放的离线代理指标（chunk MSE/FDE、按得分点分解）、回归门（相对 last-accepted 版本逐任务代理分差阻断）、组件开关矩阵、任务分诊矩阵（32 任务按双手复杂度 × 泛化暴露 × 历史覆盖排序）。真机时段稀缺时，RH 决定每次预约测什么、敢不敢改。
**雏形**：proxy score $\hat J(\pi)$ 分解到任务×得分点；triage 优先级 $P_k = w_1 \mathbb 1[\text{双手}_k] + w_2 \text{泛化暴露}_k + w_3 (1-\text{历史覆盖}_k)$；回归门 = 相对 last-accepted 任一任务回退 > 1pp → 阻断真机预约。

### 三词交汇
RH 为 BRA/CANON 提供**快速 A/B 与回归安全**；BRA 的角色先验由 RH 的演示离线分析免费产出；CANON-S 的原型库同时服务 BRA 的 handover 场景（未见物体的双手交接参数）；三者共享「advisory/适配级 + 一键旁路」的设计纪律——全部零等价回退。

## 5. 统一命题（UniBot-V3.1 / SC2M-8 / BZR-SPRINT）

$$\boxed{\text{SC2M-6/7 骨架（保留件）} \xrightarrow{\ \text{BRA 双臂协调适配层} \times \text{CANON 零样本泛化栈} \times \text{RH 快速原型评测台}\ } \text{结构先验换数据 · 表征换泛化 · 基建换迭代速度}}$$

四句话：骨架全继承（HWM 修剪为进度/失败双头、MOSA 冻结、SLA 并入 RH）；**策略层新增 BRA**——角色/锚点/相位/自碰四个显式协调先验，适配级注入、免重训（双臂协调）；**表征层新增 CANON**——P/V/S 三景对策全部离线烘焙（零样本泛化）；**基础设施新增 RH**——官方评测桩扩展的全链路离线迭代台（快速原型）；整体 UniBot-V3.1 交付：参数集 + 原型库 + 角色先验表 + 代理指标基线 + 回归门记录，版本门槛 = 合法性审计（hash 一致）+ 全链旁路开关。

## 6. 风险表（继承 + 新增）

| 编号 | 继承 | 风险 | 缓解 | 回退 |
|---|---|---|---|---|
| R-T1–R-T26 | r3 全表 | 同 SC2M-7 | 继承；R-T22 因 HWM 修剪收窄至双头；R-T23 维持冻结 | 继承回退链 |
| R-T27 | 新 | **BRA 相位先验与主干 chunk 冲突**：演示统计的相位先验在干扰/泛化场景失配，软约束反而拉偏动作 | 先验权重自适应（相对演示似然门控）；仅对高置信双手任务白名单启用；chunk 级混合而非覆盖 | BRA off（透传，逐位一致） |
| R-T28 | 新 | **CANON-S 原型误映射**：未见物体映射到错误原型 → 系统性错误抓取参数 | 原型距离阈值 + 几何一致性校验；低置信 → 通用抓取原语 | CANON-S off → 仅 CANON-V 表征 |
| R-T29 | 新 | **RH 代理指标与真机脱钩**：demo 回放 MSE 高 ≠ 真机失败，错误迭代方向浪费真机时段 | 代理指标只做「相对排序 + 回归门」，不做绝对预测；前 3 次真机预约专用于校准代理-真机相关性 | 退化为纯回归门（只防退步，不指方向） |
| R-T30 | 新 | **五景细则与用户口径不符**（F30/F36 未核实）：CANON 对策表按错误场景分布搭建 | 对策表按景独立开关 + 规则核实后重排；CANON-V（背景）在任何口径下都有效 | 逐景关闭 |

## 7. 本轮最大风险（一句话）

**R-T29（RH 代理-真机脱钩）是本轮的根风险**：BRA/CANON 的全部迭代都跑在 RH 的离线代理指标上，而官方评测桩只做格式校验、无物理（F35），demo 回放的 chunk MSE 与真机成功率/步骤分的映射完全未经验证——若相关性弱，本轮所有创新都会以「高代理分、低真机分」的方式失败且难以归因；因此「代理指标校准」必须作为 RH 第一优先级实验（前 3 次真机预约专用），并在校准完成前只允许 RH 做**回归门**（防退步）而非**方向指引**（选路线）。

## 8. 本轮押注（一句话）

当前最值得押注的创新点是 **RH 快速原型评测台**——零合法性风险、约 1 人周成本的纯工程基建，直接对冲延迟条款（F34 §6）、N 端口部署（F34 §5）与双盲迭代（F32/F36）三项约束，是 BRA/CANON 所有后续迭代的乘法因子；模型侧则押 **BRA 角色先验**（双手任务失分最结构化、先验可离线免费提取）。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB 产物：创新点清单 v1 + BRA / CANON / RH 技术设计（SC2M-8 / UniBot-V3.1 · 第 1 轮）

## 1. 创新点清单 v1（持续迭代；每点：动机/差异/可行性/资源/步骤/风险/状态）

### I-A BRA 双臂角色-锚点协调层【新增 · 灵感：双臂协调】
- **动机**：官方任务分类含双手协调（F31），命名学锁定双手候选任务族 FoldTowel / ZipUp / SyringeWaterTransfer / PackBag / PackPhone / PackDoll / PlugCharger / DisconnectEthernet / StackBowls（F33，待视频核实）；RDT-1B 诊断双手难点 = 动作分布多模态 + 数据稀缺（F38）——每任务 ~1k 演示不足以隐式学出协调结构。
- **与现有方案差异**：通用 VLA 基线（π0/RDT 类，F38）把双臂当拼接动作向量端到端学；BRA 把协调拆成四个可插拔显式先验（角色/锚点/相位/自碰），适配级注入、不重训主干。
- **技术可行性**：高——接口对称暴露双臂状态与动作、EE 位姿同在 base 系（F34），协调后处理无需接口变更；角色先验从 32k 演示离线聚类，零标注。
- **资源**：2 人周 + 1 GPU·1 天（角色聚类 + 门控校准）；无新增数据标注。
- **落地步骤**：①逐任务角色提取（双臂速度能量比 + 夹爪活动时序聚类 → ρ_k 与相位滞后 τ_k）②锚点系相对表征（推理时计算，零参数）③相位耦合 chunk 后处理（演示似然门控）④双臂自碰 CBF（解析距离下界）⑤RH 内 A/B 与回归。
- **风险**：R-T27（先验失配）→ 自适应权重 + 白名单 + 一键旁路。
- **状态**：新增（本轮深化对象）。

### I-B CANON 规范化观测与语义原型映射栈【新增 · 灵感：零样本泛化】
- **动机**：五景泛化（位置/干扰物/背景/未见物品/人为干扰，用户口径，F36 待核实）在 32 个单任务数据集的固定机位分布之外（F33）；无深度输入（F34）→ 背景鲁棒只能靠视觉表征；未见物品无直接监督。
- **差异**：不同于在线测试时适应（违反评测期参数冻结合法性），CANON 全部离线烘焙：P = 规范化 + 轨迹重定向增广（训练期）、V = 冻结基础特征 + 光度增广 + 显著性掩码、S = 原型检索迁移任务参数。
- **可行性**：中高——P/V 是成熟技术组合；S 依赖原型库质量，RDT-1B / V-JEPA 2-AC 零样本结果佐证（F38）。
- **资源**：P 0.5 人周（数据管线）+ V 1 人周（特征替换 + 重训）+ S 1.5 人周（原型库 + 检索 + 迁移）；4 GPU·2 天。
- **步骤**：①高相机桌面平面拟合 → EE/物体位姿相对桌面原点规范化 ②演示轨迹重定向增广（目标平移 → chunk 重定向，IK 一致性过滤）③冻结 DINOv2/V-JEPA 2 特征替换视觉编码器 + 光度强增广重训 ④物体库原型构建（32k 演示物体嵌入聚类，每原型挂任务参数先验 ψ）⑤S 推理管线（crop→嵌入→检索→参数迁移→几何校验→低置信回退通用抓取）。
- **风险**：R-T28（误映射）→ 距离阈值 + 几何校验 + 原语回退；R-T30（五景口径）→ 逐景开关。
- **状态**：新增（V 优先、P 次之、S 校准后启用）。

### I-C RH 快速原型评测台 + 任务分诊【新增 · 灵感：快速原型】
- **动机**：真机评测预约制（F31）、榜单未发布（F32）、细则未核实（F36）——迭代速度与回归安全是隐性排名因子；官方已提供本地评测桩（F35），扩展而非自建。
- **差异**：别人把 example_env.py 当格式校验工具；RH 把它升级为**全链路离线迭代台**（N 端口 mock + 延迟审计 + 代理指标 + 回归门 + 混沌 + 分诊）。
- **可行性**：极高——纯工程，官方桩直接扩展，零合法性风险。
- **资源**：1 人周 + 0 GPU（代理指标离线跑借训练机闲时）。
- **步骤**：①N 端口 mock 评测器（随机顺序 + 每端口状态隔离 + 延迟/jitter 注入审计）②离线代理指标（32 数据集 held-out 回放：chunk MSE/FDE、夹爪时序 IoU、得分点子段误差分解，对齐 F23 步骤分结构）③回归门（相对 last-accepted 任一任务回退 > 1pp 阻断）④组件开关矩阵 + 混沌清单 ⑤分诊矩阵（32 任务优先级）⑥代理-真机相关性校准（前 3 次真机预约专用）。
- **风险**：R-T29（代理脱钩）→ 校准通过前只做回归门。
- **状态**：新增（本轮第一优先）。

### I-D 继承项处置【修剪 / 冻结 / 保留】
- **HWM**：修剪为「进度 + chunk 失败预警」双头轻量版（步骤分直接回报，F23）；行为 rollout / 混合反事实冻结——R-T22 影响面从四路收到两路；资源 0.5 人周。
- **MOSA**：冻结（pivot≡0 恒零回退，动作逐位等于 V2）；解冻条件 = 规则人工核实自主移动合法性（F30/F36）。
- **SLA-Ladder**：保留降维——延迟审计 + 两级降级（L0 全功能 / L1 短 chunk 跳检索）并入 RH 混沌套件。
- **SCB 主干 / AFW+SRA / HTD / E-Front / JOE-SPAC / VSEC**：保留为骨架；CANON-V 的特征替换在主干视觉编码器上进行（一次重训同时服务两线）。

## 2. BRA 技术设计

### 2.1 形式化
设任务 $k$ 的演示集 $\mathcal D_k$，双臂动作 chunk $\mathbf a = [a^L_{0:T}; a^R_{0:T}]$（joint 或 ee 模式，F34）。
- **角色先验**（离线，RH 产出）：$\rho_k = (r^L_k, r^R_k) \in \{\text{lead},\text{assist},\text{neutral}\}^2$，由速度能量 + 夹爪活动占比聚类得到；
- **相位滞后**：$\tau_k = \arg\max_\tau \text{corr}(v^L(t),\, v^R(t+\tau))$（演示互相关峰值）；
- **锚点系**：assist 臂 EE 为原点的相对表征，仅内部使用，输出仍回 base 系（接口不变）；
- **相位耦合后处理**（chunk 级软约束）：
$$\tilde{\mathbf a} = \arg\min_{\mathbf a'} \|\mathbf a' - \mathbf a\|^2_{\Sigma^{-1}} + \lambda_\phi \sum_t \big\| \phi_t(a'^L) - \phi_{t-\tau_k}(a'^R) \big\|^2$$
闭式解 = 带相位对齐的低通混合（主干输出为均值，先验为偏差惩罚，$\Sigma$ 为 RH 离线估计的输出协方差）；演示似然门控 $\lambda_\phi \leftarrow \lambda_\phi \cdot \sigma((\ell_{\rm demo} - \ell_{\rm thr})/s)$；
- **双臂自碰 CBF**：$h(q^L,q^R) = d_{\rm ee} - d_{\rm min}$，chunk 内 violation 时 lead 臂让步、assist 臂保持；
- **零等价回退**：$\lambda_\phi = 0 \wedge$ CBF 未触发 ⇒ 输出与主干逐位一致。

### 2.2 伪代码（推理，chunk 级后处理）
```python
def bra_postprocess(chunk, obs, task_k):
    if task_k not in BIMANUAL_WHITELIST: return chunk          # 单手任务旁路
    rho, tau_k = role_prior[task_k], phase_lag[task_k]         # RH 离线产出
    lam = lam_phi0 * demo_likelihood_gate(obs, task_k)          # R-T27 门控
    if lam < lam_min: return chunk                              # 低置信 → 原样透传
    chunk_rel = to_anchor_frame(chunk, rho)                     # 锚点系（内部）
    out = to_base_frame(phase_blend(chunk_rel, tau_k, lam, Sigma), rho)
    return dual_arm_cbf(out, obs, yield_to='lead')              # 自碰让步
```

## 3. CANON 技术设计

### 3.1 五景 × 对策表（逐景独立开关；F36 核实后重排）

| 泛化景 | 对策 | 层级 | 依据 |
|---|---|---|---|
| 位置 | CANON-P：桌面锚点规范化 + 演示轨迹重定向增广 | 训练期 + 推理期表征 | 位置泛化 ≈ 坐标系等变，先验最便宜 |
| 干扰物 | CANON-V：显著性掩码（只保留任务相关区域）+ 目标物体 crop 通道 | 推理期表征 | 干扰物本质 = 注意力分配 |
| 背景 | CANON-V：冻结 DINOv2/V-JEPA 2 特征 + 光度强增广重训 | 训练期 | 无深度（F34）；基础特征对背景鲁棒（F38） |
| 未见物品 | CANON-S：物体嵌入 → 原型检索 → 任务参数迁移 + 几何校验 | 推理期先验 | 32k 演示物体库（F33）；零样本佐证（F38） |
| 人为干扰 | 继承 SPAC / HWM 双头线（进度+失败预警触发暂停/重规划） | r3 资产 | r3 会话 F21/F25 |

### 3.2 CANON-S 形式化
原型库 $\mathcal P = \{(e_i, \psi_i)\}$：$e_i$ = 演示物体嵌入（冻结基础模型多视角均值），$\psi_i$ = 任务参数先验（抓取偏移 $\delta_i$、接近方向 $d_i$、夹爪开度 $w_i$，该物体全部演示统计）。
推理：未见物体嵌入 $\hat e$ → $i^* = \arg\min_i \|\hat e - e_i\|$，置信 $c = \exp(-\|\hat e - e_{i^*}\|/\sigma_p)$；$c > \theta_p$ 且几何校验（检测框尺寸 vs 原型几何 $\chi^2$）通过 → 注入 $\psi_{i^*}$；否则回退通用抓取原语。

### 3.3 CANON-P 增广伪代码（训练期）
```python
def retarget_augment(demo, dx):                 # 桌面内 SE(2) 平移
    ee_tgt = demo.ee_targets + dx               # base 系目标平移
    ok, joint_tgt = ik_consistency(demo.joints, ee_tgt)
    if not ok: return None
    imgs_high = homography_warp(demo.cam_high, dx)   # 固定机位桌面单应近似
    return replace(demo, joints=joint_tgt, ee=ee_tgt,
                   imgs_high=imgs_high, imgs_wrist=demo.cam_wrist)
```
诚实声明：腕相机不做几何增广（物体平移后腕视角真实变化无法低成本重渲，接受该残差）；高机位单应仅在桌面平面假设内成立。

## 4. RH 技术设计

### 4.1 组件
1. **mock-eval**：N 端口 websockets+msgpack 服务（复用 PolicyService），随机顺序调度、每端口独立 reset/历史（F28 隔离）、延迟/jitter 注入审计（对齐 F34 §6）；
2. **proxy-scorer**：32 数据集 held-out 回放——chunk MSE/FDE、夹爪时序 IoU、得分点子段误差分解（对齐 F23 步骤分结构）；
3. **regression-gate**：组件开关矩阵 × 逐任务代理分，相对 last-accepted 回退 > 1pp → 阻断真机预约；
4. **chaos-suite**：GPU 抖动 / 网络抖动 / 组件超时 / 端口独占注入 + SLA 预算达成率报表；
5. **triage-matrix**：$P_k = w_1\mathbb 1[\text{双手}_k] + w_2\text{泛化暴露}_k + w_3(1-\text{历史覆盖}_k)$，输出 32 任务算力/时段排序；
6. **calibration**：代理-真机相关性（前 3 次真机预约专用，逐任务记录代理分 vs 真机成功率/步骤分）。

### 4.2 一周落地甘特（1 人）
D1–2 mock-eval（官方桩扩展）｜D3 proxy-scorer + 首轮基线代理分｜D4 regression-gate + 开关矩阵｜D5 chaos-suite｜D6 triage-matrix + 角色先验离线提取（I-A 步骤①）｜D7 基线报告 + 版本 hash 审计。

### 4.3 回归门伪代码
```python
def regression_gate(new_cfg, last_accepted):
    for task in TASKS_32:
        d = proxy_scorer.run(new_cfg, task) - last_accepted.score[task]
        if d < -0.01: return BLOCK(task, d)              # 回退 > 1pp 阻断
    return PASS(commit_hash(new_cfg))
```

## 5. 集成与回退（零等价开关矩阵）

| 开关 | off 行为 | 合法性 |
|---|---|---|
| BRA | chunk 原样透传（逐位一致） | 适配级，零参数 |
| CANON-P/V | 原观测/原增广管线 | 训练期一次性，评测期冻结 |
| CANON-S | 不注入 ψ，通用抓取原语 | 先验注入，零参数 |
| HWM 双头 | 不预警，纯主干 | 冻结前向 |
| MOSA | pivot≡0 | 协议要求照常返回（F34） |
| SLA/RH 降级 | 固定 L0 | 零参数 |

## 6. 实验设计（判定门；本轮无真机结果——榜单未发布 F32，真机须预约 F31）

| 编号 | 实验 | 判定门 |
|---|---|---|
| E-C1 | RH mock-eval 与官方 run_client 逐位一致性 | 全端口 token/校验通过，0 REJECTED |
| E-C2 | 代理-真机相关性（3 次预约校准） | 逐任务 Spearman ρ ≥ 0.5 才允许 proxy 指方向 |
| E-C3 | 混沌演练延迟 CV | CV ≤ 0.15，p99 达成 ≥ 99% |
| E-A1 | 角色提取纯度（人工抽检 5 双手任务 × 20 episodes） | 标注一致率 ≥ 85% |
| E-A2 | BRA 相位耦合 A/B（RH 代理分，白名单任务） | 相位耦合任务 MSE/FDE ↓ ≥ 10%，其余任务无回退（≤ 1pp） |
| E-A3 | 双臂自碰 CBF 触发率 | 误触发 ≤ 0.5%/chunk，触发时 lead 让步成功率 100% |
| E-B1 | CANON-V 特征替换 vs 原编码器（增广子集 vs 干净子集） | 增广子集误差 ↓ ≥ 15%，干净子集回退 ≤ 1pp |
| E-B2 | CANON-P 重定向增广泛化（±10cm 平移外推子集） | 误差 ↓ ≥ 20% |
| E-B3 | CANON-S 原型检索离线留出 | 已见物体 top-1 检索 ≥ 90%；合成未见物体参数迁移误差 ≤ 2cm |
| E-F1 | UniBot-V3.1 全链 vs V3 基线（RH 代理 + 首次真机） | 代理加权分 + ≥ 4%，真机校准后复核 |

## 7. 本轮押注（一句话）

**RH 快速原型评测台**是当前最值得押注的创新点：唯一零合法性风险、约 1 人周成本，且同时直接对冲延迟条款（F34 §6）、N 端口部署（F34 §5）与双盲迭代（F32/F36）三项约束——所有模型侧创新（BRA/CANON）的验证速度都由它决定。
<!-- ARTIFACT:END -->