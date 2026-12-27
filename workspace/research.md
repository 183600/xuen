<!-- IDEA:START -->
# 灵感循环 · 第 1 轮 · UniBot-V1 创新点清单 v1（灵感词：情感语音 / 数据配比 / 多任务学习）

> 检索日期：2026-12-27。状态文件上一版为另一赛题的 GFA-FedDHAS 内容，与 UniBot 无关；本轮按任务要求切回「宇树 UniBot 世界挑战赛（UniBot-V1）」，以公开事实为锚初始化可跨轮迭代的创新点清单 v1（编号 P1–P5），后续轮次在清单上增删、深化、修剪，不推倒重来。

## 0. 本轮先核实的事实底稿

**赛事与规则**
- Unitree G1 + Dex1 夹爪；32 项真实桌面任务（抓取、放置、双手协调）；官方口径 32,000 条演示、169 小时真机数据；5 类泛化轴：位置变化、干扰物存在、桌面背景差异、未见物品、人为干扰；单一模型完成全部 32 任务，按平均成功率、再按平均步骤分排序 [S1][S5][S12]。
- 评测强度：每任务 10 次、每次 180 s；8 台真机并行约 4 h；把 5 类泛化轴混入 10 次运行 [S6]。第三方统计 32 子集共 33,276 episodes、169 h、每任务平均约 25 GB、LeRobot v3（AV1 视频）[S7]；头部队伍称每任务数据 2–11 小时 [S6]。
- 策略接口：参赛者在自己的机器上起 WebSocket 服务（8765 起 N 个连续端口，N 为评测机器人数）；策略类暴露 `metadata`、`get_action(obs)`、`reset()`；观测含 4 路 RGB（头部左右 + 左右腕）、左右臂 7 维关节、左右末端 6 维位姿、左右夹爪开度、15 维下半身、episode 内固定的 `observation.language` 字符串；动作可选 `joint` 或 `ee` 控制空间，返回 `action_chunk_size` 步动作块；提交 token 需在手势与每步 `meta.token` 出现；官方会记录并可能公开每步响应时延与稳定性 [S3]。**接口里没有音频、没有力/力矩传感器、没有 task id，只有文本指令。**
- 接口坑：已有社区 PR 补充 9 项一致性测试，覆盖 metadata schema、叠帧形状、动作 dtype/形状、token、WebSocket 往返等，说明集成错误是真实高发区 [S4]。
- 榜单状态：官方 leaderboard 页面在本轮检索时仍显示「即将发布 Coming Soon」，runs 页为空表 [S2]。公开可查的最强自述战绩来自 TabTabTab 博客（2026-12-18）：8 台 G1 上平均成功率 31.6%、步骤分 52.1，32 任务中 19 项至少成功一次 [S6]。这与题面「榜首成功率也不到 30%」同量级（官方榜单口径可能更晚更新，引用时需保留这一差异）。

**头部方案（TabTabTab 公开复盘，[S6]）**
- 主策略从 VLA 换成 7B 世界动作模型 FLUX 3 Action（WAM）：冻结视频 VAE + Qwen3-VL-4B 文本编码器，联合去噪未来视频 latent 与 32 步 action chunk，预测约 2 秒运动；在 RoboLab 上单步 7B 权重达到 38–43% 成功率 [S11]。
- 第二个模型：Qwen3.5-9B LoRA 子任务编排器（orchestrator），每 16 个控制 tick（约 0.5 s）从相机选下一步子任务。选对子任务 93.7% 很容易，**难的是判断一步何时结束**：早期版本只有 17% 及时切走，最终版 90%。
- 子任务提示远胜整任务提示：32 任务下 Pi0.5 用整任务提示完成 ColorArrangement 0/100，用子任务提示 31/100（progress 0.19→0.76）；FLUX 在 10 任务早期 3k 步时 progress 0.50（子任务）vs 0.08（整任务），32 任务最终 1.00。
- 数据配比：按任务数据量 **平方根** 采样，小任务既不过度重复也不饿死；128k 步使每任务在 87k 步前完成一个 epoch；提交 81k checkpoint；约一台 8 卡机器 21 天（原文未标卡型）。
- 只用真机数据：仿真回放把仿真成功率抬到约 80%，但增益未迁移到真机；最终训练集只有真机示教。
- 增广：交换方块颜色、平移起始位置，显著抑制过拟合并提升未见布局表现。
- 训练卫生：验证 loss 不能选 checkpoint（最好 checkpoint 有时早有时晚），必须闭环评测；每个模型要单独调「预测 chunk 里执行多少步」（Pi0.5 最佳 10–16/25，UniFoLM-VLA 全执行 25）；绝对/相对动作差异不大，joint/ee 取决于预训练（UniFoLM-VLA 预训练用手部姿态，ee 远好于 joint；Pi0.5 joint 略好）；**归一化统计是模型的一部分，错了会静默失败**。
- 工程：每台机器人 2 张 H20 跑策略 + 1 张跑编排器，8 台共 24 卡；每次策略调用端到端约 1 s；把服务端 `action_chunk_size` 报成 16 以每 0.5 s 获得新观测，但模型内部规划 32 步、另一半走缓存。
- 评测统计：同一 checkpoint 在同一场景重复跑，约 17% 场景会在成功/失败间翻转；20 episodes 时单次运行可摆动 15 个百分点；在 5% 假阳性、80% 功效下，100 episodes/策略只能分辨约 12 个百分点的差异，6 个百分点需要 400 episodes。

**官方基线与社区资产**
- 官方开源 UniFoLM-VLA-0（单策略 12 类真机复杂任务；LIBERO 平均 98.7），以及 UnifoLM-ER-1 / ER-Flow / WLA-1.0（6B）等中间权重 [S8]；官方 README 明示训练需配置 `NUM_ACTIONS_CHUNK`、`ACTION_DIM`、`PROPRIO_DIM` 与 `ACTION_PROPRIO_NORMALIZATION_TYPE` [S8]。
- 社区已有 LingBot-VLA 2.0 的 UniBot LoRA（6.3B：Qwen3-VL-4B + Qwen2 action expert/MoE），在 32 任务 33,276 episodes 上 10k 步、单卡 4090，合并权重开放；开环 ArrangePlates MAE 0.176、每 50 步 chunk 约 0.35 s [S9]。这是开放权重起步的低成本参照，但不是闭环成绩。
- 另一社区项目用手工「phase engram」（每任务 3 个阶段：approach / grasp_and_lift / place_and_release）加视觉伺服，ColorArrangement 单任务实测到 60/100；其 32 任务审计发现 9 个任务按分位数切阶段、13 个任务 phase-1/2 缺视觉输入 [S10]。这反证了「子任务/阶段切分」是当前社区的公共痛点。
- 数据集每个子集自带约 5 种指令改写，加官方描述约 9–11 种表述/任务 [S10]；语言表述多样性并非主要缺口。

**从事实到瓶颈（本轮判断）**
1. **子任务粒度与切换时机**：整任务提示在 32 任务下崩塌，子任务提示有效；但子任务如何切、何时算做完，仍依赖人工或纯视觉大模型，且是编排器的最大误差源（17% 及时切换）。
2. **数据配比只平衡 epoch，不直接优化榜单指标**：排名是 32 任务等权平均成功率，任务数据量与难度极不均衡（2–11 h），sqrt(size) 是合理先验但不是最优分配。
3. **多任务负迁移与训练卫生**：32 任务共享大量原语，但动作尺度、chunk、控制空间偏好、归一化统计各不相同；错误归一化静默失败，验证 loss 不能选模型。
4. **真机泛化是硬约束**：仿真数据不迁移，未见物品/干扰物/背景/人为干扰只能靠真机数据增广与鲁棒策略；单次真机评测只有 10 次/任务，噪声大。
5. **时延与并发是隐性门槛**：~1 s/次策略调用、8 台并发、每 episode 180 s；慢的高层推理（如在线 LLM 规划）直接吃时间。

## 1. 三个灵感词的「可落地转译」

### 1.1 情感语音 → 操作韵律（Manipulation Prosody）
- **先承认接口约束**：标准 API 没有音频，`observation.language` 是固定文本；因此**不能**假设能做语音情感识别，也不应该把"情感语音"直接理解成加一个麦克风。
- **可迁移的方法内核**：语音情感识别依靠韵律（prosody）特征——语速、停顿、能量、音高突变——来推断说话人的隐状态。把同一套方法论平移到操作轨迹：从本体/动作/图像历史提取「操作韵律」：
  - 语速 → 末端速度/角速度；能量 → 加速度峰值、接触冲击（无 F/T，用加速度/夹爪观测突变代理）；
  - 停顿 → 速度低于阈值的驻留；犹豫 → 夹爪指令与观测长期不一致、动作方向反复反转（TabTabTab 实机监控正好抓到「反复命令闭合但观测张开」；他们也发现策略指令反向率 61–69% vs 人类示教 <1%）[S6]；
  - 重音 → 接触瞬间的加/减速；节奏同步 → 双臂速度相关性。
- **用途**：① 自动/弱监督切分子任务，替代手工 phase engram；② 给「这一步做完了吗」提供 30 Hz 的廉价先验与切换事件；③ 失败前兆（犹豫）检测与在线重试；④ 作为极低带宽的子任务条件（副语言 token）。
- **修剪**：真正的语音合成/情感 TTS 增广不进入主方案（无音频输入、文本改写已有 9–11 种）；只保留「重音词/对象词强调」的微消融作为备选。

### 1.2 数据配比 → 指标感知动态配比（MADM）+ 泛化轴增广配比（Axis-Mix）
- **事实约束**：榜单指标是 32 任务等权平均成功率（再步骤分）；任务数据量 2–11 h 不均衡；sqrt(size) 平衡 epoch，但不直接优化「每个 GPU step 对榜首指标的边际增益」。
- **洞见**：把训练配比当预算约束下的在线资源分配问题。权重从 sqrt-size 先验出发，乘上「闭环代理边际收益」的指数更新，受下限、每任务 epoch 上限、KL 锚约束，防止小任务饿死或过拟合。
- **信号选择**：TabTabTab 已证验证 loss 不可靠、仿真不迁移 [S6]，所以 MADM 的反馈必须来自闭环代理（本地真机小样本或可信闭环仿真）与训练期可观测信号（分级 loss、动作平滑度、梯度冲突）的组合；先在 8 个任务上做 3 臂试点，再上 32 任务。
- **增广配比**：把颜色/纹理交换、起始位姿重采样、背景替换、干扰物/遮挡注入视为 5 条泛化轴上的「数据放大器」，按轴固定验证集调权重；前提是只做保标签变换，且每类增广都要过真机小样本回归。
- Axis-Mix 与 P1 联动：韵律切分可以把增广后的轨迹对齐到同一子任务词表，避免增广破坏子任务一致性。

### 1.3 多任务学习 → 技能原语格（Skill Lattice）+ 单策略分层条件化
- **事实约束**：32 任务共享 reach–grasp–lift–move–place–insert–fold–pour 等原语；整任务提示在 32 任务时崩塌，子任务提示是共享词汇 [S6]；规则要求单一模型、不得逐任务调优后拼接 [S1][S12]；评测接口只给文本指令，没有 task id。
- **方案**：用操作韵律边界把 32×~1000 条示教自动切成原语段，聚类成 K≤48 个共享子任务 token（用 LLM 给每个 token 生成短描述），训练**一个共享主干策略** π(a | o, s_k, ℓ)，其中 s_k 是当前子任务 token、ℓ 是 `observation.language`。辅助多任务头：边界预测、犹豫/进度预测、可选未来视觉 latent；用任务均衡损失与梯度冲突度量稳定训练，并用归一化审计避免静默失败。
- **合规性**：所有任务共享同一套权重；子任务 token 是条件输入而非按任务独立的模型；归一化统计在推理时必须可由观测/文本重现（接口不送 task id，不能依赖评测端不存在的 per-task 统计）。

## 2. 创新点清单 v1（P1–P5）

| 优先级 | 编号 | 创新点 | 灵感词 | 主攻瓶颈 | 资源强度 | 预期收益 | 主要风险 |
|---|---|---|---|---|---|---|---|
| ★★★ | P1 | PROSODY-Boundary：操作韵律边界 + 犹豫检测，事件触发编排器 | 情感语音/多任务 | 子任务何时结束、自动切分 | 低 | 高（直接命中头部最大误差源） | 韵律与语义边界弱相关 |
| ★★★ | P2 | MADM：指标感知动态数据配比 | 数据配比 | 32 任务算力分配 | 中 | 中高（同等算力换成功率） | 代理噪声/任务饥饿 |
| ★★ | P3 | Axis-Mix：泛化轴标签化增广与配比 | 数据配比 | 未见物品/背景/位置泛化 | 中 | 中（OOD 提升） | 伪影/几何标签破坏 |
| ★★ | P4 | MT-Hygiene：技能原语格 + 归一化/梯度冲突审计 | 多任务学习 | 多任务负迁移、静默失败 | 低–中 | 中（稳定性/防回归） | 开销、收益不确定 |
| ★ | P5 | 副语言文本提示（对象/动作词强调、改写增广） | 情感语音 | 语言 grounding 边际 | 极低 | 低（备选微消融） | 无接口收益、过拟合提示格式 |

### P1 · PROSODY-Boundary：操作韵律边界与犹豫检测
- **动机**：头部方案已把「子任务选对」做到 93.7%，但「何时结束当前子任务」早期只有 17% 及时切换 [S6]；社区只能手工写 3 阶段 phase engram [S10]。接口无 F/T、无音频，但 30 fps 本体/夹爪/末端数据足够计算韵律特征；犹豫与失败前兆在实机上是可见的（夹爪指令-观测不一致、动作反复反向）[S6]。
- **与现有方案差异**：现有编排器只看视觉、每 16 tick 调一次大模型；阶段标签靠人工或分位数切分。本点把切换判据从「只靠视觉大模型」改成「30 Hz 韵律边界事件 + 视觉确认」的双通道：韵律头每 tick 运行（<2 ms），只在边界/犹豫事件时触发重编排，且把韵律特征作为辅助条件送入策略。同时用韵律自动切分得到跨 32 任务共享的子任务词表，而不是每任务手工定义。
- **技术可行性**：高。特征全来自已公开的 state/action（LeRobot parquet 可直接算，不必解码 796 GB 视频）；切分用候选点（速度局部极小、犹豫峰、夹爪开合突变）上的动态规划/变点检测，复杂度可控；边界头可用 1D Conv/GRU（~1M 参数）；先验标签可来自无监督分段 + 3 个任务少量人工抽检。
- **所需资源**：数据：公开 32 任务本体数据（很小）+ 3 个任务各 20–30 条人工/LLM 抽检边界；算力：<1 GPU-day 训练小头；接口：零改动，仅在 `reset()` 清空韵律状态，推理新增 <2 ms。
- **落地步骤**：(1) 写特征提取器并在 ColorArrangement / OrganizeTools / FoldTowel 上可视化；(2) 变点/DP 分段 + 簇成 K≤48 词表；(3) 抽检边界 F1；(4) 训练边界/犹豫头；(5) 接入现有视觉编排器做事件触发与滞回切换；(6) 闭环 A/B（ColorArrangement 先跑，再真机 30 episodes）。
- **风险**：韵律边界可能不等于语义边界（例如 reach 中途停一下）；操作员风格差异导致阈值漂移；犹豫误报造成频繁重试。缓解：滞回 + 最小驻留 + 冷却时间；视觉完成概率与韵律先验取与门；保留纯视觉回退；按任务做鲁棒 z-score（中位数/IQR）而非全局均值方差。

### P2 · MADM：指标感知动态数据配比
- **动机**：32 任务数据 2–11 h，头部用 sqrt(size) 采样 [S6]；但排名是 32 任务等权平均，任务当前成功率、难度、边际学习速度差异很大。总步数固定时，把算力从「已接近天花板或提升缓慢」的任务挪给「低成功但可提升」的任务，可能直接抬升平均成功率。
- **与现有方案差异**：sqrt(size) 是静态先验、只平衡 epoch；常见做法是均匀混训或按数据量加权。MADM 把配比定义为受约束在线优化：先验 p⁰ ∝ sqrt(n_t)，按闭环代理边际收益更新，受任务下限 ε/K、每任务最大 epoch 上限、KL(p‖p⁰)≤ρ 约束；不使用验证 loss 作为唯一信号。
- **技术可行性**：中高。需要每任务的轻量闭环代理评测（可先用 8 任务小子集 + 闭环仿真/本地真机 20–30 episodes），更新频率每 2k–5k 步一次；实现只是采样权重与线性约束投影；训练框架需支持按任务权重采样（LeRobot/自研均可）。
- **所需资源**：数据：公开 32 任务 + 每任务留出集；算力：代理评测占训练预算 5–10%，MADM 本身几乎不增算力；接口：无改动，训练日志需按任务打点。
- **落地步骤**：(1) 固定 3 臂：uniform / sqrt-size / MADM；(2) 先 8 任务 × 固定 20k 步试点，用闭环代理选信号；(3) 加入 KL/下限/上限，检查每任务样本覆盖与 epoch；(4) 32 任务 3 臂对照（固定总步数），报告方差；(5) 胜出后与 P1 联调（MADM 会把更多步分给子任务切换失败率高的任务）。
- **风险**：代理信号噪声大或与真机不一致（17% 翻转、验证 loss 失效 [S6]）；权重塌缩到少数任务；小任务过拟合；训练非平稳。缓解：EMA + 保守步长、KL 锚、下限/上限、每 R 步强制回看被降权任务、预注册 2 个主要终点（平均成功率、最差 5 任务成功率）；若代理不可信，退回 sqrt-size。

### P3 · Axis-Mix：泛化轴标签化增广与配比
- **动机**：TabTabTab 实测颜色交换 + 起始位置平移「停止过拟合并显著提升未见布局」[S6]；评测含位置、干扰物、背景、未见物品、人为干扰 5 轴；真机数据只有 32 任务示教，无法靠仿真补（仿真增益不迁移）。因此图像/几何增广是少数能低成本扩大真机数据支撑的杠杆。
- **与现有方案差异**：现有增广多为散点技巧；本点把增广组织成「轴→变换→验证集→权重」的可审计配置，按轴权重可进入 MADM，且只保留保标签、可几何核验的变换；给每类增广设真机回归门。
- **技术可行性**：中。颜色/纹理替换、起始位姿重采样、桌面背景替换（需要物体/桌面分割或背景板替换）较可行；干扰物叠加和人体遮挡（可合成手臂/物体进入视野）真实感有限，先做低成本版本并过真机门；分割可用 SAM2 类模型，或利用腕/头视角差做变化检测。
- **所需资源**：数据：公开图像（全量约 796 GB [S10]；可先只处理 8 个任务）；算力：离线增广管线 + 分割模型推理，数 GPU-days；接口：无改动。
- **落地步骤**：(1) 定义 5 轴验证集（每轴 20–50 episodes，优先复用公开数据切分）；(2) 实现 4 类保标签变换：色彩/纹理、起始位姿、背景替换、轻度遮挡/干扰物；(3) 几何/标签自动核验（动作目标随位姿平移、夹爪接触点一致）；(4) 小规模离线训练 + 闭环 A/B；(5) 调轴权重并做真机回归；(6) 只把通过门的变换纳入正式训练配比。
- **风险**：增广伪影成为捷径（模型学背景合成边界）；几何变换错位导致动作标签错误；仿真式增广可能重演「仿真不迁移」；真机小样本回归功效不足。缓解：保守变换、几何核验、每类增广单独 A/B、先做 2 轴（颜色+位姿）再扩。

### P4 · MT-Hygiene：技能原语格 + 归一化/梯度冲突审计
- **动机**：32 任务共享原语但动作尺度/控制空间/预训练偏好不同：头部提醒归一化错了会静默失败，验证 loss 不可选模型，joint/ee 取决于预训练 [S6]；社区审计发现 13/32 任务 phase 阶段缺视觉、9 个任务阶段按分位数切 [S10]；多任务硬混训容易出现梯度冲突与任务塌缩。
- **与现有方案差异**：把「归一化」和「梯度健康」从隐含实现细节提升为可测、可门禁的一等模块：每任务统计审计（train/eval 偏移、逐维尺度）、共享主干梯度余弦监控、CAGrad/GradNorm/不确定性加权消融；把子任务 token 作为共享条件而非任务 one-hot，使推理时无需 task id；辅助头（边界/犹豫/进度）以多任务方式训练，但推理可裁剪回单策略。
- **技术可行性**：高。标准多任务训练技巧 + 少量日志；无需新数据或接口变更；主要风险是工程复杂度和额外显存/时间。
- **所需资源**：数据同公开 32 任务；训练开销约 +10–20%（逐任务梯度采样）；接口无改动；推理保持单一策略（子任务 token 条件化不增加第二个策略）。
- **落地步骤**：(1) 对 32 任务动作/状态做统计审计，比较全局 z-score、MAD、按文本条件的归一化；(2) 记录同 batch 多任务梯度余弦与 loss 尺度；(3) 小任务对照：baseline vs loss 均衡 vs CAGrad；(4) 检查子任务辅助头不降低主任务 MAE；(5) 把审计写成 CI 断言（统计偏移 >0.1σ 即失败）。
- **风险**：梯度手术在异构任务上可能伤害主任务；开销拖慢迭代；收益可能被提示工程淹没。缓解：作为消融/防回归设施，不单独当主创新；先只做归一化审计与 loss 尺度均衡。

### P5 · 副语言文本提示（观察项，低优先级）
- **动机**：子任务提示有效，说明指令措辞会影响策略；TTS 情感语音的副语言信息无法通过当前 API 传入，但「重音词/对象词强调」可以在文本层模拟。
- **与现有方案差异**：把情感语音的「重音」转成文本强调（如 "pick up the RED block"、对象词加引号）或 LLM 改写；不改接口。
- **技术可行性**：高，但**预期收益低**：数据已有 9–11 种改写 [S10]，评测指令固定文本，格式过拟合风险高。
- **所需资源**：仅文本生成；几乎零算力。
- **落地步骤**：作为 P1 的消融：同一子任务提示集对比普通/强调/改写三版本，若闭环提升 <2 个百分点则淘汰。
- **风险**：浪费轮次；对固定评测指令无效；把预算从 P1/P2 挪走。

## 3. 本轮修剪（明确不做/降级）
1. **真实音频/情感语音模型**：接口无音频，不做；仅保留 P5 文本强调微消融。
2. **在线 LLM 高层规划**：TabTabTab 实测思考时间超过 180 s 限制 [S6]；降级为异步/每 16 tick 的轻量编排器或事件触发。
3. **仿真数据与大规模仿真 RL 为主**：仿真增益不迁移真机，且重建 32 个可信场景慢 [S6]；仿真只做闭环代理/排序，不把仿真分数当结论。
4. **逐任务独立微调后拼接**：规则要求单一模型 [S1][S12]，不做。
5. **从零重训大基座**：成本高；优先公开权重（UniFoLM 系列 / FLUX 3 Action / LingBot-VLA 2.0）继续微调与 LoRA [S8][S9][S11]。
6. **把验证 loss 当模型选择依据**：已被头部证伪 [S6]；只做训练监控，不做选模。

## 4. 本轮最大风险（一句话）
**若操作韵律边界与语义子任务边界弱相关，P1 的自动切分与事件触发会把长时程任务切碎、频繁打断策略，反而不如纯视觉编排器；因此先用 3 个任务的边界 F1 与 ColorArrangement 闭环 A/B 双门控，未过门不推广到 32 任务。**

## 5. 本轮最值得押注的创新点（一句话）
**最值得押注 P1：用 30 Hz 的「操作韵律边界 + 犹豫检测」给现有视觉编排器补上「这一步何时结束」的判据——零新增传感器、直击头部方案最大误差源、两周内可用公开数据完成门控验证。**

## 6. 来源（均于 2026-12-27 检索/访问）
- [S1] UniBot 世界挑战赛官网首页与挑战赛页：https://unibot.unitree.com/ ；https://unibot.unitree.com/challenges.html
- [S2] 官方排行榜与运行记录（本轮显示「即将发布/Coming Soon」）：https://unibot.unitree.com/leaderboard.html ；https://unibot.unitree.com/runs.html
- [S3] 官方提交模板 README（策略接口、观测/动作目录、端口与 token、延迟可信度）：https://github.com/unitreerobotics/unibot_submission
- [S4] 社区接口一致性测试 PR：https://github.com/unitreerobotics/unibot_submission/pull/1
- [S5] UniBot-V1 Challenge Dataset 集合（32 子集、169 h 口径）：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ；数据结构示例：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup
- [S6] TabTabTab 参赛复盘博客（2026-12-18；31.6%/52.1、子任务编排、sqrt 采样、真机数据、评测统计）：https://tabtabtab.ai/blog/unibot-challenge
- [S7] Kinetic Blocks 数据集卡片（33,276 episodes、169 h、LeRobot v3、约 25 GB/task）：https://kineticblocks.com/open-data/unitree-unibot-v1-challenge
- [S8] 官方 UniFoLM-VLA 代码与训练配置说明（动作 chunk/dim/归一化）：https://github.com/unitreerobotics/unifolm-vla ；项目页：https://unigen-x.github.io/unifolm-vla.github.io
- [S9] 社区 LingBot-VLA 2.0 UniBot LoRA（6.3B、32 任务、单卡 10k 步，仅开环结果）：https://huggingface.co/ezhoureal/lingbot-vla-v2-unibot-lora
- [S10] 社区 multimodal-memory 项目 MODEL.md（每任务 5 种指令改写、手工 phase engram、混合 CPU 部署经验）：https://github.com/palontologist/unibot-muscle-memory/blob/main/MODEL.md
- [S11] FLUX 3 Action 模型说明（7B WAM、32 步 chunk、视频 latent 联合预测）：https://bfl.ai/models/flux-3-action ；https://huggingface.co/blog/black-forest-labs/flux-3-action
- [S12] 中文媒体对赛事的规模与规则报道：凤凰网 https://tech.ifeng.com/c/8ueO0H1KMK7 （32 项任务、32,000 样本、169 h、五类泛化、双计分）；新浪科技 https://finance.sina.com.cn/tech/it/2026-07-10/doc-inihinfx8458209.shtml ；什么值得买转载 https://post.smzdm.com/p/aom7nmp7 （明确写「单一策略完成全部 32 项、禁止逐项调优组合」，系其转述官方微信）
- [S13] 官方比赛规则（飞书文档，本轮抓取时正文未渲染）：中文 https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh ；英文 https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh
- 说明：官方飞书规则文档在当前环境未能渲染正文（JS/登录限制），规则细节以官网、官方 GitHub 与头部复盘交叉核对；涉及「禁止逐任务调优拼接」的表述来自媒体转述，报名/提交前应以 [S13] 官方规则为准。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# PROSODY-Mix v1 产物：操作韵律边界 × 指标感知配比 × 技能原语多任务策略

> 对应想法区 P1–P5；检索日期 2026-12-27；来源编号 [S1]–[13] 沿用想法区文末清单。本轮最小闭环 = **P1（韵律边界/犹豫检测接入现有视觉编排器）**；P2/P3 作为训练配比加乘；P4 作为训练卫生与防回归；P5 仅做微消融。

## 0. 与公开最强方案的差异总览

| 维度 | 公开最强参考（TabTabTab，自述成功率 31.6%）[S6] | PROSODY-Mix v1 |
|---|---|---|
| 任务/子任务条件 | 人工定义的子任务文本提示；整任务提示在 32 任务下崩塌 | 自动切分得到的共享子任务 token 词表 K≤48 + 原始文本指令 |
| 子任务切换 | 视觉编排器每 16 tick 选下一步；结束判据是最大误差源（早期 17% 及时切换） | 视觉编排器 + 30 Hz 操作韵律边界/犹豫事件触发；滞回 + 最小驻留 + 冷却 |
| 数据配比 | 按 sqrt(数据量) 静态采样 | MADM：sqrt 先验 × 在线代理边际收益，KL/下限/上限约束 |
| 增广 | 颜色交换 + 起始位置平移 | 轴标签化增广库 + 验证集调轴权重 + 保标签核验 |
| 多任务 | 共享策略 + 提示 | 单策略以子任务 token 条件化 + 边界/犹豫/进度辅助头 + 归一化与梯度冲突审计 |
| 时延 | 每调用约 1 s；每机 2×H20 策略 + 1×H20 编排器，动作缓存 | 同量级；新增韵律模块 <2 ms，事件触发减少重编排，缓存 second half chunk |
| 合规 | 单模型完成 32 任务（官方规则 [S13]） | 同一套共享权重；子任务选择器为轻量辅助，不用 task id、不按任务分权重 |

## 1. 符号、接口与硬约束

- 观测（字段名以官方 README [S3] 为准）：4 路 RGB（头部左右、腕部左右）；左右臂 7 维关节、左右夹爪 1 维、下半身 15 维、左右腿 6 维、左右末端位姿（相对 base/torso）6 维、torso 6 维、D435 相关 6 维、腰部 3 维、末端位姿有效标志 1 维；`observation.language` 为字符串（episode 内不变）。**无音频、无 F/T、无 task id。**
- 动作：`joint` 或 `ee` 空间；README 展示的动作键包括左右臂、夹爪、下半身、腿、末端位姿等（最终以 submission 模板为准）；策略返回 `[action_chunk_size, action_dim]` 的动作块与 `{"meta": {"token": ...}}`。
- 服务：N 个连续端口（8765 起），每 episode 调 `reset()`；延迟被官方记录并可能披露；token 须同时出现在握手与每条 action 中。
- 硬约束：① 单一共享模型处理 32 任务，禁止按任务独立调优后拼接；② 推理不能依赖评测端 task id；③ 不新增传感器；④ 180 s/episode、每任务 10 次；⑤ 所有归一化统计必须来自训练数据并可随权重保存，避免 train/eval 偏移静默失败。
- 记号：
  - `o_t`：t 时刻观测；`ℓ`：文本指令；`a_t`：动作；`H=32`：模型规划步数；`H_exec=16`：对外声明执行块长。
  - `n_k`：任务 k 示教条数；`K≤48`：子任务原语数；`S`：总训练步数；`E`：每任务最大 epoch 数。
  - `b_t`：韵律边界概率；`h_t`：犹豫指数；`q_t`：视觉完成概率；`s_k`：子任务 token。
  - `p_t`：任务采样分布（MADM）；`Δ_t`：任务 k 的闭环代理边际收益；`p⁰_t ∝ √n_k`。

## 2. 形式化定义

**D1（操作韵律特征）** 对窗口 W（默认 30 帧 = 1 s）定义
`r_t = [v_L, v_R, a_L, a_R, pause, mis_L, mis_R, rev, sync, peak, do_L, do_R]`。
其中 `v=||dp_ee/dt||`；`a=||dv/dt||`；`pause=I[v<v_pause]` 的窗口占比；`mis=I[|g_cmd-g_obs|>δ_g]`（夹爪指令开度与观测开度差）；`rev` 为末端速度方向反转比例（实机失败特征：策略反向率 61–69% vs 示教 <1% [S6]）；`sync` 为双臂速度余弦；`peak` 为夹爪闭合阶段加速度峰值（接触冲击代理）；`do` 为夹爪开度变化率。每个 episode 内用在线中位数/IQR 稳健标准化（不需要 task id）；均值方差统计随权重保存。

**D2（韵律边界头）** `b_t = g_ψ(r_{t-W:t}) ∈ [0,1]`，1D Conv ×3 + GRU（≤1M 参数）。
弱监督切分：候选点集 `C` 由速度局部极小、犹豫峰、夹爪开合突变组成（每 episode ≤100 个）；在 `C∪{0,T}` 上做动态规划：
`F(j) = min_{i<j, j-i≥L_min} [ F(i) + SSE(r_{i:j}) + λ ]`，回溯得到切点。边界头用 `b_t` 预测这些切点，训练目标为 BCE；先在 ColorArrangement / OrganizeTools / FoldTowel 三任务人工抽检 20–30 条计算 F1。

**D3（犹豫指数与事件）**
`h_t = β h_{t-1} + (1-β)·( α₁ I[|g_cmd-g_obs|>δ_g] + α₂ I[rev_t>ρ] + α₃ I[pause & grip_closing] )`。
事件触发：`e_t = (b_t > τ_b ∨ h_t > τ_h) ∧ (t - t_last_event > c_e)`；阈值按训练集 95 分位初始化，再用闭环验证校准。行为语义：犹豫不是"慢"，而是"指令想动但本体没跟上 / 方向反复"。

**D4（技能原语格）** 对 D2 得到的每段提取段嵌入（均值池化 + 段首尾差分），k-means 聚成 `K≤48` 簇；簇覆盖至少 90% 段、每簇 ≥1% 段；用 LLM 根据段特征与所属任务文本给簇起短描述（reach / grasp / lift / place / press / insert / pull / pour / fold / handover 等）。词表全局共享，推理只用 `(s_k, ℓ)`，不输入 task id。

**D5（单策略分层条件化）** 共享策略 `π_θ(a_{t:t+H}, z_t | o_t, s_t, ℓ)`；`s_t` 经嵌入 + FiLM/交叉注意力注入主干；所有 32 任务同一套权重。辅助头（边界、犹豫、步骤进度、可选 video latent）与主任务多任务训练；推理可裁剪辅助头，保持"一个模型"口径。

**D6（带滞回的切换判据）** 设 `q_t` 为视觉编排器的当前子任务完成概率（或下一子任务分布熵/切换分数）。切换当且仅当：
`(b_t > τ_b for m_b ticks ∧ q_t > τ_q^low)` 或 `q_t > τ_q^high for m_v ticks`，
同时满足 `t - t_last_switch ≥ d_min`（最小驻留）且距上次切换 ≥ 冷却时间；`τ_q^low<τ_q^high` 构成滞回。编排器不再无条件每 16 tick 重算：每 16 tick 必查一次，其余时刻仅由韵律事件触发；若触发且子任务改变，作废旧动作缓存。

**D7（MADM：指标感知数据配比）**
先验 `p⁰_k = √n_k / Σ_j √n_j`。在总步数 S 下求解：
`max_p Σ_k p_k Δ_k − (1/η) KL(p‖p⁰)`，满足 `Σp_k=1`，`p_k ≥ ε/K`（如 ε=0.3），`p_k ≤ min(1, E·n_k/S)`（最大 epoch 上限，如 E=2），`KL(p‖p⁰) ≤ ρ`。
用指数梯度/镜像下降：`u = log p + η Δ̂`，softmax 后投影到约束集（二分步长 + clip + 归一化，失败回退 p⁰）。`Δ̂` 为代理指标增益的 EMA；每 R=2k–5k 步更新，前 10–20% 步用 p⁰ 预热。

**D8（Axis-Mix 增广配比）** 增广族 `T_a`，轴 `a ∈ {color, pose, background, distractor, human_occlusion}`；按 `q(a)` 采样；只保留保标签变换：位姿平移 δ 时末端目标位姿同步平移 δ 或按基座变换重算，夹爪开合时序不变；每轴独立 holdout（20–50 episodes）调 `q(a)`，先上线 color+pose 两轴。

**D9（多任务损失与归一化审计）**
`L = Σ_k p_k [ L_act^(k) + λ_b L_b + λ_h L_h + λ_p L_prog ]`，`L_act` 为归一化空间 flow-matching/L1；各辅助头按任务内尺度缩放。统计审计：所有动作/状态键做 z-score（或 MAD），与全局共享统计对齐；记录同 batch 多任务共享主干梯度余弦 `cos(g_k,g_l)`，若持续为负则启用 CAGrad/PCGrad/不确定性加权作消融。**审计断言**：任何键 train/heldout 统计偏移 >0.1σ 即阻塞训练。若采用子任务条件归一化，必须由模型权重内部预测仿射参数，不在评测端按任务切统计。

**D10（评测与门控）** 主指标：32 任务平均成功率；次指标：平均步骤分。成对评测（同场景/同种子），采用 17% 翻转率对应的功效近似：`n≥(115.4/δ)²`（δ 为可分辨百分点：n=100→约 12 pt，n=400→约 6 pt）[S6]。
门控：G1 韵律边界 F1≥0.75（3 任务抽检）；G2 ColorArrangement 闭环 n=100 配对，progress 或 success 至少 +10 pt 且不慢于基线；G3 3 个短任务回归 ≤3 pt；G4 真机 30 episodes 提升或持平；G5 接口一致性测试全过。任一不满足，不把对应模块推到 32 任务。

## 3. 数据结构与伪代码

```python
from dataclasses import dataclass, field
import numpy as np

@dataclass
class ProsodyCfg:
    dt: float = 1.0 / 30.0
    win: int = 30
    pause_speed: float = 0.02     # m/s，按数据统计校准
    grip_eps: float = 0.03        # 归一化夹爪开度
    rev_frac: float = 0.35
    ema_beta: float = 0.9
    tau_b: float = 0.6
    tau_h: float = 0.7
    cooldown: int = 15            # ticks

@dataclass
class ProsodyOut:
    r: np.ndarray                 # D1 特征
    b: float                      # D2 边界概率
    h: float                      # D3 犹豫指数
    event: bool

class ProsodyTracker:
    def __init__(self, cfg: ProsodyCfg):
        self.cfg = cfg
        self.hist = []            # deque(maxlen=win) of raw positions/gripper
        self.h = 0.0
        self.last_event = -10**9

    def reset(self):
        self.hist.clear(); self.h = 0.0; self.last_event = -10**9

    def update(self, ee_l, ee_r, grip_l_cmd, grip_l_obs, grip_r_cmd, grip_r_obs, tick):
        # ee_*: 基座系位置；grip_*_cmd 为上一动作的夹爪目标，grip_*_obs 为当前观测
        self.hist.append((ee_l, ee_r, grip_l_cmd, grip_l_obs, grip_r_cmd, grip_r_obs))
        ...
        vL = self._vel(self.hist, "l"); aL = self._acc(self.hist, "l")
        misL = abs(grip_l_cmd - grip_l_obs) > self.cfg.grip_eps
        rev = self._reversal_fraction(self.hist)
        pause = np.mean([s < self.cfg.pause_speed for s in speeds])
        r = self._robust_z(np.array([...]))
        self.h = self.cfg.ema_beta * self.h + (1 - self.cfg.ema_beta) * self._hes_inst(...)
        b = 0.0  # 仅在满窗且模型加载后由 BoundaryHead 给出
        event = (b > self.cfg.tau_b or self.h > self.cfg.tau_h) and (tick - self.last_event > self.cfg.cooldown)
        if event: self.last_event = tick
        return ProsodyOut(r=r, b=b, h=self.h, event=event)
```

```python
def segment_dp(r, candidates, lam=2.0, min_len=8):
    # r: [T, d] 已标准化；candidates: 候选切点（升序，去重）
    pts = sorted(set([0, len(r)] + [c for c in candidates if min_len <= c <= len(r)-min_len]))
    m = len(pts)
    F = np.full(m, np.inf); back = np.zeros(m, dtype=int); F[0] = 0.0
    for j in range(1, m):
        for i in range(j):
            if pts[j] - pts[i] < min_len: continue
            seg = r[pts[i]:pts[j]]
            cost = float(np.sum((seg - seg.mean(0)) ** 2)) + lam
            if F[i] + cost < F[j]:
                F[j] = F[i] + cost; back[j] = i
    cuts = []
    j = m - 1
    while j > 0:
        j = back[j]
        cuts.append(pts[j])
    return sorted(cuts)
```

```python
def project_constrained(p, prior, cap, floor, rho, iters=40):
    # 投影到 {sum=1, floor<=p<=cap, KL(p||prior)<=rho}；二分步长
    p = np.clip(p, floor, cap); p = p / p.sum()
    if np.sum(p * np.log((p + 1e-12) / (prior + 1e-12))) <= rho:
        return p
    for _ in range(iters):
        # 朝 prior 插值直到满足 KL 与约束，再归一化/裁剪
        ...
    return prior.copy()

def madm_update(p, delta_ema, prior, cap, floor=0.3/32, eta=0.5, rho=0.1):
    u = np.log(p + 1e-12) + eta * delta_ema
    u -= u.max(); q = np.exp(u); q /= q.sum()
    return project_constrained(q, prior, cap, floor, rho)
```

```python
# 提交热点路径（字段名请按官方 README 核对）
class ProsodyMixPolicy:
    H_PLAN = 32
    H_EXEC = 16

    @property
    def metadata(self):
        return {
            "control_space": "ee",            # 或 joint：按基座预训练实验决定 [S6][S8][S9]
            "obs_delta_indices": {            # 最小化只声明用到的键
                "observation.language": [0],
                "observation.images.cam_left_high": [0],
                "observation.images.cam_right_high": [0],
                "observation.images.cam_left_wrist": [0],
                "observation.images.cam_right_wrist": [0],
                "observation.state.left_arm": [-4, -2, 0],
                "observation.state.right_arm": [-4, -2, 0],
                "observation.state.left_gripper": [-4, -2, 0],
                "observation.state.right_gripper": [-4, -2, 0],
                "observation.state.left_ee_pose": [-4, -2, 0],
                "observation.state.right_ee_pose": [-4, -2, 0],
                "observation.state.lower_body": [-2, 0],
            },
            "image_resize": {"cam_left_high": [240, 320], "cam_right_high": [240, 320],
                             "cam_left_wrist": [240, 320], "cam_right_wrist": [240, 320]},
            "action_chunk_size": self.H_EXEC,
            "token": self.token,
        }

    def reset(self):
        self.tracker.reset()
        self.subtask = None
        self.plan = None
        self.tick = 0
        self.since_orch = 0

    def get_action(self, obs):
        p = self.tracker.update(self._extract(obs), tick=self.tick)
        need_orch = (self.subtask is None) or p.event or (self.since_orch >= 16)
        if need_orch:
            new_subtask = self.orchestrator(obs, self.subtask, p)   # 轻量 VLM/LoRA，缓存
            if new_subtask != self.subtask:
                self.plan = None                                    # 作废旧动作块
            self.subtask = new_subtask
            self.since_orch = 0
        if self.plan is None or len(self.plan) == 0:
            self.plan = self.policy(obs, self.subtask)              # H_PLAN=32 步
        chunk = self.plan[: self.H_EXEC]
        self.plan = self.plan[self.H_EXEC:]
        self.tick += 1; self.since_orch += 1
        return chunk, {"meta": {"token": self.token}}
```

说明：`metadata` 中 `image_resize` 的具体键/尺寸与 `obs_delta_indices` 的键名必须逐项对照 [S3] README 与 PR 的一致性测试 [S4]；上例仅表示"最小声明 + 16 步执行 + 32 步内部规划"的做法。

## 4. 系统架构与时延预算

```
4×RGB + state/action 历史
        │
        ▼
ProsodyTracker（30 Hz，np/jit，<1 ms）
        │  r_t
        ▼
Boundary/Hesitation Head（1D Conv+GRU，<2 ms）
        │  b_t, h_t, event
        ├── event 或每 16 tick ──► Orchestrator（Qwen LoRA / 小 VLM，缓存；~0.3–0.5 s，仅事件时调用）
        │                                  │ s_k
        ▼                                  ▼
                Shared Policy πθ（7B 级 WAM/VLA，H=32 步；~0.5–1 s/调用）
                                   │ 前 16 步
                                   ▼
                              执行 + 缓存后 16 步（子任务改变则丢弃）
```

- 单步预算目标：韵律特征 <1 ms；边界/犹豫头 <2 ms；每 16 tick 或事件时编排器 ≤0.5 s；策略每次 ~0.5–1 s；8 台并发下 p95 ≤1.0 s/调用（头部实测 ~1 s/调用 [S6]）。
- 事件触发上限：每分钟最多 N_event 次重编排；连续犹豫但无子任务变化时只标记、不重算；进入 episode 末尾/超时 5 s 前不改变长时程子任务。
- 多实例：每个端口/评测环境独立 `ProsodyTracker` 与 `plan` 缓存；权重只读共享；`reset()` 必须在 50 ms 内清空全部状态。

## 5. 实验设计（E1–E12）

| 编号 | 假设/问题 | 数据与设置 | 主要指标与通过线 | 失败后动作 |
|---|---|---|---|---|
| E1 | 韵律切点与语义子任务边界一致 | 3 任务各 60 条；人工/LLM 抽检 | 边界 F1≥0.75；过切率≤1.5× | 降低事件权重，退回纯视觉 |
| E2 | 犹豫可预测失败前兆 | 32 任务失败 vs 成功轨迹各 100 条 | AUROC≥0.80；误报≤5%/min | 只保留夹爪 mismatch 单特征 |
| E3 | 共享原语词表有覆盖且不冗余 | 32 任务全部段 | K≤48 覆盖≥90% 段；每 token≥1% | 调 K / 合并簇 |
| E4 | 子任务 token 条件化优于纯文本 | 留出 8% 轨迹；同样本同算力 | 长时程任务 MAE 降≥5%，短任务不变差 | 只用文本条件 |
| E5 | 韵律边界+事件触发改善闭环切换 | ColorArrangement 配对 n=100（闭环仿真或本地真机） | progress/success≥+10 pt；切换延迟降 | 不推广到 32 任务 |
| E6 | MADM 优于 uniform/sqrt | 先 8 任务 20k 步，再 32 任务固定步数 3 臂 | 代理平均 progress +5 pt；最差 5 任务不降 | 回退 sqrt |
| E7 | Axis-Mix 提升 OOD | 5 轴 holdout，先 color+pose | OOD 平均 +8 pt；真机不回归 | 移除伪影大的变换 |
| E8 | 归一化/梯度审计消除静默失败 | 32 任务全量统计检查 + 小规模消融 | 统计偏移断言通过；梯度余弦>-0.2 | 仅保留审计断言 |
| E9 | 新增模块不破时延/并发 | 8 端口并发压测 | p95≤1.0 s；事件率≤阈值 | 降编排频率/缓存计划 |
| E10 | 真机小样本门 | 本地或官方 30 episodes（3 任务×10） | 成功率≥基线或 +10 pt | 停止扩展，回炉 E1/E5 |
| E11 | 统计功效足够 | 同一 checkpoint 重复评测 | 按配对 bootstrap 报 CI；必要时扩到 n=400 | 不做小效应结论 |
| E12 | 接口一致性 | submission 模板 + PR #1 测试 | 全部通过；多端口状态隔离 | 修复后再提交 |

建议节奏：第 1–2 周 E1–E3（纯离线，不需要真机）；第 3–4 周 E4–E5（现有开放权重 + 轻量编排器）；第 4–6 周 E6–E7；第 6–8 周 E8–E9；第 8 周后 E10–E12 与整机联调。

## 6. 资源与合规检查表

| 项目 | 最小可行 | 推荐/上限 |
|---|---|---|
| 公开数据 | 先取 4–8 任务子集（官方 32 任务数据全部公开 [S5]） | 32 任务全量（约 811 GB，第三方统计 [S7]）；3 任务×20–30 条人工边界抽检 |
| 训练算力 | 韵律头 + 原语聚类 <1 GPU-day；策略用公开权重 LoRA（社区 10k 步单卡 4090 有先例但仅开环 [S9]） | 参照头部：32 任务 81k 步约 8 卡 × 21 天（原文未标卡型）[S6]；推理按 8 台×3×H20 规划 [S6] |
| 推理 | 单卡可跑 7B 级 WAM/VLA + 小编排器 | 每台机器人 2 卡策略 + 1 卡编排器（可复用头部配置）[S6] |
| 软件/接口 | 官方 submission 模板 + PR #1 一致性测试 [S3][S4] | 8 端口并发、状态隔离、日志记录每次时延与切换 |
| 标注/评测 | ColorArrangement 先闭环；每轴 20–50 episodes | 官方 32×10×180 s；按 17% 翻转率做功效规划 [S6] |

**合规自查（提交前逐项打勾）**
- [ ] 所有 32 任务使用同一套策略权重，无按任务的独立模型/专家；子任务词表全局共享；推理输入不含 task id。
- [ ] 编排器与韵律辅助头的作用可解释，不构成按任务调优拼接；规则原文以 [S13] 飞书文档为准。
- [ ] 文本指令来自 `observation.language`；不做 prompt 注入/写死特定评测指令。
- [ ] 无音频/额外传感器假设；归一化统计随权重固化，训练/评测一致。
- [ ] episode 间状态隔离：`reset()` 清空韵律滑窗、犹豫 EMA、子任务、动作缓存。
- [ ] 单步 p95 时延满足预算；缓存重算只在子任务变化时发生；不进行评测期在线学习。
- [ ] 动作块形状、dtype、token、`metadata` 字段通过官方一致性测试。

## 7. 风险登记表

| 风险 | 触发信号 | 影响 | 缓解 | 止损线 |
|---|---|---|---|---|
| 韵律边界≠语义边界 | E1 F1<0.75 或过切>1.5× | 策略被切碎、频繁重编排 | 降低 P1 权重；仅用夹爪 mismatch/停顿特征；保留视觉编排器兜底 | E5 不达标即不推广 |
| 犹豫误报/重试抖动 | 事件率>阈值、闭环分数下降 | 长时程任务失败 | 滞回 + 最小驻留 + 冷却；与视觉完成概率取与门 | E9 时延或 E5 回归即回退 |
| MADM 代理信号失真 | 代理升、闭环不升 | 权重错配、任务饥饿 | KL 锚、下限/上限、EMA、固定回看；仅用闭环代理 | E6 无增益保留 sqrt |
| 增广伪影/标签错位 | 几何核验失败或真机回归 | 学捷径、真机掉点 | 只保留保标签变换；逐类真机门；先 2 轴 | 任一真机回归>3 pt 移除该类 |
| 归一化静默失败 | 审计断言失败或动作尺度异常 | 大批任务无声崩坏 | 训练前统计审计 + CI 断言；全局/条件归一化消融 | 断言失败阻塞训练 |
| 时延/并发超标 | 压测 p95>1 s | 官方记录变差、评测不完整 | 事件触发、缓存计划、小编排器、跨端口共享只读权重 | 降级到纯视觉 16 tick 编排 |
| 真机样本不足 | 30 episodes CI 过宽 | 误判收益 | 配对设计、按 17% 翻转率算 n、必要时 n=100/400 | 不做小效应结论 |
| 规则/口径变化 | 官方规则或榜单更新 | 方案不合规 | 提交前逐条对照 [S13]；关注官方公告 | 立即调整 |

## 8. 本轮迭代记录与下一轮问题

- **新增**：P1 操作韵律边界/犹豫检测；P2 MADM；P3 Axis-Mix；P4 技能原语格与归一化/梯度审计；P5 副语言文本提示（观察项）。
- **修剪/降级**：真实音频情感识别、TTS 情感增广、在线 LLM 高层规划、仿真主导训练、逐任务微调拼接、从零重训基座、用验证 loss 选模型。
- **下一轮待查**：① 官方规则原文（飞书 [S13] 是否允许「策略模型 + 轻量闭环选择器」两模块；头部公开做法可作先例但需以官方口径为准）；② 官方 leaderboard 是否已发布以及榜首分数与方案；③ FLUX 3 Action / UniFoLM / LingBot 在 UniBot 上的实际闭环可用性与显存/时延；④ 公开数据中夹爪指令与观测的对应字段是否足以在线计算 mismatch；⑤ 官方 image_resize 支持尺寸与多相机同步方式；⑥ ColorArrangement 的可复现闭环评测基础设施（仿真或本地真机）。
- **本轮结论一句话**：先押 P1（韵律边界 + 犹豫检测）接入视觉编排器，P2/P3/P4 作为训练配比与稳定性增益，等 E1/E5 门控通过再扩到 32 任务。

---

**当前最值得押注的创新点（一句话）**：用 30 Hz 的「操作韵律边界 + 犹豫检测」给现有视觉编排器补上「这一步何时结束」的判据——零新增传感器、直击头部方案最大误差源、可在两周内用公开数据完成门控验证。
<!-- ARTIFACT:END -->
