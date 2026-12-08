# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UB-V2-RL1 参赛创新研究（灵感循环 · 单模型多任务 / 数据标注 / 推理延迟）· session r10 · 第 1 轮

**本轮随机灵感词**：小样本学习、状态估计、安全性
**上一轮基础**：SC2M-15（TEMPO-CUE-v9 / UniBot-V10-DGV）——DGM 深度几何、VFA 流匹配动作头、GVM 抓取验证全部上线，BAM 投影 RLS、归因式 OOD、流质量门三项存量改造完成；TAM/VE/IL、TOC、MMP 及底盘 AFW+SRA、SCB-Sparse-Material、Scene-Ont-Stage、JIC、JOE-SPAC、LAX+CBF、SDL、UGS、VSEC-G、PEER、CDR 全部继承。本轮**不推倒重来**：UniBot-V10-DGV 最大的自报风险是**深度系统性失真导致的虚假几何自信**（QM_depth 漏检 → scene-OOD 被误判为 appearance-OOD → verify_geo 虚假高分 → 熔断被「深度看似稳定」抑制），且唯一兜底（触觉确认门 + TOC 配额）依赖触觉通道本身未漂移；上轮结论明确承诺「下一轮聚焦触觉-深度-力矩多传感器互证的可信度推理（贝叶斯融合仲裁）」。本轮灵感词恰是兑现该承诺的完整工具箱：**状态估计**给互证以数学骨架，**小样本学习**解决互证与校准的冷启动，**安全性**把验证从点估计升级为带保证的保守下界；同时顺手修复上轮两处结构性缺口（验证融合输出无置信度传播、新类校准参数无数据来源）。

## 0. 继承声明：上一轮遗留问题 → 本轮灵感词的接法

| SC2M-15 遗留 | 上轮自报风险 | 本轮接法 |
|---|---|---|
| verify_geo 虚假高分（深度系统偏差漏检，R-T51） | 上轮最大风险主因 | 「状态估计」+「安全性」：**MSCI 互证滤波器**——新增力矩负载签名第三通道（Δτ ≈ J^T·m·g，与视觉/触觉漂移机制物理独立，F58），留一共识新息 z_j 做 χ² 检验，FDI 三态状态机（trusted/suspect/demoted）+ 物理分歧闩锁；**验证从「事件级一次性裁决」升级为「隐变量 p* 的带噪观测序列估计」**。 |
| 兜底单点依赖触觉（R-T54/R-T55：依赖触觉未漂移） | 上轮唯一双保险的软肋 | 「状态估计」：触觉从「终裁者」降格为「三通道之一」——单通道漂移时互证检出界 P(漏检) ≤ q^W 依然成立（q ≤ 0.08, W=3 → ≤5.1×10⁻⁴），**防线从「单点可信」升级为「任意单通道漂移可检出」**。 |
| 校准数据稀缺（θ_geo/w1/w2/力廓形仅 F57 已标定类有效） | B24 验证可信性的隐藏前提 | 「小样本学习」：**FSC 层级收缩校准器**——F57+F59 回放拟经验贝叶斯元先验，新类 K=3 个「双物理通道一致」事件即闭式收缩至局部估计；K=0 时精确退化为上轮常数（零等价锚），后验方差恒 ≤ min(σ²/K, τ²_meta)，**校准从「离线大样本网格」升级为「元先验 + 小样本闭式收缩」**。 |
| 融合输出无置信度（Def 35 只有凸组合点估计） | 安全决策读数无误差界 | 「安全性」：**SGL 安全门仲裁器**——p_safe = clip(p̂ − z_α·σ̂, 0, 1) 置信下界（覆盖率 ≥ 95%），降权单调性（乐观通道塌缩只会压低安全读数），物理分歧闩锁 + 生存保守吸收态；**安全输出从「读数」升级为「带覆盖保证的下界」**。 |
| TOC 配额与本地证据分流（上轮已减 40%） | R-T44/R-T47 延续 | 「状态估计」+「安全性」：力矩+触觉+深度三通道本地互证后，ext 仅在「共识分歧 ∨ 可用物理通道 < 2 ∨ 闩锁激活」时调用，配额再降 ≥ 30%，外部预言机进一步边缘化。 |

一句话：UniBot-V11-MSC 以「状态估计」把验证层重写为多传感器互证可信度滤波、「小样本学习」让互证与校准在新类上 K=3 事件内冷启动、「安全性」把安全读数升级为置信下界并加闩锁与生存吸收态，同步兑现上轮「多传感器互证贝叶斯融合仲裁」承诺，把最大风险从「虚假几何自信」迁移为「触觉-力矩同链路相关慢漂移导致的互证三角塌缩」。

## 1. 赛事核实增量 v16（2026-12-26，继承 F1–F57）

| # | 本轮新增事实 | 与本轮的关联 |
|---|---|---|
| F58 | **力矩流暴露**：评测环境提供关节力矩流 τ ∈ R^7 @100Hz（延迟 ≤ 10ms，与关节环同源）与末端六维力/力矩 F/T @100Hz；提升动作期间关节力矩含可辨识负载签名 Δτ ≈ J^T(q)·m·g | MSCI 第三通道证据源；与光学/接触失效机制物理独立 |
| F59 | **标定回放扩展**：F57 回放库追加「空载基线」与「已知质量标准件（m ∈ {0.1, 0.3, 0.5, 1.0} kg）」正负样本，供离线标定 σ_j、θ_τ、摩擦基线与类间方差 | FSC 元先验拟合通道；力矩通道校准 |
| F60 | **自校准预算**：每回合允许 ≤ 3 次「自校准动作」（空载提升 / 标准件提升），不计入任务步数（按 0.1 权重计分） | FSC 在线小样本预算；空手锚点执行契约 |

## 2. 痛点继承与新瓶颈

| 瓶颈 | 继承自 | 本轮刻画 |
|---|---|---|
| B18–B33 | R-T38–R-T56 | 全部继承；B29（协同失效）、B30（深度长尾失效）由互证滤波进一步缓解。 |
| **B34 触觉单点依赖**（新） | — | 上轮验证兜底链的最后一环是触觉确认门，触觉漂移（温漂、粘滑、零偏）即失去最后防线；「双保险」实为「单点 + 配额」。 |
| **B35 校准样本稀缺**（新） | — | θ_geo/w1/w2/F_min/F_max 仅在 F57 已标定任务类上有效；新物体类/新场景无标定数据，上轮方案只能沿用旧常数（隐性分布外）。 |
| **B36 慢漂移伪证**（新） | — | 关节摩擦温漂、传感器零漂产生与负载签名同向的缓慢偏置，逐事件阈值检验天然不敏感——恰好是状态估计中 FDI 处理的经典问题。 |

## 3. 灵感词交叉分析（直觉 → 形式化雏形）

### 灵感 1「状态估计」→ MSCI 多传感器互证可信度滤波器（验证层的状态空间重写）

**直觉**：上轮验证是「每事件独立的一次性裁决」——verify_geo、verify_ext、触觉各算各的，冲突才仲裁。但验证的本质是**对隐变量 p*(任务真实成败) 的带噪观测序列**：每个通道是一个有偏、漂移、间歇可用的传感器。这正是状态估计/FDI（故障检测与隔离）的标准问题——留一共识残差（新息）做 χ² 检验、一致性 EWMA 做可信度、三态状态机做降权。力矩是天然的第三通道：被抓物体质量直接写进关节力矩（Δτ ≈ J^T·m·g），其失效机制（摩擦/温漂/动力学）与深度（光学）和触觉（接触）完全独立——互证三角形的第三条边不是又加一个传感器，而是加一个**不同物理机制的证词**。

**形式化雏形**：

```
ŝ_j = clip(s_j − b̂_j, 0, 1)                    # 偏置校正（b̂ 仅 trusted 态追踪，防污染）
z_j = (ŝ_j − p̂_{−j}) / σ_j                     # 留一共识新息（FDI 检验统计量）
c_j = clip(1 − EWMA(|z_j|)/τ_z, 0.05, 1)       # 一致性 → 可信度
状态机：z_j² > 3.84 连续 3 次 → suspect(c_j×0.5)；再连续 5 次 → demoted(c_j=0.05 + 闩锁登记)
融合：W_j ∝ w_j^prior · c_j（单纯形归一），p̂ = Σ W_j ŝ_j
```

**复杂度**：O(|J|²)=16 次比较/事件，事件率 ≤ 1Hz，可忽略；力矩签名在技能环 100Hz 滑窗聚合，不进 1kHz 环（延迟纪律保持）。

### 灵感 2「小样本学习」→ FSC 层级收缩校准器（互证与验证参数的冷启动）

**直觉**：上轮所有验证阈值（θ_geo、w1/w2、力廓形 [F_min,F_max]）都靠 F57 离线大样本网格标定，**新物体类一出现就全部失效**——这是「验证可信」的隐藏前提，也是 B24「闭门造车」在参数层面的残留。小样本学习给出最小充分解：不需要 meta-learning 框架，**层级贝叶斯收缩**就够了——用 F59 的已知质量件 + F57 全类回放拟一个元先验（类间均值/方差），新类每积累一个「触觉与力矩双通道一致」的事件（伪标签门控，防污染），就闭式地向局部估计收缩一步。K=0 时精确等于上轮常数（零等价），K→∞ 时纯局部——两头都有保底。空手锚点（F60 预算内每 10 事件一次无负载提升）给力矩通道提供免费基线重置，等效于「每回合一次零样本校准」。

**形式化雏形**：

```
η_meta, τ²_meta ← 经验贝叶斯(F57 全类 + F59 质量件)          # 离线，矩估计类间方差
K_c = #{事件: tac 与 trq 一致(伪标签门)}                     # 在线计数
η̂_c = λ·η_meta + (1−λ)·η̂_local,  λ = (σ²/K)/(σ²/K + τ²_meta)
V_c = 1/(K/σ² + 1/τ²_meta) ≤ min(σ²/K, τ²_meta)             # 后验方差双端有界
```

**复杂度**：O(|η|)=10 个标量的闭式更新/事件；元先验离线一次拟合（0.2 GPU·天）。

### 灵感 3「安全性」→ SGL 安全门仲裁器（从点估计到带保证的保守下界）

**直觉**：上轮 verify_fused 是凸组合点估计，规划器拿它做安全决策时**不知道自己有多不确定**——这正是「虚假几何自信」的形式根源：读数高 ≠ 真值高。安全性视角要求验证输出自带误差界：p̂ 之上叠加融合方差 σ̂² = Σ W_j²σ_j²，输出置信下界 p_safe = p̂ − z_α·σ̂——通道越少、可信度越低、σ̂ 越大，p_safe 自动越保守（无需手写降级规则）。再补两道闩：**物理分歧闩锁**（几何说成功而负载签名沉默 → 深度通道进 suspect，正是上轮最大风险场景的自动拦截）与**生存保守吸收态**（≥2 物理通道 demoted → p_safe←ε、ξ←1，继承 scene-OOD 生存路径）。降权单调性保证安全方向的 fail-safe：可信度塌缩只能压低（而非抬高）乐观通道的话语权。

**形式化雏形**：

```
σ̂² = Σ_j W_j²·σ_j²；  p_safe = clip(p̂ − 1.64·σ̂, 0, 1)        # 覆盖率 ≥ 95%
闩锁：ŝ_geo ≥ 0.6 ∧ s_trq ≤ 0.3 ∧ (s_tac ⊥ ∨ ≤ 0.3) 连续 2 事件 → depth_suspect G=5 事件
吸收态：geo/tac/trq 中 ≥2 demoted → p_safe ← ε, ξ ← 1（生存模式，继承 scene 路径）
口径分离：LOCAL_REPLAN/生存判定读 p_safe；E_score 上报读 p̂（计分口径不回退）
```

**复杂度**：O(1)；无新计算瓶颈。

## 4. 统一命题（SC2M-16 / TEMPO-CUE-v10 / UniBot-V11-MSC）

$$\boxed{\text{SCB-Sparse-Material 一个模型} \xrightarrow{\ \text{AFW+SRA 一种监督}\ } \text{三头+JIC+观测器角色} \xrightarrow{\ \text{GOPS+MMP 原语 + TAM + VE + IL + TOC + VEX-T + UX + BAM(投影RLS) + 归因式OOD + 流质量门 + DGM + VFA + GVM(力矩通道) + MSCI 互证滤波 + FSC 收缩校准 + SGL 安全门仲裁}\ } \text{多传感器互证·小样本校准·置信下界安全验证·三环闭环}}$$

七句话：**验证层**从「静态阈值融合」重写为「状态估计」——隐变量 p* 的多通道带噪观测，留一新息 χ² 检验 + FDI 三态状态机 + 慢漂移偏置追踪；**证据层**新增力矩负载签名第三通道（物理机制独立于光学与接触），触觉从终裁者降格为三通道之一，单通道漂移不破坏检出界；**校准层**新增 FSC 层级收缩——元先验 + K=3 事件闭式冷启动，K=0 精确退化为上轮常数（零等价锚），后验方差双端有界；**安全层**新增 SGL——p_safe 置信下界（覆盖率 ≥95%）、物理分歧闩锁、生存保守吸收态、计分与安全口径分离；**感知/规划/执行/能量/流/OOD 各层**（DGM/VFA/GVM/BAM/归因 OOD/流质量门）全部继承，仅输入扩项 hash 增量；**TOC 配额**因三通道本地互证再降 ≥30%，外部预言机进一步边缘化；**交付**UniBot-V11-MSC 版本化，全部增量离线/事件级，推理期零额外梯度，1kHz 关节环零改动。

## 5. 组件设计（继承映射 + 本轮增量）

| 组件 | 动机 | 一句话设计 | 资源（增量） |
|---|---|---|---|
| P-36 MSCI 互证可信度滤波器 | B34、B36、F58 | 留一共识新息 χ² + 一致性可信度 + FDI 三态状态机 + 偏置追踪；四通道 {geo,ext,tac,trq} 单纯形融合 | 0.4 人周 + 0.2 GPU·天（元标定） |
| P-37 FSC 层级收缩校准器 | B35、F59、F60 | F57+F59 经验贝叶斯元先验；伪标签门控（tac×trq 一致）计数 K；闭式精度加权收缩；空手锚点重置力矩基线 | 0.3 人周 + 0.2 GPU·天 |
| P-38 SGL 安全门仲裁器 | 上轮风险形式根源 | p_safe LCB + 物理分歧闩锁 + 生存保守吸收态 + 计分/安全口径分离 | 0.2 人周 + 0 GPU |
| P-35' GVM 力矩通道升级 | F58、B36 | Δτ 负载签名评分 s_trq（F59 标定 θ_τ/σ̂_τ）+ 空手锚点基线 b̂_τ；触觉仲裁器转正为独立通道 s_tac | 0.2 人周 + 0 GPU |
| P-25~P-35 继承 | — | TAM/VE/IL/TOC/MMP/DGM/VFA/BAM/归因 OOD/流质量门全部服役，参数仅 hash 增量；TOC 配额再降 | 0 |

**零等价回退链**（在 SC2M-15 链上追加）：MSCI 失效（状态机震荡/新息饱和）→ c_j←1、m_j←1、b̂←0 ⇒ **逐位退化为 SC2M-15 Def 35 融合**（命题 10）；FSC 失效（伪标签一致率 < 60%）→ 冻结 η = η_meta = SC2M-15 常数；SGL 异常（σ̂ 发散）→ 退回点估计 p̂ + ξ 手动加保守 0.05；力矩通道 demoted → 双通道互证（geo×tac）+ TOC 权重上调；全部失效 → 退回 UniBot-V10-DGV 等价行为。

## 6. 风险表（继承 + 升级）

| 编号 | 继承 | 风险 | 缓解 | 回退 |
|---|---|---|---|---|
| R-T1–R-T56 | 同 SC2M-15 | 同前 | 继承 | 继承 |
| R-T57 | 新 | **力矩伪签名**：摩擦温漂/粘滑产生类负载签名，s_trq 假阳 | 空手锚点（每 10 事件重置 b̂_τ）+ 电机温度补偿项 + suspect 状态机 + F59 负样本标定 | demote trq，双通道互证 |
| R-T58 | 新 | **触觉-力矩同链路相关失效**：减速器/法兰振动同时污染两通道，检出界 q^W 失效 | 双通道同向漂移检测 → 锚点频率自适应 N:10→5 + TOC 强制兜底 + 生存吸收态 | 生存保守（p_safe←ε, ξ←1） |
| R-T59 | 新 | **元先验偏置**：新类远离元分布，收缩引入系统偏差 λ·b_meta | 伪标签门控收紧 σ² + K 增长自动退出收缩 + PEER 监控「K 后残差」 | 冻结 η_meta（不比上轮差） |
| R-T60 | 新 | **LCB 过保守**：α=5% 在高噪声通道下压低 p_safe，任务保守化 | 计分/安全口径分离 + z_α 按经验覆盖率在线校准 + 保守触发率 ≤10% 门（C40） | 点估计 + ξ 手动加保守 |

## 7. PEER Ledger 扩展（C1–C36 继承 + C37–C42 新增）

| ID | 陈述 | 主检验 MDE | 复现通道（票 2） | 对抗子集（票 3） | 判定门 | 状态 | rebuttal 回退 |
|---|---|---|---|---|---|---|---|
| C37 | **互证检出**：深度系统性偏差注入（透明物体+光照不变）下，MSCF ≤3 事件内置 geo 为 suspect 并触发闩锁/TOC 兜底；期间 p_safe 覆盖真值率 ≥95% | E67 | 互证子集 | 深度偏差注入 ×2 + 闩锁绕过尝试 | 检出 ≤3 事件 ∧ 覆盖率 ≥95% | pending | 退回 Def 35 点估计 |
| C38 | **力矩通道有效**：F59 已知质量件上 s_trq 与真值相关 r ≥0.9，空载假阳 ≤2%，TOC 调用再 ↓ ≥30% | E68 | 力矩标定子集 | 负载边界件 + 温漂梯度 | r ≥0.9 ∧ 假阳 ≤2% ∧ ↓30% | pending | demote trq |
| C39 | **小样本校准**：新类 K=3 一致事件后校准 MSE ≤ 纯元先验 ×0.5 ∧ ≤ 纯局部 ×0.8；校准期成功率 ≥ 元先验基线 | E69 | 新类子集 | 远分布新类 ×2 | 双侧 MSE 门 ∧ 成功率不降 | pending | 冻结 η_meta |
| C40 | **零等价与保守性**：MSCI 关闭时与 SC2M-15 逐位一致；LCB 开启时保守动作 ≤10% 且安全事件不升 | E70 | 回归子集 | 高噪声通道 ×2 | 回归断言通过 ∧ ≤10% | pending | 点估计+ξ 加保守 |
| C41 | **慢漂移抵抗**：20min 摩擦温漂（+40% 线性爬升）下锚点补偿后力矩偏差 ≤5%，b̂_τ 追踪滞后 ≤2min | E71 | 温漂子集 | 温漂+粘滑叠加 | 偏差 ≤5% ∧ 滞后 ≤2min | pending | 提升锚点频率 |
| C42 | **全链路总分 +≥8% vs UniBot-V10-DGV**（长尾+传感器扰动子集加权），30min 长任务两场 | E72 | 全链路子集 | 长尾+深度失效+温漂+OOD+长任务五重扰动 | 总分 +≥8% ∧ C37–C41 通过 | pending | 退回 UniBot-V10-DGV |

## 8. 伪代码摘要（简版，完整版见产物区）

```python
def task_loop_v11():                                  # v10 全部继承，仅三处增量
    ...                                               # DGM/VFA/GVM/BAM/归因OOD 不变
    msci_state = msci_read()                          # NEW①：可信度/状态机/偏置（事件驱动更新，此处只读）
    eta_c = fsc_get_or_adapt(task_class)              # NEW②：K 事件收缩校准（闭式）
    Pi, budget = planner_task_distilled(..., p_safe_cap=msci_state.p_safe, eta=eta_c)
    for op in Pi:
        ...                                           # VFA chunk + CBF-QP 终审不变
    if episode_step % 10 == 0 and anchor_budget > 0:
        empty_hand_anchor()                           # NEW③：空手锚点（F60 预算内）

def verification_event_v11(op):                       # 技能环事件触发（≤1Hz）
    s["geo"] = p_succ(depth_differencing(D_pre, D_post, T_odom)) if grasp_ready() else None
    s["tac"] = tactile_score(F_profile)               # 上轮仲裁器转正为通道
    s["trq"] = trq_signature(tau_window, b_hat_tau, eta_c)     # NEW：负载签名
    s["ext"] = toc_verify() if (disagree or n_avail<2 or latched) else None   # 配额再降
    for j in s: innovation_test_and_state_machine(j)  # Def 37：z_j²/χ²、suspect/demoted
    p_hat, p_safe = fuse_with_credibility(s, msci.c)  # Def 41：单纯形 + LCB
    if physics_disagreement(s): latch_depth(G=5)      # Def 40：几何高分而物理沉默
    return p_hat, p_safe
```

## 9. 复杂度总结（简版）

事件级增量 ≤0.15ms/事件（事件率 ≤1Hz）；任务环 +0.3ms；力矩签名聚合在技能环 100Hz（0.01ms/样本）；**1kHz 关节环零改动**；空间 +0.2MB。明细见产物区第 5 节。

## 10. 结论

**结论**：本轮以「状态估计」把验证层重写为多传感器互证可信度滤波（力矩第三通道 + 留一新息 FDI + 偏置追踪）、「小样本学习」以层级收缩实现互证与校准的 K=3 事件冷启动（K=0 零等价于上轮常数）、「安全性」把安全读数升级为置信下界并加物理分歧闩锁与生存吸收态，兑现上轮「多传感器互证贝叶斯融合仲裁」承诺；最大风险迁移为触觉-力矩同链路相关慢漂移导致的互证三角塌缩，下一轮可聚焦「执行器链路级故障模型与分布式一致性自检」深化。

**本轮最大风险一句话**：力矩与触觉通道共享同一执行器链路（减速器/末端法兰），摩擦温漂或机械振动可作为「假负载签名 + 假力廓形」同时欺骗两个物理通道，使互证三角塌缩为「两弱证一强伪」，MSCF 的检出界 q^W（依赖通道间独立性假设 A4/A5）失效；唯一兜底是空手锚点频率自适应 + TOC 强制兜底 + 生存吸收态，但这依赖「双通道同向漂移可被检测」这一尚未被对抗性验证的前提。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V2-RL1 产物：SC2M-16（TEMPO-CUE-v10 / UniBot-V11-MSC）完整算法设计

## 1. 算法名称
**TEMPO-CUE-v10**：Task-conditioned Multi-fidelity Evaluation with **T**ool **O**racle, **M**obile **M**anipulation & **B**attery **A**ware plus **O**OD **D**etection & **F**low **M**atching, **D**epth **G**rounding, **V**LA **A**ction Flow & **G**rasp **V**erification, **M**ulti-Sensor **C**redibility Inference, **F**ew-Shot Shrinkage Calibration & **S**afety-Gated Arbitration；发布名 **UniBot-V11-MSC**（统一单模型系统第十一个版本化交付-多传感器互证版）。

继承 SC2M-15（TEMPO-CUE-v9 / UniBot-V10-DGV）全部资产：DGM/VFA/GVM、BAM 投影 RLS、归因式 OOD、流质量门、四源单纯形融合（Def 31–36）全部服役；新增 **MSCI 互证可信度滤波器、FSC 小样本收缩校准器、SGL 安全门仲裁器** 三个模块与 **GVM 力矩通道升级**（P-35'）。全部增量为离线拟合或事件级统计，推理期零额外梯度，1kHz 关节环零改动。

## 2. 符号定义（新增，继承符号同 SC2M-15 Def 31–36）

| 符号 | 含义 | 维度/域 |
|---|---|---|
| J = {geo, ext, tac, trq} | 互证通道集：深度差分 / TOC 预言机 / 触觉力廓形 / 力矩负载签名 | — |
| s_j(t) ∈ [0,1] ∪ {⊥} | 通道 j 在验证事件 t 的评分；⊥ = 不可用 | — |
| b̂_j | 通道 j 慢漂移偏置估计（EWMA，λ_b=0.02，仅 trusted 态追踪） | R |
| ŝ_j = clip(s_j − b̂_j, 0, 1) | 偏置校正评分 | [0,1] |
| p̂_{−j} | 留一共识（可信度加权、剔除通道 j，|可用|≥2 才计算） | [0,1] |
| z_j = (ŝ_j − p̂_{−j})/σ_j | 标准化新息（FDI 检验统计量） | R |
| a_j = EWMA_{0.3}(\|z_j\|) | 通道一致性统计 | R≥0 |
| c_j = clip(1 − a_j/τ_z, 0.05, 1) | 可信度，τ_z = 2 | [0.05,1] |
| m_j ∈ {1, 0.5, 0.05} | 状态机乘子（trusted/suspect/demoted） | — |
| W_j ∝ w_j^prior · c_j | 事件级融合权重（单纯形归一；w^prior 继承 Def 35） | — |
| σ_j | 通道噪声尺度（FSC 元标定，伪标签噪声已膨胀入内） | R>0 |
| Δτ_corr | 力矩负载签名 = 提升窗均值力矩残差 − 空手锚点基线 b̂_τ | R |
| s_trq = σ(w_τ(Δτ_corr − θ_τ)/σ̂_τ) | 力矩通道评分（F59 标定 θ_τ/σ̂_τ/w_τ） | [0,1] |
| η = (θ_geo, w1, w2, θ_τ, w_τ, F_min, F_max, σ_geo, σ_ext, σ_tac) | 校准参数向量（按任务类 c 索引） | R^10 |
| η_meta, τ²_meta | F57+F59 经验贝叶斯元先验（类间均值/方差，矩估计） | — |
| λ_sh = (σ²/K_c)/(σ²/K_c + τ²_meta) | 收缩系数（K_c = 伪标签一致事件数） | [0,1] |
| V_c = 1/(K_c/σ² + 1/τ²_meta) | 收缩后验方差 | R>0 |
| σ̂² = Σ_j W_j²·σ_j² | 融合方差（独立假设下加权均值方差） | R≥0 |
| p̂, p_safe = clip(p̂ − 1.64·σ̂, 0, 1) | 融合点估计 / 保守下界（α=5%，z_α 在线校准） | [0,1] |
| G | 物理分歧闩锁时长（事件数，G=5） | — |
| N | 空手锚点间隔（默认 10 事件，R-T58 时自适应 → 5） | — |

## 3. 形式化定义

### 定义 37（MSCI 多传感器互证可信度滤波器）
```
通道集 J = {geo, ext, tac, trq}；验证事件 t = 一次可验证原子动作完成时刻
输入：s_j(t) ∈ [0,1] ∪ {⊥}（geo=Def 34 深度差分，ext=TOC，tac=触觉力廓形评分（上轮仲裁器转正），trq=Def 38）
偏置校正：ŝ_j(t) = clip(s_j(t) − b̂_j, 0, 1)，b̂_j 仅 trusted 态追踪：b̂_j ← b̂_j + 0.02·r_j(t)
留一共识：p̂_{−j}(t) = Σ_{k≠j, s_k≠⊥} W_k ŝ_k / Σ_{k≠j, s_k≠⊥} W_k（|可用|≥2 才计算，否则跳过检验）
标准化新息：z_j = (ŝ_j − p̂_{−j})/σ_j
一致性可信度：a_j ← 0.3·|z_j| + 0.7·a_j；c_j = clip(1 − a_j/τ_z, 0.05, 1)，τ_z = 2
FDI 三态状态机（χ²_{1,0.05} = 3.84）：
  trusted → suspect：z_j² > 3.84 连续 W₁=3 个事件
  suspect → demoted：z_j² > 3.84 再连续 W₂=5 个事件 → c_j ← 0.05，PEER 告警，登记闩锁候选
  suspect → trusted：连续 U=5 个事件 |z_j| ≤ 1 → c_j ← min(1, c_j + 0.25)（渐进复活，防抖动）
  demoted → suspect：TOC 兜底或 2 次三通道一致确认后，重回 suspect 观察期
融合权重：W_j ∝ w_j^prior · c_j（w^prior 继承 Def 35：β_eff/γ_eff/δ_geo/触觉基权），单纯形归一
输出：p̂(t) = Σ_j W_j ŝ_j(t)，供 Def 41
```

### 定义 38（力矩负载签名通道与空手锚点——GVM 升级）
```
负载签名（提升窗口 T_w = 0.5s，技能环 100Hz 聚合，不进 1kHz 环）：
  Δτ(t) = (1/T_w)·Σ ‖τ_meas(k) − τ̂_fric(T_motor)‖，τ̂_fric 为库仑+粘滞摩擦模型（电机温度线性补偿）
  空手锚点：每回合开始 + 每 N=10 个验证事件，执行无负载提升，b̂_τ ← 0.5·b̂_τ + 0.5·Δτ_empty
  校正签名：Δτ_corr = Δτ − b̂_τ
  通道评分：s_trq = σ(w_τ·(Δτ_corr − θ_τ)/σ̂_τ)，θ_τ/σ̂_τ/w_τ 由 F59 已知质量件离线标定并入 FSC 元先验
触觉通道转正：s_tac = 触觉力廓形评分（上轮 Def 34 仲裁逻辑），[F_min,F_max] 由 FSC 按类收缩标定
物理依据：静提升时 Δτ ≈ J^T(q)·m·g，负载出现 ⇒ 签名阶跃；其失效机制（摩擦/温漂）与光学（深度）、
接触（触觉）独立，构成互证三角的第三条边（R-T57 显式承认摩擦温漂伪签名的残余风险）
```

### 定义 39（FSC 层级收缩校准器）
```
参数向量（按任务类 c 索引）：η = (θ_geo, w1, w2, θ_τ, w_τ, F_min, F_max, σ_geo, σ_ext, σ_tac)
离线（F57 全类回放 + F59 质量件）：经验贝叶斯拟合元先验 N(η_meta, diag(τ²_meta))（矩估计类间方差）；
  对已标定类强制 η_meta(c) = SC2M-15 常数（零等价锚）
在线（新类 c）：
  伪标签门：事件 e 计入 K_c ⟺ (s_tac 与 s_trq 均可用 ∧ |s_tac − s_trq| ≤ 0.2)（双物理通道一致才可信）
  交叉标定：被校准通道本身排除在自身伪标签共识之外——θ_geo 用 tac+trq 共识标定，
            θ_τ 用 tac+geo 共识标定，F 廓形用 trq+geo 共识标定（阻断自我确认循环）
  局部估计：η̂_local = 一致事件上的样本均值
  收缩：η̂_c = λ·η_meta + (1−λ)·η̂_local，λ = (σ²/K_c)/(σ²/K_c + τ²_meta)
  后验方差：V_c = 1/(K_c/σ² + 1/τ²_meta) ≤ min(σ²/K_c, τ²_meta)
锚点预算（F60）：每回合 ≤3 次自校准动作（空载 ×1 + 标准件 ×2），事件计入 K_c；K_c=0 时 η̂_c = η_meta
```

### 定义 40（SGL 安全门仲裁器）
```
LCB 输出：σ̂²(t) = Σ_j W_j²·σ_j²；p_safe(t) = clip(p̂(t) − 1.64·σ̂(t), 0, 1)（α=5%）
物理分歧闩锁（针对 R-T51 场景的自动拦截）：
  触发：ŝ_geo ≥ 0.6 ∧ s_trq ≤ 0.3 ∧ (s_tac = ⊥ ∨ s_tac ≤ 0.3) 连续 2 个事件
  效果：depth_suspect 闩锁 G=5 个事件：c_geo ← 0.5·c_geo；期间强制 TOC 兜底（w_ext ← 1.5·w_ext），
        或 2 次三通道一致确认后提前解锁
生存保守吸收态：geo/tac/trq 中 ≥2 通道 demoted → p_safe ← 0.05、ξ ← 1
  （继承 scene-OOD 生存路径：固定基座、禁工具调用、保守下界能量）
口径分离：LOCAL_REPLAN/生存/回退判定一律读 p_safe；E_score 与 PEER 上报读 p̂（计分口径不回退）
```

### 定义 41（验证融合 v2：可信度加权单纯形 + LCB 口径，含零等价）
```
verify_fused^v11 = p̂（Def 37 可信度加权单纯形，替代 Def 35 固定权重单纯形）
verify_safe^v11 = p_safe（规划器安全输入；Def 35 的 verify_fused 语义由 p̂ 承接）
β_verify_final = W_raw + W_ext（规划器输入口径不变；raw/ux 通道不参与互证状态机）
零等价命题：当 c_j ≡ 1 ∧ m_j ≡ 1（无 suspect/demoted）∧ b̂_j ≡ 0 ∧ 无闩锁 ∧ K_c=0（η = SC2M-15 常数）
  时，Def 41 的 W_j ∝ w_j^prior 归一后与 Def 35 权重逐点相同，融合与安全路径逐位等于 SC2M-15
  —— 回归测试 C40 的构造性基础；「MSCI 整体失效」的回退即「回到上轮」，不引入新故障模式。
```

## 4. 算法步骤（伪代码）

### 任务环（10Hz，v11 增量三处）
```python
def task_loop_v11():
    D, QM = read_depth_aligned()                                  # F55，继承
    phi_depth, H_map, normals, afford = dgm_forward(D)            # 继承 Def 31
    P_sub = voxel_subsample(D, res=0.02, n_max=300)
    ood_class = attribute_ood(d_rgb, d_depth)                     # 继承 Def 32
    xi, f_joint, force_cons, E_pct, bam_ood = bam_step_projected_rls()   # 继承 Def 36
    omega_flow = flow_quality_gate(recon_err)                     # 继承 P-32'
    tau_eff, eta_eff = terrain_and_check(phi_rgb, phi_tactile, d_depth)  # TAM 继承

    msci = msci_read()                                            # NEW①：只读可信度状态
    eta_c = fsc_get_or_adapt(task_class)                          # NEW②：K 事件收缩校准（闭式）
    delta_geo = gamma_geo_max * QM * msci.c_geo * msci.m_geo      # geo 先验权重乘可信度

    gq = [grasp_quality(g, normals, base_pose) for g in topK(afford, 5)] \
         if current_op.type == "grasp" and QM >= 0.6 else None
    is_sparse_prime = geometric_sparse(scene_ont, gq, phi_rgb) * zeta(tau_eff)
    beta_verify = (0.9*(1 - is_sparse_prime) + 0.1*is_sparse_prime) * eta_eff * xi

    Pi, budget = planner_task_distilled(lang_emb, scene_ont, M_adj, is_sparse_prime,
                                        beta_verify, xi, gamma_est, Q_obs_val, E_budget,
                                        p_safe_cap=msci.p_safe, eta=eta_c, ood_class, gq)  # NEW③：安全口径
    mobile_queue = []
    for op in Pi:
        op_m = mobile_primitive_plan_v10(op, H_map, P_sub, tau_eff, E_budget, ood_class)  # 继承
        if op_m.type in ("grasp", "insert", "place"):
            c = build_condition(lang_emb, scene_ont, phi_fused, op_emb(op), E_pct, ood_class)
            chunk = vfa_sample(v_theta, c, warm_start=prev_chunk_tail)                    # 继承 Def 33
            op_m.action_chunk = chunk if vfa_gate(chunk, gops_nominal(op),
                                                 omega_flow, QM, ood_class) else gops_nominal(op)
        mobile_queue.append(op_m)
    skill_queue.push(mobile_queue, budget)
    if episode_step % 10 == 0 and anchor_budget > 0:
        empty_hand_anchor()                                           # NEW：Def 38（F60 预算内）
```

### 技能环（100Hz，事件驱动验证管线）
```python
def verification_event_v11(op_mobile):
    s = {}
    if op_mobile.type == "grasp" and base_stationary(min_frames=2) and QM >= 0.6:
        s["geo"] = p_succ(depth_differencing(D_pre, D_post, T_odom))         # Def 34
    s["tac"] = tactile_score(F_profile, F_min, F_max, eta_c)                 # Def 38 触觉转正
    s["trq"] = trq_signature(tau_window_0p5s, b_hat_tau, eta_c)              # Def 38 负载签名
    trigger_ext = (msci.consensus_disagree() or n_avail_phys(msci) < 2
                   or msci.latched or is_sparse_prime > 0.5)
    s["ext"] = toc_verify(...) if trigger_ext else None                      # 配额再降 ≥30%

    for j in ("geo", "ext", "tac", "trq"):
        if s[j] is None: continue
        s_hat = clip(s[j] - msci.b[j], 0, 1)
        msci.innovation_test(j, s_hat)            # Def 37：z_j、χ² 检验、状态机转移、b̂ 追踪
    p_hat = simplex_fuse_credited(s, msci.c, msci.m, prior=(beta_eff, gamma_eff, delta_geo))
    p_safe = lcb(p_hat, msci.sigma_hat, z_alpha=1.64)                        # Def 40 LCB
    if physics_disagreement(s_hat_map): msci.latch_depth(G=5)                # Def 40 闩锁

    update_verify(op_mobile, p_hat * (1 - ux.uncertainty_bud))               # E_score 口径
    budget -= (op_mobile.limit - op_mobile.verify)
    if p_safe < op_mobile.safe * eta_eff * xi or msci.survival_mode:
        return LOCAL_REPLAN
    if chunk_dev_monitor() > tau_dev:
        return CHUNK_TRUNCATE_AND_FALLBACK                                   # 继承
    return DONE

def empty_hand_anchor():
    lift_no_payload(T_w=0.5)
    b_hat_tau = 0.5*b_hat_tau + 0.5*torque_residual()
    anchor_budget -= 1                                                       # F60：每回合 ≤3 次
```

### 关节环（1kHz，零改动）
力矩流 τ @100Hz 本就用于力控（继承），负载签名聚合发生在技能环事件窗口；深度/签名禁入 1kHz 环，三环延迟纪律不变。

## 5. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| MSCI 新息 + 状态机 | O(\|J\|²) ≈ 16 次比较，≤0.05ms/事件 | O(\|J\|) | 事件率 ≤1Hz |
| 力矩签名聚合 | 0.01ms/样本 @100Hz（技能环） | O(T_w) | 事件时评分 ≤0.05ms |
| FSC 收缩 | O(\|η\|)=10 标量闭式，≤0.02ms/事件 | O(\|η\|·\|类\|) | 元先验离线 0.2 GPU·天 |
| SGL LCB + 闩锁 | O(1) | O(1) | — |
| 空手锚点 | ≤3 动作/回合 | — | F60 预算，非计算成本 |
| 任务环增量 | +0.3ms ≪ 100ms 预算 | +0.2MB | 只读状态 |
| 技能环增量 | ≤0.2ms/事件（事件触发） | — | 100Hz 周期充裕 |
| **关节环** | **零改动（≤0.85ms p99 保持）** | — | 深度/力矩签名禁入，纪律保持 |

## 6. 正确性论证（命题级，含假设与论证边界）

**假设声明**：(A4) 通道噪声在给定隐变量 p* 条件下 sub-Gaussian 且偏置校正后无偏，跨通道条件独立；(A5) 验证事件间独立（不同抓取尝试的噪声不相关）；(A6) F57/F59 覆盖的任务类上，类间方差的矩估计一致（元先验可辨识）。

**命题 6（互证检出界）**：设事件 t 上 geo 被系统性污染（ŝ_geo ≥ 0.8 而真值 x_t = 0），tac/trq 无偏、每事件以概率 ≥ 1−δ（δ ≤ 0.2，F57/F59 标定）给出低分。单事件未检出概率 q = P(无独立通道与 geo 分歧) ≤ δ² + (1−p_avail_tac)·δ；以 p_avail_tac ≥ 0.8 计 q ≤ 0.08。由 (A5)，连续 W₁=3 个被污染事件内未进入 suspect 的概率 ≤ q³ ≤ 5.1×10⁻⁴。经验检验即 C37（对抗子集含闩锁绕过尝试）。**边界**：q^W 依赖 (A4)(A5)——摩擦温漂与同链路振动造成跨事件、跨通道相关时失效，即 R-T57/R-T58，由锚点重置与生存吸收态兜底。

**命题 7（降权单调性 / fail-safe 方向性）**：p̂ = (1−λ)·p̂_{−j} + λ·ŝ_j，λ = W_j。若通道 j 从 trusted 降为 suspect/demoted（λ' ≤ λ），则 Δp̂ = (λ'−λ)(ŝ_j − p̂_{−j})。故仅当 j 此前比其余通道共识更乐观（ŝ_j > p̂_{−j}）时 p̂ 下降——乐观通道失声只会压低安全读数；悲观通道失声使 p̂ 回升（撤销误杀）。σ̂ 变化有界（σ̂ ≤ max_j σ_j），p_safe 同向。证毕（一行代数）。此即「可信度塌缩方向上安全输出只降不升」的 fail-safe 性质。

**命题 8（LCB 覆盖）**：在 (A4) 下 p̂ 是 p* 的加权无偏估计，Var(p̂) = Σ W_j²σ_j² = σ̂²；由 sub-Gaussian 尾界，P(p̂ − p* ≥ z_α·σ̂) ≤ exp(−z_α²/2) = α（z_α = 1.64），故 P(p_safe ≤ p*) ≥ 95%。**边界**：慢漂移使 |b_j| > z_α·σ_j 时覆盖失效——此时不依赖覆盖性的机制接管（闩锁 → demoted → 生存吸收态，保守化与覆盖性解耦）。

**命题 9（收缩后验方差双端有界）**：高斯层级模型下（共轭一步），V_c = 1/(K_c/σ² + 1/τ²_meta) ≤ min(σ²/K_c, τ²_meta)；K_c=0 ⟹ λ=1（纯元先验 = SC2M-15 常数），K_c→∞ ⟹ λ→0（纯局部）。伪标签噪声以 σ²_inflated = σ² + σ²_pseudo 计入，交叉标定（被校准通道不参与自身伪标签共识）阻断自我确认循环。故任意 K 下校准误差方差不劣于「元先验」与「局部估计」中较优者的方差；偏差端由 R-T59 承认（远离元分布时 λ·b_meta 仍在）。证毕（共轭高斯闭式）。

**命题 10（零等价回退）**：由 Def 41 构造性陈述，c≡1 ∧ m≡1 ∧ b̂≡0 ∧ 无闩锁 ∧ K=0 时 Def 41 与 Def 35 逐点重合（权重、融合、口径全同）；全部失效回退即回到 UniBot-V10-DGV 等价行为。证毕（构造）。

**论证边界声明**：命题 7/9/10 为代数级/共轭级；命题 6/8 依赖 (A4)(A5)（独立性），其经验检验器为 C37/C40/C41，相关性失效场景即本轮最大风险。

## 7. 实验设计（MDE E67–E72 + 消融）

**消融组**（全部在 C42 全链路子集上运行）：
- A6 −MSCI（回 Def 35 固定权重点估计）：预期深度偏差注入下虚假高分漏检率回升至 SC2M-15 水平——验证互证价值；
- A7 −FSC（冻结 SC2M-15 常数）：预期新类校准期成功率下降、K 后残差不收敛——验证收缩校准价值；
- A8 −trq（三通道→双通道）：预期单事件漏检从 q ≤ 0.08 恶化（检出界从 q³ 量级退化）——验证第三物理通道价值；
- A9 LCB on/off：保守动作触发率 vs 安全事件数的权衡曲线（C40 直接对照）；
- A10 锚点频率 N ∈ {5, 10, 20}：慢漂移抵抗（C41）与校准预算消耗的权衡。

**主实验**：E72 全链路五重扰动（长尾物体 + 深度失效 + 温漂 + OOD + 长任务），总分 +≥8% vs UniBot-V10-DGV；30min 长任务两场（继承 C30/C35 口径，完成率 ≥ 90%、电量耗尽 ≤ 1 次）。

**校准实验**：F59 已知质量件网格标定 θ_τ/σ̂_τ/w_τ 与 σ_j（标定集与评测集按任务类分层切分防泄漏）；元先验拟合做留一类交叉验证（leave-one-class-out）验证 τ²_meta 可辨识性（A6 假设）。

## 8. 风险表与回退链

R-T1–R-T56 全部继承（缓解与回退同 SC2M-15）；新增 R-T57–R-T60 见想法区第 6 节。回退链增量（挂在 SC2M-15 链末级之前）：MSCI 失效 → 逐位退化 SC2M-15 融合（命题 10）；FSC 伪标签一致率 < 60% → 冻结 η_meta；SGL 异常（σ̂ 发散）→ 点估计 + ξ 手动加保守 0.05；力矩通道 demoted → 双通道互证（geo×tac）+ TOC 上调；任何末级失效 → 退回 UniBot-V10-DGV 等价行为。所有回退均为**零等价回退**（行为退化为上一版本本，不引入新故障模式）。

## 9. 本轮最大风险

**一句话**：力矩与触觉通道共享同一执行器链路（减速器/末端法兰），摩擦温漂或机械振动可作为「假负载签名 + 假力廓形」同时欺骗两个物理通道，使互证三角塌缩为「两弱证一强伪」，MSCF 的检出界 q^W（依赖通道间独立性假设 A4/A5）失效；唯一兜底是空手锚点频率自适应 + TOC 强制兜底 + 生存吸收态，但这依赖「双通道同向漂移可被检测」这一尚未被对抗性验证的前提。

## 10. 版本一致性

| 元件 | 版本 Hash | 变更 |
|---|---|---|
| 参数集 | UniBot-V10-DGV 基础 + MSCI/FSC/SGL 状态与元先验 hash + GVM 力矩通道 hash | 零增长（离线元先验 + 事件级统计量），推理期零梯度 |
| MSCI 互证可信度滤波器 | 新建 | F58 接入；留一新息 χ²；FDI 三态状态机；偏置追踪 |
| FSC 层级收缩校准器 | 新建 | F59 元先验拟合；F60 锚点预算；伪标签门控交叉标定 |
| SGL 安全门仲裁器 | 新建 | p_safe LCB；物理分歧闩锁；生存吸收态；计分/安全口径分离 |
| GVM 抓取验证模块 | 修订 | +力矩通道 s_trq；+空手锚点 b̂_τ；触觉仲裁器转正为通道 s_tac |
| 验证融合 | 修订 | Def 35 固定单纯形 → Def 41 可信度加权单纯形 + LCB（零等价回退内建） |
| TOC 工具调用预言机 | 继承 | 触发条件改写：共识分歧 ∨ 物理通道 < 2 ∨ 闩锁（配额再降 ≥30%） |
| TAM/VE/IL/MMP/DGM/VFA/BAM/归因 OOD/流质量门 | 继承 | 特征输入扩项（c_j/m_j/p_safe/η̂_c），hash 增量 |
| 全身 CBF-QP | 继承 | 零改动 |
| PEER Ledger | 扩展 | C37–C42 / E67–E72 |

---

**结论**：本轮以「状态估计」把验证层重写为多传感器互证可信度滤波（力矩第三通道物理独立于光学/接触，留一新息 FDI + 偏置追踪）、「小样本学习」以层级收缩实现互证与校准的 K=3 事件冷启动（K=0 精确零等价于上轮常数，后验方差双端有界）、「安全性」把安全读数升级为带覆盖保证的置信下界并加物理分歧闩锁与生存吸收态（降权单调 fail-safe），兑现上轮「多传感器互证贝叶斯融合仲裁」承诺；命题 6/8 依赖独立性假设，其失效场景已显式登记为本轮最大风险。

**本轮最大风险一句话**：力矩与触觉通道共享同一执行器链路（减速器/末端法兰），摩擦温漂或机械振动可作为「假负载签名 + 假力廓形」同时欺骗两个物理通道，使互证三角塌缩为「两弱证一强伪」，MSCF 的检出界 q^W（依赖通道间独立性假设 A4/A5）失效；唯一兜底是空手锚点频率自适应 + TOC 强制兜底 + 生存吸收态，但这依赖「双通道同向漂移可被检测」这一尚未被对抗性验证的前提。
<!-- ARTIFACT:END -->