<!-- IDEA:START -->
# 想法区 · U63（灵感词：预测性维护 / 通用操作）

> 灵感驱动研究循环 · 新循环第 2 轮（全局第 63 轮，2026-12-18）· 模拟人类研究者思考过程 · 承接 U62 · 赛事锚定：UniBot-V1 世界挑战赛（宇树科技，任务集 DAPTO 2）

## 先核查，后推进（本轮检索 2026-12-18；完整证据表见产物区 §0）

- **榜单复核**：主页 / leaderboard / runs 三页直抓，均 7071 B 同一纯 JS 壳（构建占位数字 `1797556500`，无「Coming Soon」、无静态榜单），**维持 U59 的 8 行快照**（榜首 MolmoAct/DexHacker 29.7% / 39.0；前 8 平均 25.2% / 33.8；失败集步骤分 s_f≈13.2–13.4），登录复核优先级不变。
- **接口复核**：GitHub atom feed 仍仅 2 commits，最新仍为 **2026-08-21「version 2」**；README 语义无变化。
- **数据集复核**：挑战集合 32 数据集仍全部 lastModified=2026-10-14、集合 lastUpdated=2026-09-11；U62 的 117 个非挑战 G1_Dex1 预训练池候选与 E0-⑨⑩ 待核项维持。**本轮新增数据线信号**：官方 `G1_WBT_SMPL_Inspire_*` 全身遥操家务数据集 82 个（2026-12-11 批量更新，如 Wipe/Mirror/Wipe Table/Dishwasher/Tidy Shelf/Replace Toilet Paper/Restock Drinks）、`UnifoLM-WBT-Dataset V3.0`（12-17）、`unitree_pingpong_datasets`（12-16）、`blog-assets`（12-14）——**官方数据资产从桌面 32 任务向全身家务大任务库扩张**；新增待核项 **E0-⑪**（WBT 数据格式/动作空间/embodiment 与 G1_Dex1 的差异，是否可作跨任务语义与阶段原语挖掘语料）。
- **学术面（本轮最大增量）**：arXiv「UniBot」仍无论文。**预测性维护轴新锚**：VLA-Tug（2611.08425，冻结 VLA 隐层校准探针做早期失败检测，约束漏报/误报）、Backtrack（2610.32941，冻结 VLA 小失败预测头 + 回退恢复，无需重训）、PREFAIL（2607.16921，升降任务失败前兆 + **latest intervention time**）、AAAI「Machines that know they are aging」（2607.28451，硬件健康度进推理/规划）、RoboMATCH（2611.40428，监控增强的多时间尺度任务-控制层次）、Glancer（2612.24607，4B 在线 judge 统一「子任务完成/出错」两问，29ms/次——**U61 的 I570「Glancer 式」首次有正式论文锚**）。**通用操作轴新锚**：GLA（2612.18079，14.1k 小时异构视频隐动作预训练通用 VLA）、WAIM（2612.26898，动作图像统一跨 embodiment 目标）、INSIDE（2612.24804，系统辨识式 embodiment gap 上下文）、PRIORA（2612.22936，MLLM 与动作基座共享动作接口 + 失败恢复）、StriPE（2612.05221，相位感知两阶段训练）、EffectVLA（2612.25986，动作条件效应预测接地动作表示）、ADAPT-M（2612.25728，自适应观测条件先验多任务 VLA）、RoboCommons（2612.12064，语言驱动的开放式演化评测）、LIBERO-Belt（2612.25945，移动传送带 + 指令不声明次数的重复循环评测——直接对应我方的 ConveyorSorting/重复子任务压力场景）。
- **不动摇**：U61–U62 的 I561–I588、定义 196–220、S1–S53 经核查无推翻理由，全部保留；本轮只做两件事：给「失败处理」补上前瞻预测与时机决策（I589），给「通用操作」补上统一接口/效应接地/留族泛化审计（I590）。

## 直觉驱动（两个灵感词的转化路径；先直觉后定义）

1. **预测性维护 → 失败前瞻监测与干预时窗（I589）**。**直觉**：好技师不是等机器冒烟再拆（反应式维修），而是听异响、看振动趋势、算剩余寿命，在最晚还能安全停机的那一刻动手——太早是浪费，太晚则不可逆。**U62 的缺口**：现有 I570 验证门、I583 rewind、I587 微搜索、I588 失败挖掘全是「失败已显现」后的反应式或离线事后；长时程任务（31% 重复子任务）与精度任务（25%）的失败多有前兆且累积（滑移、错位、进度偏移、抓取将脱），早 1–2 个 chunk 可救，但盲目早干预又会耗尽 I572 预算并制造扰动。**转化**：在 chunk 边界用轻量探针融合 VLA 隐层（可选）+ 已有可解释信号（I587-a 的跟踪残差 b̂ 当「硬件健康度/磨损代理」、I562 接触残差、I570 验证信念与连续失败 streak、I585 双通道漂移统计、限幅触发率），输出多时间尺度失败概率 p̂_t(h)、健康指数 H_t 与最近可干预时刻；再由 I583/I572 的动作集（continue/rewind/微搜索/降档/park）里选**期望净收益最大**的干预，而不是一超阈值就动。**与文献差异**：VLA-Tug 止于检测与漏报/误报界，Backtrack 只有单一回退，PREFAIL 面向非抓持升降且依赖已知策略结构，AAAI 只讲硬件老化未接任务层；我方把探针挂在 KG 阶段语义上、显式估计可挽救性与干预时窗、干预动作复用既有恢复基建、训练标签直接来自 I588 失败库——是「阶段化预测性维护」而非又一个失败分类器。
2. **通用操作 → 通用技能契约与留族泛化审计（I590）**。**直觉**：真正的通用操作是「一套工具箱做万种任务」，不是给 32 个任务各配一把专用扳手。**U62 的张力**：I582 簇适配器 + I583 逐任务剧本 + I584 KG 短期能抬分，但可能滑向碎片化补丁；I586 共享 (σ,u) 条件已把「一处定义」铺好，却缺少**接口契约、效应语义与必测的跨族迁移协议**，无法回答「共享主干到底够不够，适配器是否在掩盖不通用」。**转化**：不追 GLA/WAIM 级别的大规模预训练（时间与算力不许可），而是在接口层做「通用技能契约」——①统一 32 任务（及预训练池）的观测/动作/条件/效应字段；②把 KG 的 8 个阶段原语升级为共享技能槽，并加**动作条件效应预测**辅助头（预测物体状态/插入/包含/计数进度变化），用效应一致性对齐跨族原语语义；③建**留族/留簇泛化审计**（transfer matrix、worst-family 覆盖度 U、适配器边际增益 g_ad），用 E19 裁决共享主干与 I582 适配器的边界；④WBT Inspire 82 数据集只作语义/原语/效应词表挖掘候选（E0-⑪ 过格式门才用）。**与文献差异**：GLA/WAIM 是预训练范式、INSIDE 做 embodiment 上下文、PRIORA 是 MLLM 与动作基座共享接口、EffectVLA 做效应预测接地；我方把它们拆成可在现有 SCOPE 上增量落地的三件事（契约 schema、效应辅助损失、留族审计），核心产出是**可证伪的通用性裁决**而非新基座。

本轮**不推倒重来**：I561–I588 与定义 196–220 全部保留；升级 I570（失败标签/在线风险共享）、I583（暴露阶段级可干预动作）、I585（健康度特征源）、I587（b̂ 并入健康信号，微搜索降为可选干预动作）、I588（失败库为 I589 供标签，PR 表纳入预测误差）、I582（适配器改为条件保留，E19 裁决）、I586（原语槽与 I590 共享）；新增 I589/I590、E18/E19、定义 221–222、R627–R628、S54–S63、E0-⑪。

## 问题归纳（20–23 承 U61–U62 有效，本轮新增 24–25）

24. **失败处理仍是反应式且缺时机估计**：I570/I583/I587 都在失败显现后动作，没有「前兆→风险→最近可安全干预时刻」的前瞻决策；早干预浪费得分预算，晚干预则不可逆——需要一个带校准与净收益判据的预测性维护层（I589）。
25. **通用操作与任务特化的边界未裁决**：I582 簇适配器 + I583 逐任务剧本可能掩盖共享表示的不足；32 任务/10 族缺少统一技能契约、效应语义与留族泛化必测协议，无法证伪「是否真的更通用」（I590）。

## 解法构想（一行版；完整清单见产物区 §3）

I561–I588 全保留并升级触点（I570/I582/I583/I585/I586/I587/I588）· **I589 预失败前瞻监测与干预时窗（新：多尺度风险探针 H_t/p̂_t(h) → 可挽救性 → 干预净收益 argmax over continue/rewind/微搜索/降档/park，纯推理侧轻量头、标签来自 I588 失败库）** · **I590 通用技能契约与留族泛化审计（新：统一 schema + 8 原语效应预测辅助头 + 留族 transfer matrix/适配器边际增益裁决，E19 裁决 I582）** · 数据：117 非挑战 G1_Dex1 预训练池候选 + 82 个 G1_WBT_SMPL_Inspire 语义语料候选（E0-⑩⑪ 格式核对）。

## 修剪清单（显式冻结/合并/升级映射）

- **保留**：I561–I588 全部；定义 196–220；E0–E17；S1–S53；U47–U55 信任机器继续冻结。
- **升级**：I570（在线验证信念 + 失败片段标签接口给 I589）；I583（阶段节点暴露允许干预动作集与风险）；I585（双通道统计作为 I589 健康特征源）；I587（b̂ 作为硬件磨损/偏差健康代理并入 I589；c 层微搜索成为 I589 动作集之一）；I588（失败库供预失败标签；PR 表增加「预测误差/假阳性成本」项）；I582（簇适配器需 E19 边际增益证明）；I586（(σ,u) 原语槽与 I590 契约共享）。
- **合并**：①AAAI 硬件老化监测 → 并入 I589 的特征/健康度定义（不新开硬件监测模块）；②Glancer 在线 judge → 并入 I570 文献锚（不新增 judge）；③RoboCommons 开放式评测 → 并入 I581/E19 评测协议；④StriPE 相位感知采样/EffectVLA 效应预测 → 并入 I590 的效应辅助变体与 I586 训练可选变体（不新开训练点）。
- **条件采用**：I589 的干预动作必须过 E18 校准/安全/预算红线（ECE、漏报率、干预净值）；I590 效应头与共享主干必须过 E19 留族闸门，未过则保留 I582 适配器作为回退。
- **新增**：I589/I590；E18/E19；定义 221–222；R627–R628；S54–S63；E0-⑪。

## 最值得押注（一句话）

**全局押注不变（I578 干扰护盾管 s_f 池、I582 簇训聚合管 p 侧容量、I584 文法 KG 管基建复用），本轮增量押注 I589「预失败前瞻监测与干预时窗」**——它把 U62 已有的 I570/I583/I585/I587/I588 信号与标签串成**零重训、纯推理侧、当天可先用低维特征版上线**的前瞻层：若 5–10% 的失败 episode 存在可挽救前兆且干预成功率 30–50%，则 p 增 0.7–1.9pp（s 约 +0.6–1.7），代价仅是轻量探针与严格预算；I590 是训练侧的通用性裁决与长期基建，随 SCOPE 重训窗口并行，E18/E19 分头证伪。

**最大风险**：仍是 R594+R595（评分点错位与示范外失败）——I589 只能挽救有前兆且可干预的失败（新增执行层衍生风险 R627：假阳性导致过度保守/预算浪费），对任务理解或评分维度错位无能为力。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 63. 预失败前瞻监测与干预时窗 · 通用技能契约与留族泛化审计 · SCOPE + LGR/TIR + PAS/SSF/UAP/FLA（UniBot-V1 竞赛特化 · 承接 U62）

### 0. 检索核查更新（本轮检索日期：2026-12-18；U57–U62 的 S1–S53 仍有效，此处只列复核与新增）

| # | 来源 | 链接 | 核实结果 |
|---|---|---|---|
| S54-复核 | 主页 / 排行榜 / Runs 直抓 | https://unibot.unitree.com/ ；https://unibot.unitree.com/leaderboard.html ；https://unibot.unitree.com/runs.html | 三页均为 **7071 B 同一纯 JS 壳**（含构建占位数字 `1797556500`，无「Coming Soon」、无静态榜单数据）；**维持 U59 快照 8 行**（榜首 MolmoAct/DexHacker 29.7% / 39.0；前 8 平均 25.2/33.8；s_f≈13.2–13.4），登录复核优先级不变 |
| S55-复核 | GitHub atom feed | https://github.com/unitreerobotics/unibot_submission/commits/main.atom | 全库仍仅 **2 commits**，最新仍为 **2026-08-21「version 2, support observation-based frame-skipping stacking…」**；接口语义记录无变化 |
| S56-复核 | HF 挑战集合 | https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset-6a3138a00ea492d60df023c8 | 32 个数据集全部 lastModified=2026-10-14，集合 lastUpdated=2026-09-11；权威 32 任务清单与 U62 一致 |
| S46-复核 | 预训练池候选 | https://huggingface.co/api/datasets?author=unitreerobotics&limit=1000 | org 仍 478 数据集；G1_Dex1 系列 149、非挑战 117 候选不变（E0-⑩ 仍待核） |
| S57-新 | 官方数据线扩张（WBT/其他） | https://huggingface.co/api/datasets?author=unitreerobotics&limit=1000 ；https://huggingface.co/api/collections?owner=unitreerobotics&limit=50 | **`G1_WBT_SMPL_Inspire_*` 全身遥操家务数据集 82 个（2026-12-11 批量更新）**：Wipe Mirror / Wipe Sink / Wash Clothes / Load-Unload Washer / Put Cups & Plates in Dishwasher / Tidy Shelf / Restock Drinks / Replace Toilet Paper / Take Fried Food & Serve 等；`UnifoLM-WBT-Dataset V3.0` 12-17、`unitree_pingpong_datasets` 12-16、`blog-assets` 12-14 更新——**官方资产从桌面 32 任务向全身家务长时程扩张**；WBT 的格式/动作空间/embodiment 未核（**新待核 E0-⑪**） |
| S58-新 | 失败预测/恢复双锚 | https://arxiv.org/abs/2611.08425 （VLA-Tug）；https://arxiv.org/abs/2610.32941 （Backtrack） | **VLA-Tug**：冻结 VLA 隐层上的轻量校准探针，用预失败片段监督做早期失败检测，显式约束漏报/误报率；**Backtrack**：冻结 VLA 的小失败预测头 + 回退恢复，只用户外结果标注的 rollout、无需重训策略——**I589 的直接文献锚** |
| S59-新 | 干预时窗 + 硬件老化 | https://arxiv.org/abs/2607.16921 （PREFAIL）；https://arxiv.org/abs/2607.28451 （AAAI aging） | **PREFAIL**：升降任务的失败前兆识别，强调 **latest intervention time**（检测到失败是否仍可被及时干预）；**AAAI**：硬件老化（电池/传感器漂移/时序错误）显式进入推理规划，提出硬件自感知——**I589「时机」与「健康度」两要素锚** |
| S60-新 | 监控层次 + 在线 judge | https://arxiv.org/abs/2611.40428 （RoboMATCH）；https://arxiv.org/abs/2612.24607 （Glancer） | **RoboMATCH**：监控增强的多时间尺度任务-控制层次，用低层物理状态动态调高层决策频率以治长时程开环盲；**Glancer**：4B 在线 judge，统一「子任务完成/是否出错」两问（29.0 ms/次）——**I570 的正式论文锚**（并入，不新增 judge） |
| S61-新 | 通用操作/跨 embodiment 四锚 | https://arxiv.org/abs/2612.18079 （GLA）；https://arxiv.org/abs/2612.26898 （WAIM）；https://arxiv.org/abs/2612.24804 （INSIDE）；https://arxiv.org/abs/2612.22936 （PRIORA） | **GLA**：14.1k 小时异构视频隐动作监督预训练通用 VLA；**WAIM**：把末端位姿/夹爪渲染成动作图像作为跨 embodiment 共同目标；**INSIDE**：系统辨识式推断 command-response / motion-image 关系作为 embodiment gap 上下文；**PRIORA**：MLLM 与动作基座共享动作接口（运动提案既可执行又可作推理基础）+ 失败恢复——**I590 接口/上下文/效应思路锚** |
| S62-新 | 效应/相位/先验三锚 | https://arxiv.org/abs/2612.25986 （EffectVLA）；https://arxiv.org/abs/2612.05221 （StriPE）；https://arxiv.org/abs/2612.25728 （ADAPT-M） | **EffectVLA**：动作条件效应预测（预测动作导致的潜空间变化）接地动作表示；**StriPE**：相位感知的两阶段训练（stride resampling + phase-guided exploration）；**ADAPT-M**：CVAE 动作头用可部署观测预测自适应先验，解决训练-推理先验错配——**I590 效应辅助头与 I586/训练可选变体的锚** |
| S63-新 | 通用评测/动态重复两锚 | https://arxiv.org/abs/2612.12064 （RoboCommons）；https://arxiv.org/abs/2612.25945 （LIBERO-Belt） | **RoboCommons**：语言驱动的开放式演化评测（用户指定行为→生成可验证任务并累积共享仓库）；**LIBERO-Belt**：移动传送带 + 指令不声明循环次数的重复任务，评测异步策略——**直接对应我方 ConveyorSorting/重复子任务面，I581/E19 压力测试锚** |

**双源与待核状态**：榜单连续七轮无法静态复核（维持登录复核）；飞书规则未人工核读（E0-⑦）；数据集 2026-10-14 变更内容未逐任务核对（E0-⑧）；同名双版本差异未核（E0-⑨）；117 预训练池格式未核（E0-⑩）；**82 个 WBT Inspire 数据的格式/动作空间/embodiment 未核（新 E0-⑪）**；reset 时限未知（R623/E15-⓪ 维持）。

**关键核算（沿用 + 本轮细分）**：$s=100p+(1-p)s_f$；p 每抬 1pp ≈ +0.87s。**I589 预测性维护面**：若失败 episode 中 5–10% 存在可挽救前兆、干预成功率 30–50%，则 Δp=(1-p)·ε·ρ≈0.748×0.05×0.30…0.748×0.10×0.50 = **+1.1–3.7pp 毛值**，扣除假阳性/预算成本后保守取 **+0.7–1.9pp（s +0.6–1.7）**；**I590** 不单独许诺 p，主要通过训练窗口的效应辅助与池数据利用兑现（E19 通过后保守计 +0.5–1.2pp，防止 I582 碎片化隐性损失）；与 U62 路径（I582 +2–4pp、I587 +1.0–2.0pp、I586 +0.9–1.6pp、I583/I584 +0.8–1.3pp）叠加：p 25.2 → 29–32（理论值，实际按达成率打折）。

### 1. 本轮新证据分析（对 U62 判断的修正与强化）

**P-预失败前瞻可行（VLA-Tug/Backtrack/PREFAIL）**：三篇独立工作共同确认失败前兆可从 (a) VLA 隐层（VLA-Tug/Backtrack 冻结探针）与 (b) 预失败本体/动作轨迹（PREFAIL）学到，且不需要重训策略。U62 的 I570/I587 都是失败显现后的反应式门控；VLA-Tug 的校准漏报/误报界、Backtrack 的冻结策略低开销、PREFAIL 的「最近可干预时刻」分别补上了 I589 的检测、成本、时机三块。

**P-时机与硬件健康（PREFAIL/AAAI/RoboMATCH/Glancer）**：PREFAIL 指出「检测到失败≠仍可挽救」，必须显式估计干预时窗；AAAI 把硬件退化/传感器漂移作为可估计状态而非故障才处理；RoboMATCH 证明监控驱动的多时间尺度协调能治长时程开环盲；Glancer 证明 29ms 级在线 judge 可同时回答「完成/出错」。U62 已把 Glancer 式 judge 写进 I570，本轮获得正式论文锚并明确：I589 不只做检测，要做**健康趋势→风险→净收益干预**。

**P-通用操作表示与审计（GLA/WAIM/INSIDE/PRIORA/EffectVLA/StriPE/ADAPT-M）**：文献主流是更大规模预训练/跨 embodiment 表示，直接复制不现实；可迁移的三点是：①统一动作接口（PRIORA 的共享接口、WAIM 的动作图像共同目标）；②用**效应预测**接地动作语义（EffectVLA）；③把 embodiment gap 作为显式上下文（INSIDE）而非假设领域无关。我方 32 任务/10 族已有 KG 8 原语，正好可搭轻量「通用技能契约」：schema + 原语效应辅助头 + 留族泛化审计；StriPE 的相位感知采样与 ADAPT-M 的自适应先验作为 I586/I590 训练可选变体，不新开模块。

**P-动态与隐含计数评测（LIBERO-Belt/RoboCommons）**：LIBERO-Belt 的「移动传送带 + 指令不声明次数」正对应我方 ConveyorSorting（32 任务之一）与重复子任务进度歧义（I586）；RoboCommons 的开放式演化评测支持 I581/E19 的留族与动态压力测试设计。

**P-数据线扩张（WBT Inspire 82）**：12-11 批量出现的 G1_WBT_SMPL_Inspire 家务数据集语义覆盖（擦拭/洗涤/洗碗机/整理/补货/替换）与挑战的收纳/织物/排列族高度同构，可作为阶段原语与效应词表的挖掘语料；但动作空间/embodiment 未核（E0-⑪），**只作语义候选，不默认混入动作预训练**。

### 2. 方案总体架构（SCOPE + LGR + TIR + PAS + SSF + UAP + FLA + PGS + 本轮 I589/I590）

```
                    ┌──────────────── 离线（承 U62 + 本轮新增）────────────────────────────┐
                    │【I584+】任务文法 KG：32 任务权威族表 ×{物体/阶段原语/失败模式/脆弱点}   │
                    │【I588+】失败挖掘管线：失败片段定位→双 judge 归因→PR 优先级→实验积压     │
                    │    └─ 新增：失败库输出 outcome/预失败片段标签 →【I589-训练】             │
                    │【新 I589】PredMaintGuard 训练：多尺度失败风险探针 + 校准（ECE/漏误报界）│
                    │【新 I590】UnivSkillContract：统一 schema + 8 原语效应预测辅助头         │
                    │           + 留族/留簇 transfer matrix + 适配器边际增益审计(E19)         │
                    │【I586-训练】(σ,u) 标签导出（原语槽与 I590 共享，κ_z 门控）→ VLA 条件化   │
                    │【SCOPE+】117 非挑战 G1_Dex1 预训练池（E0-⑩）                           │
                    │【WBT-语义】82 G1_WBT_SMPL_Inspire 原语/效应词表候选（E0-⑪ 过门才用）    │
                    │ I583 剧本预编译（DAG 选项）；I585 双通道参考统计；I581 评测协议(+E19)    │
                    └───────────────▲──────────────────────────────────────────────────────┘
                                    │ 权重/探针/路由表/剧本库/画像表/KG/参考分布/契约 schema
┌───────────────────────────────────┴────────────────────────────────────────────────────┐
│ 在线 PolicyService（N 端口；U60 ⓪–⑧ 全保留）                                            │
│ reset()：I576 语言缓存 → 剧本加载（P_τ）→ I585-a reset 探针 → I589 风险状态/探针清零     │
│ get_action(obs) @ chunk 边界：                                                          │
│ ⓪ I576 语言路由 + 簇 adapter 选择（I582，E19 后条件保留）                     [D0/D1]    │
│ ① I562 残差接触 e_arm/e_grip → q_t；I587-a 跟踪偏差自校准 b̂（兼作健康特征）    [D0<1ms]   │
│ ② I570 进度信念 + 阶段验证问题 + 故障归因；【I589 特征汇入】                    [D1<50ms]  │
│ ②½-a I580 意图前馈；I586 条件供给：σ_k,u_k→VLA（与 I590 契约同源）            [D1]      │
│ ②½-b I578 事件确认（IoU 与门 + 状态机四出口）                                  [D1]      │
│ ②½-c【新 I589】前瞻监测与干预时窗：p̂_t(h)/H_t/可挽救性 → argmax 净收益动作     [D1<50ms]  │
│       （continue / rewind(I583) / 微搜索(I587-c) / 降档 / park(I572)）         [D0/D1]   │
│ ②¾ I585-b 双通道哨兵（世界漂移 + 策略偏移）→ 保守模式（禁激进干预/微搜索）      [D1]       │
│ ④ I572 得分预算规划：advance/retry/skip/park + 画像加权；【I589 干预消耗预算】   [D0]     │
│ ⑤ I571 目标+技能+进度条件化 VLA 出块（I586 条件；I582 adapter；I590 契约同构）   [D2]     │
│ ⑤½ I587-c 微搜索子程序（= I589 可选干预动作之一，三重上限不变）                 [D2]      │
│ ⑤¾ I587-b 相位依赖控制档（精度技能→chunk 减半+限速降档）                        [D0]     │
│ ⑥ I575 软截断安全尾；⑦ I577 延迟补偿外推 + I567 率限平滑；⑧ 可选延迟垫片                  │
└─────────────────────────────────────────────────────────────────────────────────────────┘
```

分层说明：I589 在线层是**轻量风险探针 + 干预决策器**（复用 I570/I585/I587-a/I562 特征，不重训 VLA；若可选 VLA 隐层探针则线性探针冻结主干），全部可一键回退到 U62 的「仅 I570 反应式」；I590 是**接口契约 + 效应辅助训练 + 留族审计**（离线/训练侧），其 E19 结论直接决定 I582 簇适配器保留强度；WBT 82 数据只进语义挖掘（E0-⑪）。

### 3. 创新点清单（I561–I588 承 U62 保留；I589/I590 本轮新增全展开）

**保留段（要点重述，全文见 U59–U62）**：I561 轴对齐轻增强 · I562 残差接触证据 · I569 步骤锚图 · I570 进度验证器（Glancer 式二合一 judge；本轮+失败标签接口） · I571 目标条件化 VLA（+技能+进度条件） · I572 得分预算规划器（本轮+干预预算） · I573→I585 策略偏移通道 · I574 回顾重标注引擎（+I586 标签导出） · I575 软截断安全尾 · I576 语言接地路由器 · I577 分级推理栈 · I578 干扰感知护盾 · I579 生成式场景锻造 · I580 意图前馈护盾 · I581 评测可用性工程（+E19/动态压力） · I582 任务隔离联邦聚合（本轮降为条件保留，E19 裁决） · I583 TaskPlaybook（DAG 选项；本轮+阶段可干预动作集/风险） · I584 TaskGrammarKG（权威 32 族表；本轮+8 原语效应槽） · I585 RealObsSentinel（双通道；本轮+健康特征源） · I586 SkillProgCond（技能-进度条件化；本轮与 I590 共享契约） · I587 FineMicro（精度带柔顺微操作；本轮 b̂ 并入健康信号，c 层并入 I589 动作集） · I588 FailMine（失败驱动研发闭环；本轮供 I589 标签）。工程卫生：I567 平滑限速 · I568 N 端口 serving。

---

**I589 PredMaintGuard（预失败前瞻监测与干预时窗：把反应式恢复变成前瞻式保养；本轮新增）**
- **动机**：U62 的 I570/I583 rewind/I587 微搜索都在「失败已显现」后动作，缺「前兆→风险→最近可安全干预时刻」的前瞻层；长时程重复（31%）与精度（25%）任务的失败具累积前兆（滑移/错位/将脱/进度偏移），早 1–2 chunk 可救、晚则不可逆，盲目早干预又浪费 I572 预算并引入扰动。VLA-Tug（S58）证明冻结 VLA 隐层校准探针可早期检测并约束漏/误报；Backtrack（S58）证明小失败预测头+回退无需重训；PREFAIL（S59）强调 latest intervention time；AAAI（S59）证明硬件健康/漂移应显式建模；RoboMATCH（S60）证明监控驱动多尺度协调有效。
- **与现有方案的差异**：①**阶段条件化多尺度风险**：不是 episode 级单一标量，而是以 I583 当前阶段 σ_k 为条件预测未来 h∈{1,2,4} chunk 的失败概率，与 KG 阶段绑定；②**时机而非仅检测**：显式估计可挽救性与最近可干预时刻 W_t，避免「一超阈值就动」；③**动作集复用**：干预候选就是既有 continue/rewind(I583)/微搜索(I587-c)/降档/park(I572)，按期望净收益选择并受预算与安全门约束；④**特征多源不增传感**：I587-a b̂（指令-实测残差）当硬件磨损/偏差健康代理 + I562 接触残差 + I570 验证 streak/信念方差 + I585 双通道漂移统计 + 可选冻结 VLA 隐层线性探针；⑤**标签来自 I588 失败库**：outcome-labeled rollout 的预失败片段自动标注，按任务/episode 分组切分防泄漏；⑥文献中 VLA-Tug 止于检测、Backtrack 仅回退、PREFAIL 局限非抓持升降且依赖策略结构——我方是阶段化预测性维护+多动作时机决策。
- **组件**：①**特征 φ_t**（chunk 边界计算）：低维可解释特征（必选）+ 冻结 VLA 隐层探针（可选，只在 E18 证明低维版不足时启用）；②**多尺度探针**：输出 p̂_t(h)=P(未来 h chunk 内失败 | φ_t)，经 isotonic/温度校准，训练标签由 I588 失败库生成（失败 episode 内距失败 ≤h 的窗口为正，成功 episode 负；分组切分）；③**健康/提前量**：H_t=1−max_h p̂_t(h)，L̂_t=min{h:p̂_t(h)≥θ_fail}，可挽救性 q_t（同窗内是否仍处于可干预状态，由历史干预成功与阶段残差界定）；④**干预决策**：对 a∈A_t={continue, rewind, micro_search, downshift, park} 估 r_a(t)·p̂−c_a，仅当 max_a G_a>0 ∧ t∈W_t ∧ 预算未耗尽 ∧ 非漂移保守禁用时动作；⑤**校准闭环**：记录干预结果回灌 I588 失败库，按周重校准阈值与 r_a。
- **技术可行性**：低维特征版零重训、D1 内 <50ms，当天可回放验证；探针为轻量 MLP/logistic/GBDT；标签复用 I588 失败库与 I570；可选 VLA 隐层线性探针训练成本≈E16 标签导出级别。无需新传感器/新接口。
- **所需资源**：标签 schema + 落盘 1 天（与 I588 合并）；低维探针训练/校准 1–2 天；E18 回放评测复用 E8 框架；无新数据采集。
- **落地步骤**：①P0：I588 失败库补 outcome/预失败标签字段；低维特征版探针在回放集上训练并校准；②P0 末：E18 回放 A/B（反应式 vs +I589），仅先接精度 8 任务 + 长时程 11 任务；③P1：通过闸门后全量启用，逐动作灰度（先 rewind/降档，后微搜索/park）；④P1：可选隐层探针消融；⑤P2：周级重校准 + 干预结果回灌 I588。
- **风险**：假阳性致过度保守/预算浪费；漏报导致错过不可逆点；干预动作本身扰动场景（R627：校准+净收益判据+时窗门+预算上限+漂移模式禁激进动作+E18 红线+保留反应式回退）。

**I590 UnivSkillContract（通用技能契约：统一接口 + 效应接地 + 留族泛化审计；本轮新增，训练/评测基建）**
- **动机**：通用操作的本质是「一套共享能力覆盖多任务」，而非 32 个任务各配补丁。U62 的 I582 簇适配器 + I583 逐任务剧本 + I584 KG 短期有效但可能碎片化；I586 已把 (σ,u) 做成共享条件，却缺接口契约、效应语义与跨族迁移的必测协议，无法裁决「共享主干是否足够、适配器是否掩盖不通用」。GLA（S61）证明大规模视频隐动作预训练可做通用 VLA、WAIM（S61）用动作图像统一跨 embodiment 目标、INSIDE（S61）把 embodiment gap 当上下文、PRIORA（S61）证明 MLLM 与动作基座共享动作接口可行、EffectVLA（S62）证明动作条件效应预测能接地动作表示、StriPE（S62）相位感知训练、ADAPT-M（S62）自适应先验、RoboCommons/LIBERO-Belt（S63）提供演化评测与动态重复压力场景。我方不复制大规模预训练，而是把这些洞察落成可在现有 SCOPE 上增量实现的**契约 + 效应辅助 + 留族审计**。
- **与现有方案的差异**：①I582 是容量隔离（簇适配器）、I586 是条件输入，I590 是**接口/组合/通用性裁决**——回答「要不要适配器、共享表示迁移到哪」；②不是新基座模型，而是版本化 schema + 8 原语共享技能槽 + 轻量效应预测辅助头；③显式以 worst-family（最差族）与留族/留簇 drop 作为闸门，防止平均分掩盖精度族/织物族崩塌；④WBT 82 数据先过 E0-⑪ 格式/embodiment 门，只作语义与效应词表候选；⑤E19 可证伪 I582 适配器与 I590 共享主干，两条路线由数据裁决，不双轴打架。
- **组件**：①**契约 schema C**（版本化）：统一 obs/action/language/stage(σ,u)/effect 字段与归一化、chunk 语义；32 任务 + 预训练池全部可解析（schema checker 100% 通过）；②**原语效应槽**：每个 KG 阶段原语 σ∈{抓,插,倒,叠,旋/锁,装,分,持} 定义结构化效应签名 ΔE_t（如目标位移/接触/包含/覆盖/计数或进度增量，尽量用可观测/可标注字段），训练共享效应预测头 ê(ΔE_t | h_t, a_t) 作为辅助损失，并用同类原语效应一致性、异类可分离性衡量对齐；③**留族/留簇泛化审计**：transfer matrix M、留族 drop Δ_LOFO(f)=S_f(全族训练)−S_f(留出f)、适配器边际增益 g_ad(f)=S_f(共享+I582)−S_f(共享)、通用覆盖度 U=各族得分的调和平均（惩罚最差族）；④**上下文/可选训练变体**：INSIDE 式 system-ID 上下文（用 I587-a 的 command-response 残差统计作为 embodiment/退化上下文，仅在池混合时启用）；StriPE 式相位感知采样与 ADAPT-M 式观测条件先验作为 I586/重训可选变体，不新开训练点。
- **技术可行性**：schema 与 checker 1–2 天工程；效应标签可由 32 任务 KG 阶段 + I569 锚点自动导出（与 I586 标签同管线）；效应预测头可先在冻结骨干特征上独立训练做审计（无需重训），再在 SCOPE 窗口作为辅助损失并入；E19 分阶段：先冻结骨干 effect/contract 审计，再在重训窗口做留簇/留族对照，避免一次性 10 族全量重训成本。
- **所需资源**：契约 schema 1–2 天；效应标签导出 1 天（复用 I574/I586 管线）；E19 评测 ≈ E16 算力（分阶段）；训练边际=效应预测小头+可选相位采样；无新传感器。
- **落地步骤**：①P0：定义 schema v1 与 8 原语效应字段；32 任务数据全量解析校验；②P0：E0-⑪ 抽样 5 个 WBT 数据集做格式/embodiment 判定；③P1：冻结骨干上训效应预测头 + 原语效应分离度审计；④P1：重训窗口做共享主干 vs I582 簇适配器对照（E19 分阶段）并计算 g_ad/U；⑤P2：按 E19 结论定适配器保留清单与池混合方案。
- **风险**：共享契约稀释难族容量（精度/织物）或强制统一导致训练成本上升；留族实验算力大；缓解（R628：worst-family 约束 + I582 适配器条件保留 + E19 分阶段 + 未过门回退 U62 方案）。

### 4. 形式化定义（U63 定义 221–222；196–220 承 U58–U62 有效）

**定义 221（预失败前瞻监测与干预时窗）**：设 chunk 边界 t 的特征 $\phi_t\in\mathbb R^d$（可选冻结 VLA 隐层 $h_t$、I587-a 偏差估计 $\hat b_t$、I562 接触残差 $e_t$、I570 验证信念/连续失败 streak、I585 双通道统计）。多尺度探针输出 $\hat p_t(h)=\Pr(\text{未来 }h\text{ 个 chunk 内失败}\mid\phi_t)$，$h\in H=\{1,2,4\}$；经保序校准 $g$ 使留出集 $\mathrm{ECE}\le\epsilon_{cal}$ 且 $\hat p_t(h_1)\le\hat p_t(h_2)$（$h_1<h_2$）。健康指数 $H_t=1-\max_{h\in H}\hat p_t(h)$；估计提前量 $\hat L_t=\min\{h:\hat p_t(h)\ge\theta_{fail}\}$（无则 $\infty$）；可挽救性 $q_t=\Pr(\text{当前状态存在可成功干预动作}\mid\phi_t)$。干预动作集 $A_t=\{\text{continue},\text{rewind},\text{micro-search},\text{downshift},\text{park}\}$，各动作估计恢复率 $r_a(t)$ 与步数/预算成本 $c_a(t)$；净收益 $G_a=p̂_t(\hat L_t)\cdot q_t\cdot r_a(t)-\lambda_t c_a(t)$。干预时窗 $W_t$ 定义为 $q_t\ge\theta_s$ 且至少一动作 $G_a>0$ 的时段；在线决策 $a^*=\arg\max_a G_a$ 仅当 $t\in W_t$、$G_{a^*}>0$、阶段/回合干预预算未耗尽且非漂移保守禁用时执行，否则 continue；干预结果回灌 I588 失败库用于周级重校准。

**定义 222（通用技能契约与留族泛化审计）**：契约 $\mathcal C$ 将任意任务 $\tau$ 的转移映射为规范元组 $(o_t,a_t,\ell_\tau,z_t,\Delta E_t)$，其中 $z_t=(\sigma_t,u_t)$ 为 I586 技能-进度标签，$\sigma_t\in\Sigma$（KG 8 阶段原语），$\Delta E_t$ 为原语效应签名（目标状态/接触/包含/覆盖/计数或进度增量等可观测字段）。共享策略 $\pi_\theta(a\mid o,\ell,z,\text{ctx})$，效应预测头 $e_\psi(\Delta E\mid h(o),a)$，效应辅助损失 $\mathcal L_{eff}=\mathbb E[\mathrm{dist}(e_\psi,\Delta E)]$；原语对齐度以类内效应离散度/类间距比衡量。对族集合 $\mathcal F$（10 族）：转移矩阵 $M_{f\leftarrow f'}=\mathrm{Eval}_f(\pi\text{ 训练于 }f'\cup\mathcal F\setminus f)$；留族退化 $\Delta_{LOFO}(f)=S_f(\pi_{\mathcal F})-S_f(\pi_{\mathcal F\setminus f})$；适配器边际增益 $g_{ad}(f)=S_f(\pi_{\text{共享}}+\text{adapter}_f)-S_f(\pi_{\text{共享}})$；通用覆盖度 $U=\mathrm{HM}_{f\in\mathcal F}(S_f)$（调和平均）。E19 闸门：共享主干通过需 $U_{share}\ge U_{cluster}-\delta_U$ 且 $\min_f S_f$ 不低于基线 $-\delta_w$；簇适配器保留需 $g_{ad}(f)>\delta_{ad}$；否则回退 I582 默认。

### 5. 算法伪代码（U63 增量；U62 §5 的 I586/I587/I588 继续有效）

```python
# ── I589 预失败前瞻监测（训练离线，推理在线）────────────────────────────
def extract_health_features(policy_state, obs, ctx):
    return concat([
        policy_state.vla_hidden,                 # 可选（冻结 VLA 隐层）
        policy_state.b_hat,                      # I587-a 跟踪残差=磨损/偏差代理
        obs.contact_residual,                    # I562 e_t
        ctx.verifier.streak_no, ctx.verifier.belief_entropy,  # I570
        ctx.sentinel.world_drift, ctx.sentinel.policy_shift,  # I585
        policy_state.action_sat_rate,            # 限幅触发率
    ])

def train_failure_probe(labeled_rollouts, group_key):
    # 标签来自 I588 失败库：失败 ep 内距失败 <=h chunk 的窗口为正
    X, Y, G = [], [], []
    for ep in labeled_rollouts:
        t_fail = ep.first_terminal_failure_time()
        for t, phi in ep.chunk_features():
            y = {h: int(t_fail is not None and 0 < t_fail - t <= h)
                 for h in CFG.horizons}
            X.append(phi); Y.append(y); G.append(ep.task_id)
    # 分组切分（任务/episode）防泄漏；多尺度头 + 单调性约束/校验
    probe = fit_calibrated_multihorizon(X, Y, groups=G,
                                        calibrator="isotonic")
    assert ece(probe, valid_split) <= CFG.eps_cal
    return probe

def predicative_maintenance(self, obs, ctx):
    phi = extract_health_features(self.state, obs, ctx)
    p = self.probe.predict(phi)                       # {h: p_hat_t(h)}
    H = 1.0 - max(p.values())
    L_hat = min([h for h, v in p.items() if v >= CFG.theta_fail],
                default=float("inf"))
    q = self.salvage_model.predict(phi)               # 可挽救性
    if ctx.drift_mode == "conservative":
        return "continue"                             # 漂移保守禁用激进动作
    best, best_g = "continue", 0.0
    for a in ["rewind", "micro_search", "downshift", "park"]:
        r_a, c_a = self.intervention_value(a, ctx)
        g_a = p.get(L_hat if L_hat != float("inf") else 1, 0.0) * q * r_a \
              - CFG.lam * c_a
        if g_a > best_g and ctx.budget.can_afford(c_a):
            best, best_g = a, g_a
    if best_g <= 0 or not ctx.in_window(q) or ctx.intervention_used >= CFG.B_int:
        return "continue"
    ctx.log_intervention(best, phi, p, q)             # 回灌 I588 失败库
    return best

# ── I590 通用技能契约（离线审计 + 训练辅助）───────────────────────────────
def validate_contract(episodes, schema):
    for ep in episodes:                                # 32 任务 + 预训练池
        rec = schema.parse(ep)                         # (o,a,l,z,dE)
        assert schema.check(rec), f"{ep.task}: schema violation"
    return True

def effect_aux_loss(e_pred, dE_true):
    return mean_distance(e_pred, dE_true)              # 共享原语效应槽

def generalization_audit(eval_scores, families, shared, cluster):
    # eval_scores: S[f][setting], 共享主干 vs 逐簇适配器 vs 留族训练
    U_share = harmonic_mean([eval_scores[f]["shared"] for f in families])
    U_clu   = harmonic_mean([eval_scores[f]["cluster"] for f in families])
    delta_w = min(eval_scores[f]["shared"] for f in families) \
              - min(eval_scores[f]["baseline"] for f in families)
    g_ad = {f: eval_scores[f]["cluster"] - eval_scores[f]["shared"]
            for f in families}
    keep_adapters = [f for f in families if g_ad[f] > CFG.delta_ad]
    # E19 闸门：共享主干不劣于簇方案且最差族不退化
    shared_pass = (U_share >= U_clu - CFG.delta_u) and (delta_w >= -CFG.delta_w)
    return {"U_share": U_share, "U_cluster": U_clu,
            "keep_adapters": keep_adapters, "shared_pass": shared_pass}
```

### 6. 复杂度与资源预算（增量；U58–U62 §6 全表继续有效）

| 模块 | 离线/在线 | 复杂度 | 资源 |
|---|---|---|---|
| I589 低维特征探针 | 在线 | 特征拼接 + 小模型前向，O(d)，D1 内 | <5ms/chunk；训练分钟级 |
| I589 隐层探针（可选） | 在线 | 冻结 VLA 隐层线性/MLP 头 | 复用隐层，边际 <5ms；训练小时级 |
| I589 干预决策 | 在线 | 4 动作净收益计算 O(|A|)，D0/D1 | 可忽略 |
| I589 标签生成 | 离线 | O(N_ep×T) 复用 I588 失败库 | 1 天（与 I588 合并） |
| I590 契约 schema/checker | 离线一次 | O(N_ep) 解析 | 1–2 天工程 |
| I590 效应标签导出 | 离线一次 | 复用 I569/I586 锚点管线 | 1 天 |
| I590 效应预测辅助头 | 训练侧 | 小预测头（可选冻结骨干先审计） | 重训窗口边际成本 |
| I590 留族/留簇审计 | 离线评测 | 分阶段（先冻结骨干，再重训窗口） | ≈E16 算力，E19 分阶段 |

### 7. 实验设计（E0–E17 承 U62 有效；新增 E18/E19/E0-⑪；E0-⑨⑩ 维持）

- **E18 预失败前瞻监测消融（I589，P0 末先行低维版，P1 完整版）**：数据=I588 失败库 outcome-labeled rollout（按任务/episode 分组切分）；设置：①U62 反应式基线（I570 验证门+rewind+可选微搜索）②+低维特征探针与校准 ③+净收益干预时窗决策 ④可选隐层探针变体 ⑤消融：去掉校准/去掉时窗/只允许单一动作（对照 Backtrack 式回退）。指标：校准 ECE≤0.05、Brier、早期检测 AUROC/AUPRC、触发精度≥60%、漏报率/假阳性率、提前量分布中位数≥1 chunk、干预后挽救率、p、s、**安全红线（碰撞/跌落/场景扰动率不增）**、干预预算消耗与净值>0、每阶段步数。回归护栏：4 短任务（HangCup/StoreCups/PlugCharger/PickOutBatteries）及 4 个非精度短线任务不退化；先仅在精度 8 + 长时程 11 子集灰度。预期：相对反应式基线净 p +0.7–1.9pp（s +0.6–1.7），假阳性成本被净收益判据压住。
- **E19 通用技能契约与留族泛化审计（I590，P1，随 SCOPE 重训窗口分阶段）**：⓪ schema 合规：32 任务 + 预训练池抽样 100% 通过 schema checker；⓪½ 8 原语效应标签一致性抽检（4 任务人工核对）；①冻结骨干效应头审计：原语效应类内散度/类间距比、效应对下游阶段推进的线性可读性；②训练窗口对照：`共享主干` vs `共享+I582簇适配器` vs `共享+可选相位采样/自适应先验变体`，分阶段先 4 簇/代表 3 族（插接/叠放/织物），再决定是否全 10 族；指标：各族成功率、调和平均覆盖度 U、最差族分数、留簇/留族 drop Δ_LOFO、适配器边际增益 g_ad、少样本适配（k=5/10 示范）效率、条件混淆率；闸门：共享主干 U_share≥U_cluster−δ_U 且 worst-family 不退化；仅 g_ad>δ_ad 的簇保留 I582 适配器，否则收敛为共享主干。③动态/隐含计数压力测试（LIBERO-Belt/RoboCommons 锚）：内部仿真造「移动传送带 + 指令不声明次数」切片，测重复进度/计数鲁棒性（对接 ConveyorSorting 与 I586）。预期：共享主干在池数据混入后 3 个代表族少样本效率提升，且不牺牲精度族。
- **E0-⑪ WBT 格式/embodiment 核对（P0）**：抽样 5 个 `G1_WBT_SMPL_Inspire_*`（如 Wipe Mirror / Dishwasher 系列 / Tidy Shelf）核对字段 schema（相机数/分辨率、动作/关节维度、控制频率、SMPL 与机器人映射、是否 G1 本体）；输出判定：仅语义/原语/效应词表可用 vs 可直接作动作预训练；不通过则只进 I590 的语义挖掘。

### 8. 风险登记（R594–R626 承 U62 有效；新增 R627–R628）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R627 前瞻监测假阳性/漏报/时机错 | 过度保守耗预算、扰动场景；或错过不可逆点白丢分 | 中 | 保序校准（ECE≤0.05）+ 净收益判据 G_a>0 + 可挽救性/时窗门 + 干预预算上限 + 漂移保守禁用激进动作 + E18 触发精度≥60%/漏误报红线 + 保留 I570 反应式回退 + 精度/长时程子集先行灰度 |
| R628 通用契约稀释难族容量/审计成本 | 强制共享主干降低精度族/织物族分数；留族实验耗算力 | 中 | worst-family 硬约束（最差族不退化）+ I582 适配器按 g_ad 条件保留 + E19 分阶段（冻结骨干审计先行）+ 效应头不在低维可解释特征未验证前不并入主训练 + 未过门回退 U62 方案 |

**最大风险（更新）**：仍为 **R594+R595（评分点错位与示范外失败）**——I589 只挽救「有前兆且可干预」的失败，对任务语义理解/评分维度错位无能为力；其执行层主要衍生风险是 R627（假阳性过度保守），由净收益判据与 E18 红线隔离在灰度链内。

### 9. 分阶段技术路线图（增量更新；框架承 U62 §9）

| 阶段 | 时间 | 本轮增量内容 | 闸门增量 | 回滚点 |
|---|---|---|---|---|
| **P0 基线冲刺** | 第 1–2 周 | + I588 失败库补 outcome/预失败标签字段；+ I589 低维特征探针与回放校准（当天可上灰度）；+ I590 契约 schema v1 与 8 原语效应字段、32 任务解析校验；+ E0-⑪ WBT 抽样核对 | G1 既有项 + **E18 低维版触发精度≥60%/ECE≤0.05/安全红线绿** + schema 100% 合规 | tag v0.1 |
| **P1 主线** | 第 3–6 周 | + E18 完整版（净收益干预时窗+可选隐层探针）；+ I590 冻结骨干效应头审计 + 重训窗口分阶段留簇对照（E19）；+ I582 适配器按 g_ad 裁决；+ 动态重复压力切片（LIBERO-Belt 式）；+ I586/I583 触点在重训中与契约联调 | G2 新增：**E18 净 p/s 正收益且安全红线全绿**、**E19 共享主干不劣于簇方案且最差族不退化**；承 U62 哨兵标定绿 | tag v0.2 |
| **P2 数据与收尾** | 第 7 周起 | + I589 全量启用与周级重校准（干预结果回灌 I588）；+ I590 按 E19 结论固化适配器清单；+ 预训练池（E0-⑩）与 WBT 语义（E0-⑪ 通过部分）混入/词表落地；+ sim2real 台账收尾 | G3 既有项 + 预检/金丝雀/哨兵三绿（承 U62）+ E18/E19 达标项入链 | tag v1.0（最稳提交） |

### 10. 修剪与继承表（U62→U63）

| 来源 | 处置 | U63 去向 |
|---|---|---|
| U62 I561–I588（SCOPE+PAS+SSF+UAP+FLA+PGS） | 保留 | 定义 196–220 继续有效 |
| U62 I570 进度验证器 | 保留+扩展 | 失败片段标签/在线信念供给 I589 |
| U62 I583 TaskPlaybook | 保留+扩展 | 阶段节点暴露允许干预动作集与风险 |
| U62 I585 RealObsSentinel | 保留+扩展 | 双通道统计作为 I589 健康特征源 |
| U62 I587 FineMicro | 保留+整合 | b̂ 并入 I589 健康代理；c 层微搜索成为 I589 可选干预动作 |
| U62 I588 FailMine | 保留+扩展 | 失败库供 I589 预失败标签；PR 表加预测误差/假阳性成本项 |
| U62 I582 任务簇适配器 | 保留+条件化 | E19 用 g_ad 裁决保留清单 |
| U62 I586 SkillProgCond | 保留+共享 | 8 原语槽与 I590 契约共享 |
| AAAI 硬件老化监测（本轮候选） | 合并 | → I589 特征/健康度定义（不新开硬件模块） |
| Glancer 在线 judge（本轮候选） | 合并 | → I570 文献锚（不新增 judge） |
| RoboCommons/LIBERO-Belt（本轮候选） | 合并 | → I581/E19 评测协议与动态压力切片 |
| StriPE/EffectVLA/ADAPT-M（本轮候选） | 合并 | → I590 效应辅助/训练可选变体（不新开训练点） |
| U62 E14–E17、R620–R626、S38–S53 | 保留 | 全部有效 |
| U63 新增 | — | I589/I590；E18/E19；定义 221–222；R627–R628；S54–S63；E0-⑪；§9 闸门增量 |

### 11. 一句话押注

最值得押注的创新点：**全局押注不变（I578 干扰护盾管 s_f 池、I582 簇训聚合管 p 侧容量、I584 文法 KG 管基建复用），本轮增量押注 I589「预失败前瞻监测与干预时窗」**——它把已有 I570/I583/I585/I587/I588 信号与标签串成零重训、纯推理侧、低维特征版当天可灰度的前瞻层：若 5–10% 失败 episode 有可挽救前兆且干预成功率 30–50%，净 p +0.7–1.9pp（s +0.6–1.7），代价仅为轻量探针、严格校准与预算门；I590 通用技能契约与留族审计作为训练/评测侧长期基建随 SCOPE 重训窗口并行，E18/E19 分头证伪、未过门即回退 U62 方案。
<!-- ARTIFACT:END -->
