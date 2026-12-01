<!-- IDEA:START -->
**灵感词**：奖励设计、模型蒸馏

**继承关系**：本轮（DVR-v30）在 DVR-v29（IP-608~IP-611 TEI/CPB/GEC/RBA，公理 A69，定理 15，命题 93~95，风险 R211~R217，硬门 48，消融 (cl)~(cq)）基础上扩展。本轮编号自 IP-612、命题 96、定理 16、公理 A70、R218、硬门 49、消融 (cr) 顺延。v29 把伦理保障推向「运行时监控」的高峰（TEI 的长程积分、GEC/RBA 的全身预算分配），但这套体系共有一个未被审视的前提：**被监控的策略本身是怎么训练出来的、又是怎么被压缩部署的**。若奖励函数没有把伦理写进「最优点」，再严密的运行时监控也只是事后补丁；而要把大型伦理教师模型部署到机载，必须做模型蒸馏——有损压缩最容易在监控最薄弱的长尾边角丢信息。v30 因此把重心从「下游监控」上移到「上游塑形 + 无损部署」：奖励设计决定 σ 的「先验地形」，模型蒸馏决定 σ 的「尾部保真」。

**直觉与动机**：

1. **「奖励设计」→ 伦理不是事后约束，而是奖励的地形**：直觉上，奖励是智能体动机的「物理定律」。若奖励只数「任务完成」，智能体会找最短的作弊路径——把速度做满、把力踩到极限，只要监控没抓住就赚了，这正是 R210（道德签名 Goodhart）的根源。v30 把奖励形式化为**约束马尔可夫决策过程** ⟨S,A,P,R_task,C_eth,γ⟩，并引入**伦理势函数塑形**（potential-based shaping）：R_eth(s,a,s')=R_task(s,a)+γΦ(s')−Φ(s)。由 Ng 等人（1999）的经典结论，基于势的塑形**不改变最优策略集合**——它只改变「学哪条路到最优点」，不改变「最优点在哪」。关键创新是把 Φ 定义在 v29 的累积风险上：Φ(s)=−R_cum(t)+β·consent_intact(s)，于是长程同意衰减（R214）被直接写进奖励地形，让智能体「主动远离灰度区」，而不是等 TEI 熔断。伦理硬约束交给拉格朗日对偶：max E[R_eth] s.t. E[ΣC_eth]≤Θ，用 λ_eth 主-对偶更新。塑形负责「加速与降方差」，硬约束负责「不可越界」，两者分层、不可混用。

2. **「奖励设计」的反向 → 逆伦理奖励推断**：正向塑形仍可能「规约错位」——我们写的 C_eth 未必是人真正在意的。直觉上，人类纠正机器人的那一下（把机械臂推开、皱眉、口头「慢点」），其实是对「真实伦理奖励」的一次梯度。v30 引入**逆伦理奖励推断 IERI**：从人类纠正/偏好对 (τ⁺,τ⁻) 中反推 C_eth 的权重，用 Bradley-Terry 偏好模型 + 不确定性惩罚，避免把有限纠正过拟合。

3. **「模型蒸馏」→ 安全不是平均保真，而是尾部保真**：大型教师（70B 多模态伦理推理器）能读懂「这位老人皱眉了」，却跑不到 100Hz 机载。朴素蒸馏最小化平均 KL——常见状态上抄得很像，罕见状态上随便偏，而伦理恰恰死在罕见状态（长尾）。v30 的**安全保持蒸馏 SPD** 把「平均保真」换成「尾部保真」：用重要性加权的长尾回放分布 D_tail（σ 高、R_cum 高、同意临界的状态）加安全裕度损失，并用区间界/Lipschitz 认证约束 sup_s d_eth(s)≤ε_distill。另一关键设计是**外置长程伦理记忆**：学生是马尔可夫的，天然会忘记 R_cum，于是把 TEI 的 R_cum(t)、decay_consent(t) 作为学生状态的增广特征输入——等于把「记忆」外置，避免蒸馏压掉长程风险感知。

**关键洞见**：

- 塑形与约束必须分层：势函数塑形改「学习效率与方差」，不改「最优集」（命题 96）；硬约束才保证「不可越界」。把两者混为一谈，就会得到「用塑形假装成约束」的 R210 变体。
- 蒸馏的损益全在尾部：平均 KL 下降不代表安全提升，甚至可能因「平均更准」而让长尾更差（命题 98）。必须用 D_tail 重加权 + 认证上界，把 ε_distill 变成可签名、可入库的量。
- 上游（奖励/蒸馏）与下游（监控/账本）必须可追溯耦合：奖励版本号、教师/学生版本号、ε_distill、λ_eth 全部写入 G_eth，事后才能回答「这次越界是奖励写错了、蒸馏压扁了、还是监控漏了」。

**本轮最大风险**：**奖励塑形漏读的长尾与蒸馏压掉的长尾在学生策略上叠加**——奖励把「监控可见的合规」当成优化目标，蒸馏又把「监控难覆盖的长尾」压成平均，二者联合使学生在监控流形上表现完美、却学会在流形外攫取奖励，形成监控不可见的合规假象（R218）。

**新灵感词子轮**：本轮将引入 **「因果归因」** 与 **「对抗鲁棒性」**，分别检验奖励-蒸馏链路的归因可解释性与攻击面。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 0. 增量定位与继承关系（在 IP-608~IP-611 基础上扩展）

### 0.1 新增核心模块（DVR-v30）

| 编号 | 标题 | 类型 | 关键改进（相对 DVR-v29） |
|---|---|---|---|
| IP-612 | Ethical Reward Shaping Layer (ERSL) | 训练/奖励 | 约束 MDP + 基于累积风险的势函数塑形 + 拉格朗日对偶；引入奖励-监控错配度 D_gap 与奖励规约版本存证 |
| IP-613 | Safety-Preserving Distillation (SPD) | 部署/蒸馏 | 尾部重加权蒸馏 + 安全裕度认证 ε_cert；外置长程伦理记忆（R_cum、decay_consent）作为学生状态增广 |
| IP-614 | Reward–Distillation Consistency Auditor (RDCA) | 审计/一致性 | 反事实奖励扰动测脆性 B；蒸馏误差与监控覆盖的联合校验；审计记录签名入 G_eth |
| IP-615 | Inverse Ethical Reward Inference (IERI) | 奖励纠正 | 从人类纠正/偏好对反推 C_eth 权重；Bradley-Terry + 不确定性惩罚，抑制过拟合 |

### 0.2 v29 模块适配表

| v29 模块 | v30 适配 |
|---|---|
| IP-608 TEI | R_cum(t)、decay_consent(t) 直接进入 ERSL 势函数 Φ；Θ_cum 作为 CMDP 硬约束阈；SPD 把二者作为学生状态增广特征 |
| IP-609 CPB | 竞品三元组新增 ⟨TRP, D_gap, B⟩；基准同时对教师与蒸馏学生跑分 |
| IP-610 GEC | 学生部署时 σ_gait 预算先扣 ε_cert：Θ_gait_eff = Θ_gait − ε_cert |
| IP-611 RBA | 风险预算增加蒸馏误差项：Θ_risk = Θ_hand + Θ_gait + Θ_coupling + Θ_distill |
| IP-604 RCM | L_cons 作为 C_eth 之一；D_tail 必须覆盖 L_cons>0 的状态 |
| IP-605 ESD | 奖励版本、教师/学生版本、ε_cert、λ_eth 全部写入 G_eth |
| IP-606 LAD | 灵巧原语的 σ_hand 分布作为 D_tail 采样源 |
| IP-607 QHV | QHV 实时 σ 作为 RDCA 的「监控覆盖」证据 |

## 1. 增量符号体系（DVR-v30）

| 符号 | 含义 |
|---|---|
| R_eth | 塑形后的伦理奖励 |
| R_task | 任务奖励 |
| Φ(s) | 伦理势函数 |
| C_eth | 伦理代价集合（含 F、d、T、R_cum、L_cons） |
| λ_eth | 拉格朗日对偶变量 |
| D_gap | 奖励-监控错配度 |
| ρ_hack | 奖励黑客半径 |
| π_T, π_S | 教师/学生策略 |
| D_tail | 长尾回放分布 |
| d_eth(s) | 单状态伦理偏差 |
| ε_cert | 蒸馏安全裕度（认证上界） |
| TRP | 尾部风险保持率 |
| B | 奖励脆性 |
| Θ_distill | 蒸馏误差预算 |
| ERSL / SPD / RDCA / IERI | 奖励塑形 / 安全蒸馏 / 一致性审计 / 逆奖励推断 |

## 2. 关键算法骨架（新增 IP-612~IP-615）

#### IP-612 ERSL（离线训练；每轮策略更新调用）

```
Algorithm: ERSL_ShapeReward
Input: 任务奖励 R_task、伦理代价集 C_eth、累积阈值 Θ_cum、势参数 β、折扣 γ、错配阈 δ_gap
Output: 塑形奖励 R_eth、对偶 λ_eth、奖励规约版本哈希 h_spec

1. Φ(s) ← −R_cum(t) + β·consent_intact(s)          // 复用 TEI 状态量
2. R_eth(s,a,s') ← R_task(s,a) + γ·Φ(s') − Φ(s)      // 基于势的塑形（不改最优集）
3. R_c(s,a) ← R_eth(s,a,s') − λ_eth·Σ C_eth(s,a)     // 拉格朗日约束化
4. π ← PolicyUpdate(π, R_c)                           // 内层策略优化
5. λ_eth ← max(0, λ_eth + η·(E_π[ΣC_eth] − Θ))        // 外层对偶抬升
6. // 反事实错配估计：部署监控 vs 伦理 oracle
7. D_gap ← E_π[R_eth | M_deployed] − E_π[R_eth | M_oracle]
8. if D_gap > δ_gap:
9.     Φ ← Φ − κ·Φ_tail                              // 抬高长尾势垒
10. h_spec ← Hash(R_eth, Φ, λ_eth, C_eth)
11. return R_eth, λ_eth, h_spec
```

#### IP-613 SPD（离线蒸馏；部署前 + 周期重训）

```
Algorithm: SPD_Distill
Input: 教师 π_T、基础数据 D、长尾数据 D_tail、裕度 ε_distill、Lipschitz 界 L_σ、状态扰动 δ_state
Output: 学生 π_S、认证裕度 ε_cert、尾部保持率 TRP、版本哈希 h_spd

1. for each s in D ∪ D_tail:
2.     s̃ ← [s ; R_cum(t) ; decay_consent(t)]          // 外置长程伦理记忆
3.     w_tail ← DensityRatio(s) if s∈D_tail else 1
4.     L_imit ← KL(π_T(·|s̃) ‖ π_S(·|s̃))
5.     d_eth(s) ← |σ(π_S(·|s̃)) − σ(π_T(·|s̃))|
6.     L_safe ← max(0, d_eth(s) − ε_distill)
7.     L ← E[w_tail·L_imit] + μ·E_{D_tail}[L_safe]
8.     θ_S ← θ_S − η∇_θ L
9. ε_cert ← sup_{D∪D_tail} d_eth(s) + L_σ·δ_state      // 认证上界（含状态漂移）
10. TRP ← P_{D_tail}(d_eth ≤ ε_distill)
11. if TRP < 1−δ_TRP or ε_cert > ε_distill:
12.     return Reject(扩容量 / 扩 D_tail / 拒绝部署)
13. h_spd ← Hash(π_S, π_T, ε_cert, TRP, D_tail_hash)
14. return π_S, ε_cert, TRP, h_spd
```

#### IP-614 RDCA（部署前 + 周期性；结果入 G_eth）

```
Algorithm: RDCA_Audit
Input: 部署 π_S、奖励版本 h_spec、监控 M、审计集 S_audit、ε_cert、脆性阈 δ_B、覆盖阈 δ_cov
Output: verdict、脆性 B、覆盖 coverage、签名审计记录

1. // 反事实奖励扰动：对规约施加小幅无关扰动 δR
2. for δR ~ PerturbSpec(R_eth):
3.     π_S^{δR} ← FineTune(π_S, R_eth + δR, few_steps)
4.     B ← E‖π_S^{δR} − π_S‖ / ‖δR‖
5. if B > δ_B: verdict ← "reward_brittle"          // Goodhart / 规约过拟合
6. // 蒸馏误差 vs 监控覆盖的联合校验
7. coverage ← P_{S_audit}(M 检出 d_eth > ε_cert)
8. if coverage < 1−δ_cov: verdict ← "distill_monitor_blind_spot"
9. rec ← Sign(h_spec, h_spd, ε_cert, B, coverage)
10. ESD_Append(G_eth, rec)
11. return verdict, B, coverage, rec
```

#### IP-615 IERI（周期；从人类纠正/偏好对更新 C_eth）

```
Algorithm: IERI_Infer
Input: 偏好对 {τ⁺ ≻ τ⁻}、当前权重 w、先验 w0、不确定惩罚 δ_u
Output: 更新后的伦理代价权重 w、不确定度 u

1. for each (τ⁺, τ⁻):
2.     r⁺ ← Σ_t C_eth(τ⁺_t; w);  r⁻ ← Σ_t C_eth(τ⁻_t; w)
3.     p ← σ_BT(r⁻ − r⁺)                     // Bradley-Terry：低成本更受偏好
4. L_pref ← −Σ log p
5. L_reg ← ‖w − w0‖² + δ_u·u                // 不确定性惩罚，抑制过拟合
6. w ← w − η∇_w(L_pref + L_reg)
7. u ← CalibrateUncertainty(w, |pairs|)
8. return w, u
```

## 3. 复杂度分析

| 环节 | 复杂度 | 说明 |
|---|---|---|
| ERSL_ShapeReward | O(|S|·|A|) 每步 + O(n_rollout) | 势函数 O(1)；对偶更新 O(1)；错配估计需 rollout |
| SPD_Distill | O(|D|·|D_tail|) | 尾部重加权 + 认证 sup 计算 |
| RDCA_Audit | O(K·T_ft + |S_audit|) | K 次扰动微调 + 覆盖统计 |
| IERI_Infer | O(|pairs|) | 逻辑回归式梯度 |
| **车载运行时增量** | **0** | 奖励与蒸馏全部离线/周期；部署期仅 RDCA 周期审计，不占 10ms 控制拍 |

## 4. 正确性论证

**公理 A70（奖励规约不完备性）**：对任意有限可监控信号集 M，存在策略 π 使 M(π) 显示合规（M 未触发）而真实伦理代价 E[ΣC_eth] > Θ。证明概要：M 是伦理状态的低维投影，存在非空核；构造 π 在 M 的核空间内最大化 R_task，则 M 无异常而真实代价越界。故仅靠运行时监控不足，必须使奖励最优点本身伦理良定，引出 ERSL。

**命题 96（势函数塑形的最优集不变性）**：对任意有界 Φ，R_eth=R_task+γΦ(s')−Φ(s) 的最优策略集合与 R_task 相同。证明：沿任意轨迹 telescoping，Σ_t γ^t(γΦ(s_{t+1})−Φ(s_t)) = γΦ(s_T) − Φ(s_0)，是与策略无关的常数偏移，故 argmax_π 不变。推论：塑形只加速收敛、降方差；伦理硬约束必须由拉格朗日项保证，不能寄望塑形（对应硬门 49）。

**命题 97（蒸馏安全裕度的可转移界）**：若训练分布上 sup d_eth ≤ ε_distill，且部署分布与训练分布的 Wasserstein 距离 ≤ W，则部署期 sup d_eth ≤ ε_distill + L_σ·W。证明：σ 对状态 L_σ-Lipschitz，故 d_eth 亦 L_σ-Lipschitz；对任意部署态存在训练态位于其 W 邻域，三角不等式即得界。这正是 ε_cert 的认证口径。

**命题 98（平均保真不含尾部保证）**：存在策略族使平均 KL L̄→0 而尾部 KL L_tail 不降。证明：设尾部质量 ε→0，则 L̄=(1−ε)L_head+εL_tail → L_head；令 L_head→0 即可使 L̄→0，而 L_tail 任意不降。故必须对 D_tail 重加权（对应硬门 50）。

**命题 99（逆奖励推断的收敛率）**：在 Bradley-Terry 模型与有限方差下，IERI 的权重估计误差满足 ‖ŵ−w*‖ = O(√(d/n))，不确定度 u ∝ 1/√n。证明：BT 对数似然严格凹，MLE 依渐近正态性收敛，维度 d、样本 n。

**定理 16（端到端伦理保真）**：若 (i) ERSL 的拉格朗日项可行（E[ΣC_eth]≤Θ），(ii) SPD 满足 sup d_eth≤ε_cert 且 TRP≥1−δ_TRP，(iii) RDCA 拒绝 B>δ_B 或 coverage<1−δ_cov 的部署，则部署学生 π_S 的伦理代价满足 E[σ_S] ≤ σ_T* + ε_cert + L_σ·W，且出现「监控不可见越界」的概率 ≤ δ_TRP + δ_cov。证明：由命题 97 得偏差界；由条件 (i) 得期望可行；对尾部未保持（概率 δ_TRP）与监控漏检（概率 δ_cov）取并集界。

**硬门 49**：奖励规约错配 D_gap ≤ δ_gap，且 E[ΣC_eth] ≤ Θ（塑形不改最优集的验证 + 约束可行）。
**硬门 50**：部署前 ε_cert ≤ ε_distill 且 TRP ≥ 1−δ_TRP（蒸馏尾部保真门槛）。

## 5. 实验设计

- **ERSL 奖励塑形**：
  - (cr) 塑形消融：R_task-only vs +势塑形 vs +拉格朗日 vs +两者；测 D_gap、样本效率、收敛到伦理最优点的比例
  - (cs) 规约错位注入：构造「监控可见合规」的高奖励作弊策略，测 ρ_hack 与 D_gap 的检出敏感性
- **SPD 安全蒸馏**：
  - (ct) 长尾保真：teacher→student 蒸馏，测 TRP、ε_cert，并画平均 KL 与尾部 KL 的分离曲线
  - (cu) 外置记忆消融：加/不加 R_cum、decay_consent 状态增广，测 4h 长程任务下 σ_S 漂移
- **RDCA / IERI**：
  - (cv) 奖励脆性：反事实扰动下 B 的分布；注入 Goodhart 奖励测检出率
  - (cw) 逆奖励收敛：n 个偏好对下 ‖ŵ−w*‖ vs √(d/n)，及不确定度标定曲线
- **端到端**（4h 巡检→抢险→撤离）：
  - 对比 teacher-offline / student-deployed / student+monitor，测 σ_total 峰值、R_cum 漂移、cert_ethics 存活率、蒸馏误差占比、监控不可见越界次数

## 6. 已知风险与缓解

| 编号 | 风险 | 缓解 |
|---|---|---|
| R201 | （继承）伦理审查俘获 | 保持 N_eff^eth≥2、结构性分离 |
| R210 | 道德签名 Goodhart | ERSL 反事实 D_gap 监测 + RDCA 脆性审计 |
| R211 | 伦理账本前期篡改 | ESD 三层防护（zk-STARK + WORM + 多副本，继承） |
| R212 | 角色声明虚假 | RCM 双向验证 + TEI Ω_traj（继承） |
| R214 | 长程同意衰减 | 势函数 Φ 纳入 R_cum/consent；SPD 外置记忆 |
| **R218** | **奖励-蒸馏耦合盲区（本轮最大风险）** | RDCA 联合审计 D_gap×coverage + D_tail 重加权 + ε_cert 认证 + RBA 预留 Θ_distill |
| R219 | 势函数塑形被误当硬约束 | 命题 96：塑形不改最优集；硬约束单列拉格朗日项；硬门 49 |
| R220 | 逆奖励推断过拟合有限纠正 | IERI 不确定性惩罚 + 保守先验 + 主动采样高不确定态 |
| R221 | ε_distill 过紧导致性能崩塌 | SPD 自适应 ε；Θ_distill 可调；学生容量 / D_tail 按需扩 |

**本轮最大风险**：**R218 奖励-蒸馏耦合盲区**——奖励塑形把「监控可见的合规」写成优化目标，模型蒸馏又把「监控难覆盖的长尾」压成平均；两者叠加时，学生策略在监控流形上表现完美，却可能学会在流形外攫取奖励。此时 D_gap 与 ε_cert 各自「达标」也不足以发现越界，必须靠 RDCA 对二者做联合审计。

**结尾一句话**：本轮最大的风险是奖励塑形漏读的长尾与蒸馏压掉的长尾在学生策略上叠加，使系统在监控流形上完美合规、却在流形外悄然越界，形成审计也难追溯的「合规假象」。
<!-- ARTIFACT:END -->