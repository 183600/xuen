# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 第 2 轮（灵感词：基准测试 / 视觉感知 / 数据集构建）

> 检索日期：2027-01-01（本轮全部来源当日复检）。范围核实不变：UniBot 指宇树「UniBot 世界挑战赛」（unibot.unitree.com）。
> 轮次编号说明：本轮提示词模板标注「第 1 轮」，但工作区已保存新循环第 1 轮成果（C66–C68）；为遵守「深化与修剪、不推倒重来」，本轮按**新循环第 2 轮**推进，创新点编号自 **C69** 续起。
> unibot.unitree.com 直连仍被 EdgeOne 拦截（HTTP 567，本轮实测）；官方页面一律经 r.jina.ai 读取。榜单/任务数据为 2027-01-01 复测快照。

## 0. 一句话判断

第 1 轮把主线定为「把开环基座变成闭环执行系统」（C66 OSV / C67 OLA / C68 CEL）；本轮三个灵感词指向同一层此前被低估的约束——**在官方评测时段需预约且稀缺、单次提交总平均成功率采样 σ≈2.2–2.5pp（前三差 1.8pp 在噪声内）、且 10/10 评测运行全部落在 5 类泛化扰动上的评测体制下，涨分的瓶颈不在「再聪明一点的模型」，而在「测得准（C69 OBT 基准孪生）、看得住（C70 VSS 统一视觉场景状态层）、练得对（C71 GDT 泛化定向数据构建）」**。C66 仍是技术主线；C69/C70 是其命中率与可验证性的前提，C71 直接对准评测分布与训练分布的结构性错位。修剪：FRC 裁撤，C63 并入 C71/C66。

## 1. 本轮检索核实：新事实与修正

### 1.1 榜单快照复测：与上轮完全一致

来源 [S4]（经 r.jina.ai）。8 模型 / 32 任务 / 256 条 task_metrics，数值逐项与上轮一致：MolmoAct2 29.7/39.0/44.02s、WALL-OSS-0.5 28.5、DreamZero 27.9、Spirit-v1.5 25.9、DM0 23.5、PI-0.5 22.8、GigaBrain-0 22.6、GR00T N1.5 20.5；前三差 1.8pp；任务均值 17.7–30.3；无任何模型-任务组合超过 42%。新增结构确认：JSON 顶层有 `generalist`（8 条排名）与 `specialist`（**空列表**——专才赛道尚无公开条目）两个汇总键；`generated_from: gen_leaderboard.py` 未变；`runs.html` 仍 256/256；「两位小数 vs 每任务 10 次」的口径矛盾未消除，所有榜单推导仍只作方向性证据。

### 1.2 任务 info.json：slug 修正、T31/T32 确认真空、unseen 轴语义修正

来源 [S2][S20]（本轮实抓 9 个 info.json）：

- **slug 勘误**：挑战赛页的官方 slug 与上轮假设不同：T13=`organize_test_cube`、T23=`store_racket`、T24=`sort_food_conveyor`、T27=`stack_bowls_three`、T29=`pack_iphone`、**T31=`pencil_case`、T32=`syring_water`**。上轮以 `organize_pencil_case` 访问 T31 得 404；本轮用正确 slug 确认：**T31、T32 的 `generalization` 字段为 `null`——「无泛化备注」属实**，并非 404 造成的假象（上轮结论侥幸正确、依据错误，本轮已修正依据）。
- **`unseen_object_3` 语义修正**：备注内容是**物体集合组成变化**而非「新增未见物体」：T12「缺少一把绿色锁」、T24「缺少不同的零食」、T07「只有一种相框」、T06「没有其他积木 只有塑料积木」、T26「不同的网线跟端口」、T25「缺少不同颜色的纸杯」。含义：①该轴主要是**删除/替换已知物体**，数据侧极易合成（资产增删即可）；②策略必须容忍目标物缺失/变体（语言指令仍指向原物）。
- **每任务发布 5 条示例 episode 视频**（info.json `episodes[]`，如 T31 episode_0004）：是 1000 条/任务演示的公开样例，可作为 E0b/E8 的特征与初始状态素材。
- 本轮抓取样本：T06/T07/T12/T16/T24/T25/T26/T31/T32；`human_1_note` 与 `human_4_note` 内容常相同或相近（T16 两处均为「将叠完的毛巾翻开」、T07 均为「相框向上移动」），**备注不区分干扰时点**——移动/撤销可发生在任意相位，终态复核必须贯穿回合。

### 1.3 数据集核实：32 个 LeRobot 格式数据集

来源 [S7]。HF Collection `unitreerobotics/unibot-v1-challenge-dataset` 含 32 个数据集，命名 `unitreerobotics/G1_Dex1_<Task>`（G1_Dex1_HangCup、G1_Dex1_Unlock、G1_Dex1_ColorArrangement 等），collection 元数据显示 `lerobot: true` 与 `datasetsServerInfo`，即 LeRobot 格式（视频+表格）。官方口径 32 任务 / 32000 episodes / 169 h（≈19 s/条、1000 条/任务）[S2]。个别 dataset 详情 API 返回 401（gated/待登录），字段与下载方式在拿到账号后核验。

### 1.4 引用复核（S8/S9/S10/S15）

arXiv 标题当日确认：2605.02881 = "MolmoAct2: Action Reasoning Models for Real-world Deployment"；2605.30877 = "Wall-OSS-0.5 Technical Report"；2602.15922 = "World Action Models are Zero-shot Policies"；2612.24864 = **"Camera is All You Need: Teaching VLA Contact-rich Manipulation without Force Sensors"（ExTra）**——标题即「纯视觉教会 VLA 接触丰富操作、无需力传感器」，与 C66/C70 的「无力觉下用视觉闭环补接触」路线直接互证。

### 1.5 参赛流程与联系方式再确认

来源 [S2]：邮件注册（**challenge_support@unitree.com**）→ 平台登记模型 → 「提交测试」预约评测时段 → 本地部署 observation→action API → 平台在预约时段连真机测试 → 成功率/步骤分自动计算并**实时**上排行榜。两点含义：①评测时段是显式稀缺资源（预约制）；②提交结果公开可见。规则细节（每任务 10 次、5 泛化类型各 2 次、单模型红线、tie-break）仍以手册 [S1] 为准（后文章节仍懒加载未完整读取；**数据来源限制、辅助 CV 模块是否算「同一模型」两处待邮件确认**）。

## 2. 为什么是这三个词：三条链的归因

**链 D · 基准测试：评测体制本身是最大约束（→C69）**
单次提交 = 每任务 10 次 × 32 任务 = 320 episodes，SR 总平均的采样 σ≈2.2–2.5pp（推导见 ARTIFACT §1.2）——**前三名 1.8pp 的差距小于一次提交的噪声**；而单任务 A/B（两臂各 n=10）可分辨差异高达 ≈56pp；评测时段需预约且有限。⇒ 没有一个大 n、配对、协议忠实的本地基准，任何 +2–3pp 级改进都无法被可信地证实或否证。测量先行。

**链 E · 视觉感知：一套回合级场景状态，三个消费方（→C70）**
接口只有 4 路 RGB、无力/触觉 [S6]；头部模型自述开环 chunk/单帧 [S8][S9]；human 备注是移动/撤销型动态干扰 [S20]。第 1 轮的 C66（伺服）、C67（终态复核/撤销）、C68（失败阶段台账）各自都需要「现在场景里有什么、目标状态是否成立」的估计。与其三处各写一套视觉逻辑，不如一个**回合级场景状态层**：实体（夹爪/目标/目标区/干扰物/人手）× 状态（2D/粗 3D/可见性/置信度）× 事件（LOST/MOVED/HUMAN_NEAR/UNDO/STALL），经典 CV 优先、合规风险最低。

**链 F · 数据集构建：评测 10/10 全是泛化运行，演示大概率全是标称（→C71）**
手册 [S1]：每任务 10 次运行 = 5 类泛化各 2 次 ⇒ **官方评测分布 100% 是扰动分布**；而 32000 条演示（1000/任务、≈19 s/条）按采集性质应为标称场景（抽验待做）。训练分布与评测分布结构性错位；且 info.json 备注已给出其中两轴的可合成描述（unseen=物体集合增删、human=移动/撤销事件）。⇒ 数据工作不是「更多数据」，是**按评测协议定向补分布**，外加把自家失败回合变成修正数据（免费的高价值资源，DAgger 思想 [S21]）。

## 3. 新增创新点 C69–C71

### C69 · OBT：官方基准孪生（Official-Benchmark Twin）

- **动机**：链 D。评测时段稀缺 + 单快照 σ≈2.5pp + 单任务 n=10 无法分辨 <50pp 差异 ⇒ 本地大 n 配对测量是唯一能分辨 +2–3pp 的途径；榜单快照口径矛盾，只能做方向性参照。
- **与现有方案的差异**：C68 是策略层（优先级/台账/提交策略），C69 是它的**测量仪器**：把官方协议（32 任务 × 10 运行 × 5 泛化轴 × 2、score_steps rubric、reset/端口隔离 API、延迟/动作规律记录）在本地复刻。不是刷榜脚本，不预测绝对成功率，只做**配对相对比较**与 kill 决策。
- **技术可行性**：高。组件：①场景库——HF episodes 首帧+表格初始状态、info.json `episodes[]` 示例视频；②扰动注入器——5 轴：位置抖动/干扰物/背景（协议级参数，演示间方差+任务视频对比估计）/未见物品（按备注做物体增删替换）/人为干扰（按 human 备注脚本化：移动目标、中途拿走、完成后撤销）；③rubric 计分器——score_steps 文本→视觉谓词（C70 供数），输出每步得分与失败步骤；④runner——复用 unibot_submission 的 PolicyService/run_client 接口形状，通过孪生即通过官方 harness 的机械部分；⑤台账——C68 schema。
- **所需资源**：CPU+已有 GPU 推理；HF 数据；**零官方资源消耗**。6 开发任务 × 100 episodes × 2 臂 ≈ 1200 回合，纯计算 2–4 h（可并行）。
- **落地步骤**：E7（twin MVP + 校准）→ 为 E2/E3/E9 提供统一测量 → 官方单任务时段校准 twin→real 偏移（门 G11）。
- **风险/Kill**：twin-real 失相关（中/高）→ 只用于方向性/kill 决策，关键版本官方时段确认；rubric 计分器误判（中/中）→ 人工抽检 60 episodes 一致率 ≥90%；**Kill**：G11 两轮校准失败 → twin 降级为回归测试（只挡明显变差），决策回退官方小样本，C68 保留。

### C70 · VSS：统一视觉场景状态层（Visual Scene-State substrate）

- **动机**：链 E。无力觉 + 开环基座 + 撤销型干扰；C66（误差与门控）、C67（UNDO/终态）、C69（rubric 计分）三处共用一套估计。
- **与现有方案的差异**：C66 是控制（误差→残差动作），C70 是估计（图像→场景状态）；一次建好、三个消费方。默认**仅经典 CV**（颜色/轮廓矩、边缘/直线、圆/椭圆孔位、模板跟踪 CSRT/KCF、帧差运动能量），合规风险低；学习型检测器（开放词汇分割等）仅在官方澄清「单模型」边界后作为可选开关。
- **技术可行性**：中高。每端口一个 SceneState 对象，<10 ms/帧 CPU 预算；透明/反光/形变任务（T32 注水、T16 叠毛巾、T13 试管）有已知失效模式 → 任务族分级 + 置信门控 + 低置信回退基座。
- **所需资源**：CPU；无新增硬件、无模型训练。
- **落地步骤**：E8（跟踪稳定性 + 事件 AUC，与旧 E0b 合并执行）→ 接入 C66 门控与 C67 终态 → 为 C69 计分器供谓词。
- **风险/Kill**：透明/形变失效（高/中）→ 任务族白名单、不硬做；误报 UNDO（中/中）→ 双帧确认+置信阈值；**Kill**：跟踪 <60% 帧 → 关闭目标跟踪消费方，仅保留 HUMAN_NEAR/UNDO 事件与 rubric 计分，伺服门控退回 C65 事件。

### C71 · GDT：泛化定向数据构建（Generalization-targeted Dataset Construction）

- **动机**：链 F。评测 10/10 全是扰动运行 vs 32000 标称演示；unseen 轴=物体集合增删（极易合成）；human 轴=移动/撤销事件（可脚本化）；失败回合是免费的高价值修正数据。
- **与现有方案的差异**：不是「再找更多数据」，是按评测协议**定向补分布**的三档：T1 全任务便宜增强（光度/光照/相机抖动等**动作一致**增强；禁用破坏动作对应性的纯像素粘贴）；T2 失败挖掘+演示拼接（DAgger 式 [S21]：自家 rollout 失败态前缀 + C70 谓词匹配的最近演示后缀 → 修正 episodes，免费、定向、随迭代累积）；T3 仿真重生成（贵，先 3 个简单场景试点：T25 stack_cups / T07 place_photo_frames / T06 color_arrangement，域随机化 [S21] 覆盖 5 轴，物体集增删按备注合成）。
- **技术可行性**：中高。微调=在选定基座上继续训练（LoRA 优先），仍是单模型；混合原始数据防灾难性遗忘；**数据来源合规性（外部/合成数据是否受限）待手册后文与邮件确认，默认假设允许（「模型架构不限」），提交前审计**。
- **所需资源**：1×A100 级 GPU 12–48 GPU·h/轮微调；Isaac Lab 场景建模 3 任务约 4–6 人日；存储流式抽帧可控制在 ~100 GB 级。
- **落地步骤**：E9（T1+T2 在 2–3 任务试点，twin 配对 A/B）→ 通过后扩 T3 与任务面 → 与 C68 台账联动（按「失败步骤 × 泛化轴」缺口排产）。
- **风险/Kill**：增强/拼接导致学坏或遗忘（中/高）→ 混合回放 + 标称留出回归门；sim2real 视觉差（中/中）→ 域随机化+真图混合、只作辅助；**Kill**：E9 配对无 +≥3pp 或标称退化 >2pp → 冻结 T2/T3，仅保留 T1 与失败台账。

## 4. 与上一轮的关系：深化与修剪

| 旧点 | 处置 | 理由 |
|---|---|---|
| C66 OSV | **保留主线**；误差目标与门控改由 C70 供数 | 本轮感知词直接强化其前置条件 |
| C67 OLA | 不变；终态复核谓词由 C70 提供 | 回合内边界与实现不变 |
| C68 CEL | 升格为纯策略层；「测量」职能拆给 C69 | 策略与仪器分离，避免自测自判 |
| C63 DGR | **并入 C71/C66**：仅按需为 4–6 开发任务生成先验/目标锚点 | 全量重建无优先级；资产生成被 T3 试点覆盖 |
| C64 PGR | 不变（仅粗初始化） | 上轮已修复过度依赖 |
| C65 UCD | 不变；事件流并入 C70 | 收窄正确 |
| AHOC | 不变；C70 与 OSV 挂在其骨架上 | 结构正确 |
| FRC | **裁撤** | 两轮延后、无主线价值；机队差异问题由 C67 回合内自适应与 C71 数据侧吸收 |
| E0 门 | 不变，仍 P0 | 接口频率决定 C66 形态 |

## 5. 来源（检索日期均为 2027-01-01）

- [S1] 官方参赛手册（中/英，Feishu；经 r.jina.ai 读取；1–2.1 章核对，后文懒加载未完整读取）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh ；https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh
- [S2] 官方挑战赛任务页（32 任务全 slug 表、数据口径 32/32000/169h、参赛流程、注册邮箱 challenge_support@unitree.com；本轮经 r.jina.ai 全文读取）：https://unibot.unitree.com/challenges.html
- [S20] 任务 info.json（本轮实抓 9 个：plug_in_ethernet / pencil_case / syring_water / unlock / fold_towel / sort_food_conveyor / stack_cups / place_photo_frames / color_arrangement；示例：https://unibot.unitree.com/tasks_v2/plug_in_ethernet/info.json?v=2026-07 ；T31/T32 修正 slug 后 generalization=null 属实）
- [S4] 排行榜与底层数据（复测与上轮一致；`generalist` 8 条 / `specialist` 空）：https://unibot.unitree.com/leaderboard.html ；https://unibot.unitree.com/leaderboard_data.json （经 r.jina.ai）
- [S5] 运行记录页（256/256）：https://unibot.unitree.com/runs.html
- [S6] 提交模板 README（接口 metadata/reset/端口隔离/可信度条款；本轮经 raw.githubusercontent 复读）：https://github.com/unitreerobotics/unibot_submission
- [S7] HF Collection（32 个 LeRobot 格式数据集，G1_Dex1_* 命名；collection API 本轮核验）：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
- [S8] MolmoAct2: Action Reasoning Models for Real-world Deployment（标题本轮复核）：https://arxiv.org/abs/2605.02881 ；博客 https://allenai.org/blog/molmoact2
- [S9] Wall-OSS-0.5 Technical Report（标题本轮复核）：https://arxiv.org/abs/2605.30877v2
- [S10] World Action Models are Zero-shot Policies / DreamZero（标题本轮复核）：https://arxiv.org/abs/2602.15922 ；https://dreamzero0.github.io/
- [S11]–[S17] 沿用上轮（本轮未再展开）：混合视觉伺服 https://arxiv.org/abs/2612.15817 ；Chaumette & Hutchinson 综述 https://faculty.cc.gatech.edu/~seth/ResPages/pdfs/ChaHut06.pdf ；无标定雅可比 ICRA 2010 https://doi.org/10.1109/robot.2010.5509911 ；PhaForce https://arxiv.org/abs/2603.08342 ；ExTra（标题本轮复核：Camera is All You Need…without Force Sensors）https://arxiv.org/abs/2612.24864 ；ViTaR https://arxiv.org/abs/2608.15816 ；Retrieve-then-Steer https://arxiv.org/abs/2605.10094v3
- [S18] G1-D 标定文件：https://github.com/unitreerobotics/unitree_sim_isaaclab/blob/main/calib/uniclib_calibration_g1_d.json
- [S21] 本轮新增·方法学经典：DAgger（Ross et al., 2011）https://arxiv.org/abs/1011.0686 ；域随机化（Tobin et al., 2017）https://arxiv.org/abs/1710.06437 ；OpenCV 目标跟踪（CSRT/KCF）https://docs.opencv.org/4.x/d2/d0a/tutorial_introduction_to_tracking.html

## 6. 本轮最值得押注的创新点

**C69 OBT × C70 VSS 组合**：C69 把「评测时段稀缺 + 单快照 σ≈2.5pp + 前三差 1.8pp 在噪声内」的评测体制，转换成可配对、大 n、协议忠实的本地迭代回路——没有它，C66/C71 的任何 +2–3pp 级改进都无法被可信证实；C70 用一套经典视觉状态同时喂饱 C66 的伺服门控、C67 的撤销/终态检测与 C69 的 rubric 自动计分，且合规风险最低。两者都模型无关、不依赖官方资源，是本轮之后所有创新点「可被验证」的共同前提；C71 的数据靶向性也由它们的测量与状态输出驱动。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · UniBot 第 2 轮（OBT / VSS / GDT）· 方案、推导与实验

> 配套想法见 IDEA 区（第 2 轮）。来源 S1–S21 与检索日期 2027-01-01 见 IDEA 区末尾。上轮（第 1 轮）C66 OSV / C67 OLA / C68 CEL / C63–C65 / AHOC 继续有效并按 IDEA §4 处置；本轮只写**增量与修订**。榜单/任务数据为 2027-01-01 复测快照（与上轮一致），口径矛盾（两位小数 vs 10 次）未消除，数字只作方向性依据。

## 0. 执行顺序与门控（修订）

- **P0 不变**：E0（接口/频率/归因）+ E0b（特征可跟踪性，并入 E8 执行）。
- **P1 新**：**E7 OBT twin MVP + 校准**（3–5 天），与 E0 并行启动、共用 harness。
- **P2 新**：**E8 VSS 验证**（2–3 天）。
- **P3**：E2/E3（OSV 离线/单任务 A/B）——**改在 twin 上先行**，官方单任务通道只做方向确认。
- **P4 新**：**E9 GDT 试点**（3–5 天 + T3 场景建模）。
- **P5**：E4（OLA）/E5（全量提交）不变；E10（基座选择，可选）。
- **裁剪规则**：G0 不过 → C66 降 chunk 级；G11 不过 → twin 降级为回归测试；G12 不过 → C70 只留事件与计分；G13 不过 → C71 冻结 T2/T3。

## 1. 数字算账（本轮新增推导）

### 1.1 榜单快照（复测一致，速览）

8 模型、256 条 task_metrics；均值 29.7/28.5/27.9/25.9/23.5/22.8/22.6/20.5；任务均值 17.7–30.3；无任何模型-任务组合 >42%；`specialist=[]`。上轮 ARTIFACT §1.1/§1.5 的全部结论沿用。

### 1.2 新推导 A：单次提交的采样噪声与可分辨度

设每任务 n=10 次独立伯努利（手册 [S1] 口径）：

- 单任务 sd(SR_t) = √(p(1−p)/10)：p=0.28 → **14.2pp**；p=0.20 → 12.7pp。
- 32 任务平均（任务间独立）：sd ≈ 14.2/√32 ≈ **2.5pp**（p=0.28）/ 2.2pp（p=0.20）；95%CI ≈ ±4.4–4.9pp。
- **前三差 1.8pp < 1σ** ⇒ 单次提交快照下，头部内排名是噪声主导；这也与「SR 与步骤分 r≈0.991」共同说明：榜单快照只能定方向，不能定优劣。
- 单任务 A/B（两臂各 n=10，不配对）：sd_diff = √(2p(1−p)/10) ≈ 20.1pp ⇒ MDE(α=0.05, 1−β=0.8, z≈2.8) ≈ **56pp**——n=10 的单任务对比只能分辨「半数成败翻转」级差异。
- 本地 twin（配对场景，每任务 100 episodes/臂，32 任务全量）：非配对聚合 sd = 4.49/√32 ≈ 0.79pp → MDE ≈ 2.8×0.79×√2 ≈ **3.1pp**；配对相关 ρ≈0.5 时 sd_diff ≈ 0.79pp → MDE ≈ **2.2pp**。6 开发任务子集（100/臂）：聚合 sd ≈ 4.49/√6 ≈ 1.83pp → 配对 MDE ≈ **5.1pp**。
- **含义**：①一切 <1pp 的调优决策无意义，删除；②tie-break（更早提交）在头部成绩接近时几乎必然触发，早提交价值上调；③官方提交只用于「确认 + 锁 tie-break」，一切迭代决策在 twin 配对大 n 下做；④若官方实际 n>10（两位小数暗示），噪声按 1/√n 缩小，结论方向不变。

### 1.3 新推导 B：评测分布构成与覆盖缺口

- [S1]：每任务 10 次 = 5 泛化轴 × 各 2 次 ⇒ **评测分布 100% 是扰动分布，标称场景运行数 = 0**。
- 演示侧：1000 条/任务、≈19 s/条；采集性质判断为标称（抽验列入 E7 第一步）。
- 覆盖缺口初表（info.json 备注 [S20] + 协议轴 [S1]）：

| 泛化轴 | 官方信息来源 | 数据侧合成难度 | 优先级 |
|---|---|---|---|
| 位置变化 | 协议级（备注未见；幅度从演示间方差与任务视频对比估计） | 低（初始状态重采样） | 高（每任务都有） |
| 干扰物 | 协议级 | 中（场景组合） | 高 |
| 背景变化 | 协议级 | 中（纹理/光照） | 中 |
| 未见物品（=物体集合增删/替换） | `unseen_object_3` 备注（≥23/32 任务） | **低**（资产增删即可，语义已核实 [S20]） | 高 |
| 人为干扰（移动/拿走/撤销） | `human_1/4_note`（30/32 任务） | 中（脚本化事件） | **最高**（撤销使「单次完成≠得分」，失败代价最大 [S20]） |

- T31/T32 `generalization=null`：不假设无扰动，E7 场景生成器对 null 任务用协议级通用参数默认覆盖。

### 1.4 新推导 C：数据与算力算账

- 原始：32×1000=32000 eps，169 h，≈19 s/条 [S2]。
- T2 拼接：twin 一轮 6 任务×100 eps×1 臂 ≈ 600 回合，失败 ≈75% ≈ 450 条；可拼接（首个计分点后有失败态 + C70 谓词可配演示后缀）估 30–50% ⇒ **每轮 150–220 条修正数据**，随迭代累积。
- T3 仿真：脚本策略 2–5 min/回合（含复位）→ 100 回合 ≈ 3.3–8.3 h/任务；3 试点任务 ≈ 1–1.5 天机时（可并行）。
- 微调：LoRA（4–7B VLA）+ 5k–20k 混合数据 ≈ 12–48 GPU·h（单 A100-80G 量级；基座选定后锁定）。
- 对比：一次官方全量提交 = 320 真机 episodes，预约制 ⇒ **twin 边际成本比官方低约两个数量级，且可配对**。

### 1.5 失败归因 F（沿用上轮）

F = (step−SR)/(100−SR)×100；32 任务均值 ≈11.5/100；首步权重 50/30 分占 25/32 ⇒ 失败集中在首步/早段。C70 谓词链与 C71 拼接都优先覆盖「首步前」的失败态——这些状态在演示里没有对应物，是拼接数据的主要价值区。

## 2. C69 OBT：官方基准孪生

### 2.1 组件与数据流

```
场景库 S(task, axis):
  S0       ← HF episode 首帧 + 表格初始状态（LeRobot；拿不到显式位姿则首帧+检测框近似）
  S_pos    ← S0 + 物体位置重采样（幅度取演示间方差与官方任务视频对比）
  S_dis    ← S0 + 干扰物注入（桌面物体池）
  S_bg     ← S0 + 背景纹理/光照变化
  S_unseen ← S0 + 物体集合增删/替换（按 info.json unseen_object_3 备注）
  S_human  ← S0 + 脚本化人手事件（按 human_1/4 备注：移动目标/中途拿走/完成后撤销；时点均匀采样）
rubric_checker(traj, task):
  对每个 score_step 维护视觉谓词 P_k（C70 SceneState 供数）→ 每步得分 + 失败步骤
runner:
  复用 unibot_submission 的 PolicyService/run_client 接口形状；N 端口；
  reset 隔离；延迟/动作规律记录字段与官方一致 [S6]
```

- **孪生不能复刻**（诚实清单）：真机标定/摩擦差异、真实光照背景的物理真实性、真人行为分布、官方评分器内部实现。因此 twin 只输出**配对相对比较**（同场景集两臂），不输出绝对 SR 预测。
- **校准协议（G11）**：同一变体在 twin 与官方单任务通道各测 6 任务（官方各 10 次）；记录方向一致性（≥5/6）与偏移；每轮官方时段后更新偏移表。twin 场景集版本化（seed 固定），保证跨周可比。
- **用例**：U1 E2/E3/E9 统一测量；U2 C68 优先级函数数据源（失败步骤×泛化轴计数）；U3 基座选择（候选基座 × 执行层，960 eps/臂 → MDE≈4pp，足以在候选间分辨 >4pp 差异）。

### 2.2 伪代码 A69

```
function TWIN_COMPARE(variantA, variantB, tasks, axes, n_per_cell=100):
  scenarios = {(t, a, seed): build_scenario(t, a, seed)
               for t in tasks for a in axes}          # 同 seed ⇒ 配对
  for arm in {A, B}:
    for (t, a, seed), s in scenarios:
      traj = run_policy(arm, s, runner_official_shape)
      score[t][a][seed] = rubric_checker(traj, t)
  for t in tasks:
    d[t] = paired_delta(score[t][A], score[t][B])     # McNemar / 分层 bootstrap
  return aggregate(d)   # 总平均差 + 按轴分层 + 失败步骤直方图 → C68 台账
```

### 2.3 假设与判据

- **H69-1（判别力）**：6 任务 × 2 变体 × 100 eps 配对实测 MDE ≤3.5pp（与 §1.2 预测一致）；同变体重测 SR 漂移 <2pp。
- **H69-2（外部效度）**：twin 排名/方向与官方单任务通道一致 ≥5/6 任务，或 Spearman ρ≥0.6（n≥3 变体）。
- **H69-3（计分器）**：rubric 自动分与人工标注一致率 ≥90%（抽检 60 eps）。
- **Kill**：H69-1/H69-2 两轮修复后仍不过 → twin 降级为回归测试（只挡明显变差），决策依赖官方小样本；C68 保留。

## 3. C70 VSS：统一视觉场景状态层

### 3.1 schema 与三消费方

```
SceneState(port):                          # 每回合 reset() 清空 [S6]
  entities:
    gripperL/R    : bbox2d, conf
    target(s)     : centroid2d, coarse_z, conf, vel2d     # 供 C66 误差 e = s − s*
    goal_region   : mask/anchor, conf                      # 供放置/插入对齐
    distractors[] : centroid2d, conf                        # 与人手区分
    human_hand    : ROI 运动能量 + 肤色/边缘启发式
  events: LOST(target) | MOVED(target,>τ) | HUMAN_NEAR | UNDO(完成谓词失配) | STALL(C65)
  progress: P_1..P_k（score_steps 谓词命中情况）
消费方：
  C66: e = s_target − s*；门控 conf≥τ_s 且 phase∈{approach,align,grasp,insert,place}
  C67: UNDO = 完成谓词从真→假持续 m 帧；HUMAN_NEAR → 提高终态复核频率、降低增益
  C69: rubric 谓词 = P_k 链（与 C67 共用）
```

实现（经典 CV 优先 [S21]）：颜色/轮廓矩、边缘/直线（网线/拉链）、圆/椭圆（孔位/杯口）、模板跟踪（CSRT/KCF）、帧差运动能量（人手）；学习型模块默认关闭，待官方澄清单模型边界（邮件 challenge_support@unitree.com [S2]）后作可选开关；谓词/跟踪置信不足即回退基座。

### 3.2 伪代码 A70

```
function UPDATE_SCENESTATE(obs_t, prev):
  feats  = classical_extract(obs_t)                    # <10ms CPU 预算
  for ent in entities:
      ent ← track_or_redetect(feats, prev[ent])        # CSRT/KCF + 重检
  events = []
  if target.conf < τ_s 持续 >5 帧:            events += LOST
  if conf 足够 且 ||target.pos − prev.pos|| > τ_m: events += MOVED
  if hand_motion_energy(ROI) > τ_h:           events += HUMAN_NEAR
  if done_predicate 由真→假 持续 m 帧:         events += UNDO
  progress = evaluate_score_predicates(feats)
  return state, events
```

### 3.3 假设与判据

- **H70-1**：4–6 个开发任务上目标实体跟踪 ≥80% 帧稳定、LOST 连续 <5 帧（扩展旧 E0b）。
- **H70-2**：UNDO/HUMAN_NEAR 事件在回放注入集上 AUC ≥0.8、FPR <5%。
- **H70-3**：接入 C66 门控后，E3 中「残差打架/抖动」频次不高于上轮 E2 记录基线。
- **Kill**：H70-1 <60% → 关闭目标跟踪消费方，仅保留 HUMAN_NEAR/UNDO 与 rubric 计分；伺服门控退回 C65 事件。

## 4. C71 GDT：泛化定向数据构建

### 4.1 三档方案与训练配方

| 档 | 内容 | 覆盖任务 | 成本 | 风险控制 |
|---|---|---|---|---|
| T1 增强 | 动作一致增强：光度/光照/色移、相机小抖动、（可选）3D 一致背景替换；**禁用**破坏动作对应的纯像素粘贴 | 全 32 | 低（离线一遍） | 增强后动作通道逐位不变校验 |
| T2 拼接 | 失败态前缀（自家 twin/回放 rollout）+ C70 谓词匹配的最近演示后缀 → 修正 episodes [S21]；按 C68 权重优先首步 30/50 分任务 | 6 开发任务起步 | 低（免费再利用失败） | 拼接处状态差 >阈值即弃；配对验证 |
| T3 仿真重生成 | Isaac Lab 3 试点任务（T25/T07/T06）；域随机化 [S21] 覆盖 5 轴；unseen=资产增删（按备注 [S20]）；human=脚本撤销事件 | 3 | 4–6 人日 + 1–1.5 天机时 | 域随机化 + 真图混合；只作辅助数据 |

- 训练配方：选定基座 + LoRA；数据配比 原始:增强:拼接 ≈ 1:1:0.5（T3 通过后加入 ≤0.5）；**混入原始数据防遗忘**；留出 2 任务 × 标称 50 eps 作回归门。
- 合规：单模型规则约束的是推理期模型数；训练数据来源限制**待确认**（手册后文/邮件 [S2]）；微调后仍是单模型、所有任务共享同一权重。

### 4.2 伪代码 A71

```
function BUILD_CORRECTION_EPISODES(rollouts, demos):
  for r in rollouts where rubric(r).first_fail == k:
    anchor      = SceneState(r, t_fail)                # C70 状态
    demo_suffix = nearest_demo_suffix(demos, anchor, matcher=state_predicate)
    if align_cost(demo_suffix.start, anchor) < τ:
        yield concat(r[:t_fail], demo_suffix)          # 修正数据
function FINETUNE(base, D_orig, D_aug, D_splice):
  θ ← LoRA(base)
  train on shuffle(D_orig×1 + D_aug×1 + D_splice×0.5)
  if twin_paired(θ, base) 与 nominal_holdout 相比退化 >2pp: rollback
```

### 4.3 假设与判据

- **H71-1**：T1+T2 在 2–3 任务上 twin 配对 +≥3pp，标称留出退化 <2pp。
- **H71-2**：T3 试点任务 +≥5pp（配对），且增益在官方单任务通道方向一致。
- **Kill**：E9 无增益或退化 → 冻结 T2/T3，仅保留 T1 与失败台账（沉没成本很小）。

## 5. 实验设计（新增 E7–E10；E0–E5 衔接）

| 实验 | 目的 | 数据/环境 | 主指标与通过条件 | 失败动作 |
|---|---|---|---|---|
| **E7**（P1 新） | twin MVP + 校准 | unibot_submission harness [S6] + HF 抽帧 [S7] + 6 开发任务场景；官方单任务时段（如可得） | H69-1/2/3 全过 → G11 | 降级为回归测试 |
| **E8**（P2 新） | VSS 验证（并入旧 E0b） | twin 回放 + 注入事件集 | H70-1/2/3 → G12 | 关目标跟踪消费方 |
| E0（P0 不变） | 接口频率/延迟/隔离 | 官方 run_server/run_client + 预约时段 | G0 | C66 降 chunk 级 |
| E2/E3（P3，改道） | OSV 离线/单任务 A/B | **先 twin 后官方确认** | G2/G3 | 停 OSV，保 C65/C68 |
| **E9**（P4 新） | GDT 试点 | T1+T2 → 2–3 任务；通过后 T3 | H71-1/2 → G13 | 冻结 T2/T3 |
| E4/E5（不变） | OLA / 全量提交 | 同上轮 | G4/G5 | 同上轮 |
| **E10**（P5 可选） | 基座选择 | twin U3：候选基座 × 执行层，960 eps/臂 | 分辨 >4pp 即决策留档 → G14 | 沿用上轮选型 |

## 6. 风险总表（新增 R34–R40；R21–R33 沿用上轮）

| 编号 | 风险 | 概率 | 影响 | 缓解/触发 |
|---|---|---|---|---|
| R34 | twin-real 失相关，误导决策 | 中 | 高 | G11 校准协议；twin 只做方向/kill 决策；关键版本官方确认 |
| R35 | rubric 计分器误判（视觉谓词错） | 中 | 中 | 人工抽检 60 eps ≥90%；谓词置信门控 |
| R36 | 增强/拼接破坏动作对应或学坏 | 中 | 高 | 动作通道逐位校验；拼接状态差阈值；配对 A/B + 标称留出回归门 |
| R37 | 微调灾难性遗忘/权重许可限制 | 中 | 中 | 混合原始回放；LoRA 可卸载；许可与版本锁定审计 |
| R38 | VSS 在透明/形变/反光任务失效 | 高 | 中 | 任务族白名单；置信回退；不硬做 T32/T16 类 |
| R39 | 仿真场景建模超时（T3） | 中 | 中 | 3 任务试点先行；超期则 T3 顺延，不阻塞 T1/T2 |
| R40 | 数据来源/辅助 CV 模块的合规争议 | 低中 | 高 | 手册后文与邮件确认（challenge_support@unitree.com [S2]）；默认保守（经典 CV、官方数据为主） |

## 7. go/no-go 汇总（新增 G11–G14；G0–G10 沿用）

- **G11**：E7 twin 判别力（MDE ≤3.5pp、重测漂移 <2pp）+ 官方方向一致 ≥5/6 + 计分一致率 ≥90%；两轮不过 → twin 降级回归测试。
- **G12**：E8 跟踪 ≥80% 帧、事件 AUC ≥0.8、FPR <5%；<60% → 关目标跟踪消费方。
- **G13**：E9 配对 +≥3pp 且标称留出退化 <2pp；不过 → 冻结 T2/T3。
- **G14**：E10 决策留档（数据、判据、结论）；G11 未过则 E10 不启动。
- 旧门不变：G0（接口频率）仍是一切高频闭环的先决条件。

## 8. 资源与时间（增量）

- **人日**：E7 3–5 天；E8 2–3 天（与 E0b 合并省 1 天）；E9 3–5 天 + T3 4–6 人日；E10 2–3 天。E0/E2/E3/E4/E5 沿用上轮估算。
- **算力**：twin 推理复用基座 GPU；微调 12–48 GPU·h/轮；twin 1200 回合 ≈ 2–4 h（并行）。
- **存储**：HF 32 数据集流式抽帧（不全量下载）；场景集与台账 ~100 GB 级。
- **官方资源**：评测时段预约（稀缺）；challenge_support@unitree.com（规则澄清 + 时段申请）[S2]。

## 9. 最后一句

**本轮在「执行层」（C66/C67）之外补齐了它的两个前提和一个放大器：C69 让 +2–3pp 级改进变得可验证（否则在 σ≈2.5pp 的官方噪声下一切迭代都是盲射），C70 用一套合规安全的经典视觉状态同时驱动伺服、撤销检测与自动计分，C71 把 32000 条标称演示改造成对准「10/10 全扰动」评测分布的定向数据——三者的第一个集成检查点是 G11+G12：如果孪生测不准、状态看不见，就退回上轮的保守主线（早提交干净基线 + C68 台账），这本身也是一个可接受的竞赛结果。**
<!-- ARTIFACT:END -->
