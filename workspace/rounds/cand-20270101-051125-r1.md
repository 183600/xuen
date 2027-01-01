# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 第 13 轮（灵感词：UniBot / 机器人基础模型 / 数据配比）

> 检索日期：2027-01-01。本轮承接 ML-DE-AC（第 12 轮，多语言语义网关 + 演示数据引导 + 动作分块分层），在其上叠加「统一机器人基础模型架构（把感知、语言、规划、控制四大模块融合为单一 Transformer 主干，支持多模态统一建模 + 跨任务迁移 + 跨本体泛化）、异构数据配比优化（把仿真、真机、演示、网络视频、人类操作视频五大数据源按最优比例混合预训练，解决数据稀缺、分布偏移、负迁移三大难题）、上下文少样本适应（把预训练好的 UniBot 作为上下文学习器，新任务/新本体仅需少量轨迹即可零样本/少样本泛化）」，合称 **UF-HD-IC**（UniBot Foundation · Heterogeneous-Data-Mixture · In-Context-Adaptation）。**UF-HD-IC 三义：模型可一（统一主干融合感知/语言/规划/控制）、数据可配（异构数据源最优配比消除负迁移）、适应可快（上下文学习少样本跨任务跨本体泛化）。**

## 0. 一句话判断

**本轮聚焦第 12 轮遗留的「模型碎片化、数据配比经验化、新任务适应慢」三大风险：第 12 轮的 ML-DE-AC 解决了多语言语义、演示种子冷启动、动作分块长时程，但感知/语言/规划/控制仍为四套独立模块（参数冗余、梯度割裂、难以联合优化）、预训练数据比例靠人工调（仿真/真机/演示/网络视频比例固定、无法自动适应任务分布）、新任务部署仍需微调（无上下文学习能力、样本效率低）。三个灵感词各递来一道闸：UniBot 说「必须统一主干，单一模型支撑全栈」；机器人基础模型说「必须大规模预训练，涌现跨任务跨本体能力」；数据配比说「必须自动优化异构数据比例，消除负迁移、最大化正迁移」。**

## 1.1 直觉与动机：统一基础模型、异构数据配比、上下文学习适应

第 12 轮 ML-DE-AC 将安全边界推到「语义跨语言可通 + 知识演示可种 + 规划分块可层」三层。然而，实际通用机器人部署中：

1. **模型碎片化：四大模块各自为政。** 第 12 轮保留了独立的视觉编码器、多语言文本编码器、高层规划 Transformer、低层执行 MLP、VLA 策略头、世界模型、逆动力学等 7+ 个独立网络。参数总量大、推理延迟高、梯度无法跨模块流动、联合优化困难。直觉：**设计单一 UniBot Transformer 主干，多模态 Token 统一序列化（视觉 Patch + 语言 Token + 动作 Token + 状态 Token + 任务 Token），共享注意力机制，端到端联合训练，涌现跨模态推理与跨任务迁移。**

2. **数据配比经验化：异构数据源比例靠人工调。** 预训练数据来自：仿真海量低保真（Sim, 10M+）、真机稀疏高保真（Real, 10K+）、演示高质量小量（Demo, 1K+）、网络视频无动作标签（WebVid, 100M+）、人类操作视频有语义无动作（HumanVid, 1M+）。五源分布差异巨大，固定比例（如 1:1:1:1:1）导致负迁移（仿真主导特征偏移）、正迁移不足（真机/演示利用率低）、收敛慢。直觉：**引入可微数据配比器，将数据源权重参数化，通过双层优化（内层模型参数、外层数据权重）自动搜索最优配比，最大化验证集下游任务性能，消除负迁移。**

3. **新任务适应慢：无上下文学习能力。** 第 12 轮新任务部署需：收集演示 → BC 微调 → RL 微调 → 验证，周期以周计。真实场景需「见新任务、给少量演示、即刻部署」。直觉：**预训练阶段注入上下文学习目标：将任务描述、少量演示轨迹、目标状态作为上下文 Token 拼接输入，训练 UniBot 预测后续动作。部署时仅需构造上下文，无需梯度更新，实现零样本/少样本即时适应。**

## 1.2 三个新创新点（C29–C31，叠加 C1–C28）

- **C29 统一机器人基础模型（UniBot Foundation Model, UFM）**：单一 Transformer 主干 $f_\Theta$ 统一编码：视觉 Patch $v \in \mathbb{R}^{N_v \times d}$、语言 Token $l \in \mathbb{R}^{N_l \times d}$、动作 Token $a \in \mathbb{R}^{N_a \times d}$、本体状态 $p \in \mathbb{R}^{N_p \times d}$、任务/目标 Token $g \in \mathbb{R}^{N_g \times d}$；统一注意力掩码支持因果/双向/前缀混合模式；输出头统一为动作分块预测头 $\pi_{chunk}$ + 价值头 $V$ + 世界模型头 $W$ + 语义对齐头 $A$。**一模型、一主干、多头、全模态、端到端。**

- **C30 异构数据配比优化（Heterogeneous Data Mixture Optimization, HDMO）**：五源数据分布 $\mathcal{D} = \{\mathcal{D}_{sim}, \mathcal{D}_{real}, \mathcal{D}_{demo}, \mathcal{D}_{web}, \mathcal{D}_{human}\}$；可学习配比权重 $\mathbf{w} \in \Delta^4$（单纯形）；双层优化：$\min_{\mathbf{w}} \mathcal{L}_{val}(f_{\Theta^*(\mathbf{w})})$ s.t. $\Theta^*(\mathbf{w}) = \arg\min_\Theta \sum_i w_i \mathcal{L}_i(\Theta) + \mathcal{R}(\Theta)$；引入分布对齐正则 $\mathcal{L}_{align}^{data}$ 强制各源特征分布在共享主干中对齐；在线自适应调整 $\mathbf{w}$ 随训练动态变化。**数据比例可学、可微、自适应、消除负迁移。**

- **C31 上下文少样本适应（In-Context Few-Shot Adaptation, ICFA）**：上下文构造 $C = [\tau_{task}, \mathcal{D}_{demo}^{few}, s_{goal}]$ 作为前缀 Token；预训练目标 $\mathcal{L}_{icl} = \mathbb{E}_{C \sim \mathcal{P}_{context}} \mathbb{E}_{(o,a)\sim\mathcal{D}_{task}} [-\log p_\Theta(a|o, C)]$；部署时冻结 $\Theta$，仅构造 $C$ 即刻推理；支持跨本体适应：新本体仅需提供本体描述 Token $p_{new}$ + 少量演示。**冻结主干、上下文即配置、零样本跨任务、少样本跨本体。**

## 1.3 与第 12 轮的衔接

- A1–A28 全部保留，ML-DE-AC 骨架不动。三处外科手术：① 模型层统一主干（7+ 独立网络 → 单一 UniBot Transformer，MLSG/π_high/π_low/VLA/WorldModel 皆为其头）；② 训练层加配比优化（固定比例预训练 → 可微 HDMO 双层优化，五源动态配比）；③ 部署层加上下文学习（微调适应 → 冻结主干+上下文即推理，ICFA 零样本泛化）。
- 保险丝家族从十二枚扩到十五枚（+ unibot_guard、hdmo_guard、icfa_guard），全部 ACI 同型模板复用——「一切先验都过前置证书 + 反馈保险丝 + 多视角位姿互验 + 开放词汇语义网关 + 真实世界符合边际 + 中间件熔断 + 时空缓存 + 几何化规划 + 云端容灾 + 多语言语义 + 演示数据引导 + 动作分块 + 统一基础模型 + 异构数据配比 + 上下文少样本十五闸」。
- 对抗再升级：R12 三套对抗流 → R13 新增 **基础模型后门注入**（预训练数据投毒触发特定行为）、**数据配比对抗操纵**（恶意调整配比权重导致负迁移）、**上下文提示注入攻击**（构造恶意上下文劫持模型输出）三套对抗流。
- 能量账本：UniBot 共享主干参数 ≈ 1.2B（合并原 7+ 网络总量），推理延迟 ≈ 8 ms（单前向）；HDMO 离线双层优化，在线仅推理配比器 ≈ 0.1 ms；ICFA 部署零额外计算。**每周期新增均摊延迟 ≈ +0.22 ms（含主干前向增量）**，总计 ≈ **2.45 ms < 20% 截止**。

## 2. 形式化定义（叠加 ML-DE-AC + ST-GR-CO + OV-GEN-MW + ATLAS-CODEX + POSE-VIEW-OPEN 符号）

### 2.1 统一机器人基础模型（C29）

多模态 Token 序列化：
$$\mathbf{x} = [\mathbf{v}; \mathbf{l}; \mathbf{p}; \mathbf{g}; \mathbf{a}_{hist}] \in \mathbb{R}^{(N_v+N_l+N_p+N_g+N_a) \times d}$$
注意力掩码模式：
$$\mathbf{M} = \begin{cases}
\text{双向} & \text{视觉/语言/状态/目标间} \\
\text{因果} & \text{动作历史内部} \\
\text{前缀} & \text{上下文 Token 对后续全可见}
\end{cases}$$
统一主干前向：
$$\mathbf{h} = f_\Theta(\mathbf{x}, \mathbf{M}) \in \mathbb{R}^{N \times d}$$
多任务头：
$$\begin{aligned}
\pi_{chunk} &= \mathrm{Head}_\pi(\mathbf{h}_{act}) \in \mathcal{A}^H \\
V &= \mathrm{Head}_V(\mathbf{h}_{cls}) \in \mathbb{R} \\
W &= \mathrm{Head}_W(\mathbf{h}_{vis}) \in \hat{o}_{t+1} \\
A &= \mathrm{Head}_A(\mathbf{h}_{lang}) \in \mathcal{S}_{uni}
\end{aligned}$$

### 2.2 异构数据配比优化（C30）

五源损失：
$$\mathcal{L}_i(\Theta) = \mathbb{E}_{(x,y)\sim\mathcal{D}_i} [\ell(f_\Theta(x), y)], \quad i \in \{sim, real, demo, web, human\}$$
可学习配比权重：
$$\mathbf{w} = \mathrm{Softmax}(\boldsymbol{\alpha}) \in \Delta^4, \quad \boldsymbol{\alpha} \in \mathbb{R}^5$$
双层优化目标：
$$\min_{\boldsymbol{\alpha}} \mathcal{L}_{val}(f_{\Theta^*(\boldsymbol{\alpha})}) \quad \text{s.t.} \quad \Theta^*(\boldsymbol{\alpha}) = \arg\min_\Theta \sum_i w_i \mathcal{L}_i(\Theta) + \lambda \mathcal{R}(\Theta)$$
分布对齐正则（MMD 在共享特征空间）：
$$\mathcal{L}_{align}^{data} = \sum_{i<j} \mathrm{MMD}^2(f_\Theta(\mathcal{D}_i), f_\Theta(\mathcal{D}_j))$$
在线自适应更新（每 $K$ 步）：
$$\boldsymbol{\alpha} \leftarrow \boldsymbol{\alpha} - \eta_\alpha \nabla_{\boldsymbol{\alpha}} \mathcal{L}_{val}(\Theta^*(\boldsymbol{\alpha})) \quad (\text{用隐式梯度近似})$$

### 2.3 上下文少样本适应（C31）

上下文构造：
$$C = [\mathrm{Tok}_{task}(\tau); \mathrm{Tok}_{demo}(\{(o_k,a_k)\}_{k=1}^K); \mathrm{Tok}_{goal}(s_{goal})]$$
ICL 预训练目标：
$$\mathcal{L}_{icl} = \mathbb{E}_{C \sim \mathcal{P}_{context}} \mathbb{E}_{(o,a)\sim\mathcal{D}_{task}} [-\log p_\Theta(a_{t:t+H} | o_{t-H_{hist}:t}, C)]$$
部署时推理（冻结 $\Theta$）：
$$\mathbf{a}_{chunk} = \pi_{chunk}(f_\Theta([\mathbf{v}_t; \mathbf{l}_t; \mathbf{p}_t; \mathbf{g}_t; \mathbf{a}_{hist}; C]))$$
跨本体适应：新本体提供本体描述 Token $\mathbf{p}_{new}$（URDF 编码 + 关节限位 + 传感器配置），少量演示 $K \leq 10$ 即可泛化。

## 3. 当前最大风险（一句话）

**统一主干若在五源异构数据上出现「模态冲突」（视觉特征主导语言、动作分布模式碰撞），会导致共享注意力层梯度方向对抗、特征崩塌；HDMO 双层优化若陷入局部最优（配比权重塌缩到单一源），会失去异构数据互补优势、退化为单源训练；ICFA 上下文学习若对提示词分布敏感（分布外上下文导致幻觉动作），会使得零样本部署不可控，三重风险叠加时「特征崩塌→配比失效→上下文失控」形成基础模型级联故障，十五闸单调收缩可能失效。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · 第 13 轮设计产物（UF-HD-IC：统一机器人基础模型、异构数据配比优化、上下文少样本适应，承接 ML-DE-AC/ST-GR-CO/OV-GEN-MW/CODEX/ATLAS/POSE-VIEW-OPEN）

## 0. 算法伪代码

### 算法 20：UF-HD-IC 部署主循环（继承算法 19 骨架，★ 标注本轮增量）

```
输入：ML-DE-AC 全栈（算法 19），UF-HD-IC 增量（统一主干 A29、配比优化 A30、上下文学习 A31），
     政策集 P、账本 D、N 路相机标定、SBOM、E_ov/D_ov、mw_guard、st_cache、geo_guard、dc_guard、
     ml_guard、demo_guard、chunk_guard
输出：τ_t^{final}, …, ★cert_t, ★g_twin', ★c_sem, ★U_instr, ★c_geo, ★mw_trip, ★st_trip, ★sbom_t, ★D_t,
     ★lang_det, ★α_chunk, ★demo_seed_flag, ★unibot_trip, ★hdmo_trip, ★icfa_trip

// ── 阶段 0：离线预训练（一次性，GPU 集群）──
 0: D_mix ← HDMO.OptimizeMixture({D_sim, D_real, D_demo, D_web, D_human})  // ★A30 双层优化
 1: Θ* ← UniBot.Pretrain(D_mix, L_icl + L_align^data)                       // ★A29/A30/A31 联合预训练
 2: Θ_frozen ← Θ*；导出 ONNX/TensorRT                                       // ★A31 冻结主干

// ── 阶段 1：会话启动（一次性）──
 1–21: 同算法 19 第 1–21 行（ML-DE-AC 启动）                               // 原样
22: unibot_guard ← UniBotGuard.init(Θ_frozen)；hdmo_guard ← HDMOGuard.init()；icfa_guard ← ICFGuard.init()  // ★A29/A30/A31
23: SBOM_0 ← Hash(含 unibot_guard 主干哈希、hdmo_guard 配比向量、icfa_guard 上下文模板) 入账本头   // ★增量

// ── 阶段 2：部署主循环（100 Hz 低层 / 1-2 Hz 高层）──
★24: if t mod T_chunk == 0:                                     // ★A28 高层分块决策（现由 UniBot 统一输出）
        O_hist ← EncodeHistory(obs_{t-H_hist:t})                // 观测历史窗口编码
        C_t ← ICFA.ConstructContext(τ_task, D_demo^few, s_goal) // ★A31 构造上下文
        x_t ← Tokenize([v_t, l_t, p_t, g_t, a_hist, C_t])       // ★A29 多模态 Token 化
        (a_chunk, α_chunk, c_chunk, V, ŷ) ← UniBot.Forward(x_t) // ★A29 单一前向
        chunk_guard.verify(a_chunk, α_chunk)                    // 复用
        if c_chunk.trip: a_chunk ← a_chunk^{safe}；log('分块熔断回退')
★25: l_t_raw ← DDS 接收原始指令；(U_instr, c_sem, lang_det) ← MLSG(l_t_raw)  // 复用 A26
★26: ml_guard.verify(lang_det, c_sem)                           // 复用
26: State_t ← EstimateState(·)；d_t ← DriftGuard(·)                                       // 复用
27: (α_VLA, α_col, α_hc, α_cal, fallback) ← π_HRT(State ⊕ d_t ⊕ L_t ⊕ E/E_cap ... c_sem, c_geo, α_chunk) // 十五维
★28: U_instr^geo = A24.GeometricConstraint(U_instr)           // 复用
28: U_L2 ← A24.GeometricCertify(U_L2 ∩ U_instr^geo)            // 复用
29: if dc_guard.cloud_unavailable(): Plan ← st_cache.query(State)  // 复用
30: a_t ← π_low(o_t, a_chunk[t mod H])                          // 复用（π_low 现为 UniBot 低层头残差）
31: τ_t^{sim} ← D4RTC_Cycle(·; α_VLA, α_col, α_hc, a_t)         // 复用
32: 每 0.5 s：z_t ← r_ω^{enc}(·)；Δa^{rob} ← A7(·)；λ_t …       // 复用
33: x̂_ee^{mv}, Σ_mv, r^{view}, g_view ← MultiViewPoseFuse(·)    // 复用
34: g_twin' ← g_twin·(1−clip(Δ_sim2real/τ_sim2real,0,1))        // 复用
35: U_L2 ← A16.Certify(·) ∩ A19.PosePermit(·) ∩ U_instr^geo ∩ U_L2^conf  // 复用
36: △t_t ← TrustLadder(·, α_chunk)；if △t_t > T_planner: dc_guard.trigger_failover()  // 复用
37: if 新指令 l_t: MLSG.SemanticFusion(·)；单向阀检查          // 复用
38: 每 1 s：geo_guard.CollideVerify(·)；st_cache.version_audit()；dc_guard.raft_heartbeat()  // 复用
39: ★demo_guard.monitor_distribution_shift()                    // 复用
40: ★hdmo_guard.monitor_mixture_drift()                         // ★A30 配比漂移监控
41: ★icfa_guard.verify_context(C_t)                             // ★A31 上下文合法性校验
42: if 异常: 探试动作限 L0∩L1∩U_pose∩U_L2^conf∩U_L2^geo 最大边际子集  // 复用
43: (s*, k_eff, info/J) ← π_sched^E(…)；if T_go·ē_worst > E_t − E_rsv: 强制 dock  // 复用
44: return τ_t^{final}, …, ★lang_det, ★α_chunk, ★demo_seed_flag, ★ml_trip, ★demo_trip, ★chunk_trip,
       ★unibot_trip, ★hdmo_trip, ★icfa_trip, ★D_t
```

### 算法 A29：UniBotForward（统一基础模型单一前向，每高层决策步触发）

```
状态：冻结主干参数 Θ_frozen、多模态分词器 Tokenizer、注意力掩码生成器 MaskGen、四头 Head_π/Head_V/Head_W/Head_A
输入：多模态观测 (v_t, l_t, p_t, g_t)、动作历史 a_hist、上下文 C_t
 1: x ← Tokenizer(v_t, l_t, p_t, g_t, a_hist, C_t)            // 统一 Token 化，形状 (N, d)
 2: M ← MaskGen(x)                                             // 生成混合注意力掩码
 3: h ← Transformer_Θ(x, M)                                    // 单一前向，共享注意力
 4: h_act ← h[act_indices]                                     // 动作 Token 位置隐状态
 5: h_cls ← h[cls_index]                                       // CLS Token 隐状态
 6: h_vis ← h[vis_indices]                                     // 视觉 Token 隐状态
 7: h_lang ← h[lang_indices]                                   // 语言 Token 隐状态
 8: a_chunk ← Head_π(h_act)                                    // 动作分块预测
 9: α_chunk ← ConfHead(h_act)                                  // 分块置信度
10: V ← Head_V(h_cls)                                           // 价值估计
11: ŷ ← Head_W(h_vis)                                           // 世界模型预测下一帧
12: s_sem ← Head_A(h_lang)                                      // 语义对齐输出
13: unibot_guard.verify(α_chunk, V, s_sem)                      // 统一模型保险丝
14: return a_chunk, α_chunk, c_chunk, V, ŷ, s_sem
输出：动作分块、分块置信度、分块证书、价值、世界模型预测、语义向量
```

### 算法 A30：HDMOGuard（异构数据配比优化，离线双层 + 在线漂移监控）

```
状态：五源数据集 {D_sim, D_real, D_demo, D_web, D_human}、配比参数 α ∈ R^5、验证集 D_val、
     双层优化器 BilevelOpt、漂移检测器 DriftDetect、配比向量 w = Softmax(α)
// 离线预训练阶段（双层优化）
 1: for epoch in 1..E_outer:
        // 内层：固定 w，训练模型
        Θ* ← argmin_Θ Σ_i w_i L_i(Θ) + λ L_align^data(Θ)       // 分布对齐正则
        // 外层：固定 Θ*，更新 w
        g_α ← ∇_α L_val(Θ*(α))                                 // 隐式梯度（Neumann 级数近似）
        α ← α - η_α g_α
        w ← Softmax(α)
        log('HDMO epoch', epoch, 'w=', w, 'val_loss=', L_val(Θ*))
 2: return Θ*, w_opt

// 在线部署阶段（每 10 min 监控一次）
 3: shift_i ← DriftDetect.current_vs_pretrain(D_i) for each i  // 各源分布 vs 预训练时分布
 4: if max(shift_i) > τ_hdmo:
        hdmo_guard.trip ← true
        trigger_alert('数据配比漂移，建议重新离线优化')
 5: return w_opt, shift_i, hdmo_guard.trip
输出：最优配比向量、各源漂移度、熔断标志
```

### 算法 A31：ICFGuard（上下文少样本适应，部署时构造 + 合法性校验）

```
状态：上下文模板库 TemplateLib、分词器 Tokenizer、合法性校验器 ValidityCheck、异常检测器 AnomalyDetect
输入：任务描述 τ_task、少量演示 D_demo^few (K≤10)、目标状态 s_goal、本体描述 p_new(可选)
// 构造上下文（每新任务/新指令触发）
 1: C_tokens ← []                                             // 上下文 Token 序列
 2: C_tokens.append(Tokenizer.task_token(τ_task))             // 任务描述 Token
 3: for (o_k, a_k) in D_demo^few:                             // 少量演示展开
        C_tokens.extend(Tokenizer.demo_tokens(o_k, a_k))
 4: C_tokens.append(Tokenizer.goal_token(s_goal))             // 目标 Token
 5: if p_new provided: C_tokens.append(Tokenizer.embodiment_token(p_new))  // 跨本体
 6: C ← Concat(C_tokens)                                      // 完整上下文
 7: if not ValidityCheck(C): icfa_guard.trip ← true; C ← C_safe  // 合法性校验
 8: return C

// 在线推理时（每高层决策步，由 UniBot.Forward 调用）
 9: x ← Tokenizer(v_t, l_t, p_t, g_t, a_hist, C)             // 拼接上下文
10: // UniBot 单一前向（见 A29）
11: // 运行时异常监控
12: if AnomalyDetect(a_chunk, V, s_sem): icfa_guard.trip ← true; fallback()
13: return icfa_guard.trip
输出：上下文 Token 序列、合法性标志、运行时熔断标志
```

## 1. 集合与模型规格（第 13 轮增量）

**统一机器人基础模型规格**：

| 项 | 规格 | 说明 |
|---|---|---|
| 主干架构 | Transformer (L=48, d=4096, h=32, MLP=4d) | 约 1.2B 参数，合并原 7+ 网络 |
| 多模态 Token | 视觉 Patch(14×14, 256)、语言(128)、本体(32)、目标(16)、动作历史(50) | 总序列长 ≤ 512 |
| 注意力掩码 | 混合模式：视觉/语言/状态/目标双向、动作因果、上下文前缀全可见 | 支持因果推理+双向编码 |
| 输出头 | π_chunk(动作分块)、V(价值)、W(世界模型)、A(语义对齐) | 共享主干，独立轻量头 |
| 部署格式 | ONNX + TensorRT INT8 量化 | 单前向 ≈ 8 ms @ A100 |
| 预训练目标 | L_act + L_val + L_world + L_sem + L_icl + L_align^data | 六重损失联合优化 |

**异构数据配比优化规格**：

| 项 | 规格 | 说明 |
|---|---|---|
| 五源数据 | Sim(10M)、Real(10K)、Demo(1K)、WebVid(100M)、HumanVid(1M) | 规模跨 4 个数量级 |
| 配比参数 | α ∈ R^5，w = Softmax(α) ∈ Δ^4 | 可学习、可微 |
| 双层优化 | 内层 SGD(Θ)、外层 Adam(α)，隐式梯度 Neumann 近似 K=5 | 每外层步 5 内层步 |
| 分布对齐 | MMD(RBF kernel) 在共享 CLS 特征空间 | 强制五源特征对齐 |
| 在线监控 | 每 10 min 计算各源 Wasserstein 距离 vs 预训练分布 | 漂移超阈值触发重优化告警 |

**上下文少样本适应规格**：

| 项 | 规格 | 说明 |
|---|---|---|
| 上下文模板 | 任务描述(32) + K×演示(每 64) + 目标(16) + 本体(32, 可选) | 总长 ≤ 512，留空间给观测 |
| 演示数 K | 0 (零样本) ~ 10 (少样本) | K=0 仅任务+目标，K≥1 注入演示 |
| 跨本体 Token | URDF 编码 + 关节限位 + 传感器配置 → 32 维 | 预训练时已见过多本体 |
| 部署模式 | 冻结 Θ，仅构造 C 即刻推理 | 零梯度更新，毫秒级适应 |
| 合法性校验 | Token 长度、数值范围、语义一致性、异常模式检测 | 防御提示注入 |

## 2. 符号表（第 13 轮新增）

| 符号 | 定义 | 取值范围 |
|---|---|---|
| $f_\Theta$ | UniBot 统一主干 | Transformer, 1.2B 参数 |
| $\mathbf{x}$ | 多模态 Token 序列 | $\mathbb{R}^{N \times d}, N\leq512$ |
| $\mathbf{M}$ | 混合注意力掩码 | $\{0,1\}^{N \times N}$ |
| $\mathrm{Head}_\pi$ | 动作分块头 | $\mathbb{R}^{d} \to \mathcal{A}^H$ |
| $\mathrm{Head}_V$ | 价值头 | $\mathbb{R}^{d} \to \mathbb{R}$ |
| $\mathrm{Head}_W$ | 世界模型头 | $\mathbb{R}^{d} \to \hat{o}$ |
| $\mathrm{Head}_A$ | 语义对齐头 | $\mathbb{R}^{d} \to \mathcal{S}_{uni}$ |
| $\mathcal{D}_{sim/real/demo/web/human}$ | 五源数据集 | 异构分布 |
| $\boldsymbol{\alpha}$ | 配比对数几率参数 | $\mathbb{R}^5$ |
| $\mathbf{w}$ | 配比权重向量 | $\Delta^4$ (单纯形) |
| $\mathcal{L}_{align}^{data}$ | 分布对齐正则 (MMD) | $\mathbb{R}_{\ge0}$ |
| $C$ | 上下文 Token 序列 | $\mathbb{R}^{N_C \times d}$ |
| $\mathcal{L}_{icl}$ | 上下文学习损失 | 交叉熵/动作 MSE |
| $\mathrm{Tok}_{task/demo/goal/embodiment}$ | 上下文分词器 | 文本/轨迹/状态/URDF → Token |
| $\mathrm{unibot\_guard}$ | 统一模型保险丝 | 节点 |
| $\mathrm{hdmo\_guard}$ | 配比优化保险丝 | 节点 |
| $\mathrm{icfa\_guard}$ | 上下文学习保险丝 | 节点 |
| $\mathrm{trip}_{unibot}$ | 统一模型熔断 | $\{0,1\}$ |
| $\mathrm{trip}_{hdmo}$ | 配比漂移熔断 | $\{0,1\}$ |
| $\mathrm{trip}_{icfa}$ | 上下文异常熔断 | $\{0,1\}$ |

## 3. 复杂度分析

| 模块 | 时间 | 空间 | 部署 |
|---|---|---|---|
| UniBot 主干 A29 | 单前向 O(N²d) ≈ 8 ms (N=512, d=4096) | 1.2B 参数 ≈ 4.8 GB (FP16) | 1-2 Hz 高层决策 |
| HDMO 离线 A30 | 双层优化 ≈ 2000 GPU-hr (一次性) | 五源数据 ≈ 5 TB | 离线预训练阶段 |
| HDMO 在线 A30 | 漂移监控 O(1) ≈ 0.1 ms / 10 min | 配比向量 5×4 bytes | 后台监控 |
| ICFA A31 | 上下文构造 O(K) ≈ 0.5 ms | 模板库 ≈ 10 MB | 每新任务/指令触发 |
| ML-DE-AC 原有 | 继承 ≈ 2.23 ms | 继承 | 100 Hz / 1 Hz |

**每周期新增实时延迟（均摊）**：UniBot 主干前向替代原多网络推理（净增 ≈ +0.15 ms，因合并消除重复编码）+ HDMO 监控均摊 ≈ 0.01 ms + ICFA 上下文构造均摊 ≈ 0.06 ms → **+0.22 ms 均摊**；总计 ≈ **2.45 ms < 20% 截止 (10 ms @ 100 Hz)**。

## 4. 正确性论证（命题 99–102）

**命题 99（统一主干的多模态特征对齐与梯度共享）**：(i) 统一 Token 序列化将视觉/语言/动作/状态/目标映射到共享残差流，共享注意力层实现跨模态信息交换；(ii) 混合注意力掩码保证因果动作预测不泄露未来、双向编码充分融合上下文；(iii) 六重损失联合优化迫使主干学习通用的机器人物理/语义/几何先验，而非模态特定特征。**单一主干消除模块间梯度割裂，涌现跨模态推理与跨任务迁移能力。**

**命题 100（异构数据配比双层优化的最优性与负迁移消除）**：(i) 双层目标 $\min_{\mathbf{w}} \mathcal{L}_{val}(f_{\Theta^*(\mathbf{w})})$ 直接优化下游验证性能，而非代理损失；(ii) 隐式梯度 $\nabla_{\mathbf{w}} \mathcal{L}_{val}$ 精确捕获配比权重对验证损失的影响，避免启发式调参；(iii) 分布对齐正则 $\mathcal{L}_{align}^{data}$ 强制五源特征在共享空间对齐，消除分布偏移导致的负迁移；(iv) 在线漂移监控保证部署期数据分布与预训练假设一致。**配比可学、可微、自适应，实现异构数据正迁移最大化、负迁移最小化。**

**命题 101（上下文少样本适应的零样本泛化与跨本体迁移）**：(i) ICL 预训练目标 $\mathcal{L}_{icl}$ 显式训练模型从上下文 Token 条件化预测动作，涌现上下文学习能力；(ii) 部署时冻结 $\Theta$，仅构造 $C$ 即刻推理，实现零梯度更新适应；(iii) 跨本体 Token $\mathbf{p}_{new}$ 在预训练中已参与多本体联合训练，新本体仅需少量演示对齐动作空间。**冻结主干、上下文即配置、零样本跨任务、少样本跨本体，适应周期从周降为秒。**

**命题 102（十五闸单调收缩与基础模型级联安全）**：U_exec = … ∩ U_instr^ml ∩ U_chunk ∩ U_unibot ∩ U_hdmo ∩ U_icfa，新增 unibot_guard（主干输出一致性/置信度门控）、hdmo_guard（配比漂移门控）、icfa_guard（上下文合法性/运行时异常门控），各闸均导致 U_exec 收缩或 τ_safe=0；UniBot 单一前向消除模块间不一致；HDMO 离线最优配比 + 在线漂移监控双重保障；ICFA 上下文合法性校验 + 运行时异常检测双重防御。**十五闸正交、单调，降级不降安全，基础模型级联故障链可控。**

## 5. 实验设计

**平台**：继承 R12 全部 + **千卡 GPU 集群预训练**（H100×1024）、**异构数据湖**（Sim/Real/Demo/WebVid/HumanVid 完整版）、**多本体实机矩阵**（UR5e/Franka/Allegro/Shadow/Unitree H1/自研 6DoF 臂 + 多款灵巧手）、**上下文攻击测试平台**（提示注入/越狱/分布外上下文）。

**任务**：
- T1–T25：继承 R12；
- T26（新增统一模型）：UniBot 单模型 vs 7+ 独立模块在 50 任务上的参数量/延迟/性能对比；
- T27（新增配比优化）：HDMO 自动配比 vs 固定比例 vs 手工调优在下游任务上的最终性能；
- T28（新增上下文学习）：K-shot (K=0,1,5,10) 适应新任务/新本体成功率、适应时间；
- T29（新增综合压力）：十五闸并发触发下的级联降级安全性、任务完成率。

**K-shot 曲线**：继承维度 + 新增 **预训练数据规模 ∈ {1%, 10%, 100%}**、**配比优化轮数 ∈ {0, 5, 10, 20}**、**上下文演示数 K ∈ {0, 1, 5, 10, 20}**、**本体数 ∈ {1, 3, 5, 10}**。

**基线**：
- B0–B40：继承 R12；
- B41 = UF-HD-IC 去统一主干（保留 7+ 独立模块）；
- B42 = UF-HD-IC 去配比优化（固定 1:1:1:1:1）；
- B43 = UF-HD-IC 去上下文学习（需微调适应）；
- B44 = UF-HD-IC 去分布对齐正则；
- B45 = UF-HD-IC 去跨本体预训练；
- B46 = UF-HD-IC 完整。

**指标**：继承 R12 全部 + 新增：**统一模型参数量压缩比**、**推理延迟对比**、**五源配比最优解收敛曲线**、**验证集性能随配比变化热力图**、**K-shot 适应成功率曲线**、**跨本体零样本成功率**、**上下文攻击鲁棒性 (ASR)**、**十五闸联合 trip 率**、**级联降级安全违规数**。

**消融**：C29（去共享主干 / 去混合掩码 / 去六重损失 / 去世界模型头）、C30（去双层优化 / 去隐式梯度 / 去分布对齐 / 去在线监控）、C31（去 ICL 预训练 / 去任务 Token / 去演示 Token / 去本体 Token / 去合法性校验）逐项关闭；预训练规模、配比轮数、K、本体数扫描。

**预注册假设**：
- H1⁕：T26 下 B46 单模型参数量 ≤ 原 7+ 模块总量 60%，推理延迟 ≤ 原流水线 50%，50 任务平均成功率 ≥ 原流水线 +3%；
- H2⁕：T27 下 B46 HDMO 自动配比在验证集上比固定比例提升 ≥ 5%，比手工调优提升 ≥ 2%，配比权重收敛到 Real/Demo 权重显著 > Sim；
- H3⁕：T28 下 B46 K=0 零样本新任务成功率 ≥ 75%，K=5 少样本 ≥ 90%，K=10 ≥ 95%，适应时间 ≤ 1 s（含上下文构造）；
- H4⁕：T28 跨本体 (5→1 新本体) K=10 成功率 ≥ 85%，K=0 零样本 ≥ 60%；
- H5⁕：T29 十五闸并发触发下 B46 任务成功率 ≥ 85%，安全违规 = 0，全流程 fallback 触发率 ≤ 2%；
- H6⁕：全流程每周期总延迟 ≤ 2.45 ms，十五闸全链路安全违规 = 0。

## 6. 风险表

| 风险 | 触发条件 | 监控指标 | 缓解 |
|---|---|---|---|
| 多模态特征冲突/崩塌 | 视觉/语言/动作梯度方向对抗、共享层特征方差坍缩 | 模态间梯度余弦相似度、特征方差、注意力熵 | 梯度手术、模态特定适配器、损失权重动态平衡、特征正交正则 |
| HDMO 双层优化局部最优 | 配比权重塌缩到单一源、隐式梯度估计偏差大、验证集代理失效 | 配比权重分布熵、内外层损失曲线、验证集相关性 | 多初始化重启、Entropy 正则防塌缩、大批量验证集、元学习初始化 α |
| 上下文提示注入攻击 | 恶意构造上下文劫持动作输出、越狱模板、分布外上下文 | 上下文合法性校验失败率、运行时动作异常分数 | 严格 Token 长度/数值/语义校验、上下文沙箱隔离、异常检测器集成 |
| ICL 幻觉动作 | 分布外任务/上下文导致模型输出合理但错误的动作 | 动作分布 OOD 分数、价值头 V 与实际回报偏差 | 价值头一致性检查、低置信度回退 SafeChunk、人工确认阈值 |
| 跨本体适应负迁移 | 新本体动作空间差异大、预训练本体覆盖不足 | 跨本体零样本成功率、少样本收敛曲线 | 扩充预训练本体多样性、本体 Token 增强、残差适配器微调 |
| 十五闸共谋失效 | 特征崩塌+配比失效+上下文失控+云端失效+几何化失效+时空同步失效 | 联合 trip 标志、级联故障路径、U_exec 体积收缩速度 | 分层熔断优先级、硬件 L0 通道最终兜底、形式化验证闸逻辑、冗余独立验证 |

## 7. 当前最大风险

**统一主干若在五源异构数据上出现「模态冲突」（视觉特征主导语言、动作分布模式碰撞），会导致共享注意力层梯度方向对抗、特征崩塌；HDMO 双层优化若陷入局部最优（配比权重塌缩到单一源），会失去异构数据互补优势、退化为单源训练；ICFA 上下文学习若对提示词分布敏感（分布外上下文导致幻觉动作），会使得零样本部署不可控，三重风险叠加时「特征崩塌→配比失效→上下文失控」形成基础模型级联故障，十五闸单调收缩可能失效。**
<!-- ARTIFACT:END -->