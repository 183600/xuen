# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 本轮（灵感词：抗干扰 / 事件相机 / 数据配比）

> 检索日期：2026-12-21。本轮基于前人 OGRL（检测→重构→控制）与 OSCAR（团队协同、重构代价、安全护盾、CTDE）积累，首次引入 EORL（Event-driven Robust Object-Guided Reconfigurable Locomotion）：将帧相机升级为“事件相机 + 帧相机”双模异步感知，用事件流的 µs 级时延与无运动模糊特性解决高速 locomotion 下的抗干扰问题，并引入可学习的“数据配比”门控 $\alpha_t$ 自适应平衡事件特征与帧特征的贡献，在保留 OSCAR 的重构代价、团队协同与安全护盾框架的同时，把感知主轴从“固定帧率帧图像”迁移到“异步事件流与帧图像的自适应融合”。

**本轮直觉与动机**：
- **事件相机**：每个像素独立异步输出亮度变化事件 $(x,y,t,p)$，$p\in\{-1,+1\}$，µs 级时延，无全局快门运动模糊，高动态范围，天然适合轮足机器人高速移动、快照明变化场景；但事件稀疏、无绝对亮度、易产生噪声事件，在低纹理/静止场景下特征退化。
- **抗干扰**：帧相机在快速运动、强光/暗对比、遮挡、传感器噪声下易失效；事件流对运动模糊与光照突变更鲁棒，但不能单独依赖。需要“事件+帧”互补，事件负责高频时序/边缘，帧负责低频纹理/语义。
- **数据配比**：事件流与帧数据的信息量与可靠性随场景动态变化（运动快/光照剧变→事件更可靠；光照稳定且需细纹理→帧更可靠），固定拼接或固定权重次优，需学习自适应配比 $\alpha_t\in[0,1]$。

**本轮核心判断**：
- **双模异步感知**：保留 OGRL/OSCAR 的检测→重构→控制闭环，将检测器 $h_\omega$ 扩展为双流检测器 $(g_\xi, h_\phi)$，分别编码事件体素网格与帧图像，输出 $\phi^{evt}_t,\phi^{frm}_t$。
- **自适应数据配比门控**：可学习模态可靠性网络输出 $\alpha_t=\sigma(\text{MLP}([\psi^{evt}_t;\psi^{frm}_t]))$，融合特征 $\phi_t=\alpha_t\phi^{evt}_t+(1-\alpha_t)\phi^{frm}_t$，使抗干扰感知随场景自适应。
- **抗干扰正则**：引入事件-帧一致性损失与对抗干扰训练，使融合表征在帧失效时仍能由事件托底，在事件退化时回退到帧。
- **端到端联合训练**：与 OSCAR 同构，检测器/门控/机构策略/控制器/安全护盾联合优化，检测器通过成功轨迹弱监督微调，优先保留“对选模式有用”的语义。

**形式化框架**：
1. 机构模式空间 $\mathcal M=\{m_1,\dots,m_K\}$，$m_t\in\mathcal M$
2. 状态 $s_t=(o_t,E_t,p_t,m_t)$，$o_t$ 帧图像，$E_t=\{(x_i,y_i,t_i,p_i)\}_{i=1}^{N_t}$ 事件流，$p_t$ 本体感受
3. 事件编码 $g_\xi:E_t\to\phi^{evt}_t\in\mathbb R^{d_{evt}}$（体素网格/时间表面→编码器）
4. 帧编码 $h_\phi:o_t\to\phi^{frm}_t\in\mathbb R^{d_{frm}}$（RoIPool 检测特征）
5. 模态可靠性 $\psi^{evt}_t,\psi^{frm}_t\in\mathbb R$，数据配比门控 $\alpha_t=\sigma(\text{MLP}([\psi^{evt}_t;\psi^{frm}_t]))\in[0,1]$
6. 融合语义特征 $\phi_t=\alpha_t\phi^{evt}_t+(1-\alpha_t)\phi^{frm}_t\in\mathbb R^{d_{det}}$
7. 复合动作 $a_t=(\mu_t,c_t)$，$\mu_t\in\mathcal M$ 目标模式，$c_t$ 运动控制
8. 重构代价 $C_{reconf}:\mathcal M\times\mathcal M\to\mathbb R_{\ge0}$
9. 即时奖励 $r_t=r_{task}(s_t,c_t)-\lambda C_{reconf}(m_t,\mu_t)-\eta\cdot u_t$（$u_t$ 检测不确定性惩罚）
10. 目标：$\max_{\xi,\phi,\theta,\psi}\mathbb E[\sum_t\gamma^t r_t]$（OSCAR 多机版加团队 critic + 对偶预算）

**下轮遗留**：
- 事件相机噪声事件的去噪与背景活动抑制
- 事件-帧时戳对齐与异步缓存失效时的保守回退
- 数据配比门控的坍缩风险（单模态主导）及其约束
- sim-to-real 事件相机域偏移（噪声模型、分辨率、延迟）
- 低纹理/静止场景事件稀疏导致的特征退化检测

**本轮最大风险**：数据配比门控误判可靠性（如在低纹理静止场景下高估事件可靠性），导致融合特征退化并引发错误重构；且事件-帧异步对齐误差会在高速运动下引入时延抖动，使模式决策基于过时或错配的语义。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# EORL: Event-driven Robust Object-Guided Reconfigurable Locomotion

## 0. 算法正式定义

### 0.1 符号定义

| 符号 | 解释 |
|---|---|
| $\mathcal M=\{m_1,\dots,m_K\}$ | 机构模式空间（轮/腿/混合/蹲伏） |
| $m_t\in\mathcal M$ | 时刻 $t$ 当前机构模式 |
| $o_t\in\mathcal I$ | 帧相机图像观测（固定帧率，如 30Hz） |
| $E_t=\{(x_i,y_i,t_i,p_i)\}_{i=1}^{N_t}$ | 事件相机异步事件流，$p_i\in\{-1,+1\}$ 极性，µs 时间戳 |
| $p_t\in\mathbb R^{d_p}$ | 本体感受（关节/IMU/接触力） |
| $s_t=(o_t,E_t,p_t,m_t)$ | 状态：帧图像、事件流、本体感受、机构模式 |
| $g_\xi:E_t\to\phi^{evt}_t\in\mathbb R^{d_{evt}}$ | 事件编码器（体素网格/时间表面→CNN/Transformer），参数 $\xi$ |
| $h_\phi:o_t\to\phi^{frm}_t\in\mathbb R^{d_{frm}}$ | 帧检测器（RoIPool 语义特征），参数 $\phi$ |
| $\psi^{evt}_t,\psi^{frm}_t\in\mathbb R$ | 事件/帧模态可靠性标量 |
| $\alpha_t=\sigma(\text{MLP}([\psi^{evt}_t;\psi^{frm}_t]))\in[0,1]$ | 数据配比门控（事件权重） |
| $\phi_t=\alpha_t\phi^{evt}_t+(1-\alpha_t)\phi^{frm}_t\in\mathbb R^{d_{det}}$ | 融合语义特征 |
| $\pi_\theta:(p_t,\phi_t)\to\Delta(\mathcal M)$ | 机构选择策略 |
| $\pi_\psi:(s_t,\mu_t)\to c_t$ | 运动控制器 |
| $C_{reconf}:\mathcal M\times\mathcal M\to\mathbb R_{\ge0}$ | 重构代价 |
| $u_t\in\mathbb R_{\ge0}$ | 检测不确定性（融合特征方差/熵） |
| $r_t=r_{task}-\lambda C_{reconf}(m_t,\mu_t)-\eta u_t$ | 即时奖励 |
| $\gamma$ | 折扣因子 |

### 0.2 算法步骤

**算法 1：EORL 端到端训练与执行**
```
输入：模式空间 M、重构代价 C_reconf、折扣 γ、帧率 f_frm、事件缓存窗 Δt_evt
输出：(ξ*, φ*, θ*, ψ*)

1. 初始化：g_ξ、h_φ、π_θ、π_ψ 随机或预训练；重放缓冲区 B=∅；事件缓存 Q_evt=∅
2. 主循环（每轮 episode）：
   for episode = 1,2,... do:
      重置环境，获得 o_0, E_0（事件窗），p_0，m_0
      for t = 0,1,...,T do:
         a) 事件感知：从异步事件流截取窗口 E_t（最后 Δt_evt 内事件），
            构体素网格/时间表面 V_t，$\phi^{evt}_t=g_\xi(V_t)$
         b) 帧感知：$D_t=h_\phi(o_t)$，$\phi^{frm}_t=\text{RoIPool}(D_t)$
         c) 模态可靠性：$\psi^{evt}_t=\text{Reliab}^{evt}(V_t,o_t)$，
            $\psi^{frm}_t=\text{Reliab}^{frm}(o_t)$（运动模糊/光照/遮挡估计）
         d) 数据配比：$\alpha_t=\sigma(\text{MLP}([\psi^{evt}_t;\psi^{frm}_t]))$
         e) 特征融合：$\phi_t=\alpha_t\phi^{evt}_t+(1-\alpha_t)\phi^{frm}_t$；
            不确定性 $u_t=\alpha_t(1-\alpha_t)\|\phi^{evt}_t-\phi^{frm}_t\|^2+\text{ent}(\pi_\theta)$
         f) 机构决策：$\mu_t\sim\pi_\theta(\cdot|p_t,\phi_t)$
         g) 重构：若 $\mu_t\ne m_t$ 且 满足冷却/安全护盾：重构，$m_{t+1}\leftarrow\mu_t$，
            支付 $C_{reconf}(m_t,\mu_t)$；否则 $m_{t+1}\leftarrow m_t$
         h) 运动控制：$c_t=\pi_\psi(s_t,\mu_t)$，执行
         i) 环境交互：执行 $c_t$，观测 $r_{task}$、(o_{t+1},E_{t+1},p_{t+1})、是否结束
         j) 奖励：$r_t=r_{task}-\lambda C_{reconf}(m_t,\mu_t)-\eta u_t$
         k) 存储：$\mathcal B\leftarrow\mathcal B\cup\{(s_t,\phi^{evt}_t,\phi^{frm}_t,\alpha_t,\mu_t,c_t,r_t,u_t,s_{t+1})\}$
      end for
      l) 策略更新：PPO/actor-critic 联合更新 θ, ψ（优势 $\hat A_t$）
      m) 检测器+门控微调：成功轨迹弱监督微调 h_φ、g_ξ、门控 MLP，
            损失 $\mathcal L=\mathcal L_{det}+\beta\mathcal L_{evt\text{-}frm\text{-}consist}+\gamma\mathcal L_{ratio}$
   end for
3. 返回 (ξ*,φ*,θ*,ψ*)
```

**算法 2：在线执行（推理）**
```
输入：(o_t,E_t,p_t,m_t)、已训练 (g_ξ,h_φ,π_θ,π_ψ)、门控 MLP

1. $\phi^{evt}_t=g_\xi(\text{VoxelGrid}(E_t))$；$\phi^{frm}_t=\text{RoIPool}(h_\phi(o_t))$
2. $\psi^{evt}_t,\psi^{frm}_t=\text{Reliab}(\cdot)$；$\alpha_t=\sigma(\text{MLP}([\psi^{evt}_t;\psi^{frm}_t]))$
3. $\phi_t=\alpha_t\phi^{evt}_t+(1-\alpha_t)\phi^{frm}_t$
4. $\mu_t=\arg\max_{m\in\mathcal M}\pi_\theta(m|p_t,\phi_t)$
5. 若 $\mu_t\ne m_t$ 且 满足冷却/护盾：重构到 $\mu_t$
6. $c_t=\pi_\psi((o_t,E_t,p_t,m_{t+1}),\mu_t)$；输出 $c_t$
```

### 0.3 复杂度分析

| 步骤 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| 事件体素化 | $O(N_t)$ | $O(d_x d_y d_t \cdot C)$ | $N_t$ 事件数，$C$ 通道 |
| 事件编码 $g_\xi$ | $O(C_{evt})$ | $O(d_{evt})$ | 检测前向开销类似 |
| 帧检测 $h_\phi$ | $O(C_{det})$ | $O(d_{frm})$ | 由检测器主导 |
| 模态可靠性 | $O(d_x d_y)$ | $O(1)$ | 轻量统计 |
| 数据配比门控 | $O(d_{evt}+d_{frm})$ | $O(1)$ | 小 MLP |
| 特征融合 | $O(d_{det})$ | $O(d_{det})$ | 加权求和 |
| 机构策略 | $O(d_p+d_{det}+K)$ | $O(K)$ | |
| 运动控制 | $O(d_{ctrl})$ | $O(d_{ctrl})$ | |
| 重构决策 | $O(K)$ | $O(1)$ | |
| 策略更新（PPO） | $O(B(d_p+d_{det}+d_c))$ | $O(BT)$ | |

单步推理总复杂度：$O(C_{evt}+C_{det}+d_{det}+d_p+K+d_{ctrl})$，由事件编码与帧检测主导（两者可并行异步运行）。

### 0.4 正确性论证

**引理 1（双模特征充分性）**：若事件特征在运动模糊/强光下保留边缘时序信息，帧特征在光照稳定/低纹理下保留纹理语义，且两者支持集可分，则存在 $\alpha_t^*,\pi_\theta^*$ 使期望任务奖励近似最大化。

**证明**：类比 OGRL 引理 1，融合特征 $\phi_t$ 是两个可分特征的凸组合，$\alpha_t$ 可学出各场景下的最优权重，使 $\pi_\theta$ 能映射到最优模式。

**引理 2（数据配比最优性）**：在事件/帧噪声独立、方差分别为 $\sigma^2_{evt},\sigma^2_{frm}$ 的高斯假设下，最小化融合特征方差的最优配比为 $\alpha_t^*=\sigma^2_{frm}/(\sigma^2_{evt}+\sigma^2_{frm})$，由可靠性门控近似学得。

**证明**：$\text{Var}(\phi_t)=\alpha^2\sigma^2_{evt}+(1-\alpha)^2\sigma^2_{frm}$，求导得 $\alpha^*=\sigma^2_{frm}/(\sigma^2_{evt}+\sigma^2_{frm})$。

**引理 3（重构代价正则化）**：同 OGRL 引理 2，$\lambda C_{reconf}$ 上界切换频次。

**定理 1（策略收敛）**：在有限 MDP、策略类足够表达、无偏优势估计条件下，EORL 联合更新收敛到 $J$ 的局部驻点。

**证明**：标准策略梯度定理；门控参数 $\alpha_t$ 可微，纳入反向传播。

## 1. 算法设计细节

### 1.1 双模感知与事件编码

- 事件相机：DVS/ATIS 式，事件 $(x,y,t,p)$
- 事件表示：体素网格（时间通道累积极性）或时间表面
- 编码器 $g_\xi$：轻量 3D-CNN / 事件 Transformer，输出 $d_{evt}=256$
- 帧检测器 $h_\phi$：YOLO/RT-DETR，RoIPool → $d_{frm}=256$
- 检测类别：障碍物、台阶、缝隙、斜坡、平地

### 1.2 模态可靠性与数据配比门控

- 事件可靠性 $\psi^{evt}$：事件率 $N_t/\Delta t$、背景活动抑制后的信噪比、运动速度（IMU）
- 帧可靠性 $\psi^{frm}$：运动模糊分数（梯度能量）、光照均值/对比度、遮挡比例
- 门控 MLP：输入 $[\psi^{evt};\psi^{frm}]$，输出 $\alpha_t\in[0,1]$
- 防坍缩约束：$\alpha_t$ 裁剪到 $[\alpha_{min},\alpha_{max}]$，配合 KL 正则 $\mathcal L_{ratio}$ 防止单模态主导

### 1.3 抗干扰正则

- 事件-帧一致性：$\mathcal L_{consist}=\|\phi^{evt}_t-\phi^{frm}_t\|^2$（在干净同步样本上）
- 对抗干扰：对帧图像施加运动模糊/光照扰动，最大化门控对事件的依赖；对事件施加噪声，最大化对帧依赖
- 不确定性惩罚：$u_t=\alpha_t(1-\alpha_t)\|\phi^{evt}-\phi^{frm}\|^2+\mathcal H(\pi_\theta)$

### 1.4 网络结构

```
g_ξ (事件编码):
  输入: 体素网格 V_t ∈ R^{T_b×H×W×2}（正负极性通道）
  3D-CNN/事件Transformer -> φ^{evt}_t ∈ R^{256}

h_φ (帧检测):
  输入: o_t ∈ R^{H×W×3}
  YOLO/RT-DETR -> D_t; RoIPool -> φ^{frm}_t ∈ R^{256}

门控 MLP (数据配比):
  输入: concat(ψ^{evt}, ψ^{frm}) ∈ R^2
  MLP -> σ -> α_t ∈ [0,1]

π_θ: concat(p_t, φ_t) -> softmax(K)
π_ψ: concat(o 编码, p_t, onehot(m_{t+1})) -> c_t
```

### 1.5 检测器与门控联合微调

$$
\mathcal L_{det}=\mathbb E[\text{CE}(h_\phi(o_t),\text{mode-consistent label})]\cdot\mathbb 1[\text{success}]
$$
$$
\mathcal L_{consist}=\mathbb E[\|\phi^{evt}_t-\phi^{frm}_t\|^2]\cdot\mathbb 1[\text{clean}]
$$
$$
\mathcal L_{ratio}=\mathbb E[\text{KL}(\text{Bern}(\alpha_t)\|\text{Bern}(0.5))]
$$

仅在成功轨迹段上加权，使事件与帧都保留“对选模式有用”的语义；$\mathcal L_{ratio}$ 防止单模态坍缩。

## 2. 应用到轮足机器人场景

### 2.1 系统架构

```
帧图像 o_t (30Hz) ──→ [帧检测器 h_φ] ──→ φ^{frm}_t
事件流 E_t (异步, µs) ──→ [体素化] ──→ [事件编码 g_ξ] ──→ φ^{evt}_t
                                                      │
                                                      ├─→ [模态可靠性 ψ] ──→ [数据配比门控 α_t] ──→
                                                      │                                                    ↓
                                                      └──────────────────────── fused φ_t ─────────→ [机构策略 π_θ] ──→ μ_t
本体感受 p_t ───────────────────────────────────────────────────────────────────────────────────────┘
                                                                                  ↓
                                                                        [重构决策 + 冷却 + 护盾] ──→ m_{t+1}
                                                                                  ↓
                                                                        [运动控制器 π_ψ] ──→ c_t
                                                                                  ↓
                                                                         轮足机器人执行器 → 动作
```

### 2.2 离线训练伪代码

```python
def eorl_offline_training(env, M, episodes, dt_evt, f_frm=30):
    """
    EORL 离线训练：事件编码器 + 帧检测器 + 数据配比门控 +
    机构策略 + 运动控制器 联合优化
    """
    event_encoder = init_event_encoder()      # g_ξ
    frame_detector = pretrain_detector()      # h_φ
    ratio_gate = init_ratio_gate()            # α_t MLP
    mode_policy = ModePolicy()                # π_θ
    controller = Controller()                 # π_ψ
    buffer = ReplayBuffer()
    event_cache = AsyncEventCache(window=dt_evt)

    for ep in range(episodes):
        obs = env.reset()          # o_0, p_0, m_0
        m = "wheel"
        while not done:
            # 异步事件窗口（最后 dt_evt 内所有事件）
            E_win = event_cache.latest_window()
            phi_evt = event_encoder(voxel_grid(E_win))
            # 帧感知（固定帧率，如 30Hz）
            if frame_tick():
                D = frame_detector(obs.image)
                phi_frm = RoIPool(D)
            # 模态可靠性
            psi_evt = event_reliability(E_win, obs.imu)
            psi_frm = frame_reliability(obs.image)  # 运动模糊/光照/遮挡
            # 数据配比
            alpha = sigmoid(ratio_gate(concat(psi_evt, psi_frm)))
            # 融合特征
            phi = alpha * phi_evt + (1 - alpha) * phi_frm
            u = alpha * (1 - alpha) * norm(phi_evt - phi_frm)^2 + entropy(mode_policy)
            # 机构决策
            mu = mode_policy(concat(obs.proprio, phi))
            if mu != m and cooldown_ok() and shield_ok():
                m = mu  # 重构
            c = controller(obs, m)
            next_obs, r_task, done = env.step(c)
            r = r_task - lambda_ * reconfig_cost(m_prev, m) - eta * u
            buffer.push(obs, phi_evt, phi_frm, alpha, mu, c, r, u, next_obs)
            obs = next_obs

        # PPO 更新 θ, ψ
        ppo_update(buffer, mode_policy, controller)
        # 成功轨迹弱监督微调事件编码器、帧检测器、门控
        finetune(buffer.successful_trajectories(),
                 loss=L_det + beta*L_consist + gamma*L_ratio)

    return event_encoder, frame_detector, ratio_gate, mode_policy, controller
```

### 2.3 异步对齐与部署

- 事件流 µs 级异步，帧 30Hz 同步：事件缓存滑动窗口 $\Delta t_{evt}$（如 33ms 对齐一帧），控制循环读取最新事件窗与最新帧
- 门控 $\alpha_t$ 以模式决策频率（5–10Hz）更新，控制 $c_t$ 高频执行（100–1000Hz）
- 事件-帧时戳对齐：用相机硬件时间戳，若对齐误差 $>\tau_{max}$ 则增大不确定性 $u_t$ 或回退保守模式

## 3. 实验设计

### 3.1 消融实验

| 变体 | 感知模态 | 数据配比 | 抗干扰正则 | 预期效果 |
|---|---|---|---|---|
| A0 (基线) | 帧仅 | — | — | 快速运动/光照突变下失败 |
| A1 + 事件仅 | 事件 | — | — | 低纹理/静止场景特征退化 |
| A2 + 固定拼接 | 事件+帧 | 固定 0.5 | — | 无法适应场景变化 |
| A3 + 自适应配比 | 事件+帧 | 可学 $\alpha_t$ | — | 场景自适应，鲁棒性提升 |
| A4 + 抗干扰正则 | 事件+帧 | 可学 $\alpha_t$ | 一致性+对抗 | 干扰下性能更稳 |
| A5 (EORL 完整) | 事件+帧 | 可学 $\alpha_t$ | 一致性+对抗+不确定性惩罚 | 最佳综合表现 |

### 3.2 评估指标

1. 主指标：任务完成率、平均能耗（J/m）、机构切换次数、摔倒/失效次数
2. 感知指标：事件/帧 mAP、模式选择准确率、数据配比 $\alpha_t$ 分布、融合特征不确定性校准
3. 抗干扰指标：运动模糊/强光/暗/遮挡/传感器噪声下的成功率、sim-to-real 迁移损耗
4. 异步指标：决策延迟 (p50/p95)、事件缓存窗口失效比例

### 3.3 实验协议

- 仿真：Isaac Gym/MuJoCo 可重构轮足平台，模式空间 $\mathcal M=\{$轮、腿、混合、蹲伏$\}$
- 干扰场景：注入运动模糊、光照突变（强光/暗）、镜头遮挡、传感器高斯/椒盐噪声、事件背景噪声
- 数据配比扫描：固定 $\alpha\in\{0,0.25,0.5,0.75,1\}$ 与可学习 $\alpha_t$ 对比
- 每设置 5 种子 × 100 episodes，95% bootstrap CI，Wilcoxon 配对检验
- 真机：2–3 台开源硬件轮足样机，选装事件相机（如 Prophesee/iniVation）与帧相机

## 4. 风险分析

| 风险 | 描述 | 缓解方案 | 残余风险 |
|---|---|---|---|
| 数据配比坍缩 | 门控长期偏向单模态，丢失另一模态互补信息 | KL 正则/$\alpha$ 裁剪 $[\alpha_{min},\alpha_{max}]$、成功轨迹双模监督 | 极端场景仍可能误配比 |
| 事件噪声/背景活动 | 噪声事件产生虚假边缘/语义，导致错误重构 | 背景活动抑制、事件率阈值、去噪滤波、一致性损失 | 高噪声环境下仍有误报 |
| 低纹理/静止退化 | 事件稀疏导致 $\phi^{evt}$ 退化，融合特征失效 | 帧可靠性提升 $\psi^{frm}$、门控回退帧、检测不确定性惩罚 | 长时间静止后突然运动的突变 |
| 事件-帧对齐误差 | 异步事件与同步帧时戳错配，引入时延抖动 | 硬件时间戳对齐、滑动窗口、对齐超标时增大 $u_t$ 或保守回退 | 高速下残余对齐误差 |
| sim-to-real 域偏移 | 仿真事件噪声模型/分辨率/延迟与真实不一致 | 事件域随机化（噪声率、分辨率、延迟）、真实世界微调 | 真实事件相机特性未建模部分 |

**当前方案最大风险**：数据配比门控误判模态可靠性（尤其在低纹理静止场景下高估事件可靠性，或在强运动模糊下低估帧可靠性），导致融合特征退化并引发错误机构重构；叠加事件-帧异步对齐误差，高速运动下模式决策可能基于错配/过时语义，造成运动失效或摔倒。
<!-- ARTIFACT:END -->
