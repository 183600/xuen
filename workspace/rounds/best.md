# 玄 · UniBot 参赛创新点 · 跨轮研究状态

> 本文件由 xuen 维护：『想法区\",\"产物区』跨轮保留，每次写入整体覆盖对应区块。
> 历史轮次正文（U1-U5 的标记外旧版区）已归档清除；当前有效内容以下方 IDEA / ARTIFACT 区块为准。
<!-- IDEA:START -->
# 想法区 · U20（灵感词：持续学习 / LoRA / 跨物体泛化）

> 灵感驱动研究循环 · 第 1 轮（2026-12-14）
>
> **直觉驱动**：想象一位老裁缝：他不为每件新衣服重学手艺，而是掌握一套基本手法；遇到新布料，只在手法上做小幅调整——调整量天然很小（低秩的），且他记得每种布料的脾气（可检索、会过期的记忆库）。机器人操纵系统恰恰相反：每来一个新物体，要么小时级全量微调，要么硬套旧策略而失败。我们的痛点是：**新物体适应慢、旧技能灾难性遗忘、跨物体泛化无结构性先验**。
>
> **核心洞察**：物体千变万化，但「会抓马克杯 A」到「会抓马克杯 B」的参数变化是低维的——技能增量天然低秩。LoRA 的低秩结构正是「技能增量」的载体：把每个物体上学到的调整存成低秩增量 $\delta_k$，用属性检索并凸组合它们，就能用「组合旧技能」代替「重新学习」。持续学习因此不再是「一个大脑不断改写自己」，而是「一座技能库不断生长、合并、淘汰」。

---

**问题归纳**：
1. **适应慢**：新物体首试成功率低；逐物体全量微调成本小时级
2. **遗忘重**：顺序微调导致灾难性遗忘，旧物体技能静默退化
3. **泛化散**：跨物体泛化靠数据增强硬堆，无「技能可组合」的结构先验
4. **库会乱**：技能库无限增长后检索失准、冗余增量互相干扰——U19「记忆误导」风险的参数化版本

**解法构想**：
- **LoRA 元素**：冻结底座 → 低秩技能增量 → 凸组合 → 秩预算按需分配
- **持续学习元素**：Fisher 门控增训 → 回放缓冲抗遗忘 → 周期性 SVD 合并蒸馏 → 技能库生命周期管理
- **跨物体泛化元素**：属性嵌入 → 凸包检索 → 泛化界 → OOD 门控安全回退
- **对 U19 的继承**：时效记忆机制整体升级为「技能库管理」——记忆条目的内容从「轨迹 + 几何约束」升级为「参数增量 + 回放示范」，衰减规则 $\omega_k$ 原样保留；U19 净证书半径中的「记忆误差项」升级为「组合误差项」

---

**形式化定义**：

定义 1（低秩技能增量）：底座策略 $\pi_0(\cdot;\theta_0)$ 全程冻结。技能 $k$ 表为一组低秩增量 $\delta_k = \{(B_k^{(l)} A_k^{(l)})\}_l$，其中 $B_k^{(l)} \in \mathbb{R}^{d_l \times r}$，$A_k^{(l)} \in \mathbb{R}^{r \times k_l}$，秩 $r \ll \min(d_l, k_l)$，执行时 $W_l \leftarrow W_l + B_k^{(l)} A_k^{(l)}$。

定义 2（技能条目，U19 定义 3 的升级）：$m_k = (\phi_k, \delta_k, \mathcal{E}_k, \omega_k, \gamma_k)$：$\phi_k$ 为物体属性嵌入（形状/材质/质量/摩擦），$\delta_k$ 为技能增量（原轨迹槽位），$\mathcal{E}_k$ 为回放示范集，$\omega_k$ 为信任分（沿用 U19 衰减 $\omega_k(t)=\omega_k^0 e^{-\lambda(t-t_k)}$ 与成败增减规则），$\gamma_k$ 为时效因子。

定义 3（凸组合策略）：对查询属性 $\phi^*$，检索 top-K 技能并组合
$$\delta^* = \sum_{j=1}^K \alpha_j \delta_j,\quad \alpha = \mathrm{softmax}(\langle \phi^*, \phi_j \rangle / \tau_{ret}),\quad \text{s.t. } \|\delta^*\|_F \le \rho_{max}$$
其中 $\rho_{max}$ 为组合风险预算（U19 $r_{net}$ 思想的参数空间对应物）。

定义 4（持续学习目标）：面对新物体 $o_T$，仅在增量空间求解
$$\min_{\delta_{new}}\; L_{new}(\delta_{new}) + \lambda_{rep}\, \mathbb{E}_{o \sim \mathcal{E}_{old}} \big\| \pi(\cdot;o;\mathrm{compose}(\delta_{new})) - \pi(\cdot;o;\text{snapshot}) \big\|^2 + \lambda_{reg}\|\delta_{new}\|_F^2$$
底座与已入库技能冻结；回放集 $\mathcal{E}_{old}$ 为各技能示范的分层采样。

定义 5（泛化界，命题式陈述）：设 $\pi$ 对组合权重扰动 $\Delta\alpha$ 的 Lipschitz 常数为 $L_\pi$，$\phi^*$ 落在已见属性 $\{\phi_j\}$ 的凸包内，且每个 $\delta_j$ 相对其邻域「理想增量」$\delta_j^*$ 的适配误差 $\le \epsilon_{fit}$，则组合策略相对最优适配策略的次优性
$$\mathrm{subopt} \;\le\; L_\pi \cdot \mathrm{diam}\big(\mathrm{conv}\{\phi_j\}\big) \cdot \max_j \epsilon_{fit} + O(\epsilon_{fit})$$
它把「库覆盖度（凸包直径）」与「单技能质量（$\epsilon_{fit}$）」统一成一个可优化的泛化权衡。

**算法框架**：
1. 遇新物体 $o^*$ → 属性嵌入 $\phi^*$
2. 技能库检索 top-K → 组合权重 $\alpha$ → 候选 $\delta^*$
3. OOD 门控：凸包距离 $d_{hull}(\phi^*) > \tau_{ood}$ 或 $\|\delta^*\|_F > \rho_{max}$ → 回退底座 + 保守抓取
4. 组合执行首试；成功 → 信任分 $\omega^+$，入库（新条目或并入最近技能）
5. 失败 → 收集少量交互，对失败梯度做 top-r SVD 确定新增量的秩方向，求解定义 4
6. 入库：新技能 $m_{new}$；周期性合并：冗余增量 randomized-SVD 蒸馏，库规模 $O(\log)$ 增长
7. 闭环：检索函数 $g$ 与技能库共同演化，回放集滚动更新

---

**风险**：检索权重失准导致「错误技能组合」在新物体上产生自信但错误的动作——比单技能失败更隐蔽，且组合 OOD 难以在执行前检出。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · PROGRESS-UNIBOT v22 · PeerArena-Render (审稿竞技场·三段渲染)

## 0. 算法总览：三段渲染 + 出版制治理 + Elo 竞技场

**核心思想**：U22 把 U21 的「推理 + 力控 + 记忆」升级为「中间表示链 + 阶段归因 + 出版制治理」。借鉴 TTS 的多阶段接力（Plan→Profile→Pulse）使失败可分段定位；借鉴学术出版（三审/修订/撤稿）使技能入库有闸门、生命周期有终点；借鉴竞赛 Elo（配对赛、收缩先验）使评分对分布漂移免疫。U20 技能库与 U21 CoT 先验不推倒，只重新安排岗位。

```
新物体 → φ* + CoT先验Ŝ(U21) → Elo×属性检索 → δ* → 可行性检查𝒵_max
   → Plan(S) → Prof(Z) → Voc(冻结) → 执行
        ↓ 在线归因(I62): ρ_P / ρ_F 双残差
   [执行层]   → 重渲染≤2次, 禁更新 → 仍败: 竞技场证据, fallback(π_0)
   [Profile层]→ 审稿报告 → I65修订B_F A_F → I63三审 → 入库/revise/reject
   [Plan层]   → 桌拒计划+CoT批评 → I65修订B_P A_P → 同上
   周期: I64锦标赛+BT重拟合 · U20 SVD合并(兜底) · I66撤稿+ψ_θ蒸馏(语料升级)
```

## 1. I61 StageRender 三阶段渐进生成器 ★ 新增

**动机**：TTS 的可维护性来自「每一步有可检查的中间产物」；端到端策略的失败无从定位。把 U21 的力控标量升级为两段谱表示，执行器固化为冻结声码器。

**形式化**（想法区定义 1）：
- Plan 网络：$S = \mathrm{Plan}_{\theta_P}(\phi^*, \hat S_{cot}; B_P A_P)$，输出接触时序谱
- Profile 网络：$Z = \mathrm{Prof}_{\theta_F}(S, \phi^*; B_F A_F)$，输出力/阻抗谱
- 冻结声码器：$u_t = K_t(x^S_t - x_t) + D_t(-\dot x_t) + u^{ff}_\theta(Z_t, x_t)$——阻抗控制律 + learned 前馈补偿，全域共享
- 技能双段增量 $\delta_k = (B_P A_P, B_F A_F)$，秩预算 $r_P + r_F = r$ 按归因史分配（U20 秩预算的段间细化）

**算法步骤**：
1. CoT 缓存命中（或 $\rho_{net}$ 低且 $\psi_\theta$ 覆盖该属性邻域）→ 直接用 $\psi_\theta$ 先验，跳过 LLM
2. Plan 生成 $S$，检查接触点可达性与力封闭
3. Prof 生成 $Z$，检查 $(S,Z) \subset \mathcal{Z}_{max}$（认证包络：力/力矩上限、滑移裕度）——命题 7 的前提闸门
4. Voc 逐步执行，F/T 流同步记录 $z^{exec}$ 与接触事件 $S_{exec}$

**复杂度**：Plan $O(r_P(d_P+k_P) + n_P d)$ <5ms；Prof $O(T r_F (d_F+k_F))$ <10ms；Voc $O(T)$ <1ms；合计 <20ms（LLM 除外）。

## 2. I62 StageAttributor 阶段归因器 ★ 新增

**动机**：U21 力控误差是单一标量，方案错/技能差/执行抖共享报警通道；TTS 单调对齐的移植使失败可以分段定位。

**形式化**（想法区定义 2）+ 决策表：

| $\rho_P$ | $\rho_F$ | 任务 | 判定 | 动作 |
|---|---|---|---|---|
| >$\tau_P$ | 任意 | 任意 | 执行通道 | 重渲染≤2 → 仍败: fallback, **禁更新**, 记竞技场证据 |
| ≤$\tau_P$ | >$\tau_F$ | 败 | Profile 故障 | 审稿报告 → 修订 $B_F A_F$ |
| ≤$\tau_P$ | ≤$\tau_F$ | 败 | Plan 故障 | 桌拒计划 + CoT 批评 → 修订 $B_P A_P$ |
| >$\tau_P$ | >$\tau_F$ | 败 | 归因歧义 | 不更新, $\eta_{amb}(\phi^*)$↑, 采样存疑 |

**阈值设定**：$\tau_P = \varepsilon_P + 3\sigma_\xi$，$\tau_F = \varepsilon_F + 3\sigma_\xi$；$\varepsilon$ 由声码器忠实性认证离线标定（可行域网格采样执行残差分布）。

**复杂度**：接触检测 $O(T)$；DTW $O(n_P \cdot T)$，$n_P \le 10$；<5ms。

## 3. I63 PeerReviewGate 三审门控 ★ 新增

**动机**：U20「失败即微调即入库」使错误信任无闸门；出版制把质量检验挪到入库之前，比事后合并蒸馏便宜。

**形式化**（想法区定义 3）：评审输出结构化报告 $W = (\text{verdict}, \text{layer}, \text{failures}, \text{suggestions})$。

**算法步骤**：
1. $R_{repro}$：回放集确定性种子重放 q 条，Clopper–Pearson 95% 下界 ≥ $1-\varepsilon_r$
2. $R_{valid}$：声明域扰动 m 条（位姿 ±5cm/±10°，摩擦 ±30%），同口径下界 ≥ $1-\varepsilon_v$
3. $R_{novel}$：对 top-3 属性近邻，参数余弦与属性距离双指标，双近 → reject（冗余）
4. verdict：全过 → accept；单审微败 → minor（小修订再审）；多审败 → major；repro 双败 → reject → 蒸馏语料

**复杂度**：$(q+m)$ 次 trial（异步分钟级）+ $O(K r(d+k))$ 相似度计算。

## 4. I64 EloArena 竞技场评分器 ★ 新增

**动机**：绝对评分（$\omega_k$）依赖全局校准常数，分布漂移后失准；成对相对比较对共同冲击免疫。

**形式化**（想法区定义 4）。

**算法步骤**：
1. 触发：同物体检索中 top-2 技能 Elo 差 < $\Delta_E$（实力存疑）→ 排配对赛
2. 每场 4 trials：技能 k、j 各以 AB/BA 顺序在同一初始状态序列上执行（抵消顺序与物体效应）
3. 在线 Elo 更新（K 因子 $\eta$ 随 $n_k$ 衰减）；周期离线 BT-MLE 重拟合（logistic 交替，闭式）
4. 检索时用收缩分 $\tilde r$；$n_k < n_{min}$ 的新技能按契约 φ_ELO 强制保守

**复杂度**：每场 $O(4T)$ 控制步；锦标赛 $O(M^2/2)$ 场/邻域/周期；BT 重拟合 $O(E \cdot K')$ 离线。

## 5. I65 RevisionTrainer 归因制修订训练器 ★ 继承+改进

**改进点**：U20 定义 4 + U21 I54 的目标按归因层条件化，且只解冻归因层——修订局部性。

$$\min_{\delta_\ell}\; L_\ell + \lambda_{rep}\,\mathbb{E}_{o\sim\mathcal{E}}\big\|\pi(\cdot;o;\delta_\ell,\delta^{snap}_{-\ell}) - \pi(\cdot;o;\text{snapshot})\big\|^2 + \lambda_{anchor}\|\delta_\ell - \delta^{rev}_\ell\|^2 + \lambda_{reg}\|\delta_\ell\|_F^2$$

- $\ell = F$（Profile 故障）：$L_F$ = 力跟踪马氏损失；$\ell = P$（Plan 故障）：$L_P$ = 任务级损失 + CoT 批评项
- $\delta^{rev}_\ell$：归因层失败梯度的 top-r SVD 初始化（继承 U20 I48 秩方向机制，但梯度按层取）
- 回放项沿用 U20 定义 4，snapshot 含另一层冻结增量——两层不同时更新，杜绝合谋训练

**复杂度**：$O(n \cdot r(d+k))$，分钟级异步（继承 U20/U21）。

## 6. I66 LifeCycleDesk 撤稿-蒸馏调度台 ★ 继承+改进

**改进点**：U20 周期合并保留（降为兜底）+ U21 I55 蒸馏保留（语料升级）+ 新增撤稿机制。

**算法步骤**：
1. 撤稿：连续 C 个评审周期 $\tilde r_k < r_{floor}$ 且 $\omega_k < \omega_{floor}$ → 下架（增量入档案，示范留蒸馏库；属性邻域再现高置信证据可复活重投三审）
2. 周期合并（U20 保留、兜底）：冗余簇 randomized-SVD 蒸馏；因 I63 新颖性闸门，合并调用量预期显著下降
3. $\psi_\theta$ 蒸馏（U21 I55 保留、语料升级）：训练对升级为 $(\phi, S, Z, W, \text{归因标签})$，增设归因头 $\psi_{attr}$；部署后低风险物体直接由 $\psi_\theta$ 产生先验（<10ms，跳过 LLM）

## 7. 正确性论证

**命题 7（归因可识别性 / 干净更新保证）**：设执行通道对认证包络内任意 $(S,Z)$ 满足 $(\varepsilon_P, \varepsilon_F, \delta_x)$-忠实性，可行性检查器无误报，$\tau \ge \varepsilon + 3\sigma_\xi$。则
$$\Pr[\text{触发技能更新} \mid S,Z \in \mathcal{Z}_{max}] \le \delta_x + \Pr[\text{检查器漏报}]$$
技能库只吸收归因可靠的更新；U21 R104「错误信任」被形式化封堵为两个可标定的小项。证明：残差超阈在忠实性条件下只能来自（i）执行坏运气（概率 ≤ $\delta_x$）或（ii）输入实际不可行（检查器漏报，单列一项，见 R113）。

**命题 8（共同冲击不变性）**：配对赛固定同物体同初始状态，故任何共同乘性冲击 $c$（夹爪磨损 / 物体分布漂移）使 $P(k \succ j)$ 不变 → Elo 排序不变；而绝对评分的排序在阈值附近可任意翻转（高方差 vs 低方差技能的两技能反例）。在线 Elo 在 Robbins–Monro 步长条件下 a.s. 收敛至真值差（至多差一个平移常数，平移不影响排序），检索排序一致。

**命题 9（评审收紧泛化界 + 库规模覆盖数）**：(i) U20 定义 5 中 $\epsilon_{fit}$ 的输入由单次成败点估计升级为三审置信下界 $\hat\epsilon'_{fit}$——次优界 $\mathrm{subopt} \le L_\pi \cdot \mathrm{diam}(\mathrm{conv}\{\phi_j\}) \cdot \hat\epsilon'_{fit} + O(\hat\epsilon')$ 形式不变，但从期望意义收紧为高概率意义。(ii) 新颖性闸门在属性空间强制最小间隔 $\delta_{sep}$，库规模受 packing 上界 $N_{lib} \le (1 + 2R_{attr}/\delta_{sep})^{d_\phi}$ 约束，参数空间双指标进一步压低同属性包内密度——U20「O(log) 增长」的主张由此获得机制支撑。

## 8. 复杂度汇总

| 环节 | 复杂度 | 延迟 | 备注 |
|---|---|---|---|
| I61 渲染 | $O(r(d+k) + n_P d + T r_F(d_F+k_F))$ | < 20ms | LLM 除外 |
| I62 归因 | $O(n_P \cdot T) + O(T d_f)$ | < 5ms | $n_P \le 10$ |
| I63 评审 | $(q{+}m) \times O(T) + O(K r(d+k))$ | 分钟级 | 异步 |
| I64 竞技场 | $O(M^2/2)$ 场 × $O(4T)$ | 周期异步 | BT 重拟合离线 |
| I65 修订 | $O(n \cdot r(d+k))$ | 分钟级 | 异步（继承） |
| I66 蒸馏 | $O(N \cdot d)$ | 离线 | $N \approx 10^4$（继承） |

## 9. 规格契约（继承 U20/U21 + v22 新增）

| 编号 | 条件 | 说明 |
|---|---|---|
| φ_ATTR | $\square(\text{update} \rightarrow \text{attribution} \in \{P,F\} \wedge \text{解冻层} = \text{归因层})$ | 修订局部性 |
| φ_NORENDER | $\square(\rho_P > \tau_P \rightarrow \neg\text{update} \wedge \text{retry} \le 2 \rightarrow \text{fallback}(\pi_0))$ | 执行层禁更新 |
| φ_FEAS | $\square(\mathrm{execute}(S,Z) \rightarrow (S,Z) \subset \mathcal{Z}_{max} \wedge \text{力封闭通过})$ | 命题 7 前提 |
| φ_REVIEW | $\square(\mathrm{insert}(\Delta) \rightarrow R_{repro} \wedge R_{valid} \wedge R_{novel} \text{通过})$ | 入库闸门 |
| φ_ELO | $\square(n_k < n_{min} \rightarrow \text{排序采用收缩分} \tilde r_k)$ | 保守先验 |
| φ_RETRACT | $\square(\tilde r < r_{floor} \wedge \omega < \omega_{floor} \text{持续} C \text{期} \rightarrow \mathrm{deactivate})$ | 撤稿 |
| φ_SCOPE | $\square(\mathrm{execute} \rightarrow \|\delta^*\|_F \le \rho_{max})$ | 继承 φ_FUSION |
| φ_COVER | $\square(\rho_{net}^{U22} > \tau_{net} \rightarrow \mathrm{fallback}(\pi_0))$ | 继承 φ_COVER |

## 10. 实验设计 E-U22

| 门 | 指标 | 阈值 |
|---|---|---|
| E70 | 归因准确率（注入腐化 S / 腐化 Z / 外力推扰三类故障） | ≥ 85% |
| E71 | 误更新率（仅执行层故障时触发技能更新） | ≤ 5% |
| E72 | 检索质量：Elo×属性 vs U20 纯属性（top-1 成功率） | +15pp |
| E73 | 新颖性闸门近重复拒识率 / 周期合并调用量变化 | ≥ 90% / −50% |
| E74 | 校准：Kendall τ(Elo, held-out 成功率)；共同冲击注入下排序保持 | τ ≥ 0.8 / ρ ≥ 0.9（ω 对照显著漂移） |
| E75 | 首试成功率 / 归因引导二次尝试 vs 盲微调 | ≥ 75%（对齐 U21 E64）/ +10pp |
| E76 | 三阶段管线开销（除 LLM） | < 20ms |
| E77 | 撤稿人工复核确认率 / 误撤率 | ≥ 90% / ≤ 5% |

## 11. 风险登记

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R110 残差串扰 | 计划小错 → 力残差大 → 错层更新 → 双层合谋 | 中-高 | 可行性包络收紧 + 歧义带不更新 + 反事实重渲染（换 S 重放定位） |
| R111 评审过严 | 库生长停滞 | 中 | major revision 路径 + 拒稿语料回收 |
| R112 竞技场成本 | 真机配对赛占用时间 | 中 | 仿真优先 + 同物体批量赛 + Elo 差大者免赛 |
| R113 检查器漏报 | 命题 7 前提破坏（与 R110 同源） | 中 | 保守包络 + 疑难案例回灌训练检查器 |
| R114 撤稿误伤 | 短期运气差被下架 | 低 | 双条件 + C 期连续 + 档案复活 |

## 12. 最值得押注

**I61–I66 PeerArena-Render**：把 U21 的「推理 + 力控 + 记忆」升级为「中间表示链 + 阶段归因 + 出版制治理」。TTS 式三段渲染解决「在哪归因」；出版制三审解决「归因后怎么办」；Elo 竞技场解决「评分怎么不被漂移骗」。U20 技能库、U21 CoT 先验全部保留岗位，只换治理结构。

**最大风险**：残差串扰引发的系统性错层归因——计划层的微小错误以力跟踪残差的形式显形，使修订反复打在 Profile 层上，两个阶段像 TTS 中坏前端被声学模型代偿那样合谋成局部自洽却整体错误的技能对；而回放示范同样产自这对合谋技能，三审的可复现性检验对其免疫，错误将长期潜伏库中。
<!-- ARTIFACT:END -->