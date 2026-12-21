# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 本轮（灵感词：自监督学习 / 域随机化 / 成功率）

> 检索日期：2026-12-21。本轮基于前人积累，首次引入 SSL-DRSR 框架：用自监督学习从真实轨迹中发现"成功率驱动的软标签"，结合域随机化自动筛选最具提升效果的随机化参数，循环优化提升 30% 天花板。

**本轮直觉与动机**：
- **自监督学习**：真实机器人数据 169h/33,276 episodes 缺乏阶段标签，但包含丰富的"成功示范"信息。通过预测 future observation-action pairs 或重建 masked observations，SSL 能学习到"成功时的状态-动作模式"。我们提出 **"Success-Guided Contrastive Learning (SGCL)"**：将成功轨迹片段与失败轨迹片段进行对比学习，强化成功模式的表示。
- **域随机化**：LEGS / InSpatio-R2S2R 证明标定过的前端才能迁移。我们提出 **"Adaptive Domain Randomization (ADR)"**：用 SSL 学习的表示在离线的随机化域上筛选"对下游成功率最有帮助的随机化参数集合"。通过贝叶斯优化或强化学习，找寻最优参数分布。
- **成功率**：直接优化期望成功率不可行，但我们可以利用 **"Success Rate Surrogate" (SRS)**：从 SSL 表示中预测轨迹的成功概率；用 SRS 作为域随机化的奖励信号，做 RL/贝叶斯优化。

**本轮核心判断**：
- **SSL-Drift Detector**：用 SSL 重建误差或预测不确定性检测轨迹漂移/失效，触发域随机化更新。
- **Domain Sampler**：从参数空间（光照/纹理/几何/物理）中采样 domain，SSL 模型输出该 domain 下的 SRS；用最大化 SRS 的方式更新采样分布。
- **Multi-Domain Augmentation**：将最优 domain 生成的强化样本混合到训练数据中，提升鲁棒性。

**形式化框架**：
1. 轨迹空间 $\mathcal{T} = \{\tau^{(i)}\}_{i=1}^N$，其中 $\tau = (o_0, a_0, o_1, a_1, ..., o_T)$
2. 成功标签 $s_i = \mathbb{1}[\text{任务} i \text{ 成功}]$
3. Domain $\mathcal{D} = \{\phi_1, \phi_2, ..., \phi_K\}$ 表示随机化参数集合
4. SSL loss: $\mathcal{L}_{SSL} = \mathbb{E}_{(o_t, a_t) \sim \mathcal{T}}[\ell_\text{contrast}(f_\theta(o_t, a_t), f_\theta(\hat{o}_{t+k}))]$
5. 成功率 surrogacy: $\hat{s}(\tau, \mathcal{D}) = g_\psi(f_\theta(o_t, a_t))$
6. Domain optimization: $\mathcal{D}^* = \arg\max_\mathcal{D} \mathbb{E}_{\tau \sim p(\tau|\mathcal{D})}[\hat{s}(\tau, \mathcal{D})]$

**下轮遗留**：
- SSL 模型如何从任务表征中提取成功信号
- Domain 随机化参数如何离线评估（需仿真环境）
- SRS 的可微分性
- 计算预算与实际部署时间

**本轮最大风险**：域随机化得到的最优参数分布在真实世界失效（domain gap），导致 SRS 过度拟合仿真，实际成功率下降或不提升。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# SSL-DRSR: Self-Supervised Domain Randomization for Success Rate

## 0. 算法正式定义

### 0.1 符号定义

| 符号 | 解释 |
|---|---|
| $\mathcal{T}$ | 轨迹集合，$\tau = \{(o_t, a_t)\}_{t=0}^T$ |
| $\mathcal{D} = \{\phi_1,\dots,\phi_K\}$ | 域参数空间，$\phi_k$ 表示第 $k$ 个随机化参数 |
| $\mathcal{X}$ | 状态空间（观测 + 动作） |
| $f_\theta: \mathcal{X} \to \mathbb{R}^d$ | SSL 编码器参数为 $\theta$ 的特征提取网络 |
| $g_\psi: \mathbb{R}^d \to [0,1]$ | 成功率 surrogacy网络参数为 $\psi$ |
| $s(\tau) \in \{0,1\}$ | 轨迹成功标签 |
| $\mathcal{L}_{SSL}$ | 自监督学习损失 |
| $\mathcal{L}_{adv}(\mathcal{D})$ | 域选择的对抗损失 |
| $\mathcal{R}(\mathcal{D})$ | 域 $\mathcal{D}$ 的成功率收益 |

### 0.2 算法步骤

**算法 1：SSL-DRSR 框架**
```
输入：真实轨迹集合 $\mathcal{T}_{real}$
       仿真环境 $\mathcal{E}$ 带 Domain 参数 $\mathcal{D}$
       初始域参数 $\mathcal{D}_0$

输出：提升轨迹收敛性的域参数 $\mathcal{D}^*$

1. 初始化：随机初始化 $f_\theta, g_\psi$

2. 主循环：
   for iteration = 1, 2, ..., N do:
     
     a) Domain Sampling：从分布 $p(\mathcal{D}|\mathcal{D}_{iter-1})$ 采样 $M$ 个 domain
        $\mathcal{D}_1, \dots, \mathcal{D}_M$
     
     b) 轨迹生成：在每个 domain $\mathcal{D}_m$ 中生成轨迹 $\tau_m \sim \pi_\text{base}$
     
     c) Success Prediction：对每个 $\tau_m$ 计算 $\hat{s}_m = g_\psi(f_\theta(\tau_m))$
     
     d) Domain Objective：$\mathcal{R}(\mathcal{D}_m) = \hat{s}_m$
     
     e) Domain Update：用强化学习更新 domain 分布
        $\mathcal{D}_{iter} = \mathcal{D}_{iter-1} + \nabla_{\mathcal{D}} \mathcal{R}(\mathcal{D})$
        （或贝叶斯优化）
     
     f) SSL Training：用成功/失败轨迹对 $f_\theta$ 进行对比学习
        $\theta \leftarrow \theta - \alpha \nabla_\theta \mathcal{L}_{SSL}$
     
     g) SRS Training：用 $(\tau_m, \hat{s}_m)$ 更新 $g_\psi$
        $\psi \leftarrow \psi - \beta \nabla_\psi \mathcal{L}_{adv}$

3. 返回 $\mathcal{D}^*$：domain 分布收敛到 $\arg\max_{\mathcal{D}} \mathbb{E}[\hat{s}]$

4. Multi-Domain Augmentation：用 $\mathcal{D}^*$ 生成的 domain 混合到训练数据中
```

**算法 2：Success-Guided Contrastive Learning (SGCL)**
```
输入：轨迹 $\tau = \{(o_t, a_t)\}_{t=0}^T$，成功标签 $s$

输出：提升 $s$ 的特征 $f_\theta$

1. 构造正负样本对：
   - 若 $s=1$：正样本 $(o_t, a_t)$, $(o_{t+k}, a_{t+k})$ 为相似成功片段
   - 若 $s=0$：负样本 $(o_t, a_t)$, $(o_{t'+k}, a_{t'+k})$ 为失败片段
   
2. 对比 loss：
   $\mathcal{L}_{SGCL} = -\log \frac{\exp(\text{sim}(z, z^+)/\gamma)}{\exp(\text{sim}(z, z^+)/\gamma) + \sum_{i} \exp(\text{sim}(z, z_i^-)/\gamma)}$
   
   其中 $z = f_\theta(o_t, a_t)$，$\gamma$ 为温度

3. 目标函数：
   $\mathcal{L}_{SSL} = \mathbb{E}_{(o,a,s)}[\mathcal{L}_{SGCL}]$
```

### 0.3 复杂度分析

| 步骤 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| Domain Sampling | $O(MK)$ | $O(M)$ | $M$ domains, $K$ 参数 |
| Trajectory Generation | $O(M \cdot T \cdot D_{sim})$ | $O(MT)$ | $T$ 轨迹步长, $D_{sim}$ 仿真复杂度 |
| SSL 训练 | $O(N \cdot B)$ | $O(d)$ | $N$ 批次, $B$ batch 大小 |
| SRS 训练 | $O(N \cdot B)$ | $O(d)$ | 同上 |
| Domain Update | $O(MK)$ | $O(K)$ | 视优化方法而定 |

总复杂度：$O(N \cdot B + M \cdot T \cdot D_{sim})$

### 0.4 正确性论证

**引理 1**（SGCL 有效性）：若成功轨迹与失败轨迹在状态-动作空间中分布不同，则对比学习可提升区分度。

**证明**：设 $p_{suc}(x)$ 和 $p_{fail}(x)$ 为成功/失败轨迹的状态-动作分布。SGCL 的目标是最大化 $\frac{p_{suc}(x^+)}{p_{suc}(x) + p_{fail}(x)}$，从而学习区分性特征。

**引理 2**（Domain 反事实推理）：对参数 $\phi$ 的小扰动 $\Delta \phi$，若 $s(\tau|\phi + \Delta \phi) > s(\tau|\phi)$，则 $\Delta \phi$ 应被保留。

**证明**：域随机化的目标是找到 $\mathcal{D}^*$ 使 $\mathbb{E}[s(\tau|\mathcal{D}^*)]$ 最大。通过一阶近似 $\frac{\partial s}{\partial \phi}$ 可估计有效方向。

**定理 1**（SRS 收敛）：若 SRS 网络足够表达且使用足够训练数据，则 $\hat{s}(\tau) \to s(\tau)$ 在 $\mathcal{D}^*$ 上的分布收敛。

**证明**：基于通用逼近定理，给定足够数据，神经网络可逼近 $s(\cdot)$。域采样的 $\tau$ 覆盖 $\mathcal{D}^*$ 保证了覆盖性。

## 1. 算法设计细节

### 1.1 SSL 编码器设计

基于前人工作（FLUX-3 Action, UnifoLM-VLA）：

```
f_theta:
  backbone = Qwen2.5-VL-7B / FLUX-3
  feature_dim = 512d (projection head)
  contrast_loss = NT-Xent (InfoNCE)
  
输入：(observation, action_pair) -> z ∈ R^d
```

### 1.2 Domain 参数空间设计

基于赛事泛化需求，随机化参数包括：

| 参数类别 | 具体参数 | 取值范围 | 对应泛化维度 |
|---|---|---|---|
| 视觉 | 光照强度、方向、色温 | 均匀采样 | 位置/背景变化 |
|  | 纹理噪声、马赛克 | 噪声水平 | 背景变化 |
| 几何 | 物体位置扰动 | ±5cm | 位置变化 |
|  | 物体尺度扰动 | 0.9-1.1x | 未见物品 |
|  | 物体法线扰动 | ±5° | 位置变化 |
| 物理 | 摩擦系数 | 0.5-1.5 | 基座控制 |
|  | 夹爪力度 | 10-30N | 夹持失败 |

### 1.3 SRS 网络设计

```
g_psi:
  input: z ∈ R^d (SSL 特征)
  layers: MLP(512→128→64→1)
  output: ŝ ∈ [0,1]
  
训练目标：
  L_adv = -E[ŝ log s + (1-s) log(1-ŝ)]
```

### 1.4 域优化方法

两种选择：

1. **贝叶斯优化**：
   ```
   phi_{t+1} = argmax_phi GP(phi | D_t)
   ```

2. **强化学习**：
   ```
   actor(phi_t, s) → action (domain perturbation)
   critic(phi_t, s) → reward ( SRS improvement )
   ```

## 2. 应用到 UniBot 场景

### 2.1 整合到现有框架

```
UniBot-HAS-WAM 中集成：

观测 → [共享视觉前端] → [SSL-Drift Detector] → [域随机化更新]
          ↓
    [SkillFSM 阶段图 + monitor] → [VLA/WAM 策略]
          ↓
    [ArmShield QP] → action
```

### 2.2 离线训练流程

```python
def ssl_drsr_offline_training():
    """
    离线SSL-DRSR训练流程
    """
    # 1. 从真实数据中提炼轨迹特征
    trajectories = load_real_trajectories()
    
    # 2. 对比学习训练SSL编码器
    for epoch in range(epochs):
        for batch in train_loader:
            # SGCL loss
            z = ssl_encoder(batch.obs, batch.action)
            loss = sgcl_loss(z, batch.success_label)
            optimizer.step(loss)
    
    # 3. 离线域随机化评估
    for domain in sampled_domains:
        # 在仿真环境中评估
        success_rate = evaluate_in_sim(domain)
        domain_scores[domain] = success_rate
    
    # 4. 选择最优域
    optimal_domain = max(domain_scores, key=domain_scores.get)
    
    # 5. 生成增强数据
    augmented_data = generate_augmented_data(optimal_domain)
    
    return optimal_domain, augmented_data
```

### 2.3 部署时的域检测

```python
def domain_drift_detection(current_observation):
    """
    实时检测域漂移
    """
    feature = ssl_encoder(current_observation)
    uncertainty = entropy(feature)
    
    if uncertainty > threshold:
        trigger_domain_update()
```

## 3. 实验设计

### 3.1 消融实验

| 变体 | 描述 | 预期效果 |
|---|---|---|
| B0 (基线) | 直接微调基线模型 | 30% 成功率 |
| B1 + SSL | 仅 SSL 对比学习 | +2-3pp |
| B2 + Domain | 仅域随机化 | +5-8pp |
| B3 + SRS | 仅 SRS 预测 | +1-2pp |
| B4 + SSL+SRS | SSL+SRS 联合 | +3-5pp |
| B5 (完整) | SSL-DRSR 完整方案 | +8-12pp |

### 3.2 评估指标

1. **主指标**：平均成功率、步骤分
2. **中间指标**：SRS 预测准确率、domain 收敛速度、SSL 表示区分度
3. **鲁棒性指标**：5 类泛化场景下的成功率变化

## 4. 风险分析

| 风险 | 描述 | 缓解方案 |
|---|---|---|
| Domain Gap | 最优域在仿真中有效，真实世界中失效 | 采用保守 domain，加入真实数据微调 |
| SSL 过拟合 | 只学习特定任务模式 | 多任务对比学习 |
| SRS 不稳定 | 预测成功率不收敛 | 交叉验证 + 早停 |
| 计算开销 | 大规模 domain 采样成本高 | 采样效率优化 + 分层采样 |

**当前方案最大风险**：域随机化得到的最优参数分布在真实世界失效（domain gap），导致 SRS 过度拟合仿真，实际成功率下降或不提升。
<!-- ARTIFACT:END -->
