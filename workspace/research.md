# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 第 3 轮（灵感词：决策规划 / 语音合成 / 自监督学习）

**核心迭代**：在 SIM-INTERACT（第 2 轮：平衡控制 / 轨迹优化 / 开放词汇）之上做叠加式升级，命名为 **SIM-INTERACT-PVS**（Plan–Verbalize–Self-supervise），三个维度：

1. **决策规划 → 单步贪心升级为分层滚动规划**：LLM 把指令分解为子目标序列 $\mathcal{G}=\{g_1,\dots,g_M\}$，控制帧仅对当前子目标 $g_k$ 跑第 2 轮完整门控管线（唯一语义改动：critic 条件从 $z_{lang}$ 细化为 $z_{g_k}$，是「全局一致 ∧ 阶段一致」的加强而非替换）；新增两阶段前瞻价值 $Q_j = \hat R_{sim,j}^{opt}(z_{g_k}) + \lambda_P \max_{j'} \hat R_{sim,j'}^{opt}(z_{g_{k+1}})$ 与进度不回退门控 $c_{prog}$，解决多阶段指令表达、动作抖动与 h=3 视野不足。$\lambda_P = 0$ 时精确退化为第 2 轮行为。

2. **语音合成 → 解释-环回审计通道**：Verb 把「当前子目标 + 拟执行动作 + 置信度」转成自然语言解释并由 TTS 播报（对操作员状态透明 + 澄清入口）；解释文本重新编码为 $z_{vc}^{txt}$ 与 $z_{lang}$ 做环回余弦审计 $c_{vc}$，专门捕捉「嵌入相似但理解错误」的深层语义漂移（$c_{LA}/c_{sim}$ 在共享错误嵌入时均无法检测的理解层错误）；声学全环回 ASR(TTS(·)) 在空闲时隙离线校验 TTS 质量。$c_{vc}=0$ 不硬否决，而是触发澄清/重规划——必要条件信号按保守方向使用。

3. **自监督学习 → 无标注校准回路（后台）**：前向动力学回归 $\mathcal{L}_{dyn}$、时序对比 $\mathcal{L}_{NCE}$、进度函数时间回归 $\mathcal{L}_\rho$（子目标窗口内归一化剩余时间即天然标签，无需人工标注）、解释环回一致性 $\mathcal{L}_{cyc}$；全部更新走影子评估 Promotion 协议（固定验证集 + 独立真值探针 + 通过率安全带，不劣化才热替换，否则自动回滚）；C15 硬防火墙不依赖任何学习组件，SSL 在结构上不可能削弱最终安全闸门。

**耦合关系**：规划产出子目标窗口（为 $\mathcal{L}_\rho$ 提供分段监督）→ 语音环回产生 $\mathcal{L}_{cyc}$（为嵌入空间提供对齐信号）→ SSL 校准 Critic/$\hat\rho_\chi$/Enc_g（反哺规划与全部门控）。三者构成「计划给监督、解释给信号、自监督给精度」的正循环，而非三个孤立模块。

**下轮遗留**：Decomp 与 $\hat\rho_\chi$ 的真机联合标定协议、语音打断（barge-in）语义与 TTS 延迟预算、SSL 独立真值探针集构建与防污染审计、子目标级 sim-to-real 统一回归测试床、多任务计划缓存与跨 episode 迁移。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## SIM-INTERACT-PVS 仿真锚定 · 分层决策规划 · 语音闭环 · 自监督校准算法设计（第3轮迭代）

> 灵感循环 · 第 3 轮（灵感词：决策规划 / 语音合成 / 自监督学习）。在第 2 轮 SIM-INTERACT（平衡控制 / 轨迹优化 / 开放词汇）与 A.2.2 Uni-Space-HSA 三重约束场、C15 CAAG 防火墙之上叠加：不改变第 2 轮任何既有门控语义，新增（i）分层决策规划层、（ii）语音合成解释-环回通道、（iii）自监督学习后台校准回路。

### 设计动机

- 第 2 轮管线是**单步贪心**：每个控制帧独立选动作，h=3 短滚动只能验证「当前帧局部语义」，无法表达多阶段指令（「把杯子放到托盘，再推进抽屉」），没有任务进度概念，动作可合法地抖动/绕环。
- 语义错配最隐蔽的形态是**理解层错误**：指令被错误解析后，$c_{LA}$（嵌入余弦）与 $c_{sim}$（critic 打分）可能在错误理解上自洽通过（共享同一套错误嵌入）。强制机器人说出自己的理解并把解释重新编码回嵌入空间做环回审计，是嵌入体系内少数能暴露此类错误的信号。
- critic、前向动力学、进度函数需要监督信号，人工标注昂贵且覆盖不足；交互数据中的时序结构（相邻帧、段内剩余时间、解释环回）提供天然无标注监督。

### 符号定义

（继承第 2 轮全部符号：$z_{lang}, z_{action,j}, c_{LA,j}, \pi_\theta, \text{SimRollout}, c_{sim}, \gamma_{int}, z_{corr}, z'_{lang}, c_{int}, \Delta\omega_j, c_{bal}, \mathcal{T}_{opt}, \hat R_{sim}^{opt}, \text{OpenVLM}, \alpha_{vocab}$ 等；新增：）

**决策规划：**
- $\mathcal{G} = \text{Decomp}(z_{lang}) = \{g_1, \dots, g_M\}$：LLM 指令分解的子目标序列（事件触发：新指令或重规划时调用）
- $z_{g_m} = \text{Enc}_g(g_m) \in \mathbb{R}^{d_l}$：子目标嵌入（与 $z_{lang}$ 同空间）
- $k \in \{1..M\}$：当前活动子目标索引；$\rho_{done} \in (0,1)$：子目标完成阈值
- $\hat\rho_\chi(x, z_g) \in [0,1]$：自监督训练的子目标进度函数（附带输出置信度 $\kappa_\rho$）
- $\delta_{prog} \in [0,1)$：进度容差；$\tau_\rho$：进度函数置信度下限
- $c_{prog,j} = \mathbb{1}\{\hat\rho_\chi(x_{next,j}, z_{g_k}) \ge \hat\rho_\chi(x_{curr}, z_{g_k}) - \delta_{prog}\} \lor \kappa_\rho < \tau_\rho$：进度不回退门控（置信度不足时软失效）
- $Q_j = \hat R_{sim,j}^{opt}(z_{g_k}) + \lambda_P \cdot \max_{j' \in \mathcal{S}_j} \hat R_{sim,j'}^{opt}(z_{g_{k+1}})$：两阶段前瞻价值；$\mathcal{S}_j$ 为以 $j$ 的优化终态 $\hat x_{j,h}^{opt}$ 为初态稀疏采样的后继候选集（$|\mathcal{S}_j| = C'$），$\lambda_P \in [0, 0.5]$
- $\text{Replan} \equiv \{\forall j: \tilde w_j = 0\} \lor \{\hat\rho_\chi \text{ 停滞} > N_{stall}\} \lor \{c_{vc} = 0\} \lor \{\text{操作员打断}\}$：重规划触发条件

**语音合成闭环：**
- $s_{plan} = \text{Verb}_\eta(z_{g_k}, a^*, \gamma_{int})$：解释生成器，将当前子目标、拟执行动作与置信度转为自然语言
- $z_{vc}^{txt} = \text{Enc}_g(s_{plan})$：解释文本环回嵌入（运行时，逐子目标事件触发）
- $z_{vc}^{ac} = \text{Enc}_{ASR}(\text{TTS}(s_{plan}))$：声学全环回嵌入（空闲时隙离线计算，校验 TTS 可懂度并回填 $\mathcal{L}_{cyc}$ 数据）
- $c_{vc} = \mathbb{1}\{\cos(z_{lang}, z_{vc}^{txt}) > \tau_{vc}\}$：理解环回一致性审计（失败不否决动作，转入步骤 4 澄清/重规划）

**自监督学习（后台）：**
- $\mathcal{B}_{ul}$：无标注交互缓冲（sim + 真机回放，$\{(x_t, a_t, x_{t+1})\}$，无成功/语义标签）
- $\mathcal{L}_{dyn} = \| f_\phi(x_t, a_t) - x_{t+1} \|_2^2$：前向动力学自监督回归
- $\mathcal{L}_{NCE}$：时序对比损失（正对 = 相邻帧 latent 表示，负对 = 批内非相邻）
- $\mathcal{L}_{\rho} = \text{Huber}(\hat\rho_\chi(x_t, z_{g_k}),\ 1 - t/T_m)$：进度监督（子目标窗口内归一化剩余时间，天然无标注）
- $\mathcal{L}_{cyc} = 1 - \cos(\text{Enc}_g(\text{Verb}_\eta(z)), z)$：解释环回一致性损失（采样自 $\mathcal{B}_{ul}$ 中高置信片段）
- $\mathcal{L}_{SSL} = \lambda_d \mathcal{L}_{dyn} + \lambda_n \mathcal{L}_{NCE} + \lambda_\rho \mathcal{L}_{\rho} + \lambda_c \mathcal{L}_{cyc}$
- **Promotion 协议**：固定影子验证集 $\mathcal{V}_{fix}$（含独立真值探针，与训练数据严格隔离）；候选参数仅在 $\mathcal{V}_{fix}$ 全指标不劣化、门控通过率位于安全带 $[\eta_{lo}, \eta_{hi}]$ 内时热替换，否则自动回滚。

### 算法步骤

**步骤 0 - 分层计划维护（新增：决策规划）**
```
if 新指令 or Replan:
    G = Decomp(z_lang)                    # LLM 分解，O(|task|)，事件触发
    TTS 播报计划摘要，操作员语音/文本确认  # 与步骤 4.5 共用语音通道
    k = 1
z_g = Enc_g(g_k)                          # 缓存，摊还 O(1)
```

**步骤 1 - 语言编码（继承第 2 轮步骤 1）**
```
z_lang = LLM_encode(task_description)
z_action_j = MLP_action(a_j)
c_LA_j = cos_sim(z_lang, z_action_j) > τ_LA   # 全局语义门控保持不变
```

**步骤 2 - 策略采样与短时滚动（继承；critic 条件细化为 z_g_k）**
```
a_j ~ π_θ(a | x_curr, z_g_k), j = 1..C
{x̂_j,t}_{t=1}^h = SimRollout(x_curr, a_j, h)   # h=3 不变
R̂_sim_j = Critic_ψ({x̂_j,t}, z_g_k)
```

**步骤 2.5 - 平衡检查（继承第 2 轮，逐字不变）**
```
c_bal_j = ||Δω_j|| < ω_max ∧ CoM(x_curr + Δx_j) ∈ P_support(x_curr)
```

**步骤 3 - 物理可达性 + 能力匹配（继承第 2 轮，逐字不变）**
```
x_next_j = FK(x_curr, a_j)
c_phy_j = IK_feasible(x_next_j, joint_limits) ∧ obstacle_free(x_next_j, sdf)
T_j = Δt_ctrl · Σ(r_d · Δa_j²);  T_max = f(Battery, Thermal);  c_cap_j = T_j < T_max
```

**步骤 3.5 - 轨迹优化（继承第 2 轮；critic 条件同步换 z_g_k）**
```
{x̂_j,t^opt} = T_opt(a_j, z_g_k, h)
R̂_sim,j^opt = Critic_ψ({x̂_j,t^opt}, z_g_k);  c_sim_j = R̂_sim,j^opt > τ_sim
```

**步骤 3.7 - 两阶段前瞻（新增：决策规划）**
```
取 R̂_sim,j^opt 排名前 K_j 的候选（K_j=3）：
  以 x̂_j,h^opt 为初态，采样 C'=2 个后继动作，滚动+打分 → V_succ
Q_j = R̂_sim,j^opt + λ_P · max V_succ          # λ_P ≤ 0.5，稀疏乐观偏差受控
```

**步骤 3.8 - 进度门控（新增：决策规划）**
```
c_prog_j = ρ̂(x_next_j, z_g_k) ≥ ρ̂(x_curr, z_g_k) − δ_prog
若 κ_ρ < τ_ρ：门控软失效（按 1 处理，交由澄清通道兜底）
```

**步骤 4 - 交互置信度与澄清闭环（继承第 2 轮；触发条件追加）**
```
γ_int = Confidence(z_lang, {Q_j})
触发条件：γ_int < τ_int ∨ c_vc = 0 ∨ 进度停滞 > N_stall
（OpenVLM 开放词汇编码、z'_lang 融合、重算评分等逻辑逐字继承第 2 轮）
```

**步骤 4.5 - 语音解释闭环（新增：语音合成）**
```
s_plan = Verb(z_g_k, a_best, γ_int)            # 逐子目标事件触发
z_vc^txt = Enc_g(s_plan); c_vc = cos(z_lang, z_vc^txt) > τ_vc
TTS(s_plan) 播报给操作员（状态透明 + 澄清入口）
空闲时隙：z_vc^ac = ASR(TTS(s_plan))，离线校验声学环路并计入 L_cyc 数据
```

**步骤 5 - 谐波选择（继承第 2 轮；评分换 Q_j，门控追加 c_prog_j）**
```
w̃_j = w_j · σ(−β_adv·max(0,m_th−m_j)) · σ(−β_bal·||Δω_j||) · σ(−β_tra·ℒ_traj)
       · c_LA_j · c_sim_j · c_phy_j · c_cap_j · c_int_j · c_prog_j
# regret 剪枝、软 fallback、归一化、收缩 c 继承 A.2.1
# c_vc=0 不进入本式：已转入步骤 4 澄清/重规划
```

**步骤 6 - 子目标推进与自监督更新（新增，异步）**
```
if ρ̂(x_curr, z_g_k) > ρ_done: k ← k+1（k>M → 任务完成，TTS 播报收尾）
后台：minibatch ~ B_ul，梯度步更新 L_SSL（f_φ, Critic_ψ, ρ̂_χ, Enc_g, Verb_η）
影子评估 → Promotion / 回滚
```

### 复杂度分析

| 环节 | 计算复杂度 | 说明 |
|---|---|---|
| Decomp 分解 | O(|task|) | 事件触发（新指令/重规划），摊还 ≈0/帧 |
| 语言/子目标编码 | O(|task| + C·d_act) | 继承，GPU <1ms |
| 动作采样 + sim rollout + critic | O(C·h·(d_state+d_critic)) | 继承，~3–4ms |
| 平衡检查 | O(1) | 继承，<0.1ms |
| 轨迹优化 | O(C·h·d_critic) | 继承，~1ms |
| 两阶段前瞻 | O(K_j·C'·h·d_critic) | K_j=3, C'=2 稀疏采样，~1–2ms |
| 进度门控 | O(C·d_state) | 小网络前向，<0.2ms |
| FK+碰撞 / 能耗 / OpenVLM / 交互 | 继承第 2 轮 | 不变 |
| 语音解释 | O(|s_plan|) | 事件触发（逐子目标），TTS ~5–15ms，不计入常规帧预算 |
| SSL 更新 | O(batch·(d_state+d_critic)) | 后台异步，不占控制帧 |
| **总体（常规帧）** | **<17ms** | 第 2 轮 <14ms + 前瞻 ~2ms + 进度 ~0.2ms |

### 正确性论证

- **分层规划的局部优势**：$Q_j$ 在与第 2 轮相同的 critic 下做两阶段前瞻；当 $\lambda_P \ge 0$ 且后继采样无偏时，期望意义上不劣于纯贪心（$\lambda_P = 0$ 精确退化为第 2 轮）。$\max$ 的稀疏乐观偏差由 $\lambda_P \le 0.5$ 上界与 C15 兜底约束。
- **语义不变量的继承性**：$c_{LA}$ 保持对全局 $z_{lang}$ 门控；$c_{sim}$ 条件从 $z_{lang}$ 细化为 $z_{g_k}$ 是唯一语义改动点——「全局一致 ∧ 当前阶段一致」的加强而非替换。
- **进度单调性**：若 $\hat\rho_\chi$ 正确，非回退门控消除抖动/绕环，且每子目标进度单调不减、有上界 1，配合重规划触发构成良序推进。$\hat\rho_\chi$ 错误由 $\delta_{prog}$ 余量、置信度软失效、澄清兜底三重缓解。
- **语音环回审计**：若 $\text{Enc}_g \circ \text{Verb}$ 在解释流形上近似恒等，则 $\cos(z_{lang}, z_{vc}^{txt}) > \tau_{vc}$ 是「理解未漂移」的必要条件（非充分），故 $c_{vc} = 0$ 只触发澄清/重规划而不硬否决——审计信号按保守方向使用。
- **自监督安全性**：$\mathcal{L}_{dyn}/\mathcal{L}_{NCE}/\mathcal{L}_\rho$ 仅用时序结构，无标签泄漏；$\mathcal{L}_{cyc}$ 仅在高置信片段上拉齐嵌入流形；任何被 SSL 更新的模型必须通过影子评估（固定 $\mathcal{V}_{fix}$ + 独立真值探针 + 通过率安全带）才能上线，否则回滚。**C15 硬防火墙不依赖任何学习组件，SSL 在结构上不可能削弱最终安全闸门。**
- **继承不变量**：Euler 误差界 $O(L_v/K \cdot e^{L_v})$、能力约束 $T_j < T_{max}$、C15 fallback 语义全部保留；第 2 轮全部风险缓解措施继续生效。

### 实验设计（新增）

- **E-P1 计划质量**：32 任务 × 多阶段指令子集，Decomp 人工评审通过率 ≥ 90%；错分指令在 ρ 停滞 + c_vc 下的重规划召回 ≥ 80%。
- **E-P2 前瞻收益**：与 λ_P=0（第 2 轮行为）A/B 对照，多阶段任务成功率提升 ≥ 5pp，单阶段任务无回归（Δ ≤ 1pp）。
- **E-P3 环回审计**：构造 200 条「指令-错误理解」对抗对，c_vc 检出率 ≥ 70%，合法改写误报率 ≤ 10%。
- **E-P4 SSL 影子协议**：V_fix 上 100 次热替换演练，0 次安全性指标劣化上线；注入污染数据演练回滚触发率 100%。

### 已知风险

| 风险 | 概率 | 缓解 |
|---|---|---|
| Sim-to-real gap / 交互阻塞 / 修正歧义 / h 累积误差 / 门控叠加降通过率 / 平衡域差 / trajopt 过拟合 / OpenVLM 失配 | 同第 2 轮 | 同第 2 轮缓解；另加统一影子回归测试床 |
| Decomp 子目标切分错误并沿计划传播 | 中 | 开局 TTS 播报计划 + 操作员确认；ρ 停滞 / c_vc=0 / 全零权重触发重规划；操作员打断通道 |
| 前瞻 max 的稀疏乐观偏差 | 低 | λ_P ≤ 0.5；离线密集采样校准 λ_P；C15 兜底 |
| ρ̂ 系统性偏差导致误禁/误放 | 中 | δ_prog 余量；κ_ρ < τ_ρ 时软失效；澄清兜底；影子评估回归 |
| c_vc 对合法改写误报（解释嵌入距离敏感） | 中 | τ_vc 校准；误报仅触发澄清非否决；Enc_g 经 Procrustes + L_cyc 微调 |
| **SSL 自训练闭环误差相互确认** | **中** | **固定影子集 + 独立真值探针（人工标注小样本、与训练数据严格隔离）+ 通过率安全带 + 自动回滚** |
| TTS/ASR 声学环回噪声 | 低 | 声学环回仅离线；运行时只用文本环回 |
| 帧预算膨胀（14→17ms） | 低 | 前瞻稀疏化；语音/Decomp 事件触发；SSL 后台化；超预算自动降级回第 2 轮配置 |

**本轮最大风险**：新增三个学习组件（Decomp、$\hat\rho_\chi$、Verb）与 SSL 自训练回路共享数据与嵌入空间，误差可能相互确认形成「自洽但错误」的闭环——三者同时漂移而各自门控仍然通过，只能依赖独立真值探针与影子回滚作为最后防线。
<!-- ARTIFACT:END -->
