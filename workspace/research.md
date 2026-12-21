# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 第 1 轮（灵感词：需求洞察 / UniBot-V1 / 泛化能力）

> 检索日期：2026-12-21。本轮是新循环第 1 轮；状态文件里的第 4 轮 SIM-INTERACT-PVS-EJD 是上一循环遗留，我按“保留内核、修剪不适配项”处理，而不是推倒重来。

## 0. 检索校正：先把赛题事实钉死

- **确认所指**：unibot.unitree.com 就是「宇树科技 UniBot 世界挑战赛 / UniBot World Challenge」，基于 Unitree G1、32 项真实桌面任务、5 类泛化、通才模型赛道、选手自部署 + 远程 API。没有发现更可能的其他 UniBot。
- **榜单口径要谨慎**：截至 2026-12-21，官网排行榜仍显示 “Coming Soon”，无法直接核验“榜首成功率不到 30%”。公开可查的最强单队战报是 TabTabTab：**31.6% 总成功率 / 52.1 平均步骤分，19/32 任务至少成功一次**（2026-12-18）。这与“头部约 30%”同处低位，结论不变；若你看到的是更早或内部榜单，以其为准。
- **规则关键句**：官方参赛手册明确“所有任务须基于同一模型完成，不得混合使用多个模型一起进行测试，但对模型类型不作限制（World Model、VLA 均可）”。这句话直接改变了架构选择：外部 VLM orchestrator + 动作模型的双模型编排即使有效，也有合规解释风险，最好把“选子任务”内化进同一个 checkpoint。
- **评分**：每任务 10 次，5 类泛化各 2 次，单次最长 180s；先按 32 任务总平均成功率排序，成功率相同再按平均步骤分，仍相同则提交更早者靠前。成功率的最小任务粒度是 1/32≈3.1pp，单次运行对总平均的粒度约 0.31pp。
- **接口**：joint 或 ee 二选一；4 路 RGB（左右高位 + 左右腕）；7+7 臂关节、15 维下半身、夹爪、语言指令；action chunk；N 台机器人对应 8765 起连续端口；官方会记录每步延迟、延迟稳定性与动作规律性。
- **数据**：32 个 HuggingFace repo，33,276 episodes，169h，30fps，4 相机，LeRobot v3；每任务约 970–1,530 episodes（约 2–11h）。低数据任务集中在 Unlock(970)、StackBowls(979)、PaperCupStacking(969)、StoreEarphones(982)、PickOutBatteries(993)、PourOutMedicine(979)。

## 1. 需求洞察：赛题真正奖励什么

1. **奖励的是“32 任务 × 5 轴 × 10 次的平均可靠性”，不是最强单任务 demo。** 一个泛化轴崩掉，单任务就丢 2/10；方差比均值更致命。
2. **五个泛化轴是公开且等量出现的。** 位置、干扰物、背景、未见物品、人为干扰各 2 次——这意味着可以有意识地构造“轴对齐”的训练与验证分布，而不是盲目堆数据。这是本赛题最大的“需求洞察”。
3. **成功率先行、步骤分其次。** 先消灭 0% 任务，再优化部分完成；步骤分是 tie-break，但在头部密集区可能决定名次。
4. **真机 wall-clock 是硬约束。** 180s、约 30Hz、远程 API；TabTabTab 的策略调用约 1s，16 步 chunk 只有约 0.53s 的执行时间。延迟工程不是优化项，是参赛项。
5. **单模型是合规红线。** 把子任务选择、相位完成判定、动作生成放进一个模型，比“VLM 编排器 + WAM”更稳。

## 2. 头部方案拆解：做对了什么，瓶颈在哪

- **TabTabTab（公开最强单队战报）**：旗舰是 FLUX 3 Action（world-action model），外加 Qwen3.5-9B LoRA orchestrator，每 16 个控制 tick（约 0.5s）选下一子任务；FLUX 规划 32 步但只向机器人服务 16 步，其余用缓存；8 台机器人并行，每路 2×H20 跑策略 + 1×H20 跑 orchestrator；策略调用约 1s；最终 32 任务模型只用真实演示训练，按数据量平方根采样，81k checkpoint，约 21 天/8 GPU。
- **它验证了三个关键事实**：① subtask prompt 在 32 任务下是刚需——whole-task prompt 在 ColorArrangement 上 0/100，subtask prompt 31/100；② orchestrator 选步准确率 93.7%，但“判断当前步骤是否完成”从 17% 提升到 90% 才是主要难点；③ 相机 FOV/安装差异会让策略几乎不可用，策略自身抖动（方向反转 61–69%）远高于遥操作（<1%）。
- **UnifoLM-VLA-0**：Qwen2.5-VL-7B + action head，约 340h 真机数据，action chunking + 前向/逆向动力学约束，单一 checkpoint 覆盖 12 类 G1 任务；LIBERO 98.7，但真机成功率未公开。它是强基座，不是答案。
- **SkilledVLA**：把经典技能嵌入 VLA 动作空间，G1 Dex1 上 bongo toss 5%→60%、toast 20%→50%，优于 VLM orchestrator；说明“慢语义 + 快技能”的混合路线有真实收益。
- **Humanoid World / ManipArena**：长程、dexterous、unseen 场景仍是系统性短板；真实评测的模型来源、微调 regime、数据采样、标注粒度都会改变结论，不能只看模型名。
- **共同瓶颈**：未见物品/背景/干扰物、长程步骤完成、精细插入、人为干扰、延迟、单模型合规。

## 3. 对上一轮清单的修剪

- **保留**：分层子目标/阶段、进度门控、自监督校准、影子评估/回滚、帧预算与硬安全兜底（C15 的思想）。
- **修剪**：伦理审查（赛题不评，增加复杂度）；关节空间控制作为主创新（接口支持 joint/ee，但不是主要瓶颈，保留为动作空间选项）；扩散策略作为主创新（flow/DiT 已足够，不作为差异点）。
- **迁移**：把 SIM-INTERACT-PVS-EJD 的“分层 + 门控 + 校准”内核迁移为 **UPA-VLA**；把 C15 兜底迁移为 **LASE** 的运行时安全层。这样既保留跨轮积累，又不被上一循环的过度设计拖住。

## 4. 本轮候选创新点（先列后筛）

1. **UPA-VLA**：单模型相位-动作统一（phase token + completion head + phase-conditioned action expert），替代外部 orchestrator。
2. **GDA**：五轴对齐的实景反事实数据引擎（背景/干扰物/未见物/位置/人干扰），Tier1 图像合成 + Tier2 3DGS。
3. **OAM**：对象中心记忆 + 干扰检测/恢复头，专攻人为干扰与遮挡。
4. **SAP**：立体视差 + 几何可供性通路，专攻未见物品与精细插入。
5. **LASE**：延迟感知的慢-快执行器（异步 chunk、缓存、平滑、安全层）。
6. **RFE**：可靠性优先的训练/评测协议（闭环选模、100 episode 功效分析、轴平衡验证、任务组合）。
7. **WMR（探索）**：世界模型正则/蒸馏，提升物理常识，但不作为首选。

## 5. 筛选逻辑与下注顺序

- 以“预期收益 / 可行性 / 合规 / 差异化”四维打分：**GDA 与 UPA-VLA 排前二**。
- **GDA 是“用数据买泛化”**：风险最低、可直接叠加到任何基座（π0.5、UnifoLM-VLA、FLUX），2–3 周可出第一版。
- **UPA-VLA 是“用结构买长程与合规”**：上限更高，但相位标签、单模型容量、训练稳定性都有风险，适合并行推进、4–6 周看第一版。
- **下注顺序**：先 GDA，再 UPA-VLA；OAM/SAP 第二阶段；LASE 作为工程底座；RFE 贯穿全程。
- **一句话**：当前最值得押注“轴对齐单模型”——GDA 负责把五类泛化轴变成训练分布，UPA-VLA 负责用一个模型吃下相位与动作；若只能先做一个，做 GDA。

## 6. 下轮验证计划

- 用 **ColorArrangement / HangCup / PlugInEthernet / FoldTowel / OrganizeTools** 五个代表任务做本地/仿真代理；每任务 100 episodes，按 5 轴分层。
- 先验证 GDA Tier1 增广能否在“背景/干扰物/未见物”三轴带来 ≥5pp；再验证 UPA-VLA 的 phase completion 能否把长程任务步骤完成判定 F1 提升 ≥10pp。
- 用官方“单任务测试通道”校准任务难度图；用正式评测 slot 做全 32 任务全量。
- 所有外部信息与检索日期见产物区来源表；下一轮优先深化 GDA 的轴对齐配方与 UPA-VLA 的相位标签协议。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## UniBot-V1 第 1 轮：轴对齐单模型（GDA + UPA-VLA）创新清单与可行性设计

> 检索日期：2026-12-21。本文把“官方事实”“公开战报”“本文假设/推演”分开标注；未实际跑过的实验只给验收阈值，不伪造结果。所有来源见文末来源表。

### 1. 事实基线：赛题到底长什么样

| 维度 | 已核实事实 | 对策略的含义 |
|---|---|---|
| 平台/任务 | Unitree G1；32 项真实桌面任务（抓取、放置、双手协调） | 单一 checkpoint 要覆盖全部任务，不能靠任务专用模型拼装 |
| 赛道 | 仅通才模型赛道；单任务测试通道不计分 | 单任务通道可用于调试，但不能用于排名 |
| 单模型规则 | “所有任务须基于同一模型完成，不得混合使用多个模型一起进行测试”；VLA/World Model 类型不限 | 外部 VLM orchestrator + 动作模型的双模型编排有合规解释风险；优先单 checkpoint 内化相位/子任务 |
| 评测 | 每任务 10 次；5 类泛化各 2 次；单次最长 180s | 成功率的任务粒度 1/32≈3.1pp；单次运行对总平均粒度约 0.31pp |
| 排名 | 先比 32 任务平均成功率；再比平均步骤分；再比提交时间 | 先消灭 0% 任务，再优化部分完成；步骤分是头部密集区的 tie-break |
| 接入 | 选手自部署；WebSocket + msgpack；joint 或 ee 二选一；N 台机器人对应 8765 起连续端口；延迟/动作规律性被记录 | 延迟与稳定性是参赛项；多端口状态隔离必须工程化 |
| 观测 | 4 路 RGB（左右高位 + 左右腕）、7+7 臂关节、夹爪、15 维下半身、语言 | 高位双目可当立体使用；腕部相机适合精细操作 |
| 动作 | 关节目标或 EE 位姿 + 夹爪 + pivot；action chunk | 可在策略内部做相对动作/滤波，但接口输出必须是目标 |
| 数据 | 32 个 HF repo；33,276 episodes；169h；30fps；4 相机；LeRobot v3 | 每任务约 970–1,530 episodes；低数据任务需要重采样/增广 |
| 公开战报 | TabTabTab：31.6% 成功率 / 52.1 步骤分；19/32 任务至少成功一次（2026-12-18） | 头部仍在 30% 量级；未见物品、人为干扰、长程任务是主要失分区 |
| 官方榜单 | 截至 2026-12-21 仍显示 “Coming Soon” | “榜首<30%”无法从官网直接核验；按“头部约 30%”分析，不影响结论 |

**评分推演（不是官方公式）**：设任务 $t$ 第 $r$ 次运行成功指示为 $s_{t,r}$，步骤分为 $p_{t,r}$，则排名键约为

$$
S=\frac{1}{32}\sum_{t=1}^{32}\frac{1}{10}\sum_{r=1}^{10}s_{t,r},\qquad
P=\frac{1}{32}\sum_{t=1}^{32}\frac{1}{10}\sum_{r=1}^{10}p_{t,r},
$$

先比 $S$，再比 $P$。这意味着：**一个任务从 0% 提到 30%，对 $S$ 的贡献约 0.94pp；一个任务从 70% 提到 90%，贡献约 0.63pp。** 先把 0% 任务拉起来，边际收益更高。

### 2. 32 任务画像与数据分布

下表按 HuggingFace 数据集集合的 episode 数整理；“假设难度”是本文基于任务语义的推断，需用官方单任务通道校准。

| # | 任务 | Episodes | 主要技能 | 假设难度 | 备注 |
|---:|---|---:|---|---|---|
| 1 | HangCup | 1.04k | 挂杯/精准放置 | ★★★ | 需要对准杯架，末端精度要求高 |
| 2 | ArrangePlates | 1.07k | 摆盘/放置 | ★★ | 空间布局与顺序 |
| 3 | ArrangeTestTubes | 1.00k | 试管排列/精细放置 | ★★★ | 细长物体、易碰倒 |
| 4 | ZipUp | 1.01k | 拉拉链/双手协调 | ★★★★ |  deformable + 双手配合 |
| 5 | ColorArrangement | 1.53k | 颜色分拣/推理 | ★★ | 数据最多；适合做代理任务 |
| 6 | Unlock | 970 | 开锁/钥匙插入 | ★★★★ | 低数据 + 精细力控 |
| 7 | DisconnectEthernet | 1.03k | 拔网线/精细抓取 | ★★★ | 线缆 deformable、抓取点小 |
| 8 | ConveyorSorting | 1.05k | 传送带分拣/动态 | ★★★★ | 动态物体、时序要求 |
| 9 | FruitCollection | 1.05k | 水果收集/抓取 | ★★ | 抓取 + 放置 |
| 10 | FoldTowel | 1.05k | 折毛巾/ deformable | ★★★★ | 双手、形变、长程 |
| 11 | OrganizeBookshelf | 1.03k | 书架整理/长程 | ★★★★ | 空间约束、长程 |
| 12 | FruitSorting | 1.03k | 水果按颜色分拣/推理 | ★★★ | 语义 + 放置 |
| 13 | SpellRobot | 1.02k | 字母拼词/推理 | ★★★★ | 精细放置 + 语义推理 |
| 14 | OrganizePencilCase | 1.02k | 文具收纳/精细 | ★★★ | 小物体、长程 |
| 15 | OrganizeStationery | 1.03k | 文具整理/长程 | ★★★ | 多物体顺序 |
| 16 | StackBowls | 979 | 叠碗/精准放置 | ★★★ | 低数据、堆叠稳定性 |
| 17 | StoreCups | 1.03k | 收杯子/放置 | ★★ | 抓取 + 收纳 |
| 18 | OrganizeTools | 1.03k | 工具整理/长程 | ★★★★ | 多物体、长程 |
| 19 | PackDoll | 1.06k | 装娃娃/ deformable | ★★★ | 形变物体、长程 |
| 20 | PackBag | 1.07k | 装包/双手协调 | ★★★★ | 长程、双手 |
| 21 | PackPhone | 1.02k | 手机装盒/精准 | ★★★ | 精细放置 |
| 22 | StoreEarphones | 982 | 收耳机/精细 | ★★★★ | 低数据、小物体 |
| 23 | StorePaddle | 1.05k | 收球拍/放置 | ★★ | 抓取 + 收纳 |
| 24 | PaperCupStacking | 969 | 纸杯堆叠/精准 | ★★★ | 低数据、轻物体 |
| 25 | PickOutBatteries | 993 | 取电池/精细 | ★★★★ | 低数据、密集小物体 |
| 26 | ToolboxStorage | 1.06k | 工具装箱/长程 | ★★★★ | 多物体、长程 |
| 27 | PlugCharger | 1.02k | 插充电器/精细插入 | ★★★★ | 力控 + 对准 |
| 28 | SyringeWaterTransfer | 1.03k | 注射器移水/长程 | ★★★★ | 精细、液体、长程 |
| 29 | PlugInEthernet | 1.01k | 插网线/精细插入 | ★★★★ | 对准 + 力控 |
| 30 | PlacePhotoFrame | 1.04k | 放相框/精准放置 | ★★★ | 薄物体、稳定性 |
| 31 | RemovePinnedNote | 1.03k | 取图钉便签/精细 | ★★★ | 小物体、力控 |
| 32 | PourOutMedicine | 979 | 倒药/精细 | ★★★★ | 低数据、细小物体 |

**低数据 watchlist（<1000 episodes）**：Unlock、StackBowls、PaperCupStacking、StoreEarphones、PickOutBatteries、PourOutMedicine。它们恰好集中在精细操作/小物体，是“数据不平衡 × 难度”的双重风险区。GDA 的轴对齐增广与 phase-balanced 采样应优先覆盖这些任务。

### 3. 失败模式与瓶颈拆解

| 失败模式 | 典型表现 | 根因假设 | 对应创新点 |
|---|---|---|---|
| 背景/光照/相机偏移 | 换桌布、换机位后策略几乎不动 | 视觉编码器对纹理/几何过拟合；相机 FOV 与训练不一致 | GDA、SAP |
| 干扰物 | 抓错目标、碰撞、遮挡 | 开放词汇定位弱；缺少目标重识别 | GDA、OAM |
| 未见物品 | 同类不同颜色/形状/材质失败 | 对训练实例外观过拟合；缺少几何/可供性通路 | GDA、SAP |
| 人为干扰 | 物体被移动后继续抓空；被推后不复位 | 缺少对象记忆、干扰检测、恢复策略 | OAM、LASE |
| 长程相位/终止 | 完成一步后保持姿势不动；或提前进入下一步 | 子任务边界模糊；缺少完成判定 | UPA-VLA |
| 精细插入 | 对准失败、力控不足、抖动 | 3D 精度不足；动作不平滑；无视觉伺服 | SAP、LASE |
| 延迟/抖动 | chunk 用尽后停滞；方向反转频繁 | 远程推理 1s 级；策略输出高频抖动 | LASE |
| 单模型合规 | 多模型编排被质疑 | 规则要求同一模型完成全部任务 | UPA-VLA |
| 数据不平衡 | 低数据任务 0% | 任务采样/损失被大任务主导 | GDA、RFE |

### 4. 创新点清单（按“收益 × 可行性 × 合规 × 差异化”排序）

> 评分为主观排序，用于决定资源分配，不是实测结果。1–5 分，越高越好。

| 创新点 | 预期收益 | 可行性 | 合规 | 差异化 | 综合 | 定位 |
|---|---:|---:|---:|---:|---:|---|
| **GDA** 轴对齐反事实数据引擎 | 5 | 5 | 5 | 4 | **4.75** | 数据层，最高性价比 |
| **UPA-VLA** 单模型相位-动作统一 | 5 | 4 | 5 | 5 | **4.75** | 模型层，主押注 |
| **LASE** 延迟感知慢-快执行器 | 3 | 5 | 5 | 3 | **4.00** | 工程底座，必须做 |
| **RFE** 可靠性优先训练/评测 | 4 | 5 | 5 | 2 | **4.00** | 贯穿全程的“测量学” |
| **OAM** 对象记忆 + 干扰恢复 | 4 | 3 | 5 | 5 | **4.25** | 人为干扰差异化 |
| **SAP** 立体/几何可供性 | 4 | 3 | 4 | 4 | **3.75** | 未见物品/精细操作 |
| **WMR** 世界模型正则/蒸馏 | 4 | 2 | 4 | 4 | **3.50** | 探索性，二期 |

#### 4.1 GDA：面向五类泛化轴的实景反事实数据引擎

- **动机**：五个泛化轴公开且各出现 2 次；失败主要集中在视觉/空间分布偏移。与其造一个更接近真实的仿真器，不如在**真实帧**上做“轴对齐”的反事实增广，避免 sim-to-real 外观 gap。
- **与现有方案的差异**：TabTabTab 只做了颜色/位置交换；多数队伍只训练原始 32 任务数据。GDA 把增广显式映射到官方五轴，并做轴平衡采样与轴平衡验证；Tier2 用 3DGS 重建真实桌面，而不是 Isaac 合成。
- **技术可行性**：高。Tier1 只需 SAM2/分割 + 图像合成/修复 + 背景纹理库 + 干扰物资产库；Tier2 用多视角视频做 3DGS/NeRF，渲染新视角/新背景/新光照。动作标签在“只改外观/背景/干扰物、不改目标几何”的前提下保持有效；改位置时用几何变换重算 EE 轨迹或只做小范围抖动。
- **所需资源**：现有 33k episodes、4 相机；8×A100/L4 数天做 Tier1；3DGS 每场景数小时 + 渲染存储；不需要新真机数据（人干扰可另采 50–100 条）。
- **落地步骤**：① 给每个任务打“轴标签”（位置/干扰物/背景/未见物/人干扰）；② Tier1 流水线：背景替换、干扰物粘贴、目标外观替换、位置抖动；③ 70% 真实 + 30% 增广的混合训练，增广强度课程；④ 轴平衡采样与轴平衡验证；⑤ Tier2 3DGS 替换 Tier1 的高保真子集。
- **风险**：合成伪影、动作标签错位、模型学到增广捷径。缓解：真实数据占主导、增广强度课程、每轴单独 A/B、真机复核。

#### 4.2 UPA-VLA：单模型相位-动作统一架构（主押注）

- **动机**：TabTabTab 证明 subtask prompt 是 32 任务刚需，但它的 Qwen orchestrator 是第二个模型，带来 0.5s 级延迟、步骤完成判定瓶颈（17%→90%）和合规解释风险。把“选相位 + 判完成 + 生成动作”内化到一个 checkpoint，可以同时吃下 subtask 红利、去掉编排延迟、满足单模型规则。
- **与现有方案的差异**：π0.5/UnifoLM-VLA 是“整任务语言 → 动作”；TabTabTab 是“外部 VLM 选子任务 → WAM 动作”；UPA-VLA 是“共享 VLM backbone → phase head + completion head → phase-conditioned action expert”，一个模型、一次前向（或一次慢前向 + 多次快动作头）。
- **技术可行性**：中高。相位标签可从演示中自动抽取：夹爪开合跳变、EE 速度极小值、接触/抬起、目标容器占用；再用 VLM 给片段起名并映射到技能表。33k episodes 足够训练辅助头；动作专家可用 flow matching/DiT，相位用 AdaLN/FiLM 注入。7B 模型推理约 1s，可蒸馏到 3B 或异步化；单模型容量是主要风险。
- **所需资源**：33k episodes；8×H100 约 2–3 周（对齐 TabTabTab 的 21 天/8 GPU 量级）；相位技能表（约 16 类）；joint/ee 二选一或训练双头后择优；action chunk 16–32。
- **落地步骤**：① 定义技能表（reach/grasp/lift/transport/align/insert/press/open/close/pour/fold/zip/sort/handoff/release/wipe/stack/hang）；② 自动切分 + VLM 命名 + 人工抽检 200 条；③ 训练 phase/completion 辅助头；④ 相位条件动作专家（先 AdaLN，后可选 MoE）；⑤ 闭环选模 + 与 vanilla VLA/双模型 orchestrator 对比；⑥ 蒸馏/异步满足延迟。
- **风险**：相位标签噪声、相位头漂移、单模型容量不足、相位切换抖动、推理延迟。缓解：弱监督 + 置信度门控、phase dropout、回退到整任务 prompt、闭环验证、异步执行。

#### 4.3 OAM：对象中心记忆与干扰恢复

- **动机**：人为干扰是 5 星难度，且最容易被队伍忽略；物体被移动后，纯反应式策略会继续抓空。需要“对象永久性”记忆和干扰检测。
- **与现有方案的差异**：多数 VLA 只有短时视觉上下文；OAM 在单模型内加入对象 token、记忆库、干扰检测头、恢复原语，不依赖外部追踪器。
- **技术可行性**：中。训练时用 SAM2/DINOv2 离线抽对象 token，蒸馏进策略 backbone；记忆库存对象特征 + 3D 位置（双目）；干扰头用合成扰动（随机移动物体/遮挡）和少量真人干扰片段训练；恢复原语用规则 + 学习结合。
- **所需资源**：对象分割/特征离线标注；50–100 条人干扰真机片段（可选）；GPU 训练；推理增加 <20ms。
- **落地步骤**：① 对象 tokenizer 与记忆库；② 干扰检测头（场景突变/人手进入）；③ 恢复原语（重抓、重放、后退、等待、复位）；④ 在 5 个代表任务上做“移动物体/遮挡”测试；⑤ 接入 LASE 的暂停/重规划。
- **风险**：误报导致频繁暂停、记忆漂移、遮挡下追踪失败。缓解：置信度阈值、短期记忆衰减、人工规则兜底。

#### 4.4 SAP：立体视差与几何可供性通路

- **动机**：未见物品和精细插入是 4 星难点；外观会变，但几何/可供性更稳定。官方高位左右相机可组成双目，数据里也有 rectified head stereo。
- **与现有方案的差异**：多数 RGB-VLA 只吃 2D 特征；SAP 增加立体深度、3D 对象 token、抓取可供性头，把“看起来像什么”与“几何上怎么抓”解耦。
- **技术可行性**：中。用 FoundationStereo/CREStereo 离线生成伪深度，蒸馏到轻量深度头；3D 对象 token 由分割 + 反投影得到；抓取可供性可从演示夹爪闭合点监督。推理增加 10–20ms；标定差异是主要风险。
- **所需资源**：双目图像、相机内参/外参（数据含 state_d435/躯干位姿）；GPU；抓取点标签可从演示自动提取。
- **落地步骤**：① 双目深度/伪深度；② 3D 对象 token；③ 抓取可供性热图/6-DoF 候选；④ 与动作专家融合；⑤ 在 Unlock/PlugInEthernet/PlugCharger 上验证。
- **风险**：标定误差、反光/细长物体深度差、延迟。缓解：在线标定检查、置信度融合、失败回退 RGB 策略。

#### 4.5 LASE：延迟感知的慢-快执行器

- **动机**：远程 API 约 1s，30Hz 控制，chunk 16 只有 0.53s；如果同步等待，机器人会停顿。TabTabTab 用 16 步服务 + 缓存 + orchestrator 每 0.5s 检查，证明了工程层的价值。
- **与现有方案的差异**：把“异步推理 + 缓存 + 时间集成 + 平滑 + 安全”做成标准底座，而不是每个模型临时处理；支持 N 端口状态隔离与共享后端。
- **技术可行性**：高，纯工程。每个端口一个 worker，`get_action` 立即返回当前最优 chunk；后台线程算下一 chunk；chunk 用指数加权融合；输出做 4-tap 滑动平均/速度加速度限幅；检测到人/异常时暂停。
- **所需资源**：8 端口、GPU 共享/批处理、网络；p50/p95 延迟监控；安全层。
- **落地步骤**：① 异步 worker + 队列；② chunk 缓存与过期策略；③ 时间集成/平滑；④ 关节限位/力矩/碰撞/人检测；⑤ 8 端口压测与故障演练。
- **风险**：评测器调用模式未知、线程安全、状态串扰、动作拼接不连续。缓解：端口隔离、幂等 reset、回放测试、保守 fallback（保持位姿）。

#### 4.6 RFE：可靠性优先的训练与评测协议

- **动机**：同一 checkpoint 在同一场景重复跑，约 17% 的场景会翻转成功/失败（TabTabTab 实测）；100 episodes 只能可信识别约 11.5pp 的差异。没有可靠的测量，就会追噪声。
- **与现有方案的差异**：把“闭环选模、轴平衡验证、功效分析、失败 taxonomy、任务组合”作为一等公民；不靠 validation loss 选 checkpoint。
- **技术可行性**：高。用 5 个代表任务做代理，每任务 100 episodes，按 5 轴分层；用官方单任务通道校准；用正式 slot 做全量。
- **所需资源**：本地 G1 或官方评测 slot；每轮 5×100 episodes；视频/日志；标注人力。
- **落地步骤**：① 固定 5 任务代理集；② 轴平衡 benchmark（每轴 20 episodes）；③ 闭环选模；④ 失败 taxonomy；⑤ 全 32 任务前先做功效分析。
- **风险**：本地过拟合、评测方差、官方环境差异。缓解：多场景/多物体、盲测、保留官方 slot 做最终判断。

#### 4.7 WMR（探索）：世界模型正则/蒸馏

- **动机**：WAM 在 TabTabTab 成为旗舰，说明未来预测对物理交互有帮助；但在线 rollout 太重。把世界模型作为**训练期正则**或**离线教师**，可以不增加推理成本。
- **与现有方案的差异**：不是“用世界模型做在线规划”，而是“用未来 latent 预测辅助 VLA 表征学习”，或“用 WAM 给动作 chunk 排序后蒸馏”。
- **技术可行性**：中低。需要视频编码器/教师模型、额外算力；收益不确定。
- **所需资源**：8×H100 级算力；UnifoLM-WMA-0/FLUX 3 Action 等教师；离线数据。
- **落地步骤**：① 选冻结视频编码器做未来 latent 目标；② 加辅助损失；③ 与无 WMR 基线 A/B；④ 若有效再考虑蒸馏。
- **风险**：世界模型幻觉、算力开销、无增益。缓解：只做辅助损失、早停、严格 A/B。

### 5. 推荐总体架构：轴对齐单模型

```
[4 路 RGB + 本体状态 + 语言指令]
                │
   ┌────────────▼────────────┐
   │ 共享 VLM backbone        │  Qwen2.5-VL-7B / 3B 蒸馏
   │ (视觉-语言-本体 token)    │
   └───────┬─────────┬───────┘
           │         │
   ┌───────▼───┐ ┌───▼──────────────┐
   │ Phase head │ │ Object/Geometry  │
   │ Completion │ │ Memory/Disturbance│
   └───────┬───┘ └───┬──────────────┘
           │         │
   ┌───────▼─────────▼──────────────┐
   │ Phase-conditioned action expert │  flow matching / DiT
   │ (可选 MoE：按相位路由)          │
   └───────────────┬────────────────┘
                   │
        [动作 chunk：joint/ee + gripper + pivot]
                   │
   ┌───────────────▼────────────────┐
   │ LASE：异步缓存/时间集成/平滑/安全 │
   └───────────────┬────────────────┘
                   │
                 [G1]
```

三条闭环：
1. **慢闭环（约 1–2Hz）**：VLM + phase/completion 头决定“现在处于哪个子任务、是否完成、要不要重规划”。
2. **快闭环（30Hz）**：动作专家输出 chunk，LASE 缓存/平滑/执行；相位切换或不确定性升高时提前重规划。
3. **数据闭环（离线）**：GDA 按五轴生成反事实数据，RFE 用轴平衡 benchmark 选模，失败样本回流到 OAM/GDA。

### 6. 训练配方与伪代码

#### 6.1 相位标签自动抽取

```
for each demo:
    # 1) 低层信号切分
    transitions = detect(gripper_open_close, EE_velocity_minima, contact, object_lift)
    segments = split(demo, transitions)
    # 2) VLM 命名 + 技能表对齐
    for seg in segments:
        caption = VLM_caption(seg.frames, task_language)
        phase = map_to_taxonomy(caption, gripper_state, motion)
    # 3) 完成标签：相位最后一帧为正，前 2 帧为负（软标签）
    completion_labels = soft_labels(segments)
```

技能表建议 16 类：reach、grasp、lift、transport、align、insert、press、open、close、pour、fold、zip、sort、handoff、release、wipe/stack/hang（按任务合并）。双手任务用“左臂相位 + 右臂相位 + 协调相位”三元组。

#### 6.2 训练目标

$$
\mathcal{L}=
\mathcal{L}_{act}
+\lambda_p\mathcal{L}_{phase}
+\lambda_c\mathcal{L}_{comp}
+\lambda_s\mathcal{L}_{smooth}
+\lambda_{con}\mathcal{L}_{con}
+\lambda_{wm}\mathcal{L}_{wm}
$$

- $\mathcal{L}_{act}$：flow matching / BC，动作 chunk 16–32；关节或 EE 二选一，训练时可双头、部署时择优。
- $\mathcal{L}_{phase}$：相位交叉熵；训练时 scheduled sampling，推理时用预测相位。
- $\mathcal{L}_{comp}$：相位完成 BCE/软标签；这是替代 orchestrator 的关键。
- $\mathcal{L}_{smooth}$：速度/加速度/jerk 正则，直击 TabTabTab 观察到的 61–69% 方向反转。
- $\mathcal{L}_{con}$：相位对比/时序对比，防止相位表征塌缩。
- $\mathcal{L}_{wm}$：可选未来 latent 预测（WMR），只在训练期加。

#### 6.3 数据采样

```
p(task, axis) ∝ (1 / n_tasks) * (1 / n_axes)
              * (1 + α * low_data_weight(task))
              * (1 + β * hard_axis_weight(axis))
```

- 任务按数据量平方根采样（TabTabTab 已验证），再叠加低数据任务权重。
- 轴平衡：每个 batch 尽量覆盖 5 轴；人干扰样本不足时用合成扰动补，但真机样本优先。
- 成功过滤：只保留成功/高质量片段；用进度 critic 或规则剔除抖动大、遮挡严重、动作异常的片段。

#### 6.4 推理与恢复

```
reset():
    clear memory, phase=0, chunk=None

get_action(obs):
    enqueue(obs)
    if chunk is None or expired:
        return hold_or_extrapolate(last_chunk)
    return chunk.pop(0)

worker():
    z = VLM(obs)
    p = phase_head(z); c = completion_head(z)
    if c > τ_done or p != current_phase or uncertainty(z) > τ_u:
        advance_phase_or_replan()
    a = action_expert(z, p)
    chunk = temporal_ensemble(smooth(a))

if disturbance_head(z) > τ_d:
    pause(); update_memory(); re_detect_objects()
    if human_present: wait_or_retreat()
    else: replan_from_current_state()
```

### 7. 接口工程与延迟预算

| 项目 | 设计 | 说明 |
|---|---|---|
| control_space | joint 或 ee 二选一 | 训练双头、验证后择优；π0.5 类基座偏 joint-relative，UnifoLM 类偏 ee |
| obs_delta_indices | 4 相机 + 双臂 + 夹爪 + 下半身 + 语言 | 只声明模型真正需要的 key，降低带宽 |
| image_resize | 高位 240×320，腕部 128×128 或 160×160 | 兼顾精度与延迟 |
| action_chunk_size | 16–32 | 16 步≈0.53s@30Hz；与异步缓存配合 |
| 端口 | 8765 起 N 个连续端口 | 每端口独立状态；共享后端需请求分发与并发隔离 |
| 延迟目标 | p50 <300ms，p95 <800ms/chunk | 7B 同步约 1s；用 3B/蒸馏/异步兜底 |
| 平滑 | 4-tap 滑动平均 + 速度/加速度限幅 | 对齐 Unitree 遥操作的平滑习惯，降低抖动 |
| 安全 | 关节限位、力矩上限、碰撞、人检测、暂停/后退 | 硬约束独立于学习组件 |
| 监控 | 延迟、动作规律性、相位日志、视频 | 官方会看延迟稳定性与动作异常 |

**延迟推演**：chunk=16、30Hz → 0.53s 执行；若推理 1s，必须异步预取或缓存，否则每 chunk 会停顿约 0.47s。180s 内停顿 10 次就损失约 4.7s，足够毁掉一个精细任务。LASE 的优先级不低于模型创新。

### 8. 实验设计与验收阈值

> 以下“预期增益”是假设目标，不是已得结果；用于决定是否继续投入。

| 阶段 | 内容 | 规模 | 通过标准（假设） |
|---|---|---|---|
| P0  sanity | prompt/相机/归一化/动作空间一致性 | 1 任务 × 20 episodes | 不出现“全 0%”的 setup bug；动作可执行 |
| P1  GDA | Tier1 轴对齐增广 vs 原始数据 | 5 任务 × 100 episodes × 5 轴 | 背景/干扰物/未见物至少两轴 ≥5pp；真实数据无回归 |
| P2  UPA-VLA | UPA vs vanilla VLA vs 双模型 orchestrator | 5 任务 × 100 episodes | 总成功率 ≥3pp；长程任务 ≥10pp；完成判定 F1 ≥10pp |
| P3  OAM/SAP | 人干扰/未见物/精细插入 | 3 任务 × 50 episodes | 人干扰 ≥8pp；未见物 ≥5pp；精细插入 ≥5pp |
| P4  全量 | 32 任务 × 10 次，官方 slot | 320 episodes | 总成功率目标 40–45%（公开基线 31.6%）；步骤分 ≥55 |

**功效分析（引用 TabTabTab 的实测翻转率 17%）**：20 episodes 只能可信识别约 25.8pp 差异；50→16.3pp；100→11.5pp；200→8.2pp；300→6.7pp。因此 P1/P2 的 100 episodes 只适合追 ≥10pp 的大改动；小改动必须加种子/加 episodes 或看多轴一致性。

**消融表**：

| 消融 | 变量 | 观察指标 |
|---|---|---|
| GDA | 无增广 / 仅背景 / 仅干扰物 / 仅未见物 / 全轴 | 各轴成功率、真实数据回归 |
| UPA | vanilla / +phase / +completion / +phase-conditioned / +MoE | 总成功率、长程、完成 F1、延迟 |
| OAM | 无记忆 / 有记忆 / 有干扰头 / 有恢复 | 人干扰成功率、误暂停率 |
| SAP | RGB / +双目深度 / +3D token / +grasp affordance | 未见物、精细插入、深度误差 |
| LASE | 同步 / 异步 / +时间集成 / +平滑 | p95 延迟、jitter、成功率 |
| 数据 | 原始 / sqrt / 轴平衡 / 成功过滤 | 低数据任务、总平均 |

### 9. 风险登记

| 风险 | 概率 | 影响 | 缓解 |
|---|---|---|---|
| 相位标签噪声/边界模糊 | 高 | 中 | 多信号切分 + VLM 命名 + 人工抽检；置信度门控；回退整任务 prompt |
| 单模型容量不足 | 中 | 高 | 7B 起步；可选 phase-MoE；蒸馏 3B 做快路径 |
| GDA 合成伪影/标签错位 | 中 | 中 | 真实数据主导；增广强度课程；每轴 A/B；真机复核 |
| 双目标定/深度质量 | 中 | 中 | 在线标定检查；置信度融合；失败回退 RGB |
| 异步端口/状态串扰 | 中 | 高 | 每端口独立进程；幂等 reset；压测与故障演练 |
| 人干扰合成 gap | 高 | 中 | 采少量真机干扰片段；规则暂停/后退兜底 |
| 评测方差大 | 高 | 高 | 100+ episodes；多轴分层；闭环选模；不追小差异 |
| 单模型规则解释风险 | 中 | 高 | 一个 checkpoint；辅助头内化；不依赖外部大模型推理 |
| 本地 G1 过拟合 | 中 | 中 | 多场景/多物体；官方 slot 最终验证 |
| 数据不平衡 | 中 | 中 | 低数据权重；phase-balanced；GDA 定向增广 |
| 安全/硬件异常 | 低 | 高 | 关节/力矩/碰撞/人检测；暂停/后退；监控告警 |

### 10. 下轮遗留

1. **相位技能表 + 标注协议**：先定 16 类，抽 200 条演示做人工一致性检查；这是 UPA-VLA 的前置。
2. **GDA Tier1 最小闭环**：先做背景替换 + 干扰物粘贴 + 目标外观替换，在 ColorArrangement/HangCup 上做 100 episodes × 5 轴 A/B。
3. **UPA-VLA 架构选型**：7B vs 3B、flow matching vs diffusion、joint vs ee、phase 注入方式（AdaLN vs cross-attn）。
4. **LASE 原型**：8 端口异步服务 + 缓存 + 平滑；压测 p50/p95；验证评测器调用模式。
5. **OAM 数据**：能否在本地 G1 采 50–100 条人干扰片段；不能则先用合成扰动 + 规则。
6. **SAP 标定**：双目内参/外参是否与数据一致；深度在细长/反光物体上的可用性。
7. **全 32 任务基线**：先用官方单任务通道校准难度图，再决定资源分配。

### 11. 来源与检索日期

| 来源 | 链接 | 日期 | 用途 |
|---|---|---|---|
| UniBot 官网 | https://unibot.unitree.com/ | 2026-12-21 | 赛事定位、G1、32 任务、5 类泛化 |
| 挑战赛页 | https://unibot.unitree.com/challenges.html | 2026-12-21 | 32 任务、32000 episodes、169h、提交流程 |
| 排行榜 | https://unibot.unitree.com/leaderboard.html | 2026-12-21 | 截至检索日仍为 “Coming Soon” |
| 参赛手册（飞书） | https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh | 2026-12-21 | 单模型规则、10 次/任务、5 轴各 2 次、180s、排名规则 |
| 提交模板 GitHub | https://github.com/unitreerobotics/unibot_submission | 2026-12-21 | joint/ee、4 相机、观测/动作 schema、N 端口、延迟记录 |
| 数据集集合 | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset | 2026-12-21 | 32 个 repo、episode 数、任务名 |
| 数据卡示例 | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup | 2026-12-21 | 4 相机、30fps、joint/ee 动作、Dex1 夹爪 |
| TabTabTab 战报 | https://tabtabtab.ai/blog/unibot-challenge | 2026-12-18（检索 2026-12-21） | 31.6%/52.1、FLUX+orchestrator、subtask、延迟、抖动、相机、功效分析 |
| UnifoLM-VLA-0 | https://github.com/unitreerobotics/unifolm-vla ；https://unigen-x.github.io/unifolm-vla.github.io | 2026-12-21 | Qwen2.5-VL-7B、340h、action chunking、12 类任务、LIBERO |
| UnifoLM-WLA-1.0 | https://github.com/unitreerobotics/unifolm-wla | 2026-12-21 | 6B 人形基座、WMA/WLA 路线 |
| SkilledVLA | https://arxiv.org/html/2611.41634v1 | 2026-12-21 | 经典技能 + VLA，G1 Dex1 真机收益 |
| Humanoid World | https://arxiv.org/html/2612.11498v1 | 2026-12-21 | 长程/dexterous/unseen 的系统性短板 |
| ManipArena | https://arxiv.org/abs/2603.28545 | 2026-12-21 | 真机泛化评测、子任务部分分、provenance 影响 |
| CogACT2 | https://arxiv.org/abs/2611.37948 | 2026-12-21 | 简单 VLA + 相机空间动作统一 + ImageAct |
| 数据事实汇总 | https://www.kineticblocks.com/open-data/unitree-unibot-v1-challenge | 2026-12-21 | 33,276 episodes、169h、811GB、32 repo |

**一句话结论**：当前最值得押注“轴对齐单模型”——先用 GDA 以最低风险把五类泛化轴变成训练分布，再用 UPA-VLA 把子任务相位、完成判定与动作生成收进一个 checkpoint；若只能先做一个，做 GDA。
<!-- ARTIFACT:END -->