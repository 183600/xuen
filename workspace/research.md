<!-- IDEA:START -->
# 想法区 · U56（灵感词：多机器人协作 / 双足机器人）

> 灵感驱动研究循环 · 第 2 轮（2026-12-17）· 模拟人类研究者思考过程 · 承接 U55

**直觉驱动**：U55 把安全认证从中心化试验台搬到「持证智能体联邦」——日常避障即测试、物理交互即标定、跨智能体观测即互验，证书随运行连续更新，并用 Isaac Sim 的 sim-to-real gap 给权威折价。但它仍默默假设了两件事：第一，机器人是**刚体、准静态基座、平地行走**，于是手眼标定可以在 $SE(3)$ 上离线/慢变估计，连续 CBF 的前向不变性足以刻画安全；第二，智能体之间只通过**成对的空间间隔**相互作用，于是分布式 CBF 的成对约束 $h_{ij}\ge0$ 是完备的。双足机器人把这两条同时击穿：基座是浮动的、随步态摆动与足落冲击而振荡，接触是离散切换的（左支撑/右支撑/双支撑/腾空/滑移），安全不再是一个连续 CBF 的零上水平集，而是**混合自动机上的可生存核**；而双足协同搬运/编队时，机器人之间是**运动学闭环 + 内力耦合 + 步态相位锁定**，成对 CBF 分解在结构上就是错的——一个机器人的安全取决于闭环内力是否落在双方摩擦锥内、以及另一个机器人此刻处于哪个相位。更隐蔽的是，U55 的互验共模风险在双足上被放大：共享步态控制器/相位估计器会让全队基座摆动**相位相关**，于是「互验通过」可能只是「大家一起以相同相位摆动、以相同方式误标定」。

本轮三个灵感词给出的修正路径：

1. **双足机器人 → 接触感知的混合可生存性**：把安全从「连续 CBF」升级为「混合自动机 $\mathcal H$ 上的可生存核 $\mathrm{Viab}(\mathcal H,\mathcal S)$」，落脚点 $p^{step}$ 作为离散控制。残差模型加入**接触/冲击子空间** $\Phi_c$：$r_t=\Phi_f(f_t)+\Phi_i(i_t)+\Phi_c(c_t;m_t)+e_t$。足落冲击是**由已知接触日程驱动的脉冲**，不应被归因为故障或干扰；因此可辨识性必须是**相位条件**的——在冲击窗口 $\mathcal T_{imp}$ 内禁止归因，只保持多假设。

2. **多机器人协作 → 闭环协同可生存性与相位同步**：把成对 CBF 换成**闭环协同屏障** $h^{coop}_{ij}$，它同时约束相对位姿、闭环内力可行（$\lambda$ 落在双方摩擦锥）与对象力平衡 $W_o=\sum_i G_i\lambda_i$；把「空间不碰撞」升级为「闭环可生存」。再叠加**相位屏障** $h^{phase}_{ij}=\mathrm{dist}(\theta_i-\theta_j,\Theta_{adm})$，把步态相位锁定在任务允许窗口内；分布式求解用 ADMM 在闭环约束与内力 $\lambda$ 上分解。

3. **两者交叉 → 运动共模与相位多样性**：把步态控制器、相位估计器、落脚规划器、接触日程估计器作为**运动共模图**的节点，计算 $\beta^{loco}$ 并并入 $\beta^{tot}$，得到 $M_{eff}^{tot}$；互验只在**相位去相关窗口**（$\theta_i-\theta_j$ 落在相关带之外）进行，并要求用接触锚定的稳定系而非浮动基座系来标定。这样「大家一起同相位摆动」不能再伪装成独立证据。

三者合力封堵 U55 的最大风险（跨智能体标定互验的共模失效），并新增两条更深的失败面：

- **接触冲击误归因** → 相位条件可辨识性 + 冲击窗口禁归因 + $\Phi_c$ 子空间，足落脉冲不再污染故障/干扰判定；
- **成对 CBF 结构错误** → 闭环协同可生存性 + 内力可行域 + 相位屏障，协同安全不再靠「两两距离」近似；
- **浮动基座污染标定** → 接触锚定稳定系 + 基座/相对协方差分解，只有相对误差进入信任；
- **运动共模** → 运动共模图 + $\beta^{loco}$ + $M_{eff}^{tot}$，共享步态/相位估计器不再算独立票；
- **相位锁定伪一致** → 相位多样互验 + 去相关窗口，同相位摆动无法互相确认。

飞轮闭环再进化：前沿图指缺口 → 便宜侦察去跌 → 每跌必起 → 两段尸检 → 三场上图 → 流式场景图更新 → 在线迁移上界刷新 → 声明链完整性校验 → 热力学预算分配 → 创新点注册与新颖度重估 → 证据账本更新与权威阶梯晋升/降级 → 组合兼容图联合认证 → 残差张量构建 → 干扰-故障分离与可辨识性检验 → 开放集故障/干扰检测 → 故障目标账本 → 鲁棒屏蔽式恢复 → 验证-提交-回滚事务 → SBOM/provenance 采集 → 依赖共因图与 $M_{eff}^{tot}$ → 生态公告监控与级联撤销 → 干扰鲁棒协同覆盖审计 → CertV10 → **接触模式估计** → **接触感知残差分解** → **相位条件可辨识性检验** → **故障/干扰/冲击三分类** → **混合可生存核与落脚决策** → **闭环协同可生存性（内力可行）** → **相位同步屏障** → **相位多样互验** → **运动共模图与 $M_{eff}^{tot}$** → **CertV12 混合协同证书** → HRC 授权与归因结算 → 回到缺口。本质递进：U47 活体地图；U48 金融层；U49 三层验证；U50 共享场景图迁移界；U51 流式声明证书；U52 容错安全契约中间件；U53 检测-克隆协同恢复；U54 干扰与开源供应链共因显式化；U55 去中心化联邦持续认证；**U56 把「双足接触切换」与「多机协同的闭环/相位耦合」显式化，把安全从连续 CBF 的成对间隔推进到混合可生存核上的闭环协同，并把「共享步态/相位估计器」纳入共模图——从「持证智能体联邦」走向「接触一致、相位去相关、闭环可生存的协同双足安全运行时」**。

**问题归纳**（继承 U55 定义 171–186，U54 159–171，U53 148–158，U52 137–147 等）：

1. **连续 CBF 无法刻画接触切换**：足落/离地是离散事件，切换面处 CBF 的导数不连续、甚至无定义；U55 的分布式 CBF 在混合轨迹上给不出前向不变性。
2. **足落冲击被误判为故障/干扰**：U54 残差模型只有 $\Phi_f+\Phi_i$，足击脉冲与接触冲量会进入残差并被开放集检测器错误归因，触发错误恢复。
3. **成对 CBF 忽略闭环与内力**：协同搬运/编队形成运动学闭环，安全取决于内力是否落在双方摩擦锥与对象力平衡；成对间隔约束既不充分也不必要。
4. **缺少相位/时间同步约束**：双足协作要求步态相位对齐（同相/反相），纯空间 CBF 不约束相位漂移，可能出现「不碰撞但步态失步导致拉扯失稳」。
5. **浮动基座污染标定**：基座摆动/振动使手眼标定残差混入运动伪影，$\Sigma_{he}$ 被高估或偏移；U55 的互验把基座误差当成相对标定误差。
6. **运动共模未建模**：共享步态控制器/相位估计器/落脚规划器产生相关误差，U54 的 $\beta$ 只覆盖物理/代码/供应商/依赖，未覆盖「行为算法」共因，$M_{eff}^{tot}$ 被高估。
7. **可生存性与可恢复性混淆**：双足可恢复集是 viability kernel，不是捕获点单点；U54/U55 的 RCI 未覆盖混合切换与落脚可行性。

**解法构想**:

- **I561 ContactAwareHybridViability 接触感知混合可生存性**：混合自动机 $\mathcal H$；可生存核 $\mathrm{Viab}(\mathcal H,\mathcal S)$；落脚 $p^{step}$ 作离散控制；DCM/LIPM 近似每步可行域。
- **I562 PhaseConditionedIdentifiability 相位条件可辨识性**：残差加 $\Phi_c$；按接触模式 $m$ 定义 $\mu_m$；冲击窗口 $\mathcal T_{imp}$ 禁止归因，输出 $\{f,i,\text{impact}\}$ 多假设并降级。
- **I563 ClosedChainCooperativeViability 闭环协同可生存性**：闭环约束 $\Phi_{cl}=0$；内力 $\lambda$ 落在双方摩擦锥且满足 $W_o=\sum_iG_i\lambda_i$；协同屏障 $h^{coop}_{ij}$；ADMM 分布式求解。
- **I564 PhaseSynchronizedCoordination 相位同步协调**：相位 $\theta_i\in S^1$；相位屏障 $h^{phase}_{ij}$；耦合步态；任务允许相位差集 $\Theta_{adm}$。
- **I565 BaseMotionDecoupledCalibration 浮动基座解耦标定**：接触锚定基座估计 $\hat T_b,\Sigma_b$；手眼在稳定系；$\Sigma_{he}=\Sigma_{rel}+J_b\Sigma_bJ_b^T$，只有 $\Sigma_{rel}$ 进入信任。
- **I566 LocomotionCommonModeGraph 运动共模图**：步态/相位/落脚/接触日程节点；$\beta^{loco}$；并入 $\beta^{tot}$ 与 $M_{eff}^{tot}$。
- **I567 PhaseDiverseCrossVerification 相位多样互验**：只在相位去相关窗口 $\mathcal W_{ij}$ 累积互验证据；相位多样性分数 $\mathrm{PD}_{ij}$；不足则证据不计票。
- **I568 CertV12 混合协同证书**：CertV11 $\wedge$ 混合可生存 $\wedge$ 接触可辨识或保持 $\wedge$ 闭环协同 $\wedge$ 相位同步 $\wedge$ 运动共模 $\wedge$ 相位多样互验。

**形式化定义**（U56 定义 187–198，继承 U55 定义 171–186，U54 159–171，U53 148–158，U52 137–147，U51 126–132，U50 120–125，U49 114–119，U48 114–119，U47 108–113）

**定义 187（双足混合自动机与接触模式）**: 双足系统建模为混合自动机
$$\mathcal H=(X,U,M,\mathcal E,\mathcal F,\mathcal G,\mathcal R),\qquad \mathcal E\subseteq M\times M,$$
其中 $M$ 为接触模式集（左支撑、右支撑、双支撑、腾空、滑移），$\mathcal F=\{f_m\}_{m\in M}$ 为各模式连续流，$\mathcal G=\{G_e\}_{e\in\mathcal E}$ 为守卫（如足底力过零、达到标称步长），$\mathcal R=\{R_e\}$ 为重置映射（足落冲量）。混合轨迹 $\chi=\{(m_k,x_k,t_k)\}_{k\ge0}$，相位 $\theta(t)\in S^1$ 为步态周期内的归一化事件时间。安全集 $\mathcal S\subseteq X$。关键区别：U55 的 CBF 只作用在单个 $f_m$ 上，未在 $\mathcal E$ 上定义安全迁移。

**定义 188（接触感知残差分解）**: 在 U54 定义 159 的残差上加入接触/冲击项：
$$r_t=\Phi_f(f_t;x_t)+\Phi_i(i_t;x_t)+\Phi_c(c_t;m_t)+e_t,\qquad \|e_t\|_{\mathcal W}\le\varepsilon_e,$$
其中 $c_t$ 为接触状态，$\Phi_c$ 由接触日程与足落冲量 $\hat p_k=M^{-1}J_c^{\top}\hat\Lambda_k$ 生成。冲击能量 $\mathcal I_k=\|r_{t_k}-r_{t_k^-}\|_{\mathcal W}$ 与接触掩码 $\mathbf 1_{m}$ 一并记录。冲击窗口 $\mathcal T_{imp}(m_k\to m_{k+1})=[t_k-\tau_{imp},t_k+\tau_{imp}]$。U55 的残差张量不含 $\Phi_c$，故足击脉冲会被静默归入 $f$ 或 $i$。

**定义 189（相位条件可辨识性）**: 对每个接触模式 $m$ 定义模式内可辨识性裕度
$$\mu_m(\mathcal F,\mathcal I)=\inf_{(f,i)\ne(f',i')}\frac{\|\Phi_f(f)+\Phi_i(i)-\Phi_f(f')-\Phi_i(i')\|_{\mathcal W}}{\|f-f'\|_{\mathcal W}+\|i-i'\|_{\mathcal W}},$$
局部模态秩 $J_m(x)=[\partial\Phi_f/\partial f,\ \partial\Phi_i/\partial i,\ \partial\Phi_c/\partial c]$，要求 $\sigma_{\min}(J_m(x))\ge\mu_0(m)$。归因规则：
$$\text{可归因} \iff t\notin\mathcal T_{imp}\ \wedge\ \mu_m\ge 2(\varepsilon_e+\delta_i)\ \wedge\ \sigma_{\min}(J_m)\ge\mu_0(m).$$
在 $\mathcal T_{imp}$ 内或条件不满足时，检测器输出三假设 $\{f,\ i,\ \text{impact}\}$，保留全部假设并降级，不得静默归因。这把 U54 的双假设升级为**接触感知三假设**。

**定义 190（混合可生存核与落脚决策）**: 混合可生存核
$$\mathrm{Viab}(\mathcal H,\mathcal S)=\{x_0:\ \exists\pi,\ \forall t\ge0,\ x(t)\in\mathcal S\ \text{且}\ (m(t),x(t))\ \text{沿}\ \mathcal H\ \text{合法}\},$$
落脚点 $p^{step}_k\in\mathcal P^{foot}$ 为离散控制。用线性倒立摆 + 发散分量 $\xi=x+\dot x/\omega$（$\omega=\sqrt{g/h}$）近似，定义每步可行裕度
$$V_k(p^{step}_k)=\min_{\xi\in\Xi_{k+1}}\mathrm{dist}\big(\xi,\ \partial\,\mathrm{Viab}_m\big)\ge0,$$
并要求 $p^{step}_k$ 同时满足摩擦锥与关节限位。$\mathrm{Viab}$ 取代 U54/U55 的捕获点单点 RCI，作为恢复可容性的严格版本。

**定义 191（闭环协同可生存性与内力可行域）**: 协同三元组 $\mathcal C=(i,j,\text{object})$ 的闭环约束
$$\Phi_{cl}(x_i,x_j,p_o)=0,$$
对象力平衡 $W_o=\sum_{i}G_i(x_i,p_o)\lambda_i$，内力 $\lambda_i\in\mathcal K_i$（摩擦锥）。协同可生存要求存在内力同时满足平衡、摩擦锥与双方可生存核：
$$\exists\lambda:\quad W_o=\sum_iG_i\lambda_i,\quad \lambda_i\in\mathcal K_i,\quad V_i(x_i,\lambda_i)\ge0,\quad V_j(x_j,\lambda_j)\ge0.$$
协同屏障 $h^{coop}_{ij}\ge0$ 编码该可行域到边界的距离。分布式求解用 ADMM：$i,j$ 各自本地优化 $p^{step}_i,\lambda_i$，仅交换闭环约束乘子与对象力平衡残差。关键：成对 CBF $h_{ij}\ge0$ 只是 $h^{coop}_{ij}\ge0$ 的必要不充分近似，闭环耦合下二者可同时「间隔安全」却「内力不可行」。

**定义 192（相位同步协调与相位屏障）**: 相位 $\theta_i\in S^1$，任务允许相位差集 $\Theta_{adm}\subseteq S^1$（同相搬运 $\Theta_{adm}=\{0\}$，反相行走 $\Theta_{adm}=\{\pi\}$）。相位屏障
$$h^{phase}_{ij}=\mathrm{dist}(\theta_i-\theta_j,\ \Theta_{adm}),\qquad \dot h^{phase}_{ij}\ge-\alpha_{ph}(h^{phase}_{ij}),$$
耦合步态 $\dot\theta_i=\omega+\kappa\sum_{j\in\mathcal N_i}\sin(\theta_j-\theta_i-\Delta\theta^*_{ij})$。相位屏障把「不碰撞」补成「不失步」；$\kappa$ 过小无法同步、过大引入刚性拉扯，需与 $h^{coop}$ 联合整定。

**定义 193（浮动基座解耦标定）**: 基座位姿由接触锚定估计（腿部运动学 + 支撑足约束）给出 $\hat T_b,\Sigma_b$；手眼在稳定系估计 $T_{he}=T_b^{-1}T_{cam}$。总协方差分解
$$\Sigma_{he}=\Sigma_{rel}+J_b\Sigma_bJ_b^T,$$
其中 $\Sigma_{rel}$ 为相对标定的内蕴不确定度，$J_b$ 为基座误差传播雅可比。只有 $\Sigma_{rel}$ 进入 CBF 收缩与标定信任；基座伪影 $\epsilon_{base}=\|J_b\|\,\mathrm{tr}(\Sigma_b)$ 单列。跨智能体互验在**接触锚定稳定系**中比较，扣除相位相关基座项，否则 U55 的 $\Delta_{cal}^{ij}$ 会把「同相位摆动」误判为「标定不一致」或反之。

**定义 194（运动共模图与有效独立）**: 运动共模图 $G_{loco}=(V,E)$，节点含步态控制器、相位估计器、落脚规划器、接触日程估计器、地形分类器；关键性权重 $\omega(v)$。耦合
$$\beta^{loco}_{jk}=\frac{\sum_{v\in\mathrm{Dep}_{loco}(j)\cap\mathrm{Dep}_{loco}(k)}\omega(v)}{\sqrt{\big(\sum_{v\in\mathrm{Dep}_{loco}(j)}\omega(v)\big)\big(\sum_{v\in\mathrm{Dep}_{loco}(k)}\omega(v)\big)}},$$
与 U54 的物理/依赖/组织耦合保守合成
$$\beta^{tot}_{jk}=1-\prod_{x\in\{phys,dep,org,loco\}}(1-\beta^x_{jk}),\qquad M_{eff}^{tot}=\frac{M^2}{M+\sum_{j\ne k}(\beta^{tot}_{jk})^2}.$$
A3/A4 授权要求 $M_{eff}^{tot}\ge M_{min}$。共享步态控制器/相位估计器的两个机器人，其 $\beta^{loco}\approx1$，不能再算两张独立票。

**定义 195（相位多样互验）**: 定义相位相关带 $\Theta_{adm}^{corr}$ 与去相关窗口
$$\mathcal W_{ij}=\{t:\ \mathrm{dist}(\theta_i-\theta_j,\ \Theta_{adm}^{corr})>\epsilon_\theta\},$$
相位多样性分数 $\mathrm{PD}_{ij}=|\mathcal W_{ij}|/T$。互验证据只在 $\mathcal W_{ij}$ 累积：
$$\mathrm{CrossCalibrated}^{PD}_{ij}:=(\Delta_{cal}^{ij}\le\tau_{cal})\ \text{仅在}\ \mathcal W_{ij}\ \text{内统计},\qquad \mathrm{PD}_{ij}\ge PD_{min}.$$
若 $\mathrm{PD}_{ij}<PD_{min}$，该对互验不计入 $M_{eff}^{tot}$，并在证书中标记「相位锁定，证据降权」。这把 U55「异构准入」从传感器/算法维度扩展到**时间相位维度**。

**定义 196（混合 sim-to-real gap）**: 在 Isaac Sim 中对接触/地形/摩擦做域随机化，定义
$$\Gamma^{hyb}_{\mathcal F}=\sup_{\xi\sim\mathcal P_{Isaac}^{hyb}}\Big|R^{real}_{task}(\xi)-R^{sim}_{task}(\xi)\Big|,$$
$\mathcal P_{Isaac}^{hyb}$ 覆盖接触日程、足底摩擦、地形起伏、负载质量。$\Gamma^{hyb}_{\mathcal F}>\gamma_{gap}^{hyb}$ 时冻结混合可生存认证，权威降一档进入影子模式，直到真机接触/地形校准收敛。

**定义 197（混合协同证书 CertV12）**:
$$\mathrm{CertV12}(\phi,t)=\mathrm{CertV11}(\phi,t)\wedge\mathrm{HybridViabilityOK}\wedge\mathrm{ContactIdentifiableOrHeld}\wedge\mathrm{ClosedChainCoopOK}$$
$$\wedge\mathrm{PhaseSyncOK}\wedge\mathrm{LocomotionCommonModeOK}\wedge\mathrm{PhaseDiverseVerifyOK},$$
其中
$$\mathrm{HybridViabilityOK}:=V_k(p^{step})\ge0\ \wedge\ \text{viability feasible rate}\ge\theta_{via}\ \wedge\ \Gamma^{hyb}_{\mathcal F}\le\gamma_{gap}^{hyb},$$
$$\mathrm{ContactIdentifiableOrHeld}:=(\mu_m\ge\mu_{min}(m)\wedge\sigma_{\min}(J_m)\ge\mu_0(m)\wedge t\notin\mathcal T_{imp})\ \vee\ (\text{三假设保持且 A3/A4 降到 A2 及以下}),$$
$$\mathrm{ClosedChainCoopOK}:=\forall(i,j)\in\mathcal C:\ \exists\lambda,\ h^{coop}_{ij}\ge0,$$
$$\mathrm{PhaseSyncOK}:=\forall(i,j)\in\mathcal C:\ h^{phase}_{ij}\ge0,$$
$$\mathrm{LocomotionCommonModeOK}:=\big(\text{任何 A3/A4 创新}\big)\Rightarrow M_{eff}^{tot}\ge M_{min},$$
$$\mathrm{PhaseDiverseVerifyOK}:=\forall(i,j):\ \mathrm{PD}_{ij}\ge PD_{min}\ \wedge\ \Delta_{cal}^{ij}\le\tau_{cal}\ \text{in}\ \mathcal W_{ij}.$$
证书附带 hybrid_manifest $=(\text{接触日程快照},\mathcal T_{imp},\mu_m,\text{viability 可行率},\Gamma^{hyb}_{\mathcal F})$ 与 coop_manifest $=(\Phi_{cl},\lambda\text{ 可行域},\Theta_{adm},\mathrm{PD}_{ij},M_{eff}^{tot})$。

**定义 198（接触-协同联合失效界）**: 设 $E_{ct}$ 为接触切换/冲击导致失效，$E_{coop}$ 为闭环/相位耦合导致失效。则
$$\Pr(E_{ct}\cup E_{coop})\le\Pr(E_{ct})+\Pr(E_{coop}).$$
若两机器人共享步态控制器/相位估计器 $v\in G_{loco}$，则
$$\Pr(E_{ct}\cap E_{coop})\ge\Pr(v\text{ 被误用})\cdot(1-\varepsilon_{ct})(1-\varepsilon_{coop})>0,$$
简单相加会低估联合风险。定义运动共因项
$$\zeta_{loco}=\Pr(v\text{ 被误用})\cdot\rho^{loco}_{shared},$$
其中 $\rho^{loco}_{shared}$ 为共享运动算法在接触/协同判定中的影响占比。CertV12 要求 $\zeta_{loco}\le\zeta_{max}$，否则禁止 A3/A4。

**复杂度分析**: 接触模式估计 $O(|M|\cdot N_{cell})$；残差分解加 $\Phi_c$ 为 $O(d^2)$/拍；相位条件可辨识性复用 U54 的 $O(K\cdot d+d^3)$；混合可生存核用 DCM/LIPM 近似，$O(|\mathcal P^{foot}|)$/步（离线预计算 $\mathrm{Viab}$ 表，在线查表）；闭环协同 ADMM 为 $O(|\mathcal C|\cdot iter\cdot d_\lambda)$，通常 3–5 迭代；相位屏障 $O(|\mathcal N_i|)$；相位多样互验 $O(|\mathcal N_i|)$；运动共模图 $O(M^2)$，$M\le5$；混合 sim-to-real 压力测离线 $O(S\cdot T_{sim}\cdot|\mathcal P^{Isaac}_{hyb}|)$，结果离线生成查表。在线新增 <2ms/拍（接触估计 + 查表 + 相位屏障），闭环 ADMM 在协同任务时 +1–2ms，触发拍 p99 ≤50ms；平均热成本较 U55 增加约 5–10%。

**风险**: 接触模式/日程估计错误导致 $\mathcal T_{imp}$ 误判；DCM/LIPM 近似在强扰动/坡地失效使 $\mathrm{Viab}$ 高估；闭环内力可行域非凸（单边接触、摩擦锥）使 ADMM 不收敛或陷入局部；相位同步与相位多样互验存在结构性张力（协同任务要求同步，检测共模要求去相关）；$\Theta_{adm}^{corr}$ 设定不当使互验证据过少；浮动基座估计误差与腿式里程计漂移耦合；运动共模图节点/权重主观导致 $\beta^{loco}$ 低估；$\Gamma^{hyb}$ 场景覆盖不足；接触冲击窗口长度 $\tau_{imp}$ 整定敏感；协同 ADMM 通信延迟在高速步态下破坏实时性；fail-safe 在双足失步时本身可能跌倒。

**最大风险**: **接触模式与相位估计器成为新的共模信任根**——混合可生存性、相位条件可辨识性、相位多样互验三者的正确性都建立在「接触模式 $m$ 与相位 $\theta$ 被可靠估计」之上；一旦全队共享同源接触/相位估计器并系统性误判（如把滑移判成支撑、把失步判成同步），则 $\Phi_c$ 分解、$\mathcal T_{imp}$ 禁归因与相位去相关窗口会**同时失效**，系统会「协同稳定地集体误判接触」，把最危险的失步/滑移掩盖成合格证据。
<!-- IDEA:END -->


<!-- ARTIFACT:START -->
## 57. 分布有效·探针自审·预测生存的双足协同运行时 · Self-Auditing Predictive Viability Runtime for Bipedal Federations (SAPV-Biped) · UniBiped-X · CertV13 数据-预测证书 · ContactConformalSet 加权保形接触集 · ActiveContactProbing 预算化主动接触探针 · PredictiveHybridViabilityMPC 预测式混合生存 MPC · SetValuedSafetyPropagation 集值安全传播 · CalibrationTransaction 校准事务与新鲜度门控 · CoverageTrackingAlert 覆盖率追踪告警 · DataCommonCause 数据共因

**动机**: U56 用「混合可生存核 + 闭环协同屏障 + 相位同步 + 浮动基座解耦标定 + 运动共模图 + 相位多样互验」封堵了 U55 的连续 CBF、成对间隔与刚体标定假设，但它把三样东西当成了公理：接触/相位估计器的点估计可靠、可生存决策只需逐步贪心、训练/校准分布与部署分布同分布。本轮三个灵感词逐条击穿：

- **点估计 vs 可证伪的不确定性**：U56 的安全逻辑消费单点 $m_t$；三假设只对「残差模型可辨识性失败」敏感，对「估计器自信但错误」（滑移被判支撑、失步被判同步）完全无防御。分布外泛化要求把估计器输出升格为**带覆盖保证的集合**与 OOD 分数，使「此刻不可信」成为安全逻辑的一等输入。
- **贪心逐步 vs 预见性决策**：U56 的 $V_k$ 查表只看一步；冲击窗口只能被动识别。MPC 把模式日程、冲击窗口、探针动作放进同一时域优化，实现「提前预定位 + 预支无归因窗口」。
- **被动/割裂的数据采集 vs 一等控制动作**：U56 的审计激励独立于任务；没有风险预算。数据采集升格为**受生存门控与预算约束的主动探针**，在安全边界内购买信息，并带锚定溯源以打破标签循环依赖。

核心转向：**U56 把安全定义在混合自动机上、把协同定义为闭环可行、把互验限定在相位去相关窗口；U57 把「这些机制所依赖的估计与校准本身」变成可度量、可主动维护、可预测规划的量**。最大风险从 U56 的「接触/相位估计器成为共模信任根」推进为「**有效性层（保形校准/漂移权重）在最需要时静默失效**」——它继承了 U53 协同分布偏移、U55 互验共模、U56 接触共模的同构问题，并把共模从「算法/时间相位维度」推入「**数据分布维度**」。

**符号继承**: U56 定义 187–198（混合自动机 $\mathcal H$、接触模式 $m$、相位 $\theta$、$\Phi_c$、$\mathcal T_{imp}$、$\mathrm{Viab}$、$p^{step}$、$h^{coop}_{ij}$、$\lambda$、$h^{phase}_{ij}$、$\Sigma_{rel}$、$\beta^{loco}$、$\mathrm{PD}_{ij}$、$\Gamma^{hyb}_{\mathcal F}$、CertV12）；U55 定义 171–186；U54 159–171；U53/U52/U51/U50/U49/U48/U47 同前。新增：接触特征 $z_t$、加权保形集 $\widehat M_t$、OOD 分数 $\mathrm{ODS}_t$、集值裕度 $\underline V$、窗口并集 $\mathcal T^{set}_{imp}$、探针 $\pi$、信息价值 $\mathrm{IV}$、预算 $B_{risk},B_{th}$、锚定比例 $\rho_{anc}$、新鲜度 $\phi_{cal}$、混合 MPC 决策 $\mathbf u_{k:k+H}$、生存管 $\mathbb T_t$、覆盖率 $\hat c_W$、数据共因 $\zeta_{data}$、递归信任链 $\mathrm{Trust}_{tot}$、CertV13。

### 形式化定义（U57 定义 199–210，继承 U56 187–198、U55 171–186、U54 159–171、U53 148–158、U52 137–147、U51 126–132、U50 120–125、U49–U47 同前）

**定义 199（接触特征、加权保形集与 OOD 分数）**：令 $z_t\in\mathcal Z$ 为接触特征向量（足底力分布、IMU 谱、关节力矩、步态事件时序）。校准集 $\mathcal D_{cal}=\{(z_i,m_i)\}_{i=1}^{n}$ 带溯源与锚定/弱标签标记。非一致性分数 $A(z,m)=1-\hat p_m(z)$（$\hat p_m$ 为校准的模式后验）。漂移权重 $w_i(z_t)\propto K_h\big(d(z_i,z_t)\big)$ 或似然比加权。加权保形 p 值
$$p_m(z_t)=\frac{\sum_{i:\,m_i=m}w_i\,\mathbf 1\big[A(z_i,m_i)\ge A(z_t,m)\big]+u\,w_\infty}{\sum_{i=1}^n w_i+w_\infty},\qquad \widehat M_t=\{m:\ p_m(z_t)>\alpha_m\}.$$
OOD 分数 $\mathrm{ODS}_t=1-\max_m p_m(z_t)$。可交换性下 $\Pr(m_t\in\widehat M_t)\ge1-\alpha$；似然比有界（$\le L$）的漂移下覆盖损失至多 $\eta(L)$。有效集尺寸 $k_t=|\widehat M_t|$ 与 $\mathrm{ODS}_t$ 逐拍入账本。U56 的点估计只是 $|\widehat M_t|=1$ 的退化情形。

**定义 200（集值安全传播）**：
$$\underline V_k=\min_{m\in\widehat M_t}V_k(p^{step};m),\qquad \mathcal T^{set}_{imp}=\bigcup_{m\in\widehat M_t}\mathcal T_{imp}(m),$$
$$\underline h^{coop}_{ij}=\min_{m_i\in\widehat M_{t,i},\,m_j\in\widehat M_{t,j}}h^{coop}_{ij}(\cdot;m_i,m_j),\qquad \underline h^{phase}_{ij}=\min_{\theta_i\in\widehat\Theta_{t,i},\,\theta_j\in\widehat\Theta_{t,j}}h^{phase}_{ij}.$$
当 $|\widehat M_t|\ge2$ 或 $\mathrm{ODS}_t>\tau_{ood}$：残差归因保持**模式边际**多假设，授权降到 A2 及以下，MPC 切换到最坏模式管。

**定义 201（接触探针库与信息价值）**：探针 $\pi=(\delta x,\delta p^{step},\Delta\theta,\tau_\pi)\in\Pi$ 为参数化扰动。信息价值
$$\mathrm{IV}(\pi)=\mathbb E\big[H(\widehat M_t)-H(\widehat M_{t+\tau_\pi})\big|\pi\big]-\lambda_{risk}\max\big(0,\ V_{probe}-\underline V^{post}_\pi\big)-\lambda_{th}E_\pi+\lambda_{pd}\,\Delta\mathrm{PD}_{ij}.$$
门控：仅当 $\underline V\ge V_{probe}$ 且 $t\notin\mathcal T^{set}_{imp}$ 时可执行；预算：$\sum_k\bar r_{\pi_k}\le B_{risk}$、$\sum_k E_{\pi_k}\le B_{th}$。

**定义 202（溯源化接触数据集与校准事务）**：数据集 $\mathcal D_t$ 中每条样本带来源 $s\in\{\mathrm{anchor},\mathrm{weak}\}$ 与 provenance 哈希；锚定比例 $\rho_{anc}(t)$；标签污染界 $\epsilon_{lab}\le(1-\rho_{anc})\,\epsilon_{est}$；校准新鲜度 $\phi_{cal}(t)=\sum_i w_i(z_{now})/\sum_i w_i$。重校准为事务：候选集 → 留出覆盖验证（$\ge1-\alpha-\epsilon_c$）→ 提交或回滚。

**定义 203（预测式混合生存 MPC）**：时域 $H\le3$ 步，决策 $\mathbf u_{k:k+H}=\big(p^{step}_{k:k+H},\ \sigma_{k:k+H}\in M^{H+1},\ \lambda_{k:k+H},\ \pi\in\Pi\cup\{\emptyset\}\big)$；动力学为各模式 DCM/LIPM 流 + 切换冲量映射 $\hat p_k$。约束：终端 $\xi_{k+H}\in\mathrm{Viab}_H$（保守内近似）；摩擦锥 $\mathcal K_i$ 与闭环 $\Phi_{cl}=0$；相位屏障 $h^{phase}\ge0$；预支无归因窗口（计划切换落点不在 $\mathcal T^{set}_{imp}$ 内且切换前预定位）；机会约束 $\Pr\big[\underline V_\ell\ge0,\ \forall\ell\le H\ \big|\ \widehat M\big]\ge1-\beta$（最坏模式或 CVaR 实现）。目标 = 任务进度 + $\mathrm{IV}(\pi)$ + 平滑项。模式枚举 MIQP（模式束 $\le32$），温启动；超时回退贪心 $V_k$。

**定义 204（生存管与递归可行性）**：管 $\mathbb T_t=\{x:\ \underline V_t(x;\widehat M_t)\ge\eta_{tube}\}$。若 (i) 终端集为 $\mathrm{Viab}(\mathcal H,\mathcal S)$ 的内近似，(ii) 扰动被 $\widehat M$ 覆盖（$\|e\|\le\bar e(\widehat M)$），(iii) 每步重解可行或回退保守模式保持 $\underline V\ge\eta_{tube}$，则闭环轨迹以概率 $\ge(1-H\alpha)(1-\beta)$ 保持在 $\mathcal S$。

**定义 205（探针-任务联合调度与多机去同步）**：探针时隙满足 $\min_{i\ne j}\big|t^{probe}_i-t^{probe}_j\big|\ge\Delta_{probe}$，且不在任何协同对的高耦合相位带内；探针动作进入相位屏障约束，禁止「全队同时扰动」的瞬态共模。

**定义 206（覆盖率追踪与分布偏移告警）**：滑窗实现覆盖 $\hat c_W=\frac{1}{|W|}\sum_{t\in W}\mathbf 1\big[m^{proxy}_t\in\widehat M_t\big]$；真实覆盖下降 $\Delta$ 时 $|W|\ge\ln(2/\delta)/(2\Delta^2)$ 即以概率 $\ge1-\delta$ 检出。触发：重校准事务 + 探针优先级提升 + 证书降级。这把 U55 的 ShiftAlert 扩展到接触/相位特征，给 U56 的「接触估计独立审计」一个在线逐拍的量化版本。

**定义 207（数据-预测证书 CertV13）**：
$$\mathrm{CertV13}=\mathrm{CertV12}\wedge\mathrm{ContactSetValid}\wedge\mathrm{PredictiveFeasible}\wedge\mathrm{ProbingOK}\wedge\mathrm{CalibFresh},$$
$\mathrm{ContactSetValid}:=\hat c_W\ge1-\alpha-\epsilon_c\wedge\mathbb E|\widehat M_t|\le\bar k\wedge\mathrm{ODS}$ 超阈率 $\le\bar o$；$\mathrm{PredictiveFeasible}:=$ 管可行率 $\ge\theta_{tube}\wedge$ MPC 超时率 $\le\epsilon_{sol}$；$\mathrm{ProbingOK}:=$ 预算未超 $\wedge$ 探针致跌数 $=0\wedge$ IV 日志完整；$\mathrm{CalibFresh}:=\phi_{cal}\ge\phi_{min}\wedge\rho_{anc}\ge\rho_{min}$。证书附带 data_manifest、probe_manifest、mpc_manifest。失效显式降到 G2/G3。

**定义 208（探针风险与预算硬界）**：$\Pr(\text{探针致跌}|\pi)\le\bar r_\pi$ 且 $\sum_k\bar r_{\pi_k}\le B_{risk}$；预算耗尽 → 只许被动模式，A3/A4 冻结；任何一次探针致跌 → 一票否决 + 两段尸检 + 探针库冻结复审。

**定义 209（数据共因与相关覆盖失效）**：全队共享校准集/漂移权重为共因 $v_{data}$，则 $\Pr(\bigcap_i E_i^{cov})\ge\Pr(v_{data}\text{ 陈旧或被污染})\cdot\prod_i(1-\epsilon_i)>0$；定义 $\zeta_{data}=\Pr(v_{data}\text{ 陈旧})\cdot\rho^{data}_{shared}$，CertV13 要求 $\zeta_{data}\le\zeta_{max}$，否则禁止 A3/A4 并强制校准分片。

**定义 210（递归信任链）**：$\mathrm{Trust}_{tot}=\min(\text{标签质量},\ \text{覆盖有效性},\ \text{MPC 求解器有效性},\ \text{探针预算合规},\ \mathrm{Trust}_{CertV12})$；证书聚合逐环校验，任何一环缺失即整链降级，不允许「上游失效但下游仍发证」。

### 算法 U57-SAPV（Self-Auditing Predictive Viability for Bipedal Federations）

```python
# ── 双足智能体单拍：保形接触集 → 集值传播 → 覆盖追踪 → 预测式 MPC（含探针）→ 协同/相位 → 校准事务 → CertV13 ──
def U57_sapv_agent_tick(agent, Map, M_bus, federation, t_cycle):
    # 0. 邻居状态与共享观测（继承 U56）
    nbr = {j: federation.get_state(j) for j in agent.neighbors}
    shared_obs = federation.get_shared_observations(agent.id)

    # 1. 加权保形接触集与 OOD 分数（定义 199）：点估计升格为集合
    z_t = agent.contact_features()          # 足底力谱 + IMU + 关节力矩 + 事件时序
    M_hat, ods_t = agent.conformal_contact.predict(z_t)
    theta_t, Theta_hat = agent.phase_conformal.predict(agent.gait_events)

    # 2. 集值安全传播（定义 200）：窗口并集 + 最坏模式
    T_imp_set = union_impulse_windows(M_hat, agent.contact_schedule)
    in_impulse = t_cycle in T_imp_set
    if len(M_hat) >= 2 or ods_t > Map.tau_ood:
        agent.hold_mode_marginal_hypotheses(M_hat)   # 模式边际多假设（U56 三假设的集值推广）
        agent.downgrade(reason="contact_set_ambiguous", ods=ods_t)

    # 3. 覆盖率追踪与分布偏移告警（定义 206）
    agent.coverage_tracker.update(M_hat=M_hat, realized=agent.contact_truth_proxy(z_t))
    if agent.coverage_tracker.alarm():               # 滑窗覆盖跌破 1-α-ε_c
        agent.calib_txn.request_recalibration()
        agent.probe_scheduler.prioritize()
        agent.downgrade(reason="coverage_alarm")

    # 4. 相位条件可辨识性（继承 U56 定义 189，作用于窗口并集与最坏模式）
    X_t = build_residual_tensor(agent, Map)
    mu_m, sigma_min = phase_conditioned_identifiability(X_t, M_hat, Map)
    if in_impulse or mu_m < Map.mu_min_worst(M_hat) or sigma_min < Map.mu0_worst(M_hat):
        agent.hold_attribution({f, i, impact})
        agent.downgrade(reason="contact_unidentifiable")
        o = None
    else:
        o = M_FT.detector.detect(X_t) if tensor_energy(X_t) >= Map.e_det_trigger else None

    # 5. 浮动基座解耦标定（继承 U56 定义 193，不变）：只有 Σ_rel 进入信任
    ...

    # 6. 预测式混合生存 MPC（定义 203）：落脚 + 模式日程 + 内力 + 探针联合优化
    probe_cands = agent.probe_scheduler.candidates(
        gate=(underline_V(agent, M_hat) >= Map.V_probe_gate) and (not in_impulse))
    sol = hybrid_viability_mpc(
        agent.state, H=Map.H_mpc, M_hat=M_hat,
        viab_terminal=Map.viab_table_H,              # 可生存核保守内近似（离线采样）
        T_imp_set=T_imp_set,                         # 预支无归因窗口约束
        probe_cands=probe_cands, probe_value_fn=info_value,
        coop_peers=nbr, friction=Map.friction_cones,
        phase=(theta_t, Theta_hat, nbr, Map.Theta_adm))
    if sol.timeout:
        p_step, sigma = greedy_viability_fallback(agent, M_hat)   # U56 贪心回退
        agent.downgrade(reason="mpc_timeout")
    else:
        p_step, sigma, lam, pi = sol.unpack()

    # 7. 集值可生存裕度与管保持（定义 204）
    V_under = min(viability_margin(p_step, agent.state, m, Map.viab_table) for m in M_hat)
    if V_under < Map.eta_tube:
        p_step = conservative_mode_fallback(agent, M_hat)         # 双支撑/慢步频
        agent.downgrade(reason="tube_margin")

    # 8. 闭环协同（ADMM，最坏模式）与相位屏障（继承 U56，作用于集值量）
    if agent.has_cooperative_peers(nbr):
        lam, p_step, coop_ok = admm_cooperative_viability(
            agent, nbr, p_step, mode_set=M_hat,
            closure=Map.closure_constraints(agent.id, nbr),
            friction_cones=Map.friction_cones, viab_tables=Map.viab_table)
        if not coop_ok:
            agent.fail_safe_coop()                                # 松手/降载/后撤
            agent.downgrade(reason="closed_chain_infeasible")
    for j in agent.neighbors:
        if phase_barrier(theta_t, nbr[j].theta, Map.Theta_adm[(agent.id, j)]) < 0:
            agent.phase_corrector.nudge(direction=nbr[j].theta)
            agent.downgrade(reason="phase_desync", peer=j)

    # 9. 探针执行与溯源数据入账（定义 201/202/208）
    if pi is not None:
        outcome = agent.execute_probe(pi, guarded=True)
        entry = label_probe(outcome,
                            anchors=Map.contact_anchors(agent.pos),  # 测力台/动捕/标记地形
                            weak=agent.contact_estimator.last())
        agent.contact_dataset.append(entry, provenance=Map.provenance_hash(entry))
        agent.probe_budget.charge(risk=outcome.risk_bar, energy=outcome.E)

    # 10. 校准事务（定义 202）：验证-提交-回滚
    if agent.calib_txn.ready() and agent.contact_dataset.fresh_phi() >= Map.phi_min:
        cand = refit_conformal(agent.contact_dataset)
        if holdout_coverage(cand) >= 1 - Map.alpha - Map.eps_c:
            agent.conformal_contact.commit(cand)
        else:
            agent.calib_txn.rollback()
            agent.downgrade(reason="calib_reject")

    # 11. 策略推理与混合安全屏蔽（继承 U56，作用于集值量）
    a_nom = fuse_actions(agent.policy_obs(agent.state),
                         agent.policy_rec(agent.state, o),
                         agent.policy_bc(agent.state, o), priority=Map.action_priority)
    a_safe = hybrid_safety_shield(a_nom, p_step, agent.state, mode_set=M_hat,
                                  nbr={j: nbr[j].state for j in agent.neighbors},
                                  h_coop=agent.coop_barrier, h_phase=agent.phase_barrier,
                                  margin=agent.cbf_margin)
    if not a_safe.feasible:
        a_safe = agent.fail_safe_action()
        agent.log_event("hybrid_infeasible", V_under=V_under)

    # 12. 相位多样互验（继承 U56 定义 195）+ 执行/记账/CertV13（定义 207）
    for j, obs_j in shared_obs.items():
        if obs_j.common_entity_id == agent.observed_entity_id and \
           phase_desynchronized(theta_t, nbr[j].theta, Map.Theta_corr, Map.eps_theta):
            dcal = cross_calibration_check(agent.calib_state, federation.members[j].calib_state,
                                           obs_j.T_ij_vis, obs_j.T_ij_prop,
                                           stable_frame="contact_anchored")
            agent.evidence_cross.append(CrossEvidence(peer=j, delta_cal=dcal,
                                                      passed=dcal <= Map.tau_cal))
    agent.step(a_safe)
    agent.ledger.append(agent.build_ledger_entry(t_cycle))
    federation.ledger.append(agent.ledger[-1].federated_view())
    agent.cert_v13 = evaluate_cert_v13(agent, federation)


# ── 联邦层：探针去同步调度、覆盖/新鲜度聚合、数据共因审计、证书发布 ──
def U57_federation_loop(federation, Map, M_bus, fleet_F):
    # 1. 多机探针去同步调度（定义 205）：禁止全队同时扰动
    federation.probe_plan = desync_probe_schedule(federation, Map.delta_probe,
                                                  forbidden_bands=Map.coupled_phase_bands())

    # 2. 覆盖率与校准新鲜度聚合（定义 206/202）
    for i, m in federation.members.items():
        if m.coverage_tracker.window_cov < Map.cov_floor:
            federation.downgrade(i, reason="fleet_coverage")

    # 3. 数据共因审计（定义 209）：共享校准集/漂移权重的 ζ_data
    zeta_data = data_common_cause(federation.calib_sharing_graph,
                                  stale_flags=federation.calib_stale_flags())
    if zeta_data > Map.zeta_max:
        federation.downgrade_all_A3_A4(reason="data_common_cause")
        federation.enforce_calib_sharding()           # 强制每机独立留出集

    # 4. CertV12 层继承审计（运动共模、相位多样、混合 gap……同 U56，略）

    # 5. CertV13 聚合与发布（定义 207/210：逐环校验，最弱环决定证书层级）
    if federation.dirty:
        federation.cert_v13 = aggregate_cert_v13(federation)   # min-trust chain
        for m in federation.members.values():
            m.federation_cert = federation.cert_v13
    publish(Map.vN, federation=(federation.cert_v13, federation.roster_hash(),
            federation.data_manifest_hash(), federation.probe_manifest_hash(),
            federation.mpc_summary(), federation.ledger.root_hash()))


# ── 证书评估：CertV13 = CertV12 ∧ 集有效 ∧ 预测可行 ∧ 探针合规 ∧ 校准新鲜（定义 210：逐环取最小）──
def evaluate_cert_v13(agent, federation):
    v12_ok = agent.cert_v12.valid                                  # U56 全链
    set_ok = (agent.coverage_tracker.window_cov >= 1 - Map.alpha - Map.eps_c
              and agent.mean_set_size <= Map.k_bar
              and agent.ods_exceed_rate <= Map.o_bar)
    mpc_ok = (agent.tube_feasible_rate >= Map.theta_tube
              and agent.mpc_timeout_rate <= Map.eps_sol)
    probe_ok = (not agent.probe_budget.exceeded
                and agent.probe_fall_count == 0
                and agent.probe_log.complete)
    calib_ok = (agent.contact_dataset.fresh_phi() >= Map.phi_min
                and agent.contact_dataset.anchor_ratio >= Map.rho_min)
    return CertV13(base=v12_ok, contact_set_valid=set_ok, predictive_feasible=mpc_ok,
                   probing_ok=probe_ok, calib_fresh=calib_ok,
                   level=compute_level_v13_min_chain(v12_ok, set_ok, mpc_ok,
                                                     probe_ok, calib_ok))
```

### 复杂度分析

| 阶段 | 复杂度 | 延迟 | 备注 |
|---|---|---|---|
| 加权保形接触集 | $O(\lvert M\rvert\log n_{cal}+d_z)$ 摊还（分位数缓存） | <0.5ms | 逐拍；重校准 $O(n_{cal}d_z)$ 事件驱动 |
| OOD 分数与覆盖率追踪 | $O(1)$ 摊还 | <0.1ms | 滑窗计数 |
| 集值传播（窗口并集/最坏模式） | $O(\lvert\widehat M_t\rvert)\le O(\lvert M\rvert)$ | <0.2ms | $\lvert M\rvert=5$ |
| 预测式混合 MPC | $O(N_{enum}\cdot(H d_x)^3)$ 最坏；温启动后 1–3ms | <3ms | $H\le3$，模式束 $\le32$，超时回退贪心 |
| 探针调度与信息价值 | $O(\lvert\Pi\rvert\cdot H)$ | <0.3ms | $\lvert\Pi\rvert\le16$ |
| 闭环协同 ADMM（最坏模式） | $O(\lvert\mathcal C\rvert\cdot iter\cdot d_\lambda)$ | 1–2ms | 继承 U56，3–5 迭代 |
| 校准事务（含留出验证） | $O(n_{cal}\cdot d_z+n_{hold})$ | 离拍 | 事件驱动，不占控制拍 |
| CertV13 聚合（逐环校验） | $O(\lvert\mathcal F\rvert)$ | <0.5ms | 事件驱动 |

**热/开销预算对比 U56**：在线新增来自保形集与集值传播（<1ms）、预测式 MPC（+1–3ms，贪心拍 +0.2ms）、探针调度（<0.3ms）、覆盖追踪（<0.1ms）；协同拍 ADMM 额外 1–2ms。总计 <5ms/拍（协同 <7ms/拍），较 U56 平均热成本增加约 8–12%；主动探针的热代价单独计入 $B_{th}$，非探针拍不变；重校准与留出验证离拍执行。换来的是**逐拍可度量的估计器有效性、带覆盖保证的接触不确定性、提前预支的冲击窗口、以及在安全边界内主动购买信息的能力**。

### 正确性论证

**引理 25（加权保形覆盖）**: 在定义 199 下，若校准集与当前样本可交换，则 $\Pr(m_t\in\widehat M_t)\ge1-\alpha$；若不可交换但似然比有界（$\mathrm{LR}\le L$），覆盖损失至多 $\eta(L)=O(\sqrt{L/n})$ 量级。证明：交换性下保形 p 值（随机化后）均匀分布于 $[0,1]$，阈值 $\alpha_m$ 直接给出覆盖；加权仅在 LR 有界时以权重比扰动 p 值分布，由 Le Cam 引理以总变差距离界定偏移。∎

**引理 26（窗口并集的禁归因保守性）**: 在定义 200 下，若 $m^{true}\in\widehat M_t$，则 $\mathcal T^{set}_{imp}=\bigcup_{m\in\widehat M_t}\mathcal T_{imp}(m)\supseteq\mathcal T_{imp}(m^{true})$，真实冲击窗口必被禁归因覆盖，不发生足落脉冲静默归因——这是 U56 引理 23 的集值强化。证明：$m^{true}\in\widehat M_t$ 时并集包含其真实窗口；归因禁止取并集即取最保守假设。∎

**定理 31（集值传播的高概率安全）**: 在定义 199/200 下，若每拍覆盖 $\ge1-\alpha$ 且对每个 $m\in\widehat M_t$ 有 $\underline V\ge0$、$\underline h^{coop}\ge0$、$\underline h^{phase}\ge0$（最坏模式意义），则真实模式下的安全裕度以概率 $\ge1-\alpha$ 保持非负；时域 $H$ 步并集界为 $1-H\alpha$。证明：真实模式以概率 $1-\alpha$ 落入 $\widehat M_t$；条件于该事件，最坏模式约束逐项蕴含真实模式约束（min 取到更严的一侧）。∎

**定理 32（预测式 MPC 的递归可行性与生存）**: 在定义 203/204 下，若 (i) 终端集为 $\mathrm{Viab}(\mathcal H,\mathcal S)$ 的保守内近似，(ii) 扰动被 $\widehat M$ 的管覆盖（$\|e\|\le\bar e(\widehat M)$），(iii) 每步重解可行或回退保守模式保持 $\underline V\ge\eta_{tube}$，则闭环轨迹满足递归可行性，且 $x(t)\in\mathcal S$ 以概率 $\ge(1-H\alpha)(1-\beta)$ 成立。证明：标准递归可行性归纳——$k$ 步可行解平移（按模式日程）后给出 $k+1$ 步候选解，扰动被管吸收，终端条件由内近似保持；集值机会约束给出概率下界；回退分支保证 (iii) 不破坏归纳前提。∎

**定理 33（探针门控的风险有界性）**: 在定义 201/208 下，受门控（$\underline V\ge V_{probe}>0$、$t\notin\mathcal T^{set}_{imp}$）与预算（$\sum\bar r_\pi\le B_{risk}$）约束的探针，其导致的额外跌倒概率至多 $B_{risk}$，且探针不会把状态推出可生存核。证明：门控保证出发点在管内且不在冲击窗口内；探针幅度受 $V_{probe}$ 裕度限制，其失效概率被 $\bar r_\pi$ 上界化并按预算线性累加；致跌一票否决阻止预算耗尽后的继续冒险。∎

**定理 34（校准事务的覆盖单调性）**: 在定义 202 下，若提交条件为留出覆盖 $\ge1-\alpha-\epsilon_c$，则提交后线上覆盖至多比提交前下降 $\epsilon_c$ 加采样误差；回滚保持旧集不变。故校准事务不可能把系统从「有效」推入「静默失效」。证明：留出集与线上流在事务时刻的分布差被 $\epsilon_c$ 与采样误差界定；事务原子性保证失败即回滚。∎

**定理 35（CertV13 单调蕴含 CertV12）**: CertV13 = CertV12 ∧ 四个新合取项，由合取单调性，CertV13 成立蕴含 CertV12 成立；反之不成立（U56 合格而数据层失效时 CertV13 拒绝发证并降级）。∎

**命题 52（覆盖率告警的检测延迟）**: 在定义 206 下，若真实覆盖下降 $\Delta$，滑窗 $|W|\ge\ln(2/\delta)/(2\Delta^2)$ 后以概率 $\ge1-\delta$ 触发告警（Hoeffding），双侧误报率 $\le\delta$。∎

**命题 53（数据共因的相关覆盖失效）**: 在定义 209 下，全队共享校准集 $v_{data}$ 时，$\Pr(\bigcap_i E_i^{cov})\ge\Pr(v_{data}\text{ 陈旧})\cdot\prod_i(1-\epsilon_i)>0$，独立假设低估联合失效；CertV13 以 $\zeta_{data}\le\zeta_{max}$ 与强制校准分片硬门控。∎

### 实验设计

1. **保形覆盖 vs 地形漂移（仿真+真机留出）**: Isaac Sim 域随机化（摩擦/坡度/地形类别漂移）+ 真机留出地形，比较加权保形集与 softmax 置信度。假设：保形集实现覆盖 $\ge1-\alpha-0.02$；softmax 覆盖在漂移下崩塌（下降 $>0.15$）；OOD 分数 AUC $\ge0.9$。

2. **集值传播 vs 点估计安全**: 注入滑移/误判场景，测最坏模式 $\underline V$ 拦截的「自信误判」致跌事件。假设：集值传播把致跌率降 $\ge50\%$，代价为可行率下降 $\le10\%$。

3. **主动探针 vs 被动采集**: 同等时间预算下比较校准集有效样本量与 OOD 检出延迟。假设：探针使检出延迟缩短 $\ge2\times$、ESS 提升 $\ge3\times$，且探针致跌数 $=0$。

4. **预测式 MPC vs 贪心 $V_k$**: 边界工况（坡地急停、扰动后恢复）测跌倒率、预定位率、兜底触发率。假设：跌倒率降 $\ge40\%$，冲击窗口前预定位率 $\ge90\%$。

5. **MIQP 实时性**: $H\le3$ 模式枚举 + 温启动，100–200Hz。假设：p99 $<5$ms，超时回退率 $<1\%$，回退期安全事件 $0$。

6. **探针-预算帕累托**: 扫 $B_{risk},B_{th}$，画信息价值/成本曲线。假设：预算耗尽自动转被动且证书按定义 208 降级；存在使 $\mathrm{IV}$/成本最大的预算区间。

7. **多机探针去同步**: 3–5 机同时 vs 去同步探针，测瞬态相关与协同可行率。假设：去同步后相关瞬态 $<5\%$，$\Delta_{probe}$ 扫描存在安全-信息最优窗口。

8. **覆盖率告警延迟**: 注入阶跃/缓慢漂移，实测延迟与命题 52 界比较。假设：检出延迟 $\le$ 界的 $1.5\times$，误报率 $<5\%$。

9. **端到端 3 个月联邦运营**: 6–10 机、2 联邦、3 任务（搬运/巡检/编队）。产出：CertV13 版本链、数据溯源账本、探针日志、覆盖轨迹、降级/恢复日志。

10. **对抗：标签污染与漂移权重攻击**: 弱标签投毒、伪造 in-distribution 特征绕过 OOD。假设：锚定比例门控与 $\zeta_{data}$ 检出率 $\ge90\%$，误降级率 $<10\%$。

### 风险登记 R606–R620（继承 U56 R581–R605，新增 R606–R620）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R581–R605 | 继承 U56（接触估计错误、DCM 近似失效、非凸内力、相位张力、基座漂移、运动共模、gap 覆盖、ADMM 延迟、fail-safe 跌倒等） | — | 继承缓解并叠加集值/探针/MPC 审计 |
| R606 **校准集非交换/陈旧** | 覆盖保证静默失效（最大风险） | **极高** | 漂移加权 + 新鲜度门控 + 覆盖率滑窗 + 探针优先刷新 + 锚定数据回灌 |
| R607 **弱标签污染** | 校准集被估计器自证污染 | 高 | 锚定比例 $\rho_{anc}$ 门控 + 标签溯源 + 对抗留出验证 |
| R608 **探针致跌** | 安全边界内扰动仍跌倒 | 高 | 生存门控 + 幅度受限 + 风险预算 + 一票否决尸检 |
| R609 **MIQP 超时/组合爆炸** | 实时性破坏 | 中高 | $H\le3$ + 模式束裁剪 + 温启动 + 贪心回退 |
| R610 **探针-任务冲突** | 预算耗尽、任务延迟 | 中 | 任务感知探针调度 + 预算分层 + 被动降级 |
| R611 **多机同步探针共模** | 相关瞬态破坏协同 | 中 | $\Delta_{probe}$ 去同步 + 相位带禁探 |
| R612 **覆盖率窗口选择偏差** | 告警过迟/误报风暴 | 中 | Hoeffding 自适应窗 + 双侧界 + 迟滞 |
| R613 **漂移权重对抗利用** | 伪装同分布绕过 OOD | 中 | LR 界监测 + 多核冗余 + 对抗留出 |
| R614 **终端 Viab 内近似误差** | 递归可行性破缺 | 中 | 保守裕度 $\eta_{tube}$ + 域随机化 + 真机留出 |
| R615 **探针分布 ≠ 部署分布** | 校准迁移失配 | 中 | 任务地形分层采样 + 覆盖门控 |
| R616 **溯源链账本膨胀** | 存储/同步成本 | 低 | 摘要树 + 分代归档 |
| R617 **SOCP 摩擦锥数值病态** | 求解失败 | 低 | 锥缩放 + 正则化 + 回退 |
| R618 **探针扰动污染相位估计** | 相位屏障误触发 | 中 | 探针期相位证据降权 + 窗口标记 |
| R619 **告警误报风暴** | 频繁降级/重校准 | 中 | 迟滞阈值 + 预算化告警 |
| R620 **信任链最弱环被跳过** | 证书聚合 bug 发证 | 低 | 定义 210 逐环校验 + 声明链完整性测试 |

**最大风险**: **有效性层在最需要它的时刻静默失效**——保形覆盖与 OOD 分数的保证都依赖「校准集与部署分布可交换（或漂移权重正确）」，而地形-接触非平稳恰恰使校准集整体陈旧、漂移权重可被同源或对抗数据污染；届时覆盖保证静默失效，系统带着「已检测过 OOD」的自信**集体**误判接触，CertV13 的数据层成为新的、比 U56 的接触估计器更隐蔽的共模信任根（「OOD 检测器自己会 OOD」）。缓解只能压缩而不能根除：漂移加权把失效从「无声」变成「可测」（覆盖率滑窗 + Hoeffding 告警），校准事务把失效从「持久」变成「可回滚」，$\zeta_{data}$ 与递归信任链把失效从「隐身」变成「显式占位」，探针与锚定数据把校准集从「静态」变成「可持续刷新」；但这一切的强度最终受限于「校准/标签机制本身可靠」这一层——它无法在本轮内部完全闭合。保留 U56 联邦、U54 试验台、U53 中间件、U52 $B_0$ 基线作为不可绕过的最后防线。

### 风险累计 vs U47 → U48 → U49 → U50 → U51 → U52 → U53 → U54 → U55 → U56 → U57

- **U47→U48**: 采样偏差 → 金融定价 → 市场对齐
- **U48→U49**: 金融定价 → 实时风险状态（FM-SLAM-HRC） → 可审计决策链
- **U49→U50**: 独立误差相加 → 共享场景图的迁移风险上界 → 单一坐标系 + 共模对冲
- **U50→U51**: 静态证书 → 流式声明证书（在线上界 + 声明链 + 热力学预算） → 可审计、可许可、热力学有界的持续信任流
- **U51→U52**: 静态降级/冻结 → 中间件强制执行的容错运行时契约 + 主动容错控制 → 从「诚实地不安全」走向「诚实地、受控地降级并重构」
- **U52→U53**: 表格化诊断 + 手工重构 → 开放集故障检测 + 屏蔽式行为克隆 + 协同覆盖审计 → 从「可验证的运行时契约」走向「可学习但需共同举证的恢复系统」
- **U53→U54**: 自证式协同覆盖审计 + 二元恢复 + 仿真/名义依赖 → 真机标准化试验台 + 分级跌倒分类 + 小样本顺序认证 + 硬件锚定来源 → 从「可学习但需共同举证」走向「真机上、统计有效、抗幸存者偏差的认证」
- **U54→U55**: 中心化一次性真机认证 + 静态标定 + CBF 滤波器 → 持证智能体联邦 + 持续标定互验 + 分布式 CBF + Isaac Sim gap 监测 → 从「中心化试验台认证」走向「日常交互中连续产生证据的联邦智能体安全系统」
- **U55→U56**: 连续 CBF + 成对间隔 + 刚体标定 + 独立互验 → 混合可生存核 + 接触感知三假设 + 闭环协同屏障 + 相位同步 + 运动共模图 + 相位多样互验 → 从「持证智能体联邦」走向「接触一致、相位去相关、闭环可生存的协同双足安全运行时」
- **U56→U57**: 接触/相位估计器可信为公理 + 贪心逐步决策 + 被动/独立的数据采集 → **加权保形接触集 + 集值安全传播 + 预算化主动探针 + 预测式混合 MPC + 校准事务与新鲜度门控**（估计器可信为可度量量、预见性时域决策、安全边界内的主动信息购买）→ 从「接触一致、相位去相关、闭环可生存」走向「分布有效、探针自审、预测生存」；把共模风险从「算法/时间相位维度」推进到「**数据分布维度**」。
- **跨越**: U57 不是给 U56 加一个 OOD 检测器，而是改写了三个接口：估计器输出如何进入安全逻辑（点 → 集）、决策看到多远（一步 → 时域）、数据从哪来（被动 → 有预算的主动）。三者共同的代价是引入了新的信任根——校准/漂移机制本身；定义 209/210、$\zeta_{data}$ 与递归信任链是对它的显式封堵，但封堵强度受限于「校准数据本身可靠」这一层，本轮无法内部闭合。下一轮（U58）若灵感词给出「因果推断」「形式化验证」「数字孪生」「触觉/多模态」，可从接触事件因果归因（打破标签循环依赖）、混合自动机的机器可验证安全（绕开学习式信任根）、接触-地形数字孪生（合成校准数据对抗陈旧）、触觉独立接触估计（模态轴封堵）进一步闭合这一新风险。
<!-- ARTIFACT:END -->

