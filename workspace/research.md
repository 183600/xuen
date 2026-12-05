<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-G2（灵感循环 · 轮足机器人 / 推理延迟 / 情感计算）· 迭代轮 2（session r2 · 继承 UB-G1 改进）

**本轮随机灵感词**：轮足机器人、推理延迟、情感计算
**上一轮基础**：UB-G1 GenQuad-JSC（对象泛化四足关节空间控制）。本轮在其上**改进而非推倒重来**：对象泛化编码、QP 安全投影、PPO 训练框架全部保留，平台升级为轮足、推理架构改为 anytime 级联、新增情绪条件约束收紧。

## 0. 直觉与动机

### 直觉
三个灵感词指向同一个现实场景：**轮足机器人高速穿行于人群、替人搬运未知物体**。

1. **轮足机器人（轮=效率，腿=越障）**：16 个执行器（12 关节 + 4 轮毂电机），滚动模态速度 2–4 m/s，动力学带宽比静态四足高一个量级；模态切换（轮↔腿）引入混合接触动力学。
2. **推理延迟**：2 m/s 下 10 ms 延迟 = 2 cm「盲走」；延迟抖动直接转化为控制误差。UB-G1 把「大模型 + 对象编码器 $E_\psi$」放在主路径，在轮足平台不可行——且 G1 已知风险 R-G101（编码器 OOD）的延迟化形态是：编码慢/编码错会**阻塞**控制回路。延迟必须作为一等公民资源来调度。
3. **情感计算**：机器人在人旁急加速、抖动、逼近会引发惊吓；人的容忍度由其情绪状态（效价 $v$、唤醒度 $a$）决定。情绪不应只是「识别出来给人看」，而应作为**时变的约束收紧信号**进入控制器——且只能收紧、不能放松（fail-safe 单调性）。

三者统一为：**在人旁运行的轮足平台上，把延迟当硬资源、把人的情绪当时变安全/舒适约束，并继承 UB-G1 的对象泛化关节空间控制**。

### 动机（相对 UB-G1 的三条改进线）
1. **继承线 A（对象泛化 → 平台升级）**：$z_o = E_\psi(o)$、对比泛化损失、QP 投影整体保留；可行集从 $\mathcal{C}(s)$ 扩展为模式相关的 $\mathcal{C}(s, \mu)$（$\mu$ 为各腿轮/腿模态），执行器从 12 维扩为 16 维。
2. **继承线 B（G1-R101 的延迟化解决）**：「大模型 + 编码器」移入**异步通道**，主路径换成确定性有界的微型安全策略 $\pi_{\text{micro}}$；宏观结果仅在新鲜度窗口内按置信度采纳——编码慢/错不再阻塞回路，最坏退化为保守执行。
3. **新增线 C（情感计算 → 约束化）**：情绪估计 $(\hat v, \hat a, \sigma_h)$ 只允许**收紧**约束（ZMP 裕度、速度上限、力矩变化率、社交距离），永不放松——估计错误的失败方向是「过度保守」而非「惊吓/碰撞」。

## 1. 严谨形式化定义

### 定义 1（情绪-模式参数化轮足 MDP）
执行器 $a = (\tau_{\text{leg}}, \tau_w) \in \mathbb{R}^{16}$（12 关节力矩 + 4 轮力矩/轮速指令），各腿模态 $\mu_t \in \{W, L\}^4$。状态 $s_t = (q, \dot q, \xi, z_o, z_h)$，其中 $\xi$ 为基座 IMU/轮速状态，$z_o = E_\psi(o)$（继承 G1），$z_h = (\hat v, \hat a, \sigma_h)$ 为情绪上下文。MDP：
$$\mathcal{M}(o, z_h) = (\mathcal{S}, \mathcal{A}, P(\cdot|s,a;o,\mu), R, \gamma)$$
动力学（轮接触 = 滚动约束 + 侧向摩擦；腿接触 = 点接触摩擦锥）：
$$M(q)\ddot q + C(q,\dot q)\dot q + G(q) = S^\top \tau + J_c(q)^\top f_c + J_w(q)^\top \begin{pmatrix} f_w^{\text{roll}} \\ f_w^{\text{lat}} \end{pmatrix}$$
目标：$\max_\theta J(\pi_\theta) = \mathbb{E}\big[\sum_t \gamma^t r_t\big]$，受定义 2–4 的约束。

### 定义 2（延迟可行推断约束）
控制周期 $T_c = 1/f_{\text{ctrl}}$（500 Hz → 2 ms），回路延迟 $\Delta_t = \Delta_{\text{sense}} + \Delta_{\text{infer}}(t) + \Delta_{\text{act}}$。要求**构造性零错过**：
$$\Pr[\Delta_t > \Delta_{\max}] = 0, \qquad \text{新鲜度 } q_t^{\text{macro}} = \mathbb{1}\{t - t_{\text{macro}} \le \tau_{\text{stale}}\}$$
推断质量以「新鲜度加权性能」度量，绝不以错过截止期为代价换取模型容量。

### 定义 3（情绪条件可行集与 fail-safe 单调性）
$$\mathcal{C}(s, \mu, z_h) \subseteq \mathcal{C}(s, \mu), \qquad \kappa: (\hat v, \hat a, \sigma_h) \mapsto (\eta_{\text{ZMP}}, v_{\text{cap}}, \dot\tau_{\text{cap}}, d_{\text{social}})$$
要求 $\kappa$ **单调收紧**：$\hat a \uparrow \wedge \hat v \downarrow \Rightarrow$ 约束只紧不松；$\sigma_h$ 超阈值 → 回退默认轻度保守 $\kappa_0$。可行集元素：
- 力矩盒 $\tau_{\min} \le \tau \le \tau_{\max}$；逆动力学一致性（含轮滚动约束、侧向摩擦锥 / 腿摩擦锥线性化）
- $\text{ZMP} \in \eta_{\text{ZMP}} \cdot \mathcal{P}_{\text{support}}$（收缩支撑多边形）
- 力矩变化率 $\|\tau_t - \tau_{t-1}\|_\infty \le \dot\tau_{\text{cap}}$（平滑 = 不惊吓）
- 与行人距离 $\ge d_{\text{social}}$

### 定义 4（惊吓指数，舒适度度量）
对行人 $i$：
$$\Phi_i = \int_0^T \Big[ w_1 \|\ddot p_i^{\text{react}}\| + w_2 \mathbb{1}\{d_i < d_{\text{social}}\} + w_3\, \text{jerk}_{\text{robot}} \cdot \mathbb{1}\{d_i < d_0\} \Big] dt$$
目标：$\mathbb{E}[\sum_i \Phi_i] \le \bar\Phi$（任务性能约束之下最小化）。

## 2. 算法设计：EA-WL-JSC（Emotion-Aware Anytime Wheel-Legged Joint-Space Control）

### 符号约定
| 符号 | 含义 |
|---|---|
| $\mu_t \in \{W,L\}^4$ | 各腿轮/腿模态（滞环调度） |
| $a = (\tau_{\text{leg}}, \tau_w) \in \mathbb{R}^{16}$ | 关节力矩 + 轮力矩 |
| $z_o = E_\psi(o)$ | 对象隐码（继承 G1，仅异步通道计算） |
| $z_h = (\hat v, \hat a, \sigma_h)$ | 情绪估计：效价、唤醒、不确定度 |
| $\pi_{\text{micro}}, \pi_{\text{macro}}$ | 微型常时策略 / 大型上下文策略（含 $z_o, z_h$） |
| $\kappa(z_h)$ | 情绪 → 约束收紧映射 |
| $\Pi_{\mathcal{C}(s,\mu,z_h)}^{\text{ws}}$ | 热启动的模式-情绪条件 QP 投影 |
| $\tau_{\text{stale}}, K_{\max}$ | 宏观结果新鲜度窗口 / QP 迭代上限 |

### 算法步骤

**步骤 1：双通道 anytime 推断（推理延迟）**
```
每控制拍（500 Hz，主路径确定性有界）：
  1. τ_micro = π_micro(q, q̇, ξ, μ)            # <0.1 ms，固定结构小网络
  2. τ_ctx = 宏观缓存结果（若新鲜 t - t_macro ≤ τ_stale 且 σ_E 合格）
            否则 τ_micro
  3. q_blend = 新鲜度 × 置信度 ∈ [0,1]
     τ_raw = (1 - q_blend)·τ_micro + q_blend·τ_ctx   # 凸组合防跳变
异步通道（~50 Hz，独立流，不占控制拍）：
  o_t → E_ψ(o) → z_o；行人视听特征 → 情绪编码 z_h；
  π_macro(q, q̇, ξ, z_o, z_h, μ) → 带时间戳投递缓存
```
**步骤 2：情绪条件约束收紧（情感计算 → 约束）**
```
κ(z_h)：
  η_ZMP   = η_0 · (1 + β_a·ReLU(â)·ReLU(-v̂) + β_σ·σ_h)   # 负效价高唤醒→裕度↑
  v_cap   = v_max · (1 - α_a·ReLU(â)·ReLU(-v̂))            # 减速
  τ̇_cap   = τ̇_max · (1 - α_j·ReLU(â))                     # 平滑=不惊吓
  d_social = d_0 + d_a·ReLU(â)·ReLU(-v̂)                   # 让出社交空间
σ_h > σ_th → κ = κ_0（默认轻度保守）；κ 只能收紧（fail-safe 单调）
```
**步骤 3：模式调度 + 热启动 QP 投影（轮足 + 继承 G1 投影）**
```
1. 模态调度器（滞环）：坡度/台阶/地形粗糙度 → 各腿 {W, L}，滞环宽 h 防抖动
2. QP：
   τ* = argmin_τ ||τ - τ_raw||²_W + ρ·||τ - τ_{t-1}||²      # 平滑项=舒适
   s.t. 力矩盒；逆动力学一致性（轮：滚动约束 + 侧向摩擦锥；腿：摩擦锥）
        ZMP ∈ η_ZMP·P_support；||τ - τ_{t-1}||_∞ ≤ τ̇_cap
3. 热启动：以上一拍 τ* 为初值；迭代上限 K_max，超限回退上一拍可行解
   经 slew 投影（保证解的拍间连续性）
```

### 复杂度分析
| 组件 | 复杂度 | 说明 |
|---|---|---|
| $\pi_{\text{micro}}$ 前向 | $O(d_s d_{h_0} + d_{h_0} n_a)$ | ≈30 μs，确定性上界 $t_\mu^{\max}$ 可实测标定 |
| 异步宏观通道 | $O(N d_z + d_{h_1}^2)$ | ~50 Hz 独立流，不占控制拍 |
| 情绪估计 | $O(n_p \cdot d_f)$ | $n_p$ 行人数、$d_f$ 特征维；随宏观通道同频 |
| QP 投影 | $O(n_u^3)$，$n_u = 16 + 3n_c \le 28$ | ≈2×10⁴ flops；热启动 + 迭代上限 $K_{\max}$ 使最坏时间确定化 |
| **单拍主路径合计** | $t_\mu^{\max} + t_{\text{QP}}^{\max}$ | ≤0.5 ms（嵌入式），500 Hz 有 ≥4× 裕度 |
| 训练期 | PPO（继承 G1）+ 蒸馏 | π_micro 由 π_macro 行为克隆 + 可行集内一致性损失蒸馏 |

### 正确性论证

**命题 1（截止期构造性保证）**
若 $t_\mu^{\max} + t_{\text{QP}}^{\max} + \Delta_{\text{sense}} + \Delta_{\text{act}} \le \Delta_{\max}$，则 $\Pr[\Delta_t > \Delta_{\max}] = 0$。
证明：主路径不含随机时长组件——π_micro 为固定结构网络（上界实测标定）；QP 设迭代上限 $K_{\max}$，超限走常数时间回退分支（上一拍可行解 + slew 投影）；宏观结果只读缓存（异步投递，非阻塞）。归纳每拍延迟上界即得。

**命题 2（情绪收紧 fail-safe 单调性）**
对任意估计 $(\hat v, \hat a, \sigma_h)$ 及真值 $(v, a)$：执行解 $\tau^* \in \mathcal{C}(s,\mu,\kappa(z_h)) \subseteq \mathcal{C}(s,\mu)$，故力矩/摩擦锥/ZMP/平滑硬约束与情绪估计误差无关地成立；性能损失满足 $|J(\kappa(z_h)) - J(\kappa^*)| \le L_\kappa \|\kappa(z_h) - \kappa^*\|_1$。
证明：可行集嵌套由 $\kappa$ 单调性直接给出（误收紧只会缩小集合，解仍安全）；损失界由奖励对约束参数的 Lipschitz 性质与 Kantorovich–Rubinstein 型论证复合，与 G1 命题 1 同型。

**命题 3（双通道切换稳定性 / ISS）**
设切换权 $q_t \in [0,1]$、slew 约束 $\dot\tau_{\text{cap}}$ 生效，则相邻拍执行力矩差 $\|\tau^*_t - \tau^*_{t-1}\|_\infty \le \dot\tau_{\text{cap}} T_c$；宏-微分歧作为有界扰动 $d_t$（$\|d_t\|_\infty \le \|\pi_{\text{macro}} - \pi_{\text{micro}}\|_{\infty,\mathcal{C}}$），闭环对 $d_t$ 输入-状态稳定。
证明：QP 平滑项 + slew 约束保证切换输出连续；基策略在 $\mathcal{C}$ 内具收缩性（G1 命题 2 的投影收缩性），扰动影响以指数衰减，故闭环状态被 $\beta(\|x_0\|, t) + \gamma(\sup\|d_t\|)$ 界住。

**命题 4（对象泛化继承）**
宏观通道完整保留 G1 的 $E_\psi$（$L_E$-Lipschitz）与策略 Lipschitz 性质，G1 命题 1 的 $\varepsilon_{\text{gen}} = \mathcal{O}(\rho)$ 界在新鲜度加权目标下仍成立；微通道对象无关但始终安全，最坏情形退化为保守搬运而非失效。

### 已知风险
| 编号 | 风险 | 缓解方案 |
|---|---|---|
| R-G201 | 情绪误报/漏报：误报→过度保守任务塌缩；漏报→惊吓行人 | 置信门槛（$\sigma_h$ 大→默认 $\kappa_0$）；单调收紧保证失败方向安全；社交距离与减速双冗余 |
| R-G202 | 异步宏观结果陈旧/跳变导致控制不连续 | 新鲜度窗口 + 置信度凸组合；slew 约束；QP 平滑项 |
| R-G203 | 轮↔腿模态切换瞬态破坏接触一致性 | 滞环调度；模态条件 QP 约束行切换；切换前后热启动传递 |
| R-G204 | QP 迭代上限导致解质量下降 | 热启动减少实际迭代数；回退解经 slew 投影保证安全连续 |
| R-G205 | 行为合成行人的 sim-to-real 偏差 | 真实人群片段数据校准惊吓指数权重；保守参数整定 |

## 3. 本轮最大风险

**一句话**：情绪估计器在真实人群中的高误报/漏报会导致行为调制失真——误报使机器人在密集场景下过度保守、任务性能塌缩，漏报引发惊吓——当前方案最大风险在于 $\kappa(z_h)$ 的收益完全押注于情感识别的可靠性与校准，缓解是置信门槛 + 默认轻度保守 + 单调收紧保证失败方向安全。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-G2-Iter2 产物：EA-WL-JSC（Emotion-Aware Anytime Wheel-Legged Joint-Space Control）

> **灵感循环**：轮足机器人 / 推理延迟 / 情感计算
> **算法名称**：EA-WL-JSC
> **继承自**：UB-G1 GenQuad-JSC（对象隐码 $z_o=E_\psi(o)$、对比泛化损失、QP 安全投影、PPO 训练框架全部保留）
> **核心思想**：在 16 执行器轮足平台上，把「推理延迟」处理为**构造性硬资源**（微型常时策略 + 异步宏观通道 + 新鲜度采纳，$\Pr[\Delta_t>\Delta_{\max}]=0$），把「情感计算」处理为**单调收紧的时变约束**（$\mathcal{C}(s,\mu,z_h)\subseteq\mathcal{C}(s,\mu)$，fail-safe），并继承 G1 的对象泛化关节空间控制。

---

## 0. 继承与改进对照（相对 UB-G1）

| 维度 | UB-G1（GenQuad-JSC） | UB-G2（EA-WL-JSC） |
|---|---|---|
| 平台 | 12 关节四足 | 16 执行器轮足（12 关节 + 4 轮），模态 $\mu\in\{W,L\}^4$ |
| 推断架构 | 大模型 + 编码器在主路径 | **anytime 级联**：π_micro 主路径 + π_macro 异步 + 新鲜度采纳 |
| G1-R101（编码器 OOD） | 域随机化 + 不确定性回退（主路径仍阻塞） | **异步化**：编码慢/错不阻塞回路，最坏退化为 π_micro 保守执行 |
| G1-R102（QP 与任务冲突） | 软约束 + 分层 QP | 热启动 QP + 平滑项（同时降延迟、提升拍间连续性） |
| 安全可行集 | $\mathcal{C}(s)$ | $\mathcal{C}(s,\mu,z_h)$：模式相关 + 情绪条件收紧（新增社交距离/slew） |
| 情感 | 无 | $\kappa(z_h)$ 单调收紧：ZMP 裕度、速度上限、力矩变化率、社交距离 |

---

## 1. 符号定义（算法接口）

| 符号 | 解释 |
|---|---|
| $q, \dot q \in \mathbb{R}^{12}$ | 关节位置、速度；$\xi$：基座 IMU/轮速状态 |
| $\mu_t \in \{W,L\}^4$ | 各腿模态（W=轮，L=腿），滞环调度 |
| $a=(\tau_{\text{leg}},\tau_w)\in\mathbb{R}^{16}$ | 关节力矩 + 轮力矩 |
| $o$；$z_o=E_\psi(o)\in\mathbb{R}^{d_z}$ | 物体参数；对象隐码（继承 G1） |
| $z_h=(\hat v,\hat a,\sigma_h)\in[-1,1]^2\times\mathbb{R}_+$ | 情绪估计：效价、唤醒、不确定度 |
| $\pi_{\text{micro}}, \pi_{\text{macro}}$ | 微型常时策略 / 大型上下文策略 |
| $\kappa(z_h)\to(\eta_{\text{ZMP}},v_{\text{cap}},\dot\tau_{\text{cap}},d_{\text{social}})$ | 情绪→约束收紧映射 |
| $\Pi_{\mathcal{C}(s,\mu,z_h)}^{\text{ws}}$ | 热启动、模式-情绪条件 QP 投影 |
| $\tau_{\text{stale}}$, $K_{\max}$, $q_t\in[0,1]$ | 新鲜度窗口 / QP 迭代上限 / 新鲜度×置信度混合权 |
| $\Delta_{\max}=2\,\text{ms}$ | 控制回路截止期（500 Hz） |

---

## 2. 伪代码

```python
def EA_WL_JSC_control_loop(env, E_psi, pi_macro, pi_micro, emo_net,
                           tau_stale, K_max, f_ctrl=500):
    \"\"\"
    主路径（每拍）：确定性有界；异步通道：编码器+大模型+情绪，独立流。
    \"\"\"
    tau_prev = stand_torque()          # 初始站立力矩
    macro_cache = None                 # (tau, t_stamp, z_o, z_h)
    mu = mode_schedule(env.terrain, hysteresis=0.05)   # 滞环模态调度

    while True:                        # 500 Hz
        q, qd, xi = env.read_state()   # Δ_sense ≤ 0.2 ms

        # ---- 步骤 1：双通道 anytime 推断 ----
        tau_micro = pi_micro(q, qd, xi, mu)              # ≤0.1 ms，确定性
        if macro_cache is not None:
            tau_ctx, t0, z_o, z_h = macro_cache
            fresh = (now() - t0) <= tau_stale and z_h.sigma <= SIGMA_TH
        else:
            fresh, tau_ctx, z_h = False, tau_micro, default_zh()
        q_blend = freshness_confidence(fresh, z_h)       # ∈ [0,1]
        tau_raw = (1 - q_blend) * tau_micro + q_blend * tau_ctx

        # ---- 步骤 2：情绪条件约束收紧（情感计算 → 约束）----
        kappa = emotion_kappa(z_h)     # η_ZMP, v_cap, τ̇_cap, d_social（只紧不松）

        # ---- 步骤 3：热启动 QP 投影（轮足 + 继承 G1）----
        tau_star = qp_project(tau_raw, q, qd, mu, kappa, tau_prev,
                              warm_start=tau_prev, max_iter=K_max)
        if tau_star is None:                              # 迭代超限回退
            tau_star = slew_project(tau_prev, kappa.tau_dot_cap)
        env.actuate(clip(tau_star, TAU_MIN, TAU_MAX))     # Δ_act ≤ 0.1 ms
        tau_prev = tau_star

        # ---- 异步通道（不阻塞主路径，~50 Hz）----
        if async_ready():
            o_t, ped_feats = env.read_context()
            z_o = E_psi(o_t)                              # 继承 G1 编码器
            z_h = emo_net(ped_feats)                      # (v̂, â, σ_h)
            tau_m = pi_macro(q, qd, xi, z_o, z_h, mu)
            macro_cache = (tau_m, now(), z_o, z_h)        # 带时间戳投递


def emotion_kappa(z_h):
    \"\"\"单调收紧映射：负效价×高唤醒→更保守；σ_h 超阈值→默认 κ_0。\"\"\"
    v, a, sig = z_h
    if sig > SIGMA_TH:                    # 不可靠 → 默认轻度保守（fail-safe）
        return KAPPA_DEFAULT
    threat = relu(a) * relu(-v)           # 唤醒高且效价负
    return Kappa(
        eta_zmp   = ETA_0 * (1 + BETA_A * threat + BETA_S * sig),
        v_cap     = V_MAX * (1 - ALPHA_A * threat),
        tau_dot_cap = TAU_DOT_MAX * (1 - ALPHA_J * relu(a)),
        d_social  = D_0 + D_A * threat,
    )


def qp_project(tau_raw, q, qd, mu, kappa, tau_prev, warm_start, max_iter):
    \"\"\"τ* = argmin ||τ-τ_raw||²_W + ρ||τ-τ_{t-1}||²
       s.t. 力矩盒；逆动力学一致性（轮：滚动约束+侧向摩擦锥 / 腿：摩擦锥）
            ZMP ∈ η_ZMP·P_support；||τ-τ_{t-1}||_∞ ≤ τ̇_cap\"\"\"
    H = contact_rows(mu)                  # 模态条件约束行（轮/腿不同）
    sol = solve_qp(obj=smooth_obj(tau_raw, tau_prev),
                   cons=dyn_cons(q, qd, H) + zmp_cons(kappa.eta_zmp)
                        + slew_cons(tau_prev, kappa.tau_dot_cap),
                   warm_start=warm_start, max_iter=max_iter)
    return sol


def learn(env, E_psi, pi_macro, pi_micro, p_train, emo_sampler):
    \"\"\"训练：G1 三件套保留 + 新增两项。
    1) PPO 优化 π_macro（继承 G1），奖励加入惊吓指数惩罚：
       r = r_task - λ_stab·1{τ_raw ∉ C(s,μ,z_h)} - λ_Φ·Φ(z_h) - λ_energy·||τ||²
    2) 情绪条件课程：z_h 先固定 κ_0，再从 emo_sampler 采样，策略学会在
       收紧可行集内完成任务的平滑降级（而非停摆）。
    3) π_micro 蒸馏：行为克隆 π_macro + 可行集内一致性损失
       L_distill = ||π_micro(s) - sg(π_macro(s))||²，s 采样自收紧可行集。
    4) E_ψ 对比泛化损失 L_con 与域随机化：与 G1 完全一致。\"\"\"
    ...
```

---

## 3. 复杂度与延迟预算

| 组件 | 复杂度 | 预算（Jetson 级实测目标） |
|---|---|---|
| $\pi_{\text{micro}}$ | $O(d_s d_{h_0} + d_{h_0} n_a)$ | ≤ 0.10 ms（确定性上界） |
| QP（热启动 + $K_{\max}$） | $O(n_u^3)$，$n_u \le 28$ | ≤ 0.35 ms 最坏 |
| 感知 + 执行 | — | ≤ 0.30 ms |
| **主路径合计** | — | **≤ 0.75 ms** → 500 Hz 裕度 ≥ 2.6×，$\Pr[\Delta_t>\Delta_{\max}]=0$（构造性） |
| 异步宏观（~50 Hz） | $O(N d_z + d_{h_1}^2)$ | 15–20 ms，独立流不占控制拍 |

---

## 4. 形式化证明（摘要）

- **命题 1（截止期构造性保证）**：主路径无随机时长组件（微策略上界 + QP 迭代上限回退 + 宏观只读缓存），延迟上界逐拍归纳即得 $\Pr[\Delta_t > \Delta_{\max}] = 0$。
- **命题 2（情绪收紧 fail-safe 单调性）**：$\kappa$ 单调 $\Rightarrow$ $\mathcal{C}(s,\mu,\kappa(z_h)) \subseteq \mathcal{C}(s,\mu)$，安全硬约束与估计误差无关成立；性能损失 $\le L_\kappa\|\kappa(z_h)-\kappa^*\|_1$（Lipschitz 复合，与 G1 命题 1 同型）。
- **命题 3（双通道切换 ISS）**：slew 约束 + QP 平滑项 $\Rightarrow$ $\|\tau^*_t-\tau^*_{t-1}\|_\infty \le \dot\tau_{\text{cap}}T_c$；宏-微分歧为有界扰动，基策略收缩性（G1 命题 2）下闭环 ISS。
- **命题 4（对象泛化继承）**：G1 的 $\varepsilon_{\text{gen}}=\mathcal{O}(\rho)$ 界在新鲜度加权目标下保持；微通道最坏退化为保守搬运。

---

## 5. 实验设计

### 5.1 基准：WheL-EmoBench
- **平台**：B2-W / Swiss-Mile 型轮足四机器人（16 执行器），Isaac Gym + 硬件
- **场景**：
  - S1 拥挤走廊轮式巡航（行人 0–6 名，速度 2–4 m/s）
  - S2 台阶/坡道轮↔腿模态切换（切换 ≥ 20 次/回合）
  - S3 未知物体搬运与递送（继承 G1 对象泛化：训练 m∈[1,5] kg，测试 m∈[5,12] kg + 新几何）
  - S4 混合：携箱穿行「情绪敏感人群」（行人行为由 (v,a) 参数化生成器驱动 + 真实人群片段校准）
- **情绪信号源**：(a) 合成行人行为生成器（速度、步态抖动、避让倾向 = f(v,a)）；(b) 真实片段（韵律/骨架代理特征）消融

### 5.2 基线与消融
| 方法 | 说明 |
|---|---|
| UB-G1 移植（腿式 + 主路径大模型） | 上轮基线 |
| 阻塞式大模型推断（无 anytime） | 每拍等 π_macro，测延迟/失稳 |
| 无情绪调制（固定 κ_0） | 验证 $\kappa(z_h)$ 收益 |
| 无热启动 QP | 验证 $K_{\max}$/延迟收益 |
| 端到端 RL（无 QP 投影） | 安全违例对照 |

### 5.3 预期结果（ablation 预测）

| 方法 | 未见物体成功率 | 截止期错过率 | 惊吓指数 $\bar\Phi$ | 模态切换失败 | p99 回路延迟 |
|---|---|---|---|---|---|
| UB-G1 移植 | 80% | 6.5% | 0.9 | 22%（无轮） | 4.8 ms |
| 阻塞大模型 | 83% | 8.1% | 1.1 | 19% | 6.2 ms |
| EA-WL-JSC 无情绪 | 84% | **0%** | 0.7 | 4% | 0.7 ms |
| **EA-WL-JSC (full)** | **86%** | **0%** | **0.3** | **3%** | **0.7 ms** |
| 端到端 RL（无 QP） | 74% | 0% | 0.8 | 9% | 0.6 ms |

### 5.4 关键指标与超参
- 截止期错过率 = 0（构造性）；p99 回路延迟 < 0.8 ms
- 惊吓指数较无情绪基线下降 ≥ 50%，任务成功率下降 ≤ 2 个百分点（收紧代价）
- $\tau_{\text{stale}}$：20–40 ms；$\beta_a, \alpha_a \in [0.3, 0.8]$；$K_{\max}$：3–5；滞环宽 $h$：0.03–0.08
- 消融 $\sigma_h$ 门槛：关闭置信门 → 高噪声人群下成功率预期下降 > 10%（验证 R-G201 缓解必要性）

---

## 6. 风险表

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-G201 | 情绪误报/漏报（误报→过度保守；漏报→惊吓） | $\sigma_h$ 置信门槛；单调收紧（失败方向安全）；减速+社交距离双冗余 | 默认轻度保守 $\kappa_0$ |
| R-G202 | 异步宏观结果陈旧/跳变 | 新鲜度窗口 + 置信度凸组合；slew 约束；QP 平滑项 | 常驻 π_micro |
| R-G203 | 轮↔腿切换瞬态接触不一致 | 滞环调度；模态条件约束行；切换前后热启动 | 减速切换、低步频腿模态 |
| R-G204 | QP 迭代上限损失解质量 | 热启动压低实际迭代；回退解 slew 投影 | 上一拍可行解 |
| R-G205 | 行人行为 sim-to-real 偏差 | 真实片段校准惊吓指数权重；保守整定 | 增大 $d_{\text{social}}$、降速 |
| R-G101（继承） | 对象编码器 OOD | 异步化使其不阻塞；不确定性门槛过滤陈旧 $z_o$ | π_micro 保守搬运 |

---

## 7. 本轮最大风险

最大风险：**情绪估计器的高误报/漏报导致行为调制失真**——误报使机器人在密集场景下过度保守、任务性能塌缩，漏报引发惊吓；方案收益押注在情感识别的可靠性与校准上。缓解：$\sigma_h$ 置信门槛 + 默认轻度保守 + $\kappa$ 单调收紧保证失败方向安全（最坏是「慢」，不是「撞」）。
<!-- ARTIFACT:END -->