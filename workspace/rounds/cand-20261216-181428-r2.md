# 玄 · 

> 本文件由 xuen 维护：「想法区」「产物区」跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行.

<!-- IDEA:START -->
# 想法区 · U52（灵感词：手势识别 / 可扩展性）

> 灵感驱动研究循环 · 第 1 轮（2026-12-16）· 模拟人类研究者思考过程 · 承接 U51
>
> **直觉驱动**：U51 的最大风险是「热力学诱导的共模失效放大器」——破共模的机械锚点通道（~12.5 kJ/格）在热紧张时必被按「安全增益/焦耳」排序的贪心调度挤出；同时 U51 的证书是「每格一张扁平 CertV7 + 全局声明 DAG + 逐格全项验证」，机队、格子、手势/技能库一扩张就线性爆炸。本轮两个灵感词正好对准这两个死穴：
>
> 1. **手势识别 → 人是最便宜、最独立的锚点**：机器人自己的地图、SLAM、场景图共享同一套坐标与感知上游，共模失效无法自检；但人（操作员）通过「指点 / 确认 / 停止 / 选择」手势给出的指称，来自独立的视觉—动觉—接触通道，可用被动 RGB-D、可穿戴 IMU、接触力阵列实现，单次锚定 ~0.2 kJ（比机械臂锚点低约 60×）。手势因而是「社会—物理锚点」：既替代昂贵锚点，又把 U51 声明链里的 `Claim_AC` 锚点校验义务变成热预算内可高频执行的常规动作。代价是手势本身有歧义、遮挡、跨用户漂移，并可被重放/投影/诱导操作员欺骗——它必须作为「带置信集与独立来源审计的声明原子」进入证书体系，而不是被当成无条件真值。
> 2. **可扩展性 → 从「逐格证书」到「可组合证书代数 + 分层声明证明 + 自适应覆盖」**：U51 对每格全项验证、对每条声明链全遍历、在每支机队重复证明同一批声明，规模不经济。**可扩展性**要求：证书带「作用域」（格子集合 × 手势词表 × 机队 × 时间窗），经证书代数组合（合取 / 覆盖传输 / 手势提升 / 联邦扩展）；利用风险场在场景图度量下的 Lipschitz 连续性，只验证少量 ε-网代表格，把有效界减去 L̂·ρ 后传输给整个球；声明注册表升级为 Merkle-声明树，校验一条宏观声明只需 O(log|ℛ|)，叶子假设失效沿路径 O(log|ℛ|) 传播；跨机队用「根之根」联邦认证一次、多处复用。
>
> 两者有乘法效应：**手势提供廉价而近独立的锚点，可扩展性把一次锚定经覆盖传输放大到整个作用域**。没有手势，传输只能传播自指风险（共模仍在）；没有可扩展性，手势锚点只能逐格打补丁（成本仍线性）。U52 不再新增孤立验证层，而是把 U51 的「诚实不安全」改造为「可负担、可组合、按作用域诚实的可持续安全」，同时把「一次锚点错误被放大」明确列为新的头号风险来约束。
>
> **问题归纳**（继承 U51 定义 126–132、U50 定义 120–125）:
> 1. **锚点热成本挤出**：Claim_AC 12.5 kJ/格 vs 廉价自检 <2 kJ/格，热紧张时贪心调度必然挤掉唯一破共模的锚点（U51 R465）。
> 2. **证书不可组合**：CertV7 是格子级单体证书，不能表达「这 50 个相邻格子共享一次锚定」「跨机队复用同一组声明」，昂贵验证成本随 |Φ| 线性增长。
> 3. **声明链全局耦合**：ChainValid 需遍历声明链且无法安全缓存；声明数/机队数增长时校验与失效传播都是线性开销；缺少可复用的宏观承诺来聚合一个声明子树。
> 4. **风险场平滑性未利用**：相邻格子共享场景图与风险结构，却逐格重复最贵的检查；没有「验证代表 + 传输界」机制。
> 5. **开集手势/技能库不可扩展**：新增手势或新用户需全量重认证，缺原语—语法组合与跨用户校准声明。
> 6. **人机授权缺语义接地**：HRC 授权只看数值，不看人是否通过手势明确了「这个物体 / 这个动作」，难以抵抗语义层共模。
>
> **解法构想**:
> - **I521 GestureAnchor 手势锚点**：手势事件 g=(t,s,a,π,prov,liveness)，用 split/online conformal 只接受单例预测集，强制物理接地（指点射线与实体几何相交或接触力）与来源独立性（不与场景图/SLAM 共享上游），生成带置信度与独立审计的锚点声明原子；热成本 ~0.2 kJ。
> - **I522 ComposableCertificate 可组合证书代数**：证书带作用域 σ=(Φ,V,F,I)，原子（CertV7 / Claim / GestureAnchor）经营算子 ∧、Trans_ρ、Lift_g、Federate_F、Weaken_Δ 组合；每条算子附可靠性条件，并对作用域施加上限 K_max 与锚点法定人数 q。
> - **I523 HierarchicalClaimTree 分层声明证明**：声明注册表做 Merkle-声明树，叶子承诺完整声明与假设，内部节点聚合「合取陈述 + 假设承诺 + 有效位」，根带 epoch 与法定签名；宏观声明一次包含证明 O(log|ℛ|)，叶子假设失效 O(log|ℛ|) 传播；跨机队根之根联邦认证。
> - **I524 AdaptiveCover 自适应覆盖与序贯验证**：利用场景图度量 d_G 下的 L-Lipschitz 风险场构造 ε-网代表集 C；只对 C 做昂贵验证，用阈值 θ_rec − L̂ρ − c_βσ_Lρ 传输到半径 ρ 的球；用分支定界 + 序贯检验（置信序列/SPRT）把预算集中到高风险区域，手势锚点作高优先级种子。
> - **I525 GestureGrammar 手势语法与开放词表**：原语手势 p 各带 gesture claim；复合手势按语法组合声明，无需重认证；新用户/新词通过少量校准声明 + 手势嵌入的在线 d_ST 迁移界扩展；`stop` 默认安全，`select/confirm` 需锚点有效。
> - **I526 CertV8 流式可组合证书**：CertV8 绑定作用域，组合有效 ∧ 手势锚定 ∧ 分层声明有效 ∧ 覆盖有效 ∧ 热预算 ∧ 新鲜度；过期条件含锚点独立性/活性失效、Lipschitz 常数失配、覆盖半径漂移、根 epoch 过期。
> - **I527 AnchorQuorum 锚点法定人数与爆炸半径控制**：大作用域需 q 个来源不交的独立锚点，作用域上限 K_max；传输链每跳额外扣除裕度；单锚点被欺骗时受影响格子 ≤ K_max，假证书需 q 个锚点同时失效。
>
> **形式化定义**（U52 定义 133–140，继承 U51 定义 126–132，U50 定义 120–125，U49 114–119，U48 114–119，U47 108–113）
>
> **定义 133（手势锚点事件与独立性）**：手势事件 g = (t, s, a, π, p, prov, ν)，其中 s 为指称（指点射线 r_s=(o,u)∈ℝ³×S² 或接触点 x_s∈ℝ³），a∈𝒜={stop, confirm, select, reject, point, …} 为意图，π∈Δ(𝒜) 为识别器后验，p=max_a π(a)，prov=(Ω_g, u_signer, κ_calib, hash) 为来源证明（模态集合、签署人、校准版本、来源哈希），ν 为活性 nonce。称 s 物理接地 Phys(s) 当且仅当它来自实体测量（深度射线与真实几何求交、接触力、可穿戴 IMU 指向），且不经由机器人渲染的 UI 回路。来源独立谓词：
> $$\mathrm{Indep}(g,\phi) \triangleq \Omega_g \cap \Omega_{robot}(\phi)=\emptyset \;\land\; \mathrm{Phys}(s) \;\land\; \text{无与 } \mathrm{CertV7}(\phi) \text{ 共享的上游估计器}.$$
> 手势残差与有效谓词：
> $$r_G(g,\phi)=\min_{o\in O_\phi}\big[d_{proj}(s,o)+\lambda_a\,\mathbb 1\{a\not\models \mathrm{Afford}(o)\}\big],$$
> $$\mathrm{GValid}(g,\phi)\triangleq \mathrm{Indep}(g,\phi)\land \mathrm{Live}(\nu)\land (|\mathcal C_g(\pi)|=1, \hat a\in\mathcal C_g)\land r_G(g,\phi)\le \delta_g,$$
> 其中 $\mathcal C_g$ 为 split/online conformal 手势预测集（覆盖水平 1−α），$\hat a$ 为预测意图。手势锚点热成本 $C_{gesture}\approx 0.2\ \mathrm{kJ}$，比 $C_{anchor}\approx12.5\ \mathrm{kJ}$ 低约 60×。
>
> **定义 134（可组合证书与作用域）**：证书 $\mathrm{CertV8}=(A,E,\sigma,\theta,\tau)$，作用域 $\sigma=(\Phi_\sigma,V_\sigma,F_\sigma,I_\sigma)\subseteq \Phi\times\mathcal V\times\mathcal F\times\mathcal I$（格子集合、手势词表、机队集合、时间窗）、有效阈值 $\theta$、有效时刻 $\tau$。原子 $A_i=(\mathrm{stmt}_i,\mathrm{scope}_i,\theta_i,\mathrm{assump}_i,\mathrm{cost}_i)$，可为 CertV7 格子证书、Claim 叶子或 GestureAnchor。组合表达式 $E$ 由算子构成：
> - $\land$（合取）：$\sigma=\sigma_1\cap\sigma_2,\ \theta=\min(\theta_1,\theta_2),\ \mathrm{assump}=\mathrm{assump}_1\cup\mathrm{assump}_2$；
> - $\mathrm{Trans}_\rho$（覆盖传输）：由代表格 $\phi_c$ 的证书扩展到 $B_{d_G}(\phi_c,\rho)\cap\sigma$，$\theta'=\theta-\hat L_t\rho-c_\beta\hat\sigma_L\rho$；
> - $\mathrm{Lift}_g$（手势提升）：由 $\mathrm{GValid}(g,\phi_{ref})$ 扩展到 $\{\phi\in\sigma:r_G(g,\phi)\le\delta_g\}$，界由 conformal 覆盖水平给出；
> - $\mathrm{Federate}_F$（联邦扩展）：在机队 $F$ 上复用已签名宏观声明，须满足局部假设兼容谓词；
> - $\mathrm{Weaken}_\Delta$（松弛）：$\theta\mapsto\theta-\Delta$。
>
> 证书可靠性不变量：若 $t$ 时刻所有原子成立且各算子条件满足，则 $\forall\phi\in\Phi_\sigma:\ R_t(\phi)\le\theta$。组合验证成本
> $$C_{ver}^{8}(\sigma)=\sum_{i}C_{ver}(A_i)+|\Phi_\sigma|c_{mem}+|E|c_{op}+c_{proof}\cdot k\log|\mathcal R|+c_{gesture}|\mathcal G_\sigma|,$$
> 其中 $k$ 为引用的宏观/叶子声明数，$c_{mem}$ 为便宜的归属与新鲜度检查。
>
> **定义 135（Lipschitz 风险场与覆盖传输）**：场景图度量取 WL 子树核诱导距离 $d_G(\phi,\phi')=\sqrt{k(G_\phi,G_\phi)+k(G_{\phi'},G_{\phi'})-2k(G_\phi,G_{\phi'})}$。风险场 $R_t(\phi)$ 关于 $d_G$ 为 L-Lipschitz：$|R_t(\phi)-R_t(\phi')|\le L\,d_G(\phi,\phi')$。覆盖集 $C\subseteq\Phi_\sigma$ 的覆盖半径为 $\rho(C)=\max_{\phi\in\Phi_\sigma}\min_{c\in C}d_G(\phi,\phi_c)$。若对每个 $c\in C$ 有 CertV7(c) 有效且
> $$\hat R_t^{UB}(c)\le\theta_{rec}-\hat L_t\rho(C)-c_\beta\hat\sigma_L\rho(C),$$
> 则对所有 $\phi\in\Phi_\sigma$ 有 $R_t(\phi)\le\theta_{rec}$（高概率）。给定内在倍增维 $d_{int}$，覆盖数 $N(\rho)\le C_0(\mathrm{diam}/\rho)^{d_{int}}$，故昂贵检查数 $|C|$ 可与 $|\Phi_\sigma|$ 解耦：可扩展性比 $S=|\Phi_\sigma|/(|C|+k\log|\mathcal R|)$。要求在线估计 $\hat L_t\ge L$ w.p. $1-\delta/2$，否则 fail-closed。
>
> **定义 136（分层声明证明：Merkle-声明树与联邦根）**：声明注册表 $\mathcal R$ 组织为平衡二叉树。叶哈希 $h_i=H(\mathrm{Claim}_i\,\|\,\mathrm{commit}(\mathrm{assumptions}_i))$；内部节点
> $$h_M=H(h_L\|h_R\|\mathrm{AggAssump}(M)\|\mathrm{AggFlag}(M)),\quad \mathrm{AggFlag}(M)=\bigwedge_{j\in\mathrm{leaves}(M)}\mathrm{flag}_j,$$
> 根 $R_{\mathcal R}$ 带单调 epoch $e$ 与注册表法定签名；宏观声明 $M$ 可被作用域直接引用。验证者检查：(a) 叶/宏观项与承诺一致；(b) 路径哈希重算等于 $R_{\mathcal R}$；(c) 路径聚合有效位为真；(d) $e\ge e_{min}(\mathrm{freshness})$；(e) 动态假设按叶重新判定。包含证明与失效传播复杂度均为 $O(\log|\mathcal R|)$。跨机队设联邦根 $R_{fed}=\mathrm{MerkleRoot}(\{R_{\mathcal R}^{F}\}_{F\in\mathcal F})$，联邦签名认证后跨机队验证 $O(\log|\mathcal R|+\log|\mathcal F|)$，替代逐机队重验全部声明。
>
> **定义 137（手势语法、开放词表与跨用户校准）**：原语集 $P$，语法 $g::=p\mid\mathrm{seq}(g_1,g_2)\mid\mathrm{cond}(g_1,g_2,b)$。每个原语 $p$ 携带手势声明
> $$\mathrm{Claim}^g_p=\big(\mathrm{stmt}:R^{gesture}(p)\le\theta_p,\ \mathrm{assump},\ \mathrm{oblig}:\text{校准集 conformal 检验},\ \mathrm{cost}:c_{gesture},\ \mathrm{license}\big).$$
> 复合手势的声明由证书代数组合（风险界取和 + 复合误差，安全动作取各原语安全包络之交）。新增手势若可由已认证原语在合法语法内表达，则无需新校准；新用户 $u$ 仅需少量校准声明，跨用户迁移界由手势嵌入分布的在线散度 $\hat d_{ST}^g(u,u_0)$ 与 U51 定义 127 的 $R_t^{UB}$ 给出：$R^{gesture}_u\le \hat R_{u_0}+\hat d^g_{ST}+\hat\lambda^*+c_\beta\hat\sigma$。安全原语 `stop` 默认有效，`select/confirm` 必须携带有效锚点原子。
>
> **定义 138（自适应证书覆盖与序贯验证）**：以覆盖树节点球 $B(\phi_c,\rho)$ 为搜索单元，风险包络 $U(B)=\hat R_t^{UB}(\phi_c)+\hat L_t\rho$。按 $U(B)$ 最大优先展开：若 $U(B)\le\theta_{rec}$，接受并传输；若 $U(B)>\theta_{rec}$ 且预算允许，先对中心做序贯验证（任意时有效置信序列 / SPRT），接受则传输，拒绝则冻结球并按 $\rho/2$ 分裂为子球；预算耗尽则冻结未决球。访问节点数 $|V_t|$ 在高风险集测度受控时满足 $|V_t|\le O((\mathrm{diam}/\rho)^{d_{int}}\log(1/\delta))$，且自适应地把预算集中到风险最高区域。手势事件把被指称簇直接作为高优先级种子（经 Lift_g），跳过该簇的昂贵逐格检查。
>
> **定义 139（流式证书 v8——手势锚定·可组合·联邦）**：对作用域 $\sigma$，
> $$\mathrm{CertV8}(\sigma,t)=\mathrm{ComposedValid}(\sigma,t)\land\mathrm{Anchored}(\sigma,t)\land\mathrm{HierChainValid}(\mathcal R,t)\land\mathrm{CoverValid}(\sigma,C,t)\land\Theta_{th}(t)>C_{ver}^{8}(\sigma)\land\mathrm{Fresh}(\sigma,t)>\theta_{fresh},$$
> 其中 $\mathrm{Anchored}(\sigma,t)$ 要求存在有效锚点集 $G_\sigma$（经 $\mathrm{Lift}_g$ 覆盖 $\sigma$，且 $|G_\sigma|\ge q(\sigma)$ 个来源不交锚点）；$\mathrm{CoverValid}$ 要求 $\rho(C)\le\rho_{max}$ 且 $\hat L_t\rho(C)\le\theta_{rec}-\hat R_t^{UB}(c)$。过期条件 = 叶 CertV7 过期 ∨ 宏观/叶假设失效或根 epoch 过期 ∨ 手势独立性/活性失效或被欺骗 ∨ $\hat L_t$ 低于实测敏感度（Lipschitz 失配）∨ 覆盖半径漂移超限 ∨ 热余量不足 ∨ 新鲜度不足。过期即冻结作用域内格子并进入最小安全模式。
>
> **定义 140（锚点法定人数与爆炸半径）**：对作用域 $\sigma$ 定义法定人数 $q(\sigma)=\lceil c_q\log|\Phi_\sigma|\rceil$（且 $q\ge2$ 当 $|\Phi_\sigma|>K_{max}/2$），来自 $q$ 个来源证明两两不相交的独立锚点；作用域上限 $|\Phi_\sigma|\le K_{max}$；传输链长 $\ell$ 时额外扣减 $\ell\hat L_t\rho$ 作为衰减裕度。定义单锚点 $g$ 的爆炸半径 $B(g)=\{\phi:\mathrm{CertV8}(\phi)\text{ 的证明依赖 }g\}$。在 $q$ 锚点来源独立且各自误判率 $\le\alpha_g$ 下，单锚点被欺骗影响 $|B(g)|\le K_{max}$ 格，单锚点导致整个作用域假证书的概率 $\le\alpha_g^{q}$。
>
> **复杂度分析**: 手势锚点推理 O(1)/事件（~5ms，~0.2 kJ）；覆盖集构造 O(|Φ|·d_G)（可增量/近似最近邻加速）；覆盖传输 O(|C|+|E|)；自适应覆盖搜索 O(|V_t|)；Merkle-声明树单条宏观声明验证 O(log|ℛ|)，失效传播 O(log|ℛ|)，批量更新分摊 O(1)/叶；联邦根验证 O(log|ℛ|+log|F|)；在线 d_ST 与蒸馏继承 U51。昂贵验证数由 O(|Φ|) 降至 O(|C|)，总成本 O(|Φ| c_mem + |C| C_ver + k log|ℛ|)。
>
> **风险**: 手势歧义/遮挡与跨用户漂移；手势通道可欺骗（重放、投影、诱导）导致「伪独立」；Lipschitz 常数估计不足；覆盖半径随场景漂移膨胀；Merkle 宏观声明遮蔽叶子假设；序贯检验误判；声明树/联邦分叉。
>
> **最大风险**: **可扩展性引入的组合放大与社会—语义锚点失效**——手势锚点把人（易歧义、可被欺骗/诱导、跨文化差异）变成新的单点信任根，而证书代数、覆盖传输、分层宏观声明与联邦认证又会把单次错误锚点或单个叶子假设失效沿作用域放大，造成跨机队的级联假安全。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 52. 具身迭代验证证书市场 · Embodied Iterative Validation Certificate Market · UniBot-V1 标准机 · CertV8 具身迭代证书 · OpportunisticEmbodiedAnchor 机会式具身锚点 · CoverageDebtTracker 覆盖债务追踪 · AnytimeValidEvidence 任意时有效证据 · CEGISFalsifierLoop 反例引导迭代验证 · ActiveProbeScheduler 主动探针调度器

**动机**: U51 把证书变成「带声明链、带热力学有效期、可在线进化的流式法律文档」，却把最大风险暴露为**热力学诱导的共模失效放大器**：锚点通道（Claim_AC，~12.5 kJ/格）是破共模的唯一手段，但「安全增益/焦耳」贪心调度必然在热紧张时用廉价自洽检查把它挤出，导致系统「诚实地不安全」、机队频繁冻结。本轮两个灵感词给出结构性破局：**机器人**让验证回到身体本身——正常抓取/推拉/行走产生的本体感觉、接触力、IMU 与场景图预测的物理后果比对，是独立于语义管线的近零边际成本锚点；**迭代验证**让验证从一次性快照变成 CEGIS 式「找反例—补约束—再验证」闭环，并用任意时有效 e-process 控制可选停止/自适应调度下的统计误判。核心转向：U52 不再增加昂贵检查，而是**把锚点从「额外机械运动」变成「任务副产物」，把证书从「单次验证的布尔与」变成「覆盖债务 + 反例残差 + 任意时证据的迭代不动点」**——从「诚实地不安全」走向「用身体持续证伪、用迭代收紧、用覆盖债务诚实标注无证据区」。

**符号继承**: U51 具身相关继承：场景图 $G(\phi)$、在线 $d_{ST}$、迁移上界 $R_t^{UB}(t)$、声明 Claim/注册表 $\mathcal R$/依赖 DAG、ChainValid、热力学预算 $\Theta_{th}(t)$、验证成本 $C_{ver}(\phi)$、优先级 $w_{pri}$、CertV7、Freshness、在线蒸馏回放池 $B_t$；U50/U49/U48/U47 同前。新增：具身物理观测 $y_e^{\text{phys}}$、场景图物理预测 $f_{SG}$、具身残差 $r_e$、具身锚点事件 $A_e$、访问倾向 $p_t$、IPS 权重 $w_e$、有效样本量 $\mathrm{ESS}$、覆盖债务 $D_{cov}$、诚实未验证域 $\mathcal U_t$、e-factor $e_e$、e-process $E_t$、$H_0(\phi)$、反例搜索者 $\mathrm{Falsifier}$、物理可行扰动集 $Z_{\text{phys}}$、违例泛函 $V(C,z)$、细化算子 $\mathrm{Refine}$、迭代缺口 $\mathrm{IterGap}$、ε-验证不动点、主动探针动作集 $\mathcal A_{\text{probe}}$、信息增益 $\mathrm{IG}(a)$、安全保留预算 $\Theta_{\text{reserve}}$、CertV8。

### 形式化定义（U52 定义 133–141，继承 U51 定义 126–132，U50 120–125，U49 114–119，U48 114–119，U47 108–113）

**定义 133（具身锚点观测与残差）**: 正常任务片段 $e$ 在时刻 $t$ 执行动作 $a_e$，同时产生物理通道观测
$$y_e^{\text{phys}}=(y^{\text{prop}},y^{\text{contact}},y^{\text{imu}},y^{\text{wrist}})\in\mathbb R^{d_y},$$
例如关节编码器/力矩、夹爪力/触觉阵列、基座 IMU、腕部相机深度与光流。场景图 $G_t$ 通过几何/语义/物理先验预测该动作的物理后果
$$f_{SG}(a_e;G_t)=(\hat p_{\text{contact}},\hat F_{\text{contact}},\hat\tau,\hat T_{\text{wrist}}).$$
具身残差与锚点事件定义为
$$r_e=\|W_e(y_e^{\text{phys}}-f_{SG}(a_e;G_t))\|_\infty,\qquad A_e=\mathbf 1\{r_e>\delta_e(\phi_e)\},$$
其中 $W_e$ 为按噪声尺度归一化的量纲矩阵，$\delta_e$ 可按格/任务类型自适应（如 3σ 标定阈值）。由于动作 $a_e$ 本就要执行，**边际热成本**仅传感读取与残差计算：
$$C_{\text{emb}}(e)=c_{\text{read}}\cdot|y_e^{\text{phys}}|+c_{\text{cmp}}\approx0.05\text{–}0.2\ \mathrm{kJ/任务}.$$
对照 U51 机械臂锚点 $C_{\text{anchor}}\approx12.5$ kJ/格，降低约两个数量级。关键独立性假设：物理模态的测量/标定路径与语义场景图管线不共享同一失效源；若共享（如负载模型错误同时污染预测与力矩补偿），锚点独立性失效，需跨模态交叉校验与周期外部标定（R467）。

**定义 134（机会式采样、IPS 与有效样本量）**: 任务调度/回放策略产生已知访问倾向
$$p_t(\phi,a\mid\mathcal F_{t-1})=\mathbb P(\text{本周期访问格 }\phi\text{ 并执行动作 }a\mid\mathcal F_{t-1})>0.$$
对落在 $\phi$ 的具身锚点事件赋予逆倾向权重
$$w_e=\operatorname{clip}\!\left(\frac{1}{p_t(\phi_e,a_e\mid\mathcal F_{t-1})},w_{\min},w_{\max}\right).$$
IPS 失败率估计与有效样本量为
$$\hat R_\phi^{\text{IPS}}=\frac{\sum_{e:\phi_e=\phi}w_eA_e}{\sum_{e:\phi_e=\phi}w_e},\qquad
\mathrm{ESS}_\phi=\frac{\left(\sum_{e:\phi_e=\phi}w_e\right)^2}{\sum_{e:\phi_e=\phi}w_e^2}.$$
正性条件 $p_t\ge p_{\min}>0$；当任务分布使某些动作/区域永远不被访问时，IPS 无定义，必须由定义 135 记为覆盖债务并触发主动探针或拒绝部署。为处理倾向模型错设，工程上可进一步采用双重稳健 AIPW 估计（风险 R470）。

**定义 135（覆盖债务与诚实未验证域）**: 对格 $\phi$ 与锚点集合 $\mathcal A_t$，定义覆盖半径、ε-邻域计数与覆盖债务
$$r^{\text{cov}}(\phi,t)=\max_{x\in\phi}\operatorname{dist}(x,\mathcal A_t),\qquad
N_\varepsilon(\phi,t)=\#\{\text{ε-分离锚点邻域覆盖 }\phi\},$$
$$D_{cov}(\phi,t)=\alpha\max\!\left(0,1-\frac{\mathrm{ESS}_\phi(t)}{n_{\min}}\right)
+(1-\alpha)\max\!\left(0,1-\frac{r^{\text{req}}}{r^{\text{cov}}(\phi,t)+\epsilon_0}\right)
+\gamma_{\text{unv}}\mathbf 1\{N_\varepsilon(\phi,t)=0\}.$$
其中 $\alpha\in(0,1)$。诚实未验证域
$$\mathcal U_t=\{\phi:D_{cov}(\phi,t)>\theta_{debt}\}.$$
$\mathcal U_t$ 中的格子可选择冻结，或由定义 139 的主动探针补证；**不得**仅凭场景图自洽/MMD 等廉价检查签发 CertV8。这是对 U51「诚实过期」的升级：从整机停摆变为**局部、可解释、可补证的诚实未验证域**。

**定义 136（任意时有效证据过程）**: 对格 $\phi$ 的安全声明，取过滤 $(\mathcal F_t)$。将风险阈值事件离散化为伯努利失败指标 $X_e\in\{0,1\}$（由具身残差告警、验证失败或仿真反例转化），零假设为不安全
$$H_0(\phi):R_t(\phi)>\theta_{rec}\quad\Longleftrightarrow\quad p\ge\theta_{rec}.$$
取安全替代 $p_1<\theta_{rec}$（固定或对先验 $\Pi(dp_1)$ 混合）。单步 e-factor 与累积 e-process 为
$$e_e=\frac{p_1^{X_e}(1-p_1)^{1-X_e}}{\theta_{rec}^{X_e}(1-\theta_{rec})^{1-X_e}}
\quad\text{或}\quad e_e=\int\frac{p_1^{X_e}(1-p_1)^{1-X_e}}{\theta_{rec}^{X_e}(1-\theta_{rec})^{1-X_e}}\Pi(dp_1),$$
$$E_\phi(t)=\prod_{i\le t}e_i.$$
若 $X_i$ 是在 $\mathcal F_{i-1}$ 可预测的自适应采样/检查调度下得到，且 $\mathbb E_{H_0}[e_i\mid\mathcal F_{i-1}]\le1$，则 $E_\phi(t)$ 在 $H_0$ 下为非负上鞅，Ville 不等式给出任意时保证
$$\mathbb P_{H_0(\phi)}\!\left(\exists t\ge0:E_\phi(t)\ge\frac{1}{\delta_\phi}\right)\le\delta_\phi.$$
因此「随时看、按需查、按覆盖债务选格子」的选择性检查不会膨胀误判率。声明链 $\mathcal C=\{C_1,\dots,C_m\}$ 分配 $\delta_i$（$\sum_i\delta_i\le\delta_{\text{total}}$），链级联合假安全概率由联合界控制：
$$\mathbb P\big(\exists i:E_{C_i}(t)\ge1/\delta_i\text{ 且 }H_{0,i}\big)\le\sum_i\delta_i.$$
非平稳漂移下需窗口化重启/alpha-spending 或条件校准的 e-process（见 R468）；此时旧证据按定义 141 的 Freshness/重置规则处理。

**定义 137（反例引导迭代验证算子）**: 证书状态 $C_k=(G_k,\pi_k,H_k,E_k)$ 分别表示场景图、策略、声明约束/假设集、证据集。物理可行扰动集
$$Z_{\text{phys}}(\Theta_{th})=\{z: z\text{ 满足动力学约束、热预算 }\Theta_{th}\text{、安全包络与传感器可实现性}\}.$$
违例泛函 $V(C,z)\ge0$ 可综合场景图物理残差、迁移界超阈、语义冲突、策略失败概率下界缺口等：
$$V(C,z)=\max\left\{\frac{r_z}{\delta_e},\ \frac{R_t^{UB}(z)-\theta_{rec}}{\theta_{rec}},\ \frac{c(G_z)}{\dots},\ \frac{\ell(\pi,z)-\theta_{\ell}}{\theta_{\ell}}\right\}_+.$$
反例搜索者求 $z_k^*\approx\arg\max_{z\in Z_{\text{phys}}(\Theta_{th})}V(C_k,z)$（数字孪生对抗 rollout、历史尸检回放、场景图扰动、具身残差回放、物理参数扰动）。迭代
$$C_{k+1}=\mathrm{Refine}(C_k,z_k^*),$$
其中 Refine 将 $z_k^*$ 加入验证/训练集、收紧声明约束、扩充场景图覆盖、更新复原策略或收紧迁移界。停机：$V(C_k,z_k^*)\le\varepsilon_k$（ε-验证）或 $k=K_{\max}$/预算耗尽。残余迭代缺口
$$\mathrm{IterGap}(C,K)=\min_{0\le k\le K}\max_{z\in Z_{\text{phys}}(\Theta_{th})}V(C_k,z).$$
证书必须报告 $(K,\mathrm{IterGap},\{hash(z_j^*)\})$ 与反例消解状态；存在未消解反例时 $\mathrm{NoOpenCounterexample}=0$。

**定义 138（ε-验证不动点）**: 记 $T(C)=\mathrm{Refine}(C,\mathrm{Falsifier}(C))$。若
$$\max_{z\in Z_{\text{phys}}(\Theta_{th})}V(C^*,z)\le\varepsilon,$$
则称 $C^*$ 为 ε-不动点。约束偏序下每次成功 Refine 使未覆盖反例集单调收缩：$Z_{\text{open}}(C_{k+1})\subseteq Z_{\text{open}}(C_k)$。若 $Z_{\text{phys}}$ 存在有限 ε-网且每次 Refine 至少消除半径 $\rho$ 的反例球，则 $K=O(\log(1/\varepsilon)/\log(1/(1-\rho)))$ 可达 ε-验证；这些假设不成立时只能如实报告 IterGap 并拒绝签发 CertV8，**不得把近似反例搜索伪装成形式化证明**。

**定义 139（主动探针的信息/焦耳调度）**: 对 $\phi\in\mathcal U_t$，候选低能耗探针动作 $a\in\mathcal A_{\text{probe}}(\phi)$（轻触、按压、慢抬、腕部旋转、基座微移、光照变化观测等）。信息增益
$$\mathrm{IG}(a)=I(\theta_{\text{safety}};Y(a)\mid\mathcal F_{t-1}),$$
其中 $\theta_{\text{safety}}$ 为隐藏失效/证书参数或声明假设状态（可用后验熵减、风险方差下降或 e-process 对数增长率近似）。调度器解
$$a^*=\arg\max_{a}\frac{\mathrm{IG}(a)}{C_{\text{probe}}(a)}\quad
\text{s.t.}\quad\sum_{a\in\text{Selected}}C_{\text{probe}}(a)\le\Theta_{th}(t)-\Theta_{\text{reserve}},$$
且 $\Theta_{\text{reserve}}$ 为覆盖盲区专用安全保留预算，不可被常规廉价检查挤占。被动具身锚点不消耗探针配额；主动探针仅在 $D_{cov}>\theta_{debt}$ 或反例集中时触发，目标是用最小物理能量补齐 ε-net 覆盖。

**定义 140（具身声明示例）**:
- **Claim_EA（Embodied Anchor）**：`stmt="∃ 正常任务片段 e 使物理独立残差 r_e>δ_e ⇒ 场景图在 φ_e 存在共模失效"`；`assumptions={物理模态与语义场景图管线测量独立, 传感器/力模型标定有效, 接触模型有效}`；`proof_obligation={ESS_φ≥n_min, 覆盖半径≤r_req, E_φ≥1/δ_φ, 无未消解残差告警}`；`thermal_cost=c_read·n_events≈0.05–0.2 kJ/任务`；`license=FRAND`；`expiry_policy=标定失效∨覆盖债务超阈∨残差告警未消解 → 即时失效`。
- **Claim_IV（Iterative Validation）**：`stmt="IterGap(C,K)≤ε ⇒ 残余风险≤θ"`；`assumptions={Z_phys 覆盖物理扰动, Falsifier 达到 ε_F-近似最大化, Refine 保真且不丢约束}`；`proof_obligation={ε-net 覆盖证书, 无未消解反例, 迭代预算未耗尽}`；`thermal_cost=K·C_falsify`（可在机外数字孪生执行，物理探针能量另计）；`license=专有`；`expiry_policy=发现新未消解反例∨分布漂移使 Z_phys 改变 → 即时失效`。
- **Claim_CM（Physical Common-Mode）**：`stmt="多模态物理残差一致性失败 ⇒ 感知管线共模失效"`；`assumptions={跨模态误差条件不相关, 观测时间同步}`；`proof_obligation={跨模态一致性检验, 周期性外部基准}`；`thermal_cost≈0.1 kJ/任务`；`license=FRAND`。
- **Claim_AB（Active Probe Budget）**：`stmt="主动探针按 IG/C 分配且保留 Θ_reserve ⇒ 覆盖债务可在预算内下降"`；`assumptions={信息增益代理与真实后验一致, 探针动作安全}`；`proof_obligation={IG 校准误差界, 预算审计}`；`thermal_cost=探针物理能量`；`license=FRAND`。

声明注册表 $\mathcal R$ 维护依赖 DAG：`Claim_TB → Claim_EA`（迁移界依赖具身锚点校验），`Claim_EA → Claim_CM`（锚点独立性依赖物理共模检验），`Claim_IV → Claim_EA/Claim_TB`（迭代验证覆盖锚点与迁移界约束），`Claim_AC` 保留但降级为覆盖盲区/非接触任务的备选声明。新反例可生成/收紧声明，注册时拓扑排序禁止循环（继承 R461）。

**定义 141（具身迭代证书 v8）**:
$$\mathrm{CertV8}(\phi,t)=\mathrm{CertV7}(\phi,t)\land \mathrm{AnytimeValid}(\phi,t;\delta_\phi)\land D_{cov}(\phi,t)\le\theta_{debt}\land \mathrm{IterGap}(\phi,K)\le\varepsilon_C\land \mathrm{NoOpenCounterexample}(\phi,t),$$
其中 $\mathrm{AnytimeValid}(\phi,t;\delta_\phi)\triangleq E_\phi(t)\ge1/\delta_\phi$。过期条件
$$\text{Expired}_{V8}=\text{Expired}_{V7}\ \lor\ E_\phi(t)<1/\delta_\phi\ \lor\ D_{cov}>\theta_{debt}\ \lor\ \mathrm{IterGap}>\varepsilon_C\ \lor\ \exists\text{UnresolvedCounterexample}.$$
仅满足 CertV7 而不满足 CertV8 的格子进入 $\mathcal U_t$，显式标记为「诚实未验证域」并可选择局部冻结或主动探针补证；不允许静默部署。关键：CertV8 的锚点校验义务不再依赖 12.5 kJ 机械臂动作，正常任务接触即满足大部分 Claim_EA 义务，从而消解 U51 命题 37 的挤出陷阱（除覆盖盲区与非接触任务）。

### 算法 U52-EIVCM（Embodied Iterative Validation Certificate Market）

```python
# ── CLOOP 竞赛环（双周；裁判端运行）── 继承 U51，额外产出：
# 每数据入市新增列：embodied_residual_stats, ips_weight, ess,
# coverage_debt, e_value, iter_gap, counterexample_hashes, probe_energy

# ── DLOOP 部署环（旗舰机队；具身迭代证书 v8）──
def U52_EIVCM_deployment_loop(fleet_F, Map, M_bus, human_oversight, t_cycle):
    # 0. 热力学状态更新（定义 130，继承 U51）
    Map.update_thermal_state(fleet_F.power_logs, dt=Map.cycle_dt)
    Theta_th = Map.thermal_budget()

    # 1. 流式场景图 + 在线迁移上界刷新（U51 定义 126–127）
    for phi in Map.deployable_cells():
        G_delta = SceneUnderstandDelta(fleet_F.sensor_stream(phi))
        Map.update_scene_graph_online(phi, G_delta, gamma=Map.gamma)
        Map.d_ST[phi] = Map.online_transfer_divergence(phi)
        Map.R_t_UB[phi] = Map.online_transfer_bound(phi)
        Map.kappa[phi] = Map.kappa0 * exp(-Map.lambda_T * Map.d_ST[phi])

    # 2. 任务内具身锚点采集与 IPS/e-process 更新（定义 133–136）
    #    注意：正常任务执行与锚点采集是同一次物理动作，不额外运动
    for task in Map.active_tasks():
        for e in ExecuteDeploymentOnline(fleet_F, task, Map, t_cycle):
            y_phys = e.physical_obs            # prop/contact/imu/wrist
            f_sg   = Map.predict_physical(task.phi, e.action)   # 定义 133
            r_e    = norm_inf(Map.W[task.phi] @ (y_phys - f_sg))
            A_e    = 1.0 if r_e > Map.delta_e(task.phi) else 0.0
            p_t    = Map.visitation_propensity(task.phi, e.action)
            w_e    = clip(1.0 / max(p_t, Map.p_min), Map.w_min, Map.w_max)
            Map.record_embodied_anchor(task.phi, e, r_e, A_e, w_e)
            Map.update_ess(task.phi, w_e)                     # 定义 134
            Map.update_eprocess(task.phi, A_e, w_e)           # 定义 136
            Map.update_coverage_debt(task.phi)                # 定义 135
            if A_e and not Map.counterexample_exists(task.phi, e):
                Map.add_counterexample(task.phi, from_embodied=e)

    # 3. 覆盖债务审计：列出诚实未验证域（定义 135）
    unvalidated = [phi for phi in Map.deployable_cells()
                   if Map.coverage_debt[phi] > Map.theta_debt]

    # 4. 主动探针补证：仅覆盖盲区，按 IG/焦耳 + 安全保留预算（定义 139）
    probe_budget = max(0.0, Theta_th - Map.theta_reserve)
    for phi in sorted(unvalidated, key=lambda p: -Map.coverage_debt[p]):
        for a in Map.plan_active_probes(phi, probe_budget) if probe_budget > 0 else []:
            y = ExecuteSafeProbe(fleet_F, phi, a)             # 低力/低能耗
            Map.record_embodied_anchor(phi, a, Map.residual(phi, a, y),
                                       1.0, 1.0)
            probe_budget -= Map.C_probe(a)
            Map.log_probe_energy(phi, a, Map.C_probe(a))
        if Map.coverage_debt[phi] > Map.theta_debt:
            Map.mark_honest_unvalidated(phi, reason="coverage_debt")

    # 5. 反例引导迭代验证环（定义 137–138）
    for phi in Map.deployable_cells():
        C_k = Map.cert_state(phi)
        for k in range(Map.K_max):
            z_star = Map.falsifier_search(phi, C_k, Theta_th,            # argmax V
                                          sources=["digital_twin", "autopsy",
                                                   "frontier", "embodied_residuals"])
            violation = Map.evaluate_violation(phi, C_k, z_star)
            Map.log_counterexample_candidate(phi, k, z_star, violation)
            if violation <= Map.epsilon_iter:
                Map.mark_eps_validated(phi, k, gap=violation)
                break
            C_k = Map.refine_certificate(phi, C_k, z_star)              # Refine
            Map.add_open_counterexample(phi, z_star) if not Map.resolved(z_star) else None
        else:
            Map.mark_iter_gap(phi, Map.iter_gap(phi))                   # 如实报告

    # 6. 具身迭代证书 v8 判定（定义 141）
    for phi in Map.deployable_cells():
        cert = Map.cert_v8[phi]
        ok_v7   = CertV7Valid(cert, now)
        ok_any  = Map.eprocess[phi] >= 1.0 / Map.delta_phi[phi]
        ok_cov  = Map.coverage_debt[phi] <= Map.theta_debt
        ok_iter = Map.iter_gap[phi] <= Map.epsilon_C
        ok_cex  = not Map.has_open_counterexample(phi)
        if not (ok_v7 and ok_any and ok_cov and ok_iter and ok_cex):
            reason = ("v7" if not ok_v7 else "evidence" if not ok_any else
                      "coverage" if not ok_cov else "iter_gap" if not ok_iter else "counterexample")
            Map.freeze_cell(phi, reason=f"cert_v8_{reason}")
            continue
        if not HRC_authorize_v8(cert.HRC_auth, Map.R_t_UB[phi], Map.d_ST[phi],
                                Map.chain_valid[phi], Theta_th,
                                Map.eprocess[phi], Map.coverage_debt[phi],
                                Map.iter_gap[phi]):
            Map.freeze_cell(phi, reason="hrc_denied")

    # 7. 在线蒸馏（U51 定义 132）+ 反例增广
    Map.online_distill_step(t_cycle, counterexample_buffer=Map.cex_buffer)

    # 8. 账本附：(SOC, SOH, cert_version, HRC_auth, d_ST, R_t^UB,
    #    e_value, ess, coverage_debt, iter_gap, cex_hashes, probe_energy,
    #    embodied_residual_stats)
    M_bus.append_ledger_entries(fleet_F.export_logs(include_claims=True,
                                                    include_thermal=True,
                                                    include_embodied=True))

# ── MLOOP 制图-冶炼环（离线，事件驱动；继承 U51 + 迭代验证）──
def U52_EIVCM_mining(ledger, Map, D_bal, X, M_bus):
    # 0. 竞赛数据同步在线状态（权重 ×3，继承 U51）
    for z in ledger.export_competition_new():
        Map.sync_online_state(z)
        Map.update_scene_graph(z.phi, z.scene_graph)
        Map.merge_eprocess(z.phi, z.evidence)

    # 1. 侦察/部署数据 + 两段尸检（继承 U51）
    for zeta, zeta_rec in ledger.export_new_pairs():
        A, cause = FallAutopsy(zeta)
        if A < theta_A or cause == 'hw': M_bus.quarantine(zeta); continue
        A_rec, y_rec = RecoveryAutopsy(zeta_rec)
        Map.update_robust(zeta)
        if y_rec == 'energy': Map.log_censored(zeta_rec)
        elif A_rec >= theta_A: Map.update_recovery(zeta_rec)
        else: M_bus.quarantine(zeta_rec)

    # 2. 反例库整合与迭代验证重跑（定义 137–138）
    for cex in ledger.export_counterexamples():
        Map.register_counterexample(cex)                  # 进验证/训练/声明库
    for phi in Map.deployable_cells():
        Map.rerun_cegis_from_checkpoint(phi, K_max=Map.K_max,
                                        budget=Map.iter_budget)

    # 3. 三场 GP 重拟合（仅用 e-valid/覆盖合格的验证数据加权）
    Map.refit_multitask_GP(priority_weights={"comp": 3.0, "recon": 1.0, "deploy": 1.0,
                                             "fm": 2.0, "slam": 2.0, "scene": 2.5,
                                             "embodied": 3.0},
                           transfer_kernel=Map.d_ST,
                           online_state=Map.export_online_state(),
                           evidence_weights=Map.eprocess_weights())

    # 4. 声明注册表版本管理（定义 140）：新声明入库 + 反例生成声明
    Map.update_claim_registry(ledger.new_claims(),
                              counterexample_claims=Map.cex_to_claims())

    # 5. 热力学模型参数辨识（继承 U51）
    Map.identify_thermal_model(fleet_F.thermal_logs)

    # 6. 具身锚点物理模型/标定迭代校验（定义 133、R467）
    Map.calibrate_embodied_models(ledger.embodied_residual_stats)   # 力/接触/负载模型
    Map.audit_modality_independence(ledger)                        # 跨模态残差相关性

    # 7. 倾向模型重估计与覆盖债务审计（定义 134–135）
    Map.refit_propensity_model(ledger.task_logs)
    Map.audit_coverage_debt(fleet_F, random_eps_net_quota=Map.eps_net_quota)

    # 8. 场景新颖性检测 + 否决（继承 U50/U51）
    for phi in Map.deployable_cells():
        if SceneNovelty(Map.scene_graph(phi), Map.source_scene_stats):
            Map.mark_novel(phi); Map.expire_cert(phi, reason="scene_novelty")

    # 9. 主动迁移采样 + 热感知路由（继承 U51，加入覆盖债务优先级）
    tasks = PlanExpeditionThermal(Map, a_fn, B_next, E_next, Theta_th_next,
                                  transfer_gain=lambda p: Map.expected_delta_dST(p),
                                  coverage_priority=lambda p: Map.coverage_debt[p])

    # 10. 离线蒸馏 v8：融合在线蒸馏 + 反例增广（定义 132/137）
    g_theta = DistillDAggerV8(teacher, D_bal.train,
                              K_border | StrandedNeighborhood | Map.cex_buffer,
                              competition_skills=podium, weight_comp=2.0,
                              scene_prior=Map.scene_graph, d_ST=Map.d_ST,
                              weight_scene=2.5,
                              online_policy=Map.online_policy)

    # 11. 彩排准入：五段 + 声明链 + 热力学 + 在线新鲜度 + 具身覆盖 + e-value + 迭代缺口 + HRC
    for chi in cocreated_queue:
        R_lb = ClopperPearsonLower(ReplayTest(chi, trig(D_bal) | boundary_traces))
        F_lb, Rec_lb = ScoutRehearsalCP(chi, Map.frontier_cells, n_front=140)
        S_comp = getattr(chi, 'competition_score', 0)
        scene_ok = (Map.scene_conflict(chi.prov) == 0
                    and Map.transfer_bound(chi.prov) < Map.theta_rec)
        chain_ok = Map.chain_valid.get(chi.prov, False)
        thermal_ok = Map.thermal_headroom(chi.prov) > 0
        fresh_ok = Map.online_freshness(chi.prov) > Map.theta_fresh
        embodied_ok = (Map.coverage_debt.get(chi.prov, 1.0) <= Map.theta_debt
                       and Map.eprocess.get(chi.prov, 0.0) >= 1.0 / Map.delta_phi.get(chi.prov, 1.0)
                       and Map.iter_gap.get(chi.prov, 1.0) <= Map.epsilon_C
                       and not Map.has_open_counterexample(chi.prov))
        if (R_lb >= theta_rep and F_lb >= theta_front and Rec_lb >= theta_rec
            and S_comp >= theta_comp and scene_ok and chain_ok and thermal_ok
            and fresh_ok and embodied_ok and HRCValid(chi)):
            ShadowRun(chi)
        else:
            reason = ("chain" if not chain_ok else
                      "thermal" if not thermal_ok else
                      "freshness" if not fresh_ok else
                      "embodied" if not embodied_ok else
                      "scene" if not scene_ok else "standard")
            M_bus.request_fix(chi.prov, evidence=zeta_ids, reason=reason)

    # 12. 激励结算：数据费 + 期权版税 + 竞赛奖金 + 保费佣金 + HRC 溢价
    #     + 迁移覆盖奖金 + 声明许可费 + 具身锚点覆盖奖金（激励补盲区）
    for chi in skill_registry.all():
        M_bus.settle_revenue(chi, quarter=now.quarter,
                             HRC_premium=Map.HRC_auth_premium(chi),
                             transfer_bonus=Map.transfer_cover_bonus(chi),
                             claim_royalty=Map.claim_license_fees(chi),
                             coverage_bonus=Map.coverage_debt_reduction_bonus(chi))

    # 13. 发布地图版本 + 证书 v8
    publish(Map.vN, cert_v8=(Map.cert_v7, Map.claim_chain_hash,
                             e_value_summary=Map.eprocess_summary,
                             ess_map=Map.ess_summary,
                             coverage_debt=Map.coverage_debt_summary,
                             unvalidated_domain=Map.honest_unvalidated_cells,
                             iter_gap=Map.iter_gap_summary,
                             counterexample_registry=Map.cex_summary,
                             probe_energy=Map.probe_energy_summary,
                             anchor_status=Map.anchored_status))
```

### 复杂度分析

| 阶段 | 复杂度 | 延迟目标 | 热成本 | 备注 |
|---|---|---|---|---|
| 具身残差计算 | $O(\|G\|+d_y)$ | <1ms/任务 | ~0.05–0.2 kJ/任务 | 复用正常任务物理信号，无额外运动 |
| IPS 权重 + ESS 更新 | $O(1)$/事件 | <0.1ms | ~0 | 在线运行均值/方差 |
| e-process 更新 | $O(1)$/声明 | <0.1ms | ~0 | 乘法似然比，数值对数域维护 |
| 覆盖债务更新 | $O(1)$/格/周期 | <1ms 总计 | ~0.01 kJ | 半径/ESS 增量维护 |
| 反例引导迭代验证 | $O(K(\text{rollout}+V))$ | 可机外并行（K≤8） | 机外仿真为主；物理探针另计 | 数字孪生/尸检回放/对抗扰动 |
| 主动探针调度 | $O(\|\mathcal A\|\log\|\mathcal A\|)$ | <1ms/盲区格 | 仅覆盖盲区 | 受 $\Theta_{\text{reserve}}$ 约束 |
| 主动探针执行 | $O(1)$/动作 | 秒级 | 轻触/慢抬目标 <0.5–2 kJ/格 | 仅 $D_{cov}>\theta_{debt}$ 触发 |
| 在线镜像下降蒸馏 | $O(\|B_t\|\|\theta\|)$ | 50ms/周期 | ~3 kJ/周期 | 继承 U51 + 反例样本增广 |
| 离线三场 GP 重拟合 | $O(M^2)$ | 夜间分钟级 | ~50 kJ/夜 | 复用在线先验 + e-value 加权 |

**热力学成本对照（vs U51）**:
- **新增**：具身残差采集（边际 ~0.05–0.2 kJ/任务，复用既有任务动作）、e-process/覆盖债务维护（近零）、主动探针（仅覆盖盲区，受安全保留预算约束）、机外/并行反例仿真。
- **减少**：U51 机械臂锚点通道（12.5 kJ/格）从常规验证主路径退出，降级为覆盖盲区/非接触任务的备选；无需为全格子预留约 12.5 kJ×N_anchor 的宪法性豁免预算；离线 MLOOP 因反例优先采样减少随机验证数据量。
- **净热效应**：常规任务接触锚点几乎零额外功耗，峰值功耗反而低于 U51（不再周期性驱动机械臂做独立测距）；需保留 $\Theta_{\text{reserve}}$ 但规模与覆盖盲区格数成比例，通常远小于全格子锚点预算。**关键指标**：接触丰富任务中具身锚点覆盖执行率 ≥95%，主动探针仅占验证总能耗 ≤15%，诚实未验证域比例与覆盖债务校准误差纳入发布门禁。

### 正确性论证

**引理 10（自适应采样与可选停止下的 e-process 有效性）**: 设 $(\mathcal F_t)$ 为过滤，$X_e\in\{0,1\}$ 为在 $\mathcal F_{e-1}$ 可预测调度（含按历史选择格子、按覆盖债务触发检查、随时查看）下获取的失败指标。在 $H_0(\phi):p\ge\theta_{rec}$ 下，由定义 136 的 e-factor 满足
$$\mathbb E_{p}[e_e\mid\mathcal F_{e-1}]=p\frac{p_1}{\theta_{rec}}+(1-p)\frac{1-p_1}{1-\theta_{rec}}\le1\quad(p\ge\theta_{rec},\ p_1<\theta_{rec}).$$
故 $E_\phi(t)=\prod_{e\le t}e_e$ 为非负上鞅：$\mathbb E[E_\phi(t)\mid\mathcal F_{t-1}]\le E_\phi(t-1)$。对任意停时 $\tau$（可依赖过去与当前检查结果）由 Ville 不等式
$$\mathbb P_{H_0}\!\left(\sup_{t\ge0}E_\phi(t)\ge\frac{1}{\delta_\phi}\right)\le\delta_\phi.$$
混合先验版本由 Fubini/似然比混合仍是 e-value。多个声明用 $\sum\delta_i\le\delta_{\text{total}}$ 联合界；若声明共享同一数据且完全不独立，联合界仍成立（无需独立假设），代价是保守性。∎
*注*：若分布漂移使 $p$ 在 $H_0$ 下不满足固定上界，条件期望可能 $>1$；须用窗口重启/alpha-spending 或对条件风险过程做 e-process 构造（R468），否则保证失效。

**引理 11（IPS 无偏性与覆盖率偏差界）**: 设访问倾向 $p_t(\phi,a)>0$ 已知且 $1/p\le w_{\max}$。对任意函数 $A$（残差告警/失败），Horvitz–Thompson 型估计满足
$$\mathbb E\!\left[\frac{1}{N}\sum_{e=1}^{N}\frac{A_e}{p_t(\phi_e,a_e)}\right]=\mathbb E_{\text{target}}[A],$$
若任务采样分布与目标风险分布共享支撑。自归一化 IPS 估计 $\hat R^{IPS}$ 为一致估计；其方差随 ESS 增大而降低（$\operatorname{Var}\lesssim \|w\|_2^2 \operatorname{Var}(A)/N$，$\|w\|_2^2=(\sum w)^2/\mathrm{ESS}$）。若正性失效或 ESS 低于 $n_{\min}$，则非随机未覆盖部分导致选择偏差，定义 135 的 $D_{cov}$ 以 ESS 缺口与覆盖半径显式惩罚，CertV8 拒绝签发，因此系统不会把有偏估计当作有效证据。∎

**命题 40（具身锚点对共模失效的可检出性）**: 设场景图在格 $\phi$ 的某子区域存在持续物理几何/力学偏差，使每次相关任务交互以概率 $p_{\text{hit}}$ 产生 $r_e>\delta_e$（独立性假设：残差仅由物理偏差与噪声造成，不由同一语义管线解释成 0）。在 $n$ 次覆盖该子区域的（条件独立）具身锚点后，未检出概率 $\le(1-p_{\text{hit}})^n$；达到漏检 $\eta$ 所需样本 $n\ge\log(1/\eta)/p_{\text{hit}}$。结合定义 135 的覆盖半径与 ESS 门控，保证偏差区域被实际交互覆盖；若该区域为机器人永不接触的盲区，则 $D_{cov}$ 上升并阻止 CertV8 签发（转入诚实未验证域），从而避免 U51「无锚点也证书有效」的虚假安全。∎

**命题 41（反例引导迭代验证的 ε-有效性 / 终止界）**: 假设 (i) 反例搜索者达到 $\varepsilon_F$-近似：$V(C_k,z_k^*)\ge\max_z V(C_k,z)-\varepsilon_F$；(ii) Refine 保真，成功消除 $z_k^*$ 附近半径 $\rho$ 的反例球且不引入新违例；(iii) $Z_{\text{phys}}$ 存在有限 ε-网，覆盖数为 $N_\varepsilon$。
由约束偏序，未消解反例集单调收缩；每轮至少消去一个未被消除的网覆盖球，故至多 $K\le N_\varepsilon$ 轮后所有网代表点违例 $\le\varepsilon$，由 Lipschitz/网插值所有 $z$ 违例 $\le\varepsilon+\varepsilon_F+L\varepsilon$。若反例空间具有收缩率 $\rho$，则 $K=O(\log(1/\varepsilon)/\log(1/(1-\rho)))$。若 (i)–(iii) 不成立，算法不谎称 ε-验证，而是输出 $\mathrm{IterGap}(C,K)$ 并令 CertV8 因 $\mathrm{IterGap}>\varepsilon_C$ 或未消解反例拒签。∎

**命题 42（CertV8 相对 CertV7 的假安全率下降与挤出陷阱消解）**: 由定义 141，CertV8 事件是 CertV7、e-process 达标、覆盖债务达标、迭代缺口达标与无未消解反例的交。设各来源错误事件：$E_{ev}$（e-process 误判）概率 $\le\sum_\phi\delta_\phi$（引理 10）；$E_{cov}$ 由覆盖债务门控与 IPS 校准误差界定（引理 11）；$E_{iter}$ 由反例搜索覆盖不足界定（命题 41）；$E_{V7}$ 为 U51 的假安全项。则
$$\mathbb P(\mathrm{CertV8 有效}\land \text{实际不安全})\le \mathbb P(E_{V7})+\sum_\phi\delta_\phi+\mathbb P(E_{cov})+\mathbb P(E_{iter}).$$
取 $\delta_\phi$ 充分小且覆盖/迭代门控有效时严格低于 U51。更重要的是，U51 命题 37 指出无豁免预算时 $w_{pri}(\text{anchor})<w_{pri}(\text{std})$ 导致锚点必被挤出；U52 中日常 Claim_EA 的边际热成本 $C_{\text{emb}}\approx0.1$ kJ 远小于 $C_{\text{std}}$ 量级且由任务免费触发，故其「增益/焦耳」不再被廉价检查支配；覆盖盲区由 $\Theta_{\text{reserve}}$ 保护。因此 CertV8 不再出现「诚实但全机停摆」的结构性困境，只有真正无证据的格子进入 $\mathcal U_t$。∎

**命题 43（热力学可行性与覆盖盲区预算界）**: 设每周期总任务数为 $N_{\text{task}}$，每次任务产生 $m$ 条具身锚点，单条读取成本 $c_{\text{read}}$。则常规具身锚点总热成本 $C_{\text{emb}}^{\text{cycle}}=N_{\text{task}}m c_{\text{read}}$；以 $N_{\text{task}}\approx10^3$, $m\approx5$, $c_{\text{read}}\approx0.1$ kJ 计约 500 kJ/周期（分摊到机队/多格，单格远低于 12.5 kJ），且与任务执行共享能量不额外增加运动。主动探针只在 $|\mathcal U_t|$ 个格子触发，成本上界 $|\mathcal U_t|\cdot \max_a C_{\text{probe}}(a)$，受 $\Theta_{th}(t)-\Theta_{\text{reserve}}$ 约束；若预算不足则诚实冻结 $\mathcal U_t$ 而非伪造证书。∎

### 实验设计

- **具身残差共模检出实验**: 在 UniBot-V1 真机注入 4 类共模故障——相机外参偏差（2 cm / 2°）、语义标签交换、物体质量/摩擦误估、场景图接触模型偏差；任务含抓取放置、推门、擦拭、插拔。测具身残差 $r_e$ 的 AUROC、告警延迟（任务数）、误报率、跨模态一致性；对比 U51 机械臂锚点通道的 12.5 kJ/格。假设：共模故障检出率 ≥90%，中位延迟 ≤3 次相关交互，边际热成本 ≤0.2 kJ/任务（较 U51 降低 ≥50×），误报 ≤1%/任务。**
- **机会式覆盖偏置与 IPS/ESS 标定**: 构造非均匀任务流（80% 任务落在 20% 熟悉格子），对比朴素锚点估计、IPS、AIPW；注入未访问盲区偏差。指标：风险估计偏差、ESS 校准、覆盖债务与真实偏差相关性、诚实未验证域识别率。假设：IPS/AIPW 偏差较朴素降低 ≥70%，覆盖债务与实际误差秩相关 ≥0.8，零 ESS 格子 0% 被签发 CertV8。
- **任意时有效 e-process 的可选停止校准**: 在 $H_0$ 与漂移场景下模拟 10,000 次自适应检查/随时查看/按 ESS 选格；对比固定样本 95% 置信区间与 e-process。指标：经验假安全率、平均样本数、检验功效。假设：e-process 经验假安全率 ≤δ+0.005（各 δ 水平），固定样本方案在连续查看下膨胀 ≥3×；e-process 在安全格子平均省样本 ≥30%。
- **CEGIS 反例引导迭代验证**: 测违例 $V(C_k,z)$ 随迭代 $k$ 下降曲线、达到 ε 所需 $K$、发现反例向真机迁移率、与随机验证/仅在线监测对比。指标：$K$ 分布、IterGap 校准、真机未预见故障率。假设：≥90% 格子 $K\le5$ 达到 ε，残余 IterGap 与实际残余风险相关性 ≥0.75，随机验证需 ≥5× 样本达同等残余违例。
- **热力学预算与挤出陷阱对照**: 在 $\Theta_{th}\in\{5,15,30,60\}$ kJ 下对比 U51（机械臂锚点+豁免预算）与 U52（具身锚点+保留预算）。指标：锚点执行率、共模检出率、可部署格子比例、冻结率、峰值/持续功耗。假设：U52 在低热预算下共模检出率 ≥85%（U51 无豁免 <10%，有豁免但常规检查覆盖下降），可部署格子比例提升 ≥30%，无需 12.5 kJ/格常规锚点预算。
- **主动探针信息/焦耳与磨损**: 在覆盖盲区比较贪心 IG/C、随机探针、固定网格探针；测每焦耳覆盖半径下降、ESS 增长、关节磨损代理指标。假设：IG/C 覆盖效率 ≥2× 随机，探针总能耗 ≤验证能耗 15%，磨损增量在维护阈值内。
- **反例驱动的声明注册表演化**: 注入新故障场景，测反例自动生成/收紧声明、依赖 DAG 传播、证书级联过期延迟、DAG 规模。假设：过期传播 ≤1 周期，无关声明不被误伤，DAG 节点季度增长受控（≤2×），循环依赖 0。
- **真机季度运营**: UniBot-V1 机队 20 台，双周竞赛 6 轮/季，旗舰 5 台，3 类地形 × 4 季度，任务含接触丰富与非接触（纯视觉巡检、远程监控）以测试盲区；产出证书 v8 版本链、e-value 轨迹、ESS 图、覆盖债务图、诚实未验证域集合、反例库、探针能耗曲线、声明许可费/覆盖奖金分红。**验收门禁**：假安全率相对 U51 下降 ≥60%，诚实未验证域按真实风险排序（高债务格后期失效 ≥3× 低债务格），机队可用率不低于 U51。

### 风险登记 R466–R477（继承 R453–R465）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R466 机会式锚点选择偏置/自证覆盖盲区 | 熟悉区过度验证、陌生区无证据、风险估计有偏 | 高 | IPS/AIPW 去偏 + ESS 与覆盖半径硬门控（$D_{cov}$）+ 审计方随机 ε-net 探针配额 + 零 ESS 格不可部署 |
| R467 物理模态共模（力/接触/负载模型与场景图共享误差） | 残差被同一模型解释为 0，共模漏检 | 中高 | 跨模态交叉校验（视觉/本体/接触/IMU 条件独立性检验）、周期外部基准标定、负载/摩擦在线辨识、残差相关性审计 |
| R468 非平稳漂移破坏 e-process 条件有效性 | 经验假安全率超名义 δ | 高 | 窗口化重启 + alpha-spending、条件校准 e-process、漂移检测触发重验证、保守 δ 分配与混合替代 |
| R469 反例搜索者覆盖不足 / 近似误差 | IterGap 低报，未预见故障残留 | 高 | 物理扰动 ε-net 覆盖证书 + 独立对抗验证集 + 报告搜索器 ε_F 误差 + 未消解反例硬阻断签发 |
| R470 倾向模型错设 / 正性失效 | IPS 有偏、方差爆炸 | 中 | 双重稳健 AIPW、权重裁剪、监控 $p_{\min}$ 与 ESS、注入随机探索任务保证正性 |
| R471 主动探针带来磨损/额外能量 | 机械寿命下降、盲区探针被热预算抑制 | 中 | 低力/慢速探针动作库、IG/C 排序、探针占空比上限、磨损成本入目标、优先被动/无源传感 |
| R472 覆盖债务阈值/格子切分博弈 | 通过切分格子规避 $D_{cov}$ 门控 | 中 | 格子最小体积/拓扑审计、覆盖图由审计方维护、跨切分一致性检查、债务不可由部署方删除 |
| R473 迭代验证延迟与部署节流 | 新能力上线变慢、安全格子也无谓等待 | 中 | $K_{\max}$ 有界 + 异步 MLOOP 预跑 + 允许带 IterGap 影子模式而非直接上线、热启动上轮收敛证书 |
| R474 反例生成声明导致 DAG 膨胀/循环 | 维护成本、依赖爆炸、逻辑死锁 | 中 | 声明模板化与等价去重、旧约束 GC、注册时拓扑排序禁环（继承 R461）、依赖 DAG 深度上限 |
| R475 e-process 保守导致频繁过期 | 可用率下降、过度冻结 | 高 | 混合先验调参提升功效、按声明类型分配 δ、窗口合并/证据复用、影子模式阈值校准、避免过度细碎格声明 |
| R476 非接触任务无具身锚点 | 纯巡检/远程监控格子失去物理验证通道 | 高 | 基座运动/里程计/光流/IMU 微锚点（运动学与视觉一致性）、主动探针补盲、覆盖债务诚实标注与局部冻结、保留 Claim_AC 作为盲区备选 |
| R477 **自证式覆盖盲区 + 迭代验证的统计幻觉**（最大风险） | 证据过剩处过度自信、风险新颖处证据为零；反例搜索与 e-process 在同分布上自洽放大 | **极高** | 覆盖债务硬门控 CertV8；审计方随机 ε-net 探针与独立对抗反例源；分布漂移/场景新颖性触发强制重验证；零 ESS 格不可部署；发布报告强制披露诚实未验证域与 IterGap |

**最大风险**: **自证式覆盖盲区 + 迭代验证的统计幻觉**——U52 用正常任务接触作为近零成本具身锚点，解决了 U51 的热力学挤出陷阱，但机会式锚点只覆盖机器人本来就会访问/接触的熟悉格子；反例搜索者又容易从同一任务回放池、同一数字孪生、同一场景图偏差分布中采样；e-process 会在容易格子上快速累积强证据，而前沿陌生格子因 ESS 极低/覆盖债务高反而没有证据。若覆盖债务可被推迟、格子可被切分规避、或非接触任务缺乏物理锚点，系统就会「在证据过剩处过度自信、在风险新颖处证据为零」，把 U51 的「诚实地不安全」升级为更危险的「统计上自信但有偏」。唯一破局是把覆盖债务设为 CertV8 的不可绕过硬门控，由独立审计方注入随机 ε-net 探测与外部基准，对分布漂移/场景新颖性强制清零重验证，并公开披露诚实未验证域与 IterGap——否则迭代验证只是在同一条偏置轨道上越转越自信。没有这些制度与统计护栏，U52 只是把 U51 的「诚实停摆」换成了「局部自信盲区」。

### 风险累计 vs U48 → U49 → U50 → U51 → U52

- **U48→U49**: 金融定价 → 实时风险状态（FM-SLAM-HRC） → 可审计决策链
- **U49→U50**: 独立误差相加 → 共享场景图的迁移风险上界 → 从「多层验证」到「单一坐标系 + 共模对冲」
- **U50→U51**: 静态证书 → 流式声明证书（在线上界 + 声明链 + 热力学预算） → 从「单一坐标系」到「可审计、可许可、热力学有界的持续信任流」
- **U51→U52**: 昂贵外部锚点 + 一次性验证 → 任务自带具身锚点 + 反例引导迭代验证 + 任意时有效统计 → 从「诚实地不安全」到「用身体持续证伪、用覆盖债务诚实标注无证据区」
- **跨越**: 每一轮在前一轮上改进而非推倒。U52 用「具身锚点」解决 U51 的物理热力学对手（锚点边际成本降两个数量级），用「CEGIS 迭代验证」解决被动监测的盲区，用「e-process」解决流式重复检查的统计膨胀，用「覆盖债务」诚实标注机会式采样的结构性盲区。但最大风险从「热力学挤掉破共模手段」转移到「机会式验证的自证覆盖盲区」——**验证的分布偏置成为方法论的新终极对手**。下一轮（U53）若灵感词给出「因果推断」「主动学习」「随机对照试验」或「联邦审计」，或可从识别与去偏层面破局。
<!-- ARTIFACT:END -->
MARKER123