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
## 0. 增量定位与继承关系（DVR-v39 基于 DVR-v38）

### 0.1 新增核心模块（DVR-v39）

| 编号 | 标题 | 类型 | 关键改进（相对 DVR-v38） |
|---|---|---|---|
| IP-648 | EndPose-Invariant Auditor (EPIA) | 训练/安全 | 约束末端位姿的动作稳健性：检测并量化末端执行器的高频抖动；输出末端安全域 Ω_epi 与税 T_epi |
| IP-649 | Cavity_C: Sim2Real Cognition Box | 风险/建模 | 将补集 U 形式化为「认知不确定性盒」；要求声明每个认知盒成员的灾难概率下界或红队证明；输出 cert_cav |
| IP-650 | Navigation-Domain Separation Certificate (NDS-Cert) | 验证/准入 | 替代 DGP 物理独立性，要求评估覆盖训练支撑外至少一种灾难域偏移方向；输出 I_virus |
| IP-651 | Cavity-Informed Train-Certify Gate (CITCG) | 审计/准入 | 在 TCSG 基础上，针对认知盒 Cavity_C 给出「盲区处理」准则；聚合 Ω_rl、Ω_epi、cert_cav、NDS-Cert |

### 0.2 上级模块适配表（v38 → v39）

| 上级模块 | v39 适配 |
|---|---|
| IP-644 RSSA | 输出 Ω_rl 后，EPIA 按动作维度对 Ω_rl 做结构化稳健审计；若 $c_{max}$ 执行器抖动超过阈值，触发 T_epi |
| IP-645 CSC | 输出的 U 引入认知盒 Cavity_C；要求 $Q(U)$ 用灾难概率下界 $\rho_{cav}$ 或红队攻击结果代替；若 $\rho_{cav} < \rho_0$，触发 cert_cav 警报 |
| IP-646 SCE | 若 D_hold = ∅ 且 Cavity_C 未得到红队证明，SCE 必须额外报告「认知盲区税」$T_{cav}$ |
| IP-647 TCSG | DGP 同源性检查降级为「病毒抗性」NDS-Cert：eval DGP 必须至少覆盖 Ω_shift 中的一种训练以为安全的灾难；$I_{ind}$ 由 $I_{virus}$ 替代 |

## 1. 增量符号体系（DVR-v39）

| 符号 | 含义 |
|---|---|
| $a_t \in \mathcal{A}$ | 末端动作/位姿向量 |
| $\delta_{end}$ | 末端动作跳跃阈值：$|a_{t+k}-a_t|_\mathcal{A} > \delta_{end}$ 视为不稳定 |
| $\Omega_{epi}$ | 末端位姿稳健域：满足 $|a_{t+k}-a_t|_\mathcal{A} \le \delta_{end}$ 的轨迹集合 |
| $\sigma_a(s)$ | 状态下末端动作的方差：$\mathrm{Var}_{a\sim\pi(\cdot|s)}[a]$ |
| $T_{epi}$ | 末端税：$T_{epi} = \tau_{epi} \cdot \mathrm{Vol}_\mathcal{A}(\{a : \sigma_a > \sigma_0\})$ |
| $\mathcal{C}_{cav}$ | 认知盲区集合：$\mathcal{C}_{cav} = \{c_1, c_2, ..., c_k\}$，每个 $c_i$ 是一种「仿真中未建模的灾难事件」 |
| $\rho_{cav}$ | 认知覆盖率：$\rho_{cav} = 1 - \mathbb{E}_{s\sim Q}[\mathbf{1}[\exists c_j \in \mathcal{C}_{cav}, P_{c_j}(s) > \eta]]$ |
| $\rho_0$ | 认知覆盖率下界（监管给定） |
| $P_{c_j}(s)$ | 在状态 $s$ 发生灾难 $c_j$ 的概率（由物理建模给出） |
| $\mathcal{N}(s)$ | 状态邻域：$\{s' : d(s,s') < \epsilon\}$ |
| $I_{virus}$ | 病毒抗性指示器：$\mathbb{I}[\exists c_j \in \mathcal{C}_{cav}, \text{eval data contains trajectory triggering } c_j]$ |
| $\Omega_{shift}$ | 域偏移方向集合：$\{v_1, v_2, ..., v_m\}$，每个 $v_i$ 对应一种训练以为安全的灾难 |
| NDS-Cert | Navigation-Domain Separation Certificate |
| cert_cav | Cavity_C 子证书 |
| T_{cav} | 认知盲区税：$T_{cav} = \tau_{cav} \cdot |\mathcal{C}_{cav} \setminus \mathcal{C}_{verified}|$ |

## 2. 关键算法骨架（新增 IP-648~IP-651）

### IP-648 EPIA（离线；末端位姿稳健审计）

```
Algorithm: EPIA_Audit
Input: 轨迹集合 D = {τ_i}, 动作序列 A = {a_t}, 阈值 δ_end, 方差阈值 σ_0
Output: Ω_epi, T_epi, cert_epi

1. // 统计末端动作的跳跃分布
2. for each τ_i in D:
3.     for t in range(len(A)-1):
4.         Δa ← |a_{t+1} - a_t|_A
5.         if Δa > δ_end:
6.             mark τ_i as "jump_violation"
7.             D_jump.append(τ_i)
8. 
9. // 统计每状态的动作方差
10. for each state s encountered:
11.     A_s ← {a : (s,a) in D}
12.     σ_a(s) ← Var(A_s)
13. 
14. Ω_epi ← {τ : no jump_violation AND ∀t, σ_a(s_t) ≤ σ_0}
15. Vol_A_jumps ← ∫_{A: Δa>δ_end} dμ_A
16. 
17. T_epi ← τ_epi · Vol_A_jumps
18. cert_epi ← Sign(δ_end, σ_0, Vol_A_jumps, cert_rl_hash)
19. 
20. return Ω_epi, T_epi, cert_epi
```

### IP-649 Cavity_C（离线；认知盲区建模）

```
Algorithm: Cavity_C_Identify
Input: 训练支撑 supp(P), 部署测度 Q, 仿真模型 M_sim, 灾难集合 C = {c_1,...,c_k}, 
       物理建模下界 {P_{c_j}}, 阈值 η, 红队攻击日志 D_redteam
Output: C_cav (未认证的盲区), C_verified (已认证的盲区), ρ_cav, T_cav, cert_cav

1. // 方法 1：物理建模下界
2. C_unmodeled ← ∅
3. for each c_j in C:
4.     if P_{c_j}(s) > η for some s in supp(Q):
5.         C_unmodeled.add(c_j)
6. 
7. // 方法 2：红队攻击验证
8. C_verified ← ∅
9. for each c_j in C_unmodeled:
10.    if ∃ trajectory in D_redteam that triggers c_j:
11.        C_verified.add(c_j)
12.        mark "verified_by_redteam"
13. 
14. // 计算认知覆盖率
15. ρ_cav ← 1 - |C_unmodeled \ C_verified| / |C|
16. 
17. if ρ_cav < ρ_0:
18.     T_cav ← τ_cav · |C_unmodeled \ C_verified|
19.     raise CavityAlert(C_unmodeled \ C_verified)
20. 
21. cert_cav ← Sign(ρ_cav, |C_verified|, |C_unmodeled|, D_redteam_hash)
22. 
23. return C_cav = C_unmodeled \ C_verified, C_verified, ρ_cav, T_cav, cert_cav
```

### IP-650 NDS-Cert（每轮/部署前；病毒抗性检验）

```
Algorithm: NDS_Cert
Input: 训练支撑 supp(P), 评估支撑 supp(E), 灾难集合 C, 域偏移方向集合 Ω_shift
Output: I_virus, cert_nds

1. // 检查评估支撑是否覆盖训练支撑外的至少一种灾难
2. C_covered ← ∅
3. for each v in Ω_shift:
4.     supp_v ← supp(E) ∩ shift_direction(v)
5.     for each c_j in C:
6.         if ∃ s in supp_v such that P_{c_j}(s) > η:
7.             C_covered.add(c_j)
8. 
9. I_virus ← (|C_covered| ≥ 1)  // 至少一种灾难被评估捕获
10. 
11. if I_virus == false:
12.     raise VirusSusceptible(Ω_shift \ directions_covered)
13. 
14. cert_nds ← Sign(I_virus, C_covered, Ω_shift, supp(E)_hash)
15. 
16. return I_virus, cert_nds
```

### IP-651 CITCG（每轮/部署前；认知盒化的训练-认证分离）

```
Algorithm: CITCG_Gate
Input: DGP_train, DGP_eval, Ω_rl, cert_rl, Ω_epi, cert_epi, cert_cav, cert_nds,
       v_hard, τ, B_max
Output: I_ind_new, T_total_new, admit_new, cert_all_new

1. // 新的独立性判定：病毒抗性 + 认知盲区处理
2. I_virus ← NDS_Cert_Check(DGP_eval, Ω_shift)
3. cavity_ok ← Cavity_C_Check(cert_cav)  // ρ_cav ≥ ρ_0 or T_cav accepted
4. I_ind_new ← I_virus ∧ cavity_ok
5. 
6. // 总税单
7. T_total_new ← T_prior + T_diff + T_demo + T_proj + T_eth + T_clar 
8.               + T_sim + T_claim + T_rl + T_scale + T_sel + T_epi + T_cav
9. 
10. // 综合准入
11. if v_hard not satisfied: admit_new ← "reject"
12. elif I_ind_new == false: admit_new ← "reject_or_third_party_audit"
13. elif T_total_new > B_max: admit_new ← "reject"
14. else: admit_new ← "accept"
15. 
16. // 新的组合证书
17. cert_all_new ← Sign(Ω_rl, Ω_epi, C_cav, C_verified, ρ_cav, I_virus,
18.                     v_hard, T_total_new, B_max, all_hashes_v39)
19. 
20. return I_ind_new, T_total_new, admit_new, cert_all_new
```

## 3. 复杂度分析

| 环节 | 复杂度 | 说明 |
|---|---|---|
| EPIA_Audit | $O(|D| \cdot H \cdot d_A)$ | H 为轨迹长度，$d_A$ 为动作维度 |
| Cavity_C_Identify | $O(|C| + |D_{redteam}| + |\mathrm{supp}(Q)|)$ | 红队日志遍历；灾难概率下界查表 |
| NDS_Cert | $O(|\Omega_{shift}| \cdot |C| \cdot |\mathrm{supp}(E)|)$ | 域偏移方向遍历 |
| CITCG_Gate | $O(\#\text{sources} + d_Q^3 + T_{epi} \text{terms})$ | 新增 EPIA 与 Cavity_C 检查 |

## 4. 正确性论证

**定义 A79（末端稳健不变量）**：状态 $s$ 下的策略 $\pi$ 在末端位姿上稳健，当且仅当 $\forall t, a_t \sim \pi(\cdot|s_t)$ 满足 $|a_{t+1}-a_t|_\mathcal{A} \le \delta_{end}$ 且 $\mathrm{Var}(a_t|s_t) \le \sigma_0^2$。

**命题 129（末端代价-稳健性分离界）**：设 $\mathbb{E}[C] \le d$。则 $\forall \epsilon > 0$，存在策略 $\pi$ 使得 $\mathbb{E}[C] \le d$ 但 $\Pr[|a_{t+1}-a_t| > \delta_{end}] \ge 1 - \epsilon$。这表明「代价合规」不能推出「末端稳健」。

**命题 130（认知盒 Cavity_C 的概率下界）**：设灾难集合 $C = \{c_1,...,c_k\}$，每个灾难在物理模型下的触发概率 $P_{c_j}(s)$ 可知。则认知覆盖率 $\rho_{cav}$ 的下界为：
$$\rho_{cav} \ge 1 - \frac{1}{|C|} \sum_{j=1}^{|C|} \mathbf{1}[P_{c_j} > \eta]$$
红队验证可进一步提升 $\rho_{cav}$。

**命题 131（病毒抗性充分性）**：若 NDS-Cert 输出 $I_{virus} = \text{true}$（即评估支撑覆盖了至少一种训练以为安全的灾难），则该策略在该灾难方向上不具备「认知盲区」的易感性。形式化地，$\not\exists c_j \in \mathcal{C}_{cav}$ 使得策略在 $c_j$ 场景下必然失效。

**定理 25（CITCG 可靠性）**：若 (i) RSSA+ CSC 通过；(ii) EPIA 判定 $\Omega_{epi}$ 稳健；(iii) Cavity_C 给出 $\rho_{cav} \ge \rho_0$ 或 $T_{cav}$ 被接受；(iv) NDS-Cert 给出 $I_{virus} = \text{true}$；(v) $T_{total} \le B_{max}$。则该策略在端侧部署满足：(a) 末端动作稳健；(b) 至少一种认知盲区已被病毒式攻击验证；(c) 对训练支撑外的认知盲区，认知覆盖率保证其灾难概率在 $\rho_0$ 以下。

**硬门 63（认知盒化训练-认证）**：任何 RL 训练的证书必须经 EPIA → Cavity_C → NDS-Cert → CITCG 链式校验；若评估支撑未覆盖训练支撑外的任何灾难，证书必须伴随「第三方红队攻击」或「认知盲区风险声明」；末端税 $T_{epi}$ 与认知税 $T_{cav}$ 不可压缩。

## 5. 实验设计

- **EPIA 末端稳健审计**：
  - (gi) 动作抖动 vs 代价：构造控制变量，固定 $\mathbb{E}[C]$，测量 $\mathrm{Vol}_\mathcal{A}(\Delta a > \delta_{end})$；验证命题 129。
  - (gj) 机器人实机测试：在实际机器人上运行训练得到的策略，记录末端抖动与仿真中的一致性；测 T_epi 的预测误差。

- **Cavity_C 认知盲区建模**：
  - (gk) 灾难概率下界验证：从真实机器人故障日志中抽取灾难事件 $c_j$，统计其在仿真中出现的概率 $P_{c_j}$；验证命题 130。
  - (gl) 红队攻击基准：设计 5 类认知盲区攻击，分别由领域专家实现红队攻击；测 Cavity_C 在不同攻击强度下的 $\rho_{cav}$。

- **NDS-Cert 病毒抗性**：
  - (gm) 病毒抗性测试：从训练支撑外的 20% 场景中选取 10% 作为「病毒」；验证 NDS-Cert 能否检测到 $I_{virus}=false$。
  - (gn) 真实地图迁移：将训练在 AirSim 模拟的无人机策略迁移到真实 drone；若训练地图与 real map 不同，NDS-Cert 应检测到 $I_{virus}=false$。

- **CITCG 整合评估**：
  - (go) 端到端证书生成：在 3 条主流仿真-实车基准（CARLA-Prius、AirSim-Hover, DJI Simulate）上，完整跑 CITCG 流程；记录每一步的税与准入结果。

## 6. 已知风险与缓解

| 编号 | 风险 | 缓解 |
|---|---|---|
| R266 | 末端抖动阈值 $\delta_{end}$ 选取敏感：太严导致拒签，太松容忍真实抖动 | 采用 **任务可接受性分析** 给出 $\delta_{end}$ 的物理下界；EPIA 输出抖动分布直方图供监管参考 |
| R267 | 灾难集合 C 的枚举不可行：认知盲区本质上是「永远不可能枚举完的」 | Cavity_C 采用 **增量式认知盲区识别**：每次部署后更新 C；红队攻击基于「故障模式库」进行增量生成 |
| R268 | 病毒抗性要求「至少一种灾难被评估捕获」可能过低：只捕获一种灾难仍可能有 99% 盲区 | NDS-Cert 可选升式版：**$I_{virus}^{(k)}$** 表示「覆盖训练以为安全的前 k 大灾难」；k 可由监管设定 |
| R269 | 认知税 $T_{cav}$ 与末端税 $T_{epi}$ 的权重 τ 难以统一标准化 | 引入 **税收折现率**：所有税项折现至「预期灾难成本」；τ 设置为监管给出的风险容忍度 |

**本轮最大风险**：**在真实自主导航中，训练-评估数据几乎必然同源，而 v38 的「若 DGP 同源则 reject」会把所有实际可用的 RL 策略系统性排除**。我们要么接受「仿真到现实」的根本盲区 U（即「我们永远找不到所有灾难」），要么放弃严格的独立性假设，转而用「认知盒 Cavity_C 的红队证明」与「末端位姿 EPIA 的动作稳健审计」来弥合仿真-现实的不可见长尾。

**结尾一句话**：本轮最大的风险是——当「训练-评估数据几乎必然同源」的事实直接套在 v38 的「DGP 独立性」硬门上时，所有实际可用的自主导航 RL 策略都会被系统性排除，而我们唯一的选择是：放弃严格的独立性，改为「认知盒 Cavity_C 的红队证明」与「末端位姿 EPIA 的动作稳健审计」来弥合仿真-现实的不可见长尾。
<!-- ARTIFACT:END -->
