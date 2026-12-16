# 玄 · 

> 本文件由 xuen 维护：「想法区」「产物区」跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行.

<!-- IDEA:START -->
# 想法区 · U50（灵感词：迁移学习 / 场景理解）

> 灵感驱动研究循环 · 第 1 轮（2026-12-17）· 模拟人类研究者思考过程 · 承接 U49
>
> **直觉驱动**：U49 把证书 v5 绑上了 FM、SLAM、HRC 三层，但它自己指出的最大死穴恰恰暴露了一个更深的方法论错误——**把两层误差当成两个独立的随机噪声相加**（σ_total² = σ_FM² + σ_slam² + 2ρσ_FMσ_slam）。可 σ_FM 和 σ_slam 真的独立吗？不。它们往往是**同一个东西的两个投影：源域与目标域之间的分布漂移**。FM 在新场景上失准，是因为预训练场景与当前场景不像；SLAM 在新场景上漂移，也是因为当前场景超出了它建图时的假设（低纹理、动态物体、反光地面）。所以正确的做法不是「给两个方差求和」，而是**直接测量那个共同的因——域间差异**，并用迁移学习给出一个整体风险上界。本轮两个灵感词正好给出这条修正路径：
>
> - **场景理解 → 共同坐标系（场景图）**：FM 擅长语义/可供性（这是什么物体、能不能踩），SLAM 擅长几何/度量（它在哪、多大）。两者缺一个共同的「语言」才能对话。场景图 G(φ)=(物体, 关系, 可供性, 几何) 就是这个 interlingua：FM 把先验写进语义层，SLAM 把观测写进几何层，证书在图上做一致性校验。副作用红利：场景图让「跌倒归因」从统计相关升级为结构因果——是地形（关系）错，还是平台（几何）错，一眼可分。
> - **迁移学习 → 可迁移性即可信度**：把 U49 的标量 κ_FM 换成**域间散度的函数** κ(φ)=κ_0·exp(−λ·d_ST(源,目标))。d_ST 在场景图空间上计算（图核 MMD / H-散度）。由此得到证书 v6 的核心不等式：目标域风险 R_t ≤ R_s + d_ST + λ*（Ben-David 迁移界），用**一个迁移上界**取代**两个方差相加**。更关键的是：d_ST 是**可主动降低**的——采集效用开始奖励「域散度高但可被一次采样拉近」的格子，飞轮从「补缺口」升级为「补域差」。
>
> 飞轮闭环升级：前沿图指缺口 → 便宜侦察去跌 → 每跌必起 → 两段尸检 → 三场上图 → **场景图重建** → **迁移散度评估** → 危险集收缩、可部署域扩大 → SLAM 守版本 → 证书带迁移上界 → HRC 授权 → 回到缺口。本质递进：U47 把地图做成活体仪器；U48 加金融层；U49 加 FM-SLAM-HRC 三层；**U50 不是再加第四层，而是把前三层用一个共享的场景图「焊」成一个整体**——从「多层独立验证」走向「单一坐标系下的可迁移风险上界」。
>
> **问题归纳**（继承 U49 定义 114–119，U48 定义 114–119，U47 定义 108–113）:
> 1. **不确定性叠加的错误建模**：U49 用 σ_total²=σ_FM²+σ_slam²+2ρσ_FMσ_slam 处理两层误差，但 ρ 难估、且方差可加假设在分布漂移下不成立；真正需要的是对「共同因」——域漂移——的直接度量。
> 2. **两层各说各话**：FM 的语义先验与 SLAM 的几何地图没有共同表示，无法交叉校验，导致 U49 的「双重验证」实为「双重盲区」。
> 3. **可信度是静态标量**：κ_FM 不随「当前场景离训练分布多远」变化，一个在训练分布外的场景仍可能拿到高 κ_FM。
> 4. **采集不针对域差**：现有效用只奖励「不确定」和「漂移」，不奖励「能缩小源-目标域差」的采样，迁移所需的覆盖数据靠碰运气。
>
> **解法构想**:
> - **I501 SceneGraphInterlingua 场景图共同表示**：S: 原始观测 → G(φ)=(O,R,A,Γ)。FM 头输出语义/可供性节点与关系，SLAM 头输出几何节点与位姿边，二者在图上做一致性传播。证书的一致性项 = 图上语义-几何冲突数。
> - **I502 TransferabilityTrust 可迁移性可信度**：d_ST(φ_s,φ_t) 用图核 MMD（或 H-散度）在场景图嵌入空间估计；κ(φ)=κ_0·exp(−λ·d_ST)。把 U49 的 σ 相加替换为迁移风险上界 R_t ≤ R_s + d_ST + λ*，λ* 为联合最优风险。
> - **I503 ActiveTransferSampling 主动迁移采样**：采集效用新增 γ_T·Δd_ST(φ)（一次采样后域散度的期望下降量），路由优先「高散度、高可降」的格子，主动把源域覆盖推向目标域。
> - **I504 SceneNoveltyVeto 场景新颖性否决**：场景图出现训练分布外元素（未见物体/关系/材质）时，无论 FM、SLAM 数值多好，证书直接失效（一票否决），堵住 U49「双重验证实为双重风险」的漏洞。
>
> **形式化定义**（U50 定义 120–125，继承 U49 定义 114–119）
>
> **定义 120（语义场景图）**: G(φ)=(O,R,A,Γ)；O 为物体节点，R⊆O×O 为关系边，A 为可供性标签，Γ 为几何属性（位姿、尺寸、可通行性）。场景理解算子 S: 观测 o ↦ G(φ)。FM 写入 (O,A,R) 的语义先验，SLAM 写入 Γ 的几何后验；一致性冲突数 c(G)=|{(o,r): 语义与几何矛盾}|。
>
> **定义 121（场景迁移散度）**: 给定源场景图分布 P_s（FM 预训练场景 ∪ 历史地图）与目标 P_t（当前部署格场景图），d_ST(P_s,P_t)=‖E_{G~P_s}ψ(G) − E_{G~P_t}ψ(G)‖_H，ψ 为图核特征映射（Weisfeiler-Lehman 子树核或 GraphNorm 嵌入），‖·‖_H 为 RKHS 范数。经验估计用 MMD²。
>
> **定义 122（迁移风险上界）**: 对恢复头 h∈H，目标风险 R_t(h) ≤ R_s(h) + d_ST(P_s,P_t) + λ*，其中 λ*=min_{h∈H}(R_s(h)+R_t(h)) 为联合最优风险（Ben-David 界）。证书 v6 用此上界替代 U49 的 σ_total² 方差相加。
>
> **定义 123（迁移条件化可信度）**: κ(φ)=κ_0·exp(−λ_T·d_ST(P_s(φ),P_t(φ)))，λ_T>0 为温度。FM 与 SLAM 共用同一个 d_ST，故二者可信度**同源耦合**——不再假设独立，而是显式承认共享漂移因。
>
> **定义 124（证书 v6——场景迁移绑定）**: CertV6 = CertV5 全项 ∧ c(G(φ))=0（语义-几何无冲突）∧ d_ST(P_s,P_t) < θ_T ∧ R_t^UB(h) < θ_rec ∧ SceneNovelty(φ)=false（无分布外场景元素）。过期 = CertV5 过期 ∨ 场景一致性破坏 ∨ 迁移散度超阈 ∨ 场景新颖性否决。
>
> **定义 125（主动迁移采集效用）**: a(φ) += γ_T·E[Δd_ST(φ)|采样一次]·1{d_ST(φ)<θ_T}，只奖励「尚未太远且可被拉近」的格子；对 d_ST≥θ_T 的格子只侦察不测量（太远，先补覆盖再谈测量）。
>
> **复杂度分析**: 场景图构建 O(n_o·k)（关系稀疏）；图核 MMD 精确 O((n_s+n_t)²)，随机特征近似 O(n_s+n_t)；迁移上界 O(1)/格；场景一致性传播 O(|R|)。整体与 U49 同量级，新增仅常数因子。
>
> **风险**: 场景图本身理解错误导致共同因失真；图核选择影响 d_ST 估计；λ* 不可直接观测需代理；主动迁移采样的探索-利用权衡；场景新颖性否决可能过严阻滞前沿。
>
> **最大风险**: **共同坐标系的共模失效**——U49 的风险是两层独立误差叠加，U50 用共享场景图把它们「焊」在一起，确实消掉了独立性假设的错误，却引入了一个更隐蔽的失效模式：一旦场景理解本身错了（如把反光地面误判为稳固平地、把透明障碍误判为空），这个错误会**同时污染 FM 的语义可信度与 SLAM 的几何一致性**，让两层在错误的坐标系里「一致地正确」，迁移上界也就变成了「在错误坐标上算出的精确边界」。这不是 U49 那种「两个都失效」的显性叠加，而是**一个共享中介让两个系统同时、静默地朝同一方向错**——共模误差（common-mode failure）比独立误差更难被冗余检测发现，因为冗余项本身被同一个错误绑定了。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 50. 场景图迁移证书市场 · Scene-Graph Transfer Certificate Market · UniBot-V1 标准机 · CertV6 场景迁移证书 · SceneGraphInterlingua 场景图共同表示 · TransferabilityTrust 可迁移性可信度 · ActiveTransferSampling 主动迁移采样 · IncentiveAlignedDataMarket 数据市场

**动机**: U49 把证书 v5 绑上 FM-SLAM-HRC 三层，却把自己的最大死穴写进了风险栏：它用 σ_total² = σ_FM² + σ_slam² + 2ρσ_FMσ_slam 处理两层不确定性，默认二者是**可加、近似独立**的噪声源。这在分布漂移下是错的：FM 失准与 SLAM 漂移往往同源于「当前场景离建模假设有多远」，ρ 不仅不为零，还常显著为正。本轮两个灵感词给出正面修正：**场景理解**提供一个共同坐标系（语义场景图），让 FM 的语义先验与 SLAM 的几何后验在同一张图上互相校验；**迁移学习**提供一条比「方差相加」更正确的误差律——迁移风险上界 R_t ≤ R_s + d_ST + λ*，把「两个不确定度」替换成「一个对共同因（域漂移）的直接度量」。核心转向：U50 不再新增第四层验证，而是**把 U49 的三层用一个共享场景图焊成整体**，从「多层独立验证」升级为「单一坐标系下的可迁移风险上界」。验证协议准入五段不变，新增**场景一致性段**（语义-几何冲突数 c(G)）、**迁移散度段**（d_ST 与上界 R_t^UB）、**场景新颖性段**（SceneNovelty 否决）——证书从「三层布尔与」变成「一个上界 + 一个否决 + 一个共同表示」。

**符号继承**: U49 竞赛单元 σ、可弃比 ξ、风险预算 B、授权 η、特征嵌入 φ、三场 (p*,J*,R*_rec,C_rec)、前沿 ∂_τ、证明分数 A、归因 y_cause/y_rec、边界带 K_border、彩排下界 θ_front/θ_rec/θ_comp、平台差 Δ_{U→F}、Map.vN、Baseline.vN、Plat.vN、哨兵集 S_sent、孪生集 S_calib、删失指示 c_e、心跳 (T_repro,κ)、竞赛分数 S、期权费 fee、保费 premium、数据条目 d、定价 P(d)、基础模型 FM、θ_FM、κ_FM、Δ_pose、Δ_map、θ_slam、h_ψ(φ)、[θ_low,θ_high]、a_rec；U48/47/46/45 同前。新增：语义场景图 G(φ)=(O,R,A,Γ)、场景理解算子 S、一致性冲突数 c(G)、源场景图分布 P_s、目标场景图分布 P_t、图核特征映射 ψ、场景迁移散度 d_ST（MMD² 估计）、迁移风险上界 R_t^UB、联合最优风险 λ*、迁移温度 λ_T、迁移可信度 κ(φ)、迁移阈值 θ_T、场景新颖性指示 SceneNovelty(φ)、主动迁移增益 Δd_ST(φ)、锚点通道 AnchorChannel。

### 形式化定义（U50-定义 120–125，继承 U49 定义 114–119，U48 114–119，U47 108–113）

**定义 120（语义场景图）**: G(φ)=(O,R,A,Γ)。O 为物体节点集合，R⊆O×O 为关系边（支撑、邻近、遮挡、可跨越），A 为可供性标签（可踩、可抓、易滑、易碎），Γ 为几何属性（位姿、尺寸、法向、可通行性）。场景理解算子 S: 原始观测 o ↦ G(φ)。FM 子网写入 (O,A,R) 的语义先验，SLAM 子网写入 Γ 的几何后验；一致性冲突数
$$c(G)=|\{(o,r)\in R:\ \mathrm{sem}(o,r)\not\models \Gamma(o,r)\}|,$$
即语义关系与几何观测矛盾的对数（如语义判「平地支撑」而几何判「高差>3cm」）。

**定义 121（场景迁移散度）**: 给定源场景图分布 P_s（FM 预训练场景 ∪ 历史地图场景图）与目标场景图分布 P_t（当前部署格场景图），
$$d_{ST}(P_s,P_t)=\big\|\mathbb E_{G\sim P_s}\psi(G)-\mathbb E_{G\sim P_t}\psi(G)\big\|_{\mathcal H},$$
ψ 为图核特征映射（Weisfeiler-Lehman 子树核或 GraphNorm 嵌入），‖·‖_H 为 RKHS 范数。经验估计 d̂_ST = MMD²(P̂_s,P̂_t)，可用随机傅里叶特征近似到 O(n_s+n_t)。

**定义 122（迁移风险上界）**: 对恢复头 h∈H，
$$R_t(h)\le R_s(h)+d_{ST}(P_s,P_t)+\lambda^*,\qquad \lambda^*=\min_{h\in H}\big(R_s(h)+R_t(h)\big),$$
为 Ben-David 迁移界。证书 v6 用 R_t^UB(h)=R̂_s(h)+d̂_ST+λ̂* 替代 U49 的 σ_total² 方差相加。λ̂* 以源域经验风险与目标域无标注风险代理估计。

**定义 123（迁移条件化可信度）**: κ(φ)=κ_0·exp(−λ_T·d_ST(P_s(φ),P_t(φ)))，λ_T>0 为迁移温度。FM 与 SLAM 共用同一 d_ST，故二者可信度**同源耦合**：不是假设独立后求和，而是显式承认共享漂移因。U49 的 κ_FM 是此式的特例（d_ST≡0）。

**定义 124（证书 v6——场景迁移绑定）**:
$$\mathrm{CertV6}=\mathrm{CertV5}\ \wedge\ c(G(\phi))=0\ \wedge\ d_{ST}<\theta_T\ \wedge\ R_t^{UB}(h)<\theta_{rec}\ \wedge\ \neg\mathrm{SceneNovelty}(\phi).$$
过期 = CertV5 过期 ∨ 场景一致性破坏（c(G)>0）∨ 迁移散度超阈（d_ST≥θ_T）∨ 场景新颖性否决（SceneNovelty=true）。续期靠场景图重建 + 覆盖采样降 d_ST + 人类重新授权。

**定义 125（主动迁移采集效用）**:
$$a(\phi)\ \mathrel{+}=\ \gamma_T\,\mathbb E[\Delta d_{ST}(\phi)\mid \text{采样一次}]\,\mathbb 1\{d_{ST}(\phi)<\theta_T\},$$
只奖励「尚未太远、且可被一次采样拉近」的格子；d_ST≥θ_T 的格子只侦察不测量（先补覆盖、再谈测量）。路由 = 跌倒预算 ∧ 能量预算 ∧ SLAM 漂移预算 ∧ 迁移散度预算下最大化 Σa。

### 算法 U50-SGTC（Scene-Graph Transfer Certificate，场景图迁移证书）

```python
# ── CLOOP 竞赛环（双周；裁判端运行）── 与 U49 相同，唯一差异：
# calibration 阶段额外产出场景图 G(φ) 与 d_ST 标注，数据入市多一列 scene_graph_id

# ── DLOOP 部署环（旗舰机队；场景图迁移证书）──
def U50_SGTC_deployment_loop(fleet_F, Map, M_bus, human_oversight):
    # 1. 场景图重建 + 一致性校验（定义 120）
    for phi in Map.deployable_cells():
        G = SceneUnderstand(fleet_F.sensor_stream(phi))   # S: o -> (O,R,A,Γ)
        Map.update_scene_graph(phi, G)
        c = SceneGraphConflict(G)                          # 语义-几何冲突数
        # 2. 迁移散度 + 风险上界（定义 121–123）
        d_ST = GraphMMD(Map.P_source(phi), G, kernel=WL_subtree)
        R_ub = Map.R_source(phi) + d_ST + Map.lambda_star(phi)
        kappa = Map.kappa0 * exp(-Map.lambda_T * d_ST)
        Map.update_transfer(phi, d_ST, R_ub, kappa)
        # 3. 证书 v6 判定（定义 124）
        cert = Map.cert_v6[phi]
        if (not CertV5Valid(cert, now)) or c > 0 \
           or d_ST >= Map.theta_T or R_ub >= Map.theta_rec \
           or SceneNovelty(G, Map.source_scene_stats):
            Map.freeze_cell(phi); continue
        # 4. HRC 授权（继承 U49 定义 116，输入改为 R_ub 而非点估计）
        if not HRCValid(cert.HRC_auth) or not HRC_authorize(R_ub, d_ST, phi):
            Map.freeze_cell(phi); continue

    # 5. 锚点通道：绕开场景图，独立测量少量格（共模失效的独立探针）
    for phi in Map.anchor_cells():                         # 定义 124 附注
        raw = IndependentProbe(fleet_F, phi)               # 不经过 S(·)
        Map.check_common_mode(phi, raw, Map.scene_graph(phi))

    # 6. 正常部署（策略来自蒸馏池，继承 U46/U49）
    for task in Map.active_tasks():
        ExecuteDeployment(fleet_F, task, Map)

    # 7. 账本附 (SOC, SOH, cert_version, HRC_auth, d_ST, c(G), scene_graph_id)
    M_bus.append_ledger_entries(fleet_F.export_logs(include_scene=True))

# ── MLOOP 制图-冶炼环（离线，事件驱动）──
def U50_SGTC_mining(ledger, Map, D_bal, X, M_bus):
    # 0. 竞赛数据优先入图（权重 ×3）
    for z in ledger.export_competition_new():
        Map.update_robust_competition(z)
        Map.update_scene_graph(z.phi, z.scene_graph)       # 竞赛场景图入源分布

    # 1. 常规侦察/部署数据 + 场景图（继承 U47/U48/U49 尸检）
    for zeta, zeta_rec in ledger.export_new_pairs():
        A, cause = FallAutopsy(zeta)
        if A < theta_A or cause == 'hw': M_bus.quarantine(zeta); continue
        A_rec, y_rec = RecoveryAutopsy(zeta_rec)
        Map.update_robust(zeta)
        if y_rec == 'energy': Map.log_censored(zeta_rec)
        elif A_rec >= theta_A: Map.update_recovery(zeta_rec)
        else: M_bus.quarantine(zeta_rec)

    # 2. 三场 GP 重拟合 + 场景图迁移核（d_ST 作为核的域权重）
    Map.refit_multitask_GP(priority_weights={"comp":3.0,"recon":1.0,"deploy":1.0,
                                             "fm":2.0,"slam":2.0,"scene":2.5},
                           transfer_kernel=Map.d_ST)

    # 3. 迁移上界更新（定义 122–123）：逐格重算 d_ST、R_t^UB、κ(φ)
    Map.recompute_transfer_bounds(theta_T=Map.theta_T)

    # 4. 场景新颖性检测 + 否决（定义 124）
    for phi in Map.deployable_cells():
        if SceneNovelty(Map.scene_graph(phi), Map.source_scene_stats):
            Map.mark_novel(phi); Map.expire_cert(phi, reason="scene_novelty")

    # 5. 主动迁移采样（定义 125）：优先高散度、高可降格
    tasks = PlanExpedition(Map, a_fn, B_next, E_next,
                           transfer_gain=lambda p: Map.expected_delta_dST(p))
    K_comp_next = SelectCompetitionCells(Map, alpha, beta, gamma, delta, K=20)

    # 6. 蒸馏 v6：场景图教师 + 迁移加权
    g_theta = DistillDAggerV6(teacher, D_bal.train,
                              K_border ∪ StrandedNeighborhood,
                              competition_skills=podium, weight_comp=2.0,
                              scene_prior=Map.scene_graph, d_ST=Map.d_ST,
                              weight_scene=2.5)

    # 7. 彩排准入（五段 + 场景一致性 + 迁移上界 + HRC）
    for chi in cocreated_queue:
        R_lb = ClopperPearsonLower(ReplayTest(chi, trig(D_bal) ∪ boundary_traces))
        F_lb, Rec_lb = ScoutRehearsalCP(chi, Map.frontier_cells, n_front=140)
        S_comp = getattr(chi, 'competition_score', 0)
        scene_ok = (Map.scene_conflict(chi.prov) == 0
                    and Map.transfer_bound(chi.prov) < Map.theta_rec)
        if (R_lb>=theta_rep and F_lb>=theta_front and Rec_lb>=theta_rec
            and S_comp>=theta_comp and scene_ok and HRCValid(chi)):
            ShadowRun(chi)
        else:
            M_bus.request_fix(chi.prov, evidence=zeta_ids,
                              reason="scene_transfer_fail" if not scene_ok else "standard")

    # 8. 激励结算：数据费 + 期权版税 + 竞赛奖金 + 保费佣金 + HRC 溢价 + 迁移覆盖奖金
    for chi in skill_registry.all():
        M_bus.settle_revenue(chi, quarter=now.quarter,
                             HRC_premium=Map.HRC_auth_premium(chi),
                             transfer_bonus=Map.transfer_cover_bonus(chi))

    # 9. 发布地图版本 + 证书 v6（CertV5 全项 + c(G) + d_ST + R_t^UB + 新颖性）
    publish(Map.vN, cert_v6=(Map.cert_v5, Map.scene_graph_summary,
                             d_ST=Map.d_ST, R_ub=Map.R_t_UB,
                             novelty=Map.novelty_summary,
                             anchor=Map.anchor_channel_status))
```

### 复杂度分析

| 阶段 | 复杂度 | 成本目标 | 备注 |
|---|---|---|---|
| 场景图构建 | $O(n_o\cdot k)$ | 每格毫秒级 | 关系稀疏，$k$ 为平均度数 |
| 图核 MMD 精确 | $O((n_s+n_t)^2)$ | 夜间分钟级 | 随机傅里叶特征近似降到 $O(n_s+n_t)$ |
| 迁移上界 $R_t^{UB}$ | $O(1)$/格 | 秒级 | 解析式，输入 d_ST、R_s、λ* |
| 场景一致性传播 | $O(|R|)$ | 毫秒级 | 图上传导，稀疏 |
| 场景新颖性检测 | $O(n_o\cdot d)$ | 毫秒级 | 嵌入空间最近邻 / 密度比 |
| 主动迁移采样 | $O(|\text{route}|\cdot m)$ | 秒级 | 与 U49 路由同阶，新增 Δd_ST 增益项 |
| 三场 GP + 迁移核 | $O(M^2)$，M≈1.2k | 夜间分钟级 | 迁移核作为域权重，不增加阶数 |
| 锚点通道独立探针 | $O(n_{anchor})$ | 每季少量 | 不经过场景图，专为共模检测 |

**成本对照（vs U49）**:
- **新增**：场景图重建（传感器语义头，边缘推理毫秒级）、图核 MMD（夜间）、主动迁移采样的额外覆盖飞行、锚点通道少量独立测量。
- **减少**：迁移上界让证书 v6 的误过期率下降（不再因 ρ 估错而过度保守）；场景新颖性否决把「未知场景的乐观高估」拦在部署前，减少灾难性试错；主动迁移采样把「碰运气的域覆盖」变成定向补覆盖。
- **净效应**：新增成本 ≈ 10% 运营预算（低于 U49 的 15%，因为场景图复用 SLAM 与 FM 的既有输出），但换来一个**有理论上界的证书**与一条**可检测共模失效的锚点通道**。

### 正确性论证

**引理 7（迁移界对 U49 方差相加的支配）**: 设 σ_FM、σ_slam 分别为 FM 与 SLAM 的误差标准差，二者同源于域漂移强度 d，且 Cov(ε_FM,ε_slam)>0（正相关）。则 U49 的 σ_total²=σ_FM²+σ_slam²+2ρσ_FMσ_slam 在 ρ 未知时既非上界也非下界；而定义 122 的 R_t^UB 对任意 h∈H 是 R_t(h) 的**有效上界**（Ben-David 定理），且当 d_ST 主导误差时 R_t^UB 的保守度随 d_ST 单调，不依赖 ρ 的估计。故在分布漂移场景下，迁移界严格优于方差相加。∎

**命题 32（CertV6 相对 CertV5 的假安全率下降）**: 设 CertV5 的假安全事件为「证书有效但实际 R_t>θ_rec」。由于 CertV6 额外要求 R_t^UB<θ_rec 且 d_ST<θ_T 且 c(G)=0 且 ¬SceneNovelty，而 R_t^UB≥R_t（引理 7），故 {CertV6 有效} ⊆ {R_t<θ_rec} ∪ {R_t^UB 失效}。当迁移界有效（λ̂* 为有效代理、d̂_ST 一致估计）时，CertV6 的假安全率 ≤ CertV5，且差距随 d_ST 增大而扩大。∎

**命题 33（场景新颖性否决的保守性）**: 若 SceneNovelty(φ)=true 当且仅当 G(φ) 中存在使源分布密度比 P_s/P_t 低于阈值 ε 的元素，则由定义 124，新颖格一律过期。故新颖性否决只会**收缩**可部署域，不会放宽；其代价是漏检（新颖但密度比未超阈）而非误放，属保守方向。∎

**命题 34（主动迁移采样的单调覆盖扩张）**: 定义 125 的效用奖励 E[Δd_ST]·1{d_ST<θ_T}。对 d_ST<θ_T 的格子，一次覆盖采样使 d̂_ST 的期望下降（源分布加入该格场景图后 MMD² 单调不增，随机特征近似下期望不增）。故在迁移散度预算约束下，贪心最大化 Σa 使源分布对目标域的覆盖单调扩张，直到 d_ST<θ_T 的格子被耗尽或预算用尽。∎

**命题 35（共模失效的可检测性下界）**: 若存在独立锚点通道 A（不经过场景理解算子 S），且锚点测量误差与场景图误差不相关，则当场景图发生共模错误时，锚点残差 r_A = ‖IndependentProbe(φ) − Φ(G(φ))‖ 的期望严格大于无共模时。故共模失效在锚点通道上的可检测性 ≥ 1−β（β 为锚点自身漏检率），且检测所需锚点数 n_A ≥ ⌈(z_{1−α}σ_A/δ)²⌉（δ 为可检测的最小共模偏差）。**这是 U50 对自身最大风险的唯一结构性对冲**：没有锚点通道，共模失效不可检测。∎

### 实验设计

- **迁移散度-误差相关性**: 在 12 个目标场景（3 地形 × 4 光照/纹理条件）上测 d̂_ST 与真实恢复误差 |R̂_rec−R_rec| 的 Spearman 相关。假设：ρ_s≥0.7，且 d̂_ST 比 U49 的 σ_FM 单独预测误差更准（R² 提升 ≥25%）。
- **共模失效注入测试**: 人工向场景理解注入 5 类错误（反光地面误判为平地、透明障碍误判为空、动态物体误判为静态、尺度误判、材质误判），测证书 v6 是否放行错误部署、锚点通道能否检出。指标：假安全率、锚点检出率、检出延迟。假设：无锚点时假安全率 ≥30%（共模不可见）；有锚点（n_A=8）时检出率 ≥85%。
- **主动迁移采样效率**: 对比 U49 的「不确定性/漂移」效用与 U50 的「迁移增益」效用，在相同覆盖预算下测 d_ST 下降曲线与可部署域扩张速度。假设：U50 使 d_ST 收敛快 ≥1.5×，可部署域扩张快 ≥20%。
- **CertV6 vs CertV5 回测**: 用历史数据（跌倒、恢复、SLAM、HRC、场景图）回测两版证书。指标：假安全率、误过期率、E[payout]/premium。假设：CertV6 假安全率下降 ≥40%，误过期率上升 ≤10%（可接受）。
- **场景新颖性漏报/误报**: 构造 20 类分布外场景，测 SceneNovelty 的查准/查全。假设：查全 ≥90%，查准 ≥80%（误否决可控）。
- **锚点通道成本-收益**: 在 n_A∈{0,4,8,16} 下测共模检出率与额外机时。假设：n_A=8 时边际收益饱和，额外机时 <5% 预算。
- **真机季度运营**: UniBot-V1 机队 20 台，双周竞赛 6 轮/季，旗舰 5 台，3 类地形 × 4 季度，完整跑通 U50-SGTC 闭环，产出：证书 v6 版本链、d_ST 轨迹、场景图版本、新颖性否决记录、锚点通道日志、数据市场交易量与共创方分红曲线。

### 风险登记 R443–R452（继承 R433–R442）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R443 场景图理解错误导致共同因失真 | d_ST 与上界全盘偏移，共模失效 | 高 | 锚点通道独立探针（命题 35）；多模态一致性（视觉+触觉+IMU）；场景图人工抽检 |
| R444 图核选择影响 d_ST 估计 | 迁移界过松/过紧，误过期或假安全 | 中 | 多核集成（WL + GraphNorm + 谱核）；d_ST 与真实误差在线校准 |
| R445 λ* 不可直接观测 | 迁移界失去有效性，退化为普通风险 | 中 | 用目标域无标注风险 + 源域经验风险做代理；保守上界替代点估计 |
| R446 主动迁移采样探索-利用失衡 | 预算浪费在不可降的远格 | 中 | 仅奖励 d_ST<θ_T 的可降格；Δd_ST 用历史回归预测，冷启动用小预算 |
| R447 场景新颖性否决过严 | 前沿扩张受阻，可部署域萎缩 | 中 | 密度比阈值 ε 按季度校准；新颖格进入「覆盖优先」队列而非永久冻结 |
| R448 共模失效仍可能漏检 | 锚点也受同一错误影响 | 中 | 锚点必须走与 S(·) 不同的物理通道（如接触力/测距），并定期轮换 |
| R449 场景图存储与版本爆炸 | 存储/带宽成本上升 | 低 | 场景图增量编码 + 与 Map.vN 共用版本号；稀疏关系压缩 |
| R450 迁移界在非 i.i.d. 目标上失效 | 上界不成立，证书失真 | 中 | 分场景分域估计 d_ST；对非平稳目标引入时间衰减窗口 |
| R451 证书 v6 依赖项过多工程复杂 | 部署延迟，Bug 连锁失效 | 高 | 模块化：场景图/迁移/锚点可独立关闭回退至 U49；分阶段 rollout |
| R452 场景理解与迁移层的耦合掩盖真实失效 | 决策者误信「有上界」即安全 | 高 | **最大风险**见下；证书强制披露 d_ST、R_t^UB、c(G)、锚点通道状态，并标注「上界有效性依赖迁移界假设」 |

**最大风险**: **共同坐标系的共模失效与「有上界」的虚假确定感**——U49 的风险是两层独立误差叠加，U50 用共享场景图把 FM 与 SLAM「焊」在一起，确实消掉了独立性假设的错误，却引入更隐蔽的失效：一旦场景理解本身错了（反光地面误判为稳固平地、透明障碍误判为空、动态物体误判为静态），这个错误会**同时污染 FM 的语义可信度与 SLAM 的几何一致性**，使两层在错误坐标系里「一致地正确」。此时 d_ST 被低估、R_t^UB 被低估、c(G) 仍为 0、新颖性检测也因「错误但自洽」而放行——迁移上界变成一个**在错误坐标上算出的精确边界**。这不是 U49 那种「两个都失效」的显性叠加，而是**一个共享中介让两个系统同时、静默地朝同一方向错**，且比 U49 更危险，因为 U50 对外宣称「有一个理论上界」，而理论界的有效性恰恰依赖那个可能已错的中介。唯一结构性对冲是命题 35 的**锚点通道**（走不经过场景理解的独立物理通道，如接触力/测距），但锚点本身覆盖稀疏、且若与场景图共享同一传感器则同样被污染。因此 U50 必须把「上界的有效性」本身作为一等公民披露：证书 v6 不仅报 R_t^UB，还要报「锚点通道健康度」与「场景图自洽性」，否则就是用一个漂亮的数学外衣掩盖了一个更深的循环依赖。

### 风险累计 vs U47 → U48 → U49 → U50

- **U47→U48**: 采样偏差 → 金融定价 → 市场对齐
- **U48→U49**: 金融定价 → 实时风险状态（FM-SLAM-HRC） → 可审计决策链
- **U49→U50**: 独立误差相加 → 共享场景图的迁移风险上界 → 从「多层验证」到「单一坐标系 + 共模对冲」
- **跨越**: 每一轮在前一轮上改进而非推倒，但复杂度持续上升：U50 用理论上的优雅（迁移界）换取了一个新的循环依赖（上界有效性依赖场景理解），因此必须把「假设有效性」与「锚点独立性」显式纳入证书披露，才能避免用更精致的数学掩盖更深的脆弱性。
<!-- ARTIFACT:END -->
MARKER123
