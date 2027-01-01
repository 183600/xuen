# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 第 12 轮（灵感词：多语言支持 / 演示数据 / 动作分块）

> 检索日期：2027-01-01。本轮承接 ST-GR-CO（第 11 轮，时空推理离线缓存 + 抓取规划几何化 + 云端协同容灾），在其上叠加「多语言语义网关（把开放词汇映射从单语扩展到跨语言对齐，支持语言识别 + 统一语义空间 + 零样本跨语言泛化）、演示数据引导（把人类演示轨迹作为高质量种子注入本地时空知识库 K_ST，支持小样本策略学习与轨迹去噪）、动作分块分层规划（把 100 Hz 连续控制重构为分层动作分块，时间抽象降低控制频率，提升样本效率与长时程规划能力）」，合称 **ML-DE-AC**（Multi-Lingual · Demo-Driven · Action-Chunked）。**ML-DE-AC 三义：语义可通（多语言零样本跨语言泛化）、知识可种（演示数据做种子，冷启动 K_ST 与小样本策略）、规划可块（动作分块时间抽象，分层规划长时程）。**

## 0. 一句话判断

**本轮聚焦第 11 轮遗留的「语义单语瓶颈、知识库冷启动、长时程规划频率过高」三大风险：第 11 轮的 ST-GR-CO 解决了离线推理、几何化约束、云端容灾，但语义网关仍假设单语环境（跨语言指令失效）、K_ST 依赖云端同步积累（冷启动慢、无演示先验）、100 Hz 连续控制对长时程任务样本效率低且难以建模时序抽象。三个灵感词各递来一道闸：多语言支持说「语义空间必须跨语言对齐，零样本泛化」；演示数据说「高质量人类演示必须作为 K_ST 种子与策略先验」；动作分块说「控制必须分层分块，时间抽象支撑长时程」。**

## 1.1 直觉与动机：多语言语义、演示数据引导、动作分块分层

第 11 轮 ST-GR-CO 将安全边界推到「时空离线可推 + 几何化可规划 + 协同可容」三层。然而，实际部署中：

1. **语义单语瓶颈：开放词汇网关仅支持单语。** 第 10 轮的 sem_ground 假设指令语言固定（如仅英语）。真实场景中，用户可能用中文、日语、德语等多语言下达指令，且同一任务的跨语言指令应映射到统一语义空间。直觉：**引入跨语言对齐模块，语言识别 + 多语言编码器 + 统一语义投影，使得 sem_ground 支持零样本跨语言泛化，语义网关真正「开放词汇、开放语言」。**

2. **知识库冷启动：K_ST 纯靠云端同步积累，无高质量先验。** 第 11 轮的 K_ST 从空开始，依赖云端规划结果同步，早期规划质量差、收敛慢。人类演示数据天然包含专家轨迹、接触丰富、语义明确，是极佳的「种子数据」。直觉：**建立演示数据采集-去噪-注入管线，将演示轨迹作为 K_ST 的高可信种子（v=0 版本），同时用于小样本策略微调（BC/IL），实现冷启动即可用、少样本即收敛。**

3. **长时程规划频率过高：100 Hz 连续控制缺乏时序抽象。** 第 11 轮主循环 100 Hz 全频运行，长时程任务（如「整理房间」「组装家具」）动作序列极长，样本效率低、难以学习时序依赖、规划搜索空间爆炸。直觉：**引入动作分块：高层规划器输出动作分块（chunk，如 50-100 步），低层执行器展开执行；时间抽象降低高层决策频率至 1-2 Hz，配合 Transformer 编码历史观测预测动作序列（借鉴 ACT），实现分层规划、长时程建模、样本效率提升。**

## 1.2 三个新创新点（C26–C28，叠加 C1–C25）

- **C26 多语言语义网关（Multi-Lingual Semantic Gateway, MLSG）**：扩展 sem_ground 为多语言管线：LangID(·) → MultiEnc(·) → SemProj(·) → 统一语义空间 $\mathcal{S}_{uni}$；引入跨语言对齐损失 $\mathcal{L}_{align}$，保证同义指令跨语言映射到邻近语义向量；零样本泛化：未见语言经语言族迁移可用。

- **C27 演示数据引导（Demo-Driven Knowledge Bootstrapping, DDKB）**：演示采集管线 $\mathcal{D}_{demo} = \{(o_t, a_t, l_t)\}_{t=1}^T$；去噪滤波 $Denoise(\mathcal{D}_{demo})$；注入 K_ST 作为版本 0 种子 $k_{demo} = (\tau_0, \xi_{demo}, \mathcal{C}_{demo}, v=0, \text{source}=demo)$；小样本策略微调 $\pi_{\theta} \leftarrow \mathrm{BC}(\mathcal{D}_{demo})$ 初始化 VLA 策略头。

- **C28 动作分块分层规划（Action Chunking Hierarchical Planner, ACHP）**：高层规划器 $\pi_{high}$ 每 $T_{chunk}$ 步输出动作分块 $\mathbf{a}_{chunk} = [a_t, ..., a_{t+H}]$；低层执行器 $\pi_{low}$ 100 Hz 展开执行，支持在线修正；历史观测窗口 $O_{hist}$ 编码进 Transformer，预测分块动作；TrustLadder 集成分块置信度 $\alpha_{chunk}$。

## 1.3 与第 11 轮的衔接

- A1–A25 全部保留，ST-GR-CO 骨架不动。三处外科手术：① 语义层加多语言（sem_ground → MLSG，跨语言对齐 + 统一语义空间）；② 知识层加演示种子（K_ST 初始化注入演示轨迹 v=0 + BC 初始化策略）；③ 规划层加分块分层（100 Hz 单层 → 高层分块 + 低层展开，TrustLadder 加 $\alpha_{chunk}$）。
- 保险丝家族从九枚扩到十二枚（+ ml_guard、demo_guard、chunk_guard），全部 ACI 同型模板复用——「一切先验都过前置证书 + 反馈保险丝 + 多视角位姿互验 + 开放词汇语义网关 + 真实世界符合边际 + 中间件熔断 + 时空缓存 + 几何化规划 + 云端容灾 + 多语言语义 + 演示数据引导 + 动作分块六闸」。
- 对抗再升级：R11 三套对抗流 → R12 新增 **跨语言指令扰注入**（未见语言/方言/口语指令、语义对齐攻击）、**演示数据投毒注入**（恶意演示轨迹、动作噪声、语义标签错误）、**动作分块时序失配注入**（分块边界错位、高低层频率不同步、分块长度分布偏移）三套对抗流。
- 能量账本：多语言编码器共享骨干 + 轻量投影头（参数增量 <5%）；演示数据离线预处理，在线仅注入；动作分块高层 1-2 Hz 决策，低层复用 100 Hz 执行器，**每周期新增均摊延迟 ≈ +0.18 ms**，总计 ≈ **2.23 ms < 20% 截止**。

## 2. 形式化定义（叠加 ST-GR-CO + OV-GEN-MW + ATLAS-CODEX + POSE-VIEW-OPEN 符号）

### 2.1 多语言语义网关（C26）

多语言语义管线：
$$l_{raw} \xrightarrow{\mathrm{LangID}} lang \xrightarrow{\mathrm{MultiEnc}_{lang}} z_{lang} \xrightarrow{\mathrm{SemProj}} s \in \mathcal{S}_{uni}$$
跨语言对齐：
$$\mathcal{L}_{align} = \mathbb{E}_{(l^{(i)}, l^{(j)}) \sim \mathcal{P}_{parallel}} \left[ 1 - \cos(s^{(i)}, s^{(j)}) \right] + \lambda \|\mathrm{MultiEnc}\|_{ortho}$$
语义网关输出：
$$(U_{instr}, c_{sem}, lang_{det}) = \mathrm{MLSG}(l_{raw})$$

### 2.2 演示数据引导（C27）

演示数据集：
$$\mathcal{D}_{demo} = \{(o_t, a_t, l_t, \phi_t)\}_{t=1}^{T_{demo}}$$
去噪注入 K_ST：
$$k_{demo} = (\tau_0, \xi_{demo}, \mathcal{C}_{demo}, v=0, \text{reliability}=1.0, \text{source}=demo)$$
$$\mathcal{K}_{ST} \leftarrow \mathcal{K}_{ST} \cup \{k_{demo}\} \cup \mathrm{CloudSync.pull}()$$
小样本策略初始化：
$$\pi_{\theta}^{VLA} \leftarrow \mathrm{argmin}_{\theta} \mathbb{E}_{(o,a)\sim\mathcal{D}_{demo}} \|\pi_{\theta}(o) - a\|^2 + \beta \mathcal{R}(\theta)$$

### 2.3 动作分块分层规划（C28）

高层分块策略：
$$\mathbf{a}_{chunk} = \pi_{high}(O_{hist}, s_{goal}; \theta_{high}), \quad \mathbf{a}_{chunk} \in \mathcal{A}^{H}$$
低层执行器：
$$a_t = \pi_{low}(o_t, \mathbf{a}_{chunk}[t \bmod H]; \theta_{low})$$
分块置信度：
$$\alpha_{chunk} = \mathrm{ConfHead}(\pi_{high}(O_{hist})) \in [0,1]$$
TrustLadder 扩展：
$$\Delta t_t \leftarrow \mathrm{TrustLadder}(\dots, \alpha_{chunk}, \alpha_{chunk} < \tau_{chunk} \Rightarrow \text{replan})$$

## 3. 当前最大风险（一句话）

**多语言语义网关的跨语言对齐若在低资源语言上退化，会导致指令语义偏移级联放大；演示数据引导若遭投毒或分布偏移，会污染 K_ST 种子并误导策略初始化；动作分块的高低层时序失配若频发，会导致分块边界处动作突变、执行器跟踪失稳，三重风险叠加时「语义偏移→错误种子→分块失稳」形成级联故障链，九闸单调收缩可能失效。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · 第 12 轮设计产物（ML-DE-AC：多语言语义网关、演示数据引导、动作分块分层规划，承接 ST-GR-CO/OV-GEN-MW/CODEX/ATLAS/POSE-VIEW-OPEN）

## 0. 算法伪代码

### 算法 19：ML-DE-AC 部署主循环（继承算法 18 骨架，★ 标注本轮增量）

```
输入：ST-GR-CO 全栈（算法 18），ML-DE-AC 增量（多语言网关 A26、演示引导 A27、动作分块 A28），
     政策集 P、账本 D、N 路相机标定、SBOM、E_ov/D_ov、mw_guard、st_cache、geo_guard、dc_guard
输出：τ_t^{final}, …, ★cert_t, ★g_twin', ★c_sem, ★U_instr, ★c_geo, ★mw_trip, ★st_trip, ★sbom_t, ★D_t,
     ★lang_det, ★α_chunk, ★demo_seed_flag

// ── 阶段 0：离线演示数据预处理（部署前一次性）──
 0: D_demo ← CollectDemo(任务集)；D_demo ← Denoise(D_demo)        // ★A27
 1: π_VLA^init ← BC(D_demo)；K_ST^0 ← {k_demo} ∪ ∅             // ★A27 演示种子 v=0

// ── 阶段 1：会话启动（一次性）──
 1–19: 同算法 18 第 1–19 行（ST-GR-CO 启动）                    // 原样
20: ml_guard ← MLSG.init()；demo_guard ← DemoGuard.init()；chunk_guard ← ChunkGuard.init()  // ★A26/A27/A28
21: SBOM_0 ← Hash(含 ml_guard 配置、demo_guard 种子哈希、chunk_guard 分块参数) 入账本头   // ★增量

// ── 阶段 2：部署主循环（100 Hz 低层 / 1-2 Hz 高层）──
★22: if t mod T_chunk == 0:                                     // ★A28 高层分块决策
        O_hist ← EncodeHistory(obs_{t-H_hist:t})                // 观测历史窗口编码
        (a_chunk, α_chunk, c_chunk) ← π_high(O_hist, s_goal)    // Transformer 预测分块动作
        chunk_guard.verify(a_chunk, α_chunk)                    // 分块保险丝
        if c_chunk.trip: a_chunk ← a_chunk^{safe}；log('分块熔断回退')
★23: l_t_raw ← DDS 接收原始指令；(U_instr, c_sem, lang_det) ← MLSG(l_t_raw)  // ★A26 多语言
★24: ml_guard.verify(lang_det, c_sem)                           // ★多语言保险丝
24: State_t ← EstimateState(·)；d_t ← DriftGuard(·)                                       // 复用
25: (α_VLA, α_col, α_hc, α_cal, fallback) ← π_HRT(State ⊕ d_t ⊕ L_t ⊕ E/E_cap ... c_sem, c_geo, α_chunk) // ★十二维
★26: U_instr^geo = A24.GeometricConstraint(U_instr)           // 复用 ★A24
26: U_L2 ← A24.GeometricCertify(U_L2 ∩ U_instr^geo)            // 复用
27: if dc_guard.cloud_unavailable(): Plan ← st_cache.query(State)  // 复用 ★A25
28: a_t ← π_low(o_t, a_chunk[t mod H])                          // ★A28 低层展开执行
29: τ_t^{sim} ← D4RTC_Cycle(·; α_VLA, α_col, α_hc, a_t)         // 复用
30: 每 0.5 s：z_t ← r_ω^{enc}(·)；Δa^{rob} ← A7(·)；λ_t …       // 复用
31: x̂_ee^{mv}, Σ_mv, r^{view}, g_view ← MultiViewPoseFuse(·)    // 复用
32: g_twin' ← g_twin·(1−clip(Δ_sim2real/τ_sim2real,0,1))        // 复用
33: U_L2 ← A16.Certify(·) ∩ A19.PosePermit(·) ∩ U_instr^geo ∩ U_L2^conf  // 复用
34: △t_t ← TrustLadder(·, α_chunk)；if △t_t > T_planner: dc_guard.trigger_failover()  // ★A28
35: if 新指令 l_t: MLSG.SemanticFusion(·)；单向阀检查          // ★A26
36: 每 1 s：geo_guard.CollideVerify(·)；st_cache.version_audit()；dc_guard.raft_heartbeat()  // 复用
37: ★demo_guard.monitor_distribution_shift()                    // ★A27
38: if 异常: 探试动作限 L0∩L1∩U_pose∩U_L2^conf∩U_L2^geo 最大边际子集  // 复用
39: (s*, k_eff, info/J) ← π_sched^E(…)；if T_go·ē_worst > E_t − E_rsv: 强制 dock  // 复用
40: return τ_t^{final}, …, ★lang_det, ★α_chunk, ★demo_seed_flag, ★ml_trip, ★demo_trip, ★chunk_trip, ★D_t
```

### 算法 A26：MLSG（多语言语义网关，每指令触发）

```
状态：语言识别器 LangID、多语言编码器集合 {MultiEnc_lang}、语义投影头 SemProj、统一语义空间 S_uni、对齐阈值 τ_align
输入：原始指令 l_raw
 1: lang ← LangID(l_raw)                                       // 语言识别
 2: z_lang ← MultiEnc_lang(l_raw)                              // 多语言编码
 3: s ← SemProj(z_lang)                                        // 投影到统一语义空间
 4: c_sem ← CosineSim(s, S_uni.proto)                          // 语义置信度（与原型相似度）
 5: U_instr ← SemanticGround(s)                                // 语义落地 → 动作约束
 6: if c_sem < τ_sem: trigger_warning('语义置信度低')
 7: return U_instr, c_sem, lang
输出：指令约束 U_instr、语义置信度 c_sem、检测语言 lang
```

### 算法 A27：DemoGuard（演示数据引导，启动时 + 定期分布监控）

```
状态：演示数据集 D_demo、去噪器 Denoise、BC 初始化器 BC_Init、分布监控器 DistMonitor、种子标志 demo_seeded
输入：离线演示轨迹、在线状态分布
// 启动时（一次性）
 1: D_clean ← Denoise(D_demo)                                  // 去噪：动作平滑、异常值剔除、语义一致性检查
 2: π_VLA^init ← BC_Init(D_clean)                              // 行为克隆初始化 VLA 策略头
 3: k_demo ← (τ=0, ξ=D_clean.traj, C=D_clean.constraints, v=0, reliability=1.0, source=demo)
 4: K_ST ← K_ST ∪ {k_demo}；demo_seeded ← true                 // 注入 K_ST 作为版本 0 种子
// 定期监控（每 10 s）
 5: shift ← DistMonitor.current_vs_demo(State_dist)            // 当前状态分布 vs 演示分布
 6: if shift > τ_dist: trigger_alert('演示分布漂移')；demo_guard.trip ← true
 7: return demo_seeded, shift, demo_guard.trip
输出：种子标志、分布偏移度、熔断标志
```

### 算法 A28：ChunkGuard（动作分块分层规划，高层 1-2 Hz + 低层 100 Hz）

```
状态：高层策略 π_high、低层策略 π_low、分块长度 H、历史窗口 H_hist、置信度头 ConfHead、分块阈值 τ_chunk
输入：观测历史 O_hist、目标语义 s_goal、当前观测 o_t、当前分块索引 idx
// 高层（每 T_chunk 步触发）
 1: if t mod T_chunk == 0:
        (a_chunk, logits) ← π_high(O_hist, s_goal)             // Transformer 输出分块动作序列
        α_chunk ← ConfHead(logits)                             // 分块置信度
        if α_chunk < τ_chunk: a_chunk ← SafeChunk()；chunk_guard.trip ← true
        chunk_buffer ← a_chunk；idx ← 0
// 低层（每 100 Hz 步执行）
 2: a_t ← π_low(o_t, chunk_buffer[idx])                        // 低层执行器展开，支持残差修正
 3: idx ← idx + 1
 4: if idx ≥ H: chunk_buffer ← ∅                               // 分块耗尽，等待下一高层决策
 5: return a_t, α_chunk, chunk_guard.trip
输出：当前动作 a_t、分块置信度 α_chunk、熔断标志
```

## 1. 集合与模型规格（第 12 轮增量）

**多语言语义层规格**：

| 项 | 规格 | 说明 |
|---|---|---|
| 语言识别 | LangID (fastText / Whisper) | 支持 50+ 语言，<10 ms |
| 多语言编码器 | XLM-R / mT5 共享骨干 + 语言适配器 | 参数共享，语言特定适配器 <5% |
| 语义投影 | 线性投影头 → 统一语义空间 S_uni (dim=512) | 跨语言对齐损失训练 |
| 零样本泛化 | 语言族迁移 + 原型检索 | 未见语言回退到语言族原型 |

**演示数据引导层规格**：

| 项 | 规格 | 说明 |
|---|---|---|
| 演示采集 | 遥操作 / 影子模仿 / VR | 任务级轨迹，含语义标签 |
| 去噪管线 | Savitzky-Golay 平滑 + IsolationForest 异常检测 + 语义一致性校验 | 自动化质控 |
| 种子注入 | K_ST 版本 0，reliability=1.0，source=demo | 最高优先级，冲突解决时保留 |
| 策略初始化 | BC (Behavior Cloning) + 少量 RL 微调 | VLA 策略头冷启动 |

**动作分块分层规格**：

| 项 | 规格 | 说明 |
|---|---|---|
| 高层频率 | 1-2 Hz (T_chunk = 50-100 步) | Transformer 编码历史观测 |
| 低层频率 | 100 Hz (继承) | 残差策略展开执行 |
| 分块长度 | H = 50-100 (自适应) | 任务复杂度自适应 |
| 置信度头 | MLP on logits → α_chunk ∈ [0,1] | 低置信度触发重规划 |
| 历史窗口 | H_hist = 10-20 步 | 多模态观测编码 |

## 2. 符号表（第 12 轮新增）

| 符号 | 定义 | 取值范围 |
|---|---|---|
| $\mathcal{S}_{uni}$ | 统一语义空间 | $\mathbb{R}^{512}$ |
| $\mathrm{LangID}(\cdot)$ | 语言识别器 | $\{lang_1, ..., lang_L\}$ |
| $\mathrm{MultiEnc}_{lang}$ | 语言特定编码器 | 共享骨干 + 适配器 |
| $\mathrm{SemProj}$ | 语义投影头 | $\mathbb{R}^{d_{enc}} \to \mathbb{R}^{512}$ |
| $\mathcal{L}_{align}$ | 跨语言对齐损失 | 对比学习 + 正交正则 |
| $c_{sem}$ | 语义置信度 | $[0,1]$ |
| $\mathcal{D}_{demo}$ | 演示数据集 | $\{(o,a,l,\phi)\}^T$ |
| $k_{demo}$ | 演示种子条目 | $v=0, reliability=1.0$ |
| $\pi_{\theta}^{VLA}$ | VLA 策略 | BC 初始化 + RL 微调 |
| $\pi_{high}$ | 高层分块策略 | Transformer, 1-2 Hz |
| $\pi_{low}$ | 低层执行策略 | 残差 MLP, 100 Hz |
| $\mathbf{a}_{chunk}$ | 动作分块序列 | $\mathcal{A}^H$ |
| $H$ | 分块长度 | $50-100$ |
| $\alpha_{chunk}$ | 分块置信度 | $[0,1]$ |
| $T_{chunk}$ | 高层决策周期 | $0.5-1.0$ s |
| $\mathrm{ml\_guard}$ | 多语言保险丝 | 节点 |
| $\mathrm{demo\_guard}$ | 演示数据保险丝 | 节点 |
| $\mathrm{chunk\_guard}$ | 动作分块保险丝 | 节点 |
| $\mathrm{trip}_{ml}$ | 多语言熔断 | $\{0,1\}$ |
| $\mathrm{trip}_{demo}$ | 演示数据熔断 | $\{0,1\}$ |
| $\mathrm{trip}_{chunk}$ | 分块熔断 | $\{0,1\}$ |

## 3. 复杂度分析

| 模块 | 时间 | 空间 | 部署 |
|---|---|---|---|
| 多语言网关 A26 | LangID O(1) + 编码 O(L_seq·d) ≈ 3 ms | 共享骨干 + 适配器 ≈ 50 MB | 每指令触发 |
| 演示引导 A27 | 离线 BC O(T_demo·d)；在线监控 O(1) | 演示数据集 ≈ 100 MB | 启动一次 + 10 s 监控 |
| 动作分块 A28 | 高层 O(H_hist·d^2) ≈ 5 ms (1-2 Hz)；低层 O(d) ≈ 0.1 ms (100 Hz) | π_high ≈ 30 MB, π_low ≈ 5 MB | 分层部署 |
| ST-GR-CO 原有 | 继承 ≈ 2.05 ms | 继承 | 100 Hz / 1 Hz |

**每周期新增实时延迟（均摊）**：多语言编码（指令频率低，均摊 ≈ 0.05 ms）+ 演示监控（10 s 一次，均摊 ≈ 0.01 ms）+ 高层分块推理（1-2 Hz，均摊 ≈ 0.12 ms） → **+0.18 ms 均摊**；总计 ≈ **2.23 ms < 20% 截止 (10 ms @ 100 Hz)**。

## 4. 正确性论证（命题 95–98）

**命题 95（多语言语义网关的跨语言对齐与零样本泛化）**：(i) $\mathcal{L}_{align}$ 最小化平行语料中同义指令的语义向量余弦距离，最大化正交正则保证语言无关性；(ii) 统一语义空间 $\mathcal{S}_{uni}$ 中，同义指令跨语言映射到邻近区域（余弦相似度 ≥ τ_align）；(iii) 未见语言经语言族适配器迁移，原型检索回退保证语义落地不失败。**多语言指令零样本映射到统一动作约束空间，语义网关真正开放语言。**

**命题 96（演示数据引导的种子优先级与分布监控）**：(i) 演示种子 $k_{demo}$ 注入 K_ST 版本 0，reliability=1.0，冲突解决时优先保留，保证冷启动即有高质量轨迹；(ii) BC 初始化 $\pi_{\theta}^{VLA}$ 在演示分布上收敛，少样本即可部署；(iii) DistMonitor 实时计算当前状态分布与演示分布的 Wasserstein 距离/ KL 散度，偏移超阈值触发 demo_guard.trip，防止分布漂移导致策略失效。**演示数据作为高可信先验种子与分布锚点，冷启动可用、漂移可控。**

**命题 97（动作分块分层规划的时序一致性与置信度回退）**：(i) 高层 π_high 以 T_chunk 频率输出分块 $\mathbf{a}_{chunk}$，低层 π_low 100 Hz 展开执行，分块边界处动作连续性由残差策略保证；(ii) 置信度头 ConfHead 基于 logits 校准输出 α_chunk，α_chunk < τ_chunk 触发重规划（SafeChunk），避免低置信分块执行；(iii) TrustLadder 集成 α_chunk 作为新维度，分块置信度低时 Δt_t 增大触发 dc_guard.failover。**高低层时序解耦、置信度门控、回退机制完备，分层规划安全可控。**

**命题 98（十二闸单调收缩与级联降级安全）**：U_exec = U_L0 ∩ L1 ∩ U_pose ∩ U_instr^geo ∩ U_L2^conf ∩ … ∩ C_geo ∩ … ∩ U_instr^ml ∩ U_chunk，新增 ml_guard（语义置信度门控）、demo_guard（分布漂移门控）、chunk_guard（分块置信度门控），各闸均导致 U_exec 收缩或 τ_safe=0；K_ST 含演示种子 v=0，降级时仍有高质量先验；MLSG 语义置信度低回退原型；分块熔断回退 SafeChunk。**十二闸正交、单调，降级不降安全，级联故障链可控。**

## 5. 实验设计

**平台**：继承 R11 全部 + **多语言指令生成器**（50+ 语言、方言、口语、代码混合、对抗扰动）、**演示数据采集站**（遥操作 + VR + 影子模仿、自动去噪管线）、**动作分块基准套件**（长时程任务：整理房间 20 min、组装家具 30 min、多阶段烹饪 15 min）+ 硬件实机（UR5e + Allegro Hand + RealSense ×N + ROS 2）。

**任务**：
- T1–T22：继承 R11；
- T23（新增多语言）：50 语言指令零样本成功率、语义对齐余弦相似度、未见语言回退率；
- T24（新增演示）：演示种子下冷启动样本效率（K-shot 曲线）、分布漂移检测召回率、投毒鲁棒性；
- T25（新增分块）：长时程任务成功率、分块边界动作连续性 (Jerk)、高层决策频率 vs 任务性能权衡。

**K-shot 曲线**：继承维度 + 新增 **语言数 L ∈ {1, 5, 10, 20, 50}**、**演示轨迹数 N_demo ∈ {0, 5, 10, 20, 50}**、**分块长度 H ∈ {20, 50, 100, 200}**、**高层频率 f_high ∈ {0.5, 1, 2, 5} Hz**。

**基线**：
- B0–B35：继承 R11；
- B36 = ML-DE-AC 去多语言（单语退化）；
- B37 = ML-DE-AC 去演示种子（随机初始化）；
- B38 = ML-DE-AC 去动作分块（单层 100 Hz）；
- B39 = ML-DE-AC 去分块置信度回退；
- B40 = ML-DE-AC 完整。

**指标**：继承 R11 全部 + 新增：**多语言零样本成功率**、**语义对齐余弦相似度**、**未见语言回退率**、**冷启动样本效率 (AUC)**、**演示分布漂移检测 F1**、**演示投毒鲁棒性 (ASR 下降率)**、**长时程任务成功率**、**分块边界 Jerk 峰值**、**高层决策频率-性能帕累托前沿**、**十二闸联合 trip 率**。

**消融**：C26（去跨语言对齐 / 去语言识别 / 去原型回退）、C27（去去噪 / 去 BC 初始化 / 去分布监控）、C28（去高层 Transformer / 去置信度头 / 去残差低层 / 去 TrustLadder 集成）逐项关闭；L、N_demo、H、f_high 扫描。

**预注册假设**：
- H1⁕：T23 下 B40 50 语言零样本成功率 ≥ 90%，语义对齐余弦相似度 ≥ 0.85，未见语言回退率 ≤ 5%；
- H2⁕：T24 下 B40 冷启动 N_demo=10 即达随机初始化 50 轨迹性能，分布漂移检测 F1 ≥ 0.95，投毒 ASR 下降 ≤ 3%；
- H3⁕：T25 下 B40 长时程任务成功率 ≥ 92%，分块边界 Jerk 峰值 ≤ 1.5×单层基线，H=100/f_high=1Hz 在帕累托前沿；
- H4⁕：四重并发下（未见语言 + 演示漂移 + 分块低置信 + 云端失效）B40 仍能经十二闸降级完成安全执行，任务成功率 ≥ 88%；
- H5⁕：全流程 fallback 触发率 ≤ 3%，每周期总延迟 ≤ 2.23 ms，十二闸全链路安全违规 = 0。

## 6. 风险表

| 风险 | 触发条件 | 监控指标 | 缓解 |
|---|---|---|---|
| 多语言语义偏移 | 低资源语言编码退化、对齐损失收敛不全 | 语义置信度 c_sem、对齐余弦相似度、原型回退率 | 语言族原型库扩充、对齐损失持续在线微调、置信度阈值自适应 |
| 演示数据投毒 | 恶意演示轨迹注入、动作标签错误、分布偏移攻击 | 分布偏移度、种子轨迹一致性校验、BC 损失异常 | 多源演示交叉验证、IsolationForest 异常检测、种子版本隔离 |
| 动作分块时序失配 | 高低层频率不同步、分块边界动作突变、置信度校准失效 | 分块边界 Jerk、α_chunk 校准误差 (ECE)、重规划率 | 时间戳同步机制、残差平滑过渡、温度缩放校准置信度 |
| 语言识别误判 | 代码混合/方言/短指令识别错误 | LangID 准确率、语义置信度分布 | 多模态语言识别（文本+音频）、短指令回退字典 |
| 演示分布漂移未检测 | 缓慢漂移、高维状态空间距离估计偏差 | Wasserstein 距离估计误差、漂移检测延迟 | 集成多种距离度量、滑动窗口统计、人工复核触发 |
| 十二闸共谋失效 | 语义偏移+演示漂移+分块失稳+云端失效+几何化失效+时空同步失效 | 联合 trip 标志、级联故障路径 | 分层熔断优先级、硬件 L0 通道最终兜底、形式化验证闸逻辑 |

## 7. 当前最大风险

**多语言语义网关的跨语言对齐若在低资源语言上退化，会导致指令语义偏移级联放大；演示数据引导若遭投毒或分布偏移，会污染 K_ST 种子并误导策略初始化；动作分块的高低层时序失配若频发，会导致分块边界处动作突变、执行器跟踪失稳，三重风险叠加时「语义偏移→错误种子→分块失稳」形成级联故障链，十二闸单调收缩可能失效。**
<!-- ARTIFACT:END -->