<!-- IDEA:START -->
# 想法区 · UniBot 世界挑战赛（灵感词：轻量化设计 / 语言指令 / 常识推理）

> 灵感驱动研究循环 · 第 6 轮 · 目标赛事：Unitree UniBot World Challenge（G1 人形，32 项桌面任务，5 类泛化，单模型通才，远程 API）· 检索日期 2026-12-19
> 轮次说明：状态文件已有第 1–5 轮产出，本轮按 **第 6 轮** 处理。本轮不推倒重来：保留 I-12 的 joint-drive、Δ 接触代理、铰接原语、接触残差与恢复骨架；修剪掉「重模型 + 语言当附属 token + 技能 MoE 当多专家」的路线；把「轻量化—语言—常识」收敛为 **I-13 LCP-VLA（Language-Compiled Policy VLA）**。

## 1. 本轮先核实：榜单没变，但语言管道里有一个被忽略的 bug

### 1.1 榜单与任务：终态接触相仍是最大漏点（检索 2026-12-19）

- 榜首 **MolmoAct/DexHacker 29.7% / 步骤分 39.0**；WALLOSS 28.5/38.9；DreamZero 27.9/37.9；Spirit 25.9/34.4；DM 23.5/31.7；PI 22.8/30.6；GigaBrain 22.6/29.5；GR00T 20.5/28.1 [S18]。
- 官方口径 32 任务 / 32,000 集 / 169 h；HF 集合实际 **32 数据集 / 33,276 集 / 18,282,246 帧 / 169.28 h**（30 fps）[S19][S65]。
- 逐任务平均长度差异极大：ToolboxStorage 37.6 s、StorePaddle 34.1 s、SpellRobot 31.2 s、PackPhone 29.2 s、FoldTowel 25.8 s；HangCup 6.2 s、StackBowls 10.1 s、OrganizeBookshelf 10.3 s [S65]。
- 步骤分 39.0 > 成功率 29.7：大量 rollout 已走到后段，却卡在终态 / 接触相；Unlock、ZipUp、PlugCharger、PlugInEthernet、DisconnectEthernet、SyringeWaterTransfer、PourOutMedicine、RemovePinnedNote 是最大漏点 [S18][S53]。
- 头部仍是单体 VLA / WAM，没有显式的语言程序层、常识可供性层、成功验证层；技术细节未公开，模型家族为推断 [S25–S30]。

### 1.2 语言管道的隐藏 bug：5 条释义被 `@` 拼成一条

- 每个任务的 `meta/tasks.parquet` 只有 **1 行**；`task` 字段把 **5 条释义用 `@` 拼接**。32 任务 × 5 = **160 条释义**；全部 32 个文件都是 5 条，无例外 [S66]。
- 数据 parquet **没有 language 列**；只有 `task_index`，而且每个数据集内都是 0；不能把 `task_index` 当全局任务 ID [S67]。
- 评测时 `observation.language` 是 **单条 str**，整集不变；不是 5 条拼接 [S21]。
- 如果直接拿 `task` 字段训练，训练分布是「5 条拼接的长句」，评测分布是「单条短句」——这是一个免费的 train/test mismatch；同时 5 倍 token 预算被浪费，模型也学不到释义不变性。
- 例（Unlock）[S66]：
  1. Unlock the lock using the key.
  2. Use the key to open the lock.
  3. Open the lock with a key.
  4. Unfasten the lock by means of the key.
  5. Release the lock using the matching key.
- **P0 修复**：按 `@` 拆分；每个 episode 采样 1 条；跨 epoch 轮换；离线 LLM + 规则做同义/语序/属性替换增强；保留 2 条作为 held-out 释义，专门测释义泛化。

### 1.3 只加语言还不够：小模型会把语言当 task ID

- MINERVA：0.54M 参数策略在 LIBERO 4 套件 95.1%（2000 rollouts），但 **task-ID permutation** 只改任务 ID 映射就把成功率打到接近随机——标准 LIBERO 的指令条件主要是在「选记忆中的任务」，不是真读语言 [S74]。
- LIBERO-Para：7 个 VLA 配置（0.6B–7.5B）在释义下一致下降 **22–52 pp**；主要驱动是对象词的同义替换；**80–96% 的失败是规划级轨迹分叉**，不是执行误差 [S75]。
- GSR：根因是「动态视觉 + 文本联合编码」的特征漂移，不是语义没保留；解耦语义重绑定 + 重初始化 action expert，LIBERO-Para 最高 +44.6%；ParaVLA 0.33B 接近完美释义鲁棒 [S76]。
- Rephrase Before You Act：一个词就能让 π0.5 在 LIBERO 炉灶上从 100% 掉到 2%；部署时按规则重写指令，冻结策略 +16–27% 相对提升 [S77]。
- Do VLAs Understand Instructions?：π0.5 / GR00T N1.7 对抽象改写、不存在物体相对不敏感，但对 **方向性语言** 和 **空字符串** 反应最强——方向/空间词是语言因果性的核心 [S78]。
- 结论：语言不是「多一个模态」，而是 **任务程序 + 方向/顺序/数量约束**；必须做释义不变性 + 反事实敏感性，否则小模型会背 task ID。

### 1.4 轻量化：6B 教师已开源，0.5–1B 学生可行

- Unitree 开源 **UnifoLM-WLA-1.0-Base 6B**：Apache 2.0，约 2,500 h 真机数据，64 任务，`action_horizon=30`，`num_inference_timesteps=4`，DiT-L action expert，QwenMMDiT；提供微调 / LoRA 代码；bf16 权重约 12 GB 量级 [S61][S62][S63][S64]。
- 学生侧证据：
  - SmolVLA（约 450M 级），单 GPU 可训练，消费级 GPU/CPU 可部署，异步推理 [S68]。
  - Shallow-π：VLM + flow head 18→6 层，>2× 加速，成功率绝对下降 <1% [S69]。
  - CoTinyVLA：0.9B（Qwen3.5-0.8B），35B 教师分层 CoT 蒸馏，40 条命令扩到 800 条释义；LIBERO-Plus Spatial 90.8 / Object 87.3 / Goal 86.6 / Long 80.7 [S70]。
  - VLA-AD：158M 学生，44× 更小，平均相对差距 0.27%，RTX 4090 12.5 Hz [S71]。
  - FastOPD：2 步推理保留 π0.5 84%，延迟降 78.1% [S72]。
  - 剪枝恢复：OpenVLA-OFT 剪 63% 后 93.2→0.8，离线隐状态蒸馏回到教师 3.5 pp 内，约 8 GPU-hours [S73]。
- 结论：**6B 教师离线标注/蒸馏，0.5–1B 学生在线执行**；不是「小模型单打」，而是「重推理放 episode 开始，轻执行放每步」。
- 观测预算：4 相机 640×480×3、30 fps，原始约 110.6 MB/s；声明最小 obs key、resize 到 240×320、必要时 3 相机，可把带宽/编码降到约 1/4–1/3 [S21]。

### 1.5 常识：错对象/错部件是主要失败，不是低层控制

- MolmoSpaces-CommonSense：clutter 增加时成功率下降 **>50%**；策略在 clutter 中 **30%** 的情况作用在错误对象上；即使语言提示很具体，正确部件选择也只有约 **50%**；VLM 的成功估计在这些场景也不可靠 [S79]。
- ADAPT/DynAfford：物体可供性会随时间变化且不写在指令里；需要感知状态、推断隐式前置条件；LoRA 微调的 VLM 作为可供性后端 **优于 GPT-4o** [S80]。
- CVPR 2026「Physically Ground Commonsense」：用 MLLM 常识 + 解析概念（analytic concepts）落地到物理结构；相对 A3VLM，训练类 +15.2%、测试类 +27.1% [S81]。
- RelAfford6D：关系型 6D 可供性图，主交互部件 + 物理锚点，零样本、跨类、训练-free，把执行写成运动学约束满足 [S82]。
- 验证/恢复：PROVE 从指令 + 初始场景 + 目标图细化成功条件，6,500 rollouts 与人类 **96.83%** 一致；PROVE-Lite 4B **91.2%**，快约 38× [S83]。RoboJev-27B 成功检测 **95.2%** balanced accuracy / 0.993 AUROC [S84]。I-FailSense 用 VLM + 轻量 FS heads 检测语义错配失败 [S85]。Goal2Skill 用高层规划器 + 低层 VLA + 验证/反思闭环 [S86]。VLA-Corrector 用 stage-aware verifier + prompt recovery，不改策略参数 [S87]。Robot Critics 用成功/失败 rollout 做 pairwise progress 监督，真实任务平均 +11% [S88]。
- 结论：**错对象/错部件（30% / 50%）+ 终态（步骤分 39 vs 成功率 29.7）** 是比「低层控制」更大的漏点；语言程序 + 常识本体 + 成功验证器正好打这两处。

## 2. 三个词把我推向哪里

### 2.1 轻量化设计：把重推理搬到 episode 开始

- 语言在整集不变 → **编译一次**，不是每步都跑 LLM/VLM 推理。episode 开始时把单条指令编译成程序；之后每步只做「程序条件的小策略」。
- 三层预算：
  1. **参数预算**：0.5–1B 学生；6B 教师只离线。
  2. **观测预算**：声明最小 obs key；3–4 相机、240×320、2 帧堆叠；只传模型真正用的 key。
  3. **计算预算**：2 步 flow / 短 chunk（T_a=8–12）、双速率（策略 10–15 Hz，执行 30 Hz）、共享后端。
- 蒸馏配方：动作监督 + 隐状态蒸馏（Shallow-π / 剪枝恢复）+ on-policy 蒸馏（FastOPD）+ 语言不变性 + 程序辅助头。
- 不做：14B WAM 实时、4 相机 640×480 每步、每步外部 LLM、任务级多模型。

### 2.2 语言指令：从「token」到「程序」

- 编译器：`ℓ → P = (objects, parts, action_seq, order, cardinality, constraints, success_predicate, failure_modes, recovery)`。
- 语法 + 本体 + 确定性解析；embedding 检索兜底；离线 LLM 只用于生成候选/扩充本体，推理时不调用。
- 释义不变性：拆分 5 条、每集采样、增强、对比一致性；反事实替换（颜色/顺序/目标/左右）做硬负例；方向词重点增强（Do VLAs Understand 的结论）。
- 解耦语义绑定：语言/程序编码与视觉特征分开融合，避免 GSR 指出的联合编码漂移。
- 防 task-ID 记忆：不输入 task ID；程序从语言派生；held-out 释义 + 反事实敏感性门控；MINERVA 式 permutation 自检。
- 为什么能赢：评测只给单条指令；程序显式给出目标/顺序/成功条件，模型不用从长拼接句里猜任务。

### 2.3 常识推理：本体 + 可供性 + 成功谓词

- 本体：对象/部件/可供性/前置条件/效果/成功谓词/失败模式/恢复。
- 可供性过滤：候选对象/部件按「部件兼容 + 空间关系 + 顺序 + 前置条件」打分；拒绝错对象/错部件；未见物体用部件级（handle-like、cap-like、tab-like）而不是类别记忆。
- 人为干扰：检测手/臂进入工作区 → 暂停/后退/等待；程序里有 `human_interference` 处理器。
- 验证器：程序谓词 + 学生辅助头（success/progress/failure_type）；进度停滞或谓词失败 → 恢复（重观察/重抓/重插/重规划），最多 2 次，避免破坏性重试。
- 为什么能赢：MolmoSpaces 的 30% 错对象、50% 错部件、终态漏点，正是本体/可供性/验证器能直接攻击的。

## 3. 收敛：I-13 LCP-VLA

一句话：**episode 开始时把单条语言编译成可执行任务程序 + 成功谓词；用常识本体/可供性过滤错对象与错部件；用 0.5–1B 蒸馏学生执行；用程序引导验证器触发恢复；保留 I-12 的 joint-drive 与 Δ 接触残差。**

四层：

1. **语言编译器 + 常识本体**（CPU，episode 开始一次）：单条指令 → 程序 + 成功谓词 + 失败模式 + 恢复策略。
2. **程序条件学生**（0.5–1B，10–15 Hz）：3–4 相机、240×320、2 帧堆叠、2 步 flow、T_a=8–12；输出 joint chunk + gripper + pivot + skill/phase + success/progress 辅助头。
3. **执行器**（30 Hz）：joint-drive、限位/速度/奇异点、Δ 接触代理、铰接轴原语、接触残差（继承 I-12）。
4. **验证器 + 恢复**（2–5 Hz）：程序谓词 + 学生头；失败/停滞 → 重观察/重抓/重插/重规划；最多 2 次。

继承 / 修剪：

- **保留**：I-12.1 Δ 接触代理 + joint-drive；I-12.3 铰接轴原语；I-12.4 接触残差；I-12.5 恢复思想；I-12.6 延迟工程。
- **修剪**：3–4B 基座 → 0.5–1B 学生；skill-MoE 多专家 → 程序条件单头 + skill embedding；EE → joint；每步重推理 → episode 开始编译一次；14B WAM → 只做离线教师/评估。
- **新增**：语言编译器、释义不变性/反事实训练、常识本体/可供性过滤、程序引导验证器、蒸馏配方、观测预算/双速率。

为什么能过 30%：

- 语言修复是免费分：训练/评测分布对齐；
- 错对象 30% / 错部件 50%：本体 + 可供性直接攻击；
- 终态 39 vs 29.7：验证器 + 恢复把部分进度转成成功；
- 0.5–1B + 2 步 + 3 相机 + 双速率：N 端口延迟可控；
- 单 checkpoint + 确定性编译器：合规风险可控。

## 4. 先否掉的方案

1. **纯小模型，不加程序/本体**：MINERVA 已示警，语言会退化成 task ID；小模型省了延迟但丢了泛化。
2. **继续用 `@` 拼接句训练**：训练/评测分布不一致，免费丢分。
3. **task ID → 程序查表**：评测换释义/换对象就失效，且像硬编码；必须从语言编译。
4. **每步调用外部 LLM / 云端**：延迟 + 合规风险；只允许离线生成、缓存、冻结。
5. **推理时挂 27B 验证器**：RoboJev 很强但太大；蒸馏成学生辅助头或确定性谓词。
6. **14B WAM / 4 相机 640×480 / 4 步去噪**：实时性风险；只做教师/离线评估。
7. **多任务 LoRA / 多专家当独立模型**：单模型合规风险；程序条件单头 + 条件计算。
8. **评测机器人上的在线 RL**：成本/规则/可复现性都不行；只做离线蒸馏/仿真。
9. **音频/力觉**：接口没有，继续删。

## 5. 第 6 轮执行计划（预注册）

- **Phase 0（第 1 周，纯离线）**：语言审计/拆分/增强；32 任务本体 + 编译器；Δ 接触检测；验证器标签。
  - 门 G0：160/160 条释义可解析；held-out 释义解析 ≥85%；同集释义动作一致性 ≥90%；反事实程序变化 ≥90%；Δ 接触 F1 ≥0.8（接触子集）。
  - 不达 → 编译器降级为 embedding 检索 + 端到端学生；Δ 只做辅助。
- **Phase 1（第 2 周，离线/回放）**：6B 教师在 UniBot-V1 上验证/微调；0.5–1B 学生蒸馏；释义/反事实消融。
  - 门 G1：≤1B；held-out episode 成功率在教师 2 pp 内；释义 gap <5 pp；p95 延迟 <0.5D（D=T_a/30 s）；无 NaN/离群。
  - 不达 → 学生放大到 1.5–3B 或保留 4 步；蒸馏配方降级。
- **Phase 2（第 3 周，仿真/回放）**：常识可供性过滤 + 验证器 + 恢复；错对象/遮挡/容器/人为干扰子集。
  - 门 G2：错对象率相对 ↓30%；终态子集 +3 pp；恢复 precision ≥80%、误触发 ≤5%；未见物体 +2 pp。
  - 不达 → 只保留确定性谓词 + 规则恢复；可供性过滤降级为训练先验。
- **Phase 3（第 4–5 周，真机）**：3 任务测试通道 → 32 任务；N 端口并发；合规观察。
  - 门 G3：官方分数 > I-12 基线（若无可比，则 >29.7%）；接触子集 ≥35%；无超时/异常动作；p95 稳定。
  - 不达 → 回退 I-12 + 语言修复（至少保住免费分）。

## 6. 本轮最大风险

**语言编译器/本体在未见释义与未见物体上的泛化**：如果编译器只认 160 条训练释义，评测换一种说法就失效；如果本体只覆盖 32 任务的对象，未见物品就退化为硬编码。缓解：语义框架 + 同义词/属性替换 + embedding 兜底 + 离线 LLM 候选缓存 + 部件级可供性；低置信时回退端到端学生；所有门控以 held-out 释义/任务为准。第二风险是蒸馏学生丢失接触精度；保留 Δ 残差并把它一起蒸馏。

## 7. 本轮最值得押注

**把单条语言在 episode 开始时编译成「任务程序 + 成功谓词」，用常识本体/可供性过滤错对象与错部件，再用 0.5–1B 蒸馏学生执行并由程序验证器触发恢复——语言修复是免费分，错对象（30%）与终态（39 vs 29.7）是最大漏点，轻量学生让 N 端口延迟可控；这是本轮最值得押注的组合。**

### 本轮新增来源（检索 2026-12-19）

- [S61] UnifoLM-WLA GitHub: https://github.com/unitreerobotics/unifolm-wla
- [S62] UnifoLM-WLA-1.0-Base: https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base
- [S63] config.yaml: https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base/raw/main/config.yaml
- [S64] fine-tuning docs: https://github.com/unitreerobotics/unifolm-wla/blob/main/docs/train_action_expert_en.md
- [S65] HF collection API: https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset
- [S66] tasks.parquet (Unlock): https://huggingface.co/datasets/unitreerobotics/G1_Dex1_Unlock/raw/main/meta/tasks.parquet
- [S67] data parquet (Unlock): https://huggingface.co/datasets/unitreerobotics/G1_Dex1_Unlock/raw/main/data/chunk-000/file-000.parquet
- [S68] SmolVLA: https://arxiv.org/abs/2506.01844
- [S69] Shallow-π: https://arxiv.org/abs/2601.20262
- [S70] CoTinyVLA: https://arxiv.org/abs/2607.25487
- [S71] VLA-AD: https://arxiv.org/abs/2605.16241
- [S72] FastOPD: https://arxiv.org/abs/2610.02832
- [S73] Pruned VLA recovery: https://arxiv.org/abs/2609.19579
- [S74] MINERVA: https://arxiv.org/abs/2609.03715
- [S75] LIBERO-Para: https://arxiv.org/abs/2603.28301
- [S76] GSR / ParaVLA: https://arxiv.org/abs/2608.02497
- [S77] Rephrase Before You Act: https://arxiv.org/abs/2610.10526
- [S78] Do VLAs Understand Instructions?: https://arxiv.org/abs/2610.10178
- [S79] MolmoSpaces-CommonSense: https://arxiv.org/abs/2610.41377
- [S80] ADAPT / DynAfford: https://arxiv.org/abs/2604.14902
- [S81] Physically Ground Commonsense (CVPR 2026): https://arxiv.org/abs/2503.23348
- [S82] RelAfford6D: https://arxiv.org/abs/2606.27036
- [S83] PROVE: https://arxiv.org/abs/2611.33733
- [S84] RoboJev: https://arxiv.org/abs/2610.33718
- [S85] I-FailSense: https://arxiv.org/abs/2509.16072
- [S86] Goal2Skill: https://arxiv.org/abs/2604.13942
- [S87] VLA-Corrector: https://arxiv.org/abs/2609.06508
- [S88] Robot Critics: https://arxiv.org/abs/2606.21572
- [S89] GTA-2: https://arxiv.org/abs/2609.09808

> 榜单/任务/API/头部方案事实沿用第 5 轮 [S18]–[S60]；本轮复核榜单与 HF 集合（2026-12-19）未变。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · UniBot 世界挑战赛 · I-13 LCP-VLA 完整设计 · 第 6 轮（2026-12-19）

> 目标赛事：Unitree UniBot World Challenge（G1 人形，32 项桌面操作，五类泛化，单模型通才，远程 API）· 本轮灵感词：**轻量化设计 / 语言指令 / 常识推理** · 检索日期：**2026-12-19**
> 继承关系：I-13 建立在 I-12（JD-SC-VLA）之上；保留 joint-drive、Δ 接触代理、铰接原语、接触残差、恢复与端口工程；**删除** 3–4B 基座 + 技能 MoE 多专家 + 每步重推理；**新增** 语言编译器、释义不变性/反事实训练、常识本体/可供性过滤、程序引导验证器、0.5–1B 蒸馏学生、观测预算/双速率。

## 0. 结论先行

1. **本轮主张**：把语言从「附属 token」升级为「episode 开始时编译一次的任务程序 + 成功谓词」；把常识从「隐式先验」升级为「对象/部件/可供性/前置条件本体 + 错对象过滤」；把轻量化从「换小模型」升级为「6B 教师离线 + 0.5–1B 学生在线 + 观测/计算/参数三层预算」。统一命名 **I-13 LCP-VLA（Language-Compiled Policy VLA）**。
2. **为什么现在**：榜单 29.7% / 39.0 未变，终态接触相仍是最大漏点；HF 数据里 5 条释义被 `@` 拼成 1 条、数据 parquet 无 language 列，训练/评测语言分布天然错位；MolmoSpaces 显示错对象 30%、错部件约 50%；UnifoLM-WLA 6B 教师 + SmolVLA / Shallow-π / CoTinyVLA / VLA-AD / FastOPD 已把 0.5–1B 学生路线铺平。
3. **本轮 P0**：I-13.1（语言管道修复 + 释义不变性）、I-13.2（语言编译器 + 任务程序）、I-13.5（0.5–1B 蒸馏学生）。I-13.3（常识可供性）、I-13.4（验证器 + 恢复）紧随；I-13.6（观测预算/双速率/共享后端）贯穿。
4. **最大风险**：编译器/本体在未见释义与未见物体上的泛化；其次是蒸馏学生丢失接触精度。缓解：语义框架 + 同义词/属性替换 + embedding 兜底 + 部件级可供性 + 低置信回退端到端；保留 Δ 残差并蒸馏。
5. **一句话押注**：把单条语言在 episode 开始时编译成「任务程序 + 成功谓词」，用常识本体/可供性过滤错对象与错部件，再用 0.5–1B 蒸馏学生执行并由程序验证器触发恢复——语言修复是免费分，错对象与终态是最大漏点，轻量学生让 N 端口延迟可控。

## 1. 本轮核实：事实底座

| 事实 | 数值 / 结论 | 来源 | 检索日期 | 置信度 / 备注 |
|---|---|---|---|---|
| 排行榜 Top 8 | MolmoAct 29.7/39.0；WALLOSS 28.5/38.9；DreamZero 27.9/37.9；Spirit 25.9/34.4；DM 23.5/31.7；PI 22.8/30.6；GigaBrain 22.6/29.5；GR00T 20.5/28.1 | [S18] | 2026-12-19 | 高；榜单页快照。直连 `leaderboard_data.json` 仍被 EdgeOne 拦截（HTTP 567），数值以页面快照为准 |
| 官方任务规模 | 32 tasks；32,000 episodes；169 h；五类泛化：位置 / 干扰物 / 背景 / 未见物品 / 人为干扰 | [S19][S54] | 2026-12-19 | 高 |
| HF 实际规模 | 32 datasets；33,276 episodes；18,282,246 frames；169.28 h @30 fps | [S65] | 2026-12-19 | 高；集合 API 逐数据集求和；比官方口径略多 |
| 逐任务长度 | ToolboxStorage 37.6 s；StorePaddle 34.1 s；SpellRobot 31.2 s；PackPhone 29.2 s；FoldTowel 25.8 s；OrganizeTools 25.0 s；…；HangCup 6.2 s；StackBowls 10.1 s；OrganizeBookshelf 10.3 s | [S65] | 2026-12-19 | 高；rows / episodes / 30 |
| 数据集结构 | 30 fps；4 相机（head_stereo_left/right、wrist_left/right）；640×480；AV1；`has_audio: false`；双臂各 7 关节；夹爪 0–4.5；lower_body 15；EE pose 6 | [S22] | 2026-12-19 | 高；`G1_Dex1_HangCup/meta/info.json` |
| 语言格式 | 每任务 1 行；5 条释义用 `@` 拼接；32×5=160 条；全部 32 个 tasks.parquet 均 5 条 | [S66] | 2026-12-19 | 高；逐文件解析；例：Unlock 5 条释义 |
| 数据语言列 | 数据 parquet 无 language 列；37 列状态/动作/索引；只有 `task_index`（每数据集为 0） | [S67] | 2026-12-19 | 高；Unlock file-000：138,840 行、219 row groups |
| 评测语言 | `observation.language` 单条 str，整集不变；无时间轴；offset 必须 `[0]` | [S21] | 2026-12-19 | 高；README §2 |
| 评测 API | metadata：control_space（joint/ee 互斥）、obs_delta_indices（声明哪些 key 发送 + 时间堆叠）、image_resize、action_chunk_size、token；obs：4 RGB + 7+7 关节 + 夹爪 + lower_body + EE pose + language；action 需 `action.pivot` + 双臂 + 夹爪 | [S21] | 2026-12-19 | 高；README §1–§3 |
| 端口 / 延迟 | N 台测试机器人；必须暴露 N 个连续端口 8765..8765+N−1；可共享后端；每端口 reset/历史必须隔离；每步延迟与动作统计会被记录 | [S21] | 2026-12-19 | 高；N 由官方另行公布；示例 N=3 |
| 6B 教师 | UnifoLM-WLA-1.0-Base 6B；Apache 2.0；约 2,500 h 真机；64 任务；支持 UniBot-V1 数据集；微调 / LoRA | [S61][S62][S64] | 2026-12-19 | 高 |
| 教师配置 | `action_horizon=30`；`num_inference_timesteps=4`；DiT-L；QwenMMDiT；`action_dim=54`；`state_dim=0`（projector 120） | [S63] | 2026-12-19 | 高；config.yaml |
| 参赛手册 | Feishu 客户端渲染，正文不可读；单模型 / 评分口径未核验 | [S2] | 2026-12-19 | 低；需官方公告 / 评测反馈 |
| 评测时序 | README 未明确控制频率与 chunk 执行时序；按数据集 30 fps 设计，T_a=8–12 | [S21][S22] | 2026-12-19 | 中；需 evaluator / 反馈校准 |

**结论**：硬约束是「4 RGB + 本体 + language + joint」；语言是单条、静态；数据语言是 5 条拼接、无语言列；单模型 + N 端口 + 延迟记录。I-13 的所有模块必须在这个约束内。

## 2. 榜单头部方案与瓶颈拆解

### 2.1 头部方案画像

| 排名 | 模型 / 用户 | 成功率 | 步骤分 | 可能家族 | 优势 | 可能瓶颈 |
|---|---|---|---|---|---|---|
| 1 | MolmoAct / DexHacker | 29.7% | 39.0 | MolmoAct2（action reasoning） | 空间 action reasoning、OOD 强、DROID 87.1% | 终态接触精度、推理延迟 |
| 2 | WALLOSS / Generalist Robotics | 28.5% | 38.9 | WALL-OSS 0.5（Qwen2.5-VL 3B + MoE action expert） | Uni-CoT + flow；Plug Charger 38.2% | 长程恢复、关节接触 |
| 3 | DreamZero / World Model Lab | 27.9% | 37.9 | DreamZero WAM（14B 视频扩散） | 视频-动作联合、OOD | 约 7 Hz 闭环；视频误差直接变动作误差 |
| 4 | spirit / VLAGO | 25.9% | 34.4 | Spirit-v1.5 | 开放多样数据；Hang Cup 52.0% | 接触相 / 精度 |
| 5 | DM / Embodied AI Institute | 23.5% | 31.7 | DM0（2B，空间 CoT） | 轻量、embodied-native；RoboChallenge Table30 37.3% | 精度段、长程 |
| 6 | PI / RoboReasoner | 22.8% | 30.6 | π0.5 系 | 通用 VLA、数据规模 | 接触 / 恢复 |
| 7 | GigaBrain / xembody | 22.6% | 29.5 | GigaBrain-0.5M*（world-model RL） | RAMP 长程提升约 30% | 实时性、接触相 |
| 8 | gr00t / Humanoid Dynamics | 20.5% | 28.1 | GR00T N1.5/1.7 | 通用人形、生态 | 精度 / 长程 |

> 注：模型家族是根据公开论文与命名推断，非官方技术报告；榜单上的用户 / 模型别名不保证与论文一一对应。

### 2.2 五个共同瓶颈

1. **终态接触相（最大）**：步骤分 39.0 > 成功率 29.7，且 Plug / Test Tube / Syringe / Stationery 等任务显著低于均值。接触密集任务的最后 1–3 cm、最后 1–2 个自由度是主要失败点。
2. **错对象 / 错部件 / 常识**：MolmoSpaces-CommonSense 显示 clutter 增加时成功率下降 >50%，策略 30% 作用在错误对象上，正确部件选择仅约 50% [S79]。这不是低层控制问题，而是「选什么、抓哪里、先做什么」的常识问题。
3. **释义脆弱 / 语言当 task ID**：LIBERO-Para 22–52 pp 下降，80–96% 是规划级分叉 [S75]；MINERVA 的 task-ID permutation 直接把小策略打到随机 [S74]。语言管道不修，模型学到的只是任务 ID。
4. **长程复合与恢复**：32 个任务多为多阶段；一旦中途失败（掉落、夹偏、对象移位、人为干扰），单体 VLA 倾向继续执行错误计划，缺少「检测 → 回退 → 重新组合」。
5. **延迟 / 多任务 / 单模型**：14B WAM 约 7 Hz；N 端口并发；32 任务共享一个 checkpoint，任务间梯度冲突 / 技能干扰。需要条件计算而不是任务级切换。

### 2.3 瓶颈 → I-13 模块

| 瓶颈 | I-13 模块 | 机制 |
|---|---|---|
| 终态接触相 | I-13.4 + I-12.1 | 程序成功谓词 + 验证器 + Δ 接触残差 |
| 错对象 / 错部件 | I-13.3 | 常识本体 + 可供性过滤 + 部件级选择 |
| 释义脆弱 / task-ID | I-13.1 + I-13.2 | 拆分/增强/对比 + 语义框架 + 程序条件 |
| 长程恢复 | I-13.4 | 失败分类 + 恢复技能 + 最多 2 次重试 |
| 延迟 / N 端口 | I-13.5 + I-13.6 | 0.5–1B + 2 步 + 观测预算 + 共享后端 |
| 多任务干扰 | I-13.2 | 程序条件单头 + skill embedding；不做多专家 |

## 3. 创新点清单（持续迭代）

### 3.1 继承 / 修剪表（第 5 轮 → 第 6 轮）

| 第 5 轮要素 | 本轮状态 | 原因 / 处理 |
|---|---|---|
| I-12.1 Δ 接触代理 + joint-drive | **保留** | 终态接触相；API 唯一免费力代理 |
| I-12.2 技能语法 + skill-MoE | **升级 / 降级** | 升级为「程序条件 skill embedding + 单头」；不做多专家，降低合规风险 |
| I-12.3 铰接轴原语 | **保留** | 作为程序原语（螺旋 / 棱柱 / 拉链 / 卡扣） |
| I-12.4 接触残差 | **保留并蒸馏** | 学生执行；教师 / 仿真离线训练 |
| I-12.5 技能级 RL + 恢复 | **合并** | 改为验证器触发恢复；不做评测机在线 RL |
| I-12.6 延迟 / 端口工程 | **升级** | 观测预算 + 双速率 + 共享后端 + 端口隔离 |
| 3–4B 基座 | **降为 0.5–1B 学生** | 6B 教师离线；学生在线 |
| 14B 视频 WAM | **只做教师 / 离线** | 实时性风险；不进主路径 |
| 音频 / 力觉 | **删除** | API 不可用；数据集 `has_audio: false` |
| 任务级多模型 | **禁止** | 单模型合规；程序条件单 checkpoint |

### 3.2 I-13 子创新点清单

| ID | 创新点 | 动机（瓶颈） | 与现有方案的差异 | 技术可行性 | 所需资源 | 落地步骤 | 风险 |
|---|---|---|---|---|---|---|---|
| **I-13.1** | 语言管道修复 + 释义不变性/反事实训练 | `@` 拼接、无 language 列、评测单条；释义脆弱；task-ID 记忆 | 头部把语言当 token；我们拆分 5 条、每集采样、增强、对比 + 反事实 | 高：160 条释义 + 离线 LLM；LIBERO-Para / GSR / MINERVA 已证 | CPU + 1 GPU；1–2 天 | 审计 → 拆分 → 增强 → 对比/反事实训练 → held-out 评估 | 增强漂移；held-out 泄漏；过度增强 |
| **I-13.2** | Episode-start 语言编译器 + 任务程序 + 成功谓词 | 语言静态；需要显式目标/顺序/成功条件 | 头部端到端；我们 grammar + ontology + deterministic parser，程序条件单策略 | 高：32 任务、160 释义；JSON 本体；embedding 兜底 | CPU；1–2 天本体 + 2 天工程；离线 LLM 可选 | 语法 → 本体 → 32 模板 → 解析 → 校验 → held-out | 未见释义/物体；歧义；被误判硬编码 |
| **I-13.3** | 常识本体 + 可供性过滤（错对象/错部件/遮挡/容器/人为干扰） | 错对象 30%、错部件 50%、clutter >50% 下降 | 头部隐式常识；我们显式对象/部件/可供性/前置条件；未见物体部件级 | 中高：ADAPT / RelAfford6D / CVPR 2026 已证 | 1–2 GPU；本体 + 标签；3–5 天 | 本体 → 标签 → 学生辅助头 → 过滤 → 消融 | 检测误差；本体覆盖；辅助模型合规 |
| **I-13.4** | 程序引导验证器 + 恢复 | 终态 39 vs 29.7；长程失败无恢复 | 头部无显式成功验证；我们用程序谓词 + 学生头 + 阶段恢复 | 高：PROVE 96.83%、RoboJev 95.2%、VLA-Corrector | 1–2 GPU；标签；2–3 天 | 标签 → 头 → 校准 → 恢复策略 → 门控 | 假阳性；破坏性重试；隐藏状态 |
| **I-13.5** | 0.5–1B 学生蒸馏（动作 + 隐状态 + on-policy + 语言不变性 + 2 步） | 6B 教师延迟；N 端口 | 头部重模型；我们教师离线、学生在线、2 步、3 相机 | 高：SmolVLA / Shallow-π / CoTinyVLA / VLA-AD / FastOPD / 剪枝恢复 | 8×A100/H100；3–5 天；教师离线 | 教师验证/微调 → 缓存 → 蒸馏 → 剪枝/2 步 → 延迟 | 蒸馏 gap；动作空间映射；接触精度 |
| **I-13.6** | 观测预算 + 双速率 + 共享后端/端口隔离 | 4 相机 640×480；N 端口；延迟记录 | 头部重推理；我们最小 obs key、240×320、策略 10–15 Hz/执行 30 Hz | 高：README 支持 obs 选择 / resize / 共享后端 | 推理 GPU；工程；1–2 周 | profile → 选 key → resize → 双速率 → 并发 → p95 | 丢相机伤精度；并发抖动；评测时序未知 |

### 3.3 优先级与依赖

```
P0（先做，独立保值）
  I-13.1 语言管道修复 + 释义不变性
  I-13.2 语言编译器 + 任务程序
  I-13.5 0.5–1B 学生蒸馏
P1（P0 有信号后）
  I-13.3 常识本体 + 可供性过滤
  I-13.4 验证器 + 恢复
P2（放大器）
  I-13.6 观测预算 + 双速率 + 共享后端
```

**依赖**：I-13.2 依赖本体；I-13.3 依赖程序对象/部件；I-13.4 依赖程序成功谓词 + 验证器标签；I-13.5 依赖教师；I-13.1 独立保值。若 I-13.2 失败，I-13.3/4 退化为通用谓词 + 规则恢复；I-13.1 / I-13.5 仍成立。

## 4. I-13 系统设计

### 4.1 总体架构

```
observation.language (single str)
        │
        ▼
[Language Compiler + Ontology]  (once per episode, CPU)
        │ Program P: objects/parts/actions/order/constraints/
        │            success/failures/recovery
        ▼
[Program-conditioned Student 0.5–1B]  (10–15 Hz)
   inputs: 3–4 RGB (240×320), proprio, Δ history, program embedding, phase
   outputs: joint chunk (T_a=8–12), gripper, pivot, skill/phase,
            success/progress/failure heads
        │
        ▼
[Joint-Drive Executor + Δ Contact Residual]  (30 Hz)
   damped IK, limits, compliance, articulated primitives, residual
        │
        ▼
[Verifier + Recovery]  (2–5 Hz)
   program predicates + student heads; retry/regrasp/replan; max 2
        │
        └──► back to student / executor
```

### 4.2 语言编译器与任务程序

#### 4.2.1 语法

```
Program := {
  task: str,                    # internal template name; not fed to policy
  objects: [ObjectRef],
  target: TargetRef,
  actions: [Action],
  constraints: Constraints,
  success: Predicate,
  failures: [FailureMode],
  recovery: [Recovery]
}

Action := MOVE(pose) | GRASP(part) | LIFT(h) | INSERT(part, target, axis)
        | ROTATE(axis, angle) | PULL(part, axis, dist) | PUSH(part, axis, dist)
        | PLACE(obj, target) | POUR(src, dst, amount) | RELEASE | RETREAT | WAIT

Predicate := ON(obj, target) | IN(obj, target) | INSERTED(a, b) | LATCHED(a)
           | ZIPPED(a, θ) | UNLOCKED(a) | POURED(src, dst, v)
           | SORTED(obj, bin, cat) | STACKED(a, b) | HANGING(obj, hook)
           | COUNT(obj, target, n) | ORDER(objs, seq) | SPELL(objs, word)
           | AND / OR / NOT

ObjectRef := {category, color?, count?, instance?, part?}
TargetRef := {category, relation?, index?}
```

#### 4.2.2 本体 schema（示例）

```json
{
  "objects": {
    "plate":      {"parts": ["rim", "base"], "affordances": ["graspable", "stackable"], "grasp": "rim"},
    "test_tube":  {"parts": ["body", "cap"], "affordances": ["graspable", "insertable"], "grasp": "body"},
    "plug":       {"parts": ["body", "prong"], "affordances": ["graspable", "insertable"], "grasp": "body"},
    "ethernet":   {"parts": ["body", "clip", "contact"], "affordances": ["graspable", "insertable", "pullable"], "grasp": "body"},
    "syringe":    {"parts": ["barrel", "plunger", "needle"], "affordances": ["graspable", "pushable", "pourable"], "grasp": "barrel"},
    "lock":       {"parts": ["body", "keyhole", "shackle"], "affordances": ["rotatable", "pullable"], "grasp": "body"},
    "key":        {"parts": ["handle", "blade"], "affordances": ["graspable", "insertable", "rotatable"], "grasp": "handle"},
    "zipper":     {"parts": ["pull_tab", "teeth"], "affordances": ["pullable"], "grasp": "pull_tab"},
    "pin":        {"parts": ["head", "shaft"], "affordances": ["graspable", "pullable"], "grasp": "head"},
    "cup":        {"parts": ["rim", "body", "handle"], "affordances": ["graspable", "stackable", "hangable"], "grasp": "body"},
    "bowl":       {"parts": ["rim", "base"], "affordances": ["graspable", "stackable"], "grasp": "rim"},
    "book":       {"parts": ["spine", "cover"], "affordances": ["graspable", "placeable"], "grasp": "spine"},
    "battery":    {"parts": ["terminal", "body"], "affordances": ["graspable", "insertable"], "grasp": "body"}
  },
  "tasks": {
    "Unlock": {
      "actions": ["GRASP(key.handle)", "INSERT(key.blade, lock.keyhole, +z)",
                  "ROTATE(lock, z, +90)", "PULL(lock.shackle, +z)"],
      "success": "UNLOCKED(lock) AND KEY_USED(key)",
      "failures": ["wrong_key_orientation", "key_not_inserted", "lock_jammed"],
      "recovery": ["reobserve", "regrasp_key", "reinsert", "rotate_other_way"]
    },
    "PlugCharger": {
      "actions": ["ALIGN(strip)", "GRASP(plug.body)", "INSERT(plug.prong, socket_1, +x)"],
      "success": "INSERTED(plug, socket_1) AND STRAIGHT(strip)",
      "failures": ["wrong_socket", "prong_misaligned", "strip_moved"],
      "recovery": ["reobserve", "regrasp_plug", "realign", "retry"]
    }
  }
}
```

#### 4.2.3 编译流程

1. **规范化**：小写、去标点、词形还原、分句；保留颜色 / 序数 / 左右 / 数量 / 目标容器。
2. **语义框架**：抽取 `action`（place/insert/plug/unlock/zip/pour/pick/sort/fold/hang/stack/store/pack/remove/disconnect/spell）、`objects`、`attributes`（color/count/order）、`target`、`relations`（left/right, first/second, top/bottom）。
3. **模板匹配**：在 32 个本体模板上打分：`s = w1·action_match + w2·object_jaccard + w3·target_match + w4·constraint_match + w5·prior`。
4. **实例化**：填 `actions`、`success`、`failures`、`recovery`；默认抓取部件从本体取（plate→rim、key→handle、zipper→pull_tab）。
5. **校验**：类型、前置条件、可达性、顺序一致性；失败则试下一个模板。
6. **置信度**：`c = softmax(s)`；`c < τ1` → embedding 检索 160 条释义的模板；`c < τ2` → 通用程序 `{action: DO_TASK, success: TASK_SUCCESS}`，交端到端学生。
7. **缓存**：`hash(instruction) → P`；编译器每 episode 只跑一次；`reset()` 清 episode 状态，不清只读缓存。
8. **离线 LLM**：只用于本体/模板/释义增强的离线生成与校验；推理时不调用任何外部模型。

#### 4.2.4 32 任务模板覆盖

| # | 任务 | 程序动作（canonical） | 成功谓词（可观测） |
|---|---|---|---|
| 1 | ArrangePlates | PLACE ×3 + ORDER | `on(plate,rack) ∧ order(red,green,blue,R→L)` |
| 2 | ArrangeTestTubes | PLACE ×n | `in(tube,rack) ∧ upright(tube) ∀` |
| 3 | ColorArrangement | PLACE ×3 + ORDER | `on(block,slot) ∧ order(red,green,yellow,R→L)` |
| 4 | ConveyorSorting | PICK + SORT | `sorted(food,rack_right,category) ∀` |
| 5 | DisconnectEthernet | GRASP + PULL | `unplugged(cable,port)` |
| 6 | FoldTowel | FOLD + PLACE | `folded(towel,≥2) ∧ placed_aside` |
| 7 | FruitCollection | PICK + PLACE | `in(fruit,basket) ∀` |
| 8 | FruitSorting | PLACE | `on(fruit,plate_color_match) ∀` |
| 9 | HangCup | HANG | `hanging(cup,marked_spot)` |
| 10 | OrganizeBookshelf | PICK + PLACE | `on(top_book,shelf)` |
| 11 | OrganizePencilCase | OPEN + PLACE + CLOSE | `in(stationery,case) ∧ zipped(case)` |
| 12 | OrganizeStationery | PLACE | `in(stationery,case)` |
| 13 | OrganizeTools | PLACE + ORDER | `on(tool,rack) ∧ order(R→L)` |
| 14 | PackBag | PLACE + ZIP | `in(pencil_case,backpack) ∧ zipped(backpack)` |
| 15 | PackDoll | PLACE | `in(doll,bag) ∧ upright(bag)` |
| 16 | PackPhone | PLACE | `in(phone,box)` |
| 17 | PaperCupStacking | STACK | `stacked(2 bottom,1 top)` |
| 18 | PickOutBatteries | PICK + PLACE | `removed(battery,blocks) ∧ in(battery,green_box)` |
| 19 | PlacePhotoFrame | OPEN + PLACE | `open(frame) ∧ on(frame,table)` |
| 20 | PlugCharger | ALIGN + INSERT | `inserted(plug,socket_1) ∧ straight(strip)` |
| 21 | PlugInEthernet | INSERT | `inserted(cable,port) ∧ latched` |
| 22 | PourOutMedicine | UNSCREW + POUR | `cap_off ∧ poured(medicine,container)` |
| 23 | RemovePinnedNote | REMOVE | `removed(note,pins) ∧ intact(note)` |
| 24 | SpellRobot | PLACE + ORDER | `spell(letters,"robot")` |
| 25 | StackBowls | STACK + ORDER | `stacked(bowls) ∧ order(red,green,blue)` |
| 26 | StoreCups | PLACE | `on(cup,rack) ∀` |
| 27 | StoreEarphones | PLACE | `in(earphones,case) ∧ in(case,box)` |
| 28 | StorePaddle | PLACE + ZIP | `in(paddle,case) ∧ zipped(case)` |
| 29 | SyringeWaterTransfer | INSERT + PULL + PUSH | `transferred(water,large→small) ∧ volume≥v` |
| 30 | ToolboxStorage | PLACE + LOCK | `in(tools,toolbox) ∧ locked(toolbox)` |
| 31 | Unlock | INSERT + ROTATE + PULL | `unlocked(lock) ∧ key_used` |
| 32 | ZipUp | STRAIGHTEN + ZIP | `straight(pouch) ∧ zipped(pouch)` |

> 表中谓词是「可观测代理」：颜色/数量/位置用检测头或确定性 CV；inserted/latched/zipped/locked 用学生辅助头或视觉状态分类器。谓词不要求仿真特权状态。

#### 4.2.5 歧义与回退

- **多模板同分**：用当前场景检测到的对象集合消歧；仍同分则选先验高者，验证器负责纠错。
- **未见释义**：语义框架 + 同义词词典 + embedding 检索；低置信回退通用程序。
- **未见物体**：不匹配具体类别时，用部件级模板（handle-like / cap-like / tab-like / prong-like）和可供性，而不是任务 ID。
- **禁止**：不把 `task_index` 或数据集 slug 作为策略输入；程序必须从语言 + 本体派生。

### 4.3 释义不变性与反事实训练

#### 4.3.1 数据管线

1. 解析 32 个 `tasks.parquet`，按 `@` 拆成 160 条；建立 `dataset_slug → [5 paraphrases]` 映射（不能依赖 `task_index`）。
2. 每个 episode 采样 1 条；跨 epoch 轮换，保证同一视觉轨迹见过多条释义。
3. 规则增强：同义词（unlock/open/unfasten/release；plug/insert/put in；rack/holder/stand）、语序变换、颜色/顺序/左右/数量替换。
4. 离线 LLM 增强：把 40 条基础命令扩到 800 条（CoTinyVLA 风格）[S70]；人工抽检 + 规则过滤。
5. 反事实硬负例：交换颜色/顺序/目标/左右/数量，生成 `ℓ'`；动作应改变，程序字段应改变。
6. 语言 dropout：5–10% 用 learned `<null>` token 替换，仅作正则；评测始终有语言。
7. Held-out：每任务留 2 条释义不训练；另留任务/对象/背景做泛化测试。

#### 4.3.2 损失

- **释义一致性**：同一 episode、同一视觉，不同释义的 action/program embedding 应一致。
- **反事实敏感性**：改变颜色/顺序/目标时，程序字段（object/order/target）必须改变；动作距离应超过 margin。
- **程序辅助**：从语言预测 action verb / object / target / order / success predicate。
- **方向词重点**：Do VLAs Understand 显示方向性语言因果性最强 [S78]；对 left/right、first/second、R→L、top/bottom 做额外增强与字段监督。

#### 4.3.3 MINERVA 式自检

- 训练后做 task-ID permutation：把「指令 → 任务」映射打乱，若成功率仍高，说明模型在背 task ID 而不是读语言；目标是 permutation 后显著下降、正常指令保持。
- 做「空字符串 / 不存在物体 / 方向翻转」压力测试：正常应下降，但不能崩到随机；方向翻转应产生可测的动作变化。

### 4.4 常识本体与可供性过滤

#### 4.4.1 本体字段

| 字段 | 内容 | 用途 |
|---|---|---|
| `objects` | 类别、颜色、数量、实例 | 目标解析 |
| `parts` | handle / cap / lid / tab / prong / plunger / zipper_pull / slot / port / hook | 抓取/插入点 |
| `affordances` | graspable / insertable / rotatable / pullable / pushable / pourable / stackable / hangable / foldable / sortable | 候选打分 |
| `preconditions` | gripper_open / object_visible / support_stable / cap_aligned / plug_oriented / container_open / no_human_hand | 动作前检查 |
| `effects` | placed_on / inserted_into / removed_from / stacked / zipped / unlocked / poured / sorted | 进度/验证 |
| `success` | 程序谓词 | 终止/恢复 |
| `failures` | wrong_object / wrong_part / wrong_order / occlusion / containment / slip / jam / human_interference / timeout | 恢复分类 |
| `recovery` | reobserve / regrasp / reorient / retry / replan / wait / safe_pose | 恢复策略 |

#### 4.4.2 可供性打分

```
a(o_i | P) = σ( w_a·φ_aff(o_i, part) + w_s·φ_spatial(o_i, target)
             + w_p·φ_pre(o_i, P) + w_c·φ_ctx(o_i) )
```

- `φ_aff`：部件形状/类别与程序 `part` 的兼容性（plate→rim、key→handle、zipper→pull_tab）。
- `φ_spatial`：与目标的空间关系（left/right、first socket、rack slot、on/inside）。
- `φ_pre`：前置条件（cap 可见、plug 朝向、container 打开、无人手）。
- `φ_ctx`：上下文（颜色、数量、顺序、遮挡）。
- 选 `argmax a` 且 `a > τ_a`；低于阈值 → 主动观察（转头/换视角）或回退端到端。

#### 4.4.3 失败模式 → 过滤/恢复

| 失败模式 | 证据 | 过滤 / 恢复 |
|---|---|---|
| wrong_object | MolmoSpaces 30% [S79] | 可供性 + 空间 + 顺序过滤；重观察后重选 |
| wrong_part | 正确部件仅 ~50% [S79] | 部件级抓取点；part affordance 头 |
| occlusion / containment | clutter >50% 下降 [S79] | 主动观察；先移开遮挡物；容器打开 |
| slip / jam | 终态接触相 | Δ 接触代理 + 残差 + 重抓/重插 |
| human_interference | 五类泛化轴 | 检测人手/手臂 → 暂停/后退/等待 |
| timeout | 长程 | 程序进度检查 → 重规划/安全姿态 |

#### 4.4.4 集成方式（合规）

- 可供性头是**学生 checkpoint 的辅助头**，不是第二个策略；输入是学生视觉特征 + 程序 embedding。
- 确定性 CV（颜色/数量/位置）可作为代码回退；不引入外部大模型。
- 本体是 JSON 代码资产，不是模型；编译器是确定性代码。

### 4.5 轻量学生与蒸馏

#### 4.5.1 学生架构

| 组件 | 选择 | 说明 |
|---|---|---|
| Backbone | 0.5–1B VLM（SmolVLA 级 / Qwen3.5-0.8B 级 / Shallow-π 6 层） | 单卡可跑；支持 3–4 图 + 语言 + proprio |
| Action head | DiT-S / flow matching，2 步 | 继承教师 flow；FastOPD 2 步 |
| Action horizon | T_a = 8–12 | 30 Hz 下 0.27–0.4 s |
| Inputs | 3–4 RGB @240×320；proprio；Δ 历史；程序 embedding；phase | `obs_delta_indices` 最小声明 |
| Outputs | joint chunk 7+7、gripper 1+1、pivot 7、skill/phase、success/progress/failure 头 | 评测 action 格式 |
| History | 图像 2 帧（`[-2,0]`）、proprio 3 帧（`[-4,-2,0]`） | 控制显存/延迟 |

#### 4.5.2 教师

- **UnifoLM-WLA-1.0-Base 6B**：Apache 2.0；约 2,500 h；64 任务；`action_horizon=30`；4 步；DiT-L；QwenMMDiT [S61][S62][S63][S64]。
- 先在 UniBot-V1 上验证/微调教师（LoRA 或 action expert），确认动作空间映射与任务覆盖；教师只离线。
- 教师输出 54 维 action；学生/评测只需 23 维（7+7+1+1+7）。映射按 UnifoLM 的 robot action/state processing 文档；不确定时用教师隐状态 + ground-truth action 蒸馏，避免硬映射错误。

#### 4.5.3 蒸馏阶段

| 阶段 | 目标 | 损失 | 数据 |
|---|---|---|---|
| A. 离线动作 | 学生动作接近 GT / 教师 | `L_act`（MSE / flow matching） | 33k episodes（先 8–12 任务） |
| B. 隐状态 | 学生中间特征接近教师 | `L_hid`（投影后 MSE） | 教师单次前向缓存 |
| C. On-policy | 学生 roll-out 状态上教师纠偏 | `L_opd`（flow map / KL） | 仿真 / 回放 |
| D. 语言不变性 | 同集不同释义一致 | `L_inv` + `L_cf` + `L_prog` | 160 + 增强释义 |
| E. 接触残差 | 学生学 Δ 残差 | `L_res`（监督 / RL 蒸馏） | 演示 + MuJoCo |

#### 4.5.4 剪枝 / 2 步 / 观测预算

- **深度剪枝**：18→6 层，>2× 加速，<1% 绝对下降 [S69]；用隐状态蒸馏恢复。
- **宽度剪枝**：63% 剪枝 + 离线隐状态蒸馏，回到教师 3.5 pp 内，约 8 GPU-hours [S73]。
- **2 步 flow**：FastOPD 保留 π0.5 84%，延迟降 78.1% [S72]；若不达标，回退 4 步。
- **观测预算**：

| 配置 | 相机 | 分辨率 | 原始带宽（4 路基准） | 预期 |
|---|---|---|---|---|
| A | 4 | 640×480 | 110.6 MB/s | 教师 / 上限 |
| B | 4 | 240×320 | 27.6 MB/s | 默认 |
| C | 3（左高 + 双腕） | 240×320 | 20.7 MB/s | 延迟优先 |
| D | 2（左高 + 左腕） | 224×224 | 9.0 MB/s | 极限回退 |

> 数据集相机名 → 评测 key 的假设映射：`head_stereo_left → cam_left_high`、`head_stereo_right → cam_right_high`、`wrist_left → cam_left_wrist`、`wrist_right → cam_right_wrist`。需用 evaluator 校准。

#### 4.5.5 动作映射

- 评测 joint action：`action.left_arm[7]`、`action.right_arm[7]`、`action.left_gripper[1]`、`action.right_gripper[1]`、`action.pivot[7]`。
- 数据集 action：7+7+1+1+15+7+4+6+6+...；夹爪 0–4.5；pivot 多为固定。
- 学生输出 23 维；pivot 用数据集统计的固定安全值或从 state 复制；夹爪映射到 0–4.5；关节限位裁剪。
- 教师 54 维 → 学生 23 维：优先用 GT action 监督；教师 action 仅在确认映射后作为辅助。

### 4.6 程序引导验证器与恢复

#### 4.6.1 验证器输入/输出

- 输入：最近 k 帧多视角图（下采样）、proprio、已执行 action、程序 P、phase、Δ 统计。
- 输出：`success`（0/1）、`progress`（0–1）、`failure_type`（wrong_object / wrong_part / wrong_order / slip / jam / human / timeout / none）。
- 形式：学生 backbone + 3 个轻量头；与策略共享视觉特征，不增加第二个大模型。

#### 4.6.2 标签

- 程序谓词可自动判定的（颜色/数量/位置/顺序）→ 规则标签。
- 隐藏状态（inserted / latched / zipped / locked / poured）→ 离线 VLM 教师（PROVE-Lite / RoboJev 风格）标注 + 人工抽检 [S83][S84]。
- 失败类型 → 回放/仿真注入（错对象、掉落、卡阻、人手进入、超时）。
- 校准：按任务/阶段分层，报告 precision / recall / false-trigger。

#### 4.6.3 触发与恢复

```
trigger = 1[ ŝ < τ_s ∧ ( g_t − g_{t−k} < ε
                         ∨ ||Δ_t|| > τ_Δ
                         ∨ t > τ_T ) ]
```

| 失败类型 | 恢复动作 | 上限 |
|---|---|---|
| wrong_object | 重观察 → 重新打分 → 重选/重抓 | 2 |
| wrong_part | 换抓取点 / 重定位部件 | 2 |
| slip | 重抓 + 增大夹持力/深度 | 2 |
| jam | 反向微退 + 重对轴 + 重插 | 2 |
| wrong_order | 回退到上一阶段 + 重排 | 1 |
| human_interference | 暂停 / 后退 / 等待人手离开 | 事件驱动 |
| timeout | 重规划 / 安全姿态 | 1 |

- 最多 2 次重试；超过则安全姿态并结束，避免破坏性动作。
- 部分进度：步骤分 39 > 成功率 29.7，验证器要保留已完成子目标，不要因一次失败重置全部。

### 4.7 关节驱动与 Δ 接触残差（继承 I-12）

- **joint 控制**：`control_space="joint"`；输出双臂 7+7、夹爪、pivot；阻尼 IK + 限位/速度/加速度/奇异点 + 柔顺剖面。
- **Δ 接触代理**：`Δ_t = q_cmd(t−1) − q_obs(t)`；自由空间小，接触时 `Δ ≈ −K⁻¹ τ_ext`；无需力传感器。
- **接触检测**：`||Δ_t|| > τ_c`（按技能/关节校准）；中值滤波 + 视觉交叉验证。
- **接触残差**：`δq = g_φ(Δ, vision, proprio)`；零初始化、有界、门控；只接触技能启用。
- **铰接原语**：螺旋 / 棱柱 / 拉链 / 卡扣；沿轴运动 + 视觉伺服 + 柔顺；用于 Unlock / Zip / Plug / Syringe / Pour。
- **保留理由**：终态接触相是最大漏点；Δ 是 API 唯一免费力代理；学生轻量化后更需要显式接触层补精度。

### 4.8 服务与延迟

- **N 端口**：必须暴露 N 个连续端口 8765..8765+N−1；N 由官方公布；不能多也不能少。
- **共享后端**：0.5–1B 单模型可多端口共享；每端口独立 `reset()`、程序、验证器状态、历史、重试计数；后端并发队列 + 批处理，避免互相阻塞。
- **双速率**：学生 10–15 Hz 出 chunk；执行器 30 Hz 插值/跟踪；异步推理，执行当前 chunk 时计算下一个。
- **延迟预算**：`D = T_a/30`；目标 `p95 < 0.5D`；编译器 episode 开始一次（目标 <50 ms）；验证器 2–5 Hz。
- **动作校验**：形状、dtype、token、control_space、限位、NaN/Inf、离群值；异常时回退到上一安全 chunk。
- **预热**：启动时跑空推理；监控 p50/p95/p99；记录每端口延迟。

| 阶段 | 频率 | 预算（目标） | 备注 |
|---|---|---|---|
| 编译器 | 1×/episode | <50 ms | CPU；缓存 |
| 学生 | 10–15 Hz | p95 <0.5D | 2 步 flow；3 相机 |
| 执行器 | 30 Hz | <5 ms | joint 插值/限位 |
| 验证器 | 2–5 Hz | <30 ms | 共享特征；轻量头 |

## 5. 伪代码

### 5.1 编译器

```python
def compile_instruction(text, ontology):
    frame = parse_semantic_frame(text)          # action/objects/attrs/target/relations
    candidates = match_templates(frame, ontology)
    if not candidates or candidates[0].score < TAU1:
        candidates = embedding_fallback(text, ontology)
    if not candidates or candidates[0].score < TAU2:
        return generic_program(text)
    P = instantiate(candidates[0], frame, ontology)
    validate(P, ontology)
    return P
```

### 5.2 训练

```python
for batch in loader:
    obs, actions, slug, para = batch
    P = compile_instruction(para, ontology)
    pred = student(obs, P)

    L_act  = action_loss(pred.actions, actions)
    L_hid  = hidden_loss(student.feats, teacher.feats)
    L_prog = program_aux_loss(pred.program_logits, P)
    L_inv  = consistency_loss(pred, student(obs, other_paraphrase(slug)))
    L_cf   = counterfactual_loss(pred, student(obs, counterfactual(P)))
    L_res  = residual_loss(pred.residual, delta_target)

    L = λa*L_act + λh*L_hid + λp*L_prog + λi*L_inv + λc*L_cf + λr*L_res
    L.backward(); opt.step()
```

### 5.3 推理

```python
def reset():
    state.clear()
    program = None
    retry = 0

def get_action(obs):
    if program is None:
        program = compile_instruction(obs["observation.language"], ontology)

    if verifier_trigger(obs, program, state):
        action = recovery_policy(program, state, obs)
    else:
        action = student(obs, program)

    state.update(obs, action)
    return format_action(action)
```

### 5.4 恢复

```python
def recovery_policy(P, state, obs):
    f = classify_failure(obs, P, state)
    if f == "wrong_object": return reobserve_and_regrasp(P)
    if f == "wrong_part":   return regrasp_part(P)
    if f == "slip":         return regrasp(P, deeper=True)
    if f == "jam":          return reorient_and_retry(P)
    if f == "wrong_order":  return rollback_phase(P)
    if f == "human":        return wait_or_retreat()
    if f == "timeout":      return replan_or_safe(P)
    return safe_pose()
```

## 6. 关键数学

- **编译器**：`P* = argmax_{P∈T} s(ℓ,P)`，`s = w1·sim(frame, P.frame) + w2·obj_match + w3·target_match + w4·constraint_match + w5·prior`。
- **释义不变性**：`L_inv = E_{ℓ_i,ℓ_j∈P_k} ||π_θ(ℓ_i,o) − π_θ(ℓ_j,o)||²`。
- **反事实敏感性**：`L_cf = E_{ℓ'} max(0, m − ||π_θ(ℓ,o) − π_θ(ℓ',o)||²)`，或对程序字段做 CE。
- **程序辅助**：`L_prog = Σ_f CE(ŷ_f, y_f)`，`f ∈ {action, object, target, order, success}`。
- **蒸馏总损失**：`L = λa·L_act + λh·L_hid + λo·L_opd + λi·L_inv + λp·L_prog + λc·L_cf + λr·L_res`。
- **隐状态**：`L_hid = Σ_l ||W_l·h_s^l − h_t^l||²`。
- **On-policy**：`L_opd = E_{s~π_s}[D(π_t(·|s) || π_s(·|s))]`（或 flow map 回归）。
- **可供性**：`a(o_i|P) = σ(w_a·φ_aff + w_s·φ_spatial + w_p·φ_pre + w_c·φ_ctx)`。
- **验证器**：`V(o_{t−k:t},P) → (ŝ, ĝ, f̂)`；触发条件如上。
- **Δ 接触**：`Δ_t = q_cmd(t−1) − q_obs(t)`；`contact = 1[||Δ_t|| > τ_c]`；`δq = g_φ(Δ,o)`；`q_cmd = clip(q_plan + δq)`。
- **延迟**：`D = T_a/30`；要求 `p95 ≤ 0.5D`；观测带宽 `B = Σ_cams H_i·W_i·3·f_s`。
- **成功**：`S(P,o) ∈ {0,1}`；episode 成功 `max_t S(P,o_t)`；进度 `g_t`；部分分保留。

## 7. 实验设计与门控

### 7.1 数据与任务分组

- **全部**：32 任务；训练/留出按任务 + 对象 + 背景分组，避免泄漏。
- **语言分组**：每任务 3 条释义训练、2 条 held-out；另做 LLM 增强释义测试。
- **接触密集子集**：Unlock、ZipUp、PlugCharger、PlugInEthernet、DisconnectEthernet、SyringeWaterTransfer、PourOutMedicine、RemovePinnedNote。
- **铰接子集**：Unlock、ZipUp、PlugCharger、DisconnectEthernet、Syringe、RemovePinnedNote。
- **长程子集**：FoldTowel、PackBag、OrganizeBookshelf、ArrangePlates、ToolboxStorage、StoreCups。
- **常识子集**：clutter / occlusion / containment / unseen object / human interference（按 MolmoSpaces 的轴构造）[S79]。
- **迭代子集**：先 8–12 任务（覆盖接触 / 铰接 / 长程 / 常识），再全量 32。

### 7.2 基线与消融

| 基线 / 消融 | 目的 |
|---|---|
| I-12（joint-drive + Δ + skill） | 继承基线 |
| 6B 教师（UnifoLM-WLA） | 教师上限 |
| 学生（无语言修复） | 验证 `@` 拼接 bug 的代价 |
| 学生 + 语言修复 | 验证拆分/采样/增强 |
| 学生 + 语言修复 + 程序 | 验证程序条件 |
| 学生 + 程序 + 本体/可供性 | 验证常识过滤 |
| 学生 + 程序 + 本体 + 验证器/恢复 | I-13 完整 |
| 3–4B vs 0.5–1B | 参数预算 |
| 4 相机 vs 3 vs 2 | 观测预算 |
| T_a=4 / 8 / 12 | 延迟/反应性 |
| 2 步 vs 4 步 | 去噪步数 |
| 释义训练 on/off | 释义 gap |
| 反事实训练 on/off | 语言敏感性 |
| Δ 残差 on/off | 接触相 |
| task-ID permutation | 语言是否真被使用 |

### 7.3 指标

- **主指标**：官方成功率、步骤分。
- **子集**：接触、铰接、长程、常识、未见物体、人为干扰。
- **语言**：160 条解析准确率；held-out 释义准确率；释义 gap（pp）；反事实程序变化率；空字符串/方向翻转压力测试；MINERVA 式 permutation 下降幅度。
- **常识**：错对象率；正确部件率；遮挡/容器成功率。
- **验证/恢复**：成功谓词 F1；验证器 precision/recall；误触发率；恢复成功率；平均重试次数。
- **接触**：Δ 接触 F1/AUROC；残差幅度/饱和率。
- **延迟**：p50/p95/p99；超时率；N 端口并发下的抖动。
- **动作**：平滑度（jerk）；NaN/Inf；限位/离群次数。
- **统计**：每任务 ≥20 episodes；3 seeds；bootstrap 95% CI；配对比较；报告每任务胜率。

### 7.4 门控

| 门 | 阶段 | 通过条件 | 不通过处理 |
|---|---|---|---|
| G0 | Phase 0 离线 | 160/160 解析；held-out 释义 ≥85%；同集释义动作一致性 ≥90%；反事实程序变化 ≥90%；Δ 接触 F1 ≥0.8 | 编译器降级 embedding；Δ 只做辅助 |
| G1 | Phase 1 离线/回放 | ≤1B；held-out episode 在教师 2 pp 内；释义 gap <5 pp；p95 <0.5D；无 NaN/离群 | 学生放大到 1.5–3B 或保留 4 步；蒸馏降级 |
| G2 | Phase 2 仿真/回放 | 错对象率相对 ↓30%；终态 +3 pp；恢复 precision ≥80%、误触发 ≤5%；未见物体 +2 pp | 只保留确定性谓词 + 规则恢复；可供性降级为训练先验 |
| G3 | Phase 3 真机 | 官方分数 > I-12 基线（否则 >29.7%）；接触子集 ≥35%；无超时/异常；p95 稳定 | 回退 I-12 + 语言修复 |

### 7.5 时间线

| 周 | 工作 | 产出 |
|---|---|---|
| 1 | 语言审计/拆分/增强；32 任务本体 + 编译器；Δ 检测；验证器标签 | G0 报告 |
| 2 | 教师验证/微调；0.5–1B 学生蒸馏；释义/反事实消融 | G1 报告 |
| 3 | 常识可供性 + 验证器 + 恢复；仿真/回放 | G2 报告 |
| 4 | 3 任务真机测试通道；N 端口并发 | 真机报告 |
| 5 | 32 任务全量；延迟/合规/消融 | 最终提交 |

## 8. 资源与算力

- **数据**：33,276 episodes / 169.28 h；4 相机 AV1；存储数百 GB 级；迭代先用 8–12 任务子集（约 1/3），全量再上 32。
- **教师**：6B；离线推理/特征缓存；8×H100，3–5 天（先子集）；LoRA 微调 2–3 天。教师标注是最大算力项。
- **学生**：0.5–1B；8×A100/H100，3–5 天；LoRA 可降到 2–3 天；蒸馏 + 剪枝 + 2 步。
- **验证器/可供性**：1–2×A100，1–3 天；标签生成 + 头训练。
- **推理**：0.5–1B bf16 约 1–2 GB；单卡 L40S/A10G 可跑 4–8 端口（视 batch / 图像编码）；共享后端 + 端口隔离。
- **存储/工程**：特征缓存、程序缓存、Δ 统计、实验追踪；AV1 解码 CPU 开销需预估。
- **人力**：2–3 人（VLA 训练、本体/编译器、工程/评测）。

## 9. 风险与缓解

| ID | 风险 | 影响 | 缓解 |
|---|---|---|---|
| R24 | 编译器在未见释义上失效 | 程序错 / 回退端到端 | 语义框架 + 同义词 + embedding 兜底 + 离线 LLM 候选缓存；held-out 门控 |
| R25 | 本体只覆盖 32 任务对象 | 未见物体退化硬编码 | 部件级可供性 + 开放词表特征 + 本体作为先验而非硬约束 |
| R26 | 程序错误级联 | 长程崩 | 置信度门控 + 验证器 + 低置信回退端到端 |
| R27 | 验证器假阳性/假阴性 | 破坏性重试 / 不恢复 | 保守阈值 + 校准 + 最多 2 次 + 部分分保留 |
| R28 | 蒸馏 gap / 动作空间不匹配 | 学生不如教师 | 教师先验证/微调；GT action 监督；隐状态 + on-policy；门控 |
| R29 | 轻量学生丢接触精度 | 终态退化 | 保留 Δ 残差 + joint-drive；残差蒸馏；接触子集门控 |
| R30 | 编译器/验证器被判「多模型」 | 合规风险 | 编译器/本体确定性代码；验证器是学生辅助头；无外部 LLM；文档说明 |
| R31 | 延迟 / N 端口并发 | 超时 / 抖动 | 0.5–1B + 2 步 + 3 相机 + 共享后端 + 预热 + p95 监控 |
| R32 | 语言 task-ID 记忆 | 释义/对象泛化差 | 反事实 + held-out 释义 + permutation 自检 + 不输入 task ID |
| R33 | 数据/许可/解码 | 训练受阻 | 只用官方数据集；遵守许可；AV1 解码预算；子集迭代 |

## 10. 合规性检查清单

- [ ] 一个策略类、一个 checkpoint；编译器/本体是确定性代码；验证器/可供性是同一 checkpoint 的辅助头。
- [ ] 推理时不调用外部 LLM / 云 / 其他大模型；离线 LLM 只用于数据增强/本体编写。
- [ ] 无任务级权重切换；程序条件在单模型内完成；不做多专家独立模型。
- [ ] 只用官方观测（4 RGB + 本体 + language）；无音频/力觉/触觉假设；声明最小 obs key。
- [ ] `reset()` 清空程序、验证器状态、历史、重试计数；端口间状态隔离。
- [ ] 输出形状 `(T_a, ...)`、token、control_space 正确；joint 限位内；pivot 安全。
- [ ] 不硬编码隐藏评分/评测集答案；程序从语言 + 本体派生；不把 task ID 作为输入。
- [ ] 记录配置 / seed / 消融；可按要求提供模型卡 / 数据说明。
- [ ] N 端口数量与官方一致；每端口独立可靠完成交互；延迟稳定。

## 11. 来源（检索日期 2026-12-19）

**沿用第 1–5 轮来源 [S1]–[S60]**；本轮直接引用的关键沿用来源如下（检索 2026-12-19）：

| 编号 | 来源 | 用途 |
|---|---|---|
| [S2] | https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh | 官方手册（客户端渲染，未能读取） |
| [S18] | https://unibot.unitree.com/leaderboard.html | 排行榜 |
| [S19] | https://unibot.unitree.com/challenges.html | 任务 / 规模 / 泛化轴 |
| [S21] | https://github.com/unitreerobotics/unibot_submission | 观测/动作/端口/延迟接口 |
| [S22] | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/raw/main/meta/info.json | 数据集结构 |
| [S23] | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_Unlock/raw/main/meta/stats.json | 动作/状态范围 |
| [S24] | https://support.unitree.com/home/en/G1_developer | G1 关节/限位 |
| [S25] | https://arxiv.org/abs/2605.02881 | MolmoAct2 |
| [S26] | https://huggingface.co/x-square-robot/wall-oss-0.5 ; https://github.com/X-Square-Robot/wall-x | WALL-OSS |
| [S27] | https://arxiv.org/abs/2602.15922 ; https://dreamzero0.github.io/ | DreamZero |
| [S28] | https://www.spirit-ai.com/en/research/spirit-v1-5 | Spirit-v1.5 |
| [S29] | https://arxiv.org/abs/2602.14974 | DM0 |
| [S30] | https://arxiv.org/abs/2602.12099 | GigaBrain |
| [S53] | https://unibot.unitree.com/runs.html | 逐任务运行示例 |
| [S54] | https://www.kineticblocks.com/open-data/unitree-unibot-v1-challenge | 32k/169h 数据摘要 |

**本轮新增来源**：

| 编号 | 来源 | 用途 |
|---|---|---|
| [S61] | https://github.com/unitreerobotics/unifolm-wla | UnifoLM-WLA 6B、2,500 h、64 任务、Apache 2.0、微调/LoRA |
| [S62] | https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base | 教师权重 / 模型卡 |
| [S63] | https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base/raw/main/config.yaml | action_horizon 30、4 步、DiT-L、QwenMMDiT、action_dim 54 |
| [S64] | https://github.com/unitreerobotics/unifolm-wla/blob/main/docs/train_action_expert_en.md | 教师微调 / 评估文档 |
| [S65] | https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset | 32 数据集 / 33,276 集 / 18,282,246 帧 / 169.28 h |
| [S66] | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_Unlock/raw/main/meta/tasks.parquet | 5 条释义 `@` 拼接；32 任务 160 条 |
| [S67] | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_Unlock/raw/main/data/chunk-000/file-000.parquet | 数据 parquet 无 language 列；仅 task_index |
| [S68] | https://arxiv.org/abs/2506.01844 | SmolVLA（约 450M 级、单 GPU、异步推理） |
| [S69] | https://arxiv.org/abs/2601.20262 | Shallow-π（18→6 层、>2×、<1% 下降） |
| [S70] | https://arxiv.org/abs/2607.25487 | CoTinyVLA（0.9B、35B 教师、800 释义） |
| [S71] | https://arxiv.org/abs/2605.16241 | VLA-AD（158M、44×、0.27%、12.5 Hz） |
| [S72] | https://arxiv.org/abs/2610.02832 | FastOPD（2 步、84%、延迟 −78.1%） |
| [S73] | https://arxiv.org/abs/2609.19579 | 剪枝 VLA 恢复（63%、3.5 pp、8 GPU-hours） |
| [S74] | https://arxiv.org/abs/2609.03715 | MINERVA（0.54M、95.1%、task-ID permutation） |
| [S75] | https://arxiv.org/abs/2603.28301 | LIBERO-Para（22–52 pp、80–96% 规划级分叉） |
| [S76] | https://arxiv.org/abs/2608.02497 | GSR / ParaVLA（解耦语义重绑定、0.33B、+44.6%） |
| [S77] | https://arxiv.org/abs/2610.10526 | Rephrase Before You Act（100→2、+16–27%） |
| [S78] | https://arxiv.org/abs/2610.10178 | Do VLAs Understand Instructions?（方向词 / 空字符串） |
| [S79] | https://arxiv.org/abs/2610.41377 | MolmoSpaces-CommonSense（>50% 下降、30% 错对象、~50% 部件） |
| [S80] | https://arxiv.org/abs/2604.14902 | ADAPT / DynAfford（隐式可供性、LoRA VLM > GPT-4o） |
| [S81] | https://arxiv.org/abs/2503.23348 ; https://openaccess.thecvf.com/content/CVPR2026/html/Wei_Physically_Ground_Commonsense_Knowledge_for_Articulated_Object_Manipulation_with_Analytic_CVPR_2026_paper.html | 解析概念 + 常识（+15.2% / +27.1%） |
| [S82] | https://arxiv.org/abs/2606.27036 | RelAfford6D（关系 6D 可供性图） |
| [S83] | https://arxiv.org/abs/2611.33733 | PROVE（96.83%、PROVE-Lite 4B 91.2%、38×） |
| [S84] | https://arxiv.org/abs/2610.33718 | RoboJev（27B、95.2% balanced acc、0.993 AUROC） |
| [S85] | https://arxiv.org/abs/2509.16072 | I-FailSense（VLM + FS heads 失败检测） |
| [S86] | https://arxiv.org/abs/2604.13942 | Goal2Skill（规划 + 验证/反思闭环） |
| [S87] | https://arxiv.org/abs/2609.06508 | VLA-Corrector（stage-aware verifier + prompt recovery） |
| [S88] | https://arxiv.org/abs/2606.21572 | Robot Critics（pairwise progress、真实 +11%） |
| [S89] | https://arxiv.org/abs/2609.09808 | GTA-2（多 VLM 任务轴技能、73.9%、+31.4 pp） |

**未核验 / 需跟进**：

- 官方 Feishu 手册正文（客户端渲染，curl 不可读）[S2]；单模型 / 评分 / 控制频率 / chunk 时序以官方为准。
- `leaderboard_data.json`、`tasks_v2/<slug>/info.json` 被 EdgeOne 拦截（HTTP 567），无法取得逐任务官方 JSON。
- 评测实际使用的语言分布未知；可能不是 160 条释义之一。
- N 的具体数值未公布；端口/并发行为需用官方 evaluator 校准。
- 数据集相机名 → 评测 `cam_*` key 的映射为假设，需校准。
- 教师 54 维 action → 评测 23 维 action 的映射需按 UnifoLM 文档验证。
- 头部队伍技术细节未公开；模型家族为推断。
- 手臂峰值扭矩约 25 N·m 为第三方汇总；官方只给整机最大 120 N·m（I-12 遗留）。

## 12. 本轮最值得押注

**把单条语言在 episode 开始时编译成「任务程序 + 成功谓词」，用常识本体/可供性过滤错对象与错部件，再用 0.5–1B 蒸馏学生执行并由程序验证器触发恢复——语言修复是免费分，错对象（30%）与终态（39 vs 29.7）是最大漏点，轻量学生让 N 端口延迟可控；这是本轮最值得押注的组合。**
<!-- ARTIFACT:END -->

