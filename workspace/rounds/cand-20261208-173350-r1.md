# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UniBot World Challenge · 灵感循环第 2 轮（状态估计 / 创新点挖掘 / 产学研合作）

**本轮日期**：2026-12-08  
**循环状态**：第 2 轮。第 1 轮 `CPR-1` 保留为基线；本轮按新证据整体升级，不继承未经核实的接口与规则。  
**一句话结论**：榜首仍低于 30%，说明继续堆动作生成模型的边际收益有限；真正的缺口是策略缺少一个**可校准、可主动消歧的任务状态估计器（TSE）**。把 TSE 与**主动状态消歧（ASR）**、**最小后缀修复（MSR）**组合，外挂在强基座上，是本轮最值得押注的方向。

---

## 0. 本轮新增核实与修正

### 0.1 硬事实

| # | 事实 | 数值 / 要点 | 来源 |
|---|---|---|---|
| F1 | 榜单天花板 | 前八仍为 29.7 / 28.5 / 27.9 / 25.9 / 23.5 / 22.8 / 22.6 / 20.5；第一名 MolmoAct2/DexHacker 29.7% / 39.0，第二名 WALL-OSS-0.5 28.5% / 38.9 | [S1] |
| F2 | 赛事规模 | 32 项桌面任务；32,000 段演示；169 小时；Unitree G1；12 容易 / 12 中等 / 8 困难 | [S2] |
| F3 | 评分结构 | 每任务 2–5 个顺序评分步骤；步骤分 20/25/30/40/50；单次时限 180 s；超时按失败计 | [S2][S3] |
| F4 | 评测规则 | 单一模型完成全部 32 任务；每任务 10 次，5 类泛化各 2 次；平均成功率主排名，平均步骤分 tiebreak，再按提交时间 | [S3][S4] |
| F5 | 观测维度 | 43 维：左右臂 7+7、左右 EE 6+6、左右夹爪 1+1、`lower_body` 15；4 路相机；**无 torque / force / tactile** | [S5] |
| F6 | 任务扰动 | 30/32 任务有 `human_1_note`，30/32 有 `human_4_note`；T31 `pencil_case` 与 T32 `syring_water` 没有 | [S6] |
| F7 | `human_4` 的真实含义 | 不总是“完成后破坏”：HangCup 是“杯子向右”、Toolbox 是“胶带向右”等空间扰动；FoldTowel 是“翻开”、ZipUp 是“拉开”等回退；T12 是“中途把锁拿走”等移除 | [S6] |
| F8 | 提交接口 | `metadata` / `get_action` / `reset`；`control_space` 为 `joint` 或 `ee`，互斥；`obs_delta_indices` 同时选择观测与堆叠时序；`action_chunk_size ≥ 1` | [S5] |
| F9 | 多机器人 | README 明确 N 个机器人使用从 `8765` 开始的连续端口；每个端口必须有独立的 episode 状态；评测会记录延迟、动作统计规律性与异步行为 | [S5] |
| F10 | 数据 | 32 个 LeRobot v3.0 数据集；HF 集合逐项合计 33,282 episodes；官方写约 32,000；HangCup 1,043；全部为成功演示；无 force/torque 字段 | [S7][S8] |
| F11 | 公开强基座 | `UnifoLM-WLA-1.0`：6B、约 2,500 小时真机数据、64 任务、Apache 2.0、54 维动作 / 60 维状态、SE(3) 相对动作、30 步 chunk、LoRA | [S9] |
| F12 | 公开复现 | LingBot-VLA 2.0 LoRA：6.3B、33,276 episodes、joint 相对动作、约 0.35 s/chunk；GR00T N1.7：3B、录制 EE 比关节滞后 10 帧 / 333 ms、需 FK、每 8 步重推理；muscle-memory：仅本体+语言、夹爪 stall 接触原语 | [S10][S11][S12] |

### 0.2 对第 1 轮判断的修正

| 第 1 轮判断 | 第 2 轮证据 | 影响 |
|---|---|---|
| `human_4` 主要是“完成后破坏” | 大量注记是空间扰动，部分才是回退/移除 | 不能只做破坏监控；要估计“完成状态是否偏离”，并区分位移、回退、移除 |
| SGP 用评分谓词即可 | 同一谓词在物体被平移后可能仍为真，但评分要求位置正确 | 谓词下面必须有**度量物体状态**（位姿、速度、关节角、包含关系） |
| HSC 作为独立课程 | 32 个数据集全是成功轨迹，没有失败/扰动数据 | HSC 不能独立成立；改为 OFS 数据协议 + MSR 最小修复 |
| WSM 作为独立世界模型监控 | DreamZero 14B / 7 Hz，成本高；TSE 只需要任务相关状态 | WSM 降级为 TSE 的 dynamics residual 头 |
| KAR 与 LAC 分开 | 动作表示、FK、chunk、端口并发是同一个部署契约 | 合并为 ASC，减少接口碎片 |
| BIC 作为独立创新点 | 双手任务重要，但公开基座已大量使用相对动作；单独做跨臂注意力收益不确定 | 不作为主押注；相对协调并入 ASC，恢复中用 SSR |
| 观测状态 46 维 | 挑战观测为 43 维（7+7+6+6+1+1+15） | 所有状态适配、归一化、FK 校验按 43 维重写 |
| 单机器人 `8765` | README 要求 N 个连续端口、每端口独立状态 | wrapper 必须无全局可变状态；多端口并发要可重入 |

### 0.3 新证据的指向

- **头部方案的动作生成已经很强，但任务状态是隐式的**：MolmoAct2 一次规划 10–30 步并开环执行；WALL-OSS-0.5 在可变形/精细接触零样本任务上仍低于 20%；GR00T 需要 FK 修正 EE 滞后；DreamZero 用 14B 世界模型换泛化，但 7 Hz 的成本不适合作为第一版。
- **状态估计已经可以被做得很轻**：MetricBridge 用冻结 VLA 特征训练 17M 状态读出，把失败与“被抓物体位姿”关联；VOKE 估计物体运动学；CoPRE 在 G1 上用纯本体做到 82.2% 接触召回；BayesContact 用粒子信念 + 信息增益探测把插入提升约 30%；CaPTURe 用 conformal 不确定性做接触感知。
- **缺的不是单个模块，而是组合**：公开工作分别做物体状态、接触、进度、主动探测，但没有人把它们组织成“挑战赛 rubric + 人类扰动 + 最小修复”的闭环。这个组合就是本轮创新点。

---

## 1. 从“恢复”升级为“任务状态估计”

### 1.1 失分结构

榜首成功率 29.7%、步骤分 39.0，步骤分系统性高出约 9 分。结合 2–5 个顺序评分步骤，可以把失分拆成五类：

| 失分 | 观测证据 | 需要的状态 |
|---|---|---|
| 长程步骤复合误差 | 步骤分高、成功率低；前一步失败吞掉后续分 | 评分步骤进度 `g`、完成不变量 |
| 接触密集任务失败 | 无 force/torque；零样本可变形/插入任务低于 20% | 接触信念 `c`、滑移/卡住 |
| `human_1` 早段/过程扰动 | 抓取前或步骤中物体被移动（“杯子向后”“水果向前”“抓电池后动绿盒”） | 扰动时刻的物体位姿 `x`、当前步骤状态 |
| `human_4` 后段扰动 | 空间平移、回退、移除混合 | 状态偏差 `d`、人类事件类型 `h` |
| 动作/部署契约不一致 | EE 滞后 333 ms；joint/ee 互斥；N 端口并发 | 运动学状态、动作状态一致性 |

### 1.2 形式化

把任务相关状态写成因子化变量：

```text
S_t = (x_t, c_t, g_t, d_t, h_t)

x_t : 物体度量状态（SE(3) 位姿、速度、关节/拉链角度、包含/支撑关系）
c_t : 接触状态（free / contact / slip / stall / missed）
g_t : rubric 进度（第几步、每步置信度、完成不变量）
d_t : 动力学残差（实际观测与动作条件预测的偏差）
h_t : 人类事件（none / spatial_shift / undo / removal / unknown）
```

策略不再只依赖 `π(a | o)`，而是维护信念：

```text
b_t = P(S_t | o_{1:t}, a_{1:t}, l)
π(a | o, b) = BasePolicy(o) + Gate(b) + Repair(b)
```

其中 `l` 是语言/任务条件。关键点不是预测未来视频，而是估计**当前任务是否在正确的物体状态、接触状态和评分步骤上**。

### 1.3 为什么不是“再大 2B”

- 前八名路线不同、规模不同，却都低于 30%；DM0/Spirit 在别的榜很强，在 UniBot 只有 23.5/25.9，说明跨基准迁移有折扣。
- 头部模型的动作生成本身不是主要瓶颈；它们缺少的是对“是否抓住、是否插进、是否被移动、是否还差一步”的显式判断。
- 一个 17M–100M 的状态读出 + 轻量恢复层，成本远低于再训 7B–14B 基座，而且可以直接外挂、可消融、可解释。

---

## 2. 创新点清单（8 项）

### 2.1 总览

| ID | 创新点 | 一句话 | 来源 | 预期收益（假设） | 成本 | 主要风险 | 依赖 |
|---|---|---|---|---|---|---|---|
| I1 | **TSE-2** Task-State Estimator | 从冻结 VLA 特征/视觉+本体中读出因子化任务状态与校准不确定性 | 新核心 | 为恢复提供可靠触发；间接 +2–5 pp | 1–2 GPU·天；17M–100M | 标签噪声、特征不可用 | 无 |
| I2 | **ASR** Active State Resolution | 在高不确定性时用安全小动作主动消歧，而不是盲目重试 | 新核心 | 插入/关节任务 +2–4 pp | 轻量策略/规则 | 探测破坏状态、耗时 | I1 |
| I3 | **MSR** Minimal Suffix Repair | 找到最早失效评分步骤，只重做最小后缀 | 新核心 | `human_4` 子集 +3–6 pp | 规则 + 检索 | 最早步骤判错 | I1+I4 |
| I4 | **RPG-2** Rubric Progress Graph | 把评分步骤建成带前置/效果/不变量的图，区分位移、回退、移除 | 升级 SGP | 步骤分 +2–5 | 1 GPU；检测器/VLM | 遮挡、谓词不一致 | I1 |
| I5 | **PFP-2** Proprioceptive Force Proxy | 无传感器接触信念，带不确定性与任务校准 | 升级 PFP | 接触子集 +1–3 pp | <1 GPU·天；<1M | 跟踪误差误报 | I1 |
| I6 | **SSR** State-conditioned Skill Retrieval | 按估计状态从 33k 成功演示中检索后缀，作为恢复提议 | 新 | 恢复成功率 +1–3 pp | 向量索引；CPU/1 GPU | 成功数据流形外 | I1+I3 |
| I7 | **ASC** Action–State Contract | 统一相对动作、6D rotation、FK、joint/ee、chunk、N 端口 | 合并 KAR+LAC | 稳定性 +1–2 pp | 无训练，工程 | URDF/端口不一致 | 无 |
| I8 | **OFS** Open Failure-State Dataset | 产学研共建 50–200 条扰动/失败状态数据与标注协议 | 新生态 | 长期收益；本轮可选 | 数据工程 | 参赛规则未核实 | 无 |

> 预期收益是待验证假设，不是承诺。所有数字都必须通过离线校准 + 单任务通道 + 32 任务 A/B 证伪。

### 2.2 修剪矩阵

| 旧模块 | 本轮处理 | 理由 |
|---|---|---|
| PFP | 升级为 **PFP-2**，成为 TSE 的接触头 | 接触是状态因子，不应独立成层 |
| SGP | 升级为 **RPG-2**，加入度量状态与图结构 | 纯谓词无法区分“平移后仍为真” |
| CPR | 升级为 **CPR-2**：TSE + ASR + MSR 的 wrapper | 恢复规则需要状态信念驱动 |
| HSC | 拆入 **OFS + MSR** | 无失败数据，独立课程不成立 |
| WSM | 并入 **TSE dynamics residual** | 不需要 14B 世界模型，只要任务相关残差 |
| KAR | 并入 **ASC** | 动作表示与 FK 是同一契约 |
| LAC | 并入 **ASC** | 延迟、chunk、N 端口是同一部署问题 |
| BIC | 不独立立项 | 相对协调放入 ASC，恢复提议用 SSR |
| TAM / VEX-T / SBM-E 等 | 继续删除 | 无官方依据或与桌面任务无关 |

---

## 3. 核心创新点详述

### I1 · TSE-2：因子化任务状态估计器（本轮主核心）

**动机**  
公开工作已经证明任务状态可以从廉价信号中读出，但挑战赛头部方案没有显式使用它。MetricBridge 用冻结 VLA 特征训练 17M 读出，说明视觉-语言表征里已经含有物体状态；VOKE 证明物体运动学可以单独估计；CoPRE 证明纯本体接触可用；BayesContact/CaPTURe 证明不确定性对插入任务有价值。把这些证据组合起来，就得到一个低成本、可校准、可解释的 TSE。

**与现有做法的差异**
- 不是训练完整世界模型，也不是再训一个 VLA；只估计与评分相关的因子。
- 不是单个分类器，而是 `x / c / g / d / h` 五个头，共享时序编码器。
- 输出**校准后的分布/协方差**，不是单个分数；下游 gate 用不确定性，不只看均值。
- 支持两种部署：
  - **Mode A（自部署）**：冻结基座中间层视觉 token + 本体 token，训练轻量读出；
  - **Mode B（远程 API）**：用独立视觉编码器（DINOv2/SAM 类）+ 本体 + 相机几何，不假设能拿到基座特征。

**可行性**
- 17M–100M 读出即可；30 fps 数据，5–10 Hz 状态更新足够。
- 33,282 条成功演示可做自监督未来状态预测、掩码状态建模、rubric 步骤分类。
- 物体度量状态可用 VOKE/检测/深度做伪标签；接触用 PFP-2 规则；进度用 rubric 图；残差用动作条件预测。
- 失败/扰动状态标签不足，用仿真注入 + 小规模真机采集补；不把 OFS 作为硬依赖。

**资源**  
1–2 张 GPU；17M–100M 参数；推理 10–30 ms（不含大视觉骨干）；可与基座共用 GPU，分时运行。

**最小落地步骤**
1. 解析 43 维状态、4 路相机、语言与 32 任务 rubric；建立 episode-level 划分。
2. 用检测/深度/VOKE 生成物体位姿与关系伪标签；用 PFP-2 生成接触伪标签；用任务 JSON 生成进度标签。
3. 训练共享时序编码器 + 五个头；加入未来状态预测与掩码重建辅助任务。
4. 在留出任务上测位姿误差、接触 AUROC、进度准确率、ECE；做温度缩放/等渗回归。
5. 接入 wrapper，先只记录不触发；确认不确定性可用后再驱动 ASR/MSR。

**风险**
- 远程 API 不给中间特征：Mode B 用独立编码器，性能下降但可运行；不要把 Mode A 当成唯一路径。
- 物体状态标签噪声：用多源伪标签 + 小规模人工校验；只在高置信区域训练。
- 分布偏移：按任务/阶段校准，使用相对状态而非绝对坐标；保留 `unknown`。
- 延迟：TSE 异步更新，gate 使用最近 belief；不阻塞基座动作。

---

### I2 · ASR：主动状态消歧（本轮共同主押注）

**动机**  
被动估计在遮挡、透明物体、细长物体、被人类移动后会出现多峰信念：到底是“没抓住”还是“抓住了但物体滑了”？是“插头没对准”还是“插口被移动了”？盲目重试会浪费时间，甚至把已拿到的分弄丢。BayesContact 用信息增益探测提升插入约 30%，说明“为了知道而动作”是有效范式；挑战赛没有力传感器，但可以用视觉、夹爪开合、微退、微抬、轻推等安全动作收集信息。

**与现有做法的差异**
- 不是随机重试，也不是固定恢复序列；而是**在信念多峰时选择信息量最大的安全动作**。
- 探测动作有明确预算、风险约束和终止条件；不会在已完成步骤后乱动。
- 探测结果回写 TSE，形成“估计—探测—再估计”的闭环。
- 与 MSR 分工：ASR 解决“不知道现在是什么状态”，MSR 解决“知道状态退化了，怎么最小修复”。

**可行性**
- 动作原语少：观察、微退、重接近、夹爪开合测量、微抬、轻推、重对准。
- 可用离线数据训练一个小的 probe selector（contextual bandit / 监督学习），也可以先用规则。
- 5–10 Hz 的 TSE + 30 Hz 控制足够；探测动作持续 0.2–1.0 s。
- 不需要额外硬件；所有动作都在官方 joint/ee 空间内。

**资源**  
规则版几乎零训练；学习版 1 GPU·天；推理 <1 ms；探测预算每 episode 2–4 次。

**最小落地步骤**
1. 定义高不确定性触发：熵、top-2 margin、接触/进度头冲突、残差突增。
2. 定义安全探测库与前置条件（不破坏已完成状态、不超工作空间、不超时）。
3. 用离线回放/仿真估计每个探测的期望信息增益、耗时、风险；训练 selector 或写规则。
4. 在插入/关节任务（PlugCharger、PlugInEthernet、Unlock、ZipUp、Syringe）上 pilot。
5. 与“随机重试”“固定恢复”做 A/B，记录成功率、信息增益/秒、破坏率。

**风险**
- 探测把物体推得更远：限制力/位移，优先用非接触观察；轻推只用于可恢复物体。
- 探测耗时：每次设上限，全局预算；高置信时禁用。
- 信息增益估计不准：用离线校准 + 在线 bandit 更新；保留规则兜底。
- 任务相关：先覆盖 8 个接触/关节任务，不追求 32 任务通用。

---

### I3 · MSR：最小后缀修复

**动机**  
`human_4` 不是简单的“破坏”：HangCup 被向右移动，可能只需要重新对准；FoldTowel 被翻开，需要重做折叠；Toolbox 的胶带被移动，可能只需重放当前步；T12 的锁被拿走，需要重新抓取。全任务重做既慢又可能把已完成的分弄丢。评分步骤只有 2–5 个，完全可以在 rubric 图上做“最早失效步骤”定位，只修复后缀。

**与现有做法的差异**
- 不是“检测到异常就从头再来”，而是**在评分图上前向/后向推理**，找最早不满足的前置条件。
- 区分三类事件：
  - `SPATIAL_SHIFT`：物体还在，关系未回退 → 重新对准/放置；
  - `UNDO`：完成状态被逆转 → 从最早失效步骤重做；
  - `REMOVAL`：物体不在 → 重新获取，再决定后缀。
- 修复动作可以由基座重新提示执行，也可以由 SSR 检索成功后缀；TSE 负责验证修复后状态。

**可行性**
- 32 个任务 JSON 已给出评分步骤；任务页有 5 段示范（推断对应 5 类泛化），可用于校准。
- 规则版不需要训练；SSR 版只需向量检索。
- 单任务测试通道可先验证 8 个代表性任务。

**资源**  
CPU 规则 + 检索；1 GPU 仅用于特征/检测；每 episode 修复预算 1–3 次。

**最小落地步骤**
1. 为 32 任务建立 rubric DAG：步骤、前置条件、效果、完成不变量。
2. 用 TSE 的 `g/x` 判断最早失效步骤；输出 `repair_from(k)`。
3. 实现三类修复模板；先用基座重新提示，再接 SSR。
4. 在 FoldTowel、ZipUp、HangCup、Toolbox、PlugInEthernet 上做离线回放与真机 pilot。
5. 与“全任务重做”“不修复”比较成功率和步骤分。

**风险**
- 最早失效步骤判断错：保守回退到更早一步；限制连续回退次数。
- rubric 与评测器不完全一致：用官方步骤文本 + 视频校准；只在高置信时触发。
- 修复破坏其他已完成步骤：修复前检查不变量，修复后复验。

---

### I4 · RPG-2：Rubric Progress Graph

**动机**  
第 1 轮的 SGP 只把评分步骤编码成谓词合取，无法处理“物体被平移但谓词仍为真”的情况。RPG-2 把每个步骤建成带前置条件、效果和不变量的图，并把谓词落到度量状态上。

**与现有做法的差异**
- 图结构：`step_k` 有 `pre_k`、`effect_k`、`invariant_k`；步骤之间有依赖。
- 进度不是单个分类器，而是图上的信念传播；支持“部分完成”“被回退”“被移动”。
- 与 TSE 的 `x` 共享物体状态，不重复造感知。
- 支持 `human_1` 早段/过程扰动：执行前或当前步骤中检查前置条件，不满足则先对齐或调整。

**可行性**
- 32 任务 JSON 直接给出步骤与分值；用检测/深度/VLM 兜底。
- 5–10 Hz 更新；每步置信度 + 完成不变量。
- 代表性谓词：`grasped`、`on`、`in`、`closed`、`inserted`、`upright`、`aligned`、`placed`、`zipped`、`poured`。

**资源**  
1 GPU 检测器/小 VLM；32 套任务图；伪标签来自演示与任务 JSON。

**最小落地步骤**
1. 建 32 任务 DAG 与谓词表；先覆盖 8 个接触/双手任务。
2. 用 TSE 的物体状态计算谓词；低置信时调用小 VLM。
3. 标定 `τ_done`、`τ_drop`、连续帧数；输出 `I(t)`。
4. 接入 MSR：`I(t)` 下降 → 最早失效步骤 → 最小修复。
5. 在 `human_4` 注记任务上做离线回放。

**风险**
- 透明/反光/细长物体检测不稳：多视角、腕部近景、深度、时序跟踪。
- 误报导致无意义修复：高置信 + 连续帧 + 迟滞 + 预算。
- 谓词与评测器不一致：保守触发，使用官方步骤文本校准。

---

### I5 · PFP-2：带不确定性的无传感器接触信念

**动机**  
官方没有力/触觉，但接触密集任务占比高；CoPRE 在 G1 上纯本体接触召回 82.2%，muscle-memory 的夹爪 stall 规则已在 UniBot 数据上验证。第 1 轮的 PFP 是二值事件；本轮把它升级为 TSE 的接触头，输出分布与不确定性。

**与现有做法的差异**
- 输入融合：关节跟踪误差、夹爪指令/测量、腕部视觉光流、`lower_body` 扰动、任务阶段。
- 输出：`P(contact)`、类型分布、物体宽度估计、认知不确定性。
- 任务校准：按任务设阈值与迟滞；软/薄物体用视觉交叉验证。
- 与 ASR 联动：接触不确定 → 主动闭合/微抬/观察，而不是直接重抓。

**可行性**
- 30 Hz 数据；stall 规则已验证；小 TCN <1M；CPU <1 ms。
- 伪标签：夹爪闭合稳定 + 宽度大于最小夹持宽度 + 演示阶段；视觉光流校验。

**资源**  
<1 GPU·天；<1M 参数；无额外传感器。

**最小落地步骤**
1. 提取 `q_cmd/q`、夹爪、腕部视频、任务阶段。
2. 生成接触/滑移/卡住伪标签；按任务校准宽度阈值。
3. 训练 TCN 多任务头；留出任务测 AUROC/F1/ECE。
4. 接入 TSE 接触因子；先记录，后驱动 ASR/MSR。

**风险**
- 控制器滞后被误判为接触：稳态误差、任务校准、视觉交叉。
- 软物体 stall 不明显：视觉 + 阶段先验。
- 伪标签噪声：高置信训练、保留 `unknown`。

---

### I6 · SSR：状态条件技能检索

**动机**  
32,000+ 成功演示是宝贵资产，但没有失败数据。SSR 不直接模仿失败，而是把当前估计状态映射到成功演示中的相似状态，检索可执行的后缀，作为恢复提议。这样能把“恢复”转化为“回到成功流形”。

**与现有做法的差异**
- 索引键不是任务 ID，而是 `(task, x, g, c)` 状态特征；支持同一任务不同初始扰动。
- 检索的是**后缀**，不是整条轨迹；与 MSR 的最早失效步骤对齐。
- 只作为提议，必须经 TSE 验证与安全约束；不替代基座。
- 成功数据流形外时返回空，交回 ASR/规则。

**可行性**
- 33,282 条 episodes；状态特征可用 TSE 的物体位姿/关系/进度。
- FAISS/Annoy 索引；CPU 检索 <5 ms；无需训练或轻量对比学习。
- 可按任务分库，减少跨任务干扰。

**资源**  
CPU 向量索引；1 GPU 仅用于特征提取；存储可控。

**最小落地步骤**
1. 对每条演示计算状态特征与步骤标签。
2. 建每任务索引；检索 top-k 后缀。
3. 用当前状态对齐后缀起点；做动作平滑/限幅。
4. 在 8 任务 pilot 中与规则修复比较。
5. 失败案例回流，扩充索引/特征。

**风险**
- 成功流形外：返回空并回退规则。
- 检索到错误状态：TSE 复验 + 多候选 + 安全约束。
- 动作不连续：后缀对齐 + 平滑 + 限幅。

---

### I7 · ASC：动作–状态契约

**动机**  
43 维状态、joint/ee 互斥、EE 滞后 333 ms、N 端口并发、chunk 与延迟，这些不是算法创新，但会静默破坏所有上层模块。第 1 轮把 KAR/LAC 分开；本轮合并成一个契约层。

**与现有做法的差异**
- 相对 3D + 6D rotation 的内部动作表示；部署时转 joint/ee。
- 用 G1 URDF 做 FK；录制 EE 不作为训练标签；`recomputed_ee_valid` 做掩码。
- `pivot` 用数据统计初始化，不发全零。
- chunk 32–50，执行 8–16 步；按 p95 延迟选 chunk；异步预取。
- N 端口每端口独立状态；共享视觉编码器可批处理；禁止全局可变单例。
- `UnifoLM-WLA` 的 54/60 维与挑战 43 维显式映射，不直接套用。

**可行性**
- URDF、FK、限幅、平滑都是成熟工程；CPU 可完成。
- 公开基座提供相对动作/FK 约定，可交叉验证。
- 单任务通道可测 joint/ee 两种模式。

**资源**  
无训练；工程 1–2 周；CPU <1 ms/步。

**最小落地步骤**
1. 实现 43 维观测适配与 FK 校验。
2. 实现 joint/ee 双向转换、6D rotation、限幅/平滑。
3. 测 p50/p95 延迟，定 chunk 与执行步数。
4. 实现 N 端口无状态泄漏的 wrapper。
5. 消融 joint vs ee、绝对 vs 相对、chunk 长度。

**风险**
- URDF 与实机零位不一致：用 `recomputed_ee_valid` 校验，先小权重。
- 端口并发竞态：每端口对象独立；共享模型只读。
- 远程 API 延迟抖动：异步 + chunk 下限 + 降级。

---

### I8 · OFS：开放失败状态数据集（产学研）

**动机**  
所有公开数据都是成功演示，模型没见过“抓空、卡住、被移动、被回退、物体被拿走”。这既是 UniBot 的瓶颈，也是社区共同缺口。OFS 以产学研合作方式采集 50–200 条扰动/失败状态数据，统一标注物体状态、接触、进度、人类事件，作为公开基准。

**与现有做法的差异**
- 不是简单上传失败视频，而是**状态标注协议 + 可复现扰动脚本 + 评测划分**。
- 覆盖 `human_1` 早段/过程扰动与 `human_4` 后段扰动；按任务族分层。
- 数据用于训练 TSE/ASR/MSR，也用于公开评测“状态估计”子任务。
- 第一版只做内部 pilot，不把外部数据作为参赛硬依赖；先核实规则。

**可行性**
- 单任务测试通道可采集；仿真可扩展；8 个代表任务即可起步。
- 标注可用 TSE 预标注 + 人工抽检；每条 1–3 分钟。
- 合作模式：高校做协议/标注/仿真，企业做真机/部署/数据；代码与标注开源。

**资源**  
数据工程为主；8 任务 × 10–25 条 = 80–200 条；1–2 人周 + 真机机时。

**最小落地步骤**
1. 核实参赛规则是否允许外部数据/合作数据。
2. 选 8 任务：HangCup、FoldTowel、ZipUp、PlugCharger、PlugInEthernet、Toolbox、StoreEarphones、Syringe。
3. 定义扰动脚本与状态标注 schema；先采 20 条 pilot。
4. 用 TSE 预标注 + 人工抽检；发布 v0.1。
5. 在 TSE/MSR 上做有无 OFS 的消融。

**风险**
- 规则不允许：降级为内部评估集，不进入提交模型。
- 标注成本：先小规模、主动学习选帧。
- sim-to-real：真实数据优先，仿真只做补充。
- 隐私/许可：统一许可证与脱敏。

---

## 4. 组合、基座与优先级

### 4.1 优先级

| 优先级 | 组合 | 理由 | 首轮目标 |
|---|---|---|---|
| P0 | **ASC** + 基座复现 | 没有干净的动作/状态契约，后面所有消融都不可信 | joint/ee 都可跑；延迟/端口稳定 |
| P0 | **TSE-2** 离线 | 先证明状态可读、可校准，不急于在线触发 | 位姿/接触/进度/ECE 达标 |
| P1 | **RPG-2 + PFP-2** | 给 TSE 提供结构化监督与接触证据 | 8 任务离线达标 |
| P1 | **MSR** | 直接针对 `human_4` 与步骤分；规则版成本低 | 8 任务 pilot 不低于基座 |
| P1 | **ASR** | 插入/关节任务的主要增量；与 TSE 强耦合 | 高不确定性子集提升 |
| P2 | **SSR** | 数据资产复用；成功流形内有效 | 恢复提议命中率 |
| P2 | **OFS** | 长期生态与数据瓶颈；本轮可选 | 20 条 pilot + 协议 |

### 4.2 基座选择

- **首选 LingBot-VLA 2.0 LoRA**：已在 32 任务 33,276 episodes 上训练，joint 相对动作，单 4090 可训，约 0.35 s/chunk；与 UniBot 数据/动作最接近。
- **备选 UnifoLM-WLA-1.0**：6B、2,500 小时、64 任务、Apache 2.0；适合作为通用强基座，但 54/60 维动作/状态需要 ASC 映射。
- **备选 GR00T N1.7**：3B、相对臂、FK 约定清晰；适合低延迟/低成本部署。
- **备选 π0.5 / MolmoAct2-G1**：用于跨基座验证 TSE 的模型无关性。

TSE 是 wrapper：Mode A 需要自部署拿特征；Mode B 只依赖观测，可搭配远程 API。两条路径都要保留。

### 4.3 为什么不是“更大模型 + 更多数据”

- 32k 成功演示已经不小；缺的是失败/扰动状态，不是单纯数量。
- 榜单前八路线差异大，说明架构不是唯一变量；任务状态、接触、扰动恢复是共同短板。
- 14B 世界模型（DreamZero）证明未来预测有价值，但 7 Hz 的部署成本高；TSE 只取任务相关状态，成本低 1–2 个数量级。
- 先把“状态估计 + 主动消歧 + 最小修复”做对，再决定是否放大基座，风险更低。

---

## 5. 最值得押注的创新点

**把 TSE-2 作为统一的状态层：从冻结 VLA 特征/视觉+本体中读出物体度量状态、接触、rubric 进度和动力学残差，并用校准不确定性驱动 ASR 主动消歧与 MSR 最小后缀修复。它不新增硬件、不依赖更大模型，直接补上头部方案共同缺失的“任务状态”环节；本轮最值得押注的是 TSE + ASR 的组合。**

---

## 6. 可证伪假设与里程碑

| 假设 | 离线判据 | 在线判据 | 失败后的动作 |
|---|---|---|---|
| H1：TSE 能读出任务状态 | 进度准确率 ≥ 0.80；接触 AUROC ≥ 0.85；ECE ≤ 0.10 | 触发准确率 ≥ 0.75 | 降低到只做进度监控 |
| H2：ASR 比盲目重试更有效 | 信息增益/秒高于随机探测；破坏率 ≤ 5% | 插入/关节子集 +2 pp | 退回规则探测/禁用 |
| H3：MSR 优于全任务重做 | 回放修复成功率 ≥ 50%；耗时 ≤ 全重做 50% | `human_4` 子集 +3 pp | 只做完成后监控 |
| H4：SSR 能提供有效恢复提议 | top-5 检索状态距离低于阈值 | 恢复成功率 +1 pp | 仅保留规则 |
| H5：OFS 有数据价值 | 有 OFS 训练 vs 无 OFS 的状态估计提升 | 单任务提升 | 降级为内部评估集 |

**总里程碑**：8 任务 pilot 中，TSE + MSR/ASR 不低于基座；若低于基座，先简化触发，不扩大模块。

---

## 7. 来源与检索日期

| 编号 | 来源 | 链接 | 检索日期 | 用途 |
|---|---|---|---|---|
| S1 | UniBot 实时排行榜 | https://unibot.unitree.com/leaderboard.html | 2026-12-08 | 前八成功率/步骤分 |
| S2 | UniBot 挑战赛任务页 | https://unibot.unitree.com/challenges.html | 2026-12-08 | 32 任务、32,000 episodes、169 h、12/12/8、180 s |
| S3 | 参赛手册（中文） | https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh | 2026-12-08 | 评测规则、5 类泛化 |
| S4 | 参赛手册（英文） | https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh | 2026-12-08 | 规则交叉核对 |
| S5 | 提交模板 / 接口文档 | https://github.com/unitreerobotics/unibot_submission | 2026-12-08 | metadata、joint/ee、43 维、N 端口、延迟记录 |
| S6 | 32 任务 JSON（模式） | https://unibot.unitree.com/tasks_v2/<slug>/info.json | 2026-12-08 | 评分步骤、human_1/4、unseen_object_3 |
| S7 | 数据集集合（32 个任务） | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset | 2026-12-08 | 33,282 episodes、LeRobot v3.0 |
| S8 | HangCup 数据集卡 | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup | 2026-12-08 | 1,043 episodes、4 相机、无 force |
| S9 | UnifoLM-WLA-1.0 | https://github.com/unitreerobotics/unifolm-wla | 2026-12-08 | 6B、2,500 h、64 任务、54/60 维、Apache 2.0 |
| S10 | LingBot-VLA 2.0 UniBot LoRA | https://huggingface.co/ezhoureal/lingbot-vla-v2-unibot-lora | 2026-12-08 | 6.3B、33,276 episodes、joint 相对、0.35 s |
| S11 | GR00T N1.7 G1 Dex1 卡片 | https://huggingface.co/RooibosT/gr00t-n1.7-g1-dex1-bct-relarm-aug-30hz-h40 | 2026-12-08 | EE 滞后 333 ms、FK、chunk 40、8 步重推理 |
| S12 | muscle-memory 提交 | https://github.com/palontologist/unibot-muscle-memory | 2026-12-08 | 夹爪 stall、接触校准、17 任务 |
| S13 | MolmoAct 2 官方博客 | https://allenai.org/blog/molmoact2 | 2026-12-08 | 开环 10–30 步、3D/depth、180/790 ms |
| S14 | WALL-OSS-0.5 技术报告 | https://arxiv.org/abs/2605.30877 | 2026-12-08 | 4B、26D 相对动作、接触/可变形零样本 <20% |
| S15 | DreamZero 项目页 / 论文 | https://dreamzero0.github.io/ ; https://arxiv.org/abs/2602.15922 | 2026-12-08 | 14B WAM、7 Hz |
| S16 | MetricBridge | https://arxiv.org/abs/2612.03290 | 2026-12-08 | 冻结 VLA 特征 → 17M 状态读出；失败与物体位姿 |
| S17 | CoPRE | https://arxiv.org/abs/2609.27381 | 2026-12-08 | G1 纯本体接触 82.2% recall；retreat/retry |
| S18 | BayesContact | https://arxiv.org/abs/2607.16123 | 2026-12-08 | 粒子信念 + 信息增益探测；插入 +30% |
| S19 | VOKE | https://arxiv.org/abs/2611.16423 | 2026-12-08 | 物体运动学（位姿/速度/加速度） |
| S20 | CaPTURe | https://arxiv.org/abs/2608.09166 | 2026-12-08 | conformal 接触不确定性；peg-in-hole +30% |
| S21 | AdaptManip | https://arxiv.org/abs/2602.14363 | 2026-12-08 | 遮挡下的循环物体状态估计 |
| S22 | SixthSense | https://arxiv.org/abs/2605.01427 | 2026-12-08 | G1 全身 wrench；约 50 ms |
| S23 | FACTR 2 / NEXT / FIRST | https://arxiv.org/abs/2606.12406 | 2026-12-08 | 接触前后重采样；任务进度 +17% |
| S24 | NoContactNoWorries | https://arxiv.org/abs/2606.24450 | 2026-12-08 | 视觉+本体接触估计 |
| S25 | UniBot runs 页 | https://unibot.unitree.com/runs.html | 2026-12-08 | 145 条去重 runs；任务难度探索性统计 |

> 检索方法：官网静态资源直连被 EdgeOne 拦截（HTTP 567），榜单/任务 JSON/runs 经 `https://r.jina.ai/<url>` 读取；Feishu 手册在 2.1 节后被懒加载截断。T31/T32 无 `human_1/4` 注记；`human_4` 的准确语义以任务 JSON 注记为准，不把它统一解释为“破坏”。145 条 runs 为随机样本，n=2–7/任务，仅作探索性证据，不是官方全量统计。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# TSE-2 / CPR-2：任务状态估计驱动的主动恢复层（产物区）

**版本**：TSE-2 / CPR-2（新循环第 2 轮产物；替换第 1 轮 CPR-1 设计）  
**定位**：模型无关的推理时 wrapper + 轻量状态估计器（TSE-2）+ 主动状态消歧（ASR）+ 最小后缀修复（MSR）；基座可以是 LingBot-VLA 2.0 LoRA、UnifoLM-WLA-1.0、GR00T N1.7、π0.5 或 MolmoAct2-G1 微调。  
**目标**：在 32 任务、每任务 10 次、5 类泛化各 2 次的设置下提升平均成功率；优先修复接触失败、`human_1` 早段/过程扰动、`human_4` 后段扰动与评分步骤回退；步骤分作为第二目标。  
**与第 1 轮的关系**：PFP → PFP-2；SGP → RPG-2；CPR → CPR-2；HSC 拆入 OFS + MSR；WSM 并入 TSE 的 dynamics residual；KAR/LAC 合并为 ASC；BIC 不独立立项。删除 TAM / VEX-T / SBM-E / F46–F48 等无官方依据内容。

---

## 1. 约束与假设

### 1.1 已核实的硬约束

| 约束 | 内容 | 来源 |
|---|---|---|
| 任务 | 32 项桌面操作；Unitree G1；抓取/放置/双手协调 | [S1] |
| 规模 | 32,000 段演示；169 小时；12 容易 / 12 中等 / 8 困难；每任务 2–5 个评分步骤；单次 180 s | [S1][S2] |
| 排名 | 单一模型；每任务 10 次；5 类泛化各 2 次；平均成功率主排名；步骤分 tiebreak；再按提交时间 | [S2][S3] |
| 接口 | `metadata` / `get_action` / `reset`；`obs_delta_indices` 选观测并堆叠；`control_space` 为 `joint` 或 `ee`；chunk ≥ 1 | [S4] |
| 观测 | 43 维：左右臂 7+7、左右 EE 6+6、左右夹爪 1+1、`lower_body` 15；4 相机；**无 torque/force/tactile** | [S4] |
| 动作 | `joint`：左右臂 7+7；`ee`：左右 EE 6+6；共享夹爪 1+1 与 `pivot` 7 | [S4] |
| 数据 | 32 个 LeRobot v3.0 数据集；HF 集合 33,282 episodes；每任务 969–1,530；30 fps；4 相机 480×640；成功演示；无 force/torque | [S5][S6] |
| 多机器人 | N 个机器人使用从 `8765` 开始的连续端口；每端口独立 episode 状态；评测记录延迟与动作统计规律性 | [S4] |

### 1.2 需要标注的假设

以下是从官方规则/任务注记推断的，不是全部已核实的硬事实，落地前必须用单任务测试通道验证：

- **A1**：5 类泛化各出现 2 次；`human_4` 是其中一类，约占 2/10 次运行。依据：手册“5 类各 2 次” + 30/32 任务有 `human_4_note`。
- **A2**：180 s 是单次时限；超时按失败计。依据：任务页/手册；若官方后续更新，以新规为准。
- **A3**：任务页每任务 5 段示范视频对应 5 类泛化（`episodes` 恰为 5 条），可用于校准 RPG-2。需要实际视频核对。
- **A4**：外部数据/产学研合作数据是否允许进入提交模型，尚未在已抓取规则中确认；OFS 默认只做内部评估/公开基准，不默认进入参赛模型。
- **A5**：TSE 的 rubric 谓词与评测器判定不完全一致；所有触发必须保守，以“不破坏已得分”为第一原则。
- **A6**：远程 API 可能不暴露基座中间特征；TSE 必须有 Mode B（独立视觉编码器），不能依赖 Mode A。
- **A7**：N 的精确数值未在已抓取段落中给出；实现按“任意 N、每端口隔离”设计。

---

## 2. 系统架构

```text
                    ┌──────────────────────────────────┐
images/proprio ────►│ Observation Adapter              │
  (43-D + 4 cams)   │ 归一化 / 时间堆叠 / 端口隔离      │
                    └──────────────┬───────────────────┘
                                   │
                    ┌──────────────▼───────────────────┐
                    │ TSE-2                            │
                    │ x_obj / contact / progress /     │
                    │ residual / human-event           │
                    │ + calibrated uncertainty         │
                    └───────┬─────────────────┬────────┘
                            │                 │
                  ┌─────────▼──────┐   ┌──────▼─────────┐
                  │ RPG-2 / ASR    │   │ Base Policy    │
                  │ gate/probe     │   │ frozen or LoRA │
                  └─────────┬──────┘   └──────┬─────────┘
                            │                 │
                  ┌─────────▼─────────────────▼────────┐
                  │ MSR / SSR repair + ASC Adapter     │
                  │ suffix repair / action contract     │
                  └─────────────────┬──────────────────┘
                                    ▼
                                 actions
```

**四个关键点**：

1. **基座只负责正常动作生成**：TSE 不反传梯度到基座，便于替换与消融。
2. **状态是因子化的**：物体、接触、进度、残差、人类事件分开估计，避免一个分类器背所有责任。
3. **主动消歧与被动监控分开**：ASR 在“不知道”时收集信息；MSR 在“知道退化了”时修复。
4. **ASC 统一部署契约**：相对动作、6D rotation、FK、joint/ee、chunk、N 端口都在这一层处理。

---

## 3. 观测与动作契约

### 3.1 观测选择（默认）

| 键 | 用途 | 默认 |
|---|---|---|
| `observation.images.cam_left_high` | 全局场景/物体关系 | 开，240×320 或 480×640 |
| `observation.images.cam_right_high` | 双目/遮挡 | 开，240×320 |
| `observation.images.cam_left_wrist` | 接触/抓取近景 | 开，128×128 或 160×160 |
| `observation.images.cam_right_wrist` | 右手/双手任务 | 按任务开 |
| `observation.state.left_arm/right_arm` | 关节跟踪误差/PFP-2 | `[-4,-2,0]` |
| `observation.state.left_gripper/right_gripper` | 夹爪 stall/宽度 | `[-4,-2,0]` |
| `observation.state.lower_body` | 底盘/腰部扰动 | `[-4,-2,0]` |
| `observation.state.left_ee_pose_gripper_base/right_...` | EE 反馈/FK 校验 | `[-4,-2,0]` |
| `observation.language` | 任务条件 | `[0]` |

> 4 相机不是必须全部使用：GR00T 的公开 ablation 显示第 4 个头部相机对臂精度影响 0.00%。默认 3 相机省带宽；右手/遮挡严重时开右腕。

### 3.2 43 维状态布局

```text
left_arm        7
right_arm       7
left_ee         6
right_ee        6
left_gripper    1
right_gripper   1
lower_body     15
total          43
```

注意：不是 46 维。所有归一化、FK 校验、PFP-2 输入、TSE 状态编码都按 43 维重写。

### 3.3 动作空间

**joint 模式**：

```text
action.left_arm                 (T, 7)
action.right_arm                (T, 7)
action.left_gripper             (T, 1)
action.right_gripper            (T, 1)
action.pivot                    (T, 7)
```

**ee 模式**：

```text
action.left_ee_pose_gripper_base   (T, 6)
action.right_ee_pose_gripper_base  (T, 6)
action.left_gripper                (T, 1)
action.right_gripper               (T, 1)
action.pivot                       (T, 7)
```

**训练表示（内部）**：

- 每臂：相对 3D 位置 + 相对 6D rotation + 1D 夹爪；
- 腰/腿：`pivot` 7 维或数据集 `waist_action_joint` 3 维 + `base_command` 4 维；
- 部署时由 ASC Adapter 转成 joint 或 ee 的官方键；
- `pivot` 用数据集统计均值初始化，不要发全零。

### 3.4 ASC 运动学约定

- 用 G1 URDF 做 FK；EE 位置/姿态由同一帧关节重算，**不用录制 EE**（GR00T 证据：录制 EE 滞后 10 帧 / 333 ms）。
- 旋转内部用 6D，不用欧拉角；部署 ee 时再转 rpy。
- 用 `recomputed_ee_valid` 掩码 FK 辅助损失。
- 关节限幅、速度限幅、EE 工作空间约束、动作平滑（一阶低通/斜率限制）都在 Adapter 完成。
- `UnifoLM-WLA` 的 54 维动作 / 60 维状态与挑战 43 维显式映射；不直接套用。
- 多端口：每个端口独立实例/进程；共享视觉编码器只读；禁止模块级全局 episode 状态。
- chunk：默认 32–50；执行 8–16 步后重推理；异步预取；按 p95 延迟选 chunk。

### 3.5 状态信念 schema（示意）

```json
{
  "t": 123,
  "mode": "normal",
  "object": {
    "tracked": ["cup", "rack"],
    "pose": {"cup": [0.1, 0.2, 0.3, 0.0, 0.0, 0.0]},
    "cov": {"cup": [0.01, 0.01, 0.02]},
    "relations": {"on(cup,rack)": 0.2, "grasped(cup)": 0.9}
  },
  "contact": {"p": 0.92, "type": "stall", "uncertainty": 0.05},
  "progress": {
    "step": 1,
    "p": [0.98, 0.71],
    "invariant": 0.93
  },
  "residual": {"score": 0.81, "human_event": "spatial_shift"},
  "probe": null
}
```

字段名是内部 schema，不是官方 metadata；官方 metadata 只放接口需要的键。

---

## 4. TSE-2：因子化任务状态估计器

### 4.1 输入

```text
o_t       : 4 路相机 + 43 维本体 + 语言/任务 ID
a_{t-k:t} : 最近动作（用于动作条件预测）
g_{t-1}   : 上一时刻 rubric 进度
```

### 4.2 两种部署模式

**Mode A：自部署，取冻结 VLA 特征**

```text
f_t = FrozenVLA(o_t)          # 中间层视觉 token + 本体 token，不反传
b_t = Readout(f_t, a_{t-k:t}, g_{t-1})
```

适用：LingBot / UnifoLM-WLA / GR00T / π0.5 自部署。  
优点：特征里已有语义/空间信息，17M 级读出即可；MetricBridge 已验证该路线。  
风险：基座 API 不一定暴露特征；需要显存/带宽。

**Mode B：远程 API，不取基座特征**

```text
f_t = VisionEncoder(o_t)      # DINOv2/SAM 类 + 相机几何
b_t = Readout(f_t, proprio_t, a_{t-k:t}, g_{t-1})
```

适用：官方远程 API 或无法取中间层的基座。  
优点：完全外挂；缺点：语义弱于 Mode A，需要更多标签/校准。

### 4.3 五个头

| 头 | 输出 | 监督/标签 | 用途 |
|---|---|---|---|
| `x` 物体度量状态 | 物体位姿/速度、关节/拉链角度、包含/支撑/对齐关系 | 检测+深度+VOKE 伪标签；仿真真值；少量人工校验 | 判断“是否真的到位/被移动” |
| `c` 接触 | `P(contact)`、类型、物体宽度、认知不确定性 | PFP-2 规则 + 腕部视觉 + 演示阶段 | 抓空/滑移/卡住 |
| `g` 进度 | 每步置信度、完成不变量 `I(t)` | 任务 JSON + 演示步骤 + 视频 | 步骤推进/回退 |
| `d` 残差 | 动作条件预测误差、残差类型 | 自监督未来状态/特征预测 | 人类扰动/意外接触 |
| `h` 人类事件 | none / spatial_shift / undo / removal / unknown | `d+x+g` 规则 + 少量标注 | 选择修复策略 |

### 4.4 训练目标

```text
L = λx * L_state
  + λc * L_contact
  + λg * L_progress
  + λd * L_dynamics
  + λh * L_event
  + λcal * L_calibration
  + λaux * L_aux
```

- `L_state`：位姿 Huber + 关系 BCE + 关节角回归；
- `L_contact`：BCE + 类型 CE + 时序平滑；
- `L_progress`：每步 BCE + 完成不变量一致性；
- `L_dynamics`：动作条件下一帧 latent/本体预测的 NLL；
- `L_event`：4/5 类 CE；
- `L_aux`：掩码状态建模、未来状态预测、跨视角一致性；
- `L_calibration`：温度缩放/等渗回归后的 ECE 惩罚，或后处理校准。

### 4.5 训练阶段

1. **Stage 0 数据**：32 数据集；episode-level 划分；30 fps 对齐；丢弃近静止帧；语言 paraphrase。
2. **Stage 1 自监督**：未来状态预测 + 掩码建模 + 跨视角一致；不依赖昂贵标签。
3. **Stage 2 伪标签**：VOKE/检测/深度生成 `x`；PFP-2 生成 `c`；任务 JSON 生成 `g`；动作条件预测生成 `d`。
4. **Stage 3 少样本校准**：每个任务 200–500 帧人工抽检；温度缩放/等渗；按任务校准阈值。
5. **Stage 4 事件头**：用仿真扰动 + OFS pilot（若有）训练 `h`；没有数据时先用规则。
6. **Stage 5 在线记录**：先只记录 belief 与触发候选，不干预；用日志校准。

### 4.6 计算

| 模块 | 延迟 | 硬件 | 备注 |
|---|---|---|---|
| TSE-2（Mode A） | 10–30 ms | 1 GPU | 冻结特征 + 轻量读出 |
| TSE-2（Mode B） | 20–50 ms | 1 GPU | 独立视觉编码器 |
| PFP-2 | <1 ms | CPU | 可与主循环同进程 |
| RPG-2（检测器） | 20–50 ms | 1 GPU | 5–10 Hz |
| RPG-2（小 VLM） | 100–300 ms | 1 GPU | 只在低置信时调用 |
| ASR selector | <1 ms | CPU | 规则/小 MLP |
| ASC Adapter | <1 ms | CPU | 限幅/平滑/FK |

TSE 异步更新；gate 使用最近 belief；不能阻塞基座 chunk 执行。

---

## 5. ASR：主动状态消歧

### 5.1 触发条件

```text
H(b_t) > τ_H
or top2_margin(b_t) < τ_m
or contact_head 与 progress_head 冲突
or residual 突增且 object 状态多峰
or progress 平台且 repair 风险高
```

只在以下时机允许探测：

- 尚未完成最终步骤；
- 探测不会破坏已完成的不变量；
- 剩余时间 > 探测预算 + 安全余量；
- 每 episode 探测次数未超限。

### 5.2 安全探测库

| 探测 | 动作 | 信息 | 风险 |
|---|---|---|---|
| `OBSERVE` | 腕部移动到替代视角/稍微后退观察 | 遮挡、物体是否还在 | 低 |
| `GRIPPER_MEASURE` | 开合夹爪并读宽度 | 是否夹住、物体宽度 | 低 |
| `MICRO_LIFT` | 抬 1–2 cm | 是否抓住、是否包含 | 中 |
| `RETREAT_REAPPROACH` | 后退 2–5 cm 再接近 | 接触/对准 | 中 |
| `GENTLE_PUSH` | 轻推 3–5 mm | 物体位姿/是否可动 | 中高 |
| `REPROMPT` | 让基座执行一个短技能 | 当前步骤是否可执行 | 中 |

禁止：在已完成步骤后做不可逆动作；大力推/拉；超工作空间；无时间余量的探测。

### 5.3 选择准则

```text
U(a) = E[IG(S; y | a, o)] - λ_t * T(a) - λ_r * R(a)
a* = argmax_a U(a)
```

- `IG`：探测结果对状态信念的期望信息增益；
- `T(a)`：耗时；
- `R(a)`：破坏/越界/碰撞风险；
- 只有 `U(a*) > τ_U` 才执行；否则回退基座/监控。
- 第一版用规则/离线表；第二版用 contextual bandit 或小型策略网络。

### 5.4 伪代码

```python
def maybe_probe(belief, budget, task):
    if not budget.allowed(belief, task):
        return None
    candidates = safe_probes(task, belief)
    scored = []
    for a in candidates:
        ig = expected_information_gain(belief, a)
        cost = time_cost(a) + risk_weight * risk(a)
        scored.append((ig - cost, a))
    best = max(scored, default=None)
    if best is None or best[0] <= probe_threshold:
        return None
    return best[1]
```

---

## 6. RPG-2 与 MSR

### 6.1 Rubric DAG

每个任务 `T` 建图：

```text
step_k = (pre_k, effect_k, invariant_k, score_k)
pre_k       : 执行该步前必须成立的条件
effect_k    : 该步完成后应成立的条件
invariant_k : 完成后必须持续成立的条件
score_k     : 官方步骤分
```

示例（HangCup）：

```text
step_1: pre: none; effect: grasped(cup_handle); inv: grasped(cup_handle)
step_2: pre: grasped(cup_handle); effect: on(cup, rack_marker); inv: on(cup, rack_marker)
```

### 6.2 人类事件分类

| 事件 | 判据 | 修复 |
|---|---|---|
| `SPATIAL_SHIFT` | 物体还在，关系/进度未回退，但位姿偏离期望 | 重新对准/放置；不重做已完成步骤 |
| `UNDO` | 完成不变量下降，效果被逆转 | 从最早失效步骤重做后缀 |
| `REMOVAL` | 物体从场景消失/被拿走 | 重新获取，再决定后缀 |
| `UNKNOWN` | 多峰/低置信 | ASR 探测 |

### 6.3 最小后缀修复

```text
invalid = [k for k in steps if not invariant_k(belief)]
k0 = min(invalid)
if event == SPATIAL_SHIFT and not undo:
    repair = align_or_repace(k0)
else:
    repair = execute_suffix(k0, belief)
```

`execute_suffix` 可以是：

1. 用任务语言 + 当前状态重新提示基座；
2. 从 SSR 检索成功后缀；
3. 任务特定脚本（拉链、开盖、放置）；
4. 失败则 `FALLBACK` 到基座/安全位姿。

### 6.4 代表性任务

| 任务 | `human_4` 示例 | 事件 | 最小修复 |
|---|---|---|---|
| HangCup | 杯子向右 | spatial_shift | 重新对准杯架，保留抓取 |
| FoldTowel | 叠完的毛巾翻开 | undo | 从折叠步骤重做 |
| ZipUp | 拉上后拉开 | undo | 重做拉链步骤 |
| Toolbox | 胶带向右 | spatial_shift | 重放当前收纳步骤 |
| PlugInEthernet | 插口移开 | spatial_shift | 重新对准后插入 |
| Unlock | 中途把锁拿走 | removal | 重新抓取，再执行开锁后缀 |
| StackBowls | 叠第二个后拿下 | undo | 从第二碗步骤重做 |
| StoreEarphones | 耳机盒右移 | spatial_shift | 重新对准，保留已放耳机 |

### 6.5 安全约束

- 每个评分步骤最多 2 次修复；每 episode 最多 3 次；
- 修复冷却 0.5 s；
- 全局时间预算；修复耗时超过预算 20% 时降低触发；
- 修复前检查已完成不变量，修复后复验；
- 修复失败立即 `FALLBACK`，不叠加修复；
- 记录 `(event, belief, repair_from, action, outcome, latency)` 日志。

---

## 7. SSR 与 OFS

### 7.1 SSR：状态条件技能检索

**索引**：

```text
key = (task, step, object_pose_relative, relations, contact, progress)
value = demonstration suffix (actions + states + timestamps)
```

**流程**：

1. 对 33,282 条演示计算状态特征与步骤标签；
2. 每任务建 FAISS/Annoy 索引；
3. 当前 belief 检索 top-k；
4. 对齐当前状态与候选后缀起点；
5. 输出动作提议，经 ASC 限幅/平滑；
6. TSE 复验；失败回退规则。

**约束**：只在成功流形内使用；流形外返回空；不替代基座；不训练大模型。

### 7.2 OFS：开放失败状态数据集（产学研）

**目标**：补上成功数据没有的失败/扰动状态，形成可复现的状态估计基准。

**范围**：

- 8 个代表任务：HangCup、FoldTowel、ZipUp、PlugCharger、PlugInEthernet、Toolbox、StoreEarphones、Syringe；
- 每任务 10–25 条，合计 80–200 条；
- 扰动类型：`human_1` 早段/过程平移或回退、`human_4` 后段平移、回退、移除；
- 标注：帧级物体位姿/关系、接触、评分步骤、人类事件、修复结果；
- 划分：任务内 episode-level；公开 train/val/test；
- 许可：统一开源许可；真机数据脱敏。

**产学研分工（建议）**：

- 高校：标注协议、仿真扰动、状态估计评测；
- 企业：真机采集、部署、数据管线；
- 共同：开源 schema、baseline、leaderboard。

**规则风险**：参赛模型是否允许外部/合作数据未核实；OFS 默认只做内部评估与公开基准，不默认进入提交模型。

---

## 8. Wrapper 伪代码

```python
class TSEPolicy:
    def __init__(self, base, tse, rpg, asr, msr, ssr, adapter, cfg):
        self.base = base
        self.tse = tse
        self.rpg = rpg
        self.asr = asr
        self.msr = msr
        self.ssr = ssr
        self.adapter = adapter
        self.cfg = cfg
        self.port_state = {}

    @property
    def metadata(self):
        return {
            "control_space": self.cfg.control_space,
            "obs_delta_indices": self.cfg.obs_delta_indices,
            "image_resize": self.cfg.image_resize,
            "action_chunk_size": self.cfg.chunk,
            "token": self.cfg.token,
        }

    def reset(self):
        self.base.reset()
        self.tse.reset()
        self.rpg.reset()
        self.asr.reset()
        self.msr.reset()
        self.ssr.reset()

    def get_action(self, obs):
        belief = self.tse.update(obs, self.last_action)
        self.rpg.update(belief, obs)

        if self.msr.should_repair(belief):
            action = self.msr.act(belief, obs, self.ssr)
        elif self.asr.should_probe(belief):
            action = self.asr.probe(belief, obs)
        else:
            action = self.base.get_action(obs)

        action = self.adapter(action, obs, belief)
        self.last_action = action
        return action
```

**工程要求**：

- `get_action` 不能在 TSE 超时时崩溃；超时/异常回退基座；
- 每端口独立状态；禁止全局 `last_action`、`history`、`retry`；
- 记录 belief、触发、修复、延迟；
- 远程 API 模式下 TSE 本地运行，基座调用异步；
- 任何探测/修复动作先过 ASC 安全约束。

---

## 9. 数据与训练管线

### Stage 0：数据整理

- 32 个 `G1_Dex1_*` 数据集，33,282 episodes，30 fps；
- 对齐视频/动作/状态时间戳；丢弃近静止帧；
- URDF 计算 FK；校验 `recomputed_ee_valid`；
- 语言：数据集 paraphrase + 官方任务描述，随机采样；
- 划分：episode-level，每任务 8% 留出；不要按帧随机划分；
- 轻度困难任务上采样（课程，不是“严重不平衡”补救）。

### Stage 1：基座

- 首选 LingBot-VLA 2.0 LoRA（6.3B，32 任务，joint 相对，0.35 s/chunk）；
- 备选 UnifoLM-WLA-1.0（6B，2,500 h，54/60 维，Apache 2.0）；
- 备选 GR00T N1.7（3B，相对臂，FK 清晰）或 π0.5 / MolmoAct2-G1；
- 相对动作 + 6D rotation + FK 辅助 + `state_dropout=0.2`；
- chunk 32–50；执行 8–16 步；open-loop checkpoint selection；
- LoRA 单卡 4090 可跑；全量微调 8×A100/H100。

### Stage 2：TSE-2

- Mode A：冻结基座特征 + 17M–100M 读出；
- Mode B：DINOv2/SAM + proprio + 时序 transformer；
- 五头训练；未来状态/掩码辅助；
- 按任务校准；ECE/温度缩放/等渗；
- 离线指标：位姿误差、关系 F1、接触 AUROC、进度准确率、事件 F1、ECE。

### Stage 3：PFP-2 / RPG-2

- PFP-2：stall 规则 + 腕部视觉 + 关节跟踪误差；按任务校准；
- RPG-2：32 任务 DAG；先 8 个接触/双手任务；检测/深度/VLM 兜底；
- 生成 `I(t)` 与 `repair_from(k)`。

### Stage 4：ASR / MSR / SSR

- ASR：规则表起步；离线回放估计信息增益；8 任务 pilot；再接 bandit；
- MSR：rubric DAG + 三类事件 + 后缀执行；
- SSR：33k 演示索引；top-k 后缀；只在成功流形内；
- 全部先“记录不触发”，再逐模块开启。

### Stage 5：OFS（可选）

- 核实规则；采 20 条 pilot；标注；训练 `h`/校准；
- 不默认进入提交模型；作为评估与长期数据资产。

---

## 10. 评测与消融

### 10.1 离线指标

| 模块 | 指标 | 建议通过线 |
|---|---|---|
| TSE `x` | 位姿误差 / 关系 F1 | 关系 F1 ≥ 0.80；位姿误差按任务定 |
| TSE `c` | 接触 AUROC / ECE | AUROC ≥ 0.85；ECE ≤ 0.10 |
| TSE `g` | 步骤准确率 / 不变量 | ≥ 0.80；延迟 ≤ 1 s |
| TSE `h` | 事件 F1 / 误报 | F1 ≥ 0.70；误报 ≤ 10% |
| ASR | 信息增益/秒；破坏率 | 高于随机探测；破坏 ≤ 5% |
| MSR | 回放修复成功率；耗时 | ≥ 50%；≤ 全重做 50% |
| SSR | top-5 状态距离；提议命中 | 按任务校准 |
| ASC | 动作 MAE；FK 一致性 | 不超过基座 +5% |

### 10.2 在线

1. **单任务测试通道**：8 任务，每任务 5–10 次；先验证触发/修复不破坏正常执行。
2. **Generalist 榜**：32 任务 × 10 次；记录平均成功率、步骤分、每难度、`human_4` 子集、接触密集子集、延迟 p50/p95、触发率、修复率。
3. **A/B**：基座 vs +ASC vs +TSE（只记录） vs +TSE+MSR vs +TSE+ASR vs +SSR；固定随机种子/评测顺序。

### 10.3 任务族

| 族 | 任务 |
|---|---|
| 插入/关节 | T05、T10、T12、T14、T19、T23、T26、T31、T32 |
| 可变形 | T16 |
| 容器/闭合 | T02、T03、T09、T17、T18、T28、T29 |
| 堆叠/摆放 | T04、T06、T07、T13、T15、T20、T21、T22、T25、T27 |
| 动态 | T24 |
| 基础抓放 | T01、T08、T11、T30 |

### 10.4 证伪条件

- TSE 进度准确率 < 0.75 或 ECE > 0.15 → 不上线，只做记录。
- ASR 信息增益不高于随机探测，或破坏率 > 5% → 禁用 ASR。
- MSR 在 8 任务 pilot 低于基座 → 简化为“仅完成后监控”。
- SSR 检索状态距离过大 → 只保留规则修复。
- 修复耗时 > 预算 20% → 减少触发类型/次数。
- ASC 动作 MAE 明显变差 → 回退绝对动作/默认 joint。

---

## 11. 风险与缓解

| # | 风险 | 影响 | 缓解 | 回退 |
|---|---|---|---|---|
| R1 | TSE 标签噪声 | 状态估计不可靠 | 多源伪标签、少量人工校验、高置信训练 | 只做进度监控 |
| R2 | 远程 API 无特征 | Mode A 不可用 | Mode B 独立编码器；两模式都保留 | 仅本体+视觉 |
| R3 | 校准失败 | gate 误触发 | 温度缩放/等渗/ conformal；按任务阈值 | 只记录不触发 |
| R4 | ASR 探测破坏状态 | 丢分/耗时 | 安全探测库、预算、风险权重、完成后禁用 | 禁用 ASR |
| R5 | MSR 最早步骤判错 | 修复错位 | 保守回退、连续帧、复验、最多 3 次 | 全任务重做/基座 |
| R6 | SSR 成功流形外 | 错误提议 | 距离阈值、TSE 复验、规则兜底 | 仅规则 |
| R7 | 多端口竞态 | 状态串扰 | 每端口独立实例；共享模型只读 | 每端口独立进程 |
| R8 | URDF/实机不一致 | 动作错位 | `recomputed_ee_valid`、FK 校验、joint 优先 | 纯 joint |
| R9 | 外部数据规则不允许 | OFS 不能进提交 | 先核实；OFS 只做内部/公开基准 | 不进入模型 |
| R10 | 时间预算耗尽 | 恢复失败 | 全局预算、冷却、优先级 | 提前 FALLBACK |

---

## 12. 落地节奏（7 周）

| 周 | 目标 | 交付 |
|---|---|---|
| W1 | ASC + 基座复现 | 43 维适配、joint/ee、FK、延迟 profile、单任务 sanity check |
| W2 | TSE-2 离线 | Mode A/B、五头、伪标签、离线指标 |
| W3 | PFP-2 + RPG-2 | 8 任务接触/rubric 标签；`I(t)`；校准 |
| W4 | MSR pilot | rubric DAG；三类事件；8 任务回放/真机 |
| W5 | ASR pilot | 高不确定性触发；安全探测；信息增益 A/B |
| W6 | 32 任务消融 | 基座/+ASC/+TSE/+MSR/+ASR/+SSR；阈值扫描 |
| W7 | 提交/复盘 | Generalist 提交；OFS v0.1（若规则允许）；下一轮计划 |

**决策点**：

- 若 TSE + MSR 在 8 任务 pilot ≥ +3 pp：扩展 RPG-2 到 32 任务，深化物体度量状态。
- 若 TSE 有效但 MSR 不稳：保留完成后监控 + 规则修复，暂缓 ASR。
- 若 TSE/ASR 都无效：回到 ASC + 基座数据课程，重新评估基座规模。

---

## 13. 附录：32 任务评分步骤与扰动注记

> 来源：任务 JSON `tasks_v2/<slug>/info.json`，2026-12-08 抓取。`human_1` 为早段/过程扰动，`human_4` 为后段扰动；T31/T32 无注记。表中“状态重点”是按评分步骤归纳的估计变量，不是官方字段。

| ID | 任务 | 难度 | 步数 | 状态重点 | `human_1` | `human_4` |
|---|---|---|---|---|---|---|
| T01 | HangCup 挂杯子 | 容易 | 2 | 抓取、悬挂、位姿 | 杯子向后 | 杯子向右 |
| T02 | FruitBasket 水果收集 | 容易 | 2 | 抓取、容器包含 | 水果向前 | 水果向右 |
| T03 | PackDoll 装娃娃 | 容易 | 2 | 容器包含、袋子摆正 | 娃娃向前 | 娃娃向右 |
| T04 | SortFruit 水果分类 | 容易 | 3 | 颜色关系、盘子位姿 | 橙盘左移 | 梨右移 |
| T05 | DisconnectEthernet 拔网线 | 困难 | 2 | 夹持、拔出、端口 | 另一头插上 | 移动手握网口 |
| T06 | ColorArrangement 颜色排列 | 容易 | 3 | 积木位置 | 绿块右移 | 红块前移 |
| T07 | PlacePhotoFrames 摆放相框 | 中等 | 3 | 抓取、支架关节、直立 | 相框上移 | 相框上移 |
| T08 | OrganizeBookshelf 整理书架 | 容易 | 2 | 抓取、支撑放置 | 抓书后挪架子 | 无 |
| T09 | Toolbox 工具箱收纳 | 困难 | 4 | 容器、盖子、锁 | 胶带后移 | 胶带右移 |
| T10 | PlugCharger 插插头 | 困难 | 3 | 抓取、插入、对准 | 抓插头前移动 | 插头拔起 |
| T11 | PickOutBattery 挑电池 | 中等 | 3 | 夹取、不夹带、位姿 | 抓电池前动底座 | 抓电池后动绿盒 |
| T12 | Unlock 开锁 | 困难 | 3 | 抓取、钥匙旋转、锁环 | 锁左移 | 中途拿走锁 |
| T13 | OrganizeTestCube 整理试管 | 容易 | 3 | 抓取、架内放置 | 试管右移 | 试管左移 |
| T14 | OpenPillBottle 倒药品 | 困难 | 2 | 拧盖、倾倒、位姿 | 拧开再拧回 | 瓶子左移 |
| T15 | OrganizeTools 整理工具 | 中等 | 4 | 抓取、架内放置 | 钳子左移 | 螺丝刀右移 |
| T16 | FoldTowel 叠毛巾 | 困难 | 5 | 可变形折叠、放置 | 叠完翻开 | 叠完翻开 |
| T17 | OrganizeStationery 整理文具 | 容易 | 5 | 容器、摆放、盒盖 | 荧光笔后移 | 盒盖合上后打开 |
| T18 | PackBag 收拾书包 | 中等 | 4 | 容器、拉链、抓取 | 文具盒上移 | 书包左移 |
| T19 | ZipUp 拉上拉链 | 中等 | 2 | 包摆正、拉链闭合 | 包左移 | 拉上后拉开 |
| T20 | PaperCupStacking 纸杯堆叠 | 容易 | 3 | 堆叠、相对位置 | 左杯上移 | 右上杯右移 |
| T21 | ClearPlates 餐盘排列 | 容易 | 3 | 盘架放置 | 盘子前移 | 架子左移 |
| T22 | SpellRobot 字母拼写 | 中等 | 4 | 拼板抓取、字母放置 | 字母上移 | 字母左移 |
| T23 | StoreRacket 球拍收纳 | 中等 | 2 | 插入、拉链闭合 | 球拍前移 | 球拍左移 |
| T24 | SortFoodConveyor 传送带分拣 | 中等 | 2 | 动态抓取、分类放置 | 可乐快到放回起点 | 薯片快到放回起点 |
| T25 | StackCups 整理纸杯 | 容易 | 3 | 堆叠、架子位姿 | 左杯左移 | 放第一个后挪底座 |
| T26 | PlugInEthernet 插网线 | 中等 | 3 | 抓取、端口、插入 | 网线移开 | 插口移开 |
| T27 | StackBowls 碗具堆叠 | 容易 | 3 | 堆叠、相对位置 | 粉碗下移 | 叠第二个后拿下 |
| T28 | StoreEarphones 装耳机 | 困难 | 4 | 容器、耳机放置、盒盖 | 黄盒耳机前移 | 红盒耳机右移 |
| T29 | PackPhone 装手机 | 困难 | 3 | 托盘、手机、盒盖 | 手机上移 | 外壳盖移开 |
| T30 | RemovePinnedNote 移除便签 | 中等 | 2 | 拔出、收纳盒放置 | 黄钉移中间 | 绿钉下移 |
| T31 | PencilCase 整理文具袋 | 中等 | 3 | 拉链、容器、文具 | 无 | 无 |
| T32 | SyringeWater 针管移水 | 中等 | 2 | 吸取、注入、液体状态 | 无 | 无 |

**从附录得到的覆盖建议**：

- 先做 `RPG-2` 的 8 个任务：T01、T09、T10、T12、T16、T19、T26、T28；覆盖空间扰动、回退、插入、关节、容器。
- `human_4` 任务按事件分为：空间扰动（T01/T02/T03/T04/T05/T06/T07/T09/T11/T13/T14/T15/T18/T20/T21/T22/T23/T24/T25/T26/T28/T29/T30）、回退（T10/T16/T17/T19/T27）、移除（T12）、无后段扰动（T08/T31/T32）。
- T08/T31/T32 缺乏后段扰动注记，不作为 `human_4` 验证主集。

---

## 14. 来源

| 编号 | 来源 | 链接 | 检索日期 |
|---|---|---|---|
| S1 | UniBot 挑战赛任务页 | https://unibot.unitree.com/challenges.html | 2026-12-08 |
| S2 | 参赛手册（中文） | https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh | 2026-12-08 |
| S3 | 参赛手册（英文） | https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh | 2026-12-08 |
| S4 | 提交模板 / 接口文档 | https://github.com/unitreerobotics/unibot_submission | 2026-12-08 |
| S5 | 数据集集合 | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset | 2026-12-08 |
| S6 | HangCup 数据集卡 | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup | 2026-12-08 |
| S7 | 任务 JSON（模式） | https://unibot.unitree.com/tasks_v2/<slug>/info.json | 2026-12-08 |
| S8 | 实时排行榜 | https://unibot.unitree.com/leaderboard.html | 2026-12-08 |
| S9 | UniBot runs 页 | https://unibot.unitree.com/runs.html | 2026-12-08 |
| S10 | UnifoLM-WLA-1.0 | https://github.com/unitreerobotics/unifolm-wla | 2026-12-08 |
| S11 | LingBot-VLA 2.0 UniBot LoRA | https://huggingface.co/ezhoureal/lingbot-vla-v2-unibot-lora | 2026-12-08 |
| S12 | GR00T N1.7 G1 Dex1 卡片 | https://huggingface.co/RooibosT/gr00t-n1.7-g1-dex1-bct-relarm-aug-30hz-h40 | 2026-12-08 |
| S13 | muscle-memory 提交 | https://github.com/palontologist/unibot-muscle-memory | 2026-12-08 |
| S14 | MolmoAct 2 官方博客 | https://allenai.org/blog/molmoact2 | 2026-12-08 |
| S15 | WALL-OSS-0.5 技术报告 | https://arxiv.org/abs/2605.30877 | 2026-12-08 |
| S16 | DreamZero 项目页 / 论文 | https://dreamzero0.github.io/ ; https://arxiv.org/abs/2602.15922 | 2026-12-08 |
| S17 | MetricBridge | https://arxiv.org/abs/2612.03290 | 2026-12-08 |
| S18 | CoPRE | https://arxiv.org/abs/2609.27381 | 2026-12-08 |
| S19 | BayesContact | https://arxiv.org/abs/2607.16123 | 2026-12-08 |
| S20 | VOKE | https://arxiv.org/abs/2611.16423 | 2026-12-08 |
| S21 | CaPTURe | https://arxiv.org/abs/2608.09166 | 2026-12-08 |
| S22 | AdaptManip | https://arxiv.org/abs/2602.14363 | 2026-12-08 |
| S23 | SixthSense | https://arxiv.org/abs/2605.01427 | 2026-12-08 |
| S24 | FACTR 2 / NEXT / FIRST | https://arxiv.org/abs/2606.12406 | 2026-12-08 |
| S25 | NoContactNoWorries | https://arxiv.org/abs/2606.24450 | 2026-12-08 |

> 备注：官网静态资源直连被 EdgeOne 拦截，榜单/任务 JSON/runs 经 `r.jina.ai` 读取；Feishu 手册在 2.1 节后被懒加载截断。A1–A7 为推断项，落地前需用官方单任务通道复核。
<!-- ARTIFACT:END -->