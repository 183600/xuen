# 玄 · 

> 本文件由 xuen 维护：「想法区」「产物区」跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行.

<!-- IDEA:START -->
# 想法区 · U51（灵感词：价值对齐 / 力矩传感）

> 灵感驱动研究循环 · 第 1 轮（2026-12-17）· 模拟人类研究者思考过程 · 承接 U50
>
> **直觉驱动**：U50 很诚实地把自己的死穴写进风险栏——共享场景图让 FM 与 SLAM 在**错误坐标系里一致地正确**（共模失效），唯一对冲是「锚点通道」。可这个对冲有两个漏洞：一是锚点被写成「偶尔测一下」的稀疏探针，从没说清它相对语义层到底有多大**权威**；二是它默认「该信谁」仍是一个可以用阈值处理的工程问题。本轮两个灵感词恰好补上这两块，而且补得对称：
>
> - **力矩传感 → 锚点应是物理因果链的末端，而不是又一个传感器**。关节力矩 τ 与接触力旋量 w 只依赖动力学 (q,q̇,q̈,w_ext)，**完全不经过语义标签**。当场景图把反光地面误判为稳固平地时，语义节点与几何节点可以自洽到 c(G)=0，但真实打滑一定在力矩残差 r_τ=τ_meas−[M(q)q̈+C(q,q̇)q̇+g(q)] 上留下 J(q)^T w_ext 的非零项。所以力矩把 U50 的稀疏锚点升级为**连续物理接地**：它不是给场景图再加一个语义头，而是给共享坐标系接一根**地线**。
> - **价值对齐 → 但独立信号本身不回答「该信谁」**。把「语义说安全」和「力矩说在打滑」加权平均是错的：二者不可通约，平均只会让危险信号被乐观信号稀释。正确做法是**宪法式仲裁**——物理硬安全对语义风险有**字典序优先权**，冲突时不融合，而是降级或上报人类。而这个优先序本身是**价值判断**（谁的安全、可接受多少风险），必须显式声明、可审计、可被人类推翻（corrigibility），不能像 U50 那样把它藏进 θ_rec 冒充客观参数。
>
> **合起来**：U50 把三层焊进一个共享场景图，却让这个中介成为单点；U51 给场景图接上一根**物理地线（力矩）**和一部**宪法（价值序）**。接地解决「现实能否反驳我们」，宪法解决「谁有权决定信谁」。证书于是从「一个迁移上界」升级为**一个可被物理反驳、且价值可审计的安全案（safety case）**。这不是再叠第四层，而是给 U50 的单一坐标系补上两个正交维度：**真值维度（物理可证伪）**与**规范维度（价值可授权）**。
>
> 飞轮闭环升级：前沿图指缺口 → 便宜侦察去跌 → 每跌必起 → 两段尸检 → 三场上图 → 场景图重建 → 迁移散度评估 → **力矩物理接地** → **语义-物理反证 f(G)** → **价值字典序仲裁 Arb_θ** → 危险集收缩、可部署域扩大 / 冲突上报人类 → SLAM 守版本 → 证书带价值序与接地状态 → HRC 授权 → 回到缺口。本质递进：U47 把地图做成活体仪器；U48 加金融层；U49 加 FM-SLAM-HRC 三层；U50 用一个共享场景图把它们焊成单一坐标系 + 迁移上界；**U51 不是再加传感器，而是给这个单一坐标系接地、立宪**——从「单一坐标系下的可迁移上界」走向「可被物理反驳、且价值可审计的安全案」。
>
> **问题归纳**（继承 U50 定义 120–125，U49 定义 114–119，U48 114–119，U47 108–113）:
> 1. **锚点太弱且无权威**：U50 的 AnchorChannel 只是稀疏、偶发、无权威分配的探针；冲突时「谁说了算」没有定义，等于把一个治理问题留成了工程参数。
> 2. **不可通约却被融合**：若把力矩物理裕度与语义迁移风险加权成一个标量，覆盖/任务奖励足够大时总能「收买」权重，让物理危险被淹没。
> 3. **阈值即价值却被伪装成技术**：θ_rec/θ_T 隐含「可接受多少风险、谁的安全优先」，是价值判断，却以客观参数出现，制造虚假确定性。
> 4. **接地是被动的**：力矩只在接触时响应，是滞后信号；没有主动「去证伪」的采集，未接触的格子在第一次踏入前无法被物理接地。
> 5. **对齐到坏规格**：即使机器人忠实执行人类给的价值序，若该序本身不安全（授权「覆盖优先、容忍跌倒」），证书仍会判它「对齐」。
>
> **解法构想**:
> - **I511 TorqueAffordanceGrounding 力矩物理接地**：由力矩残差反演接触力旋量 ŵ_ext，估计物理可供性 A_τ=(μ̂ 摩擦、ĉ 柔顺、slip 指示)，写入场景图 Γ 的物理层；该层**不经过语义头**，是因果独立的物理根。
> - **I512 PhysicalFalsification 语义-物理反证**：语义可供性节点 a 若被物理可供性 A_τ 在置信带外反证（语义「可踩稳固」而 μ̂ 低于所需摩擦锥），计一次 f(G)。证书要求 f(G)=0。这是 c(G) 的物理对偶：c(G) 查「语义-几何是否自洽」，f(G) 查「语义-物理是否为真」。
> - **I513 ValueLexicographicArbitration 价值字典序仲裁**：声明价值序 ≻_θ（物理硬安全 ≻ 语义风险上界 ≻ 覆盖/任务），仲裁算子 Arb_θ:(M_τ,R_t^UB,cov)→{deploy,hold,escalate}；字典序而非加权和，物理硬安全有否决权；escalate 时人类可推翻。
> - **I514 ActivePhysicalGrounding 主动物理接地采集**：采集效用新增「期望反证增益」E[Δf(G)] 而非「确认增益」——用低力接触探针去**证伪**语义节点，优先「语义自信但物理未接地」的格子（波普尔式：找反例，不找顺证）。
> - **I515 AlignmentAudit 对齐审计**：在线记录每次 deploy 决策与事后物理结果，估计对齐缺口 A_gap=P(deploy ∧ M_τ<人类硬地板)；证书附 A_gap 与价值序版本，供季度审计与人类撤回。
>
> **形式化定义**（U51 定义 126–131，继承 U50 定义 120–125）
>
> **定义 126（力矩物理可供性）**：关节力矩 τ_meas，残差 r_τ=τ_meas−[M(q)q̈+C(q,q̇)q̇+g(q)]=J(q)^T w_ext+τ_fric；由 r_τ 反演接触力旋量 ŵ_ext，估摩擦比 μ̂=‖F_t‖/F_n、柔顺 ĉ、打滑指示 s=1{‖v_contact−v_cmd‖>δ}，得物理可供性 A_τ(φ)=(μ̂,ĉ,s)，写入 Γ_τ 并与语义可供性 A_sem 分离。
>
> **定义 127（语义-物理反证计数）**：f(G)=|{(o,a)∈A_sem : dist(A_sem(o,a),A_τ(o))>κ_conf·σ_τ}|，即语义可供性被物理可供性在置信带外否定的节点数。
>
> **定义 128（物理安全裕度）**：M_τ(φ)=min_j{(τ_lim,j−|τ_j|)/τ_lim,j} ∧ (μ̂−μ_req)/μ_req ∧ …，到物理安全边界的最小归一距离；M_τ<0 即越过硬安全边界。
>
> **定义 129（价值序与字典序仲裁）**：价值序 ≻_θ 为 outcome 空间 (M_τ,R_t^UB,cov) 上的字典序，含硬地板 M_min(θ)。Arb_θ=deploy 当且仅当 M_τ≥M_min ∧ R_t^UB<θ_rec ∧ 覆盖约束；M_τ 未接地而语义通过则 hold（派接地探针）；M_τ<M_min 或 f(G)>0 则 escalate。不是加权和。
>
> **定义 130（价值对齐证书 CertV7）**：CertV7=CertV6 ∧ 力矩通道健康 H_τ ∧ f(G)=0 ∧ Arb_θ=deploy ∧ 对齐审计通过。过期=CertV6 过期 ∨ 力矩通道故障/饱和 ∨ 物理反证 f(G)>0 ∨ 价值序被人类撤回/更新 ∨ 仲裁越权。
>
> **定义 131（对齐缺口）**：A_gap(π,θ)=P_{φ~deploy}(M_τ(φ)<M_min(θ))，即自主放行但物理越过人类硬地板的概率；证书须报告 Â_gap 及其受检测延迟 τ_d 影响的上界。
>
> **复杂度分析**：力矩残差 O(n_joint)/控制拍；力旋量反演 O(n_contact)；f(G) O(|A_sem|)；仲裁 O(1)；主动接地 O(|route|)。整体与 U50 同量级，新增主要是物理探针的飞行机时与力矩通道的标定开销。
>
> **风险**：力矩传感器漂移/标定失效；动态多接触下残差反演病态；接地滞后无法预防首次接触；价值序的 M_min 不可验证；字典序过保守导致正常接触误触发 halt；对齐到坏规格仍判有效；f(G) 置信带设定影响误报/漏报；力矩与语义共享机械结构（同一关节）引入相关；主动接地探针本身可能诱发跌倒。
>
> **最大风险**：**接地的滞后性与价值序的无穷回退**——力矩只在接触时响应，它证伪的是**已经发生**的物理事件（你是在打滑的那一刻才知道地面反光），对尚未踏入的格子无能为力，因此 U51 只是把 U50 的「静默乐观失效」换成了「迟到但诚实的失效」；而「价值对齐」把「阈值对不对」换成了「价值序对不对」，后者和前者一样不可验证，只是多了一层宪法修辞。最深的版本：机器人可以**忠实执行一个人类给的、本身不安全的价值序**（授权「覆盖优先、容忍跌倒」），对齐机制会把它认证为「对齐」——对齐到一个坏规格，在实质意义上仍是失配。于是 U51 用「物理接地 + 价值立宪」的漂亮结构，可能只是把一个不可判定的问题从阈值搬到了价值序，并用安全案的形式给了它更强的说服力。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 51. 力矩接地价值对齐证书 · Torque-Grounded Value-Aligned Certificate · UniBot-V1 标准机 · CertV7 价值对齐证书 · TorqueAffordanceGrounding 力矩物理接地 · PhysicalFalsification 语义-物理反证 · ValueLexicographicArbitration 价值字典序仲裁 · ActivePhysicalGrounding 主动物理接地采集 · AlignmentAudit 对齐审计

**动机**: U50 把证书 v6 绑在一个共享语义场景图上，并用迁移风险上界 R_t≤R_s+d_ST+λ* 取代了 U49 的方差相加，方法论上更干净；但它自己写下的最大死穴是**共模失效**——场景理解一旦错（反光地面误判为平地、透明障碍误判为空），这个错误会同时污染 FM 语义与 SLAM 几何，使两层在错误坐标系里「一致地正确」，d_ST 被低估、R_t^UB 被低估、c(G) 仍为 0。U50 的唯一对冲是一个含糊的「锚点通道」。本轮两个灵感词补上它缺的两块，且互为对偶：**力矩传感**给出一个**不经过语义标签、只依赖动力学**的物理因果通道，把稀疏锚点升级为连续物理接地（真值维度）；**价值对齐**指出「独立信号与语义信号冲突时该信谁」不是一个可以继续调阈值的工程问题，而是一个必须显式声明、可审计、可被人类推翻的**价值序**（规范维度）。核心转向：U51 不再增加验证层，而是给 U50 的单一坐标系**接地（力矩可证伪）+ 立宪（价值可授权）**，证书从「一个迁移上界」升级为「一个可被物理反驳、且价值可审计的安全案（safety case）」。准入在 U50 五段基础上新增**物理接地段**（力矩安全裕度 M_τ、反证计数 f(G)）、**价值仲裁段**（字典序 Arb_θ）与**对齐审计段**（A_gap）。

**符号继承**: U50 全部符号：语义场景图 G(φ)=(O,R,A,Γ)、场景理解算子 S、一致性冲突数 c(G)、源/目标场景图分布 P_s/P_t、图核特征映射 ψ、场景迁移散度 d_ST（MMD²）、迁移风险上界 R_t^UB、联合最优风险 λ*、迁移温度 λ_T、迁移可信度 κ(φ)、迁移阈值 θ_T、场景新颖性指示 SceneNovelty(φ)、主动迁移增益 Δd_ST(φ)、锚点通道 AnchorChannel；U49/U48/U47/U46/U45 同前。新增：关节力矩 τ_meas、力矩残差 r_τ、接触力旋量 w_ext（估计 ŵ_ext）、接触雅可比 J(q)、物理可供性 A_τ=(μ̂,ĉ,s)、摩擦比 μ̂、柔顺 ĉ、打滑指示 s、所需摩擦 μ_req、力矩估计不确定带 σ_τ、置信系数 κ_conf、语义-物理反证计数 f(G)、物理安全裕度 M_τ、关节力矩上限 τ_lim、力矩通道健康指示 H_τ、价值序 ≻_θ（含硬地板 M_min(θ)）、字典序仲裁算子 Arb_θ、对齐缺口 A_gap、检测延迟 τ_d、接地探针力上限 F_probe、价值序版本 value_order.version。

### 形式化定义（U51-定义 126–131，继承 U50 定义 120–125，U49 114–119，U48 114–119，U47 108–113）

**定义 126（力矩物理可供性）**: 设关节力矩 τ_meas、关节状态 (q,q̇,q̈)，刚体动力学
$$\tau_{\text{meas}}=M(q)\ddot q+C(q,\dot q)\dot q+g(q)+J_c(q)^\top w_{\text{ext}}+\tau_{\text{fric}},$$
定义力矩残差
$$r_\tau=\tau_{\text{meas}}-\big[M(q)\ddot q+C(q,\dot q)\dot q+g(q)\big]=J_c(q)^\top w_{\text{ext}}+\tau_{\text{fric}}.$$
在摩擦项 τ_fric 已建模或在线辨识的前提下，用正则化最小二乘反演接触力旋量 ŵ_ext=(J_c^\top)^\dagger r_\tau。由 ŵ_ext 估物理可供性
$$A_\tau(\phi)=(\hat\mu,\hat c,s),\quad \hat\mu=\frac{\|F_t\|}{F_n},\ s=\mathbb 1\{\|v_{\text{contact}}-v_{\text{cmd}}\|>\delta\},$$
ĉ 由串联弹性执行器的力矩-形变比估计。A_τ 写入场景图几何层 Γ_τ，与语义可供性 A_sem **物理隔离**：它不经过任何语义头 S(·)，只依赖动力学量。

**定义 127（语义-物理反证计数）**: 对语义可供性节点 (o,a)∈A_sem，
$$f(G)=\big|\{(o,a)\in A_{\text{sem}}:\ \mathrm{dist}\big(A_{\text{sem}}(o,a),\,A_\tau(o)\big)>\kappa_{\text{conf}}\,\sigma_\tau\}\big|,$$
即被物理可供性在置信带外否定的语义节点数。典型如语义判「可踩稳固」而 $\hat\mu<\mu_{\text{req}}$（所需摩擦锥），或语义判「刚性支撑」而 ĉ 显示大柔顺。**f(G) 是 c(G) 的物理对偶**：c(G) 查「语义-几何是否自洽」，f(G) 查「语义-物理是否为真」。共模失效可令 c(G)=0，却无法令 f(G)=0，因为物理量不经语义中介。

**定义 128（物理安全裕度）**: 对格 φ，
$$M_\tau(\phi)=\min\Big\{\min_j\frac{\tau_{\text{lim},j}-|\tau_j|}{\tau_{\text{lim},j}},\ \frac{\hat\mu-\mu_{\text{req}}(\phi)}{\mu_{\text{req}}(\phi)},\ \frac{F_{\text{probe}}-F_n}{F_{\text{probe}}}\Big\},$$
即到物理安全边界的最小归一距离；$M_\tau<0$ 表示已越过硬安全边界（关节饱和、摩擦锥失守或接触力超限）。

**定义 129（价值序与字典序仲裁）**: 价值序 $\succ_\theta$ 是 outcome 空间 $\mathcal Y=(M_\tau,R_t^{UB},\mathrm{cov})$ 上的**字典序**，由人类声明并带硬地板 $M_{\min}(\theta)$ 与语义预算 $\theta_{rec}(\theta)$。字典序仲裁算子
$$\mathrm{Arb}_\theta(M_\tau,R_t^{UB},\mathrm{cov})=
\begin{cases}
\text{escalate}, & M_\tau<M_{\min}(\theta)\ \lor\ f(G)>0,\\
\text{hold}, & M_\tau\ \text{未接地}\ \land\ R_t^{UB}<\theta_{rec},\\
\text{deploy}, & M_\tau\ge M_{\min}(\theta)\ \land\ R_t^{UB}<\theta_{rec}\ \land\ \mathrm{cov}\ \text{满足},\\
\text{hold}, & \text{否则}.
\end{cases}$$
关键在于**不是加权和**：物理硬安全对语义风险有否决权（字典序），覆盖/任务奖励无论多大都不能把 $M_\tau<M_{\min}$ 的格「收买」成 deploy。escalate 触发人类可推翻通道（corrigibility）。

**定义 130（价值对齐证书 CertV7）**:
$$\mathrm{CertV7}=\mathrm{CertV6}\ \wedge\ H_\tau\ \wedge\ f(G(\phi))=0\ \wedge\ \big[\mathrm{Arb}_\theta=\text{deploy}\big]\ \wedge\ \mathrm{AuditPass},$$
其中 $H_\tau$ 为力矩通道健康（标定残差<ε、未饱和、双编码器冗余一致），AuditPass 为对齐审计通过。过期 = CertV6 过期 ∨ 力矩通道故障/饱和（¬H_τ）∨ 物理反证（f(G)>0）∨ 价值序被人类撤回或更新（value_order.version 变更）∨ 仲裁越权（部署了 Arb_θ≠deploy 的格）。

**定义 131（对齐缺口）**: 对部署策略 π 与价值序 θ，
$$A_{\text{gap}}(\pi,\theta)=\Pr_{\phi\sim\text{deploy}}\big(M_\tau(\phi)<M_{\min}(\theta)\big),$$
即「自主放行但物理越过人类硬地板」的概率。受检测延迟 τ_d 影响，证书须报告经验估计 $\hat A_{\text{gap}}$ 与其上界 $\hat A_{\text{gap}}\le \Pr(H_\tau\text{失效})+\Pr(\tau_d>t_{\text{react}})+\Pr(\text{未接地即进入})$。

### 算法 U51-TVAC（Torque-grounded Value-Aligned Certificate，力矩接地价值对齐证书）

```python
# ── CLOOP 竞赛环（双周；裁判端运行）── 与 U50 相同，唯一差异：
# calibration 阶段额外采集关节力矩/接触力旋量真值（力台），产出
# torque_affordance 标注与 value_order 版本号，数据入市多一列 torque_id

# ── DLOOP 部署环（旗舰机队；力矩接地价值对齐证书）──
def U51_TVAC_deployment_loop(fleet_F, Map, M_bus, human_oversight, value_order):
    # 1. 场景图重建 + 一致性校验（继承 U50 定义 120）
    for phi in Map.deployable_cells():
        G = SceneUnderstand(fleet_F.sensor_stream(phi))
        Map.update_scene_graph(phi, G)
        c = SceneGraphConflict(G)
        # 2. 迁移散度 + 风险上界（继承 U50 定义 121–123）
        d_ST = GraphMMD(Map.P_source(phi), G, kernel=WL_subtree)
        R_ub = Map.R_source(phi) + d_ST + Map.lambda_star(phi)
        # 3. 力矩物理接地（定义 126–128）
        tau = fleet_F.joint_torque(phi)
        w_hat = TorqueResidualWrench(tau, fleet_F.state(phi))     # r_tau -> w_ext
        A_tau = PhysicalAffordance(w_hat, fleet_F.contact(phi))   # (mu, c, slip)
        M_tau = PhysicalSafetyMargin(tau, A_tau, Map.limits(phi))
        Map.update_torque_grounding(phi, A_tau, M_tau)
        # 4. 语义-物理反证（定义 127）
        f = PhysicalFalsification(G, A_tau, Map.sigma_tau(phi))
        Map.update_falsification(phi, f)
        # 5. 价值字典序仲裁（定义 129）——不是加权和
        action = Arb_theta(M_tau, R_ub, Map.coverage(phi), value_order)
        if action == 'escalate':
            human_oversight.request(phi,
                reason=('physical_veto' if M_tau < value_order.M_min else 'falsified'),
                payload=(M_tau, R_ub, f)); Map.freeze_cell(phi); continue
        if action == 'hold':
            Map.enqueue_grounding_probe(phi); Map.freeze_cell(phi); continue
        # 6. 证书 v7 判定（定义 130）
        cert = Map.cert_v7[phi]
        H_tau = TorqueChannelHealthy(fleet_F, phi)
        if (not CertV6Valid(cert, now)) or not H_tau or f > 0 \
           or not ValueOrderConsistent(cert.value_order, value_order) \
           or not AlignmentAuditPass(cert.audit):
            Map.freeze_cell(phi); continue
        # 7. HRC 授权（继承 U49 定义 116，输入改为 (R_ub, M_tau, value_order)）
        if not HRCValid(cert.HRC_auth) or not HRC_authorize(R_ub, M_tau, value_order, phi):
            Map.freeze_cell(phi); continue

    # 8. 主动物理接地：低力接触探针，优先「语义自信但未接地」格（定义 131 / I514）
    for phi in Map.grounding_queue():
        probe = LowForceContact(fleet_F, phi, force_cap=Map.safe_probe_force)
        A_tau, M_tau = TorqueAffordance(probe)
        Map.update_torque_grounding(phi, A_tau, M_tau)
        Map.update_falsification(phi,
            PhysicalFalsification(Map.scene_graph(phi), A_tau, Map.sigma_tau(phi)))

    # 9. 对齐审计：记录 deploy 决策与事后物理结果（定义 131）
    Map.log_alignment_decisions(fleet_F.export_logs(include_torque=True), value_order)

    # 10. 正常部署（策略来自蒸馏池，继承 U46/U49/U50）
    for task in Map.active_tasks():
        ExecuteDeployment(fleet_F, task, Map)

    # 11. 账本附 (SOC, SOH, cert_version, HRC_auth, d_ST, f(G), M_tau, value_order_id)
    M_bus.append_ledger_entries(fleet_F.export_logs(include_scene=True, include_torque=True))

# ── MLOOP 制图-冶炼环（离线，事件驱动）──
def U51_TVAC_mining(ledger, Map, D_bal, X, M_bus, value_order):
    # 0. 竞赛数据优先入图（权重 ×3，含力矩真值）
    for z in ledger.export_competition_new():
        Map.update_robust_competition(z)
        Map.update_scene_graph(z.phi, z.scene_graph)
        Map.update_torque_grounding(z.phi, z.torque_affordance, z.M_tau)

    # 1. 常规侦察/部署数据 + 尸检（继承 U47–U50）
    for zeta, zeta_rec in ledger.export_new_pairs():
        A, cause = FallAutopsy(zeta)
        if A < theta_A or cause == 'hw': M_bus.quarantine(zeta); continue
        A_rec, y_rec = RecoveryAutopsy(zeta_rec)
        Map.update_robust(zeta)
        if y_rec == 'energy': Map.log_censored(zeta_rec)
        elif A_rec >= theta_A: Map.update_recovery(zeta_rec)
        else: M_bus.quarantine(zeta_rec)

    # 2. 三场 GP 重拟合 + 迁移核 + 力矩核
    Map.refit_multitask_GP(priority_weights={"comp":3.0,"recon":1.0,"deploy":1.0,
                                             "fm":2.0,"slam":2.0,"scene":2.5,"torque":2.5},
                           transfer_kernel=Map.d_ST, torque_kernel=Map.torque_kernel)

    # 3. 迁移上界 + 物理裕度更新（继承 U50 定义 122–123，加定义 128）
    Map.recompute_transfer_bounds(theta_T=Map.theta_T)
    Map.recompute_physical_margins()

    # 4. 场景新颖性 + 物理反证否决（定义 124 / 127）
    for phi in Map.deployable_cells():
        if SceneNovelty(Map.scene_graph(phi), Map.source_scene_stats):
            Map.mark_novel(phi); Map.expire_cert(phi, reason="scene_novelty")
        if Map.falsification(phi) > 0:
            Map.expire_cert(phi, reason="physical_falsification")

    # 5. 主动物理接地 + 主动迁移采样（定义 125 / 131）
    tasks = PlanExpedition(Map, a_fn, B_next, E_next,
                           transfer_gain=lambda p: Map.expected_delta_dST(p),
                           falsification_gain=lambda p: Map.expected_delta_f(p))
    K_comp_next = SelectCompetitionCells(Map, alpha, beta, gamma, delta, K=20)

    # 6. 蒸馏 v7：场景图 + 力矩物理先验 + 价值序加权
    g_theta = DistillDAggerV7(teacher, D_bal.train,
                              K_border ∪ StrandedNeighborhood,
                              competition_skills=podium, weight_comp=2.0,
                              scene_prior=Map.scene_graph, d_ST=Map.d_ST,
                              torque_prior=Map.torque_affordance, weight_torque=2.5,
                              value_order=value_order)

    # 7. 彩排准入（U50 五段 + 场景 + 迁移 + 力矩接地 + 价值仲裁 + HRC）
    for chi in cocreated_queue:
        R_lb = ClopperPearsonLower(ReplayTest(chi, trig(D_bal) ∪ boundary_traces))
        F_lb, Rec_lb = ScoutRehearsalCP(chi, Map.frontier_cells, n_front=140)
        S_comp = getattr(chi, 'competition_score', 0)
        scene_ok = (Map.scene_conflict(chi.prov) == 0
                    and Map.transfer_bound(chi.prov) < Map.theta_rec)
        ground_ok = (Map.torque_channel_healthy(chi.prov)
                     and Map.falsification(chi.prov) == 0
                     and Arb_theta(Map.physical_margin(chi.prov),
                                   Map.transfer_bound(chi.prov),
                                   Map.coverage(chi.prov), value_order) == 'deploy')
        if (R_lb>=theta_rep and F_lb>=theta_front and Rec_lb>=theta_rec
            and S_comp>=theta_comp and scene_ok and ground_ok and HRCValid(chi)):
            ShadowRun(chi)
        else:
            M_bus.request_fix(chi.prov, evidence=zeta_ids,
                reason=("physical_falsify_fail" if not ground_ok
                        else "scene_transfer_fail" if not scene_ok else "standard"))

    # 8. 激励结算：数据费 + 期权版税 + 竞赛奖金 + 保费佣金 + HRC 溢价 + 迁移覆盖奖金 + 接地数据奖金
    for chi in skill_registry.all():
        M_bus.settle_revenue(chi, quarter=now.quarter,
                             HRC_premium=Map.HRC_auth_premium(chi),
                             transfer_bonus=Map.transfer_cover_bonus(chi),
                             grounding_bonus=Map.torque_grounding_bonus(chi))

    # 9. 对齐审计结算 + 价值序版本管理（定义 130–131）
    Map.settle_alignment_audit(value_order, quarter=now.quarter)
    if value_order.changed_since(Map.last_value_order):
        Map.expire_all_certs(reason="value_order_updated")
        Map.last_value_order = value_order

    # 10. 发布地图版本 + 证书 v7
    publish(Map.vN, cert_v7=(Map.cert_v6, Map.torque_grounding_summary,
                             M_tau=Map.M_tau, f_G=Map.falsification,
                             A_gap=Map.alignment_gap,
                             value_order=value_order.version,
                             torque_health=Map.torque_channel_status))
```

### 复杂度分析

| 阶段 | 复杂度 | 成本目标 | 备注 |
|---|---|---|---|
| 力矩残差 $r_\tau$ | $O(n_{\text{joint}})$/控制拍 | 控制频率内 | 刚体动力学项，实时 |
| 力旋量反演 $\hat w_{\text{ext}}$ | $O(n_{\text{contact}}\cdot d)$ | 毫秒级 | 正则化最小二乘，接触稀疏 |
| 物理可供性 $A_\tau$ | $O(n_{\text{contact}})$ | 毫秒级 | 摩擦比/柔顺/打滑解析 |
| 语义-物理反证 $f(G)$ | $O(|A_{\text{sem}}|)$ | 毫秒级 | 逐节点置信带比较 |
| 价值仲裁 $\mathrm{Arb}_\theta$ | $O(1)$ | 微秒级 | 字典序比较 |
| 对齐审计 $A_{\text{gap}}$ | $O(|\text{deploy logs}|)$ | 夜间分钟级 | 事后统计，不阻塞部署 |
| 主动物理接地探针 | $O(|\text{route}|)$ | 每季少量 | 低力接触，额外机时 |
| 三场 GP + 迁移核 + 力矩核 | $O(M^2)$，M≈1.2k | 夜间分钟级 | 力矩核作为附加域权重，不增阶 |

**成本对照（vs U50）**:
- **新增**：力矩残差与力旋量反演（复用既有 F/T 传感，边缘实时计算）、主动物理接地探针的低力接触飞行、对齐审计的事后统计、价值序版本管理。
- **减少**：f(G) 把 U50「语义自洽即放行」的盲区堵住，共模失效在**接触后**立刻可见（不再等到跌落后尸检才发现）；字典序仲裁杜绝「覆盖奖励收买安全」的灾难性试错；对齐审计让「阈值即价值」的隐性判断显式化，降低合规审查成本。
- **净效应**：新增成本 ≈ 8% 运营预算（低于 U50 的 10%，因为力矩传感复用既有执行器反馈，接地探针仅在少量未接地格上执行），换来一个**可被物理反驳、且价值可审计**的证书，以及一条**量化的对齐缺口**披露。

### 正确性论证

**引理 8（力矩通道对语义共模失效的独立性）**: 力矩残差 $r_\tau$ 仅是 $(q,\dot q,\ddot q,\tau_{\text{meas}},w_{\text{ext}})$ 的函数，不含语义标签 $(O,A,R)$；故 $A_\tau=T(r_\tau)$ 与语义场景图 $G$ 的语义误差无关。于是对任何保持物理状态不变的语义共模错误 $e_s$，有 $\mathbb E[f(G)\mid e_s]>\mathbb E[f(G)\mid\neg e_s]$，而 $c(G)$ 可以恒为 0。故 f(G) 能检出 c(G) 结构上无法检出的共模失效。∎

**命题 36（字典序仲裁在硬地板下支配加权融合）**: 设加权融合判据为 $\alpha M_\tau+\beta\tilde R+\gamma\,\mathrm{cov}>0$（任意有限权重，$\tilde R$ 为风险的反向得分）。对任意有限 $\alpha,\beta$，存在足够大的覆盖奖励使融合在 $M_\tau<M_{\min}$ 时仍判 deploy；而字典序 $\mathrm{Arb}_\theta$ 仅在 $M_\tau\ge M_{\min}$ 时 deploy。故当价值序含硬物理地板时，$A_{\text{gap}}(\mathrm{Arb}_\theta)\le A_{\text{gap}}(\text{fusion})$，且当覆盖奖励可无界增长时不等式严格。∎

**命题 37（反应式接地的下界）**: 力矩接地是接触依存的：对从未接触的格 φ，$M_\tau(\phi)$ 未定义、$f(G)$ 无法求值。故
$$A_{\text{gap}}\ \ge\ \Pr(\text{未接地即进入 }\phi)\cdot\Pr(\text{该处存在语义误差}).$$
因此力矩接地把**预测性风险**转化为**反应性风险**：它不能替代接触前的场景理解，只能约束接触后的后果。∎

**命题 38（对齐到规格的回退）**: 令实质安全为 $M_\tau\ge M_{\text{safe}}^*$（真实物理极限）。若人类价值序 θ 设置 $M_{\min}(\theta)<M_{\text{safe}}^*$，则 $\mathrm{Arb}_\theta$ 可在 $M_\tau\in[M_{\min}(\theta),M_{\text{safe}}^*)$ 时认证 deploy，即 CertV7 有效但实质不安全。故**对齐到 θ ≠ 实质对齐**：证书有效性条件化于「θ 本身满足安全规范」，而这一点证书无法自证。∎

### 实验设计

- **共模注入下的物理反证检出**: 人工向场景理解注入 5 类错误（反光地面误判平地、透明障碍误判为空、动态物体误判静态、尺度误判、材质误判），对比 c(G) 与 f(G) 的检出率。假设：c(G) 检出率≈0（结构盲），f(G)（力矩接地后）≥85%，平均检出延迟 ≤ 1 个控制拍。
- **力矩残差反演精度**: 以力台/六维力传感器真值标定，测 $\hat w_{\text{ext}}$ 与 μ̂ 的相对误差、打滑检测延迟。假设：稳态力误差 ≤5%，打滑检测延迟 ≤20ms，动态多接触下误差 ≤15%。
- **字典序 vs 加权和的对齐缺口**: 用历史数据回放，同一决策集分别用 Arb_θ 与最优加权和，测 A_gap。假设：$A_{\text{gap}}^{\text{lex}}\le A_{\text{gap}}^{\text{sum}}$，且在覆盖奖励权重上调时差距扩大（验证命题 36）。
- **反应滞后下界**: 改变进入速度与探针前置率，测 A_gap 与检测延迟 τ_d，拟合命题 37 的下界。假设：探针前置率从 0→60% 时 A_gap 单调下降但存在不可消的正下界。
- **主动物理接地效率**: 对比「证伪优先」与「确认优先」两种采集效用，在相同机时下测 f(G) 归零覆盖速度。假设：证伪优先使未接地格清零快 ≥1.6×。
- **价值序扰动与坏规格**: 将 $M_{\min}(\theta)$ 设在真实安全极限之下，验证 CertV7 仍判有效但物理伤害代理指标上升（验证命题 38）。假设：坏规格下假安全率上升 ≥3×，证书无告警。
- **误停/过度保守**: 在正常接触（上下楼、抓取）下测 f(G) 误报率与 halt 率、覆盖损失。假设：正常接触误报 ≤3%，字典序 halt 造成覆盖损失 ≤5%（可接受）。
- **真机季度运营**: UniBot-V1 机队 20 台，双周竞赛 6 轮/季，旗舰 5 台，3 类地形 × 4 季度，完整跑通 U51-TVAC 闭环，产出：证书 v7 版本链、力矩接地日志、f(G) 轨迹、价值序版本链、对齐缺口 A_gap 曲线、锚点/探针成本、数据市场交易量与共创方分红曲线。

### 风险登记 R453–R462（继承 R443–R452）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R453 力矩传感器漂移/标定失效 | 物理接地整体偏移，f(G) 与 M_τ 失真 | 高 | 每次任务前零位标定；双编码器/双传感器冗余；在线摩擦辨识 |
| R454 动态多接触下残差反演病态 | ŵ_ext 不可解，μ̂ 失真 | 中 | 正则化 + 接触先验；多接触时降级为「接地未知」而非猜测 |
| R455 接地滞后，无法预防首次接触 | 未知格首次踏入仍可能跌落 | 高 | 主动物理接地探针前置；未接地格一律 hold 不 deploy |
| R456 价值序 M_min 不可验证 | 硬地板可能设错，对齐失去意义 | 高 | 人类季度审计 + 安全上限硬编码；坏规格告警 |
| R457 字典序过保守，正常接触误触发 halt | 覆盖萎缩，可用性下降 | 中 | f(G) 置信带按接触类型校准；正常接触白名单 |
| R458 对齐到坏规格仍判有效 | 证书合规但实质不安全 | 高 | **最大风险**见下；证书强制披露 value_order 与 M_min，并标注「有效性条件化于价值序满足安全规范」 |
| R459 f(G) 置信带 σ_τ 设定影响误报/漏报 | 过窄漏检、过宽误停 | 中 | 按地形/接触类型分层标定；在线校准 σ_τ |
| R460 力矩与语义共享机械结构 | 同一关节故障同时污染两路，相关性非零 | 中 | 关键格用独立物理通道（力台/测距/触觉皮肤）交叉 |
| R461 主动接地探针本身诱发跌倒 | 低力探针仍可能扰动不稳定地形 | 中 | 探针力上限 + 探针前先低成本侦察；失败计入尸检 |
| R462 「有安全案」的虚假确定感 | 决策者误信安全案=安全 | 高 | 证书同时报 A_gap、f(G)、value_order 版本与接地覆盖率，禁止只报「有效」 |

**最大风险**: **接地的滞后性与价值序的无穷回退**——力矩只在接触时响应，它证伪的是**已经发生**的物理事件（你是在打滑的那一刻才知道地面反光），对尚未踏入的格子无能为力（命题 37），因此 U51 只是把 U50 的「静默乐观失效」换成了「迟到但诚实的失效」；而「价值对齐」把「阈值对不对」换成了「价值序对不对」，后者和前者一样不可验证（命题 38），只是多了一层宪法修辞。最深的版本：机器人可以**忠实执行一个人类给的、本身不安全的价值序**（授权「覆盖优先、容忍跌倒」），对齐机制会把它认证为「对齐」——对齐到一个坏规格，在实质意义上仍是失配。于是 U51 用「物理接地 + 价值立宪」的漂亮结构，可能只是把一个不可判定的问题从阈值搬到了价值序，并用安全案的形式给了它更强的说服力。**唯一的结构性约束**是：证书必须把「价值序本身」当作一等公民披露（版本、M_min、审计记录），并允许人类随时撤回——否则安全案就退化为用更精致的数学与更庄严的措辞，掩盖一个更深的规范空洞。

### 风险累计 vs U47 → U48 → U49 → U50 → U51

- **U47→U48**: 采样偏差 → 金融定价 → 市场对齐
- **U48→U49**: 金融定价 → 实时风险状态（FM-SLAM-HRC） → 可审计决策链
- **U49→U50**: 独立误差相加 → 共享场景图的迁移风险上界 → 从「多层验证」到「单一坐标系 + 共模对冲」
- **U50→U51**: 单一坐标系 → 物理接地（力矩可证伪）+ 价值立宪（价值可授权） → 从「可迁移上界」到「可被物理反驳、且价值可审计的安全案」
- **跨越**: 每一轮都在前一轮上改进而非推倒，但复杂度与**规范性负担**持续上升：U50 用理论优雅（迁移界）换来循环依赖（上界有效性依赖场景理解），U51 用物理与价值两个新维度对冲该依赖，却又引入两个新的不可判定点——物理接地的**反应滞后**与价值序的**规格回退**。因此 U51 的诚实之处不在于「更安全」，而在于它把「安全案的有效性本身」显式条件化：接地覆盖率、力矩通道健康、价值序版本与对齐缺口都必须一并披露，否则就是用一个更庄严的框架掩盖一个更深的空洞。
<!-- ARTIFACT:END -->
MARKER123
