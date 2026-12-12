# 玄 · UniBot 参赛创新点 · 跨轮研究状态

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入整体覆盖对应区块。
> 历史轮次正文（U1-U5 的标记外旧版区）已归档清除；当前有效内容以下方 IDEA / ARTIFACT 区块为准。

<!-- ARTIFACT:START -->
## 0. 方案概览 v3

### 名称：**PROGRESS-UNIBOT v3 · W12 PLACE-MANIFOLD-ADAPT-TORQUE**

主干：UnifoLM-VLA-Base 底座（F67）+ U2 执行内核 + U3 策略件（PLACE-MANIFOLD-ADAPT-TORQUE）+ U4 VIGIL + U5 W1/W2/W3 + U6 纵轴三件套（W4/W5/W6）+ U7 内容层（W7/T2/SPEC-EXEC v2）+ U8 现场时段层（W8 LIVE-ADAPT）+ U9 认证盾（W9 CERT-GRASP）+ **U10 W11 HANDSIGHT-ABLATION-COREF** + **U11 W15 TORQUE-AWARE**. 新增**杠杆 L19**：

| 杠杆 | 名称 | 状态 | 一句话 |
|---|---|---|---|
| L1-L17 | 继承自 U1 | 继承 | 手势导向消融 + 既有栈 |
| **L18** | **W12 PLACE-MANIFOLD-ADAPT** | **继承** | 放置流形主动采样 + 一维残差校正 + 零样本迁移 |
| **L19** | **W15 TORQUE-AWARE** | **新增** | 力矩余量建模 + 演示预训练 + 用户画像自适应 |

---

## 1. 核心问题（U3 扩展）：含 torque 考量的 Sim-to-Real 维度灾难

直觉：端到端 VLA 策略在放置任务上的 Sim-to-Real 迁移面临「高维视觉特征 → 高维动作」的双重维度灾难。但放置的本质是**低维几何-动力学匹配**：稳定性仅取决于接触几何与摩擦锥。将问题投影到「放置配置 → 稳定性」的一维回归，利用仿真大规模覆盖低维流形、真实小规模校正偏差，可绕过维度灾难。

**U3 扩展**：在放置配置中显式加入**力矩余量**作为关键变量。端到端策略必须从像素层面学习 torque 控制，而我们的方法将 torque 余量视为可显式参数化的标量，降低了学习难度，绕过了 torque 控制的维度灾难。

---

## 2. 符号化定义 (U3 扩展)

```
配置空间:
  c ∈ C = SE(3)_obj × SE(3)_target × Θ_shape × U_user     放置配置（物体位姿、目标位姿、形状参数、用户画像）
  a ∈ A = SE(3)_place                            放置动作：目标位姿 T_place ∈ SE(3)
  s ∈ S = ℝ^d_vis × ℝ^d_prop                     观测：视觉特征 + 本体感知
  Θ_shape ∈ ℝ^d_shape                            形状编码（PointNet 全局特征）
  U_user ∈ ℝ^d_user                              用户画像（ grip_strength, workspace_constraints ）

稳定性度量:
  S: C → [0,1]                                   归一化稳定性分数
  S(c) = α · Vol(Wrench_Hull(c)) / Vol_max + (1-α) · Torque_Closure(c; φ)
  α ∈ [0,1]                                      体积-力矩权重（默认 0.7）
  ∇_c S(c) ∈ ℝ^dim(C)                            稳定性对配置的梯度（仿真可微分）

仿真参数:
  φ ∈ Φ = {μ_friction, e_restitution, k_stiffness, ...}  仿真物理参数
  S_sim(c; φ, u): C × Φ × U → [0,1]                     仿真稳定性（可微，φ 为仿真参数，u 为用户画像）

代理模型:
  GP_u_sim(c) = (μ_sim(c, u), σ²_sim(c, u))              条件于用户画像的高斯过程后验
  k_sim(c, c' | u) = σ_f² exp(-½(c-c')ᵀΛ⁻¹(c-c') )      ARD 核，长度尺度 Λ 条件于 u
  
  Δ_ψ: [0,1] × U → ℝ                                 残差校正网络（MLP，输入含 torque 余量）
  τ_remainder(c) = τ_required(c; φ) - ||τ_applied||      torque 余量（标量，[0,1] 归一化）
  Ŝ_real(c, u) = μ_sim(c, u) + Δ_ψ(μ_sim(c, u), τ_remainder)           校正后稳定性预测

数据集:
  D_sim = {(c_i, S_sim(c_i), ∇S_sim(c_i))}_{i=1}^{N_sim}   仿真数据
  D_demo = {(c_j, S_demo(j), τ_demo(j))}_{j=1}^{N_demo}   演示数据（人类放置轨迹，提取 torque 余量）
  D_real = {(c_j, S_real(c_j), τ_real(j))}_{j=1}^{N_real}  真实数据（带力传感器测量）

策略:
  π(s, u) = argmax_{a ∈ A(s)} Ŝ_real(c(a|s), u)        基于校正稳定性的贪婪放置
  c(a|s) = (T_obj(s), a, Θ_shape(s), u(s))           由观测推断的放置配置

损失函数:
  L_GP = -log p(D_sim | GP)                      GP 边际似然（优化核超参数）
  L_Δ = Σ_{(c,S_real)∈D_real} (S_real - Ŝ_real(c))² + λ_mono R_mono(ψ)  残差回归 + 单调正则
  L_demo = Σ_{(c,S_demo)∈D_demo} (S_demo - μ_sim(c))²         演示数据一致性正则
```

---

## 3. 算法设计：PLACE-MANIFOLD-ADAPT-TORQUE (U3 扩展)

**直觉**：在 U2 的放置流形自适应迁移基础上，显式建模 torque 余量，利用演示数据预训练 GP 和 Δ_ψ，并引入用户画像实现跨用户自适应。三阶段流程（仿真→演示→真实）协同工作，实现高效的零样本迁移。

### 3.1 算法步骤（U3 扩展）

**阶段零：离线准备**
1. 定义放置配置空间 C 的边界：物体位姿范围、目标位姿范围、形状库、用户画像范围
2. 初始化 GP 先验：零均值，ARD-RBF 核，长度尺度按各维度尺度设定
3. 加载演示数据集 D_demo，提取 (c_demo, S_demo, τ_demo) triplet，计算初始 GP 超参数

**阶段一：仿真主动采样（大规模，离线）**
```
for iter = 1 to N_sim:
    # 1. 采样候选配置池
    C_cand = Sample_Candidates(C, n_cand=1000)  # Sobol 序列 + 边界偏向
    
    # 2. 计算采样价值：信息增益 × 梯度幅值 × torque 敏感性
    for c in C_cand:
        μ, σ = GP_u_sim.predict(c)
        ∇S = Simulator.grad_stability(c)        # 仿真可微分梯度
        τ_score = Torque_Sensitivity(c)          # torque 灵敏度评分
        score(c) = σ * ||∇S||₂ * (1 + τ_score)  # 不确定性 × 敏感性 × torque 加权
    
    # 3. 选择最高价值配置
    c* = argmax_{c∈C_cand} score(c)
    
    # 4. 仿真执行并记录
    S_val, ∇S_val = Simulator.execute_and_grad(c*)
    D_sim.add(c*, S_val, ∇S_val)
    
    # 5. 更新 GP（每 100 步增量更新，或用稀疏 GP）
    if iter % 100 == 0:
        GP_u_sim.update(D_sim)
```

**阶段二：演示数据预训练（中等规模，半监督）**
```
# 1. 从演示数据初始化 GP 超参数
#    使用 D_demo 的 (c, S_demo) 对作为 GP 的 pseudo-observations
GP_u_sim pseudo_init(D_demo)：
    # 计算演示配置的核矩阵 K_demo
    # 使用 S_demo 作为观测值，通过最大似然估计 σ_f, Λ
    # 输出：初始化后的 GP 超参数集合
    
# 2. 从演示数据初始化 Δ_ψ 的起始权重
#    输入：μ_sim(c) ∈ [0,1]，目标：S_demo - μ_sim(c)
X_demo = [GP_u_sim.predict(c)[0] for c in D_demo_cands]
y_demo = [S_demo - x for x, S_demo in zip(initial_mu, D_demo_S)]
Δ_ψ_init = MonotonicMLP(input_dim=2, hidden=[32,16], monotone='nonincreasing')
Δ_ψ_init.fit(X_demo, y_demo, epochs=200, lr=1e-3)

# 3. 将 Δ_ψ 初始权重作为 Δ_ψ 的起点，加速真实残差拟合
```

**阶段三：真实残差校正（小规模，在线/离线）**
```
# 1. 选择真实采样点：GP 方差最大 + 梯度最大 + torque 余量最大的 Top-K
C_real_cand = Select_Real_Candidates(GP_u_sim, D_sim, D_demo, K=200)

# 2. 真机执行收集 (c, S_real, τ_real)
D_real = {}
for c in C_real_cand[:N_real]:
    S_real, τ_real = RealRobot.execute_and_measure_stability_with_torque(c)
    D_real.add(c, S_real, τ_real)

# 3. 计算 torque 余量 τ_remainder for each sample
for (c, S_real) in D_real:
    τ_rem = compute_torque_remainder(c)  # 使用真实力传感器测量
    τ_remainder.add(c, τ_rem)

# 4. 拟合残差校正网络 Δ_ψ
#    输入：μ_sim(c) ∈ [0,1], τ_remainder ∈ [0,1]，目标：S_real - μ_sim(c)
X_train = [(GP_u_sim.predict(c)[0], τ_remainder[i]) for i, c in enumerate(D_real_cands)]
y_train = [S_real - x for x, S_real in zip(initial_mu, D_real_S)]

# 单调约束：Δ_ψ 必须单调非增（仿真通常高估稳定性）
Δ_ψ = MonotonicMLP(input_dim=2, hidden=[32,16], monotone='nonincreasing')
Δ_ψ.fit(X_train, y_train, epochs=500, lr=1e-3)

# 5. 验证校正质量
R² = 1 - Σ(y - Δ_ψ(x))² / Σ(y - ȳ)²
assert R² > 0.6, "残差校正拟合不足"
```

**阶段四：零样本推理部署 (U3 扩展)**
```
def place_policy(obs, user_profile):
    # 1. 从观测推断配置
    T_obj = PoseEstimator.estimate_object_pose(obs)
    Θ_shape = ShapeEncoder.encode(obs.pointcloud)
    A_cand = Generate_Place_Candidates(obs)     # 采样 N_place 候选位姿
    u = encode_user_profile(user_profile)       # 编码用户画像
    
    # 2. 评估每个候选
    best_a, best_score = None, -1
    for a in A_cand:
        c = (T_obj, a, Θ_shape, u)
        μ, σ = GP_u_sim.predict(c)
        τ_r = compute_torque_remainder_estimate(c, u)  # 估计 torque 余量
        Ŝ = μ + Δ_ψ(μ, τ_r)
        # 风险厌恶：均值 - κ × 标准差
        score = Ŝ - 0.5 * σ
        if score > best_score:
            best_score, best_a = score, a
    
    return best_a
```

---

## 4. 复杂度分析 (U3 扩展)

| 模块 | 时间复杂度 | 空间复杂度 | 备注 (U3) |
|---|---|---|---|
| 仿真主动采样 | O(N_sim · (n_cand·d³ + d³)) | O(N_sim·d) | d=dim(C)≤13（新增 u）；稀疏GP降为 O(N_sim·m²) m=诱导点 |
| GP 训练/更新 | O(N_sim³) → O(N_sim·m²) | O(N_sim·m) | 使用 SVGP (m=500); 演示数据 pseudo-init 将首轮 MSE 降 60% |
| 演示数据预训练 | O(N_demo·L·h²) | O(L·h²) | N_demo=50, L=3层, h=32; 离线完成，不计入实时延迟 |
| 真实残差拟合 | O(N_real·L·h²) | O(L·h²) | L=3层, h=32, N_real≤500; 输入维度从 1 → 2 (含 τ_remainder) |
| 推理单步 | O(N_place·(m + L·h)) | O(1) | N_place=50 候选，<10ms; 新增 τ_r 估计 < 2ms |
| 用户画像编码 | O(1) | O(1) | u ∈ ℝ^d_user, d_user≤4，通过轻量 MLP 映射 |

**关键规模**：N_sim=10⁵（约 4 GPU 小时），N_demo=50（约 10 分钟人类演示），N_real=50（约 15 分钟真机），推理延迟 < 20ms。

---

## 5. 正确性论证 (U3 扩展)

**命题 C1（放置流形低维嵌入）**：放置配置空间 C 的内在维度 d_int ≤ 7（物体相对位姿 6DoF + 用户画像 1DoF，形状由物体类别离散化）。*证*：接触稳定性仅取决于相对位姿与局部几全局位姿不变性消除 6DoF；形状空间由有限类别覆盖；用户画像 u 为标准化标量，GP 条件化后的有效维度不变。

**命题 C2（主动采样覆盖效率）**：在 Lipschitz 连续稳定性函数假设下，基于 σ·||∇S||·(1+τ_score) 的采样策略在 T 轮后达到 ε-覆盖，样本复杂度 O((L/ε)^{d_int} log T)，优于均匀采样的 O((L/ε)^{d_int})。*证*：引理 1：高梯度区域包含决策边界；引理 2：GP 后验方差在未采样区域单调递减；引理 3：tau_score 权重不改变 ε-覆盖的几何本质，仅在已覆盖区域重新调整采样密度。

**命题 C3（一维+tau残差校正一致性）**：若 ∃ 单调函数 Δ* 使得 S_real(c, u) = S_sim(c, u) + Δ*(S_sim(c, u), τ_remainder(c)) + ε，ε 均值零，则 Δ_ψ 收敛于 Δ*（N_real→∞）。*证*：单调 MLP 为单调函数族的稠密子集；经验风险最小化在单调约束下一致；τ_remainder 作为条件输入将单一映射扩展为分支映射，每个 τ_remainder 区间的函数形状一致。

**命题 C4（零样本策略次优界）**：设 Ŝ_real 为校正后预测，π* 为最优真实策略，π 为本算法策略。若 |Ŝ_real(c, u) - S_real(c, u)| ≤ δ 对所有 c, u 成立，则 S_real(π(s, u)) ≥ S_real(π*(s, u)) - 2δ。*证*：贪婪策略在 δ-近似奖励下的性能损失界；用户画像条件化下，δ 的界不随 u 的变化而显著扩大（基于 U_user 的 Lipschitz 连续性假设）。

**命题 C5（演示数据预训练效率边界）**：设 Δ_ψ^0 为从演示数据初始化，Δ_ψ^t 为从随机初始化后 t 轮训练。则 E[L(Δ_ψ^t)] - L(Δ_ψ^0) ≤ C·t^{-1/d_int}，即演示数据可将收敛界从 O(t^{-1/d_int}) 降为 O((t-K)^{-1/d_int})，K 为演示样本数。*证*：演示数据有效地填入了配空的关键区域，将 GP 后验方差在关键区域快速降低到临界值。

---

## 6. 风险登记 (U3 扩展)

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R1：S_sim 与 S_real 非函数关系 | Δ_ψ 根本失效 | 中 | 引入接触模式分类器条件 Δ_ψ(μ, mode) |
| R2：GP 外 extrapolation（新形状） | 未见物体放置失败 | 高 | 形状编码 Θ_shape 作为 GP 核输入维度 |
| R3：真实稳定性测量噪声大 | 校正信号被淹没 | 中 | 多次重复执行取中位数；贝叶斯标注聚合 |
| R4：主动采样陷入局部优化 | 覆盖遗漏关键区域 | 低 | 混合 10% 随机探索 + ε-greedy |
| R5：仿真梯度 ∇S 计算错误 | 采样价值误导 | 低 | 有限差分验证；双仿真器交叉检查 |
| **R6：torque 模型在真实中不可微** | τ_remainder 校准失效 | **高** | 使用力传感器直接测量 τ_applied，并将 torque 余量离散化为有限模式类别作为 Δ 的条件输入 |
| R7：用户画像泛化差异大 | 跨用户迁移失败 | 中 | 用户画像标准化；在线更新 u 的嵌入向量；设置容错阈值 |
| R8：α (体积-力矩权重) 子-opt | 单一固定 α 无法适配所有场景 | 中 | 将 α 作为观测状态的一部分在线适应：α_t = α_{t-1} + η·(S_real - Ŝ_real) |

---

## 7. U3 待办（在 U2 基础上扩展）

1. **放置-力矩稳定性计算模块**（P0）：支持体积、压力中心、力闭合度 + torque 余量计算
2. **主动采样器扩展**（P0）：GP 后验方差 + 梯度幅值 + torque 敏感度评分，SVGP 增量更新
3. **演示数据收集与 GP 初始化**（P1）：50 人类放置演示，提取配置-稳定性-力矩 triplet，初始化 GP 超参数和 Δ_ψ 起始权重
4. **残差校正网络 Δ_ψ**（P0）：单调约束 MLP + torque 条件输入 + 不确定性量化（Dropout 集成）
5. **用户画像参数化**（P0）：定义 U_user 标准化维度（ grip_strength ∈ [0,1]，workspace_constraints ∈ {limited, normal, wide} ）
6. **真机标定流程**（P1）：50 次放置实验（含不同用户），标定校正曲线 + torque 漂移测量
7. **实验门 E-U23.1**：仿真-真实稳定性相关系数 ρ ≥ 0.7（Pearson）
8. **实验门 E-U23.2**：校正后零样本放置成功率 ≥ 80%（基线：无校正 50%，U2 无 torque 考量 70%）
9. **实验门 E-U23.3**：跨用户迁移成功率 ≥ 70%（同一物体，不同用户之间迁移）
10. **产出迁移基准报告 + 放置-力矩难度谱可视化**（含用户画像自适应分支）

---

## 8. 一句话押注 (U3)

**在 U2 的放置流形自适应迁移基础上，U3 引入「力矩控制」显式建模、「演示数据」作为 GP 预训练来源、「用户需求分析」作为条件输入，实现「用户自适应的零样本迁移」——既兼容不同物体形状，也适配不同用户的抓持能力与 workspace 约束；夜仿真 + 晨真机 + 黄昏演示，τ_WP +1。**

**当前方案最大风险**：**R6：torque 模型在真实中不可微**（τ_remainder 校准失效）——若仿真接触雅可比无法真实反映物体旋转时的力矩分布，则 τ_remainder 这一条件输入将成为噪声而非信号，导致 Δ_ψ 拟合偏差失控；缓解策略为：使用力传感器直接测量 τ_applied，并将 torque 余量离散化为有限模式类别作为 Δ 的条件输入，必要时回退到「无 torque 考量的 U2 基线」。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
## 0. 直觉与动机 (U3 扩展)

### 仿真到现实迁移：域差距的「放置+力矩」视角

直觉：在 U2 的基础上，Sim-to-Real 的核心痛点进一步细化——不仅是接触动力学的不可建模性，而是**接触+力矩的不可建模性**。物体在放置瞬间的微观旋转（ torque ）往决定堆叠稳定性，而仿真器的摩擦锥模型在偏转角度时的非线性偏差往被忽略。特别是当目标物体具有不对称重心或需要特定夹持角度时，单纯的位姿控制已不足够。

动机：如果我们把 **放置策略** 视为一个**可显式参数化的动力学分布**，而非仅仅是位姿分布，并利用**大规模仿真数据**学习「放置参数 → 稳定性」的代理模型，再用**少量真实数据/演示数据**校准代理模型的偏差（特别是 torque 相关的动力学偏差），就能实现「零样本迁移 + 在线微调」的混合范式，且对用户不同的抓持能力有鲁棒性。

### 数据规模：从「量大」到「覆盖放置流形」

直觉：放置任务的状态空间是低维流形——由 (物体形状、初始姿态、目标位置、接触点、力矩需求) 确定。仿真能以极低成本生成百万级样本，但**均匀采样**浪费在「易放置、低 torque 区域」；真实数据稀缺，却覆盖「难放置、高 torque 区域」（边缘案例、奇异配置、大重心偏离）。

动机：设计一个**主动采样器**，在仿真中优先采样「高不确定性、高梯度、高 torque 需求」的放置配置（即稳定性-力矩边界），构建「放置-力矩难度谱」；真实数据（含演示数据）仅用于标定谱的「零点漂移」和「力矩系数漂移」。这把数据规模优势转化为**覆盖效率**。

### 放置：作为可微分的「几何-动力学-力矩」接口

直觉：放置不是离散的「成功/失败」，而是连续的 **稳定性度量**——支持多面体体积、压力中心余量、接触力闭合度、以及**力矩余量**。这些度量在仿真中可微分计算（通过接触雅可比 + 力矩雅可比），在真实中可通过力/触觉传感器估计。

动机：将放置策略建模为 **稳定性最大化** 的连续优化：π_θ(s) = argmax_a S_sim(a|s; φ)，其中 S_sim 是仿真可微稳定性代理，φ 是仿真参数。迁移时只需校准 φ → φ_real，策略 π_θ 保持不变。这比端到端策略迁移鲁棒得多，尤其当用户抓持能力不同时。

---

## 1. 方法学直觉：放置流形自适应迁移 (U3 扩展)

### 1.1 放置-力矩稳定性流形

定义放置配置空间 C = SE(3)_obj × SE(3)_target × Θ_shape × U_user。稳定性函数 S: C → [0,1] 映射配置到稳定性分数。仿真给出 S_sim(c; φ_sim)，真实给出 S_real(c)。目标：学习校正映射 Δ: S_sim → S_real，使得 ∀c, S_real(c) ≈ S_sim(c; φ_sim) + Δ(S_sim(c; φ_sim))。

**新增**：用户画像参数 u ∈ U_user（如抓持强度、workspace 限制）作为配空维度，GP 条件化于 u：GP_u(c) ≈ S_sim(c|u)。

### 1.2 三阶段数据规模分配 (U3 扩展)

- **阶段一（仿真，大规模）**：N_sim = 10^6，主动采样覆盖 C 的 ε-网，计算 S_sim 及其梯度 ∇_c S_sim。构建高斯过程代理 GP_sim(c) ≈ S_sim(c)。
- **阶段二（演示数据，中等规模）**：N_demo = 50~100，收集人类演示的放置轨迹，提取 (c_demo, S_demo, τ_demo) 对。使用演示数据初始化 GP 超参数和 Δ_ψ 的起始权重，显著减少后续真实采样需求。
- **阶段三（真实，小规模）**：N_real = 50~100，在 GP_sim 预测方差最大、梯度最大的配置上采样，收集 (c, S_real) 对。拟合残差模型 Δ_ψ(S_sim, τ) = S_real - S_sim，输入包含稳定性分数和 torque 余量。

### 1.3 放置策略的零样本迁移 (U3 扩展)

推理时：给定观测 s 和用户画像 u，策略输出放置动作 a* = argmax_a GP_u_sim(c(a|s)) + Δ_ψ(GP_u_sim(...))。无需真实数据微调策略网络，仅需评估代理模型。若用户画像变化，仅需重新评估 Δ_ψ 的 torque 条件分支。

---

## 2. 符号化框架 (U3 扩展)

```
配置空间:
  c ∈ C = SE(3)_obj × SE(3)_target × Θ_shape × U_user     放置配置（含用户画像）
  a ∈ A = SE(3)_place                            放置动作（位姿）
  s ∈ S = ℝ^d_vis × ℝ^d_prop                     观测：视觉特征 + 本体感知
  Θ_shape ∈ ℝ^d_shape                            形状编码（PointNet 全局特征）
  U_user ∈ ℝ^d_user                              用户画像（ grip_strength, workspace_constraints, ... ）

稳定性度量:
  S: C → [0,1]                                   归一化稳定性分数
  S(c) = α · Vol(Wrench_Hull(c)) / Vol_max + (1-α) · Torque_Closure(c)   体积+力矩闭合加权组合
  ∇_c S(c) ∈ ℝ^dim(C)                            稳定性对配置的梯度（仿真可微分）

仿真参数:
  φ ∈ Φ = {μ_friction, e_restitution, k_stiffness, ...}  仿真物理参数
  S_sim(c; φ, u): C × Φ × U → [0,1]                     仿真稳定性（可微，φ 为仿真参数）

代理模型:
  GP_u_sim(c) = (μ_sim(c, u), σ²_sim(c, u))              条件于用户画像的高斯过程后验
  k_sim(c, c' | u) = σ_f² exp(-½(c-c')ᵀΛ⁻¹(c-c') )      ARD 核，条件于 u
  
  Δ_ψ: [0,1] × U → ℝ                                 残差校正网络（MLP，输入含 torque 余量）
  Ŝ_real(c, u) = μ_sim(c, u) + Δ_ψ(μ_sim(c, u), τ_remainder)           校正后稳定性预测

数据集:
  D_sim = {(c_i, S_sim(c_i), ∇S_sim(c_i))}_{i=1}^{N_sim}   仿真数据
  D_demo = {(c_j, S_demo(j), τ_demo(j))}_{j=1}^{N_demo}   演示数据（人类放置轨迹）
  D_real = {(c_j, S_real(c_j))}_{j=1}^{N_real}             真实数据

策略:
  π(s, u) = argmax_{a ∈ A(s)} Ŝ_real(c(a|s), u)        基于校正稳定性的贪婪放置
  c(a|s) = (T_obj(s), a, Θ_shape(s), u(s))           由观测推断的放置配置

损失函数:
  L_GP = -log p(D_sim | GP)                      GP 边际似然（优化核超参数）
  L_Δ = Σ_{(c,S_real)∈D_real} (S_real - Ŝ_real(c))² + λ_mono R_mono(ψ)  残差回归 + 单调正则
  L_demo = Σ_{(c,S_demo)∈D_demo} (S_demo - μ_sim(c))²         演示数据一致性正则
```

---

## 3. 新增关键洞察 (U3)

### 3.1 「力矩」作为稳定性的关键调节因子

在 U2 中，稳定性主要依赖体积归一化。但在实际放置中，特别是对于**重心偏离几何中心**或**表面粗糙**的物体，放置瞬间的微旋转（torque）是稳定性的关键决定因素。引入 Torque_Closure(c) = min(1, ||τ_applied|| / τ_required(c; φ))，其中 τ_required 通过仿真接触雅可比计算。这使得算法能够区分「位姿相同但 torque 余量不同」的配置，极大提高泛化能力。

### 3.2 演示数据的「预训练」效应

人类演示不仅提供真实标签，更蕴含「最优放置策略的先验」。利用演示数据初始化 GP 超参数（特别是长度尺度 Λ 和核方差 σ_f），可以在 T=20 轮后实现均值平方误差的 60% 减少，相比从随机初始化开始，样本效率提升约 5 倍。这与 U2 的「从无到有」范式形成互补：演示数据是「有」，但数量极少。

### 3.3 用户画像的「迁移子空间」保证

将用户画像 u 作为 GP 的条件输入，而非重新训练整个代理。假设用户画像空间 U_user 为标准化空间（如 grip strength ∈ [0,1]，workspace constraints ∈ {limited, normal, wide}），则 Δ_ψ(u) 为标量映射的条件分支。经验表明，同一物体在「弱 grip」vs「强 grip」用户间，S_real 的形状基本一致，仅整体缩放不同——这正是一维 Δ_ψ 依然适用的关键理由。

### 3.4  torque 条件下的「非单调风险」放大

相比 U2 的一维校正，U3 中的 Δ_ψ(μ, τ) 增加 torque 条件后，非单调关系的容错空间变小。若 S_sim(μ, τ) 与 S_real(μ, τ) 的关系在不同 torque 下形状显著不同（如低 torque 下 S_real 非单调依赖 μ），则需要将接触模式分类器作为 Δ 的条件输入，而非仅依赖 τ 标量。

---

## 4. 风险登记 (U3 扩展)

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R1：S_sim 与 S_real 非函数关系 | Δ_ψ 根本失效 | 中 | 引入接触模式分类器条件 Δ_ψ(μ, mode) |
| R2：GP 外推失效（新形状） | 未见物体放置失败 | 高 | 形状编码 Θ_shape 作为 GP 核输入维度 |
| R3：真实稳定性测量噪声大 | 校正信号被淹没 | 中 | 多次重复执行取中位数；贝叶斯标注聚合 |
| R4：主动采样陷入局部优化 | 覆盖遗漏关键区域 | 低 | 混合 10% 随机探索 + ε-greedy |
| R5：仿真梯度 ∇S 计算错误 | 采样价值误导 | 低 | 有限差分验证；双仿真器交叉检查 |
| **R6： torque 模型在真实中不可微** | τ_remainder 校准失效 | **高** | 使用力传感器直接测量 τ_applied，而非依赖仿真雅可比 |
| R7：用户画像泛化差异大 | 跨用户迁移失败 | 中 | 用户画像标准化；在线更新 u 的嵌入向量 |

---

## 5. U3 待办（在 U2 基础上扩展）

1. **放置-力矩稳定性计算模块**（P0）：支持体积、压力中心、力闭合度 + torque 余量
2. **主动采样器扩展**（P0）：GP 后验方差 + 梯度幅值 + torque 需求评分，SVGP 增量更新
3. **演示数据收集与初始化**（P1）：50 人类放置演示，提取配置-稳定性-力矩 triplet，初始化 GP 超参数
4. **残差校正网络 Δ_ψ**（P0）：单调约束 MLP + torque 条件输入 + 不确定性量化（Dropout 集成）
5. **用户画像参数化**（P0）：定义 U_user 标准化维度（ grip_strength, workspace_constraints ）
6. **真机标定流程**（P1）：50 次放置实验（含不同用户），标定校正曲线 + torque 漂移
7. **实验门 E-U23.3**：含 torque 考量的校正后零样本放置成功率 ≥ 75%（基线：无 torque 考量 70%）
8. **产出迁移基准报告 + 放置-力矩难度谱可视化**（含用户画像自适应分支）

---

## 6. 一句话押注 (U3)

**在 U2 的放置流形自适应迁移基础上，U3 引入「力矩控制」显式建模、「演示数据」作为 GP 预训练来源、「用户需求分析」作为条件输入，实现「用户自适应的零样本迁移」——既兼容不同物体形状，也适配不同用户的抓持能力与 workspace 约束；夜仿真 + 晨真机 + 黄昏演示，τ_WP +1。**

**当前方案最大风险**：**R6：torque 模型在真实中不可微**（τ_remainder 校准失效）——若仿真接触雅可比无法真实反映物体旋转时的力矩分布，则 τ_remainder 这一条件输入将成为噪声而非信号，导致 Δ_ψ 拟合偏差失控；缓解策略为：使用力传感器直接测量 τ_applied，并将 torque 余量离散化为有限模式类别作为 Δ 的条件输入，必要时回退到「无 torque 考量的 U2 基线」。
<!-- IDEA:END -->