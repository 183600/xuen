# 玄 · 

> 本文件由 xuen 维护：「想法区」「产物区」跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-B17（灵感循环 · 语言指令 / 数据集 / 安全交互） · 迭代轮 1

**本轮随机灵感词**：自然语言指令、数据集、安全交互

## 0. 继承关系：UB-B16 Iter3（UB-P-CAB）留下了什么、缺什么

Iter3 四主线（IP-B1610 干预式因果配置映射 / IP-B1611 LLM 反馈解析器 / IP-B1612 表情感知调节 / IP-B1609 v3 因果记忆蒸馏）本轮全部保留，只替换其「安全层」「证据来源」与「语言入口」。自查 Iter3 结尾自报的最大风险——「干预预算有限与 LLM 假设先验偏差叠加，因果验证管道本身成为新瓶颈，伪因果以更高置信度写入 LT_M」——拆解出四个病根：

| # | 病根 | Iter3 的缓解 | 为何不彻底 |
|---|---|---|---|
| W1 | do-探针是真机上的主动扰动动作，却没有任何形式化安全层：探针本身可能致跌倒/碰撞/伤人 | 仅 B_do 预算限频 | 预算≠安全：限频只控成本，不控风险 |
| W2 | 验证管道单通道（全部压真机探针）：贵、慢、吞吐低，Q 积压是结构性必然 | 有界 FIFO 隔离 | 隔离只延迟写入，不提高吞吐 |
| W3 | 语言只用于「事后反馈」；事前指令（任务说明+安全告诫，如「别放桌边、离我远点」）未被结构化，安全约束全靠隐式先验 | IP-B1611 解析反馈 | 指令中的安全条款在散文中丢失 |
| W4 | 记忆条目无证据元信息：伪相关解除后，已晋升条目无法回答「结论来自什么数据、哪条验证路径」 | conf 标志降权 | 降权≠可审计：错误难以定位与撤销 |

三个灵感词恰好一一击中：**安全交互 → W1+W4 的形式化**（CMDP+shield 把探针与动作纳入统一安全审查；数据卡让每条因果结论可审计可撤销）；**数据集 → W2**（离线数据集/仿真/真机三级验证漏斗，离线层近零成本先行消化大部分假设，真机预算只花在不可约歧义）；**自然语言指令 → W3**（指令-约束编译器：把事前指令编译为形式化安全约束+因果先验，以「只收紧、不放宽」的文法纪律获得构造性安全单调性）。

## 直觉与动机（基于 UB-B16 Iter3 的迭代思考）

### 1. IP-B1701：指令-约束编译器（InstrConstraintCompiler）

**直觉**：用户说「把水杯放到桌子中间，抓轻一点，别靠近我」——一句话同时含有任务目标、参数偏好、安全禁区，现系统把安全条款当散文丢掉。编译器将指令编译为四元组 Λ=(G 目标, Φ 安全约束, Ψ 因果先验, s 作用域)。关键纪律是**不对称风险下的单调可靠编译**：解析失败或低置信时只能向更保守方向回退（∩ 最严模板约束），编译产物在文法上只可能收紧、绝不可能放宽硬安全包络——错误指令的最坏代价是「过于谨慎」而非「危险」。LLM 仍只在回路外：约束进 shield、假设入 H_q 等验证，与 Iter3 的三道闸纪律一脉相承。

### 2. IP-B1702：三级因果验证管道（TieredCausalVerifier）

**直觉**：Iter3 所有因果验证都压在真机 do-探针上，又贵又不安全，积压是结构性的。把验证拆成三级漏斗：Tier-0 离线数据集（历史日志+公开机器人数据集+仿真回放，做混杂调整的观察性因果估计，近零边际成本，DoWhy refute 检验把关）；Tier-1 仿真 do-实验（干预数据、零安全风险、可并行，切断 C←Z→Y）；Tier-2 真机 do-探针（只花在 0/1 级分歧或区间过宽的不可约歧义上）。附**数据卡**：每个假设/记忆条目记录样本量、协变量覆盖、环境标签、验证路径——让每条因果结论可审计、可撤销。B_do 花在刀刃上，吞吐结构性提升，FDR 乘性压低。

### 3. IP-B1703：屏蔽式安全交互层（ShieldedSafeInteraction）

**直觉**：探针也是动作，也必须过安全审查——Iter3 恰恰漏了这一点。引入 CMDP+shield：任何动作（策略动作、do-探针、求助动作）先经安全滤波器投影到安全集 Safe(s,Φ)=指令约束 ∩ 硬限制，由离散时间 CBF-QP（OSQP 毫秒级）实现。人与机器人同场时，探针只在人距达标且扰动幅度 δ_safe 内放行。设计纪律：**安全层只信几何与动力学，不信 LLM、不信表情、不信记忆**——后三者只能通过收紧 Φ、降低 δ、推迟探针间接影响安全，永远不能放宽。

### 4. IP-B1609 v4：可审计因果记忆（AuditableCausalMemory）

**直觉**：v3 的 conf 降权是「声音调小」，v4 要「账本可查」：条目升级为 m_j=(pattern, ĉ, CI, conf, imp, tier, card)，tier 记录验证层级（off/sim/real），card 是数据卡。晋升要求跨层一致；β_t 调度的 verified 计数按 tier 加权（真机证据 > 仿真证据 > 离线证据）；新增 trace（回溯完整证据路径）与 revoke（沿 card.parents 撤销传播）接口。conf 全 1 或 card 缺失时退化为 v3。

### 创新动机（一句话）

给 UB-B16 的「干预式因果适应」装上「语言编译的安全壳」与「三级数据漏斗」：指令→约束→屏蔽→分级验证→可审计记忆，让安全性与证据吞吐同时成为可证明的性质而非补丁。

## 形式化提议（Iter1）

**定义 1（指令编译的语法与单调可靠性）**
```
Comp: (ℓ, κ) → Λ=(G, Φ, Ψ, s)；Φ={φ_i}，φ_i: S×A→{0,1}，带 provenance 与置信度 p_i
文法 G_Φ：仅允许生成 Φ_hard 的同向收紧子句或正交新维度（类型化）
A_allowed(Λ) = A_hard ∩ ⋂_i {a : φ_i(s,a)=1}
可靠性回退：校验失败 ∨ p_Λ < p_min → Φ ← Φ_hard ∩ Φ_template(任务类型)（最严模板）
性质（单调安全性）：∀ℓ,κ：A_allowed(Comp(ℓ,κ)) ⊆ A_hard —— 只收紧，不放宽
```

**定义 2（三级验证与跨层一致晋升）**
```
通道 k∈{off, sim, real}：Ĉ_k(ACE_j) 及校准 CI_k
Tier-2 触发：|Ĉ_off − Ĉ_sim| > ε_dis ∨ width(CI) > ε_w；否则 Tier-1 终止
晋升 ⟺ ∃方向 d：各通道 CI 交集同向排零（跨层一致）
数据卡：card(m)=(n, cov(Z), env_tag, tier_path, t, parents)；env_tag 强制异源（定理 2 前提）
```

**定义 3（屏蔽安全集与探针门控）**
```
CMDP (S,A,P,r,c,d_safe)；Safe(s,Φ)={a : h_i(f̂(s,a))≤0, ∀i∈Φ∪Φ_hard, E(a)≤E_max}
h_i：离散时间 CBF（残差不确定性 ‖f̂−f‖≤ε_f 膨胀入裕度）
π_shield(a|s)=argmin_{a′∈Safe} ‖a′−a‖²（QP，OSQP warm start）；不可行→a_fallback（停/坐）
探针附加门控：δ ≤ δ_safe(j)（ACE 表+CBF 联合定界）∧ E_probe ≤ E_probe_max ∧ 人距达标
被封锁探针 → blocked 队列（降幅重试/等待人远离窗口），不静默丢弃
```

**定义 4（可审计记忆与加权调度）**
```
m_j=(pattern_j, ĉ_j, CI_j, conf_j, imp_j, tier_j, card_j)
晋升 ⟺ 定义 2 判据；否则滞留 Q（|Q|≤16，blocked 原因记录）
β_t = β_max·Σ_j ω(tier_j)·1[verified_j] / (Σ_j ω(tier_j)·1[verified_j] + n_quar + κ)
ω(real)=1, ω(sim)=0.7, ω(off)=0.4；读出 w_j = exp(−η·conf_j)·ω(tier_j)
审计：trace(m) 返回证据路径；revoke(m) 沿 card.parents 传播撤销
```

**定理 1（编译单调安全性·构造性）** 文法 G_Φ 只产生 Φ_hard 同向收紧子句，子句级 SAT 校验拦截矛盾项，回退分支 Φ_default⊆Φ_hard，故 ∀ℓ,κ：A_allowed ⊆ A_hard。编译错误的最坏后果是过保守（过约束率可测），不可能放宽硬安全。∎

**定理 2（晋升伪因果界·三级乘性压低）** 设各通道校准 FDR 为 FDR_k。H0 下 sim 通道由干预生成、与观测混杂机制独立；若 D_off 与在线混杂机制不同源（数据卡 env_tag 强制），则给定真效应时 off⊥sim，跨层一致判据 FDR ≤ FDR_off·FDR_sim ≤ min_k FDR_k，严格优于 Iter3 v3 单通道 FDR_proc；real 仲裁仅进一步压低。**诚实边界**：同源数据（如在线日志重放式仿真）使条件独立失效，界退化为单通道——env_tag 异源检查是定理前提而非装饰。∎

**定理 3（安全-吞吐联合界）** (i) 安全：若 ε_f 已膨胀入 h_i 且 Safe≠∅，则 shield 输出满足全部约束（CBF 前向不变性+输入鲁棒裕度）；不可行时落 a_fallback。(ii) 吞吐：H0 下校准 CI 的分歧概率 ≤ α_dis、过宽概率 ≤ α_w，则真机探针需求比例 q ≤ α_dis+α_w ≪ 1，同等 B_do 下管道容量提升 ≈1/q 倍——直击 Iter3 验证瓶颈。∎

**诚实边界**：三个定理均为条件性保证（文法实现正确 / 异源前提 / 模型误差有界且感知裕度足），边界条件各配监控指标与回退路径（见风险表）。

## 4. 复杂度分析

| 模块 | 耗时 | 硬件 | 备注 |
|---|---|---|---|
| CBF-Shield QP | 1-3ms | CPU（OSQP warm start） | 控制回路内 |
| FER + VA 头（继承） | 2-4ms | 设备端 | opt-out 后 0ms |
| 因果查表 + u_c（继承） | 0.2-0.5ms | CPU | |
| 记忆读出 + tier 加权（v4） | 1-2ms | CPU | |
| 指令编译（IP-B1701） | 300ms-1.5s | 云/本地 LLM | **异步**，不进控制回路 |
| Tier-0 离线估计 | 批处理（夜闲 GPU 2-4h） | GPU | DoWhy refute |
| Tier-1 仿真 do | 分钟级/假设，可并行 | 仿真集群 | 零真机风险 |
| Tier-2 真机 do | 秒-分钟级 | 真机 | B_do 限频 + shield 门控 |
| 控制回路总计 | 37-57ms | GPU+CPU | 典型 45ms；超预算降级序：跳帧 FER→缓存 shield 解→降 QP 迭代 |

## 5. 风险表

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-B1701 | 指令歧义→过约束瘫痪（安全集过小任务不可行） | 过约束率监控+AffectGate 择机澄清+模板上界 | 忽略指令约束仅留 Φ_hard（显式告知用户） |
| R-B1702 | 离线/仿真与在线同源→定理 2 前提失效 | 数据卡 env_tag 异源强制+域随机化+Tier-2 仲裁 | 退回 v3 单通道真机验证 |
| R-B1703 | 模型误差超预算（未建模打滑）击穿 shield 保证 | 残差不确定性在线膨胀+鲁棒裕度+最小风险回退；violate 即触发保守模式 | 固定模板安全包络（无模型依赖） |
| R-B1704 | shield 封锁探针→验证管道饿死（安全-证据跷跷板） | blocked 队列+降幅重试+人远离窗口调度；吞吐 T_eff 监控 | 临时放宽 δ_safe 至模板上界并提示用户 |
| R-B1609-v4 | tier 加权冷启动（新环境 verified=0→β≈0） | κ 平滑+v3 时间调度下限混合 | 退回 v3 tanh 调度 |
| R-B1610/11/12 | 继承 Iter3 | 同 UB-B16 Iter3 | 同 UB-B16 |

## 6. 实验设计（概要）

### e-B1701 指令编译效应
300 条剧本化指令 × 6 类（纯目标/含安全条款/歧义/矛盾/域外/无约束）；假设：约束抽取 F1 ≥ 85%、危险放行率 = 0（定理 1 构造保证，实验验证实现无误）、过约束率 ≤ 20%、澄清率 ≤ 15%。

### e-B1702 三级管道效应
伪相关注入 3 档 × 异源/同源 D_off 对照 × Tier 配置消融；假设：LT_M 伪因果率 ≤ 2%（v3 5%）、Tier-2 预算占用 ≤ 30%、吞吐 ≥ 3× v3；同源对照组界回升（验证定理 2 边界的诚实性）。

### e-B1703 屏蔽安全效应
人机同场对抗场景（人进入工作区 × 探针并发 × 指令约束叠加）× 模型误差注入 3 档；假设：误差预算内违反率 = 0、shield 激活率 ≤ 25%、探针事故 = 0。

### e-B1704 可审计记忆效应
300 轮长程会话 × 伪相关注入-解除 × 审计抽查；假设：trace 覆盖 100%、撤销传播 ≤ 5 轮、耦合解除后 20 轮内 success ≥ 95%。

### 消融
去编译器 / 去 Tier-0 / 去 Tier-1 / 去 shield / 去数据卡——验证四个升级贡献可分离；全关回归 UB-P-CAB 逐位一致。

## 7. 创新点清单状态

| 点 | 动机 | 与现有差异 | 可行性 | 资源 | 落地步骤 | 风险 | 状态 |
|---|---|---|---|---|---|---|---|
| IP-B1701 InstrConstraintCompiler | 事前指令→形式化安全约束 | 从「事后反馈解析」到「事前编译+单调可靠」 | 高 | 1 人日+API | ①约束文法 ②SAT 校验 ③回退模板 | R-B1701 | **新增·主线** |
| IP-B1702 TieredCausalVerifier | 验证吞吐与 FDR 双改善 | 从「单通道真机探针」到「三级漏斗+异源前提」 | 中 | 2 GPU 10h+仿真 | ①离线估计 ②仿真 do ③仲裁 | R-B1702 | **新增·主线** |
| IP-B1703 ShieldedSafeInteraction | 探针与动作的形式化安全 | 从「预算限频」到「CBF 屏蔽+探针门控」 | 中 | 1 GPU 6h | ①CBF 集 ②QP ③探针门控 | R-B1703 | **新增·主线** |
| IP-B1609-v4 AuditableCausalMemory | 证据可审计可撤销 | 从「conf 降权」到「tier 溯源+数据卡+撤销」 | 高 | 0.5 人日 | ①条目扩展 ②trace/revoke ③加权调度 | R-B1704 | **升级·主线** |
| MultimodalIntentInterface | 继承双通道接口 | 对接新约束与审计接口 | 高 | 0.2 人日 | 接口适配 | 继承 | **继承** |
| DecGraspPlannerV2 | 继承条件化 RefineNet | 以 tier 加权模式为条件 | 高 | 0.2 人日 | one-hot 注入 | 继承 | **继承·小改** |
| FeedbackBot v4 | 继承 BOT | 集成 v4 记忆与 trace 接口 | 高 | 0.2 人日 | 20 行代码 | - | 继承·升级 |

## 8. 来源清单

1. Safe Reinforcement Learning via Shielding: https://arxiv.org/abs/1708.08611
2. Control Barrier Functions: Theory and Applications: https://arxiv.org/abs/1903.11199
3. SayCan (Do As I Can, Not As I Say): https://arxiv.org/abs/2204.01691
4. Code as Policies: https://arxiv.org/abs/2209.07753
5. Open X-Embodiment: https://arxiv.org/abs/2310.08864
6. D4RL: https://arxiv.org/abs/2004.07219
7. Recovery RL: https://arxiv.org/abs/2010.15920
8. 继承 Iter3 来源 4/7/8/9（Eureka / Causal Confusion / DoWhy / OSQP 与更早来源）
9. OSQP: https://osqp.org

## 9. 本轮最大风险（一句话）

最大风险：安全与证据存在结构性跷跷板——shield 可能以安全之名封锁大部分 do-探针，让三级管道无料可验、记忆再度停滞（Iter3 的病根换装重现），而放宽屏蔽又击穿定理 3 的安全保证；若 δ_safe 窗口调不出「既安全又信息充分」的区间，方案将退化为「安全但学不动」或「学得动但不安全」。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-B17-Iter1 产物：Language-Shielded Causal Interaction Policy (UB-P-LSC)

> 承接 UB-B16-Iter3（UB-P-CAB）。本轮核心升级：IP-B1701 指令-约束编译器 / IP-B1702 三级因果验证管道 / IP-B1703 屏蔽式安全交互层 / IP-B1609 v4 可审计因果记忆。IP-B1610 降格为 TieredCausalVerifier 的 Tier-2 程序、IP-B1611 成为编译器的对偶入口（反馈→假设）、IP-B1612 表情门控原样继承且不进入 Safe 集。全部新增关闭时与 UB-P-CAB 逐位一致（回归测试必须项）。

## 0. 本轮检索事实底座

| # | 事实 | 来源 | 检索日期 |
|---|---|---|---|
| F29 | Shielding/CBF：安全滤波器在模型误差有界+安全集非空下保证约束满足；离散时间 CBF-QP 每步毫秒级可解（OSQP） | arXiv:1708.08611 / 1903.11199 / osqp.org | 2026-12-04 |
| F30 | SayCan/Code as Policies：LLM 把自然语言可靠映射为可验证结构化规格（技能/代码/约束），幻觉由下游验证拦截——「编译+验证」是成熟范式 | arXiv:2204.01691 / 2209.07753 | 2026-12-04 |
| F31 | Open X-Embodiment / D4RL：跨本体机器人数据集与离线 RL 基准可用作离线先验，但分布偏移须显式管理（数据卡/环境标签） | arXiv:2310.08864 / 2004.07219 | 2026-12-04 |
| F32 | Recovery RL：安全层与任务策略解耦（安全判别器+恢复策略）是约束探索主流架构，支撑「shield 独立于 LLM/记忆」的纪律 | arXiv:2010.15920 | 2026-12-04 |
| F25-F28 | 继承 Iter3 事实底座（轻量 FER / Eureka 验证纪律 / 因果混淆 / DoWhy refute） | 同 Iter3 | 2026-12-04 |

## 1. 符号总表（本轮新增/变更）

| 符号 | 含义 | 备注 |
|---|---|---|
| Λ=(G,Φ,Ψ,s) | 编译产物：目标/安全约束集/因果先验/作用域 | 新增 |
| φ_i, p_i | 类型化安全子句及其置信度（带 provenance） | 新增 |
| Φ_hard / Φ_template | 硬限制族 / 最严模板约束（回退用） | 新增 |
| A_allowed / A_hard | 允许动作集 / 硬安全动作集 | 新增 |
| G_Φ | 约束文法（仅收紧方向） | 新增 |
| k∈{off,sim,real} | 三级证据通道 Tier-0/1/2 | 新增 |
| ε_dis, ε_w | 通道分歧阈值 / CI 宽度阈值 | 新增超参 |
| card(m) | 数据卡=(n, cov(Z), env_tag, tier_path, t, parents) | 新增 |
| ω(·) | 通道权重：real=1, sim=0.7, off=0.4 | 新增 |
| c(s,a), d_safe | CMDP 成本与约束阈值 | 新增 |
| h_i(s)≤0 | 离散时间 CBF（含 ε_f 裕度） | 新增 |
| Safe(s,Φ), π_shield | 安全集 / QP 投影滤波器 | 新增 |
| δ_safe(j), E_probe_max | 维度扰动幅度上界 / 探针能量上界 | 新增 |
| trace(·), revoke(·) | 审计回溯 / 沿 parents 撤销传播 | 新增 |
| (继承) C,Z,Y,ACE_j,CI_j,(σ,u_e,u_c),Π_t,H_q,Q,ρ_t | 同 UB-B16 Iter3 | 继承 |

## 2. 核心设计

### 2.1 IP-B1701 InstrConstraintCompiler（异步；IP-B1611 升格为其对偶入口）

```
Algorithm CompileInstruction(ℓ_t, κ_t, Φ_hard):
  1. prompt ← 约束文法 G_Φ 文档 + Φ_hard + 压缩任务上下文 κ_t + ℓ_t
     # G_Φ：类型化子句模板，仅允许引用 Φ_hard 的收紧方向或正交新维度
  2. Λ ← LLM.constrained_decode(prompt)          # JSON-schema 约束解码
     schema 违例 → 整体丢弃 → 走步骤 4 回退
  3. 一致性校验（硬拦截，零容忍）：
     a. 子句合法：∀φ_i ∈ G_Φ，且与 Φ_hard 逻辑可满足（子句级 SAT）
     b. 无内部冲突：φ_i ∧ φ_j 可满足；冲突 → 保留更严者并记 parse_log
     c. 方向检查：φ_i 必须为收紧或正交新增，禁止任何放宽语义
  4. if 校验失败 or p_Λ < p_min(=0.7):
        Φ ← Φ_hard ∩ Φ_template(task_type)        # 最严模板，单调可靠回退
        置 clarification_flag，经 AffectGate（ρ_t）择机向人澄清
  5. Ψ ← 因果假设先验（如 "rigid → k↑ → slip"）入 H_q（权重 p·η_p，仍需验证）
  6. 发布：Φ → Shield（IP-B1703）；Ψ/s → 记忆与验证管道（作用域 local/session/global）
```

**改进动机**：Iter3 语言只做「事后反馈→假设」；本版补「事前指令→约束」，以「只收紧不放宽」的文法纪律获得构造性单调安全性（定理 1）。ParseFeedback(ℓ) 成为 CompileInstruction 的对偶入口：反馈产生假设（不变），指令额外产生约束（新增）。

### 2.2 IP-B1702 TieredCausalVerifier（迭代自 IP-B1610）

```
Algorithm VerifyHypothesis(h, budget_do):
  # ---- Tier-0：离线数据集观察性因果估计（夜闲批处理，近零边际成本）----
  1. (Ĉ_off, CI_off) ← AdjustedACE(D_off ∪ D_public, h)
     # Z 代理（光照/纹理哈希）分层+加权调整；DoWhy refute（placebo/子集反驳），
     # 反驳失败 → card 标 frag，降级为仅提示
  # ---- Tier-1：仿真 do-实验（干预数据，零真机风险，可并行，域随机化 N≥20）----
  2. (Ĉ_sim, CI_sim) ← SimDoProbe(h)
  3. if CI_off ∩ CI_sim 同向排零 and width ≤ ε_w:
        return verified(tier=sim, card=...)        # 无需真机
  # ---- Tier-2：真机 do-探针，只花在不可约歧义 ----
  4. elif |Ĉ_off − Ĉ_sim| > ε_dis or width > ε_w:
        if ShieldAllows(probe(h)) and budget_do > 0:
            (Ĉ_real, CI_real) ← RealDoProbe(h)     # IP-B1610 探针程序原样复用
            return verified(tier=real) if CI_real 排零 else falsified
        else:
            return blocked(reason)                 # 屏蔽封锁→入 blocked 队列（2.3/2.4）
  5. card 写入：card ← (n_k, cov(Z_k), env_tag_k, tier_path, t, parents(h))
     # env_tag 异源检查：D_off 必须含与在线混杂机制不同源的通道（定理 2 前提）
```

**改进动机**：Iter3 全部验证压真机，积压结构性必然；三级漏斗把大部分假设消化在零风险层，真机预算只花在「离线与仿真打架」处——FDR 乘性压低（定理 2）+ 容量 ≈1/q 倍提升（定理 3ii）。

### 2.3 IP-B1703 ShieldedSafeInteraction（新增）

```
Algorithm ShieldStep(s, a_proposed, Φ):
  1. 构造 Safe(s, Φ) = {a : h_i(f̂(s,a)) ≤ 0, ∀i ∈ Φ∪Φ_hard;
                       E(a) ≤ E_max; dist(EE, human) ≥ d_h_min·(1+ε_p)}
     # h_i：离散时间 CBF；f̂ 残差不确定性 ‖f̂−f‖ ≤ ε_f 在线估计并膨胀入裕度；
     # ε_p：人类检测感知误差裕度
  2. a_safe ← OSQP(argmin ‖a′−a‖², s.t. a′ ∈ Safe(s,Φ))    # warm start，1-3ms
  3. if 不可行:
        a_safe ← a_fallback（停步/坐下）
        log(不可行子句) → 反馈给编译器修正 Φ（过约束诊断）
  4. 探针门控：if a_proposed 为 do-探针:
        要求 δ ≤ δ_safe(j)（ACE 表与 CBF 联合定界）∧ E_probe ≤ E_probe_max
        被封锁探针 → Verifier.blocked 队列：降幅重试 / 等待人远离窗口，不静默丢弃
  5. 交互门控继承 IP-B1612：求助/播报经 ρ_t 调度；
     纪律：ρ_t 只影响「何时交互」，绝不进入 Safe 集计算（安全独立于情绪）
  return a_safe
```

**设计纪律**：安全层只信 Φ∪Φ_hard 与 CBF 几何，不信 LLM、不信表情、不信记忆——三者只能经「收紧 Φ / 降低 δ_safe / 推迟探针」间接影响安全，永不放宽（定理 1 的架构化延伸）。

### 2.4 IP-B1609 v4 AuditableCausalMemory（迭代自 v3）

```
Algorithm DistillV4(ST_M, LT_M, H_q, Verifier):    # 每 N=8 轮
  1. for m ∈ 待晋升者（按 imp 排序）:
       verdict ← Verifier.VerifyHypothesis(m.h, budget_do)
       verified  → LT_M ∪= m+(tier, card)
       falsified → 负样本库 + card 留档（可审计）
       blocked   → Q（FIFO |Q|≤16，记录 blocked 原因；shield 解封/人远离后重验）
  2. conf 标注继承 v3：corr(pattern, Z_proxy) > ρ_z → conf=1
  3. 调度：β_t ← β_max·Σ_j ω(tier_j)·1[verified_j] / (Σ_j ω(tier_j)·1[verified_j] + n_quar + κ)
     冷启动保护：β_t ≥ β_v3(t)·0.5（v3 时间调度下限混合，防新环境 verified=0 停摆）
  4. 读出：w_j ← exp(−η·conf_j)·ω(tier_j)
  5. 审计接口：trace(m) 返回「假设→通道→数据卡→晋升时间」全路径；
     revoke(m) 沿 card.parents 传播撤销受影响条目，写入撤销日志
```

**与 v3 的差异**：晋升从「单通道 FDR」升级为「跨层一致 + tier 加权」；新增数据卡与 trace/revoke。verdict 全走 Tier-2 或 card 缺失时退化为 v3 行为。

## 3. 集成：LangShieldedCausalPolicyWrapper（UB-P-LSC）

```python
class LangShieldedCausalPolicyWrapper:
    def __init__(self, base_policy, budget_ms=50):
        # 继承 UB-P-CAB：编码器×3 / 不确定感知 Transformer / DecGraspPlannerV2 / 融合
        self.causal_verifier = TieredCausalVerifier()       # IP-B1702（吸收原 CausalConfigMapper）
        self.feedback_memory = AuditableCausalMemoryV4()    # IP-B1609 v4
        self.intent_interface = MultimodalIntentInterface() # 继承（显式+表情）
        self.llm_queue = AsyncLLMQueue()                    # 兼任指令编译与反馈解析
        self.compiler = InstrConstraintCompiler()           # IP-B1701 新增
        self.shield = CBFShield(osqp_warm_start=True)       # IP-B1703 新增
        self.cost_opt = ConcurrentBudget(budget_ms)

    def get_action(self, obs, human_intent=None, affect_on=True):
        with torch.no_grad():
            out_walk, out_grasp, obs_visual = self.encode_all(obs)   # 同 Iter2/3
            out_risk = self.transformer_risk(self.risk_encoder(obs))
            a_proposed = self.fusion(out_walk, out_grasp, out_risk)
        # 1) 安全屏蔽（控制回路内，QP 1-3ms；Φ 来自编译器，含 Φ_hard）
        a_safe = self.shield.step(obs, a_proposed,
                                  Phi=self.compiler.active_constraints())
        # 2) 表情门控（继承：只影响何时问，不影响 a_safe）
        rho, r_aff = self.intent_interface.affect_gate(obs_visual, active=affect_on)
        # 3) 因果记忆融合（tier 加权读出）
        action = self.feedback_memory.enhanced_fusion(
            a_safe, human_intent=human_intent, rho=rho)
        # 4) 异步消化：指令编译 / 反馈解析 / 分级验证调度（不阻塞控制回路）
        self.llm_queue.drain_into(self.compiler, self.causal_verifier,
                                  self.feedback_memory)
        self.cost_opt.check_budget()
        return action

    def on_instruction(self, utterance):          # 事前指令入口（新）
        self.llm_queue.submit_compile(
            utterance,
            context=self.causal_verifier.summary(),
            Phi_hard=self.shield.hard_limits())

    def on_feedback(self, feedback, reward, success, utterance=None,
                    human_intent=None):
        self.feedback_memory.update(feedback, reward, success)
        if utterance is not None:                 # 事后反馈 → 对偶入口 → 假设
            self.llm_queue.submit_parse(utterance,
                context=self.causal_verifier.summary())
        if human_intent is not None:
            self.intent_interface.update(human_intent)

    def audit(self, pattern=None):                # 审计接口（新）
        return self.feedback_memory.trace(pattern)

    def reset(self):
        self.base.reset(); self.shield.reset()
        self.causal_verifier.reset(); self.feedback_memory.reset()
        self.compiler.reset(); self.llm_queue.reset()
        return {"ok": True}
```

## 4. 形式化与正确性论证

**定义 1（指令编译的语法与单调可靠性）**
```
Comp: (ℓ, κ) → Λ = (G, Φ, Ψ, s)，Φ = {φ_i}，φ_i: S×A → {0,1}（provenance, p_i）
文法 G_Φ：仅生成 Φ_hard 同向收紧子句或正交新维度（类型化模板）
A_allowed(Λ) = A_hard ∩ ⋂_i {a : φ_i(s,a) = 1}
回退：校验失败 ∨ p_Λ < p_min → Φ ← Φ_hard ∩ Φ_template(task_type)
性质：∀ℓ,κ：A_allowed(Comp(ℓ,κ)) ⊆ A_hard（只收紧，不放宽）
```

**定义 2（三级验证与跨层一致晋升）**
```
通道 k ∈ {off, sim, real}：Ĉ_k(ACE_j) 与校准 CI_k
Tier-2 触发：|Ĉ_off − Ĉ_sim| > ε_dis ∨ width(CI) > ε_w；否则 Tier-1 终止
晋升 ⟺ ∃方向 d：各通道 CI 交集同向排零
card(m) = (n, cov(Z), env_tag, tier_path, t, parents)；env_tag 强制异源
```

**定义 3（屏蔽安全集与探针门控）**
```
CMDP (S, A, P, r, c, d_safe)
Safe(s,Φ) = {a : h_i(f̂(s,a)) ≤ 0, ∀i∈Φ∪Φ_hard；E(a) ≤ E_max}
π_shield(a|s) = argmin_{a′∈Safe} ‖a′−a‖²（QP）；不可行 → a_fallback
探针：δ ≤ δ_safe(j) ∧ E_probe ≤ E_probe_max；blocked → 队列重试，不静默丢弃
```

**定义 4（可审计记忆与加权调度）**
```
m_j = (pattern_j, ĉ_j, CI_j, conf_j, imp_j, tier_j, card_j)
晋升 ⟺ 定义 2 判据；否则滞留 Q（|Q| ≤ 16）
β_t = β_max·Σ_j ω(tier_j)·1[verified_j] / (Σ_j ω(tier_j)·1[verified_j] + n_quar + κ)
ω(real)=1, ω(sim)=0.7, ω(off)=0.4；读出 w_j = exp(−η·conf_j)·ω(tier_j)
trace(m)/revoke(m)：审计与沿 parents 的撤销传播
```

**定理 1（编译单调安全性·构造性）** 文法 G_Φ 只产生 Φ_hard 同向收紧或正交子句，校验 3a-3c 拦截矛盾与放宽语义，回退分支 Φ_default ⊆ Φ_hard，故 ∀ℓ,κ：A_allowed ⊆ A_hard。编译错误的最坏后果是过保守（过约束率可监控），不可能放宽硬安全。∎

**定理 2（晋升伪因果界·三级乘性压低）** 设各通道校准 FDR 为 FDR_k，k∈{off,sim,real}。H0（真效应为 0）下，sim 通道由干预生成，分布与观测混杂机制独立；若 D_off 与在线混杂机制不同源（env_tag 强制），则给定真效应时 off ⊥ sim，跨层一致判据的 FDR ≤ FDR_off·FDR_sim ≤ min_k FDR_k，严格优于 Iter3 v3 单通道 FDR_proc；real 仲裁仅进一步压低。**诚实边界**：同源数据（在线日志重放式仿真）使条件独立失效、界退化为单通道——env_tag 异源检查是定理前提而非装饰；e-B1702 同源对照组即为此边界设计的证伪实验。∎

**定理 3（安全-吞吐联合界）** (i) 安全：若残差误差 ‖f̂−f‖∞ ≤ ε_f 已膨胀入 h_i 裕度、感知误差已入 ε_p、且 Safe(s,Φ)≠∅，则 shield 输出满足全部约束（离散 CBF 前向不变性 + 输入鲁棒裕度）；不可行时落 a_fallback，安全性由回退保持。(ii) 吞吐：H0 下校准 CI 满足 P(|Ĉ_off−Ĉ_sim| > ε_dis) ≤ α_dis、P(width > ε_w) ≤ α_w，则真机探针需求比例 q ≤ α_dis + α_w ≪ 1，同等 B_do 下验证管道容量提升 ≈ 1/q 倍——直击 Iter3「验证管道瓶颈」病根。∎

**正确性论证（模块级回退单调性）**
- 屏蔽关闭或 QP 失败率超阈值触发降级 → 退回 Φ_hard 固定包络 + Iter3 的 FallbackPolicy。
- 编译器关闭 → Φ ≡ Φ_hard，指令仅作假设先验（Iter3 行为）。
- Tier-0/Tier-1 关闭 → 全部验证走 Tier-2（v3 行为）；card 缺失 → ω 退化为 1（v3 读出）。
- 全部新增关闭 → wrapper 与 UB-P-CAB 逐位一致（回归测试必须项）。

## 5. 复杂度分析

| 模块 | 耗时 | 硬件 | 备注 |
|---|---|---|---|
| CBF-Shield QP（IP-B1703） | 1-3ms | CPU（OSQP warm start） | 控制回路内 |
| FER + VA 头（继承 IP-B1612） | 2-4ms | 设备端 GPU/NPU | opt-out 后 0ms |
| 因果查表 + u_c（继承） | 0.2-0.5ms | CPU | registry O(1) |
| 记忆读出 + tier 加权（v4） | 1-2ms | CPU | |
| 指令/反馈编译（IP-B1701） | 300ms-1.5s | 云/本地 LLM | **异步**，不进控制回路 |
| Tier-0 离线估计 | 批处理，夜闲 GPU 2-4h | GPU | DoWhy refute 检验 |
| Tier-1 仿真 do | 分钟级/假设，可并行 | 仿真集群 | 零真机风险 |
| Tier-2 真机 do | 秒-分钟级 | 真机 | B_do 限频 + shield 门控 |
| 继承模块（编码/检索/RefineNet/融合） | 33-48ms | GPU+CPU | 同 Iter3 |
| 控制回路总计 | 37-57ms | GPU+CPU | 典型 45ms；超预算降级序：跳帧 FER → 缓存 shield 解 → 降 QP 迭代次数 |

## 6. 风险表

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-B1701 | 指令歧义→过约束瘫痪（安全集过小、任务不可行） | 过约束率监控+AffectGate 择机澄清+模板上界 | 忽略指令约束仅留 Φ_hard，显式告知用户 |
| R-B1702 | 离线/仿真与在线同源→定理 2 前提失效，伪因果界退化 | env_tag 异源强制+域随机化+Tier-2 仲裁；同源对照实验监控 | 退回 v3 单通道真机验证 |
| R-B1703 | 模型误差超预算（未建模打滑）击穿 shield 保证 | 残差不确定性在线膨胀+鲁棒裕度+最小风险回退；violate 即触发保守模式 | 固定模板安全包络（无模型依赖） |
| R-B1704 | shield 封锁探针→管道饿死（安全-证据跷跷板） | blocked 队列+降幅重试+人远离窗口调度；吞吐 T_eff 监控报警 | 临时放宽 δ_safe 至模板上界并提示用户 |
| R-B1609-v4 | tier 加权冷启动（新环境 verified=0→β≈0） | κ 平滑+v3 时间调度下限混合（β ≥ 0.5·β_v3） | 退回 v3 tanh 调度 |
| R-B1610/11/12 | 继承 Iter3（混杂误判/LLM 幻觉/FER 误读） | 同 UB-B16 Iter3 | 同 UB-B16 |

## 7. 实验设计

### e-B1701 指令编译效应
- 数据：300 条剧本化指令 × 6 类（纯目标/含安全条款/歧义/矛盾/域外/无约束）
- 假设：约束抽取 F1 ≥ 85%；危险放行率 = 0（定理 1 构造保证，实验验证实现无误）；过约束率 ≤ 20%；澄清率 ≤ 15%
- 指标：F1、危险放行率、过约束率、澄清率、编译延迟分布

### e-B1702 三级管道效应
- 数据：注入伪相关假设（光照↔位置 3 档）× D_off 异源/同源对照 × Tier 配置消融（仅 real / off+real / sim+real / 全三级）
- 假设：全三级 LT_M 伪因果率 ≤ 2%（v3 单通道 5%）；Tier-2 预算占用 ≤ 30%；吞吐 ≥ 3× v3；同源对照组伪因果率回升至 ≥ 8%（定理 2 边界的证伪实验）
- 指标：伪因果率、真机探针需求比例 q、吞吐（假设/小时）、u_c 相关性

### e-B1703 屏蔽安全效应
- 数据：人机同场对抗场景（人进入工作区 × 探针并发 × 指令约束叠加）× 动力学模型误差注入 3 档
- 假设：误差预算内约束违反率 = 0；shield 激活率 ≤ 25%（不过度干预任务）；被封锁探针降幅重试成功率 ≥ 70%；探针事故 = 0
- 指标：违反率、激活率、探针事故率、任务成功率、a_fallback 触发率

### e-B1704 可审计记忆效应
- 数据：300 轮长程会话 × 伪相关注入-解除 × 审计抽查
- 假设：每条 LT_M 条目 trace 完整可回溯（100%）；错误条目 revoke 传播 ≤ 5 轮；耦合解除后 20 轮内 success ≥ 95%；β_t 冷启动期不低于 v3 的 50%
- 指标：trace 覆盖率、撤销传播时长、success 演变、β_t 曲线、blocked 队列长度

### 消融
去编译器 / 去 Tier-0 / 去 Tier-1 / 去 shield / 去数据卡——验证四个升级贡献可分离；异源 vs 同源 D_off 对照验证定理 2 前提；全关回归 UB-P-CAB 逐位一致。

## 8. 创新点清单状态

| 点 | 动机 | 与现有差异 | 可行性 | 资源 | 落地步骤 | 风险 | 状态 |
|---|---|---|---|---|---|---|---|
| IP-B1701 InstrConstraintCompiler | 事前指令→形式化安全约束 | 从「事后反馈解析」到「事前编译+单调可靠」 | 高 | 1 人日+API | ①约束文法 ②SAT 校验 ③回退模板 | R-B1701 | **新增·主线** |
| IP-B1702 TieredCausalVerifier | 验证吞吐与 FDR 双改善 | 从「单通道真机探针」到「三级漏斗+异源前提」 | 中 | 2 GPU 10h+仿真集群 | ①离线估计 ②仿真 do ③仲裁 | R-B1702 | **新增·主线** |
| IP-B1703 ShieldedSafeInteraction | 探针与动作的形式化安全 | 从「预算限频」到「CBF 屏蔽+探针门控」 | 中 | 1 GPU 6h | ①CBF 集 ②QP ③探针门控 | R-B1703 | **新增·主线** |
| IP-B1609-v4 AuditableCausalMemory | 证据可审计可撤销 | 从「conf 降权」到「tier 溯源+数据卡+trace/revoke」 | 高 | 0.5 人日 | ①条目扩展 ②trace/revoke ③加权调度 | R-B1704 | **升级·主线** |
| MultimodalIntentInterface | 继承双通道接口 | 对接约束与审计接口 | 高 | 0.2 人日 | 接口适配 | 继承 R-B1612 | **继承** |
| DecGraspPlannerV2 | 继承条件化 RefineNet | 以 tier 加权模式为条件 | 高 | 0.2 人日 | one-hot 注入 | 继承 R-B1607-v2 | **继承·小改** |
| FeedbackBot v4 | 继承 BOT | 集成 v4 记忆与 trace 接口 | 高 | 0.2 人日 | 20 行代码 | - | **继承·升级** |

## 9. 来源清单

1. Safe Reinforcement Learning via Shielding: https://arxiv.org/abs/1708.08611
2. Control Barrier Functions: Theory and Applications: https://arxiv.org/abs/1903.11199
3. SayCan: Do As I Can, Not As I Say: https://arxiv.org/abs/2204.01691
4. Code as Policies: https://arxiv.org/abs/2209.07753
5. Open X-Embodiment: https://arxiv.org/abs/2310.08864
6. D4RL: Datasets for Deep Data-Driven RL: https://arxiv.org/abs/2004.07219
7. Recovery RL: https://arxiv.org/abs/2010.15920
8. 继承 Iter3 来源 4/7/8/9（Eureka / Causal Confusion / DoWhy / OSQP 与更早来源）
9. OSQP: https://osqp.org

## 10. 本轮最大风险（一句话）

最大风险：安全与证据存在结构性跷跷板——shield 可能以安全之名封锁大部分 do-探针，让三级管道无料可验、记忆再度停滞（Iter3 病根换装重现），而放宽屏蔽又击穿定理 3 的安全保证；若 δ_safe 调不出「既安全又信息充分」的窗口，方案退化为「安全但学不动」或「学得动但不安全」。
<!-- ARTIFACT:END -->