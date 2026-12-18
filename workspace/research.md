<!-- IDEA:START -->
# 想法区 · U62（灵感词：创新点挖掘 / 技能学习 / 谐波减速器）

> 灵感驱动研究循环 · 新循环第 1 轮（全局第 62 轮，2026-12-17）· 模拟人类研究者思考过程 · 承接 U61 · 赛事锚定：UniBot-V1 世界挑战赛（宇树科技，任务集 DAPTO 2）

## 先核查，后推进（本轮检索 2026-12-17；完整证据表见产物区 §0）

- **榜单复核**：leaderboard / runs / 主页三页直抓，**外壳已更新**——「Coming Soon」文案消失（连续 5 轮后首次变化），现为纯 JS 应用壳（仅含构建数字，无静态数据）；榜单仍需登录复核。**维持 U59 的 8 行快照**（榜首 MolmoAct/DexHacker 29.7% / 39.0；前 8 平均 25.2% / 33.8；失败集步骤分 s_f≈13.2–13.4）。
- **接口复核**：GitHub API 限流，改用 **atom feed 通道**确认：unibot_submission 最新 commit 仍为 **2026-08-21（version 2）**，全库仅 2 commits，其后无新提交；README raw 再抓与 U58–U61 记录一致。无变化。
- **数据集复核（本轮最大增量）**：①HF 官方集合 **UniBot-V1 Challenge Dataset**（slug: unibot-v1-challenge-dataset-6a3138a00ea492d60df023c8）给出**权威 32 任务清单**，32 数据集 lastModified 全部 = 2026-10-14、全部非 gated——U61 记录成立且首次拿到完整任务名录；②**新发现：39 个同名族非挑战 G1_Dex1_*（下划线命名）数据集 2026-11-12~20 批量更新**（Store_Earphones / Toolbox_Storage / Fold_Clothes / Assemble_Mouse / Insert_Electronic_Components / Beading / Sort_The_Pills / Replace_Mosquito_Liquid / Assemble_The_Watch_Band / Jigsaw_Puzzle 等），org 全量 G1_Dex1=149、Apache-2.0 非 gated——**SCOPE 主轴预训练池可直接扩容**；③UnifoLM_WBT_SMPL 集合 12-10、UnifoLM-WBT-Dataset V3.0 集合 **12-17（当日）** 更新——官方数据资产线活跃，全身遥操（WBT）系列或为后续版本预兆；④**同名双版本疑点**：G1_Dex1_Store_Earphones（11-16，5 parquet）vs G1_Dex1_StoreEarphones（10-14，8 parquet）并存——新待核项 E0-⑨。
- **学术面**：arXiv「UniBot」仍无论文；DDG html/lite 仍不可用。**本轮文献新锚**：MAST-VLA（2610.32312，技能条件化 LoRA-MoE + 轨迹可供性先验，CALVIN 长时程）；PHASE（2609.30889，柔顺触觉相位检索用于少样本插入）；TDC（2602.14174，可迁移方向性柔顺控制）；F/T 运动学自适应（2608.21592）；谐波减速器传动误差/摩擦建模（2310.15875 / 2410.12685，物理背景）；ProTracer（2609.21369，本体感知引导失败诊断）；FLARE（2608.26645，失败感知自主纠正恢复）；FACT（2608.10232，失败感知因果训练）；BiPOP（2611.15317，长时程双手操作的偏序规划）；HARP-Bench（2611.11123，主动人类旁的 манипulation 评测）；WAM BEHAVIOR-1K 亚军写文（2611.13818，竞品方案公开先例）。
- **权威 32 任务族分类落档（I584 实证级增量）**：插接族 4（PlugCharger/PlugInEthernet/DisconnectEthernet/RemovePinnedNote）+ 锁扣拉链族 2（Unlock/ZipUp）+ 精密转移倾倒族 2（SyringeWaterTransfer/PourOutMedicine）+ 叠放族 2（PaperCupStacking/StackBowls）+ 排列族 3（ColorArrangement/ArrangePlates/ArrangeTestTubes）+ 分拣族 4（ConveyorSorting/FruitSorting/FruitCollection/PickOutBatteries）+ 收纳装箱族 10（PackBag/PackDoll/PackPhone/StoreCups/StoreEarphones/StorePaddle/OrganizePencilCase/OrganizeStationery/OrganizeTools/ToolboxStorage）+ 悬挂贴放族 2（HangCup/PlacePhotoFrame）+ 拼装族 1（SpellRobot）+ 织物族 1（FoldTowel；ZipUp 交叉）。**精度关键子集约 8 任务（25%）、长时程重复子任务子集约 10–11 任务（31%）——两类系统性失败面首次有精确坐标。**

## 直觉驱动（三个灵感词的转化路径；从 U61 学到的：先核证据，再动清单，只深化不推倒）

U61 的 I561–I585 与定义 196–217 经本轮核查无推翻理由，全部保留（含一处合并：I573 并入 I585）。三个灵感词继续做**同构转化**：

1. **技能学习 → 技能-进度条件化（I586）**：技能学习的本质抽象是「把可复用的行为结构变成一等公民」。UniBot 语境：31% 任务是**重复子任务长时程**（PackBag 装 N 件、ColorArrangement 摆 N 个、SpellRobot 拼 N 块）——同一场景同一技能在不同进度下正确动作不同，纯观测条件存在**进度歧义**；而 U61 的剧本（I583）与 KG 阶段原语（I584）已把「当前技能+阶段内进度」显式化了，只是停留在**旁路先验**（改规划不改模型）。转化：把 (技能 token σ, 进度标量 u) 作为 VLA 的**条件输入**——训练侧由 I569/I574 自动重标注导出标签（κ_z 置信度门控 + 条件 dropout），推理侧由剧本供给条件、I570 验证门校准。MAST-VLA 证明技能条件化 + LoRA-MoE 专家化在长时程多技能上有效（2610.32312），SPR 证明显式进度可学（2603.09292）。与 MAST-VLA 的差异：其技能词表需人工设计、MoE 专家化为主轴；我方技能词表直接由 KG 阶段原语导出（8 类）、且技能条件与 I583 剧本/I572 预算共享同一事实源——**结构先验一处定义、三处消费（模型条件/规划先验/验证门）**；MoE 专家化降级为可选变体（与 I582 任务簇适配器同占一轴，须 E16 裁决避免双轴打架）。
2. **谐波减速器 → 精度带柔顺微操作（I587）**：谐波减速器的本质抽象是「位置指令与真实关节之间存在系统性物理残差」（传动误差、扭转柔性、摩擦——2310.15875/2410.12685 的物理背景）。UniBot 语境：约 25% 任务是精度关键（插接/锁扣/精密转移），次毫米级对准在**纯位置控制 + 固定 chunk** 下成功率受限；头部方案（MolmoAct 单步推理强）大概率在「硬件物理层」没有专门处理。转化三层，全部**推理侧、零重训**：①**在线跟踪偏差自校准**——用指令关节增量 vs 实测关节增量的残差滑窗稳健估计偏差 b̂，动作前馈修正（F/T 运动学自适应同构，2608.21592；我方无 F/T 传感，用本体残差替代——ProTracer 证明本体感知足以定位失败，2609.21369）；②**相位依赖控制档**——精度技能（σ∈{插,旋/锁}）时 chunk 减半 + 限速降档（I567/I577 联动，已有基建）；③**微搜索子程序**——I570 验证「对准未插入」×连续 m_s 次 + I562 残差在接触带内时，触发平面螺旋（半径收缩）+ 轴向微进给（PHASE 证明柔顺相位检索可行 2609.30889；TDC 证明方向性柔顺可 sim2real 2602.14174），带半径/步数/次数三重上限，越带即退。
3. **创新点挖掘 → 失败驱动研发闭环（I588，流程型）**：创新点挖掘的本质抽象是「让优先级由数据决定而不是由直觉决定」。UniBot 语境：竞赛无公开写文（S38 连续确认）、榜单不可见——**别人的经验挖不到，自己的失败是唯一矿藏**；且 U58–U62 六轮清单里「哪个值得做」的排序一直靠拍脑袋。转化：内部评测后自动跑**失败挖掘管线**——失败片段定位（ProTracer 式本体感知）→ 双 judge 归因到 KG F 节点（I570 + Glancer 式 4B）→ 优先级得分 PR(f)=freq×Δp̂/cost → 实验积压（每项挂可证伪实验）→ 数据侧行动（I574 重标注 / FACT 式失败感知加权 2608.10232）。它与 I574/I584 共享全部基建，是**研发操作系统**而非新模型模块；FLARE 证明失败感知纠正可闭环（2608.26645），其运行时部分我们已有（I583 rewind），I588 只做**离线研发侧**。

本轮**不推倒重来**：I561–I582 与定义 196–214 全部保留；I583 增 BiPOP 式偏序 DAG 选项；I584 增权威 32 任务族表；I585 扩双通道（并入 I573）；新增 I586/I587/I588、E16/E17、定义 218–220、R624–R626、S46–S53、E0-⑨⑩。

## 问题归纳（20–21 承 U61 有效，本轮新增 22–23）

22. **两类系统性失败从未被显式建模**：(a) 精度族任务的次毫米插入在纯位置控制下存在系统性物理残差（指令-实测偏差、柔性形变）；(b) 重复子任务长时程的进度歧义（同场景同技能不同进度）。两者合计覆盖约 25%+31% 任务面，且都属「头部方案单步推理强也解不了」的结构性问题——I586/I587 分别对准。
23. **创新优先级缺数据驱动闭环**：清单 28 个点的排序依赖研究者直觉；竞赛无公开写文、榜单不可见，直觉错配的代价随剩余时间放大——需要把「挖掘」本身工程化（I588）。

## 解法构想（一行版；完整清单见产物区 §3）

I561–I585 全保留（SCOPE 主轴 + PAS 护盾 + SSF 锻造 + UAP/FLA；I583 增 DAG 选项；I584 增权威族表；I585 扩双通道并入 I573）· **I586 技能-进度条件化（新：KG 原语→σ/u 标签→VLA 条件注入→MAST-VLA 式 MoE 仅作备选）** · **I587 精度带柔顺微操作（新：偏差自校准→相位控制档→螺旋微搜索，全推理侧）** · **I588 失败驱动研发闭环（新：ProTracer 式定位→双 judge 归因→PR 优先级→实验积压）** · 数据扩容：149 个 G1_Dex1 开放数据集作跨任务预训练池（E0-⑩ 格式核对）。

## 修剪清单（显式冻结/合并映射）

- **保留**：I561–I582 全部；定义 196–214；E0–E15；§9 路线图框架。
- **合并**：①I573（五轴偏移监测）并入 I585 哨兵，扩为**双通道**（世界漂移通道=特征统计 vs 训练参考；策略偏移通道=原 I573 行为统计）——共享统计引擎与保守化动作集，减一个独立模块；②「MAST-VLA 式技能 MoE 专家」并入 I586 作可选变体（与 I582 适配器轴冲突，E16 裁决）；③「FACT 失败感知训练」并入 I588 的数据侧消费（不新开训练点）；④「BiPOP 偏序规划」并入 I583 剧本结构升级选项（线性链→DAG）。
- **升级**：I583（DAG 选项 + 消费 I586 条件）；I584（32 任务权威族表落档，簇边界/ξ 先验从直觉变实证）；I585（双通道）。
- **条件采用**：I586 的进度标签质量依赖 I569/I574 自动重标注准确率——先在 4 任务上审计标签混淆矩阵（E16-⓪），κ_z<θ 丢弃标签；I587 的微搜索必须过 E17 安全指标（碰撞率不增）才可进提交链。
- **冻结不变**：U47–U55 信任机器继续冻结。
- **新增**：I586/I587/I588；E16/E17；定义 218–220；R624–R626；S46–S53；E0-⑨（同名双版本差异）⑩（预训练池格式核对）。

## 最值得押注（一句话）

**全局押注不变（I578 干扰护盾管 s_f 池、I582 簇训聚合管 p 侧容量、I584 文法 KG 管基建复用），本轮增量押注 I587「精度带柔顺微操作」**——它是三个新点中唯一天然**零重训、纯推理侧、可逐层回滚**（偏差自校准→控制档→微搜索，三层各自独立上/下线）却正对 25% 精度任务面的点：头部方案强在单步推理、大概率没在「位置指令与真实关节的物理残差」这一层做文章（学术面检索亦无 UniBot 相关公开工作），8 个精度任务每抬 4–8pp 即总 p +1.0–2.0pp（≈s +0.9–1.7），且三层中的第一层（偏差自校准）当天可实现——I586 条件化作为训练侧主线随 SCOPE 重训窗口并行推进，两者在 E16/E17 分头验证。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 62. 技能-进度条件化 · 精度带柔顺微操作 · 失败驱动研发闭环 · SCOPE + LGR/TIR + PAS/SSF/UAP/FLA（UniBot-V1 竞赛特化 · 承接 U61）

### 0. 检索核查更新（本轮检索日期：2026-12-17；U57–U61 的 S1–S45 仍有效，此处只列复核与新增）

| # | 来源 | 链接 | 核实结果 |
|---|---|---|---|
| S1-复核 | 排行榜/Runs/主页直抓 | https://unibot.unitree.com/leaderboard.html ；https://unibot.unitree.com/runs.html ；https://unibot.unitree.com/ | 三页**外壳更新**：「Coming Soon」文案消失（连续 5 轮后首次变化），现为纯 JS 应用壳（HTML≈7.1KB，正文仅构建数字），无任何静态榜单数据。**维持 U59 快照 8 行**（榜首 MolmoAct/DexHacker 29.7% / 39.0；前 8 平均 25.2/33.8；s_f≈13.2–13.4），待登录复核 |
| S5-复核 | GitHub atom feed（API 限流改道） | https://github.com/unitreerobotics/unibot_submission/commits/main.atom | 全库仅 **2 commits**，最新 **2026-08-21「version 2, support observation-based frame-skipping stacking, image s…」**，与 U58–U61 记录一致，无新提交；README raw 再抓一致（metadata/get_action/reset、obs_delta_indices 双重语义、language 单 str、token 双重校验、N 端口 8765 起、§6 延迟与动作统计可能公示） |
| S6-复核 | HF 官方集合明细 | https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset-6a3138a00ea492d60df023c8 | **权威 32 任务清单首次完整落档**（见 §1 表）；32 数据集 lastModified 全部 = 2026-10-14、全部 gated:false、集合 lastUpdated 2026-09-11——U61 记录成立 |
| S46-新 | 数据资产扩容 | https://huggingface.co/api/datasets?author=unitreerobotics&limit=1000 | org 全量 478 数据集、G1_Dex1 系列 149 个（Apache-2.0、非 gated）；**39 个同名族非挑战 G1_Dex1_*（下划线命名）2026-11-12~20 批量更新**：Arrange_Surgical_Kits / Assemble_Mouse / Jigsaw_Puzzle / Light_The_Birthday_Candles / Assemble_The_Watch_Band / Beading / Mix_Drinks / Cosmetic_Storage / Notebook_Storage / Fasten_The_Belt_To_The_Pants / Fold_Clothes_Piece_By_Piece / Assemble_The_Gripper / Catch_Fish / Fold_Paper_Planes / Fold_Socks / Fold_The_Paper_Box / Hang_To_Dry_Socks / Inflate_Basketball / Insert_Electronic_Components / Install_The_Aluminum_Box / Jewelry_Box_Storage / Organize_The_Tweezer_Set / Packaged_Bread / Replace_Mosquito_Liquid / Serve_Pizza / Shoe_Rack_Placement / Soap_Storage / Sort_The_Pills / Stock_Beverages_On_Shelves / Storage_For_Emergency_Kit / Store_Earphones / Store_The_Badminton_Balls / Take_Out_The_Fan_And_Turn_On / Tie_Sandal_Straps / Toolbox_Storage / Wash_Cherries / Pink_Tool_Storage_Hard / Fold_Clothes / Assemble_Stool——**SCOPE 预训练池扩容候选（117 个非挑战 G1_Dex1）** |
| S47-新 | 同名双版本疑点 | https://huggingface.co/api/datasets/unitreerobotics/G1_Dex1_StoreEarphones ；https://huggingface.co/api/datasets/unitreerobotics/G1_Dex1_Store_Earphones | 挑战版 StoreEarphones（10-14，8 parquet）vs 非挑战版 Store_Earphones（11-16，5 parquet）并存；ToolboxStorage/Toolbox_Storage 同理。**E0-⑨ 新待核项**：双版本内容差异与命名规则 |
| S48-新 | 官方数据线活跃度 | https://huggingface.co/api/collections?owner=unitreerobotics&limit=50 | UnifoLM_WBT_SMPL 集合 12-10、**UnifoLM-WBT-Dataset V3.0 集合 12-17（当日）** 更新（全身遥操 SMPL 数据线）；UnifoLM_G1_Dex1_Dataset 集合 11-23——官方持续发资产，WBT 系列或为后续版本任务族预兆 |
| S49-新 | MAST-VLA | https://arxiv.org/abs/2610.32312 | 技能条件化 LoRA-MoE 适配器（LLM 骨干内 skill-query token + 路由偏置）+ 轨迹可供性空间先验；CALVIN ABC→D 长时程多技能跨场景 SOTA——**I586 的直接文献锚**；差异：其技能词表人工设计且以 MoE 为主轴，我方由 KG 原语导出且以条件 token 为主轴 |
| S50-新 | 柔顺插入/物理残差四锚 | https://arxiv.org/abs/2609.30889 （PHASE）；https://arxiv.org/abs/2602.14174 （TDC）；https://arxiv.org/abs/2608.21592 （F/T 运动学自适应）；https://arxiv.org/abs/2310.15875 + https://arxiv.org/abs/2410.12685 （谐波减速器传动误差/摩擦建模） | PHASE：柔顺触觉相位检索支撑少样本插入（插入有可检索的相位结构）；TDC：方向性柔顺可 sim2real；F/T 运动学自适应：用物理残差在线修正指令；谐波减速器两篇：传动误差与摩擦的系统性物理背景——**I587 的完整证据链** |
| S51-新 | 失败诊断三锚 | https://arxiv.org/abs/2609.21369 （ProTracer）；https://arxiv.org/abs/2608.26645 （FLARE）；https://arxiv.org/abs/2608.10232 （FACT） | ProTracer：本体感知即可引导失败片段定位（我方无 F/T 传感的替代路径）；FLARE：失败感知自主纠正恢复闭环；FACT：失败感知因果训练（数据加权）——分别锚定 I588 的定位、运行时（已有 I583 rewind 承接）、数据侧消费 |
| S52-新 | 长时程/干扰/竞品三锚 | https://arxiv.org/abs/2611.15317 （BiPOP）；https://arxiv.org/abs/2611.11123 （HARP-Bench）；https://arxiv.org/abs/2611.13818 （WAM BEHAVIOR-1K 亚军写文） | BiPOP：长时程双手操作的**偏序**规划（I583 DAG 选项锚）；HARP-Bench：主动人类旁操作评测（人为干扰轴参照）；WAM 亚军方案公开写文：**竞品竞赛方案公开是常态先例**——若 UniBot 榜单开榜后头部写文，I588 挖掘面可扩至竞品经验 |
| S53-复核 | 社区重处理版 | https://huggingface.co/api/datasets/RooibosT/g1_dex1_unifolm_3cam_16d_no_redgripper | 确认在架：2026-07-04、非 gated——P0 数据管线格式参照仍可用 |

**双源与待核状态**：榜单连续六轮无法静态复核（外壳本轮更新，登录复核优先级 ↑）；飞书规则（S7）未人工核读——干扰细则未知（E0-⑦）；数据集本体 2026-10-14 变更内容未逐任务核对（E0-⑧）；**同名双版本差异未核**（新，E0-⑨）；**预训练池 117 数据集格式未核**（新，E0-⑩）；reset 时限未知（R623/E15-⓪ 维持）。

**关键核算（沿用 + 本轮细分）**：$s=100p+(1-p)s_f$；p 每抬 1pp ≈ +0.87s。本轮按任务面细分：**I587 精度面** 8 任务×4–8pp → 总 p +1.0–2.0pp（s +0.9–1.7）；**I586 重复子任务面** 10–11 任务×3–5pp → 总 p +0.9–1.6pp；与 I582（2–4pp）、I583/I584（0.8–1.3pp）叠加路径：p 25.2 → 29–32（理论值，实际按达成率打折）。

### 1. 本轮新证据分析（对 U61 判断的修正与强化）

**P-任务清单实证化（数据侧最大增量）**：权威 32 任务（S6）：

| 族 | 任务 | 数量 | 关键属性 |
|---|---|---|---|
| 插接（含逆向） | PlugCharger, PlugInEthernet, DisconnectEthernet, RemovePinnedNote | 4 | 精度关键、接触带窄 |
| 锁扣/拉链 | Unlock, ZipUp | 2 | 精度+织物交叉 |
| 精密转移/倾倒 | SyringeWaterTransfer, PourOutMedicine | 2 | 精度+流体 |
| 叠放 | PaperCupStacking, StackBowls | 2 | 长时程重复 |
| 排列 | ColorArrangement, ArrangePlates, ArrangeTestTubes | 3 | 长时程重复（TestTubes 兼精度） |
| 分拣 | ConveyorSorting, FruitSorting, FruitCollection, PickOutBatteries | 4 | 长时程重复/动态 |
| 收纳/装箱 | PackBag, PackDoll, PackPhone, StoreCups, StoreEarphones, StorePaddle, OrganizePencilCase, OrganizeStationery, OrganizeTools, ToolboxStorage | 10 | 长时程（Earphones 线缆精度） |
| 悬挂/贴放 | HangCup, PlacePhotoFrame | 2 | 定位精度 |
| 拼装 | SpellRobot | 1 | 长时程重复 |
| 织物 | FoldTowel | 1 | 形变体 |

→ **精度关键子集 8 任务（PlugCharger/PlugInEthernet/DisconnectEthernet/Unlock/ZipUp/SyringeWaterTransfer/RemovePinnedNote/StoreEarphones，25%）；长时程重复子集 10–11 任务（31%）**。I584 的簇边界、ξ 先验、I583 默认剧本从此建立在实证族表上——U61 的「两天构建」成本再降。

**P-技能条件化（从旁路先验升级为模型条件）**：U61 的 I583 刻意让结构先验「不碰模型」（规避重训风险）；本轮证据表明应该补上「结构进模型」这条腿：MAST-VLA（S49）证明技能条件化是长时程多技能的 SOTA 路线；31% 重复子任务面的**进度歧义**（同场景同技能不同进度）是纯观测条件无法分辨的——SPR（S42）从「度量」侧、I586 从「条件」侧，两面夹击同一问题。与 I583 的关系：**互补而非冗余**——条件化失败（标签噪声）时剧本旁路仍工作；条件化成功时剧本条件供给更准。风险结构互不拖累。

**P-精度物理层（灵感词的硬件洞察）**：谐波减速器文献（S50 两篇背景）确认「指令-实测」系统性残差是高减速比传动的固有属性；G1 关节即此构型。三个文献锚（PHASE 柔顺相位/TDC 方向柔顺/F-T 运动学自适应）共同指向：**接触富集任务的最后一毫米属于控制层，不属于 VLA 单步推理**——而检索显示头部方案（单步推理强，S39）与全部 UniBot 相关工作（S38 零命中）均未覆盖此层。学术面上的「无人区 + 25% 任务面」是本轮最强的差异化机会。

**P-失败挖掘（流程创新的时机）**：竞赛无公开写文（S38 连续多轮）+ 榜单不可见 → 外部经验矿藏枯竭，**内部失败是唯一可挖矿藏**；WAM 亚军写文先例（S52）提示未来可挖竞品。ProTracer 证明本体感知足以做失败定位（我方接口恰无 F/T）；I588 把 U58–U62 六轮「直觉排序」升级为「数据排序」，服务剩余所有轮次的资源分配。

**P-数据扩容（SCOPE 主轴直接受益）**：S46 发现 117 个非挑战 G1_Dex1 开放数据集（149−32），其中 39 个 11 月刚更新；任务族高度互补（Fold_Clothes/Fold_Socks→织物族、Assemble_*→拼装族、Insert_Electronic_Components/Replace_Mosquito_Liquid/Beading→插接族、Sort_The_Pills→分拣族、Organize_The_Tweezer_Set→精密放置）——跨任务技能迁移的预训练池。前提是格式对齐（E0-⑩：通道数/分辨率/动作维度/控制频率核对，RooibosT 版管线为参照）。

**P-上线临近信号**：外壳更新（S1）+ WBT V3.0 当日更新（S48）→ 官方在活跃推进；榜单开榜后第一批动作应是登录复核快照 + I588 启动挖掘。

### 2. 方案总体架构（SCOPE + LGR + TIR + PAS + SSF + UAP + FLA + PGS）

```
                    ┌──────────────── 离线（承 U61 + 本轮新增）────────────────────────────┐
                    │【I584+】任务文法 KG：32 任务权威族表（S6）×{物体/阶段原语/失败模式/脆弱点}│
                    │    → I582 聚类交叉 / I581 ξ 先验 / I583 默认剧本 / I574 模板 / E10 矩阵 │
                    │【新 I588】失败挖掘管线：失败片段定位→双 judge 归因→PR 优先级→实验积压    │
                    │【新 I586-训练】(σ,u) 标签自动导出（I569/I574，κ_z 门控）→ VLA 条件化训练  │
                    │【新 SCOPE+】117 个非挑战 G1_Dex1 预训练池（E0-⑩ 格式核对后混入）        │
                    │ I583 剧本预编译（新增 DAG 选项，BiPOP 锚）；I585-参考统计（双通道参考）  │
                    │ I581-b 预检套件（SLO 四件套）→ G1/G3 闸门                              │
                    └───────────────▲──────────────────────────────────────────────────────┘
                                    │ 权重/路由表/剧本库/画像表/KG/参考分布
┌───────────────────────────────────┴────────────────────────────────────────────────────┐
│ 在线 PolicyService（N 端口；U60 ⓪–⑧ 全保留）                                            │
│ reset()：I576 语言缓存 → 剧本加载（预编译 P_τ）→ I585-a reset 探针（曝光/延迟/抖动）      │
│ get_action(obs) @ chunk 边界：                                                          │
│ ⓪ I576 语言路由 + 簇 adapter 选择（I582）                                    [D0/D1]    │
│ ① I562 残差接触 e_arm/e_grip → q_t；【新 I587-a】跟踪偏差自校准 b̂ → 动作前馈   [D0<1ms]   │
│ ② I570 进度信念 + 阶段验证问题（I583 q_k）+ 故障诊断                          [D1<50ms]  │
│ ②½-a I580 意图前馈（漂移模式禁 pre-hurry）【I586 条件供给：σ_k,u_k→VLA】      [D1]      │
│ ②½-b I578 事件确认（IoU 与门 + 状态机四出口）                                [D1]      │
│ ②¾ I585-b 双通道哨兵（世界漂移 + 策略偏移[原 I573]）→ 保守模式                [D1]      │
│ ③ I573→I585 行为统计（并入②¾）                                              [D1]       │
│ ④ I572 得分预算规划：advance/retry/skip/park + 画像加权 + 阶段预算先验         [D0]     │
│ ⑤ I571 目标+技能+进度条件化 VLA 出块（I586 条件；当前簇 adapter）              [D2]     │
│ ⑤½【新 I587-c】微搜索子程序（精度技能∧验证「对准未插入」∧残差∈接触带→螺旋+微进给）[D2]  │
│ ⑤¾【新 I587-b】相位依赖控制档（精度技能→chunk 减半+限速降档，I567/I577 联动）   [D0]     │
│ ⑥ I575 软截断安全尾；⑦ I577 延迟补偿外推 + I567 率限平滑；⑧ 可选延迟垫片                  │
└─────────────────────────────────────────────────────────────────────────────────────────┘
```

分层说明：I586 是**训练配方**（推理侧只多两个 embedding 查表）；I587 三层全部推理侧且逐层独立可回滚（a 校准→b 档位→c 微搜索）；I588 全离线（研发流程，不进在线链路）；I573 并入②¾后行为统计与世界漂移共享滑窗引擎。

### 3. 创新点清单（I561–I585 承 U61 保留；I586/I587/I588 本轮新增全展开）

**保留段（要点重述，全文见 U59–U61）**：I561 轴对齐轻增强 · I562 残差接触证据 · I569 步骤锚图 · I570 进度验证器（Glancer 式二合一 judge）· I571 目标条件化 VLA（本轮升级：+技能+进度条件）· I572 得分预算规划器 · I574 回顾重标注引擎（本轮升级：+I586 标签导出）· I575 软截断安全尾 · I576 语言接地路由器 · I577 分级推理栈 · I578 干扰感知护盾 · I579 生成式场景锻造 · I580 意图前馈护盾 · I581 评测可用性工程 · I582 任务隔离联邦聚合 · I583 TaskPlaybook（本轮升级：DAG 选项 + 供给 I586 条件）· I584 TaskGrammarKG（本轮升级：权威 32 族表）· I585 RealObsSentinel（本轮升级：双通道，并入 I573）。工程卫生：I567 平滑限速 · I568 N 端口 serving。

---

**I586 SkillProgCond（技能-进度条件化训练：结构先验进模型；本轮新增）**
- **动机**：31% 任务是重复子任务长时程——同场景同技能在不同进度下正确动作不同，纯观测条件存在**进度歧义**；U61 的剧本/KG 已显式化「当前技能+阶段内进度」，但停留在旁路（改规划不改模型）。MAST-VLA（S49）证明技能条件化是长时程多技能 SOTA 路线；SPR（S42）证明进度可学。证据链完整。
- **与现有方案的差异**：MAST-VLA 的技能词表人工设计、以 LoRA-MoE 专家化为主轴；我方三点差异：①技能词表由 KG 阶段原语直接导出（8 类，零人工标注）；②技能条件与 I583 剧本/I572 预算/I570 验证门**共享同一事实源**——一处定义三处消费；③主轴是条件 token（近零参数增量），MoE 专家化仅为可选变体（与 I582 任务簇适配器同占适配器轴，须 E16 裁决）。
- **组件**：①**标签导出**：I569 锚点序列 → σ_t（阶段原语）与 u_t（锚点间弧长归一进度），κ_z 置信度门控（低置信丢弃标签而非错标）；②**条件注入**：VLA 条件 c_t=[ℓ; e_σ; p(u_t)]，训练时 10% 条件 dropout（防止推理时条件错误即崩）；③**推理供给**：剧本（I583）给出 (σ_k, û)，I570 验证门校准后再喂 VLA；④**可选变体（E16-③）**：精度族 LoRA-MoE 微专家（仅插/旋锁两族，MAST-VLA 式）。
- **技术可行性**：标签由既有 I569/I574 管线导出（增量=导出脚本）；训练并入 SCOPE 重训窗口（边际成本=两个 embedding 层+数据管道）；推理边际成本≈两次查表。
- **所需资源**：标签导出 1–2 天；重训走既有窗口；无接口改动。
- **落地步骤**：①4 任务标签混淆矩阵审计（E16-⓪）；②条件化训练 vs 无条件化对照（E16-①②）；③达标则全量+MoE 变体裁决；④与 I583 联调（条件供给链路）。
- **风险**：标签噪声导致条件失配（R624：κ_z 门控+dropout+E16 审计）；条件过度依赖（推理条件错误即崩——dropout 缓解+I570 校准兜底）；与 I582 适配器轴冲突（MoE 变体仅在 E16 证明 token 不足时启用）。

**I587 FineMicro（精度带柔顺微操作：物理残差的三层推理侧补偿；本轮新增）**
- **动机**：谐波减速器构型的「指令-实测」系统性残差（传动误差/扭转柔性/摩擦，S50 背景文献）+ 25% 精度任务面的次毫米对准需求——纯位置控制+固定 chunk 的成功率天花板；头部方案强在单步推理、学术检索显示此层无人覆盖（S38+S39+S50）。
- **与现有方案的差异**：F/T 运动学自适应（2608.21592）需要力传感，我方用**本体残差**（指令关节增量 vs 实测关节增量）替代（ProTracer S51 证明本体信号足以定位接触异常）；PHASE（2609.30889）需触觉阵列，我方微搜索由 **I570 验证门 + I562 视觉-本体残差**触发；文献均面向单任务插入，我方嵌入**剧本阶段结构**（σ∈{插,旋/锁} 时自动激活）——技能条件化的控制层配对。
- **组件**：①**I587-a 跟踪偏差自校准**：r_t=Δq_cmd,t−Δq_obs,t，滑窗 W_b 稳健估计 b̂（中位数/截尾），动作前馈修正 a'=a+Ĉb̂（‖b̂‖∞≤β_clamp），episode 内在线更新、reset 后重置；②**I587-b 相位依赖控制档**：σ∈{插,旋/锁} 时 chunk 减半+限速降一级（I567/I577 联动，纯配置切换）；③**I587-c 微搜索子程序**：触发=验证门「对准未插入」连续 m_s 次 ∧ I562 残差∈接触带；动作=平面螺旋（r_0→r_min 收缩，节距 λ）+轴向微进给；退出=插入验证通过/残差越带/步数预算 B_s 耗尽；每阶段至多一次。
- **技术可行性**：三层全部推理侧、零重训、零接口改动；a 层 O(1)/步（D0 内）；c 层动作模式是预定义参数化轨迹（不占推理预算）；回滚粒度=层。
- **所需资源**：实现 2–3 天；E17 评测算力（复用 E8 框架）；无新数据。
- **落地步骤**：①a 层先行（当天可上，回放验证 b̂ 稳定性）；②b 层配置接线；③c 层回放标定（触发精度/退出率）+ E17 消融；④三层依 E17 结果独立决定进提交链。
- **风险**：微搜索扰动场景（R625：三重上限+越带即退+episode 限次+E17 安全指标——碰撞率不增才启用）；b̂ 估计发散（clamp+中位数稳健估计+漂移模式禁用 c 层——与 I585 保守模式联动）；a 层与延迟补偿（I577）耦合（b̂ 只吸收低频偏差，高频归 I577——频带显式划分）。

**I588 FailMine（失败驱动研发闭环：让优先级由数据决定；本轮新增，流程型）**
- **动机**：竞赛无公开写文+榜单不可见（S38）→ 外部经验矿藏枯竭、内部失败是唯一矿藏；U58–U62 六轮清单排序依赖直觉，错配代价随剩余时间放大。WAM 亚军写文先例（S52）提示未来可挖竞品经验。
- **与现有方案的差异**：文献失败分析多止步于「诊断报告」（ProTracer）或「运行时恢复」（FLARE，我方已有 I583 rewind 承接运行时面）；我方差异：①诊断直接落到 **KG F 节点**（结构化归因，不是自由文本）；②产出是**带优先级得分的实验积压**（PR(f)=freq×Δp̂/cost），每项必须挂可证伪实验；③与 I574 重标注、FACT 式数据加权（2608.10232）双向闭环——挖掘结果反哺数据侧。
- **组件**：①**失败库**：内部评测全量回放落盘（episode+动作+判定）；②**定位**：ProTracer 式本体感知失败片段定位；③**归因**：双 judge（I570 + Glancer 式 4B）×KG F 节点（12+ 失败模式），置信度加权；④**排序**：PR 得分（Δp̂ 来自消融先验表，随实验结果回溯校准）；⑤**积压**：实验候选列表 → E 系列优先级；数据侧行动 → I574/FACT。
- **技术可行性**：全部离线、复用 I574/I584/I570 基建；LLM 辅助归因+人工抽检 20 条/月。
- **所需资源**：回放存储纪律 + 1–2 天管线实现；无训练。
- **落地步骤**：①失败库 schema+落盘（P0 起）；②定位+归因管线（P1）；③PR 表首版（首次内部全量评测后）；④每轮迭代优先深化积压头部项（与本循环的「挖掘/深化/修剪」纪律同构）。
- **风险**：归因噪声/挖掘偏置（R626：双 judge 交叉+置信度加权+人工抽检+PR 回溯校准）；回放存储不足（P0 起强制落盘纪律）。

### 4. 形式化定义（U62 定义 218–220；196–217 承 U58–U61 有效）

**定义 218（技能-进度条件化）**：标签 $z_t=(\sigma_t,u_t)$：$\sigma_t\in\{$抓,插,倒,叠,旋/锁,装,分,持$\}$（KG 阶段原语），$u_t\in[0,1]$（锚点间弧长归一进度）。标签置信度 $\kappa_z$ 由锚点匹配度给出，$\kappa_z<\theta_z$ 丢弃标签。VLA 条件 $c_t=[\ell;\;e_{\sigma_t};\;p(u_t)]$；训练时以 $p_{drop}=0.1$ 条件 dropout（$c_t$ 退化为 $[\ell]$）。推理时 $(\sigma_k,\hat u)$ 由剧本（I583）供给、I570 验证门校准。可选变体：精度族 LoRA-MoE 微专家（条件同上+路由偏置 $\rho(\sigma)$）——仅在 E16 证明 token 条件化不足时启用（与 I582 适配器轴冲突需裁决）。

**定义 219（精度带柔顺微操作）**：①跟踪偏差自校准：$r_t=\Delta q^{cmd}_t-\Delta q^{obs}_t$，$b̂_t=\mathrm{median}(r_{t-W_b..t})$（episode 内），修正 $a'_t=a_t+\hat C b̂_t$，$\|b̂\|_\infty\le\beta_{clamp}$；频带划分：b̂ 只吸收低频（<0.5Hz）偏差，高频归 I577 延迟补偿。②相位依赖控制档：$\sigma\in\{$插,旋/锁$\}\Rightarrow$ chunk 长度减半 ∧ 限速档 $-1$。③微搜索子程序：触发 $g_t=\mathbb 1[\mathcal V(\text{对准未插入})\ge m_s \wedge e_t\in B_{contact}]$；动作=平面螺旋 $r(s)=\max(r_{min},r_0-\lambda s)$ + 轴向微进给 $\delta_z$；退出 $=\mathcal V(\text{插入})=1 \vee e_t\notin B_{contact} \vee s\ge B_s$；每阶段至多一次；漂移保守模式下禁用。

**定义 220（失败挖掘优先级）**：失败模式 $f\in F$（KG 节点）；$\mathrm{PR}(f)=\mathrm{freq}(f)\times\widehat{\Delta p}(f)/\mathrm{cost}(f)$，其中 freq 由双 judge 归因置信度加权（$\mathrm{freq}=\sum_i \kappa_{judge}\cdot\mathbb 1[\hat f_i=f]$），$\widehat{\Delta p}(f)$ 为该失败模式对应干预的消融先验增益（随实验回溯更新），cost 为实现人日。积压按 PR 降序；每项必须挂一个可证伪实验（预期方向+判定阈值），两次实验不显著则降权（PR×0.3）。

### 5. 算法伪代码（U62 增量；U61 §5 的 I583/I584/I585 部分继续有效）

```python
# ── I586 标签导出（离线，并入 I574 管线）──────────────────────────────
def export_skill_progress_labels(episodes, anchors, kg_primitives):
    Z = {}
    for ep in episodes:
        seq = match_anchor_sequence(ep, anchors[ep.task])       # I569 匹配
        for t, (k, arc) in enumerate(zip(seq.stage_idx, seq.arc)):
            kap = anchor_confidence(ep, t, seq)                # 匹配度
            if kap >= CFG.kappa_z:                             # 低置信丢弃
                Z[ep, t] = (kg_primitives[seq.stage[k]], arc, kap)
    return Z                                                   # (σ, u, κ_z)

def vla_forward(obs, lang, cond, drop):                        # 条件注入
    if drop: cond = None                                       # p=0.1 条件 dropout
    e_sigma = embed_skill(cond.sigma) if cond else PAD
    e_prog  = embed_progress(cond.u)   if cond else PAD
    return vla(obs, lang, e_sigma, e_prog, cluster_adapter)    # I582 轴不变

# ── I587 三层（在线）─────────────────────────────────────────────────
def bias_calibrate(self, dq_cmd, dq_obs):                       # ⑤ 前一步后
    self.res_win.push(dq_cmd - dq_obs)                         # 低频带
    self.b_hat = clip(median(self.res_win), beta_clamp)        # 稳健+限幅

def apply_correction(self, a):
    return a + self.C @ self.b_hat                             # a'=a+Ĉb̂

def phase_gear(self, sigma):                                    # ⑤¾ [D0]
    if sigma in {INSERT, ROTATE_LOCK}:                         # 定义 219-②
        self.chunk_len //= 2; self.limiter.tier -= 1           # I567/I577

def micro_search(self, obs, ctx):                               # ⑤½ [D2]
    st = ctx.playbook.current                                  # I583 阶段
    if not (st.sigma in {INSERT, ROTATE_LOCK}
            and ctx.verifier.streak_no >= CFG.m_s
            and ctx.contact.in_band):                          # 触发门
        return None
    if ctx.drift_mode == "conservative" or st.searched:        # 漂移/限次
        return None
    st.searched = True
    return spiral_trajectory(r0=CFG.r0, r_min=CFG.r_min,
                             pitch=CFG.lam, dz=CFG.dz,
                             exit=lambda o: ctx.verifier.inserted(o)
                                        or not ctx.contact.in_band)  # 越带即退

# ── I588 挖掘管线（离线，P1 起）──────────────────────────────────────
def mine_failures(self, eval_round):
    F = defaultdict(float)
    for ep in eval_round.failures:
        seg = protracer_locate(ep.proprio, ep.actions)         # S51 定位
        a1 = self.verifier.attribute(seg, KG.F_nodes)          # I570 judge
        a2 = glancer_judge.attribute(seg, KG.F_nodes)          # 4B judge
        if a1.mode == a2.mode:                                 # 双 judge 交叉
            F[a1.mode] += (a1.conf + a2.conf) / 2
    ranked = sorted(KG.F_nodes,
                    key=lambda f: PR(f, F[f], self.gain_prior,
                                     self.cost_table), reverse=True)
    backlog = [falsifiable_experiment(f, self.gain_prior[f])
               for f in ranked[:K_TOP]]                        # 每项挂可证伪实验
    self.gain_prior.update(eval_round.ablation_results)        # 回溯校准
    return backlog                                             # → E 系列优先级
```

### 6. 复杂度与资源预算（增量；U58–U61 §6 全表继续有效）

| 模块 | 离线/在线 | 复杂度 | 资源 |
|---|---|---|---|
| I586 标签导出 | 离线一次 | O(N_ep×T) 锚点匹配 | 1–2 天，复用 I574 管线 |
| I586 条件化训练 | 离线（并入 SCOPE 重训） | +2 embedding 层 | 重训窗口内边际成本 |
| I586 推理条件供给 | 在线 | 查表 O(1) | D1 内 |
| I587-a 校准 | 在线 | O(W_b) 滑窗中位数，D0 内 | <1ms/步 |
| I587-b 相位档 | 在线 | 配置切换 O(1) | D0 |
| I587-c 微搜索 | 在线 | 参数化轨迹，无推理开销 | D2（动作流） |
| I588 挖掘管线 | 离线 | O(|F|×双 judge) | LLM API + 存储纪律 |
| E16/E17 消融 | 离线评测 | 各 ≈ E8 算力 | 复用评测框架 |

### 7. 实验设计（E0–E15 承 U61 有效；新增 E16/E17；E0-⑨⑩ 维持）

- **E16 条件化消融（I586，P1，随 SCOPE 重训窗口）**：⓪ 标签审计先行：4 任务（PackBag/ColorArrangement/PlugCharger/SpellRobot）混淆矩阵（σ 标签 vs I570 实测阶段），agreement<85% 则暂停训练先修标签；①{无条件化} vs ②{技能 token} vs ③{技能+进度} × 长时程重复 11 任务；④可选 MoE 变体仅在②③不足时测。指标：阶段推进率、p、s、条件混淆率、dropout 鲁棒性（推理时随机投毒条件 10% 的得分退化）。回归护栏：4 短任务（HangCup/StoreCups/PlugCharger/PickOutBatteries）无退化。预期：③≥① +2pp（长时程子集）、进度条件贡献 ≥ 技能条件贡献（歧义假设检验）。
- **E17 微操作消融（I587，P1，先行 a 层 P0 末）**：精度 8 任务 × {基线 / 仅 a 校准 / a+b 相位档 / a+b+c 微搜索}。指标：p、插入完成率、**碰撞/场景扰动率（安全红线：不增才启用下一层）**、每阶段步数、微搜索触发精度（触发时真需搜索的比例≥60%）与退出正确率≥90%。预期：a 层 +1–2pp（8 任务）、c 层再 +2–5pp；a 层回放验证：b̂ 收敛（W_b=50 步内方差<0.2×终值）。
- **E0-⑨⑩（数据核对，P0）**：⑨ 同名双版本抽样对比（StoreEarphones vs Store_Earphones 各 1 episode 并排可视化+特征 schema diff）；⑩ 预训练池格式核对：117 数据集 × {相机数/分辨率/动作维度/控制频率/language 字段} 批量脚本核对 → 输出可用集清单（预计优先纳入：织物/拼装/插接族近邻任务）。

### 8. 风险登记（R594–R623 承 U61 有效；新增 R624–R626）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R624 技能/进度标签噪声 | 条件化失配，训练被污染 | 中 | κ_z 门控丢弃低置信标签 + 10% 条件 dropout + E16-⓪ 审计先行（agreement<85% 不开训）+ 推理侧 I570 校准条件 |
| R625 微搜索扰动场景/卡死 | 精度任务反而丢分 | 中 | 触发三重门控 + 半径/步数上限 + 越带即退 + 每阶段限一次 + 漂移模式禁用 + E17 安全红线（碰撞率不增） |
| R626 失败归因噪声/挖掘偏置 | 积压误导资源分配 | 中 | 双 judge 交叉 + 置信度加权 + 月度人工抽检 20 条 + PR 回溯校准 + 两次不显著降权 ×0.3 |

**最大风险（更新）**：仍为 R594+R595（评分点错位与示范外失败）；本轮 I587 的 a 层（零风险先手）不改变主轴风险结构，c 层被 E17 安全红线隔离在可选链之外。

### 9. 分阶段技术路线图（增量更新；框架承 U61 §9）

| 阶段 | 时间 | 本轮增量内容 | 闸门增量 | 回滚点 |
|---|---|---|---|---|
| **P0 基线冲刺** | 第 1–2 周 | + I587-a 校准（当天可上，回放验证 b̂ 收敛）；+ I584 权威 32 族表落档（S6）；+ E0-⑨⑩ 数据核对；+ I588 失败库落盘纪律（P0 起）；+ I586 标签导出脚本 | G1 既有项 + **a 层回放验证绿** + 族表/数据核对产出 | tag v0.1 |
| **P1 主线** | 第 3–6 周 | + E16-⓪标签审计→条件化训练（随 SCOPE 窗口）；+ I587-b/c 与 E17 消融；+ I588 定位/归因/PR 首版；+ I583 DAG 选项实现（BiPOP 锚） | G2 新增：**E16-③ ≥ 无条件化 +2pp（长时程）**、**E17 各层安全红线全绿**；哨兵标定全绿（承 U61） | tag v0.2 |
| **P2 数据与收尾** | 第 7 周起 | + 预训练池（E0-⑩ 可用集）混入重训；+ I586 全量+MoE 裁决；+ I585 双通道全量；+ I588 每轮挖掘迭代 + sim2real 台账收尾 | G3 既有项 + 预检/金丝雀/哨兵三绿（承 U61）+ E16/E17 达标项已入链 | tag v1.0（最稳提交） |

### 10. 修剪与继承表（U61→U62）

| 来源 | 处置 | U62 去向 |
|---|---|---|
| U61 I561–I582（SCOPE+PAS+SSF+UAP+FLA） | 保留 | 定义 196–214 继续有效 |
| U61 I583 TaskPlaybook | 保留+升级 | +DAG 选项（BiPOP，S52）+ 供给 I586 条件（σ_k,û） |
| U61 I584 TaskGrammarKG | 保留+升级 | +权威 32 任务族表（S6）——簇边界/ξ 先验/默认剧本实证化 |
| U61 I585 RealObsSentinel | 保留+扩容 | 双通道（世界漂移+策略偏移），**I573 并入**（共享统计引擎与保守化动作集） |
| U61 I573 五轴偏移监测 | 合并 | → I585 第二通道 |
| MAST-VLA 式技能 MoE（本轮候选） | 合并/降级 | → I586 可选变体（与 I582 适配器轴冲突，E16 裁决） |
| FACT 失败感知训练（本轮候选） | 合并 | → I588 数据侧消费（不新开训练点） |
| BiPOP 偏序规划（本轮候选） | 合并 | → I583 DAG 选项 |
| U61 E14/E15、R620–R623、S38–S45 | 保留 | 全部有效 |
| U62 新增 | — | I586/I587/I588；E16/E17；定义 218–220；R624–R626；S46–S53；E0-⑨⑩；§9 闸门增量 |

### 11. 一句话押注

最值得押注的创新点：**全局押注不变（I578 干扰护盾管 s_f 池、I582 簇训聚合管 p 侧容量、I584 文法 KG 管基建复用），本轮增量押注 I587「精度带柔顺微操作」**——它是三个新点中唯一天然零重训、纯推理侧、可逐层独立回滚（a 偏差自校准→b 相位档→c 螺旋微搜索）却正对 25% 精度任务面的点：头部方案强在单步推理、学术检索确认「指令-实测物理残差」这一硬件层无人覆盖，8 个精度任务每抬 4–8pp 即总 p +1.0–2.0pp（s +0.9–1.7），a 层当天可上；I586 技能-进度条件化作为训练侧主线随 SCOPE 重训窗口并行，在 E16/E17 分头验证后择优入链。
<!-- ARTIFACT:END -->
