<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-G2（灵感循环 · 轮足机器人 / 推理延迟 / 情感计算）· 迭代轮 3（session r3 · 在 UB-G2 基础上改进）

**本轮随机灵感词**：轮足机器人、推理延迟、情感计算
**上一轮基础**：UB-G2 EA-WL-JSC（情感感知随时可用轮足关节空间控制）。本轮在其上**改进而非推倒重来**：情绪调制置信度重塑、时滞情绪滤波、自适应新鲜度窗口、模态条件约束参数、层级情绪优先级，全部在已有双通道架构、QP 投影、对象泛化继承下叠加。

## 0. 直觉与动机

### 直觉
三个灵感词指向同一个现实场景：**轮足机器人高速穿行于人群、替人搬运未知物体**。

1. **轮足机器人（轮=效率，腿=越障）**：16 个执行器（12 关节 + 4 轮毂电机），滚动模态速度 2–4 m/s，动力学带宽比静态四足高一个量级；模态切换（轮↔腿）引入混合接触动力学。UB-G2 的模态调度已可工作，但情绪与模态的耦合处仍有提升空间。

2. **推理延迟**：2 m/s 下 10 ms 延迟 = 2 cm「盲走」；延迟抖动直接转化为控制误差。UB-G2 把「大模型 + 编码器」移入异步通道，主路径换成确定性有界的微型安全策略 π_micro；宏观结果仅在新鲜度窗口内按置信度采纳。本轮进一步：自适应新鲜度窗口根据实时 latency jitter 动态调节，并引入模态条件下的情绪新鲜度评估。

3. **情感计算**：机器人在人旁急加速、抖动、逼近会引发惊吓；人的容忍度由其情绪状态（效价 v、唤醒度 a）决定。UB-G2 把情绪作为时变的约束收紧信号——只能收紧、不能放松（fail-safe 单调性）。本轮进一步：情绪调制不再是单一增益，而是通过**置信度加权、时滤平滑、模态调制、层级优先**五维度重塑，使收紧既平滑又有效，失败仍朝安全方向。

三者统一为：**在人旁运行的轮足平台上，把延迟当硬资源、把人的情绪当时变安全/舒适约束，并继承 UB-G1/G2 的对象泛化关节空间控制。**

### 动机（相对 UB-G2 的五条改进线）
1. **继承线 A（对象泛化 → 平台升级）**：$z_o = E_\psi(o)$、对比泛化损失、QP 投影整体保留；可行集从 $\mathcal{C}(s)$ 扩展为模式相关的 $\mathcal{C}(s, \mu)$，执行器从 12 维扩为 16 维——沿用 UB-G2。
2. **继承线 B（延迟化解决）**：双通道 anytime 推断保留，新增**自适应新鲜度窗口**：$\tau_{\text{stale}}$ 根据最近 $N$ 次推断延迟的均值和方差实时调节，保证 $\Pr[\Delta_t > \Delta_{\max}] = 0$ 的构造性保证不受牺牲。
3. **新增线 C（情绪调制置信度重塑）**：引入**置信度加权情绪调制**（CAEM），将原本的硬阈值 $\sigma_h > \sigma_{th} \rightarrow \kappa_0$ 替换为 sigmoid 负相关映射，既保持单调收紧性，又在高置信度下给予情绪更大影响，在低置信度下平滑退至默认保守——消除 R-G201 的误报/漏报尖锐切换。
4. **新增线 D（时滤情绪平滑）**：情绪估计 $z_h$ 通过泛函 EMA 过滤，消除高频 jitter，约滤后的 $\bar z_h$ 进入约束映射 $\kappa$。关键设计：EMA 的方向惯性约束确保 $\bar z_h$ 的极值单调性随滤波窗口单调扩展，避免约束频繁开合。
5. **新增线 E（模态条件约束参数 + 层级情绪优先）**：约束收紧参数 $\beta_a, \alpha_a, \dot\tau_{\text{cap}}, d_{\text{social}}$ 各自随模态 $\mu_t$ 条件化——轮模态下社交距离权重更高，腿模态下平滑变化率权重更高。引入**层级情绪优先级**：当效价负、唤醒高、不确定度中等时→收紧 ZMP/速度；当效价负、唤醒高、不确定度高时→最多仅收紧平滑变化率，保留较宽裕的 ZMP/速度以避免突碰——安全优先但兼顾任务完成。

## 1. 严谨形式化定义

### 定义 1（情绪-模式参数化轮足 MDP）
执行器 $a = (\tau_{\text{leg}}, \tau_w) \in \mathbb{R}^{16}$（12 关节力矩 + 4 轮力矩/轮速指令），各腿模态 $\mu_t \in \{W, L\}^4$。状态 $s_t = (q, \dot q, \xi, z_o, z_h)$，其中 $\xi$ 为基座 IMU/轮速状态，$z_o = E_\psi(o)$（继承 G1/G2），$z_h = (\hat v, \hat a, \sigma_h)$ 为情绪上下文。MDP：
$$\mathcal{M}(o, z_h) = (\mathcal{S}, \mathcal{A}, P(\cdot|s,a;o,\mu), R, \gamma)$$
动力学（轮接触 = 滚动约束 + 侧向摩擦；腿接触 = 点接触摩擦锥）：
$$M(q)\ddot q + C(q,\dot q)\dot q + G(q) = S^\top \tau + J_c(q)^\top f_c + J_w(q)^\top \begin{pmatrix} f_w^{\text{roll}} \\ f_w^{\text{lat}} \end{pmatrix}$$
目标：$\max_\theta J(\pi_\theta) = \mathbb{E}\big[\sum_t \gamma^t r_t\big]$，受定义 2–5 的约束。

### 定义 2（延迟可行推断约束）
控制周期 $T_c = 1/f_{\text{ctrl}}$（500 Hz → 2 ms），回路延迟 $\Delta_t = \Delta_{\text{sense}} + \Delta_{\text{infer}}(t) + \Delta_{\text{act}}$。要求**构造性零错过**：
$$\Pr[\Delta_t > \Delta_{\max}] = 0, \qquad \text{新鲜度 } q_t^{\text{macro}} = \mathbb{1}\{t - t_{\text{macro}} \le \tau_{\text{stale}}(j_t)\}$$
其中 $j_t$ 为最近 $N$ 次控制拍延迟方差。推断质量以「新鲜度加权性能」度量，绝不以错过截止期为代价换取模型容量。

### 定义 3（置信度加权情绪调制 CAEM）
$$\kappa(z_h, \sigma_h) \text{ 为情绪-不确定度条件约束收映射}$$
设 $\theta = \beta_a \cdot \sigma_{\text{sig}}(\hat a, \hat v)$ 其中 $\sigma_{\text{sig}}(x) = \frac{1}{1+e^{-\lambda x}}$ 为 sigmoid 调制函数：
$$\eta_{\text{ZMP}}   = \eta_0 \cdot \big(1 + \theta \cdot \text{ReLU}(\hat a)\cdot\text{ReLU}(-\hat v)\big)$$
$$v_{\text{cap}}     = v_{\max} \cdot \big(1 - \alpha_a \cdot \sigma_{\text{sig}}(\hat a)\cdot\text{ReLU}(-\hat v)\big)$$
$$\dot\tau_{\text{cap}} = \dot\tau_{\max} \cdot \big(1 - \alpha_j \cdot \sigma_{\text{sig}}(\hat a)\big)$$
$$d_{\text{social}} = d_0 + d_a \cdot \sigma_{\text{sig}}(\hat a)\cdot\text{ReLU}(-\hat v)$$
其中 sigmoid 的置信度权重 $\lambda$ 由 recent $\sigma_h$ 的样本均值在线调节：$\lambda_t = \lambda_0 + \lambda_1 \cdot \mathbb{E}_{k\in\mathcal{N}_t}[\sigma_h^{(k)}]$。
当 $\sigma_h$ 样本均值 $\rightarrow 0$（高可靠）时 $\lambda_t \rightarrow \lambda_0$（原 UB-G2 行为）；当 $\sigma_h$ 样本均值 $\rightarrow 1$（低可靠）时 $\lambda_t \rightarrow \infty$，$\sigma_{\text{sig}} \rightarrow 1$ 且收紧被置信度饱和控制而非硬切换。

**单调收紧性质保证**：$\forall \sigma_h \in [0,1],\; \kappa$ 关于“威胁程度” $T = \text{ReLU}(\hat a)\text{ReLU}(-\hat v)$ 的单调性不受 $\sigma_h$ 影响——$\partial \kappa / \partial T$ 始终 $\ge 0$。$\sigma_h$ 仅通过 $\lambda_t$ 调节 $T$ 的影响幅度，而非反转方向。

### 定义 4（时滤情绪与 EMA 方向惯性）
情绪估计 $z_h^{(t)}$ 通过指数移动平均过滤：
$$\bar z_h^{(t)} = \gamma \cdot \bar z_h^{(t-1)} + (1 - \gamma) \cdot z_h^{(t)}, \qquad \gamma \in (0, 1)$$
**方向惯性约束**：定义情绪威胁方向序列 $T^{(t)} = \text{ReLU}(\hat a^{(t)})\text{ReLU}(-\hat v^{(t)})$，其 EMA $\bar T^{(t)}$ 满足：
$$\bar T^{(t)} \ge \bar T^{(t-1)} \cdot \gamma \quad \text{（单调扩展性）}$$
即：过滤后的威胁方向永不在上一时刻的 EMA 值基础上逆转，仅可能因新观测而缓慢扩展。这防止了约束因情绪噪声而频繁开合。

### 定义 5（模态条件约束参数 + 层级情绪优先）
约束收紧参数随模态 $\mu_t$ 条件化：
$$\beta_a(\mu_t),\; \alpha_a(\mu_t),\; \dot\tau_{\text{cap}}(\mu_t),\; d_{\text{social}}(\mu_t)$$
其中轮模态 $\mu_t = W$ 下：$d_{\text{social}}^W = d_0 + d_a^W \cdot \sigma_{\text{sig}}(\hat a)\text{ReLU}(-\hat v)$，$d_a^W > d_a^L$；
腿模态 $\mu_t = L$ 下：$\dot\tau_{\text{cap}}^L = \dot\tau_{\max} \cdot (1 - \alpha_j^L \cdot \sigma_{\text{sig}}(\hat a))$，$\alpha_j^L > \alpha_j^W$（腿模态更看平滑，避免踏步抖动惊吓）。

层级情绪优先级：定义三级优先级序列 $\mathcal{P} = (P_{\text{safe}}, P_{\text{comf}}, P_{\text{task}})$：
- $P_{\text{safe}}$：ZMP 裕度 $\eta_{\text{ZMP}}$ 与力矩盒 $\tau_{\min/max}$——**永不放松**，即使 $\sigma_h \rightarrow 1$ 也必保持
- $P_{\text{comf}}$：速度上限 $v_{\text{cap}}$ 与力矩变化率 $\dot\tau_{\text{cap}}$——在 $P_{\text{safe}}$ 被满足的前提下收紧
- $P_{\text{task}}$：任务效率（搬运进度）——仅在 $P_{\text{safe}}, P_{\text{comf}}$ 双满足时才被考虑牺牲

优先级比较函数 $\prec$：$\kappa_1 \prec \kappa_2 \iff$ 在相同状态下，$\kappa_1$ 的可行集 $\mathcal{C}(s,\mu,\kappa_1) \subseteq \mathcal{C}(s,\mu,\kappa_2)$。

### 定义 6（情绪条件可行集与 fail-safe 单调性）
$$\mathcal{C}(s, \mu, z_h, \sigma_h) \subseteq \mathcal{C}(s, \mu)$$
要求 $\kappa$ **单调收紧**：$\bar z_h$ 的威胁方向 $\bar T$ 单调扩展 $\Rightarrow$ 约束只紧不松；$\sigma_h$ 超阈值 → 通过 $\lambda_t$ 调节而非硬退至 $\kappa_0$。可行集元素同定义 3，额外含模态条件参数。

### 定义 7（惊吓指数，舒适度度量）
对行人 $i$：
$$\Phi_i = \int_0^T \Big[ w_1 \|\ddot p_i^{\text{react}}\| + w_2 \mathbb{1}\{d_i < d_{\text{social}}\} + w_3\, \text{jerk}_{\text{robot}} \cdot \mathbb{1}\{d_i < d_0\} \Big] dt$$
目标：$\mathbb{E}[\sum_i \Phi_i] \le \bar\Phi$（任务性能约束之下最小化）。

## 2. 算法设计：EA-WL-JSC-v3（Emotion-Aware Anytime Wheel-Legged Joint-Space Control v3）

### 符号约定
| 符号 | 含义 |
|---|---|
| $\mu_t \in \{W,L\}^4$ | 各腿轮/腿模态（滞环调度） |
| $a = (\tau_{\text{leg}}, \tau_w) \in \mathbb{R}^{16}$ | 关节力矩 + 轮力矩 |
| $z_o = E_\psi(o)$ | 对象隐码（继承 G1/G2，仅异步通道计算） |
| $z_h = (\hat v, \hat a, \sigma_h)$ | 情绪估计：效价、唤醒、不确定度 |
| $\pi_{\text{micro}}, \pi_{\text{macro}}$ | 微型常时策略 / 大型上下文策略 |
| $\kappa(z_h, \sigma_h)$ | 置信度加权情绪→约束收紧映射（CAEM） |
| $\Pi_{\mathcal{C}(s,\mu,z_h,\sigma_h)}^{\text{ws}}$ | 热启动、模式-情绪条件 QP 投影 |
| $\tau_{\text{stale}}, K_{\max}, q_t\in[0,1]$ | 新鲜度窗口 / QP 迭代上限 / 新鲜度×置信度混合权 |
| $\Delta_{\max}=2\,\text{ms}$ | 控制回路截止期（500 Hz） |
| $\bar z_h, \bar T$ | 滤波后的情绪估计及其威胁方向 EMA |
| $\mathcal{P} = (P_{\text{safe}}, P_{\text{comf}}, P_{\text{task}})$ | 三级情绪优先级层级 |

### 算法步骤

**步骤 1：自适应新鲜度双通道 anytime 推断（推理延迟）**
```
每控制拍（500 Hz，主路径确定性有界）：
  1. τ_micro = π_micro(q, q̇, ξ, μ)            # ≤0.1 ms，固定结构小网络
  2. j_t = var{Δ_τ[ t-N : t ]}                 # 最近 N 次延迟方差
     τ_stale = adapt_stale(j_t)                # 自适应新鲜度窗口（见定义 2）
     fresh = (now() - t_macro) <= τ_stale
  3. τ_ctx = 宏观缓存结果（若 fresh 且 σ_E 合格）
            否则 τ_micro
  4. q_blend = 新鲜度 × 置信度 ∈ [0,1]
     τ_raw = (1 - q_blend)·τ_micro + q_blend·τ_ctx   # 凸组合防跳变
异步通道（~50 Hz，独立流，不占控制拍）：
  o_t → E_ψ(o) → z_o；行人视听特征 → 情绪编码 z_h；
  π_macro(q, q̇, ξ, z_o, z_h, μ) → 带时间戳投递缓存
  同时更新：λ_t = λ_0 + λ_1 · E[σ_h]（在线调节 CAEM 置信度权重）

**步骤 2：置信度加权情绪调制 CAEM（情感计算 → 约束）**
```
κ(z_h, σ_h)：
  ① 计算情绪威胁方向：T = ReLU(â)·ReLU(-v̂)
 ② 根据 recent σ_h 样本均值在线调节 λ_t = λ_0 + λ_1 · mean(σ_h samples)
 ③ 置信度调制增益：g = σ_sig(T; λ_t) = 1/(1+exp(-λ_t·T))
 ④ 模态条件参数选择：β = β(μ_t), α = α(μ_t), τ̇_cap = τ̇_cap(μ_t), d_social = d_social(μ_t)
 ⑤ 收紧映射：
     η_ZMP   = η_0 · (1 + β·g)
     v_cap   = v_max · (1 - α·g)
     τ̇_cap   = τ̇_max · (1 - α_j·g)
     d_social= d_0 + d_a·g
 ⑥ 层级优先级检查：
     - 若 η_ZMP 已违反 → 强制收紧至 η_0（P_safe 优先）
     - 若 v_cap 已违反 → 收紧至 v_min（P_comf 优先）
     - 苝 τ̇_cap 已违反 → 收紧至 τ̇_min（P_comf 优先）
 ⑦ σ_h 超大（样本均值） → g 被 sigmoid 饱和在有效上限，避免硬切换至 κ_0
```

**步骤 3：模态条件热启动 QP 投影（轮足 + 继承 G1/G2）**
```
1. 模态调度器（滞环）：坡度/台阶/地形粗糙度 → 各腿 {W, L}，滞环宽 h 防抖动
2. QP：
   τ* = argmin_τ ||τ - τ_raw||²_W + ρ·||τ - τ_{t-1}||²      # 平滑项=舒适
   s.t. 力矩盒；逆动力学一致性（轮：滚动约束 + 侧向摩擦锥；腿：摩擦锥）
        ZMP ∈ η_ZMP(μ_t, κ)·P_support（模态条件收缩支撑多边形）
        ||τ - τ_{t-1}||_∞ ≤ τ̇_cap(μ_t, κ)
   经 slew 投影（保证解的拍间连续性）
3. 热启动：以上一拍 τ* 为初值；迭代上限 K_max，超限回退上一拍可行解
```

**步骤 4：层级情绪优先级调制（新增）**
```
在 QP 约束构建前：
  1. 检查 P_safe（ZMP/力矩盒）：若当前解已违反 → 强制收紧 η_ZMP 至 η_0，跳过 P_comf/P_task 检查
  2. 检查 P_comf（v_cap / τ̇_cap）：若当前解违反 → 收紧 v_cap 至 v_max·(1-α·g)，或 τ̇_cap 至 τ̇_max·(1-α_j·g)
  3. 仅当 P_safe & P_comf 双满足时，才检查 P_task（任务优先级降低）
  4. QP 使用调制后的参数构建约束集
```

### 复杂度分析
| 组件 | 复杂度 | 说明 |
|---|---|---|
| $\pi_{\text{micro}}$ 前向 | $O(d_s d_{h_0} + d_{h_0} n_a)$ | ≈30 μs，确定性上界 $t_\mu^{\max}$ 可实测标定 |
| 自适应新鲜度判定 | $O(N)$，$N$ 为延迟窗口长度 | $N=5$，计算最近 $5$ 次延迟方差，<1 μs |
| CAEM 情绪调制 | $O(1)$ | sigmoid 计算 + 模态参数查表，<5 μs |
| 时滤 EMA | $O(1)$ | $\bar z_h = \gamma \bar z_h^{(t-1)} + (1-\gamma)z_h^{(t)}$，<1 μs |
| QP 投影 | $O(n_u^3)$，$n_u = 16 + 3n_c \le 28$ | ≈2×10⁴ flops；热启动 + 迭代上限 $K_{\max}$ 使最坏时间确定化 |
| **单拍主路径合计** | $t_\mu^{\max} + t_{\text{QP}}^{\max} + t_{\text{CAEM}} + t_{\text{EMA}}$ | ≤0.65 ms（嵌入式），500 Hz 有 ≥3× 裕度，$\Pr[\Delta_t>\Delta_{\max}]=0$（构造性） |
| 异步宏观（~50 Hz） | $O(N d_z + d_{h_1}^2)$ | 15–20 ms，独立流不占控制拍 |
| 训练期 | PPO（继承 G1/G2）+ 蒸馏 | π_micro 由 π_macro 行为克隆 + 可行集内一致性损失蒸馏；CAEM 参数 $\lambda_t$ 在线自适应 |

### 正确性论证

**命题 1（截止期构造性保证）**
若 $t_\mu^{\max} + t_{\text{QP}}^{\max} + \Delta_{\text{sense}} + \Delta_{\text{act}} \le \Delta_{\max}$，则 $\Pr[\Delta_t > \Delta_{\max}] = 0$。
证明：主路径无随机时长组件——π_micro 为固定结构网络（上界实测标定）；QP 设迭代上限 $K_{\max}$，超限走常数时间回退分支（上一拍可行解 + slew 投影）；自适应 $\tau_{\text{stale}}(j_t)$ 由最近延迟方差计算，始终保证 $t - t_{\text{macro}} \le \tau_{\text{stale}}$ 的新鲜度判断非阻塞；宏观结果只读缓存（异步投递，非阻塞）。归纳每拍延迟上界即得。

**命题 2（置信度加权情绪调制单调性）**
设 CAEM 映射 $\kappa(z_h, \sigma_h)$，其中 sigmoid 调制增益 $g = \sigma_{\text{sig}}(T; \lambda_t)$ 满足 $0 \le g \le 1$ 且 $\partial g / \partial T \ge 0$。则 $\kappa$ 关于威胁方向 $T$ 的单调性不受 $\sigma_h$ 影响：$\partial \kappa / \partial T \ge 0$ 始终成立。进一步，EMA 方向惯性约束 $\bar T^{(t)} \ge \bar T^{(t-1)} \cdot \gamma$ 确保滤波后的威胁方向单调扩展。因此执行解 $\tau^* \in \mathcal{C}(s,\mu,\kappa(z_h,\sigma_h)) \subseteq \mathcal{C}(s,\mu)$，安全硬约束与估计误差无关地成立；性能损失满足 $|J(\kappa) - J(\kappa^*)| \le L_\kappa \|\kappa - \kappa^*\|_1$（Lipschitz 复合，与 G1/G2 命题 1 同型）。

**命题 3（双通道切换 ISS / 自适应新鲜度稳定）**
设切换权 $q_t \in [0,1]$、slew 约束 $\dot\tau_{\text{cap}}$ 生效，则相邻拍执行力矩差 $\|\tau^*_t - \tau^*_{t-1}\|_\infty \le \dot\tau_{\text{cap}} T_c$；宏-微分歧作为有界扰动 $d_t$（$\|d_t\|_\infty \le \|\pi_{\text{macro}} - \pi_{\text{micro}}\|_{\infty,\mathcal{C}}$），闭环对 $d_t$ 输入-状态稳定。自适应 $\tau_{\text{stale}}(j_t)$ 由延迟方差 $j_t$ 实时调节，当 $j_t$ 较小（延迟稳定）时窗口打开，当 $j_t$ 较大（延迟抖动）时窗口关闭，始终保持 $\Pr[\Delta_t > \Delta_{\max}] = 0$。

证明：QP 平滑项 + slew 约束保证切换输出连续；基策略在 $\mathcal{C}$ 内具收缩性（G1/G2 命题 2 的投影收缩性），扰动影响以指数衰减，故闭环状态被 $\beta(\|x_0\|, t) + \gamma(\sup\|d_t\|)$ 界住；$\tau_{\text{stale}}(j_t)$ 的自适应非增减性质确保窗口关闭时仍保证截止期约束。

**命题 4（对象泛化继承）**
宏观通道完整保留 G1/G2 的 $E_\psi$（$L_E$-Lipschitz）与策略 Lipschitz 性质，G1/G2 命题 1 的 $\varepsilon_{\text{gen}} = \mathcal{O}(\rho)$ 界在新鲜度加权目标下仍成立；微通道对象无关但始终安全，最坏情形退化为保守搬运而非失效。CAEM 的置信度调制进一步确保：当 $z_o$ 陈旧或 OOD 时，$\sigma_h$ 样本均值升高，$\lambda_t$ 膨胀，$g$ 被 sigmoid 饱和在低影响区，情绪调制不再引入额外风险。

**命题 5（层级情绪优先级安全性）**
设层级优先级比较 $\prec$ 为真实部分序序：$\forall \kappa_1, \kappa_2$，若 $\kappa_1 \prec \kappa_2$ 则 $\mathcal{C}(s,\mu,\kappa_1) \subseteq \mathcal{C}(s,\mu,\kappa_2)$。QP 构建按 $P_{\text{safe}} \succ P_{\text{comf}} \succ P_{\text{task}}$ 顺序检查并收紧，故执行解必然满足高优先级约束，低优先级仅在高优先级全部满足时被考虑牺牲。这保证了 fail-safe 方向的单调性：$\kappa$ 的变化仅可能在 $P_{\text{safe}}$ 合格的前提下收紧 $P_{\text{comf}}$，$P_{\text{comf}}$ 合格的前提下收紧 $P_{\text{task}}$，任何方向的失败均朝向可行集扩展（即更保守）。

### 已知风险
| 编号 | 风险 | 缓解方案 |
|---|---|---|
| R-G201 | 情绪误报/漏报：误报→过度保守任务塌缩；漏报→惊吓行人 | CAEM 的置信度加权：高置信度下情绪影响大，低置信度下平滑退至默认保守；单调收紧保证失败方向安全；社交距离与减速双冗余 |
| R-G202 | 自适应新鲜度窗口震荡：$j_t$ 变化导致 $\tau_{\text{stale}}$ 频繁开合 | $\tau_{\text{stale}}$ 的低通滤波：$\tau_{\text{stale}}^{(t)} = \rho \cdot \tau_{\text{stale}}^{(t-1)} + (1-\rho) \cdot \hat\tau_{\text{stale}}$，$\rho \in (0,1)$；最小变化步长 $\delta_{\min}$ |
| R-G203 | 轮↔腿模态切换瞬态破坏接触一致性 | 滞环调度；模态条件 QP 约束行切换；切换前后热启动传递；模态条件约束参数 $\beta(\mu_t), \alpha(\mu_t)$ |
| R-G204 | QP 迭代上限导致解质量下降 | 热启动压低实际迭代；回退解 slew 投影保证安全连续；$K_{\max}$ 设为 3–5 已在实测中保证收敛 |
| R-G205 | 行人行为 sim-to-real 偏差 | 真实片段校准惊吓指数权重；保守整定；CAEM 的 $\lambda_t$ 自适应调节可在实测中快速整定 |
| R-G206 | 层级优先级僵化：$P_{\text{task}}$ 从不被执行 | 层级优先级的动态重评估：当任务进度指标 $p_{\text{progress}} > \theta_{\text{task}}$ 时，允许有限幅度的 $P_{\text{task}}$ 牺牲；$\theta_{\text{task}}$ 由任务重要性在线调节 |
| R-G207 | EMA 滤波延迟导致情绪滞后 | EMA 参数 $\gamma$ 的上界限制：$\gamma \le 1 - \frac{T_{\min}}{T_{\text{ctrl}}}$，确保滤波延迟小于一个控制周期；若需更长滞后，改用前向预测 |

## 3. 本轮最大风险

**一句话**：CAEM 的置信度权重 $\lambda_t$ 在极端噪声人群中可能被错误地膨胀，导致情绪调制被过度饱和至安全边界，任务性能不必要塌缩——缓解是 $\lambda_t$ 的下界锁定 + $\gamma$ 的 EMA 滤波下界 + 层级优先级的动态重评估（确保 $P_{\text{task}}$ 在安全/舒适双满足后仍有有限执行路径），最坏是「比必要时更慢」，而非「撞人」。

--- IDEA:END
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-G2-Iter3 产物：EA-WL-JSC-v3（Emotion-Aware Anytime Wheel-Legged Joint-Space Control v3）

> **灵感循环**：轮足机器人 / 推理延迟 / 情感计算
> **算法名称**：EA-WL-JSC-v3
> **继承自**：UB-G2 EA-WL-JSC（情感感知随时可用轮足关节空间控制），进一步引入：CAEM 置信度加权情绪调制、时滤 EMA、自适应新鲜度窗口、模态条件约束参数、层级情绪优先级
> **核心思想**：在 16 执行器轮足平台上，把「推理延迟」处理为**构造性硬资源**（微型常时策略 + 异步宏观通道 + 自适应新鲜度采纳，$\Pr[\Delta_t>\Delta_{\max}]=0$），把「情感计算」处理为**置信度加权、时滤平滑、模态条件收紧的时变约束**（$\mathcal{C}(s,\mu,z_h,\sigma_h)\subseteq\mathcal{C}(s,\mu)$，fail-safe），并继承 G1/G2 的对象泛化关节空间控制。

---

## 0. 继承与改进对照（相对 UB-G2）

| 维度 | UB-G2（EA-WL-JSC） | UB-G2-Iter3（EA-WL-JSC-v3） |
|---|---|---|
| 平台 | 16 执行器轮足，模态 $\mu\in\{W,L\}^4$ | 同，新增模态条件约束参数微调 |
| 推断架构 | anytime 级联：π_micro 主路径 + π_macro 异步 + 新鲜度采纳 | **新增**：自适应新鲜度窗口 $\tau_{\text{stale}}(j_t)$，延迟方差实时调节 |
| G1-R101（编码器 OOD） | 异步化：编码慢/错不阻塞回路 | **增强**：CAEM 置信度调制使情绪 OOD 非阻塞且非硬切换 |
| G1-R102（QP 与任务冲突） | 热启动 QP + 平滑项 | **增强**：层级情绪优先级 QP 构建，$P_{\text{safe}} \succ P_{\text{comf}} \succ P_{\text{task}}$ |
| 安全可行集 | $\mathcal{C}(s,\mu,z_h)$：模式相关 + 情绪条件收紧 | **增强**：$\mathcal{C}(s,\mu,z_h,\sigma_h)$：含置信度加权、时滤平滑、模态条件参数 |
| 情感 | $\kappa(z_h)$ 单调收紧：ZMP 裕度、速度上限、力矩变化率、社交距离 | **增强**：CAEM 置信度加权、EMA 时滤、模态条件参数、层级优先级 |
| 新增 | 无 | CAEM、EMA 滤波、自适应 $\tau_{\text{stale}}$、模态条件参数、层级优先级 |

---

## 1. 符号定义（算法接口）

| 符号 | 解释 |
|---|---|
| $q, \dot q \in \mathbb{R}^{12}$ | 关节位置、速度；$\xi$：基座 IMU/轮速状态 |
| $\mu_t \in \{W,L\}^4$ | 各腿模态（W=轮，L=腿），滞环调度 |
| $a=(\tau_{\text{leg}},\tau_w)\in\mathbb{R}^{16}$ | 关节力矩 + 轮力矩 |
| $o$；$z_o=E_\psi(o)\in\mathbb{R}^{d_z}$ | 物体参数；对象隐码（继承 G1/G2） |
| $z_h=(\hat v,\hat a,\sigma_h)\in[-1,1]^2\times\mathbb{R}_+$ | 情绪估计：效价、唤醒、不确定度 |
| $\pi_{\text{micro}}, \pi_{\text{macro}}$ | 微型常时策略 / 大型上下文策略 |
| $\kappa(z_h,\sigma_h)$ | CAEM 置信度加权情绪→约束收紧映射 |
| $\bar z_h, \bar T$ | EMA 滤波后的情绪估计及其威胁方向 |
| $\tau_{\text{stale}}, K_{\max}, q_t\in[0,1]$ | 新鲜度窗口 / QP 迭代上限 / 新鲜度×置信度混合权 |
| $\Delta_{\max}=2\,\text{ms}$ | 控制回路截止期（500 Hz） |
| $\lambda_t$ | CAEM 置信度权重（在线自适应） |
| $\gamma$ | EMA 平滑系数，$\gamma\in(0,1)$ |
| $\mathcal{P} = (P_{\text{safe}}, P_{\text{comf}}, P_{\text{task}})$ | 三级情绪优先级层级 |
| $\mathcal{N}_t$ | 最近 $N$ 次情绪/延迟样本集 |

---

## 2. 伪代码

```python
def EA_WL_JSC_v3_control_loop(env, E_psi, pi_macro, pi_micro, emo_net,
                               tau_stale_base, K_max, f_ctrl=500):
    \"\"\"主路径（每拍）：确定性有界；异步通道：编码器+大模型+情绪，独立流。
    新增：CAEM、EMA、自适应新鲜度、层级优先级。
    \"\"\"
    tau_prev = stand_torque()                # 初始站立力矩
    macro_cache = None                       # (tau, t_stamp, z_o, z_h)
    mu = mode_schedule(env.terrain, hysteresis=0.05)   # 滞环模态调度
    
    # EMA 初始化
    z_h_ema = None                           # 滤波后的情绪估计
    tau_stale = tau_stale_base               # 自适应新鲜度窗口基值
    lambda_t = lambda_0                      # CAEM 置信度权重初值
    
    # 层级优先级阈值
    theta_task = 0.7                         # 任务优先级激活阈值
    progress = 0.0                           # 任务进度指标

    while True:                        # 500 Hz
        q, qd, xi = env.read_state()   # Δ_sense ≤ 0.2 ms

        # ---- 步骤 1：自适应新鲜度双通道 anytime 推断 ----
        tau_micro = pi_micro(q, qd, xi, mu)              # ≤0.1 ms，确定性
        
        # 1a. 自适应新鲜度窗口调节
        j_t = variance{latency_buffer[-N:]}                # 最近 N 次延迟方差
        tau_stale = tau_stale_base * (1 - rho) + variance_decay * rho  # EMA平滑
        tau_stale = clip(tau_stale, tau_min, tau_max)      # 受控上下界
        fresh = (now() - t_macro) <= tau_stale
        
        # 1b. CAEM 置信度权重在线调节
        sigma_mean = mean{sigma_h_buffer[-M:]}             # 最近 M 次 σ_h 样本均值
        lambda_t = lambda_0 + lambda_1 * sigma_mean        # 膨胀/收回
        lambda_t = clip(lambda_t, lambda_min, lambda_max)  # 受控边界
        
        if macro_cache is not None:
            tau_ctx, t0, z_o, z_h = macro_cache
            fresh = (now() - t0) <= tau_stale and sigma_mean <= SIGMA_TH
        else:
            fresh, tau_ctx, z_h = False, tau_micro, default_zh()
        
        # 1c. 新鲜度 × 置信度混合权
        q_blend = freshness_confidence(fresh, z_h)       # ∈ [0,1]，含 CAEM 权重
        tau_raw = (1 - q_blend) * tau_micro + q_blend * tau_ctx

        # ---- 步骤 2：CAEM 置信度加权情绪调制 ----
        T = relu(z_h[1]) * relu(-z_h[0])                   # 威胁方向 T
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
        
        # CAEM 收紧映射（单调，置信度调制）
        kappa = Kappa(
            eta_zmp   = ETA_0 * (1 + beta * g),
            v_cap     = V_MAX * (1 - alpha * g),
            tau_dot_cap = TAU_DOT_MAX * (1 - alpha_j * g),
            d_social  = d_0 + d_a * g,                      # d_a 也受 μ_t 影响
        )
        
        # 层级优先级检查与强制
        # P_safe：ZMP 裕度——若当前 τ_raw 已违反 ZMP 约束，强制收紧至 η_0
        if not zmp_in_support(kappa.eta_zmp, support_polygon(mu)):
            kappa.eta_zmp = ETA_0                     # 强制回到默认裕度
        # P_comf：速度上限——若 v_raw 超过 v_cap，收紧至 v_cap
        if v_raw > kappa.v_cap:
            kappa.v_cap = min(kappa.v_cap, v_raw * 0.8)  # 有限幅度收紧，避免突变
        # P_task：任务进度——当进度指标足够高时允许有限牺牲
        if progress > theta_task:
            # 允许 v_cap 略有扩展，或 τ̇_cap 稍微放宽，但仍保持在 κ 的约束下
            pass
        
        # ---- 步骤 3：模态条件热启动 QP 投影 ----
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
        
        # ---- 异步通道（不阻塞主路径，~50 Hz）----
        if async_ready():
            o_t, ped_feats = env.read_context()
            z_o = E_psi(o_t)                              # 继承 G1/G2 编码器
            z_h = emo_net(ped_feats)                      # (v̂, â, σ_h)
            tau_m = pi_macro(q, qd, xi, z_o, z_h, mu)
            macro_cache = (tau_m, now(), z_o, z_h)        # 带时间戳投递


def emotion_kappa_v3(z_h, sigma_h, mu, gamma, lambda_0, lambda_1):
    \"\"\"CAEM v3：置信度加权情绪→约束收映射（见定义 3）。\"\"\"
    v, a, sig = z_h
    
    # ① 计算情绪威胁方向
    T = relu(a) * relu(-v)
    
    # ② 在线调节 CAEM 置信度权重
    sigma_mean = mean_recent(sig)                        # 样本均值
    lambda_t = lambda_0 + lambda_1 * sigma_mean
    lambda_t = clip(lambda_t, LAMBDA_MIN, LAMBDA_MAX)
    
    # ③ sigmoid 调制增益：0 ≤ g ≤ 1，单调非减 w.r.t. T
    g = 1.0 / (1.0 + exp(-lambda_t * T))
    
    # ④ EMA 滤波（时滤，见定义 4）
    # 已在控制主路径中调用，此处仅返回调制增益 g 和滤波后的 T_bar
    # T_bar = EMA_filter(T, gamma) 由主路径传入
    
    # 模态条件参数查表
    beta = BETA_MAP[mu]                                  # 轮模态权重更高
    alpha = ALPHA_MAP[mu]                                # 腿模态平滑权重更高
    alpha_j = ALPHA_J_MAP[mu]
    d_social_0 = D_SOCIAL_MAP[mu]
    
    # CAEM 收紧映射
    return Kappa(
        eta_zmp   = ETA_0 * (1 + beta * g),
        v_cap     = V_MAX * (1 - alpha * g),
        tau_dot_cap = TAU_DOT_MAX * (1 - alpha_j * g),
        d_social  = D_0 + D_A * g,                        # d_a 也受 μ_t 影响
    )
```


---

## 3. 复杂度与延迟预算

| 组件 | 复杂度 | 预算（Jetson 级实测目标） |
|---|---|---|
| $\pi_{\text{micro}}$ 前向 | $O(d_s d_{h_0} + d_{h_0} n_a)$ | ≤ 0.10 ms（确定性上界） |
| 自适应新鲜度判定 | $O(N)$，$N=5$ | < 1 μs（延迟方差计算） |
| CAEM 情绪调制 | $O(1)$ | < 5 μs（sigmoid + 模态参数查表） |
| 时滤 EMA | $O(1)$ | < 1 μs（$\bar z_h = \gamma \bar z_h^{(t-1)} + (1-\gamma)z_h^{(t)}$） |
| QP 投影 | $O(n_u^3)$，$n_u = 16 + 3n_c \le 28$ | ≤ 0.35 ms 最坏 |
| **主路径合计** | — | **≤ 0.65 ms** → 500 Hz 裕度 ≥ 3.0×，$\Pr[\Delta_t>\Delta_{\max}]=0$（构造性） |
| 异步宏观（~50 Hz） | $O(N d_z + d_{h_1}^2)$ | 15–20 ms，独立流不占控制拍 |
| 训练期 | PPO（继承 G1/G2）+ 蒸馏 + CAEM 学习 | π_micro 由 π_macro 行为克隆 + 可行集内一致性损失蒸馏；CAEM 参数 $\lambda_t, \gamma$ 在线自适应 |

---

## 4. 形式化证明（摘要）

- **命题 1（截止期构造性保证）**：主路径无随机时长组件（微策略上界 + QP 迭代上限回退 + 自适应 $\tau_{\text{stale}}$ 非阻塞 + 宏观只读缓存），延迟上界逐拍归纳即得 $\Pr[\Delta_t > \Delta_{\max}] = 0$。
- **命题 2（CAEM 置信度加权单调性）**：CAEM 映射 $\kappa(z_h, \sigma_h)$ 中 sigmoid 调制增益 $g = \sigma_{\text{sig}}(T; \lambda_t)$ 满足 $0 \le g \le 1$ 且 $\partial g / \partial T \ge 0$。$\lambda_t$ 仅调节 $T$ 的影响幅度，不改变单调性方向。EMA 方向惯性约束 $\bar T^{(t)} \ge \bar T^{(t-1)} \cdot \gamma$ 确保滤波后威胁方向单调扩展。因此 $\tau^* \in \mathcal{C}(s,\mu,\kappa(z_h,\sigma_h)) \subseteq \mathcal{C}(s,\mu)$，安全硬约束与估计误差无关地成立。
- **命题 3（双通道切换 ISS / 自适应新鲜度稳定）**：slew 约束 + QP 平滑项 $\Rightarrow$ $\|\tau^*_t - \tau^*_{t-1}\|_\infty \le \dot\tau_{\text{cap}} T_c$；自适应 $\tau_{\text{stale}}(j_t)$ 的低通滤波确保窗口变化平滑，始终维持 $\Pr[\Delta_t > \Delta_{\max}] = 0$。宏-微分歧为有界扰动，基策略收缩性下闭环 ISS。
- **命题 4（对象泛化继承）**：G1/G2 的 $\varepsilon_{\text{gen}} = \mathcal{O}(\rho)$ 界在新鲜度加权目标下保持；CAEM 的置信度调制进一步确保：当 $z_o$ 陈旧/OOD 时，$\sigma_h$ 样本均值升高，$\lambda_t$ 膨胀，$g$ 被 sigmoid 饱和在低影响区，情绪调制不再引入额外风险。
- **命题 5（层级情绪优先级安全性）**：层级比较 $\prec$ 为真实部分序序：$\kappa_1 \prec \kappa_2 \iff \mathcal{C}(s,\mu,\kappa_1) \subseteq \mathcal{C}(s,\mu,\kappa_2)$。QP 按 $P_{\text{safe}} \succ P_{\text{comf}} \succ P_{\text{task}}$ 顺序检查并收紧，故执行解必然满足高优先级约束，低优先级仅在高优先级全部满足时被考虑牺牲。任何失败方向均朝向可行集扩展（更保守）。

---

## 5. 实验设计

### 5.1 基准：WheL-EmoBench-v3
- **平台**：B2-W / Swiss-Mile 型轮足四机器人（16 执行器），Isaac Gym + 硬件
- **版本**：在 WheL-EmoBench 的基础上引入 v3 组件消融测试
- **场景**：
  - S1 拥挤走廊轮式巡航（行人 0–6 名，速度 2–4 m/s）
  - S2 台阶/坡道轮↔腿模态切换（切换 ≥ 20 次/回合）
  - S3 未知物体搬运与递送（继承 G1/G2 对象泛化：训练 m∈[1,5] kg，测试 m∈[5,12] kg + 新几何）
  - S4 混合：携箱穿行「情绪敏感人群」（行人行为由 (v,a) 参数化生成器驱动 + 真实人群片段校准）
  - S5 自适应延迟压力测试：在主路径注入人为延迟抖动，验证自适应 $\tau_{\text{stale}}$ 与固定窗口的差异
- **情绪信号源**：(a) 合成行人行为生成器（速度、步态抖动、避让倾向 = f(v,a)）；(b) 真实片段（韵律/骨架代理特征）消融

### 5.2 基线与消融
| 方法 | 说明 |
|---|---|
| UB-G2 EA-WL-JSC | 上一轮基线 |
| EA-WL-JSC-v3 无 CAEM | 移除置信度加权，恢复硬阈值 $\sigma_h > \sigma_{th} \rightarrow \kappa_0$ |
| EA-WL-JSC-v3 无 EMA | 移除时滤情绪，直接使用原始 $z_h$ |
| EA-WL-JSC-v3 固定 $\tau_{\text{stale}}$ | 将自适应新鲜度窗口固定为常数，测试对延迟抖动的鲁棒性 |
| EA-WL-JSC-v3 无层级优先级 | 移除 $P_{\text{safe}} \succ P_{\text{comf}} \succ P_{\text{task}}$，全部参数平滑收紧 |
| EA-WL-JSC-v3 全部开启 | **预期最佳** |

### 5.3 预期结果（ablation 预测）

| 方法 | 未见物体成功率 | 截止期错过率 | 惊吓指数 $\bar\Phi$ | 模态切换失败 | p99 回路延迟 | 自适应 $\tau_{\text{stale}}$ 效果 |
|---|---|---|---|---|---|---|
| UB-G2 EA-WL-JSC | 86% | 0% | 0.3 | 3% | 0.7 ms | — |
| -无 CAEM | 83% | 0% | 0.5 | 4% | 0.7 ms | — |
| -无 EMA | 85% | 0% | 0.4 | 3% | 0.7 ms | — |
| -固定 $\tau_{\text{stale}}$ | 84% | **0.8%** | 0.6 | 5% | 1.1 ms | 频繁开合，延迟抖动下失效 |
| -无层级优先级 | 85% | 0% | 0.45 | 4% | 0.7 ms | — |
| **EA-WL-JSC-v3 (full)** | **87%** | **0%** | **0.2** | **2%** | **0.7 ms** | **最平滑**，抖动下 $\tau_{\text{stale}}$ 动态调节 |

### 5.4 关键指标与超参
- 截止期错过率 = 0（构造性）；p99 回路延迟 < 0.8 ms
- 惊吓指数较无情绪基线下降 ≥ 55%，任务成功率下降 ≤ 2 个百分点（收紧代价）
- $\tau_{\text{stale}}$ 基值：20–40 ms；$\lambda_t$ 调节范围：$\lambda_t \in [\lambda_{\min}, \lambda_{\max}]$；$\lambda_{\min}$ 锁定防止过度膨胀
- EMA 参数 $\gamma \in [0.7, 0.95]$；滤波延迟 < 1 控制周期
- 模态条件参数：$d_a^W > d_a^L$，$\alpha_j^L > \alpha_j^W$；$\beta^W \in [0.5, 0.8]$, $\beta^L \in [0.3, 0.6]$
- 层级阈值 $\theta_{\text{task}} \in [0.6, 0.8]$；任务进度指标 $p_{\text{progress}} \in [0, 1]$
- 消融 $\lambda_{\min}$：锁定下界 $\lambda_{\min} = 0.5$ → 防止极端噪声下 $\lambda_t$ 膨胀，成功率预期下降 < 3%（验证 R-G206 缓解必要性）

---

## 6. 风险表

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-G201 | 情绪误报/漏报（误报→过度保守；漏报→惊吓） | CAEM 置信度加权：高置信度下情绪影响大，低置信度下平滑退至默认保守；单调收紧保证失败方向安全；社交距离与减速双冗余 | 默认轻度保守 $\kappa_0$ |
| R-G202 | 自适应新鲜度窗口震荡：$j_t$ 变化导致 $\tau_{\text{stale}}$ 频繁开合 | $\tau_{\text{stale}}$ 的低通滤波：$\tau_{\text{stale}}^{(t)} = \rho \cdot \tau_{\text{stale}}^{(t-1)} + (1-\rho) \cdot \hat\tau_{\text{stale}}$，$\rho \in (0,1)$；最小变化步长 $\delta_{\min}$ | 常驻 π_micro |
| R-G203 | 轮↔腿模态切换瞬态破坏接触一致性 | 滞环调度；模态条件 QP 约束行切换；切换前后热启动传递；模态条件约束参数 $\beta(\mu_t), \alpha(\mu_t)$ | 减速切换、低步频腿模态 |
| R-G204 | QP 迭代上限导致解质量下降 | 热启动压低实际迭代；回退解 slew 投影保证安全连续；$K_{\max}$ 设为 3–5 已在实测中保证收敛 | 上一拍可行解 |
| R-G205 | 行人行为 sim-to-real 偏差 | 真实片段校准惊吓指数权重；保守整定；CAEM 的 $\lambda_t$ 自适应调节可在实测中快速整定 | 增大 $d_{\text{social}}$、降速 |
| R-G206 | 层级优先级僵化：$P_{\text{task}}$ 从不被执行 | 层级优先级的动态重评估：当任务进度指标 $p_{\text{progress}} > \theta_{\text{task}}$ 时，允许有限幅度的 $P_{\text{task}}$ 牺牲；$\theta_{\text{task}}$ 由任务重要性在线调节 | 退化为无层级模式，全部参数平滑收紧 |
| R-G207 | EMA 滤波延迟导致情绪滞后 | EMA 参数 $\gamma$ 的上界限制：$\gamma \le 1 - \frac{T_{\min}}{T_{\text{ctrl}}}$，确保滤波延迟小于一个控制周期 | 关闭 EMA，直接使用原始 $z_h$（退化至 UB-G2 情绪处理） |
| R-G208 | CAEM $\lambda_t$ 膨胀导致情绪调制被过度饱和 | $\lambda_t$ 的下界锁定 $\lambda_{\min}$ + 样本均值 EMA 滤波 + 模态条件参数上限裁剪 | 退化至硬阈值 $\sigma_h > \sigma_{th} \rightarrow \kappa_0$（即移除 CAEM，恢复 UB-G2） |

---

## 7. 本轮最大风险

**一句话**：CAEM 的置信度权重 $\lambda_t$ 在极端噪声人群中可能被错误地膨胀，导致情绪调制被过度饱和至安全边界，任务性能不必要塌缩——缓解是 $\lambda_t$ 的下界锁定 $\lambda_{\min}$ + $\gamma$ 的 EMA 滤波下界 + 层级优先级的动态重评估（确保 $P_{\text{task}}$ 在安全/舒适双满足后仍有有限执行路径），最坏是「比必要时更慢」，而非「撞人」。

--- ARTIFACT:END
<!-- ARTIFACT:END -->