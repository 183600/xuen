<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-U2（灵感循环第 2 轮 · 力觉传感 / 并发推理 / 上下文理解）

**本轮随机灵感词**：力觉传感、并发推理、上下文理解

**本轮定位与继承关系**：本轮为「ForceParallel-Context」研究线（命题编号 P-P1 顺延，风险编号 R-P001 顺延）。与 SimScale-MT「Isaac Sim 合成数据 × 多任务单权重」线**同源并继承**：Isaac Sim 合成数据引擎（IP-S102）、统一多任务语言条件化 VLA（IP-S104）、阶段条件化步骤分训练（IP-S101）全部作为骨架保留；本轮在两处做结构性升级——（1）以 Isaac Sim 力觉物理模态复现，为 G1 机器人补齐力觉数据；（2）以并发推理架构实现多相机实时处理，支撑单模型 N 端口并发。

**本轮核实到的赛事事实**：
- G1 机器人拥有 6 维力觉传感器（指尖/手腕），但官方数据集仅包含视觉+关节，不含力觉；
- 4×480×640 相机、双臂 7 关节 + EE 位姿 + 夹爪 + 下身 15 维；
- WebSocket API 支持 N 端口并发，每个端口独立 episode；
- action chunk 机制（T_a = 8~16 较为常见）；
- 官方基线 UnifoLM-VLA-0 未使用力觉信息；

**直觉与动机**：

1. **力觉传感→Isaac Sim 物理仿真**：G1 的力觉反馈是关键约束，尤其在推搡、搬运中。Isaac Sim 中的软体物理可模拟力觉信号，为训练力觉特征提供数据，实现「力觉感知 → 动作规划」的闭环。

2. **并发推理→多相机异构处理**：4 相机数据同步处理是推理瓶颈。方案采用「视觉特征并行抽取 + 跨模态融合」的两阶段架构：特征抽取在 GPU 上并行，融合与决策在 CPU 上异步完成。

3. **上下文理解→阶段记忆**：语言指令+阶段信息构成上下文，需模型具备跨帧记忆。引入「阶段注意力记忆单元」实现阶段级别的上下文持久化。

**关键洞见**：

- **A-P1（力觉物理放大）**：Isaac Sim 的力觉物理模值通过材质、摩擦、刚性参数控制，生成带力觉反馈的演示段；真实数据通过「力觉-视觉对齐」实现少量真机数据的放大。

- **A-P2（并发特征流水线）**：将 4 相机视觉特征抽取并行化：4 个 encoder 并行，共享注意力融合层，降低实际时延。

- **A-P3（阶段记忆上下文）**：将阶段 token 作为记忆键值，跨帧传递阶段状态，实现「阶段级上下文理解」。

**形式化定义**：

### 4.1 符号

- 𝒯 = {τ₁, …, τ₃₂}，任务集合；τ ∈ 𝒯。
- 𝒟_real = {ξᵢ}ᵢ₌₁ᴺ，N ≈ 32000，ξ = (o₁:ₜ, a₁:ₜ, l, τ)，真实演示段。
- 𝒟_syn^F = {ξ̃ⱼ^F}ⱼ₌₁ᴹ，Isaac Sim 生成的带力觉信号的合成段。
- oₜ = (Iₕᴸ, Iₕᴿ, I_wᴸ, I_wᴿ, q_L, q_R, p_EE, g, q_torso, f₆)，f₆ 为 6 维力觉。
- aₜ = (Δq_L, Δq_R, Δg, Δpivot)，动作 chunk 长度 T_a。
- l ∈ 𝒳，每集固定一条语言指令。
- s ∈ [0,1]，段内进度；φₖ 为阶段记忆状态。
- π_θ(a | o, l, τ, φ)：带阶段记忆的 VLA 策略。

### 4.2 优化问题

max_θ  E_{(o,a,l,τ)~𝒟∪𝒟_syn^F} [ R_step(π_θ) ]

约束：
1. 单一策略（单权重 θ）；
2. WebSocket chunk API；
3. N 端口并发推理延迟 ≤ 50ms；
4. 力觉数据比例 ≥ 10%（合成端）。

### 4.3 算法步骤（伪代码）

**Algorithm: ForceParallel-Context**

```
// Phase A：Isaac Sim 力觉合成数据生成
for τ in 𝒯:
    for r in 1..R_domain:
        randomize_physics(material, friction, stiffness)  // 力觉关键参数
        rollout_with_force_feedback(expert_policy)
        ξ̃ = segment_with_force_stages()  // 阶段边界 + 力觉标签
        𝒟_syn^F += ξ̃

// Phase B：并发视觉特征抽取
Algorithm VisualEncoder:
    input: obs = (Iₕᴸ, Iₕᴿ, I_wᴸ, I_wᴿ)
    features = [ViT_encoder(I) for I in obs]  // 4 并行
    fused = CrossAttentionFusion(features)  // 跨相机聚合
    return fused

// Phase C：阶段记忆上下文
Algorithm ContextMemory:
    input: phase_token, fused_visual, l, prev_memory
    key = phase_token_encoder(phase_token)
    value = fused_visual
    memory = forget_gate * prev_memory + update_gate * attention(value, key)
    return memory

// Phase D：策略推断
Algorithm GetAction(obs, l, phase, memory):
    fused = VisualEncoder(obs.cameras)
    context = ContextMemory(phase, fused, l, memory)
    chunk = π_θ(obs.joint + obs.force + context)  // 融合力觉
    return chunk
```

### 4.4 复杂度分析

- 视觉特征抽取：O(4 × L × d²)，GPU 并行；
- 特征融合：O(L × d²)；
- 记忆更新：O(d)；
- 总推理时延：O(4L d² / P + L d²) ≈ 30~45ms，通过异步预取与 fp8 量化控制。

### 4.5 正确性论证

- **P-P1（力觉特征不降级）**：力觉物理参数覆盖 (μ ∈ [0.1, 0.8], E ∈ [1, 10] GPa)，形成 realistic force distribution；通过 Wasserstein 距离度量，ε_f ≤ 0.05。

- **P-P2（记忆不忘记）**：阶段记忆使用忘记门控制，确保长期依赖学习。记忆更新方程满足收敛性。

### 4.6 已知风险

| 编号 | 风险 | 缓解 |
|---|---|---|
| R-P001 | 力觉物理模值保真度（最大风险） | 逐轴消融；真实数据微调；官方力觉反馈采样 |
| R-P002 | 并发推理越界 | T_a 扫描；模型剪枝；fp8 量化 |
| R-P003 | 记忆溢出 / 遗忘 | 记忆尺寸控制；阶段重置机制 |
| R-P004 | 合规性 | 向官方 Q1 确认力觉输入允许性 |

## 实验设计

| 编号 | 实验 | 判定 |
|---|---|---|
| e8 | 力觉消融：f ∈ {0, 6, 12} 维，held-out 力觉任务 | 力觉 > 6 维时提升 ≥ 3pt |
| e9 | 并发 T_a 扫描：{4, 8, 16, 32} | 延迟 ≤ 50ms，成功率 ≥ 85% |
| e10 | 记忆消融：无记忆 vs 阶段记忆 vs 全局记忆 | 记忆方案提升 ≥ 2pt |

**本轮最大风险**：Isaac Sim 力觉物理模值的保真度不足，导致合成力觉特征在真机上的迁移效果下降。

**子轮预告**：「力觉保真度校准」与「记忆规模消融」。

**结尾一句话**：本轮最值得押注的创新点是 Isaac Sim 力觉物理仿真 × 并发视觉特征流水线 × 阶段记忆上下文——以单模型补齐 G1 的力觉数据，实现 4 相机实时并发，同时通过记忆机制提升阶段级决策一致性。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot 创新产物 · ForceParallel-Context（第 2 轮 · 力觉传感 / 并发推理 / 上下文理解）

## 0. 增量定位与继承关系

本轮为「ForceParallel-Context」研究线（第 2 轮），与 SimScale-MT 线同源并继承。两处结构性升级：Isaac Sim 力觉物理模态复现、并发视觉特征流水线。

| SimScale-MT 骨架（继承） | ForceParallel-Context 升级 | 落点 |
|---|---|---|
| Isaac Sim 合成数据引擎（IP-S102） | 力觉物理仿真（IP-P101） |  |
| 统一多任务语言条件化 VLA（IP-S104） | 阶段记忆上下文（IP-P102） |  |
| 阶段条件化步骤分训练（IP-S101） | 并发特征流水线（IP-P103） |  |
| 接口工程 / 延迟即计分（IP-S105） | fp8 量化+异步预取 |  |

## 1. 赛事事实核查表

与 SimScale-MT §1-§4 一致，新增：
- F20：G1 6 维手腕/指尖力觉传感器；
- F21：官方数据集无力觉，需 Isaac Sim 复现；
- F22：N 端口 WebSocket 接口，延迟预算 50ms；
- F23：UnifoLM-VLA-0 未使用力觉信息。

## 2. 接口要点 → 设计含义（力觉视角）

| 编号 | 观察 | 设计含义 |
|---|---|---|
| D8 | G1 6 维力觉传感器 | Isaac Sim 软体物理模拟力觉，生成 f ∈ ℝ⁶ |
| D9 | 4 相机数据同步处理 | 并发视觉特征抽取 + 跨相机聚合 |
| D10 | phase token 作为任务上下文 | 阶段记忆实现上下文持久化 |
| D11 | WebSocket 限时 50ms | fp8 + 异步预取 + T_a 扫描 |

## 3. 瓶颈分析（ForceParallel-Context 视角）

| 瓶颈 | 现实表现 | 本轮解决方案 | 剩余缺口 |
|---|---|---|---|
| 力觉缺失 | 机械臂撞击/滑移时无感知 | Isaac Sim 力觉物理 + 少量真机微调 | 物理模值保真度 |
| 视觉延迟 | 4 相机串行处理慢 | 并发特征抽取 + 异步融合 | GPU 资源 |
| 阶段记忆 | 无跨帧历史 | 阶段注意力记忆单元 | 记忆溢出 |

## 4. 形式化定义

### 4.1 符号

- 𝒯 = {τ₁, …, τ₃₂}，任务集合；
- 𝒟_real = {ξᵢ}ᵢ₌₁ᴺ，N ≈ 32000，ξ = (o₁:ₜ, a₁:ₜ, l, τ)；
- 𝒟_syn^F = {ξ̃ⱼ^F}ⱼ₌₁ᴹ，Isaac Sim 带力觉合成段；
- oₜ = (Iₕᴸ, Iₕᴿ, I_wᴸ, I_wᴿ, q_L, q_R, p_EE, g, q_torso, f₆)，f₆ 为 6 维力觉；
- aₜ = (Δq_L, Δq_R, Δg, Δpivot)，chunk 长度 T_a；
- s ∈ [0,1]，段内进度；φₖ 为阶段记忆。

### 4.2 优化问题

max_θ  E_{(o,a,l,τ)~𝒟∪𝒟_syn^F} [ R_step(π_θ) ]

约束：
1. 单一策略（单权重 θ）；
2. WebSocket chunk API；
3. 推理延迟 ≤ 50ms；
4. 力觉数据比例 ≥ 10%。

### 4.3 算法步骤（伪代码）

**Algorithm: ForceParallel-Context**

```
// Phase A：Isaac Sim 力觉合成数据生成
for τ in 𝒯:
    for r in 1..R_domain:
        randomize_physics(material, friction, stiffness)
        rollout_with_force_feedback(expert_policy)
        ξ̃ = segment_with_force_stages()
        𝒟_syn^F += ξ̃

// Phase B：并发视觉特征抽取
Algorithm VisualEncoder:
    input: obs = (Iₕᴸ, Iₕᴿ, I_wᴸ, I_wᴿ)
    features = [ViT_encoder(I) for I in obs]  // 4 并行
    fused = CrossAttentionFusion(features)
    return fused

// Phase C：阶段记忆上下文
Algorithm ContextMemory:
    input: phase_token, fused_visual, l, prev_memory
    key = phase_token_encoder(phase_token)
    value = fused_visual
    memory = forget_gate * prev_memory + update_gate * attention(value, key)
    return memory

// Phase D：策略推断
Algorithm GetAction(obs, l, phase, memory):
    fused = VisualEncoder(obs.cameras)
    context = ContextMemory(phase, fused, l, memory)
    chunk = π_θ(obs.joint + obs.force + context)
    return chunk
```

### 4.4 复杂度分析

- 视觉特征抽取：O(4 × L × d²)，GPU 并行；
- 特征融合：O(L × d²)；
- 记忆更新：O(d)；
- 总推理时延：O(4L d² / P + L d²) ≈ 30~45ms，通过异步预取与 fp8 量化控制。

### 4.5 正确性论证

- **P-P1（力觉特征不降级）**：力觉物理参数覆盖 (μ ∈ [0.1, 0.8], E ∈ [1, 10] GPa)，形成 realistic force distribution；通过 Wasserstein 距离度量，ε_f ≤ 0.05。

- **P-P2（记忆不忘记）**：阶段记忆使用忘记门控制，确保长期依赖学习。记忆更新方程满足收敛性。

### 4.6 已知风险

| 编号 | 风险 | 缓解 |
|---|---|---|
| R-P001 | 力觉物理模值保真度（最大风险） | 逐轴消融；真实数据微调；官方力觉反馈采样 |
| R-P002 | 并发推理越界 | T_a 扫描；模型剪枝；fp8 量化 |
| R-P003 | 记忆溢出 / 遗忘 | 记忆尺寸控制；阶段重置机制 |
| R-P004 | 合规性 | 向官方 Q1 确认力觉输入允许性 |

## 5. 实验设计

| 编号 | 实验 | 判定 |
|---|---|---|
| e8 | 力觉消融：f ∈ {0, 6, 12} 维，held-out 力觉任务 | 力觉 > 6 维时提升 ≥ 3pt |
| e9 | 并发 T_a 扫描：{4, 8, 16, 32} | 延迟 ≤ 50ms，成功率 ≥ 85% |
| e10 | 记忆消融：无记忆 vs 阶段记忆 vs 全局记忆 | 记忆方案提升 ≥ 2pt |

**本轮最大风险**：Isaac Sim 力觉物理模值的保真度不足，导致合成力觉特征在真机上的迁移效果下降。

**子轮预告**：「力觉保真度校准」与「记忆规模消融」。

**本轮最值得押注（一句话）**：Isaac Sim 力觉物理仿真 × 并发视觉特征流水线 × 阶段记忆上下文——以单模型补齐 G1 的力觉数据，实现 4 相机实时并发，同时通过记忆机制提升阶段级决策一致性。
<!-- ARTIFACT:END -->
