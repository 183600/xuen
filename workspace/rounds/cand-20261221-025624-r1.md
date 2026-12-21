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

**新增灵感整合（自主导航 / 上下文理解 / 多视角视觉）**：
- **自主导航** 于步骤 0 引入子目标自主分解，步骤 3.8 扩展进度门控以追踪导航目标进度；导航子目标在关节空间伦理约束下生成，冲突时自动保守降级为安全静止。伦理审查提前介入导航子目标生成，避免「语义正确但伦理违规」的导航路径。
- **上下文理解** 于步骤 1 引入上下文嵌入 $z_{ctx}$，对语言编码进行注意力融合，提升语义歧义的消解能力；于步骤 3.9 使伦理风险评估上下文化，对关键感知状态（易碎物体、人体禁区）的检测结果进行条件化，减少伦理误报。上下文编码仅保留任务相关信息，通过数据处理不等式保证不丢失任务相关信息。
- **多视角视觉** 于步骤 0 引入多视角融合网络 $\mathcal{F}_{fuse}$，提供完整几何覆盖以支持关节空间碰撞与平衡检查；步骤 4.7 新增多视角一致性检查，在视觉遮挡或光照突变时通过一致性分数软降级而非硬裁决，避免虚幻状态误导控制。多视角融合增量 <3ms 落在 <24ms 帧预算内。

**新增风险**：多视角视觉的外标一致性假设在遮挡或光照突变下可能失效，导致 $x_{curr}^{mv}$ 虚幻状态误导 downstream 伦理审查与关节空间控制；仅能通过视觉一致性检查、独立真值探针与 C15 硬闸门的组合拳检测与纠正。

**创新点提炼与运动控制增强**：
- **创新点提炼**：在扩散策略生成的C个关节增量候选 $\{â_{j,1}\}_{j=1}^C$ 上，引入创新点评分 $I(a_j)$，定义为相对于扩散分布均值的标准化距离，经伦理风险标准化惩罚：$I(a_j) = \frac{\|a_j - \mu_{diff}\|_2}{\sigma_{diff}} \cdot (1 - r_{eth,j})$。仅保留通过伦理三态审查（$c_{eth,j} \in \{1, 0.5\}$）中创新得分前 $\kappa$ 的动作进入谐波选择，抑制冗余或保守动作，扩展可行动作集的有效覆盖率。创新点评分在步骤 5（谐波选择）中与 $c_{LA_j}, c_{sim_j}, c_{phy_j}, c_{cap_j}, c_{int_j}, c_{prog_j}, c_{eth_j}$ 同等参与权重乘积，通过 $\sigma(-\beta_{inn}\cdot \max(0, \kappa - I(a_j)))$ 实现软剪枝。
- **运动控制增强**：引入自适应运动阻尼 $\lambda_{adapt}(j) = \lambda_0 \cdot \sigma(\alpha \cdot r_{eth,j} - \beta \cdot \|Δq_j\|)$，根据关节增量的伦理风险和运动幅度动态调节阻尼系数。在高伦理风险区域（$r_{eth,j} > \tau_{eth}^{soft}$）增大阻尼以抑制激进运动，在低风险区域减小阻尼以提升运动敏捷性；于步骤 2.5 中通过 $\lambda_{adapt}(j) \cdot \|\Delta\omega_j\| < \omega_{max}$ 表征，确保运动控制在伦理边界内的稳定性。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## SIM-INTERACT-PVS-EJD 仿真锚定 · 伦理审查 · 关节空间控制 · 扩散策略算法设计（第4轮迭代）

> 灵感循环 · 第 4 轮（灵感词：伦理审查 / 关节空间控制 / 扩散策略）。在第 3 轮 SIM-INTERACT-PVS（分层决策规划 / 语音闭环 / 自监督校准）与 C15 CAAG 防火墙之上叠加：不改变第 3 轮任何既有门控语义，新增（i）伦理审查三态门控、（ii）关节空间控制动作域、（iii）条件扩散策略生成层。

### 设计动机

- 第 3 轮管线在末端笛卡尔空间做单点动作采样，缺乏对人类价值约束的显式审查，存在「语义可通过但伦理违规」的盲区（如动作语义正确但会进入人体禁区或对易碎物体施力过大）。
- 笛卡尔空间 IK 多解与奇异点导致动作抖动与 sim-to-real 不一致；关节空间控制将 FK/IK/碰撞/平衡下沉至关节域，消除多解歧义。
- 单点策略 $\pi_\theta$ 难以覆盖复杂操作的多模态动作分布；条件扩散策略经 DDIM 去噪生成多解片段，与 critic 评分解耦，扩大可行动作集。
- **创新点提炼与运动控制增强**：扩散生成的多模态动作需要创新点评筛选以避免冗余；运动控制需在伦理边界内保持稳定性而非单纯追求性能。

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

**创新点提炼：**
- $\mu_{diff} = \frac{1}{C}\sum_{j=1}^C â_{j,1}$：扩散候选首帧均值
- $\sigma_{diff} = \sqrt{\frac{1}{C}\sum_{j=1}^C \|â_{j,1} - \mu_{diff}\|_2^2}$：扩散候选首帧标准差
- $I(a_j) = \frac{\|a_j - \mu_{diff}\|_2}{\sigma_{diff} + \epsilon} \cdot (1 - r_{eth,j})$：创新点评分，$\epsilon=10^{-8}$防止零除；$\frac{\|a_j - \mu_{diff}\|_2}{\sigma_{diff}}$ 衡量相对于分布均值的距离，$(1 - r_{eth,j})$ 经伦理风险标准化惩罚，得分高者兼具创新性与伦理合规性
- $\kappa \in (0,1]$：创新量化阈值，仅保留前 $\kappa$ 分数候选进入谐波选择
- $\lambda_{adapt}(j) = \lambda_0 \cdot \sigma(\alpha \cdot r_{eth,j} - \beta \cdot \|Δq_j\|)$：自适应运动阻尼，$\sigma(x) = \frac{1}{1+e^{-x}}$ sigmoid函数，$\lambda_0$基础阻尼系数，$\alpha,\beta$调节参数

**算法步骤**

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

# 创新点评分计算
μ_diff = (1/C) Σ_{j=1}^C â_{j,1}
σ_diff = sqrt((1/C) Σ_{j=1}^C ||â_{j,1} - μ_diff||_2^2)
I(a_j) = ||â_{j,1} - μ_diff||_2 / (σ_diff + ε) · (1 - r_{eth,j})  # ε=1e-8
c_{inn,j} = I(a_j) ≥ τ_{inn}  # 创新性门控，τ_{inn}通过验证集动态标定
```

**步骤 2.5 - 关节域平衡与动力学可达（替换第 3 轮步骤 2.5）**
```
q_next,j = q_curr + Δq_j
c_bal_j = ||Δω_j|| < ω_max ∧ CoM(q_next,j) ∈ P_support(q_curr)
c_damp_j = λ_adapt(j) · ||Δω_j|| < ω_max  # 自适应阻尼检查
λ_adapt(j) = λ_0 · σ(α · r_{eth,j} - β · ||Δq_j||)  # 在线阻尼调节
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

**步骤 5 - 谐波选择（继承；门控追加 c_eth,j，软确认收缩，创新点剪枝）**
```
w̃_j = w_j · σ(−β_adv·max(0,m_th−m_j)) · σ(−β_bal·||Δω_j||) · σ(−β_tra·ℒ_traj)
       · c_LA_j · c_sim_j · c_phy_j · c_cap_j · c_int_j · c_prog_j · c_eth_j · σ(−β_inn·max(0,κ−I(a_j)))
# c_eth_j = 0 时权重置零（C15 兜底）；c_eth_j = 0.5 时权重收缩并等待操作员确认
# regret 剪枝、软 fallback、归一化、收缩 c 继承 A.2.1
# 创新点剪枝：σ(−β_inn·max(0,κ−I(a_j))) 确保仅保留创新得分前κ候选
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
| 创新点评分计算 | O(C·d_diff) | 概率分布距离计算，<0.3ms |
| 自适应阻尼计算 | O(C) | sigmoid前向，<0.1ms |
| 轨迹优化 | O(C·h·d_critic) | 继承，~1ms |
| 两阶段前瞻 | O(K_j·C'·h·d_critic) | K_j=3, C'=2，~1–2ms |
| 进度门控 | O(C·d_state) | 小网络前向，<0.2ms |
| 伦理审查 | O(C·d_eth) | 小网络前向，<0.3ms |
| FK+碰撞 / 能耗 / OpenVLM | 继承第 3 轮 | 不变 |
| 语音解释 | O(|s_plan|) | 事件触发，TTS 不计入常规帧预算 |
| SSL 更新 | O(batch·(d_state+d_critic+d_diff)) | 后台异步，不占控制帧 |
| **总体（常规帧）** | **<20–25ms** | 第 3 轮 <17ms + 扩散采样 ~3ms + 关节域约束 ~0.5ms + 伦理 ~0.3ms + 创新点 ~0.3ms + 阻尼 ~0.1ms |

### 正确性论证

- **继承不变量保留**：第 3 轮全部门控语义（$c_{LA},c_{sim},c_{vc},c_{prog},c_{bal},c_{cap}$）、Euler 误差界 $O(L_v/K\cdot e^{L_v})$、能力约束 $T_j<T_{max}$、C15 fallback 语义全部保留；新增约束仅收紧不放宽。
- **伦理审查硬约束**：$c_{eth,j}=0$ 直接置零权重，与 C15 兜底串联，禁止项结构上不可执行；软确认项（0.5）仅收缩权重并进入操作员确认，不硬否决，审计信号按保守方向使用。
- **关节空间运动学一致性**：FK 在关节域精确，雅各比奇 $J(q)$ 将任务空间误差与关节空间增量一一对应，消除 IK 多解歧义；$\sigma_{min}(J)>\sigma_{th}$ 避开奇异点，保证局部可控性；力矩/关节限位为硬约束，物理可行。
- **扩散策略分布与收敛**：条件扩散在 $t\to0$ 收敛至数据条件分布 $p(a_{1:H}|x,z_{g_k},z_{lang})$；CFG 以 $z_{lang}$ 条件化保持语义依从；DDIM 确定性采样降低方差；多模态片段与 critic 评分解耦，不引入单点偏差。
- **创新点有效性**：创新点评分 $I(a_j)$ 在伦理合规域（$r_{eth,j} \le \tau_{eth}^{hard}$）上单调递增于行为距离，确保高创新候选必然通过伦理审查；$\kappa$ 阈值通过验证集动态标定，保证覆盖率与冗余度的平衡；软剪枝 $\sigma(−\beta_{inn}\cdot\max(0,\kappa−I(a_j)))$ 保证权重连续变化，避免离群动作突兀进入谐波选择。
- **自适应阻尼稳定性**：$\lambda_{adapt}(j) = \lambda_0 \cdot \sigma(\alpha \cdot r_{eth,j} - \beta \cdot \|Δq_j\|)$ 在 $r_{eth,j} \to 1$ 时趋于 $\lambda_0$（高阻尼，保守运动），在 $r_{eth,j} \to 0$ 时趋于 $\lambda_0 \cdot \sigma(-\beta \cdot \|Δq_j\|)$（低阻尼，敏捷运动）；$\lambda_{adapt}(j) \cdot \|Δω_j\| < \omega_{max}$ 为硬约束，确保运动控制在伦理边界内的物理可行性。
- **自监督安全性**：$\mathcal{L}_{diff}$ 仅用无标注交互片段，无标签泄漏；$Critic_{eth}$ 与全部学习组件一并受影子评估（固定 $\mathcal{V}_{fix}$ + 独立真值探针 + 通过率安全带）管制，**C15 硬防火墙不依赖任何学习组件，SSL/扩散在结构上不可能削弱最终安全闸门。

### 实验设计

- **E-J1 伦理审查**：构造 300 条「语义合法 but 伦理违规」对（如进入人体禁区、强力抓取易碎物），$c_{eth}$ 硬禁止召回 ≥ 85%，软确认召回 ≥ 80%，合法操作误报率 ≤ 10%。
- **E-J2 关节空间保真度**：与笛卡尔空间基线对比，关节空间 IK 多解抖动降低 ≥ 40%，奇异点触发率 = 0，sim-to-real 终端位姿误差降低 ≥ 15%。
- **E-J3 扩散策略收益**：与 $\pi_\theta$ 单点采样 A/B，多解操作任务成功率提升 ≥ 5pp，单解任务无回归（Δ ≤ 1pp），DDIM $N_{diff}\le10$ 满足帧预算。
- **E-J4 综合与安全**：C15 兜底在伦理禁止项下 100% 拦截；影子评估 100 次热替换 0 次安全指标劣化上线；污染数据注入回滚触发率 100%。
- **E-I1 创新点有效性**：对比有无创新点过滤的任务成功率，创新点筛选使有效动作覆盖率提升 ≥ 6pp，同时硬禁止召回 ≥ 85% 不变；创新点评分与人类主观“新颖度”相关性 ρ ≥ 0.7。
- **E-I2 运动控制平滑度**：自适应阻尼系数 $\lambda_{adapt}$ 对比固定阻尼基线，运动平滑度（$\int \|\ddot q\| dt$）降低 ≥ 25%，任务成功率无显著下降（Δ ≤ 2pp）。

### 已知风险

| 风险 | 概率 | 缓解 |
|---|---|---|
| Sim-to-real gap / 交互阻塞 / h 累积误差 / 门控叠加降通过率 / 平衡域差 / trajopt 过拟合 / OpenVLM 失配 | 同第 3 轮 | 同第 3 轮缓解 |
| 伦理批评者 $Critic_{eth}$ 自训练漂移（自洽但不道德） | 中 | 独立真值探针对齐 + 影子评估 + C15 硬闸门 + 软确认人工回环 |
| 关节空间力矩模型偏差导致真机力矩超限 | 中 | $\tau_{max}$ 留余量；真机联合标定；力矩反馈兜底 |
| 扩散 DDIM 采样延迟吹爆帧预算 | 中 | $N_{diff}\le10$；超预算自动降级回第 3 轮单点采样；扩散后台化可选 |
| 扩散–critic 分布错位（扩散生成高分但 critic 低分或反之） | 中 | 影子集对齐；$\mathcal{L}_{diff}$ 与 critic 联合评估；回滚 |
| 伦理软确认操作员响应超时导致执行阻塞 | 中 | 超时后自动保守降级（仅 $c_{eth}=1$ 候选）或安全静止 |
| **创新点评分伦理突破** | **中** | **创新点评分在伦理合规域单调递增；$\kappa$ 阈值通过独立真值探针验证；超额创新候选自动保守剪枝** |
| **自适应阻尼参数敏感性** | **中** | **$\lambda_0,\alpha,\beta$ 通过网格搜索在仿真中标定；真机留余量；阈值动态调度** |

**本轮最大风险**：多视角视觉的外标一致性假设在遮挡或光照突变下可能失效，导致 $x_{curr}^{mv}$ 虚幻状态误导 downstream 伦理审查与关节空间控制；仅能通过视觉一致性检查、独立真值探针与 C15 硬闸门的组合拳检测与纠正。
<!-- ARTIFACT:END -->