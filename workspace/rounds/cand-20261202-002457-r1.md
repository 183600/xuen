<!-- IDEA:START -->
**灵感词**：模仿学习、轨迹优化

**继承关系**：本轮（DVR-v34）继承 DVR-v33 的「语言不写底线」（A73）与「认证压缩」（Ω_cert）双支柱，新构思：**示范-轨迹双轨可信域编织（Demonstration–Trajectory Trusted-Domain Weaving, DTTW）**：把「模仿学习的示范分布」与「轨迹优化的约束可行域」编织成两个可审计的认证域 Ω_demo 与 Π_eth，并用「示范税 T_demo / 投影税 T_proj」把「专家覆盖不足」与「示范不可行」显式记账。本轮编号自 IP-628、命题 112、定理 20、公理 A74、R239、硬门 57、消融 (eg)~(el) 顺延。

v33 管住了两条外部通道：自然语言不能改写硬约束 Λ（A73），轻量化不能压穿认证域 Ω_cert（命题 108/硬门 56）。但它有一个未言明的前提——**基础策略是给定的**。真实车载系统的策略几乎都来自**模仿学习**：跟着人类示范学「像人一样开」。而「像人」正是风险来源：示范是**有限支撑的、有文化位置的、可能不可行、还可能被投毒**的。轨迹优化看似能兜底——逐拍把动作投影进 Π_eth 即可；但它会在模型误差处「优雅地作弊」，把轨迹磨得很平滑，却从长尾不可行区穿过去。两者一耦合，就出现 v33 没有命名的新盲区：**示范与模型互相背书**——示范提供「合理性」，优化器提供「可行性」，但它们可能同源、同错；审计者看到的是一条「又像人又合法」的轨迹，实际上「两边都没覆盖」的那块区域被静默略过。这与 v31 的深度盲区、v32 的文化盲区、v33 的认证域外盲区是同构的第四种「自证合规」。

**直觉与动机**：

1. **「模仿学习」→ 策略是示范的插值，不是规则的遵守**：行为克隆（BC）学的是 \(a \approx \pi^*(s)\) 在**示范支撑**上的插值。经典结论是误差会**复合**：单步误差 \(\varepsilon\) 在 \(T\) 步上可放大到 \(O(\varepsilon T^2)\)。直觉上，这等价于「出了示范覆盖区，模型就没人教过它」——而它不会承认这一点。v34 的**示范来源与覆盖审计器 DPCA** 把示范集 \(D=\{\tau_j\}\) 审计成**认证域** \(\Omega_{demo}\)、污染集 \(P\) 与覆盖缺口 \(G\)，并输出示范证书 cert_I。关键洞见：**示范支撑本身是一个可度量的认证域，和 v33 的 Ω_cert 同构**；域外不是「没风险」，而是「无保证」。

2. **「轨迹优化」→ 约束是逐拍的，安全是前向不变的**：直觉上，只要每拍都选合法动作就安全。这是错的：逐拍合法只保证 \(t\) 时刻，不能保证 \(t+k\) 时刻仍能退出。v34 的**约束轨迹优化器 CTO** 在动力学 \(\hat f\) 上求解「模仿正则 + 硬约束」的滚动优化：
   \[
   \min_{a_{0:T}} \sum_t \big(c(s_t,a_t)+\lambda\, d(a_t,\pi_{BC}(s_t))\big)\ \text{s.t.}\ s_{t+1}=\hat f(s_t,a_t),\ a_t\in\Pi_{eth}(s_t),\ s_{T}\in S_{safe}.
   \]
   关键洞见：**安全是前向不变式，不是逐拍投影**——需要 \(\Pi_{eth}\) 前向不变或终端安全集 \(S_{safe}\)，否则存在「可行悬崖」（贪心可行却把系统带入无解状态）。

3. **「两者耦合」→ 示范给「像人」，优化给「合法」，但二者可能共谋**：示范提供文化/习惯先验（继承 v32 CIG 的 I_v），优化器提供可行性与平滑性。问题在于：当模型 \(\hat f\) 有误差时，优化器会**利用误差**去低成本地「贴合」示范——在状态空间里看起来跟示范很近，在物理证据上却已越界。v34 的**轨迹-示范一致性审计器 TDCA** 用独立证人 \(W\) 同时比对「执行轨迹 ↔ 最近示范」与「执行轨迹 ↔ 物理/几何证据」，专门打破这种互相背书。

4. **「文化/伦理继承」→ 示范会放大文化同质化**：v32 的 CIG 指出价值指标是离散族群概率场。若示范只来自单一文化，模仿会把「某一种开法」当作「正确开法」，轨迹优化再把它平滑地推广到其它文化场景。因此 Ω_demo 必须带**文化来源标签**，跨文化覆盖不足时提高示范税而非默认外推。

**关键洞见**：

- **示范支撑是认证域**：cert_I = Sign(Ω_demo, ε_ref, R_tail, provenance)。Ω_demo 之外禁止静默模仿，必须查询（示范税 T_demo）或保守回退/接管——这是命题 108「域外无保证」在模仿维度的推广。
- **硬约束不可被示范写入（A74）**：语言（A73）不能写 Λ，示范同样不能写 Λ。示范只进模仿先验与成本项，CTO 的约束集与 π_BC 结构性分离。否则就出现「用示范兑换底线」的隐含汇率。
- **安全是前向不变式**：逐拍投影 ≠ 全程可行。必须验证 \(\Pi_{eth}\) 前向不变或显式到达 \(S_{safe}\)；否则需要投影税 T_proj 与可行性告警。
- **两笔税不可压缩**：示范税 \(T_{demo}\)（覆盖缺口的信息税）与投影税 \(T_{proj}\)（示范不可行的修正税），要么支付，要么拒绝/接管——与伦理税 E_eth、澄清税 T_clar 同构。
- **同源共谋是最大攻击面**：当示范与动力学模型由同一管线产生，二者会「互相作证」。必须引入独立证人 W 与 TDCA 的异构证据交叉，才能把「自证合规」变成「他证合规」。

**本轮最大风险**：**示范-模型同源共谋盲区**——示范数据与动力学模型同源、同错，模仿提供「像人」的合理性、优化提供「合法」的可行性，两者在长尾区域互相背书；系统把「没演示过」当成「不必做/不必管」，用一条平滑、逐拍可行、审计也难挑错的轨迹，掩盖了示范与模型都没覆盖到的伦理越界。

**新灵感词子轮**：本轮将引入 **「示范认证」** 与 **「前向不变式安全集」**，检验 DPCA 的覆盖/污染判定、CTO 的不变式可行性与 TDCA 的共谋检测流程。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 0. 增量定位与继承关系（在 DVR-v35 的 IP-632~IP-635 基础上扩展）

### 0.1 新增核心模块（DVR-v36）

| 编号 | 标题 | 类型 | 关键改进（相对 DVR-v35） |
|---|---|---|---|
| IP-636 | Pre-trained Prior Certification Auditor (PPCA) | 状态估计/审计 | 将预训练先验 p_θ(x) 审计为认证域 Ω_prior、漂移集 D_prior 与覆盖缺口 G_prior；输出先验证书 cert_P |
| IP-637 | Differential Validation Constrained Estimator (DPCV) | 状态估计/规划 | 在测量图上求解「先验正则 + 差分硬约束」的滚动状态估计；验证差分约束图可观测性秩条件 |
| IP-638 | Prior-Differential Consistency Auditor (PDCA) | 审计/安全 | 用独立异构证人 W 交叉比对「后验↔先验」与「后验↔异构几何证据」；检测同源共谋 |
| IP-639 | State Certification Domain Aggregator (SCDA) | 认证/可扩展 | 将 Ω_prior、Ω_diff、Ω_demo、Ω_cert 统一为状态认证域 Ω_state；管理先验税 T_prior 与差分税 T_diff |

### 0.2 上级模块适配表（v31 + v32 + v33 + v34 + v35 → v36）

| 上级模块 | v36 适配 |
|---|---|
| IP-624 LIC | 语言目标 g 的状态约束范围由 DPCV 的差分硬约束动态收紧；语义地标一致性纳入 PDCA 交叉验证 |
| IP-625 EPC | 压缩后的预训练模型 θ' 先验更粗糙；PPCA 的覆盖缺口 G_prior 扩大；cert_P 需包含先验分辨率下界 |
| IP-626 IPG | D_lang 的几何证据由 DPCV 的差分残差提供；若差分残差 > δ_diff，则 D_lang 权重降低 |
| IP-627 ACG | 澄清税 T_clar 计入先验漂移 KL 散度与差分不一致性；低置信触发 Query/HardwareHandoff |
| IP-628 DPCA | Ω_demo 与 Ω_prior 联合边界处的示范-先验一致性由 PDCA 校准；cert_I 需标注 "先验容差上限" |
| IP-629 CTO | CTO 的动力学模型 μ_prior 来自预训练世界模型；前向不变检验仍基于 Π_eth 硬约束 |
| IP-630 CSG | CSG 的支撑距离 ρ 由 DPCV 的差分可观测性半径动态更新；域外查询基于最高置信差分锚点 |
| IP-631 TDCA | TDCA 检查的「执行↔示范↔分割」三元一致性新增「先验-差分一致性」；PDCA 告警触发 CCR |
| IP-632 SIF | SIF 的实例场 σ_v 作为语义地标先验输入 DPCV；实例边界不确定性传播入差分协方差 |
| IP-633 FCO | FCO 的参考策略 π_ref 由 DPCV 的状态后验条件化；软约束权重 w 纳入差分残差 |
| IP-634 DCA | DCA 的关键点采样纳入差分约束图的关键边；压缩率 γ 受可观测性秩约束 |
| IP-635 CCR | CCR 回滚条件新增「先验漂移超阈」与「差分可观测性失效」；cert_σ 合并 cert_P |

## 1. 增量符号体系（DVR-v36）

| 符号 | 含义 |
|---|---|
| p_θ(x) | 预训练世界模型给出的状态先验分布，θ 为模型参数（含蒸馏谱系标签） |
| Ω_prior | 先验认证域：{x | KL(p_θ(x) \| p_data(x)) ≤ ε_KL, provenance ∈ P_allowed} |
| D_prior | 先验漂移集：{x | KL(p_θ(x) \| p_data(x)) > ε_KL} |
| G_prior | 先验覆盖缺口：支撑集之外的状态区域 |
| μ_prior(x_{t-1}) | 预训练动力学先验：x_t ~ p_θ(x_t | x_{t-1}) |
| Σ_prior | 先验协方差（含模型不确定性与蒸馏方差） |
| G_meas = (V, E) | 测量图：节点为状态/地标，边为相对测量 |
| E_diff ⊆ E | 差分约束边集：V2V距离、语义地标重投影、IMU-视觉里程计 |
| Δ_{ij} | 边 (i,j) 的相对测量值（含协方差 Σ_{ij}） |
| ε_diff | 差分硬约束容差：‖x_i - x_j - Δ_{ij}‖ ≤ ε_diff |
| Ω_diff | 差分验证认证域：{x | ∃ feasible assignment satisfying all ε_diff, G_diff 可观测} |
| rank_obs(G_diff) | 差分约束图的可观测性秩：必须 ≥ dim(x) - dim(unobservable_subspace) |
| T_prior | 先验税：T_prior = ∫_{G_prior} KL(p_θ \| p_data) dx + |D_prior|·C_drift |
| T_diff | 差分税：T_diff = Σ_{(i,j)∈E_diff} max(0, ‖residual_{ij}‖ - ε_diff) |
| W | 独立异构证人集：{毫米波雷达点云、事件相机、物理惯导、离线高精地图、人工标注基准} |
| cert_P | 先验证书：Sign(Ω_prior, ε_KL, R_tail, provenance, θ_hash) |
| cert_D | 差分证书：Sign(Ω_diff, ε_diff, rank_obs, G_diff_hash) |
| Ω_state | 统一状态认证域：Ω_state = Ω_prior ∩ Ω_diff ∩ Ω_demo ∩ Ω_cert |
| SCDA | State Certification Domain Aggregator，状态认证域聚合器 |
| PDCA | Prior-Differential Consistency Auditor，先验-差分一致性审计器 |

## 2. 关键算法骨架（新增 IP-636~IP-639）

#### IP-636 PPCA（离线/在线；从预训练先验构建认证域）

```
Algorithm: PPCA_Certify
Input: 预训练模型 θ、校准数据集 D_cal={x_i}、KL阈值 ε_KL、溯源白名单 P_allowed、尾部风险阈值 δ_tail
Output: 先验认证域 Ω_prior、漂移集 D_prior、覆盖缺口 G_prior、先验证书 cert_P

1. // 先验分布拟合与校准
2. for each x in D_cal:
3.     p_θ(x) ← θ.Forward(x)                           // 预训练模型前向
4.     p_data(x) ← KDE(D_cal, x)                       // 经验分布核密度估计
5.     kl_x ← KL(p_θ(x) || p_data(x))
6. Ω_prior ← {x | kl_x ≤ ε_KL ∧ provenance(θ) ∈ P_allowed}
7. D_prior ← {x | kl_x > ε_KL}
8. G_prior ← Support(p_data) \ Support(p_θ)           // 经验支撑在先验之外
9. R_tail ← TailRisk(kl_x, δ_tail)                    // 极值理论估计尾部 KL
10. cert_P ← Sign(Ω_prior, ε_KL, R_tail, provenance(θ), θ_hash)
11. return Ω_prior, D_prior, G_prior, cert_P
```

#### IP-637 DPCV（每拍；差分约束状态估计）

```
Algorithm: DPCV_Estimate
Input: 当前观测 z_t、先验 μ_prior(x_{t-1})、Σ_prior、差分约束图 G_diff=(V,E_diff,Δ,Σ_diff)、
       差分容差 ε_diff、可观测性秩阈值 r_min、先验权重 λ_prior
Output: 状态后验 x_t|t、协方差 P_t|t、差分残差 r_diff、可观测性标志 obs_ok

1. // 构建滑动窗口测量图（含历史关键帧）
2. G_window ← SlidingWindow(G_diff, T_window)
3. // 差分可观测性检验
4. O ← ObservabilityMatrix(G_window)                  // 雅可比堆叠
5. rank_obs ← Rank(O)
6. obs_ok ← (rank_obs ≥ r_min)
7. if not obs_ok:
8.     return ConservativeState(Π_eth), ∞, "observability_loss"
9. // MAP 估计：先验正则 + 测量似然 + 差分硬约束
10. x* ← argmin_x  (x - μ_prior)^T Σ_prior^{-1} (x - μ_prior)
11.              + Σ_{k∈window} (z_k - h(x_k))^T Σ_k^{-1} (z_k - h(x_k))
12.              s.t. ‖x_i - x_j - Δ_{ij}‖_{Σ_{ij}^{-1}} ≤ ε_diff, ∀(i,j)∈E_diff
13.              s.t. x_T ∈ X_safe
14. P_t|t ← Hessian^{-1}(x*)                           // 后验协方差
15. r_diff ← {‖x_i - x_j - Δ_{ij}‖_{Σ_{ij}^{-1}} | (i,j)∈E_diff}
16. return x*, P_t|t, r_diff, obs_ok
```

#### IP-638 PDCA（每周期；先验-差分交叉审计）

```
Algorithm: PDCA_Audit
Input: 状态后验 x_t|t、先验预测 μ_prior、差分残差 r_diff、
       独立证人观测 Z_W={z_w | w∈W}、历史一致性分布 P_hist
Output: 共谋告警信号、一致性证书 cert_CD、先验-差分一致性分数 C_pd

1. // 证据 1：后验 vs 先验（内部一致性）
2. d_prior ← Mahalanobis(x_t|t, μ_prior, Σ_prior)
3. // 证据 2：后验 vs 异构证人（外部几何一致性）
4. d_witness ← 0
5. for each w in W:
6.     x_w ← w.EstimateState(Z_w)                      // 独立状态估计
7.     d_w ← Mahalanobis(x_t|t, x_w, Σ_w)
8.     d_witness ← max(d_witness, d_w)                 // 取最坏证人
9. // 证据 3：差分残差 vs 证人残差（结构性一致性）
10. r_witness ← {‖x_w,i - x_w,j - Δ_{ij}‖ | (i,j)∈E_diff}
11. structural_gap ← |median(r_diff) - median(r_witness)|
12. // 综合判定
13. C_pd ← α·d_prior + β·d_witness + γ·structural_gap
14. if C_pd > δ_CD:
15.     if not zk.Verify(pk_CD, {d_prior, d_witness, structural_gap}, P_hist, δ_KL):
16.         return "collusion_alert", GenerateCert_CD(x_t|t, μ_prior, Z_W), C_pd
17. cert_CD ← Sign(C_pd, δ_CD, W_hash, θ_hash)
18. return "consistent", cert_CD, C_pd
```

#### IP-639 SCDA（离线/在线；统一状态认证域管理）

```
Algorithm: SCDA_Aggregate
Input: Ω_prior, Ω_diff, Ω_demo, Ω_cert、
       税率向量 τ = (τ_prior, τ_diff, τ_demo, τ_proj, τ_eth, τ_clar)、
       预算上限 B_max
Output: 统一认证域 Ω_state、综合税单 T_total、准入决策 admit

1. Ω_state ← Ω_prior ∩ Ω_diff ∩ Ω_demo ∩ Ω_cert
2. // 计算各维度税负
3. T_prior ← τ_prior · Vol(G_prior) + |D_prior|·C_drift
4. T_diff  ← τ_diff  · Σ_{(i,j)∈E_diff} max(0, ‖r_{ij}‖ - ε_diff)
5. T_demo  ← τ_demo  · Vol(G_demo)        // 继承自 v34
6. T_proj  ← τ_proj  · Vol(Π_eth \ feasible_proj)  // 继承自 v34
7. T_eth   ← τ_eth   · E_eth              // 继承自 v33
8. T_clar  ← τ_clar  · Δ_conf             // 继承自 v35
9. T_total ← T_prior + T_diff + T_demo + T_proj + T_eth + T_clar
10. if T_total > B_max:
11.     admit ← "reject"                    // 或 "hardware_handoff"
12. else:
13.     admit ← "accept"
14. cert_state ← Sign(Ω_state, T_total, B_max, τ, all_hashes)
15. return Ω_state, T_total, admit, cert_state
```

## 3. 复杂度分析

| 环节 | 复杂度 | 说明 |
|---|---|---|
| PPCA_Certify | O(|D_cal|·C_θ + |D_cal|·log|D_cal|) | C_θ 为预训练模型前向开销；KDE 用 KD-tree 加速 |
| DPCV_Estimate | O(T_window·|V|^2 + |E_diff|·solve) | 滑动窗口 MAP 求解；稀疏 Cholesky 分解主导 |
| PDCA_Audit | O(|W|·C_w + |E_diff|) | 证人独立估计可并行；结构性比对线性 |
| SCDA_Aggregate | O(1) | 集合交与加权求和；常数时间 |
| **车载运行时增量** | **O(|E_diff|·solve + |W|·C_w) 每拍** | DPCV 稀疏图求解 + 证人并行估计；主瓶颈是 MAP 求解 |

## 4. 正确性论证

**公理 A76（先验不可否定硬底线）**：对任意预训练先验 p_θ 与差分约束估计器 DPCV，(i) 硬约束 Λ, Π_eth, 差分硬约束 ε_diff 不可被 p_θ 覆盖；(ii) 先验认证域的 KL 下界 ε_KL 必须满足，保证「最大允许漂移」仍在可接受范围。理由：若允许 KL → ∞，等价于在状态认证签名中插入「可撤销的物理底线」。

**命题 119（先验认证域的 KL-覆盖界）**：设 p_θ 为预训练先验，p_data 为真实数据分布，ε_KL 为 KL 阈值。若 Ω_prior = {x | KL(p_θ(x)‖p_data(x)) ≤ ε_KL}，则对任意 x ∉ Ω_prior，后验收敛到错误模态的概率 ≥ 1 - exp(-ε_KL)。证明：基于 Sanov 定理的大偏离界；KL 越大，经验分布落在先验低概率区的概率指数级上升。∎

**命题 120（差分约束图的可观测性秩条件）**：设 G_diff = (V, E_diff) 为差分约束图，状态维度为 n，不可观测子空间维度为 d_u（如全局平移、旋转、尺度）。则 G_diff 可观测 ⟺ rank(O) ≥ n - d_u，其中 O 为测量雅可比堆叠矩阵。若 rank(O) < n - d_u，则存在非零扰动 δx 使得所有差分残差不变，即「一致性悬崖」。证明：线性时不变系统的可观测性秩判据推广到非线性测量图；核空间非平凡 ⟺ 存在不可观测方向。∎

**命题 121（先验-差分交叉审计的共谋检测界）**：设独立证人 W 的估计误差满足 ‖x_w - x_true‖ ≤ ε_w，先验与差分检测器的共谋偏移为 b_collude。若 b_collude > ε_w + ε_diff，则 PDCA 必检出（C_pd > δ_CD）。若 b_collude ≤ ε_w + ε_diff，则存在不可检出的「联合盲区」。证明：三角不等式下，证人与后验的距离下界为 b_collude - ε_w；当其超过差分容差 ε_diff 时，结构性不一致 structural_gap 必触发阈值。∎

**定理 22（端到端预训练-差分双轨状态认证可靠性）**：若 (i) PPCA 按命题 119 认证 Ω_prior，KL ≤ ε_KL；(ii) DPCV 按命题 120 验证 rank_obs ≥ r_min；(iii) PDCA 按命题 121 交叉审计，C_pd ≤ δ_CD；(iv) SCDA 聚合 Ω_state 且 T_total ≤ B_max。则部署系统满足：(a) 状态估计误差 ‖x_t|t - x_true‖ ≤ ε_state 概率 ≥ 1-ε；(b) 差分约束满足率 ≥ 1-δ_diff；(c) 共谋检出率 ≥ 1-δ_collude；(d) 认证域外拒绝/接管概率 = 1。证明：(a) 由 PPCA 的 KL 界与 DPCV 的 MAP 收敛性；(b) 由 DPCV 的硬约束设计；(c) 由 PDCA 的检测界；(d) 由 SCDA 的准入逻辑与 A76。∎

**硬门 60（状态认证域）**：p_θ 输出的先验必经 PPCA → DPCV → PDCA → SCDA 的链式校验；cert_state = Sign(Ω_state, ε_KL, ε_diff, r_min, δ_CD, B_max, all_hashes)；先验税 T_prior 与差分税 T_diff 不可压缩；证人集 W 必须包含 ≥2 种异构物理原理。

## 5. 实验设计

- **PPCA 先验认证**：
  - (ga) KL-覆盖实验：扫 ε_KL，对比 Ω_prior 覆盖率与 OOD 检出率；验证命题 119。
  - (gb) 蒸馏谱系溯源：同一教师不同蒸馏代数的先验漂移对比；测 provenance 标签区分度。

- **DPCV 差分估计**：
  - (gc) 可观测性秩实验：逐步移除 V2V/地标/IMU 边，测 rank_obs 与状态误差关系；验证命题 120。
  - (gd) 一致性悬崖构造：注入全局平移/镜像/尺度漂移，测 DPCV 残差是否为零；验证硬约束必要性。

- **PDCA 交叉审计**：
  - (ge) 共谋注入实验：同一骨干训练先验与地标检测器，注入对抗偏移 b_collude，测 PDCA 检出率；开闭证人 W，验证命题 121。
  - (gf) 证人异构性消融：仅毫米波 / 仅事件相机 / 仅惯导 / 组合，测 C_pd 分离度。

- **SCDA 聚合**：
  - (gg) 税负笛卡尔积：扫 (τ_prior, τ_diff, τ_demo, τ_proj, τ_eth, τ_clar) 组合，测 T_total 分布与准入率。
  - (gh) 预算压力测试：逐步降低 B_max，观测系统从 accept → reject → hardware_handoff 的相变。

- **耦合压力测试**：
  - (gi) 预训练-压缩-分割-先验四元笛卡尔积：对 θ、分割模型、FCO 同时压缩/量化，扫 C，测 ε_KL、ε_diff、ε_approx、Δ_conf 的耦合效应。
  - (gj) 长尾场景 8h 测试（隧道出入口+极端天气+施工区+V2X 丢包），对比 v31~v35，测状态误差、认证域覆盖率、税负、回滚率、任务完成率。

## 6. 已知风险与缓解

| 编号 | 风险 | 缓解 |
|---|---|---|
| R251 | 预训练先验系统性高估置信（KL 看似小实则覆盖错模态） | PPCA 必须用「经验分布 KDE」而非「先验自评分」；引入对抗校准集 D_adv |
| R252 | 差分约束图稀疏导致可观测性秩不足 | DPCV 强制最小锚点数；SCDA 若 rank_obs < r_min 直接拒绝/接管 |
| R253 | 证人 W 同源（如毫米波检测头也用同一预训练骨干） | 证人准入规则：物理原理必须互异（电磁/光子/惯性/几何）；zk-proof 验证权重哈希 |
| R254 | 先验税/差分税双高导致频繁拒绝 | 税率自适应：τ = τ_base · (1 + H(p_θ)/H_max)；分级接管而非二元拒绝 |
| R255 | PDCA 结构性一致性指标对「缓慢漂移」不敏感 | 引入时序一致性窗口 W_CD；累积 structural_gap 超阈值触发 |

**本轮最大风险**：**预训练-差分-证人三元同源共谋盲区**——当预训练世界模型、语义地标检测器、V2V 感知模块、甚至部分「异构」证人（如基于学习的毫米波检测头）共享同一蒸馏教师、同一合成数据分布、同一标注偏见时，三者会形成「铁三角互证」：先验说「世界长这样」，差分说「相对几何吻合」，证人说「我测到了同样的东西」。系统用一个协方差极小、三重一致性完美、审计链条完备的状态估计，掩盖了整个感知-预测-验证链路都没覆盖到的物理真值越界。这是「自证合规」的终极形式——**认证链条本身被同源污染**，硬门 60 的「证人异构性」要求在供应链层面可能无法满足。

**结尾一句话**：本轮最大的风险是——当预训练教师、学生、蒸馏孙子、甚至「独立」证人都读同一本「合成教科书」时，状态认证域 Ω_state 会在「三重一致」的假象背后，悄悄把「没人真正测量过」的物理真值，压成了「全链条自证合规」的虚拟安全线。
<!-- ARTIFACT:END -->
