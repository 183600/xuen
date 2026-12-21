# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 本轮（灵感词：轮足机器人 / 目标检测 / 可重构机构）

> 检索日期：2026-12-21。本轮基于前人 SSL-DRSR 积累，首次引入 OGRL（Object-Guided Reconfigurable Locomotion）：将目标检测的环境语义作为可重构轮足机器人的机构模式条件，联合优化“检测→重构→控制”的端到端闭环，在保持 SSL-DRSR 成功率代理的同时，把优化目标从“域参数筛选”扩展到“机构形态自适应选择”。

**本轮直觉与动机**：
- **轮足机器人**：轮式模式在平地能效高，腿式模式在不平地/障碍物处通过性强，但固定机构无法兼顾两者。可重构机构允许运行时切换机构形态（轮↔腿↔混合），使同一机器人适应多变地形。
- **目标检测**：相机观测中的障碍物、台阶、缝隙、斜坡等语义信息是选择机构模式的关键线索。目标检测器 $h_\omega$ 将原始图像编码为离散语义特征 $\phi_t$，为重构决策提供先验。
- **可重构机构**：机构模式空间 $\mathcal{M}$ 有限且切换有代价（能耗、时间、机械疲劳）。核心挑战是“何时重构、重构成何种模式”，而非单纯控制。提出将重构建模为受代价约束的离散动作，与连续运动控制共同优化。

**本轮核心判断**：
- **感知-机构耦合**：目标检测不应仅作为上层感知，而应直接条件化机构选择策略 $\pi_\theta(p_t, \phi_t)$，形成感知到机构的低延迟通路。
- **重构代价显式化**：将 $C_{reconf}(m_t, m_{t+1})$ 纳入奖励，避免策略学到“频繁切换”的病态解；引入滞后/冷却机制。
- **端到端联合训练**：检测器 $h_\omega$ 与策略 $\pi_\theta$、控制器 $\pi_\psi$ 共享视觉前端，通过轨迹成功/失败反向传播，使检测优先保留“对选模式有用”的语义。

**形式化框架**：
1. 机构模式空间 $\mathcal{M} = \{m_1, ..., m_K\}$，$m_t \in \mathcal{M}$ 为当前机构形态
2. 状态 $s_t = (o_t, p_t, m_t)$，$o_t$ 图像观测，$p_t$ 本体感受
3. 目标检测 $h_\omega: \mathcal{I} \to \{(b_j, c_j, \text{conf}_j)\}_{j=1}^{J_t}$，语义特征 $\phi_t = \text{RoIPool}(h_\omega(o_t)) \in \mathbb{R}^{d_{det}}$
4. 复合动作 $a_t = (\mu_t, c_t)$，$\mu_t \in \mathcal{M}$ 目标机构模式，$c_t \in \mathbb{R}^{d_c}$ 运动控制指令
5. 重构代价 $C_{reconf}: \mathcal{M} \times \mathcal{M} \to \mathbb{R}_{\ge 0}$
6. 即时奖励 $r_t = r_{task}(s_t, c_t) - \lambda \cdot C_{reconf}(m_t, \mu_t)$
7. 目标：$\max_{\theta,\psi,\omega} \mathbb{E}[\sum_{t=0}^T \gamma^t r_t]$

**下轮遗留**：
- 检测器置信度如何传播到重构决策的不确定性估计
- 重构代价 $C_{reconf}$ 的真实世界标定（电机电流/时间/磨损）
- 检测延迟与控制频率（通常 30Hz vs 100-1000Hz）的异步对齐
- sim-to-real 检测域偏移对机构选择的影响

**本轮最大风险**：目标检测的误检/漏检导致错误的机构重构决策，引发频繁模式切换或关键时刻未重构，造成运动失效/摔倒，且仿真到现实的检测域偏移会放大该风险。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# OGRL: Object-Guided Reconfigurable Locomotion

## 0. 算法正式定义

### 0.1 符号定义

| 符号 | 解释 |
|---|---|
| $\mathcal{M} = \{m_1,\dots,m_K\}$ | 机构模式空间，第 $k$ 种机构形态（轮/腿/混合等） |
| $m_t \in \mathcal{M}$ | 时刻 $t$ 的当前机构模式 |
| $s_t = (o_t, p_t, m_t)$ | 状态：图像观测、本体感受、机构模式 |
| $o_t \in \mathcal{I}$ | 相机图像观测 |
| $p_t \in \mathbb{R}^{d_p}$ | 本体感受（关节位置/速度、基座 IMU、接触力） |
| $h_\omega: \mathcal{I} \to \{(b_j,c_j,\text{conf}_j)\}$ | 目标检测器，参数 $\omega$，输出边界框/类别/置信度 |
| $\phi_t = \text{RoIPool}(h_\omega(o_t)) \in \mathbb{R}^{d_{det}}$ | 检测语义特征 |
| $a_t = (\mu_t, c_t)$ | 复合动作：目标机构模式 $\mu_t \in \mathcal{M}$、运动控制 $c_t$ |
| $\pi_\theta: (p_t, \phi_t) \to \Delta(\mathcal{M})$ | 机构选择策略，参数 $\theta$ |
| $\pi_\psi: (s_t, \mu_t) \to c_t$ | 运动控制器，参数 $\psi$ |
| $C_{reconf}: \mathcal{M}\times\mathcal{M}\to\mathbb{R}_{\ge0}$ | 机构重构代价（能耗/时间/机械磨损） |
| $r_t$ | 即时奖励，$r_t = r_{task} - \lambda C_{reconf}(m_t,\mu_t)$ |
| $\gamma$ | 折扣因子 |

### 0.2 算法步骤

**算法 1：OGRL 端到端训练与执行**
```
输入：机构模式空间 $\mathcal{M}$、重构代价 $C_{reconf}$、折扣 $\gamma$
      检测器 $h_\omega$、机构策略 $\pi_\theta$、控制器 $\pi_\psi$
输出：联合优化的 $(\omega^*, \theta^*, \psi^*)$

1. 初始化：$h_\omega, \pi_\theta, \pi_\psi$ 随机或预训练权重；重放缓冲区 $\mathcal{B}=\emptyset$

2. 主循环（每轮 episode）：
   for episode = 1, 2, ... do:
      重置环境，获得 $o_0, p_0$，当前模式 $m_0$
      for t = 0, 1, ..., T do:
         a) 感知：$D_t = h_\omega(o_t)$，提取语义特征 $\phi_t$
         b) 机构决策：$\mu_t \sim \pi_\theta(\cdot \mid p_t, \phi_t)$
         c) 重构：若 $\mu_t \neq m_t$，执行重构到 $\mu_t$，支付 $C_{reconf}(m_t,\mu_t)$，$m_{t+1} \leftarrow \mu_t$
            否则 $m_{t+1} \leftarrow m_t$
         d) 运动控制：$c_t = \pi_\psi(s_t, m_{t+1})$，执行控制指令
         e) 环境交互：执行 $c_t$，观察 $r_{task}$、下一观测 $(o_{t+1}, p_{t+1})$、是否结束
         f) 奖励合成：$r_t = r_{task} - \lambda \cdot C_{reconf}(m_t, \mu_t)$
         g) 存储：$\mathcal{B} \leftarrow \mathcal{B} \cup \{(s_t, \phi_t, \mu_t, c_t, r_t, s_{t+1})\}$
      end for
      h) 策略更新：用 PPO/actor-critic 在 $\mathcal{B}$ 上联合更新 $\theta, \psi$
         $\nabla_\theta J = \mathbb{E}[\nabla_\theta \log \pi_\theta(\mu_t|p_t,\phi_t) \cdot \hat{A}_t]$
         $\nabla_\psi J = \mathbb{E}[\nabla_\psi \log \pi_\psi(c_t|s_t,\mu_t) \cdot \hat{A}_t]$
      i) 检测器微调：用成功/失败轨迹上的 $(o_t, \text{任务相关标签})$ 监督/自监督微调 $h_\omega$
   end for

3. 返回 $(\omega^*, \theta^*, \psi^*)$
```

**算法 2：在线执行（推理）**
```
输入：当前观测 $(o_t, p_t)$、当前模式 $m_t$、已训练 $(h_\omega, \pi_\theta, \pi_\psi)$

1. $D_t = h_\omega(o_t)$；$\phi_t = \text{RoIPool}(D_t)$
2. $\mu_t = \arg\max_{m \in \mathcal{M}} \pi_\theta(m \mid p_t, \phi_t)$
3. 若 $\mu_t \neq m_t$ 且 满足冷却/滞后条件：重构到 $\mu_t$
4. $c_t = \pi_\psi((o_t, p_t, m_{t+1}), \mu_t)$；输出 $c_t$
```

### 0.3 复杂度分析

| 步骤 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| 目标检测 $h_\omega$ | $O(C_{det})$ | $O(d_{det})$ | $C_{det}$ 为检测前向开销 |
| 语义池化 RoIPool | $O(J_t \cdot d_{det})$ | $O(d_{det})$ | $J_t$ 检测框数 |
| 机构策略 $\pi_\theta$ | $O(d_{det} + d_p + K)$ | $O(K)$ | $K$ 模式数 |
| 运动控制 $\pi_\psi$ | $O(d_{ctrl})$ | $O(d_{ctrl})$ | 控制器前向 |
| 重构决策 | $O(K)$ | $O(1)$ | 离散模式比较 |
| 策略更新（PPO） | $O(B \cdot (d_{det}+d_p+d_c))$ | $O(B \cdot T)$ | $B$ batch，$T$ 轨迹长 |

单步推理总复杂度：$O(C_{det} + d_{det} + d_p + K + d_{ctrl})$，由检测器 $C_{det}$ 主导。

### 0.4 正确性论证

**引理 1**（检测特征充分性）：若目标检测器 $h_\omega$ 能将不同地形/障碍类别映射到可分离的语义特征 $\phi_t$，则存在机构选择策略 $\pi_\theta$ 使 $\mathbb{E}[r_{task}]$ 被近似最大化。

**证明**：设不同类别的检测特征分布为 $p_{det}(\phi \mid \text{类别} = k)$，若各类别支持集可分离，则 $\pi_\theta$ 可学出类别 $k$ 到最优模式 $m^*(k)$ 的近似确定性映射，使期望任务奖励最大。

**引理 2**（重构代价正则化）：引入 $\lambda C_{reconf}$ 后，最优策略不会在相邻时刻频繁切换模式，除非收益增益超过代价。

**证明**：设切换收益为 $\Delta r_{task}$，切换代价为 $\lambda C_{reconf}$。策略仅在 $\Delta r_{task} > \lambda C_{reconf}$ 时切换，故切换频次被上界 $\frac{\mathbb{E}[r_{task}]}{\lambda \cdot \min_{m\neq m'} C_{reconf}(m,m')}$ 限制。

**定理 1**（策略收敛）：在有限 MDP、策略类足够表达、且优势估计 $\hat{A}_t$ 无偏的条件下，OGRL 的策略梯度更新使 $(\theta, \psi)$ 收敛到目标 $J(\theta,\psi) = \mathbb{E}[\sum_t \gamma^t r_t]$ 的局部驻点。

**证明**：标准策略梯度定理：$\nabla_\theta J = \mathbb{E}[\nabla_\theta \log \pi_\theta(\mu_t|p_t,\phi_t) \hat{A}_t]$。$\pi_\psi$ 同理。联合更新在共享奖励下可视为多代理协作 MDP 的集中训练，收敛至局部最优。

## 1. 算法设计细节

### 1.1 目标检测器与语义特征

基于现有目标检测（YOLO/RT-DETR）：

```
h_omega:
  backbone = CSPDarknet / ResNet-50
  neck = FPN-PAN
  head = 检测头（框、类别、置信度）
  检测类别：障碍物、台阶、缝隙、斜坡、平地、可抓取物
  RoIPool -> phi_t ∈ R^{256}
```

### 1.2 机构模式空间与重构代价

| 模式 $m_k$ | 适用场景 | 重构代价（相对） |
|---|---|---|
| 轮模式 | 平地、高速行驶 | 低 |
| 腿模式 | 不平地、台阶、缝隙 | 中 |
| 混合模式 | 半结构化环境 | 中高 |
| 蹲伏/待机 | 精细操作、静止 | 高（动作大） |

$C_{reconf}(m_i, m_j)$ 基于机构变形所需电机角度差与时间估计，滑动窗口标定。

### 1.3 策略与控制器网络

```
pi_theta (机构选择):
  input: concat(p_t, phi_t) ∈ R^{d_p + d_det}
  MLP -> softmax over K modes
  输出: μ_t

pi_psi (运动控制):
  input: concat(o_t 编码, p_t, onehot(m_{t+1}))
  MLP/Transformer -> c_t ∈ R^{d_c}
  输出: 关节目标位置/速度或基座速度
```

### 1.4 检测器联合微调

成功轨迹上的检测结果与所选模式的匹配度作为弱监督信号：
$$
\mathcal{L}_{det} = \mathbb{E}_{(o_t,\mu_t,r_{task})}[\text{CE}(h_\omega(o_t), \text{mode-consistent label})]
$$
仅在轨迹成功段上加权，使检测优先保留“对选模式有用”的语义。

## 2. 应用到轮足机器人场景

### 2.1 系统架构

```
相机图像 o_t → [目标检测器 h_omega] → 语义特征 phi_t
本体感受 p_t ─────────────────────────┐
                                      ↓
                            [机构策略 pi_theta] → 目标模式 μ_t
                                      ↓
                              [重构决策 + 冷却] → 当前模式 m_{t+1}
                                      ↓
                            [运动控制器 pi_psi] → 控制指令 c_t
                                      ↓
                                 轮足机器人执行器 → 动作
```

### 2.2 离线训练流程

```python
def ogrl_offline_training():
    """
    OGRL 离线训练：检测器 + 机构策略 + 控制器 联合优化
    """
    # 1. 预训练目标检测器（地形/障碍物数据集）
    detector = train_detector(terrain_dataset)

    # 2. 在仿真中采集轨迹，联合优化
    buffer = ReplayBuffer()
    for episode in range(episodes):
        obs = env.reset()
        m = "wheel"
        while not done:
            phi = detector(obs.image).roi_pool()
            mu = policy_mode(obs.proprio, phi)      # pi_theta
            if mu != m and cooldown_ok():
                m = mu                               # 重构
            c = controller(obs, m)                  # pi_psi
            next_obs, r_task, done = env.step(c)
            r = r_task - lambda_ * reconfig_cost(m_prev, m)
            buffer.push(obs, phi, mu, c, r, next_obs)
            obs = next_obs

    # 3. PPO 更新 pi_theta, pi_psi
    ppo_update(buffer, theta, psi)

    # 4. 用成功轨迹弱监督微调检测器
    finetune_detector(buffer.successful_trajectories(), detector)

    return detector, theta, psi
```

### 2.3 部署时的异步对齐

检测通常 30Hz，控制 100-1000Hz。采用“检测特征缓存 + 最新特征消费”：
- 检测器异步运行，更新共享内存中的 $\phi_t$
- 控制循环每步读取最新 $\phi$，决策 $\mu_t$ 以较低频率（如 10Hz）更新，控制 $c_t$ 高频执行

## 3. 实验设计

### 3.1 消融实验

| 变体 | 描述 | 预期效果 |
|---|---|---|
| A0 (基线) | 固定轮模式 | 平地高效，障碍处失败 |
| A1 + 检测 | 固定腿模式 + 检测感知 | 通过性提升，能效下降 |
| A2 + 重构 | 可重构但随机选模式 | 不稳定，频繁切换 |
| A3 + 代价 | 可重构 + 重构代价正则 | 切换减少，能效提升 |
| A4 (OGRL) | 检测 + 可重构 + 代价 联合 | 最佳综合表现 |

### 3.2 评估指标

1. **主指标**：任务完成率、平均能耗（J/m）、机构切换次数
2. **中间指标**：检测 mAP、模式选择准确率、重构决策延迟
3. **鲁棒性指标**：未见地形/光照下的成功率、sim-to-real 迁移损耗

## 4. 风险分析

| 风险 | 描述 | 缓解方案 |
|---|---|---|
| 检测误检/漏检 | 语义错误导致错误重构，摔倒或频繁切换 | 置信度阈值、多帧一致性、保守回退模式 |
| 检测-控制异步 | 检测延迟导致模式决策基于过时观测 | 特征缓存、预测式状态滚动、低频重构决策 |
| 重构机械可靠性 | 频繁变形导致电机疲劳/损坏 | 重构代价正则、冷却窗口、切换次数上限 |
| sim-to-real 域偏移 | 仿真检测分布与真实不一致 | 域随机化（与 SSL-DRSR 结合）、真实世界微调 |

**当前方案最大风险**：目标检测的误检/漏检导致错误的机构重构决策，引发频繁模式切换或关键时刻未重构，造成运动失效/摔倒，且仿真到现实的检测域偏移会放大该风险。
<!-- ARTIFACT:END -->
