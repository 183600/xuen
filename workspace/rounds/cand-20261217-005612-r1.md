# 玄 · 

> 本文件由 xuen 维护：「想法区」「产物区」跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行.

<!-- IDEA:START -->
# 想法区 · U54（灵感词：模块化设计 / 最优控制）

> 灵感驱动研究循环 · 第 1 轮（2026-12-17）· 模拟人类研究者思考过程 · 承接 U53
>
> **直觉驱动**：U53-DCCAR 用「开放集故障检测 + 屏蔽式行为克隆 + 协同覆盖审计」把 U52 的表格化诊断与手工重构换成了可学习组件，但它把整个恢复栈当成一个不可分的黑箱：检测器、策略、屏蔽器共享隐含假设（同一残差尺度、同一校准分布、同一场景图版本），最后只能靠**分布覆盖统计** $\Delta_{cov}$ 与 ESS 来担保「两个学习组件一起可用」。U53 自己指出的最大死穴正是——检测器与策略各自在名义集达标，却在策略诱导的偏移状态上互相喂错，形成学习栈内部的共模失效。问题的根不在「再训练一个更强的模型」，而在**架构与综合方式**：
>
> 1. **模块化设计**给出结构性修正：把恢复系统拆成带显式**假设—保证契约**的模块，接口类型化、无共享可变状态；每个模块声明「在什么假设下我保证什么」，组合是否成立必须逐条核对假设是否被环境或其它模块的保证所兑现。于是「联合能力」不再是「两个模型各自通过测试」的统计巧合，而是可组合、可替换、可运行时监测的证明义务；任一模块失配只能破坏自己的契约，边界之外被接口挡住，系统可按契约回退或重组。
> 2. **最优控制**给出性能与安全的统一：U53 的屏蔽只是「在安全集里找离行为克隆最近的动作者」，既不最优、也不给出恢复代价保证。把恢复写成带扰动与约束的**有限时域鲁棒最优控制**，用认证值函数与**可达—避碰管**求解；屏蔽器不再做启发式投影，而是在安全动作集里做一步最优备份，并只在 Bellman 残差证书有效时授权。安全由鲁棒管与契约保证，性能由最优值函数与其下界/上界差保证；学习模块只提供候选动作与初值，无法绕过不变式。
>
> 两者合力把安全责任再下沉一层：U53 的证书问「检测器与策略在观测分布上是否共同达标」；U54 的证书问「一组独立契约化的模块，能否在假设被运行时兑现的前提下，在鲁棒安全管内合成一条带代价证书的最优恢复轨迹」。这把「统计上互相覆盖」升级为「契约上可组合 + 最坏情况下有管 + 最优性有界」。
>
> **问题归纳**（继承 U53 定义 148–158，U52 137–147，U51 126–132 等）:
> 1. **单体学习栈无显式接口契约**：检测器、BC 策略、屏蔽器、中间件之间共享残差尺度/校准集/坐标/场景图版本等隐含假设，谁都不为对方的保证负责。
> 2. **统计覆盖无法给出最坏情况保证**：$\Delta_{cov}$ 与密度比 $w(X)$ 在支持集不重叠或小 ESS 时失真；策略诱导的 OOD 区域可以越过所有校准支持而不被显式拒绝。
> 3. **屏蔽只做最近点投影而非最优恢复**：$\arg\min_{a\in\mathcal A_{safe}}\|a-\pi_{BC}\|$ 没有代价函数与值函数，无法回答「这条路代价多大、离最优差多少」，长时域恢复可能保守或次优。
> 4. **模块故障无组合边界**：一个学习模块更新或失效后，哪些证书/配置失效、是否需要重签、依赖它的其它模块是否受污染，缺少形式化的组合与隔离规则。
> 5. **无模块切换与驻留管理**：故障发生后应切换检测/恢复模块集合，但没有面向离散配置的切换代价、驻留时间与稳定性约束，易抖振或切入不兼容组合。
> 6. **最优恢复未纳入热/能量/时延约束**：U53 只在屏蔽后做事后校验，没有把热预算、截止期与恢复代价一起纳入最优控制问题。
>
> **解法构想**:
> - **I541 ContractModule 契约化恢复模块**：每个恢复模块是一个假设—保证契约对象，显式声明接口类型、前置条件、保证、能力域、代价/热预算、版本哈希；安全关键保证必须来自离线证明或带假设监测的认证过程。
> - **I542 AssumeGuaranteeComposer 假设保证组合器**：按有向依赖图组合模块；组合合法当且仅当每个模块的假设被环境与其它模块的保证兑现，环依赖必须提供联合不变式；运行时假设监测器一旦发现越界立即摘除/降级相关模块。
> - **I543 RobustOptimalRecoveryMPC 鲁棒最优恢复**：把故障条件下的恢复写成带扰动集 $\mathcal W$ 与安全约束的有限时域 min-max 动态规划/MPC，目标包含任务误差、恢复时间、能量、热与切换代价；不可行时回退 $B_0$。
> - **I544 CertifiedValueFunction 认证值函数**：用模块化 critic 近似值函数，以 Bellman 残差 $\varepsilon_B$ 与区间/抽象解释给出 $V^{L}\le V^*\le V^{U}$；只有上下界间隙 $\le\delta_V$ 才允许用于授权与最优屏蔽。
> - **I545 ReachAvoidTube 可达—避碰管**：以 HJ/SOS/多面体/区间传播计算故障与扰动下所有可达状态的鲁棒管；管保持在安全集内且到达目标集才签发恢复能力。
> - **I546 OptimalSafetyShield 最优安全屏蔽**：$\pi^{\mathrm{opt}}_{shield}=\arg\min_{a\in\mathcal A_{safe}\cap\mathcal U_{conf}}[\ell(x,a)+\max_{w\in\mathcal W}\hat V(f(x,a,w))]$，最优性由认证值函数界支撑，安全性由管与 CBF 支撑；不可行或无值证书时切 $u_{fs}$。
> - **I547 HierarchicalConfigScheduler 分层模块配置调度**：慢时间尺度在配置集合上最小化包含切换代价与驻留时间约束的代价，快时间尺度跑连续最优控制；共同不变集与驻留时间保证切换稳定、无抖振。
> - **I548 CertV10ContractOptimal 契约—最优恢复证书**：$\mathrm{CertV10}=\mathrm{CertV9}\wedge$ 模块契约有效 $\wedge$ 组合有效 $\wedge$ 值函数界有效 $\wedge$ 鲁棒管有效 $\wedge$ 配置切换可回退；附带模块清单、契约假设兑现记录、配置轨迹、值函数界与鲁棒管摘要。
>
> **形式化定义**（U54 定义 159–170，继承 U53 定义 148–158，U52 定义 137–147，U51 定义 126–132，U50 120–125，U49 114–119，U48 114–119，U47 108–113）
>
> **定义 159（恢复模块与假设—保证契约）**: 一个恢复模块
> $$\mathcal M_j=(\Pi^{in}_j,\Pi^{out}_j,A_j,G_j,C_j,\mathrm{cap}_j,\mathrm{cost}_j,\mathrm{ver}_j),$$
> 其中 $\Pi^{in}_j,\Pi^{out}_j$ 为类型化输入/输出端口，$A_j$ 为对环境和相邻模块输入的假设谓词，$G_j$ 为对输出状态/动作/证书的保证谓词，$C_j\subseteq\mathcal X\times\mathcal Z$ 为认证能力域，$\mathrm{cap}_j$ 为能力描述（可处理故障类、性能、时延），$\mathrm{cost}_j$ 为资源（热/能量/算力）预算。模块满足契约当且仅当
> $$\forall x\in C_j:\quad A_j(x,\text{邻居输出})\ \Rightarrow\ G_j(x,\Pi^{out}_j). \tag{159a}$$
> 学习模块（检测器、BC 策略）只有在输出经最优安全屏蔽/假设监测器约束时才能作为契约模块参与组合；其「保证」不允许包含对分布外行为的无条件安全声明。
>
> **定义 160（模块化体系结构与组合语义）**: 系统架构
> $$\mathfrak A=(\mathcal M,\mathrm{Conn},\otimes,\mathcal C),$$
> 其中 $\mathcal M=\{\mathcal M_j\}$ 为模块库，$\mathrm{Conn}$ 为类型化端口连接，$\otimes$ 为并行组合算子，$\mathcal C$ 为合法配置集合。模块之间除经认证的黑板/契约端口外**无共享可变状态**；任意配置 $c\in\mathcal C$ 的语义由组合算子的迹语义导出。模块具有能力描述与可替换性：若 $\mathrm{cap}(\mathcal M_j)$ 被 $\mathrm{cap}(\mathcal M_{j'})$ 覆盖且核心保证不弱，则允许在同一端口处热替换并保留版本哈希链。
>
> **定义 161（假设—保证组合与运行时假设监测）**: 对配置 $c$ 中的模块集合 $S(c)$，组合契约成立当且仅当
> $$\mathrm{ComposeOK}(c)\iff \left(\forall j\in S(c),\ \text{假设 }A_j\text{ 被环境 }E\text{ 与 }\bigwedge_{i\in S(c)\setminus\{j\}}G_i\text{ 兑现}\right)$$
> 且模块依赖图要么无环，要么存在经验证的联合不变式 $\mathcal I_c$ 使环上假设与保证在 $\mathcal I_c$ 内互洽。运行时对每个已声明假设配置监测器 $\mathrm{Mon}_j$；若某个 $A_j$ 被观测违反，则立即将 $\mathcal M_j$ 降到影子/摘除并触发配置重组，禁止「未兑现假设继续输出」。
>
> **定义 162（约束最优恢复问题）**: 故障对象 $o$ 下的离散时间动态
> $$x_{t+1}=f(x_t,u_t,w_t),\quad w_t\in\mathcal W,\quad u_t\in\mathcal U_c,$$
> 其中 $\mathcal W$ 覆盖模型误差、接触与扰动，$\mathcal U_c$ 为当前配置允许的控制集。安全集 $\mathcal S$、目标集 $\mathcal T$、时域 $H$。鲁棒最优恢复值为
> $$V^*_o(x)=\min_{\pi}\ \max_{\{w_t\}\subset\mathcal W}\left[\ell_T(x_H)+\sum_{k=0}^{H-1}\ell(x_k,u_k)+r_{sw}(c_k,c_{k+1})\right] \tag{162a}$$
> 约束 $x_k\in\mathcal S\ \forall k\le H$，且存在 $h\le H$ 使 $x_h\in\mathcal T$。若该鲁棒可达—避碰问题不可行或最优值超过任务预算 $\bar J$，则不允许宣称恢复能力，回退 $B_0$。
>
> **定义 163（认证值函数与 Bellman 残差界）**: 设鲁棒 Bellman 算子为 $(\mathcal T V)(x)=\min_{u}\max_{w}[\ell(x,u)+V(f(x,u,w))]$。以模块化 critic 近似 $\hat V$，Bellman 残差
> $$\varepsilon_B=\sup_{x\in C}\big|(\mathcal T\hat V)(x)-\hat V(x)\big|. \tag{163a}$$
> 有限时域 $H$ 上有 $|V^*-\hat V|\le H\varepsilon_B$；无限折扣时域有 $\le\varepsilon_B/(1-\gamma)$。用区间/抽象解释同时给出证书界 $V^{L}\le V^*\le V^{U}$，当 $V^{U}-V^{L}\le\delta_V$ 时称值函数已认证。仅认证值函数可用于动作授权与最优屏蔽；未认证时降级到保守策略或 $B_0$。
>
> **定义 164（鲁棒可达—避碰管）**: 给定初始集 $\mathcal X_0$、扰动集 $\mathcal W$ 与政策类，定义第 $k$ 步可达集 $\mathcal R_{k+1}=\{f(x,u,w):x\in\mathcal R_k,u\in\mathcal U_c,w\in\mathcal W\}$。鲁棒可达—避碰管 $\mathcal T_H=\{\mathcal R_k\}_{k=0}^{H}$ 满足 $\mathcal R_k\subseteq\mathcal S$（$k\le H$）且存在 $h$ 使 $\mathcal R_h\subseteq\mathcal T$。管内鲁棒裕度
> $$\gamma_{tube}=\min_{k\le H}\mathrm{dist}(\mathcal R_k,\mathcal S^c)>0. \tag{164a}$$
> 管可由 Hamilton–Jacobi 可达性、SOS/Lyapunov、多面体/区间传播或采样—覆盖验证计算（并对计算误差加上界）。若管为空、裕度非正或扰动集假设未认证，则配置不可签发 CertV10。
>
> **定义 165（最优安全屏蔽）**: 在继承 U53 的 CBF/共形认证动作集 $\mathcal A_{safe}(x)$ 与配置控制集 $\mathcal U_c$ 内，最优屏蔽输出
> $$\pi_{shield}^{opt}(x,o)=\arg\min_{u\in\mathcal A_{safe}(x)\cap\mathcal U_c}\left[\ell(x,u)+\max_{w\in\mathcal W}\hat V_o(f(x,u,w))\right], \tag{165a}$$
> 相等时以 U53 的 BC 动作作平局打破；若 $\mathcal A_{safe}(x)\cap\mathcal U_c=\varnothing$ 或命令动作的认证值函数间隙 $\le\delta_V$，则输出 $u_{fs}\in\mathcal U_{B_0}$。其安全性不依赖 $\pi_{BC}$ 的质量（由 $\mathcal A_{safe}$ 与管保证），其性能次优性由 $\varepsilon_B$ 提供界，故比 U53 的最近点屏蔽多了可量化的最优性证书。
>
> **定义 166（分层模块切换与驻留时间）**: 设配置集合 $\mathcal C$ 与切换时刻序列 $\{t_k\}$。上层的配置调度器在慢时间尺度 $\Delta_{cfg}$ 上求解
> $$c^\star=\arg\min_{\{c_k\}}\ \sum_k \bar V_{c_k}(x_{t_k})+r_{sw}(c_k,c_{k+1}), \tag{166a}$$
> 受最小驻留时间 $t_{k+1}-t_k\ge\tau_{dwell}$、最大切换次数 $N_{sw}$、组合契约 $\mathrm{ComposeOK}(c_k)$ 与热/能量约束；下层的连续最优控制器在固定 $c_k$ 上求解定义 162。若各配置的认证管共享一个受控不变集 $\mathcal I_{common}$，且切换在 $\mathcal I_{common}$ 内的静态点或满足驻留时间，则任意切换序列保持安全；否则禁止切换并保持当前配置或回退 $B_0$。
>
> **定义 167（组合契约覆盖审计）**: 对配置 $c$ 与管 $\mathcal T_H$，不再仅依赖密度比覆盖，而要求**契约覆盖**：
> $$\mathrm{CoverOK}(c)\iff \forall x\in\mathcal T_H,\ \exists j\in S(c):\ x\in C_j\wedge A_j\text{ 被兑现}\wedge \mathrm{Risk}^{UCB}_j(x)\le\alpha_{rec}(c), \tag{167a}$$
> 且值函数认证与管裕度均通过。U53 的协同覆盖审计 $\Delta_{cov}$/ESS 保留为观测分布的辅助诊断，但**不能替代**最坏情况管与契约覆盖；当 $x\notin\cup_j C_j$ 或存在未兑现假设时，拒绝签发而不是报告一个乐观的平均风险。
>
> **定义 168（模块库、隔离与资源预算）**: 模块库以版本化条目存储 $(\mathcal M_j,\mathrm{ver}_j,\mathrm{hash}_j)$；任一模块失效时，配置语义精确移除其输出并转入备选配置或基线，且故障不得通过接口修改其它模块的契约与授权。模块切换的热/能量代价计入预算：
> $$E_{budget}(H)=E_{ctrl}(H)+\sum_k E_{sw}(c_k,c_{k+1})\le \bar E, \tag{168a}$$
> 与继承的 U51/U53 热预算一致；超出预算则禁止高耗能配置，只允许低耗/基线配置。
>
> **定义 169（模块契约—最优恢复证书 CertV10）**:
> $$\mathrm{CertV10}(\phi,t)=\mathrm{CertV9}(\phi,t)\wedge\mathrm{ContractValid}(c_t,t)\wedge\mathrm{ComposeOK}(c_t)\wedge\mathrm{ValueCertified}(o,t)\wedge\mathrm{TubeOK}(c_t,t)\wedge\mathrm{ReconfigOK}(t), \tag{169a}$$
> 其中 $\mathrm{ContractValid}$ 要求每个活跃模块契约在其域内成立且假设已被兑现，$\mathrm{ValueCertified}$ 要求 $V^U-V^L\le\delta_V$，$\mathrm{TubeOK}$ 要求 $\gamma_{tube}>0$ 与管包含于安全/目标集，$\mathrm{ReconfigOK}$ 要求配置切换有合法驻留/回退方案。证书附 manifest：模块版本哈希、契约与假设兑现记录、配置与切换序列、值函数上下界、鲁棒管摘要、热/能量预算结算。任一条件过期/失效即降到 G2/G3 或切 $B_0$ 并记账。
>
> **定义 170（最优恢复账本与归因结算）**: 账本按拍记录活跃配置、模块/版本、契约假设监测值、值函数界、管裕度、实际动作、恢复代价、切换事件与资源消耗；事故可沿「故障对象→配置→模块→假设违约→最优屏蔽动作」回溯。结算沿用 U48/U51/U53：
> $$\mathrm{Settlement}(\iota)=\text{许可基础费}+\text{性能/恢复奖励}-\text{契约与值函数风险准备金}-\text{切换与探测成本}-\text{事故归因责任}; \tag{170a}$$
> 未认证值函数、未兑现假设或无管支持的配置不得计入可部署能力收入。
>
> **复杂度分析**: 契约组合检查 $O(\sum_j |\mathrm{Port}_j|+|\mathcal E_{dep}|)$；运行时假设监测 $O(1)$/假设/拍；值函数离线预计算（缓存网格/模块 critic 前向）$O(|\mathcal U|\cdot|\mathcal W|\cdot H)$/状态或增量；在线最优屏蔽为 $O(|\mathcal A_{safe}|)$ 查表或小维 $O(p^3)$ QP；鲁棒管离线/事件驱动计算（HJ/SOS/区间传播），在线只查表/边界校验；分层配置调度在 $|\mathcal C|\approx$ 数十的离散集合上做短时域 DP，$O(|\mathcal C|^2 K)$；新增在线延迟 <1–2ms，平均热成本低于 U53 因最优管可减少无谓保守复检与频繁事务回滚。
>
> **风险**: 契约假设与真实接口不一致；鲁棒扰动集 $\mathcal W$ 低估或模型失配导致管外状态；值函数近似误差/抽象解释过松使 $\delta_V$ 不可达；模块组合状态/配置空间爆炸；运行时假设监测器误报/漏报；模块热替换导致不一致状态；切换代价与驻留时间造成恢复延迟；多模块共同依赖同一隐性变量（认证/坐标/场景图）仍可共模失效；最优控制计算/热预算挤占任务；契约与值证书审计成本。
>
> **最大风险**: **契约、模型与扰动集的元级假设错误会成为新的共模单点**——模块化组合与鲁棒最优管都建立在「接口假设已列全、动力学/接触模型正确、扰动上界保守」之上；若这些假设本身遗漏了某个跨模块共享的隐性变量（如坐标/校准/场景图偏移）或低估了扰动，所有模块会各自在契约内「正确地」履约，而组合证书与最优值函数会为错误的模型背书，且比 U53 的统计覆盖更难被机载数据反驳。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 54. 模块化最优恢复系统 · Modular-Optimal Reconfigurable Recovery (MORR) · UniBot-V1 标准机 · CertV10 模块契约与最优恢复证书 · ContractModule 契约化恢复模块 · AssumeGuaranteeComposer 假设保证组合器 · RobustOptimalRecoveryMPC 鲁棒最优恢复 MPC · CertifiedValueFunction 认证值函数 · ReachAvoidTube 可达—避碰管 · OptimalSafetyShield 最优安全屏蔽 · HierarchicalConfigScheduler 分层模块配置调度器 · ContractCoverageAudit 契约覆盖审计

**动机**: U53-DCCAR 用开放集目标检测把残差升级为时空张量、用屏蔽式行为克隆从专家恢复演示学习重构，并以协同覆盖审计把检测器与策略共同举证，把证书推进到 CertV9。但它有两个结构性缺口：

- **单体学习栈的隐含共模**：检测器 $D_\theta$、BC 策略 $\pi_{BC}$、屏蔽器与中间件之间共享大量未声明的假设（残差归一化尺度、校准分布、场景图版本、控制周期）；U53 只能用统计覆盖 $\Delta_{cov}$ 与密度比 $w(X)$ 去近似「联合可用」，一旦支持集不重叠或 ESS 小，证书就会诚实地为偏移状态背书。
- **恢复只求安全、不求最优**：U53 的屏蔽是「在认证动作集里找离 BC 最近的动作者」，没有代价函数、值函数与恢复代价上界；对于长时域多故障恢复，它既可能保守（忽略热/能量/时延）也可能次优，且无法回答「这条恢复轨迹离最优差多少」。

本轮用「模块化设计」与「最优控制」完成架构层与控制层的结构性跃迁：

- **模块化设计**把恢复栈拆成带显式**假设—保证契约**的模块：类型化端口、无共享可变状态、运行时假设监测、可组合与可热替换。组合合法与否不再靠「各自测试通过」，而是要求每个模块的假设被环境或其它模块的保证逐条兑现；任一模块越界只能破坏自己的契约，边界外由接口挡住并可回退/重组。
- **最优控制**把恢复从启发式投影升级为带扰动与约束的**有限时域鲁棒最优控制**：用鲁棒 Bellman 方程定义最优恢复值，用认证值函数（Bellman 残差 + 上下界区间）约束授权，用**可达—避碰管**承载最坏情况安全，用最优安全屏蔽在安全动作集中做一步 Bellman 备份；再把离散模块配置选择与连续最优控制组成**分层切换最优控制**，用驻留时间与共同不变集抑制抖振。

核心转向：**U53 的 CertV9 是「检测器与策略在观测分布上共同达标」的统计证书；U54 的 CertV10 是「一组独立契约化的模块，在假设被运行时兑现的前提下，于鲁棒安全管内合成带最优性证书的恢复轨迹」的组合证书**。安全责任从「两个学习模型是否互相覆盖」下沉为两条与学习质量解耦的锚：**契约组合不变量**与**鲁棒最优控制管/值函数界**。

**符号继承**: U53 定义 148–158（残差时空张量 $X_t$、故障对象 $o$、开放集检测器 $D_\theta$、检测能力 $(fault\text{-}mAP,R_{sw})$、专家演示 $\mathcal D_{exp}$、BC 策略 $\pi_{BC}$、认证动作集 $\mathcal A_{safe}$、协同覆盖 $\Delta_{cov}$、可恢复集 $\mathcal RCI_o$、CertV9）；U52 定义 137–147（安全契约中间件 $M_{FT}$、故障模型 $\sigma$、虚拟传感器/执行器、控制分配、CBF、$\mathcal RCI_f$、CertV8、事务、保证等级、冗余链）；U51 126–132；U50 120–125；U49 114–119；U48 114–119；U47 108–113。新增：模块契约 $(A_j,G_j,C_j)$、组合算子 $\otimes$、配置 $c\in\mathcal C$、运行时假设监测器 $\mathrm{Mon}_j$、鲁棒扰动集 $\mathcal W$、最优恢复值函数 $V^*_o$、认证值函数界 $[V^L,V^U]$、Bellman 残差 $\varepsilon_B$、可达—避碰管 $\mathcal T_H$、管裕度 $\gamma_{tube}$、最优安全屏蔽 $\pi_{shield}^{opt}$、驻留时间 $\tau_{dwell}$、共同不变集 $\mathcal I_{common}$、配置调度器、契约覆盖审计、CertV10。

### 形式化定义（U54 定义 159–170，继承 U53 定义 148–158，U52 定义 137–147，U51 126–132，U50 120–125，U49 114–119，U48 114–119，U47 108–113）

**定义 159（恢复模块与假设—保证契约）**: 一个恢复模块
$$\mathcal M_j=(\Pi^{in}_j,\Pi^{out}_j,A_j,G_j,C_j,\mathrm{cap}_j,\mathrm{cost}_j,\mathrm{ver}_j),$$
其中 $\Pi^{in}_j,\Pi^{out}_j$ 为类型化输入/输出端口，$A_j$ 为对环境和相邻模块输入的假设谓词，$G_j$ 为对输出状态/动作/证书的保证谓词，$C_j\subseteq\mathcal X\times\mathcal Z$ 为认证能力域，$\mathrm{cap}_j$ 为能力描述（可处理故障类、性能、时延），$\mathrm{cost}_j$ 为资源（热/能量/算力）预算。模块满足契约当且仅当
$$\forall x\in C_j:\quad A_j(x,\text{邻居输出})\ \Rightarrow\ G_j(x,\Pi^{out}_j). \tag{159a}$$
学习模块（检测器、BC 策略）只有在输出经最优安全屏蔽/假设监测器约束时才能作为契约模块参与组合；其「保证」不允许包含对分布外行为的无条件安全声明。

**定义 160（模块化体系结构与组合语义）**: 系统架构
$$\mathfrak A=(\mathcal M,\mathrm{Conn},\otimes,\mathcal C),$$
其中 $\mathcal M=\{\mathcal M_j\}$ 为模块库，$\mathrm{Conn}$ 为类型化端口连接，$\otimes$ 为并行组合算子，$\mathcal C$ 为合法配置集合。模块之间除经认证的黑板/契约端口外**无共享可变状态**；任意配置 $c\in\mathcal C$ 的语义由组合算子的迹语义导出。模块具有能力描述与可替换性：若 $\mathrm{cap}(\mathcal M_j)$ 被 $\mathrm{cap}(\mathcal M_{j'})$ 覆盖且核心保证不弱，则允许在同一端口处热替换并保留版本哈希链。

**定义 161（假设—保证组合与运行时假设监测）**: 对配置 $c$ 中的模块集合 $S(c)$，组合契约成立当且仅当
$$\mathrm{ComposeOK}(c)\iff \left(\forall j\in S(c),\ \text{假设 }A_j\text{ 被环境 }E\text{ 与 }\bigwedge_{i\in S(c)\setminus\{j\}}G_i\text{ 兑现}\right)$$
且模块依赖图要么无环，要么存在经验证的联合不变式 $\mathcal I_c$ 使环上假设与保证在 $\mathcal I_c$ 内互洽。运行时对每个已声明假设配置监测器 $\mathrm{Mon}_j$；若某个 $A_j$ 被观测违反，则立即将 $\mathcal M_j$ 降到影子/摘除并触发配置重组，禁止「未兑现假设继续输出」。

**定义 162（约束最优恢复问题）**: 故障对象 $o$ 下的离散时间动态
$$x_{t+1}=f(x_t,u_t,w_t),\quad w_t\in\mathcal W,\quad u_t\in\mathcal U_c,$$
其中 $\mathcal W$ 覆盖模型误差、接触与扰动，$\mathcal U_c$ 为当前配置允许的控制集。安全集 $\mathcal S$、目标集 $\mathcal T$、时域 $H$。鲁棒最优恢复值为
$$V^*_o(x)=\min_{\pi}\ \max_{\{w_t\}\subset\mathcal W}\left[\ell_T(x_H)+\sum_{k=0}^{H-1}\ell(x_k,u_k)+r_{sw}(c_k,c_{k+1})\right] \tag{162a}$$
约束 $x_k\in\mathcal S\ \forall k\le H$，且存在 $h\le H$ 使 $x_h\in\mathcal T$。若该鲁棒可达—避碰问题不可行或最优值超过任务预算 $\bar J$，则不允许宣称恢复能力，回退 $B_0$。

**定义 163（认证值函数与 Bellman 残差界）**: 设鲁棒 Bellman 算子为 $(\mathcal T V)(x)=\min_{u}\max_{w}[\ell(x,u)+V(f(x,u,w))]$。以模块化 critic 近似 $\hat V$，Bellman 残差
$$\varepsilon_B=\sup_{x\in C}\big|(\mathcal T\hat V)(x)-\hat V(x)\big|. \tag{163a}$$
有限时域 $H$ 上有 $|V^*-\hat V|\le H\varepsilon_B$；无限折扣时域有 $\le\varepsilon_B/(1-\gamma)$。用区间/抽象解释同时给出证书界 $V^{L}\le V^*\le V^{U}$，当 $V^{U}-V^{L}\le\delta_V$ 时称值函数已认证。仅认证值函数可用于动作授权与最优屏蔽；未认证时降级到保守策略或 $B_0$。

**定义 164（鲁棒可达—避碰管）**: 给定初始集 $\mathcal X_0$、扰动集 $\mathcal W$ 与政策类，定义第 $k$ 步可达集
$$\mathcal R_0=\mathcal X_0,\qquad \mathcal R_{k+1}=\{f(x,u,w):x\in\mathcal R_k,u\in\mathcal U_c,w\in\mathcal W\}.$$
鲁棒可达—避碰管 $\mathcal T_H=\{\mathcal R_k\}_{k=0}^{H}$ 满足 $\mathcal R_k\subseteq\mathcal S$（$k\le H$）且存在 $h$ 使 $\mathcal R_h\subseteq\mathcal T$。管内鲁棒裕度
$$\gamma_{tube}=\min_{k\le H}\mathrm{dist}(\mathcal R_k,\mathcal S^c)>0. \tag{164a}$$
管可由 Hamilton–Jacobi 可达性、SOS/Lyapunov、多面体/区间传播或采样—覆盖验证计算（并对计算误差加上界）。若管为空、裕度非正或扰动集假设未认证，则配置不可签发 CertV10。

**定义 165（最优安全屏蔽）**: 在继承 U53 的 CBF/共形认证动作集 $\mathcal A_{safe}(x)$ 与配置控制集 $\mathcal U_c$ 内，最优屏蔽输出
$$\pi_{shield}^{opt}(x,o)=\arg\min_{u\in\mathcal A_{safe}(x)\cap\mathcal U_c}\left[\ell(x,u)+\max_{w\in\mathcal W}\hat V_o(f(x,u,w))\right], \tag{165a}$$
相等时以 U53 的 BC 动作作平局打破；若 $\mathcal A_{safe}(x)\cap\mathcal U_c=\varnothing$ 或命令动作的认证值函数间隙 $\le\delta_V$ 不满足，则输出 $u_{fs}\in\mathcal U_{B_0}$。其安全性不依赖 $\pi_{BC}$ 的质量（由 $\mathcal A_{safe}$ 与管保证），其性能次优性由 $\varepsilon_B$ 提供界，故比 U53 的最近点屏蔽多了可量化的最优性证书。

**定义 166（分层模块切换与驻留时间）**: 设配置集合 $\mathcal C$ 与切换时刻序列 $\{t_k\}$。上层的配置调度器在慢时间尺度 $\Delta_{cfg}$ 上求解
$$c^\star=\arg\min_{\{c_k\}}\ \sum_k \bar V_{c_k}(x_{t_k})+r_{sw}(c_k,c_{k+1}), \tag{166a}$$
受最小驻留时间 $t_{k+1}-t_k\ge\tau_{dwell}$、最大切换次数 $N_{sw}$、组合契约 $\mathrm{ComposeOK}(c_k)$ 与热/能量约束；下层的连续最优控制器在固定 $c_k$ 上求解定义 162。若各配置的认证管共享一个受控不变集 $\mathcal I_{common}$，且切换在 $\mathcal I_{common}$ 内的静态点或满足驻留时间，则任意切换序列保持安全；否则禁止切换并保持当前配置或回退 $B_0$。

**定义 167（组合契约覆盖审计）**: 对配置 $c$ 与管 $\mathcal T_H$，不再仅依赖密度比覆盖，而要求**契约覆盖**：
$$\mathrm{CoverOK}(c)\iff \forall x\in\mathcal T_H,\ \exists j\in S(c):\ x\in C_j\wedge A_j\text{ 被兑现}\wedge \mathrm{Risk}^{UCB}_j(x)\le\alpha_{rec}(c), \tag{167a}$$
且值函数认证与管裕度均通过。U53 的协同覆盖审计 $\Delta_{cov}$/ESS 保留为观测分布的辅助诊断，但**不能替代**最坏情况管与契约覆盖；当 $x\notin\cup_j C_j$ 或存在未兑现假设时，拒绝签发而不是报告一个乐观的平均风险。

**定义 168（模块库、隔离与资源预算）**: 模块库以版本化条目存储 $(\mathcal M_j,\mathrm{ver}_j,\mathrm{hash}_j)$；任一模块失效时，配置语义精确移除其输出并转入备选配置或基线，且故障不得通过接口修改其它模块的契约与授权。模块切换的热/能量代价计入预算：
$$E_{budget}(H)=E_{ctrl}(H)+\sum_k E_{sw}(c_k,c_{k+1})\le \bar E, \tag{168a}$$
与继承的 U51/U53 热预算一致；超出预算则禁止高耗能配置，只允许低耗/基线配置。

**定义 169（模块契约—最优恢复证书 CertV10）**:
$$\mathrm{CertV10}(\phi,t)=\mathrm{CertV9}(\phi,t)\wedge\mathrm{ContractValid}(c_t,t)\wedge\mathrm{ComposeOK}(c_t)\wedge\mathrm{ValueCertified}(o,t)\wedge\mathrm{TubeOK}(c_t,t)\wedge\mathrm{ReconfigOK}(t), \tag{169a}$$
其中 $\mathrm{ContractValid}$ 要求每个活跃模块契约在其域内成立且假设已被兑现，$\mathrm{ValueCertified}$ 要求 $V^U-V^L\le\delta_V$，$\mathrm{TubeOK}$ 要求 $\gamma_{tube}>0$ 与管包含于安全/目标集，$\mathrm{ReconfigOK}$ 要求配置切换有合法驻留/回退方案。证书附 manifest：模块版本哈希、契约与假设兑现记录、配置与切换序列、值函数上下界、鲁棒管摘要、热/能量预算结算。任一条件过期/失效即降到 G2/G3 或切 $B_0$ 并记账。

**定义 170（最优恢复账本与归因结算）**: 账本按拍记录活跃配置、模块/版本、契约假设监测值、值函数界、管裕度、实际动作、恢复代价、切换事件与资源消耗；事故可沿「故障对象→配置→模块→假设违约→最优屏蔽动作」回溯。结算沿用 U48/U51/U53：
$$\mathrm{Settlement}(\iota)=\text{许可基础费}+\text{性能/恢复奖励}-\text{契约与值函数风险准备金}-\text{切换与探测成本}-\text{事故归因责任}; \tag{170a}$$
未认证值函数、未兑现假设或无管支持的配置不得计入可部署能力收入。

### 算法 U54-MORR（Modular-Optimal Reconfigurable Recovery）

```python
# ── 运行时：契约组合 → 分层配置调度 → 最优屏蔽/鲁棒管 → 事务提交 ──
def U54_MORR_tick(fleet_F, Map, M_bus, M_FT, t_cycle):
    # 0. 继承 U53：残差张量 + 开放集检测 + 故障对象账本
    X_t = build_residual_tensor(fleet_F, Map, channels=Map.res_channels,
                                window=Map.W, conformal_scale=Map.delta_c)
    Z_t = build_context(fleet_F, Map, scene_graph=Map.scene_graph_version)
    M_FT.reset_tick()
    O_t = M_FT.detect_objects(X_t, Z_t, Map)          # 继承 U53 定义 150/151

    # 1. 运行时假设监测：任何模块假设被违反即摘除/降级（定义 161）
    for j, mon in Map.assumption_monitors.items():
        if not mon.check(O_t, X_t, Z_t, Map.xhat):
            Map.modules.demote_or_remove(j, reason="assumption_violated")
            Map.log_event("assumption_violation", module=j, faults=O_t)

    # 2. 分层配置调度（定义 166；慢时间尺度/事件触发）
    if Map.config_scheduler.due(t_cycle, O_t) or Map.config is None:
        candidate_cfgs = Map.config_library.filter(
            compose_ok=Map.composer.ComposeOK,
            contract_coverage=Map.contract_audit,
            budget_ok=Map.energy_thermal_budget,
            dwell_ok=Map.config_scheduler.dwell_ok(t_cycle))
        Map.config = Map.config_scheduler.select(
            candidates=candidate_cfgs, state=Map.xhat, faults=O_t,
            value_cache=Map.certified_value, switch_cost=Map.r_sw,
            tau_dwell=Map.tau_dwell, horizon=Map.K_cfg)

    c_t = Map.config
    # 3. 组合契约与契约覆盖审计（定义 161/167）
    if not M_FT.composer.ComposeOK(c_t):
        Map.force_grade("G3", reason="composition_failed")
        c_t = Map.fallback_config(c_t)               # 备选配置或 B0
        Map.config = c_t

    # 4. 每格：认证值函数 + 最优安全屏蔽（定义 163/164/165）
    requests = M_FT.collect_control_requests(fleet_F, Map, t_cycle)
    for phi, (v_des, task) in requests.items():
        o_phi = M_FT.objects_for_cell(O_t, phi)
        cert = Map.cert_v10.get(phi)
        grade = cert.guarantee_level if cert is not None else "G3"
        if grade == "G3" or not Map.contract_audit.CoverOK(c_t, phi):
            Map.command[phi] = M_FT.fail_safe_action(phi, fleet_F)
            continue

        # 候选动作集：继承 U53 CBF + 共形动作集，再与当前配置控制集求交
        A_safe = M_FT.certified_action_set(
            phi, Map.xhat[phi], Map.healthy_channel_set(fleet_F, Map),
            cbfs=Map.active_cbfs(phi), conf_set=Map.conformal_action(phi))
        A_safe = A_safe.intersect(Map.config_control_set(c_t, phi))
        # 认证值函数必须已签发上下界（定义 163）
        if A_safe.empty or not Map.certified_value.is_certified(phi, o_phi):
            Map.command[phi] = M_FT.fail_safe_action(phi, fleet_F)
            Map.log_event(phi, "optimal_shield_fallback", O_t); continue

        # 最优屏蔽：在安全集内做一步 Bellman 备份（定义 165）
        a_opt = M_FT.optimal_shield.select(
            state=Map.xhat[phi], fault_objects=o_phi,
            safe_actions=A_safe, value=Map.certified_value[phi, o_phi],
            disturbance_set=Map.W_robust, stage_cost=Map.stage_cost,
            bc_tiebreak=Map.policy_bc(phi, Map.xhat[phi], o_phi, task))
        if not Map.certified_value.action_gap_ok(phi, o_phi, a_opt):
            a_opt = M_FT.optimal_shield.conservative_action(
                phi, Map.xhat[phi], A_safe)
        Map.command[phi] = a_opt

    # 5. 鲁棒管校验与事务提交/回滚（定义 164/169；继承 U53 定义 144/158）
    for phi in Map.deployable_cells():
        tube_ok = Map.tube_verifier.check(
            phi, c_t, Map.xhat[phi], O_t,
            disturbance_set=Map.W_robust, margin=Map.gamma_tube)
        tx = M_FT.begin_transaction(phi, Map.command[phi], deadline=Delta_c)
        pre_ok = (tube_ok and M_FT.verify_contract(
            phi, Map.cert_v9.get(phi), Map.cert_v10.get(phi),
            residuals=Map.residuals, tx=tx,
            thermal_ok=(Map.thermal_budget(phi) >= Map.thermal_cost(phi)),
            value_ok=Map.certified_value.is_certified(phi, O_t),
            watchdog_ok=M_FT.watchdog_ok(phi)))
        if pre_ok:
            M_FT.commit(tx); Map.u_prev[phi] = Map.command[phi]
        else:
            M_FT.rollback_to_failsafe(phi, tau_sw)
            Map.log_event(phi, "transaction_rollback", O_t, tx.reason)

    ExecuteCommittedActions(fleet_F, Map)

    # 6. 账本：配置、契约兑现、值函数界、管裕度、切换、恢复代价
    M_bus.append_ledger_entries(
        fleet_F.export_modular_optimal_logs(
            config=Map.config_log, modules=Map.module_manifest,
            assumptions=Map.assumption_trace,
            value_bounds=Map.certified_value.bounds_log,
            tube_margins=Map.tube_verifier.margin_log,
            switches=Map.config_scheduler.switch_log,
            recovery_costs=Map.recovery_cost_log,
            faults=Map.fault_objects, cert_v9=Map.cert_v9,
            cert_v10=Map.cert_v10, energy_thermal=Map.energy_thermal_log))


# ── 学习/离线环：契约审计 → 值函数与鲁棒管 → 模块训练 → 组合覆盖 → CertV10 ──
def U54_MORR_learning_loop(ledger, Map, M_bus, fleet_F, expert):
    # 1. 模块库与契约审计（定义 159/160）：模块接口、假设、保证、版本
    Map.module_library.refresh_from_ledger(ledger.export_module_events())
    Map.composer = AssumeGuaranteeComposer(Map.module_library, Map.conn)
    for cfg in Map.config_library:
        if not Map.composer.ComposeOK(cfg):
            Map.config_library.disable(cfg, reason="contract_composition")

    # 2. 认证值函数：鲁棒 Bellman 残差 + 区间/抽象解释上下界（定义 163）
    Map.certified_value = CertifiedValueFunction.fit(
        dynamics_model=Map.dynamics, disturbance_set=Map.W_robust,
        stage_cost=Map.stage_cost, terminal_cost=Map.terminal_cost,
        critic=Map.value_critic, horizon=Map.H_rec,
        interval_engine=Map.interval_engine, delta_V=Map.delta_V)
    if not Map.certified_value.value_gap_ok():
        Map.require_recertification(reason="value_bound_gap",
                                    gap=Map.certified_value.gap)

    # 3. 鲁棒可达—避碰管（定义 164）：HJ/SOS/区间传播 + 计算误差上界
    for cfg in Map.config_library:
        Map.tube[cfg.name] = ReachAvoidTube.compute(
            cfg=cfg, initial_set=Map.X0, safe_set=Map.S,
            target_set=Map.T, disturbance_set=Map.W_robust,
            horizon=Map.H_rec, engine=Map.tube_engine,
            comp_error_bound=Map.tube_err)
        if Map.tube[cfg.name].empty or Map.tube[cfg.name].margin <= 0:
            Map.config_library.disable(cfg.name, reason="robust_tube")

    # 4. 学习模块按接口契约训练（定义 159）：检测器/BC 仅作候选来源
    Map.detector.fit(Map.fault_injection_traces, Map.residual_tensor_bank)
    Map.detector.calibrate_conformal(alpha_rec=Map.alpha_rec,
                                     alpha_fp=Map.alpha_fp,
                                     alpha_unk=Map.alpha_unk)
    Map.policy_bc = BehaviorClone(D=Map.D_exp, loss=Map.bc_loss)
    Map.conformal_action = CalibrateActionConformal(
        Map.policy_bc, Map.D_exp, alpha=Map.alpha_act)

    # 5. 组合契约覆盖审计（定义 167）：最坏管 + 假设兑现 + U53 辅助诊断
    Map.contract_audit = ContractCoverageAudit(
        configs=Map.config_library, tubes=Map.tube,
        contracts=Map.module_library.contracts,
        monitors=Map.assumption_monitors,
        value_cert=Map.certified_value,
        distributional_audit=Map.cov_audit if hasattr(Map, "cov_audit") else None,
        alpha_rec=Map.alpha_rec)
    if not Map.contract_audit.passed:
        Map.require_recertification(reason="contract_coverage_gap",
                                    failed=Map.contract_audit.failed_configs)

    # 6. 分层配置调度策略更新（定义 166）：离线求解小规模切换 DP/MDP
    Map.config_scheduler.fit(
        value_functions=Map.certified_value, switch_cost=Map.r_sw,
        tau_dwell=Map.tau_dwell, max_switches=Map.N_sw,
        common_invariant=Map.I_common, energy_budget=Map.E_budget)

    # 7. CertV10 重签发（定义 169）
    Map.config_library = Map.config_library.enable_passing(Map.contract_audit,
                                                          Map.tube,
                                                          Map.certified_value)
    for phi in Map.deployable_cells():
        c_t = Map.config_for_cell(phi)
        contract_ok = (Map.composer.ComposeOK(c_t)
                       and Map.contract_audit.CoverOK(c_t, phi))
        value_ok = Map.certified_value.is_certified(phi, Map.fault_objects_recent(phi))
        tube_ok = Map.tube_verifier.ok(c_t, phi)
        reconfig_ok = Map.config_scheduler.has_fallback(c_t, phi)
        Map.cert_v10[phi] = M_FT.evaluate_cert_v10(
            Map.cert_v9[phi], contract_ok, value_ok, tube_ok, reconfig_ok,
            config=c_t, value_bounds=Map.certified_value.bounds(phi),
            tube_margin=Map.tube[c_t].margin,
            contracts=Map.module_library.manifest(c_t))

    # 8. 常规学习（继承 U53/U52）
    Map.refit_multitask_GP(priority_weights=Map.prio, transfer_kernel=Map.d_ST)
    Map.update_claim_registry(ledger.new_claims())
    Map.recalibrate_conformal_thresholds(ledger.healthy_traces(), alpha=Map.alpha)
    Map.online_distill_step(ledger.t_cycle)

    # 9. 发布（含模块契约清单、值函数上下界、鲁棒管、配置与切换轨迹）
    publish(Map.vN, cert_v10=(
        Map.cert_v9, Map.cert_v10_levels,
        module_manifest=Map.module_library.manifest(),
        config_trace=Map.config_log,
        value_bounds=Map.certified_value.summary,
        tube_summaries=Map.tube_summary,
        contract_coverage=Map.contract_audit.summary,
        switching=Map.config_scheduler.summary,
        recovery_cost=Map.recovery_cost_log))
```

### 复杂度分析

| 阶段 | 复杂度 | 延迟/热成本 | 备注 |
|---|---|---|---|
| 残差张量与开放集检测 | 继承 U53（稀疏触发） | 非触发 <0.5ms；触发 20–40ms | 只多常数级上下文/接口 |
| 契约组合检查 | $O(\sum_j|\mathrm{Port}_j|+|\mathcal E_{dep}|)$ | <0.1ms | 配置变更/事件驱动 |
| 运行时假设监测 | $O(1)$/假设/拍 | <0.1ms | 边界谓词与阈值查表 |
| 最优屏蔽 Bellman 一步备份 | $O(|\mathcal A_{safe}|\cdot|\mathcal W_{sample}|)$ 或 $O(p^3)$ QP | <1ms/格 | 值函数/鲁棒模型预计算 |
| 认证值函数推理 | $O(|\theta_V|)$/格 | ~1ms/格 | 与 U53 BC 推理同量级 |
| 值函数残差/区间证书 | 离线/周期 | 分钟–小时级 | 区间传播/抽象解释批处理 |
| 鲁棒可达—避碰管 | 离线/事件驱动 | 秒–分钟级（HJ/SOS/多面体） | 缓存后在线只查表/边界 |
| 分层配置调度 | $O(|\mathcal C|^2 K)$ 短时域 DP | <1ms/事件 | $|\mathcal C|\approx$ 数十 |
| 模块切换 | 原子切换 + 状态迁移 | <2ms；受 $\tau_{dwell}$ | 热/能量预算显式计算 |
| CertV10 判定 | $O(1)$/格 | <0.1ms | 条件与哈希清单查表 |

**热/开销预算对比 U53**：最优屏蔽与认证值函数推理与 U53 的 BC 推理/共形屏蔽 QP 同量级；契约与假设监测为常数级边界检查；值函数证书与鲁棒管离线/事件驱动，不进入名义拍的关键路径；分层切换调度每 $\Delta_{cfg}$ 或故障事件触发。因最优管减少盲目保守复检与事务回滚，平均热成本目标为不高于 U53（名义拍 p99 ≤5ms、检测触发拍 p99 ≤40ms，平均新增热成本 ≤15%）。

### 正确性论证

**引理 21（假设—保证组合的健全性与隔離性）**: 若配置 $c$ 满足 $\mathrm{ComposeOK}(c)$、运行时每个模块的假设监测器未报警、且每个模块满足定义 159 的契约，则配置内所有模块的保证 $G_j$ 同时成立；移除任一模块 $j$ 只影响依赖其 $G_j$ 的假设，不得修改其它模块的契约或授权。证明：对 $\mathrm{ComposeOK}(c)$ 逐模块展开，$A_j$ 若由环境或其它模块的保证兑现，则由契约蕴含 $G_j$；运行时监测保证实际迹仍在 $A_j$ 域内；若某 $A_j$ 被违反，定义 161 的摘除/重组把 $j$ 从配置中移除，故其它模块的 $G_i$ 不受 $j$ 输出污染。∎

**引理 22（最优安全屏蔽的安全解耦与次优界）**: 若初始状态在鲁棒管 $\mathcal T_H$ 内、每拍 $\mathcal A_{safe}(x)\cap\mathcal U_c\neq\varnothing$、认证值函数满足 $V^U-V^L\le\delta_V$ 且 Bellman 残差为 $\varepsilon_B$，则定义 165 的最优屏蔽对任意 BC 输出（包括恶意/OOD）保持 $x_t\in\mathcal S$ 且存在 $h\le H$ 到达 $\mathcal T$ 或进入 $B_0$；其有限时域代价满足
$$J(\pi^{opt}_{shield})\le V^*_o(x_0)+2H\varepsilon_B+\delta_V.$$
证明：安全性：$\pi^{opt}_{shield}$ 只在 $\mathcal A_{safe}$ 与管允许的 $\mathcal U_c$ 中取值，继承 U53 的 CBF 前向不变性与定义 164 的鲁棒管递归包含给出 $x_{t+1}\in\mathcal S$（或管可行时进入目标集）；不可行或无值证书时取 $u_{fs}\in\mathcal U_{B_0}$，由基线不变式保持安全。最优性：由定义 163，$|V^*-V^U|\le H\varepsilon_B$、$|V^*-V^L|\le H\varepsilon_B$；一步 Bellman 备份在每个状态选择使 $\ell+\max_w\hat V$ 最小的安全动作，与最优鲁棒策略的每步不一致误差累计至多 $2H\varepsilon_B$，再加证书间隙 $\delta_V$。该界与 $\pi_{BC}$ 的质量无关。∎

**定理 23（鲁棒管与认证最优控制的最坏情况安全与代价）**: 若扰动/模型误差 $w_t\in\mathcal W$、配置 $c$ 的鲁棒管 $\{\mathcal R_k\}$ 满足 $\mathcal R_0=\mathcal X_0$、$\mathcal R_{k+1}=\{f(x,u,w):x\in\mathcal R_k,u\in\mathcal U_c,w\in\mathcal W\}\subseteq\mathcal S$ 且 $\mathcal R_h\subseteq\mathcal T$，则任意管内初始状态与任意扰动序列下，最优屏蔽策略使系统在 $h\le H$ 内到达 $\mathcal T$ 而全程留在 $\mathcal S$；若值函数认证且最优值 $\le\bar J$，则实际恢复代价不超过 $\bar J+2H\varepsilon_B+\delta_V$。证明：由定义 164 的递归包含，采用对应鲁棒政策时 $x_k\in\mathcal R_k\subseteq\mathcal S$；$\mathcal R_h\subseteq\mathcal T$ 保证可达目标。代价由引理 22 给出，注意最坏情况值由 $\max_{w\in\mathcal W}$ 定义，故扰动取最坏时仍成立。∎

**定理 24（分层切换的驻留安全与无抖振）**: 若配置集合中每个配置的认证管共享受控不变集 $\mathcal I_{common}$，切换只在 $\mathcal I_{common}$ 内的静态点发生或满足最小驻留时间 $\tau_{dwell}$、最大切换次数 $N_{sw}$，且每次切换满足 $\mathrm{ComposeOK}$ 与热/能量预算，则任意合法切换轨迹保持 $x_t\in\mathcal S$，配置切换次数有限且不产生 Zeno/抖振；若切换目标不可行，保持当前配置或回退 $B_0$ 仍保持安全。证明：共同不变集保证切换瞬间状态不越出安全集；驻留时间与最大次数排除无限快切换（Zeno）；定义 166 的调度只接受满足组合与预算的配置，故切换不破坏契约；不可行时定义 169 的 $\mathrm{ReconfigOK}$ 拒绝签发并触发回退，由基线不变式保证安全。∎

**命题 49（契约覆盖拒绝隐式 OOD 组合）**: 若配置 $c$ 的契约覆盖审计 $\mathrm{CoverOK}(c)$ 通过，则管 $\mathcal T_H$ 内每个状态至少被一个模块的能力域覆盖、其假设被兑现且风险上界 ≤$\alpha_{rec}$；若存在 $x\in\mathcal T_H$ 不在任何 $C_j$ 内或存在未兑现的 $A_j$，则 CertV10 拒绝签发该配置，系统回退备选配置或 $B_0$。因此不可能再出现 U53 中「检测器与策略各自在名义校准集通过、却在策略诱导 OOD 上互相喂错」却仍获签的情形。证明：$\mathrm{CoverOK}$ 按定义 167 对管内所有状态量化，不是只在观测校准分布上取平均；假设监测器与组合规则按定义 161 在执行时检查；条件失败直接触发定义 169 的过期/降级条款。∎

**命题 50（模块替换的证书保持）**: 若在同一端口用模块 $\mathcal M_{j'}$ 替换 $\mathcal M_j$，且 $\mathrm{cap}(\mathcal M_{j'})$ 覆盖 $\mathrm{cap}(\mathcal M_j)$、$G_{j'}\Rightarrow G_j$、$\mathrm{ComposeOK}$ 对替换后的配置仍成立、值函数/管在新配置上重新认证，则替换后 CertV10 保持有效且账本哈希链可追溯替换前后的模块版本；否则必须降级并触发重认证。证明：组合契约与证书判定只依赖接口契约与认证产物，逐条核对定义 159–169 即得；若任一前提不满足，定义 169 的失效条款禁止沿用旧证书。∎

### 实验设计

1. **模块契约与组合失效注入**：在 20 台 UniBot-V1 上人为违反某模块假设（如切换场景图版本、改变残差归一化尺度、注入接口延迟），对比 U53 单体栈与 U54 契约化配置。指标：假设违约检出率、隔离时间、错误传播范围（受影响模块数/格子数）、证书误签率。假设：U54 对契约内失效 100% 检出/隔离，错误不越过接口；U53 出现跨模块共模失效。
2. **最优安全屏蔽 vs 最近点屏蔽**：同一故障注入集下对比 U53 的 $\arg\min\|a-\pi_{BC}\|$ 与 U54 的 Bellman 最优屏蔽（认证/未认证值函数两组）。指标：恢复代价 $J$、到达时间、热/能量消耗、次优间隙（对离线 oracle）、屏蔽不可行率、安全违规。假设：安全违规同为 0；U54 恢复代价降低 ≥15%，实测间隙与 $2H\varepsilon_B+\delta_V$ 界一致；未认证值时自动降级。
3. **鲁棒管 vs 密度比覆盖审计**：构造支持集不重叠、小 ESS、策略诱导 OOD 的故障层，比较 U53 $\Delta_{cov}$/ESS 与 U54 契约覆盖 + 鲁棒管。指标：虚假签发率、正确拒签率、拒签后回退成功率。假设：U54 在无支持层 100% 拒签或在管内证明安全；虚假签发 ≤1 次/季。
4. **分层切换与驻留时间**：注入多故障/模式变化序列，测配置切换次数、抖振、切换延迟、热/能量超预算次数、状态迁移失败率。对比无驻留/无共同不变集的朴素切换。假设：U54 无 Zeno 切换，切换延迟 <2ms，不超预算；朴素切换出现抖振或越界。
5. **值函数证书紧度与计算开销**：在 HJ/SOS/区间传播三种引擎上测 $V^U-V^L$、Bellman 残差 $\varepsilon_B$、离线计算时间与验证覆盖。指标：认证通过率、间隙分布、在线推理延迟。假设：在 20 台机队目标故障集上认证通过率 ≥90%，在线延迟与 U53 同量级，热预算不高于 U53 +15%。
6. **真机季度运营**：20 台 UniBot-V1、双周竞赛 6 轮/季、3 类地形 ×4 季度，完整跑通 U54 闭环。产出：CertV10 版本链（契约清单/值函数上下界/管裕度/配置切换）、模块版本账本、假设监测轨迹、最优屏蔽与恢复代价曲线、季度真机回归与归因结算报告。

### 风险登记 R521–R545（继承 U53 R496–R520，新增 R521–R545）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R496–R520 | 继承 U53（检测漏检、BC 长尾、覆盖估计、协同盲区等） | — | 继承缓解并叠加 U54 契约/最优管层 |
| R521 **契约假设列不全/隐性接口依赖** | 组合证明漏掉共享变量，仍可共模失效 | **极高** | 契约模板化审计 + 运行时边界监测 + 第三方接口审查 + 跨模块共享变量登记 |
| R522 **动力学/接触模型失配** | 鲁棒管与值函数基于错误模型，安全证书失效 | 高 | 模型不确定性集在线辨识 + 多模型/集成管 + 真机残差回灌 + 保守包络 |
| R523 **扰动集 $\mathcal W$ 低估** | 实际状态越出可达—避碰管 | 高 | 极端/对抗注入 + 覆盖验证 + 自适应膨胀 + 硬件限位/watchdog 兜底 |
| R524 **Bellman 残差/值函数界过松** | $\delta_V$ 无法满足，长期无法签发 CertV10 | 高 | 值函数迭代加密 + 区间/抽象解释细化 + 局部/分层认证 + 降级到 G2/G3 |
| R525 **值函数与鲁棒管计算不可扩展** | 高维状态/多故障下离线计算爆炸 | 高 | 局部线性化/Lyapunov/SOS + 子空间分解 + 模块化本地管 + 采样覆盖并显式加误差界 |
| R526 **配置组合空间爆炸** | 调度慢、维护困难、漏掉关键配置 | 中 | 能力描述剪枝 + 组合契约前置过滤 + 层次化配置族 + 事件驱动重算 |
| R527 **运行时假设监测误报/漏报** | 误摘除导致可用率下降；漏报破坏组合 | 高 | 监测器共形/区间阈值 + 多源交叉校验 + 影子模式预演 + 审计追溯 |
| R528 **模块热替换状态不一致** | 切换瞬间状态/黑板书不同步 | 中 | 原子切换 + 状态迁移契约 + 版本哈希绑定 + 双缓冲/事务提交 |
| R529 **驻留时间/切换延迟拖慢恢复** | 故障窗口内不能及时切入最佳配置 | 中 | 分级切换（快安全配置+慢最优配置）+ 预计算切换表 + 事件触发旁路带契约检查 |
| R530 **跨模块共享隐性变量（校准/坐标/场景图）** | 契约看似独立实则共同偏移 | 高 | 把共享变量显式纳入接口断言与监测 + 版本锁定 + 独立校验通道（与呼吸风险同源） |
| R531 **最优控制计算/热预算挤占任务** | 触发拍超时、热超限 | 中 | 离线值函数/管缓存 + 稀疏触发 + 热感知动作集 + 预算硬门控 |
| R532 **最优目标与安全集/基线冲突** | 管可行但任务目标不可达，或无安全动作 | 中 | 显式可达性判定 + 目标集松弛 + 降额任务 + 回退 $B_0$ 并记账 |
| R533 **学习模块版本/接口漂移** | 旧契约引用新模型，值函数未重认证 | 中 | 版本哈希绑定 + 模型更新即重校准/重认证 + 账本审计（继承 R507） |
| R534 **模块库维护与第三方验证成本** | 组合审计与认证成本高、迭代慢 | 中 | 契约模板复用 + 组合证书缓存 + 风险分级抽检 + 增量重认证 |
| R535 **契约/值函数/管/切换账本膨胀** | 存储与审计成本上升 | 中 | 分层记录 + 事件触发全量 + 哈希归档 + 抽样审计（继承 R513/R494） |
| R536 **假设监测器/接口被对抗利用** | 伪造假设满足以解锁高权威配置 | 高 | 监测器独立隔离 + 不可自评 + 多源交叉 + 签名证据 + 对抗压力测试 |
| R537 **多故障下配置切换交互复杂** | 切换序列互相干扰、恢复失败 | 中 | 集合级故障对象 + 配置兼容图 + 共同不变集约束 + 稀疏可分离假设 + 兜底 |
| R538 **切换热/能量成本与预算耦合** | 频繁切换耗尽预算或热超限 | 中 | 切换代价入最优问题 + 预算硬约束 + 预留 fail-safe 配额 + 低耗配置优先 |
| R539 **最优策略过拟合仿真/模型** | 真机上值函数与管偏离，性能下降 | 高 | 真机混合数据 + 域随机化 + 后验校准 + 影子回放 + 季度真机回归 |
| R540 **CertV10 字段/契约语义被误读** | 运营方超权使用或错配等级 | 中 | 与 HRC 授权矩阵显式映射 + 字段形式化 + 季度合规复核 |
| R541 **契约失效归因与结算争议** | 多模块责任边界不清 | 中 | 逐拍假设兑现与切换账本 + 归因规则条款化 + 多机构复核 |
| R542 **未认证学习模块被用作 critic/模块** | 错误值函数或策略进入授权链 | 高 | 严格角色隔离：学习模块只提供候选；critic 必须通过值证书与版本审核 |
| R543 **并行/异步组合的时序假设失效** | 截止期/同步假设被违反，组合不成立 | 高 | 时间契约显式化（WCET/截止期）+ 独立 watchdog + 异步边界缓冲 + 假设监测 |
| R544 **人/外部主动扰动不在 $\mathcal W$ 内** | 无源/有界扰动假设被外部输入打破 | 中 | 人机交互专用扰动上界 + 接触/力感知 + 柔顺让位 + 独立硬件限力 |
| R545 **最大风险**: **契约、模型与扰动集的元级假设错误形成新共模单点** | 跨模块隐性变量遗漏或模型/扰动低估时，各模块都在契约内正确履约，组合证书与最优值函数为错误模型背书 | **极高** | **显式共享变量与接口审计 + 模型/扰动在线证伪 + 独立硬件兜底**：把校准/坐标/场景图等共享状态纳入契约断言与监测；建立独立于控制栈的模型残差/扰动覆盖监测与硬件安全层；任何假设被证伪即级联降级到 $B_0$ |

**最大风险**: **契约、模型与扰动集的元级假设错误会成为新的共模单点**——模块化组合与鲁棒最优管都建立在「接口假设已列全、动力学/接触模型正确、扰动上界保守」之上；若某个跨模块共享的隐性变量被遗漏或扰动被低估，所有模块会各自在契约内「正确地」履约，而组合证书与最优值函数会为错误的模型背书，且比 U53 的统计覆盖更难被机载数据反驳，必须用显式共享变量登记、在线模型/扰动证伪与独立硬件安全层作为不可绕过的最后防线。

### 风险累计 vs U47 → U48 → U49 → U50 → U51 → U52 → U53 → U54

- **U47→U48**: 采样偏差 → 金融定价 → 市场对齐
- **U48→U49**: 金融定价 → 实时风险状态（FM-SLAM-HRC） → 可审计决策链
- **U49→U50**: 独立误差相加 → 共享场景图的迁移风险上界 → 单一坐标系 + 共模对冲
- **U50→U51**: 静态证书 → 流式声明证书（在线上界 + 声明链 + 热力学预算） → 可审计、可许可、热力学有界的持续信任流
- **U51→U52**: 静态降级/冻结 → 中间件强制执行的容错运行时契约 + 主动容错控制 → 从「诚实地不安全」走向「诚实地、受控地降级并重构」
- **U52→U53**: 表格化诊断 + 手工重构 → 开放集故障检测（目标检测语言）+ 屏蔽式行为克隆（模仿学习）+ 协同覆盖审计 → 从「可验证的运行时契约」走向「可学习但需共同举证的恢复系统」
- **U53→U54**: 单体学习栈 + 统计分布覆盖 + 最近点安全投影 → **假设—保证契约化模块 + 鲁棒最优控制（值函数界 + 可达—避碰管）+ 分层配置切换** → 从「两个学习组件在观测分布上共同达标」走向「模块契约可组合、最坏情况有管、最优性有界，且共享假设被运行时显式兑现」
- **跨越**: U54 不是再叠一层检测器或再训练一个更强的策略，而是把 U53 恢复栈的存在前提——**隐含接口假设、统计覆盖与启发式屏蔽**——分别替换为可组合契约、鲁棒最优管与认证最优屏蔽。安全责任焦点从「学习组件联合能力是否被统计覆盖」进一步转移到「契约与模型假设是否完整且被兑现」。最大风险也从「检测—策略协同分布偏移盲区」升级为「契约/模型/扰动假设的元级共模错误」——U53 的共模风险在架构与最优控制层的对应物，且更隐蔽、更必须由独立硬件与独立模型证伪兜底。下一轮（U55）若灵感词给出「形式化验证」「分布式共识」「能量/热管理」或「因果推断」，可从自动契约合成/证伪、跨节点配置一致性、物理能量不变量与因果模型校准进一步封堵这一元级假设风险。
<!-- ARTIFACT:END -->
