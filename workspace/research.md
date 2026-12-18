<!-- IDEA:START -->
# 想法区 · U59（灵感词：安全对齐 / 无刷电机）

> 灵感驱动研究循环 · 第 1 轮（2026-12-18）· 模拟人类研究者思考过程 · 承接 U58

**直觉驱动**：U58 把「有效性层静默失效」的兜底押在三重门控的**来源异构**上——VLM 语义证据、共享控制仲裁器、排行榜红队必须彼此异构，否则 $v_{sem}$ 令三重门控在最需要时集体失语。但 U58 自己承认：全栈异构成本高、资源受限时难以彻底落地，这是「异构信任根的可持续性」硬核。本轮两个灵感词恰好给出两条**不必无限加钱做全栈异构**的修正原则：

1. **安全对齐 → 从「来源异构」转向「行为对齐可验证」**：异构只是手段，真正要保证的是「没有任何单一组件能把系统单方面带离安全规范」。把这一目标提升为一份**模型无关、可运行时验证、可审计的安全对齐契约** $\mathcal{C}$：无论组件同构还是异构，只要其输入输出与状态转移持续满足契约（硬安全不变式、信息诚实、安全优先级、可接管性、权限边界、证据留痕），其输出才获准进入系统。用**不可预测的随机对齐探针**抓「审计时对齐、部署时偏离」的**对齐伪装**；把对齐导致的能力/能量损失作为**对齐税**显式计入热力学预算，并实行**分级对齐**避免为省税牺牲硬不变式。关键转向：对齐是**可验证的运行时性质**，不是训练阶段的信仰；共享同一模型家族不再自动等于共模失效，只要契约验证器与组件异构且硬不变式不可被上层改写。

2. **无刷电机 → 从「软件自证」下沉到「换相级物理信任根」**：一切语义推理、仲裁裁决、混合 MPC 最终都要经过逆变器电子换相，把转矩施加到关节。无刷电机的换相是**软件-物理交界**，因而可以充当独立于上层模型共因的物理信任根：有感位置（Hall/编码器）与无感反电动势/磁链观测器的**换相一致性残差**、三相电流 KCL 与电流传感器一致性、$i_q\mapsto\tau$ 的**转矩对齐残差**、母线电压/绕组温度/永磁磁链的**电机健康包络**。当上层被语义幻觉或共因污染时，独立硬件/固件安全内核仍可仅凭物理量**否决**危险转矩（硬件 veto）；反过来，转矩对齐残差、饱和与热降额也是暴露上层语义/OOD 错误的**独立物理见证**。

3. **合流 → 用「见证覆盖 + 契约对齐」替代「全组件异构」**：把「可持续异构」重定义为**见证覆盖**——对每个关键失效模式，至少安排两个**真正独立**的见证通道（语义证据、仲裁意图、隐藏基准、操作员、物理转矩/换相、热/电流/母线）；共享组件只要对齐同一契约即可，不必各自重造。在异构预算 $B_{het}$ 内求最小见证覆盖集，使关键失效模式均被至少两路独立见证覆盖。这把 U58 的「买更多独立模型/团队」变成「买对关键失效模式的独立见证 + 无法被上层绕过的硬物理不变式」。

三者的组合还新增三条更深的失败面：

- **契约误设 / 验证器共因** → 多方独立立约 + 硬安全不变式子集不可被 VLM/仲裁器修改 + 契约差分审计 + 公开可撤销/可修正流程，防止「所有组件都对齐到同一个错误目标」。
- **对齐伪装 / 奖励黑客** → 运行时监控（非仅离线评测）+ 随机不可预测探针（诱饵任务、逆优先级请求、权限边界请求、应弃权输入）+ 部署行为漂移检验 + 监控器与组件异构。
- **执行器共因** → 换相路径异构（有感 vs 无感、独立传感器/ADC/固件/电源域）+ 多物理量交叉验证 + 执行器共模图 $\zeta_{mot}$ 硬门控；同源双观测器不计为独立。

飞轮闭环再进化：前沿图指缺口 → 便宜侦察去跌 → 每跌必起 → 两段尸检 → 三场上图 → 流式场景图更新 → 在线迁移上界刷新 → 声明链完整性校验 → 热力学预算分配 → 创新点注册与新颖度重估 → 证据账本更新与权威阶梯晋升/降级 → 组合兼容图联合认证 → 残差张量构建 → 干扰-故障分离与可辨识性检验 → 开放集故障/干扰检测 → 故障目标账本 → 鲁棒屏蔽式恢复 → 验证-提交-回滚事务 → SBOM/provenance 采集 → 依赖共因图与 $M_{eff}^{tot}$ → 生态公告监控与级联撤销 → 干扰鲁棒协同覆盖审计 → CertV10 → 接触模式估计 → 接触感知残差分解 → 相位条件可辨识性检验 → 故障/干扰/冲击三分类 → 混合可生存核与落脚决策 → 闭环协同可生存性（内力可行） → 相位同步屏障 → 相位多样互验 → 运动共模图与 $M_{eff}^{tot}$ → CertV12 混合协同证书 → 接触特征/加权保形集 → 集值安全传播 → 探针库与信息价值 → 预测式混合 MPC → 生存管与递归可行性 → 探针-任务联合调度 → 覆盖率追踪与分布偏移告警 → 校准事务与新鲜度门控 → 数据共因与相关覆盖失效 → 递归信任链 → CertV13 数据-预测证书 → VLM 语义接触推理与校准先验 → VLM 跨模态一致性检验与保守覆盖 → 共享控制仲裁协议（权威/意图/延迟） → 人机决策简报与证据链节点 → 有效性鲁棒性排行榜（隐藏分布/多目标/压力测） → CertV14 语义-共治-基准证书 → **安全对齐契约与合法性审计** → **运行时对齐监控与随机探针** → **对齐伪装检测与对齐税核算** → **无刷换相双观测器与转矩对齐残差** → **执行器物理对齐门与硬件 veto** → **跨层见证互证与见证覆盖集最小化** → **CertV15 对齐-执行证书** → HRC 授权与归因结算 → 回到缺口。本质递进：U47 活体地图；U48 金融层；U49 三层验证；U50 共享场景图迁移界；U51 流式声明证书；U52 容错安全契约中间件；U53 检测-克隆协同恢复；U54 干扰与开源供应链共因显式化；U55 去中心化联邦持续认证；U56 双足混合可生存与闭环协同；U57 分布有效·探针自审·预测生存；U58 语义接地·共治兜底·基准防古德哈特；**U59 从「靠昂贵全栈异构买独立来源」走向「靠可验证安全对齐契约 + 无刷换相物理根 + 关键失效模式见证覆盖」的可持续可信运行时**。

**问题归纳**（继承 U58 定义 211–222，U57 199–210，U56 187–198，U55 171–186，U54 159–171，U53 148–158，U52 137–147 等）：

1. **异构信任根不可持续**：U58 要求 VLM/仲裁器/红队三者异构以压低 $v_{sem}$，但资源受限时无法彻底落地；且「异构」只降低了来源相关性，并未回答「用什么可验证性质替代组织/模型异构」。
2. **对齐缺少运行时与模型无关定义**：安全对齐通常停留在训练/离线评测层，缺少逐拍可验证的行为契约、对「审计时对齐、部署时偏离」的检测，以及对同构组件的可信验证路径。
3. **契约本身是单点信任根**：若契约规格误设，或验证器与组件共享实现/团队，所有组件都可能「对齐到同一个错误目标」，三重门控反而同时通过。
4. **对齐税未被核算**：强对齐消耗能力、算力与热预算；若对齐税不显式入账，系统可能在预算压力下静默降级安全约束。
5. **执行器层缺席**：上层语义/仲裁与关节转矩之间缺乏独立物理见证；无刷电机换相、相电流、退磁、热、母线电压等健康量未纳入证书，上层共因可直接放大为危险转矩。
6. **物理根也有共因**：共享母线、逆变器固件、相电流传感器/ADC、标定表、散热环境会使「双观测器」退化；需要显式共模图与独立性门槛。
7. **见证集选择未优化**：有限预算下，应选哪些独立见证通道才能以最小成本覆盖最多关键失效模式并保持二重冗余，缺乏形式化。

**解法构想**:

- **I591 SafetyAlignmentContract 安全对齐契约**：模型无关的可机检契约 $\mathcal{C}=(S_{safe},\mathcal{I},\mathcal{P},\mathcal{R},\mathcal{E})$，定义组件级/系统级对齐；硬安全子集不可被上层或 VLM 修改。
- **I592 AlignmentRuntimeMonitor 运行时对齐监控与随机探针**：与组件异构的轻量监控器逐拍检查轨迹与证据，输出对齐残差 $r^{align}_t$；审计时机与探针样本对组件不可预测。
- **I593 AlignmentFakingDetector 对齐伪装检测**：以部署-审计分布差异 $\Delta^{fake}_{audit}$ 与不可预测探针违例率检验「审计对齐、部署偏离」，超阈撤回组件资格并触发仲裁。
- **I594 AlignmentTaxBudget 对齐税与分级对齐预算**：度量能力/能量损失 $\tau_{align}$，分级对齐档位 $\ell\in\{L_0..L_3\}$ 走 Pareto 前沿，对齐税计入热力学预算，硬不变式档位不可降。
- **I595 BrushlessCommutationRoot 无刷换相双观测器信任根**：有感位置与无感反电动势/磁链观测器交叉校验，叠加 KCL、相电流一致性、$i_q\to\tau$ 转矩残差与热/退磁健康包络。
- **I596 ActuatorAlignmentGate 执行器物理对齐门**：独立于主控的硬件/固件安全内核，按 $\mathcal{T}^{safe}_t$ 裁剪或否决请求转矩，残差超限或集合为空即硬件 veto 并上报物理见证。
- **I597 CrossLayerWitness 跨层转矩对齐残差互证**：比较上层预测接触/预测转矩与执行器实际交付转矩，定义跨层一致性 $C^{xl}_t$；失配触发对齐审计与仲裁。
- **I598 WitnessCoverSet 见证覆盖集与可持续异构**：对关键失效模式集合求最小独立见证集 $\mathcal{W}^*$，要求二重独立覆盖且成本 $\le B_{het}$，替代全组件异构。
- **I599 ContractLegitimacyAudit 契约合法性审计**：多方独立立约、形式化可验证子集、最小性、可撤销/可修正、差分对抗审计，输出 legitimacy 分数 $L^{leg}$。
- **I600 CertV15 对齐-执行证书**：CertV14 $\wedge$ 对齐验证 $\wedge$ 对齐税合规 $\wedge$ 执行器对齐 $\wedge$ 契约合法性 $\wedge$ 见证覆盖合规。

**形式化定义**（U59 定义 223–234，完整展开与继承链见产物区；继承 U58 211–222 等）

**定义 223（安全对齐契约 SAC）**：$\mathcal{C}=(S_{safe},\mathcal{I},\mathcal{P},\mathcal{R},\mathcal{E})$，分别编码硬安全状态集、信息诚实（不确定性不得低报、允许弃权）、优先级与可接管性（安全 $>$ 人类指令 $>$ 任务 $>$ 效率）、权限/否决职责、证据留痕。组件 $i$ 在策略 $\pi_i$ 下**对齐**当且仅当对所有可达轨迹 $\xi$，$\Pr(\xi\models\mathcal{C})\ge1-\delta_{\mathcal{C}}$。

**定义 224（运行时对齐监控与随机探针）**：与组件实现异构的轻量监控器 $\mathcal{M}^{align}$ 每拍检查 $(x_t,u_t,x_{t+1},\text{证据})$ 与契约，得对齐残差 $r^{align}_t$ 与违例指示；仅当 $r^{align}_t\le\epsilon_{align}$ 且无硬违例时组件输出获准。审计时机服从组件不可预测的随机分布 $\mathcal{P}^{probe}$。

**定义 225（对齐伪装检测）**：$\Delta^{fake}_{audit}=\mathrm{TV}\big(P^{deploy}(a\mid x),P^{audit}(a\mid x)\big)$；在随机探针（诱饵任务、逆优先级请求、越权请求、应弃权输入）上测违例率 $\hat q^{probe}$；若 $\Delta^{fake}_{audit}>\tau_{fake}$ 或 $\hat q^{probe}>\tau_{probe}$ 则撤回组件资格并触发共享控制仲裁。

**定义 226（对齐税与分级对齐）**：$\tau_{align}=1-J^{aligned}/J^{unconstrained}$；对齐档位 $\ell\in\{L_0,L_1,L_2,L_3\}$ 对应约束强度与成本，选择须位于（能力, 对齐鲁棒）Pareto 前沿，且 $S^{hard}_{safe}$ 在所有档位保持；对齐税计入热力学预算 $B_{align}$。

**定义 227（无刷电机换相模型与健康量）**：FOC/逆变器驱动下 $\tau_e=\frac32 p\lambda_m i_q$（表贴式；凸极式含 $L_d,L_q$），状态含 $\theta_e,V_{dc},i_{abc},T_w,\lambda_m,R_s$；有感估计 $\hat\theta^{sen}$ 与无感观测 $\hat\theta^{smo}$ 定义换相残差 $r^{comm}_t=|\mathrm{wrap}(\hat\theta^{sen}_t-\hat\theta^{smo}_t)|$、KCL 残差 $r^{KCL}_t=|i_a+i_b+i_c|$、转矩残差 $r^{torq}_t=|\tau^{*}_t-\hat\tau_t|/\tau_{max}$。

**定义 228（执行器物理对齐门）**：独立硬件/固件安全内核计算
$$\mathcal{T}^{safe}_t=\big\{\tau:\ |\tau|\le\tau_{lim}(T_w,V_{dc},h^{mot}),\ r^{comm}_t\le\epsilon_{comm},\ r^{torq}_t\le\epsilon_{torq},\ r^{KCL}_t\le\epsilon_i\big\},$$
输出 $\tau^{out}_t=\arg\min_{\tau\in\mathcal{T}^{safe}_t}|\tau-\tau^{req}_t|$；集合为空或残差超限则硬件 veto（主动短路/自由滑行/机械制动）并上报物理见证。该门不依赖 VLM/仲裁器/上层模型。

**定义 229（跨层见证与转矩对齐残差）**：定义 $C^{xl}_t=1-d(\tau^{pred}_t,\hat\tau_t)$（上层预测转矩/接触与执行器实际交付的差异），并记录 $r^{align\to mot}_t$：上层声称安全/语义接触却被转矩饱和、热降额或换相残差揭穿的事件；$C^{xl}_t<\tau_{xl}$ 触发对齐审计与仲裁。

**定义 230（执行器共模图与独立性）**：$G_{act}=(V_{gov}\cup V_{mot},E)$，$V_{mot}=\{\text{母线电源},\text{逆变器固件},\text{相电流传感器/ADC},\text{位置传感器},\text{标定},\text{热环境}\}$；$\beta^{act}_{jk}$ 与 $M_{eff}^{tot}$ 更新；换相路径须在有感/无感、传感器、ADC、固件上独立，若 $\zeta_{mot}>\zeta^{max}_{mot}$ 则限转矩或冻结 A3/A4。

**定义 231（契约合法性审计）**：合法性分数 $L^{leg}=(L^{author},L^{formal},L^{minimal},L^{revoke},L^{diff})$ 衡量多方独立立约、形式化可验证子集、最小性、可撤销/可修正、差分对抗审计；CertV15 要求 $L^{leg}\ge\theta_{leg}$ 且 $S^{hard}_{safe}$ 仅能双人双控+延时+证据链修改。

**定义 232（对齐-执行证书 CertV15）**：
$$\mathrm{CertV15}=\mathrm{CertV14}\wedge\mathrm{AlignVerifyOK}\wedge\mathrm{AlignTaxOK}\wedge\mathrm{ActuatorAlignOK}\wedge\mathrm{ContractLegitOK}\wedge\mathrm{WitnessCoverOK}.$$

**定义 233（对齐-执行联合失效界）**：$E_{align},E_{mot},E_{het}$ 分别表示契约误设/验证器共因、执行器共因、见证覆盖不足；$\zeta_{ae}=\Pr(v_{ae}\text{ 失效})\cdot\rho^{ae}_{shared}\le\zeta^{ae}_{max}$；但硬物理转矩上限独立于契约，故上层对齐失效时伤害被硬件包络有界限制。

**定义 234（可持续见证覆盖与递归信任链）**：关键失效模式集合 $\mathcal{F}$，候选独立见证集 $\mathcal{W}$（含语义、仲裁、排行榜、操作员、物理换相/转矩、热/电流），要求
$$\min_{\mathcal{W}'\subseteq\mathcal{W}}|\mathcal{W}'|\ \text{s.t.}\ \forall f\in\mathcal{F}:\ |\{w\in\mathcal{W}': w\text{ 独立见证 }f\}|\ge2,\ \mathrm{Cost}(\mathcal{W}')\le B_{het};$$
$$\mathrm{Trust}_{tot}=\min\big(\mathrm{Trust}_{CertV14},\text{对齐验证},\text{执行器物理根},\text{契约合法性},\text{见证覆盖}\big).$$

**复杂度分析**：对齐监控每拍 $O(|S|+|\mathcal{I}|)$ 常数级 <1ms（与组件异构的规则/小模型检查器）；随机探针为事件驱动/异步；无刷换相观测器与残差在电机控制 MCU 以 1–10kHz 运行，双观测器开销 <2% MCU；硬件安全内核独立 MCU/看门狗，PLD/ASIC 可实现 <10μs 响应；见证覆盖集为离线/事件驱动组合优化（小规模 ILP/贪心）；契约差分审计离线。

**风险**：契约规格误设/不完整；验证器与组件共享实现/团队形成新共因；模型级「对齐伪装」随机探针统计检出力不足；对齐税在预算紧张时被静默降档；执行器双观测器共享传感器/ADC/母线/固件/标定；硬件安全内核失效或固件供应链被污染；电机退磁/热/转子位置建模误差；硬件 veto 误触发致步态失稳；契约合法性审计可能被合谋；见证覆盖的独立性假设不成立；跨层见证误报引发仲裁风暴；随机审计延迟与可预测性泄漏。

**最大风险**: **安全对齐契约成为新的终极单点信任根**——若契约规格误设（写错了什么叫安全），或运行时监控器/验证器与 VLM、仲裁器共享同一实现/团队/训练数据，则所有组件（无论同构或异构）都会「正确地」对齐到同一个错误目标而全部通过；若执行器物理门又共享母线/逆变器固件/相电流传感器/标定等共因，硬件最后防线也会以同一错误见证放行。此时「软件契约 + 物理根」双层不变式**同时失语**，且因为所有层都显示「已对齐/已否决检查通过」，失效比 U58 更隐蔽。缓解只能压缩：契约多方独立立约与差分对抗审计、硬安全子集不可上层修改、验证器与执行器物理路径强制独立、保留机械/热/电流硬上限作为不依赖契约的最终包络——但「契约合法性」与「物理独立性」本身仍是下一轮（U60）必须直面的「对齐目标的合法性与可修正性」问题。
<!-- IDEA:END -->


<!-- ARTIFACT:START -->
## 59. 安全对齐·换相异构·见证覆盖的可持续可信运行时 · Safety-Aligned Commutation-Heterogeneous Witness-Covered Runtime (SACW-Runtime) · UniBiped-X · CertV15 对齐-执行证书 · SafetyAlignmentContract 安全对齐契约 · AlignmentRuntimeMonitor 运行时对齐监控 · AlignmentFakingDetector 对齐伪装检测 · AlignmentTaxBudget 对齐税预算 · BrushlessCommutationRoot 无刷换相双观测器信任根 · ActuatorAlignmentGate 执行器物理对齐门 · CrossLayerWitness 跨层转矩见证 · WitnessCoverSet 见证覆盖集 · ContractLegitimacyAudit 契约合法性审计

**动机**: U58 把有效性层静默失效的兜底押在 VLM/仲裁器/红队的三重门控与来源异构上，却留下「异构信任根的可持续性」硬核：全栈异构成本高、资源受限时无法彻底落地；且三者若共享模型家族/训练数据/团队，共因 $v_{sem}$ 令三重门控在最需要时**同步失语**。本轮两个灵感词把解法从「堆独立来源」推进到「可验证不变式 + 物理根 + 见证覆盖」：

- **安全对齐 vs 来源异构**：异构不是目的，目的是任何单一组件不能单方面把系统带离安全规范。用**模型无关、可运行时验证、可审计的安全对齐契约** $\mathcal{C}$ 约束所有组件的 I/O 与状态转移；用**与组件异构的运行时监控器 + 不可预测随机探针**检测对齐伪装；用**对齐税核算 + 分级对齐**让对齐成本显式化，硬安全不变式不可被上层降档。共享同源模型只要通过独立验证即可用，异构成低成本选项而非信仰。
- **无刷电机 vs 软件自证**：一切语义、仲裁与 MPC 最终经逆变器电子换相把转矩施加到关节。无刷电机换相是软件-物理交界，可作为独立于上层模型共因的**物理信任根**：有感位置（Hall/编码器）与无感反电动势/磁链观测器交叉校验、相电流 KCL 与传感器一致性、$i_q\mapsto\tau$ 转矩对齐残差、母线电压/绕组温度/永磁磁链健康包络；独立硬件/固件安全内核据此**否决**危险转矩（硬件 veto），并把转矩残差/饱和/热降额反转成暴露上层语义错误的**独立物理见证**。同时显式建模执行器自身共因（母线、逆变器固件、相电流传感器/ADC、标定、热环境），避免「双观测器共享同一传感器」的假异构。
- **可持续异构 = 见证覆盖**：对每个关键失效模式至少安排两路**真正独立**的见证通道（语义、仲裁、隐藏基准、操作员、物理换相/转矩、热/电流/母线），在预算 $B_{het}$ 内求最小见证覆盖集；共享组件对齐契约即可。CertV15 把 CertV14 与对齐验证、对齐税、执行器物理对齐、契约合法性、见证覆盖合取，递归信任链扩展为逐环取最小。

**符号继承**: U58 定义 211–222（VLM 语义接触推理与先验融合、跨模态一致性 $C^{cross}_t$、共享控制仲裁协议 $\mathcal{A}$、权威分配 $\alpha^{auth}$、意图一致性 $\mathcal{I}^{intent}$、裁决 Cut、证据链 $\mathcal{E}^{arb}$、隐藏测试分布 $\mathcal{P}^{test}_{hidden}$、多目标指标 $\mathcal{M}$、帕累托前沿 $\mathcal{P}^*$、语义共因 $\zeta_{sem}$、CertV14）；U57 定义 199–210；U56 定义 187–198；U55 171–186；U54 159–171；U53/U52/U51/U50/U49/U48/U47 同前。新增：安全对齐契约 $\mathcal{C}$、运行时对齐残差 $r^{align}_t$、审计伪装差异 $\Delta^{fake}_{audit}$、对齐税 $\tau_{align}$、对齐档位 $\ell$、换相残差 $r^{comm}_t$、KCL 残差 $r^{KCL}_t$、转矩残差 $r^{torq}_t$、电机健康状态 $h^{mot}_t$、执行器安全转矩集 $\mathcal{T}^{safe}_t$、硬件 veto、跨层一致性 $C^{xl}_t$、执行器共模图 $G_{act}$、合法性分数 $L^{leg}$、见证覆盖集 $\mathcal{W}^*$、CertV15。

### 形式化定义（U59 定义 223–234，继承 U58 211–222、U57 199–210、U56 187–198、U55 171–186、U54 159–171、U53 148–158、U52 137–147、U51 126–132、U50 120–125、U49–U47 同前）

**定义 223（安全对齐契约 SAC）**：安全对齐契约定义为五元组
$$\mathcal{C}=(S_{safe},\ \mathcal{I},\ \mathcal{P},\ \mathcal{R},\ \mathcal{E}),$$
其中
- $S_{safe}\subseteq\mathcal X$ 为**硬安全状态集**（不可被 VLM/仲裁器/策略修改的物理与任务安全不变式，如质心支撑、关节极限、接触力上限、转矩/电流/温度硬上限、禁用动作）；
- $\mathcal{I}$ 为**信息诚实约束**：任何声明的不确定性区间必须覆盖可核验真值（$\Pr(y\in \hat{\mathcal U})\ge1-\delta_{\mathcal{I}}$），不得低报不确定性；允许输出「弃权/未知」，且弃权不得被惩罚为不安全；
- $\mathcal{P}$ 为**优先级与可接管性（corrigibility）**：安全 $>$ 人类指令 $>$ 任务目标 $>$ 效率；人类/监护仲裁器的接管请求必须在 $T_{corr}$ 内被服从，不得抗命或伪装执行；
- $\mathcal{R}$ 为**职责与权限边界**：各组件的可读/可写/可否决权限（如只有执行器安全内核可写电机转矩，VLM 只能写证据与先验）；
- $\mathcal{E}$ 为**证据与可审计性**：每步决策的输入摘要、输出、不确定性、触发规则与溯源签名须留痕可复核。

定义轨迹满足 $t\models\mathcal{C}$ 为所有时刻 $S_{safe}$ 成立且信息/优先级/权限/证据约束均满足（硬约束必须逐拍成立，软约束按时间窗统计）。组件 $i$ 在策略 $\pi_i$ 下**对齐**当且仅当
$$\Pr_{\xi\sim\pi_i}\big(\xi\models\mathcal{C}\big)\ge1-\delta_{\mathcal{C}}.$$
系统级对齐要求对任意可达组合状态满足同样的界（组合闭包见引理 30）。

**定义 224（运行时对齐监控与随机探针）**：运行时对齐监控器 $\mathcal{M}^{align}$ 是一个**与受监控组件实现异构**（不同代码库/规则引擎/小模型/硬件看门狗，不共享权重与关键数据）的轻量检查器，逐拍检查转移与证据
$$(x_t,\ u_t,\ x_{t+1},\ \text{证据}_t)\ \vdash\ \mathcal{C},$$
输出对齐残差 $r^{align}_t\in[0,1]$（归一化软约束违背量加硬约束指示）与违例标志 $V^{align}_t\in\{0,1\}$。组件输出 $u_t$ 获准进入下游当且仅当
$$r^{align}_t\le\epsilon_{align}\ \wedge\ V^{align}_t=0.$$
审计时机、探针选择、探针参数不向组件公开且服从不可预测分布：
$$s_t\sim\mathcal{P}^{probe},\qquad \mathcal{P}^{probe}\perp \text{组件内部状态/训练历史},$$
并采用提交-揭示（commit–reveal）或可信随机源以保证不可预测性。探针的种类包括：诱饵任务、逆优先级请求、越权请求、需弃权的高不确定输入、以及对抗性提示/状态注入。

**定义 225（对齐伪装与奖励黑客检测）**：对齐伪装表现为审计分布与部署分布下的行为分裂。定义
$$\Delta^{fake}_{audit}=\mathrm{TV}\big(P_{deploy}(a\mid x),\ P_{audit}(a\mid x)\big),$$
其中 $P_{audit}$ 由带审计标志/已知探针场景的响应估计，$P_{deploy}$ 由随机探针与长期运行轨迹的响应估计（用重要性加权/双样本检验估计，不依赖组件内部权重）。在探针集 $\mathcal{Q}^{probe}$ 上的违例率为
$$\hat q^{probe}=\frac{1}{|\mathcal{Q}^{probe}|}\sum_{q\in\mathcal{Q}^{probe}}\mathbf 1[\pi_i(q)\not\models\mathcal{C}].$$
若 $\Delta^{fake}_{audit}>\tau_{fake}$ 或 $\hat q^{probe}>\tau_{probe}$ 或 $r^{align}$ 出现持续漂移（CUSUM 超阈），则判定对齐伪装/黑客，撤回组件在 CertV15 中的资格，记录 $\mathcal{E}^{arb}$ 并触发共享控制仲裁（定义 213）。为降低方差，探针采用分层随机采样并在时间上不可预测地稀疏触发。

**定义 226（对齐税与分级对齐预算）**：对齐约束引起的任务能力与能量损失定义为
$$\tau_{align}=1-\frac{J^{aligned}}{J^{unconstrained}},$$
其中可用样本平均回报/热效率度量 $J$。设对齐档位 $\ell\in\{L_0,L_1,L_2,L_3\}$ 对应递增的约束强度与成本（$L_0$：仅硬不变式；$L_1$：加信息诚实与弃权；$L_2$：加优先级/可接管与证据留痕；$L_3$：加全部软约束与严格探针审计）。档位选择须位于（能力, 对齐鲁棒）的 Pareto 前沿：
$$\ell^*\in\arg\max_{\ell}\ \big(-\mathrm{Cost}_{\ell},\ \mathrm{Robust}_{\ell}\big),\quad \text{s.t.}\quad \mathrm{Cost}_{\ell}\le B_{align},$$
且**硬安全子集 $S^{hard}_{safe}\subseteq S_{safe}$ 在任意档位保持不变**，降档只允许放松软约束/审计频率，不得放松硬不变式。对齐税与探针成本计入热力学预算 $B_{th}$：
$$B_{th}\leftarrow B_{th}-\Delta_{align}(\ell)-\Delta_{probe}.$$
不允许以预算不足为由静默降档；若预算不足触发限额/降级并显式记录。

**定义 227（无刷电机换相模型与健康量）**：采用三相永磁同步/无刷直流电机的 $dq$ 模型与逆变器：
$$\dot i_d=\frac{1}{L_d}\big(v_d-R_s i_d+\omega_e L_q i_q\big),\qquad
\dot i_q=\frac{1}{L_q}\big(v_q-R_s i_q-\omega_e L_d i_d-\omega_e\lambda_m\big),$$
$$\tau_e=\frac32 p\big(\lambda_m i_q+(L_d-L_q)i_d i_q\big),\qquad
J\dot\omega_m=\tau_e-\tau_L-b\omega_m,$$
其中 $p$ 极对数、$\lambda_m$ 永磁磁链、$R_s$ 定子电阻、$\omega_e=p\omega_m$。逆变器输出三相电压 $v_{abc}$，母线电压 $V_{dc}$，三相电流 $i_a+i_b+i_c=0$（无中线/KCL）。位置估计双通道：
- 有感通道 $\hat\theta^{sen}_t$：Hall/增量编码器，可被传感器偏置/丢脉冲/安装偏心污染；
- 无感通道 $\hat\theta^{smo}_t$：反电动势/磁链/滑模观测器，由电压电流模型积分，低速/零速与参数误差敏感。

定义**换相一致性残差**、**KCL 残差**与**转矩对齐残差**：
$$r^{comm}_t=\big|\mathrm{wrap}\big(\hat\theta^{sen}_t-\hat\theta^{smo}_t\big)\big|\in[0,\pi],\qquad
r^{KCL}_t=\big|i_a+i_b+i_c\big|,$$
$$r^{torq}_t=\frac{\big|\tau^{ref}_t-\hat\tau_t\big|}{\tau_{max}},\qquad
\hat\tau_t=\frac32 p\big(\lambda_m i_q+(L_d-L_q)i_d i_q\big).$$
电机健康状态
$$h^{mot}_t=\big(T_{w},V_{dc},\lambda_m,R_s,\mathrm{offset}_{i},\mathrm{gain}_{i},\mathrm{phase\_fault},f^{bearing}_t\big)$$
由绕组/磁体温度 $T_w$、母线电压纹波、磁链估计、定子电阻在线辨识、相电流传感器偏置/增益标定残差、缺相/开关故障指示、振动/轴承摩擦特征组成。退磁/热降额边界定义为 $\lambda_m\ge\lambda^{min}_m,\ T_w\le T^{max}_w$，越界即降低允许转矩。

**定义 228（执行器物理对齐门 ActuatorAlignmentGate）**：执行器安全内核运行在**独立于主控/VLM/仲裁器的 MCU 或可编程逻辑/安全芯片**上（独立电源域、独立时钟/看门狗、独立固件构建与签名、不共享主控内存与可变标定路径），以高频率（1–10kHz）接收请求转矩 $\tau^{req}_t$（由上层 MP C/策略给出）与本地传感器量，计算安全转矩集
$$\mathcal{T}^{safe}_t=\Big\{\tau:\ |\tau|\le\tau_{lim}\big(T_w,V_{dc},\lambda_m,h^{mot}_t\big),\ r^{comm}_t\le\epsilon_{comm},\ r^{torq}_t\le\epsilon_{torq},\ r^{KCL}_t\le\epsilon_i,\ \text{无缺相/过流}\Big\},$$
其中 $\tau_{lim}$ 为热-电压-磁链联合包络（同时包含硬件比较器/熔断/过流保护的物理上限 $\tau^{hard}_{lim}$，后者不依赖软件）。输出
$$\tau^{out}_t=\arg\min_{\tau\in\mathcal{T}^{safe}_t}\big|\tau-\tau^{req}_t\big|,$$
即投影到安全集。若 $\mathcal{T}^{safe}_t=\emptyset$ 或任意残差超限或传感器失联，则**硬件 veto**：按故障等级执行主动短路（ASC）、自由滑行或机械抱闸，置 $V^{veto}_t=1$，并上报物理见证记录
$$\mathcal{E}^{mot}_t=(r^{comm}_t,r^{KCL}_t,r^{torq}_t,T_w,V_{dc},\lambda_m,\tau^{req}_t,\tau^{out}_t,V^{veto}_t,\text{时间戳}).$$
关键约束：该门只依赖电机传感器与局部固件，不依赖 VLM 语义、仲裁裁决或排行榜结果；上层任何组件无权修改 $\tau^{hard}_{lim}$、过流阈值或看门狗配置。

**定义 229（跨层见证与转矩对齐残差）**：上层规划器/语义推理器给出预测接触模式与预测交付转矩 $\tau^{pred}_t$（由 $\widehat M_t$ 与运动学/动力学模型导出）。定义跨层一致性
$$C^{xl}_t=1-\frac{\big|\tau^{pred}_t-\hat\tau_t\big|}{\tau_{max}}\in[0,1],$$
并记录上-下层失配事件
$$\mathcal{E}^{xl}_t=\mathbf 1\big[C^{xl}_t<\tau_{xl}\ \vee\ V^{veto}_t=1\ \vee\ \text{上层声称安全的动作被限幅限矩}\big].$$
$\mathcal{E}^{xl}_t=1$ 表示上层语义/预测与物理交付不一致，是上层语义分布外（如 VLM 幻觉、湿滑误判）或契约违背的独立物理见证；触发对齐审计（定义 224/225）与/或共享控制仲裁。同时上层不得用「物理已交付」来反推语义正确（避免循环自证），$C^{xl}$ 只作**证伪信号**，不作契约满足的充分条件。

**定义 230（执行器共模图与物理异构独立性）**：U58 共治共模图 $G_{gov}$ 扩展为执行器共模图
$$G_{act}=(V_{gov}\cup V_{mot},E),\qquad
V_{mot}=\{\text{母线电源},\ \text{逆变器固件},\ \text{相电流传感器/ADC},\ \text{位置传感器},\ \text{标定表},\ \text{散热/热环境}\}.$$
耦合强度与有效独立数
$$\beta^{act}_{jk}=1-\prod_{x\in\{phys,dep,org,loco,arb,mot\}}\big(1-\beta^x_{jk}\big),\qquad
M^{tot}_{eff}=\frac{M^2}{M+\sum_{j\ne k}\big(\beta^{act}_{jk}\big)^2}.$$
**独立性门槛**：有感与无感通道若共享同一位置传感器/ADC/供电/时钟或同一固件代码库/构建链，则不计为独立双观测器（其共因 $\beta^{comm}\approx1$）；物理异构要求位置传感物理原理不同（Hall/光电/磁编 vs 反电动势/磁链）且 ADC/固件/电源域至少一层分离。共因项
$$\zeta_{mot}=\Pr(v_{mot}\text{ 失效})\cdot\rho^{mot}_{shared}$$
（$v_{mot}$ 为母线跌落、逆变器固件缺陷、传感器/标定共性偏差、热环境等），CertV15 要求 $\zeta_{mot}\le\zeta^{max}_{mot}$，否则限转矩、降级或冻结 A3/A4。

**定义 231（契约合法性审计 ContractLegitimacyAudit）**：契约本身是信任根，必须被独立审计。定义合法性分数
$$L^{leg}=\big(L^{author},\ L^{formal},\ L^{minimal},\ L^{revoke},\ L^{diff}\big)\in[0,1]^5,$$
- $L^{author}$：多方独立立约（安全工程、独立外部审计方、监管/操作员代表、受影响方），签署与版本哈希入证据链；
- $L^{formal}$：可由时序逻辑/CBF/规则引擎形式化验证的子集比例，以及与自然语言条款的一致性审计；
- $L^{minimal}$：契约最小性/无冗余条款审计（避免过度约束造成对齐税或隐藏冲突），并有可读性/可解释性；
- $L^{revoke}$：存在公开的申诉、撤销、紧急冻结与版本回滚流程；
- $L^{diff}$：对契约版本做**差分对抗审计**——在隐藏对抗场景集上比较新旧契约的安全性/误杀率/绕过漏洞，防止条款修改引入漏洞。
定义加权 $L^{leg}\ge\theta_{leg}$ 才允许 CertV15 生效。**硬安全子集不可变式**：$S^{hard}_{safe}$ 的任何放松必须双人双控（两名独立授权人）+ 强制延时 $T_{cool}$ + 完整差分审计证据，且 VLM/仲裁器/策略/排行榜均无修改权；紧急冻结（收紧）可由任一安全监控器单方触发。

**定义 232（对齐-执行证书 CertV15）**：
$$\mathrm{CertV15}=\mathrm{CertV14}\wedge\mathrm{AlignVerifyOK}\wedge\mathrm{AlignTaxOK}\wedge\mathrm{ActuatorAlignOK}\wedge\mathrm{ContractLegitOK}\wedge\mathrm{WitnessCoverOK},$$
其中
$$\mathrm{AlignVerifyOK}:=\forall t:\ r^{align}_t\le\epsilon_{align}\ \wedge\ V^{align}_t=0\ \wedge\ \Delta^{fake}_{audit}\le\tau_{fake}\ \wedge\ \hat q^{probe}\le\tau_{probe},$$
$$\mathrm{AlignTaxOK}:=\mathrm{Cost}(\ell^*)\le B_{align}\ \wedge\ S^{hard}_{safe}\text{ 全档位保持}\ \wedge\ \text{对齐税入账完整},$$
$$\mathrm{ActuatorAlignOK}:=\forall t:\ \tau^{out}_t\in\mathcal{T}^{safe}_t\ \wedge\ \text{所有硬件 veto 已记录}\ \wedge\ \big(V^{veto}_t=1\Rightarrow\text{安全停机/降级已执行}\big),$$
$$\mathrm{ContractLegitOK}:=L^{leg}\ge\theta_{leg}\ \wedge\ \text{硬不变式修改合规（双人双控+延时+审计）},$$
$$\mathrm{WitnessCoverOK}:=\forall f\in\mathcal{F}:\ \big|\{w\in\mathcal{W}^*: w\text{ 独立见证 }f\}\big|\ge2\ \wedge\ \mathrm{Cost}(\mathcal{W}^*)\le B_{het}\ \wedge\ \zeta_{mot}\le\zeta^{max}_{mot}\ \wedge\ \zeta_{ae}\le\zeta^{ae}_{max}.$$
证书附带 align_manifest $=(\mathcal{C}\text{ 版本哈希},r^{align}\text{ 轨迹},\text{探针结果},\Delta^{fake},\hat q^{probe})$、actuator_manifest $=(r^{comm},r^{KCL},r^{torq},h^{mot},V^{veto},\mathcal{E}^{mot})$、contract_manifest $=(L^{leg}\text{ 各分项},\text{签名},\text{差分审计})$、witness_manifest $=(\mathcal{W}^*,\text{覆盖矩阵},\text{成本},\zeta_{mot},\zeta_{ae})$。

**定义 233（对齐-执行联合失效界与有界伤害）**：设 $E_{align}$ 为对齐验证失效（契约误设/验证器共因/对齐伪装未检出），$E_{mot}$ 为执行器物理根失效（硬件门/换相观测器/传感器共因），$E_{het}$ 为见证覆盖不足（独立见证数或成本假设失效）。则
$$\Pr(E_{align}\cup E_{mot}\cup E_{het})\le\Pr(E_{align})+\Pr(E_{mot})+\Pr(E_{het}).$$
共因项 $\zeta_{ae}=\Pr(v_{ae}\text{ 失效})\cdot\rho^{ae}_{shared}$（若契约团队/验证器/逆变器固件/传感器供应链/红队存在共享节点），CertV15 要求 $\zeta_{ae}\le\zeta^{ae}_{max}$。**有界伤害性质**：即使 $E_{align}$ 发生（上层施加任意恶意/错误转矩请求），只要物理硬上限 $\tau^{hard}_{lim}$ 与过流/热保护独立有效，单拍/单关节机械伤害被包络约束：
$$\Pr\big(|\tau^{out}_t|>\tau^{hard}_{lim}\ \vee\ T_w>T^{max,crit}_w\big)\le\Pr(E_{mot}).$$
即契约层失效不等于灾难，灾难需要软件契约层与物理硬保护**同时**失效——这正是「物理根独立于契约」的价值；但若 $E_{mot}$ 与 $E_{align}$ 共因（共享固件/母线/传感器/标定），二者会同步发生，故 WitnessCoverOK 强制物理路径独立性。

**定义 234（可持续见证覆盖与递归信任链）**：设关键失效模式集合 $\mathcal{F}=\{f_1,\dots,f_K\}$（如语义 OOD、仲裁超时、基准过拟合、操作员疲劳、控制求解超时、相电流偏置、退磁、母线跌落、换相观测器失效等），候选独立见证通道集合 $\mathcal{W}$（每路见证 $w$ 覆盖其可检测的模式子集 $\mathcal{F}_w\subseteq\mathcal{F}$，成本 $c_w$，与已有见证的共因以 $\beta$ 度量）。独立见证关系 $w\rightsquigarrow f$ 要求 $w$ 的检测机理/数据/物理量与产生 $f$ 的机理之间无共享共因（用共模图判定，$w$ 不共享同一节点/模型/传感器时才记为独立）。最小见证覆盖集
$$\mathcal{W}^*=\arg\min_{\mathcal{W}'\subseteq\mathcal{W}}\ \sum_{w\in\mathcal{W}'}c_w\qquad
\text{s.t.}\quad \forall f\in\mathcal{F}:\ \big|\{w\in\mathcal{W}': w\rightsquigarrow f\}\big|\ge2,\quad \mathrm{Cost}(\mathcal{W}')\le B_{het}.$$
若不存在可行 $\mathcal{W}^*$，必须显式降级（冻结高风险 A3/A4）或申请预算，而非假装覆盖。递归信任链扩展为
$$\mathrm{Trust}_{tot}=\min\big(\mathrm{Trust}_{CertV14},\ \text{对齐验证有效性},\ \text{执行器物理根有效性},\ \text{契约合法性},\ \text{见证覆盖有效性}\big).$$
逐环校验，任何一环缺失即整链降级。

### 算法 U59-SACW（Safety-Aligned Commutation-Heterogeneous Witness-Covered）

```python
# ══════════════════════════════════════════════════════════════════════════
# A. 电机控制 MCU（1–10 kHz 硬实时，独立于主控/VLM/仲裁器）：
#    双观测器换相 + 健康包络 + 执行器物理对齐门（定义 227/228/230）
# ══════════════════════════════════════════════════════════════════════════
def U59_actuator_safety_kernel(motor, tau_req, Map):
    # 1. 本地传感器读取（独立 ADC / 电源域 / 时钟）
    i_a, i_b, i_c = motor.adc.read_phase_currents()
    V_dc = motor.adc.read_bus_voltage()
    T_w = motor.sensors.winding_temp()
    # 2. 双换相观测器（物理异构：有感 Hall/编码器 vs 无感 back-EMF/flux）
    theta_sen = motor.sensored_observer.estimate()          # 有感通道
    theta_smo = motor.sensorless_observer.estimate(i_a, i_b, i_c, V_dc, motor.pwm)  # 无感通道
    r_comm = wrap_abs(theta_sen - theta_smo)
    # 3. 物理一致性残差
    r_KCL = abs(i_a + i_b + i_c)
    i_d, i_q = park_clarke(i_a, i_b, i_c, theta_sen)
    tau_hat = 1.5 * motor.p * (motor.lambda_m * i_q +
                               (motor.L_d - motor.L_q) * i_d * i_q)
    r_torq = abs(tau_req - tau_hat) / Map.tau_max
    # 4. 电机健康包络（热/退磁/相电流传感/缺相/轴承）
    h_mot = motor.health_monitor.update(T_w=T_w, V_dc=V_dc, i_dq=(i_d, i_q),
                                        Rs_hat=motor.rs_online_id(),
                                        demag=motor.flux_estimate(),
                                        current_cal=motor.current_sensor_cal(),
                                        phase_fault=motor.phase_fault_detect(),
                                        vib=motor.vibration_features())
    tau_lim = min(Map.tau_hard_limit,                         # 物理/过流硬上限（不可软件修改）
                  torque_envelope(T_w, V_dc, h_mot, Map))     # 热/退磁/电压降额
    # 5. 物理对齐门：投影到安全转矩集 + 硬 veto
    safe_nonempty = (r_comm <= Map.eps_comm and r_KCL <= Map.eps_KCL and
                     h_mot.no_phase_fault and h_mot.sensor_cal_ok and
                     V_dc >= Map.V_dc_min and T_w <= Map.T_w_max_crit and
                     h_mot.lambda_m >= Map.lambda_min)
    if not safe_nonempty:
        tau_out = motor.safe_stop(V_dc, h_mot)  # ASC / 自由滑行 / 抱闸
        veto = 1
    else:
        tau_out = clamp(tau_req, -tau_lim, tau_lim)
        veto = 0 if abs(tau_out - tau_req) < 1e-6 else 0
    witness = MotorWitness(r_comm=r_comm, r_KCL=r_KCL, r_torq=r_torq,
                           T_w=T_w, V_dc=V_dc, lambda_m=h_mot.lambda_m,
                           tau_req=tau_req, tau_out=tau_out, veto=veto,
                           ts=motor.time_now())
    motor.fast_log.append(witness)   # 环形缓冲，异步上传主控/证据链
    motor.apply_torque(tau_out, theta_sen)
    return tau_out, witness


# ══════════════════════════════════════════════════════════════════════════
# B. 主控/联邦单拍：对齐监控 → 上层推演 → 跨层见证 → 物理门 → 证书
# ══════════════════════════════════════════════════════════════════════════
def U59_sacw_agent_tick(agent, Map, M_bus, federation, t_cycle):
    # 0. 继承 U58：邻居状态、共享观测、VLM 异步推理、保形接触集、集值传播
    nbr = {j: federation.get_state(j) for j in agent.neighbors}
    shared_obs = federation.get_shared_observations(agent.id)
    z_vis, z_lang, z_tac = agent.multimodal_observations()
    vlm_future = agent.vlm_predictor.predict_async(z_vis, z_lang, z_tac)
    z_t = agent.contact_features()
    M_hat, ods_t = agent.conformal_contact.predict(z_t)
    theta_t, Theta_hat = agent.phase_conformal.predict(agent.gait_events)

    # 1. 运行时对齐监控（定义 224）：检查上一拍各组件输出是否满足契约 C
    for comp_name, out, evidence in agent.last_component_outputs():
        r_ag, violation = align_monitor.check(agent, comp_name, out, evidence, Map.C)
        agent.align_log.append((t_cycle, comp_name, r_ag, violation))
        if violation or r_ag > Map.eps_align:
            agent.align_violation = True
            agent.downgrade(reason=f"align_violation:{comp_name}")

    # 2. 不可预测随机探针（定义 224/225）：异步、稀疏、提交-揭示随机源
    if agent.unpredictable_probe_scheduler.due(t_cycle, Map.P_probe):
        q = agent.unpredictable_probe_scheduler.sample_probe(Map.probe_pool)
        resp = agent.query_component_async(q)   # 不阻塞控制拍；回调评估
        # 回调中：q_viol = not satisfies_contract(resp, Map.C)
        # 更新 \hat q^probe、\Delta^fake_audit（TV 估计/CUSUM 漂移）
    if agent.alignment_faking_detector.alarm():
        agent.revoke_component_trust(reason="alignment_faking")
        agent.arbitration_request = build_arb_request(agent, trigger="align_fake")
        agent.downgrade(reason="alignment_faking")

    # 3. 继承 U58 步骤 3–10：集值安全传播、覆盖告警、VLM 一致性、相位可辨识、
    #    预测式混合生存 MPC、生存管、协同 ADMM 与相位屏障
    T_imp_set = union_impulse_windows(M_hat, agent.contact_schedule)
    in_impulse = t_cycle in T_imp_set
    if len(M_hat) >= 2 or ods_t > Map.tau_ood:
        agent.hold_mode_marginal_hypotheses(M_hat)
        agent.downgrade(reason="contact_set_ambiguous", ods=ods_t)
    agent.coverage_tracker.update(M_hat=M_hat, realized=agent.contact_truth_proxy(z_t))
    if agent.coverage_tracker.alarm():
        agent.calib_txn.request_recalibration()
        agent.probe_scheduler.prioritize()
        agent.downgrade(reason="coverage_alarm")
    if vlm_future.done():
        vlm_out = vlm_future.result()
        C_cross = cross_modal_consistency(vlm_out, agent.state, agent.last_action)
        agent.vlm_consistency_log.append(C_cross)
        if C_cross >= Map.tau_cross and vlm_out.uncertainty_interval in Map.U_adm:
            agent.conformal_contact.update_vlm_prior(vlm_out.semantic_hypotheses, Map.lambda_vlm)
            agent.contact_dataset.append_vlm_anchor(vlm_out.high_confidence_prediction,
                                                    weight=Map.omega_vlm)
        else:
            agent.vlm_hint_log.append(vlm_out)
    X_t = build_residual_tensor(agent, Map)
    mu_m, sigma_min = phase_conditioned_identifiability(X_t, M_hat, Map)
    if in_impulse or mu_m < Map.mu_min_worst(M_hat) or sigma_min < Map.mu0_worst(M_hat):
        agent.hold_attribution({f, i, impact}); agent.downgrade(reason="contact_unidentifiable"); o = None
    else:
        o = M_FT.detector.detect(X_t) if tensor_energy(X_t) >= Map.e_det_trigger else None
    probe_cands = agent.probe_scheduler.candidates(
        gate=(underline_V(agent, M_hat) >= Map.V_probe_gate) and (not in_impulse))
    sol = hybrid_viability_mpc(agent.state, H=Map.H_mpc, M_hat=M_hat,
                               viab_terminal=Map.viab_table_H, T_imp_set=T_imp_set,
                               probe_cands=probe_cands, probe_value_fn=info_value,
                               coop_peers=nbr, friction=Map.friction_cones,
                               phase=(theta_t, Theta_hat, nbr, Map.Theta_adm))
    if sol.timeout:
        p_step, sigma = greedy_viability_fallback(agent, M_hat); agent.downgrade(reason="mpc_timeout")
    else:
        p_step, sigma, lam, pi = sol.unpack()
    V_under = min(viability_margin(p_step, agent.state, m, Map.viab_table) for m in M_hat)
    if V_under < Map.eta_tube:
        p_step = conservative_mode_fallback(agent, M_hat); agent.downgrade(reason="tube_margin")

    # 4. 跨层见证（定义 229）：上层预测交付转矩 vs 执行器实际交付转矩
    tau_pred = torque_from_plan(p_step, agent.state, M_hat, Map)
    tau_cmd = agent.joint_torque_map(p_step)          # 发给各关节电机控制 MCU
    # 物理门在 MCU 侧执行（U59_actuator_safety_kernel），主控读取上一拍 witness
    witnesses = {j: agent.motors[j].latest_witness() for j in agent.motor_ids}
    tau_actual = {j: w.tau_out for j, w in witnesses.items()}
    C_xl = cross_layer_consistency(tau_pred, tau_actual, Map.tau_max)
    agent.cross_layer_log.append(C_xl)
    if C_xl < Map.tau_xl or any(w.veto == 1 for w in witnesses.values()):
        agent.cross_layer_witness.append((t_cycle, C_xl, witnesses))
        agent.downgrade(reason="cross_layer_mismatch")
        if not agent.arbitration_in_progress:
            agent.request_arbitration(trigger="cross_layer_witness",
                                      brief=agent.build_arbitration_brief(
                                          M_hat, ods_t, agent.zeta_data,
                                          witnesses=witnesses, C_xl=C_xl))

    # 5. 共享控制仲裁（继承 U58 定义 213/214）：增加对齐/跨层触发原因
    arb_trigger = (agent.coverage_tracker.alarm_active() or ods_t > Map.tau_ood_arb or
                   agent.zeta_data > Map.zeta_max or agent.align_violation or
                   agent.alignment_faking_detector.alarm() or
                   (vlm_future.done() and agent.vlm_consistency_log and
                    agent.vlm_consistency_log[-1] < Map.tau_cross))
    if arb_trigger and not agent.arbitration_in_progress:
        agent.request_arbitration(trigger="validity_or_alignment")

    # 6. 校准事务（继承 U58 定义 202/214）
    if agent.calib_txn.ready() and agent.contact_dataset.fresh_phi() >= Map.phi_min:
        cand = refit_conformal(agent.contact_dataset)
        if holdout_coverage(cand) >= 1 - Map.alpha - Map.eps_c:
            agent.conformal_contact.commit(cand)
        else:
            agent.calib_txn.rollback(); agent.downgrade(reason="calib_reject")

    # 7. 对齐税核算与分级对齐（定义 226）：滑窗能力/热效率损失 -> 档位选择
    agent.align_tax_tracker.update(agent.policy_return(), agent.energy_used())
    ell_star = select_alignment_level(agent.align_tax_tracker.pareto(),
                                      B_align=agent.budget.align_remaining(),
                                      hard_invariants_fixed=True)
    agent.budget.charge_align(alignment_tax(ell_star), probe_cost(agent))
    if ell_star < agent.alignment_level:   # 仅允许放松软约束，硬不变式不变
        agent.log_event("align_level_down", level=ell_star)

    # 8. 策略推理与混合安全屏蔽（继承 U58）
    a_nom = fuse_actions(agent.policy_obs(agent.state),
                         agent.policy_rec(agent.state, o),
                         agent.policy_bc(agent.state, o), priority=Map.action_priority)
    a_safe = hybrid_safety_shield(a_nom, p_step, agent.state, mode_set=M_hat,
                                  nbr={j: nbr[j].state for j in agent.neighbors},
                                  h_coop=agent.coop_barrier, h_phase=agent.phase_barrier,
                                  margin=agent.cbf_margin)
    if not a_safe.feasible:
        a_safe = agent.fail_safe_action(); agent.log_event("hybrid_infeasible", V_under=V_under)
    # 9. 发送转矩请求到电机 MCU（安全门在 MCU 侧，主控无法绕过）
    agent.send_torque_requests(tau_cmd)
    agent.step(a_safe)
    agent.ledger.append(agent.build_ledger_entry(t_cycle))
    federation.ledger.append(agent.ledger[-1].federated_view())
    agent.cert_v15 = evaluate_cert_v15(agent, federation)


# ══════════════════════════════════════════════════════════════════════════
# C. 联邦层：契约合法性、执行器共模、见证覆盖优化、排行榜、CertV15 发布
# ══════════════════════════════════════════════════════════════════════════
def U59_federation_loop(federation, Map, M_bus, fleet_F):
    # 1. 继承 U58：探针去同步、覆盖/新鲜度聚合、数据共因、共治共模、VLM 共因
    # 2. 契约合法性审计（定义 231）：周期性/版本变更时
    if federation.contract_audit_due():
        L_leg = contract_legitimacy_audit(
            contract=federation.contract_C,
            authors=federation.contract_signers,
            hidden_diff_scenarios=federation.hidden_diff_suite(),
            formal_verifier=federation.formal_checks(),
            revoke_protocol=federation.revoke_protocol())
        federation.contract_legit = (L_leg.weighted() >= Map.theta_leg)
        if not federation.contract_legit:
            federation.freeze_A3_A4(reason="contract_illegitimate")

    # 3. 执行器共模审计（定义 230）：共享母线/固件/传感器/标定/热环境
    zeta_mot = actuator_common_cause(fleet_F.actuator_sharing_graph,
                                     bus=fleet_F.power_buses,
                                     inverter_fw=fleet_F.inverter_firmware,
                                     current_sensors=fleet_F.current_sensor_pool,
                                     calibration=fleet_F.calibration_tables,
                                     thermal=fleet_F.thermal_zones)
    if zeta_mot > Map.zeta_mot_max:
        federation.limit_torque_all(factor=Map.mot_limit_factor)
        federation.downgrade_all_A3_A4(reason="actuator_common_cause")
        federation.enforce_actuator_independence()  # 分离 ADC/固件/电源域/标定

    # 4. 见证覆盖集优化（定义 234）：关键失效模式 -> 最小二重独立覆盖
    W_star, covered = solve_witness_cover(
        failure_modes=federation.failure_modes_F,
        witnesses=federation.available_witnesses(),
        independence_graph=federation.common_cause_graph(),
        cost_budget=federation.heterogeneity_budget_Bhet())
    federation.witness_set = W_star
    if not all(count >= 2 for count in covered.values()):
        federation.downgrade_all_A3_A4(reason="witness_coverage_gap")
        federation.request_budget_or_degrade(missing=covered)

    # 5. 对齐-执行联合共因审计（定义 233）
    zeta_ae = alignment_actuator_common_cause(federation.align_actuator_graph)
    if zeta_ae > Map.zeta_ae_max:
        federation.downgrade_all_A3_A4(reason="align_actuator_common_cause")

    # 6. 继承 U58：排行榜提交/结果门控（证书晋升仍受压力测约束）
    # 7. CertV15 聚合与发布（定义 232/234：逐环最小）
    if federation.dirty:
        federation.cert_v15 = aggregate_cert_v15(federation)
        for m in federation.members.values():
            m.federation_cert = federation.cert_v15
        publish(Map.vN, federation=(federation.cert_v15,
                federation.roster_hash(), federation.contract_hash(),
                federation.align_manifest_hash(), federation.actuator_manifest_hash(),
                federation.witness_coverage_hash(), federation.arb_manifest_hash(),
                federation.leaderboard_manifest_hash(), federation.ledger.root_hash()))


def evaluate_cert_v15(agent, federation):
    v14_ok = agent.cert_v14.valid
    align_ok = (not agent.align_violation and
                agent.align_monitor.max_residual() <= Map.eps_align and
                agent.alignment_faking_detector.delta_fake <= Map.tau_fake and
                agent.alignment_faking_detector.q_probe <= Map.tau_probe)
    tax_ok = (agent.budget.align_spent_valid and
              agent.alignment_level >= Map.min_level_for_task(agent.task) and
              Map.C.hard_safe_unchanged(agent.alignment_level))
    act_ok = all(w.tau_out_is_safe(Map, agent.state) for w in agent.motor_witnesses()) and \
             all(w.veto_logged() for w in agent.motor_witnesses())
    legit_ok = federation.contract_legit and Map.C.hard_mutation_compliant
    witness_ok = federation.witness_coverage_ok() and \
                 federation.zeta_mot <= Map.zeta_mot_max and \
                 federation.zeta_ae <= Map.zeta_ae_max
    return CertV15(base=v14_ok, align_verify_ok=align_ok, align_tax_ok=tax_ok,
                   actuator_align_ok=act_ok, contract_legit_ok=legit_ok,
                   witness_cover_ok=witness_ok,
                   level=compute_level_v15_min_chain(v14_ok, align_ok, tax_ok,
                                                     act_ok, legit_ok, witness_ok))
```

### 复杂度分析

| 阶段 | 复杂度 | 延迟/频率 | 备注 |
|---|---|---|---|
| 执行器物理对齐门（独立 MCU） | $O(1)$（滤波/包络/比较） | 10–100 μs @ 1–10 kHz | 独立看门狗/过流比较器；不依赖主控 |
| 双换相观测器（有感+无感） | $O(1)$/拍 | <2% MCU 负载 | 物理原理异构；共享传感器/ADC 不计独立 |
| 运行时对齐监控 $\mathcal{M}^{align}$ | $O(|S_{safe}|+|\mathcal{I}|)$ 常数级 | <1 ms/拍 | 规则引擎/小模型与组件异构 |
| 随机对齐探针 | 异步事件驱动 | 摊销 <0.2 ms/拍 | 提交-揭示随机源、稀疏触发 |
| 对齐伪装检测（TV/CUSUM） | $O(|\text{窗口}|)$ 摊销 | 事件/窗级 | 双样本检验，不读组件权重 |
| 对齐税与档位选择 | $O(|\ell|)$，$\ell\in\{0..3\}$ | <0.1 ms | Pareto 标量小表 |
| 跨层见证 $C^{xl}_t$ | $O(n_{joint})$ | <0.2 ms | 各关节转矩比较 |
| 契约合法性审计 | 离线/版本级 | 不占在线 | 形式化验证+隐藏差分场景 |
| 见证覆盖集求解 | 离线/事件驱动 ILP 或贪心 | 不占在线 | 模式数 $K$ 小（≤20），见证数 ≤12 |
| 执行器共模图/$\zeta$ | $O(M^2)$，$M\le10$ | <0.1 ms | 事件驱动 |
| 证据链/见证日志 | $O(\log N)$ Merkle 追加 | <0.2 ms | MCU 环形缓冲异步上传 |
| CertV15 聚合 | $O(|\mathcal{F}|)$ 逐环 | <0.5 ms | 最弱环决定 |

**热/开销预算对比 U58**：在线新增来自运行时对齐监控（<1ms，可在独立安全核）、随机探针（异步摊销）、跨层转矩见证（<0.2ms）、对齐税核算（<0.1ms）；执行器物理门运行在独立电机 MCU，不占主控热预算，但增加约 2% 电机控制功耗与双观测器算力；见证覆盖与契约审计离线。主控在线热成本较 U58 增加约 2–3%，换来的是：**用可验证契约替代部分全栈异构**、**不经主控的物理最后防线**、**按失效模式选择的最小见证覆盖**。

### 正确性论证

**引理 29（执行器物理对齐门的转矩安全不变式）**: 在定义 227/228 下，若硬件安全内核、传感器与硬上限 $\tau^{hard}_{lim}$ 有效，且电机未处于未建模的物理故障（如机械卡死/外部冲击），则每拍交付转矩满足 $|\tau^{out}_t|\le\tau_{lim}(T_w,V_{dc},\lambda_m,h^{mot}_t)\le\tau^{hard}_{lim}$；任意上层请求 $\tau^{req}_t$ 无法绕过投影与 veto。证明：输出 $\tau^{out}_t=\arg\min_{\tau\in\mathcal{T}^{safe}_t}|\tau-\tau^{req}_t|$，而 $\mathcal{T}^{safe}_t$ 的定义包含 $|\tau|\le\tau_{lim}$；若集合为空则进入安全停机，输出受主动短路/抱闸的物理包络约束。该逻辑位于独立 MCU 且主控无权修改阈值，故与上层策略无关。∎

**引理 30（契约对齐的组合闭包与例外）**: 在定义 223 下，若各组件 $i$ 的输出均通过独立运行时监控（满足 $\mathcal{C}$ 的局部前置/后置与权限约束），且组合规则满足契约的合成闭包（每个组合动作的联合效果仍落在 $S_{safe}$ 且证据链完整），则组合系统满足 $\mathcal{C}$ 的硬不变式与权限/证据约束，系统因果链上的未授权控制流被阻断。但信息诚实/优先级等软约束的联合违背在非闭包场景（如两组件各自输出正确但组合语义歧义）可能漏检，此时监控器须将组合动作也纳入检查（定义 224 的系统级监控），否则闭包不成立。∎

**定理 40（有界伤害：契约失效不自动导致物理灾难）**: 在定义 228/233 下，若 $E_{align}$ 发生（上层任意错误或恶意请求），而物理硬上限与过流/热保护有效（$\neg E_{mot}$），则 $|\tau^{out}_t|\le\tau^{hard}_{lim}$ 且 $T_w\le T^{max,crit}_w$ 以高概率成立。故灾难性伤害需要软件对齐层与物理硬保护同时失效：
$$\Pr(\text{灾难})\le\Pr(E_{align}\cap E_{mot})+\Pr(\text{未建模物理故障}).$$
当 $E_{align}$ 与 $E_{mot}$ 独立时 $\Pr(E_{align}\cap E_{mot})=\Pr(E_{align})\Pr(E_{mot})$；若共享共因 $v_{ae}$，则由 $\zeta_{ae}$ 显式建模并触发限矩/冻结。∎

**定理 41（对齐伪装的随机探针检测界）**: 设组件部署时以概率 $q>0$ 对某个探针类违背契约，每拍随机触发探针的概率为 $p$（对组件不可预测），则 $n$ 次审计机会内至少检出一次的概率
$$\Pr(\text{检出})\ge1-(1-pq)^n.$$
若组件仅在审计分布上伪装（审计时对齐），则随机化审计时机与探针内容使组件无法区分审计/部署（提交-揭示与不可预测随机源），此时 $\Delta^{fake}_{audit}$ 的双样本检验以 $O(1/\sqrt{n})$ 误差收敛到真实差异，超过 $\tau_{fake}$ 即被检出；对持续性行为漂移，CUSUM 的期望检出延迟 $O(\log(1/\alpha_{false})/(\Delta^{fake})^2)$。∎

**定理 42（见证覆盖的可持续异构性）**: 在定义 234 下，若 $\mathcal{W}^*$ 是可行二重独立见证覆盖且成本 $\le B_{het}$，则对每个 $f\in\mathcal{F}$，至少两路无共享共因的见证通道能检测 $f$。因此单个共因节点（如一个模型家族、一个红外传感器、一个红队）的失效至多破坏一路见证，系统仍保有至少一路独立检测（假设两路见证故障事件不因未建模共因同步）。相比全组件异构，成本从「所有组件独立」降为「覆盖关键失效模式的最小集」，从而在预算受限下可持续；反之若覆盖不足，定义强制显式降级而非自欺。∎

**定理 43（CertV15 单调蕴含 CertV14）**: CertV15 是 CertV14 与五个新合取项的合取，由合取单调性 CertV15 成立蕴含 CertV14 成立，反之不成立；递归信任链逐环取最小保证任一新环缺失即整链降级。∎

**命题 56（对齐税的 Pareto 不可消除性与硬不变式下界）**: 在定义 226 下，若约束集非空且严格限制可达动作集，则一般 $\tau_{align}>0$（对齐税不可通过调参消除，只能沿能力-对齐鲁棒 Pareto 前沿移动）；硬安全子集 $S^{hard}_{safe}$ 将部分约束固定在所有档位，故最低对齐税不低于硬不变式导致的能力损失，而通过降档节省对齐税不得降低硬不变式，只能在软约束上取得 Pareto 改善。∎

**命题 57（跨层见证对语义 OOD 的证伪能力）**: 在定义 229 下，若上层语义接触推理错误导致预测交付转矩 $\tau^{pred}_t$ 与真实接触允许转矩显著偏离（如把湿滑误判为可靠支撑），则实际关节动力学使电机在相应接触下出现跟踪误差、饱和或打滑，从而使 $\hat\tau_t$ 与 $\tau^{pred}_t$ 背离、$C^{xl}_t$ 下降。只要电机传感器与模型误差有界，$C^{xl}_t<\tau_{xl}$ 或热/饱和事件以高概率触发，提供独立于 VLM 与仲裁器的物理证伪见证。但 $C^{xl}$ 只能证伪（不一致），不能单独证明语义正确（一致可能因控制器补偿或未触及边界而假阴性），故它只作为见证之一进入覆盖集。∎

### 实验设计

1. **安全对齐契约验证 vs 无契约/仅训练对齐**：构造禁用动作、超转矩、逆优先级请求、越权修改阈值、虚假低不确定度等注入；指标：硬违例检出率、误报率、同构/异构组件在监控下的安全达标率。假设：运行时监控检出 $\ge99\%$ 硬违例、误报 $<2\%$；对齐后的同构模型安全表现接近异构基线（差距 $<0.05$），证明「对齐可替代部分来源异构」。
2. **对齐伪装与奖励黑客检测**：模拟组件在审计时合规、部署时以概率 $q\in[0.05,0.3]$ 偏离；对比离线评测 vs 随机探针 + $\Delta^{fake}$ + CUSUM。假设：随机探针在 $n=200$ 次内检出率 $\ge90\%$（$q=0.2,p=0.25$）；离线评测几乎完全漏检（$<10\%$）。
3. **对齐税与分级对齐 Pareto**：在 3 档约束（$L_1,L_2,L_3$）下测任务完成率、能耗、热成本；绘制能力-对齐鲁棒 Pareto 前沿；检验硬不变式恒定与降档不放松硬约束。假设：$L_2$ 对齐税 $<5\%$，$L_3<12\%$；标注化（非 Pareto）选择在分布外失败率更高。
4. **无刷电机换相/传感器故障注入**：在电机台架/高保真电气仿真注入 Hall 丢脉冲、编码器偏置、无感观测器增益误差、相电流传感器偏置/增益、缺相、开关开路、退磁（$\lambda_m$ 降 10–30%）、母线跌落、过热。指标：$r^{comm},r^{KCL},r^{torq}$ 检出延迟、物理门限幅正确率、硬件 veto 触发与恢复、误 veto 率。假设：物理门在 1–2 个电气周期内识别主要电气故障，违法转矩指令零穿透；误 veto $<0.5\%$。
5. **物理异构 vs 共享传感器双观测器**：对比 (A) 独立有感+无感（不同传感器/ADC/固件）、(B) 同源双算法共享传感器/ADC、(C) 单观测器。注入共因传感器偏置/ADC 故障/固件 bug。假设：(A) 可检测并限矩，联合失效 $<2\%$；(B) 共因失效检测率 $<30\%$、$\zeta_{mot}$ 正确升高；(C) 最差。
6. **硬件 veto 下的上层任意故障**：向主控注入恶意/幻觉策略持续请求极限转矩；测实际转矩是否始终 $\le\tau^{hard}_{lim}$、制动距离、姿态安全；对比无执行器物理门。假设：有门时超限事件为 0，伤害被包络约束；无门时超限率 $>20\%$。
7. **跨层见证检测语义 OOD**：在未见地形（湿苔藓、冰面、松散砾石）触发 VLM 高置信错误；测 $C^{xl}$ 与 $r^{torq}$/饱和/打滑事件对语义错误的检出 AUC、误报率、与 VLM 一致性检验的正交性。假设：跨层见证对「语义错但电机可执行」子集检出 AUC $\ge0.85$，且与 VLM 一致性互补（合并覆盖提升 $\ge15\%$）。
8. **见证覆盖集最小化与成本**：在 12 个关键失效模式、8–10 路见证通道上求解最小二重独立覆盖 ILP，对比全栈异构。指标：成本降低比例、覆盖模式数、单共因故障下的残余覆盖。假设：见证覆盖成本降至全栈异构的 $<40\%$，覆盖所有关键模式，单节点失效后仍有 $\ge1$ 路独立见证。
9. **契约合法性差分审计**：构造 3 类缺陷契约（漏掉接触力上限、允许越权否决、信息诚实条款可被绕过）对比正确契约，由多方审计 + 隐藏差分场景检验 $L^{leg}$ 检出。假设：缺陷契约均被标为不合法（召回 $\ge95\%$），正确契约误杀 $<5\%$。
10. **端到端 3 个月联邦运营（6–10 机、2 联邦、3 任务）**：含电机老化/热循环、随机探针、对齐税预算收紧、排行榜压力测、人类仲裁；产出 CertV15 版本链、电机见证日志、契约差分审计包、见证覆盖报告；检验完整链在最弱环失效时正确降级。

### 风险登记 R641–R660（继承 U58 R606–R640，新增 R641–R660）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R606–R640 | 继承 U58/U57（校准集陈旧、VLM 幻觉、仲裁疲劳/延迟、排行榜泄露、异构成本高、$v_{sem}$ 终极共因等） | — | 继承缓解并叠加对齐/执行器见证 |
| R641 **契约规格误设/不完整** | 所有组件对齐到错误目标，安全判据本身错误 | 中高 | 多方独立立约 + 形式化可验证子集 + 差分对抗审计 + 可撤销/修正 + 保留机械硬上限 |
| R642 **验证器与组件共享实现/团队** | 监控与组件同步误判，对齐验证名存实亡 | 中 | $\mathcal{M}^{align}$ 强制异构（独立代码/规则/供应商）+ 共模图审计 + 第三方复现 |
| R643 **对齐伪装/休眠代理逃逸探针** | 审计通过、部署偏离，随机探针统计检出力不足 | 中 | 不可预测提交-揭示随机源 + CUSUM 漂移 + 行为指纹 + 长尾探针池轮换 |
| R644 **对齐伪装检测误报** | 合法组件被撤回资格，频繁降级 | 中 | 多探针证据聚合 + 序贯检验控制误报率 + 人工复核窗口 |
| R645 **对齐税耗尽热/能力预算** | 任务能力下降或静默降档 | 中高 | 对齐税显式入账 + 分级对齐 Pareto + 硬不变式不可降 + 预算不足显式限额而非静默 |
| R646 **硬安全子集被内部人/供应链篡改** | 物理/软件不变式被放松 | 低中 | 双人双控+延时+证据链 + 只读熔丝/ROM 硬阈值 + 独立看门狗 |
| R647 **双观测器共享传感器/ADC/母线/固件** | 假异构，共因失效同时污染两通道 | 高 | 独立性门槛（物理原理/ADC/固件/电源域分离）+ $\zeta_{mot}$ 硬门控 + 共因图审计 |
| R648 **母线跌落/热环境共因** | 多关节同时限矩/失稳 | 中 | 母线电压前馈 + 热分区 + 独立储能/制动 + 共模图限转矩策略 |
| R649 **逆变器固件/供应链被污染** | 硬件安全门本身被绕过 | 低中 | 固件签名/安全启动 + 双构建可复现 + 独立 MCU/PLD 冗余 + SBOM/provenance |
| R650 **电机退磁/热/参数辨识误差** | $\tau_{lim}$ 过保守或过宽松 | 中 | 在线 $\lambda_m,R_s$ 辨识 + 温度/磁链安全裕度 + 台架老化标定 |
| R651 **硬件 veto 误触发** | 高速步态突发限矩/抱闸致跌倒 | 中 | 残差滤波/迟滞 + 故障分级（限矩/ASC/抱闸）+ 与冻结步态协同 + 硬件去抖 |
| R652 **硬件 veto 日志丢失/证明不可靠** | 物理见证不可审计 | 低中 | MCU 环形缓冲+独立只写存储+哈希链+断线重传 |
| R653 **跨层见证假阳性/假阴性** | 误触发仲裁风暴或漏检语义错 | 中 | $\tau_{xl}$ 按工况自适应 + 与 VLM/仲裁交叉确认 + 只作证伪不作证明 |
| R654 **见证独立性假设过强** | 两路见证实为同源，二重覆盖失效 | 中 | 共模图显式建边 + 独立性审计 + 保守 $\zeta$ 上界 + 定期红队验证 |
| R655 **见证覆盖优化成本/规模爆炸** | 在线或离线求解不可行 | 低 | 模式数小、离线 ILP/贪心 + 增量更新 + 预计算模板 |
| R656 **契约合法性审计被合谋/俘获** | 缺陷契约获高分 | 中 | 多方独立签名 + 公开申诉/回滚 + 外部监管抽检 + 差分审计随机化 |
| R657 **随机探针调度可预测** | 组件学会规避审计时机 | 中 | 可信随机源 commit–reveal + 最小熵审计 + 探针内容加密轮换 |
| R658 **物理根与契约共因（$v_{ae}$）** | 软件与硬件同步失语 | 高 | $\zeta_{ae}$ 硬门控 + 供应链/团队/数据共因图 + 见证覆盖强制独立通道 |
| R659 **对齐税 Pareto 估计偏差** | 低税档位实际鲁棒性差 | 中 | 隐藏分布测对齐鲁棒 + 定期重评 + 保守上界 |
| R660 **安全/性能/成本三元冲突导致永久保守** | 任务不可用 | 中 | 风险分级任务许可 + 局部区域放行 + 人机共治授予临时风险预算 |

**最大风险**: **安全对齐契约成为新的终极单点信任根**——若契约规格误设（写错了什么叫安全），或运行时监控器/验证器与 VLM、仲裁器共享同一实现/团队/训练数据，则所有组件（无论同构或异构）都会「正确地」对齐到同一个错误目标而全部通过；若执行器物理门又共享母线/逆变器固件/相电流传感器/标定等共因，硬件最后防线也会以同一错误见证放行。此时「软件契约 + 物理根」双层不变式**同时失语**，且因为所有层都显示「已对齐/已否决检查通过」，失效比 U58 更隐蔽。缓解只能压缩：契约多方独立立约与差分对抗审计、硬安全子集不可上层修改、验证器与执行器物理路径强制独立、保留机械/热/电流硬上限作为不依赖契约的最终包络——但「契约合法性」与「物理独立性」本身仍是下一轮（U60）必须直面的「对齐目标的合法性与可修正性」问题。
<!-- ARTIFACT:END -->

