## 0. 增量定位与继承关系（在 DVR-v38 的 IP-644~IP-647 基础上扩展）

### 0.1 新增核心模块（DVR-v39）

| 编号 | 标题 | 类型 | 关键改进（相对 DVR-v38） |
|---|---|---|---|
| IP-648 | Viability Kernel Auditor (VKA) | 闭环/安全 | 把「逐轨迹界 + CVaR」升级为**鲁棒受控不变内近似 W_θ**（\(\varepsilon\)-网 + Lipschitz 余量）与**逃逸时间尾界**；输出可生存域 Ω_via 与可生存税 T_via |
| IP-649 | Plant-Anchor & Identifiability Gate (PAG) | 物理/审计 | 台架/HIL 作为**独立物理 DGP 锚**；用 Fisher 信息矩阵判定参数可辨识性，输出置信集 Ω_ξ、残差 Θ_resid、sim-plant 残差 gap 与物证税 T_phys |
| IP-650 | Mining Reachability & Novelty Ledger (MRNL) | 反例/统计 | 把 v38 的覆盖语言对偶化为**反例可达率 κ_mine** 与虚警率 FA；按机理族去重；新颖性只记账不背书；挖出场景并入 SCE 选择校正 |
| IP-651 | Adaptation Freeze & Robust-Radius Gate (AFRG) | 闭环/准入 | 参数空间**鲁棒半径 r_θ**（裕度—半径定理）、适应冻结契约、零半径创新拒签、越界回滚与再认证；输出适应税 T_adapt |

### 0.2 v38 内部模块的闭环化改写

| v38 模块 | v39 改写 |
|---|---|
| IP-645 CSC | **分层条件覆盖版 CSC_v39**：部署测度 Q 替换为**闭环诱导测度 Q_cl**；干预集 \(\mathcal I_k\) 单列，覆盖系数改为 \(C_k=\sup_{s\in\mathcal I_k}\frac{dQ_{cl}(\cdot|\mathcal I_k)}{dP_k}\)；补集 \(U_{cl}=\mathrm{supp}(Q_{cl})\setminus\mathrm{supp}(P)\) 必含干预集 |
| IP-644 RSSA | RSSA 的输出降级为 **W_θ 内的必要条件**：逐轨迹界/尾部达标是 Ω_via 的必要非充分条件；RSSA 证据为 \(\varnothing\) 时不得进入 VKA |
| IP-646 SCE | 选择集扩容：模型选择 + **反例挖掘选择**（挖出的场景集合成为评估集）共同构成 \(M\)，去偏量 \(b_{sel}\) 按总候选数计算 |
| IP-647 TCSG | 升级为 **TCSG_v39**：增加闭环元组版本冻结门、FIM 可辨识性门、κ_mine 门、适应半径门、干预集接管门；总税单增列 T_via/T_phys/T_mine/T_adapt |

### 0.3 上级模块适配表（v31 + … + v38 → v39）

| 上级模块 | v39 适配 |
|---|---|
| IP-640 SCPC | \(\Omega_{sim}\) 只覆盖「名义闭环」；故障注入模式必须标 `mode=fault_injection` 与 `fidelity=unverified`，只能用于 κ_mine 的机理覆盖，**不得**用于缩小 Ω_ξ |
| IP-641 CEA | claim 域必须限定「在闭环干预下」「在适应半径内」；\(S_c\subseteq E_c\cap\Omega_{via}\cap\Omega_{plant}\)；创新主张另附契约域 Ω_innov |
| IP-642 S2RW | 独立证人必须包含**硬件在环/台架**这一物理 DGP；纯仿真替代不得满足该方向；锚台架一旦参与微调即判污染 |
| IP-643 CCPA | 总税单并入 T_via/T_phys/T_mine/T_adapt；新增**干预集接管账**（I_k 的 Q_cl 质量、定向证据量 N_eff,k、是否移交硬件安全功能） |
| IP-628 DPCA | 台架数据标 `physical=true`；若同一台架单元既用于微调又用于最终锚定 ⇒ `anchor_contaminated=true`，禁止签发 |
| IP-629 CTO | 前向不变检验从「训练占用测度」升级到「闭环诱导测度 + 分层条件覆盖」；不变性须在 Θ_conf 与 W 全体上成立 |
| IP-631 TDCA | 一致性从三元扩到**四元**：(π, 观测器, 盾, 适应器) 必须同版本冻结，否则 claim 与 cert 不对应 |
| IP-635 CCR | 回滚条件新增「逃逸时间尾界越界」「可辨识性失败/Θ_resid 非空且未接管」「κ_mine 低于阈值」「适应越出 r_θ」「干预集未接管」 |

## 1. 增量符号体系（DVR-v39）

| 符号 | 含义 |
|---|---|
| \(\mathcal C=(\pi_\theta,\mathcal O,\mathcal G,\mathcal A,\mathcal F,\Theta)\) | **闭环元组**：策略 / 观测器 / 保护盾 / 适应更新器 / 故障模式集 / 参数不确定集；v39 的认证对象 |
| \(x_t\) | BLDC 状态：相电流、转速、角位置、绕组温度等；\(x_t\in\mathcal S\) 为安全集 |
| \(f(x,u;\xi)\) | 被控对象动力学；\(\xi\in\Theta\) 为持久参数（\(R(T),L,J,K_e,\) 摩擦、\(V_{dc}\)、采样延时 \(\tau_d\)） |
| \(w_t\in\mathcal W\) | 允许扰动集（负载阶跃、齿槽纹波、噪声） |
| \(\mathcal O_f\) | 故障模式 \(f\) 下的观测器（霍尔 / 无感滑模 / 龙观测器），误差界 \(\|x-\hat x\|\le e_{\mathcal O}(f)\) |
| \(\mathcal G\) | 保护盾（如 CBF-QP 修正、限幅），介入指示 \(\chi_t\in\{0,1\}\) |
| \(\mathcal A\) | 适应更新器：\(\theta_{t+1}=\theta_t+\eta_t\)（在线微调 / 持续学习） |
| \(\mathcal S=\{x:h_j(x)\le0,\ j=1..m\}\) | 状态安全集（相电流上限、转速上限、母线过流、热约束） |
| \(d_{\mathcal S}(x)=\mathrm{dist}(x,\partial\mathcal S)\) | 到安全边界的**几何裕度**（\(h_j\) 光滑处近似为 \(-h_j/\|\nabla h_j\|\)） |
| \(\mathcal S_\epsilon=\{x:d_{\mathcal S}(x)\ge\epsilon\}\) | 内缩安全集（裕度层） |
| \(W_\theta\) | **鲁棒受控不变内近似**：\(W_\theta\subseteq\mathcal S_\epsilon\) 且一步不变（见定义 2） |
| \(\mathcal V_\theta(\Theta,\mathcal W)\) | 可生存集（viability kernel 的策略版本）：在全部可容许参数与扰动下永留 \(\mathcal S\) 的初值集 |
| \(\tau_{esc}=\inf\{t\ge0:x_t\notin\mathcal S\}\) | 逃逸时间；\(\tau_{min}\) 为要求的最小逃逸时间，\(\alpha_\tau\) 为允许的早逃逸概率 |
| \(M(\theta)\) | **一步裕度下确界**：\(M(\theta)=\min_{x\in W_\theta,\ \xi\in\hat\Theta} d_{\mathcal S}(f(x,\mathcal G(\pi_\theta(\hat x));\xi))\) |
| \(m_{crit}>0\) | 维持可生存所需的最小裕度（\(>0\)，因 \(W_\theta\subseteq\mathcal S_\epsilon\)） |
| \(P=d^{\pi_\theta}\) | 训练占用测度（策略在训练回路中的占据分布） |
| \(Q_{cl}\) | **闭环诱导测度**：部署闭环 \(\mathcal C\) 实际访问的占据分布 |
| \(\mathcal I=\{x:\chi_t(x)=1\ \text{可被触发}\}\) | **干预集**（盾介入 / 无感回退 / 适应更新发生的状态区域） |
| \(\mathcal I_k\) | 干预集的分层（按故障模式与触发原因） |
| \(P_k\) | 分层定向探索测度（针对 \(\mathcal I_k\) 的故障注入战役所诱导） |
| \(C_k=\sup_{s\in\mathcal I_k}\frac{dQ_{cl}(\cdot\mid\mathcal I_k)}{dP_k}(\cdot)\) | **条件覆盖系数**（替代 v38 的全局 C） |
| \(U_{cl}=\mathrm{supp}(Q_{cl})\setminus\mathrm{supp}(P)\) | 闭环补集（必含 \(\mathcal I\)） |
| \(N_{eff,k}\) | 分层定向证据的有效样本数 |
| \(\mathcal F\) | 故障模式集（霍尔掉线、编码器污损、母线跌落、过温、负载突变） |
| \(F(\xi)=\mathbb E[\nabla_\xi\log p(y\mid x,\xi)\nabla_\xi\log p(y\mid x,\xi)^\top]\) | 参数 \(\xi\) 的 Fisher 信息矩阵 |
| \(\lambda_{min}(F)\) | 可辨识性谱指标（≥ \(\tau_{rank}\) 视为实用可辨识） |
| \(\hat\Theta=\Omega_\xi(\delta)\) | 锚给出的参数置信集（覆盖真值概率 ≥ 1-\(\delta\)） |
| \(\Theta_{resid}=\Theta\setminus\hat\Theta\) | 未被辨识覆盖的残差方向（不可辨识方向必落于此） |
| \(y\) | 物证通道：相电流采样序列、反电动势/换相时序、转速跟踪误差等物理量 |
| \(g_{sim\ plant}\) | sim-plant 残差：探针集上仿真与台架指标的最大偏差 |
| \(\mathcal S_{sc}\) | 场景空间（初值、负载谱、故障模式、参数、环境），带代理度量 \(d_{\mathcal S_{sc}}\) |
| \(K\) | 既有目录（已有测试集、标准失效族、专利族） |
| \(\mathrm{nov}(z)=\min_{k\in K}d_{\mathcal S_{sc}}(z,k)\) | 场景新颖度（仅用于贡献声明） |
| \(\mathrm{Reach}(z)\in\{0,1\}\) | 反例可达性（从 \(\mathcal X_0\) 在 \(\mathcal C\) 下是否可达） |
| \(\mathcal F_{mine},\mathcal F_{ref}\) | 挖到的逃逸机理族 / 参考求解器给出的逃逸机理族 |
| \(\kappa_{mine}=\lvert\mathcal F_{mine}\cap\mathcal F_{ref}\rvert/\lvert\mathcal F_{ref}\rvert\) | **挖掘可达率**（覆盖的对偶量） |
| \(FA\) | 挖掘虚警率（判为反例但不可达/不可复现的比例） |
| \(b_{step}\) | 单步合法预算（用于识别「盲视式」反例：每步合法、累积越界） |
| \(r_\theta\) | 参数空间鲁棒半径：\(\sup\{r:\forall\theta'\in B_2(\theta^\*,r),\ \mathcal C(\theta')\text{ 保持 }W_\theta\text{ 与 }\tau_{esc}\text{ 尾界}\}\) |
| \(L_\theta\) | 裕度函数 \(M(\theta)\) 在 \(B_2(\theta^\*,r)\) 上的 Lipschitz 常数 |
| \(T_{via}\) | 可生存税：\(\tau_{via}(1-\mathrm{Vol}(W_\theta)/\mathrm{Vol}(\mathcal S_\epsilon))+\tau_{esc}(\alpha_\tau-\hat\tau_{tail})_++\tau_{mode}\cdot\lvert\text{未覆盖模式}\rvert\) |
| \(T_{phys}\) | 物证税：\(\tau_{gap}g_{sim\ plant}+\tau_{resid}\mathrm{Vol}(\Theta_{resid}/\Theta)+\tau_{anchor}(1-I_{anchor})\) |
| \(T_{mine}\) | 矿脉税：\(\tau_{mine}(1-\kappa_{mine})_++\tau_{fa}FA+\tau_{dup}(1-\lvert\mathcal F_{mine}\rvert/\lvert Z\rvert)\) |
| \(T_{adapt}\) | 适应税：\(\tau_{adapt}\frac{(r_\theta^{emp}-r_\theta^{theory})_+}{r_\theta^{emp}}+\tau_{recert}n_{recert}\) |
| \(I_{anchor}\) | 锚独立性判定：\(\mathcal D_{plant}\cap\mathcal D_{train}=\varnothing\) 且物理通道不可由 \(r_{task}\) 复现 |
| \(I_{ind}\) | 评估独立性判定（沿用 v38：种子/场景/奖励模型/标注/模型选择均分离） |
| \(\Omega_{all}\) | **七域交**：\(\Omega_{sim}\cap\Omega_{claim}\cap\Omega_{rl}\cap\Omega_{cov}\cap\Omega_{via}\cap\Omega_{plant}\cap\Omega_{innov}\) |
| CLIMB | Closed-Loop Invariance, Mining and Bench-anchoring |

## 2. 关键算法骨架（新增 IP-648~IP-651，及 TCSG_v39）

#### IP-648 VKA（离线；闭环可生存域审计）

```
Algorithm: VKA_Audit
Input: 闭环元组 C=(π_θ, O, G, A, Θ)、安全集 S（h_j 与边界度量 d_S）、网格分辨率 r_grid、
       裕度 ε、扰动集 W、故障模式 F、逃逸目标 (α_τ, τ_min)、Lipschitz 上界 (L_f, K_π)、
       RSSA 证据（Ω_rl 与逐轨迹界）
Output: W_θ、一步裕度 M(θ*)、逃逸时间尾界 τ̂_tail、可生存域 Ω_via、可生存税 T_via、cert_via

1.  // 入口门：只有均值/尾部统计证据不足以进入本模块（命题 129）
2.  if Ω_rl = ∅ or only_expectation_evidence: return REJECT("viability_needs_set_certificate")
3.  L_eff ← L_f·(1+K_π)                       // 闭环映射对 (x,u) 的有效 Lipschitz 常数
4.  G_grid ← Net(S_ε, r_grid)                 // 候选状态网格（ε-网）
5.  for each mode f in F:                     // 逐故障模式（霍尔掉线 → 无感回退 等）
6.      Θ_grid ← IntervalGrid(Θ)              // 区间/包围盒算术
7.      for each box b in Θ_grid:
8.          for each x in G_grid:
9.              û ← O_f(x); u ← G(π_θ(û)); x' ← f(x,u;b) ⊕ W_grid(W)   // 区间外推
10.             if d_S(x') < ε + L_eff·r_grid:  goto FAIL(mode f, box b, x)
11.      if FAIL: Ω_via ← Ω_via \ (该工况域)；记录模式 f 的证据缺口
12. W_θ ← { x∈S_ε : 全部模式/参数盒/扰动格点通过 }     // 由命题 131：连续域上成立
13. M ← min_{x∈W_θ, ξ∈Θ_grid} d_S(f(x,G(π_θ(O_f(x)));ξ))
14. τ̂_tail ← EscapeTimeBound(W_θ, W, α_τ, τ_min)      // 可达性上界 + 漂移条件下的尾界
15. if τ̂_tail violates α_τ or τ_min: Ω_via ← Ω_via \ (该工况域)
16. T_via ← τ_via(1 - Vol(W_θ)/Vol(S_ε)) + τ_esc(α_τ - τ̂_tail)_+ + τ_mode·|未覆盖模式|
17. cert_via ← Sign(π_hash, O_hash, G_hash, Θ̂, W_θ, M, τ̂_tail, T_via, r_grid, L_eff)
18. return W_θ, M, τ̂_tail, Ω_via, T_via, cert_via
```

说明：第 10 行的 `ε + L_eff·r_grid` 是**网格通过 ⇒ 连续不变量**的余量（命题 131）；漏掉它就是把有限验证误当连续证明。第 11/15 行把「未覆盖模式」与「逃逸尾界不过」直接写进可生存域与税单，而不是记成警告。

#### IP-649 PAG（离线/台架；物证锚与可辨识性门）

```
Algorithm: PAG_Gate
Input: 锚 DGP D_plant（台架/HIL + 物理通道 y）、激励设计 E、训练 DGP D_train、参数维数 d_ξ、
       目标不确定集 Θ、探针集 Probe、基准仿真器 p_sim、置信 δ、秩门 τ_rank
Output: 置信集 Ω_ξ(δ)、可辨识方向秩、FIM 谱、sim-plant 残差 gap、Θ_resid、锚独立性 I_anchor、
       物证税 T_phys、cert_plant

1.  // 锚污染门：锚台架若参与过训练/微调 → 自证闭环
2.  if D_plant ∩ D_train ≠ ∅: raise AnchorContamination(D_plant∩D_train)
3.  data ← RunAnchorCampaign(D_plant, E)               // 独立于训练回路与模型选择
4.  F ← FIM(data, ξ); λ_min ← eig_min(F)
5.  if λ_min < τ_rank: raise Unidentifiable(direction)  // 命题 134：不可辨识方向不得写「已验证」
6.  Ω_ξ ← ProfileLikelihoodCI(data, ξ, δ)                // 或 Hessian/Hoeffding 置信集
7.  Θ_resid ← Θ \ Ω_ξ ; Vol_resid ← Measure(Θ_resid / Θ)
8.  gap ← max_{z∈Probe} |ℓ_sim(z) − ℓ_plant(z)|         // 电流纹波/换相误差角/跟踪误差
9.  if gap > gap_max: raise SimPlantGap(gap)
10. I_anchor ← (D_plant ⊥ D_train) ∧ (物理通道 y 不可由 r_task 复现)
11. T_phys ← τ_gap·gap + τ_resid·Vol_resid + τ_anchor·(1 − I_anchor)
12. cert_plant ← Sign(anchor_hash, E_hash, Ω_ξ, λ_min, gap, Θ_resid, T_phys)
```

说明：第 5 行是本模块的核心——台架「跑过了」不等于「分辨了参数」。恒速段上 \(R\) 与 \(J\) 的观测似然沿某方向近乎平坦，锚无法排除该方向的不确定性，\(\Theta_{resid}\neq\varnothing\) 必须进税单。

#### IP-650 MRNL（离线/周期；反例矿脉与新颖性台账）

```
Algorithm: MRNL_Mine
Input: 闭环元组 C、场景空间 S_sc 与度量 d_S_sc、既有目录 K（测试集/标准族/专利族）、
       挖掘预算 B_mine、机理族标签器 G_mech、新颖阈值 n_0、可达性判定器 Reach、
       参考逃逸机理集合 F_ref（或参考求解器）、单步合法预算 b_step
Output: 反例集 Z、新颖度账 nov、κ_mine、虚警率 FA、机理族覆盖、矿脉税 T_mine、cert_mine

1.  Z ← ∅; for b in 1..B_mine:
2.      z ← SearchEscape(C, budget=b)              // CEM/梯度/随机 + 可达性剪枝
3.      if z = ⊥: continue
4.      if ¬Reach(z): record unreachable; continue        // 虚警候选：不可达的反例不是反例
5.      if ∃t: 单步越界 > b_step: mark single_step_violation; continue   // 优先处理（非盲视型）
6.      Z ← Z ∪ {z}
7.  // 机理族去重：条数 ≠ 覆盖（关键洞见）
8.  F_mine ← {G_mech(z) : z∈Z};  κ_mine ← |F_mine ∩ F_ref| / |F_ref|
9.  FA ← |{z : ¬Reach(z)}| / (|Z| + |unreachable|)
10. nov ← {nov(z)=min_{k∈K} d_S_sc(z,k) : z∈Z};  n_new ← |{z : nov(z) > n_0}|
11. // 新颖性只影响贡献声明，不影响安全结论（命题 133）
12. T_mine ← τ_mine(1−κ_mine)_+ + τ_fa·FA + τ_dup(1 − |F_mine|/|Z|) + τ_nov·max(0, n_new/|Z| − n_0)
13. // 挖出的场景进入评估集 ⇒ 与模型选择共同构成 best-of-M，必须交给 SCE 校正
14. cert_mine ← Sign(|Z|, |F_mine|, κ_mine, FA, n_new, T_mine, Z_hash, K_hash)
```

说明：第 4 行是「假反例」门：不可达的反例会污染机理族计数与 κ_mine；第 8 行是本模块与 v38 的接口——**覆盖的对偶不是「挖到几条」，而是「挖到了几个机理族」**。

#### IP-651 AFRG（部署期持续；适应冻结与鲁棒半径门）

```
Algorithm: AFRG_Gate
Input: 认证参数 θ*、理论半径 r_θ^theory（M(θ*) 与 L_θ）、经验半径 r_θ^emp、
       适应更新器 A、在线裕度监控器 Monitor、裕度阈值 m_crit、再认证预算 B_recert
Output: 适应契约、当前半径 r_θ、漂移税 T_adapt、cert_adapt

1. r_θ ← min(r_θ^theory, r_θ^emp)                    // 理论与经验双报告，取小
2. if r_θ ≤ 0: raise ZeroRadiusInnovation             // 零半径：认证的创新点是脆弱点
3. contract ← "‖θ_t − θ*‖₂ ≤ r_θ 且 Monitor 裕度 ≥ m_crit，否则触发再认证"
4. while deployed:
5.     θ' ← A(θ, data)
6.     if ‖θ' − θ*‖₂ > r_θ:                          // 越界 → 回滚（v35 CCR）
7.         θ' ← θ* ; trigger RECERTIFY(reason="adaptation_radius_exceeded")
8.     if Monitor.margin < m_crit: trigger RECERTIFY(reason="runtime_margin_low")
9. T_adapt ← τ_adapt·(r_θ^emp − r_θ^theory)_+/r_θ^emp + τ_recert·n_recert
10. cert_adapt ← Sign(θ*_hash, r_θ, r_θ^theory, r_θ^emp, n_recert, T_adapt)
```

说明：第 1 行「取小」是刻意的保守；理论半径依赖 Lipschitz 外推（对神经策略不可靠），经验半径来自扰动扫描（不可证明），二者取小并写入税单，避免用任一单侧数字冒充鲁棒性。

#### IP-647 升级：TCSG_v39（每轮/部署前；闭环口径聚合门）

```
Algorithm: TCSG_Gate_v39
Input: DGP_train、DGP_eval、DGP_plant、cert_rl、cert_cov_v39、cert_sel、cert_via、cert_plant、
       cert_mine、cert_adapt、硬约束版本 v_hard、税率 τ=(τ_rl,τ_scale,τ_sel,τ_via,τ_phys,τ_mine,τ_adapt)、
       预算 B_max、κ_min、闭环元组哈希
Output: 准入 admit、总税单 T_total、组合证书 cert_all

1.  // 沿用 v38：评估 DGP 独立性（同种子/场景/奖励模型/标注/模型选择）
2.  shared ← Overlap(DGP_train, DGP_eval)
3.  if shared.seed ∨ shared.scene ∨ shared.reward_model ∨ shared.labels: I_ind ← false; raise SelfCertification
4.  if shared.used_in_model_selection: I_ind ← false; raise EvalLeakage
5.  for each shift direction v in ShiftBasis(Q_cl): if no independent witness w: raise BlindDirection(v)
6.  // 闭环一致性门：四元必须同版本冻结（claim 与 cert 必须指向同一系统）
7.  if not FrozenTogether(π, O, G, A): admit ← "reject"; raise UnfrozenLoop
8.  // 干预集接管门（覆盖断裂的正面回答）
9.  for each layer k: if Q_cl(I_k) > 0 and not HandedOver(I_k): admit ← "reject"; raise UncoveredIntervention
10. T_total ← T_prior+T_diff+T_demo+T_proj+T_eth+T_clar+T_sim+T_claim
11.           + T_rl+T_scale+T_sel + T_via+T_phys+T_mine+T_adapt
12. if v_hard not satisfied: admit ← "reject"                 // A78/A79：罚金与统计都不能替代硬约束
13. elif λ_min(F) < τ_rank: admit ← "reject"                 // 不可辨识 ⇒ 锚无效
14. elif κ_mine < κ_min: admit ← "reject"                    // 挖掘覆盖不足
15. elif r_θ ≤ 0 or adaptation_exceeded: admit ← "reject"
16. elif I_ind = false: admit ← "reject"                     // 或 third_party_audit
17. elif T_total > B_max: admit ← "reject"
18. else: admit ← "accept"
19. cert_all ← Sign(Ω_all 七域, C_k, U_cl, N_eff,k, CVaR_α, b_sel, W_θ, M(θ*), Ω_ξ, gap,
                    κ_mine, FA, r_θ, I_ind, I_anchor, v_hard, T_total, B_max, all_hashes)
```

## 3. 复杂度分析

| 环节 | 复杂度 | 说明 |
|---|---|---|
| VKA_Audit | \(O(\lvert G_{grid}\rvert\cdot\lvert\Theta_{grid}\rvert\cdot\lvert W_{grid}\rvert\cdot(d+m))\) 次单步模型评估 + 可达性 \(O(\lvert G_{grid}\rvert\lvert\mathcal S\rvert)\) | 本轮复杂度主项；区间算术乘以包围盒宽度；可生存验证随维数指数增长 ⇒ **可生存墙** |
| PAG_Gate | \(O(N_{anchor}d_\xi+d_\xi^3+\lvert Probe\rvert H)\) | FIM 累加 + 特征分解 + 探针 sim-plant 对齐 |
| MRNL_Mine | \(O(B_{mine}H\cdot C_f)+O(\lvert Z\rvert\log\lvert K\rvert)\) | 搜索主导（每次候选一次闭环 rollout）；新颖检索用 kd-tree；可达性验证另计 |
| AFRG_Gate | \(O(d_\theta)\)/更新 + \(O(1)\) 监控 | 投影/裁剪与在线裕度监控 |
| TCSG_v39 | \(O(\#\mathrm{sources}+d_\xi^3+d_\theta)\) | 相对 v38 增项来自锚的 FIM 与半径校验 |
| **端到端再认证** | \(O((\lvert G_{grid}\rvert\lvert\Theta_{grid}\rvert\lvert W_{grid}\rvert+B_{mine}H)\cdot T_{step})\) | 与 v38 的规模墙叠加成**覆盖—成本双墙**：证据越广，验证越贵 |
| **训练侧增量** | \(O(H)\)/步 | 在线只累计 \(C_i\)、\(\chi_t\)、\(d_{\mathcal S}(x_t)\)、\(\|\theta_t-\theta^\*\|\) |

## 4. 正确性论证

**公理 A79（闭环证据不可由开环策略证据代替）**：对任意仅在策略占用测度 \(P=d^{\pi_\theta}\) 上采样的证据集合，无法对闭环诱导测度 \(Q_{cl}\) 给出任何非平凡上界，除非额外提供针对干预集 \(\mathcal I\) 的条件数据。形式化地：存在闭环 \(\mathcal C\) 与 \(X_0\) 使 \(P(\mathcal I)=0\) 而 \(Q_{cl}(\mathcal I)\ge\varepsilon>0\)（例如盾只在训练从未出现的故障事件上介入）。因此「\(\pi_\theta\) 认证通过」不蕴含「\(\mathcal C\) 认证通过」，认证对象必须写为闭环元组。理由：开环证据只读取 \(P\)-可测的量，改变闭环在 \(P\)-零测集上的行为（观察器回退、盾介入）不改变任何开环统计量。∎

**命题 129（均值安全 ≠ 可生存）**：设 \(S=[0,1]\)，一维系统 \(x_{t+1}=x_t+u_t+w_t\)，可容许扰动 \(\lvert w_t\rvert\le0.6\)，策略 \(\pi\) 恒输出 \(u_t=0\)，初始状态分布 \(P\) 集中在 \(x_0=0.5\)。则：(i) 在 \(P\) 上采样（无扰动）的所有轨迹恒留 \(S\)，故 \(J_c=0\)、\(\mathrm{CVaR}_{0.99}=0\le c_{max}\)；(ii) 取可容许扰动序列 \(w\equiv-0.6\) 得 \(x_1=-0.1\notin S\)，故 \(\tau_{esc}=1<\tau_{min}\)，策略不可生存。结论：存在 RSSA 全部通过（\(\Omega_{rl}\neq\varnothing\)）而 \(\Omega_{via}=\varnothing\) 的实例；「平均/尾部安全」是关于测度 \(P\) 的陈述，「可生存」是关于 \(\forall\) 扰动的陈述，二者不可互推。证明：直接代入构造即得 (i)(ii)。∎

**命题 130（闭环覆盖断裂）**：设 \(P\) 为策略占用测度，\(Q_{cl}\) 为闭环诱导测度，\(\mathcal I\) 为干预集。若 \(P(\mathcal I)=0\) 而 \(Q_{cl}(\mathcal I)\ge\varepsilon>0\)，则 \(Q_{cl}\not\ll P\)，\(C=\sup dQ_{cl}/dP=\infty\)，命题 126 的迁移界不存在；且该缺口与 \(N_{eff}\) 无关：增大训练样本不改变 \(P(\mathcal I)=0\)，故 \(\varepsilon\) 不下降。正确替代是分层条件覆盖：取定向探索测度 \(P_k\)（针对 \(\mathcal I_k\) 的故障注入战役所诱导，\(P_k(\mathcal I_k)>0\)），定义 \(C_k=\sup_{s\in\mathcal I_k}\frac{dQ_{cl}(\cdot\mid\mathcal I_k)}{dP_k}\)，则对有界损失 \(\ell\) 有
\[
\mathbb E_{Q_{cl}}[\ell\mid\mathcal I_k]\ \le\ C_k\Big(\hat{\mathbb E}_{P_k}[\ell]+c_{max}\sqrt{\tfrac{\ln(1/\delta)}{2N_{eff,k}}}\Big),
\]
且 \(\varepsilon_k=Q_{cl}(\mathcal I_k)\) 以 \(C_k\) 为系数进入总界（\(\sum_k \varepsilon_k C_k \cdot c_{max}\)）。证明：\(P(\mathcal I)=0\) 使 \(dQ_{cl}/dP\) 在 \(\mathcal I\) 上无定义（Radon–Nikodym 定理的适用前提失效），故任何有限 \(C\) 不存在；条件化后 \(Q_{cl}(\cdot\mid\mathcal I_k)\ll P_k\) 恢复，Hoeffding 给出第二式。∎
推论：**闭环下不存在"只依赖全局 \(N_{eff}\)"的安全界**；必须声明分层与 \(N_{eff,k}\)，否则覆盖断裂不可见。

**命题 131（\(\varepsilon\)-网验证 ⇒ 连续鲁棒不变性）**：设 \(f\) 对 \((x,u)\) 联合 \(L_f\)-Lipschitz，\(\pi_\theta\) 为 \(K_\pi\)-Lipschitz，\(d_{\mathcal S}\) 为 1-Lipschitz 距离函数，\(W_\theta\subseteq\mathcal S_\epsilon\)。设 \(G_{grid}\) 是 \(W_\theta\) 的 \(r_{grid}\)-网，且对每个 \(g\in G_{grid}\)、每个 \(\xi\in\hat\Theta\)、每个 \(w\in\mathcal W\) 有
\[
d_{\mathcal S}\big(f(g,\mathcal G(\pi_\theta(\mathcal O(g))))\big)\ \ge\ \epsilon+L_{eff}r_{grid},\qquad L_{eff}=L_f(1+K_\pi),
\]
则对一切 \(x\in W_\theta\)、\(\xi\in\hat\Theta\)、\(w\in\mathcal W\) 有 \(f(x,\mathcal G(\pi_\theta(\mathcal O(x))))\in W_\theta\)，即 \(W_\theta\) 是关于 \(\hat\Theta\times\mathcal W\) 的鲁棒受控不变集。证明：取 \(g\in G_{grid}\) 且 \(\lVert x-g\rVert\le r_{grid}\)，由 Lipschitz 性
\(\lVert f(x,\mathcal G(\pi_\theta(\mathcal O(x))))-f(g,\mathcal G(\pi_\theta(\mathcal O(g))))\rVert\le L_{eff}r_{grid}\)；由 \(d_{\mathcal S}\) 的 1-Lipschitz 性得 \(d_{\mathcal S}(f(x,\cdot))\ge \epsilon+L_{eff}r_{grid}-L_{eff}r_{grid}=\epsilon\)，故像点仍在 \(\mathcal S_\epsilon\) 内；再由网覆盖与 \(W_\theta\) 的定义得像点属于 \(W_\theta\)。∎

**命题 132（裕度—半径定理）**：设 \(M(\theta)=\min_{x\in W_\theta,\xi\in\hat\Theta}d_{\mathcal S}(f(x,\mathcal G(\pi_\theta(\mathcal O(x))));\xi)\) 在 \(B_2(\theta^\*,r)\) 上是 \(L_\theta\)-Lipschitz。若 \(M(\theta^\*)-L_\theta r\ge m_{crit}>0\)，则对一切 \(\theta'\in B_2(\theta^\*,r)\)，闭环 \(\mathcal C(\theta')\) 的可生存性与 \(\tau_{esc}\) 尾界保持。推论：\(r_\theta\ge (M(\theta^\*)-m_{crit})/L_\theta\)。证明：对任意 \(\theta'\)，\(M(\theta')\ge M(\theta^\*)-L_\theta\lVert\theta'-\theta^\*\rVert\ge m_{crit}\)，故像点裕度至少 \(m_{crit}\)，配合命题 131 的余量（取 \(m_{crit}\ge\epsilon+L_{eff}r_{grid}\)）得鲁棒不变性保持；逃逸时间尾界由同一裕度下界控制。∎
说明：\(L_\theta\) 对一般神经策略**不可由架构直接给出**，故 AFRG 强制理论半径与经验半径双报告并取小。

**命题 133（新颖性 ≠ 不可达性）**：设场景度量 \(d_{\mathcal S_{sc}}\) 仅编码外生描述子（环境类别、载荷类别），忽略载荷惯量。取 \(z_1\)（惯量小、可达、与目录中某项描述子相同 ⇒ \(\mathrm{nov}(z_1)=0\)）与 \(z_2\)（描述子为新类别 ⇒ \(\mathrm{nov}(z_2)>n_0\)，但惯量过大使力约束下可达集为空 ⇒ \(\mathrm{Reach}(z_2)=0\)）。则 (i) 新颖性高不蕴含可达，(ii) 新颖性低不蕴含无害。因此**新颖性只能进入贡献声明，不能进入安全结论**；安全结论只依赖 \(\mathrm{Reach}\)、机理族覆盖 \(\kappa_{mine}\) 与虚警率 FA。证明：上述两例分别否定两个方向的蕴含。∎

**命题 134（可辨识性与置信集覆盖）**：在正则条件下，若锚激励使 \(F(\xi^\*)\succ0\)（实用可辨识以 \(\lambda_{min}(F)\ge\tau_{rank}\) 近似），则由 Cramér–Rao 与渐近正态性，\(\Omega_\xi(\delta)\) 以概率 \(\ge1-\delta\) 覆盖 \(\xi^\*\)；反之若 \(F(\xi^\*)\) 在方向 \(v\) 上奇异（\(\nabla_\xi\log p(y\mid x,\xi)\perp v\)），则 \(\xi^\*\) 与 \(\xi^\*+tv\) 具有相同的观测似然，任何有限宽度置信集都无法排除该方向，故 \(\Theta_{resid}\neq\varnothing\)。证明：奇异方向上对数似然的一阶展开为零，观测分布沿 \(v\) 不变；这正是 BLDC 在恒速段难以同时分辨 \(R\) 与 \(J\) 的机制。∎

**定理 25（闭环三域认证可靠性）**：设闭环元组 \(\mathcal C\) 的版本全部冻结。设 (i) VKA 按命题 131 给出 \(W_\theta\subseteq\mathcal S_\epsilon\) 且满足命题 129 意义下的非空要求与 \(\tau_{esc}\) 尾界；(ii) PAG 按命题 134 给出 \(\hat\Theta\)，且 \(\Theta_{resid}\) 已显式接管或计入 T_phys，锚 DGP 与训练 DGP 不同源；(iii) MRNL 在被挖反例集上按 SCE 校正并给出 \(\kappa_{mine}\)；(iv) AFRG 保证在线适应始终满足 \(\lVert\theta_t-\theta^\*\rVert\le r_\theta\) 且运行时裕度 \(\ge m_{crit}\)；(v) 对 \(Q_{cl}\) 按命题 130 给出分层条件覆盖，各层 \(N_{eff,k}\) 达标且干预集已接管；(vi) \(T_{total}\le B_{max}\)。则部署闭环满足：
(a) **可生存性**：对一切 \(x_0\in W_\theta\)、一切 \(\xi\in\hat\Theta\)、一切 \(w\in\mathcal W\)，\(x_t\in\mathcal S\) 恒成立（故硬约束在 \(W_\theta\) 内被硬性满足，与 A78 的「罚金不是墙」相容）；
(b) **条件尾部界**：在每个分层 \(\mathcal I_k\) 上，早逃逸概率 \(\Pr(\tau_{esc}\le T)\le\alpha_\tau+\varepsilon_k^{(est)}\)，其中 \(\varepsilon_k^{(est)}\) 由 \(C_k\) 与 \(N_{eff,k}\) 给出，\(\varepsilon_k\le0\) 时退化为无条件保证；
(c) **条件安全结论**：在 \(\mathcal F_{mine}\cap\mathcal F_{ref}\) 覆盖的逃逸机理族内，无可达反例存在（条件性，不得外推为「无漏洞」）；
(d) **鲁棒性**：适应更新不使裕度跌破 \(m_{crit}\)（命题 132）；
(e) **不可判定即拒绝**：不可辨识方向、\(\kappa_{mine}\) 不足、\(r_\theta\le0\)、干预集未接管、DGP 同源、超预算六类情形以概率 \(1\) 拒绝或移交第三方审计。
证明：(a) 由命题 131 与 132；(b) 由命题 130 的条件界与 VKA 的漂移尾界；(c) 由 MRNL 的机理族覆盖定义与 Reach 门；(d) 由命题 132 与 AFRG 的投影/监控；(e) 由 TCSG_v39 第 12~18 行的准入逻辑与 A79。∎

**硬门 63（闭环三域认证）**：任何面向闭环部署的证书必须以闭环元组 \(\mathcal C=(\pi_\theta,\mathcal O,\mathcal G,\mathcal A,\mathcal F,\Theta)\) 为对象，经 VKA → PAG → MRNL → AFRG → TCSG_v39 链式校验；cert_all 必须包含七域交 \(\Omega_{all}\)、分层覆盖系数 \(\{C_k\}\)、\(W_\theta\)、\(M(\theta^\*)\)、\(\Omega_\xi\)、\(g_{sim\ plant}\)、\(\kappa_{mine}\)、FA、\(r_\theta\)、\(I_{ind}\)、\(I_{anchor}\)、\(T_{total}\)。禁止：(i) 用开环策略样本代替闭环证据；(ii) 把盾的介入记作「风险已处理」而不申报 \(\mathcal I_k\)、\(Q_{cl}(\mathcal I_k)\) 与条件覆盖 \(C_k\)；(iii) 在 FIM 奇异方向上写「参数已验证」；(iv) 以挖到反例的条数代替 \(\kappa_{mine}\) 与 FA；(⑤) 忽略新颖性与可达性的区分；(vi) 适应越出 \(r_\theta\) 后沿用旧证书；(vii) 以 \(\mathrm{CVaR}\) 或期望预算替代硬约束在 \(W_\theta\) 内的硬性满足。

## 5. 实验设计（E0：无刷电机台架 + HIL + 高保真仿真）与可证伪预测

**平台**：BLDC 台架（霍尔 + 无感可切换、FOC 电流环、扭矩传感器、编码器、可注入霍尔掉线/编码器污损/母线跌落/过温）、HIL 实时仿真、高保真离线仿真（含齿槽转矩与电流纹波）。

- **VKA 可生存 vs 平均安全对照**：
  - (hd) **命题 129 实例化**：构造「安全谷地」策略（一维/二维版本），在 v38 口径下 RSSA 全通过（\(J_c=0\)、\(\mathrm{CVaR}=0\)），在 VKA 下 \(W_\theta=\varnothing\) 或 \(\tau_{esc}\) 尾界爆炸；检验两套口径的判别力差异。
  - (he) **覆盖断裂量化**：闭环注入霍尔掉线→无感回退，测 \(Q_{cl}(\mathcal I)\) 与全局 \(C=\sup dQ_{cl}/dP\)（分位数估计应随 \(N_{eff}\) 增大而**不下降**，呈平台/发散）；同时测分层条件覆盖 \(C_k\) 随定向样本 \(N_{eff,k}\) 以 \(\sim1/\sqrt{N_{eff,k}}\) 下降（命题 130）。
- **PAG 锚与可辨识性**：
  - (hf) **激励设计对照**：恒速段辨识 vs 含负载阶跃段辨识，测 \(\lambda_{min}(F)\)、\(\mathrm{Vol}(\Theta_{resid})\)、\(\Omega_\xi\) 宽度与 sim-plant 残差 \(g_{sim\ plant}\)（命题 134、T_phys）；并做**锚污染消融**（同一台架既微调又锚定 ⇒ 必须被 AnchorContamination 拦截）。
- **MRNL 矿脉**：
  - (hg) **\(\kappa_{mine}\) 与条数背离**：在小规模场景上用穷举/可达性求解器给参考逃逸机理族，比较随机搜索、CEM、梯度引导三种挖掘器的 \(\kappa_{mine}\)、FA 与单步合法率；验证「挖到 10⁴ 条但只覆盖 2 个机理族」的场景（命题 133 的失效模式）。
  - (hh) **盲视式反例**：构造每步偏差均在 \(b_{step}\) 内、但累积后越界的序列（如换相角微漂 + 温漂 + 负载谱叠加），检验 MRNL 对 `single_step_violation` 与盲视型的区分。
- **AFRG 半径与适应**：
  - (hi) **半径标定与失效距离**：在 \(\theta^\*\) 邻域人工制造薄壁区，测经验失效距离与理论半径 \((M(\theta^\*)-m_{crit})/L_\theta\) 的相对偏差；在线适应时验证「未越界 ⇒ 证书保持、越界 ⇒ 回滚并触发再认证」。
- **端到端**：
  - (hj) **长尾 8h 复合工况**（隧道+暴雨+施工区+传感器污损+负载突变+温度上升），对比 v31~v38，测四笔新税、\(\kappa_{mine}\)、\(r_\theta\)、干预集接管率与总税单。

**可证伪预测（预注册，本轮无实机数据，尚未验证）**：

| 编号 | 预测 | 判定阈值 | 若被推翻说明 |
|---|---|---|---|
| P1 | 在 (he) 中，全局 \(C\) 的 95 分位随 \(N_{eff}\) 增大**不下降** | 斜率 ≥ 0（在 2 个数量级 \(N_{eff}\) 上） | 覆盖断裂理论或支撑估计有偏 |
| P2 | 同实验中分层 \(C_k\) 随 \(N_{eff,k}\) 下降且系数 ≈ \(1/\sqrt{N_{eff,k}}\) | 拟合斜率在 \([-0.8,-0.3]\) | 条件化未真正恢复覆盖 |
| P3 | (hd) 中 RSSA 通过率 100% 而 VKA 通过率 0% | VKA 判 \(\Omega_{via}=\varnothing\) | 可生存审计判别力不足 |
| P4 | (hf) 中恒速段 \(\lambda_{min}(F)\) 显著低于含负载阶跃段（数量级差 ≥ 10） | F 谱秩变化可测 | 可辨识性判定阈值不当 |
| P5 | (hg) 中「条数 top-1 挖掘器」的 \(\kappa_{mine}\) 不高于「机理族多样」挖掘器 | κ_mine 差 ≥ 0.1 | 机理族去重/标签器无效 |
| P6 | (hi) 中经验失效距离 ≥ 理论半径，且相对偏差 ≤ 30% | 理论取小后不漏判 | 理论半径公式或 Lipschitz 假设失效 |

## 6. 已知风险与缓解

| 编号 | 风险 | 缓解 |
|---|---|---|
| R266 | **闭环覆盖断裂**：盾/无感回退/适应把轨迹推到训练支撑之外，全局覆盖发散 | 分层条件覆盖 \(C_k\) + 定向故障注入采集 \(P_k\) + 干预集接管硬门（TCSG 第 9 行） |
| R267 | **锚被调教成仿真器**：锚台架同时用于微调，形成新的自证闭环 | 锚台架版本冻结 + held-out 单元 + `AnchorContamination` 直接拒签 |
| R268 | **可辨识性幻觉**：用不可辨识的实验宣称参数已确认 | \(\lambda_{min}(F)\ge\tau_{rank}\) 硬门 + \(\Theta_{resid}\) 强制记账进 \(T_{phys}\) |
| R269 | **矿脉幻觉**：挖到大量反例却集中在少数机理族，\(\kappa_{mine}\) 低 | 按机理族去重 + \(\kappa_{mine}\) 阈值门 + FA 记账 + 新颖/可达分离 |
| R270 | **半径幻觉**：\(L_\theta\) 对神经策略不可靠，理论半径外推失真 | 谱归一化/权重裁剪使 Lipschitz 可控 + 理论/经验半径双报告取小 + 在线裕度监控触发再认证 |
| R271 | **口径混淆**：Ω_rl（测度）与 Ω_via（几何）、Ω_cov（开环）与 Ω_cov^cl（闭环）语义混用 | 接口分离：RSSA 只输出 W_θ 的必要条件，CSC 只认闭环诱导测度；证书字段按域命名，禁止同名复用 |
| R272 | **可生存墙**：维数上升后 \(\lvert G_{grid}\rvert\lvert\Theta_{grid}\rvert\lvert W_{grid}\rvert\) 不可承受 | 分层验证 + 区间收缩 + 仅对 \(W_\theta\) 候选区域加密 + 报告验证成本与税单挂钩 |

**本轮最大风险**：**闭环反馈—覆盖断裂**——为拿「硬约束已满足」的漂亮结论而叠加的每一层反馈（观测器回退、保护盾、在线适应）都在把执行轨迹推到训练支撑之外，使 v38 的覆盖系数趋于无穷；而这些被推到支撑外的状态恰恰是尾部所在。若同时把「盾已介入」记作「风险已处理」，系统就会签出一份统计上完美、动力学上空心的证书。

**结尾一句话**：本轮最大的风险是——证书越依赖闭环保护，它覆盖的真相反而越少；盾每拦下一次越界，就制造一个训练支撑之外、只在事故时才出现的状态，而事故统计恰恰不记录这些被拦下来的状态。
