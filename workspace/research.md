<!-- IDEA:START -->
# 想法区 · U58（灵感词：多语言支持 / 嵌入式系统 / UniBot世界挑战赛）

> 灵感驱动研究循环 · 本轮（2026-12-17）· 模拟人类研究者思考过程 · 承接 U57 · 赛事锚定：UniBot-V1 世界挑战赛（宇树科技，任务集 DAPTO 2）

## 先核查，后推进（本轮检索 2026-12-17；完整证据表见产物区 §0）

- **榜单复核**：直抓 leaderboard/runs 仍是「Coming Soon」动态渲染占位；Bing/DDG 检索无新快照。维持 U57 的 8 行快照（榜首 MolmoAct/DexHacker 29.7% / 39.0；前 8 平均 25.2% / 33.8；失败集平均仍有 13–15 分）作为工作证据，待登录复核。
- **本轮最大新证据（S22）：官方指令形态。** 直接拉取 8 个任务的 `meta/tasks.parquet` 与 episodes 元数据：每任务恰 1 行任务字符串 = **5 条英文改述用 @ 拼接**（total_tasks=1；每 episode 的 tasks 字段引用完整拼接串）。且多条指令显式含**阶段动词对**：PlugCharger「Position the power strip properly and plug the plug into the first socket」、PickOutBatteries「Pick out the batteries … and place them into the green box」、PourOutMedicine「Unscrew the bottle cap and pour …」、ConveyorSorting「Pick up … and sort … by category」；ColorArrangement/ArrangePlates 带顺序约束（red, green, yellow / right to left）——**官方把任务分解写进了指令**。
- 推论 1：评测 `language` 字段可能是拼接串、单条改述、甚至中文（赛事中文社区主导，未核实）——**训练-评测语言分布不确定**，E0 必须用不计分调试模式实测。
- 推论 2：指令的动词序列/槽位是**免费的官方意图证据**：可自动解析阶段数与对象/容器/顺序槽位，作为 I569 步骤锚图与官方 Scoring Steps 对齐的第二证据源（缓解 R594），也是 I573 偏移监测的参照系（未见物品时指令槽位先变）。
- 推论 3：同义改述鲁棒性已被官方覆盖（每任务 5 条），纯改述增强边际价值低；真正的缺口是「形态归一 + 多语种防御 + 结构化槽位利用」。
- **接口复核（S5）**：README 全文再核实。新增注意：`image_resize` 由我方在 metadata 声明、评测端发送前缩放 → **分辨率是免费的带宽/算力杠杆**（原生 480×640×3 ×4 相机 ≈3.7MB/步 numpy；声明 240×320 后 ≈0.92MB/步；模型输入通常 224²）。
- **文献锚**：InstructVLA（ICLR 2026，VLA 微调灾难性遗忘语言能力，需指令微调保护）、RationalVLA（RAMA 基准：缺陷/未见指令下拒绝与恢复）、SmolVLA（异步推理栈、CPU 部署）、VLA-Cache（NeurIPS 2025，training-free 静态视觉 token 缓存）——支撑本轮两个新创新点。

## 直觉驱动（从 U57 学到的，以及本轮转向）

U57 的 SCOPE 主轴（步骤锚规划-接触验证-得分预算-软截断）经本轮核查无推翻理由，继续为主线。两个灵感词揭示了两个此前被低估的杠杆：

1. **语言不是「条件输入」，是「官方意图的结构化描述」**：5 改述 + 阶段动词对意味着官方已把每个任务的分解逻辑写进语言。头部方案把它当 trigger 直接塞进骨干；把解析、路由、对齐做成一等公民，等于免费拿到一份「软 rubric」——这正是 U57 最大风险 R594（评分点错位）的第二个缓解手段。
2. **嵌入式思维 = 把 §6 审计从约束变成设计输入**：固定 T_a + 整块执行下，推理延迟直接决定块间空隙——延迟不只是审计指标，还是**控制连续性问题**（块边界停顿 → 轨迹断续，MolmoAct2 自曝同类抖动）。分辨率降载、量化、token 缓存、延迟补偿、降级链是一组低成本确定性收益，比再涨 1pp 成功率更稳。

本轮**不推倒重来**：I561–I575 全部保留（定义 196–203 继续有效）；从 I569/I574 中抽出「指令对齐/语言增强」子项升级为独立创新点 **I576**；从 I568 工程卫生中把「分级调度、延迟补偿、token 复用、分辨率降载」升级为 **I577**（纯 serving 卫生仍留工程项）；E0 新增语言字段实测与延迟基线两项。

## 三个灵感词的修正路径

**1. 多语言支持 → 指令接地与语言先验（I576）**：语言规范化器（@ 拆分 / 单条 / 翻译统一归一）→ 槽位解析（动词序列、对象、容器、顺序约束、目标位置；离线小 LLM 或词表规则）→ 任务路由（槽位原型匹配 32 任务，低置信走视觉路由 + 保守模式）→ 指令-图对齐（指令动词阶段数 vs 示范聚类阶段数交叉验证 G_τ 权重）→ 训练语言采样（单改述/拼接串/翻译/槽位反序列化混采，防御形态与语种变化）→ 语言路径保护（LoRA 冻结语言侧 + 语言 loss 混训防遗忘）。episode 内 language 不变 → **首步解析一次、全程缓存，在线成本 O(1)**。

**2. 嵌入式系统 → 分级推理栈（I577）**：D0 CPU <1ms（残差/安全尾/park/率限/外推）；D1 量化小模型 <50ms（验证器/嵌入/人手检测/语言缓存）；D2 VLA（预算 = T_a·Δt·安全系数 − D0 − D1 − 传输；VLA-Cache 式背景 token 复用 + image_resize 降载 + 共享后端批处理）。另加两个确定性收益点：**延迟补偿**（块首动作从外推后的真实状态出发，修正 obs→执行间的系统延迟）与**弹性降级链**（D2 超时 → hold 块 → D0 保持，降级块从上块末动作平滑出发）；可选延迟垫片（p99 拉齐 p50，牺牲均值换低波动，A/B 定夺）。

**3. UniBot世界挑战赛 → 赛事锚定更新**：榜单无变化；DAPTO 2 任务集名称确认（媒体报道 S27）；32 任务名全集与每任务 969–1533 episodes 核实（HF collection）；head_stereo_left/right ↔ cam_left_high/right_high 映射再确认；E0 新增「language 字段形态实测」「chunk 间空隙与端到端延迟基线」两项。

## 问题归纳（1–9 承 U57 有效，本轮新增 10–12）

10. **语言条件分布不确定**：官方数据 language=5 改述拼接串；评测可能发单条/拼接/中文。只按拼接串训练会在单条评测下分布外，反之亦然。
11. **语言能力在 VLA 微调中灾难性遗忘**（InstructVLA 证据）：语言路由/槽位解析不能依赖被微调骨干的自由生成，需外置轻量解析器 + 语言路径保护。
12. **推理延迟同时是审计与控制问题**：固定 T_a 下块间空隙 ∝ 推理延迟，影响轨迹连续性；§6 还会公示延迟波动。头部方案无一显式处理块间停顿（MolmoAct2 自曝批间抖动）。

## 解法构想（一行版；完整清单见产物区 §3）

I561 轴对齐增强 · I562 残差接触证据 · I569 步骤锚图 · I570 接触感知进度验证器 · I571 目标条件化 VLA · I572 得分预算规划器 · I573 五轴偏移监测 · I574 回顾重标注数据引擎 · I575 软截断安全尾 · **I576 语言接地路由器（新）** · **I577 分级推理栈（新）** · 工程卫生：I567 平滑限速 / I568 N 端口 serving。

## 修剪清单（显式冻结/合并映射）

- **保留**：I561–I575（SCOPE 主轴不动）。
- **抽出升级**：I569 的「指令对齐子项」+ I574 的「语言增强子项」→ I576；I568 的「分级调度/降级/延迟补偿/token 复用」→ I577（I568 剩余为纯 serving 卫生项）。
- **冻结不变**：U47–U55 全部信任机器继续冻结。
- **新增**：I576、I577；E0 扩两项；实验 E8/E9；风险 R608–R611。

## 最值得押注（一句话）

**SCOPE 主轴（I569+I570+I572+I575）不变，本轮增量押注 I576「语言槽位-步骤图对齐」**：官方已把任务分解写进指令（5 改述 + 阶段动词对），用一次 episode 级解析把它变成软 rubric、路由证据与偏移参照——零真机成本、纯离线管线，同时缓解 R594（评分点错位）与 R608（评测语言形态不确定）两个高概率风险。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 58. 语言接地与分级推理 · SCOPE + LGR/TIR（Language-Grounded Routing & Tiered Inference Runtime）· UniBot-V1 竞赛特化 · 承接 U57 SCOPE 主轴

### 0. 检索核查更新（本轮检索日期：2026-12-17；U57 的 S1–S21 仍有效，此处只列复核与新增）

| # | 来源 | 链接 | 核实结果 |
|---|---|---|---|
| S1-复核 | 排行榜/Runs 直抓 + Bing/DDG 检索 | https://unibot.unitree.com/leaderboard.html ；https://unibot.unitree.com/runs.html | 直接抓取仍为「Coming Soon」动态渲染；搜索引擎无新快照。**维持 U57 快照 8 行**（榜首 MolmoAct/DexHacker 29.7% / 39.0；2 WALLOSS 28.5/38.9；3 DreamZero 27.9/37.9；4 spirit 25.9/34.4；5 DM 23.5/31.7；6 PI 22.8/30.6；7 GigaBrain 22.6/29.5；8 gr00t 20.5/28.1）为工作证据，待登录复核 |
| S5-复核 | 提交模板 README（raw 全文再抓） | https://github.com/unitreerobotics/unibot_submission | 三要素 metadata/get_action/reset；obs 仅 4 路 RGB + 双臂 7 维/EE 6 维/夹爪/下身 15 维 + language；`obs_delta_indices` 支持历史帧堆叠；`action_chunk_size=T_a` 提交时固定、整块顺序执行完才再调用；joint/ee 互斥；N 连续端口 8765 起（每端口独立流程或共享后端，须并发+状态隔离）；§6 记录并可能公示逐步延迟及波动、动作统计规律。**新增注意：`image_resize` 由我方在 metadata 声明、评测端发送前 `cv2.resize` → 我方控制的带宽/算力杠杆**；`observation.language` 为单 str、episode 内不变 |
| S6-增强 | HF collection + 数据卡 + meta/info.json | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ；https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup | **32 任务名全集核实**：HangCup、ArrangePlates、ArrangeTestTubes、ZipUp、ColorArrangement、Unlock、DisconnectEthernet、ConveyorSorting、FruitCollection、FoldTowel、OrganizeBookshelf、FruitSorting、SpellRobot、OrganizePencilCase、OrganizeStationery、StackBowls、StoreCups、OrganizeTools、PackDoll、PackBag、PackPhone、StoreEarphones、StorePaddle、PaperCupStacking、PickOutBatteries、ToolboxStorage、PlugCharger、SyringeWaterTransfer、PlugInEthernet、PlacePhotoFrame、RemovePinnedNote、PourOutMedicine；每任务 969–1533 episodes；LeRobot v3.0、30fps、480×640 AV1；数据卡相机名为 head_stereo_left/right + wrist_left/right（↔ 提交接口 cam_left_high/right_high + cam_left_wrist/right_wrist，E0 核对项）；Dex1 夹爪 5.5–0.0（开→合）；HangCup 1043 eps / 194,564 帧 / 8.8GB |
| S22-新 | meta/tasks.parquet + meta/episodes 元数据（8 任务实测下载解析） | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/resolve/main/meta/tasks.parquet （另 PlugCharger/PickOutBatteries/ColorArrangement/FoldTowel/SpellRobot/ConveyorSorting/ArrangePlates/PourOutMedicine 同构） | **每任务 tasks.parquet 恰 1 行**，task 字段 = **5 条英文改述用 @ 拼接**（如 HangCup: "Hang the cup on the marked spot on the cup rack.@Hook the cup onto the marked spot…"）；`total_tasks=1`；**每 episode 的 tasks 字段引用完整拼接串**（episodes/chunk-000/file-000.parquet 逐行核实）。多条指令显式含**阶段动词对**：PlugCharger「Position… and plug…into the first socket」；PickOutBatteries「Pick out…and place…into the green box」；PourOutMedicine「Unscrew…and pour…into the container」；ConveyorSorting「Pick up…and sort…by category」；ColorArrangement/ArrangePlates 含顺序约束（red, green, yellow / right to left）；SpellRobot 含拼词目标 "robot"。**评测时 language 字段实际发送形态（拼接串/单条/中文）未核实 → E0 必测** |
| S23-新 | InstructVLA（ICLR 2026） | https://arxiv.org/abs/2507.17520 ；https://github.com/InternRobotics/InstructVLA | VLA-IT 指令微调 650K 标注；主张「操纵是指令遵循的组件」，保留 VLM 预训练语言/视觉知识防灾难性遗忘（X-LoRA 冻结动作专家）；Eagle2-2B 骨干；LIBERO 四套件平均 95.8%；SimplerEnv-Instruct 专门评估指令泛化 |
| S24-新 | RationalVLA | https://arxiv.org/abs/2506.10826 ；https://irpn-eai.github.io/RationalVLA/ | 双系统 VLA（高层 VLM + 低层操作策略，可学习潜空间嵌入桥接）；RAMA 基准评估**缺陷指令/未见指令**下的理解与泛化；能拒绝不可行指令 |
| S25-新 | SmolVLA | https://arxiv.org/abs/2506.01844 | 小型高效 VLA：单 GPU 可训、消费级 GPU 甚至 CPU 可部署；提出**异步推理栈**（感知/动作预测与动作执行解耦）提升响应率；性能与 10× 大模型可比 |
| S26-新 | VLA-Cache（NeurIPS 2025） | https://arxiv.org/abs/2502.02175 ；https://github.com/siyuhsu/vla-cache | **training-free、即插即用**推理加速：自适应缓存复用跨帧静态视觉 token，利用视觉输入时间冗余降低实时控制计算开销 |
| S27-新 | 赛事报道补充 | https://zhizaozx.cn/articles/2qv-unitree-unibot-physical-ai-world-challenge.html ；https://news.qq.com/rain/a/20260710A09S2Q00 ；https://finance.sina.com.cn/tech/it/2026-07-10/doc-inihinfx8458209.shtml | 任务集名称 **DAPTO 2**；32 任务/32,000 演示/169 小时；五类泛化场景（位置变化、干扰物、背景、未见物品、人为干扰）；平均成功率 + 步骤分计分；2026-07-10 发布 |

**双源与待核状态**：榜单快照仍无法直抓复核（同 U57）；飞书规则（S7）仍未人工核读；DAPTO 2 名称来自第三方报道（非官方页面）。

**关键新核算**：
- 失败部分分结论承 U57 不变：$s=100p+(1-p)s_f$，榜首 $s_f≈13.2$ → 步骤分仍有独立优化空间。
- **分辨率杠杆**：原生 480×640×3 ×4 相机 ≈ 3.69MB/步（numpy 未压缩）；声明 240×320 后 ≈ 0.92MB/步（缩 4×）；常见 VLA 输入 224×224 → 降载近乎零成本。
- **语言形态**：官方训练数据 language=5 改述拼接串（含 @ 分隔符）；若评测发单条改述，对「只按拼接串训练」的模型是分布外输入——反之亦然。**语言规范化器是低成本高确定性防御**。

### 1. 本轮新证据分析（对 U57 判断的修正）

**P1 语言分布不确定（→ R608）**：拼接串 / 单条 / 中文三种可能形态，训练-评测错位风险真实存在且核查成本极低（不计分调试模式打印一次 language）。

**P2 指令 = 软 rubric（→ I576）**：阶段动词对（Position→plug、Pick out→place、Unscrew→pour）给出阶段数与对象/容器/顺序槽位。用途三连：① I569 步骤锚图的**对齐证据**（聚类阶段数 vs 指令动词阶段数交叉验证，缓解 R594）；② I572 规划器的**槽位约束**（对象/容器变化时重定向 recovery_goal）；③ I573 偏移监测的**参照系**（未见物品轴：指令槽位与训练槽位先失配，先于视觉确认偏移）。

**P3 改述鲁棒性已被官方部分覆盖**：每任务 5 条官方改述 → 纯同义改述增强边际价值低；增强重点转向形态归一 + 语种防御 + 结构化槽位利用。

**延迟 = 控制问题**：固定 T_a 下块间空隙 = 推理延迟 + 传输，空隙使轨迹断续（MolmoAct2 自曝「块间过渡可能抖动」，S8）；§6 公示延迟及波动 → 延迟预算、波动整形与延迟补偿是确定性收益（→ I577）。

### 2. 方案总体架构（SCOPE + LGR + TIR）

```
                    ┌────────── 离线（承 U57 + 本轮新增）────────────────────────────┐
                    │ I569 步骤锚图构建  ←【新增】S22 指令槽位对齐证据（I576-④）      │
                    │ I574 回顾重标注    ←【新增】语言混采：单改述/拼接/翻译(I576-⑤) │
                    │ I570 验证器 / I573 原型库 / I571 目标条件化 VLA 训练（U57 不变）│
                    │ 【新增】I576 槽位原型库 L_τ^proto（32 任务 × 5 改述离线解析）   │
                    │ 【新增】I577 D1 量化验证器编译 / VLA-Cache 集成 / 延迟标定      │
                    └──────────────▲───────────────────────────────────────────────┘
                                   │ 权重/原型/缓存
┌──────────────────────────────────┴───────────────────────────────────────────────┐
│ 在线 PolicyService（N 端口；每端口独立会话；分级延迟预算，U57 ①–⑦ 全保留）        │
│ get_action(obs) @ chunk 边界：                                                    │
│ ⓪【新 I576】语言路由：首步惰性解析 obs.language 一次并缓存（normalize→parse→      │
│    route→slots, c_lang；低置信→视觉路由+保守模式）；episode 内 O(1)               │
│ ① I562 残差接触 e_arm/e_grip → q_t                                    [D0 <1ms] │
│ ② I570 进度信念 b_t,p_t + 故障诊断                                    [D1 <50ms]│
│ ③ I573 五轴偏移 σ_t（嵌入距离+人手/遮挡+残差尖峰【新】+槽位失配信号）  [D1]      │
│ ④ I572 得分预算规划：advance/retry/skip/park；【新】槽位约束 recovery_goal [D0]  │
│ ⑤ I571 目标条件化 VLA 出块；【新 I577】D2 预算 = T_a·Δt·κ − D0 − D1 − 传输；      │
│    VLA-Cache 背景 token 复用；超时→降级链（hold 块→D0 保持，平滑拼接）   [D2]   │
│ ⑥ I575 软截断安全尾（高风险时前缀 h_t + 平滑保持尾）                              │
│ ⑦【新 I577】延迟补偿外推（块首动作从 t0+Δ 的外推状态出发）+ I567 率限平滑         │
│ ⑧【新 I577】可选延迟垫片（p99→p50 整形；A/B 定夺）                                │
└──────────────────────────────────────────────────────────────────────────────────┘
```

### 3. 创新点清单（I561–I575 承 U57 保留；I576/I577 本轮新增全展开）

**I561 AxisAlignedAugmentation（保留，U57 定义）**：五轴保标签增强，服务 I570/I571 轴不变性训练；低强度混入、轴级早停。
**I562 ResidualForceProxy（保留）**：指令-状态残差接触证据 $q_t\in\{free,stable,slip,blocked,empty\}$（定义 198）；I570 的证据通道之一，P0 核查 state 语义。
**I569 ScoringStepGraph（保留）**：示范派生步骤锚图 $G_\tau$（定义 196）；**本轮升级：对齐证据从「人工核读 rubric」单源变为「人工核读 + 指令软 rubric（I576-④）」双源**。
**I570 ContactAwareProgressVerifier（保留）**：融合关键帧嵌入/接触残差/动作统计的轻量验证器（定义 197），输出进度信念与 when/why/where 诊断。
**I571 GoalConditionedVLA（保留）**：子目标关键帧 + 状态 token 条件化，goal/state dropout 保退化安全（定义 199）；基座 LoRA 微调。
**I572 ScoreBudgetedPlanner（保留）**：chunk 边界离散决策 advance/retry/skip/park（定义 200）；**本轮升级：recovery_goal 受 I576 槽位约束**（对象/容器名直接来自指令槽位，诊断 wrong-object 时重定向目标）。
**I573 AxisShiftMonitor（保留）**：五轴偏移 σ_t 调制验证信任与保守度（定义 201）；**本轮升级：并入「指令槽位失配」信号**（未见物品轴的早期信号，先于视觉确认）。
**I574 HindsightSubgoalRelabeler（保留）**：目标条件化回顾重标注 + 负例 + 轴增强（定义 202）；**本轮升级：语言条件混采（I576-⑤）并入数据引擎**。
**I575 SoftAbortTail（保留）**：固定 T_a 下的软截断安全尾（定义 203）；仅高风险触发，空闲预算上限。
**工程卫生（不占创新点预算）**：I567 平滑限速；I568 N 端口 serving（每端口隔离/共享后端并发/看门狗降级——其中分级调度/延迟补偿/token 复用已升级为 I577，剩余为纯卫生项）。

---

**I576 LanguageGroundedRouter（语言接地路由器：规范化·槽位·多语言·指令-图对齐；本轮新增）**
- **动机**：S22 证实官方指令=5 改述拼接且含阶段动词对；评测语言形态不确定（P1/R608）；InstructVLA 证实 VLA 微调灾难性遗忘语言能力（P2/S23）——语言路由与槽位解析不能依赖被微调骨干的自由生成；RationalVLA 的 RAMA 显示缺陷/未见指令需要显式处理（S24）。
- **与现有方案的差异**：头部方案把 language 原文直接塞进骨干，无归一/解析/路由（对拼接串与单条改述的分布差无防御）；RePlan-VLA 用重型 VLM 自由生成规划文本（延迟高、不可控，S15）；本方案是**外置、确定性、episode 级一次解析**的路由器，且把解析结果回灌给步骤锚图对齐与偏移监测——把「多语言支持」从产品功能词落成「语言先验利用」。
- **组件**：①**规范化** normalize(lang)：按 @ 拆分为改述集 R（单条则 |R|=1；非英文先 MT/多语言解析归一）；②**槽位解析** parse(r)：动词序列 $V_{seq}$、对象 $O_{obj}$（含颜色/材质修饰）、容器/目标 $C$、顺序约束 $\Sigma$（left-to-right、序列枚举）、位置 $P$——离线用小 LLM 批处理或动词词表规则；③**任务路由** $\hat\tau=\arg\max_\tau \mathrm{sim}(L, L_\tau^{proto})$，置信 $c_{lang}$；低置信（未见任务/缺陷指令）→ 视觉最近任务 + I573 提高保守度；④**指令-图对齐**：指令动词阶段数 $K_L$ 与 $G_\tau$ 聚类阶段数 $K_G$ 交叉验证，一致则提升该图置信、不一致则标记人工审计（R594 第二缓解）；⑤**训练语言采样**：单改述 $r_i$ / 官方拼接串 / 翻译增强（中→英、英→中回译）/ 槽位反序列化文本，按比例混采并入 I574；⑥**语言路径保护**：I571 微调时语言侧 LoRA 冻结或低秩 + 语言 loss 混训（S23 思路）。
- **技术可行性**：episode 内 language 不变（S5）→ 首步解析一次全程缓存，在线 O(1)；32 任务 × 5 改述 = 160 条离线解析，分钟级；动词词表 <100 词。
- **所需资源**：离线小 LLM（Qwen2.5-7B 级本地或 API 一次）；无真机依赖；无接口改动。
- **落地步骤**：①160 条改述离线解析 + 50 条人工对照校验；②构建 32 任务槽位原型库 $L_\tau^{proto}$；③对齐审计（$K_L$ vs $K_G$ 一致率报告）；④语言混采并入 I574 数据管线；⑤路由置信阈值标定（E8）；⑥翻译增强生成与回译质检。
- **风险**：槽位解析错误 → 误导路由（缓解：视觉一致性门控——路由结果须与 I573 原型库视觉最近任务一致才高置信）；翻译噪声（评测大概率英文，翻译仅防御性）；动词粒度对部分单阶段任务无区分度（只做「阶段数」不做「阶段内容」对齐）。

**I577 TieredInferenceStack（嵌入式分级推理栈：延迟预算·弹性降级·延迟补偿·token 复用；本轮新增）**
- **动机**：§6 公示延迟及波动（S5）；固定 T_a 下推理延迟直接决定块间空隙——**延迟同时是审计与控制问题**（P-延迟）；头部无一显式处理块间停顿（S8 自曝抖动）；观测传输与分辨率是我方可控变量（S5-复核）；SmolVLA 异步栈与 VLA-Cache token 复用提供文献锚（S25/S26）。
- **与现有方案的差异**：头部方案论文无显式延迟预算/降级链/延迟补偿；自适应 chunking 文献改变内部 horizon 而本 API 固定 T_a（S18），本方案在**不改 schema** 的前提下用输出侧与系统侧手段兑现「嵌入式」约束；VLA-Cache 是通用加速器，本方案将其与「背景静态、手部动态」的桌面任务结构结合（只复用高置信静态区域 token）。
- **组件**：①**三档延迟预算**：D0 CPU <1ms（残差、安全尾、park、率限、外推）；D1 量化小模型 <50ms（验证器 INT8、嵌入缓存、人手检测、语言路由缓存）；D2 VLA（预算 $B_{D2}=T_a\cdot\Delta t\cdot\kappa - D0 - D1 - D_{net}$）；②**分辨率降载**：image_resize ∈ {480×640, 240×320, 192×256} × 精度 {fp16, int8} 网格找 Pareto 点；③**VLA-Cache 集成**：跨 chunk 复用静态视觉 token（背景/桌面区域），动态区域（手腕/目标物）不缓存；④**延迟补偿外推**：$\hat u(t_0+\Delta)=u(t_0)+\Delta\,\hat v(t_0)$（定义 207），修正块首动作；⑤**弹性降级链**：D2 超时 → 上块尾段延展 hold 块（从上块末动作平滑出发）→ 再超时 → D0 保持块；D1 验证器降级期间继续跑（进度跟踪不停）；⑥**可选延迟垫片**：恒定延迟整形把 p99 拉齐 p50（牺牲均值换低波动；因 §6 同时看延迟与波动，是否采纳由 A/B 定夺）。
- **技术可行性**：全部工程成熟（ONNX/TensorRT/vLLM/SGLang；VLA-Cache 开源）；无新数据；无接口改动。
- **所需资源**：单台推理 GPU + CPU；编译与压测工时；本地评测台做延迟分解。
- **落地步骤**：①延迟分解基线（传输/预处理/D2/后处理各段 p50/p99）；②分辨率×精度网格（E9）；③VLA-Cache 开/关 A/B；④外推修正实现与 Δ 标定；⑤超时注入 5%/20%/50% 降级演练；⑥垫片 A/B 与 §6 风格动作统计自查。
- **风险**：低分辨率伤精度（网格定夺，<1pp 才采纳）；token 缓存对动态画面失效（只缓存高置信静态区域）；垫片增加均值延迟（A/B）；降级切换动作不连续（降级块从上块末动作平滑拼接 + 演练验证）。

### 4. 形式化定义（U58 定义 204–207；196–203 承 U57 有效）

**定义 204（语言规范化与槽位图）**：对 episode 指令 $\ell$（episode 内不变），规范化
$$\mathrm{normalize}(\ell)=R=\{r_1,\dots,r_m\},\qquad m\in\{1,5\}\ \text{（@ 拆分；其他语种先归一）},$$
槽位解析 $\mathrm{parse}(r_i)=(V_{seq},O_{obj},C,\Sigma,P)$：动词序列/对象/容器/顺序约束/位置。任务路由
$$\hat\tau=\arg\max_{\tau}\ \mathrm{sim}\big(\mathrm{emb}(L),\ \mathrm{emb}(L_\tau^{proto})\big),\qquad c_{lang}=\max_\tau \mathrm{sim}(\cdot),$$
$c_{lang}<\tau_{lang}$ 时回退视觉路由并置保守模式。解析结果 episode 级缓存一次。

**定义 205（指令-图对齐与权重融合）**：设指令动词分组的阶段数 $K_L(L)=|\mathrm{dedup}(V_{seq})|$，示范聚类阶段数 $K_G$；对齐得分 $\mathrm{align}(G_\tau,L)=1-|K_L-K_G|/\max(K_L,K_G)$。步骤权重融合
$$\hat w_k=\alpha\,\hat w_k^{\mathrm{dur}}+(1-\alpha)\,\hat w_k^{\mathrm{instr}},\qquad \hat w^{\mathrm{instr}}\ \text{由指令槽位在图节点上的分配归一得到},$$
官方 Scoring Steps 权重可得（P0）时直接替换。$\mathrm{align}<\tau_{align}$ 的任务标记人工审计（R594 缓解）。

**定义 206（分级延迟预算与降级链）**：每 chunk 死线 $D_{chunk}=T_a\Delta t\,\kappa$（κ 为安全系数）。实际延迟分解
$$D=D_{net}+D_{pre}+D_{D2}+D_{post},\qquad \text{若 } D_{D2}>B_{D2}\ \text{触发降级：hold 块（从上块末动作平滑出发）}\to D_0\text{ 保持块}.$$
可选垫片：返回前等待至 $D_{chunk}$ 用满（$D_{post}\leftarrow D_{post}+D_{pad}$），使逐步延迟方差下降；采纳与否由 E9 A/B 决定。降级期间 D1 验证器继续运行，进度信念不断。

**定义 207（延迟补偿状态外推）**：观测时刻 $t_0$ 与动作下发时刻 $t_1=t_0+\Delta$，用历史窗口差分速度
$$\hat v(t_0)=\frac{s_t^{arm}-s_{t-L}^{arm}}{L\,\Delta t},\qquad \tilde a_0=\Pi_{\mathcal A}\big(a_0+\Delta\,\hat v(t_0)\big),$$
仅修正块首 $H_{comp}\le 3$ 步（$\Delta$ 小时收益衰减），EE 空间等价于目标位姿平移；$\Pi_{\mathcal A}$ 为限幅投影。

### 5. 算法伪代码（U58 增量；U57 §5 的 I569–I575 部分继续有效）

```python
# ── 离线：I576 语言管线（一次）───────────────────────────────────────
def build_language_assets(task_rewrites):        # 32 任务 × 5 改述（S22 官方拼接串拆分）
    protos = {}
    for task, rewrites in task_rewrites.items():
        slots = [parse_slots(r, llm=OFFLINE_LLM) for r in rewrites]   # 动词/对象/容器/顺序/位置
        protos[task] = dict(L_proto=emb(slots), K_L=n_stage_verbs(slots),
                            trans=mt_augment(rewrites))               # 翻译增强（防御）
    return protos

def align_graph_with_instruction(graph, slots_proto):
    K_L, K_G = slots_proto["K_L"], graph.n_stages
    graph.align = 1 - abs(K_L - K_G) / max(K_L, K_G)
    graph.w = fuse(graph.w_dur, distribute_by_slots(graph, slots_proto), alpha=0.5)
    if graph.align < CFG.tau_align: graph.needs_manual_audit = True
    return graph

# ── 在线：U58 更新（U57 get_action 骨架上增量）───────────────────────
class SCOPE58(SCOPE):
    def get_action(self, obs):
        t0 = now()
        if self.lang_cache is None:                        # ⓪ I576：episode 内一次
            R = normalize(obs.language)                    # @ 拆分 / 单条 / MT 归一
            task, slots, c = self.lang_router(R, self.protos)
            if c < self.cfg.tau_lang:                      # 低置信：视觉路由 + 保守
                task, c = visual_route(obs, self.bank, self.phi), 0.0
                self.cfg.conservative = True
            self.lang_cache = (task, slots, c)
        task, slots, c_lang = self.lang_cache

        e = residual(self.prev_chunk, obs, self.hist)                     # ① I562 [D0]
        q = self.f_theta.contact_head(e, obs, self.hist)
        b, p, diag = self.f_theta.progress(self.hist, task, q)            # ② I570 [D1]
        sigma = axis_shift(obs, self.phi, self.hand, self.bank[task],
                           e, slots_mismatch=slot_shift(slots, self.protos[task]))  # ③ I573+槽位失配
        act, g, h = self.planner(task, b, p, q, diag, sigma, slots, self.state)     # ④ I572
        z = tokenize(p, q, diag, sigma, c_lang)
        try:
            chunk = self.vla.infer(self.hist.window(obs), obs.language, goal=g,
                                   state=z, static_token_cache=True)      # ⑤ I571 [D2] + I577 缓存
        except InferenceTimeout:                                          #    I577 降级链
            chunk = self.d2_fallback_hold(prev_chunk=self.prev_chunk, level=1)
        if act == "retry":
            chunk = self.vla.infer(self.hist.window(obs), obs.language,
                                   goal=self.regrasp_goal(task, diag, slots), state=z)
        elif act == "park":
            chunk = self.park_chunk(obs)
        if act in ("retry", "park") or h < self.cfg.Ta:                   # ⑥ I575
            chunk = soft_abort_tail(chunk, h, self.cfg.Ta, self.idle_spent, self.cfg.idle_budget)
            self.idle_spent += self.cfg.Ta - h
        delta = now() - t0 + self.cfg.est_net                             # ⑦ I577 延迟补偿
        chunk = latency_compensate(chunk, self.hist, delta, H_comp=3)
        chunk = compliance_smooth(chunk, self.cfg.delta_max)              #    I567
        self.prev_chunk = chunk
        return maybe_delay_pad(chunk, deadline=t0 + self.cfg.D_chunk)     # ⑧ I577 可选垫片
```

```python
# ── I577 部署要点（伪码级）───────────────────────────────────────────
# D1: verifier_int8 = ort.InferenceSession("verifier.int8.onnx")        # <50ms
# D2: vla = vllm_or_sglangServe(base_ckpt, lora="goalcond", cache="vla-cache")
#     降级: watchdog(D2, B_D2) -> hold_chunk(prev_chunk.tail) -> d0_hold()
# image_resize 候选: {480x640, 240x320, 192x256} → E9 Pareto 网格
# 垫片: return 前 sleep(deadline - now()) 若 cfg.delay_pad=True（A/B 定夺）
```

### 6. 复杂度与资源预算（增量；U57 §6 全表继续有效）

| 模块 | 离线/在线 | 复杂度 | 资源 |
|---|---|---|---|
| I576 语言管线 | 离线一次 + episode 级缓存 | 160 条解析 + ~1000 条翻译增强；在线 O(1) | 离线小 LLM 1 GPU·h 或 API；在线零额外 |
| I577 D1 量化验证器 | 离线编译 + 在线 | INT8 编译一次；每 chunk <50ms | ONNX/TensorRT；CPU/GPU 均可 |
| I577 D2 服务 | 在线 | VLA-Cache（training-free）+ 共享后端批处理 | 单台推理 GPU；N 端口共享 |
| I577 外推/垫片/降级 | 在线 | O(动作维) 数值计算 | CPU；<0.1ms |
| 分辨率网格实验 | 离线评测 | 3 分辨率 × 2 精度 × 本地台 | 本地评测台数小时 |

### 7. 实验设计（E1–E7 承 U57 有效；E0 扩两项；新增 E8/E9）

- **E0（P0）扩展**：⑤ **language 字段形态实测**——不计分单任务调试模式打印 `obs["observation.language"]`（单条/拼接串/中文？），据此定训练采样权重；⑥ **延迟基线分解**——实测 chunk 间空隙、传输/推理各段 p50/p99，标定 $B_{D2}$ 与 Δ。
- **E8 语言接地（I576）**：①槽位解析质量：160 条改述自动解析 vs 50 条人工对照，槽位 F1 ≥0.95；②指令-图对齐：$K_L$ vs $K_G$ 一致率 ≥70%（低于则该任务图转人工审计）；③路由准确率：5 官方改述 + 翻译 + 人造缺陷指令下 top-1 ≥98%；④训练采样消融：语言条件 {官方拼接串} vs {单改述混采} vs {+翻译增强}，在留出改述与人造新表述上成功率 ≥+3pp，官方拼接串评测不降；⑤语言路径保护消融：LoRA 冻结语言侧 vs 全微调，多语言指令下成功率与路由置信对比。
- **E9 分级推理（I577）**：①延迟分解 p50/p99 各段；②分辨率×精度 Pareto：240×320 vs 480×640 成功率差 <1pp 则采纳低分辨率（预期 p99 显著下降）；③VLA-Cache 开/关：成功率不掉、p99 ↓；④降级演练：注入 D2 超时 5%/20%/50% 块，验证不 crash 且步骤分代理损失 < 注入率 × 上界；⑤延迟补偿：注入 +50/+100ms 推理延迟，对比有无外推修正的块边界动作 TV 峰值与成功率；⑥垫片 A/B：p99 与均值的权衡记录，按 §6 权重判断采纳。
- **E7 官方评测路径**：承 U57（先不计分单任务调试校准，后计分多任务），调试模式同时完成 E0-⑤/⑥。

### 8. 风险登记（R594–R607 承 U57 有效；新增 R608–R611）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R608 评测语言形态与训练错位（拼接串/单条/中文） | 语言条件分布外，成功率系统性下降 | 中 | E0 实测定形态；normalize 覆盖三种形态；训练混采（单改述/拼接/翻译）；路由不依赖原文精确匹配 |
| R609 降级链切换动作不连续 | 块边界抖动、掉物、§6 动作统计异常 | 中 | 降级块从上块末动作平滑出发；hold 块生成过率限；超时注入演练 |
| R610 语言路径保护不足，多语言混训伤动作性能 | 主线任务成功率下降 | 中 | 语言侧 LoRA 冻结 + 语言 loss 小权重混训；E8-⑤ 消融把关；纯英文路径始终保留 |
| R611 槽位解析/翻译噪声误导路由或对齐 | 错误任务图、错误权重 | 中 | 视觉一致性门控（路由与视觉最近任务一致才高置信）；align 低于阈值转人工审计；翻译仅防御不进主线 |

**最大风险（更新）**：R594+R595 联合失效仍居首，但 I576 把 R594 的缓解从「人工核读飞书 rubric」单源升级为「人工核读 + 指令软 rubric 交叉验证」双源——官方指令的阶段动词对（S22）是可独立核验的免费证据。

### 9. 修剪与继承表（U57→U58）

| 来源 | 处置 | U58 去向 |
|---|---|---|
| U57 I561–I568（SCOPE 全部创新点与工程项） | 保留 | 定义 196–203 继续有效；清单见 §3 保留段 |
| U57 I569 的「与官方 Scoring Steps 对齐」子项 | 抽出升级 | I576-④ 指令-图对齐（+P0 人工核读仍保留） |
| U57 I574 的「语言/子任务文案」子项 | 抽出升级 | I576-⑤ 训练语言混采 |
| U57 I568 InferenceServing 的「分级调度/降级/延迟补偿」 | 抽出升级 | I577 分级推理栈（I568 剩余为纯 serving 卫生） |
| U57 E0 核查项 ①–④ | 保留 | + 新增 ⑤ language 形态实测、⑥ 延迟基线分解 |
| U58 新增 | — | I576、I577；E8/E9；R608–R611；定义 204–207 |

### 10. 一句话押注

最值得押注的创新点：**SCOPE 主轴（I569+I570+I572+I575）不变，本轮增量押注 I576「语言槽位-步骤图对齐」**——官方已把任务分解写进指令（5 改述 + 阶段动词对，S22），用一次 episode 级解析把它变成软 rubric、路由证据与偏移参照，零真机成本地同时缓解评分点错位（R594）与评测语言形态不确定（R608）；I577 分级推理栈作为 §6 审计与块间连续性的确定性收益并行推进。
<!-- ARTIFACT:END -->
