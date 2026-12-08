# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UniBot-V1 参赛创新研究（r4 · 第 4 轮）

**本轮灵感词**：步态规划 / 技术路线图 / 记忆检索
**一句话结论**：本轮先把上一轮的“想象中的赛事”剪掉，按真实接口重新落地；最值得做的不是再堆一个抽象控制器，而是把 32 任务示范变成**相位索引的可检索动作块记忆**，用进度/成功验证驱动重试，并用场景定向数据引擎与延迟感知部署托底。
**与上一轮的关系**：保留“单模型多任务 + 场景分层 + 数据飞轮 + 版本化回退”的骨架；删除无法在 observation→action API 内实现的 1kHz 关节环、CBF/JIC/SPAC、在线 bandit/UGS，以及没有官方来源的 F24–F30。不是推倒重来，而是把系统从“假设有底层控制权限和在线奖励”改成“只有图像/本体观测、固定 chunk、30Hz 串行执行、180s/10 trials”。

## 0. 本轮先做减法：哪些上一轮判断被真实接口推翻

| 上一轮组件 | 本轮判定 | 依据（检索 2026-12-08） |
|---|---|---|
| 1kHz 关节控制环、SPAC 仿真回放、CBF-QP、JIC 角色投影 | **删除** | 提交接口只有 `get_action(obs)` 返回 action chunk；策略进程不在 1kHz 关节环内，拿不到力矩/底层状态，也不能注入 CBF。规则与接口见 [unibot_submission README](https://github.com/unitreerobotics/unibot_submission) 与 [FAQ](https://scnhkkqlu12w.feishu.cn/wiki/ZkSmwLaWOiTc0hkcZ2Ichciinid)。 |
| 在线 Thompson 采样、UGS 发布管线、CDR 因果账本、MSR/MSF 声明博弈 | **删除/降级为离线模型选择** | 评测不向策略提供在线成功率或步骤分；`reset()` 在每个 episode 开始时调用，要求清空 per-episode state。在线 bandit/CUSUM/发布管线没有可观测的奖励流，且会引入不必要的状态与延迟。 |
| F24–F30：任务感知干预、事件相机模式、稳定性相位漂移、决策日志通道扩展 | **删除** | 官方规则/FAQ/接口中没有这些机制。FAQ 只说明五类泛化场景（含人为干扰）与 30Hz 执行，没有分级干预模型、事件相机或相位漂移审计。继续引用会把方案带偏。 |
| “场景本体 + 阶段后验 + 多角色软投影” | **保留思想，改成真实可做的相位模型** | 真实可用的是从示范中无监督切分“接近—抓取—抬起—搬运—放置—释放”等阶段；不需要仿真器，也不需要底层角色投影。 |
| 双臂协作 | **保留并升级为“操作步态”** | 32 任务里大量是双手/长程任务（ArrangePlates、FoldTowel、ZipUp、PackBag、ToolboxStorage、SyringeWaterTransfer 等）；双臂的接触时序是真实瓶颈。 |
| 单模型多任务、场景分层评估、数据飞轮、版本化回退 | **保留** | 与官方“单模型多任务 + 五类泛化 + 平均成功率/步骤分”一致；但“版本化”只用于离线 checkpoint/配置选择，不做在线进化。 |

**结论**：上一轮最大的问题不是“想法不够多”，而是把不存在的接口当成事实。本轮所有机制必须能回答三个问题：① 它只依赖 `obs` 和 `get_action` 吗？② 它在固定 `action_chunk_size`、30Hz 串行执行下能工作吗？③ 它能在 180s/10 trials 的评测里被验证吗？答不上来的，删。

## 1. 已核实事实（unless noted，检索日 2026-12-08）

| # | 事实 | 来源 |
|---|---|---|
| F1 | 赛事为 Unitree **UniBot World Challenge**，基于 G1 人形；32 项桌面抓取/放置/双手协调任务；官方页写 32,000 演示、169 小时；5 类泛化场景=位置变化、干扰物、桌面背景差异、未见物品、人为干扰；单模型多任务；平均成功率 + 平均步骤分。 | [官网](https://unibot.unitree.com/)、[Challenges](https://unibot.unitree.com/challenges.html)、[智造在线 2026-07-11](https://zhizaozx.cn/articles/2qv-unitree-unibot-physical-ai-world-challenge.html) |
| F2 | 榜单页仍显示“即将发布 Coming Soon”；`runs.html` 的搜索缓存可见 8 条运行记录，单任务最高为 Spirit-v1.5/VLAGO 的 **30.6% / 40.7**；DreamZero、DM0、MolmoAct2、GR00T、PI-0.5、GigaBrain-0、WALL-OSS-0.5 等模型均有记录。**完整总榜与总平均未公开**，“榜首<30%”与可见单任务记录一致，但不能当作官方总榜事实。 | [Leaderboard](https://unibot.unitree.com/leaderboard.html)、[Runs](https://unibot.unitree.com/runs.html)（搜索缓存；直连返回 Coming Soon/安全拦截） |
| F3 | 每任务 10 次真机；5 类泛化各 2 次；单次 ≤180s，超时=失败且计步骤分；成功率主排序（两位小数），步骤分次之，提交时间再次；榜单取多次完整 32 任务评测中平均成功率最高的一次；至少一次完整计分评测且步骤分非零才入围；每队每日最多预约一个测试时段，需管理员确认；提供全部 32 任务数据。 | [中文规则手册](https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh)、[FAQ](https://scnhkkqlu12w.feishu.cn/wiki/ZkSmwLaWOiTc0hkcZ2Ichciinid) |
| F4 | 提交接口：policy class 暴露 `metadata{control_space, obs_delta_indices, image_resize, action_chunk_size, token}`、`get_action(obs)`、`reset()`；`reset()` 每 episode 调用一次；观测含 4 路 480×640 RGB（左右头/左右腕）、左右臂 7 维、左右 EE pose 6 维、左右夹爪、lower_body 15 维、language；动作含左右夹爪、pivot 7 维，joint 模式加左右臂 7 维，ee 模式加左右 EE pose 6 维；`action_chunk_size` 固定；评测按 N 台机器人开 8765 起 N 个连续端口。 | [README](https://github.com/unitreerobotics/unibot_submission)、[example_policy.py](https://github.com/unitreerobotics/unibot_submission/blob/main/example/example_policy.py) |
| F5 | 数据集为 32 个 LeRobot v3.0 数据集（`G1_Dex1_*`），4 路 AV1 480×640×3 @30fps；state/action 含臂 7 维、夹爪 1 维、lower_body 15 维、EE pose 6 维（base/torso）、pivot 7 维；Dex1 夹爪范围 5.5→0.0（open→close）。按 32 个 `meta/info.json` 求和为 **33,276 episodes / 18,282,246 frames / 169.28h**（官方页四舍五入为 32k/169h）。 | [HF collection](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset)、[G1_Dex1_HangCup](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup) |
| F6 | FAQ 关键约束：约 10 台真机并行（README 说 N 另行公布）；控制命令 **30Hz 串行执行**，当前动作执行完才请求下一 chunk；无仿真/数字孪生；仅桌面，不下肢移动，pivot 可按示例；头部为 2 个 CV 相机（数据集为左右目 rectified stereo）；除未见物品场景外物品与数据集一致；硬件内参/外参不公开；评测端 IP 183.247.175.198；无报名截止；外部数据允许用于“提升泛化性”，而不是复刻场景/任务。 | [FAQ](https://scnhkkqlu12w.feishu.cn/wiki/ZkSmwLaWOiTc0hkcZ2Ichciinid) |
| F7 | 开源基线 **UnifoLM-VLA-0**：Qwen2.5-VL-7B 主干 + Flow-Matching DiT 动作头，action chunk 25，支持 joint/EE6D，训练/推理代码与权重开源；官方在 12 类 G1 任务上验证单策略。 | [unifolm-vla](https://github.com/unitreerobotics/unifolm-vla)、[UnifoLM-VLA-Base](https://huggingface.co/unitreerobotics/UnifoLM-VLA-Base) |
| F8 | 32 个任务 slug 已核实：HangCup, ArrangePlates, ArrangeTestTubes, ZipUp, ColorArrangement, Unlock, DisconnectEthernet, ConveyorSorting, FruitCollection, FoldTowel, OrganizeBookshelf, FruitSorting, SpellRobot, OrganizePencilCase, OrganizeStationery, StackBowls, StoreCups, OrganizeTools, PackDoll, PackBag, PackPhone, StoreEarphones, StorePaddle, PaperCupStacking, PickOutBatteries, ToolboxStorage, PlugCharger, SyringeWaterTransfer, PlugInEthernet, PlacePhotoFrame, RemovePinnedNote, PourOutMedicine。 | [HF collection API](https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset) |

**事实边界**：① 完整总榜未发布，不能声称“官方榜首是多少”；② 任务介绍 wiki（[XoHW…](https://scnhkkqlu12w.feishu.cn/wiki/XoHWwZq3Hi4yVlkX22ucWrmunOg)）是 JS/多维表格渲染，静态抓取 0 文本块，逐任务关键步骤与步骤分权重仍未拿到；③ N、相机标定、测试端 GPU/网络未公开；④ 外部数据允许但需披露且不能针对测试场景复刻；⑤ `reset()` 语义意味着跨 episode 持久记忆有合规风险，不能默认使用。

## 2. 真实瓶颈：从规则、接口和可见 runs 推导

| 瓶颈 | 证据 | 为什么它是瓶颈 |
|---|---|---|
| **B1 最后一步失败（last-mile）** | 可见 8 条 runs 的步骤分普遍比成功率高 6–10 分（推断；步骤分定义/权重未公开，不能把两者当同一刻度）：22.8/31.0、30.6/40.7、22.1/29.8、27.9/36.6、19.4/26.6、18.1/24.2、19.0/26.0、25.4/33.1。 | 大量试次完成了接近/抓取/搬运的一部分，却在放置、插入、拉链、挂杯等终态失败。把“部分完成”转成“最终成功”是最大杠杆，而不仅是提高抓取成功率。 |
| **B2 长程/双手相位协调** | 32 任务含 ArrangePlates、FoldTowel、ZipUp、PackBag、ToolboxStorage、SyringeWaterTransfer、StorePaddle 等；Dex1 夹爪开合明确（5.5→0.0）。 | 单段 VLA 容易在“抓取后何时抬、何时换手、何时释放”上错拍；需要显式的接触/相位时序，而不是只给语言指令。 |
| **B3 五类泛化的数据缺口** | 官方训练数据是 32 任务 nominal 演示；测试明确含背景变化、干扰物、未见物品、人为干扰。 | 只做普通 photometric augmentation 不够；背景/干扰物/未见物体/人手遮挡需要有针对性的合成与真实采集。 |
| **B4 固定 chunk + 远程 30Hz + 180s** | 接口固定 `action_chunk_size`，评测 30Hz 串行执行，当前 chunk 执行完才发下一次观测；7B VLA 单次推理可能 100–300ms；180s 上限。 | chunk 太小→推理空转占时间；chunk 太大→接触阶段开环过久、无法纠错。必须按任务/相位选一个固定 T_a，并用快速策略/检索兜底。 |
| **B5 无在线奖励、部分可观测** | 策略只拿到观测，不拿到成功率/步骤分；`reset()` 每 episode 清状态；success 由评测器判定。 | 不能做在线 bandit 或“试错学习”；只能靠离线训练、相位/成功自监控、预设恢复策略。 |
| **B6 设备与标定差异** | 约 10 台真机并行；硬件内参/外参不公开；头部是 2 个 CV 相机（数据集为 rectified stereo）。 | 同一模型要在多台机器人、不同光照/相机/桌面背景下稳定；需要归一化、鲁棒增强、EE/关节两种控制空间的对比。 |
| **B7 任务/数据不均衡** | 各任务 episodes 969–1,533；任务时长差异大（HangCup 194k frames vs ToolboxStorage 1.2M frames）。 | 朴素多任务采样会让短任务/易任务主导；需要任务平衡、难度分层和 per-task 验证。 |

## 3. 灵感词交叉分析：把比喻落到接口上

### 3.1 「步态规划」→ 操作步态（manipulation gait），不是走路

字面上的步态规划在本赛不适用：FAQ 明确“仅桌面，不下肢移动，pivot 可按示例”。但步态规划的三个核心思想可以迁移：

1. **相位图**：把每条示范切成 `(task phase, 左接触, 右接触, 双手模式)` 的离散序列。Dex1 夹爪的 5.5→0.0 开合、EE 速度极小值、腕部图像光流是可靠的相位边界信号。
2. **时序/占空比**：每个相位在示范中有持续时间分布；测试时若当前相位超过 q95 时长仍未转移，就触发重试/恢复。这相当于步态的“支撑相超时”。
3. **相位条件化**：VLA 的动作头接收当前相位 embedding（以及可选的下一相位），让“接近/抓取/搬运/放置”使用不同的动作先验；检索记忆也按相位建索引。

**不做什么**：不做 1kHz 步态控制器、不做全身行走、不做 CBF；只做 action-chunk 层面的相位条件、进度监控和恢复。这样既保留“步态”的结构化思想，又不越过接口。

### 3.2 「技术路线图」→ 分阶段集成 + 最佳轮次策略

本赛的排名规则是“多次完整 32 任务评测中取平均成功率最高的一次”，不是多次平均；每队每天最多一个测试时段。因此路线图不能只写“第几周做什么”，还要写“什么时候值得烧一次完整评测”：

- **先离线、后真机**：S0–S2 在离线留出集和单任务 debug 上过门，再烧完整 32 任务评测。
- **先保底、后冲刺**：先保证 32 任务都有非零步骤分，再优化高步骤分/低成功率的“最后一步”任务。
- **最佳轮次**：保留 2–3 个差异明显的 checkpoint（数据增强版、相位版、检索版），用每日时段做 A/B；不做“每天全量刷”的无效消耗。
- **预注册门**：每个阶段先写“Go/No-Go”指标（例如留出场景成功率 +5pp、步骤分 +5、p99 延迟 <300ms），不过门不烧完整评测。

### 3.3 「记忆检索」→ 相位索引的动作块记忆 + 可靠性门控

最直接可做的“记忆”不是让模型在线学习，而是**离线示范记忆**：

- 把每条示范按固定 T_a 切成动作块，存 `(task, phase, 视觉特征, EE/夹爪状态, 动作块)`；用 FAISS 检索。
- 测试时按当前观测检索 top-k，和 VLA 输出做门控融合：只在检索距离低、相位匹配、EE 位置接近、物体偏移小时使用；否则退回 VLA。
- 动作块存**相对 EE 位移**而非绝对轨迹，并用物体位置偏移做锚定，缓解“位置变化”场景。
- `reset()` 清空 per-episode 记忆；跨 episode 的持久记忆默认不做（合规风险），除非 organizers 明确允许。

**与朴素最近邻的区别**：相位过滤 + 物体锚定 + 可靠性门控 + 与生成式 VLA 的融合；不是“检索一条轨迹硬放”。

### 3.4 交叉点：PRC-VLA

三个灵感词的交集是一个很具体的系统：**Phase-Retrieved Chunking VLA**——相位条件化的 VLA 负责语义泛化，相位索引的检索记忆负责精确/快速动作，进度/成功验证负责在长程任务里重试与恢复；技术路线图负责什么时候训练、什么时候烧评测。下一节的 I1–I5 是这个系统的零件，第 5 节是路线图。

## 4. 创新清单（按“预期收益 × 可行性”排序）

| ID | 创新点 | 预期收益 | 新颖性 | 可行性 | 风险 | 优先级 |
|---|---|---|---|---|---|---|
| I1 | 场景定向数据引擎（DGE） | 高 | 中 | 高 | 中 | P0 |
| I2 | 相位进度监控 + 随机起点恢复（PPM） | 高 | 中高 | 中高 | 中 | P0 |
| I3 | 相位索引动作记忆 + 可靠性门控（RAM） | 中高 | 高 | 中 | 中高 | P1 |
| I4 | 延迟感知部署 + 快慢兜底（LAG） | 中高 | 中 | 高 | 中 | P0 |
| I5 | 对象中心感知 + 语言重述（OCP） | 中 | 中 | 高 | 低中 | P1 |

### I1 场景定向数据引擎（DGE）

- **动机/证据**：测试明确有 5 类泛化，训练数据是 nominal 演示；外部数据被允许用于“提升泛化性”，不是复刻任务。背景/干扰物/未见物品/人为干扰是低成本可攻的分布差。
- **与现有差异**：不是通用增强，而是逐类构造：背景替换（SAM3 分割 + 纹理/重光照）、干扰物复制粘贴（从其他任务/数据集采样，带阴影）、未见物体替换（物体级 crop/3D 资产 + 语言保持）、人手遮挡（真实人手片段叠加或生成式插入）、位置变化（物体平移 + 相机抖动）。每个增强都有留出验证门。
- **可行性/资源**：SAM3/DINOv3/DepthAnything 等开源模型；数据管线 CPU + 少量 GPU；2–3 人 × 1–2 周；生成 3–5× 数据；8–16 卡微调。
- **步骤**：① 解析 32 数据集与任务字符串；② 分割物体/桌面/背景，建立可复用资产库；③ 逐类增强并做小规模消融；④ 在留出 episode 与合成场景上评估；⑤ 只保留有效增强进入正式训练。
- **风险/回退**：合成伪影/分布漂移；用保守 alpha 混合、真实人手片段、逐类 Go/No-Go；无效增强直接关掉，不污染基线。

### I2 相位进度监控 + 随机起点恢复（PPM）

- **动机/证据**：B1 最后一步失败；B2 长程/双手相位；B5 无在线奖励。策略需要一个“我现在到哪、是否卡住、是否该重试”的内部信号。
- **与现有差异**：从示范中无监督学习相位（HMM/VQ-VAE + DTW 对齐），训练一个轻量相位分类器与 per-task 成功分类器；VLA 加相位 embedding；训练时随机起点（从示范中间帧开始）让模型学会从任意相位继续；测试时相位超时/成功概率低触发脚本化或检索式恢复。
- **可行性/资源**：相位切分离线；分类器 <10ms；随机起点只需改 dataloader；恢复用 EE 空间脚本（开爪、抬升、移到预抓取、下探、闭合、抬升）；1–2 人 × 2–3 周；8 卡。
- **步骤**：① 用夹爪/EE 速度/腕部光流切相位；② 训练相位与成功头；③ 加相位 token 重训 VLA；④ 加随机起点；⑤ 在单任务 debug 上验证步骤分与重试；⑥ 再烧完整评测。
- **风险/回退**：相位标签噪声、成功分类器误判、恢复动作破坏已完成状态；用保守阈值、只在卡住时恢复、恢复动作限速/限幅；失败则退回纯 VLA。

### I3 相位索引动作记忆 + 可靠性门控（RAM）

- **动机/证据**：33k episodes 是宝贵记忆；检索可在 <10ms 给出精确动作，缓解 7B VLA 延迟；B1 的终态动作可以从相似示范中检索。
- **与现有差异**：按 task+phase+视觉/EE 特征建 FAISS；动作块存相对 EE 位移并做物体偏移锚定；门控用检索距离、EE 起点差、物体偏移、相位匹配、VLA 不确定性；只在置信时融合，否则纯 VLA。
- **可行性/资源**：冻结 DINOv3/SAM3 特征 + FAISS；500 万级向量可压到几 GB；1–2 人 × 2 周；1–2 卡建库。
- **步骤**：① 切块/提特征/建库；② 离线评估 top-k 动作误差；③ 训练/标定门控（留出 episode 上比较检索 vs VLA 的动作误差）；④ 在位置变化/未见物体上测；⑤ 只对高置信相位启用。
- **风险/回退**：绝对位姿不匹配、视觉域漂移、检索错物体；用相对动作 + 物体锚定 + 起点差门控；不满足就关掉检索，退回 VLA。

### I4 延迟感知部署 + 快慢兜底（LAG）

- **动机/证据**：B4 固定 chunk/30Hz/180s；7B VLA 推理可能 100–300ms；N 台机器人共享服务；延迟和波动会被记录，异常延迟影响可信度。
- **与现有差异**：固定 T_a 下做端到端延迟预算；7B 模型 FP8/TensorRT/编译 + 预热；共享后端按端口隔离状态、固定 batch/队列上限；队列超时就切检索/小模型兜底；不做动态早退导致抖动。
- **可行性/资源**：1–2 工程师 × 1–2 周；需要目标 GPU；先测 N=3，再扩到 10。
- **步骤**：① 单卡 benchmark（p50/p99）；② 选 T_a（25/32/45）与分辨率；③ 实现 N 端口服务与隔离；④ 压测并发/队列；⑤ 加兜底与监控；⑥ 用 example_env/run_client 验证形状与 token。
- **风险/回退**：量化掉点、队列抖动、端口状态串扰；逐端口 state、固定 batch、warmup、超时降级；必要时一端口一进程。

### I5 对象中心感知 + 语言重述（OCP）

- **动机/证据**：未见物品/背景/干扰物；语言指令可能在测试时换说法；目标物体需要 grounding。
- **与现有差异**：SAM3/开放词汇分割 + 头/腕 crop + 深度/单目几何；LLM 生成 5–10 条任务改写；训练时语言 dropout/改写，测试时按语言+图像做任务路由。
- **可行性/资源**：开源模型；每 k 个 chunk 跑一次分割，避免每帧开销；1 人 × 1 周。
- **步骤**：① 任务字符串清洗 + 改写；② 分割/裁剪/深度；③ 训练时加入 crop/改写；④ 在未见物体留出集评估；⑤ 只在首帧/关键相位启用。
- **风险/回退**：分割错误、深度不准、额外延迟；用低置信回退全图；不作为主路径。

**不建议做**：端到端 RL/在线试错（无奖励、真机贵）；从零训练世界模型（数据/算力/验证都不够）；仿真器数字孪生（官方明确没有）；全身/下肢控制（规则不允许）；跨 episode 持久记忆（reset 语义与合规风险）；大规模模型集成（延迟和 N 端口成本高）。

## 5. 推荐组合与路线图（T0 = 正式测试开放日）

| 阶段 | 时间 | 交付 | Go/No-Go 门 | 算力/人力 |
|---|---|---|---|---|
| S0 基线复现 | T0−6~−4 周 | 32 数据集转 RLDS/LeRobot；UnifoLM-VLA-0 在 12→32 任务上跑通；本地 `example_env` 全流程；延迟 benchmark | 单任务 debug 动作形状/token 100% 通过；p99 延迟有数 | 8 卡；2 人 |
| S1 全量基线 | T0−4~−3 周 | 32 任务多任务微调 + 语言改写 + 基础光度增强；首个完整评测 | 32 任务均有非零步骤分；总平均 ≥ 公开基线量级 | 8–16 卡；2 人 |
| S2 数据引擎 | T0−3~−2 周 | DGE 四类增强 + 留出场景验证；A/B checkpoint | 留出场景成功率 +5pp，且 nominal 不降 >2pp | 8 卡；2–3 人 |
| S3 相位/恢复 | T0−2~−1.5 周 | PPM 相位头/成功头/随机起点/恢复；单任务 debug | 步骤分 +5，最后一步成功率 +3pp | 8 卡；2 人 |
| S4 检索/延迟 | T0−1.5~−0.5 周 | RAM + 门控；LAG 服务；N 端口压测 | 检索不降 nominal；p99<300ms；N 端口无串扰 | 1–2 卡建库 + 服务卡；2 人 |
| S5 冲刺/最佳轮次 | T0−0.5~T0 | 2–3 个差异 checkpoint；每日时段 A/B；最终完整评测 | 取最佳完整轮次；保留回退包 | 服务卡；1 人 |

**最佳轮次策略**：完整 32 任务评测很贵，且排名取最佳一次；因此 S1 之前不烧完整评测，S2–S4 用单任务 debug + 留出集筛，只有过门的 checkpoint 才进入完整评测池。任务组合上优先“步骤分高、成功率高”的最后一步任务（可见记录里 Arrange Test Tubes、Fruit Basket Collection、Disconnect Ethernet 都是候选），同时保证没有任务零步骤分。

## 6. 待核实与合规

- **逐任务关键步骤/步骤分权重**：任务介绍 wiki 是 JS/多维表格，静态抓取失败；需要 Feishu API 或向 organizers 确认。评分表 token `WxrRsEoIlhFvtCteDqgcWuy4n2N_6xocFL` 待验证。
- **N 与端口**：FAQ 说约 10 台，README 说 N 另行公布；先按 10 端口准备，确保每个端口独立状态。
- **相机标定/深度**：FAQ 明确内参/外参不公开；数据集是 rectified stereo，测试头部是 2 个 CV 相机。I5 的深度/物体锚定必须先验证，不能假设有标定。
- **外部数据**：FAQ 允许“提升泛化性”的补充数据，但不能复刻测试场景/任务；使用前阅读规则并披露。
- **跨 episode 记忆**：`reset()` 要求清 per-episode state；RAM 只做离线固定索引 + episode 内记忆；跨 episode 持久化默认禁用，除非书面确认。
- **榜单状态**：完整总榜未发布；不要把搜索缓存的单任务 runs 当成总榜平均。
- **`action_chunk_size` 固定**：不能按相位动态改 T_a；只能选一个全局 T_a，或提交不同 T_a 的版本做 A/B。
- **pivot**：动作必须返回 7 维；示例用零。FAQ 说可按示例；不要尝试下肢移动。

## 7. 一句话押注

**最值得押注的是 I2+I3 的组合：把 32 任务示范切成相位索引的可检索动作块，用可靠性门控与 VLA 融合，并用进度/成功验证驱动重试——它直接针对“步骤分不低但成功率低”的最后一步瓶颈，且完全落在现有 observation→action API 内，不依赖仿真、底层控制权限或在线奖励。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# PRC-VLA 产物：相位检索分块系统（UniBot-V1 参赛设计）

## 0. 命名与一句话

**PRC-VLA = Phase-Retrieved Chunking VLA（相位检索分块 VLA）**。它不是从零训练的新基础模型，而是在开源 UnifoLM-VLA-0 之上，加三件能在现有 observation→action API 内落地的事：

1. **相位条件化**：从示范中无监督切出操作相位，VLA 动作头按相位条件化；相位同时作为检索键和步骤分代理。
2. **相位索引动作记忆**：把 33k 示范切成动作块，按 task+phase+视觉/EE 特征检索，用可靠性门控与 VLA 融合。
3. **进度/成功验证驱动重试**：用 per-task 成功头与相位时长检测卡住，触发脚本化/检索式恢复，把“步骤分”转成“最终成功”。

一句话：**用相位把长程任务拆开，用记忆把示范变成可复用的动作块，用门控保证只在有把握时用记忆。**

## 1. 硬约束与设计原则

| 约束（已核实） | 设计响应 |
|---|---|
| 只能通过 `get_action(obs)` 返回 action chunk；没有 1kHz 关节环、力矩、CBF、仿真器。 | 所有算法只在 chunk 层；控制/安全靠动作限幅、平滑、EE/关节限位；不做底层控制。 |
| `action_chunk_size` 固定；评测 30Hz 串行执行；当前 chunk 执行完才发下一次观测。 | 选一个全局 T_a（先 25，匹配 UnifoLM-VLA-0），用延迟预算选 25/32/45；chunk 内不做闭环，接触相位靠更短的有效动作/更保守的目标。 |
| 单次 ≤180s；每任务 10 trials（5 类泛化×2）；无在线成功率/步骤分。 | 成功头/相位时长做内部信号；60%/85%/95% 时间预算触发恢复/收尾；不依赖评测器在线奖励。 |
| `reset()` 每 episode 调用，要求清 per-episode state。 | RAM 只做离线固定索引 + episode 内历史；跨 episode 持久记忆默认禁用。 |
| N 台机器人、8765 起 N 个连续端口；端口状态必须隔离；延迟被记录。 | 每端口独立 `PolicySession`；共享后端按端口隔离 history/phase；队列超时切检索/安全 hold；固定 batch 避免抖动。 |
| 数据 32 个 LeRobot v3 数据集；4 路相机；Dex1 夹爪 5.5→0.0；EE pose 可用；pivot 动作必须返回。 | 优先 EE 控制空间（便于检索/恢复/融合）；joint 作为回退；pivot 用零/示例值；lower_body 只读不用。 |
| 测试头部是 2 个 CV 相机，内参/外参不公开；除未见物品外物品与数据一致。 | 不假设有标定深度；I5 的物体锚定必须先验证；默认用 2D 特征 + EE 几何；深度只作可选增强。 |
| 外部数据允许用于“提升泛化性”，不能复刻测试场景/任务。 | DGE 只用公开资产/其他任务片段/生成式增强；披露来源；不做测试场景复刻。 |

**原则**：① 任何组件失效都能退回 VLA-only；② 任何在线状态都能在 `reset()` 清掉；③ 任何动作都先过形状/限位/平滑检查；④ 延迟优先于花哨。

## 2. 系统总览

```text
32×LeRobot v3 ──► 数据管线 ──► 相位标签/成功标签/随机起点
       │                         │
       ├─► DGE 增强 ──► 多任务 VLA 微调（Qwen2.5-VL-7B + Flow DiT）
       │                         │
       └─► 切动作块 ──► 检索索引（FAISS）──► top-k ──┐
                                   │                 │
观测 ──► 预处理 ──► 相位分类器 ──► VLA chunk ──► 门控融合 ──► 平滑/限幅 ──► action chunk
                                   │                 │
                                   └─► 成功头/卡住检测 ──► 恢复/收尾 ──┘

服务：N 个端口（8765..）──► 每端口 PolicySession ──► 共享 GPU 后端（队列/批处理/超时兜底）
```

## 3. 数据管线

### 3.1 数据清单与转换

- 32 个数据集：`unitreerobotics/G1_Dex1_*`，LeRobot v3.0；按 `meta/info.json` 求和 33,276 episodes / 18,282,246 frames / 169.28h（官方页写 32k/169h）。
- 转换：UnifoLM-VLA-0 官方管线是 LeRobot→HDF5→RLDS；先用 `prepare_data/convert_lerobot_to_hdf5.py`，再 `tfds build`。同时保留一份 LeRobot v3 原始数据用于检索特征/相位分析。
- 相机映射：`head_stereo_left/right` → `cam_left_high/right_high`；`wrist_left/right` → `cam_left_wrist/right_wrist`。训练时四路都用；推理时按 `obs_delta_indices` 只声明需要的键。
- 状态：左右臂 7、左右 EE pose 6、左右夹爪 1、`lower_body` 15；语言取每个数据集的 task 字符串。EE pose 在 base 系，正好适合 EE 控制与检索。
- 动作：joint=左右臂 7+夹爪 1（+pivot 7 零）；ee=左右 EE pose 6+夹爪 1（+pivot 7 零）。Dex1 夹爪 5.5 开→0.0 合，训练时保持原始刻度，推理时同样输出。
- `pivot`：接口要求每步返回 7 维；数据集有 pivot 动作但观测没有 pivot state。默认全零（示例也是零），不尝试下肢/底盘运动。

### 3.2 任务指令与语言鲁棒性

- 每个数据集只有一个 task 字符串；先规范化（去标点/统一动词），保留 canonical。
- 用 LLM 生成 5–10 条改写（同义动词、不同宾语描述、不同语序），训练时随机替换；测试时若指令改写，VLA 仍能对齐。
- 训练一个轻量 task classifier（语言 + 首帧图像）用于选择相位模型/检索索引；语言不可靠时以图像为主。
- 不要用测试集指令做训练；改写只基于 canonical 语义。

### 3.3 相位切分（离线）

目标：每个任务 K=4–8 个相位；相位边界尽量对齐接触事件。

特征：
- 夹爪命令/位置（5.5→0.0 的跳变是最强抓取/释放信号）；
- EE 速度/加速度（base 系 6D pose 差分）；
- 关节速度；
- 腕部图像光流（抓取/接触时腕部视野变化大）；
- 头部图像光流/物体位移。

方法：
1. 对每个任务所有 episodes 做特征标准化。
2. 用 Gaussian HMM（或 VQ-VAE 离散码 + k-means）拟合相位序列；BIC/轮廓系数选 K。
3. Viterbi 解码每个 episode；用 DTW 把不同 episode 的相位对齐；人工检查/命名（approach, grasp, lift, transport, place, release, etc.）。
4. 保存：`phase_label[t]`、每相位时长分布（median/q95）、相位转移矩阵、每任务相位数量。

注意：
- 相位数不必等于官方关键步骤；它只是内部结构。若拿到任务介绍 wiki 的关键步骤，再把内部相位映射到官方步骤，用于步骤分代理。
- 相位标签噪声用时间平滑（中值滤波/最小驻留）处理；训练相位头时用 label smoothing。

### 3.4 成功标签（弱监督）

- 正样本：每条成功示范最后 10% 帧（终态）。
- 负样本：同任务归一化时间 <0.7 的帧；以及增强负样本（物体不在目标容器/目标位姿）。
- 每任务训练一个二分类头（冻结视觉特征 + MLP 或 VLM pooled feature + linear）；class-balanced，输出校准。
- 成功头是**弱信号**：只在“相位已到最终阶段 + 成功概率高”时用于 hold；只在“长时间低概率”时用于恢复；不单独决定停止。

### 3.5 随机起点训练

- 对每条示范，以 50% 概率从 0 开始，50% 从随机 t 开始；输入 t 的观测，目标为 t..T 的动作；相位/语言保持 t 时刻。
- 这让 VLA 见过“从任意相位继续”的分布，天然支持恢复；也缓解长程任务误差累积。
- 注意：随机起点会改变初始状态分布；用 50/50 混合，并在验证集上确认不伤首帧性能。

### 3.6 DGE：场景定向增强

按测试的五类泛化逐类做，每类都有留出验证门：

| 轴 | 做法 | 建议比例 | 验证 |
|---|---|---|---|
| 位置变化 | 物体/容器平移、旋转、相机轻微抖动；EE 目标相对偏移 | 30% | 留出 episode 上动作误差不升 |
| 干扰物 | 从其他任务/数据集裁剪物体，带阴影贴到桌面非操作区；1–3 个 | 20% | 成功头/相位头不退化 |
| 背景差异 | SAM3 分割桌面/背景，替换纹理/颜色/光照；重光照保持阴影一致 | 20–30% | 留出背景集成功率 |
| 未见物品 | 目标物体替换为其他任务/公开 3D 资产；保持语言/任务语义 | 10–20% | 未见物体留出集 |
| 人为干扰 | 真实人手/手臂片段叠加（优先）；生成式插入（次选）；随机遮挡 | 10% | 真实人手小测；不追求高比例 |
| 通用 | 光度/模糊/压缩/相机 dropout/动作噪声/语言改写 | 全局 | 不降 nominal |

**原则**：增强是训练分布的工具，不是测试分布的复刻；每类先小规模消融，只有留出集提升才进入正式训练。外部数据只用公开、可披露、非测试场景复刻的数据。

### 3.7 归一化与统计

- 每任务/每键统计 mean/std 或 q01/q99；动作用 q01/q99 裁剪。
- EE 位置与 RPY 分开归一化；RPY 先转旋转矩阵/四元数做插值/平滑，再转回 RPY，避免 wrap 跳变。
- 夹爪用原始刻度；pivot 零；lower_body 只做输入归一化。
- 保存 `dataset_statistics.json`/`norm_stats`，推理端严格复用；避免 train/test 归一化不一致。

## 4. 模型与训练

### 4.1 基线

- **UnifoLM-VLA-0**：Qwen2.5-VL-7B 主干 + Flow-Matching DiT 动作头；官方 action chunk 25；支持 joint/EE6D；开源代码/权重。
- 先复现官方 12 任务，再扩到 32 任务。官方管线是 LeRobot→HDF5→RLDS，训练脚本 `run_unifolm_vla_train.sh`，关键常量 `NUM_ACTIONS_CHUNK`、`ACTION_DIM`、`PROPRIO_DIM`、归一化类型。
- 备选：GR00T N1.5/π0.5/MolmoAct2 作为对照或蒸馏教师；不作为主路径，避免集成延迟。

### 4.2 控制空间与动作头适配

- **首选 EE**：接口 `control_space="ee"`，动作 `left_ee_pose_gripper_base`/`right_ee_pose_gripper_base` 6D + 夹爪 1；与数据集 EE pose 对齐；检索/恢复/融合最自然。
- **回退 joint**：接口 `control_space="joint"`，左右臂 7 + 夹爪 1；若 EE IK 在真机上不稳，切 joint。
- 动作头输出维度按接口裁剪：EE=6+6+1+1=14（pivot 7 另填零）；joint=7+7+1+1=16（pivot 7 零）。若基线输出 23 维，加线性投影/掩码，只保留需要的维度；重新校准动作统计。
- 训练时对动作做 q01/q99 裁剪；推理时同样裁剪，并加一阶/二阶差分限幅。

### 4.3 相位条件化

- 相位分类器输出 `p_t`（K 维 softmax）或 argmax；用 embedding 注入动作头：
  - 方案 A：把相位 embedding 作为 DiT 的额外 condition（FiLM/adapter）；
  - 方案 B：把相位作为语言前缀 token（“phase: grasp; task: ...”），不改结构。
- 先做方案 B（改动小），若收益明显再做 A。
- 辅助损失：VLM pooled feature → phase CE；可选 next-phase 预测（帮助长程）。
- 推理时相位分类器每 chunk 跑一次（<10ms），用历史平滑（Viterbi/中值滤波）。

### 4.4 成功/进度头

- 输入：VLM pooled feature（或冻结 DINOv3/SAM3 特征）+ EE/夹爪/相位 one-hot。
- 输出：success 概率；每任务一个头或共享头 + task embedding。
- 训练：BCE + class balancing + label smoothing；温度校准。
- 推理：与相位结合；只在最终相位且 success>0.9 时 hold；success<0.1 且时间>60% 时恢复。

### 4.5 检索编码器与索引

- 特征：冻结 DINOv3/SAM3 对头部+腕部图像提特征；拼接 EE pose（base 系）、夹爪、相位 embedding、task embedding；L2 归一化。
- 训练一个投影头（对比学习）：同 task+phase 且时间接近的块为正，跨 task/phase 为负；让特征对背景/光照更稳。
- 索引：每任务一个 FAISS IVF-PQ（或全局 + task filter）；存：
  - `task_id, phase, start_ee_pose, object_bbox(可选), feature, action_chunk`
  - 动作块存**相对 EE 位移**：`delta = a[t:t+T_a] - ee_pose_t`（位置/姿态分别处理；姿态用旋转矩阵/四元数差分）。
- 规模：按 stride=5 切块，33k episodes × ~200 帧 / 5 ≈ 1.3M 块；每块 T_a=25×14 float16 ≈ 700B，动作 ~1GB，特征 ~1–3GB；可控。
- 查询：当前观测特征 → top-k=16，按 task/phase 过滤；计算 `dist`、`start_ee_diff`、`object_offset`。

### 4.6 可靠性门控

离线标定：
- 在留出 episodes 上，对每个查询同时算：
  - 检索动作误差 `e_ret`（与真值动作的 L2/旋转误差）；
  - VLA 动作误差 `e_vla`；
  - 特征：检索距离、EE 起点差、相位匹配、物体偏移、VLA 动作方差（若有多 seed/多视图）、任务成功率先验。
- 标签：`1[e_ret < e_vla]`；拟合 logistic regression/GBM；输出 `g = P(retrieval better)`。
- 测试：
  - 硬门：`dist < τ_d`、`start_ee_diff < 5cm/10°`、`phase match`；不满足 → 纯 VLA。
  - 软门：`g > 0.6` → 用检索；`0.4<g≤0.6` → 融合；`g≤0.4` → VLA。
  - 融合：`a = (1-g) a_vla + g a_ret`；夹爪用阈值（g>0.5 取检索，否则 VLA）；姿态用四元数 SLERP。
- 保守优先：宁可不用检索，也不要检索错物体；检索只在高置信相位/位置启用。

### 4.7 损失与训练阶段

```text
L = L_flow(action) + λ1 L_phase(CE) + λ2 L_success(BCE)
    + λ3 L_contrastive(retrieval) + λ4 L_gate(离线)
```

阶段：
- **A 基线**：32 任务多任务微调；语言改写 + DGE + 随机起点；flow matching；8–16 卡。
- **B 相位/成功**：加相位头/成功头/相位条件；冻结或部分解冻 VLM；8 卡。
- **C 检索**：冻结 VLA，训练投影头/门控；1–2 卡；不参与在线。
- **D 可选蒸馏**：把 7B 教师蒸馏到更小/更快的动作专家，目标 T_a=16 时 p99<100ms；若掉点明显则放弃，保留 7B + T_a=25/32。

## 5. 推理算法（伪代码）

```python
class PRCPolicy:
    T_A = 25
    OBS_KEYS = {
        "observation.language": [0],
        "observation.images.cam_left_high": [-1, 0],
        "observation.images.cam_right_high": [-1, 0],
        "observation.images.cam_left_wrist": [-1, 0],
        "observation.images.cam_right_wrist": [-1, 0],
        "observation.state.left_arm": [-4, -2, 0],
        "observation.state.right_arm": [-4, -2, 0],
        "observation.state.left_ee_pose_gripper_base": [-4, -2, 0],
        "observation.state.right_ee_pose_gripper_base": [-4, -2, 0],
        "observation.state.left_gripper": [-4, -2, 0],
        "observation.state.right_gripper": [-4, -2, 0],
        "observation.state.lower_body": [-4, -2, 0],
    }

    def __init__(self):
        self.token = os.environ["UNIBOT_SUBMISSION_TOKEN"]
        self.control_space = os.environ["UNIBOT_CONTROL_SPACE"]  # "ee" first
        self.model = load_unifolm_vla()          # 7B, flow head, T_A
        self.phase_model = load_phase_model()
        self.success_model = load_success_model()
        self.index = load_faiss_index()          # read-only, offline
        self.reset()

    @property
    def metadata(self):
        return {
            "control_space": self.control_space,
            "obs_delta_indices": self.OBS_KEYS,
            "image_resize": {
                "observation.images.cam_left_high": [240, 320],
                "observation.images.cam_right_high": [240, 320],
                "observation.images.cam_left_wrist": [192, 192],
                "observation.images.cam_right_wrist": [192, 192],
            },
            "action_chunk_size": self.T_A,
            "token": self.token,
        }

    def reset(self):
        self.history = deque(maxlen=32)
        self.phase_hist = []
        self.last_chunk = None
        self.stall_count = 0
        # 注意：不保留跨 episode 的策略状态；索引是只读的，不算 per-episode state

    def get_action(self, obs):
        # 1) 预处理：resize/normalize；RPY→四元数；缺失帧已由 evaluator 补齐
        x = self.preprocess(obs)
        self.history.append(x)

        # 2) 相位与成功
        phase = self.phase_model.predict(x, self.phase_hist)
        self.phase_hist.append(phase)
        success = self.success_model.predict(x, phase)
        stalled = self.check_stall(phase, success)

        # 3) VLA chunk（相位条件）
        a_vla = self.model.predict(x, phase)          # (T_A, 14 or 16)

        # 4) 检索 + 门控（可选）
        a = a_vla
        if self.retrieval_enabled(phase):
            q = self.retrieval_encoder(x)
            cand = self.index.search(q, k=16, task=x.task, phase=phase)
            a_ret, meta = self.retrieve(cand, x)       # 相对 EE → 锚定到当前 EE
            g = self.gate(x, phase, meta, a_vla)
            if g > 0.6:
                a = a_ret
            elif g > 0.4:
                a = self.blend(a_vla, a_ret, g)

        # 5) 进度/恢复/收尾
        if stalled or (success < 0.1 and self.time_ratio() > 0.6):
            a = self.recovery_chunk(x, phase)          # 脚本化/检索式恢复
        if success > 0.9 and phase == self.final_phase(x.task):
            a = self.hold_chunk(x)                     # 保持，不再乱动

        # 6) 安全：限幅/限速/平滑；第一动作贴近当前状态
        a = self.smooth_and_clip(a, x)

        # 7) 组装接口动作
        out = {
            "meta.token": self.token,
            "action.left_gripper": a[:, 12:13],
            "action.right_gripper": a[:, 13:14],
            "action.pivot": np.zeros((self.T_A, 7), np.float32),
        }
        if self.control_space == "ee":
            out["action.left_ee_pose_gripper_base"] = a[:, 0:6]
            out["action.right_ee_pose_gripper_base"] = a[:, 6:12]
        else:
            out["action.left_arm"] = a[:, 0:7]
            out["action.right_arm"] = a[:, 7:14]
        return out
```

**说明**：
- 上面的切片是 EE/14 维示例；joint 时改为 7+7+1+1，pivot 仍零。
- `obs_delta_indices` 的 key 决定 evaluator 发什么；只声明模型实际用的键，减少带宽。
- `reset()` 清 history/phase/stall；索引只读不写，避免跨 episode 污染。
- 若队列延迟超阈值，`model.predict` 可跳过，直接用上一 chunk 的续段或检索/安全 hold；保证不超时、不异常。
- 所有动作先过 `example_env.py` 的形状校验，再上真机。

## 6. 相位/步骤分/恢复细节

### 6.1 相位时长与卡住检测

- 对每个 task/phase 记录示范时长分布；测试时 `dwell = 当前相位连续 chunk 数`。
- 卡住条件（保守）：`dwell > q95_duration` 且 `success < 0.3` 且当前相位不是最终相位；或连续 3 个 chunk 相位不变且动作变化 < 阈值。
- 触发后先做一次“轻恢复”（开爪/抬升/重新接近），不要立即大动作。

### 6.2 成功头与收尾

- 成功头在最终相位且 `success > 0.9` 连续 2 个 chunk → hold（保持末端位姿/夹爪），避免把已完成物体碰倒。
- 成功头 `<0.1` 且时间 >60% → 判断是否还有关键相位未完成；若是，恢复；若已到最终相位，尝试最后一次放置/释放。
- 时间预算：180s；按已执行 chunk 数估算；60% 恢复、85% 最后尝试、95% hold。不要用评测器分数（拿不到）。

### 6.3 恢复原语（EE 空间）

- `retreat`：开爪，沿当前 EE 的 -z 抬升 5–10cm，退到安全位。
- `regrasp`：从分割/深度/腕部图像估计物体位置；移动到物体上方 10cm，下探，闭合，抬升；若位置不可得，用 last known + 小范围搜索。
- `replace`：移动到目标容器/位置上方，下探，释放，抬升。
- 恢复块长度 = T_a；长动作拆成多个 chunk；每步限速/限幅。
- 若 joint 控制：用 IK 把 EE 目标转关节；IK 失败则退回 VLA 或安全 hold。

### 6.4 步骤分代理

- 内部相位完成度 = 已进入的最终相位/关键相位；用于选择是否继续/重试。
- 官方步骤分权重未知；拿到任务介绍后，把内部相位映射到官方 key steps；在单任务 debug 上用官方步骤分校准阈值。
- 目标不是“刷步骤分”，而是“别在最后一步归零”：确保每个任务至少完成到可拿分的阶段。

## 7. 检索记忆的细节与失败模式

### 7.1 建库

- 切块：每条 episode 每 stride=5 帧取一个起点；动作块 `a[t:t+T_a]`；若不足 T_a，用末尾 hold 补齐。
- 特征：头部左右 + 腕部左右（resize 到统一尺寸）过冻结 DINOv3/SAM3；EE pose/夹爪/相位/task embedding；投影到 256–512 维；L2。
- 动作：相对 EE 位移；姿态用旋转矩阵/四元数差分，避免 RPY wrap。
- 元数据：task、phase、start EE、物体 bbox（若分割可得）、episode id、frame index。

### 7.2 查询与锚定

- top-k=16；按 task/phase 过滤；计算特征距离、EE 起点差、物体偏移。
- 相对动作锚定：`a_abs = ee_current + delta_ret`；姿态用 `R_current * ΔR_ret`。
- 位置变化：若物体 bbox/深度可得，把检索轨迹的物体相对偏移加到目标上；若不可得，只在 `start_ee_diff` 小的时候用。
- 未见物体/背景：特征距离会变大；门控自然退回 VLA；不要强行用检索。

### 7.3 失败模式与回退

| 失败模式 | 检测 | 回退 |
|---|---|---|
| 绝对位姿不匹配 | `start_ee_diff` 大 / 物体偏移大 | 禁用检索，纯 VLA |
| 视觉域漂移 | 检索距离大 / top-k 距离分布平 | 禁用检索 |
| 检索到错物体 | 物体 bbox/语言不匹配 | 禁用检索；用 VLA/分割重定位 |
| 动作块不连续 | 与当前 EE 差 > 阈值 | 只取前 k 步或平滑后使用 |
| 延迟超预算 | 队列/推理超时 | 用上一 chunk 续段/检索/安全 hold |

## 8. 部署与延迟

### 8.1 端口与状态

- evaluator 从 8765 起连接 N 个连续端口；N 以 organizers 公布为准（FAQ 说约 10）。
- 每端口一个 `PolicySession`：history、phase、stall、success、last_chunk 全部隔离；`reset()` 只清本端口。
- 两种部署：
  - **一端口一进程**：最稳，显存×N；适合小模型或多卡。
  - **共享后端 + N 个轻量 WebSocket 端点**：省显存；必须做并发、队列、状态隔离；按端口路由。
- 建议：一张 GPU 服务 2–4 个端口；N=10 时 3–5 张 GPU；共享后端 + 每端口 session。

### 8.2 延迟预算

- 目标：T_a=25（0.83s chunk）时 p99 <300ms；T_a=32/45 可放宽。
- 优化：FP8/TensorRT/`torch.compile`、CUDA graphs、预分配、warmup、固定 batch、避免动态早退导致抖动。
- 队列：每端口最多 1 个 in-flight；共享后端固定 max batch；请求等待 >100ms 时走检索/上一 chunk 续段/安全 hold。
- 记录：每步 latency、动作统计、队列长度；避免 NaN/inf/异常值；评测会看延迟稳定性。

### 8.3 本地验证

- 用 `example/run_server.py` + `example/run_client.py` 做端到端；token 一致；`token verified`；无 `ACTION REJECTED`。
- 用 `example_env.py` 校验动作形状/dtype/范围；再写一个 N 端口并发脚本，检查状态隔离/延迟。
- 提交前跑一次空动作基线，确认接口/端口/防火墙/Token 全通。

## 9. 实验设计与判定门

### 9.1 离线

| 实验 | 目的 | 指标/门 |
|---|---|---|
| E1 基线复现 | UnifoLM-VLA-0 12→32 任务 | 单任务 debug 通过；动作误差合理 |
| E2 DGE 消融 | 五类增强各自贡献 | 留出场景成功率 ≥+5pp；nominal 不降 >2pp |
| E3 相位头 | 相位分类/条件化 | 相位准确率 ≥85%；步骤分 +5 |
| E4 随机起点 | 恢复能力 | 中间起点成功率提升；首帧不降 |
| E5 成功头 | 收尾/恢复触发 | AUC ≥0.85；误停 ≤2% |
| E6 检索 | 相对动作误差/门控 | top-5 误差 < VLA；nominal 不降 >2pp |
| E7 延迟 | p50/p99/N 端口 | p99 <300ms；无串扰 |

### 9.2 在线

- **单任务 debug（不计分）**：逐任务验证动作/相位/恢复；优先高步骤分/低成功率任务。
- **完整 32 任务评测**：只有离线/单任务过门才烧；每天最多一个时段；记录每任务成功率、步骤分、时间、延迟。
- **统计**：每任务 10 trials，单任务置信区间很宽；不要用一次单任务结果下结论。完整 32 任务 320 trials，才能看总平均的小幅提升。关键任务重复 3–5 次。
- **最佳轮次**：保留 2–3 个差异 checkpoint；用每日时段 A/B；最终提交最佳完整轮次；保留回退包。
- **预注册**：每个阶段先写 Go/No-Go；不做 post-hoc 挑指标。

### 9.3 消融顺序

1. 基线（无 DGE/相位/检索/恢复）
2. +DGE
3. +相位/随机起点
4. +成功/恢复
5. +检索/门控
6. +延迟优化/快慢兜底

每一步都保留 checkpoint；若某步在留出集/单任务上不过门，回退，不叠加。

## 10. 资源与时间（估算）

| 项 | 估算 |
|---|---|
| 团队 | 3–5 人：数据/管线 1–2、模型 1–2、部署 1、评测 1 |
| 训练算力 | 8–16×A100/H100；32 任务多任务微调 1–3 天/epoch（LoRA/部分微调可降）；3–5 epochs |
| 服务算力 | 3–5 张 GPU 服务 N≈10；每卡 2–4 端口 |
| 存储 | 原始数据 ~2–4TB；特征/索引 1–3GB；checkpoint 数百 GB |
| 时间 | 基线 2 周；DGE 2 周；相位/恢复 2–3 周；检索 2 周；部署 1–2 周；总计 6–8 周（可压缩到 4 周做基线+DGE+LAG，相位/检索为 stretch） |

## 11. 风险与回退

| 风险 | 影响 | 缓解 | 回退 |
|---|---|---|---|
| 检索绝对位姿不匹配 | 位置变化场景失败 | 相对动作 + 物体锚定 + 起点差门控 | 关检索，纯 VLA |
| 相位标签噪声 | 条件化/步骤分失真 | 平滑、最小驻留、人工检查 | 去掉相位条件，只用 VLA |
| 成功头误判 | 提前停止/乱恢复 | 保守阈值 + 连续确认 + 只在最终相位 | 关成功头，固定时间预算 |
| 合成数据伪影 | 泛化不升反降 | 小比例、逐类消融、真实片段优先 | 关该类增强 |
| 7B 延迟/队列 | 超时、抖动、可信度 | FP8/编译/固定 batch/兜底 | 降 T_a 版本/蒸馏/检索兜底 |
| 多端口状态串扰 | 评测错误 | 每端口 session/隔离/压测 | 一端口一进程 |
| 相机标定未知 | 深度/物体锚定失败 | 先验证；只用 2D/EE 几何 | 关深度，纯视觉 |
| 外部数据合规 | 成绩无效 | 只用允许的泛化数据并披露 | 只用官方数据 + 合成增强 |
| 任务关键步骤未知 | 步骤分优化偏 | 用内部相位代理；拿到 wiki 再映射 | 不针对步骤分做特殊优化 |
| 完整榜单未开 | 无法判断相对位置 | 用 runs 单任务 + 自建验证 | 以绝对成功率为目标 |

## 12. 合规与待核实

**合规**
- `reset()` 清 per-episode state；RAM 索引只读，不做在线学习/跨 episode 持久化（除非书面允许）。
- `metadata` 和每个 action 都带 `meta.token`；N 个端口从 8765 连续；端口状态隔离。
- 动作形状/dtype 严格按接口；pivot 零；不下肢移动；不接仿真器；不做测试场景复刻。
- 外部数据只用公开、可披露、面向泛化的来源；遵守规则。

**待核实**
- 逐任务关键步骤/步骤分权重（任务介绍 wiki 静态抓取失败；评分表 token 待验证）。
- N 的最终值、测试端 GPU/网络、相机内参/外参。
- 外部数据披露格式与“泛化性”边界。
- 跨 episode 记忆是否允许（默认不允许）。
- 完整榜单开放时间与总平均；当前只有 runs 片段。
- UnifoLM-VLA-0 权重/代码许可证与引用要求。

## 13. 来源（检索日 2026-12-08）

- 官网：https://unibot.unitree.com/
- Challenges：https://unibot.unitree.com/challenges.html
- Leaderboard：https://unibot.unitree.com/leaderboard.html
- Runs：https://unibot.unitree.com/runs.html
- 中文规则手册：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh
- FAQ：https://scnhkkqlu12w.feishu.cn/wiki/ZkSmwLaWOiTc0hkcZ2Ichciinid
- 任务介绍 wiki：https://scnhkkqlu12w.feishu.cn/wiki/XoHWwZq3Hi4yVlkX22ucWrmunOg
- 提交接口：https://github.com/unitreerobotics/unibot_submission
- 接口示例：https://github.com/unitreerobotics/unibot_submission/blob/main/example/example_policy.py
- 数据集合：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
- 数据 API：https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset
- 数据集示例：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup
- UnifoLM-VLA-0：https://github.com/unitreerobotics/unifolm-vla
- UnifoLM-VLA-Base：https://huggingface.co/unitreerobotics/UnifoLM-VLA-Base
- 赛事报道：https://zhizaozx.cn/articles/2qv-unitree-unibot-physical-ai-world-challenge.html
- 凤凰网报道：https://tech.ifeng.com/c/8ueO0H1KMK7

**注**：完整榜单当前显示 Coming Soon；runs 的 8 条记录来自搜索缓存渲染，直连可能被安全策略拦截。数据集总数按 32 个 `meta/info.json` 求和为 33,276 episodes / 169.28h，官方页写 32,000/169h，二者差异以官方口径为准、以实际数据为训练依据。

## 14. 一句话押注

**把 32 任务示范切成相位索引的可检索动作块，用可靠性门控与 VLA 融合，并用进度/成功验证驱动重试——这是把“步骤分不低但成功率低”的最后一步瓶颈转成成功率的直接杠杆，且完全落在现有 observation→action API 内。**
<!-- ARTIFACT:END -->