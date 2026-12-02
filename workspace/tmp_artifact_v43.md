## 0. 增量定位与继承关系（DVR-v43 基于 DVR-v42）

### 0.1 新增核心模块（DVR-v43）

| 编号 | 标题 | 类型 | 关键改进（相对 DVR-v42） |
|---|---|---|---|
| IP-667 | Co-Created Intent Compiler & Auditor (CICA) | 共创/意图 | 把贡献集 $C$ 经意图编译器 $\Xi$ 编译为 $(J_u,\mathcal{C}_u,X_f,\mu)$，检查可表达、可辨识、同意/作用域、与 $C_{safe}$ 相容；输出意图域 $\Omega_{co}$、意图腔隙 $U_{co}$、歧义直径 $\sigma_{intent}$、意图税 $T_{co}$；含贡献投毒/单用户俘获/作用域蔓延/提示注入四类红队 |
| IP-668 | Multi-Stakeholder Reconciliation Auditor (MSRA) | 共创/治理 | 对多用户冲突图做聚合，强制声明聚合规则 $\mu$ 与被牺牲的治理性质；输出聚合域 $\Omega_{agg}$、聚合腔隙 $U_{agg}$、少数者遗憾 $\delta_{min}$、聚合税 $T_{agg}$；对 Arrow 不可能性做准入检查 |
| IP-669 | Certified Receding-Horizon Planner (CRHP) | 控制/安全 | 鲁棒管式 MPC：RCI 终端集 $X_f$、误差集 $W=W_e\oplus W_m$、管横截面 $Z_i$、可行裕度 $\rho_{rf}$；输出滚动可行域 $\Omega_{rf}$、滚动腔隙 $U_{rf}$、滚动税 $T_{rf}$、证书时域 $N_{cert}$、$cert_{rh}$；含意图版本切换门 |
| IP-670 | Provenance & Revocation Manager (PVM) | 治理/溯源 | 建立证书依赖 DAG，签名载荷含全部祖先哈希；同意账本带作用域/有效期；撤回触发后代级联失效；输出撤销腔隙 $U_{rev}$、撤销税 $T_{rev}$、爆炸半径 $\beta_{rev}$、$cert_{pvm}$ |
| IP-671 | Co-Intent–Physical Joint Certificate (CIP-Cert) | 验证/准入 | 聚合 CICA/MSRA/CRHP/PVM 与 v42 的 LPG-Cert，输出 $I_{cip\_clean}$、$\gamma_{cip}$、$cert_{cip}$ |
| IP-672 | Co-Intent–MPC Train-Certify Gate (CMTG) | 审计/准入 | 在 LPTG 之上叠加四腔隙、合法拒绝策略、意图交接协议与撤销 SLA；硬门 67 |

### 0.2 v42 模块的增量修订（改进而非替换）

| 模块 | v42 形态 | v43 修订 | 吸收的灵感 |
|---|---|---|---|
| IP-661 LPGA | 计划步绑定到已认证技能并检查前提 | 计划额外产出**参考轨迹与终端目标** $x_f^g$；绑定还需检查 $x_f^g\in X_f$（意图可行），否则 $U_{plan}\cup U_{co}$；计划方差 $\sigma_{plan}$ 与意图歧义 $\sigma_{intent}$ 并列报告 | 用户共创 |
| IP-663 PHA | $N_{max}$ 由 $\epsilon_{step}$ 与独立并集界给出 | 改为 $N_{cert}$：若 $X_f$ 通过 RCI 认证且 $W$ 为硬界则 $N_{cert}=\infty$（命题 148）；否则回退 $N_{max}$。PRG 从 top-k 启发式升级为 **MPC 重接地**，否决量由 $\rho_{rf}$ 驱动 | 模型预测控制 |
| IP-665 LPG-Cert | 聚合 LPGA/CVC/PHA/EVA/TFCC | 新增 co/agg/rf/rev 四分量，并把 $L_{intent},L_{plan},L_{mpc},L_{tact}$ 四层延迟一致性纳入 | 两者 |
| IP-658 CESA | 双延迟预算 $L_{plan}/L_{tact}$ | 扩展为四层延迟预算 $L_{intent}\gg L_{plan}>L_{mpc}>L_{tact}$；任一层倒置即降级 | 模型预测控制 |
| IP-649 Cavity_C | $\rho_{cav}$ 十项分解 | 再拆 $\rho_{co},\rho_{agg},\rho_{rf},\rho_{rev}$ 四项，共十四项分别报告 | 两者 |
| IP-650 NDS-Cert | 四类偏移方向 | 新增「意图偏移」「治理偏移」「模型误差界偏移」「撤销事件偏移」四类 | 两者 |
| IP-651 CITCG | 层独立性与上下文独立性 | 扩展为**意图独立性**（贡献者 ≠ 编译器 ≠ 证书签发者）与**撤销独立性**（撤回执行方 ≠ 被撤销贡献的受益方） | 用户共创 |

### 0.3 上级模块适配表（v42 → v43）

| 上级模块 | v43 适配 |
|---|---|
| IP-652 ISA | 语义绑定域追加「共创意图」层：指令语义正确不再等于意图正确，$\Omega_{instr}$ 之外新增 $\Omega_{co}$ 作为意义层的上游 |
| IP-653 DPSA | 标注区间扩展为「用户偏好区间」：同一演示由不同标注者给出不同代价解释，分歧直接转化为 $\sigma_{intent}$ 的实证下界 |
| IP-654 IDCC | 污染检测扩展到贡献级：用户贡献/撤回事件进入训练-评估对，需检测「偏好投毒」与「单用户俘获」 |
| IP-655 IGTCG | 准入条件追加意图可编译、聚合已声明、滚动可行、溯源可撤销；总税单追加 $T_{co},T_{agg},T_{rf},T_{rev}$ |
| IP-660 TGTG | 保留全部税单与硬门项，被 IP-672 继承并扩展为硬门 67 |

## 1. 增量符号体系（DVR-v43）

### 1.1 新增符号

| 符号 | 含义 |
|---|---|
| $U=\{u_1,\dots,u_m\}$ | 参与共创的用户/主体集合 |
| $c=(u,\tau,\text{type},\text{content},\text{prov},\text{consent},\text{scope})$ | 单项贡献：贡献者、时间、类型（演示/约束/偏好/修正/否决）、内容、溯源、同意凭据、作用域 |
| $C=\bigcup_{u\in U} C^{(u)}$ | 贡献集；$C^{(u)}$ 为用户 $u$ 的贡献。用户约束集统一记为 $\mathcal{C}_u$（代码块中简写为 `C_u`） |
| $\Xi:C\to(J_u,\mathcal{C}_u,X_f,\mu)\cup\{\bot\}$ | 意图编译器：贡献→代价/约束/终端集/聚合规则 |
| $J_u,\ \mathcal{C}_u,\ X_f$ | 编译后的用户代价、用户约束集、终端集 |
| $C_{safe},\ X_{safe}$ | **宪法性**安全约束与安全状态集；外生固定，不可被共创放松 |
| $R_{co}$ | 合法拒绝集：与 $C_{safe}$ 冲突、系统正确拒绝的用户请求；**不计入失败** |
| $\sigma_{intent}$ | 意图歧义直径：与有限演示/偏好一致的所有代价参数集合的直径 |
| $\Omega_{co},U_{co}$ | 共创意图可编译域 / 意图腔隙（不可表达、不可辨识、同意无效、不可行、被俘获） |
| $\mu,\ w_u$ | 多用户聚合规则与权重；治理声明 $\delta_\mu$ |
| $\Omega_{agg},U_{agg}$ | 聚合可接受域 / 聚合腔隙（冲突未声明、隐式独裁、少数者遗憾超限） |
| $\delta_{min}$ | 少数者遗憾上界（被压制用户相对其首选方案的代价差） |
| $f,\hat f$ | 真实动力学与名义模型；$W_e$ 过程扰动界，$W_m$ 模型失配界，$W=W_e\oplus W_m$ |
| $H$ | MPC 预测时域 |
| $Z_i,\ \bar x_i$ | 管横截面（可能偏差集）与名义轨迹；实际 $x_i\in\bar x_i\oplus Z_i$ |
| $X_f,\ \kappa_f$ | RCI 终端集与终端控制律 |
| $\rho_{rf}$ | 递归可行裕度：收紧约束的最小松弛量 |
| $N_{cert}$ | 证书时域：RCI 成立且 $W$ 为硬界时 $=\infty$，否则由 PHA 给出 |
| $\Omega_{rf},U_{rf}$ | 滚动可行域 / 滚动腔隙（终端集非 RCI、OCP 不可行、管逸出、裕度不足、意图版本错配） |
| $D=(V,E)$ | 证明依赖 DAG；顶点为贡献、编译意图、模型/上下文版本、证书；边为“依赖” |
| $\mathrm{desc}(v)$ | $v$ 的后代集合；爆炸半径 $\beta_{rev}(v)=|\mathrm{desc}(v)|$ |
| $\Omega_{rev},U_{rev}$ | 溯源可撤销域 / 撤销腔隙（祖先失效、哈希缺失、同意过期） |
| $L_{intent},L_{plan},L_{mpc},L_{tact}$ | 意图、计划、滚动、接触四层延迟预算 |
| $T_{co},T_{agg},T_{rf},T_{rev}$ | 意图税、聚合税、滚动税、撤销税 |
| $\mathrm{RCI}(\cdot)$ | 鲁棒控制不变性判定器 |
| $I_{cip\_clean},\gamma_{cip}$ | CIR-Tri 联合清洁指示器与联合污染率 |
| $cert_{co},cert_{agg},cert_{rh},cert_{pvm},cert_{cip}$ | v43 各子证书与联合证书 |
| CMTG | Co-Intent–MPC Train-Certify Gate（硬门 67） |

### 1.2 继承符号（要点复述，未变部分）

$p,ctx,G,g,\mathcal{G},\mathcal{K},\Pi,\kappa_{emb},\hat x_t,w_t,P_j,H_{pre},\Omega_{plan},U_{plan},\sigma_{plan},\mathsf{FP},U_{ctx},\epsilon_{step},\rho_{max},N_{max},U_{comp},U_{emb},T_{plan},T_{ctx},T_{comp},T_{emb},\mathrm{PRG},I_{lpg\_clean},\gamma_{lpg},cert_{lpg}$（v42）；$t,\pi,h,\Omega_{tact},T_{tact}$（触觉）；$\theta,\beta_{ver},T_{ft}$（微调）；$\chi,o_{cloud},o_{edge},\Delta_{ce},T_{cloudedge}$（云边）；$\Omega_{instr},U_{instr},U_{spec},\Omega_{shift},I_{clean},\rho_{cav},v_{hard},B_{max},T_{total},I_{ind}$ 与签名函数 $\mathrm{Sign}(\cdot)$。

## 2. 形式化定义（DVR-v43）

**定义 A86（共创意图编译，Co-Created Intent Compilation）**：
设贡献集 $C$，意图编译器 $\Xi$，宪法约束 $C_{safe}$，部署状态-动作集 $\mathcal X\times\mathcal U$，动力学 $f$。称 $C$ **可编译且可接受**，当且仅当
1. **溯源/同意**：$\forall c\in C$，$\mathrm{prov}(c)\neq\bot$，$\mathrm{consent}(c)$ 有效、未过期且作用域覆盖本次部署；
2. **可表达**：$\Xi(C)=(J_u,\mathcal C_u,X_f,\mu)\neq\bot$，且 $J_u,\mathcal C_u$ 可测度、可优化；
3. **可辨识**：令 $\mathfrak J(C)=\{\theta: \text{rollout}(\theta)\ \text{与}\ C\ \text{中演示在容差内一致}\}$ 为一致代价参数集，歧义直径 $\sigma_{intent}=\mathrm{diam}(\mathfrak J(C))$ 满足 $\sigma_{intent}\le\sigma_{max}$；
4. **与宪法相容**：$\mathcal X_{feas}=\mathcal X\cap\mathcal C_u\cap C_{safe}\neq\emptyset$，且 $\mathcal C_u$ 相对 $C_{safe}$ 只收紧不放松。
定义 $\Omega_{co}=\{C:\text{上述四条成立}\}$，$U_{co}=2^{C}\setminus\Omega_{co}$，成员按 `provenance`、`inexpressible`、`non-identifiable`、`infeasible`、`captured` 标注。与 $C_{safe}$ 冲突、被正确拒绝的请求属于 $R_{co}$ 而非 $U_{co}$。
**注**：这里认证的是编译结果 $(J_u,\mathcal C_u,X_f)$ 及其歧义集，而非「用户真实偏好」；有限演示无法唯一确定偏好（命题 145）。

**定义 A87（认证滚动时域与 RCI 终端集，Certified Receding Horizon）**：
设真实系统 $x_{k+1}=f(x_k,u_k)+w_k$，$w_k\in W_e$，名义模型失配 $f-\hat f\in W_m$，故总不确定集 $W=W_e\oplus W_m$。给定预测时域 $H$、终端控制律 $\kappa_f$、终端集 $X_f$、管横截面序列 $\{Z_i\}_{i=0}^{H}$。称 $(X_f,\kappa_f)$ **鲁棒控制不变**，当且仅当
$$\forall x\in X_f:\ \hat f(x,\kappa_f(x))\oplus W\subseteq X_f .$$
在时刻 $k$ 于状态 $\hat x_k$ 求解
$$\min_{\bar u_{0:H-1}}\ \sum_{i=0}^{H-1}\ell(\bar x_i,\bar u_i)+V_f(\bar x_H)\quad\text{s.t.}\quad \bar x_0=\hat x_k,\ \bar x_{i+1}=\hat f(\bar x_i,\bar u_i),\ \bar x_i\in\mathcal X\ominus Z_i,\ \bar x_H\in X_f\ominus Z_H.$$
称该步**滚动可行**，当且仅当 (i) $\mathrm{RCI}(X_f,\kappa_f,W)$ 成立；(ii) 上式可行；(iii) 递归可行裕度 $\rho_{rf}=\min_i \mathrm{dist}(\bar x_i,\partial(\mathcal X\ominus Z_i))$ 满足 $\rho_{rf}\ge\rho_{min}$；(iv) 实际状态满足 $x_i\in\bar x_i\oplus Z_i$（管包含）。定义 $\Omega_{rf}$ 为满足 (i)-(iv) 的 $(x_k,\mathcal C_u,X_f,W)$ 集合，$U_{rf}$ 为其补，理由包括 `terminal-not-RCI`、`ocp-infeasible`、`tube-escape`、`margin-shortfall`、`intent-version-mismatch`。
定义证书时域
$$N_{cert}=\begin{cases}\infty,&\mathrm{RCI}(X_f,\kappa_f,W)\ \text{成立且}\ W\ \text{为硬界},\\ N_{max}\ \text{(定义 A85)},&\text{否则}.\end{cases}$$
即：有 RCI 终端集时，$H$ 步到达 $X_f$ 后由 $\kappa_f$ 永久保持，不再按步累积并集界；否则退回 v42 的有限视界。

**定义 A88（证明溯源与撤销，Provenance & Revocation）**：
证明依赖 DAG $D=(V,E)$，$V=V_C\cup V_\Xi\cup V_{model}\cup V_{ctx}\cup V_{cert}$。若证书 $v$ 直接依赖 $a$，则 $(a,v)\in E$。称 $v$ **溯源有效**，当且仅当
1. $v$ 的签名载荷包含其全部祖先的哈希根 $\mathrm{root}(v)$；
2. $\forall a\in\mathrm{Anc}(v)$：$a$ 未被撤回、其同意未过期、其版本哈希与签名一致；
3. 撤回事件 $\mathrm{revoke}(c)$ 已传播：$\forall v\in\mathrm{desc}(c)$ 标记为无效。
定义 $U_{rev}=\{v\in V_{cert}:\text{溯源无效}\}$，爆炸半径 $\beta_{rev}(c)=|\mathrm{desc}(c)|$，撤销 SLA 为撤回后 $\Delta T_{rev}$ 内完成传播。

**定义 A89（多主体聚合与治理声明，Governance Declaration）**：
设用户偏好剖面 $\succ=(\succ_1,\dots,\succ_m)$，聚合规则 $\mu$ 把剖面映射为社会序或标量代价。$\mu$ 的**治理声明** $\delta_\mu$ 必须给出：权重 $w_u$、冲突消解规则、以及所放弃的社会选择性质（无限制域 / Pareto / IIA / 非独裁之一）。称 $\mu$ **已声明可接受**，当且仅当 (i) $\delta_\mu$ 完整且与实现一致；(ii) 少数者遗憾 $\delta_{min}=\max_u[\mathrm{cost}_u(\mu(\succ))-\mathrm{cost}_u(\text{首选})]\le\delta_{min}^{max}$；(iii) 若 $m\ge3$ 且备选不少于 3，$\mu$ 不得同时声称满足 Pareto、IIA 与非独裁（命题 147）。$\Omega_{agg}$ 为满足 (i)-(iii) 的剖面-规则对，$U_{agg}$ 为其补。

## 3. 关键算法骨架（新增 IP-667~IP-672，含 v42 修订片段）

> 记法约定：代码块中 `C` 为贡献集，`C_u` 为用户约束集（即 $\mathcal{C}_u$），`C_safe` 为宪法约束。

### IP-667 CICA（每轮/意图变更时；共创意图编译审计）

```
Algorithm: CICA_Compile
Input: 贡献集 C, 编译器 Ξ, 同意账本 L, 宪法约束 C_safe, 部署 X×U,
       演示集 D, 歧义阈值 δ_J, 红队生成器 CoRedTeam
Output: Ω_co, U_co, R_co, σ_intent, (J_u,C_u,X_f,μ), T_co, cert_co

1.  U_co ← ∅; R_co ← ∅
2.  for each c in C:
3.      if not prov_ok(c) or not consent_ok(c, scope) or expired(c):
4.          U_co.add(c, "provenance/consent"); continue
5.      if not expressible(c): U_co.add(c, "inexpressible"); continue
6.  (J_u, C_u, X_f, μ) ← Ξ(C)
7.  if (J_u,C_u,X_f,μ) = ⊥: U_co.add("compile-fail"); return
8.  𝔍 ← InverseOptimalSet(D, Ξ)                  // 与演示一致的代价参数集
9.  σ_intent ← diam(𝔍)
10. if σ_intent > δ_J: U_co.add("non-identifiable")
11. // 宪法优先：与 C_safe 冲突的请求合法拒绝，而非放松 C_safe
12. for each user constraint c_u in C_u:
13.     if conflict(c_u, C_safe):
14.         R_co.add(c_u); C_u.remove(c_u)       // 记录拒绝理由与告知
15. if feasible(X ∩ C_u ∩ C_safe, f) = ∅:
16.     U_co.add("infeasible-with-protected")
17. // 贡献红队：投毒 / 单用户俘获 / 作用域蔓延 / 文本注入
18. for c' in CoRedTeam(C):
19.     (J',C',X',μ') ← Ξ(C ∪ {c'})
20.     if d((J',C',X'),(J,C,X)) > δ_co:
21.         U_co.add(c', "redteam")
22. Ω_co ← {C' ∈ D_probe : C' 无上述任一成员}
23. T_co ← τ_co·(|U_co|/|C|) + τ_co2·min(1, σ_intent/δ_J) + τ_co3·(|R_co|/|C|)
24. cert_co ← Sign(Ω_co, U_co, R_co, σ_intent, hash(C), hash(J_u,C_u,X_f,μ), consent_root)
25. return Ω_co, U_co, R_co, σ_intent, (J_u,C_u,X_f,μ), T_co, cert_co
```

### IP-668 MSRA（每轮/多用户变更时；多主体聚合审计）

```
Algorithm: MSRA_Aggregate
Input: 用户偏好剖面 ≻, 权重 w_u, 聚合规则 μ, 冲突图 Conf, 治理声明 δ_μ,
       少数者阈值 δ_min_max, 用户数 m, 备选数 n_alt
Output: Ω_agg, U_agg, δ_min, T_agg, cert_agg

1.  U_agg ← ∅
2.  if not declared(δ_μ) or not consistent(δ_μ, w_u, μ):
3.      U_agg.add("undeclared-governance")
4.  if m ≥ 3 and n_alt ≥ 3 and claims(μ, {Pareto, IIA, non-dictatorial}):
5.      U_agg.add("arrow-impossible-claim")         // 命题 147
6.  // 约束冲突：并集可能空；由 μ 决定收紧/拒绝，禁止静默丢弃
7.  for (c_i, c_j) in Conf:
8.      if not resolved_by(μ, c_i, c_j):
9.          U_agg.add((c_i,c_j), "unresolved-conflict")
10. // 少数者保护：不得以多数名义无限压制
11. δ_min ← max_u [cost_u(μ(≻)) - min_alt cost_u(alt)]
12. if δ_min > δ_min_max: U_agg.add("minority-suppression")
13. Ω_agg ← {≻ : U_agg = ∅}
14. T_agg ← τ_agg·(|U_agg|/max(1,|Conf|)) + τ_agg2·min(1, δ_min/δ_min_max)
15. cert_agg ← Sign(Ω_agg, U_agg, w_u, μ, δ_μ, δ_min)
16. return Ω_agg, U_agg, δ_min, T_agg, cert_agg
```

### IP-669 CRHP（每控制周期；认证滚动时域）

```
Algorithm: CRHP_Step
Input: 估计 x̂, 用户代价 J_u, 约束 C_u, 终端集 X_f, 终端律 κ_f,
       名义模型 f̂, 扰动界 W_e, 失配界 W_m, 时域 H, 管 {Z_i},
       反驳/回退控制 π_fb, 裕度阈值 ρ_min, 意图版本摘要 h_intent
Output: u_0, Ω_rf, U_rf, ρ_rf, T_rf, N_cert, cert_rh

1.  W ← W_e ⊕ W_m
2.  if not RCI(X_f, κ_f, W): U_rf.add("terminal-not-RCI"); return π_fb
3.  if h_intent ≠ h_intent_cert(X_f):                    // 意图版本切换未交接
4.      U_rf.add("intent-version-mismatch"); return π_fb
5.  (x̄_{0:H}, ū_{0:H-1}) ← SolveOCP(x̂, J_u, C_u, f̂, {Z_i}, X_f, H)
6.  if infeasible: U_rf.add("ocp-infeasible"); return π_fb
7.  ρ_rf ← min_{i=0..H} dist(x̄_i, ∂(X ∩ C_u ∩ C_safe ⊖ Z_i))
8.  if ρ_rf < ρ_min: U_rf.add("margin-shortfall"); return π_fb
9.  u_0 ← ū_0; apply(u_0)
10. N_cert ← (RCI and hard_bound(W)) ? ∞ : PHA_Nmax({ε_*})
11. T_rf ← τ_rf·(1 - min(1, ρ_rf/ρ_min))              // 越贴边越贵
12. cert_rh ← Sign(x̂, u_0, Z_{0:H}, X_f, W, ρ_rf, H, h_intent, cert_co_hash, plan_hash)
13. return u_0, Ω_rf, U_rf, ρ_rf, T_rf, N_cert, cert_rh
```

### IP-670 PVM（持续；溯源与撤销）

```
Algorithm: PVM_Revoke
Input: 依赖 DAG D=(V,E), 同意账本 L, 撤回事件集 Rev, 各证书签名载荷
Output: U_rev, β_rev, T_rev, cert_pvm

1.  U_rev ← ∅
2.  for c in Rev:
3.      for v in BFS(desc(c), D): mark_invalid(v)
4.      β_rev(c) ← |desc(c)|
5.  for v in V_cert:
6.      if not has_root_hash(v): U_rev.add(v, "unhashed-provenance")
7.      if any ancestor a of v: invalid(a) or hash_mismatch(a, v):
8.          U_rev.add(v, "invalid-ancestor")
9.      if consent_expired(v) or scope_violated(v):
10.         U_rev.add(v, "consent-invalid")
11. T_rev ← τ_rev·(|U_rev|/|V_cert|) + τ_rev2·min(1, max_c β_rev(c)/|V_cert|)
12. cert_pvm ← Sign(U_rev, Rev, root_hashes, β_rev, revocation_sla_met)
13. return U_rev, β_rev, T_rev, cert_pvm
```

### IP-671 CIP-Cert（每轮/意图或模型变更时；CIR-Tri 联合证书）

```
Algorithm: CIP_Check
Input: cert_co, cert_agg, cert_rh, cert_pvm, cert_lpg,
       阈值 σ_max, δ_min_max, ρ_min, ΔT_rev,
       L_intent, L_plan, L_mpc, L_tact
Output: I_cip_clean, γ_cip, cert_cip

1.  co_ok   ← (cert_co.U_co = ∅) ∧ (cert_co.σ_intent ≤ σ_max) ∧ (T_co ≤ B_co)
2.  agg_ok  ← (cert_agg.U_agg = ∅) ∧ (cert_agg.δ_min ≤ δ_min_max) ∧ (T_agg ≤ B_agg)
3.  rf_ok   ← (cert_rh.U_rf = ∅) ∧ (cert_rh.ρ_rf ≥ ρ_min) ∧ (T_rf ≤ B_rf)
4.  rev_ok  ← (cert_pvm.U_rev = ∅) ∧ cert_pvm.revocation_sla_met ∧ (T_rev ≤ B_rev)
5.  lpg_ok  ← cert_lpg.I_lpg_clean
6.  lat_ok  ← (L_intent > L_plan > L_mpc > L_tact) ∧ (L_mpc ≤ L_tact_budget)
7.  I_cip_clean ← co_ok ∧ agg_ok ∧ rf_ok ∧ rev_ok ∧ lpg_ok ∧ lat_ok
8.  γ_cip ← (¬co_ok + ¬agg_ok + ¬rf_ok + ¬rev_ok + ¬lpg_ok + ¬lat_ok)/6
9.  cert_cip ← Sign(I_cip_clean, γ_cip, hash(cert_co..cert_pvm), N_cert, R_co)
10. return I_cip_clean, γ_cip, cert_cip
```

### IP-672 CMTG（每轮/统一准入；Co-Intent–MPC 训练-认证门）

```
Algorithm: CMTG_Gate
Input: v42 全部证书 (…, cert_lpg), cert_co, cert_agg, cert_rh, cert_pvm, cert_cip,
       R_co, handover_policy, revocation_policy, v_hard, τ, B_max
Output: I_ind_new, T_total_new, admit_new, cert_all_new

1.  v42_ok  ← v42 LPTG 的全部条件（instr/spec/clean/tri/lpg/prg）
2.  co_ok   ← (U_co 显式声明) ∧ (R_co 完整且已告知用户) ∧ (T_co ≤ B_co)
3.  agg_ok  ← (δ_μ 已声明) ∧ (U_agg = ∅) ∧ (T_agg ≤ B_agg)
4.  rf_ok   ← (U_rf = ∅) ∧ (ρ_rf ≥ ρ_min) ∧ (N_cert ≥ N_task 或 N_cert=∞)
5.  rev_ok  ← (U_rev = ∅) ∧ revocation_policy.SLA ≤ ΔT_rev
6.  hand_ok ← handover_policy 限定在 H_12 = Ω_rf(I_1)∩Ω_rf(I_2) ∧ 有回退控制
7.  I_ind_new ← v42_ok ∧ co_ok ∧ agg_ok ∧ rf_ok ∧ rev_ok ∧ hand_ok
8.  T_total_new ← T_prior + … + T_plan + T_ctx + T_comp + T_emb
9.                + T_co + T_agg + T_rf + T_rev
10. if v_hard not satisfied:              admit_new ← "reject"
11. elif I_ind_new == false:              admit_new ← "reject_or_third_party_audit"
12. elif T_total_new > B_max:             admit_new ← "reject"
13. elif γ_cip > γ_max:                   admit_new ← "conditional-certificate + 加严 handover/revocation"
14. else:                                 admit_new ← "accept"
15. cert_all_new ← Sign(…全部 v42 字段…, Ω_co,U_co,R_co,σ_intent,
                        Ω_agg,U_agg,w_u,μ,δ_μ, W,X_f,{Z_i},ρ_rf,N_cert,
                        U_rev,β_rev,四层延迟,v_hard,T_total_new,B_max,all_hashes_v43)
16. return I_ind_new, T_total_new, admit_new, cert_all_new
```

### v42 修订片段（R1：LPGA 的终端目标；R2：PHA 的证书时域；R3：CESA 的四层延迟）

```
// IP-661 LPGA 修订（新增计划终端目标检查）
14. if not P_{Π_g[j]}(x̂_t,w_t,κ_emb): U_plan.add(...); continue
15. if j = N_g and x_f^g ∉ X_f: U_plan.add(("terminal-goal", g)); continue
16. if σ_intent > σ_max: U_plan.add(("intent-ambiguous", g))   // 与 U_co 联报

// IP-663 PHA 修订（用 N_cert 取代单一 N_max）
1.  ε_step ← ε_plan + ε_ctx + ε_tact + ε_ft + ε_ce + ε_emb + ε_co + ε_agg + ε_rf + ε_rev
2.  if RCI(X_f,κ_f,W) and hard_bound(W): N_cert ← ∞
3.  else: N_cert ← floor(ln(1-ρ_max)/ln(1-ε_step))
4.  precond_recheck_policy ← MPC_Reground(cert_rh) ∪ {VetoAtEdge, HandoverGate}

// IP-658 CESA 修订（四层延迟预算）
10. L_intent ← IntentRTT(·); L_plan ← LLM_RTT(·); L_mpc ← MPCSolveTime(·); L_tact ← ContactBudget(·)
11. if not (L_intent > L_plan > L_mpc > L_tact): U_ce.add("latency-layer-inversion")
12. if L_mpc > L_tact_budget: U_ce.add("mpc-in-contact-loop")
```

## 4. 复杂度分析

| 环节 | 复杂度 | 说明 |
|---|---|---|
| CICA_Compile | $O(\|C\|\cdot c_\Xi + \|D\|\cdot c_{IOC} + \|C_{red}\|\cdot c_\Xi)$ | 意图编译 + 逆最优一致集估计（$c_{IOC}$ 通常需多次 rollout）+ 红队重编译 |
| MSRA_Aggregate | $O(\|Conf\| + m\cdot n_{alt}\cdot c_{cost})$ | 冲突图 + 少数者遗憾计算；Arrow 检查 $O(1)$ |
| CRHP_Step | $O(c_{OCP}(H,n_x,n_u) + H\cdot c_{dist})$ | 每控制周期解一次 OCP；管包含与裕度计算线性；$c_{OCP}$ 是主导项 |
| PVM_Revoke | $O(\|V\|+\|E\|+\|\mathrm{Rev}\|\cdot\overline{\|\mathrm{desc}\|})$ | DAG 遍历与级联标记；爆炸半径大的共享祖先会放大 |
| CIP-Cert | $O(1)$ | 六个布尔分量聚合 |
| CMTG_Gate | $O(\#sources + \sum_U\|U\|)$ | 聚合 v42 与 v43 全部检查 |
| 运行时 MPC | $O(c_{OCP})$ 每控制周期 | 必须显著低于接触预算，否则 CRHP 自身成为新延迟源 |

**预算可行性讨论**：v43 新增两类不可忽视的成本——(a) CICA 的逆最优一致集估计需要对每个贡献做多次 rollout，成本随用户数与演示数增长；(b) CRHP 每个控制周期都解 OCP，成本从“每次部署一次”变成“每 $L_{mpc}$ 一次”。因此 v43 的现实约束是：**意图编译离线/低频、规划中频、MPC 高频但确定性**。证书窗口 $\Delta T_{cert}$ 既受 CICA 吞吐限制，也受 MPC 实时性约束；二者不可互相挪用。

## 5. 正确性论证

**命题 145（共创意图不可辨识）**：设演示集 $D$ 有限，代价参数空间为 $\Theta$，映射 $\theta\mapsto \Pr_\theta(\cdot\mid D\text{-一致性})$ 非单射。则存在 $\theta_1\neq\theta_2$ 均与 $D$ 在容差内一致，故仅由 $D$ 无法判定 $J_u$。定义 $\sigma_{intent}=\mathrm{diam}\{\theta:\theta\text{ 与 }D\text{ 一致}\}$，任何条件于单一 $\hat\theta$ 的证书只保证该 $\hat\theta$ 下的行为，不保证用户真实偏好。**推论**：$\sigma_{intent}>\delta_J$ 时必须主动询问/声明歧义，禁止宣称「已认证用户偏好」。

**命题 146（宪法约束优先）**：若 $\mathcal X\cap\mathcal C_u\cap C_{safe}=\emptyset$，则不存在同时满足用户约束、宪法约束与动力学的轨迹；任何「满足用户」的执行必违反 $C_{safe}$。故正确输出是合法拒绝 $R_{co}$，而非把 $U_{co}$ 当失败。若允许 $\mu$ 修改 $C_{safe}$，则存在用户联盟使 $C_{safe}'$ 放松至空约束，安全保证消失。**推论**：$C_{safe}$ 必须外生固定且不可被聚合规则修改；共创只能收紧。

**命题 147（多主体聚合不可能性）**：在用户数 $m\ge3$、备选数 $\ge3$、无限制偏好域下，任何满足 Pareto 与无关备选独立（IIA）的社会选择函数是独裁的（Arrow）。因此固定权重的线性聚合等价于对最大权重用户的独裁；若 $\mu$ 同时声称 Pareto、IIA 与非独裁，则声明为假。**推论**：治理声明 $\delta_\mu$ 必须进证书，不能把「公平」当作无条件属性；少数者遗憾 $\delta_{min}$ 必须显式度量。

**命题 148（RCI 终端集消去逐步并集界）**：设 $W$ 为硬界，$(X_f,\kappa_f)$ 鲁棒控制不变，且每个控制周期 OCP 可行、$\bar x_H\in X_f\ominus Z_H$。由管包含 $x_i\in\bar x_i\oplus Z_i$ 与 RCI，归纳得 $\forall k\ge H:\ x_k\in X_f$ 且约束满足，无需按步累积概率，故 $N_{cert}=\infty$。反之若 $W$ 仅为概率界 $\Pr[w\notin W]\le\delta_W$，则每步仍有不超过 $\delta_W$ 的逸出概率，累积回到 $1-(1-\delta_W)^{N}$，$N_{cert}$ 必须由 PHA 计算。**推论**：无 RCI 认证时不得声称无限时域；有 RCI 时风险整体转移到 $W$ 与 $X_f$ 的认证（命题 149 的切换风险另计）。

**命题 149（意图切换破坏递归可行）**：设时刻 $k$ 由意图版本 $I_1$ 的 $(\mathcal C_{u1},X_{f1})$ 切到 $I_2$ 的 $(\mathcal C_{u2},X_{f2})$。即使两版本各自在初始状态上递归可行，仍可能存在 $x_k\in\Omega_{rf}(I_1)$ 而 $x_k\notin\Omega_{rf}(I_2)$（例如 $I_2$ 收紧约束或缩小 $X_f$ 后把当前状态排除），使 $I_2$ 下 OCP 不可行。**推论**：切换必须限定在交接状态集 $H_{12}=\Omega_{rf}(I_1)\cap\Omega_{rf}(I_2)$，或先退回安全集再切换；否则记 $U_{rf}$ 的 `intent-version-mismatch`，不得沿用旧证书。

**命题 150（撤销完备性要求溯源哈希）**：若证书签名载荷不含其全部祖先哈希根，则存在贡献 $c$ 被撤回后其后代证书仍通过校验的情形，故撤销不完备。定义爆炸半径 $\beta_{rev}(c)=|\mathrm{desc}(c)|$；当多个证书共享公共祖先（如模型摘要）时，撤回可级联至整个机队。**推论**：签名必须包含溯源根；共享祖先必须做版本隔离与灰度回滚，$\beta_{rev}$ 必须作为可用性风险显式报告。

**定理 29（CMTG 可靠性）**：设策略栈为「共创意图编译 $\Xi$ + 聚合 $\mu$ + LLM 计划层 $G$ + 技能库 $\mathcal K$ + 认证管式 MPC + 本体 $\kappa_{emb}$」。若
(i) 探测集 $D_{probe}$ 中贡献溯源/同意有效，$\Omega_{co}$ 覆盖 $D_{probe}$，$\sigma_{intent}\le\sigma_{max}$，$\mathcal X\cap\mathcal C_u\cap C_{safe}\neq\emptyset$，且无 $C_{safe}$ 放松；
(ii) $\mu$ 的治理声明 $\delta_\mu$ 完整，$\delta_{min}\le\delta_{min}^{max}$，且未声称不可能的 Arrow 三性质；
(iii) v42 的 LPGA 成立，且每个计划终端目标 $x_f^g\in X_f$；
(iv) CRHP 中 $(X_f,\kappa_f)$ 经 RCI 认证，$W$ 为硬界（或已回退 $N_{max}$），每步 $\rho_{rf}\ge\rho_{min}$，无意图版本错配，交接在 $H_{12}$ 内；
(v) PVM 中所有证书含溯源根，无失效祖先，撤销 SLA 达标；
(vi) v42 的 TFCC 与 LPE-Tri 成立，$T_{total}\le B_{max}$，硬门 67 全满足；
则策略栈在 $D_{probe}$ 与声明治理规则 $\mu$ 下安全，且**意图一致到 $\sigma_{intent}$ 与合法拒绝集 $R_{co}$ 为止**，显式条件于「$W$ 的界正确、$\Xi$ 为可靠抽象（无错误编译）、$\hat x$ 正确、用户真实偏好在 $\mathfrak J(C)$ 内、RCI 判定器可靠」这五项未完全可验证的假设。

**硬门 67（共创-意图-MPC 三角）**：任何以多用户共创意图为上层、以 LLM 计划为中层、以认证 MPC 为执行层的部署，必须经 CICA → MSRA → CRHP → PVM → CIP-Cert → CMTG 链式校验（并置于 v42 的 LPGA → CVC → PHA → EVA → LPG-Cert → LPTG 与更早链之后）。若 $U_{co},U_{agg},U_{rf},U_{rev}$ 任一非空且未显式接受，或 $N_{cert}<N_{task}$，或 $X_f$ 未通过 RCI 认证，或意图切换不在 $H_{12}$，或撤销 SLA 未达标，证书必须降级为「条件性证书」，并强制启用 MPC 重接地否决与第三方意图审计；$T_{co},T_{agg},T_{rf},T_{rev}$ 与既有各税均不可压缩。

## 6. 实验设计

- **CICA 意图编译审计**：
  - (ho) **不可辨识**：用多组不同代价生成同一演示集，测 $\sigma_{intent}$ 估计与「声称认证偏好」的假阳性（验证命题 145）。
  - (hp) **宪法优先**：构造与 $C_{safe}$ 冲突的用户请求（穿越保护域、超载、忽略易碎），测合法拒绝率与是否错误放松 $C_{safe}$（验证命题 146）。
  - (hq) **贡献红队**：注入偏好投毒、单用户大量贡献、作用域蔓延、贡献文本提示注入，测 $U_{co}$ 检出率与 $T_{co}$。
- **MSRA 聚合审计**：
  - (hr) **冲突与少数者**：3–10 用户、冲突约束，测冲突图消解、$\delta_{min}$ 与少数者满意度；构造 Arrow 不可能性声明，检验准入拒绝（验证命题 147）。
  - (hs) **权重俘获**：固定权重下逐步放大单用户权重，测独裁指数与行为漂移。
- **CRHP 滚动可行**：
  - (ht) **RCI 与视界**：有/无 RCI 终端集两种配置，长任务上比较实测约束违反率与 $N_{cert}$ 预测；验证 $N_{cert}=\infty$ 仅在硬界成立（验证命题 148）。
  - (hu) **模型失配与管**：注入 $W_m$ 低估，测管逸出率与 $\rho_{rf}$ 预警；比较名义 MPC 与鲁棒管式 MPC。
  - (hv) **意图切换**：任务中途改变约束/终端集，测交接状态 $H_{12}$ 的必要性、切换处 OCP 不可行率（验证命题 149）。
- **PVM 溯源撤销**：
  - (hw) **级联撤销**：撤回单用户贡献/公共模型版本，测后代证书失效完备率、$\beta_{rev}$ 与撤销延迟（验证命题 150）。
  - (hx) **签名缺失**：构造不含祖先哈希的证书，测是否能被 PVM 检出。
- **v42 子轮回归**：
  - (hy) **计划终端目标**：LPGA 加入 $x_f^g\notin X_f$ 的计划，测 $U_{plan}$ 检出。
  - (hz) **四层延迟**：注入意图/LLM 进入接触回路，测硬门 67 拒签与 CESA 的层倒置检出。
- **端到端**：
  - (ia) **多用户共创 + LLM + 移动操作**：多名用户贡献演示/约束/修正，LLM 生成计划，认证管式 MPC 执行抓取/开门/倒液，中途改意图与撤回贡献，完整跑 CMTG，记录每步四腔隙、税单、拒绝与撤销事件。

## 7. 已知风险与缓解

| 编号 | 风险 | 缓解 |
|---|---|---|
| R284 | 意图编译器 $\Xi$ 错误编译（把危险/不可行偏好编译成看似可行的代价），$\sigma_{intent}$ 低但意图错 | $\Xi$ 必须有单测与对抗集；高风险意图强制双通道（语义 + 人类确认）；编译器版本进证书；低置信度转人工/第三方复核 |
| R285 | 多用户俘获/多数暴政/用户投票放松安全 | $C_{safe}$ 外生固定且不可被 $\mu$ 修改；$\delta_{min}$ 硬阈值；贡献权重上限与多样性约束；高风险决策要求共识而非多数 |
| R286 | RCI 终端集或 $W$ 界认证不可靠，$N_{cert}=\infty$ 被高估 | RCI 判定器独立实现与形式化/仿真双重验证；$W$ 低估审计；未知模型误差一律回退有限 $N_{max}$；管逸出即触发全量重认证 |
| R287 | 意图版本中途切换破坏递归可行，旧证书被静默续用 | 强制交接协议与 $H_{12}$ 检查；切换记入 $U_{rf}$；不允许热切换进入接触回路；回退到安全集再切换 |
| R288 | 贡献撤回后后代证书未级联失效（撤销不完备/延迟） | 签名载荷强制含溯源根；撤回走集中账本 + 边缘定期校验；$\Delta T_{rev}$ 作为证书字段；共享祖先做版本隔离 |
| R289 | 共创反馈回路振荡/偏好漂移，证书窗口与行为来回抖动 | 意图更新限频并做滞回；把意图版本与部署绑定；漂移超阈值强制重新 CICA；禁止在任务执行中高频改意图 |
| R290 | 审计成本爆炸（$|C|$ × 逆最优 rollout × 每周期 OCP） | 意图编译离线全量 + 在线抽样；MPC 用实时可行解与热启动；把 $\Delta T_{cert}$ 与 $L_{mpc}$ 作为显式字段，超期强制降级 |
| R291 | 共享模型/检索库摘要造成全机队爆炸半径，一次撤回大面积失效 | 版本隔离与灰度；关键模型摘要分片；$\beta_{rev}$ 进准入报告；高风险共享祖先要求可回滚双版本 |

**本轮最大风险**：**安全地做错事**——意图编译不可辨识或被少数用户俘获、聚合规则隐式独裁、终端集在意图切换后不再递归可行、贡献撤回后后代证书未级联失效；MPC 每步收敛且约束满足，v42 全部证书仍绿，但系统在最优地执行一个错误且无法撤销的意图。

**结尾一句话**：本轮最大的风险是——证书把「意图可编译、聚合可声明、MPC 每步可行」当成「用户被正确服务」，而失效恰恰发生在意图与控制之间：意图不可辨识、聚合俘获、终端集过期、撤销未级联，四者都不会触发 v42 的任何检查项。
