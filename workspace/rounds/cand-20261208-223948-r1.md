# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UB-V2-RL1 参赛创新研究（灵感循环 · 第 3 轮）

**本轮随机灵感词**：数据集、灵魂同步、容错

**上一轮基础**：SC2M-17（TEMPO-CUE-v11 / UniBot-V12-SGB）——三层检错金字塔（层 1 通道互证 Def 37、层 2 SSM 联合签名模型 Def 42+43、层 3 物理探针 Def 44）、SGT 技能图细胞下沉（Def 45）、GBR 基线包络 + 孪生回归 CI（Def 46+47），R-T61–R-T65 风险表完备。

## 0. 维持声明：上一轮成果 → 本轮灵感词的接法

| SC2M-17 成果 | 本轮风险 | 本轮接法 |
|---|---|---|
| 三层金字塔（层 1 互证 / 层 2 包络 / 层 3 探针） | **R-T61**：包络自指污染循环——健康门控漏检 → 污染回合入基线 → 包络背刺 | 灵魂同步：把「健康证明」从单环依赖解耦为「数据集层面多模型投票」→ 任何单模型的包络污染必须被其他模型的「灵魂」发现；容错：基于数据集的分布式共识验证（DGC-DI+多模态融合+动态信任权重）。 |
| SSM 联合签名（Σ 学得跨通道相关） | **R-T66**：细胞级碎片化（|K|×|A| 组合爆炸 → 样本稀疏） | 数据集聚类：用层级聚类自动合并相似细胞（KL 重叠 + Mahalanobis 距离），降维到可辨识的子空间。 |
| GBR 基线包络 + 孪生 CI | 包络陈旧风险（R-T63） | 容错机制：引入「数据集镜像」——离线录制的多个子集（场景/传感器/策略分布异构），任何包络更新须经 2+ 子集共识；镜像间不确定度传递至 σ 膨胀。 |

一句话：本轮以「数据集」为基础，设计「灵魂同步」机制实现多模型间的健康分布共识，同时通过「容错」机制在数据集层面构建分布式验证，形成「数据-模型-证明」三位一体的容错验证格局；最大风险从「包络自指污染循环」迁移为「数据集镜像间的格局博弈失衡」。

## 1. 灵感词交叉分析（直觉 → 形式化）

### 灵感 1「数据集」→ DGC-DI 分布式共识索引

**直觉**：上轮的 SSM 包络是单模型在录制回合上「记住」健康分布的快照；当共模漂移同时破坃触觉+力矩通道时，单个模型的马氏检验失效——包络本身成为污点的载体。这不是模型的技术问题，而是「单点故障」的根源。若同一批数据的**多个切分/子集**（不同策略、不同物体、不同传感器配置）都被同攻击者同步投毒，单模型即全盘接受伪证。

灵魂同步提供出路：将「健康证明」从「模型一言不合」的依赖，解耦为「数据集层面的投票」——每一个子数据集都配一个 SSM 包络；当单个子集的 CUSUM 报警时，若**其他子集的包络在同一时刻没有异常，或异常方向不同**，则投票判定为「该子集受攻击」；若多数子集共同异常，则认定「共模漂移正在发生」——此时触发届时全局的防御。

**形式化雏形**：

```
dataset = {D^(i)}_{i=1..M}   # M 个子集（场景/策略/物体划分）  
E_κ^(i) = {μ_κ^(i), Σ_κ^(i), ...}  # 子集 i 的 SSM 包络  
v_i = [d²_M, S_cm, probe_status]_i   # 子集 i 的向量化告警信号  
投票：V = (1/M) Σ_i v_i  
若 ||V - μ_healthy|| > δ 或 d²_M_V > χ²_{3M,0.01} → 全局健康告警  
可信度：w_i = exp(-λ·|v_i - V|)  # 基于投票偏离的自信权重  
σ_enhanced = σ_hat · sqrt(Σ w_i²) / (Σ w_i)²  # 加权集中不确定度
```

**复杂度**：M 个子集并行离线计算 O(M·d²)，事件级 O(M)；M=5 时 5 倍开销仍 ≤1ms。

### 灵感 2「灵魂同步」→ 健康分布共识投票机制

**直觉**：SSM 包络的「灵魂」是其在 **技能细胞 κ 条件下** 的健康分布 N(μ_κ, Σ_κ)。灵魂同步不等同于「所有子集都要一样」，而是「同一细胞在不同子集上的灵魂应该高度一致」——如果细胞 κ=(grasp, box_large, m̂=0.5) 在子集 A 的包络 μ=0.23、Σ=0.01，却在子集 B 中 μ=0.67、Σ=0.45，说明 B 子集的该细胞**被污染或情境不同**。

同步机制把「同一细胞的灵魂一致性」作为**一致性检查器**：当 GBR 包络更新时，要求同一细胞在 ≥2 个子集上包络参数在 ε-球内；否则，**冻结该细胞的所有包络**，并增大该细胞的 σ 膨胀。

**形式化雏形**：

```
细胞 κ 的灵魂集合 {E_κ^(i)}：i ∈ valid_subsets(κ)  
一致性：dist(E_κ^(i), E_κ^(j)) = ||μ_κ^(i) - μ_κ^(j)||_Σ + ||Σ_κ^(i) - Σ_κ^(j)||_F  
若 min_{i≠j} dist < ε_consensus → κ 健康；否则 κ_latched = True  
latch 机制：σ_κ ← 2·σ_κ、禁用该细胞更新、仅用全局先验 η_glob
```

**复杂度**：细胞数 ≤80，子集 M≤5，O(|K|·M²) ≤ 2000，忽略不计。

### 灵感 3「容错」→ 数据镜像容错验证

**直觉**：包络的「外部锚」是 F60 探针的物理锚；但探针受 F60 预算限制。数据集镜像提供另一个「外部锚」：**不同子集的包络本质上是相互独立的经验验证**：如果子集 A 完整接受共模漂移，而子集 B（数据来源时间隔离、策略差异大），则 B 的包络仍然报警——这构成了「不同时间/策略/物体下同一任务的**分布式容错**」。

容错机制：包络更新只有在**镜像共识**下才触发；若镜像中**半数以上**子集的该细胞处于健康状态，才允许更新；否则，触发「全局共模闩锁」+ σ 膨胀 + 探针锚重置。

**形式化雏形**：

```
mirror_health(κ) = (1/|valid_subsets|) Σ_i 1_{d²_M^(i) ≤ χ²_{d,0.99}}
若 mirror_health(κ) ≥ 0.5：更新通过（2 镜像共识）；
若 0.25 < mirror_health(κ) < 0.5：σ_κ ← 1.5·σ_κ、b̂_κ 重置；
若 mirror_health(κ) ≤ 0.25：触发全局共模闩锁 (G=10 事件)、p_safe ← 0.01
```

**复杂度**：同灵魂同步，O(|K|·M)。

## 2. 统一命题（SC2M-18 / TEMPO-CUE-v12 / UniBot-V12-SGCT）

$$\boxed{\text{三层检错} \xrightarrow{\ \text{SGT 细胞下沉}\ } \text{技能条件签名} \xrightarrow{\ \text{灵魂同步}\ } \text{数据集镜像容错} \xrightarrow{\ \text{GBR 基线}\ } \text{三模共识健康}}$$

七句话：**数据集层面**：将全息录制数据划分为 M=5 个子集（场景/策略/物体分布异构），每个子集维护独立的 SSM 包络，实现「灵魂」层面的健康分布多模视角；**灵魂同步层**：同一细胞 κ 的包络在不同子集上的 μ, Σ 必须 ε 一致，偏离即判定为该子集污染；**容错层**：镜像共识投票（≥2 镜像同意才能更新包络），实现数据级别的分布式容错，抵御同步攻击；**检错层**：层 1 互证 Def 37、层 2 SSM 包络、层 3 探针，三层盲区不变；**签名层**：Σ 学得跨通道相关，共模 CUSUM 捕获漂移；**校准层**：SGT 三层收缩；**安全层**：SGL σ 膨胀 κ_env=1.5，镜像投票扩项；**交付**UniBot-V12-SGCT（统一单模型系统第十二版 + 数据集容错 + 灵魂同步），推理期零额外计算，M=5 子集的并行离线投票不阻塞主环；最大风险从「包络自指污染循环」迁移为「数据集镜像间的格局博弈失衡」。

## 3. 组件设计（继承 + 本轮增量）

| 组件 | 动机 | 一句话设计 | 资源（增量） |
|---|---|---|---|
| P-42 DGC-DI 分布式共识索引 | B40、R-T61 | 数据集划分为 M=5 子集（场景/策略/物体），每个子集独立维护 SSM 包络 E_κ^(i)；聚合向量化告警信号 v_i 投票决定全局健康状态，w_i 动态信任权重传递不确定度 | 0.2 人周 + 0 GPU |
| P-43 灵魂同步检查器 | R-T61 | 同一细胞 κ 的包络在子集间 μ/Σ ε 一致；不一致 → 锁定该细胞、σ 膨胀 2 倍、禁用更新 | 0.1 人周 |
| P-44 镜像容错验证 | R-T61、R-T63 | 镜像共识投票：mirror_health(κ) ≥ 0.5 才能更新；20%~50% 区间 → σ 1.5 膨胀；<20% → 全局闩锁 | 0.2 人周 |
| P-36'' MSCI 五层接入 | B37 | 保留层 1；层 2/3告警并入 SGL；镜像投票结果作为额外触发信号 | 0.05 人周 |
| P-45 细胞聚类简化 | R-T62 | KL 重叠 + Mahalanobis 自动合并相似细胞，控制 |K|×|A| 规模 | 0.3 人周 |

**零等价回退链扩展**：新增「镜像失效」分支——若数据集镜像不可用（子集故障），系统退回「单镜像保守模式」：σ κ ← 2·σ κ，禁用该子集投票，仅用剩余子集共识；若镜像 <2，退回 SC2M-17 单模型模式。

## 4. 风险表（继承 + 升级）

| 编号 | 继承 | 风险 | 缓解 | 回退 |
|---|---|---|---|---|
| R-T1–R-T65 | 同 SC2M-17 | 同前 | 继承 | 继承 |
| R-T66 | 新 | **镜像失衡**：子集划分不均衡 → 统计权威子集占据上风；或攻击者针对少数子集同步投毒 | 动态子集重划分（滚动窗口、聚类自适应）+ 镜像健康度权重平滑 | 退回单子集保守模式 |
| R-T67 | 新 | **灵魂同步误判**：场景差异导致本应不同细胞被误判为不一致 | 细胞协变量声明（情境嵌入 m̂, a, scene_ont），KL 门阈值自适应调节 | 关闭灵魂同步、仅用镜像共识 |
| R-T68 | 新 | **数据集碎片化**：子集间样本不匹配导致高方差 | 聚类合并近邻细胞 + 三层收缩借样 | 退回任务类索引 |

## 5. 本轮最大风险

**一句话**：灵魂同步和镜像容错都依赖「子集间的健康一致性假设」——若攻击者精准识别子集划分的脆弱点（如同时在高流量、低噪声的子集投毒），或子集划分本身引入偏差（场景分布导致部分子集的细胞本就偏差），则「投票」机制可能误判为「共模漂移」，导致误报的全局闩锁或误不报的包络污染；唯一硬锚仍是 F60 探针的物理锚，但受预算限制，对「缓慢、精准的滑雏漂移」的检出仍存风险。

<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V2-RL1 产物：SC2M-18（TEMPO-CUE-v12 / UniBot-V12-SGCT）完整算法设计

## 1. 算法名称
**TEMPO-CUE-v12**：Task-conditioned Multi-fidelity Evaluation with **T**ool **O**racle, **M**ulti-Sensor **C**ollaborative **G**eneralization with Distributed **D**ataset **I**nvestigation, **G**olden-**B**aseline **R**eplay & **D**istributed **I**nconsistency；发布名 **UniBot-V12-SGCT**（统一单模型系统第十二版 + 数据集容错 + 灵魂同步）。

继承 SC2M-17（TEMPO-CUE-v11 / UniBot-V12-SGB）全部资产：三层检错金字塔、SGT 细胞下沉、GBR 包络+孪生 CI；新增 **DGC-DI 分布式共识索引、灵魂同步检查器、镜像容错验证** 三个模块 + **P-36'' MSCI 五层接入**。

## 2. 符号定义（新增，继承符号同 SC2M-17）

| 符号 | 含义 | 维度/域 |
|---|---|---|
| M | 子集数量（子集划分度） | 整数，5 |
| D^(i) | 子集 i 的数据子集 | — |
| E_κ^(i) | 子集 i 的细胞 κ 包络 | = {μ_κ^(i), Σ_κ^(i), 带, ver, lock} |
| v_i | 子集 i 的告警向量 | R^3：{d²_M, S_cm, probe_status} |
| V | 聚合投票信号 | R^3：V = (1/M) Σ_i v_i |
| w_i | 子集 i 的动态信任权重 | w_i = exp(-λ·|v_i - V|) |
| σ_enhanced | 增强后不确定度 | σ_hat · sqrt(Σ w_i²) / (Σ w_i)² |
| dist(E_κ^(i), E_κ^(j)) | 灵魂一致性距离 | ||μ_κ^(i) - μ_κ^(j)||_Σ + ||Σ_κ^(i) - Σ_κ^(j)||_F |
| mirror_health(κ) | 镜像健康率 | (1/|valid_subsets|) Σ_i 1_{d²_M^(i) ≤ χ²_{d,0.99}} |
| ε_consensus | 灵魂一致性阈值 | 0.05（经验标定） |

## 3. 形式化定义

### 定义 48（DGC-DI 分布式共识索引）
```
数据集划分：D = {D^(i)}_{i=1..M}（M=5），划分方式：场景 S_m、策略 π_n、物体类型 o_p 交叉笛卡尔
子集包络：E_κ^(i) = {μ_κ^(i), Σ_κ^(i), [μ±3·MAD], version, lock} 维护于子集 i 中
告警向量：v_i = [d²_M, S_cm, probe_status]_i ∈ R³
投票聚合：V = (1/M) Σ_i v_i
若 ||V - μ_healthy|| > δ 或 d²_M_V > χ²_{3M,0.01} → 全局健康告警（全链路闩锁）
可信度传递：w_i = exp(-λ·|v_i - V|)，λ=1.0；σ_enhanced = σ_hat · sqrt(Σ w_i²) / (Σ w_i)²
```

### 定义 49（灵魂同步检查器）
```
同一细胞灵魂集合：{E_κ^(i)}_{i∈valid(κ)}
一致性距离：dist(E_κ^(i), E_κ^(j)) = ||μ_κ^(i) - μ_κ^(j)||_{Σ_f} + 0.5·||Σ_κ^(i) - Σ_κ^(j)||_F
  其中 Σ_f = (Σ_κ^(i) + Σ_κ^(j))/2 为幂平均协方差矩阵
灵魂锁定判据：
  若 min_{i≠j} dist < ε_consensus → κ 健康，允许更新；
  否则 κ_latched = True，σ_κ ← 2·σ_κ，禁用 E_κ^(i) 更新，仅用 η_glob 退化
灵魂同步开关：sym_sync_en = True/False，可热禁
```

### 定义 50（镜像容错验证）
```
镜像健康率：mirror_health(κ) = (1/|valid_subsets(κ)|) Σ_i 1_{d²_M^(i) ≤ χ²_{d,0.99}}
容错决策：
  mirror_health(κ) ≥ 0.5 → 包络更新通过（2 镜像共识）；
  0.25 < mirror_health(κ) < 0.5 → σ_κ ← 1.5·σ_κ，b̂_κ 重置；
  mirror_health(κ) ≤ 0.25 → 触发全局共模闩锁 G=10 事件，p_safe ← 0.01
镜像失效处理：若有效子集 <2，退回「单镜像保守模式」σ_κ ← 2·σ_κ，仅用剩余子集共识
```

### 定义 51（五层 MSCI 接入）
```
层 1：Def 37 原样（留一新息、三态状态机、b̂ 追踪）
层 2：Def 42+43 SSM 联合签名模型
层 3：Def 44 探针告警
层 4：DGC-DI 投票聚合（V）作为额外共识信号
层 5：镜像容错投票（mirror_health）
告警聚合：任一层告警 OR (层 4+层 5 联合) → 闩锁触发
```

## 4. 算法步骤（伪代码）

### 任务环（10Hz，v12 增量三处）
```python
def task_loop_v12():
    D, QM = read_depth_aligned()
    phi_depth, H_map, normals, afford = dgm_forward(D)
    P_sub = voxel_subsample(D, res=0.02, n_max=300)
    ood_class = attribute_ood(d_rgb, d_depth)
    xi, f_joint, force_cons, E_pct, bam_ood = bam_step_projected_rls()
    omega_flow = flow_quality_gate(recon_err)
    tau_eff, eta_eff = terrain_and_check(phi_rgb, phi_tactile, d_depth)

    msci = msci_read()
    cells = sgt_bind(plan_draft, scene_ont)                    # P-45 细胞聚类简化
    eta_ka = {c: sgt_get(c) for c in cells}
    if probe_due(episode_step, anchor_budget):
        probe_ok, alpha_hat, beta_hat = standards_probe_2pt()
        gbr_probe_update(alpha_hat, beta_hat)
    
    Pi, budget = planner_task_distilled(lang_emb, scene_ont, M_adj, is_sparse_prime,
                                        beta_verify, xi, gamma_est, Q_obs_val, E_budget,
                                        p_safe_cap=msci.p_safe, eta=eta_ka, ood_class, gq)
    for op in Pi:
        op_m = mobile_primitive_plan_v10(op, H_map, P_sub, tau_eff, E_budget, ood_class)
        if op_m.type in ("grasp", "insert", "place"):
            c = build_condition(lang_emb, scene_ont, phi_fused, op_emb(op), E_pct, ood_class)
            chunk = vfa_sample(v_theta, c, warm_start=prev_chunk_tail)
            op_m.action_chunk = chunk if vfa_gate(chunk, gops_nominal(op),
                                                 omega_flow, QM, ood_class) else gops_nominal(op)
        mobile_queue.append(op_m)
    skill_queue.push(mobile_queue, budget)
```

### 数据集镜像初始化（离线）
```python
def init_dataset_mirrors():
    M = 5
    for i in range(M):
        subset_data = build_subset(i)  # 场景/策略/物体划分
        subsets[i] = create_ssm_envelope(subset_data)
    return subsets, envelopes
```

### 验证管线 v12（50Hz，事件驱动）
```python
def verification_event_v12(op_mobile, cell, mirrors):
    s = {}
    if op_mobile.type == "grasp" and base_stationary(min_frames=2) and QM >= 0.6:
        s["geo"] = p_succ(depth_differencing(D_pre, D_post, T_odom))
    s["tac"] = tactile_score(F_profile, F_min, F_max, eta_cell)
    s["trq"] = trq_signature(tau_window_0p5s, b_hat_tau, eta_cell)
    
    trigger_ext = (msci.consensus_disagree() or n_avail_phys(msci) < 2
                   or msci.latched or is_sparse_prime > 0.5 
                   or gbr.latched or dgc.v_alarm)  # 层 4 投票告警
    
    s["ext"] = toc_verify(...) if trigger_ext else None

    for j in ("geo", "ext", "tac", "trq"):
        if s[j] is None: continue
        msci.innovation_test(j, clip(s[j] - msci.b[j], 0, 1))

    x = signature_vector(s, trq_stats, cell)
    d2m = mahalanobis(x, gbr.env[cell])
    gbr.cusum_update(cm_score(x, gbr.env[cell]))
    warn = (d2m > gbr.band[cell]) or gbr.warn
    
    # 灵魂同步检查
    if sym_sync_en:
        for m in mirrors:
            d2m_m = mahalanobis(x, m.env[cell])
            if d2m_m > chi2_d:
                m.v[1] += 1  # CUSUM 计数
            else:
                m.v[1] = max(0, m.v[1] - 0.5)
        # 聚合投票
        V = np.mean([m.v for m in mirrors], axis=0)
        weights = [np.exp(-lam * np.linalg.norm(m.v - V)) for m in mirrors]
        sigma_enhanced = gbr.sigma * np.sqrt(sum(w**2 for w in weights)) / sum(weights)**2
        dgc.v_alarm = np.linalg.norm(V) > chi2_3d  # 3M 维投票
    
    # 镜像容错
    mirror_health = sum(1 for m in mirrors if m.is_healthy(cell)) / len(mirrors)
    gbr.mirror_latch = (mirror_health < 0.25)
    if 0.25 <= mirror_health < 0.5:
        gbr.sigma = 1.5 * gbr.sigma
    
    alarm = (d2m > CHI2_D_99) or gbr.cusum_alarm or gbr.probe_alarm or gbr.v_alarm or gbr.mirror_latch
    if alarm: common_mode_latch(G=5 if not gbr.v_alarm and not gbr.mirror_latch else 10)
    
    if envelope_gate_pass(s, msci, gbr, probe_ok):
        if dgc.v_alarm: 
            for m in mirrors: m.rollback()  # 镜像回滚
        else:
            gbr.env[cell].robust_update(x)

    sigma_for_fusion = sigma_infl if warn else sigma_enhanced if sym_sync_en else gbr.sigma
    p_hat = simplex_fuse_credited(s, msci.c, msci.m, prior=(beta_eff, gamma_eff, delta_geo))
    p_safe = lcb(p_hat, sigma_for_fusion, z_alpha=1.64)
    
    update_verify(op_mobile, p_hat * (1 - ux.uncertainty_bud))
    if p_safe < op_mobile.safe * eta_eff * xi or msci.survival_mode or gbr.survival:
        return LOCAL_REPLAN
    if chunk_dev_monitor() > tau_dev: return CHUNK_TRUNCATE_AND_FALLBACK
    return DONE
```

## 5. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| DGC-DI 子集投票 | 事件级 O(M·d²)=320 乘加 | O(M·d)=40 | M=5，≤0.2ms/事件 |
| 灵魂同步检查 | O(M) 每细胞 | O(1) | 每细胞 M=5 个包络 |
| 镜像容错 | O(M) | O(1) | — |
| 五层 MSCI 聚合 | O(1) | O(1) | — |
| **任务环** | **+0.1ms** | **+0.2MB** | 细胞聚类简化 |
| **关节环** | **零改动** | — | 纪律不变 |

## 6. 正确性论证

**假设声明**：(A4'') 子集间健康分布应一致（跨子集的情境差异被协变量 m̂, a, scene_ont 控制）；(A5'') M 个子集至少有 2 个独立；(A7') 情境不变性：细胞 κ 的签名分布随情境变化 <= ε_consensus。

**命题 16（灵魂同步一致性）**：若镜像健康且情境控制有效，子集间 μ_κ, Σ_κ 均匀收敛至真实健康分布；偏离 >= ε_consensus 时必然包含子集故障或情境漂移，κ_latched 触发；证毕：子集经验分布一致性收敛（SLLN）+协变量控制。

**命题 17（镜像投票容错）**：若 ≤ floor(M/2) 子集被攻击，mirror_health(κ) ≤ 0.5，触发σ膨胀或闩锁；若 ≥2 子集健康，投票通过；证毕：多数子集共识 + 统计下界。

## 7. 实验设计（MDE E79–E84）

| 编号 | 实验 | 目标 |
|---|---|---|
| E79 | **镜像失衡攻击**：同步攻击 M=5 子集的 30% → 触发误报率 | 验证灵魂同步误判风险 |
| E80 | **灵魂同步误判**：场景差异导致本应不同细胞被误判 | 验证协变量控制 |
| E81 | **镜像容错恢复**：部分子集投毒 → 体系在 2 镜像内恢复 | 验证容错鲁棒性 |
| E82 | **子集划分敏感性**：不同划分方式对体系行为的影响 | 验证划分稳健性 |
| E83 | **端到端容错**：6 重扰动 + 镜像失衡 → vs V12-SGB | 全链路验证 |
| E84 | **动态子集更新**：滚动窗口下镜像自适应重新划分 | 长期运行验证 |

## 8. 版本一致性

| 元件 | 版本 Hash | 变更 |
|---|---|---|
| 参数集 | UniBot-V12-SGCT 基础 | 镜像子集划分哈希 |
| DGC-DI | 新建 | M=5 子集分布式共识 |
| 灵魂同步 | 新建 | μ/Σ 一致性检查 |
| 镜像容错 | 新建 | mirror_health 投票 |
| MSCI | 修订 | 五层聚合，层 4/5 信号 |

## 9. 本轮最大风险

**一句话**：灵魂同步和镜像容错都依赖「子集间的健康一致性假设」——若攻击者精准识别子集划分的脆弱点（如同时在高流量、低噪声的子集投毒），或子集划分本身引入偏差（场景分布导致部分子集的细胞本就偏差），则「投票」机制可能误判为「共模漂移」，导致误报的全局闩锁或误不报的包络污染；唯一硬锚仍是 F60 探针的物理锚，但受预算限制，对「缓慢、精准的滑雏漂移」的检出仍存风险。

<!-- ARTIFACT:END -->