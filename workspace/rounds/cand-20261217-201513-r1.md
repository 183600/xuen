<!-- IDEA:START -->
# 想法区 · U59（灵感词：社会影响 / 技术路线图 / 虚拟仿真）

> 灵感驱动研究循环 · 本轮（2026-12-17）· 模拟人类研究者思考过程 · 承接 U58 · 赛事锚定：UniBot-V1 世界挑战赛（宇树科技，任务集 DAPTO 2）

## 先核查，后推进（本轮检索 2026-12-17；完整证据表见产物区 §0）

- **榜单复核**：直抓 leaderboard/runs 仍是「Coming Soon」动态渲染；Bing RSS 返回无关结果、DDG lite 被验证码拦截，无新公开快照。**维持 U58 的 8 行快照**（榜首 MolmoAct/DexHacker 29.7% / 39.0；前 8 平均 25.2% / 33.8；失败集步骤分 13–15）作为工作证据，待登录复核。
- **接口复核**：unibot_submission README 再抓，与 U58 记录一致（image_resize / obs_delta_indices / N 端口 / §6 交互质量公示），无变化。
- **GitHub org 复核（S31 新）**：unitreerobotics 下 unibot 相关仅 unibot_submission（2 commits，2026-08-21 更新）——**官方不提供仿真器**。选手侧的「仿真」只能自建：图像级生成增强 / 视频世界模型 / 数字孪生三档。
- **HF collection 复核**：32 任务 × 969–1533 episodes 全量核实无变化（collection 更新 2026-09-11）。
- **本轮最大新证据（arXiv API 核实，S28–S30）**：
  - **SPR（See, Plan, Rewind，arXiv 2603.09292，2026-03）**：progress-aware VLA——语言指令接地为空间子目标序列（milestones）、对照期望序列监测进度、失败时 rewind 到可恢复状态；**无需额外训练数据或辅助模型**；LIBERO 比基座 MolmoAct +5%，LIBERO-Plus（未见指令/初始状态）鲁棒性 SOTA。**SCOPE 主轴（I569 步骤锚 + I570 进度验证 + 恢复）获得外部独立验证**；我们相对 SPR 多出接触残差证据（I562）、五轴偏移调制（I573）、计分预算（I572）、语言槽位软 rubric（I576）。
  - **MolmoAct（arXiv 2508.07917，AI2）细节**：榜首基座 = Action Reasoning Model 三段（深度感知 token → **可编辑 mid-level 轨迹** → 低层动作）；LIBERO 86.6%、双臂真机 +22.7% vs Pi-0-FAST；权重/代码/数据全开源——「干扰后程序化改轨迹」有基座级抓手。
  - **DreamGen（arXiv 2505.12705，NVIDIA，开源 GR00T-Dreams）+ Qwen-RobotWorld（arXiv 2606.17030）**：视频世界模型合成数据路线（image-to-video 神经轨迹 + latent/IDM 反演动作），人形 22 新行为泛化验证；世界模型三大应用之一即「策略训练数据增强」——I579 的 P2 重型层文献锚。
  - **LIBERO-Plus 生态密集化（S30）**：SPR / LaMP（3D scene flow motion prior，ECCV 2026，LIBERO-Plus +9.7）/ FreqFM / RAS-WAM（区域加权世界动作模型，+8.42pp）——2026 社区焦点已是「扰动鲁棒性」，与 UniBot 五类泛化轴同构；另 VLA-0（2510.13054）证明极简动作文本化可胜重型 VLA，P0 基线选型候选。

## 直觉驱动（三个灵感词的修正路径；从 U58 学到的：先核证据，再动清单）

U58 的 SCOPE 主轴 + I576（语言接地）+ I577（分级推理）经本轮核查无推翻理由，全部保留。三个灵感词指向三个此前被低估的杠杆：

1. **社会影响 → 人为干扰轴的「干扰-恢复」一等公民化（I578）**：五类泛化中唯一**动态**轴。榜首 s=39.0、p=29.7% → s_f≈13.2：头部方案的失败 episode 大多「早期死掉后不会续命」。若把 s_f 提到 20，平均分 +4.8（p 不变）——这是成功率之外的第二大得分池。SPR 的 rewind + MolmoAct 可编辑轨迹 + 已有 I570 进度信念 + I572 预算框架，恰好拼成一个「检测-冻结-rewind-续跑」状态机：干扰不是要「抗住」，是要**分类处置后回到最近安全锚点继续拿分**。
2. **虚拟仿真 → 仿真=数据，不是环境（I579）**：官方无仿真器（S31），「搭仿真环境复现 32 任务」成本高且偏离真机分布；真正缺口是**训练数据的视觉分布覆盖**（未见物品/背景/干扰物三轴）。分两档：P1 图像级「分割-编辑-质检」生成增强（确定性高、单卡可跑）；P2 视频世界模型神经轨迹试点（DreamGen 路线，重型）。I561 明确降位为「在线轻增强层」，I579 为其离线语义级上游，二者分层不重叠。
3. **技术路线图 → 闸门制分阶段管理（产物区 §9 新）**：单模型通才赛道 + 时间有限，最大工程风险是「贪大求全拖垮主线」。落成 P0 基线冲刺（E0 全核查 + 3 基座对比选型）→ P1 主线（SCOPE+LGR+TIR+I578）→ P2 数据与收尾（I579 大规模 + 全量评测）三阶段，每阶段设 go/no-go 闸门与「最稳提交」回滚点（每闸门打 tag，任何组件 A/B 不达标即回退）。

本轮**不推倒重来**：I561–I577 与定义 196–207 全部保留；新增 I578/I579、E10/E11、定义 208–211、R612–R615、§9 技术路线图。

## 问题归纳（1–12 承 U58 有效，本轮新增 13–16）

13. **人为干扰评测细则未公开**（飞书规则未核读）：干扰类型/强度/频率未知——「移目标物 / 遮挡 / 拿走工具 / 推机器人」强度谱系差异极大，检测与响应必须做成保守+自适应，且依赖 E0-⑦（若官方规则可得）核读。
14. **干扰造成的失败无法从静态泛化数据学到**：官方数据是顺畅演示，无「被干扰后恢复」的成功对——需要事件级恢复数据（真机挖掘重试成功段 + I579 注入合成人手段）。
15. **无官方仿真 → 数据扩展只能自建**：图像级编辑（P1）/ 视频世界模型（P2）/ 数字孪生（不推荐，P2 后备）三档资源与风险差异大，需路线图闸门决策。
16. **时间预算约束下的路线风险**：创新点已 19 个，P2 若无闸门会被「再加一个模块」的诱惑拖垮——闸门制 + 最稳提交回滚是硬约束。

## 解法构想（一行版；完整清单见产物区 §3）

I561 轴对齐增强（降位为在线轻增强层） · I562 残差接触证据 · I569 步骤锚图 · I570 接触感知进度验证器 · I571 目标条件化 VLA · I572 得分预算规划器 · I573 五轴偏移监测 · I574 回顾重标注数据引擎 · I575 软截断安全尾 · I576 语言接地路由器 · I577 分级推理栈 · **I578 干扰感知护盾（新）** · **I579 生成式场景锻造引擎（新）** · 工程卫生：I567 平滑限速 / I568 N 端口 serving。

## 修剪清单（显式冻结/合并映射）

- **保留**：I561–I577 全部（SCOPE 主轴 + LGR/TIR 不动）。
- **分层澄清**：I561 = 在线轻增强（2D 保标签，服务常规鲁棒性）；I579 = 离线语义级生成引擎（服务未见物品/背景/干扰物三轴），I561 是 I579 的兜底层而非竞争者。
- **冻结不变**：U47–U55 全部信任机器继续冻结。
- **新增**：I578、I579；E10（干扰演练）、E11（合成数据消融）；定义 208–211；R612–R615；§9 分阶段技术路线图；E0 增第 ⑦ 项（干扰细则核读，若规则文档可得）。

## 最值得押注（一句话）

**SCOPE 主轴不变，本轮增量押注 I578「干扰感知护盾」**：五类泛化唯一动态轴 × 榜首 s_f≈13.2 的续命缺口 × SPR/MolmoAct 提供的 rewind/可编辑轨迹外部验证——把「检测-冻结-rewind-续跑」状态机挂进既有 I570/I572/I575 框架，零新硬件、以 s_f 从 13 抬向 20 为直接目标（平均分 +4.8 的确定性高于再卷 1pp 成功率），I579 与闸门制路线图作为数据与工程侧的并行保障。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 59. 干扰护盾与生成式数据引擎 · SCOPE + LGR/TIR + PAS/SSF（Perturbation-Aware Shield & Synthetic Scene Forge）· UniBot-V1 竞赛特化 · 承接 U58

### 0. 检索核查更新（本轮检索日期：2026-12-17；U57/U58 的 S1–S27 仍有效，此处只列复核与新增）

| # | 来源 | 链接 | 核实结果 |
|---|---|---|---|
| S1-复核 | 排行榜/Runs 直抓 + Bing RSS / DDG lite | https://unibot.unitree.com/leaderboard.html ；https://unibot.unitree.com/runs.html | 直接抓取仍「Coming Soon」动态渲染；Bing RSS 返回无关结果（复杂查询失真）、DDG lite 被验证码拦截，无新公开快照。**维持 U58 快照 8 行**（榜首 MolmoAct/DexHacker 29.7% / 39.0；2 WALLOSS 28.5/38.9；3 DreamZero 27.9/37.9；4 spirit 25.9/34.4；5 DM 23.5/31.7；6 PI 22.8/30.6；7 GigaBrain 22.6/29.5；8 gr00t 20.5/28.1；前 8 平均 25.2/33.8），待登录复核 |
| S5-复核 | 提交模板 README（raw 再抓） | https://github.com/unitreerobotics/unibot_submission | 与 U58 记录一致，无变化：metadata/get_action/reset；4 路 RGB 480×640 + 双臂 7 维/EE 6 维/夹爪/下身 15 维 + language（单 str、episode 内不变）；obs_delta_indices 决定发送键与帧堆叠；image_resize 评测端 cv2.resize；joint/ee 互斥；N 连续端口 8765 起（独立流程或共享后端须并发+状态隔离）；§6 记录并可能公示逐步延迟及波动、动作统计规律 |
| S6-复核 | HF collection | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset | 32 任务 × 969–1533 episodes 全量核实无变化（HangCup 1043 / ColorArrangement 1530 / Unlock 970 / PaperCupStacking 969 / PourOutMedicine 979 等；collection 更新 2026-09-11）；相机名 head_stereo_left/right + wrist_left/right ↔ 提交接口映射待 E0 核对 |
| S28-新 | MolmoAct（AI2，arXiv API 核实） | https://arxiv.org/abs/2508.07917 | **榜首基座细节**：Action Reasoning Model 三段——深度感知 token → **可编辑 mid-level 轨迹（trajectory traces）** → 低层动作；SimplerEnv 70.5% zero-shot、LIBERO 86.6%、双臂真机 +22.7% vs Pi-0-FAST、OOD 泛化 +23.3%；开源权重/代码/数据（10K 轨迹 mid-training 集）。「可编辑轨迹」= 干扰后程序化改计划的基座级抓手 |
| S29-新 | SPR：See, Plan, Rewind（arXiv API 核实） | https://arxiv.org/abs/2603.09292 ；https://tingjundai.github.io/SPRVLA/ | **progress-aware VLA**：语言指令动态接地为空间子目标序列（milestones）→ 规划下一 2D waypoint → 对照期望序列监测进度、失败时 **rewind 到可恢复状态**；**无需额外训练数据或辅助模型**；LIBERO 比基座 MolmoAct +5%；LIBERO-Plus（未见指令/初始状态）鲁棒性 SOTA，超 OpenVLA-OFT 与 UniVLA。**SCOPE 主轴外部独立验证** |
| S30-新 | LIBERO-Plus 生态 + 生成数据路线（arXiv API 核实） | https://arxiv.org/abs/2505.12705 （DreamGen，开源 https://github.com/NVIDIA/GR00T-Dreams ）；https://arxiv.org/abs/2606.17030 （Qwen-RobotWorld）；https://arxiv.org/abs/2603.25399 （LaMP，ECCV 2026）；https://arxiv.org/abs/2612.18449 （RAS-WAM）；https://arxiv.org/abs/2510.13054 （VLA-0） | DreamGen：视频世界模型神经轨迹 + latent/IDM 反演动作，人形 22 新行为、seen/unseen 环境泛化；Qwen-RobotWorld：语言条件世界模型三大应用=训练增强/虚拟评测/规划信号；LaMP（3D scene flow motion prior，LIBERO-Plus +9.7）与 RAS-WAM（区域加权，+8.42pp）确认**扰动鲁棒性是 2026 社区焦点**；VLA-0：动作文本化极简设计胜 π0.5-KI/OpenVLA-OFT/SmolVLA——P0 基线选型候选 |
| S31-新 | GitHub org 仓库核查 | https://github.com/orgs/unitreerobotics/repositories?q=unibot | unitreerobotics 下 unibot 相关**仅 unibot_submission**（2 commits，2026-08-21 更新；7 stars/6 forks；0 issues）——**官方无仿真器、无评测数据生成器公开**；选手侧仿真/合成数据只能自建 |

**双源与待核状态**：榜单快照仍无法直抓复核（连续三轮）；飞书规则（S7）未人工核读——**人为干扰轴的官方细则仍未知**（新增 E0-⑦：若规则文档可得，优先核读干扰类型/频率/是否重置 episode）；DAPTO 2 名称仍为第三方报道（S27）。

**关键新核算（失败集步骤分 = 第二大得分池）**：$s=100p+(1-p)s_f$。榜首 $p=0.297,\ s=39.0 \Rightarrow s_f=13.2$；前 8 平均 $s_f\approx 13.4$。**p 不变把 $s_f$ 从 13.2 提到 20：$\Delta s=0.703\times 6.8\approx +4.8$**——比榜单第 1 与第 2 名的差距（0.5）大一个数量级。人为干扰轴直接制造「中途死掉」，是 $s_f$ 优化的最大单一来源（→ I578/I572/I575 续命族）。

### 1. 本轮新证据分析（对 U58 判断的修正）

**P-社会（人为干扰轴升级为一等公民 → I578）**：五类泛化中位置/干扰物/背景/未见物品是**静态**偏移（episode 开始即定），唯人为干扰是**动态事件**（episode 中突发、局部、强制中断）。VLA 的整块执行（chunk 顺序执行完才再调用，S5）在干扰下会「闭眼执行到块尾」——头部方案无一显式处理；s_f≈13.2 证明失败 episode 缺乏续命。SPR（S29）证明「监测-rewind」机制可行且无需额外数据；MolmoAct 的可编辑轨迹（S28）提供基座级「改计划」抓手；我们的 I570 进度信念与 I572 预算框架正好承接。

**P-仿真（官方无仿真器 → 仿真=数据 → I579）**：S31 确认官方不提供仿真环境。「搭完整数字孪生复现 32 任务」成本高且 G1 双臂 Dex1 动力学仿真保真度难保证；真正缺口是**视觉分布覆盖**（未见物品/背景/干扰物三轴）——LIBERO-Plus 生态（S30）证明这是 VLA 最大短板且可从数据侧改善（DreamGen/RAS-WAM 均为数据/表示侧方案）。据此分档：P1 图像级「分割-编辑-质检」增强（确定性高、单卡）；P2 视频世界模型神经轨迹试点（DreamGen 开源管线）。

**P-路线（闸门制）**：创新点已达 19 个，时间有限；「技术路线图」落成 §9 三阶段闸门制——每阶段 go/no-go 指标 + 「最稳提交」回滚点，把「贪大」风险工程化。

**P-基座（榜首基座透明化）**：S28 把榜首 MolmoAct 的 ARM 结构、可编辑轨迹、开源状态核实清楚——P0 基座选型的三候选（MolmoAct-7B-D / GR00T-N1.5 / VLA-0 式自训）全部有开源起点，比 U58 的假设更具体。

### 2. 方案总体架构（SCOPE + LGR + TIR + PAS + SSF）

```
                    ┌──────────────── 离线（承 U58 + 本轮新增）──────────────────────────┐
                    │ I569 步骤锚图构建 ← I576 指令槽位对齐证据（双源）                    │
                    │ I574 回顾重标注数据引擎 ←【新 I579-a】关键帧/序列级生成增强注入      │
                    │ I570 验证器 / I573 原型库 / I571 目标条件化 VLA 训练（U58 不变）      │
                    │ I576 槽位原型库 L_τ^proto（160 条官方改述离线解析）                  │
                    │ I577 D1 量化验证器编译 / VLA-Cache 集成 / 延迟标定                  │
                    │【新 I578-训练侧】真机「重试后成功」片段挖掘 → 干扰后恢复成功对        │
                    │【新 I579-b（P2）】DreamGen 式神经轨迹试点（GR00T-Dreams）           │
                    └────────────────▲───────────────────────────────────────────────────┘
                                     │ 权重/原型/缓存
┌────────────────────────────────────┴─────────────────────────────────────────────────┐
│ 在线 PolicyService（N 端口；U58 ⓪–⑧ 全保留，本轮插入 ②½ 护盾通道）                     │
│ get_action(obs) @ chunk 边界：                                                        │
│ ⓪ I576 语言路由（episode 内一次解析缓存，O(1)）                              [D0/D1]  │
│ ① I562 残差接触 e_arm/e_grip → q_t                                          [D0<1ms] │
│ ② I570 进度信念 b_t,p_t + 故障诊断                                          [D1<50ms]│
│ ②½【新 I578】干扰事件检测 d_t（人手掩码∩抓取走廊∩运动异常）+ 护盾状态机        [D1]     │
│     检出→freeze（D0 保持块）；消退→分类处置（rewind/等待/弃子/park）                    │
│ ③ I573 五轴偏移 σ_t（嵌入距离+人手/遮挡+残差尖峰+槽位失配）                  [D1]     │
│ ④ I572 得分预算规划：advance/retry/skip/park；槽位约束 recovery_goal；             [D0] │
│     【新】干扰弃子（grab-tool → 该阶段 dead → park 保底步骤分）                        │
│ ⑤ I571 目标条件化 VLA 出块；I577 D2 预算 + VLA-Cache + 降级链                 [D2]    │
│     【新 I578】rewind 恢复：从最近已验证锚 v* 的状态重出块（MolmoAct 可编辑轨迹可选）   │
│ ⑥ I575 软截断安全尾；⑦ I577 延迟补偿外推 + I567 率限平滑；⑧ 可选延迟垫片               │
└──────────────────────────────────────────────────────────────────────────────────────┘
```

### 3. 创新点清单（I561–I577 承 U58 保留；I578/I579 本轮新增全展开）

**I561 AxisAlignedAugmentation（保留，本轮降位澄清）**：五轴保标签 2D 轻增强（颜色/亮度/小扰动），在线低成本常规鲁棒性层；**定位为 I579 的兜底层**——I579 管的是「语义级大变」（换物品/换背景/插干扰物），I561 管的是「低级小变」，二者叠加不重叠。
**I562 ResidualForceProxy（保留）**：指令-状态残差接触证据 $q_t\in\{free,stable,slip,blocked,empty\}$（定义 198）；I570 证据通道之一。
**I569 ScoringStepGraph（保留）**：示范派生步骤锚图 $G_\tau$（定义 196），对齐证据双源（人工核读 + I576 指令软 rubric）。**本轮升级：锚图节点状态成为 I578 rewind 恢复点的数据结构**（定义 210）。
**I570 ContactAwareProgressVerifier（保留）**：融合关键帧嵌入/接触残差/动作统计的轻量验证器（定义 197）。**本轮升级：干扰事件后信念重估（b_t.conf 未达 τ_resume 前不恢复执行）**。
**I571 GoalConditionedVLA（保留）**：子目标关键帧 + 状态 token 条件化（定义 199）；基座 LoRA 微调。
**I572 ScoreBudgetedPlanner（保留）**：chunk 边界离散决策（定义 200）。**本轮升级：新增干扰处置语义**——grab-tool 弃子（该阶段 dead → park 保底步骤分）、rewind 后的剩余预算重算。
**I573 AxisShiftMonitor（保留）**：五轴偏移 σ_t（定义 201）。**本轮升级：与 I578 共享人手检测通道但语义分离**——σ_t 是缓慢场景偏移（episode 级统计），d_t 是突发干预事件（步级阈值触发）。
**I574 HindsightSubgoalRelabeler（保留）**：目标条件化回顾重标注（定义 202）。**本轮升级：新增「干扰后恢复」成功对挖掘**——真机数据中「同一阶段失败→重试→成功」的片段对（失败段作为负例、恢复段作为目标条件正例），这是官方数据中唯一免费的恢复数据源。
**I575 SoftAbortTail（保留）**：固定 T_a 软截断安全尾（定义 203）。**本轮升级：freeze/park 复用其平滑保持尾生成器**（降级与护盾共享同一「安全停」原语，避免两套停机逻辑）。
**I576 LanguageGroundedRouter（保留）**：规范化/槽位解析/任务路由/指令-图对齐/语言混采/语言路径保护（定义 204–205）。**本轮升级：干扰后槽位重检**——目标物被移动/替换时，指令槽位与当前视觉重新比对（未见物品轴的在线实例）。
**I577 TieredInferenceStack（保留）**：三档延迟预算/分辨率降载/VLA-Cache/延迟补偿/降级链/垫片（定义 206–207）。**本轮升级：freeze 块与 D0 保持块共享实现**（同一原语服务降级链与护盾，见 §5）。
**工程卫生（不占创新点预算）**：I567 平滑限速；I568 N 端口 serving。

---

**I578 PerturbationAwareShield（干扰感知护盾：检测·分类·rewind·续跑；本轮新增）**
- **动机**：五类泛化唯一动态轴；榜首 s_f≈13.2 的续命缺口（P-社会核算：s_f→20 平均 +4.8）；SPR 证明「监测-rewind」无需额外训练数据（S29）；MolmoAct 可编辑轨迹提供基座级「改计划」（S28）；官方数据无恢复演示（问题 14）→ 恢复必须来自机制而非模仿。
- **与现有方案的差异**：SPR 的 rewind 是视觉 waypoint 级、无接触证据、无计分预算、无事件分类；本方案把 rewind 挂进既有 I570（信念重估门控恢复时机）+ I572（弃子与预算重算）+ I575（安全停原语）+ I569（锚点数据结构），并按**事件类型分派**（移物→rewind；遮挡→等待；夺物→弃子；推身→park），这是计分规则下的差异化处置——SPR 只有一个「回到可恢复状态」，我们有四个出口。
- **组件**：①**事件检测** $d_t$（D1 <50ms）：人手/身体掩码（INT8 检测器）∩ 抓取走廊（任务相关区域规则，来自 I569 锚点空间分布）∩ 运动异常（残差尖峰 or 帧间光流突增）——三条件与门降低误报；②**护盾状态机**（定义 208）：检出 → freeze（EE 停在当前位姿的低速保持块，D0 级）；人手离开 + 稳定 $K_{st}$ 帧 → 分类处置；③**事件分类** $c_t\in\{move\text{-}object,\ occlude,\ grab\text{-}tool,\ push\text{-}body\}$：掩码与目标物/工具 IoU + 被动关节突变（推身时下身 15 维与臂关节受外力）+ 残差尖峰形态；④**rewind 恢复**（定义 210）：从 $G_\tau$ 上最近已验证锚 $v^*$ 的记录状态出发重出块；恢复前 I570 信念重估（conf≥τ_resume）+ I576 槽位重检（目标物新位置/新实例写回 recovery_goal）；⑤**弃子**：grab-tool → I572 将该阶段标记 dead → 剩余预算转到后续阶段，park 保底；⑥**训练侧**：I574 挖掘「失败→重试→成功」片段对 + I579 注入合成人手段（问题 14 的两条数据腿）。
- **技术可行性**：人手检测 INT8 <30ms（现成模型）；抓取走廊是锚点空间分布的简单规则；freeze/park 复用 I575/I577 原语；rewind 只需锚点状态记录（I569 已有）；无新硬件、无接口改动。
- **所需资源**：D1 预算内一个检测器；I579 合成人手段生成（见 I579 资源）；本地评测台做 E10 演练。
- **落地步骤**：①检测器选型与 INT8 量化（含假阳性率标定）；②抓取走廊规则从 I569 锚点分布自动提取；③状态机实现 + freeze 块生成（复用 I575 尾部）；④rewind 恢复路径（锚点状态 → I571 条件化出块）；⑤I574 恢复片段对挖掘；⑥E10 演练（合成人手注入回放）。
- **风险**：误报把正常运动当干扰（高置信与门 + freeze 无害化——freeze 本身不扣分，最多损失时间预算）；push-body 类全身干扰超双臂能力（只做 EE 停止 + 下身不动，安全第一）；rewind 锚点状态与真实现场不一致（信念重估门控 + 锚点只记录「已验证」状态）。

**I579 SyntheticSceneForge（生成式场景锻造引擎：分割·编辑·质检·混采；本轮新增）**
- **动机**：官方数据固定物品集（S6 复核：每任务单一任务串、固定道具），未见物品/背景/干扰物三轴是纯视觉分布偏移；官方无仿真器（S31）→ 数据扩展只能自建；LIBERO-Plus 生态证明扰动泛化可从数据侧显著改善（DreamGen 神经轨迹、RAS-WAM +8.42pp，S30）；头部方案大概率只用官方数据（无公开证据表明有外部数据管线）→ 数据是少数可拉开差距的护城河。
- **与现有方案的差异**：I561 只做保标签 2D 小扰动；DreamGen 是「视频世界模型生成全新轨迹」（重型、P2 试点）；本方案 P1 档是**对官方真机视频做「保动作、变外观」的语义级编辑**——动作序列与状态完全保留（来自真机演示），只改视觉外观（物品实例/背景/插入干扰物），因此零 sim-to-real 动力学风险，只有视觉保真风险；并联动 I576 做槽位重标注（物品换了→指令同步改写），是「语言-视觉-动作」三元一致的合成。
- **组件**：①**分割**：SAM2/DINO 得前景物品 mask（逐关键帧）；②**编辑算子**：swap-object（目标物→同类不同实例，未见物品轴）/ change-bg（背景→桌面/房间变体，背景轴）/ insert-distractor（插入干扰物，干扰物轴）；anchor 帧扩散编辑 + RAFT 光流传播到邻近帧，时序 flicker 指标过滤；③**质检**：VLM VQA（图里是什么物品？与预期类别一致？）+ 编辑区域边界伪影检测 + flicker 阈值——三关全过才入库；④**槽位重标注**：新物品名写回指令槽位模板（联动 I576 的 $L_\tau^{proto}$），生成「视觉-语言」同步对；⑤**混采**：$p_{synth}\approx 20\text{–}30\%$，逐轴配比（未见物品 40%/背景 30%/干扰物 30%），并入 I574 数据引擎；⑥**P2 试点（闸门后）**：DreamGen 式 image-to-video + IDM 反演生成新行为神经轨迹（GR00T-Dreams 开源），仅当 P1 数据已榨干且算力允许。
- **技术可行性**：全 2D 管线单卡 A100；30fps 数据帧间高冗余 → 只编辑关键帧 + 传播，编辑量可控；官方数据 32 任务 × ~1000 eps 的关键帧池足够大。
- **所需资源**：SAM2 + SDXL/FLUX-inpaint + RAFT + VLM 质检 ≈ 20–40 GPU·h（A100）处理 5 万级关键帧（§6 预算表）；P2 试点需 8×A100 级推理数小时。
- **落地步骤**：①3 个代表任务的 1K 关键帧试点管线跑通；②三算子质检阈值标定（flicker/VQA/伪影）；③小规模消融（E11 先跑 3 任务）；④全 32 任务扩展 + 槽位重标注联动；⑤混采比网格；⑥P2 试点 go/no-go（G3 闸门后）。
- **风险**：生成伪影伤 VLA 视觉特征（三关质检 + p_synth 适中 + 原始域保持多数）；时序 flicker（关键帧锚定 + 传播 + 过滤）；标签漂移（VQA + 槽位一致才收）；评测「未见物品」未必在生成资产分布内（资产库按官方物品类别邻近类采样——问题 15 的假设必须保守）。

### 4. 形式化定义（U59 定义 208–211；196–207 承 U58 有效）

**定义 208（干扰事件与护盾状态机）**：设 $h_t$ 为人手/身体掩码，$W_\tau$ 为任务 $\tau$ 的抓取走廊（I569 锚点空间分布的 $q_{95}$ 包络），$m_t$ 为运动异常（残差尖峰 or 光流突增）。事件指示
$$d_t=\mathbb{1}\big[\mathrm{IoU}(h_t,W_\tau)>\theta_h\big]\wedge m_t,$$
事件类型 $c_t=\mathrm{cls}(h_t, \Delta s_t^{arm}, \Delta s_t^{body})$：掩码与目标物/工具 IoU、被动关节突变、残差形态。状态机：$\mathrm{detect}\to \mathrm{freeze}$（EE 保持块，D0）；$\mathrm{clear}$（$h_t$ 离开且稳定 $K_{st}$ 帧）$\to \mathrm{dispatch}(c_t)$：move-object→rewind（定义 210）、occlude→wait（预算 $W_{max}$ 内）、grab-tool→abort-stage（I572 弃子）、push-body→park。

**定义 209（合成锻造分布）**：源关键帧 $x$，编辑算子 $e\in\{$swap-object, change-bg, insert-distractor$\}$，资产库 $\mathcal A_{obj}/\mathcal A_{bg}/\mathcal A_{dis}$。合成对
$$\tilde x=\mathrm{edit}(x,e,\mathcal A),\quad \tilde\ell=\mathrm{relabel}(\ell,\ \mathrm{slot\_patch}(e)),$$
通过三关质检（VQA 类别一致 ∧ 伪影低于阈 ∧ flicker 低于阈）方入库。训练混采权重
$$p_{synth}\in[0.2,0.3],\quad (w_{\text{未见物品}},w_{\text{背景}},w_{\text{干扰物}})=(0.4,0.3,0.3),$$
位置轴由 I561 的 crop/shift 免费覆盖。

**定义 210（rewind 恢复锚）**：$G_\tau$ 上已验证节点集 $\mathcal V_t=\{v:\ \text{I570 曾以 conf}\ge\tau_v\ \text{确认}\ v\ \text{发生}\}$，恢复点
$$v^*=\arg\max_{v\in\mathcal V_t}\mathrm{depth}(v),$$
恢复动作 = 从 $v^*$ 记录的关键帧状态与槽位（经 I576 重检后的 recovery_goal）出发、经 I571 条件化重新出块；恢复前置条件：I570 信念重估 $b_t.\mathrm{conf}\ge\tau_{resume}$。若 $\mathcal V_t=\emptyset$（干扰发生在首阶段前）→ 从 reset 状态重启该 episode 的执行。

**定义 211（路线图闸门与回滚）**：阶段 $P_i$ 的闸门 $G_i$ 为 go/no-go 指标组（见 §9 表）；任一指标 no-go → 组件级回退（A/B 不达标的模块回退到上一 tag 版本），提交版本每闸门打 tag（$v_{0.1},v_{0.2},v_{1.0}$），**「最稳提交」始终可随时部署**（回滚成本 = 0）。

### 5. 算法伪代码（U59 增量；U58 §5 的 I569–I577 部分继续有效）

```python
# ── I578 在线护盾（挂入 U58 get_action，作为 ②½ 通道）──────────────────
def shield_step(self, obs, ctx):                          # [D1 <50ms]
    h = hand_mask_int8(obs)                               # 人手/身体掩码
    d = (iou(h, self.corridor[ctx.task]) > self.cfg.theta_h) and \
        motion_anomaly(self.hist, obs, self.e_arm)        # 定义 208 与门
    if d and ctx.shield is None:
        ctx.shield = Event(kind=cls_event(h, self.hist, obs), t0=ctx.t)
        return self.freeze_chunk()                        # 复用 I575 安全尾原语 [D0]
    if ctx.shield is None:
        return None
    if hand_present(h) or ctx.t - ctx.shield.t0 < self.cfg.K_st:
        return self.freeze_chunk()                        # 未消退 / 未稳定
    return self.dispatch(ctx, obs)                        # 消退 → 分类处置

def dispatch(self, ctx, obs):
    kind = ctx.shield.kind
    if kind == "push-body":
        return self.park_chunk(obs, reason="body-contact")          # 安全第一
    if kind == "grab-tool":
        self.planner.mark_dead(ctx.stage)                            # I572 弃子
        return self.park_chunk(obs, reason="stage-dead")
    if kind == "occlude" and ctx.shield.wait < self.cfg.W_max:
        ctx.shield.wait += 1
        return self.freeze_chunk()                                   # 预算内等待
    b, p, diag = self.f_theta.progress(self.hist, ctx.task, None)    # I570 重估
    if b.conf < self.cfg.tau_resume:
        return self.freeze_chunk()                                   # 信念未稳
    v = rewind_anchor(self.G, ctx.verified_nodes)                    # 定义 210
    self.lang_cache = self.recheck_slots(obs, self.lang_cache)       # I576 重检
    ctx.shield = None
    return self.resume_from(v, obs)                                  # 条件化重出块

def rewind_anchor(self, G, verified):                    # 定义 210
    return max(verified, key=G.depth) if verified else "reset"

# ── I579 离线锻造管线（一次）──────────────────────────────────────────
def forge_episode(ep, assets, rng):
    out = []
    for key in ("cam_left_high", "cam_right_high", "cam_left_wrist", "cam_right_wrist"):
        frames = ep[key]
        op = rng.choice(["swap-object", "change-bg", "insert-distractor"],
                        p=[0.4, 0.3, 0.3])
        mask = sam2.segment(frames[0])
        edited0 = editor(frames[0], op, assets, mask)    # anchor 帧扩散编辑
        seq = propagate(edited0, frames, flow=raft)      # 光流传播 + 局部重绘
        if flicker(seq) > CFG.tau_flick: continue        # 时序一致性关
        if not vqa_check(edited0, expect=op.new_label): continue   # 类别关
        if artifact_score(edited0) > CFG.tau_art: continue         # 伪影关
        label = relabel(ep.language, op.slot_patch)      # I576 槽位重标注
        out.append({key: seq, "language": label, "axis": op.axis})
    return out                                           # 经 §3-⑤ 混采并入 I574
```

### 6. 复杂度与资源预算（增量；U58 §6 全表继续有效）

| 模块 | 离线/在线 | 复杂度 | 资源 |
|---|---|---|---|
| I578 检测 + 状态机 | 在线 | 人手检测 INT8 <30ms + 区域/残差规则 O(1)；状态机 CPU | D1 预算内；无新硬件 |
| I578 rewind 恢复 | 在线 | 锚点查询 O(\|V_t\|)；重出块 = 常规 I571 推理 | 复用 D2 预算 |
| I579-a 编辑管线 | 离线一次 | SAM2+inpaint+传播+质检 ≈ 20–40 GPU·h / 5 万关键帧 | 单卡 A100；数十小时 |
| I579-b 神经轨迹试点（P2） | 离线 | GR00T-Dreams 推理 | 8×A100 数小时（闸门后） |
| I574 恢复片段挖掘 | 离线一次 | 全量数据扫描 + 片段对筛选 | CPU/单卡数小时 |
| E10 演练台 | 离线评测 | 人手视频叠加回放 × 检测/恢复指标 | 本地评测台 |

### 7. 实验设计（E0–E9 承 U58 有效；E0 增第 ⑦ 项；新增 E10/E11）

- **E0-⑦（新增，P0）**：干扰细则核读——若飞书规则/评测文档可得，确认干扰类型谱（移物/遮挡/夺物/推身？）、频率、是否重置 episode、时间预算；据此标定 I578 的 $W_{max}$ 与弃子策略。
- **E10 干扰演练（I578）**：①检测：合成人手视频（真实人手抠图）叠加注入本地评测台相机流，测 $d_t$ 检出延迟（目标 <0.3s）与误报率（无干扰 episode 上 <1%/episode）；②分类：四类事件注入的 $c_t$ 分类准确率 ≥90%；③恢复：rewind vs 冷重启 vs 不处理（闭眼执行）三策略对比——干扰注入后的「任务完成挽回率」与步骤分代理提升；④弃子正确性：grab-tool 注入下弃子 vs 硬试的最终得分对比；⑤与 SPR 的机制对比（同基座、同数据，只换恢复机制）——预期 rewind 类 ≥ 不处理基线 +5pp（对齐 S29 的 MolmoAct+5% 量级）。
- **E11 合成数据消融（I579）**：①先 3 任务试点：{仅 I561} vs {+I579 20%} vs {+I579 30%} 在 held-out 新物品/新背景/新干扰物三轴的各自成功率（预期 +3–5pp，原域掉 <1pp）；②质检阈值扫描（flicker/VQA/伪影）与下游成功率的相关性；③混采比网格与逐轴配比验证；④全 32 任务扩展后复跑消融确认可迁移。
- **E7 官方评测路径**：承 U58（不计分单任务调试 → 计分多任务）；调试模式同时完成 E0-⑤⑥⑦。

### 8. 风险登记（R594–R611 承 U58 有效；新增 R612–R615）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R612 生成伪影伤害 VLA 视觉特征 | 合成数据反降主线成功率 | 中 | 三关质检（VQA/伪影/flicker）+ p_synth≤30% + 原始域保持多数 + E11 消融把关 |
| R613 干扰误报/恢复误判 | 正常 episode 被冻结浪费预算、rewind 到错误锚 | 中 | 三条件与门 + freeze 无害化（不扣分只耗时间）+ I570 信念门控恢复时机 + E10 误报标定 |
| R614 rewind 锚点状态与现场不一致 | 恢复后执行失败率上升 | 中 | 只用「已验证」锚点（conf≥τ_v）+ 恢复前信念重估 + 槽位重检（目标物新位置写回） |
| R615 路线图贪大（P2 拖垮主线） | 提交时主轴未收敛 | 低-中 | 定义 211 闸门制：G1/G2/G3 go/no-go + 组件级回退 + 「最稳提交」tag 常备 |

**最大风险（更新）**：R594+R595 联合失效仍居首（评分点错位与示范外失败）；I578 不改变该判断但把「失败后」的损失面收窄（s_f 池）；R612 是本轮新引入的最大增量风险，E11 是其唯一把关实验。

### 9. 分阶段技术路线图（本轮新增；灵感词「技术路线图」落成产物）

| 阶段 | 时间 | 内容 | 闸门（go/no-go） | 回滚点 |
|---|---|---|---|---|
| **P0 基线冲刺** | 第 1–2 周 | E0 ①–⑦ 全核查（language 形态/延迟基线/相机映射/state 语义/rubric 获取/gripper 语义/干扰细则）；基座三选一对比：MolmoAct-7B-D vs GR00T-N1.5 vs VLA-0 式自训，在 3 代表任务（HangCup 静态/PickOutBatteries 挑拣/PlugCharger 插接）LoRA 微调；I567/I568 卫生件；I577 D0/D1 骨架；PolicyService N 端口联调 | **G1**：3 任务平均成功率 ≥25%；推理 p99 ≤ 0.6·T_a·Δt；端到端 10 连跑零 reject | tag v0.1 |
| **P1 主线** | 第 3–6 周 | I569 全 32 任务锚图派生 + I576 语言管线 + I570/I571/I572/I575 训练集成 + I573 上线 + I577 全档（E9）+ I578 检测/状态机（E10）+ I574 恢复片段挖掘；I579-a 3 任务试点（E11 前半） | **G2**：本地 8 任务平均 ≥40%；s_f 代理 ≥18；干扰演练误报 <1%；E8 语言指标全达标 | tag v0.2 |
| **P2 数据与收尾** | 第 7 周起 | I579-a 全 32 任务大规模锻造 + E11 复跑；I579-b 试点 go/no-go（算力与 P1 余量评估）；全量 32 任务评测；§6 卫生（垫片 A/B、动作统计自查）；E7 官方评测路径（不计分调试 → 计分） | **G3**：官方不计分调试 10 任务全流程通过；延迟 p99 ≤ B_D2；§6 风格统计自查无异常 | tag v1.0（最稳提交） |

闸门规则：任一指标 no-go → 组件级回退（A/B 不达标模块回退上一 tag）；每个 tag 均为完整可部署版本，「最稳提交」永不依赖未验证组件。

### 10. 修剪与继承表（U58→U59）

| 来源 | 处置 | U59 去向 |
|---|---|---|
| U58 I561–I577（SCOPE+LGR+TIR 全部） | 保留 | 定义 196–207 继续有效；清单见 §3 保留段 |
| U58 I561 轴对齐增强 | 降位澄清 | 定位为 I579 的「在线轻增强兜底层」，非竞争关系 |
| U58 I569 锚图 / I570 验证器 / I572 规划器 / I575 安全尾 / I576 路由器 / I577 分级栈 | 保留+小幅升级 | 分别获得 I578 的对接升级（rewind 数据结构/信念门控/弃子语义/安全停原语复用/槽位重检/freeze 原语共享） |
| U58 E0 核查项 ①–⑥ | 保留 | + 新增 ⑦ 干扰细则核读 |
| U59 新增 | — | I578、I579；E10/E11；定义 208–211；R612–R615；§9 路线图 |

### 11. 一句话押注

最值得押注的创新点：**SCOPE 主轴不变，本轮增量押注 I578「干扰感知护盾」**——五类泛化唯一动态轴 × 榜首 s_f≈13.2 的续命缺口（s_f→20 平均 +4.8，比榜首与第 2 名差距大一个数量级）× SPR/MolmoAct 提供的 rewind/可编辑轨迹外部验证，把「检测-冻结-rewind-续跑」状态机以零新硬件挂进既有框架；I579 生成式锻造（P1 图像级、P2 世界模型试点）与闸门制路线图作为数据与工程侧并行保障。
<!-- ARTIFACT:END -->
