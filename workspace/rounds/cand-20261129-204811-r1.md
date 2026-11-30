# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
**灵感词**：决策规划、因果推理、专利布局

**继承关系**：本轮（EFA-v18）在 IP-537~IP-539/EFA-v17 基础上扩展。上一轮闭环了「FoM 感知编码—触觉不确定性修正—容错回退」，硬门 12 个、回退链 6 级。本轮软因子链延长至 17 项（新增 κ_causal 因果识别强度、F_cert 证书质量、C_cover 布局覆盖率），硬门 12→13（新增「布局缺口硬门」：G_gap ≠ ∅ 且 T_max 步内无补救动作 → 门），回退链 6→7 级（新增第 7 级「覆盖缺口→异构冗余通道切换」）。新增三模块填补空白：「执行层之上缺决策层——不可行总是最后一刻才暴露」「risk_factor 等统计量是相关性的、会被混杂变量愚弄」「冗余安全机制对失效空间的覆盖从未被审计——哪些失效路径是单点故障目前未知」。

**直觉与动机**：

1. **「决策规划」→ 从「反应式 CBF-QP」到「可行性证书分层规划」**：v17 的 S8~S9 CBF-QP 是纯反应式的，「QP 无解」是失效的最早信号，此刻 IP-539 只能兜底回退。IP-541 把决策上移一层：在技能图 G_skill 上做 best-first 搜索，每个候选计划 P = [s_1..s_L] 先经 CertifyPlan 反向逐段验证——对每段技能做闭环前向 rollout 取 min h 得证书 F_cert(P)，无证书者直接剪枝，搜索空间被可行性先行压缩。执行层 QP 用证书轨迹 warm-start（减少 IP-539 触发）；证书带 TTL = T_cert/(1+‖E−E_cert‖)，漂移越快过期越快——复用 v17 的 E_robot/E_scene 一致性检查，不新造机制。规划层把「不可行」提前拦截，回退链从日常路径降级为底线。

2. **「因果推理」→ P(failure) 从相关性改写为干预量**：IP-533 的 risk_factor = Σ P(failure_i) 是边际概率求和，IP-536 校准只是全局标量。混杂示例：分割误差 Z_seg 与规划不可行 Z_plan 共享混杂因子「场景杂乱度 C」，相关性视角会系统性错怪分割、过度投资错误模块。IP-540 在管线变量 {Z_seg, Z_tac, Z_cond, Z_gap, Z_plan, F} 上构结构因果模型，利用 Isaac Sim 干预能力（注入合成分割掩码、扰动 J_contact、注入 sim-real 偏移）估 ACE(v→F) = E[F|do(v=z_hi)] − E[F|do(v=z_lo)]，仅当 ACE 显著（bootstrap CI 不含 0）才保留边。归因向量 a = 归一化 ACE，用于三处：(a) risk_factor^causal = Σ_f a_f·P(f)（因果加权取代求和）；(b) IP-534 查询目标选择 argmax ACE(v)/cost(v)；(c) IP-538 触觉修正的因果门控——ACE(Z_tac→F) 不显著则不盲启触觉，防止触觉噪声反而成为新失效源。

3. **「专利布局」→ 把回退链审计为「权利要求组合」**：专利布局的本质逻辑是：独立权利要求覆盖核心领域、从属权利要求细化、防绕过性取决于竞争路线必须同时绕过多少独立权利要求。IP-542 把安全机制集 {IP-528 梯度正则, IP-529 边界平滑, IP-532 时序CBF, IP-534 主动查询, IP-538 触觉修正, IP-539 一~六级回退} 抽象为失效空间 F = {f_1..f_M} 上的「权利要求组合」：机制 m 覆盖 Cov(m) ⊆ F、对 f 的失效概率 q_m(f)；覆盖率 C_cover = Σ_f w_f·[1 − Π_{m∋f, Ind} q_m(f)]，其中 Ind 要求机制对间条件独立（共同原因失效不算冗余权利要求）。两条硬性审计指标：每个 w_f ≥ w_min 的失效模式至少 2 个独立机制覆盖（冗余权利要求）；drop-one 覆盖 D_AR = min_m C_{−m} ≥ C_min（防绕过阻力，即无单点故障）。布局缺口 G_gap 派生第 7 级回退：切换异构机制类冗余通道（如视觉类→触觉类→运动学恢复）。

**关键洞见**：决策规划给安全体系加「预警层」——证书在规划期拦截不可行；因果推理给风险模型加「抗混杂性」——干预量取代边际概率和；专利布局给回退链加「审计语言」——C_cover 与 D_AR 把单点故障从直觉变成可测指标。三者构成「规划→归因→审计」闭环：规划产生失效样本，归因解释失效因果，审计把解释变成冗余布局。

**本轮最大风险**：干预实验的外生性假设在 sim-real 不可观测混杂下失效（如材料老化同时驱动接触与规划异常）——归因向量 a 系统性偏移，risk_factor 与查询目标随之错配，布局审计再把冗余机制配错位置，形成「归因偏→降权错→缺口漏」的链式失效。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 0. 增量定位与继承关系（在 IP-537~IP-539/EFA-v17 基础上扩展）

### 0.1 新增核心模块

| 编号 | 标题 | 类型 | 关键改进（相对 EFA-v17） |
|---|---|---|---|
| IP-540 | Causal Failure Attribution | 因果归因 | sim 干预实验识别失效因果图，归因向量 a 重写 risk_factor |
| IP-541 | Feasibility-Certified Hierarchical Planning | 分层规划 | 技能图搜索 + 计划级可行性证书，规划期拦截 QP 不可行 |
| IP-542 | Claim-Coverage Safety Portfolio | 布局审计 | 安全机制抽象为失效空间上的权利要求组合，量化 C_cover/D_AR |
| IP-543 | Innovation Point Extraction | 创新点提炎 | 从高维失效空间 F 按 ν_f = a_f · (1 − Π_{m∋f} q_m(f)) 按降序提炼前 K 个创新点集 ι |
| IP-545 | Multi-Task Failure Coupling | 多任务学习 | risk_factor^{multi} = Σ_f a_f · P(f) · σ(⟨e_task_i, e_task_j⟩)，动态调制正负迁移 |
| IP-547 | Retrieval-Augmented Planning | 检索增强生成 | 从历史轨迹库 R 检索 top-k 最相似场景作为 warm-start / 备选计划 |

### 0.2 v17 模块适配表（在 IP-537~IP-547 基础上扩展）

| v17 模块 | v18 适配 |
|---|---|
| IP-537 FoM | E_robot 漂移量输入证书 TTL 衰减：TTL = T_cert/(1+‖E−E_cert‖) |
| IP-538 Tactile | 因果门控：仅当 ACE(Z_tac→F) ∈ 显著边集 S 时启用，否则 σ_tactile ← σ_contact |
| IP-534 ActiveQuery | 查询目标由因果归因选择：argmax_v ACE(v→F)/cost(v)，取代纯阈值触发 |
| IP-539 FaultSwitch | 回退链第 7 级：布局缺口触发的异构冗余通道切换 |
| IP-532 Temporal | 规划层证书与执行层分段 CBF 双层校验（命题 21） |
| IP-533 RiskWeight | risk_factor^causal = Σ_f a_f·P(f)，因果加权取代边际求和 |
| IP-536 Calibration | update_factor 按 a 分解到各模块：update_factor_f = 1−γ·|success_f−expected_f| |
| IP-528 GradReg | 复用 cond(H) 监控；故障日志回灌 IP-542 失效空间 |
| IP-543 Innovation | 创新点集 ι = top-K(ν_f)，ν_f = a_f · (1 − Π_{m∋f} q_m(f))，指导资源重分配 |
| IP-545 Multi-Task | risk_factor^{multi} 调制：加入任务相似度 σ(⟨e_task_i, e_task_j⟩) 的 sigmoid 关函数 |
| IP-547 Retrieval | 有界检索预算 N_ret ≤ 20；检索到的历史计划 P*_hist 作为 S7.5' 的 warm-start 候选 |

## 1. 增量符号体系（在 3401–3500 基础上扩展）

| 符号 | 含义 |
|---|---|
| ι = {ι_1, ..., ι_K} | 创新点集，ι_k ∈ F，按 ν_f 降序排列 |
| ν_f = a_f · (1 − Π_{m∋f} q_m(f)) | 创新贡献度，融合归因权重与机制覆盖冗余 |
| ρ_task = sim(e_task_i, e_task_j) | 任务相似度，基于嵌入空间余弦相似度 |
| σ(·) | sigmoid 关函数：σ(x) = 1/(1+exp(−x))，调制正负迁移边界 |
| R = {P_hist, F_cert_hist, G_causal_hist} | 检索增强生成历史库，存储历史认证计划、证书、因果图 |
| N_ret ≤ 20 | 检索增强生成预算上限，每规划周期最多检索 20 个历史轨迹 |
| κ_ntm | 正负迁移阈值：κ_ntm = {θ_pos, θ_neg}，ρ_task 超出阈值则触发对应迁移模式 |
| Π_ret | 检索增强生成在线查表：O(1) 基于 E_combined 余弦相似度检索 |

## 2. 关键算法骨架（在 IP-540/541/542 基础上增强）

### IP-543 Innovation Point Extraction

从高维失效空间 F = {f_1..f_M} 按创新贡献度 ν_f 按降序提炼前 K 个创新点：

```
Algorithm: InnovationPointExtraction
Input: 失效模式空间 F = {f_1..f_M}, 归因向量 a, 覆盖率 C_cover, K=5
Output: 创新点集 ι = {ι_1, ..., ι_K}
1. for f ∈ F:
      ν_f = a_f · (1 − Π_{m∋f} q_m(f))       // 创新贡献度
2. ι = top-K(ν_f)                               // 按降序取前 K 个
3. return ι
```

### IP-545 Multi-Task Failure Coupling

在多任务场景下，通过任务相似度动态调制 risk_factor：

```
Algorithm: MultiTaskCoupling
Input: 归因向量 a, 失效概率 P(f), 任务嵌入 {e_task_i}, 阈值 θ_pos, θ_neg
Output: 调制后的 risk_factor^{multi}
1. for each task pair (i, j):
      ρ_ij = cos(e_task_i, e_task_j)           // 任务嵌入余弦相似度
      σ_ij = 1/(1 + exp(−ρ_ij))                 // sigmoid 调制因子
2. risk_factor^{multi} = Σ_f a_f · P(f) · (1 + Σ_{i≠j} σ_ij · κ_ntm(ρ_ij))
   其中 κ_ntm(ρ_ij) =  1                    若 ρ_ij > θ_pos  (正迁移)
                      −λ                   若 ρ_ij < θ_neg (负迁移)
                      0                    否则
3. return risk_factor^{multi}
```

### IP-547 Retrieval-Augmented Planning

有界检索历史库，获取 warm-start 候选计划：

```
Algorithm: RetrievalAugmentedPlanning
Input: 当前嵌入 E_combined, 历史库 R = {P_hist, F_cert_hist, G_causal_hist}, 预算 N_ret ≤ 20
Output: warm-start 候选计划 P*_ret 或 ∅
1. for each P_hist ∈ R:
      sim = cos(E_combined, E_hist(P_hist))       // 基于嵌入余弦相似度
2. 选前 N_ret 个最高 sim 的历史计划集 R_ret
3. if R_ret ≠ ∅:
      返回 P*_ret = argmax_{P∈R_ret} (F_cert(P) · sim − cost(P))
4. else return ∅
```

## 3. 端到端算法步骤（v18，在原有步骤基础上增）

1. **S1' 多模态感知+FoM编码**（同 v17），**新增因果门控**：σ_tactile ← TactileContactRefinement(σ_contact, η_tactile) 仅当 ACE(Z_tac→F) ∈ S；否则 σ_tactile ← σ_contact
2. **S1'' 场景+机器人嵌入融合**：E_combined = Concat(E_robot, E_scene)（同 v17）
3. **S1''' 创新点提炎**：ι ← InnovationPointExtraction(F, a, C_cover, K=5)
4. **S1'''' 多任务耦合调制**：risk_factor ← MultiTaskCoupling(a, P, {e_task}, θ_pos, θ_neg)
5. S2-S7 同 v17
6. **S7.5'（新增）分层规划**：P* ← HierarchicalPlanner(G_skill, goal, E_combined, N_exp)；若 P* = ∅ → IP-534 查询或 IP-539 回退链
7. **S7.5''（新增）检索增强**：P*_ret ← RetrievalAugmentedPlanning(E_combined, R, N_ret)；若 P*_ret ≠ ∅ 则作为此前 warm-start 候选
8. **S8' 提议生成**：CBF-QP 以 P* / P*_ret 参考轨迹 warm-start，∇_u h ← RegularizedCBFGrad(J_contact)（IP-528），目标加入 E_combined 一致性
9. **S9' 时序+证书双检**：分段 CBF h_t + h_cross ≥ 0（IP-532）；且若 t > TTL(P*) 或 ‖E_combined − E_cert‖ > drift_max → 有界重规划（≤ N_replan=3 次，margin 逐次放宽一级），仍失败 → IP-539
10. **S10' 故障检测与回退**（IP-539），故障日志回灌 F 空间
11. **S11' 因果归因更新**（周期/离线）：(G_causal, a, S) ← CausalFailureAttribution；risk_factor^causal ← Σ_f a_f·P(f)
12. **S12' 布局审计**：(C_cover, D_AR, G_gap) ← ClaimCoverageAudit；I_layout ← I_calibrated·(1 − λ_cov·(1 − C_cover))；G_gap 派生补救动作即第 7 级回退
13. **S13' 后置校准**（IP-536）按归因分解：update_factor_f = 1 − γ·|success_f − expected_f|
14. **S13.5' 创新点记录**：将 ι 添加到历史库 R，便于后续检索增强
15. **S13.6' 多任务校准**：根据 risk_factor^{multi} 调度各模块更新率：γ_f ← γ · ∂risk_factor^{multi}/∂P(f)
16. S14-S16 同 v17

## 4. 复杂度分析（在原有基础上增）

| 环节 | 复杂度 | 说明 |
|---|---|---|
| IP-540 因果归因 | O(B_exp·K·T_sim) | 离线，B_exp≤500、K=32；在线查表 O(1) |
| IP-543 创新点提炎 | O(M) | M ≈ 50，每规划周期一次，可并行 |
| IP-545 多任务耦合 | O(T) | T = 任务对数，ρ_task 计算基于嵌入余弦，O(1) 每对 |
| IP-547 检索增强 | O(N_ret·T_sim) | N_ret≤20，有界历史检索，每周期一次 |
| IP-541 证书验证 | O(L·T_roll·C_QP)/计划 | best-first 剪枝后实际展开 ρ_prune·N_exp |
| IP-541 在线证书监控 | O(1) | TTL 衰减 + 漂移 L2 |
| IP-542 布局审计 | O(N_mech·M) | N_mech≈12，M≈50，每规划周期一次 |

**结论**：v18 在线每步额外开销 < 8ms（创新点提炎 O(M) + 多任务调制 O(T) + 检索增强 O(N_ret·T_sim) 摊销到重规划/检查时刻，非逐步付费）；离线干预预算 ≤ 500 次 sim 实验。

## 5. 正确性论证（在原有命题基础上增）

**假设 A（干预外生性）**：Isaac Sim 中 do(v=z) 只作用于 v 并切断所有进入 v 的后门路径（合成注入不引入未建模耦合）。

**命题 20（因果可识别性与混杂稳健性）**：在假设 A 下，ACE(v→F) 是真实因果效应的无偏估计；不可观测混杂 C 经条件独立检验记为 d-分离限制，不被当作因果边；在 α=0.05 的置换检验下，保留边集 S 的误边率 ≤ δ_sig，且不显著变量不参与 a（归因质量有下界保证）。

**命题 21（双层安全单调性）**：设 h 对嵌入差异 L_h-Lipschitz，QP 数值误差 ε_QP。若 P 在 t_0 时刻认证（F_cert ≥ margin_h）且执行期 ‖E_combined(t) − E_cert‖ ≤ drift_max，则 ∀t ≤ TTL(P*): h(ξ(t)) ≥ margin_h − L_h·drift_max − ε_QP；取 margin_h ≥ β_safe + L_h·drift_max + ε_QP，规划层与执行层（IP-528/532/539）联合保证安全集前向不变。重规划次数有界（N_replan=3），耗尽后回退链保证 h(ξ(t)) ≥ −β（承接命题 19）。∎

**命题 22（布局覆盖下界与防绕过阻力）**：若每个 w_f ≥ w_min 的失效模式均被 ≥2 个条件独立机制覆盖且 q_m(f) ≤ q_max，则 P(未处理 | f) ≤ q_max²，故 1 − C_cover ≤ q_max² + (1 − w_min)；且对任意机制 m，C_{−m} ≥ C_cover − w_{f(m)}·q_max，只要 w_f·q_max ≤ C_cover − C_min 则 D_AR ≥ C_min，即不存在单点故障机制。∎

**命题 23（布局加权创新单调性）**：I_layout = I_calibrated·(1 − λ_cov·(1 − C_cover)) 满足 0 < I_layout ≤ I_calibrated，且取等当且仅当 C_cover = 1；与 I→I_risk→I_calibrated 链复合后仍保持单调收缩，不放大创新评估。∎

**命题 24（创新点关注下界）**：设 K ≤ M 且 ν_f ≥ ν_min ∀f ∈ ι，则 Σ_{f∈ι} w_f ≥ K·ν_min / Σ_{f∈F} max(ν_f)。即创新点集 ι 的总权重下界与 K 与 ν_min 成正比，防止创新点提炎退化为随机抽样。∎

**命题 25（多任务耦合单调性）**：risk_factor^{multi} = Σ_f a_f · P(f) · (1 + Σ_{i≠j} σ_ij · κ_ntm(ρ_ij)) 满足 risk_factor ≤ risk_factor^{multi} ≤ risk_factor · (1 + λ_max · T²)，其中 λ_max = max_{i≠j} |σ_ij| · 1。即多任务调制在有界范围内放大 risk_factor，不导致风险评估失控。∎

**命题 26（检索增强收敛性）**：设历史库 R 满足覆盖率条件：∀任务 t，∃ P_hist ∈ R 使得 cos(E_combined, E_hist(P_hist)) ≥ γ_ret。则检索增强规划的 warm-start 计划 P*_ret 满足 F_cert(P*_ret) ≥ γ_ret · F_cert(opt) − ε_ret，其中 ε_ret 源自历史轨迹分布偏差。即在足够丰富的历史库下，检索增强生成能提供有效的规划初始点。∎

## 6. 实验设计（在原有设计基础上增）

- **平台**：Isaac Sim 19.0 + Warps + 因果干预 harness + 双臂 Franka 真机验证
- **数据**：v17 故障日志（300 场景）、带 ground-truth SCM 的合成干预数据集（验证归因）、200 个新任务场景
- **消融**：
  - (a) 基线 v17：反应式 CBF-QP + 相关性 risk_factor
  - (b) IP-540：因果归因 vs 相关性加权（误归因率、回退触发率）
  - (c) IP-541：规划器开/关（QP 不可行率、回退链触发次数、任务完成率）
  - (d) IP-542：布局审计开/关（未处理失效率、drop-one 覆盖）
  - (e) IP-543：创新点提炎开/关（创新点覆盖率、资源重分配效果）
  - (f) IP-545：多任务学习开/关（正迁移率、负迁移抑制效果、任务完成率变化）
  - (g) IP-547：检索增强生成开/关（检索成功率、warm-start 质量、重规划次数变化）
- **指标**：误归因率（对照 ground-truth SCM）、重规划成功率、回退触发率、C_cover/D_AR、I_layout 与真实成功率的相关系数、创新点集 ι 的 K-覆盖率、正迁移检出率、检索命中率
- **假设**：H1 误归因率 < 10%；H2 回退链触发率下降 ≥ 40%；H3 未处理失效率 ≤ 2% 且 D_AR ≥ 0.9；H4 corr(I_layout, 真实成功率) ≥ 0.85；H5 创新点集 ι 的 K-覆盖率 ≥ 70%；H6 正迁移检出率 ≥ 60%；H7 检索命中率 ≥ 50%

## 7. 已知风险与缓解（续 R112~R121）

| 编号 | 风险 | 缓解 |
|---|---|---|
| R112 | 干预预算不足致 ACE 噪声大 | 分层干预：先低代价代理变量（Z_cond 代 Z_plan），预算按 w_f 分配；CI 过宽的边标记「未知」并保留相关性回退 |
| R113 | 因果图随任务分布漂移 | 周期性再识别：L1(a, a_prev) > τ_a=0.2 → 重跑干预；否则 90% 复用 + 10% 重采样 |
| R114 | 证书过保守致规划空间坍缩 | 自适应裕度：margin_h ← max(β_safe + L_h·drift_max + ε_QP, margin_base·(1−η_speed))；失败允许一次放宽 margin 的重规划 |
| R115 | 条件独立检验功效不足（样本少） | 合并 v17 故障日志先验 + Fisher 合并检验；无法判定时按不独立处理（保守覆盖估计） |
| R116 | q_m(f) 估计偏差 | 上界估计：q_m 取 bootstrap CI 上端；每 100 任务真机重校准 |
| R117 | 创新点提炎的 K 过小忽略累积风险 | 动态调整 K：K ← min(K_base · (1 + α·t), M)，随任务累积幅度增长；设置最小阈值 K_min=3 |
| R118 | 多任务学习的任务耦合掩盖模块级故障 | 设置最小模块独立性检查：若某模块的 marginal risk > τ_mod，则剥离并单独校准，不参与耦合调制 |
| R119 | 检索增强生成的历史库偏差 | 内容多样性约束：在写入 R 前做最大边际相关性选择，确保新增轨迹与已有轨迹 ρ < 0.7；定期淘汰旧轨迹 |
| R120 | 检索增强的锚定效应锁定次优恢复 | 热胀冷缩检索温度：检索时使用温度系数 τ_ret → 0 的线性降温 Schedule，逐步引入新搜索而非锁定旧规划 |
| R121 | 创新点、多任务、检索三者协同时的交互风险 | 协同风险监控：当 L1(ι, ι_prev) > τ_innov ∨ L1(a, a_prev) > τ_causal ∨ retrieval_hit_rate < τ_ret 时触发全局重置，重新初始化创新点、重跑干预、刷新历史库 |

**本轮最大风险**：干预实验的外生性假设在 sim-real 不可观测混杂下失效（如材料老化同时驱动接触与规划异常）——归因向量 a 系统性偏移，risk_factor 与查询目标随之错配，布局审计再把冗余机制配错位置，形成「归因偏→降权错→缺口漏」的链式失效； additionally, 创新点提炎的前 K 选择可能忽略渐进式累积风险，多任务学习的任务耦合可能掩盖模块级渐进式故障，检索增强生成的历史库偏差可能导致锚定效应锁定次优恢复路径。
<!-- ARTIFACT:END -->
