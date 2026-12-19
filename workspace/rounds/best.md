<!-- IDEA:START -->
# 想法区 · UniBot 世界挑战赛（灵感词：工具调用 / 抗干扰 / 动态避障）

> 灵感驱动研究循环 · 第 6 轮 · 目标赛事：Unitree UniBot World Challenge（G1 人形，32 项桌面任务，五类泛化，单模型通才，远程 API）· 检索日期 **2026-12-19**
> 轮次说明：状态文件已有第 1–5 轮产物，当前为 **I-12 JD-SC-VLA**；本轮按 **第 6 轮 / I-13** 接续，不推倒重来。用新证据收敛为 **I-13 TACO-VLA（Tool-Augmented Closed-loop Operation VLA）**：把「工具调用」做成单模型内部的结构化工具接口，把「抗干扰」做成可逆检查点验证/修复状态机，把「动态避障」做成运动感知安全门控与移动目标截获；保留 joint 驱动与 Δ 接触代理，删掉 skill-MoE 与仿真残差 RL 主线。

## 1. 本轮核实（检索 2026-12-19）

### 1.1 榜单与任务事实

- **官方榜单 JSON**：Top 8 为 MolmoAct2/DexHacker **29.7% / 步骤分 39.0**；WALL-OSS-0.5 28.5/38.9；DreamZero 27.9/37.9；Spirit-v1.5 25.9/34.4；DM0 23.5/31.7；PI-0.5 22.8/30.6；GigaBrain-0 22.6/29.5；GR00T N1.5 20.5/28.1 [S62]。成功率与步骤分之间约有 **9–10 分缺口**，说明大量失败是「做了一半/做到末段没闭环」，不是完全不会开始。
- **规模与泛化**：32 任务、32,000 演示、169 小时；位置 / 干扰物 / 背景 / 未见物品 / 人为干扰五轴 [S61][S66]。
- **公开任务元数据提供了可验证的进度结构**：`tasks_v2/<slug>/info.json` 含 `score_steps`（每任务 2–5 个得分点，如 PlugCharger 三段 30/30/40，FoldTowel 五段各 20，ZipUp 两段 50/50）[S63]。
- **人为干扰是「事件触发、会撤销已完成的进度」**：抽查任务页的 `generalization.human_1_note / human_4_note` 可见典型模式——PlugCharger「抓插头前移动 / 插好后把插头拔起」；ZipUp「拉上之后拉开」；FoldTowel「叠完翻开」；Unlock「中途把锁拿走」；PourOutMedicine「开盖后拧回来」；ConveyorSorting「可乐/薯片快到了放回起点」[S63]。→ **进度不是单调的；完成后仍必须持续验证并修复。**
- **数据与接口硬约束**：`G1_Dex1_PlugCharger/meta/info.json` 为 1022 episodes / 463,451 frames / 30 fps / 4 路 480×640 RGB / AV1 / `has_audio:false` [S64]；提交接口只有 4 路 RGB、7+7 关节、夹爪、lower_body、EE pose、language；无音频、无力/力矩/触觉。`control_space` 为 `joint` 或 `ee` 互斥；每任务 2–5 个官方得分点 [S63][S64]。
- **提交接口语义**：单个 policy 类暴露 `metadata` / `get_action(obs)` / `reset()`；`get_action` 每次返回长度 `T_a` 的 action chunk，评测器按顺序执行 0..T_a−1 后再次调用；支持 N 个端口共享后端但必须每端口状态隔离；评测记录逐步延迟与动作统计规律 [S65]。→ **chunk 之间存在盲区，VLA 不能只在 chunk 边界被动响应；需要便宜的高频安全/验证触发。**

### 1.2 新增相关证据

- **VLPSA**（arXiv:2609.22462）：给 VLA 加基于 Poisson 安全函数的 CBF-QP 全身安全过滤，不重训原有策略；SafeLIBERO 碰撞避免率 23.1%→91.2%，并在 Franka 杂乱环境 + 动态障碍/人为干扰下真机验证 [S67]。→ 安全过滤可以独立于策略；但我们的接口没有完整动力学/深度，只能采用适配的「运动门控 + 有界指令」而非直接宣称 CBF 保证。
- **PEACH**（arXiv:2612.05027，初步仿真）：显式物体运动特征 + 高速视觉 + ~100 Hz 异步动作专家，传送带 0.1–1.8 m/s、加速度至 2.5 m/s² 时 86.9% vs 最强基线 15.0%；去掉运动特征降到 11.7%，加速度下 50–100 fps 降到 72–74% [S68]。→ 动态目标必须显式估计速度；但我们没有高速相机，需用 30 fps 多帧差分/流 + 延迟前馈补偿，不能照搬其频率。
- **LIBERO-Belt**（arXiv:2612.25945）：用传送带移动物体评测 VLA，并把推理延迟计入仿真时间；「第二帧输入」是最大单项提升，延迟会改变模型排名，πΔ 在十个设定上平均领先 13.7 分并做了真机传送带验证 [S69]。→ 多帧输入和延迟预算应作为核心消融，而不是事后优化。
- **Skill4Harness / Emerge-Harness**（arXiv:2612.22178）：主 agent 分解任务并调用多个技能专属 VLA expert，技能段训练、技能级迭代改进 [S70]。**VLAs-as-Tools**（arXiv:2605.13119）：高层 VLM agent 规划，调用一族专用 VLA 工具，平均 +8.9 pp、真机 16.7%→58.3% [S71]。**URAI**（arXiv:2609.39018）：前沿编程/执行 agent 写、调、演化机器人工具，成功率 18%→53% [S72]。→ 「工具调用」有效，但这些方案依赖**多模型/外部高层 agent/代码生成**，与单模型远程 API 约束冲突；我们把工具调用内化到**一个 checkpoint 的 VLA**，执行器是确定性代码。

### 1.3 核验边界

- 官方 Feishu 参赛手册正文未读取（[S2]）；单模型对内部工具库、异步预取、验证头的口径仍待官方确认。
- 任务页的人为干扰 notes 是**公开描述**，不是数据集中的真实干扰视频；训练需要合成回归状态 + 少量真机扰动验证。
- 官方没有单列「动态避障」奖项或指标；本轮动态安全针对 ConveyorSorting / 人为干扰 / 真实安全，不假设额外碰撞评分。
- 评测器控制频率与 deadline 未在 README 写明；按数据集 30 fps 设计，内部设工程目标并对官方反馈校准。

## 2. 三个灵感词如何汇合

1. **工具调用 → 单模型内部 Skill-as-Tool**：慢 VLA 只在工具边界（或事件触发时）决策，输出结构化工具调用 `(name, args, budget, expected postcondition)`；确定性运行时在每个 `get_action` 里用最新观测做闭环执行，生成 joint chunk。学习部分只有一个 checkpoint（VLA + 工具头 + 验证头），没有第二个策略、没有外部 VLM / 云端、没有代码生成。相比 VLAs-as-Tools / Skill4Harness 的多 VLA expert 与 URAI 的外部编程 agent，这是唯一同时满足「长程组合收益 + 单模型远程接口」的落法。
2. **抗干扰 → 可逆进度状态机（Reversible Progress Automaton）**：用公开得分点/演示分段得到 K=2–5 个 checkpoint 谓词；验证头持续输出各 checkpoint 是否成立，带滞回的状态机允许 `1→0` 回退。检测到人为移动/撤销或任何未预期运动后，先 `yield/verify`，回退则自动触发 `repair(k)` 只重做缺失段，而不是从头重来。所有 checkpoint 为真后仍不停止验证，直到 episode 结束；这直接接住「拉上后再拉开 / 叠完再翻开 / 插好再拔起」。
3. **动态避障 → 运动门控 + 移动目标截获**：头部双目 + 腕相机多帧差分/光流，先减掉由已知关节运动预测的机器人自身流，剩下的外部运动按与夹爪/目标的接近度与闭合速度形成风险分；高风险立即 `yield` 刹停/微退并 `wait_clear`，恢复前强制 `verify`。ConveyorSorting 中由 VLA 初始化目标， tracker 估计速度，`track_intercept` 用延迟前馈提前量抓取。只用已有 RGB + 本体，不声称全状态 CBF 保证。

**一句话闭环**：VLA 发工具 → 工具闭环执行 → 验证 checkpoint（含回退）→ 运动门控在干扰/移动目标来临时抢占 → 清除后重新验证/修复 → 下一工具。

## 3. 继承与修剪（I-12 → I-13）

| I-12 要素 | I-13 处理 | 原因 |
|---|---|---|
| joint 控制 + Δ 接触代理 | **保留** | API 唯一免费外力代理；支撑柔顺/卡阻检测 |
| RR 技能语法 / 18 技能 | **收敛为 16 个工具契约** | 工具需可执行、可预算、可回退；减少标签歧义 |
| 单模型 skill-MoE + 组合 router | **删除** | 合规解释风险高、收益未验证；改用工具头 + 显式状态机 |
| 仿真残差 RL + 蒸馏 | **移出主线**（仅在门 1 后可选） | 成本高、sim2real 风险；先拿监督工具调用与修复收益 |
| 技能级 RL + 恢复技能 | **删除 RL，改监督修复** | 公开 human notes 表明回归是主要模式；合成回归可监督训练 |
| 铰接轴原语（rotate/pull/insert/zip） | **保留为工具执行器** | Unlock/Zip/Plug/Syringe 的接触先验仍成立 |
| 延迟/端口工程 | **强化为异步预取 + T_a=4–6** | VLA 调用次数从每 chunk 降到每工具，p95 更稳 |
| 14B WAM / 声学 / 力觉 | **维持删除** | 无观测/实时性差/不合规 |

## 4. I-13 子创新点

| ID | 创新点 | 动机 | 与现有方案差异 | 可行性 | 资源 | 步骤 | 风险 |
|---|---|---|---|---|---|---|---|
| **I-13.1** | 单模型内部工具调用（Skill-as-Tool） | 长程漂移、VLA 每 chunk 太慢 | 不是外部 VLM agent / 多 VLA expert；一个 checkpoint 输出工具调用 | 高：演示自动分段 + 固定执行器；抽象已有工具接口证据 | 32k demos；8×A100 | 自动分段 → 工具头 SFT → 回放消融 | 分段噪声、未见物体工具参数失配 |
| **I-13.2** | 可逆 checkpoint 状态机 + verify/repair | 得分点 2–5；人为干扰会撤销已完成段 | 头部只做前向技能序列；我们允许非单调进度并持续验证 | 高：公开得分点 + 演示时序监督；有明确公理 | 1×GPU 验证头；离线标注 | 谓词定义 → 验证头 → 滞回/修复 → 合成回归测试 | 验证误报 → 反复重做；需预算与回退 |
| **I-13.3** | 运动感知安全门控 yield/wait_clear | 人手动作为主干扰；动态安全 | 不依赖深度/全身 CBF；从 RGB 差分减预测自运动 | 中高：标定可用时投影；不可用降级腕相机/ROI | 4×RGB；CPU 级检测 | 自运动补偿 → 风险分 → 预抢占 → 阈值校准 | 机器人自身运动误报；遮挡漏报 |
| **I-13.4** | 移动目标跟踪 + 延迟前馈截获 | ConveyorSorting 移动食物 | 显式速度估计 + latency lead；不是纯反应式 VLA | 中高：多帧追踪 + 已有延迟模型 | 1×GPU/CPU tracker | 目标初始化 → 速度估计 → 预判瞄准 → 消融 | 30 fps 低帧率；未知加速度；传送带遮挡 |
| **I-13.5** | 分层异步执行 + joint/Δ 保底 | VLA 推理延迟与 chunk 盲区 | 当前工具执行时预取下一工具，过期丢弃；Δ 柔顺只作执行层 | 高：同 checkpoint 后台前向 + 生命周期/一致性检查 | 推理 GPU；端口隔离 | 预热 → 预取 TTL → 状态校验 → 压测 p95 | 预取过期；线程/共享内存竞态 |

**优先级**：P0 = I-13.1 + I-13.2（先拿离线与回放信号）；P1 = I-13.5（贯穿工程）与 I-13.3（先小样本阈值校准）；P2 = I-13.4（传送带专项）。I-13.2 不依赖工具类型，若工具头失败，验证/修复仍可加在原始 VLA 上独立保值。

## 5. 为什么可能过 30%

- **把「步骤分」转成「成功率」**：39.0 的步骤分说明很多任务已到后段；检测到回归并只修复缺口，比从零重试便宜，直接针对 29.7 vs 39.0 的缺口。
- **把「人为干扰」从不可预测变成可恢复**：公开 human notes 的核心模式是「完成后撤销/移动」，持续 verify + repair 是对症结构，而不是泛泛鲁棒数据增强。
- **把延迟从训练问题变成架构问题**：VLA 只在工具边界/事件上跑；30 Hz 工具循环 + T_a=4–6 的抢占响应覆盖运动/干扰，比每 chunk 调 3–4B 便宜且稳定。
- **合规风险显著低于 I-12**：无 skill-MoE、无多模型切换、无外部 VLM/云端；确定性执行器是代码后处理，所有学习头在一个 checkpoint 内。

## 6. 先否掉的方案

1. **外部 VLM/Agent 编排 + 多个 VLA 技能专家**：违反单模型/无外部调用约束；只作为对照引用（[S70][S71][S72]）。
2. **让 LLM 在线生成机器人代码**：远程接口不可控、不可复现、合规风险高；工具库固定且每次动作受预算/限位。
3. **高帧率高速相机 / 深度传感器 / 触觉**：接口没有；不能用未提供传感器。
4. **宣称全状态 CBF 安全保证**：接口无完整动力学/深度/障碍轨迹；改用可降级的运动门控与速度/加速度限幅，明确是工程安全层。
5. **把仿真残差 RL 当主路径**：训练周期长、sim2real 不稳、与工具调用的可解释收益重叠；仅留作门 1 通过后的可选蒸馏。
6. **按任务 ID 硬编码扰动时机/答案**：禁止；验证器以视觉证据 + 语言为条件，公开得分点只用于离线监督/释义增强。

## 7. 第 6 轮执行计划（预注册）

- **Phase 0（第 1 周，离线）**：32 任务数据审计；按夹爪/EE/Δ/物体变化自动分段为 16 工具；用离线 VLM（仅训练期标注）对齐公开 `score_steps`，人工抽检；训练验证头。**门 0**：分段覆盖率 ≥95%；工具标签抽检准确率 ≥90%；验证头留出集 AUROC ≥0.90、合成回归召回 ≥0.80、正常演示误触发 ≤2%。不达 → 缩小工具集为「抓/放/插入/旋转/推拉/等待」6 类；验证头仍保留。
- **Phase 1（第 2 周，离线/回放）**：基座 VLA SFT 出工具调用 + 参数 + 验证头；在留出任务/留出 episode 回放消融。**门 1**：下一工具 top-1 ≥85%；同基线下回放成功率 +2 pp；工具循环 p95 ≤60 ms。不达 → 工具头退化为「粗工具 + 基础 VLA 动作 chunk」混合，保留验证/修复。
- **Phase 2（第 3 周，仿真 + 小真机）**：MuJoCo/Isaac 构造对象移位、拔插头、拉拉链、叠完翻开等回归；传送带 0.3–1.0 m/s 初测；小规模真人干扰（按公开 notes 模式）。**门 2**：修复使回归场景成功率 +5 pp；正常步误 yield ≤2%；无动作超限/NaN；预取过期使用为 0。不达 → 关闭 yield 仅保留 Δ 减速与验证；传送带退回基础 VLA。
- **Phase 3（第 4 周起，真机）**：4 任务小通道 → 32 任务全量；监控工具调用分布、验证回退率、延迟、动作平滑度、每任务步骤分。**门 3**：成功率相对同基座单体 VLA ≥+2 pp、步骤分 ≥+4；无异常动作/超时。不达 → 依次撤回 I-13.4、I-13.3、I-13.1，只保留 I-13.2 验证/修复。

## 8. 本轮最大风险

**合规解释 + 闭环稳定性双重风险**：若评测方把确定性工具库/验证头视为「第二策略或外部编排」，或验证误报导致无限重做，收益会被抵消。缓解：所有学习头在一个 checkpoint 内、工具是固定非学习代码、无外部模型/代码生成；验证带滞回 + 修复预算 + 失败阶梯回退，任一模块可关闭并退化为「基础 VLA + 验证/修复」。

## 9. 本轮最值得押注

**把工具调用内化进单个 VLA checkpoint，并配上可逆检查点验证/修复状态机：让慢模型只在工具边界决策、确定性执行器闭环跑 30 Hz，在人为干扰撤销进度后只重做缺失段——这是不新增传感器、不违反单模型约束下，最可能把榜首 29.7% / 39.0 步骤分转化为成功率突破 32–35% 的结构性杠杆。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · UniBot 世界挑战赛 · I-13 TACO-VLA 完整设计 · 第 6 轮（2026-12-19）

> 目标赛事：Unitree UniBot World Challenge（G1 人形，32 项桌面操作，五类泛化，单模型通才，远程 API）· 本轮灵感词：**工具调用 / 抗干扰 / 动态避障** · 检索日期：**2026-12-19**
> 继承关系：建立在 I-12 JD-SC-VLA 之上；保留 joint 控制、Δ 接触代理、铰接轴原语、延迟/端口工程；删除 skill-MoE、技能级 RL 与仿真残差 RL 主线；新增单模型内部工具调用、可逆检查点验证/修复、运动安全门控与移动目标截获。轮次说明：状态文件既有第 1–5 轮产物，prompt 标为「第 1 轮」；为避免抹掉已有研究，本轮连续编号为**第 6 轮 / I-13**。

## 0. 结论先行

1. **本轮主张**：把「工具调用」做成**单模型内部 Skill-as-Tool 接口**：一个 3–4B VLA checkpoint 在工具边界输出结构化工具调用，确定性工具运行时在每个 `get_action` 内闭环执行 joint chunk；把「抗干扰」做成**可逆 checkpoint 状态机 + 持续验证/局部修复**；把「动态避障」做成**运动门控 `yield/wait_clear` + 移动目标 `track_intercept`**。统一命名 **I-13 TACO-VLA**（Tool-Augmented Closed-loop Operation VLA）。
2. **为什么现在**：官方榜单 29.7% / 步骤分 39.0，步骤分显著高于成功率；公开任务元数据给出 2–5 个得分点及人为干扰 notes，且典型干扰是「完成后撤销/移动」（拉上后再拉开、叠完翻开、插好后拔起）。这说明最大机会不是只会开始，而是**检测进度回退并局部修复**；同时 VLA 每 chunk 调用在远程接口下延迟不稳，需要把慢决策与快闭环分离。
3. **P0**：I-13.1（内部工具调用）、I-13.2（可逆状态机/修复）；**P1**：I-13.5（异步执行/延迟）与 I-13.3（运动门控）；**P2**：I-13.4（追踪截获，主要服务传送带）。
4. **合规性**：一个 policy 类、一个 checkpoint；工具运行时、视觉伺服、IK、Δ 检测、运动检测是固定确定性代码；无外部 VLM/Agent/云端/在线代码生成；所有学习头（VLA 基座 + 工具头 + 验证头）共享同一 checkpoint。若评测方对任何模块有异议，可逐级撤回保留核心。
5. **一句话押注**：把工具调用内化进单个 VLA，并用可逆检查点验证/修复接住人为干扰——这是在已有传感器与单模型约束下，把 39.0 步骤分转化为成功率的最强结构杠杆。

## 1. 本轮核实：事实底座

### 1.1 事实表

| 事实 | 数值 / 结论 | 来源 | 检索日期 | 置信度 / 备注 |
|---|---|---|---|---|
| 榜单 Top 8 | MolmoAct2/DexHacker **29.7% / 39.0**；WALL-OSS-0.5 28.5/38.9；DreamZero 27.9/37.9；Spirit-v1.5 25.9/34.4；DM0 23.5/31.7；PI-0.5 22.8/30.6；GigaBrain-0 22.6/29.5；GR00T N1.5 20.5/28.1 | [S62] | 2026-12-19 | 高；官方 `leaderboard_data.json` 直读 |
| 规模 | 32 tasks；32,000 episodes；169 h；五类泛化（位置/干扰物/背景/未见物品/人为干扰） | [S61][S66] | 2026-12-19 | 高 |
| 任务元数据 | `tasks_v2/<slug>/info.json`：`task_id`、`zh/en_name`、`zh/en_desc`、`robot`、`score_steps` / `scoring_points`、`generalization`（抽查任务） | [S63] | 2026-12-19 | 高；抽查 plug_charger、zip_up、sort_food_conveyor、open_pill_bottle、unlock、fold_towel；页面脚本列出 32 个 slug |
| 得分点数量 | 2–5 个；例：PlugCharger 3 段 30/30/40；FoldTowel 5 段各 20；ZipUp 2 段 50/50；Unlock 3 段 30/30/40；ConveyorSorting 2 段 50/50 | [S63] | 2026-12-19 | 高 |
| 人为干扰模式 | `human_1_note/human_4_note` 是事件触发操作：抓前移动；完成后拔起/拉开/翻开；中途把锁拿走；开盖后拧回；传送带快到时放回起点 | [S63] | 2026-12-19 | 高；为公开任务说明，非数据集视频 |
| 数据格式 | PlugCharger：1022 episodes / 463,451 frames / 30 fps / 4×480×640 / AV1 / `has_audio:false` | [S64] | 2026-12-19 | 高；`G1_Dex1_PlugCharger/meta/info.json` |
| 观测接口 | 4×RGB（cam_left_high/right_high/left_wrist/right_wrist）、关节 7+7、夹爪、lower_body、EE pose、language；**无音频/无力觉/无触觉/无深度图** | [S65] | 2026-12-19 | 高；提交仓库 README |
| 动作接口 | `control_space` ∈ {joint, ee} 互斥；joint 输出 `left_arm[7]`、`right_arm[7]`、`left/right_gripper`、`pivot[7]`；每次返回 `(T_a, ...)` chunk | [S65] | 2026-12-19 | 高 |
| 调用语义 | `get_action` 返回 chunk；index 0..T_a−1 顺序执行后才再次调用；评测器记录逐步延迟与动作统计规律 | [S65] | 2026-12-19 | 高；无官方 deadline 数值 |
| 多端口 | 必须暴露 N 个连续端口（8765 起）；可共享后端，但不同端口 episode 状态必须隔离 | [S65] | 2026-12-19 | 高 |
| 规则手册 | Feishu 文档客户端渲染，正文未能读取；单模型/工具/异步口径待核验 | [S2] | 2026-12-19 | 低 |
| 动态相关证据 | 见 1.2 | [S67–S72] | 2026-12-19 | 摘要级；未逐篇复现实验 |

### 1.2 新检索文献（摘要级）

- **VLPSA** [S67]：面向 VLA 的全身安全过滤，在线合成 Poisson 安全函数 + CBF-QP，覆盖抓取物；SafeLIBERO 将碰撞避免从 23.1% 提升到 91.2%，并在 Franka 杂乱场景/动态障碍/人为干扰下真机演示。借鉴点：安全过滤可在不重训主策略下叠加；限制：我们接口没有完整状态、深度与障碍预测，不能直接宣称 CBF 保证。
- **PEACH** [S68]：VLA + 高速视觉运动特征 + ~100 Hz 异步 flow-matching action expert；传送带 0.1–1.8 m/s、至 2.5 m/s² 时 86.9% vs 最强基线 15.0%；去掉运动特征仅 11.7%。借鉴点：显式运动估计与 latency 前馈；限制：初步仿真、使用 250–500 fps 高速相机，本赛只有 30 fps RGB。
- **LIBERO-Belt** [S69]：在传送带移动世界中评测 VLA，按仿真实时扣除推理延迟；第二帧输入是最大单项提升，延迟改变排名；πΔ 在十个设定上平均领先 13.7 分并做真机传送带验证。借鉴点：多帧差分与延迟预算必须进消融。
- **Skill4Harness / Emerge-Harness** [S70]：主 agent 分解任务并调用技能专属 VLA expert（多个模型/技能级更新）。**VLAs-as-Tools** [S71]：高层 VLM agent + 一族专用 VLA 工具，平均 +8.9 pp、真机 16.7%→58.3%。**URAI** [S72]：前沿编程/执行 agent 写/调/演化工具，成功率 18%→53%。借鉴点：显式工具接口 + 事件触发重规划能解长程；限制：依赖多模型或外部 LLM agent，不能直接用于本赛单模型远程 API。

**事实结论**：比赛允许的观测/动作是 `4 RGB + 本体 + joint/ee chunk`；没有音频/力觉/深度/高速相机。进度是 2–5 个可检查点，且人为干扰会使进度回退。所有设计必须在这一封闭观测集合内完成。

## 2. 瓶颈拆解与切入点

| 瓶颈 | 证据 | I-13 模块 | 机制 |
|---|---|---|---|
| 步骤分 39.0 远高于成功率 29.7 | [S62] | I-13.2 verify/repair | 已完成段是资产；检测后段失败并只重做缺口 |
| 人为干扰会在完成后撤销 | [S63]「拉上之后拉开」「叠完翻开」「插好后拔起」 | I-13.2 状态机 + I-13.3 事件触发验证 | 进度非单调；继续验证，回退触发 repair；干扰后先验证再续跑 |
| 长程任务多阶段 2–5 步 | [S63] | I-13.1 工具调用 | 工具契约压缩每步决策，显式 pre/post/budget |
| VLA 每 chunk 调用延迟高、chunk 间有盲区 | [S65][S69] | I-13.5 分层/预取 + I-13.3 高频门控 | 慢 VLA 在边界决策；确定性运行时 30 Hz 闭环与抢占 |
| 传送带移动目标/动态物体 | [S63] ConveyorSorting；[S68][S69] | I-13.4 track_intercept | 显式速度估计 + latency 前馈 + 闭环追踪 |
| 单模型约束与多模型工具方案冲突 | [S70–S72] | 单 checkpoint 集成 | 工具调用头、验证头、VLA 同一 checkpoint；执行器是非学习代码 |

## 3. 继承 / 修剪表（I-12 → I-13）

| I-12 要素 | 本轮状态 | 原因 / 处理 |
|---|---|---|
| joint 控制 + Δ=q_cmd−q_obs 接触代理 | **保留** | 无传感器下的有力接触/卡阻信号；支撑工具执行层柔顺与安全限幅 |
| 18 技能语法 + 组合 router + skill-MoE | **收敛/删除** | 16 工具契约 + 工具调用头；删除 MoE/router（合规与复杂度） |
| 铰接轴原语（insert/rotate/pull/zip/pour） | **保留** | 作为工具执行器的固定闭环；不依赖学习型第二策略 |
| 演示监督残差 | **可选保留** | 仅在回放显示 Δ 残差增益时作为执行器小增益；不设主路径 |
| 仿真残差 RL + 蒸馏 | **移出主线** | 降级为门 1 后可选离线实验；预算转向工具调用与验证 |
| 技能级 RL + 学习恢复 | **删除 RL** | 用合成回归 + 监督修复替代；规则/状态机触发 |
| 延迟/端口工程 | **升级** | T_a=4–6、工具边界决策、异步预取、端口状态隔离、p95 监控 |
| 14B WAM / 声学 / 力觉 / 触觉 | **维持删除** | 观测不存在 / 延迟不可接受 / 违反单模型风险 |
| 任务级多模型切换 | **禁止** | 所有学习头同一个 checkpoint |

## 4. 创新点清单

### 4.1 I-13 子创新点（要求六要素）

| ID | 创新点 | 动机（瓶颈） | 与现有方案差异 | 技术可行性 | 所需资源 | 落地步骤 | 风险 |
|---|---|---|---|---|---|---|---|
| **I-13.1** | **Skill-as-Tool 内部工具调用**：VLA 输出 `(tool, args, budget, post)`，固定执行器在每个 `get_action` 闭环生成 joint chunk | VLA 长程漂移、每 chunk 推理慢；[S70–S72] 证明工具接口有效但用多模型/外部 agent | 单 checkpoint 内完成工具调用；无外部 VLM、无代码生成、无第二个 VLA；工具是确定性代码 | 高：32k 演示可自动分段；工具集有限且任务固定为桌面操作 | 32k demos；训练 8×A100；执行器 CPU/实时 | 轨迹分段 → 工具标签/参数提取 → SFT 工具头 → 回放与真机消融 | 分段/参数噪声；未见物体执行偏差；需 fallback `servo` |
| **I-13.2** | **可逆 checkpoint 状态机 + verify/repair**：持续预测 K 个得分点成立性，允许 `1→0`；发现回退只重做缺失段 | human notes 显示完成后撤销；步骤分 39.0 说明大量部分成功可救 | 头部方法默认技能序列单向推进、无显式回退恢复；我们把公开得分点转成可验证运行状态 | 高：K=2–5；时序监督可自动产正负样本；验证头与 VLA 同 backbone | 32k demos；1 GPU 验证头；离线 VLM 仅标注；小规模真机扰动 | 定义谓词 → 验证头训练 → 滞回/事件触发 → repair 调 VLA 重规划 → 合成回归评测 | 验证误报导致重做循环；回退状态在训练集中稀缺；需预算/置信度 |
| **I-13.3** | **运动感知门控 `yield/wait_clear`**：头部双目/腕相机多帧差分，减去机器人自身预测运动，外部运动进入接近区即刹停/等待，清空后强制 verify | 人手动作为主干扰；[S67] 证明安全过滤有效但需状态；我们无深度/全身模型 | 不依赖深度/接触力；轻量 RGB 运动残差 + 预测自运动消除；与验证状态机联动 | 中高：差分/光流 CPU 可跑；相机-机器人投影可离线标定；无标定时退腕相机/ROI | 4×RGB + 本体；CPU；真机小样本标定 | 自运动补偿 → 风险分 → 抢占 → 阈值/滞回 → 假阳性评估 | 机械臂自身误报；遮挡/快速手漏报；阈值需真机调 |
| **I-13.4** | **移动目标 `track_intercept`**：VLA 初始化目标；多帧 tracker 估计速度；按测得延迟前馈瞄准并闭环抓取 | ConveyorSorting；[S68][S69] 证明运动特征/延迟前馈关键 | PEACH 用高速相机+100Hz专家；我们用 30 fps 多帧 + 工具级 lead compensation | 中高：颜色/模板/光流跟踪；传送带速度在真实桌面可控；不依赖新传感器 | RGB；CPU/小 GPU；短真机标定 | 目标初始化 → 速度估计/预测 → 前馈瞄准 → 追踪抓取 → 消融 | 30 fps 限制；遮挡/未知加速度；误把人的手当目标 |
| **I-13.5** | **分层异步执行 + joint/Δ 柔顺保底**：当前工具执行中后台预取下一工具调用；过期/不一致即丢弃；执行层 30 Hz joint 闭环 + Δ 限幅 | VLA 延迟与 chunk 边界反应；[S69] 延迟会改变排名 | 不是每 chunk 调 VLA；不是开环 queue；用状态签名与 TTL 决定预取是否可用；异步不改变单模型 | 高：同一 GPU 预留前向；工具层本身便宜；可同步降级 | 推理 GPU；每端口状态；压测工具 | 预热 → 预取 TTL → 一致性检查 → 抢占兜底 → p95 压测 | 预取 stale / 线程竞态 / 显存并发；同步回退 |

### 4.2 优先级与依赖

```
P0（离线先证）
  I-13.1 内部工具调用（带 servo fallback）
  I-13.2 可逆 checkpoint 状态机 + verify/repair
P1（工程与安全）
  I-13.5 分层异步执行 + joint/Δ 保底（贯穿）
  I-13.3 运动门控 yield/wait_clear（小样本校准）
P2（专项放大器）
  I-13.4 移动目标 track_intercept（ConveyorSorting）
```

- I-13.2 可独立于 I-13.1 存在：若工具头失败，验证/修复可直接包在原始 VLA 的 chunk 外循环。
- I-13.4 依赖 I-13.3 区分「传送带目标运动」与「人手入侵」。
- I-13.5 是延迟基础设施，不改变策略语义；同步实现可作为保底。

## 5. 系统设计

### 5.1 总体架构

```
4×RGB(t, t-1) + language + q/g/EE + Δ history + last tool / z_state
        │
        ├──────────────► 轻量事件器（CPU，便宜）
        │                  • 运动残差/遮挡（self-motion compensated）
        │                  • Δ 接触/卡阻检测
        │                  • 工具完成/预算/异常
        │                  → 触发 yield / verify / VLA replan
        │
        ▼
┌─────────────────────────────────────────────────────────────┐
│ 单一 checkpoint：TACO-VLA（3–4B 基座）                       │
│  vision encoder + language tokenizer + proprio/Δ MLP         │
│   ├─ Tool head：tool token + 参数 + budget + expected post  │
│   ├─ Checkpoint verifier head：p(z_k=1 | obs, language, c_k) │
│   └─ 可选下一工具预取 / 同模型后台线程                        │
└─────────────────────────────────────────────────────────────┘
        │ tool call τ （只在工具边界/事件触发时更新）
        ▼
┌─────────────────────────────────────────────────────────────┐
│ 确定性 Tool Runtime（每个 get_action 都跑，30 Hz 设计）       │
│  reach/grasp/transport/place/insert/rotate/pull/zip/pour/    │
│  handoff/hold/track_intercept/yield/servo/...                │
│  • 阻尼 IK + 关节限位/速度/加速度限制 + 视觉伺服              │
│  • Δ 柔顺/接触门控（I-12 保留）                               │
│  • 有界动作平滑 + 安全姿态                                    │
└─────────────────────────────────────────────────────────────┘
        │ q_cmd chunk (T_a=4–6) + gripper + pivot
        ▼
┌─────────────────────────────────────────────────────────────┐
│ 动作输出前检查：shape/dtype/limit/NaN/离群；过期工具不乱执行   │
└─────────────────────────────────────────────────────────────┘
        ▲
┌─────────────────────────────────────────────────────────────┐
│ 可逆 Progress Automaton：z_{k,t} ∈ {0,1} + confidence         │
│  verify 事件：工具完成 / 异常 Δ / 外部运动 / 周期性 / repair 后  │
│  回退检测 → repair(k) → VLA 条件重规划 → 下一工具             │
└─────────────────────────────────────────────────────────────┘
```

### 5.2 输入、输出与状态

- **输入**：4 路 RGB（2 帧足够算运动；`image_resize` 可设 320×240 以省带宽）、language、left/right_arm 关节、gripper、EE pose、lower_body、上一 chunk 的 `q_cmd`、Δ 历史（默认 8 帧）、当前工具/预算、checkpoint 状态向量（模型内部维护）。
- **输出**：按 `control_space="joint"` 输出 `action.left_arm`、`action.right_arm`、`action.left_gripper`、`action.right_gripper`、`action.pivot`，形状 `(T_a, ...)`；`meta.token` 一致。T_a 取 **4–6**（30 fps 下 133–200 ms），用于动态/接触响应；默认取 4，若动作平滑度或指令节奏需要可取 6。
- **状态隔离**：每个端口独立保存 `tool_state`、`prefetch_buffer`、`z_state`、`delta_hist`、`tracker_state`、`motion_memory`；`reset()` 一次清空。
- **控制频率假设**：按数据集 30 fps 设计；实际评测频率/deadline 未公开，上线前以 `run_server.py`/反馈校准。

### 5.3 工具调用接口（I-13.1）

**设计目标**：VLA 不在每帧重新决定整个任务，而是选择并参数化一个**有界、可执行、可验证**的工具；确定性执行器在 chunk 级别闭环反馈，大幅减少 VLA 调用次数，同时保留快速反应通道。

**输出 schema**（内部，不暴露给评测器）：

```
ToolCall = {
  "name": one_of(16 tools),
  "args": {...},              # 目标/轴/距离/角度/增益/预算，来源于当前观测
  "budget": {"steps": int, "time_s": float},
  "expected_post": [k,...]    # 期望推进/保持的 checkpoint 集合
  "fallback": tool_or_hold    # 失败/超时回退
  "confidence": float
}
```

- **参数提取/监督**：对 32k 演示，用动作轨迹的拐点（EE 速度变化）、夹爪开合、Δ 接触代理、物体位置变化分段；用离线 VLM 与公开 `score_steps` 对分段描述做对齐/归一化（**仅训练期用**），人工抽检。每段的首帧观测作为输入，目标输出为该段工具名 + 从该段未来轨迹抽取的相对参数（目标位姿、方向、距离、角度、宽度、时长）。推理时参数由 VLA 预测，缺失时用视觉闭环校正。
- **VLA 结构**：沿用 3–4B 基座候选（WALL-OSS-0.5 / DM0 / MolmoAct2，先本地测延迟与许可证）；在共享 encoder 上接：工具 token 头、参数回归头（Huber）、checkpoint 验证头（多标签 BCE）；保留 `servo` 作为通用参数化微调工具，降低工具集对未见对象的覆盖风险。
- **训练损失**（示意）：
  `L = CE(tool) + λ_p Huber(params) + λ_b BCE(z | verifier) + λ_c CE(expected_post) + λ_s ||δq_servo||²`
  可选把 I-12 的小残差增益冻结/门控，不在主线训练 RL。
- **为什么不是多模型**：没有第二个学习权重文件、没有外部 agent/VLM；工具名到执行器是固定字典映射；验证头是共享基座上的线性/MLP 头。

**16 个工具契约（固定库）**：

| 工具 | 参数 | Pre / Post | 执行器 | 失败回退 |
|---|---|---|---|---|
| `reach` | 目标区域/位姿、速度档 | 目标可见且在可达工作区 / EE 在容差内 | 阻尼 IK + 视觉伺服 | `hold` / 重定位 |
| `grasp` | 夹爪宽度、闭合档、抬起测试高度 | 已对准 / 夹爪闭合且微抬未滑脱 | 闭合 + 小抬升 + Δ/视觉验证 | `regrasp` |
| `transport` | 目标位姿/区域、clearance | 已夹持 / 物体到目标邻域 | Cartesian/joint 轨迹 + 避让高度 | `retreat` |
| `place` | 释放高度/宽度、容差 | 物体在支撑面上方 / 已释放且稳定 | 慢降 + 释放 + 视觉确认 | 重抓/重放 |
| `insert` | 插入轴、深度、柔顺档 | 已对准轴 / 深度/接触满足 | 沿轴推进 + Δ 卡阻监测 | 回退微调 / 重新对准 |
| `rotate` | 转轴、角度/力矩档 | 已夹持/啮合 / 角度达到或对象状态改变 | 关节/EE 绕轴 + 视觉伺服 | 反向释放 / 重新抓取 |
| `pull` | 轴方向、距离 | 已夹持 / 位移或拔出完成 | 沿轴拉动 + Δ 监测 | 重抓 / 分段拉 |
| `zip` | 曲线方向、速度 | 拉链头可见 / 拉链闭合或到限位 | 沿拉链轨迹跟随 + 视觉伺服 | `regrasp` / 分段 |
| `pour` | 倾斜角、时长、目标容器 | 瓶/容器在目标上方 / 内容物倒出 | 受控倾斜 + 视觉检查 | 重新对准 |
| `hold_stabilize` | 目标区域、刚度 | 另一臂可扶住 / 物体稳定 | 位置保持 + 柔顺 | 释放 / `retreat` |
| `handoff` | 目标臂、交接位姿 | 一侧夹持 / 另一侧夹持确认 | 双臂协调轨迹 | `regrasp` |
| `track_intercept` | 目标、方向、预判增益 | 移动目标在传送带 ROI / 抓取准备完成 | 视觉追踪 + 预测瞄准 + 夹取 | `wait_clear` / 放弃重试 |
| `yield` | 受威胁区域、等待预算 | 检测到外部运动/侵占 / 安全保持或等待清空 | 减速/刹停/微退 + 等待 | `hold` |
| `retreat` / `hold` | 安全位姿/保持时长 | 任意 / 进入安全姿态 | 限速逆运动/保持 | 无（保底） |
| `regrasp` | 目标、重试次数 | 抓持不稳 / 稳定夹持 | 张开 → 重定位 → 闭合 | `hold` / 上报 replan |
| `servo` | 目标增量/视觉区域、horizon | 通用微调 / 误差达标或预算耗尽 | 视觉伺服 + joint 限幅 | 交回 VLA 重规划 |

> `verify` 不是执行工具而是事件器/验证头的内部动作；`repair(k)` 是状态机给 VLA 的条件上下文（「checkpoint k 回退，请选择工具修复」），不是工程硬编码脚本。

### 5.4 可逆 checkpoint 状态机（I-13.2）

**定义**：任务 k 的公开得分点集合为 `c_1, ..., c_K`（K=2–5），从 `score_steps` 与演示分段对齐得到自然语言谓词（训练期可得；推理时只用 `observation.language` 与图像/本体，不读取任务 ID 或外部元数据）。令

`z_t = (z_{1,t}, ..., z_{K,t}) ∈ {0,1}^K`，`p_{k,t} = Verifierθ(obs_t, language, c_k)`。

**更新（滞回 + 事件触发）**：
- 如果之前 `z_{k}=0` 且 `p_{k,t} > θ_on` 连续 n_on 次（或工具完成且后置验证通过），置 `z_k=1`；
- 如果之前 `z_{k}=1` 且 `p_{k,t} < θ_off` 连续 n_off 次，置 `z_k=0` 并记录 `regression event`；`θ_off < θ_on` 防止抖动；
- 任何 `motion_event`（I-13.3）或 `Δ` 异常/夹爪滑移事件将状态标为 `dirty`，强制在恢复前调用验证，而不是直接沿用旧 `z`；
- 所有 `z_k=1` 后进入 `stability` 模式：继续周期性/事件触发验证（不是 frozen），直到 episode 结束；若发现回退，立即进入 repair。

**修复语义**：
- `repair(k)`：取最早/最低置信度的缺失 checkpoint `k`，把 `z` 与「redo checkpoint k」作为条件给 VLA，VLA 在当前真实观测上重新输出工具调用（局部重做）；只重做缺失段及必要前置，而不是无条件整任务从头来。
- 若当前工具仍在执行但已被外部运动打断：先 `yield` 暂停/微退；清空后 `verify`；若回退再 `repair`。
- 预算：每 checkpoint 最多重试 `M_retry`（默认 2）和全局修复预算；超过则退化为 `hold` + 基础 VLA 重规划，避免无限循环。
- **为什么不是硬编码**：不存储具体任务 ID → 动作表；谓词、参数由视觉/语言条件模型产生，干扰时机不可见也适用。

**训练数据**：
1. **时间顺序标签**：演示中 checkpoint k 从未完成到完成的分界帧（由分段 + 离线 VLM 对齐 score_steps 得到）；此前帧为负、此后为正，训练 `p_k`。
2. **抗伪相关增强**：随机 crop/颜色/背景变化、把臂位置与物体状态解耦（用带重采样的训练 batch），加入标题/得分点释义复述，迫使验证看目标状态而非机械臂姿态。
3. **合成回退**：
   - 段拼接：在已完成 k 后接上同一演示中 pre-checkpoint 帧序列（或反向播放可逆段：zip/unzip、open/close、fold/unfold、stack/unstack），标注 `z_k=0`，并把原段工具调用作为 `repair(k)` 的目标；
   - 仿真扰动：MuJoCo/Isaac G1 中随机时刻移动对象、闭合盖子、拉开拉链、拔起插头、移走锁、把传送带物体复位，生成回归样本与修复轨迹；
   - 小规模真机：按公开 human notes 模式，由操作者完成—撤销—再放置，采集少量校准视频用于阈值和验证头微调（不进测试泄漏）。
4. **验证头触发频率**：不是每 chunk 跑大 VLA；由便宜事件器触发：工具结束、Δ 异常、外部运动结束、每 N 个 chunk 的周期性检查。其余时间复用上次 `z`，避免验证头成为新的延迟瓶颈。

### 5.5 运动感知安全门控（I-13.3）

**只用 RGB + 本体，无深度图、无新传感器。**

1. **自运动补偿**：
   - 头部相机固定于躯干，腕相机随臂动；优先使用头部双目/单目固定视角。
   - 若可取得（离线标定）相机-机器人投影/关节到图像映射，则用当前 `q_cmd`、上一 `q_obs` 预测机器人自身在图像中的运动流 `F̂_robot`；观测流 `F_t` 减去 `F̂` 得外部残差流 `F_ext = F_t − F̂_robot`。
   - 无法标定时，降级为腕相机近场 + 头部固定 ROI 的帧差/颜色/边缘运动，只在高置信度触发；宁可不误停，但也不宣称完整安全保证。
2. **风险分**：
   `r_t = Σ_{p∈ROI} 1[||F_ext(p)|| > τ_m] · w_prox(p, gripper/target) · w_close(p)`
   其中 `w_prox` 随像素/区域到末端执行器及当前目标的距离衰减，`w_close` 用向夹爪方向的闭合速度/方向加权。高阈值 `θ_hi` 触发 `yield`，中阈值 `θ_mid` 降低工具速度档（0.5×）。
3. **抢占动作**：
   - `yield` 在当前 `get_action` 内立即把 `q_cmd` 拉向当前/安全姿态，限制每步关节变化与速度，停止夹爪闭合，保留夹持；
   - 可携带微退（沿工具撤离方向 2–5 cm）但必须遵守限位/速度限制；
   - 不依赖预测未来轨迹，只做当前帧风险的快速反应；对 1–2 个 chunk（33–133 ms 级）内响应的假设在真机实测。
4. **恢复**：
   - `wait_clear` 观察外部运动消失连续 `N_clear` 帧且风险低于 `θ_lo`；
   - 清空后**不直接继续原工具**：强制 `verify`；若对象被移位/进度回退则 `repair`，否则用 VLA 重新确认当前工具或续跑；
   - 超时则回到 `hold` + 重新规划；记录 `yield` 精确率（事后人工/自动标注）以调阈值。
5. **边界**：该模块是工程安全层，不是形式化 CBF/全状态碰撞保证；对遮挡、快速动作可能漏报，需在真机低速环境校准，且优先保证不发出异常/超限动作。

### 5.6 移动目标截获（I-13.4）

- **目标初始化**：VLA 工具输出目标区域/注意力位置（或 `servo` 目标区域）；在 ConveyorSorting 中也可由传送带 ROI + 目标类别提示启动。确定性 tracker 在预测邻域内用颜色直方图/模板匹配/稀疏光流维持跟踪。
- **速度估计**：对目标中心轨迹做滑动窗口鲁棒拟合（EMA/Kalman 常速度模型；可估计短窗加速度），输出 `x̂_t, v̂_t`；若观测不稳定或目标被手遮挡，标记 `lost`，不盲目假设速度。
- **延迟前馈**：按当前循环测得延迟 `L = τ_vla_fresh + τ_chunk + τ_servo`，瞄准 `x_aim = x̂_t + v̂_t · L`（可选加 0.5 a L² 小项）；工具运行时每个 chunk 用最新观测重估并重瞄。`L` 过大时自动增大提前量并降低速度档，超预算则放弃并等待下一循环。
- **抓取时机**：当预测目标进入夹爪闭合可行域 + 闭合时间 `t_close` 时，提前闭合；夹爪闭合后立即验证抓持（Δ/视觉微抬），失败则 `regrasp` 或等下一物品。
- **与门控的分工**：传送带 ROI 内、目标类别匹配的运动视为正常目标运动；其他进入工作区的运动（人手/异物）按 I-13.3 优先 `yield`。目标与人的运动难区分时宁可 `yield` 并由验证重进。
- **频率诚实声明**：无高速相机（30 fps，PEACH 为 250–500 fps 级）；本模块靠低延迟 chunk + 显式运动估计 + 前馈补偿，预期改善中低速传送带，具体速度上限以真机测量为准，不照搬 PEACH 86.9% 数字。

### 5.7 joint 执行与 Δ 接触代理（保留 I-12 成果）

- **控制空间**：`joint`。工具运行时将目标位姿/轴/轨迹转为关节指令；当 fallback `servo` 时输出小范围关节增量。
- **Δ 定义**：`Δ_t = q_cmd(t−1) − q_obs(t)`；接触/卡阻/插拔/旋转时 `||Δ_t||` 或投影到轴方向的分量异常升高。执行层使用：
  - 柔顺调制：`q_cmd = q* − α_s Δ`（按工具/阶段设置，如插入/旋转 0.3–0.5，自由段 0）；
  - 卡阻/失败检测：Δ 超阈值持续 n 帧 → 回退/重对准/换工具；
  - 动作限幅：关节限位、速度/加速度限制、低通/最小 jerk 平滑，动作输出前形状/dtype/NaN 检查。
- **不恢复力觉/声学**：无传感器数据，Δ 仅是代理，可能受跟踪滞后/摩擦影响；用自由段基线校准与视觉交叉验证。
- **铰接轴**：`rotate/pull/insert/zip` 工具可使用演示/视觉估计的轴/方向 + 沿轴视觉伺服；不依赖外部重型模型。

### 5.8 分层异步执行与延迟（I-13.5）

- **调用结构**：VLA 只在以下时刻计算新工具/验证：初始化、工具完成、预算耗尽、验证回退、外部运动结束或显式 replan。两次 VLA 之间的每个 `get_action` 只跑确定性工具运行时（毫秒级）与轻量监测。
- **工具调用预取**：当前工具执行到中后段、未发现扰动时，后台用同一 checkpoint 以最新可用 obs 预测下一工具与参数；保存 `(call, obs_timestamp, state_signature, expiry)`。`state_signature` 包含关键可见对象/EE/Δ 的量测或鲁棒哈希；切换前若到期、外部运动触发或签名不一致，丢弃预取并走同步 `hold/replan`。无后台条件时同步计算，不阻塞正确性。
- **Chunk 与延迟目标**：T_a=4（或 6）；内部目标：工具循环 `p95 ≤ 60 ms`，若官方 deadline D 明确则整体 `p95 < 0.6D`；前台不因预取未就绪而输出过期动作；预取过期使用率必须为 0（评测审计）。
- **端口隔离**：N 端口共享模型权重，但 `tool_state`、`prefetch_buffer`、`z_state`、`delta_hist`、`tracker_state`、`motion_memory` 全部分按键（port id）隔离；`reset()` 仅清本端口。预热模型/CUDA/IK；批处理谨慎使用，避免 N 端口相互等待。
- **监控**：p50/p95/p99、工具调用延迟、预取命中/丢弃率、yield 触发率、验证触发/回退/重试次数、动作 jerk/限幅命中。

### 5.9 合规设计

- **单策略类、单 checkpoint**：VLA 基座、工具头、验证头在同一个模型权重集合；无按任务切换权重、无多 VLA expert、无 skill-MoE。
- **确定性代码而非第二策略**：IK、视觉伺服、限位、Δ 检测、固定工具执行器、运动检测器、安全限幅均是固定算法/规则后处理，不加载学习权重、不调用外部服务。
- **无外部/云端/代码生成**：推理不访问网络、不调用 LLM/VLM/外部 agent、不动态生成代码；离线标注 VLM 不进提交包。
- **只用官方观测**：4 路 RGB + 本体 + language；不假设深度/力觉/音频/触觉；不使用未授权数据/答案。
- **reset 隔离**：清空所有 buffer、进度状态、预取和 tracker，无跨 episode 泄漏。
- **不硬编码评测**：不以任务 ID 查表输出动作；公开得分点只作离线训练监督与释义增强；推理谓词来自模型与观测。
- **输出合法性**：joint 模式对应键与形状正确；token 在 metadata 与每次 `meta.token` 一致；动作有界、连续、无离群。
- **交互质量**：README 明确会查看延迟及统计规律；保持延迟稳定、动作平滑，避免为追求响应而发离散跳变。

## 6. 伪代码

### 6.1 策略类与主循环

```python
class TACOPolicy:
    def __init__(self):
        self.model = load_single_checkpoint("taco_vla")   # VLA + tool head + verifier
        self.tools = FixedToolRuntime(ik, servo, safety_limits, delta_proxy)
        self.reset()

    @property
    def metadata(self):
        return {
            "control_space": "joint",
            "obs_delta_indices": {
                "observation.images.cam_left_high": [-1, 0],
                "observation.images.cam_right_high": [-1, 0],
                "observation.images.cam_left_wrist": [-1, 0],
                "observation.images.cam_right_wrist": [-1, 0],
                "observation.state.left_arm": [-1, 0],
                "observation.state.right_arm": [-1, 0],
                "observation.state.left_gripper": [-1, 0],
                "observation.state.right_gripper": [-1, 0],
                "observation.state.left_ee_pose_gripper_base": [-1, 0],
                "observation.state.right_ee_pose_gripper_base": [-1, 0],
                "observation.language": [0],
            },
            "image_resize": {k: [240, 320] for k in IMAGE_KEYS},
            "action_chunk_size": 4,
            "token": TOKEN,
        }

    def reset(self):
        self.delta_hist = deque(maxlen=8)
        self.tool_state = None
        self.z_state = None          # [K]
        self.z_conf = None
        self.prefetch = None
        self.tracker = None
        self.motion_memory = None
        self.last_cmd = None

    def get_action(self, obs):
        now = monotonic()
        feat = self.model.encode_light(obs) if NEED_VERIFY else None
        # 1) cheap event detection (CPU): motion, delta, tool completion/budget
        events = detect_events(obs, self.tool_state, self.last_cmd,
                              self.delta_hist, self.motion_memory)
        # 2) safety preemption has priority
        if events.external_motion_risk > HI:
            self.tool_state = start_tool("yield", obs, self.tool_state)
            self.prefetch = None
        # 3) event-triggered verification
        if need_verify(events, self.tool_state):
            p = self.model.verify(obs, self.z_state)     # same checkpoint
            self.z_state, regressed = update_hysteresis(self.z_state, p)
            if regressed or events.disturbance:
                self.tool_state = plan_tool(
                    self.model, obs, context=("repair", regressed))
                self.prefetch = None
        # 4) tool boundary: consume prefetch if valid, else synchronous
        if tool_finished_or_exhausted(self.tool_state):
            if self.prefetch and prefetch_valid(self.prefetch, obs, events):
                self.tool_state = start_tool(self.prefetch.call, obs)
            else:
                call = self.model.tool_call(obs, self.z_state, self.tool_state)
                self.tool_state = start_tool(call, obs)
            self.prefetch = None
        # 5) fast deterministic closed-loop executor -> joint chunk
        q_chunk, gripper, pivot = self.tools.step(self.tool_state, obs)
        q_chunk = smooth_and_clamp(q_chunk, self.last_cmd, limits)
        self.last_cmd = q_chunk[-1]
        # 6) launch prefetch after stable progress (optional background)
        maybe_prefetch(self.model, obs, self.tool_state, self.prefetch)
        return build_action(q_chunk, gripper, pivot, T_a=4)
```

### 6.2 事件、状态机与修复

```python
def on_event(events, state, z, conf):
    if events.motion_risk > HI:
        state.tool = "yield"
        state.mode = "WAIT_CLEAR"
    elif events.delta_spike or events.grasp_slip:
        state.mode = "VERIFY"
    elif events.tool_done or events.tool_budget_over:
        state.mode = "VERIFY"

    if state.mode == "WAIT_CLEAR":
        if events.clear_frames >= N_CLEAR:
            state.mode = "VERIFY"          # never resume blindly
    if state.mode == "VERIFY" or events.periodic:
        p = verifier(out, z)
        z_new, reg = hysteresis_update(z, p)
        if reg:
            state.mode = "REPAIR"
            state.repair_target = reg
        else:
            state.mode = "RUN"
    if state.mode == "REPAIR":
        if retry_count[repair_target] <= M_RETRY:
            state.tool = vla_tool_call(obs, z, context=f"repair {repair_target}")
            retry_count[repair_target] += 1
        else:
            state.mode = "FALLBACK_HOLD"
```

### 6.3 运动门控与截获

```python
def motion_guard(obs_t, obs_prev, q_cmd, q_obs, calib):
    flow = optical_flow(obs_prev.images, obs_t.images)
    pred_flow = predict_robot_flow(q_cmd, q_obs, calib)   # optional calibration
    ext_flow = flow - pred_flow if pred_flow is not None else flow_roi_fallback(flow)
    moving = moving_mask(ext_flow, threshold=tau_m)
    risk = sum(prox_weight(p, ee_2d, target_2d) * closing_weight(ext_flow[p])
               for p in moving)
    return risk, moving

def track_intercept(obs_t, target_hint, tracker, latency_L):
    tracker.update(obs_t, target_hint)
    x_hat, v_hat = tracker.estimate_velocity()
    x_aim = x_hat + v_hat * latency_L            # lead compensation
    return x_aim, tracker.confidence
```

### 6.4 训练目标（示意）

```python
# 工具调用 SFT + 验证多任务
loss = CE(tool_logits, tool_label)
loss += lam_p * Huber(pred_params, demo_params)
loss += lam_c * BCE(expected_post, demo_checkpoint_next)
loss += lam_v * BCE(verifier_logits, checkpoint_labels)
loss += lam_s * MSE(servo_head, demo_joint_delta)   # optional regularizer

# 验证器合成回退：正=完成后状态，负=回退/移动后状态 + 时序早帧
# 修复样本：输入回退状态 + "redo checkpoint k" -> 原段工具调用
```

## 7. 关键数学

### 7.1 可逆进度状态机

```
p_{k,t} = σ(Verifierθ(obs_t, language, c_k))
z_{k,t} = 1[ z_{k,t-1}=0 ∧ p_{k,t}>θ_on 连续 n_on ]
        ∨ 1[ z_{k,t-1}=1 ∧ p_{k,t}≥θ_off ]
regression_t = { k | z_{k,t-1}=1 ∧ p_{k,t}<θ_off 连续 n_off } ∪ {k | motion_event ∧ verify(p_k<θ_off)}
repair: k* = argmin_{k ∈ regression} k_valid ; a ~ πθ(· | obs, language, z, "repair k*")
stable = ∧_k z_{k,t}=1 连续 H 帧 ∧ 无未处理扰动
```

### 7.2 Δ 接触代理与柔顺

```
Δ_t = q_cmd(t−1) − q_obs(t) ≈ −K⁻¹ τ_ext   （准静态关节阻抗，含滞后/摩擦，需基线校准）
c_t = 1[ ||Δ_t − Δ_free||_W > θ_tool ]
q_cmd = q* − α_s Δ_t,  α_s = 0（自由）… 0.3–0.5（insert/rotate/zip）
```

### 7.3 运动风险与截获

```
F_ext = F_t − F̂_robot(q_cmd, q_obs)            （标定可用时）
r_t = Σ_p M_t(p) · exp(−d(p, ee)/σ_p) · max(0, v_close(p))
yield  if r_t > θ_hi；减速 if r_t > θ_mid
x_aim = x̂_t + v̂_t · L_eff,  L_eff = τ_vla + τ_chunk + τ_servo
x̂_{t+1} = x̂_t + v̂_t Δt + K_t (z_t − x̂_t)   （常速度 Kalman/EMA）
```

### 7.4 延迟与预取有效性

```
valid(prefetch) = age < TTL ∧ signature(obs_at_prefetch) ≈ signature(obs_now)
                  ∧ motion_risk < θ_mid ∧ z_state 未回退
stale_use_rate = 0（硬约束）
tool_loop_p95 ≤ 60 ms（内部目标）；整体 p95 服从官方 D 约束
```

## 8. 实验设计

### 8.1 数据与分组

- **训练**：32k 官方演示（先 8–12 任务子集快速迭代，再全量）；离线使用公开 `score_steps` 与任务语言构造 checkpoint 标签；离线 VLM 只做训练期分段/释义标注。
- **留出集**：每任务留出 episodes；工具头另做留出 4 个任务的组合泛化测试；验证头留出未见对象/背景段（由官方泛化变体与增强模拟）。
- **扰动集**：按公开 human notes 模式构造/采集——(a) 完成后撤销（拔插头、拉开拉链、翻开毛巾、拿走锁、拧回瓶盖）；(b) 抓前/过程中移动对象；(c) 传送带目标复位；(d) 人手进入工作区。
- **评测子集**：全 32 任务、接触密集（Unlock/Plug/Zip/Syringe/Pour/RemoveNote 等）、长程（FoldTowel/PackBag/Bookshelf/ClearPlates 等）、人为干扰、动态传送带。

### 8.2 基线与消融

| 编号 | 配置 | 目的 |
|---|---|---|
| A0 | 单体 VLA（`T_a=8`） | 继承基座基线 |
| A1 | 单体 VLA（`T_a=4`） | 延迟/响应消融 |
| A2 | + 内部工具调用（I-13.1，无修复/门控） | 工具接口增益 |
| A3 | + 可逆验证/修复（I-13.2） | 抗干扰核心增益 |
| A4 | + 运动门控 yield（I-13.3） | 安全/恢复增益 |
| A5 | + 追踪截获（I-13.4） | 传送带专项 |
| A6 | full + 异步预取（I-13.5） | 延迟/吞吐 |
| 消融 | 无 Δ、无双语/多帧、无离线段、同步 vs 预取、wrist-only vs 头+腕、不同 T_a | 拆因 |

### 8.3 指标

- **主指标**：官方成功率、步骤分。
- **过程指标**：工具 top-1/参数误差；checkpoint 验证 AUROC/F1、回退检测召回/误报；修复成功率、每任务重试次数；yield 精确率/召回/响应延迟；传送带抓取成功率与 aim error；动作 jerk/限幅命中/NaN；p50/p95/p99 延迟；工具循环延迟；预取过期使用率；超时率。
- **统计**：每任务 ≥20 episodes（真机可用则更多）；≥3 seeds/多种子；bootstrap 95% CI；配对比较；报告逐任务与子集，不只均值。

### 8.4 门控（预注册）

| 门 | 阶段 | 通过条件 | 不通过处理 |
|---|---|---|---|
| G0 | Phase 0 离线 | 分段覆盖率 ≥95%；工具标签抽检 ≥90%；验证头 AUROC ≥0.90；合成回归召回 ≥0.80；正常演示误触发 ≤2% | 工具集缩为 6 粗工具；保留验证/修复；重做标签审计 |
| G1 | Phase 1 离线/回放 | 下一工具 top-1 ≥85%；同基座回放成功率 ≥+2 pp；工具循环 p95 ≤60 ms | 工具头退化为「粗工具 + 基础 VLA chunk」混合；继续只上验证/修复 |
| G2 | Phase 2 仿真+小真机 | 回归场景修复 +5 pp；正常步误 yield ≤2%；传送带初测优于同基座；无超限/NaN/过期使用 | 关闭 yield 只保留 Δ 限速/验证；传送带退回基础 VLA；保留修复 |
| G3 | Phase 3 官方真机 | 成功率相对同基座 ≥+2 pp；步骤分 ≥+4；无异常动作/超时 | 按 I-13.4 → I-13.3 → I-13.1 顺序撤回；保留 I-13.2 |

### 8.5 时间线

| 周 | 工作 | 产出 |
|---|---|---|
| 1 | 数据审计、工具分段、checkpoint 谓词、验证头 | G0 报告 |
| 2 | 基座 VLA + 工具头/验证头 SFT、离线回放、消融 | G1 报告 |
| 3 | 仿真回归/传送带、门控阈值、小真机扰动、服务器延迟测试 | G2 报告 |
| 4 | 4 任务真机通道、修复/yield 调参 | 真机初报 |
| 5–7 | 32 任务全量、预取/端口隔离、稳定性 | 全量结果 |
| 8 | 失败分析、合规材料、最终消融 | 提交报告 |

## 9. 资源与算力

- **数据**：32k episodes / 169 h；4 路 480×640 AV1；迭代用 8–12 任务子集（约 1/3），全量微调再上 32 任务；缓存工具分段、checkpoint 标签与验证标签。
- **训练**：
  - 3–4B VLA SFT（LoRA/部分微调）：8×A100/H100，2–4 天；
  - 验证头 + 参数头联合微调：1–2×A100，1 天；
  - 离线 VLM 标注/释义：1×GPU 或 CPU，1–2 天（仅训练期）；
  - 可选：仿真回归扰动生成与验证：8×A100，1–2 天（非主线 RL）；
  - 蒸馏/残差（可选，门 1 后）：1×A100，1 天。
- **推理**：3–4B bf16 约 7–9 GB 权重（视基座）；单卡 L40S/A10G 可服务多端口，共享权重 + 端口隔离；图像 resize 320×240、T_a=4；确定性工具在 CPU 运行，增加开销很小。
- **工程**：AV1 解码 CPU 开销、预取线程/队列、端口状态容器、延迟与动作日志、真机低速扰动台架。

## 10. 风险与缓解

| ID | 风险 | 影响 | 缓解 |
|---|---|---|---|
| R24 | 自动分段/工具标签噪声 | 工具头学错、参数失配 | 规则事件 + 离线 VLM 对齐 + 人工抽检；工具集可缩为 6 粗工具；保留 `servo` |
| R25 | 未见物体/遮挡使工具参数错 | 抓偏/插偏 | 工具内视觉伺服闭环；验证/Δ 异常触发 replan；不依赖单次开环参数 |
| R26 | 验证误报/回退反复重做 | 时间超时、步骤分下降 | 滞回阈值 + 连续帧确认 + 每 checkpoint 重试预算 + 全局预算；超限回退基础 VLA/安全保持 |
| R27 | 验证漏报已回退状态 | 任务收尾失败 | 持续 stability 验证 + 外部运动/delta 事件强制验证 + 真机扰动校准 |
| R28 | 运动门控被机器人自身运动误触发 | 频繁停顿、时间损失 | 自运动补偿/ROI 限制/滞回；门 2 测 yield 精确率；可关闭 yield 仅保留限速与验证 |
| R29 | 人手遮挡/快速动作漏检 | 安全风险与对象移位 | 保守降速、腕相机近场、清空后强制 verify；不宣称完整安全保证 |
| R30 | 异步预取过期/竞态 | 错动作、延迟抖动 | 状态签名 + TTL + 外部运动取消；过期使用率审计为 0；支持同步降级；端口独立状态 |
| R31 | 合规解释：工具库/验证头被视作第二策略 | 提交被拒/需返工 | 单 checkpoint、所有学习头共享权重；工具/检测为固定代码；无外部模型/代码生成；可逐级回退 |
| R32 | 30 fps 与无深度限制动态能力 | 高速目标失败 | 只承诺中低速/工程改善；延迟前馈 + 多帧估计；门 2 测真机上限，不硬抄 PEACH 数值 |
| R33 | 真机时间/预算不足 | 无法完成全量消融 | 先 P0 离线 + 4 任务真机门控；32 任务用子集与分层评估，保留可复现记录 |

## 11. 合规性检查清单

- [ ] 一个策略类、一个 checkpoint；VLA、工具头、验证头共享同一权重；无任务级切换、无多 VLA expert、无 skill-MoE。
- [ ] 工具执行器、IK、视觉伺服、Δ 检测、运动门控为固定确定性代码，不加载学习策略、不调用外部模型/网络/云、不做代码生成。
- [ ] 离线 VLM 仅用于训练标注，推理提交包不包含/不调用外部 LLM/VLM。
- [ ] 只用官方观测：4 路 RGB + 本体 + language；无音频/力觉/深度/触觉假设，无新传感器。
- [ ] `reset()` 清空工具、验证、追踪、预取、运动记忆与 Δ 历史。
- [ ] 输出 joint 模式对应键、形状 `(T_a, ...)`、dtype、`meta.token`；动作满足限位/速度/平滑；无 NaN/离群。
- [ ] 不使用任务 ID 硬编码动作/答案；不针对隐藏评分做特判；公开任务内容只作为语言/离线训练监督与通用谓词模板。
- [ ] 端口状态隔离；共享后端时并发安全；p95/p99 延迟与动作规律有监控记录。
- [ ] 记录配置、种子、数据划分、消融与失败案例，可按要求提供模型卡/数据说明。

## 12. 来源（检索日期 2026-12-19）

**沿用第 1–5 轮来源 [S1]–[S60]**；其中 [S2] 为官方 Feishu 手册（正文客户端渲染，未能读取）：中文 https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh ；英文 https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh 。

| 编号 | 来源 | 用途 | 检索日期 |
|---|---|---|---|
| [S61] | https://unibot.unitree.com/challenges.html | 32 任务、32,000 episodes、169 h；任务 slug 列表与 `tasks_v2/` 路径；提交流程 | 2026-12-19 |
| [S62] | https://unibot.unitree.com/leaderboard_data.json | Top 8 成功率/步骤分、逐任务指标 | 2026-12-19 |
| [S63] | https://unibot.unitree.com/tasks_v2/plug_charger/info.json ; https://unibot.unitree.com/tasks_v2/zip_up/info.json ; https://unibot.unitree.com/tasks_v2/sort_food_conveyor/info.json ; https://unibot.unitree.com/tasks_v2/open_pill_bottle/info.json ; https://unibot.unitree.com/tasks_v2/unlock/info.json ; https://unibot.unitree.com/tasks_v2/fold_towel/info.json | 公开任务说明、得分点、score_steps、human_1/human_4 notes；其余任务同模式 `tasks_v2/<slug>/info.json` | 2026-12-19 |
| [S64] | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugCharger/raw/main/meta/info.json | 1022 episodes / 463,451 frames / 30 fps / 4×480×640 / AV1 / `has_audio:false` | 2026-12-19 |
| [S65] | https://github.com/unitreerobotics/unibot_submission | policy 接口、metadata、观测/动作目录、chunk 执行语义、N 端口与状态隔离、延迟/动作规律记录 | 2026-12-19 |
| [S66] | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset | 32 任务数据集集合 | 2026-12-19 |
| [S67] | https://arxiv.org/abs/2609.22462 | VLPSA：VLA 安全过滤；SafeLIBERO 23.1%→91.2%；Franka 动态障碍/人干扰 | 2026-12-19 |
| [S68] | https://arxiv.org/abs/2612.05027 | PEACH：运动特征 + 高速视觉 + ~100 Hz action expert；传送带 0.1–1.8 m/s 仿真结果 | 2026-12-19 |
| [S69] | https://arxiv.org/abs/2612.25945 | LIBERO-Belt：移动世界 VLA 基准；延迟入仿真；多帧输入与 πΔ +13.7 分；真机传送带 | 2026-12-19 |
| [S70] | https://arxiv.org/abs/2612.22178 | Skill4Harness/Emerge-Harness：多技能专属 VLA expert + 主 agent 调用 | 2026-12-19 |
| [S71] | https://arxiv.org/abs/2605.13119 | VLAs-as-Tools：高 VLM agent + VLA 工具族；+8.9 pp、真机 16.7%→58.3% | 2026-12-19 |
| [S72] | https://arxiv.org/abs/2609.39018 | URAI：前沿 agents 写/调/演化机器人工具；18%→53% | 2026-12-19 |

**来源局限**：[S67–S72] 仅核对 arXiv 摘要/元信息，未复现实验；[S70–S72] 均依赖多模型/外部 agent，不能直接在本赛提交中使用，只作为工具接口机制证据。所有数字以原论文版本为准。

## 13. 未核验 / 需跟进

- 官方 Feishu 规则手册正文不可读 [S2]：单模型定义、是否允许内部工具层/异步线程/验证辅助头、评测 deadline 与 chunk 时序均需官方确认。
- 公开 `human_1_note/human_4_note` 只是对干扰的描述，没有对应视频/轨迹；合成回归（段拼接、仿真、少量真人）与真实测试分布可能有差距。
- 官方未给出独立「动态避障」分数或碰撞惩罚；模块目标是人干扰恢复与传送带成功，不假设额外评分。
- `get_action` 的实际调用频率、是否允许后台预取线程、共享后端并发策略，需通过 `example/run_server.py` + 官方反馈验证；若禁止异步，保留同步版本。
- 未在本轮全量重读 32 个 `info.json`；已抽查 6 个代表任务，页面脚本确认 32 个 slug 与路径；后续应在 Phase 0 离线全量抓取/核对。
- 3–4B 基座候选的参数量、许可证、实际 p95 延迟需本地实测后选定。

## 14. 本轮最值得押注

**把工具调用内化进单个 VLA checkpoint，并用可逆 checkpoint 验证/修复状态机接住「完成后撤销」的人为干扰：慢 VLA 只在边界决策、确定性工具 30 Hz 闭环执行，回退时只重做缺失段——这是不新增传感器、不违反单模型约束下，最可能把榜首 29.7% / 39.0 步骤分转化为成功率突破 32–35% 的杠杆。**
<!-- ARTIFACT:END -->

