# 玄 · 

> 本文件由 xuen 维护：「想法区」「产物区」跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 想法区 · U46（灵感词：轻量化设计 / 抗干扰 / 地形适应）

> 灵感驱动研究循环 · 第 1 轮（2026-12-16）· 模拟人类研究者思考过程 · 承接 U45

**直觉驱动**：U45 把安全栈做便宜、把真机证据做标准化，但它在结尾承认了死穴：回放门控的数据来自「活着回家的机队」在「已学会的路线上」——幸存者偏差不是工程 bug，是**结构性矛盾**：机队的目标函数（最小化跌倒）与数据需求（需要跌倒样本）方向相反，任何被动采集方案都解不开。换三个视角逼问：

- **安全官**看到：回放分数再高的 χ，也只是在幸存者地图上考试，真正的考题（致命地形）根本没进考场；证书的边界带（β∈[caution,2caution]）恰是恢复动作最密集的区域，却只有 DR 仿真证据。
- **测绘师**看到：所有安全声明的外缘就是「失败边界」——p_fall 从安全滑向危险的等值线——但它从未被当作测绘对象；地图学的基本功是去空白处测绘，不是反复描绘已知海岸线。
- **经济学家**看到：U45 把安全栈打到 $50 NPU，真正的红利尚未兑现——不是省电，而是**可弃性**。旗舰跌一次的成本让探索永远不理性；轻量单元为跌倒而设计后，「允许跌倒」的角色第一次在经济上成立。

本轮三个灵感词是造这个「允许跌倒」角色的三块料，拼成接在 U45 飞轮上的**失败泵**：

- **轻量化设计 → 可弃性**：CrashworthyScout 复用 U45 节俭栈，增加缓冲与快换模块，跌倒从「事故」变成「产品」；可弃比 ξ=c_fall(旗舰)/c_fall(侦察)≥10 时，每条有效负样本成本降约一个量级。
- **地形适应 → 失败前沿地图**：把失败概率 p\*(φ) 与标定临界冲激 J\*(φ) 当作地形上的两个物理场，稀疏 GP 测绘；等值线 ∂_τ 即侦察任务书——去 σ 大、|p̂−τ| 小的地方，而不是去安全的地方。
- **抗干扰 → 两个信任支柱**：(1) **野外推扰**——U45 实验室摆锤杆野外化（±5% 力闭环），在前沿格上二分搜 J\*(φ)，把「等自然跌倒」变成「按需诱导失败」；(2) **跌倒尸检**——动量/接触/摩擦/时序四项物理残差 + median-of-means 抗毒聚合，使最高激励的样本同时是最难伪造的样本，R404 从启发式升级为可证伪协议。

飞轮闭环升级：**前沿图指缺口 → 便宜侦察去跌 → 尸检通过入集 → 回放+彩排门控更强 → 证书覆盖边界带 → 机队更安全地扩张 → 新缺口显现**。本质是把 U45 的不可检验假设（数据无幸存偏差）替换成一个可测量量（边界带实机彩排覆盖 ≥n_front）。

**问题归纳**（继承 U45 定义 96–101，聚焦其幸存者偏差与信任缺口）:
1. **结构性幸存偏差**: 机队目标=最小跌倒 ⟂ 数据需求=需要跌倒；KS 检验只能发现已知指纹缺口，发现不了未知未知。
2. **激励与可信性矛盾**: 跌倒加倍偿付使假跌倒收益最高；R404 物理校验是启发式，且无归因（地形/策略/硬件混淆）。
3. **应力梯不可移动**: 标定摆锤是实验室装置；商场/地铁/野地的前沿格无法被 U45 协议覆盖。
4. **证书无边界**: g_θ 证书只覆盖支持集（U45 命题 6 自认），边界带只有 DR 证据。
5. **探索-部署角色冲突**: 同一机队既被要求安全又被要求探索，目标函数互斥。
6. **失败证据未被设计**: 跌倒被当作事故处理；保护性跌倒的截断（rec/fall 标签混淆）系统性污染负样本。

**解法构想**:
- **I187 CrashworthyScout 轻量可弃侦察**: 同套节俭传感+学生守卫，为跌倒而设计；风险预算 B + 授权系数 η 的探索经济学。
- **I188 FailureFrontierMap 失败前沿地图**: φ 空间上 p̂ 与 Ĵ 双场 GP；等值线 ∂_τ + σ 膨胀带 + 外推距离标注未知未知。
- **I189 FieldPusher 野外标定推扰**: 便携 ±5% 推扰杆 + 现场二分搜 J\*(φ)（~6 次冲激收敛到 10% 精度）。
- **I190 FallAutopsy 跌倒尸检与物理证明**: 四残差证明 A(ζ) + 因果归因 y_cause + MoM 抗毒聚合。
- **I191 BoundaryDistill+CertV2 边界感知蒸馏与证书 v2**: DAgger 查询向 K_border 加权；证书=支持集裕度∧边界实机 CP 下界∧(D_bal.vN, Map.vN) 双版本绑定。
- **I192 FrontierRehearsalGate 前沿彩排门**: 四段验证升五段（DR→回放→前沿彩排→影子→灰度）。

**形式化定义**（继承 U38 定义 57–62 / U39 63–68 / U42–U43 69–88 / U44 89–95 / U45 96–101）

定义 102（轻量可弃侦察与探索经济学）: 侦察单元 σ 复用 U45 节俭套件 $\mathcal S$ 与学生守卫 $g_\theta$，增加抗摔设计（缓冲结构+快换执行器模块）；跌倒边际成本 $c^{fall}_\sigma$（快换件+停机）≪ $c^{fall}_F$，可弃比 $\xi=c^{fall}_F/c^{fall}_\sigma$。风险预算 $B$（每周期允许跌倒数）与授权系数 $\eta\in[0,1]$（探索行为的最高风险许可，仅限无人围栏区）。每负样本成本 $\$/\text{fall}=(C_\sigma^{amort}+c^{fall}_\sigma)/n_{fall}^{route}$；命题 16 表明 ξ≥10 且按需诱导时比旗舰被动采集低约一个量级。

定义 103（地形特征嵌入与失败双场）: $\phi(t)=(\mu,\nabla z,\Delta z,\rho,c_{comp},\lambda_{gait})\in\mathbb R^m$（m≤8：摩擦、坡度、不连续、反光、柔顺、步态耦合）。失败概率场 $p^*(\phi)$ 与标定临界冲激场 $J^*(\phi)=\inf\{J: P_{fall}(J,\phi)\ge 1/2\}$。失败前沿 $\partial_\tau=\{\phi: p^*(\phi)=\tau\}$，τ 对应 β_caution 运行点。稀疏 GP 维护后验 $(\hat p,\hat J,\sigma_p,\sigma_J)$；未知未知以 Mahalanobis 外推距离 + σ 膨胀带显式标注，不与已知混同。

定义 104（预算化前沿采集）: 采集效用
$$a(\phi)=\hat\sigma_p(\phi)\cdot\mathbb 1\{|\hat p(\phi)-\tau|\le\epsilon_{ls}\}+\gamma_J\hat\sigma_J(\phi)\mathbb 1\{\hat J(\phi)<J_{ref}\}+\lambda\eta$$
（level-set/STRADDLE 型边界信息 + 临界场不确定性 + 可弃性加成）。侦察路由=预算约束 $\sum \hat p^{UCB}(\text{route})\le B$ 下最大化 $\sum a(\phi)$；旗舰维持安全路由（exploit），调度器按「信息-安全」组合分配两角色。

定义 105（野外标定推扰——抗干扰之一）: 便携推扰杆（力传感闭环 ±5%，继承 U45 的 $\mathcal P$ 协议）+ 现场二分：在前沿格 φ 上对冲激阶梯二分搜索 $J^*(\phi)$，$\log_2(J_{range}/\epsilon_J)\approx 6$ 次冲激内收敛到 10% 精度；记录 $\zeta^{push}$ 与自然跌倒 $\zeta^{nat}$ 分源标注，防协议数据污染生态数据。

定义 106（跌倒尸检与抗毒聚合——抗干扰之二）: 每条 ζ 附证明分数 $A(\zeta)=\min\{A_{mom},A_{contact},A_{friction},A_{timing}\}$：飞行相角动量守恒残差、接触序列与 IMU/编码器一致性、摩擦锥可行性、时序因果（外力信号须先于姿态响应 ≥传导延迟）。归因 $y_{cause}\in\{\text{terrain},\text{policy},\text{hw},\text{amb}\}$。$A<\theta_A$ 或归因 hw 的记录只入隔离区（不给激励、不入前沿图）。通过记录按指纹桶 median-of-means 聚合，对 ≤Ω 比例投毒稳健（命题 12）。

定义 107（边界感知蒸馏与证书 v2）: DAgger 查询分布 $q(s)\propto\pi_T(s)\cdot w(s)$，$w(s)=1+\omega\cdot\mathbb 1\{s\in\mathcal K_{border}\}$，$\mathcal K_{border}=\{s:\beta\in[\beta_{caution},2\beta_{caution}]\}\cup$ 已验证恢复轨迹邻域。证书 v2 = U45 定义 97 支持集裕度 ∧ 边界实机项（前沿格上学生恢复成功率 CP 下界 $\underline R_{border}\ge\theta_{border}$）∧ 绑定 $(D_{bal}.vN,\ \text{Map}.vN)$。

**复杂度分析**: 特征嵌入+采集函数 O(1)/tick，路由 O(|route|·m)（m≤8，秒级）；稀疏 GP（M≈1k 诱导点）再拟合 O(M²) 夜间分钟级；尸检 O(T·d)/条夜间批；推扰二分 ~6 次冲激/格；前沿彩排 n_front≈140（θ=0.9、半宽 5%，CP 反解）；蒸馏 v2 同 U45 + 加权项。

**风险**: 平台迁移鸿沟（侦察动力学≠旗舰动力学）；风险行为伤人/扰民；物理证明被高保真模拟器伪造；前沿图过拟合推扰协议（继承 R401）；保护性跌倒截断偏差；预算耗尽前沿未收敛；侦察机队自身的新幸存者偏差；双版本绑定复杂化。

**最大风险**: 平台迁移鸿沟——失败前沿是在轻量侦察平台的动力学上测绘的，旗舰的失败边界（质量/足底几何/控制器延迟）与之相差 Δ_plat；若出厂校准低估 Δ_plat，五段门控会在一张「便宜的错误地图」上发证书：便宜买到的失败证据可能只是便宜的错觉。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 46. 失败前沿远征飞轮 · CrashworthyScout 轻量可弃侦察 · FailureFrontierMap 失败前沿地图 · FieldPusher 野外标定推扰 · FallAutopsy 跌倒尸检与物理证明 · FrontierRehearsalGate 前沿彩排门 · BoundaryDistill+CertV2 边界感知蒸馏

**动机**: U45 交付了便宜栈与四段验证，但其最大风险（回放幸存者偏差）是结构性的：机队目标（最小跌倒）与数据需求（需要跌倒）恒互斥，被动采集不可能解。本轮三灵感词在 U45 飞轮上接入「失败泵」：轻量化→可弃性（探索的经济学前提），地形适应→失败前沿地图（探索的目的地），抗干扰→野外推扰+跌倒尸检（探索的手段与信任基础）。验证协议四段升五段，把 U45 命题 7 的不可检验前提（数据无幸存偏差）替换为可测量（边界带实机彩排覆盖）。

**符号继承**: U45 节俭套件 $\mathcal S$、学生守卫 $g_\theta$、应力梯 $(\mathcal T,\mathcal P)$、数据集 $\mathcal D_{bal}$、回放下界 $\theta_{rep}$、成本 $C(q)$；U44 平衡信念 $\theta_{bal}$、屏障 $h_{CBF}$、共创库 $\mathcal X$、账本 $\ell_b$；U43 激励总线 $\mathcal M_{bus}$；U38 TerrainMap。新增: 侦察单元 $\sigma$、可弃比 $\xi$、风险预算 $B$、授权系数 $\eta$、特征嵌入 $\phi$、双场 $(p^*,J^*)$、前沿 $\partial_\tau$、证明分数 $A$、归因 $y_{cause}$、边界带 $\mathcal K_{border}$、彩排下界 $\theta_{front}$、平台差 $\Delta_{plat}$。

### 形式化定义（U46-定义 102–107，继承 U45 96–101）

**定义 102（可弃侦察与探索经济学）**: $\sigma$ 复用 $\mathcal S+g_\theta$，抗摔设计（缓冲+快换）；$\xi=c^{fall}_F/c^{fall}_\sigma$；风险预算 $B$、授权 $\eta\in[0,1]$（仅无人围栏区）。$\$/\text{fall}=(C_\sigma^{amort}+c^{fall}_\sigma)/n_{fall}^{route}$。

**定义 103（失败双场与前沿）**: $\phi=(\mu,\nabla z,\Delta z,\rho,c_{comp},\lambda_{gait})\in\mathbb R^m$，m≤8；$p^*(\phi)$ 与 $J^*(\phi)=\inf\{J:P_{fall}(J,\phi)\ge 1/2\}$；$\partial_\tau=\{\phi:p^*(\phi)=\tau\}$；稀疏 GP 后验 $(\hat p,\hat J,\sigma_p,\sigma_J)$；未知未知以 Mahalanobis 外推距离 + σ 膨胀带显式标注。

**定义 104（预算化前沿采集）**: $a(\phi)=\hat\sigma_p\cdot\mathbb 1\{|\hat p-\tau|\le\epsilon_{ls}\}+\gamma_J\hat\sigma_J\cdot\mathbb 1\{\hat J<J_{ref}\}+\lambda\eta$；路由在 $\sum\hat p^{UCB}\le B$ 约束下最大化 $\sum a$；旗舰 exploit、侦察 explore，调度器组合分配。

**定义 105（野外推扰）**: 便携 ±5% 力闭环推扰杆（$\mathcal P$ 的野外化）；前沿格上二分搜 $J^*(\phi)$，~6 次冲激到 10% 精度；$\zeta^{push}$ 与 $\zeta^{nat}$ 分源标注。

**定义 106（尸检与抗毒）**: $A(\zeta)=\min\{A_{mom},A_{contact},A_{friction},A_{timing}\}$；$y_{cause}\in\{\text{terrain},\text{policy},\text{hw},\text{amb}\}$；$A<\theta_A$ 或 hw → 隔离区（无激励、不入图）；通过者按指纹桶 MoM 聚合。

**定义 107（边界蒸馏与证书 v2）**: $q(s)\propto\pi_T(s)(1+\omega\cdot\mathbb 1\{s\in\mathcal K_{border}\})$；证书 v2 = 支持集裕度（U45 定义 97）∧ $\underline R_{border}\ge\theta_{border}$（CP 下界）∧ 绑定 $(D_{bal}.vN,\text{Map}.vN)$。

### 算法 U46-FFFE（Failure-Frontier Field Expedition，失败前沿远征）

```python
# ── ELOOP 侦察环（在线；轻量单元专属，允许跌倒）──
def U46_FFFE_expedition(scout, Map, B, eta):
    phi = TerrainEmbed(scout.proprio, Map.prior)          # O(1) 特征嵌入（定义 103）
    route = BudgetedFrontierRoute(Map, a_fn, B)           # 定义 104：Σ p^UCB <= B
    for cell in route:
        s_body = scout.step()
        F = U45_burst_depth_if_needed(s_body)             # 复用 U45 节俭感知（定义 96）
        if Map.frontier(cell) and PushDue(cell):          # 野外推扰：二分搜 J*(φ)
            J = FieldPusher(rig, cell, binary_search=True)   # ±5% 冲激，~6 次/格
        u = g_theta(s_body, beta, F)                      # 复用 U45 学生守卫
        if beta < beta_explor and eta_permits and UnmannedZone(cell):
            u = ProbeStep(s_body, eta)                    # 授权风险行为（仅无人围栏区）
        if not Capturable(s_body):
            u = ProtectiveFall(scout)                     # 为跌倒而设计：缓冲+快换
            Ledger.log(zeta(src='expedition', y='fall', push=J, attest_raw))
            Map.mark_pending(cell)                        # 跌倒格入待尸检队列
    return route_stats                                    # 跌倒数/信息量/预算消耗

# ── DLOOP 部署环（旗舰机队；安全策略不变）──
# U45_FRBD_deploy(...) 原样运行；
# 增量：账本条目附 frontier-cell 标记与指纹，作为地图的被动观测源（无风险行为）。

# ── MLOOP 制图-冶炼环（离线，事件驱动）──
def U46_FFFE_mining(ledger, Map, D_bal, X, M_bus):
    for zeta in ledger.export_new():
        A, cause = FallAutopsy(zeta)                      # 定义 106：四残差+归因
        if A >= theta_A and cause != 'hw':
            D_bal.ingest(zeta); Map.update_robust(zeta)   # MoM 抗毒聚合
        else:
            M_bus.quarantine(zeta)                        # 无激励，留审计
    Map.refit_sparse_GP()                                 # O(M^2)，夜间分钟级
    tasks = PlanExpedition(Map, a_fn, B_next)             # 下一周期侦察任务书
    g_theta = DistillDAggerV2(teacher, D_bal.train, K_border)   # 定义 107
    for chi in cocreated_queue:                           # 五段验证：
        R_lb = ClopperPearsonLower(                       #   DR -> 回放 ->
            ReplayTest(chi, trig(D_bal) ∪ boundary_traces))
        if R_lb >= theta_rep:
            F_lb = ScoutRehearsalCP(chi, Map.frontier_cells,
                                    n_front=140)          #   前沿彩排（CP 下界）
            if F_lb >= theta_front: ShadowRun(chi)        #   -> 影子 -> 灰度
        else:
            M_bus.request_fix(chi.prov, evidence=zeta_ids)
    M_bus.reward(chi.prov, fall_bonus=(y == 'fall' and A >= theta_A))  # 证明绑定激励
    publish(Map.vN, cert=(eps_cert, D_bal.vN, Map.vN))    # 双版本绑定（命题 15）
```

### 复杂度分析

| 阶段 | 复杂度 | 成本目标 |
|---|---|---|
| 特征嵌入 + 采集函数 | $O(1)$/tick | <0.2ms（复用 U45 本体栈） |
| 预算化路由 | $O(\|route\|\cdot m)$，m≤8 | 秒级/任务书 |
| 稀疏 GP 再拟合 | $O(M^2)$，M≈1k 诱导点 | 夜间分钟级 |
| 野外推扰二分 | ~6 次冲激/格（±5%） | $J^*$ 收敛到 10% 精度 |
| FallAutopsy | $O(T\cdot d)$/条 | 夜间批处理 |
| 前沿彩排 | $n_{front}\approx 140$ 次/技能（CP：θ=0.9、半宽 5%） | 侦察机时，非旗舰 |
| 蒸馏 v2 | $O(\|\mathcal D_{bal}\|\cdot E)$ + 加权项 | GPU 小时级/版本 |
| 旗舰侧增量 | $O(1)$（账本附标记） | 不改变 DLOOP 实时性 |

**成本对照**: 每条有效跌倒样本成本 ~10×↓（ξ≥10 + 按需诱导，命题 16）；致命地形覆盖从「被动等」变为「按需测」；新技能验证增加侦察机时段，但替换最贵的「上线后事故」尾代价。

### 正确性论证

**引理 3（平台条件下的侦察数据有效性）**: 若 (i) 场量全部以 φ 条件化且 φ 不含平台私有维度，(ii) 跌倒归因非 hw，(iii) 尺度比落入动态相似带（Froude 标度），则 $|p^*_\sigma(\phi)-p^*_F(\phi)|\le\Delta_{plat}$；$\Delta_{plat}$ 由出厂推扰自校准（R406 个体化机制的推广）上界化并写入证书。∎（条件性：三条不满足即证书不外推）

**命题 11（前沿一致性）**: Lipschitz 核 + ε-网覆盖 φ 空间时，边界估计误差由后验方差主导；主动采集（定义 104）把样本集中到 $|p-\tau|\le\epsilon_{ls}$ 带内，带内后验方差以 $O(1/n_{band})$ 下降（level-set 估计标准速率）；未知未知带不参与任何门控（外推距离判据，非静默）。∎

**命题 12（抗毒界）**: 投毒比例 ≤Ω 时，单条伪造须同时通过四项物理残差（各通过概率 ≤q_forge<1，近似独立），有效投毒率 ≤Ω·q_forge⁴；MoM（分桶中位）给出次高斯尾，前沿估计偏差 $\le O(\Omega q_{forge}^4/\sqrt n)+O(\epsilon_{KS}\cdot\mathrm{Lip})$。高保真伪造须解全动力学反问题或留下时序指纹。∎

**命题 13（预算化探索的双向保证）**: 路由以 GP 后验 1−δ 覆盖的上界 $\hat p^{UCB}$ 估计跌倒概率且约束 Σ≤B，则侦察周期实际跌倒数以 ≥1−δ 不超过 B（安全侧）；边界带采样率严格大于任何固定安全路由（后者边界带采样率≈0）（信息侧）。∎

**命题 14（五段门控：把假设换成测量）**: U45 命题 7 的偏差界 $O(\epsilon_{KS}\cdot\mathrm{Lip}_\chi)$ 依赖不可检验前提「触发集覆盖真实暴露分布」。五段版回放测试集 = $\text{trig}(\mathcal D_{bal})\cup\text{boundary\_traces}$（尸检通过的失败面邻域），且前沿彩排在物理前沿格直接测 χ，得 $P_{danger}\le\varepsilon_1+\varepsilon_{rep}+\varepsilon_{front}+\varepsilon_2+\varepsilon_3$；$\varepsilon_{rep}$ 的前提从「无幸存偏差」弱化为「边界带 ≥n_front 次实机彩排覆盖」——不可检验假设被可测量量替换。∎

**命题 15（证书 v2 复合有效性）**: 支持集裕度（U45 命题 6）∧ 边界 CP 下界 ≥θ_border ∧ 双版本绑定（U45 命题 10 推广到 Map.vN）⇒ 证书在支持集∪边界带内有效；边界带保证不再由 Lipschitz 外推单独承担，而由实机证据承担——补上 U45 命题 6「支持集外无保证」中最危险的一块。∎

**命题 16（每负样本成本）**: 旗舰高危路线跌倒率 p、修复成本 $c_F$；侦察同路线 $p_\sigma\approx p$、修复 $c_F/\xi$；被动采集每样本成本 ∝ $c_F/p$，侦察+按需诱导 ∝ $(c_F/\xi+\text{开销})/(\eta_{probe}\cdot p)$，ξ≥10 时降约一个量级。注意：本命题是经济性的，统计有效性由引理 3 承担——两者缺一即不成立。∎

### 实验设计

- **头部实验（幸存者偏差封堵）**: 构造「玻璃走廊」封闭格——训练、地图、回放均不可见；同批 50 个共创技能，U45 四段 vs U46 五段上线，测致命格事故率；假设: 五段拦截数显著更高（试验量由功效公式给出）。
- **侦察经济学**: 旗舰 vs 侦察的 $/valid fall sample；预期 ≥10×；同时测 Δ_plat 出厂校准的残差分布（引理 3 的经验上界）。
- **前沿图消融**: random vs UCB-uncertainty vs STRADDLE 型采集，封存格上测边界 F1 与 $J^*(\phi)$ 估计误差。
- **投毒消融**: Ω∈{0,5,10,20}% 假跌倒注入（物理违反型 vs 物理一致伪造型），有/无尸检+MoM，测前沿偏差。
- **学生 v2 消融**: v1 vs 边界加权蒸馏，K_border 上实机恢复成功率（CP 下界）。
- **野外推扰一致性**: 便携杆 ±5% vs 实验室台架同格复测；ζ^push/ζ^nat 双通道交叉验证（防 R410）。
- **真机**: 侦察机队月度预算 B=20；2 类侦察平台 × 3 类前沿地形（砾石缘/湿瓷砖坡/玻璃+强光）。

### 风险登记 R407–R414（继承 R399–R406）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R407 平台迁移鸿沟 Δ_plat 低估 | 错误地图发证书 | 高 | 出厂推扰自校准标定 Δ_plat + Froude 相似带 + 边界证书只对已彩排平台发放 |
| R408 风险行为伤人/扰民 | 安全/法律 | 中 | 侦察限定围栏场地/无人区（η 门控）+ 夜间 + 护航 |
| R409 物理证明被伪造 | 毒数据入图 | 低 | provenance+质押（U43）+ 时序指纹 + 抽检复测 |
| R410 前沿图过拟合推扰协议 | teaching to the test（继承 R401） | 中 | 封存格 + ζ^push/ζ^nat 双通道交叉校验 + 第三方复测 |
| R411 保护性跌倒截断偏差 | rec/fall 标签混淆 | 中 | 尸检归因 y_cause + 保护动作反事实标注 |
| R412 预算耗尽前沿未收敛 | 边界带覆盖不足 | 中 | 信息/成本比自适应分配 + 分级授权（B 分层） |
| R413 侦察机队的新幸存者偏差 | 路由偏置地图 | 低 | 采集函数显式含 σ 项 + 定期随机盲格采样 |
| R414 双版本绑定复杂化 | 证书管理成本 | 低 | Map.vN 单调 + 回归门继承 R405 |

**最大风险**: 平台迁移鸿沟——失败前沿在侦察平台动力学上测绘，旗舰失败边界与之相差 Δ_plat；出厂校准一旦低估，五段门控会在「便宜的错误地图」上发证书：便宜买到的失败证据可能只是便宜的错觉。
<!-- ARTIFACT:END -->
