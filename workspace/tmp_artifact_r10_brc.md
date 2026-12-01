# UniBot-V1 创新点研究 · 第 10 轮（新灵感循环第 3 轮；灵感：轻量化结构 / 双臂协作）

> 轮次说明：上一轮为第 9 轮（放置 / 分布外泛化 / 挑战赛，新增 IP-U-23/24，有效 18 项）。本轮「深化+修剪」：新增 IP-U-25（双臂角色-相对位姿协调原语 BRC，P0）、IP-U-26（轻量协调结构 LCS，P1）；IP-U-17 并入 IP-U-26；IP-U-16/22/23/24/20/01 深化。新增 2、并入 1，有效 **19 项**。§2.1~2.25、E1~E37、R-U-01~45 承前有效，不再重述。

## 0. 本轮核查更新（新增 F78~F86，检索日 2026-12-01）

| # | 事实 | 来源 |
|---|---|---|
| F78 | **Co-VLA（arXiv:2606.20285）**：Coordination-Aware Structured Action Modeling for Dual-Arm VLA。用 Structured Action Expert（SAE）把协调分解为 **shared + residual latents**，配 Latent-Aware Controller（LAC）与 task-adaptive coordination losses（对称任务稀疏残差、角色非对称、紧时序同步等）。**本项是 LCS 最近的先例**，但：改动作头/需训练、面向标准 benchmark，未处理固定 chunk 接口、五轴 OOD 与步分预算 | arXiv HTML（cs.RO） |
| F79 | **TwinVLA（arXiv:2511.05275，v2 2026-02-23）**：两个预训练单臂 VLA + 轻量协调（joint attention + MoE），在少量双臂数据上微调即可，EEF 绝对位姿控制；证明「模块化组合 > 单体大规模双臂预训练」的数据效率，但协调发生在训练期、需双臂微调 | arXiv abs/HTML |
| F80 | **双臂 VLA 综述（MDPI，2026-05-26）**：把双臂协调分为 **independent / loosely coupled / tightly coupled** 三模式，并给出 **leader–follower** 策略（leader 执行主操作、follower 维持约束）能降低有效规划复杂度；典型 7-DOF 双臂 + chunk（H 中等）时整块 action chunk 维度可达 **~800**；明确 tightly coupled 含折布等需双臂同时施加张力的任务 | MDPI 10.3390/drones10060412（Vision–Language–Action for UAV and Bimanual Manipulation: A Review） |
| F81 | **VLBiMan（arXiv:2509.21723）**：单次人类示范 → 任务感知的双臂分解（左右臂原语 + 臂间依赖）→ 视觉语言锚定适配；强调**相对空间关系优先于绝对位姿**，支持同步/异步混合控制。是「相对空间协调」的强先例，但需示范、非固定 chunk | arXiv HTML |
| F82 | **GF-VLA（arXiv:2509.07957）**：图融合 VLA + **cross-arm allocation**（自动决定夹爪/臂分配），但依赖行为树/Cartesian 原语规划器，非端到端 chunk | arXiv abs |
| F83 | **ET-VLA（arXiv:2511.01224）**：把双臂视作多机器人，用 Embodied Graph-of-Thought 为各"具身"分配子任务与角色，验证角色区分对协调的价值；但属训练/迁移框架 | arXiv HTML |
| F84 | **轻量/边缘 VLA 簇**：LiteVLA（arXiv:2511.05642，CPU 边缘、4-bit/GGUF）、TinyVLA（arXiv:2409.12514，70M~1.4B + LoRA + diffusion decoder）、高效 VLA 综述（arXiv:2510.17111）。**轻量化对象是网络/推理，不是协调结构**；可作边缘算力证据，但不触及 C4 五轴与步分 | arXiv HTML |
| F85 | **官网三语页眉复核**：首页与 challenges.html 均写「32 项真实世界桌面操作任务，涵盖抓取、放置与**双手协调**」/ "32 real-world tabletop manipulation tasks — grasping, placement and **bimanual coordination**"；平台为 Unitree G1 人形，任务集 DAPTO 2；五类泛化场景（位置变化/干扰物/背景差异/未见物品/人为干扰），按平均成功率与平均步骤分计分 | https://unibot.unitree.com/ 与 /challenges.html（webfetch 实测） |
| F86 | **HF 32 任务全名单实证**（collection=unibot-v1-challenge-dataset，全部 Unitree G1、Updated Oct 14）：HangCup 1.04k / ArrangePlates 1.07k / ArrangeTestTubes 1k / ZipUp 1.01k / ColorArrangement 1.53k / Unlock 970 / DisconnectEthernet 1.03k / ConveyorSorting 1.05k / FruitCollection 1.05k / FoldTowel 1.05k / OrganizeBookshelf 1.03k / FruitSorting 1.03k / SpellRobot 1.02k / OrganizePencilCase 1.02k / OrganizeStationery 1.03k / StackBowls 979 / StoreCups 1.03k / OrganizeTools 1.03k / PackDoll 1.06k / PackBag 1.07k / PackPhone 1.02k / StoreEarphones 982 / StorePaddle 1.05k / PaperCupStacking 969 / PickOutBatteries 993 / ToolboxStorage 1.06k / PlugCharger 1.02k / SyringeWaterTransfer 1.03k / PlugInEthernet 1.01k / PlacePhotoFrame 1.04k / RemovePinnedNote 1.03k / PourOutMedicine 979。episodes ∈ [969,1530]（≈32k 合计），补全上轮 F75 漏列的 HangCup/ArrangePlates/ArrangeTestTubes | HF collection 页（webfetch 实测） |

**上一轮结论存废**：F71~F77 复查成立并补全（F85/F86）；F75 的 29 项名单补为完整 32 项，place-dominant ≈16/32 结论不变。Co-VLA/TwinVLA/VLBiMan 的出现**不推翻** IP-U-23/24，而是把 IP-U-25/26 的"分解先例"降级为已有（本轮新颖性改押"运行时、免改权重、贴固定 chunk"）。上轮 §2.21~2.25、E35~E37、R-U-43~45 全部保留。

## 1. 两个灵感词 → 赛题内可优化对象

| 灵感词 | 本轮新事实 | 赛题内的真实含义 | 本轮落点 |
|---|---|---|---|
| 双臂协作 | 官网三语页眉把「双手协调」列为三大轴之一（F85）；32 任务含 FoldTowel/ZipUp/Unlock/PlugCharger/SyringeWaterTransfer 等耦合任务（F86）；综述给出 independent/loose/tight + leader-follower 分类（F80） | 第三轴不是"两个单臂"，而是同一 chunk 内的耦合约束；失败通道=角色/时序/相对漂移；可在接口层插入**结构**而非更大模型 | IP-U-25 新增；§2.26/2.28/2.29 |
| 轻量化结构 | 双臂 chunk 名义 ~800 维（F80）；轻量 VLA 已成熟但只轻网络（F84）；共享-残差分解有先例但需重训（F78） | 轻的是「协调有效自由度」：角色 + 相对约束 + 低秩残差；不加骨架、可进边缘预算；与网络压缩划清 | IP-U-26 新增；§2.27/2.30 |

## 2. 定量推导（承前 §2.1~2.25；本轮 §2.26~2.30）

### 2.26 双臂协调三失败通道与结构投影的定量账

```text
按事件级分解双臂任务成功：
  P_succ ≈ (1−p_role)·(1−p_sync)·(1−p_drift)
  p_role ：角色错（该锚的动了 / 该动的锚了 / 交接接错手）
  p_sync ：时序错（交接、同步释放不同步，导致物体转/掉）
  p_drift：相对位姿漂移（共持滑移、插入错轴）

基线示例（loose leader-follower，如 Unlock / PlugCharger）：
  p_role=.15, p_sync=.12, p_drift=.18
  P_succ = .85×.88×.82 ≈ 0.614

逐项结构增益（BRC 组件单独打开）：
  +角色推断(SRS+动词+L1)：p_role .15→.07   ⇒ .93×.88×.82 ≈ .671  (+5.7pt)
  +同步谓词/事件门        ：p_sync .12→.05   ⇒ .93×.95×.82 ≈ .724  (+11.0pt)
  +相对投影QP            ：p_drift .18→.06   ⇒ .93×.95×.94 ≈ .831  (+21.7pt)

敏感性：若角色推断退化为随机（p_role=.50），三项都在也无法救，上限锁 ~.43
  ⇒ **角色是主杠杆、投影是次杠杆**：先做 SRS 角色判据 + L1 主导臂记忆，
    再做 QP；顺序反了会把算力花在小项（E38 的第一条消融顺序即为此设）。
约束：投影用信赖域 δ + slack，越界/不可行 ⇒ 回退 a_VLA 并记失败签名；
  勿硬投影（R-U-48）。以上数字为示例，E38 负责标定。
```

### 2.27 协调内在维度与低秩预算

```text
名义维度：双臂 chunk 维度 = H·(2×8) = 16H；H=50 ⇒ 800（F80）。
内在维度假设：d_int ≈ 6(刚体共持的物体位姿) + d_rel(相对微调 1~4)
  + d_grip(≤2 爪) ≈ 8~12；independent/loose 更低（仅 timing ⇒ d≈2~4）。

低秩估计（在官方同任务 episodes 的 chunk 上做，非改模型）：
  共享模 Φ_s  ：前 6 个主成分（物体 6D 运动）
  残差模 Φ_r  ：第 7..6+d_rel 主成分（相对对齐）
  锚零空间    ：约束雅可比 J_c 的零空间（解析，不学习）
重建门：e_rec(r)=‖a−P_r a‖/‖a‖；e_rec(r)≤ε_rec 且 r≤r_max 才启用 LCS。
预期：
  rigid/loose 任务：e_rec(6+d_rel) ≤ 0.10 ⇒ 可用（需 E39 证实）
  deformable（FoldTowel/ZipUp）：e_rec 高 ⇒ 自动禁用（诚实边界，接 R-U-46）

样本/验证复杂度（线性-Gaussian 近似）：所需样本 ~ O(d_int/ε²)。
  d_int 从名义 ~800 的有效自由度降到 ~10，验证/记忆检索/路由成本数量级下降；
  但注意：轻的是"结构"，不是"权重"——VLA 本身不变小（与 F84 的模型压缩不同）。
```

### 2.28 32 任务的双臂耦合盘点（语义初判，需 keyframe/E38 复核）

```text
Tightly coupled（连续约束，多含可形变/接触富）——置信 H/M：
  FoldTowel(H) · ZipUp(H) · SyringeWaterTransfer(H) · PackBag(M) · ToolboxStorage(M)

Loosely coupled / leader-follower（持+操作、对齐插入）：
  Unlock(H) · DisconnectEthernet(H) · PlugCharger(H) · PlugInEthernet(H)
  · RemovePinnedNote(M) · HangCup(M) · OrganizeBookshelf(M)

Independent / alternating（主要单臂，双臂可分摊）：
  ColorArrangement · ArrangePlates · ArrangeTestTubes · ConveyorSorting
  · FruitCollection · FruitSorting · SpellRobot · OrganizePencilCase
  · OrganizeStationery · StackBowls · StoreCups · OrganizeTools · PackDoll
  · PackPhone · StoreEarphones · StorePaddle · PaperCupStacking
  · PickOutBatteries · PlacePhotoFrame · PourOutMedicine

合计：明确双臂 ≈7、疑似 ≈5、独立 ≈20 ⇒ 22%~37% 任务有双臂耦合。
推论：
  ①双臂任务数不及 place(≈16)，但每集失败更早、更容易烧步分（交接/插入卡死）
    ⇒ IP-U-01 分层：先做 loose（Unlock/PlugCharger/PlugInEthernet/DisconnectEthernet：
    角色清晰、约束近刚性、收益快），后做 tight（FoldTowel/ZipUp/形变）。
  ②双臂不是独立第三类，而是叠加在 place/grasp 上的耦合模式：
    「双手放置」= place 的 b_rel 版；「双手插入」= grasp+align 版；故与第 9 轮正交可合成。
  ③官方把三轴并列写在页眉（F85）⇒ 不能按任务数打折：它是评分轴，不是任务子集。
```

### 2.29 单手 PLC → 双手同步 PLC 的统一

```text
单手 PLC（承 §2.21）：成功 ⇔ ‖b‖<r_tol，b=p_obj−p_goal，b~N(μ_b,σ_b²I)。
双手 PLC：物体由两爪共持 ⇒ 相对误差 b_rel = T_obj^{-1}T_goal，
  b_rel ~ N(μ_b, Σ_b)（3D 位置 + 1D 朝向），成功 ⇔ ‖b_rel‖<r_tol ∧ p_stab≥p_min。
同步释放条件：|t_L−t_R|≤T_sync 且释放前 M 成立（防"一手先松、物体转/掉"）。
偏置预补偿：p* 同时修正 b_rel 的均值 μ_b（L1 键加 place 子类 × 耦合模式）。
nudge：双手版 = 一次共持微调（两臂同向小幅平移/转），预算仍 1 次/集；
  单手可 nudge 而另一手保持锚 ⇒ 由 BRC 的 ANCHOR 零空间承载。

数字例（承 §2.21 参数 σ=3cm, r_tol=2cm）：
  无偏单手基准 P0 = 1−exp(−4/18) ≈ 0.199
  若不同步释放注入 σ_sync=1cm：σ_eff=√(9+1)=3.16 ⇒ P ≈ 0.181（−1.8pt）
  同步门把 σ_sync 压到 0.3cm：σ_eff=√(9+0.09)=3.01 ⇒ P ≈ 0.198（≈回满）
  ⇒ 同步释放不是锦上添花，是把双手放置拉回单手基准的必要条件；
    但它不改变 r_tol 的上限，收益受 §2.21 的容差账约束（R-U-43 仍成立）。
```

### 2.30 轻量协调层的边缘预算与调度

```text
BCR/LCS 运行时预算（边缘核，与避障梯1/CBF、PLC、路由共享 ≤10ms）：
  角色推断：SRS 谓词 + 查表 + L1 统计        ≈ 0.3ms（无大模型）
  相对雅可比 J_rel + QP（≤16 变量 active-set） ≈ 1.5~2.5ms
  低秩投影 P_r a（矩阵乘）                    ≈ 0.2ms
  重建门 e_rec                               ≈ 0.1ms
  合计 ≈ 2~3ms
调度优先级：TTC 安全事件 > 安全投影/自碰撞门 > PLC > 角色/路由更新
  （与 §2.25 的 TTC>PLC>路由 相容，把"安全投影"插在 PLC 之前）
边缘算力不足时：云层算角色/QP，边缘只执行低秩投影与安全门（双速，承 IP-U-19）。
```

## 3. 研究空白矩阵 v7（新增双臂结构化协调簇 / 轻量 VLA 簇；承前结论：无 ≥3 命中）

约束口径承前：**C1** 固定接口 chunk 评测；**C2** 无力/触觉；**C3** 桌面人形 + pivot 通道；**C4** 官方 32 任务五轴泛化协议；**C5** 真机配额稀缺。◐=部分相关。

| 论文簇 | C1 | C2 | C3 | C4 | C5 | 一句话 |
|---|:--:|:--:|:--:|:--:|:--:|---|
| 双臂结构化协调簇（Co-VLA 2606.20285 / TwinVLA 2511.05275 / VLBiMan 2509.21723 / GF-VLA 2509.07957 / ET-VLA 2511.01224） | ✗/◐ | ◐ | ◐ | ✗ | ◐ | 共享-残差/角色/相对空间已有，但需改架构·重训·demo；无「不动权重 + 固定 chunk + 步分 + 五轴」的运行时结构 |
| 轻量/边缘 VLA 簇（LiteVLA 2511.05642 / TinyVLA 2409.12514 / 高效 VLA 2510.17111） | ◐ | ◐ | ◐ | ✗ | ◐ | 轻的是网络/推理，不是协调结构；不触及 C4 五轴与步分 |
| 放置/轨迹先验簇、测试时验证、检索适应、干扰鲁棒、静态图/记忆/避障/跨具身（F69/F61/F62/F63 承前） | ✗ | ✗ | ◐ | ✗ | ◐ | 承前结论不变 |

**矩阵结论 v7**：仍无 ≥3 命中；C1∩C4、C2∩C4 依旧为空。空白格新增两个（承前①~⑧）：⑨**「运行时协调结构（角色+相对约束）+ 固定 chunk + 步分预算」**——Co-VLA 改了动作头、TwinVLA 训练期组合、VLBiMan 要 demo，均非"免改权重贴接口"；⑩**「三轴中第三轴的协议对齐：双手协调 × 五轴 OOD」**——官方页眉三轴并列（F85），前九轮只对齐第二轴。

## 4. 创新点清单 v10（19 项有效；★=本轮深化/改写/新增）

**优先级**：P0 = 本轮必须做；P1 = 验证后做；P2 = 储备。

| 编号 | 名称 | 优先级 | v10 变化 |
|---|---|---|---|
| IP-U-01 | MVP 步分套利与任务分层 | P0 | ★ 双臂再分层：loose（角色清晰）先于 tight（形变）；place + 双臂 step-cost 联合排序 |
| IP-U-02 | 桌面语义槽位地图 SSM | P1 | 不变（同时提供 T_rel 与形变关键点） |
| IP-U-03 | 失败挖掘 + 五轴协议对齐增广数据引擎 | P0 | ★ 增双臂轻量增广：角色镜像、左右臂互换、交接时刻抖动（孪生合成） |
| IP-U-04 | SSM 驱动干扰检测与内容级防御 | P1 | 不变 |
| IP-U-05 | 接口/延迟/信用分工程 | P1 | ★ 首日清单加：双臂角色日志、T_sync 探测、chunk 内两臂是否同步 |
| IP-U-08 | 排行榜贝叶斯估计与预算分配（并入原 IP-U-10） | P0 | 不变 |
| IP-U-09 | 可回放数字孪生与多保真阶梯 | P1 | ★ 新增：约束流形校验、角色/交接回放、形变耦合档 |
| IP-U-13 | 预测占据动态避障层 | P1 | ★ 双臂自碰撞并入 BRC 安全门（外部避障仍独立） |
| IP-U-14 | 官方 UnifoLM 底座栈利用 | P0（门） | ★ LCS 可选走官方 train_action_expert 的小适配器（不改骨干） |
| IP-U-16 | 跨任务操作知识图谱 OG-KG v2（收窄） | P1 | ★ 增第三关系族「协调关系」：hold-support/co-hold/insert-align/handover/twist-operate |
| IP-U-18 | 研究空白测绘与对标 | P0（方法） | ★ 矩阵 v7：新增空白格⑨⑩ |
| IP-U-19 | 云边协同双速服务架构 | P0 | ★ 协调层纳入边缘预算与调度（§2.30） |
| IP-U-20 | 服务级分层长期记忆系统 | P1 | ★ L1 增协调签名键（角色型×相对偏置×任务）与主导臂统计 |
| IP-U-21 | KG 模式归纳-巩固引擎 SICE | P0 | ★ 巩固队列加双臂增广（角色镜像/时序抖动）；MDL 准入承前 |
| IP-U-22 | KG 编译的符号运行时监督器 SRS | P1 | ★ 增双臂谓词族：双接触/闭链一致/交接就绪/时序同步 |
| IP-U-23 | 放置闭环原语 PLC | P1 | ★ 单手 → 双手同步 PLC（b_rel + 同步门，§2.29） |
| IP-U-24 | OOD 感知路由与跨集边际化 | P0 | ★ 第 4 新颖度通道：角色歧义熵 n_role |
| IP-U-25 | ★ 双臂角色-相对位姿协调原语 BRC（新增） | **P0** | 详见下 |
| IP-U-26 | ★ 轻量协调结构 LCS：共享-残差低秩 + 重建门（新增） | **P1** | 详见下 |
| ~~IP-U-17~~（并入 26） / ~~IP-U-07~~ / ~~IP-U-10~~ / ~~IP-U-12~~ | — | — | 承前 + 本轮退役 |

### IP-U-25 ★ 双臂角色-相对位姿协调原语 BRC（新增 P0）

- **动机**：官方三轴页眉明列「双手协调」（F85）；32 任务中明确/疑似双臂耦合 ≈12（F86，§2.28）；F80 给出三耦合模式与 leader-follower；前九轮仅覆盖放置轴。
- **与现有方案差异**：Co-VLA（F78）把 shared–residual 做进动作头并训练、TwinVLA（F79）训练期组合双单臂、VLBiMan（F81）依赖 one-shot demo、GF-VLA（F82）/ET-VLA（F83）需规划器或迁移框架。BRC 是**运行时外部结构层**：不改 WLA-Base 权重、贴固定 observation→action chunk、角色来自符号谓词而非重训。
- **技术可行性**：高（角色=谓词+查表+统计；约束投影=小 QP ≤16 变量）。核心不确定=角色误判与形变破坏刚性约束（R-U-46/47）。
- **所需资源**：官方 keyframe（F86 的 32 任务 episodes）、孪生 E38、边缘核 ≤3ms（§2.30）；无新算力。
- **落地步骤**：①SRS 双臂谓词（IP-U-22）；②约束流形库（rigid/axis/timing/deformable 退化）；③QP 投影 + 信赖域 + fallback；④同步释放接 IP-U-23 的双臂 PLC；⑤E38 消融定 δ/ε_r/T_sync。
- **风险**：R-U-46（形变）、R-U-47（角色/交接）、R-U-48（投影/低秩失效）。

### IP-U-26 ★ 轻量协调结构 LCS：共享-残差低秩 + 重建门（新增 P1）

- **动机**：双臂 chunk 名义 ~800 维（F80），但协调内在维度 ≈8~12（§2.27）。**轻量化有效自由度**而非网络（与 F84 的压缩/量化划清）。
- **与现有方案差异**：Co-VLA 的 SAE/LAC 是"模型内结构 + 重训"；LCS 是"模型外结构"：用官方 episodes 做秩/PCA 估计，运行时低秩投影 + **重建门 e_rec** + 全量 fallback，可选官方 train_action_expert 小适配器。分解先例归 Co-VLA，本项新颖性只在"免改架构、可回退、贴挑战赛接口"。
- **技术可行性**：高（PCA + 矩阵乘 ≤0.3ms）。核心不确定=形变任务低秩失效（e_rec 高 ⇒ 自动禁用）与 rank 过低估损精度（R-U-48）。
- **所需资源**：官方 episodes 的 chunk 统计、孪生 E39；无新算力。
- **落地步骤**：①逐任务秩谱 + e_rec(r)；②定 ε_rec/r_max；③运行时投影 + fallback；④可选小适配器；⑤E39 rank 扫描 + E40 跨臂/形变泛化。
- **风险**：R-U-48（投影与低秩门失效）；形变档由 e_rec 自动关闭（诚实边界）。

### 其余项 v10 修订摘要

- **IP-U-16**：第三关系族「协调关系」为首批具体化：co-hold（相对位姿固定）、insert-align（5 DOF 锁定 + 1 轴自由）、handover（事件 + 抓握转移）、twist-operate（旋转轴约束）；直接供 BRC 的 M 与 L1 键。
- **IP-U-22**：双臂谓词汇总成一套可靠性图，与 IP-U-23 的 c_place 共用阈值，避免"角色门/放置门/安全门"三套阈值漂移。
- **IP-U-24**：n_t 增第 4 信号 n_role=H(ρ)（角色熵）；角色歧义高时强制保守档（冻结为 L1 主导臂、禁交接/禁 nudge）。
- **IP-U-20**：协调签名键 = (instruction_hash, 耦合模式, 角色型)；额外存"主导臂 L/R"与 T_sync 统计，跨集直接复用。
- **IP-U-01**：双臂任务按 loose→tight 排序；理由是 loose 的约束近刚性、角色可由动词先验判，E38 收益最快。

## 5. 算法骨架（v10；★=本轮新增/改写）

```text
Algorithm: ★BimanualCoord_v10（chunk 后处理；边缘核 ≤3ms，与避障互斥）
Input: a_VLA(H×16), q, g, SRS_t, L1_bucket, deformable_flag
1. ρ ← argmax P(ρ | p_SRS, verb_prior, L1.dominant_arm)      # ANCHOR/ACTOR/IDLE
2. if deformable_flag: M ← keypoint/graph constraint          # 退化模型（R-U-46）
   else: M ← {T*_rel, A_c} 相对/轴约束流形
3. a* ← QP_project(a_VLA, M, q, g, self_collision=0, ‖a−a_VLA‖≤δ)
4. if infeasible or ‖a*−a_VLA‖>δ: a* ← a_VLA; log failure_signature
5. if LCS_enabled: a* ← P_r a* ; if e_rec(r)>ε_rec: a* ← full
6. return a*    # 事件点触发 role switch / handover

Algorithm: ★BimanualPLC_v10（承 PlacementCloser_v9）
  detect co-hold ⇒ b_rel ← T_obj^{-1}T_goal
  release iff |t_L−t_R|≤T_sync ∧ M OK ∧ ‖b_rel‖<r_tol
  nudge: 共持微调 1 次/集（另一手用 ANCHOR 零空间保持）

Algorithm: OODRouter_v10 / EdgeKernel_v10 / Consolidator_v10 / Memory_v8
  承 v9，仅：①n_t 增角色熵通道 n_role；②调度插入"安全投影"于 PLC 前；
  ③Consolidator 增双臂镜像/左右互换/时序抖动合成（IP-U-03/21）；
  ④LCS 重建门在边缘执行、PCA 基底云端下发（IP-U-19 双速）。
```

## 6. 实验设计（E1~E37 承前；新增 E38~E40）

| 实验 | 对应 | 方法 | 指标 | 通过判据 |
|---|---|---|---|---|
| E38 双臂协调结构消融 | IP-U-25/22/16 | 孪生任务 FoldTowel(tight/形变)、ZipUp(形变)、PlugCharger(loose)、Unlock(leader-follower)、ColorArrangement(independent 对照)；四组：{独立 chunk, +角色, +角色+相对约束QP, +LCS}；注入相对偏置 σ_rel、交接延迟、角色翻转 | 任务成功率、相对位姿误差、自碰撞率、角色切换成功率、步分损耗、延迟 | 角色+约束在 loose/tight 均 ≥+10pt vs 独立；自碰撞↓；延迟 ≤3ms；independent 对照 |Δ|≤1pt |
| E39 低秩维度扫描 | IP-U-26 | rank r∈{2,4,6,8,12,full}；逐任务 PCA 谱与 e_rec(r)；扫描 ε_rec/r_max | e_rec、成功率、检索/验证成本 | rigid/loose 在 r≤10 达 full 的 ≥98%；deformable e_rec 高 ⇒ 自动禁用；rank 降 40% 不掉点 |
| E40 跨臂/角色/形变泛化 | IP-U-25/24 | 左臂主导训练→右臂主导/镜像测试；角色互换；未见可形变实例；五轴 × 耦合模式交叉 | 跨臂成功率、角色互换成功率、OOD 成功率 | 镜像/互换跌幅 <5pt；形变档不崩（fallback 生效）；五轴不出现负迁移 |

## 7. 风险表 v10（R-U-01~45 承前；新增 R-U-46~48）

| 编号 | 风险 | 等级 | 缓解 |
|---|---|---|---|
| R-U-46 | **可形变破坏刚性约束**：FoldTowel/ZipUp/线缆/袋子不满足 rigid co-hold，T_rel 流形写错 ⇒ 投影给出自信的错误动作（本轮最大风险） | 高 | 耦合模式分类器 + 形变档改关键点/图约束；e_rec 高即禁用 LCS；形变任务优先只用角色/时序谓词，不做刚性投影 |
| R-U-47 | **角色误判与交接时机**：遮挡/指令含糊导致 ρ 错，或交接窗口估计错 ⇒ 双臂对拉/脱手 | 中高 | SRS 三信号 + 动词先验 + L1 主导臂；置信不足取保守（冻结角色）；交接需 p_handover_ready 谓词 |
| R-U-48 | **投影/低秩门失效**：QP 过约束扭曲原本有效的 VLA 动作；rank 过低丢失插入精度 | 中 | 信赖域 δ + slack + 全量 fallback；e_rec 门；E38/E39 扫 δ/ε_rec；投影幅值超阈即弃用 |

## 8. 开放问题（承前 1~33；新增 34~36 按 ROI 排序）

34. **双臂任务清单与耦合模式的 ground truth**：§2.28 仅为语义初判；需对官方 32 任务 keyframe 人工/半自动标注 coupling mode、角色型、交接时刻，并核对 E38 ——这决定 BRC 的适用范围（预计 loose≈4 先落地）。
35. **官方评分器如何判「双手协调」成功**：是否要求特定接触顺序/角色/同步释放？手册仍登录墙（F73 承前），只能靠首日实验任务探测 + 失败日志反推；与开放问题 31（r_tol）同批。
36. **冻结 WLA-Base 的 chunk 是否双臂同步、action layout 如何**：承 F60④/F74 的 obs 帧偏移堆叠；需读 submission 模板与模型 config 确认 16H 的排布与两臂是否同时间基——直接决定 BRC 能否在 chunk 内做相对投影。

## 9. 信息来源汇总（检索日 2026-12-01；★=本轮新增）

- ★ 官网复核：https://unibot.unitree.com/ 与 /challenges.html（三语页眉「抓取、放置与双手协调」、G1/DAPTO 2、五轴、成功率+步骤分）
- ★ HF collection（unibot-v1-challenge-dataset）：32 任务全名单与 episodes（HangCup/ArrangePlates/ArrangeTestTubes 补全；Updated Oct 14）
- ★ arXiv：Co-VLA 2606.20285；TwinVLA 2511.05275；VLBiMan 2509.21723；GF-VLA 2509.07957；ET-VLA 2511.01224；LiteVLA 2511.05642；TinyVLA 2409.12514；高效 VLA 综述 2510.17111
- ★ MDPI：Vision–Language–Action for UAV and Bimanual Manipulation: A Review（10.3390/drones10060412，2026-05-26；双臂三耦合模式 + leader-follower + ~800 维 chunk）
- 承前：F1~F77（官网四页、tasks、WLA config、unibot_submission、arXiv 放置/OOD/记忆/避障/跨具身/神经符号簇、F73 飞书登录墙）

**本轮一句话押注**：押 **IP-U-25（BRC：角色 + 相对位姿约束投影）× IP-U-26（LCS：共享-残差低秩 + 重建门）**——官方把「双手协调」与抓取、放置并列写在页眉（F85），而前九轮只对齐了放置轴；Co-VLA/TwinVLA/VLBiMan 已证结构化协调/共享-残差/相对空间有效，但都需改架构、重训或 demo（F78/F79/F81），没人做「不动权重、贴固定 chunk、带角色符号推理与重建回退」的运行时协调结构——它是规则里剩下的最后一条免费杠杆。
