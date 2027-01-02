# 玄 · 

> 本文件由 xuen 维护：「想法区","产物区」跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 第 6 轮（灵感词：多传感器融合 / 传感器标定 / 状态估计）

> 检索日期：2027-01-02。本轮定位为**总第 6 轮**，C 编号续 **C83–C85**，框架名 **ROOT-IVAS：证据根证书安全栈**（共因独立证书 CIC / 标定可观测有界偏差证书 CBC / 独立见证一致证书 IWC）。叠加 C1–C82（COOP-IVAS C80–C82 协作三证书 + CARE-IVAS C77–C79 自我三证书 + CERT-IVAS C1–C76 世界三证书）。Δ_floor ≥ 0、100 Hz / 15 ms、LACAI/RLSC/VALC、C65–C82 全部原样保留；C83/C84 成为 C80 Cert_M、C81 pre_i、C82 责任受理的证据前置；C85 把 C82 的「机器数配额」升级为「独立证据类配额」，并给跨机重叠与相对位姿对齐加独立锚定 + 最坏相关区间一致门；C77 Cert_E 约束标定激发、独立锚点搜索与保守退让的能量开销。元规则仍为「不能证明 X，就按 ¬X 处理」。

## 0. 一句话判断

第 5 轮把最大风险明确留在 **C80 跨机系统性误关联**：双视图互校与最弱链 min/max 都默认「两个视图 / 两台机器的误差来自独立随机源」，但同方向 IMU 漂移、同源外参标定流程、同权重模型、同批硬件会让它们**共因失效**——此时 min/max 仍给出高置信，多机却对同一个错误世界达成「一致」，这正是「幽灵自由」碰撞的上游。本轮不再给世界多叠一层状态证书，而是给**证书所依赖的证据根**发三张前置证书：C83 用共因依赖图 + 保守默认边 + FDR 受控残差相关检验认证证据独立性（不能证明独立 → 折叠为最强单类，禁止宣称双视图 / 多机互证）；C84 用集员可行参数集 FPS + 可观测性 Gramian + 残差漂移 CUSUM 给标定与系统偏差发证书（不能证明偏差有界且可观测 → 按先验域膨胀并撤销锚点资格，禁止零均值平均）；C85 用物理独立锚点 + 新息门 + 最坏相关区间交 + 独立类配额给共享状态与责任发一致性证书（不能证明独立见证一致 → 重叠区未知占据、责任不受理）。三者复用元规则「不能证明 X，就按 ¬X 处理」与工程模板「大模型异步、小模型在线、校准门控、失效回退」。

## 1.1 直觉与动机：一致 ≠ 正确，相关证据不是独立见证

第 5 轮从「自我证书」推进到「协作证书」，却留下三个从未被证书化的统计学前提，恰好对应本轮三个灵感词：

1. **多传感器融合默认条件独立（对应「多传感器融合」）**：C80 的「双视图（度量图 vs 语义图）互校」和 C82 的「多机声明配额」在数学上都依赖一个未写出的前提——各证据的误差在给定真值后条件独立。但 UniBot 系统中更常见的是**共因失效**：两台机器用同一批 IMU（同方向零偏温漂）、同一套外参标定流程（同一安装误差）、同一份 VLA / 回环检测权重（同一训练语料偏差）、同一条地面（同向轮滑）、同一个通信 / 时钟基准。两个「独立视图」若共享上游原因，就只是同一个证人的两次复述。有效信息量不是传感器个数，而是**祖先不相交的独立源个数**。融合的洞察：误差 = 公共原因载荷 + 私有系统偏差 + 私有噪声；建共因依赖图、求独立类与有效独立源数 $n_{eff}$；不能证明 $n_{eff}\ge 2$ 就把多源折叠为最强单类，不再宣称「多视图一致」。真正的新结构：证书第一次从「世界状态」上升到**证据之间的依赖关系**——不是问「世界是什么」，而是问「谁有资格为世界作证」。新增防线：残差相关检验不止做阈值判决，还在全部两两检验上做 **FDR（错误发现率）受控**——成千上万对检验里漏检一个共因的代价是碰撞，宁可多连边（保守折叠）也不让假阴性混进独立类。

2. **传感器标定默认偏差是零均值可平均（对应「传感器标定」）**：现有 C80 min/max、C77 电量计与各类 ECE 门把标定误差当作零均值随机噪声，认为多测几次、多机平均就会收敛。但系统偏差是**常量且相关**的：重复观测只会缩小随机噪声，永远不会缩小一个恒定的外参偏移、IMU 零偏、轮径误差或时间同步偏移。更关键的是可观测性：直线匀速走廊里速度与 IMU 零偏不可分，低激励轨迹下可行参数集很宽——此时「残差很小」并不代表「偏差很小」，只是数据没有激励出该方向。标定的洞察：用**集员可行参数集（FPS）**刻画所有与有界残差相容的参数，用可观测性 Gramian / Fisher 信息判别是否被充分激励，用 FPS 直径给出系统偏差的保守上界并显式传播到下游；不能证明可观测且 FPS 紧 → 偏差按先验域膨胀、撤销该通道的锚点资格、禁止把它当零均值，而不是继续开环或跨机平均。与 C80 同构：回环闭合 = 地图证据重置，**可观测激发成功 = 标定证据刷新（AoI_cal 归零）**；与 C77 同构：激发轨迹本身要花能量，必须过 Cert_E 预算门。

3. **状态估计的多机一致性默认「机器数 = 独立见证数」（对应「状态估计」）**：C82 的配额共识要求 $\ge q$ 台机器声明，但没有排除这些机器共享同一模型、固件、传感器批次或标定流程。$N$ 台同构机器可以对同一错误估计达成 $N$ 票「一致」，**相关多数劫持共识**——这不是多数表决能防御的，因为票数不是信息量。跨机对齐也一样：两台机器若都用共享 IMU 模型做死推，互相对齐残差小只证明它们漂向同一方向。状态估计的洞察：把机器映射到**独立证据类**，配额只数类不数机器；跨机锚点必须是物理上祖先不相交的参考（不同几何 / 不同基线 / 不同传感体制 / 外部基础设施 / 人工确认）；每路见证先过**新息门**（$\chi^2$ 检验剔除离群源），再用**最坏相关区间交**检验——不依赖独立性假设也保守；不能证明独立锚定就把重叠区判未知（不发生幽灵自由）。这是把 C82 从「数量共识」升级为「独立性共识」，把跨机状态估计从「残差小 = 对」升级为「区间相容 + 独立见证 = 可证」。

统一主题：第 3 轮给世界发证书，第 4 轮给自我发证书，第 5 轮给协作发证书，第 6 轮给**证据根**发证书（独立 / 偏差有界 / 独立见证一致）——证书栈从「世界—自我—协作」下沉到三者共同依赖的统计前提。元规则不变：「不能证明 X，就按 ¬X 处理」：不能证明独立 → 折叠最强单类；不能证明偏差有界且可观测 → 按先验域膨胀并撤销锚点资格；不能证明独立配额 / 独立锚定 / 区间一致 → 重叠未知、责任不受理、共享断言撤销。工程模板仍为「大模型异步、小模型在线、校准门控、失效回退」：共因图与 FDR 相关检验、FPS 与可观测性审计、独立锚点库与配额审计在离线或慢回路；在线只查独立类表、偏差上界与证书标志 $O(1)$。三层正交互锁：C84 的系统偏差上界 $\bar\beta_\theta$ 是 C83 判定公共原因是否已有界、以及 C80 min/max 保守修正的输入；C83 的独立类划分是 C85 独立类配额与独立锚定的计量单位；C85 为 C80 跨机重叠与 C82 责任受理提供独立性门；C77 Cert_E 限制激发标定、独立锚点搜索与保守退让的能量开销，C74 TOI 约束激发轨迹本身。一条铁律贯穿三轮：**独立性只用于置信提升与责任配额，从不放宽任何硬安全界**——即便 Cert_I 成立，min/max 仍在膨胀区间上取值。快回路预算不动：C83 图与相关检验慢回路 / 离线、C84 FPS / 可观测性慢回路 / 事件触发、C85 见证集与区间交慢回路 / 事件触发；快回路仅查表 $O(1)$，15 ms 包络与 Δ_floor ≥ 0 构造保持。

## 1.2 C83–C85 核心创新点（叠加 C1–C82）

- **C83 共因独立证书 (Common-Cause Independence Certificate, CIC)**：
  - 误差分解与共因图：每源误差 $e_i=x+\sum_{a\in Anc(i)}L_{ia}\delta_a+b_i^{own}+n_i$（$n_i$ 有界私有噪声）；公共原因覆盖传感硬件批次、固件、标定流程 / 标定员、算法与模型权重、训练数据、地面 / 环境瞬态、时间与通信基准。建共享原因图 $G_c$；**保守默认边**：同型号传感器、同批次、同固件、同标定流程、同权重模型、同网络 / 时钟基准、同类地面默认连边；在线残差相关超阈补边，且全部两两检验经 **Benjamini–Hochberg FDR 受控**（水平 $\alpha_{fdr}$）后才连边，防止海量检验的假阴性漏网；**边只增不减**，删除须离线审计（防振荡、防篡改切换 $n_{eff}$）。
  - 独立类与有效独立源数：独立类 $\mathcal C_k$ 为 $G_c$ 的连通分量；对声明源集 $S$，$n_{eff}(S)=|\{k:\mathcal C_k\cap S\ne\varnothing\}|$（连通分量只会合并、不会拆出假独立，是 $n_{eff}$ 的保守下界）。
  - 证书：$\mathrm{Cert}_I(S)\iff n_{eff}(S)\ge2\ \wedge\ \forall a\in\cup Anc:\Delta_a\le\bar\Delta_a\ \wedge\ \forall i\in S:\beta_i\le\bar\beta_i\ \wedge\ |\hat\rho_{res}(S)|\le\bar\rho$。任一不成立 → 折叠：$\mathrm{conf}(S)=\max_k \mathrm{conf}(\mathcal C_k\cap S)$，不是乘积、不做置信提升，禁止宣称「双视图 / 多机互证」。
  - 含偏认证界：$c_{free}^{cert}=\max(0,\min_{i\in S}(c_{free}^i-\Lambda_i b_i^{sys}))$，$u_{occ}^{cert}=\min(1,\max_{i\in S}(u_{occ}^i+\Lambda_i b_i^{sys}))$；min/max 在膨胀区间上保号，最坏只更保守（未知 / 减速），不会产生幽灵自由。
  - 与 C80/C82 互锁：C80 的「双视图互证」与 C82 的多机声明必须附 $\mathrm{Cert}_I$；仅折叠单类时保留单源保守界，不提升跨机置信。

- **C84 标定可观测-有界偏差证书 (Calibration Observability & Bounded-Bias Certificate, CBC)**：
  - 集员可行参数集：对通道 $c$ 的标定参数 $\theta$（相机-激光雷达外参、IMU 零偏 / 尺度、时间同步偏移、轮径 / 轮距、力 / 触觉零点、通信延迟等），窗口 $W$ 内满足有界残差 $\mathcal F_\theta=\{\theta': |r_t(\theta')|\le\varepsilon_t,\ \forall t\in W\}\cap\Theta_c^{prior}$；$\mathcal F_\theta=\varnothing$ 直接判通道故障（转故障诊断，不算标定问题）；在线用可验证外包络 $\hat{\mathcal F}_\theta\supseteq\mathcal F_\theta$（区间 / zonotope / 多椭球）+ 包含性自检，自检失败退回先验域。
  - 可观测与漂移门：可观测性 Gramian $G_W=\sum_{t\in W}J_t^\top W_tJ_t$，要求 $\lambda_{min}(G_W)\ge\lambda_{cal}$（同时保证满秩与充分激励）；强非线性工况用区间雅可比 / 多线性化点取并集（保守）；FPS 外包络直径 $\mathrm{diam}(\hat{\mathcal F}_\theta)\le\bar\delta$；残差漂移 CUSUM $g_t\le h_{cal}$；证据年龄 $\mathrm{AoI}_{cal}\le A^{cal}_{hard}$；当前工况（温度 / 负载 / 速度 / 地面）在标定包络内。
  - 偏差上界与集值传播：$\bar\beta_\theta=\tfrac12\mathrm{diam}(\hat{\mathcal F}_\theta)$ 逐坐标取 sup；下游按 $h(x,\theta^*)\in h(x,\hat{\mathcal F}_\theta)\oplus B(0,\varepsilon)$ 传播；恒定系统偏差绝不按零均值平均掉。
  - $\neg\mathrm{Cert}_K$：改用先验域 $\mathcal F_\theta^{prior}$ 与 $\bar\beta_\theta^{prior}$ 膨胀不确定度、撤销该通道的锚点资格、降速 / 收窄走廊 / 限力，并可请求安全激发标定（受 C74 TOI 与 C77 Cert_E 预算约束，激励时长 $\le T_{excite}$，通过后 AoI_cal 归零）；仍不能证则保持先验保守，不阻断基本运行。

- **C85 独立见证一致证书 (Independent Witness Consistency Certificate, IWC)**：
  - 独立锚点：跨机锚点观测的祖先集跨机器两两不相交（不同传感体制 / 几何 / 基线 / 外部基础设施 / 人工确认），$n_{eff}\ge2$，锚点几何可观测（条件数 $\kappa_{anchor}\le\bar\kappa$、基线 / 视角多样性达标），且各机 $\mathrm{Cert}_K$ 通过；共享 IMU / 里程计 / 同侧同传感器 / 同标定流程的观测不算独立锚。
  - 新息门 + 最坏相关区间交：每路见证先过新息门 $\nu_i^\top S_i^{-1}\nu_i\le\chi^2_{d,1-\alpha}$（离群源剔除，防单源毒化交集）；幸存源各给含系统偏差界的可行区间 $[l_i,u_i]$；truth $\in\bigcap_i[l_i,u_i]$；兼容时取自由下界 $L=\max_i l_i$、占据上界 $U_{occ}=\min_i u_{occ,i}$，**不依赖独立性假设也保守**；交集为空视为证据模型不一致，判未知而非自由；只有 $\mathrm{Cert}_I$ 成立才允许进一步做独立类置信合并。
  - 独立类配额：$K_{ind}(\tau,\Omega)=|\{k:\exists r\in\mathcal C_k,\ \mathrm{res}_r\wedge\mathrm{Cert}_M(\Omega)\wedge\mathrm{Cert}_E(r)\wedge\mathrm{Cert}_K(r)\}|$；$\mathrm{Accepted}_{ind}\iff K_{ind}\ge q_{ind}\ \vee\ (\text{单类高置信}\wedge\text{独立外部锚点 / 人工确认})$；同类的 $N$ 台机器只计 1 票。
  - 与 C80/C82 互锁：跨机重叠区 $\Omega_{ij}$ 必须通过独立锚定证书 $\mathrm{Cert}_N$；仅同类证据支持的跨机重叠标记未知占据（禁止幽灵自由）；C82 的配额改为独立类配额 $q_{ind}$，冲突保守化与责任握手 Handover 复用 C82；$\neg\mathrm{Accepted}_{ind}\Rightarrow$ 涉机保守 / 不受理（¬责任）。

## 1.3 形式化定义

### 1.3.1 C83 共因独立证书

设证据源集 $E$，公共原因集 $A$，源 $i$ 的祖先集 $Anc(i)\subseteq A$ 与误差模型
$$e_i=x+\sum_{a\in Anc(i)}L_{ia}\delta_a+b_i^{own}+n_i,\qquad |\delta_a|\le\Delta_a,\quad |b_i^{own}|\le\beta_i,\quad |n_i|\le\nu_i$$
其中 $n_i$ 为私有有界噪声（零均值假设仅用于统计合并，不用于硬安全界）。共享原因图 $G_c=(E,E_{shared})$：
$$(i,j)\in E_{shared}\iff \bigl(Anc(i)\cap Anc(j)\ne\varnothing\bigr)\ \vee\ \bar\rho_{ij}^{prior}=1\ \vee\ \bigl(|\hat\rho_{ij}|>\bar\rho\ \text{且该检验过 FDR 门}\bigr)$$
$\bar\rho_{ij}^{prior}=1$ 当且仅当同型号硬件 / 同批次 / 同固件 / 同标定流程 / 同权重模型 / 同训练数据 / 同时钟或网络基准 / 同类地面。独立类 $\mathcal C_1,\ldots,\mathcal C_K$ 为 $G_c$ 的连通分量。对源集 $S\subseteq E$：
$$n_{eff}(S)=\bigl|\{k:\mathcal C_k\cap S\ne\varnothing\}\bigr|$$
$$\mathrm{Cert}_I(S)\iff n_{eff}(S)\ge2\ \wedge\ \bigl(\forall a\in\textstyle\bigcup_{i\in S} Anc(i):\Delta_a\le\bar\Delta_a\bigr)\ \wedge\ \bigl(\forall i\in S:\beta_i\le\bar\beta_i\bigr)\ \wedge\ |\hat\rho_{res}(S)|\le\bar\rho$$
若 $\neg\mathrm{Cert}_I(S)$，折叠规则为 $\mathrm{conf}(S)=\max_k \mathrm{conf}(\mathcal C_k\cap S)$（不是乘积、不提高置信）。含系统偏差的认证界（$\Lambda_i$ 为偏差到置信度的 Lipschitz 映射系数，$b_i^{sys}\le\beta_i$）：
$$c_{free}^{cert}(\Omega)=\max\Bigl(0,\ \min_{i\in S}\bigl(c_{free}^i(\Omega)-\Lambda_i b_i^{sys}(\Omega)\bigr)\Bigr),\qquad u_{occ}^{cert}(\Omega)=\min\Bigl(1,\ \max_{i\in S}\bigl(u_{occ}^i(\Omega)+\Lambda_i b_i^{sys}(\Omega)\bigr)\Bigr)$$
$\neg\mathrm{Cert}_I(S)$ 时禁止用多源一致性提高置信，只允许声称单源保守界。注意：硬安全界始终使用最坏膨胀，**独立性只用于置信提升与责任配额**；即便 $\mathrm{Cert}_I$ 成立，也不放宽任何安全边界。

### 1.3.2 C84 标定可观测-有界偏差证书

标定参数 $\theta\in\Theta_c\subset\mathbb R^d$，窗口 $W$ 内有界残差 $|r_t(\theta)|\le\varepsilon_t$：
$$\mathcal F_\theta=\{\theta'\in\Theta_c:\ |r_t(\theta')|\le\varepsilon_t,\ \forall t\in W\}\cap\Theta_c^{prior},\qquad \mathcal F_\theta\subseteq\hat{\mathcal F}_\theta,\qquad G_W=\sum_{t\in W}J_t^{\top}W_tJ_t$$
$$\mathrm{Cert}_K\iff \lambda_{min}(G_W)\ge\lambda_{cal}\ \wedge\ \mathrm{diam}(\hat{\mathcal F}_\theta)\le\bar\delta\ \wedge\ g_{CUSUM}\le h_{cal}\ \wedge\ \mathrm{AoI}_{cal}\le A^{cal}_{hard}\ \wedge\ \mathrm{Domain}(\theta)\ \wedge\ \mathrm{EnclosureOK}$$
系统偏差界与集值传播：
$$\bar\beta_\theta=\tfrac12\mathrm{diam}(\hat{\mathcal F}_\theta)=\sup_{\theta',\theta''\in\hat{\mathcal F}_\theta}\tfrac12\|\theta'-\theta''\|_\infty,\qquad h(x,\theta^*)\in h(x,\hat{\mathcal F}_\theta)\oplus B(0,\varepsilon)$$
$\mathcal F_\theta=\varnothing\Rightarrow$ 判通道故障并转故障诊断；$\neg\mathrm{Cert}_K\Rightarrow$ 使用先验域 $\mathcal F_\theta^{prior}$ 与 $\bar\beta_\theta^{prior}$ 膨胀不确定度、撤销锚点资格、降速 / 收窄走廊 / 限力；禁止零均值假设；安全激发标定需满足 C74 TOI 与 C77 Cert_E 预算，且时长 $\le T_{excite}$，通过后 $\mathrm{AoI}_{cal}\leftarrow 0$。

### 1.3.3 C85 独立见证一致证书

跨机重叠 / 锚点声明：每路见证先过新息门 $\nu_i^\top S_i^{-1}\nu_i\le\chi^2_{d,1-\alpha}$；幸存源 $i$ 给含偏可行区间 $[l_i,u_i]$（自由距离 / 占据概率 / 有符号距离）：
$$I=\bigcap_{i\in S}[l_i,u_i],\qquad \mathrm{Compat}(I)\iff I\ne\varnothing,\qquad L=\max_i l_i,\quad U_{occ}=\min_i u_{occ,i}$$
自由认证：$\mathrm{Cert}_{free}(\Omega)\iff \mathrm{Compat}(I)\wedge L\ge\gamma_{free}$；若 $\neg\mathrm{Compat}(I)$ 或 $L<\gamma_{free}$ 则判未知（保守绕行 / 减速），绝不判自由。独立锚定证书（跨机重叠 $\Omega_{ij}$）：
$$\mathrm{Cert}_N(\Omega_{ij})\iff \bigl(\forall r\ne r'\in S:\ Anc(r)\cap Anc(r')=\varnothing\bigr)\ \wedge\ n_{eff}(S)\ge2\ \wedge\ \kappa_{anchor}\le\bar\kappa\ \wedge\ \mathrm{Diversity}\ \wedge\ \bigwedge_{r\in S}\mathrm{Cert}_K(r)\ \wedge\ \mathrm{Compat}(I)$$
$$K_{ind}(\tau,\Omega)=\left|\left\{k:\exists r\in\mathcal C_k,\ \mathrm{res}_r(\tau,\Omega)\wedge\mathrm{Cert}_M(\Omega)\wedge\mathrm{Cert}_E(r)\wedge\mathrm{Cert}_K(r)\right\}\right|$$
$$\mathrm{Accepted}_{ind}(\tau,\Omega)\iff K_{ind}(\tau,\Omega)\ge q_{ind}\ \vee\ \bigl(\exists\text{单类高置信}\wedge\text{独立外部锚点 / 人工确认}\bigr)$$
仅同类证据支持或 $\neg\mathrm{Cert}_N$ 的跨机重叠区 $\Omega_{ij}$ 标记未知占据（$\neg\mathrm{Cert}_M$，禁止幽灵自由）；$\neg\mathrm{Accepted}_{ind}\Rightarrow$ 涉机保守 / 不受理（¬责任），冲突与 Handover 复用 C82。

### 1.3.4 继承核（不变式）

Δ_floor、胶囊校验、ρ_total、I_hard、UNKNOWN 兜底、LACAI/RLSC/VALC、C65–C82 全部不变；C77 Cert_E 成为 C84 激发标定与 C85 独立锚点搜索 / 保守退让的准入前置，C80 Cert_M 成为 C81 pre_i 与 C82 责任覆盖前置；C83/C84 成为 C80 Cert_M 与 C82 受理的证据前置；引理 3–14、18–20、命题 5–7、定理 5–6 前提全部保持，本轮追加引理 21–23、命题 8 与定理 7。

## 2. 复杂度与部署速览（增量）

共因连通分量 $O(|E|+|E_{shared}|)$ 慢回路 / 离线，FDR 残差相关检验 $O(|S|^2\cdot T_W+|S|^2\log|S|)$ 慢回路；FPS 外包络每通道 $O(d^3+|W|d^2)$ 慢回路 / 事件触发；新息门 + 区间交 $O(|S_{anchor}|d^3)$、独立类配额 $O(N\cdot K)$ 慢回路 / 事件触发；快回路仅查预计算表（独立类、偏差上界、锚点资格、配额表）$O(1)$/tick，15 ms 包络与 Δ_floor ≥ 0 构造保持；C83–C85 全部慢回路或事件触发，不干扰 C76/C77/C80–C82 快拍。

## 3. 符号表（第 6 轮新增）

| 符号 | 定义 | 取值范围 |
|---|---|---|
| $E$, $A$, $Anc(i)$ | 证据源集 / 公共原因集 / 源祖先集 | 集合 |
| $G_c$, $\mathcal C_k$, $K$ | 共因图 / 独立类（连通分量） / 类数 | 图 / 集合 / N |
| $n_{eff}(S)$ | 源集 $S$ 的有效独立源数 | N |
| $\delta_a,\Delta_a$ | 公共原因偏差 / 其上界 | R |
| $b_i^{own},\beta_i,\Lambda_i$ | 源私有系统偏差 / 上界 / 置信 Lipschitz 系数 | R / R≥0 |
| $\hat\rho_{ij},\bar\rho,\alpha_{fdr}$ | 残差相关估计 / 相关阈值 / FDR 水平 | [-1,1] / [0,1] / (0,1) |
| $\mathrm{Cert}_I(S)$ | 共因独立证书 | {0,1} |
| $\theta_c,\mathcal F_\theta,\hat{\mathcal F}_\theta$ | 标定参数 / 集员可行参数集 / 外包络 | R^d / 集合 |
| $G_W,\lambda_{cal}$ | 可观测性 Gramian / 可观测阈值 | 矩阵 / R≥0 |
| $g_{CUSUM},h_{cal}$ | 残差漂移统计量 / 漂移阈值 | R≥0 |
| $\mathrm{AoI}_{cal},A^{cal}_{hard}$ | 标定证据年龄 / 硬陈旧阈值 | R≥0 |
| $\mathrm{Cert}_K$, $\bar\beta_\theta$ | 标定有界偏差证书 / 系统偏差上界 | {0,1} / R≥0 |
| $\nu_i,\chi^2_{d,1-\alpha}$ | 私有噪声界 / 新息门阈值 | R≥0 |
| $\kappa_{anchor},\bar\kappa$ | 锚点几何条件数 / 上限 | R≥0 |
| $\mathrm{Cert}_N$ | 独立锚定证书 | {0,1} |
| $[l_i,u_i]$, $I$, $L$, $U_{occ}$ | 含偏可行区间 / 区间交 / 自由下界 / 占据上界 | 区间 / R |
| $K_{ind}$, $\mathrm{Accepted}_{ind}$, $q_{ind}$ | 独立类配额计数 / 独立类责任受理 / 独立类配额 | N / {0,1} / N |
| $T_{excite}$ | 标定激发时长上界 | R≥0 |
| ROOT-IVAS / C83–C85 | 证据根证书安全栈 / 三新机制 | 框架 / 机制 |

## 4. 正确性论证（骨架）

**引理 21（共因独立证书的保守性）**：设每源误差满足上述分解且共享原因偏差有界 $|\delta_a|\le\Delta_a$、私有偏差 $|b_i^{own}|\le\beta_i$。(a) 若 $\mathrm{Cert}_I(S)$ 成立，则 $n_{eff}(S)\ge2$ 且祖先不相交类至少两个，多源置信合并有独立证据支撑；(b) 若 $\neg\mathrm{Cert}_I(S)$，按 $\mathrm{conf}(S)=\max_k\mathrm{conf}(\mathcal C_k\cap S)$ 折叠，不产生超过最强单类的置信提升；(c) 无论 $\mathrm{Cert}_I$ 是否成立，认证界 $c_{free}^{cert}\le\min_i(c_{free}^i-\Lambda_i b_i^{sys})$、$u_{occ}^{cert}\ge\max_i(u_{occ}^i+\Lambda_i b_i^{sys})$ 始终是最坏膨胀后的保守界，min/max 保号，故 C83 只能降低自由置信 / 提高占据不确定度，不会单独制造幽灵自由。∎

**引理 22（标定有界偏差证书可靠性）**：设真实参数 $\theta^*\in\mathcal F_\theta\subseteq\hat{\mathcal F}_\theta$，残差包络有效（无未建模故障，否则 CUSUM / 非空检查失败），且 $\mathrm{Cert}_K$ 成立。则 $\lambda_{min}(G_W)\ge\lambda_{cal}$ 保证全方向充分激励与局部满秩（无不可观测零空间），$\mathrm{diam}(\hat{\mathcal F}_\theta)\le\bar\delta$ 给出 $\|\theta^*-\bar\theta\|\le\bar\beta_\theta$，下游集值传播 $h(x,\hat{\mathcal F}_\theta)\oplus B(0,\varepsilon)$ 覆盖真值；$\neg\mathrm{Cert}_K$ 时用先验域膨胀且撤销锚点资格，禁止零均值平均，故系统偏差不会被错误缩小；先验域仍覆盖 $\theta^*$ 时最坏只更保守。∎

**引理 23（独立见证一致禁幽灵自由与禁相关多数劫持）**：(a) 若 $\neg\mathrm{Cert}_N(\Omega_{ij})$ 或区间交不一致，$\Omega_{ij}$ 标记未知占据（$\neg\mathrm{Cert}_M$），故跨机融合不会把不一致或同源地图判为自由；(b) 若 $\mathrm{Cert}_N$ 且 $I\ne\varnothing$，每源区间含真值（由 $\mathrm{Cert}_K$ 偏差界保证），故 truth $\ge L=\max_i l_i$，自由认证仅当 $L\ge\gamma_{free}$，从而不会产生「两机都判自由而实际被占据」；(c) 独立类配额只数类，同一 $\mathcal C_k$ 的 $N$ 台机器只计 1 票，故相关多数无法凑满 $q_{ind}\ge2$ 而劫持受理；冲突按 C82 保守退让、握手期间双方保守，同一 $\Omega$ 至多一台机器持有效接管责任；$\neg\mathrm{Accepted}_{ind}\Rightarrow$ 涉机保守（¬责任）。∎

**命题 8（能量有界的标定激发与无死锁）**：C84 的激发标定与 C85 的独立锚点搜索均以 C77 $\mathrm{Cert}_E$ 为前置，并受 C74 TOI 与时长 $T_{excite}$ 约束：能量 / 时间预算不足 → 不激发、保持先验域保守（安全降级）；预算足够 → 在 $T_{excite}$ 内刷新 FPS 或锚点资格（AoI_cal 归零）。独立类配额不足（$K_{ind}<q_{ind}$ 且无独立外部锚点）→ 责任不受理、涉机保守，但保留重新共识通道；因此不存在必须靠冒险激发或无限等待才能维持安全的极限环，效率可降而安全性不降。∎

**定理 7（ROOT-IVAS 证据根三联的端到端安全）**：在继承核（引理 3–14、18–20，命题 5–7，定理 5–6）+ 引理 21–23 + 命题 8 下：任意单点失效——共享原因未建模但落入保守默认边 / 残差相关检验（C83 折叠单源）、标定不可观测或系统偏差漂移（C84 膨胀 + 撤销锚点）、同源多数或同源锚点（C85 判未知 / 类配额拒绝）、能量不足（C77 拒绝激发）——均落入 {前轮等价行为, 更保守行为}；协作层幽灵自由碰撞被压缩到「未建模共因未被默认边与 FDR 残差检验捕获 ∧ C84 外包络失效 ∧ 独立锚点误判 ∧ 区间交误判」同时发生这一剩余情形；15 ms、Δ_floor ≥ 0、UNKNOWN 兜底在所有条件下构造保持。∎

**已知失效模式（非上述论证覆盖）**：
21. **未建模共因（C83 principal risk）**：两源共享一个既不在默认边列表、残差相关也低于阈值且通过 FDR 门的潜在原因（如罕见同向环境扰动 / 部署后同源模型偏差漂移），使 $n_{eff}$ 虚假 ≥ 2。缓解：保守默认边 + FDR 受控相关检验 + 边只增不减 + 定期红队注入新共因；残余：罕见潜在共因仍可能骗过全部检验。
22. **FPS 外包络欠近似**：真实可行集非凸或外包络包含性检查失败。缓解：区间 / zonotope / 多椭球可验证外包络 + 包含性自检 + 失败退回先验域；残余：强非线性航迹下包络过松导致效率下降，仍保守。
23. **可观测性线性化失效**：Gramian 在错误线性化点满秩，但非线性可行集仍宽。缓解：区间雅可比 / 多线性化点取并 + FPS 直径与残差包络交叉校验；残余：强非线性区间可能误判可观测。
24. **独立类配额挤饿**：可用独立类少于 $q_{ind}$ 导致责任长期不受理。缓解：$q_{ind}$ 只对合格独立类自适应 + 单类高置信 + 独立外部锚点 / 人工确认直通；残余：效率下降而非安全下降。
25. **标定激发自身扰动**：安全激发轨迹带来额外运动风险 / 能量消耗。缓解：C74 TOI 约束 + C77 Cert_E 预算 + 时长上界 $T_{excite}$ + 失败回退先验保守；残余：低能量下无法改善标定，保持保守。

## 5. 当前最大风险

**C83 的共因图本质上是「模型信任型」集合：若存在既未被保守默认边覆盖、残差相关性又低于阈值（或未通过 FDR 门）的未建模共因（尤其跨机同向环境扰动或同源训练偏差在部署后漂移），$n_{eff}$ 会被高估，进而 C85 的独立类配额与 C80 的双视图互证仍可能被虚假满足——这是本轮唯一可能绕过所有证据根证书、重新打开幽灵自由碰撞的方向。防线是保守默认边 + FDR 受控残差检验 + 边只增不减 + C84 偏差上界膨胀 + C85 最坏区间交（不依赖独立性也保守）+ 红队注入；但「未建模共因同时骗过默认边、相关性检验与区间交」仍是 principal risk。**
<!-- IDEA:END -->
<!-- ARTIFACT:START -->
# 产物区 · 第 6 轮设计产物（ROOT-IVAS：证据根证书安全栈，C83–C85 共因独立证书 / 标定可观测有界偏差证书 / 独立见证一致证书，叠加 C1–C82）

## 0. 算法伪代码

### 算法 38：ROOT-IVAS 证据根主循环（C83–C85，外层包装算法 37/36/35/34/31/32）

```
输入：算法 37 全部输入 ++ 证据源清单 {E_i}、硬件/固件/标定/模型/环境元数据、
      残差流、标定参数初值 {θ_c} 与先验域 {Θ_prior}、锚点观测流、
      独立类配额 q_ind、公共原因上界 {Δ̄_a}、阈值 (ρ̄, α_fdr, λ_cal, δ̄,
      h_cal, A_cal_hard, κ̄, γ_free, T_excite)
输出：算法 37 全部输出 ++ Cert_I(S), Cert_K(c), Cert_N(Ω_ij),
      n_eff(S), 独立类划分 {C_k}, 系统偏差上界 β̄_θ,
      Accepted_ind(τ,Ω), 独立类配额表, ROOT 保守标志

  // 慢回路（1 Hz / 事件触发，独立线程；回环 / 标定漂移 / 任务突变 / 锚点事件）
  1: …（算法 37 慢回路全部继承：C80–C82 地图一致 / 任务分解 / 责任共识；
        C77–C79 续航 / 问答 / 克隆；C1–C76 世界三证书）
  2: // C83 共因独立（先建立独立类与源级证书）
  3: for i ∈ E: 读取源元数据并置保守默认边（同型号 / 同批次 / 同固件 / 同标定流程 /
                  同权重模型 / 同训练数据 / 同时钟网络 / 同类地面）
  4: G_c ← 保守默认边 ∪ { (i,j) : Anc(i)∩Anc(j) ≠ ∅ }
  5: for (i,j) ∈ E×E: ρ̂_ij ← ResidualCorrelation(r_i, r_j)
  6: E_new ← BH-FDR({|ρ̂_ij| > ρ̄}, α_fdr)          // FDR 受控后连边，只增不减
  7: G_c ← G_c ∪ E_new; {C_k} ← ConnectedComponents(G_c)
  8: for S ∈ 待验证源集:
  9:     n_eff(S) ← |{k : C_k ∩ S ≠ ∅}|
 10:     Cert_I(S) ← (n_eff(S) ≥ 2) ∧ (∀a∈∪Anc: Δ_a ≤ Δ̄_a)
                     ∧ (∀i∈S: β_i ≤ β̄_i) ∧ (|ρ̂_res(S)| ≤ ρ̄)
 11:     if ¬Cert_I(S): conf(S) ← max_k conf(C_k ∩ S)   // 折叠最强单类，不乘不提
 12:     对所有 Ω: c_free^cert ← max(0, min_i(c_free^i − Λ_i b_i^sys))
 13:               u_occ^cert ← min(1, max_i(u_occ^i + Λ_i b_i^sys))
 14: // C84 标定可观测-有界偏差（对每个通道 c，按需 / 事件触发）
 15: for c ∈ 标定通道:
 16:     F_θ ← {θ'∈Θ_c : |r_t(θ')| ≤ ε_t ∀t∈W} ∩ Θ_prior
 17:     if F_θ = ∅: 通道故障转故障诊断; Cert_K ← 0; β̄ ← β_prior; continue
 18:     F̂_θ ← OuterEnclose(F_θ)                     // 可验证外包络
 19:     if ¬VerifyContain(F_θ ⊆ F̂_θ): Cert_K ← 0; β̄ ← β_prior; continue
 20:     G_W ← Σ_{t∈W} J_t^T W_t J_t（强非线性：区间雅可比/多线性化点取并）
 21:     Cert_K(c) ← (λ_min(G_W) ≥ λ_cal) ∧ (diam(F̂_θ) ≤ δ̄)
                     ∧ (g_CUSUM ≤ h_cal) ∧ (AoI_cal ≤ A_cal_hard)
                     ∧ Domain(θ) ∧ EnclosureOK(F̂_θ)
 22:     if Cert_K(c): β̄_θ(c) ← ½ diam(F̂_θ)（逐坐标 sup）
 23:     else: β̄_θ(c) ← β̄_θ_prior(c); 撤销该通道锚点资格;
               请求激发标定（若 C74 TOI ∧ C77 Cert_E(r) ∧ T_excite 有界）
 24:     激发成功 → 重算 F_θ, F̂_θ; AoI_cal ← 0        // 证据刷新（同 C80 回环重置）
 25: // C85 独立见证一致（跨机重叠 / 锚点 / 责任）
 26: for Ω_ij ∈ Ω_overlap:
 27:     S_anchor ← 幸存见证集（先过新息门 ν_i^T S_i^{-1} ν_i ≤ χ²_{d,1-α}）
 28:     Cert_N(Ω_ij) ← (∀r≠r'∈S_anchor: Anc(r)∩Anc(r')=∅) ∧ (n_eff(S_anchor) ≥ 2)
                       ∧ (κ_anchor ≤ κ̄) ∧ Diversity ∧ (∧ Cert_K(r)) ∧ Compat(I)
 29:     if ¬Cert_N(Ω_ij) ∨ I = ∅: Ω_ij ← 未知占据     // 禁止幽灵自由
 30:     else: L ← max_i l_i; U_occ ← min_i u_occ,i;
               Cert_free ← Compat(I) ∧ (L ≥ γ_free); 否则保守绕行
 31: // C82 责任配额升级为独立类计数
 32: for (τ,Ω) ∈ 待分配:
 33:     K_ind ← |{k : ∃r∈C_k, res_r ∧ Cert_M(Ω) ∧ Cert_E(r) ∧ Cert_K(r)}|
 34:     if K_ind ≥ q_ind ∨ (单类高置信 ∧ 独立外部锚点/人工确认):
 35:         Accepted_ind ← 1; 接管方与冲突 / Handover 复用 C82 规则
 36:     else: Accepted_ind ← 0; 涉机对 Ω 保持保守（¬责任）
 37: publish Cert_I, Cert_K, Cert_N, n_eff, {C_k}, β̄_θ, Accepted_ind,
        责任表, (β_eff, Δ_floor)

  // 快回路（100 Hz，算法 37 骨架 + 证书 gate 全部继承）
 38: 查表：若 ¬Cert_I(coll) ∨ ¬Cert_K(anchor通道) ∨ ¬Cert_N(Ω)
           ∨ ¬Cert_M(Ω) ∨ ¬Accepted_ind(τ,Ω) ∨ ¬Cert_E(r):
          强制保守速度 / 原地待命 / 收窄走廊 / 限力（O(1)）
 39: 执行闩锁的速度 / 功率档；Cert_TOI / I_hard / C1–C82 降级链不变
 40: watchdog 双表记账（时间 + 功率）→ 遥测

  // 离线管线（每部署周期 / 每夜，集群）
 41: 共因图审计：默认边维护、FDR 水平复检、边删除审批、红队新共因注入
 42: FPS 外包络算法校验、可观测性激励轨迹库、多假设线性化审计
 43: 独立锚点库审计（祖先不相交性验证）、q_ind 只对独立类自适应、ECE 滚动审计
 44: 红队新增族：「未建模共因」「非线性不可观测」「同源锚点」「相关多数劫持」
```

### 算法 A83：共因独立证书 CIC

```
输入：证据源 E, 公共原因 A, 祖先集 {Anc(i)}, 先验共享元数据,
      残差流 {r_i}, 公共原因上界 {Δ̄_a}, 私有偏差上界 {β̄_i}, 阈值 (ρ̄, α_fdr)
 1: G_c ← ∅
 2: for i ∈ E: for j ∈ E, i≠j:
 3:     if SharedPrior(i,j): G_c.add_edge(i,j)      // 同硬件/固件/标定/模型/时钟/地面
 4:     if Anc(i) ∩ Anc(j) ≠ ∅: G_c.add_edge(i,j)
 5: for (i,j): ρ̂_ij ← ResidualCorrelation(r_i, r_j)
 6: P ← 多重检验 p 值集合; E_new ← BH-FDR(P, α_fdr) 中 |ρ̂_ij| > ρ̄ 的对
 7: G_c ← G_c ∪ E_new                              // 只补不删（删除须离线审计）
 8: {C_1..C_K} ← ConnectedComponents(G_c)
 9: for 源集 S:
10:     n_eff(S) ← |{k : C_k ∩ S ≠ ∅}|
11:     Cert_I(S) ← (n_eff(S) ≥ 2) ∧ (∀a: Δ_a ≤ Δ̄_a) ∧ (∀i: β_i ≤ β̄_i)
                     ∧ (|ρ̂_res(S)| ≤ ρ̄)
12:     if ¬Cert_I(S): conf(S) ← max_k conf(C_k ∩ S)  // 折叠，禁宣称互证
13:     for Ω: c_free^cert ← max(0, min_i(c_free^i − Λ_i b_i^sys))
14:            u_occ^cert ← min(1, max_i(u_occ^i + Λ_i b_i^sys))
15: return Cert_I, n_eff, {C_k}, 膨胀后认证界
```

### 算法 A84：标定可观测-有界偏差证书 CBC

```
输入：通道 c 参数 θ∈Θ_c, 先验域 Θ_prior 与 β_prior, 窗口 W, 残差 r_t(θ),
      噪声包络 ε_t, 权重 W_t, 阈值 (λ_cal, δ̄, h_cal, A_cal_hard),
      工况元数据 Domain, C74 TOI, C77 Cert_E(r), T_excite
 1: F_θ ← {θ'∈Θ_c : |r_t(θ')| ≤ ε_t, ∀t∈W} ∩ Θ_prior
 2: if F_θ = ∅: Cert_K ← 0; 判通道故障转故障诊断; return 保守
 3: F̂_θ ← OuterEnclose(F_θ)                        // 区间/zonotope/多椭球外包络
 4: if ¬VerifyContain(F_θ ⊆ F̂_θ): Cert_K ← 0; β̄ ← β_prior; return 保守
 5: G_W ← Σ_{t∈W} J_t^T W_t J_t（强非线性用区间雅可比 / 多线性化点取并）
 6: g_CUSUM ← 残差漂移统计量
 7: Cert_K ← (λ_min(G_W) ≥ λ_cal) ∧ (diam(F̂_θ) ≤ δ̄)
             ∧ (g_CUSUM ≤ h_cal) ∧ (AoI_cal ≤ A_cal_hard)
             ∧ Domain(θ) ∧ EnclosureOK(F̂_θ)
 8: if Cert_K:
 9:     β̄_θ ← ½ diam(F̂_θ) coordinate-wise sup
10:     传播 h(x,θ*) ∈ h(x,F̂_θ) ⊕ B(0,ε)
11: else:
12:     β̄_θ ← β_prior; 撤销该通道锚点资格; 禁止零均值平均
13:     降速 / 收窄走廊 / 限力（按继承核）
14:     if Cert_E(r) ∧ TOI 允许 ∧ 时长 ≤ T_excite:
15:         安全激发标定（充分激励轨迹）；成功 → 重算 F_θ,F̂_θ; AoI_cal ← 0
16: return Cert_K, β̄_θ, 锚点资格
```

### 算法 A85：独立见证一致证书 IWC

```
输入：跨机重叠区 Ω_ij, 见证观测流 {z_i}, 新息 ν_i 与协方差 S_i,
      含偏可行区间 {[l_i,u_i]}, 祖先集 {Anc(r)}, 阈值 (χ²_{d,1-α}, κ̄, γ_free),
      责任声明流 {res_r}, 独立类 {C_k}, Cert_M(Ω), Cert_E(r), Cert_K(r), q_ind
 1: S ← {i : ν_i^T S_i^{-1} ν_i ≤ χ²_{d,1-α}}      // 新息门剔除离群见证
 2: I ← ∩_{i∈S} [l_i,u_i]; Compat ← (I ≠ ∅)
 3: Cert_N(Ω_ij) ← (∀r≠r'∈S: Anc(r)∩Anc(r')=∅) ∧ (n_eff(S) ≥ 2)
                    ∧ (κ_anchor ≤ κ̄) ∧ Diversity ∧ (∧ Cert_K(r)) ∧ Compat
 4: if ¬Cert_N(Ω_ij) ∨ ¬Compat: Ω_ij ← 未知占据; Cert_free ← 0   // 禁幽灵自由
 5: else:
 6:     L ← max_i l_i; U_occ ← min_i u_occ,i
 7:     Cert_free(Ω_ij) ← Compat ∧ (L ≥ γ_free)     // 否则保守绕行 / 减速
 8: for (τ,Ω) ∈ 待分配:
 9:     K_ind ← |{k : ∃r∈C_k, res_r ∧ Cert_M(Ω) ∧ Cert_E(r) ∧ Cert_K(r)}|
10:     if K_ind ≥ q_ind ∨ (单类高置信 ∧ 独立外部锚点/人工确认):
11:         Accepted_ind ← 1; r* 与冲突 / Handover 复用 C82
12:     else: Accepted_ind ← 0; 涉机对 Ω 保持保守（¬责任）
13: return Cert_N, Cert_free, L, U_occ, K_ind, Accepted_ind, 责任表
```

### C83 共因独立证书要点

1. **共因图 + 保守默认边**：同硬件批次 / 固件 / 标定流程 / 模型权重 / 时钟网络 / 地面默认连边；残差相关超阈经 FDR 门补边；边只增不减（防振荡与 $n_{eff}$ 篡改）。
2. **独立类与 $n_{eff}$**：连通分量为独立类；$n_{eff}(S)$ 是覆盖类数（保守下界）；不能证明 $n_{eff}\ge 2$ → 折叠最强单类，禁宣称「双视图 / 多机互证」。
3. **独立性只用于置信与配额**：即便 Cert_I 成立，硬安全界仍在膨胀区间上取 min/max——独立性从不放宽安全边界。

### C84 标定可观测-有界偏差证书要点

1. **FPS + 外包络**：可行参数集与有界残差相容且落在先验域内；可验证外包络 + 包含性自检；FPS 空 → 通道故障转诊断（不是标定问题）。
2. **可观测 / 漂移 / 年龄 / 工况四门**：λ_min(G_W) ≥ λ_cal、diam ≤ δ̄、CUSUM ≤ h_cal、AoI_cal ≤ A^cal_hard、工况在包络内；强非线性用区间雅可比取并。
3. **偏差上界集值传播，禁零均值平均**：β̄_θ = ½ diam(F̂_θ)；¬Cert_K → 先验膨胀 + 撤销锚点资格 + 限速限力；激发受 C74 TOI / C77 Cert_E / T_excite 约束，成功后 AoI_cal 归零（同 C80 回环重置同构）。

### C85 独立见证一致证书要点

1. **独立锚定证书 Cert_N**：跨机锚点祖先两两不相交 + n_eff ≥ 2 + 几何可观测（κ_anchor ≤ κ̄、基线 / 视角多样性）+ 各机 Cert_K 通过。
2. **新息门 + 最坏区间交**：先 χ² 剔除离群见证，再取 ∩[l_i,u_i]；交空 → 证据不一致判未知；自由认证仅当 L = max l_i ≥ γ_free——不依赖独立性也保守。
3. **独立类配额**：同类 N 台机器只计 1 票，相关多数无法劫持；¬Accepted_ind ⇒ ¬责任（涉机保守）；冲突与 Handover 复用 C82。

## 1. 形式化定义（精简版）

### 1.1 C83

$$e_i=x+\sum_{a\in Anc(i)}L_{ia}\delta_a+b_i^{own}+n_i;\quad (i,j)\in E_{shared}\iff Anc(i)\cap Anc(j)\ne\varnothing\ \vee\ \bar\rho_{ij}^{prior}=1\ \vee\ (|\hat\rho_{ij}|>\bar\rho\ \text{过FDR门})$$
$$n_{eff}(S)=|\{k:\mathcal C_k\cap S\ne\varnothing\}|;\qquad \mathrm{Cert}_I(S)\iff n_{eff}\ge2\ \wedge\ \Delta_a\le\bar\Delta_a\ \wedge\ \beta_i\le\bar\beta_i\ \wedge\ |\hat\rho_{res}|\le\bar\rho$$
$$c_{free}^{cert}=\max\bigl(0,\min_{i\in S}(c_{free}^i-\Lambda_i b_i^{sys})\bigr),\qquad u_{occ}^{cert}=\min\bigl(1,\max_{i\in S}(u_{occ}^i+\Lambda_i b_i^{sys})\bigr)$$

### 1.2 C84

$$\mathcal F_\theta=\{\theta':|r_t(\theta')|\le\varepsilon_t\ \forall t\in W\}\cap\Theta_c^{prior}\subseteq\hat{\mathcal F}_\theta;\qquad G_W=\sum_{t\in W}J_t^\top W_tJ_t$$
$$\mathrm{Cert}_K\iff \lambda_{min}(G_W)\ge\lambda_{cal}\wedge\mathrm{diam}(\hat{\mathcal F}_\theta)\le\bar\delta\wedge g_{CUSUM}\le h_{cal}\wedge \mathrm{AoI}_{cal}\le A^{cal}_{hard}\wedge\mathrm{Domain}\wedge\mathrm{EnclosureOK}$$
$$\bar\beta_\theta=\tfrac12\mathrm{diam}(\hat{\mathcal F}_\theta);\qquad h(x,\theta^*)\in h(x,\hat{\mathcal F}_\theta)\oplus B(0,\varepsilon)$$

### 1.3 C85

$$I=\bigcap_{i\in S}[l_i,u_i];\quad L=\max_i l_i,\ U_{occ}=\min_i u_{occ,i};\quad \mathrm{Cert}_{free}\iff I\ne\varnothing\wedge L\ge\gamma_{free}$$
$$\mathrm{Cert}_N(\Omega_{ij})\iff Anc(r)\cap Anc(r')=\varnothing\ \wedge\ n_{eff}\ge2\ \wedge\ \kappa_{anchor}\le\bar\kappa\ \wedge\ \mathrm{Diversity}\ \wedge\ \bigwedge_r\mathrm{Cert}_K(r)\ \wedge\ I\ne\varnothing$$
$$K_{ind}=|\{k:\exists r\in\mathcal C_k,\ \mathrm{res}_r\wedge\mathrm{Cert}_M\wedge\mathrm{Cert}_E\wedge\mathrm{Cert}_K\}|;\qquad \mathrm{Accepted}_{ind}\iff K_{ind}\ge q_{ind}\ \vee\ \text{单类高置信}\wedge\text{独立外锚}$$

### 1.4 继承核（不变式）

Δ_floor、胶囊校验、ρ_total、I_hard、UNKNOWN 兜底、LACAI/RLSC/VALC、C65–C82 全部不变；C77 Cert_E 为 C84 激发与 C85 锚点搜索 / 保守退让前置，C80 Cert_M 为 C81 pre_i 与 C82 责任覆盖前置；C83/C84 为 C80 Cert_M 与 C82 受理的证据前置；引理 3–14、18–20、命题 5–7、定理 5–6 前提不变，追加引理 21–23、命题 8、定理 7。

## 2. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 | 部署频率 |
|---|---|---|---|
| 共因图连通分量 + 独立类（C83） | $O(\lvert E\rvert+\lvert E_{shared}\rvert)$ | $O(\lvert E\rvert+\lvert E_{shared}\rvert)$ | 慢回路 / 离线 |
| FDR 残差相关检验（C83） | $O(\lvert S\rvert^2 T_W+\lvert S\rvert^2\log\lvert S\rvert)$ | $O(\lvert S\rvert^2)$ | 慢回路 / 离线 |
| FPS 外包络 + Gramian（C84） | $O(d^3+\lvert W\rvert d^2)$ / 通道 | $O(d^2)$ / 通道 | 慢回路 / 事件触发 |
| 新息门 + 区间交（C85） | $O(\lvert S_{anchor}\rvert d^3)$ | $O(\lvert S_{anchor}\rvert)$ | 慢回路 / 事件触发 |
| 独立类配额计数（C85） | $O(N\cdot K)$ | $O(N+K)$ | 慢回路 / 事件触发 |
| 标定激发（C84） | $O(T_{excite})$ 事件触发 | $O(\lvert W\rvert)$ | 事件触发，受 C77/C74 约束 |
| 快回路证据根查表（C83–C85） | $O(1)$/tick | $O(1)$ | 100 Hz |
| 离线：共因图审计 / FPS 校验 / 锚点库 / q_ind 校准 | 集群 | — | 离线 |
| **控制回路总计** | **≤ 15 ms @ 100 Hz（新增仅慢回路或事件触发，快回路 O(1) 查表）** | — | — |

## 3. 正确性论证（论证骨架）

**引理 21（共因独立证书的保守性）**：设每源误差满足上述分解且共享原因偏差有界 $|\delta_a|\le\Delta_a$、私有偏差 $|b_i^{own}|\le\beta_i$。(a) $\mathrm{Cert}_I(S)$ 成立 ⟹ $n_{eff}(S)\ge2$ 且祖先不相交类至少两个，多源置信合并有独立证据支撑；(b) $\neg\mathrm{Cert}_I(S)$ ⟹ 按 $\max_k\mathrm{conf}(\mathcal C_k\cap S)$ 折叠，不产生超过最强单类的置信提升；(c) 无论独立性是否成立，认证界始终是最坏膨胀后的保守界，min/max 保号，故 C83 只能降低自由置信 / 提高占据不确定度，不会单独制造幽灵自由。∎

**引理 22（标定有界偏差证书可靠性）**：设真实参数 $\theta^*\in\mathcal F_\theta\subseteq\hat{\mathcal F}_\theta$，残差包络有效（无未建模故障，否则 CUSUM / 非空检查失败），且 $\mathrm{Cert}_K$ 成立。则 $\lambda_{min}(G_W)\ge\lambda_{cal}$ 保证全方向充分激励与局部满秩，$\mathrm{diam}(\hat{\mathcal F}_\theta)\le\bar\delta$ 给出 $\|\theta^*-\bar\theta\|\le\bar\beta_\theta$，下游集值传播覆盖真值；$\neg\mathrm{Cert}_K$ 时先验域膨胀且撤销锚点资格，禁止零均值平均，系统偏差不会被错误缩小；先验域仍覆盖 $\theta^*$ 时最坏只更保守。∎

**引理 23（独立见证一致禁幽灵自由与禁相关多数劫持）**：(a) $\neg\mathrm{Cert}_N$ 或区间交不一致 ⟹ $\Omega_{ij}$ 未知占据，跨机融合不会把不一致或同源地图判为自由；(b) $\mathrm{Cert}_N$ 且 $I\ne\varnothing$ ⟹ 每源区间含真值（由 Cert_K 偏差界保证），故 truth $\ge L=\max_i l_i$，自由认证仅当 $L\ge\gamma_{free}$，不会出现「两机都判自由而实际被占据」；(c) 独立类配额只数类，同一 $\mathcal C_k$ 的 $N$ 台机器只计 1 票，相关多数无法凑满 $q_{ind}\ge2$ 劫持受理；冲突保守退让、握手双方保守，同一 $\Omega$ 至多一台有效接管；$\neg\mathrm{Accepted}_{ind}\Rightarrow$ 涉机保守（¬责任）。∎

**命题 8（能量有界的标定激发与无死锁）**：C84 激发与 C85 独立锚点搜索以 C77 Cert_E 为前置并受 C74 TOI / $T_{excite}$ 约束：预算不足 → 不激发、保持先验保守（安全降级）；预算足够 → 有界时间内刷新 FPS / 锚点资格（AoI_cal 归零）。独立类配额不足 → 责任不受理、涉机保守，但保留重新共识通道；不存在必须冒险激发或无限等待的极限环，效率可降而安全性不降。∎

**定理 7（ROOT-IVAS 证据根三联的端到端安全）**：在继承核（引理 3–14、18–20，命题 5–7，定理 5–6）+ 引理 21–23 + 命题 8 下：任意单点失效——未建模共因但落入保守默认边 / FDR 残差检验（C83 折叠单源）、标定不可观测或系统偏差漂移（C84 膨胀 + 撤销锚点）、同源多数或同源锚点（C85 判未知 / 类配额拒绝）、能量不足（C77 拒绝激发）——均落入 {前轮等价行为, 更保守行为}；协作层幽灵自由碰撞被压缩到「未建模共因未被默认边与 FDR 检验捕获 ∧ C84 外包络失效 ∧ 独立锚点误判 ∧ 区间交误判」同时发生这一剩余情形；15 ms、Δ_floor ≥ 0、UNKNOWN 兜底在所有条件下构造保持。∎

**已知失效模式（非上述论证覆盖）**：
21. **未建模共因（C83 principal risk）**：两源共享既不在默认边列表、残差相关也低于阈值且通过 FDR 门的潜在原因（罕见同向环境扰动 / 部署后同源模型偏差漂移），使 $n_{eff}$ 虚假 ≥ 2。缓解：保守默认边 + FDR 受控相关检验 + 边只增不减 + 红队注入新共因；残余：罕见潜在共因仍可能骗过全部检验。
22. **FPS 外包络欠近似**：真实可行集非凸或包含性检查失败。缓解：可验证外包络（区间 / zonotope / 多椭球）+ 自检 + 失败退回先验域；残余：强非线性航迹下包络过松导致效率下降，仍保守。
23. **可观测性线性化失效**：Gramian 在错误线性化点满秩但非线性可行集仍宽。缓解：区间雅可比 / 多线性化点取并 + FPS 直径与残差包络交叉校验；残余：强非线性区间可能误判可观测。
24. **独立类配额挤饿**：可用独立类少于 $q_{ind}$ 导致责任长期不受理。缓解：$q_{ind}$ 只对合格独立类自适应 + 单类高置信 + 独立外部锚点 / 人工确认直通；残余：效率下降而非安全下降。
25. **标定激发自身扰动**：激发轨迹带来额外运动风险 / 能量消耗。缓解：C74 TOI + C77 Cert_E 预算 + $T_{excite}$ 上界 + 失败回退先验保守；残余：低能量下无法改善标定，保持保守。

## 4. 符号表（第 6 轮新增）

| 符号 | 定义 | 取值范围 |
|---|---|---|
| $E$, $A$, $Anc(i)$ | 证据源集 / 公共原因集 / 源祖先集 | 集合 |
| $G_c$, $\mathcal C_k$, $K$ | 共因图 / 独立类（连通分量） / 类数 | 图 / 集合 / N |
| $n_{eff}(S)$ | 源集 $S$ 的有效独立源数 | N |
| $\delta_a,\Delta_a$ | 公共原因偏差 / 其上界 | R |
| $b_i^{own},\beta_i,\Lambda_i$ | 源私有系统偏差 / 上界 / 置信 Lipschitz 系数 | R / R≥0 |
| $\hat\rho_{ij},\bar\rho,\alpha_{fdr}$ | 残差相关估计 / 相关阈值 / FDR 水平 | [-1,1] / [0,1] / (0,1) |
| $\mathrm{Cert}_I(S)$ | 共因独立证书 | {0,1} |
| $\theta_c,\mathcal F_\theta,\hat{\mathcal F}_\theta$ | 标定参数 / 集员可行参数集 / 外包络 | R^d / 集合 |
| $G_W,\lambda_{cal}$ | 可观测性 Gramian / 可观测阈值 | 矩阵 / R≥0 |
| $g_{CUSUM},h_{cal}$ | 残差漂移统计量 / 漂移阈值 | R≥0 |
| $\mathrm{AoI}_{cal},A^{cal}_{hard}$ | 标定证据年龄 / 硬陈旧阈值 | R≥0 |
| $\mathrm{Cert}_K$, $\bar\beta_\theta$ | 标定有界偏差证书 / 系统偏差上界 | {0,1} / R≥0 |
| $\nu_i,\chi^2_{d,1-\alpha}$ | 私有噪声界 / 新息门阈值 | R≥0 |
| $\kappa_{anchor},\bar\kappa$ | 锚点几何条件数 / 上限 | R≥0 |
| $\mathrm{Cert}_N$ | 独立锚定证书 | {0,1} |
| $[l_i,u_i]$, $I$, $L$, $U_{occ}$ | 含偏可行区间 / 区间交 / 自由下界 / 占据上界 | 区间 / R |
| $K_{ind}$, $\mathrm{Accepted}_{ind}$, $q_{ind}$ | 独立类配额计数 / 独立类责任受理 / 独立类配额 | N / {0,1} / N |
| $T_{excite}$ | 标定激发时长上界 | R≥0 |
| ROOT-IVAS / C83–C85 | 证据根证书安全栈 / 三新机制 | 框架 / 机制 |

## 5. 实验设计

### 5.1 平台

继承第 1–5 轮全部（跨场景点云库、意图标注库、价值偏好评测舱、域随机化集群、多机通信试验台、红队管线、多任务框架、电池台架、滞留/救援场景库、VQA 问答评测集、克隆行为数据管线、算力深降注入台、多机 SLAM 试验台、协作任务库、责任共识注入台）+ **共因注入台**（共享 IMU 同向零偏温漂、共享外参标定流程误差、同权重模型偏差、同时钟偏移、同批硬件老化、未建模共因红队）+ **标定可观测性试验台**（直线匀速低激励走廊、静止 / 恒速不可观测段、外参 / 时间偏移 / 轮径误差注入、温度与负载工况漂移）+ **独立锚点与配额注入台**（同源锚点、相关多数机器、外部独立锚点 / 人工确认、配额 q_ind 扰动、独立类缺失）。

### 5.2 任务与预期结果

- **T83（共因独立，C83）**：注入跨机同方向 IMU 漂移与共享标定误差：$\mathrm{Cert}_I$ 正确判 $n_{eff}=1$ 并折叠单源率 100%；虚假「双视图互证」声称 = 0；注入共因下幽灵自由碰撞 = 0；保守绕行增量 ≤ 10%；FDR 门控下已注入共因检出率 ≥ 95%（假发现率 ≤ α_fdr）；边只增不减无振荡。
- **T84（标定偏差，C84）**：低激励直线走廊 + 恒定外参 / IMU 零偏 / 时间偏移：$\mathrm{Cert}_K$ 判失败率 100%（残差小但不可观测）；FPS 直径对真实偏差覆盖率 100%；先验域膨胀下幽灵自由 = 0；零均值平均基线在不可观测偏差下出现幽灵自由，验证引理 22；预算允许时激发标定后 FPS 收紧 ≥ 80%，时长 ≤ $T_{excite}$ 且 C77 Cert_E 不越界；激发成功 AoI_cal 归零率 100%。
- **T85（独立见证，C85）**：N 台同构同源机器抢同一责任：$K_{ind}=1<q_{ind}$，受理率 0%（无相关多数劫持）；3 个独立类时按 q_ind 受理率 ≥ 99.9%；同源锚点跨机重叠 → 未知占据率 100%、幽灵自由 = 0；区间交为空 → 未知率 100%；新息门离群见证剔除率 ≥ 99%；独立类配额下 Handover 成功率 ≥ 99.9%，双抢占 = 0。
- **端到端不回退**：T54–T82 全部指标零回退；C80–C82 在证据根证书门控下行为等价或更保守；多机场景 15 ms 与 Δ_floor ≥ 0 构造保持；快回路无新增计算。

### 5.3 基线

B124 = COOP-IVAS 完整（C80–C82，第 5 轮）；B125 = +C83（共因独立）；B126 = +C84（标定有界偏差）；B127 = +C85（独立见证一致）；B128 = ROOT-IVAS 完整（C83–C85）；B129 = −C83（视所有证据条件独立，预期共享同源漂移下虚假互证 → 幽灵自由碰撞，验证引理 21）；B130 = −C84（零均值平均系统偏差，预期不可观测 / 漂移下虚假紧界 → 幽灵自由，验证引理 22）；B131 = −C85（机器数配额 + 同源锚点，预期相关多数劫持 / 同源锚点碰撞，验证引理 23）；B132 = −最坏区间交（均值融合，预期交集为空仍判自由，验证引理 23 后半）；B133 = −C85 独立类计数但保留独立锚定（隔离配额与锚定两个通道）。

### 5.4 评估指标

继承全部 + 新增：$\mathrm{Cert}_I$ 折叠率、$n_{eff}$ 估计误差、虚假互证声称数、已注入共因检出率 / FDR 实测假发现率、共因下幽灵自由碰撞数、保守绕行增量；$\mathrm{Cert}_K$ 失败检出率、FPS 直径覆盖误差、系统偏差上界紧度、激发标定成功率 / 时长 / 能耗、AoI_cal 归零率、零均值基线幽灵自由数；独立类数 $K$、$K_{ind}$ 配额计数、相关多数劫持率、同源锚点未知率、区间交空判未知率、新息门剔除率、独立类 Handover 成功率、双抢占率、多机碰撞率；全部轮次 15 ms 与 Δ_floor ≥ 0 保持率。

## 6. 当前最大风险

**C83 的共因图本质上是「模型信任型」集合：若存在既未被保守默认边覆盖、残差相关性又低于阈值（或未通过 FDR 门）的未建模共因（尤其跨机同向环境扰动或同源训练偏差在部署后漂移），$n_{eff}$ 会被高估，进而 C85 的独立类配额与 C80 的双视图互证仍可能被虚假满足——这是本轮唯一可能绕过所有证据根证书、重新打开幽灵自由碰撞的方向。防线是保守默认边 + FDR 受控残差检验 + 边只增不减 + C84 偏差上界膨胀 + C85 最坏区间交（不依赖独立性也保守）+ 红队注入；但「未建模共因同时骗过默认边、相关性检验与区间交」仍是 principal risk。**
<!-- ARTIFACT:END -->
