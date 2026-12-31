# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- ARTIFACT:START -->
## 0. 本轮产物概览

本轮（UniBot 世界挑战赛，第1轮灵感词：**分布外泛化 / 云边协同 / 用户测试**）在上一轮 FORGE-32（U1–U6）基础上深化与修剪，产出：

1. **证据台账**：官方赛制/接口/数据、榜单与公开实践、OOD/云边/HIL 三组文献地图，以及本轮对 32 任务、live flights、跨任务残差、云边延迟的四组实测/仿真；
2. **32 任务数据画像**：32 任务 episodes/时长/长任务与短任务分层、5 条语言变体、长程/接触/短任务金丝雀候选；
3. **接口与部署硬约束**：`metadata/get_action/reset`、固定 `action_chunk_size`、`obs_delta_indices`/`image_resize`、N 个连续端口、共享后端并发/状态隔离、README §6 的延迟/动作规律性可信度要求；本地复现 PR #1 conformance 9/9；
4. **live flights 实证**：31 条 ColorArrangement 中 22 条 1–3 步得 0、9 条长 episode 得分 30/60/100；chunk 间隔 median 826.7ms/p95 950ms/p99 1079.1ms；218 步≈180.2s；conf 与得分不校准；
5. **跨任务残差/OOD 试点**：6 任务×1000 帧，手臂去趋势动力学可迁移（within 4.6–13.7×、跨任务 5.5–13.0×），夹爪残差尺度任务间差 1.8–213×，固定阈值不可迁移；
6. **云边延迟仿真**：8 路×0.827s/chunk，同步云 VLA 的副本需求与超时边界；边缘缓存 k=4 的 QPS/陈旧度权衡；
7. **创新点与门禁**：U1–U5 深化/修剪 + 新增 U6 AXIS-OOD、U7 AERO-SERVE、U8 USER-GRID，附伪代码、实验矩阵、用户测试协议与风险清单。

> 检索与实测日期均为 2026-12-31。官方榜单与步骤分无法实时复核处均标注置信度；本地仿真与 pilot 均标注假设与样本限制。

---

## 1. 证据台账

### 1.1 官方赛制、接口与数据

| 事实 | 数值/细节 | 来源 | 置信度/备注 |
|---|---|---|---|
| 赛题与任务 | 32 个真实世界桌面操作任务（抓取/放置/双手协调）；单一通才模型完成全部任务，禁止按任务混用多个模型 | [官方挑战页](https://unibot.unitree.com/challenges.html)（检索 2026-12-31） | 高 |
| 评测与排序 | 每任务 10 次；五类泛化各 2 次（位置/干扰物/背景/未见物品/人为干扰）；单次 180 秒超时失败；按平均成功率→步骤分→提交时间排序 | 官方规则（挑战页链接的中/英 Feishu 文档；页面正文不可 curl） | 高；步骤分细则不可得 |
| 数据集规模 | 官方页：32 任务、约 32,000 演示、169h；HF 合集实测：32 任务、33,276 episodes、18,282,246 帧、169.3h | [官方挑战页](https://unibot.unitree.com/challenges.html)、[HF 合集](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset)（检索 2026-12-31） | 高；本轮复算 |
| 数据格式 | LeRobot v3.0；4 路 640×480@30fps AV1（head stereo L/R + wrist L/R）；本体状态 + 动作；Apache-2.0 | [HF 合集](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset)、各任务数据卡 | 高 |
| 语言变体 | 每任务 5 条 paraphrase，原始用 `@` 分隔；本轮解析到 `instructions.json` | 官方 `meta/tasks.parquet`（HF 数据集）+ 本轮解析 | 高；示例见 §2.3 |
| 部署形态 | 选手自托管推理服务，官方远程调用；N 台机器人并行，必须暴露 N 个连续端口（8765 起）；可多机；共享后端需并发安全、按端口隔离 reset/历史 | [unibot_submission README](https://github.com/unitreerobotics/unibot_submission) §4（检索 2026-12-31） | 高；N 以官方通知为准 |
| policy 接口 | `metadata`、`get_action(obs)`、`reset()`；`control_space` 为 `joint`/`ee` 互斥；`obs_delta_indices` 决定传哪些观测及时间堆叠；`image_resize` 决定图像分辨率；`action_chunk_size` 为 `int≥1`；`token` 握手校验 | [README](https://github.com/unitreerobotics/unibot_submission) §1–§4 | 高 |
| 动作块语义 | 每次 `get_action` 返回形状 `(T_a, …)` 的动作块；index 0 先执行，其余顺序执行，直到评测器再次调用 `get_action`；T_a 在握手时固定 | [README](https://github.com/unitreerobotics/unibot_submission) §3 | 高；**不能运行时变长** |
| 观测/动作字段 | 4 路相机 + 本体状态（左右臂关节、夹爪开度、末端位姿、下机身/腿/腰等）；**无夹爪力矩/电流/温度、无力/触觉**；动作含左右臂/夹爪目标；`meta.token` 每步携带 | README §2–§3 + 数据 schema | 高；直接决定不能依赖 F/T |
| 可信度要求 | 官方记录每次 `get_action` 的延迟、波动、返回动作的统计规律，可能随成绩展示；要求延迟稳定、动作 well-formed、避免异常离群/不规则交互 | [README](https://github.com/unitreerobotics/unibot_submission) §6 | 高；**缓存/回放/投机动作必须做连续性检查** |
| 接口测试生态 | 社区 PR #1（2026-12-22）新增 `tests/test_conformance.py`：metadata schema、obs shapes、action schema、WebSocket 端到端；动机是 live policy 集成中的 malformed metadata/action | [PR #1](https://github.com/unitreerobotics/unibot_submission/pull/1) | 高；本轮本地复现 9/9（见 §3.2） |

### 1.2 榜单、公开实践与审计

| 事实 | 数值/细节 | 来源 | 置信度/备注 |
|---|---|---|---|
| 实时榜单 | 官方静态页仍显示 Coming Soon；搜索索引摘录前 3 约 MolmoAct/DexHacker 29.7%、WALL-OSS 28.5%、DreamZero 27.9%（步骤分约 38–39） | [官方排行榜页](https://unibot.unitree.com/leaderboard.html) + 搜索索引（检索 2026-12-31） | 低–中；4–10 名未核实 |
| 本地榜单快照 | `exp/unibot_leaderboard_20261102.json` 含 8 个模型；per-task 的 `step_score` 恒等于 `success_rate×1.313`，且 4–8 名模型名也出现在 RoboChallenge 榜单，疑似合成/混源 | 本地文件 + 本轮校验 | **不引用 per-task**；top-3 聚合仅作方向参考 |
| TabTabTab 自报 | 成功率 31.6%、步骤分 52.1；32 任务中 19 个至少成功一次；8 台 G1 并行约 4h；单次策略调用约 1s；agentic LLM 因太慢被弃 | [TabTabTab 博客](https://tabtabtab.ai/blog/unibot-challenge)（2026-12-18，检索 2026-12-31） | 中；自报口径与官方 10 次/任务不同 |
| 公开经验 | 子任务提示明显优于整任务提示；下一步选择约 93.7%，但离开已完成步骤早期仅约 17%、最终约 90%；重复测试约 17% 成功↔失败翻转，区分约 12pp 差异需约 100 episodes | [TabTabTab 博客](https://tabtabtab.ai/blog/unibot-challenge)（检索 2026-12-31） | 中高；用于统计设计与 D-SKILL++ |
| 失败审计 | palontologist Brain Router 每任务 3 阶段；10 任务 supervisor 未触发 close、9 任务分位数切阶段错误、13 任务后两段无视觉；ColorArrangement 官方细则 30/30/40 | [palontologist PROGRESS.md](https://github.com/palontologist/unibot-muscle-memory/blob/main/PROGRESS.md)（2026-12-22，检索 2026-12-31） | 中高；公开自报，可作负面证据 |
| 公开 live flights | 31 条 ColorArrangement live episodes（2026-12-22），含 frames/telemetry/MCAP；本轮统计见 §4 | [HF found34-unibot-live-flights](https://huggingface.co/datasets/palontologist/found34-unibot-live-flights)（检索 2026-12-31） | 中高；单任务/单团队，非官方评测 |
| 上轮残差审计 | `PlugInEthernet` 首个 parquet 129,272 行/211 episodes；测试集 22,045 帧；左臂 raw RMS 0.1131→去趋势 0.0099（q99 0.3465→0.0345），左夹爪 0.2519→0.0250（q99 0.35→0.1167），q999 仍高（0.0622/0.1955） | 官方 [G1_Dex1_PlugInEthernet](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugInEthernet) + 上轮实测 | 高；本轮沿用，未重跑该 parquet |

### 1.3 三个灵感词的文献地图

#### A. OOD 泛化 / 失败检测 / 测试时适应

| 工作 | 核心机制 | 关键结论/数字（摘要口径） | 对 UniBot 的可迁移点/限制 |
|---|---|---|---|
| [T³VF（arXiv:2605.08215）](https://arxiv.org/abs/2605.08215) | 视觉前瞻 VLA 的测试时训练；预测未来图与后续观测构成监督对；自适应更新过滤 | 缓解 VF-VLA 的 OOD 脆弱性，额外推理成本适中 | 可用于视觉前瞻分支；需防测试时更新漂移 |
| [Verify, Act, Distill（arXiv:2610.14885）](https://arxiv.org/abs/2610.14885) | TTC 生成候选→固定 verifier 打分→聚合执行→成功 episode 蒸馏进 LoRA | 40 LIBERO 任务、SmolVLA 5k：10 episodes/任务把成功率 54.1%→70.6% | 离线/慢路径可用；在线候选评分受延迟限制 |
| [Foresight（arXiv:2606.23085）](https://arxiv.org/abs/2606.23085) | 动作条件世界模型 latent + 仅任务级成功/失败标签；功能性保形预测（FCP）校准阈值 | 长程失败检测，跨策略，仿真+真机 | 与 ENDURE-LH 事件账本结合；需长程标签/校准集 |
| [SAFECAST（arXiv:2608.04246）](https://arxiv.org/abs/2608.04246) | 对比集扰动训练/校准 hidden-state 风险探针 + FCP | 在 DROID/LIBERO 分布偏移下显著提升失败检测 ROC-AUC | 五轴扰动可做对比集；UniBot 无真机 OOD 标签需自建 |
| [ActProbe（arXiv:2606.08508）](https://arxiv.org/abs/2606.08508) | 纯动作空间探针：Temporal Consistency Error + Action Chunk Magnitude | 单次前向，提前于视觉可辨失败报警 | 可直接接 AERO-SERVE 边缘；需任务条件校准 |
| [SentryVLA（arXiv:2604.16677）](https://arxiv.org/abs/2604.16677) | 冻结 VLA 的运行时 wrapper；conformalized quantile regression 估动作偏差 + Mahalanobis 异常分 | 候选重排 + 执行监控 | 可作 OOD/异常分信号；增加在线开销 |
| [R2-VLA（arXiv:2611.26438）](https://arxiv.org/abs/2611.26438) | 风险受控检索增强 VLA；不确定性预测器决定自主/求助；任务级风险校准 | 满足用户指定失败风险 | 对应 AXIS-OOD 检索门控；UniBot 评测中无人在线求助，需改为保守/重规划 |
| [COMET（arXiv:2612.37227）](https://arxiv.org/abs/2612.37227) | 条件感知元学习；hypernetwork 输出条件特定 LoRA，单次前向适配视觉域 | 面向光照/相机位姿等 OOD 视觉域 | 可做离线域适配；需防过拟合到已知扰动 |
| [Retrieve-then-Steer（arXiv:2605.10094）](https://arxiv.org/abs/2605.10094) | 在线成功记忆；检索状态相关动作块，轨迹一致性过滤，聚合 elite action | 持久部署下复用成功经验 | 适合 AXIS-OOD/D-SKILL++ 检索；需防错误记忆污染 |
| [ManipArena（arXiv:2603.28545）](https://arxiv.org/abs/2603.28545) | 真机受控评测框架；20 任务、10,812 专家轨迹、13.5M 帧、约 188 机器人小时 | 强调物理条件匹配与失败归因 | 参考其诊断式评测设计做 USER-GRID |
| [RoboPRO（arXiv:2611.26971）](https://arxiv.org/abs/2611.26971) | 扰动鲁棒 + 障碍感知 benchmark；80 任务、16,000 演示、5.6K 指令 | 多轴鲁棒性/失败归因 | 参考其扰动轴设计；非 UniBot 官方榜单 |

#### B. 云边协同 / 延迟感知 VLA 服务

| 工作 | 核心机制 | 关键结论/数字（摘要口径） | 对 UniBot 的可迁移点/限制 |
|---|---|---|---|
| [APXInf-RACE（arXiv:2612.20788）](https://arxiv.org/abs/2612.20788) | 云边机器人 agent：重要性引导路由搜索、共享常驻 VLA 的并发搜索系统、工具接口压缩 | GPT-6 Astra 调用/成功 episode 降 4.9–14×；API 成本降 53.8–89.3%；Franka+Jetson Thor 真机延迟降 18.3%/49.1%，云调用少 6×/7× | 共享后端/路由/压缩可直接借鉴；UniBot 是 VLA 动作服务而非工具 agent |
| [CloudEdgeVLA（arXiv:2608.00569）](https://arxiv.org/abs/2608.00569) | 云端编码延迟观测为慢变任务特征，边缘头结合最新云特征与当前局部视觉；训练时配对当前/随机延迟帧 | LIBERO 四套件、40-step 均匀延迟窗口下保留 66.7–79.7% 成功率，基线≤35.8% | 异步云特征+边缘修正可迁移；需训练改模型，成本高于纯服务层 |
| [ActECC（arXiv:2603.07949）](https://arxiv.org/abs/2603.07949) | 动作块时序 harness：运动学可用范围评估 + 延迟感知重规划调度 | 单动作延迟最多降 27.4%，云调用最多降 45.1%，平均执行误差下降 | 直接对应固定 T_a 下的块可用范围/重规划时机；可做 AERO-SERVE 调度器 |

#### C. 用户测试 / 人在回路（HIL）/ 干预恢复

| 工作 | 核心机制 | 关键结论/数字（摘要口径） | 对 UniBot 的可迁移点/限制 |
|---|---|---|---|
| [TIDE（arXiv:2610.29264）](https://arxiv.org/abs/2610.29264) | 部署中人在回路在线后训练；provenance-conditioned supervised learning，无需 critic/reward | 四个真实双臂任务提升 progress/success | 支持“测试即训练”；UniBot 提交前可用干预数据做离线回灌 |
| [PHIL（arXiv:2611.05667）](https://arxiv.org/abs/2611.05667) | 主动 HIL：预览未来轨迹，在错误前干预；偏好学习配对 rejected/corrected chunk | 4 任务、5 correction episodes：扩散策略 44.0%→70.3%，X-VLA 57.8%→76.9%（vs HG-DAgger） | 对应 USER-GRID 的“干预前预览/纠正”与 IWR；真机评测无人在线纠正 |
| [HandITL（arXiv:2605.15157）](https://arxiv.org/abs/2605.15157) | 手-臂无缝干预混合，避免 takeover 时的 gesture jump | 干预抖动降 99.8%，抓取失败降 87.5%，完成时间降 19.1% | 人为干扰/接管时的动作混合与平滑；可借鉴 IWR 安全过渡 |
| [ROVE（arXiv:2606.17011）](https://arxiv.org/abs/2606.17011) | 人形 VLA 的 HIL 干预 + RL 后训练；乐观价值估计处理不完美干预 | 处理混合质量干预轨迹 | 人形干预数据可回灌；UniBot 评测无在线 RL |
| [Supervise-Intervene-Improve（arXiv:2612.02316）](https://arxiv.org/abs/2612.02316) | 风险知情监督/纠正/数据收集框架；72 参与者，1–9 机器人编队 | VR-PointCloud 恢复更高/纠正更短；编队越大覆盖越低/援助越慢 | 对应 USER-GRID 的监督者/干扰者脚本与多机测试；非 UniBot 评测协议 |
| [XR-2 / DAgger at scale（arXiv:2609.03591）](https://arxiv.org/abs/2609.03591) | 1,500h 双臂演示 + 实时人工干预 DAgger 后训练 | 演示与 DAgger 数据均呈稳定 scaling | 支持把 live 干预数据纳入迭代；成本高，先做小规模 |
| [HRI 2026 HIL 框架（DOI:10.1145/3757279.3788668）](https://doi.org/10.1145/3757279.3788668) | 模块化机器人策略的置信感知失败恢复框架 | HRI 2026 会议论文 | 对应“置信度不可校准→外部信号+恢复策略”；需按 UniBot 约束改造 |

---

## 2. 32 任务数据画像（官方 HF 合集）

### 2.1 汇总

- 32 任务、33,276 episodes、18,282,246 帧、169.3 小时（HF 合集复算；官方页写约 32,000/169h）。
- 每任务 5 条语言 paraphrase；4 路 640×480@30fps；LeRobot v3.0；Apache-2.0。
- 长任务（平均 ≥25s）：6 个，合计 52.8h：ToolboxStorage 37.6s、StorePaddle 34.1s、SpellRobot 31.2s、PackPhone 29.2s、FoldTowel 25.8s、OrganizeTools 25.0s。
- 短任务（平均 ≤12s）：7 个，合计 19.9h：PlacePhotoFrame 11.2s、FruitCollection 10.8s、FruitSorting 10.7s、DisconnectEthernet 10.5s、OrganizeBookshelf 10.3s、StackBowls 10.1s、HangCup 6.2s。
- 对赛制含义：长任务单次 180s 仅约 4.8×演示平均时长；短任务更易受集成/启动失败影响；五轴各 2 次意味着单任务总分对单次方差敏感。

### 2.2 全任务表（按平均时长降序）

| 任务 | episodes | 小时 | 平均时长(s) |
|---|---:|---:|---:|
| ToolboxStorage | 1064 | 11.10 | 37.6 |
| StorePaddle | 1047 | 9.93 | 34.1 |
| SpellRobot | 1018 | 8.81 | 31.2 |
| PackPhone | 1016 | 8.23 | 29.2 |
| FoldTowel | 1053 | 7.54 | 25.8 |
| OrganizeTools | 1032 | 7.17 | 25.0 |
| StoreEarphones | 982 | 6.57 | 24.1 |
| OrganizeStationery | 1028 | 6.84 | 23.9 |
| PourOutMedicine | 979 | 5.93 | 21.8 |
| ArrangePlates | 1069 | 6.33 | 21.3 |
| OrganizePencilCase | 1024 | 5.84 | 20.5 |
| StoreCups | 1025 | 5.64 | 19.8 |
| PackDoll | 1060 | 5.78 | 19.6 |
| RemovePinnedNote | 1026 | 5.58 | 19.6 |
| ArrangeTestTubes | 1004 | 4.96 | 17.8 |
| PlugInEthernet | 1009 | 4.59 | 16.4 |
| PickOutBatteries | 993 | 4.44 | 16.1 |
| SyringeWaterTransfer | 1034 | 4.39 | 15.3 |
| PackBag | 1067 | 4.48 | 15.1 |
| PlugCharger | 1022 | 4.29 | 15.1 |
| Unlock | 970 | 3.89 | 14.5 |
| ZipUp | 1006 | 3.95 | 14.1 |
| PaperCupStacking | 969 | 3.73 | 13.9 |
| ColorArrangement | 1533 | 5.79 | 13.6 |
| ConveyorSorting | 1049 | 3.55 | 12.2 |
| PlacePhotoFrame | 1041 | 3.23 | 11.2 |
| FruitCollection | 1050 | 3.15 | 10.8 |
| FruitSorting | 1032 | 3.06 | 10.7 |
| DisconnectEthernet | 1025 | 3.00 | 10.5 |
| OrganizeBookshelf | 1027 | 2.93 | 10.3 |
| StackBowls | 979 | 2.74 | 10.1 |
| HangCup | 1043 | 1.80 | 6.2 |

### 2.3 语言变体示例（`instructions.json`）

| 任务 | 5 条 paraphrase（官方 `meta/tasks.parquet`，`@` 分隔解析） |
|---|---|
| PlugInEthernet | “Plug the Ethernet cable into the network port.” / “Insert the network cable into the port jack.” / “Fit the Ethernet cord into the network port.” / “Connect the Ethernet cable to the port.” / “Push the network cable into the network port.” |
| ColorArrangement | “Arrange the blocks from right to left in the order: red, green, yellow.” / “Line up blocks right to left following red, green, yellow order.” / “Set blocks from right to left as red, green, yellow.” / “Organize blocks rightward to leftward in red, green, yellow sequence.” / “Place blocks right to left with the sequence red, green, yellow.” |
| ToolboxStorage | “Store all the tools on the table in the toolbox and lock the toolbox.” / “Put all tools from the table into the toolbox and lock it.” / “Gather every tool on the table into the toolbox then close and lock the box.” / “Collect all table tools and store them inside the locked toolbox.” / “Place all tools lying on the table into the toolbox and secure the lock.” |
| HangCup | “Hang the cup on the marked spot on the cup rack.” / “Hang the cup on the marked position of the cup rack.” / “Hook the cup onto the marked spot of the cup rack.” / “Hang the cup at the marked place on the cup rack.” / “Hook the cup on the marked position on the cup rack.” |

**含义**：语言变体是免费的鲁棒性测试集；AXIS-OOD/USER-GRID 应至少覆盖每任务 5 条变体，避免只对单一提示过拟合。

---

## 3. 接口与部署硬约束（README + PR #1）

### 3.1 硬约束清单

| 项 | 约束 | 对方案的影响 |
|---|---|---|
| `control_space` | `"joint"` 或 `"ee"`，互斥；决定返回哪对双臂 action key | 不能同时混用；底座/EXOFF 必须按所选空间训练 |
| `action_chunk_size` | `int≥1`，握手时固定；每次返回形状 `(T_a, …)`；index 0 先执行 | **不能运行时变长**；旧“按接触概率变长 chunk”删除；只能全局选 T_a + 块内原语 |
| `obs_delta_indices` | 决定传哪些观测及堆叠偏移；偏移为 int≤0、严格递增；`observation.language` 必须 `[0]`；缺历史用首帧补齐 | 可只传最小观测子集以省带宽/延迟；语言无时间轴 |
| `image_resize` | `[height,width]` 正整数；key 必须在 `obs_delta_indices` 中；否则保持 640×480 | 可降图像带宽/云端传输；需与视觉模型输入匹配 |
| 动作 schema | 每步必须含 `meta.token`；action 为 `np.ndarray`/float32、形状匹配；缺/多 key、错 shape/chunk/dtype、非 ndarray、坏 token 均拒绝 | 集成测试必须逐项校验；缓存/异步返回也要过 schema |
| token | metadata 与每步 `meta.token` 两处一致；握手校验一次、每步校验 | 多端口/共享后端需按端口绑定 token |
| 端口 | 暴露 N 个连续端口（8765…8765+N−1），数量必须等于 N；每端口独立完成交互；可多机 | 8 路需 8 个端口；共享后端要并发/状态隔离 |
| 共享后端 | 不同端口可能同时调用；需并发处理、避免互相阻塞/延迟膨胀；每端口 reset/历史严格隔离 | AERO-SERVE 的队列/批处理/会话隔离是硬需求 |
| 可信度 | 记录每步延迟、波动、动作统计规律；可能随成绩展示；要求延迟稳定、动作 well-formed、避免异常离群/不规则交互 | 不能无脑回放陈旧 chunk；缓存/投机需动作连续性/平滑与离群检查 |

### 3.2 本地复现 PR #1 conformance

- 仓库：`/tmp/unibot_submission`（PR #1 head，2026-12-22）；测试：`tests/test_conformance.py`，9 项。
- 依赖：`numpy`、`msgpack`、`websockets>=13.0`、`Pillow`（README requirements）。
- 结果：首次运行 8/9 通过，端到端 WebSocket 失败（`ModuleNotFoundError: msgpack`，server 未启动）；安装依赖后 **9/9 通过**（0.555s）。
- 结论：接口/依赖/环境是真实早期失败源；LEDT+/USER-GRID 必须把 conformance 作为提交门禁，并把依赖锁定纳入镜像。

---

## 4. Live flights 实证（found34-unibot-live-flights）

### 4.1 数据与总体分布

- 来源：[HF found34-unibot-live-flights](https://huggingface.co/datasets/palontologist/found34-unibot-live-flights)（2026-12-22，检索 2026-12-31）；任务 `G1_Dex1_ColorArrangement`；31 条 episodes（manifest）。
- 得分分布：**22×0、1×30、5×60、3×100**；全体均值 20.3、sd 34.1；满分 3/31（9.7%）。
- 22 条 0 分 episodes 的步数仅 **1–3 步**（统计集合 {1,2,3}）；9 条长 episode 均 **106–220 步**，得分 30/60/100（均值 70、sd 23.1）。
- 解释（谨慎）：22 条 1–3 步 0 分更像早期集成/配置/接口/启动失败，而非长程操作失败；manifest 无错误日志，需原始日志确认。9 条长 episode 才反映长程执行/超时行为。
- 9 条长 episode 明细：

| episode_id | steps | score | holds | conf_mean | 备注 |
|---|---:|---:|---:|---:|---|
| 20261222T030114Z-ep0001 | 211 | 100 | 0 | 0.439 | 完成 |
| 20261222T031119Z-ep0002 | 205 | 60 | 18 | 0.546 | 部分 |
| 20261222T031900Z-ep0003 | 106 | 60 | 16 | 0.515 | 早结束 |
| 20261222T032508Z-ep0003 | 177 | 100 | 22 | 0.523 | 完成 |
| 20261222T033216Z-ep0004 | 218 | 30 | 96 | 0.389 | 撞 218 步 |
| 20261222T033555Z-ep0005 | 220 | 60 | 125 | 0.352 | 撞 220 步 |
| 20261222T034015Z-ep0006 | 218 | 100 | 14 | 0.437 | 完成 |
| 20261222T034800Z-ep0007 | 218 | 60 | 23 | 0.273 | 撞 218 步 |
| 20261222T035515Z-ep0008 | 218 | 60 | 56 | 0.245 | 撞 218 步 |

### 4.2 延迟与超时算术

- 9 条长 episode 的步间隔（`ms` 字段，n=1,782）：**median 826.7ms、p95 950.0ms、p99 1,079.1ms、max 1,986.6ms**。
- 218 步 × 826.7ms = **180.22s**，正好撞 180s 上限；p95 950ms 若持续 218 步 = 207.1s；每步额外 10ms → 218 步多 2.18s。
- 含义：长任务延迟余量几乎为 0；任何同步云调用/网络抖动/排队都可能把“完成”变成“超时”。必须减少调用次数、异步/边缘执行、或缩短有效步数；不能增加每步延迟。
- 注意：该数据是 ColorArrangement（演示平均 13.6s）却跑到 106–220 步（多数 205–220），说明 live 策略可能陷入重试/未完成；超时与策略效率耦合。

### 4.3 置信度与 holds 的校准

- 9 条长 episode：`conf_mean` 与得分 Spearman **-0.05**；`holds` 与得分 Spearman **-0.45**。
- 含义：策略自报置信度不能用于失败预警/续跑决策；holds 多反而更差（可能反复抓取/卡滞）。需要外部信号（VFORCE 残差/接触、ActProbe 动作一致性、Foresight/SAFECAST 类失败检测）与事件账本，而不是相信 `conf`。
- 局限：仅 9 条长 episode、单任务、单团队；相关性不显著/仅方向性，不能当普适结论。

---

## 5. 跨任务残差/OOD 试点（6 任务×1000 帧）

### 5.1 方法

- 数据：HF datasets-server rows API 取每个任务前 1,000 帧（`rows_<task>.json`）；6 任务：PlugInEthernet、Unlock、ColorArrangement、HangCup、ZipUp、SyringeWaterTransfer。
- 特征：$[a_t,a_{t-1},a_{t-2},s_{t-1},s_{t-2},1]$；ridge 回归（λ=1e-3）；目标 $s_t$；按 episode 内 `frame_index` 排序，跳过前 2 帧。
- within-task：每个任务按行前 60% 训练、后 40% 测试（时间切分；非严格 episode 留出）。
- cross-task：用 PlugInEthernet 全量训练，直接测其他任务（不微调、不标准化）。
- 指标：raw RMS $|a_t-s_t|$ 与去趋势残差 RMS 的比值（越大越好）。

### 5.2 结果

| 信号 | within-task 比值范围 | cross-task（从 PlugInEthernet）比值范围 | 备注 |
|---|---:|---:|---|
| 左臂 7 维 | 5.4–12.4× | 6.7–11.9× | 跨任务可迁移 |
| 右臂 7 维 | 4.6–13.7× | 5.5–13.0× | 跨任务可迁移 |
| 左夹爪 | 3.7–213.3× | 2.0–11.6× | 尺度差异极大；HangCup raw RMS 0.0069（几乎不动）导致比值虚高 |
| 右夹爪 | 1.8–12.7× | 2.9–11.6× | Unlock within 仅 1.8×；raw RMS 0.4203 |

关键例子：
- 左臂 within：PlugInEthernet 8.2×、Unlock 5.4×、ColorArrangement 12.4×、HangCup 12.4×、ZipUp 8.7×、SyringeWaterTransfer 6.3×。
- 左夹爪 cross：HangCup 仅 2.0×（raw 已极小）、Unlock 6.9×、SyringeWaterTransfer 7.0×；within 范围 3.7–213.3×。
- 右夹爪 within：Unlock 1.8×（raw 0.4203 极大，去趋势改善有限）。

### 5.3 结论与限制

- **手臂**：自由空间线性动力学可跨任务迁移，支持 VFORCE 的“共享手臂去趋势基线”；跨任务仍能降 5.5–13×。
- **夹爪**：残差尺度在任务间差两个数量级，固定阈值/固定归一化会失效；VFORCE 必须做任务条件化或在线分位数校准（AXIS-OOD）。
- **限制**：每任务仅前 1,000 帧（1–6 个 episode）；within 按行切分，非严格 episode 留出；未做多任务联合训练/标准化；无接触标签；仅作 pilot，不能替代全量 leave-one-out。

---

## 6. 云边延迟仿真

### 6.1 模型假设（`cloud_edge_sim.py`）

- 8 条 lane；horizon 180s；chunk 执行 0.8267s（来自 live flights median）；目标 218 chunks。
- 同步模式：每次 chunk 需云端调用；C 个同构服务器 FCFS 排队；服务时间 S（确定性）；网络 0.02s；边缘开销 0.015s；lane 下一步在 `max(t+chunk_exec, done)`。
- 边缘缓存模式：每 k 个 chunk 调一次云端；lane 始终按 chunk_exec 前进；云端异步返回（不计入 lane 停顿）；统计云端队列 p95 延迟与 QPS。
- 未建模：批处理、异构 GPU、动态服务时间、网络抖动、优先级/抢占；结果用于量级判断，不是真实 serving benchmark。

### 6.2 同步云 VLA 结果（摘录）

| S (s) | C=1 chunks / timeout | C=2 | C=4 | C=8 |
|---:|---|---|---|---|
| 0.35 | 65.2 / 1.00 | 129.5 / 1.00 | **218 / 0.00** | 218 / 0.00 |
| 0.60 | 38.4 / 1.00 | 75.8 / 1.00 | 150.5 / 1.00 | **218 / 0.00** |
| 0.90 | 25.9 / 1.00 | 50.8 / 1.00 | 100.5 / 1.00 | 193.0 / 1.00 |
| 1.20 | 19.6 / 1.00 | 38.2 / 1.00 | 75.5 / 1.00 | 146.0 / 1.00 |

- 8 路×约 1.2 call/s≈9.7 QPS；S=0.35s 需 C≥4，S=0.60s 需 C≥8；S≥0.9s 即使 8 副本也无法在 180s 内完成 218 chunks。
- 这与 TabTabTab “8 台并行、每 lane 2 张 GPU + 编排器”的公开实践量级一致（自报，见 §1.2）。

### 6.3 边缘缓存/异步结果（摘录）

| S (s) | C | k | chunks | timeout | 云端 QPS | 云端 p95 延迟 |
|---:|---:|---:|---:|---:|---:|---:|
| 0.60 | 2 | 4 | 218 | 0.00 | 2.40 | 2.44s |
| 0.90 | 4 | 4 | 218 | 0.00 | 2.40 | 1.84s |
| 0.90 | 2 | 4 | 218 | 0.00 | 2.40 | 17.37s |
| 0.90 | 1 | 2 | 218 | 0.00 | 4.84 | 574.93s（过载） |

- k=4 把云端 QPS 降 4×并消除 lane 停顿，但云端结果可能陈旧约 2–3 个 chunk（S=0.9/C=4 时 p95 1.84s ≈2.2 chunk）；S=0.9/C=2 或 C=1 会过载、陈旧数十至数百秒，不可用。
- 设计含义：AERO-SERVE 必须做“按 OOD/事件触发云端 + 边缘保守/检索动作 + 动作连续性检查”，并按 S/C/k 选择可行组合；不能把“缓存回放”当免费午餐（README §6 会看动作规律性）。

---

## 7. 三个灵感词 → 创新点映射与 FORGE-32 集成

| 灵感词 | 证据 | 新增/升级 | 接入 FORGE-32 的位置 |
|---|---|---|---|
| 分布外泛化 | 五轴各 2 次；5 语言变体；头部~30%；跨任务手臂可迁移/夹爪尺度漂移；OOD 文献 | **U6 AXIS-OOD**（升级） | 输出 $o_t$ 给 D-SKILL++/ENDURE-LH/EXOFF/AERO-SERVE；触发检索/保守/重规划；离线五轴覆盖审计 |
| 云边协同 | 8 路并发；N 端口；共享后端；§6 延迟/动作规律性；live flights 218 步≈180.2s；仿真副本需求 | **U7 AERO-SERVE**（新增） | 边缘 executive 承载 VFORCE/D-SKILL/ENDURE/动作平滑；云端 VLA 异步重规划；固定 T_a 全局选择；与 ENDURE-LH 预算联动 |
| 用户测试 | 人为干扰占 20%；22/31 早期 0 分；9 条长方差大；conf/holds 不校准；HIL 文献 | **U8 USER-GRID**（新增）+ **U2 IWR** | 五轴金丝雀/干扰脚本/失败分类/重复试验；IWR 写入 ENDURE-LH 事件账本；LEDT+ 承载回放与 conformance |

**已修剪**：运行时变长 chunk、在线 LLM/agentic、独立 RETRO、重生成式增广、物理不真实接触合成、CWAM-lite。

---

## 8. 方案伪代码/运行时

### 8.1 AXIS-OOD 门控

```text
# 离线：按任务/轴校准；在线：滑动分位数/保形校准
for task t, axis a:
    collect features: visual novelty, VFORCE residual scale, action uncertainty (ActProbe-like)
    calibrate threshold tau[t,a] to target false-alarm (e.g. FCP/quantile)
online step:
    o_t = combine(novelty_t, residual_scale_z_t, action_uncertainty_t)
    if o_t > tau[t,a]:
        retrieve nearest successful demo/skill (D-SKILL++/Retrieve-then-Steer)
        prefer conservative primitive / lower speed (EXOFF)
        request async cloud replan (AERO-SERVE) if budget allows
        log event to ENDURE-LH ledger
```

### 8.2 AERO-SERVE 调度（每端口边缘 + 共享云端）

```text
edge(port p):
    state_p = isolated ledger (reset on reset())
    obs_p = select_minimal_obs(obs, obs_delta_indices, image_resize)
    if cloud_future_p ready:
        chunk = validate_schema(action); smooth_with_last_chunk(chunk)
        clear stale flag
    elif deadline_near or cloud_latency_p95 > budget:
        chunk = cached_plan/retrieved_primitive/conservative_fallback
        ensure action continuity & regularity (jerk/outlier checks)
    else:
        chunk = last_valid_chunk  # only if within staleness bound
    if o_t high or event_trigger:
        enqueue_cloud_replan(p, obs_p)  # async; session id = p
    return chunk with meta.token

cloud:
    shared VLA backend; batch across ports; per-session state isolation
    priority: OOD/event triggers > periodic refresh > speculative prefetch
    monitor p50/p95/p99, QPS, queue age; backpressure -> edge fallback
```

### 8.3 ENDURE-LH + IWR（人为干扰恢复）

```text
on each chunk boundary:
    update ledger(skill, object/progress, retries, cache_age, budget B_t)
    if scene_change / human_hand_detected / object_moved:
        pause current chunk; move to safe pose
        invalidate stale cache/plan; re-observe
        update ledger (keep verified progress)
        if recoverable and B_t sufficient: resume from current skill
        else: safe finalize / last completable step
    if B_t < estimated_remaining_time:
        switch to last completable step / safe finish
```

### 8.4 USER-GRID 测试循环

```text
for canary_task in 8 tasks:
    for axis in [position, distractor, background, unseen, human_interference]:
        for repeat in 1..2:
            run episode with scripted perturbation
            log: steps, latency, action_regularity, score, failure_label, recovery_time
classify failures -> interface/dependency, perception, grasp/contact, skill_switch, timeout, interference, OOD
if any 1-3 step abort or canary regression: block submission
```

---

## 9. 实验与门禁

| 实验 | 指标 | 门禁 | 数据/成本 |
|---|---|---|---|
| Conformance | PR #1 9 项 | 9/9 通过；依赖锁定 | 本地 CPU；已复现 |
| 8 路 soak | 端口/状态/延迟/1–3 步 abort | 4h 无串扰/崩溃；abort=0；p95≤1.2s | 8 端口 + 共享后端 |
| AXIS-OOD 覆盖审计 | 32/32 覆盖；OOD AUROC/ECE；五轴得分 | AUROC≥0.70/ECE≤0.10（有标签子集）；OOD 轴 +2pp；seen 回归≤1pp | 官方数据 + 扰动/人工标注 |
| VFORCE 跨任务 | 去趋势 RMS 比；接触 F1；下游 | 手臂≥5×（已实测）；F1≥0.75；下游 +3pp/+3 步骤分 | 6 任务 pilot → 全量 leave-one-out |
| D-SKILL++ | 边界 F1；切换/进度 | F1≥0.80；下游 +3pp/+3 步骤分 | 32 任务分段 + 人工审计 |
| ENDURE-LH/IWR | 超时率；p95；干扰轴恢复 | 超时率 -30%；p95≤1.2s；干扰轴增益 | live 回放 + 真机/仿真 |
| AERO-SERVE | p95/p99；QPS；动作规律性；超时 | p95≤1.2s（目标≤0.85s）；QPS -2×；规律性不劣化；无超时 | 8 路仿真/真机；先同步基线 |
| USER-GRID | 金丝雀通过率；失败分类覆盖；恢复时间 | 金丝雀全过；分类覆盖≥90%；干扰轴恢复优于基线 | 8 任务×5 轴×2 次=80 起 + 32 smoke |

**USER-GRID 金丝雀建议（8 个）**：ToolboxStorage（长/工具）、StorePaddle（长）、PlugInEthernet（接触/插拔）、SyringeWaterTransfer（接触/精细）、HangCup（短/挂）、FruitSorting（短/分类）、FoldTowel（双手/布料）、OrganizeTools（长/多物体）。五轴各 2 次；高方差任务追加重复；全 32 任务做 1 次 smoke。

**失败分类标签**：接口/依赖（含 1–3 步 abort）、感知/归一化、抓取/接触、技能切换/终止、超时、人为干扰、OOD、其他。每条失败至少一个主标签 + 证据（日志/帧/延迟）。

**人为干扰脚本**：手入镜/遮挡、移动目标或干扰物、轻触机器人、语言/指令变化、突然停机再恢复；记录恢复时间、进度损失、缓存失效、误报 OOD、是否安全收尾。

---

## 10. 风险登记与修剪清单

| 风险 | 证据/来源 | 缓解 |
|---|---|---|
| OOD/残差信号下游不增益 | 无真机 OOD/接触标签；跨任务夹爪尺度差 1.8–213× | 下游成功率/步骤分双门禁；先小规模人工标注；保留 raw 基线/回退 |
| 22/31 早期 0 分原因不明 | live manifest 仅显示 1–3 步，无错误日志 | 先查原始日志；把 1–3 步 abort 单列集成失败；conformance/依赖锁定 |
| 缓存/投机动作被判定异常 | README §6 记录延迟波动/动作规律性 | 动作连续性/平滑/离群检查；陈旧度上限；回退同步/独立副本 |
| 云边仿真假设过强 | 确定性 S、FCFS、无批处理/异构 | 仅作量级判断；用真实 8 路 soak 校准 S/队列；先测同步基线 |
| 人为干扰误报/过保守 | 干扰轴占 20%；IWR 可能丢步骤分 | 干扰检测多源确认；安全收尾策略；USER-GRID 干扰轴门禁 |
| 用户测试过拟合/耗时 | 金丝雀 80 起+smoke；人工评分差异 | 分层抽样、脚本化干扰、盲评/双人复核、定期换金丝雀 |
| 官方规则边界不清 | 多组件/检索/云边服务是否计分未明确 | 提交前向官方确认；保留单模型主路径；组件可开关 |

**修剪清单**：运行时变长 chunk（接口固定 T_a）、在线 LLM/agentic（延迟不可接受）、独立 RETRO（合并进 ENDURE-LH/AXIS-OOD）、重生成式增广（物理不真实/算力高）、物理不真实接触合成、CWAM-lite（收益/算力不匹配）。

---

## 11. 参考来源（检索日期 2026-12-31）

### 官方/数据/实践

- UniBot World Challenge · Challenges：https://unibot.unitree.com/challenges.html
- UniBot World Challenge · Leaderboard：https://unibot.unitree.com/leaderboard.html
- `unibot_submission` README：https://github.com/unitreerobotics/unibot_submission
- PR #1（conformance test suite，2026-12-22）：https://github.com/unitreerobotics/unibot_submission/pull/1
- HF UniBot-V1 Challenge Dataset collection：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
- HF `G1_Dex1_PlugInEthernet`：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugInEthernet
- HF `found34-unibot-live-flights`：https://huggingface.co/datasets/palontologist/found34-unibot-live-flights
- TabTabTab blog（2026-12-18）：https://tabtabtab.ai/blog/unibot-challenge
- palontologist `PROGRESS.md`（2026-12-22）：https://github.com/palontologist/unibot-muscle-memory/blob/main/PROGRESS.md

### 论文/会议

- T³VF：https://arxiv.org/abs/2605.08215
- Verify, Act, Distill：https://arxiv.org/abs/2610.14885
- Foresight：https://arxiv.org/abs/2606.23085
- SAFECAST：https://arxiv.org/abs/2608.04246
- ActProbe：https://arxiv.org/abs/2606.08508
- SentryVLA：https://arxiv.org/abs/2604.16677
- R2-VLA：https://arxiv.org/abs/2611.26438
- COMET：https://arxiv.org/abs/2612.37227
- Retrieve-then-Steer：https://arxiv.org/abs/2605.10094
- ManipArena：https://arxiv.org/abs/2603.28545
- RoboPRO：https://arxiv.org/abs/2611.26971
- APXInf-RACE：https://arxiv.org/abs/2612.20788
- CloudEdgeVLA：https://arxiv.org/abs/2608.00569
- ActECC：https://arxiv.org/abs/2603.07949
- TIDE：https://arxiv.org/abs/2610.29264
- PHIL：https://arxiv.org/abs/2611.05667
- HandITL：https://arxiv.org/abs/2605.15157
- ROVE：https://arxiv.org/abs/2606.17011
- Supervise-Intervene-Improve：https://arxiv.org/abs/2612.02316
- XR-2 / DAgger at scale：https://arxiv.org/abs/2609.03591
- HRI 2026 HIL 框架：https://doi.org/10.1145/3757279.3788668

### 本轮本地实测/仿真

- `exp/unibot_round1/collection.json`：HF 合集 API 原始数据
- `exp/unibot_round1/tasks.json`：32 任务统计
- `exp/unibot_round1/instructions.json`：32 任务×5 语言变体
- `exp/unibot_round1/rows_*.json`：6 任务各前 1,000 帧
- `exp/unibot_round1/residual_transfer.py` + `residual_transfer_results.json`：跨任务残差 pilot
- `exp/unibot_round1/cloud_edge_sim.py` + `cloud_edge_results.json`：云边延迟仿真
- `exp/unibot_round1/live_flight_summary.json`：live flights 统计
- `/tmp/live_manifest.json`、`/tmp/live_flights/*.jsonl`：live flights 原始 manifest/日志
- `/tmp/unibot_submission`：PR #1 conformance 复现目录

---

## 12. 本轮产物文件清单

| 文件 | 内容 |
|---|---|
| `exp/unibot_round1/collection.json` | HF 合集 API 全量 JSON |
| `exp/unibot_round1/tasks.json` | 32 任务 episodes/frames/hours/avg_s/downloads |
| `exp/unibot_round1/instructions.json` | 32 任务×5 语言变体 |
| `exp/unibot_round1/rows_*.json` | 6 任务各 1,000 帧（rows API） |
| `exp/unibot_round1/residual_transfer.py` | 跨任务残差 pilot 脚本 |
| `exp/unibot_round1/residual_transfer_results.json` | 跨任务残差结果 |
| `exp/unibot_round1/cloud_edge_sim.py` | 8 路云边延迟仿真 |
| `exp/unibot_round1/cloud_edge_results.json` | 仿真结果 |
| `exp/unibot_round1/live_flight_summary.json` | live flights 汇总（31 manifest / 9 长 episode） |
| `/tmp/unibot_tasks/*.parquet` | 32 任务 meta/tasks.parquet |
| `/tmp/live_manifest.json`、`/tmp/live_flights/*.jsonl` | live flights 原始数据 |
| `/tmp/unibot_submission` | PR #1 conformance 本地复现（9/9 通过） |
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛（第1轮：分布外泛化 / 云边协同 / 用户测试）

> 检索与实测日期：2026-12-31。本轮在上一轮 FORGE-32（U1–U6）基础上深化与修剪，不推倒重来；所有外部结论与实测数据均可在产物区证据台账追溯。

## 0. 一句话判断

UniBot 的下一阶段杠杆不是“更大的 VLA”，而是把 FORGE-32 的接触/技能/长程运行时做成**对 OOD 可感知、对延迟可调度、对人类干扰可恢复**的闭环：VFORCE 提供无传感器接触/异常信号，D-SKILL++ 提供共享技能与转移，ENDURE-LH 提供事件账本/预算/干预恢复；新增 **AXIS-OOD**（五轴 OOD 覆盖审计 + 在线门控/校准）、**AERO-SERVE**（边缘 executive + 共享云端 VLA 的延迟感知服务）、**USER-GRID**（五轴用户测试/人为干扰注入/失败分类/金丝雀）。**本轮最值得押注：以 AXIS-OOD 的 OOD 分数作为 FORGE-32 的统一门控，由 AERO-SERVE 在边缘执行保守/缓存动作、把重计算异步交给云端，并用 USER-GRID 在提交前证伪。**

## 1. 思考过程（可审计摘要）

1. **先看 OOD 泛化**：官方五类泛化轴是位置/干扰物/背景/未见物品/人为干扰，每任务各 2 次；32 任务各带 5 条语言 paraphrase；公开头部成功率仅约 30%。文献从“事后失败检测”（Foresight、SAFECAST、ActProbe、SentryVLA）到“测试时适应”（T³VF、Retrieve-then-Steer、R2-VLA、COMET、Verify-Act-Distill）都在处理部署分布偏移，但 UniBot 没有真机 OOD 标签、官方步骤分细则也不可得，所以不能只追 OOD AUROC；必须把 OOD 分数接到可执行动作上（检索、保守原语、重规划、降速），并用五轴覆盖审计 + 下游增益双门禁。本轮跨任务残差试点（6 任务各前 1000 帧）发现：手臂去趋势动力学可跨任务迁移（RMS within 降 4.6–13.7×、跨任务降 5.5–13.0×），但夹爪残差尺度在任务间差 1.8–213×，固定阈值必然误报/漏报，需按任务或在线分位数校准。→ **AXIS-OOD（U6 升级）**。
2. **再看云边协同**：官方评测 N 台机器人并行、每台固定端口；共享后端允许，但必须并发安全、按 session 隔离；README §6 明确记录每次 `get_action` 的延迟、波动和动作统计规律，并可能随成绩展示，不能靠“回放陈旧 chunk”刷延迟。Live flights 实测（9 条长 episode，ColorArrangement）chunk 间隔 median 826.7ms、p95 950ms、p99 1079ms、max 1986.6ms；218 步 × 826.7ms ≈ 180.2s，正好撞 180 秒上限，任何额外延迟都要靠更少调用/异步/边缘执行抵消。8 路 × 约 1.2 call/s ≈ 9.7 QPS；本轮同步云 VLA 仿真：服务时间 S=0.35s 需 C≥4 副本、S=0.60s 需 C≥8、S=0.9/1.2s 即使 8 副本也超时；每 k=4 chunk 边缘缓存可把云端 QPS 降 4× 并消除停顿，但会引入约 2–3 chunk 陈旧度，必须做动作连续性/规律性检查。→ **AERO-SERVE（U7）**。
3. **再看用户测试**：官方把“人为干扰”作为五类泛化轴之一（每任务 2/10 次，占 20% 评测）。公开 live flights 31 条 ColorArrangement 中 22 条得 0 且只有 1–3 步，像是早期集成/配置/接口失败，而不是长程操作失败；9 条长 episode 均 106–220 步（多数 205–220）、得分 30/60/100（均值 70，sd 23.1），说明少量 trial 噪声极大；策略自报 conf 与得分 Spearman -0.05、holds 与得分 -0.45，说明自报置信度不可校准。HIL 文献（TIDE、PHIL、HandITL、ROVE、Supervise-Intervene-Improve、HRI 2026）共同指向：干预数据要能纠正、主动预览、置信感知恢复。→ **USER-GRID（U8）+ ENDURE-LH 的 IWR（干预感知恢复）**。
4. **修剪旧点**：`action_chunk_size` 是握手时固定的 `int≥1`，不是运行时可变参数 → 删除旧“按接触概率变 chunk 长度”设想，改为固定 T_a 的全局选择 + 块内原语 + 块边界重规划；删除在线 LLM/agentic、独立 RETRO、重生成式增广、CWAM-lite；AXIS 从“视觉增广”升级为“OOD 覆盖审计 + 在线门控/校准”，不做物理不真实的接触合成；EXOFF 保留但去掉变长 chunk。
5. **合成 FORGE-32 R1**：主线仍是 VFORCE + D-SKILL++ + ENDURE-LH + EXOFF，LEDT+ 先决；新增 AXIS-OOD/AERO-SERVE/USER-GRID 作为“泛化-延迟-人因”三条护栏。OOD 分数作为统一触发信号：高 OOD → 检索/保守原语/云端重规划/降速；高延迟 → 边缘缓存/异步/减少调用；检测到人为干扰 → IWR 暂停-重观测-续跑；所有触发都写入事件账本并进入 USER-GRID 回归。

## 2. 赛场硬约束与最新核实事实

| 维度 | 已核实事实 | 来源 |
|---|---|---|
| 赛制 | 32 任务；单一通才模型；每任务 10 次，五类泛化各 2 次（位置/干扰物/背景/未见物品/人为干扰）；单次 180 秒超时失败；按平均成功率→步骤分→提交时间排序 | 官方规则/挑战页（检索 2026-12-31） |
| 接口 | `metadata/get_action/reset`；`control_space` 为 `joint`/`ee` 互斥；`action_chunk_size` 为握手时固定 `int≥1`；`obs_delta_indices` 同时决定传哪些观测与时间堆叠；`image_resize` 可降带宽；`observation.language` 偏移必须 `[0]` | 官方 `unibot_submission` README + PR #1（2026-12-22） |
| 动作/观测 | 4 路相机 + 本体状态；**无力/触觉/电流/温度**；动作块按固定 T_a 开环执行；动作需 float32/形状匹配/含 `meta.token`；`action_chunk_size` 不接受 bool/float/str | README + PR #1 conformance tests |
| 部署 | 选手自托管、官方远程调用；必须暴露 N 个连续端口（8765 起，N 以官方通知为准）；可多机部署；共享后端必须并发安全、按端口隔离 reset/历史；官方记录延迟、波动与动作统计规律，可能随成绩展示 | README §4/§6 |
| 数据 | 官方页面 32 任务/约 32,000 演示/169h；HF 合集实测 32 任务、33,276 episodes、18,282,246 帧、169.3h；每任务 5 条语言变体；4 路 640×480@30fps；长任务 ≥25s 共 6 个/52.8h，短任务 ≤12s 共 7 个/19.9h | 官方挑战页 + HF 合集/数据卡（检索 2026-12-31）+ 本轮解析 |
| 榜单 | 官方榜单页仍 Coming Soon；搜索索引前 3 约 MolmoAct/DexHacker 29.7%、WALL-OSS 28.5%、DreamZero 27.9%（步骤分约 38–39）；本地快照 per-task 数据疑似合成，仅作方向参考 | 官方榜单页 + 搜索索引 + 本地 `exp/unibot_leaderboard_20261102.json`（低–中置信度） |
| 公开实践 | TabTabTab 自报成功率 31.6%、步骤分 52.1、19/32 任务至少成功一次；8 台 G1 并行约 4h；子任务提示明显优于整任务提示；agentic LLM 因太慢被弃 | TabTabTab 博客（2026-12-18） |
| 失败审计 | palontologist 32 任务 Brain Router：10 任务 supervisor 未触发 close、9 任务分位数切阶段错误、13 任务后两段无视觉；ColorArrangement 30/30/40 | `palontologist/unibot-muscle-memory` `PROGRESS.md`（2026-12-22） |
| Live flights | 31 条 ColorArrangement：22×0（均 1–3 步，疑似早期集成失败）、1×30、5×60、3×100；9 条长 episode 106–220 步（多数 205–220）、均值 70/sd 23.1；chunk 间隔 median 826.7ms/p95 950ms/p99 1079ms；conf 与得分 Spearman -0.05，holds 与得分 -0.45 | HF `found34-unibot-live-flights`（2026-12-22）+ 本轮统计 |
| 跨任务残差 | 6 任务×1000 帧：手臂去趋势 RMS within 降 4.6–13.7×、跨任务降 5.5–13.0×；夹爪残差尺度任务间差 1.8–213×，固定阈值不可迁移 | 本轮 `residual_transfer.py` 实测（仅作 pilot） |
| 云边仿真 | 8 路、0.827s/chunk：同步云 VLA S=0.35s 需 C≥4，S=0.60s 需 C≥8，S=0.9/1.2s 即使 C=8 也超时；k=4 边缘缓存把 QPS 降 4×、消除停顿但引入 2–3 chunk 陈旧度 | 本轮 `cloud_edge_sim.py` 仿真（假设见产物区） |

## 3. 瓶颈诊断：证据 → 机会

| 瓶颈 | 证据 | 机会 |
|---|---|---|
| B1 五轴 OOD 泛化 | 五类泛化各 2 次；头部成功率约 30%；未见物品/背景/干扰物/人为干扰都直接扣分 | AXIS-OOD：五轴覆盖审计 + 在线 OOD 分数 + 校准/检索/保守动作门控 |
| B2 接触盲区 | 评测观测无力/触觉/电流/温度；动作块开环；接触密集任务长尾失分 | VFORCE：去趋势残差接触代理 + 块内柔顺原语；接触事件驱动切换/重试 |
| B3 原始残差不可直接用 | `PlugInEthernet` raw 残差被自由空间跟踪滞后主导；去趋势后 RMS 降约 10×且保留重尾 | 先训练自由空间动力学去趋势；跨任务手臂可迁移、夹爪需校准 |
| B4 阶段切换/终止 | 编排器选对下一步约 93.7%，但早期仅约 17% 会离开已完成步骤，最终约 90% | D-SKILL++ 技能图 + 进度 critic + 接触/夹爪后置条件 |
| B5 标签噪声 | 手工三阶段 + 分位数切标签：10 任务 supervisor 漏触发、9 任务切错、13 任务后两段盲跑 | 多源事件分段（残差/夹爪/末端运动/视觉）+ 强制标签审计；VLM 仅离线 |
| B6 长程与人为干扰 | 180 秒多阶段；人为干扰占五轴之一；缓存会被场景变化污染 | ENDURE-LH 结构化事件账本 + 预算调度 + IWR 干预感知恢复 |
| B7 延迟与并发 | live flights 218 步≈180.2s；p95 950ms；8 路并发约 9.7 QPS；同步云 VLA 副本需求高 | AERO-SERVE：边缘 executive + 共享云端 VLA、异步/缓存、固定 T_a 选择、延迟平滑 |
| B8 集成/配置失败 | 22/31 live episodes 仅 1–3 步得 0；PR #1 因 malformed metadata/action 专门加 conformance；缺 msgpack 会导致 server 起不来 | LEDT+：conformance 9 项、1–3 步 abort 监控、8 路 soak、依赖锁定 |
| B9 置信度/用户测试缺失 | conf 与得分 Spearman -0.05；holds 与得分 -0.45；重复 trial 方差大 | USER-GRID：五轴用户测试、人为干扰注入、失败分类、金丝雀、重复试验与校准 |

## 4. 本轮创新点清单

### U1（P0，旗舰）D-SKILL++：接触事件驱动的共享技能与转移编译器

- **核心**：从 32 任务演示中自动检测事件边界（夹爪开合/stall、VFORCE 接触/滑移/释放、末端抬升/运输），跨任务聚类成共享技能图；每个技能附 `pre/post/contact/failure` 条件；训练进度 critic 与转移分类器。新增：利用每任务 5 条语言 paraphrase 做技能/指令鲁棒性检查；未见物体/背景时优先检索最近技能与演示。
- **为什么新**：头部靠子任务提示仍被“何时切换”卡住；palontologist 证明手工阶段/分位数标签会错。D-SKILL++ 把“分段—技能图—转移条件—进度”做成自动、可审计的编译器，且不增加本体数据。
- **评估/门禁**：held-out 边界 F1 ≥0.80；标签审计通过；下游相对整任务提示 +3pp 成功率或 +3 步骤分；否则回退人工种子技能表。
- **成本/风险**：CPU 分段 + 小模型；接触密集任务边界弱、自动标签噪声。

### U2（P0，旗舰）ENDURE-LH：长程事件账本、预算、干扰与 IWR 运行时

- **核心**：有界事件账本（当前技能、物体/进度状态、最近事件、重试、缓存年龄、剩余预算 $B_t$）；视觉场景变化/人手进入检测触发的缓存失效；按技能剩余时间调重规划频率与块边界；时间不足时切换到可完成末步骤/安全收尾；合并原 RETRO 的片段检索（仅作技能/转移先验，<50ms）。新增 **IWR（Intervention-Aware Recovery）**：检测人为干扰/遮挡/物体被移动 → 暂停当前块、退回安全姿态、重观测、更新账本、从当前进度续跑；无法恢复时执行安全收尾。
- **关键实证**：live flights 218 步×826.7ms≈180.2s，延迟余量几乎为 0；每 10ms/call 额外延迟≈2.2s；p95 950ms 若持续会超时。因此预算调度必须和 AERO-SERVE 的延迟/缓存策略联动，不能只做离线规划。
- **为什么新**：公开工作只零散用缓存/16 步技巧；长程记忆论文指出压缩/更新是瓶颈。ENDURE-LH 把“时间预算 + 事件记忆 + 人为干扰恢复”统一进运行时，直接针对超时与干扰轴。
- **评估/门禁**：超时率降 ≥30%；P95 ≤1.2s；8 路 4h 无串扰/崩溃；成功率不降；干扰轴有增益；IWR 恢复时间与进度保留优于无恢复基线。
- **成本/风险**：低–中；过度保守 finalize 会丢步骤分，误报干扰会频繁清缓存。

### U3（P0，旗舰核心）VFORCE：去趋势命令-状态残差虚拟接触/力代理（含跨任务校准）

- **核心**：训练自由空间动力学预测器 $f_\psi$，用去趋势残差 $\tilde r_t=s_t-f_\psi(\cdot)$ 加命令差/速度/夹爪相位/历史，训练轻量接触头输出接触概率 $c_t$、虚拟接触向量 $v_t$、stall/slip 候选；作为技能转移、进度、重试与 EXOFF 条件。新增：**按任务/在线分位数校准残差阈值**，并用 OOD 分数门控接触判定。
- **关键实证**：`PlugInEthernet` 首个 parquet 129,272 行/211 episodes；测试集 22,045 帧；左臂 raw RMS 0.1131→去趋势 0.0099（q99 0.3465→0.0345），左夹爪 0.2519→0.0250（q99 0.35→0.1167），q999 仍高（0.0622/0.1955）。本轮 6 任务×1000 帧 pilot：左/右臂去趋势 RMS within 降 4.6–13.7×，跨任务训练仍降 5.5–13.0×；但夹爪残差尺度在任务间差 1.8–213×（HangCup 左夹爪 raw RMS 0.0069 vs Unlock 右夹爪 0.4203）。**结论：必须去趋势；手臂动力学可迁移，夹爪阈值必须校准；无接触标签前不能声称检测 F1。**
- **评估/门禁**：去趋势 RMS 至少比 raw 降 5×（已实测约 10×）；跨任务 leave-one-out 手臂保持 ≥5×；接触标注 F1 ≥0.75；下游接触任务 +3pp 或 +3 步骤分；否则降级为辅助特征。
- **成本/风险**：轻量模型；残差跨任务尺度漂移、无真实力标签、不能把代理量宣称为牛顿力。

### U4（P1，低风险增益，修剪版）EXOFF：接触感知残差动作与块内柔顺原语

- **核心**：动作分解 $a=a^{free}+\delta a^{contact}$；冻结底座先训低秩残差头；块内封装渐进压入、螺旋搜索、小幅往复、夹紧-停顿、回退等原语；**固定 `action_chunk_size`**，在块边界重规划；块内前馈 + 块边界反馈；加急动度/方向反转正则。删除旧“运行时变长 chunk”设想。
- **评估/门禁**：接触任务 +3pp 或 +3 步骤分；非接触任务回归 ≤1pp；动作规律性无异常（急动度/反转/离群值）；否则只保留残差头。
- **成本/风险**：低成本；残差头拟合噪声、块内原语与几何不匹配。

### U5（P0，先决设施）LEDT+：契约/回放/注入/并发/用户测试的数字孪生

- **核心**：在旧 LEDT 上增加：PR #1 conformance 9 项测试（metadata/action/WebSocket）；1–3 步早期 abort 监控；live flights 回放（残差/延迟/动作规律性）；自由空间跟踪滞后 + 接触/卡滞/滑移注入；固定 chunk 开环执行模拟；8 路并发 soak（N 个连续端口、共享后端状态隔离）；依赖锁定（numpy/msgpack/websockets/Pillow）；USER-GRID 测试脚本入口。
- **关键实证**：本轮本地复现 PR #1：安装 `msgpack/websockets>=13/Pillow` 后 9/9 通过；首次失败正是缺 `msgpack` 导致 server 起不来，说明“接口/依赖”是真实早期失败源。
- **评估/门禁**：conformance 全过；8 路稳定；1–3 步 abort 可定位；接触注入可检出；配置错误被拦截；否则不放大训练/不提交。
- **成本/风险**：工程为主；代理指标与真机偏差。

### U6（P1，升级）AXIS-OOD：五轴 OOD 覆盖审计 + 在线门控/校准

- **核心**：离线按五轴（位置/干扰物/背景/未见物品/人为干扰）审计 32 任务覆盖与失败模式；用每任务 5 条语言 paraphrase 检查语言鲁棒性；在线用轻量 OOD 分数（视觉特征 novelty/能量分数、VFORCE 残差尺度漂移、动作不确定性/ActProbe 类信号）输出 $o_t$；高 $o_t$ 触发检索最近成功演示（Retrieve-then-Steer/R2-VLA 思路）、保守原语/降速、云端重规划（AERO-SERVE）或更频繁重观测。用 conformal/分位数校准控制误报；按任务/轴报告，不混成单一分数。
- **为什么新**：现有 OOD 工作多在仿真或单轴，UniBot 的五轴评测 + 无真机 OOD 标签 + 无传感器接触约束需要“审计—门控—动作”闭环；本轮跨任务残差说明“固定阈值”会跨任务失效，AXIS-OOD 把校准作为一等公民。
- **评估/门禁**：五轴覆盖审计覆盖 32/32 任务；OOD 检测 AUROC ≥0.70（有标签子集）/ECE ≤0.10；下游 OOD 轴 +2pp 成功率或 +2 步骤分；seen 轴回归 ≤1pp；否则只保留审计报告。
- **成本/风险**：低–中；不做重生成式增广/物理不真实接触合成；OOD 分数可能过保守，需门控阈值与回退。

### U7（P1，新增）AERO-SERVE：延迟感知的边缘 executive + 共享云端 VLA 分层服务

- **核心**：每个端口/机器人有轻量边缘 executive（VFORCE/D-SKILL/ENDURE、观测裁剪/`image_resize`、动作平滑/校验、缓存与回退），重 VLA 放共享云端/GPU 后端；云端按 session 隔离、并发批处理；边缘按 chunk 边界异步请求云端，云端慢时用“计划内缓存/检索动作/保守原语”顶住，但必须做动作连续性/规律性检查，不能无脑回放陈旧 chunk；按 OOD/事件触发云端重规划；固定 T_a 全局选择（8/16）权衡调用频率与开环长度；监控 p50/p95/p99 与超时预算。
- **关键实证**：8 路×0.827s/chunk 同步云仿真：S=0.35s 需 C≥4、S=0.60s 需 C≥8、S=0.9/1.2s 即使 8 副本也超时；k=4 边缘缓存 QPS 降 4×、消除停顿但引入 2–3 chunk 陈旧度；README §6 记录延迟波动/动作规律性，缓存/回放必须平滑且可解释。
- **评估/门禁**：8 路 soak 无超时/串扰；p95 ≤1.2s（目标 ≤0.85s）、p99 ≤1.5s；云端 QPS 降 ≥2×；动作规律性/离群指标不劣于基线；成功率不降；否则回退为“每端口独立副本”或同步模式。
- **成本/风险**：低–中（工程/服务）；陈旧动作被判定异常、云端故障、状态串扰、网络抖动；本身不是策略增益。

### U8（P1，新增）USER-GRID：五轴用户测试 + 人为干扰注入 + 失败分类 + 金丝雀

- **核心**：提交前按官方五轴做分层测试：选 8 个金丝雀任务（长/短/接触/双手各 2 个）× 五轴 × 至少 2 次重复；高方差任务追加重复；全 32 任务做 1 次 smoke。人为干扰脚本：手入镜/遮挡、移动物体、碰触机器人、突然指令/语言变化；记录恢复时间、进度损失、缓存失效、误报 OOD、安全收尾。失败分类：接口/依赖（1–3 步 abort）、感知/归一化、抓取/接触、技能切换/终止、超时、人为干扰、OOD；每周审计并回灌 LEDT+。建立“用户/干扰者/监督者”三角色脚本，参考 HIL 文献的主动干预与置信感知恢复；用重复试验估计方差，避免单次 trial 结论。
- **关键实证**：live flights 31 条中 22 条 1–3 步得 0（疑似集成失败），9 条长 episode 均值 70/sd 23.1；conf 与得分 Spearman -0.05、holds 与得分 -0.45；说明必须测“接口/集成”和“校准”，不能只看平均分。
- **评估/门禁**：金丝雀全过；8 路 soak 中 1–3 步 abort 为 0；失败分类覆盖 ≥90% 失败；人为干扰轴恢复时间/进度保留优于基线；提交前无回归；否则阻塞提交。
- **成本/风险**：低（流程/工具）；测试集过拟合、人工评分不一致、测试耗时；用分层金丝雀与脚本化干扰缓解。

### 已修剪/不进主线

- 删除“运行时变长 chunk”（接口固定 T_a）；删除在线 LLM/agentic；删除独立 RETRO（合并进 ENDURE-LH/AXIS-OOD 检索）；删除重生成式增广与物理不真实接触合成；删除 CWAM-lite（算力/收益不匹配，待 VFORCE+LEDT+ 过门禁后再议）。

## 5. 优先级与 FORGE-32 组合

| 创新点 | 预期收益 | 证据强度 | 成本 | 风险 | 优先级 |
|---|---|---|---|---|---|
| U1 D-SKILL++ | 高：步骤分/成功率 | 高（子任务+切换证据） | 低–中 | 中 | **P0** |
| U2 ENDURE-LH+IWR | 高：长程/超时/干扰 | 高（180s+干扰轴+live flights） | 低 | 中 | **P0** |
| U3 VFORCE+校准 | 高：接触长尾 | 中–高（实测+跨任务 pilot） | 低 | 高（无真力标签） | **P0** |
| U4 EXOFF | 中–高：接触动作 | 中 | 低 | 中 | P1 |
| U5 LEDT+ | 中–高：防假失败 | 高（22/31 早期 0 分+PR #1） | 低 | 中 | **P0（先做）** |
| U6 AXIS-OOD | 高：五轴泛化 | 中–高（五轴+文献+残差 pilot） | 低–中 | 中 | P1 |
| U7 AERO-SERVE | 高：延迟/并发/超时 | 中–高（live flights+仿真） | 低–中 | 中 | P1（N≥8 且 S≥0.6s 时升 P0） |
| U8 USER-GRID | 中–高：防集成失败/人因 | 高（22/31 早期 0 分+HIL 文献） | 低 | 低–中 | P1 |

**FORGE-32 R1 数据流**：

```text
离线：官方 33k 演示/5 语言变体 → 事件分段/技能图(D-SKILL++) + 进度 critic
                  → 自由空间动力学 f_ψ → 去趋势残差 → VFORCE 接触头 + 按任务/在线校准
                  → 接触阶段动作差分 → EXOFF 残差头/原语库
                  → 五轴覆盖审计/校准(AXIS-OOD) + LEDT+/USER-GRID 门禁

在线：obs → 边缘 executive(AERO-SERVE)
          → VFORCE(c_t, v_t, 残差尺度) → OOD 分数 o_t(AXIS-OOD)
          → D-SKILL++(p_t, 转移) → ENDURE-LH(账本/预算/IWR)
          → 单通才底座 π0 + EXOFF → 动作块/柔顺原语
          → 高 o_t：检索/保守原语/云端重规划；高延迟：缓存/异步；人为干扰：暂停-重观测-续跑
```

**最值得押注**：**以 AXIS-OOD 的 OOD 分数作为 FORGE-32 的统一门控，配合 AERO-SERVE 的边缘保守执行与云端异步重规划**；它把“五轴泛化、180 秒延迟预算、人为干扰恢复”三个本轮灵感词接到同一套可测运行时上，且不需要重训超大 WAM。若只做一项，先做 **AXIS-OOD 的五轴覆盖审计 + 在线校准/门控**；若只加工程护栏，先做 **LEDT+ conformance + 8 路 soak**。

## 6. 当前最大风险

**最大风险是“OOD/接触/延迟信号看起来合理，但下游不增益”**：本轮跨任务 pilot 显示手臂动力学可迁移、夹爪尺度却差两个数量级；live flights 中 22/31 是 1–3 步早期失败，真正长程样本只有 9 条；云边仿真也基于假设的服务时间与 FCFS 队列。若把 OOD 分数、残差或缓存策略直接当结论，容易出现“离线指标漂亮、真机五轴不动”。缓解：所有新增点都设“下游成功率/步骤分 + 回归 ≤1pp”双门禁；先做 LEDT+ 与 USER-GRID 证伪；保留同步/独立副本回退；OOD/残差只作概率代理，不宣称为物理力；对 1–3 步失败单独归类为集成问题，不混入策略失败。

## 7. 下一轮待验证

1. 在官方规则允许的范围内确认：单通才策略 + 任务无关 OOD/事件运行时/检索记忆/云边服务是否计分；N 的最终值、端口/共享后端限制；是否允许 `image_resize`/最小观测子集以降低延迟。
2. 用 32 任务 × 5 语言变体做 AXIS-OOD 覆盖审计；在至少 4 个任务上人工标注 OOD/接触区间，跑 VFORCE 接触头 + 在线分位数校准，报告 AUROC/ECE/F1 与下游增益。
3. 搭 AERO-SERVE 最小闭环：8 路端口 + 共享后端 + 异步请求 + 动作连续性检查；在 LEDT+ 里跑同步 vs 边缘缓存 vs 独立副本，测 p95/p99、超时率、动作规律性。
4. 实施 USER-GRID 金丝雀（8 任务×五轴×2 次）+ 人为干扰脚本；把 1–3 步 abort、失败分类、恢复时间接入看板；验证 IWR 在干扰轴上的增益。
5. 补全官方步骤分细则与 4–10 名榜单；复核 live flights 22 条 1–3 步失败的原始日志原因（接口/依赖/配置），据此更新 conformance 门禁。
<!-- IDEA:END -->
