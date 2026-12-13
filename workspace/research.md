# 玄 · UniBot 参赛创新点 · 跨轮研究状态

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入整体覆盖对应区块。
> 历史轮次正文（U1-U5 的标记外旧版区）已归档清除；当前有效内容以下方 IDEA / ARTIFACT 区块为准。

<!-- ARTIFACT:START -->
# 产物区 · PROGRESS-UNIBOT v17 · LITESAFE+M+J+RV+TV+D+P+CA+SE+6B+R（创新点清单 v8）

> 本产物区继承实际文件中的 U16（LITESAFE+M+J+RV+TV+D+P），不是退回用户消息片段所示的 U15。新增 I29 CFFA（竞品证据矩阵 + 失败图谱）、I30 SERA（结构化阶段检索增强）、I31 SP6B（对称感知 6D 位姿信念）、I32 RPP（检索原型 × 模型规划闭环）；升级 I6/I10/I15/I25/I26/I27/I28，规格契约 18→23 条。U15/U16 的动力学白化、触觉前端、安全层、组合技能、MBTO、共形守门与跨本体目标全部保留。所有网页事实检索于 **2026-12-13**，来源见 §8。

---

## 0. 方案概览

一句话：**同一套轻量 VLA 策略仍是唯一策略网络；I29 用可复核竞品证据和闭环失败图谱决定“该检索什么”，I30 从官方 33,276 个 episode 中检索阶段级成功/失败/恢复卡片而非原始整条轨迹，I31 把评测端缺失深度/CAD 与对称物多解问题显式化成可校准的 6D 位姿信念，I32 将学生提案、检索原型与几何种子统一交给 U16 MBTO 按物理代价筛选；ACOG 仍独立判断不确定性，JSG/I9/V-Reflex 仍是最终安全裁决——从“单模型凭权重硬扛 32×5 泛化”升级为“单模型 + 只读经验索引 + 稳健目标信念 + 物理规划”的闭环。**

```
评测器 N 台 Unitree G1 → 8765..8765+N-1 → A-BUS（I16/I18；SpecContract 23 条；端口命名空间隔离）
  ├─ 感知与表征 I5/I13'/I14/I17/I20/I21/I22（继承）
  ├─ SP6B I31：对象检测/分割 + 对称商空间位姿信念 b(T)，2–5 Hz，低置信自动扩宽
  ├─ SERA I30：全局只读 ANN 阶段卡片索引 → top-K 卡片 → 小型 cross-attention adapter
  ├─ VLA 学生 I1/I10/I15：唯一动作策略，0.45B INT8，≤5 Hz，输出关节路标块
  ├─ CSL I26：语言 → 技能序列；阶段卡片仅给先验，白名单技能库不变
  ├─ RPP I32：Q_student + Q_retrieved + Q_geom → I25 MBTO → 物理可行且鲁棒代价最小者
  ├─ ACOG I27：共形集 + OOD，独立于检索相似度；异常时保守/降级
  ├─ JSG I12 + I9 + I19/I23 + 动力学前端 I20/I21/I24：硬安全、接触兜底、力∧冲量双界
  ├─ 跟踪器 I2' + 动作沙盒 I3：30–50 Hz、TTL、过期块拒收、τ_cmd
  └─ 端口隔离：全局权重/索引只读；每端口 session 私有 history/阶段/恢复记忆
训练侧：I29 失败图谱 → I30 阶段卡片/索引/ranker → I31 位姿信念头 → I25/I26/I27/I28 接线
        → I10 规划即教师再蒸馏 → 闭环日志回灌卡片与失败图谱
```

### 0.1 创新点状态表

| 条目 | 名称 | 对应灵感词 | 状态 |
|---|---|---|---|
| I1–I5/I7–I9/I11''–I24 | U16 执行、安全、触觉、动力学与价值对齐资产 | — | 继承 |
| I6 | 数据配方（+阶段卡片 + hard negatives + 失败标签） | 竞品分析 × 检索 | 继承+追加 |
| I10 | 教师-学生自蒸馏（+检索原型/规划即教师） | 检索增强 | 继承+微升级 |
| I15 | 期限感知推理服务（+异步检索/位姿缓存） | 接口工程 | 继承+微升级 |
| I16/I18 | A-BUS + SpecContract（18→23 条） | 竞品分析 × 原型验证 | 继承+追加 |
| I25 | MBTO（+RPP 候选 + 鲁棒位姿代价） | 检索 × 规划 | 继承+升级 |
| I26 | CSL（+阶段卡片先验，仍用单策略） | 检索增强 | 继承+升级 |
| I27 | ACOG（+检索新颖度只作 OOD 特征，不作置信度） | 检索增强 | 继承+升级 |
| I28 | TSIG（+对称感知 6D 目标信念） | 6D 位姿 | 继承+升级 |
| **I29** | **CFFA 竞品证据矩阵 + 闭环失败图谱** | **竞品分析** | **新增 ★** |
| **I30** | **SERA 结构化阶段检索增强** | **检索增强生成** | **新增 ★ 主押注** |
| **I31** | **SP6B 对称感知 6D 位姿信念** | **6D 位姿估计** | **新增 ★ 主押注** |
| **I32** | **RPP 检索原型 × 模型规划闭环** | **检索增强 × 路径规划** | **新增 ★** |

---

## 1. 创新点详细设计

### I29 CFFA：竞品证据矩阵 + 闭环失败图谱

**动机**：占位榜不能代表真实头部；不同论文的 LIBERO、GM-100、RoboTwin 分数也不能直接外推到 UniBot。没有统一失败语言，检索库只会收集“成功轨迹”，既不知道为何失败，也无法决定何时应恢复而非重试。

**与现有方案差异**：U16 已有组合技能、零样本门控与契约监控，但没有竞品证据账本，也没有闭环失败—恢复资产。本项把竞品分析变成可复现的研发基础设施，而非榜单摘抄；借鉴 RoboFailAtlas 的失败分类与失败引导数据思想，但失败类别按 UniBot 的 4 路 RGB、双臂、G1/Dex1 接触任务重新定义。[S20]

**【形式化】**
- 证据项 `e=(method,input,action,data,latency,failures,transfer_conditions,source_url,retrieved_at,evidence_level)`；`evidence_level∈{official_reality,official_candidate,peer_reviewed,preprint,teaser_placeholder}`。
- 失败原子 `F={pose_ambiguous,wrong_object,grasp_miss,contact_slip,bimanual_desync,skill_order_wrong,plan_infeasible,timeout,jitter,api_reject}`；一条 episode 可有多标签 `y_f∈{0,1}^{|F|}`。
- 恢复资产 `r=(failure_atom,pre_state,action_prototype,post_state,validity)`；恢复片段必须来自同一原始 episode 或有明确拼接证据，禁止跨场景“拍脑袋拼接”。
- 竞品适配评分 `A(m)=Σ_k w_k·feasible(m,k)`，其中 `k∈{输入可用,本体适配,单模型合规,时延,数据许可,证据强度}`；`w` 预注册，避免看完结果后改权重。

**技术可行性**：高。无需训练模型；依赖官方数据、公开仓库和本地闭环日志。真正成本在严谨标注与证据维护。

**所需资源**：32 个官方子集；首期 1,000–2,000 个开发 episode；2 名独立标注者 + 仲裁；一张 A100 做离线日志/轨迹提取；无额外评测接口。

**落地步骤**：
1. 建立 S01–S30 证据矩阵，强制记录“不可迁移条件”。
2. 把真实占位条目单列为 `teaser_placeholder`，不参与技术优先级投票。
3. 从 8 个难度分层任务各采 100–200 episode，双人标注 F；计算标注一致性。
4. 对每个 F 建立恢复片段或明确标记 `no_recovery_available`。
5. 用 CFFA 生成 I30 检索路由与 I32 候选生成策略；每轮只允许修改预注册参数集。

**风险**：
- 分类学可能贴合已有失败、漏掉长程逻辑错误；缓解：保留开放标签与 unknown，并在季度后冻结版本。
- 标注者偏差导致“伪一致”；缓解：双标 + 仲裁 + 留出人工审计集。
- 把相似基准成绩外推；缓解：来源表中的适用边界是必填字段，缺失即不进入决策。

**复杂度**：离线标注与提取；在线仅查 `failure→router` 小表，<0.01 ms。

---

### I30 SERA：结构化阶段检索增强

**动机**：官方数据已有 33,276 episodes，但单体行为克隆容易把位置、背景、物体外观与动作绑定。通用文本 RAG 又与连续控制接口不匹配。外部证据同时表明两边：AWARE 报告 training-free 检索/注入在 LIBERO-Long +7.6pp、真机 +4–8pp、每步约 +2.6 ms；负面研究则证明 random retrieval 也有 26.0%，三类检索表示 on-policy 差异不显著，offline exact-task 87.2% 而 on-policy 51.8%。[S16][S17]

**与现有方案差异**：U16 的学生只接收当前观测；I30 增加**阶段级结构化 demonstration card**，但不把检索片段当动作真值。卡片同时给学生轻量适配器和 MBTO 热启动，最终由物理可行性与闭环结果裁决；不检索整条旧轨迹，不引入 per-task 模型，不把相似度当成功率。

**【形式化：卡片与检索】**
- 阶段卡片 `c=(task_id,stage_id,ℓ_emb,v_emb,Δstate,contact_sig,b_pose,a_proto,outcome,failure_tags,source_episode)`。
- 当前查询 `q=(ℓ_emb,v_t,q_t,Δq_t,r̃_t,e_terr,z_acog)`。
- 检索分 `s(c|q)=w_ℓ s_ℓ+w_v s_v+w_q s_q+w_c s_c+w_b s_b-w_f·risk(c)`；只允许同任务同阶段族进入主检索，跨任务卡片仅供 I26 的通用技能模板。
- 硬负样本：同任务/同阶段但不同物体、背景、接触或失败原子的卡片。
- 学生条件化：`a_student=π_θ(x; Adapter(q,C_K))`；adapter 为小型 cross-attention，约 5–20M 参数。
- 原型计划：`Q_retrieved={A(a_proto^1),...,A(a_proto^K)}`，由 I32 统一优化。
- 阶段边界：结合官方评分点顺序、动作变化点、接触事件与语言子目标；输出 stage posterior `p(s_t|I_{1:t})`。

**技术可行性**：中高。ANN 与 adapter 成熟；真正难点是阶段边界、hard negative 和 on-policy 泛化。无需新传感器，不改评测 API。

**所需资源**：
- 全量 0.81 TB 原始数据，建议先抽帧/视频解码后建库；预计 20–50 万阶段卡片。
- 离线：1×A6000/A100 48–80G；ANN 索引 CPU RAM 32–64G；若用 IVF-PQ 可压到约 5–15GB，以实测为准。
- 在线：1×A6000 48G 或 2×4090；每端口只读共享索引与冻结权重，session 状态另存。
- 不需要外部检索 API，不产生网络不确定性。

**落地步骤**：
1. 建 episode/frame/action 严格对齐器与显式训练键→评测键 adapter。
2. 产生 20–50 万阶段卡片，先只索引短阶段（1–3 s），禁止跨整 episode 检索。
3. 建五组闭环基线：no-retrieval、random、exact-task-only、structured-stage、oracle-expert。
4. 用闭环开发集训练小型 ranker；冻结后跑泛化集，不以 NDCG 选最终版本。
5. 训练 adapter；硬负样本按 CFFA 失败原子组织。
6. 在线接 I32；超时、无匹配、低置信均走无检索回退。
7. 成功后回灌；失败则把失败原子与恢复片段写入独立 recovery bank，不污染成功原型库。

**风险**：
- **R79（本轮最大风险）**：离线检索相关性与闭环有效性脱节。缓解：强制 random/no-retrieval 基线、闭环收益为唯一晋级指标、失败原子 hard negatives、检索仅作候选。
- 索引可能跨 session 泄漏；缓解：source episode 与 split 白名单、端口 session key 隔离、每端口 checksum。
- 阶段切分误差导致检索错阶段；缓解：软 stage posterior、允许 abstain、卡片长度上限。
- 显存/内存与 p99；缓解：ANN IVF-PQ、预计算图像 embedding、2–5 Hz 异步刷新、硬 deadline。
- 外部索引是否合规未完全公开；缓解：实施前书面确认；默认只读、无梯度、不含可学习参数。

**复杂度**：离线重建索引；在线 ANN p99 ≤10 ms（目标，以 E38 实测为准），adapter 目标 ≤5 ms，失败时 O(1) 回退。

---

### I31 SP6B：对称感知 6D 位姿信念

**动机**：U16 I28 的 object-centric 目标需要对象位姿；直接把 VLM/检测器输出当精确 `SE(3)` 会把感知误差带进规划。杯、碗、盘、瓶等对称物还存在物理等价旋转，多解不是模型“犯错”，而是目标函数写错。更重要的是，FoundationPose、SAM-6D、FreeZe 等强 6D 方法依赖 RGB-D 与 CAD，评测接口只有 4 路 RGB且有未见物品，直接堆完整 6D pipeline 无法闭合。[S12][S13][S14]

**与现有方案差异**：不宣称 RGB-only metric 6D SOTA；I31 输出**对称商空间中的位姿信念**，把目标不确定性显式传给 U16 TSIG/MBTO。它支持“位姿不可用/宽信念”，而非强制每次给一个点。

**【形式化】**
- 对象位姿 `T_o∈SE(3)`；对称群 `G_o`（如圆柱绕轴旋转、球全对称）；可观测商空间 `T_o/G_o`。
- 原始信念 `b_o(T)∝exp[-d_vis(T)^2/2σ_v^2]·π_o(T)·exp[-d_contact(T)^2/2σ_c^2]·π_hist(T)`；`π_o` 为类别级几何先验，`π_hist` 为历史跟踪先验。
- 对称边缘化：`b_o^sym([T])=Σ_{g∈G_o} b_o(Tg)`。
- 对称等价误差 `d_sym(T,\hat T)=min_{g∈G_o} ||log(T^{-1}\hat T g)||`；几何指标用 ADD-S/ADD-S*，同时报告平移与 yaw 的可观测分量。
- 训练目标：`L=L_nll+λ_sym d_sym+λ_mv L_multiview+λ_cal L_calib`；`L_cal` 约束低置信对应高不确定。
- I28 目标升级：`g=(o,b_o^sym(T*),constraints)`。
- I25 鲁棒代价：
  `J_robust=E_{T~b_o^sym}[w_p d_pos(T)+w_r d_sym_rot(T)] + λ_r CVaR_β(d_goal)`。
- 位姿不可用时：`b_o^sym←q_gen(G_o)`，用类别/对称商空间宽先验，且 ACOG 保守度上调。

**技术可行性**：中。类别级、弱监督、可校准的相对位姿可行；完整 metric 6D 在现有输入下不可保证。训练可用已知类别 CAD 做监督增强，但评测端不依赖 CAD；未见物品走类别先验/视觉匹配/宽信念回退。

**所需资源**：
- 首期 3,000–5,000 帧人工 2D 框/关键点/对称性标签；32 任务中对称物体类别单独覆盖。
- 类别级 CAD 仅训练期使用，需逐项确认许可；无 CAD 的类别用多视角一致性、腕相机相对运动与接触事件弱监督。
- 轻量头 2–20M 参数；2–5 Hz 更新；离线 1×A6000/A100。

**落地步骤**：
1. 建对称类别表与“可观测旋转”定义；把 6D 指标改成对称等价指标。
2. 做对象检测/分割与多视角关联原型；未知类别输出 unknown，不强行回归。
3. 用少量人工标签校准 `b(T)`；低置信时扩大协方差。
4. 接入 I28，把目标从点变换改为信念集合。
5. 接入 I25，对期望代价 + CVaR 做规划；接触期仍交给 I9/V-Reflex。
6. 做 known/symmetric/unseen 三组评测和 oracle-pose 上界对照。

**风险**：
- **R80 伪精确与对称性误判**：缓解：商空间表示、unknown 状态、强制校准与 oracle gap 门。
- 无 CAD/深度导致绝对尺度或遮挡下不稳定；缓解：相对任务坐标优先，宽信念回退，不承诺绝对 metric 精度。
- 类别先验对未见物品过强；缓解：基于视觉相似度收缩先验，OOD 时增加方差。
- 人工标签偏置；缓解：双标、未知类留出、跨背景/位置审计。

**复杂度**：检测/关联按 2–5 Hz 异步；每次更新目标 <20 ms，超时沿用上一信念并增大方差；不进入 30 Hz 硬安全主环。

---

### I32 RPP：检索原型 × 模型规划闭环

**动机**：U16 I25 的热启动主要来自学生提案；遇到新物体/新布局时，学生提案可能本身就错。I30 已找到相似阶段动作原型，但直接复制会受位置、干扰物与人为变化影响。需要把“检索到的经验”当候选而不是答案，用 U15 的动力学参数与 U16 的规划器做最终裁决。

**与现有方案差异**：不新增一个大型 world model；使用已有 `π`、capsule 世界、MBTO 与安全层完成 retrieval-to-plan。首版不训练视频 world model，避免把不可核验的收益写进提交路径；可选 I32-B 只有在消融门通过后加入。

**【形式化】**
- 候选集：`C_plan={Q_student,Q_retrieved^1,…,Q_retrieved^K,Q_geom}`。
- 每个候选用 I25 优化：`Q_c*=argmin_Q J_MBTO(Q;π,capsules,b_goal)`。
- 选择：
  `Q*=argmin_{c∈C_plan} J_phys(Q_c*)`，仅当两方案物理代价差 ≤ε_tie（初始 5%）时，以更高检索先验作 tie-break；相似度不能覆盖明显更差物理方案。
- 失败恢复：检测到 `failure_atom` 后，从 recovery bank 检索 `r`，将其动作原型与当前几何种子一起送入 MBTO；仍失败则调用 I26 重排技能或 I9 接触兜底。
- 自由空间限定：MBTO 不优化未知接触力；接触段沿用 U16 R74 策略。

**技术可行性**：高。主要是复用 I25 与 I30，风险在于候选过多导致延迟和“自信地错”。

**所需资源**：复用 MBTO CPU 预算；候选 K 初始 2–4；离线只保存短阶段原型。无需额外 GPU 训练即可先做第一版。

**落地步骤**：
1. 先做 `student-only` 与 `retrieved-seed-only` 消融，再做联合候选。
2. 记录每个候选的 MBTO 代价、迭代数、失败原因，最终选择与可解释性一并入遥测。
3. 加 recovery bank；只在失败原子置信足够时启用。
4. 物理筛选超时则按学生→检索→几何的保守优先级回退，不等待全部候选。
5. 通过 E35 后才评估紧凑 world-model scorer；未通过则删，不堆栈。

**风险**：
- 检索原型把旧场景偏差带入规划；缓解：MBTO 物理重优化、短原型、几何种子并行。
- 多候选拖慢 p99；缓解：K≤4、共享线性化、候选早停、硬 deadline。
- 自由空间规划成功但接触失败；缓解：只声明自由空间指标，接触成功率单独报告。
- 失败恢复片段拼接错误；缓解：同一 episode 来源约束 + 状态相似门 + 无匹配即 abstain。

**复杂度**：单候选沿用 I25；K=4 预计 p99 ≤50 ms，目标仍满足 get_action p99 ≤150 ms，以 E38 为准。

---

## 2. 对 U16 条目的继承与升级

| U16 条目 | U17 处置 | 具体变化 |
|---|---|---|
| I1–I5/I7–I9/I11''/I13'/I14/I17/I19–I24 | 继承 | 单策略、动力学白化、触觉、安全、价值对齐不动 |
| I6 数据配方 | 继承+追加 | 阶段卡片、hard negatives、失败原子、位姿标签、按场景分组切分 |
| I10 自蒸馏 | 继承+微升级 | 检索原型与 MBTO 修复轨迹成为教师；成功标签与失败来源分离 |
| I15 推理服务 | 继承+微升级 | 图像/语言 embedding 预取；检索与位姿异步；超时分级回退 |
| I16/I18 契约 | 继承+追加 | 18→23 条：检索隔离、来源 split、位姿对称/校准、RPP 可行性 |
| I25 MBTO | 升级 | 多候选热启动；目标位姿改信念分布；鲁棒代价 |
| I26 CSL | 升级 | 阶段卡片可提示技能阶段；跨任务只检索技能模板；白名单不变 |
| I27 ACOG | 升级 | 加入检索新颖度作 OOD 特征；**不得**把相似度当成功置信度 |
| I28 TSIG | 升级 | `T*` → `b(T*)`；对称商空间；可达性与不确定度显式报告 |

### 2.1 新增规格契约

- `φ_RET_1 = □(source_episode(c)∈allowed_split(current_session))`：验证/测试 session 不得检索验证/测试原型。
- `φ_RET_2 = □(session_id(c)∉{其他活动端口})`：全局索引只能含只读原型，不得混入其他 session 轨迹。
- `φ_RET_3 = □(ranker_conf < θ_ret → abstain)`：低置信必须弃权，不得强行注入卡片。
- `φ_POSE_1 = □(d_sym≤d_max ∨ confidence<θ_pose)`：对称等价误差超限且仍高置信为违规。
- `φ_POSE_2 = □(OOD_pose→Var(b_T)≥Var_min)`：OOD 时不确定度不能反而缩小。
- `φ_RPP_1 = □(dispatch(Q*)⇒φ_PLAN_1(Q*) ∧ feasible(Q*))`：派发前物理可行。

---

## 3. 推导、算法与伪代码

### 3.1 阶段划分

阶段潜变量 `s_t`；观测 `z_t=(v_t,Δq_t,contact_t)`：

`p(s_t|z_{1:t}) ∝ p(s_t|s_{t−1}) p(z_t|s_t)`

离线用任务评分点顺序给弱标签，再用半监督 HMM/change-point 学习边界；线上 posterior 若最大概率 <0.55，则检索降权并请求 I1 学生原策略。

### 3.2 检索先验不是置信度

设相似度最高分 `s_max`。SERA 只把 `C_K` 注入为先验；ACOG 的置信仍来自独立校准集的非一致性分数 `s_cal`。这明确区分：

- `s_max`：与历史卡片像不像；
- `C_α(x)`：模型预测在覆盖意义下是否可信；
- 真机闭环结果：唯一晋级证据。

### 3.3 离线建库伪代码

```python
def build_cards(dataset, task_meta, failure_taxonomy):
    episodes = list_dataset_episodes(dataset)
    cards = []
    for episode in episodes:
        aligned = align_episode(episode, task_meta)
        stages = segment_stages(aligned, task_meta.score_steps)
        for stage in stages:
            card = summarize_stage(stage)
            card["failure_tags"] = match_failures(card, failure_taxonomy)
            card["split"] = episode.split
            cards.append(card)
    index = build_ann_index(encode_cards(cards))
    save_versioned(index, cards)
    return index
```

### 3.4 在线 `get_action` 伪代码

```python
async def get_action(obs, session):
    validate_token(obs.token)
    features = session.encoder(obs)
    cards = session.ann.search(features.query, k=4, allowed_split=session.split)
    if session.clock.should_refresh_pose():
        session.pose.update(obs, features)
    belief = session.pose.get_belief()
    student_chunk = session.student(obs, session.adapter(features, cards))
    seeds = build_candidate_seeds(student_chunk, cards, features, belief)
    planned = session.mbto.solve_with_deadline(seeds, belief, deadline_ms=45)
    guard = session.acog.check(features, session.pose.uncertainty)
    action = session.arbiter.select(student_chunk, planned, cards, guard)
    action = session.safety.sandbox(action)
    return action
```

### 3.5 reset 与多端口隔离

```python
def reset(session_id):
    session = sessions[session_id]
    session.clear_history()
    session.clear_stage_state()
    session.clear_recovery_memory()
    session.clear_pose_belief()
    return session
```

全局允许共享：冻结模型权重、编码器、只读 ANN 索引、类别先验。禁止共享：episode 历史、当前阶段、恢复动作、上一动作块、位姿后验、失败日志。

---

## 4. 数据、模型与训练配方

### 4.1 官方数据索引

| 项目 | 核实值 | 来源/处理 |
|---|---|---|
| 官方入口 | Collection `unitreerobotics/unibot-v1-challenge-dataset` | [S08]；单 dataset ID 不是官方入口 |
| 子集 | 32 个 `G1_Dex1_*` | [S08][S09] |
| Episodes | 33,276 | 本轮逐 `meta/info.json` 求和 |
| Frames | 18,282,246 | 本轮逐子集求和 |
| 时长 | 约 169.3 h @30fps | 本轮计算；官网宣传约 169 h [S02] |
| 格式 | LeRobot v3.0，4 路视频，Apache-2.0 | [S08] |
| Validation | 官方未见独立 validation split | 本轮建立 episode/scene/background 分组切分 |

评测观测键 `cam_left_high/cam_right_high/cam_left_wrist/cam_right_wrist` 与训练数据 `head_stereo_left/head_stereo_right/wrist_left/wrist_right` 不同，且分辨率方向存在差异；必须通过显式 `train_to_eval_obs_adapter` 处理。[S07][S08]

### 4.2 切分协议

- **随机 episode split** 只用于 sanity check，不作为主结论。
- **scene-group split**：同一连续录制场景的 episode 同组，避免相邻帧泄漏。
- **object-instance split**：同类不同实例按实例簇分组，覆盖未见物品。
- **background split**：桌面/背景组合按组分开。
- **human-interference split**：人为干预时刻附近窗口按组分开。
- 所有归一化、位姿先验、ranker 训练只使用 train split；validation/test 不进入 ANN 原型库。

### 4.3 模型架构

- **唯一动作策略**：U16 的 0.45B INT8 轻量 VLA 学生；冻结主干，训练 5–20M adapter。
- **检索编码器**：复用学生视觉/语言 embedding 或蒸馏到更小 encoder；不额外调用外部大模型 API。
- **位姿头**：轻量检测/关联 + `b(T)` 校准模块；未知类别输出 unknown。
- **规划器**：U16 I25 MBTO；检索原型只增加候选种子。
- **首版不做大型 world model**：只有 E35 证明候选排序有增益，才评估紧凑未来预测器作 tie-break scorer。

### 4.4 训练顺序

1. 先训/校准 stage posterior 与 pose belief；
2. 建卡片索引，冻结；
3. 用 no/random/structured 三组闭环日志训 ranker，不开 adapter；
4. 冻结 ranker 后训 adapter；
5. 用 MBTO 修复轨迹做规划教师；
6. 全链联调后再更新失败图谱和 hard negatives。

---

## 5. 部署与接口工程

### 5.1 拓扑

```
单 GPU 推理节点（1×A6000 48G 或 2×4090）
  WebSocket/msgpack 服务
    8765 ─ session 0 ┐
    8766 ─ session 1 ├─ shared read-only: model weights + ANN index + category prior
    ...              └─ private per-session: history + stage + pose belief + recovery memory
  A-BUS
    GPU: student 0.45B INT8 + adapter + pose head
    CPU: ANN top-K + card feature cache + MBTO + safety layers
```

### 5.2 延迟预算

| 环节 | 目标 p99 | 超时行为 |
|---|---|---|
| 特征缓存/编码刷新 | 2–5 ms | 用最近缓存 |
| ANN top-K | ≤10 ms | 无检索 |
| SP6B 更新 | ≤20 ms，2–5 Hz | 沿用旧信念并增方差 |
| Adapter | ≤5 ms | 跳过条件化 |
| MBTO 多候选 | ≤50 ms | 依候选优先级提前返回 |
| JSG/I9/V-Reflex/跟踪/沙盒 | 继承 U16 | fail-safe |
| 总 get_action | ≤150 ms 目标 | 学生动作/反应式回退 |

所有数字是待实测目标，不是已通过结果。

### 5.3 协议不变量

- 不新增 `metadata` 字段；`control_space` 仍 joint/ee 二选一。
- action shape、dtype、chunk 顺序、`meta.token` 每步校验保持官方契约。[S07]
- 每端口独立 `reset`；模型/索引只读且无跨端口可写状态。
- 记录每步时延、p99、动作统计、卡片 ID 与 source episode；日志中的敏感信息不进入公开提交链接。
- `N` 个连续端口由实际测试机器人数决定；部署前用 N=3/8 模拟压测。

---

## 6. 实验设计、当前结果与晋级门

### 6.1 当前真实结果边界

本轮已完成的是**联网事实核验与方案预注册**：

- 官网真实榜仍未发布；29.7% 是随机占位数据，不作为实验基线。[S03][S04]
- 官方数据可访问为 32 个子集；本轮计算 33,276 episodes、18,282,246 frames、约 169.3 h。[S08][S09]
- 唯一有明确 UniBot 落地证据的公开方案是 LingBot-VLA 2.0 LoRA；其余名称没有可核验真实榜单成绩。[S24]
- 外部研究给出检索的正负两面证据；6D 方法的深度/CAD 前提与评测接口不闭合。[S12][S13][S14][S16][S17]
- **本轮没有运行模型、真机或仿真闭环实验，因此没有任何本地成功率/步骤分结果可报告。** 下表是预注册门，不是事后结果。

### 6.2 E-U17 预注册门

| 门 | 设计 | 指标 | 晋级阈值 |
|---|---|---|---|
| **E32 SERA 因果门** | 固定权重、同初始化的 5 组：no/random/exact-task/structured/oracle；8 个难度分层任务×20 episodes/组，先仿真后真机 | on-policy 成功率、步骤分、失败类型、耗时 | structured 对 random：成功率 +≥5pp 或步骤分 +≥4pp；bootstrap 95% CI 下界 >0；任一泛化轴回退 ≤2pp |
| **E33 卡片质量门** | train/val source split 隔离；人工阶段标签 | stage F1、same-stage 成功卡 top-K 覆盖、跨 split 泄漏 | F1 ≥0.75；top-K ≥80%；泄漏=0；相似度不单独作晋级证据 |
| **E34 SP6B 门** | known / symmetric / unseen 三组；人工 2D/关键点标签；oracle 对照 | 平移误差、symmetric yaw、ADD-S*、ECE、oracle gap | known 中位平移 ≤5cm；sym yaw ≤15°；ECE ≤0.10；estimated-vs-oracle 成功率差 ≤10pp |
| **E35 RPP 门** | student-only / retrieved-seed / joint candidates | 物理可行率、成功率、迭代数、p99、回退率 | 可行 ≥99%；真机成功率 ≥student-only +5pp；deadline 违反 <1% |
| **E36 失败图谱门** | 双人标 1,000–2,000 episodes | Krippendorff α、失败类别 macro-F1 | α ≥0.70；macro-F1 ≥0.75；unknown 比例单列 |
| **E37 五轴泛化门** | Position/Distractor/Background/Unseen Object/Human Interference 分轴 | 每轴成功率、步骤分、失败原子 | structured 对 random 每轴至少 +3pp 或 +3 步骤分；无轴回退 >2pp |
| **E38 接口门** | N=3/8 模拟、并发、reset、token、坏动作、慢模型 | p50/p99/jitter、吞吐、隔离、拒绝率 | get_action p99 ≤150ms；跨 session 泄漏=0；reset 后首动作一致；token/动作校验 100% |
| **E39 完整计分门** | 32 任务×每任务 10 次、五类各两次 | 平均成功率、平均步骤分、每任务与五轴明细 | 相对本方 no-retrieval 基线成功率 +≥5pp 或步骤分 +≥4pp；安全契约 0 违规 |

### 6.3 消融矩阵

| 因素 | 水平 |
|---|---|
| 检索 | none / random / exact task / structured / oracle |
| 卡片粒度 | frame / short stage / full episode（full 仅诊断） |
| ranker | fixed weights / learned closed-loop |
| 位姿 | none / category prior / belief / oracle belief |
| 候选 | student / retrieved / geometric / joint |
| 注入位置 | student adapter / MBTO seed / both |
| 记忆 | global read-only index / session-private recovery / both |

禁止只报告最佳组合；必须报告负结果、单任务回退、延迟成本与随机检索基线。

---

## 7. 风险登记

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R48–R78 | 继承 U16；动力学、规划、共形、回退等风险继续监控 | — | 继承 |
| **R79 检索 offline→online 脱节** | 检索指标好看但真机不涨，甚至更差 | 高 | no/random/oracle 基线；失败 hard negatives；只认闭环结果；检索只作候选 |
| R80 6D 伪精确/对称误判 | 错目标导致接触失败 | 中高 | 商空间信念；unknown；校准；OOD 扩方差；oracle gap 门 |
| R81 多端口状态泄漏 | 评测不可复现/数据串扰 | 中 | 只读全局索引；session 私有状态；checksum；E38 |
| R82 检索/位姿/规划叠加超时 | p99 波动、动作不规律被记录 | 中 | 异步、分级 deadline、候选早停、优先级回退 |
| R83 规则边界不明 | 外部索引/预训练数据被判违规 | 中 | 赛前邮件书面确认；默认单策略+只读无参数索引；保留无检索合规配置 |
| R84 竞品锚定与占位榜误判 | 错失真实瓶颈、浪费资源 | 中 | 证据等级分层；占位数据不进决策；每项写不可迁移条件 |
| R85 数据切分泄漏 | 泛化收益虚高 | 中 | episode/scene/object/background/human 分组切分；source whitelist |
| R86 阶段切分错误 | 检索错阶段、动作语义混乱 | 中 | posterior + abstain；卡片短；人工审计 |
| R87 失败恢复拼接错误 | 错误恢复扩大损害 | 中 | 同 episode 来源、状态门、无匹配 abstain、接触层优先 |

---

## 8. 来源清单

统一检索日期：**2026-12-13**。2025–2026 的机器人预印本结果均按“未经同行评审或仅作者自述”处理；未把外部基准数字当 UniBot 成绩。

| ID | 来源 | URL | 用途/限制 |
|---|---|---|---|
| S01 | UniBot Home | https://unibot.unitree.com/index.html | 官方身份、single-model multi-task 定位 |
| S02 | UniBot Challenges | https://unibot.unitree.com/challenges.html | 32 任务、32k demos/169h、参赛流程 |
| S03 | UniBot Leaderboard | https://unibot.unitree.com/leaderboard.html | Coming Soon；排序口径；placeholder 注释 |
| S04 | leaderboard_data.json | https://unibot.unitree.com/leaderboard_data.json | 29.7% 等占位数字；generated_from 标记 |
| S05 | 官方任务元数据样例 | https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json · https://unibot.unitree.com/tasks_v2/syring_water/info.json | 任务、评分点、泛化字段；完整清单逐 slug 核验 |
| S06 | 官方提交仓 | https://github.com/unitreerobotics/unibot_submission | v2 接口、端口、token、可信度监控 |
| S07 | 官方 README 原文 | https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md | metadata/obs/action/schema 契约 |
| S08 | 官方 HF Collection | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset | 32 个官方子集；单 dataset ID 不是入口 |
| S09 | HF 子集元数据样例 | https://huggingface.co/api/datasets/unitreerobotics/G1_Dex1_HangCup | LeRobot v3.0 schema、规模；各子集求和为本轮计算 |
| S10 | Participant Handbook 导出镜像 | https://raw.githubusercontent.com/khanhthanhdev/unibot_submission/main/unibot.md | 五类泛化各 2 次、180s、部分步骤分；二手镜像 |
| S11 | 官方排期 API | https://unibot.unitree.com/api/schedule/week | 调试/计分时段；检索日仍开放预约 |
| S12 | FoundationPose | https://nvlabs.github.io/FoundationPose/ · https://arxiv.org/abs/2312.08344 | 强 6D 证据；需 RGB-D/CAD，对称物限制 |
| S13 | SAM-6D | https://github.com/JiehongLin/SAM-6D · https://arxiv.org/abs/2311.15707 | CAD 渲染 + 实例分割；不直接适配 RGB-only |
| S14 | FreeZe | https://andreacaraffa.github.io/freeze · https://arxiv.org/abs/2312.00947v3 | training-free 6D；仍需 RGB-D/CAD，边缘部署受限 |
| S15 | LiePose Diffusion | https://github.com/Ending2015a/LiePose-Diffusion · https://arxiv.org/abs/2305.15873 | 对称/歧义位姿；需 bbox/mask，不端到端 |
| S16 | AWARE | https://jiabingyang01.github.io/AWARE/ · https://arxiv.org/abs/2602.18020v3 | training-free 检索/注入；数字来自作者报告 |
| S17 | When Does Retrieval Help? | https://arxiv.org/abs/2610.05492v1 | 负面证据；workshop/预印本，数字需自行复现 |
| S18 | ReCAP | https://recap-robot.github.io/ · https://arxiv.org/abs/2606.15631v1 | 扩索引不扩参；PushT/RoboTwin 数字非 UniBot |
| S19 | StellaVLA | https://arxiv.org/abs/2608.11671v1 | 单示范结构化；第三方榜与预印本证据 |
| S20 | RoboFailAtlas | https://arxiv.org/abs/2611.41560 | 失败 taxonomy 与失败驱动数据；预印本 |
| S21 | RICL | https://ricl-vla.github.io/ · https://arxiv.org/abs/2508.02062 | in-context 示范注入；需后训练，非 training-free |
| S22 | RAEA / EmbodiedRAG | https://arxiv.org/abs/2404.11699v1 · https://arxiv.org/abs/2410.23968v1 | 多模态检索与场景记忆；场景/任务不直接同构 |
| S23 | VLA-Cache | https://github.com/siyuhsu/vla-cache · https://arxiv.org/abs/2502.02175v2 | KV cache 加速；人为干扰场景需另测 |
| S24 | LingBot-VLA 2.0 | https://github.com/Robbyant/lingbot-vla-v2 · https://huggingface.co/ezhoureal/lingbot-vla-v2-unibot-lora | 唯一明确 UniBot 数据/权重落地证据；非官方榜成绩 |
| S25 | UnifoLM-WLA-1.0 | https://github.com/unitreerobotics/unifolm-wla | 6B、约 2500h、64 任务；无真实 UniBot 榜单名次 |
| S26 | MolmoAct2 | https://github.com/allenai/molmoact2 · https://arxiv.org/abs/2605.02881 | flow action/KV bridge/异步；其他本体证据 |
| S27 | Isaac-GR00T | https://github.com/NVIDIA/Isaac-GR00T | humanoid joint head、diffusion action；非 UniBot 榜证据 |
| S28 | DreamZero | https://arxiv.org/abs/2602.15922 · https://dreamzero0.github.io/ | 世界模型/7Hz 流式；非 UniBot 榜证据 |
| S29 | Wall-OSS-0.5 | https://arxiv.org/abs/2605.30877 · https://github.com/X-Square-Robot/wall-x | 多本体 co-training；无 UniBot 证据 |
| S30 | Spirit-v1.5 | https://github.com/Spirit-AI-Team/spirit-v1.5 | Qwen3-VL+DiT；RoboChallenge 自述，不是 UniBot 榜 |

---

## 9. 90 天路线

- **W1–2**：规则邮件确认；下载官方 32 子集清单；建立 train/eval obs adapter；E32 基线协议与 CFFA v0 冻结；切分防泄漏审计。
- **W3–4**：阶段切分、卡片生成、ANN 索引；no/random/structured 闭环仿真对照；E32/E33 首轮。
- **W5–6**：失败图谱人工标注 1,000 episodes；hard negatives；ranker + student adapter 训练；E36。
- **W7–8**：SP6B 对称类别表、人工标签、位姿信念校准；I28 目标信念与 I25 鲁棒代价接线；E34。
- **W9–10**：RPP 候选规划、recovery bank、轨迹规划教师再蒸馏；E35/E37。
- **W11–12**：N=3/8 并发压测、reset 隔离、时延与动作规律性审计；保守配置进入不计分单任务调试。
- **W13+**：按五轴失败原子迭代；只有 E32/E35 同时通过才提交计分多任务；持续等待真实榜单发布后更新竞品矩阵。

---

## 10. 本轮最值得押注

**I30 SERA + I31 SP6B，并由 I32 RPP 用 U16 MBTO 做最终裁决**：SERA 把官方演示变成阶段级成功/失败/恢复先验，SP6B 把缺失深度/CAD 与对称多解变成可校准的目标信念，RPP 防止检索经验直接支配动作；三者是在单模型、单接口、有限算力约束下最有机会同时提高五轴泛化与接触任务步骤分的组合，而 I29 保证整个改进由闭环证据而非占位榜驱动。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 想法区 · U17（灵感词：竞品分析 / 6D 位姿估计 / 检索增强生成）

> 本轮不是推倒重来。实际状态文件已经推进到 U16（LITESAFE+M+J+RV+TV+D+P：模型驱动规划、组合技能、共形守门、任务空间不变目标），因此本轮按 **U16→U17** 迭代。U16 解决的是「新任务怎么现场组合、规划、校准」，U17 解决的是「现场组合时从哪些证据起步、目标物体位姿不可信时如何稳健规划、失败后检索什么恢复经验」。三条灵感词被改写成一条因果链：**竞品分析产生失败类型与优先级 → 检索增强提供可执行先验 → 6D 位姿以信念而非伪精确点估计约束规划 → MBTO 用物理模型筛选候选 → 闭环结果反哺索引**。

---

## 0. 检索结论与事实底座

检索日期：**2026-12-13**。赛事身份已确认是 **Unitree Robotics 的 UniBot 世界挑战赛 / UniBot-V1 Challenge**，不存在需要切换到其他同名 UniBot 的歧义。来源编号 S01–S30 见产物区 §8。

### 0.1 先纠正三个容易把研发带偏的前提

1. **官方真实榜单尚未发布。** 官网榜单页仍显示“排行榜即将公开 / Coming Soon”；`leaderboard_data.json` 中 MolmoAct2/DexHacker 的 29.7% 来自 `generated_from: gen_leaderboard.py`，页面源码也把数据称为 randomly-generated placeholder。因此“榜首成功率不到 30%”目前只是**占位榜数字**，不能据此断言真实头部上限，更不能把占位榜中的 MolmoAct2、Wall-OSS、DreamZero 等当作已核实参赛者。[S03][S04]
2. **数据集入口不是单一 HF 数据集。** `unitreerobotics/unibot-v1-challenge` 作为 dataset ID 实测返回 401；官方可访问入口是 **Collection** `unitreerobotics/unibot-v1-challenge-dataset`，下辖 32 个 `unitreerobotics/G1_Dex1_*` 子集。[S08][S09] 逐个元数据求和得到 **33,276 episodes、18,282,246 frames、约 169.3 h、30 fps、LeRobot v3.0、Apache-2.0**；该数值是本轮计算值，不是官网宣传口径。
3. **“5 类泛化”与“通才赛道”目前主要来自手册导出镜像。** 镜像写明每任务 10 次、五类各两次：Position / Distractor / Background / Unseen Object / Human Interference；官网任务 JSON 直接编码了 unseen-object 与 human-interference 两类。官方飞书正文需登录，匿名不可核验；因此本轮把五类当作**高可信但非官网匿名可复核**的评测协议。[S05][S10]

### 0.2 已核实的赛制、任务与接口

- 32 项 Unitree G1 真实桌面任务，覆盖抓取、放置、双手协调；官网明示 **32,000 demonstrations / 169 h**，计分多任务通道覆盖全部 32 项；排序口径为 **平均成功率优先、平均步骤分为次**。[S01][S02][S03]
- 官方仓库 `unitreerobotics/unibot_submission` 最新公开提交为 2026-08-21 的 v2，支持 observation-based frame skipping stacking、评测端图像缩放与新的图像序列化。[S06][S07]
- 观测为 4 路 RGB、双臂关节、双臂 EE pose、夹爪、lower_body 与语言；动作空间 `joint` / `ee` **二选一**；支持 `obs_delta_indices`、`image_resize`、`action_chunk_size` 与 `token`。协议是 WebSocket + msgpack/NumPy，不是 REST/gRPC。[S06][S07]
- 评测在 N 台真机上运行，必须暴露 **8765…8765+N−1** 连续端口；共享后端必须自行实现并发调度、每端口历史与 `reset` 隔离；每步 `get_action` 时延、波动及动作规律性会被记录。[S06][S07]
- 单次最长 180 秒与“超时仍按部分进度计步骤分”仅在手册导出镜像中出现，官方仓库没有对应 timeout 常量，实施时按“未知上限 + 步骤分保底”双保险处理。[S10]

### 0.3 32 项任务清单与难度

来源为官网 `tasks_v2/<slug>/info.json` 的逐任务元数据；检索日期 2026-12-13。[S05]

| ID | 任务 | 难度 | ID | 任务 | 难度 |
|---|---|---|---|---|---|
| T01 | HangCup（挂杯子） | 容易 | T17 | OrganizeStationery（整理文具） | 容易 |
| T02 | FruitCollection（水果收集） | 容易 | T18 | PackBag（收拾书包） | 中等 |
| T03 | PackDoll（装娃娃） | 容易 | T19 | ZipUp（拉上拉链） | 中等 |
| T04 | FruitSorting（水果分类） | 容易 | T20 | PaperCupStacking（纸杯堆叠） | 容易 |
| T05 | DisconnectEthernet（拔网线） | 困难 | T21 | ArrangePlates（餐盘排列） | 容易 |
| T06 | ColorArrangement（颜色排列） | 容易 | T22 | SpellRobot（字母拼写） | 中等 |
| T07 | PlacePhotoFrame（摆放相框） | 中等 | T23 | StorePaddle（球拍收纳） | 中等 |
| T08 | OrganizeBookshelf（整理书架） | 容易 | T24 | ConveyorSorting（传送带分拣） | 中等 |
| T09 | ToolboxStorage（工具箱收纳） | 困难 | T25 | StoreCups（整理纸杯） | 容易 |
| T10 | PlugCharger（插插头） | 困难 | T26 | PlugInEthernet（插网线） | 中等 |
| T11 | PickOutBatteries（挑出电池） | 中等 | T27 | StackBowls（碗具堆叠） | 容易 |
| T12 | Unlock（开锁） | 困难 | T28 | StoreEarphones（装耳机） | 困难 |
| T13 | ArrangeTestTubes（整理试管） | 容易 | T29 | PackPhone（装手机） | 困难 |
| T14 | PourOutMedicine（倒出药品） | 困难 | T30 | RemovePinnedNote（移除固定便签） | 中等 |
| T15 | OrganizeTools（整理工具） | 中等 | T31 | OrganizePencilCase（整理文具袋） | 中等 |
| T16 | FoldTowel（叠毛巾） | 困难 | T32 | SyringeWaterTransfer（针管转移液体） | 中等 |

### 0.4 真正可核实的竞品画像

公开材料只能支持“候选技术路线”，不能支持“真实 UniBot 头部名次”。目前最接近真实落地证据的是 **LingBot-VLA 2.0 UniBot LoRA**：Qwen3-VL-4B + action expert，在官方 32 个 G1_Dex1 数据集上训练，单张 RTX 4090、10K steps、joint 相对增量、50-step chunk 约 0.35 s；其竞赛封装仓库当前不可访问。[S24] 官方 UnifoLM-WLA-1.0 是 6B、约 2500 h、64 任务，但未公开其真实榜单成绩。[S25]

| 公开路线 | 可借鉴做法 | 到 UniBot 的缺口 |
|---|---|---|
| LingBot-VLA 2.0 LoRA | 4B VLM + action expert、官方 32 任务 LoRA、相对增量 joint、50-step chunk | 未公开检索、位姿、失败恢复与多端口实现 |
| GR00T N1.5 | 绝对关节空间 humanoid head、diffusion action、FLARE 未来潜表征 | 需 G1+Dex1 后训练；官方榜无真实名次 [S27] |
| DreamZero | 视频世界模型、异步流式执行、chunk 平滑 | 14B 视频扩散成本高；公开成绩不是 UniBot 成绩 [S28] |
| Wall-OSS-0.5 | 多本体 co-training、离散/连续动作联合梯度 | 4B+ 且需本体适配；无 UniBot 证据 [S29] |
| MolmoAct2 | flow action expert、KV bridge、异步/批量 chunk | 开箱支持的是其他本体，不能把占位榜名称当参赛证据 [S26] |

---

## 1. 头部瓶颈的真实改写

| 瓶颈 | 证据与机制 | 本轮攻击点 |
|---|---|---|
| ㉔ 把占位榜当真实水平线 | 官网真实榜未发布；占位 29.7% 的生成属性明示 | 竞品分析只做“可复核证据矩阵”，不以占位数字做资源分配依据 |
| ㉕ 泛化失败没有统一语言 | 32 任务 × 5 泛化轴混在一起，失败无法归因 | I29 失败图谱：按感知/位姿/接触/技能/规划/接口拆原子失败 |
| ㉖ 检索命中率不等于闭环有效 | 负面研究显示三种检索表示差异不显著，offline exact-task 87.2% 而 on-policy 仅 51.8%，随机检索也能拿 26.0% [S17] | I30 强制 no-retrieval/random/oracle 四基线；只认可 on-policy 成功率/步骤分 |
| ㉗ 完整 6D 管线与评测输入不闭合 | FoundationPose、SAM-6D、FreeZe 等强方法都依赖 RGB-D 与 CAD；UniBot 接口只有 4 路 RGB，且未见物品无 CAD；对称物姿态还天然多解 [S12][S13][S14] | I31 不做伪精确 metric 6D；做 symmetry-aware 6D **belief**，对目标分布做鲁棒规划 |
| ㉘ 单模型与多端口工程容易被忽略 | 单模型需覆盖 32 任务；N 个连续端口共享后端还可能串状态；每步时延与动作规律性会被记录 [S06][S07] | 全局只读索引 + 每端口独立 session；检索只是同一策略的条件输入，不做模型拼盘 |
| ㉙ 原始轨迹检索会放大分布偏移 | 直接复制旧轨迹遇到位置/干扰物/人为变化即失效 | I30 检索“阶段级结构化卡片”，只把原型当候选；由 MBTO 物理筛选并由触觉闭环纠正 |

---

## 2. 三个灵感词的映射

### 2.1 「竞品分析」→ 从“谁分数高”转为“哪些失败机制值得补”

公开竞品分析必须同时记录：输入模态、动作空间、是否需要 CAD/深度、训练数据、时延/抖动、失败类型、证据等级。不能把 teaser 名称当真实队伍，也不能把 LIBERO/GM-100 分数外推为 UniBot 分数。真正可移植的产物不是排行榜截图，而是三张表：

1. **适配矩阵**：FoundationPose 等 6D 方法因缺 CAD/深度而不适配；GR00T 的 joint head、LingBot 的 chunk/相对增量、AWARE 的 training-free 注入可适配。[S12][S24][S27][S16]
2. **失败原子表**：借鉴 RoboFailAtlas 的“失败类型→恢复动作”思路，把 UniBot 失败标成可检索资产；该工作报告 124,354 条失败轨迹、36 类失败、失败引导 demo 在仿真提高 16.7%、纠正性 demo 真机提高 8.9%。这些数字只证明方法方向，不外推为 UniBot 增益。[S20]
3. **证据—决策账本**：每项方案必须写清“来源链接、检索日期、可迁移机制、不可迁移条件、进入哪个实验门”。

### 2.2 「6D 位姿估计」→ 对称感知的 6D 信念，不是无条件上 6D 大模型

完整 FoundationPose/SAM-6D/FreeZe 路线要求深度与 CAD，评测端不满足，且它们对对称物体有限制。[S12][S13][S14] 本轮把 6D 降为**目标表示层**：

- 输出对象位姿在 `SE(3)` 上的分布 `b(T)`，而不是一个看似精确的点；
- 对杯、碗、盘等对称物使用对称商空间 `SE(3)/G_obj`，只比较物理可区分的旋转；
- 由 4 路 RGB、EE/关节状态与阶段先验产生分布；没有可靠深度/CAD时扩大不确定度；
- I28 的目标点估计升级成**目标信念集合**，I25 对分布样本做期望代价 + CVaR 风险项，而非对错误点位姿死磕。

因此本轮主张的是“对目标不确定性的结构化处理”，不是宣称在 RGB-only 条件下达到 FoundationPose 级别的 6D 精度。

### 2.3 「检索增强生成」→ 结构化阶段检索，不是塞几段文本进 prompt

- AWARE 在 LIBERO-Long 报告 +7.6pp、真机报告 +4–8pp、每环境步约 +2.6 ms；ReCAP 报告 PushT 未见目标角 34.9% 对 6.0%；StellaVLA 把单条示范离线结构化且推理不增加时延。[S16][S18][S19]
- 但负面证据同样强：random retrieval 不是零基线，三种检索表示的 on-policy 差异不显著，检索相似度与成功率可能脱节。[S17]
- 所以 I30 检索的不是完整旧轨迹，而是带阶段、接触、后果、失败类型与恢复动作的 **demonstration card**；检索结果同时进入学生适配器与 MBTO 热启动，最终由真机闭环裁决。

---

## 3. 三条线如何嵌回 U16，而不是另起炉灶

### 3.1 I29 竞品证据矩阵 + 失败图谱 CFFA

- **产出 A：Evidence Matrix**：模型/数据/接口/延迟/失败/可迁移性六轴，逐条带 URL 与日期。
- **产出 B：Failure Atlas**：对官方训练轨迹与开发期闭环日志标注原子失败，如 `pose_ambiguous`、`wrong_object`、`grasp_miss`、`contact_slip`、`bimanual_desync`、`plan_infeasible`、`timeout`、`jitter`。
- **产出 C：Recovery Bank**：失败原子 → 可检索的纠正片段/重规划策略；是后续检索的“负样本路由”。

### 3.2 I30 结构化阶段检索增强 SERA

- 把 33,276 个 episode 按评分点和时序变化切成阶段，生成卡片 `c=(task,stage,language,visual,state,contact,pose_belief,action_prototypes,outcome,failure)`。
- 查询由指令、当前图像、EE/关节状态、白化残差、地形与 ACOG 不确定度组成；检索只提供**阶段先验**。
- 学生策略通过一个小型 cross-attention adapter 注入 top-K 卡片；MBTO 把卡片动作原型变成候选轨迹热启动；二者都失败时回退 U16 学生提案与反应式安全层。
- 检索相似度不被当作成功置信度；ACOG 仍只看校准分数/OOD。

### 3.3 I31 对称感知 6D 位姿信念 SP6B

- 从对象检测/分割、类别级几何先验、腕/高位相机一致性、接触事件与 EE 相对状态形成 `b(T)`；训练时用少量人工 2D/关键点标注、跨视角一致性、已知类别 CAD 合成与对称性数据增强。
- 输出包括位姿均值、对称商空间协方差、置信度与“位姿不可用”状态。
- I28 从 `g=(o,T*,constraints)` 升级为 `g=(o,b(T*),constraints)`；I25 用分布鲁棒代价规划。
- 评测端无深度/CAD时走类别先验 + 视觉匹配的低成本路径；置信度不足则扩大信念集合，而非输出伪精确姿态。

### 3.4 I32 检索原型 × 模型规划闭环 RPP

- 候选集：`Q_student`、top-K `Q_retrieved`、任务空间几何种子 `Q_geom`；统一交给 I25 的 MBTO，在同一 `π`、碰撞世界与安全约束下优化。
- 选择依据是物理可行性 + 鲁棒任务代价 + 小权重检索先验，不是相似度最高者。
- 接触期仍回 I9/触觉反射；MBTO 只优化自由空间，避免沿用 U16 R74。
- 这是 U16 的“plan with π”新增“retrieve before plan”，不是另训一个世界模型；世界模型先列为可选 I32-B，证据不足时不进首版。

---

## 4. 数据与训练策略

### 4.1 官方数据索引

- 32 个官方子集全量本地索引；保存 LeRobot v3.0 schema、任务元数据、评分点、episode/frame/action 对齐。
- 评测键名与训练键名不一致：官方数据用 `head_stereo_left/right`，评测用 `cam_left_high/right_high`，且分辨率方向与帧率约束不同；必须建立显式 adapter，不能凭变量名直连。[S07][S08]
- 官方数据未提供独立 validation split；本轮自建 episode 级 train/val/test，并按背景、物体实例与连续录制片段分组，防止相邻帧泄漏。

### 4.2 阶段卡片生成

1. 用官方 `score_steps` 和动作/接触变化做半监督 change-point，得到“接近→抓住→移动→对准→放置→完成”等阶段；
2. 每张卡片只保留短时序动作原型，不保存跨 episode 的隐式状态；
3. 正卡片标记成功阶段，负卡片标记失败原子与恢复结果；
4. 训练/验证按原始 episode 隔离，检索索引可共享编码器但不能共享验证卡片。

### 4.3 训练配方

- 冻结 U16 轻量 VLA 主干；训练检索适配器（约 5–20M 参数）与轻量 pose-belief 头；
- 正样本为当前阶段真正成功的后继动作，hard negatives 为同任务但不同物体/背景/失败原子的卡片；
- 用 MBTO 修复后的轨迹做“规划即教师”，同时把原始学生轨迹保留作对照；
- 6D 头训练采用类别级与对称商空间标注；已知类别可用 CAD 辅助训练，未见物品必须依赖类别/几何先验或降级，不把 CAD 依赖偷渡到评测端。

---

## 5. 接口工程

- **不改评测契约**：不新增 `metadata` 字段，不改 `joint/ee` 二选一，不改变 action shape；检索索引与位姿模块都在 `get_action` 服务内部。
- **全局只读、session 私有**：模型权重与 ANN 索引全局共享；历史帧、阶段状态、恢复记忆按端口/episode 隔离，`reset` 强制清空。
- **时延分级**：视觉/语言编码与阶段切分异步预取；ANN top-K 在 5–20 ms 内完成；pose belief 2–5 Hz 更新；MBTO 有硬 deadline。任一模块超时立即走无检索/宽信念降级，不阻塞主循环。
- **规律性监控**：记录每步时延、p99、动作统计、跨端口 checksum；禁止用全局 episode cache 换命中率。
- **规则待确认**：外部只读索引是否被允许、是否算“单模型”的一部分、预训练/演示数据边界，公开规则未完全明确；实施前向 `challenge_support@unitree.com` 书面确认。默认解释是：同一个策略网络 + 不含可学习参数的只读记忆，不做 per-task 模型拼接。

---

## 6. 本轮实验原则

1. **先做因果基线**：no-retrieval、random-retrieval、exact-task-only、structured-retrieval、oracle-expert 五组同权重闭环比较。
2. **检索质量不用离线命中率自证**：必须报告 on-policy 成功率、步骤分、失败类型分布、完成时间；random retrieval 是强制基线。[S17]
3. **位姿分已知/对称/未见物体**：同时报 metric error、对称等价误差、置信度校准、oracle-pose 与 estimated-pose 的成功率差距。
4. **泛化按五轴报告**：位置/干扰物/背景/未见物品/人为干扰分别给出，不只报均值。
5. **接口压力单独设门**：N 端口并发、reset 隔离、时延抖动、token、action shape 与 action chunk 顺序全部纳入回归。
6. **不伪造实验结果**：本轮只完成联网事实核验与方案预注册；真实实验数字留待有数据/真机后填写，未通过门不得进入提交配置。

---

## 7. 本轮最大风险

**R79：检索的离线相关性与闭环有效性脱节。** 负面研究已证明 random retrieval 在 LIBERO 仍可得到 26.0%，三类检索表示的差异不显著，offline exact-task 87.2% 与 on-policy 51.8% 明显脱节。[S17] 若 I30 只优化卡片召回/NDCG，可能得到“检索很准、真机不涨”的伪创新；而 UniBot 的位置、干扰物、背景、未见物品、人为干扰五轴恰好会破坏旧卡片的前提。缓解：强制 random/no-retrieval 基线、闭环失败原子作为硬负样本、只把检索当候选而非置信度、所有收益必须经 on-policy 门；失败则整条 SERA/RPP 退回 U16。

次级风险是 I31 的伪精确位姿：RGB-only、无 CAD、对称物会同时造成分布偏置与多解错误；因此 SP6B 必须输出可校准信念并在低置信时扩大不确定性，不能把 metric 6D 当作新增成功率来源。

---

## 8. 本轮最值得押注

**I30 SERA + I31 SP6B**：前者把 33,276 条官方演示变成“阶段级失败/恢复先验”，后者把目标从伪精确 6D 点估计改为对称感知的位姿信念；二者共同接入 U16 MBTO，是最有可能在不堆模型规模、不改变官方 API 的前提下同时提高未见泛化与接触任务步骤分的组合。
<!-- IDEA:END -->
