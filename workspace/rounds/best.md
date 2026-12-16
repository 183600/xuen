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
## 48. 竞赛锚定证书市场 · CompetitionArbiter 竞赛仲裁 · UniBot-V1 标准机 · CertV4 期权证书 · IncentiveAlignedDataMarket 激励对齐数据市场 · SinglePlatformCalibration 单向校准链

**动机**: U47 交付了心跳地图与会过期证书，但最大死穴未解：**恢复场采样选择性**——证据只产于「敢跌能跌跌得起」的格子，强制哨兵滞后于前沿；**Δ_plat 跨平台外推**——孪生格工程难落地、亚临界外推依赖 Lipschitz 假设；**证书无定价**——布尔准入无法用市场信号倒逼质量。本轮三灵感词逐一对位：机器人竞赛→把采样变成有规则有奖金有裁判的强制公平覆盖；UniBot-V1→唯一标准机即孪生机即裁判机，Δ_plat 内部归零只剩单向传递；商业模式→证书变期权合约、数据变定价资产、前沿变期权拍卖，激励对齐让共创方自然卷向最难格恢复。验证协议准入五段不变，新增**竞赛准入段**（竞赛分数阈值）、**期权层**（独家部署权定价）、**保险层**（风险定价保费）——U47 把静态证书换成活证书，U48 进一步把活证书换成**可定价、可交易、可保险的金融工具**，让市场替工程纪律守夜。

**符号继承**: U47 侦察单元 σ(=UniBot-V1)、可弃比 ξ、风险预算 B、授权 η、特征嵌入 φ、三场 (p*,J*,R*_rec, C_rec)、前沿 ∂_τ、证明分数 A、归因 y_cause/y_rec、边界带 K_border、彩排下界 θ_front/θ_rec、平台差 Δ_plat(→Δ_{U→F})、Map.vN、Baseline.vN、Plat.vN、哨兵集 S_sent、孪生集 S_twin(→S_calib)、传递 T_{σ→F}(→T_{U→F})、删失指示 c_e、心跳 (T_repro,κ)；U45/46/44/43 同前。新增: 竞赛轮次 c、必测格 K_comp、竞赛协议 proto_comp、裁判分 S(χ,φ)、期权层 O、保险层 I、期权费 fee、保费 premium、数据条目 d、定价 P(d)、单向校准 Δ_{U→F}。

### 形式化定义（U48-定义 114–119，继承 U47 108–113，U46 102–107）

**定义 114（竞赛轮次与必测格选择）**: 竞赛轮次 $c \in \mathbb N$，周期 $T_{comp}$。必测格集合
$$\mathcal K_{comp}^{(c)} = \mathrm{TopK}_{w}\Big(\phi \in \partial_\tau \cup \mathcal S_{sent} : w(\phi) = \alpha \hat\sigma_p(\phi) + \beta \hat\sigma_R(\phi) + \gamma \mathrm{CommercialValue}(\phi) + \delta \mathbb 1\{\phi \in \mathcal S_{sent}\text{ 到期}\}\Big)$$
权重 $(\alpha,\beta,\gamma,\delta)$ 由链上治理/DAO 决定，定期复盘调整。$\mathcal K_{comp}^{(c)}$ 竞赛前 7 天公开发布，含格子 $\phi$、标准冲激协议、SOC 带要求、超时阈值。

**定义 115（UniBot-V1 标准平台规格）**: 硬件元组 $H_{U1}=(\text{Chassis},\text{BatteryPack}_{QC},\text{ActuatorMod}_{QC},\text{SensorSuite}_{std})$；出厂校准证书 $\Gamma_{fac}=(\tau_{max}^{fac}(V), J^*_{fac}, \pi_{rec}^{base}, \text{SOH}_0)$；固件竞赛模式 $\mathcal F_{comp}$：锁定控制频率 $f_{ctrl}=100$Hz、锁定 MPC 参数 $\theta_{MPC}^{comp}$、禁用网络/外部信号、仅接受裁判签名指令。**不变量**：同一版本 UniBot-V1 在同一 SOC 带 $[s_{lo},s_{hi}]$、同一地形嵌入 $\phi$ 上的 $J^*, R^*_{rec}, C_{rec}$ 分布同一（至制造公差 $\epsilon_{mfg}$）。

**定义 116（竞赛协议与裁判打分）**: 单格单技能试验 $\xi=(\chi, \phi, \text{SOC}_0, \text{proto}_{comp})$，输出记录 $\zeta_{comp}=(\hat p, \hat J, \hat R_{rec}, \hat C_{rec}, \hat E, \text{traces})$，其中 $\hat p$=跌倒频率（N=20 推扰）、$\hat J$=临界冲激中位、$\hat R_{rec}$=恢复成功率（N=10 跌倒-恢复）、$\hat C_{rec}$=均值恢复成本、$\hat E$=单格能耗。裁判打分函数
$$S(\chi,\phi) = \omega_1(1-\hat p) + \omega_2\hat R_{rec} - \omega_3\hat C_{rec} - \omega_4\hat E$$
权重 $(\omega_i)$ 治理固定（如 $\omega_1=0.4,\omega_2=0.3,\omega_3=0.2,\omega_4=0.1$）。综合分 $\bar S(\chi) = \frac{1}{|\mathcal K_{comp}|}\sum_{\phi\in\mathcal K_{comp}} S(\chi,\phi)$。Top-1 获得期权，Top-3 入彩排池。

**定义 117（期权证书 v4——定价与保险层）**: 证书项扩展为 $\text{Cert}_{v4}=(\text{Cert}_{v3},\ \mathcal O,\ \mathcal I)$，其中
- 期权层 $\mathcal O=\{(\phi, \text{holder}, T_{exp}, \text{fee}, \text{royalty})\}$：独家部署期权，期限 $T_{exp}=3$ 月，期权费 $\text{fee}(\phi) = V_{comm}(\phi)\cdot \sigma(\kappa_1\bar S - \kappa_2\hat p^{UCB} + \kappa_3\hat R^{LCB}_{rec} - \kappa_4\hat C^{UCB}_{rec})$，版税 $\text{royalty}(\phi)=\rho_{roy}\cdot \text{Revenue}_{deploy}(\phi)$。
- 保险层 $\mathcal I=\{(\phi, \text{premium}, \text{payout\_trigger}, \text{coverage})\}$：旗舰运营商购买，保费 $\text{premium}(\phi) = \lambda_{base}\cdot \hat p^{UCB}(\phi)\cdot(1-\hat R^{LCB}_{rec}(\phi))\cdot(1+\eta\cdot \text{Age}(Baseline.vN))\cdot(1+\zeta\cdot \hat\Delta_{U\to F}^{UB})$；赔付触发：部署中跌倒且恢复失败或二次损伤；赔付上限 $\text{coverage} = \min(\text{硬件残值}, \text{任务损失估算})$。
证书过期 = 期权作废 + 保费飙升（×10）+ 部署熔断（自动降级至影子模式）。

**定义 118（数据市场结算与激励对齐）**: 恢复数据条目 $d=(\zeta_{fall},\zeta_{rec},y_{cause},y_{rec},c_e)$ 经双段尸检通过且 $c_e=0$ 后入市；定价 $P(d) = \pi_{base}\cdot \mathrm{Difficulty}(\phi)\cdot \mathrm{Scarcity}(\phi)\cdot \mathrm{Completeness}(d)$，其中 $\mathrm{Difficulty}(\phi)=\hat p^{UCB}(\phi)/\tau$、$\mathrm{Scarcity}(\phi)=1/\max(1,N_{rec}(\phi))$、$\mathrm{Completeness}(d)=\mathbb 1\{\text{全模态记录完整}\}$。共创方季度分红
$$Rev(\chi) = \sum_{d\in D_\chi} P(d) + \sum_{\phi\in\mathcal O_\chi} \text{royalty}(\phi) + \text{Prize}(\chi)$$
**激励对齐命题 23**：$\nabla_{R_{rec}(\phi_{hard})} Rev(\chi) > 0$ 且随 $\phi_{hard}$ 难度单调增（因 Difficulty×Scarcity 项）。

**定义 119（单向校准链 Δ_{U→F}）**: 旗舰在校准格集 $\mathcal S_{calib}\subset\{ \phi: \phi \text{ 为 UniBot-V1 可达} \}$ 上施加亚临界冲激序列 $\{J_k < J^*_U(\phi)\}$，记录响应特征向量 $\psi_U(J_k),\psi_F(J_k)$（含关节扭矩、IMU、足端力、相位）；传递算子 $\hat T_{U\to F}$ 由核回归（RBF 核，带宽自适应）拟合；平台差估计
$$\hat\Delta_{U\to F}(\phi) = \sup_{J<J^*_U(\phi)} \| \hat T_{U\to F}(\psi_U(J)) - \psi_F(J) \|$$
证书取其置信上界 $\hat\Delta_{U\to F}^{UB} = \hat\Delta_{U\to F} + z_{1-\alpha}\cdot \widehat{SE}$ 入保费公式（定义 117）与期权费公式。

### 算法 U48-CGMC（Competition-Grounded Certificate Market，竞赛锚定证书市场）

```python
# ── CLOOP 竞赛环（双周；裁判端运行，共创方只提交策略二进制）──
def U48_CGMC_competition_round(c, Map, UniBot_fleet, skill_registry, M_bus):
    # 1. 选必测格（定义 114）
    K_comp = SelectCompetitionCells(Map, alpha, beta, gamma, delta, K=20)
    M_bus.publish(f"comp_{c}_cells", K_comp)  # 提前 7 天公开
    
    # 2. 分配标准机（每技能一台，轮换复用；裁判现场见证）
    results = {}
    for chi in skill_registry.active_skills():  # ~50 个活跃技能
        bot = UniBot_fleet.assign(chi)        # 物理隔离，固件竞赛模式锁死
        bot.load_firmware(F_comp)             # 定义 115：只读竞赛模式
        bot.load_skill(chi.binary)            # 共创方仅提交二进制+元数据
        phi_scores = {}
        for phi in K_comp:
            bot.teleport_to(phi)              # 仿真/实测统一入口
            bot.set_SOC(SOC_BAND.mid)         # 标准 SOC 带中心
            zeta = RunCompetitionProtocol(bot, phi, proto_comp)  # 定义 116
            # zeta = (p_hat, J_hat, R_rec_hat, C_rec_hat, E_hat, traces)
            phi_scores[phi] = Score(zeta, omega)  # 定义 116 打分
        results[chi] = phi_scores
        UniBot_fleet.release(bot)             # 归还池，下一轮复用
    
    # 3. 裁判打分与期权归属（定义 116）
    ranked = RankByCompositeScore(results)    # \bar S(chi)
    winner = ranked[0]
    podium = ranked[:3]
    
    # 4. 期权铸造与定价（定义 117）
    for phi in K_comp:
        fee = OptionPrice(phi, winner, Map, kappa)      # 期权费
        premium = InsurancePremium(phi, Map, lambda_base, eta, zeta)  # 保费
        O = MintOption(phi, winner, T_exp=90d, fee, royalty_rate)
        I = QuoteInsurance(phi, premium, trigger="fall&stuck", coverage=HW_VALUE)
        M_bus.publish(f"cert_v4_{phi}", CertV4(O=O, I=I, base=Map.cert_v3[phi]))
    
    # 5. 数据入市结算（定义 118）——竞赛产出的所有非删失恢复条目直接入市
    for chi, phi_scores in results.items():
        for phi, zeta in phi_scores.items():
            if zeta.c_e == 0 and zeta.A_rec >= theta_A:  # 尸检通过、非能量删失
                d = PackageDataEntry(zeta, phi)
                price = DataPrice(d, Map, pi_base)
                M_bus.settle_data(d, chi, price)       # 自动分账
    
    # 6. 奖金发放 + 彩排邀请
    M_bus.reward(winner, prize=PRIZE_POOL * 0.6)
    M_bus.reward(podium[1], prize=PRIZE_POOL * 0.25)
    M_bus.reward(podium[2], prize=PRIZE_POOL * 0.15)
    for chi in podium:
        M_bus.invite_rehearsal(chi)  # 进入 U47 五段彩排（含恢复 LCP）
    
    return CompetitionReport(c, ranked, options_minted, data_settled)

# ── ELOOP 侦察环（UniBot-V1 统一平台；SOC 协议+双预算不变）──
# U47 ELOOP 原样，唯一变化：scout = UniBot-V1（唯一平台），去掉平台索引 σ
# 快换电池/执行器模组使 SOC 带协议零停机；摔后电池门复用 U47 I194。

# ── DLOOP 部署环（旗舰机队；单向校准任务）──
def U48_CGMC_deployment_loop(fleet_F, Map, M_bus):
    # 1. 证书有效性检查（准入∧存活∧期权∧保险）
    for phi in Map.deployable_cells():
        cert = Map.cert_v4[phi]
        if not CertValid(cert, now):          # 过期/心跳停/保费飙升/期权失效
            Map.freeze_cell(phi); continue
        if not InsuranceActive(cert.I):       # 旗舰未买保险 = 不部署
            Map.freeze_cell(phi); continue
    
    # 2. 单向校准任务（定义 119）——旗舰侧唯一新增机时
    if CalibrationDue(Map):                   # 换件/季度/漂移触发
        for phi in Map.S_calib:               # UniBot-V1 可达格 ⊂ 前沿分布覆盖
            bot_U = UniBot_fleet.get_calib_unit()
            bot_F = fleet_F.get_calib_unit()
            # 同协议亚临界激励序列 J_k < J*_U(phi)
            psi_U, psi_F = RunCalibrationPair(bot_U, bot_F, phi, Map)
            Map.update_transfer_T(phi, psi_U, psi_F)
        delta_ub = ComputeDeltaUB(Map)        # Δ_{U→F}^{UB}
        Map.update_cert_delta(delta_ub)       # 刷新所有证书的保费/期权费
    
    # 3. 正常部署任务（U46 DLOOP 原样，策略来自蒸馏池）
    for task in Map.active_tasks():
        ExecuteDeployment(fleet_F, task, Map)
    
    # 4. 账本条目附 (SOC, SOH, cert_version) 标签
    M_bus.append_ledger_entries(fleet_F.export_logs())

# ── MLOOP 制图-冶炼环（离线，事件驱动；竞赛数据优先入图）──
def U48_CGMC_mining(ledger, Map, D_bal, X, M_bus):
    # 0. 竞赛数据优先入图（无自选偏差，权重最高）
    for zeta_comp in ledger.export_competition_new():
        Map.update_robust_competition(zeta_comp)  # p/J/R/C_rec/E 场，MoM 抗毒，权重 ×3
    
    # 1. 常规侦察/部署数据（U47 流程）
    for zeta, zeta_rec in ledger.export_new_pairs():
        A, cause = FallAutopsy(zeta)
        if A < theta_A or cause == 'hw': M_bus.quarantine(zeta); continue
        A_rec, y_rec = RecoveryAutopsy(zeta_rec)
        Map.update_robust(zeta)
        if y_rec == 'energy':
            Map.log_censored(zeta_rec)
        elif A_rec >= theta_A:
            Map.update_recovery(zeta_rec)
        else:
            M_bus.quarantine(zeta_rec)
    
    # 2. 三场多任务 GP 重拟合（竞赛数据作为高权重锚点）
    Map.refit_multitask_GP(priority_weights={"comp": 3.0, "recon": 1.0, "deploy": 1.0})
    
    # 3. 哨兵复现心跳（U47 定义 110，频次可随竞赛周期同步）
    drift = SentinelReproduce(Map, Map.S_sent)
    if drift.coherent >= k_sent: 
        Map.bump_Plat(); M_bus.request_SOH_recal()
    if drift.isolated: 
        Map.mark_env_change(drift.cells)
    if drift.max_D > kappa: 
        Map.freeze(); M_bus.expire_all_certs()   # 心跳停 → 证书全过期
    
    # 4. 单向校准 Δ_{U→F} 置信上界（定义 119）
    delta_ub = ComputeDeltaUB(Map)
    
    # 5. 规划下期竞赛 + 远征任务
    tasks = PlanExpedition(Map, a_fn, B_next, E_next)
    K_comp_next = SelectCompetitionCells(Map, alpha, beta, gamma, delta, K=20)
    
    # 6. 蒸馏 v4：竞赛 podium 技能 + 搁浅邻域 + 边界带（权重：竞赛数据 ×2）
    g_theta = DistillDAggerV4(teacher, D_bal.train,
                              K_border ∪ StrandedNeighborhood,
                              competition_skills=podium, weight_comp=2.0)
    
    # 7. 彩排准入（五段 + 恢复 LCP + 竞赛分数阈值）
    for chi in cocreated_queue:
        R_lb = ClopperPearsonLower(ReplayTest(chi, trig(D_bal) ∪ boundary_traces))
        F_lb, Rec_lb = ScoutRehearsalCP(chi, Map.frontier_cells, n_front=140)
        S_comp = chi.competition_score if hasattr(chi, 'competition_score') else 0
        if (R_lb >= theta_rep and F_lb >= theta_front and Rec_lb >= theta_rec
            and S_comp >= theta_comp):        # 新增：竞赛分数门控
            ShadowRun(chi)
        else:
            M_bus.request_fix(chi.prov, evidence=zeta_ids)
    
    # 8. 激励结算：数据费 + 期权版税 + 竞赛奖金 + 保费佣金
    for chi in skill_registry.all():
        M_bus.settle_revenue(chi, quarter=now.quarter)
    
    # 9. 发布地图版本 + 证书 v4（四重绑定 + 期权层 + 保险层 + Δ_UB）
    publish(Map.vN, cert=(eps_cert, D_bal.vN, Map.vN,
                          Baseline.vN, Plat.vN, delta_ub,
                          options=Map.options, insurance=Map.insurance))
```

### 复杂度分析

| 阶段 | 复杂度 | 成本目标 | 备注 |
|---|---|---|---|
| 竞赛轮次（双周） | $O(K\cdot N_{skills}\cdot T_{trial})$ | ~20×50×15min ≈ 250 机时/轮 | 可并行化，UniBot-V1 池复用 |
| 必测格选择 | $O(|\partial_\tau|)$ | 秒级 | 贪心 TopK，含哨兵到期强制项 |
| 期权/保费定价 | $O(|\text{frontier}|)$ | 夜间重算 <1min | 解析公式，无优化求解器 |
| 数据市场结算 | $O(|\text{new entries}|)$ | 事件驱动，毫秒级 | 智能合约/账本自动执行 |
| 单向校准链 | $O(|\mathcal S_{calib}|\cdot N_J)$ | 季度 ~30格×8冲激 ≈ 240 机时 | 旗舰侧机时较 U47 孪生校准**减半** |
| 三场 GP（竞赛锚点） | $O(M^2)$，M≈1.2k | 夜间分钟级 | 竞赛数据权重 ×3 加速收敛 |
| 蒸馏 v4 | GPU 小时级/版本 | 同 v3 + 竞赛技能权重项 | 竞赛技能作为强教师信号 |
| UniBot-V1 运维 | 模组快换 O(1) | 电池/执行器 <5min 换装 | 零停机保证 SOC 协议执行 |

**成本对照（vs U47）**: 
- **新增**：竞赛运营成本（双周 250 机时）、期权/保险定价引擎、数据市场合约、裁判多方见证基建。
- **减少**：孪生校准机时减半（单向替双向）、强制恢复哨兵机时归零（竞赛强制覆盖取代）、反 farming 审计成本（规则前置替事后惩罚）。
- **净效应**：竞赛成本 ≈ 原哨兵+孪生+审计成本之和，**但数据质量质变**（无自选偏差、同机同 protocol、可比性完美），且现金流正向（期权费+保费佣金+数据手续费覆盖运营）。

### 正确性论证

**引理 5（UniBot-V1 竞赛模式下的测量同一性）**: 若 (i) 所有竞赛运行同版本 UniBot-V1 固件 $\mathcal F_{comp}$，(ii) 同 SOC 带中心 $\text{SOC}_0$、同冲激协议 $\text{proto}_{comp}$、同裁判签名启动，(iii) 制造公差 $\epsilon_{mfg}$ 满足 $\epsilon_{mfg} \ll \sigma_{meas}$，则同一技能 $\chi$ 在同一格 $\phi$ 上的多次试验产生的 $(\hat p, \hat J, \hat R_{rec}, \hat C_{rec}, \hat E)$ 为同分布采样。**推论**：竞赛数据天然满足 U47 引理 4 的 SOC 条件化要求，且无平台异质性混杂。∎

**命题 23（激励对齐：共创方边际收益随最难格恢复率单调增）**: 由定义 118，$Rev(\chi) = \sum_d P(d) + \sum_\phi \text{royalty}(\phi) + \text{Prize}$。其中 $P(d) \propto \mathrm{Difficulty}(\phi)\cdot\mathrm{Scarcity}(\phi)$，$\mathrm{Difficulty}(\phi)=\hat p^{UCB}(\phi)/\tau$ 随跌倒概率增大单调增，$\mathrm{Scarcity}(\phi)=1/N_{rec}(\phi)$ 随历史恢复样本数减少单调增。最难格 $\phi_{hard}$ 具有最大 $\hat p^{UCB}$ 与最小 $N_{rec}$，故 $\partial P/\partial R_{rec}(\phi_{hard}) > 0$ 且严格大于易格。版税项 $\text{royalty}(\phi) \propto \text{Revenue}_{deploy}(\phi)$ 亦随部署量增，而部署量受期权费 $\text{fee}(\phi)$ 影响，$\text{fee}(\phi)$ 由定义 117 单调增于 $\hat R^{LCB}_{rec}$。竞赛奖金 $\text{Prize}$ 直接绑定 $\bar S(\chi)$，而 $\bar S$ 含 $\omega_2\hat R_{rec}$ 项。综合得 $\nabla_{R_{rec}(\phi_{hard})} Rev(\chi) > 0$ 且单调。∎

**命题 24（竞赛数据消除恢复场自选采样偏差）**: U47 命题 17 识别的双向偏差源：(a) 能量删失向下偏——由双段尸检 $c_e=1$ 剔除解决（继承）；(b) 自选采样向上偏——源于共创方倾向演示易恢复格。定义 114 的必测格选择权重 $w(\phi)$ 显式含 $\hat\sigma_R(\phi)$（恢复方差大=不确定=优先测）与 $\hat\sigma_p(\phi)$（跌倒不确定=优先测），且 $\mathcal K_{comp}$ 强制覆盖前沿高不确定格。定义 116 要求**所有参赛技能在所有 $\phi\in\mathcal K_{comp}$ 上同机同 protocol 全测**，无「选格」自由度。故竞赛产出的 $\{(\phi, \chi, \hat R_{rec})\}$ 为**设计实验**而非观测数据，自选采样偏差归零。∎

**命题 25（单向校准链的 Δ_{U→F} 界优于双向孪生外推）**: U47 定义 110 的 $\hat\Delta_{plat}$ 需在「σ 与旗舰均可达」孪生格上做亚临界测量，再外推到失稳点，误差含两项：平台差测量噪声 + 亚临界→失稳外推误差（依赖 Lipschitz）。U48 定义 119 仅需旗舰在 UniBot-V1 可达格上测量，$\hat\Delta_{U\to F}$ 直接测量「标准机→旗舰」响应差，**无跨平台外推**（UniBot-V1 内部自一致性由出厂校准+哨兵心跳保证）。外推项仅剩「UniBot-V1 可达格覆盖前沿分布」的分布偏移，由必测格选择权重 $\gamma\mathrm{CommercialValue}(\phi)$ 强制校准格覆盖高价值前沿。故 $\mathbb E[|\hat\Delta_{U\to F}^{UB} - \Delta_{true}|] \le \mathbb E[|\hat\Delta_{plat}^{UB} - \Delta_{true}|]$。∎

**命题 26（期权证书 v4 的风险定价一致性）**: 保费 $\text{premium}(\phi) = \lambda_{base}\cdot \hat p^{UCB}(\phi)\cdot(1-\hat R^{LCB}_{rec}(\phi))\cdot(1+\eta\cdot \text{Age})\cdot(1+\zeta\cdot \hat\Delta_{U\to F}^{UB})$。若 (i) 地图场估计一致（CP 覆盖），(ii) $\hat\Delta_{U\to F}^{UB}$ 为真实平台差的置信上界（命题 25），(iii) 旗舰部署频率与竞赛协议分布匹配，则精算公式为**保守定价**：$\mathbb E[\text{payout}] \le \text{premium}$。期权费 $\text{fee}(\phi)$ 单调增于 $\bar S$ 与 $\hat R^{LCB}_{rec}$，反映市场对「可靠恢复」的支付意愿。证书过期触发保费×10 + 部署熔断，将「静默失效」转化为「显性财务事件」。∎

**命题 27（竞赛频次与前沿扩张的跟随性）**: 设前沿扩张速度 $v_{front} = |\partial_\tau^{(t+1)} \setminus \partial_\tau^{(t)}| / T_{comp}$。竞赛周期 $T_{comp}$ 需满足 $v_{front} \cdot T_{comp} \le |\mathcal K_{comp}| \cdot \rho_{cover}$，其中 $\rho_{cover}$ 为必测格覆盖新前沿的比例。由定义 114 权重含 $\hat\sigma_p, \hat\sigma_R$，新前沿格天然方差大、优先入选。实证建议 $T_{comp}=2$ 周，$K=20$ 足以覆盖典型前沿扩张（<10 新格/月）。若前沿爆发式扩张，可触发**临时竞赛**（应急模式，仅测新格）。∎

### 实验设计

- **头部实验（竞赛 vs 哨兵：恢复场偏差消融）**: 构造 100 格前沿（含 20 个「陷阱格」深缝/湿滑壁/缘台）；对比三组数据源的 R̂_rec 偏差：(A) U47 强制哨兵（月度 20 格）、(B) U48 竞赛（双周 20 格，必测含陷阱格）、(C) 真值（旗舰全阈值搜索，仅验证用）。指标：R̂_rec 在陷阱格上的相对偏差、CP 覆盖率。假设：B 组偏差显著小于 A 组，接近真值。
- **激励对齐实测**: 同批 50 共创技能，U47 奖金制 vs U48 期权+数据费+版税制，跑 3 个竞赛季度（6 轮），追踪各技能在陷阱格上的恢复率投入曲线。指标：陷阱格恢复率增长率、技能迭代方向（是否主动优化难格）。
- **单向校准验证**: 5 个校准格，旗舰做全阈值搜索得真实 Δ_{U→F}；对比 U47 双向孪生外推界 vs U48 单向校准界的保守性与紧度。指标：CI 覆盖率、上界/真值比。
- **期权/保费定价回测**: 用历史部署数据（跌倒、恢复、损失）回测定义 117 精算公式，检验 $\mathbb E[\text{payout}] / \text{premium}$ 比率是否 ≤1（保守）、且不极端（≤0.3 视为过保守）。敏感性分析：κ,λ,η,ζ 各 ±50% 对定价的影响。
- **UniBot-V1 制造公差压测**: 同批 10 台 UniBot-V1 在同 10 格跑竞赛协议，测 $(\hat p, \hat J, \hat R_{rec})$ 的台间方差 vs 台内方差。目标：台间 CV < 5%（引理 5 成立条件）。
- **竞赛规则钻空子红队**: 红队提交「过拟合必测格」「刷分不泛化」策略（如：记忆格子地形、针对冲激协议硬编码恢复）、裁判检测机制（交叉验证格、盲测格、策略静态分析）拦截率。目标：拦截率 > 95%。
- **真机季度运营**: UniBot-V1 机队 20 台，双周竞赛 6 轮/季，旗舰 5 台，前沿 3 类地形×4 季度，完整跑通 U48-CGMC 闭环，产出：证书 v4 版本链、期权成交记录、保费赔付记录、数据市场交易量、共创方分红曲线。

### 风险登记 R423–R432（继承 R415–R422）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R423 竞赛规则被钻空子（过拟合必测格、刷分不泛化） | 证书数据失真，期权定价失效 | 高 | 盲测格（不公布）+ 交叉验证格（历史格重测）+ 策略静态分析（禁硬编码地形）+ 多方见证裁判 |
| R424 UniBot-V1 版本锁死导致创新窒息 | 新传感器/执行器/算法上不去 | 中 | 版本治理：LTS 分支竞赛用、Main 分支研发用；半年大版本、季度小版本；兼容层抽象传感器/执行器接口 |
| R425 期权/保费定价模型参数敏感（κ,λ,η,ζ） | 定价扭曲，市场失灵 | 中 | 参数由链上治理/DAO 动态调整；回测窗口滚动校准；引入「定价挑战赛」众包更优模型 |
| R426 数据市场早期流动性不足（冷启动） | 共创方无现金流预期，不愿投入 | 高 | 平台方做市商（前 4 季度托底收购数据）、种子基金补贴期权费、邀请种子共创方预注册 |
| R427 单向校准链覆盖假设失效（UniBot-V1 可达格不覆盖高价值前沿） | Δ_{U→F} 界失真，保费失真 | 中 | 必测格选择权重 γ 强制商业价值格入校准集；旗舰侧增设「延伸校准格」（仅旗舰测，用于验证外推） |
| R428 竞赛双周频次跟不上前沿爆发式扩张 | 新格无证书数据，部署盲区 | 低 | 临时竞赛触发机制（新前沿格 > 阈值即启动）；竞赛协议模块化，可 48h 内发起 |
| R429 裁判机作弊/偏袒（内部人操纵分数） | 期权归属造假，信任崩塌 | 低 | 多方见证（3 方独立裁判+零知识证明执行轨迹）+ 裁判轮换+作弊罚没机制 |
| R430 保费飙升导致旗舰弃保自担（裸奔部署） | 证书熔断失效，风险转嫁 | 中 | 监管/合规要求：旗舰商业保险强制挂钩 CertV4 保费；裸奔部署触发执照吊销 |
| R431 竞赛协议与真实任务分布偏移（标准冲激 vs 真实扰动） | R̂_rec 竞赛场泛化失效 | 高 | **最大风险**见下；缓解：竞赛协议引入「扰动分布族」（而非单一冲激）、盲测格用真实任务分布采样 |
| R432 三层外衣掩盖本质风险（竞赛+标准机+金融=虚假安全感） | 决策者误以为风险已量化实则被重新包装 | 高 | 证书 v4 强制披露：「竞赛协议分布 vs 真实任务分布 KL 散度」、「Δ_{U→F} 界依赖覆盖假设」、「保费精算回测比率」 |

**最大风险**: **竞赛协议与真实部署的分布偏移**——竞赛在「标准机+标准冲激协议+必测格」上产出的恢复率 R̂_rec，若不能泛化到「旗舰机+真实任务扰动分布+非必测格」，期权定价与保费精算就会系统性失真，证书 v4 变成「竞赛场上的漂亮数字」而非「真实世界的风险承诺」——这比 U47 的采样偏差更隐蔽、更致命，因为它披着「公平竞赛」「标准机」「金融定价」的三层外衣，让决策者误以为风险已被量化实则被重新包装。
<!-- ARTIFACT:END -->
