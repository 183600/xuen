# 玄 · 

> 本文件由 xuen 维护：「想法区」「产物区」跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 想法区 · U47（灵感词：跌倒恢复 / 电池管理 / 基线复现）

> 灵感驱动研究循环 · 第 1 轮（2026-12-16）· 模拟人类研究者思考过程 · 承接 U46

**直觉驱动**：U46 造出了「允许跌倒」的角色，但结尾自己招供了最大死穴：失败前沿是在侦察平台动力学上测绘的，Δ_plat 只是出厂校准里的一个假设数，错误地图可能被五段门控背书。而且 U46 的跌倒样本有个没言明的下半场：跌倒之后呢？尸检写完死亡证明，机体躺在前沿格上——躺着的侦察机不回家，远征就死了。本轮三个灵感词恰好是补这个下半场、拆那个死穴的三块料，拼成接在 U46 飞轮上的**恢复-基线双环**：

- **跌倒恢复 → 跌倒的中点化**：U46 只收集死亡证明，U47 收集康复记录。「每跌必起」：每次跌倒强制触发一次恢复尝试，起不来必须说出原因（没电？策略不行？脚被楔住？）。恢复成功率 R\*(φ,j) 升格为地图第三场，危险集重新定义——**摔不可怕，摔了起不来才可怕**；恢复可靠的格子即使 p>τ 也可部署，可部署域反而扩大。副作用红利：U46 最稀缺的数据（恢复轨迹）由「为跌倒而设计」的机队免费生产。
- **电池管理 → 能量的三重身份**：能量是**预算**（远征硬约束，Wh 与跌倒预算 B 并列，储备覆盖最坏恢复+回程）；是**混杂因子**（电压掉→扭矩天花板掉→J\* 掉，不控 SOC 的测量互相不可比——这是测量学 bug 不是工程细节）；是**删失源**（低 SOC 的恢复尝试是删失观测，不是「不能起」的证据）；是**安全隐患**（摔后电池热检查门，LFP+隔离区）。U46 快换执行器模块顺手扩展成快换电池。
- **基线复现 → 地图的心跳**：U46 的地图是静态文物，证书绑定数据版本但从不检查「世界是否还同意这张地图」。基线复现把它变成活体：哨兵格月度复测 J\*（相干漂移→平台/电池老化，孤立漂移→地形变了）；孪生格跨平台**亚临界**同协议测量把 Δ_plat 从假设变成实测置信上界——直接攻击 U46 最大风险。证书 v3 因此第一次会「过期」：基线心跳停止，静默失效变成响亮事件。

飞轮闭环升级：**前沿图指缺口 → 便宜侦察去跌 → 每跌必起（恢复实验）→ 两段尸检（跌倒因+恢复因）→ 三场上图 → 危险集收缩、可部署域扩大 → 哨兵复现守版本 → 证书带心跳 → 老化/季节漂移被响亮捕获 → 回到缺口**。本质递进：U45 把安全做便宜；U46 把失败做成产品、把不可检验假设换成可测量量；U47 把地图做成**有生命体征的仪器**、把证书从「上线前一次性门」升级为「有准入∧有存活的持续承诺」——不仅绑定「用什么数据造的」，还绑定「世界当前是否仍然同意」。

**问题归纳**（继承 U46 定义 102–107，聚焦其最大风险 Δ_plat 与跌倒样本的下半场）:
1. **Δ_plat 是假设不是测量**: 孪生平台只在出厂时校准一次；老化/磨损/换件后差值漂了多少无人知晓（引理 3 的前提无人持续检验）。
2. **恢复证据缺席**: 证书 v2 的 R_border 只在彩排时测一次；恢复场未上图，「摔了起不来」的搁浅格不在任何门控里——跌倒被当成终点，恢复数据永远缺位。
3. **SOC 混杂**: J\*(φ) 每次测量时 SOC 不同，电压→扭矩天花板→临界冲激，跨测量不可比；引理 3 的「场量以 φ 条件化」漏了电池维度。
4. **能量约束缺席**: 路由只有跌倒预算 B 没有 Wh 预算；最坏情况（连续跌倒+恢复+回程）无保证，远征可能死于电量而非跌倒。
5. **删失混淆**: 低 SOC 恢复失败被记作「不能起」（把「没电」当「不行」），与自选采样（易恢复格过采样）构成双向偏差，污染恢复场。
6. **证书静默老化**: Map.vN 绑定了数据版本，没绑定世界状态；平台退化/地形漂移时证书照常有效直到出事。

**解法构想**:
- **I193 GetUpScout 每跌必起**: 恢复头挂在学生守卫 g_θ 上；每跌强制恢复尝试一次，全程记录 ζ_rec；起不来 = 宝贵的 R\* 负样本 + 任务终止信号（搁浅标记）。
- **I194 BatteryAwareExpedition 能量感知远征**: SOC 分带协议（所有测量带 SOC 标签、带外不测量）、双预算路由（B ∧ Wh）、摔后电池安全门、快换电池。
- **I195 SentinelBaseline 哨兵基线复现**: 哨兵格月度复测 J\*（相干性判据区分平台/地形漂移）+ 孪生格跨平台亚临界激励测响应传递，Δ̂_plat 实测化并入证书。
- **I196 TwoStageAutopsy 两段尸检**: 跌倒尸检（U46 定义 106）+ 恢复尸检（能量充分性/运动学可行性/接触序列/二次跌倒），能量删失显式标注。
- **I197 RecoveryFieldMap 恢复场上图**: R\*(φ,j) 与 C_rec(φ) 入多任务 GP；危险集 D_τ = {p̂^UCB>τ ∧ R̂^LCB_rec<θ_rec}。
- **I198 CertV3 心跳证书**: 证书 = v2 全项 ∧ 恢复 LCP 项 ∧ 基线新鲜度绑定 (D_bal.vN, Map.vN, Baseline.vN, Plat.vN)；准入五段不变、新增存活条件——过期即失效。

**形式化定义**（继承 U46 定义 102–107）

定义 108（恢复三场与恢复感知危险集）: 恢复尝试 $\rho=(\zeta_{fall},\pi_{rec},o,c_{rec})$，结果 $o\in\{\text{up},\text{stuck},\text{abort}\}$；恢复成功场 $R^*(\phi,j)$（j 为冲激烈度档，默认在 $J^*(\phi)$ 附近 worst-case 测）、恢复成本场 $C_{rec}(\phi)=\mathbb E[\text{时间}+\text{能量}]$。「恢复成功」严格定义为：无二次跌倒、无硬件损伤、回到安全驻留态。恢复感知危险集
$$\mathcal D_\tau=\{\phi:\hat p^{UCB}(\phi)>\tau\ \wedge\ \hat R^{LCB}_{rec}(\phi,J^*(\phi))<\theta_{rec}\}$$
（CP 下界，防乐观）；命题 20 表明 D_τ 门控不劣于 U46 的 p≤τ 门，且可部署域严格扩大。

定义 109（SOC 条件化与能量预算）: 电池态 $(SOC,SOH,T_{cell},V_{ocv})$；扭矩天花板 $\tau_{max}(V)$ 关于 V 单调；全部场测量以 SOC 带 $[s_{lo},s_{hi}]$ 条件化并逐条标注，带外不测量。能量预算 $\sum\tilde E_{leg}\le E_{cap}(1-\rho_{res})$，储备 $\rho_{res}$ 覆盖最坏恢复次数 $\times C_{rec}^{max}$+回程+缓冲。摔后门：$\hat J>\hat J_{batt}$ 的跌倒先热/压检查再允许恢复尝试。

定义 110（哨兵复现与孪生校准——Δ_plat 实测化）: 哨兵格集 $\mathcal S_{sent}$（跨 φ 空间的高稳定性格）；周期复测 $\hat J^*(s,t)$，标准化漂移 $D(t)=\max_s|\hat J^*(s,t)-\hat J^*(s,t_{ref})|/\sigma_J(s)$。判据：≥k 格同号相干漂移→平台/电池老化（触发 SOH 复核与 Plat.vN 升版），孤立漂移→地形/环境变化（该格地图局部失效）。孪生格集 $\mathcal S_{twin}$（σ 与旗舰均可达）在亚临界冲激 $J<\min(J^*_\sigma,J^*_F)$ 下同协议测响应特征，传递 $T_{\sigma\to F}$ 的阈值外推差即 $\hat\Delta_{plat}$，以其置信上界写入证书（旗舰不跌倒是硬约束）。

定义 111（两段尸检与删失标注）: 第二段尸检 $A_{rec}$：能量充分性（SOC 是否高于恢复下限）、运动学可行性、接触序列有效性、二次跌倒检查；恢复归因 $y_{rec}\in\{\text{policy},\text{energy},\text{hw},\text{terrain\_locked}\}$。$y_{rec}=\text{energy}$ → 删失观测 $c_e=1$：不入 $\hat R_{rec}$（「没电」不是「不行」的证据），单列能量裕度统计；命题 17 表明删失校正+强制恢复哨兵对消恢复场的双向偏差。

定义 112（恢复感知采集与双预算路由）: 采集效用增补
$$a(\phi)\mathrel{+}= \gamma_R\hat\sigma_R(\phi)\mathbb 1\{\phi\in\mathcal D_\tau\text{ 邻域}\}+\gamma_{sent}\mathbb 1\{s\in\mathcal S_{sent}\text{ 到期}\}$$
路由 = 跌倒预算 ∧ 能量预算双约束下最大化 $\sum a$；SOC 带外格子只侦察不测量。

定义 113（证书 v3——准入与存活分离）: 证书 = U46 定义 107 全项（准入）∧ 恢复项（部署格 $\hat R^{LCB}_{rec}\ge\theta_{rec}$，含强制恢复哨兵覆盖）∧ **存活条件**（最近一次哨兵复现 $\le T_{repro}$ 且 $D<\kappa$）。任一失效证书即过期；续期不靠重新审计全部数据，靠复现。绑定升级为 $(D_{bal}.vN,\ \text{Map}.vN,\ \text{Baseline}.vN,\ \text{Plat}.vN)$ 四重。

**复杂度分析**: 恢复头 O(1)/tick（学生守卫+恢复分支）；两段尸检 O((T+T_rec)·d)/条 夜间批；三场多任务稀疏 GP（共享诱导点 M≈1.2k）O(M²)×常数3 夜间仍分钟级；哨兵月度 ~20 格×3 复测×6 冲激≈360 冲激/月（侦察机时）；孪生格 30 格一次性+换件/季度复测（旗舰亚临界安全侧机时，无旗舰跌倒）；恢复 LCP 复用 U46 彩排 140 次试验（多记一列结果，边际≈0）；双预算路由 O(|route|·m·2)。

**风险**: 恢复场自选采样（新幸存者偏差 2.0）；删失数据的功效损失；孪生格亚临界外推到失稳点失真；哨兵被季节/天气混淆平台老化；摔后电池热事件；恢复动作高扭矩加速 SOH 退化；心跳太敏感证书频繁过期；三场 GP+双预算的工程复杂度。

**最大风险**: 恢复场采样选择性——恢复证据只产生于「敢跌、能跌、跌得起」的格子，强制恢复哨兵既费机时又永远滞后于前沿扩张；若 R̂_rec 在新开拓格上系统性乐观，证书 v3 会给「摔了能自己起来」的错误承诺盖章——错误地图不仅站起来，还带着证书。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 47. 恢复锚定基线飞轮 · GetUpScout 每跌必起 · BatteryAwareExpedition 能量感知远征 · SentinelBaseline 哨兵基线复现 · TwoStageAutopsy 两段尸检 · RecoveryFieldMap 恢复场上图 · CertV3 心跳证书

**动机**: U46 交付了失败泵，但三个缺口构成其自供的最大风险与结构性残留：(a) Δ_plat 是出厂假设不是测量，且无人持续检验；(b) 跌倒是终点——只有死亡证明没有康复记录，恢复场未上图，「摔了起不来」的搁浅格不在任何门控里；(c) 地图与证书从不检查「世界是否还同意」。本轮三灵感词逐一对位：跌倒恢复→每跌必起，跌倒变中点，U46 最稀缺的恢复数据由可弃机队免费生产；电池管理→能量以预算/混杂因子/删失源/安全隐患四重身份入协议；基线复现→哨兵心跳+孪生校准，把 Δ_plat 从假设变实测、把证书从一次性门变有存活条件的持续承诺。验证协议准入五段不变，新增**存活条件**（心跳）——U46 把不可检验假设换成可测量量，U47 进一步把静态证书换成会**响亮过期**的活证书。

**符号继承**: U46 侦察单元 $\sigma$、可弃比 $\xi$、风险预算 $B$、授权 $\eta$、特征嵌入 $\phi$、双场 $(p^*,J^*)$、前沿 $\partial_\tau$、证明分数 $A$、归因 $y_{cause}$、边界带 $\mathcal K_{border}$、彩排下界 $\theta_{front}$、平台差 $\Delta_{plat}$、Map.vN；U45 节俭套件 $\mathcal S$、学生守卫 $g_\theta$、$\mathcal D_{bal}$、$\theta_{rep}$；U44 共创库 $\mathcal X$、账本 $\ell_b$；U43 激励总线 $\mathcal M_{bus}$。新增: 恢复尝试 $\rho$、恢复场 $R^*(\phi,j)$、成本场 $C_{rec}$、危险集 $\mathcal D_\tau$、电池态 $(SOC,SOH,T)$、SOC 带 $[s_{lo},s_{hi}]$、能量预算 $\rho_{res}$、哨兵集 $\mathcal S_{sent}$、孪生集 $\mathcal S_{twin}$、传递 $T_{\sigma\to F}$、$\hat\Delta_{plat}$、删失指示 $c_e$、恢复归因 $y_{rec}$、心跳 $(T_{repro},\kappa)$。

### 形式化定义（U47-定义 108–113，继承 U46 102–107）

**定义 108（恢复三场与危险集）**: $\rho=(\zeta_{fall},\pi_{rec},o,c_{rec})$，$o\in\{\text{up},\text{stuck},\text{abort}\}$；$R^*(\phi,j)$ 在 $J^*(\phi)$ 附近 worst-case 测；「恢复成功」=无二次跌倒+无硬件损伤+回安全驻留态。$\mathcal D_\tau=\{\phi:\hat p^{UCB}(\phi)>\tau\wedge\hat R^{LCB}_{rec}(\phi,J^*(\phi))<\theta_{rec}\}$。

**定义 109（SOC 条件化与能量预算）**: 全部场测量以 SOC 带 $[s_{lo},s_{hi}]$ 条件化并标注，带外不测量；$\sum\tilde E_{leg}\le E_{cap}(1-\rho_{res})$，$\rho_{res}$ 覆盖最坏恢复 $\times C_{rec}^{max}$+回程；$\hat J>\hat J_{batt}$ 的跌倒先热/压检查再恢复。

**定义 110（哨兵复现与孪生校准）**: $\mathcal S_{sent}$ 月度复测 $\hat J^*(s,t)$，$D(t)=\max_s|\Delta\hat J^*|/\sigma_J$；≥k 格相干漂移→平台/电池老化（Plat.vN 升版+SOH 复核），孤立漂移→地形变化（局部地图失效）。$\mathcal S_{twin}$ 上双平台亚临界（$J<\min(J^*_\sigma,J^*_F)$）同协议测响应，$T_{\sigma\to F}$ 阈值外推差 = $\hat\Delta_{plat}$，置信上界入证书；旗舰不跌倒是硬约束。

**定义 111（两段尸检与删失）**: $A_{rec}$=能量充分性∧运动学可行性∧接触序列∧二次跌倒检查；$y_{rec}\in\{\text{policy},\text{energy},\text{hw},\text{terrain\_locked}\}$；$y_{rec}=\text{energy}\Rightarrow c_e=1$：不入 $\hat R_{rec}$，单列能量裕度统计。

**定义 112（恢复感知采集与双预算路由）**: $a(\phi)\mathrel{+}=\gamma_R\hat\sigma_R\mathbb 1\{\phi\in\mathcal D_\tau\text{ 邻域}\}+\gamma_{sent}\mathbb 1\{s\text{ 到期}\}$；路由 = $\sum\hat p^{UCB}\le B$ ∧ $\sum\tilde E\le E_{cap}(1-\rho_{res})$ 下最大化 $\sum a$。

**定义 113（证书 v3——准入∧存活）**: 证书 = U46 定义 107 全项 ∧ 恢复项（部署格 $\hat R^{LCB}_{rec}\ge\theta_{rec}$，含强制恢复哨兵覆盖）∧ 存活（最近哨兵复现 $\le T_{repro}$ 且 $D<\kappa$）；绑定 $(D_{bal}.vN,\text{Map}.vN,\text{Baseline}.vN,\text{Plat}.vN)$。

### 算法 U47-FRBE（Fall–Recovery–Baseline Expedition，跌复基线远征）

```python
# ── ELOOP 侦察环（在线；每跌必起 + SOC 协议 + 双预算）──
def U47_FRBE_expedition(scout, Map, B, eta, E_cap):
    phi = TerrainEmbed(scout.proprio, Map.prior)          # U46 定义 103
    route = DualBudgetRoute(Map, a_fn, B, E_cap*(1-RHO_RES))  # 定义 112：跌倒∧能量双预算
    for cell in route:
        s_body = scout.step()
        F = U45_burst_depth_if_needed(s_body)             # 复用 U45/U46 节俭感知
        if Map.frontier(cell) and PushDue(cell):
            if scout.SOC not in SOC_BAND:                 # 定义 109：带外不测量
                Map.mark_unmeasurable(cell); continue
            J = FieldPusher(rig, cell, binary_search=True)    # U46 定义 105，~6 冲激
        u = g_theta(s_body, beta, F)                      # 学生守卫 + 恢复头（I193）
        if beta < beta_explor and eta_permits and UnmannedZone(cell):
            u = ProbeStep(s_body, eta)                    # U46 授权风险行为，原样
        if not Capturable(s_body):
            u = ProtectiveFall(scout)                     # 为跌倒而设计：缓冲+快换
            zeta = Ledger.log(y='fall', soc=scout.SOC, soh=scout.SOH,
                              push=J, attest_raw)         # SOC 全程入账（定义 109）
            if Impact(zeta) > J_batt:
                if not BatteryGate(scout):                # 摔后电池安全门（I194）
                    abort_to_quarantine(); break          # 热异常：禁恢复，拖回隔离
            o = TryRecover(scout, g_theta.rec_head, T_max=T_rec_max)  # 每跌必起
            Ledger.log(y='recover', o=o, soc=scout.SOC, zeta_ref=zeta.id)
            if o == 'stuck':
                Map.mark_stranded(cell); end_sortie()     # 搁浅=任务终止+宝贵负样本
    return route_stats(falls, recoveries, Wh, info_gain)

# ── DLOOP 部署环（旗舰机队；安全策略不变）──
# U46_DLOOP 原样运行；
# 增量1：孪生格任务——旗舰定期在 S_twin 上做亚临界激励（J < J*_F，安全侧），
#        记录响应特征供 T_{σ→F} 传递估计（定义 110）；旗舰不跌倒是硬约束。
# 增量2：账本条目附 (SOC, SOH) 标签，作为地图的被动观测源。

# ── MLOOP 制图-冶炼环（离线，事件驱动）──
def U47_FRBE_mining(ledger, Map, D_bal, X, M_bus):
    for zeta, zeta_rec in ledger.export_new_pairs():
        A, cause = FallAutopsy(zeta)                      # U46 第一段（定义 106）
        if A < theta_A or cause == 'hw': M_bus.quarantine(zeta); continue
        A_rec, y_rec = RecoveryAutopsy(zeta_rec)          # 第二段（定义 111）
        Map.update_robust(zeta)                           # p/J 场，MoM 抗毒
        if y_rec == 'energy':
            Map.log_censored(zeta_rec)                    # 删失：不入 R̂（命题 17）
        elif A_rec >= theta_A:
            Map.update_recovery(zeta_rec)                 # R/C_rec 场，MoM 抗毒
        else:
            M_bus.quarantine(zeta_rec)
    Map.refit_multitask_GP()                              # 三场共享诱导点，O(M^2)×c
    drift = SentinelReproduce(Map, S_sent)                # 定义 110：心跳
    if drift.coherent >= k_sent: Map.bump_Plat(); M_bus.request_SOH_recal()
    if drift.isolated: Map.mark_env_change(drift.cells)
    if drift.max_D > kappa: Map.freeze(); M_bus.expire_certs()   # 存活条件（定义 113）
    delta_ub = TwinCalibrate(Map, S_twin)                 # Δ̂_plat 置信上界（定义 110）
    tasks = PlanExpedition(Map, a_fn, B_next, E_next)
    g_theta = DistillDAggerV3(teacher, D_bal.train,
                              K_border ∪ StrandedNeighborhood)   # 搁浅邻域入蒸馏
    for chi in cocreated_queue:                           # 准入五段 + 存活心跳：
        R_lb = ClopperPearsonLower(
            ReplayTest(chi, trig(D_bal) ∪ boundary_traces))      # DR -> 回放 ->
        F_lb, Rec_lb = ScoutRehearsalCP(chi, Map.frontier_cells,
                                        n_front=140)             # 前沿彩排内嵌恢复 LCP
        if R_lb >= theta_rep and F_lb >= theta_front and Rec_lb >= theta_rec:
            ShadowRun(chi)                                # -> 影子 -> 灰度
        else:
            M_bus.request_fix(chi.prov, evidence=zeta_ids)
    M_bus.reward(chi.prov, bonus=(fall&autopsied) + (recover&not_censored))
    publish(Map.vN, cert=(eps_cert, D_bal.vN, Map.vN,
                          Baseline.vN, Plat.vN, delta_ub))  # 定义 113：四重绑定
```

### 复杂度分析

| 阶段 | 复杂度 | 成本目标 |
|---|---|---|
| 特征嵌入+采集+恢复头 | $O(1)$/tick | <0.5ms（复用 U45/U46 本体栈） |
| 双预算路由 | $O(\|route\|\cdot m\cdot 2)$，m≤8 | 秒级/任务书 |
| 三场多任务稀疏 GP | $O(M^2)$，M≈1.2k，常数×3 | 夜间分钟级 |
| 野外推扰二分 | ~6 次冲激/格（±5%） | $J^*$ 收敛到 10% 精度 |
| TwoStageAutopsy | $O((T+T_{rec})\cdot d)$/条 | 夜间批处理 |
| 哨兵复现 | ~20格×3复测×6冲激/月 ≈360冲激 | 侦察机时，月度 |
| 孪生校准 | 30格亚临界，一次性+换件/季度复测 | 旗舰安全侧机时，无旗舰跌倒 |
| 恢复 LCP | 复用彩排 140 次（多记一列） | 边际≈0 |
| 蒸馏 v3 | 同 v2 + 搁浅邻域加权项 | GPU 小时级/版本 |
| 旗舰侧增量 | 孪生格任务 $O(1)$/格 | 不改变 DLOOP 实时性 |

**成本对照**: 恢复数据免费获得（跌倒的副产品——每跌必起把 U46 最贵的稀缺数据变成零边际）；Δ_plat 从假设变实测的新增成本 = 旗舰亚临界机时（安全侧，无旗舰跌倒）；证书心跳成本 = 每月 ~360 冲激的侦察机时；换来「静默失效→响亮过期」。快换电池使 SOC 协议不损失侦察时长。

### 正确性论证

**引理 4（SOC 条件化测量有效性）**: 若 (i) 全部场测量满足 SOC∈[s_lo,s_hi]，(ii) 扭矩天花板模型 τ_max(V) 已知且关于 V 单调，(iii) 每条记录带 (SOC,SOH,T) 标签，则带内估计无 SOC 引起的系统偏差；跨带外推误差 ≤ Lip_τ·|ΔV|，由扭矩天花板模型上界化。∎（补 U46 引理 3 漏掉的电池维度：场量条件化必须含 SOC）

**命题 17（删失校正与双向偏差对消）**: 恢复场估计受两向偏差——能量删失向下偏（「没电」误计「不行」，保守方向）与自选采样向上偏（激励使易恢复格过采样，危险方向）。两段尸检把 c_e=1 观测移出 R̂_rec（消向下偏），强制恢复哨兵在 D_τ 邻域注入非自选样本（消向上偏）；两者齐全时 R̂^LCB_rec 的 CP 覆盖成立，缺一则偏差方向决定证书是过严还是过险。∎

**命题 18（孪生校准的 Δ_plat 实测界）**: 亚临界区响应特征对 J Lipschitz（失稳前无分叉），n_twin 个孪生格上 T_{σ→F} 的阈值预测差满足 $|\hat\Delta_{plat}-\Delta_{plat}|\le \mathrm{Lip}\cdot\frac{J^*-J_{meas}}{J^*}+O(\sigma_{meas}/\sqrt{n_{twin}})$；证书取其置信上界，U46 的出厂假设常数被「实测+持续监测」替换，漂移由哨兵心跳捕获。∎（诚实声明：亚临界外推仍依赖 Lipschitz 假设，封存格全阈值抽查提供经验校验——见 R417）

**命题 19（哨兵漂移检测的及时性）**: 任一哨兵格 J\* 漂移 ≥δ 时，n_rep 次复测的标准化漂移超 κ 的检出率随 δ/σ 单调；n_rep=3、κ=2σ 时单周期检出率 ≥80%、误报率 ≤α；相干性判据（≥k 格同号漂移→平台）把平台/地形混淆的误判率压到 O(α²/k)。∎

**命题 20（恢复感知门的安全单调性与可用性增益）**: 「恢复成功=无二次跌倒+无损伤+回安全态」定义下，D_τ 门控的搁浅-损伤事件率 ≤(1−θ_rec)·P(跌倒|D_τ 格)，不劣于 U46 的 p≤τ 门；同时可部署域严格扩大（{p≤τ}∪{p>τ, R≥θ_rec}），扩大部分的证书有效性由恢复 LCP 项独立承担，不回到 Lipschitz 外推。∎

**命题 21（双预算的回家保证）**: 跌倒次数以 ≥1−δ 不超过 B（U46 命题 13），每次恢复能量 ≤C_rec^max、回程能量 ≤E_return；取 ρ_res·E_cap ≥ B·C_rec^max+E_return+缓冲，则以 ≥1−δ−δ_E 概率全程不因电量终止任务——远征的失败模式从「死在路上」变为「按计划回家」。∎

**命题 22（证书 v3 的存活语义）**: cert v3 = 准入（U46 定义 107 全项+恢复 LCP）∧ 存活（Baseline.vN 在 T_repro 内刷新且 D<κ）。存活条件把「平台老化/环境漂移导致的静默失效」转化为「证书到期事件」——失效不再以事故形式被发现，而以心跳停止的形式被预告。∎

### 实验设计

- **头部实验（搁浅拦截）**: 构造「陷阱格」——摔后无法自恢复（深缝/缘台/湿滑壁）；同批 50 个共创技能，U46 五段 vs U47（五段+恢复门）上线，指标=搁浅事件率+需人工协助恢复次数；假设: U47 显著更低（试验量由功效公式给出）。
- **恢复场消融**: 自选采样 vs 强制恢复哨兵采样、删失校正开/关，2×2 测 R̂_rec 对真值的偏差方向与大小（验证命题 17 的两向偏差对消）。
- **孪生校准验证**: 5 个封存格由旗舰做全阈值搜索（昂贵，仅验证用）得 Δ_plat 真值，检验 Δ̂_plat 的 CI 覆盖率与上界保守性（命题 18）。
- **哨兵漂移注入**: 人工平台老化（减震老化/轮胎磨损/SOH 降至 80%）与地形变化（洒水/换砾石），测检出时延与误报率（验证命题 19 的及时性与相干性判据）。
- **SOC 消融**: 同格 SOC∈{90,60,30}% 测 J\*(φ,soc) 曲线，验证扭矩天花板模型；再演示不控 SOC 的测量混同（混杂因子实证，补引理 4 的反面教材）。
- **双预算消融**: 仅跌倒预算 vs 双预算，测回家成功率与信息量/Wh（验证命题 21）。
- **电池门测试**: 受控摔机 Ĵ>Ĵ_batt，检查门开/关的热事件率（目标均为 0，门是廉价保险而非统计项）。
- **真机**: 侦察机队月度预算 B=20 跌倒 + E_cap/航次；2 类侦察平台 × 3 类前沿地形（砾石缘/湿瓷砖坡/玻璃+强光）+ 哨兵跨 4 周复现试点。

### 风险登记 R415–R422（继承 R407–R414）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R415 恢复场自选采样（幸存者偏差 2.0） | R̂_rec 在证书依赖处乐观 | 高 | 强制恢复哨兵 + 激励只绑尸检通过的 terrain 归因 + 摔-起组合的反 farming 审计 |
| R416 能量删失的功效损失 | c_e 剔除降低统计功效 | 中 | SOC 分层主动设计（按带安排恢复实验）+ 删失模型显式建模 |
| R417 孪生格亚临界外推失真 | Δ̂_plat 低估失稳点差值 | 中 | Lipschitz 保守上界 + 封存格全阈值抽查 + Δ 上界随置信收紧 |
| R418 哨兵被季节/天气混淆 | 平台老化误判为地形漂移（或反向） | 中 | 相干性判据 + 环境协变量（温/湿/光照）入漂移回归 |
| R419 摔后电池热事件 | 起火/损毁 | 低 | 摔后门（热/压检查）+ LFP 化学体系 + 隔离区拖回协议 |
| R420 恢复动作加速 SOH 退化 | 高扭矩起身损耗硬件 | 中 | 恢复动作能量预算 + SOH 联动降额 + 恢复尸检的损耗项 |
| R421 心跳太敏感证书频繁过期 | 可用性下降 | 中 | 分级 κ + 滞回（连续两次超限才过期）+ 续期仅复测不重审 |
| R422 三场 GP+双预算工程复杂度 | 交付延期 | 低 | 分阶段上线（先 SOC 标注、再双预算、后孪生校准） |

**最大风险**: 恢复场采样选择性——恢复证据只产生于「敢跌、能跌、跌得起」的格子，强制恢复哨兵既费机时又永远滞后于前沿扩张；若 R̂_rec 在新开拓格上系统性乐观，证书 v3 会给「摔了能自己起来」的错误承诺盖章——错误地图不仅站起来，还带着证书。
<!-- ARTIFACT:END -->
