# 玄 · 

> 本文件由 xuen 维护：「想法区」「产物区」跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- IDEA:START -->
# 想法区 · U44（灵感词：平衡控制 / 深度相机 / 用户共创）

> 灵感驱动研究循环 · 第 1 轮（2026-12-16）· 模拟人类研究者思考过程

**直觉驱动**：U38–U43 把技能网格的「调度层」打磨得越来越精——成本、延迟、博弈、热、社会、激励全部入模，但有一个假设从未被质疑：**执行体本身是稳定的**。对具身智能体（人形/四足/移动操作臂）而言，最怕的不是 P99 超标，而是摔倒——一次跌倒（硬件损坏、任务中断、用户信任崩塌）的代价超过一千次延迟超标。

- **平衡控制** 像走钢丝者的重心调节：执行体不是「点资源」，而是有质心、支撑多边形、捕获点的动力学系统。任何技能（搬运、爬梯、开门）都要先过「平衡可行性」这一关，否则延迟再低、成本再省都无意义。
- **深度相机** 像「看见地面的真实几何」：RGB 会被镜面、花纹、强光欺骗，深度相机给出米制 3D 几何——台阶高度、坡度、可踩踏区域。它把 U38 的抽象 TerrainMap 从「统计可用率」升级为「物理可踩性」。
- **用户共创** 像维基百科之于百科全书：平衡恢复策略（被推后如何迈步、踩滑后如何找回重心）长尾分布且高度场景化，闭门造车写不完、仿真测不全；让用户示范、标注、验证，系统提供域随机化仿真、影子模式与信任分级。

三者拼图：**深度相机给地面真值，平衡控制给身体真值，用户共创给长尾策略**。

**问题归纳**（调度层成果继承 U38–U43，聚焦执行层缺口）:
1. **平衡盲区**: 意图 $\iota^{++}$ 中没有「平衡余量」槽位；调度器可能选出热/社会/成本全优、却让机器人单脚踩在台阶边缘的技能。
2. **地形几何盲区**: TerrainMap 只有延迟/可用率/热/社会维度，没有「这块地面能不能踩、能承受多大冲击」的米制几何；RGB 语义分割无法回答玻璃桥面能否承重。
3. **恢复策略长尾**: 跌倒前 0.5 秒需要场景特化恢复（湿滑、地毯、移动货物），专家写不完、仿真测不全。
4. **共创质量与安全**: 用户示范可能过拟合其居家环境、隐含危险动作（踩椅子够高处），需要可信验证与分级机制。
5. **内外环时间尺度冲突**: 平衡内环 ~1kHz，技能外环 ~1Hz；耦合不当会互相干扰（外环重规划打断平衡控制 → 跌倒）。

**解法构想**:
- **I176 BalanceBelief 平衡信念**: 实时估计并短时预测 $(c,\dot c,\xi,\beta_{bal})$——质心、质心速度、捕获点、平衡余量。
- **I177 DepthElevationTerrain 深度高程地形**: 点云 → 高程图 + 可踏性 + 候选落脚点，作为 TerrainMap 的「几何层」与统计层融合。
- **I178 BalanceContract 平衡契约**: 意图再扩展 $\iota^{\ddagger}=(\ldots,\kappa)$，$\kappa=(\beta_{min}, B_{bal}, \Pi_{rec}, \varphi_{fall})$。
- **I179 CoCreatedRecoveryLib 共创恢复库**: 用户示范的恢复原语，深度键控前条件 + 仿真/影子/灰度三段验证 + 信任分级（接 U38 TrustLedger、U43 激励）。
- **I180 HierarchicalBalanceScheduler 分层平衡调度**: 1kHz 内环（CBF 安全滤波）与 1Hz 外环通过「平衡包络 + 平衡预算」接口解耦。
- **I181 BalanceLedger 平衡账本**: 记录近失/跌倒事件、所用恢复技能、深度快照与贡献者归属，支撑追责与在线辨识。

**形式化定义**（继承 U38 定义 57–62 / U39 定义 63–68 / U42–U43 定义 69–88）

定义 89（线性倒立摆与捕获点）: 质心高度 $h_c$ 近似恒定时，LIPM 动力学为
$$\ddot c = \omega^2 (c - p), \qquad \omega = \sqrt{g/h_c}$$
其中 $c$ 为质心水平位置，$p$ 为压力中心（ZMP）。瞬时捕获点（发散分量 DCM）
$$\xi \triangleq c + \dot c / \omega, \qquad \dot \xi = \omega(\xi - p)$$
平衡余量为捕获点到（未来）支撑多边形 $\mathcal S^+$ 的带符号距离：
$$\beta_{bal} = \operatorname{dist}(\xi, \partial \mathcal S^+), \qquad \xi \in \operatorname{int}\mathcal S^+ \Rightarrow \beta_{bal} > 0$$

定义 90（平衡契约）: $\iota^{\ddagger} = (g,\gamma,\beta,\epsilon,\tau,\sigma,\ldots,\kappa)$，$\kappa = (\beta_{min}, B_{bal}, \Pi_{rec}, \varphi_{fall})$——最小余量、平衡预算（单次执行允许的最大扰动注入）、可用恢复策略集、保护性跌倒策略。

定义 91（深度融合高程地形）: 对配准点云按栅格聚合，每格 $(u,v)$ 得高度 $\hat z$、方差 $\sigma_z^2$（传感器噪声模型驱动）、坡度 $\|\nabla \hat z\|$、粗糙度 $\rho_{rough}$ 与台阶不连续度 $\Delta z$；可踏性
$$\tau(u,v) = \phi\big(w_1(\|\nabla\hat z\| - s_{max}),\ w_2 \rho_{rough},\ w_3(\Delta z - h_{step})\big) \in [0,1]$$
候选落脚点集 $\mathcal F = \{(u,v) \mid \tau(u,v) \ge \tau_{min}\}$，落脚质量 $q_f \in [0,1]$。$n$ 帧独立噪声融合后 $\sigma_z^2 \sim 1/n$。

定义 92（共创恢复技能条目）: $\chi = (\mu, \phi_{pre}, \text{cert}, \text{shadow}, \theta_{trust}, \text{prov})$——运动原语、前条件（键控于可观测的深度/接触特征：坡度、高程模式、IMU 历史）、域随机化仿真证书、影子模式统计、信任分、贡献者归属。

定义 93（平衡可行性与平衡代价）: 技能 $m$ 在状态 $s$ 可执行 iff 其闭环 rollout 满足 $\forall t: \beta_{bal}(t) \ge \beta_{min}$（LIPM 闭式可达性检验）；技能平衡代价 $c_{bal}(m) = \lambda_b \Pr[\min_t \beta_{bal}(t) < \beta_{min}]$ 并入 U39 组合目标 $J$，平衡预算约束 $\sum_{m \in \pi} c_{bal}(m) \le B_{bal}$。

定义 94（分层安全接口）: 外环输出参考轨迹 + 收缩支撑集 $\mathcal S \ominus \beta_{min}$ + 平衡预算 $B_{bal}$；内环用控制屏障函数约束 $\dot\beta_{bal} \ge -\alpha(\beta_{bal})$ 滤波参考；濒临违约时向恢复库请求 $\chi$，仍不可捕获则执行 $\varphi_{fall}$。

**复杂度分析**: 深度融合 $O(M)$/帧（$M$=点数，增量式 $O(\Delta M)$）；平衡估计 $O(1)$/tick；候选技能可行性闭式 rollout $O(H)$，$H\approx20$；MPC 稠密化 QP $O(H^3)$ 但 $H\approx16$，嵌入式 <2ms；恢复检索 $O(\log|\mathcal X|)$；CBF 滤波 $O(1)$/tick。

**风险**: LIPM 对多接触/角动量/非平坦地形的预测偏乐观，余量虚高；深度相机在玻璃/镜面/强光下出现「自信的洞」；用户共创过拟合与刷分。

**最大风险**: 深度失效面（玻璃/镜面/强光）与平衡最危险的高危地形高度重合，而共创恢复库恰在这些感知盲区里给出「仿真好看、真地未验证」的恢复策略，两者叠加使系统在最需要平衡能力的场景以最高置信度执行最不可靠的动作。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 44. 平衡中心深度共创技能执行协议 · BalanceContract 平衡契约 · DepthElevationTerrain 深度高程地形 · CapturePointGuard 捕获点守卫 · CoCreatedRecoveryLib 共创恢复库 · HierarchicalBalanceScheduler 分层平衡调度 · BalanceLedger 平衡账本

**动机**: U38–U43 建立了「意图-地形-调度」的完整调度层（成本/延迟/博弈/热/社会/激励），但全部工作在「执行体稳定」的隐含假设下。具身场景中一次跌倒的代价（硬件、任务、信任）远超任何 QoS 指标劣化。本轮三灵感词补齐执行层三缺口：
1. **平衡维度缺失**: 调度目标 $J$ 与约束集无「平衡余量」，可能选出全优却致跌的技能
2. **地形几何盲区**: TerrainMap 无米制几何（台阶/坡度/承重），RGB 语义无法回答「能否踩」
3. **恢复策略长尾 + 冷启动**: 场景特化恢复策略写不完；用户共创 + 三段验证解决供给与安全

**符号继承**: U38 TerrainMap/TrustLedger；U39 组合目标 $J$ 与 PortfolioReplica；U42 热信念/账本条目 $\ell$；U43 域随机化分布 $\mathcal D_{(\cdot)}$ 与激励契约 $\mathcal M_{bus}$。本轮新增平衡信念 $\theta_{bal}$、几何层 $\text{terrain.geo}$、共创库 $\mathcal X$、平衡账本 $\mathcal L_b$。

### 形式化定义（U44-定义 89–95，继承前轮）

**定义 89（LIPM 与捕获点）**: 质心高 $h_c$ 近似恒定，
$$\ddot c = \omega^2(c - p),\quad \omega=\sqrt{g/h_c};\qquad \xi \triangleq c + \dot c/\omega,\quad \dot\xi = \omega(\xi - p)$$
平衡余量 $\beta_{bal} = \operatorname{dist}(\xi, \partial\mathcal S^+)$（$\xi\in\operatorname{int}\mathcal S^+\Rightarrow \beta_{bal}>0$）。

**定义 90（平衡契约）**: $\iota^{\ddagger} = (\ldots, \kappa)$，$\kappa=(\beta_{min}, B_{bal}, \Pi_{rec}, \varphi_{fall})$。

**定义 91（深度融合高程地形）**: $\text{terrain.geo} = (\hat z, \sigma_z^2, \tau, \mathcal F, q_f)$；可踏性 $\tau(u,v)=\phi(w_1(\|\nabla\hat z\|-s_{max}), w_2\rho_{rough}, w_3(\Delta z - h_{step}))\in[0,1]$；候选落脚点 $\mathcal F=\{\tau\ge\tau_{min}\}$。

**定义 92（共创恢复技能）**: $\chi=(\mu, \phi_{pre}, \text{cert}_{DR}, \text{shadow}, \theta_{trust}, \text{prov})$，$\phi_{pre}$ 键控于深度/接触可观测量。

**定义 93（平衡可行性与代价）**: $\text{Feasible}(m,s)\iff \forall t:\ \beta_{bal}^{m}(t)\ge\beta_{min}$（闭式 rollout）；$c_{bal}(m)=\lambda_b\Pr[\min_t\beta_{bal}(t)<\beta_{min}]$ 并入 $J$，预算 $\sum c_{bal}\le B_{bal}$。

**定义 94（分层安全接口）**: 外环下发 $(\text{ref},\ \mathcal S\ominus\beta_{min},\ B_{bal})$；内环 QP-CBF 保证 $\dot\beta_{bal}\ge-\alpha(\beta_{bal})$。

**定义 95（平衡账本条目）**: $\ell_b=(\text{event}, \chi, \beta(t)\text{ trace}, \text{depth\_hash}, \text{prov}, c_{ver})$——近失/跌倒可追责、可回滚、可辨识。

### 算法 U44-BCDE（Balance-Centric Depth Co-creation Execution）

```python
# ── 外环 ELOOP（1–10 Hz，技能规划层，软实时）──
def U44_BCDE_outer(request, s_body, depth_stream, terrain, skills, X):
    # 1. 深度融合地形（几何层，接 U38 TerrainMap）
    Z = ElevationFuse(depth_stream, terrain.extrinsics)   # 高程/方差/坡度/台阶
    tau = Traversability(Z); F = Footholds(Z, tau >= tau_min)
    terrain.geo = (Z, tau, F)

    # 2. 平衡信念（EKF + DCM 观测，接 U43 域随机化参数分布）
    c, cdot, xi, beta_now = BalanceEstimate(s_body, Z)

    # 3. 意图与候选过滤（硬约束：平衡可行性）
    intent = ParseIntent(request)                          # ι‡ 含 κ=(β_min, B_bal, Π_rec, φ_fall)
    C = match(intent, SemanticRetrieve(intent.g, skills))
    C = {m in C : BalanceFeasible(m, s_body, Z, intent.kappa.beta_min)}  # LIPM 闭式 rollout

    # 4. 平衡感知规划（MPC-LIPM + 落脚点选择 + U39 目标融合）
    ref = MPC_LIPM(c, cdot, intent, F, terrain)            # CoM/ZMP/落脚序列
    env = Shrink(SupportPoly(ref), intent.kappa.beta_min)  # 平衡包络（收缩支撑集）
    cost = lambda m: U39_J(m) + lambda_b * Pr_fail_balance(m, Z)
    pi_star = argmin_{pi in C} sum(cost)  s.t. sum(c_bal) <= intent.kappa.B_bal

    # 5. 下发分层接口
    return Interface(ref, env, intent.kappa.B_bal, pi_star)

# ── 内环 ILOOP（0.5–1 kHz，平衡控制层，硬实时）──
def U44_BCDE_inner(s_body, iface, X_recent):
    u = Track(iface.ref, s_body)
    u = SolveCBF(u, beta_bal(s_body), iface.env)           # ẏβ >= -α(β)，O(1)/tick
    if beta_bal(s_body) < beta_warn:                       # 濒临违约 → 恢复流程
        chi = Retrieve(X_recent, precond(s_body, Z_window))  # 共创恢复库，O(log|X|)
        if chi: u = Execute(chi); Ledger.log(nearmiss, chi)
        else:   u = ICPStepRecovery()                        # 标准 DCM 步进恢复
    if not Capturable(s_body):                             # 不可捕获 → 保护性跌倒
        u = ProtectiveFall(iface.kappa.phi_fall); Ledger.log(fall)
    return u

# ── 共创环 CLOOP（事件驱动 / 离线）──
def U44_BCDE_cocreate(event, X, ledger, M_bus):
    demo = UserUpload(event)                               # 深度快照 + IMU trace + 动作示范
    cert = SimVerifyDR(demo)                               # 三段验证之一：仿真域随机化
    shadow = ShadowRun(demo)                               # 三段验证之二：影子模式对照
    chi = Certify(demo, cert, shadow, tier=TrustTier(ledger))
    if chi.trust >= T_min: X.add(chi)                      # 三段验证之三：灰度分级上线
    ledger.append(l_b); M_bus.reward(chi.prov)             # 接 U43 激励契约
    IdentifyBalanceParams(ledger)                          # 质量/质心偏移/摩擦在线辨识
```

### 复杂度分析

| 阶段 | 时间复杂度 | 空间复杂度 | 工程目标 |
|---|---|---|---|
| 深度融合（增量式） | $O(\Delta M)$/帧 | $O(|grid|)$ | < 8ms（VGA 深度，GPU） |
| 平衡信念估计 | $O(1)$/tick | $O(1)$ | < 0.2ms |
| 候选可行性 rollout | $O(H)$/候选，$H\approx20$ | $O(H)$ | < 0.5ms × \|C\| |
| MPC-LIPM（稠密 QP） | $O(H^3)$，$H\approx16$ | $O(H^2)$ | < 2ms @ 100Hz |
| CBF 安全滤波 | $O(1)$/tick | $O(1)$ | < 0.1ms @ 1kHz |
| 恢复技能检索 | $O(\log\|\mathcal X\|)$ | $O(\|\mathcal X\|)$ | < 1ms（前条件倒排索引） |
| 账本追加 / 参数辨识 | $O(1)$ 均摊 | $O(1)$ | < 0.5ms |

**实时分层**: 内环 1kHz 硬实时（估计+CBF+检索 ≤1ms 预算）；外环 10Hz 软实时；共创环离线，不占关键路径。

### 正确性论证

**引理 1（LIPM 可捕获性）**: 若 ZMP 可固定于 $\xi$（即 $\xi\in\mathcal S$ 且运动学可达），则 $c(t)=\xi+(c_0-\xi)e^{-\omega t}$、$\dot c\to0$——状态可停。∎（LIPM 解析解）

**命题 1（余量 ⇒ 鲁棒可停）**: 若 rollout 全程 $\beta_{bal}(t)\ge\beta_{min}$，则对满足 $\|d_\xi\|_1\le\beta_{min}/\kappa_e$ 的扰动注入（$\kappa_e$ 为感知/跟踪误差增益），仍存在控制使状态可捕获。
*证明提纲*: DCM 误差动力学 $\dot e=\omega e + d$ 为 ISS，增益有界；$\beta_{min}$ 即管道（tube）宽度，吸收有界扰动。∎

**命题 2（多帧融合降低误判）**: 噪声独立 + 外参误差有界时，$n$ 帧融合后 $\sigma_z^2\propto 1/n$，落脚点误判率单调不增且以 $O(1/n)$ 收敛。∎（独立高斯融合 + 阈值化单调性）

**命题 3（CBF 前向不变性）**: QP-CBF 可行时 $\beta_{bal}(t)\ge0$ 不变式成立。∎（标准 CBF 结果）

**命题 4（内外环解耦安全）**: 外环参考变化率限幅 + 包络仅单调收缩时，内环 CBF 可行性不被外环重规划破坏（迟滞论证：参考切换的瞬时 $\dot\xi$ 注入被 $B_{bal}$ 上界约束）。∎

**命题 5（共创技能分级安全）**: 经仿真 DR（逃逸率 $\epsilon_1$）、影子（$\epsilon_2$）、灰度（$\epsilon_3$）三段门控且 $\theta_{trust}\ge T_{min}$ 的技能，危险执行概率 $\le\epsilon_1+\epsilon_2+\epsilon_3$（union bound），且 $\ell_b$ 保证可回滚可追责。∎

### 实验设计

- **仿真**: Isaac/Drake，域随机化 质量/摩擦/延迟/深度噪声（继承 U43 DR 分布）；基线 = 无平衡契约的 U39 调度 + 标准步态恢复
- **指标**: 跌倒率/千米、近失率、恢复成功率按场景分层（玻璃/强光/湿滑/地毯）、共创库边际贡献（消融：无库/专家库/共创库）、MPC 与内环时延 P99
- **真实（影子模式）**: 1000 次执行对比预测余量 $\hat\beta$ vs 实测 $\beta$，输出校准曲线；$\beta_{min}$ 自适应标定
- **共创消融**: 同一技能集下对比 共创库 vs 专家库 的长尾场景恢复覆盖率

### 风险登记 R391–R398（继承 R280–R285 / R380–R390）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R391 LIPM 失配（多接触/角动量） | 余量虚高 → 迟发现 | 高 | 角动量补偿项 + 全身 MPC 局部修正 + $\ell_b$ 在线辨识 |
| R392 深度失效面（玻璃/镜面/强光） | 可踏性图「自信的洞」 | 高 | 失效面检测器 + RGB 语义先验 + 降级为「未知=不可踏」保守策略 |
| R393 共创过拟合 | 迁移误触发/漏触发 | 中 | 深度键控前条件 + 场景分层灰度 + 影子对照 |
| R394 内外环干扰 | 抖振/恢复失败 | 中 | 平衡预算接口 + 参考变化率限幅 + 迟滞带 |
| R395 深度-本体外参漂移 | 支撑投影错位 | 中 | 在线手眼标定校验（标志物/IMU 一致性） |
| R396 刷分 | 库被低质技能污染 | 中 | 信用质押 + 同行验证 + 异常检测（接 U43 激励） |
| R397 保护性跌倒策略有害 | 二次伤害 | 低 | 仿真穷举跌倒姿势 + 护具实测 |
| R398 余量校准漂移 | $\beta_{min}$ 与真实能力错配 | 中 | 近失事件驱动自适应 + 校准曲线监控 |

**最大风险**: 深度失效面（玻璃/镜面/强光）与平衡最危险的高危地形高度重合，而共创恢复库恰在这些感知盲区里给出「仿真好看、真地未验证」的恢复策略，两者叠加使系统在最需要平衡能力的场景以最高置信度执行最不可靠的动作。
<!-- ARTIFACT:END -->