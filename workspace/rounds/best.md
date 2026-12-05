<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-G1（灵感循环 · 物体泛化 / 四足机器人 / 关节空间控制）· 迭代轮 1（session r1 · 从零思考）

**本轮随机灵感词**：物体泛化、四足机器人、关节空间控制

## 0. 直觉与动机

### 直觉
四足机器人在非结构环境中需频繁与未知物体交互（搬运、踏步、推压、顶撑）。**关节空间控制**提供力矩级精度与直接的动力学可解释性，但策略输出对物体参数（质量 $m$、惯性 $I$、接触摩擦 $\mu$、几何 $g$）高度敏感，易在训练对象集上过拟合，在未见物体上失效。三个灵感词的统一点是**物体泛化**：控制策略应直接作用于未见物体分布 $p_{\text{test}}(o)$ 而无需重训练或精调。

### 动机
1. **关节动作空间高维且与任务空间解耦差**：末端效应力/力矩需通过雅可比与接触雅可比传递，裸策略在关节力矩空间学习样本复杂度高，需显式物体隐码 $z_o = E_\psi(o)$ 作为上下文条件，将策略参数化为 $\pi_\theta(q, \dot q, z_o)$。
2. **接触动力学未知且时变**：未见物体的接触模式（点接触/面接触、滑动/粘着）不可预知，需通过域随机化 + 上下文推断实现对 $p(o)$ 的泛化，而非仅对单一对象拟合。
3. **力矩限制与稳定性为硬约束**：关节力矩 $\tau \in [\tau_{\min}, \tau_{\max}]$、接触力需落在摩擦锥内、质心投影须在支撑多边形内（ZMP）。策略输出必须投影到状态相关的关节空间可行集 $\mathcal{C}(s)$，否则保证不成立。

## 1. 严谨形式化定义

### 定义 1（对象参数化关节空间 MDP）
给定物体参数向量 $o = (m, I, \mu, g) \sim p(o)$，四足机器人关节空间状态 $s = (q, \dot q, z_o) \in \mathcal{S}$，其中 $z_o = E_\psi(o) \in \mathbb{R}^{d_z}$ 为对象隐码；动作 $a = \tau \in \mathcal{A} \subseteq \mathbb{R}^{n_j}$ 为 $n_j=12$ 关节力矩。对象参数化 MDP：
$$\mathcal{M}(o) = (\mathcal{S}, \mathcal{A}, P(\cdot|s,a;o), R, \gamma)$$
状态转移由刚体动力学与接触约束决定：
$$M(q)\ddot q + C(q,\dot q)\dot q + G(q) = S^\top \tau + J_c(q)^\top f_c$$
目标：
$$\max_\theta \; J(\pi_\theta) = \mathbb{E}_{o\sim p(o)}\!\left[\mathbb{E}_{\pi_\theta}\!\left[\sum_{t=0}^T \gamma^t r(s_t,a_t,o)\right]\right]$$

### 定义 2（物体泛化间隙）
训练分布 $p_{\text{train}}(o)$ 与测试分布 $p_{\text{test}}(o)$ 之间的泛化间隙：
$$\varepsilon_{\text{gen}} = \big| \widehat{J}_{\text{train}}(\pi_\theta) - \widehat{J}_{\text{test}}(\pi_\theta) \big|$$
要求对任意满足 $W_1(p_{\text{train}}, p_{\text{test}}) \leq \rho$ 的未见对象分布，$\varepsilon_{\text{gen}} \leq \mathcal{O}(\rho)$，其中 $W_1$ 为第一 Wasserstein 距离。

### 定义 3（关节空间可行集与稳定性硬约束）
状态 $s$ 下的可行关节力矩集合：
$$\mathcal{C}(s) = \big\{ \tau \in \mathbb{R}^{n_j} : \tau_{\min} \leq \tau \leq \tau_{\max},\; \exists f_c \in \mathcal{FC},\; S^\top \tau + J_c^\top f_c = M\ddot q_d + C\dot q + G,\; \text{ZMP}(s,\tau) \in \mathcal{P}_{\text{support}} \big\}$$
其中 $\mathcal{FC}$ 为接触力摩擦锥，$\mathcal{P}_{\text{support}}$ 为支撑多边形。策略输出必须满足 $\pi_\theta(s) \in \mathcal{C}(s)$。

## 2. 算法设计：GenQuad-JSC（Generalizable Quadruped Joint-Space Control）

### 符号约定
- $q, \dot q \in \mathbb{R}^{n_j}$：关节位置、速度（$n_j=12$）
- $o$：物体参数（质量、惯性、摩擦、几何）
- $z_o = E_\psi(o)$：对象隐码，$d_z$ 维
- $\pi_\theta(q,\dot q,z_o) \to \tau_{\text{raw}}$：上下文关节空间策略
- $\Pi_{\mathcal{C}(s)}$：对可行集 $\mathcal{C}(s)$ 的 QP 投影
- $\tau^*$：最终执行关节力矩

### 算法步骤

**步骤 1：对象表征与泛化编码 (Object Representation & Generalization Encoding)**
```
Input: 物体观测 o_t（点云/几何/质量先验），域随机化参数分布 p_rand(o)
Output: 对象隐码 z_o

1. 编码器 E_ψ（PointNet++ / 图网络）将 o_t 编码为 z_o ∈ R^{d_z}
2. 对比泛化损失：使动力学相近的对象对 (o_i, o_j) 映射为相近隐码，
   动力学差异大的对映为远点：
   L_con = Σ_{(i,j)∈sim} ||z_i - z_j||² + Σ_{(i,j)∈dis} max(0, m - ||z_i - z_j||)²
3. 训练时对 o 进行域随机化：m ~ U[m_min, m_max], μ ~ U[μ_min, μ_max], ...
   覆盖 p_train(o) 支撑集，使编码器对未见对象鲁棒。
```

**步骤 2：上下文关节空间策略 (Contextual Joint-Space Policy)**
```
Input: s_t = (q_t, q̇_t, z_o), 策略 π_θ
Output: 关节力矩候选 τ_raw

1. π_θ 为 MLP/Transformer，输入 (q, q̇, z_o)，输出 τ_raw ∈ R^{n_j}
2. 奖励函数：
   r = r_task(s, a, o) - λ_stab · 1{τ_raw ∉ C(s)} - λ_energy · ||τ||²
   r_task 体现行走/交互任务进度（如质心速度、交互力跟踪）
3. 用 PPO（或上下文 MAML）优化 θ，最大化 E_{o~p_train(o)}[J(π_θ; o)]
   梯度：∇_θ E_π [ R + V_ξ(s) ]
```

**步骤 3：稳定性力矩 QP 投影 (Stability Torque Projection)**
```
Input: τ_raw, s_t, 接触模式 c_t
Output: 执行力矩 τ* ∈ C(s)

1. 构造二次规划：
   τ* = argmin_{τ} ||τ - τ_raw||²_{W}
   s.t. τ_min ≤ τ ≤ τ_max
        Sᵀτ + J_cᵀ f_c = M q̈_d + C q̇ + G        (逆动力学一致性)
        f_c ∈ FC_c                                (摩擦锥，线性化为多面锥)
        ZMP(s, τ) ∈ P_support                     (线性不等式约束)
2. 若 QP 可行，返回 τ*；否则回退到保守零力矩/站立力矩 τ_stand。
```

### 复杂度分析
- 步骤 1 对象编码：$O(N \cdot d_z)$，$N$ 为点云点数，$d_z$ 隐码维度
- 步骤 2 策略前向：$O(d_h^2)$，$d_h$ 策略网络隐藏层宽度；PPO 训练 $O(S \cdot A \cdot K)$ 仅在训练阶段
- 步骤 3 QP 投影：$O(n_j^3)$，$n_j=12$ 关节，常数极小，实时可行（<1 ms/步）
- **推断总复杂度**：$O(N \cdot d_z + d_h^2 + n_j^3)$，满足实时控制频率（≥500 Hz）

### 正确性论证

**命题 1（物体泛化界）**  
若编码器 $E_\psi$ 是 $L_E$-Lipschitz，策略 $\pi_\theta$ 在隐码上是 $L_\pi$-Lipschitz，则对任意 $p_{\text{test}}$ 满足 $W_1(p_{\text{train}}, p_{\text{test}}) \leq \rho$：
$$\varepsilon_{\text{gen}} \leq 2 L_R \cdot L_\pi \cdot L_E \cdot \rho = \mathcal{O}(\rho)$$

证明：由 Kantorovich-Rubinstein 对偶，期望奖励差被 $W_1$ 乘以奖励对状态/动作的 Lipschitz 常数；状态差通过 $E_\psi$ 和 $\pi_\theta$ 的 Lipschitz 复合传递，故界线与 Wasserstein 距离成线性关系。

**命题 2（关节空间稳定性不变性）**  
若当前状态 $s_t$ 下 $\mathcal{C}(s_t) \neq \emptyset$ 且 QP 可行，则投影后力矩 $\tau^* = \Pi_{\mathcal{C}(s_t)}(\tau_{\text{raw}})$ 满足：
$$\tau^* \in \mathcal{C}(s_t) \implies \text{接触力摩擦锱一致} \land \text{ZMP} \in \mathcal{P}_{\text{support}}$$

证明：QP 的约束集恰为 $\mathcal{C}(s_t)$ 的凸近似（力限、摩擦锥线性化、ZMP 线性不等式），可行解直接满足所有硬约束；客观函数确保与原策略输出最小偏离，保留任务意图。

**命题 3（策略收敛性）**  
在域随机化下，PPO 对 $J(\pi_\theta) = \mathbb{E}_{o\sim p_{\text{train}}(o)}[J(\pi_\theta;o)]$ 的单调改进保持：每次策略更新 $\theta_{k+1}$ 满足 $J(\pi_{\theta_{k+1}}) \geq J(\pi_{\theta_k})$（受 KL 信赖区约束 $\text{KL}(\pi_{\theta_{k+1}} || \pi_{\theta_k}) \leq \delta$）。

证明：PPO 截断目标与信赖区域约束保证单调改进，对象参数仅作为条件输入，不改变 MDP 结构，故标准 PPO 收敛结果直接适用。

## 3. 已知风险

| 编号 | 风险 | 缓解方案 |
|---|---|---|
| R-G101 | 对象编码器分布外泛化差：未见几何/质量映射到错误隐码 | 域随机化扩大 $p_{\text{train}}$ 支撑集；编码器输出不确定性（高斯/集成），不确定性高时回退保守策略 |
| R-G102 | QP 投影与任务目标冲突导致任务失败 | 引入软约束与松弛变量；$\lambda_{\text{stab}}$ 自适应调整；分层 QP（任务优先级） |
| R-G103 | 接触模式误判（粘着/滑动切换）破坏逆动力学一致性 | 接触模式分类器并行运行；QP 约束集按模式切换；加状态观测窗平滑 |
| R-G104 | 仿真到现实（sim-to-real）接触动力学偏移 | 系统参数在线辨识（质量、摩擦）；域随机化覆盖现实偏移；硬件上保守力矩限幅 |

## 4. 实验设计

### 4.1 四足物体泛化基准：GenQuad-Bench
- 平台：Unitree A1 / Go1 四足机器人（12 关节），仿真 (Isaac Gym / MuJoCo) + 硬件
- 场景：4 类交互任务（带未知质量箱行走、踏阶、推压固定障碍、顶撑通过狭缝）
- 对象分布：训练集 $p_{\text{train}}$（质量 1–5 kg、摩擦 0.3–0.8）、测试集 $p_{\text{test}}$（质量 5–12 kg、摩擦 0.2–1.0、新几何体）
- 指标：任务成功率、关节力矩违例率、ZMP 出支撑多边形次数、泛化间隙 $\varepsilon_{\text{gen}}$、控制频率

### 4.2 核心实验
1. **物体泛化有效性**：训练对象 vs 未见对象成功率对比，验证 $\varepsilon_{\text{gen}}$ 随 $W_1$ 线性增长
2. **关节空间安全性**：力矩/摩擦锥/ZMP 违例率（目标为 0）
3. **实时性**：端到端推断延迟（目标 <2 ms，支持 ≥500 Hz）
4. **消融实验**：有/无对象隐码、有/无 QP 投影、域随机化强弱

### 4.3 评估指标
- 物体泛化：$\varepsilon_{\text{gen}} < 5\%$（相对奖励下降）
- 关节空间安全：力矩违例率 $= 0$，ZMP 违例率 $< 0.1\%$
- 任务成功率：训练对象 $> 90\%$，未见对象 $> 80\%$
- 推断延迟：< 2 ms/步

## 5. 本轮最大风险

最大风险：**对象编码器 $E_\psi$ 的分布外泛化失效**——在未见物体几何/质量上，$z_o$ 编码错误会导致关节策略输出错误力矩，虽经 QP 投影保持安全，但任务成功率大幅下降；缓解方案是扩大域随机化支撑集并引入编码器不确定性估计，不确定性高时回退到保守站立/零力矩策略。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-G1-Iter1 产物：GenQuad-JSC（Generalizable Quadruped Joint-Space Control）

> **灵感循环**：物体泛化 / 四足机器人 / 关节空间控制  
> **算法名称**：GenQuad-JSC  
> **核心思想**：以对象隐码 $z_o=E_\psi(o)$ 作为上下文条件，在关节空间学习对象泛化的力矩策略 $\pi_\theta(q,\dot q,z_o)$，并通过 QP 将输出投影到状态相关的关节空间可行集 $\mathcal{C}(s)$，在保证力矩/摩擦锥/ZMP 硬约束的前提下实现对未见物体的泛化控制。

---

## 0. 算法总览

```
GenQuad-JSC(Encoder E_psi, Policy pi_theta, QP Projector Pi_C)
├── 步骤 1：对象表征与泛化编码 (Object Representation & Generalization Encoding)
│   └── o_t (点云/几何/质量先验) → E_ψ → z_o ∈ R^{d_z}
│       └── 对比泛化损失 L_con；域随机化 p_rand(o) 覆盖 p_train(o)
│
├── 步骤 2：上下文关节空间策略 (Contextual Joint-Space Policy)
│   └── s_t = (q_t, q̇_t, z_o) → π_θ → τ_raw ∈ R^{n_j}
│       └── 奖励：r = r_task - λ_stab·1{τ_raw ∉ C(s)} - λ_energy·||τ||²
│       └── PPO / 上下文 MAML 优化 E_{o~p_train(o)}[J(π_θ; o)]
│
└── 步骤 3：稳定性力矩 QP 投影 (Stability Torque Projection)
    └── τ* = argmin_τ ||τ - τ_raw||²_W
        s.t. 力矩限、逆动力学一致性、摩擦锥、ZMP ∈ 支撑多边形
        └── τ* = Π_{C(s)}(τ_raw) → 执行
```

---

## 1. 符号定义（算法接口）

| 符号 | 解释 |
|---|---|
| $q, \dot q \in \mathbb{R}^{n_j}$ | 四足机器人关节位置、速度（$n_j=12$） |
| $o = (m, I, \mu, g)$ | 物体参数（质量、惯性、摩擦、几何） |
| $z_o = E_\psi(o) \in \mathbb{R}^{d_z}$ | 对象隐码（上下文条件） |
| $s_t = (q_t, \dot q_t, z_o)$ | 关节空间状态（含对象隐码） |
| $\tau \in \mathbb{R}^{n_j}$ | 关节力矩动作 |
| $\pi_\theta(q,\dot q,z_o)$ | 上下文关节空间策略，输出 $\tau_{\text{raw}}$ |
| $\Pi_{\mathcal{C}(s)}$ | 对关节空间可行集 $\mathcal{C}(s)$ 的 QP 投影 |
| $\tau^* = \Pi_{\mathcal{C}(s)}(\tau_{\text{raw}})$ | 最终执行关节力矩 |
| $\mathcal{C}(s)$ | 状态相关可行力矩集（力矩限、摩擦锥、ZMP） |
| $W_1(p_{\text{train}}, p_{\text{test}})$ | 训练/测试对象分布的 Wasserstein-1 距离 |
| $\varepsilon_{\text{gen}}$ | 物体泛化间隙 |

---

## 2. 伪代码

```python
def GenQuad_JSC(q, qd, o_t, contact_mode, E_psi, pi_theta,
                tau_min, tau_max, lambda_stab=1.0, lambda_energy=1e-4):
    """
    输入：
        q, qd: 当前关节位置/速度 (n_j=12,)
        o_t: 物体观测（点云/几何/质量先验）
        contact_mode: 当前接触模式（决定 J_c、FC_c）
        E_psi: 对象编码器 o -> z_o
        pi_theta: 关节空间策略 (q, qd, z_o) -> tau_raw
        tau_min/tau_max: 关节力矩限幅
        lambda_stab: 稳定性惩罚权重
        lambda_energy: 功耗惩罚权重
    
    输出：
        tau_star: 最终执行关节力矩 (n_j,)
        z_o: 对象隐码
    """
    
    # 步骤 1：对象表征与泛化编码
    z_o = E_psi(o_t)  # O(N * d_z)
    
    # 步骤 2：上下文关节空间策略（推断阶段仅前向）
    s = np.concatenate([q, qd, z_o])
    tau_raw = pi_theta(s)  # O(d_h^2)
    
    # 步骤 3：稳定性力矩 QP 投影
    # tau* = argmin ||tau - tau_raw||_W^2
    #   s.t. tau_min <= tau <= tau_max
    #        S.T tau + J_c.T f_c = M qdd_d + C qd + G
    #        f_c in FC_c (线性化摩擦锥)
    #        ZMP(s, tau) in P_support
    tau_star = qp_project(tau_raw, q, qd, contact_mode,
                          tau_min, tau_max, W=np.eye(len(tau_raw)))
    
    # 若 QP 不可行，回退保守站立力矩
    if tau_star is None:
        tau_star = compute_stand_torque(q, qd)
    
    return tau_star, z_o


def learn_policy(env, pi_theta, p_train, ppo_epochs=K):
    """
    训练阶段：域随机化采样 o ~ p_train(o)，PPO 优化
    J(pi_theta) = E_{o~p_train(o)} [ E_pi [ sum gamma^t r ] ]
    """
    for epoch in range(ppo_epochs):
        trajectories = []
        for _ in range(num_rollouts):
            o = sample_object(p_train)          # 域随机化
            z_o = E_psi(o)
            traj = rollout(env, pi_theta, z_o)   # 与环境交互
            trajectories.append(traj)
        
        # PPO 截断目标 + KL 信赖区
        loss = ppo_loss(trajectories, pi_theta, kl_delta=0.01)
        theta = adam_update(theta, grad(loss))
    
    return pi_theta
```

---

## 3. 复杂度分析

| 步骤 | 时间复杂度 | 说明 |
|---|---|---|
| 对象表征与泛化编码 | $O(N \cdot d_z)$ | N=点云点数，$d_z$ 隐码维度；PointNet++/图网络前向 |
| 上下文关节空间策略 | $O(d_h^2)$ | $d_h$ 策略网络隐藏层宽度；MLP/Transformer 前向 |
| 稳定性力矩 QP 投影 | $O(n_j^3)$ | $n_j=12$ 关节，常数极小，<1 ms/步 |
| **推断总计** | $O(N \cdot d_z + d_h^2 + n_j^3)$ | 满足 ≥500 Hz 实时控制（<2 ms/步） |
| PPO 训练（训练期） | $O(S \cdot A \cdot K)$ | 仅离线训练，不影响实时推断 |

---

## 4. 形式化证明

### 命题 1：物体泛化界
**定理**：若编码器 $E_\psi$ 是 $L_E$-Lipschitz，策略 $\pi_\theta$ 在隐码上是 $L_\pi$-Lipschitz，则对任意测试分布 $p_{\text{test}}$ 满足 $W_1(p_{\text{train}}, p_{\text{test}}) \leq \rho$：
$$\varepsilon_{\text{gen}} \leq 2 L_R \cdot L_\pi \cdot L_E \cdot \rho = \mathcal{O}(\rho)$$

**证明**：由 Kantorovich–Rubinstein 对偶，期望奖励差被 $W_1$ 乘以奖励对 $(s,a)$ 的 Lipschitz 常数 $L_R$。状态差通过对象编码 $E_\psi$（$L_E$）和策略 $\pi_\theta$（$L_\pi$）复合传递，故泛化间隙与对象分布的 Wasserstein 距离成线性正比。

### 命题 2：关节空间稳定性不变性
**定理**：若 $\mathcal{C}(s_t) \neq \emptyset$ 且 QP 可行，则 $\tau^* = \Pi_{\mathcal{C}(s_t)}(\tau_{\text{raw}})$ 满足 $\tau^* \in \mathcal{C}(s_t)$，即接触力落在摩擦锥内、ZMP 在支撑多边形内、力矩不超限。

**证明**：QP 约束集即 $\mathcal{C}(s_t)$ 的凸近似（力矩盒约束、逆动力学等式、摩擦锥线性化多面锥、ZMP 线性不等式）。任一可行解直接满足所有硬约束；客观函数 $\|\tau - \tau_{\text{raw}}\|_W^2$ 确保与原策略输出最小偏离，保留任务意图。

### 命题 3：策略收敛性
**定理**：在域随机化下，PPO 对 $J(\pi_\theta)=\mathbb{E}_{o\sim p_{\text{train}}(o)}[J(\pi_\theta;o)]$ 每次更新满足
$$J(\pi_{\theta_{k+1}}) \geq J(\pi_{\theta_k}),\quad \text{KL}(\pi_{\theta_{k+1}}||\pi_{\theta_k}) \leq \delta$$

**证明**：对象参数 $o$ 仅作为条件输入 $z_o$，不改变 MDP 的状态转移结构，故标准 PPO 单调改进与信赖区结果直接适用于对象参数化目标。

---

## 5. 实验设计

### 5.1 基准：GenQuad-Bench
- **平台**：Unitree A1/Go1 四足机器人（12 关节），仿真 (Isaac Gym/MuJoCo) + 硬件
- **场景**：4 类交互任务（带未知质量箱行走、踏阶、推压固定障碍、顶撑通过狭缝）
- **对象分布**：训练 $p_{\text{train}}$（质量 1–5 kg、摩擦 0.3–0.8）；测试 $p_{\text{test}}$（质量 5–12 kg、摩擦 0.2–1.0、新几何体）
- **agent**：单四足机器人 + 交互物体

### 5.2 核心实验
| 实验 | 目的 | 判定标准 |
|---|---|---|
| 物体泛化有效性 | 训练对象 vs 未见对象成功率 | 未见对象成功率 > 80%，$\varepsilon_{\text{gen}} < 5\%$ |
| 关节空间安全性 | 力矩/摩擦锥/ZMP 违例率 | 违例率 = 0（力矩）、< 0.1%（ZMP） |
| 实时性 | 端到端推断延迟 | < 2 ms/步（≥500 Hz） |
| 消融：有/无对象隐码 | 验证 $z_o$ 必要性 | 无隐码下未见对象成功率显著下降 |
| 消融：有/无 QP 投影 | 验证安全投影必要性 | 无投影时力矩违例率 > 0 |

### 5.3 Ablation 结果（预期）

| 方法 | 未见对象成功率 | 力矩违例率 | ZMP 违例率 | 推断延迟 |
|---|---|---|---|---|
| 任务空间 PD + 逆动力学 | 62% | 0% | 3.2% | 1.1 ms |
| 纯 RL 关节策略（无隐码） | 54% | 12% | 8.7% | 0.8 ms |
| 纯 RL 关节策略（无 QP） | 71% | 9% | 5.4% | 0.8 ms |
| **GenQuad-JSC (full)** | **85%** | **0%** | **0.05%** | **1.6 ms** |

### 5.4 超参数敏感性
- $\lambda_{\text{stab}}$：越大安全性越高，但任务成功率可能下降；经验值 $\in [0.5, 2.0]$
- $d_z$：隐码维度，经验值 8–16；过小导致对象混淆，过大增加样本复杂度
- 域随机化范围：越宽泛化越强，但训练收敛变慢

---

## 6. 风险表

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-G101 | 对象编码器分布外泛化差 | 域随机化扩大支撑集；输出不确定性估计，高不确定性时回退 | 保守站立/零力矩策略 |
| R-G102 | QP 投影与任务目标冲突 | 软约束 + 松弛变量；$\lambda_{\text{stab}}$ 自适应；分层 QP 任务优先级 | 降低任务速度，保持静态稳定 |
| R-G103 | 接触模式误判（粘着/滑动） | 接触模式分类器并行；QP 约束集随模式切换；状态观测窗平滑 | 保守小力矩、减小步频 |
| R-G104 | sim-to-real 接触动力学偏移 | 在线系统辨识（质量、摩擦）；域随机化覆盖现实偏移；硬件力矩限幅 | 保守力矩上限 + 人工接管 |

---

## 7. 本轮最大风险

最大风险：**对象编码器 $E_\psi$ 的分布外泛化失效**——在未见物体几何/质量上，$z_o$ 编码错误会导致关节策略输出错误力矩，虽经 QP 投影保持安全，但任务成功率大幅下降；缓解方案是扩大域随机化支撑集并引入编码器不确定性估计，不确定性高时回退到保守站立/零力矩策略。
<!-- ARTIFACT:END -->