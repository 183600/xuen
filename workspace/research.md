# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 迭代 E（UniBot-V1 参赛策略研究；灵感词：多语言支持 / 参数高效微调）

> 检索日期：2026-12-30。迭代 D 的官方接口/数据事实（README §3 chunk 开环执行语义、LeRobot v3.0、32 任务/32,000 演示/169 h、found34 MCAP 先例、排行榜 Coming Soon）全部沿用，不重述；本轮新增的是方法学经典锚点（LoRA/QLoRA/DoRA/PEFT、多语言编码与改写一致性、适配器合并），未宣称新的 2026 官方事实。**I1–I16 全部保留**；本轮按新灵感词新增 **I17（多语言指令规范化与改写一致性，探针前置）** 与 **I18（PEFT-First 适配栈：适配器库+组合路由+合并部署，本轮押注）**，并修剪「每个候选/底座全参微调」「分语言独立模型副本」「热路径运行时翻译或 LLM 规范化」。

## 1. 证据与事实复核（增量 E）

### 1.1 沿用的一手事实（迭代 D 直读/API 核验，本轮未变）

- 接口：`get_action` 返回的整个 chunk 由评测器按 index 0 起开环执行，直到下一次调用；`action_chunk_size` 是我方 metadata 旋钮（反应下界↔占空比权衡，待 E0-6a 源码定论）。
- 数据：官方 32 任务为 LeRobot v3.0（parquet+AV1 30 fps、4 相机 480×640、Dex1 夹爪量程 5.5→0.0、EE 双参考系），LeRobot 工具链可零适配加载。
- 评测：真机评测在官方侧、机器人不可触、排行榜仍 Coming Soon；found34 证明官方 flight 数据可以 MCAP 合法留存并离线挖掘。
- 开放项（不做断言）：飞书规则手册仍未直读；README 未写明 chunk 执行与下一次推理是否流水线重叠；**官方评测指令的语言形态、是否含改写/多语言、数据集中的 language/task 字段结构本轮均未核实**。

### 1.2 本轮新增文献锚点（经典方法学，全部为已知公开工作）

- **PEFT 族**：LoRA（低秩增量 $\Delta W=BA$，[arXiv:2106.09685](https://arxiv.org/abs/2106.09685)）；QLoRA（4-bit 量化底座+LoRA，[arXiv:2305.14314](https://arxiv.org/abs/2305.14314)）；DoRA（权重分解式适配，[arXiv:2402.09353](https://arxiv.org/abs/2402.09353)）；AdaLoRA（自适应秩分配，[arXiv:2303.10512](https://arxiv.org/abs/2303.10512)）；PEFT 官方库（Apache-2.0，[huggingface/peft](https://github.com/huggingface/peft)）。
- **PEFT 的边界证据**：「LoRA Learns Less and Forgets Less」（[arXiv:2405.09673](https://arxiv.org/abs/2405.09673)）指出低秩适配在高难度域内拟合上可能弱于全参微调——这是本轮 H16 必须设「PEFT 与全参差距 >5 pt 即允许终版全参兜底」的直接理由。
- **适配器组合/合并**：Task Arithmetic（[arXiv:2212.04089](https://arxiv.org/abs/2212.04089)）；TIES-Merging（[arXiv:2306.01708](https://arxiv.org/abs/2306.01708)）——适配器库的可组合性与干扰矩阵有现成算子。
- **VLA 与语言条件**：OpenVLA 用 LoRA 微调 7B VLA（[arXiv:2406.09246](https://arxiv.org/abs/2406.09246)）；Octo 为多任务通用策略（[arXiv:2405.12213](https://arxiv.org/abs/2405.12213)）；RT-2 为语言条件动作模型（[arXiv:2307.15818](https://arxiv.org/abs/2307.15818)）；CLIPort 为语言条件操作的代表（[arXiv:2109.12098](https://arxiv.org/abs/2109.12098)）。
- **多语言表征与等价性**：mT5（[arXiv:2010.11934](https://arxiv.org/abs/2010.11934)）、XLM-R（[arXiv:1911.02116](https://arxiv.org/abs/1911.02116)）、LaBSE 跨语言句向量（[arXiv:2007.01852](https://arxiv.org/abs/2007.01852)）、回译做改写增广（[arXiv:1511.06709](https://arxiv.org/abs/1511.06709)）。

### 1.3 诚实记录（本轮）

- 未做新的官方页面直读；上一轮 D 的「Coming Soon/仅有 2 个 commit」等结论以 D 的日期为准。
- 本轮把「多语言」严格收窄为**指令语义的不变性/规范化问题**，不预设官方一定使用多语言提示；若 E0-13 探针显示指令被视觉策略忽略，I17 按预设修剪为纯诊断项。
- 本轮所有新假设均为可证伪设计，不引用未核验的 2026 数字来支撑结论。

## 2. 头部瓶颈拆解（E 版：D 的十条保留 + 一条细化）

1–10 保留（同迭代 D，不重述）：①多任务提示/长程阶段塌缩 ②训练/评测分布错配 ③180 s 墙钟+远程 API+8 机并发 ④相机/外观域偏移 ⑤执行器标定与接触精度 ⑥数据标注粒度粗+质量不均 ⑦干扰恢复缺失 ⑧chunk 边界与输出运动学病理 ⑨0.5–1 s 响应窗口没有响应动作 ⑩评测标尺问题（排行榜未开放、slot 稀缺、回放/官方口径未对齐）。

11. **（本轮细化，不另立新瓶颈）指令接口与适配成本**：32 任务 × 多阶段策略的底座适配，如果依赖每个候选/底座做全参微调，则在 1–2 卡预算下无法支撑 E0-9 横评与 I16 的版本级门禁；同时若策略对任务指令的措辞/语言敏感，则同一视觉场景下会出现「无视觉分布偏移却掉成功」的隐性失败。两条都指向同一个工程-统计问题：**用最小的可训练参数获得可控、可复用、可归因的任务适配**。

## 3. 灵感词落点与严谨定义

### 3.1 直觉解释（先给直觉）

- **多语言支持**：不是「在 30 Hz 热路径里塞一个翻译器」，而是**语义对齐**——把中文、英文、同义改写都映射到同一个规范任务模式（任务、阶段、目标物体、空间关系），训练期把多语言/改写当免费增广，并用一致性正则约束动作分布；部署期只喂一个规范提示。它同时是一个**诊断工具**：如果换种说法动作就崩，说明策略存在语言捷径而非真正理解任务。
- **参数高效微调**：不是「穷所以只能微调一点」，而是**把大模型适配变成模块化实验设施**——冻结底座，用低秩适配器承接任务/技能/域/语言/恢复等可复用知识；因为单个适配器便宜，E0-9 四底座横评、I16 的相邻变体选择、I13 的恢复专家才能在有限算力下变成可跑的对照实验；部署时合并适配器得到零推理开销。

### 3.2 严谨定义（再给定义）

- **指令语义等价**：设规范化函数 $C$ 把指令 $l$ 映射为结构化模式 $C(l)=(\text{task},\text{subtask},\text{objects},\text{spatial},\text{constraints})$。称 $l\sim l'$ 当且仅当 $C(l)=C(l')$（同一语言内改写与跨语言翻译都按此判定，避免把「左/右」「红/蓝」等目标语义误当可互换）。
- **改写一致性差异**：对策略 $\pi(a\mid x,l)$ 与等价对 $(l,l')$，定义
  $$D_\pi(l,l')=\mathbb{E}_{x\sim p_{\text{obs}}}\,d\!\big(\pi(\cdot\mid x,l),\,\pi(\cdot\mid x,l')\big),$$
  其中 $d$ 取动作分布/下一 chunk 动作向量的对称度量；评测集分成训练期见过的改写与**留出改写**两层。
- **PEFT 策略族**：冻结底座参数 $\theta_0$，可训练参数 $\phi$ 生成低秩增量 $\Delta_\phi$；$\pi_\phi(a\mid x,l)=\pi_{\theta_0+\Delta_\phi}(a\mid x,l)$。定义可训练比例 $\rho=|\phi|/|\theta_0|$。适配器库 $\{\Delta_k\}_{k=1}^K$ 经路由 $g_\pi(x,l)$ 组合：$\Delta_{\text{eff}}=\sum_k g_k\Delta_k$；部署合并算子 $M(\{\Delta_k\})$ 产出一个等效权重，使推理图与底座完全相同。
- **适配器干扰矩阵**：$I_{jk}=\text{Perf}(\theta_0+\Delta_j+\Delta_k)-\tfrac12[\text{Perf}(\theta_0+\Delta_j)+\text{Perf}(\theta_0+\Delta_k)]$，用于判定任务/技能适配器能否合并共存。

### 3.3 本轮可证伪假设（H1–H14 保留；新增 H15/H16）

- **H15（I17，多语言/改写一致性）**：E0-13 探针在 ≥2 个底座上可测出指令敏感性（即 $D_\pi>0$ 且指令消融改变动作）；在规范化+多语言/改写增广+适配器一致性正则后，留出改写/跨语言条件下的成功率相对规范提示下降 ≤2 pt，且训练开销增加 ≤15%。**若探针显示底座对改写不敏感（$D_\pi$ 近零或指令消融无影响），I17 立即降为诊断项并停止投入**。
- **H16（I18，PEFT 适配栈）**：在 I16 冻结套件上，LoRA（rank ≤16、全线性层）或 QLoRA 4-bit 达到全参微调成功率的 ≥95%，可训练参数 ≤2%、单卡 24 GB 内可训；合并后推理延迟相对底座 ≤+5%（目标 0 开销）；4–8 个技能适配器 + 路由在留出组合任务上相对单一多任务 LoRA ≥+3 pt，预测路由回收 oracle 路由增益的 ≥80%；跨适配器合并平均干扰 ≤2 pt。若最佳 PEFT 与全参差距 >5 pt，允许**仅终版模型**转全参微调并记录差距来源。

## 4. 本轮创新清单（E 版）

| ID | 创新点 | 灵感词/维度 | 优先级 | 本轮变化 |
|---|---|---|---|---|
| **I18** | **PEFT-First Adapter Stack**（LoRA/QLoRA 适配器库+技能/阶段路由+合并部署） | 参数高效微调 | **P1（新，本轮押注）** | 新增；制定「PEFT-First」纪律，E0-12 量化配方，直接支撑 E0-9/I16/I1/I13 |
| **I17** | **Multilingual Instruction Canonicalization & Paraphrase-Consistency Adapter** | 多语言支持 | **P2（新，探针前置）** | 新增；离线规范化+多语言改写增广+一致性正则；E0-13 不成立则修剪为诊断 |
| I1 | Phase+Intervention Policy | 结构+协作 | **P0 主押注** | 深化：实现形态定为「冻结底座+共享 LoRA+阶段/技能适配器+干预头」 |
| I16 | Frozen Benchmark & Substrate Sweep | 基准测试 | **P1（保留，本轮押注延续）** | 深化：四指标外加诊断项「改写一致性」；底座横评改为统一 PEFT 配方（E0-9/E0-12） |
| I10 | Rapid Prototyping Loop | 快速原型 | **P0** | 保留；吸收 PEFT 快速变体（单卡小时级）与多语言改写增广 |
| I3 | 夹爪量纲校准+接触状态机 | 标定+接口 | **P0 必做兜底** | 保留；Dex1 量程 5.5→0.0 锚不变 |
| I12 | Planner-in-the-Loop Trajectory Layer | 运动规划 | P1 | 保留，不受本轮影响 |
| I5 | 自适应分块+观测预测推测执行 | 结构+接口 | P1 | 保留；H14 不变 |
| I11 | Tool-Routed Control Plane | 工具调用 | P1 | 保留；路由成为 I18 适配器路由的复用基座 |
| I9 | Data Quality Flywheel | 数据质量 | P1 | 深化：多语言/改写增广数据的语义一致性质检（回译+LaBSE+人工抽检） |
| I8 | Mid-task Intervention Reflex | 人机协作 | P1 | 保留 |
| I15 | Real-Robot Slot Discipline | 真机评测 | P1 | 深化：pre-flight 增加提示/语言指纹；仅在 E0-13 证实语言可变时预注册语言切片 |
| I13 | RL Recovery Specialist | 强化学习训练 | P2 | 深化：恢复专家优先用 LoRA-RL 适配器而非全参 RL，降低算力与遗忘 |
| I14 | MCAP 遥测设施（外围） | ROS | P2 | 保留；在 `/router` 增加 adapter_id/rank/merge 版本留痕 |
| I2 | Calib-Canvas | 标定 | P2 | 保留；可作为一个域适配器候选（相机规范化 LoRA） |
| I7 | 深度/3D 验证（工具化） | 标定+结构 | P2 | 保留（I11 注册表内） |
| I6 | 辅助预训练 | 预训练 | P2 | 保留；若 H15 成立，将多语言指令增广接入预训练/课程 |
| I4 | 双流双臂专家 | 结构 | **观察池** | 维持 D 的僵化条件不变 |

**组合**：`I3+I10+I16 冻结套件（W1）→ E0-12 PEFT 配方 + E0-6a（W1）→ E0-13 指令探针 + E0-9 底座横评（统一 PEFT 配方，W2）→ I18 适配器库+I1 训练+I11 重构（W2–3）→ I12(a)+E0-7（W2）→ I15 pre-flight（首个 slot 前）→ I17（H15 成立且 E0-13 显示敏感才投入，W3）→ I12(b)(c)+I8（W3–4）→ I5 推测执行（W3 起）→ I13 LoRA-RL（W2–6 后台）→ I14 贯穿 → I4 观察池`。

## 5. 修剪记录（本轮增量）

- **修剪「每个候选/每个底座全参微调」**：建立 PEFT-First 纪律——E0-12 先验证 PEFT 配方；全参仅当 PEFT 与全参差距 >5 pt 时用于终版，且必须记录差距原因（容量/域差异/数据量）。依据：LoRA 可把 7B 级 VLA 适配压到单卡（OpenVLA 实践），而「LoRA 学得少但也忘得少」提示需要量化差距而非盲信。
- **修剪「按语言分别维护模型副本 / 运行时翻译器」**：多语言支持收敛为离线规范化 $C(l)$ + 适配器正则/增广；**热路径不引入任何翻译或 LLM 调用**（与迭代 C「LLM 不进回路」、迭代 D「热路径无 ROS」并列为架构原则）。
- **修剪「32 任务 32 个独立完整 checkpoint」**：改为共享底座 + 一个共享 LoRA + 少量技能/阶段适配器 + 阶段头；只在 E0-14 证明独立任务适配器有显著必要性时按需扩展，且必须通过干扰矩阵检查。
- **修剪「默认大 rank / 全模块 DoRA 网格搜索」**：E0-12 只在 1–2 个任务上做小网格（rank 8/16/32、q/v 对全线性、LoRA vs QLoRA vs DoRA），不通过则停止扩大搜索，避免算力被超参消耗。
- 保留迭代 B/C/D 全部修剪：ROS 2 进热路径、自建真机评测台、LLM 实时路由、全任务端到端 sim RL、从零 14B WAM、9B LLM 进 30 Hz 主循环、纯 sim 混训主提升、固定 32 步开环、现场标定板依赖、外部视频混训动作。

## 6. 下轮迭代入口（留给下一灵感词）

1. E0-12 结果：PEFT 配方（rank/模块/量化/DoRA）与单卡显存/耗时曲线 → E0-9 统一配方定版。
2. E0-13 结果：各底座指令敏感性 $D_\pi$ 与指令消融 → H15 去留（I17 升格/降诊断）。
3. E0-14 结果：适配器库规模、路由方式与合并干扰矩阵 → I18 架构定版（适配器数量与粒度）。
4. 承接 D 的开放项：E0-6a chunk 时序源码确认、R2S-Eval 式校准 v0、leaderboard 上线后的头部反转率/干扰崩溃率统计。

## 7. 来源汇总

**沿用（迭代 D 已入库，未在本轮重复核验）**
- 官方/接口/数据：挑战页 https://unibot.unitree.com/challenges.html ；排行榜 https://unibot.unitree.com/leaderboard.html ；提交仓库 https://github.com/unitreerobotics/unibot_submission ；HF 合集 https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ；LeRobot 数据卡 https://huggingface.co/datasets/unitreerobotics/G1_Dex1_ColorArrangement ；found34 仓库与 flights 数据集；unitree_sim_isaaclab；规则手册（飞书，仍未直读）。
- 方法学（迭代 D）：AutoEval/RoboArena/R2S-Eval/CI-MSE/Active Factor Eval/ArmnetBench/RoboDojo/ATOM-Bench/UMI-Bench/MolmoB0T/ROS 2 实时性四篇；以及迭代 A–C 的 TabTabTab/HubEgo-100K/InterventionBench/Science Robotics/组合泛化/Unitree 平滑滤波/cuRoboV2/ReKep/Humanoid World/RL×VLA 八篇/底座清单与 VLA-GAUGE。

**本轮新增（经典方法学锚点）**
- PEFT：LoRA https://arxiv.org/abs/2106.09685 ；QLoRA https://arxiv.org/abs/2305.14314 ；DoRA https://arxiv.org/abs/2402.09353 ；AdaLoRA https://arxiv.org/abs/2303.10512 ；PEFT 库 https://github.com/huggingface/peft ；LoRA 边界证据 https://arxiv.org/abs/2405.09673
- 合并/组合：Task Arithmetic https://arxiv.org/abs/2212.04089 ；TIES-Merging https://arxiv.org/abs/2306.01708
- 语言条件与 VLA：OpenVLA https://arxiv.org/abs/2406.09246 ；Octo https://arxiv.org/abs/2405.12213 ；RT-2 https://arxiv.org/abs/2307.15818 ；CLIPort https://arxiv.org/abs/2109.12098
- 多语言与等价性：mT5 https://arxiv.org/abs/2010.11934 ；XLM-R https://arxiv.org/abs/1911.02116 ；LaBSE https://arxiv.org/abs/2007.01852 ；回译增广 https://arxiv.org/abs/1511.06709

**本轮最大风险（一句话）**：多语言与 PEFT 都是效率/鲁棒性杠杆而非直接得分杠杆，若 E0-13 探针显示指令不影响策略且 E0-12 显示 PEFT 容量不足，则本轮新增投入可能只提升迭代速度而换不来榜单提升。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · 迭代 E（UniBot World Challenge 策略产物）

> 与想法区（迭代 E）配套；D 的官方事实与文献沿用，新增方法学经典锚点见想法区 §1.2/§7（检索日期：2026-12-30；本轮未做新一手页面核验）。
> 结论先行：**保留 I3+I10+I16 与 I1 主押注；本轮单点押注 I18「PEFT-First 适配栈」——把冻结底座 + LoRA/QLoRA 适配器库（共享适配器 + 技能/阶段适配器 + 合并部署）设为统一适配层，使 E0-9 四底座横评、I16 版本门禁、I1 训练与 I13 恢复专家都能在单卡 24 GB 下以小时级实验完成；同时新增 I17「多语言指令规范化 + 改写一致性」（探针前置，E0-13 不成立即修剪为诊断项）。修剪「候选/底座全参微调」「分语言模型副本」「热路径运行时翻译」。**

## 1. 基线事实卡（增量 E；未列出的沿用迭代 D）

| 项目 | 公开事实/方法学锚点 | 口径与注意点 |
|---|---|---|
| 官方事实（沿用 D） | 32 任务/32,000 演示/169 h；chunk 整段开环执行后重询；LeRobot v3.0（Dex1 5.5→0.0、4 相机 480×640）；排行榜 Coming Soon | 本轮未新核验；官方指令是否多语言/改写**未知** |
| 官方指令字段（待核实） | 数据集卡未确认 task/language 字段及措辞变体 | **E0-13 第一动作**：读 parquet schema 与 task 列；不要在未核实前假设「评测含多语言」 |
| PEFT 族 | LoRA 2106.09685；QLoRA 2305.14314；DoRA 2402.09353；AdaLoRA 2303.10512；PEFT 库 Apache-2.0 | 低秩可训练比例 ρ≤2%；LoRA 可能欠拟合高难度新域（2405.09673）→ 必须与全参对照 |
| PEFT 与 VLA 先例 | OpenVLA 7B 用 LoRA 微调（2406.09246）；Octo 多任务策略（2405.12213） | 证明路线可行；不代表本赛 32 任务上 PEFT 一定无损，H16 负责证伪 |
| 适配器组合 | Task Arithmetic 2212.04089；TIES-Merging 2306.01708 | 用于 I18 合并与干扰矩阵；合并后等效权重=底座推理图 |
| 多语言/等价性 | mT5 2010.11934；XLM-R 1911.02116；LaBSE 2007.01852；回译增广 1511.06709 | 仅作离线规范化/改写质检；部署热路径零语言模型调用 |
| 语言条件操作 | RT-2 2307.15818；CLIPort 2109.12098 | 说明指令可影响动作；指令是否被本赛策略实际使用需消融验证 |

## 2. 创新清单与评分（迭代 E）

| ID | 创新点 | 灵感词 | 优先级 | 预估收益 | 成本/周期 | 主要风险 | 结论 |
|---|---|---|---|---|---|---|---|
| **I18** | PEFT-First 适配栈（适配器库+路由+合并） | 参数高效微调 | **P1（新，本轮押注）** | E0-9/I16 实验吞吐 ×3–5；单卡 24 GB 可训 7B 级 VLA；合并后推理 0 额外开销 | 配方扫 1–2 GPU 日；适配器库 2–3 GPU 日 | 容量不足/路由错/合并干扰 | **本轮单点押注**；E0-12/E0-14 |
| **I17** | 多语言指令规范化+改写一致性 | 多语言支持 | **P2（新，探针前置）** | 改写/跨语言成功率下降 ≤2 pt；免费增广；早期发现语言捷径 | 探针 0.5–1 GPU 日；若正 2–3 天 | 指令被忽略/翻译漂移 | E0-13 决定升格或修剪 |
| I1 | Phase+Intervention Policy | 结构+协作 | **P0 主押注** | 成功率 +5–10 pt | 1–2 卡 2–3 周 | 阶段标签噪声 | 实现为底座+共享 LoRA+阶段/技能适配器 |
| I16 | 冻结基准与底座横评 | 基准测试 | **P1** | 迭代速度×3–5；回归拦截 100% | 套件 2 天+管道 2 天+横评 | 套件代表性/口径脱节 | 保留；底座横评统一 PEFT 配方；新增改写一致性诊断 |
| I10 | Rapid Prototyping Loop | 快速原型 | **P0** | 迭代×3–5 | 1–1.5 周 | 秩相关不足 | 保留；PEFT 变体小时级 |
| I3 | 夹爪量纲校准+接触状态机 | 标定+接口 | **P0** | 空抓 −50%；步骤分 +3–8 | 3–5 天零 GPU | 跨任务漂移 | 保留；Dex1 5.5→0.0 锚不变 |
| I12 | Planner-in-the-Loop Trajectory Layer | 运动规划 | P1 | 反转率 61–69%→<10% | (a) 3–5 天 | 过平滑伤接触 | 不变 |
| I5 | 自适应分块+推测执行 | 结构+接口 | P1 | 等效延迟 650→<50 ms | 1 周 | 陈旧动作 | 不变（H14） |
| I11 | Tool-Routed Control Plane | 工具调用 | P1 | 架构复利 | 3–5 天 | 预算失真 | 路由基座同时服务 I18 适配器路由 |
| I9 | Data Quality Flywheel | 数据质量 | P1 | held-out +≥3 pt | 1 周 CPU+1 卡 | 质量代理脱节 | 增广数据做语义等价质检 |
| I8 | Mid-task Intervention Reflex | 人机协作 | P1 | 干扰场景 ≥25% | 3–5 天 | 误报 | 不变 |
| I15 | Real-Robot Slot Discipline | 真机评测 | P1 | slot 利用率×3 | 协议 1 周 | 漏检/功效不足 | pre-flight 增提示指纹；语言切片按 E0-13 条件预注册 |
| I13 | RL Recovery Specialist | 强化学习训练 | P2 | 恢复 0%→≥50% | LoRA-RL 降本 | sim-real 差距 | 改为适配器级 RL |
| I14 | MCAP 遥测（外围） | ROS | P2 | 可归因 | 写库 2 天 | 写入抖动 | 增 adapter_id/merge 版本 |
| I2/I7/I6 | 相机规范化/3D 工具/辅助预训练 | 标定/结构/预训练 | P2 | — | 按需 | — | 保留 |
| I4 | 双流双臂专家 | 结构 | **观察池** | — | 冻结 | — | 维持 D 条件 |

**组合**：`I3+I10+I16 套件（W1）→ E0-12 + E0-6a（W1）→ E0-13 + E0-9（统一 PEFT 配方，W2）→ I18 库+I1+I11（W2–3）→ I12(a)+E0-7（W2）→ I15 pre-flight（首 slot 前）→ I17（若 H15 成立，W3）→ I12(b)(c)+I8（W3–4）→ I5（W3 起）→ I13 LoRA-RL（W2–6 后台）→ I14 贯穿 → I4 观察池`。

## 3. 新增创新点详述

### 3.1 I18 PEFT-First Adapter Stack（参数高效适配栈，P1，本轮押注）

**直觉**：把大 VLA 的适配拆成「冻结底座 + 少量可插拔低秩模块」；这样一台 24 GB 卡就能批量做对照，而不是每个想法都要一张 A100 跑全参。适配器按**任务技能/阶段/域**分工，路由复用 I11，部署时合并回底座权重，推理图不变、延迟不涨。

**与现有做法的差异**：
- vs 迭代 D 的「统一 LoRA 配方仅用于 E0-9 横评」：I18 把 LoRA 从一次性横评工具升级为**贯穿 I1/I13/I16 的运行时适配层**，并引入适配器库、组合路由、合并与干扰矩阵。
- vs 直接全参微调：单次实验成本从多卡天级降到单卡小时级；支持增量回归与回滚；避免多个候选互相覆盖。
- vs 单纯「每任务一个 LoRA」：共享适配器承载跨任务共性，技能适配器承载可组合技能，避免 32 个适配器在数据少时各自过拟合、也避免组合任务无适配器可用。

**设计（五层）**：
1. **底座与配方（E0-12 定版）**：在 UnifoLM-VLA-0 / MolmoAct(2) / WALL-OSS-1.0 / DreamZero 上选 1–2 个代表底座做小网格：LoRA rank {8,16,32} × 目标模块 {q/v vs 全线性} × {bf16 LoRA, 4-bit QLoRA} × {LoRA, DoRA}；含同数据全参对照。记录显存、训练时长、成功率、推理延迟，选默认配方写入 E0-9。
2. **适配器库（taxonomy）**：
   - `Δ_shared`：32 任务多任务共享 LoRA（主要容量）；
   - `Δ_skill[{pick,place,open,close,pour,wipe,...}]`：技能适配器，供组合任务路由；
   - `Δ_phase`：阶段（reach/grasp/transport/insert/release）可由阶段头直接路由或并入技能；
   - `Δ_domain`：相机/外观域适配器（与 I2 联动，仅在域偏移证据出现时训练）；
   - `Δ_lang`：多语言指令适配器（仅 H15 成立时训练，I17）；
   - `Δ_recovery`：I13 的恢复专家适配器（LoRA-RL）。
   初始上限 K=8 个适配器；扩展必须通过 E0-14 的干扰矩阵门禁。
3. **路由与组合**：每个 chunk 起始由 I1 阶段头/I11 路由选出 top-1 或 top-2 适配器（按 chunk 路由，不做逐 step 切换，避免抖动）；低置信时退回 `Δ_shared`。训练期可用 oracle 路由做上界、用预测路由做落地验证。
4. **训练**：多任务 SFT 先训 `Δ_shared`；技能适配器用技能分段数据微调（带 `Δ_shared` 冻结做基线或联合微调）；每个适配器保存独立 checkpoint 与元数据（数据切片、配方、hash），写入 I14 遥测版本。
5. **合并与部署**：部署前用 Task Arithmetic/TIES 将激活的适配器合并进底座副本；离线验证合并前后逐任务成功率和动作分布差异；合并后推理延迟必须与底座相同（无额外 LoRA 分支）。多适配器未合并只在调试/研究模式允许。

**落地步骤**：① E0-12 小网格（W1，1–2 GPU 日）；② E0-9 统一配方横评（W2）；③ 共享适配器训练（W2，I1 配套）；④ 技能适配器+路由+干扰矩阵（W2–3，E0-14）；⑤ 合并脚本与 CI 回归（W3，E0-15）。
**门禁（H16）**：PEFT ≥95% 全参成功率、ρ≤2%、单卡 24 GB；合并推理开销 ≤5%；技能库组合留出 ≥+3 pt（oracle）、预测路由回收 ≥80% oracle 增益；合并干扰 ≤2 pt。
**风险**：LoRA 在新域欠拟合（2405.09673）→ 与全参对照并保留终版兜底；技能路由错→置信回退共享适配器；合并干扰→干扰矩阵+逐适配器回归。

```python
# 4.1 E0-12 配方小网格（只跑代表性任务，避免算力被超参吞噬）
GRID = dict(rank=[8,16,32], targets=["qv","all_linear"],
            quant=["bf16","4bit"], variant=["lora","dora"])

def peft_recipe(base, data, cfg):
    if cfg.quant == "4bit":                      # QLoRA: 4-bit 冻结底座
        model = load_4bit(base, compute_dtype=bf16)
    else:
        model = load_bf16(base)
    for p in model.parameters(): p.requires_grad_(False)
    adapter = LoraConfig(r=cfg.rank, target_modules=targets(cfg.targets),
                         use_dora=(cfg.variant == "dora"))
    model = get_peft_model(model, adapter)
    assert trainable_ratio(model) <= 0.02          # ρ 门禁
    train(model, data)
    return model                                    # 单卡 24 GB 内完成

# 4.2 适配器库路由（按 chunk，不逐 step）+ 合并
def route_adapter(obs, instr, router, bank):
    p = router(obs, instr)                          # I1 阶段头/I11 路由
    if p.max() < CONF_TH: return bank["shared"]     # 低置信回退
    return [bank[k] for k in topk(p, 2)]            # 最多 top-2

def deploy_merge(base, active, method="ties"):
    merged = merge_adapter_weights(base, active, method)  # 离线一次性
    assert latency(merged) <= 1.05 * latency(base)  # E0-15 门禁
    assert action_divergence(merged, base)["eval"] <= 0.02  # 合并差异检查
    return merged
```

### 3.2 I17 Multilingual Instruction Canonicalization & Paraphrase-Consistency Adapter（多语言规范化，P2，探针前置）

**直觉**：如果官方评测用英文、数据里却有中文或不同措辞，或任务描述在阶段间变化，策略可能因「措辞」而非「视觉」失败。先做一个**探针**测策略是否真的在用指令；若在用，则离线规范化到统一模式，训练时用中英/改写对做增广和一致性约束；若根本不用，就停止投入，省下算力。

**严谨定义**：规范化 $C(l)=(\text{task},\text{subtask},\text{objects},\text{spatial},\text{constraints})$；等价对 $(l,l')$ 满足 $C(l)=C(l')$；一致性差异 $D_\pi(l,l')=\mathbb E_x\,d(\pi(\cdot\mid x,l),\pi(\cdot\mid x,l'))$。留出改写（未参与训练）单独评估。

**设计（四步，月/周级）**：
1. **E0-13 探针（先做，不做模型训练）**：读官方数据/README 的指令字段与示例（确认是否多语言/是否有改写）；对每个底座测：指令消融（空指令/随机指令）、同一指令 8 组改写（同语言）× 中英互译的 $D_\pi$ 与成功率差；输出「指令使用度」报告。若指令消融成功率和 $D_\pi$ 都不显著，**I17 降为诊断项**。
2. **离线规范化**：基于任务模板和受控词表（颜色/形状/左右/对象名）实现确定性 $C$；LLM/翻译只用于训练期生成候选改写与翻译，产出经回译+LaBSE+人工抽检三方核验；**不进入提交服务热路径**。
3. **训练期增广与一致性正则**：对等价对 $(l,l')$，在冻结底座上训练 `Δ_lang` 或并入 `Δ_shared`，损失
   $$\mathcal L=\mathcal L_{\text{action}}(\pi_\phi(x,l),a)+\mathcal L_{\text{action}}(\pi_\phi(x,l'),a)+\lambda\,\mathcal L_{\text{cons}}\big(\pi_\phi(x,l),\pi_\phi(x,l')\big),$$
   其中 $\mathcal L_{\text{cons}}$ 只施加在**语义等价**对上（避免把目标物/左右关系洗掉）；改写集合按 task 分层拆分 train/held-out。
4. **部署**：推理只使用规范化后的单一规范提示（语言由底座最强语言决定，E0-13 实测），无翻译、无语言检测分支；多语言能力体现为训练期鲁棒性与评测期对官方措辞变体的不变性。

**落地步骤**：探针 0.5–1 天（W1 与 E0-12 并行）；若 H15 有信号，则规范化器+增广+`Δ_lang` 训练 2–3 天（W3）；否则只保留规范化器与探针报告。
**门禁（H15）**：留出改写/跨语言成功率下降 ≤2 pt（相对规范提示）；训练开销增加 ≤15%；若探针显示指令不敏感则直接修剪。
**风险**：翻译/改写改变空间语义 → 受控词表+回译+LaBSE+人工抽检，只对确证等价的对施加一致性损失；策略忽略指令 → 探针先验、失败即停。

```python
# 4.3 规范化 + 语义等价对生成（全部离线）
CANON = {"red":"red", "红色":"red", "左":"left", "left":"left", ...}  # 受控词表
def canonicalize(l):
    s = parse_instruction(l)                    # 任务/阶段/对象/空间关系
    return (s.task, s.subtask, [CANON[o] for o in s.objects], CANON[s.spatial], s.constraints)

def build_paraphrase_pairs(instructions, heldout_tasks):
    pairs = []
    for l in instructions:
        for l2 in paraphrase_zh_en(l):           # 同义改写+中英互译
            if C := canonicalize(l) == canonicalize(l2):  # C(l)==C(l2)
                if labse(l, l2) >= 0.90 and backtrans_eq(l, l2):
                    pairs.append((l, l2, canonicalize(l)))
    return split_by_task(pairs, heldout_tasks)   # 留出改写不进训练

# 4.4 一致性正则（只训适配器，不训底座）
def consistency_loss(policy, x, l, l2, a, lam=0.1):
    p1 = policy.logits(x, l);  p2 = policy.logits(x, l2)
    return ce(p1, a) + ce(p2, a) + lam * sym_kl(p1.detach(), p2)
```

## 4. 关键伪代码：与既有系统的接线

### 4.1 I16 基准增加 PEFT 维度与改写诊断

```python
def run_suite_with_peft(policy_factory, suite=FREEZE):
    recs = []
    for t in suite.tasks:
        for ep in range(suite.n_eps):
            obs = mockfarm.reset(task=t, ep=ep, seed=hash2(suite.seed, t, ep))
            p = policy_factory(t)                      # 已载入合并后的适配器
            traj = rollout(mockfarm, p, deadline_s=180)
            recs.append(dict(task=t, ep=ep,
                success=traj.success, step_proxy=step_score(traj),
                rev_rate=fingerprint.rev(traj.actions),
                jerk=fingerprint.jerk(traj.actions),
                lat_p95=traj.latency_p95,
                # 新增诊断项（不设硬门禁直到 H15 成立）
                prompt_consistency=prompt_probe(p, t, heldout_paraphrases)))
    return report(recs)

def ci_gate_e(cur, prev, gates=GATES):
    fails = [k for k, v in gates.items() if violated(cur, prev, k, v)]
    if cur["adapter_merge_diff"] > 0.02: fails.append("merge_diff")
    if cur["trainable_ratio"] > 0.02:   fails.append("peft_ratio")
    benchlog.append(version=GIT_SHA, adapter_cfg=CUR_ADAPTER, report=cur, fails=fails)
    return not fails
```

### 4.2 E0-9 底座横评（复用 D 的四底座，统一 PEFT 配方）

```python
SUBSTRATES = ["UnifoLM-VLA-0", "MolmoAct", "WALL-OSS-1.0", "DreamZero"]
def substrate_sweep(suite=FREEZE, recipe=E0_12_BEST):
    out = {}
    for base in SUBSTRATES:
        check_license(base)                      # E0-9 逐项 license 核验
        p = peft_recipe(base, OFFICIAL_SUBSET, recipe)
        out[base] = dict(
            four_metrics=run_suite_with_peft(p, suite),
            instruct_probe=e0_13_probe(p),       # 语言/改写敏感性 + 指令消融
            vram_peak_gb=p.vram_peak, lat_p95=p.lat_p95)
    return rank_by(out, veto=["license_ok"])     # I1 底座决策
```

## 5. 实验设计与门禁（增量 E）

### 5.1 阶段 0 增补（第 1–2 周）

| 编号 | 内容 | 产出 | 通过标准 |
|---|---|---|---|
| E0-12（新） | PEFT 配方小网格（1–2 代表底座、2 任务、rank/模块/量化/DoRA + 全参对照） | 配方表+显存/耗时曲线 | PEFT ≥95% 全参或差距 ≤5 pt；ρ≤2%；单卡 24 GB |
| E0-13（新） | 指令探针：数据/README 指令字段核实；空/随机指令消融；8 改写×中英互译的 $D_\pi$ 与成功率 | 指令敏感性报告 | 测出是否指令敏感；给出 I17 去留结论 |
| E0-14（新） | 适配器库：共享 vs 技能×4–8、oracle vs 预测路由、Task Arithmetic/TIES 合并干扰矩阵（8 任务冻结套件） | 干扰矩阵+路由增益报告 | 组合留出 ≥+3 pt（oracle）；预测回收 ≥80%；干扰 ≤2 pt |
| E0-15（新） | 合并部署延迟/动作差异回归 | 合并回归报告 | 延迟开销 ≤5%；动作分布差异 ≤阈值 |
| E0-6a/E0-9/E0-10/E0-11 | 沿用迭代 D（chunk 时序、底座横评、pre-flight 注入、LeRobot↔MCAP） | 同 D | E0-9 统一改为 PEFT 配方 |

### 5.2 阶段 1 门禁（第 2–4 周）

- **H15（I17）**：见想法区 §3.3；不成立→修剪为诊断项，不进入 I1 主干。
- **H16（I18）**：见想法区 §3.3；任一失败→回退全参仅用于终版并记录容量缺口。
- H1–H14 门禁全部维持（迭代 B/C/D §5）。

### 5.3 阶段 2 真机（第 4–8 周）

- 适配器库与合并版本进入 I15 pre-flight：pre-flight 除 D 的五项外，增加**提示/语言指纹**（记录官方评测看到的指令措辞与语言；若官方提示形态与预期不符，触发预注册检查而非临时改模型）。
- 若 E0-13 证实指令存在语言/措辞变化，则首个 slot 预注册一个「规范提示 vs 原始提示」小切片；若否，不在 slot 浪费语言实验。
- I12/I8/I13 真机判读继续遵循 D 的配对交错与预注册功效协议。

## 6. 资源、许可与时间表（增量 E）

| 项目 | 需求 | 说明 |
|---|---|---|
| 计算 | E0-12：1–2 GPU 日；E0-13：0.5–1 GPU 日；E0-14：2–3 GPU 日；E0-9 由全参多卡降为单卡 PEFT 横评 | 相比 D 显著降本；全部在单卡 24 GB 预算内设计 |
| 数据 | 官方 32 任务 LeRobot v3.0 子集；E0-13 指令改写集（离线生成+人工抽检 10%）；冻结套件自产 | 不依赖外网服务；翻译/改写生成须用本地模型或人工并记录来源 |
| 许可 | PEFT Apache-2.0；bitsandbytes MIT（若用 QLoRA）；LoRA/DoRA 论文方法可复现；四底座 license 逐个核验；LeRobot Apache-2.0 | 提交镜像依赖清单在 D 基础上只增加必要项，需与 §规则核验 |
| 时间 | W1：E0-12+E0-6a+I16 套件；W2：E0-13+E0-9(PEFT)+I12(a)；W2–3：I18 库+I1+I11；W3：E0-14/E0-15（若 I17 成立同步）；slot 前一周：I15；W3 起：I5；W2–6：I13 LoRA-RL | 每阶段门禁见 §5 |

## 7. 风险登记（增量 E）

| 风险 | 影响 | 应对 |
|---|---|---|
| PEFT 容量不足（LoRA 学得少） | 成功率低于全参 | E0-12 设全参对照；差距 >5 pt 时仅终版全参兜底并记录原因；先试 DoRA/全线性/更高 rank |
| 技能/阶段路由错误 | 用错适配器导致灾难性动作 | 按 chunk 路由、低置信回退 `Δ_shared`；oracle vs 预测路由门禁；slot 预注册对比 |
| 适配器合并相互干扰 | 合并后某任务退化 | E0-14 干扰矩阵 ≤2 pt；TIES/任务算术；逐适配器回归；保留未合并调试模式 |
| 合并/未合并推理开销 | 延迟 p95 恶化触碰 §6 可信度 | 部署一律合并；E0-15 延迟门禁 ≤5%；未合并只用于离线 |
| 指令探针无信号（策略忽略语言） | I17 投入浪费 | E0-13 先做；$D_\pi$ 近零或消融无差异即修剪为诊断项 |
| 翻译/改写改变空间语义 | 训练噪声、错误一致性约束 | 受控词表+回译+LaBSE 0.90+人工抽检；只对确证等价对施加一致性损失；留出改写评测 |
| 热路径偷渡翻译/LLM | 违反架构原则、延迟爆炸 | 规范化纯离线；CI 检查提交镜像依赖与运行时调用 |
| QLoRA 4-bit 精度下降 | 成功率掉点 | E0-12 与 bf16 LoRA 对照；差距 >2 pt 则不用量化训练 |
| 适配器库过拟合/泄漏 | 基准虚高 | 冻结套件+留出改写+按任务留出组合；套件轮换（沿用 I16） |

## 8. 本轮押注（一句话）与最大风险

**本轮最值得押注的创新点：I18「PEFT-First 适配栈」——用冻结底座 + 低秩适配器库（共享+技能/阶段+合并部署）把 E0-9 四底座横评、I16 版本门禁、I1 主押注与 I13 恢复专家统一到单卡小时级可证伪实验；I17「多语言指令规范化+改写一致性」作为探针前置的条件项，成立才投入、不成立即修剪。**

**本轮最大风险（一句话）**：多语言与 PEFT 都是效率/鲁棒性杠杆而非直接得分杠杆，若 E0-13 探针显示指令不影响策略且 E0-12 显示 PEFT 容量不足，则本轮新增投入可能只提升迭代速度而换不来榜单提升。
<!-- ARTIFACT:END -->
