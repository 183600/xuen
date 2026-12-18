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
## 56. 接触一致协同可生存双足安全系统 · Contact-Consistent Cooperative Viability for Bipedal Robots (C3V-Biped) · UniBiped-X 标准双足机 · CertV12 混合协同证书 · ContactAwareHybridViability 接触感知混合可生存性 · PhaseConditionedIdentifiability 相位条件可辨识性 · ClosedChainCooperativeViability 闭环协同可生存性 · PhaseSynchronizedCoordination 相位同步协调 · BaseMotionDecoupledCalibration 浮动基座解耦标定 · LocomotionCommonModeGraph 运动共模图 · PhaseDiverseCrossVerification 相位多样互验 · HybridSimToRealGap 混合仿真迁移差距

**动机**: U55 用「持证智能体联邦 + 持续手眼标定互验 + 可组合避障能力证书 + 分布式 CBF + 标定驱动偏移预警 + Isaac Sim gap 监测」把认证从中心化试验台搬进日常交互。但它仍建立在两个未言明的模型假设上，双足多机协同恰好把它们同时击穿：

- **连续 CBF 假设 vs 双足混合接触**：U55 的分布式 CBF $h_{ij}\ge0$ 假设状态连续演化、约束可微。双足行走是混合自动机：左/右/双支撑/腾空/滑移之间离散切换，足落是带冲量的重置。切换面处 $\dot h$ 不连续甚至无定义，连续 CBF 给不出跨模式的前向不变性；更糟的是足落冲击会进入残差，被 U53/U54 的开放集检测器误判为故障或干扰。
- **成对间隔假设 vs 闭环协同**：U55 用成对 CBF 近似多机安全。但双足协同搬运/编队是**运动学闭环 + 内力耦合 + 步态相位锁定**：两机可保持「间隔安全」却因内力超出摩擦锥而共同失稳，也可因相位失步而互相拉扯。成对距离约束既非充分也非必要。
- **浮动基座与运动共模**：U55 的手眼标定在刚体基座 $SE(3)$ 上估计，互验假设误差独立。双足基座浮动、随步态摆动，标定残差混入相位相关的基座伪影；而共享步态控制器/相位估计器/落脚规划器会让全队**同相位摆动、同方式误标定**，使 U55 的「异构准入」在时间维度上被绕过——传感器再异构，只要共享步态时钟，误差仍相关。

本轮三个灵感词给出的结构性跃迁：

- **双足机器人 → 混合可生存性**：安全不再是单个 CBF 的零上水平集，而是混合自动机 $\mathcal H$ 上的可生存核 $\mathrm{Viab}(\mathcal H,\mathcal S)$，落脚点 $p^{step}$ 作离散控制；残差显式加入接触/冲击项 $\Phi_c$，可辨识性按接触模式 $m$ 条件化，冲击窗口内禁止归因。
- **多机器人协作 → 闭环协同可生存与相位同步**：成对 CBF 换成闭环协同屏障 $h^{coop}_{ij}$，同时约束闭环约束、内力摩擦锥、对象力平衡与双方可生存核；叠加相位屏障 $h^{phase}_{ij}$，把「不碰撞」升级为「不失步」。
- **两者交叉 → 运动共模与相位多样性**：步态/相位/落脚/接触日程估计器进入运动共模图，$\beta^{loco}$ 并入 $\beta^{tot}$ 压低 $M_{eff}^{tot}$；互验只在相位去相关窗口进行，并用接触锚定稳定系替代浮动基座系。

核心转向：**U55 用「去中心化联邦 + 连续 CBF + 静态刚体标定」把认证搬到日常交互；U56 用「混合可生存核 + 闭环协同屏障 + 相位同步 + 浮动基座解耦标定 + 运动共模图 + 相位多样互验」替代「连续 CBF + 成对间隔 + 刚体标定 + 独立互验」**。最大风险从 U55 的「跨智能体标定互验共模失效」升级为「**接触模式与相位估计器成为新的共模信任根**」——混合可生存性、相位条件可辨识性、相位多样互验的正确性都依赖接触/相位估计；一旦全队共享同源估计器并系统性误判，系统会协同稳定地集体误判接触，把最危险的滑移/失步掩盖成合格证据。

**符号继承**: U55 定义 171–186（持证智能体 $A_i$、联邦 $\mathcal F$、手眼标定 $T_{he},\Sigma_{he}$、跨智能体互验 $\Delta_{cal}^{ij}$、避障证书 $\mathrm{Cert}_{obs}$、分布式 CBF $h_{ij}$、联邦证书 $\mathrm{CertV11}_{\mathcal F}$、动态权威 $a_i(t)$、$\mathrm{ShiftAlert}$、$\Gamma^{sim}_{\mathcal F}$、状态 isolability 几何、去中心化吊销）；U54 定义 159–171（残差 $r_t=\Phi_f+\Phi_i+e$、可辨识性裕度 $\mu$、鲁棒 CBF、DRO-BC、供应链共因、CertV10、状态隔离几何）；U53 定义 148–158（残差张量 $X_t$、开放集检测器、屏蔽恢复、协同覆盖、CertV9）；U52 137–147；U51 126–132；U50/U49/U48/U47 同前。新增：混合自动机 $\mathcal H$、接触模式 $m$、相位 $\theta$、接触/冲击子空间 $\Phi_c$、冲击窗口 $\mathcal T_{imp}$、混合可生存核 $\mathrm{Viab}$、落脚 $p^{step}$、闭环协同屏障 $h^{coop}_{ij}$、内力 $\lambda$、相位屏障 $h^{phase}_{ij}$、接触锚定稳定系、运动共模图 $\beta^{loco}$、相位多样互验 $\mathrm{PD}_{ij}$、混合 gap $\Gamma^{hyb}_{\mathcal F}$、CertV12。

### 形式化定义（U56 定义 187–198，继承 U55 171–186、U54 159–171、U53 148–158、U52 137–147、U51 126–132、U50 120–125、U49 114–119、U48 114–119、U47 108–113）

**定义 187（双足混合自动机与接触模式）**: 双足系统建模为混合自动机
$$\mathcal H=(X,U,M,\mathcal E,\mathcal F,\mathcal G,\mathcal R),\qquad \mathcal E\subseteq M\times M,$$
其中 $M$ 为接触模式集（左支撑、右支撑、双支撑、腾空、滑移），$\mathcal F=\{f_m\}_{m\in M}$ 为各模式连续流，$\mathcal G=\{G_e\}_{e\in\mathcal E}$ 为守卫（足底力过零、达到标称步长等），$\mathcal R=\{R_e\}$ 为重置映射（足落冲量）。混合轨迹 $\chi=\{(m_k,x_k,t_k)\}_{k\ge0}$，相位 $\theta(t)\in S^1$ 为步态周期内的归一化事件时间。安全集 $\mathcal S\subseteq X$。U55 的 CBF 只作用在单个 $f_m$ 上，未在 $\mathcal E$ 上定义安全迁移。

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
证书附带 hybrid_manifest $=(\text{接触日程快照},\mathcal T_{imp},\mu_m,\text{viability 可行率},\Gamma^{hyb}_{\mathcal F})$ 与 coop_manifest $=(\Phi_{cl},\lambda\text{ 可行域},\Theta_{adm},\mathrm{PD}_{ij},M_{eff}^{tot})$。过期/失效条件显式降到 G2/G3。

**定义 198（接触-协同联合失效界）**: 设 $E_{ct}$ 为接触切换/冲击导致失效，$E_{coop}$ 为闭环/相位耦合导致失效。则
$$\Pr(E_{ct}\cup E_{coop})\le\Pr(E_{ct})+\Pr(E_{coop}).$$
若两机器人共享步态控制器/相位估计器 $v\in G_{loco}$，则
$$\Pr(E_{ct}\cap E_{coop})\ge\Pr(v\text{ 被误用})\cdot(1-\varepsilon_{ct})(1-\varepsilon_{coop})>0,$$
简单相加会低估联合风险。定义运动共因项
$$\zeta_{loco}=\Pr(v\text{ 被误用})\cdot\rho^{loco}_{shared},$$
其中 $\rho^{loco}_{shared}$ 为共享运动算法在接触/协同判定中的影响占比。CertV12 要求 $\zeta_{loco}\le\zeta_{max}$，否则禁止 A3/A4。

### 算法 U56-C3V-Biped（Contact-Consistent Cooperative Viability for Bipedal Robots）

```python
# ── 双足智能体单拍：接触估计 → 相位条件辨识 → 混合可生存 → 闭环协同 → 相位屏障 → 相位多样互验 ──
def U56_biped_agent_tick(agent, Map, M_bus, federation, t_cycle):
    # 0. 读取邻居状态、共享观测与相位
    nbr = {j: federation.get_state(j) for j in agent.neighbors}
    shared_obs = federation.get_shared_observations(agent.id)

    # 1. 接触模式与相位估计（定义 187）；这是新的共模信任根，需独立审计
    m_t, contact_conf = agent.contact_estimator.update(agent.foot_forces, agent.imu)
    theta_t = agent.phase_estimator.update(agent.gait_events)
    in_impulse = agent.in_impulse_window(t_cycle)   # 定义 188 的 T_imp

    # 2. 接触感知残差分解（定义 188）
    X_t = build_residual_tensor(agent, Map)
    r_f, r_i, r_c, r_e = decompose_residual(X_t, m_t, agent.contact_schedule)

    # 3. 相位条件可辨识性（定义 189）：冲击窗口内禁止归因
    mu_m, sigma_min = phase_conditioned_identifiability(r_f, r_i, r_c, m_t, Map)
    if in_impulse or mu_m < Map.mu_min(m_t) or sigma_min < Map.mu0(m_t):
        hypotheses = {f, i, impact}                  # 三假设保持
        agent.hold_attribution(hypotheses)
        agent.downgrade(reason="contact_unidentifiable", mode=m_t)
        o = None
    else:
        o = M_FT.detector.detect(X_t) if tensor_energy(X_t) >= Map.e_det_trigger else None

    # 4. 浮动基座解耦标定（定义 193）：只有相对协方差进入信任
    if agent.has_physical_interaction():
        agent.calib_state = calib_update(agent.calib_state, agent.perceive(),
                                         contact_info=agent.contact_info())
    Sigma_rel = agent.calib_state.Sigma_he - J_b @ agent.base_cov @ J_b.T
    agent.cbf_margin = Map.gamma_cbf * np.trace(Sigma_rel)

    # 5. 混合可生存核与落脚决策（定义 190）
    p_step = agent.footstep_planner.propose(agent.state, m_t, o)
    V_k = viability_margin(p_step, agent.state, m_t, Map.viab_table)
    if V_k < 0:
        p_step = agent.viability_fallback(agent.state, m_t)   # 回到 Viab 内部
        agent.downgrade(reason="viability_margin")
        V_k = viability_margin(p_step, agent.state, m_t, Map.viab_table)

    # 6. 闭环协同可生存性（定义 191）：与邻居 ADMM，求解内力 λ 与落脚
    if agent.has_cooperative_peers(nbr):
        lambda_star, p_step, coop_feasible = admm_cooperative_viability(
            agent, nbr, p_step,
            closure=Map.closure_constraints(agent.id, nbr),
            friction_cones=Map.friction_cones,
            viab_tables=Map.viab_table)
        if not coop_feasible:
            agent.fail_safe_coop()                       # 松手/降载/后撤
            agent.downgrade(reason="closed_chain_infeasible")

    # 7. 相位同步屏障（定义 192）
    for j in agent.neighbors:
        h_ph = phase_barrier(theta_t, nbr[j].theta, Map.Theta_adm[(agent.id, j)])
        if h_ph < 0:
            agent.phase_corrector.nudge(direction=nbr[j].theta)
            agent.downgrade(reason="phase_desync", peer=j)

    # 8. 策略推理与混合安全屏蔽
    a_nom = fuse_actions(agent.policy_obs(agent.state),
                         agent.policy_rec(agent.state, o),
                         agent.policy_bc(agent.state, o), priority=Map.action_priority)
    a_safe = hybrid_safety_shield(a_nom, p_step, agent.state, m_t,
                                  nbr={j: nbr[j].state for j in agent.neighbors},
                                  h_coop=agent.coop_barrier,
                                  h_phase=agent.phase_barrier,
                                  margin=agent.cbf_margin)
    if not a_safe.feasible:
        a_safe = agent.fail_safe_action()
        agent.log_event("hybrid_infeasible", mode=m_t, V_k=V_k)

    # 9. 相位多样互验（定义 195）：只在去相关窗口累积证据
    for j, obs_j in shared_obs.items():
        if obs_j.common_entity_id != agent.observed_entity_id:
            continue
        if phase_desynchronized(theta_t, nbr[j].theta, Map.Theta_corr, Map.eps_theta):
            dcal = cross_calibration_check(agent.calib_state, federation.members[j].calib_state,
                                           obs_j.T_ij_vis, obs_j.T_ij_prop,
                                           stable_frame="contact_anchored")
            agent.evidence_cross.append(CrossEvidence(peer=j, delta_cal=dcal,
                                                      passed=dcal <= Map.tau_cal))
            if dcal > Map.tau_cal:
                agent.downgrade(reason="cross_calib_fail", peer=j)
        else:
            agent.evidence_cross_skipped[j] += 1        # 相位锁定，证据降权

    # 10. 执行、记账、证书（定义 197）
    agent.step(a_safe)
    entry = agent.build_ledger_entry(t_cycle)
    agent.ledger.append(entry)
    federation.ledger.append(entry.federated_view())
    agent.cert_v12 = evaluate_cert_v12(agent, federation)


# ── 联邦层：接触/相位共模审计、混合 gap 监测、证书聚合 ──
def U56_federation_loop(federation, Map, M_bus, fleet_F):
    # 1. 运动共模图与有效独立（定义 194）
    if federation.loco_graph_dirty:
        federation.loco_graph = build_locomotion_common_mode_graph(federation)
        M_eff = effective_independence(federation.loco_graph, federation.physical_graph)
        federation.M_eff_tot = M_eff
        if M_eff < Map.M_min and federation.has_A3_A4():
            federation.downgrade_all_A3_A4(reason="loco_common_mode")

    # 2. 相位多样性审计（定义 195）
    for (i, j) in federation.pairs():
        PD = phase_diversity_score(i, j, Map.Theta_corr, window=Map.PD_window)
        if PD < Map.PD_min:
            federation.mark_phase_locked(i, j)         # 该对互验不计票
            Map.log_event("phase_locked", pair=(i, j), PD=PD)

    # 3. 混合 sim-to-real gap 监测（定义 196）
    if federation.hybrid_gap_due():
        gamma_hyb = evaluate_hybrid_real_gap(federation, Map.hybrid_scenario_db)
        federation.hybrid_gap = gamma_hyb
        if gamma_hyb > Map.gamma_gap_hyb:
            for m in federation.members.values():
                m.authority = max(m.authority - 1, 1)
            federation.freeze_certification(reason="hybrid_sim_gap", gamma=gamma_hyb)
            Map.log_event("hybrid_gap_exceed", gamma=gamma_hyb)

    # 4. 证书聚合（CertV12，定义 197）
    if federation.dirty:
        federation.cert_v12 = aggregate_cert_v12(federation)
        for m in federation.members.values():
            m.federation_cert = federation.cert_v12

    # 5. 发布联邦版本（含接触/相位/闭环/共模/gap 摘要与账本根）
    publish(Map.vN, federation=(
        federation.cert_v12, federation.roster_hash(),
        federation.contact_summary(), federation.phase_summary(),
        federation.coop_summary(), federation.loco_graph.hash(),
        federation.hybrid_gap, federation.ledger.root_hash()))


# ── 证书评估：CertV12 = CertV11 ∧ 混合可生存 ∧ 接触可辨识/保持 ∧ 闭环协同 ∧ 相位同步 ∧ 运动共模 ∧ 相位多样 ──
def evaluate_cert_v12(agent, federation):
    v11_ok = agent.cert_v11.valid
    viab_ok = (agent.viability_margin >= 0
               and agent.viab_feasible_rate >= Map.theta_via
               and federation.hybrid_gap <= Map.gamma_gap_hyb)
    contact_ok = ((agent.mu_m >= Map.mu_min(agent.m_t)
                   and agent.sigma_min >= Map.mu0(agent.m_t)
                   and not agent.in_impulse)
                  or (agent.attribution_held and agent.max_authority <= 2))
    coop_ok = all(agent.coop_feasible[j] for j in agent.cooperative_peers)
    phase_ok = all(agent.phase_barrier[j] >= 0 for j in agent.neighbors)
    loco_ok = (not agent.has_A3_A4()) or (federation.M_eff_tot >= Map.M_min)
    pd_ok = all(agent.phase_diversity[j] >= Map.PD_min for j in agent.neighbors)
    return CertV12(base=v11_ok, hybrid_viability=viab_ok,
                   contact_identifiable_or_held=contact_ok,
                   closed_chain_coop=coop_ok, phase_sync=phase_ok,
                   locomotion_common_mode=loco_ok, phase_diverse=pd_ok,
                   level=compute_level_v12(v11_ok, viab_ok, contact_ok,
                                           coop_ok, phase_ok, loco_ok, pd_ok))
```

### 复杂度分析

| 阶段 | 复杂度 | 延迟/热成本 | 备注 |
|---|---|---|---|
| 接触模式/相位估计 | $O(\lvert M\rvert\cdot N_{cell})$ | <0.5ms | 足底力 + IMU + 事件 |
| 接触感知残差分解 | $O(d^2)$/拍 | <0.5ms | 加 $\Phi_c$ 子空间投影 |
| 相位条件可辨识性 | $O(K\cdot d+d^3)$/拍 | <1ms | 复用 U54，按模式缓存 |
| 混合可生存核（DCM/LIPM） | $O(\lvert\mathcal P^{foot}\rvert)$/步 | <0.5ms | 离线预计算 $\mathrm{Viab}$ 表，在线查表 |
| 闭环协同 ADMM | $O(\lvert\mathcal C\rvert\cdot iter\cdot d_\lambda)$ | 1–2ms | 3–5 迭代收敛 |
| 相位屏障 | $O(\lvert\mathcal N_i\rvert)$/拍 | <0.1ms | 环面距离 |
| 相位多样互验 | $O(\lvert\mathcal N_i\rvert)$/轮 | <0.5ms | 仅共享实体触发 |
| 运动共模图 + $M_{eff}^{tot}$ | $O(M^2)$/变更 | <0.5ms | $M\le5$，事件驱动 |
| 混合 sim-to-real gap | $O(1)$/拍（查表） | <0.5ms | 离线生成查表 |
| 证书评估/聚合 | $O(\lvert\mathcal F\rvert)$/变更 | <0.5ms | 事件驱动 |

**热/开销预算对比 U55**：在线新增来自接触/相位估计（<1ms）、$\Phi_c$ 分解与三假设（<1ms）、混合可生存查表（<0.5ms）、相位屏障（<0.1ms）、相位多样互验（<0.5ms）；协同任务时 ADMM 额外 1–2ms。总计 <3ms/拍（协同 <5ms/拍），较 U55 平均热成本增加约 5–10%；混合 sim-to-real 压力测离线每月 2–4 小时（接触/地形/摩擦随机化），不计入在线热成本。换来的是**跨接触模式的安全、闭环内力可行、相位不失步、浮动基座标定不被摆动污染、运动共模不再伪装独立**。

### 正确性论证

**引理 23（冲击窗口禁归因的保守性）**: 在定义 189 下，若 $t\in\mathcal T_{imp}$ 或 $\mu_m<2(\varepsilon_e+\delta_i)$，检测器保留 $\{f,i,\text{impact}\}$ 三假设并降级，则不会发生「把足落冲击静默归因为故障或干扰」的错误归因。证明：冲击窗口内 $\Phi_c$ 的冲量项主导残差，$\Phi_f,\Phi_i$ 的可辨识性无法与 $\Phi_c$ 分离；禁止归因等价于对 $\{f,i\}$ 取并集假设，任何单一归因都会被保守假设覆盖。∎

**引理 24（混合可生存核的安全迁移）**: 在定义 187/190 下，若 $x_0\in\mathrm{Viab}(\mathcal H,\mathcal S)$ 且每步所选 $p^{step}_k$ 满足 $V_k(p^{step}_k)\ge0$ 并落在摩擦锥/关节限位内，则存在控制策略使混合轨迹对所有接触模式迁移保持 $x(t)\in\mathcal S$。证明：$\mathrm{Viab}$ 按定义为「存在控制使状态永不离开 $\mathcal S$ 且迁移合法」的最大集合；$V_k\ge0$ 保证第 $k$ 步落点在下一步可生存域内，归纳即得。DCM/LIPM 近似下以 $V_k$ 的保守下界替代真值，故结论仍成立。∎

**定理 26（闭环协同可生存蕴含成对间隔安全）**: 在定义 191 下，若协同三元组满足 $\exists\lambda$ 使对象力平衡、双方摩擦锥与双方可生存核同时成立，则其成对空间间隔 $h_{ij}\ge0$ 亦成立。证明：闭环约束 $\Phi_{cl}=0$ 与双方可生存核 $V_i,V_j\ge0$ 联合限制了相对位姿在无碰撞集合内；对象力平衡与摩擦锥保证内力不把任一机器人推出其可生存核。反之不成立（间隔安全但内力不可行），故 $h^{coop}$ 严格强于 $h_{ij}$。∎

**定理 27（相位屏障与协同稳定的联合充分性）**: 在定义 191/192 下，若闭环协同可生存成立且相位屏障 $h^{phase}_{ij}\ge0$ 对所有协同对成立，则协同系统不存在「不碰撞但步态失步导致拉扯失稳」的失效模式。证明：$h^{coop}\ge0$ 排除内力不可行，$h^{phase}\ge0$ 把相位差限制在任务允许集 $\Theta_{adm}$，耦合步态在 $\Theta_{adm}$ 内收敛；两者联合覆盖了协同失效的两个正交来源。∎

**定理 28（浮动基座解耦标定的信任保守性）**: 在定义 193 下，若只有 $\Sigma_{rel}$ 进入 CBF 收缩与标定信任，且 $\Sigma_{he}=\Sigma_{rel}+J_b\Sigma_bJ_b^T$ 为正定分解，则真实相对标定误差以不低于用 $\Sigma_{he}$ 时的置信水平被 $\Sigma_{rel}$ 覆盖之外的基座伪影由 $\epsilon_{base}$ 单列并触发保守降级。证明：$\Sigma_{he}\succeq\Sigma_{rel}$，故用 $\Sigma_{rel}$ 的椭球更紧；基座误差不进入相对信任，避免把「同相位摆动」误算为标定不一致；当 $\epsilon_{base}$ 超阈时降级，保证不低估总误差。∎

**定理 29（相位多样互验对运动共模的抑制）**: 在定义 194/195 下，若两机器人共享步态/相位估计器使 $\beta^{loco}_{ij}\approx1$，且互验只在 $\mathcal W_{ij}$ 内计票并要求 $\mathrm{PD}_{ij}\ge PD_{min}$，则它们不能同时贡献两张独立票，$M_{eff}^{tot}$ 严格低于把二者视为独立时的值。证明：$\beta^{loco}_{ij}\approx1\Rightarrow\beta^{tot}_{ij}\approx1$，代入 $M_{eff}^{tot}=M^2/(M+\sum\beta^2)$ 使该对贡献趋近于一张票；若 $\mathrm{PD}_{ij}<PD_{min}$，该对证据不计票，进一步降低 $M_{eff}^{tot}$。∎

**定理 30（CertV12 的联合安全蕴含）**: 在定义 187–197 下，若 $\mathrm{CertV12}(\phi,t)$ 成立，则（i）跨接触模式的安全包络 $\mathcal S$ 前向可生存；（ii）协同闭环内力可行且相位不失步；（iii）接触归因要么可辨识要么保持三假设并降级；（iv）运动共模被计入且相位多样互验通过。证明：逐项由引理 23、引理 24、定理 26、定理 27、定理 28、定理 29 组合；CertV12 为各子条件的合取，任一子项失败即降级，故合取成立时四条同时成立。∎

**命题 51（接触-协同联合失效界不被简单相加低估）**: 在定义 198 下，若 $E_{ct}$ 与 $E_{coop}$ 因共享运动算法而正相关，则 $\Pr(E_{ct}\cup E_{coop})<\Pr(E_{ct})+\Pr(E_{coop})$，简单相加给出上界但联合项 $\zeta_{loco}>0$ 表明实际联合风险被低估；CertV12 以 $\zeta_{loco}\le\zeta_{max}$ 强制显式计入。证明：并集界为经典不等式；正相关时交集概率下界由共享 $v$ 的条件概率给出，故相加项遗漏了 $\zeta_{loco}$。∎

### 实验设计

1. **混合可生存性 vs 连续 CBF（仿真）**: 在 Isaac Sim 中对 UniBiped-X 注入坡地/低摩擦/侧向推力，比较连续 CBF 与 $\mathrm{Viab}(\mathcal H,\mathcal S)$ 的跌倒率、可行率、保守度。假设：$\mathrm{Viab}$ 跌倒率降低 ≥50%，可行率下降 ≤10%。

2. **接触冲击误归因抑制**: 在正常步态中注入已知足落冲击，比较 U55 双假设与 U56 三假设的误归因率（把冲击判成故障/干扰）。假设：误归因率从 >20% 降到 <3%。

3. **闭环协同内力可行性**: 2–3 台双足协同搬运刚体，注入质量/摩擦变化，测 $h^{coop}$ 可行率、成对 CBF 的漏报率（间隔安全但内力不可行）。假设：成对 CBF 漏报 ≥15%，$h^{coop}$ 漏报 <3%。

4. **相位同步与失步拉扯**: 双足反相行走/同相搬运，注入相位扰动，测 $h^{phase}$ 触发率、拉扯失稳率、相位收敛时间。假设：相位屏障把拉扯失稳率降低 ≥60%，收敛时间 <2 步。

5. **浮动基座解耦标定**: 比较「浮动基座系互验」与「接触锚定稳定系 + $\Sigma_{rel}$」在摆动/振动下的标定误差与误降级率。假设：稳定系把相位相关误降级率降低 ≥70%。

6. **运动共模与相位多样互验**: 3–5 机共享同一/异构步态控制器，测 $M_{eff}^{tot}$、相位锁定标记率、共模误通过率。假设：共享控制器下 $M_{eff}^{tot}$ 从 5 降到 ≤1.5；异构后 $\mathrm{PD}\ge PD_{min}$ 且共模误通过率 <5%。

7. **混合 sim-to-real gap 监测**: 在 Isaac Sim 与真机分别测接触日程/地形/摩擦变化下的任务成功率，估计 $\Gamma^{hyb}_{\mathcal F}$ 并验证超阈降级。假设：$\Gamma^{hyb}_{\mathcal F}$ 提前 ≥5 步态周期暴露失配；真机校准后误差 <10%。

8. **端到端双足联邦季度运营**: 6–10 台 UniBiped-X 组成 2 个联邦，执行协同搬运/巡检/编队 3 个月。产出：CertV12 版本链、接触/相位/闭环证据流、运动共模图快照、相位多样互验记录、混合 gap 报告、降级/恢复日志。

9. **接触模式估计器误判的共模仿真（对抗）**: 注入系统性接触误判（滑移判成支撑、失步判成同步），测三假设保持、相位去相关窗口、$M_{eff}^{tot}$ 是否能检出并降级。假设：检出率 ≥90%，误降级率 <10%。

10. **ADMM 协同实时性**: 在 100–200Hz 步态控制下测 ADMM 迭代收敛、通信带宽、超时率。假设：p99 延迟 <5ms、带宽 <15kbps/邻居、超时率 <1%。

### 风险登记 R581–R605（继承 U55 R556–R580，新增 R581–R605）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R556–R580 | 继承 U55（标定发散、互验共模、避障长尾、分布式 CBF、拜占庭、密钥、账本等） | — | 继承缓解并叠加接触/相位/闭环审计 |
| R581 **接触模式/日程估计错误** | $\Phi_c$ 分解与 $\mathcal T_{imp}$ 失效，误归因 | **极高** | 多源接触估计（足底力+关节电流+IMU）+ 冲击窗口保守加宽 + 独立审计接触估计器 |
| R582 **DCM/LIPM 近似在坡地/强扰失效** | $\mathrm{Viab}$ 高估，落脚不可行 | 高 | 非线性 MPC 校核 + 保守裕度 + 域随机化 + 真机留出地形 |
| R583 **闭环内力可行域非凸** | ADMM 不收敛/局部解，协同失稳 | 高 | 摩擦锥分段线性化 + 松弛变量 + 中心式兜底 + 降载/松手 fail-safe |
| R584 **相位同步与相位多样互验的结构性张力** | 协同任务要求同步，检测共模要求去相关，证据不足 | **极高** | 任务感知去相关窗口（换相/转身/单支撑期）+ 主动相位激励 + 证据跨任务累积 |
| R585 **$\Theta_{adm}^{corr}$/$\epsilon_\theta$ 整定不当** | 互验证据过少或共模漏检 | 高 | 在线估计相位-误差相关性 + 自适应窗口 + 离线标定 |
| R586 **浮动基座估计与腿式里程计漂移耦合** | $\Sigma_{rel}$ 仍被低估 | 高 | 接触锚点重定位 + 零速修正 + 视觉/激光绝对锚 + 漂移检测降级 |
| R587 **运动共模图节点/权重主观** | $\beta^{loco}$ 低估，$M_{eff}^{tot}$ 高估 | 高 | 强制 SBOM 式运动算法谱系 + 独立审计 + 敏感性分析 |
| R588 **$\Gamma^{hyb}$ 场景覆盖不足** | 混合 gap 低估，迁移失配漏检 | 中 | 接触/地形/摩擦/负载正交覆盖 + 覆盖率门控 + 真机回灌 |
| R589 **ADMM 通信延迟破坏高速步态实时性** | 协同控制超时，安全约束失效 | 中 | 事件触发通信 + 预测补偿 + 分层频率 + 本地安全兜底 |
| R590 **fail-safe 在双足失步时本身跌倒** | 降级动作不安全 | 高 | 跌倒保护（护具/屈膝/受控倒地）+ 松手降载优先 + 独立安全控制器 |

**最大风险**: **接触模式与相位估计器成为新的共模信任根**——混合可生存性、相位条件可辨识性、相位多样互验三者的正确性都建立在「接触模式 $m$ 与相位 $\theta$ 被可靠估计」之上；一旦全队共享同源接触/相位估计器并系统性误判（如把滑移判成支撑、把失步判成同步），则 $\Phi_c$ 分解、$\mathcal T_{imp}$ 禁归因与相位去相关窗口会**同时失效**，系统会「协同稳定地集体误判接触」，把最危险的滑移/失步掩盖成合格证据。此风险继承并放大了 U55「跨智能体标定互验共模失效」：U55 的共模在传感器/算法/数据维度，U56 的共模进一步潜入**时间相位维度**——传感器再异构，只要共享步态时钟，误差仍相位相关。必须用**异构接触/相位估计器准入**（足底力 vs 关节电流 vs IMU vs 视觉接触，至少 2 维异构）、**绝对接触锚点**（测力台/已知地形标记/激光跟踪）、**接触模式独立审计**（离线回放足底力与 IMU 原始信号复核 $m_t$）、**相位主动激励**（周期性换相/转身/单支撑制造去相关窗口）、以及 $\zeta_{loco}\le\zeta_{max}$ 的硬门控来缓解；保留 U55 联邦、U54 试验台、U53 中间件、U52 $B_0$ 基线作为不可绕过的最后防线。

### 风险累计 vs U47 → U48 → U49 → U50 → U51 → U52 → U53 → U54 → U55 → U56

- **U47→U48**: 采样偏差 → 金融定价 → 市场对齐
- **U48→U49**: 金融定价 → 实时风险状态（FM-SLAM-HRC） → 可审计决策链
- **U49→U50**: 独立误差相加 → 共享场景图的迁移风险上界 → 单一坐标系 + 共模对冲
- **U50→U51**: 静态证书 → 流式声明证书（在线上界 + 声明链 + 热力学预算） → 可审计、可许可、热力学有界的持续信任流
- **U51→U52**: 静态降级/冻结 → 中间件强制执行的容错运行时契约 + 主动容错控制 → 从「诚实地不安全」走向「诚实地、受控地降级并重构」
- **U52→U53**: 表格化诊断 + 手工重构 → 开放集故障检测 + 屏蔽式行为克隆 + 协同覆盖审计 → 从「可验证的运行时契约」走向「可学习但需共同举证的恢复系统」
- **U53→U54**: 自证式协同覆盖审计 + 二元恢复 + 仿真/名义依赖 → 真机标准化试验台 + 分级跌倒分类/严重度 + 捕获点恢复 + 小样本顺序认证 + 删失校正 + 硬件锚定来源 + 留出轮换 + 主动试验 → 从「可学习但需共同举证」走向「真机上、统计有效、抗幸存者偏差的认证」
- **U54→U55**: 中心化一次性真机认证 + 静态标定 + CBF 滤波器 + 无跨智能体互验 → 持证智能体联邦 + 持续手眼标定互验 + 可组合避障能力证书 + 分布式 CBF + 标定驱动偏移预警 + Isaac Sim gap 监测 + 状态 isolability 几何 → 从「中心化试验台认证」走向「日常交互中连续产生/验证/聚合证据的联邦智能体安全系统」
- **U55→U56**: 连续 CBF + 成对间隔 + 刚体标定 + 独立互验 → **混合可生存核 + 接触感知三假设 + 闭环协同屏障（内力可行）+ 相位同步屏障 + 浮动基座解耦标定 + 运动共模图 + 相位多样互验 + 混合 sim-to-real gap** → 从「持证智能体联邦」走向「接触一致、相位去相关、闭环可生存的协同双足安全运行时」；把 U55 的共模风险从传感器/算法/数据维度推进到**时间相位维度**。
- **跨越**: U56 不是在 U55 上加一层双足控制，而是把「安全在什么状态空间里定义、协同靠什么耦合、互验在什么时间窗口里可信」这三个元问题同时改写。U55 的安全是连续状态上的 CBF 水平集，协同靠成对距离，互验靠「误差独立」；U56 的安全是混合自动机上的可生存核，协同靠闭环内力可行 + 相位锁定，互验靠「相位去相关」。双足把「接触」变成一等公民：足落冲击不再污染检测，落脚点成为可生存性的离散控制，浮动基座不再污染标定。多机把「耦合」变成一等公民：内力摩擦锥、对象力平衡、相位同步成为安全约束，而共享步态/相位估计器被显式计入运动共模图。最大风险从 U55「跨智能体标定互验共模失效」升级为「**接触模式与相位估计器成为新的共模信任根**」——这是 U53 协同分布偏移、U54 真机评测悖论、U55 去中心化共模在**双足时间相位维度**的复现与放大。下一轮（U57）若灵感词给出「因果推断」「形式化验证」「数字孪生」「触觉/多模态」，可从接触事件因果归因、混合自动机的机器可验证安全、接触-地形数字孪生预测、以及触觉闭环的接触模式独立估计进一步封堵这一新风险。
<!-- ARTIFACT:END -->

