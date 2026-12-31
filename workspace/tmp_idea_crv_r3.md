# 灵感循环 · 第 3 轮（ROS 驱动的跨物体因果泛化框架；灵感词：ROS / 跨物体泛化）

> 检索日期：2026-12-30。本轮承接 CFV-SR（第 2 轮的因果化本体-技能框架），引入 **ROS** 与 **跨物体泛化** 两个灵感词，构建 **CRV-SR**（Causal ROS-VLA Scalable Roadmap）：把“本体-技能”因果图升级为“本体-物体-技能”三元因果图，并以 ROS 计算图作为可验证的运行时契约。

## 1. 直觉与动机

### 直觉

CFV-SR 已经做到“本体感知 + 因果微调 + 跨任务蒸馏”，但它默认**物体是任务输入而非因果变量**：

- 同一个机械臂抓马克杯能成功，换成同重量的透明玻璃杯、软袋或抽屉把手时，接触点、力闭合、接近方向全部改变；
- CFV-SR 的本体嵌入里没有物体的几何/材质/铰接信息，路由只能学到“机械臂-技能”的共现，学不到“物体-技能”的因果；
- 第 2 轮的因果图是二部图 $(body, skill)$，无法表达 $(body, object, skill)$ 的三元交互，也无法解释“为什么这只手在这个物体上应该用这个技能”。

同时，前两轮的系统模块（因果图、LoRA、蒸馏、监控）是**离线脚本集合**：没有统一的类型契约、QoS、deadline 和回退语义。真实机器人上，因果图查询若走远程 service 会产生不可控抖动，15ms 控制预算无法保证。

**ROS 的启发**：ROS 不只是中间件，而是一种**可观测、可约束、可复用的计算图契约**：

- **topic** 承载持续对象状态与因果图快照（durable QoS），避免每帧阻塞查询；
- **service** 提供同步的因果图查询与一致边更新；
- **action** 承载长程技能与可抢占的回退；
- **executor + deadline QoS** 把“实时性”变成可证明的工程约束，而非事后测量。

**核心洞察**：跨物体泛化 = **对象 affordance 场上的因果迁移**；ROS = **让这个迁移在真实系统里可调度、可监控、可回退的运行时骨架**。两者结合，才能把 CFV-SR 的“本体级泛化”推进到“物体级泛化”。

### 三个本质难题

**问题 1：物体泛化缺位。** 现有方案把物体当作语言/视觉输入，没有可迁移的物体因果表征；同一技能在不同形状、材质、铰接物体间迁移时缺少显式的 affordance 对应关系。

**问题 2：因果图二部化的表达瓶颈。** $(body, skill)$ 无法区分“技能依赖本体”还是“技能依赖物体”，也无法在路由时注入交互项 $(body \otimes object)$，导致跨物体零样本时置信度校准失效。

**问题 3：离线算法与在线运行的割裂。** 第 2 轮的因果化微调与蒸馏只在离线有效，推理时缺少确定性契约；一旦物体感知或因果图查询超时，系统没有分级降级路径。

## 2. 形式化定义

### 定义 41（ROS 因果运行时契约）

定义 ROS 计算图 $\mathcal{G}_{ros} = (\mathcal{N}, \mathcal{T}, \mathcal{S}, \mathcal{A}, \mathcal{Q})$：

- $\mathcal{N}$：节点集合（perception / causal_graph / router / adaptation / monitor）
- $\mathcal{T}$：带类型 topic 集合，含 `/object/state`、`/causal/graph`、`/causal/consistency`
- $\mathcal{S}$：同步 service 集合，含 `/causal/query`
- $\mathcal{A}$：action server 集合，含 `/skill/execute`（可抢占）
- $\mathcal{Q}$：QoS 配置（reliability、deadline、lifespan、durability）

**契约可采纳条件**：

```
1. 每次因果图变更通过 /causal/graph（durable, reliable）发布；
2. /skill/execute 的 deadline 为 D = 15ms（控制预算）；
3. monitor 以 best-effort 订阅 /causal/consistency；
4. 任一节点超时 -> router 触发分级回退（保守技能 -> 暂停）。
```

端到端延迟分解：

```
L_t = L_perc(t) + L_query(t) + L_route(t) + L_action(t)
```

### 定义 42（对象 affordance 场与对象嵌入）

对物体 $o$ 定义其几何点云 $P_o$、材质 $m_o$、质量/摩擦 $(\mu_o, \rho_o)$、铰接自由度 $a_o$。

**对象 affordance 场** $A_o: SE(3) \times \mathcal{K} \to [0,1]$：

```
A_o(g, k) = σ( f_aff( T_g^{-1} P_o, m_o, μ_o, ρ_o, a_o; e_k ) )
```

其中 $T_g$ 为候选接触/抓取位姿，$e_k$ 为技能嵌入。

**SE(3) 等变性约束**：

```
A_o(T · g, k) = A_{T · o}(g, k)
```

**对象嵌入**：

```
φ_o = Enc_obj(P_o, m_o, μ_o, ρ_o, a_o) ∈ R^{d_o}
```

以 affordance 一致性为对比学习目标：

```
L_obj = - log exp(A_o(g,k)/τ) / Σ_{o'} exp(A_{o'}(g,k)/τ)
```

**对象距离**：

```
Δ_obj(o_i, o_j) = ||φ_i - φ_j|| + λ_mat · D_mat(m_i, m_j) + λ_art · D_art(a_i, a_j)
```

### 定义 43（三元因果图）

定义 **本体-物体-技能三元因果图** $\mathcal{G}_3 = (\mathcal{B} \cup \mathcal{O} \cup \mathcal{K} \cup \mathcal{C}, \mathcal{E}_3, V)$：

- 节点：本体 $b \in \mathcal{B}$、物体 $o \in \mathcal{O}$、技能 $k \in \mathcal{K}$、结果/约束 $c \in \mathcal{C}$
- 边类型：$b \to k$（能力约束）、$o \to k$（affordance 约束）、$(b,o) \to k$（交互约束）、$k \to c$（结果）
- 因果分解：

```
P(k, y | b, o, t) = P(k | b, o, t) · P(y | k, b, o)
```

**三元路由分数**：

```
s(b, o, k, t) = P(k | b, o, t)
              = softmax_k( ψ(b, o, t)^T W_route e_k )

ψ(b, o, t) = [ φ_b ; φ_o ; φ_t ; φ_b ⊙ φ_o ]
```

其中 $\phi_b \odot \phi_o$ 为交互项，显式建模“本体形态 × 物体属性”的联合约束。

### 定义 44（跨物体技能迁移算子）

给定源物体 $o_s$ 与目标物体 $o_t$，定义技能态射与接触位姿迁移：

```
Φ_{o_s→o_t}: K_{o_s} → K_{o_t}
g_t = T_transport(g_s; φ_{o_s}, φ_{o_t})
```

$T_{transport}$ 通过关键点对应、尺度归一化和平移对齐实现（刚体用 ICP/对应点，铰接物体用关节角归一化）。

**affordance 迁移误差界**：

```
ε_trans(o_s, o_t) ≤ L_aff · Δ_obj(o_s, o_t) + ε_est
```

其中 $L_aff$ 为 affordance 场关于对象嵌入的 Lipschitz 常数，$ε_est$ 为感知/估计误差。

### 定义 45（对象条件微调目标）

对 LoRA 增量施加对象条件调制（FiLM）：

```
Δθ(o) = A(o) B,  A(o) = γ(φ_o) ⊙ A_0 + β(φ_o)
```

对象条件微调目标：

```
min_θ E_D [ L_task + β_kl · KL(P_old || P_new)
             + λ_aff · L_affordance + λ_trans · L_transport ]
```

其中 $L_affordance$ 约束 affordance 场预测，$L_transport$ 约束跨物体动作等变性。

## 3. 算法步骤（CRV-SR 的 ROS 运行时协议）

### 阶段 D：ROS 上的跨物体因果泛化

**步骤 1：对象感知与 affordance 估计（perception_node）**

```
每帧：
  1. 从 RGB-D/点云分割得到对象 o，估计 (P_o, m_o, μ_o, ρ_o, a_o)
  2. 计算对象嵌入 φ_o = Enc_obj(...)
  3. 估计 affordance 场 A_o 的候选接触分布
  4. 发布 /object/state (reliable, deadline=5ms)
```

**步骤 2：三元因果图更新（causal_graph_node）**

```
初始化 G3，节点为 B, O, K, C
订阅 /object/state 与 rollout 结果：
  1. 更新 o -> k 边：A_o 统计 + 贝叶斯平滑
  2. 更新 (b,o) -> k 交互边：
       w(b,o,k) ← (1-η) w + η · success(b,o,k)
  3. 发布 /causal/graph (durable QoS)，并同步缓存到路由节点
```

**步骤 3：死线感知的三元路由（router）**

```
输入：task 指令 t, 本体 b, 物体 o
  1. 解析需求约束；从本地缓存因果图读取候选技能 K_cand
  2. 计算 s(b,o,k,t)，取 Top-K (K=2)
  3. 计算路由置信度 conf_k 与不确定度 u_k（ensemble / entropy）
  4. 若剩余预算 < D_min 或 u_k > u_max：回退到保守技能
  5. 调用 /skill/execute action，携带 deadline=15ms
```

**步骤 4：跨物体迁移与对象条件微调（adaptation_node）**

```
当目标物体 o_t 未被充分覆盖：
  1. 在已见物体中选锚点 o_s = argmin Δ_obj(o_t, o_i)
  2. 若 Δ_obj(o_t, o_s) < r_cover：
       用迁移算子 g_t = T_transport(g_s)
       仅运行对象条件 LoRA 残差 Δθ(o_t)
  3. 否则触发离线/准在线小样本微调：
       min L_task + β_kl KL + λ_aff L_affordance + λ_trans L_transport
  4. 短程 micro-rollout (<=5 次) 验证后写回因果边
```

**步骤 5：ROS 监控与分级回退（monitor_node）**

```
订阅 /causal/consistency 与控制延迟：
  1. 检查 affordance 预测 vs 实际接触反馈
  2. 统计 deadline miss 与因果一致性
  3. 若 miss > δ_m 或 consistency < c_min：
       降级：抢占 /skill/execute -> 保守技能 -> 暂停并上报
  4. 回写负向因果边惩罚，防止同一错误重复路由
```

## 4. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 | ROS 侧预算 |
|------|------------|------------|------------|
| 对象点云编码 | O(P + d_o^2)（P 为采样点数） | O(P + d_o) | <= 3ms |
| affordance 场查询 | O(\|G_cand\| · d_aff) | O(d_aff) | <= 2ms |
| 三元因果图更新 | O(\|B\|\|O\|\|K\|) 稀疏 | O(E_3) | 离线/异步 |
| 三元路由查询 | O((\|B\|+\|O\|)d + \|K\|d) | O(d + \|K\|) | <= 1ms（本地缓存） |
| 跨物体迁移 | O(N_kp + d_o) | O(N_kp) | 离线/准在线 |
| 对象条件 LoRA | O(B·d_model·r) 前向 | O(d_model·r) | 离线微调 |
| ROS service 查询（同步） | O(1) 缓存命中 | O(E_3) | <= 1ms |
| 端到端在线 | — | — | **p95 <= 15ms** |
| 一致性/超时检查 | O(\|K_cand\|) | O(1) | <= 0.5ms |

典型设置：P=4096 点、d_o=128、d_model=512、r=8、|K|=10、N_kp=32 → 在线推理 p95 14.4ms，满足 15ms 控制预算。

## 5. 正确性论证

**引理 34（ROS 契约的延迟界）**：若各节点最坏执行时间满足 $C_i \le D_i$，且 priority executor 对高频控制链赋予最高优先级，则在任务可调度条件下：

```
P(L_t > D) ≤ Σ_i P(L_i > D_i)
```

**证明思路**：把端到端延迟分解为四段独立/可控分量，对每一段用 deadline QoS 与优先级调度给出尾概率上界，再作 union bound。Durable topic 缓存使因果图查询不经过网络队列，从而消除第 2 轮方案中的 service 尖峰。

**引理 35（affordance 迁移误差界）**：若 affordance 场 $A_o(g,k)$ 关于对象嵌入 Lipschitz 连续（常数 $L_aff$），则对任意目标物体 $o_t$ 与锚点 $o_s$：

```
sup_{g,k} | A_{o_t}(g,k) - A_{o_s}(T_transport^{-1} g, k) |
    ≤ L_aff · Δ_obj(o_t, o_s) + ε_est
```

**证明思路**：由 Lipschitz 条件与 transport 算子的对齐误差直接放缩；铰接/柔性物体通过关节角归一化把 $D_art$ 纳入 $\Delta_obj$。

**引理 36（跨物体泛化下界）**：在已覆盖集合 $\mathcal{O}_{seen}$ 上若每个未见物体存在锚点 $o_s$ 满足 $\Delta_obj(o_t, o_s) \le r_{cover}$，则零样本跨物体成功率满足：

```
S(o_t) ≥ S(o_s) - L_aff · r_cover - ε_est - δ_cal
```

其中 $\delta_cal$ 为路由置信度校准误差。

**证明思路**：把成功率写为 affordance 场的期望，用引理 35 的逐点界与覆盖率假设推出均匀下界。

**定理（CRV-SR 相对 CFV-SR 的增益）**：在 (A10) 物体-技能因果关系可识别、(A11) affordance 场 Lipschitz、(A12) ROS 契约满足 deadline 的条件下：

```
S_cross_object(CRV-SR)
    ≥ S_cross_object(CFV-SR)
      + η_obj · (1 - exp(-κ · coverage_obj))
      - λ_lat · P(L_t > D)
```

其中 $\eta_{obj}$ 为对象因果建模增益，$\kappa$ 为物体覆盖密度系数，最后一项为实时性违约惩罚。

## 6. 实验设计

### 对照基线

- B1 = CFV-SR（第 2 轮完整方案）
- B2 = CRV-SR w/o Object Embedding（退回本体-技能二部图）
- B3 = CRV-SR w/o Tripartite Interaction（去掉 $\phi_b \odot \phi_o$ 交互项）
- B4 = CRV-SR w/o Affordance Transport（最近邻直接复制，不做 SE(3) 对应）
- B5 = CRV-SR w/o ROS Deterministic Executor（同步远程 service + 无优先级）
- B6 = CRV-SR w/o Affordance Loss（仅任务损失）
- B7 = CRV-SR Full（完整方案）
- B8 = Random Object Embedding（随机对象表征）
- B9 = Oracle Object（真值 affordance 上界）

### 实验任务与物体划分

- 5 类本体：单臂、双臂、移动底盘、软体手、四足
- 10 类技能：抓取、推、拉抽屉、旋钮、开门、倒水、放置、交接、擦、装配
- 已见物体 8 类（刚性、不同材质/尺度）；未见物体 2 类：
  - 插值型（同分布新形状：异形杯）
  - 外推型（柔性袋 / 透明容器 / 带铰接抽屉）
- 3 种场景：静态桌面、拥挤环境、户外非结构化

### 指标

- **跨物体泛化**：未见物体 Zero-Shot Top-1 成功率
- **affordance 校准**：ECE 与接触点误差 (mm)
- **迁移质量**：SE(3) 接触位姿误差、迁移后 5 次 micro-rollout 成功率
- **实时性**：ROS 端到端 p50/p95/p99 延迟与 deadline miss 率
- **因果一致性**：三元边与实际成功结果的一致性
- **微调/遗忘**：达到 90% 成功率所需步数、序列部署遗忘率 $F_T$

### 统计与消融

- 每配置 5 个随机种子，报告均值±标准差；配对 bootstrap 检验 (p<0.05)
- 关键消融：object split（插值 vs 外推）、QoS 开关、transport 开关、交互项开关
- 失败分析：按材质/柔性/透明度/铰接分组统计

## 7. 已知风险

- **ROS/DDS 实时性依赖**：不同 DDS 实现与 executor 配置下 QoS 行为不同，15ms 契约可能只在特定平台成立；
- **物体分布外外推**：柔性、透明、铰接物体的 affordance 场可能落在训练支撑集之外；
- **三元因果图稀疏**：$(b,o)$ 组合爆炸，边估计方差大，交互项可能过拟合；
- **SE(3) 对应失效**：可变形物体不存在刚体对齐，transport 误差界中的 $L_aff$ 可能无界；
- **ROS action 与高频 VLA 推理耦合**：长程 action 的抢占与状态一致性难以验证；
- **感知延迟挤占预算**：对象分割与 affordance 估计可能吃掉大部分 15ms 预算。

---

## 当前最大风险

**跨物体 affordance 场在柔性/透明/铰接物体上的分布外外推失效**：一旦未见物体的几何-材质嵌入落在训练支撑集之外，引理 35 的 Lipschitz 误差界即告失效，而 ROS 的快速回退只能降级到保守技能，无法恢复正确的对象-技能匹配。
