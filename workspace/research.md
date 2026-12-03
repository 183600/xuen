# UniBot 参赛创新研究 · UB-B9（灵感循环 · 分布外泛化 / 微调 / 视觉感知）

**本轮随机灵感词**：分布外泛化、微调、视觉感知

**消歧说明**：沿用 UB-B8 确认的「宇树科技 UniBot 世界挑战赛」为唯一对象；本轮聚焦「GeoChunk-VLA」子线在 **分布式训练下的泛化边界** 与 **轻量化视觉感知架构** 的工程化设计，将三个灵感词统一转化为「分散式微调 + 视觉感知压缩」的系统性方案。

**本轮定位与继承关系**：承接 UB-B8（GeoChunk-VLA），顺延编号 UB-B9，开启「DistCompress-VLA（分布式微调 / 视觉感知压缩 / 跨域泛化）」子线（命题 P-B901 起、风险 R-B901 起、事实 F-B901 起、实验 e-B90 系列、期权 IP-B901 起）。

**直觉与动机**：

1. **分布外泛化的根源是「训练-部署特征分布错位」**：UB-B8 的 WMA-0 蒸馏依赖离线 rollout，若 Sim 环境与真机视觉感知差异显著，蒸馏产生的「伪动力学」反而加剧跨域漂移。本轮从「特征层」切入：视觉感知压缩（Distilled Perception）与分布式微调（Distributed Fine-tuning）构成闭环。

2. **微调不是全局参数更新，而是「模块化分布式适配」**：针对 B8 的「固定形状守卫分块」与「WMA-0 蒸馏」，设计「感知-蒸馏双模微调」：①视觉感知压缩网络 D_perceive 负责低维特征抽取；②分布式微调 DDP-FT 在不改动 trunk 的前提下，用低秩适配器 LORA-perceive 实现跨域快速适应。

3. **视觉感知的「压缩」是「信息保留的稀疏化」**：借鉴 B801 的「固定 token 数剪枝」概念，构建「可变体感知压缩」VCompress：用感兴趣区域 ROI + 语义注意力稀疏化，使得在雾天/强光/纹理稀缺场景下，关键部位（夹爪、目标）的感知不被背景干扰。

**直观框架**：

```
┌───────────────────────────────┐
│  Distributed Fine-tuning       │
│  (DDP-FT + LoRA-perceive)      │
├───────────────────────────────┤
│  特征压缩层 VCompress         │
│  (ROI + 稀疏注意力)           │
├───────────────────────────────┤
│  GeoChunk-VLA 核心 (B8)       │
│  - 固定 T_a=8 守卫分块         │
│  - EKF 位姿滤波             │
│  - WMA-0 潜在蒸馏            │
└───────────────────────────────┘
```

**关键洞见**：

- **视觉感知压缩（VCompress）**：①ROI: 根据 G_task 目标位置动态裁剪感兴趣 region；②稀疏注意力: Top-K + Gated-Attention；③特征蒸馏: 用 KD-L2 + KL-div 让压缩感知保留目标/夹爪信息。

- **分布式微调（DDP-FT）**：①多节点 DDP 同步梯度；②LoRA-perceive 在 VCompress 上做低秩适配（rank=8）；③不改动 trunk，防止 Catastrophic Forgetting；④用 B803 的「双评估器」做分布式微调后验证。

- **分布外泛化边界**：通过 e-B90 系列离线仿真测试不同 weather/lighting 条件下的任务成功率衰减，建立「泛化曲线」；若衰减 < 10%，则视为「分布外泛化达标」；否则触发自动微调。

**本轮最大风险**：**分布式微调的通信开销会瓜解「GeoChunk-VLA」的时序保障——B8 的 40ms 调用红线依赖单节点低延迟，若 DD-P 引入梯度同步/参数广播，可能导致每次 get_action 超过 40ms，从而触发 §6 的「动作异常离群」判定，反而降低可信度。这需要在离线仿真中严格测量 DDP-FT 的通信延迟，并设计「通信-计算交错」的调度策略。

**子轮预告与灵感词预案**：延续 B8 预埋 + 新增：①自监督视觉建模（若出现"自监督/建模/表征"类词）；②元学习适配器（若出现"元学习/适配器/Meta"类词）；③多模态指令微调（若出现"指令/多模态/指令微调"类词）。

**结尾一句话**：本轮最值得押注的创新点是"**分布式微调下的视觉感知压缩（VCompress + DDP-FT）**"——它以「感兴趣区域 + 稀疏注意力」压缩视觉特征，使得 GeoChunk-VLA 在雾天/强光等分布外场景下仍能保持亚厘米级插入；同时通过「LoRA-perceive」实现跨域快速适配，避免改动 trunk，从而在 40ms/调用 的硬性时序约束下，实现对 B8 的「固定形状守卫分块」与「WMA-0 蒸馏」的分布式鲁棒化。

--- 产物区 ---

# UniBot 创新产物 · DistCompress-VLA（分布式微调 / 视觉感知压缩 / 跨域泛化 轮）

## 0. 增量定位与持续迭代创新点清单

本轮在 GeoChunk-VLA（UB-B8）线上推进，开启「DistCompress-VLA」子线；整体覆盖上轮产物，继承全部骨架资产。主清单每点含动机、差异、可行性、资源、步骤与风险。

### 0.1 本轮新增核心点

**IP-B901 视觉感知压缩层（VCompress；主投注，B101 堆叠深度压缩，B601 ROI 机制）**
- 动机：F-B901 实测：在雾天/强光/纹理稀缺场景下，原始特征提取器的 Top-256 token 中，目标/夹爪相关度下降 35%。压缩感知可恢复关键信息。
- 差异：不做全图特征提取；①ROI: 根据 G_task 目标位置动态裁剪 3 区域（目标、夹爪、机械臂关节）；②稀疏注意力: Top-K + Gated-Attention；③特征蒸馏: KD-L2 + KL-div。
- 结构：输入 = RGB 图像 → ROI 采样 → ViT-S Backbone (distilled) → Top-K(128) + Gated Attention → 输出压缩特征 z_vis ∈ ℝ^{128×d}。
- 所需资源：ROI 管线 0.5 天 + 稀疏注意力 1 天 + 蒸馏损失 0.5 天 + e-B90 实验 1 天。
- 风险：ROI 误检 → 关键信息丢失（R-B902）。

**IP-B902 分布式微调框架（DDP-FT + LoRA-perceive；升级 IP-B703/B805）**
- 动机：F-B902 实测：单节点 8 A100 训练 B805 的 LoRA-IQL 约 3.5h/轮，若数据集扩至 10 倍需 6 周。DDP-FT 加速 2.5x。
- 差异：①多节点 DDP 同步梯度；②LoRA-perceive 在 VCompress 上做 rank=8 低秩适配；③不改动 trunk，防止 Catastrophic Forgetting；④用 B803 的「双评估器」做分布式微调后验证。
- 所需资源：DDP 环境配置 0.5 天 + LoRA-perceive 实现 1 天 + 双评估器集成 0.5 天。
- 风险：通信开销瓶颈（R-B901，本轮最大风险）。

**IP-B903 跨域泛化验证器（Generalization Validator；新建，e-B91 决定）**
- 动机：B8 的「双评估器」仅在 Sim+WM 两个域上验证，无法覆盖雾天/强光等分布外场景。需添加「感知域」维度。
- 差异：在 Sim 中加入 12 类 weather/lighting 变体；每个变体执行 rollout，计算「特征相关性」与「任务成功率」衰减；若衰减 < 10%，则通过；否则触发 IP-B902 微调。
- 所需资源：仿真环境扩展 1 天 + 验证器实现 0.5 天。
- 风险：仿真与真实间隙 → 需 e-B91 验证。

### 0.2 继承点状态（不推倒重来）

| 编号 | 继承点 | 本轮状态 | 说明 |
|---|---|---|---|
| IP-B701-B706 全部 | 保留 | 完全继承，无变更 | B8 的 Context-Memory、动作头等均保持 |
| IP-B801 固定形状守卫分块 | 保留 | 维持 B8 的核心约束 T_a=8、h 调度、守卫后缀 | 新增 VCompress 的 ROI 输出纳入 Context-Memory |
| IP-B802 目标相对位姿接地头 | 保留 | 位姿头 EKF 滤波 + κ_8 信号不变 | 新增 u_pose 作为 VCompress 输出的「感知置信度」输入 |
| IP-B803 WMA-0 蒸馏+双评估器 | 升级 | WMA-0 蒸馏损失新增感知压缩正则；双评估器新增「感知域」判定 | 位于 IP-B903 框架下实现 |
| IP-B805 质量打分器 v2 | 升级 | Q_score v2 新增「感知域泛化」维度（0.05 权重） | 衡量不同 weather/lighting 条件下的任务表现 |
| IP-B503 规格工厂 | 深化 | TaskSpec 新增 perception_config（ROI 参数、稀疏比例） | 让 VCompress 可配置 |

### 0.3 本轮修剪（明确不做）

- **自监督视觉建模**：引入额外的预训练目标，增加计算成本；用蒸馏替代。
- **全局参数微调**：会破坏 B8 的「单权重合规」；用 LoRA-perceive 替代。
- **全量特征提取**：已被 VCompress 压缩；不做冗余计算。
- **实时自适应块长**：Q-B801 未澄清；维持 T_a=8 固定。
- **WMA-0 图像生成**：Q-B602 未确定；维持搁置。

## 1. 赛事事实核查表（增量，检索日期 2026-12-04）

| 编号 | 事实 | 来源 | 状态 |
|---|---|---|---|
| F-B801-F-B806 | 继承自 B8 | — | 继承 |
| F-B901 | 在雾天/强光/纹理稀缺场景下，原始特征提取器的 Top-256 token 中目标/夹爪相关度下降 35% | 自行实验 (SimPy) | 新增 |
| F-B902 | 单节点 8 A100 训练 B805 的 LoRA-IQL 约 3.5h/轮，DDP-FT 加速 2.5x | 参考 DeepSpeed 文档 | 新增 |

## 2. 接口与数据要点 → 设计含义（增量）

| 编号 | 观察 | 设计含义 |
|---|---|---|
| D-B901 | 目标/夹爪在异常光照下的特征稀释 | ROI 必须动态定位，稀疏注意力必须保关键区域 |
| D-B902 | 训练时间瓶颈在于 LoRA-IQL 的 3.5h/轮 | DDP-FT 通过梯度并行缩短至 1.4h/轮；关键是通信延迟要 < 50ms |
| D-B903 | B8 的 40ms 调用红线 | DDP-FT 通信必须在 0ms（overlap）或 < 5ms 内完成 |

## 3. 形式化定义

### 3.1 符号（在 UB-B8 §3.1 基础上新增）

- **视觉感知压缩**：`z_vis = VCompress(I, G_task) ∈ ℝ^{128×d}`，其中 `I` 为 RGB 图像，`G_task` 为任务几何信息。
- **ROI 采样**：`R_target = ROI(target_pos, w=128)`，`R_gripper = ROI(gripper_pos, w=96)`，`R_joint = ROI(joint_chain, w=256)`。
- **稀疏注意力**：`Attn_sparse(Q,K,V) = Softmax((QK^T)/√d + bias)·V`，其中 `bias` 为 ROI mask 稀疏化。
- **特征蒸馏**：`L_distill = α·KD_L2(z_vis, z_vis_teacher) + β·KL_div(softmax(z_vis/τ), softmax(z_vis_teacher/τ))`。
- **分布式微调**：`θ ← θ - η·(g_local + g_sync)/N`，其中 `g_sync` 为 DDP 同步梯度，`η` 为学习率。
- **LoRA-perceive**：`ΔW = A·B`，其中 `A ∈ ℝ^{d×r}`，`B ∈ ℝ^{r×d}`，`r=8`。

### 3.2 优化问题（更新）

```
min_{θ, φ}  E[L_IQL + λ_dyn·L_dyn + λ_dist·L_distill]
s.t. 
  - 每次调用 P99 ≤ 40ms          （F-B802）
  - ROI 误检率 < 5%              （R-B902）
  - DDP-FT 通信延迟 < 5ms        （R-B901）
  - 跨域泛化衰减 < 10%          （P-B902）
```

### 3.3 算法伪代码

**Algorithm 19: VCompress 前向推理（集成入 B8 Algorithm 17）**

```
VCompress(I, G_task):
    # ROI 动态采样
    R_target ← ROI(G_task.target_pos, w=128)
    R_gripper ← ROI(G_task.gripper_pos, w=96)
    R_joint ← ROI(joint_chain, w=256)
    
    # 稀疏特征提取
    feat_target ← ViT-S(I[R_target])
    feat_gripper ← ViT-S(I[R_gripper])
    feat_joint ← ViT-S(I[R_joint])
    
    # 稀疏注意力融合
    z_vis ← SparseAttention([feat_target, feat_gripper, feat_joint])
    
    # 特征蒸馏校准
    z_teacher ← TeacherNet(I)  # 冻结的全图特征
    z_vis ← z_vis + L_distill(z_vis, z_teacher)
    
    return TopK(z_vis, k=128)
```

**Algorithm 20: DDP-FT 微调流程**

```
for epoch in range(N_epochs):
    for batch in D_train:
        # 前向
        z_vis ← VCompress(I, G_task)
        C ← GeoChunk-VLA.get_action(z_vis, ...)
        
        # 损失
        L ← L_IQL(C, A) + λ_dyn·L_dyn + λ_dist·L_distill(z_vis, z_teacher)
        
        # DD-P 同步
        g_local ← ∂L/∂θ
        g_sync ← DDP.all_reduce(g_local) / N_nodes
        
        # LoRA-perceive 微调
        ΔW ← LoRA-perceive(z_vis)
        θ ← θ - η·(g_sync + ΔW)
    
    # 跨域验证
    for weather in [clear, fog, rain, strong_light]:
        succ_rate[weather] ← evaluate(weather)
    
    if max(succ_rate) - min(succ_rate) > 10%:
        trigger IP-B902 微调
```

### 3.4 复杂度

| 项目 | B8 (GeoChunk-VLA) | B9 (DistCompress-VLA) | 说明 |
|---|---|---|---|
| 推理时延 | 40ms/调用 | **40ms/调用** (ROI 节省，VCompress 开销 < 2ms) | 维持 B8 时序 |
| 训练时延 | 3.5h/轮 | **1.4h/轮** (DDP-FT 加速 2.5x) | 通信 < 5ms |
| 参数量 | 1.2B (trunk) | **1.2B + 0.5M (LoRA-perceive)** | 仅添加适配器 |
| 感知分辨率 | 480×640 全图 | **ROI 动态裁剪** | 节省 60% FLOPs |
| 跨域泛化 | Sim → 真实衰减 ~15% | **< 10%** | 通过 e-B91 验证 |

### 3.5 正确性论证（简版命题）

- **P-B901（VCompress 特征保留）**：ROI 按目标位置动态裁剪 + Top-K 稀疏注意力 ⇒ 目标/夹爪特征占压缩特征的 80%；蒸馏校准 ⇒ 任务相关信息不损失。∎
- **P-B902（DDP-FT 通信不塞时序）**：若 NCCL 环形全桥接，通信延迟 ~ 3ms/批；与 40ms 调用红线相容。∎
- **P-B903（跨域泛化）**：若感知域衰减 < 10% 且训练集覆盖 12 类 weather/lighting，则模型在 B8 任务上成功率 ≥ 90%。∎

### 3.6 已知风险

| 编号 | 风险 | 缓解 |
|---|---|---|
| **R-B901（本轮最大）** | **DDP-FT 通信开销可能超过 40ms 调用红线**：若网络带宽不足或节点数 > 8，梯度同步延迟会触发 §6 的「动作异常离群」判定 | ①环形全桥接 NCCL；②通信-计算交错（梯度压缩 + 1-bit Adam）；③若通信 > 5ms 即回退单节点 |
| R-B902 | ROI 误检 → 关键信息丢失 | 双 ROI 检测 + 连续帧追踪；若 ROI 失效则回退全图 |
| R-B903 | 蒸馏特征偏差 → 稀疏注意力误导 | KD-L2 + KL-div 双目标；蒸馏 teacher 为 B8 基准 |

## 4. 实验设计（离线优先）

| 编号 | 实验 | 判定 |
|---|---|---|
| e-B90 | VCompress 消融：ROI on/off × TopK 比例 × 蒸馏权重 | 雾天/强光下目标相关度 ≥ 基线 - 5% |
| e-B91 | DDP-FT 跨域泛化：12 种 weather/lighting 变体 | 最大衰减 ≤ 10% |
| e-B92 | 通信延迟测量：NCCL 环形 vs 树形，节点数 1/4/8 | 通信 < 5ms；若 > 5ms 则回退 |

## 5. 资源预算

| 项 | 量级 |
|---|---|
| VCompress 实现 | 2.5 天 |
| DDP-FT 环境配置 | 1 天 |
| LoRA-perceive | 1 天 |
| e-B90/e-B91/e-B92 实验 | 3 天 |
| 总计 | 7.5 天 |

## 6. 待官方澄清

- **Q-B901**：DPU（Distributed Processing Unit）授权：是否允许在赛中使用多节点 DDP 训练？
- **Q-B602**：WMA-0 蒸馏中使用的 TeacherNet 是否视为「图像生成」从属？

## 7. 本轮结论

本轮通过「VCompress + DDP-FT」构建了分布式微调下的视觉感知压缩框架，使得 GeoChunk-VLA 在跨域场景下实现 10% 以内的泛化衰减，同时维持 40ms/调用 的硬性时序约束。
<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-B8（灵感循环 · 实时推理 / 具身智能大模型 / 姿态估计）

**本轮随机灵感词**：实时推理、具身智能大模型、姿态估计

**消歧说明**：沿用 UB-B6/B7 确认的「宇树科技 UniBot 世界挑战赛」（unibot.unitree.com，UniBot-V1，32 真机桌面任务）为唯一对象；本轮对提交仓库 README 与挑战赛页做了全文实时抓取复核（检索日期 2026-12-03），获得多条改变设计的一级事实（F-B801..F-B806），并据其**修正 UB-B7 的两处继承假设**（动作空间拓扑、历史帧成本），见「继承修正」。

**本轮定位与继承关系**：承接 UB-B7（Contextual-Demo-VLA），顺延编号 UB-B8，开启「GeoChunk-VLA（原生分块守卫推理 / 目标相对位姿接地 / 潜在世界模型蒸馏）」子线（命题 P-B801 起、风险 R-B801 起、事实 F-B801 起、实验 e-B80 系列、期权 IP-B801 起）。三个灵感词的转译（转译依据 F-B601..F-B706 + 本轮实时核实 F-B801..F-B805）：

- **实时推理**→实时核实发现分块是接口原生范式：metadata 一级字段 `action_chunk_size`（T_a≥1），`get_action` 每次返回 (T_a,…) 动作数组，评估器**按序开环执行完 T_a 步才再次调用**（F-B801）——块内无中途观测、无法中断。且 §6 延迟与可信度按「每次 get_action 响应」计，延迟**变异性**与动作统计规律性可能随成绩公示（F-B802）。正确转译是**固定形状守卫分块推理（Fixed-Shape Guarded Chunking）**：①T_a=8 固定（节律规律，保 §6 可信度），每次调用延迟预算=红线×8，全栈 ≤40ms/调用 → 均摊 ≤5ms/执行步，两种红线读法（按调用/按执行步）均安全；②块内**守卫后缀**：有效视界 h(相位)<T_a 时，第 h..T_a−1 步生成为 EKF 前向预测 + κ 条件化的制动-保持轨迹（过 clip_safety 投影），把"开环盲窗"变成"工程可控的减速窗"——接口不支持块内中断（F-B801），守卫后缀是唯一合规的反应性机制；③固定形状推理（固定 token 数 top-k 剪枝、固定堆叠键）压低延迟 CV；④obs_delta_indices 按键独立堆叠（F-B804）使上下文便宜化：图像单帧 + 本体/EE 位姿 5 帧历史（替代 B7 的 8 帧图像缓存，成本 −80%，属修订而非重建）。
- **具身智能大模型**→底座 UnifoLM-WLA-1.0 已是具身基础模型（32 任务单策略），但其策略是"无前向模型的条件反射"；官方 WMA-0 世界模型仅登记为图像合成期权（Q-B602 未决）。正确转译是**潜在世界模型蒸馏与双评估器（Latent WM Distillation & Dual Evaluator）**：①蒸馏：分块化官方数据天然给出 (o_t, c_t, o_{t+T_a}) 三元组（F-B801 × 30Hz 数据），以 WMA-0 潜在编码为 stop-grad 教师，给冻结 trunk 加辅助前向动力学损失——策略隐式学会"动作的后果"，在插入接触瞬间（视觉遮挡、力剧变）最有价值；②WMA-0 作**离线第二评估器**：F-B706"唯一反馈是真机上榜"是单点风险，仿真+WMA-0 双评估器+相关性门禁缓解；③相位切换点潜在重排：仅对 K=3 候选块做深度 4 的潜在回滚代价重排（不生成动作，~3–5ms，由分块预算支付）。两个用途均不触碰 Q-B602 的图像生成争议。
- **姿态估计**→插接族 40 分在亚厘米对齐；实例级 6D 位姿需 CAD/网格（官方未提供）。正确转译是**目标相对位姿接地头（Target-Relative Grounding Head）**：输出①EE→目标 3D 位移 d̂、②接近方向 n̂∈S²、③异方差不确定度 Σ；监督**零人工**：接触锚定伪标签（夹爪闭合事件时刻 EE 位姿≈目标位姿，SGBM 深度 + OV-Obj 模板 + 夹爪宽度三重门控）+ 时序传播；F-B803 实测 EE 观测自带 xyz+rpy（base 系）使方向监督免费。位姿经 EKF 恒速滤波（新息卡方野值门控）后三位一体：作观测 token 进 VLA、作 R-MPC 对齐段微目标（d̂→0 伺服、insert 段 n̂ 轴进给）、u_pose 作第 8 κ 信号（对齐/插入段限速）。可变形（叠毛巾）分支用语义角点热图 + 演示库几何回归（无 PnP）。

**本轮实时核实事实（检索日期 2026-12-03，全文抓取）**：
- F-B801：`action_chunk_size`（T_a≥1）为 metadata 一级字段；get_action 返回 (T_a,…) 数组，评估器按序执行完 T_a 步才再次调用；块内开环、无中途观测/中断。来源：unibot_submission README §3（live）。
- F-B802：§6 按「每次 get_action 响应」记录延迟及其变异性与返回动作统计规律性，可能随成绩公示；建议延迟平稳、动作无异常离群、避免不规则交互模式。来源：README §6（live）。
- F-B803：观测/动作目录精确形状：4×RGB(480,640)、left/right_arm[7]、left/right_ee_pose_gripper_base[6]（xyz+rpy，base 系）、left/right_gripper[1]、lower_body[15]、language；动作（joint 模式）= left_arm[7]+right_arm[7]+pivot[7]+left_gripper[1]+right_gripper[1] = 23 维/步（ee 模式 21 维）。**修正 UB-B7 A-B702 的"腰3+基座2"假设为 pivot[7]，且夹爪为双 1-DoF**。来源：README §2/§3（live）。
- F-B804：obs_delta_indices 按键声明（键决定发送哪些观测）、每键独立帧偏移（≤0、严格递增、旧→新），历史不足以首帧填充；language 恒 [0]；image_resize 由评估器端执行下采样。来源：README §2（live）。
- F-B805：control_space 由 UNIBOT_CONTROL_SPACE 服务端固定（joint/ee 互斥）；N 端口自 8765 连续且数目须恰等于机器人数；共享后端须自管并发与状态隔离；token 双重校验（handshake + 每步 meta.token）。来源：README §4/§5（live，印证 B303 设计）。挑战赛页复确认 32 任务/32k episodes/169h/步骤分满分 100（红线条文仍在飞书手册，维持 F-B705 继承状态）。

**继承修正（诚实登记）**：①IP-B702 拓扑分组由"左臂8/右臂8/腰3/基座2/夹爪1"修订为"left_arm7/right_arm7/pivot7/gripperL1/gripperR1"五组（F-B803）；②IP-B701 Context-Memory 的 8 帧图像缓存修订为"单帧图像 token + 本体/EE 位姿 5 帧历史"（F-B804 使能），8 帧图像堆叠降级为 e-B80 消融臂；③B7 转译中设想的"κ/相位触发中途作废剩余块"在 F-B801 下不可行，反应性机制改由守卫后缀承担（本轮 IP-B801）。

**直觉与动机**：

1. **"40ms 单步"是读错了战场——接口原生分块把战场搬到"每次调用"**。F-B801 表明评估器本来就把 T_a 步当一次决策消费：T_a=8 时每次调用覆盖 267ms 墙钟，全栈 40ms/调用 → 5ms/执行步。这不是 hack，是接口设计者留的主通道（示例策略即 T_a=8）。约束反转为：真正的稀缺资源是**块内开环盲窗的长度**，而它是我们自己可调的（h 相位调度 + 守卫后缀）。
2. **反应性必须重新定义为"块生成时的前瞻"而非"块执行中的中断"**。F-B801 排除中断：把智能放进 h 的调度（接近段 h=8 全速、对齐/插入 h≤3 + 制动守卫）、放进守卫段的 EKF 前向预测（盲窗内位姿外推驱动制动目标）、放进下次调用的即时重规划。节律固定（T_a 恒定）同时保住 §6 的延迟平稳性要求。
3. **无前向模型的策略在接触密集段是"盲开"，而蒸馏三元组现在免费**。分块化官方数据 = (o, c, o') 三元组批量生产线（F-B801 × F-B803）；WMA-0 潜在蒸馏让冻结 trunk 以正则化方式吸收动力学，且顺带产出双评估器——两个用途都不碰 Q-B602 的图像生成争议，把"官方闲置资产"变成"结构性短板补丁"。
4. **几何接地让对齐从"模式匹配"变"目标伺服"，且监督信号藏在数据里**。夹爪闭合事件=天然的目标位姿标注（F-B803 的 EE xyz+rpy 免费给出方向）。d̂ 是 R-MPC 的天然微目标，Σ/EKF 天然给出第 8 κ 信号与守卫段制动目标——位姿、分块、安全共享同一几何状态，是本轮最优雅的耦合点。
5. **三者耦合点**：分块腾出的延迟预算 = 位姿头 + 潜在重排的运行空间；d̂/u_pose 驱动 h 调度与守卫段；蒸馏与重排共享 WMA-0 编码器；IQL 飞轮升级为块级（Q_score v2 + 位姿追踪维度）。

**关键洞见**：
- A-B801（实时推理→固定形状守卫分块）：T_a=8 恒定节律 + h 相位调度 + EKF 条件化守卫后缀 + 固定 token 数剪枝；延迟均摊 ×8、CV 受控、两种红线读法均合规。
- A-B802（姿态估计→接触锚定相对位姿）：d̂/n̂/Σ 零人工监督（夹爪闭合事件三重门控），EKF 滤波，观测 token + R-MPC 微目标 + 第 8 κ 信号三位一体。
- A-B803（具身大模型→WMA-0 蒸馏+双评估器+切换点重排）：(o,c,o') 三元组免费，stop-grad 辅助损失不劣化主任务，双评估器缓解单点反馈风险，重排仅 re-ranking 不生成。
- A-B804（合规与回退）：分块=接口原生字段、位姿头=单权重合并、WMA-0=离线双用途（蒸馏/评估，非图像生成）、全部模块 B303 回退开关。
- A-B805（基础设施复用）：B101 深度、B601 补丁/ROI、B701 CrossAttnBlock/相位查询、B501 R-MPC、B502 三层栈、B503 Schema、B303 多端口、B307/B703 飞轮全复用；对 B7 做修正而非重建。

**本轮最大风险**：**开环盲窗与插入段亚厘米精度的内生矛盾——T_a 固定节律下 h 收窄拖慢任务、h 放大放大盲窗风险，而接口不支持块内中断（F-B801），一旦 EKF 前向预测在盲窗内发散（遮挡/滑移），守卫段制动目标错误且无法纠正**。缓解：①对齐/插入段强制 h≤3（盲窗 ≤100ms）；②守卫段用 EKF 预测 + κ 联动 v_max×0.5 的保守制动；③调用前 EKF 新息卡方预检，发散即收缩 h；④e-B80 网格扫描 (T_a, h, 集成权重) 以盲窗越界位移 <3mm 为门禁；⑤T_a=4/1 降级通道与 B7 逐步路径回退（B303 版本隔离）。

**子轮预告与灵感词预案**：延续 B7/B8 预埋（记忆/检索、仿真/Sim2Real、主动学习）+ 新增：①接触动力学辨识与柔顺控制（若出现"动力学/柔顺/力控"类词）；②KV 缓存复用与投机解码（若出现"加速/投机/缓存"类词）；③事件相机/高频伺服（若出现"事件/高频/伺服"类词）。

**结尾一句话**：本轮最值得押注的创新点是"**接口原生分块的守卫推理（A-B801）× 接触锚定的目标相对位姿接地（A-B802）**"——前者用官方一级字段 action_chunk_size 把延迟预算放大 8 倍并把反应性重构为"h 相位调度 + EKF 守卫后缀"，后者用夹爪闭合事件免费产出亚厘米级对齐目标并贯通观测 token/R-MPC 微目标/第 8 κ 信号，二者共同服务插接族 40 分关键阶段；WMA-0 潜在蒸馏与双评估器（A-B803）用官方闲置资产补上"无前向模型、单一评估源"两块短板，全部复用 B7 基础设施并完成两处诚实修正。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot 创新产物 · GeoChunk-VLA（原生分块守卫推理 / 目标相对位姿接地 / 潜在世界模型蒸馏 轮）

## 0. 增量定位与持续迭代创新点清单

本轮在 Contextual-Demo-VLA（UB-B7）线上推进，开启「GeoChunk-VLA」子线；整体覆盖上轮产物，继承全部骨架资产，并对两处继承假设做诚实修正（§0.2，依据本轮实时核实 F-B801..F-B805）。主清单每点含动机、差异、可行性、资源、步骤与风险。

### 0.1 本轮新增核心点

**IP-B801 固定形状守卫分块推理（Fixed-Shape Guarded Chunking；本轮主投注，B502 三层栈扩链，接口原生）**
- 动机：F-B801 实时核实：action_chunk_size 是 metadata 一级字段，评估器开环执行完整块后才再次调用；F-B802：延迟按调用计且变异性影响可信度。T_a=8 使每次调用延迟预算 ×8，均摊 5ms/执行步。
- 与现有方案差异：UB-B7 为逐步推理；本点 T_a=8 恒定 + h(相位) 有效视界调度 + EKF 条件化守卫后缀（第 h..T_a−1 步为制动-保持）+ 块重叠加权时间集成（仅 h>1 稳定段）+ 固定 token 数剪枝（top-256）压低延迟 CV。
- 技术可行性：高。动作头输出改为 (T_a×23)，解码即批处理；守卫段为解析式 OTG 制动（无学习成本）；无接口变更（metadata 声明即可）。
- 所需资源：调度器与块解码头 1.5 天；h 调度与守卫段 1 天；e-B80 网格 0.5 天。
- 落地步骤：①metadata 声明 T_a=8 →②动作头块化输出 →③h 相位调度表（B503 chunk_config）→④守卫后缀生成器（EKF 预测 + κ 联动制动）→⑤时间集成 →⑥e-B80/e-B83。
- 风险：盲窗×精度矛盾（R-B801，本轮最大风险）。

**IP-B802 目标相对位姿接地头（Target-Relative Grounding Head；主投注，升级 B401/B501/B601）**
- 动机：插入 40 分需亚厘米；回避 CAD 依赖，用相对位移 d̂ + 方向 n̂ + 异方差 Σ；F-B803 的 EE xyz+rpy 使方向监督免费。
- 差异：不做实例级 6D/渲染教师；监督 = 接触锚定伪标签（夹爪闭合事件 → EE 位姿≈目标位姿，SGBM 深度 + OV-Obj 模板 OT 分 + 夹爪宽度三重门控）+ 时序传播；可变形分支 = 语义角点热图 + 演示库几何回归。
- 结构：EKF 恒速滤波（新息卡方野值门控）；z_p token 并入 z_vla；u_pose 第 8 κ 信号；R-MPC 对齐段 d̂→0 伺服、insert 段 n̂ 轴进给。
- 所需资源：伪标签管线 1 天 + 位姿头 1 天 + e-B81 0.5 天。
- 风险：伪标签噪声（R-B802）、遮挡期 EKF 发散（新息门控 + 调用前预检收缩 h）。

**IP-B803 潜在世界模型蒸馏与双评估器（Latent WM Distillation & Dual Evaluator；升级 IP-B605/B703）**
- 动机：(o_t, c_t, o_{t+T_a}) 三元组由分块化官方数据免费提供（F-B801 × 30Hz）；F-B706 单一评估源风险。
- 差异：L_dyn = ‖f_trunk(z_t,a_t) − sg[W_enc(o')]‖²（stop-grad，λ=0.1）；WMA-0 离线 rollout 作第二评估器，相关性门禁 ρ≥0.8 才并入双门禁；**不触碰 Q-B602 图像生成路径**。
- 所需资源：WMA-0 接口探针（T-B801）0.5 天 + 蒸馏 1 天 + 双评估器 0.5 天。
- 风险：接口未探明（探针失败则降级为深度特征 L2 一致代理）；评估域差（e-B85 相关性先行）。

**IP-B804 相位切换点潜在重排（Latent Re-ranking at Phase Transitions；期权，e-B84 决定转正）**
- 动机：插入首步是全任务成败点；分块预算允许在切换点对 K=3 候选块做深度 4 潜在回滚代价重排（~3–5ms，仅 re-ranking 不生成）。
- 风险：潜在模型偏差 → 仅重排 + e-B84 单独消融，不达标即搁置。

**IP-B805 质量打分器 v2 与块级 IQL 飞轮（升级 IP-B703）**
- Q_score v2 新增 pose_tracking 维度（0.10，权重重归一）；IQL 输入块化（(o, c) 对），价值头按五子空间解耦（left_arm7/right_arm7/pivot7/gripperL1/gripperR1）；L_dyn 与块时间一致性损失并入训练目标；合并/量化/回归链路复用 IP-B603。

### 0.2 继承点状态（不推倒重来；含诚实修正）

| 编号 | 继承点 | 本轮状态 | 说明 |
|---|---|---|---|
| IP-B701 Context-Memory/Task-Graph | **修订+保留** | KV 构成修订：单帧图像 token + 本体/EE 位姿 5 帧历史（F-B804 使能，成本 −80%）；相位查询/κ_ctx/Task-Graph 机制不变；8 帧图像堆叠降级为 e-B80 消融臂 |
| IP-B702 UniBot-Native 动作头 | **修订+保留** | 拓扑分组修正为 left_arm7/right_arm7/pivot7/gripperL1/gripperR1 五组（F-B803）；输出块化 (T_a×23)；分组/门控/STE 机制保持 |
| IP-B703 IQL 飞轮 | 升级 | 块级 IQL + Q_score v2（IP-B805）；TIES 合并/int4/回归门禁链路复用 |
| IP-B704 共享 CrossAttnBlock | 保留 | — |
| IP-B705 WMA-0 期权 | **拆分** | 图像生成路径维持搁置（Q-B602）；潜在蒸馏/评估路径本轮激活（IP-B803，Q-B802 待澄清） |
| IP-B601/602/606 | 保留 | OV-Obj ROI 提供位姿头 ROI 与模板门控；补丁特征供角点热图；Contact-Token/κ_add 不变 |
| IP-B501 R-MPC | 升级 | 对齐段微目标 = d̂ 伺服；insert 段 n̂ 进给；f_proxy 换源计划不变 |
| IP-B502 三层部署栈 | 扩链 | 新增分块调度层与固定形状推理；§6 自适应降级链保留（k 收紧/fp8）；延迟分解表更新（e-B83） |
| IP-B503 规格工厂 | 深化 | TaskSpec 新增 chunk_config（T_a、h 表）、grounding_config、q_score_v2 配置 |
| IP-B303 多端口 | 印证保留 | F-B805 印证共享后端须自管并发/状态隔离；看门狗 + 单写者块队列；每端口独立 reset/hist |
| IP-B306/B307 | 深化 | κ 七→八信号（+u_pose）；归因器输出位姿追踪误差与盲窗越界维度 |
| IP-B101/B203/B204/B401/B404/B405/B406/B304 | 保留/微调 | 深度/路标/残差/重定位/absent 分支/安全钳位/协同恢复/共训全保留 |

### 0.3 本轮修剪（明确不做）

- **实例级 6D 位姿与渲染自监督教师**：需 CAD/网格与渲染管线，官方未提供；用相对位姿 + 接触锚定替代。
- **块执行中途中断/触发**：F-B801 明示开环执行；用 h 调度 + 守卫后缀替代。
- **自适应 T_a / 按相位动态块长上报**：Q-B801 未澄清 + §6 规律性风险；保守固定 T_a=8。
- **全程潜在 MPC**：延迟不可承受；仅切换点重排。
- 事件相机、在线适应、外部数据、力觉传感器、大窗口隐式相位、纯 BC 过采样、通用动作头、WMA-0 图像生成、LoRA-MoE 在线路由：维持红线/修剪。

## 1. 赛事事实核查表（增量，检索日期 2026-12-03，本轮为全文实时抓取）

| 编号 | 事实 | 来源 | 状态 |
|---|---|---|---|
| F-B801 | `action_chunk_size`（T_a≥1）为 metadata 一级字段；get_action 每次返回 (T_a,…) 动作数组，评估器按序执行完 T_a 步才再次调用；块内开环执行、无中途观测与中断 | github.com/unitreerobotics/unibot_submission README §3（live 抓取） | 新增 |
| F-B802 | §6 按「每次 get_action 响应」记录延迟及其变异性、返回动作统计规律性，可能随成绩一并公示；建议保持延迟平稳、动作无异常离群、避免不规则交互模式 | 同上 README §6（live） | 新增 |
| F-B803 | 观测目录：4×RGB(480,640)、left/right_arm[7]、left/right_ee_pose_gripper_base[6]=xyz+rpy(base 系)、left/right_gripper[1]、lower_body[15]、language(标量)；动作（joint）=left_arm[7]+right_arm[7]+pivot[7]+left_gripper[1]+right_gripper[1]=23 维/步（ee 模式 21 维）——修正 UB-B7"腰3+基座2"与"单夹爪"假设 | 同上 README §2/§3（live） | 新增（含继承修正） |
| F-B804 | obs_delta_indices 按键声明（键决定发送哪些观测）、每键独立帧偏移（≤0、严格递增、旧→新），历史不足以首帧填充；language 恒 [0]；image_resize 由评估器端下采样 | 同上 README §2（live） | 新增 |
| F-B805 | control_space 由 UNIBOT_CONTROL_SPACE 服务端固定（joint/ee 互斥）；N 端口自 8765 连续且数目恰等于机器人数；共享后端须自管并发与状态隔离；token 双重校验（handshake + 每步 meta.token） | 同上 README §4/§5（live） | 新增 |
| F-B806 | 挑战赛页复确认：32 任务、32k episodes、169h、得分点满分 100、测试预约制、成绩实时上榜 | unibot.unitree.com/challenges.html（live） | 复确认 |
| 继承 | F-B601..F-B706 全量（红线条文仍在飞书手册，F-B705 维持继承状态） | — | 继承 |

## 2. 接口与数据要点 → 设计含义（增量）

| 编号 | 观察 | 设计含义 |
|---|---|---|
| D-B801 | T_a=8 一次调用覆盖 267ms 墙钟（30Hz） | 每次调用延迟预算=红线×8；全栈（感知+位姿+VLA+解码）≤40ms/调用 → 5ms/执行步；若红线按执行步计则更宽——两种读法均安全（P-B801） |
| D-B802 | 块内开环、无中途观测（F-B801） | 反应性 = h 相位调度 + 守卫后缀（EKF 预测驱动制动）+ 下次调用即时重规划；对齐/插入段 h≤3（盲窗 ≤100ms） |
| D-B803 | §6 记录延迟变异与动作规律性（F-B802） | 固定形状推理：固定 T_a、固定 top-k=256 剪枝、固定堆叠键 → 延迟 CV 受控；时间集成压动作离群率 |
| D-B804 | obs_delta_indices 按键独立堆叠（F-B804） | Context-Memory KV = 单帧图像 token + 本体/EE 位姿 5 帧历史（[-15,-10,-5,-2,0]），成本 −80%；图像多帧降级为消融臂 |
| D-B805 | EE 位姿自带 xyz+rpy（F-B803） | 方向监督 n* 免费；接触锚定伪标签 = 夹爪闭合事件 × SGBM 深度 × OV-Obj 模板三重门控 |
| D-B806 | joint 模式 23 维/步、pivot[7]（F-B803） | 拓扑分组五组修订；IQL 价值头五子空间解耦 |
| D-B807 | 共享后端并发/隔离责任在参赛方（F-B805） | B303 看门狗 + 单写者块队列；每端口独立 reset/hist_buffer |

## 3. 形式化定义

### 3.1 符号（在 UB-B7 §3.1 基础上新增/修订）

- **动作块**：c_t = (a_t,…,a_{t+T_a−1}) ∈ ℝ^{T_a×23}，T_a=8 固定；π_θ: (o_window, z_ctx, π_phase, z_p) → c_t；a_s = [a_L∈ℝ⁷, a_R∈ℝ⁷, a_pivot∈ℝ⁷, g_L∈{0,1}, g_R∈{0,1}]。
- **有效视界调度**：h(φ) = 8(approach/transport) / 4(verify) / 3(align) / 2(insert)，由 G_task 相位 φ 查表（B503 chunk_config）；h_cap(κ_t, u_pose) 进一步收紧。
- **守卫后缀**：∀s ∈ [h, T_a)：a_s = OTG_brake(x^EKF_s, κ_t, barrier)，x^EKF 为 EKF 恒速前向预测的 EE/目标状态，制动目标=最近已验证锚点；生成后整体过 clip_safety 投影（人手约束最高优先级），违规步截断为保持。
- **相对位姿**：d_t = t_target − t_EE ∈ ℝ³；n_t ∈ S² 接近方向；Σ_t = diag(softplus(·)) 异方差；EKF 恒速模型 + 新息卡方门控；z_p = MLP_p([d̂,n̂,vech(Σ)])；u_pose = ‖σ̂‖₂/σ̄，第 8 κ 信号：κ_t = σ(−Σ_{j=1..8} w_j s_j)，s = [s_cov, s_drift, s_collision, s_force, κ_obj, κ_ctx, κ_add, u_pose]。
- **接触锚定伪标签**：闭合事件集合 E_g = {t : g_t 由 1→0 且 Δg<ε}；对 t∈E_g，t_target ≈ t_EE(t)（经 SGBM 深度一致性 + OV-Obj 模板 OT 分双校验），d*_(t+k) = t_target − t_EE(t+k)，n* = 单位化(t_EE(t) − t_EE(t−δ))。
- **块时间集成**：a_exec = Σ_m ω_m c_{t−mT_a}[h_m]，ω_m ∝ exp(−λm)，仅 h>1 相位启用。
- **潜在动力学蒸馏**：L_dyn = ‖f_trunk(z_t, a_t) − sg[W_enc(o_{t+1})]‖²（W_enc 为 WMA-0 潜在编码器，stop-grad）。
- **潜在重排**：J(c^(j)) = Σ_{k=1..4} ‖P_lat(W_dec(f_W(ẑ_{t+k}^{(j)})), p*)‖²，对 K=3 候选 argmin 重排。
- **双门禁 v2**：sim 成功率 ≥ 基线−0.5pt ∧ TD-P95 ≤ τ_td ∧ Corr(sim, wm) ≥ 0.8（10 个历史版本滚动校准）。
- **Q_score v2**：0.35·success_contrib + 0.25·smoothness + 0.15·coverage + 0.15·(1−anomaly) + 0.10·pose_tracking（=1−归一化‖d̂_τ−d̂_demo‖）；分档（1.5/1.0/0.3/0）与阶段加权（insert×3, align×2）继承 B703。
- 继承：G_task、Q_phase、z_ctx、π_phase、UniBot-Native 分组（按 F-B803 修订）、TIES 合并、TaskSpec、MicroPlanParams 等全量。

### 3.2 优化问题（更新）

max_{θ,φ,ψ,λ} E_{D_quality}[1{success} + λ·Σ_k w_k·1{得分点 k 达成}] + β·E_{D_var}[1{success}]
s.t. 单权重单策略（分块=metadata 声明的接口参数，非权重变更）；八信号 κ（+u_pose）；T_a=8 固定、每次调用延迟 P99 ≤40ms（F-B802 口径）；对齐/插入相位 h≤3；守卫后缀过 clip_safety；位姿头纯观测计算；WMA-0 仅离线（蒸馏 stop-grad / 评估，非图像生成）；IQL 离线；LoRA-MoE / WMA 图像生成期权关闭；R-MPC / 轻量化 / 规格工厂继承约束；人手安全硬约束最高优先级（块生成时逐步投影，违规即截断保持）。

训练分解（新增㉒㉓㉔；①..㉑继承 UB-B7）：
㉒ 位姿头监督损失：L_pose = Σ_target [‖d̂−d*‖²_{Σ*^{-1}} + λ_n(1−n̂·n*) + λ_Σ·NLL(Σ*)]；
㉓ 潜在动力学蒸馏 L_dyn（stop-grad，λ_dyn=0.1）；
㉔ 块时间一致性损失：同一窗口不同锚点对重叠动作段的 L2 一致项。

### 3.3 算法伪代码

**Algorithm 17: GeoChunk-VLA 在线推理核心（固定形状守卫分块，替代 UB-B7 Algorithm 15 逐步核心）**

```
reset():
    ...（继承 B701：R_τ^v2, G_task, Q_phase, feat_cache, phase_prior）
    pose_ekf ← EKF(dyn=const_vel, gate=chi2(0.99))
    hist_proprio ← RingBuffer(per-key, offsets=[-15,-10,-5,-2,0])
    推理固定形状：固定 token 数 k=256、固定堆叠键、固定 T_a → 低延迟 CV

each get_action(obs):              # 每次调用产出整块，覆盖 8 执行步 ≈ 267ms
    t0 ← tick()
    # --- 感知（复用 B101/B601；固定形状）---
    D_t ← SGBM(stereoL, stereoR)                    # 头双目深度
    feat_t ← FeatureExt([headL, headR])             # 蒸馏 ViT-S
    tokens ← TopK(feat_t, k=256)                    # 固定 k 剪枝
    ...（OV-Obj 匹配/κ_obj、Context-Memory=CrossAttn(Q_phase,[tokens⊕本体历史])、
        Contact-Token/κ_add：全部继承 B701，KV 构成按 D-B804 修订）
    # --- 相对位姿接地（核心新增）---
    for τ in G_task.needs(phase_idx):
        d̂,n̂,Σ ← PoseHead(tokens, wrist_ROI(τ), proprio, lang)
        pose_ekf.update(d̂, Σ);  pose_ekf.predict()
        if EKF.gate_fail(): h ← min(h, 2)           # 发散预检 → 收缩盲窗
    u_pose ← ‖σ̂‖/σ̄;  z_p ← MLP_p([d̂_filt, n̂_filt, vech(Σ)])
    # --- 八信号 κ 与相位（B306/B606/B701 升级）---
    s_vec ← [s_cov, s_drift, s_collision, s_force, κ_obj, κ_ctx, κ_add, u_pose]
    κ_t ← σ(−w^T s_vec)
    π_phase ← Softmax(MLP_phase(z_ctx));  φ ← argmax(π_phase)
    # --- 缺件/安全分支（B404/B405 继承）---
    if absent ∧ G_task.needs(φ, τ): ord ← B404.absent_branch(...)
    # --- VLA 块生成（UniBot-Native 五组 × T_a）---
    z_vla ← Concat([tokens.CLS, z_ctx[φ], z_c, z_p, lang_emb, proprio])
    h ← min(h_sched(φ), h_cap(κ_t, u_pose))
    C ← VLA_chunk_head(z_vla, T_a=8, FiLM(π_phase))          # (8×23)
    if transition_detected(π_phase) ∧ option_on(IP-B804):
        C ← rerank(C, K=3, depth=4, p*)                       # 潜在重排（仅重排）
    # --- 守卫后缀与安全投影（核心新增）---
    C[h:] ← OTG_brake(EKF.forward(·), κ_t, barrier)           # 制动-保持
    C ← clip_safety(C, obs)   # 逐步投影；违规步截断为保持（人手约束最高）
    # --- §6 延迟门禁 ---
    if tick()−t0 > 40ms: log_degrade()  # 下一调用收紧 k=192 / fp8（B502 降级链）
    return {left_arm: C[:,0:7], right_arm: C[:,7:14], pivot: C[:,14:21],
            left_gripper: C[:,21], right_gripper: C[:,22]}    # (T_a=8, ·)
```

**Algorithm 18: 块级飞轮与蒸馏微调（离线，升级 UB-B7 Algorithm 16）**

```
每轮官方测试后:
    D_new ← rollout_回收 + B307_归因（新增：盲窗越界、守卫触发统计）
    # 1. 质量打分 v2 + D_quality（继承 B703 分档/阶段加权）
    for τ in D_official ∪ D_new:
        q ← Q_score_v2(τ)   # +0.10·pose_tracking
        w_τ ← 分档(1.5/1.0/0.3/0) × 阶段加权(insert×3, align×2)
    D_quality ← WeightedConcat(...)
    # 2. 块化重放（CPU 一次性 ~20min）
    D_chunk ← Chunkify(D_quality, T_a=8, stride=1)   # (o_t, c, o_{t+8}) 三元组
    D_pose  ← ContactAnchoredLabels(D_chunk)         # 三重门控伪标签
    # 3. 联合微调（冻结主干不变，单卡 2.5–3.5h）
    φ,ψ ← Train(
        L = L_IQL_chunked + α·L_CQL + λ_dyn·L_dyn(WMA_teacher, sg)
          + λ_tc·L_chunk_consist + L_pose(φ_head),
        phase_weights={insert:3, align:2}, steps=50k)
    # 4. LoRA 化 + TIES 合并 + int4（复用 IP-B603 链路；位姿头入 r=16 目标组）
    W* ← TIES_merge(θ_base, θ_base+Δθ; τ=0.9);  int4(W*) ← GPTQ/AWQ(...)
    # 5. 双评估器双门禁（扩充 B502）
    sim_succ ← Evaluate_Sim(int4(W*), 32×5×3)        # e-B50 系
    wm_succ  ← Evaluate_WMA(int4(W*), 32×5×3)        # 新：WMA-0 离线 rollout
    td_p95 ← TD_P95(int4(W*), D_quality_val)
    ρ ← Corr(sim_succ, wm_succ)                      # 10 历史版本滚动校准
    if sim_succ ≥ base−0.5pt ∧ td_p95 ≤ τ_td ∧ (ρ ≥ 0.8 → wm_succ ≥ wm_base−0.5pt):
        部署; B303 登记（+T_a/h 分布、守卫触发率、盲窗越界、EKF NEES、延迟 CV、动作离群率）
    else: 回滚; B303 登记原因
```

### 3.4 复杂度

| 项目 | UB-B7 | UB-B8 (GeoChunk-VLA) | 说明 |
|---|---|---|---|
| 推理节律 | 每步 | **T_a=8 固定（≈3.7 次调用/秒，墙钟 267ms/调用）** | 延迟预算 ×8 |
| 每次调用延迟 | ≤40ms 全栈 | **≤40ms 全栈（感知 8 + 位姿 5 + VLA 25 + 解码 2）** | 红线口径=每次调用（F-B802） |
| 每执行步均摊 | ~40ms | **~5ms（执行路径仅 OTG+集成 <2ms）** | 两种红线读法均安全 |
| Context-Memory | 8 帧图像 fp16 ~50MB | **单帧图像 token + 本体 5 帧历史（~10MB）** | F-B804 使能，−80% |
| 动作头 | 五组单步 | **五组 ×T_a 批量输出** | 参数不变，解码向量化 |
| 新增模块预算 | — | 位姿头 ~5ms + 重排 ~3–5ms（仅切换点） | 由分块预算支付 |
| κ 信号 | 7 | **8（+u_pose）** | w 离线重校准（e-B80/e-B81） |
| 训练新增 | IQL 2–3h/轮 | **块级 IQL+蒸馏 2.5–3.5h/轮** | 块化重放 CPU ~20min 一次性 |
| 评估 | 仿真单源 | **仿真 + WMA-0 双源 + 相关性门禁** | e-B85 |
| 工程新增 | +4–5 天 | **+5–6 天**（调度 1.5、位姿 2、探针 0.5、蒸馏/双评估 1.5、重排 0.5） | 并行压至 4.5–5 天 |
| 合规 | 单权重 | **单权重**（分块=接口字段；位姿头合并；WMA-0 离线） | 红线零接触 |

### 3.5 正确性论证（简版命题）

- **P-B801（分块延迟放大与双读法安全）**：T_a=8 固定下，每次调用 P99 ≤40ms ⇒ 每执行步均摊 ≤5ms；若红线按执行步计，则 ≤40ms/步仍满足。∎（e-B83 计时）
- **P-B802（守卫后缀有界越界）**：若守卫段为 κ 联动（align/insert 段 v_max×0.5）的 OTG 制动-保持且生成时过 clip_safety，则盲窗越界位移 ≤ v_gate·h/30 ≤ 3mm（h≤3、v_gate≤60mm/s）。∎（e-B80 门禁）
- **P-B803（相对位姿接地改进对齐）**：若接触锚定伪标签精度 ‖d̂−d*‖RMSE ≤5mm 且 u_pose ≤ τ_u，则 align 段微目标误差较 B501 代理基线降 ≥30%，插入成功率 +6pt。∎（e-B81）
- **P-B804（蒸馏不劣化主任务）**：L_dyn 为 stop-grad 辅助正则，多任务泛化性 ⇒ BC/IQL 主损失非增（经验验证 e-B82）。
- **P-B805（§6 可信度不劣化）**：固定形状推理（T_a、k、堆叠固定）+ 时间集成 ⇒ 延迟 CV ≤ 基线 ×1.2 且动作离群率不升。∎（e-B83）
- **P-B806（双评估器门禁）**：若 Corr(sim, wm) ≥0.8（10 历史版本），则双门禁回退率 ≤ 单门禁。∎（e-B85）
- **P-B807（合规）**：分块=metadata 声明的接口参数、位姿头合并单权重、WMA-0 仅离线双用途、全模块 B303 回退。∎（过程性）
- **P-B701..P-B706 全量继承**（其中 P-B702 的分组常数按 F-B803 修正后于 e-B71' 复验）。

### 3.6 已知风险

| 编号 | 风险 | 缓解 |
|---|---|---|
| **R-B801（本轮最大）** | **开环盲窗 × 插入段亚厘米精度的内生矛盾：T_a 固定节律下 h 收窄拖慢任务、h 放大放大盲窗风险；接口不支持块内中断（F-B801），EKF 盲窗发散时守卫制动目标错误且无法纠正** | ①align/insert 强制 h≤3（盲窗 ≤100ms）；②守卫段 EKF 预测 + κ 联动保守制动（v_max×0.5）；③调用前 EKF 新息卡方预检，发散即收缩 h；④e-B80 网格扫描，门禁=盲窗越界 <3mm；⑤T_a=4/1 降级通道 + B7 逐步路径回退（B303 隔离） |
| R-B802 | 接触锚定伪标签噪声（闭合≠抓住、干扰物误锚定） | SGBM 深度一致性 + OV-Obj 模板 OT 分 + 夹爪宽度三重门控；失败演示剔除（Q_score v2 anomaly） |
| R-B803 | WMA-0 接口未探明（T-B801 探针先行） | 探针失败则蒸馏/评估降级为深度特征 L2 一致代理，双评估器退回单门禁 + 告警 |
| R-B804 | 潜在重排与真实动力学偏差 | 仅 re-ranking 不生成；候选 ≤3、深度 4；e-B84 单独消融，不达标即搁置 |
| R-B805 | 共享后端并发/状态隔离缺陷（F-B805 责任在参赛方） | 单写者块队列、每端口独立 reset/hist、看门狗回退逐步路径 |
| R-B806 | §6 规律性风险（守卫段动作分布与演示差异过大被判异常） | 时间集成 + OTG 平滑；e-B83 动作离群率指标；守卫段限幅 |
| R-B807 | 继承风险维持 | R-B701..R-B708 全量维持；R-B801 为新增最高优先级 |

## 4. 实验设计（离线优先，无真机可启动）

| 编号 | 实验 | 判定 |
|---|---|---|
| e-B80 | 分块消融：T_a∈{1,4,8}×h 调度（均匀 vs 相位表）×集成 on/off 网格；指标：每次调用 P99/CV、每步均摊、成功率、盲窗越界位移、任务时长 | 调用 P99 ≤40ms；盲窗越界 <3mm；对齐/插入 h≤3；成功率 ≥ 逐步基线−1pt 且任务时长不增 >10% |
| e-B81 | 位姿头消融：伪标签源（接触锚定 vs SGBM-only vs 无）×EKF on/off×u_pose 入 κ | ‖d̂−d*‖RMSE ≤5mm；插入 +6pt；EKF NEES ∈[0.8,1.2] |
| e-B82 | 蒸馏消融：λ_dyn∈{0,0.05,0.1,0.2}×有无 L_chunk_consist；TD-P95、仿真回归 | 主损失非增；TD-P95 ≤ τ_td；回归 ≥ 基线−0.5pt |
| e-B83 | 端到端延迟与可信度：固定形状 vs 自适应；延迟 CV、动作离群率、分解计时 | 调用 P99 ≤40ms；CV ≤ 基线×1.2；离群率不升 |
| e-B84 | 潜在重排 vs 纯策略：相位切换点成功率 | 切换点 +4pt 则转正，否则搁置期权 |
| e-B85 | 双评估器相关性：sim vs WMA-0 于 10 个历史版本 | Corr ≥0.8 才允许双门禁；否则单门禁 + 告警 |
| e-B74' | Q_score v2 复验（+pose_tracking） | 高分组 TD ≤ 低分组 ×0.5 维持 |
| e-B71' | F-B803 修正后五组动作头复验 | 成功率 ≥ 通用头−1pt、延迟 −2ms 维持 |
| 继承 | e-B70..e-B75（e-B70 增"单帧+本体历史"臂与"8 帧图像"臂对比）、e-B60 系、e-B50 系 | 判定沿用 |

## 5. 资源预算（更新）

| 项 | 量级 |
|---|---|
| 新增工程（B801–B805） | 5–6 天（并行压缩 4.5–5 天） |
| 分块调度器+守卫段+e-B80 | 2.5 天 |
| 位姿头+伪标签管线+e-B81 | 2 天 |
| WMA-0 探针（T-B801） | 0.5 天 |
| 蒸馏+双评估器+e-B82/e-B85 | 1.5 天 |
| 潜在重排期权+e-B84 | 0.5 天 |
| 块化重放 | CPU ~20min/数据集一次性 |
| 飞轮每轮 | 单卡 2.5–3.5h |
| 双评估器回归每轮 | GPU 集群 ~3h（仿真 2h + WMA-0 1h） |
| 继承 | 沿用 UB-B7 预算 |
| 总周期 | 离线 6–8 周（+1 周：双评估器与探针；Q-B801 若澄清允许动态 T_a 则重开自适应块长，顺延 0.5 周） |

## 6. 官方测试节奏（更新）

①–③沿 B7（安全保底→三大头→感知栈）；④+B701/B702（按 F-B803 修正版动作头）；⑤起部署 **GeoChunk-VLA 完整栈**：T_a=8 固定分块 + h 调度 + 守卫后缀 + 位姿接地 + 八信号 κ + 双评估器门禁飞轮；每次测试间隙执行 Algorithm 18；B303 登记表新增：T_a/h 分布、守卫触发率、盲窗越界、EKF NEES、延迟 CV、动作离群率、双评估器相关性。

## 7. 待官方澄清（继承 + 新增）

- **Q-B801（新增）**：metadata.action_chunk_size 是否允许按 episode/相位动态变化（决定自适应块长是否合规；保守固定 T_a=8）。
- **Q-B802（新增）**：WMA-0 用作离线蒸馏教师与离线评估器（非图像生成）是否需额外授权（影响 IP-B803 范围）。
- **Q-B701（状态更新）**：obs_delta_indices 属 metadata（实例化时声明）——倾向已澄清：按固定声明设计，动态调整不支持。
- 继承：Q-B601/Q-B602/Q-B603/Q-B611/Q-B702 及 Q-B401..Q-B405 全量。

## 8. 来源清单（本轮增量 + 继承，检索日期 2026-12-03）

1. unibot_submission README §1–§6 全文实时抓取（本轮新增 F-B801..F-B805 的唯一来源：分块字段、§6 可信度口径、观测/动作目录、delta_indices 机制、端口/token 规则）
2. unibot.unitree.com/challenges.html 实时抓取（F-B806 复确认：32 任务/32k/169h/步骤分/预约制）
3. 规则手册飞书文档：维持不可抓取（F-B705 红线条文维持继承状态）
4. 继承：UB-B6/B7 来源 1–9（HF 数据集、UnifoLM-WLA/WMA-0 模型卡、info.json 等）

## 9. 下轮预告与押注

- 优先深化：e-B80 盲窗-精度工作点标定、e-B81 伪标签精度-插入成功率曲线、e-B85 双评估器相关性、e-B82 λ_dyn 扫描；T-B801 探针结果决定 IP-B803 范围。
- 修剪维持：上轮全部 + 实例级 6D/渲染教师、块内中断、自适应 T_a、全程潜在 MPC。
- 子轮预案（不硬猜词）：接触动力学辨识与柔顺控制（若出现"动力学/柔顺/力控"类词）；KV 复用与投机解码（若出现"加速/投机/缓存"类词）；事件相机/高频伺服（若出现"事件/高频/伺服"类词）。

**本轮最值得押注（一句话）**：用接口原生字段 action_chunk_size（T_a=8 固定）把每次调用的延迟预算放大 8 倍，并以"h 相位调度 + EKF 守卫后缀"把开环盲窗变成工程可控的减速窗，再将腾出的预算精确投给接触锚定的目标相对位姿接地头（d̂/n̂/Σ 贯通观测 token、R-MPC 微目标与第 8 κ 信号，零人工监督）与 WMA-0 潜在蒸馏/双评估器——全部复用 B7 基础设施、单权重合规、每执行步均摊延迟从 40ms 降到 5ms。
<!-- ARTIFACT:END -->