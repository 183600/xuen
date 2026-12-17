# 玄 · 

> 本文件由 xuen 维护：「想法区」「产物区」跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行.

<!-- IDEA:START -->
# 想法区 · U57（灵感词：UniBot-V1 / 行为树 / 社会影响）

> 灵感驱动研究循环 · 第 5 轮（2026-12-17）· 模拟人类研究者思考过程 · 承接 U56
> （任务模板标注「第 1 轮」，但状态文件显示 U56=第 4 轮；按连续性顺延为第 5 轮 / U57，迭代优先于推倒。）

## 本轮检索记录（全部检索于 2026-12-17；官方一手优先）

- **官网三页复检**：首页 `https://unibot.unitree.com/`、`/leaderboard.html`、`/runs.html` 均仍为 Coming Soon 遮罩。`/challenges.html` **首次披露官方口径数据规模：32 任务 / 32000 演示样本 / 169 小时**；参赛流程确认（注册→提交模型→预约测试→真机评测→榜单实时更新）。规则文档为 Feishu 在线文档（zh: `https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh`、en: `.../ZNHIdaGx0oPOlBxNVxkcswqqnnh`），JS 渲染 curl 不可读正文——**时间限制 / 泛化场景定义 / 步骤分算法仍未核实（情报缺口 I-1）**。
- **Runs 页是未来情报金矿**：页面文案承诺「所有模型在所有任务上的运行记录 + 按用户/模型/任务过滤 + 详情页**完整评测视频**」——上线后可直接分析头部方案的行为学（当前无内容可分析；「榜首成功率<30%」仍仅按任务简报采信，单列标注）。
- **接口零漂移**：`https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md` 重抓与 U56 记录一致（`action.pivot`[7] shared 必返、`lower_body`[15] 可声明、N 端口 8765 起、§6 延迟与动作统计规律）；GitHub API 显示仓库仅 2 个 commit（2026-07-10 初版、2026-08-21 v2「observation-based frame-skipping stacking, image scaling」）、**0 个 issue**——无参与者 Q&A 可挖，接口自 8 月起未变。
- **数据集实测（HF Collections API + datasets-server）**：collection `https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset` 经 API 实测含 **32 个子集、合计 33,276 episodes**（官方页口径 32000，差 ~4% 待解释），每任务 **970–1533 eps（相当均衡）**；LeRobot 格式、30fps、AV1、4 相机（head_stereo L/R + wrist L/R，640×480）；全部子集 lastModified 2026-10-14、collection lastUpdated 2026-09-11——**两个月无数据更新**。时长分布极不均（HangCup 1043 eps/19.5 万帧 ≈ 6.2s/ep；ArrangePlates 1069 eps/68.4 万帧 ≈ 21.3s/ep，差 3.4×）。
- **★ 本轮最大新事实——数据集 parquet 全列清单**（`https://datasets-server.huggingface.co/info?dataset=unitreerobotics/G1_Dex1_HangCup`，32 子集同构）：动作侧记录了**完整全身**：`action.pivot[7]`、`action.lower_body[15]`、`action.left_leg/right_leg[6]`、`action.base_command[4]`、`action.waist_action_joint[3]`、`action.action_torso[6]`、`action.action_d435[6]`、`action.gripper_controls[4]`，且 ee pose 有**双参考系**（`*_ee_pose_gripper_base` 与 `*_ee_pose_gripper_torso`）；观测侧有 `state.lower_body[15]`、`state.waist_state_joint[3]`、`state.state_torso[6]`、`state.state_d435[6]`、`recomputed_ee_valid`。**推论**：① `lower_body[12:15] ≈ waist_state_joint` 可直接对齐检验（U56 假设 A 几乎定案）；② pivot 语义可用逐帧协变量回归**完全离线判定**（H1 骨盆位姿 / H2 腰关节 / H3 迈步指令 / H0 忽略）；③ torso 参考系 = I562 腰链的自然定义，`T_base_torso(q_w)` 可直接从数据标定，不必猜 DH；④ `action_d435` 提示采集时头部相机位姿有记录/控制，但评测接口未暴露该键——仅作外参线索。
- **arXiv「UniBot」零命中**（2026-12-17 检索，唯一结果是 Ethereum 论文误配）→ **尚无公开论文使用 UniBot-V1 数据集或该赛道**；头部方案做法无从考证，但「结构化运行时 + 干预响应」方向在文献中也未被占领。
- **行为树文献**（arXiv API，2026-12-17）：**CABTO**（arXiv 2603.16809）——BT 用于操作时瓶颈在 grounding（高层动作模型+低层策略的接合）；**SharedKV-BT**（arXiv 2610.07327）——BT agent + 自回归模型，节点局部类型化决策、共享前缀 KV 并行评分多决策 + 执行验证（BT 状态注入策略上下文的低延迟实现证据）；另有 BTGenBot-2（小模型生成 BT，2026-02）、Fast/Resilient/Adaptable Loco-Manipulation Behaviors on Humanoids（2026-06）、Sequential Planning via Anchored Robotic Keypoints（2026-06）、Learning Structured Robot Policies from VLMs via Synthetic Neuro-Symbolic Supervision（2026-04）。
- **人为干扰 / 鲁棒文献**（arXiv API，2026-12-17）：**Test-Time Steering 进度排序**（arXiv 2612.23627）——用进度模型给候选动作打分做免训练纠偏（与 CheckTree 三值判定互补的另一条验证路线）；**Knowing Is Not Acting**（2612.26909）——表征更好≠控制更好（π0.5 配对实验），对「堆感知特征」的直接警示；**Task-State Energy Fields**（2612.21149）——双臂接触约束下保持接触的反应式安全响应集合（SocialYield「让」响应的安全滤波依据）；**CAPE-VLA**（2612.21666）——多源扰动训练侧鲁棒化（与部署侧响应策略互补，不同层面）。
- **上轮材料继续有效**：32 份 `tasks_v2/*/info.json` 评分卡、`uni_calib` / `unitree_sim_isaaclab` 标定链、U56 全部文献雷达条目。

## 直觉驱动

检索前我先问：三个灵感词在 U56 的骨架上各自「戳」在哪里？

1. **「行为树」戳的是运行时的形式化欠账**。U55 的 ScoreTree 是「评分对齐的被动评估结构」，U56 的 CheckTree 是「三值验证+ad-hoc 恢复调度」——我们一直在用树的形状，却从未给过树的标准语义。BT 给的正是缺的东西：tick 返回 {RUNNING, SUCCESS, FAILURE}、Selector(fallback) 把恢复从「调度函数」变成「子树」、Parallel 把「人手监控」从「热路径轮询」变成「独立分支」、黑板把 PassCache/锚点/线索信号的数据流收拢。**关键洞见：BT 在外、神经在内**——块内策略自由生成（不受刚性束缚），块边界 BT re-tick（结构确定性、可审计、利于 §6 信誉分）。SharedKV-BT 证明共享前缀 KV 下每 tick 注入节点 token 是低延迟的，策略条件化（活跃节点路径+黑板摘要 ≤4 token）在预算内。
2. **「社会影响」戳的是人为干扰的被动-主动分界**。人为干扰是 5 大泛化场景之一，而多数队伍（以及 U55/U56 自己）只做到了**被动检测**（PassCache 回归、基座漂移）。社会感知读法：人是可建模的智能体——干预分类（撤销/移动/遮挡/逼近/退场）后应有**主动响应策略**：让（yield：停手保持抓握等待人退场，安全滤波佐证于 2612.21149）、续（resume-from-state：不重序列化，从黑板当前态重锚继续——正是 PassCache+BT 黑板的用武之地）、重（retake：恢复子树重执行该步骤）。这把「干扰=丢分」翻转为「干扰=可回收步骤分」。另一个读法是 §6 的信誉维度：ScoreBT 的确定性 + 节点路径全量账本（CertV12）= 动作统计平稳、行为可解释、信任工程。
3. **「UniBot-V1」戳的是 U56 的数据假设**。U56 写「Hard 任务样本少」、池化放大 20–30×——本轮实测**每任务 eps 均衡（970–1533）**，任务级稀缺假设作废；但时长差 3.4×、步级难度分布完全未知。诚实处置：池化杠杆叙事保留但幅度改为待测；反事实配对（I561 的 P_obj/P_spa）先查 UniBot-V1 是否**原生含**同物异位/异物同位 episodes（泛化场景采集的副产品？），有则直接采样、无则增强构造——这是 V1Mine 的核心问题。更大的发现是 parquet 列表本身（见检索记录）：I562/I563 的两个「必须探测的未知」都可以先在离线数据上定案。

## 承接与修剪（U56 → U57，深化而非推倒）

| U56 项 | U57 处置 | 理由 |
|---|---|---|
| I561 SkillBank | **保留+修正**：任务级均衡→「步级难度分布未知」；反事实对改为「先查原生对再增强」 | 33,276 eps 均衡的新事实 |
| I562 WaistChain | **保留+升级**：语义假设 A 可离线对齐检验；腰链改为「直接 SE(3) 标定 T_base_torso(q_w)」 | state.waist_state_joint[3] + 双参考系 ee pose |
| I563 PivotProbe | **保留+前移**：拆两阶段——离线考古（数据回归判定 H0–H3+包络）先行，真机探针缩减为确认协议 | action.pivot 与协变量同框记录 |
| I564 WBRecovery | **保留，宿主变为 I571 恢复子树库** | BT fallback 是恢复动作的自然归宿 |
| I565 PassCache | **保留，黑板化**；签名比较结果供 I572 resume 决策 | 数据流收拢进黑板 |
| I566 SimPolish | 保留（附录级，G4 门后） | 无新信息 |
| I567 RoadGate | **保留+迭代**（G1 加 V1Mine/离线考古；G2 加 ScoreBT 编译验收；G3/G4 加 SocialYield） | 流程 |
| I556 ChunkGuard（已降级基线） | 归宿明确：BT 的 Timeout/Retry decorator | 形式化归位 |
| U54 附录 | 继续冻结 | — |

## 问题归纳（继承 U56，本轮新增）

1. **BT 反应性与块自主的边界**：中断在块尾还是块内生效？答案：块尾（Def 186/命题 58）——策略输入分布不变、反应延迟 ≤T_a 块，代价是块内最长 T_a 的迟钝窗口（消融验证）。
2. **人为干扰的最小感知特征与预算**：人手 ROI 占用/运动能量/接近率，每 N=5 块异步计算（不进 get_action 热路径）；干预分类器 P/R 需先在回放集校准。
3. **yield 的时间成本 vs 盲目的浪费成本**：响应决策表需评测器时间限制信息——**规则文档未核实（情报缺口 I-1）**，若限时则 yield 预算收紧；设计为参数化（Y_max/任务）以适应两种情形。
4. **UniBot-V1 是否原生含泛化变体 episodes**：官方 32000 vs API 33276 的差值是否=变体样本？每子集内部是否有 variant 字段？V1Mine 用 datasets-server /rows 抽样勘探。
5. **步级难度分布**：169h/33,276 eps 均值 18.3s 但跨任务差 3.4×；哪些评分步骤吃掉最多时长/失败——决定训练权重与 SimPolish 目标。
6. **pivot 语义的离线判定**：数据回归能否替代真机探针的第一阶段？（本轮假设：能判定到「假设族」级别，真机只做确认与包络验证。）

## 解法构想（新增 I571–I573；升级 I561/I562/I563；每项含动机/差异/可行性/资源/步骤/风险）

**I571 ScoreBT——评分卡编译的反应式行为树运行时（本轮主深化，统一 I551/I554 遗产+I564/I565/I556 宿主）**
- 动机：所有树状组件（ScoreTree、CheckTree、恢复调度、ChunkGuard 超时、PassCache 数据流）共享同一隐式语义；形式化为标准 BT（Sequence/Selector/Parallel/Decorator + 三值条件节点 + 黑板）消除 ad-hoc 调度，换来：反应式重 tick（干扰后自动恢复到正确子树）、恢复子树复用（I564 全身动作作为 fallback 选项）、确定性可审计执行（§6 信誉）、结构即策略条件（活跃节点路径+黑板摘要注入 ≤4 token）。
- 差异：vs LLM 生成 BT（BTGenBot-2/CABTO 路线）——我们的 BT 由**官方评分卡确定性编译**（可审计、与步骤分同构），不由 LLM 发明；vs CABTO 的 grounding 瓶颈——grounding 方案是学习式三值谓词（Def 174 遗产）+ 块级动作策略；vs SharedKV-BT——它做 agent 任务决策评分，我们做真机操作的反应式执行+策略条件化；vs 神经符号监督（2604 命中）——我们不在训练侧造符号监督，而在部署侧用符号结构约束执行。
- 可行性：编译器输入=32 张 info.json 评分卡（已有）；谓词=U55/U56 已定义的三值视觉/位姿谓词；黑板=内存 KV；节点路径 token 化 ≤4。资源：1 人周编译+性质测试，零 GPU。
- 步骤：① 评分卡→BT 编译器（Sequence=步骤序，每步=Selector[主子树, 恢复子树, hold-and-reobserve]）；② 三值条件节点（unknown→黑板标记+重验子树）；③ Parallel 干预监控分支；④ 黑板 schema 与 CertV12 账本（每块记 node_path）；⑤ 性质测试（每步可达、恢复完备、无活锁）+ golden replay。
- 风险：编译错误/过度刚性（R571）；缓解：性质测试+人工抽查 3 任务+块内策略自主保留。

**I572 SocialYield——人为干扰的意图感知三响应（本轮新押注）**
- 动机：人为干扰泛化场景下，盲目继续=干扰期间做无用功+可能与人冲突；冻结=干等；重做=浪费已完成步骤。三响应把干预变成可管理事件：让（yield τ：抓握冻结+安全保持，等干预结束信号=运动能量回落）、续（resume-from-state：PassCache 签名比对定位被撤销的谓词，只重验/重做受影响步骤——BT 黑板让「续」天然实现：verdict 降级 unknown→重验子树而非重置整棵树）、重（retake：恢复子树）。
- 差异：现有 VLA 鲁棒化集中在训练侧（CAPE-VLA 2612.21666 的扰动增广）或验证侧（Test-Time Steering 2612.23627 的进度评分）；本项是**部署侧对「人」这个特定扰动的主动响应策略**——HRI 文献有让步/中断处理，但与「步骤分可恢复性」结构结合（verdict 三值+黑板）是新的；「续」直接复用 U56 PassCache，边际成本极低。
- 可行性：人态特征=轻量检测（ROI 占用/运动能量，DINO 特征或 YOLO 一次前向，每 N=5 块异步）；分类器可在自建回放集上训练（干扰回放集 U56 已规划）；响应表成本敏感、可一键全局关闭（回退=盲目模式）。
- 步骤：① 干预分类学定义+回放集标注（undo/move/occlude/approach/withdraw）；② 分类器训练与 P/R 校准（误 yield 与漏检的不对称代价）；③ 响应表实现（yield 预算 Y_max、resume 触发=签名距离>τ、retake=恢复子树）；④ 安全：yield 期间维持抓握冻结+接触保持响应（2612.21149 佐证）；⑤ 离线回放对比 {盲目, 冻结, SocialYield}。
- 风险：误分类/误 yield 浪费时间（R572/R574）；缓解：预算上限+成本表+回退开关；检测延迟尖峰（R573）：异步+每 N 块+小模型。

**I573 V1Mine——UniBot-V1 数据集诊断与课程化（本轮立即可做，零风险高信息量）**
- 动机：三个悬而未决的数据问题决定下游三个组件的设计：① 步级难度分布（训练权重、SimPolish 目标）；② 原生反事实对可得性 ρ_pair（I561 配对策略）；③ lower_body[15]/pivot[7] 语义（I562/I563 前提）。官方 32000 vs 实测 33276 的差值也要解释。
- 差异：与「用数据训练」的视角不同，本项把数据集当**考古现场**：episode 元数据勘探（是否有 variant/perturbation 字段）、变体覆盖矩阵、pivot 协变量回归、步级统计——产出的是「数据知情报告」而非模型。
- 可行性：datasets-server /rows 分页抽样 + 本地 parquet 抽 20 eps/任务；CPU 数时级。
- 步骤：① episode 元数据字段勘探（/rows 首末页）；② 变体覆盖矩阵 M[task, skill, variant]；③ 反事实对检测（同任务内 episode 对的场景描述/物体集/初始位姿比较）；④ 步级难度统计（评分卡步骤边界 vs 时长/速度分布）；⑤ pivot 语义回归（见 I563 前移）；⑥ 报告→更新 I561 采样权重与 I562/I563 结论。
- 风险：子集无变体字段→ρ_pair=0→I561 全靠增强（R575）；诚实记录，不影响主线。

**I561 SkillBank（修正）**：任务级样本均衡→按**技能级**统计片段数（V1Mine 实测 λ_κ）；反事实对优先原生采样、不足再增强；其余同 U56。
**I562 WaistChain（升级）**：第①步从「猜语义」变为「对齐检验」：lower_body[12:15]≈waist_state_joint 相关性；腰链标定=用 (ee_pose_gripper_base, ee_pose_gripper_torso, waist_state_joint) 三元组直接 SE(3) 回归 T_base_torso(q_w)——不猜 DH，一天内可出结论。
**I563 PivotProbe（前移）**：阶段 A（离线考古，本轮新增）：从 ≥20 eps/任务 抽 action.pivot 与协变量 {base_command, waist_action_joint, action_torso, lower_body, state_torso, ee_pose_torso} 做滞后互相关+回归，输出语义判定表（H1/H2/H3/H0）+ 数据分布包络（δ_max/δ̇_max 初值）；阶段 B（真机确认，缩减版探针 ≤|P|(1+W) 块）：仅在数据结论模糊或需要动态响应（建立时间 τ_s）时执行。产出直接喂 G3 门。

## 创新点清单总状态（持续迭代；迭代优先于推倒）

| ID | 名称 | 状态 | 来源轮 |
|---|---|---|---|
| I551/I554 | ScoreTree / CheckTree | **被 I571 形式化统一**（遗产归位） | U55→U57 |
| I552 | PoseLedger 位姿账本 | 保留（+I562 腰链升级） | U55 |
| I553 | AnchorChunk 位姿锚定动作块 | 保留（+I561 条件端） | U55 |
| I555 | PhaseMine 阶段锚点挖掘 | 保留（并入 I561） | U55 |
| I556 | ChunkGuard | 工程基线=I571 的 Timeout/Retry decorator | U55→U57 归位 |
| I561 | SkillBank 技能库+线索解耦检索 | 保留+修正（步级难度/原生对先行） | U56 |
| I562 | WaistChain 腰部感知链 | 保留+升级（离线对齐检验+SE(3) 标定） | U56 |
| I563 | PivotProbe 全身通道语义考古 | 保留+前移（离线考古先行，真机缩减为确认） | U56 |
| I564 | WBRecovery 全身恢复动作 | 保留（宿主=I571 恢复子树） | U56 |
| I565 | PassCache 通过态缓存 | 保留（黑板化+供 I572 resume） | U56 |
| I566 | SimPolish 仿真精修 | 保留（附录级） | U56 |
| I567 | RoadGate 门控路线图 | 保留+迭代 v2 | U56 |
| I571 | **ScoreBT 反应式行为树运行时** | **新增·本轮主深化** | U57 |
| I572 | **SocialYield 干预三响应** | **新增·本轮新押注** | U57 |
| I573 | **V1Mine 数据集诊断** | **新增·立即可做（零风险）** | U57 |
| I54x 附录 | 冻结 | U54/U55 |

## 本轮一句话押注

押注「**ScoreBT（I571）作为统一运行时骨架 + SocialYield（I572）把人为干扰从纯噪声升级为可回收的步骤分**」——行为树是把已有全部资产（树/账本/缓存/恢复库）接入标准反应式语义的零新数据整合，下行风险近乎零；而「让/续/重」三响应是全部候选创新中唯一主动经营「人为干扰」这一官方泛化场景的，与 V1Mine（I573）立即兑现的离线考古结论共同构成本轮最具确定性的增量。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 57. ScoreBT-BY：反应式行为树运行时 × 干预三响应 × 数据集离线语义考古 · ScoreBT 评分卡编译行为树 · SocialYield 让/续/重 · V1Mine 数据诊断 · PivotSemantic 离线考古 · WaistChain 升级 · SkillBank 修正 · PassCache 黑板化 · RoadGate v2

**动机**：U56 留下三个「未闭合」：① 树状组件（ScoreTree/CheckTree/恢复调度/超时）语义 ad-hoc、彼此嵌合靠约定；② 人为干扰只有被动检测（PassCache/漂移），没有主动响应；③ pivot[7] 与 lower_body[15] 的语义只能靠真机盲探。本轮三灵感词恰好逐一对上：**行为树**给①标准答案（Sequence/Selector/Parallel/Decorator + tick + 黑板，确定性编译自官方评分卡）；**社会影响**给②答案（把人当可建模智能体，让/续/重三响应）；**UniBot-V1** 给③钥匙——实测数据集 parquet 记录了完整全身动作（`action.pivot[7]` 与 `action.base_command[4]`、`action.waist_action_joint[3]`、`action.action_torso[6]`、`action.lower_body[15]` 同框，ee pose 有 base/torso 双参考系），**pivot 语义与腰链标定可完全离线先行**。检索同时确认：32 子集合计 33,276 eps（官方口径 32000）且任务级均衡（970–1533/任务），U56「Hard 任务样本少」假设降级为「步级难度分布未知」；arXiv「UniBot」零命中、榜单/runs 仍遮罩——头部方案做法无从考证，但结构化运行时与干预响应方向在文献中同样未被占领（CABTO 2603.16809 只做 BT grounding，SharedKV-BT 2610.07327 只做 agent 决策，均未进入真机操作评分语境）。

**符号继承**：U55 定义 169–177 与 U56 定义 178–183 全部沿用（块时钟 $t_k$、评分卡 $J_\tau$、位姿信念 $\mathcal B_t$、抓握冻结 $T_E^O$、三值判定 $\mathrm{Verdict}_\varphi$、技能库 $\mathcal S$、线索信号 $c_t$、腰部链 $\mathcal K_{WB}(q)$、探针集 $\mathcal P$、签名 $\sigma_j$、门 $G$）。U57 新增：行为树 $\mathcal T_{BT}$、黑板 $\mathbb{BB}$、节点状态 $\mathrm{St}\in\{\mathrm{RUN},\mathrm{SUC},\mathrm{FAIL}\}$、干预事件 $y_t$、响应算子 $\pi_{soc}$、覆盖矩阵 $M$、反事实对可得性 $\rho_{pair}$。

### 一、本轮检索事实 → 设计决定（全部检索于 2026-12-17）

| 事实（来源） | 对设计的直接约束 | 对应组件 |
|---|---|---|
| 数据集 parquet 全列（`https://datasets-server.huggingface.co/info?dataset=unitreerobotics/G1_Dex1_HangCup`）含 `action.pivot[7]`、`action.base_command[4]`、`action.waist_action_joint[3]`、`action.action_torso[6]`、`action.lower_body[15]`、双参考系 ee pose、`state.waist_state_joint[3]` | pivot 语义=离线回归可判定（H0–H3）；`lower_body[12:15]≈waist_state_joint` 可直接对齐检验；$T^{base}_{torso}(q_w)$ 可 SE(3) 回归标定，不必猜 DH | I573/I562/I563 |
| 32 子集合计 33,276 eps，每任务 970–1533（HF Collections API 实测）；时长跨任务差 3.4×（HangCup ≈6.2s/ep vs ArrangePlates ≈21.3s/ep） | 任务级样本均衡假设成立 → I561 杠杆叙事改为技能级实测；步级难度分布=V1Mine 核心产出 | I573/I561 |
| 官方页 32000 eps / 169 h（`https://unibot.unitree.com/challenges.html`） | 与 API 实测差 ~4%：疑含变体/清洗差额，V1Mine 勘探 episode 元数据字段 | I573 |
| 榜单/runs 仍 Coming Soon；runs 页承诺完整评测视频+按用户/模型/任务过滤（`/runs.html`） | 头部方案行为学分析暂不可行（榜首<30% 仅按简报采信）；runs 上线列为监控项 | 研究纪律/情报 |
| GitHub 仅 2 commits（07-10/08-21 v2）、0 issues；README 接口与 U56 一致 | 接口零漂移；无参与者 Q&A；探针/部署设计不变 | I563/部署 |
| 规则=Feishu 文档 JS 渲染不可读（zh/en 链接在 challenges 页） | 时间限制/泛化场景定义未核实（情报缺口 I-1）→ SocialYield 的 yield 预算参数化 | I572 |
| SharedKV-BT（2610.07327）：共享前缀 KV + 节点局部决策低延迟 | BT 状态以 append-only 前缀注入策略上下文，每 tick 增量 O(1) token | I571 |
| CABTO（2603.16809）：BT 用于操作的瓶颈在 grounding | grounding=学习式三值谓词+块级动作策略（沿用 U55/U56），BT 结构不由 LLM 发明 | I571 |
| Task-State Energy Fields（2612.21149）：接触保持的反应式安全响应 | yield 期间「抓握冻结+接触保持」的合法性佐证 | I572 |
| Test-Time Steering 进度排序（2612.23627）；Knowing Is Not Acting（2612.26909） | 进度模型可作为谓词的替代验证器（雷达）；堆感知特征≠控制提升——感知侧克制 | I571/纪律 |
| arXiv「UniBot」零命中；BT+干预响应组合文献零命中 | 差异化空间未被占领；但也不能引用任何「头部做法」 | 纪律 |

### 二、U56 → U57 架构增量与依赖

```
                    ┌────────────────────────── I571 ScoreBT（统一运行时）──────────────────────────┐
                    │  Sequence(步骤序) → 每步 Selector[ 主子树(ChunkAction+条件) , 恢复子树库 ,      │
                    │  hold-and-reobserve(Timeout) ]；Parallel 分支：干预监控（I572）；黑板 BB       │
                    └──────────────────────────────────────────────────────────────────────────────┘
感知侧（零动作风险）                        动作侧（门控）                        数据侧（本轮立即可做）
I562 WaistChain(离线对齐检验) ──> PoseLedger ──> AnchorChunk <== 条件端 == I561 SkillBank(修正)
   │  │                              ▲            （解耦检索+反事实对：原生优先）
   │  └─ 基座漂移证据 ──> CheckTree→(并入 ScoreBT 条件节点+黑板) <== PassCache(黑板化)
I573 V1Mine ──> 覆盖矩阵/ρ_pair/步级难度 ──> I561 权重 & I562/I563 结论          I572 SocialYield ──> BT Parallel 分支
I563 PivotSemantic（离线考古）──> 语义判定+包络 ──(G3 门)──> I564 WBRecovery（=恢复子树库选项）
```

依赖规则：I573 零依赖、立即做（CPU）；I571 依赖评分卡+三值谓词（已有）；I572 依赖黑板+PassCache+异步监控（全部已有或轻量）；I564 只随 I563 结论走。

### 三、形式化定义（U57 定义 184–188，继承 169–183）

**定义 184（ScoreBT）**：行为树 $\mathcal T_{BT}=(N,E,\theta)$ 由评分卡 $J_\tau$ 确定性编译：编译器 $\mathrm{compile}(J_\tau)\to\mathcal T_{BT}$（每任务一棵，32 棵共享子树库）。节点类型：$\mathrm{Seq}$（步骤序）、$\mathrm{Sel}$（fallback 优先序固定）、$\mathrm{Par}_m$（$m$-of-$n$，用于干预监控+主执行并行）、$\mathrm{Cond}_\varphi$（三值条件：pass→SUC，fail→FAIL，**unknown→触发黑板重验标记并按 FAIL 处理**）、$\mathrm{Act}(\kappa,T_a)$（块级动作策略，块内自主）、$\mathrm{Dec}$（Retry$\le r_{max}$、Timeout、Budget）。tick 语义每块边界执行一次，返回 $\mathrm{St}\in\{\mathrm{RUN},\mathrm{SUC},\mathrm{FAIL}\}$；活跃节点路径 $p_t^{BT}$ 与黑板摘要注入策略条件（$\le 4$ token）。

**定义 185（黑板）**：$\mathbb{BB}=\{(\text{锚点假设}\ a_t,\ \text{签名}\ \{\sigma_j\},\ \text{线索}\ c_t,\ \text{干预}\ y_t,\ \text{恢复计数}\ r_{\tau,j},\ \text{位姿信念摘要}\ \mathcal B_t^{sum}\}$；写权限=当前活跃路径，读权限=全局。CertV12-SBT 账本每块记录 $(A,\mathrm{verdicts},c_t,\text{检索命中},p_t^{BT},y_t)$（CertV11-PACT 增 2 字段）。

**定义 186（干预监控与三响应）**：异步监控每 $N=5$ 块计算人态特征 $h_t=(\text{手 ROI 占用},\ \text{运动能量}\ E_t,\ \text{接近率})$；分类器 $\hat y_t\in\{\text{undo},\text{move},\text{occlude},\text{approach},\text{withdraw},\text{none}\}$。响应算子
$$\pi_{soc}:(\mathbb{BB},\hat y_t)\to\begin{cases}\textbf{让 yield}(\tau) & \text{抓握冻结+接触保持，等 } E_t<\epsilon\ \text{或超时}\\\textbf{续 resume} & \text{签名 } d_j>\tau\ \text{定位受影响谓词}\to\text{重验子树（不重置树）}\\\textbf{重 retake} & \text{恢复子树重执行该步骤}\\\textbf{continue} & \hat y=\text{none/withdraw}\end{cases}$$
预算：每任务 yield 总时长 $\le Y_{max}$（参数化，适应 I-1 缺口的时间限制未知性）；每步恢复 $\le r_{max}$。安全：yield 期间维持 $T_E^O$ 冻结与接触保持响应集合（依据 arXiv 2612.21149）。

**定义 187（V1Mine 产出物）**：覆盖矩阵 $M[\tau,\kappa,v]$（任务×技能×变体 episode 计数）、反事实对可得性 $\rho_{pair}(\kappa)=|\text{原生 } P_{obj}\cup P_{spa}|/\text{需求}$、步级难度谱 $D_\kappa$（步骤边界处的时长/速度/失败代理统计）、lower_body 对齐指标、pivot 语义判定表。训练采样权重 $w_\kappa\propto f(D_\kappa,\lambda_\kappa)$（f 显式、可审计）。

**定义 188（终止性与可回退性）**：若 (i) 每步主子树在条件全 pass 时以概率 $p>0$ 于 $r_{max}$ 次内完成，(ii) $\mathrm{Sel}$ 末位=hold-and-reobserve 且带 Timeout，(iii) yield 预算 $Y_{max}$、恢复预算 $r_{max}$ 有限，则每步以概率 1 于有限块数内进入 {SUC, 安全保持}；全局回退开关 = 逐层关闭 {SocialYield → WB 恢复 → 检索条件 → 退至 L1/L0 ladder 配置}。

### 四、正确性论证（命题 57–60）

**命题 57（ScoreBT 无活锁与进度保证）**：在 Def 188 条件 (i)–(iii) 下，任一步骤子树的执行序列中，$\mathrm{Sel}$ 每轮尝试要么消耗一次有限预算（恢复计数+1）、要么进入末位 hold-and-reobserve；预算耗尽后树停在安全保持态。由 $r_{max},Y_{max}$ 有限与 (i) 的几何分布，步骤在有限块数内 SUC 的概率为 $1-(1-p)^{r_{max}}>0$ 且失败路径终止于安全态——无活锁，且失败是显式的（账本可归因到节点）。∎

**命题 58（块边界反应性与策略分布不变性）**：干预处理仅在块尾 tick 生效，则任意两块之间 $\mathrm{get\_action}$ 的输入分布与无 ScoreBT 运行时相同（策略仅额外看到 $\le 4$ 个黑板/节点 token，不改变观测与动作分布的支撑）；反应延迟 $\le T_a$ 块 $+1$ tick。代价：块内 $T_a$ 窗口的迟钝由 ChunkGuard 包络兜底（U55 遗产）。∎（设计论证；实验 4 消融验证）

**命题 59（三响应的期望收益，决策论证）**：设干预到达为速率 $\lambda$ 的过程、单次干预若被无视的期望浪费 $W_0$（已做工作×被撤销比例）、误报率 $\alpha$、误检率 $\beta$、单次 yield 成本 $\tau_y$、resume 节省 $S_r\approx$ 被撤销步骤的重复成本。响应策略优于盲目当且仅当 $\lambda[(1-\alpha)S_r+\beta W_0] > \alpha\tau_y$；所有参数由回放集实测（实验 3），不假设取值。与命题 54 同类：经验支持的决策论证而非定理。∎

**命题 60（BT 条件注入的延迟界）**：黑板 token 以 append-only 共享前缀注入（SharedKV-BT 路线，arXiv 2610.07327），每 tick 新增 token 数 $\le 4$ 且历史前缀 KV 可复用，故热路径增量与 U56 相同量级（毫秒级），p95 预算不因 I571/I572 改变（I572 监控异步、每 $N$ 块）。∎

### 五、算法伪代码

```python
# ---------- I571: 评分卡 -> ScoreBT 编译器 ----------
def compile_scorebt(card):                     # card = tasks_v2/*/info.json
    root = Seq([Selector([
              Seq([Cond3V(phi) for phi in step.pre] + [Act(step.skill, T_a)] + 
                  [Cond3V(phi) for phi in step.post]),
              recovery_subtree(step, library=[retry_with_new_anchor, reobserve,
                                              I564_reposition, brace, retake]),   # I564 归宿
              hold_and_reobserve(timeout=Timeout(step))                            # 末位安全保持
           ]) for step in card.steps])
    root = Par(m=1, n=2, children=[root, social_monitor()])                       # I572 分支
    return root

class Cond3V:                                    # 三值条件：unknown -> 黑板重验标记
    def tick(self, bb):
        v = self.verifier(bb.pose, bb.obs)       # pass / fail / unknown
        if v == 'unknown': bb.mark_revalidate(self.phi)
        return {'pass': SUC, 'fail': FAIL, 'unknown': FAIL}[v]

# ---------- U57 运行时 tick（替换 U56_PACT_WB_tick 的调度部分） ----------
def U57_SBT_tick(obs, ctx):
    x = ctx.adapter.map_obs(obs)
    ctx.pose.update_chain_wb(x.lower_body, ctx.calib_wb)         # I562（G2 判定后）
    if ctx.pose.base_drift(x): ctx.bb.inject_perturbation()
    if ctx.tick_idx % ctx.N_monitor == 0:                        # I572: 异步、每 N 块
        ctx.bb.submit_async(human_features(x.images))            # 不阻塞热路径
    ctx.bb.tree_tick()                                           # BT re-tick（块尾生效）
    if ctx.bb.yt in {undo, move, occlude, approach}:
        act = ctx.soc_respond(ctx.bb)                            # yield / resume / retake
        if act is not None: return ctx.adapter.to_action(act)    # 响应块（冻结/等待）
    verdicts = ctx.bb.consume_revalidate()                       # PassCache 黑板化
    opt = ctx.bb.active_option();  c = ctx.bb.cue_signal(opt)    # I561 线索信号
    ex = ctx.bank.retrieve(x, opt.skill, c, k=2)
    A = ctx.policy.generate_chunk(x, opt.skill, ctx.bb.node_tokens(), ctx.pose.residual(opt),
                                  exemplar_tokens=ex, prev_tail=ctx.prev_tail, T_a=ctx.T_a)
    A = ctx.guard.clip_envelope(A, x, opt)
    A.pivot = ctx.pivot_policy(x, opt, verdicts)                 # I563 结论驱动（默认显式）
    ctx.prev_tail, ctx.ledger.append(A, verdicts, c, ex, ctx.bb.node_path, ctx.bb.yt)  # CertV12-SBT
    return ctx.adapter.to_action_dict(A, token=ctx.token, control_space=ctx.control_space)

# ---------- I573/I562/I563: 离线考古（本轮新增核心，全 CPU、零风险） ----------
def offline_archaeology(dataset, n_eps=20):
    rep = {}
    eps = sample_episodes(dataset, n_eps, stratify='task')
    # (1) lower_body 语义：假设 A 检验
    rep['lb_waist_corr'] = corr(eps.state.lower_body[:, 12:15], eps.state.waist_state_joint)
    rep['lb_legs_corr']  = corr(eps.state.lower_body[:, 0:12],  cat(eps.state.left_leg,
                                                                   eps.state.right_leg))
    # (2) 腰链 SE(3) 标定：T_base_torso(q_w) 直接回归，不猜 DH
    rep['T_bt'] = fit_se3(eps.state.left_ee_pose_gripper_torso,
                          eps.state.left_ee_pose_gripper_base, q_w=eps.state.waist_state_joint)
    # (3) pivot 语义判定：滞后互相关 + 回归 -> H1/H2/H3/H0
    cov = {h: covariates(eps, h) for h in ['H1_pelvis','H2_waist','H3_step','H0_none']}
    rep['pivot_semantics'] = lagged_regression(eps.action.pivot, cov)       # R^2/滞后/方差比
    rep['pivot_envelope']  = quantiles(eps.action.pivot, [0.5, 99.5]) + rate_dist(eps.action.pivot)
    # (4) 反事实对可得性 + 变体覆盖 + 步级难度
    rep['M'], rep['rho_pair'] = coverage_matrix(dataset), counterfactual_pairs(dataset)
    rep['D'] = step_difficulty(eps, scoring_cards)
    return rep                                               # -> G1 门材料；喂 I561/I562/I563

# ---------- I572: 三响应 ----------
def soc_respond(bb):
    y = bb.yt
    if y == 'approach':  return freeze_hold(grip_locked=True, safety='contact_preserving')
    if y in {undo, occlude} and bb.any_sigma_drift(): return resume_revalidate(bb)   # 续
    if y == 'move':      return retake_step(bb) or reanchor(bb)                      # 重
    if y == 'withdraw':  bb.yt = 'none'; return None                                 # 恢复执行
    if bb.yield_spent > Y_MAX: return None                   # 预算兜底 -> 盲目模式
```

### 六、复杂度与运行时预算

| 模块 | 开销 | 说明 |
|---|---|---|
| BT tick（活跃路径） | O(路径长)，微秒级 | 每块边界一次；谓词评估沿用 U55 预算 |
| 黑板读写 | O(1) | 内存 KV；节点 token ≤4 |
| SocialYield 监控 | 每 N=5 块一次、异步 | 小模型/CPU 可行；不进 get_action 热路径 |
| 离线考古（I573） | 一次性，CPU 数时 | 20 eps/任务抽样 + /rows 分页 |
| CertV12-SBT | 每块 +2 字段（node_path, y_t） | 异步落盘 |
| 信号注入（SharedKV 式） | 每 tick ≤4 新 token | 前缀 KV 复用 |

### 七、实验设计（离线优先，真机调试其次，计分最后）

1. **离线考古报告（I573，本轮第一优先）**：lower_body 对齐相关矩阵、$T^{base}_{torso}(q_w)$ 拟合残差、pivot 语义判定表（R²/滞后/方差比 + H0–H3 置信排序）、数据分布包络（δ_max/δ̇_max 初值）、覆盖矩阵 $M$、$\rho_{pair}$、步级难度谱 $D_\kappa$。产出直接喂 I561 权重、I562 运行时配置、I563 G3 门材料。
2. **ScoreBT 编译与性质测试**：32 张卡全部编译成功；性质测试（每步可达、恢复子树完备、预算耗尽→安全保持）；golden replay 上步完成率与账本归因正确性。
3. **三响应离线对比**：干预回放集（undo/move/occlude/approach）×{盲目, 冻结, SocialYield}，指标：步骤分挽回率、浪费动作数、误 yield 率、分类器 P/R 与命题 59 参数实测。阈值校准注意不对称性：**PassCache 假阳=一次重验（便宜）→ 假阳优先；SocialYield 假阳=白等（贵）→ 独立校准**。
4. **块尾反应性消融**：{块内打断, 块尾打断} × 干预率，验证命题 58 的迟钝窗口代价。
5. **延迟回归**：异步监控 + 节点 token 注入后 p95/p50 与 U56 基线持平（命题 60）。
6. **门控运行**：RoadGate v2 执行；每门产出量化判据与 kill 记录进 CertV12-SBT。

### 八、门控路线图 RoadGate v2（相对 U56 的增量加粗）

| 周 | 门 | 增量内容 | 通过判据 | kill |
|---|---|---|---|---|
| W1 | **G0** | （新增）**V1Mine 元数据勘探**（/rows 字段、变体与 32000 vs 33276 差值）；其余同 U56（接口复现/合规/数据管线/lower_body 离线解析/backbone 启动） | 勘探报告产出；example_env 全绿 | 接口无法复现 → 只保 baseline |
| W2 | **G1** | **（新增）离线考古报告评审**（语义判定表+腰链标定+步级难度）；MVS 冻结不变 | 报告结论明确（H 假设族或包络可用） | 报告无结论 → I563 全部回归真机探针（缩减协议） |
| W3 | **G2** | **（新增）ScoreBT v0 编译验收**（32/32 + 性质测试）；PivotProbe 真机确认（若考古结论模糊才执行）；其余同 U56（全任务树/PoseLedger/SkillBank v0/延迟预算） | 编译与性质测试全绿；p95 合规 | 编译无法收敛 → 回退 U56 树结构（I551/I554 原案） |
| W4 | **G3** | **（新增）三响应离线验收**（实验 3：挽回率为正且误 yield 可控）；消融实验 3/4/5 同 U56 | SocialYield ≥ 盲目基线（挽回率−浪费成本>0） | 无收益 → SocialYield 关闭（回退=盲目模式），其余照常 |
| W5 | **G4** | 真机调试：扰动压力测试 + **yield 灰度** + WB 灰度判定；SimPolish go/no-go | 灰度无不稳事件 | 真机不可用 → 结论带不确定度标注 |
| W6 | **G5** | 提交冻结：N 端口、CertV12-SBT 全量、§6 指标 | run_client N 端口全绿 | — |
| W7–8 | 迭代 | 最差 5 任务迭代（步级难度谱 $D_\kappa$ 指导优先级） | 步骤分单调改进 | 任何回退 → ladder L0–L4 逐级 |

资源预算不变项：主干训练数十 GPU·天、PhaseMine/检索器数 GPU·天；本轮新增全部为 CPU 级（考古+编译+性质测试），**本轮零新增算力需求**。

### 九、风险登记 R571–R575（继承 U56 R551–R558）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R571 评分卡→BT 编译错误/过度刚性 | 步骤漏检/恢复失效 | 中 | 性质测试+golden replay+人工抽查 3 任务；块内策略自主保留；kill=回退 U56 树结构 |
| R572 误 yield 浪费时间（限时不明，I-1） | 步骤分/超时 | 中 | $Y_{max}$ 预算+独立校准（假阳代价高）+全局开关 |
| R573 人检测模型延迟/显存尖峰 | §6 延迟信誉 | 中 | 异步+每 N 块+小模型；不进热路径 |
| R574 干预分类错误→错误响应 | 恶化而非挽回 | 中 | 成本敏感响应表；退路=continue；回放集 P/R 先行 |
| R575 数据集无变体字段→ρ_pair≈0 | I561 反事实对全靠增强 | 中 | 诚实记录；增强构造（U56 方案）照常执行；I561 不被阻塞 |

**风险累计链**：U47→…→U55（R550 位姿假确定仍为最大单点风险）→ U56（R551–R558）→ **U57（R571–R575 为增量；I562/I563 的离线前移把 R551/R552 的概率显著压低——语义判定从「真机盲探」变为「数据先行+真机确认」）**。

**与最相关工作的差异定位（本轮新增）**：
- **vs CABTO（2603.16809）/ BTGenBot-2**：它们解决 BT 的生成/接地面（LLM 产 BT、补 grounding 模型）；U57 的 BT 由官方评分卡**确定性编译**，grounding 用学习式三值谓词（U55/U56 遗产），结构可审计且与步骤分同构——BT 不是被发明的，是从计分规则里编译出来的。
- **vs SharedKV-BT（2610.07327）**：它服务 LLM agent 的决策评分；U57 借其共享前缀 KV 机制把 BT 节点路径注入真机 VLA 的策略条件，是机制复用而非任务复用。
- **vs CAPE-VLA（2612.21666）/ 扰动增广路线**：训练侧鲁棒化与部署侧响应策略正交可叠加；U57 专注部署侧，且针对「人」这一特定扰动源而非一般扰动。
- **vs Test-Time Steering（2612.23627）**：进度排序模型是候选动作级的验证器；U57 的三值谓词是步骤级验证器，粒度不同，可组合（进度模型列为谓词替代实现，进雷达）。
- **vs HRI 中断/让步文献**：U57 把「让步」与**步骤分可恢复结构**（三值 verdict + 黑板 + 恢复子树）绑定，「续（resume-from-state）」由 PassCache 签名定位受影响谓词——这是 HRI 行为与评分结构的新组合，文献零命中。

**一句话押注**：押注「**ScoreBT 统一运行时 + SocialYield 三响应 + 离线考古先行**」——本轮新增全部是 CPU 级、零计分风险、互为前提的整合：行为树把已有资产接入标准反应式语义（近乎零下行），离线考古把 I562/I563 两个「必须探测的未知」变成数据可答的题，SocialYield 则是唯一主动经营「人为干扰」泛化场景的创新面，三者共用黑板与三值判定，边际成本最低、组合差异化最大。
<!-- ARTIFACT:END -->
