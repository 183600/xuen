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
# 想法区 · U28（灵感词：遥操作 / 故障诊断）

> 灵感驱动研究循环 · 新循环第 2 轮（2026-12-15）· 承接 U27 PathWorld / 认证覆盖图，落点 U28 ImpRAGCert
>
> **直觉驱动**：U28 ImpRAGCert 退役时，伤在明处：R146 说组合证书在非凸几何上「架桥过雷区」，R147 说实证可携半径靠有限差分、邻域一稀就虚高，R151 说内力一致性正则拿模型预测去校模型估计、是循环论证。三条伤看似各管一摊，其实共用一层没被点破的地基：**U28 的证书默认机体是健康的、权威是瞬时的、作者是单一的。** 可现实里的护理/手术遥操作场景，恰恰把这三点同时抽掉：床边的机器人可能正带着一条正在退化的腕部应变片、一路掉增益的电机、一个开始漂移的编码器；而真正下命令的人，坐在两百毫秒之外，看着一幅已经过时的画面，用一只没有被任何证书认证过的手去推。然后两个灵感词撞了进来。「**遥操作**」给的直觉最刺骨：双边遥操作里，人不是「外部扰动」，人是**第二个控制器**——他注入能量、他按自己的心智模型行动、他的命令穿过一条会延迟、会丢包、会注能的通道；U25/U27 的能量罐只给机器人记账，从没给「人 + 通道」记过账。延迟不是噪声，延迟是**证书的保质期**：你此刻看到的绿色，到达人手时已经过期了 $d_{rt}$。「**故障诊断**」补上另一半：故障不是一个「报警灯」，故障是**一棵有签名的因果树**——它告诉你哪个部件坏了、坏到什么程度、参数落在哪个置信椭球里、还剩多少寿命。于是安全不该是「检测到故障就停机」，而该是「**诊断到故障就重签一张更小的证书**」：故障模式不是开关，是**证书的变换算子**。U28 让证书会旅行；它的下一跳要让证书会**体检**（按健康状态收缩几何）、会**预判**（按延迟前置包络）、会**分配方向盘**（按通道能量给权限）。一句话：**体检告诉你身体变了多少，预判告诉你世界在你看到之前走了多远，权限罐决定这段延迟里人还能握多少。**
>
> **核心洞察**：三点。其一，**故障即证书变换，不是报警**：每个故障模式 $f$ 带一个参数置信集 $\Theta_f$，名义安全集被最坏情形腐蚀成 $\mathcal S_f=\{x:\min_{\theta\in\Theta_f}h(x;\theta)\ge0\}$，歧义集 $\mathcal A$ 上取交得 $\mathcal S_{\mathcal A}$；诊断从「停机」升级为「重签」，而误诊的代价被显式定价进可诊断裕度 $\mu$（命题 41/44）。这同时从根上撬开 R151 的循环论证：腐蚀量由**独立物理通道**（皮肤、电流、编码器、通信统计）交叉给出，而不是拿模型去证模型。其二，**延迟即证书坐标，不是噪声**：证书必须在 $t+d_{rt}$ 仍成立，于是安全集被拉回成延迟前置可行包络 $\mathcal V_d$，其边界是一面比真实边界**早到 $d_{rt}$** 的触觉墙；人只能在 $\mathcal V_d$ 内自由，越界则阻抗成形把他推回（命题 42）。其三，**权限即能量，不是开关**：把「人 + 通道」并入能量罐，波变量 + 时域无源化保证 $\dot E_{tot}\le0$，可得最大可认证权限 $\lambda^\star(d,\phi)$，它随延迟与故障单调下降，存在临界延迟 $d_c$ 之后人必须交权（命题 43）。四频段由此收口：接触模式（ms）⊂ 形态/角色（10ms–s）⊂ 任务/记忆（s–min）⊂ **健康/权限（min–h）**，嵌套驻留 ⇒ 无 Zeno（命题 45）。

---

**问题归纳**：

1. **证书默认健康机体**：U28 的 $\mathcal C_{cert}^{imp}$、$\varepsilon_{cut}$、内力 CBF 全在名义参数 $\theta_0$ 上签发；传感器偏置、执行器掉增益、编码器漂移一旦发生，证书不是「失效」，而是**静默地指向一个不存在的身体**。
2. **证书默认瞬时权威**：证书在 $t$ 时刻成立，但人的命令在 $t-d_{rt}$ 就已发出、在 $t+d_{rt}$ 才被执行；人看到的安全边界比真实边界晚一个往返。延迟越大，绿区越假。
3. **权威单一、人未被认证**：U28 假设自主系统是唯一作者；遥操作里人是作者之一，且可注入任意能量。把人的力当「有界扰动」会把安全裕度算小到任务不可用，算大到伤害人。
4. **故障是二值报警而非结构诊断**：U27/U28 的 guard 只做「检测—停/降级」，没有隔离（哪个部件）、辨识（坏多少）、预后（还剩多久）；没有结构信息，就无法知道证书该往哪个方向缩、缩多少。
5. **故障/延迟/权限三重交互缺最慢时间尺度**：U28 三频段最快到任务/记忆（s–min），而退化与权限预算的时间尺度是 min–h；没有第四频段，重签与降级会与任务切换互踩。
6. **R146/R147 在故障下进一步失真**：非凸几何 + 有限差分半径本来就乐观；一旦机体参数漂移，邻域「实证安全」可能整体平移，$r_{emp}$ 的乐观偏差被故障放大。
7. **R151 的循环论证**：内力一致性正则用模型预测校模型估计；诊断若也只信同一套模型残差，等于用坏秤校准坏秤，必须有独立物理通道做交叉见证。

**解法构想**：

- **故障条件化证书几何（I104 FaultMorph）**：故障模式 $f$ 带参数置信椭球 $\Theta_f$，用 $L_\theta$-Lipschitz 把最坏情形腐蚀成收缩半径 $r_f=L_\theta\rho(\Theta_f)$；歧义集 $\mathcal A$ 上取交；多故障腐蚀半径可加；记忆库按 $(f,\Theta_f)$ 存「已收缩的证书」。
- **延迟前置可行包络（I105 DelayEnvelope）**：由 $\mathcal S_{\mathcal A}$ 与 $d_{rt}$ 构造可行包络 $\mathcal V_d$，边界为触觉墙；证书携带前置时间 $\tau_{lead}\ge d_{rt}$，用世界模型做前瞻预触发，把「反应式迟到」变成「预测式早到」。
- **共享权限能量罐（I106 AuthorityTank）**：把通信通道建成双端口，波变量 + 时域无源化（TDPA）；总能量 $E_{tot}=E_{robot}+E_{comm}+E_{auth}$；解出最大可认证权限 $\lambda^\star(d,\phi)$，随延迟/故障单调下降；人的力经 $\lambda^\star$ 的通过增益，其余由自主阻尼吸收。
- **结构化诊断与预后（I107 DiagPrognosis）**：因果残差图 + 故障签名矩阵做隔离，Fisher 信息给可诊断裕度 $\mu$，退化 ODE + conformal 下界给 $\mathrm{RUL}_{1-\beta}$；独立通道（皮肤/电流/编码器/通信统计）破 R151 循环。
- **活证书总线（I108 TeleCertBus）**：把 RAG 上下文从 $\tau$ 升为 $\zeta=(\tau,\phi,d,\lambda)$；检索、组合、生成、投影全在 $\zeta$ 上做；I99 增补故障腐蚀、延迟包络、权限三条约束；降级链改为「先收权限 → 再缩故障证书 → 再紧延迟包络 → 最后自锁」。
- **四频段嵌套**：新增健康/权限频段 $\Omega_\phi$（min–h），驻留 $\tau_d^\phi$ 最长；重签/交权只允许发生在下层驻留窗内。

---

**形式化定义**：

定义 20（增强证书上下文）：$\zeta:=(\tau,\phi,d_{rt},\lambda)\in\mathsf Z:=\mathsf T\times\Phi\times\mathbb R_{\ge0}\times[0,1]$，其中 $\tau$ 为任务嵌入，$\phi$ 为故障状态（模式 + 参数估计），$d_{rt}$ 为往返延迟，$\lambda$ 为人的权限份额。证书 $\mathsf{Cert}(\zeta)$ 是在 $\zeta$ 上有效的安全集族。

定义 21（故障条件化安全集与腐蚀算子）：机体参数 $\theta$，约束函数 $h(x;\theta)$（可为内力 CBF、挤压功率、割容量、覆盖边界等）。故障模式 $f$ 的参数置信集 $\Theta_f=\{\theta:(\theta-\hat\theta_f)^\top\Sigma_f^{-1}(\theta-\hat\theta_f)\le1\}$，半径 $\rho_f=\sqrt{\lambda_{max}(\Sigma_f)}$。若 $h$ 对 $\theta$ 为 $L_\theta$-Lipschitz，则故障条件化安全集
$$\mathcal S_f:=\{x:h(x;\hat\theta_f)\ge L_\theta\rho_f\}\subseteq\{x:h(x;\theta)\ge0,\ \forall\theta\in\Theta_f\}.$$
诊断歧义集 $\mathcal A(y)\subseteq\mathcal F$，歧义鲁棒安全集 $\mathcal S_{\mathcal A}:=\bigcap_{f\in\mathcal A}\mathcal S_f$。多故障 $f_1,f_2$ 的腐蚀半径可加：$r_{f_1,f_2}=L_\theta(\rho_{f_1}+\rho_{f_2})$。

定义 22（可诊断裕度与歧义定价）：残差 $r=Sf+e$，签名矩阵 $S$，Fisher 信息 $I(\theta)$。可诊断裕度 $\mu:=\min_{f\ne f'}\|S(f-f')\|^2_{\Sigma_e^{-1}}$。当 $\mu<\mu_{th}$ 时禁止「锐化」证书，必须用完整歧义交 $\mathcal S_{\mathcal A}$；主动探针的信息增益按 Fisher 行列式计，用于「挣回」被腐蚀掉的裕度。

定义 23（延迟前置可行包络与触觉墙）：人的输入有界 $\|u_h\|\le\bar u_h$、速度上界 $\bar v_h$，自主制动速度 $\bar v_b$。延迟前置可行包络
$$\mathcal V_d:=\{x:\forall u_h(\cdot)\in\mathcal U^{[0,d]},\ \exists u_a\in\lambda\mathcal U_a,\ x(t+d)\in\mathcal S_{\mathcal A}\wedge x(s)\in\mathcal S_{\mathcal A}\ \forall s\in[0,d]\},$$
其内近似 $\mathcal V_d^{in}=\mathcal S_{\mathcal A}\ominus B(0,(\bar v_h+\bar v_b)d)$。边界 $\partial\mathcal V_d$ 称**触觉墙**，比 $\partial\mathcal S_{\mathcal A}$ 早到 $d_{rt}$；证书前置时间 $\tau_{lead}\ge d_{rt}$。

定义 24（通信-权限能量罐与权限预算）：通道双端口用波变量 $(w_{in},w_{out})$ 描述，通道储能 $E_{comm}$ 满足 $\dot E_{comm}=P_{in}-P_{out}-P_{loss}$；总能量罐 $E_{tot}=E_{robot}+E_{comm}+E_{auth}$。人的力经权限份额 $\lambda$ 通过：$f_{pass}=\lambda f_h+(1-\lambda)f_{damp}$。最大可认证权限
$$\lambda^\star(d,\phi):=\sup\{\lambda\in[0,1]:\dot E_{tot}\le0,\ \forall f_h\in\mathcal F_h,\ \theta\in\Theta_f\}.$$
$\lambda^\star$ 对 $d$ 与故障泄漏单调不增，存在临界延迟 $d_c$ 使 $\lambda^\star(d_c,\phi)=0$。

定义 25（预后视界与四频段嵌套）：退化模型 $\dot\theta=g(\theta)$，conformal 下界 $\mathrm{RUL}_{1-\beta}$。证书到期视界 $H:=\min(\mathrm{RUL}_{1-\beta},\tau_{lead},\tau_{cert})$，到期必须重签。四频段 $\Omega_m\ll\Omega_\sigma\ll\Omega_\tau\ll\Omega_\phi$（接触/形态角色/任务记忆/健康权限），驻留 $\tau_d^m\ll\tau_d^\sigma\ll\tau_d^\tau\ll\tau_d^\phi$，上层切换仅在下层驻留窗内发起。

---

**算法框架**：

1. 会话开始 → I94 ChainScout（继承 U28）：形态/锁态/热/闭链/$\hat f_{int}$/$\hat\tau$/$d_{OOD}$/$\varepsilon_{cut}$，新增健康快照 $h_0$、通道延迟估计 $\hat d_{rt}$ 与抖动、初始权限 $\lambda_0$。
2. I107 DiagPrognosis：因果残差图 + 独立通道 → 故障后验 $p(f|y)$、歧义集 $\mathcal A$、参数椭球 $\Theta_f$、可诊断裕度 $\mu$、$\mathrm{RUL}_{1-\beta}$。
3. I104 FaultMorph：对 $f\in\mathcal A$ 算腐蚀半径 $r_f=L_\theta\rho_f$，得 $\mathcal S_f$ 与 $\mathcal S_{\mathcal A}$；更新记忆条目的故障条件化证书。
4. I105 DelayEnvelope：由 $\mathcal S_{\mathcal A}$ 与 $\hat d_{rt}$ 算 $\mathcal V_d^{in}$ 与触觉墙；写入证书前置时间 $\tau_{lead}$。
5. I106 AuthorityTank：解 $\lambda^\star(\hat d_{rt},\phi)$；限幅 + 迟滞 + 变化率约束后作为人的通过增益；更新通信能量罐。
6. I108 TeleCertBus：以 $\zeta=(\tau,\phi,\hat d_{rt},\lambda^\star)$ 检索 $\mathcal M_{tele}$ → 组合故障条件化证书 → I102 投影（增补故障/延迟/权限约束）→ I103 生成（条件含 $\rho_f,\tau_{lead},\lambda^\star,\mathrm{RUL}$）→ I99 CoupledGuard 认证投影。
7. I99 失败降级链（顺序固定）：先 $\lambda\to0$（人交权）→ 再取更保守的 $\mathcal S_{\mathcal A}$（故障收缩）→ 再收紧 $\mathcal V_d$（延迟包络提前制动）→ 最后双臂高阻抗自锁；每级需驻留 $\tau_d^{deg}$ 才允许恢复。
8. 执行 + 力反馈经波变量/能量罐（防通道注能）+ I67 故障球探；I93 八审（+健康审 $R_{health}$、遥操审 $R_{tele}$）+ I71 陪练（注入故障/延迟/丢包/激进人类/误诊）+ I72 联赛（增健康×遥操×权限维度）。

---

**风险**：U28 的下一跳把证书从「任务上的几何」升级为「健康-延迟-权限上的活契约」，但整座新地基押在两句乐观的话上：**诊断的歧义集一定包住真故障，延迟一定可被准确测到**。一次自信的误诊会让腐蚀朝错误方向收缩（该缩的地方没缩、不该缩的地方缩没了），一个乐观的延迟估计会让触觉墙比真实边界晚到；而遥操作中的人恰恰最信任这面墙。**当前方案最大的风险：安全被押在「诊断的歧义集包住真故障、延迟估计不乐观」上——一旦误诊或延迟低估，证书会以精确而自信的姿态指向错误的安全边界，且遥操作把这种错误直接放大到人手上。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · PROGRESS-UNIBOT v29 · OpenPerceptCert（检测即证书定义域 × 持续学习即证书护航）

## 0. 算法总览：破除第七个前提 = 证书定义域封闭且与感知无关、证书一次算好永久有效；几何证书 → 感知鲁棒证书

**核心思想**：U29 不动 U20–U28 的任何机制（技能库、渲染/三审、故障极小极大、三面人、力位对偶与能量罐、可重构形态与割证书、双臂角色分工、守恒残差世界模型、认证覆盖图、阻抗策略即语言、RAG 实证可携半径、ImpLoRA、CertGenFlow、三频段嵌套），而是补上它们共同默认的另外三个前提——「**证书定义域是点估计的易损集**」、「**对象/类别集在设计期封闭**」、「**证书一次算好、永久有效**」。检测升为**证书的第一定义域**：conformal 目标检测输出预测集 $\mathcal H_t$，证书对整叠假设取最坏，得到感知条件裕度 $b_{percept}$——检测越不确定、裕度越薄（命题 41）。持续学习升为**证书护航**：记忆条目携带证书见证，更新用 margin-Fisher 锚定（命题 42），漂移超预算即隔离（命题 43），把"静默失效的旧证书"变成"显式隔离的待复检证书"。证书再反向指挥感知：安全引导主动感知把复核预算投到"高不确定 × 高安全关键"处（命题 44）。三频段之外补一层**感知前置条件**：感知假设 → 证书域 → 阻抗几何，层层收窄。

```
部署 episode:
  I104 DetCertDomain(conformal 检测 → 预测集 H_t: 框/类别/掩码/未知; 逐假设易损集 V_v(h); 覆盖率状态)
    → I94 ChainScout(继承 U28: 双臂形态/锁态/热 + 闭链 + f̂_int + τ̂,d_OOD,ε_cut
         + 假设维: b_percept = min_{h∈H_t} b(·;V_v(h)), |H_t|, 检测熵)
    → I101 ImpRAG(τ 检索 ℳ_imp top-K → π_imp^base + 组合证书 + r_emp + d_ret
         · 隔离条目(quarantine)一律排除
         · 联合门: min(r_emp, b_percept) ≥ δ_min 且 d_ret≤τ_ood
         · 否则 → 任务无关保守阻抗[高K/大阻尼/锁x_eq, 仅HOLD])
    → I102 ImpLoRA(低秩增量 Δπ_imp; 证书约束投影Π_cert + 感知条件 CBF b_percept)
    → I103 CertGenFlow(阻抗参数空间条件流匹配; 条件增 (H_t,b_percept))
    → I108 PerceptGuard(QP 在阻抗增量空间投影; 约束集 = U28 全部 ∪ 感知条件 CBF
         块末裕度检查; 失败 → 感知-阻抗联合降级: 扩H_t → 收柔顺 → 请求复核 → 高阻抗自锁)
    → I70 执行 + I67 故障球探(扩: 检测假阴性/假设集爆炸/见证漂移/类增量遗忘) ↓ 遥测
    → I106 CertWitnessCL(在线重算见证 δ̂_k(t); 漂移 D_k; D_k>δ_drift → quarantine;
         更新期 Margin-EWC 保护旧裕度; episode 末新见证入库)
    → I93 八审(+感知审 R_percept: 覆盖率/假阴性率/假设集爆炸率
         +漂移审 R_drift: 隔离率/复检通过率/Margin-EWC 裕度保持) + 探针/撤销
  周期: I71 定向探伤(按 a(x)=Unc_D·Crit 注入) · I72 联赛(鲁棒×覆盖×可用×柔顺×形态×分工×阻抗×开放世界)
  入库: episode 末 δ_final≥δ_entry 且 d_ret≤τ_entry 且见证漂移≤δ_drift → 新条目入 ℳ_imp
```

## 1. I104 DetCertDomain 检测即证书定义域 ★ 核心新增（替代 U28 点估计易损集）

**动机**：U28 的所有约束 $b_{int},b_{port},b_{role}$ 都定义在"检测到的易损集"上；漏检/误分类直接使证书在错误世界上成立。检测必须从"给一个框"升级为"给一叠带覆盖保证的假设"。

**形式化**（想法区定义 23）：
- 检测器 $D$ 经 split-conformal 校准：非一致性分数 $s(x,o)$（如 $1-\text{IoU}$、类别对数几率、掩码 Dice 的组合），阈值 $\hat q_{1-\alpha}$ 取校准集分数的 $(1-\alpha)(1+1/n)$ 分位。
- 预测集 $\mathcal H_t=\{o: s(x_t,o)\le\hat q_{1-\alpha}\}\cup\{\text{UNKNOWN}\}$，满足 $\Pr[o_t\in\mathcal H_t]\ge1-\alpha$。
- 逐假设易损集：$\mathcal V_v(h)=\{o\in h:\ \text{class}(o)\in\mathcal C_{vuln}\ \vee\ \text{novelty}(o)>\tau_{nov}\}$（未知物体默认入易损集——保守）。
- 输出：$\mathcal H_t$、$\{V_v(h)\}_{h}$、检测熵 $H_D$、覆盖率元数据（校准集版本、$\alpha$）。
- **复杂度**：conformal 阈值查询 $O(1)$；假设实例化 $O(|\mathcal H_t|\cdot n_o)$，$|\mathcal H_t|$ 截断至 $\le 20$，<3ms。

## 2. I105 PerceptCBF 感知条件控制屏障 ★ 新增（把检测不确定性变成裕度）

**动机**：证书对假设集取最坏，等价于给所有 CBF 加一个"假设维"；不确定性高时自动更保守，无需人工调参。

**形式化**（想法区定义 24）：
- 感知条件裕度：$b_{percept}(x_t)=\min_{h\in\mathcal H_t} b(x_t;\mathcal V_v(h))$，其中 $b$ 为 U28 的 $\{b_{int},b_{port},b_{role}\}$ 与割证书裕度。
- 单调性（命题 41 的桥）：$\mathcal V_v\subseteq\mathcal V_v'\Rightarrow b(\cdot;\mathcal V_v)\ge b(\cdot;\mathcal V_v')$；未知物体默认入 $\mathcal V_v$，故 $\mathcal H_t$ 越大越保守。
- 不确定性进入 $\alpha$ 类函数：$\alpha_{percept}(b)=\alpha_0(b)\cdot\exp(-\kappa H_D)$，$H_D$ 高时屏障更强。
- 覆盖率新鲜度：校准集版本不可交换或覆盖率自检失败 → $b_{percept}$ 直接取 $-\infty$（禁止服务，仅保守阻抗）。
- **复杂度**：$\min$ 枚举 $|\mathcal H_t|$ 次 CBF 求值，$|\mathcal H_t|\le20$，<2ms。

## 3. I106 CertWitnessCL 证书见证持续学习 ★ 新增（替代 U28 静态入库/合并）

**动机**：旧证书的失效是静默的；要让它"开口说话"，必须存下它成立时的前提（见证），并在新模型下重算、比较、隔离。更新则用 margin-Fisher 主动保护旧裕度。

**形式化**（想法区定义 25、26）：
- 见证：$w_k=(\delta_k,\mathcal H_{t_k},\theta^{model}_k,\theta^{det}_k,\text{calib\_ver}_k)$。
- 漂移：$\hat\delta_k(t)=b\big(x;\mathcal V_v(\cdot)\big)$ 在当前 $\theta^{model}_t,\theta^{det}_t$ 下、以见证假设 $\mathcal H_{t_k}$ 重算；$D_k(t)=|\hat\delta_k(t)-\delta_k|$。
- 隔离律：$D_k(t)>\delta_{drift}$ 或 $\text{calib\_ver}_k$ 不可交换 → quarantine（退出检索/凸组合/教练价，进复检队列）。
- Margin-EWC：$\Omega_k=\mathbb E[\nabla_\theta\delta_k\nabla_\theta\delta_k^\top]$；更新
  $$\min_\theta\ L_{new}(\theta)+\sum_k\frac{\lambda}{2}(\theta-\theta_k)^\top\Omega_k(\theta-\theta_k).$$
- 复检：隔离条目经定向探伤（I107）重算后，$D_k\le\delta_{drift}$ 且覆盖恢复 → 复活；否则退役（档案保留）。
- **复杂度**：漂移重算 $O(|\text{active}|)$，异步分钟级；Margin-EWC 惩罚 $O(\sum_k d_\theta^2)$，可用对角近似 $O(\sum_k d_\theta)$。

## 4. I107 OpenClassFlow 开放世界类增量与安全引导主动感知 ★ 新增

**动机**：类别集是开放的、新类无 task ID；检测器会忘、证书域会移。感知预算又有限，必须花在证书最薄处。

**形式化**（想法区定义 27、28）：
- 类增量检测：类别流 $c_1,c_2,\dots$，新类到达时只更新检测头/少量适配层（冻结主干），旧类不重训；以 exemplar-free 或小 exemplar 缓冲控制遗忘。
- 任务无关嵌入：$\tau$ 由 U27 编码器给出，与检测类中心对齐；新类到达生成新 $\tau$ 与新见证。
- 安全引导主动感知：$\mathrm{Unc}_D(x)$（预测集大小/熵/novelty），$\mathrm{Crit}(x)=|\partial b_{percept}/\partial\text{假设}(x)|$，$a(x)=\mathrm{Unc}_D(x)\cdot\mathrm{Crit}(x)$；预算 $B$ 下 $\arg\max a(x)$ 复核。
- 校准防偏：复核样本按 $1/a(x)$ 重要性加权回灌 conformal 校准集，避免主动采样使覆盖率虚高。
- **复杂度**：采集函数 $O(|\mathcal H_t|\cdot n_{cand})$；类增量更新离线分钟级；复核 <5ms/次。

## 5. I108 PerceptGuard 感知-阻抗联合认证投影 ★ 重构（U28 CoupledGuard 扩感知维）

**形式化**：
$$\Delta\pi_{imp}^{safe} = \arg\min_{\Delta}\ \tfrac12\|\Delta-\Delta\theta\|^2\quad\text{s.t.}\quad
\begin{cases}
\nabla b_i^\top\Delta \ge -\alpha_i(b_i)-\gamma_i & \text{U25 力/功率/储能（双臂）}\\
\nabla b_{int}^\top\Delta \ge -\alpha_{int}(b_{int}) & \text{内力 CBF}\\
\nabla \dot E_{crush}^\top\Delta \le \dot E_{crush}^{max}-\dot E_{crush} & \text{挤压功率界}\\
\nabla b_{port}^\top\Delta \ge -\alpha_{port}(b_{port}) & \text{覆盖边界}\\
\nabla b_{percept}^\top\Delta \ge -\alpha_{percept}(b_{percept}) & \text{感知条件屏障（对 }\mathcal H_t\text{ 最坏）}\\
\Delta\in\mathcal C_{topo},\ \nabla b_{role}^\top\Delta\ge0 & \text{拓扑/驻留}
\end{cases}$$
- 事件触发 + I95 前瞻预触发（扩：检测熵突增亦触发）。
- 块末检查 $\min_i b_i(T_c)\ge\delta_b$ 且 $b_{percept}(T_c)\ge\delta_b$；失败走**感知-阻抗联合降级链**：
  1. 扩 $\mathcal H_t$（$\alpha$ 收紧、novelty 阈值下调）→ 证书域更保守；
  2. SERVE 臂 $\alpha_{serve}\leftarrow0.5\alpha_{serve}$、增 $K$/阻尼；
  3. 请求安全引导复核（I107），必要时暂停服务；
  4. 双臂高阻抗自锁。
- **复杂度**：QP 变量 $d_{imp}\approx108$，约束 $\le40$（增感知维），$O(d_{imp}^3)$ ≈1–2.5ms。

## 6. 继承组件（U28 同，仅条件升级）

- **I94 ChainScout**：新增假设维输出（$\mathcal H_t$、$b_{percept}$、检测熵、覆盖率元数据）；闭链/内力/$\tau$ 继承。
- **I101 ImpRAG**：检索排除隔离条目；联合门 $\min(r_{emp},b_{percept})$；组合证书保守度指标增"假设集敏感度"。
- **I102 ImpLoRA**：投影 $\Pi_{cert}$ 增感知条件约束；适配目标内力一致性正则保留。
- **I103 CertGenFlow**：条件增 $(\mathcal H_t,b_{percept})$；覆盖前置增"感知覆盖率失效则直接保守阻抗"。
- **I70/I67/I71/I72/I93**：故障球探增检测假阴性、假设集爆炸、见证漂移、类增量遗忘；联赛增开放世界维度。

## 7. I93 八审扩展（继承 U28 七审 + 感知审 + 漂移审）

1. **感知审** $R_{percept}$：覆盖率（conformal 实测覆盖 vs $1-\alpha$）、假阴性率、假设集大小分位数、检测熵趋势、未知物体入易损集比例。
2. **漂移审** $R_{drift}$：隔离率、复检通过率、Margin-EWC 裕度保持率、见证重算延迟、校准集版本交换性自检。
3. 撤销规则：连续 $C$ 期任一指标超阈值，或实机出现"感知证书通过但漏检致伤"→ 撤销涉事条目/检测头配置，档案保留可复活。
4. 认证健康度六曲线（继承）+ 感知/漂移两曲线入联赛与退役判据。

## 8. 正确性论证

**命题 41（conformal 检测覆盖 ⇒ 感知证书覆盖）**：设检测预测集满足 $\Pr[o_t\in\mathcal H_t]\ge1-\alpha$；证书约束 $b(x;\mathcal V_v)$ 对易损集单调不增（定义 24）；且对每个 $h\in\mathcal H_t$ 均有 $b(x_t;\mathcal V_v(h))\ge\delta_b$（即 $b_{percept}\ge\delta_b$）。则真实场景下证书有效概率 $\Pr[\text{证书有效}]\ge1-\alpha$。证明：事件 $\{o_t\in\mathcal H_t\}$ 蕴含 $b(x_t;\mathcal V_v(o_t))\ge b_{percept}\ge\delta_b$（单调性），故 $\{\text{证书有效}\}\supseteq\{o_t\in\mathcal H_t\}$，取概率即得。边界：覆盖为**边缘**保证，条件覆盖需额外假设；开放世界漂移破坏可交换性时失效（见风险 R153）。QED（边界）。

**命题 42（裕度锚定更新 ⇒ 证书漂移界）**：设 Margin-EWC 使 $\Delta\theta=\theta'-\theta_k$ 满足 $\Delta\theta^\top\Omega_k\Delta\theta\le2\epsilon/\lambda$（$\epsilon$ 为允许的新任务损失增量）。裕度一阶展开 $\hat\delta_k(\theta')\approx\delta_k+\nabla_\theta\delta_k^\top\Delta\theta$，则
$$D_k\le\|\Omega_k^{-1/2}\nabla_\theta\delta_k\|_2\cdot\sqrt{2\epsilon/\lambda}.$$
故给定漂移预算 $\delta_{drift}$，可取 $\lambda\ge 2\epsilon\|\Omega_k^{-1/2}\nabla_\theta\delta_k\|_2^2/\delta_{drift}^2$ 保证未被隔离的条目 $D_k\le\delta_{drift}$。证明：Cauchy–Schwarz + $\Omega_k$ 加权范数。边界：一阶近似、$\Omega_k$ 对角近似、裕度非光滑处误差——由 $R_{drift}$ 覆盖。QED（边界）。

**命题 43（漂移隔离的假阴性控制）**：若漂移残差在独立见证（不同检测器/独立力觉/新鲜校准）上 conformal 校准，则"真实漂移超预算却未被隔离"的假阴性率 $\le\beta$；隔离律据此控制漏检漂移。证明：conformal 尾概率 + 单调判定。边界：若见证与被监控模型同源（同检测器、同账本），可交换性不成立，命题失效——此即 R155，须由独立传感交叉验证补强。QED（条件性）。

**命题 44（安全引导主动感知的样本复杂度）**：设安全关键区域概率质量 $\rho_{crit}$，均匀采样达到证书域覆盖需 $N_{unif}$ 次；采集函数 $a=\mathrm{Unc}\cdot\mathrm{Crit}$ 下所需复核次数期望满足 $\mathbb E[N_{target}]\le N_{unif}\cdot\rho_{crit}^{-1}$（以关键区优先填充）。证明：重要性采样方差界 + 关键区优先覆盖。边界：$\mathrm{Crit}$ 估计误差与主动采样偏差会削弱加速，靠重要性校正回灌缓解（定义 27）。QED（边界）。

## 9. 复杂度汇总

| 环节 | 复杂度 | 延迟 | 备注 |
|---|---|---|---|
| I104 检测假设集 | $O(1)$ 阈值 + $O(\|\mathcal H_t\|n_o)$ | <3ms | $\|\mathcal H_t\|\le20$ |
| I105 感知条件 CBF | $O(\|\mathcal H_t\|\cdot n_{cbf})$ | <2ms | 取最坏 |
| I106 见证重算/漂移 | $O(\|\text{active}\|)$ | 异步分钟级 | Margin-EWC 对角 $O(\sum d_\theta)$ |
| I107 安全引导感知 | $O(\|\mathcal H_t\|n_{cand})$ | <5ms/次 | 类增量离线分钟级 |
| I108 联合投影 QP | $O(d_{imp}^3)$，$d_{imp}\approx108$ | 1–2.5ms | 约束 $\le40$ |
| I94/I101/I102/I103 继承 | 同 U28（+假设维） | +1–2ms | — |
| I93 八审 | 异步分钟级 | — | 增感知/漂移审 |

## 10. 规格契约（继承 U20–U28 + v29 新增/替代）

| 编号 | 条件 | 说明 |
|---|---|---|
| φ_DETCERT | $\square(\mathcal H_t\ \text{有效}\wedge b_{percept}=\min_{h\in\mathcal H_t}b(\cdot;\mathcal V_v(h)))$ | 检测假设集即证书域 |
| φ_PERCEPT | $\square(b_{percept}\ge\delta_b\wedge\text{覆盖率自检通过}\vee\text{保守阻抗})$ | 感知条件屏障 |
| φ_WITNESS | $\square(\text{active}\Rightarrow D_k\le\delta_{drift}\wedge\text{calib\_ver 可交换})$ | 证书见证与漂移 |
| φ_EWC | $\square(\theta\text{ 更新}\Rightarrow\sum_k(\theta-\theta_k)^\top\Omega_k(\theta-\theta_k)\le2\epsilon/\lambda)$ | 裕度锚定 |
| φ_OPENCLASS | $\square(\text{新类}\to\text{新见证}\wedge\text{旧条目重算漂移}\wedge\text{无 task ID 依赖})$ | 开放世界类增量 |
| φ_ACTIVE | $\square(\text{复核}\to a(x)=\mathrm{Unc}_D\cdot\mathrm{Crit}\wedge\text{重要性回灌})$ | 安全引导主动感知 |
| φ_IMP/φ_RAG/φ_LORA/φ_GEN/φ_TRIBAND/φ_ROLE/φ_INTF/φ_PORT/φ_WORLD/φ_TOPO/φ_CUT/φ_LOCK/φ_FLOWCERT/φ_TANKNET + U20–U28 全部 | 继承（φ_IMP 联合门升级为 $\min(r_{emp},b_{percept})$） | 兼容保留 |

## 11. 实验设计 E-U29

| 门 | 指标 | 阈值 |
|---|---|---|
| E129 检测假阴性地基 | 注入漏检/误分类（人→模特、输液管→背景）：证书误签率 vs U28；$b_{percept}$ 是否收紧 | 误签率=0 / 保守量≥真值 |
| E130 感知证书覆盖率 | 留出场景：实测证书有效率 vs conformal $1-\alpha$；条件覆盖率 | ≥1−α（边缘）/ 条件覆盖不显著退化 |
| E131 证书灾难性遗忘 | 连续增量更新后旧条目 $D_k$ 分布、隔离率、复检通过率、Margin-EWC vs 无锚定 | 漂移≤预算 / 隔离精准 / 裕度保持↑≥50% |
| E132 开放世界类增量 | 新类逐个到达：检测旧类遗忘率、新类召回、证书域跟随延迟 | 旧类遗忘≤x% / 新类召回≥y% / 延迟≤z |
| E133 安全引导主动感知 | 达到证书域覆盖所需复核数 vs 均匀采样；校准集偏差 | 次数≤命题 44 界 / 覆盖率不虚高 |
| E134 感知-阻抗联合降级 | 连续故障注入：降级链触发延迟、传递能、任务价值保持 | 同 U28 E125 + 感知维延迟≤命题界 |
| E135 假设集爆炸鲁棒 | 遮挡/未知物体密集场景：$\|\mathcal H_t\|$、证书可行率、任务完成率 | 可行率≥95% / 完成率不崩 |
| E136 硬件在环（感知版） | 端到端延迟（检测→证书→投影）、$b_{percept}$ 跟踪误差、见证重算时延 | ≤40ms / ≤x% / ≤分钟级 |

## 12. 风险登记

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R152 检测假阴性地基失效 | 漏检易损物使证书在错误世界成立，最隐蔽的致伤 | 高 | 1) 未知物体默认入易损集；2) 易损侧独立皮肤/力觉交叉验证；3) I71 定向注入漏检探伤 |
| R153 conformal 可交换性被开放世界破坏 | 新类出现时边缘覆盖失效，$b_{percept}$ 在预测集外完全失明 | 高 | 1) 在线覆盖率自检 + 版本化校准；2) 漂移即扩 $\mathcal H_t$/保守阻抗；3) 分位数回归给条件覆盖近似 |
| R154 Margin-EWC 锚定陈旧错误证书 | 保护了旧检测器下算错的旧裕度，越保护越稳地错 | 中-高 | 1) 见证含检测器版本，跨版本强制复检；2) 独立见证交叉验证；3) 隔离优先于保护 |
| R155 漂移监控与被监控同源 | 循环背书，$D_k$ 恒小、假阴性 | 中-高 | 1) 独立力觉/新鲜校准做见证；2) 命题 43 条件显式检查；3) 主动探伤注入漂移 |
| R156 假设集爆炸 | $\|\mathcal H_t\|$ 过大导致证书不可行、任务频繁中断 | 中 | 1) 假设集截断 top-K 保守取最坏；2) 未知物体聚类降维；3) 可行率监控触发保守模式 |
| R157 类增量检测遗忘 | 检测器侧灾难性遗忘，旧类漏检 → 证书域缺项 | 中 | 1) 冻结主干 + 小 exemplar；2) 旧类见证周期复检；3) 联赛含类增量对手 |
| R158 主动采样偏差污染校准 | 复核样本非随机，conformal 覆盖率虚高 | 中 | 1) 重要性加权回灌；2) 分层校准；3) 保留随机复核探针 |
| R159 见证存储膨胀 | 条目×见证×校准版本导致库膨胀、检索变慢 | 低-中 | 1) 见证摘要化（分位数/哈希）；2) 退役条目见证归档；3) 周期合并 |

## 13. 最值得押注

**I104–I108 OpenPerceptCert**：给 RivalFTC 破除第七个前提——「证书定义域是点估计易损集」「对象集封闭」「证书一次算好永久有效」。四点最精彩：其一，**检测即证书定义域**：conformal 预测集把"世界可能是什么"显式化，证书对整叠假设取最坏，检测不确定时裕度自动收薄（命题 41）——漏检从"没看见"变成"证书为之留出的保守量"，安全第一次把感知的不确定性算进账。其二，**持续学习即证书护航**：见证回放 + margin-Fisher 锚定 + 漂移隔离（命题 42、43），把"静默失效的旧证书"变成"显式隔离的待复检证书"，稳定性-可塑性之争在安全语境里有了第三种结局：可塑而不失证。其三，**证书反向指挥感知**：安全引导主动感知把复核预算投到"高不确定 × 高安全关键"处（命题 44），有限感知预算第一次按证书厚度分配。其四，**与 U28 无缝焊接**：$\min(r_{emp},b_{percept})$ 联合门、隔离条目退出组合、感知-阻抗联合降级链，U20–U28 全部机制保留。U29 不换身体、不换语言，只换"证书看见世界的方式"与"证书记住自己的方式"。

**最大风险**：conformal 的覆盖率是边缘的、依赖可交换性的，而开放世界新类恰在系统最需要证书时打破可交换性；漂移监控又用正在漂移的模型判断自己是否漂移，Margin-EWC 可能把旧检测器下算错的旧证书保护得更牢。**当前方案最大的风险：感知鲁棒证书的地基押在"预测集在新分布下仍覆盖、且漂移监控能独立于被监控模型"上；一旦新易损物落在预测集之外或监控同源循环背书，$b_{percept}$ 与 Margin-EWC 会合谋签发一张"看起来更保守、实则更自信"的假证书——它比 U28 的假半径更难察觉，因为它连'我可能看漏了'都写进了自己的合法性叙事。**
<!-- ARTIFACT:END -->
