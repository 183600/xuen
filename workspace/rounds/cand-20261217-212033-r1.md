<!-- IDEA:START -->
# 想法区 · U60（灵感词：情感计算 / 可用性评估 / 联邦学习）

> 灵感驱动研究循环 · 本轮（2026-12-17）· 模拟人类研究者思考过程 · 承接 U59 · 赛事锚定：UniBot-V1 世界挑战赛（宇树科技，任务集 DAPTO 2）

## 先核查，后推进（本轮检索 2026-12-17；完整证据表见产物区 §0）

- **榜单复核**：leaderboard/runs 直抓本轮是**纯加载动画壳**（7.3KB、空 title、无「Coming Soon」文案——比上轮更空），无任何静态数据。**维持 U59 的 8 行快照**（榜首 MolmoAct/DexHacker 29.7% / 39.0；前 8 平均 25.2% / 33.8；失败集步骤分 s_f≈13.2–13.4），待登录复核。
- **接口复核**：unibot_submission README raw 再抓与 U58/U59 一致（metadata/get_action/reset、obs_delta_indices 双重语义、image_resize、language 单 str、token 双重校验：handshake + 每步 meta.token），无变化。
- **数据集复核（本轮实质新证据）**：collection 页面本轮**直抓成功**（334KB 静态渲染），标题「UniBot-V1 Challenge Dataset」，**32 个 G1_Dex1_* 任务数据集全名逐一确认**；但数据集**本体 lastModified = 2026-10-14**，晚于 U59 记录的 collection 更新（09-11）——本体有过一次更新，内容变更未知；行数口径抽查：HangCup 194,564 / ColorArrangement 625,771 / PlugCharger 463,451 rows（帧级，无法直接换算 episode 数）→ 列入 E0-⑧ 用 datasets-server 逐任务核对 schema/episode 快照。
- **官方 org 动向（S32/S33 新）**：unitreerobotics 名下 478 个数据集，2026-12 仍活跃（G1_WBT_SMPL_Brainco_* 系列 12-09 更新），但无 unibot 新评测资产；collection 内发现官方额外桌面操作数据集 **unifolm-g1-table-top-manipulation-dataset** 等同源自家系列（size API 未开放，gated 待核）——潜在的官方补充数据源；社区已出现官方数据「训练就绪」重处理版 **RooibosT/g1_dex1_unifolm_3cam_16d_no_redgripper**（2026-07，3 相机 16 维）——P0 数据管线可复用其格式约定。
- **本轮文献新锚（arXiv API，https 通道）**：意图预判族——HUI360（2608.11051，人机交互预判数据集+基线，2026-08）、Anticipating Human Intention for Full-Body Motion Prediction in Object Grasping/Placing（2007.10038）、Human Motion Prediction for HRC（2609.32346，2026-09）、PEAR（2407.21510）；聚合族——**Task Arithmetic through the Lens of One-Shot Federated Learning（2411.18607：任务向量聚合 ≡ 单次联邦学习，正是本轮的理论桥）**、Task Arithmetic in the Tangent Space（2305.12827）、LoRA-FAIR（2411.14961）/pFedLoRA（2310.13283）；梯度冲突活跃问题——Proactive Gradient Conflict Mitigation（2411.18615）、GCond（2509.07252）。

## 直觉驱动（三个灵感词的转化路径；从 U59 学到的：先核证据，再动清单）

U59 的 SCOPE 主轴 + I578 护盾 + I579 锻造 + 闸门制路线图经本轮核查无推翻理由，全部保留。三个灵感词都偏「远」，像人类研究者一样先做**同构转化**而不是硬贴：

1. **情感计算 → 干扰者意图预判（I580，I578 的前馈级）**：情感计算的本质抽象是「从外部可观测信号推断不可观测的内部状态」（表情→情绪）。UniBot 人为干扰轴上的同构问题：从**人手运动学**（速度曲线、朝向、轨迹外推）推断干扰者的**意图**（要移哪个物/要遮挡哪台相机/要夺工具/要推机身）与**到达时间**。I578 是响应式（检出→freeze→分类→处置，接触后才有证据），I580 是前瞻式（意图在接触前显形于运动学，可提前 0.3–0.6s 触发预处置）——检测窗口前移，是 s_f 池的期望值放大器。文献恰好成链：全息意图预测（2007.10038）→ 交互预判挑战（2605.20901 VISTA）→ 人机交互预判数据集（2608.11051 HUI360）。**I580 不替代 I578，挂为其检测通道的前馈级**（定义 212）。
2. **可用性评估 → 双落点（I581）**：HCI 的「可用性」= 用户能否顺畅完成任务。UniBot 语境的「用户」有两个：(a) **评测 harness**——任何一次 reject/超时/状态泄漏都是隐性扣分，把 SRE 的 SLO 思想引入：零 reject、延迟 p99 ≤ 0.6·T_a·Δt、N 端口并发无串扰、异常输入（黑帧/乱序帧/空 language）不崩、32×R 长跑无泄漏，落成**预检套件**（E13）并绑进 G1/G3 闸门；(b) **32 个任务本身**——离线计算**任务可用性画像** U_τ =（步骤分密度 ρ、失败成本 κ、恢复难度 χ、干扰暴露面 ξ），由 I569 锚图与计分规则派生，喂给 I572 做**画像加权预算分配**（把时间预算往「分密度高、失败成本低」的阶段倾斜）。半创新点定位：工程卫生升级，不占主创新预算，但产出两张硬表。
3. **联邦学习 → 任务隔离训练-聚合（I582，本轮主线 p 侧最大增量）**：单队竞赛没有多方数据，联邦学习的隐私动机不适用；但其**核心机制抽象**——「数据分而不混、模型聚而合一」——恰好命中多任务微调的真实痛点：32 个异质任务（抓放/排列/插接/开锁/装袋/分拣）在单一 LoRA 容量下梯度冲突（2411.18615、2509.07252 佐证这是活跃问题），混训互相拉扯可能是榜首 p=29.7% 也未解决的隐性瓶颈。方案：按 I569 锚图的**接触模式签名**（抓/排/插/锁/装/倒）把 32 任务聚成 5–6 簇，每簇独立训练 adapter（数据不交叉=「客户端隔离」），推理时 **I576 任务路由选簇 adapter（零合并成本）**；FedAvg 加权平均与 task-arithmetic 合并（A_0 + Σα_k(A_k−A_0)）作为**路由失效兜底**——理论桥现成：任务向量聚合 ≡ 单次联邦学习（2411.18607）。**I582 是 I571 训练组织的替代方案，由 E12 三设置消融裁决**（混训 vs 簇训+路由 vs 簇训+FedAvg），不达标自动退回混训，不占主线风险。

本轮**不推倒重来**：I561–I579 与定义 196–211 全部保留；新增 I580/I581/I582、E12/E13、E0-⑧、定义 212–214、R616–R619、S32–S37。

## 问题归纳（1–16 承 U59 有效，本轮新增 17–19）

17. **干扰者意图不可观测且响应窗口极窄**：I578 的证据（IoU 与门）在接触/明显动作后才成立，人手动作从启动到完成常 <0.5s——响应式护盾可能「追不上」；预判能把窗口提前多少、误报代价多大，需 E10 前馈级消融定量。
18. **多任务混训冲突未被任何头部方案显式处理**：单模型赛道必然要在一个权重里装下 6 类异质操作模式；无公开证据表明头部方案做了任务隔离/聚合设计——这可能是一块无人认领的 p 侧增益。
19. **提交可靠性没有量化标准**：评分之外，接口层任何一次超时/崩溃/状态串扰都是纯损失且不可见——SLO 指标与预检套件缺位，事故只能靠官方评测「现场暴露」。
（附：数据集本体 2026-10-14 变更未复核 → 并入 19 的工程面，E0-⑧ 处置。）

## 解法构想（一行版；完整清单见产物区 §3）

I561–I579 全保留（SCOPE 主轴 + PAS 护盾 + SSF 锻造）· **I580 意图前馈护盾（新，挂 I578 检测通道前馈级）** · **I581 评测可用性工程（新：任务画像→I572 预算 + 预检套件→闸门）** · **I582 任务隔离联邦聚合（新：簇训 + I576 路由 + FedAvg 兜底，E12 裁决）** · 工程卫生：I567 平滑限速 / I568 N 端口 serving。

## 修剪清单（显式冻结/合并映射）

- **保留**：I561–I579 全部；定义 196–211；E0–E11；§9 路线图框架。
- **挂接**：I580 挂入 I578 检测通道（前馈级，非替代）；I581 的画像表是 I572 的离线输入、预检套件是 G1/G3 闸门的新闸门项。
- **条件采用**：I582 是 I571 训练组织的**候选替代**——E12 三设置消融达标才转正，否则退回混训（转正与否都不影响主轴结构，这是「低耦合创新」的纪律）。
- **冻结不变**：U47–U55 信任机器继续冻结。
- **新增**：I580/I581/I582；E12（聚合消融）/E13（预检套件）；E0-⑧（数据 schema/episode 快照复核）；定义 212–214；R616–R619；S32–S37。

## 最值得押注（一句话）

**全局押注不变（I578 干扰感知护盾仍是 s_f 池的第一杠杆），本轮增量押注 I582「任务隔离联邦聚合」**——它是三个灵感词中唯一直接作用于主线成功率 p 的增量：32 任务异质性 × 梯度冲突文献佐证 × 理论桥现成（task arithmetic ≡ one-shot FL）× 与 I576 路由零成本对接 × E12 三任务消融可在一周内裁决、不达标即退回混训零残留——「下注便宜、赔率可观」的创新点在清单里最稀缺，值得优先验证。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 60. 意图前馈护盾 · 可用性工程 · 任务隔离联邦聚合 · SCOPE + LGR/TIR + PAS/SSF/UAP/FLA（UniBot-V1 竞赛特化 · 承接 U59）

### 0. 检索核查更新（本轮检索日期：2026-12-17；U57–U59 的 S1–S31 仍有效，此处只列复核与新增）

| # | 来源 | 链接 | 核实结果 |
|---|---|---|---|
| S1-复核 | 排行榜/Runs 直抓 | https://unibot.unitree.com/leaderboard.html ；https://unibot.unitree.com/runs.html | 本轮为**纯加载动画壳**（7.3KB、空 title，连上轮的「Coming Soon」文案都无），仍无静态数据。**维持 U59 快照 8 行**（榜首 MolmoAct/DexHacker 29.7% / 39.0；前 8 平均 25.2/33.8；s_f≈13.2–13.4），待登录复核 |
| S5-复核 | 提交模板 README（raw 再抓） | https://github.com/unitreerobotics/unibot_submission | 与 U58/U59 记录一致：metadata/get_action/reset；obs_delta_indices 双重语义；image_resize；language 单 str episode 内不变；**token 双重校验**（handshake 校验 metadata.token + 每步返回值内 meta.token 保留键）；N 连续端口 8765 起；§6 延迟与动作统计可能公示。无变化 |
| S6-复核 | HF collection 页面（本轮直抓成功） | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset | 334KB 静态渲染，标题「UniBot-V1 Challenge Dataset」；**32 个 G1_Dex1_* 任务数据集全名逐一确认**（HangCup/ArrangePlates/ArrangeTestTubes/ZipUp/ColorArrangement/Unlock/DisconnectEthernet/ConveyorSorting/FruitCollection/FoldTowel/OrganizeBookshelf/FruitSorting/SpellRobot/OrganizePencilCase/OrganizeStationery/StackBowls/StoreCups/OrganizeTools/PackDoll/PackBag/PackPhone/StoreEarphones/StorePaddle/PaperCupStacking/PickOutBatteries/ToolboxStorage/PlugCharger/SyringeWaterTransfer/PlugInEthernet/PlacePhotoFrame/RemovePinnedNote/PourOutMedicine）；**数据集本体 lastModified=2026-10-14**（晚于 U59 记录的 collection 09-11 更新，内容变更未知）；行数抽查（帧级）：HangCup 194,564 / ColorArrangement 625,771 / PlugCharger 463,451 rows → E0-⑧ 逐任务核对 |
| S32-新 | 官方 org 全量数据集扫描 | https://huggingface.co/api/datasets?author=unitreerobotics&limit=1000 | 共 478 个数据集；2026-12 仍活跃（G1_WBT_SMPL_Brainco_* 系列 12-09 更新），**无 unibot 新评测资产**——官方无新仿真器/新任务集迹象 |
| S33-新 | collection 内官方额外数据资产 | 同 S6 页面 items | collection 还聚合了官方同源系列：**unifolm-g1-table-top-manipulation-dataset**、unifolm-wbt-dataset-v30、unifolm-r1-dex1 等——潜在的官方补充操作数据源（size API 未开放，gated 待核）；对 I574/I582 是资源增量候选 |
| S34-新 | 社区重处理版 | https://huggingface.co/datasets/RooibosT/g1_dex1_unifolm_3cam_16d_no_redgripper | 社区已发布官方数据「训练就绪」版（2026-07-04：3 相机、16 维、去红夹爪）——P0 数据加载管线可复用其格式约定，省自研转换成本 |
| S35-新 | 意图预判文献族（arXiv API，https 通道） | https://arxiv.org/abs/2608.11051 （HUI360，2026-08）；https://arxiv.org/abs/2007.10038 （全息意图预测抓放）；https://arxiv.org/abs/2609.32346 （HRC 人体运动预测，2026-09）；https://arxiv.org/abs/2407.21510 （PEAR）；https://arxiv.org/abs/2605.20901 （VISTA/Ego4D STOIA 挑战，2026-05） | 「从外部运动学推断操作意图」已有数据集+基线+挑战生态（Ego4D STOIA 是成熟评测任务）；HUI360 直接面向**人机交互预判**——I580 的可行性外部锚 |
| S36-新 | 聚合/联邦文献族 | https://arxiv.org/abs/2411.18607 （Task Arithmetic through the Lens of One-Shot Federated Learning）；https://arxiv.org/abs/2305.12827 （切空间任务算术）；https://arxiv.org/abs/2411.14961 （LoRA-FAIR）；https://arxiv.org/abs/2310.13283 （pFedLoRA）；https://arxiv.org/abs/2411.18615 （梯度冲突主动缓解）；https://arxiv.org/abs/2509.07252 （GCond） | **2411.18607 证明任务向量聚合 ≡ 单次联邦学习**（I582 理论桥）；切空间线性性支撑平均可行性（2305.12827）；联邦 LoRA 聚合工程有成熟做法；多任务梯度冲突是活跃问题（2411.18615/2509.07252）——混训冲突假设成立 |
| S37-复核 | 搜索引擎新快照 | Bing RSS / DDG lite | 仍不可用（RSS 失真/DDG 验证码）；无新公开榜单快照 |

**双源与待核状态**：榜单连续四轮无法直抓复核（四轮一致记录）；飞书规则（S7）未人工核读——干扰细则仍未知（E0-⑦ 维持）；**数据集本体 2026-10-14 变更内容未知**（新待核项 E0-⑧）；DAPTO 2 名称仍为第三方报道（S27）。

**关键核算（沿用 U59）**：$s=100p+(1-p)s_f$；榜首 $p=0.297,\ s=39.0 \Rightarrow s_f=13.2$；$s_f\to 20$ 平均 $+4.8$。本轮补一个 p 侧视角：前 8 名 $p\in[20.5,29.7]$ 的密集带说明**主线成功率仍是第一决定项**——p 每抬 1pp 平均 $+(100-s_f)\times 0.01\approx +0.87$；若 I582 净增益 2–4pp，等价于把 s_f 抬 1.7–3.5 的效果，且两者可叠加。

### 1. 本轮新证据分析（对 U59 判断的修正）

**P-情感（同构转化而非直接套用）**：情感识别在 UniBot 无直接评测位（机器人不出表情、评委不打「共情分」），但其方法学内核——「低维可观测信号 → 高维不可观测状态推断」——恰好是人为干扰轴的痛点：I578 的与门检测（IoU+运动异常）本质是**事后确认**，而干扰者从「伸手」到「得手」常 <0.5s。S35 文献族证明「手部运动学→操作意图+到达时间」可学（HUI360 把它做成了带基线的数据集任务；2007.10038 证明抓/放意图可从全身运动预测）。转化结论：给 I578 加一个**前馈级**（I580），在事件证据完备前先输出意图分布与预处置建议。

**P-可用性（两个「用户」的双落点）**：评测 harness 是隐藏用户——S5 复核确认每步返回必须带 meta.token、N 端口需并发+状态隔离，任何一次校验失败即该步作废；S6/E0-⑧ 的 schema 变更风险（本体 10-14 更新）同样属于「服务不可用」类事故。可用性工程的标准答案（SLO + 故障注入 + 预检）可直接平移。任务本身是另一个用户——U59 的 I572 均匀/启发式预算缺一个**数据驱动的任务难度-收益先验**，由锚图派生画像表补齐（I581）。

**P-联邦（机制抽象的迁移）**：联邦学习在单队竞赛中隐私动机不成立（唯一成立的 cross-silo 形态——与队友/其他队伍联邦——违背竞赛独立性，显式拒绝）。但其机制抽象「数据分而不混、模型聚而合一」正面命中 32 任务异质性问题：S36 证明 (a) 梯度冲突在大规模多任务学习中普遍且可主动缓解（2411.18615）；(b) 任务向量在切空间近似线性（2305.12827）；(c) **任务隔离训练+向量聚合在数学上就是 one-shot FL**（2411.18607）——我们不需要发明新理论，只需要把「客户端」重定义为「任务簇」。与 U59 的差异：I571 原是「基座 LoRA 微调」默认混训，本轮把训练组织方式升级为**簇训+路由+聚合三选一**，用 E12 裁决。

**P-数据（资源面两条新线索）**：S33 官方 unifolm 桌面操作大集（gated）与 S34 社区训练就绪版（3 相机 16 维）——前者可能扩充 I574/I582 的训练池（尤其对低 episode 任务），后者直接压缩 P0 数据工程时间。两者都写入 P0/P1 资源表。

### 2. 方案总体架构（SCOPE + LGR + TIR + PAS + SSF + UAP + FLA）

```
                    ┌──────────────── 离线（承 U59 + 本轮新增）──────────────────────────┐
                    │ I569 步骤锚图 ←【新 I581-a】任务可用性画像 U_τ 派生（ρ/κ/χ/ξ）       │
                    │ I574 回顾重标注数据引擎 ← I579-a 生成增强 +【S33/S34】补充数据源      │
                    │【新 I582】任务隔离联邦聚合：接触签名聚类 → 簇 adapter 训练            │
                    │    → I576 路由表 / FedAvg / task-arithmetic 合并（E12 裁决）          │
                    │ I570 验证器 / I571 目标条件化 VLA（基座 = 簇训或混训，E12 定）        │
                    │【新 I581-b】预检套件（异常注入/长跑/并发隔离）→ G1/G3 闸门输入        │
                    │【新 I580-训练侧】人手意图预判器（HUI360 式运动学特征 → 轻量分类头）    │
                    └────────────────▲───────────────────────────────────────────────────┘
                                     │ 权重/路由表/画像表/缓存
┌────────────────────────────────────┴─────────────────────────────────────────────────┐
│ 在线 PolicyService（N 端口；U59 ⓪–⑧ 全保留）                                          │
│ get_action(obs) @ chunk 边界：                                                        │
│ ⓪ I576 语言路由（episode 内一次解析缓存）+【新】簇 adapter 选择（I582 路由制）  [D0/D1] │
│ ① I562 残差接触 e_arm/e_grip → q_t                                          [D0<1ms] │
│ ② I570 进度信念 b_t,p_t + 故障诊断                                          [D1<50ms]│
│ ②½-a【新 I580】意图前馈：人手关键点 5 帧 → 意图分布 p̂(c)+到达时间 t̂_arr         [D1]  │
│      p̂≥τ_antic ∧ t̂_arr≤T_react → 预处置建议（pre-freeze/pre-hurry/pre-replan）        │
│ ②½-b I578 事件确认（IoU 与门 + 状态机）：证据完备 → 正式 dispatch（四出口）      [D1]  │
│ ③ I573 五轴偏移 σ_t（与 I578/I580 共享人手通道，语义分离）                    [D1]    │
│ ④ I572 得分预算规划：advance/retry/skip/park +【新】画像加权预算（U_τ 先验≤30%）  [D0] │
│ ⑤ I571 目标条件化 VLA 出块（当前簇 adapter）；I577 D2 预算 + VLA-Cache + 降级链  [D2]  │
│ ⑥ I575 软截断安全尾；⑦ I577 延迟补偿外推 + I567 率限平滑；⑧ 可选延迟垫片               │
└──────────────────────────────────────────────────────────────────────────────────────┘
```

分层说明：I580（前馈）在 ②½-a 只产**建议**，I578（确认）在 ②½-b 才产**指令**——预处置的低风险子集（pre-freeze）可越级即时执行，高风险子集（pre-hurry 加速、pre-replan 重排）必须经 I572 边际分审核。

### 3. 创新点清单（I561–I579 承 U59 保留；I580/I581/I582 本轮新增全展开）

**保留段（要点重述，全文见 U59）**：I561 轴对齐轻增强（I579 兜底层）· I562 残差接触证据 · I569 步骤锚图（rewind 数据结构 + 本轮新增接触模式签名，作 I582 聚类特征）· I570 进度验证器（干扰后信念重估门控）· I571 目标条件化 VLA（训练组织方式本轮流交 I582/E12 裁决）· I572 得分预算规划器（本轮新增画像加权先验）· I573 五轴偏移监测 · I574 回顾重标注引擎（恢复片段对挖掘 + S33/S34 补充数据）· I575 软截断安全尾 · I576 语言接地路由器（本轮升级：路由表扩展为「任务→簇 adapter」二级路由）· I577 分级推理栈 · I578 干扰感知护盾（四出口状态机）· I579 生成式场景锻造引擎（P1 图像级 / P2 世界模型试点）。工程卫生：I567 平滑限速 · I568 N 端口 serving。

---

**I580 IntentFeedforwardShield（干扰者意图前馈：运动学→意图分布→预处置；本轮新增）**
- **动机**：I578 的证据链（IoU 与门）在接触后完备，而人手动作 <0.5s——响应式窗口可能不够；s_f=13.2 的损失多发生在「检测到了但来不及」。S35 证明运动学→意图可学且已有成熟数据集/基线（HUI360、2007.10038）。预判把可反应窗口从「接触后」提前到「启动后 2–4 帧」。
- **与现有方案的差异**：SPR/我方 I578 均为**响应式**（证据完备才动作）；我方 I580 是**前瞻式**——输出的是意图分布 p̂(c) 与到达时间 t̂_arr，处置分两级：低风险预处置（pre-freeze）可越级即时执行（误报代价 = 白冻一瞬，无害）；高风险预处置（pre-hurry 抢在干扰前完成当前阶段、pre-replan 阶段重排）必须过 I572 边际分审核（期望增益 > 干扰损失期望才执行）。文献中的意图预测均止步于「预测」，本方案把预测接进**计分预算决策**——这是竞赛语境独有的闭环。
- **组件**：①人手关键点检测（现成 INT8，与 I578 共享检测器）→ 5 帧窗口特征（速度/加速度/朝向单位向量）；②轻量意图头（MLP/1 层 GRU，D1 预算 <10ms）：输出 p̂(c)∈{move-object(j), occlude, grab-tool, push-body, none} 与 t̂_arr（轨迹外推与 W_τ/目标物包围盒交点时间）；③预处置决策（与 I572/I578 对接）：pre-freeze（p̂≥τ_antic ∧ t̂_arr≤T_react 即冻结受威胁资产走廊）；pre-hurry（仅当 I572 边际分 Δscore>0 且 I567 率限允许）；pre-replan（预判 grab-tool → 提前把工具阶段提前，重排需 I572 复核）。
- **技术可行性**：关键点 5 帧特征是 O(1) 计算；意图头 <0.1M 参数可 INT8；无新硬件、无接口改动；训练数据可用 I579 注入的合成人手段（S33 有官方人手数据生态可借）+ 本地演练台自采。
- **所需资源**：D1 预算内一个轻量头；合成/自采意图训练片段（~1–2k 事件）；E10 演练台扩展。
- **落地步骤**：①检测器/关键点管线确认（与 I578 共用）；②特征与意图头训练（合成+自采数据）；③τ_antic/T_react 在演练台标定（ROC 上选误报 <2% 的工作点）；④对接 I572 边际分审核与 I578 状态机（前馈建议 → 确认通道仲裁）；⑤E10 前馈级消融。
- **风险**：误预判（高阈值 + 低风险子集才越级 + 演练台标定）；人手遮挡下关键点漂移（与 I578 与门互为备份：前馈失效时退化为响应式，无净损失）；「pre-hurry 抢时间」与干扰者对抗可能违反竞技礼仪/安全（I567 率限硬约束 + 速度上限取官方动作限幅）。

**I581 EvaluationUsabilityEngineering（评测可用性工程：任务画像 + 提交 SLO + 预检套件；本轮新增，半创新点）**
- **动机**：评分之外的隐性损失面——接口校验失败（S5：每步 meta.token）、N 端口状态串扰、超时、异常输入崩溃、长跑内存泄漏、数据 schema 变更（S6：本体 10-14 更新）——任何一项都是「评测现场才暴露」的纯损失；同时 I572 的预算分配缺一个数据驱动的任务难度-收益先验。
- **与现有方案的差异**：U59 §9 已有「最稳提交 tag」，但只覆盖「版本可回滚」，未覆盖「服务可量化」；头部方案无从得知是否做过预检（无公开证据）。本点把 HCI/SRE 方法平移为两张表+一套件：**画像表**（喂决策）与 **SLO 表**（喂闸门）——不是新模型，是把可用性从「感觉稳」变成「指标绿」。
- **组件**：①**任务可用性画像**（定义 213）：U_τ=(ρ 步骤分密度, κ 失败成本, χ 恢复难度, ξ 干扰暴露面)，由 I569 锚图深度分布 + 计分规则 + 抓取走廊人迹概率离线派生；I572 预算改为画像加权：$w_s\propto \rho_s/(\kappa_s+\epsilon)$，clamp 上限（先验权重 ≤30%，防分布过拟合）；②**SLO 表**：零 reject、p99 延迟 ≤0.6·T_a·Δt、N 端口并发无跨 episode 泄漏（双开互发观测串扰检测）、异常输入四件套（黑帧/乱序帧/超大帧/空 language）不崩、32×R 连跑无性能衰减（>5% 即不绿）；③**预检套件**（E13）：提交前全自动跑 SLO 全项，产出报告，**G1/G3 闸门新增「预检全绿」必过项**。
- **技术可行性**：全部是工程实现（无训练、无新模型）；S33/S34 的现成格式约定降低 schema 风险。
- **所需资源**：1 台评测机 + 数小时长跑时间；画像派生是纯离线计算。
- **落地步骤**：①SLO 指标定义与探针实现；②异常注入四件套；③32×R 长跑脚本 + 衰减检测；④画像表派生（依赖 E0 锚图派生完成）；⑤绑定 G1/G3 闸门。
- **风险**：画像过拟合示范分布（R618：先验权重上限 30%）；预检覆盖不了评测端特有故障（与 E7 官方调试路径互补，调试模式下复跑预检）。

**I582 TaskIsolatedFederatedAggregation（任务隔离联邦聚合：簇训 + 路由 + 兜底合并；本轮新增）**
- **动机**：32 任务横跨 6 类异质操作模式（抓放/排列/插接/开锁拉链/装袋收纳/分拣倾倒），单一 LoRA 容量下梯度冲突（S36：2411.18615/2509.07252 证明冲突普遍且有缓解收益）；榜首 p=29.7% 与 2006 年 LIBERO 生态 86%+ 的差距说明「通才装下所有任务」正是本赛制最难处——任务隔离训练是教科书式解法，但推理端需要「多 adapter 的组织方式」，而这恰是联邦学习的聚合机制（S36：2411.18607 理论桥）。
- **与现有方案的差异**：混训（现有多任务 VLA 默认）vs 本方案「簇隔离 + 三级组织」：①**路由制**（首选）：I576 二级路由「任务→簇 adapter」，推理时只加载当前簇，零合并、零额外延迟（adapter 切换 = 换权重指针）；②**FedAvg**（兜底）：簇 adapter 按 |D_k| 加权平均成单 adapter（路由置信低/评测端不允许动态加载时用）；③**task-arithmetic**（精调）：$\tilde A = A_0 + \sum_k \alpha_k (A_k - A_0)$，α 由留出验证网格搜索。三级由 E12 数据裁决，且**互为降级链**（路由→平均→混训），任何一级失效都有下一级兜底。
- **组件**：①**接触模式签名聚类**：I569 锚图的接触序列（抓/插/倒/叠/旋/锁）编码为签名向量，层次聚类成 K=5–6 簇（人工复核边界任务，如 FoldTowel 归「双手织物」簇）；②**簇训**：每簇独立 LoRA（同基座同初始化 = FedAvg 共享起点），数据不交叉；③**聚合/路由**（定义 214）：路由表 + α 网格 + 簇间相似度检查 $\min_{k\ne l}\cos(A_k-A_0, A_l-A_0)<\theta_{merge}$ 时禁用合并只留路由（防平均抵消，R616）；④**I576 对接**：episode 内语言解析已得任务 τ → 簇 k 一次查表。
- **技术可行性**：LoRA 簇训并行（5–6 个小训练，单簇数据量 ≈ 总量/K）；推理端路由制零开销；聚合是向量运算；基座三候选（MolmoAct-7B-D / GR00T-N1.5 / VLA-0 式）均支持 LoRA 挂载。
- **所需资源**：训练算力 ≈ 混训总量（并行后墙钟时间反而更短）；无新数据（沿用 I574/I579 产出）；E12 评测算力同 E8。
- **落地步骤**：①签名聚类出簇表（P0 末）；②2 簇 × 2 任务试点训练（P1 前半）；③E12 三设置消融（P1 中）；④全簇扩展 + α 网格（P1 末）；⑤路由表/合并权重固化进 v0.2 tag。
- **风险**：平均抵消（R616：相似度阈值前置检查）；簇边界任务两头不讨好（边界任务双簇训练择优，成本仅一个训练）；评测端若限制进程内多权重加载 → 直接用 FedAvg 单 adapter（降级链第 2 级）；簇训过拟合小簇（LoRA rank 随簇数据量缩放 + 早停）。

### 4. 形式化定义（U60 定义 212–214；196–211 承 U58/U59 有效）

**定义 212（意图前馈与预处置）**：人手关键点序列 $h_{t-4..t}$，特征 $f_t=(v_t,a_t,\hat u_t)$（速度/加速度/朝向）。意图头输出
$$\hat p(c_{t+k}\mid f_t),\quad c\in\{\text{move-object}(j),\text{occlude},\text{grab-tool},\text{push-body},\text{none}\},\quad \hat t_{arr}=\arg\min_k\{\text{ray}(f_t)\cap B_j\ne\emptyset\}.$$
预处置触发：$\hat p\ge\tau_{antic}\wedge \hat t_{arr}\le T_{react}$。低风险子集（pre-freeze）越级执行；高风险子集（pre-hurry/pre-replan）需 I572 边际分审核 $\Delta s_{hurry}>\mathbb E[\text{loss}_{c}\mid \hat p]$。I578 确认通道（定义 208）仲裁：前馈与确认冲突时以确认通道为准。

**定义 213（任务可用性画像）**：任务 $\tau$ 的画像 $U_\tau=(\rho_\tau,\kappa_\tau,\chi_\tau,\xi_\tau)$：$\rho_s$=阶段 $s$ 的步骤分密度（锚图深度归一得分/单位时间）；$\kappa_s$=在 $s$ 处失败的期望步骤分损失；$\chi_\tau$=各阶段 rewind 可达性（定义 210 中 $\mathcal V_t$ 非空时的平均锚深度）；$\xi_\tau$=抓取走廊与任务相关区域的人迹暴露先验。I572 阶段预算 $w_s\propto \rho_s/(\kappa_s+\epsilon)$，clamp 至先验权重 ≤30%。

**定义 214（任务隔离联邦聚合）**：任务簇 $\{C_1..C_K\}$（I569 接触签名聚类），簇 adapter $A_k=\text{LoRA}(A_0, D_{C_k})$（同初始化 $A_0$）。组织方式三选一：
$$\text{(a) 路由制：}\ \pi(\tau)=k,\ \text{推理用 } A_k;\quad \text{(b) FedAvg: }\ \tilde A=\sum_k \tfrac{|D_{C_k}|}{|D|}A_k;\quad \text{(c) task-arith: }\ \tilde A=A_0+\sum_k\alpha_k(A_k-A_0).$$
合并前置检查：$\min_{k\ne l}\cos(A_k-A_0,\,A_l-A_0)\ge\theta_{merge}$，否则禁用 (b)(c)。降级链：路由 → 合并 → 混训（E12 数据决定默认档）。

### 5. 算法伪代码（U60 增量；U59 §5 的 I578/I579 部分继续有效）

```python
# ── I580 意图前馈（挂入 U59 shield 流程，②½-a）──────────────────────
def intent_feedforward(self, obs, ctx):                  # [D1 <10ms]
    h = self.hand_kpts_int8(obs)                          # 与 I578 共享检测器
    f = kin_feat(self.hist[-4:] + [h])                    # 速度/加速度/朝向
    p, t_arr = self.intent_head(f)                        # p̂(c), t̂_arr（定义 212）
    if p.max() < self.cfg.tau_antic or t_arr > self.cfg.T_react:
        return None                                       # 不触发
    c = p.argmax()
    if c == "none":
        return None
    if self.cfg.low_risk_only or c in ("occlude", "move-object"):
        return self.freeze_chunk(reason="pre-" + c)       # 越级：低风险预冻结
    # 高风险：pre-hurry / pre-replan 须过 I572 边际分审核
    gain = self.planner.marginal_gain(ctx)                # 完成当前阶段期望步骤分
    loss_exp = p.max() * self.profile.loss_of[c]          # 画像表 U_τ 的 κ/ξ 先验
    if gain > loss_exp and self.limiter.allows_rush():    # I567 率限硬约束
        return self.hurry_chunk(ctx) if c == "move-object" \
               else self.planner.reorder_stages(ctx, drop=c)   # pre-replan
    return None                                           # 审核不过：交给 I578 确认通道

# ── I582 簇训 + 聚合（离线，P1）──────────────────────────────────────
def federated_cluster_train(tasks, base, data):
    sig = {t: contact_signature(anchors[t]) for t in tasks}     # I569 签名
    clusters = hierarchical_cluster(sig, K=CFG.K)               # 5–6 簇，人工复核
    A = {}
    for k, Ck in clusters.items():
        A[k] = lora_fit(base, data[Ck], init=base.lora_A0)      # 同初始化簇训
    cos_min = min(cos(A[k]-base.lora_A0, A[l]-base.lora_A0)
                  for k, l in pairs(clusters))
    route = {t: cluster_of[t] for t in tasks}
    merged = None
    if cos_min >= CFG.theta_merge:                              # 合并前置检查
        merged = fedavg(A, weights={k: len(data[clusters[k]]) for k in A})  # (b)
        alpha = grid_search_merge(base, A, holdout)             # (c) α 网格
        merged = better_of(merged, task_arith(base, A, alpha), holdout)
    return {"route": route, "adapters": A, "merged": merged}    # E12 三设置评测

# ── I581 画像派生 + 预检（离线）──────────────────────────────────────
def usability_profile(tasks, anchors, scoring, corridors):
    prof = {}
    for t in tasks:
        rho = stage_density(anchors[t], scoring)          # 步骤分密度
        kap = fail_cost(anchors[t], scoring)              # 失败成本
        chi  = rewind_reachability(anchors[t])            # 恢复可达性
        xi   = corridor_traffic(t, corridors)             # 干扰暴露先验
        prof[t] = dict(rho=rho, kappa=kap, chi=chi, xi=xi)
    return prof                                           # → I572 画像加权预算

def preflight_suite(service):                             # E13：G1/G3 必过
    ok = service.handshake_ok() and service.no_reject(stress_n=500)
    ok &= service.p99_latency() <= 0.6 * CFG.T_a * CFG.dt
    ok &= service.no_cross_talk(n_ports=CFG.N)            # 并发无串扰
    for bad in [black_frame, shuffled_frame, oversized_frame, empty_lang]:
        ok &= service.survives(bad)                       # 异常四件套
    ok &= service.longrun(32, R=CFG.R, decay_tol=0.05)    # 长跑无衰减
    return ok                                             # 全绿才打 tag
```

### 6. 复杂度与资源预算（增量；U58/U59 §6 全表继续有效）

| 模块 | 离线/在线 | 复杂度 | 资源 |
|---|---|---|---|
| I580 意图头 | 在线 | 关键点特征 O(1) + 轻量头 <10ms INT8 | D1 预算内；无新硬件 |
| I580 意图头训练 | 离线 | 1–2k 事件片段，<0.1M 参数 | 单卡数小时 |
| I581 画像派生 | 离线一次 | 锚图统计 + 计分规则 O(\|tasks\|) | CPU 数小时 |
| I581 预检套件 | 离线评测 | 长跑 32×R + 注入四件套 | 1 台评测机数小时 |
| I582 簇训 | 离线 | K 个并行 LoRA 训练（总量≈混训） | 与 U58 训练预算同量级，并行缩短墙钟 |
| I582 聚合/α 网格 | 离线 | 向量运算 + 留出评测 | 单卡数小时 |
| E12 消融 | 离线评测 | 3 设置 × 2 簇试点 | 同 E8 算力 |

### 7. 实验设计（E0–E11 承 U59 有效；E0 增第 ⑧ 项；E10 扩展；新增 E12/E13）

- **E0-⑧（新增，P0）**：数据 schema/episode 快照复核——对 32 个 G1_Dex1_* 用 datasets-server 逐任务核对行数/episode 数/schema 字段（对照 S6 行数抽查），确认 2026-10-14 本体更新是否影响加载器；加载器按 schema 版本化，参考 S34 社区版格式约定。
- **E10 扩展（I580 前馈级）**：在 U59 E10 四项之上增加：①前馈 vs 响应 vs 无护盾三档，在「干扰提前量 t_arr ∈ {0.3, 0.6, 1.0}s」网格下的任务完成挽回率与步骤分代理；②误预判率（无干扰 episode 上 pre-freeze 触发率 <2%）；③pre-hurry 的边际分审核有效性（抢时间成功 vs 被反干扰的净得分对比）。预期：前馈级在 t_arr≤0.6s 区间比响应级挽回率 +3–5pp。
- **E12 聚合消融（I582，P1）**：3 设置对比——{混训单 LoRA} vs {簇训+路由} vs {簇训+FedAvg/task-arith}，先 2 簇试点（如抓放簇 {HangCup,StoreCups} + 插接簇 {PlugCharger,SyringeWaterTransfer}）：指标为各簇成功率、跨簇平均、簇内最差任务损失。预期：路由制 ≥ 混训 +2–4pp（对齐梯度冲突缓解文献量级）；若路由制不达标但合并达标，则取合并；两者皆不达标 → 退回混训，I582 关闭且零残留。
- **E13 预检套件（I581，P0 起）**：SLO 全项报告；G1/G3 闸门必过项；E7 官方调试模式下复跑以覆盖评测端特有环境。

### 8. 风险登记（R594–R615 承 U59 有效；新增 R616–R619）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R616 adapter 平均互相抵消 | 合并版低于最好单簇 | 中 | 合并前置相似度检查（定义 214）+ α 网格仅从留出验证选 + 路由制始终保留 |
| R617 意图误预判/对抗性抢跑 | 白冻结耗预算；pre-hurry 违规风险 | 中 | 高阈值 τ_antic + 低风险子集才越级 + I572 边际分审核 + I567 率限硬约束 + E10-②标定 |
| R618 画像过拟合示范分布 | 预算先验错位 | 低-中 | 先验权重 clamp ≤30%，I572 在线仍以 b_t/σ_t 实测为主 |
| R619 数据本体 2026-10-14 变更未复核 | P0 加载器不兼容 | 低 | E0-⑧ 快照核对 + schema 版本化加载器 + S34 格式参照 |

**最大风险（更新）**：仍为 R594+R595（评分点错位与示范外失败）；本轮新增面中 R616/R617 均有「零残留退路」（I582 退混训、I580 退响应式），不改变主轴风险结构；R612（生成伪影）仍由 E11 把关。

### 9. 分阶段技术路线图（增量更新；框架承 U59 §9）

| 阶段 | 时间 | 本轮增量内容 | 闸门增量 | 回滚点 |
|---|---|---|---|---|
| **P0 基线冲刺** | 第 1–2 周 | + E0-⑧ 数据 schema 复核；+ E13 预检套件骨架（SLO 四件套）；+ 簇签名聚类出簇表（纯离线）；+ S34 格式参照省数据工程 | G1 新增必过项：**预检全绿**；数据快照核对完成 | tag v0.1 |
| **P1 主线** | 第 3–6 周 | + I582 两簇试点 → E12 消融 →（达标）全簇扩展 + α 网格；+ I580 意图头训练与演练台标定 → E10 扩展；+ I581 画像表喂 I572 | G2 新增：**E12 路由/合并 ≥ 混训**（不达标则固化混训进 v0.2）；E10 前馈级挽回率 ≥ 响应级 +3pp（不达标则 I580 退响应式） | tag v0.2 |
| **P2 数据与收尾** | 第 7 周起 | + 聚合版全量 32 任务复验；+ S33 官方补充数据（若可得）并入 I574 混采；+ 预检套件全量长跑 | G3 新增：预检全绿（含 32×R 长跑无衰减）；路由表/合并权重固化 | tag v1.0（最稳提交） |

### 10. 修剪与继承表（U59→U60）

| 来源 | 处置 | U60 去向 |
|---|---|---|
| U59 I561–I579（SCOPE+PAS+SSF 全部） | 保留 | 定义 196–211 继续有效；清单见 §3 保留段 |
| U59 I571 目标条件化 VLA（默认混训） | 训练组织方式移交 | 由 I582/E12 裁决：混训 vs 簇训+路由 vs 簇训+合并；不达标退回混训 |
| U59 I569 锚图 / I572 规划器 / I576 路由器 | 保留+升级 | I569 新增接触模式签名（I582 聚类特征）；I572 新增画像加权先验（I581）；I576 路由表扩展为任务→簇 adapter 二级路由 |
| U59 E0 ①–⑦ / E10 | 保留+扩展 | E0 + ⑧ 数据快照复核；E10 + 前馈级三档对比 |
| U60 新增 | — | I580/I581/I582；E12/E13；定义 212–214；R616–R619；S32–S37；§9 闸门增量 |

### 11. 一句话押注

最值得押注的创新点：**全局押注不变（I578 干扰感知护盾仍是 s_f 池第一杠杆），本轮增量押注 I582「任务隔离联邦聚合」**——32 任务异质性 × 梯度冲突文献佐证 × 理论桥现成（task arithmetic ≡ one-shot FL，2411.18607）× 与 I576 路由零成本对接 × E12 一周可裁决、不达标退混训零残留：下注便宜、赔率可观、退路完备，是当前清单里性价比最高的未验证增量；I580 意图前馈与 I581 可用性工程分别作为 s_f 期望放大器与事故消灭器并行推进。
<!-- ARTIFACT:END -->
