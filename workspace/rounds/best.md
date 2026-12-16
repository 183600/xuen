# 玄 · 

> 本文件由 xuen 维护：「想法区」「产物区」跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 想法区 · U45（灵感词：低成本方案 / 真机评测 / 数据集构建）

> 灵感驱动研究循环 · 第 1 轮（2026-12-16）· 模拟人类研究者思考过程 · 承接 U44

**直觉驱动**：U44 给了具身执行层完整的安全叙事——深度给地面真值、平衡给身体真值、共创给长尾策略——但换三个视角审视，它「贵」且「证据薄」：CFO 看到全时深度 + 1kHz QP-CBF + MPC 的旗舰硬件账单；实验室主任看到三段验证里「真地从没被物理验证过」的证据空洞（U44 自认的最大风险恰是「仿真好看、真地未验证」）；数据科学家看到 BalanceLedger 每天写入上万条近失/跌倒记录却只当追责账本用——数据在睡觉。本轮三个灵感词是三把互相咬合的钥匙，拼成一个飞轮：

- **低成本方案** 像把实验室仪器变成家电：本体感知（IMU/编码器/足底接触）近乎免费且 1kHz 全时可用，昂贵的深度只需「按需突发」；教师栈（EKF+QP-CBF+MPC）可蒸馏成 $50 NPU 上 <0.1ms 的学生守卫。安全不该是大厂特权。
- **真机评测** 像药理学的临床试验分期：把「预测余量 $\hat\beta$ vs 实测 $\beta$」校准曲线从论文插图升级为准入门槛。标准化的「平衡应力梯」——分级地形瓷砖 + 标定推扰摆锤 + 统计功效公式——让每个技能/配置上真地前先拿成绩单，试验量由公式给出而非拍脑袋。
- **数据集构建** 像把账本变成公共基础设施：$\ell_b$ 的 $\zeta$ 记录天然就是数据集原料；加同意分层、指纹去重、版本化，沉淀为 BalanceEventDataset；新共创技能先在真实数据上「回放门控」（CPU 分钟）再进影子（真机小时），验证成本降一个量级；跌倒负样本经 U43 激励总线加倍偿付（跌倒保险池）。

飞轮闭环：**便宜栈 → 部署面广 → 真机数据多 → 回放验证便宜 → 新技能更便宜地安全上线 → 部署更广**。它直接攻击 U44 最大风险：玻璃/强光盲区里「未验证的恢复技能」，现在必须先过真实数据回放与真机应力梯两道物理证据门。

**问题归纳**（继承 U44 定义 89–95，聚焦其成本与证据缺口）:
1. **全时感知贵**: 深度融合按最坏情况常开（<8ms/帧 @ VGA 全时），功耗/热/成本三重罚；而 ~95% 时间地面平凡，本体感知足以维持信念。
2. **教师栈贵**: QP-CBF/MPC 需要实时求解器、调参专家与旗舰算力，中小团队覆盖率上不去。
3. **真地证据缺失**: 三段验证（DR/影子/灰度）不产生标定的物理事实；$\beta_{min}$ 校准与恢复成功率无统一测量协议，各家自说自话。
4. **账本数据沉睡**: $\ell_b$ 只用于追责与在线辨识，近失/跌倒分布没有变成可复用资产；每个新共创技能都走全流程真机灰度，边际成本高。
5. **跌倒样本稀缺无激励**: 全行业最珍贵的负样本（跌倒前 0.5s 的身体+地形+动作三元组）无人贡献、无处汇集。

**解法构想**:
- **I182 FrugalBalanceStack 节俭平衡栈**: 本体全时 + 深度按需突发（地形类后验熵触发）+ 蒸馏学生守卫 $g_\theta$，安全栈从旗舰下沉到 $50 NPU。
- **I183 BalanceStressBench 平衡应力梯**: 地形梯 × 标定推扰协议 × 功效公式的真机基准，成绩单即准入门槛。
- **I184 BalanceEventDataset 平衡事件数据集**: $\ell_b$ → 同意分层的公共数据集 $\mathcal D_{bal}$，版本化、指纹去重、可回放。
- **I185 ReplayGate 回放门控**: 三段验证升级为四段（DR→回放→影子→灰度），回放成功率带 Clopper–Pearson 置信下界。
- **I186 SafetyPerDollar 帕累托协议**: 以 $/W/算力为成本轴、应力梯成绩为安全轴，交付「每美元安全」前沿曲线。

**形式化定义**（继承 U38 定义 57–62 / U39 63–68 / U42–U43 69–88 / U44 89–95）

定义 96（节俭感知与按需深度）: 传感套件 $\mathcal S=\{\text{IMU}_{1kHz},\text{编码器},\text{足底接触}\times4,\text{深度}_{按需}\}$，模态成本 $c_s=(\$,W,\text{lat})$。本体信念 $\theta_{bal}^{-}=(c,\dot c,\xi,\beta_{bal})$ 全时 $O(1)$ 可用；地形类后验熵 $\mathcal H_{terr}(t)=H[p(\text{class}\mid s^{\text{proprio}}_{1:t})]$。深度突发触发
$$\text{burst}(t)\iff \mathcal H_{terr}(t)>H_{th}\ \vee\ \beta_{bal}(t)<\beta_{caution}\ \vee\ t_{footfall}<\Delta_f$$
触发器设计为「假阳性便宜、假阴性保守」：漏触发时候选落脚集退化为 $\mathcal F_{safe}=\emptyset$（未知=不可踏），错误方向是高估风险而非低估风险。

定义 97（蒸馏平衡守卫与支持集证书）: 教师 $\Pi_T$=（EKF+QP-CBF+MPC-LIPM，U44 定义 89/93/94）；学生 $g_\theta=\arg\min_\theta\ \mathbb E_{s\sim\mathcal D_{bal}^{train}}\|\Pi_T(s)-g_\theta(s)\|_2^2$（DAgger 交互式蒸馏消除复合误差）。证书：取 $\beta$-临界状态集 $\mathcal K=\{s:\beta_{bal}(s)<2\beta_{caution}\}$ 的 $\epsilon$-网 $\mathcal K_\epsilon$，若 $\forall s\in\mathcal K_\epsilon:\ h_{CBF}(g_\theta(s))\ge\delta$ 且 $\operatorname{Lip}(h\circ g_\theta)\le L$，则支持集 $\operatorname{supp}(\mathcal D_{bal})$ 内屏障裕度 $\ge\delta-L\epsilon$；证书以 $\varepsilon_{cert}$ 发布并绑定数据集版本 $D_{bal}.vN$。

定义 98（平衡应力梯与成绩单）: 地形梯 $\mathcal T=\{(t_k,d_k)\}_{k=1}^K$（干/湿瓷砖→砾石→地毯→玻璃+强光），$d_k$ 为可量化难度（摩擦 $\mu$、坡度、不连续 $\Delta z$、反光率）；推扰协议 $\mathcal P=\{(J_j,t_j)\}$ 为标定冲激（摆锤冲击头+力传感闭环，冲激精度 ±5%）。被测配置 $q$ 的成绩单 $\mathrm{card}(q)=(\hat p_{fall},\hat p_{near},\hat p_{rec},\mathrm{ECE}_\beta,t_{rec})_k$；每格试验量由 Wilson 半宽反解 $n_k\ge z_{\alpha/2}^2\hat p(1-\hat p)/\epsilon_w^2$（$\hat p{=}1\%,\epsilon_w{=}1\%,\alpha{=}0.05\Rightarrow n\approx380$）。

定义 99（平衡事件数据集）: $\zeta=(\text{traces}_{proprio},\beta(\cdot),\text{depth\_hash}/\text{稀疏点云},\text{contact},y\in\{\text{stand},\text{near},\text{fall},\text{rec}\},\chi_{id},\text{prov},\text{consent}\in\{0,1,2\},\text{fingerprint})$；fingerprint=（地形类，天气代理，平台型号，任务模式）；按 fingerprint 分组划分 train/val/replay-test 防泄漏；端侧脱敏（人脸/车牌/室内布局），许可分 public/licensed/private，版本化 $D_{bal}.vN$。

定义 100（回放门控与四段验证）: 在触发子集 $\text{trig}(\mathcal D_{bal})=\{\zeta:y\in\{\text{near},\text{fall}\}\vee\beta<\beta_{caution}\}$ 上，$\hat R_{rep}(\chi)=\sum_i w_i\mathbb 1[\text{Rollforward}(\zeta_i,\chi)\ \text{可捕获}]$，$w_i\propto\pi_{target}(\text{fp}_i)/\pi_{fleet}(\text{fp}_i)$ 修正机队分布偏差；Rollforward = 从触发点以记录状态+指纹选型的高保真模型前滚 $\chi$。门控：Clopper–Pearson 下界 $\underline R\ge\theta_{rep}$ 方可进影子；四段 union bound $P_{danger}\le\varepsilon_1+\varepsilon_{rep}+\varepsilon_2+\varepsilon_3$（U44 命题 5 升级）。

定义 101（每美元安全帕累托）: 配置成本 $C(q)=C_{hw}+T\cdot C_{power}+C_{compute}$（$/W$/算力三口径），安全分 $S(q)=\sum_k d_k(1-\hat p_{fall}(q,t_k))$；前沿 $\mathcal Q^*=\{q:\nexists q',\,S(q')\ge S(q)\wedge C(q')\le C(q)\}$，交付 $S/C$ 曲线与推荐配置点。

**复杂度分析**: 本体信念+熵触发 $O(1)$/tick；深度突发按需，占空比目标 ≤10%（对比 U44 全时深度省 ~90% 感知能耗）；学生守卫 $O(1)$ <0.1ms @ $50 NPU（教师 QP <2ms @ 旗舰）；蒸馏离线 $O(|D_{bal}|\cdot E)$；回放门控离线 $O(|\text{trig}|)$（CPU 分钟级）；应力梯单格 $n\approx380$ 次由公式定。

**风险**: 学生证书仅覆盖数据支持集（OOD 静默失效）；回放数据由幸存机队采集（幸存者偏差）；应力梯可被过拟合（teaching to the test）；飞行相 ZMP 未定义致 $\beta$ 虚高；同意分层执行不严。

**最大风险**: 回放门控的幸存者偏差——$\mathcal D_{bal}$ 由「活着回家的机器人」在「已学会的路线」上采集，最致命地形与最危险恢复失败恰好系统性缺席；$\chi$ 在回放中得高分，可能只因为它从未见过真正的失败面。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 45. 节俭真机平衡数据飞轮 · FrugalBalanceStack 节俭平衡栈 · BalanceStressBench 平衡应力梯 · BalanceEventDataset 平衡事件数据集 · ReplayGate 回放门控 · SafetyPerDollar 每美元安全

**动机**: U44 补齐执行层后暴露「三贵一睡」——全时深度贵、教师栈贵、真地证据缺失、账本数据沉睡。U44 最大风险（深度失效面 × 未验证共创技能叠加）本质是**证据缺口**而非模型缺口：仿真/影子/灰度都不产生标定的物理事实。本轮三灵感词以飞轮解法承接：便宜栈扩大部署面 → 部署产生真机数据 → 数据集使回放验证便宜 → 新技能更便宜地安全上线。同时把 U44 三段验证升级为四段，在 DR 与影子之间插入**真实数据回放门**，直接封堵「仿真好看、真地未验证」。

**符号继承**: U44 平衡信念 $\theta_{bal}$、契约 $\kappa$、共创库 $\mathcal X$、账本 $\ell_b$、CBF 屏障 $h_{CBF}$；U43 DR 分布 $\mathcal D_{(\cdot)}$ 与激励总线 $\mathcal M_{bus}$；U38 TrustLedger 与 TerrainMap。新增：节俭套件 $\mathcal S$、学生守卫 $g_\theta$、应力梯 $(\mathcal T,\mathcal P)$、数据集 $\mathcal D_{bal}$、回放下界 $\theta_{rep}$、成本函数 $C(q)$。

### 形式化定义（U45-定义 96–101，继承 U44 89–95）

**定义 96（节俭感知与按需深度）**: $\mathcal S=\{\text{IMU}_{1kHz},\text{编码器},\text{足底接触}\times4,\text{深度}_{按需}\}$，$c_s=(\$,W,\text{lat})$。本体信念 $\theta_{bal}^{-}$ 全时 $O(1)$；深度突发触发
$$\text{burst}(t)\iff \mathcal H_{terr}(t)>H_{th}\ \vee\ \beta_{bal}(t)<\beta_{caution}\ \vee\ t_{footfall}<\Delta_f$$
漏触发 → $\mathcal F_{safe}=\emptyset$（未知=不可踏），错误方向保守。

**定义 97（蒸馏守卫与支持集证书）**: $g_\theta=\arg\min_\theta\mathbb E_{\mathcal D_{bal}^{train}}\|\Pi_T(s)-g_\theta(s)\|^2$（DAgger）；证书 $=\min_{s\in\mathcal K_\epsilon}h_{CBF}(g_\theta(s))\ge\delta$，$\mathcal K$ 为 $\beta$-临界状态集，绑定 $D_{bal}.vN$。

**定义 98（应力梯与成绩单）**: $\mathcal T=\{(t_k,d_k)\}$（干/湿瓷砖→砾石→地毯→玻璃+强光），$\mathcal P=\{(J_j,t_j)\}$ 标定冲激（±5%）；$\mathrm{card}(q)=(\hat p_{fall},\hat p_{near},\hat p_{rec},\mathrm{ECE}_\beta,t_{rec})_k$，$n_k\ge z_{\alpha/2}^2\hat p(1-\hat p)/\epsilon_w^2$（例 $\approx380$）。

**定义 99（平衡事件数据集）**: $\zeta=(\text{traces},\beta(\cdot),\text{depth\_hash},\text{contact},y,\chi_{id},\text{prov},\text{consent}\in\{0,1,2\},\text{fingerprint})$；按指纹分组划分防泄漏；脱敏+三层许可+版本化。

**定义 100（回放门控）**: $\hat R_{rep}(\chi)=\sum_i w_i\mathbb 1[\text{Rollforward}(\zeta_i,\chi)\text{ 可捕获}]$，$w_i\propto\pi_{target}(\text{fp}_i)/\pi_{fleet}(\text{fp}_i)$；CP 下界 $\underline R\ge\theta_{rep}$ 方进影子；四段 $P_{danger}\le\varepsilon_1+\varepsilon_{rep}+\varepsilon_2+\varepsilon_3$。

**定义 101（每美元安全）**: $C(q)=C_{hw}+T C_{power}+C_{compute}$，$S(q)=\sum_k d_k(1-\hat p_{fall})$，帕累托前沿 $\mathcal Q^*$ 与 $S/C$ 曲线为交付物。

### 算法 U45-FRBD（Frugal Real-robot Balance Dataset flywheel）

```python
# ── DLOOP 部署环（在线；本体 1kHz 硬实时，深度按需突发）──
def U45_FRBD_deploy(s_body, depth_queue, X, D_bal_version):
    c, cdot, xi, beta = Propriocept(s_body)          # O(1)：IMU+编码器+接触，全时
    H = TerrainPosteriorEntropy(s_body.hist)         # O(1) 地形类后验熵（定义 96）
    F = None
    if H > H_th or beta < beta_caution or FootfallSoon(s_body, Delta_f):
        Z = DepthBurst(depth_queue)                  # 按需突发，占空比目标 <=10%
        F = QuickTraversability(Z)                   # 融合 U44 terrain.geo
    if F is None: F = FSAFE_EMPTY                    # 漏触发 => 未知=不可踏（方向性保守）
    u = g_theta(s_body, beta, F)                     # 蒸馏学生守卫，<0.1ms @ $50 NPU
    if beta < beta_warn:                             # 濒临违约 -> 恢复（接 U44 内环）
        chi = Retrieve(X, precond(s_body, F))
        if chi and chi.cert_bind == D_bal_version: u = Execute(chi)
        else:                                        # 证书失配/OOD => 教师栈或标准 DCM 恢复
            u = TeacherFallback(s_body) if OODIndicator(s_body) else ICPStepRecovery()
    if not Capturable(s_body): u = ProtectiveFall()
    Ledger.log(zeta(traces, beta, depth_hash, contact, outcome, chi, prov,
                    consent, fingerprint))           # 定义 99 原料，落 U44 BalanceLedger
    return u

# ── BLOOP 基准环（实验室/现场，离线统计，预注册）──
def U45_FRBD_bench(config_q, T, P, prereg):
    card = {}
    for (t_k, d_k) in T:                             # 地形梯：含封存测试格（防过拟合）
        n_k = wilson_n(p_hat=0.01, eps_w=0.01, alpha=0.05)   # ~380，公式定非拍脑袋
        card[t_k] = RunTrials(config_q, t_k, P, n_k) # 标定摆锤推扰，记录 beta_hat vs beta
    card.ECE_beta = Calibration(all_trials)          # U44 影子校准曲线 -> 准入指标
    PublishCard(card, cert=D_bal.version)            # 成绩单 = 部署/上线门槛
    ParetoFrontierUpdate(config_q, card, C(config_q))# 定义 101：S/C 曲线
    return card

# ── RLOOP 数据-回放环（离线，事件驱动）──
def U45_FRBD_replay(ledger, X, D_bal, M_bus):
    D_bal.ingest(ledger.export())                    # 同意分层+指纹去重+脱敏+版本化
    if FingerprintKS(trig(D_bal), target) > eps_KS:
        ActiveCollect(T, budget)                     # 分布缺口 -> 应力梯定向补采
    g_theta = DistillDAgger(teacher_stack, D_bal.train)  # 每版本重蒸馏+更新支持集证书
    for chi in cocreated_queue:                      # 四段验证：DR -> 回放 -> 影子 -> 灰度
        R_lb = ClopperPearsonLower(ReplayTest(chi, trig(D_bal.replay_test), w))
        if R_lb >= theta_rep: ShadowRun(chi)         # 不过线不进影子：省真机小时
        else: M_bus.request_fix(chi.prov)            # 带证据反馈给贡献者
    M_bus.reward(chi.prov, fall_bonus=(y == 'fall')) # 跌倒样本加倍（保险池，定义 100）
    g_theta.publish(cert=eps_cert, bind=D_bal.vN)    # 证书-版本一致性（命题 10）
```

### 复杂度分析

| 阶段 | 复杂度 | 成本目标 |
|---|---|---|
| 本体信念 + 熵触发 | $O(1)$/tick | <0.2ms |
| 深度突发（按需） | $O(\Delta M)$/burst | 占空比 ≤10%，感知能耗 ~90%↓（vs U44 全时） |
| 学生守卫 $g_\theta$ | $O(1)$/tick，<1M 参数 | <0.1ms @ $50 NPU（教师 QP-CBF <2ms @ 旗舰） |
| 蒸馏（离线） | $O(\|\mathcal D_{bal}\|\cdot E)$ | GPU 小时级/版本 |
| 应力梯单格 | $n\approx380$ 次标定推扰 | Wilson 公式给出，预注册 |
| 回放门控（离线） | $O(\|\text{trig}\|)$ | CPU 分钟级 vs 影子真机小时级 |
| 账本→数据集入库 | $O(1)$ 均摊 | <0.5ms，夜间批处理 |

**成本对照**: 感知能耗 ~90%↓；安全栈算力旗舰 QP → $50 NPU；新技能验证真机小时 → CPU 分钟 + 缩短影子；每美元安全 $S/C$ 曲线量化交付。

### 正确性论证

**引理 2（按需深度的使用点等价与方向性保守）**: 触发条件覆盖 $\beta$-临界与 footfall 邻域；触发点上深度管线与全时方案同代码路径、同质量；补集上强制 $\tau\leftarrow0$，任何感知误差只表现为「放弃落脚点/减速」，不表现为「自信踩上坏地面」。∎（构造性）

**命题 6（蒸馏支持集证书）**: 设 $\operatorname{Lip}(h\circ g_\theta)\le L$、网半径 $L\epsilon\le\delta/2$、网上最小裕度 $\ge\delta$，则支持集内任意状态 $h\ge\delta/2>0$，CBF 前向不变性成立（继承 U44 命题 3）；**支持集外无保证**，须与 OOD 指示器+教师回退联用。∎

**命题 7（回放估计的有限样本覆盖）**: 重要性加权后指纹 KS 距离 $<\epsilon_{KS}$ 时，$\hat R_{rep}$ 偏差 $O(\epsilon_{KS}\cdot\operatorname{Lip}_\chi)$；否则拒绝门控并触发定向补采（不是静默放行）。CP 下界以 $1-\alpha$ 覆盖。∎

**命题 8（成绩单统计强度）**: $n_k$ 由 Wilson/CP 半宽公式给出且格子与 $\alpha$ 预注册，跌倒率声明不可被随机波动推翻、不可被 p-hacking 稀释。∎

**命题 9（四段门控的暴露节省）**: 相同 $P_{danger}$ 预算下，回放段以 CPU 分钟替代部分影子真机小时（拦截率 $\rho$），影子时长需求降为 $T_s(1-\rho)$，总验证成本单调不增。∎（union bound 重分配）

**命题 10（证书-数据集版本一致性）**: $\zeta$ 的 $\beta(\cdot)$ 与部署同管线产生；重蒸馏必出新版本号，旧证书自动失效并触发回归门（老成绩单不回退），保证技能证书可复现。∎

### 实验设计

- **蒸馏消融**: 教师（EKF+QP-CBF+MPC）vs 学生，应力梯全格对比；假设: 学生保留 ≥95% 教师分数、成本 ≤20%。
- **按需深度消融**: 全时 vs 熵触发（占空比 5/10/20%），对比地形误判率与能耗；验证引理 2 的「使用点等价」。
- **回放门控消融**: 四段 vs U44 三段，同批 50 个共创技能，对比 (a) 真机暴露小时 (b) 影子期危险拦截数 (c) 上线后事故率。
- **跨平台泛化**: 同一 $\mathcal D_{bal}$ 蒸馏到 2–3 个便宜平台，探证书迁移边界（命题 6 的支持集外推）。
- **数据集发布**: $\mathcal D_{bal}$ v1 目标 10k 近失 + 1k 跌倒 + 100k 平凡样本，三层许可 + 基准排行榜；跌倒保险池试点。
- **真机场地**: 实验室梯 + 1 处商场/地铁站影子采集（覆盖 U44 高危面：玻璃/强光）。

### 风险登记 R399–R406（继承 R391–R398）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R399 学生 OOD 静默失效 | 支持集外无证书 | 中 | OOD 指示器 + 教师栈/保守步态回退 + 证书标注覆盖域 |
| R400 回放幸存者偏差 | 致命地形系统性缺席 | 高 | 指纹 KS 检验 + 应力梯定向补采 + 保守 $\theta_{rep}$ |
| R401 应力梯过拟合 | teaching to the test | 中 | 封存测试格 + 格子轮换 + 第三方复测 + 预注册 |
| R402 飞行相 $\beta$ 虚高 | 廉价传感失真 | 中 | 飞行相切 $\beta$ 上界取解析最坏值 + 落地接触确认回填 |
| R403 同意分层执行不严 | 隐私/法律风险 | 中 | 端侧脱敏 + consent 硬约束导出 + 审计日志 |
| R404 跌倒保险池被薅 | 刷负样本 | 中 | 指纹去重 + IMU 物理一致性校验 + 质押（接 U43） |
| R405 蒸馏版本漂移 | 证书失配 | 中 | 证书绑定 $D_{bal}.vN$ + 回归门（成绩单不回退） |
| R406 便宜硬件批差异 | 个体行为差异 | 中 | 出厂推扰响应自校准 + 个体化 $\beta_{min}$ |

**最大风险**: 回放门控的幸存者偏差——$\mathcal D_{bal}$ 由「活着回家的机队」在「已学会的路线上」采集，最致命地形与最危险恢复失败恰系统性缺席；$\chi$ 在回放中得高分，可能只因为它从未见过真正的失败面。
<!-- ARTIFACT:END -->
