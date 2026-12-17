<!-- IDEA:START -->
# 想法区 · U54（灵感词：抗干扰 / 开源生态）

> 灵感驱动研究循环 · 第 1 轮（2026-12-17）· 模拟人类研究者思考过程 · 承接 U53

**直觉驱动**：U53 把故障检测做成开放集目标检测、把恢复做成屏蔽式行为克隆，并用协同覆盖审计去堵「检测器与策略各自合格、联合失效」的盲区。但它仍默认了两件事：第一，残差里的异常要么是系统内部故障，要么是未知故障，**没有把外部干扰当成一个独立的、可能对抗的隐状态**；第二，检测器与策略的独立性可以用「不同厂商/不同代码」来近似，**没有追问它们是否共享同一开源上游、同一预训练权重、同一基础镜像、同一维护者**。现实恰好在这两点上击穿它：干扰可以伪造或淹没故障信号，让检测器「看见不存在的故障」或「看不见真实的故障」；开源生态则让看似异构的模块在依赖谱系上同源，使 U53 的独立票数被系统性高估。

本轮三个灵感词给出的修正路径：

1. **抗干扰 → 状态隔离与可辨识性**：引入正交子空间投影明确故障与干扰子空间分离。观测残差 $r_t=\Phi_f(f_t)+\Phi_i(i_t)+e_t$。只有满足**可辨识性裕度** $\mu(\mathcal F,\mathcal I)>2(\varepsilon_e+\delta_i)$ 且**模态秩条件** $\sigma_{\min}(J(x))\ge\mu_0$ 时，检测器才被允许把异常归因为故障；否则必须同时保留「故障」与「干扰」两个假设并降级。恢复侧不再只依赖名义 CBF，而是用**干扰预算 $\delta_i$ + 鲁棒 CBF + 分布鲁棒行为克隆**，保证在 $\|i_t\|\le\delta_i$ 的最坏干扰下仍前向不变；$\delta_i$ 超预算或不可辨识时直接回退 $B_0$。这把 U53 的「事后协同覆盖审计」前移为「每拍的鲁棒可行性判定」。

2. **开源生态 → 供应链共因与可信预算**：为每个策略模块/创新点建立 SBOM、可复现构建、签名 provenance、许可与漏洞状态；在依赖图上计算**供应链共因耦合 $\beta^{dep}$**，与物理/组织耦合合成 $\beta^{tot}$，得到真正保守的 $M_{eff}^{tot}$。开源生态既是风险（共享 CVE、维护者被攻破、恶意提交、依赖混淆）也是资产（可复现审计、社区红队、多样 fork）；因此**来源信任预算** $\tau^{sc}$ 与**生态公告撤销**成为权威阶梯的第二条腿：$a_\iota^{eff}=\min(a_\iota^{novelty},\min_{j\in Carrier_\iota}a_j^{sc})$。一条上游 CVE 可以沿依赖图有界地级联撤销所有受影响创新，而不是等事故后追溯。

3. **状态隔离 → 几何可分性与 sim-to-real 边界**：在干扰歧义集 $\mathcal P_i$ 上引入**正交投影基$\mathcal B=\{\mathbf b_f,\mathbf b_i\}$**，其中 $\mathbf b_f$ spanning 范围为故障子空间，$\mathbf b_i$ 为干扰子空间。可辨识性裕度的几何重表达为
$$\mu(\mathcal F,\mathcal I)=\inf_{(f,i)\ne(f',i')}\frac{\|\mathbf P_{\mathbf b_f}(\Phi_f(f)+\Phi_i(i))-\mathbf P_{\mathbf b_f}(\Phi_f(f')+\Phi_i(i'))\|_{\mathcal W}}{\|f-f'\|_{\mathcal W}+\|i-i'\|_{\mathcal W}},$$
其中 $\mathbf P_{\mathcal B^\perp}$ 为对 $\mathcal B$ 的正交投影。该投影残差的 sim-to-real gap 由 Isaac Sim 驱动的干扰场景压力测定，结果作为 $\mu$ 的动态修正项 $\Delta\mu^{sim}\in[-\Delta,\Delta]$ 叠加：$\mu\leftarrow\mu+\Delta\mu^{sim}$。仅当修正后 $\mu>2(\varepsilon_e+\delta_i)$ 时，方可归因故障。

两者合力封堵 U53 的最大风险（检测-策略协同分布偏移盲区）：

- **干扰-故障混淆** → 显式干扰类 + 可辨识性检验 + 干扰预算，未知干扰不再静默归为故障或背景；
- **对抗分布偏移** → 鲁棒 CBF + 分布鲁棒 BC + 干扰歧义集上的协同覆盖，保证「最坏干扰下」而非「名义分布下」的能力；
- **伪独立性** → 依赖图共因 + SBOM/provenance + $M_{eff}^{tot}$，同上游的模块无法再伪装成独立票；
- **供应链共因** → 生态公告监控 + 级联撤销 + 爆炸半径上界，把「上游出事」变成可审计、可限域的运行时事件；
- **状态不可分** → 正交投影残差 + Isaac Sim 场景压力测定 + sim-to-real gap 修正，未通过几何可分性检验时必须保持双假设并降级。

飞轮闭环再进化：前沿图指缺口 → 便宜侦察去跌 → 每跌必起 → 两段尸检 → 三场上图 → 流式场景图更新 → 在线迁移上界刷新 → 声明链完整性校验 → 热力学预算分配 → 创新点注册与新颖度重估 → 证据账本更新与权威阶梯晋升/降级 → 组合兼容图联合认证 → **残差张量构建** → **干扰-故障分离与可辨识性检验** → 开放集故障/干扰检测 → 故障目标账本 → **鲁棒屏蔽式恢复（鲁棒 CBF + DRO-BC）** → 验证-提交-回滚事务 → **SBOM/provenance 采集** → **依赖共因图与 $M_{eff}^{tot}$** → **生态公告监控与级联撤销** → **干扰鲁棒协同覆盖审计** → **CertV10 干扰-供应链联合证书** → HRC 授权与归因结算 → 回到缺口。本质递进：U47 活体地图；U48 金融层；U49 三层验证；U50 共享场景图迁移界；U51 流式声明证书；U52 容错安全契约中间件；U53 检测-克隆协同恢复；**U54 把「干扰」与「开源供应链」两个被默认忽略的共因源显式化，并引入「状态隔离」几何条件与「Isaac Sim」驱动的 sim-to-real 边界修正，把恢复系统的信任从「组件各自合格」推进到「在可辨识干扰界内、沿可审计依赖谱系共同举证，经伊萨克仿真验证的可信边界」**——从「可学习但需共同举证的恢复系统」走向「抗干扰、可追溯、可级联撤销、边界验证的恢复运行时」。

**问题归纳**（继承 U53 定义 148–158，U52 137–147，U51 126–132 等）：

1. **干扰-故障不可分**：U53 的残差张量没有干扰项，开放集只把未知故障当 unknown；干扰可被误判为故障并触发错误恢复，或把真实故障掩盖成背景。
2. **干扰下无鲁棒保证**：U53 的 CBF/共形动作集假设无外部扰动或仅有已知有界噪声；对抗/非平稳干扰会破坏前向不变性与共形覆盖。
3. **供应链共因未建模**：U53 的 $\beta/M_{eff}$ 只覆盖物理/代码/供应商，未覆盖共享上游包、预训练权重、基础镜像、维护者与 CI；「异构供应商」可能只是同一开源项目的 fork。
4. **开源组件无来源与撤销**：模块缺少 SBOM/provenance/许可/漏洞状态；CVE 或恶意提交无法快速定位受影响创新并级联降级。
5. **协同覆盖未覆盖干扰维度**：U53 的 $\Delta_{cov}$ 只在故障-状态分布上审计，未在干扰歧义集上取最坏情形，导致「名义干净、对抗失效」。
6. **生态公告与运行时脱节**：上游披露到机队降级之间无自动、可审计链路；无法证明「当前激活创新不受某 CVE 影响」。
7. **状态可分性假设未经实验验证**：干扰与故障的正交子空间在真实硬件上是否成立？Isaac Sim 场景压力测不足会导致 $\mu$ 被高估，造成错误归因。

**解法构想**:

- **I541 InterferenceFaultSeparation 干扰-故障分离**：残差分解 $r=\Phi_f(f)+\Phi_i(i)+e$；干扰目标 $o^i=(b,c,s,e,\tau)$；可辨识性裕度 $\mu$ 与模态秩条件；不可辨识时保留双假设并降级。
- **I542 RobustShieldedRecovery 鲁棒屏蔽恢复**：干扰预算 $\delta_i$；鲁棒 CBF 收紧安全集 $\mathcal S^\delta$；分布鲁棒 BC（Wasserstein/$\|i\|\le\delta$ 歧义集）；不可行即 fail-safe。
- **I543 SupplyChainCommonModeGraph 供应链共因图**：SBOM + provenance + 依赖图；$\beta^{dep}$ 与 $\beta^{tot}$；$M_{eff}^{tot}$ 修正 U53 的虚假独立。
- **I544 ProvenanceTrustBudget 来源信任预算**：$\tau^{sc}$ 由可复现构建、provenance、漏洞暴露、维护者多样性决定；$a_\iota^{eff}=\min(a_\iota^{nov},\min_j a_j^{sc})$。
- **I545 EcosystemAdvisoryRevocation 生态公告撤销**：CVE/advisory → 受影响模块 → 创新级联降级；爆炸半径沿依赖图与兼容图有界。
- **I546 RobustCoAdaptationCoverage 干扰鲁棒协同覆盖**：在干扰歧义集 $\mathcal P_i$ 上取 $\sup$，报告 ESS 与上置信界；CertV10 要求 $\Delta_{cov}^{rob}\le\delta_{cov}^{rob}$。
- **I547 CertV10 干扰-供应链联合证书**：CertV9 $\wedge$ 干扰鲁棒 $\wedge$ 可辨识或降级 $\wedge$ 供应链已证明 $\wedge$ 依赖独立 $\wedge$ 公告清洁 $\wedge$ 鲁棒覆盖。
- **I548 StateIsolationGeometry 状态隔离几何**：正交投影基$\mathcal B=\{\mathbf b_f,\mathbf b_i\}$；可辨识性裕度的几�几何刻画；Isaac Sim 驱动的 $\Delta\mu^{sim}$ 修正机制；未通过检验时保留双假设。

**形式化定义**（U54 定义 159–171，继承 U53 定义 148–158，U52 137–147，U51 126–132，U50 120–125，U49 114–119，U48 114–119，U47 108–113）

**定义 159（干扰-故障复合观测模型）**: 设故障状态 $f_t\in\mathcal F$，干扰状态 $i_t\in\mathcal I$（外部电磁、光照、遮挡、对抗扰动、通信干扰、欺骗等），模型/量测误差 $e_t$。归一化残差
$$r_t=\Phi_f(f_t;x_t)+\Phi_i(i_t;x_t)+e_t,\qquad \|e_t\|_{\mathcal W}\le\varepsilon_e.$$
干扰可有界 $\|i_t\|_{\mathcal W}\le\delta_i(t)$，或来自歧义集 $\mathcal P_i$（Wasserstein 球）。关键区别：$i_t$ 不由系统故障生成，可被对手选择；$f_t$ 与 $i_t$ 可同时存在。U53 的残差张量 $X_t$ 是 $r_t$ 的时空展开，但未显式包含 $\Phi_i$ 项。

**定义 160（干扰目标与可辨识性）**: 干扰目标
$$o^i=(b^i,c^i,s^i,e^i,\tau^i),\quad c^i\in\mathcal I\cup\{\text{unknown}\},$$
其中 $\tau^i$ 为时间签名（起始时刻、频率带、持续/间歇模式）。干扰感知检测器
$$D^{IR}:X_t\mapsto O_t^f\cup O_t^i\cup\{\text{unknown}\}.$$
可辨识性裕度
$$\mu(\mathcal F,\mathcal I)=\inf_{(f,i)\ne(f',i')}\frac{\|\Phi_f(f)+\Phi_i(i)-\Phi_f(f')-\Phi_i(i')\|_{\mathcal W}}{\|f-f'\|_{\mathcal W}+\|i-i'\|_{\mathcal W}}>0.$$
局部模态秩条件：$J(x)=[\partial\Phi_f/\partial f,\ \partial\Phi_i/\partial i]$，要求 $\sigma_{\min}(J(x))\ge\mu_0$。若 $\mu\le 2(\varepsilon_e+\delta_i)$ 或秩不足，则称该拍**干扰-故障不可辨识**，必须保留双假设并降级，不得静默归因。

**定义 161（干扰预算与鲁棒 CBF）**: 干扰预算 $\delta_i(t)$ 由扰动观测器/最坏情形估计给出。鲁棒 CBF 要求存在类 $\mathcal K$ 函数 $\alpha$ 使
$$h(x_{t+1})\ge(1-\gamma)h(x_t)-L_h\delta_i(t),\qquad \forall \|i_t\|_{\mathcal W}\le\delta_i(t),$$
其中 $L_h$ 为 $h$ 对干扰的 Lipschitz 常数。收紧安全集
$$\mathcal S^\delta=\{x:\ h(x)\ge L_h\delta_i/\gamma\}.$$
鲁棒动作集
$$\mathcal A_{safe}^{rob}(x)=\{a:\ \text{上式成立}\ \wedge\ a\in\mathcal C_{conf}^{rob}(x)\};$$
$\mathcal A_{safe}^{rob}=\varnothing$ 时输出 $u_{fs}$。若 $\delta_i(t)>\delta_i^{max}(\phi)$，直接 fail-safe 并降级。

**定义 162（分布鲁棒行为克隆）**: 在 U53 故障条件 BC 上增加干扰条件与歧义集：
$$\pi_{rob}=\arg\min_\pi\ \sup_{P\in\mathcal P_i}\ \mathbb E_{(s,o,i)\sim P}\big[L(\pi(s,o,i),a^{exp})\big],$$
$$\mathcal P_i=\{P:\ W_1(P,P_0)\le\rho_i\}\ \text{或}\ \{P:\ \|i\|_{\mathcal W}\le\delta_i\}.$$
在每访问状态 $(H,\epsilon)$-可恢复的前提下，鲁棒恢复代价
$$J(\pi_{rob})\le J(\pi^*)+O(\delta_i T+T\varepsilon_{reg}),$$
即干扰预算线性进入代价，而 DAgger 的 $T\varepsilon_{reg}$ 项保留。内层 $\sup$ 用对抗训练/对偶重加权近似。

**定义 163（供应链共因图与有效独立性）**: 依赖图 $G_{dep}=(V,E)$，$V$ 含包、模型权重、基础镜像、维护者、CI、许可证节点；$\mathrm{Dep}(j)$ 为模块 $j$ 的传递闭包。关键性权重 $\omega(v)\in[0,1]$（中心性 $\times$ 可利用性 $\times$ 爆炸半径）。依赖耦合
$$\beta^{dep}_{jk}=\frac{\sum_{v\in\mathrm{Dep}(j)\cap\mathrm{Dep}(k)}\omega(v)}
{\sqrt{\big(\sum_{v\in\mathrm{Dep}(j)}\omega(v)\big)\big(\sum_{v\in\mathrm{Dep}(k)}\omega(v)\big)}}.$$
组织耦合 $\beta^{org}_{jk}$ 由维护者/CI/许可证重叠给出。总耦合取保守合成
$$\beta^{tot}_{jk}=1-\prod_{x\in\{phys,dep,org\}}(1-\beta^x_{jk}).$$
令对称共因矩阵 $S_{jk}=\beta^{tot}_{jk}\ (j\ne k)$、$S_{jj}=1$，其参与率即有效独立票数
$$M_{eff}^{tot}=\frac{(\operatorname{tr}S)^2}{\operatorname{tr}(S^2)}=\frac{M^2}{M+\sum_{j\ne k}(\beta^{tot}_{jk})^2}.$$
因对角固定为 1，$\operatorname{tr}S=M$，故任何 $\beta^{tot}_{jk}>0$ 都严格不增 $M_{eff}^{tot}$；$\beta=0$ 时 $M_{eff}^{tot}=M$，全耦合时 $M_{eff}^{tot}=1$。这修正了 U53 加权票数在对称耦合下可能退化的缺陷，并使「正耦合不可能增加独立票」成为可证性质。A3/A4 授权要求 $M_{eff}^{tot}\ge M_{min}$，而非仅 $M_{eff}^{phys}\ge M_{min}$。

**定义 164（来源证明与来源信任预算）**: 模块 $j$ 的来源证明
$$\mathrm{Attest}_j=(SBOM_j,build\_hash_j,reproducible_j,sig_j,license_j,maint_j,vuln_j).$$
可证明当且仅当签名有效 $\wedge$ 可复现哈希一致 $\wedge$ 许可兼容 $\wedge$ $\mathrm{Dep}(j)$ 无未缓解严重漏洞。来源信任预算
$$\tau_j^{sc}(t)=\frac{w_r\cdot reproducible_j+w_p\cdot provenance_j+w_v\cdot(1-vuln\_exp_j)+w_m\cdot maint\_div_j}{1+\lambda_{dep}\cdot dep\_debt_j}\cdot e^{-\lambda_{adv}(t-t_{last\_audit_j})}\in[0,1],$$
$$a_j^{sc}=\max\{k:\tau_j^{sc}\ge\eta_k^{sc}\}.$$
创新点有效权威
$$a_\iota^{eff}=\min\Big(a_\iota^{novelty},\ \min_{j\in Carrier_\iota}a_j^{sc}\Big).$$
来源信任不能由模块自评，必须由独立审计与可复现构建验证；这与 U53「新颖度需独立审计签署」同构，但作用在依赖谱系而非语义新颖度上。

**定义 165（生态公告与级联撤销）**: 公告事件 $a=(pkg,id,severity,affected\_versions,exploit\_status)$。受影响模块
$$\mathcal A(a)=\{j:\ pkg\in\mathrm{Dep}(j)\ \wedge\ version\in affected\_versions\}.$$
级联撤销：对任意 $\iota$ 满足 $Carrier_\iota\cap\mathcal A(a)\ne\varnothing$，置
$$a_\iota\leftarrow\min(a_\iota,\ \mathrm{cap}(severity)),$$
其中 critical$\to$A0、high$\to$A1、medium$\to$A2，并失效所有引用 $\iota$ 的 CertV10。疑似传播：若 $j'$ 与受影响模块共享维护者/CI 或依赖距离 $\le d_s$，先降到 A1 待审计。爆炸半径
$$BR_{sc}(a)=\{\iota:Carrier_\iota\cap\mathcal A(a)\ne\varnothing\}\cup\{\kappa:\exists\iota\in BR_{sc}(a),( \iota,\kappa)\in E_{comp}\},$$
其规模受依赖图邻域与兼容图度数约束。撤销在审计清除前保持单调，恢复需重新 attest + 影子证据。

**定义 166（干扰鲁棒协同覆盖）**: 令 $d_\pi(s,o,i)$ 为策略在干扰下的联合分布，$d_{cal}$ 为检测器校准分布，$\mathcal P_i$ 为干扰歧义集。干扰鲁棒覆盖差距
$$\Delta_{cov}^{rob}=\sup_{P\in\mathcal P_i}\big[R_{det}(d_\pi^P)-R_{det}(d_{cal}^P)\big].$$
用最坏情形密度比 $w^{rob}(X)=\sup_{P\in\mathcal P_i}d_\pi^P(X)/d_{cal}(X)$ 做重要性加权，报告
$$\mathrm{ESS}^{rob}=\frac{(\sum_j w^{rob}_j)^2}{\sum_j (w^{rob}_j)^2}.$$
CertV10 要求 $\Delta_{cov}^{rob}\le\delta_{cov}^{rob}$ 且 $\mathrm{ESS}^{rob}\ge n_{min}$。这把 U53 在名义分布上的覆盖审计升级为在干扰歧义集上的最坏情形审计。

**定义 167（干扰-供应链联合证书 CertV10）**:
$$\mathrm{CertV10}(\phi,t)=\mathrm{CertV9}(\phi,t)\wedge\mathrm{InterferenceRobust}(\phi,t)\wedge\mathrm{IdentifiableOrDegraded}(t)$$
$$\wedge\mathrm{SupplyChainAttested}(t)\wedge\mathrm{DependencyIndependenceOK}(t)\wedge\mathrm{AdvisoryClean}(t)\wedge\mathrm{RobustCoverageOK}(t),$$
其中
$$\mathrm{InterferenceRobust}:=\delta_i(t)\le\delta_i^{max}(\phi)\ \wedge\ \text{robust CBF feasible rate}\ge\theta_{rcbf}\ \wedge\ \widehat J(\pi_{rob})\le\varepsilon_{BC}^{rob},$$
$$\mathrm{IdentifiableOrDegraded}:=(\mu\ge\mu_{min}\wedge\sigma_{\min}(J)\ge\mu_0)\ \vee\ (\text{所有 A3/A4 创新被降到 A2 及以下}),$$
$$\mathrm{SupplyChainAttested}:=\forall j\in Carrier(\phi),\ \mathrm{Attest}_j\ \text{valid},$$
$$\mathrm{DependencyIndependenceOK}:=(\text{任何 A3/A4 创新})\Rightarrow M_{eff}^{tot}\ge M_{min},$$
$$\mathrm{AdvisoryClean}:=\text{无未缓解 critical/high 公告影响 }Carrier(\phi)\ \wedge\ \text{疑似公告已 cap},$$
$$\mathrm{RobustCoverageOK}:=\Delta_{cov}^{rob}\le\delta_{cov}^{rob}\ \wedge\ \mathrm{ESS}^{rob}\ge n_{min}.$$
证书附带 interference_manifest $=(\delta_i,O^i,\mu,\text{robust CBF 可行率},\pi_{rob}\text{ 版本})$ 与 supply_manifest $=(\text{SBOM 哈希},\text{provenance},\text{依赖图快照哈希},\text{advisory 快照},M_{eff}^{tot})$。过期/失效条件显式降到 G2/G3。

**定义 168（双预算权威合成）**: 权威阶梯 A0–A4 与阈值不变，但晋升必须同时满足两条预算：
$$a_\iota^{eff}(t)=\min(a_\iota^{novelty}(t),a_\iota^{sc}(t)),\qquad \tau_\iota^{eff}(t)=\min(\tau_\iota^{novelty}(t),\tau_\iota^{sc}(t)).$$
任一预算不足即降级；撤销 = 清零对应证据/来源/新鲜度；恢复需重新审计 + 影子窗口。这样 U53 的「新颖度债务」与 U54 的「来源债务」正交：新想法要多证据，旧依赖也要持续可证明。

**定义 169（干扰感知屏蔽恢复）**:
$$\pi_{shield}^{rob}(s,o,i)=\arg\min_{a\in\mathcal A_{safe}^{rob}(s)}\|a-\pi_{rob}(s,o,i)\|_2^2;\qquad \mathcal A_{safe}^{rob}=\varnothing\Rightarrow u_{fs}.$$
**引理 19（鲁棒屏蔽不变性）**: 若 $x_0\in\mathcal S^\delta$、每拍 $\mathcal A_{safe}^{rob}(x_t)\ne\varnothing$、且 $\|i_t\|_{\mathcal W}\le\delta_i$，则 $x_t\in\mathcal S,\forall t\ge0$，且与 $\pi_{rob}$ 的质量无关。证明：鲁棒 CBF 条件对任意允许干扰成立，屏蔽只从满足条件的动作集中取动作；空集时由 $B_0$ 的 fail-safe 保证安全子集。$\square$

**定义 170（干扰-供应链联合失效界）**: 设 $E_{int}$ 为干扰导致检测/策略失效，$E_{sc}$ 为供应链共因导致失效。则
$$\Pr(E_{int}\cup E_{sc})\le\Pr(E_{int})+\Pr(E_{sc}).$$
若检测器与策略共享依赖 $v$，则
$$\Pr(E_{int}\cap E_{sc})\ge\Pr(v\text{ 被利用})\cdot(1-\varepsilon_{det})(1-\varepsilon_{pol})>0,$$
因此简单相加会低估联合风险。定义共因项
$$\zeta_{sc\text{-}int}=\Pr(v\text{ 被利用})\cdot\rho_{shared},$$
其中 $\rho_{shared}$ 为共享上游在检测器/策略中的影响占比。CertV10 要求 $\zeta_{sc\text{-}int}\le\zeta_{max}$，否则禁止 A3/A4。证明：联合事件分解 + 共享依赖的条件概率下界。$\square$

**定义 171（状态隔离与可辨识性几何）**: 引入正交子空间投影基$\mathcal B=\{\mathbf b_f,\mathbf b_i\}\subset\mathcal W$，其中$\mathbf b_f$ spanning 范围为故障子空间，$\mathbf b_i$ 为干扰子空间。观测残差的正交分解
$$r_t = \mathbf P_{\mathbf b_f}(r_t) + \mathbf P_{\mathbf b_i}(r_t) + \mathbf P_{\mathcal B^\perp}(r_t),\qquad \|\mathbf P_{\mathbf b_f}(r_t)\|_{\mathcal W} + \|\mathbf P_{\mathbf b_i}(r_t)\|_{\mathcal W} \le \|r_t\|_{\mathcal W} + \varepsilon_{proj}.$$
可辨识性裕度的几何刻画
$$\mu(\mathcal F,\mathcal I)=\inf_{(f,i)\ne(f',i')}\frac{\|\mathbf P_{\mathbf b_f}(\Phi_f(f)+\Phi_i(i))-\mathbf P_{\mathbf b_f}(\Phi_f(f')+\Phi_i(i'))\|_{\mathcal W}}{\|f-f'\|_{\mathcal W}+\|i-i'\|_{\mathcal W}}>0.$$
局部模态秩条件：$J(x)=[\partial\Phi_f/\partial f,\ \partial\Phi_i/\partial i]$，要求 $\sigma_{\min}(J(x))\ge\mu_0$. Isaac Sim 驱动的 sim-to-real gap
$$\Delta\mu^{sim} = \sup_{\xi\sim\mathcal P_{Isaac}}\Big|\mu^{\text{real}}(\xi) - \mu^{\text{sim}}(\xi)\Big|,$$
其中 $\mathcal P_{Isaac}$ 为 Isaac Sim 生成的干扰场景分布。若 $|\Delta\mu^{sim}| \ge \mu/2$，则标记 **状态隔离不稳定**，必须保留双假设并降级，不得静默归因。局部模态秩条件在 Isaac Sim 压力测中需满足 $\sigma_{\min}(J(x)) \ge \mu_0 + \Delta\mu^{sim}$。$\square$

...（此处保留定义 160–170 的原文）...

**复杂度分析**: 干扰分离与可辨识性 $O(C\cdot N_{cell}\cdot W+K\cdot d+d^3)$/拍（$d$ 为干扰状态维数，小）；鲁棒 CBF $O(p^3)$/格（与 U52/U53 的 QP 同阶）；DRO-BC 推理 $O(|\theta|)$/格，训练离线；SBOM/provenance 图离线 $O(|V|+|E|)$，增量公告 $O(|\mathrm{Dep}|)$；$M_{eff}^{tot}$ 为 $O(M^2)$，$M\le5$；正交投影计算 $O(d^2)$/拍；Isaac Sim 场景压力测离线 $O(S\cdot T_{sim})$（$S$ 为场景数，$T_{sim}$ 为每场时长），结果离线生成修正项 $\Delta\mu^{sim}$ 供在线查询。新增运行时延迟 <2ms（查表），触发拍 p99 $\le45$ms，平均热成本因鲁棒检查增加约 10–20%，但只在干扰/公告事件时全量运行；Isaac Sim 压力测每月一次，耗时约 2–4 小时，结果生成修正项后可在线实时应用。

**风险**: 干扰模型失配（真实干扰超出 $\delta_i$ 或不在 $\mathcal P_i$）；可辨识性假设过强导致长期降级；鲁棒 CBF 过保守使可用率下降；DRO-BC 在极端干扰下性能崩塌；SBOM 不完整/依赖图滞后导致 $M_{eff}^{tot}$ 仍被高估；维护者/CI 共因未被依赖图捕获；CVE 误报导致机队级联降级；公告到撤销的延迟；provenance/可复现构建被伪造；传递依赖爆炸使图计算与审计不可扩展；开源许可冲突；社区维护者倦怠导致上游停更；鲁棒覆盖 ESS 过低；干扰与供应链联合审计被博弈；fail-safe 在强干扰下本身不安全；Isaac Sim 场景与真实物理差异导致 $\Delta\mu^{sim}$ 低估/高估。

**最大风险**: **状态隔离几何与 sim-to-real gap 未经验证**——正交子空间投影的几何假设若在真实硬件上不成立（如干扰与故障在信号谱上部分重叠），则可辨识性裕度 $\mu$ 被高估，检测器会错误地将干扰归因为故障或反之，导致系统性误归因。Isaac Sim 场景有限性可能无法覆盖真实干扰的高阶特征（如非平稳对抗扰动、多维耦合），$\Delta\mu^{sim}$ 的上界难以量化。必须通过实测数据对 $\Delta\mu^{sim}$ 进行向上修正，并设立 $\mu$ 的下界保守估计。
<!-- IDEA:END -->


<!-- ARTIFACT:START -->
## 56. 轮足混合运动任务分解安全系统 · Wheel-Legged Hybrid-Locomotion Task-Decomposed Safety (WLH-TDS) · UniBot-WL 轮足平台 · CertV12 混合任务证书 · HybridModeCBF 混合模态控制屏障函数 · TerrainTraversabilityCert 地形可通行性证书 · SubtaskContract 子任务契约 · DecompositionSoundnessCert 分解可靠性证书 · InterfaceMarginCert 接口裕度证书 · TaskCapabilityMatching 任务-能力匹配 · SafeTaskPreemption 安全任务抢占 · OnlineRedecomposition 在线再分解 · TaskCommonCauseBound 任务层共因界

**动机**: U55 用「持证智能体联邦 + 持续手眼标定互验 + 可组合避障能力证书 + 分布式 CBF + Isaac Sim gap 监测」把中心化一次性真机认证改写为日常交互中连续产生/验证/聚合证据的联邦安全系统（CertV11）。但 U55 的两个隐含假设在轮足机器人真实任务中同时破裂：

- **单模态连续动力学假设**：U55 的 $\mathrm{CertV11}^{(i)}$、避障 CBF $h$、分布式 CBF $h_{ij}$ 均假设固定连续模态。轮足机器人却有轮行 $W$、足行 $L$、轮→足/足→轮过渡 $T$、受控停稳 $S$ 等离散模态：轮式在平坦地面高效但受坡度/打滑/非完整约束限制，足式越障但能耗高、接触切换不确定；模态切换是离散跳变，前后属于不同不变集，单一 CBF 证书不能跨模态拼接。更关键是，切换瞬间（轮着地/足离地、台阶边缘）是安全最脆弱点，却没有任何证书覆盖。
- **任务原子化假设**：U55/U54 认证的是单拍/单能力，真实任务（如「上楼梯→碎石地→货架取物→返回充电」）必须分解为带契约的子任务链，并把子任务分配给联邦中不同能力成员。任务分解引入接口问题：子任务 $Post$ 与下一子任务 $Pre$ 是否邻接、并行子任务是否互相干扰、分解抽象误差是否被预算、成员降级时如何在安全中间态抢占并再分解。若这些没有证书，则每个子任务各自通过、整任务仍可能失败。

本轮两个灵感词给出的结构性跃迁：

- **轮足机器人**——从「单一连续安全域」到「模态图 + 地形图上的可变安全域」：安全函数按模态索引 $h_m$，新增切换屏障 $h_{m\to m'}$、驻留时间 $\tau_{min}$、切换频次预算 $\nu_{max}$，以及跨模态可行性核 $\mathcal V_i$；轮式/足式分别使用滑移界 $\delta_{slip}$、沉陷界 $\delta_{sink}$ 与地形不确定界 $\delta_T$；地形可通行性分解为格与地形证书 $\mathrm{TerrCert}_i$，并与 U55 共因矩阵联动（共享地图源不得充当独立证据）。这在动力学层把 U54 的「干扰-故障可辨识性」与 U55 的「标定不确定度收缩 CBF」推广到混合模态。
- **任务分解**——从「认证单能力」到「认证任务分解的组合正确性」：定义带契约的子任务 $\sigma=(Pre,Post,Inv,R,T,\mathcal C,\mathcal M,\epsilon,\delta^{int})$ 与分解树 $D_\tau$；序列/并行/回退算子需满足接口邻接、并行非干扰与误差传递 $\epsilon_\tau\le\delta_{task}$；任务-能力匹配按子任务把模态/避障/标定/能量/公告状态联合门控；成员降级、地形不可行或生态公告级联撤销触发安全任务抢占与在线再分解，先在安全中间态冻结、再持证重分解。这把 U55 的 CertV11 升级为任务级联合证书 CertV12，并把 U55 的最大风险「跨智能体标定互验共模失效」在任务结构层显式化为「分解器-地形图-切换核共模误分解」。

核心转向：**U55 用「持续在线互验的联邦智能体证书」替代「中心化真机认证」，U56 用「轮足模态图可拼接安全域 + 子任务契约分解 + 接口裕度与误差账本 + 安全抢占再分解 + 任务层共因界 + CertV12」替代「单模态安全域 + 原子任务」**。安全证据从单拍/单能力扩展到模态切换点与子任务接口；任务分解从计划层工程细节升格为**可认证证书的组合结构**，分解器的可靠性、地形来源多样性与执行器异构性共同进入共因矩阵。最大风险从「跨智能体标定互验共模失效」升级为「**分解器-地形图共模误分解叠加模态切换可行性核高估**」——共享同一地图/规划器/模型的分解器可能把危险地形误判为可通行、把不可行切换误判为可行，使所有子任务各自持证、接口闭合，却在切换瞬间或接口处系统性失效。必须用异构地形源与分解器、硬件在环切换压力测、保守可行性核下界、预留抢占恢复预算与 $B_0$ 基线兜底来封堵。

**符号继承**: U55 定义 171–186（持证智能体 $A_i$、联邦 $\mathcal F$、手眼标定 $T_{he}^{(i)},\Sigma_{he}^{(i)}$、跨智能体互验 $\Delta_{cal}^{ij}$、避障证书 $\mathrm{Cert}_{obs}$、分布式 CBF $h_{ij}$、$\mathrm{CertV11}$、动态权威 $a_i(t)$、$\Gamma_{\mathcal{F}}^{sim}$、$\Delta\mu^{sim}$、隔离几何 $\mathcal B$）；U54 定义 159–171（干扰-故障复合观测、可辨识性 $\mu$、鲁棒 CBF、$\mathrm{CertV10}$、$M_{eff}^{tot}$、$\tau^{sc}$、$a^{eff}$）；U53 定义 148–158；U52 定义 137–147；U51 定义 126–132；U50/U49/U48/U47 同前。新增：轮足混合模态 $m\in\mathcal M$、模态图 $G_M$、地形图 $T_t$、可通行裕度 $\rho_m$、滑移/沉陷界 $\delta_{slip},\delta_{sink}$、切换屏障 $h_e$、可行性核 $\mathcal V_i$、子任务契约 $\mathrm{Ctr}(\sigma)$、分解树 $D_\tau$、接口裕度 $\Gamma_{iface}$、分解误差 $\epsilon_\tau$、能力画像 $\mathrm{Cap}_i$、抢占集 $\mathcal S_\sigma^{abort}$、任务版本链、任务共因耦合 $\beta^{task}$、$\mathrm{CertV12}$、任务删失下界 $L_n^{task,cens}$。

### 形式化定义（U56 定义 187–201，继承 U55 定义 171–186、U54 159–171、U53 148–158、U52 137–147、U51 126–132 等）

**定义 187（轮足混合模态状态与模态图）**: 连续状态 $x_t\in\mathcal X\subset\mathbb R^n$ 含底盘位姿/速度、车轮转角/转速、腿部关节角/角速度、接触标志。离散模态 $m_t\in\mathcal M_i=\{W,L,T_{WL},T_{LW},S\}$，模态图 $G_M=(\mathcal M,E_M)$，边 $e=(m\to m')$ 带守卫 $G_{m\to m'}(x)=\{g_{m\to m'}(x)\ge0\}$。混合动力学
$$x_{t+1}=f_{m_t}(x_t,u_t,i_t),\qquad m_{t+1}=\delta_m(x_t,m_t,u_t)\in\{m_t\}\cup\{m':g_{m\to m'}(x_t)\ge0\},$$
其中 $u_t\in\mathcal U_{m_t}$ 为模态相关可行控制集，非完整约束与接触调度内嵌于 $f_m$；每个模态有安全函数 $h_m$，停稳模态 $S$ 具有吸收性且满足稳定停驻条件。切换守卫不可达或 $S$ 不可行时称模态图在该状态**不可切换**。

**定义 188（地形表示与可通行性证书）**: 局部地形图 $T_t$（高程、地形类别、摩擦估计）带快照哈希 $H(T_t)$、不确定度 $\Sigma_T$（界 $\delta_T$），分解为地形格 $\{\kappa_j\}$。模态 $m$ 在地形格 $\kappa$ 上可通行裕度 $\rho_m(x,\kappa)$。轮足扰动分为滑移 $i_t^{slip}$ 与沉陷 $i_t^{sink}$：
$$\|i_t^{slip}\|_{\mathcal W}\le\delta_{slip}(m,\kappa),\qquad \|i_t^{sink}\|_{\mathcal W}\le\delta_{sink}(m,\kappa).$$
地形证书
$$\mathrm{TerrCert}_i=\big(H(T_t),\{\kappa_j\},\{\delta_{slip},\delta_{sink},\delta_T\}_j,\{\rho_m(x,\kappa_j)\},\mathrm{diversity\_sources}\big),$$
要求分配模态 $m$ 到格 $\kappa$ 前 $\rho_m(x,\kappa)\ge\rho_{min}$ 且 $\delta_T\le\delta_T^{max}(\kappa)$；地形图来源（传感器/维护者/上游地图）重叠计入 U54/U55 共因矩阵，共享地图源不得充当独立证据。

**定义 189（模态切换 CBF 与跨模态可行性核）**: 对每条切换边 $e=(m\to m')$ 定义切换屏障 $h_e(x)$，在守卫上 $h_e(x)\ge0$ 且切换瞬间连续。对任意组合干扰 $\|i_t^{tot}\|\le\delta_m^{tot}:=\delta_i+\delta_{slip}(m,\kappa)+\delta_{sink}(m,\kappa)$，过渡条件
$$h_{m'}(x_{t+1})\ge h_e(x_{t+1})\ge(1-\gamma_{m'})h_e(x_t)-L_e\delta_m^{tot}.$$
跨模态可行性核
$$\mathcal V_i=\Big\{x\in\mathcal X:\ \exists\text{ 可认证混合策略 }\pi,\ \forall t\ge0,\forall\|i_t^{tot}\|\le\delta_m^{tot}:\ x_t\in\mathcal S_{m_t},\ \text{切换时 }h_e(x_t)\ge0,\ m_{t+1}\text{ 合法}\Big\}.$$
切换施加驻留时间 $\tau_{dwell}\ge\tau_{min}$ 与窗口 $W_s$ 内频次上限 $\nu_{max}$，禁止 Zeno/抖振切换。模态证书
$$\mathrm{ModeCert}_i=\big(\mathcal V_i\ne\varnothing,\{h_m\}_{m\in\mathcal M},\{h_e\}_{e\in E_M},\tau_{min},\nu_{max},\text{模态图版本}\big).$$
失效条件：$\mathcal V_i$ 空、$\delta_m^{tot}$ 超界、地形/标定不确定度超假设。

**定义 190（子任务契约）**: 可执行子任务
$$\sigma=(id,\mathrm{Ctr}(\sigma)),\quad\mathrm{Ctr}(\sigma)=\big(Pre_\sigma,Post_\sigma,Inv_\sigma,R_\sigma,T_\sigma,\mathcal C_\sigma,\mathcal M_\sigma,\epsilon_\sigma,\delta_\sigma^{int}\big),$$
$Pre/Post/Inv$ 定义在混合状态 $(x,m)$ 与世界状态 $w$ 上；$R_\sigma$ 为能量/资源预算，$T_\sigma$ 为时限，$\mathcal C_\sigma$ 为所需能力，$\mathcal M_\sigma\subseteq\mathcal M$ 为允许模态，$\epsilon_\sigma$ 为抽象误差界，$\delta_\sigma^{int}$ 为任务自身扰动与并行耦合干扰预算。子任务成功需在 $T_\sigma$ 内终止于 $Post_\sigma$ 且全程保持 $Inv_\sigma$，否则必须进入契约声明的安全终止态。

**定义 191（任务分解树与组合算子）**: 任务 $\tau$ 分解为有根任务图 $D_\tau=(V_\tau,E_\tau,\mathrm{op})$，叶为可执行子任务，内部节点以三类算子组合：
- 序列 $\sigma=\sigma_1;\sigma_2$：$\sigma_1$ 终态接口进入 $\sigma_2$；
- 并行 $\sigma=\sigma_1\parallel\sigma_2$：同工作空间并发，需非干扰界与联合 CBF；
- 回退 $\sigma=\sigma_1\vee\sigma_2$：$\sigma_1$ 安全终止后若未满足 $Post_{\sigma_1}$，从安全终止态进入 $Pre_{\sigma_2}$。
根契约即 $\mathrm{Ctr}(\tau)$。叶时空所有权互斥、内部节点声明算子、树无未展开循环则称分解语法良构。

**定义 192（接口邻接、并行非干扰与接口裕度）**: 序列接口 $\sigma_1\to\sigma_2$：
$$\mathrm{IfaceOK}(\sigma_1,\sigma_2):=\forall x\in\mathrm{Reach}(\sigma_1)\cap Post_{\sigma_1}:\ x\in Pre_{\sigma_2},$$
$$\Gamma_{iface}(\sigma_1,\sigma_2):=\mathrm{dist}\big(\mathrm{Reach}(\sigma_1)\cap Post_{\sigma_1},\partial Pre_{\sigma_2}\big)\le\gamma_{iface}^{max}.$$
并行非干扰
$$\mathrm{NonInt}(\sigma_a,\sigma_b):=\|i_t^{a\to b}\|+\|i_t^{b\to a}\|\le\delta^{couple}_{ab}\ \wedge\ h_{ab}(x)\ge0,\ \forall t.$$
接口证书 $\mathrm{IfaceCert}(\tau)=\bigwedge_{e\in E_\tau}\mathrm{IfaceOK}(e)\wedge\bigwedge_{\text{parallel}}\mathrm{NonInt}$，总接口差距 $\Gamma_{iface}(\tau)=\max_e\Gamma_{iface}(e)+\sum_{\text{parallel}}\delta^{couple}_{ab}$。接口不邻接或裕度不足即拒绝该分解。

**定义 193（分解误差传播与任务层总误差界）**: 分解抽象误差沿树传播：
$$\epsilon_\tau=\sum_{\sigma\in\mathrm{Leaves}}\epsilon_\sigma+\sum_{e\in E_\tau}\Gamma_{iface}(e)+\sum_{\text{parallel}}\delta^{couple}_{ab}+\epsilon_{abs}(\tau),$$
任务可接受需 $\epsilon_\tau\le\delta_{task}(\tau)$（$\delta_{task}$ 由任务风险与权威等级给出，A3/A4 更严）。若 $\epsilon_\tau>\delta_{task}$，必须细化分解、收紧预算或拒绝任务。各误差项记入误差账本并附证据来源，不可由分解器自评。

**定义 194（任务-能力匹配与联合分配）**: 智能体能力画像
$$\mathrm{Cap}_i=\big(\mathcal M_i^{avail},a_i^{eff},\mathrm{obs\_cert}_i,\mathrm{cross\_cal\_ok}_i,E_i^{rem},P_i^{thermal},\mathrm{Attest}_i\big).$$
子任务匹配谓词
$$\mathrm{Match}(i,\sigma):=\mathcal M_\sigma\subseteq\mathcal M_i^{avail}\wedge\mathcal C_\sigma\subseteq\mathrm{Cap}_i\wedge a_i^{eff}\ge\theta_\sigma\wedge E_i^{rem}\ge B_\sigma\wedge P_i^{thermal}+Q_\sigma\le P_{max}.$$
分配 $\alpha:\mathrm{Leaves}\to\mathcal A$ 可行当且仅当所有叶 $\mathrm{Match}(\alpha(\sigma),\sigma)$ 成立且定义 198 全局预算满足。A3/A4 子任务额外要求 $\alpha(\sigma)$ 的 CertV11 有效且依赖独立票数与来源证明满足 U54/U55 阈值。

**定义 195（任务分解正确性与完整性）**: 可靠性：若 (i) 每叶 $\sigma$ 有有效叶证书（$\delta_\sigma^{int}$ 内 $Pre_\sigma\Rightarrow Post_\sigma\wedge\square Inv_\sigma$），(ii) $\mathrm{IfaceCert}(\tau)$ 成立，(iii) $\epsilon_\tau\le\delta_{task}(\tau)$，则从 $Pre_\tau$ 出发的任意执行保持 $Inv_\tau$，结束后落于 $Post_\tau$ 或声明安全终止态。覆盖完备性：对父任务任一失败模式 $F$，
$$\mathrm{Failure}(\tau)\subseteq\bigcup_\sigma\mathrm{Fail}(\sigma)\cup\mathrm{IfaceFail}\cup\mathrm{ErrFail}\cup\mathrm{PreemptFail}.$$
分解证书
$$\mathrm{DecompCert}(\tau)=\big(D_\tau,\mathrm{IfaceCert}(\tau),\epsilon_\tau,\text{可靠性见证},\text{覆盖审计账本},\text{版本哈希}\big),$$
其中规划器/分解器版本与使用的模型/地图来源哈希一并记录，参与共因计算。

**定义 196（安全任务抢占与在线再分解）**: 触发集 $\Theta$ 含成员权威降级、CertV11 吊销、地形不可行、模态切换不可行、能量不足、生态公告级联撤销、接口裕度突降。触发时活动子任务 $\sigma$ 必须在 $T_{abort}$ 内转移到安全中间集
$$\mathcal S_\sigma^{abort}\subseteq Post_\sigma^{abort}\cap Inv_\tau\cap\bigcup_{\sigma'}Pre_{\sigma'},$$
全程保持鲁棒 CBF 与不变量；随后冻结执行（不启动新子任务），直到新分解 $D'_\tau$ 获得有效 $\mathrm{DecompCert}$ 与可行分配 $\alpha'$。新旧交接需旧终态 $\in Pre_{\sigma'}$ 或显式安全复位；$T_{freeze}$ 内无法持证再分解则进入任务中止/返航/停稳。再分解单调性：不得删除接口约束、不得增大 $\delta^{int}$、不得降低 $\delta_{task}$；所有版本连同抢占原因与安全态证书写入任务版本链，未入链分解禁止执行。

**定义 197（混合模态鲁棒 CBF 与轮足滑移界）**: 对模态 $m$ 与地形格 $\kappa$，组合干扰 $i_t^{tot}=i_t+i_t^{slip}+i_t^{sink}$ 满足 $\|i_t^{tot}\|_{\mathcal W}\le\delta_m^{tot}$。模态鲁棒 CBF：
$$h_m(x_{t+1})\ge(1-\gamma_m)h_m(x_t)-L_{h,m}\delta_m^{tot},\quad\forall\|i_t^{tot}\|_{\mathcal W}\le\delta_m^{tot}.$$
收紧安全集 $\mathcal S_m^\delta=\{x:h_m(x)\ge L_{h,m}\delta_m^{tot}/\gamma_m\}$，轮式附加牵引/摩擦锥约束 $(1-\epsilon_{slip})\mu_{fric}(\kappa)\ge\|a\|$，足式附加接触点可行性；停稳模态 $S$ 约束为制动距离与姿态稳定。鲁棒动作集空时输出 $u_{fs}$；若 $\delta_m^{tot}>\delta_m^{max}$ 或所需子任务所有模态不可行，禁止该格上的该子任务并触发抢占/回退。

**定义 198（能量/热预算分解与任务可行性）**: 模态相关能耗率 $e_m(x,u)$ 与热负荷 $q_m$。预算：
$$B(\tau)=\sum_{\sigma\in\mathrm{Leaves}}B_\sigma+\sum_{e\in\text{switches}}E_e+B_{recovery}+\sum_{\text{parallel}}B_{couple}\le B_{total}(\tau),$$
$$\sum_\sigma Q_\sigma+\sum_e Q_e\le Q_{max},\qquad\forall i:\ E_i^{rem}\ge B_{\alpha^{-1}(i)}+B_{recovery,i}.$$
$B_{recovery}$ 为抢占/再分解预留，不可挪用；不足时优先重分解为低耗模态/更多充电成员，否则拒绝或降级远程控制。

**定义 199（CertV12 轮足任务分解联合证书）**:
$$\mathrm{CertV12}(\tau,t)=\Big(\bigwedge_{i\in Agent(\tau)}\mathrm{CertV11}^{(i)}(t)\Big)\wedge\mathrm{ModeCert}\wedge\mathrm{TerrCert}\wedge\mathrm{DecompCert}\wedge\mathrm{MatchCert}\wedge\mathrm{PreemptReady}\wedge\mathrm{TaskCommonCauseOK}.$$
各子项由定义 189、188、195、194、196、200 给出；附带：
- mode_manifest：模态图版本、可行性核哈希、驻留/频次参数；
- terrain_manifest：地形快照哈希、类别/滑移/沉陷界、来源；
- decomposition_manifest：分解树哈希、接口裕度、误差账本、版本链；
- assignment_manifest：子任务→智能体、能力画像、权威、能量预留；
- preemption_manifest：安全中止集、可用回退分解、预留恢复预算。
过期/失效：任一子证书失效、地形不确定度超阈、切换频次超限、能量低于预留、版本链不一致，则 CertV12 降级至任务安全模式（只执行到安全中间态后停）。

**定义 200（任务层共因与联合失效界）**: 事件 $E_{mode}$（模态/地形失效）、$E_{dec}$（分解/接口失效）、$E_{cap}$（能力/能量失效）、$E_{fed}$（联邦失效）。共享因素 $\mathcal V_{shared}$ 含地形地图提供方、分解规划器/策略、预训练权重、基础镜像、手眼标定算法、CI/维护者、上游公告依赖。对子任务 $j,k$：
$$\beta^{task}_{jk}=1-\prod_{x\in\{map,planner,executor,weights,ci\}}(1-\beta^x_{jk}),\qquad M_{eff}^{task}=\frac{(M_\tau)^2}{M_\tau+\sum_{j\ne k}(\beta^{task}_{jk})^2},$$
$$\zeta_{task\text{-}cc}=\sum_{v\in\mathcal V_{shared}}\Pr(v\text{ 被利用})\cdot\rho_v^{task},$$
$\rho_v^{task}$ 为共享因素在任务链中影响占比。CertV12 要求 $\zeta_{task\text{-}cc}\le\zeta_{max}^{task}$；若涉及 A3/A4 则 $M_{eff}^{task}\ge M_{min}^{task}$，否则强制至少两独立地形源/分解器/执行器，或将权威降至 A2 并回退保守单任务基线 $B_0$。

**定义 201（任务级删失与终止记账）**: 任务被抢占、中止或提前停稳而未观察到最终成功/失败时记右删失样本，用 U54 删失校正给出任务可靠性下界 $L_n^{task,cens}$，并记录中止原因、安全终止态与恢复路径。任务可靠性/分解覆盖审计以 $L_n^{task,cens}$ 更新；删失比例超阈值或下界低于门限，则标记分解器/任务类型不可信并要求重新分解与影子期复验。

### 算法 U56-WLH-TDS（轮足任务分解安全运行时）

```python
# ── 任务层：分解 → 契约校验 → 能力分配 → CertV12 → 抢占/再分解 ──
def U56_decompose_and_assign(task, Map, federation, decomposer, terrain):
    # 1. 任务分解树（定义 190/191）
    D = decomposer.decompose(task)                 # 叶为子任务, 内节点为 ; || v
    assert syntax_wellformed(D)

    # 2. 地形与模态证书（定义 188/189）
    terr_cert = terrain.build_cert(Map.terrain_snapshot)
    for leaf in D.leaves:
        leaf.terrain_cells = terrain.cells_covered(leaf)
        for cell in leaf.terrain_cells:
            # 可由轮/足/切换覆盖？滑移/沉陷界是否在阈值内？
            assert terrain_freely_traversable(leaf, cell, terr_cert), \
                f"terrain_infeasible:{leaf.id}:{cell}"

    # 3. 接口邻接 / 并行非干扰 / 误差传播（定义 192/193）
    iface_cert = build_interface_cert(D)
    if not iface_cert.ok:
        return reject_decomposition(D, reason=iface_cert.reason)
    eps_tau = propagate_error(D, iface_cert, abstraction_err(D))
    if eps_tau > task.delta_task:
        return reject_decomposition(D, reason=("error_budget", eps_tau))
    decomp_cert = build_decomp_cert(D, iface_cert, eps_tau)

    # 4. 任务-能力匹配与分配（定义 194，含 U55 权威/能量/热/来源）
    assignment = match_capabilities(
        D.leaves, federation.members,
        caps=lambda m: (
            m.modes_available, m.eff_authority, m.obs_cert,
            m.cross_calibration_ok, m.energy_remaining,
            m.thermal_load, m.attest))
    if assignment is None:
        return reject_decomposition(D, reason="no_capable_member")

    # 5. 能量/热预算分解（定义 198，含恢复预留）
    if not energy_thermal_feasible(D, assignment, Map.energy_thermal_budget):
        alt = decomposer.redecompose_low_energy(D)
        return U56_decompose_and_assign(task, Map, federation, alt, terrain)

    # 6. 任务层共因检查（定义 200）
    task_cc = compute_task_common_cause(D, assignment, Map.dep_graph)
    if task_cc.zeta > Map.zeta_max_task or (
        task.requires_A3A4 and task_cc.M_eff_task < Map.M_min_task):
        enforce_source_diversity(D, assignment)   # 至少两独立地形/分解/执行
        if still_violated(task_cc):
            task.downgrade_to_A2()
            return fallback_single_task(task, Map)

    # 7. 构建抢占/回退预案（定义 196）与 CertV12（定义 199）
    preempt_plan = build_preemption_plan(D, assignment, Map, federation)
    cert_v12 = CertV12(
        cert_v11=[m.cert_v11 for m in assignment.members()],
        mode=terr_cert.mode_cert,
        terrain=terr_cert,
        decomp=decomp_cert,
        match=assignment,
        preempt_ready=preempt_plan.ready,
        task_cc=task_cc)
    Map.task_registry.register(task.id, D, assignment, cert_v12, preempt_plan)
    return D, assignment, cert_v12


# ── 执行层：单智能体单拍（轮足混合模态调度 + 子任务契约守卫） ──
def U56_agent_tick(agent, Map, M_bus, federation, task_ctx, t_cycle):
    # 0. 读取当前子任务与所在分解版本
    sigma = task_ctx.current_subtask(agent.id)
    D_hash = task_ctx.decomposition_hash
    assert task_ctx.version_chain.contains(D_hash)   # 未入链分解禁止执行

    # 1. 读取邻居状态、共享观测、地形快照增量
    nbr_states = {j: federation.get_state(j) for j in agent.neighbors}
    Map.update_terrain_local(agent.sensors.terrain_delta())

    # 2. 混合模态选择与守卫检查（定义 187/189/197）
    x = agent.state
    m = agent.mode
    # 根据子任务允许模态 + 地形可通行性 + 守卫选择目标模态
    if sigma.allowed_modes and m not in sigma.allowed_modes:
        m_next = choose_mode(sigma, x, agent.terrain_local, agent.mode_graph)
    else:
        m_next = m
    delta_tot = agent.delta_i + delta_slip(agent, m_next) + delta_sink(agent, m_next, agent.terrain_local)
    if delta_tot > Map.delta_max[m_next] or \
       not switching_in_viability_kernel(x, m, m_next, agent.mode_graph, delta_tot):
        agent.enter_mode(agent.safe_stop_mode(), reason="mode_infeasible")
        return task_ctx.request_preemption(agent.id, reason="mode_infeasible")

    # 3. 模态切换（若需要）：检查守卫、切换屏障、驻留时间与频次预算
    if m_next != m:
        e = (m, m_next)
        if not (guard_holds(e, x) and switch_barrier_ok(e, x, delta_tot)
                and dwell_ok(agent.t, e, Map.tau_min)
                and freq_budget_ok(agent.switch_hist, Map.nu_max)):
            agent.enter_mode(agent.safe_stop_mode(), reason="switch_guard_fail")
            return task_ctx.request_preemption(agent.id, reason="switch_guard_fail")
        agent.switch_mode(m_next, Map)
        M_bus.record_mode_switch(agent.id, e, x, t_cycle)

    # 4. 继承 U55：手眼标定更新 / 跨智能体互验 / 偏移预警 / 故障检测
    agent.calib_state = calib_update_if_interaction(agent)
    cross_ok = cross_verify_with_neighbors(agent, federation)
    if not cross_ok or agent.shift_alert:
        # 标定质量影响模态可通行裕度与 CBF margin，并触发契约抢占（定义 196）
        agent.downgrade(reason="calib_or_cross_fail")
        return task_ctx.request_preemption(agent.id, reason="calib_or_cross_fail")

    # 5. 策略推理（避障 / 恢复 / BC）
    a_obs = agent.policy_obs(x) if agent.obs_authority >= 3 else None
    a_rec = agent.policy_rec(x) if agent.rec_authority >= 3 else None
    a_bc  = agent.policy_bc(x)  if agent.bc_authority >= 3 else None
    u_nom = fuse_actions(a_obs, a_rec, a_bc, priority=Map.action_priority)
    if sigma.mode_control is not None:
        u_nom = sigma.mode_control.filter(u_nom, x, m_next)

    # 6. 模态鲁棒 CBF + 分布式 CBF 安全屏蔽（定义 197 + U55 定义 180）
    u_safe = robust_mode_cbf_qp(
        u_nom, x, m_next,
        delta_tot=delta_tot,
        h_mode=agent.h_mode[m_next],
        h_switch=agent.h_switch.get((m, m_next)),
        nbr_states=nbr_states,
        pair_cbfs=[federation.pair_cbf(agent.id, j) for j in agent.neighbors],
        margin=agent.cbf_margin)
    if not u_safe.feasible:
        agent.enter_mode(agent.safe_stop_mode(), reason="cbf_infeasible")
        return task_ctx.request_preemption(agent.id, reason="cbf_infeasible")

    # 7. 契约守卫：不变量/时限/能量/接口检查（定义 190/192/196）
    agent.step(u_safe)
    agent.energy_remaining -= energy_cost(m_next, u_safe, agent.state)
    if not invariant_holds(sigma, agent.state, m_next) or \
       task_ctx.elapsed(agent.id) > sigma.T_limit or \
       agent.energy_remaining < Map.recovery_reserve:
        task_ctx.request_preemption(agent.id, reason="contract_guard")
    if sigma.is_last_in_sequence:
        task_ctx.check_interface(sigma, agent, next_subtask_of(sigma), Map)

    # 8. 记录证据与账本（模态/切换/地形/契约/能量/环境）
    task_ctx.ledger.append(TaskEvidence(
        agent=agent.id, subtask=sigma.id, mode=m_next,
        delta_tot=delta_tot, interface_gap=task_ctx.last_interface_gap,
        energy_left=agent.energy_remaining, cert_hash=task_ctx.cert_hash(t_cycle)))
    M_bus.append_ledger_entries({"agent": agent.id, "task": task_ctx.id, "h": task_ctx.ledger.tail_hash()})

    # 9. 子任务完成/失败判定
    if sigma.terminal(agent.state, m_next):
        task_ctx.complete_subtask(sigma, agent)
    elif task_ctx.timed_out(sigma, agent):
        task_ctx.fail_subtask(sigma, reason="timeout")


# ── 安全抢占与在线再分解（定义 196） ──
def U56_preemption_handler(task_ctx, Map, federation, decomposer, terrain):
    req = task_ctx.pending_preemption()
    if req is None:
        return
    # 1. 先到安全中间集（不跳过 CBF、不启动下一子任务）
    for agent in req.members:
        ok = steering_to_safe_set(agent, task_ctx.abort_set(req.subtask),
                                  timeout=Map.T_abort)
        if not ok:
            agent.enter_mode(agent.safe_stop_mode(), reason="abort_set_unreachable")
            task_ctx.abort(reason="unsafe_abort")
            return

    # 2. 冻结推进，记录版本链与原因
    task_ctx.freeze("preemption")
    task_ctx.version_chain.append(("frozen", req.subtask, req.reason, t=Map.t_now))

    # 3. 重分解（不得删除接口约束/增大预算/降低 delta_task）
    D2 = decomposer.redecompose(task_ctx.task, task_ctx.frozen_states)
    if not monotone_improvement(D2, task_ctx.old_decomposition):
        task_ctx.abort(reason="nonmonotone_redecomposition")
        return
    result = U56_decompose_and_assign(task_ctx.task, Map, federation, D2, terrain)
    if result is rejected:
        task_ctx.abort(reason="no_certified_redecomposition")
        return

    # 4. 交接需满足接口邻接或显式安全复位；写入新版本链
    D2, assignment2, cert2 = result
    if not handoff_ok(task_ctx.frozen_states, D2, assignment2):
        task_ctx.abort(reason="handoff_interface_fail")
        return
    task_ctx.version_chain.append(("redecomposed", hash_tree(D2), cert2.hash()))
    task_ctx.resume(D2, assignment2, cert2)


# ── 周期性：地形刷新 / 切换压力测 / 任务删失记账 ──
def U56_task_loop(Map, federation, decomposer, terrain, t_cycle):
    # 1. 地形快照刷新：冲突/不确定超阈则触发受影响任务的抢占（定义 188/196）
    for changed in terrain.dirty_regions():
        for task in Map.task_registry.affected_by(changed):
            if terrain.uncertainty(changed) > Map.delta_T_max:
                task.request_preemption_all(reason="terrain_uncertainty")

    # 2. 生态公告 / 成员降级事件级联到任务（继承 U55 吊销）
    for ev in federation.drain_events():
        for task in Map.task_registry.by_member_or_dependency(ev):
            task.request_preemption_all(reason=("upstream_event", ev.id))

    # 3. 任务预约/调度：仅有有效 CertV12 的任务可启动
    for task in Map.task_registry.ready():
        if task.cert_v12.valid() and task.preemption_plan.ready:
            task.start()
        else:
            task.hold(reason="no_valid_cert_v12")

    # 4. 任务级删失与可靠性更新（定义 201）
    for task in Map.task_registry.finished_or_aborted():
        outcome = task.outcome()           # success/failure/censored
        Map.task_stats.update(task.type, outcome)
        if outcome == "censored":
            Map.task_stats.calibrate_censoring(task.abort_info)
        if Map.task_stats.censored_ratio(task.type) > Map.censor_max:
            Map.task_registry.mark_decomposer_untrusted(task.type)
```

### 复杂度分析

| 阶段 | 复杂度 | 延迟/热成本 | 备注 |
|---|---|---|---|
| 任务分解树构建 | $O(|V_\tau|+|E_\tau|)$ | 离线/事件级 | 规划器常数级 |
| 地形证书与格查询 | $O(N_{terrain})$ 离线；$O(1)$/格查表 | 在线查表 <1ms | 地图哈希与滑移/沉陷界离线更新 |
| 接口邻接 + 误差传播 | $O(|E_\tau|)$ | <1ms | 与分解树同阶 |
| 能力匹配与分配 | $O(|Leaves|\cdot|\mathcal F|)$ | <2ms（$|\mathcal F|\le 20$） | 可贪心/匈牙利近似 |
| 模态切换可行性检查 | $O(|E_M|\cdot p^3)$ | <1ms/拍 | 可行性核查表 + 局部 QP |
| 模态鲁棒 CBF | $O(p^3)$/拍 | 1–2ms | 与 U55 分布式 CBF 同阶叠加 |
| 分布式 CBF/ADMM | $O(|\mathcal N_i|\cdot iter)$ | 1–2ms | 继承 U55 |
| 安全抢占与再分解 | $O(|V_\tau|+|\mathcal A|)$ 事件触发 | <5ms/事件 | 非每拍 |
| 任务共同因/独立票 | $O(M_\tau^2)$ | <0.5ms | $M_\tau$ 通常 ≤10 |
| 任务级删失统计 | $O(1)$/任务结束 | 离线 | 顺序统计/删失校正 |
| 切换压力测与地形覆盖 | 离线批量 | 每月 2–4h | 不计在线热成本 |

**热/开销预算对比 U55**：在线新增来自地形查表（<1ms）、模态切换守卫/可行性核查表（<1ms）、模态鲁棒 CBF（1–2ms）、任务契约守卫与账本（<1ms），合计 <3ms/拍、<0.3kJ/拍；抢占/再分解仅事件触发。相比 U55 平均热成本 ≤ +10%，换来的是**跨模态可拼接安全域、子任务级组合证书、接口裕度与误差账本、安全抢占再分解、任务层共因界**。离线地形/切换压力测替代部分真机破坏性测试，长期真机成本下降。

### 正确性论证

**引理 23（混合模态 CBF 的跨模态前向不变性）**: 设 $x_0\in\mathcal V_i$、每次切换 $e=(m\to m')$ 满足守卫、$h_e\ge0$ 与过渡条件 $h_{m'}(x_{t+1})\ge(1-\gamma_{m'})h_e(x_t)-L_e\delta_m^{tot}$，且各模态内 $x_t\in\mathcal S_m^\delta$、$\|i_t^{tot}\|\le\delta_m^{tot}$，则 $\forall t\ge0:\ x_t\in\mathcal S_{m_t}$，且切换频次不超过 $\nu_{max}$、无 Zeno。证明：模态内由定义 197 的鲁棒 CBF 前向不变；切换点由 $\mathcal V_i$ 保证 $x\in\mathcal S_{m'}$ 且 $h_{m'}\ge0$，过渡条件覆盖最坏干扰；驻留/频次约束排除 Zeno。$\square$

**引理 24（任务分解的契约传递性）**: 若分解 $D_\tau$ 中每个叶 $\sigma$ 在其 $\delta_\sigma^{int}$ 内满足 $\{Pre_\sigma\}\, \square\,Inv_\sigma\,;\,Post_\sigma$（或安全终止），且接口证书 $\mathrm{IfaceCert}(\tau)$ 成立、并行非干扰满足，则任一自 $Pre_\tau$ 出发的执行在组合算子语义下保持 $Inv_\tau$，终态落入 $Post_\tau$ 或安全终止态。证明：对树结构归纳。序列由 $\mathrm{IfaceOK}$ 将前一叶终态（含并行耦合界）置入后一叶 $Pre$；并行由非干扰界保证两个子执行的干扰预算不互相破坏；回退由安全终止态转到备用 $Pre$；根由归纳假设与算子语义得证。$\square$

**定理 26（分解可靠性 Soundness）**: 在定义 195 条件下，若叶证书有效、$\mathrm{IfaceCert}$ 成立且 $\epsilon_\tau\le\delta_{task}$，则 $\mathrm{CertV12}\Rightarrow$ 父任务契约成立；并且任何父失败必可归因于叶失败/接口失败/误差超界/抢占失败之一（覆盖完备性）。证明：由引理 24 得契约保持；由误差传播定义 193，抽象误差累计不超过 $\delta_{task}$；覆盖完备性由失败事件分解 $Failure(\tau)=粘帖$ 与接口/误差/抢占的完备事件划分直接得。$\square$

**定理 27（安全任务抢占的安全性）**: 若触发抢占时存在 $\mathcal S_\sigma^{abort}\subseteq Post_\sigma^{abort}\cap Inv_\tau\cap\bigcup_{\sigma'}Pre_{\sigma'}$ 且到该集的受控可达性成立（在 $\delta^{tot}$ 与 $T_{abort}$ 内），则抢占执行期间不破坏 $Inv_\tau$ 与鲁棒安全集，且冻结—重分解—交接仅在新分解持有效 $\mathrm{DecompCert}$ 且单调时恢复推进；否则安全中止/停稳。证明：抢占阶段使用鲁棒 CBF 导引至 $Inv_\tau$ 内集合，不启动新子任务，故保持不变量；若无法到达则进入 $S$（$h_S\ge0$）或安全中止；再分解受单调性与版本链约束，未持证版本禁止执行（定义 196）。$\square$

**定理 28（模态切换鲁棒性与 Zeno 排除）**: 若每拍 $\|i_t^{tot}\|\le\delta_m^{tot}$ 且 $\delta_m^{tot}\le\delta_m^{max}$，所有切换经守卫且满足 定义 189 的过渡条件，$\tau_{min}>0$、$\nu_{max}<\infty$，则混合执行不发生 Zeno 切换且在每次切换后保持安全；若模态不可行或鲁棒动作集空，则 $S$ 模式下停稳并满足 $h_S\ge0$。证明：切换间隔 $\ge\tau_{min}$ 与窗口频次上限排除无限次有限时间切换；每次切换由引理 23 的不变条件保证；停稳模式 $S$ 的制动/姿态约束由定义 197 鲁棒可行性保证。$\square$

**定理 29（能量-任务可行性）**: 若 $B(\tau)\le B_{total}(\tau)$、每成员 $E_i^{rem}\ge B_{\alpha^{-1}(i)}+B_{recovery,i}$、各 $Q$ 约束满足，且子任务实际能耗不超过 $e_m$ 积分上界，则任务可完成（或在任一抢占中仍有预留恢复能量执行安全停止/返航）。证明：能量守恒与单调扣减；$B_{recovery}$ 不可挪用且每成员预留覆盖抢占至安全集的能耗上界；热约束由 $Q$ 预算保证不过热降额。$\square$

**定理 30（CertV12 与任务层共因界）**: 若 CertV12 成立（含 $\zeta_{task\text{-}cc}\le\zeta_{max}^{task}$、A3/A4 时 $M_{eff}^{task}\ge M_{min}^{task}$），则任务层联合失效概率满足
$$\Pr(E_{task})\le\sum_{i}\Pr(E_i^{ind})+\zeta_{task\text{-}cc}^{bound},$$
共享因素导致的共因项被显式计入；若共因界超阈或来源多样不足，CertV12 失效并回退 $B_0$/降级 A2。证明：对任务事件集合做容斥/分解为条件独立部分与共享因素部分（与 U54 定义 170 及 U55 定义相似）；$M_{eff}^{task}$ 由对称共因矩阵参与率给出且任何正耦合严格不增有效独立票数（同 U54 定义 163 的单调性证明）。$\square$

**命题 51（在线再分解的单调性与可审计性）**: 定义 196 的再分解受单调约束（不删接口、不增 $\delta^{int}$、不降 $\delta_{task}$）且每次版本连同抢占原因、安全态证书写入任务版本链；未入链分解不可执行。因此再分解不会比原分解放宽安全条件，且任意执行序列可追溯到具体分解版本与证据。证明：单调约束逐项比较旧新契约/证书；版本链哈希链与硬件签名由 U55 定义 182 派生，执行前校验版本存在性。$\square$

**命题 52（地形证书对滑移/沉陷的保守性）**: 若真实滑移与沉陷满足 $\|i_t^{slip}\|\le\delta_{slip}(m,\kappa)+\delta_T$、$\|i_t^{sink}\|\le\delta_{sink}(m,\kappa)+\delta_T$，且证书被允许使用（$\delta_T\le\delta_T^{max}$、$\rho_m\ge\rho_{min}$），则按定义 197 收紧后的模态鲁棒 CBF 在真实地形上仍保证前向不变；若 $\delta_T$ 或滑移上界未知/超阈，证书失效并禁用该格上的对应模态，任务触发抢占而非冒险通行。证明：由扰动上界三角不等式，总和 $\|i_t^{tot}\|\le\delta_m^{tot}$ 覆盖实际干扰，鲁棒 CBF 单调于 $\delta_m^{tot}$；超阈时定义 188/197 禁止分配。$\square$

### 实验设计

1. **轮足混合模态切换安全压力测（Isaac Sim + 真机硬件在环）**：UniBot-WL 在平地/斜坡/台阶/碎石上执行 $W\leftrightarrow L$ 切换各 200 次，注入滑移/沉陷/计时偏差。测切换点 $h_e$ 裕度、可行性核 $\mathcal V_i$ 命中率、切换失败率、Zeno/抖振次数。假设：在 $\delta^{tot}$ 界内切换安全违规率 <1%，驻留与频次约束下无 Zeno；若 $\delta^{tot}$ 超界则前瞻拒绝率 >95%。

2. **地形可通行性证书与滑移/沉陷界标定**：对不同地形格（坡度 0–25°、碎石粒径、湿滑系数）用异构传感（LiDAR+视觉+轮速+IMU）测 $\rho_m$、$\delta_{slip}$、$\delta_{sink}$，与保守界对比。假设：证书界覆盖真实滑移/沉陷（保守率 >90%），地形分类/裕度查表精度 >85%，超阈格正确触发禁用。

3. **子任务契约分解与接口裕度验证**：构造 5 类复合任务（上楼梯→碎石地→取物→返回；平行双臂搬运；回退替补），人工/自动分解各 50 次，注入接口扰动（位置偏差、载荷变化、标定漂移）。测接口邻接通过率、接口裕度 $\Gamma_{iface}$ 分布、分解误差账本与实际任务失败相关性。假设：$\epsilon_\tau\le\delta_{task}$ 的分解失败率 <2%；失败全部可归因到叶/接口/误差/抢占（覆盖完备性 ≥98%）。

4. **任务-能力匹配与能量/热预算**：联邦 5–10 台不同电量、不同模态可用性、不同避障权威、不同标定质量的机器人执行异质任务；对比有/无匹配与恢复预留下成功率和违约率。假设：匹配后任务成功率提升 ≥15%，能量耗尽/过热违约 <1%；预留恢复预算覆盖 >99% 抢占停机。

5. **安全抢占与在线再分解时延/安全**：注入成员降级、CVE 级联撤销、地形突变、CBF 不可行，测安全中间态到达时间 $T_{abort}$、冻结—重分解—交接总时延、抢占期间不变量违规率、再分解版本链一致性。假设：$T_{abort}\le2$s、全流程 ≤5s、抢占期间安全违规 0、未持证分解执行 0 次；再分解失败时安全中止成功率 >99%。

6. **分解器-地形图共模失效检测**：强制规划器与地形感知共享同一上游地图/模型 v.s. 强制至少两独立地形源与分解器，注入共同偏差（地图尺度错误、纹理缺失、坡度假定偏移）。测共模误分解率、$M_{eff}^{task}$ 与 $\zeta_{task\text{-}cc}$ 校准、CertV12 拒绝率。假设：独立源下共模误分解 <2%、CertV12 正确捕获 >90%；共享时触发降级/回退 $B_0$。

7. **模态可行性核 $\mathcal V_i$ 的 sim-to-real gap**：Isaac Sim 预计算 $\mathcal V_i$ 与切换屏障，真机同场景对照，测 $\Delta\mu^{sim}$ 类比修正项与真机切换失败率，验证保守下界。假设：真机失败都落于不可行核区；$\mathcal V_i$ 被高估导致真机切换失败 <1%（需加保守系数）；gap 超阈自动扩大不可行区并降级。

8. **任务级删失与终止记账审计**：100 任务运行，统计成功/失败/抢占删失/中止；比较朴素成功率与删失校正下界 $L_n^{task,cens}$。假设：删失校正后下界覆盖真实成功率（覆盖概率 ≥95%），高删失任务类型被正确标为分解器不可信比例 ≥90%。

9. **CertV12 全链与版本链压力测**：模拟 20 台轮足联邦、随机注入地形不确定超阈、上游公告级联、成员吊销、Byzantine 分解器，测 CertV12 失效/降级传播时延、任务安全模式保持、版本链完整性与不可篡改验证。假设：CertV12 失效传播 ≤3s、无任务在失效后继续推进、版本链审计通过率 100%。

10. **端到端真机轮足任务季度运营**：6–10 台 UniBot-WL 组成 2 个联邦，执行楼梯搬运、碎石巡检、货架取放、充电返航任务 3 个月。产出：模态切换日志、地形证书快照、分解/接口/误差账本、抢占/再分解版本链、能量热预算账本、任务删失统计、CertV12 版本与降级记录、共因矩阵审计。假设：A3/A4 任务零安全违规；故障/失效全部由证书条件或抢占路径解释。

### 风险登记 R581–R600（继承 U55 R531–R580，新增 R581–R600）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R531–R580 | 继承 U55（标定共模失效、账本膨胀、拜占庭成员等） | — | 继承缓解并叠加轮足模态/任务契约门控 |
| R581 **模态切换可行性核 $\mathcal V_i$ 高估** | 切换瞬间滑移/失稳、证书误放行 | **极高** | 硬件在环切换压力测 + 保守 $\Delta\mu^{sim}$ 修正系数 + 驻留时间/频次限 + 失败即停稳 $S$ |
| R582 **地形-滑移/沉陷界失配** | 轮式打滑越界、足式沉陷、误判可通行 | 高 | 异构地形传感 + 保守 $\delta_{slip},\delta_{sink},\delta_T$ + 超阈禁用该模态 + 定期真机标定 |
| R583 **分解器-地形图共模误分解** | 每个子任务持证但整体失败 | **极高** | 强制异构地形源/分解器/执行器；$M_{eff}^{task}$ 与 $\zeta_{task\text{-}cc}$ 硬门控；回退 $B_0$；离线三方审计 |
| R584 **接口契约歧义/漏项** | 子任务拼接处越出安全域 | 高 | 形式化契约模板 + 接口裕度 $\Gamma_{iface}$ 上界 + 接口邻接证明 + 反例账本 |
| R585 **分解误差预算被低估** | 抽象误差累积突破 $\delta_{task}$ | 中高 | 误差分项账本 + 离线/真机标定 + 保守 $\epsilon_{abs}$ + 超阈细化分解 |
| R586 **并行子任务相互干扰** | 共享工作空间碰撞/载荷耦合 | 高 | 非干扰界 $\delta^{couple}$ + 联合 CBF + 冲突检测 + 时空所有权互斥 |
| R587 **任务-能力/能量错配** | 电量不足/热降额/模态不支持导致中途失败 | 中高 | 匹配谓词 + 恢复预留 $B_{recovery}$ 不可挪用 + 低耗再分解 + 热预算门控 |
| R588 **安全抢占本身不可达/超时** | 抢占过程进入危险态 | 高 | 抢占目标集 $\mathcal S^{abort}\subseteq Inv$ 预验 + 鲁棒 CBF 导引 + 超时即停稳 $S$ + 预留能量 |
| R589 **在线再分解振荡/非单调** | 频繁重分解、安全条件被放宽 | 中 | 再分解单调性约束 + 版本链 + 最小驻留 + 冻结期间禁止推进 + 振荡计数触发安全中止 |
| R590 **切换频次预算导致任务无法完成** | 过度保守、可用率下降 | 中 | 模式选择代价优化 + 任务级可达性检查 + 提前重规划 + 调整 $\nu_{max}$ 需审计 |
| R591 **地形快照过期/冲突** | 用旧地图决策、碰撞/跌落 | 高 | 地图 TTL + 不确定度阈值 + 冲突检测触发抢占 + 局部重感知 |
| R592 **分配/NP-hard 近似质量差** | 任务分配失败或资源浪费 | 中 | 小规模精确/匈牙利 + 大规模贪心+局部搜索 + 失败回退人工/分批 |
| R593 **分解树/契约被恶意篡改** | 伪造证书、跳过接口检查 | 中 | 任务版本链哈希 + 硬件签名 + 分解器 attest + 禁止未入链分解 |
| R594 **多机器人共享规划器单点** | 一次上游故障全队误分解 | 中高 | 异构分解器强制多样性 + 供应商/上游公告监控级联 + 保守回退 |
| R595 **能量模型误差** | 实际能耗超预估、预留不足 | 中 | 在线能耗辨识 + 保守上界 + 动态重分配 + 低电量早回充 |
| R596 **任务级删失偏差** | 中止/抢占样本被忽略，高估可靠性 | 中高 | 右删失校正 $L_n^{task,cens}$ + 删失比例阈值 + 中止原因分层审计 |
| R597 **回退算子 $\vee$ 的备用契约未验证** | 回退路径自身不安全 | 中 | 回退分支同样需叶证书 + 安全终止态交接验证 + 影子演练 |
| R598 **CertV12 组合爆炸/性能开销** | 在线时延超预算 | 低中 | 证书缓存 + 增量校验 + 查表预计算 + 事件驱动全量校验 |
| R599 **Isaac Sim 地形/切换场景覆盖不足** | gap 修正项失真、核高估 | 中高 | 场景库覆盖审计 + 域随机化 + 真机对照硬门控 + 覆盖不足触发扩库 |
| R600 **多模态证书与 U55 联邦证书不一致** | 状态/版本漂移、双重放行 | 中 | 统一版本链与时间戳 + 联合一致性校验 + 任一失效即降级 |

**最大风险**: **分解器-地形图共模误分解叠加模态切换可行性核高估**——当分解规划器与地形感知共享同一上游地图/模型/维护者时，危险地形会被系统性误判为可通行、不可行切换被误判为可行；每个子任务各自持证、接口看似闭合，整任务却在轮足切换边界或接口处集体失效，并使 U55 的「跨智能体标定互验共模失效」沿任务结构进一步放大。缓解必须同时做：强制至少两维异构（地形源、分解器、执行器/模型、标定算法）并进入 $\beta^{task}/M_{eff}^{task}$ 与 $\zeta_{task\text{-}cc}$ 硬门控；对 $\mathcal V_i$ 与 $h_e$ 做硬件在环切换压力测并以保守系数下修、设 $\Delta\mu^{sim}$ 式 gap 修正；校验 $\epsilon_\tau\le\delta_{task}$ 与接口裕度；预留不可挪用的抢占恢复能量；保留 U55 联邦互验、U54 $B_0$、U53 中间件作为不可绕过的最后防线；CertV12 任一子项失效即冻结任务到安全中间态并降级 A2。

### 风险累计 vs U47 → U48 → U49 → U50 → U51 → U52 → U53 → U54 → U55 → U56

- **U47→U48**: 采样偏差 → 金融定价 → 市场对齐
- **U48→U49**: 金融定价 → 实时风险状态 → 可审计决策链
- **U49→U50**: 独立误差相加 → 共享场景图迁移上界 → 单一坐标系 + 共模对冲
- **U50→U51**: 静态证书 → 流式声明证书 → 可审计、可许可、热力学有界的持续信任流
- **U51→U52**: 静态降级/冻结 → 中间件强制执行的容错运行时契约 + 主动容错控制
- **U52→U53**: 表格化诊断 + 手工重构 → 开放集故障检测 + 屏蔽式行为克隆 + 协同覆盖审计
- **U53→U54**: 自证式协同覆盖 + 二元恢复 → 真机标准试验台 + 跌倒分级 + 顺序认证 + 删失校正 + 硬件锚定来源
- **U54→U55**: 中心化一次性真机认证 → 持证智能体联邦 + 持续手眼标定互验 + 可认证避障 + 分布式 CBF + 标定偏移预警 + Isaac Sim gap 监测
- **U55→U56**: 单模态安全域 + 原子任务 + 联邦级共模界 → **轮足混合模态证书（$h_m$/$h_e$/可行性核 $\mathcal V_i$/滑移-沉陷界）+ 子任务契约分解（$D_\tau$/接口裕度/误差传播）+ 任务-能力匹配与能量预算 + 安全抢占再分解版本链 + 任务层共因界 + CertV12** → 从「认证单拍交互的联邦智能体」走向「在模态图与地形图上可拼接、在任务分解接口上可组合、在抢占再分解中可审计的轮足任务安全运行时」。
- **跨越**: U56 不是在 U55 上加一个规划层，而是把安全证书的**支撑集合**从「单拍安全域」扩展到「模态图 × 地形图 × 任务分解树 × 接口契约」：轮足模态切换使安全域不再单一，任务分解使证书必须可组合；模态可行性核与分解接口成为与传感器/标定同级的信任边界。最大风险从「跨智能体标定互验共模失效」升级为「分解器-地形图共模误分解叠加模态切换可行性核高估」，并通过异构源硬门控、硬件在环切换压力测、保守可行性核、不可挪用恢复预留与 CertV12 冻结降级来封堵。下一轮（U57）若灵感词给出「因果推断」「形式化验证」「数字孪生」「多机协同」，可从模态切换失效的因果归因、契约/分解的机器可验证化、地形-切换数字孪生预测性维护、跨机任务协同再分解进一步封堵这一风险。
<!-- ARTIFACT:END -->

