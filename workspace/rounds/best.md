# 玄 · UniBot 参赛创新点 · 跨轮研究状态

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入整体覆盖对应区块。
> 历史轮次正文（U1-U5 的标记外旧版区）已归档清除；当前有效内容以下方 IDEA / ARTIFACT 区块为准。
# 想法区 · U20（灵感词：持续学习 / LoRA / 跨物体泛化）

> 灵感驱动研究循环 · 第 1 轮（2026-12-14）
>
> **直觉驱动**：想象一位老裁缝：他不为每件新衣服重学手艺，而是掌握一套基本手法；遇到新布料，只在手法上做小幅调整——调整量天然很小（低秩的），且他记得每种布料的脾气（可检索、会过期的记忆库）。机器人操纵系统恰恰相反：每来一个新物体，要么小时级全量微调，要么硬套旧策略而失败。我们的痛点是：**新物体适应慢、旧技能灾难性遗忘、跨物体泛化无结构性先验**。
>
> **核心洞察**：物体千变万化，但「会抓马克杯 A」到「会抓马克杯 B」的参数变化是低维的——技能增量天然低秩。LoRA 的低秩结构正是「技能增量」的载体：把每个物体上学到的调整存成低秩增量 $\delta_k$，用属性检索并凸组合它们，就能用「组合旧技能」代替「重新学习」。持续学习因此不再是「一个大脑不断改写自己」，而是「一座技能库不断生长、合并、淘汰」。

---

**问题归纳**：
1. **适应慢**：新物体首试成功率低；逐物体全量微调成本小时级
2. **遗忘重**：顺序微调导致灾难性遗忘，旧物体技能静默退化
3. **泛化散**：跨物体泛化靠数据增强硬堆，无「技能可组合」的结构先验
4. **库会乱**：技能库无限增长后检索失准、冗余增量互相干扰——U19「记忆误导」风险的参数化版本

**解法构想**：
- **LoRA 元素**：冻结底座 → 低秩技能增量 → 凸组合 → 秩预算按需分配
- **持续学习元素**：Fisher 门控增训 → 回放缓冲抗遗忘 → 周期性 SVD 合并蒸馏 → 技能库生命周期管理
- **跨物体泛化元素**：属性嵌入 → 凸包检索 → 泛化界 → OOD 门控安全回退
- **对 U19 的继承**：时效记忆机制整体升级为「技能库管理」——记忆条目的内容从「轨迹 + 几何约束」升级为「参数增量 + 回放示范」，衰减规则 $\omega_k$ 原样保留；U19 净证书半径中的「记忆误差项」升级为「组合误差项」

---

**形式化定义**：

定义 1（低秩技能增量）：底座策略 $\pi_0(\cdot;\theta_0)$ 全程冻结。技能 $k$ 表为一组低秩增量 $\delta_k = \{(B_k^{(l)} A_k^{(l)})\}_l$，其中 $B_k^{(l)} \in \mathbb{R}^{d_l \times r}$，$A_k^{(l)} \in \mathbb{R}^{r \times k_l}$，秩 $r \ll \min(d_l, k_l)$，执行时 $W_l \leftarrow W_l + B_k^{(l)} A_k^{(l)}$。

定义 2（技能条目，U19 定义 3 的升级）：$m_k = (\phi_k, \delta_k, \mathcal{E}_k, \omega_k, \gamma_k)$：$\phi_k$ 为物体属性嵌入（形状/材质/质量/摩擦），$\delta_k$ 为技能增量（原轨迹槽位），$\mathcal{E}_k$ 为回放示范集，$\omega_k$ 为信任分（沿用 U19 衰减 $\omega_k(t)=\omega_k^0 e^{-\lambda(t-t_k)}$ 与成败增减规则），$\gamma_k$ 为时效因子。

定义 3（凸组合策略）：对查询属性 $\phi^*$，检索 top-K 技能并组合
$$\delta^* = \sum_{j=1}^K \alpha_j \delta_j,\quad \alpha = \mathrm{softmax}(\langle \phi^*, \phi_j \rangle / \tau_{ret}),\quad \text{s.t. } \|\delta^*\|_F \le \rho_{max}$$
其中 $\rho_{max}$ 为组合风险预算（U19 $r_{net}$ 思想的参数空间对应物）。

定义 4（持续学习目标）：面对新物体 $o_T$，仅在增量空间求解
$$\min_{\delta_{new}}\; L_{new}(\delta_{new}) + \lambda_{rep}\, \mathbb{E}_{o \sim \mathcal{E}_{old}} \big\| \pi(\cdot;o;\mathrm{compose}(\delta_{new})) - \pi(\cdot;o;\text{snapshot}) \big\|^2 + \lambda_{reg}\|\delta_{new}\|_F^2$$
底座与已入库技能冻结；回放集 $\mathcal{E}_{old}$ 为各技能示范的分层采样。

定义 5（泛化界，命题式陈述）：设 $\pi$ 对组合权重扰动 $\Delta\alpha$ 的 Lipschitz 常数为 $L_\pi$，$\phi^*$ 落在已见属性 $\{\phi_j\}$ 的凸包内，且每个 $\delta_j$ 相对其邻域「理想增量」$\delta_j^*$ 的适配误差 $\le \epsilon_{fit}$，则组合策略相对最优适配策略的次优性
$$\mathrm{subopt} \;\le\; L_\pi \cdot \mathrm{diam}\big(\mathrm{conv}\{\phi_j\}\big) \cdot \max_j \epsilon_{fit} + O(\epsilon_{fit})$$
它把「库覆盖度（凸包直径）」与「单技能质量（$\epsilon_{fit}$）」统一成一个可优化的泛化权衡。

**算法框架**：
1. 遇新物体 $o^*$ → 属性嵌入 $\phi^*$
2. 技能库检索 top-K → 组合权重 $\alpha$ → 候选 $\delta^*$
3. OOD 门控：凸包距离 $d_{hull}(\phi^*) > \tau_{ood}$ 或 $\|\delta^*\|_F > \rho_{max}$ → 回退底座 + 保守抓取
4. 组合执行首试；成功 → 信任分 $\omega^+$，入库（新条目或并入最近技能）
5. 失败 → 收集少量交互，对失败梯度做 top-r SVD 确定新增量的秩方向，求解定义 4
6. 入库：新技能 $m_{new}$；周期性合并：冗余增量 randomized-SVD 蒸馏，库规模 $O(\log)$ 增长
7. 闭环：检索函数 $g$ 与技能库共同演化，回放集滚动更新

---

**风险**：检索权重失准导致「错误技能组合」在新物体上产生自信但错误的动作——比单技能失败更隐蔽，且组合 OOD 难以在执行前检出。

### U21（灵感词：机器人基础模型 / 微调 / 全身控制）

**直觉驱动**：想象一个通用的机器人基础模型，如同一个精通基础手艺的资深工匠。它不针对特定物体重新学习所有手艺，而是掌握通用的全身控制范式。当面对新物体时，我们只需添加低秩全身控制适配器——这些适配器修改基础模型的特定层，输出全身力/阻抗谱，而非仅执行末端执行器控制。适配器之间可组合，实现「组合全身技能」而非「从头学习」。

**核心洞察**：机器人基础模型提供了广义的感知-动作映射先验。全身控制适配器（FCA）作为低秩增量，在基础模型特定层上微调，输出全身动力学谱。适配器的凸组合即为「组合全身技能」，其秩预算与U20的LoRA增量类似，但控制作用空间从末端执行器延伸至全身关节。

**问题归纳**：
1. **适应慢**：在基础模型上全量微调成本高，且破坏通用能力
2. **遗忘重**：顺序微调破坏基础模型的通用先验
3. **泛化散**：跨物体泛化无全身控制适配器的结构先验
4. **适配器会乱**：全身控制适配器无限增长导致冲突、灾难性干扰

**解法构想**：
- **基础模型元素**：π₀(·;θ₀)冻结或轻度微调，提供感知-动作先验
- **全身控制适配器元素**：低秩矩阵δ_k，在基础模型全身控制层上微调，输出阻抗/力谱
- **凸组合**：同U20的凸组合，但组合后的δ*输出全身控制信号
- **持续学习**：Fisher门控适配器增训 + 回放抗遗忘 + 周期性SVD合并
- **跨物体泛化**：属性嵌入 → 凸包检索 → 全身控制泛化界

**形式化定义**（扩充U20的定义）：

定义 1（机器人基础模型）：π₀(·;θ₀)为冻结的基础策略，输出中间表示而非直接控制信号。

定义 1’（全身控制适配器）：技能k的全身控制增量δ_k = {(B_k^{(l)} A_k^{(l)})}_l，其中B_k^{(l)}∈ℝ^{d_l×r}, A_k^{(l)}∈ℝ^{r×k_l}，秩r≪min(d_l,k_l）。执行时，基础模型的全身控制层W_l←W_l+B_k^{(l)}A_k^{(l)}。δ_k输出全身阻抗谱Z而非单一末端执行器目标。

定义 2（带适配器的技能条目）：m_k = (φ_k, δ_k, ℰ_k, ω_k, γ_k) —— 在U20定义2的基础上，δ_k现在是全身控制增量而非仅轨迹增量。

定义 3（适配器凸组合）：对查询属性φ*，检索top-K适配器并组合
$$\delta^* = \sum_{j=1}^K \alpha_j \delta_j,\quad \alpha = \mathrm{softmax}(\langle \phi^*, \phi_j \rangle / \tau_{ret}),\quad \text{s.t. } \|\delta^*\|_F \le \rho_{max}$$
其中ρ_max为组合风险预算。

定义 4（全身控制下的持续学习目标）：面对新物体o_T，仅在增量空间求解
$$\min_{\delta_{new}}\; L_{new}(\delta_{new}) + \lambda_{rep}\, \mathbb{E}_{o \sim \mathcal{E}_{old}} \big\| \pi(\cdot;o;\mathrm{compose}(\delta_{new})) - \pi(\cdot;o;\text{snapshot}) \big\|^2 + \lambda_{reg}\|\delta_{new}\|_F^2$$
底座与已入库适配器冻结；回放集ℰ_old为各适配器示范的分层采样。

定义 5（全身控制泛化界，命题式陈述）：设π对组合权重扰动Δα的Lipschitz常数为L_π，φ*落在已见属性{φ_j}的凸包内，且每个δ_j相对其邻域「理想增量」δ_j*的适配误差≤ε_fit，则组合策略相对最优适配策略的次优性
$$\mathrm{subopt} \;\le\; L_\pi \cdot \mathrm{diam}\big(\mathrm{conv}\{\phi_j\}\big) \cdot \max_j \epsilon_{fit} + O(\epsilon_{fit})$$
它把「库覆盖度（凸包直径）」与「单适配器质量（ε_fit）」统一成一个可优化的泛化权衡。

**算法框架**：
1. 遇新物体o* → 属性嵌入φ* → 基础模型前向传播获取中间表示
2. 技能库检索top-K → 组合权重α → 候选δ*
3. OOD门控：凸包距离d_hull(φ*)>τ_ood或||δ*||_F>ρ_max→回退基础模型+保守全身控制
4. 组合执行首试；成功→信任分ω+，入库（新条目或并入最近适配器）
5. 失败→收集少量交互，对失败全身梯度做top-r SVD确定新增量的秩方向，求解定义4
6. 入库：新全身控制适配器m_new；周期性合并：冗余适配器randomized-SVD蒸馏，库规模O(log)增长
7. 闭环：检索函数g与技能库共同演化，回放集滚动更新

**风险**：
1. 检索权重失准导致「错误全身控制组合」在新物体上产生自信但错误的动作——可能导致不稳定的全身姿态，比单技能失败更隐蔽，且组合OOD难以在执行前检出
2. 基础模型适配器干扰——低秩适配器可能破坏基础模型的通用先验，导致灾难性遗忘
3. 全身控制OOD难以在执行前检出——组合后的全身阻抗谱可能产生不可预测的动力学行为；比单技能失败更隐蔽

<!-- IDEA:START -->
# 想法区 · U24（灵感词：碰撞避免 / 可用性评估）

> 灵感驱动研究循环 · 第 3 轮（2026-12-14）
>
> **直觉驱动**：想象一位在拥挤病房里快步穿行的老护士。她从不撞到人，靠的不是「离得足够远」，而是读别人的下一步（迎面的人会侧身、推车的人会减速），同时让自己也被别人读懂——她的每一次绕行都符合旁人预期，于是整条走廊的人能协同让路。若换成一个只会「按距离急停」的机器人，它物理上也许一次没撞，却会因动作不可预测而让人互相绊倒。**碰撞避让的度量是「不撞」，可用性的度量是「可读」**。U23 把「故障」当对手打了一场极小极大，却把「人」整个漏掉了：人既是必须避开的动态障碍（物理），又是必须说服的评估者（认知）。
>
> **核心洞察**：碰撞避免与可用性评估看似分属「安全」与「人因」两界，实则共享**同一个人的模型 $h$ 的两副面孔**——$h_{phys}$（对方下一步会怎么动）决定避碰，$h_{cog}$（对方预期机器人怎么动）决定可用。交互式避碰（ORCA 式相互责任）本就在用 $h_{phys}$ 把对方当决策者；可用性评估（可预测/可读/可恢复）本质是用 $h_{cog}$ 把操作者当读者。把两者统一到一个人模型上，U23 的「故障对手」就多出第二个对手——**人**；同时 U20 的技能低秩增量在参数空间也会「相撞」（互相干扰），同样需要一种碰撞避免式的正交隔离。于是本轮不是加两个孤立模块，而是给整套 RivalFTC 补上**人的维度**，并让人模型同时承担「避让对象」与「评审标尺」两种角色。

---

**问题归纳**：

1. **只避静态、不读人**：U22/U23 的 CBF 包络是静态安全集，把障碍与人都当静态几何；人是有意图的动态体，单纯「远离」既过度保守，又在对向相遇时互相僵持（互停死锁）。
2. **物理安全 ≠ 交互安全**：避障轨迹若不可读，人无法预测 → 协同失败、二次事故（走廊「绊倒」），形成「零碰撞但不可用」的隐蔽失败。
3. **评估全是内部指标**：U22 三审（复现/有效/新颖）、U23 覆盖/Elo 都是系统内部视角；一个「鲁棒但操作者不敢用、不会用、看不懂为何失败」的技能照样过审入库。
4. **技能在参数空间相撞**：U20/U23 组合多个低秩增量时，增量之间会互相干扰（U22 R110「残差串扰」的参数版）；缺少避碰式的正交/零空间隔离，「组合旧技能」可能把彼此改坏。
5. **可用性易 Goodhart 且与避障同源**：可用性多靠量表/自报，主观且会被优化腐蚀；更糟的是评估用的 $h$ 与避障规划用的 $h$ 是同一个——模型若错，系统会「自证清白」。

**解法构想**：

- **人的双面模型元素**：$h=(h_{phys},h_{cog})$。$h_{phys}$=可达集/轨迹预测（物理）；$h_{cog}$=操作者对机器人意图/下一步的信念（认知）。避碰用前者，可用性用后者；二者共享同一套人观测（遥操作输入、干预动作、视线/驻留、接管时延）。
- **碰撞避免元素（三重）**：① 物理——动态 CBF + 速度障碍（ORCA 式相互责任），破除对向互停；② 可读——可读性约束避让（legibility），在无碰可行流形内重塑轨迹以被人预测；③ 参数——新技能增量对认证子空间做零空间投影，避免组合时参数相撞。
- **可用性评估元素**：把 Nielsen 启发式 / 认知走查 / SUS 的「用户—任务—环境」框架移植为机器人策略的可用性维度：可预测性、可读性、一致性、可恢复性、可解释性；用配对探针（VR/遥操作）量化并对每个维度给 Clopper–Pearson 置信下界。
- **对 U23 的继承**：I68 教练由「技能×故障」收益矩阵扩展为「技能×故障」+ 可用性约束的联合选择；I72 二维评分扩为（鲁棒 × 覆盖 × 可用）三维；三审加「四审」$R_{usab}$；I65 修订加可读性损失项；I70 执行层的静态 CBF 升级为动态/交互式 CBF。
- **对 U20 的继承**：技能条目新增两个槽位 $(\mathcal{O}_k, U_k)$：$\mathcal{O}_k$ 为入库时注册的认证无碰包络，$U_k$ 为可用性画像；组合前先做无碰包络相交检查，再做零空间隔离。

---

**形式化定义**：

定义 1（人的双面模型）：$h=(h_{phys},h_{cog})$。$h_{phys}$ 在预测时域 $H$ 给出占据集 $\hat{\mathcal{O}}_h(t)\subset\mathbb{R}^3$，带预测误差界
$$\mathrm{dist}_H\big(\hat{\mathcal{O}}_h,\mathcal{O}_h\big)\le\varepsilon_h;$$
$h_{cog}$ 给出操作者关于机器人下一动作/目标的信念 $\hat P_h(g\mid \xi_{t-k:t})$，由操作者观测（视线、驻留、遥操作/干预）估计。

定义 2（交互式无碰约束）：给定机器人/人状态-速度 $(x_r,v_r),(x_h,v_h)$，相互责任权重 $\beta\in[0,1]$，相对速度须避开碰撞锥并各担一部分：
$$u_r\in\mathrm{ORCA}_{r\mid h}\,(\beta),\qquad u_h\in\mathrm{ORCA}_{h\mid r}\,(1-\beta),$$
对应动态 CBF 屏障 $b(x_r,t)=\mathrm{dist}\big(x_r,\hat{\mathcal O}_h(t)\big)-d_{safe}$，鲁棒约束
$$\dot b+\alpha b\ \ge\ \gamma(\varepsilon_h)\quad(\text{对预测误差取保守裕度}).$$

定义 3（参数空间相撞与零空间隔离）：组合 $\delta=\sum_j\alpha_j\delta_j$。定义技能间干扰
$$I_{ij}=\Big\|\partial L_j/\partial\delta_i\Big\|,$$
「相撞」指施加 $\delta_i$ 使技能 $j$ 的损失上升。认证约束 Jacobian $\mathcal J_{cert}$ 的零空间 $\mathcal N=\ker\mathcal J_{cert}$。新增量入库/组合前投影
$$\tilde\delta=\Pi_{\mathcal N}\,\delta,\qquad \text{s.t. }\|\mathcal J_{cert}\tilde\delta\|\le\epsilon_{cert},$$
并要求活跃增量近正交 $\langle\tilde\delta_i,\tilde\delta_j\rangle\le\kappa\sqrt{\|\tilde\delta_i\|\|\tilde\delta_j\|}$。

定义 4（可读性泛函与可读避让）：轨迹 $\xi$ 的可读性
$$L(\xi)=\mathbb E_{g\sim\hat P_h(g\mid \text{obs})}\big[P_h(g\mid \xi)\big],\qquad C_{leg}(\xi)=-\log L(\xi).$$
可读避让在无碰可行集内求解
$$\xi^\star=\arg\min_{\xi\in\mathcal F}\ \int_0^T c_{coll}\big(x_r(t),\hat{\mathcal O}_h(t)\big)\,dt+\lambda_{leg}\,C_{leg}(\xi),$$
$\mathcal F=\{$满足定义 2 动态 CBF 与动力学约束的轨迹$\}$；亦可写成约束式 $\min$ 路径代价 s.t. $L(\xi)\ge L_{min}$ 且 $\xi\in\mathcal F$。

定义 5（可用性画像与置信下界）：$U_k=(U^{pred}_k,U^{read}_k,U^{cons}_k,U^{ovr}_k,U^{expl}_k,U^{sus}_k)$，分别对应可预测、可读、一致、可恢复、可解释、主观量表；合成分 $U_k=\sum_i w_i U^k_i$，$w$ 预注册；每维用 Clopper–Pearson 下界 $\underline U^k_i$，且在**留出操作者人群** $\mathcal P_{test}$（与调参人群 $\mathcal P_{tune}$ 不相交）上评估。

定义 6（可用性—鲁棒联合极小极大）：教练在悲观矩阵 $\underline R$（继承 U23 定义 2/3）上求解
$$p^\star_u=\arg\max_{p\in\Delta_K}\ \min_{m}\,p^\top\underline R_{\cdot,m}\quad\text{s.t. }\ p^\top\underline U\ge u_{min}.$$
对偶影子价格 $\mu^\star\ge0$ 即「可用性价格」：为换取 $u_{min}$ 的可用性，最坏鲁棒价值至多下降 $\mu^\star$ 乘以所需可用性盈余（命题 16）。

定义 7（四审与可读性修订）：在 U22 三审之外新增可用性审 $R_{usab}$：$\underline U_k\ge u_{floor}$ 于留出人群且可预测探针达标，否则 major/minor。修订训练器（继承 U22 I65 / U23）目标加可读性项
$$\min_{\delta}\ L+\lambda_{rep}\mathbb E_{o\sim\mathcal E}\|\pi(\cdot;o;\delta)-\pi(\cdot;o;\text{snap})\|^2+\lambda_{leg}C_{leg}(\delta)+\lambda_{reg}\|\delta\|_F^2 .$$

---

**算法框架**：

1. episode 开始 → I73 由遥操作/视线/干预数据估计 $h=(h_{phys},h_{cog})$，标定 $\varepsilon_h$。
2. I78 教练读 $\hat R,\underline U$ 与 I69 覆盖：解定义 6 的可用性约束极小极大 → 候选技能；先剔除认证无碰包络与环境相交者。
3. I76 参数避碰：候选增量对 $\mathcal N(\mathcal J_{cert})$ 投影 + 近正交校验，组合出 $\delta^*$。
4. I74 交互式避碰：ORCA 分担责任 + 动态鲁棒 CBF，生成初解；对向僵持时按 $\beta$ 主动让行破解死锁。
5. I75 可读避让：在无碰可行集内以 $\lambda_{leg}$ 重塑轨迹；选定后**承诺执行**（不改主意，保证可预测）。
6. I70 执行 + I67 故障球探并行；结局/残差/干预事件回传。
7. I77 可用性探针：配对探针测可预测/可恢复/可解释，更新 $\underline U_k$；I79 四审决定入库/修订/撤稿；周期 I71 陪练（加人运动扰动）与 I72 三维联赛。
8. 若 $h$ 预测误差超界或操作者频发接管 → 降级为「可见的保守」（减速+明确意图信号），落 φ_HUMAN。

---

**风险**：人模型既是避让对象又是评审标尺，二者共用同一个（可能错误的）$h$——系统可同时做到「预测零碰撞」与「测得高可用」，却在真实的、与 $h$ 不符的操作者眼里既难懂又危险，形成自洽却不可用的闭环。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · PROGRESS-UNIBOT v24 · LegibleCoexist（可读共存 · 人因容错）

## 0. 算法总览：人这一维 = 双面模型 × 三重避碰 × 四审治理

**核心思想**：U24 不推倒 U20 技能库、U22 三段渲染/三审、U23 故障对手与极小极大，而是补上一个三者共同默认掉的维度——**人**。人模型 $h=(h_{phys},h_{cog})$ 有两副面孔：$h_{phys}$ 供碰撞避免（把对方当会动的决策者，ORCA 相互责任 + 动态鲁棒 CBF），$h_{cog}$ 供可用性评估（把操作者当读者，可预测/可读/可恢复/可解释）。二者共享同一套人观测，却**故意分离拟合/测试人群**以防自证。碰撞避免被拆成三层（物理/可读/参数空间），可用性则升格为「第四审」与教练的硬约束。核心论点：**安全要「不撞」，可用要「可读」；而两者是同一个人的模型的对偶**。

```
部署 episode:
  人观测(遥操作/视线/干预) → I73 HumanScout 双面模型 h=(h_phys,h_cog), 误差界 ε_h
    → I78 UsabilityAwareCoach 教练(技能×故障 R̂ + 可用性约束 U̲ → p_u*, 影子价 μ*)
        → I76 ParametricCollisionGuard 参数避碰(零空间投影 + 近正交)
        → I74 ReciproAvoid 交互避碰(ORCA 分担 β + 动态鲁棒 CBF, 破死锁)
        → I75 LegibleAvoider 可读避让(可行集内 λ_leg 重塑 + 承诺执行)
        → I70 执行 + I67 故障球探
             ↓ 结局/残差/干预/接管事件
        → I77 UsabilityProbe 可用性探针(留出人群, CP 下界 U̲)
        → I79 UsabilityReviewDesk 四审判(入库/可读性修订/可用性撤稿)
  周期: I71 陪练(加人运动扰动) · I72 三维联赛(鲁棒×覆盖×可用)
```

## 1. I73 HumanScout 双面人模型侦察 ★ 新增

**动机**：U23 I67 只估计「设备故障」，从不建模人。人既是动态障碍又评估者，必须显式估计；且 $h$ 的质量直接决定第 3 条风险（自证闭环）。

**形式化**（想法区定义 1）：
- 物理面：以匀速+可达集膨胀给出占据集
  $$\hat{\mathcal O}_h(t{+}\tau)=\big(x_h(t)+\tau v_h(t)\big)\oplus\mathcal B_{\delta_h+\tau a_{h,max}},\quad \tau\in[0,H],$$
  $\mathcal B_r$ 为半径 $r$ 球；$\varepsilon_h$ 由离线「预测—真值」Hausdorff 误差的 $1{-}\delta$ 分位标定。
- 认知面：操作者意图信念（对机器人目标的推断）
  $$P_h(g\mid \xi_{t-k:t})\propto P_h(g)\,\prod_{\tau=t-k}^{t}P\big(\text{gaze/dwell/override}_\tau\mid g,\xi_\tau\big),$$
  目标集 $|\mathcal G|$ 小（U22 技能/子目标），递推 $O(|\mathcal G|k)$。
- 双面**分离**：$h_{phys}$ 由运动数据拟合，$h_{cog}$ 由干预/视线数据拟合，禁止共享隐变量，防止「规划的人的模型」污染「评估的人的模型」。

**复杂度**：占据集 $O(H)$（凸膨胀闭式）；认知信念 $O(|\mathcal G|k)$；$H\le30$，<2ms。

## 2. I74 ReciproAvoid 交互式避碰 ★ 新增

**动机**：U23 I70 的 CBF 是静态安全集，把人也当固定几何，导致①过度保守②对向互停死锁。交互式避碰让双方各担责任。

**形式化**（想法区定义 2）：
- 速度障碍：相对速度 $v_{rel}=v_r-v_h$ 须落在 $\mathrm{ORCA}$ 允许集；责任权重 $\beta$ 按「谁更灵活/谁已承诺」分配，双方各修正 $\beta$ 与 $1-\beta$ 的份额。
- 动态鲁棒 CBF：$b(x_r,t)=\mathrm{dist}(x_r,\hat{\mathcal O}_h(t))-d_{safe}$，控制经 QP
  $$u^\star=\arg\min_u\|u-u^{cmd}\|^2\ \text{s.t. }\dot b+\alpha b\ge\varepsilon_h \ (\text{误差裕度}),\ u\in\mathcal U_\theta .$$
- 破死锁：当交互多次迭代相对速度趋零（对向僵持），按 $\beta$ 指数退让（主动绕行）并放大 $d_{safe}$；ORCA 保证各自可动时存在可行速度（相互可见假设）。

**复杂度**：ORCA 约束构造 $O(n_{obs})$；QP $O((n_{obs}{+}m)^3)$，$n_{obs}\le10$，<2ms。

## 3. I75 LegibleAvoider 可读避让 ★ 新增

**动机**：无碰 ≠ 可用。急停/诡异绕行虽不撞却不可预测，会让旁人互相绊倒。可读性把一个「安全但费解」的轨迹在**无碰可行集内**重排成「安全且被预期」。

**形式化**（想法区定义 4）：
- 可读性 $L(\xi)=\mathbb E_{g\sim\hat P_h}[P_h(g\mid\xi)]$；以 $C_{leg}=-\log L$ 为代价。
- 在 $\mathcal F$（动态 CBF + 动力学可行）内解拉格朗日
  $$\xi^\star=\arg\min_{\xi\in\mathcal F}\int c_{coll}\,dt+\lambda_{leg}C_{leg}(\xi),$$
  或约束式 $\min\int c_{coll}$ s.t. $L(\xi)\ge L_{min}$。$\lambda_{leg}\uparrow$ → 更可读但路径更长（命题 15）。
- **承诺执行**：轨迹选定后锁定到终点（不反复改主意），把「可预测」落实为可观测属性；中途仅在 CBF 触发（将碰撞）时重规划，并显式发出意图信号（减速/指向），对应可用性「可读」维度。

**复杂度**：采样/CEM $O(N_s H)$ 或梯度 $O(\text{iter}\cdot H)$；低频重规划（~5Hz），单次 10–40ms。

## 4. I76 ParametricCollisionGuard 参数空间避碰 ★ 新增

**动机**：U20/U23 组合低秩增量时互相干扰（U22 R110 参数版）。补一层「参数相撞避免」：新增量不侵入其他技能的认证方向。

**形式化**（想法区定义 3）：
- 认证约束 Jacobian $\mathcal J_{cert}$（来自 φ_SCOPE/φ_SAFE 的线性化可行约束），零空间 $\mathcal N=\ker\mathcal J_{cert}$。
- 新量投影 $\tilde\delta=\Pi_{\mathcal N}\delta$（$\Pi_{\mathcal N}=I-\mathcal J_{cert}^{+}\mathcal J_{cert}$，$c$ 小用低秩/SVD）。
- 近正交组合：活跃集上强制 $\langle\tilde\delta_i,\tilde\delta_j\rangle\le\kappa\sqrt{\|\tilde\delta_i\|\|\tilde\delta_j\|}$，先 Gram–Schmidt 再归一化保留秩预算。
- 干扰度量 $I_{ij}=\|\partial L_j/\partial\tilde\delta_i\|$，入库前若 $I_{ij}>\tau_{int}$ 则拒并回 I63/I79。

**复杂度**：投影 $O(dc+c^3)$（$c\le r$）；活跃集两两正交 $O(K_{act}^2 r)$；入库时一次性，<5ms。

## 5. I77 UsabilityProbe 可用性探针 ★ 新增

**动机**：三审只查内部指标；可用性必须有**对外、可测、抗 Goodhart** 的探针。

**启发式 → 指标映射**（Nielsen 十则 / 认知走查 → 机器人策略）：

| 维度 | 启发式来源 | 探针指标 | 记号 |
|---|---|---|---|
| 可预测 | 一致性/可预期 | 配对探针中操作者预测下一步正确率 | $U^{pred}$ |
| 可读 | 状态可见/反馈 | 意图推断正确率、误解率 | $U^{read}$ |
| 一致 | 一致性 | 同查询行为方差（呼应 φ 一致性） | $U^{cons}$ |
| 可恢复 | 用户控制/自由 | 接管时延 $t_{ovr}$、接管后恢复成功率 | $U^{ovr}$ |
| 可解释 | 错误预防/帮助诊断 | 与 I62 归因标签的一致率 | $U^{expl}$ |
| 主观 | SUS | 量表分 | $U^{sus}$ |

- 合成分 $U_k=\sum_i w_iU^k_i$，$w$ 预注册；每维 Clopper–Pearson 下界 $\underline U^k_i$（$n$ 次配对探针）。
- **抗 Goodhart**：行为探针（预测命中、接管时延）优先于自报；**留出操作者** $\mathcal P_{test}\cap\mathcal P_{tune}=\emptyset$；探针用反事实/配对（同初始态、AB/BA）抵消个体与顺序效应（复用 U22 I64 配对思想）。

**复杂度**：$(q_{probe}+m_{ovr})$ 次 trial × $O(T)$，异步分钟级。

## 6. I78 UsabilityAwareCoach 可用性约束教练 ★ 继承 I68 + 改进

**动机**：U23 I68 求「技能×故障」极小极大，默认技能一旦选中即可用。现实是「鲁棒但操作者接不住」的技能不该进混合策略。把可用性作为**硬约束**（或帕累托）加入博弈。

**形式化**（想法区定义 6）：在悲观矩阵 $\underline R$ 上
$$p_u^\star=\arg\max_{p\in\Delta}\ \min_m p^\top\underline R_{\cdot,m}\quad\text{s.t. }p^\top\underline U\ge u_{min}.$$
- 影子价 $\mu^\star$：可用性的「价格」。若 $u_{min}\le p^{\star\top}\underline U$（松弛）→ $p_u^\star=p^\star$；否则最坏鲁棒价值至多降 $\mu^\star(u_{min}-p^{\star\top}\underline U)$（命题 16）。
- 先过 I76：剔除认证无碰包络与环境相交的技能，再解 LP；不可行时按 $\lambda_{usab}$ 阶梯放宽 $u_{min}$（先保安全、再保可用）。
- 与 U23 $\lambda$ 嵌套：$\lambda$ 管稳守/进攻（故障面），$u_{min}$ 管可用下限（人面），二维调参。

**复杂度**：多一约束的 LP 同阶 $O((K{+}M)KM)$，<5ms。

## 7. I79 UsabilityReviewDesk 四审判 + 可读性修订/撤稿 ★ 继承 I72 + 改进

**动机**：U22 三审（复现/有效/新颖）+ U23 覆盖增益，仍缺「可用」；一个鲁棒且覆盖但人人不敢用的技能不该入库。

**算法步骤**：
1. 四审 $R_{usab}$：留出人群上 $\underline U_k\ge u_{floor}$ 且可预测探针达标；否则 minor（可读性修订）或 major（重训）。
2. 可读性修订（I65 升级）：目标加 $\lambda_{leg}C_{leg}(\delta)$，只解冻低秩增量，snapshot 固定另一层（继承 U23 局部性）。
3. 撤稿（可用性门）：连续 $C$ 期 $\underline U_k<u_{floor}$，**即使鲁棒与覆盖达标** → 下架；档案保留，操作者人群/任务变化可复活重投。
4. 与 I72 三维联赛联动：评分向量 $(\tilde r_k, c_k, \underline U_k)$，退役需「被支配 + 非唯一覆盖 + 可用性不优于对手」。

**复杂度**：评审同 $(q{+}m)\times O(T)$；修订 $O(nr(d+k))$，异步。

## 8. 正确性论证

**命题 14（有界人预测误差下的交互无碰安全）**：设 $\mathrm{dist}_H(\hat{\mathcal O}_h,\mathcal O_h)\le\varepsilon_h$，I74 使 $\hat b(x_r,t)\ge\varepsilon_h$ 对全程成立（$\dot{\hat b}+\alpha\hat b\ge\varepsilon_h$ 且初值满足），则对真实占据集 $\mathrm{dist}(x_r,\mathcal O_h)\ge d_{safe}$，无碰撞。证明：距离对集合是 1-Lipschitz，真实 $b_{true}\ge\hat b-\varepsilon_h\ge0$，故真实距离 $\ge d_{safe}$。$\varepsilon_h$ 越大需越大裕度，保守性随不确定单调上升。QED。

**命题 15（可读重塑保持无碰，且可读—路径代价单调）**：设 $\mathcal F$ 非空且 Slater 条件成立。则 (i) 对任意 $\lambda_{leg}\ge0$，I75 的 $\xi^\star\in\mathcal F$ 严格无碰；(ii) $\lambda_{leg}\uparrow$ ⇒ $C_{leg}(\xi^\star)$ 不增、路径代价不降；(iii) 相对「只求无碰」基线，可读重塑的额外路径代价 $\ge0$，即安全不被牺牲、只用冗余自由度换可读。证明：(i) 可行域约束保证；(ii) 拉格朗日解的单调性（参数规划）；(iii) 基线解属于 $\mathcal F$，加可读项不可能降低总代价至低于约束下界。QED。

**命题 16（可用性价格 / LP 对偶界）**：设 $v^\star$ 为无可用性约束的最坏鲁棒价值，$p^{\star}$ 为对应最优混合，$v_u$ 为定义 6 的解。则
$$v^\star-v_u\ \le\ \mu^\star\big(u_{min}-p^{\star\top}\underline U\big)^+,$$
$\mu^\star\ge0$ 为可用性约束的对偶变量（影子价）。证明：值函数 $V(u_{min})$ 关于 $u_{min}$ 凹、非增，次梯度为 $-\mu^\star$；当 $u_{min}\le p^{\star\top}\underline U$ 约束松弛，$v_u=v^\star$；否则沿次梯度线性上界即得。故「可用性」可按定价 $\mu^\star$ 买到，鲁棒性损失有界可预算。QED。

**命题 17（零空间投影保持认证，干扰有界）**：若 $\tilde\delta=\Pi_{\mathcal N}\delta$ 为精确零空间投影，则 $\mathcal J_{cert}\tilde\delta=0$，认证约束偏差为 0（近似投影时 $\le\epsilon_{cert}$）。对活跃集，若近正交缺陷 $\eta_{orth}=\max_{i\ne j}\frac{\langle\tilde\delta_i,\tilde\delta_j\rangle}{\|\tilde\delta_i\|\|\tilde\delta_j\|}\le\kappa$，则组合引入的跨技能损失增量
$$\Delta L_j\ \le\ L_j\,\|\tilde\delta_{new}\|\,\big(\kappa+\epsilon_{cert}\big),$$
即参数避碰把 U22 R110 的残差串扰压到 $O(\kappa)$。证明：$L_j$ 的 Lipschitz 性 + 零空间方向对 $\mathcal J_{cert}$ 不可见 + 内积界。QED。

**命题 18（人模型的 Goodhart 边界，负向）**：设可用性在 $h_{cog}$（于 $\mathcal P_{tune}$ 上拟合）下测得 $\hat U$，真实人群 $\mathcal P_{test}$。若二者总变差 $D_{TV}(\mathcal P_{tune},\mathcal P_{test})\le\Delta$ 且探针估计误差 $\le\epsilon_n$，则 $|U_{true}-\hat U|\le L_U(\Delta+\epsilon_n)$。**但**若规划与评审共用同一 $h$（$h_{plan}=h_{eval}$），在模型误配类上不存在有限样本的可用性保证——测量与规划共享同一盲区，可同时报告「零预测碰撞 + 高可用」而真实不可用。故 φ_HELD/φ_GOODHART 强制：拟合/测试人群分离、行为探针优先、$h_{plan}$ 与 $h_{eval}$ 独立拟合。QED（边界条件）。

## 9. 复杂度汇总

| 环节 | 复杂度 | 延迟 | 备注 |
|---|---|---|---|
| I73 人模型 | $O(H)+O(\lvert\mathcal G\rvert k)$ | <2ms | $H\le30$ |
| I74 交互避碰 | 约束 $O(n_{obs})$ + QP $O((n_{obs}{+}m)^3)$ | <2ms | $n_{obs}\le10$ |
| I75 可读避让 | $O(N_sH)$ 或 $O(\text{iter}\cdot H)$ | 10–40ms | ~5Hz 重规划 |
| I76 参数避碰 | $O(dc+c^3)+O(K_{act}^2r)$ | <5ms | 入库一次性 |
| I77 可用性探针 | $(q{+}m)\times O(T)$ | 分钟级 | 异步 |
| I78 教练 | $O((K{+}M)KM)$ LP | <5ms | 多一约束同阶 |
| I79 四审/修订 | $(q{+}m)O(T)$；$O(nr(d{+}k))$ | 分钟级 | 异步 |

## 10. 规格契约（继承 U20/U22/U23 + v24 新增）

| 编号 | 条件 | 说明 |
|---|---|---|
| φ_HUMAN | $\square(\text{plan}\rightarrow \varepsilon_h\le\varepsilon_{max}\wedge\text{超界则保守降级})$ | 人模型可信前提 |
| φ_RECIP | $\square(\mathrm{avoid}\rightarrow u_r\in\mathrm{ORCA}_{r\mid h}(\beta)\wedge\beta{+}(1{-}\beta)=1)$ | 相互责任 |
| φ_LEGIB | $\square(\text{avoid}\rightarrow\xi\in\mathcal F\wedge L(\xi)\ge L_{min}\ \vee\text{显式意图信号})$ | 可读不破安全 |
| φ_COMMIT | $\square(\text{selected}\rightarrow\text{承诺至终点}\ \vee\text{CBF 触发重规划})$ | 可预测 |
| φ_PARAMDISP | $\square(\mathrm{insert}(\delta)\rightarrow\mathcal J_{cert}\tilde\delta\approx0\wedge\eta_{orth}\le\kappa)$ | 参数避碰 |
| φ_USAB | $\square(\mathrm{insert}(k)\rightarrow\underline U_k\ge u_{floor}\ \text{于}\mathcal P_{test})$ | 四审 |
| φ_USABCOACH | $\square(\mathrm{select}\rightarrow p^\top\underline U\ge u_{min}\vee\text{阶梯放宽可追溯})$ | 可用性约束 |
| φ_HELD | $\square(\text{eval}\rightarrow \mathcal P_{test}\cap\mathcal P_{tune}=\emptyset)$ | 防自证 |
| φ_GOODHART | $\square(\text{eval}\rightarrow \text{行为探针优先}\wedge h_{plan}\perp h_{eval})$ | 抗 Goodhart |
| φ_SCOUT/φ_MINIMAX/φ_COVER/φ_SAFE/φ_TRANS | 继承 U23 | 故障与容错保留 |

## 11. 实验设计 E-U24

| 门 | 指标 | 阈值 |
|---|---|---|
| E86 | 动态人运动下碰撞率：I74 vs U23 静态 CBF | ↓≥60%（相对） |
| E87 | 对向僵持/冻结率：相互责任 vs 静态 | ≤ 2% / 基线 ≥15% |
| E88 | 可预测命中率：可读避让 vs 最短路避让；误读率 | +20pp / ↓50% |
| E89 | 可用性合成分与 SUS（留出人群） | ≥ 0.75 / ≥ 75 |
| E90 | 接管时延 $t_{ovr}$ 与恢复成功率 | ↓30% / ≥ 95% |
| E91 | 可用性价格：$v^\star-v_u$ vs 影子价 $\mu^\star$ 预测 | 吻合（误差 ≤10%） |
| E92 | 参数相撞：组合后跨技能干扰 vs U22 合并 | ↓≥50% |
| E93 | Goodhart 检验：A 池调参 → B 池测试；自报 vs 行为指标落差 | 落差 ≤ 0.1（有 φ_HELD） |
| E94 | 可解释保真：I77 $U^{expl}$ 与 I62 归因一致率 | ≥ 85% |

## 12. 风险登记

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R121 人模型误配 | 避让幻影人 / 评估幻影读者，自洽但不可用 | 中-高 | φ_HELD 分离拟合/测试 + 误差界触发保守 + 行为探针 |
| R122 可读—安全冲突 | 为可读绕行过长，反而增加暴露 | 中 | $L_{min}$ 约束 + λ_leg 上限 + CBF 优先（安全硬约束） |
| R123 可用性 Goodhart | 优化量表腐蚀真实可用 | 中-高 | 行为探针优先 + 预注册权重 + 留出人群 + φ_GOODHART |
| R124 留出人群稀缺 | 小样本置信界松、评审过严/过松 | 中 | 分层采样 + 主动挑最难操作者 + 贝叶斯先验 |
| R125 交互死锁/抖动 | 相互责任失效导致冻结或振荡 | 低-中 | β 退让 + 滞回承诺 + ORCA 可行性检查 |
| R126 探针主观偏差 | 量表与行为不一致，评审失真 | 中 | 配对 AB/BA + 多指标交叉 + 剔除离群操作者 |

## 13. 最值得押注

**I73–I79 LegibleCoexist**：给 RivalFTC 补上「人」这一维。I73 双面模型把人的物理与认知两面显式化；I74 交互避碰解决「只会按距离僵停」；I75 可读避让让「不撞」升级为「被看懂」；I76 把 U20 技能组合的参数串扰变成可隔离的「相撞」；I77–I79 把「可用」做成第四审、教练硬约束与撤稿门。U20 技能库、U22 三段渲染/三审、U23 故障对手全部保留岗位，只把「人」从背景搬到台前。

**最大风险**：人模型的双面复用构成**自证闭环**——同一个（可能错误的）$h$ 既规划无碰又评审可用，系统可以同时做到「预测零碰撞」与「测得高可用」，却在真实、与 $h$ 不符的操作者眼里既费解又危险；而可读性优化若又在对同一 $h_{cog}$ 上拟合，会把「被一个幻影读者理解」误当成「可用」，使这类失败比单纯碰撞或单纯不可用都更隐蔽且更难复核。
<!-- ARTIFACT:END -->
