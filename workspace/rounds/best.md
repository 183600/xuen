# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 第 3 轮（灵感词：协同控制 / 世界模型 / 目标检测）

> 检索日期：2027-01-01（本轮关键来源（榜单/接口/任务 info/HF API/新论文）当日复检，旧方法学来源沿用；来源编号 S1–S28，其中 S21–S28 为本轮新增论文）。范围核实不变：UniBot 指宇树「UniBot 世界挑战赛」（unibot.unitree.com）。
> 轮次编号说明：工作区已保存新循环第 1 轮（C66–C68）与第 2 轮（C69–C71）；为遵守「深化与修剪、不推倒重来」，本轮按**新循环第 3 轮**推进，创新点编号自 **C72** 续起。
> 联网说明：unibot.unitree.com 本轮直连偶发 EdgeOne HTTP 567；`r.jina.ai` 返回 403；榜单/任务数据改用带 cache-busting 查询参数直连取得 2027-01-01 快照，HF 用 collection API 复测；Feishu 手册后文仍懒加载未完整读取。规则未明处（单模型是否允许辅助 CV/VLM、数据来源限制、10 次/任务与两位小数的矛盾）继续作为设计约束。

## 0. 一句话判断

第 2 轮补齐了「测得准、看得住、练得对」的测量与数据前提（C69 OBT / C70 VSS / C71 GDT）；本轮三个词把问题拉回策略能力本身，但结论仍不是「再换一个更大的模型」，而是**给冻结基座补上三处缺失的接口：世界模型的短程完成引导（C72 WCG）、双臂角色—相位协调层（C73 BCC）、物体集合对账与缺失验证（C74 OSR）**。榜单给出三条硬证据：DreamZero（WAM）相对 MolmoAct2 在 2/3/4/5 步任务上分别为 −0.8/−0.8/−4.8/−6.7pp；我们按任务结构划分的 10 个双手任务均值 23.5，低于全体 25.2，且总榜第一 MolmoAct2 在双手任务上反降 3.31pp，而 WALL-OSS-0.5 是前三中唯一在双手任务上正增益（+0.95pp）的模型；32 个任务中 23 个有 `unseen_object_3` 备注且语义是物体集合删改，而开放词汇检测器在遮挡/缺失场景会以高置信把同类干扰物报成目标。**本轮主线押注 C73 BCC（双臂角色—相位协调控制器）；C74 OSR 作为 C73/C66/C67 的共享物体集合输入；C72 WCG 只在选定白盒 WAM 基座时启用推理期完成引导。** 修剪：不把世界模型升格为独立运行时策略，不另起检测大模型堆栈，不训练新的双臂大模型；所有新增模块必须按端口隔离、fail-open、可一键关闭。

## 1. 本轮检索核实：新事实与修正

### 1.1 榜单结构复测：双手、步数、任务分散三条新证据

来源 [S3]（全量 `leaderboard_data.json` 2027-01-01 快照；8 模型 / 32 任务 / 256 条 task_metrics）。总榜数值与上轮一致：MolmoAct2 29.7、WALL-OSS-0.5 28.5、DreamZero 27.9、Spirit-v1.5 25.9、DM0 23.5、PI-0.5 22.8、GigaBrain-0 22.6、GR00T N1.5 20.5；任务均值 17.73–30.32；全局最大值 42.00（DreamZero Place Photo Frames）；SR–step_score 相关系数 0.9977；SR–时长相关系数 0.003（几乎无关）。榜单两位小数与「每任务 10 次」的口径矛盾仍在，以下只作方向性证据。

- **双手任务缺口**：按 info.json 任务描述/评分点划分的 10 个双手任务子集（**非官方分组**）：Disconnect Ethernet、Plug Charger、Unlock、Plug In Ethernet、Fold Towel、Pack Bag、Zip Up、Store Racket、Organize Pencil Case、Open Pill Bottle（对应 T05/T10/T12/T26/T16/T18/T19/T23/T31/T14）。该子集 80 个模型×任务单元格均值 **23.54**，全体 256 格均值 **25.18**，低 **1.64pp**。分模型：MolmoAct2 双手 27.43 vs 非双手 30.73（**−3.31pp**）；DreamZero 26.04 vs 28.74（−2.70pp）；Spirit-v1.5 22.64 vs 27.38（−4.74pp）；**WALL-OSS-0.5 29.16 vs 28.20（+0.95pp）**；DM0 +0.49pp；其余为负。双手任务的最佳模型也高度分散：Unlock 是 PI-0.5（28.17）、Organize Pencil Case 是 DreamZero（30.30）、Disconnect Ethernet 是 Spirit-v1.5（33.44）、Open Pill Bottle/Fold Towel 是 WALL-OSS-0.5（30.09/32.15）、Zip Up 是 MolmoAct2（33.42）——说明双手不是某个模型「已经学会」的属性，而是共享的执行协调缺口。
- **步数分层**：任务按 score_steps 数量分为 2 步 11 个、3 步 14 个、4 步 5 个、5 步 2 个。DreamZero − MolmoAct2 的均值差为：2 步 −0.81pp、3 步 −0.80pp、4 步 −4.82pp、5 步 −6.67pp；WALL-OSS-0.5 在 5 步任务上 32.61 为全模型最高。长程退化与 WAM 的「短 chunk 完成遗漏」文献证据方向一致（§1.4）。
- **难度分层**：容易 12 / 中等 12 / 困难 8。困难任务上 WALL-OSS-0.5 28.43 > MolmoAct2 27.11 > DreamZero 26.89；WALL 是前三中唯一在困难组最强的模型（容易组 Molmo 31.90、中等组 Molmo 29.22）。
- **任务分散性**：按任务取最佳模型的计数为 MolmoAct2 8、WALL-OSS-0.5 7、DreamZero 6、Spirit-v1.5 5、DM0 2、PI-0.5 2、GR00T N1.5 1、GigaBrain-0 1。前二差距最小的任务包括 Stack Cups 0.89、Paper Cup Stacking 1.25、Syringe Water Transfer 1.46、Fruit Basket Collection 1.47、Open Pill Bottle 1.52、Organize Pencil Case 1.60、Fold Towel 1.61、Disconnect Ethernet 1.71pp；差距最大的包括 Organize Tools 7.91、Place Photo Frames 7.78、Stack Bowls 6.62、Remove Pinned Note 6.53、Store Racket 5.74pp。单任务排名高度依赖分布，进一步支持「在孪生上做配对比较」而非追单任务峰值。

### 1.2 数据集与全部 32 个 info.json：数量修正与泛化轴语义

来源 [S6][S8]：

- HF Collection 仍是 32 个 `G1_Dex1_*` LeRobot 数据集，但 collection API 的 `totalEpisodes` 合计为 **33,276**（官方挑战页口径 32,000 / 169h，差约 4%）；每任务 969–1,533 条（ColorArrangement 1,533 最多，PaperCupStacking 969 最少，HangCup 1,043）。32 个数据集 `lastModified` 均为 **2026-10-14**，30fps，4 路相机 `head_stereo_left/right` + `wrist_left/right`，AV1 640×480；collection API 均标 `hasState=false`，而提交接口明确提供 `observation.state.*` [S5]——训练数据字段需用 `meta/info.json`/parquet 抽验，不直接依赖 collection 元数据。
- 全量 32 份 info.json（T01–T32）已核对：`generalization=null` 仅 T31/T32；其余 30 个任务均有人为干扰备注；**23/32 个任务有 `unseen_object_3` 备注**。`unseen` 语义确认是物体集合的删除/替换而非新增：T01 缺红杯+塑料架、T02 缺不同果篮、T03 缺绿/紫娃娃、T05 缺其他颜色短网线、T06 只有塑料积木、T07 只有一种相框、T10 缺其他颜色插排、T11 缺黑电池、T12 缺一把绿锁、T26 换网线与端口、T31/T32 无备注。语言指令仍指向原任务目标，因此策略必须区分「目标缺失/被替换」与「被遮挡/未看见」。
- `human_1_note`/`human_4_note` 的撤销型内容比第 2 轮样本更明确：T14「拧开盖子之后拧动回来」、T16「将叠完的毛巾翻开」、T17「笔盒合上之后手动打开」、T19「拉上拉链之后拉开」、T24「快到了然后放回传送带起点」、T25「放第一个马上放第二个挪一下底座」、T27「叠了第二个之后拿下第二个」、T10「将插头拔起」。这说明干扰可发生在中后段/完成后，C67 的回合末终态复核和 C74 的终态物体集合对账必须持续整个回合，而不是只看首步。
- `score_steps` 权重以 50/50（2 步）、30/30/40（3 步）为主，另有 20×5（T16）、25×4（T09/T15/T18/T22/T28 等）；任务前两步权重高，与上轮 F 归因一致。

### 1.3 提交模板 v2：N 端口并发与状态隔离是新的硬约束

来源 [S5]（本轮复读当前 README，2027-01-01）：

- 接口仍是一个 policy class：`metadata` / `get_action(obs)` / `reset()`；`metadata` 字段为 `control_space`（`joint` 或 `ee`，互斥）、`obs_delta_indices`（**键决定发送哪些观测**；值是该 key 的帧偏移严格递增列表，语言为 `[0]`）、`image_resize`、`action_chunk_size`、`token`（握手校验，且每步返回 `meta.token`）。
- 观测目录：`observation.images.cam_left_high` / `cam_right_high` / `cam_left_wrist` / `cam_right_wrist`（480×640×3，HWC RGB），`observation.state.left_arm`/`right_arm`（7）、`left_ee_pose_gripper_base`/`right_ee_pose_gripper_base`（6，xyz+rpy）、`left_gripper`/`right_gripper`（1）、`lower_body`（15）、`observation.language`（str）。动作目录：`action.left_gripper`/`right_gripper`（1）、`action.pivot`（7）、`action.left_arm`/`right_arm`（7，joint）或 `action.left_ee_pose_gripper_base`/`right_ee_pose_gripper_base`（6，ee）。不声明就收不到对应观测；图像缩放由评测端执行。此接口本身**没有显式力/触觉通道**，也**没有请求额外视角的动作原语**，C74 的「换视角验证」只能利用腕部相机或自然运动过程。
- **评测并发**：评测在 N 台测试机器人上按随机顺序运行（N 另行公布），提交必须从 8765 起暴露**恰好 N 个连续端口**，每端口独立完整走完一个回合；可选 N 个独立进程，或共享模型后端但必须自行处理**并发请求**与**每端口 reset/历史状态隔离**。每步响应延迟、延迟波动与返回动作的统计规律会被记录，并可能随成绩展示。
- 直接含义：C70 SceneState、C67 OLA 参数、C73 BCC 角色/相位状态、C74 物体集合缓存都必须**每端口独立**；C69 孪生必须增加 N 端口并发回放；C73/C74 不能引入跨端口全局可变状态；共享模型后端时检测/世界模型不能阻塞其他端口推理。

### 1.4 文献核实：三条链各有直接支撑，也各有边界

- **世界模型（WAM）**：DreamZero [S11] 是 14B 自回归视频扩散 WAM，靠模型与系统优化做到 7Hz 实时闭环，并声称相对 VLA 在新任务/环境上 >2× 泛化，但榜单上它在 4/5 步任务明显落后于 MolmoAct2（§1.1）。CAG [S21] 指出 WAM 的 **task-incomplete imagination**（看似合理且动作一致的想象跳过完成所需状态转移）不是视频 backbone 固有缺陷，而是在 **short-chunk 控制**下出现，反复生成会推迟完成动作；CAG 是 **training-free 采样引导**，沿视频-动作 query 的 cross-attention 计算 instruction token 亲和度并对 K/V 做 token-wise 缩放（γ=1+αψ(r)），在 DreamZero/Fast-WAM 上把 RoboTwin 2.0 子集成功率 64.4→70.0%、零样本仿真 69→75%，把 task-incomplete 比例 79→40%；论文还显示 5s 长程生成能恢复完成转移。这给了 C72 一个直接可借的推理期机制，但也提示它只在白盒 WAM 上可用。
- **协同控制**：Auriga-Atom [S22] 用冻结 System-2 规划器 + 冻结 System-1 动作模型，在运行时监督接口中采用 **idle-arm clamping + calibrated confidence gating** 与无参数边界轨迹细化；Auriga-Atom 在 RoboAtomic 六维基准 12 个动作模型排第一（45.97 vs WALL-OSS 38.95），16 个 RoboDojo 任务完成率 52.3% vs 仅 System-2 的 49.5%，总 token 少 14.1%/15.5%。注意它引入第二个规划器模型，不符合我们保守的「单模型」默认假设，可借的是**动作层角色/空闲臂/置信门控机制**。BiRoAD [S23]（CoRL 2026）把双臂轨迹/动作 token 分解为 swap-symmetric（角色交换不变协调结构）与 swap-antisymmetric（角色特异差异）残差，无需手工角色标签，能改善欠采样的臂—角色配置；PA-BiCoop [S24]（ICRA 2026）用单模型主—辅臂动态分工 + 动态角色分配，RLBench2 平均超基线 48%、真机 >50%。两者证明角色分工有效，但都是训练新模型，不是本轮默认路线。
- **目标检测/接地**：A2-VLA [S25] 用冻结 VLA，以 VLM 场景理解 + 开放词汇检测（OWLv2，阈值 τ≈0.20）双重验证目标，先用局部背景修补竞争物体区域得到 target-conditioned 观察，再按子任务完成检测逐步重选目标，覆盖模糊指令与多物体，并在真机双臂环境验证；但需要额外 VLM/检测模型。Detector confidence 研究 [S26]（IEEE MSN 2026）显示：遮挡加重时 Grounding DINO 置信度几乎不变，约 9/10 场景把同类干扰物当成隐藏目标报存在；OWLv2/SAM3 与可见性有正相关但严重遮挡下仍丢失目标实例定位；DAVIS 遮挡帧 99% 仍产生检测、其中 94% 不落在被跟踪目标上；额外视角选择与融合把可定位率从 5% 提到 100%。Absence detection [S27] 显示基于文本/嵌入检索的系统对缺失目标几乎从不弃权（最高仅约 9% specificity），而「检索 + 视觉验证（如 SAM3）」可达 92.5% specificity，并能在单消费级 GPU 实时运行。In-Context VLA [S28] 也把开放词汇检测、单目深度、VLM fallback 作为 agentic 工具，但明确反对自由文本 CoT，主张以结构化感知证据注入、只监督动作；其「结构化 evidence tuple」思想可借鉴，但多模型工具链的合规性仍未澄清。
- **规则未明**：单模型红线是否允许外挂开放词汇检测器/VLM 工具、是否允许外部/合成训练数据、榜单两位小数与每任务 10 次的关系；本轮仍默认保守（经典 CV 为 Tier 0，检测/VLM 为可选 Tier 1/2，需邮件确认 challenge_support@unitree.com）。

## 2. 为什么是这三个词：三条链的归因

**链 G · 世界模型：WAM 的失败不是「不会想象」，而是「短程不敢完成」（→C72）**
DreamZero 证明 WAM 可 7Hz 闭环且泛化强，榜单却显示它与 MolmoAct2 的差距从 2/3 步的 −0.8pp 扩大到 4/5 步的 −4.8/−6.7pp；CAG 把这一现象定位为短 chunk 下的 task-incomplete imagination，并给出 training-free cross-attention 引导。⇒ 对 WAM 基座，缺失的是**推理期的完成触发/引导**，而不是换更大的视频模型；但 WAM 只在基线可白盒修改且权重可得时有用，所以 C72 是条件增强，不抢主线。

**链 H · 协同控制：双手任务有 1.6pp 系统性缺口且最佳模型分散（→C73）**
10 个双手任务均值 23.5 vs 全体 25.2；总榜第一 MolmoAct2 在双手上 −3.31pp，WALL-OSS-0.5 是前三唯一正增益（+0.95pp）且困难组最强；各双手任务的最佳模型分布在 5 个不同模型上。Auriga-Atom 的 idle-arm clamping/confidence gating 与 BiRoAD/PA-BiCoop 的角色分工都指向「两臂需要显式角色与相位」而不是让基座隐式学。⇒ 在冻结基座动作层加一个**训练-free、角色/相位门控、可 fail-open 的协调器**，比训练新双臂模型更便宜、更易在 N 端口提交中部署。

**链 I · 目标检测：指令指称与场景物体集合经常对不上（→C74）**
23/32 任务有 `unseen_object_3`（集合删改/替换）；30 个非空任务有人为移动/拿走/撤销；而开放词汇检测的原始置信度会把同类干扰物当成目标、在遮挡下丢失实例定位，缺失目标也几乎不弃权。⇒ 需要的不是「每帧跑一个检测器取最高分」，而是**物体集合对账**：把指令解析成期望槽位（目标/放置区/工具/属性），与多视角、多帧观测到的实际集合比较，显式区分 PRESENT / OCCLUDED-UNCERTAIN / ABSENT-REPLACED / AMBIGUOUS，并用多视角证据决定寻找、替换还是回退基座。它同时是 C66 的目标特征源、C67 的终态证据、C69 的 rubric 谓词、C71 的 unseen 数据编辑接口。

## 3. 新增创新点 C72–C74

### C72 · WCG：世界模型完成引导（World-model Completion Guidance）

- **动机**：链 G。DreamZero 的 4/5 步退化与 CAG 的 task-incomplete imagination 机制对应；WAM 基座若可用，推理期引导是低成本修补。
- **与现有方案的差异**：不是换基座、不是训练新 WAM、也不是完整复刻 CAG 对所有 token 盲加权重；而是**由 C70 相位/进度谓词触发的 WCG**：只在「接近完成/停滞/目标已在放置区但未释放」时，对当前相位相关的 instruction tokens 做 cross-attention K/V 缩放（γ_j=1+αψ(r_j)），正常阶段保持 γ=1；仅在选定基座为白盒 WAM（DreamZero 类）时启用，非 WAM 基座直接关闭，不把世界模型当作通用外挂规划器。
- **技术可行性**：中高（有白盒权重与 attention hook 时）。CAG 本身无训练、无额外模型；WCG 只加 C70 触发与稀疏 token 门控，推理成本主要是注意力缩放（可做到近零额外采样），避免 K 次 rollout 带来的延迟波动与可信度风险。需要 WAM 源码/权重、tokenizer 与 attention 层可访问；若只能黑盒调用则无法实现在线模式，转为离线分析。
- **所需资源**：1 个 WAM 基座推理 GPU；无新训练；E13 评估用 twin/回放，官方资源零。
- **落地步骤**：E0/E7 确认接口、延迟与 twin 可用 → E13：在 4/5 步任务上与无引导 WAM 配对 A/B，并保留 2/3 步任务作回归检查 → 通过 G17 后才纳入提交；否则关闭在线模式。
- **风险/Kill**：WAM 权重/白盒不可得（高/中）→ 顺延 E13，不因 C72 换基座；引导过度导致短任务退化或动作异常（中/高）→ 相位触发、α 上限、只对白盒、G17 双向门控；延迟 p95 增幅 >15% 或动作规律异常 → 关闭。**Kill**：在线 4/5 步任务配对增益 <3pp，或 2/3 步退化 >1pp，或延迟/动作异常超限 → 停用 C72，仅保留离线分析。

### C73 · BCC：双臂角色—相位协调控制器（Bimanual Coordination Controller）

- **动机**：链 H。10 个双手任务均值 23.5 vs 全体 25.2；MolmoAct2 −3.31pp、DreamZero −2.70pp，而 WALL-OSS-0.5 +0.95pp 且困难组最强；角色/相位是现成基座共同欠缺的显式结构。
- **与现有方案的差异**：不训练新的双臂大模型（PA-BiCoop/BiRoAD 属训练路线，保留为失败后的可选 LoRA 方案），也不把任务轨迹写死；而是在**冻结基座动作输出上**做训练-free 的协调层：从指令/场景/夹爪/动作方向推断左右臂角色（active / support / free）与相位（approach / stabilize / grasp / transfer-or-insert / release / verify），只对动作 chunk 做有界约束与仲裁。相比 Auriga-Atom，不引入第二个 System-2 规划器；相比单纯后处理平滑，约束由 C70 的物体/目标/夹爪状态驱动并带角色置信门控。
- **技术可行性**：高。仅 CPU 逻辑 + 每端口状态；动作级约束包括：①**idle-arm clamping**：free/support 臂在保持阶段限幅漂移，避免无用抖动；②**support virtual fixture**：active 臂对准/抓取/插入时，支撑臂围绕锚点限速/限幅；③**make-before-break 交接**：释放/换手前用夹爪闭合 + C70 相对位置/目标谓词确认接收方已握住；④**碰撞/冲突 guard**：腕间/物体间最小间隔与反向动作冲突裁减；⑤**calibrated confidence gating**：角色或相位置信不足、目标丢失、动作异常时 fail-open 直接返回基座动作，不做强制夹持。
- **所需资源**：CPU，每 chunk <5ms 量级；无新训练、无新增模型、无额外显存；E11 在 twin 上运行，官方资源零。
- **落地步骤**：E0/E0c 确认端口隔离与 reset → E11：10 个双手任务 × 100 episodes/臂配对 twin A/B（主基座；如可行加第二基座对照）→ 若 training-free 不足再评估 BiRoAD 式残差 LoRA（须过数据/单模型审计）。**窗口/阈值跨 10 个任务固定，不做逐任务调参**。
- **指标/假设**：H73-1：10 个双手任务配对均值提升 **≥4pp**（10 任务 ×100/臂、p≈0.26–0.28、配对 ρ≈0.5 时理论 MDE≈4.0pp；官方等价换算见 ARTIFACT §1.2）；H73-2：22 个非双手任务因 guard 不激活，配对退化 <1pp；H73-3：延迟 p95 增幅 ≤10%，动作异常/离群率不高于基座，N 端口并发状态串扰为 0。
- **风险/Kill**：角色/相位误判导致错误夹持（中/高）→ 置信门控 + fail-open + 角色歧义时只做对称限幅；任务相位表过拟合（中/中）→ 跨 10 任务固定参数、留一任务敏感性分析、动作由基座生成；动作统计/延迟触发可信度条款（中/中）→ 限幅有界、平滑、逐端口隔离。**Kill**：H73-1 <+3pp，或非双手退化 >1pp，或并发/延迟/动作异常任一超限 → 关闭 BCC 或缩到高置信角色子集；不得用逐任务硬编码救回。

### C74 · OSR：物体集合对账（Object-Set Reconciliation）

- **动机**：链 I。`unseen_object_3` 覆盖 23/32 任务且是删改/替换；human 备注中 30/32 任务有移动/拿走/撤销；单帧开放词汇检测置信度≠目标可见性——遮挡/同类干扰下会高置信误报，缺失目标时也几乎不弃权。
- **与现有方案的差异**：不是「加一个检测器」再取最高分，也不做自由文本 CoT；而是在 C70 之上加**集合级核对与缺失验证**：解析指令得到期望槽位集合 E（target(s) / goal_region / tool / attributes / distractors），把 4 路相机关键帧的检测/跟踪结果融合为实际物体集合 O_t（带 view support、track id、visibility estimate、粗略 3D/相对位置），逐槽位分类 PRESENT / OCCLUDED-UNCERTAIN / ABSENT-REPLACED / AMBIGUOUS，并给出证据与可执行事件。默认 **Tier 0（仅经典 CV）**；只有官方确认允许辅助 CV 才启用 Tier 1 开放词汇检测；Tier 2（VLM+检测双验证，如 A2-VLA/In-Context VLA 风格）仅作离线或规则确认后的可选项。
- **技术可行性**：中高（离线/GPU 检测）/中（在线合规与延迟）。关键设计：①**存在性需多证据**：目标 PRESENT 要求跨视角（头双相机/腕相机）与多帧跟踪支持、空间一致，不以单一 score 阈值判定；②**缺失需主动证据**：单视角低分只记 OCCLUDED-UNCERTAIN，先在腕视角/自然接近过程中收集多视角支持，仍无支持才记 ABSENT-REPLACED；发现替代物时按属性匹配候选，报 SUBSTITUTE 或 ABSENT 给 C68/C67，而不是默认原目标一定存在；③**可见性独立估计**：用遮挡/重叠/跟踪丢失和几何而非检测置信度决定是否需要额外视角（对应 [S26] 的 presence vs visibility 区分）；④**节流**：只在 reset、chunk 边界、目标 LOST/STALL、HUMAN_NEAR、终态复核时跑，不每 tick 跑 4 路检测；输出结构化 evidence tuple 供基座/C70/C66/C67/C69 使用，避免自由文本 CoT。
- **所需资源**：离线标注 6–8 个任务、每任务约 100–200 关键帧的槽位/存在/缺失/遮挡标签（约 1–2 人日）；在线为可选开放词汇检测 GPU（单消费级 GPU 可实时量级，需与基座共享时做请求调度/降分辨率/关键帧）；无训练、无官方资源。
- **落地步骤**：E12 先离线建 OSR 测试集与缺失/遮挡注入 → 验证检测/缺失/定位指标 → 接入 C70 事件与 C66/C67/C69 消费方 → 在 twin 的 `unseen_object_3` 轴配对 A/B；若合规只允许 Tier 0，则运行时不启用检测，保留离线 rubric/数据构建价值。
- **假设/判据**：H74-1：离线 6–8 任务上目标存在召回 ≥0.85、缺失 specificity ≥0.80、定位 IoU@0.5 ≥0.60；多视角证据相对单视角原始检测把遮挡/缺失场景的误报 PRESENT 降低 ≥15pp。H74-2（仅 Tier 1 获准）：twin `unseen_object_3` 轴配对 +≥3pp，标称/其他轴退化 <1pp；否则不声称运行时增益。
- **风险/Kill**：同类干扰/遮挡导致误报存在或误选替代物（高/高）→ 多视角+多帧+存在/缺失分离证据、阈值校准、不确定时回退基座；单模型合规争议（中/高）→ Tier 分层、默认 Tier0、邮件确认前不把检测放进提交；N 端口显存/延迟争用（中/中）→ 关键帧调度、共享后端并发队列、降分辨率。**Kill**：H74-1 不过 → 退回仅 C70 经典 CV；Tier 1 运行时 `unseen` 配对 <+2pp 或标称退化 >1pp → 只保留离线用于 C69 rubric / C71 数据编辑。

## 4. 与上一轮的关系：深化与修剪

| 旧点 | 处置 | 理由 |
|---|---|---|
| C66 OSV | **保留主线执行层**；目标/目标区由 C74 OSR 供语义候选，双手任务由 C73 门控残差 | 本轮检测/协同词直接补它的语义与双臂前置条件 |
| C67 OLA | 不变；终态复核加入 OSR 的 PRESENT/ABSENT-REPLACED 与 C73 交接确认 | 撤销型 human 备注贯穿中后段（§1.2） |
| C68 CEL | 不变；台账增加「双手任务 × 泛化轴」与每端口延迟/动作统计字段 | 新接口要求记录并可能展示延迟/动作规律 [S5] |
| C69 OBT | 保留；扩展 N 端口并发回放与 OSR 离线场景/标注 | 评测是 N 机器人并发，twin 必须同形 [S5]；OSR 为 unseen 轴供标签 |
| C70 VSS | 保留并作为经典 CV 基座；OSR 仅作为可选后端接在实体/谓词之上；BCC/C72 消费其状态 | 不把学习型检测变成 C70 默认依赖，合规风险最低 |
| C71 GDT | 保留；unseen 轴用 OSR 的物体集合编辑（增删/替换）与检测标签扩展 T2/T3；BCC 若转向 LoRA 再用角色平衡数据 | 与第 2 轮「按评测 5 轴定向补分布」同向 |
| C63–C65 / AHOC | 不变；C65 事件流继续供 C72 触发与 C73 相位 | 旧资产继续服务，不新增并行主线 |
| 新 C72 WCG | **条件启用**（白盒 WAM 基座） | 不换基座、不升格为通用世界模型策略 |
| 新 C73 BCC | **本轮头条押注** | 10 个双手任务 1.6pp 系统性缺口，动作层训练-free，可量化杠杆 |
| 新 C74 OSR | **共享感知增强/离线资产** | 23/32 任务 unseen 集合变化 + 检测器缺失/遮挡失效，Tier1 合规待确认 |
| 不新增 | 不训练新双臂大模型、不引入自由文本 CoT、不每 tick 跑 4 路检测、不引入额外 System-2 规划器 | 控制合规、延迟与并发复杂度 |

## 5. 来源（检索日期均为 2027-01-01）

- [S1] 官方参赛手册（中/英，Feishu；1–2.1 章核对，后文懒加载未完整读取）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh ；https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh
- [S2] 官方挑战赛任务页（32 任务全 slug 表、官方口径 32/32000/169h、参赛流程、注册邮箱 challenge_support@unitree.com）：https://unibot.unitree.com/challenges.html
- [S3] 排行榜页与全量底层数据（2027-01-01 快照：8 模型/32 任务/256 条 task_metrics，`specialist=[]`）：https://unibot.unitree.com/leaderboard.html ；https://unibot.unitree.com/leaderboard_data.json
- [S4] 运行记录页（256/256）：https://unibot.unitree.com/runs.html
- [S5] 提交模板当前 README（v2 接口、观测/动作目录、N 端口并发与 state isolation、延迟/动作可信度条款；本轮复读）：https://github.com/unitreerobotics/unibot_submission ；提交历史 https://github.com/unitreerobotics/unibot_submission/commit/edd0a1c98630671db3375f9c2483d7870dbe031a
- [S6] HF Collection（32 个 LeRobot 数据集，`G1_Dex1_*`；API 合计 33,276 episodes、lastModified 2026-10-14、`hasState=false`）：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ；https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset
- [S7] 示例数据集（G1_Dex1_HangCup；LeRobot 元数据/视频流）：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup
- [S8] 任务 info.json 聚合（本轮全量 32 个；示例 URL 模板）：https://unibot.unitree.com/tasks_v2/plug_in_ethernet/info.json?v=2026-07 ；32 个 T01–T32 的 generalization/score_steps/episodes 已核对
- [S9] MolmoAct2: Action Reasoning Models for Real-world Deployment：https://arxiv.org/abs/2605.02881 ；https://allenai.org/blog/molmoact2
- [S10] Wall-OSS-0.5 Technical Report：https://arxiv.org/abs/2605.30877v2
- [S11] World Action Models are Zero-shot Policies / DreamZero：https://arxiv.org/abs/2602.15922 ；https://dreamzero0.github.io/
- [S12] 混合 2D/3D 视觉伺服（2026）：https://arxiv.org/abs/2612.15817
- [S13] Chaumette & Hutchinson 视觉伺服综述：https://faculty.cc.gatech.edu/~seth/ResPages/pdfs/ChaHut06.pdf
- [S14] 无标定雅可比 ICRA 2010：https://doi.org/10.1109/robot.2010.5509911
- [S15] PhaForce：https://arxiv.org/abs/2603.08342
- [S16] ExTra（Camera is All You Need…without Force Sensors）：https://arxiv.org/abs/2612.24864
- [S17] ViTaR：https://arxiv.org/abs/2608.15816
- [S18] Retrieve-then-Steer：https://arxiv.org/abs/2605.10094v3
- [S19] G1-D 标定文件：https://github.com/unitreerobotics/unitree_sim_isaaclab/blob/main/calib/uniclib_calibration_g1_d.json
- [S20] 方法学经典/工具：DAgger https://arxiv.org/abs/1011.0686 ；域随机化 https://arxiv.org/abs/1710.06437 ；OpenCV 跟踪 https://docs.opencv.org/4.x/d2/d0a/tutorial_introduction_to_tracking.html
- [S21] CAG: Completion Aware Guidance for World Action Models（v2，2026-10-06）：https://arxiv.org/abs/2610.01559
- [S22] Auriga-Atom: Hierarchical Composition of Deliberative Planners and Action Models for Bimanual Manipulation（2026-12-24）：https://arxiv.org/abs/2612.40608
- [S23] BiRoAD: Learning Shared and Role-Adaptive Representations for Bimanual Manipulation（CoRL 2026，PMLR 324:5816-5834）：https://proceedings.mlr.press/v324/shen26a.html
- [S24] PA-BiCoop: A Primary-Auxiliary Cooperative Framework for General Bimanual Manipulation（ICRA 2026，2026-06-26）：https://arxiv.org/abs/2606.28192
- [S25] A2-VLA: Ambiguity-Awareness for Vision-Language-Action Policies（2026-12-19）：https://arxiv.org/abs/2612.32655
- [S26] Detector Confidence Signals Presence Rather Than Occlusion in Cluttered Manipulation（v3，2026-10-29；IEEE MSN 2026）：https://arxiv.org/abs/2607.13361
- [S27] Fast and Reliable Open-Vocabulary Object Search with Absence Detection from Robot Memory（2026-11-05）：https://arxiv.org/abs/2611.07493
- [S28] In-Context VLA: Endowing Vision-Language-Action Models with Language via In-Context Post-Training and Agentic Tool Use（2026-08-06）：https://arxiv.org/abs/2608.05738

## 6. 本轮最值得押注的创新点

**本轮最值得押注 C73 BCC（双臂角色—相位协调控制器）**：它直接对准榜单上证实的 10 个双手任务 1.6pp 系统性缺口（以及 MolmoAct2 −3.31pp vs WALL-OSS-0.5 +0.95pp 的模型间差异），不新增模型、不依赖额外数据/合规审批、只改动作层的空闲臂夹持/支撑臂虚拟夹具/先接后放交接/碰撞 guard/置信门控，且理论上只需双手子集提升约 4pp 就能给总分带来约 +1.25pp（足以跨过前三 1.8pp 的差距），因此它是当前成本最低、可证伪性最强、与「单模型 + N 端口并发」约束相容的头号押注；C74 OSR 是它的共享物体集合输入，值得作为第二优先级同步验证，C72 WCG 则保持条件启用、不作为换基座理由。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · UniBot 第 3 轮（WCG / BCC / OSR）· 方案、推导与实验

> 配套想法见 IDEA 区（第 3 轮）。来源 S1–S28 与检索日期 2027-01-01 见 IDEA 区末尾。第 1 轮（C66 OSV / C67 OLA / C68 CEL / C63–C65 / AHOC）与第 2 轮（C69 OBT / C70 VSS / C71 GDT）继续有效；本轮只写**增量与修订**。榜单/任务数据为 2027-01-01 复测快照（8 模型/32 任务/256 条 task_metrics；collection API 32 任务/33,276 episodes），「每任务 10 次 vs 两位小数」口径矛盾未消除，数字只作方向性依据。

## 0. 执行顺序与门控（修订）

- **P0 不变**：E0（接口/频率/归因）+ **E0c 新增（N 端口并发/状态隔离）** + E0b（特征可跟踪性，并入 E8 执行）。
- **P0/P1 承接**：E7 OBT twin（第 2 轮）；E11/E12/E13 的配对 A/B 依赖 twin（至少先有 10 个双手任务与 unseen 轴的场景生成器）。若 E7 尚未完成，E11 先做小样本 twin 开发版，不以官方单任务小 n 作主判据。
- **P1 新·主押注**：**E11 BCC**（3–5 天，10 个双手任务 × 100 episodes/臂配对 twin A/B）。
- **P2 新**：**E12 OSR**（4–6 天；先离线检测/缺失验证，再接 C70/C66/C67/C69 与 twin unseen 轴）。
- **P3 新·条件**：**E13 WCG**（3–5 天；仅当选定的白盒 WAM 基座可用且 E10 选中 WAM 时启动）。
- **P4**：E2/E3（OSV，先在 twin）、E8（VSS）、E9（GDT）按第 2 轮推进；E4/E5 不变。
- **裁剪规则**：G0 不过 → C66 降 chunk 级；**G0c 不过 → 禁用共享后端，改 N 进程（若显存允许）或缩减 N/端口隔离**；G11 不过 → twin 降级为回归测试（E11–E13 改用官方单任务方向性确认）；**G15 不过 → 关闭/缩窄 C73**；**G16 不过 → C74 只保留离线用途**；**G17 不过 → 关闭 C72 在线模式**。

## 1. 数字算账（本轮新增推导）

### 1.1 榜单结构速览（2027-01-01 快照）

| 分组 | 任务数 | MolmoAct2 | WALL-OSS-0.5 | DreamZero | Spirit-v1.5 |
|---|---:|---:|---:|---:|---:|
| 总榜 | 32 | **29.70** | 28.50 | 27.90 | 25.90 |
| 双手子集（非官方） | 10 | 27.43 | **29.16** | 26.04 | 22.64 |
| 非双手 | 22 | 30.73 | 28.20 | 28.74 | 27.38 |
| 双手 − 非双手 | — | **−3.31** | **+0.95** | −2.70 | −4.74 |
| 困难 | 8 | 27.11 | **28.43** | 26.89 | 23.58 |
| 2 步任务 | 11 | **30.08** | 29.99 | 29.27 | 24.96 |
| 3 步任务 | 14 | **29.17** | 27.31 | 28.37 | 27.61 |
| 4 步任务 | 5 | **30.61** | 26.90 | 25.79 | 23.96 |
| 5 步任务 | 2 | 29.05 | **32.61** | 22.38 | 23.95 |

- 双手 80 格均值 23.54 vs 全体 256 格均值 25.18（8 模型 × 32 任务）；双手子集定义见 IDEA §1.1（T05/T10/T12/T26/T16/T18/T19/T23/T31/T14）。
- 任务最佳模型计数：MolmoAct2 8 / WALL-OSS-0.5 7 / DreamZero 6 / Spirit-v1.5 5 / DM0 2 / PI-0.5 2 / GR00T N1.5 1 / GigaBrain-0 1。最佳计数分散，双手任务最佳模型也分散（Unlock=PI-0.5 28.17、Organize Pencil Case=DreamZero 30.30、Disconnect Ethernet=Spirit-v1.5 33.44、Open Pill Bottle/Fold Towel=WALL 30.09/32.15、Zip Up=MolmoAct2 33.42）。
- 相关性：256 格 SR–step_score r=0.9977；SR–时长 r=0.003（几乎无关，与上轮一致）。「两位小数 vs 10 次」口径矛盾未消除，故以上只作方向性依据。

### 1.2 新推导 A：双手子集对总分的杠杆与 E11 的 MDE

- 双手子集占总任务 **10/32 = 31.25%**；该子集均值每提升 1pp，总分约 **+0.3125pp**。
- 若 MolmoAct2 把双手任务从 27.43 提到其非双手水平 30.73（+3.30pp），总分约 **+1.03pp**（29.7→30.73 方向）；若任一基座在双手子集提升 4pp，总分约 **+1.25pp**。这已大于当前第 1–2 名差 1.2pp、第 1–3 名差 1.8pp，因此 C73 的 4pp 目标具有竞赛意义。
- 统计功效：按 p≈0.27、每任务 n=100/臂，单任务成功率 sd≈√(0.27×0.73/100)=4.44pp；10 任务聚合 sd≈4.44/√10=1.40pp。配对 ρ≈0.5 时 sd_diff≈1.40pp，MDE(α=0.05, 1−β=0.8, z≈2.8)≈**3.9pp**；不配对 sd_diff≈1.99pp，MDE≈**5.6pp**。⇒ E11 必须覆盖全部 10 个双手任务并用配对场景；只做 6 个任务（MDE≈5.1pp 配对）分辨不出 +4pp 的真实效应。
- 上轮 §1.2 的官方噪声推导不变：单次官方全量提交 SR 总平均 σ≈2.2–2.5pp，前三差 1.8pp 在 1σ 内；C73 的 +1.25pp 预期必须先在 twin 大 n 配对下成立，官方提交只作确认与抢 tie-break。

### 1.3 新推导 B：C72 的收益上限与换基座门槛

- 4/5 步任务共 7 个（4 步 5 + 5 步 2）。以表值平均：DreamZero ≈(5×25.79+2×22.38)/7=**24.82**，MolmoAct2 ≈(5×30.61+2×29.05)/7=**30.16**，差 **5.35pp**。
- 若 WCG 只能修复这 7 个长程任务、其余 25 个不变，DreamZero 总分提升 = 5.35×7/32 ≈ **+1.17pp**（27.9→约 29.07），仍低于 MolmoAct2 的 29.7。要达到 MolmoAct2 水平（+1.8pp 总分），若增益只落在 7 个长程任务上，需要恢复约 **+8.2pp** 长程均值；若均匀落在 32 任务上，只需 **+1.8pp** 总均值。
- 文献 CAG 的零样本 +5.6pp（69→75，RoboTwin 2.0 子集 64.4→70.0）只说明机制上限，不保证在 UniBot 32 任务迁移。⇒ **C72 不应驱动换 DreamZero 基座**；只有当 E10 已选 WAM 基座，或 E13 证明 WCG 在 UniBot 长程任务能恢复 ≥8pp 时，才值得单独考虑 WAM 基座。否则 C72 保留为条件增强/离线分析。

### 1.4 新推导 C：C74 的 unseen 轴权重与检测失效代价

- 按手册口径每任务 10 次 = 5 类泛化 × 各 2 次 [S1]，`unseen_object_3` 轴占全部评测 episode 的 **2/10 = 20%**；若 OSR 只提升 unseen 轴 +5pp，总分约 **+1.0pp**（若同时改善标称/遮挡/目标接地，则还有额外空间，但保守只算 unseen）。
- 但检测器原始信号不可直接信：Grounding DINO 置信度随可见性从全可见降到 1/8 时几乎不变（约 0.40），约 9/10 隐藏目标场景仍以同类干扰物报 PRESENT；OWLv2/SAM3 与可见性有正相关但重遮挡丢失实例定位；DAVIS 遮挡帧 99% 仍出检测、其中 94% 不落在被跟踪目标；额外视角选择与融合把可定位率从 5% 提升到 100% [S26]。缺失目标侧，文本/嵌入检索系统对不存在物体几乎从不弃权（最高约 9% specificity），加视觉验证（SAM3）可达 92.5% specificity [S27]。⇒ OSR 的收益前提是**多视角/多帧存在性证据 + 缺失弃权验证**，而不是把单一检测 score 阈值当 oracle。

### 1.5 N 端口并发与资源约束

- 评测在 N 台机器人上随机顺序运行，需暴露恰好 N 个连续端口（8765 起），每端口独立回合、独立 reset/历史状态，允许共享后端但必须并发处理并隔离每端口状态；延迟/延迟波动和动作统计规律可能公开显示 [S5]。
- 粗算显存：4B 级 VLA（WALL-OSS-0.5）bf16 权重约 8GB、14B 级 WAM（DreamZero）约 28GB，另加视觉编码器/KV/上下文；N=3 时 N 份权重分别约 24GB/84GB，因此多数情况下应实现**共享推理后端 + 每端口 session**，而不是复制 N 份；C74 检测器若在线运行也走同一调度队列，不能阻塞动作请求。C73 的每 chunk <5ms CPU 开销、C70 的 <10ms/帧预算必须为每端口独立核算。

## 2. C72 WCG：世界模型完成引导（World-model Completion Guidance）

### 2.1 触发与引导机制

```
WCG_CHUNK(obs, wam_base, C70_state, phase):
  if wam_base is not white-box WAM: return base_action        # 默认关闭
  phase      = infer_phase(C70_state, obs.language)           # 与 C73 共享相位
  near_done  = phase_predicate_near_completion(C70_state)
  stalled    = C70_state.stall_frames > τ_stall
  if not (near_done or stalled):
      return wam_base.get_action(obs)                         # γ = 1
  r_j        = cross_attention_affinity(obs, instruction_tokens)  # CAG 式可观测信号
  γ_j        = 1 + α · ψ(r_j)  for tokens in active_phase[phase]  # 稀疏 top-k，α 有上限
  chunk      = wam_base.sample(obs, kv_scale=γ)               # 单次前向，不额外 rollout
  return chunk

# CAG 原式：K̃_j=γ_j K_j, Ṽ_j=γ_j V_j；无训练，只改 instruction cross-attention 的 K/V
# 后续 C70 观察执行结果；若连续触发无进展则回到 γ=1 并上报 C68（fail-open）
```

- **为什么需要触发**：CAG 原论文按每层/每 token 的 attention 亲和度稀疏门控，无训练且不依赖未知的 completion indicator E_t [S21]。WCG 只把引导限制在 C70 判定的「接近完成/停滞」相位，减少对普通动作的扰动与延迟；这是 C72 相对直接照搬 CAG 的增量。
- **实现边界**：需要 WAM 的模型代码、tokenizer、cross-attention hook、权重与推理许可；若只有黑盒 API 或无 WAM 基座，E13 不启动。CAG 的延长生成（5s）只可作为离线诊断/候选，不作为在线默认（延迟与 7Hz 闭环限制）。
- **与 C66/C70 的关系**：不新增伺服或状态估计；C70 给相位/停滞触发，C67 给终态复核；C72 只改基座采样，不进入 C66 残差环，避免两个控制环打架。

### 2.2 假设与判据

- **H72-1（长程完成）**：选定 WAM 基座在 4/5 步任务（7 个）×100 eps/臂配对 twin 上，WCG vs 无引导配对 +≥4pp；task-incomplete 事件（C70 完成谓词长时间不翻真/到位不释放）下降 ≥30%。
- **H72-2（护栏）**：2/3 步任务（25 个）配对退化 <1pp；p95 延迟相对基座增幅 ≤15%；动作离群/统计异常率不高于基座；触发 chunk 占比有记录且无跨端口状态。
- **H72-3（机制）**：在 10 个任务 4/5 步回放上，C70 的相位完成谓词命中率提升，且 CAG 式 K/V 缩放确实改变 instruction token 注意力集中度（离线 hook 记录）。
- **Kill**：无法获得白盒 WAM → 顺延；H72-1 配对增益 <3pp 或 H72-2 任一护栏失败 → 关闭在线 C72，仅保留离线分析（不计入提交）。

## 3. C73 BCC：双臂角色—相位协调控制器（Bimanual Coordination Controller）

### 3.1 角色/相位先验与 schema

```
PortSession(port_id):                    # 每端口独立，reset() 清空 [S5]
  role_L, role_R ∈ {ACTIVE, SUPPORT, FREE}
  phase ∈ {IDLE, APPROACH, STABILIZE, GRASP, TRANSFER_OR_INSERT, RELEASE, VERIFY}
  anchors: {left_pose, right_pose, target_obj, goal, support_obj}
  confidence: role_conf, phase_conf

BCC_CHUNK(base_action, obs, C70_state, session):
  roles, phase, conf = infer_roles_phase(obs, C70_state, base_action, instruction)
  if conf < τ_role: return base_action             # fail-open，绝不强制夹持
  a = base_action
  a.support = clamp_hold(a.support, anchor.support, max_drift=δ_h)   # idle-arm clamping
  a.free    = clamp_idle(a.free, pose_now, deadband=δ_idle)
  if phase ∈ {APPROACH, GRASP, TRANSFER_OR_INSERT}:
      a = apply_support_fixture(a)                 # 支撑臂对准期间限速/限幅
      a = collision_guard(a, C70_state, min_sep=d_safe)
  if phase == RELEASE and not receiver_grasp_confirmed(C70_state, gripper):
      a.releasing_arm = clamp_to_hold(a.releasing_arm)   # make-before-break
  if action_jump_outlier(a, prev_a): a = smooth_to_base(a, α_s)
  return a
```

- **角色/相位先验（按任务结构分组，不是写死轨迹）**：
  - **稳定—操作型**：T05 拔网线（夹网口/线配合）、T10 插插头（抓插排/插头→插入）、T12 开锁（抓锁/拧钥匙/拨环）、T14 倒药（握瓶/拧盖/倾倒）、T26 插网线（抓线/抓网口→插入）。关键风险是支撑臂漂移/过早松开与 active 臂对准时两臂互相拖动。
  - **持物—操作型**：T18 收书包（抓文具盒/书包→放入→拉链）、T19 拉拉链（摆正包/拉链）、T23 球拍收纳（放拍/拉拉链）、T31 文具袋（开拉链→放所有文具→合拉链）。关键风险是拉链/袋口未稳定前 active 臂拉动导致滑脱，以及多文具子任务的相位切换。
  - **对称/形变型**：T16 叠毛巾（多次左右对折，角色随步骤互换）。关键风险是把「左右固定角色」硬编码，必须允许角色动态交换。
- **角色推断规则**：由 instruction（动词 + 工具/目标槽位）+ C70 中目标物/夹爪/相对位置 + 基座动作 chunk 的左右臂运动方向/幅度联合推断；两臂接近对称时只做对称的碰撞/漂移 guard，不强行指定主辅臂。可选角色先验来自 C63 按需资产库，不新增训练。
- **训练-free 界限**：默认不训练新双臂模型；若 E11 证明训练-free 不足且数据/单模型规则允许，再评估把 BiRoAD 式 swap-symmetric/antisymmetric 残差作为 LoRA 注入同一基座 [S23]，或借鉴 PA-BiCoop 的动态角色分配 [S24]；届时另立实验与门，不影响本轮训练-free 主线。

### 3.2 假设与判据

- **H73-1（主效应）**：在 10 个双手任务 ×100 eps/臂配对 twin 上，BCC 相对冻结基座双手均值 **≥+4pp**；按 §1.2，该提升折合总分约 +1.25pp。
- **H73-2（选择性）**：22 个非双手任务上 BCC 默认不激活（角色/相位不满足），配对退化 <1pp；若误激活率 >5% 需修门控。
- **H73-3（安全/工程）**：动作离群/抖动率、碰撞/异常率不高于基座；p95 延迟增幅 ≤10%；N=3 并发回放跨端口状态串扰为 0；10 任务超参固定、不做逐任务调参。
- **基线/对照**：主基座（按 E10 可得性选择；若可用，同时测 WALL-OSS-0.5 正向对照与 MolmoAct2 缺口对照）；另加「随机角色/无相位门控」消融，验证增益来自相位/门控而非单纯限幅。
- **Kill**：H73-1 <+3pp，或 H73-2 非双手退化 >1pp，或 H73-3 任一护栏失败 → 关闭 BCC 或缩到高置信角色子集；不得以逐任务硬编码/白名单救回。

## 4. C74 OSR：物体集合对账（Object-Set Reconciliation）

### 4.1 分层合规与 schema

| 层级 | 组件 | 默认状态 | 可做的事 |
|---|---|---|---|
| **Tier 0** | 仅 C70 经典 CV（颜色/轮廓/模板/帧差） | **默认启用** | 现有跟踪/事件；无新模型、合规风险最低 |
| **Tier 1** | 开放词汇检测/分割（Grounding DINO / OWLv2 / SAM3） | **待官方确认**；离线可用于 C69/C71 | 多视角目标槽位检测、存在/缺失验证、定位 |
| **Tier 2** | VLM + 检测双验证 / 工具调用（A2-VLA、In-Context VLA 风格） | 仅离线/确认后可选 | 模糊指令槽位解析、缺失/替代物决策；不建议作为提交默认 |

```
OBJECT_SET(port_id):
  E = parse_slots(instruction, task_info)          # target(s)/goal/tool/attrs/distractors
  O_t = {slot, label, bbox/view, track_id, support_views, vis_est, rel_pos}
  slot_state ∈ {PRESENT, OCCLUDED_UNCERTAIN, ABSENT_REPLACED, AMBIGUOUS}

OSR_UPDATE(obs, E, C70_state, tier):
  if tier == 0: return C70_state                           # 经典 CV 默认
  keyframes = select_keyframes(reset|chunk_boundary|LOST|STALL|HUMAN_NEAR|VERIFY)
  D = multi_view_open_vocab_detect(head_L, head_R, wrist_L, wrist_R, E.labels)
  O = fuse_by_track_and_geometry(D, C70_state)             # 多帧+跨视角+空间一致
  for slot in E:
      if supported_by_multi_view(O[slot]) and consistent_track:  state=PRESENT
      elif occluded_or_uncertain(O[slot]):                       state=OCCLUDED_UNCERTAIN
      elif no_support_after_active_views(O[slot]):               state=ABSENT_REPLACED
      else:                                                      state=AMBIGUOUS
      if state == ABSENT_REPLACED:
          emit SUBSTITUTE(best_compatible_variant) or ABSENT(slot)
  return O, events  # FOUND / OCCLUDED / ABSENT / SUBSTITUTE / AMBIGUOUS
```

- **存在/缺失/遮挡三分离**：单个低分不判缺失；单个高分不判存在；`PRESENT` 需多视角/多帧与跟踪一致；`ABSENT_REPLACED` 需多视角/自然动作观察后的持续无支持（受限于无法自由换视角的接口，只能用头双相机 + 腕相机 + 接近过程的自然视角变化）；`OCCLUDED_UNCERTAIN` 触发等待/降低门控或请求基座接近，不直接替代目标。
- **消费方**：C70 实体表/事件；C66 伺服候选目标与目标区；C67 终态复核（目标是否仍在/是否被替换）；C69 rubric 谓词/离线标注；C71 的 T2/T3 用同一物体集合编辑生成 unseen 增删/替换与标注；C68 记录 MISSING/SUBSTITUTE 事件与失败步骤。
- **反例约束**：禁止用检测置信度单独判可见性 [S26]；禁止把自由文本 VLM 推理塞进控制环 [S28]；Tier 2 的双验证/局部背景修复只作离线或规则确认后的可选项 [S25]。

### 4.2 离线测试集与判据

- 测试集：6–8 个开发任务（覆盖 T01/T05/T10/T12/T14/T18/T26/T31 等有 unseen/human 备注者），从 HF episode 首帧与过程抽帧约 100–200 帧/任务，人工标关键槽位 bbox、PRESENT/ABSENT/遮挡；再用合成注入（替换/删除物体、同类干扰、遮挡）扩充；离线评估不使用官方真机资源。
- **H74-1**：目标槽位存在召回 ≥0.85；缺失 specificity ≥0.80；定位 IoU@0.5 ≥0.60；多视角相对单视角原始检测在遮挡/缺失场景误报 PRESENT 降低 ≥15pp。
- **H74-2**：仅 Tier 1 获准时，twin 的 `unseen_object_3` 轴配对 +≥3pp，标称/其他轴退化 <1pp；Tier 0 只保留经典 CV 结果，不宣称运行时增益。
- **Kill**：H74-1 不过 → 退回仅 C70；Tier 1 运行时 unseen 配对 <+2pp 或标称退化 >1pp → 只保留离线用于 C69 rubric / C71 数据构造。

## 5. 与现有 C66–C71 的接口与修剪清单

| 模块 | 接口/修订 | 不做什么 |
|---|---|---|
| C66 OSV | C74 提供目标/目标区候选；C73 输出手臂角色/相位门控残差；C72 不进入伺服环 | 不把检测结果直接当控制指令，不用 OSR 替代伺服 |
| C67 OLA | 终态复核加入 C74 的 PRESENT/ABSENT_REPLACED；C73 交接前验证接收方握持；仍每回合持续复核 | 不只在回合末做一次检查 |
| C68 CEL | 台账新增「双手 × 泛化轴」、MISSING/SUBSTITUTE 事件、每端口延迟/动作统计 | 不把延迟/动作异常隐藏为成功 |
| C69 OBT | 增加 N 端口并发回放、C74 离线标注与 unseen 场景编辑、C72 长程评分 | 不输出的绝对 SR 预测；不省掉 G11 校准 |
| C70 VSS | 保持经典 CV 为默认；C74 仅作为可选实体/事件后端；每端口独立 SceneState | 不把学习型检测变成默认依赖 |
| C71 GDT | unseen 增删/替换、T2 拼接失败态、T3 仿真场景用 OSR 标签辅助 | 不违反数据来源合规假设；保留原始回放防遗忘 |
| C72/C73/C74 | 全部 per-port、fail-open、可一键关闭；C72 条件、C73 主押、C74 共享感知 | 不训练新双臂大模型、不引入自由文本 CoT、不每 tick 4 路检测、不引入额外 System-2 规划器 |

**修剪决定**：世界模型不升格为独立策略（C72 只对白盒 WAM 推理期引导）；双臂不新增学习型大模型（C73 训练-free 优先，LoRA 仅作 E11 失败后的另立选项）；检测不做全量通用感知栈（C74 Tier 0 默认，Tier 1/2 待规则确认）；旧 C63–C65/AHOC 继续服务，不新增并行主线。

## 6. 实验设计（新增 E0c、E11–E13；旧实验衔接）

| 实验 | 优先级 | 目的 | 数据/环境 | 主指标与通过条件 | 失败动作 |
|---|---|---|---|---|---|
| **E0c**（新） | P0 | N 端口并发/状态隔离 | 本地 harness，N=3 并发会话（保持可配置）+ reset 交错 + 共享模型后端 | 跨端口 SceneState/角色/历史串扰=0；reset 无残留；p95 延迟不超单端口基线 1.5×且无超时；token 校验无误 | 禁用共享后端，改 N 进程或缩减并发；C73/C74 必须每端口独立 |
| **E11**（新·主） | P1 | BCC 训练-free 双臂协调 | 10 个双手任务 ×100 eps/臂配对 twin；一个主基座，如可行加 WALL/Molmo 对照；随机角色/无门控消融 | H73-1 ≥+4pp；H73-2 非双手退化 <1pp；H73-3 延迟/动作/并发护栏全过 → G15 | 关闭或缩到高置信角色子集；不得逐任务调参 |
| **E12**（新） | P2 | OSR 离线+unseen 轴运行 | 6–8 任务离线帧+合成遮挡/删改；twin `unseen_object_3` 轴；Tier 1 仅在规则允许时 | H74-1 指标全过；H74-2 unseen +≥3pp、其他轴退化 <1pp → G16 | 退回 C70 经典 CV；仅保留离线 rubric/数据用途 |
| **E13**（新·条件） | P3 | WCG 白盒 WAM 完成引导 | 若 E10 选中/可得白盒 WAM：4/5 步任务 ×100 eps/臂配对 twin + 2/3 步回归 | H72-1 长程 +≥4pp；H72-2 回归/延迟/动作护栏过 → G17 | 关闭在线 C72，仅离线分析；不因此换基座 |
| E7（承接） | P0/P1 | twin MVP + 校准 | 第 2 轮 E7；扩展 N 端口与 OSR 标注接口 | G11 全过；为 E11/E12/E13 提供配对测量 | 降级回归测试 |
| E0/E0b | P0 | 接口频率/跟踪筛查 | 第 1/2 轮 | G0/G0b 不变；E0 增加 N 端口检查 | 按旧门降级 |
| E2/E3 | P4 | OSV 离线/单任务 A/B | 第 1/2 轮；可由 C74 供目标、C73 门控双臂残差 | G2/G3 沿用 | 停 OSV，保 C65/C68 |
| E8/E9 | P4 | VSS/GDT 验证 | 第 2 轮 | G12/G13 沿用；C74 可作离线检测基线 | 按旧门降级 |
| E4/E5/E10 | 不变 | OLA/全量提交/基座选择 | 第 1/2 轮 | 旧门不变；E10 候选基座标注「是否白盒 WAM、双手/困难强度、显存/许可」 | 沿用上轮选择 |

- **E10 修订**：候选基座选择记录必须新增三项：①是否开源/白盒可改 attention（决定 C72 是否可行）；②双手/困难组表现（WALL-OSS-0.5 作为双手/困难候选；MolmoAct2 作为总榜/容易组候选）；③N 端口共享后端的显存/延迟。DreamZero 只有在 C72 通过 G17 且收益覆盖基座差距时才升为候选。

## 7. 风险总表（新增 R41–R48；R21–R40 沿用）

| 编号 | 风险 | 概率 | 影响 | 缓解/触发 |
|---|---|---|---|---|
| R41 | BCC 角色/相位误判导致错误夹持/碰撞 | 中 | 高 | 角色置信门控 + fail-open；两臂歧义时只做对称碰撞/漂移 guard；动作由基座生成 |
| R42 | BCC 动作修改/延迟被可信度条款质疑或影响其他端口 | 中 | 中 | 限幅有界、平滑、动作离群监控；每端口独立状态与并发队列；E0c 门控 |
| R43 | OSR 检测器在遮挡/同类干扰下误报 PRESENT 或选错替代物 | 高 | 高 | 多视角+多帧+空间一致；存在/可见/缺失分离；缺失弃权验证；不确定回退基座 [S26][S27] |
| R44 | 辅助检测/VLM 违反「单模型」或数据规则 | 中 | 高 | 默认 Tier 0；Tier 1/2 仅离线/邮件确认后启用；提交前合规审计 |
| R45 | WAM 无白盒权重、attention 不可改或太慢 | 高 | 中 | C72 条件启动；不因 WCG 换基座；顺延 E13 |
| R46 | WCG 引导破坏 WAM 动作/语言 grounding 或短任务退化 | 中 | 高 | C70 相位触发、α 上限、2/3 步回归门、动作异常监控、可一键关闭 |
| R47 | N 端口并发导致状态串扰/GPU 抢占/延迟爆炸 | 中 | 高 | E0c 并发与 reset 交错测试；每端口 session；共享后端请求调度；不过则 N 进程 |
| R48 | 三条新线分散精力，拖慢 C66/C69 主线 | 中 | 中 | 优先级固定为 E0c→E11→E12→E13(条件)；C74 先离线；C72 后置；按门控裁剪 |

## 8. go/no-go 汇总（新增 G0c、G15–G17；G0–G14 沿用）

- **G0c（N 端口并发）**：N=3 并发回放，跨端口状态串扰=0、reset 无残留、token/动作校验无误、p95 延迟不超单端口 1.5×且无超时；不过 → 禁用共享后端/改 N 进程并阻断相关共享状态方案。
- **G15（BCC）**：10 双手任务配对 +≥4pp（目标；<3pp 判失败）、非双手退化 <1pp、动作/延迟/并发护栏全过；不过 → 关闭或缩到高置信角色子集。
- **G16（OSR）**：离线召回 ≥0.85、缺失 specificity ≥0.80、IoU@0.5 ≥0.60；Tier 1 获准且 twin unseen 轴 +≥3pp、其他轴退化 <1pp；不过 → 仅离线用于 rubric/数据。
- **G17（WCG）**：4/5 步任务配对 +≥4pp（<3pp 判失败）、2/3 步退化 <1pp、p95 延迟增幅 ≤15%、动作异常不增；不过 → 关闭在线模式。
- 旧门不变：G0（接口频率）仍是一切高频闭环的先决；G11（twin 判别力/校准）是 E11–E13 的测量前提；G12/G13 仍约束 C70/C71。

## 9. 资源与时间（增量）

- **人日**：E0c 0.5–1 天；E11 3–5 天；E12 4–6 天 + 离线标注约 1–2 人日；E13 3–5 天（仅 WAM 可用时）；E7 收尾、E8/E9 按第 2 轮。
- **算力**：E11 以 CPU 协调为主，GPU 复用基座；E12 离线检测 GPU 推理，在线按关键帧节流；E13 需白盒 WAM 推理 GPU；N 端口共享后端需并发调度/显存预算（4B≈8GB、14B≈28GB 量级，勿默认 N 份拷贝）。
- **存储**：OSR 离线标注/合成场景与 twin 场景/台账 ~100GB 级；HF 数据流式抽帧，不全量下载。
- **官方资源**：零（twin/离线为主）；规则澄清邮件 challenge_support@unitree.com；官方评测时段预约仅用于最终确认与 tie-break。

## 10. 最后一句

**本轮最值得押注 C73 BCC：它以训练-free、动作层、可 fail-open 的方式直接对准榜单证实的 10 个双手任务 1.6pp 系统性缺口（MolmoAct2 −3.31pp、WALL-OSS-0.5 +0.95pp），10 任务 ×100 eps/臂的配对 twin 有约 3.9pp 的可分辨力，若实现 +4pp 双手提升即可折算总分约 +1.25pp——在 N 端口并发和单模型约束下，它是当前投入产出比最高、最可证伪的头号押注；C74 OSR 作为其共享物体集合输入值得同步推进，C72 WCG 仅在白盒 WAM 基座上条件启用，绝不成为换基座的理由。**
<!-- ARTIFACT:END -->
