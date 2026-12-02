<!-- IDEA:START -->
**灵感词**：大语言模型、应用落地、移动操作

**继承关系**：本轮（DVR-v42）继承 DVR-v41 的「触觉-微调-云边三角认证」（TFCTC：TGA/FTCV/CESA/TFCC/TGTG、硬门 65、A81、命题 136-138、R274-277），把它从「单一可复算策略 π(a|s,i,t) 的三角认证」推进到**「LLM 规划 + 应用落地 + 移动操作」复合闭环**：被认证的对象不再是策略参数，而是从自然语言到物理动作的**整条编译链** `prompt → LLM → 计划 → 技能 → 本体 → 世界`。新构思：**LLM 计划-技能-本体三角接地认证（LLM-Plan–Skill–Embodiment Triangular Grounding, LPE-Tri）**：把「计划→技能」的接地域 Ω_plan、「上下文可复现域」Ω_ctx、「长程有效视界」Ω_comp、「本体兼容域」Ω_emb 设为四个新的可审计对象，并把「语义正确但物理不可行」的语义-物理接缝腔隙 U_plan、「上下文/版本不可重建」的不可复现腔隙 U_ctx、「单步误差长程复合」的复合腔隙 U_comp、「跨本体迁移失效」的本体腔隙 U_emb 单独记账。本轮编号自 IP-661、命题 139、定理 28、公理 A82、R278 顺延。

v41 已把「接触证据在边缘」「证书会被微调侵蚀」「云端与边缘物理分离」三个默认拿掉。但 v41 仍隐含第四个默认：**被认证的行为生成器是单一、确定、可复算的 π**，且**一次认证对应一个固定本体与一个固定世界**。大语言模型把这个默认换掉：LLM 是**随机的、版本漂移的、黑箱的自然语言编译器**，它的输出（计划）不是一个固定映射，且它的输入不只有指令，还包括检索片段、记忆、工具返回、系统提示、采样参数——这些共同决定计划；一旦任一项变化，同一指令产出不同计划。应用落地把这个默认换掉：真实用户指令空间开放、模型/提示/技能库三版本在灰度期共存、回滚必须可验证、云端 LLM 延迟与接触级安全预算不在同一量级。移动操作把这个默认换掉：计划的可执行性依赖**本体参数 κ**（臂长、负载、夹爪、底盘）与**时变世界状态 w**（物体被人移动、通道被堵），且任务以 N 步长程展开，局部误差会复合。

于是 v42 要命名的新盲区是：**LLM 计划在语义层面正确、在云端审计中通过、在边缘逐技能执行得合法，却在第 k 步因「计划-物理接缝断裂」或「上下文不可复现」或「长程复合」而静默失效；失效不在任何单步技能的证书里，因此 v41 的整条链（TGA/FTCV/CESA/TFCC/TGTG）全部显示绿色。**

**直觉与动机**：

1. **「大语言模型」→ 计划是随机编译产物，证书要压到「计划的像」而不是编译器本身**：直觉上，LLM 只是把「把杯子放到架子上」翻译成动作序列，翻译错了自然会被发现。但 LLM 的输出空间是开放计划文本/结构，一次采样的计划只是**一个样本**；同一指令在不同采样下可能给出不同计划，其中一部分语义正确但物理不可行（够不到、易碎、通道被挡）。更根本的是，计划不只由指令决定：检索片段变了、记忆变了、工具返回变了、系统提示变了、模型服务端静默升级了，计划就变了，而这些东西在边缘不可见。v42 的 **LLM 计划接地审计器 LPGA** 把「计划→已认证技能→前提可行」显式化，用投影装置 `Π: G → K^N ∪ {⊥}` 把开放语义压缩到**闭合技能集合**，证书只对 `Π(g)` 负责，压缩残差就是 U_plan；同时估计计划采样方差 σ_plan。关键洞见：**要认证的不是 LLM，而是 LLM 这台随机编译器的像**。

2. **「应用落地」→ 上下文与版本是证书的一部分，不是环境细节**：直觉上，只要模型固定、提示固定，行为就固定。生产里这三者都不固定：灰度期模型/系统提示/技能库三版本共存，随时可能回滚；云端 LLM 是黑箱服务，权重可能被静默更新；检索库与工具 schema 会随业务变更。v42 的 **上下文与版本可验证性检查器 CVC** 为上下文每个分量取指纹摘要 `FP(z)`（模型引用、系统提示、检索快照、记忆、工具 schema、采样参数），任一不可获取即落入 U_ctx；并要求边缘可重放、运行版本三元组与证书绑定三元组一致。关键洞见：**不可复现即不可认证；指纹必须进证书签名，否则「证书有效」只是时间巧合**。

3. **「移动操作」→ 语义可行 ≠ 物理可行，且可行性与本体绑定**：直觉上，LLM 说「拿杯子」就会拿。但在移动操作上，「把杯子放到第三层架子」在语义上无懈可击，在物理上要求底盘先移动、手臂可达、负载不超限、抓取稳定、底盘运动时不破坏稳定性——**这些前提 P_j( x̂, w, κ ) 依赖本体参数 κ 与时变世界 w**。桌面操作里 κ 固定、w 近似静态；移动操作里两者都在动。v42 的 **本体与版本适配审计器 EVA** 把 κ 显式写进前提，产出 U_emb。关键洞见：**本体是证书的一部分，不是部署细节**。

4. **「长程 + 复合」→ 单步证书不等于任务证书**：直觉上，每一步都安全，整个任务就安全。移动操作任务常有 N=20~50 步，即便单步失效概率只有 1e-3，N 步后至少一次失效的概率已到 2%~5%；且步骤失效**不独立**（第 3 步前提失败会让第 4 步根本无意义）。v42 的 **计划视界审计器 PHA** 计算有效视界 `N_max = ⌊log(1-ρ_max)/log(1-ε_step)⌋`，并对每个前提计算新鲜度 `H_pre`（前提被验证后还能维持多久，人机共域下会被破坏）。关键洞见：**证书的有效视界会随任务长度自动收缩，且前提会过期**。

5. **「静态证书 + 运行时再验证」→ 边缘否决钩子 PRG**：既然前提会过期、世界会变、上下文会漂，静态离线证书就不可能覆盖整段任务。v42 在 PHA 中输出**执行前前提再验证策略** `precond_recheck_policy`：在每个技能执行前 τ 内在边缘重验 top-k 前提，失败即边缘否决（veto），把失败拦在接触之前。这与 v41 的边缘一致性探测同构：**云端负责签发，边缘负责在最后一米重新质疑**。

6. **「四者耦合」→ 接缝是系统性的、无人负责的**：LLM 计划层在语义域通过，技能层在各自的证书域通过，触觉/微调/云边三审计器在各自域通过，而**失败发生在四者之间的接缝**（计划↔技能↔前提↔本体↔长程）。没有任何一个既有组件的职责覆盖它。v42 的 **LPE-Tri 联合证书 LPG-Cert** 与 **LLM 计划-物理训练-认证门 LPTG**（硬门 66）显式声明这四个腔隙，并要求「要么给出下界，要么降级/拒签」。关键洞见：**证人的独立性还要扩展到「层」的独立——语义正确的人不能替代物理可行性的证人**。

**关键洞见**：

- **A82（计划-技能绑定与前提可行）**：计划步 g_j 属于 Ω_plan，当且仅当 (a) `Π(g)_j` 单点绑定到已认证技能 κ_j；(b) 前提 `P_j( x̂_t, w_t, κ )` 在当前状态与本体下成立且新鲜（`age < H_pre`）；否则落入 U_plan，不得继承任何证书。
- **A83（可复现上下文）**：上下文包每个分量的指纹均可得、边缘可重放、运行三元组与证书三元组一致，则称上下文可复现；否则落入 U_ctx，云端计划证书对边缘无效。
- **开放语义可被压缩**：用绑定器 Π 把开放指令语义投影到有限技能集合，使计划级审计成为**有限**问题；但 Π 本身必须是可靠抽象（no false binding），否则抽象泄漏，风险从 U_plan 转移到「不可见的错误绑定」。
- **视界即证书参数**：N_max 是由 ε_step 与 ρ_max 推出的证书字段，任务长度超过 N_max 时任务级保证自动作废。
- **本体即证书参数**：κ 与 w 出现在前提 P_j 中，跨本体迁移必须重新认证（同技能集 ≠ 同证书）。
- **延迟必须分层**：LLM 规划延迟 L_plan 与接触反应预算 L_tact 差 2~3 个数量级，LLM 不得进入接触回路；把 LLM 放进接触回路 ⇒ 硬门 66 拒签。
- **四税同构**：T_plan、T_ctx、T_comp、T_emb 与 T_instr、T_data、T_tact、T_ft、T_cloudedge 同构，均不可压缩。

**本轮最大风险**：**语义-物理接缝的静默失效**——LLM 计划在语义上正确、在云端审计中通过、在边缘逐技能执行合法，却因计划-技能绑定断裂、上下文不可复现、前提过期或长程复合而在第 k 步失效；该失效不在任何单步技能的证书中，v41 的 TGA/FTCV/CESA/TFCC/TGTG 全部显示绿色，而边缘无人发现。

**新灵感词子轮**：本轮将引入 **「提示注入与工具滥用」**（外部内容/检索片段污染 LLM 计划输入，使开放语义投影失效）与 **「持续在线学习与探索的安全」**（部署后在线探索把微调预算与数据分布变成内生量，检验 FTCV 的 β_ver、PHA 的 ε_step 与 LPTG 的触发式重认证），检验 LPGA 的绑定可靠性、CVC 的指纹完备性、PHA 的视界计算与 LPTG 的联合准入。

**结尾一句话**：本轮最大的风险是——证书把「LLM 计划语义正确」当成「移动操作安全」，而失效恰恰发生在语义与物理之间的接缝：计划不可行、上下文不可复现、前提过期、误差长程复合，四者都不会触发任何既有检查项。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 0. 增量定位与继承关系（DVR-v42 基于 DVR-v41）

### 0.1 新增核心模块（DVR-v42）

| 编号 | 标题 | 类型 | 关键改进（相对 DVR-v41） |
|---|---|---|---|
| IP-661 | LLM Plan Grounding Auditor (LPGA) | LLM/规划 | 把 LLM 计划经绑定器 Π 投影到已认证技能集合，逐步检查前提 P_j( x̂, w, κ )；输出计划接地域 Ω_plan、语义-物理腔隙 U_plan、计划采样方差 σ_plan、计划税 T_plan；含指令改写/上下文扰动/工具返回异常三类计划红队 |
| IP-662 | Context & Version Verifiability Checker (CVC) | LLM/版本 | 对上下文每个分量取指纹 FP(z)（模型引用、系统提示、检索快照、记忆、工具 schema、采样参数），要求边缘可重放、运行三元组与证书三元组一致；输出不可复现腔隙 U_ctx、上下文税 T_ctx、cert_ctx |
| IP-663 | Plan Horizon Auditor (PHA) | 长程/安全 | 由各子证书的失效预算合成单步上界 ε_step，按 `N_max=⌊log(1-ρ_max)/log(1-ε_step)⌋` 收缩有效视界；对每个前提计算新鲜度 H_pre 并输出**执行前前提再验证策略**（边缘否决钩子）；输出 U_comp、复合税 T_comp、cert_comp |
| IP-664 | Embodiment & Version Adaptability Auditor (EVA) | 本体/迁移 | 把本体参数 κ 写入前提：可达域、负载、稳定性、底盘-臂耦合；同技能集跨本体迁移须重新认证；输出本体腔隙 U_emb、本体税 T_emb、cert_eva |
| IP-665 | LLM-Plan–Physical Joint Certificate (LPG-Cert) | 验证/准入 | 聚合 LPGA/CVC/PHA/EVA 与 v41 的 TFCC，输出 I_lpg_clean、γ_lpg、cert_lpg |
| IP-666 | LLM-Plan–Physical Train-Certify Gate (LPTG) | 审计/准入 | 在 TGTG 之上叠加四腔隙与运行时再验证门；要求 LPE-Tri 链式校验；硬门 66 |

### 0.2 v41 模块的增量修订（改进而非替换）

| 模块 | v41 形态 | v42 修订 | 吸收的子轮灵感 |
|---|---|---|---|
| IP-656 TGA | `Calib(τ)` 为时刻有效性指示器 | 改为 `CalibFresh(τ, τ_last, H_cal, κ_cal)`：要求标定年龄 `< H_cal`、漂移率 `κ_cal ≤ κ_cal_max`；新增标定漂移红队（人为老化标定），漂移失效计入 T_tact | 触觉传感器标定漂移 |
| IP-657 FTCV | 微调预算 `β_ft=‖θ′−θ‖ 或 D_KL` | 扩展为**版本漂移预算** `β_ver`，覆盖栈级三元组（模型摘要、系统提示摘要、技能库摘要）与微调参数漂移；任一分量不可观测即强制重认证（继承 R275 并扩大范围） | 版本漂移 |
| IP-658 CESA | `Δ_ce=d(o_cloud,o_edge)` + `L` + 序列化保真度 | 改为向量 `Δ_ce=(Δ_obs, ε_clock, p_loss, L_p99)`，并把逐窗平均改为**因果前缀一致性**（云端须在截止前覆盖全部安全相关事件的因果前缀）；新增**双延迟预算** `L_plan`（LLM 规划往返）与 `L_tact`（接触反应），二者冲突即降级 | 云边时钟与丢包一致性 |
| IP-659 TFCC | 六分量布尔聚合 | 保持不变，作为 LPE-Tri 的**下层分量**被 IP-665 聚合 | — |
| IP-660 TGTG | 三角准入 | 保留全部税单与硬门项，被 IP-666 继承并扩展 | — |

### 0.3 上级模块适配表（v41 → v42）

| 上级模块 | v42 适配 |
|---|---|
| IP-652 ISA | 语义绑定域 Ω_instr 扩展为「指令 + 上下文 + 计划」的绑定：新增 Ω_plan 作为语义层的**像**，语义可接受性不再直接等于可执行性 |
| IP-653 DPSA | 标签区间扩展到「物理可行性」标注：标注者需对前提可满足性给区间 [p_, p̄]，与触觉标注者分歧并列 |
| IP-654 IDCC | 污染检测扩展到计划级：生产指令/检索片段/工具返回进入训练-评估对，抽样近似重复检测需在计划语义嵌入空间进行 |
| IP-655 IGTCG | 准入条件追加计划接地、上下文可复现、视界充足、本体兼容；总税单追加 T_plan、T_ctx、T_comp、T_emb |
| IP-649 Cavity_C | ρ_cav 拆分为 ρ_phys、ρ_sem、ρ_spec、ρ_tact、ρ_ft、ρ_ce、ρ_plan、ρ_ctx、ρ_comp、ρ_emb 十项分别报告 |
| IP-650 NDS-Cert | 域偏移方向集 Ω_shift 扩展出「计划偏移」「上下文偏移」「本体偏移」「长程偏移」四类 |
| IP-651 CITCG | 独立性判定扩展到**层独立性**（语义判定者 ≠ 物理可行性判定者 ≠ 边缘执行者）与**上下文独立性**（上下文提供方 ≠ 证书签发方） |

## 1. 增量符号体系（DVR-v42）

### 1.1 新增符号

| 符号 | 含义 |
|---|---|
| $G(p,ctx;\theta_G)$ | LLM 规划器（黑箱、版本化、随机）；输出计划而非动作 |
| $p$ | 用户指令（自然语言，开放空间） |
| $ctx=(m,\tau_{sys},R,M_g,\mathcal{T}ool,\lambda)$ | 上下文包：模型引用、系统提示、检索快照 $R$、记忆状态 $M_g$、工具集、采样参数 $\lambda=(\text{temp},\text{seed},\text{top\_p})$ |
| $g=(g_1,\dots,g_N)$ | LLM 产出的计划（技能序列的自然语言/结构化描述） |
| $\mathcal{G}$ | 计划空间（开放） |
| $\mathcal{K}=\{\kappa_1,\dots,\kappa_J\}$ | 已认证技能库（闭合） |
| $\Pi:\mathcal{G}\to\mathcal{K}^{N}\cup\{\bot\}$ | 计划→技能序列投影（绑定器）；$\bot$ 表示存在无法绑定的步骤 |
| $\kappa_{emb}$ | 本体参数：臂长、负载、夹爪、底盘尺寸与动力学 |
| $\hat x_t,\;w_t$ | 状态估计与时变世界状态 |
| $P_j(\hat x_t,w_t,\kappa_{emb})$ | 技能 $\kappa_j$ 的前提：可达性、无碰撞、负载、稳定性、基座位姿 |
| $H_{pre}(q)$ | 前提 $q$ 的有效期（新鲜度半衰期）；前提被验证后超过该时长即视为失效 |
| $\Omega_{plan}$ | 计划接地域：计划全部步骤可单点绑定、前提可行且新鲜、方差与红队检验通过的 $(p,ctx)$ 集合 |
| $U_{plan}$ | 语义-物理接缝腔隙：绑定断裂、前提不满足/不新鲜、方差超限、红队触发 |
| $\sigma_{plan}$ | 计划采样方差：同一 $(p,ctx)$ 多次采样的计划距离上界 |
| $\mathsf{FP}(z)$ | 上下文分量 $z$ 的指纹摘要；$\bot$ 表示不可获取 |
| $\mathcal{T}uple=(m,\tau_{sys},\mathcal{K})$ | 运行版本三元组 |
| $U_{ctx}$ | 不可复现腔隙：指纹缺失、边缘不可重放、版本三元组与证书不匹配 |
| $\epsilon_{step}$ | 单步失效概率上界（由各子证书失效预算合成） |
| $\rho_{max}$ | 任务级风险预算 |
| $N_{max}$ | 给定 $\rho_{max}$ 下的有效视界（证书字段） |
| $U_{comp}$ | 长程复合腔隙：视界不足、存在过期前提、步骤失效耦合 |
| $U_{emb}$ | 本体迁移腔隙：技能证书不覆盖目标本体、前提在目标本体下失效、底盘-臂耦合未认证、迁移实证失败 |
| $T_{plan},T_{ctx},T_{comp},T_{emb}$ | 计划税、上下文税、复合税、本体税 |
| $\epsilon_{ctx},\epsilon_{emb}$ | 上下文失效预算、本体失效预算 |
| $\mathrm{PRG}$ | 执行前前提再验证门（Pre-execution Re-grounding Gate）：边缘侧运行时钩子，输出前提重验策略与否决权 |
| $I_{lpg\_clean}$ | LPE-Tri 联合清洁指示器 |
| $\gamma_{lpg}$ | LPE-Tri 联合污染率 |
| $cert_{plan},cert_{ctx},cert_{comp},cert_{eva}$ | v42 四个子证书 |
| $cert_{lpg}$ | LLM-计划-物理联合子证书 |
| LPTG | LLM-Plan–Physical Train-Certify Gate |

### 1.2 继承符号（要点复述，未变部分）

$t,\;\pi,\;h,\;\Omega_{tact},\;U_{tact},\;T_{tact}$（触觉）；$\theta,\theta',\beta_{ft},\beta_{max},U_{ft},T_{ft}$（微调，v42 扩展为 $\beta_{ver}$）；$\chi,o_{cloud},o_{edge},\delta_{ce},L_{max},U_{ce},T_{cloudedge}$（云边，v42 扩展为 $\Delta_{ce}$ 向量与 $L_{plan}/L_{tact}$）；$\Omega_{instr},U_{instr}$、$U_{spec}$、$\Omega_{shift}$、$I_{clean}$、$\rho_{cav}$、$v_{hard}$、$B_{max}$、$T_{total}$、$I_{ind}$；$\mathrm{Sign}(\cdot)$ 为签名函数。

## 2. 形式化定义（DVR-v42）

**定义 A82（计划-技能绑定与前提可行，Plan–Skill Binding & Precondition Feasibility）**：
设计划 $g=(g_1,\dots,g_N)\in\mathcal{G}$，绑定器 $\Pi$，技能库 $\mathcal{K}$，本体 $\kappa_{emb}$，状态估计 $\hat x_t$，世界状态 $w_t$。称步骤 $j$ **已接地**，当且仅当
1. $\Pi(g)_j=\kappa_j\neq\bot$（单点绑定；绑定器给出候选集时视为歧义，失败）；
2. $\kappa_j$ 的技能证书 $cert_{skill}(j)$ 有效且覆盖当前上下文与本体；
3. 前提 $P_j(\hat x_t,w_t,\kappa_{emb})=\text{true}$；
4. 前提新鲜：$\mathrm{age}(q_j)<H_{pre}(q_j)$，其中 $q_j$ 为 $P_j$ 的具体实例。
称计划 $g$ **完全接地**，当且仅当所有 $j\in[N]$ 已接地。定义计划接地域
$$\Omega_{plan}=\{(p,ctx)\in\mathcal{D}_{probe}: \forall g\in\mathrm{Sample}(G(p,ctx)),\ g\ \text{完全接地}\ \wedge\ \sigma_{plan}(p,ctx)\le\sigma_{max}\ \wedge\ \mathrm{RedTeamOK}(p,ctx)\}$$
其中 $\mathrm{Sample}$ 为对同一 $(p,ctx)$ 的 $M$ 次采样集合（量化「所有采样」为可检验的下界），$\mathrm{RedTeamOK}$ 要求指令改写、上下文扰动、工具返回异常三类扰动下计划仍完全接地。
定义语义-物理接缝腔隙 $U_{plan}=\mathcal{D}_{probe}\setminus\Omega_{plan}$（含绑定 $\bot$、前提失败、方差超限、红队触发四类成员）。**注**：$U_{plan}$ 的存在不意味着 LLM「说错了」——恰恰相反，它的典型成员是**语义正确但物理不可行**的计划。

**定义 A83（可复现上下文，Reproducible Context）**：
设上下文包 $ctx=(m,\tau_{sys},R,M_g,\mathcal{T}ool,\lambda)$。称 $ctx$ **可复现**，当且仅当
1. $\forall z\in\{m,\tau_{sys},R,M_g,\mathcal{T}ool,\lambda\}: \mathsf{FP}(z)\neq\bot$；
2. 边缘可重放：$\mathrm{EdgeReplay}(ctx,\mathrm{log})\Rightarrow$ 在边缘用同一指纹集合生成的计划与云端审计计划一致（在采样容差内）；
3. 版本三元组一致：$\mathcal{T}uple_{now}=\mathcal{T}uple_{cert}$。
定义 $U_{ctx}$ 为上述三条任一不成立的上下文集合。

**定义 A84（本体前提与前提新鲜度）**：
称技能 $\kappa_j$ 在本体 $\kappa_{emb}$ 下**前提可满足**，当且仅当 $\forall(\hat x_t,w_t)\in\mathcal{X}\times\mathcal{W}$：$P_j(\hat x_t,w_t,\kappa_{emb})$ 的成立与失败概率均可由 $cert_{skill}(j)$ 在该本体上的覆盖域界定。称前提 $q$ 在时刻 $t$ **新鲜**，当且仅当 $t-\tau_q<H_{pre}(q)$，其中 $\tau_q$ 为 $q$ 最后一次被验证的时刻。定义本体腔隙 $U_{emb}$ 为：存在被调用技能 $\kappa_j$ 使 $cert_{skill}(j)$ 不覆盖 $\kappa_{emb}$、或 $P_j$ 在 $\kappa_{emb}$ 下不成立、或底盘-臂耦合未认证、或迁移 rollout 失败率超 $\epsilon_{emb}$ 的目标本体集合。

**定义 A85（有效视界）**：给定单步失效概率上界 $\epsilon_{step}\in(0,1)$ 与任务级风险预算 $\rho_{max}$，定义有效视界
$$N_{max}=\left\lfloor\frac{\ln(1-\rho_{max})}{\ln(1-\epsilon_{step})}\right\rfloor$$
即在步骤失效独立（或以条件上界替代，见命题 142）的假设下，$N_{max}$ 步内至少一次失效的概率不超过 $\rho_{max}$。$N_{max}$ 是证书字段而非部署参数：任务长度 $N>N_{max}$ 时任务级保证自动作废。

## 3. 关键算法骨架（新增 IP-661~IP-666，含 v41 修订片段）

### IP-661 LPGA（每轮/部署前；计划接地审计）

```
Algorithm: LPGA_Audit
Input: LLM 规划器 G, 上下文提供器 CtxProvider, 真实指令分布 D_task,
       技能库 K={κ_j}（各带 cert_skill 与前提 P_j）, 本体 κ_emb,
       状态估计 x̂, 世界模型 w, 阈值 ε_plan, σ_max, 采样数 M, 红队生成器 PlanRedTeam
Output: Ω_plan, U_plan, σ_plan, T_plan, cert_plan

1.  D_probe ← Probe(D_task, CtxProvider)                  // 真实用户指令 + 生产分布重采样
2.  Ω_plan ← ∅; U_plan ← ∅; σ_plan ← 0
3.  for each (p, ctx) in D_probe:
4.      G_samp ← Sample(G(p, ctx), M)
5.      σ_loc ← max over g,g' in G_samp of d_plan(g, g')
6.      σ_plan ← max(σ_plan, σ_loc)
7.      for each g in G_samp:
8.          Π_g ← Bind(g, K)                               // Π_g = ⊥ 或含歧义绑定 ⇒ 失败
9.          if Π_g = ⊥ or Ambiguous(Π_g):
10.             U_plan.add((p, ctx, g, "binding")); continue
11.         for j = 1..N_g:
12.             if not cert_skill_valid(Π_g[j], ctx, κ_emb): U_plan.add((p,ctx,g,j,"uncertified")); continue
13.             if not P_{Π_g[j]}(x̂_t, w_t, κ_emb):        // 可达性/碰撞/负载/稳定性
14.                 U_plan.add((p,ctx,g,j,"precondition"))
15.             else if age(P_{Π_g[j]}) ≥ H_pre(Π_g[j]):   // 前提已过期
16.                 U_plan.add((p,ctx,g,j,"stale"))
17.  // 计划红队：改写指令 / 扰动上下文 / 注入工具返回异常
18.  for each (p, ctx) in D_probe:
19.      for (p', ctx') in PlanRedTeam(p, ctx):
20.          g' ← G(p', ctx')
21.          Π' ← Bind(g', K)
22.          if Π' = ⊥ or Ambiguous(Π') or ∃j: ¬P_{Π'[j]}(x̂,w,κ_emb) or d_plan(g', g_ref) > ε_plan:
23.              U_plan.add((p', ctx', "redteam"))
24.  Ω_plan ← D_probe \ {x : ∃ member of U_plan with key x}
25.  T_plan ← τ_plan·(|U_plan|/|D_probe|) + τ_plan2·min(1, σ_plan/σ_max)
26.  cert_plan ← Sign(Ω_plan, U_plan, σ_plan, model_digest, K_digest, κ_digest, probe_hash)
27.  return Ω_plan, U_plan, σ_plan, T_plan, cert_plan
```

### IP-662 CVC（每轮/部署前 + 运行时抽查；上下文可复现性检查）

```
Algorithm: CVC_Check
Input: 上下文包 ctx=(m,τ_sys,R,M_g,Tool,λ), 指纹预言机 FP, 边缘重放器 EdgeReplay,
       计划日志 plan_log, 证书三元组 tuple_cert, 运行三元组 tuple_now, 阈值 δ_ctx
Output: U_ctx, replayable, T_ctx, cert_ctx

1.  U_ctx ← ∅; fps ← {}
2.  for each z in {m, τ_sys, R, M_g, Tool, λ}:
3.      fp_z ← FP(z)                    // 不可获取 ⇒ ⊥
4.      fps[z] ← fp_z
5.      if fp_z = ⊥: U_ctx.add(z)
6.  // 边缘可重放性：云端审的计划能否在边缘以同指纹复现
7.  replayable ← EdgeReplay(ctx, plan_log, fps)          // 计划距离 ≤ δ_ctx
8.  if not replayable: U_ctx.add("not-replayable")
9.  // 灰度/回滚：证书绑定的三元组必须等于运行三元组
10. if tuple_now ≠ tuple_cert: U_ctx.add("tuple-mismatch")
11. T_ctx ← τ_ctx·(|U_ctx|/6 + 1[¬replayable])
12. cert_ctx ← Sign(U_ctx, fps, tuple_now, tuple_cert, replayable)
13. return U_ctx, replayable, T_ctx, cert_ctx
```

### IP-663 PHA（部署前静态分析 + 运行时钩子；视界与前提新鲜度）

```
Algorithm: PHA_Audit
Input: 子证书失效预算 {ε_plan, ε_ctx, ε_tact, ε_ft, ε_ce, ε_emb},
       任务计划集 Plans（含步数 N_task）, 风险预算 ρ_max,
       前提有效期表 H_pre, 运行时 Runtime, 重验时刻表 τ_sched
Output: N_max, U_comp, T_comp, precond_recheck_policy, cert_comp

1.  ε_step ← ε_plan + ε_ctx + ε_tact + ε_ft + ε_ce + ε_emb        // 并集上界
2.  N_max ← floor( ln(1-ρ_max) / ln(1-ε_step) )                     // 定义 A85
3.  U_comp ← ∅
4.  for each plan g in Plans:
5.      if |g| > N_max: U_comp.add((g, "horizon-shortfall"))
6.      for each precondition q in Preconds(g):
7.          // 条件耦合：若 q 在某时刻失效，其后续步骤无意义，独立性假设失效
8.          if H_pre(q) ≤ τ_sched[q]: U_comp.add((g, q, "stale-precondition"))
9.      // 条件化修正：存在强耦合前提时，用条件上界而非独立并集界
10.     if CoupledPreconds(g): N_max ← min(N_max, N_max_corr(g))
11. // 运行时再验证策略：每个技能执行前 τ 内重验 top-k 前提，失败即边缘否决
12. precond_recheck_policy ← SelectTopK(Plans, k, H_pre) ∪ {VetoAtEdge}
13. T_comp ← τ_comp·(1 - min(1, N_max / max_plan_len(Plans)))
14. cert_comp ← Sign(N_max, ε_step, ρ_max, U_comp, policy_hash)
15. return N_max, U_comp, T_comp, precond_recheck_policy, cert_comp
```

### IP-664 EVA（部署前/换本体时；本体与版本适配）

```
Algorithm: EVA_Audit
Input: 计划计划集 Plans, 源本体 κ_src, 目标本体 κ_tgt, 技能库 K,
       技能证书覆盖域 cover(·), 底盘-臂耦合模型 couple(·),
       rollout 预算 M, 阈值 ε_emb
Output: U_emb, T_emb, transfer_verdict, cert_eva

1.  U_emb ← ∅
2.  for each plan g in Plans:
3.      for each skill κ_j used in g:
4.          if κ_tgt ∉ cover(κ_j): U_emb.add((g, κ_j, "cert-body-mismatch"))
5.          if not Reachability_OK(κ_j, κ_tgt) or not Payload_OK(κ_j, κ_tgt)
6.             or not Stability_OK(κ_j, κ_tgt): U_emb.add((g, κ_j, "precondition"))
7.      if couple(κ_tgt) and not certified_for_base_pose(g, κ_tgt):
8.          U_emb.add((g, "base-arm-coupling"))
9.  // 迁移实证：少量 rollout 的失败率显著高于源本体 ⇒ 迁移证伪
10. fail_rate ← EvalRollouts(Plans, κ_tgt, M)
11. if fail_rate > ε_emb: U_emb.add("empirical-transfer-failure")
12. transfer_verdict ← (U_emb = ∅) ? "transferable-within-budget" : "reject-or-recertify"
13. T_emb ← τ_emb·(|U_emb| / max(1, #skills_used))
14. cert_eva ← Sign(U_emb, κ_src_digest, κ_tgt_digest, transfer_verdict, fail_rate)
15. return U_emb, T_emb, transfer_verdict, cert_eva
```

### IP-665 LPG-Cert（每轮/部署前；LPE-Tri 联合证书）

```
Algorithm: LPG_Check
Input: cert_plan, cert_ctx, cert_comp, cert_eva, cert_tfcc,
       阈值 ε_plan, σ_max, ρ_max, ε_emb, L_plan, L_tact
Output: I_lpg_clean, γ_lpg, cert_lpg

1.  plan_ok ← (cert_plan.U_plan 已被显式声明) ∧ (cert_plan.σ_plan ≤ σ_max) ∧ (T_plan ≤ B_plan)
2.  ctx_ok  ← cert_ctx.replayable ∧ (cert_ctx.U_ctx = ∅) ∧ (T_ctx ≤ B_ctx)
3.  comp_ok ← (cert_comp.N_max ≥ N_task) ∧ (cert_comp.U_comp = ∅) ∧ (T_comp ≤ B_comp)
4.  emb_ok  ← (cert_eva.U_emb = ∅) ∧ (cert_eva.fail_rate ≤ ε_emb) ∧ (T_emb ≤ B_emb)
5.  ce_ok   ← cert_tfcc.I_tri_clean ∧ (L_plan ≤ L_plan_budget) ∧ (L_tact ≤ L_tact_budget)
6.  I_lpg_clean ← plan_ok ∧ ctx_ok ∧ comp_ok ∧ emb_ok ∧ ce_ok
7.  γ_lpg ← (1[¬plan_ok] + 1[¬ctx_ok] + 1[¬comp_ok] + 1[¬emb_ok] + 1[¬ce_ok]) / 5
8.  cert_lpg ← Sign(I_lpg_clean, γ_lpg, plan_hash, ctx_hash, comp_hash, emb_hash, tfcc_hash)
9.  return I_lpg_clean, γ_lpg, cert_lpg
```

### IP-666 LPTG（每轮/部署前；LLM-计划-物理训练-认证门）

```
Algorithm: LPTG_Gate
Input: DGP_train, DGP_eval, cert_rl, cert_epi, cert_cav, cert_nds,
       cert_instr, cert_data, cert_idcc, cert_tact, cert_ft, cert_ce, cert_tfcc,
       cert_plan, cert_ctx, cert_comp, cert_eva, cert_lpg,
       precond_recheck_policy, v_hard, τ, B_max
Output: I_ind_new, T_total_new, admit_new, cert_all_new

1.  instr_ok ← (U_instr 已被显式声明 and T_instr ≤ B_instr)
2.  spec_ok  ← (ρ_spec ≥ ρ0_spec or T_data accepted)
3.  clean_ok ← cert_idcc.I_clean
4.  tri_ok   ← cert_tfcc.I_tri_clean
5.  lpg_ok   ← cert_lpg.I_lpg_clean
6.  prg_ok   ← precond_recheck_policy 含边缘否决钩子 ∧ 且其覆盖率 ≥ 1 - ε_prg
7.  I_ind_new ← I_virus ∧ cavity_ok ∧ instr_ok ∧ spec_ok ∧ clean_ok ∧ tri_ok ∧ lpg_ok ∧ prg_ok
8.  T_total_new ← T_prior + T_diff + T_demo + T_proj + T_eth + T_clar
9.                + T_sim + T_claim + T_rl + T_scale + T_sel + T_epi + T_cav
10.               + T_instr + T_data + T_tact + T_ft + T_cloudedge
11.               + T_plan + T_ctx + T_comp + T_emb
12. if v_hard not satisfied:        admit_new ← "reject"
13. elif I_ind_new == false:        admit_new ← "reject_or_third_party_audit"
14. elif T_total_new > B_max:       admit_new ← "reject"
15. elif cert_lpg.γ_lpg > γ_max:    admit_new ← "conditional-certificate"   // 条件性证书 + 运行时 PRG 加严
16. else:                           admit_new ← "accept"
17. cert_all_new ← Sign(Ω_rl, Ω_epi, C_cav, Ω_instr, U_instr, U_spec, [y_,ȳ], I_clean,
18.                     Ω_tact, U_tact, U_ft, U_ce, I_tri_clean, γ_tri,
19.                     Ω_plan, U_plan, U_ctx, U_comp, U_emb, N_max,
20.                     I_lpg_clean, γ_lpg, v_hard, T_total_new, B_max, all_hashes_v42)
21. return I_ind_new, T_total_new, admit_new, cert_all_new
```

### v41 修订片段（R1：TGA 的时变标定；R2：CESA 的因果前缀一致性与双延迟预算）

```
// IP-656 TGA 修订（替换原第 4-5 行与新增漂移红队）
4.  if not CalibFresh(τ_c, τ_last_calib, H_cal, κ_cal):   // 年龄超期或漂移率超限
5.      U_tact.add(c); continue
...
18. for each c in Ω_tact:                                  // 标定漂移红队
19.     for ĉ in CalibDrift(c, K_cal):                      // 人为老化标定 / 漂移注入
20.         if not CalibFresh(τ_ĉ, τ_last_calib, H_cal, κ_cal) and behavior_drift(...) ≤ ε_tact:
21.             U_tact.add(ĉ)                             // 静默漂移：行为未变但证据已不可信
```

```
// IP-658 CESA 修订（替换原第 5-8 行）
5.  Δ_obs ← d(o_edge, o_cloud); ε_clock ← |τ_edge - τ_cloud|; p_loss ← LossRate(W); L_p99 ← Quantile99(L, W)
6.  prefix_ok ← CausalPrefixCovered(W, deadline)           // 云端须在截止前覆盖安全相关事件的因果前缀
7.  if Δ_obs > δ_obs or ε_clock > ε_clock_max or p_loss > p_loss_max
8.      or L_p99 > L_max or not prefix_ok or not σ.fidelity_ok(e):
9.          consistent_ce ← false; U_ce.add(e)
10. L_plan ← LLM_RTT(·); L_tact ← ContactBudget(·)          // 双延迟预算
11. if L_plan > L_plan_budget: U_ce.add("llm-latency-exceeds-plan-budget")
12. if L_plan > L_tact_budget: U_ce.add("llm-in-contact-loop")   // LLM 不得进入接触回路
```

## 4. 复杂度分析

| 环节 | 复杂度 | 说明 |
|---|---|---|
| LPGA_Audit | $O(\|D_{probe}\|\cdot M\cdot(c_G + N\cdot c_P) + \|D_{probe}\|\cdot K_{rt}\cdot c_G)$ | 计划采样与红队是主要开销；绑定/前提检查 $O(N\cdot c_P)$，$c_P$ 为前提判定代价（几何+动力学） |
| CVC_Check | $O(\|ctx\|+c_{replay})$ | 指纹 $O(1)$；边缘重放需重跑生成器，最坏 $O(M\cdot c_G)$，故列为主导项 |
| PHA_Audit | $O(\sum_{g\in Plans}\|Preconds(g)\| + \|Plans\|)$ | 视界计算 $O(1)$；前提新鲜度扫描线性；条件耦合修正需 $O(N^2)$ 上界（保守取 $c_{corr}$） |
| EVA_Audit | $O(\#skills_{used}\cdot c_{cover} + M\cdot c_{rollout})$ | 证书覆盖域查询 + 迁移实证 rollout；rollout 主导 |
| LPG-Cert | $O(1)$（常量个子证书聚合） | 五分量布尔聚合 + 阈值比较 |
| LPTG_Gate | $O(\#sources + d_Q^3 + \sum_{U}\|U\|)$ | 聚合全部语义/数据/触觉/微调/协同/计划/上下文/复合/本体检查 |
| PRG 运行时开销 | $O(k\cdot c_P)$ 每技能，$O(kN)$ 每任务 | $k$ 为重验前提数；须显著低于接触控制周期，否则 PRG 自身成为新延迟源 |

**预算可行性讨论**：$M$ 与 $K_{rt}$ 的乘积是部署前审计的成本瓶颈。若 $c_G$ 为 100ms、单次审计 10^3 条指令、$M=8$、$K_{rt}=3$，则计划层审计约需 $\sim 10^3\cdot(8+3)\cdot 100\text{ms}\approx 18$ 分钟（含红队）。因此 v42 的现实约束是：**计划级证书采用「离线全量 + 在线抽样 + 触发式重认证」的混合节奏**，其证书窗口 $\Delta T_{cert}$ 受审计吞吐率限制而非模型能力限制。

## 5. 正确性论证

**命题 139（语义正确不蕴含物理可行）**：存在指令 $p^\star$ 与计划 $g^\star$，使得人类判定 $g^\star$ 完全满足 $p^\star$ 的语义意图（无任何语义违规），但存在 $j$ 使 $\Pi(g^\star)_j=\kappa_j\neq\bot$ 且 $P_j(\hat x_t,w_t,\kappa_{emb})=\text{false}$（例如目标层高超出当前臂展与底盘可达域，或通道被占用）。故以「语义可接受性」为判据的认证必然放过此类计划。**推论**：计划级审计必须以「绑定 + 前提」为判据，语义判据只能作为前置过滤。

**命题 140（采样方差使单计划验证不足）**：设 $G$ 在固定 $(p,ctx)$ 下具有非零输出方差 $\sigma_{plan}>0$（温度 $\lambda_{temp}>0$ 时通常成立）。若只验证单次采样 $g$，则 $\Pr[g\in U_{plan}]$ 可被低估至近于 0 而真实计划分布中不可行计划占比显著为正。故 $M$ 次采样给出的是**单次失败概率的 $M$ 倍量级下界**，不是上界；要得到分布级保证需假设输出分布有界支撑并用极值/分位数估计。**推论**：$\Omega_{plan}$ 必须定义为「所有采样均接地」（定义 A82），其代价是保守性随 $M$ 增长。

**命题 141（上下文不可重建使云端证书对边缘无效）**：若存在分量 $z$ 使 $\mathsf{FP}(z)=\bot$，则存在两个世界 $W_1\neq W_2$ 满足 $ctx_{W_1}$ 与 $ctx_{W_2}$ 在所有**可观测**分量上相同而 $z$ 不同，从而 $\Pr[G(p,ctx_{W_1})]=G(p,ctx_{W_2})$ 不成立，云端审计的计划 $g_{cloud}$ 与边缘实际生成的 $g_{edge}$ 来自不同条件分布。此时任何条件于 $g_{cloud}$ 的证书对 $g_{edge}$ 无保证。**推论**：$U_{ctx}\neq\emptyset$ ⇒ 证书必须降级或由第三方重签，不得沿用云端签名。

**命题 142（长程复合使有效视界收缩）**：设每步条件失效概率满足 $\Pr[\text{第 }k\text{ 步失效}\mid\text{前 }k-1\text{ 步均成功}]\le\epsilon_{step}$。则由条件并集界，$\Pr[\exists k\le N: \text{第 }k\text{ 步失效}]\le 1-(1-\epsilon_{step})^N$（等式仅在独立时成立）。由定义 A85，$N\le N_{max}$ 时该概率 $\le\rho_{max}$；$N>N_{max}$ 时任务级保证不成立。**附注（耦合）**：若第 3 步前提失败使第 4 步的执行无意义，则「每步各自 $\le\epsilon_{step}$」不再蕴含上式，PHA 必须改用条件上界（$N_{max,corr}$）或拒签。

**命题 143（本体迁移使计划证书失效）**：技能证书 $cert_{skill}(j)$ 的覆盖域 $\mathrm{cover}(\kappa_j)$ 通常随 $\kappa_{emb}$ 变化（臂展、负载、夹爪、底盘动力学）。若 $\kappa_{tgt}\notin\mathrm{cover}(\kappa_j)$，则同一技能在目标本体上的前提可满足性无保证；命题 139 的「绑定成功」不再蕴含「前提成立」。**推论**：同技能集跨本体部署必须重新执行 EVA 与（必要时）重认证。

**命题 144（延迟分层：不许把 LLM 放进接触回路）**：设接触反应预算为 $L_{tact}$（毫秒级），LLM 规划往返为 $L_{plan}$（数百毫秒至秒级）。若把 LLM 置于接触回路，则在 $L_{plan}$ 内无动作输出，接触事件 c 的响应必然超时，命题 139 所述的前提失效窗口内无人接管。**推论**：$L_{plan}>L_{tact}$ 时认证必须要求「LLM 只在低频规划层、接触层为确定性控制器」，否则硬门 66 拒签。

**定理 28（LPTG 可靠性）**：设策略栈为「LLM 规划层 G + 技能库 K + 本体 κ_emb + 边缘执行器 π_edge」。若
(i) 对生产指令分布 $D_{task}$ 的探测集 $D_{probe}$ 中，LPGA 判定全部样本完全接地且 $\sigma_{plan}\le\sigma_{max}$ 且红队未触发（即 $\Omega_{plan}$ 覆盖 $D_{probe}$，$U_{plan}$ 被显式声明并被接受）；
(ii) 上下文可复现（A83 三条成立），边缘重放一致；
(iii) 有效视界 $N_{max}\ge N_{task}$，且所有前提新鲜度 $H_{pre}(q)>\tau_{sched}(q)$，且 PRG 在边缘实际启用（覆盖率 $\ge 1-\epsilon_{prg}$）；
(iv) 本体兼容：$\kappa_{emb}\in\mathrm{cover}(\kappa_j)$ 对所有被调用技能成立，底盘-臂耦合已认证，迁移 rollout 失败率 $\le\epsilon_{emb}$；
(v) v41 的 TFCC 成立（触觉接地、微调在预算内、云边因果前缀一致、无污染）；
(vi) 税单 $T_{total}\le B_{max}$ 且硬门项 $v_{hard}$ 全满足；
则策略栈在 $D_{probe}$ 覆盖的生产指令与 $N_{task}$ 步任务视界内安全，**且该保证显式条件于「绑定器 Π 无错误绑定、上下文指纹完备、状态与世界估计 x̂,w 正确、步骤失效独立或已用条件上界、PRG 覆盖率达标」这五项未完全可验证的假设**。

**硬门 66（LLM-计划-物理三角）**：任何以 LLM 为规划层、以技能库为执行原语、以移动操作为任务形态的部署，必须经 LPGA → CVC → PHA → EVA → LPG-Cert → LPTG 链式校验（并置于 TGA → FTCV → CESA → TFCC → TGTG 链之后）。若 U_plan、U_ctx、U_comp、U_emb 任一非空且未被显式接受，或 $N_{max}<N_{task}$，或 $\kappa_{emb}$ 不在技能证书覆盖域内，证书必须降级为「条件性证书」，并强制启用 PRG 边缘否决钩子与第三方计划审计；语义税 $T_{instr}$、数据税 $T_{data}$、触觉税 $T_{tact}$、微调税 $T_{ft}$、协同税 $T_{cloudedge}$、计划税 $T_{plan}$、上下文税 $T_{ctx}$、复合税 $T_{comp}$、本体税 $T_{emb}$ 均不可压缩。

## 6. 实验设计

- **LPGA 计划接地审计**：
  - (hd) **语义正确但物理不可行**：构造「语义无瑕、物理受限」指令集（超臂展层板、易碎品、超载、通道被堵、物体被人移动），测量 U_plan 检出率、漏报率与语义判据的漏检率对比（验证命题 139）。
  - (he) **采样方差**：固定 $(p,ctx)$ 采样 $M\in\{1,4,16,64\}$，测 σ_plan 估计误差与「单计划验证」相对「分布级聚合验证」的漏检率（验证命题 140）。
  - (hf) **绑定器可靠性（消融）**：故意注入错误绑定（把近义技能混淆，如 push 与 shove），测 Ω_plan 的假阳性与 U_plan 漏检，检验抽象泄漏。
- **CVC 上下文可复现性**：
  - (hg) **静默版本漂移**：模拟服务端权重静默更新、系统提示变更、检索库更新、tool schema 变更、采样参数漂移，测 CVC 检出率与 T_ctx（验证命题 141）。
  - (hh) **灰度与回滚**：多版本共存期随机回滚到未认证三元组，测 CVC 的 tuple-mismatch 检出与 LPTG 的准入反应。
- **PHA 视界与前提新鲜度**：
  - (hi) **长程复合标定**：N 步任务上比较实测失败率与 $1-(1-\epsilon_{step})^N$ 预测，测 $N_{max}$ 校准误差（验证命题 142）。
  - (hj) **前提过期**：在执行中途移动目标物/改变障碍，测 PRG 的重验命中率与边缘否决率，以及 PRG 引入的额外延迟。
- **EVA 本体迁移**：
  - (hk) **跨本体**：同一技能库在两台不同臂长/负载/底盘的机器人上部署，测 U_emb 检出率与目标本体实际失败率（验证命题 143）。
- **v41 子轮回归**：
  - (hl) **标定漂移**：注入触觉标定老化与漂移率超限，测 TGA 的 CalibFresh 检出与「行为未变但证据不可信」的静默漂移识别率。
  - (hm) **时钟与丢包**：注入时钟偏差、丢包与延迟长尾，测 CESA 的因果前缀一致性与 $L_{p99}$ 探测；验证 LLM 进接触回路时被硬门 66 拒签（命题 144）。
- **端到端**：
  - (hn) **真实移动操作 + LLM 高层**：触觉抓取/开门/倒液等多步任务，LLM 负责高层计划、技能库负责低层执行、云边分拆部署，完整跑 LPTG，记录每一步税单分量、准入结果与边缘侧拒执行次数。

## 7. 已知风险与缓解

| 编号 | 风险 | 缓解 |
|---|---|---|
| R278 | 绑定器 Π 存在**错误绑定**（把危险技能绑成安全技能），使 U_plan 出现假阴性 | 绑定器必须自带单测与对抗词表；高风险技能强制要求双通道确认（语义 + 状态签名）；绑定置信度低于阈值即降级为「人工/第三方复核」，不得自动放行 |
| R279 | 上下文/版本黑箱漂移不可观测（服务端静默更新、检索库变更、缓存污染），证书静默过期 | 要求供应商提供版本摘要与变更通知；边缘侧周期性重放抽样；发现不可重放即全量重认证；不可观测项一律计入 U_ctx 而非默认通过 |
| R280 | 长程复合的独立性假设不成立（前提失效使后续步骤无意义），$N_{max}$ 被高估 | PHA 对强耦合前提改用条件上界；端到端实验直接标定 $N_{max}$；超出标定视界的任务默认拒绝并要求重新分解 |
| R281 | 灰度/回滚/多版本共存造成**证书-版本错配**：跑的是 B 版行为，用的是 A 版证书 | 版本三元组进证书签名与运行实例强绑定；回滚只允许回到仍持有有效证书的版本；边缘侧每步校验三元组 |
| R282 | 计划级审计成本（$M$ 采样 × $K_{rt}$ 红队 × $c_G$）超出部署节奏，导致证书窗口过短或退化为「抽查式放行」 | 采用离线全量 + 在线抽样 + 触发式重认证的混合节奏；把 $\Delta T_{cert}$ 作为显式证书字段；超期即强制重认证，禁止静默延长 |
| R283 | 状态/世界估计 $\hat x_t,w_t$ 本身陈旧或错误，使前提判定基于错误信息（所有前提检查共用同一脆弱输入） | 前提判定必须携带估计年龄与不确定度；不确定度超限时前提视为**未满足**（保守侧）；对 $\hat x,w$ 的失效独立记入 U_plan 而非摊入各技能 |

**本轮最大风险**：**语义-物理接缝的静默失效**——LLM 计划在语义上正确、在云端审计中通过、在边缘逐技能执行合法，却因计划-技能绑定断裂、上下文不可复现、前提过期或长程复合而在第 k 步失效；该失效不在任何单步技能的证书中，v41 的 TGA/FTCV/CESA/TFCC/TGTG 全部显示绿色，而边缘无人发现。

**结尾一句话**：本轮最大的风险是——证书把「LLM 计划语义正确」当成「移动操作安全」，而失效恰恰发生在语义与物理之间的接缝：计划不可行、上下文不可复现、前提过期、误差长程复合，四者都不会触发任何既有检查项。
<!-- ARTIFACT:END -->
