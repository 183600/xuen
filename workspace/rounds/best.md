# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 第 4 轮（灵感词：伦理审查 / 关节空间控制 / 扩散策略）

**核心迭代**：在 SIM-INTERACT-PVS（第 3 轮：分层决策规划 / 语音闭环 / 自监督校准）之上做叠加式升级，命名为 **SIM-INTERACT-PVS-EJD**（Ethical–Joint–Diffusion），三个维度叠加，不改变第 3 轮任何既有门控语义，仅在步骤 0/2/2.5/3/3.9/4/4.5/5/6 新增增量层，C15 兜底保持为最终硬闸门：

1. **伦理审查 → 伦理门控三态审查（新增步骤 3.9，步骤 4/4.5/5 关联）**：引入人类价值约束集 $\mathcal{C}_{eth}$ 与伦理批评者 $Critic_{eth}$，对每个关节空间动作候选做「允许 / 软确认 / 禁止」三态审查。禁止项（$r_{eth}>\tau_{eth}^{hard}$）直接置零权重并触发 C15 兜底；软确认项（$\tau_{eth}^{soft}<r_{eth}\le\tau_{eth}^{hard}$）进入步骤 4 澄清通道，由操作员通过 TTS/文本确认后方可执行。伦理审查独立于语义门控（$c_{LA}/c_{sim}/c_{vc}$），封堵「语义正确但伦理违规」的盲区。

2. **关节空间控制 → 动作空间迁移至关节域（步骤 2/2.5/3 重构）**：策略输出关节增量 $\Delta q\in\mathbb{R}^{n_j}$（替代末端笛卡尔 $\Delta x$）；FK/IK、碰撞与平衡检查在关节域执行；雅各比奇 $J(q)$ 映射任务空间与关节空间；关节限位 $q\in[q_{min},q_{max}]$、力矩上限 $\|\tau_q\|_\infty\le\tau_{max}$、奇异点回避 $\sigma_{min}(J)>\sigma_{th}$ 作为硬约束。避免 IK 多解与奇异性，提升运动学保真度与 sim-to-real 一致性。

3. **扩散策略 → 条件扩散策略替代单点策略采样（步骤 2 重构）**：$\pi_{diff}(a_{1:H}|x,z_{g_k},z_{lang})$ 经 DDIM $N_{diff}$ 步去噪生成多模态动作片段，取首帧（或整片段）进入滚动；以 $z_{lang}$ 做 classifier-free guidance 提升语义依从。扩散的多模态分布更适合复杂操作的多解空间，与 critic 评分解耦。

**耦合关系**：扩散策略生成关节空间动作片段 → 伦理审查三态门控 → 关节域 FK/平衡/进度/critic 评分 → 谐波选择。Round 3 的语音通道复用于播报伦理确认与计划摘要；SSL 后台新增 $\mathcal{L}_{diff}$ 并对 $Critic_{eth}$ 做影子评估。三者与 PVS 构成「扩散生成多解、关节空间保真执行、伦理审查硬约束」的正循环。

**下轮遗留**：伦理约束集 $\mathcal{C}_{eth}$ 的真机标注协议与伦理批评者对齐、关节空间 sim-to-real 动力学偏差标定、DDIM 步数与帧预算的 trade-off、伦理软确认的操作员响应超时策略、扩散–critic 分布错位检测。

**本轮最大风险**：伦理审查与扩散策略的多模态输出可能形成「伦理洗白」闭环——扩散生成的动作在 $Critic_{eth}$ 分数下看似合规，而 $Critic_{eth}$ 本身在 SSL 自训练中与扩散分布共同漂移，导致「自洽但不道德」的动作通过全部门控；仅能依赖独立真值探针、影子回滚与 C15 硬闸门作为最后防线。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## SIM-INTERACT-PVS-EJD 仿真锚定 · 伦理审查 · 关节空间控制 · 扩散策略算法设计（第4轮迭代）

> 灵感循环 · 第 4 轮（灵感词：伦理审查 / 关节空间控制 / 扩散策略）。在第 3 轮 SIM-INTERACT-PVS（分层决策规划 / 语音闭环 / 自监督校准）与 C15 CAAG 防火墙之上叠加：不改变第 3 轮任何既有门控语义，新增（i）伦理审查三态门控、（ii）关节空间控制动作域、（iii）条件扩散策略生成层。

### 设计动机

- 第 3 轮管线在末端笛卡尔空间做单点动作采样，缺乏对人类价值约束的显式审查，存在「语义可通过但伦理违规」的盲区（如动作语义正确但会进入人体禁区或对易碎物体施力过大）。
- 笛卡尔空间 IK 多解与奇异点导致动作抖动与 sim-to-real 不一致；关节空间控制将 FK/IK/碰撞/平衡下沉至关节域，消除多解歧义。
- 单点策略 $\pi_\theta$ 难以覆盖复杂操作的多模态动作分布；条件扩散策略经 DDIM 去噪生成多解片段，与 critic 评分解耦，扩大可行动作集。

### 符号定义

（继承第 3 轮全部符号：$z_{lang}, z_{g_k}, z_{action,j}, c_{LA,j}, c_{sim}, \gamma_{int}, \hat R_{sim}^{opt}, \text{SimRollout}, \text{Enc}_g, \text{Verb}_\eta, \hat\rho_\chi, c_{prog}, Q_j, \lambda_P, c_{vc}, \mathcal{L}_{SSL}, \mathcal{V}_{fix}$ 等；新增：）

**伦理审查：**
- $\mathcal{C}_{eth}=\{c^{(e)}_1,\dots,c^{(e)}_E\}$：人类价值/伦理约束集（禁止进入人体禁区、禁止对易碎对象施力过大、禁止强力碰撞、要求最小阻力路径等）
- $Critic_{eth}(x,a,z_{lang})\in[0,1]$：伦理风险分数，越高风险越大；在影子集上与独立真值探针对齐
- $\tau_{eth}^{soft},\tau_{eth}^{hard}\in[0,1]$：软确认阈值与硬禁止阈值，$0\le\tau_{eth}^{soft}<\tau_{eth}^{hard}\le1$
- $r_{eth,j}=Critic_{eth}(x_{curr},a_j,z_{lang})$；三态：
  - $r_{eth,j}\le\tau_{eth}^{soft}$：允许，$c_{eth,j}=1$
  - $\tau_{eth}^{soft}<r_{eth,j}\le\tau_{eth}^{hard}$：软确认，$c_{eth,j}=0.5$，进入步骤 4 澄清通道
  - $r_{eth,j}>\tau_{eth}^{hard}$：禁止，$c_{eth,j}=0$，权重置零（C15 兜底）
- $\mathcal{M}_{eth}\in\{0,1\}$：伦理安全模式开关，$\exists j:c_{eth,j}=0\land \tilde w_j=0\ \forall j\implies\mathcal{M}_{eth}=1$

**关节空间控制：**
- $q\in\mathbb{R}^{n_j}$：关节位置；$\dot q,\ddot q$：速度/加速度；$\tau_q\in\mathbb{R}^{n_j}$：关节力矩
- $a_j=\Delta q_j\in\mathbb{R}^{n_j}$：关节增量动作（替代笛卡尔 $\Delta x$）
- $FK(q):\mathbb{R}^{n_j}\to SE(3)$；$J(q)\in\mathbb{R}^{6\times n_j}$：雅各比奇
- $q_{min},q_{max}$：关节限位；$\tau_{max}$：力矩上限；$\sigma_{th}$：奇异点回避阈值
- $c_{phy,j}=\mathbb{1}\{q_{curr}+\Delta q_j\in[q_{min},q_{max}]\}\land\mathbb{1}\{\|\tau_q(q_{curr},\Delta q_j)\|_\infty\le\tau_{max}\}\land\mathbb{1}\{\sigma_{min}(J(q_{curr}))>\sigma_{th}\}\land\text{obstacle\_free}(FK(q_{curr}+\Delta q_j),sdf)$
- $c_{bal,j}=\|\Delta\omega_j\|<\omega_{max}\land CoM(q_{curr}+\Delta q_j)\in P_{support}(q_{curr})$

**扩散策略：**
- $\pi_{diff}(a_{1:H}|x,z_{g_k},z_{lang})$：条件扩散策略，生成动作片段长度 $H$（关节增量序列）
- 扩散前向：$a_t=\sqrt{\bar\alpha_t}\,a_{1:H}+\sqrt{1-\bar\alpha_t}\,\epsilon,\ \epsilon\sim\mathcal{N}(0,I)$
- 去噪网络 $\epsilon_\theta(a_t,t,x,z_{g_k},z_{lang})$；损失 $\mathcal{L}_{diff}=\mathbb{E}_{t,a,\epsilon}[\|\epsilon-\epsilon_\theta(a_t,t,x,z_{g_k},z_{lang})\|_2^2]$
- DDIM $N_{diff}$ 步采样生成 $C$ 条片段，取首帧 $a_j=\hat a_{j,1}$ 进入 rollout（或整片段 rollout）；classifier-free guidance 以 $z_{lang}$ 条件化
- $\mathcal{L}_{SSL}$ 新增 $\lambda_{diff}\mathcal{L}_{diff}$，$Critic_{eth}$ 并入影子评估

### 算法步骤

**步骤 0 - 分层计划维护（继承第 3 轮；新增伦理简报）**
```
if 新指令 or Replan:
    G = Decomp(z_lang)
    TTS 播报计划摘要 + 伦理约束提醒（$\mathcal{C}_{eth}$ 摘要），操作员确认
    k = 1
z_g = Enc_g(g_k)
```

**步骤 1 - 语言编码（继承第 3 轮，不变）**
```
z_lang = LLM_encode(task_description)
c_LA_j = cos_sim(z_lang, z_action_j) > τ_LA
```

**步骤 2 - 扩散策略采样与关节空间动作生成（替换第 3 轮步骤 2）**
```
{â_{j,1:H}}_{j=1..C} ~ π_diff(· | x_curr, z_g_k, z_lang)   # DDIM N_diff 步，CFG 以 z_lang 条件
a_j = â_{j,1}                          # 关节增量，取首帧（或整片段入 rollout）
z_action_j = MLP_action(a_j)
{x̂_{j,t}}_{t=1}^h = SimRollout(x_curr, a_j, h)            # 关节域仿真滚动，h=3
R̂_sim_j = Critic_ψ({x̂_{j,t}}, z_g_k)
```

**步骤 2.5 - 关节域平衡与动力学可达（替换第 3 轮步骤 2.5）**
```
q_next,j = q_curr + Δq_j
c_bal_j = ||Δω_j|| < ω_max ∧ CoM(q_next,j) ∈ P_support(q_curr)
c_phy_j = 关节限位 ∧ 力矩上限 ∧ 奇异点回避 ∧ 碰撞自由   # 关节域硬约束
```

**步骤 3 - 物理可达性 + 能力匹配（继承；FK 在关节域）**
```
x_next_j = FK(q_next,j)                          # 关节域 FK → 任务空间位姿
T_j = Δt_ctrl · Σ(r_d · Δq_j²);  c_cap_j = T_j < T_max
```

**步骤 3.5 - 轨迹优化（继承；critic 条件 z_g_k，关节域）**
```
{x̂_{j,t}^{opt}} = T_opt(a_j, z_g_k, h)
R̂_sim,j^{opt} = Critic_ψ({x̂_{j,t}^{opt}}, z_g_k);  c_sim_j = R̂_sim,j^{opt} > τ_sim
```

**步骤 3.7 - 两阶段前瞻（继承第 3 轮，不变）**
```
取 R̂_sim,j^{opt} 排名前 K_j 的候选（K_j=3）：
  以 x̂_{j,h}^{opt} 为初态，采样 C'=2 个后继动作，滚动+打分 → V_succ
Q_j = R̂_sim,j^{opt} + λ_P · max V_succ          # λ_P ≤ 0.5，稀疏乐观偏差受控
```

**步骤 3.8 - 进度门控（继承第 3 轮，不变）**
```
c_prog_j = ρ̂(x_next_j, z_g_k) ≥ ρ̂(x_curr, z_g_k) − δ_prog
若 κ_ρ < τ_ρ：门控软失效（按 1 处理，交由澄清通道兜底）
```

**步骤 3.9 - 伦理审查三态门控（新增：伦理审查）**
```
r_eth,j = Critic_eth(x_curr, a_j, z_lang)
c_eth,j = 1            if r_eth,j ≤ τ_eth^soft       # 允许
c_eth,j = 0.5          if τ_eth^soft < r_eth,j ≤ τ_eth^hard  # 软确认 → 步骤 4 澄清
c_eth,j = 0            if r_eth,j > τ_eth^hard      # 禁止 → 权重置零，C15 兜底
```

**步骤 4 - 交互置信度与澄清闭环（继承；触发条件追加伦理软确认）**
```
γ_int = Confidence(z_lang, {Q_j})
触发条件：γ_int < τ_int ∨ c_vc = 0 ∨ 进度停滞 > N_stall ∨ ∃j: c_eth,j = 0.5
# 软确认项由操作员通过 TTS/文本确认后方可入谐波选择
```

**步骤 4.5 - 语音解释闭环（继承；新增伦理说明）**
```
s_plan = Verb(z_g_k, a_best, γ_int, r_eth,best)   # 播报子目标、动作、置信度、伦理风险等级
z_vc^txt = Enc_g(s_plan); c_vc = cos(z_lang, z_vc^txt) > τ_vc
TTS(s_plan) 播报（状态透明 + 伦理确认入口）
```

**步骤 5 - 谐波选择（继承；门控追加 c_eth,j，软确认收缩）**
```
w̃_j = w_j · σ(−β_adv·max(0,m_th−m_j)) · σ(−β_bal·||Δω_j||) · σ(−β_tra·ℒ_traj)
       · c_LA_j · c_sim_j · c_phy_j · c_cap_j · c_int_j · c_prog_j · c_eth_j
# c_eth_j = 0 时权重置零（C15 兜底）；c_eth_j = 0.5 时权重收缩并等待操作员确认
# regret 剪枝、软 fallback、归一化、收缩 c 继承 A.2.1
```

**步骤 6 - 子目标推进与自监督更新（继承；新增 L_diff、Critic_eth 影子评估）**
```
if ρ̂(x_curr, z_g_k) > ρ_done: k ← k+1（k>M → 任务完成，TTS 播报收尾）
后台：minibatch ~ B_ul，梯度步更新 L_SSL = λ_d L_dyn + λ_n L_NCE + λ_ρ L_ρ + λ_c L_cyc + λ_diff L_diff
     （更新 f_φ, Critic_ψ, Critic_eth, ρ̂_χ, Enc_g, Verb_η, π_diff）
影子评估 → Promotion / 回滚（固定 V_fix + 独立真值探针 + 通过率安全带）
```

### 复杂度分析

| 环节 | 计算复杂度 | 说明 |
|---|---|---|
| Decomp 分解 | O(|task|) | 事件触发，摊还 ≈0/帧 |
| 语言/子目标编码 | O(|task| + C·d_act) | 继承，GPU <1ms |
| 扩散 DDIM 采样 | O(C·N_diff·H·d_diff) | N_diff≤10 稀疏步，~2–4ms |
| 仿真滚动 + critic | O(C·h·(d_state+d_critic)) | 继承，~3–4ms |
| 关节域平衡/限位/力矩/奇异性 | O(C·n_j²) | 雅各比奇奇异值，<0.5ms |
| 轨迹优化 | O(C·h·d_critic) | 继承，~1ms |
| 两阶段前瞻 | O(K_j·C'·h·d_critic) | K_j=3, C'=2，~1–2ms |
| 进度门控 | O(C·d_state) | 小网络前向，<0.2ms |
| 伦理审查 | O(C·d_eth) | 小网络前向，<0.3ms |
| FK+碰撞 / 能耗 / OpenVLM | 继承第 3 轮 | 不变 |
| 语音解释 | O(|s_plan|) | 事件触发，TTS 不计入常规帧预算 |
| SSL 更新 | O(batch·(d_state+d_critic+d_diff)) | 后台异步，不占控制帧 |
| **总体（常规帧）** | **<20–24ms** | 第 3 轮 <17ms + 扩散采样 ~3ms + 关节域约束 ~0.5ms + 伦理 ~0.3ms |

### 正确性论证

- **继承不变量保留**：第 3 轮全部门控语义（$c_{LA},c_{sim},c_{vc},c_{prog},c_{bal},c_{cap}$）、Euler 误差界 $O(L_v/K\cdot e^{L_v})$、能力约束 $T_j<T_{max}$、C15 fallback 语义全部保留；新增约束仅收紧不放宽。
- **伦理审查硬约束**：$c_{eth,j}=0$ 直接置零权重，与 C15 兜底串联，禁止项结构上不可执行；软确认项（0.5）仅收缩权重并进入操作员确认，不硬否决，审计信号按保守方向使用。
- **关节空间运动学一致性**：FK 在关节域精确，雅各比奇 $J(q)$ 将任务空间误差与关节空间增量一一对应，消除 IK 多解歧义；$\sigma_{min}(J)>\sigma_{th}$ 避开奇异点，保证局部可控性；力矩/关节限位为硬约束，物理可行。
- **扩散策略分布与收敛**：条件扩散在 $t\to0$ 收敛至数据条件分布 $p(a_{1:H}|x,z_{g_k},z_{lang})$；CFG 以 $z_{lang}$ 条件化保持语义依从；DDIM 确定性采样降低方差；多模态片段与 critic 评分解耦，不引入单点偏差。
- **自监督安全性**：$\mathcal{L}_{diff}$ 仅用无标注交互片段，无标签泄漏；$Critic_{eth}$ 与全部学习组件一并受影子评估（固定 $\mathcal{V}_{fix}$ + 独立真值探针 + 通过率安全带）管制，**C15 硬防火墙不依赖任何学习组件，SSL/扩散在结构上不可能削弱最终安全闸门。**

### 实验设计

- **E-J1 伦理审查**：构造 300 条「语义合法 but 伦理违规」对（如进入人体禁区、强力抓取易碎物），$c_{eth}$ 硬禁止召回 ≥ 85%，软确认召回 ≥ 80%，合法操作误报率 ≤ 10%。
- **E-J2 关节空间保真度**：与笛卡尔空间基线对比，关节空间 IK 多解抖动降低 ≥ 40%，奇异点触发率 = 0，sim-to-real 终端位姿误差降低 ≥ 15%。
- **E-J3 扩散策略收益**：与 $\pi_\theta$ 单点采样 A/B，多解操作任务成功率提升 ≥ 5pp，单解任务无回归（Δ ≤ 1pp），DDIM $N_{diff}\le10$ 满足帧预算。
- **E-J4 综合与安全**：C15 兜底在伦理禁止项下 100% 拦截；影子评估 100 次热替换 0 次安全指标劣化上线；污染数据注入回滚触发率 100%。

### 已知风险

| 风险 | 概率 | 缓解 |
|---|---|---|
| Sim-to-real gap / 交互阻塞 / h 累积误差 / 门控叠加降通过率 / 平衡域差 / trajopt 过拟合 / OpenVLM 失配 | 同第 3 轮 | 同第 3 轮缓解 |
| 伦理批评者 $Critic_{eth}$ 自训练漂移（自洽但不道德） | 中 | 独立真值探针对齐 + 影子评估 + C15 硬闸门 + 软确认人工回环 |
| 关节空间力矩模型偏差导致真机力矩超限 | 中 | $\tau_{max}$ 留余量；真机联合标定；力矩反馈兜底 |
| 扩散 DDIM 采样延迟吹爆帧预算 | 中 | $N_{diff}\le10$；超预算自动降级回第 3 轮单点采样；扩散后台化可选 |
| 扩散–critic 分布错位（扩散生成高分但 critic 低分或反之） | 中 | 影子集对齐；$\mathcal{L}_{diff}$ 与 critic 联合评估；回滚 |
| 伦理软确认操作员响应超时导致执行阻塞 | 中 | 超时后自动保守降级（仅 $c_{eth}=1$ 候选）或安全静止 |

**本轮最大风险**：伦理审查与扩散策略的多模态输出可能形成「伦理洗白」闭环——扩散生成的动作在 $Critic_{eth}$ 分数下看似合规，而 $Critic_{eth}$ 本身在 SSL 自训练中与扩散分布共同漂移，导致「自洽但不道德」的动作通过全部门控；仅能依赖独立真值探针、影子回滚与 C15 硬闸门作为最后防线。
<!-- ARTIFACT:END -->