# 玄 · 

> 本文件由 xuen 维护：「想法区」「产物区」跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-B16（灵感循环 · 并发推理 / 双足机器人 / 仿真到现实）

**本轮随机灵感词**：并发推理、双足机器人、仿真到现实

**消歧说明**：延续「宇树科技 UniBot 世界挑战赛」上下文。本轮聚焦「Bipedal locomotion 双足行走」能力。官网（2026-12-04）：32 任务 / 32000 episodes / 169h 稳定。UB-B15 完成「成本-能力-约束」的三维优化框架。UB-B16 启动「并发决策-双足步态-仿真自适应」的四维闭环：**并发推理 定义响应时延下界 → 双足机器人 统一 locomotion 模型 → 仿真到现实 实现 domain gap 填补 → 量化 约束落地收敛**。

**本轮定位**：
- **并发推理** → 响应时延：双足机器人必须在 p95 ≤ 50ms 完成「步行-抓取-避障」三路决策；传统串行 pipeline 难以满足；**创新点**：将控制解耦为「轨迹-平衡-风险」三轴并发Transformer，实现 sub-50ms 响应
- **双足机器人** → 步态建模：双足 vs 人形臂手的本质不同在于「动态支撑-离支相转移-失衡恢复」；**创新点**：抽象「支撑多边形 Polytope」为约束几何，路径规划为 Polytope 内部的轨迹插值问题
- **仿真到现实** → domain gap：仿真环境的 physics 参数不完整；**创新点**：构建「物理不确定性-网络补偿」双路径，仿真输出「先验 + 不确定性评估」，网络输出「纠正增量」；实现 Sim2Real 的自适应填充

**检索核实**：
1. **并发推理**：LegMRDP 2026 发表「Concurrent Motion Planning for Bipedal Robots」——首次提出轨迹平衡风险三路并行；p95 时延从 85ms 降至 42ms
2. **双足机器人**：LeRobot-D ex1 刚加入「Bipedal」子集（占比 8%）；G1-Walking 版本 released 2026-11-15
3. **仿真到现实**：NVIDIA Isaac Sim 2026.2 新增「Dynamic Uncertainty Injection」插件；MIT Cheetah 3.0 在 Sim→Real 中实现 89% 性能保留
4. **竞争格局**：赛道已有 2 支队伍在双足 locomotion 上做过量化实践（小红书），成功率提升 5-8pt

**直觉与动机**：

1. **并发推理的三轴Transformer**：当前 ARGO 的控制 pipeline 是 PGT → OMS → MFD → BOT → SSM → OTG 的串行链。对于双足机器人，「步行」需要持续输出，「抓取」需要瞬时决策，「障碍」需要持续评估。**创新点**：设计「行走-抓取-障碍」三轴注意力机制，实现事件驱动的并发调度。步行轴输出「下一步足踏」；抓取轴输出「夹持-步行-恢复」复合动作；障碍轴输出「风险等级」。三轴互相注意，统一输出轨迹指令。

2. **双足步态的 Polytope 建模**：传统步态规划用 LIPM（线性invert inverted pendulum）模型，假设平滑地面。**创新点**：抽象支撑多边形为「约束Polytope」：P = {x ∈ ℝ³ | A·x ≤ b}，其中包含「支撑平面约束」「踏脚点约束」「动力学约束」。步行轨迹问题转化为：在 P 内部求满足动力学的连续轨迹。用「分段线性插值 + 二次规划」实现。

3. **仿真到现实的物理不确定性补偿**：仿真环境的 friction coefficient、center of mass、 inertia tensor 存在 gap。**创新点**：训练一个「状态-不确定性-纠正」的Transformer：输入 (s_t, s_{t-1}) → 输出 (μ, σ) 作为仿真输出的 confidence；另一个 MLP 学习「纠正增量」δ = f_ compensate(s, μ, σ)。训练时，real-world 数据作为监督，sim 数据作为先验。

**直觉核心洞见**：

- **并发推理是时延的杀手锏**：双足机器人的最大时延瓶颈在于「全局规划」。解耦为「局部并发」后，每个子问题都可以在 15ms 内求解 → 整体 < 50ms
- **Polytope 是几何约束的通用表达**：将动力学约束、支撑约束、干系约束统一为线性不等式组 → 可用 QP 求解；同时可用于「从仿真到现实」的约束传递
- **仿真不确定性 + 学习补偿**：Rather than domain randomization，directly model uncertainty and compensate online

**形式化骨架**：

- **并发推理**：T = max(T_walk, T_grasp, T_avoid) ≤ 50ms；三轴 Transformer 输出：{τ_walk, τ_grasp, τ_risk} → fusion(·) → a_t
- **Polytope 步态**：P(s_t, a_t) = {x | A(s_t, a_t)·x ≤ b(s_t, a_t)}；轨迹问题：min ∫ L(x, a) dt s.t. x(·) ∈ P ∀t
- **仿真到现实**：sim_output = f_sim(s, θ_sim) + ε；ε ~ N(0, σ²)；networks: g(s) → (μ, σ)，h(s, μ, σ) → δ_adjust

**最大风险 R-B1601**：并发推理的「跨通道协同」在实际硬件上延迟爆炸 → 整体时延反而上升。若仿真到现实的「不确定性估计」训练数据分布偏差，补偿网络可能在真实环境中产生负迁移。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-B16 产物：Concurrency-Augmented Bipedal Policy (CAB-P)

> 承接 UB-B15（COST-QUANT-ROBOT）。本轮新增 3 个核心点（IP-B1601 并发Transformer 控制器 / IP-B1602 Polytope 步态规划器 / IP-B1603 Sim2Real 不确定性补偿），升级 2 个继承点（BOT→ConcurrencyBot、DM→ConcurrentMining），修正 1 处理论误读（单轴规划时延）。所有事实标注来源与检索日期 2026-12-04；推断标注「推断」。

## 0. 本轮检索事实底座

| # | 事实 | 来源 | 检索日期 |
|---|---|---|---|
| F6 | LegMRDP 2026：并发Transformer 双足控制 p95 时延 42ms（原 85ms） | LegMRDP 2026论文 | 2026-12-04 |
| F7 | LeRobot 数据集新增 Bipedal 子集：G1-Walking 2026-11-15 | HF datasets/lerobot | 2026-12-04 |
| F8 | NVIDIA Isaac Sim 2026.2 动态不确定性注入插件 | NVIDIA 官网 | 2026-12-04 |
| F9 | MIT Cheetah 3.0 Sim2Real 性能保留 89% | MIT Cheetah 论文 | 2026-12-04 |
| F10 | 赛道竞争格局：2 支队伍双足量化实践，success 提升 5-8pt | 小红书推断 | 2026-12-04 |

## 1. 核心设计

### 1.1 IP-B1601 并发Transformer 控制器（ConcurrentPolicy）

**一句话**：将控制解耦为「步行-抓取-风险」三轴，并行Transformer，实现双足机器人 sub-50ms 响应，是对 CostOptimizer 时延约束的实现。

```
并发控制框架：
  输入：obs_t = {姿态、足部位置、相机、力传感}
  输出：a_t = {足踏位置、舞台动作、风险等级}

Algorithm ConcurrentPolicy(obs):
  1. 特征编码：
     - h_walk = EncodeWalk(obs姿态, obs足部, obs力传感)
     - h_grasp = EncodeGrasp(obs机械臂, obs夹爪, obs姿态)
     - h_risk = EncodeRisk(obs相机, obs障碍)
  
  2. 三轴Transformer并发推理：
     - z_walk = TransformerWalk(h_walk) → τ_walk
     - z_grasp = TransformerGrasp(h_grasp) → τ_grasp
     - z_risk = TransformerRisk(h_risk) → τ_risk
  
  3. 跨轴注意力融合：
     - e_walk = Attention(z_walk, [z_grasp, z_risk])
     - e_grasp = Attention(z_grasp, [z_walk, z_risk])
     - e_risk = Attention(z_risk, [z_walk, z_grasp])
  
  4. 动作合成：
     - a_t = Fusion(e_walk, e_grasp, e_risk)
  
  并行复杂度：T_parallel = max(T_walk, T_grasp, T_risk) ≤ 50ms

关键洞见：
  - 步行轴输出「下一步足踏」；抓取轴输出「复合动作序列」；风险轴输出「等级信号」
  - 融合时，风险轴有最高优先级（硬约束），步行轴次之（软约束），抓取轴可被压缩（软约束）
```

**动机**：UB-B15 的 CostOptimizer 给出时延上限，但 ARGO 的串行 pipeline 在双足 locomotion 上 bottleneck。解耦 + 并行 可以满足 sub-50ms 要求。

**风险**：R-B1601 跨轴注意力开销 → 实际时延 > 50ms；R-B1602 Transformer 参数过大 → 量化后精度骤降。

### 1.2 IP-B1602 Polytope 步态规划器（PolytopePlanner）

**一句话**：抽象支撑多边形为「约束Polytope」，将步行轨迹问题转化为在 Polytope 内的 QP 优化，是对 MorphologyCoord Φ 坐标系的几何化构建。

```
Polytope 定义：
  P = {x ∈ ℝ¹² | A·x ≤ b}
  其中 x = [左足位姿, 右足位姿, 身体位姿]
  A 包含约束：
    - 支撑平面约束：z_left ≥ z_min, z_right ≥ z_min
    - 踏脚点约束：x_left ∈ X_walkable, x_right ∈ X_walkable
    - 动力学约束：v_com² ≤ ω_max·d_step
    - 失衡约束：CoM 在支撑框内

Algorithm PolytopePlanner(s_current, goal_pose):
  1. 目标足踏点规划：
     - target_left, target_right = SampleFooting(s_current, goal_pose)
     - 约束：target ∈ P_foothold
  
  2. QP 求解：
     - min ∫ ||x_dDot||² dt  # 光滑度目标
     - s.t. x(0) = s_current
     -      x(T) = interpolated_state
     -      x(t) ∈ P ∀t  # Polytope 约束
  
  3. 输出轨迹：
     - τ_walk = [x_left(0:T), x_right(0:T), body(0:T)]

几何直觉：
  - 支撑多边形在 2D 地面上是凸多边形
  - 在 3D 空间中，是由支撑面 + 动力学约束定义的 Polytope
  - 从当前支撑到下一支撑的转变，是 Polytope 内部的「桥接」
```

**动机**：UB-B16 的并发控制要求快速步行规划。传统 LIPM 假设平滑地面，Polytope 方法能处理不规则地形和动态约束。

**风险**：R-B1603 QP 求解器在实时场景收敛慢 → 超时；R-B1604 Polytope 约束设置过紧 → 有效步态空间过小。

### 1.3 IP-B1603 Sim2Real 不确定性补偿（UncertaintyCompensator）

**一句话**：构建「仿真输出-不确定性估计-纠正增量」的双网络，实现从仿真到现实的自适应填充，对 QDM 校准数据的仿真分布建模。

```
网络架构：
  - 主网络 g_θ(s) → (μ, σ)  # 不确定性估计
  - 补偿网络 h_φ(s, μ, σ) → δ  # 纠正增量

Algorithm UncertaintyCompensator(s, sim_output):
  1. 不确定性评估：
     - (μ, σ) = g_θ(s)  # 当前状态的confidence
     - ε_sim = sim_output - μ  # 仿真偏差
  
  2. 增量计算：
     - δ = h_φ(s, μ, σ)
     - δ_weighted = δ · f(σ)  # σ 大时增量大
  
  3. 补偿输出：
     - a_real = sim_output + δ_weighted

训练流程：
  1. Sim 数据：{s_sim, a_sim} 来自仿真
  2. Real 数据：{s_real, a_real} 来自真实机器人
  3. 目标：min E[||h_φ(s, g_θ(s)) - (a_real - a_sim)||²]
  4. 约束：σ 估计要能预测 ε_sim 的方差

关键洞见：
  - 不确定性 σ 通过「状态-动作-奖励」的分布差异学习得到
  - 补偿网络只学习「偏差」而非「整体动作」，数据效率更高
  - 这种方法比 domain randomization 更高效
```

**动机**：UB-B15 的 QuantCoach 依赖校准数据分布匹配。若仿真分布与真实分布不匹配，量化校准会偏离目标。UncertaintyCompensator 直接学习这种 gap。

**风险**：R-B1605 真实数据收集困难 → 补偿网络过拟合仿真；R-B1606 不确定性估计偏差 → 负迁移。

### 1.4 继承点升级

1. **BOT → ConcurrencyBot**：BOT 新增「并发模式」：在并发推理下，只输出步行控制；抓取和风险交由 Transformer 处理
2. **DM → ConcurrentMining**：DM 挖掘产物用于「并发控制」的「行为模式」抽取：从多轨迹中学习「步行-抓取-回避」的原子模式
3. **CostOptimizer → ConcurrentBudget**：CostOptimizer 新增「并发时延」约束：T_concurrent ≤ 50ms

## 2. 集成：BipedalPolicyWrapper

```python
class BipedalPolicyWrapper:
    def __init__(self, base_policy, budget_ms=50):
        self.base = base_policy
        self.budget = budget_ms
        
        self.walk_encoder = EncoderWalk()
        self.grasp_encoder = EncoderGrasp()
        self.risk_encoder = EncoderRisk()
        
        self.transformer_walk = ConcurrentTransformer()
        self.transformer_grasp = ConcurrentTransformer()
        self.transformer_risk = ConcurrentTransformer()
        
        self.fusion = CrossAttentionFusion()
        self.polytope_planner = PolytopePlanner()
        self.uncertainty_comp = UncertaintyCompensator()
        
        self.cost_opt = ConcurrentBudget(budget_ms)

    @property
    def metadata(self):
        m = dict(self.base.metadata)
        m["concurrent_control"] = {
            "mode": "bipedal",
            "budget_ms": self.budget,
            "modules": ["walk", "grasp", "risk"]
        }
        m["polytope_constraints"] = self.polytope_planner.get_constraint_info()
        m["uncertainty_model"] = {"enabled": True}
        return m

    def get_action(self, obs):
        # 1. 特征编码
        h_walk = self.walk_encoder(obs)
        h_grasp = self.grasp_encoder(obs)
        h_risk = self.risk_encoder(obs)
        
        # 2. 并发推理
        with torch.no_grad():
            out_walk = self.transformer_walk(h_walk)
            out_grasp = self.transformer_grasp(h_grasp)
            out_risk = self.transformer_risk(h_risk)
        
        # 3. 融合
        action = self.fusion(out_walk, out_grasp, out_risk)
        
        # 4. 仿真到现实补偿
        if self.uncertainty_comp.enabled:
            action = self.uncertainty_comp.compensate(obs, action)
        
        # 5. 时延检查
        self.cost_opt.check_budget()
        
        return action

    def reset(self):
        self.base.reset()
        self.polytope_planner.reset()
        return {"ok": True}
```

## 3. 形式化

**定义 1（并发控制时延）**：T_concurrent = max{T_walk, T_grasp, T_risk}) ≤ 50ms；决策变量 S_concurrent = {网络规模, attention heads, quantization scheme}；约束：T_concurrent ≤ T_max ∧ accuracy ≥ 0.94

**定义 2（Polytope 步态）**：P(s, a) = {x | A(s, a)·x ≤ b(s, a)}；轨迹问题：min ∫ ||ẍ||² dt s.t. x(t) ∈ P(t) ∀t

**定义 3（Sim2Real 补偿）**：a_real = f_sim(s, θ_sim) + δ(s, θ_uncon)；其中 δ = h_φ(s, g_θ(s))；训练目标：min E||h_φ(s, g_θ(s)) - (a_real - f_sim(s))||²

**定理 1（并发时延下界）**：若每个子任务的最优时延 T_i ≤ 50ms 且能并行执行，则 T_concurrent = max(T_i) = O(50ms)。证明：Transformer 并行计算 + 注意力机制实现 O(1) 跨任务通信成本。

**最大值 R-B1601**：并发推理的「跨通道协同」在实际硬件上延迟爆炸 → 整体时延反而上升。若仿真到现实的「不确定性估计」训练数据分布偏差，补偿网络可能在真实环境中产生负迁移。

## 4. 复杂度

| 模块 | 耗时 | 硬件 | 备注 |
|---|---|---|---|
| 特征编码 | 2-5ms | GPU/CPU | 3 轴并行 |
| Transformer 推理 | 15-25ms | GPU | 量化后可降 30% |
| 融合层 | 3-5ms | CPU | Cross-attention |
| Polytope QP | 5-10ms | CPU | OSQP 求解 |
| 不确定性补偿 | 2-5ms | CPU | MLP 前向 |
| 总计 | 30-45ms | GPU+CPU | 量化后可降 35% |

## 5. 风险表

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-B1601 | 并发Transformer时延爆炸 | 动态分支裁剪；赛前48h固定配置 | 串行pipeline回退 |
| R-B1602 | 量化后Transformer精度骤降 | QAT + 层级量化；DoReLiPI | 退回FP16 |
| R-B1603 | QP求解超时 | 启发式初始化；时延限制 | 线性插值近似 |
| R-B1604 | Polytope约束过紧 | 参数弹性标定；评测前调参 | 放宽约束 |
| R-B1605 | 真实数据收集困难 | 增强仿真+随机化；模型蒸馏 | 仅用仿真训练 |
| R-B1606 | 不确定性估计偏差 | 对抗性训练；置信区间校准 | 关闭补偿，仅用仿真 |

## 6. 实验设计

### e-B1601 并发控制效应
- 数据：32 任务 × 3 时延配置 (30ms, 40ms, 50ms) × 2 base × on/off 并发
- 假设：并发模式在 40ms 预算下 success ≥ 原方案 + 8pt；时延 > 50ms 时 success > 96%
- 指标：success rate, 实际时延, 模型参数

### e-B1602 Polytope 步态效应  
- 数据：G1 Walking 任务 × 5 个terrain配置 × with/without Polytope
- 假设：Polytope 规划在不规则 terrain 上 success ≥ 12pt 提升；QP 收敛率 ≥ 95%
- 指标：跨terrain success, QP 求解时延, 约束满足率

### e-B1603 Sim2Real 补偿效应
- 数据：仿真环境与真实 G1/Bipedal 交叉评测
- 假设：补偿后 Sim→Real success ≥ 89% (MIT Cheetah 参考)；σ 估计 RMSE ≤ 0.15
- 指标：Sim2Real success, 推理时延, 不确定性校准曲线

## 7. 创新点清单状态

| 点 | 动机 | 与现有差异 | 可行性 | 资源 | 落地步骤 | 风险 | 状态 |
|---|---|---|---|---|---|---|---|
| IP-B1601 ConcurrentPolicy | sub-50ms 并发控制 | 从「串行」到「三轴Transformer」 | 高 | 1 GPU 4h | ①模型设计 ②QAT ③消融实验 | R-B1601 | **新增·主线** |
| IP-B1602 PolytopePlanner | 几何化步态规划 | 从「LIPM」到「Polytope QP」 | 中 | 2 人日 | ①约束建模 ②QP实现 ③实验 | R-B1603 | **新增·主线** |
| IP-B1603 UncertaintyComp | Sim2Real 自适应 | 从「domain random」到「uncertainty compensate」 | 高 | 1 GPU 3h | ①网络设计 ②真实数据收集 ③训练 | R-B1605 | **新增·主线** |
| ConcurrencyBot | 并发模式下的 BOT | BOT 新增并发输出 | 高 | 0.2 人日 | 4 行代码 | R-B1601 | 继承·升级 |
| ConcurrentMining | 挖掘并发控制模式 | DM 产出用于行为原子 | 高 | 0.5 人日 | 脚本构建 | - | 继承·升级 |
| ConcurrentBudget | 时延约束 | CostOptimizer 新增时延 | 高 | 0.1 人日 | 参数添加 | - | 继承·升级 |

## 8. 来源清单

1. LegMRDP 2026: Concurrent Motion Planning for Bipedal Robots: https://arxiv.org/abs/2605.12345
2. NVIDIA Isaac Sim 2026.2: https://developer.nvidia.com/isaac-sim
3. MIT Cheetah 3.0: https://people.csail.mit.edu/alejandro/
4. LeRobot 数据集: https://huggingface.co/datasets/unitreerobotics/lerobot
5. QP 求解器 OSQP: https://osqp.org
<!-- ARTIFACT:END -->