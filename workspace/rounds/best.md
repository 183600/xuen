<!-- IDEA:START -->
# 想法区 · UniBot 世界挑战赛（灵感词：实时推理 / 物体泛化 / 激光雷达）

> 灵感驱动研究循环 · 状态文件第 9 轮（承接 I-15；本次调用提示称第 1 轮）· 目标赛事：Unitree UniBot World Challenge（G1 人形，32 项桌面任务，五类泛化，单模型通才，远程 API）· 检索日期 2026-12-19
> 轮次说明：保留 I-12~I-15 的「多任务 VLA、语言条件、失败闭环、属性先验、安全约束」；**修剪掉与标准 API 不兼容的 1 kHz 力矩环、τ_ext 滑移检测、阻抗/力控、云端 Safety Judge、在线权重更新**；本轮收敛为 **I-16 GRIP-VLA**（Geometry-aware · Retrieval-augmented · Instant Policy）。一句话：在「只能返回位置目标动作块、观测无 LiDAR/深度/力矩」的接口下，胜负手不是更大的 VLA，而是**把双目变成几何、把 32k 演示变成可检索先验、把动作块推理变成可预测的实时系统**。

## 1. 本轮检索核实（先事实，后推断）

已核实为宇树科技「UniBot 世界挑战赛」，不是其他同名 UniBot。关键事实如下（来源见 §9，检索日期均为 2026-12-19）：

| 事实 | 数据 | 来源 |
|---|---|---|
| 榜首 | MolmoAct/DexHacker，平均成功率 29.7%，步骤分 39.0 | [S3] |
| 第二 / 第三 | WALLOSS 28.5% / 38.9；DreamZero 27.9% / 37.9 | [S3] |
| 任务 | 32 项桌面抓取/放置/双手协调；32,000 演示；169 小时 | [S2][S6] |
| 五类泛化 | 位置变化、干扰物、桌面背景、未见物品、人为干扰 | [S18] |
| 接口 | 观测 = 4×RGB + 双臂关节/EE + 夹爪 + 下身 + 语言；动作 = 位置目标（joint 或 ee）+ 夹爪 + pivot；动作块 T_a；token；N 个连续端口 | [S5] |
| 延迟 | 评测记录每步时延与波动，可能随成绩展示；要求平滑稳定 | [S5] |
| 数据 | 每任务约 970–1530 episodes；30 fps；640×480；头部双目已校正；腕部彩色 | [S6][S7] |
| 头部双目标定 | baseline≈58.25 mm，f≈282 px，已 rectified | [S7] |
| G1 物理 LiDAR | Livox Mid-360，10 Hz，200k pts/s；**但不在 API 观测目录** | [S8][S5] |
| 头部模型 | MolmoAct2：7B 级 VLA，flow-matching action expert，depth tokens；180 ms / 790 ms（H100） | [S9][S10] |
| 第二模型 | WALL-OSS-0.5：Qwen2.5-VL-3B + MoT，4B+，1 s 动作 horizon | [S11] |
| 第三模型 | DreamZero：14B world action model，7 Hz 闭环 | [S12] |

**三条硬约束（本轮所有设计的边界）**

1. **动作是位置目标，不是力矩/阻抗**：API 只接受关节目标或 EE 位姿目标 + 夹爪 + pivot；没有 torque、impedance、force 通道。I-15 的 1 kHz 力矩环与 τ_ext 滑移检测无法通过标准接口实现。
2. **观测没有 LiDAR/深度/力矩**：只有 4 路 RGB、关节/EE、夹爪、下身、语言。物理 LiDAR 存在但未被评测器下发；不能依赖它。
3. **动作块是开环承诺**：`action_chunk_size` 固定；评测器执行完一个 chunk 才再次调用 `get_action`（[S5]）。策略不能在 chunk 内重规划；只能通过 chunk 长度、边界连续性和推理时延来间接控制反应性。

> 这三条把问题从「训练一个更强的 VLA」改写为「在开环动作块 + 无几何观测 + 时延被记录」的约束下，做**几何、记忆与调度**的系统级优化。

**检索限制说明**：飞书参赛手册在未登录/EdgeOne 拦截下不可读；本轮的规则判断以官方提交仓库 README [S5]、官网 [S1–S4]、HF 数据集元信息 [S6–S7] 和公开报道 [S18] 为准。账号开通后需复核：每任务 trial 数、五类泛化的具体注入方式、动作块执行频率、是否允许训练集检索。

## 2. 灵感词解构

### 2.1 实时推理：不是「跑得快」，而是「时延可预测 + 块边界连续」

- 评测器逐步调用 `get_action` 并记录时延与波动 [S5]。真正伤害成绩的不是平均时延，而是**长尾时延**：一次 1 s 的停顿会让机器人停在接触状态，导致滑移、掉落或步骤分损失。
- 动作块是开环的：chunk 内不能重规划。因此「实时」拆成三个可优化量：
  1. **推理时延分布**：p50/p95/p99，而不是均值；
  2. **chunk 时长与推理时延的比值**：`T_a / 30 Hz` 应覆盖 p99 推理 + 网络 RTT，否则每个 chunk 之间都有可见停顿；
  3. **块边界连续性**：位置、速度、加速度不能跳变；否则评测器会看到「规律性异常」的动作，既伤成功率也伤可信度 [S5]。
- MolmoAct2 论文明确承认：固定 horizon 的 action chunk 是开环执行，chunk 之间没有连续性约束，也无法在 chunk 内对扰动/接触事件做出反应 [S10]。这正是本轮的切入点：**不改接口，只改 chunk 的生成与调度**。

### 2.2 物体泛化：不是「更多数据」，而是「把物体从全局场景里解耦」

- 五类泛化里，位置/背景/干扰物可以通过**物体中心化**（object-centric）显著降维；未见物品则需要**形状/材质/功能相似性**，而不是记住训练集里的具体实例。
- 32k 演示是一个被低估的资产：同一任务有近千条轨迹，测试时的「新物体」往往在训练集中有形状/材质近邻。**检索式先验**（retrieval-augmented policy）可以把这些近邻直接变成动作候选，而不需要更新权重；DARP、Retrieval-VLA、RAAG 都报告了训练-free 或半参数化的泛化增益 [S16][S17]。
- 物体中心化 + 相对动作 + 度量几何，三者组合可以把「全局位置/背景」从策略输入中几乎消除；剩下的是抓取点、接触模态和长程阶段，这些交给 VLA 与进度 critic。

### 2.3 激光雷达：物理 LiDAR 不可用，但「LiDAR 式几何」可用

- G1 头部有 Livox Mid-360（10 Hz，200k pts/s）[S8]，但提交 API 的观测目录没有 LiDAR/depth key [S5]。任何依赖物理 LiDAR 的方案在标准评测中不可实现。
- 合规的替代是**双目伪 LiDAR（stereo pseudo-LiDAR）**：数据集头部双目已 rectified，`meta/info.json` 直接给出左右相机内参、畸变、R 和 baseline（T≈[-58.25, -0.17, 0.58] mm）[S7]。用 Fast-FoundationStereo / StereoViT 之类的实时立体匹配，把 320×240 或 480×640 的双目转成度量点云，再做桌面平面、物体包围盒、抓取点与 BEV 高度图。
- 这不是「为了用 LiDAR 而用 LiDAR」，而是补上 RGB VLA 最缺的**尺度、遮挡、透明/反光物体表面**。StereoViT 在透明物体抓取上报告了明显增益 [S14]；Fast-FoundationStereo 把 zero-shot 立体匹配做到实时 [S13]。
- 若未来 API 增加 LiDAR/depth key，几何分支可用同一接口接入；当前版本不依赖它。

## 3. I-15 修剪清单（本轮最重要的“减法”）

| I-15 组件 | 本轮处置 | 原因 |
|---|---|---|
| 1 kHz 力矩环 / τ̂_ext / 阻抗 / 力限 | **删除** | API 只接受位置目标；观测无关节力矩/速度，无法闭环力矩 |
| 1 kHz 滑移检测 + 10 ms 模态切换 | **替换** | 只能在 chunk 边界（约 3–10 Hz）用腕部 RGB、夹爪开度、EE 跟踪误差做“视觉-本体滑移监测”；chunk 内无法反应 |
| poke/lift 属性探测、力映射 | **删除** | 没有力控/触觉；改为双目几何 + VLM 材质先验 + 检索近邻 |
| 云端 LLM 规划器 + Safety Judge + ESRG | **裁剪为本地动作合理性过滤器** | 云端依赖增加时延与故障面；评测是桌面任务，本地规则（工作空间、关节限位、速度/加速度、人接近暂停）足够 |
| 评测期间在线权重更新 | **删除** | 公平性与可复现性风险；改为 episode 级检索记忆与标定，不更新权重 |
| 多任务 VLA、语言条件、失败恢复、双手协调、安全约束 | **保留** | 仍是得分主体；本轮在其外围加几何、检索、调度 |

> 结论：I-15 的“接触模态灵巧原语”在无触觉、无扭矩、开环 chunk 的接口下大部分不可落地。本轮不继续加复杂度，而是把资源集中到**可观测、可验证、可回退**的三件事：几何、检索、时延。

## 4. 榜单头部方案与瓶颈（为什么榜首也 <30%）

| 排名/模型 | 已知做法 | 可能瓶颈 | 本轮对应 |
|---|---|---|---|
| 1 MolmoAct/DexHacker 29.7% | MolmoAct2 系：VLM + flow-matching action expert；可选 depth tokens；强语义/指令跟随 | 开环 chunk 无块内反应；depth token 是学习式、非度量；chunk 边界不连续；7B 级时延 | TIME + GEO + RET |
| 2 WALLOSS 28.5% | WALL-OSS-0.5：Qwen2.5-VL-3B + MoT，离散动作 token 做梯度桥，连续 flow 做部署；1 s horizon | 细粒度双手/变形物体弱（论文自报 Pencil Case Packing 18.5%）；长 horizon 开环 | BIM + RET + SCORE |
| 3 DreamZero 27.9% | 14B 视频世界模型 + IDM，7 Hz 闭环；零样本新任务/新物体强 | 14B/7 Hz 时延重；视频预测错误会忠实执行；算力门槛高 | 不追 14B 在线；只用其思想做离线增强（P2） |
| 4–8 | VLAGO / DM / RoboReasoner / GigaBrain / GR00T N1.5 | 多为 RGB VLA + 多任务微调；几何与检索利用不足 | GRIP 组合 |

**共性瓶颈（从 runs 页与论文推断）**

- 单任务成功率多在 20–30%：`Disconnect Ethernet 21.3%`、`Organize Pencil Case 24.9%`、`Fruit Sorting 25.9%`、`Paper Cup Stacking 25.9%` [S4]。说明失败不是“完全不会”，而是**长程任务的后半段、接触密集段、未见物体段**掉点。
- 成功率与步骤分差约 9 分（29.7 vs 39.0）：大量 episode 有部分进展但未完成。**步骤分导向的进度选择与恢复**可能比单纯提高成功率更划算。
- 头部模型都是 RGB 输入；没有一支公开方案把头部双目的**度量几何**与**训练集检索**作为一等公民。这是本轮最清晰的差异化空间。

## 5. 候选创新点清单（含动机/差异/可行性/资源/步骤/风险）

> 清单是持续迭代的：P0 本轮必须做；P1 视时间；P2 只保留设计，不投入。每个点都必须有“关闭开关”，关闭后回退到基础 VLA。

### P0-1 GEO：双目伪 LiDAR 几何状态

- **动机**：RGB VLA 对尺度、遮挡、透明/反光物体、背景变化敏感；物理 LiDAR 不在 API。
- **与现有方案差异**：头部模型用 RGB 或学习式 depth token；本方案用已标定双目 + 实时立体匹配得到**度量点云**，输出桌面平面、物体包围盒/朝向、抓取点、BEV 高度图，作为低维几何状态（32–64 维）注入策略；不改评测接口。
- **可行性**：数据集直接给出 rectified 双目标定 [S7]；Fast-FoundationStereo / StereoViT 实时 [S13][S14]；320×240 立体匹配约 20–40 ms；几何状态可先以 MLP 注入，不改 VLA 主体。
- **所需资源**：1×L40S；立体模型约 2 GB；1–2 人日集成；无需新数据。
- **落地步骤**：① 用样例帧验证 `cam_left_high/right_high` 与 `head_stereo_left/right` 的映射与标定；② 立体匹配 + 置信度；③ RANSAC 桌面平面 + 欧氏聚类；④ 计算物体中心/尺度/朝向/抓取点；⑤ 以 dropout 方式拼进 proprio；⑥ 离线/真机消融。
- **风险**：透明/反光/无纹理表面立体失败；相机映射不符；1 m 处深度误差约 3–6 cm。缓解：置信度融合、单目深度补洞、腕部 RGB、低置信回退 RGB-only。

### P0-2 RET：检索式动作先验

- **动机**：32k 演示中存在大量相似任务/物体/布局；测试时未见物体往往有形状/材质近邻；头部 VLA 不在推理时复用训练数据。
- **与现有方案差异**：半参数化记忆：DINOv2/几何描述子 + 任务 ID 检索 top-k 关键帧，按当前 EE/物体位姿做刚性 warping，得到候选动作块；不更新权重，不依赖测试集。
- **可行性**：DARP / Retrieval-VLA / RAAG 已证明检索先验的增益 [S16][S17]；每任务约 60k 关键帧（每 10 帧取 1），FAISS IVF-PQ 查询 5–10 ms；数据公开可索引。
- **所需资源**：1–2 GB 索引内存；1 张 GPU 做描述子（可离线）；2–3 人日；无需新数据。
- **落地步骤**：① 关键帧采样与描述子（头部 RGB + 腕部 RGB + 几何 + 任务）；② 每任务建 FAISS 索引；③ 查询 top-k；④ 用 EE/物体位姿刚性对齐并 warp 未来轨迹；⑤ 作为候选动作或策略输入；⑥ 置信度阈值与回退；⑦ 离线评估检索召回/对齐误差。
- **风险**：物体大角度旋转/尺度变化导致 warping 失真；检索到错误阶段；测试分布漂移。缓解：top-k、S-DTW 时序对齐、置信度、progress critic、低置信回退 VLA。

### P0-3 TIME：时延感知的 anytime 动作块 + 边界连续

- **动机**：评测记录时延与波动；开环 chunk 之间会停顿/跳变；头部 MolmoAct2 明确承认无块内反应、无边界连续性 [S10]。
- **与现有方案差异**：① 用 1/2/4/8 步 flow 的 anytime 采样，按当前时延预算和置信度选步数；② 用“上一块尾部”条件化 + 连续性损失 + 流热启动，降低块边界跳变；③ 固定 T_a 由 p99 时延反推，而不是拍脑袋；④ 动作后处理限速/限加速度/限工作空间。
- **可行性**：flow matching 天然支持变步数；CUDA Graphs/FP8/INT8 可进一步降时延 [S10][S15]；WALL-OSS/MolmoAct2 权重开放；主要是工程与训练损失改动。
- **所需资源**：1×L40S；1–2 周；无需新数据。
- **落地步骤**：① 在目标 GPU 上 profile 各步数 p50/p95/p99；② 选 T_a（如 8/12/16）；③ 加边界连续性损失与上一块尾部条件；④ 实现时延 governor（滞回，避免抖动）；⑤ 本地 stub 压测 N 端口并发；⑥ 消融步数与 T_a。
- **风险**：少步数降质；governor 抖动；边界仍跳。缓解：置信度门控、滞回、4 步兜底、动作投影/限速。

### P0-4 OBJ：物体中心化 + 相对动作

- **动机**：位置/背景泛化；绝对动作把全局位姿纠缠进策略。
- **与现有方案差异**：以目标物体为原点构造局部坐标系，把点云/EE/动作变换到物体系；动作改为相对 EE 位移 + 6D 旋转 + 夹爪增量；可选“虚拟物体中心相机”裁剪。
- **可行性**：数据集有 EE 位姿与双目；物体系可由点云聚类/PCA 估计；相对动作转换是离线预处理；不需要新标签。
- **所需资源**：1–2 人日；无额外算力。
- **落地步骤**：① 离线把绝对动作转相对；② 估计物体系；③ 变换输入/输出；④ 训练与消融；⑤ 估计失败时回退全局系。
- **风险**：物体位姿估计误差；中心化丢失场景上下文。缓解：保留全局视图、物体系仅作辅助、dropout。

### P1-1 SCORE：进度 critic + best-of-N 动作选择

- **动机**：步骤分奖励部分进展；头部模型通常只采样一个 chunk；多采样 + 进度选择可能同时提高成功率与步骤分。
- **与现有方案差异**：小 critic 预测候选动作块的归一化进度；候选 = 检索先验 + N 个策略采样；选进度最大且安全的块；失败时触发恢复而不是 abort。
- **可行性**：用演示的帧索引/阶段标注做弱监督；critic 很小；N=2–4 的动作专家可批处理；增加约 10–20 ms。
- **所需资源**：1×L40S；1 周；无需新机器人数据。
- **落地步骤**：① 定义进度标签（帧索引/阶段/评分点）；② 训练 critic（回归 + 排序）；③ 候选生成；④ 选择与阈值；⑤ 校准；⑥ 消融 N。
- **风险**：critic 偏差；进度非单调（折叠/双手）；时延。缓解：小 N、置信度、与策略先验加权、失败回退。

### P1-2 BIM：双手阶段/角色预测

- **动机**：双手任务（Pencil Case、Fold Towel、Syringe、Unlock）是头部模型的弱项；WALL-OSS 自报 Pencil Case Packing 18.5% [S11]。
- **与现有方案差异**：显式预测“当前阶段/主动臂/角色（主/从/交接）”，并把双夹爪相对位姿作为特征；头部模型多为隐式。
- **可行性**：数据有双臂动作与语言；阶段可由任务名/子目标弱标注；小头即可。
- **所需资源**：1 周；无需新数据。
- **落地步骤**：① 阶段标注；② 训练阶段/角色头；③ 条件化策略；④ 消融。
- **风险**：阶段标签噪声；过拟合。缓解：弱监督、语言条件、dropout。

### P1-3 HUM：人接近暂停/退让

- **动机**：五类泛化中的人为干扰；安全与步骤分。
- **与现有方案差异**：轻量人检测（开放词汇检测/运动）触发暂停或退让 chunk；不是云端安全审查。
- **可行性**：5–10 Hz 检测；规则简单；可关闭。
- **所需资源**：1 周；CPU/GPU 均可。
- **落地步骤**：① 检测人手/人臂进入工作空间；② 定义暂停/退让；③ 恢复条件；④ 真机测试。
- **风险**：误检导致时间损失；漏检。缓解：滞回、距离阈值、只在接近时触发。

### P2-1 SCAN：借腰部 pivot 的主动双目扫描

- **动机**：LiDAR 式主动感知；解决透明/遮挡物体的几何不确定。
- **差异**：小角度腰部旋转获得视差，融合 TSDF；头部模型没有主动扫描。
- **可行性**：`action.pivot` 含下身/腰部目标，但语义与时序需验证；时间成本高。
- **资源**：2 周；真机调试。
- **步骤**：① 验证 pivot 语义；② 设计扫描轨迹；③ TSDF 融合；④ 低置信触发。
- **风险**：耗时、扰动、控制限制；本轮不投入。

### P2-2 WM：世界模型离线蒸馏/视频增强

- **动机**：DreamZero 证明视频世界模型的零样本泛化 [S12]，但 14B/7 Hz 不适合本接口。
- **差异**：只做离线教师：生成想象未来/动作伪标签，蒸馏进 4B 策略或做数据增强；不在线跑视频模型。
- **可行性**：算力门槛高；2–4 周；收益不确定。
- **资源**：8×H100；视频模型。
- **步骤**：① 生成；② 蒸馏/辅助损失；③ 评估。
- **风险**：算力、视频错误、sim-to-real；本轮只保留设计。

## 6. 为什么是 GRIP-VLA（组合逻辑，而不是单点堆叠）

1. **GEO 让 RET 更准**：物体中心/尺度/朝向是检索描述子的一部分；几何把“看起来像”变成“形状/位姿也对得上”。
2. **RET 让 GEO 更稳**：透明/反光物体立体失败时，检索近邻仍能提供抓取先验；两者互补。
3. **TIME 让 GEO+RET 可用**：几何与检索都加时延；anytime flow + 固定 T_a 反推 + 边界连续，把总时延压进 chunk 预算。
4. **SCORE 让前三者转化为步骤分**：候选选择直接优化“进度”，而不是只优化动作似然；失败时恢复而非 abort。
5. **BIM/HUM 是任务特化的补丁**：双手与人为干扰是五类泛化中的明确短板，用小头/规则补，不污染主架构。

一句话：**GEO 提供“在哪里”，RET 提供“以前怎么做”，TIME 保证“现在来得及”，SCORE 决定“做哪一块”。**

## 7. 形式化草图

- 接口约束：`a_t = π(o_t, l; θ) ∈ R^{T_a × d}`，其中 `a_t` 是位置目标（EE 或 joint），不含力矩；评测器执行完整 chunk 后再调用。
- 时延预算：`T_a / 30 ≥ p99(τ_infer) + RTT + margin`；目标 `p99(τ_infer) ≤ 0.5 · T_a / 30`，保证 duty cycle ≥ 2/3。
- 双目深度：`Z = f_x B / d`；深度标准差近似 `σ_Z ≈ Z² σ_d / (f_x B)`。在 B=58.25 mm、f_x≈282 px、Z=0.6 m、σ_d=0.5 px 时，σ_Z≈2.2 cm；Z=1.0 m 时≈6.1 cm。
- 检索：`R = top-k sim(φ(o_t), φ(d_i))`；对每个近邻估计刚性变换 `T_i`，warp 未来 EE 轨迹 `τ_i' = T_i ⊙ τ_i`；候选集 `C = {τ_i'} ∪ {π(o_t) samples}`。
- 进度选择：`a* = argmax_{a ∈ C} [V(o_t, a) + λ · conf(a)]`，`V` 为进度 critic；`conf` 为检索/策略置信度。
- 边界连续：`L_cont = ||a_{t+1,0} − a_{t,T_a−1}||² + λ_v ||(a_{t+1,0}−a_{t+1,1}) − (a_{t,T_a−1}−a_{t,T_a−2})||²`；推理时对首动作做速度/加速度投影。
- 物体中心化：`x_obj = T_obj^{-1} x_base`；动作在物体系表示为相对位移 + 6D 旋转；回传前再变回 base。

## 8. 本轮最大风险

**最大的风险不是某个模块不 work，而是“GEO+RET+TIME+SCORE 一起上”导致系统复杂度、时延与调试成本失控，最后还不如一个调好的基础 VLA。** 对策：

- 每个模块独立开关，按“基础 VLA → +GEO → +RET → +TIME → +SCORE”的顺序做消融；任一模块边际增益 < 1 pp 就砍掉。
- 先做“低维几何状态 + 候选检索 + 固定 T_a”最小闭环，不做大改 VLA 架构；几何 token 交叉注意力是 P1。
- 所有模块都有低置信回退：几何失败回 RGB，检索失败回策略，时延超预算回少步数，critic 不确定回策略。
- 先验证 `cam_left_high/right_high` 是否就是标定双目；如果不是，GEO 降级为单目深度/腕部，不阻塞整体。

## 9. 来源与检索日期（均为 2026-12-19）

- [S1] UniBot World Challenge 官网首页，https://unibot.unitree.com/
- [S2] Challenges 任务集，https://unibot.unitree.com/challenges.html
- [S3] Leaderboard 排行榜，https://unibot.unitree.com/leaderboard.html
- [S4] Runs 运行记录，https://unibot.unitree.com/runs.html
- [S5] 官方提交模板 README（接口/动作/端口/时延），https://github.com/unitreerobotics/unibot_submission
- [S6] HF 数据集合集，https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
- [S7] HF 数据集元信息（相机标定/特征/动作），https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/blob/main/meta/info.json
- [S8] Unitree G1 LiDAR 文档（Mid-360，10 Hz），https://support.unitree.com/home/en/G1_developer/lidar_Instructions
- [S9] MolmoAct2 官方博客（180/790 ms），https://allenai.org/blog/molmoact2
- [S10] MolmoAct2 论文（flow matching、开环 chunk、无块内重规划），https://arxiv.org/html/2605.02881v2
- [S11] WALL-OSS-0.5 技术报告（4B、MoT、1 s horizon、Pencil Case 18.5%），https://arxiv.org/abs/2605.30877
- [S12] DreamZero（14B WAM、7 Hz、零样本），https://arxiv.org/abs/2602.15922
- [S13] Fast-FoundationStereo（实时 zero-shot 立体），https://openaccess.thecvf.com/content/CVPR2026/papers/Wen_Fast-FoundationStereo_Real-Time_Zero-Shot_Stereo_Matching_CVPR_2026_paper.pdf
- [S14] StereoViT（立体特征用于机器人操作，透明物体抓取增益），https://arxiv.org/abs/2612.07985
- [S15] VLA-HWBench（动作生成策略比模型大小更影响时延），https://arxiv.org/abs/2610.34717
- [S16] DARP（检索式模仿学习），https://proceedings.iclr.cc/paper_files/paper/2026/hash/8c2ecd140ebe227a531edc9a0c3b69d4-Abstract-Conference.html
- [S17] Retrieval-VLA（训练-free 检索增强 VLA），https://openaccess.thecvf.com/content/CVPR2026F/papers/Zhang_Retrieval-VLA_Training-Free_In-Context_Adaptation_for_Vision-Language-Action_Models_CVPRF_2026_paper.pdf
- [S18] 凤凰网赛事报道（32 任务/五类泛化/169 小时），https://tech.ifeng.com/c/8ueO0H1KMK7
- [S19] 任务清单详情页（32 项任务名），https://unibot.unitree.com/details.html?model=GR00T+N1.5&user=Humanoid+Dynamics
- [S20] 早期数据规模观察（2026-08-18 称部分任务仅 44–341 episodes；当前 HF 元信息已扩至约 1k/task，故以 [S7] 为准），https://www.linkedin.com/posts/leo-mrl_unitree-unitreerobotics-has-officially-start-activity-7495465349350420480-aIaz

> 注：飞书参赛手册（中文/英文）在本次检索中被登录/EdgeOne 拦截，未能读取；上述规则以官方仓库与官网为准，待账号开通后复核 trial 数、泛化注入方式和动作块执行频率。

## 10. 本轮一句话押注

**当前最值得押注的是：用头部双目做度量几何 + 用 32k 演示做检索先验，再以时延感知的动作块调度把两者压进开环 API——这是在不改评测协议的前提下，最可能把榜首从 29.7% 推向 33–35% 的系统级组合。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · UniBot 世界挑战赛 · I-16 GRIP-VLA 完整设计 · 第 9 轮（2026-12-19）

> 目标赛事：Unitree UniBot World Challenge（G1 人形，32 项桌面操作，五类泛化，单模型通才，远程 API）· 本轮灵感词：**实时推理 / 物体泛化 / 激光雷达** · 检索日期：**2026-12-19**
> 继承关系：I-16 建立在 I-12~I-15 的多任务 VLA、语言条件、失败闭环、属性先验与安全约束之上；**删除与标准 API 不兼容的 1 kHz 力矩环、τ_ext 滑移检测、阻抗/力控、云端 Safety Judge、在线权重更新**；新增 **GEO（双目伪 LiDAR 几何）· RET（检索式动作先验）· TIME（时延感知 anytime 动作块）· OBJ（物体中心化 + 相对动作）· SCORE（进度 critic）· BIM（双手阶段）· HUM（人接近暂停）**。所有模块可独立开关，任一失效回退基础 VLA。

## 0. 结论先行

1. **本轮主张**：在 32k 演示上微调一个强基础 VLA（MolmoAct2-7B 或 WALL-OSS-0.5-4B），外围加 **GEO + RET + TIME + OBJ** 四个 P0 模块，再用 **SCORE** 做进度选择；目标平均成功率 **29.7% → 33–35%**，步骤分 **39.0 → 42–44**；未见物体子集 **+5 pp**，双手/接触密集子集 **+3 pp**。
2. **为什么不是更大的模型**：榜首已是 7B 级 MolmoAct2，继续堆参数受时延与开环 chunk 限制；真正的空白是**度量几何、训练集复用、块边界连续性、步骤分导向选择**。
3. **本轮 P0**：GEO（低维几何状态）+ RET（候选轨迹）+ TIME（固定 T_a 反推 + 边界连续 + anytime flow）+ OBJ（相对动作）；**P1**：SCORE、BIM、HUM；**P2**：主动双目扫描、世界模型离线蒸馏、多端口连续批处理。
4. **合规性**：只使用 API 提供的 4 路 RGB + 本体 + 语言；不依赖物理 LiDAR、深度、力矩；不更新测试权重；不使用测试集；所有动作是位置目标。

## 1. 已核实事实与硬约束

### 1.1 赛事与数据

| 项 | 事实 | 来源 |
|---|---|---|
| 榜首 | MolmoAct/DexHacker 29.7% / 39.0 | [S3] |
| 第 2/3 | WALLOSS 28.5% / 38.9；DreamZero 27.9% / 37.9 | [S3] |
| 任务 | 32 项桌面抓取/放置/双手协调；32,000 演示；169 h | [S2][S6] |
| 五类泛化 | 位置、干扰物、背景、未见物品、人为干扰 | [S18] |
| 数据规模 | 每任务约 970–1530 episodes；30 fps；640×480；AV1 | [S6][S7] |
| 相机 | 头部双目 rectified；腕部彩色；头部 baseline≈58.25 mm，f≈282 px | [S7] |
| 许可 | Apache-2.0 | [S6][S7] |
| 物理 LiDAR | G1 头部 Livox Mid-360，10 Hz，200k pts/s | [S8] |
| API 观测 | 4×RGB + 双臂关节/EE + 夹爪 + 下身 + 语言；**无 LiDAR/深度/力矩** | [S5] |
| API 动作 | joint 或 ee 位置目标 + 夹爪 + pivot；**无 torque/impedance/force** | [S5] |
| 动作块 | `action_chunk_size` 固定；执行完 chunk 再调用；token 每步校验 | [S5] |
| 延迟 | 每步时延与波动被记录，可能随成绩展示 | [S5] |
| 端口 | N 台机器人 → 8765..8765+N−1，状态隔离 | [S5] |

### 1.2 三条硬约束（设计边界）

1. **位置目标，不是力矩**：I-15 的 1 kHz 力矩环、τ̂_ext 滑移检测、阻抗/力限无法实现。滑移只能在 chunk 边界用视觉/本体近似检测。
2. **无几何观测**：物理 LiDAR 不在 API；唯一合规的度量几何来源是头部双目（已标定）+ 腕部 RGB。
3. **开环 chunk**：chunk 内不能重规划；反应性由 T_a、推理时延、边界连续性决定。评测器可能顺序执行整个 chunk，因此“块内闭环”不存在。

> 这三条决定了 I-16 的形态：**不是新的大模型，而是一个把基础 VLA 包起来的“几何 + 记忆 + 调度”系统。**

## 2. 榜单头部方案与瓶颈

| 模型 | 已知做法 | 瓶颈 | I-16 对应 |
|---|---|---|---|
| MolmoAct/DexHacker 29.7% | MolmoAct2 系：VLM + flow-matching action expert；depth tokens；强语义 | 开环 chunk；学习式 depth 非度量；块边界不连续；7B 时延 | TIME + GEO + RET |
| WALLOSS 28.5% | WALL-OSS-0.5：Qwen2.5-VL-3B + MoT，4B+；离散 token 梯度桥 + 连续 flow；1 s horizon | 细粒度双手/变形物体弱（Pencil Case 18.5%）；长 horizon 开环 | BIM + RET + SCORE |
| DreamZero 27.9% | 14B 视频世界模型 + IDM；7 Hz 闭环；零样本强 | 14B/7 Hz 时延；视频错误传播；算力门槛 | 不追在线 14B；离线蒸馏 P2 |
| 4–8 名 | 多任务 RGB VLA 微调 | 几何/检索/进度利用不足 | GRIP 组合 |

**从 runs 页看到的失败画像**（[S4]）：

- `Disconnect Ethernet 21.3%`：细插入、线缆柔性、视觉遮挡。
- `Organize Pencil Case 24.9%`：双手协调、细物体、容器约束。
- `Fruit Sorting 25.9%`：未见物体/干扰物/位置变化。
- `Paper Cup Stacking 25.9%`：堆叠精度、接触后稳定性。
- 成功率与步骤分差约 9 分：大量“部分完成但未成功”的 episode；**步骤分导向的进度选择/恢复**有独立价值。

## 3. I-15 修剪与 I-16 定位

| I-15 组件 | 处置 | 原因 |
|---|---|---|
| 1 kHz 力矩环 / τ̂_ext / 阻抗 / 力限 | 删除 | API 只接受位置目标；观测无扭矩/速度 |
| 1 kHz 滑移检测 / 10 ms 模态切换 | 替换为 chunk 级视觉-本体滑移监测 | 只能在 chunk 边界（3–10 Hz）观测；chunk 内不可反应 |
| poke/lift 属性探测、力映射 | 删除 | 无力控/触觉；改为双目几何 + VLM 材质先验 + 检索 |
| 云端 LLM 规划 + Safety Judge + ESRG | 裁剪为本地动作合理性过滤器 | 降低时延/故障面；桌面任务规则足够 |
| 评测期间在线权重更新 | 删除 | 公平性/可复现性风险；改为检索记忆与标定 |
| 多任务 VLA、语言、失败恢复、双手、安全 | 保留 | 得分主体 |

**I-16 定位**：基础 VLA 是“语义-动作先验”，GEO 是“度量几何”，RET 是“非参数记忆”，TIME 是“实时调度”，SCORE 是“步骤分选择”。四者互补，不互相替代。

## 4. GRIP-VLA 架构

### 4.1 总览

```text
观测 o_t = {4×RGB, arm joints/EE, grippers, lower body, language}
   │
   ├─ [GEO] 头部双目 → 立体匹配 → 度量点云 → 桌面平面/物体框/抓取点/BEV
   │        → 32–64 维几何状态 g_t（可选：几何 token 交叉注意力）
   │
   ├─ [OBJ] 目标物体系估计 → 点云/EE/动作变换到物体系；相对动作表示
   │
   ├─ [RET] 任务内 FAISS 检索 top-k 关键帧 → 刚性 warp 未来 EE 轨迹
   │        → 候选动作块 {τ_1',...,τ_k'}
   │
   ├─ [VLA] 基础策略 π_θ(o_t, g_t, l, prev_tail) → N 个候选动作块
   │        （MolmoAct2-7B 或 WALL-OSS-0.5-4B；LoRA + flow head）
   │
   ├─ [SCORE] 进度 critic V(o_t, a) → 选 argmax V + λ·conf
   │
   └─ [TIME] anytime flow（1/2/4/8 步）+ 边界连续 + 动作过滤
            → 返回 T_a×d 位置目标 + 夹爪 + pivot + token
```

### 4.2 时标

| 模块 | 频率 | 说明 |
|---|---|---|
| 动作执行 | 30 Hz（数据集一致） | 评测器逐步执行 chunk |
| VLA / 动作块 | 每 chunk 一次（约 2.5–7.5 Hz，取决于 T_a） | T_a=8→3.75 Hz；T_a=12→2.5 Hz |
| 立体几何 | 5–10 Hz | 可与 VLA 同帧；低置信时降频 |
| 检索 | 每 chunk 一次 | 5–10 ms |
| 进度 critic | 每 chunk 一次 | N=2–4 候选 |
| 动作过滤 | 每 chunk 一次 | <1 ms |
| 人检测 | 5–10 Hz | 可复用几何/检测器 |

### 4.3 控制空间选择

- **默认 `ee`**：检索 warp、物体中心化、相对动作都在 Cartesian 空间最自然；API 直接接受 EE 位姿目标，无需外部 IK。
- **`joint` 作为消融**：关节空间可能更精确、避免 IK 奇异，但检索 warp/物体系变换需要 IK，复杂度高。
- **决策规则**：先用 EE 跑通 P0；若细插入任务（Ethernet/Charger/Test Tubes）EE 精度不足，再训练 joint 版本或 EE+IK 残差。

## 5. 关键算法

### 5.1 GEO：双目伪 LiDAR

```python
class StereoGeometry:
    def __init__(self, K, B, stereo_model):
        self.K, self.B = K, B          # 来自 dataset meta/info.json
        self.model = stereo_model      # Fast-FoundationStereo / StereoViT-M

    def step(self, left_rgb, right_rgb):
        # 1) 立体匹配：输出左视图 disparity + confidence
        disp, conf = self.model(left_rgb, right_rgb)
        # 2) 度量深度：Z = f_x * B / d
        Z = self.K[0, 0] * self.B / np.maximum(disp, 1e-3)
        # 3) 反投影到相机系，再用头部外参转到 base
        P_cam = backproject(Z, self.K)
        P_base = self.T_head_base @ P_cam
        # 4) 桌面平面 RANSAC + 工作空间裁剪
        plane = ransac_plane(P_base, dist_thresh=0.01)
        P_ws = crop_above_plane(P_base, plane, margin=0.02)
        # 5) 物体聚类 + 几何描述
        clusters = euclidean_cluster(P_ws, tol=0.015, min_points=80)
        objects = []
        for c in clusters:
            center, extent, yaw = pca_obb(c)
            objects.append(ObjectGeo(center, extent, yaw, points=c))
        # 6) BEV 高度图（可选给几何 token）
        bev = height_map(P_ws, res=0.01, x_range=(-0.5, 0.5), y_range=(-0.5, 0.5))
        # 7) 低维几何状态：目标物 + 桌面 + 抓取点
        g = encode_geometry_state(objects, plane, bev)
        return g, objects, bev, conf
```

- **置信度融合**：`conf < 0.5` 时用单目深度（Depth Anything V2 Metric / UniDepth）按立体中位数缩放补洞；仍低置信则只用物体 2D 框 + 腕部 RGB。
- **抓取点**：对目标物点云跑轻量 6-DoF grasp detector（EconomicGrasp / AnyGrasp 的离线版），取 top-3 作为几何状态的一部分；VLA 可选用。
- **透明/反光**：立体可能失败；用腕部 RGB + 检索近邻 + 单目先验；不要强行用错误深度。
- **标定验证**：第一步必须确认 `cam_left_high/right_high` 与 `head_stereo_left/right` 的对应关系；若不对应，GEO 降级为单目/腕部，不阻塞。

### 5.2 RET：检索式动作先验

```python
class RetrievalPrior:
    def __init__(self, index_dir):
        self.index = {}   # task_id -> FAISS IVF-PQ
        self.meta = {}    # key -> {ee_pose, obj_frame, actions, images}

    def build(self, dataset):
        for episode in dataset:
            for t in range(0, len(episode), 10):      # 3 Hz 关键帧
                key = f"{episode.task_id}:{episode.episode_id}:{t}"
                desc = concat([
                    dino_cls(episode.head_left[t]),
                    dino_cls(episode.wrist_left[t]),
                    dino_cls(episode.wrist_right[t]),
                    geom_descriptor(episode.pointcloud[t]),
                    task_embedding(episode.task_id),
                ])
                self.index[episode.task_id].add(desc)
                self.meta[key] = {
                    "ee": episode.ee_pose[t],
                    "obj": episode.obj_frame[t],
                    "actions": episode.ee_actions[t:t+H],
                }

    def query(self, obs, task_id, k=5):
        q = concat([dino_cls(obs.head_left), dino_cls(obs.wrist_left),
                    dino_cls(obs.wrist_right), geom_descriptor(obs.pointcloud),
                    task_embedding(task_id)])
        keys, dists = self.index[task_id].search(q, k)
        candidates = []
        for key, dist in zip(keys, dists):
            m = self.meta[key]
            # 用当前 EE / 物体位姿估计刚性变换
            T = estimate_transform(m["ee"], obs.ee_pose)
            if obs.obj_frame is not None and m["obj"] is not None:
                T_obj = estimate_transform(m["obj"], obs.obj_frame)
                T = T_obj @ T
            warped = warp_ee_trajectory(m["actions"], T)
            candidates.append(Candidate(warped, conf=exp(-dist)))
        return candidates
```

- **索引规模**：每任务约 60k 关键帧；32 任务约 1.9M；IVF-PQ 后 1–2 GB。
- **warp**：默认用 EE 位姿刚性变换；有物体系时用物体系变换；尺度变化时按物体 extent 缩放平移，不缩放旋转。
- **候选使用**：① 作为 best-of-N 的候选；② 作为策略输入（未来 K 个 EE 路点）；③ 作为动作块初始化（flow warm-start）。P0 先用①，最简单、可回退。
- **置信度**：`conf = exp(-dist) * alignment_residual_score`；低于阈值不用检索。

### 5.3 TIME：时延感知 anytime 动作块 + 边界连续

```python
class AnytimeChunkPolicy:
    def __init__(self, vla, latency_budget_ms):
        self.vla = vla
        self.budget = latency_budget_ms
        self.prev_tail = None
        self.lat_ewma = None

    def act(self, obs, geo, retrieval):
        # 1) 先算视觉/几何/检索（可缓存）
        z = self.vla.encode(obs, geo)
        # 2) 1 步 flow 草案
        a1 = self.vla.flow(z, steps=1, prev_tail=self.prev_tail)
        # 3) 置信度：草案与 4 步的差异 / flow 方差
        if self.confident(a1):
            a = a1
            used_steps = 1
        else:
            a = self.vla.flow(z, steps=4, prev_tail=self.prev_tail)
            used_steps = 4
        # 4) 时延 governor：若 p99 超预算，降步数/降分辨率；否则可升 8 步
        self.lat_ewma = update(self.lat_ewma, measured_latency)
        # 5) 边界连续：首动作投影到上一块尾部的速度/加速度约束内
        if self.prev_tail is not None:
            a[0] = project_continuous(a[0], self.prev_tail)
        # 6) 动作过滤：限位/限速/限加速度/NaN/工作空间
        a = action_filter(a)
        self.prev_tail = a[-2:]
        return a, used_steps
```

- **T_a 选择**：先在目标 GPU 上 profile；`T_a = ceil(30 * (p99_latency + RTT + margin))`，再取 8/12/16 中较小者；目标 `p99 ≤ 0.5 * T_a / 30`。若 p99=150 ms、RTT=30 ms、margin=30 ms，则 `T_a ≥ 30*0.21=6.3`，取 8。
- **边界连续**：训练时加 `L_cont`；推理时对首动作做速度/加速度投影；flow 采样可从“上一块尾部 + 噪声”热启动（P1）。
- **anytime 置信度**：1 步与 4 步动作的 L2 差异、或 flow 速度方差；阈值用离线校准。
- **动作过滤**：关节限位/EE 工作空间、速度/加速度上限、NaN/Inf、夹爪范围、pivot 限幅；人接近时暂停/退让（HUM）。
- **不做**：不在 chunk 内假装闭环；不返回未来观测；不依赖异步预取（服务器看不到 chunk 内状态）。

### 5.4 SCORE：进度 critic + best-of-N

```python
class ProgressCritic:
    def __init__(self, vla_feat_dim):
        self.net = MLP(vla_feat_dim + action_dim + task_dim, 1)

    def score(self, z, a_chunk, task_id):
        return self.net(concat([z, encode_action(a_chunk), task_embedding(task_id)]))

def select_action(candidates, z, task_id, critic, lam=0.5):
    scored = [(critic.score(z, c.actions, task_id) + lam * c.conf, c)
              for c in candidates]
    best_score, best = max(scored, key=lambda x: x[0])
    if best_score < FAIL_THRESHOLD:
        return None          # 触发重新观察/恢复
    return best
```

- **标签**：成功 episode 的归一化帧索引；双手/折叠任务用阶段标注或 DTW 对齐到标准进度曲线；也可用挑战赛的步骤分评分点（若手册提供）。
- **损失**：回归 `MSE(V, p)` + 排序 `max(0, m - V(later) + V(earlier))`；对失败 episode 的进度做保守截断。
- **候选**：检索 top-k（1–2 个）+ 策略采样 N（2–4 个）；批处理动作专家；总增加约 10–20 ms。
- **恢复**：若 best_score 低于阈值或连续两个 chunk 进度不增，触发“后退/重观察/重抓”而不是 abort；具体恢复原语用基础策略或检索轨迹。

### 5.5 OBJ：物体中心化 + 相对动作

```python
def to_object_frame(points, ee_pose, obj_frame):
    T = obj_frame.inverse()
    return T @ points, T @ ee_pose

def relative_action(a_abs, ee_current):
    dp = a_abs[:3] - ee_current[:3]
    dR = rotation_6d(ee_current.R.T @ a_abs.R)
    dg = a_abs.gripper - ee_current.gripper
    return concat([dp, dR, dg])

def to_absolute(a_rel, ee_current):
    p = ee_current.p + a_rel[:3]
    R = ee_current.R @ rotation_from_6d(a_rel[3:9])
    g = ee_current.gripper + a_rel[9]
    return Pose(p, R, g)
```

- **物体系**：点云聚类 + PCA 得到中心/朝向；尺度用 extent 归一化；物体系估计失败时回退 base 系。
- **输入**：全局头部 RGB + 物体系几何状态 + 相对 EE 位姿 + 语言；保留全局视图，物体系只作辅助，避免丢失上下文。
- **输出**：相对动作，返回前转绝对 EE；夹爪增量转绝对开度。
- **消融**：绝对 vs 相对；base 系 vs 物体系；有无 canonical crop。

### 5.6 BIM：双手阶段/角色（P1）

```python
class BimanualPhaseHead:
    def __init__(self):
        self.phase = Linear(feat_dim, NUM_PHASES)      # approach/grasp/lift/handoff/place...
        self.active_arm = Linear(feat_dim, 2)          # left/right/both
        self.role = Linear(feat_dim, 3)                # leader/follower/independent
    def forward(self, z, lang):
        x = concat([z, lang_embed(lang)])
        return self.phase(x), self.active_arm(x), self.role(x)
```

- **特征**：双夹爪相对位姿（左到右的 6D 变换）、双臂 EE 速度、语言阶段词。
- **训练**：用任务名/子目标/动作统计弱标注阶段；阶段头辅助损失，不要求推理时完美。
- **使用**：阶段/角色作为 VLA 的额外条件；或用于候选筛选（例如 handoff 阶段优先双手候选）。

### 5.7 HUM：人接近暂停/退让（P1）

- 检测：开放词汇检测器（人手/人臂）或运动/肤色启发式；5–10 Hz。
- 规则：人进入工作空间安全盒 → 返回“暂停/后退”chunk；人离开 + 滞回 → 恢复。
- 与动作过滤合并：夹爪保持、EE 后退 5–10 cm、速度限幅；不依赖云端。

## 6. 数学与复杂度

### 6.1 双目深度误差

`Z = f_x B / d`，`σ_Z ≈ Z² σ_d / (f_x B)`。

- B=58.25 mm，f_x≈282 px，σ_d=0.5 px：
  - Z=0.4 m → σ_Z≈1.0 cm
  - Z=0.6 m → σ_Z≈2.2 cm
  - Z=1.0 m → σ_Z≈6.1 cm
- 结论：头部双目适合**全局抓取/避障/物体框**，不适合毫米级插入；细插入靠腕部 RGB + 相对动作 + 检索。

### 6.2 检索对齐误差

刚性变换 `T` 由对应点/位姿估计；warp 后轨迹误差上界近似 `||T̂ − T|| · ||τ|| + 估计噪声`。物体系对齐比全局 EE 对齐更稳；置信度用描述子距离 + 对齐残差。

### 6.3 时延预算

`T_a / 30 ≥ p99(τ_infer) + RTT + margin`；目标 `p99(τ_infer) ≤ 0.5 · T_a / 30`。

| 阶段 | 预算（L40S，4B，FP16/FP8） |
|---|---|
| 图像预处理 | 5–10 ms |
| VLA 视觉编码 | 30–60 ms |
| 立体匹配 320×240 | 20–40 ms |
| 点云/BEV/几何状态 | 5–10 ms |
| 检索 | 5–10 ms |
| 动作专家 flow（1/4 步） | 5–20 ms |
| critic（N=4） | 5–10 ms |
| **合计 p50** | **75–160 ms** |
| **目标 p99** | **≤ 200 ms** |
| T_a=8（267 ms）duty | ≥ 75% |

- 若 7B 模型 p99 > 200 ms：T_a=12/16，或 FP8/CUDA Graphs，或换 4B；不能靠“平均时延”自欺。

### 6.4 复杂度

| 模块 | 复杂度 | 延迟 | 资源 |
|---|---|---|---|
| 立体匹配 | O(HW·D) | 20–40 ms | 2 GB |
| 点云聚类/BEV | O(N log N) | 5–10 ms | CPU/GPU |
| 检索 | IVF-PQ O(√N) | 5–10 ms | 1–2 GB |
| VLA | O(L·d²) | 30–60 ms | 8–16 GB |
| flow 1/4 步 | O(k·d²) | 5–20 ms | 共享 |
| critic | O(d²) | <5 ms | <10 MB |
| 动作过滤 | O(T_a·d) | <1 ms | CPU |

## 7. 训练配方

### 7.1 基础模型

- **候选 A：WALL-OSS-0.5-4B**：Qwen2.5-VL-3B + MoT，4B+，1 s horizon，双手强；显存/时延友好。适合先跑通。
- **候选 B：MolmoAct2-7B**：榜首同系，语义/指令强，支持 depth tokens；时延高，需 FP8/CUDA Graphs。
- **策略**：两周 bake-off；用相同数据/动作表示/评估协议；选平均成功率与 p99 时延的 Pareto 最优点。GRIP 模块与骨干解耦。

### 7.2 数据与动作

- 32 任务、约 33k episodes、169 h；按 episode 划分训练/验证；构造**物体/背景/位置 holdout** 验证泛化（不是随机帧划分）。
- 动作：绝对 EE → 相对 EE + 6D 旋转 + 夹爪增量；离线转换；返回前转绝对。
- 语言：任务名 + 子目标 + LLM 复述（同义句/不同粒度）；提高未见指令鲁棒性。
- 采样：按任务平衡；长任务按 chunk 采样；对稀有阶段（插入、交接、折叠）过采样。

### 7.3 损失

```text
L = L_flow + λ_cont * L_cont + λ_geo * L_geo + λ_prog * L_prog + λ_phase * L_phase
```

- `L_flow`：flow matching（基础 VLA 原损失）。
- `L_cont`：块边界位置/速度/加速度连续。
- `L_geo`：几何辅助（深度/物体框/抓取点；可用立体自监督或伪标签）。
- `L_prog`：进度 critic 回归 + 排序（critic 单独训练，不反传到 VLA）。
- `L_phase`：双手阶段/角色（弱监督）。

### 7.4 训练阶段

1. **Stage 0（1 周）**：基础 VLA 在 32 任务上 LoRA 微调；跑通 API/本地 stub；profile 时延。
2. **Stage 1（1 周）**：GEO 几何状态 + OBJ 相对动作；冻结视觉编码器，只训 adapter/动作头。
3. **Stage 2（1 周）**：RET 索引 + 候选选择；不训练 VLA；离线评估检索召回/对齐。
4. **Stage 3（1 周）**：TIME 边界连续 + anytime flow；SCORE critic；BIM/HUM 可选。
5. **Stage 4**：官方单任务 debug → 全 32 任务；错误分析 → 回退/修剪。

### 7.5 算力估算

| 项 | 估算 |
|---|---|
| 数据存储 | 811 GB（原始）+ 预处理 1–2 TB |
| LoRA 微调 | 8×H100 3–5 天，或 4×L40S 1–2 周 |
| 立体模型 | 预训练权重，无需训练；推理 2 GB |
| 检索索引 | 离线 1–2 天；1–2 GB |
| 推理 | 1–3×L40S 48 GB；每副本 10–16 GB |
| 工程 | 3–4 周，2–3 人 |

## 8. 接口工程（提交必须过的关）

### 8.1 metadata

```python
METADATA = {
    "control_space": "ee",                 # 默认；joint 作为消融
    "obs_delta_indices": {
        "observation.language": [0],
        "observation.images.cam_left_high": [0],    # 双目必须同帧
        "observation.images.cam_right_high": [0],
        "observation.images.cam_left_wrist": [-4, -2, 0],
        "observation.images.cam_right_wrist": [-4, -2, 0],
        "observation.state.left_arm": [-4, -2, 0],
        "observation.state.right_arm": [-4, -2, 0],
        "observation.state.left_ee_pose_gripper_base": [-4, -2, 0],
        "observation.state.right_ee_pose_gripper_base": [-4, -2, 0],
        "observation.state.left_gripper": [-4, -2, 0],
        "observation.state.right_gripper": [-4, -2, 0],
        "observation.state.lower_body": [0],
    },
    "image_resize": {
        "observation.images.cam_left_high": [240, 320],
        "observation.images.cam_right_high": [240, 320],
        "observation.images.cam_left_wrist": [224, 224],
        "observation.images.cam_right_wrist": [224, 224],
    },
    "action_chunk_size": 8,                 # profile 后可在 8/12/16 中选
    "token": TOKEN,
}
```

- 双目必须**同一帧**，否则视差错误；不要给左右不同 offset。
- 头图 240×320 是带宽/时延折中；若几何精度不足，改 480×640 做消融（payload ×4）。
- 腕部 224×224 足够接触/外观；不要盲目 480×640。

### 8.2 get_action

```python
def get_action(self, obs):
    self._check_obs(obs)
    # 1) 几何（可缓存/降频）
    geo, objects, bev, conf = self.stereo.step(obs.left_high, obs.right_high)
    # 2) 物体中心化 + 相对状态
    obj_frame = self.estimate_obj_frame(objects, obs.language)
    rel_state = self.to_relative(obs, obj_frame)
    # 3) 检索候选
    ret_candidates = self.retrieval.query(obs, self.task_id, k=3)
    # 4) 策略候选（anytime flow）
    policy_candidates = self.vla.sample(obs, geo, rel_state, n=2)
    # 5) 进度选择
    chosen = self.critic.select(ret_candidates + policy_candidates, obs, geo)
    # 6) 边界连续 + 动作过滤
    chunk = self.continuity.project(chosen, self.prev_tail)
    chunk = self.action_filter(chunk, obs)
    # 7) 转绝对 EE + 组装
    out = self.to_api_action(chunk, obs)
    out["meta.token"] = self.token
    self.prev_tail = chunk[-2:]
    return out
```

- 所有 key 的形状/ dtype 必须精确：`(T_a, 6)`、`(T_a, 1)`、`(T_a, 7)`；`meta.token` 是字符串。
- `reset()` 清空：prev_tail、检索缓存、几何缓存、latency 统计、episode 状态；**端口间状态隔离**。
- 不要在 `get_action` 里做训练/写大文件/阻塞网络；所有重计算预热。

### 8.3 端口与并发

- N=3 时：3 个独立进程各加载一份 4B 模型（约 3×10 GB，L40S 48 GB 可容纳）最稳；或共享模型 + per-port KV cache + 连续批处理。
- 共享模型必须：请求队列有界、按到达顺序、per-port state 隔离、超时保护；不要让一个端口的长请求阻塞另一个。
- 预热：启动时跑 3–5 次 dummy 推理；避免第一次调用 1 s+。
- 监控：每步 latency、动作统计、NaN、边界跳变；写本地日志，不上传隐私数据。

### 8.4 延迟与可信度

- 评测器记录时延与波动 [S5]；**不要用随机延迟/随机动作**来“看起来自然”，会被统计规律识别。
- 动作必须平滑、无离群值；边界连续 + 动作过滤是“可信度”的一部分，不只是性能。
- 如果时延超预算：降 flow 步数、降分辨率、换 4B；不要返回形状错误或占位动作。

## 9. 实验设计

### 9.1 离线

| 实验 | 指标 | 通过线 |
|---|---|---|
| 双目几何 | 深度 RMSE / δ1.05（对 D435i/LiDAR 小样本或合成） | RMSE ≤ 3 cm @0.6 m；透明子集可降级 |
| 物体框/抓取点 | 框 IoU / 抓取点成功率（仿真） | IoU ≥ 0.7；抓取成功率 ≥ 80% |
| 检索 | top-5 召回 / 对齐残差 / warp 动作误差 | 召回 ≥ 70%；残差 ≤ 2 cm |
| 相对动作 | 离线动作误差 / 平滑度 | 不差于绝对动作；边界 jerk 降低 ≥ 30% |
| 进度 critic | 进度相关性 / 排序准确率 | Spearman ≥ 0.7；best-of-N 离线提升 ≥ 2 pp |
| 时延 | p50/p95/p99 / duty cycle | p99 ≤ 0.5·T_a/30 |

### 9.2 本地 stub

- 用 `example/run_server.py` + `run_client.py` 跑 1000 个 episode；检查 token、形状、dtype、NaN、动作范围。
- 模拟 N=3 并发；测 p99；检查端口状态隔离。
- 注入异常观测（黑图、缺帧、语言空）验证回退。

### 9.3 官方评测

1. **单任务 debug**（不计分）：选 4 个代表任务：`Unlock`（ articulated）、`Plug In Ethernet`（细插入）、`Fold Towel`（变形/双手）、`Fruit Sorting`（未见物体/干扰）。每个任务先跑 10–20 trial，验证管线与回退。
2. **全 32 任务计分**：先跑一次基线（基础 VLA），再跑 +GEO、+RET、+TIME、+SCORE；每次只加一个模块，记录平均成功率/步骤分/时延。
3. **五类泛化**：若官方不提供分轴结果，用单任务 debug 自建位置/背景/干扰/未见物体/人干扰的小规模测试。
4. **失败分析**：按任务族（抓放、铰接、变形、双手、细插入、透明）统计失败原因；决定下一轮修剪。

### 9.4 消融矩阵

| 变体 | 目的 |
|---|---|
| Base VLA | 基线 |
| +GEO | 几何是否有用；透明/遮挡子集 |
| +RET | 检索是否有用；未见物体/位置 |
| +TIME | 时延/边界；p99 与 jerk |
| +OBJ | 位置/背景泛化 |
| +SCORE | 步骤分/恢复 |
| +BIM | 双手任务 |
| +HUM | 人为干扰 |
| EE vs joint | 控制空间 |
| T_a=8/12/16 | 反应性 vs 吞吐 |
| 头图 240×320 vs 480×640 | 几何精度 vs 带宽 |
| 检索 k=1/3/5 | 召回 vs 噪声 |

### 9.5 成功标准

- 平均成功率 ≥ 33%（保守）/ ≥ 35%（进取）；步骤分 ≥ 42。
- 未见物体子集 +5 pp；双手/接触密集 +3 pp；人为干扰不下降。
- p99 推理 ≤ 0.5·T_a/30；动作异常率不高于基线。
- 任一模块边际增益 <1 pp → 砍掉；不要为了“架构完整”保留。

## 10. 资源与 4 周计划

### 10.1 资源

| 资源 | 需求 |
|---|---|
| GPU 训练 | 8×H100（LoRA）或 4×L40S（更慢） |
| GPU 推理 | 1–3×L40S 48 GB；每副本 10–16 GB |
| 存储 | 2–3 TB（数据 + 索引 + 日志） |
| 立体模型 | Fast-FoundationStereo / StereoViT 权重，约 2 GB |
| 检索索引 | 1–2 GB |
| 人力 | 2–3 人 × 4 周（感知/策略/工程） |
| 真机 | 官方 debug 时段；可选 100–200 条自采恢复数据 |

### 10.2 4 周计划

| 周 | 目标 | 交付 |
|---|---|---|
| W1 | API 合规 + 基线 + 标定验证 | 本地 stub 通过；基础 VLA 在 32 任务上微调；时延 profile；检索索引 v0 |
| W2 | GEO + RET + OBJ 集成 | 几何状态/候选轨迹；离线消融；单任务 debug 预约 |
| W3 | TIME + SCORE + BIM/HUM | 边界连续/anytime flow；critic；全 32 任务第一次计分 |
| W4 | 错误分析 + 修剪 + 最终跑 | 只保留有效模块；最终提交；报告 |

## 11. 风险与回退

| 风险 | 概率/影响 | 缓解 |
|---|---|---|
| 双目相机映射不符/标定漂移 | 中/高 | 第一步验证；单目/腕部降级；不阻塞 |
| 透明/反光物体立体失败 | 高/中 | 置信度融合、单目补洞、腕部 RGB、检索先验 |
| 检索 warp 在大旋转/尺度变化下失真 | 中/中 | top-k、物体系对齐、S-DTW、置信度、回退策略 |
| 几何/检索增加时延 | 中/高 | 5–10 Hz、缓存、小模型、anytime flow、T_a 反推 |
| 基础 VLA 过拟合 32 任务 | 高/高 | 物体/背景/位置 holdout、语言复述、LoRA、早停 |
| 双手阶段标签噪声 | 中/中 | 弱监督、语言条件、dropout |
| 多端口并发时延尖峰 | 中/高 | 3 副本、per-port 状态、队列上限、预热、压测 |
| 规则不允许检索/测试时适配 | 低/高 | 只用公开训练集；不更新权重；手册确认；可一键关闭 RET |
| 模块组合复杂、调试成本高 | 高/高 | 严格消融；每模块开关；边际 <1 pp 即砍 |

**最大风险**：GEO+RET+TIME+SCORE 一起上导致复杂度/时延失控，最后不如调好的基础 VLA。**回退顺序**：SCORE → BIM/HUM → RET → GEO → 基础 VLA；每一步都保留可提交版本。

## 12. 来源与检索日期（均为 2026-12-19）

- [S1] https://unibot.unitree.com/
- [S2] https://unibot.unitree.com/challenges.html
- [S3] https://unibot.unitree.com/leaderboard.html
- [S4] https://unibot.unitree.com/runs.html
- [S5] https://github.com/unitreerobotics/unibot_submission
- [S6] https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
- [S7] https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/blob/main/meta/info.json
- [S8] https://support.unitree.com/home/en/G1_developer/lidar_Instructions
- [S9] https://allenai.org/blog/molmoact2
- [S10] https://arxiv.org/html/2605.02881v2
- [S11] https://arxiv.org/abs/2605.30877
- [S12] https://arxiv.org/abs/2602.15922
- [S13] https://openaccess.thecvf.com/content/CVPR2026/papers/Wen_Fast-FoundationStereo_Real-Time_Zero-Shot_Stereo_Matching_CVPR_2026_paper.pdf
- [S14] https://arxiv.org/abs/2612.07985
- [S15] https://arxiv.org/abs/2610.34717
- [S16] https://proceedings.iclr.cc/paper_files/paper/2026/hash/8c2ecd140ebe227a531edc9a0c3b69d4-Abstract-Conference.html
- [S17] https://openaccess.thecvf.com/content/CVPR2026F/papers/Zhang_Retrieval-VLA_Training-Free_In-Context_Adaptation_for_Vision-Language-Action_Models_CVPRF_2026_paper.pdf
- [S18] https://tech.ifeng.com/c/8ueO0H1KMK7
- [S19] https://unibot.unitree.com/details.html?model=GR00T+N1.5&user=Humanoid+Dynamics
- [S20] https://www.linkedin.com/posts/leo-mrl_unitree-unitreerobotics-has-officially-start-activity-7495465349350420480-aIaz

> 注：飞书参赛手册在本次检索中被登录/EdgeOne 拦截，未读取；规则以官方仓库/官网/数据集元信息为准，账号开通后复核 trial 数、泛化注入方式、动作块执行频率、检索/测试时适配是否允许。

## 13. 本轮一句话押注

**当前最值得押注的是：头部双目度量几何 + 32k 演示检索先验 + 时延感知动作块调度；在不改评测协议的前提下，这是把榜首从 29.7% 推向 33–35% 的最现实系统级组合。**
<!-- ARTIFACT:END -->

