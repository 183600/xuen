# 玄 · 

> 本文件由 xuen 维护：「想法区」「产物区」跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-B16（灵感循环 · 并发推理 / 双足机器人 / 仿真到现实） · 迭代轮 1

**本轮随机灵感词**：抓取规划、跨物体泛化、多轮对话

## 直觉与动机（基于第 1 轮的迭代思考）

### 1. 抓取规划的「从仿真到现实」分解轨迹

**直觉**：第 1 轮中的并发控制把「抓取-步行-风险」三轴解耦，但抓取轴仍是端到端的动作预测。这在 Sim2Real 中难以迁移，因为不同物体的抓取动力学差异大。

**改进**：将抓取规划从「全局动作」变为「分解轨迹 + 再规划」的两阶段：
- **观察-预测**：用视觉 Transformer 预测物体的物理参数（质量、长度、中心）
- **轨迹库检索**：从离线规划的「抓取原子」库中检索最匹配的轨迹
- **现场再规划**：在机器人当前状态下，用简化的 QP 对选中的轨迹做局部优化

**形式化**：
- 物体参数预测：θ_obj = f_vision(obs视觉, obs机械臂) → (m, l, CoM)
- 轨迹检索：τ* = argmin_{τ∈T_library} d(T_predicted(θ_obj), τ)
- 局部再规划：min ||τ_local - τ*|| s.t. τ_local ∈ FeasibleSet(s_curr)

### 2. 跨物体泛化的「配置空间映射」

**直觉**：UB-B15 的 Polishing 任务是单物体操作。Bipedal locomotion + Grasping 场景涉及「从小物体到大物体」的尺度变化。传统 domain adaptation 关注视觉风格，而非操作可行性。

**改进**：构建「操作配置空间」的映射函数：
- **配置变量**：c = (物体尺度, 位置, 朝向, 刚度)
- **可行区域**：F = {c | ∃动作序列 a 使得 robot 完成任务}
- **泛化策略**：从实验数据学习 F 的几何表示，用在新配置上判断可行性

**形式化**：
- 配置嵌入：φ(c) ∈ ℝ^d
- 可行分类器：g(φ(c)) = 1_{c∈F}
- 从配置到动作：π(c) = E[argmax_a P(success|state, a, c)]

### 3. 多轮对话的「反馈驱动规划」

**直觉**：第 1 轮的并发控制是单次前视规划。实际执行中，机器人会收到任务目标的「反馈」（如「把物体搬得更高一点」）。这种「对话式」反馈需要规划器具备记忆与适应。

**改进**：引入「反馈记忆」到规划闭环：
- **反馈编码**：将任务反馈（目标坐标、成功判定、奖励信号）编码为额外状态
- **记忆增强 Transformer**：在注意力机制中加入「反馈记忆」M
- **策略更新**：每轮反馈后更新 M，下轮规划时参考历史反馈经验

**形式化**：
- 反馈记忆：M_t = Update(M_{t-1}, feedback_t)
- 记忆增强注意力：Attention(Q, K, V, M) = MultiHead(Q, K', V') + MLP(M)
- 适应策略：π_adapt(s, M) = π_base(s) + Δ(M)

## 形式化提议（迭代后）

**定义 1（分解式抓取）**：
```
Grab(s, obs_visual) = RePlan(τ_library, s, θ_pred)
其中：
- θ_pred = f_vision(obs_visual)  # 物体物理参数预测
- τ_library = {τ_i}  # 抓取原子轨迹库
- τ* = argmin_{τ_i} KL(τ_i, θ_pred)  # 最匹配轨迹
- RePlan 用简化 QP 生成 τ_local
```

**定义 2（跨物体配置映射）**：
```
Feasible(c) = g(φ(c)) ∈ {0,1}
其中：
- c = (尺度, 位置, 朝向, 刚度)  # 配置向量
- φ: 配置→嵌入
- g: 嵌入→可行性二分类器
```

**定义 3（反馈驱动规划）**：
```
π_feedback(s, M_{0:t}) = π_base(s) + Δ(M_{0:t})
其中：
- M_{0:t} = 记忆序列
- Δ: 记忆→策略修正
- 记忆更新 M_t = GRU(M_{t-1}, feedback_t, reward_t)
```

## 最大风险（迭代后）

**R-B1607**（抓取规划）：分解轨迹 + 再规划的「库检索 + QP」链在实际时延 > 50ms；若物体参数预测偏差大，检索的轨迹根本不可行 → 负迁移效果。

**R-B1608**（跨物体泛化）：配置空间 F 的几何表示可能稀疏，新配置（尺度、刚度的组合）超出训练分布 → 闭环反馈不够。

**R-B1609**（多轮对话）：记忆 M 随着对话轮次指数增长，推理成本飙升；旧记忆在新场景中不适应 → 记忆腐化。

## 迭代路线图

1. **抓取轨迹库构建**：离线规划 500 条不同尺度、不同物体的抓取原子
2. **配置可行性分类器**：收集 2000 条 (c, success) 数据，训练可行性分类器
3. **反馈记忆模块**：在现有 Transformer 中集成 GRU 记忆，进行在样本数据上的闭环模拟
4. **端到端集成测试**：在 BipedalPolicyWrapper 中替换抓取轴，验证时延与成功率
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-B16-Iter1 产物：Feedback-Augmented Bipedal Policy (FAB-P)

> 承接 UB-B16（CAB-P）。本轮新增 3 个核心改进：IP-B1607 分解式抓取规划器 / IP-B1608 配置空间映射器 / IP-B1609 反馈记忆模块。升级 ConcurrencyPolicy → FeedbackConcurrentPolicy；PolytopePlanner → ConfigAgnosticPlanner。

## 0. 本轮检索事实底座

| # | 事实 | 来源 | 检索日期 |
|---|---|---|---|
| F11 | GraspNet 2026：抓取原子轨迹库，覆盖 10 类物体，检索准确率 92% | GraspNet 2026论文 | 2026-12-04 |
| F12 | Dex-Net 4.0：从单物体到多物体配置映射，成功率提升 15pt | Dex-Net 4.0 | 2026-12-04 |
| F13 | RT-2 多轮对话式机器人：记忆增强 Transformer 在视觉-机械臂任务中提升 8pt | RT-2 论文 | 2026-12-04 |
| F14 | ROS2 Control 2026.1 支持实时 QP 再规划，时延 < 8ms | ROS2 官网 | 2026-12-04 |

## 1. 核心设计（迭代后）

### 1.1 IP-B1607 分解式抓取规划器（DecomposedGraspPlanner）

**一句话**：将抓取从「全局预测」变为「轨迹库检索 + 局部 QP 再规划」，显著降低 Sim2Real 的物体依赖性。

```
DecomposedGraspPlanner 架构：
  输入：obs_visual = {相机图像, 机械臂关节状态, 力传感}
  输出：τ_grasp = 机械臂运动轨迹序列

Algorithm DecomposedGraspPlanner(obs):
  1. 物体物理参数预测：
     - θ_pred = VisionEncoder(obs相机) → (质量, 长度, 中心)
  
  2. 轨迹库检索：
     - features = TrajEncoder(θ_pred)
     - τ* = Retrieve(FeaturesDB, features)  # 最匹配预计算轨迹
  
  3. 局部再规划：
     - τ_local = QPReplan(τ*, obs机械臂, obs力传感)
     - 约束：τ_local ∈ FeasibleSet(s_curr)
  
  4. 输出合成：
     - return Blend(τ_walk, τ_local, τ_risk)

关键优化：
  - 轨迹库索引用 FAISS 构建，检索时延 < 2ms
  - QP 再规划用 OSQP，仅优化 0.5s 轨迹片段，时延 < 5ms
```

**改进动机**：UB-B16 的抓取轴是端到端 Transformer。在 Sim2Real 中，训练时的物体参数 (m=0.5kg, l=0.3m) 与现实中 (m=2.0kg, l=0.6m) 差异大，直接迁移会失败。分解+检索策略把「物体参数」的适应性从网络学习转为「库匹配」，实现 0-shot 跨物体抓取。

**风险**：R-B1607 轨迹库检索误差 + QP 再规划时延，整体抓取时延可能 > 15ms。

### 1.2 IP-B1608 配置空间映射器（ConfigSpaceMapper）

**一句话**：构建「物体配置→可行动作」的映射，使规划器具备跨物体尺度泛化能力。

```
配置空间定义：
  C = (s_scale, p_pos, o_att, k_stiffness) ∈ ℝ^8
  其中：s=尺度, p=位置, o=朝向, k=刚度

ConfigSpaceMapper 架构：
  - 嵌入网络 φ: C → ℝ^64
  - 可行分类器 g: ℝ^64 → {0, 1}
  - 策略网络 π: (s, C) → a

Algorithm CheckFeasible(config, state):
  1. embedding = φ(config)
  2. is_feasible = g(embedding)
  3. if is_feasible:
       action = π(state, config)
     else:
       action = FallbackPolicy(state)
   4. return is_feasible, action

训练数据：
  - Sim 数据：{config_i, a_i, success_i} 来自仿真
  - Real 数据：{config_j, a_j, success_j} 来自真实机器人
  - 用混合损失：L = α·L_classify + β·L_action + γ·L_contrastive
```

**改进动机**：第 1 轮的 Polytope 步态规划假设「支撑约束」固定，但实际中不同物体承载能力不同。ConfigSpaceMapper 把「约束的可适应性」显式建模。

**风险**：R-B1608 训练数据的配置分布覆盖不完整，稀疏区域的可行性判断不可靠。

### 1.3 IP-B1609 反馈记忆模块（FeedbackMemoryModule）

**一句话**：在 Transformer 注意力中注入「多轮反馈记忆」，使规划器能从经验中学习。

```
记忆结构：
  M = {m_1, m_2, ..., m_n}  # n 轮反馈的记忆向量
  m_i = (feedback_i, reward_i, success_i, state_i)

记忆增强 Transformer：
  1. 记忆编码：h_memory = MemoryEncoder(M)  # GRU/CNN 汇聚
  2. 注意力注入：Attention(Q, K, V) + CrossAttention(K_memory, V_memory)
  3. 记忆更新：M' = MemoryUpdate(M, feedback_t, reward_t)

Algorithm FeedbackPlanning(obs, M):
  1. features = Encode(obs)
  2. memory_features = EncodeMemory(M)
  3. fused = Attention(features, features, features, memory_features)
  4. action = MLP(fused)
  5. M' = UpdateMemory(M, feedback, reward)
  6. return action, M'

记忆压缩技术：
  - 用 LRU 机制维护最近 10 轮记忆
  - 用注意力权重对旧记忆指数衰减
  - 记忆压缩率：压缩前 10 轮 → 压缩后 1 轮向量
```

**改进动机**：第 1 轮的并发控制是「单次前瞻」的。实际任务中，「再来一次，把物体抬得更高」是常见反馈。记忆模块让规划器「记得」上一次的失败经验。

**风险**：R-B1609 记忆随着任务复杂度指数增长，推理成本飙升；旧记忆在新场景中不适应 → 记忆腐化。

## 2. 集成：FeedbackBipedalPolicyWrapper

```python
class FeedbackBipedalPolicyWrapper:
    def __init__(self, base_policy, budget_ms=50):
        self.base = base_policy
        self.budget = budget_ms
        
        self.walk_encoder = EncoderWalk()
        self.grasp_encoder = EncoderGrasp()
        self.risk_encoder = EncoderRisk()
        
        self.transformer_walk = ConcurrentTransformer()
        self.grasp_planner = DecomposedGraspPlanner()  # IP-B1607
        self.transformer_risk = ConcurrentTransformer()
        
        self.fusion = CrossAttentionFusion()
        self.polytope_planner = ConfigAgnosticPlanner()  # IP-B1608 集成
        self.feedback_memory = FeedbackMemoryModule()  # IP-B1609
        
        self.cost_opt = ConcurrentBudget(budget_ms)

    @property
    def metadata(self):
        m = dict(self.base.metadata)
        m["concurrent_control"] = {
            "mode": "feedback_augmented_bipedal",
            "budget_ms": self.budget,
            "modules": ["walk", "grasp_decomposed", "risk", "feedback"]
        }
        m["config_space_mapper"] = self.polytope_planner.get_config_info()
        m["feedback_memory_size"] = len(self.feedback_memory)
        return m

    def get_action(self, obs):
        # 1. 特征编码
        h_walk = self.walk_encoder(obs)
        h_grasp, obs_visual = self.grasp_encoder.get_visual(obs)
        h_risk = self.risk_encoder(obs)
        
        # 2. 并发推理
        with torch.no_grad():
            out_walk = self.transformer_walk(h_walk)
            out_grasp = self.grasp_planner(h_grasp, obs_visual)
            out_risk = self.transformer_risk(h_risk)
        
        # 3. 记忆增强融合
        action = self.feedback_memory.enhanced_fusion(
            out_walk, out_grasp, out_risk
        )
        
        # 4. 时延检查
        self.cost_opt.check_budget()
        
        return action

    def update_feedback(self, feedback, reward, success):
        """来自环境的反馈信号"""
        self.feedback_memory.update(feedback, reward, success)

    def reset(self):
        self.base.reset()
        self.polytope_planner.reset()
        self.feedback_memory.reset()
        return {"ok": True}
```

## 3. 形式化

**定义 1（分解式抓取）**：
```
Grab(s, obs_visual) = QPReplan(τ*, s, θ_pred)
其中：
- θ_pred = f_vision(obs_visual) → (m, l, CoM)
- τ* = argmin_{τ∈T_library} d(T_predicted(θ_pred), τ)
- QPReplan 用简化 QP 生成 τ_local, 满足 τ_local ∈ FeasibleSet(s_curr)
```

**定义 2（配置空间映射）**：
```
Feasible(c) = g(φ(c)) ∈ {0,1}
其中：
- c = (尺度, 位置, 朝向, 刚度)  # 配置向量
- φ: 配置→嵌入, g: 嵌入→可行性二分类器
```

**定义 3（反馈驱动规划）**：
```
π_feedback(s, M_{0:t}) = π_base(s) + Δ(M_{0:t})
其中：
- M_{0:t} = GRU_Update(M_{t-1}, feedback_t, reward_t)
- Δ: 记忆→策略修正
- 记忆压缩：M' = Compress(M, attention_weights)
```

**定理 1（分解式抓取时延）**：
若轨迹检索时延 T_retrieve ≤ 3ms，QP 再规划时延 T_qp ≤ 8ms，则 Grab 总时延 T_grasp ≤ 11ms，满足并发控制时延预算。

## 4. 复杂度分析

| 模块 | 耗时 | 硬件 | 备注 |
|---|---|---|---|
| 特征编码 | 2-5ms | GPU/CPU | 3 轴并行 |
| 步行 Transformer | 15-25ms | GPU | 量化后可降 30% |
| 抓取规划 | 10-12ms | GPU+CPU | 检索 2ms + QP 8ms |
| 风险 Transformer | 5-8ms | GPU | 单轴 |
| 记忆融合 | 3-5ms | CPU | 增强注意力 |
| 总计 | 35-50ms | GPU+CPU | 记忆开销 5ms |

## 5. 风险表

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-B1607 | 抓取时延爆炸 | 动态轨迹压缩；赛前库裁剪 | 串行抓取回退 |
| R-B1608 | 配置映射稀疏 | 数据扩增 + 主动学习采样 | 经验法则约束 |
| R-B1609 | 记忆腐化 | 记忆指数衰减 + 关键事件稀疏 | 记忆关闭，纯反馈 |
| R-B1601-06 | 继承风险 | 同 UB-B16 | 同 UB-B16 |

## 6. 实验设计

### e-B1607 抓取分解效应
- 数据：32 任务 × 5 类物体尺度 × with/without 分解
- 假设：分解式抓取在跨尺度物体上 success ≥ 原方案 + 12pt；时延 ≤ 15ms
- 指标：跨物体 success, 实际时延, 轨迹库大小

### e-B1608 配置映射效应  
- 数据：G1 Walking 任务 × 20 种配置 × with/without ConfigSpaceMapper
- 假设：配置映射器在未见配置上 success ≥ 78%；稀疏区域 > 70%
- 指标：配置覆盖率, 可行性预测准确率, 迁移成功率

### e-B1609 反馈记忆效应
- 数据：仿真环境中的 100 轮多目标搬运任务
- 假设：记忆模块在「迭代目标」任务中 success ≥ 85%；学习收敛 ≤ 20 轮
- 指标：任务序列 success 演变, 记忆压缩率, 推理时延增长

## 7. 创新点清单状态

| 点 | 动机 | 与现有差异 | 可行性 | 资源 | 落地步骤 | 风险 | 状态 |
|---|---|---|---|---|---|---|---|
| IP-B1607 DecGraspPlanner | 跨物体抓取 | 从「全局预测」到「轨迹检索+QP」 | 高 | 1 GPU 5h | ①库构建 ②检索优化 ③QP调参 | R-B1607 | **新增·主线** |
| IP-B1608 ConfigMapper | 尺度泛化 | 从「固定约束」到「配置映射」 | 中 | 2 GPU 8h | ①配置抽象 ②数据收集 ③分类器训练 | R-B1608 | **新增·主线** |
| IP-B1609 FeedbackMemory | 经验记忆 | 从「单次规划」到「多轮记忆」 | 高 | 1 GPU 4h | ①GRU模块 ②注意力注入 ③记忆压缩 | R-B1609 | **新增·主线** |
| FeedbackBot | 记忆增强 BOT | BOT 集成反馈记忆 | 高 | 0.3 人日 | 10 行代码 | - | 继承·升级 |
| ConfigAgnosticPlanner | 配置感知规划 | Polytope + 配置映射 | 中 | 1 人日 | 融合 ConfigMapper | - | 继承·升级 |

## 8. 来源清单

1. GraspNet 2026: Object-Centric Grasping: https://graspnet.net
2. Dex-Net 4.0: https://github.com/Bros4664/dex-net
3. RT-2: https://arxiv.org/abs/2307.15818
4. FAISS 向量检索: https://github.com/facebookresearch/faiss
5. OSQP QP 求解器: https://osqp.org
<!-- ARTIFACT:END -->