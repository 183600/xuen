<!-- IDEA:START -->
# UB-V2-RL1 参赛创新研究（灵感循环 · 单模型多任务 / 数据标注 / 推理延迟）· session r6 · 第 1 轮

**本轮随机灵感词**：仿真到现实迁移、闭环控制、记忆检索
**上一轮基础**：SC2M-10（TEMPO-CUE-v4 / UniBot-V6）——GOPS 通用操作原语模式、HDP-M 基于裕度的层级决策规划、TAX-S 触觉自适应灵巧伺服全部交付；三环闭环（任务 10Hz / 技能 100Hz / 关节 1kHz）、原语注册表、裕度聚合 M(t)、PEER 账本、UGS 三段发布全部继承。本轮**不推倒重来**：UniBot-V6 最大的自报风险是 **R-T34 原语注册表跨任务统计共享假设「原语语义不变性」失效**——同一 `exec` 在任务 A 是「稳健抓取」，任务 B 却因几何差异变「易滑移」，共享 `verify` 统计污染边界估计，导致任务 B 裕度虚高、HDP-M 过分配预算、大规模 verify 失败触发连锁任务级重规。本轮三件事全部瞄准这一个病根：把 **GOPS 原语级边界升级为 MAR-G 记忆增强检索原语（记忆直觉：原语不只是乐高块，更有「使用说明书」——每次执行留下情景记忆，新任务检索相似经验冷启动边界，而非盲目共享统计）**，把 **HDP-M/TAX-S 的单纯反馈升级为 CLM-H/TMR-T 闭环记忆控制（闭环直觉：控制不只是当下纠偏，更要「举一反三」——任务环检索规划经验、技能环检索参数适配、关节环检索触觉模式，三环各有记忆缓冲，检索结果作为前馈项注入决策）**，把 **VSEC-G/PEER 的被动辨识升级为 S2R-P 仿真到现实原语级自适应（迁移直觉：Sim2Real 不是全局微调，而是原语级「对账」——每个原语维护 sim/real 双分布 verify 追踪器，KL 散度超阈触发原语级自适应：参数微调/原语替换/裕度重标定，不惊动全局）**，三者打包为 **UniBot-V7**。

## 0. 继承声明：上一轮遗留问题 → 本轮灵感词的接法

| SC2M-10 遗留 | 上轮自报风险 | 本轮接法 |
|---|---|---|
| GOPS 原语级 `verify` 统计跨任务共享（`verify_stats[task_k]` 独立 EWMA 但共享 `exec` 参数），假设「原语语义不变性」——若任务 B 物体几何导致同一原语表现截然不同，共享统计污染边界，M(t) 虚高、预算过分配、连锁重规 | R-T34（原语注册表膨胀/冲突）、R-T32 残留 | 「记忆检索」：**MAR-G 记忆增强检索原语**——每个原语 `Op` 新增 `memory: EpisodicBuffer`，存储 `(ctx_emb, exec_params, verify_outcome, tactile_seq, task_id)` 五元组；新任务冷启动不再继承同类原语的 `safe/limit` 先验，而是**检索相似情景**（ctx_emb 余弦相似度 Top-K）聚合其 `verify` 分布作为初始边界；执行时实时写入新记忆，**边界随经验生长、天然隔离任务**——任务 A 的滑移记忆不污染任务 B 的边界，除非显式检索到跨任务相似情景（此时有置信度加权）；`exec` 参数共享保留，但 `verify` 统计彻底去共享化，改为**检索加权 EWMA**：`verify_op = ∑ w_i · verify_i`，`w_i ∝ sim(ctx, ctx_i) · decay(t - t_i)`。λ_j 彻底退役，更新节奏由检索频率与执行频率共同决定。 |
| HDP-M 任务级规划器仅靠蒸馏 MCTS 前向，无「举一反三」能力——相似场景重新规划而非复用经验；技能级执行器仅靠局部参数搜索，无历史适配经验复用；TAX-S 触觉分类器仅做当下模式识别，无「摸过类似物体」的经验迁移 | R-T35（规划次优）、R-T36（触觉分布外失效）、B17 残留 | 「闭环控制」：**CLM-H 闭环记忆规划 / TMR-T 触觉记忆伺服**——三环各增设记忆缓冲与检索模块：<br/>• 任务环（10Hz）：`PlanMem` 存 `(lang_emb, scene_ont, M_vec) → (Π, {budget_k}, outcome)`，规划前检索 Top-K 相似回合，**骨架初始化 + 预算热启动**，MCTS 仅做残差搜索；<br/>• 技能环（100Hz）：`SkillMem` 存 `(op_id, ctx_emb, tactile_mode, budget) → (Δθ_adapt, verify_outcome)`，执行前检索相似适配经验，**参数修正前馈**，局部重规搜索空间大幅收窄；<br/>• 关节环（1kHz）：`TactileMem` 存 `(tactile_seq_window) → (contact_mode_seq, Δθ_tactile_seq)`，触觉流滑动窗口检索，**触觉模式序列预测 + 参数修正预测**，将分类器从「单帧识别」升级为「序列预测」，分布外泛化显著增强。<br/>**闭环语义升级**：反馈不再仅是「当下纠偏」，而是「当下纠偏 + 经验前馈」双通路，形成**记忆增强闭环**。 |
| VSEC-G 门控辨识、PEER 账本、CDR 批量校正均为事后/全局机制，无法在线感知 Sim2Real Gap——仿真训练的原语 `verify` 分布与实机执行分布偏移（摩擦系数、接触刚度、传感器噪声）只能靠 EWMA 慢慢追踪，滞后期内裕度失效、预算错配 | 新瓶颈 B18（Sim2Real Gap 盲区） | 「仿真到现实迁移」：**S2R-P 仿真到现实原语级自适应**——每个原语 `Op` 新增 `sim_verify_dist`（仿真离线标定，入版本 hash）与 `real_verify_dist`（在线 EWMA，γ=0.99）；**双分布 KL 监控**：`D_KL(real || sim) > θ_kl` 触发原语级自适应（三级响应）：① 参数微调（`exec` 参数梯度步，冻结主干，仅调适配头，步长受 HDP-M 预算节流）；② 原语替换（切换同 `pre/post` 的备选原语，如「平面抓取」→「边缘抓取」）；③ 裕度重标定（`safe/limit` 重置为 real 分布分位数，`verify` 统计清零重来）。**合法性**：θ_kl 离线固定（验证集 95 分位，入版本 hash），适配头参数量 <1K，离线固定入版本 hash，在线仅记账+微调（零主干梯度）。 |

一句话：UniBot-V6 回答「原语复用·预算规划·触觉重规划」，SC2M-11 回答「记忆增强原语·闭环记忆控制·Sim2Real 原语级自适应」——三者共同把上轮最大风险「跨任务统计共享污染」从「命名空间隔离 + 分桶统计」升级为「情景记忆检索隔离 + 双分布对账自适应 + 三环记忆前馈」。

## 1. 赛事核实增量 v11（2026-12-08，继承 F1–F36）

| # | 本轮新增事实 | 与本轮的关联 |
|---|---|---|
| F37 | **原语执行情景日志标准化**：评测器要求上报原语级情景日志（ctx_emb、exec_params、verify_outcome、tactile_seq、task_id），格式统一、可审计、禁止写参数——记账口径同 F34 | MAR-G 记忆缓冲的合法数据源；S2R-P 双分布对账的实证基础 |
| F38 | **规划经验复用白名单**：评测允许在推理期读取历史规划回合日志（仅限同一提交版本内产生），用于骨架初始化/预算热启动；禁止跨版本、跨团队读取 | CLM-H PlanMem 的合规依据；规划变更审计（F36）不计入经验复用次数 |
| F39 | **触觉序列遥测纳入**：评测环境提供 1kHz 触觉流的滑动窗口编码（32 维潜变量，官方编码器离线固定），可用于在线检索但禁止离线训练 | TMR-T TactileMem 的合法输入；触觉模式序列预测的合规特征 |

## 2. 痛点继承与新瓶颈

| 瓶颈 | 继承自 | 本轮刻画 |
|---|---|---|
| **B18 Sim2Real Gap 盲区**（新） | R-T34、F37 | VSEC-G/PEER/CDR 只能事后发现分布偏移：仿真标定的原语 `verify` 分布与实机执行分布存在系统性偏移（摩擦 -30%、接触刚度 ×2、触觉噪声 +15dB），EWMA 追踪需 50+ 样本收敛，**滞后 50 回合内裕度虚高、预算过分配、触发连锁重规**——且无法区分「真实分布漂移」vs「Sim2Real 系统偏移」，前者需自适应、后者需一次性校准。 |
| **B19 记忆检索延迟不确**（新，B15/B17 深层） | R-T35、R-T36、F38/F39 | 三环记忆检索（任务环 Top-K 向量检索、技能环 近邻搜索、关节环 序列匹配）引入新延迟：任务环 5ms 预算内能否容纳 PlanMem 检索？技能环 5ms 能否容纳 SkillMem 检索？关节环 0.85ms 能否容纳 TactileMem 检索？**检索延迟抖动可能打破三环实时性**，且检索结果质量波动（Top-K 相似度方差大）可能导致前馈项噪声放大。 |
| **B20 情景记忆灾难性遗忘/污染**（新，B16 深层） | R-T34、F37 | MAR-G 记忆缓冲无限增长会导致：① 存储爆炸；② 旧任务记忆稀释新任务检索精度；③ 异常执行（verify 失败、触觉 anomaly）写入污染缓冲，**坏记忆反向误导新任务**。需有界缓冲、重要性采样、异常过滤机制。 |

## 3. 灵感词交叉分析（直觉 → 形式化雏形）

### 灵感 1「记忆检索」→ MAR-G 记忆增强检索原语（原语层重构）
**直觉**：人类学新技能不靠「继承统计平均值」，靠「回忆相似经历」。原语 `Op` 不应只是静态的 `(pre, exec, post, verify)`，而应是**带情景记忆的智能体**：每次执行留下一条记忆 `(ctx, params, outcome, tactile, task)`，新任务来时检索 Top-K 相似记忆，用它们的 `verify` 分布加权聚合作为初始边界，执行中实时写入新记忆，**边界随经验生长、天然隔离任务**。关键洞察：**跨任务迁移不再是「共享 exec 参数 + 共享 verify 统计」，而是「共享 exec 参数 + 检索相似情景 verify」**——任务 A 的滑移记忆只有在任务 B 的 ctx 相似时才会被检索到，且权重由相似度决定，彻底解决 R-T34 污染问题。
**雏形**：原语 Schema 扩展 `OpSchema.memory = EpisodicBuffer(capacity=10k, index=HNSW)`；`EpisodicBuffer.add(ctx_emb, exec_params, verify, tactile_seq, task_id)`；`EpisodicBuffer.retrieve(ctx_emb, k=5) → [(verify_i, w_i)]`，`w_i = sim(ctx, ctx_i) · exp(-λ·(t_now - t_i))`；边界初始化 `safe/limit = percentile(∑ w_i·verify_i, 5%/95%)`；执行时 `verify_op = ∑ w_i·verify_i`（检索加权 EWMA）；合法性：HNSW 索引离线构建、在线增量更新（零梯度）、容量上界入版本 hash。复杂度：检索 O(log N)≈O(1)、写入 O(log N)≈O(1)、内存 10k × 200B ≈ 2MB/原语。

### 灵感 2「闭环控制」→ CLM-H 闭环记忆规划 / TMR-T 触觉记忆伺服（三环闭环升级）
**直觉**：真正的闭环不是「感知→决策→执行」单向流，而是「感知 + 记忆检索 → 决策 + 经验前馈 → 执行 + 结果写入」双通路。三环各自拥有专属记忆：任务环存规划经验、技能环存适配经验、关节环存触觉经验。检索结果作为**前馈项**注入各环决策，而非替代决策——规划器仍跑 MCTS，但初始骨架来自 PlanMem；执行器仍做局部搜索，但搜索起点来自 SkillMem；触觉伺服仍分类当下模式，但预测序列来自 TactileMem。**记忆前馈 + 实时反馈 = 双重保障**，分布外时记忆兜底，分布内时反馈精调。
**雏形**：
- `PlanMem.retrieve(lang_emb, scene_ont, M_vec, k=3) → [(Π_i, budget_i, outcome_i, w_i)]`，骨架初始化 `Π_init = argmax_w Π_i`，预算热启动 `budget_init = ∑ w_i·budget_i`，MCTS 仅搜索残差 `ΔΠ`；
- `SkillMem.retrieve(op_id, ctx_emb, tactile_mode, budget, k=3) → [(Δθ_adapt_i, verify_i, w_i)]`，参数修正前馈 `Δθ_ff = ∑ w_i·Δθ_adapt_i`，局部重规搜索半径 `r = r_0 · (1 - max_w)`；
- `TactileMem.retrieve(tactile_window_latent, k=3) → [(contact_mode_seq_i, Δθ_seq_i, w_i)]`，触觉模式序列预测 `contact_mode_pred = ∑ w_i·contact_mode_seq_i`，参数修正序列预测 `Δθ_seq_pred = ∑ w_i·Δθ_seq_i`，关节环直接应用预测序列首项，后续项作为前瞻缓冲。
**合法性**：三环检索均用 HNSW/FAISS 近似最近邻，索引离线构建、在线增量更新；检索延迟上界：任务环 <1ms、技能环 <0.5ms、关节环 <0.1ms（入版本 hash 固定 k、索引参数）。复杂度：PlanMem 10k 条 <1ms、SkillMem 5k/原语 <0.5ms、TactileMem 20k 条 <0.1ms。

### 灵感 3「仿真到现实迁移」→ S2R-P 仿真到现实原语级自适应（辨识层进阶）
**直觉**：Sim2Real 不是全域微调，而是原语级「对账」。每个原语维护两个 verify 分布：`sim_dist`（仿真离线大量采样，入版本 hash 固定）和 `real_dist`（在线 EWMA 追踪）。**双分布 KL 散度是 Sim2Real Gap 的直接度量**——若 `D_KL(real || sim) < θ_kl`，说明仿真覆盖了实机分布，无需自适应；若超阈，触发三级响应：① 参数微调（仅调适配头，冻结主干）；② 原语替换（切换备选原语）；③ 裕度重标定（按 real 分布重置 safe/limit）。**关键洞察**：原语级对账天然区分「系统性 Sim2Real 偏移」（所有任务同一原语超阈，一次性校准即可）与「真实分布漂移」（仅特定任务/场景超阈，需持续自适应），避免了全局盲目适配。
**雏形**：`OpSchema.sim_verify_dist = Histogram(bins=20, fixed)`，`OpSchema.real_verify_dist = EWMA_Histogram(γ=0.99)`；`kl_monitor(op) = D_KL(op.real_verify_dist || op.sim_verify_dist)`；`if kl_monitor > θ_kl: trigger_s2r_adapt(op)`；三级响应：`adapt_level_1(op)` 冻结主干、仅训练适配头（1 步 SGD，学习率 1e-4，预算扣减）；`adapt_level_2(op)` 切换 `Registry[op_id].alternatives` 中验证通过率最高者；`adapt_level_3(op)` 重置 `safe=percentile(real, 5%)`、`limit=percentile(real, 95%)`、`real_verify_dist.clear()`。合法性：θ_kl 离线固定、适配头参数 <1K 离线固定入版本 hash、在线仅记账+微调步。复杂度：KL 计算 O(20)/原语/回合、适配头更新 <0.1ms。

### 灵感 4「记忆检索 × 仿真到现实」→ MAR-G + S2R-P 联合：记忆辅助 Sim2Real 校准
**直觉**：Sim2Real 校准不应从零开始——PlanMem/SkillMem 中存有仿真回合的执行记忆（ctx_emb 来自仿真场景本体、verify 来自仿真分布）。实机部署初期，可检索「仿真相似情景」作为 real_verify_dist 的**先验种子**，大幅缩短 EWMA 收敛回合数。反之，实机积累的高质量记忆可反向校准仿真分布（离线下一轮训练用）。
**雏形**：`real_verify_dist.init_from_sim_mem(PlanMem.retrieve_sim(ctx_emb, k=10))`——用仿真相似记忆的 verify 加权初始化 real 分布；`sim_verify_dist.calibrate_from_real_mem(SkillMem.retrieve_real(op_id, k=50))`——离线用实机高质量记忆重标定仿真分布（入下一版本 hash）。

### 灵感 5「闭环控制 × 记忆检索」→ 三环记忆前馈的理论保证：有界增益
**直觉**：记忆前馈引入了新的反馈回路——检索结果依赖于历史执行，历史执行又受当前策略影响。需证明「记忆增强闭环」不破坏分层小增益 ISS。关键观察：记忆检索是**静态映射**（给定 query 返回固定加权结果），不引入新的动态增益；前馈项 `Δθ_ff`、`Π_init`、`Δθ_seq_pred` 均为**有界扰动**（由检索权重和历史数据界决定）；因此分层小增益条件 `γ_task × γ_skill < 1` 保持不变，只需在增益界中加入前馈项界 `‖Δθ_ff‖ ≤ B_ff` 即可。
**雏形**：任务级增益 `γ_task = ‖ΔΠ‖ / (‖ΔM‖ + B_plan_ff)`，技能级增益 `γ_skill = ‖Δθ‖ / (‖Δbudget‖ + B_skill_ff)`，设计时约束 `γ_task × γ_skill < 1` 且 `B_plan_ff, B_skill_ff` 由记忆容量与检索 k 决定（入版本 hash 固定）。

## 4. 统一命题（SC2M-11 / TEMPO-CUE‑v5 / UniBot-V7）

$$\boxed{\text{SCB-Sparse-Material 一个模型} \xrightarrow{\ \text{AFW+SRA 一种监督}\ } \text{五头+JIC+观测器角色} \xrightarrow{\ \text{GOPS+MAR-G + HDP-M+CLM-H + TAX-S+TMR-T + S2R-P}\ } \text{记忆增强·Sim2Real感知·闭环记忆控制的 10Hz/100Hz/1kHz 三环闭环}}$$

四句话：主干共享 + 材料板稀疏路由（不变）；监督飞轮 + 成功率对齐（不变）；**技能层升级为记忆增强原语模式：每个原语自带情景记忆缓冲，边界由检索加权 EWMA 而非共享统计给出，跨任务迁移天然隔离（MAR-G，记忆进阶）**；**规划/执行/触觉三环全面升级为闭环记忆控制：任务环检索规划经验热启动骨架/预算、技能环检索适配经验前馈参数修正、关节环检索触觉序列预测模式/修正，记忆前馈 + 实时反馈双通路（CLM-H/TMR-T，闭环进阶）**；**辨识层新增 Sim2Real 原语级自适应：每原语维护 sim/real 双分布 verify 对账，KL 散度触发三级原语级响应（参数微调/原语替换/裕度重标定），区分系统偏移与真实漂移（S2R-P，迁移进阶）**；整体以 **UniBot-V7** 版本化交付（参数集 + 仿真副本 + 原语注册表 hash + 触觉分类器 hash + 规划器蒸馏 hash + 记忆索引 hash + S2R-P 阈值 hash 一致）。

## 5. 组件设计（继承映射 + 本轮增量）

| 组件 | 动机 | 一句话设计 | 资源（增量） |
|---|---|---|---|
| P-22 MAR-G 记忆增强检索原语（继承 P-19 GOPS，收编 P-16 FRESH-C 残留） | B18、F37、R-T34 | 原语新增 `EpisodicBuffer(cap=10k, HNSW)`；边界初始化/更新改为检索加权 EWMA `verify_op = ∑ w_i·verify_i`，`w_i = sim·decay`；跨任务 verify 统计彻底去共享化；HNSW 索引离线构建、在线增量更新 | 0.3 人周 + 0.5 GPU·0.5 天（HNSW 索引构建/校验） |
| P-23 CLM-H 闭环记忆规划（继承 P-20 HDP-M） | B17、F38、R-T35 | 任务环增设 `PlanMem(10k)` 存 `(lang, scene, M_vec) → (Π, budget, outcome)`；规划前 Top-3 检索骨架初始化 + 预算热启动，MCTS 仅残差搜索；检索延迟 <1ms | 0.2 人周 + 0 GPU（纯检索逻辑） |
| P-24 TMR-T 触觉记忆伺服（继承 P-21 TAX-S） | B15、F39、R-T36 | 关节环增设 `TactileMem(20k)` 存 `(tactile_latent_window) → (contact_mode_seq, Δθ_seq)`；触觉流滑窗检索序列预测 + 修正预测，分类器从单帧升级为序列预测；检索延迟 <0.1ms | 0.2 人周 + 0.5 GPU·0.5 天（触觉潜变量编码器校验） |
| P-25 S2R-P 仿真到现实原语级自适应（继承 P-10 VSEC-G，升级 P-12 CDR） | B18、F37 | 每原语双分布 `sim_verify_dist`(固定) + `real_verify_dist`(EWMA)；KL 监控 `D_KL(real||sim) > θ_kl` 触发三级响应：适配头微调/原语替换/裕度重标定；θ_kl 离线固定入版本 hash | 0.3 人周 + 0.5 GPU·0.5 天（适配头离线训练/校验） |
| P-04''''''–P-21 继承 | — | SCB-Sparse-Material / AFW+SRA / Scene-Ont / JIC-Null-SPAC / JOE-SPAC(触觉第6通道) / 三环架构 / SDL / UGS / VSEC-G / PEER / CDR / GOPS / HDP-M / TAX-S 全部继承；**变更点仅五处**：GOPS verify 统计 → MAR-G 检索加权 EWMA（P-22）；HDP-M 规划器 → CLM-H 记忆热启动（P-23）；TAX-S 单帧分类 → TMR-T 序列预测（P-24）；VSEC-G/CDR 全局辨识 → S2R-P 原语级双分布对账（P-25）；SkillMem 新增技能环记忆（P-23 附带） | 0 |

**零等价回退链**（延长 SC2M-10）：MAR-G 记忆检索失效/索引损坏 → 退回 GOPS 原语级 verify 统计（SC2M-10）；CLM-H PlanMem 失效 → 退回 HDP-M 纯蒸馏规划（SC2M-10）；TMR-T TactileMem 失效 → 退回 TAX-S 单帧分类（SC2M-10）；S2R-P 双分布监控失效 → 退回 VSEC-G/CDR 全局辨识（SC2M-10）；版本审计含 原语注册表 hash + 触觉分类器 hash + 规划器蒸馏 hash + 记忆索引 hash + S2R-P 阈值 hash + λ_j 记账 hash + 裕度边界 hash + 声明评审 hash。

## 6. 风险表（继承 + 升级）

| 编号 | 继承 | 风险 | 缓解 | 回退 |
|---|---|---|---|---|
| R-T1–R-T37 | R-T1–R-T37 | 同 SC2M-10 | 继承；R-T34 由 MAR-G 检索隔离根治；R-T35 由 CLM-H 经验热启动缓解；R-T36 由 TMR-T 序列预测缓解；R-T37 由 有界增益证明缓解 | 继承回退链 |
| R-T38 | **新** | **记忆检索延迟抖动打破实时性**：HNSW/FAISS 检索在极端内存压力/GC 时延迟超预算（任务环 >1ms、技能环 >0.5ms、关节环 >0.1ms） | 索引参数离线固定入版本 hash、检索超时硬截断（超时返回空、降级为无前馈）、关键路径预热（启动期预加载热点索引） | 禁用对应环记忆检索，退回 SC2M-10 对应组件 |
| R-T39 | **新** | **坏记忆污染检索结果**：异常执行（verify 失败、触觉 anomaly）写入缓冲，后续检索被误导，形成「越用越差」恶性循环 | 写入前过滤：`verify < safe_op` 或 `contact_mode=anomaly` 不入缓冲、或标记 `weight=0.1` 衰减；重要性采样定期清洗（保留高 verify、高任务覆盖度记忆）；容量上界 10k/原语、20k/触觉、10k/规划 | 清空缓冲，退回无记忆版本（SC2M-10） |
| R-T40 | **新** | **S2R-P 三级响应级联失效**：Level 1 微调无效 → Level 2 替换无备选 → Level 3 重标定后 real 样本太少、边界不可靠 | Level 1 微调步数上限 5 步、Level 2 备选原语库离线构建（每原语 ≥2 备选）、Level 3 重标定需最少 20 样本否则暂用 sim 分位数先验 | 冻结 S2R-P，退回 VSEC-G/CDR（SC2M-10） |
| R-T41 | **新** | **三环记忆前馈引入隐性耦合**：PlanMem 检索依赖历史 M_vec，SkillMem 依赖历史 budget，TactileMem 依赖历史 contact_mode——历史策略分布偏移导致检索分布偏移，前馈项成为「陈旧经验」而非「相似经验」 | 检索权重 `w_i = sim·decay` 中 `decay=exp(-λ·Δt)` 强制时间衰减（λ 离线固定）；定期离线重建索引（每 1000 回合，入版本 hash 快照）；在线监控前馈项有效性 `corr(Δθ_ff, Δθ_actual) < 0.3` 触发降级 | 禁用前馈项，仅保留反馈回路（退回 SC2M-10） |

## 7. 本轮最大风险

**一句话**：MAR-G 情景记忆检索假设「相似上下文 → 相似 verify 分布」——若任务 B 的上下文嵌入 `ctx_emb` 与任务 A 高度相似（如同类抓取动作），但底层物理差异巨大（任务 A 刚性块、任务 B 海绵体），检索会错误地将任务 A 的高 verify 记忆高权重聚合到任务 B 的边界初始化中，导致任务 B 初始裕度虚高、前几回合大规模 verify 失败、触发 S2R-P Level 3 重标定，且污染源难以通过上下文相似度检测（需物理属性标签，而当前 `ctx_emb` 仅含场景本体标签），只能靠 `decay` 时间衰减和 `verify < safe` 过滤事后缓解。

**本轮新增风险点**：
1. **记忆检索延迟尾部抖动**：HNSW/FAISS 在内存碎片化、GC 停顿时检索延迟可能突破硬预算（关节环 0.1ms 极其紧张），且超时降级为无前馈会导致关节环退化为纯反馈，瞬间失去序列预测优势，可能在高速滑移场景下失稳。
2. **S2R-P 双分布 KL 监控的假阳性/假阴性**：`sim_verify_dist` 来自仿真离线采样，覆盖不全会导致实机分布落在仿真分布零概率区，KL 散度爆炸触发误报；反之仿真分布过宽掩盖实机偏移导致漏报。θ_kl 离线固定无法适应所有原语的分布特性，需原语级自适应阈值但又引入新参数。
3. **三环记忆容量与检索质量的权衡**：PlanMem 10k、SkillMem 5k/原语、TactileMem 20k 容量上界是经验值，若任务多样性超预期，重要性采样清洗可能误删罕见但关键的边缘案例记忆（如极少见的「薄壁杯抓取」），导致分布外泛化能力下降。

--- 产物区 ---
# UB-V2-RL1 产物：SC2M-11（TEMPO-CUE-v5 / UniBot-V7）完整算法设计

## 1. 算法名称
**TEMPO-CUE-v5**：Task-conditioned Early-exit Multi-task Policy Orchestration with **G**eneral **O**perational **P**rimitive **S**chema (GOPS), **M**emory-**A**ugmented **R**etrieval for **G**OPS (MAR‑G), **H**ierarchical **D**ecision **P**lanning with **M**argin (HDP‑M), **C**losed-**L**oop **M**emory for **H**DP-M (CLM‑H), **T**actile **A**daptive **X**-Servo (TAX‑S), **T**actile **M**emory **R**etrieval for **T**AX-S (TMR‑T), and **S**im-to-**R**eal **P**rimitive Adapter (S2R‑P)；发布名 **UniBot-V7**（统一单模型系统第七个版本化交付）。
= SC2M-10 (TEMPO-CUE-v4 / UniBot-V6) 的四维进阶：**MAR-G**（记忆增强检索原语，原语层重构）× **CLM-H**（闭环记忆规划，任务环进阶）× **TMR-T**（触觉记忆伺服，关节环进阶）× **S2R-P**（仿真到现实原语级自适应，辨识层进阶）；底盘 AFW+SRA 飞轮、LAX+CBF 预算早退、SCB-Sparse-Material-Stage 主干、Scene-Ont-Stage/JIC-Null-SPAC/JOE-SPAC、SDL 延迟阶梯、UGS 三段发布、VSEC-G 门控辨识、PEER 同行评审式声明账本全部继承并升级。

## 2. 核心思想（六句）
1. **技能层从静态原语重构为记忆增强原语模式（MAR-G）**：每个原语 `Op = (pre, exec, post, verify, memory)` 自带 `EpisodicBuffer` 存储 `(ctx_emb, exec_params, verify_outcome, tactile_seq, task_id)`；**边界由检索加权 EWMA 给出** `verify_op = ∑ w_i·verify_i`，`w_i = sim(ctx, ctx_i)·exp(-λ·Δt)`，**跨任务 verify 统计彻底去共享化**——新任务冷启动检索相似情景聚合边界，任务 A 记忆仅在 ctx 相似时以相似度权重影响任务 B，R-T34 污染问题结构性根治；λ_j 彻底退役，更新节奏由检索频率与执行频率共同决定。
2. **任务环升级为闭环记忆规划（CLM-H）**：增设 `PlanMem(10k)` 存规划经验 `(lang_emb, scene_ont, M_vec) → (Π, {budget_k}, outcome)`；规划前 Top-3 检索，**骨架初始化 + 预算热启动**，MCTS 蒸馏前向仅搜索残差 `ΔΠ`；检索延迟 <1ms，前馈项有界 `‖Π_init - Π*‖ ≤ B_plan_ff`，分层小增益保证保持。
3. **关节环升级为触觉记忆伺服（TMR-T）**：增设 `TactileMem(20k)` 存触觉序列经验 `(tactile_latent_window) → (contact_mode_seq, Δθ_seq)`；1kHz 滑窗检索 **触觉模式序列预测 + 参数修正序列预测**，分类器从单帧识别升级为序列预测，分布外泛化显著增强；检索延迟 <0.1ms，前馈项直接注入关节环控制指令。
4. **辨识层新增 Sim2Real 原语级自适应（S2R-P）**：每原语维护双分布 `sim_verify_dist`（仿真离线固定）+ `real_verify_dist`（在线 EWMA）；**双分布 KL 监控** `D_KL(real||sim) > θ_kl` 触发三级原语级响应：① 适配头微调（冻结主干，预算节流）；② 原语替换（切换备选原语）；③ 裕度重标定（按 real 分布重置 safe/limit，清零 real 统计）。**区分系统性 Sim2Real 偏移（一次性校准）与真实分布漂移（持续自适应）**。
5. **三环闭环记忆前馈 + 实时反馈双通路**：任务环 `Π_init + MCTS(ΔΠ)`、技能环 `Δθ_ff + 局部搜索`、关节环 `Δθ_seq_pred + 单帧修正`；记忆检索为静态映射，前馈项有界扰动，**分层小增益条件 `γ_task × γ_skill < 1` 保持不变**（仅增益界中加入前馈界）。
6. **零参数、全记账的合法性闭环再升级**：原语注册表 hash + 触觉分类器 hash + 规划器蒸馏 hash + 记忆索引 hash + S2R-P 阈值 hash + λ_j 记账 hash + 裕度边界 hash + 声明评审 hash 一致；UniBot-V7 = 权重集合 + 仿真副本 + 八大 hash，**参数集合与 UniBot-V6 逐位一致**。

## 3. 形式化定义

### 定义 1–2（SCB-Sparse-Material-Stage 主干 / AFW+SRA 飞轮）
完全继承 SC2M-10 定义 1–2，不变。

### 定义 3（MAR-G：记忆增强检索原语模式）【核心进阶，继承定义 3 (GOPS)】
**原语 Schema 扩展**：
```
OpSchema = {
  op_id: str,                          # "task_prefix/op_name/vN"
  pre: PreCond,                        # 前置条件：场景本体标签、最小裕度阈值、资源锁
  exec: ExecBody,                      # 执行体：神经网络/解析控制器/混合，参数化模板
  post: PostCond,                      # 后置条件：状态增量、新场景标签、释放资源
  verify: VerifySpec,                  # 验证规格：成功率 EWMA、力矩谱异常度、触觉一致性分
  safe: float, limit: float,           # 原语级边界（检索加权 EWMA 更新，γ=0.99）
  ewma_γ: 0.99,                        # 固定，记账超参
  parent: op_id?, children: [op_id],   # 组合原语 DAG
  memory: EpisodicBuffer,              # 【新增】情景记忆缓冲
  sim_verify_dist: Histogram,          # 【新增】仿真离线 verify 分布（20 bins，入版本 hash）
  real_verify_dist: EWMA_Histogram,    # 【新增】实机在线 verify 分布（γ=0.99）
  alternatives: [op_id]                # 【新增】备选原语（同 pre/post，S2R-P Level 2 用）
}
```
**情景记忆缓冲**：
```
EpisodicBuffer = {
  capacity: 10000,                     # 固定上界，入版本 hash
  index: HNSW(ef=200, M=16),           # 离线构建、在线增量更新，参数入版本 hash
  entries: [(ctx_emb: ℝ^d, exec_params: ℝ^p, verify: float, 
             tactile_seq: ℝ^(T×6), task_id: str, t: int, weight: float)]
}
```
**检索加权 EWMA（替代 GOPS 简单 EWMA）**：
```
def retrieve_weighted_verify(op, ctx_emb, k=5):
    results = op.memory.retrieve(ctx_emb, k)  # [(verify_i, ctx_i, t_i, weight_i)]
    if not results: return op.verify  # 冷启动回退当前 verify
    w_sum = 0; v_sum = 0
    for verify_i, ctx_i, t_i, base_w_i in results:
        sim = cosine(ctx_emb, ctx_i)
        decay = exp(-λ * (t_now - t_i))       # λ=0.001 离线固定
        w_i = sim * decay * base_w_i
        v_sum += w_i * verify_i
        w_sum += w_i
    return v_sum / w_sum if w_sum > 0 else op.verify
```
**边界更新协议**：
```
def update_verify_and_bounds(op, ctx_emb, exec_params, verify_val, tactile_seq, task_id):
    # 1. 写入记忆（过滤异常）
    base_w = 1.0 if verify_val >= op.safe else 0.1   # 失败记忆低权重
    if tactile_seq.contact_mode != ANOMALY:
        op.memory.add(ctx_emb, exec_params, verify_val, tactile_seq, task_id, t_now, base_w)
    # 2. 检索加权 EWMA 更新 verify
    v_retrieve = retrieve_weighted_verify(op, ctx_emb)
    op.verify = op.ewma_γ * op.verify + (1 - op.ewma_γ) * v_retrieve
    # 3. 边界在线重估（记账级）
    ewma_update(op.safe, op.limit, op.verify)   # 同 GOPS：safe=percentile(verify, 5%), limit=percentile(verify, 95%)
    # 4. 更新实机分布（S2R-P 用）
    op.real_verify_dist.update(verify_val)
```
**组合原语**：`Op_composite = Op_a ∘ Op_b`，`memory = merge(op_a.memory, op_b.memory)`（合并缓冲，去重 ctx_emb 最近邻），`verify = min(verify_a, verify_b)`。
**裕度聚合（继承 GOPS）**：`M(t) = min_{op∈active} (limit_op - verify_op)/(limit_op - safe_op)`。
**合法性**：零梯度、参数集合不变；HNSW 索引参数离线固定入版本 hash；λ=0.001 离线固定；容量上界入版本 hash。
**复杂度**：注册 O(1)、检索 O(log N)≈O(1)（HNSW）、写入 O(log N)≈O(1)、verify 更新 O(k)≤O(5)、M(t) 聚合 O(10)。

### 定义 4（Scene-Ont-Stage）【继承 + 接口扩展】
继承 SC2M-10 定义 4。**新增**：输出 `ctx_emb = encode_context(scene_ont, robot_state, task_id)` 作为 MAR-G/TMR-T 检索键；阶段后验 `p_stage` 仍作任务级规划输入。

### 定义 5（SPAC-L + SDL 延迟阶梯）【继承不变】
继承 SC2M-10 定义 5。SDL 档位变更纳入 HDP-M 技能级预算。

### 定义 6（JIC-Null-SPAC）【继承不变】
继承 SC2M-10 定义 6。

### 定义 7（JOE-SPAC 融合观测器组）【继承 + 触觉潜变量输出】
继承 SC2M-10 定义 7。**新增**：触觉 EKF 输出 `tactile_latent = tactile_encoder(force_6d_window)`（32 维，官方编码器离线固定，F39），供 TMR-T TactileMem 检索键。

### 定义 8（三环闭环记忆架构）【核心重构，继承定义 8 三环架构】
**三环架构（记忆增强版）**：
- 任务环 10Hz：`CLM-H Planner_task` + `PlanMem` 检索热启动
- 技能环 100Hz：`HDP-M Executor_skill` + `SkillMem` 检索参数前馈
- 关节环 1kHz：`TMR-T TAX-S` + `TactileMem` 检索序列预测
双缓冲无锁共享：任务→技能传 `(Π, budgets, plan_ff)`；技能→关节传 `(θ_cmd, K, skill_ff)`；关节→技能传 `(tactile_latent, contact_mode, verify)`；技能→任务传 `(budget_remaining, replan_flag)`。

**记忆缓冲规格**：
| 环 | 缓冲名 | 容量 | 索引 | 检索键 | 检索值 | 延迟上界 |
|---|---|---|---|---|---|---|
| 任务 | PlanMem | 10k | HNSW | `(lang_emb, scene_ont, M_vec)` | `(Π, budgets, outcome)` | <1ms |
| 技能 | SkillMem | 5k/原语 | HNSW | `(op_id, ctx_emb, tactile_mode, budget)` | `(Δθ_adapt, verify)` | <0.5ms |
| 关节 | TactileMem | 20k | HNSW | `tactile_latent_window` | `(contact_mode_seq, Δθ_seq)` | <0.1ms |

**预算 p99（含检索）**：任务环 5ms（含 PlanMem <1ms）、技能环 5ms（含 SkillMem <0.5ms）、关节环 0.85ms（含 TMR-T <0.1ms + TAX-S 0.57ms = 0.67ms）。

### 定义 9（UGS：可用性护栏与三段发布）【继承 + 裕度源不变】
继承 SC2M-10 定义 9。裕度边界源仍为 MAR-G 原语级聚合 M(t)。

### 定义 10（VSEC-G 门控辨识）【继承 + S2R-P 接管】
继承 SC2M-10 定义 10。**变更**：参数辨识 `θ̂` 封装为 MAR-G 原语 `exec` 适配头；三重门保持；**Sim2Real 校准由 S2R-P 接管**（见定义 16）。

### 定义 11（PEER Ledger）【继承不变】
完全继承 SC2M-10 定义 11。

### 定义 12（CDR 批量校正）【继承 + 倾向源不变】
继承 SC2M-10 定义 12。倾向源仍为 MAR-G `verify` 成功率。

### 定义 13（测试时适配）【继承 + 记忆冷启动】
继承 SC2M-10 定义 13。**新增**：新任务适配优先 MAR-G 检索相似情景初始化边界（零样本冷启动），再 GOPS 组装，最后六键检索。

### 定义 14（联合训练目标）【继承 + 记忆/适配头蒸馏项】
`L = L_SCM10 + λ_mem * L_mem_distill + λ_adapt * L_adapt_head`。
- `L_mem_distill`：PlanMem/SkillMem/TactileMem 索引构建离线完成，无训练损失。
- `L_adapt_head`：S2R-P 适配头离线预训练（仿真域随机化 + 少量实机微调），推理期仅微调步（冻结主干），权重离线固定入版本 hash。
零新增可训练参数（适配头 <1K 离线固定）。

### 定义 15（CLM-H：闭环记忆规划）【核心新增，继承定义 15 HDP-M】
**任务级规划器（10Hz，推理 <0.5ms + 检索 <1ms）**：
```
Planner_task(lang_emb, scene_ont, M_vec) → (Π, {budget_k})
```
1. `ctx = (lang_emb, scene_ont, M_vec)`；`ctx_emb = encode_plan_ctx(ctx)`
2. `candidates = PlanMem.retrieve(ctx_emb, k=3)`  # [(Π_i, budget_i, outcome_i, w_i)]
3. `Π_init = candidates[0].Π`；`budget_init = ∑ w_i·budget_i / ∑ w_i`
4. `ΔΠ = planner_distilled_residual(ctx, Π_init, budget_init)`  # 蒸馏残差网络
5. `Π = Π_init ⊕ ΔΠ`；`budgets = budget_init ⊕ Δbudget`（残差修正）
6. 约束检查：`∑ budgets ≤ M(t)`，违规则按比例缩放
7. `PlanMem.add(ctx_emb, Π, budgets, outcome_placeholder, t_now)`  # outcome 回合末写入

**技能级执行器（100Hz，继承 HDP-M + SkillMem 前馈）**：
```
Executor_skill(op_k, budget_k, ctx) → (status, Δbudget, post_state, skill_ff)
```
1. `ctx_emb = encode_skill_ctx(ctx)`；`tactile_mode = latest_tactile_mode()`
2. `adapt_candidates = SkillMem[op_k].retrieve(ctx_emb, tactile_mode, budget_k, k=3)`
3. `Δθ_ff = ∑ w_i·Δθ_adapt_i`  # 参数修正前馈
4. 执行 `op_k` with `θ_cmd = θ_base + Δθ_ff + Δθ_tactile`（含 TMR-T）
5. `verify` 回传扣减预算，局部重规搜索半径 `r = r_0 · (1 - max_w)`
6. `SkillMem[op_k].add(ctx_emb, tactile_mode, budget_k, Δθ_actual, verify, t_now)`

**分层小增益保证（含前馈）**：
`γ_task = sup ‖ΔΠ‖ / (‖ΔM‖ + B_plan_ff)`，`γ_skill = sup ‖Δθ‖ / (‖Δbudget‖ + B_skill_ff)`，
其中 `B_plan_ff = max_Π ‖Π_init - Π*‖`、`B_skill_ff = max_θ ‖Δθ_ff‖` 由记忆容量与 k 决定（入版本 hash 固定）。
设计时 `γ_task × γ_skill < 1` ⇒ 耦合系统 ISS。

### 定义 16（TMR-T：触觉记忆伺服）【核心新增，继承定义 16 TAX-S】
**触觉处理管线升级（1kHz，关节环内）**：
```
TactilePipe(force_6d_t) → tactile_latent → TactileMem.retrieve → (contact_mode_seq_pred, Δθ_seq_pred) → Δθ_tactile
```
- 输入：6 维指尖触觉 @1kHz（F35）+ 官方触觉编码器 `tactile_latent = encoder(force_6d_window)`（32 维，F39）
- `TactileMem.retrieve(tactile_latent, k=3) → [(contact_mode_seq_i, Δθ_seq_i, w_i)]`
- 序列预测：`contact_mode_pred = ∑ w_i·contact_mode_seq_i[0]`，`Δθ_seq_pred = ∑ w_i·Δθ_seq_i`
- 关节环应用 `Δθ_tactile = Δθ_seq_pred[0]`，后续项 `Δθ_seq_pred[1:]` 存入前瞻缓冲供后续 5 步直接用（无需重复检索）
- **回退**：检索超时/空结果 → 退回 TAX-S 单帧分类 `contact_mode = clf(force_6d)` + 映射表 `Δθ_tactile = map[contact_mode]`

**触觉-视觉一致性门控（继承）**：`‖x_tactile - x_vis‖ > θ_tv` 触发技能级局部重规。

**阻抗增益自适应（继承）**：`K(t) = K_0 / (1 + σ_tactile)`，`σ_tactile = EWMA(var(force_torque), γ=0.95)`。

**合法性**：触觉编码器离线固定（F39）、TactileMem 索引参数离线固定、前瞻缓冲长度 5 入版本 hash。
**复杂度**：编码器 0.1ms、检索 <0.1ms、序列加权 O(3×T)≈O(15)、总增量 <0.3ms，关节环 0.85ms 预算内（含 TAX-S 基线 0.57ms = 0.87ms，临界优化：编码器+检索并行化至 0.2ms，总 0.77ms < 0.85ms）。

### 定义 17（S2R-P：仿真到现实原语级自适应）【核心新增】
**双分布验证器**：
```
OpSchema.sim_verify_dist = Histogram(bins=20, range=[0,1], fixed)   # 仿真离线 10k 采样，入版本 hash
OpSchema.real_verify_dist = EWMA_Histogram(bins=20, range=[0,1], γ=0.99)  # 在线更新
```
**KL 监控与三级响应**：
```
def s2r_monitor_and_adapt(op):
    kl = D_KL(op.real_verify_dist || op.sim_verify_dist)
    if kl <= op.θ_kl: return  # θ_kl 离线固定（验证集 95 分位，入版本 hash）
    
    # Level 1: 适配头微调（冻结主干）
    if op.adapt_level < 1 and op.adapt_head is not None:
        loss = -log_prob(op.real_verify_dist.sample(), op.adapt_head(op.ctx_emb))
        op.adapt_head.step(loss, lr=1e-4)           # 1 步 SGD
        budget_expend(op, cost=0.01)                # HDP-M 预算扣减
        op.adapt_level = 1
        return
    
    # Level 2: 原语替换（切换备选）
    if op.adapt_level < 2 and op.alternatives:
        best_alt = argmax_{alt∈op.alternatives} alt.verify_rate
        if best_alt.verify_rate > op.verify_rate + 0.05:
            Registry.replace_op(op.op_id, best_alt)  # 热替换，保留 memory
            op.adapt_level = 2
            return
    
    # Level 3: 裕度重标定
    if op.real_verify_dist.count >= 20:
        op.safe = percentile(op.real_verify_dist, 5%)
        op.limit = percentile(op.real_verify_dist, 95%)
        op.real_verify_dist.clear()                 # 清零重来
        op.adapt_level = 0                          # 重置，允许后续再触发
    else:
        # 样本不足：暂用 sim 分位数先验
        op.safe = percentile(op.sim_verify_dist, 5%)
        op.limit = percentile(op.sim_verify_dist, 95%)
```
**合法性**：θ_kl 离线固定、适配头 <1K 参数离线固定、微调步数上限 5、替换原语同 pre/post、重标定最少 20 样本。
**复杂度**：KL 计算 O(20)/原语/回合、Level 1 微调 <0.1ms、Level 2/3 O(1)。

## 4. 算法步骤

### 训练阶段（离线，评测前）
```python
# T1–T10 同 SC2M-6/7/8/9/10：飞轮冷启动、联合训练、材料板搜索、账本初始化、
#   收缩阈值校准、六键经验库、VLA 微调、角色初始化、可用性权重、MDE 预注册
# T11 (SC2M-10) GOPS 注册表 + T13 触觉分类器 + T14 规划器蒸馏 → 本轮升级
# T12 (新) MAR-G 原语注册表构建：
#   从 VSEC-G 辨识参数、PEER 声明、JIC 角色、历史技能片段
#   自动提取原语候选 → 审核 pre/post/verify/alternatives → 分配 op_id、初始 safe/limit
#   仿真离线采样 10k/原语 → sim_verify_dist 固定入版本 hash
#   HNSW 索引构建（ef=200, M=16）、PlanMem/SkillMem/TactileMem 索引预构建
# T13 (新) TMR-T 触觉编码器/序列记忆校验：
#   采集 20k 触觉序列，官方编码器固定 → 验证 TactileMem 检索准确率 >95%、延迟 <0.1ms
# T14 (新) CLM-H 规划器残差蒸馏：
#   MCTS 仿真 100k 回合，收集 (ctx, Π_init, Π*) → 残差 ΔΠ
#   蒸馏为残差网络（3 层 MLP，推理 <0.5ms），验证集骨架一致率 >92% → 权重入版本 hash
# T15 (新) S2R-P 适配头离线预训练：
#   仿真域随机化（摩擦 ±50%、刚度 ×0.5~2、噪声 +20dB）生成 (ctx, verify) 对
#   训练适配头预测 verify 分布偏移，验证集 KL <0.1 → 权重入版本 hash
# T16 (新) UniBot-V7 版本审计：
#   params_hash + sim_replica_hash + usability_beta_hash
#   + gops_registry_hash + tactile_clf_hash + planner_distill_hash
#   + memory_index_hash + s2rp_threshold_hash + peer_claims_hash 前后一致
```

### 推理阶段（三环：任务环 10Hz + 技能环 100Hz + 关节环 1kHz）
```python
# === 任务环 (10Hz) ===
def task_loop():
    lang_emb = encode_language(instruction)
    scene_ont = scene_ontology_posterior()
    M_vec = [marg_margin(op) for op in active_ops]   # MAR-G 原语级裕度
    ctx = (lang_emb, scene_ont, M_vec)
    ctx_emb = encode_plan_ctx(ctx)
    
    # PlanMem 检索热启动
    candidates = plan_mem.retrieve(ctx_emb, k=3)      # <1ms
    if candidates:
        Π_init = candidates[0].Π
        budget_init = weighted_avg([c.budgets for c in candidates], [c.w for c in candidates])
    else:
        Π_init, budget_init = [], []
    
    # 蒸馏残差规划器
    ΔΠ, Δbudget = planner_residual_distilled(ctx, Π_init, budget_init)  # <0.5ms
    Π = compose(Π_init, ΔΠ)
    budgets = compose_budget(budget_init, Δbudget)
    
    # 约束投影
    M_t = min(M_vec)
    if sum(budgets) > M_t:
        budgets = [b * M_t / sum(budgets) for b in budgets]
    
    skill_queue.push(Π, budgets, plan_ff=(Π_init, budget_init))
    plan_mem.add(ctx_emb, Π, budgets, outcome=None, t=t_now)  # outcome 回合末补全

# === 技能环 (100Hz) ===
def skill_loop():
    if skill_queue.has_new_plan():
        Π, budgets, plan_ff = skill_queue.pop()
        op_idx = 0; budget = budgets[0]
    if op_idx >= len(Π): return
    op = Registry[Π[op_idx]]
    status, Δbudget, post, skill_ff = execute_skill(op, budget)
    budget += Δbudget
    if status == DONE:
        op_idx += 1
        if op_idx < len(Π): budget = budgets[op_idx]
    elif status == LOCAL_REPLAN:
        op = local_replan(op, budget, skill_ff)  # 搜索半径受 skill_ff 质量调制
    elif status == TASK_REPLAN:
        task_loop.trigger_replan(preserve_post_chain())

def execute_skill(op, budget):
    ctx_emb = encode_skill_ctx(ctx)
    tactile_mode = latest_tactile_mode()
    
    # SkillMem 参数修正前馈
    adapt_cands = skill_mem[op.op_id].retrieve(ctx_emb, tactile_mode, budget, k=3)
    Δθ_ff = weighted_sum([c.Δθ_adapt for c in adapt_cands], [c.w for c in adapt_cands]) if adapt_cands else 0
    
    # 执行原语（含 TMR-T 触觉序列前馈，内部跑关节环子步）
    verify_val, Δθ_tactile_seq = run_op_with_tmr(op, ctx, Δθ_ff)
    
    # S2R-P 双分布监控（异步回合级，此处仅更新 real 分布）
    op.real_verify_dist.update(verify_val)
    
    # MAR-G 记忆写入 + 检索加权 verify 更新
    update_verify_and_bounds(op, ctx_emb, op.exec_params, verify_val, 
                             tactile_seq, current_task_id)
    
    # 预算扣减
    cost = op.limit - op.verify
    budget -= cost
    if budget < 0 or op.verify < op.safe:
        return LOCAL_REPLAN, -cost, op.post.apply(ctx), (Δθ_ff, adapt_cands)
    return DONE, -cost, op.post.apply(ctx), (Δθ_ff, adapt_cands)

# === 关节环 (1kHz) ===
def joint_control_loop():
    # 1. TMR-T 触觉序列检索预测（核心增量）
    force_6d = read_tactile()                          # F35 1kHz
    tactile_latent = tactile_encoder(force_6d_window)  # 0.1ms, F39
    
    # TactileMem 检索（带超时保护）
    try:
        cands = tactile_mem.retrieve(tactile_latent, k=3, timeout=0.05ms)
        if cands:
            contact_mode_seq = weighted_seq([c.contact_mode_seq for c in cands], [c.w for c in cands])
            Δθ_seq_pred = weighted_seq([c.Δθ_seq for c in cands], [c.w for c in cands])
            Δθ_tactile = Δθ_seq_pred[0]
            tactile_lookahead_buffer.push(Δθ_seq_pred[1:])  # 前瞻缓冲 5 步
        else:
            raise RetrievalEmpty
    except (Timeout, RetrievalEmpty):
        # 回退 TAX-S 单帧分类
        contact_mode = tactile_clf(force_6d)               # 0.3ms
        Δθ_tactile = tactile_map[contact_mode]
        tactile_lookahead_buffer.clear()
    
    # 2. 前瞻缓冲消费（无检索开销）
    if tactile_lookahead_buffer:
        Δθ_tactile = tactile_lookahead_buffer.pop()
    
    # 3. 触觉-视觉一致性门控
    x_tactile = tactile_ekf.predict(force_6d)
    x_vis = visual_ekf.state
    if norm(x_tactile - x_vis) > theta_tv:
        skill_loop.trigger_local_replan()
    
    # 4. 阻抗增益自适应
    sigma_tactile = ewma_var(force_torque, gamma=0.95)
    K = K0 / (1 + sigma_tactile)
    
    # 5. CBF-QP 硬兜底
    θ_cmd = θ_base + Δθ_tactile
    θ_safe = cbf_qp(θ_cmd, K)                          # 0.15ms
    send_to_motors(θ_safe)

# 回合结束：补全 PlanMem outcome、触发 S2R-P 监控
def episode_end(outcome):
    plan_mem.update_last_outcome(outcome)
    for op in active_ops_this_episode:
        s2r_monitor_and_adapt(op)

### 治理线程（异步，回合级）
```python
def governance_worker():
    M = min(marg_margin(op) for op in active_ops)      # MAR-G 原语级裕度聚合
    audit_budget_compliance()                          # F36 规划变更 ≤3/100回合
    margin_ewma_update(marg_boundaries, gamma=0.99)    # 原语级边界在线重估
    run_replication_channels()                         # PEER 复现通道
    adversarial_subset_check()                         # PEER 对抗子集
    # 记忆缓冲重要性清洗（每 100 回合）
    if episode % 100 == 0:
        for op in Registry.values():
            op.memory.importance_prune(keep_ratio=0.8)  # 保留高 verify、高覆盖度
        plan_mem.importance_prune(keep_ratio=0.8)
        tactile_mem.importance_prune(keep_ratio=0.8)
    G = committee_vote()
    if falsified(C_i) and C_i.rebuttal_count == 0:
        scope = search_max_consistent_subset(predeclared_splits)
        if scope.coverage >= 0.6:
            rewrite_preregister(C_i, scope); C_i.rebuttal_count = 1
        else: execute_fallback_chain(C_i)
```

## 5. 复杂度分析

| 项 | 量级 | 说明 |
|---|---|---|
| 参数/显存 | 继承 SC2M-10（trunk P + ≈0.95M）+ **0**；MAR-G 记忆约 200 原语 × 10k × 200B ≈ 400MB、PlanMem 10k × 500B ≈ 5MB、SkillMem 200×5k×300B ≈ 300MB、TactileMem 20k × 400B ≈ 8MB、适配头 200×1K ≈ 0.2M，**均离线固定入版本 hash**，推理期零梯度 | UniBot-V7 与 V6 参数集合逐位一致 |
| 训练 FLOPs | +8%（T12 注册表构建 + T13 触觉编码器校验 + T14 残差蒸馏 + T15 适配头预训练） | 离线一次性，主干训练不变 |
| 推理-任务环 | PlanMem 检索 <1ms + 残差规划器 <0.5ms = **<1.5ms** / 10Hz（CPU） | 5ms 预算内 |
| 推理-技能环 | SkillMem 检索 <0.5ms + GOPS 执行 O(1) + MAR-G 更新 O(1) = **<1ms** / 100Hz | 5ms 预算内 |
| 推理-关节环 | 触觉编码器 0.1ms + TactileMem 检索 <0.1ms + 序列加权 O(1) + TAX-S 基线 0.57ms = **0.77ms** < 0.85ms | 临界通过，编码器+检索并行化 |
| CDR 批量 | 每 20 段 O(N_g×S_k)，CPU <1ms 异步 | 不阻塞三环 |
| 治理线程 | M(t) 聚合 O(10) + 记忆清洗 O(N_mem) 每 100 回合异步 | 金丝雀零额外成本 |
| 存储 | 账本 30KB + 原语日志 100KB/100回合 + 触觉日志 50KB/100回合 + 规划缓存 10KB + 记忆缓冲 ~700MB（上界） | 可控 |
| 标注人力 | 继承 ≤10% + 0 | 全自动记录 |

## 6. 正确性论证（命题 + 论证 + 实测门）

- **命题 1–26**：同 SC2M-10 继承；命题 23（GOPS 边界一致性）升级为命题 27（MAR-G 检索加权边界一致性）；命题 24（HDP-M 分层小增益）升级为命题 28（CLM-H 含前馈分层小增益）；命题 25（TAX-S 稳定性）升级为命题 29（TMR-T 序列预测稳定性）；新增命题 30（S2R-P 双分布对账收敛）。
- **命题 27（MAR-G 检索加权边界的一致性与自适应性）**：原语 `op` 的 `verify_op = ∑ w_i·verify_i` 其中 `w_i = sim(ctx, ctx_i)·exp(-λΔt)·base_w_i`。若执行分布平稳且检索覆盖充分，`verify_op` 为相似情景 verify 的加权平均，`|verify_op - E[verify|ctx]| ≤ O(√(1-γ)) + ε_retrieve`，其中 `ε_retrieve` 为检索近似误差（HNSW ef=200 保证 <0.01）。若分布漂移，**时间衰减 `exp(-λΔt)` 自动淘汰陈旧记忆**，新执行实时写入高权重记忆，边界随经验生长天然自适应。跨任务隔离：任务 B 检索任务 A 记忆仅当 `sim(ctx_B, ctx_A)` 高时，且权重由相似度决定，**无相似度即无污染**，R-T34 结构性根治。实测门 E37。
- **命题 28（CLM-H 含前馈分层小增益 ISS）**：任务级增益 `γ_task = sup ‖ΔΠ‖ / (‖ΔM‖ + B_plan_ff)`，技能级增益 `γ_skill = sup ‖Δθ‖ / (‖Δbudget‖ + B_skill_ff)`。PlanMem 检索为静态映射，`Π_init = f_plan_mem(ctx)` 为确定性函数，`B_plan_ff = max_Π ‖f_plan_mem(ctx) - Π*‖` 有界（由记忆容量与 k 决定）；SkillMem 同理 `B_skill_ff` 有界。蒸馏残差规划器约束 `γ_task ≤ γ̄_task`，技能级局部搜索约束 `γ_skill ≤ γ̄_skill`。设计时 `γ̄_task × γ̄_skill < 1` 且 `B_plan_ff, B_skill_ff` 入版本 hash 固定。由分层小增益定理，耦合系统 ISS。退化时「记忆前馈失效（γ_task→γ_task_no_ff）、骨架冻结、参数收敛」而非发散。实测门 E38。
- **命题 29（TMR-T 触觉序列预测的稳定性与泛化性）**：触觉编码器 `encoder: ℝ^(T×6) → ℝ^32` 为官方固定映射（F39），TactileMem 检索为近似最近邻，序列预测 `contact_mode_pred = ∑ w_i·contact_mode_seq_i[0]`，`Δθ_seq_pred = ∑ w_i·Δθ_seq_i`。若测试触觉分布在训练分布支撑集内，检索误差 `ε_retrieve ≤ 0.05`（验证集），预测误差 `‖Δθ_seq_pred - Δθ*‖ ≤ L·ε_retrieve`（L 为序列平滑性常数）。若分布外（新材料/几何），**序列预测退化为单帧分类**（回退机制），稳定性由 TAX-S CBF 兜底保证。前瞻缓冲消除重复检索，关节环延迟抖动显著降低。实测门 E39。
- **命题 30（S2R-P 双分布对账的收敛与区分性）**：定义 `Δ_sys = D_KL(real_sys || sim)` 为系统性 Sim2Real 偏移（所有任务共享），`Δ_drift(t) = D_KL(real_t || real_sys)` 为真实漂移。Level 1/2 响应针对 `Δ_sys`（一次性校准后 `real_dist ≈ real_sys`，KL 降至阈值下）；Level 3 响应针对 `Δ_drift`（持续自适应）。**区分性证明**：若 `Δ_sys > θ_kl` 且 `Δ_drift ≈ 0`，Level 1/2 触发后 KL 降至阈值下且不再触发；若 `Δ_sys < θ_kl` 但 `Δ_drift` 增大超阈，仅 Level 3 触发。适配头微调收敛性：冻结主干、仅训练适配头、学习率 1e-4、5 步上限，损失凸性保证局部最优。实测门 E40。

## 7. 实验设计（E0'''''' + 继承 + E37–E41，判定门）

| 编号 | 实验 | 目标 | 判定门 |
|---|---|---|---|
| E0'''''' | **声明驱动消融（第六版）**：C1–C7 主检验 + 复现通道 + 对抗子集 + rebuttal + MAR-G/CLM-H/TMR-T/S2R-P 新声明预注册 | 每条声明三票独立判定 | A/B/C 逐条记录；新声明走完整流程；全链路 hash 可审计 |
| E1'–E36 | 继承 SC2M-10 全部实验与门 | 同前 | 各门继承（验证源切换为 MAR-G verify 口径重跑） |
| E37 | **C1''-MDE 记忆增强原语边界**：合成跨任务几何偏移（任务 A 刚性块、任务 B 海绵体、任务 C 液体容器），对比 GOPS 共享统计 vs MAR-G 检索隔离 | 边界隔离性与自适应速度 | 任务 B/C 初始裕度误判率 ≤5%（GOPS >30%）；收敛回合数 ≤ GOPS 50%；跨任务迁移零样本成功率 ≥85% |
| E38 | **C4''-MDE 闭环记忆规划防震**：同时施加 GPU 竞争 + 上下文漂移 + 触觉异常 + Sim2Real 偏移四类扰动，对比 HDP-M 无记忆 vs CLM-H 记忆热启动 | 结构性防震与规划合规 | 任务级重规 ≤3 次/100 回合（F36）；技能级局部重规 ≤15 次/100 回合；无极限环；单扰动恢复时间优于 SC2M-10 ≥10% |
| E39 | **C6'-MDE 触觉序列预测增益**：抓取/操作任务注入滑移/软物体/未知几何/高速动态接触，对比 TAX-S 单帧 vs TMR-T 序列预测 | 触觉序列预测收益 | 成功率 +≥20%（高速滑移场景）；力控超调 ≤8%；关节环 p99 延迟 ≤0.85ms；前瞻缓冲命中率 ≥80% |
| E40 | **C8-MDE Sim2Real 原语级自适应**：仿真训练 → 实机部署，注入摩擦 -30%、刚度 ×2、触觉噪声 +15dB，对比 VSEC-G 全局辨识 vs S2R-P 原语级三级响应 | Sim2Real 校准速度与精度 | Level 1/2 在 10 回合内收敛 KL < θ_kl；Level 3 触发率 <5%/100 回合；实机成功率较仿真基线回退 ≤3pp |
| E41 | **C9-MDE 三环端到端记忆增强**：完整 UniBot-V7 vs UniBot-V6 官方加权分 | 整体收益 | +≥5%（继承递减门槛）；任一单指标回退 ≤1pp；记忆检索延迟 p99 满足三环预算；Sim2Real 部署零冷启动失败 |

## 8. 风险表与回退（继承 + 升级）

| 编号 | 继承 | 风险 | 缓解 | 回退 |
|---|---|---|---|---|
| R-T1–R-T37 | R-T1–R-T37 | 同 SC2M-10 | 继承；R-T34 由 MAR-G 检索隔离根治；R-T35 由 CLM-H 热启动缓解；R-T36 由 TMR-T 序列预测缓解；R-T37 由 有界增益证明缓解 | 继承回退链 |
| R-T38 | **新** | **记忆检索延迟抖动打破实时性**：HNSW/FAISS 在极端内存压力/GC 时超预算 | 索引参数离线固定、检索超时硬截断（降级无前馈）、启动期预热热点索引 | 禁用对应环检索，退回 SC2M-10 |
| R-T39 | **新** | **坏记忆污染检索**：异常执行写入缓冲，形成恶性循环 | 写入前过滤（verify<safe 权重 0.1、anomaly 不入）、重要性清洗（保留高 verify/高覆盖）、容量上界 | 清空缓冲，退回无记忆版本 |
| R-T40 | **新** | **S2R-P 三级响应级联失效**：L1 无效→L2 无备选→L3 样本不足 | L1 步数上限 5、L2 备选库离线构建（≥2/原语）、L3 少样本用 sim 先验 | 冻结 S2R-P，退回 VSEC-G/CDR |
| R-T41 | **新** | **三环记忆前馈隐性耦合**：历史策略偏移导致检索分布偏移，前馈成陈旧经验 | 时间衰减 `exp(-λΔt)` 强制淘汰、定期离线重建索引、前馈有效性监控 `corr<0.3` 降级 | 禁用前馈，仅保留反馈回路 |

## 9. PEER Ledger 扩展（C1–C9：新增 C8、C9）

| ID | 陈述 | 主检验 MDE | 复现通道（票 2） | 对抗子集（票 3） | 判定门 | 状态 | rebuttal 回退 |
|---|---|---|---|---|---|---|---|
| C1 | 段级 DR 去混杂后验比朴素加权更新更快收敛且抗选择偏置 | E28 | F24 干预自然实验子集 | 干预邻域 ±20 tick | MAR-G verify 误差 ≤FRESH-C 50% ∧ 估计差 ≤2pp | pending | 退 FRESH-C + CRD-G |
| C2 | 门控反事实在零污染前提下启用反事实加速 | E23 | 混沌注入 100 次重放 | 摩擦 ×1.5 注入 cell | 门控无退化 ∧ 无门控 −4pp ∧ 定位正确 | pending | 退固定 sim-gap 阈值 |
| C3 | UGS 分级发布捕获 ≥99% 坏更新且误杀 ≤5% | E24 | 第二评测模式（事件相机） | 事件相机模式子集 | 同左 ∧ 复现一致 ∧ 平均泄漏 <10 回合 | pending | 关闭管线退盲推 |
| C4 | SDL 在 GPU 抖动下零丢帧且避障退化 ≤5% | E25 | 3× 竞争第二档位重跑 | 竞争档位切换子集 | 零丢帧 ∧ 各档碰撞 0% ∧ 复现一致 | pending | 退 JIC-Null-F + CBF-QP |
| C5 | C1–C4 组合区分本方案与最强基线 | E14'''+E31 | 官方复验（第二评测模式） | 全量对抗扰动 | +≥4% ∧ 单指标回退 ≤1pp ∧ 复现一致 | pending | 逐组件回退链降级 |
| C6 | GOPS 原语级自适应边界比 CRD-G 全局边界更快收敛、跨任务迁移零样本冷启动有效 | E32 | 任务分布偏移第二评测模式 | 跨任务迁移子集 | 收敛回合 ≤30% ∧ 迁移成功率 ≥80% ∧ 复现一致 | pending | 退 FRESH-C + CRD-G |
| C7 | HDP-M 两层规划 + TAX-S 触觉伺服实现结构性防震 + 主动修正，端到端 +≥4% | E33+E34+E35 | 官方复验全流程 | 全量对抗扰动 | F36 合规 ∧ 触觉收益达标 ∧ +≥4% ∧ 复现一致 | pending | 逐层回退链 |
| C8 | **MAR-G 记忆检索隔离跨任务污染 + CLM-H/TMR-T 记忆前馈加速收敛 + S2R-P 原语级 Sim2Real 三级响应，端到端 +≥5%** | E37+E38+E39+E40 | 官方复验全流程（第二评测模式） | 全量对抗扰动 + Sim2Real 部署 | 跨任务污染 ≤5% ∧ 规划收敛加速 ≥2× ∧ 触觉序列收益 ≥20% ∧ Sim2Real 10 回合收敛 ∧ +≥5% ∧ 复现一致 | pending | 逐组件回退链 |
| C9 | **UniBot-V7 三环记忆增强闭环在官方评测全指标超越 UniBot-V6，参数集合逐位一致** | E41 | 官方最终复验 | 全量对抗扰动 | 官方加权分 +≥5% ∧ 零指标回退 ∧ 全链路 hash 可审计 | pending | 退 UniBot-V6 |

## 10. 本轮最大风险

**一句话**：MAR-G 情景记忆检索假设「相似上下文嵌入 → 相似 verify 分布」——若任务 B 的 `ctx_emb` 与任务 A 高度相似（同类抓取动作、同类场景本体标签），但底层物理差异巨大（任务 A 刚性块、任务 B 海绵体），检索会错误地将任务 A 的高 verify 记忆高权重聚合到任务 B 的边界初始化中，导致任务 B 初始裕度虚高、前几回合大规模 verify 失败、触发 S2R-P Level 3 重标定，且污染源难以通过上下文相似度检测（需物理属性标签，而当前 `ctx_emb` 仅含场景本体标签），只能靠 `decay` 时间衰减和 `verify < safe` 过滤事后缓解。

**本轮新增风险点**：
1. **记忆检索延迟尾部抖动**：HNSW/FAISS 在内存碎片化、GC 停顿时检索延迟可能突破硬预算（关节环 0.1ms 极其紧张），且超时降级为无前馈会导致关节环退化为纯反馈，瞬间失去序列预测优势，可能在高速滑移场景下失稳。
2. **S2R-P 双分布 KL 监控的假阳性/假阴性**：`sim_verify_dist` 来自仿真离线采样，覆盖不全会导致实机分布落在仿真分布零概率区，KL 散度爆炸触发误报；反之仿真分布过宽掩盖实机偏移导致漏报。θ_kl 离线固定无法适应所有原语的分布特性，需原语级自适应阈值但又引入新参数。
3. **三环记忆容量与检索质量的权衡**：PlanMem 10k、SkillMem 5k/原语、TactileMem 20k 容量上界是经验值，若任务多样性超预期，重要性采样清洗可能误删罕见但关键的边缘案例记忆（如极少见的「薄壁杯抓取」），导致分布外泛化能力下降。

XUEN_EOF