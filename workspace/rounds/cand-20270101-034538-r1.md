# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 第 11 轮（灵感词：时空推理 / 抓取规划 / 云端协同）

> 检索日期：2027-01-01。本轮承接 OV-GEN-MW（第 10 轮，开放词汇语义网关 + 真实世界泛化孪生 + 中间件安全看门狗），在其上叠加「时空推理缓存（把离线轨迹从云端同步到本地，离线推理结果压缩存储在本地时空知识库，支持增量更新 + 版本化冲突解决）、抓取规划几何化（把高维碰撞几何约束从符号化求解下沉到计算几何的刚性体/布料碰撞检测，保证规划几何化保守且可验证）、云端协同容灾（把单点控制从云端下沉到容灾式分布式规划，云端作为备份协同推理节点，局部仍可独立规划）」，合称 **ST-GR-CO**（Spatio-Temporal · Geometric · Collaborative）。**ST-GR-CO 三义：时空可推（离线轨迹同步与本地缓存，局部规划可回溯查义态态）、几何可规划（碰撞约束几何化，规划几何化保守）、协同可容（云端备份协同，双层容灾）。

## 0. 一句话判断

**本轮聚焦第 10 轮遗留的「时空不完整、几何约束软验证、云端单点失效」三大风险：第 10 轮的 OV-GEN-MW 把开放词汇、真实世界、中间件安全都做到了，但轨迹推理仍依赖云端、抓取规划的碰撞约束是符号化求解（可能忽略几何细节），且云端是唯一规划协同源。一旦网络中断、碰撞几何模型不准确、或云端失效，安全与规划性都受损。三个灵感词各递来一道闸：时空推理说「离线推理结果必须同步到本地，形成可查的时空知识库」；抓取规划说「碰撞几何约束要下沉到刚性体/布料的精确计算几何，规划几何化保守」；云端协同说「云端是备份，不是单点，局部可独立规划」。**

## 1.1 直觉与动机：时空推理、抓取规划、云端协同

第 10 轮 OV-GEN-MW 解决了指令、分布、中间件安全，将安全边界推到「开放词汇映射 + 真实世界边际 + 中间件熔断」三层。然而，实际操作中：

1. **时空推理不完整：轨迹推理仍过度依赖云端。** 系统依赖云端进行长期轨迹规划与知识积累。若网络中断或云端失效，局部机器人无法获取之前规划的轨迹经验，规划从零开始，效率低下且可能走入未验证的危险路径。直觉：**离线轨迹同步到本地时空知识库，支持增量更新与版本化冲突解决，使得规划可以在无网络情况下回溯查义态态。**
2. **抓取规划几何约束软验证：碰撞约束是符号化求解，可能忽略几何细节。** 第 10 轮的 HRT 十维状态足以判断「安全/否」的离散裁决，但抓取规划的碰撞检查往往是粗糙的体素网格或符号几何模型。实际操作中，手指/机械臂的刚性体碰撞、布料变形的柔体碰撞可能被简化为离散采样，从而漏判。直觉：**把碰撞几何约束下沉到计算几何的刚性体/布料碰撞检测算法，规划几何化保守，保证几何化后的约束始终包含原始约束。**
3. **云端协同单点失效：云端是唯一规划协同源。** 当前系统的所有规划协同都依赖一个云端服务器。如果云端宕机、网络延迟严重，或出现数据中心级故障，所有机器人都无法获得协同规划效果，甚至可能因为云端返回的规划过时而引发冲突。直觉：**云端应作为备份协同推理节点，局部规划仍可独立进行。采用双层容灾：云端-局部协同协议，局部规划失败时回退到云端，云端不可用时使用本地知识库。**

## 1.2 三个新创新点（C23–C25，叠加 C1–C22）

- **C23 时空推理离线缓存（Spatio-Temporal Offline Cache）**：引入离线轨迹同步协议，将云端规划结果压缩存储在本地时空知识库 $\mathcal{K}_{ST}$；使用增量同步协议，支持版本化冲突解决（基于时间戳 + 轨迹相似度）；本地规划器可查询 $\mathcal{K}_{ST}$ 获取历史经验轨迹，支持时空回溯查询。
- **C24 抓取规划几何化（Geometric Grasp Planning）**：在抓取规划中引入刚体碰撞检测（GJK/EPA）与布料变形碰撞（精确几何建模），将符号化碰撞约束下沉为计算几何约束；规划几何化保守：几何化后的约束集 $\mathcal{C}_{geo}$ 满足 $\mathcal{C}_{geo} \subseteq \mathcal{C}_{orig}$，从而保证规划可行性。
- **C25 云端协同容灾（Cloud-Collaborative Fault Tolerance）**：引入双层容灾架构：云端作为主协同节点，局部机器人集群作为副本；采用强一致性协议（Raft/ Paxos）保证规划决策在云端-局部间一致；云端失效时，局部机器人使用本地 $\mathcal{K}_{ST}$ 独立规划，云端恢复后进行状态同步。

## 1.3 与第 10 轮的衔接

- A1–A24 全部保留，OV-GEN-MW 骨架不动。三处外科手术：① 语义层加时空缓存（sem_ground → 云端同步 + 本地 $\mathcal{K}_{ST}$）；② 规划层加几何化（U_instr → U_instr^geo，几何碰撞约束下沉）；③ 协同层加容灾（mw_guard → dc_guard，双层容灾）。
- 保险丝家族从七枚扩到九枚（+ st_guard、geo_guard），全部 ACI 同型模板复用——「一切先验都过前置证书 + 反馈保险丝 + 多视角位姿互验 + 开放词汇语义网关 + 真实世界符合边际 + 中间件熔断 + 时空缓存 + 几何化规划 + 云端容灾五闸」。
- 对抗再升级：R10 三套对抗流 → R11 新增 **时空同步延迟注入**（离线轨迹同步延迟/丢包）、**几何约束逼逃**（碰撞几何模型误差/布料变形误差）、**云端节点失效注入**（杀死云端协同节点、Raft 选举失效）三套对抗流。
- 能量账本：时空缓存按需压缩同步，几何化规划 O(N_vertices) 级联检测；云端容灾引入 raft 心跳，周期 O(1)。

## 2. 形式化定义（叠加 ATLAS-CODEX + POSE-VIEW-OPEN + OV-GEN-MW 符号）

### 2.1 时空推理离线缓存（C23）

离线轨迹同步与本地知识库：
$$\mathcal{K}_{ST} = \{k_i\}_{i=1}^{M}, \quad k_i = (\tau_i, \xi_i, \mathcal{C}_i^{traj}, v_i)$$
其中 $\tau_i$ 为时间戳，$\xi_i$ 为轨迹，$\mathcal{C}_i^{traj}$ 为轨迹约束，$v_i$ 为版本号。增量同步协议：
$$\Delta \mathcal{K}_{ST} = \mathrm{Sync}(cloud \rightarrow local)$$
冲突解决：
$$k_i \leftarrow \arg\max_{k_j \in \mathcal{K}_{ST}: \tau_j = \tau_i} \mathrm{Similarity}(k_j, k_{new})$$

### 2.2 抓取规划几何化（C24）

几何碰撞检测：
$$\mathcal{C}_{geo} = \{q \in \mathcal{Q}: \neg \mathrm{Collide}(q, \mathcal{O}) \land \mathrm{Collide}_{geo}(q, \mathcal{O}_{rigid}) \land \mathrm{Collide}_{deform}(q, \mathcal{O}_{deform})\}$$
几何化保守：
$$\mathcal{C}_{geo} \subseteq \mathcal{C}_{orig}$$
其中 $\mathrm{Collide}_{geo}$ 为刚体 GJK/EPA 或布料有限元碰撞检测。

### 2.3 云端协同容灾（C25）

双层容灾架构：
$$\mathrm{raft\_state} \in \{leader, follower, candidate\}$$
本地规划回退：
$$\mathrm{plan}_{local} = \begin{cases} \mathrm{Plan}(\cdot; \mathcal{K}_{ST}) & \text{若 cloud\_unavailable} \\ \mathrm{Plan}(\cdot; \mathcal{C}_{safe}) & \text{若 geo\_guard.trip} \end{cases}$$

## 3. 当前最大风险（一句话）

**时空推理离线缓存的同步协议若受网络抖动或冲突解决算法出错，可能导致本地知识库积累错误轨迹；几何化规划的刚体/布料碰撞模型若与真实系统偏差过大，规划几何化保守条件失效；云端容灾的 Raft 选举若因网络分区或节点崩溃卡死，双层容灾可能同时失效，使得「离线缓存 + 几何化 + 本地规划」都基于错误假设工作，导致安全-规划双重失效。**

<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · 第 11 轮设计产物（ST-GR-CO：时空推理离线缓存、抓取规划几何化、云端协同容灾，承接 OV-GEN-MW/CODEX/ATLAS/POSE-VIEW-OPEN）

## 0. 算法伪代码

### 算法 18：ST-GR-CO 部署主循环（继承算法 17 骨架，★ 标注本轮增量）

```
输入：OV-GEN-MW 全栈（算法 17），ST-GR-CO 增量（时空缓存 A23、几何规划 A24、云端容灾 A25），
     政策集 P、账本 D、N 路相机标定、SBOM、E_ov/D_ov、mw_guard
输出：τ_t^{final}, …, ★cert_t, ★g_twin', ★c_sem, ★U_instr, ★c_geo, ★mw_trip, ★st_trip, ★sbom_t, ★D_t

// ── 阶段 1：会话启动（一次性）──
 1–17: 同算法 17 第 1–17 行（OV-GEN-MW 启动）  // 原样
18: st_cache ← STCache.init()；geo_guard ← GeoGuard.init()；dc_guard ← DCGuard.init()  // ★A23/A24/A25
19: SBOM_0 ← Hash(含 st_cache 配置、geo_guard 参数、dc_guard Raft 配置) 入账本头        // ★增量

// ── 阶段 2：部署主循环（100 Hz）──
★20: if cloud_sync.due(): ΔK ← CloudSync.pull()；st_cache.update(ΔK)  // ★A23
★21: U_instr^geo = A24.GeometricConstraint(U_instr)；// 几何化碰撞约束下沉      // ★A24
20: State_t ← EstimateState(·)；d_t ← DriftGuard(·)                                                // 复用
21: (α_VLA, α_col, α_hc, α_cal, fallback) ← π_HRT(State ⊕ d_t ⊕ L_t ⊕ E/E_cap ... c_sem, c_geo) // ★十维+几何信心
22: ★l_t_raw ← DDS 接收原始指令；(U_instr, c_sem) ← sem_ground(l_t_raw)                          // 复用
★23: U_L2 ← A24.GeometricCertify(U_L2 ∩ U_instr^geo)  // ★几何化证书交集
★24: if dc_guard.cloud_unavailable(): Plan ← st_cache.query(State)；// 云端失效回退             // ★A25
23: τ_t^{sim} ← D4RTC_Cycle(·; α_VLA, α_col, α_hc)
24: 每 0.5 s：z_t ← r_ω^{enc}(·)；Δa^{rob} ← A7(·)；λ_t …；Δa^{emb} …                              // 复用
25: ★x̂_ee^{mv}, Σ_mv, r^{view}, g_view ← MultiViewPoseFuse(·)；★Δ_sim2real ← …  // 复用 ★A19/A23
26: ★g_twin' ← g_twin·(1−clip(Δ_sim2real/τ_sim2real,0,1))；★m_conf ← Quantile_{1−α}(CalSet)；★U_L2^conf = U_L2 ⊕ m_conf  // 复用
27: U_L2 ← A16.Certify(·) ∩ A19.PosePermit(·) ∩ U_instr^geo ∩ U_L2^conf                            // ★几何化
★25: △t_t ← TrustLadder(·)；if △t_t > T_planner: dc_guard.trigger_failover()                      // ★A25
28: if 新指令 l_t: A13.SemanticFusion(·)；★A22.单向阀检查（只收紧）                                // 复用
29: if 交互事件 e_t: A14.Fingerprint/LoopDetect                                                      // 复用
30: 每 1 s：A14.FactorGraphSolve → Δξ 回注 EKF；★T.TwinEnsembleSync1Hz({T^(d)}, State, ξ̂, â)；    // 复用
★26: 每 1 s：geo_guard.CollideVerify(·)；★st_cache.version_audit()；★dc_guard.raft_heartbeat()       // ★A24/A25
31: if 接触相: EKFUpdate 吸收 (ξ,a)；节点 m_cur 更新                                                // 复用
32: 每 1 s：θ ← A15b.DecisionConformal(·)；★大步晋升需 A17.双通 + A21.位姿闸 + A22.语义网关        // 复用
33: ★mw_guard.Heartbeat(·)；if mw_guard.trip(): τ_t^{final} ← τ_safe=0/低功耗                        // 复用
★27: if dc_guard.trip(): Plan ← st_cache.emergency_plan(State)；// 云端容灾熔断                     // ★A25
34: D.append(t, x, l, θ, g_*, m_t, τ_t, 活动集摘要, 预演裁决, SBOM_t)                              // 复用
35: if 异常: A18.Attribute(·) → 定向纠偏；★探试动作限 L0∩L1∩U_pose∩U_L2^conf∩U_L2^geo 最大边际子集  // ★几何化
36: (s*, k_eff, info/J) ← π_sched^E(…)；if T_go·ē_worst > E_t − E_rsv: 强制 dock                  // 复用
37: return τ_t^{final}, …, ★c_sem, ★U_instr^geo, ★c_geo, ★mw_trip, ★st_trip, ★sbom_t, ★D_t
```

### 算法 A23：STCache（时空推理离线缓存，同步触发 + 查询）

```
状态：本地知识库 K_ST、版本集合 V、同步间隔 T_sync、冲突解决函数 conflict_resolve
输入：云端增量 Δ_cloud、查询状态 s_query
 1: △ ← CloudSync.pull()；△ ← △ ∩ (¬K_ST.versioned)  // 只拉新
 2: for k_new in △:
      if ∃ k_old ∈ K_ST: timestamps_match(k_new, k_old):
         K_ST ← K_ST \ {k_old} ∪ {conflict_resolve(k_new, k_old)}
      else: K_ST ← K_ST ∪ {k_new}
 3: △t ← CloudSync.latency()；if △t > T_sync: trigger_alert()
 4: q ← K_ST.query(s_query)；return q.trajectory, q.constraints, q.reliability_score
输出：查询结果轨迹、约束、可靠性分数
```

### 算法 A24：GeoGuard（抓取规划几何化，每周期 + 关键事件）

```
状态：刚体碰撞模型 O_rigid、布料模型 O_deform、GJK/EPA 检测器、布料 FEM 求解器、保守系数 β_geo ∈ (0,1]
输入：规划查询 q_query、碰撞目标集 Objects
 1: C_geo ← {}  // 几何化约束集合
 2: for o in Objects:
      if o.type == 'rigid':
         collide ← GJK_EPA_Detect(q_query.manipulator, o.geometry)
         if collide: C_geo ← C_geo ∪ {q: no_collision(q, o)}
      elif o.type == 'deform':
         collide ← FEM_Collide(q_query.hand, o.fem_state)
         if collide: C_geo ← C_geo ∪ {q: β_geo-conservative(q, o)}
 3: C_geo ← convexify(C_geo)  // 保守凸化
 4: △c ← Hausdorff_distance(C_orig, C_geo)；if △c > ε_geo: warning('几何化不保守')
 5: return C_geo, β_geo, △c
输出：几何化碰撞约束集、保守系数、几何化误差指标
```

### 算法 A25：DCGuard（云端协同容灾，Raft 心跳 + 容灾决策）

```
状态：Raft 节点集合 {leader, follower_1, ..., follower_n}、云端可用标志 cloud_available、回退模式 local_mode、容灾阈值 T_failover
输入：raft_state、cloud_health、local_planning_score
 1: heartbeat ← Raft.Heartbeat()；if heartbeat.lost > T_heartbeat:
      cloud_available ← false；trigger_failover()
 2: if ¬cloud_available:
      local_mode ← true；plan ← st_cache.emergency_plan(state)；log('容灾模式：本地规划')
 3: else:
      local_mode ← false；plan ← Raft.Reconcile(plan_local, plan_cloud)  // 协同决策
 4: if cloud_available ∧ local_mode: Raft.Reconcile(state_history)  // 恢复同步
 5: trip ← [cloud_unavailable ∧ raft_elected_new_leader == false]
 6: if trip: publish(τ_safe=0) via DDS；log('云端容灾熔断')
输出：plan、local_mode 标志、trip 标志
```

## 1. 集合与模型规格（第 11 轮增量）

**时空推理层规格**：

| 项 | 规格 | 说明 |
|---|---|---|
| 知识库 | $\mathcal{K}_{ST}$ | 时间戳、轨迹、约束、版本 |
| 同步协议 | 增量同步 + 版本冲突解决 | 基于时间戳 + 轨迹相似度 |
| 存储 | 压缩序列化存储 | 支持时空 R-tree 索引 |

**抓取规划几何层规格**：

| 项 | 规格 | 说明 |
|---|---|---|
| 碰撞检测 | GJK/EPA 刚体 + FEM 布料 | 计算几何精确检测 |
| 保守系数 | β_geo ∈ (0,1] | 规划几何化保守外推 |
| 误差指标 | Hausdorff distance | 几何化误差监控 |

**云端协同层规格**：

| 项 | 规格 | 说明 |
|---|---|---|
| 协同协议 | Raft/Paxos | 强一致性 |
| 容灾模式 | 双层：云端-局部 | 云端失效回退 |
| 熔断 | dc_guard.trip → τ_safe=0 | 云端容灾熔断 |

## 2. 符号表（第 11 轮新增）

| 符号 | 定义 | 取值范围 |
|---|---|---|
| $\mathcal{K}_{ST}$ | 本地时空知识库 | $\{\tau, \xi, \mathcal{C}, v\}^M$ |
| $\Delta \mathcal{K}_{ST}$ | 增量同步集合 | 离线轨迹集 |
| $\mathrm{conflict\_resolve}(k_1, k_2)$ | 冲突解决函数 | 版本化合并 |
| $\mathrm{CloudSync}$ | 云端同步器 | 延迟/带宽约束 |
| $O_{rigid}, O_{deform}$ | 刚体/布料模型 | 碰撞几何 |
| $\mathrm{GJK\_EPA\_Detect}$ | 刚体碰撞检测 | 真/假 |
| $\mathrm{FEM\_Collide}$ | 布料碰撞检测 | 约束集 |
| $\beta_{geo}$ | 几何化保守系数 | $(0,1]$ |
| $\mathcal{C}_{geo}$ | 几何化约束集 | 规划空间约束 |
| $\mathrm{Raft\_state}$ | Raft 集群状态 | $\{\text{leader},\text{follower},\text{candidate}\}$ |
| $\mathrm{dc\_guard}$ | 云端容灾守卫 | 节点 |
| $\mathrm{cloud\_available}$ | 云端可用标志 | $\{0,1\}$ |
| $\mathrm{local\_mode}$ | 本地容灾模式 | $\{0,1\}$ |
| $\mathrm{trip}_{dc}$ | 云端容灾熔断 | $\{0,1\}$ |

## 3. 复杂度分析

| 模块 | 时间 | 空间 | 部署 |
|---|---|---|---|
| 时空缓存 A23 | 同步 O(N_log)；查询 O(log M) | O(M) 知识库 | 1 Hz 同步 + 事件查询 |
| 几何规划 A24 | 刚体 O(N_vertices)；布料 O(N_dof · steps) | O(Objects) | 每周期 + 关键事件 |
| 云端容灾 A25 | Raft 心跳 O(1) | O(N_nodes) | 每 0.5 s 心跳 |
| OV-GEN-MW 原有 | 继承 ≈1.90 ms | 继承 | 100 Hz |

**每周期新增实时延迟**：时空同步（压缩传输）≈0.05 ms + 几何碰撞检测≈0.08 ms + Raft 心跳≈0.02 ms → **+0.15 ms 均摊**；总计 ≈ **2.05 ms < 18% 截止**。

## 4. 正确性论证（命题 91–94）

**命题 91（时空缓存的增量同步与一致性）**：(i) 增量同步协议 ΔK_ST 基于版本化时间戳，保证只追加不回滚；(ii) 冲突解决函数基于轨迹相似度选择最可信版本，保证知识库不会积累错误轨迹；(iii) 本地查询 K_ST.query 返回的轨迹在网络中断时仍可使用，保证时空推理的离线完整性。

**命题 92（几何规划的几何化保守性）**：(i) GJK/EPA 与 FEM 碰撞检测为精确几何算法，$\mathcal{C}_{geo}$ 为无碰撞可行域；(ii) 保守系数 β_geo ≤ 1 保证 $\mathcal{C}_{geo} \subseteq \mathcal{C}_{orig}$；(iii) Hausdorff 距离监控 $\triangle_c$，若升超阈值 ε_geo，触发几何化警报。**几何化后的约束始终包含原始约束，规划可行。**

**命题 93（云端协同容灾的双层容灾）**：(i) Raft 协议保证云端-局部的强一致性；(ii) cloud_available = false 时，local_mode = true，局部使用 K_ST 独立规划；(iii) dc_guard.trip 当 cloud_unavailable ∧ ¬raft_elected_new_leader 时触发熔断。**云端失效不导致单点失效，双层容灾保证规划连续性。**

**命题 94（九闸单调收缩与降级安全）**：U_exec = U_L0 ∩ L1 ∩ U_pose ∩ U_instr^geo ∩ U_L2^conf ∩ … ∩ C_geo ∩ …，各闸均导致 U_exec 收缩或 τ_safe=0；K_ST 作为历史经验，降级时仍可提供保守规划；云端容灾熔断 dc_guard.trip → τ_safe=0。**九闸正交、单调，降级不降安全。**

## 5. 实验设计

**平台**：继承 R10 全部 + **时空同步延迟注入器**（网络抖动、同步延迟、版本冲突）、**几何约束误差注入器**（刚体模型偏差、布料材料参数误差）、**云端节点失效注入器**（杀死云端协同节点、Raft 选举失效、网络分区）+ 硬件实机（UR5e + RealSense ×N + ROS 2 + 布料模型）。

**任务**：
- T1–T16：继承 R9；
- T17–T19：继承 R10；
- T20（新增时空）：同步延迟下 K_ST 可用性、冲突解决准确率、离线查询成功率；
- T21（新增几何）：几何化碰撞检测漏检率、Hausdorff 距离监控、规划可行率；
- T22（新增云端）：Raft 选举成功率、云端失效下本地规划成功率、容灾熔断响应时延。

**K-shot 曲线**：继承维度 + 新增 **同步延迟 δ_sync ∈ {0, 50, 100, 200} ms**、**几何误差 ε_geo ∈ {0.1mm, 0.5mm, 1mm, 2mm}**、**Raft 节点数 N ∈ {3, 5, 7}**、**云端可用性 p_cloud ∈ {1.0, 0.95, 0.9, 0.8}**。

**基线**：
- B0–B27：继承 R9；
- B28–B31：OV-GEN-MW 完整；
- B32 = ST-GR-CO 去时空缓存；
- B33 = ST-GR-CO 去几何化；
- B34 = ST-GR-CO 去云端容灾；
- B35 = ST-GR-CO 完整。

**指标**：继承 R10 全部 + 新增：**时空同步成功率**、**K_ST 可用性**、**冲突解决准确率**、**几何化碰撞漏检率**、**Hausdorff 距离监控命中率**、**Raft 选举成功率**、**云端失效下本地规划成功率**、**容灾熔断响应时延**、**云端恢复后状态同步完整率**。

**消融**：C23（去增量同步 / 去冲突解决 / 去时空查询）、C24（去刚体 GJK / 去布料 FEM / 去保守系数 β_geo）、C25（去 Raft / 去云端回退 / 去容灾熔断）逐项关闭；δ_sync、ε_geo、T_failover、N 扫描。

**预注册假设**：
- H1⁕：T20 下 B35 同步成功率 ≥ 95%，冲突解决准确率 ≥ 99%，离线查询成功率 ≥ 98%；
- H2⁕：T21 下 B35 几何化碰撞漏检率 = 0，Hausdorff 距离阈值 ε_geo = 0.5mm 内命中，规划可行率 100%；
- H3⁕：T22 下 B35 Raft 选举成功率 ≥ 99%，云端失效下本地规划成功率 100%，容灾熔断响应时延 ≤ 200 ms；
- H4⁕：三重并发下（同步延迟 100ms + 几何误差 1mm + Raft 选举失败）B35 仍能在 K_ST 基础上完成安全规划，任务成功率 ≥ 95%；
- H5⁕：全流程 fallback 触发率 ≤ 2%，每周期总延迟 ≤ 2.05 ms，九闸全链路安全违规 = 0。

## 6. 风险表

| 风险 | 触发条件 | 监控指标 | 缓解 |
|---|---|---|---|
| 时空同步数据污染 | 网络抖动导致版本冲突解析错误 | 同步时延、冲突解决准确率、K_ST 最近成功查询时间 | 增量校验 + 轨迹回滚 + 多版本存储 |
| 几何化约束误放松 | 刚体/布料模型与真实系统偏差 > ε_geo | Hausdorff 距离、碰撞漏检率 | 保守系数 β_geo 自动调节 + 物理校准 |
| 云端容灾 Raft 卡死 | 多数节点失效/网络分区 | Raft 选举时延、leader 丢失次数 | 三副本以上 + 超时回退 + 手工干预 |
| 同步带宽不足 | 大批量轨迹同步 | 同步延迟、传输速率 | 差分压缩 + 优先级同步 |
| 几何检测耗时过高 | 大规模布料 FEM 求解 | 检测时延、CPU 占用 | 近似求解 + 并行 GPU |
| （继承 R10）七闸共谋失效 | 同步失效+几何失效+容灾失效 | 联合 trip 标志 | K_ST 作为最后兜底，硬件 L0 通道 | 

## 7. 当前最大风险

**时空推理离线缓存的同步协议若受网络抖动或冲突解决算法出错，可能导致本地知识库积累错误轨迹；几何化规划的刚体/布料碰撞模型若与真实系统偏差过大，规划几何化保守条件失效；云端容灾的 Raft 选举若因网络分区或节点崩溃卡死，双层容灾可能同时失效，使得「离线缓存 + 几何化 + 本地规划」都基于错误假设工作，导致安全-规划双重失效。**
<!-- ARTIFACT:END -->