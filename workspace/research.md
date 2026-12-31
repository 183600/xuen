# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- ARTIFACT:START -->
# 产物区 · 第 4 轮设计产物（COGENT，承接 CEPH + VSHI + DTMC）

## 0. 整体架构（五层叠加：DTMC → VSHI → CEPH → COGENT）

```
┌─────────────────────────────────────────────────────────────────────────────────────────────┐
│  CLOUD（舰队认知中枢）                                                                          │
│  1. GenWorld-Foundation: DiT-XL (1B) + 多模态 Tokenizer + 物理约束损失                          │
│  2. CausalEngine-Foundation: SCM 结构学习 (NOTEARS) + 反事实识别 + 专家先验约束                 │
│  3. EvoLoop-Orchestrator: 四源异常汇聚 → 统一编码 → 根因因果聚类 → 反事实补丁合成 → 影子验证 → 热更新 │
│  4. CE-Inference (复用): 持续预训练/蒸馏管线，新增 GenWorld/CausalEngine/EvoLoop 产物回流        │
│  5. Fleet-Bench Controller (复用): 新增 COGENT 认知指标族（零样本/反事实/自进化）                │
│  6. Model Registry + Artifact Store: 版本化模型/因果图/补丁/基准/报告，支持回滚与 A/B            │
└─────────────────────────────────────────────────────────────────────────────────────────────┘
                                        │ gRPC/QUIC 双向流 (B < 15Mbps, L ~ 10-1000ms)
                                        ▼
┌─────────────────────────────────────────────────────────────────────────────────────────────┐
│  EDGE × N（单机 VSHI+DTMC + CEPH 边缘 + COGENT 边缘组件）                                      │
│  ┌─────────────────────────────────────────────────────────────────────────────────────────┐ │
│  │  GenWorld-Edge (边缘世界模型)                                                             │ │
│  │  • DiT-S/INT8 (50M) + 一致性蒸馏单步采样 (< 50ms/步)                                        │ │
│  │  • 20Hz 想象环：单步预测/残差监控、K 步展开/MPC 想象、反事实生成、逆向规划                  │ │
│  │  • 物理一致性投影层：碰撞/能量/动力学约束 → 修正生成轨迹                                     │ │
│  └─────────────────────────────────────────────────────────────────────────────────────────┘ │
│  ┌─────────────────────────────────────────────────────────────────────────────────────────┐ │
│  │  CausalEngine-Edge (边缘因果推理)                                                         │ │
│  │  • 轻量 SCM: MLP/小 GNN 实现结构方程 f_i，参数云端下发，边缘 < 1ms 推理                     │ │
│  │  • 三层查询接口：关联 P(Y|X)、干预 P(Y|do(X))、反事实 P(Y_{do(X)}|X',Y')                   │ │
│  │  • 最小干预合成器：贪心/整数规划求解 argmin 𝒞(A_int) s.t. P(Succ|do(A_int)) ≥ τ           │ │
│  │  • 结构自适应触发器：OOD 检测/新任务/新故障 → 请求云端因果发现更新                           │ │
│  └─────────────────────────────────────────────────────────────────────────────────────────┘ │
│  ┌─────────────────────────────────────────────────────────────────────────────────────────┐ │
│  │  EvoLoop-Edge (边缘自进化代理)                                                            │ │
│  │  • 统一异常编码器 Enc_anom (蒸馏版，< 5ms) → z_anom                                        │ │
│  │  • 本地异常缓冲 + 定期上传云端聚类；接收云端下发簇标签/补丁/因果图更新                     │ │
│  │  • 补丁热加载器：策略 LoRA/模型 LoRA/参数 Δψ 原子切换，Fleet-Bench 影子验证标记            │ │
│  └─────────────────────────────────────────────────────────────────────────────────────────┘ │
│  ┌─────────────────────────────────────────────────────────────────────────────────────────┐ │
│  │  CEPH Edge (复用：CE-Inference + Fleet-Bench Runner + PHM-Edge)                           │ │
│  └─────────────────────────────────────────────────────────────────────────────────────────┘ │
│  ┌─────────────────────────────────────────────────────────────────────────────────────────┐ │
│  │  VSHI + DTMC (原有单机栈，保持不变，仅接收 COGENT 注入)                                    │ │
│  │  VP-Estimator ← GenWorld 残差修正、反事实重标签微调                                       │ │
│  │  VS-Loop ← CausalEngine 干预查询调整 λ、GenWorld K 步风险评估                              │ │
│  │  HCI-Guide ← EvoLoop 主动请求、GenWorld 逆向指点建议                                       │ │
│  │  DT-Skill ← 策略补丁 LoRA、GenWorld 逆向先验、CausalEngine 反事实信用分配                   │ │
│  │  DT-Motion ← 参数补丁 Δψ、CausalEngine 干预收益量化                                        │ │
│  │  DT-Exec ← 最小干预集合 A_int^* 注入 FrameGuard/Deadline Scheduler                          │ │
│  │  FrameGuard ← GenWorld 残差异常分 + CausalEngine 根因置信度复合触发                         │ │
│  └─────────────────────────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 1. 符号定义（新增认知级；承接 CEPH/VSHI/DTMC 表）

| 符号 | 定义 | 备注 |
|---|---|---|
| Φ_wm^cloud (DiT-XL), Φ_wm^edge (DiT-S/INT8) | 云/边世界模型骨干 | 多模态 Diffusion Transformer |
| Enc_vis, Enc_prop, Dec_vis, Dec_prop | 多模态 Tokenizer 编/解码器 | 视觉 VQ-VAE、本体/力/奖励标量量化 |
| H = 16, K = 10~20 | 历史窗口 / 展开步数 | 覆盖典型技能时长 |
| P_θ(ô_{t+1:t+K}, r̂, donê \| o_{t-H:t}, a_{t:t+K-1}) | 世界模型生成分布 | 条件多模态扩散 |
| a^{cf}_{t:t+m} = a_{t:t+m} ⊕ Δa_int | 反事实干预动作序列 | 叠加干预动作 Δa_int |
| 𝒢 = (𝒱, ℰ) | 因果图 | 节点 𝒱、边 ℰ |
| v_i = f_i(pa(v_i), U_i) | 结构方程 | f_i 可微网络，U_i 外生噪声 |
| do(X=x) | 干预算子 | 切断 X 结构方程、强制赋值 |
| P(Y \| do(X)), P(Y_{do(X)} \| X', Y') | 干预/反事实查询 | Pearl 三层因果阶梯 |
| A_int^* = argmin 𝒞(A_int) s.t. P(Succ\|do(A_int)) ≥ τ | 最小干预集合 | 成本 𝒞 为 L0/L1 稀疏性 |
| z_anom = Enc_anom(source, payload) ∈ ℝ^d | 统一异常嵌入 | 多模态 Transformer 编码 |
| C_k = {z_i}, ℓ_k = (根因, 干预, Δ收益) | 异常簇与标签 | HDBSCAN + 因果根因标注 |
| π_patch = (类型, 权重, 适用条件, 验证报告) | 补丁对象 | 策略/模型/参数三型 |
| Φ_cloud^{v} = (Φ_wm, Φ_vis, Φ_skill, 𝒢, {π_patch}) | 版本化认知基座 | 云端持续进化的统一产物 |

---

## 2. 关键算法步骤

### 2.1 GenWorld-Edge：边缘世界模型（世界模型，20Hz 想象环）

#### 2.1.1 多模态 Tokenization（共享，推理前预计算）

**输入**：4 路图像 I^c、本体 q, q̇、力 F、奖励 r、动作 a。

**输出**：离散 Token 序列 z_vis, z_prop。

**步骤**：
1. 视觉：Φ_edge^vis(I^c) → 稠密特征 → VQ-VAE 编码器 → z_vis ∈ ℤ^{N_vis}（码本大小 8192，压缩 32×）。
2. 本体/动作/力/奖励：标量量化器（每维 256 bins） → z_prop ∈ ℤ^{N_prop}。
3. 序列拼接：z_{t-H:t} = [z_vis, z_prop]_{t-H:t} 作为条件前缀。

#### 2.1.2 单步预测与残差监控（每控制周期 1kHz 读取，20Hz 更新）

**输入**：历史 Token z_{t-H:t}，当前动作 a_t。

**输出**：预测观测 ô_{t+1}，残差异常分数 α_t。

**步骤**：
1. DiT-S/INT8 前向：P_θ(ô_{t+1} \| z_{t-H:t}, a_t) → 单步采样（一致性蒸馏，1 步）→ 解码 ô_{t+1} = (Î^c, q̂, q̂̇, F̂, r̂, donê)。
2. 残差计算：α_t = ||Î^c - I^c||_feat + ||q̂ - q|| + ||F̂ - F||（特征空间 L2 + 本体/力 L2）。
3. 异常判定：α_t > τ_genworld → 推送 FrameGuard「世界模型异常」；同时作为 VP-Estimator 微调的「硬样本标签」（目标 ô_{t+1} 视为伪真值）。

#### 2.1.3 K 步展开与 MPC 想象（规划时触发，异步）

**输入**：历史 Token z_{t-H:t}，候选动作序列 A = {a_{t:t+K-1}^{(i)}}_{i=1}^M。

**输出**：各候选的预测轨迹 (ô, r̂, donê)^{(i)}_{t+1:t+K}、风险评分。

**步骤**：
1. 并行展开 M 条轨迹（批量推理，K=10~20，M=8~16）。
2. 物理一致性投影：对每步 ô_{t+k} 施加约束投影——
   - 碰撞检查：Î^c 重投影深度 + 夹爪模型 → 碰撞惩罚。
   - 能量守恒：∑ F̂·Δq̂ ≈ ΔE_kinetic → 能量残差惩罚。
   - 动力学一致性：q̂_{k+1} ≈ f_dyn(q̂_k, a_{t+k}) → 动力学残差惩罚。
3. 风险评分：Risk^{(i)} = ∑_k γ^k [w_coll·碰撞 + w_energy·能量 + w_dyn·动力学 + w_fail·(1-donê_k)]。
4. 返回最低风险动作序列供 DT-Exec/MPC 采纳；高风险轨迹标记供 CausalEngine 反事实分析。

#### 2.1.4 反事实生成（CausalEngine 请求时触发）

**输入**：历史 Token z_{t-H:t}，基准动作序列 a_{t:t+K-1}，干预集合 A_int = {Δa_int}。

**输出**：反事实轨迹 (ô^{cf}, r̂^{cf}, donê^{cf})_{t+1:t+K}。

**步骤**：
1. 构造反事实动作：a^{cf}_{t:t+K-1} = a_{t:t+K-1} ⊕ Δa_int（指定步骤叠加干预）。
2. 条件生成：P_θ(ô^{cf} \| z_{t-H:t}, a^{cf}) → 单步采样展开 K 步。
3. 物理一致性投影（同 2.1.3）。
4. 返回反事实轨迹：用于 CausalEngine 反事实查询、EvoLoop 补丁合成、DT-Skill 信用分配。

#### 2.1.5 逆向推理 / 目标条件规划（目标导向任务触发）

**输入**：历史 Token z_{t-H:t}，目标状态描述 g（语言/关键点/图像）。

**输出**：动作序列 a_{t:t+K-1}^*。

**步骤**：
1. 目标编码：g → Token z_g（文本用 Skill-LLM 编码，视觉用 DINOv2 编码）。
2. 反向扩散采样：从噪声初始化动作 Token 序列，条件 (z_{t-H:t}, z_g)，运行一致性蒸馏反向步 → 生成动作序列。
3. 前向验证：用 2.1.3 展开验证 → 若风险高/不达标，重采样或回退 MPC。

---

### 2.2 CausalEngine-Edge：边缘因果推理（因果推理，事件驱动 < 1ms）

#### 2.2.1 结构方程推理（三层查询统一接口）

**输入**：查询类型 q_type ∈ {关联, 干预, 反事实}，变量赋值/干预集合。

**输出**：概率估计 / 期望值 / 分布参数。

**步骤**：
1. **关联 P(Y \| X)**：标准前向传播。输入观测赋值 X=x，通过拓扑序计算 f_i(pa(v_i)) → 得到 Y 的条件分布参数（如 Bernoulli logits / Gaussian μ,σ）。
2. **干预 P(Y \| do(X))**：修改计算图——切断 X 的结构方程，强制赋值 X=x，其余节点按拓扑序前向传播。等价于「截断反向路径」。
3. **反事实 P(Y_{do(X)} \| X', Y')**：三步法（Pearl）：
   - **Abduction**：给定观测 (X'=x', Y'=y')，推断外生噪声后验 U | X', Y'（用正态化流/变分推理近似）。
   - **Action**：对反事实世界施加干预 do(X=x)，即切断 X 方程、赋值 x。
   - **Prediction**：用推断的 U 后验采样，前向传播计算 Y 的反事实分布。
4. 所有查询 < 1ms（边缘 MLP/小 GNN 前向传播），结果缓存供 DT-Exec/FrameGuard/HCI-Guide 读取。

#### 2.2.2 最小干预合成（FrameGuard/DT-Exec 请求时触发）

**输入**：当前状态 s_t = (H_joint, Σ_s, H_skill, ctx, ...)，成功率阈值 τ_succ，可用干预动作库 𝒜_int。

**输出**：最小干预集合 A_int^*。

**步骤**：
1. 干预动作库 𝒜_int = {ΔK_p±, ΔK_d±, 请求HCI指点, 切换技能s', 触发云端查询, 调整时间预算±ΔT, ...}。每个动作有成本 c_i（L0=1 或 L1=幅度）。
2. 贪心搜索（子模块化近似最优）：
   - 初始 A_int = ∅，当前成功率 p = P(Succ \| s_t)。
   - While p < τ_succ 且 𝒜_int \ A_int ≠ ∅：
     - 对每候选 a ∈ 𝒜_int \ A_int，评估边际收益 Δp_a = P(Succ \| do(A_int ∪ {a}), s_t) - p（并行查询干预分布）。
     - 选择性价比最高 a* = argmax Δp_a / c_a。
     - A_int ← A_int ∪ {a*}，p ← p + Δp_a*。
   - 返回 A_int^*（若最终 p < τ_succ 则标记「需人工/云端」）。
3. 备选：小规模整数规划（|𝒜_int| ≤ 20），用商业求解器/CP-SAT 精确求解。

#### 2.2.3 结构自适应触发与云端同步

**触发条件**：
- OOD 检测：Mahalanobis 距离 (z_anom) > τ_ood。
- 新任务/新硬件：任务 ID / 硬件哈希不在因果图元数据中。
- 干预失效：连续 3 次最小干预合成后实际成功率 < 预测 - δ。

**同步协议**：
1. 边缘上传：触发上下文 + 当前因子图参数 + 最近 100 步观测 (o, a, r, done)。
2. 云端因果发现：NOTEARS (连续约束优化) + 专家先验边约束（邻接矩阵掩码） → 更新后的 𝒢_new, f_i_new。
3. 联邦聚合：FedCausal —— 按硬件/任务分组聚合边权重，保留共享骨干结构。
4. 下发：Δ𝒢 (边增删/权重变化) + Δf_i (MLP 参数增量) → 边缘热更新（原子切换）。

---

### 2.3 EvoLoop-Edge/Cloud：自进化数据飞轮（自进化，云边协同）

#### 2.3.1 四源异常统一编码（云端训练，边缘蒸馏部署）

**输入源**：
- S_hci: (o_t, a_t^{human}, Δs*_human, outcome) — HCI 纠偏记录。
- S_bench: (轨迹片段, 失败簇 ID, 触发规则) — Fleet-Bench 失败簇代表。
- S_phm: (H_joint 趋势, RUL 分布变化, 触发降级动作) — PHM 退化事件。
- S_ce: (I, Σ_s, q, 不确定性类型) — CE-Inference 硬样本。

**统一编码器 Enc_anom**（云端 DiT-XL 共享骨干 + 多头）：
- 视觉分支：DINOv2-XL 特征 → 投影头。
- 序列分支：轨迹 (o,a,r) → 时序 Transformer → [CLS] 池化。
- 标量分支：H_joint, RUL, Σ_s 统计量 → MLP。
- 融合：跨模态注意力 → z_anom ∈ ℝ^{256}。
- 对比学习目标：同簇拉近、异簇推开（簇标签来自下游聚类伪标签，迭代自洽）。

**边缘部署**：知识蒸馏到轻量 Enc_anom^edge (MobileViT/INT8, < 5ms) → 本地实时编码。

#### 2.3.2 根因因果聚类（云端周期性/事件驱动）

**输入**：近期累积异常嵌入集合 {z_anom_i}_{i=1}^N。

**输出**：簇 {C_k}、簇标签 ℓ_k = (根因类型, 建议干预, 预期收益 Δ)。

**步骤**：
1. HDBSCAN (min_cluster_size=10, min_samples=5) → 簇分配 C_k，噪声点标记 -1。
2. 对每簇 C_k (|C_k| ≥ 10)：
   - 计算簇中心 μ_k，取最近的 5 个真实样本作为「典型案例」。
   - 调用 CausalEngine-Cloud（完整 SCM）做反事实根因分析：
     - 对典型案例的状态 s_typ，枚举候选干预集合 A_int ∈ 𝒫(𝒜_int)。
     - 计算反事实成功率提升 Δp(A_int) = P(Succ_{do(A_int)} \| s_typ) - P(Succ \| s_typ)。
     - 选取 Δp 最大且成本最小的 A_int^* 作为「建议干预」。
   - 根因类型分类器（少样本提示 Skill-LLM）：输入典型案例描述 → 输出 {视觉对齐/力控不稳/感知遮挡/规划错误/硬件退化/环境扰动/其他}。
   - 预期收益 Δ = E_{s∈C_k}[Δp(A_int^*)]。
3. 簇标签 ℓ_k 写入异常知识库，下发边缘缓存。

#### 2.3.3 反事实补丁合成（针对高价值簇）

**触发条件**：簇占比 > 1%、Δ > 5%、根因类型可自动修复（非「需人工/硬件更换」）。

**补丁类型与合成方法**：

| 补丁类型 | 触发根因 | 合成方法 | 产物 |
|---|---|---|---|
| **策略补丁** (LoRA Δθ_skill) | 规划错误/技能参数不适 | GenWorld 反事实生成「成功轨迹」→ 行为克隆 (BC) 于反事实轨迹 → 仅训练 LoRA (rank=8) | Δθ_skill, 适用条件 φ_cond(s) |
| **模型补丁** (LoRA Δθ_vis) | 视觉对齐/感知遮挡/特征漂移 | GenWorld 反事实生成「正确特征」ô^{cf} → VP-Estimator 检测头微调 (重投影损失) → 仅 LoRA | Δθ_vis, φ_cond(s) |
| **参数补丁** (Δψ) | 力控不稳/阻抗不匹配/时间预算不足 | 贝叶斯优化 (BO) 于反事实轨迹：目标 max 成功率、min 接触力峰值、min 时间 → 搜索 ψ ∈ Ψ (阻抗/视觉伺服/时间超参) | Δψ, φ_cond(s) |

**补丁版本化**：patch_v = (簇 ID k, 类型, 权重, 适用条件 φ_cond, Fleet-Bench 报告摘要, 时间戳)。

#### 2.3.4 影子验证与热更新闭环（复用 Fleet-Bench Runner）

**验证管线**：
1. 补丁下发边缘 → 标记 is_shadow=true（影子模式，不影响生产执行，仅记录对比指标）。
2. Fleet-Bench Runner 自动纳入：在下次评测窗口，为该补丁分配 50 Episodes（核心任务 + 簇相关任务）。
3. 统计检验：对比影子模式 vs. 基线（同任务/同硬件/同种子）：
   - 成功率差值 Δp、Bootstrap 95% CI。
   - 接触力峰值、收敛时间、HCI 干预次数等副作用指标。
   - 判定：显著提升 (p<0.05, Δp > δ_min=2%) 且 无显著副作用 → **晋升生产**。
4. 晋升动作：
   - 策略/模型补丁：云端热更新 LoRA Bank（原子指针切换）。
   - 参数补丁：DT-Motion/DT-Exec 热更新超参表。
   - 记录补丁状态：validated → 基座能力沉淀候选。
5. 失败/退步：自动回滚，簇标记「验证失败」，触发人工复核。

#### 2.3.5 基座能力沉淀（云端持续进化）

**触发**：累计 validated 补丁 > 阈值（如 20 个）或周期性（每周）。

**沉淀管线**：
1. **策略/模型补丁聚合**：收集所有 validated Δθ_skill, Δθ_vis → 合并为全量微调任务 → 云端持续预训练管线（CE-Inference 复用）训练新一代 Φ_cloud^skill, Φ_cloud^vis。
2. **反事实轨迹增强 GenWorld**：收集高质量反事实成功轨迹（验证通过簇） → 加入 GenWorld 训练集（权重 2×） → 重训/微调 DiT-XL → 蒸馏新 DiT-S/INT8 下发。
3. **因果图结构固化**：EvoLoop 发现的新因果边（如「特定光照模式 → Σ_s 偏移 → 任务失败」）→ 专家确认后写入 𝒢 先验掩码 → CausalEngine 结构学习约束。
4. **版本发布**：Φ_cloud^{v+1} = (新骨干, 新因果图, 累积补丁库) → Model Registry 归档 → Fleet-Bench 基准版本 v+1 同步发布。

---

### 2.4 跨层融合实现细节（COGENT → VSHI/DTMC/CEPH 注入点）

| 目标模块 | 注入内容 | 实现方式 | 频率/延迟 |
|---|---|---|---|
| VP-Estimator | GenWorld 残差修正 ô^{cf} 作为伪标签微调检测头 | LoRA 微调 (5-10 步, < 50ms) | 事件驱动 (异常/反事实生成后) |
| VP-Estimator | 单步预测残差 α_t 作为异常分数 | 共享内存环形缓冲区读取 | 20Hz (GenWorld 想象环) |
| VS-Loop | CausalEngine 干预查询 do(λ) → 最优增益 | 同步函数调用 < 1ms | 事件驱动 (进入视觉伺服相位/异常时) |
| VS-Loop | GenWorld K 步展开风险评分 → 保守/激进模式切换 | 风险阈值 τ_risk 映射 λ, δ_vs | 规划时 (1-10Hz) |
| HCI-Guide | EvoLoop 簇标签「需人工」→ 主动请求指点 | 发布 HCI 请求事件到消息总线 | 事件驱动 (簇占比/Δ 触发) |
| HCI-Guide | GenWorld 逆向推理建议指点位置 | 目标条件规划输出关键点坐标 | 请求生成时 (< 100ms) |
| DT-Skill | 策略补丁 LoRA Δθ_skill 热插拔 | LoRA Bank 指针原子切换 | 补丁晋升时 (秒级) |
| DT-Skill | GenWorld 逆向规划动作先验 π(a\|g) | 并入策略输入作为先验 logits | 每步推理 (融合) |
| DT-Skill | CausalEngine 反事实信用分配 → Adapt 更新方向 | 反事实轨迹上的优势估计指导梯度 | Adapt 触发时 (任务前) |
| DT-Motion | 参数补丁 Δψ (K_p, K_d, λ, δ_vs, ...) 热更新 | 超参表原子替换 | 补丁晋升时 |
| DT-Motion | CausalEngine 干预收益量化 → 自适应阻抗上界 | K_p^max = K_p^nom · min(1, H_joint · (1+Δp)) | 实时 (每控制周期) |
| DT-Exec | 最小干预集合 A_int^* 注入 FrameGuard/Deadline Scheduler | 扩展 FrameGuard 动作空间，优先级最高 | FrameGuard 触发时 |
| FrameGuard | GenWorld 残差异常分 α_t + CausalEngine 根因置信度 → 复合触发 | 逻辑或/加权和 > τ_fg_composite | 20Hz (GenWorld) + 事件 |
| CE-Inference | EvoLoop validated 补丁 → 蒸馏管线输入 | 自动创建微调任务，权重 2× | 周期性 (周/阈值) |
| Fleet-Bench | EvoLoop 影子验证复用 Runner；COGENT 认知指标族纳入基准 | is_shadow 标记；新指标族 ℐ_cog | 评测窗口 |
| PHM-Health | CausalEngine 显式建模 H_joint→H_skill→Succ 链路 | 结构方程替代黑盒 GNN | 云端小时级、边缘实时 |
| PHM-Health | GenWorld 预测未来健康轨迹 ô_{t+1:t+K}^{health} | 条件生成健康相关观测 (电流/温度/振动) | L3 预测时 (小时级) |

---

## 3. 复杂度分析

| 模块 | 部署位置 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|---|
| GenWorld 云端训练 DiT-XL | Cloud | O(|𝒟| · L · d²) | O(d²) | 1B 参数，分布式，非实时 |
| GenWorld 蒸馏 DiT-S/INT8 | Cloud | O(N_distill · d_teacher · d_student) | O(d_student) | 一致性蒸馏，每周 |
| GenWorld-Edge 单步预测 | Edge | O(K · d²) (单步采样) | O(d) | DiT-S 50M INT8，< 50ms，20Hz |
| GenWorld-Edge K 步展开 (MPC) | Edge | O(M · K · d²) | O(M · K · d) | M=8, K=15，异步，< 200ms |
| GenWorld-Edge 反事实生成 | Edge | O(K · d²) | O(K · d) | 事件驱动，< 100ms |
| CausalEngine-Edge 三层查询 | Edge | O(\|𝒱\| + \|ℰ\|) | O(\|𝒱\|) | MLP/小 GNN，< 1ms |
| CausalEngine-Edge 最小干预合成 | Edge | O(\|𝒜_int\|²) 贪心 / O(2^{\|𝒜_int\|}) 精确 | O(\|𝒜_int\|) | \|𝒜_int\|≤20，< 5ms |
| CausalEngine-Cloud 因果发现 | Cloud | O(N · \|𝒱\|²) (NOTEARS) | O(\|𝒱\|²) | 少样本触发，分钟级 |
| EvoLoop 统一编码器训练 | Cloud | O(N · d²) | O(d) | 多模态 Transformer，非实时 |
| EvoLoop-Edge 异常编码 | Edge | O(C·H·W) (INT8) | O(d) | MobileViT/INT8，< 5ms |
| EvoLoop 聚类 + 根因分析 | Cloud | O(N log N) (HDBSCAN) + O(\|C\|·\|𝒜_int\|) | O(N) | 批量，小时级 |
| EvoLoop 补丁合成 (BC/BO) | Cloud | BC: O(N_traj · d)；BO: O(N_iter · \|Ψ\|) | O(d) | 并行化，分钟级 |
| **关键路径实时增量** | **Edge** | **< 20ms 总增量** | - | GenWorld 20Hz 50ms (异步) + CausalEngine < 1ms + EvoLoop 编码 < 5ms |

**关键工程点**：
- GenWorld 想象环 (20Hz) 与控制环 (1kHz) 解耦：共享内存非阻塞读写，控制环读最新预测/残差。
- CausalEngine 查询 < 1ms，内联在 FrameGuard/DT-Exec 判断路径中，无额外线程。
- EvoLoop 编码器 INT8 量化，仅在异常事件触发时运行（非每帧）。
- 所有补丁热更新采用「双缓冲 + 原子指针切换」，零停机、可瞬时回滚。
- 云边带宽：GenWorld 仅下发权重增量 (Δθ ~ MB 级/周)；CausalEngine 下发 Δ𝒢/Δf_i (KB 级)；EvoLoop 上传 z_anom (256 维 float32, 1KB/事件)。

---

## 4. 正确性论证

**命题 1（GenWorld 物理一致性投影收敛）**：设生成分布 P_θ 支撑集含非物理轨迹，投影算子 Π_phys 将轨迹映射到满足 {碰撞自由、能量守恒、动力学一致} 的最近点（投影距离为残差惩罚加权和）。若 Π_phys 为非扩张映射（Lipschitz ≤ 1），则投影后轨迹分布 P_θ^proj = Π_phys ∘ P_θ 在 Wasserstein-1 距离下满足 W₁(P_θ^proj, P_phys) ≤ W₁(P_θ, P_phys)，即投影单调减小到物理可行分布的距离。实验中用软约束 (Lagrangian) 近似硬投影，梯度下降保证残差单调下降。

**命题 2（GenWorld 反事实生成一致性）**：在结构方程 v_i = f_i(pa(v_i), U_i) 下，反事实生成的三步法（Abduction-Action-Prediction）等价于 Pearl 反事实定义。GenWorld 作为条件生成模型 P_θ(ô \| z_{hist}, a)，在训练分布内近似真实结构方程的前向传播。若 GenWorld 在干预分布 do(a^{cf}) 下校准良好（即 P_θ(ô \| do(a^{cf})) ≈ P(ô \| do(a^{cf}))），则生成的反事实轨迹分布一致。校准通过：(a) 物理约束正则化；(b) Fleet-Bench 实机/高保真仿真核验反事实预测。

**命题 3（CausalEngine 干预/反事实查询正确性）**：边缘部署的 SCM 为云端学习结构的定点量化版本。若量化误差 ε_quant 使得结构方程满足 \|f_i^edge - f_i^cloud\|_∞ ≤ ε_quant，则干预查询输出分布满足 TV(P^edge(Y\|do(X)), P^cloud(Y\|do(X))) ≤ \|𝒱\| · ε_quant · L_f（L_f 为方程 Lipschitz 常数）。反事实查询额外引入 Abduction 步骤的变分近似误差 ε_var，总误差可控。

**命题 4（最小干预合成近似最优）**：干预收益函数 Δp(A_int) = P(Succ\|do(A_int)) - P(Succ) 在 SCM 下对 A_int 具有边际递减性（子模块化），因果图为有向无环图且结构方程单调（w > 0）。贪心算法保证 (1 - 1/e) 近似比。整数规划在 \|𝒜_int\| ≤ 20 时精确求解最优。

**命题 5（EvoLoop 补丁验证统计有效性）**：影子验证使用 Fleet-Bench 相同任务/硬件/种子，仅差异为补丁激活。充分统计量 ξ_r 同 Fleet-Bench，Bootstrap CI 覆盖真实成功率差值。多重比较校正（Benjamini-Hochberg FDR）控制族系错误率。晋升阈值 δ_min=2% 确保实际收益显著。

**命题 6（基座能力沉淀单调性）**：新一代基座 Φ_cloud^{v+1} 在包含所有 validated 补丁数据的分布 𝒟^{v+1} 上训练。若训练目标包含蒸馏损失 L_distill 约束新模型不劣于旧模型（Knowledge Distillation 保证），则风险满足 R(Φ^{v+1}) ≤ R(Φ^v) + ε_forget。EWC/Replay 缓解灾难性遗忘，ε_forget 经验 < 0.5% 成功率。

**命题 7（跨层融合安全性）**：
- VP-Estimator 微调：仅 LoRA 低秩更新，骨干冻结，重投影损失保证几何一致性。
- VS-Loop 增益调整：CausalEngine 干预查询输出 λ^*，经安全门控（λ_min ≤ λ^* ≤ λ_max）再注入。
- HCI-Guide 主动请求：受 HCI 安全门控（工作空间/速度/力/奇异性）约束，同 VSHI 命题 6。
- DT-Skill 策略补丁：LoRA 热插拔，Fleet-Bench 影子验证通过才晋升，保证不退步。
- DT-Motion 参数补丁：Δψ 受阻抗参数物理界约束，被动性保持。
- DT-Exec 最小干预：A_int^* 仅含预定义安全动作集，FrameGuard 执行前二次校验。
- FrameGuard 复合触发：α_t 与根因置信度加权，阈值 τ_fg_composite 离线校准 FPR < 1%。
- CE-Inference/Fleet-Bench/PHM 注入：复用 CEPH 已验证接口，仅增加数据流不改结构。

---

## 5. 已知风险

| 风险 | 触发条件 | 缓解措施 |
|---|---|---|
| GenWorld 幻觉轨迹误导因果/规划 | OOD 场景下生成物理不可行但视觉逼真的轨迹 | 物理约束损失（碰撞/能量/动力学）+ Fleet-Bench 实机核验拦截 + 不确定性门控 (Var_ensemble > τ) 禁用想象 |
| CausalEngine 伪因果边（混杂/反向因果） | 少样本下 NOTEARS 学到虚假边，如「光照→成功」实为「光照→Σ_s→失败」 | 专家先验掩码强制稀疏/方向；反事实识别条件 (Pearl 判别) 校验；OOD 时冻结结构仅调权重 |
| 幻觉-伪因果正反馈循环 | GenWorld 幻觉喂给 CausalEngine 学到假边 → 指导 GenWorld 训练生成更多幻觉 | **硬隔离**：GenWorld 训练仅用实机/高保真仿真数据，不含反事实生成数据；CausalEngine 结构学习仅用 Fleet-Bench/PHM 实测数据 |
| EvoLoop 补丁负迁移/过拟合簇 | 簇特征不具泛化性，补丁在分布外退化 | 影子验证强制分层采样（核心+长尾+异构硬件）；最小干预成本正则化；补丁适用条件 φ_cond 显式建模上下文 |
| 自进化飞轮「跑偏」无人兜底 | 连续自动晋升导致能力偏离人类意图/安全边界 | **人工闸口**：累计 50 个自动晋升或周度 → 强制人工审核报告；安全红线（力/速度/工作空间/碰撞）硬约束不可补丁修改 |
| 云边同步版本偏斜导致推理不一致 | GenWorld/CausalEngine/EvoLoop 版本不匹配 | 版本向量强制对齐：边缘启动/心跳校验 (Φ_wm_ver, 𝒢_ver, Enc_anom_ver)；不匹配拒绝关键任务、回退降级模式 |
| 计算资源争用（GenWorld 想象环 vs 控制环） | GPU 显存/算力被 DiT-S 占用导致 VP-Estimator/DT-Skill 推理延迟 | 专用推理流/显存分区；GenWorld 降级为 CPU/轻量 MLP 预测模式（仅残差监控）；优先级抢占控制环 |
| 反事实生成延迟阻塞实时决策 | CausalEngine 请求反事实时 GenWorld 展开 > 100ms | 异步非阻塞：请求入队，FrameGuard 先执行最小干预合成（基于当前 SCM 干预查询 < 1ms），反事实结果异步回调用于事后分析/补丁合成 |

---

## 6. 与旧轮的复用（承接而非推翻）

| 旧轮组件 | 本轮复用/扩展方式 |
|---|---|
| DTMC (第 1 轮) | 核心控制回路 (DT-Motion/DT-Exec/DT-Skill/FrameGuard) 保持不变；COGENT 仅注入：参数补丁、最小干预动作、反事实信用分配、目标条件先验、复合触发条件 |
| VSHI (第 2 轮) | VP-Estimator/VS-Loop/HCI-Guide 保持不变；注入：世界模型残差修正、因果自适应增益、主动 HCI 请求、逆向指点建议 |
| CEPH (第 3 轮) | CE-Inference/Fleet-Bench/PHM-Health 保持不变；注入：EvoLoop 补丁→蒸馏管线（模型回流闭环）、影子验证复用 Bench Runner、因果图显式建模健康链路、世界模型预测健康轨迹 |
| MVG-Sitdown (第 0 轮) | 3D 语义锚点 F_o 作为 GenWorld 视觉 Token 的几何先验；World Model 可辅助锚点重建/漂移预测 |
| ENDURE 进度 critic | 进度判定 p_t 复用；GenWorld 奖励预测 r̂ 作为进度 critic 辅助信号；CausalEngine 反事实归因指导进度异常恢复 |
| LEDT 契约测试 | 新增：世界模型物理一致性契约、因果图稀疏性/识别性契约、EvoLoop 补丁验证契约、COGENT 注入接口契约 |

---

## 7. 下轮计划

1. **GenWorld 物理约束原型**：在 Isaac Sim 32 任务上训练 DiT-XL/S；消融物理约束损失（碰撞/能量/动力学）对幻觉率的影响；蒸馏 DiT-S/INT8 单步采样 < 50ms；边缘 20Hz 想象环集成 VP-Estimator 残差监控 A/B 测试。
2. **CausalEngine 因果图构建与识别**：从 PHM-L3 GNN 迁移初始化；NOTEARS 约束优化 + 专家先验掩码；Pearl 反事实识别条件校验（d-分离/后门准则）；边缘 MLP/小 GNN 部署 < 1ms 验证。
3. **EvoLoop 端到端首飞**：接入四源异常流（HCI/Bench/PHM/CE 实时流）；统一编码器蒸馏部署；HDBSCAN 聚类 + 因果根因标注（人工种子 20 簇 → 自动传播）；首批反事实补丁合成（策略/模型/参数）；Fleet-Bench 影子验证管线自动化跑通。
4. **COGENT 集成压测**：5 机器人 × 32 任务 × 200 Episodes，注入 OOD 物体/光照/故障/磨损；指标：零样本成功率提升 (目标 +15%)、自主恢复率 (目标 > 60%)、补丁通过率 (目标 > 70%)、模型回流周期 (目标 < 1 周)、幻觉/伪因果拦截率 (目标 > 95%)。
5. **COGENT-Bench 认知基准 v1.0 发布**：定义三大指标族——零样本泛化 (未见物体/场景成功率)、反事实推理 (干预预测准确率/最小干预最优率)、自主进化 (补丁晋升率/能力沉淀周期)；纳入 Fleet-Bench 回归矩阵，CI/CD 集成「提交即认知评测」。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 第 4 轮（灵感词：世界模型 / 因果推理 / 自进化）

> 检索日期：2026-12-31。本轮承接第 3 轮 CEPH（云边协同推理 CE-Inference + 多机评测 Fleet-Bench + 预测性维护 PHM-Health）、第 2 轮 VSHI（视觉伺服 VS-Loop + 人机交互 HCI-Guide + 视觉感知 VP-Estimator）、第 1 轮 DTMC（跨任务迁移 DT-Skill + 阻抗控制 DT-Motion + 语义锚点 DT-Exec）。**不推翻 CEPH/VSHI/DTMC，只在其之上叠加「生成式世界模型层」、「结构因果推理层」、「自进化数据飞轮层」三大认知级组件**，合称 **COGENT（Cognitive Evolution & Generative NTelligence）**。所有外部事实给出链接，存疑处标注置信度。

## 0. 一句话判断

**最值得押注：COGENT——在舰队级 CEPH 之上，引入「可微分世界模型」支撑长时程想象与反事实推演、「结构因果模型」将相关性升级为可干预的因果机制、「自进化飞轮」闭环「感知-推理-决策-验证-沉淀」实现零样本泛化与持续自举。** CEPH 解决舰队部署的算力/评测/可靠性，COGENT 解决「理解世界、推演未来、自我进化」的认知闭环。

---

## 1. 思考过程（可审计摘要）

### 1.1 先看问题：为什么 CEPH 舰队仍无法实现「零样本泛化」与「持续自进化」？

CEPH 已构建：云边协同推理（模型回流）、多机统计评测（泛化量化）、三层预测性维护（故障前置）。但面对 32 任务的长尾分布、未见物体/场景/扰动、以及 180 秒预算内的在线适应，存在四个认知级缺口：

- **缺乏「内部模拟器」**：DTMC/VSHI 仅在实机/仿真中「试错」；无「大脑内推演」能力——无法在执行前「想象」多步后果、评估风险、规划备选；HCI-Guide 依赖人类直觉，缺乏自主「心理模拟」。
- **相关性≠因果性**：PHM-L3 用 GNN/SCM 拟合关节→技能→任务的统计关联，但未显式建模「干预 do(·) 下的分布变化」；当分布偏移（新物体、新光照、磨损）发生，相关性失效，无法通过因果推理「归因-反事实-干预」快速适应。
- **数据飞轮非闭环**：HCI 纠偏、Fleet-Bench 失败簇、PHM 健康退化、CE-Inference 硬样本——四大数据源各自为战，未形成「异常检测→根因定位→反事实生成→策略修补→验证固化→模型回流」的完整自进化闭环。
- **长时程信用分配缺失**：180 秒/任务，稀疏奖励（仅终局成功/失败）；DT-Skill 的 Adapt 仅微调局部参数，无法归因「第 3 步的视觉对齐偏差导致第 15 步插入失败」，也无法合成「反事实成功轨迹」用于离线学习。

结论：CEPH 给舰队装上了「算力引擎、评测仪表盘、健康监护仪」，还需给大脑装上「世界模拟器、因果推理器、自进化闭环」。

### 1.2 三个新灵感词的缺口映射

- **世界模型**：引入 **GenWorld（生成式世界模型层）**：以 Diffusion Transformer / Video PoT (Prediction of Trajectory) 为骨干，输入 (o_{t-H:t}, a_{t-H:t-1}) → 生成未来 K 步的多模态预测 (ô_{t+1:t+K}, r̂_{t+1:t+K}, donê) + 不确定性。用于：(a) 规划时树搜索/MPC 想象推演；(b) 反事实生成「若第 3 步修正对齐则第 15 步成功」；(c) 离线数据增强（合成稀有失败/成功轨迹）。
- **因果推理**：引入 **CausalEngine（结构因果推理层）**：将 PHM-L3 的统计图升级为显式 SCM（结构因果模型），节点为 {关节健康、视觉不确定性、技能参数、环境上下文、任务成功}；边为可干预机制。支持：(a) 根因定位：do(视觉对齐修正) → 任务成功率 Δ；(b) 反事实查询：Y_{do(X=x)}；(c) 传递干预：自动生成最小干预集合（如「仅调整阻抗 K_p + 请求 HCI 指点」）。
- **自进化**：引入 **EvoLoop（自进化数据飞轮层）**：四源融合（HCI 纠偏、Bench 失败、PHM 退化、CE 硬样本）→ 统一异常表征 → 根因聚类 → 反事实生成 → 策略/模型补丁合成 → Fleet-Bench 验证 → 云边热更新 → 沉淀为新基座能力。实现「零人工介入的持续能力跃迁」。

### 1.3 创意生成（在 CEPH/VSHI/DTMC 基础上叠加，不推翻）

#### 1.3.1 GenWorld：生成式世界模型层（世界模型）

**设计原则**：多模态生成（视觉+本体+力+奖励）、可控生成（条件动作序列）、不确定性量化（集成/扩散方差）、轻量化部署（边缘蒸馏 < 50ms/步）。

- **骨干架构**：DiT (Diffusion Transformer) + 多模态 Tokenizer。
  - 视觉：DINOv2-S 特征 → VQ-VAE 编码为离散 Token（压缩 32×）。
  - 本体/动作/力/奖励：连续值 → 标量量化 Token。
  - 条件：历史窗口 H=16 步，动作序列 A_{t:t+K-1}（规划时由 MPC/采样给出）。
  - 生成目标：下一步多模态观测 + 奖励 + 终止标志。
- **训练数据**：舰队全量轨迹（33k 演示 + CEPH 积累的 100k+ Episodes）+ 仿真域随机化（Isaac Sim/MuJoCo，百万级）。
- **蒸馏管线**：云端 DiT-XL (1B) → 边缘 DiT-S/INT8 (50M) + 一致性蒸馏 (Consistency Distillation) 单步采样 → < 50ms/步（H100/A100 推理），边缘可跑 20Hz 想象环。
- **推理模式**：
  - **单步预测**：给定 (o_{t-H:t}, a_t) → ô_{t+1}（VP-Estimator 修正/异常检测用）。
  - **K 步展开**：给定动作序列 → (ô, r̂, donê)_{t+1:t+K}（MPC/树搜索用）。
  - **反事实生成**：给定 (o_{t-H:t}, a_{t:t+K-1}^{cf}) 其中 a^{cf} 为干预动作（如「第 3 步加入视觉伺服修正」）→ 生成反事实轨迹（信用分配/策略修补用）。
  - **逆向推理**：给定目标状态 g → 反向扩散推断动作序列（目标条件规划用）。

#### 1.3.2 CausalEngine：结构因果推理层（因果推理）

**设计原则**：显式 SCM 而非黑盒 GNN、支持 do-演算、反事实识别、最小干预合成、在线结构学习。

- **因果图定义**（节点 → 机制方程）：
  - H_joint^j ← f_j(电流谱, 温度趋势, 振动, 编码器噪声, U_j)  [外生噪声]
  - Σ_s ← f_vis(光照, 遮挡, 相机位姿, 物体纹理, H_joint^cam, U_vis)
  - H_skill^s ← f_skill(H_joint^{j∈s}, Σ_s, τ_task, U_skill)
  - Succ_task ← f_task(H_skill^{s∈task}, 环境上下文 ctx, U_task)
  - 其中 U_* 为外生噪声，f_* 为可微神经网络（云端训练，边缘部署 MLP/小 GNN）。
- **三层推理能力**：
  1. **关联 (Seeing)**：P(Succ | H_joint, Σ_s, H_skill, ctx) —— 标准预测，PHM-L3 已有。
  2. **干预 (Doing)**：P(Succ | do(H_skill^s = h'), H_joint, Σ_s, ctx) —— 模拟「若强制技能可行度为 h'」的效果。用于：技能降级/迁移决策的量化评估。
  3. **反事实 (Imagining)**：P(Succ_{t+K} | o_{≤t}, do(a_{t:t+m} = a^{cf})) —— 「若在第 t 步执行干预动作 a^{cf}」的反事实结果。用于：长时程信用分配、最小干预合成。
- **最小干预合成算法**：给定当前状态 s_t、目标成功率阈值 τ_succ，求解：
  ```
  min_{A_int} ||A_int||_0  s.t. P(Succ | do(A_int), s_t) ≥ τ_succ
  A_int ⊆ {ΔK_p, ΔK_d, 请求 HCI 指点, 切换技能, 触发云端查询, 调整时间预算}
  ```
  用因果图的可加性结构 + 贪心/整数规划求解，输出「最小干预集合」注入 DT-Exec/FrameGuard/HCI-Guide。
- **在线结构自适应**：新任务/新硬件/新故障模式 → 触发因果发现（NOTEARS/连续约束优化）在少样本下更新边权重/新增边；云端聚合全舰队因果图 → FedCausal 聚合 → 下发边缘。

#### 1.3.3 EvoLoop：自进化数据飞轮层（自进化）

**设计原则**：四源统一异常表征 → 根因因果聚类 → 反事实补丁合成 → Fleet-Bench 验证闭环 → 模型/策略/参数热更新 → 沉淀基座。

- **四源异常统一编码**：
  - HCI 纠偏：(o_t, a_t^{human}, Δs*_human, 成功/失败) → 嵌入 z_hci
  - Bench 失败：(轨迹片段, 失败簇 ID, 触发条件规则) → 嵌入 z_bench
  - PHM 退化：(H_joint 趋势, RUL 分布变化, 触发的降级动作) → 嵌入 z_phm
  - CE 硬样本：(I, Σ_s, q, 不确定性类型) → 嵌入 z_ce
  - 统一编码器：多模态 Transformer (云端共享，边缘蒸馏) → z_anom ∈ ℝ^d
- **根因因果聚类**：
  - 在 z_anom 空间跑 HDBSCAN → 簇 C_k。
  - 对每簇，用 CausalEngine 反事实查询：do(干预集合) → 成功率提升 Δ。
  - 簇标签：{根因类型 (视觉/力控/感知/规划/硬件), 建议干预, 预期收益}。
- **反事实补丁合成**：
  - 针对高价值簇（占比大、Δ大、可自动修复），合成「策略/模型/参数补丁」：
    - **策略补丁**：行为克隆于反事实成功轨迹（GenWorld 生成）→ LoRA Δθ_skill。
    - **模型补丁**：VP-Estimator 检测头微调（硬样本重标签）→ LoRA Δθ_vis。
    - **参数补丁**：阻抗/视觉伺服/时间预算超参 Δψ（贝叶斯优化于反事实轨迹）。
  - 补丁版本化：patch_v = (簇 ID, 补丁类型, 权重, 适用条件, Fleet-Bench 报告)。
- **验证闭环与热更新**：
  - 补丁下发 → Fleet-Bench 影子模式跑 100 Episodes（is_benchmark=true，不影响生产）。
  - 统计检验：显著提升 (p<0.05, 效应量>δ) → 自动晋升为生产版本（云边热更新 LoRA/参数）。
  - 失败/退步 → 回滚，簇标记「需人工介入」。
- **基座能力沉淀**：
  - 通过验证的补丁聚合 → 云端持续预训练/蒸馏管线（CE-Inference 复用） → 新一代基座模型 Φ_cloud^{v+1}。
  - 关键反事实轨迹入库 → GenWorld 训练数据增强 → 世界模型能力跃迁。
  - 因果图结构更新 → CausalEngine 版本迭代。

---

## 2. 形式化定义（承接 CEPH/VSHI/DTMC 符号，新增认知级符号）

### 2.1 GenWorld 符号
- 世界模型骨干：Φ_wm^cloud (DiT-XL), Φ_wm^edge (DiT-S/INT8)。
- 多模态 Tokenizer：Enc_vis (DINOv2-S→VQ), Enc_prop (标量量化), Dec_vis, Dec_prop。
- 历史窗口：H=16，展开步数：K=10~20（覆盖典型技能时长）。
- 生成分布：P_θ(ô_{t+1:t+K}, r̂_{t+1:t+K}, donê | o_{t-H:t}, a_{t:t+K-1})。
- 不确定性：集成方差 Var_ensemble(ô) 或扩散采样方差。
- 反事实条件：a^{cf}_{t:t+m} = a_{t:t+m} ⊕ Δa_int（干预动作叠加）。

### 2.2 CausalEngine 符号
- 因果图：𝒢 = (𝒱, ℰ)，𝒱 = {H_joint^j, Σ_s, H_skill^s, Succ_task, ctx, ...}。
- 结构方程：v_i = f_i(pa(v_i), U_i)，f_i 为可微网络，U_i ∼ P_U（外生噪声）。
- 干预算子：do(X=x) 表示切断 X 的结构方程、强制赋值 x。
- 三层查询：P(Y | X) (关联), P(Y | do(X)) (干预), P(Y_{do(X)} | X', Y') (反事实)。
- 最小干预集合：A_int^* = argmin_{A_int} 𝒞(A_int) s.t. P(Succ | do(A_int), s_t) ≥ τ_succ。

### 2.3 EvoLoop 符号
- 统一异常嵌入：z_anom = Enc_anom(source, payload) ∈ ℝ^d。
- 异常簇：{C_k}_{k=1}^K，每簇 C_k = {z_i}，标签 ℓ_k = (根因类型, 建议干预, Δ收益)。
- 补丁：π_patch = (类型 ∈ {策略/模型/参数}, 权重 Δθ/Δψ, 适用条件 φ_cond, 验证报告)。
- 版本化基座：Φ_cloud^{v} = (Φ_wm, Φ_vis, Φ_skill, 𝒢, {π_patch}_{validated})。

### 2.4 跨层融合接口（COGENT 如何注入 CEPH/VSHI/DTMC）
- **VP-Estimator 注入**：GenWorld 单步预测 ô_{t+1} 与实测残差 → 异常检测/特征修正；反事实生成的「正确特征」作为训练目标微调检测头。
- **VS-Loop 注入**：CausalEngine 干预查询 do(视觉伺服增益 λ) → 成功率 Δ → 自适应调整 λ；GenWorld K 步展开评估不同 λ 下的收敛/发散风险。
- **HCI-Guide 注入**：EvoLoop 簇标签「需人工指点」→ 主动触发 HCI 请求；GenWorld 逆向推理生成「最优指点位置」建议操作员。
- **DT-Skill 注入**：策略补丁 LoRA Δθ_skill 热插拔；GenWorld 逆向规划生成目标条件动作先验；CausalEngine 反事实信用分配指导 Adapt 更新方向。
- **DT-Motion 注入**：参数补丁 Δψ (K_p, K_d, 超参) 直接热更新；CausalEngine 干预查询 do(阻抗参数) 量化收益。
- **DT-Exec 注入**：最小干预集合 A_int^* 作为「自主恢复动作」注入 FrameGuard/Deadline Scheduler。
- **FrameGuard 注入**：GenWorld 残差异常分数 + CausalEngine 根因置信度 → 复合触发条件。
- **CE-Inference 注入**：EvoLoop 验证通过的补丁 → 云端蒸馏管线 → 新一代 Φ_edge 下发（模型回流闭环）。
- **Fleet-Bench 注入**：EvoLoop 影子验证复用 Fleet-Bench Runner；新基准版本自动纳入 EvoLoop 验证矩阵。
- **PHM-Health 注入**：CausalEngine 结构方程显式建模 H_joint → H_skill → Succ 链路；GenWorld 预测未来健康轨迹辅助 L3 长时程预测。

---

## 3. 当前最大风险

**世界模型幻觉与因果图伪相关的双重放大**：GenWorld 在分布外 (OOD) 场景可能生成看似合理但物理不可行的轨迹（如穿透碰撞、能量不守恒）；CausalEngine 在少样本下可能学到虚假因果边（如「光照变化 → 任务成功」实为混杂）。二者耦合时，幻觉轨迹喂给因果引擎、伪因果指导世界模型训练，形成正反馈恶化。**必须**：(a) GenWorld 引入物理约束损失（碰撞/能量/动力学一致性）；(b) CausalEngine 强制稀疏性 + 反事实识别条件 + 专家先验边约束；(c) EvoLoop 验证阶段强制 Fleet-Bench 实机/高保真仿真核验，拒绝仅在模型内自洽的补丁。

---

## 4. 与旧轮的复用（承接而非推翻）

| 旧轮组件 | 本轮复用/扩展方式 |
|---|---|
| DTMC (第 1 轮) | 核心控制回路不变；COGENT 向 DT-Motion/DT-Exec/DT-Skill/FrameGuard 注入：参数补丁、最小干预动作、反事实信用分配、目标条件先验 |
| VSHI (第 2 轮) | VP-Estimator/VS-Loop/HCI-Guide 不变；注入：世界模型残差修正、因果自适应增益、主动 HCI 请求、逆向指点建议 |
| CEPH (第 3 轮) | CE-Inference/Fleet-Bench/PHM-Health 不变；注入：EvoLoop 补丁→蒸馏管线（模型回流）、影子验证复用 Bench Runner、因果图显式建模健康链路、世界模型预测健康轨迹 |
| MVG-Sitdown (第 0 轮) | 3D 语义锚点 F_o 作为 GenWorld 视觉 Token 的几何先验；World Model 可辅助锚点重建/漂移预测 |
| ENDURE 进度 critic | 进度判定 p_t 复用；GenWorld 奖励预测 r̂ 作为进度 critic 的辅助信号；CausalEngine 反事实归因指导进度异常恢复 |
| LEDT 契约测试 | 新增：世界模型物理一致性契约、因果图稀疏性/识别性契约、EvoLoop 补丁验证契约、COGENT 注入接口契约 |

---

## 5. 下轮计划

1. **GenWorld 离线原型**：在 33k 演示 + 100k 仿真轨迹上训练 DiT-XL/S；物理约束损失（接触/能量/动力学）消融；蒸馏 DiT-S/INT8 单步采样 < 50ms；边缘 20Hz 想象环集成 VP-Estimator 残差监控。
2. **CausalEngine 因果图构建**：从 PHM-L3 GNN 迁移初始化结构；NOTEARS 约束优化学习边权重；专家先验注入（关节→技能→任务、光照→视觉不确定性）；反事实识别条件校验（Pearl 判别准则）。
3. **EvoLoop 端到端跑通**：接入四源异常流（HCI/Bench/PHM/CE）；统一编码器训练；HDBSCAN 聚类 + 因果根因标注；反事实补丁合成（策略/模型/参数）；Fleet-Bench 影子验证管线自动化；首批补丁热更新闭环。
4. **COGENT 集成压测**：5 机器人 × 32 任务 × 100 Episodes，注入 OOD 物体/光照/故障；指标：零样本成功率提升、自主恢复率、补丁通过率、模型回流周期、幻觉/伪因果拦截率。
5. **认知基准发布**：定义「零样本泛化」「反事实推理」「自主进化」三大认知指标族；建立 COGENT-Bench v1.0，纳入 Fleet-Bench 回归矩阵。
<!-- IDEA:END -->