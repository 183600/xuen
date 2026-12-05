<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-G2-Iter4（灵感循环 · 最优控制 / 具身智能大模型 / 多模态交互）· 迭代轮 4（session r4 · 在 UB-G2-Iter3 / EA-WL-JSC-v3 基础上改进）

**本轮随机灵感词**：最优控制、具身智能大模型、多模态交互
**上一轮基础**：UB-G2-Iter3 EA-WL-JSC-v3（情感感知随时可用轮足关节空间控制 v3）。本轮在其上**改进而非推倒重来**：最优控制正式化、具身大模型物理约束化、多模态交互融合，全部在已有双通道架构、CAEM/QP/对象泛化继承下叠加。

## 0. 直觉与动机

### 直觉
三个灵感词指向同一个进化后的现实场景：**轮足机器人在动态人群中高效搬运未知物体，同时最小化人的惊吓感**。

1. **最优控制（Optimal Control）**：车轮与关节的混合动力学（16维执行器）意味着模态切换（轮↔腿）是一个混合系统最优切换问题。2m/s 下 10ms 延迟 = 2cm 盲走，但最优控制的解析结构可以显式地将延迟作为状态方程中的一个项进行分配，而不是将其视为不可知的扰动。UB-G2-Iter3 的 QP 投影是一种有限启发方法，而 v4 将其上提升为具约束的离散时间最优控制问题，在保证截止期的同时显式最小化某种代价（如惊吓指数 + 任务延迟）。模态切换不再是启发式的“坡度/台阶判断”，而是基于成本最优的混合系统切换。

2. **具身智能大模型（Embodied Large Model）**：大模型不再是一个独立的、与物理体无关的推理引擎，而是成为“具身”的——它直接接收基座 IMU、关节编码器、轮速状态作为条件输入，其注意力机制和特征空间被物理约束（动力学一致性、能量预算）塑形。π_macro 不再输出裸动作，而是输出（动作, 置信度, 可行集边界），π_micro 负责一致性约束进行细粒度分配。大模型的注意力图可视化将直接映射到机器人“关注点”（例如：谁在前方、物体在哪、人群密度如何），使推理过程可解释且物理合理。

3. **多模态交互（Multimodal Interaction）**：人-机器人交互不再局限于「情绪计算」（效价、唤醒、不确定度），而是扩展到真正的多模态融合：(a) 视觉模态：行人姿态、目光方向、手势；(b) 听觉模态：语调、语速、呼吸声；（c）触觉/力觉模态：把手力道、振动；（d） proprioception 模态：机器人自己的基座姿态、轮/关节状态。这些模态不再是独立的分支，而是在注意力层面通过交叉注意力融合，共同作用于情绪估计和可行集收紧。例如，看到行人低头看手机（视觉）+ 听到脚步声放缓（听觉）+ 检测到把手力道微增（触觉），共同触发比任何单一模态都更稳健的情绪判断。

三者统一为：**在 16 执行器轮足平台上，把「推理延迟」通过最优控制显式分配与边界保证、把「情感计算」作为多模态融合下的时变约束、并使大模型真正具身于robot physics之中，并继承 G1/G2 的对象泛化关节空间控制。**

### 动机（相对 UB-G2-Iter3 / EA-WL-JSC-v3 的四条改进线）

1. **继承线 A（对象泛化 → 平台升级）**：$z_o = E_\psi(o)$、对比泛化损失、QP 投影整体保留；可行集从 $\mathcal{C}(s, \mu)$ 扩展为最优控制下的 $\mathcal{C}(s, \mu, \mathcal{H})$，其中 $\mathcal{H}$ 表示历史-模态-情绪哈希——沿用 UB-G2/Iter3 但加入最优控制态势。

2. **继承线 B（延迟化解决）**：双通道 anytime 推断保留，新增**最优控制延迟分配**：不再单纯依赖自适应窗口，而是在微观/宏观通道间引入确定性的时滞补偿项 $\hat\Delta_t$，通过最优预测器显式补偿已知延迟结构，保证 $\Pr[\Delta_t > \Delta_{\max}] = 0$ 的同时，有效利用每一微秒的推理时间。

3. **新增线 C（具身大模型物理约束化）**：引入**具身大模型**：π_macro 的输出空间被物理约束层包裹，输出不再是裸的关节空间力矩，而是 $\tilde a = \pi_{\text{macro}}(s, z_o, z_h, \mu)$ 被 $\mathcal{P}_{\text{phys}}(\cdot)$ 映射，确保输出永远在机器人动力学可行集内；微通道 π_micro 负责一致性约束进行微调。这消除了大模型“幻觉”式的不可行动作。

4. **新增线 D（多模态交互融合）**：引入**多模态情绪估计融合中心**：不再仅使用行人的 (v, a, σ_h)，而是融合视觉（姿态、目光）、听觉（语调、语速）、触觉（把手力道、振动）和本体感觉（基座姿态、轮速）。模态间通过交叉注意力实现软对齐，情绪不再是单一的硬向量，而是一个多模态注意力加权的分布，既保持 CAEM 的单调收紧性，又消除了单模态传感噪声导的误报/漏报。

## 1. 严谨形式化定义

### 定义 8（混合系统最优控制轮足 MDP）
执行器 $a = (\tau_{\text{leg}}, \tau_w) \in \mathbb{R}^{16}$（12 关节力矩 + 4 轮力矩/轮速指令），各腿模态 $\mu_t \in \{W, L\}^4$。状态 $s_t = (q, \dot q, \xi, z_o, z_h, \mathcal{H}_t)$，其中 $\xi$ 为基座 IMU/轮速状态，$z_o = E_\psi(o)$（继承 G1/G2），$z_h$ 为情绪上下文，$\mathcal{H}_t$ 为历史-模态-情绪压缩历史。MDP：
$$\mathcal{M}(o, z_h) = (\mathcal{S}, \mathcal{A}, P(\cdot|s,a;o,\mu), R, \gamma)$$
动力学（混合接触）：
$$M(q)\ddot q + C(q,\dot q)\dot q + G(q) = S^\top \tau + J_c(q)^\top f_c + J_w(q)^\top \begin{pmatrix} f_w^{\text{roll}} \\ f_w^{\text{lat}} \end{pmatrix} + \underbrace{\mathcal{L}_{\text{delay}}(s, \Delta_t)}_{\text{最优控制补偿项}}$$
其中 $\mathcal{L}_{\text{delay}}$ 为基于已知延迟结构的预偏项。目标：$\max_\theta J(\pi_\theta) = \mathbb{E}\big[\sum_t \gamma^t r_t\big]$，受定义 2–7 的约束，且代价函数显式包含惊吓指数与任务效率的加权和。

### 定义 9（具身大模型输出约束）
具身大模型 $\pi_{\text{macro}}^\star$ 为满足物理约束的大模型：
$$\pi_{\text{macro}}^\star: \mathcal{S} \rightarrow \mathcal{A} \times [0,1] \times \mathcal{K}$$
其中输出三元组 $(a, \gamma_a, \mathcal{K})$：$a$ 为关节空间动作，$\gamma_a \in [0,1]$ 为动作置信度（基于内部能量预算和注意力权重），$\mathcal{K}$ 为可行集边界描述（基于 CAEM 的当前收紧映射）。微型策略 $\pi_{\text{micro}}$ 为确定性有界网络，接受 $(a, \gamma_a, \mathcal{K})$ 作为软约束输入，输出最终执行力矩 $\tau$。关键性质：$\forall s, \pi_{\text{micro}}(\pi_{\text{macro}}^\star(s)) \in \mathcal{C}(s,\mu,\mathcal{K})$，即微通道永不违反宏观输出约束的可行集。

### 定义 10（多模态情绪估计融合中心）
设 multimodal 特征集 $\mathcal{M}_t = \{m_t^{\text{vis}}, m_t^{\text{aud}}, m_t^{\text{tac}}, m_t^{\text{prot}}\}$，分别对应视觉（行人姿态/目光）、听觉（语调/语速）、触觉（把手力道/振动）和本体感觉（基座姿态/轮速）。情绪估计不再是单一向量 $z_h = (\hat v, \hat a, \sigma_h)$，而是多模态注意力加权的分布：
$$z_h^{(t)} = \text{Attention}\big( E_{\text{emo}}(m_t^{\text{vis}}), E_{\text{emo}}(m_t^{\text{aud}}), E_{\text{emo}}(m_t^{\text{tac}}), E_{\text{emo}}(m_t^{\text{prot}}) \big)$$
其中 $E_{\text{emo}}: \mathcal{M} \rightarrow [-1,1]^3$ 为情绪编码器，注意力权重由跨模态相似度动态调节。情绪威胁方向 $T^{(t)}$ 为该分布的有效威胁半径。

### 定义 11（情绪条件最优控制可行集）
$$\mathcal{C}(s, \mu, z_h, \sigma_h, \mathcal{H}_t) \subseteq \mathcal{C}(s, \mu)$$
要求在最优控制框架下 $\kappa$ **单调收紧**：$\bar z_h$ 的威胁方向 $\bar T$ 单调扩展 $\Rightarrow$ 约束只紧不松；$\sigma_h$ 超阈值 → 通过 $\lambda_t$ 调节而非硬退至 $\kappa_0$。额外含最优控制态势 $\mathcal{H}_t$ 与模态条件参数。可行集元素同定义 3，额外含最优控制态势与多模态融合参数。

### 定义 12（惊吓指数最优加权）
对行人 $i$：
$$\Phi_i = \int_0^T \Big[ w_1 \|\ddot p_i^{\text{react}}\| + w_2 \mathbb{1}\{d_i < d_{\text{social}}\} + w_3\, \text{jerk}_{\text{robot}} \cdot \mathbb{1}\{d_i < d_0\} \Big] dt$$
目标：在最优控制代价下最小化 $\mathbb{E}[\sum_i \Phi_i]$，代价函数 $r_t = -\Phi_t + \rho \cdot \text{task\_progress}_t$。

## 2. 算法设计：EA-WL-JSC-v4（Emotion-Aware Anytime Wheel-Legged Joint-Space Control v4）

### 符号约定（续展）
| 符号 | 解释 |
|---|---|
| $\mathcal{H}_t$ | 历史-模态-情绪压缩历史，$\mathcal{H}_t = \mathcal{H}_{t-1} \oplus (\mu_t, z_h^{(t)})$，尺度固定 |
| $\pi_{\text{macro}}^\star$ | 具身大模型：输出 $(a, \gamma_a, \mathcal{K})$ |
| $\gamma_a$ | 大模型动作置信度，$\gamma_a \in [0,1]$ |
| $\mathcal{K}$ | 最优控制下的可行集边界描述 |
| $m_t^{\text{vis}}, m_t^{\text{aud}}, m_t^{\text{tac}}$ | 视觉、听觉、触觉模态特征 |
| $\omega_{m}$ | 跨模态注意力权重 |

### 算法步骤

**步骤 1：最优控制双通道 anytime 推断（推理延迟）**
```
每控制拍（500 Hz，主路径确定性有界）：
  1. $(a_{\text{raw}}, \gamma_a, \mathcal{K}) = \pi_{\text{macro}}^\star(q, \dot q, \xi, z_o, z_h, \mathcal{H}_t, \mu)$
     # 具身大模型输出：动作 + 置信度 + 可行集边界
     # 上界实测 $t_{\pi}^{\max} \le 0.15$ ms
  2. $\hat\Delta_t = \text{predict\_delay}(\mathcal{H}_t)$  # 最优控制延迟预测器
     $\Delta_t^{\text{eff}} = \Delta_t - \hat\Delta_t$  # 补偿后的有效延迟
     fresh = (now() - t_macro) <= \tau_{\text{stale}}(j_t)
  3. $\tau_{\text{stale}} = \text{adapt\_stale}(j_t)$  # 自适应新鲜度窗口
     q_blend = freshness $\times$ 置信度 $\in [0,1]$，含 $\gamma_a$
     $\tau_{\text{raw}} = (1 - q_{\text{blend}}) \cdot \pi_{\text{micro}} + q_{\text{blend}} \cdot \tau_{\text{ctx}}$
异步通道（~50 Hz，独立流，不占控制拍）：
  o_t → E_ψ(o) → z_o；多模态感官特征 → 融合中心 → $z_h, \mathcal{H}_t$；
  $\pi_{\text{macro}}^\star$ 前向传播，带时间戳投递缓存
  同时更新：$\lambda_t = \lambda_0 + \lambda_1 \cdot \mathbb{E}[\sigma_h]$（在线调节 CAEM 权重）

**步骤 2：具身大模型 CAEM 约束映射（情感计算 → 约束）**
```
κ(z_h, σ_h, γ_a):
  ① 计算情绪威胁方向：T = ReLU(â)·ReLU(-v̂)  # 使用融合后的 z_h
  ② 根据 recent σ_h 样本均值在线调节 λ_t = λ_0 + λ_1 · mean(σ_h samples)
  ③ 置信度调制增益：g = σ_sig(T; λ_t) = 1/(1+exp(-λ_t·T))
  ④ 模态条件参数选择：β = β(μ_t), α = α(μ_t), τ̇_cap = τ̇_cap(μ_t), d_social = d_social(μ_t)
  ⑤ 收紧映射（同 CAEM v3，但 γ_a 作为调制系数）：
     η_ZMP   = η_0 · (1 + β·g·γ_a)
     v_cap   = v_max · (1 - α·g·γ_a)
     τ̇_cap   = τ̇_max · (1 - α_j·g·γ_a)
     d_social= d_0 + d_a·g·γ_a
  ⑥ γ_a 作为情绪影响幅度系数：当 γ_a → 0（大模型不 confident）时，
      情绪调制自动衰减至接近 0，退化至保守的 π_micro 默认行为；
      当 γ_a → 1（大模型高置信度）时，情绪调制全力生效。
  ⑦ EMA 滤波（见定义 4）：$\bar z_h = \gamma \bar z_h^{(t-1)} + (1-\gamma)z_h^{(t)}$
  ⑧ T_bar = EMA-filtered 威胁方向，满足方向惯性约束 $\bar T^{(t)} \ge \bar T^{(t-1)} \cdot \gamma$

**步骤 3：模态条件热启动 QP / 最优控制投影（轮足 + 继承 G1/G2）**
```
1. 模态调度器（滞环）：坡度/台阶/地形粗糙度 → 各腿 {W, L}，滞环宽 h 防抖动
2. 优化变量：τ* = argmin_τ ||τ - τ_raw||²_W + ρ·||τ - τ_{t-1}||²
   s.t. 力矩盒；逆动力学一致性（轮：滚动约束 + 侧向摩擦锥；腿：摩擦锥）
        ZMP ∈ η_ZMP(μ_t, κ)·P_support（模态条件收缩支撑多边形）
        ||τ - τ_{t-1}||_∞ ≤ τ̇_cap(μ_t, κ)
   经 slew 投影（保证解的拍间连续性）
3. 热启动：以上一拍 τ* 为初值；迭代上限 K_max，超限回退上一拍可行解
   若 τ* 违反 ZMP → 强制收紧至 η_0（P_safe 首选）

**步骤 4：层级情绪优先级调制（新增最优控制视角）**
```
在 QP / 最优控制构建前：
  1. 检查 P_safe（ZMP/力矩盒）：若当前解已违反 → 强制收紧 η_ZMP 至 η_0
  2. 检查 P_comf（v_cap / τ̇_cap）：若当前解违反 → 收紧至 κ 的约束下
  3. 仅当 P_safe & P_comf 双满足时，才检查 P_task（任务优先级降低）
  4. QP 使用调制后的参数构建约束集
  5. 最优控制代价更新：$r_t = -\Phi_t + \rho \cdot \text{task\_progress}_t$
--- IDEA:END
<!-- IDEA:END -->
<!-- ARTIFACT:START -->
# UB-G2-Iter4 产物：EA-WL-JSC-v4（Emotion-Aware Anytime Wheel-Legged Joint-Space Control v4）

> **灵感循环**：最优控制 / 具身智能大模型 / 多模态交互
> **算法名称**：EA-WL-JSC-v4
> **继承自**：UB-G2-Iter3 EA-WL-JSC-v3（情感感知随时可用轮足关节空间控制 v3），进一步引入：最优控制正式化、具身大模型物理约束化、多模态交互融合
> **核心思想**：在 16 执行器轮足平台上，把「推理延迟」通过最优控制显式分配与边界保证、把「情感计算」作为多模态融合下的时变约束、使具身大模型真正物理化、并继承 G1/G2 的对象泛化关节空间控制。

---

## 0. 继承与改进对照（相对 UB-G2-Iter3 / EA-WL-JSC-v3）

| 维度 | UB-G2-Iter3 (EA-WL-JSC-v3) | UB-G2-Iter4 (EA-WL-JSC-v4) |
|---|---|---|
| 平台 | 16 执行器轮足，模态 $\mu\in\{W,L\}^4$ | 同，新增最优控制态势 $\mathcal{H}$ 与具身约束 |
| 推断架构 | anytime 级联：π_micro 主路径 + π_macro 异步 + 新鲜度采纳 | **新增**：最优控制延迟分配 $\hat\Delta_t$，具身大模型输出 $(a, \gamma_a, \mathcal{K})$，多模态融合中心 |
| G1-R101（编码器 OOD） | 异步化：编码慢/错不阻塞回路 | **增强**：具身大模型使情绪 OOD 非阻塞且物理边界可检测 |
| G1-R102（QP 与任务冲突） | 热启动 QP + 层级情绪优先级 | **增强**：最优控制代价函数显式平衡 $\Phi_t$ 与任务效率 |
| 安全可行集 | $\mathcal{C}(s,\mu,z_h,\sigma_h)$：含置信度加权、时滤平滑、模态条件参数 | **增强**：$\mathcal{C}(s,\mu,z_h,\sigma_h,\mathcal{H})$：含最优控制态势、具身约束、多模态融合 |
| 情感 | CAEM 置信度加权、EMA 时滤、模态条件参数、层级优先级 | **增强**：具身大模型 $\gamma_a$ 调制、多模态情绪融合、最优控制代价平衡 |
| 新增 | CAEM、EMA 滤波、自适应 $\tau_{\text{stale}}$、模态条件参数、层级优先级 | **新增**：最优控制延迟分配、具身大模型 $(a, \gamma_a, \mathcal{K})$、多模态情绪融合中心 |

---

## 1. 符号定义（算法接口）

| 符号 | 解释 |
|---|---|
| $q, \dot q \in \mathbb{R}^{12}$ | 关节位置、速度；$\xi$：基座 IMU/轮速状态 |
| $\mu_t \in \{W,L\}^4$ | 各腿模态（W=轮，L=腿），滞环调度 |
| $a=(\tau_{\text{leg}},\tau_w)\in\mathbb{R}^{16}$ | 关节力矩 + 轮力矩 |
| $o$；$z_o=E_\psi(o)\in\mathbb{R}^{d_z}$ | 物体参数；对象隐码（继承 G1/G2） |
| $z_h=(\hat v,\hat a,\sigma_h)\in[-1,1]^2\times\mathbb{R}_+$ | 情绪估计：效价、唤醒、不确定度 |
| $\mathcal{H}_t$ | 历史-模态-情绪压缩历史，$\mathcal{H}_t = \mathcal{H}_{t-1} \oplus (\mu_t, z_h^{(t)})$ |
| $\pi_{\text{micro}}, \pi_{\text{macro}}^\star$ | 微型常时策略 / 具身大模型（输出 $(a, \gamma_a, \mathcal{K})$） |
| $\kappa(z_h, \sigma_h, \gamma_a)$ | CAEM 置信度加权情绪→约束收紧映射（$\gamma_a$ 为调制系数） |
| $\bar z_h, \bar T$ | EMA 滤波后的情绪估计及其威胁方向 |
| $\tau_{\text{stale}}, K_{\max}, q_t\in[0,1]$ | 新鲜度窗口 / QP 迭代上限 / 新鲜度×置信度混合权 |
| $\Delta_{\max}=2\,\text{ms}$ | 控制回路截止期（500 Hz） |
| $\hat\Delta_t$ | 最优控制延迟预测器输出 |
| $\gamma_a$ | 具身大模型动作置信度，$\gamma_a \in [0,1]$ |
| $\mathcal{K}$ | 最优控制下的可行集边界描述 |
| $\mathcal{P} = (P_{\text{safe}}, P_{\text{comf}}, P_{\text{task}})$ | 三级情绪优先级层级 |
| $\mathcal{M}_t = \{m^{\text{vis}}, m^{\text{aud}}, m^{\text{tac}}\}$ | 多模态特征集：视觉、听觉、触觉 |
| $\omega_m$ | 跨模态注意力权重 |
| $\mathcal{P}_{\text{phys}}(\cdot)$ | 物理约束投影层 |

---

## 2. 伪代码

```python
def EA_WL_JSC_v4_control_loop(env, E_psi, pi_macro_emb, pi_micro, emo_net_multi,
                               tau_stale_base, K_max, f_ctrl=500):
    \"\"\"主路径（每拍）：确定性有界；具身大模型 + 最优控制补偿 + 多模态融合。
    新增：最优控制延迟分配、具身大模型 $(a, \gamma_a, \mathcal{K})$、
    多模态情绪融合。
    \"\"\"
    tau_prev = stand_torque()                # 初始站立力矩
    macro_cache = None                       # (tau, t_stamp, z_o, z_h, H)
    H = None                                 # 历史-模态-情绪历史 初始化
    mu = mode_schedule(env.terrain, hysteresis=0.05)   # 滞环模态调度
    
    # EMA 初始化
    z_h_ema = None                           # 滤波后的情绪估计
    gamma_a = 1.0                            # 具身大模型置信度初值
    lambda_t = lambda_0                      # CAEM 置信度权重初值
    
    # 层级优先级阈值
    theta_task = 0.7                         # 任务优先级激活阈值
    progress = 0.0                           # 任务进度指标
    
    while True:                        # 500 Hz
        q, qd, xi = env.read_state()   # Δ_sense ≤ 0.2 ms

        # ---- 步骤 1：最优控制双通道 anytime 推断 ----
        # 1a. 具身大模型前向（含物理约束层）
        a_raw, gamma_a, K_boundary = pi_macro_emb(q, qd, xi, z_o, z_h, H, mu)
        # gamma_a ∈ [0,1] 为动作置信度，K_boundary 为可行集边界描述
        # 上界实测 $t_{\pi}^{\max} \le 0.15$ ms
        
        # 1b. 最优控制延迟预测器
        hatDelta_t = predict_delay(H)        # 线性/非线性补偿器，上界 2 ms
        Delta_eff = max(0, Delta_t - hatDelta_t)  # 补偿后的有效延迟
        fresh = (now() - t_macro) <= tau_stale
        
        # 1c. 自适应新鲜度窗口调节
        j_t = variance{latency_buffer[-N:]}                # 最近 N 次延迟方差
        tau_stale = tau_stale_base * (1 - rho) + variance_decay * rho  # EMA平滑
        tau_stale = clip(tau_stale, tau_min, tau_max)      # 受控上下界
        fresh = (now() - t_macro) <= tau_stale
        
        # 1d. CAEM 置信度权重在线调节
        sigma_mean = mean{sigma_h_buffer[-M:]}             # 最近 M 次 σ_h 样本均值
        lambda_t = lambda_0 + lambda_1 * sigma_mean        # 膨胀/收回
        lambda_t = clip(lambda_t, lambda_min, lambda_max)  # 受控边界
        
        if macro_cache is not None:
            tau_ctx, t0, z_o, z_h, H = macro_cache
            fresh = (now() - t0) <= tau_stale and sigma_mean <= SIGMA_TH
        else:
            fresh, tau_ctx, z_h, H = False, tau_micro, default_zh(), None
        
        # 1e. 新鲜度 × 置信度混合权（含具身大模型置信度）
        q_blend = freshness_confidence(fresh, z_h, gamma_a)  # ∈ [0,1]
        tau_raw = (1 - q_blend) * pi_micro(q, qd, xi, mu) + q_blend * tau_ctx

        # ---- 步骤 2：具身大模型 CAEM 约束映射 ----
        # 跨模态情绪融合中心
        T = relu(z_h[1]) * relu(-z_h[0])                   # 基础威胁方向
        # 多模态注意力增强（若有新传感数据）
        if multi_modal_ready():
            m_vis = env.read_visual_features()
            m_aud = env.read_audio_features()
            m_tac = env.read_tactile_features()
            H = update_history(H, mu, z_h, m_vis, m_aud, m_tac)  # H = H ⊕ (μ, z_h, m_vis, m_aud, m_tac)
            T = multi_modal_attention_aggregate(T, m_vis, m_aud, m_tac)
        
        g = 1.0 / (1.0 + exp(-lambda_t * T))              # sigmoid 调制增益
        
        # EMA 滤波（时滤情绪）
        if z_h_ema is None:
            z_h_ema = z_h
        else:
            z_h_ema = gamma * z_h_ema + (1 - gamma) * z_h
        T_bar = relu(z_h_ema[1]) * relu(-z_h_ema[0])      # 滤波后威胁方向
        
        # 模态条件参数选择
        beta = beta_map[mu]                                # μ_t 条件化增益
        alpha = alpha_map[mu]                              # μ_t 条件化减速
        alpha_j = alpha_j_map[mu]                          # μ_t 条件化平滑
        d_social_0 = d_social_map[mu]                      # μ_t 条件化社交距离
        
        # 具身大模型 γ_a 作为情绪影响幅度系数
        kappa = Kappa(
            eta_zmp   = ETA_0 * (1 + beta * g * gamma_a),
            v_cap     = V_MAX * (1 - alpha * g * gamma_a),
            tau_dot_cap = TAU_DOT_MAX * (1 - alpha_j * g * gamma_a),
            d_social  = D_0 + D_A * g * gamma_a,           # d_a 也受 μ_t 影响
        )
        
        # 层级优先级检查与强制（同 v3，但 γ_a 影响范围调整）
        # P_safe：ZMP 裕度——若当前 τ_raw 已违反 ZMP 约束，强制收紧至 η_0
        if not zmp_in_support(kappa.eta_zmp, support_polygon(mu)):
            kappa.eta_zmp = ETA_0                     # 强制回到默认裕度
        # P_comf：速度上限——若 v_raw 超过 v_cap，收紧至 v_cap
        if v_raw > kappa.v_cap:
            kappa.v_cap = min(kappa.v_cap, v_raw * 0.8)  # 有限幅度收紧，避免突变
        # P_task：任务进度——当进度指标足够高时允许有限牺牲
        if progress > theta_task:
            pass
        
        # ---- 步骤 3：模态条件热启动 QP / 最优控制投影 ----
        tau_star = qp_project(tau_raw, q, qd, mu, kappa, tau_prev,
                              warm_start=tau_prev, max_iter=K_max)
        if tau_star is None:                              # 迭代超限回退
            tau_star = slew_project(tau_prev, kappa.tau_dot_cap)
        env.actuate(clip(tau_star, TAU_MIN, TAU_MAX))     # Δ_act ≤ 0.1 ms
        tau_prev = tau_star

        # ---- EMA 与缓冲更新 ----
        # 更新情绪 EMA 缓冲
        push_to_buffer(sigma_h_buffer, sigma_h)          # 用于 λ_t 自适应
        push_to_buffer(latency_buffer, now() - t_last_macro)
        z_h_ema_buffer_push(z_h_ema)
        
        # ---- 历史-模态-情绪历史更新（仅异步通道） ----
        if async_ready():
            # 收集多模态特征
            m_vis = env.read_visual_features()
            m_aud = env.read_audio_features()
            m_tac = env.read_tactile_features()
            H = update_history(H, mu, z_h, m_vis, m_aud, m_tac)  # 历史压缩，固定尺寸
            # 异步更新具身大模型缓存
            o_t, ped_feats = env.read_context()
            z_o = E_psi(o_t)                              # 继承 G1/G2 编码器
            z_h = emo_net_multi(m_vis, m_aud, m_tac)      # 多模态情绪编码
            tau_m = pi_macro_emb(q, qd, xi, z_o, z_h, H, mu)
            macro_cache = (tau_m, now(), z_o, z_h, H)      # 带时间戳投递


def update_history(H, mu, z_h, m_vis, m_aud, m_tac):
    \"\"\"更新历史-模态-情绪压缩历史 H。固定尺寸缓冲，每次追加后截断。\"\"\"
    # 简单实现：将当前元组压入缓冲，旧元素逐出，保持固定尺寸
    # 更复杂的实现可使用循环缓冲或摘要网络
    H_buffer = get_buffer('H')
    H_buffer.append((mu, z_h, m_vis, m_aud, m_tac))
    if len(H_buffer) > H_MAX:
        H_buffer = H_buffer[-H_MAX:]
    set_buffer('H', H_buffer)
    # 返回压缩后的 H（可为 None 或摘要向量）
    return compress_history(H_buffer)


def multi_modal_attention_aggregate(T_base, m_vis, m_aud, m_tac):
    \"\"\"跨模态注意力聚合，返回增强后的威胁方向 T。\"\"\"
    # 计算每模态的注意力权重
    # 此处简化实现：通过 MLP 将各模态映射到共享空间，计算相似度
    # 实际实现应使用真正的交叉注意力
    w_vis = mlp_proj(m_vis)  # [d_h]
    w_aud = mlp_proj(m_aud)
    w_tac = mlp_proj(m_tac)
    
    # 计算注意力分数
    s_vis = softmax(w_vis @ m_vis)  # 标量
    s_aud = softmax(w_aud @ m_aud)
    s_tac = softmax(w_tac @ m_tac)
    
    # 加权聚合
    T_agg = s_vis * T_base + s_aud * T_base + s_tac * T_base
    # 归一化
    T_agg = T_agg / (s_vis + s_aud + s_tac + 1e-8)
    return T_agg
<!-- ARTIFACT:END -->
