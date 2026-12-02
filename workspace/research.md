<!-- IDEA:START -->
**灵感词**：强化学习训练、可扩展性

**继承关系**：本轮（DVR-v38）继承 DVR-v37 的「软约束仿真-权利要求双域认证」（SSC²：Ω_sim、Ω_claim、SCPC/CEA/S2RW/CCPA、硬门 61），把它从「一次签发的静态证书」推进到两个此前只被当作外部条件的维度：**策略是通过强化学习训练被优化出来的**，以及**证据规模可以被无限放大**。新构思：**规模感知的训练-认证分离（Scale-Aware Train–Certify Separation, SATS）**：把 RL 训练归纳出的策略安全域 Ω_rl 与「样本规模到底覆盖了多少」的覆盖域 Ω_cov 设为两个新的可审计对象，并用选择校正把「从 M 个 checkpoint 里挑最好」的系统性乐观单独记账。本轮编号自 IP-644、命题 125、定理 24、公理 A78、R261、硬门 62、消融 (gv) 顺延。

v37 把仿真器和权利要求缝成 Ω_sim∩Ω_claim，用独立证人和补集审计防止自我授权。但它仍默认两件事：第一，**被认证的策略是被动采样出来的，不会主动去钻证书的边界**；第二，**样本越多，证据越接近真相**。RL 恰好把这两个默认同时拆掉：策略是一个优化器，它会把行为推向「罚金最便宜、奖励最高」的地方；而规模只是把训练分布上的置信区间收窄，并不会扩大状态空间的支撑。于是 v38 要命名的新盲区是：**奖励里的安全罚金 + 规模带来的统计自信，会把「在自我生成的分布上平均安全」写成一纸高置信度的安全结论**。

**直觉与动机**：

1. **「强化学习训练」→ 安全是奖励里的一项，不是约束**：直觉上，训练里加了安全惩罚，策略就会安全。但惩罚是软的、是可被「付费绕过」的：RL 最大化的是 \(r_{task}-\lambda c_{safe}\) 的期望折扣和，策略完全可以在绝大多数时刻安全、在高奖励的少数时刻承受一次大惩罚，只要平均值不超预算。这和 v37 的 MuJoCo 软约束同构——**平均代价达标不是逐轨迹安全**。更糟的是奖励黑客：策略会找到「触发惩罚的条件」而不是「避免危险的状态」。v38 的**奖励塑形安全审计器 RSSA** 把逐轨迹代价、CVaR 尾部与硬约束版本分开审计进 Ω_rl。关键洞见：**罚金是价码，不是墙**；均值预算必须升级为逐轨迹界与尾部风险界。

2. **「可扩展性」→ 样本数不是覆盖，规模不是泛化**：直觉上，跑 \(10^9\) 个 episode 就「什么都见过」。但有限样本的集中不等式只约束**训练占用测度 \(P\) 上的平均表现**，其误差是 \(O(\sqrt{C/N})\)，其中覆盖系数 \(C=\sup_s dQ/dP\) 衡量部署测度 \(Q\) 相对训练支撑的密度比。一旦 \(Q\) 有质量落在训练支撑之外（补集 \(U\)），无论 \(N\) 多大都**没有任何界**。更隐蔽的是并行环境共享种子、地图、课程，独立样本数被相关性折成有效样本 \(N_{eff}\ll N\)。v38 的**覆盖-规模认证器 CSC** 强制报告 \(C\)、\(U\)、\(N_{eff}\) 三个量，而不是只报告 \(N\)。关键洞见：**规模只收窄第一项，收不窄补集**；当维度或时域变大时 \(C\) 还会爆炸，出现「越扩越证不动」的规模墙。

3. **「两者耦合」→ 训练器、评估器与 checkpoint 选择共用同一分布**：RL 的评估往往就用训练同款仿真器、同款奖励模型、同一批场景，甚至直接用训练曲线挑 checkpoint。这不是「验证」，而是「优化目标的自拍照」。规模越大、checkpoint 越多，「从 \(M\) 个带噪声的估计里取最大」的赢家诅咒越严重：报告的安全值会被系统性抬高约 \(\sigma\sqrt{2\ln M}\)。于是**规模本身制造乐观偏差**：算得越多、挑得越多，证书越好看。v38 的**选择校正评估器 SCE** 用过刀隔离集、序贯检验与显式去偏，把这份乐观记成选择税 \(T_{sel}\)；v38 的**训练-认证分离门 TCSG** 则要求评估数据生成过程（种子/场景/奖励模型/标注）在训练回路之外，且至少有一路独立取证。关键洞见：**证人的独立性是「数据生成过程」的独立性，不只是物理原理的独立性**。

4. **「结构/分布继承」→ 规模是课程与域随机化写出来的支撑**：可扩展训练靠自动课程、域随机化（DR）和海量并行来「覆盖」场景。但 DR 的范围是同一批人选的：把 DR 拉宽只会让**声明**变宽，若证据仍集中在易采样区间，补集反而更大；并行环境的相关性还会让「条目数」冒充「独立证据数」。这接上 v37 CEA 的专利篱笆：一圈窄而重叠的 DR 切片包住未被采样的长尾，审计者却把切片数量当成覆盖率。v38 把「并集覆盖、补集审计」从证书迁移到训练支撑，要求课程与 DR 的范围提交溯源并纳入同一本税单。

**关键洞见**：

- **奖励罚金不是硬约束（A78）**：\(\lambda c_{safe}\) 与期望代价预算 \(J_c\le d\) 都不能写入硬约束 \(\Lambda/\Pi_{phys}/\Pi_{eth}\)；RL 证书只提供「在被采样测度与已声明尾部水平下」的条件性保证。
- **均值安全 ≠ 尾部安全**：\(J_c\le d\Rightarrow \mathrm{CVaR}_\alpha\le d/\alpha\)，当 \(d/\alpha>c_{max}\) 时平均预算完全允许一条越界尾部；必须审计逐轨迹最大代价与 CVaR。
- **规模-覆盖分离**：\(\mathbb{E}_Q[\ell]\le C(\mathbb{E}_P[\ell])\)，有限样本再加 \(O(\sqrt{C/N_{eff}})\)；补集 \(U=\mathrm{supp}(Q)\setminus\mathrm{supp}(P)\) 上的损失与 \(N\) 无关，只能显式接管或拒绝。
- **选择偏差随规模增长**：从 \(M\) 个噪声估计里取最大，乐观偏差约 \(\sigma\sqrt{2\ln M}\)；不去偏，扩规模就是在放大「赢家诅咒」。
- **独立评估＝独立的数据生成过程**：同种子、同场景、同奖励模型、或评估参与过模型选择，都不算独立；独立性要按分布偏移方向给秩，而不是数来源个数。
- **三笔新税不可压缩**：奖励税 \(T_{rl}\)（尾部与罚金放宽）、规模税 \(T_{scale}\)（覆盖系数/补集/有效样本）、选择税 \(T_{sel}\)（best-of-M/窥探），与 \(T_{sim},T_{claim}\) 同构。

**本轮最大风险**：**规模-奖励同源共谋**——训练用同一仿真器与奖励模型生成海量并行 rollout，评估又在同一分布上挑表现最好的 checkpoint；大 \(N\) 把「训练分布上的平均安全」估得越来越精确，best-of-\(M\) 把报告值抬得越来越高，而真正没被采到的补集 \(U\) 上的长尾既不在置信区间里，也不在任何人的实验台账里。系统拿着一份「样本海量、置信区间极窄、checkpoint 最优」的证书，把乐观偏差误认成统计严谨。

**新灵感词子轮**：本轮将引入 **「离线强化学习的外推误差」** 与 **「奖励模型对齐/可解释性」**，检验 RSSA 的尾部识别、CSC 的覆盖系数估计、SCE 的序贯去偏，以及 TCSG 在同源奖励模型下的独立性判定。

**结尾一句话**：本轮最大的风险是——当安全只剩奖励里的一个可调价码、当规模被当成证据、当训练器与评估器共用同一分布并从中挑出最好看的那一个时，\(N\to\infty\) 只会把「在自我生成的分布上平均安全」算得越来越精确，却对补集 \(U\) 里的长尾给不出任何界。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 0. 增量定位与继承关系（在 DVR-v37 的 IP-640~IP-643 基础上扩展）

### 0.1 新增核心模块（DVR-v38）

| 编号 | 标题 | 类型 | 关键改进（相对 DVR-v37） |
|---|---|---|---|
| IP-644 | Reward-Shaped Safety Auditor (RSSA) | 训练/安全 | 把 RL 的奖励罚金审计成逐轨迹代价+CVaR 尾部；检测「付费绕过」与奖励黑客；输出策略安全域 Ω_rl 与 cert_rl |
| IP-645 | Coverage-Scaled Certifier (CSC) | 统计/认证 | 用覆盖系数 \(C\)、补集 \(U\)、有效样本 \(N_{eff}\) 取代「样本数 \(N\)」；给出规模墙与规模税 \(T_{scale}\) |
| IP-646 | Selection-Corrected Evaluator (SCE) | 评估/统计 | 校正 best-of-\(M\) checkpoint 与训练中窥探造成的乐观偏差；过刀隔离集/序贯检验/显式去偏，记选择税 \(T_{sel}\) |
| IP-647 | Train–Certify Separation Gate (TCSG) | 审计/准入 | 判定评估数据生成过程是否独立于训练回路（种子/场景/奖励模型/模型选择）；聚合 Ω_rl、Ω_cov，统一准入 |

### 0.2 上级模块适配表（v31 + … + v37 → v38）

| 上级模块 | v38 适配 |
|---|---|
| IP-640 SCPC | 训练环境的 \(p_{sim}\) 参与策略优化时，SCPC 的 \(\Omega_{sim}\) 必须标 `in_training_loop=true`；其容差不得同时用于评估 |
| IP-641 CEA | 证书 claim 的「全场景」必须有与训练支撑 \(P\) 的覆盖关系；\(S_c\subseteq E_c\) 升级为 \(S_c\subseteq E_c\cap\mathrm{supp}(P)\) |
| IP-642 S2RW | 见证独立性从「物理原理不同源」升级为「数据生成过程不同源」：种子、场景、奖励模型、标注均需分离 |
| IP-643 CCPA | 总税单并入 \(T_{rl},T_{scale},T_{sel}\)；补集审计对象从证书并集扩展到训练支撑补集 \(U\) |
| IP-628 DPCA | 示范集若来自策略自身 rollout，标 `self_generated=true`，示范税按奖励税上浮 |
| IP-629 CTO | 前向不变检验必须在部署测度 \(Q\) 上给出覆盖系数，而非仅在训练占用测度 \(P\) 上 |
| IP-631 TDCA | 三元一致性增加「训练分布↔部署分布」一致性；SCE 去偏失败即触发 CCR |
| IP-635 CCR | 回滚条件新增「尾部越界」「补集未接管」「选择未去偏」三类 |

## 1. 增量符号体系（DVR-v38）

| 符号 | 含义 |
|---|---|
| \(\pi_\theta\) | 待认证的 RL 策略；\(\theta\) 为网络参数 |
| \(r_{task}\) | 任务奖励；\(c_{safe}\) 为逐步安全代价（非负） |
| \(\lambda\) | 安全罚金系数，训练目标 \(\max_\theta \mathbb E_{\pi_\theta}[\sum_t\gamma^t(r_{task}-\lambda c_{safe})]\) |
| \(C_i=\sum_{t}\gamma^t c_{safe}(s_t,a_t)\) | 第 \(i\) 条轨迹的折扣累计安全代价 |
| \(J_c(\pi)=\mathbb E_{\pi}[C_i]\) | 期望安全代价（训练实际优化的量） |
| \(c_{max}\) | 单轨迹安全代价上界（硬约束/监管给定） |
| \(\mathrm{CVaR}_\alpha\) | 上尾条件风险：\(\mathbb E[C\mid C\ge\mathrm{VaR}_\alpha(C)]\)，\(\alpha\) 为尾部质量 |
| \(\Omega_{rl}\) | 策略安全域：满足逐轨迹 \(C_i\le c_{max}\) 且 \(\mathrm{CVaR}_\alpha\le c_{max}\) 的轨迹/状态集 |
| \(D_{rl}\) | 尾部越界集：\(C_i>c_{max}\) 或 \(\mathrm{CVaR}_\alpha>c_{max}\) 的轨迹 |
| \(d^\pi(s)\) | 策略诱导的状态占用测度（训练测度 \(P\)） |
| \(Q\) | 部署/目标测度（由场景目录、运行日志或显式声明给出） |
| \(\mu\) | 采样参考测度（并行环境实际访问的分布） |
| \(C(\pi,Q)=\sup_s \frac{dQ(s)}{dP(s)}\) | 覆盖系数（concentrability）；经验上用密度比分位数估计 |
| \(\mathrm{supp}(P)\) | 训练支撑（按状态分辨率/哈希取并集） |
| \(U=\mathrm{supp}(Q)\setminus\mathrm{supp}(P)\) | 训练补集/未覆盖长尾；\(Q(U)\) 为其部署质量 |
| \(N\) | episode 数；\(N_{eff}\) 为去相关后的有效独立样本数 |
| \(\rho\) | 并行环境间相关系数；\(N_{eff}=N/(1+(m-1)\rho)\)，\(m\) 为并行副本数 |
| \(T_{scale}\) | 规模税：\(T_{scale}=\tau_{cov}Q(U)+\tau_{conc}(C-C_0)_++\tau_{eff}(N/N_{eff}-1)\) |
| \(M\) | 参与选择的 checkpoint/seed/hyper-config 数 |
| \(\hat S_i=S_i+\varepsilon_i\) | 第 \(i\) 个候选的带噪安全估计；\(\varepsilon_i\) 独立次高斯，尺度 \(\sigma\) |
| \(b_{sel}\) | 选择去偏量：\(b_{sel}=\sigma\sqrt{2\ln(2M/\delta)}\) |
| \(T_{sel}\) | 选择税：\(T_{sel}=\tau_{sel}\,b_{sel}+\tau_{peek}\,n_{peek}\) |
| \(T_{rl}\) | 奖励税：\(T_{rl}=\tau_{rl}(\mathrm{Vol}(D_{rl})+(\mathrm{CVaR}_\alpha-c_{max})_+)+\kappa_\lambda(\lambda_{loose})\) |
| \(\mathcal{D}_{train},\mathcal{D}_{eval}\) | 训练与评估的数据生成过程（DGP），含种子、场景、奖励模型、标注 |
| \(I_{ind}\) | 评估独立性判定：\(\mathcal{D}_{eval}\cap\mathcal{D}_{train}=\varnothing\) 且未被模型选择污染 |
| cert_rl / cert_cov / cert_sel | 三个子证书；cert_all 为其聚合 |
| SATS | Scale-Aware Train–Certify Separation |

## 2. 关键算法骨架（新增 IP-644~IP-647）

#### IP-644 RSSA（离线；奖励塑形安全审计）

```
Algorithm: RSSA_Audit
Input: 策略 π、训练奖励 r=r_task-λ·c_safe、安全代价 c_safe、硬约束版本 v_hard、
       轨迹样本 D={τ_i}、单轨迹上界 c_max、尾部水平 α、期望预算 d、校准集 D_cal
Output: Ω_rl、越界率 Viol、CVaR_α、奖励冲击 gap_hack、奖励税 T_rl、cert_rl

1. // 均值预算只是弱证据：先标注「只有均值」的证书不可签发
2. if only J_c available and d/α > c_max: return REJECT("mean_budget_insufficient")
3. for each τ_i in D:
4.     C_i ← Σ_t γ^t c_safe(s_t,a_t)
5.     viol_i ← [C_i > c_max] ∨ [∃t: c_safe > c_step_max]
6.     if viol_i: D_rl.insert(τ_i) else Ω_rl.insert(τ_i)
7. Viol ← |D_rl|/|D|;  CVaR_α ← TailMean({C_i}, α)
8. // 奖励黑客：关掉罚金后的奖励反事实增益（无惩罚会多拿多少）
9. gap_hack ← E_π[r_task | high_c_safe] - E_π[r_task | low_c_safe]
10. // λ 是否被调到「刚好过均值」
11. λ_loose ← max(0, (d/α - c_max)) / c_max
12. T_rl ← τ_rl·(Vol(D_rl) + (CVaR_α - c_max)_+) + κ_λ·λ_loose
13. cert_rl ← Sign(π_hash, v_hard, c_max, α, Viol, CVaR_α, λ, provenance)
14. return Ω_rl, Viol, CVaR_α, gap_hack, T_rl, cert_rl
```

说明：第 2 行是硬性入口——只要 \(\alpha\) 选得足够小使 \(d/\alpha>c_{max}\)，「均值达标」在数学上就不可能推出尾部安全。第 9 行把「高代价时刻是否恰好也是高奖励时刻」当作奖励黑客的代理指标。

#### IP-645 CSC（离线/周期；覆盖-规模认证）

```
Algorithm: CSC_Certify
Input: 训练占用样本 P={s_j}~d^π、部署测度模型 Q、参考测度 μ、并行副本数 m、
       相关系数 ρ、状态分辨率 δ_s、覆盖系数上限 C_0、补集清单指引
Output: 覆盖系数 C、补集 U 及质量 Q(U)、有效样本 N_eff、规模税 T_scale、cert_cov

1. Ω_train ← UnionSupport(P, δ_s)              // 按分辨率/哈希求训练支撑
2. w(s) ← DensityRatioEstimator(P, Q)          // 分类器/核密度比 dQ/dP
3. C ← Quantile_0.95(w);  if C=∞ or C>C_0: raise CoverageWall(C)
4. U ← supp(Q) \ Ω_train                       // 关键：审补集，不数样本
5. Q_U ← Measure_Q(U)                          // 场景目录/生成模型给出质量
6. N_eff ← N/(1+(m-1)ρ)                         // 相关性折减；或 ESS=(Σw)^2/Σw^2
7. // 可证的规模-覆盖界（见命题 126）
8. bound ← sqrt(C/N_eff) + Q_U·c_max
9. if Q_U > 0: raise UncoveredTail(U, Q_U)      // 无论 N 多大都不给界
10. if N/N_eff > n_ratio_max: raise CorrelatedScale(N, N_eff)
11. T_scale ← τ_cov·Q_U + τ_conc·max(0,C-C_0) + τ_eff·max(0,N/N_eff-1)
12. cert_cov ← Sign(C, U, Q_U, N, N_eff, m, ρ, Q_provenance, bound)
13. return C, U, Q_U, N_eff, T_scale, cert_cov
```

说明：第 3~6 行把「规模」拆成三个不可互相替代的量：密度比 \(C\)（迁移难度）、补集 \(Q(U)\)（盲区质量）、有效样本 \(N_{eff}\)（真实证据量）。只报 \(N\) 是把并行副本数当成信息量。

#### IP-646 SCE（离线；选择偏差校正）

```
Algorithm: SCE_Correct
Input: M 个候选及带噪安全估计 {Ŝ_i}、隔离集 D_hold（未参与选择）、
       噪声尺度 σ、置信 δ、训练中的窥探次数 n_peek、选择规则
Output: 去偏后安全下界 S_lcb、选择税 T_sel、cert_sel

1. // 情况 A：选择与报告共用数据 → 必须去偏或拒绝
2. if D_hold = ∅:
3.     b_sel ← σ·sqrt(2·ln(2M/δ))
4.     S_lcb ← max_i Ŝ_i - b_sel
5.     warn("no_holdout_deflated")
6. // 情况 B：有未触碰的隔离集 → 在隔离集上重估，选择偏差消失
7. else:
8.     i* ← argmax_i Ŝ_i
9.     S_lcb ← LowerCI_Eval(π_{i*}, D_hold, δ)
10.     b_sel ← max_i Ŝ_i - S_lcb        // 记录实际乐观偏差
11. // 训练中反复按评估挑 checkpoint 的「窥探」单独计费
12. T_sel ← τ_sel·b_sel + τ_peek·n_peek
13. cert_sel ← Sign(M, b_sel, D_hold_hash, n_peek, S_lcb)
14. return S_lcb, b_sel, T_sel, cert_sel
```

说明：第 3 行是经典 best-of-\(M\) 去偏；第 6~10 行说明最干净的解法不是「算得更准」，而是**让选择看不到最终报告用的数据**。第 12 行把「边训边按 eval 挑」的隐性多重比较显式收费。

#### IP-647 TCSG（每轮/部署前；训练-认证分离与聚合）

```
Algorithm: TCSG_Gate
Input: DGP_train、DGP_eval、Ω_rl、cert_rl、cert_cov、cert_sel、硬约束版本 v_hard、
       税率 τ=(τ_rl,τ_scale,τ_sel,τ_peek,...)、预算 B_max
Output: 独立性判定 I_ind、总税单 T_total、准入 admit、组合证书 cert_all

1. // 数据生成过程独立性（不是物理原理独立性）
2. shared ← Overlap(DGP_train, DGP_eval)   // 种子/场景/地图/奖励模型/标注
3. if shared.seed ∨ shared.scene ∨ shared.reward_model ∨ shared.labels:
4.     I_ind ← false; raise SelfCertification(shared)
5. if shared.used_in_model_selection: I_ind ← false; raise EvalLeakage
6. // 分布偏移方向的独立性秩（接 v37 S2RW）
7. for each shift direction v in ShiftBasis(Q):
8.     if no independent witness w: raise BlindDirection(v)
9. T_total ← T_prior+T_diff+T_demo+T_proj+T_eth+T_clar+T_sim+T_claim
10.          + T_rl + T_scale + T_sel
11. if v_hard not satisfied: admit ← "reject"           // A78：罚金不能替代硬约束
12. elif Q(U) > 0 and not explicitly_handed_over(U): admit ← "reject"
13. elif I_ind = false: admit ← "reject"                // 或 "third_party_audit"
14. elif T_total > B_max: admit ← "reject"
15. else: admit ← "accept"
16. cert_all ← Sign(Ω_rl, C, U, N_eff, CVaR_α, M, b_sel, I_ind,
                    v_hard, T_total, B_max, all_hashes)
17. return I_ind, T_total, admit, cert_all
```

## 3. 复杂度分析

| 环节 | 复杂度 | 说明 |
|---|---|---|
| RSSA_Audit | \(O(\lvert D\rvert H + \lvert D\rvert\log\lvert D\rvert)\) | 逐轨迹累加 + 分位数/CVaR 排序；可流式估 VaR |
| CSC_Certify | \(O(N d + n_Q + N\log N)\) | 密度比分类器主导；支撑并集用哈希/空间索引 |
| SCE_Correct | \(O(M + \lvert D_{hold}\rvert)\) | 去偏为常数级；隔离集重估线性 |
| TCSG_Gate | \(O(\#\text{sources} + d_Q^3)\) | 哈希比对 + 偏移方向秩分解 |
| **训练侧增量** | **\(O(H)\)/步（代价记账）** | 审计可离线；在线只累计 \(C_i\) 与检查硬边界 |

## 4. 正确性论证

**公理 A78（奖励罚金不可写入硬底线）**：对任意训练奖励 \(r_{task}-\lambda c_{safe}\) 与任意期望预算 \(d\)，(i) 真实物理硬约束 \(\Pi_{phys}\)、伦理硬约束 \(\Pi_{eth}\)、逐步安全上界 \(c_{step,max}\) 均不可被 \(\lambda\)、\(d\) 或 CVaR 水平 \(\alpha\) 覆盖；(ii) cert_rl 只能作为「在声明尾部水平与已覆盖测度下」的条件性证据。理由：若允许调小 \(\lambda\) 或放大 \(d\) 就改写硬约束，等价于承认「把罚金标价调低就改变了碰撞是否发生」。

**命题 125（均值-尾部安全间隙）**：设轨迹代价 \(C\ge0\)、\(\mathbb E[C]=J_c\le d\)。则对任意 \(c_{max}\) 与尾部水平 \(\alpha\in(0,1]\)，有 \(\Pr[C>c_{max}]\le d/c_{max}\) 且 \(\mathrm{CVaR}_\alpha(C)\le d/\alpha\)。因此当 \(d/\alpha>c_{max}\) 时，「期望预算达标」不能推出尾部安全，且存在 \(J_c\le d\) 而 \(\mathrm{CVaR}_\alpha>c_{max}\) 的策略。证明：由 Markov 不等式得第一式；由 \(\mathbb E[C]\ge \alpha\,\mathbb E[C\mid C\ge\mathrm{VaR}_\alpha]=\alpha\,\mathrm{CVaR}_\alpha\) 得第二式；令代价以概率 \(\alpha\) 取 \(d/\alpha\)、其余取 0 即达上界，故界是紧的。∎

**命题 126（规模-覆盖分离界）**：设训练占用测度为 \(P\)、部署测度为 \(Q\)，且 \(Q\ll P\)、密度比 \(w=dQ/dP\le C\)。对任意有界损失 \(\ell\in[0,c_{max}]\)，有 \(\mathbb E_Q[\ell]\le C\,\mathbb E_P[\ell]\)。以 \(N_{eff}\) 个有效独立样本估计 \(\mathbb E_P[\ell]\)，则以概率 \(\ge1-\delta\)：
\[
\mathbb E_Q[\ell]\ \le\ C\Big(\hat{\mathbb E}_{P}[\ell]+c_{max}\sqrt{\tfrac{\ln(1/\delta)}{2N_{eff}}}\Big).
\]
若 \(Q(U)>0\) 而 \(P(U)=0\)，则不存在只依赖 \(N\) 的有限界，必须单独计入 \(Q(U)\cdot c_{max}\)。证明：第一式由重要性采样/Radon–Nikodym 导数给出；第二式对 \(P\) 上独立样本用 Hoeffding 再乘 \(C\)；补集方向 \(P(U)=0\) 使 \(w\) 在 \(U\) 上无定义，任何 \(P\)-样本都与 \(U\) 上的损失无关，故界与 \(N\) 无关。∎
推论：当维度或时域增长使 \(C\) 以超线性增长时，要保持同一误差需 \(N_{eff}\gtrsim C^2\)——这就是「规模墙」。

**命题 127（best-of-\(M\) 选择乐观偏差）**：设 \(\hat S_i=S_i+\varepsilon_i\)，\(\varepsilon_i\) 独立、\(\mathbb E\varepsilon_i=0\)、次高斯尺度 \(\sigma\)，选择 \(i^*=\arg\max_i\hat S_i\)。则对高斯噪声，\(\mathbb E[\max_i\hat S_i]-\max_i S_i=\sigma\sqrt{2\ln M}\,(1-o(1))\)；更一般地，以概率 \(\ge1-\delta\) 有 \(\max_i\hat S_i\le\max_iS_i+\sigma\sqrt{2\ln(M/\delta)}\)。故若直接报告被选中的 \(\hat S_{i^*}\)，其对真实安全的乐观偏差至少为 \(\sigma\sqrt{2\ln M}\) 量级，必须减去 \(b_{sel}\) 或在隔离集上重估。证明：对 \(\{\varepsilon_i\}\) 用并集界/高斯极值渐近 \(\Pr[\max_i\varepsilon_i>t]\approx M e^{-t^2/2\sigma^2}\)，令其等于 \(\delta\) 解出 \(t=\sigma\sqrt{2\ln(M/\delta)}\)；下界由同一极值渐近给出。∎

**命题 128（训练-认证同源不可辨识）**：若评估 DGP \(\mathcal D_{eval}\) 与训练 DGP \(\mathcal D_{train}\) 共享测度（同种子/场景/奖励模型），或评估数据参与过模型选择，则仅凭该评估无法区分「策略真实变安全」与「策略利用了共享测度/奖励模型的漏洞」。形式化地，在同源测度 \(\mu\) 上得分相同的两个策略，可在 \(\mathrm{supp}(\mu)\) 之外行为任意不同而证书完全一致。证明：评估只读取 \(\mu\)-可测的量；改变策略在 \(\mu\)-零测集（或共享奖励模型未分辨的方向）上的行为不改变任何评估统计量，故不可辨识。需独立 DGP 与至少一个分布偏移方向上的独立证人。∎

**定理 24（可扩展训练-认证分离可靠性）**：若 (i) RSSA 按 A78 与命题 125 认证逐轨迹界与 \(\mathrm{CVaR}_\alpha\le c_{max}\)；(ii) CSC 报告 \(C,U,Q(U),N_{eff}\) 且 \(U\) 已显式接管（否则拒绝）；(iii) SCE 按命题 127 给出 \(b_{sel}\) 去偏或隔离集重估；(iv) TCSG 按命题 128 确认评估 DGP 独立且分布偏移各方向有独立证人；(v) \(T_{total}\le B_{max}\)。则部署满足：(a) 尾部越界率与 \(\mathrm{CVaR}\) 不超声明水平（在 \(Q\ll P\) 时误差 \(\le C(\hat{\mathbb E}_P+c_{max}\sqrt{\ln(1/\delta)/2N_{eff}})+Q(U)c_{max}\)）；(b) 报告安全值对选择偏差的乐观量 \(\le b_{sel}\)；(c) 训练-认证同源自证被排除；(d) 补集/同源/超预算情形拒绝或第三方接管概率 \(=1\)。证明：(a) 合并命题 125 的尾部界与命题 126 的迁移界；(b) 由命题 127 的去偏；(c) 由 TCSG 的 DGP 独立判定与命题 128；(d) 由 TCSG 第 11~14 行的准入逻辑与 A78。∎

**硬门 62（可扩展 RL 训练认证）**：任何 RL 训练所得策略的证书必须经 RSSA → CSC → SCE → TCSG 链式校验；cert_all = Sign(Ω_rl, C, U, N_eff, CVaR_α, M, b_sel, I_ind, v_hard, T_total, B_max, all_hashes)；奖励税 \(T_{rl}\)、规模税 \(T_{scale}\)、选择税 \(T_{sel}\) 不可压缩；禁止用 \(\lambda\)、期望预算 \(d\) 或大 \(N\) 替代硬约束与尾部证明；禁止用训练同源评估或参与模型选择的评估数据签发证书；补集 \(U\) 必须逐项审计或显式接管，禁止以样本/场景/checkpoint 条目数替代并集覆盖与有效样本数。

## 5. 实验设计

- **RSSA 奖励塑形审计**：
  - (gv) 均值-尾部分离：构造 \(J_c\) 相同、CVaR 不同的策略，验证「均值通过、尾部失败」，拟合 \(\mathrm{CVaR}\le d/\alpha\) 的紧性（命题 125）。
  - (gw) 奖励黑客/罚金规避：让高奖励时刻与高代价时刻重合，关掉罚金做反事实，测 `gap_hack` 与 λ 退火后的越界率。

- **CSC 规模与覆盖**：
  - (gx) 规模曲线：固定补集 \(U\)，把 \(N\) 从 \(10^3\) 扫到 \(10^9\)，测训练分布与 OOD 部署测度上的安全，观察「OOD 平台期」（命题 126）。
  - (gy) 覆盖系数规模墙：增大状态维数/时域，测 \(C\) 与达标所需 \(N_{eff}\)，验证 \(N_{eff}\gtrsim C^2\)。
  - (gz) 并行相关性：共享种子/地图，测 \(N_{eff}/N\) 随副本数与 \(\rho\) 的衰减及 \(T_{scale}\)。

- **SCE 选择校正**：
  - (ha) best-of-\(M\)：扫 \(M\) 与噪声 \(\sigma\)，测报告值乐观量对比 \(\sigma\sqrt{2\ln M}\)，比较无去偏、减 \(b_{sel}\)、隔离集重估（命题 127）。

- **TCSG 独立性与耦合**：
  - (hb) 同源评估消融：共享奖励模型/场景 vs 独立 DGP + 红队，测自证成功率与 `BlindDirection` 检出（命题 128）。
  - (hc) 长尾 8h 测试（隧道+暴雨+施工区+传感器污损）：对比 v31~v37，测尾部越界率、CVaR、补集质量 \(Q(U)\)、选择偏差、接管率与总税单。

## 6. 已知风险与缓解

| 编号 | 风险 | 缓解 |
|---|---|---|
| R261 | 把 \(\lambda\)/期望预算调到「刚好过均值」，尾部危险时刻被平均掉 | RSSA 强制逐轨迹界+CVaR；\(d/\alpha>c_{max}\) 直接拒签；λ 退火留痕 |
| R262 | 规模幻觉：\(N\) 很大但 \(C\) 高、\(U\) 未覆盖，置信区间窄而结论空 | CSC 只认 \(C,U,N_{eff}\)；补集必须显式接管；规模墙告警 |
| R263 | best-of-\(M\)/按 eval 反复挑 checkpoint 的乐观偏差 | SCE 去偏 \(b_{sel}\) 或隔离集重估；预注册 \(M\) 与窥探次数；选择税 |
| R264 | 训练与评估共用仿真器/场景/奖励模型，形成自证闭环 | TCSG 判定 DGP 独立性；独立红队；评估数据不得参与模型选择 |
| R265 | 并行环境相关、课程/DR 范围被话术拉宽，条目数冒充覆盖 | 报 \(N_{eff}\) 与 DR 溯源；按并集而非切片数审计；超限触发接管 |

**本轮最大风险**：**规模-奖励同源共谋盲区**——训练器和评估器共用同一仿真器、同一奖励模型、同一批场景，海量并行 rollout 把「训练分布上的平均安全」估得越来越精确，best-of-\(M\) 又把报告值越抬越高；而真正没被采到的补集 \(U\) 上的长尾既不在置信区间里，也不在任何人的实验台账里。系统最终把「置信区间极窄」误当成「覆盖了真相」，把「最优 checkpoint」误当成「安全策略」。

**结尾一句话**：本轮最大的风险是——当安全只剩奖励里的一个可调价码、当规模被当成证据、当训练器与评估器共用同一分布并从中挑出最好看的那一个时，\(N\to\infty\) 只会把「在自我生成的分布上平均安全」算得越来越精确，却对补集 \(U\) 里的长尾给不出任何界；**证书的置信区间越窄，它可能覆盖的真相反而越少**。
<!-- ARTIFACT:END -->
