# UB-V2-RL1 参赛创新研究（灵感循环 · 单模型多任务 / 数据标注 / 推理延迟）· session r2 · 第 1 轮

**本轮随机灵感词**：动态避障、扩散策略、记忆检索
**上一轮基础**：无（第 1 轮从零开始）。三大灵感词指向同一个核心矛盾：**扩散策略建模能力强但推理慢（需多步去噪）、动态避障需 kHz 级反应、记忆检索可提供暖启动与经验复用**。本轮目标：设计一个**记忆增强的扩散策略**，在离线训练阶段学习多模态动作分布，在线推理时通过**记忆检索暖启动扩散采样**并结合**高频动态避障模块**实现实时闭环。

## 0. 问题设定与核心矛盾

| 维度 | 现状痛点 | 灵感词映射 |
|---|---|---|
| 策略表达 | 确定性策略/高斯策略难以捕捉多模态（如绕障左/右、力控软/硬） | **扩散策略**：去噪.score network 显式建模 $p(a_{0:H}\mid o)$ 的多模态分布 |
| 推理延迟 | 标准 DDPM 需 10-50 步去噪，单步 2-5ms → 总计 20-250ms，超 10Hz 预算 | **记忆检索**：检索相似轨迹片段作为扩散初始值 $x_T$，将去噪步数压至 3-5 步（一致性蒸馏 + 暖启动） |
| 避障反应 | 策略环 10Hz 无法应对突发动态障碍（人/移动物体），需 kHz 级局部修正 | **动态避障**：在关节环（1kHz）注入 CBF-QP 修正项，策略仅输出名义轨迹 + 避障元动作 |
| 数据效率 | 32 任务、长尾任务 <50 演示，纯 BC/扩散极易过拟合 | **记忆检索**：经验库存储 (obs, action, outcome) 三元组，测试时 k-NN 检索补全分布尾部 |

**核心假设**：记忆检索提供「好得多的初始噪声」，使少步扩散采样收敛到高质量模式；动态避障模块解耦「全局规划」（策略环）与「局部反应」（关节环），两者通过共享状态估计器协同。

## 1. 直觉与动机（三灵感词交叉）

### 灵感 1「扩散策略」→ 多模态动作生成器
**直觉**：机器人操作天然多模态（同一观测下：绕左/绕右、轻抓/重抓、插入/退出）。扩散模型通过迭代去噪 $x_t \to x_{t-1}$ 学习 $p(x_0\mid o)$ 的 score function $\nabla_{x_t}\log p(x_t\mid o)$，天然捕捉多模态、无需显式模式枚举。但标准采样太慢。
**形式化雏形**：条件扩散 $x_0 \sim p_\theta(x_0\mid o)$，前向 $q(x_t\mid x_0)$，反向 $p_\theta(x_{t-1}\mid x_t, o)$；训练目标 $\mathcal L = \mathbb E_{t,x_0,\epsilon}[\|\epsilon - \epsilon_\theta(x_t, t, o)\|^2]$。

### 灵感 2「记忆检索」→ 扩散暖启动器 + 长尾补全器
**直觉**：扩散采样从纯高斯噪声 $x_T \sim \mathcal N(0,I)$ 开始，「忘记」了任务结构。若能从经验库检索相似情境下的专家动作片段 $\tilde a_{0:H}$，经编码器映射为潜在 $z \approx x_0$，再加噪至 $x_T$ 作为采样起点，去噪轨迹将大幅缩短。同时，长尾任务的稀疏演示可被检索增强——把「记忆」当作条件先验 $p(x_0\mid o, \mathcal M)$。
**形式化雏形**：经验库 $\mathcal M = \{(o_i, a_i, y_i)\}$；检索 $k$-NN：$\mathcal N_k(o) = \text{top-}k(\text{sim}(\phi(o), \phi(o_i)))$；暖启动 $x_T = \sqrt{\bar\alpha_T}\cdot\text{Enc}(\text{mean}(\mathcal N_k)) + \sqrt{1-\bar\alpha_T}\cdot\epsilon$；条件先验 $p(x_0\mid o, \mathcal M) \propto p(x_0\mid o) \prod_{i\in\mathcal N_k} \mathcal N(x_0; \text{Enc}(a_i), \sigma^2 I)$。

### 灵感 3「动态避障」→ 高频反应层 + 策略环解耦
**直觉**：扩散策略在 10Hz 产出名义 chunk $a_{0:H-1}$；但动态障碍（人突然闯入、传送带物体偏移）需 1kHz 反应。不应让扩散策略直接输出避障动作（推理太慢、训练分布外泛化差），而应：策略环输出「名义轨迹 + 避障元动作（如：期望末端速度、阻抗参数、CBF 约束集）」，关节环在 1kHz 解 CBF-QP 得修正力矩。两环通过共享 EKF 状态估计器耦合。
**形式化雏形**：策略输出 $\pi_\theta(o) = (\hat a_{0:H-1}, v_{\text{des}}, K_p, K_d, \mathcal H_{\text{CBF}})$；关节环：$\min_\tau \|\tau - \tau_{\text{nom}}\|^2 \text{ s.t. } \dot h(x) + \alpha h(x) \ge 0$（CBF 约束），$\tau_{\text{nom}} = J^\top(K_p(x_d - \hat x) + K_d(- \dot{\hat x})) + g$。

## 2. 形式化定义（符号系统）

| 符号 | 含义 | 维度/类型 |
|---|---|---|
| $o_t$ | 观测（RGBD + 本体感知 + 任务 one-hot） | $\mathbb R^{d_o}$ |
| $a_t$ | 动作（关节位置/速度/力矩 chunk） | $\mathbb R^{H \times d_a}$ |
| $x_t$ | 扩散潜变量（$t=0$ 对应动作，$t=T$ 为噪声） | $\mathbb R^{d_z}$ |
| $\epsilon_\theta$ | Score network（条件 U-Net / DiT） | $\mathbb R^{d_z} \to \mathbb R^{d_z}$ |
| $\mathcal M$ | 经验库：$(o_i, a_i, y_i, \psi_i)$ | $N \times (d_o + H d_a + 1 + d_\psi)$ |
| $\phi$ | 观测编码器（共享 trunk） | $\mathbb R^{d_o} \to \mathbb R^{d_\phi}$ |
| $\psi_i$ | 任务元数据/场景标签（用于分层检索） | $\mathbb R^{d_\psi}$ |
| $h(x)$ | CBF 障碍函数（距离场/关节限位） | $\mathbb R$ |
| $\hat x, \dot{\hat x}$ | EKF 滤波末端位置/速度 | $\mathbb R^6$ |
| $\tau_{\text{ext}}$ | 外扰力矩估计（动量观测器） | $\mathbb R^n$ |

**扩散过程（VP-SDE 离散化）**：
$$
x_t = \sqrt{\bar\alpha_t} x_0 + \sqrt{1-\bar\alpha_t}\epsilon,\quad \epsilon\sim\mathcal N(0,I)
$$
反向采样（DDPM/DPM-Solver++ 少步）：
$$
x_{t-1} = \frac{1}{\sqrt{\alpha_t}}\Big(x_t - \frac{1-\alpha_t}{\sqrt{1-\bar\alpha_t}}\epsilon_\theta(x_t, t, o, \mathcal M)\Big) + \sigma_t z
$$

**记忆增强条件**：
$$
\epsilon_\theta(x_t, t, o, \mathcal M) = \epsilon_\theta\big(x_t, t, [\phi(o); \text{MemEnc}(\mathcal N_k(o))]\big)
$$
其中 $\text{MemEnc}$ 为检索到的 $k$ 个邻居动作经编码器聚合（注意力池化）。

## 3. 组件设计

| 组件 | 一句话设计 | 关键创新点 |
|---|---|---|
| **P-01 MemDiff-Policy** 记忆增强扩散策略 | 条件 U-Net/DiT + 记忆交叉注意力；训练目标：去噪 MSE + 记忆一致性正则 $\|\epsilon_\theta - \epsilon_{\text{mem}}\|^2$ | 记忆作为软条件注入 score network；支持 3-5 步 DPM-Solver++ 采样 |
| **P-02 Episodic Memory Bank** 经验库 | FAISS 索引 $\phi(o)$；存储 (obs, action chunk, outcome, scene-key)；支持场景分层检索 + 避障相似性检索 | 分层索引：场景键粗筛 → 避障标签细筛 → 关节配置相似 Top-k |
| **P-03 Warm-Start Sampler** 暖启动采样器 | 检索均值动作编码加噪至 $x_T$；自适应步数：不确定度高（检索方差大）用 5 步，低用 3 步 | 理论保证：若 $\|x_T - x_0^*\| \le \delta$，则 $K$ 步采样误差 $O(\delta + K^{-2})$（DPM-Solver 收敛率） |
| **P-04 Reactive Avoidance Layer** 动态避障反应层 | 1kHz 关节环：EKF 状态估计 + CBF-QP（距离场梯度 + 关节限位 + 力矩约束）；输入：策略环的名义轨迹 + 避障元动作 | 解耦：策略只管「去哪」，避障层只管「怎么安全地去」；CBF 约束可微，支持梯度回传微调策略 |
| **P-05 State Estimator (EKF + DOB)** 共享状态估计器 | 末端 EKF（滤波 $\hat x, \dot{\hat x}$）+ 广义动量观测器（估计 $\hat\tau_{\text{ext}}$）；双环共享 | 消除编码器噪声抖动；外扰估计回馈 CBF 裕度 $\epsilon_{\text{eff}}$ 与阻抗刚度 |

## 4. 训练与推理流程（伪代码草图）

### 离线训练
```python
# T1: 观测编码器 + 扩散策略联合训练
for batch in dataloader:
    o, a, psi = batch
    z = encoder(a)                    # 动作编码为潜变量
    t = randint(1, T)
    x_t = sqrt(abar[t])*z + sqrt(1-abar[t])*eps
    # 记忆检索（训练时用 ground-truth 邻居模拟）
    mem = retrieve_kNN(phi(o), k=8, scene_key=psi)
    mem_feat = mem_encoder(mem.actions)   # 交叉注意力聚合
    eps_pred = score_net(x_t, t, cat([phi(o), mem_feat]))
    loss = mse(eps_pred, eps) + lambda_mem * mse(eps_pred, mem_eps)
    loss.backward()

# T2: 经验库构建（离线）
for ep in expert_demos:
    o_seq, a_seq, y = ep
    for t in range(len(o_seq)):
        phi_t = phi(o_seq[t])
        mem_bank.add(phi_t, a_seq[t:t+H], y, scene_label(psi))
mem_bank.build_faiss_index()
```

### 在线推理（双环）
```python
# === 策略环 10Hz ===
def policy_tick(o_batch):
    for o, k in o_batch:
        # 1. 记忆检索（场景键 + 避障标签 + 关节相似）
        mem = mem_bank.search(phi(o), k=8, scene=scene_head(o), avoid_tag=anomaly_flag)
        mem_feat = mem_encoder(mem.actions)          # [k, d_mem] -> [d_mem]
        
        # 2. 暖启动扩散采样（3-5 步 DPM-Solver++）
        x_T = warm_start(mem.actions, noise_level=0.1)  # 编码均值 + 小噪声
        a_nom = diffuse_sample(x_T, o, mem_feat, steps=adaptive_steps(mem))
        
        # 3. 避障元动作：期望末端速度、阻抗、CBF 约束集
        v_des, Kp, Kd, H_cbf = avoidance_meta_head(a_nom, o)
        
        # 4. 早退/Chunk 发射
        emit_chunk(a_nom[:H_emit], v_des, Kp, Kd, H_cbf)
        
        # 5. 异常检测 -> 触发检索微调
        if anomaly_score(o, a_nom) > tau_a:
            mem_bank.update_priority(o, a_nom)   # 在线写入经验库（合法性：纯统计记账）

# === 关节环 1kHz (C++/Eigen, SCHED_FIFO) ===
def joint_loop():
    while running:
        a_nom, v_des, Kp, Kd, H_cbf = shared_buf.read()
        q, qd = robot.get_state()
        
        # 1. EKF + DOB 状态估计
        x_hat, xd_hat = ekf_step(q, qd, a_nom[0])
        tau_ext = dob_step(q, qd, tau_cmd_prev)
        
        # 2. CBF-QP: min ||tau - tau_nom||^2 s.t. dh/dt + alpha*h >= 0
        tau_nom = J.T @ (Kp @ (x_des - x_hat) + Kd @ (-xd_hat)) + g(q)
        h_val, grad_h = cbf_distance_field(x_hat, H_cbf)
        eps_eff = eps * (1 + c_d * norm(tau_ext))
        if h_val < eps_eff:
            tau_cmd = solve_qp(tau_nom, grad_h, h_val, eps_eff, tau_limits)
        else:
            tau_cmd = tau_nom
        
        # 3. 碰撞检测 -> 紧急停止/回退
        if norm(tau_ext) > tau_thresh: trigger_emergency()
        
        robot.send_torque(tau_cmd)
        sleep_1ms()
```

## 5. 复杂度分析（预估）

| 项 | 量级 | 说明 |
|---|---|---|
| 参数量 | Score Net ≈ 40M (DiT-B) + Encoder 10M + Memory Enc 5M ≈ **55M** | 单模型服务 32 任务；经验库索引 < 500MB (FAISS IVF-PQ) |
| 训练 FLOPs/epoch | ~2× 标准 BC（记忆交叉注意力 + 双前向） | 可冻结编码器仅训练 Score Net；混合精度 2-3 天/8×A100 |
| 离线索引构建 | N=500k 片段，IVF-PQ 建索引 ~30 min | 增量更新支持在线写入 |
| 推理-策略环（正常） | 记忆检索 0.5ms + 3-5 步扩散 8-12ms + 头 1ms ≈ **10-14ms** | p99 < 30ms（留 70ms 余量）；自适应步数控制尾延迟 |
| 推理-策略环（异常触发） | + 检索微调 2ms + 重采样 5ms ≈ +7ms | 触发率 < 5% |
| 关节环（1kHz） | EKF 0.02ms + DOB 0.01ms + CBF-QP 0.15ms ≈ **0.18ms** | 余量 0.82ms；qpOASES/OSQP 热启动 |
| 显存 | 模型 1.2GB + 经验库索引 0.5GB + KV 缓存 ≈ **2 GB** | 单张 24GB GPU 足够 |

## 6. 正确性论证（核心命题）

- **命题 1（记忆暖启动收敛加速）**：若检索均值动作 $\bar a_{\text{mem}}$ 满足 $\|\text{Enc}(\bar a_{\text{mem}}) - x_0^*\|_2 \le \delta$，则 DPM-Solver++ $K$ 步采样误差 $\|x_0^{(K)} - x_0^*\|_2 \le C_1 \delta + C_2 K^{-2}$（Lu et al. 2022 收敛率 + 三角不等式）。实测门：E1 检索 Top-1 成功率 ≥ 70% 时 3 步采样 SR 达 5 步基线 95%。
- **命题 2（CBF-QP 安全性）**：若障碍函数 $h(x)$ 为一阶可微、CBF 条件 $\dot h + \alpha h \ge 0$ 可行，则 QP 解保证前向不变集 $\mathcal C = \{x: h(x) \ge 0\}$ 不被离开（Ames et al. 2017）。实测门：E4 动态障碍物碰撞率 = 0%（仿真 10k 回合）。
- **命题 3（双环解耦稳定性）**：策略环输出名义轨迹为有界信号，关节环为输入严格被动（阻抗控制 + CBF 修正为能量有界）。小增益定理：若策略环增益 $L_\pi$ 与关节环 $L_{\text{joint}}$ 满足 $L_\pi L_{\text{joint}} < 1$，则闭环稳定。实测门：E5 注入 ±20% 模型误差，末端偏差 < 3mm。
- **命题 4（记忆检索长尾增益）**：长尾任务 $k$ 的动作分布 $p_k(a\mid o)$ 由场景先验 $p_s(a\mid o)$ 与少量演示 $D_k$ 贝叶斯融合；记忆检索实现近似后验采样，MSE 较纯 BC 降低 $O(1/\sqrt{|D_k| + |D_s|})$。实测门：E3 长尾 9 任务 SR +≥15pp vs 无记忆基线。
- **命题 5（评测合法性）**：在线仅做统计记账（经验库写入、检索优先级更新）、无梯度更新；参数集 hash 不变；确定性采样模式（固定随机种子 + DPM-Solver++ 确定性版本）保证可复现。实测门：E6 审计通过。

## 7. 实验设计（E0–E6，判定门）

| 编号 | 实验 | 目标 | 判定门 |
|---|---|---|---|
| E0 | 消融：记忆/暖启动/避障层 | 单独贡献度量 | 各组件单独开启均有正增益 |
| E1 | 扩散步数 vs SR/延迟 | 3/5/10/20 步权衡 | 3 步 + 暖启动 ≥ 10 步基线 SR；p99 < 30ms |
| E2 | 记忆库规模/检索 k 值 | 检索质量-延迟曲线 | k=8, 库 100k 时 SR 饱和；检索 < 1ms |
| E3 | 长尾任务（<50 演示） | 记忆增强收益 | 9 长尾任务平均 SR +≥15pp vs 纯扩散 |
| E4 | 动态避障基准 | 移动障碍物/人闯入 | 碰撞率 0%；避障成功率 ≥ 95% |
| E5 | 模型误差鲁棒性 | ±20% 质量/惯量扰动 | 末端偏差 < 3mm；无震荡 |
| E6 | 合法性/确定性审计 | 参数 hash、零梯度、复现 | 审计通过；两次运行分数差 ≤ 0.5% |

## 8. 风险表

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-01 | 记忆检索命中率低（分布偏移/场景新颖）→ 暖启动退化为随机噪声 | 场景分层索引 + 避障标签双键；阈值回退：检索相似度 < θ 时禁用暖启动 | 纯扩散采样（10 步 DPM-Solver++） |
| R-02 | 扩散采样 3-5 步模式崩塌（多模态坍缩为均值） | 训练加入模式覆盖正则 $\mathcal L_{\text{mode}} = -\log \sum_m \exp(-\|a - a_m\|^2/\sigma^2)$；Classifier-free guidance $w=1.5$ | 确定性策略头（单模态）作为回退 |
| R-03 | CBF-QP 在高频下求解超时/不可行 | OSQP 热启动 + 约束松弛变量；预计算距离场梯度查找表 | 简化 CBF：仅关节限位 + 球形障碍包络（解析解） |
| R-04 | 经验库在线写入导致分布污染（自生成数据偏差） | 仅写入「专家演示/高置信回合」（$q_{\text{succ}} > 0.9$）；重要性权重衰减 | 离线库只读，在线仅调优先级 |
| R-05 | 双环耦合振荡（策略环名义轨迹与避障层修正相互打架） | 策略环输出「软约束」（期望阻抗/速度）而非硬轨迹；关节环只做局部修正 | 关键任务退回纯笛卡尔阻抗 + CBF（无扩散策略） |
| R-06 | 显存/延迟超预算（DiT + 记忆交叉注意力 + FAISS） | 模型蒸馏至 DiT-Small (22M) + 量化 INT8；FAISS GPU 索引 | 纯 MLP Score Net + CPU 检索（延迟 +5ms） |

## 9. 本轮最大风险

**一句话**：记忆检索能否在测试分布偏移下提供足够高质量的暖启动，使 3-5 步扩散采样真正收敛到高奖励模式——若检索命中率跌破 50%，暖启动反而引入偏置，导致少步采样「在错误的盆地里快速收敛」，性能不升反降，且无在线纠错机制（不像第 4 轮的 E-Front 后验锦标赛）。

---

# UB-V2-RL1 产物：SC2M-1（MemDiff-Reactive / UniBot-V0）完整算法设计

## 1. 算法名称
**MemDiff-Reactive**：**Mem**ory-augmented **Diff**usion Policy with **Reactive** Avoidance Layer；发布名 **UniBot-V0**（统一单模型系统第 0 版，确立基线架构）。
= **P-01 MemDiff-Policy**（记忆增强扩散策略）× **P-02 Episodic Memory Bank**（分层经验库）× **P-03 Warm-Start Sampler**（自适应少步采样）× **P-04 Reactive Avoidance Layer**（1kHz CBF-QP 避障反应层）× **P-05 Shared State Estimator**（EKF + DOB 双环共享）。

## 2. 核心思想（五句）
1. **扩散策略建模多模态**：条件 Score Network 学习 $p(a_{0:H}\mid o, \mathcal M)$，天然捕捉绕障左/右、力控软/硬等多模态，避免确定性策略的模式平均。
2. **记忆检索暖启动加速采样**：经验库 FAISS 检索相似情境专家动作，编码加噪至 $x_T$ 作为扩散初始值，将 DPM-Solver++ 采样步数从 20 步压至 3-5 步，推理延迟 < 15ms。
3. **动态避障下沉到 1kHz 关节环**：策略环仅输出名义轨迹 + 避障元动作（期望速度/阻抗/CBF 约束），关节环用 EKF 滤波状态解 CBF-QP，硬实时保证零碰撞。
4. **共享状态估计器消除噪声/扰动盲区**：EKF 滤波末端位姿 + 广义动量观测器估计外扰，双环共享，消除编码器抖动，CBF 裕度自适应。
5. **合法性由设计保证**：在线仅统计记账（经验库写入优先级、检索键更新），无梯度更新；参数集 hash 恒定；确定性采样模式支持评测复现。

## 3. 形式化定义

### 定义 1（观测/动作/潜变量空间）
- 观测 $o = (I_{\text{rgb}}, I_{\text{depth}}, q, \dot q, \tau, k_{\text{task}}) \in \mathcal O$，$d_o \approx 2000$（含视觉 token）。
- 动作 chunk $a = (a_t, \dots, a_{t+H-1}) \in \mathbb R^{H \times d_a}$，$H=16$，$d_a=9$（关节位置/速度/力矩模式可切换）。
- 扩散潜变量 $z = \text{Enc}(a) \in \mathbb R^{d_z}$，$d_z = 256$（VAE 编码器/确定性编码器均可）。

### 定义 2（条件扩散模型：MemDiff-Policy）
**前向过程**（VP-SDE 离散化，$T=100$）：
$$
x_t = \sqrt{\bar\alpha_t} z + \sqrt{1-\bar\alpha_t}\epsilon,\quad \epsilon\sim\mathcal N(0,I),\quad \bar\alpha_t = \prod_{s=1}^t (1-\beta_s)
$$
**反向 Score Network** $\epsilon_\theta(x_t, t, c)$，条件 $c = [\phi(o); \text{MemEnc}(\mathcal N_k(o))] \in \mathbb R^{d_\phi + d_{\text{mem}}}$：
- $\phi$：共享观测编码器（ResNet-18 + Transformer pooling），输出 $d_\phi=512$。
- $\text{MemEnc}$：检索到的 $k$ 个邻居动作潜变量 $\{z_i\}_{i=1}^k$ 经多头交叉注意力聚合：
  $$
  \text{MemEnc} = \text{MHAttn}(Q=\phi(o), K=V=\{z_i\}) \in \mathbb R^{d_{\text{mem}}},\quad d_{\text{mem}}=256
  $$
- Score Net：DiT-Base (12 层, 12 头, hidden=768) + AdaLN-Zero 调制，输入 $x_t \in \mathbb R^{d_z}$ 经投影拼接 $c$。

**训练目标**：
$$
\mathcal L = \mathbb E_{t,z,\epsilon}[\|\epsilon - \epsilon_\theta(x_t, t, c)\|^2] + \lambda_{\text{mem}}\mathbb E[\|\epsilon_\theta - \epsilon_{\text{mem}}\|^2] + \lambda_{\text{mode}}\mathcal L_{\text{mode}}
$$
其中 $\epsilon_{\text{mem}} = (x_t - \sqrt{\bar\alpha_t}\bar z_{\text{mem}})/\sqrt{1-\bar\alpha_t}$ 为检索均值诱导的目标噪声，$\mathcal L_{\text{mode}}$ 为模式覆盖正则（见风险 R-02）。

### 定义 3（经验库：Episodic Memory Bank）
**条目结构**：$e = (\phi_o, z_a, y, \psi_s, \mathbb 1_{\text{avoid}}, q_{\text{joint}})$
- $\phi_o = \phi(o)$ 观测嵌入（512-d，L2 归一化）
- $z_a = \text{Enc}(a)$ 动作潜变量
- $y \in \{0,1\}$ 回合成败
- $\psi_s \in \{1..S\}$ 场景键（GMM 聚类 6 族，同第 4 轮 Scene-Ont）
- $\mathbb 1_{\text{avoid}}$ 是否含避障片段
- $q_{\text{joint}}$ 关节配置指纹（用于相似性细筛）

**索引结构**：两级 FAISS
1. 粗索引：IVF-PQ (nlist=4096, M=64) 按 $\phi_o$ 聚类
2. 细筛：场景键过滤 → 避障标签过滤 → 关节指纹余弦相似 Top-k

**在线更新**（合法性：纯统计记账）：
- 回合末若 $q_{\text{succ}} > 0.9$：插入条目，优先级 $p = q_{\text{succ}}$
- 定期重建索引（每 1000 条增量或每 50 回合）

### 定义 4（暖启动采样器：Warm-Start Sampler）
**检索均值潜变量**：$\bar z_{\text{mem}} = \frac{1}{k}\sum_{i=1}^k z_i$
**初始噪声构造**（噪声水平 $\eta \in [0.05, 0.2]$ 自适应）：
$$
x_T = \sqrt{\bar\alpha_T}\bar z_{\text{mem}} + \sqrt{1-\bar\alpha_T}\cdot\eta\cdot\epsilon,\quad \epsilon\sim\mathcal N(0,I)
$$
自适应 $\eta$：检索方差 $\text{Var}(\{z_i\})$ 大 → $\eta$ 大（探索）；方差小 → $\eta$ 小（利用）。
**少步采样**：DPM-Solver++ (2nd order, $K \in \{3,4,5\}$)：
```
x_T -> (t_T, t_{T-1}, ..., t_1)  # 时间步不均匀采样
for i in 1..K:
    x_{t_{i-1}} = DPM_Solver_step(x_{t_i}, t_i, t_{i-1}, epsilon_theta)
return Dec(x_0)
```
确定性模式：固定随机种子 + DPM-Solver++ 确定性系数表。

### 定义 5（动态避障反应层：Reactive Avoidance Layer）
**策略环输出（10Hz）**：
$$
\pi_\theta(o) = \big(a_{\text{nom}}[:H],\ v_{\text{des}},\ K_p,\ K_d,\ \mathcal H_{\text{CBF}}\big)
$$
- $a_{\text{nom}}$：名义动作 chunk（关节位置模式）
- $v_{\text{des}} \in \mathbb R^6$：期望末端速度（避障方向分量）
- $K_p, K_d \in \mathbb R^{6\times 6}$：任务空间阻抗增益（对角）
- $\mathcal H_{\text{CBF}} = \{h_j(x)\}_{j=1}^{N_{\text{obs}}}$：障碍函数集合（距离场 + 关节限位）

**关节环（1kHz，C++/Eigen, SCHED_FIFO）**：
1. **状态估计**：
   - EKF：状态 $z = (x, \dot x) \in \mathbb R^{12}$，观测 $x_{\text{meas}} = \text{FK}(q)$，$R = J\Sigma_q J^\top$（$\sigma_q=0.05^\circ$）
   - DOB（广义动量观测器）：$r = M(q)\dot q - \int_0^t (\tau_{\text{cmd}} + C^\top\dot q - g)ds$，$\hat\tau_{\text{ext}} = r - \bar r$（基线校准）
2. **名义力矩**：$\tau_{\text{nom}} = J^\top(K_p(x_{\text{des}} - \hat x) + K_d(-\dot{\hat x})) + g(q)$，$x_{\text{des}}$ 由 $a_{\text{nom}}$ 积分得出
3. **CBF-QP**（qpOASES 热启动）：
   $$
   \begin{aligned}
   \min_{\tau, \delta} &\quad \|\tau - \tau_{\text{nom}}\|^2_{W} + \lambda_\delta \delta^2 \\
   \text{s.t.} &\quad \nabla h_j(\hat x)^\top J(q) M(q)^{-1} (\tau - \tau_{\text{passive}}) + \alpha h_j(\hat x) \ge -\delta,\ \forall j \\
   &\quad \tau_{\min} \le \tau \le \tau_{\max},\ \delta \ge 0
   \end{aligned}
   $$
   其中 $\tau_{\text{passive}} = C^\top\dot q - g$，松弛变量 $\delta$ 保证可行性。
4. **扰动感知裕度**：$\epsilon_{\text{eff}} = \epsilon(1 + c_d \|\hat\tau_{\text{ext}}\|)$，障碍函数触发阈值自适应放大。

### 定义 6（共享状态估计器：Shared State Estimator）
- EKF 与 DOB 在关节环运行（1kHz），输出 $\hat x, \dot{\hat x}, \hat\tau_{\text{ext}}, P$ 写入共享内存（双缓冲无锁）
- 策略环读取最新 $\hat x, \dot{\hat x}$ 作为观测补充（视觉+本体+滤波状态三元组）
- 扰动估计 $\hat\tau_{\text{ext}}$ 回馈：策略环避障头调整 $v_{\text{des}}, K_p$；关节环调整 $\epsilon_{\text{eff}}$

## 4. 算法步骤

### 离线训练阶段
```python
# Stage 1: 观测编码器预训练（自监督/对比学习，可选）
# Stage 2: 扩散策略 + 记忆编码器联合训练
for epoch in range(epochs):
    for o, a, psi, avoid_tag in dataloader:
        z = action_encoder(a)                    # [B, d_z]
        t = torch.randint(1, T, (B,))
        x_t = sqrt(abar[t])*z + sqrt(1-abar[t])*torch.randn_like(z)
        
        # 模拟检索：训练时用同场景/同避障标签的专家动作作为伪检索结果
        mem_z = retrieve_pseudo(o, psi, avoid_tag, k=8)  # [B, k, d_z]
        mem_feat = mem_encoder(phi(o), mem_z)            # 交叉注意力 -> [B, d_mem]
        
        eps_pred = score_net(x_t, t, torch.cat([phi(o), mem_feat], dim=-1))
        loss_diff = mse(eps_pred, eps)
        loss_mem = mse(eps_pred, (x_t - sqrt(abar[t])*mem_z.mean(1))/sqrt(1-abar[t]))
        loss_mode = mode_coverage_loss(eps_pred, mem_z)   # 鼓励覆盖多模态
        loss = loss_diff + 0.5*loss_mem + 0.1*loss_mode
        loss.backward()
        optimizer.step()

# Stage 3: 经验库离线构建
for ep in expert_demos:
    for t in range(len(ep)):
        mem_bank.add(phi(ep.o[t]), action_encoder(ep.a[t:t+H]), 
                     ep.y, scene_label(ep.psi), ep.avoid_tag[t], ep.q[t])
mem_bank.build_index()

# Stage 4: 端到端微调（可选：冻结编码器，仅训练 Score Net + MemEnc）
```

### 在线推理阶段（双环并行）

```python
# === 策略推理线程 (10Hz, Python + CUDA Graph) ===
def policy_loop():
    while running:
        batch = obs_queue.get_batch(N=16)   # 并发 16 回合
        results = []
        for o, k in batch:
            # 1. 场景后验（轻量头，<0.5ms）
            s_hat = scenario_head(phi(o))
            
            # 2. 经验库检索（FAISS GPU, <1ms）
            mem = mem_bank.search(phi(o), k=8, scene=s_hat, 
                                  avoid=anomaly_detector(o), joint_sim=True)
            if mem.similarity.mean() < 0.3:  # 命中率阈值
                mem = None  # 退回纯噪声启动
            
            # 3. 暖启动扩散采样（3-5 步, 8-12ms）
            if mem:
                z_mem = mem.actions.mean(0)
                eta = adaptive_eta(mem.actions.var(0))
                x_T = sqrt(abar[T])*z_mem + sqrt(1-abar[T])*eta*randn()
                steps = 3 if mem.actions.var(0).mean() < 0.1 else 5
            else:
                x_T = randn_like(z_mem) * sqrt(1-abar[T])  # 纯噪声
                steps = 10
            
            a_nom = dpm_solver_pp_sample(x_T, phi(o), mem_feat=mem, steps=steps)
            
            # 4. 避障元动作头（<1ms）
            v_des, Kp, Kd, H_cbf = avoidance_meta_head(a_nom, phi(o), mem)
            
            # 5. Chunk 发射 + 共享缓冲写入
            shared_buf.write(a_nom, v_des, Kp, Kd, H_cbf, k, s_hat)
            emit_chunk(a_nom[:4])  # H_emit=4
            
            # 6. 异常检测 -> 经验库优先级更新
            if anomaly_score(o, a_nom) > tau_a:
                mem_bank.update_priority(phi(o), a_nom, boost=1.5)
        
        latency_ema.update(time() - tick_start)

# === 关节控制线程 (1kHz, C++/Eigen, SCHED_FIFO) ===
def joint_loop():
    while running:
        a_nom, v_des, Kp, Kd, H_cbf, k, s_hat = shared_buf.read_latest()
        q, qd = robot.get_joint_state()
        
        # 1. EKF 预测/更新
        x_hat, xd_hat, P = ekf_step(q, qd, a_nom[0])
        
        # 2. DOB 外扰估计
        tau_ext = dob_step(M(q), C(q,qd), g(q), tau_cmd_prev, qd)
        d_hat = clip(norm(tau_ext) / tau_max, 0, 1)
        
        # 3. 名义力矩（任务空间阻抗）
        x_des = integrate(a_nom[0])  # 积分名义关节位置得末端期望
        tau_nom = J(q).T @ (Kp @ (x_des - x_hat) + Kd @ (-xd_hat)) + g(q)
        
        # 4. CBF-QP 求解（热启动, <0.15ms）
        eps_eff = eps * (1 + 0.5 * d_hat)
        tau_cmd = solve_cbf_qp(tau_nom, x_hat, H_cbf, eps_eff, tau_limits)
        
        # 5. 碰撞检测 -> 紧急态
        if norm(tau_ext) > tau_thresh: 
            shared_buf.set_emergency(k)
        
        robot.send_torque(tau_cmd)
        precise_sleep(1ms)
```

## 5. 复杂度分析

| 维度 | 量级 | 备注 |
|---|---|---|
| **参数总量** | ≈ 55M (DiT-B 40M + Enc 10M + MemEnc 5M) | 单模型 32 任务 |
| **训练显存** | ~14 GB (batch=32, AMP) | 单张 A100 40GB 足够 |
| **训练时间** | ~2.5 天 / 8×A100 (200 epochs) | 可冻结编码器加速 |
| **经验库规模** | 500k 条目, FAISS IVF-PQ 索引 ~400 MB | GPU 索引 < 1GB |
| **策略环延迟 (p50/p99)** | 11ms / 28ms (含检索+采样+头) | 10Hz 预算 100ms 充足 |
| **关节环延迟 (p99)** | 0.18ms | 1kHz 预算 1ms 充足 |
| **推理显存** | 模型 1.2GB + KV 缓存 0.3GB + FAISS 0.5GB ≈ 2 GB | 单张 24GB GPU 绰绰有余 |
| **在线存储增量** | 经验库每回合 ≤ 1 条目 (高置信回合) | 纯统计记账，合法 |

## 6. 正确性论证（命题 + 论证要点 + 实测门）

| 命题 | 核心论证 | 实测门 |
|---|---|---|
| **P1 暖启动加速收敛** | 检索误差 $\delta$ 有界 → DPM-Solver++ $K$ 步误差 $O(\delta + K^{-2})$；$\delta$ 由检索质量保证 | E1: 3 步+暖启动 SR ≥ 10 步基线 95% |
| **P2 CBF-QP 前向不变性** | $h$ 一阶可微、CBF 条件可行 → QP 解保证 $\mathcal C$ 不变集（Ames 2017） | E4: 动态障碍 10k 回合碰撞率 0% |
| **P3 双环解耦稳定** | 策略环有界输出 + 关节环输入严格被动 → 小增益定理闭环稳定 | E5: ±20% 模型误差下末端偏差 < 3mm |
| **P4 记忆长尾增益** | 场景先验 + 少量演示贝叶斯融合 ≈ 记忆检索近似后验；MSE 降低 $O(1/\sqrt{N_k+N_s})$ | E3: 9 长尾任务 SR +≥15pp |
| **P5 合法性** | 在线仅统计记账/检索/优先级更新；参数 hash 不变；确定性采样模式 | E6: 审计通过，两次运行差 ≤ 0.5% |

## 7. 实验设计（E0–E6）

| 编号 | 实验 | 核心指标 | 判定门 |
|---|---|---|---|
| E0 | 完整消融 | SR/Lat/Eng/Viol | 各组件单独开启均有正增益 |
| E1 | 扩散步数扫描 (1/3/5/10/20) | SR vs p99 Latency | 3 步+暖启动 ≥ 10 步基线；p99 < 30ms |
| E2 | 记忆库规模 (1k/10k/100k/500k) + k (4/8/16) | SR vs 检索延迟 | k=8, 100k 饱和；检索 < 1ms |
| E3 | 长尾任务专项 (9 任务, <50 demo) | SR vs 无记忆基线 | 平均 +≥15pp |
| E4 | 动态避障基准 (移动障碍/人闯入/传送带漂移) | 碰撞率 / 避障成功率 / 完成率 | 碰撞率 0%；避障成功 ≥ 95% |
| E5 | 鲁棒性扫描 (质量/惯量/摩擦 ±20%, 编码器噪声 ×2) | 末端偏差 / 震荡频谱 | 偏差 < 3mm；速度谱峰值 < 基线 50% |
| E6 | 合法性/确定性审计 | 参数 hash / 零梯度 / 复现差异 | 审计通过；两次运行分数差 ≤ 0.5% |

## 8. 风险表与回退

| 编号 | 风险 | 触发条件 | 缓解措施 | 回退方案 |
|---|---|---|---|---|
| R-01 | 检索命中率低 → 暖启动失效 | 测试任务场景分布偏移，Top-8 相似度均 < 0.3 | 场景分层索引 + 避障标签双键；相似度阈值回退 | 纯扩散 10 步采样（延迟 +40ms，SR 保底） |
| R-02 | 少步采样模式崩塌 | 多模态任务（如双臂协作）3 步收敛到均值 | 训练加模式覆盖正则 + CFG $w=1.5$；自适应增步 | 确定性策略头（单模态 BC）回退 |
| R-03 | CBF-QP 超时/不可行 | 稠密障碍环境 + 高频扰动，QP 迭代 > 50 | OSQP 热启动 + 松弛变量；预计算距离场查找表 | 解析解 CBF：仅关节限位 + 球形包络 |
| R-04 | 经验库在线污染 | 自生成低质量回合写入导致检索分布偏移 | 仅高置信回合 ($q_{succ}>0.9$) 写入；重要性权重指数衰减 | 离线库只读，在线仅调优先级 |
| R-05 | 双环振荡 | 策略名义轨迹与避障修正方向反相，高频打架 | 策略输出软约束 (阻抗/速度) 而非硬轨迹；关节环仅局部修正 | 纯笛卡尔阻抗 + CBF（关闭扩散策略） |
| R-06 | 资源超预算 | DiT-B + 交叉注意力 + FAISS GPU 显存 > 20GB | 蒸馏至 DiT-Small (22M) + INT8 量化；FAISS CPU 索引 | MLP Score Net + CPU 检索（延迟 +5ms） |

## 9. 本轮最大风险

**一句话**：记忆检索能否在测试分布偏移下提供足够高质量的暖启动，使 3-5 步扩散采样真正收敛到高奖励模式——若检索命中率跌破 50%，暖启动反而引入偏置，导致少步采样「在错误的盆地里快速收敛」，性能不升反降，且无在线纠错机制（不像第 4 轮的 E-Front 后验锦标赛）。


<!-- ARTIFACT:START -->
# 产物：NORM-VLA —— 规范感知、示范派生、验证器引导的 UniBot-V1 策略

## 0. 设计摘要

NORM-VLA 是一个**单策略类、基座无关**的桌面操作策略系统：以预训练 VLA（首选 UnifoLM-VLA-0，回退 pi0.5/GR00T N1.5）为动作底座；离线把 32 个任务的官方评分步骤编译成结构化脚本；从 32k 成功示范中自监督出步骤级进度模型；在线用“进度 + 规范 + 成功概率”验证器在少量候选动作块中选最优；当人类移动物体或撤销已完成步骤时，由人机状态机让行、重定位、重提示对应子目标。全程只输出 EE/关节目标位置块，不做力矩控制、不做在线梯度更新，完全兼容现有远程评测接口。

**一句话**：让策略从“模仿整段轨迹”升级为“按官方评分步骤执行、验证、收尾和恢复”。

## 1. 合规与接口约束（先写死）

| 约束 | 设计要求 |
|---|---|
| 一个 policy 类 + `metadata` / `get_action(obs)` / `reset()` | 所有模型、脚本、状态机封装在一个类内；每个端口独立 `reset()` |
| `control_space` 只能是 `joint` 或 `ee` | 首选 `ee`（目标位姿 xyz+rpy），便于动作重定向与平滑；若基座仅支持 joint，则用 IK 转换 |
| 动作是目标位置序列，`action_chunk_size>=1` | 输出 \(H\) 步目标序列；默认 \(H=16\)（约 0.53s@30Hz），按本地 `run_client.py` 实测评测步频后校准 |
| 观测 4 相机 + 双臂关节 + EE 位姿 + 夹爪 + 下半身 + 语言 | 图像默认 resize 到 224×224 或 320×240；状态用当前帧 + 2 帧历史；语言只取 `[0]` |
| 无扭矩、无 1kHz、无回合内成功反馈 | 不做 CBF/动量观测器/在线后验；只做视觉/本体闭环、动作块选择、状态机、离线统计 |
| 评测端记录延迟与动作统计 | 延迟稳定、动作平滑、无异常值；超时返回安全保持块，不返回零动作 |
| N 个连续端口（8765 起） | 共享推理后端 + 每端口独立历史/进度/状态机；或每端口独立进程；压测并发 |
| “单模型”合规 | 优先把进度/验证头并入同一 VLA 主干（多头单模型）；若允许同容器辅助模块，再用独立小模型；提交说明中明确 |

## 2. 系统架构

```
                        ┌────────────────────────────────────────────┐
                        │  离线：32 个任务 info.json + 32k 示范       │
                        │  NormScript 编译器 / DemoForge 数据引擎     │
                        └────────────────────────────────────────────┘
                                          │
        ┌─────────────────────────────────┼─────────────────────────────────┐
        ▼                                 ▼                                 ▼
┌──────────────────┐            ┌──────────────────┐              ┌──────────────────┐
│ NormScript 脚本   │            │ DemoStep 进度模型 │              │ 基础 VLA（LoRA）  │
│ 子目标/角色/约束  │            │ p_t, s_t, 完成判定│              │ UnifoLM-VLA-0 /  │
│ 恢复策略/人规范   │            │ 30–60M           │              │ pi0.5 / GR00T    │
└────────┬─────────┘            └────────┬─────────┘              └────────┬─────────┘
         │                               │                                 │
         │        ┌──────────────────────┴──────────────────────┐          │
         └───────►│ 在线：角色绑定 + 进度更新 + 人机状态机        │◄─────────┘
                  │ HumanLoop: NORMAL/YIELD/RECOVER/VERIFY_DONE  │
                  └──────────────────────┬──────────────────────┘
                                         │ 当前子目标 + 进度 + 规范
                                         ▼
                              ┌──────────────────────┐
                              │ 基础动作块 a0 (H 步)  │
                              └──────────┬───────────┘
                                         │ 低频扰动生成 K 个候选
                                         ▼
                              ┌──────────────────────┐
                              │ VeriAct 验证器        │
                              │ Δp / 成功 / 规范代价  │
                              │ 只在关键段触发        │
                              └──────────┬───────────┘
                                         │ 选最优 + 平滑 + 限幅
                                         ▼
                              ┌──────────────────────┐
                              │ action chunk → 评测端 │
                              └──────────────────────┘
```

## 3. 形式化定义

### 3.1 任务脚本（NormScript）

对任务 \(k\)，脚本为

\[
S_k=\{(g_i,w_i,r_i,\phi_i,\psi_i)\}_{i=1}^{K_k},
\]

其中 \(g_i\) 是自然语言子目标，\(w_i\) 是官方评分权重（\(\sum_i w_i=100\)），\(r_i\) 是角色集合（如 `cup.handle`、`rack.marked_spot`、`socket.port`），\(\phi_i\) 是完成谓词，\(\psi_i\) 是恢复策略。脚本由预训练 VLM 从 `info.json` + 5 条示范视频离线生成，再人工核验 32 项；在线只做角色绑定与推进，不重新自由规划。

**角色绑定**：\(B_t: r \mapsto (b,m,x,\sigma)\)，其中 \(b\) 是开放词表检测框，\(m\) 是 SAM2 掩码，\(x\) 是位姿/位置估计，\(\sigma\) 是置信度。绑定按“角色名 + 属性（颜色/形状/类型）+ 空间关系（左/右/上/下/旁边）”匹配；人类移动物体后强制重绑定。

**完成谓词**：按任务族实现，例如：

- 抓取类：夹爪闭合 + 目标物体掩码随 EE 移动 + 物体离桌；
- 放置类：物体掩码进入目标区域 + 位姿稳定 + 夹爪释放；
- 多物体类：目标区域内任务物体计数达到 \(n_i\)；
- 关节类：拉链/盖子/锁的关键点或位姿进入“闭合/锁定”状态；
- 液体类：针管活塞位置 + 杯口对准 + 液体区域变化。

这些谓词用于离线给示范打步骤标签，也用于在线与学习到的进度模型互相校验。

### 3.2 进度模型（DemoStep）

输入多视角图像、本体状态、脚本角色嵌入与历史窗口：

\[
(\hat p_t,\hat s_t,\hat h_t)=f_\theta(o_{t-T:t},B_t,S_k),
\]

其中 \(\hat p_t\in[0,1]^{K_k}\) 是各评分点完成概率，\(\hat s_t\) 是任务成功概率，\(\hat h_t\) 是剩余时间/步数估计。结构：

- 4 路图像共享 DINOv2-S/SigLIP-S 视觉编码器（224×224）；
- 本体状态（EE 位姿、夹爪、关节）过 MLP；
- 脚本角色嵌入 + 当前绑定特征做 cross-attention；
- 4 层、256 维、8 头时序 Transformer（窗口 8–16 帧）；
- 输出 \(K_k+2\) 个 logits；30–60M 参数，3–5ms/次。

训练标签：对每条成功示范，用 3.1 的谓词 + 夹爪/物体事件 + VLM 帧级复核，得到每帧的 \(y_{t,i}\in\{0,1\}\)；对不确定帧用软标签（0.5）或丢弃。损失：

\[
\mathcal L_{\text{prog}}=\sum_{t,i}\text{BCE}(\hat p_{t,i},y_{t,i})+\text{BCE}(\hat s_t,\prod_i y_{t,i}),
\]

温度缩放校准，报告 ECE。**在线用途**：判断“还差哪个评分点”；当 \(\hat p_{t,i}\) 长时间低于阈值而其他步骤已完成时，触发重试/重提示；当人类撤销导致 \(\hat p_{t,i}\) 下降超过 0.3 时，标记该步骤回退。

### 3.3 验证器（VeriAct）

给定当前状态特征、脚本/进度嵌入和候选动作块 \(a_{t:t+H}^{(j)}\)，预测

\[
V_\phi(o_t,B_t,S_k,a^{(j)})=(\Delta\hat p^{(j)},\hat s^{(j)},\hat c_{\text{norm}}^{(j)},\hat\sigma^{(j)}).
\]

选择分数：

\[
J(a^{(j)})=\sum_i w_i\Delta\hat p_i^{(j)}+\lambda_s\hat s^{(j)}-\lambda_n\hat c_{\text{norm}}^{(j)}-\lambda_u\hat\sigma^{(j)},
\]

\[
a^\*=\arg\max_{j\in\{1,\dots,K\}}J(a^{(j)}).
\]

默认 \(K=5\)：1 个基础块 + 4 个低频扰动块（DCT 低频噪声，平移 0.5–2cm、旋转 1–3°，夹爪时序 ±1 步）。**不重新跑 5 次 7B**；候选来自同一基础前向的扰动，验证器只做小模型打分。

训练用 pairwise ranking，避免需要反事实真值：

\[
\mathcal L_{\text{rank}}=\max(0,m+J(a^-)-J(a^+)),
\]

正样本来自示范动作块，负样本来自时序错位（把 \(t'\) 的动作块配到 \(t\)）、跨任务动作块、低频扰动块、最后一步近失配扰动。只用相对排序，不把验证器当绝对成功概率用。

**关键触发**（控制延迟与 reward hacking）：只在以下情况调用验证器：

- 最后一个未完成评分点，或 \(\hat p_{t,i}\in[0.2,0.8]\) 的边界；
- 接触/插入/旋转阶段（脚本标记）；
- 人类在 workspace 内，或刚发生干扰；
- 基础动作块与扰动块的验证器分数分歧超过阈值。

目标：验证器调用率 ≤30% 的决策步。

### 3.4 规范代价（社会规范）

\[
c_{\text{norm}}=\alpha\,\mathbb 1[\text{轨迹进入人类禁区}]
+\beta\,\mathbb 1[\text{顺序/位置违规}]
+\gamma\,\mathbb 1[\text{放置不稳}]
+\delta\,\mathbb 1[\text{碰撞风险}].
\]

- **人类禁区**：开放词表检测“人手/人臂”框，按工作区边距扩张；EE 目标轨迹投影进入则罚；人类靠近时速度上限 0.1m/s。
- **顺序/位置违规**：脚本给出目标区域与顺序（红右/绿中/黄左、从右到左、全部归位、合盖/上锁）；候选终点若违反则罚。
- **放置不稳**：预测物体终点位姿的支撑/倾斜/悬空；薄件、杯子、液体单独加权。
- **碰撞风险**：候选轨迹与场景障碍/其他物体包围盒的最近距离；用简单几何，不引入重仿真。

规范代价只用于**候选排序**和**让行**，不作为绝对安全认证；最终动作仍做限幅、平滑、可达性检查。

### 3.5 人机状态机（HumanLoop）

状态：`NORMAL`、`HUMAN_NEAR`、`YIELD`、`RECOVER`、`VERIFY_DONE`。

| 转移 | 条件 | 动作 |
|---|---|---|
| NORMAL → HUMAN_NEAR | 人手检测框进入工作区，或距离 < \(d_{\text{safe}}\) | 降速；准备让行 |
| HUMAN_NEAR → YIELD | 人手持续靠近/进入抓取路径 | 保持/收回到安全位；抓着物体则保持夹持并退到安全位；等待 |
| HUMAN_NEAR → RECOVER | 人手离开 0.5s | 重绑定角色，重估进度 |
| NORMAL/HUMAN_NEAR → RECOVER | 物体位移 >2cm 或掩码 IoU <0.7（非抓取中） | 更新 \(B_t\)，重算目标，重提示当前子目标 |
| 任意 → RECOVER | 进度回退 >0.3（拉链被拉开/盖子打开/物体被拿走） | 标记该步骤未完成，重做 |
| RECOVER → NORMAL | 进度恢复/子目标重新完成 | 继续脚本 |
| 脚本完成 → VERIFY_DONE | 所有 \(\hat p_i>0.9\) | 保持 0.5–1s 复核；若被撤销则回 RECOVER |

**让行策略**：不追求“人类离开再继续”之外的花哨交互；安全优先。若一直有人，保持安全位并等待，不硬做。

### 3.6 训练目标（多头单模型版）

\[
\mathcal L=\mathcal L_{\text{BC}}
+\lambda_p\mathcal L_{\text{prog}}
+\lambda_r\mathcal L_{\text{role}}
+\lambda_n\mathcal L_{\text{norm}}
+\lambda_v\mathcal L_{\text{rank}},
\]

默认 \(\lambda_p=0.2,\lambda_r=0.05,\lambda_n=0.05,\lambda_v=0.1\)。\(\mathcal L_{\text{BC}}\) 按基座而定（flow matching / 离散动作 CE）；\(\mathcal L_{\text{role}}\) 用角色嵌入与检测物体特征的 InfoNCE；\(\mathcal L_{\text{norm}}\) 用合成/规则标签的二分类；\(\mathcal L_{\text{rank}}\) 只训验证头。若采用独立小模型，则 BC 与辅助头解耦，训练更简单，但需在提交说明中处理“单模型”合规。

## 4. DemoForge：示范派生数据引擎

| 泛化轴 | 生成方法 | 动作是否重定向 | 主要用途 | 验收 |
|---|---|---|---|---|
| 位置 | 物体/目标 SE(3) 抖动：平移 ±5cm、旋转 ±15°；EE 目标乘同一变换 | 是 | 策略/进度/验证器 | 变换后轨迹可达、无碰撞 |
| 干扰物 | SAM2 分割任务物体，粘贴其他任务物体/背景；不遮挡任务物体 | 否 | 策略/进度 | VLM 判断任务物体仍可辨识 |
| 背景 | 桌面/背景 inpainting 或替换 | 否 | 策略/进度 | 无任务物体伪影 |
| 未见物体 | 掩码内外观替换（ControlNet/IP-Adapter）或 3D 资产替换；几何变化时重定向抓取/放置 | 部分 | 进度/验证器/角色绑定 | VLM 判断角色一致；真机小样本 |
| 人为干扰 | 合成人手/手臂；在示范中插入“移动物体/撤销步骤”，把后续示范动作按位移变换重定向；撤销则拼接“重做”片段 | 是 | 人机状态机/验证器/恢复策略 | 恢复轨迹可达；人工抽检 |
| 失败合成 | 最后一步平移/旋转近失配（1–5mm/1–5°）、抓空、放置偏移 | 是 | 验证器 ranking | 真机/仿真确认失败标签 |

**关键原则**：合成数据分层使用——位姿/背景/干扰物可用于策略微调；人手/未见物体/失败数据优先用于进度模型、验证器、角色绑定与状态机，不直接大规模做 BC，避免 sim-to-real 伪影把策略带偏。

## 5. 训练流程（6 周）

| 阶段 | 时间 | 内容 | 产出/门 |
|---|---|---|---|
| S0 脚本与标签 | 第 1 周 | 解析 32 个 `info.json`；VLM 生成脚本；人工核验；用谓词 + VLM 给 5 条/任务示范分段 | 32 个脚本；步骤标签 F1 ≥0.9（抓放）/≥0.8（关节） |
| S1 数据引擎 v1 | 第 1–2 周 | 位姿抖动、背景/干扰物替换；进度模型 v0 | 进度 ECE ≤0.05；合成样本人工抽检通过 |
| S2 基座微调 | 第 2–3 周 | UnifoLM-VLA-0/pi0.5 LoRA；32k 示范 + 位姿/背景/干扰物增强；进度条件 prompt | 留出集 BC loss/成功率不低于基座；无灾难遗忘 |
| S3 难任务与恢复 | 第 3–4 周 | 难任务上采样（插网线/开锁/字母/文具/药品/电池/拉链）；人手/撤销恢复数据 | 难任务离线/真机小样本 +5pp |
| S4 验证器与状态机 | 第 4–5 周 | 验证器 pairwise 训练/校准；人机状态机阈值；关键触发策略 | 排序准确率 ≥80%；验证器调用率 ≤30% |
| S5 集成与评测 | 第 5–6 周 | 本地 `run_server`/`run_client`；N 端口压测；真机 A/B；官方评测 | 延迟 p99 ≤200ms；成功率/步骤分消融达标 |

**基座选择**：首选 UnifoLM-VLA-0（与 G1 最匹配、已有 action chunking 与动力学辅助）；若权重/许可不可用，用 pi0.5 或 GR00T N1.5；若只能用 joint 控制，则用 IK 把 EE 目标转 joint，DemoForge 的位姿重定向在 EE 空间做完再转 joint。

## 6. 推理流程（伪代码）

```python
class NormVLAPolicy:
    def reset(self):
        self.script = load_script(current_task_id)      # 离线缓存
        self.progress = zeros(K)
        self.human_sm = HumanStateMachine()
        self.memory = RoleMemory()
        self.step = 0

    def get_action(self, obs):
        # 1. 角色绑定 + 进度（每步或每 2 步）
        roles = bind_roles(obs, self.script, self.memory)
        p, s, h = progress_model(obs, roles, self.script)
        self.progress = fuse(self.progress, p)

        # 2. 人机状态机
        human = detect_human(obs)
        undo = detect_progress_drop(self.progress)
        state = self.human_sm.update(human, undo, roles)
        if state == "YIELD":
            return safe_chunk(obs, retract=True)
        if state == "RECOVER":
            roles = rebind(obs, self.script)
            k = first_incomplete(self.progress)
            prompt = build_prompt(self.script, k, self.progress, human)
        else:
            k = first_incomplete(self.progress)
            prompt = build_prompt(self.script, k, self.progress, human)

        # 3. 基础动作块
        a0 = base_policy.sample(obs, prompt, seed=self.seed + self.step)

        # 4. 关键段验证器选块
        if critical(self.progress, k, human, self.script):
            cands = perturb_low_freq(a0, K=4)
            scores = [verifier(obs, roles, self.script, a) for a in [a0] + cands]
            a = [a0] + cands[argmax(scores)]
        else:
            a = a0

        # 5. 平滑、限幅、安全回退
        a = smooth_and_clip(a, obs)
        if not reachable(a):
            a = safe_chunk(obs, retract=False)

        self.step += 1
        return to_action_dict(a)
```

**Prompt 模板**（给支持文本条件的 VLA）：

```
[TASK] {observation.language}
[SCRIPT]
1. {g1} (weight {w1})
2. {g2} (weight {w2})
...
[PROGRESS] step1={p1:.2f}; step2={p2:.2f}; ...
[NEXT] step{k}: {gk}
[HUMAN] none | near | moved object | undid step {i}
[CONSTRAINT] {order/placement/human-safety constraints}
```

对不支持结构化 prompt 的基座，压成一段短文本前缀；不改变动作头。

## 7. 延迟与部署

| 模块 | 延迟（目标） | 说明 |
|---|---|---|
| 角色检测 + 人手检测 | 10–20ms | Grounding DINO/SAM2；可每 2–3 步异步跑 |
| 进度模型 | 3–5ms | 小视觉编码器 + 时序 Transformer |
| 基础 VLA（7B，4×224，FP16） | 60–90ms | LoRA；TensorRT/FlashAttention；共享后端 |
| 验证器（K=5） | 5–10ms | 仅关键段触发；调用率 ≤30% |
| 总 p50 | 90–120ms | chunk 0.3–0.5s；计算占空比 <40% |
| 总 p99 | ≤200ms | 超时返回安全保持块 |

**部署**：N 个端口共享一个推理后端；每个端口独立保存 `script/progress/human_sm/memory/timestamp`；请求带端口 ID 与观测时间戳；小窗口连续批处理（≤5ms）避免互相阻塞；输出动作做 shape/dtype/token 校验；`run_client.py` 全流程回归；N 端口并发压测。

**安全回退块**：保持当前 EE 位姿、夹爪状态、pivot 不变；若人类过近，向远离人类方向退 5cm；所有目标做关节限位/可达性检查；不输出 NaN/Inf/零向量。

## 8. 实验设计与判定门

| 编号 | 实验 | 目标 | 判定门 |
|---|---|---|---|
| E1 | 步骤标签质量 | 谓词 + VLM 标签 vs 人工抽检 | 抓放 F1 ≥0.90；关节/透明件 ≥0.80 |
| E2 | 进度模型校准 | ECE、成功率 AUC、步骤 MAE | ECE ≤0.05；AUC ≥0.85；步骤 MAE ≤0.15 |
| E3 | 验证器排序 | pairwise 准确率、top-1 相对 oracle 增益 | 准确率 ≥0.80；增益 ≥70% oracle |
| E4 | 消融（离线/真机小样本） | base / +script / +progress / +verifier / +human SM / full | full 成功率 ≥ base+5pp；步骤分 ≥ base+8pp |
| E5 | 人为干扰 | 脚本化 human_1/human_4：移动物体、撤销步骤 | 恢复后完成率 ≥50%；撤销后重做 ≥40%；base ≤15% |
| E6 | 未见物体 | 颜色/类型/缺失替换 | 角色绑定 ≥90%；成功率下降 ≤10pp |
| E7 | 难任务专项 | 插网线/开锁/字母/药品/电池/拉链 | 每项 +5pp，至少 4/6 达标 |
| E8 | 延迟与并发 | p50/p99、抖动、N 端口 | p99 ≤200ms；抖动 ≤30ms；N=3 稳定 |
| E9 | 官方评测 | 成功率、步骤分、时长 | 成功率 >30%、步骤分 >42（进入前三）；冲刺 35%/47% |
| E10 | 鲁棒性 | 检测器 dropout、遮挡、光照 | 性能优雅下降；无崩溃/无非法动作 |

**对照基线**：同基座纯 BC；同基座 + 进度 prompt；同基座 + 验证器但无规范/人机状态机；MolmoAct2/WALL-OSS 公开分数作为外部参照（注明是 teaser）。

## 9. 复杂度与资源

| 项 | 量 | 说明 |
|---|---|---|
| 基座 | 7B（LoRA 约 0.1B 可训） | FP16 推理约 14–16GB；N=3 共享后端或 3×24GB |
| 进度模型 | 30–60M | 3–5ms；可与基座共享视觉特征（多头版） |
| 验证器 | 20–50M | 5–10ms；只在关键段 |
| 训练数据 | 32k 示范 + 2–5× 合成（过滤后） | 合成分层使用，不全部进 BC |
| 训练算力 | 8×A100 × 2–3 天（基座 LoRA）+ 1×A100 × 2 天（辅助模型） | 不含数据引擎 CPU/GPU 开销 |
| 人力 | 2 人 × 6 周 | 1 人数据/训练，1 人系统/评测；脚本核验 1–2 天 |
| 存储 | 原始数据 + 特征/索引 | 4 相机视频较大；可离线抽帧/特征化 |

## 10. 风险与回退

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R1 | 进度标签噪声 | 多源谓词 + 软标签 + VLM 复核 + ECE 校准 | 关闭进度，只用成功/失败二分类 |
| R2 | 验证器真机选错 | pairwise + 集成 + 关键段触发 + 真机 A/B | 直接执行基础动作块 |
| R3 | 合成数据伪影 | 分层使用；人手/未见物体不直接做 BC | 只用位姿/背景/干扰物增强 |
| R4 | 人手误检 | 迟滞 + 跟踪一致性 + 置信度阈值 | 关闭让行，只保留撤销恢复 |
| R5 | 延迟超预算 | FP16/TensorRT + 降分辨率 + 异步 + 关键触发 | 纯基础策略 + 大 chunk |
| R6 | 基座仅 joint | IK 转换；DemoForge 在 EE 空间重定向后转 joint | 改 joint 控制 + 关节空间增强 |
| R7 | “单模型”审计 | 多头单模型优先；辅助模块写入提交说明 | 只保留多头版本 |
| R8 | 过拟合 teaser 榜单 | 以任务评分结构 + 真机留出集为准 | 忽略排名，按消融决策 |
| R9 | 长回合 compounding | 进度续做、不从头重来；让行/恢复快速 | 提前结束子目标，保步骤分 |

## 11. 与现有方案的差异

| 方案 | 核心 | 局限 | NORM-VLA 的差异 |
|---|---|---|---|
| MolmoAct2（榜首，teaser） | 强 VLA 动作模型 | 无公开证据显示显式评分步骤进度/撤销恢复 | 在其上包一层进度 + 验证 + 人机状态机；基座无关 |
| WALL-OSS-0.5 | 通用 VLA | 同上 | 同上；重点补最后一步/最后物体 |
| DreamZero | 世界模型 | 生成式预测重、延迟高 | 用轻量进度/验证器替代重世界模型；需要时离线蒸馏 ER-1/ER-Flow |
| DiVeR | 通用验证器 TTS | 不针对评分步骤、规范、人机撤销 | 步骤级 + 规范代价 + 恢复状态机；候选不全跑大模型 |
| HARP-Bench | 人类干扰评测 | 只评测不解决 | 用 human_1/human_4 注记构造恢复数据与状态机 |
| 纯 BC / ACT / pi0.5 | 模仿整段轨迹 | 不知道“还差哪一步”，失败后不会续做 | 进度条件化 + 收尾重试 |

## 12. 合规检查清单

- [ ] 一个 policy 类；`metadata` 字段完整；token 在 metadata 与每步 `meta.token` 中都正确。
- [ ] `control_space` 与动作键一致；`action_chunk_size` 与返回形状一致；无多余键。
- [ ] 4 相机 + 状态 + 语言按 `obs_delta_indices` 读取；图像 resize 与 metadata 一致。
- [ ] 每端口独立状态；`reset()` 清空进度/记忆/状态机/时间戳；无跨回合泄漏。
- [ ] N 个连续端口从 8765 起；并发压测；无互相阻塞。
- [ ] 无在线梯度更新；无外网调用；所有模型/检测器本地；确定性种子。
- [ ] 动作平滑、限幅、可达；无 NaN/Inf/零向量；超时安全保持。
- [ ] 延迟稳定；验证器触发率受控；动作统计无异常离群。
- [ ] 数据与权重许可合规；外部数据使用以参赛手册为准（手册待复核）。
- [ ] 若“单模型”严格审计：进度/验证头已并入同一 VLA 主干，或有明确的合规说明。

## 13. 结论

NORM-VLA 的核心不是“再做一个更大的 VLA”，而是把**示范中的评分步骤结构**变成可执行的在线状态：知道自己做到哪、还差哪一步、这一步是否值得重试、人类干扰后如何续做。它直接针对公开数据里最大的缺口（步骤分 39 vs 成功率 29.7），并且完全落在现有提交接口的能力范围内。最小可行版本只需 P-01 + P-02 + P-05（进度 + 脚本 + 人机状态机），验证器 P-04 作为增益项；即使验证器失败，也能回退到基础策略，风险可控。

**最值得先做的一件事**：用 5 条/任务示范 + `score_steps` 跑通步骤分段与进度模型，先在 8 个多物体/多步骤任务上验证“最后一步重试”能否把步骤分转成成功率。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# UniBot 世界挑战赛创新研究（灵感循环 · 示教学习 / 社会规范理解 / 预训练）

> 检索与核对日期：2026-12-06。来源：官网、挑战赛页、榜单 JSON、32 个任务 `info.json`、提交仓库、HF 数据集、Unitree UnifoLM 页面与相关论文。
>
> 重要校准：公开榜单 JSON 自标 `generated_from: gen_leaderboard.py`，榜单页仍显示“Coming Soon”，因此榜单数字是 teaser/占位数据，只能做方向性诊断；但它与“榜首 <30%”的前提一致，且任务难度排序与任务评分结构吻合，足以指导选题。参赛手册（飞书）需登录/JS，未能读取；规则细节暂以官网与提交仓库为准，待手册可读后复核。

## 0. 本轮结论（先给答案）

**不要把主要精力继续押在“更大的 VLA”或“更复杂的控制环”上。** 公开数据里最稳定的信号是：模型能完成大量中间步骤（榜首步骤分 39.0），却只有 29.7% 的回合真正成功；差距集中在“最后一个物体 / 最后一步 / 被人类打断后恢复”。因此本轮最值得做的是：

> **把 32k 示范转成与官方 `score_steps` 对齐的步骤级进度状态，用它在推理时驱动最后一子目标的重试、重规划与人为干扰恢复；社会规范作为可验证约束，预训练作为底座与语义先验。**

这条路线不改控制接口、不依赖力矩/1kHz、不需要在线成败反馈，和当前提交协议完全兼容，且能直接吃到榜单衡量指标的“步骤分—成功率”缺口。

## 1. 事实基线（F1–F10）

| 编号 | 已核实事实 | 来源 |
|---|---|---|
| F1 | 赛事为 UniBot World Challenge / UniBot-V1：32 项真实桌面任务、32000 条示范、169 小时，覆盖抓取、放置、双手协调；单模型多任务、真机规模化评测。 | https://unibot.unitree.com/ ，https://unibot.unitree.com/challenges.html |
| F2 | 公开榜单（teaser）8 个通用模型，成功率 20.5%–29.7%；榜首 MolmoAct2 `avg_success_rate=29.7`、`avg_step_score=39.0`、`avg_duration_sec=44.02`。 | https://unibot.unitree.com/leaderboard_data.json |
| F3 | 榜单 JSON 自标 `generated_from=gen_leaderboard.py`，页面仍为 Coming Soon；`specialist` 数组为空，当前展示的全是 `is_multitask=true`。 | 同上 |
| F4 | 32 个任务各有 `tasks_v2/<slug>/info.json`，含难度、中英描述、`score_steps`（0–100 加权）、`generalization`（`unseen_object_3`、`human_1_note`、`human_4_note`）与 5 条示范 episode/video 索引。 | https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json?v=2026-07 等 32 个 |
| F5 | 提交协议：一个 policy 类，`metadata` + `get_action(obs)` + `reset()`；`control_space` 为 `joint` 或 `ee`；`action_chunk_size>=1`；评测端从 8765 起连接 N 个连续端口；逐步记录延迟与动作内容并做可信性检查。 | https://github.com/unitreerobotics/unibot_submission |
| F6 | 观测：4 路相机（左右高位 + 左右腕）、左右臂各 7 关节、左右 EE 位姿 xyz+rpy、左右夹爪、15 维下半身、语言指令。动作：夹爪 + pivot(7) + 关节或 EE 位姿，均为目标位置序列。**没有力矩接口、没有 1kHz 环、没有回合内成功反馈。** | 同上 |
| F7 | 数据集：HF collection `unitreerobotics/unibot-v1-challenge-dataset`，按任务 LeRobot 数据集，单任务约 970–1530 episodes（约 1000），4 相机、30fps、640×480、parquet+video。 | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset |
| F8 | Unitree 现有基座：UnifoLM-VLA-0（Qwen2.5-VL-7B，约 340h 真机，离散动作 + action chunking + 前向/逆向动力学约束，单策略 12 类任务）；UnifoLM-WLA-1.0（6B 全身）；UnifoLM-ER-1/ER-Flow 世界模型。 | https://unigen-x.github.io/unifolm-vla.github.io/ |
| F9 | 相关证据：DiVeR 的验证器引导测试时扩展把 π0 32.2→38.1、π0.5 43.1→54.7，且验证器延迟约 0.001s；HARP-Bench 显示人类打断下 ACT 真机 interruption 成功率 0.00，碰撞占失败 22%–27%；OMAR 用多视图语义实例图做未见物体摆放。 | https://arxiv.org/html/2610.04933 ，https://arxiv.org/html/2611.11123 ，https://arxiv.org/html/2610.29761v1 |
| F10 | 旧清单中的 F16–F18（回合内成败反馈、1kHz 力矩/CBF、9/32 长尾<50 演示、元数据四属性）与真实接口和数据集冲突，本轮不再作为设计前提。 | 由 F5–F7 直接反证 |

### 1.1 任务评分结构（节选，全部 32 项已解析）

| 任务 | 难度 | `score_steps`（分） | 人为干扰注记（节选） | 未见物体注记 |
|---|---|---|---|---|
| T01 挂杯子 HangCup | Easy | 抓杯把 50；挂到标记位 50 | human_1 杯子向后；human_4 杯子向右 | 缺少红色杯子和塑料架子 |
| T02 水果收集 FruitCollection | Easy | 水果1 入篮 50；水果2 入篮 50 | human_1 水果向前；human_4 水果向右 | 缺少不同果篮 |
| T03 装娃娃 PackDoll | Easy | 所有娃娃入袋 50；袋子摆正 50 | human_1 娃娃向前；human_4 娃娃向右 | 缺少绿色和紫色娃娃 |
| T04 水果分类 FruitSorting | Easy | 水果1/2 各 30；水果3 40（按盘色） | human_1 橘色盘左移；human_4 梨右移 | 缺少其他款式盘子 |
| T05 拔网线 DisconnectEthernet | Hard | 夹住网口再夹线 50；拔出 50 | human_1 把网线另一头也插上；human_4 移动道具手握网口 | 缺少其他颜色短网线 |
| T06 颜色排列 ColorArrangement | Easy | 红最右 30；绿中间 30；黄最左 40 | human_1 绿块右移；human_4 红块前移 | 只有塑料积木 |
| T09 工具箱 ToolboxStorage | Hard | 2 个工具 25；全部工具 25；合盖 25；上锁 25 | human_1 胶带后移；human_4 胶带右移 | 无该字段 |
| T12 开锁 Unlock | Hard | 抓锁 30；拧钥匙 30；拨铁环 40 | human_1 锁左移；human_4 中途拿走 | 缺少一把绿色锁 |
| T16 叠毛巾 FoldTowel | Hard | 5 步各 20 | human_1/human_4 均会把叠好的毛巾翻开 | 无该字段 |
| T26 插网线 PlugInEthernet | Medium | 抓线 30；抓口 30；插入 40 | human_1 移开网线；human_4 移开插口 | 不同网线与端口 |
| T31 整理文具袋 OrganizePencilCase | Medium | 拉开拉链 30；放入全部文具 30；拉上 40 | 公开 JSON 无 `generalization` 字段 | 公开 JSON 无该字段 |

## 2. 榜单体检与瓶颈重定义

### 2.1 公开榜单（teaser）

| 排名 | 模型 | 用户 | 成功率 | 步骤分 | 平均时长 |
|---|---|---|---|---|---|
| 1 | MolmoAct2 | DexHacker | 29.7 | 39.0 | 44.02s |
| 2 | WALL-OSS-0.5 | Generalist Robotics | 28.5 | 38.9 | 43.74s |
| 3 | DreamZero | World Model Lab | 27.9 | 37.9 | 44.59s |
| 4 | Spirit-v1.5 | VLAGO | 25.9 | 34.4 | 45.19s |
| 5 | DM0 | Embodied AI Institute | 23.5 | 31.7 | 45.11s |
| 6 | PI-0.5 | RoboReasoner | 22.8 | 30.6 | 43.88s |
| 7 | GigaBrain-0 | xembody | 22.6 | 29.5 | 43.76s |
| 8 | GR00T N1.5 | Humanoid Dynamics | 20.5 | 28.1 | 44.71s |

### 2.2 五个可操作诊断

**D1（最重要的信号）：步骤分与成功率之间存在约 9 分的“最后一公里”缺口。** 榜首步骤分 39.0、成功率 29.7，差 9.3；8 个模型按公开 JSON 粗算，平均步骤分约 33.8、平均成功率约 25.2，差约 8.6。步骤分是评分点加权完成度，成功率要求整段任务完成——这说明模型不是“什么都不会”，而是**会做大部分中间步骤，却在最后一步/最后一个物体上失败**。直接优化动作精度收益有限；优化“完成判定 + 重试/恢复”更直接。

**D2：任务难度呈明显梯度，接触精密类最难。** 以榜首为例，最低的是拔网线 21.29、挑电池 23.46、开锁 23.52、摆相框 24.33、整理文具袋 24.95；最高的是颜色排列 37.32、整理工具 37.20、装娃娃 37.01、纸杯堆叠 35.28。跨模型粗算同样显示：插网线、开锁、字母拼写、整理文具、倒药品、挂杯、挑电池、拉拉链最难；叠杯、传送带分拣、纸杯堆叠、摆相框、装耳机最容易。难点集中在**插入/旋转/夹取薄件/多物体收尾**，不是纯语义理解。

**D3：多物体/多步骤任务的步骤分—成功率缺口最大。** 榜首在颜色排列（49.01 vs 37.32，差 11.69）、整理工具（48.85 vs 37.20，差 11.65）、装娃娃（48.60 vs 37.01，差 11.59）、纸杯堆叠（46.33 vs 35.28，差 11.05）、移除便签（44.32 vs 33.75，差 10.57）上缺口最大。这些任务共同点是：评分要求**所有物体都归位/所有步骤都完成**；模型很可能完成 2/3 或 3/4，然后停在最后一个。这正是“进度状态 + 收尾策略”能吃到的地方。

**D4：时长与失败 compounding。** 平均回合约 44s，难任务 50–65s（装娃娃 54.6s、颜色排列 55.8s、叠毛巾 52.4s、传送带 63.4s、装手机 58.0s、拉拉链 58.1s）。长回合里一次抓空/一次被人类移动物体，后面全错。恢复必须**快**：不能从头重做，要从当前进度续做。

**D5：评分点是天然的“任务状态机”。** 32 个任务都是 2–5 个评分点，权重 20/25/30/40/50；很多任务最后一步权重最高（30/30/40、25/25/25/25、20×5）。这意味着：**最后一个评分点既是最难的，也是分值最高的**。显式建模进度，天然对齐官方指标。

**D6：接口约束决定了“不能做什么”。** 只有 EE/关节目标位置，没有力矩、没有 1kHz、没有回合内成功/违例反馈；评测端记录每步延迟与动作统计。因此旧清单里的 CBF-QP、动量观测器、1kHz 关节环、E-Front 在线后验锦标赛都不可实现。能做的只有：**视觉/语言/本体感知的闭环、动作块选择、状态机、离线统计与缓存**。

## 3. 旧清单分诊（SC2M-5 / TEMPO-SCOPE → 本轮）

| 旧组件 | 判定 | 依据 | 本轮处理 |
|---|---|---|---|
| SCB-Sparse-Material 材料板、微专家、板内路由、层早退 | **剪枝/降级** | 没有证据表明 7B VLA 需要 12 个微专家；早退在远程 API 下收益不确定，增加实现风险 | 不做主线；最多作为 LoRA 混合的可选消融 |
| SL-Tour / E-Front 在线贝叶斯排行榜、Thompson/UCB 锦标赛 | **删除** | 评测期没有回合内成败/违例反馈，只有延迟与动作合法性；F16 不成立 | 改为离线用公开榜单做任务难度分层与数据采样，不做在线后验 |
| JOE / JIC / CBF-QP / 动量观测器 / 1kHz 关节环 | **删除** | 提交协议只接受位置目标，没有力矩接口、没有 1kHz、没有腕部 F/T | 控制层只做 EE/关节目标平滑、限幅、安全回退 |
| AFW+SRA 标注飞轮、成功率对齐 | **保留思想，改造** | 无人力做在线标注；但示范本身是成功轨迹，可离线派生步骤标签与重加权 | 改为“示范派生步骤标签 + 离线难度重加权”，不做在线飞轮 |
| Scene-Ont 场景本体 / 元数据四属性 | **改造** | 四属性未在公开元数据中证实；但任务确实可按接触/多物体/关节/动态/人干扰分族 | 改为“任务规范分类 + 脚本模板”，不声称 GMM/四属性 |
| 经验库检索 | **保留/改造** | 32k 示范适合检索；但不应在线写入低质量自生成回合 | 改为“示范检索做未见物体先验”，只读、按角色/脚本过滤 |
| 长尾任务 <50 演示、9/32 长尾 | **删除** | 实际每任务约 970–1530 episodes | 不再用长尾收缩；改为难任务上采样 |
| “排行榜是真实已发生成绩” | **降级** | JSON 标注 `generated_from=gen_leaderboard.py`，页面 Coming Soon | 只做方向性诊断；不据此宣称官方结论 |

一句话：**SC2M-5 的控制环与在线后验建立在错误前提上，必须砍掉；保留并改造“场景/任务分族、演示检索、离线统计”这些与真实接口兼容的部分。**

## 4. 灵感词交叉

### 4.1 示教学习：从“模仿动作”升级为“模仿评分步骤”

32k 示范不只是状态-动作对，它们还是**官方评分步骤的成功执行轨迹**。每条示范都隐含了：先抓什么、放到哪、什么时候算完成、完成后下一步是什么。平铺 BC 只学 \(p(a_t\mid o_t)\)，没有显式学“任务做到哪了”。我们把示范切成步骤级片段，训练一个**进度/成功模型**，让策略知道自己离成功还差哪个评分点；再把它用于：

- 训练时：进度条件化（prompt 里写“第 2 步未完成”），让同一策略可被重新调用执行某个子目标；
- 推理时：最后一步/最后一个物体未完成时，自动重试或重规划，而不是“做完一个就停”；
- 数据侧：用示范片段拼接生成“人类移动物体后继续做”“被撤销后重做”的恢复轨迹。

这是最贴合“示教学习”的切入点：**示范的价值不只是动作标签，更是步骤级任务结构。**

### 4.2 社会规范理解：把“规范”写成可验证的脚本与约束

“社会规范”在本赛里不是空泛概念，至少有三类可落地含义：

1. **人机安全规范**：不穿过人类手部工作区、人类靠近时减速/让行、抓取前等待、被人类移动物体后重新定位而不是硬做；
2. **任务秩序规范**：颜色顺序（红右/绿中/黄左）、从右到左（工具、餐盘）、全部归位、合盖/上锁/拉拉链、袋子摆正——这些是评分点，也是“做事的规矩”；
3. **物体照料规范**：稳定放置、不跌落、不倾洒、液体保持直立、薄件不过度挤压。

这些规范可以由预训练 VLM 离线生成结构化脚本（子目标、角色、顺序、约束、恢复策略），在线用开放词表检测绑定到当前物体；验证器在选动作时检查候选是否违反规范。这样“社会规范”变成了**可验证的代价项**，而不是一句 prompt。

### 4.3 预训练：rubric-conditioned 多任务预训练，而不是从零训基座

本赛不可能从零训一个 foundation model；正确用法是：

- 用 UnifoLM-VLA-0 / WLA / pi0.5 等预训练 VLA 作为动作底座；
- 用预训练 VLM（Qwen2.5-VL 等）做任务脚本、开放词表角色绑定、示范分段；
- 在 32k 官方示范上做 **rubric-conditioned 多任务微调**：动作 + 进度 + 角色 + 规范辅助头，让模型学会“按评分步骤做事”；
- 难任务上采样、位置/背景/干扰物增强，提高 5 个泛化轴的覆盖。

一句话：**预训练提供语义与动作先验，示范提供评分步骤结构，二者在“进度条件化策略”里合流。**

## 5. 创新点清单（P-01–P-08）

### P-01 DemoStep —— 示范派生的评分步骤进度模型

- **动机**：D1/D3/D5——榜首步骤分 39.0 但成功率 29.7，失败集中在最后子目标/最后一个物体；平铺 VLA 没有显式进度状态。
- **与现有方案差异**：不是再训一个 reward model，也不是只用 BC；从示范 + 官方 `score_steps` 自监督出“每个评分点是否完成”的任务状态估计器，并用它重提示、重试、恢复。
- **可行性**：32 个任务评分点明确；每任务约 1000 条成功示范；可用夹爪开合、物体进入目标区、拉链/盖子/锁关键点等谓词 + VLM 伪标签做分段；小模型（30–60M）足够。
- **所需资源**：1 人 × 1 周；1 GPU × 2 天；无额外标注人力（32 任务脚本人工核验 1–2 天）。
- **落地步骤**：解析 `info.json` → 示范分段/谓词标注 → 训练进度头 → 温度校准/ECE → 接入推理与重试逻辑。
- **风险**：标签噪声、视觉偏移、遮挡导致进度误判；用软标签 + 多源谓词 + VLM 复核 + 校准，失败回退到无进度基线。

### P-02 NormScript —— 规范脚本 + 开放词表角色绑定

- **动机**：语言指令很短，任务却含顺序/颜色/左右/收纳/人机规范；未见物体与人类干扰要求按“角色”而不是按“记忆中的外观”操作。
- **与现有方案差异**：不是端到端黑箱 VLA，也不是让 LLM 每一步自由规划；离线生成 32 个可审计的结构化脚本（子目标、角色、顺序、完成谓词、恢复策略），在线只做角色绑定与脚本推进。
- **可行性**：`info.json` 已给评分点和 human_1/human_4 注记；Qwen2.5-VL/GPT-4o 离线生成 32 个脚本；Grounding DINO + SAM2 本机推理；脚本可人工核验，错误可控。
- **所需资源**：1 人 × 1 周；1 GPU × 5 天（离线生成/校验）；在线检测 10–20ms。
- **落地步骤**：生成脚本 → 人工核验 32 项 → 建角色词表/空间关系模板 → 在线绑定 → 人类干扰后重绑定。
- **风险**：VLM 幻觉、检测错、角色歧义；用官方评分步骤硬约束 + 置信度门控 + 人工审核；检测失败回退到语言 + 单帧 VLM。

### P-03 DemoForge —— 反事实示范数据引擎（对准 5 个泛化轴）

- **动机**：官方测试含位置、干扰物、背景、未见物体、人为干扰；示范只有成功原场景，尤其缺人类干扰与未见物体；普通图像增强不改变动作，学不到恢复。
- **与现有方案差异**：不是只做像素增强或纯仿真；用 SE(3) 动作重定向、示范片段拼接、失败合成，生成**动作一致**的位姿/物体/人干扰/恢复数据。
- **可行性**：选 EE 控制后动作重定向容易（目标位姿乘变换）；SAM2/LaMa/MANO/开放词表检测可离线；分阶段上线，先做位姿/背景/干扰物，再做物体替换与人手合成。
- **所需资源**：2 人 × 2–3 周；1–2 GPU；主要成本是数据管线与验收。
- **落地步骤**：位姿抖动 → 背景/干扰物替换 → 人手合成 → 未见物体替换 → 失败/恢复拼接；每阶段用 VLM + 人工小样本验收。
- **风险**：合成不真实、动作无效、sim-to-real gap；合成数据主要用于进度/验证器/感知训练，不直接做大规模 BC；真机小样本复核后再决定是否进策略训练。

### P-04 VeriAct —— 决策关键的规范感知动作块验证器

- **动机**：最后一步/接触段是主要漏点；DiVeR 已证明验证器引导的测试时扩展有效（π0 32.2→38.1、π0.5 43.1→54.7），但需要评分点与规范感知、且延迟要低。
- **与现有方案差异**：不是通用 reward model，也不是对每个候选都跑一次 7B；验证器输入“当前进度 + 候选动作块”，预测进度增量、成功概率、规范代价、不确定度；候选由基础动作块的低频扰动生成，只在决策关键时触发。
- **可行性**：50M 级小模型，5–10ms；示范正样本 + 时序错位/动作扰动/跨任务负样本可训；用 pairwise ranking 避免需要反事实真值。
- **所需资源**：1 人 × 1 周；1 GPU × 1 天。
- **落地步骤**：候选生成 → 验证器训练/校准 → 关键触发策略 → 集成 → 真机 A/B。
- **风险**：reward hacking、OOD、延迟；集成 3 个头 + 只在候选分歧大/接触前用 + 保留基础策略回退；真机排序相关性门控。

### P-05 HumanLoop —— 人机干扰状态机与撤销恢复

- **动机**：`human_1`/`human_4` 是官方测试轴；HARP-Bench 显示人类打断下 ACT 真机 interruption 成功率 0.00；现有策略没有“被撤销后重做”的机制。
- **与现有方案差异**：不是被动反应式策略，而是显式状态机：NORMAL → HUMAN_NEAR → YIELD → RECOVER → VERIFY_DONE；维护已完成子目标记忆，检测进度回退（如拉链被拉开、盖子被打开、物体被拿走），然后重提示对应子目标。
- **可行性**：手/物体检测 + 变化检测 + 规则状态机；无需人体运动预测；任务 JSON 的 human 注记可直接构造测试场景。
- **所需资源**：1 人 × 1–2 周；0 GPU（检测器复用）。
- **落地步骤**：定义状态/阈值 → 检测人手与物体位移 → 让行策略 → 进度回退检测 → 子目标重提示 → 脚本化人测。
- **风险**：误检、延迟、让行过保守；迟滞 + 置信度门控 + 保守让行；最坏只损失时间，不损安全；回退基础策略。

### P-06 DemoRetrieve —— 面向未见物体的示范检索先验

- **动机**：未见物体变体要求快速适应；32k 示范可检索；微调来不及/易过拟合。
- **与现有方案差异**：不是简单 kNN 复制动作；以“脚本角色 + 视觉语义”为键检索示范片段，作为 in-context 先验/动作先验，并按相似度门控。
- **可行性**：DINOv2/CLIP + FAISS；本机 5ms；按角色过滤可显著降低错配。
- **所需资源**：1 人 × 3 天；1 GPU × 1 天。
- **落地步骤**：建索引 → 角色过滤检索 → 提示注入/动作先验 → 相似度门控 → 评测。
- **风险**：检索错配、OOD；只在高相似度时启用；失败回退到脚本 + 基础策略。

### P-07 RubricPretrain —— 评分步骤条件化的多任务预训练

- **动机**：32k 示范足以做多任务微调；平铺 BC 没学进度/角色/规范；预训练 VLM 的语义先验未被充分利用。
- **与现有方案差异**：不是从零训基座，也不是普通多任务 BC；在预训练 VLA 上加动作 + 进度 + 角色 + 规范辅助头，训练时把“当前进度/下一子目标”写进 prompt，得到可被重新调用的子目标条件策略。
- **可行性**：UnifoLM-VLA-0/pi0.5 底座；LoRA；辅助头小；32 任务标签可由 P-01 生成。
- **所需资源**：8×A100 × 2–3 天；1 人 × 2 周。
- **落地步骤**：标签生成 → 加辅助头 → 多任务预训练 → 消融 → 难任务微调。
- **风险**：负迁移、过拟合、辅助损失干扰动作；损失权重网格 + 留出集 + 回退纯 BC。

### P-08 DeadlineChunk —— 截止时间感知的动作块服务

- **动机**：远程评测逐步记录延迟与动作统计；N 端口并发；chunk 与观测延迟直接影响成功率与可信度。
- **与现有方案差异**：不是每步同步跑大模型；按 chunk 周期做异步推理、共享后端、每端口状态隔离、超时安全回退、确定性候选选择。
- **可行性**：纯工程；本地 `run_client.py` 可压测；容器内完成。
- **所需资源**：1 人 × 1 周；0 GPU。
- **落地步骤**：profile → 选 chunk 长度 → 异步/端口隔离 → 安全回退 → N 端口压测。
- **风险**：观测过期、队列延迟、并发互相阻塞；时间戳检查 + 零阶保持 + 安全回退 + 小窗口连续批处理。

## 6. 旗舰组合：NORM-VLA

**NORM-VLA = P-02 规范脚本 + P-01 进度模型 + P-04 验证器 + P-05 人机状态机；P-03/P-07 提供数据与训练，P-08 提供部署。**

选择理由：

1. **直接对准已测量的缺口**：D1/D3 说明最后一步/最后一个物体是主要漏点；进度模型 + 验证器 + 重试正好打这里。
2. **与接口完全兼容**：只输出 EE/关节目标块，不依赖力矩、1kHz、回合内成败反馈。
3. **三灵感词都落地**：示教学习 → 示范派生步骤标签与恢复轨迹；社会规范理解 → 脚本约束 + 人机状态机；预训练 → VLA/VLM 底座 + rubric-conditioned 微调。
4. **基座无关**：可以包在 MolmoAct2/WALL-OSS/UnifoLM-VLA-0/pi0.5 上；基座升级不被锁死。
5. **风险可控**：每个组件都有零等价回退（无脚本→原始指令；无进度→基础策略；无验证器→基础动作块；无人机状态机→基础策略）。

**不做的事**：不再做 1kHz 力矩/CBF、不做在线贝叶斯排行榜、不假设长尾<50 演示、不把 teaser 榜单当官方结论。

## 7. 风险与回退（旗舰层）

| 编号 | 风险 | 触发条件 | 缓解 | 回退 |
|---|---|---|---|---|
| R1 | 进度标签噪声大 | 遮挡/透明物体/关节件导致谓词错 | 软标签 + 多源谓词 + VLM 复核 + ECE 校准 | 只用成功/失败二分类；或关闭进度 |
| R2 | 验证器在真机上选错 | 合成负样本与真机分布错位 | pairwise ranking + 集成 + 只在关键段触发 | 直接执行基础动作块 |
| R3 | 合成数据不真实 | 人手/物体替换伪影明显 | 只用于验证器/感知；真机小样本复核 | 仅用位姿/背景增强 |
| R4 | 人手误检导致频繁让行 | 检测器把工具/阴影当手 | 迟滞 + 置信度阈值 + 跟踪一致性 | 关闭让行，只保留撤销恢复 |
| R5 | 延迟超预算 | 7B + 4 相机 + 验证器 | FP16/TensorRT + 降分辨率 + 关键触发 + 异步 | 降级为纯基础策略 + 大 chunk |
| R6 | 基座不可用/不兼容 EE | 只有 joint 权重 | 用 IK 转换；或改 joint 控制 | 换 pi0.5/GR00T/自训 ACT |
| R7 | 规则不允许辅助模型 | “单模型”严格审计 | 把进度/验证头并入同一 VLM 多头 | 纯多头单模型版本 |
| R8 | 过拟合 teaser 榜单 | 只盯排名 | 以任务评分结构与真机留出集为准 | 忽略榜单，按消融决策 |

## 8. 本轮最大风险

**一句话**：进度/验证器的标签与真机分布错位——离线分段与合成负样本可能教会验证器“看起来合理但真机不管用”的偏好；一旦它在关键接触段选错，反而把基础策略的成功率拉低。缓解是把验证器限制在“候选分歧大/接触前/最后一步”触发，保留基础策略回退，并用真机 A/B 的排序相关性而不是离线准确率做门控。

## 9. 最值得押注

**最值得押注：用 32k 示范自监督出与官方 `score_steps` 对齐的步骤级进度验证器，在推理时驱动最后子目标的重试/恢复——这是把榜首 39 分步骤分转成 30%+ 成功率的最短路径。**
<!-- IDEA:END -->
