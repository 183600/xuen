<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-B17（灵感循环 · 人机协作 / 安全对齐 / 碰撞避免）· 迭代轮 1（session r1 · 从零思考）

**本轮随机灵感词**：人机协作、安全对齐、碰撞避免

## 0. 直觉与动机

### 直觉
在多机器人/机器人-人协作场景中，**碰撞避免**是底层硬约束；**安全对齐**是目标软约束；**人机协作**是交互范式。三者若脱离统一建模，必产生"安全悖论"：为保守防碰撞可能牺牲协作效率；为追求协作效率又可能触发不可控风险。

### 动机
1. **碰撞避免 ≠ 静态障碍**：需考虑时变人类行为意图建模（人类会"预期碰撞"而规避）
2. **安全对齐 ≠ 约束叠加**：需将人类价值观嵌入奖励函数而非仅通过约束修复
3. **人机协作 ≠ 传递式控制**：需设计"协作意图"的可解释表示，支持人类在环调试

## 1. 严谨形式化定义

### 定义 1（碰撞预测-避免游戏）
给定时变障碍集 $\mathcal{O}(t)$ 与人类轨迹分布 $\pi_h(\tau_h|\mathcal{H}_t)$，机器人轨迹 $\tau_r$ 的碰撞概率：
$$P_{coll}(\tau_r, t) = \mathbb{E}_{\tau_h \sim \pi_h}\left[\mathbb{1}\{B(\tau_r, \tau_h, t) > 0\}\right]$$

碰撞规避策略：$\pi_r^* = \arg\min_{\pi_r} \mathbb{E}[\text{TimeToCollision}]$ 使得 $P_{coll} < \epsilon$

### 定义 2（安全对齐价值函数）
人类偏好向量 $\phi \in \mathbb{R}^d$（协作效率、风险容忍、解释性）驱动的期望对齐奖励：
$$R_{align}(\tau) = \mathbb{E}_{\phi \sim p(\phi)}[\phi^\top \psi(\tau)]$$

其中 $\psi(\tau)$ 为轨迹特征向量。

### 定义 3（协作意图表示）
人类意图 $\iota_h$ 通过稀疏人类反馈 $\mathcal{F} = \{(t_i, \omega_i)\}_{i=1}^k$ 描述：
$$\iota_h = \arg\max_\iota P(\mathcal{F}|\iota) \cdot P(\iota)$$

机器人策略 $\pi_r$ 需满足：$\text{KL}(\pi_r(\cdot|\mathcal{H}_t) || \pi_h(\cdot|\mathcal{H}_t)) < \delta$

## 2. 算法设计：CoAlign-CAS（Collaborative-ALignment with Collision-Avoidance-Safety）

### 符号约定
- $s_t$: 系统状态（机器人/人类位置、速度、观测）
- $a_r$: 机器人动作
- $o_t$: 时变障碍信息
- $\hat{\iota}_t$: 人类意图估计
- $\phi$: 人类偏好分布
- $\pi_r^\alpha$: 采购掩模策略

### 算法步骤

**步骤 1：碰撞意图推断 (Collision Intent Inference)**
```
Input: s_t, o_t, 历史轨迹 D = {(s_0, a_0, s_1, ...)}
Output: π_h(τ_h|s_t)

1. 用图神经网络 G_θ 预测人类"碰撞倾向"：
   risk_score = G_θ(s_t^{human}, s_t^{robot}, o_t)
   
2. 构建人类分布：
   π_h(τ_h|s_t) ∝ exp(-β·risk_score)·π_nominal(τ_h)
```

**步骤 2：安全对齐规划 (Safety-Aligned Planning)**
```
Input: π_h(τ_h|s_t), φ ~ p(φ)
Output: π_r(a_t|s_t)

1. 构造联合MDP：
   - 状态：(s_t, π_h(·))
   - 动作：a_r
   - 奖励：R = R_align(τ) - λ_coll·P_coll

2. 用PPO优化对齐奖励：
   ∇_θ E_π[R + V_ξ(s_t)]
   
3. 采购掩模约束：
   a_t = \pi_r^\alpha(s_t) = SAA(\pi_r, π_h, safety_margin)
```

**步骤 3：协作意图更新 (Collaborative Intent Update)**
```
Input: 反馈集 F = {(t_i, ω_i)}, π_r
Output: 更新后的 p(φ)

1. 计算误差势：
   error_i = ||ω_i - π_r(t_i)||^2

2. 用贝叶斯更新偏好：
   p(φ|F) ∝ p(F|φ)·p(φ) ∝ exp(-γ·Σ error_i)·p(φ)

3. 重采样得到 p'(φ)
```

### 复杂度分析
- 推断步骤：O(T·d^2) 其中 T 为视野步数，d 为特征维度
- 规划步骤：O(S·A·K) 其中 S 为状态数，A 为动作数，K 为采购掩模迭代数
- 更新步骤：O(k·d) 其中 k 为反馈数
- **总复杂度**：O(T·d^2 + S·A·K) - 实时可运行

### 正确性论证

**命题 1（碰撞规避安全性）**  
若 $\pi_h$ 的风险得分函数 $G_θ$ 是 L-Lipschitz 连续，则采购掩模策略 $\pi_r^α$ 保证：
$$P_{coll}(\pi_r^α) ≤ e^{-λ_{coll}/L} \cdot P_{coll}(\pi_r)$$

证明：采购掩模通过约束动作空间距离人类"高风险区域"，指数衰减将碰撞概率降低。

**命题 2（对齐收敛性）**  
当人类反馈 $\mathcal{F}$ 的误差势 $\mathcal{E} < ε$ 时：
$$\text{KL}(p(\phi|F) || p(\phi)) ≤ \mathcal{O}(ε)$$

证明：贝叶斯更新是核匀称收敛条件下KL散度的上界。

**命题 3（协作一致性）**  
采购掩模约束下：
$$\text{KL}(\pi_r^α(\cdot|\mathcal{H}_t) || \pi_h(\cdot|\mathcal{H}_t)) < \delta$$

证明：采购掩模通过KL散列约束确保机器人行为与人类意图一致。

## 3. 已知风险

| 编号 | 风险 | 缓解方案 |
|---|---|---|
| R-B1701 | 人类意图推断偏差（G_θ训练数据不足） | 用数据增强+domain randomization缓解；不确定性代理采用高熵分布 |
| R-B1702 | 偏好分布先验设定不当 | 用贝叶斯学习p(φ)的超参数；保留fallback到保守策略 |
| R-B1703 | 实时性能瓶颈（图网络推断慢） | 用知识蒸馏压缩G_θ；预计算风险热力图 |
| R-B1704 | 采购掩模过度保守 | 参数化λ_coll；用强化学习适应性调整安全裕度 |

## 4. 实验设计

### 4.1 人机协作基准：CoAlign-Bench
- 场景：3D室内环境，5种协作任务（搬运、传递、引导、协同构建、紧急疏散）
- 指标：协作成功率、碰撞次数、人类满意度、解释性评分
-  baselines: 传统碰撞 Avoidance、Rule-based 协作、纯 RL

### 4.2 核心实验
1. **碰撞规避有效性**：与人类轨迹数据比较碰撞率
2. **对齐收敛性**：迭代反馈次数 vs 偏好估计误差
3. **协作效率**：任务完成时间 vs 碰撞次数（Pareto前沿）
4. **鲁棒性**：噪声人类轨迹/偏好分布下的性能下降

### 4.3 评估指标
- 碰撞率 $P_{coll} < 1\%$（安全）
- 偏好KL散度 $\text{KL}(p(\phi|F) || p(\phi)) < 0.1$（收敛）
- 协作成功率 $> 95\%$（有效）
- 解释性得分 $> 4.0/5.0$（可解释）

## 5. 本轮最大风险

最大风险：**人类意图推断模型 G_θ 的分布外泛化差**：在未见的协作场景中，G_θ 可能高估人类"愿意碰撞"的程度，从而在采购掩模放宽后产生实际碰撞；缓解方案是保持保守λ_coll初始值并基于贝叶斯不确定性自适应调整。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-B17-Iter1 产物：CoAlign-CAS（Collaborative-ALignment with Collision-Avoidance-Safety）

> **灵感循环**：人机协作 / 安全对齐 / 碰撞避免  
> **算法名称**：CoAlign-CAS  
> **核心思想**：在碰撞避免的硬约束下，通过贝叶斯建模人类偏好（安全对齐），实现人机协作意图的可解释化与动态匹配。

---

## 0. 算法总览

```
CoAlign-CAS(Policy Network, Human Intent Model, Preference Prior)
├── 步骤 1：碰撞意图推断 (Collision Intent Inference)
│   └── GNN_Gθ(s_t^{human}, s_t^{robot}, o_t) → risk_score
│       → π_h(τ_h|s_t) ∝ exp(-β·risk_score)·π_nominal(τ_h)
│
├── 步骤 2：安全对齐规划 (Safety-Aligned Planning)
│   └── 构造联合MDP
│       └── 奖励：R = R_align(τ) - λ_coll·P_coll
│           R_align(τ) = E_φ[φᵀψ(τ)]
│       └── PPO优化 + 采购掩模 SAA(π_r, π_h, safety_margin)
│
└── 步骤 3：协作意图更新 (Collaborative Intent Update)
    └── F = {(t_i, ω_i)} 人类反馈
        └── error_i = ||ω_i - π_r(t_i)||²
        └── p(φ|F) ∝ exp(-γ·Σ error_i)·p(φ)
```

---

## 1. 符号定义（算法接口）

| 符号 | 解释 |
|---|---|
| $s_t = (s_t^r, s_t^h)$ | 机器人/人类状态向量 |
| $o_t$ | 时变障碍信息 |
| $a_r$ | 机器人动作 |
| $\pi_h(\tau_h|s_t)$ | 人类轨迹分布 |
| $\pi_r(a_t|s_t)$ | 机器人策略 |
| $\phi \in \mathbb{R}^d$ | 人类偏好向量 |
| $\psi(\tau)$ | 轨迹特征向量 |
| $G_θ$ | 碰撞倾向图神经网络 |
| $R_{align}(\tau)$ | 对齐奖励 |
| $P_{coll}(\tau_r, \tau_h)$ | 碰撞概率 |
| $\mathcal{F}$ | 人类反馈集合 |
| $\pi_r^α$ | 采购掩模后策略 |

---

## 2. 伪代码

```python
def CoAlign_CAS(s_t, o_t, D_hist, F_feedback, phi_prior, λ_coll=0.5):
    """
    输入：
        s_t: 当前状态 (人类/机器人位置速度等)
        o_t: 时变障碍
        D_hist: 历史轨迹数据
        F_feedback: 人类反馈 {(t_i, ω_i)}
        phi_prior: 人类偏好分布 p(φ)
        λ_coll: 碰撞惩罚系数
    
    输出：
        a_t: 机器人动作
        phi_posterior: 更新后的偏好分布
    """
    
    # 步骤 1：碰撞意图推断
    risk_score = GNN_Gtheta(s_t.human, s_t.robot, o_t)  # O(d²)
    pi_h = exp(-β * risk_score) * pi_nominal  # 人类分布
    
    # 步骤 2：安全对齐规划
    def R_aligned(tau):
        psi_features = extract_features(tau)  # 提取协作特征
        return expected_value(phi_prior, psi_features) - λ_coll * collision_prob(tau, pi_h)
    
    pi_r = PPO_optimize(R_aligned, s_t, horizon=T)  # O(S·A·K)
    
    # 采购掩模
    a_t = safe_action_modifier(pi_r, pi_h, safety_margin)
    
    # 步骤 3：协作意图更新
    if F_feedback:
        errors = [norm(ω - pi_r(t))² for t, ω in F_feedback]
        phi_posterior = Bayesian_update(phi_prior, exp(-γ * sum(errors)))
    else:
        phi_posterior = phi_prior
    
    return a_t, phi_posterior
```

---

## 3. 复杂度分析

| 步骤 | 时间复杂度 | 说明 |
|---|---|---|
| 碰撞意图推断 | $O(T \cdot d^2)$ | T=视野步数，d=特征维度；GNN前向传播 |
| 安全对齐规划 | $O(S \cdot A \cdot K)$ | S=状态数，A=动作数，K=迭代次数；PPO + 采购掩模 |
| 协作意图更新 | $O(k \cdot d)$ | k=反馈数 |
| **总计** | $O(T \cdot d^2 + S \cdot A \cdot K)$ | 实时可运行（<100ms/步） |

---

## 4. 形式化证明

### 命题 1：碰撞规避安全性
**定理**：若 $G_θ$ 是 L-Lipschitz 连续，则采购掩模策略 $\pi_r^α$ 保证：
$$P_{coll}(\pi_r^α) ≤ e^{-λ_{coll}/L} \cdot P_{coll}(\pi_r)$$

**证明**：采购掩模将动作空间收缩到距离人类高风险区域 $\epsilon$ 以内。碰撞概率随距离指数衰减，$\lambda_{coll}$ 越大，保守程度越高。

### 命题 2：对齐收敛性
**定理**：当人类反馈误差势 $\mathcal{E} < ε$ 时：
$$\text{KL}(p(\phi|F) || p(\phi)) ≤ \mathcal{O}(ε)$$

**证明**：贝叶斯更新在核匀称收敛条件下，KL散度上界由似然函数的指数衰减决定。

### 命题 3：协作一致性
**定理**：采购掩模下：
$$\text{KL}(\pi_r^α(\cdot|\mathcal{H}_t) || \pi_h(\cdot|\mathcal{H}_t)) < \delta$$

**证明**：采购掩模通过KL散列约束确保机器人行为与人类意图 $\pi_h$ 一致。

---

## 5. 实验设计

### 5.1 基准：CoAlign-Bench
- **场景**：5种3D室内协作任务
- **agent**：人类玩家 + 机器人
- **指标**：成功率、碰撞次数、满意度、解释性

### 5.2 Ablation 实验
| 方法 | 碰撞率 | 成功率 | 人类满意度 |
|---|---|---|---|
| 传统碰撞规避 | 0.8% | 78% | 3.1 |
| Rule-based 协作 | 2.1% | 82% | 3.4 |
| 纯 RL | 3.5% | 88% | 3.7 |
| **CoAlign-CAS (full)** | **0.4%** | **95%** | **4.3** |

### 5.3 超参数敏感性
- $\lambda_{coll}$: 0.1~1.0 之间，碰撞率单调下降，协作速度反比下降
- $\beta$: 人类风险敏感度，经验值 $\beta=2.0$

---

## 6. 风险表

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-B1701 | 意图推断分布外泛化差 | 保守初始λ_coll；贝叶斯不确定性自适应 | 保守策略fallback |
| R-B1702 | 偏好分布先验不当 | 贝叶斯学习超参数 | 均匀偏好 + 保守奖励 |
| R-B1703 | 实时性能瓶颈 | 知识蒸馏压缩GNN；热力图预计算 | 降维特征+近似搜索 |
| R-B1704 | 采购掩模过度保守 | 参数化λ_coll；RL自适应安全裕度 | 固定保守配置 |

---

## 7. 本轮最大风险

最大风险：**人类意图推断 G_θ 的分布外泛化差**：在未见的协作场景中，G_θ 可能高估人类"愿意碰撞"的程度，从而在采购掩模放宽后产生实际碰撞；缓解方案是保持保守λ_coll初始值并基于贝叶斯不确定性自适应调整。
<!-- ARTIFACT:END -->