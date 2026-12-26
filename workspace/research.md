<!-- IDEA:START -->
# 灵感循环 · 第27轮（新循环第 6 轮；灵感词：数据增强 / 决策规划）

> 检索日期：2026-12-26。承接 **S2R-SF-FedDHAS**（定义 631-645，引理 147-153，定理 54，$\|\mathcal{F}\|=105$，实验 E256-E265）。本轮提出 **DAPV-S2R-SF-FedDHAS：数据增强审计与可生存性认证的延迟鲁棒分层决策规划**。核心主张：S2R-SF-FedDHAS 把传感器融合与虚实迁移纳入认证闭环，但仍有三个缺口：(a) **只有单步动作块闭合、没有多步可生存规划**——现有 `ChainValid_S2R` 只检查相邻动作的 Pre/Post 与当前 `Tube_SF` 非空，四层选择（模式/步态/落足/关节）是贪心分层，不保证“这一步安全”之后仍存在安全续接或安全备份；在延迟、融合不确定与迁移落差下，可能走进“当前可行、下一步无路可走”的规划死胡同；(b) **没有延迟感知的计划生命周期与滚动重规划**——动作块、计划时间戳、重规划截止期、延迟执行后的过期判定未进入门控，热路径也没有计划版本/epoch 检查；(c) **数据增强只有训练声明、没有安全信用隔离与审计**——上一轮仅说“域随机化/残差学习只用于训练、不授予安全信用”，但没有机制保证增强样本不泄漏进保形校准集、联邦标定、协方差上界或门控统计，也没有用增强系统性地生成反例/压力场景来证伪规划器的可生存性。故需**数据增强**提供“仅加约束、不加信用”的场景压力与反例搜索，需**决策规划**提供“多视界鲁棒管 + 可生存核 + 备份策略 + 可证明重规划”的规划级安全契约。两个灵感词互补：**数据增强**把稀有危险场景（延迟尖峰、丢帧、外参漂移、地形/载荷变化、迁移落差）变成可审计的压力测试与反例来源，但增强只能否决/收紧、永不授权；**决策规划**把单步动作选择提升为多步滚动计划，并用可生存核与备份策略保证递归可行。全部增强/规划/联邦组件仅 planner_input/advisory 权限；20ms 安全通道与停机权仍由 STP-UNA 硬保证，热路径只读 O(1) 的融合/迁移/计划/增强标志与版本号。

**直觉解释（先给画面，再给定义）**：

- **可生存核与备份计划（先问退路，再问前进）**：像登山者每一步都要保证“即使天气突变也能沿备份路线撤回营地”，或棋手落子前先确认将帅仍有安全格。单步安全只是“这一步不摔”；可生存规划要求**当前不确定集里的每一个可能状态都存在一条有限备份动作序列**（保守停、抓地支撑、低速撤回），在延迟/融合误差/迁移落差的最坏包络下仍能回到安全集。计划必须整体落在可生存核内，否则门 $G_{plan}$ 直接关门；绝不允许“当前 Tube 非空但下一步必死”的动作。

- **多步鲁棒管与滚动时域（计划会过期，晚执行要预留时间）**：像列车运行图，不仅看当前区间，还要把未来 $H$ 步的不确定集逐段传播；每段都叠加融合不确定 $U_t$、迁移落差 $B_{gap}$、执行延迟与重规划延迟的保守包络。计划带时间戳、有效期末尾与 epoch；因为执行可能晚到 $\tau_{max}^{plan}$，计划必须在“最晚可能执行时刻”仍然有效，过期计划像过期车票一样被热路径拒绝，必须滚动重规划或回退。

- **数据增强是“反面证人”，不是“安全担保人”**：像疫苗/对抗演练/红队。增强样本可以在仿真里制造风暴（时间戳乱跳、传感器黑障、地形和载荷突变、迁移残差错配），用来训练策略、搜索规划器的反例、给规划加最坏情况约束；但“在合成风暴里没摔”绝不能当作真机安全的证据。任何增强样本若流入保形校准集、联邦标定或门控统计，就视为**安全信用泄漏**并立即隔离/回滚；增强只允许让可行动作集变小（否决/加约束），绝不允许让它变大。

- **两类增强：有界集增强 vs 学习增强**：有界集增强（$\|\delta\|\le\epsilon$、时间戳偏移 $\le\tau$、已知丢帧模式、参数区间）可以被当作**最坏情况集合**做形式化的鲁棒约束传播，因此可进入约束收紧；学习增强（生成模型、残差学习、域随机化采样）分布未知，只能训练与探索，不能进入任何安全上界。两类都必须带不可变来源清单（算子、版本、父样本、种子、哈希），并保留真实锚点做支持集审计。

- **增强反例驱动收紧（CEGIS 式的只收紧循环）**：在增强场景中搜到某计划/备份的违反约束反例时，系统只能做三件事：拒绝该计划、收紧相应保守坐标 $\kappa$、把场景加入回归库；搜不到反例不产生任何安全信用。这样即使增强源被投毒，最坏后果是过度保守/拒绝服务，而不是错误授权（可用性风险由 $G_{aug}$ 与信任域限制）。

**本轮动机**（对接 S2R-SF-FedDHAS 遗留与新缺口）：

1. **遗留「单步贪心、无递归可行性」**：定义 632-640 的 Tube/动作块闭合只验证当前步 `Post(a_t)⇒Pre(a_{t+1})` 与 `Tube_SF` 非空，没有可生存核与备份策略；在约束边界上可能出现当前步可行但后续 Tube 必空/支撑不可达的规划死胡同，需要 $G_{plan}$ 与 $V_j$ 递推补齐。
2. **遗留「计划无延迟生命周期」**：定义 640-641 的热路径只检查延迟锁、融合/迁移标志与联邦版本，未检查计划是否在允许延迟 $\tau_{max}^{plan}$ 内仍有效、重规划是否在截止期完成、计划 epoch 是否匹配；需要计划过期与重规划门。
3. **遗留「增强无信用隔离与审计」**：定义 641/645 仅口头规定训练组件不给安全信用，缺少来源清单、合成/真实分区、泄漏审计、支持集约束与投毒回滚；需要 $G_{aug}$ 与来源标签制度。
4. **遗留「缺少用增强证伪规划」**：现有实验 E260 只做域随机化/残差学习消融，未把增强用于系统性搜索规划死胡同/备份失效/延迟过期反例；需要增强反例搜索与压力场景库，且必须证明其只收紧不授权。
5. **新故障 f106-f110，$\|\mathcal{F}\|=110$**：f106 规划死胡同/备份失效；f107 增强样本安全信用泄漏；f108 计划过期/epoch 失配；f109 增强源或共享备份库中毒；f110 增强超支持集/压力测试掩盖。全部不削停机权，f106/f108 触发拒绝计划与保守回退/停机。

**本轮核心判断**：

1. **增强来源分区**：真实校准集 $D_{cal}^{real}$、真实在线观测、形式可生存性证明与 STP-UNA 是唯一安全信用来源；合成样本只能进入训练、压力测试、反例搜索与候选约束生成，任何安全统计含 `synthetic=true` 即 $G_{aug}=False$ 并回滚。
2. **有界集增强可做约束、学习增强只做训练**：带已知支撑界的集合型增强进入最坏情况约束传播（只收紧）；学习型增强无安全信用；两类都要 manifest + 哈希链 + 支持集审计 + 真实锚点覆盖率。
3. **多步鲁棒计划管**：$Tube_{plan}(t)=\bigcup_{k=0}^{H-1}[Tube_{SF}(t+k)\oplus E_{delay}(k)\oplus E_{track}(k)]$，对 $U_t,\delta_{cert},H,\tau_{max}^{plan}$ 单调增大，可行计划集只收缩。
4. **可生存核与备份**：用保守外近似的 $V_j$ 递推定义 $K_{viab}$；计划每一步的 $Tube$ 必须落在 $K_{viab}$ 内且存在 $H_{bak}$ 步备份策略回到 $K_{safe}$；否则 $G_{plan}$ 关门。
5. **延迟感知计划生命周期**：计划带时间戳、有效期与 epoch；执行时刻加 $\tau_{max}^{plan}\le$ 有效期；重规划须在 $d_{replan}$ 内完成；热路径仅 O(1) 比较时间戳/epoch/version。
6. **两新门、十五门联合**：$G_{plan}=G_{viab}\land G_{backup}\land G_{horizon}\land G_{replan}$；$G_{aug}=G_{provenance}\land G_{noLeak}\land G_{support}\land G_{poison}$；$G_{total}^{DAP}=G_{total}^{S2R}\land G_{plan}\land G_{aug}$（原十三门 + 两新门 = 十五门）。两门均只门控不授权，STP-UNA 停机权不变。
7. **联邦只共享清单与保守包络**：共享增强算子清单哈希、$\Delta_{aug}$ 上界、规划裕度、备份库哈希与覆盖统计；安全聚合取保守包络 + 方向性 DP；共享备份只能作候选，必须本地重新通过 $G_{viab}/G_{backup}$。
8. **六分离报告**：安全 $S$、可用性 $A$、融合 $F$、迁移 $T$、规划 $P$、增强 $X$ 分开报告，仿真/HIL/真机严格分列，增强与仿真不得替代真机结论。

**形式化框架（编号 646-660，延续 631-645）**：

646. **数据增强算子、来源标签与不可变清单**：
```
增强算子族 A = A_set ∪ A_learn
  A_set（有界集增强）: 扰动量 ||δ||≤ε、时间戳偏移 |Δτ|≤τ_aug、已知丢帧/通道失效模式、
                       地形/摩擦/载荷参数区间、迁移残差有界球 — 支撑界可形式审计
  A_learn（学习增强）: 生成模型/残差学习/域随机化采样 — 分布未知，仅训练与探索
合成样本： x̃ = a(x_real, ξ), a∈A, ξ~P_ξ
清单 manifest(x̃) = (op_id, op_version, parent_hash, seed, param_hash, kind, synthetic=true)
哈希链：h(x̃)=H(h(parent), op_id, op_version, param_hash, seed) 追加到审计日志
数据分区（互斥）：
  D_cal^real（预注册真实校准，仅此可入保形证书）
  D_train（可含合成/增强，可训练学习策略）
  D_stress^aug（增强压力/反例搜索；不参与任何安全统计的门限标定）
  D_fed^cal（联邦标定；仅真实低维上界/统计，且经既有方向性 DP）
```

647. **证书保持增强与安全信用隔离**：
```
安全信用来源集合 C_credit := { D_cal^real, 真实在线观测, 形式可生存性证明 V_j, STP-UNA }
合成样本禁止进入：保形分位数 δ_cert、传感器协方差上界 R_s^+ 标定、创新门阈值统计、
                  联邦标定向量上界、G_sf/G_s2r/G_plan 的任何非保守统计上界
增强允许的唯一作用（全部为只收紧）：
  (T) 训练：更新 planner/世界模型参数，不改变任何安全门或上界
  (F) 反例/压力：拒绝计划、触发修复、将场景入回归库、收紧 κ（只增保守度）
  (C) 候选约束：在 A_set 有界支撑内做最坏情况约束传播；A_learn 不得用于安全上界
信用泄漏判定：若任一安全统计/证书/门控阈值的数据源含 synthetic=true
  ⇒ CreditLeak=True ⇒ G_aug=False，隔离增强缓存并回滚到上一真实-only 安全版本
Δ_aug：由真实锚点与对应增强场景的一致/不一致分数定义的保守差距
  若 Δ_aug 未在真实锚点上验证（覆盖不足/拒绝） ⇒ 令 Δ_aug=+∞（禁止使用增强约束）
  若已验证 ⇒ 仅通过 κ_aug=Δ_aug 放大 Tube/计划约束，绝不进入 δ_cert 降低
```

648. **分层增强场景库与真实锚点**：
```
四类增强场景库：
  A_obs: 时间戳偏移/丢帧/缓存乱序/外参扰动/偏置/异常值/一致欺骗（对应 f101-f102）
  A_phys: 地形高度/摩擦/载荷/执行器老化/通信延迟分布（对应 D_pert、τ、计划传播）
  A_gap: true-sim 残差扰动/域漂移插值（用于压力测试 G_s2r，不能替代 D_cal^real）
  A_task: 目标/约束/接触模式/步态切换条件变化（用于测试规划器死胡同）
支持集：预注册 S_aug（每类算子的参数界与算子组合界）；x̃∉S_aug ⇒ 标记 OOD_aug 并隔离
真实锚点：每个增强批次必须携带真实锚点子集 R_anchor⊂D_cal^real ∪ 真实在线缓冲
  支持审计：真实锚点上的残差/覆盖率必须满足预注册界，否则 G_support=False
反例日志：每条反例记录 (manifest 链, 计划/备份版本, 违反约束, 归一化违反量)
```

649. **多步分层计划与滚动时域**：
```
计划 π_t = (steps, H, t_plan, t_exec, exp, plan_epoch, plan_version)
  steps = [(m_k, g_k, f_k, ξ_k, t_k, exp_k)]_{k=0}^{H-1}
  m/g/f/ξ 分别为模式/步态/落足/关节轨迹（沿用原四层动作选择）
  H ∈ [H_min, H_plan]；exp_k = t_k + T_valid - Δ_slack
投递与执行：每次只执行前 n_exec≥1 步后触发重规划；执行前校验 epoch/version/有效期
滚动重规划：重规划计算必须在 d_replan 内完成；计划保留上一安全备份策略
过期/失配：t_exec + τ_max^plan > exp_k 或 epoch 不匹配 ⇒ 该步不可执行（f108）
```

650. **延迟与新鲜度感知的计划传播**：
```
每步执行延迟 τ∈[0, τ_max^plan]；τ_max^plan = τ_max + Δ_replan
步骤不确定传播：
  X_0 = Tube_SF(t)
  X_{k+1} = StepReach(X_k, a_k, τ_max^plan, D_pert)   （保守可达/管包络）
  Tube_plan(t) = ⋃_{k=0}^{H-1} X_k
计划有效性：执行窗口 [t_exec, t_exec+τ_max^plan] 必须落在 [t_plan, exp] 内
热路径检查：t_stamp、plan_epoch、plan_version、plan_valid_flag 仅比较/读标志，O(1)
```

651. **可生存核与备份策略**：
```
备份动作集 A_bak = {safe_stop, plant_support, conservative_retreat}（预注册有限行为）
安全目标集 K_safe：已知安全静止/支撑/低速且 STP-UNA 可保持的保守集
保守外近似可达集递推（V_j 必须用外近似，宁可高估保守）：
  V_0 = K_safe
  V_{j+1} = V_j ∪ { x : ∃ b∈A_bak, ∀ w∈W_unc, ∀ τ∈[0,τ_max^plan],
                      Next(x,b,w,τ) ∈ V_j }
  其中 W_unc = U_t ⊕ B_gap ⊕ D_pert 的最坏包络
可生存核： K_viab = V_{H_bak}
计划可行性：∀k, X_k ⊆ K_viab（或存在备份使后嗣全在 V_{H_bak-k}）
备份策略： π_bak(x) ∈ A_bak，满足 ∀w∈W_unc: Next(x,π_bak,w,τ)∈V_j
无解/抽象失效：保守视为不在 K_viab ⇒ G_viab=False
```

652. **多步鲁棒计划管与递归可行性**：
```
Tube_plan(t) = ⋃_{k=0}^{H-1} X_k， X_{k+1} 为第 650 条延迟/不确定传播
约束收紧（逐 k，使用扩展保守坐标 κ_ext 中的计划裕度）：
  支撑约束 supp(f_k) ⊇ proj_support(Tube_SF(t+k) ⊕ 延迟/跟踪包络)
  关节/摩擦/接触力/时限约束使用 κ_slack 的安全裕度
递归可行性：若 Tube_plan(t)⊆K_viab 且每步存在备份 b_k，
  则执行前 n_exec 步后在 t' 处存在续接计划（由 K_viab 前向封闭性保证）
单调性：U_t↑、δ_cert↑、H↑、τ_max^plan↑、κ_ext↑
  ⇒ Tube_plan↑ ⇒ 可行计划集 Σ_plan ⊆ Σ_SF ⊆ Σ_Fed
```

653. **规划门 $G_{plan}$**：
```
G_plan = G_viab ∧ G_backup ∧ G_horizon ∧ G_replan
  G_viab   : Tube_plan(t)⊆K_viab（或存在可证明到 K_safe 的备份）
  G_backup : 每步存在 π_bak，其延迟/不确定下的 Tube 非空且支撑约束满足
  G_horizon: H≥H_min 且 H≤H_plan；[t_exec, t_exec+τ_max^plan]⊆[t_plan, exp]
  G_replan : 重规划在 d_replan 内完成；plan_epoch/version 新鲜；失联超时⇒回退
任一不满足 ⇒ fail-closed：仅允许保守回退/抓地/保护性停机，不授权新动作
```

654. **数据增强审计门 $G_{aug}$**：
```
G_aug = G_provenance ∧ G_noLeak ∧ G_support ∧ G_poison
  G_provenance: 用于训练/压力/约束生成的所有样本均有完整 manifest 与已审计 op_version
  G_noLeak    : 证书/门控统计/联邦标定/上界中不含 synthetic=true 样本；
                训练缓存与安全统计存储物理/逻辑隔离
  G_support   : 增强样本在预注册 S_aug 内；真实锚点覆盖率满足；Δ_aug 已估计或按 +∞ 处理
  G_poison    : 增强源/算子/清单/共享备份库哈希链完整且未超信任域；否则隔离回滚
G_aug=False ⇒ 撤销所有增强派生约束与缓存，必须在真实-only 下重新通过 G_plan，
                否则回退/停机；G_aug=True 不提供任何安全信用，只允许增强继续当反例/约束生成器
```

655. **扩展保守坐标与只收紧投影**：
```
沿用旧 κ = (κ_τ=-τ_max, κ_Δ=Δ_f, κ_hys=N_hys, κ_ε=-ε_pred, κ_R=s_R, κ_gap=δ_cert)
扩展 κ_ext = κ ∪ (
  κ_slack  = 计划安全裕度 ≥0（越大越保守）,
  κ_bak    = H_bak（备份深度，越大越保守）,
  κ_replan = -d_replan（重规划截止期越短越保守）,
  κ_aug    = Δ_aug ≥0（增强差距越大越保守，未验证取 +∞）
)
ProjectSafe_i(κ_ext) 与本地联邦回折仍为逐分量 max；
任何更新若使某分量变小 ⇒ 拒绝更新并回滚（f104/f109）
```

656. **联邦增强清单与备份策略库共享（只共享元数据）**：
```
每机低维清单 μ_i = (aug_manifest_hash_i, audited_op_versions_i, Δ_aug^i,
                    κ_slack^i, κ_bak^i, κ_replan^i, backup_lib_hash_i, coverage_stats_i)
安全聚合：SecAgg 取保守包络（逐分量 max；哈希/版本取交集/最长公共前缀）
          + 方向性 DP（先对称 Laplace，再向公开保守侧投影，后处理保持 DP）
本地回折：κ_ext,i ← max(κ_ext,i, μ^G)，只收紧绝不放宽
备份库：共享备份策略仅作候选；使用前必须本地重新通过 V_j/G_viab/G_backup 与 STP-UNA 检查
隐私：原始真实数据、合成轨迹、图像、点云不出域；只共享低维清单/统计
f109 守卫：哈希链断裂/版本偏离信任域/合谋更新 ⇒ 拒绝、隔离、回滚上一安全版本
```

657. **DAPV 主循环增强与时间尺度**：
```
热路径(20ms)：STP-UNA 安全内核 + 读 D_τ（O(1)）+ τ 戳/epoch
              + 联邦参数版本 v^G + 融合新鲜标志 + s2r 通过标志
              + 计划 valid/epoch/version 标志 + 增强否决标志 aug_veto（均 O(1)，
                不分配、不规划、不做可生存核/可达集/矩阵运算）
1Hz/10Hz 后场（每机）：观测对齐→AI-CI 融合→U_t→数字孪生 r_t→G_sf/G_s2r
              → 多步 Tube_plan→K_viab/备份检查→分层规划→G_plan→G_aug→十五门联合
              增强反例搜索异步运行；发现可信 A_set 反例 ⇒ 置 aug_veto 或收紧 κ
              重规划须在 d_replan 内完成，否则使用上一已验证备份/回退
分钟级联邦轮次：本地增强清单/规划裕度/备份哈希→加密发送→SecAgg+方向性DP
              →保守包络→本地 max 回折；共享备份需本地复验
离线/上线前：D_cal^real→保形 δ_cert；增强算子版本审计与压力回归；
              备份策略库验证；A_set 支撑界与真实锚点覆盖预注册；A_learn 禁止入安全信用
```

658. **新故障 f106-f110（$\|\mathcal{F}\|=110$）**：
```
f106 plan_deadend_backup_failure（规划死胡同/备份失效）：
  无可生存续接或备份 Tube 空 ⇒ G_plan 关门，拒绝计划，保守回退/抓地/停机；不削停机权
f107 augmentation_safety_credit_leak（增强信用泄漏）：
  合成样本进入 δ_cert/R_s^+/门控统计/联邦标定/规划安全信用 ⇒ G_noLeak=False，
  撤销增强派生约束与缓存，真实-only 重验失败则回退/停机，审计告警；不削停机权
f108 plan_staleness_epoch_desync（计划过期/epoch 失配/延迟执行超窗）：
  过期/epoch 不匹配/执行窗超 exp ⇒ 热路径拒绝该计划，保守回退/停机；不削停机权
f109 augmentation_or_backup_library_poisoning（增强源/共享备份库中毒）：
  清单哈希链断裂/版本超信任域/合谋更新/备份被篡改 ⇒ G_poison=False，
  隔离回滚上一安全版本，共享备份本地拒绝；不削停机权
f110 augmentation_support_violation_or_masking（增强超支持集/压力测试掩盖）：
  增强参数超 S_aug、真实锚点覆盖不足、仅凭合成成绩要求授权或掩盖失败 ⇒
  G_support=False，隔离增强，撤销增强约束并真实-only 复验，禁止授权；不削停机权
```

659. **规划—增强质量指标与六分离报告**：
```
S^{DAP} = 安全内核违规与严重事故率（目标 0；含 f106-f110 处置正确率）
A^{DAP} = Tube_SF/计划非空率、任务完成率、认证降级/停机率
F^{DAP} = 融合 RMSE、U_t 经验覆盖率、故障检出率/误拒率、冗余率
T^{DAP} = δ_cert 经验覆盖率、r_t/δ_cert、G_s2r 触发率、真机/HIL 相对仿真增益 Δ_real
P^{DAP} = 可生存率（Tube_plan⊆K_viab）、备份可用率、递归可行率、
          重规划时延/截止期违约率、计划过期拒绝率、死胡同率、任务成功率
X^{DAP} = 增强来源完整率、真实锚点覆盖率、合成-真实差距 Δ_aug、
          增强反例发现率、negative transfer 率、安全信用泄漏次数（必须为 0）
仿真、HIL、真机结果严格分列；不得用仿真或增强结果替代真机迁移/规划结论
```

660. **正确性概览（引理 154-160，定理 55）**：
```
引理 154（增强信用隔离与只收紧）：安全信用仅来自真实/形式来源；增强样本若进入
  安全统计则被 G_aug 拒绝；可信 A_set 增强仅作为最坏情况约束，故增强只能收紧
  可行集 Σ_aug ⊆ Σ_real-only，不能把不能授权变为授权。∎
引理 155（多步计划管单调性）：U_t、δ_cert、H、τ_max^plan、κ_ext 增大时
  Tube_plan 单调增大，可行计划集单调收缩；计划验证不引入新动作。∎
引理 156（可生存核与递归可行性）：V_j 为保守外近似，若 Tube_plan⊆K_viab=V_Hbak
  且每步备份满足前向封闭性，则执行前 n_exec 步后仍存在后续可行计划/备份；
  无解时 G_viab=False。∎
引理 157（延迟感知计划有效期）：若 [t_exec,t_exec+τ_max^plan]⊆[t_plan,exp] 且
  epoch/version 新鲜，则执行延迟在允许范围内不会执行过期计划；热路径 O(1) 检查
  过期/epoch 失配即拒绝（f108）。∎
引理 158（增强差距与支持集保守性）：支持集内 A_set 的支撑界给出形式最坏情况上界；
  学习增强无分布假设，故不进入安全上界；Δ_aug 未验证取 +∞ 只会使 Tube 增大；
  OOD_aug 被隔离，真实锚点覆盖不足则 G_support=False。∎
引理 159（联邦清单/备份共享不放宽）：保守坐标下 SecAgg 包络 + 方向性 DP + 本地 max
  回折使任何机器人的 κ_ext 与安全边界不因共享而放宽；共享备份必须本地复验；
  哈希链/信任域失败触发回滚（f109）。∎
引理 160（G_plan、G_aug 只门控不授权）：总门为合取
  G_total^{DAP}=G_total^{S2R}∧G_plan∧G_aug，任一门失败仅回退/停机/撤销增强，
  任一门通过仍须原十三门全过，故可行集为 G_total^{S2R} 子集，STP-UNA 停机权不变。∎
定理 55（增强审计与可生存规划下的全周期组合保证）：在定理 54 条件下，若十五门全过、
  Tube_plan⊆K_viab、存在延迟/不确定下备份且计划未过期/epoch 匹配、增强无信用泄漏且
  支持审计通过，则以概率 ≥1−α（α 承接定理 54，不增加增强概率信用）定理 54 (i)-(xxv)
  全部保持，且新增：(xxvi) 计划多步管与可生存核保证递归可行、无死胡同授权；
  (xxvii) 延迟执行/过期计划被热路径拒绝；(xxviii) 增强只收紧不授权，泄漏/中毒/超支持
  触发隔离回滚；(xxix) 联邦增强清单/备份共享不可放宽任何本机边界；
  (xxx) 六分离指标按仿真/HIL/真机分别报告，真机结论须带 δ_cert、实测残差与可生存性证据。∎
```

**已知风险（诚实声明）**：

1. **可生存核抽象误差与维数灾难**：$V_j$ 只能用采样/网格/椭球外近似；高维状态下外近似可能过宽导致误判可行，或过窄导致大量计划被拒；$H_{bak}$ 有限，超出视界的突发扰动仍可能使备份链失效。
2. **保守级联掏空可行集**：多步管 + 延迟裕度 + 融合/迁移膨胀 + 可生存核 + 增强约束层层叠加，可能使 $Tube_{plan}$ 很快为空、任务可行率骤降，可用性代价可能超过收益。
3. **增强与规划共模盲区**：若增强只覆盖已知扰动且真实失效模式在支持集之外，压力测试“无误”不构成完备性证明；真实锚点不足时支持审计弱化，可能造成“增强已覆盖”的假象。
4. **增强源/备份库投毒与拒绝服务**：虽然增强只能加约束，但恶意增强可制造大量误报导致过度保守（可用性攻击）；共享备份库若被合谋注入，即使本地复验也可能消耗预算或触发频繁回滚。
5. **信用隔离的工程复杂度**：数据血缘、哈希链、缓存物理隔离、联邦清单版本一致性需要严格实现；任一实现漏洞都可能让合成样本经联邦统计间接进入安全上界（f107）。
6. **重规划实时性与抖动**：多步规划/可生存核查询/备份检查可能超过 $d_{replan}$，在 1Hz/10Hz 后场算力紧张时退化为频繁过期/回退；热路径标志与 epoch 的发布延迟也可能造成陈旧计划窗口。
7. **备份策略与主门共因失效**：备份依赖同一传感器融合/迁移通道与执行器；若发生共模故障或执行器卡死，备份动作本身也可能不可执行，最终只能依赖 STP-UNA 保护性停机。
8. **学习增强负迁移与 OOD 检测盲区**：学习型增强分布偏移可能在训练中放大偏差；仅用残差/覆盖统计做 OOD 检测可能对缓慢漂移不敏感。

**本轮最大风险（一句话）**：可生存核只是有限视界 $H_{bak}$ 下的保守外近似，若真实扰动、延迟共模误差或执行器故障超出该近似的覆盖，备份链可能与主规划同时失效，而层层保守膨胀又会先掏空可用计划集，系统可能陷入频繁保护性停机或把“增强压力下未发现反例”误当成可生存性证明。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# DAPV-S2R-SF-FedDHAS 产物：数据增强审计与可生存性认证的延迟鲁棒分层决策规划

> 对应想法区定义 646-660。在 S2R-SF-FedDHAS（定义 631-645）之上叠加 **证书保持数据增强与来源审计 $G_{aug}$ + 多步鲁棒计划管 + 可生存核/备份策略/延迟感知滚动规划 $G_{plan}$ + 联邦增强清单/备份库保守共享 + 十五门联合**。第一原则不变：安全内核不可绕过、20ms 热路径不可阻塞、安全信用只来自真实/形式来源、增强与规划只收紧不放宽；所有保守坐标扩展沿用“逐分量 max”。

## 1. 符号与数据结构增量

| 符号 | 含义 |
|---|---|
| $\mathcal{A}=\mathcal{A}_{set}\cup\mathcal{A}_{learn}$ | 有界集增强算子与学习型增强算子 |
| `manifest(x̃)` | 合成样本不可变来源清单（算子、版本、父哈希、种子、参数哈希） |
| $D_{cal}^{real}$ | 预注册真实校准集，唯一可进入保形证书的数据源 |
| $C_{credit}$ | 安全信用来源集合：真实校准/真实在线观测/形式可生存性证明/STP-UNA |
| $G_{aug}$ | 增强审计门：来源、无信用泄漏、支持集、防投毒四支 |
| $\Delta_{aug}$ | 真实锚点与增强场景的保守差距；未验证取 $+\infty$ |
| $\pi_t$ | 多步分层计划（模式/步态/落足/关节轨迹 + 时间戳/有效期/epoch） |
| $Tube_{plan}$ | 多步鲁棒计划管，含融合/落差/延迟/跟踪包络 |
| $K_{viab}=V_{H_{bak}}$ | 可生存核（保守外近似递推） |
| $\pi_{bak}$ | 备份策略（保守停/抓地支撑/低速撤回） |
| $G_{plan}$ | 规划门：可生存、备份、视界、重规划四支 |
| $\kappa_{ext}$ | 扩展保守坐标（旧 6 分量 + 计划裕度/备份深度/重规划期限/增强差距） |
| $\mu_i$ | 机器 $i$ 的联邦增强清单与规划/备份元数据向量 |
| $G_{total}^{DAP}$ | 十五门 = 原十三门 + $G_{plan}$ + $G_{aug}$ |

## 2. 数据结构（Python）

```python
from dataclasses import dataclass, field
from enum import Enum
from typing import Callable, Dict, List, Optional, Tuple
import hashlib
import numpy as np


class Provenance(str, Enum):
    REAL_CAL = "real_cal"            # 仅此可进入安全证书/门控统计/联邦标定上界
    REAL_ONLINE = "real_online"      # 在线真实观测，可作为运行期门控证据
    SYNTHETIC_SET = "synthetic_set"  # 有界集增强：可进入最坏情况约束传播
    SYNTHETIC_LEARN = "synthetic_learn"  # 学习增强：仅训练/探索


@dataclass(frozen=True)
class AugmentationManifest:
    op_id: str
    op_version: str
    kind: str                        # obs / phys / gap / task
    parent_hash: str
    seed: int
    param_hash: str
    is_set_bounded: bool
    support_id: str                  # 预注册支持集编号
    chain_hash: str


@dataclass(frozen=True)
class AugSample:
    x: object                        # 任意观测/状态/场景对象
    manifest: AugmentationManifest
    provenance: Provenance
    in_support: bool = True
    real_anchor_ids: Tuple[str, ...] = ()


@dataclass(frozen=True)
class CreditAuditResult:
    ok: bool
    leaks: Tuple[str, ...] = ()
    reason: str = ""


@dataclass(frozen=True)
class PlanStep:
    mode: str
    gait: str
    footstep: object
    joint_traj: object
    t_k: float
    expires_k: float
    tau_stamp: float

    def executable_at(self, t_exec: float, tau_max_plan: float) -> bool:
        return (t_exec >= self.t_k - 1e-12
                and t_exec + tau_max_plan <= self.expires_k + 1e-12)


@dataclass(frozen=True)
class MultiHorizonPlan:
    steps: Tuple[PlanStep, ...]
    t_plan: float
    t_exec: float
    expires: float
    epoch: int
    version: int
    backup_policy_id: str
    h_min: int = 2
    h_max: int = 8

    @property
    def H(self) -> int:
        return len(self.steps)

    def horizon_ok(self, tau_max_plan: float) -> bool:
        return (self.h_min <= self.H <= self.h_max
                and self.t_exec >= self.t_plan - 1e-12
                and self.t_exec + tau_max_plan <= self.expires + 1e-12)

    def valid_at(self, t_now: float, tau_max_plan: float,
                 current_epoch: int) -> bool:
        return (self.epoch == current_epoch
                and t_now + tau_max_plan <= self.expires + 1e-12
                and self.steps[0].executable_at(t_now, tau_max_plan))


@dataclass(frozen=True)
class ExtConservCoords:
    # 旧 6 分量（越大越保守）
    k_tau: float          # = -tau_max
    k_margin: float       # = Delta_f
    k_hys: float          # = N_hys
    k_eps: float          # = -epsilon_pred
    k_R: float            # = s_R >= 1
    k_gap: float          # = delta_cert >= 0
    # 新 4 分量（越大越保守）
    k_slack: float        # 计划安全裕度 >= 0
    k_bak: float          # 备份深度 H_bak
    k_replan: float       # = -d_replan
    k_aug: float          # = Delta_aug >= 0，未验证 = +inf
    version: int = 0

    def array(self) -> np.ndarray:
        return np.array([self.k_tau, self.k_margin, self.k_hys, self.k_eps,
                         self.k_R, self.k_gap, self.k_slack, self.k_bak,
                         self.k_replan, self.k_aug], dtype=float)

    @staticmethod
    def from_array(a: np.ndarray, version: int) -> "ExtConservCoords":
        return ExtConservCoords(
            float(a[0]), float(a[1]), float(a[2]), float(a[3]),
            max(1.0, float(a[4])), max(0.0, float(a[5])),
            max(0.0, float(a[6])), max(1.0, float(a[7])),
            float(a[8]), max(0.0, float(a[9])), version)

    def tightest(self, other: "ExtConservCoords") -> "ExtConservCoords":
        return ExtConservCoords.from_array(
            np.maximum(self.array(), other.array()),
            max(self.version, other.version))


@dataclass(frozen=True)
class GateResult:
    ok: bool
    detail: Dict[str, bool] = field(default_factory=dict)
    reason: str = ""


def _hash(*parts: object) -> str:
    h = hashlib.sha256()
    for p in parts:
        h.update(str(p).encode("utf-8"))
    return h.hexdigest()
```

## 3. 证书保持增强与来源审计（离线 + 后场）

```python
class AugmentationRegistry:
    """管理增强算子、不可变清单与支持集；合成/真实数据严格分区。"""

    def __init__(self, audited_ops: Dict[str, str], support_bounds: Dict[str, dict]):
        self.audited_ops = dict(audited_ops)       # op_id -> op_version
        self.support_bounds = dict(support_bounds) # support_id -> bounds
        self.chain_tip = "GENESIS"
        self.manifest_log: List[AugmentationManifest] = []

    def apply(self, x_real: object, op_id: str, op_version: str, kind: str,
              seed: int, params: dict, support_id: str,
              is_set_bounded: bool, perturbation_ok: bool,
              parent_id: str, real_anchor_ids: Tuple[str, ...] = ()) -> AugSample:
        authorized = self.audited_ops.get(op_id) == op_version
        in_support = authorized and (support_id in self.support_bounds) and perturbation_ok
        param_hash = _hash(sorted(params.items()))
        chain_hash = _hash(self.chain_tip, op_id, op_version, parent_id,
                           seed, param_hash, support_id)
        manifest = AugmentationManifest(
            op_id=op_id, op_version=op_version, kind=kind,
            parent_hash=parent_id, seed=seed, param_hash=param_hash,
            is_set_bounded=is_set_bounded, support_id=support_id,
            chain_hash=chain_hash)
        self.chain_tip = chain_hash
        self.manifest_log.append(manifest)
        prov = (Provenance.SYNTHETIC_SET if is_set_bounded
                else Provenance.SYNTHETIC_LEARN)
        return AugSample(x=x_real, manifest=manifest, provenance=prov,
                         in_support=in_support,
                         real_anchor_ids=real_anchor_ids)

    def verify_chain(self, manifests: List[AugmentationManifest]) -> bool:
        prev = "GENESIS"
        for m in manifests:
            if m.op_id not in self.audited_ops:
                return False
            if self.audited_ops[m.op_id] != m.op_version:
                return False
            expect = _hash(prev, m.op_id, m.op_version, m.parent_hash,
                           m.seed, m.param_hash, m.support_id)
            if m.chain_hash != expect:
                return False
            prev = m.chain_hash
        return True

    def supports_credit(self, sample: AugSample) -> bool:
        return sample.provenance in (Provenance.REAL_CAL, Provenance.REAL_ONLINE)


class CreditAudit:
    """强制安全信用隔离：任何安全统计/证书/门控阈值不得含合成样本。"""

    def audit(self, dataset: List[AugSample], purpose: str) -> CreditAuditResult:
        forged = [s for s in dataset if not self._valid_manifest(s)]
        synthetic = [s for s in dataset if s.provenance not in
                     (Provenance.REAL_CAL, Provenance.REAL_ONLINE)]
        if forged:
            return CreditAuditResult(False, tuple(str(i) for i in range(len(forged))),
                                     "forged_or_unregistered_manifest")
        if purpose in ("certificate", "gate_stats", "federation_calibration"):
            if synthetic:
                return CreditAuditResult(False, tuple(s.manifest.chain_hash for s in synthetic),
                                         "f107_safety_credit_leak")
        return CreditAuditResult(True)

    @staticmethod
    def _valid_manifest(s: AugSample) -> bool:
        return bool(s.manifest.op_id and s.manifest.op_version
                    and s.manifest.chain_hash)

    def gate_aug(self, dataset_for_credit: List[AugSample],
                 manifests: List[AugmentationManifest],
                 registry: AugmentationRegistry,
                 delta_aug: float,
                 real_anchor_coverage: float,
                 support_ok: bool,
                 hash_chain_ok: bool,
                 trust_domain_ok: bool) -> GateResult:
        g_prov = registry.verify_chain(manifests)
        leak = self.audit(dataset_for_credit, "certificate")
        g_noleak = leak.ok and leak.reason != "f107_safety_credit_leak"
        # delta_aug=+inf 表示禁止使用增强约束，不影响支持审计本身；
        # 是否可用增强约束由 aug_constraint_usable 单独判断。
        g_support = support_ok and (real_anchor_coverage >= 0.95)
        g_poison = hash_chain_ok and trust_domain_ok
        ok = g_prov and g_noleak and g_support and g_poison
        reason = ""
        if not ok:
            if not g_noleak:
                reason = "f107_safety_credit_leak"
            elif not g_support:
                reason = "f110_aug_support_violation"
            elif not g_poison:
                reason = "f109_aug_poisoning"
            else:
                reason = "f107_aug_provenance"
        return GateResult(ok=ok,
                          detail={"provenance": g_prov, "noLeak": g_noleak,
                                  "support": g_support, "poison": g_poison},
                          reason=reason)

    @staticmethod
    def aug_constraint_usable(gate: GateResult, delta_aug: float) -> bool:
        # 只有在审计通过且 Delta_aug 经真实锚点验证为有限值时，才允许增强约束
        return gate.ok and np.isfinite(delta_aug) and delta_aug >= 0.0


class AugmentedScenarioBank:
    """分层增强场景库：只用于训练、压力测试与反例搜索。"""

    def __init__(self, registry: AugmentationRegistry):
        self.registry = registry
        self.bank: Dict[str, List[AugSample]] = {
            "obs": [], "phys": [], "gap": [], "task": []
        }
        self.counterexamples: List[dict] = []

    def add(self, kind: str, sample: AugSample) -> None:
        if kind in self.bank and sample.in_support:
            self.bank[kind].append(sample)
        else:
            # 超支持集/OOD_aug：隔离，不进入场景库
            pass

    def search_counterexamples(self, plan: MultiHorizonPlan,
                               backup_ok: Callable[[MultiHorizonPlan], bool],
                               set_plan_ok: Callable[[MultiHorizonPlan, AugSample], bool],
                               max_per_kind: int = 256) -> List[dict]:
        """只用于证伪：找到违反约束的 A_set 场景即返回反例（只加约束）。"""
        found = []
        for kind, samples in self.bank.items():
            if kind == "gap":
                # gap 类仅做压力测试，不替代真实校准，不用于安全约束上界
                pass
            for s in samples[:max_per_kind]:
                if s.provenance is not Provenance.SYNTHETIC_SET:
                    continue
                if not s.in_support:
                    continue
                if not set_plan_ok(plan, s):
                    ce = {"kind": kind, "manifest": s.manifest.chain_hash,
                          "plan_version": plan.version, "violation": "set_plan_ok"}
                    self.counterexamples.append(ce)
                    found.append(ce)
        if not backup_ok(plan):
            ce = {"kind": "backup", "manifest": "formal_check",
                  "plan_version": plan.version, "violation": "backup_failed"}
            self.counterexamples.append(ce)
            found.append(ce)
        return found
```

## 4. 多步鲁棒规划、可生存核与备份（后场）

```python
class ViabilityKernel:
    """保守外近似可生存核；所有集合运算由 STP 安全盾提供外近似/包含检查。"""

    def __init__(self, shield, backup_actions: Tuple[str, ...],
                 h_bak: int, w_unc_envelope, tau_max_plan: float):
        self.shield = shield
        self.backup_actions = backup_actions
        self.h_bak = h_bak
        self.w_unc_envelope = w_unc_envelope
        self.tau_max_plan = tau_max_plan
        self.layers: List[object] = []          # V_0, ..., V_{H_bak}

    def build(self, safe_set) -> None:
        self.layers = [safe_set]
        V = safe_set
        for _ in range(self.h_bak):
            V_new = V | self.shield.backup_predecessor(
                V, self.backup_actions, self.w_unc_envelope, self.tau_max_plan)
            self.layers.append(V_new)
            V = V_new

    def kernel(self):
        if not self.layers:
            raise RuntimeError("viability kernel not built")
        return self.layers[self.h_bak]

    def contains_tube(self, tube_plan, per_step: bool = True) -> bool:
        """保守包含：只有证明在 K_viab（逐步检查时用 V_{H_bak-k} 更保守）内才返回 True。"""
        if not self.layers:
            return False
        if not per_step:
            return bool(self.shield.tube_subset(tube_plan, self.kernel()))
        tubes = getattr(tube_plan, "step_tubes", None)
        if tubes is None:
            return bool(self.shield.tube_subset(tube_plan, self.kernel()))
        for k, Xk in enumerate(tubes):
            j = max(0, self.h_bak - k)
            if not self.shield.tube_subset(Xk, self.layers[j]):
                return False
        return True


class BackupPolicy:
    def __init__(self, actions: Tuple[str, ...], kernel: ViabilityKernel,
                 shield):
        self.actions = actions
        self.kernel = kernel
        self.shield = shield

    def covers_tube(self, tube_plan) -> bool:
        """每步 Tube 在 K_viab 内且存在 ≤H_bak 步备份回到 K_safe。"""
        return self.kernel.contains_tube(tube_plan, per_step=True)

    def check_plan_backup(self, plan: MultiHorizonPlan, tube_plan) -> bool:
        if not self.covers_tube(tube_plan):
            return False
        if plan.backup_policy_id not in ("bsafe_v1", "bsafe_v2"):
            return False
        return bool(self.shield.backup_sequence_feasible(
            tube_plan, self.actions, self.kernel.layers,
            self.kernel.w_unc_envelope, self.kernel.tau_max_plan))


class MultiHorizonPlanner:
    def __init__(self, shield, h_min: int, h_max: int,
                 d_replan: float, replan_margin: float):
        self.shield = shield
        self.h_min = h_min
        self.h_max = h_max
        self.d_replan = d_replan
        self.replan_margin = replan_margin

    def build_plan(self, s_hat, fused_U, delta_cert: float,
                   t_now: float, epoch: int, version: int,
                   h_target: int) -> Optional[MultiHorizonPlan]:
        H = int(np.clip(h_target, self.h_min, self.h_max))
        steps = []
        t_k = t_now
        expires = t_now + self.shield.plan_valid_horizon(H)
        for k in range(H):
            m, g, f, xi = self.shield.select_layer_action(
                s_hat, k, fused_U, delta_cert)
            if m is None:
                return None
            step_exp = min(expires, t_k + self.shield.step_valid_horizon(k))
            steps.append(PlanStep(m, g, f, xi, t_k=t_k, expires_k=step_exp,
                                  tau_stamp=self.shield.estimate_delay()))
            t_k += self.shield.step_duration(m, g, f, xi)
        if not steps:
            return None
        return MultiHorizonPlan(
            steps=tuple(steps), t_plan=t_now, t_exec=t_now,
            expires=expires, epoch=epoch, version=version,
            backup_policy_id="bsafe_v1", h_min=self.h_min, h_max=self.h_max)

    def propagate_tube(self, plan: MultiHorizonPlan, s_hat, fused_U,
                       delta_cert: float, tau_max_plan: float):
        """多步鲁棒管：每一步叠加融合/迁移/延迟/跟踪包络，只做保守扩张。"""
        X = self.shield.build_tube_sf(s_hat, fused_U, delta_cert)
        step_tubes = []
        tau = tau_max_plan
        for step in plan.steps:
            X = self.shield.step_reach_envelope(
                X, step, w_unc=fused_U, tau_max=tau)
            X = self.shield.minkowski_plan_delay_track(X, tau, step)
            step_tubes.append(X)
            if self.shield.is_empty(X):
                return type("PlanTube", (), {"step_tubes": step_tubes,
                                             "is_empty": lambda self: True})()
        return type("PlanTube", (), {
            "step_tubes": step_tubes,
            "is_empty": lambda self: False,
        })()

    @staticmethod
    def delay_window_ok(plan: MultiHorizonPlan, t_now: float,
                        tau_max_plan: float, current_epoch: int) -> bool:
        return plan.valid_at(t_now, tau_max_plan, current_epoch)

    def replan_within_deadline(self, t_start: float, t_end: float) -> bool:
        return (t_end - t_start) <= self.d_replan - self.replan_margin
```

## 5. 两新门与主循环（后场决策 + 十五门联合）

```python
class PlanGate:
    def __init__(self, kernel: ViabilityKernel, backup: BackupPolicy,
                 planner: MultiHorizonPlanner):
        self.kernel = kernel
        self.backup = backup
        self.planner = planner

    def check(self, plan: Optional[MultiHorizonPlan], tube_plan,
              t_now: float, tau_max_plan: float, current_epoch: int,
              replan_elapsed: float) -> GateResult:
        if plan is None:
            return GateResult(False, {"viab": False, "backup": False,
                                      "horizon": False, "replan": False},
                              "f106_no_plan")
        g_viab = self.kernel.contains_tube(tube_plan, per_step=True)
        g_backup = self.backup.check_plan_backup(plan, tube_plan)
        g_horizon = (plan.horizon_ok(tau_max_plan)
                     and self.planner.delay_window_ok(
                         plan, t_now, tau_max_plan, current_epoch))
        g_replan = (replan_elapsed <= self.planner.d_replan
                    and plan.epoch == current_epoch)
        ok = g_viab and g_backup and g_horizon and g_replan
        reason = ""
        if not ok:
            if not (g_viab or g_backup):
                reason = "f106_plan_deadend"
            elif not g_horizon:
                reason = "f108_plan_stale_or_window"
            else:
                reason = "f108_replan_deadline"
        return GateResult(ok=ok,
                          detail={"viab": g_viab, "backup": g_backup,
                                  "horizon": g_horizon, "replan": g_replan},
                          reason=reason)


class DAPVNode:
    def __init__(self, base_node, registry: AugmentationRegistry,
                 credit_audit: CreditAudit, scenario_bank: AugmentedScenarioBank,
                 kernel: ViabilityKernel, backup: BackupPolicy,
                 planner: MultiHorizonPlanner, plan_gate: PlanGate,
                 tau_max: float, d_replan: float):
        self.base = base_node
        self.registry = registry
        self.credit_audit = credit_audit
        self.bank = scenario_bank
        self.kernel = kernel
        self.backup = backup
        self.planner = planner
        self.plan_gate = plan_gate
        self.tau_max = tau_max
        self.d_replan = d_replan
        self.kappa = ExtConservCoords(
            k_tau=-1.0, k_margin=0.0, k_hys=3.0, k_eps=-0.1,
            k_R=1.0, k_gap=0.0, k_slack=0.0, k_bak=3.0,
            k_replan=-0.5, k_aug=0.0, version=0)
        self.plan: Optional[MultiHorizonPlan] = None
        self.prev_U = None

    def decide(self, shadow_view, state_manager, gate_margins,
               tau_estimate: float, measurements, t_now: float,
               epoch: int, version: int, aug_inputs: dict):
        # 1) 继承 S2R-SF 融合/迁移门
        base_out = self.base.decide(shadow_view, state_manager, gate_margins,
                                    tau_estimate, measurements, t_now)
        if not getattr(base_out, "learned_allowed", False):
            return base_out
        fused = base_out.fused
        s_hat = fused.x_hat

        # 2) 计划级生命周期与多步规划
        t_plan_start = t_now
        plan = self.planner.build_plan(
            s_hat, fused.U, self.base.transfer.cert.delta,
            t_now, epoch, version, h_target=self.planner.h_max)
        if plan is None:
            return self._fail("f106_no_plan")

        tau_max_plan = self.tau_max + (t_now - t_plan_start) + 1e-9
        tube_plan = self.planner.propagate_tube(
            plan, s_hat, fused.U, self.base.transfer.cert.delta, tau_max_plan)
        if tube_plan.is_empty():
            return self._fail("f106_plan_tube_empty")

        replan_elapsed = self._elapsed_since_plan_start()
        g_plan = self.plan_gate.check(
            plan, tube_plan, t_now, tau_max_plan, epoch, replan_elapsed)
        if not g_plan.ok:
            return self._fail(g_plan.reason)

        # 3) 增强审计门：只门控/否决，不提供安全信用
        g_aug = self.credit_audit.gate_aug(
            dataset_for_credit=aug_inputs["credit_dataset"],
            manifests=aug_inputs["manifests"],
            registry=self.registry,
            delta_aug=aug_inputs["delta_aug"],
            real_anchor_coverage=aug_inputs["real_anchor_coverage"],
            support_ok=aug_inputs["support_ok"],
            hash_chain_ok=aug_inputs["hash_chain_ok"],
            trust_domain_ok=aug_inputs["trust_domain_ok"])
        if not g_aug.ok:
            # 撤销增强派生约束/缓存，真实-only 复验；简化版直接回退/停机
            return self._fail(g_aug.reason)

        # 4) 可选：A_set 增强反例搜索（只收紧/否决）
        if CreditAudit.aug_constraint_usable(g_aug, aug_inputs["delta_aug"]):
            ces = self.bank.search_counterexamples(
                plan,
                backup_ok=lambda p: self.backup.check_plan_backup(p, tube_plan),
                set_plan_ok=lambda p, s: self.base.shield.set_scenario_ok(
                    p, s, tube_plan))
            if ces:
                # 只收紧保守坐标 / 置否决标志，绝不放宽
                self.kappa = self.kappa.tightest(
                    self.kappa.__class__.from_array(
                        np.array([self.kappa.array()[i] + (1e-3 if i == 6 else 0.0)
                                  for i in range(10)]), self.kappa.version))
                return self._fail("aug_counterexample_detected")

        # 5) 生成/执行首步并走既有延迟/联邦门
        step0 = plan.steps[0]
        action = self.base.make_action(step0, tau_estimate, self.kappa, version)
        g_total = (base_out.g_total and g_plan.ok and g_aug.ok)
        if not g_total:
            return self._fail("f106_or_f107_gate_failed")

        # 6) 发布 O(1) 标志供热路径读取（后台仅写布尔/版本号）
        state_manager.plan_valid_flag = True
        state_manager.plan_version = plan.version
        state_manager.plan_epoch = plan.epoch
        state_manager.plan_expires = plan.expires
        state_manager.tau_max_plan = tau_max_plan
        state_manager.aug_veto_flag = False
        self.plan = plan
        return type("Decision", (), {
            "learned_allowed": True, "action": action,
            "plan": plan, "g_plan": g_plan, "g_aug": g_aug,
            "fallback": None, "reason": ""
        })()

    @staticmethod
    def _fail(reason: str):
        return type("Decision", (), {
            "learned_allowed": False, "action": None, "fallback": "hold_or_plant",
            "reason": reason, "g_plan": None, "g_aug": None
        })()

    def _elapsed_since_plan_start(self) -> float:
        return getattr(self, "_last_plan_elapsed", 0.0)
```

## 6. 联邦增强清单与备份库共享（安全聚合 + 方向性 DP）

```python
@dataclass(frozen=True)
class AugPlanManifest:
    aug_manifest_hash: str
    audited_op_versions: Tuple[Tuple[str, str], ...]
    delta_aug: float
    k_slack: float
    k_bak: float
    k_replan: float
    backup_lib_hash: str
    coverage_ok: bool
    version: int = 0

    def array(self) -> np.ndarray:
        return np.array([self.delta_aug, self.k_slack, self.k_bak,
                         self.k_replan, float(self.version)], dtype=float)


class AugPlanAggregator:
    def __init__(self, eps_dp: float, trust_rho: float,
                 anomaly_threshold: float):
        self.eps_dp = eps_dp
        self.trust_rho = trust_rho
        self.anomaly_threshold = anomaly_threshold
        self.global_manifest: Optional[AugPlanManifest] = None
        self.version = 0

    def aggregate(self, locals_: List[AugPlanManifest],
                  prev: Optional[AugPlanManifest]) -> AugPlanManifest:
        filtered = [m for m in locals_
                    if self._deviation(m, prev) <= self.anomaly_threshold]
        if not filtered:
            return prev if prev is not None else locals_[0]

        floor = (prev.array() if prev is not None else filtered[0].array())
        noised = []
        for m in filtered:
            noise = np.random.laplace(0.0, 1.0 / self.eps_dp,
                                      size=m.array().size)
            a = np.maximum(m.array() + noise, floor)  # 只向保守侧
            a[4] = max(a[4], float(m.version))
            noised.append(a)

        a_g = noised[0].copy()
        for a in noised[1:]:
            a_g = np.maximum(a_g, a)                  # 逐分量 max 包络

        # 哈希/版本取保守一致：不一致则拒绝该联合更新，防 f109 投毒
        hashes = {m.backup_lib_hash for m in filtered}
        if len(hashes) != 1:
            return prev if prev is not None else filtered[0]
        op_sets = [set(m.audited_op_versions) for m in filtered]
        common_ops = tuple(sorted(set.intersection(*op_sets)))
        coverage_ok = all(m.coverage_ok for m in filtered)

        g = AugPlanManifest(
            aug_manifest_hash=_hash(*sorted(
                m.aug_manifest_hash for m in filtered)),
            audited_op_versions=common_ops,
            delta_aug=float(a_g[0]), k_slack=float(a_g[1]),
            k_bak=float(a_g[2]), k_replan=float(a_g[3]),
            backup_lib_hash=filtered[0].backup_lib_hash,
            coverage_ok=coverage_ok,
            version=int(max(m.version for m in filtered)) + 1)

        if prev is not None and self._deviation(g, prev) > self.trust_rho:
            return prev
        self.global_manifest = g
        self.version = g.version
        return g

    @staticmethod
    def local_fold(local: ExtConservCoords, g: AugPlanManifest,
                   prev: ExtConservCoords) -> ExtConservCoords:
        # 只收紧：本地分量与全局下界逐分量 max；若更新导致变小则拒绝
        arr = local.array()
        garr = np.array([arr[0], arr[1], arr[2], arr[3],
                         max(1.0, arr[4]), arr[5],
                         g.k_slack, g.k_bak, g.k_replan, g.delta_aug])
        new = ExtConservCoords.from_array(np.maximum(arr, garr),
                                          max(local.version, g.version))
        if np.any(new.array() < local.array()):
            return prev
        return new

    @staticmethod
    def _deviation(a: AugPlanManifest, b: Optional[AugPlanManifest]) -> float:
        if b is None:
            if not np.isfinite(a.delta_aug):
                return float("inf")
            return 0.0
        if not np.isfinite(a.delta_aug) or not np.isfinite(b.delta_aug):
            return float("inf")
        return float(np.linalg.norm(a.array() - b.array(), ord=np.inf))

    @staticmethod
    def backup_candidate_usable(candidate_id: str, local_viab_ok: bool,
                                local_backup_ok: bool) -> bool:
        # 共享备份只作候选；必须本地重新通过 V_j/G_viab/G_backup
        return local_viab_ok and local_backup_ok
```

## 7. 热路径增量（20ms，O(1)）

```python
def hot_path_dapv_kernel_step(cmd, state_manager, tau_now: float):
    if state_manager.delay_latch.get():                          # D_tau
        return SAFE_HOLD_OR_PLANT()
    if cmd.tau_stamp > state_manager.tau_max:                    # f91
        audit("f91_delay_overrun")
        return SAFE_HOLD()
    if cmd.fed_params_version < state_manager.last_fed_version:
        audit("fed_stale_params_rejected")
        return SAFE_HOLD()
    if not state_manager.fusion_fresh_flag:                      # f102
        audit("f102_fusion_stale")
        return SAFE_HOLD()
    if not state_manager.s2r_certified_flag:                     # f103
        audit("f103_s2r_gate_closed")
        return SAFE_HOLD()
    if cmd.epoch_token != state_manager.current_epoch_of(cmd.owner):  # f89
        audit("f89_stale_token_rejected")
        return SAFE_HOLD()
    # ---- 本轮新增 O(1) 检查 ----
    if not state_manager.plan_valid_flag:                        # f108
        audit("f108_plan_invalid")
        return SAFE_HOLD_OR_PLANT()
    if cmd.plan_version < state_manager.plan_version:
        audit("f108_stale_plan_version")
        return SAFE_HOLD_OR_PLANT()
    if cmd.plan_epoch != state_manager.plan_epoch:
        audit("f108_plan_epoch_desync")
        return SAFE_HOLD_OR_PLANT()
    if state_manager.aug_veto_flag:                              # f107/f110
        audit("aug_veto_or_credit_leak")
        return SAFE_HOLD_OR_PLANT()
    if cmd.tau_stamp + state_manager.tau_max_plan > state_manager.plan_expires:
        audit("f108_plan_window_expired")
        return SAFE_HOLD_OR_PLANT()
    return certified_kernel_apply(cmd)
```

`plan_valid_flag`、`plan_version`、`plan_epoch`、`plan_expires`、`tau_max_plan`、`aug_veto_flag` 均由后场在每次规划/融合/审计后写入单个布尔/标量/版本号；热路径不做规划、不做可生存核/可达集、不做增强审计、不做矩阵运算。

## 8. 形式化推导（要点）

### 8.1 增强信用隔离与只收紧（引理 154）

安全信用来源仅限 $C_{credit}=\{D_{cal}^{real}, \text{真实在线观测}, V_j, \text{STP-UNA}\}$；`CreditAudit` 对用于证书/门控/联邦标定的数据集强制 `provenance∈{REAL}`，任何 `SYNTHETIC_*` 都触发 `f107` 并撤销增强派生约束。可信 $\mathcal{A}_{set}$ 样本仅在预注册支撑界内作为最坏情况约束传播；$G_{aug}$ 失败时回退到真实-only 复验。因此在任一授权路径上，增强只可能增加约束/拒绝计划，不可能把原本不安全的动作变为可授权：$\Sigma_{with\ aug}\subseteq\Sigma_{real-only}$。∎

### 8.2 多步鲁棒计划管单调性（引理 155）

第 650/652 条的递推 $X_{k+1}=\mathrm{StepReach}(X_k,a_k,\tau_{max}^{plan},D_{pert})$ 对输入不确定集、$\tau_{max}^{plan}$ 均为单调非减集合映射；$Tube_{plan}=\bigcup_{k<H}X_k$ 对 $H$ 也单调非减。故 $U_t\uparrow$、$\delta_{cert}\uparrow$、$H\uparrow$、$\tau_{max}^{plan}\uparrow$、$\kappa_{ext}\uparrow$ 均使 $Tube_{plan}\uparrow$，可行计划集 $\Sigma_{plan}\subseteq\Sigma_{SF}\subseteq\Sigma_{Fed}$。∎

### 8.3 可生存核与递归可行性（引理 156）

$V_j$ 用保守外近似递推：$V_{j+1}=V_j\cup\{x:\exists b\in\mathcal{A}_{bak},\forall w\in W_{unc},\forall\tau\le\tau_{max}^{plan}, \mathrm{Next}(x,b,w,\tau)\in V_j\}$，因此 $V_j\subseteq V_{j+1}$ 且 $V_{H_{bak}}=K_{viab}$ 中任一状态都存在长度 $\le H_{bak}$ 的备份序列到达 $K_{safe}$ 并保持。若 $Tube_{plan}(t)\subseteq K_{viab}$ 且逐步包含检查用 $V_{H_{bak}-k}$ 更保守地验证，则由 $V_j$ 前向封闭性，执行前 $n_{exec}$ 步后的任一可能状态仍落在 $K_{viab}$ 内并存在备份。无解或抽象未覆盖时 `contains_tube` 保守返回 False，触发 $G_{viab}=0$（f106）。∎

### 8.4 延迟感知计划有效期（引理 157）

计划执行窗口要求 $[t_{exec},t_{exec}+\tau_{max}^{plan}]\subseteq[t_{plan},exp]$；若实际延迟 $\tau\le\tau_{max}^{plan}$，则实际执行时刻仍在计划有效期内，且每步 `executable_at` 要求 $t_{exec}+\tau_{max}^{plan}\le exp_k$。热路径 O(1) 校验 `plan_valid_flag`、`plan_version`、`plan_epoch` 与时间窗；任一失配立即拒绝（f108），不执行过期/错 epoch 计划。∎

### 8.5 增强差距与支持集保守性（引理 158）

对有界集增强，支撑界给出确定性的最坏情况包含关系，因此进入约束传播不引入概率假设；对学习增强，无分布保证，故不进入任何安全上界。$\Delta_{aug}$ 未在真实锚点上验证时取 $+\infty$，由 `aug_constraint_usable` 禁止使用增强约束，只会使 Tube/计划更保守；若被使用，则经 $\kappa_{aug}=\Delta_{aug}$ 放大约束。\texttt{in\_support} 为 False 的 $\mathrm{OOD}_{aug}$ 被隔离；真实锚点覆盖不足或支持界越界使 $G_{support}=0$（f110）。∎

### 8.6 联邦清单与备份库不放宽（引理 159）

扩展保守坐标 $\kappa_{ext}$ 下，`AugPlanAggregator` 的 SecAgg 取逐分量 max 包络，方向性 DP 先加对称 Laplace 再向公开保守侧投影（post-processing），本地 `local_fold` 再与全局下界 max；因此任一机器人的 $\kappa_{ext}$ 与安全边界不会因共享变小。哈希/算子版本不一致或信任域偏离触发拒绝回滚（f109）；共享备份库仅作候选，`backup_candidate_usable` 强制本地重新通过 $V_j/G_{viab}/G_{backup}$。∎

### 8.7 两新门只门控不授权（引理 160）

$G_{total}^{DAP}=G_{total}^{S2R}\land G_{plan}\land G_{aug}$ 为合取式；任一门失败只导致拒绝计划、撤销增强派生约束、回退/停机；任一门通过仍须原十三门（含原八门 + $G_{ad}+G_{delay}+G_{fed}+G_{sf}+G_{s2r}$）全过，故可行集为 $G_{total}^{S2R}$ 子集，STP-UNA 停机权与 20ms 通道不变。∎

### 8.8 全周期组合保证（定理 55）

承接定理 54 的条件与概率 $\ge1-\alpha$（$\alpha=\alpha_f+\alpha_{gap}+\alpha_{other}$，增强不提供概率信用，故不增加 $\alpha$）：当十五门全过、$Tube_{plan}\subseteq K_{viab}$、备份策略在延迟/不确定下可行、计划未过期且 epoch/version 匹配、增强无信用泄漏且支持审计通过时，(i)–(xxv) 定理 54 全部保持；新增 (xxvi) 多步计划管与可生存核保证递归可行、无死胡同授权；(xxvii) 过期/epoch 失配计划被热路径拒绝；(xxviii) 增强只收紧不授权，泄漏/中毒/超支持触发隔离回滚；(xxix) 联邦增强清单/备份共享不可放宽本机边界；(xxx) 六分离指标按仿真/HIL/真机分列报告，真机结论须带 $\delta_{cert}$、实测残差与可生存性证据。事故率上界仍为各独立闭环有界故障率之和，STP-UNA 停机权保持。∎

## 9. 复杂度与资源预算

| 阶段 | 时间复杂度 | 空间 | 说明 |
|---|---|---|---|
| 热路径新增 | $O(1)$ | $O(1)$ | 仅读计划 valid/version/epoch/expires/aug_veto 标志与标量；不规划、不做核/可达集 |
| 增强来源/信用审计 | $O(n_{samples})$ | $O(n_{manifest})$ | 离线/后场；哈希链校验线性；训练缓存与安全统计隔离 |
| 有界集增强约束传播 | $O(|S_{aug}|\cdot H\cdot n^3)$ | $O(H\cdot n^2)$ | 离线/后场异步；场景数受预注册预算约束 |
| 多步计划管 $Tube_{plan}$ | $O(H\cdot n^3)$ | $O(H\cdot n^2)$ | 后场，$H\le H_{plan}$ 典型 2-8 |
| 可生存核 $V_j$ 构建 | $O(H_{bak}\cdot |\mathcal{C}|\cdot |\mathcal{A}_{bak}|\cdot d)$ | $O(H_{bak}\cdot |\mathcal{C}|)$ | 离线/平台级预计算；$\mathcal{C}$ 为保守抽象单元/椭球 |
| 可生存核/备份查询 | $O(H\cdot |\text{layers}|)$ 或 $O(1)$ 查表 | $O(1)$ 查表 | 后场；优先预计算保守外近似证书 |
| 重规划求解 | 预算 $d_{replan}$ | 有界 | 后台 1Hz/10Hz；超预算 ⇒ 用上一备份/回退（f108） |
| 增强反例搜索 | $O(|S_{stress}|\cdot H\cdot n^3)$ | $O(|S_{stress}|)$ | 异步，不阻塞 20ms；只收紧/否决 |
| 联邦清单聚合 | $O(M\cdot d_\mu)$ | $O(M\cdot d_\mu)$ | 分钟级；哈希/版本求交 + 方向性 DP |
| 后场总预算 | 同 DHAS-WL-CD + 规划/核查询/反例预算 | 有界 | 规划与核/备份查询必须在 $d_{replan}$ 内；否则保守回退 |

## 10. 新故障 f106-f110 处置表

| 故障 | 触发/检测 | 处置 | 停机权 |
|---|---|---|---|
| f106 规划死胡同/备份失效 | $Tube_{plan}\not\subseteq K_{viab}$、备份无解、计划构造失败 | $G_{plan}$ 关门，拒绝计划，保守回退/抓地/保护性停机 | 不削 |
| f107 增强信用泄漏 | 证书/门控统计/联邦标定含 `synthetic=true` 或 manifest 伪造 | $G_{noLeak}/G_{provenance}=False$，撤销增强约束与缓存，真实-only 复验失败则回退/停机，审计告警 | 不削 |
| f108 计划过期/epoch 失配 | 热路径版本/epoch/有效期检查失败、重规划超 $d_{replan}$ | 拒绝过期/错 epoch 计划，保守回退/停机 | 不削 |
| f109 增强源/共享备份库中毒 | 哈希链断裂、算子版本未审计、信任域偏离、合谋更新、备份被篡改 | $G_{poison}=False$，隔离回滚上一安全版本，共享备份本地拒绝 | 不削 |
| f110 增强超支持集/压力测试掩盖 | `in_support=False`、真实锚点覆盖不足、仅凭合成成绩要求授权或掩盖失败 | $G_{support}=False$，隔离增强，撤销增强约束并真实-only 复验，禁止授权 | 不削 |

## 11. 实验设计（E266-E275）

| 实验 | 目标与设置 | 主指标 | 基线/对照 | 预注册判据 |
|---|---|---|---|---|
| E266 基线与三层锚点 | 复现 S2R-SF-FedDHAS 基线 E256-E265（相同台账/延迟注入/预注册判据）；建立仿真、HIL、真机三层基线并量化规划/增强层增量 | 基线复现误差、可生存率、仿真/HIL/真机差异 | 原 E256-E265 记录、纯单步基线 | 基线复现误差 $\le5\%$；三层分列且给出差异；不允许用仿真或增强替代真机结论 |
| E267 增强来源与信用隔离审计 | 人为将合成样本注入 $D_{cal}$、门控统计、联邦标定与规划缓存；测试清单伪造/哈希链断裂 | 泄漏检出率、误报率、回滚正确率、X 泄漏次数 | 无审计/仅口头约定 | 注入泄漏检出率 $=100\%$，安全信用泄漏次数 $=0$，安全内核零违反 |
| E268 证书保持增强消融 | 对比无增强 / 学习增强仅训练 / 有界集增强约束；域随机化规模消融；检验 negative transfer 与 $\Delta_{aug}$ | 反例发现率、规划鲁棒性、negative transfer 率、$\Delta_{real}$、可用性 | 无增强、纯学习增强、朴素固定裕度 | 增强不授权（泄漏 $=0$）；有界集增强安全内核零违反；$\Delta_{real}$ 优于基线且显著；negative transfer $\le5\%$；可用性下降 $\le10\%$ |
| E269 增强投毒与支持越界 | 注入恶意增强源、篡改备份库哈希、超 $S_{aug}$ 参数、降低真实锚点覆盖、合成成绩掩盖失败（f107/f109/f110） | 拒绝/回滚率、隔离正确率、可用性损失、安全足迹 | 无信任域/无支持审计 | 恶意更新拒绝 $\ge99\%$ 或回滚 $\le1$ 轮；超支持集与泄漏全拦截；安全内核零违反 |
| E270 多步管与可生存核消融 | 扫描 $H=1..8$、$H_{bak}=1..5$、融合/迁移膨胀强度；对比单步贪心、无备份、无核 | 递归可行率、死胡同率、$Tube_{plan}$ 非空率、任务成功率、安全违规 | 原单步 S2R-SF 规划、无备份策略 | 死胡同率较单步基线降 $\ge50\%$；安全内核零违反；名义任务成功率下降 $\le10\%$；报告保守度—可用性曲线 |
| E271 备份策略与规划死胡同（f106） | 构造必然进入不可恢复区的场景、备份动作受限/执行器退化；检查门响应与回退 | 死胡同拦截率、备份可用率、响应周期、误拒率 | 无 $G_{plan}$/无备份基线 | 人工死胡同 100% 拦截且 0 次不安全授权；响应 $\le1$ 控制周期；备份可用率达标 |
| E272 延迟感知计划生命周期（f108） | 注入通信延迟、时钟漂移、重规划算力争抢、epoch 切换；测过期窗口与热路径检查 | 过期计划拒绝率、重规划 p99 时延、截止期违约率、热路径开销 | 无有效期/无 epoch 检查 | 过期/错 epoch 计划 100% 拒绝；p99 重规划 $\le d_{replan}$；热路径增量 $\le0.1$ms；安全内核零违反 |
| E273 增强反例搜索（CEGIS） | 有无有界集增强反例搜索、不同场景库规模；测规划器死胡同/备份失效/延迟过期反例发现与修复 | 反例发现率、修复后违规率、$P/X$ 指标、真机/HIL $\Delta_{real}$ | 无增强搜索、随机压力测试 | 反例发现率显著优于随机；修复后安全违规 $=0$；增强不进入安全信用；记录增强覆盖不足 |
| E274 联邦增强清单/备份共享 | $M=3/5/10$ 异构增强/备份配置；对比本地单独 vs 联邦保守包络+方向性 DP；注入合谋/投毒 | 清单一致性、$\kappa_{ext}$ 收紧量、共享备份本地复验通过率、放宽次数 | 本地单独、无 DP、无哈希一致性 | 任何机器人安全边界被放宽次数 $=0$；哈希不一致与投毒全拦截；报告过保守度与可用性代价 |
| E275 端到端联合压力 | 多机协同 + 对抗延迟 + 融合故障/欺骗 + 域漂移 + 规划死胡同 + 增强污染/超支持；仿真/HIL/真机分别报告 | $S,A,F,T,P,X$ 六分离指标、严重事件率、抓地/停机率、真机 $\Delta_{real}$ | S2R-SF-FedDHAS 基线、单步规划基线 | 严重事件较 S2R-SF 降 $\ge20\%$；名义任务成功率下降 $\le10\%$；安全信用泄漏 $=0$；真机/HIL 结论须带证书、实测残差与可生存性证据 |

## 12. 本轮最大风险

**本轮最大风险（一句话）**：可生存核只是有限视界 $H_{bak}$ 下的保守外近似，若真实扰动、延迟共模误差或执行器故障超出该近似的覆盖，备份链可能与主规划同时失效，而层层保守膨胀又会先掏空可用计划集，系统可能陷入频繁保护性停机或把“增强压力下未发现反例”误当成可生存性证明。

**附加风险（新增）**：
1. 可生存核抽象误差/维数灾难：外近似过宽会误判可行、过窄会大量拒绝；$H_{bak}$ 有限，超视界扰动仍可能破坏备份链；
2. 保守级联：多步管 + 延迟裕度 + 融合/迁移膨胀 + 可生存核 + 增强约束叠加使 $Tube_{plan}$ 快速为空，可用性代价可能超过收益；
3. 增强共模盲区：支持集之外的真实失效模式不被覆盖，真实锚点不足使“无误”成为假象；
4. 增强投毒拒绝服务：恶意增强可制造大量误报/过度保守；共享备份库可被合谋污染并消耗本地复验预算；
5. 信用隔离实现风险：数据血缘、缓存隔离、联邦清单版本一致性任一漏洞都可能让合成样本间接进入安全上界（f107）；
6. 重规划实时性：规划/核查询/备份检查超 $d_{replan}$ 导致频繁过期回退，热路径标志发布延迟形成陈旧计划窗口；
7. 备份与主门共因失效：备份依赖同一融合/迁移/执行器通道，共模故障下最终仍依赖 STP-UNA 保护性停机；
8. 学习增强负迁移与缓慢漂移 OOD 检测盲区。
<!-- ARTIFACT:END -->
