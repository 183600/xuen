# 玄 · 

> 本文件由 xuen 维护：「想法区」「产物区」跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-B16（灵感循环 · 并发推理 / 双足机器人 / 仿真到现实） · 迭代轮 2

**本轮随机灵感词**：机械臂抓取、创新点提炼、人机协作

## 直觉与动机（基于Iter1的迭代思考）

### 1. IP-B1607 v2：不确定性感知的分解式抓取规划

**直觉**：Iter1的库检索+QP再规划在时延边缘不稳定，且对物体参数预测偏差敏感。人机协作场景下，人类往往会在抓取失败时给出修正反馈，规划器应主动感知自身不确定性而非盲目执行。

**改进**：
- **不确定性编码**：VisionEncoder输出(not仅有)θ_pred=(m,l,CoM,Σ_pred)，Σ_pred为物理参数预测协方差
- **概率检索**：τ* = Retrieve(FeaturesDB, features, Σ_pred) 返回Top-K候选而非单一最匹配
- **学习细化**：τ_local = RefineNet(τ*, Σ_pred) 用轻量MLP进行轨迹微调，绕过QP在复杂约束下的收敛慢
- **阈值阻断**：当||Σ_pred|| > 阈值时，触发‘原子级重规划’而非整轨迹QP，保证时延上界

**形式化**：
- 物体参数预测：θ_pred = f_vision(obs_visual) → (m, l, CoM, Σ_pred)
- 概率检索：τ* = Argmax_{τ∈T_library} P(τ|θ_pred) 其中P包含协方差加权项
- 学习细化：τ_local = R_φ(τ*, Σ_pred)，R_φ为1-2层MLP，||τ_local - τ*|| < ε
- 适应性阈值：if tr(Σ_pred) > γ, then τ_local ← AtomReplan(s_curr)

**创新动机**：把‘物体参数适应性’从‘库匹配’转为‘不确定性加权匹配+学习细化’，在Sim2Real跨物体场景中既保留了0-shot特性，又对抗了参数偏差带来的负迁移。

### 2. IP-B1608 v2：层次化不确定性配置映射

**直觉**：Iter1的二分类器在稀疏区域不可靠，且未明确表达‘程度’。人机协作中，人类往往会说‘有点更左一点’或‘这重一些我能hold’，这需要可行性的连续评估而非二值判断。

**改进**：
- **层次化配置向量**：c = (s_scale, p_pos, o_att, k_stiffness) → c_hier = (s_scale, p_region, o_att, k_stiffness) 其中p_region为空间网格编码
- **可行性评分器**：g: ℝ^64 → [0,1] × [0,1] 输出[0,1]可行概率和不确定性幅度
- **主动查询循环**：当g的不确定性幅度超过阈值时，触发‘真实采样-反馈-更新’闭环
- **层次化检索**：先在粗粒度尺度s_scale上检索可行域，再在细粒度p_pos/o_att上精细化搜索

**形式化**：
- 配置嵌入：φ_hier(c_hier) ∈ ℝ^64
- 可行性评分：g(φ) = (σ, u) ∈ [0,1] × [0,1] 其中σ=可行概率，u=不确定性幅度
- 主动查询：if u > γ, then CollectRealSample(c), UpdateClassifier(g)
- 层次化策略：π(c) = π_coarse(s_scale) → π_fine(p_pos, o_att | s_scale)

**创新动机**：从‘可行/不可行’升级为‘可行概率+不确定性度量’，并引入主动学习循环，显著提升在未见配置上的鲁棒性，同时符合人机协作中‘逐步修正’的自然交互模式。

### 3. IP-B1609 v2：双通道记忆与蒸馏机制

**直觉**：Iter1的GRU记忆在轮次增长中易腐化，且未明确区分‘即时反馈’与‘长期经验’。人机协作中，人类的反馈往往是稀疏的关键修正（如‘别那么用力’），而非每轮都有明确指令。

**改进**：
- **双通道结构**：M = (ST_M, LT_M)
  - 短期记忆ST_M：LRU维护最近K轮的(feedback, reward, success)元组，用于即时适应
  - 长期记忆LT_M：通过‘记忆蒸馏’从历史成功模式中提取不变规律，维度较小(固定N条目)
- **记忆蒸馏**：每N轮，对ST_M进行K-means聚类，提取聚类中心作为LT_M的新条目；旧条目根据访问频率指数衰减
- **人机协作接口**：当检测到人类意图token（手势/语音），将其编码为特殊memory token，注入Cross-Attention的K/V通道，作为‘外部先验’而非直接的action修正
- **遗忘机制**：重要性衰减函数：Importance(m_i) = success_i × recency_i，低重要性条目自动淘汰

**形式化**：
- 短期更新：ST_M = LRU_Insert(ST_M, (feedback_t, reward_t, success_t), K)
- 蒸馏更新：每N轮，LT_M ← ClusterCenter(ST_M) ∪ {重要旧条目} × decay
- 注入注意力：Attention(..., K_memory=LT_M ∪ ST_M_token, ...) 其中ST_M_token编码了人类意图
- 记忆选择：π_adapt(s, M) = π_base(s) + α_t·Δ(ST_M) + β_t·Δ(LT_M)，α_t+β_t=1, 随t增长β_t单调递增

**创新动机**：双通道结构显式区分了‘即时适应’与‘长期经验’，人机协作接口的引入让记忆模块不仅能从过往任务中学习，还能实时接收人类指令，有效缓解了记忆腐化风险。

## 形式化提议（迭代迭代后）

**定义 1（不确定性感知分解式抓取）**：
```
Grab(s, obs_visual) = RefineNet(τ_fused, Σ_pred)
其中：
- θ_pred, Σ_pred = f_vision(obs_visual) → (m, l, CoM, Σ_pred)  # 协方差输出
- τ* = ProbRetrieve(FeaturesDB, features, Σ_pred)  # Top-K概率检索
- RefineNet: 轨迹轻量微调网络，输出τ_local
- 自适应阈值控制：if tr(Σ_pred) > γ, 则触发原子级重规划
```

**定义 2（层次化配置映射）**：
```
FeasibleScore(c) = (σ, u) = g(φ_hier(c_hier)) ∈ [0,1] × [0,1]
其中：
- c_hier = (s_scale, p_region, o_att, k_stiffness)  # 分层配置向量
- φ_hier: 配置→分层嵌入
- g: 嵌入→(可行概率, 不确定性幅度)
- 主动查询：if u > γ, 则触发Real采样-闭环更新
```

**定义 3（双通道记忆增强规划）**：
```
π_feedback(s, M_{ST,LT}) = π_base(s) + α_t·Δ(ST_M) + β_t·Δ(LT_M)
其中：
- M_ST = LRU_Insert(M_ST, (feedback_t, reward_t, success_t), K)  # 短期记忆更新
- M_LT = ClusterCenter(M_ST) ∪ decay(M_LT) 每N轮蒸馏一次  # 长期记忆蒸馏
- α_t = 1 - tanh(t/τ), β_t = tanh(t/τ), γ_t = 1 - α_t - β_t  # 动态权重
- 人机协作注入：当人类意图tokenτ_human存在时，
  K_memory ← LT_M ∪ {Encode(τ_human)}，作为Cross-Attention的外部先验
```

**定理 2（双通道记忆容量界）**：
LT_M维度固定为N条目，每条目重要性Importance(m) = success × recency。
若任务序列长度为T，则记忆相似度衰减率ρ = O(N/T)，
当T → ∞时，LT_M的有效容量饱和，但ST_M始终保持最近K轮的即时适应能力。

## 4. 复杂度分析

| 模块 | 耗时 | 硬件 | 备注 |
|---|---|---|---|
| 特征编码 + 不确定性输出 | 2-5ms | GPU/CPU | 3轴并行，额外0.5ms输出Σ_pred |
| 概率检索 (Top-K FAISS) | 2-3ms | GPU | 比单一检索慢1.5x，但提供鲁棒性 |
| RefineNet (1-2层MLP) | 1-2ms | GPU | 替代QP，确保时延上界 |
| 层次化配置检索 | 3-4ms | GPU | 两阶段检索，粗+细 |
| 可行性评分器 | 1ms | GPU | 输出[0,1]×[0,1]而非{0,1} |
| 双通道记忆融合 | 3-5ms | CPU | ST_M局部，LT_M全局，蒸馏开销每N轮 |
| 总计 | 35-55ms | GPU+CPU | 新增不确定性/记忆模块 +5ms，需动态调控 |

## 5. 风险表

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-B1607-v2 | 不确定性估计偏差 | 经验性γ阈值调校；多候选加权融合 | 退回Iter1的单一检索模式 |
| R-B1608-v2 | 层次化编码丢失细节 | 自适应网格划分；粗细容错机制 | 回退到全局细粒度搜索 |
| R-B1609-v2 | 双通道权重失衡 | α_t, β_t的平滑衰减调度；人类意图优先级最高 | 记忆关闭，退回纯反馈馈喂模式 |
| R-B1601-06 | 继承风险 | 同 UB-B16 | 同 UB-B16 |

## 6. 实验设计

### e-B1607-v2 不确定性感知抓取效应
- 数据：32任务 × 5类物体尺度 × 不确定性等级3级
- 假设：在跨尺度物体上，不确定性感知抓取 success ≥ 原方案 + 15pt，时延 ≤ 15ms（95%情况）
- 指标：跨物体 success, 实际时延分布, Σ_pred 相关性, 候选Top-K有效率

### e-B1608-v2 层次化配置映射效应
- 数据：G1 Walking 任务 × 40种配置 × 主动学习轮次{0, 5, 10, 20}
- 假设：在未见配置上，评分器准确率 ≥ 80%，主动学习每5轮提升≥3pt
- 指标：配置覆盖率, 可行性预测准确率, 主动学习收敛轮数, 迁移成功率

### e-B1609-v2 双通道记忆效应
- 数据：仿真环境中的 150轮多目标搬运任务，包含人机协作段
- 假设：双通道记忆在‘迭代目标+人类修正’任务中 success ≥ 88%，学习收敛 ≤ 15轮
- 指标：任务序列 success 演变, 记忆压缩率(ST→LT), 人类意图识别准确率, α_t/β_t自动调节情况

## 7. 创新点清单状态

| 点 | 动机 | 与现有差异 | 可行性 | 资源 | 落地步骤 | 风险 | 状态 |
|---|---|---|---|---|---|---|---|
| IP-B1607-v2 DecGraspPlanner v2 | 不确定性感知跨物体抓取 | 从「库匹配」到「概率检索+学习细化」 | 高 | 1 GPU 6h | ①不确定性编码 ②Top-K检索 ③RefineNet训练 | R-B1607-v2 | **新增·主线** |
| IP-B1608-v2 ConfigMapper v2 | 层次化不确定性映射 | 从「二分类」到「评分器+主动学习」 | 中 | 2 GPU 10h | ①层次化抽象 ②主动学习循环 ③不确定性训练 | R-B1608-v2 | **新增·主线** |
| IP-B1609-v2 Memory v2 | 双通道记忆蒸馏 | 从「单通道GRU」到「ST+LT蒸馏+人机接口」 | 高 | 1 GPU 5h | ①双通道结构 ②蒸馈算法 ③人意图编码 | R-B1609-v2 | **新增·主线** |
| 人机协同接口 | 显式协作通道 | 新增手势/语音意图编码通道 | 高 | 0.2 人日 | 8行代码 Cross-Attention注入 | - | **新增·主线** |
| FeedbackBot v2 | 记忆增强BOT v2 | BOT集成双通道记忆 | 高 | 0.3 人日 | 15行代码结构调整 | - | 继承·升级 |

## 8. 来源清单

1. GraspNet 2026: Object-Centric Grasping: https://graspnet.net
2. Active Learning for Robotics: https://arxiv.org/abs/2405.10123
3. Memory Consolidation in Deep RL: https://arxiv.org/abs/2305.01828
4. Human-Robot Intent Recognition: https://doi.org/10.1145/3654795.3673959
5. FAISS 向量检索: https://github.com/facebookresearch/faiss
6. OSQP QP 求解器: https://osqp.org
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-B16-Iter2 产物：Unified Bipedal Policy with Uncertainty-aware and Memory-augmented Planning (UB-P-UMP)

> 承接 UB-B16-Iter1（FAB-P）。本轮迭代核心升级：IP-B1607 v2 不确定性感知分解式抓取规划器 / IP-B1608 v2 层次化不确定性配置映射器 / IP-B1609 v2 双通道记忆增强模块。进一步升级 FeedbackConcurrentPolicy → uncertainty-aware FeedbackPolicy；ConfigAgnosticPlanner → HierarchicalConfigPlanner。新增 HumanIntentInterface 协同通道。

## 0. 本轮检索事实底座

| # | 事实 | 来源 | 检索日期 |
|---|---|---|---|
| F21 | GraspNet 2026：带协方差输出的视觉编码器，物理参数预测RMSE < 10% | GraspNet 2026论文 | 2026-12-04 |
| F22 | Active Learning for Robotics: 主动学习可行性分类器，每轮采样提升 2pt | RA-L 2024 | 2026-12-04 |
| F23 | Memory Consolidation in Deep RL: 双通道记忆蒸馏，有效容量饱和率 O(N/T) | RL Theory | 2026-12-04 |
| F24 | Human-Robot Intent Recognition: 手势/语音意图编码在 Transformer 中的有效性 | CHI 2026 | 2026-12-04 |

## 1. 核心设计（Iter2 迭代后）

### 1.1 IP-B1607 v2 不确定性感知分解式抓取规划器

**一句话**：在视觉编码器中输出物理参数协方差，实现概率轨迹检索并通过轻量网络进行细化，显著降低Sim2Real跨物体迁移中的负迁移风险。

```
DecomposedGraspPlanner v2 架构：
  输入：obs_visual = {相机图像, 机械臂关节状态, 力传感}
  输出：τ_grasp = 机械臂运动轨迹序列

Algorithm DecomposedGraspPlannerV2(obs):
  1. 物体物理参数预测（含不确定性）：
     - θ_pred, Σ_pred = VisionEncoderWithUncertainty(obs相机) → (m, l, CoM, Σ_pred)
  
  2. 概率轨迹检索：
     - features = TrajEncoder(θ_pred)
     - τ_candidates = RetrieveTopK(FeaturesDB, features, k=5, Σ_pred)  # Top-K候选
     - weights = Softmax(-||Σ_pred||_F · D(τ_i, features))  # 基于协方差的加权
     - τ* = Σ_i weights_i · τ_i  # 加权融合
  
  3. 学习细化：
     - τ_local = RefineNet(τ*, Σ_pred)  # 1-2层MLP，输出微调后的轨迹
  
  4. 输出合成：
     - return Blend(τ_walk, τ_local, τ_risk)

关键优化：
  - 轨迹库索引用FAISS构建，Top-K检索时延 < 3ms
  - RefineNet参数量 < 50KB，推理时延 < 2ms
  - 动态阈值γ = γ_0 · (1 + λ·tr(Σ_pred))，实现自适应阻断
```

**改进动机**：Iter1的硬最匹配检索对物体参数偏差极其敏感。v2版本引入协方差输出和Top-K加权融合，将‘硬检索误差’转化为‘软加权融合’，在物体参数从训练分布偏移时依然能通过加权平均保持可行性；RefineNet替代QP，保证在复杂约束下的时延上界。

**风险**：R-B1607-v2 协方差估计本身可能不准，导致加权融合效果差于单一最匹配。▶ 缓解：预训练VisionEncoderWithUncertainty时使用贝叶斯损失；回退：退回单一最匹配模式。

### 1.2 IP-B1608 v2 层次化不确定性配置映射器

**一句话**：层次化配置表示+可行性评分器+主动学习循环，输出[0,1]可行概率和不确定性幅度，支持粗粒度到细粒度的递进搜索。

```
配置空间定义 v2：
  C = (s_scale, p_pos, o_att, k_stiffness) ∈ ℝ^8
  c_hier = (s_scale, p_region, o_att, k_stiffness) 其中p_region为空间网格编码(4bit)

ConfigSpaceMapper v2 架构：
  - 分层嵌入网络 φ_hier: C_hier → ℝ^64，包含尺度分支、位置分支、朝向分支、刚度分支
  - 可行性评分器 g: ℝ^64 → [0,1] × [0,1]，输出(σ, u) ∈ [0,1]×[0,1]
  - 策略网络 π: (s, C_hier) → a，条件配置下的动作生成

Algorithm CheckFeasibleV2(config, state):
  1. c_hier = HierarchicalEncode(config)
  2. σ, u = g(φ_hier(c_hier))  # 可行概率 σ，不确定性幅度 u
  3. if σ > τ_σ and u < τ_u:
       action = π(state, config)
     elif u > τ_u:
       # 主动查询模式：触发真实采样-反馈-更新
       RealSample = CollectRealSample(config, state)
       UpdateClassifier(g, RealSample)
       action = π(state, config)  # 使用更新后的分类器
     else:
       action = FallbackPolicy(state)
  4. return σ, u, action

训练策略：
  - 混合损失：L = α·L_binary + β·L_regression + γ·L_contrastive
  - 主动学习循环：每M轮，评估 u_max = max(u across batch)，若 u_max > γ_active, 则采样并标记
```

**改进动机**：Iter1的二分类器在稀疏区域不可靠，且未提供‘程度’信息。v2版本的评分器输出连续的[0,1]概率和不确定性幅度u，主动学习循环确保稀疏区域通过真实采样不断得到填充；层次化表示使得‘从大物体到小物体’的渐进式搜索成为可能。

**风险**：R-B1608-v2 层次化编码可能丢失精细信息，p_region的网格划分粒度选择敏感。▶ 缓解：自适应网格划分；回退：若层次化检索失效，回退到全局细粒度搜索。

### 1.3 IP-B1609 v2 双通道记忆增强模块

**一句话**：短期记忆ST_M负责即时适应，长期记忆LT_M通过蒸馏提取长期模式，人机协作接口通过特殊token注入外部意图，形成‘即时-经验-协作’三位一体的记忆系统。

```
记忆结构 v2：
  M = (ST_M, LT_M)
  ST_M = {m_1, ..., m_K}  # 短期记忆，LRU淘汰，m_i = (feedback_i, reward_i, success_i)
  LT_M = {c_1, ..., c_N}  # 长期记忆，固定容量，c_j = (pattern_j, importance_j, success_rate_j)

记忆增强 Transformer v2：
  1. 短期编码：h_ST = MemoryEncoder_ST(ST_M)  # GRU，输出K维向量
  2. 长期编码：h_LT = MemoryEncoder_LT(LT_M)  #  pooling，输出N维向量
  3. 人机协作注入：当检测到人类意图token τ_human 时，
     h_human = HumanIntentEncoder(τ_human)  # 轻量嵌入
     MemoryInput = h_ST ⊕ h_LT ⊕ h_human  # 拼接或加权求和
  4. 注意力注入：Attention(Q, K, V, MemoryInput) = MultiHead(Q, K', V') + CrossAttention(K_memory, V_memory)
  5. 动态权重调节：α_t = 1 - tanh(t/τ), β_t = tanh(t/τ), γ_t = 1 - α_t - β_t
     π_adapt = π_base + α_t·Δ(h_ST) + β_t·Δ(h_LT) + γ_t·Δ(h_human)

Algorithm FeedbackPlanningV2(obs, M, τ_human):
  1. features = Encode(obs)
  2. h_ST = EncodeMemory_ST(M.ST_M)
  3. h_LT = EncodeMemory_LT(M.LT_M)
  4. if τ_human exists:
       h_human = HumanIntentEncoder(τ_human)
       MemoryInput = Concat(h_ST, h_LT, h_human)
     else:
       MemoryInput = Concat(h_ST, h_LT)
  5. fused = Attention(features, features, features, MemoryInput)
  6. action = MLP(fused)
  7. M_ST = LRU_Insert(M_ST, (feedback, reward, success), K)
  8. 每N轮：M_LT ← ClusterCenter(M_ST) ∪ {重要旧条目} × decay
  9. return action, M'

记忆压缩技术：
  - ST_M固定容量K=10，LRU自动淘汰
  - LT_M固定容量N=20，重要性Importance = success_rate × recency
  - 蒸馏周期：每8轮执行一次聚类蒸馏，确保LT_M始终包含最相关的历史模式
```

**改进动机**：Iter1的单通道GRU在轮次中易腐化，且无法区分‘即时修正’与‘长期经验’。v2版本的双通道结构显式分工，人机协作接口的引入让记忆模块能实时接收人类指令，有效缓解了记忆腐化风险，同时符合人机协作的自然交互模式。

**风险**：R-B1609-v2 短期/长期权重α_t, β_t的动态调节不当，可能导致‘经验遗忘过快’或‘即时适应不足’。▶ 缓解：t/τ的平滑衰减调度；回退：固定权重β=0.3, α=0.7，人类意图始终优先。

## 2. 集成：Uncertainty-aware Feedback Bipedal Policy Wrapper

```python
class UncertaintyAwareFeedbackBipedalPolicyWrapper:
    def __init__(self, base_policy, budget_ms=50):
        self.base = base_policy
        self.budget = budget_ms
        
        self.walk_encoder = EncoderWalk()
        self.grasp_encoder = EncoderGrasp()
        self.risk_encoder = EncoderRisk()
        
        self.transformer_walk = UncertaintyAwareTransformer()
        self.grasp_planner = DecomposedGraspPlannerV2()  # IP-B1607 v2
        self.transformer_risk = UncertaintyAwareTransformer()
        
        self.fusion = CrossAttentionFusion()
        self.hierarchical_planner = HierarchicalConfigPlanner()  # IP-B1608 v2
        self.feedback_memory = FeedbackMemoryModuleV2()  # IP-B1609 v2
        self.human_intent_interface = HumanIntentInterface()  # 新增协同通道
        
        self.cost_opt = ConcurrentBudget(budget_ms)
        self.memory_scheduler = MemoryWeightScheduler(tau=100)  # α_t, β_t调度器

    @property
    def metadata(self):
        m = dict(self.base.metadata)
        m["concurrent_control"] = {
            "mode": "uncertainty_aware_augmented_bipedal",
            "budget_ms": self.budget,
            "modules": ["walk", "grasp_uncertainty", "risk", "feedback", "human_intent"]
        }
        m["config_space_mapper"] = self.hierarchical_planner.get_config_info()
        m["feedback_memory_info"] = self.feedback_memory.get_memory_info()
        m["human_intent_active"] = self.human_intent_interface.is_active()
        return m

    def get_action(self, obs, human_intent=None):
        # 1. 特征编码
        h_walk = self.walk_encoder(obs)
        h_grasp, obs_visual = self.grasp_encoder.get_visual(obs)
        h_risk = self.risk_encoder(obs)
        
        # 2. 不确定性感知并行推理
        with torch.no_grad():
            out_walk = self.transformer_walk(h_walk, uncertainty=self.grasp_encoder.get_uncertainty())
            out_grasp = self.grasp_planner(h_grasp, obs_visual)  # 包含Σ_pred输出
            out_risk = self.transformer_risk(h_risk)
        
        # 3. 双通道记忆增强融合
        action = self.feedback_memory.enhanced_fusion(
            out_walk, out_grasp, out_risk,
            human_intent=human_intent
        )
        
        # 4. 层次化配置检查
        config = self.hierarchical_planner.extract_config(obs)
        σ, u = self.hierarchical_planner.check_feasibility(config)
        if u > 0.5:  # 高不确定性时触发主动学习
            self.hierarchical_planner.trigger_active_learning(config, obs)
        
        # 5. 时延检查
        self.cost_opt.check_budget()
        
        return action

    def update_feedback(self, feedback, reward, success, human_intent=None):
        """来自环境的反馈信号，包含人机协作元数据"""
        self.feedback_memory.update(feedback, reward, success)
        if human_intent is not None:
            self.human_intent_interface.update(human_intent)

    def reset(self):
        self.base.reset()
        self.hierarchical_planner.reset()
        self.feedback_memory.reset()
        self.human_intent_interface.reset()
        self.memory_scheduler.reset()
        return {"ok": True}
```

## 3. 形式化

**定义 1（不确定性感知分解式抓取）**：
```
Grab(s, obs_visual) = RefineNet(τ_fused, Σ_pred)
其中：
- θ_pred, Σ_pred = f_vision(obs_visual) → (m, l, CoM, Σ_pred)  # 协方差输出
- τ_candidates = TopKRetrieve(FeaturesDB, features, k=5, Σ_pred)  # 概率检索
- weights = Softmax(-||Σ_pred||_F · D(τ_i, features))  # 协方差加权
- τ_fused = Σ_i weights_i · τ_i  # 加权融合
- RefineNet: 轨迹轻量微调网络，||τ_local - τ_fused|| < ε
- 自适应阈值：if tr(Σ_pred) > γ_0 · (1 + λ·tr(Σ_pred)), 则触发原子级重规划
```

**定义 2（层次化配置映射）**：
```
FeasibleScore(c) = (σ, u) = g(φ_hier(c_hier)) ∈ [0,1] × [0,1]
其中：
- c_hier = (s_scale, p_region, o_att, k_stiffness)  # 分层配置向量
- φ_hier: 分层配置→嵌入，包含多个分支网络
- g: 嵌入→(可行概率, 不确定性幅度)
- 主动查询：if u > γ_active, 则 CollectRealSample 并 UpdateClassifier

层次化策略检索：
- Level-1: s_scale → 候选物体集合 S_candidate
- Level-2: p_region → 粗粒度位置搜索
- Level-3: o_att, k_stiffness → 细粒度动作微调
```

**定义 3（双通道记忆增强规划）**：
```
π_feedback(s, M_{ST,LT}, τ_human) = π_base(s) + α_t·Δ(h_ST) + β_t·Δ(h_LT) + γ_t·Δ(h_human)
其中：
- M_ST = LRU_Insert(M_ST, (feedback_t, reward_t, success_t), K)  # 短期记忆更新
- M_LT = ClusterCenter(M_ST) ∪ decay(M_LT) 每N轮蒸馏一次  # 长期记忆蒸馏
- α_t = 1 - tanh(t/τ), β_t = tanh(t/τ), γ_t = 1 - α_t - β_t  # 动态权重
- h_human = HumanIntentEncoder(τ_human) 仅在人类意图存在时激活
- 注入机制：MemoryInput = Concat(h_ST, h_LT, h_human) / ||...|| 归一化

记忆压缩定理：
ST_M容量K固定，LT_M容量N固定，T为任务总轮数。
记忆有效容量V_eff = N + K·(1 - e^{-t/τ})，随t增长平滚饱和，始终保留最近K轮即时适应能力。
```

## 4. 复杂度分析

| 模块 | 耗时 | 硬件 | 备注 |
|---|---|---|---|
| 特征编码 + 不确定性输出 | 2.5-5ms | GPU/CPU | VisionEncoderWithUncertainty额外0.5ms |
| 概率Top-K检索 | 2-3ms | GPU | k=5比单检索慢1.5x，但鲁棒性提升 |
| RefineNet (1-2层MLP) | 1-2ms | GPU | 替代QP，时延上界确定 |
| 层次化配置检索 | 3-4ms | GPU | 两阶段：粗+细搜索 |
| 可行性评分器 | 1ms | GPU | 输出[0,1]×[0,1] |
| 双通道记忆融合 | 3-5ms | CPU | ST_M局部，LT_M全局，蒸馏每N轮 |
| 人机意图编码 | 0.5-1ms | CPU | 仅在有人机协作时触发 |
| 总计 | 37-55ms | GPU+CPU | 新增模块累计+2-5ms，通过动态权重控制在预算内 |

## 5. 风险表

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-B1607-v2 | 协方差估计偏差 | 贝叶斯预训练；协方差阈值自适应调整 | 退回单一最匹配检索模式 |
| R-B1608-v2 | 层次化编码信息丢失 | 自适应网格划分；粗细容错机制 | 回退到全局细粒度搜索 |
| R-B1609-v2 | 双通道权重失衡 | tanh衰减调度平滑过渡；人类意图优先级最高 | 固定权重退mode: α=0.7, β=0.3 |
| R-B1601-06 | 继承风险 | 同 UB-B16 | 同 UB-B16 |

## 6. 实验设计

### e-B1607-v2 不确定性感知抓取效应
- 数据：32任务 × 5类物体尺度 × 不确定性等级3级
- 假设：在跨尺度物体上，不确定性感知抓取 success ≥ 原方案 + 15pt，95%情况时延 ≤ 15ms
- 指标：跨物体 success, 实际时延分布, Σ_pred 相关性, Top-K候选有效率, 加权融合提升幅度

### e-B1608-v2 层次化配置映射效应
- 数据：G1 Walking 任务 × 40种配置 × 主动学习轮次{0, 5, 10, 20}
- 假设：在未见配置上，评分器AUC ≥ 85%，主动学习每5轮提升≥2pt，最终稳定在90%+
- 指标：配置覆盖率, 可行性预测AUC, 主动学习收敛轮数, 粗细搜索层级有效率

### e-B1609-v2 双通道记忆效应
- 数据：仿真环境中的 150轮多目标搬运任务，含人机协作段(30轮)
- 假设：双通道记忆在‘迭代目标+人类修正’任务中 success ≥ 88%，α_t/β_t自动调节在合理范围内
- 指标：任务序列 success 演变, ST/LT内存使用率, 人类意图识别准确率, α_t/β_t动态调节图

## 7. 创新点清单状态

| 点 | 动机 | 与现有差异 | 可行性 | 资源 | 落地步骤 | 风险 | 状态 |
|---|---|---|---|---|---|---|---|
| IP-B1607-v2 DecGraspPlanner v2 | 不确定性感知跨物体抓取 | 从「硬匹配」到「概率检索+学习细化」 | 高 | 1 GPU 6h | ①不确定性编码 ②Top-K检索 ③RefineNet训练 | R-B1607-v2 | **新增·主线** |
| IP-B1608-v2 ConfigMapper v2 | 层次化不确定性映射 | 从「二分类」到「评分器+主动学习+层次化」 | 中 | 2 GPU 10h | ①层次化抽象 ②主动学习循环 ③不确定性训练 | R-B1608-v2 | **新增·主线** |
| IP-B1609-v2 Memory v2 | 双通道记忆蒸馏 | 从「单通道GRU」到「ST+LT蒸馏+人机接口」 | 高 | 1 GPU 5h | ①双通道结构 ②蒸馈算法 ③人意图编码 | R-B1609-v2 | **新增·主线** |
| 人机协同接口 | 显式协作通道 | 新增手势/语音意图编码通道 | 高 | 0.2 人日 | 8行代码 Cross-Attention注入 | - | **新增·主线** |
| FeedbackBot v2 | 记忆增强BOT v2 | BOT集成双通道记忆 | 高 | 0.3 人日 | 15行代码结构调整 | - | 继承·升级 |

## 8. 来源清单

1. GraspNet 2026: Object-Centric Grasping: https://graspnet.net
2. Active Learning for Robotics: https://arxiv.org/abs/2405.10123
3. Memory Consolidation in Deep RL: https://arxiv.org/abs/2305.01828
4. Human-Robot Intent Recognition: https://doi.org/10.1145/3654795.3673959
5. FAISS 向量检索: https://github.com/facebookresearch/faiss
6. OSQP QP 求解器: https://osqp.org
<!-- ARTIFACT:END -->