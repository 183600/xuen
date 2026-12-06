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
# UB-V2-RL1 产物：SC2M-6（TEMPO-TWIN）完整算法设计

## 1. 算法名称
**TEMPO-TWIN**：Task-conditioned Early-exit Multi-task Policy Orchestration with **Twin**-calibrated priors and cloud **N**-port orchestration；发布名 **UB-V2**（我们系统第二个版本化交付；与赛事名 UniBot-V1 Challenge 的重名属巧合）。
谱系：
- 底盘（完全继承）：SCB-Sparse-Material 材料板稀疏主干、AFW+SRA 成功率对齐标注飞轮、LAX+CBF（本轮降级为 chunk 空间安全）、Scene-Ont 场景本体、E-Front 后验锦标赛。
- 替换：JIC/JOE（1kHz 阻抗环 + 观测器）→ **CHOBS**（观测侧滤波 + chunk 平滑/限幅/冻结帧），依据 F21（接口无扭矩通道）。
- 新增：**TwinGen**（孪生先验）、**CloudCopilot**（N 端口 + CloudLedger 池化 + WMA-Verify 异步验证 + 间歇重训）、**FewShotForge**（shot 制度制造 + 语言桥接检索）、**Pivot 全身头**。
- 降权保留：VLA 语言条件（升为默认基础设施）、Role Consistency（λ 默认 0）。

## 2. 核心思想（五句）
1. **单权重集服务 32 任务**不变；前向计算只做一件事且必须平稳（F19/F23：逐步调用、延迟被记录、动作统计规整性影响成绩可信度）；
2. **一切离线估计外包给经校准的数字孪生**：材料板组合、排行榜先验、少样本制度全部先在孪生里预评估，真机回合只用于校准（保真度门 ρ_k + 信任权重 τ_k + 接触富集排除名单），把 32k/169h 真实数据从"训练集"升级为"校准集"；
3. **一切在线校正外包给云**：E-Front 后验跨 N 个端口池化归因（R-T10 归因噪声 ÷N），冻结世界模型在云侧异步给候选 chunk 排序（推理期自 ensemble，零梯度），评测间歇增量训练进版本仓库、下一时段热切换；
4. **一切泛化外包给制度**：孪生按 n∈{0,5,10,20,50} 制造 shot + 资产替换，"未见物品"轴用语言桥接检索孪生语义库补足；episode 自记忆把本回合成功子轨迹变成 in-context 样例；
5. **每个新组件都有零等价回退**：关闭任一新件，系统行为恰好退回到 UniBot-V1 的已验证等价路径；评测前后参数 hash 审计一致（零梯度边界）。

## 3. 形式化定义

### 定义 0（观测-动作合约与部署决策 D）
每步交互：评测端发 obs，我方返回一个 chunk。可调部署变量
$$D = (\texttt{obs\_delta\_indices},\ \texttt{image\_resize},\ \texttt{action\_chunk\_size},\ \texttt{control\_space})$$
约束：只声明用得到的 key（F20：未声明即不下发）；图像下发前由评测端 resize（带宽控制点）；语言串为标量、偏移固定 [0]。**D 本身是被优化的对象**：延迟 $L(D)$、JPEG 有损下的检测精度、chunk 长度对闭环平滑度的影响，在孪生 + 本地 run_client 上联合预选（见 E21''）。默认 D：joint 控制空间（与数据集动作对齐，规避评测端 IK 未知失效）、chunk 8、左高/左腕/右腕 3 图 240×320、语言 + 双臂 + EE + 夹爪 + lower_body 叠帧 [-4,-2,0]。

### 定义 1（SCB-Sparse-Material-Lang：材料板稀疏主干，结构继承）
主干 $\phi$ 共 L=12 块，后 6 块注入 r=4 微专家池（M=12），参数零增。在线路由：$w_{\rm online} = \text{TopK}_2(\text{softmax}(W_g^{(S^{(i^\ast)})}[e_k;\bar\phi(o)]))$，上下文改为 $[e_k;\ l;\ \bar\phi(o)]$（l = 语言嵌入，F20）。板构建：离线目标 $\bar v(S;k) = \tau_k \bar v^{\rm twin}(S;k) + (1-\tau_k)\bar v^{\rm real}(S;k)$，分层验证（扰动轴 × 场景属性分位，≤12 层/任务，每层 ≥8 回合）不变；$\tau_k$ 由定义 5 给出。

### 定义 2（AFW+SRA：成功率对齐标注飞轮，完全继承）
三源监督 + 反事实重加权 + 成功率一致性正则不变；数据混合从"真实 ∪ 伪标签"扩为"真实 ∪ 伪标签 ∪ 孪生合成"（孪生权重按任务 τ_k 与资产域标记动态加权）。

### 定义 3（CloudLedger：E-Front 跨端口池化后验 + 孪生先验）
隐变量与共轭族不变（SR/Viol ~ Beta，Lat/Eng ~ Gauss，遗忘 γ=0.98、计数上限 200）。增量有两处：
(a) **跨端口池化归因**：N 个端口（F22）同时服务不同机器人，回合结束统一汇入云账本；Beta 后验精度累加 ⇒ 方差 ↓1/N，长尾组合的收敛时间约 ÷N：
$$a^{\rm pool}_{k,i} = \gamma a^{\rm pool}_{k,i} + \sum_{p=1}^{N} \mathbb 1[\text{port }p\text{ 完成了 }(k,i)\text{ 的回合成功}]$$
(b) **孪生先验刷新**（定义 5）：每次材料板刷新时，先验 $(\tilde v_{k,i}, \kappa)$ 由孪生预评估给出；评测间歇重标定 τ_k 后重刷。锦标赛决策（Thompson / 均值+UCB）、安全回退（违例后验 90% 上界）不变；**回合内全程零梯度、零参数变更**（F16 + 定义 11 审计）。

### 定义 4（Scene-Ont：场景本体与层次收缩，完全继承）
元数据四属性 GMM（K_s=6, BIC）→ 场景族；β/阈值/违例先验任务→场景收缩；场景头输出 $p(s\mid o,l)$（语言条件）。迟滞 + JOE 扰动证据融合中的 JOE 项替换为 CHOBS 新息证据 $P(\|\nu\|_{\rm norm}>\theta_\nu\mid s)$（观测侧新息，见定义 6）。

### 定义 5（TwinGen：数字孪生数据引擎与先验校准）【核心新增】
**孪生环境** $\mathcal M$：官方 Isaac Lab（unitree_sim_isaaclab：G1 资产 + dex 手 + sysid + 分层控制，F24）为后端，MuJoCo 为备选；渲染 4 路相机对齐 F20 观测合约（head_stereo×2 + wrist×2）。
**五轴参数化**（对应 5 泛化轴）：$\omega = (\omega_{\rm pos}, \omega_{\rm dis}, \omega_{\rm bg}, \omega_{\rm obj}, \omega_{\rm hum})$——初始位姿/目标散布、干扰物种类与密度、桌面材质与光照、物品资产库（含"未见过"语义名替换）、人类模型走过 + 外推力（用作 sysid 扰动源）。
**合成数据**：$\tau^{\rm twin}_{k,j} \sim \pi^{\rm mix}$，$\omega\sim p_\omega$，按任务脚本专家 + RL 教师混合采集，语言串与任务模板同步重生成；产出（图像历史、状态、动作 chunk、语言）四元组，直接进训练混合。
**Real2Sim 校准**（sysid）：从真实回合残差拟合接触摩擦、夹爪迟滞、环延迟、相机内外参偏离，更新 $\mathcal M$；每次评测间歇重跑。
**保真度门与信任权重**：在每任务的真实分层验证子集上，对候选组合算 sim 与 real 的两组指标，取 Spearman 秩相关
$$\rho_k = \rho\!\left(\mathrm{rank}(\hat v^{\rm twin}_{k,\cdot}),\ \mathrm{rank}(\hat v^{\rm real}_{k,\cdot})\right),\quad \tau_k = \mathbb 1[\rho_k\ge\rho_{\min}] \cdot \frac{n^{\rm real}_k}{n^{\rm real}_k + n^{\rm twin}_k},\ \ \rho_{\min}=0.8$$
接触富集任务清单 $\mathcal K^{\rm contact}$（FoldTowel/ZipUp/SyringeWaterTransfer/ArrangeTestTubes/… 由元数据 contact 占比 > 阈值自动入选）强制 $\tau_k=0$。
**产物三件套**：合成数据集 $\mathcal D^{\rm twin}$；材料板先验 $\bar v^{\rm twin}(S;k)$；离线组合 search 的廉价目标函数（省下的真机 GPU 回收到分层验证）。

### 定义 6（CHOBS：观测侧状态估计 + chunk 空间安全）【替换 JIC/JOE】
原 JIC 的 1kHz 阻抗环与 JOE 动量观测器因接口无扭矩通道而不可部署（F21）。CHOBS 保留其"先估计、再动作"的思想，换到我们真正拥有的两层：
(a) **观测侧 EKF/平滑**：对 FK 链 $x = \text{FK}(q_{\rm arm}, q_{\rm lower})$ 做低通/EKF（R 由编码器噪声 σ_q≈0.05° 经 J 传播，继承 F17），输出滤波末端位姿 $\hat x$、速度估计与新息 $\nu$；用于：双臂协同去抖、CBF 触发判据改用 $\hat x$、扰动证据（供定义 4 融合）。
(b) **chunk 空间安全与规整器**（贴合 F23）：每 chunk 输出前过 EMA 平滑 + 逐 tick 速度/加速度限幅（阈值 = 演示数据分位数 99.5%，命题 15）+ 夹爪开度单调滤波；若 $\|\nu\|_{\rm norm}>\theta_\nu$ 或 CHOBS 判定语言-场景不匹配（R-T14 兜底），输出**冻结帧 chunk**（保持当前位姿 + 缓收夹爪 + 中性 pivot）。
(c) **统计规整性指标**：$\sigma_{\Delta} = $ Var(动作一阶差分)、离群率 $r_{\rm out}$，每步上报云账本，作为版本门与 §6 合规的自证指标。

### 定义 7（WMA-Verify：云端世界模型 chunk 验证器）【核心新增】
**世界模型** $W$：以 UnifoLM-WMA-0-Base（F24）初始化，在 $\mathcal D^{\rm twin}\cup\mathcal D^{\rm real}$ 上续训预测下一段图像 + 关节状态；**权重全程冻结于评测期**。
**推理期自 ensemble**（同参数、不同采样）：策略头每步产出候选 $\{c_m\}_{m=1}^{M}$（M≤4：不同 temporal context / dropout 关闭下的抖动采样 / chunk 起点的分段偏移），云端异步给每个 $c_m$ 打分
$$u_W(c_m) = \underbrace{\Phi(\hat x_{t+H}^{\,(m)}, x_{\rm goal})}_{\text{目标接近度势}}\ -\ \lambda_r \underbrace{\mathrm{Risk}(\hat x_{t+H}^{(m)})}_{\text{预测接触/自碰/超程}},
$$
取 $c^\ast = \arg\max_m u_W$；当 $\max_m |u_W(c_m) - \mathrm{med}_m u_W| < \theta_{\rm div}$（候选分歧小）直接取主候选，跳过云端（省延迟）。
**规整保护**（R-T19）：最终输出 chunk 与主候选的每 tick 差异有上限（否则退回主候选）；WMA 只用于排序/否决，不生成新轨迹。零梯度、确定性 seed ⇒ 可复现（F16 合法性）。

### 定义 8（FewShotForge：少样本制度锻造）【核心新增】
(a) **shot 制度制造**：$\forall n\in\{0,5,10,20,50\}$，$\mathcal D^{\rm twin}$ 按任务+场景分层抽 n 集；$\omega_{\rm obj}$ 资产替换 ⇒ 制造"含未见物品的 n-shot"；元学习 $\kappa_s,\gamma_s$（上轮 Small-Shot）在这些制度上训练，得到 $n_{\rm meta} = \mathbb E[n_{\rm shot}\mid s(k), \omega_{\rm obj}]$。
(b) **语言桥接检索**：教师经验库扩为双库（真实 + 孪生），检索键 $[\phi(o)_{\rm tip};\ l_{\rm CLIP}]$；episode 指令给出任务语义（F20），未见物体名在孪生库命中同语义 episode ⇒ 取其动作统计作为 in-context 前缀（≤8 token）偏置动作头——绕开 CLIP 冻结的 OOD 死角（R-T14 的正面接法）。
(c) **episode 自记忆**：回合内由 CHOBS + 夹爪开度判定"成功子轨迹"（夹爪闭合且载荷抬升），即时入本轮记忆；同回合重试或二次抓取时检索，作为 in-context 参考（G1 无演示注入，此为免费 few-shot）。

### 定义 9（Pivot 全身头）
数据集含 pivot 7 维 $(\dot v_x,\dot v_y,\dot\theta_z,\ p_3,p_4,p_5,\ h)$ 与 base_command（F24）。模仿学习该头，输出残差 $\Delta$ pivot（默认中性 = 数据集中位）。启用门：可达性检查（臂 + 滤波末端 + 当前 pivot 下目标不可达）+ 任务 contact 占比 < 阈值；输出限幅（速度 ≤ 演示 95 分位），并叠加 CHOBS 平滑 → 满足规整性与安全（R-T21）。

### 定义 10（联合训练目标）
$$\mathcal L = \mathbb E[\cdot]_{\text{UF-V1 全项}} + \lambda_{\rm scene}\mathcal L_{\rm scene} + \lambda_{\rm vlal}\mathcal L_{\rm vla} + \lambda_{\rm fs}\mathcal L_{\rm fs}\;( + \lambda_{\rm role}\mathcal L_{\rm role},\ \lambda_{\rm role}\equiv 0\ \text{默认})$$
新增 $\mathcal L_{\rm fs}$ = 检索-动作一致性（检索到的 in-context 参考应与专家动作差的加权）+ shot 制度上的监督（n=0..50 统一 loss）。TwinGen/CloudLedger/CHOBS/WMA-Verify/FewShotForge 在**评测期零参数**（统计、滤波、检索、异步排序），训练期仅 FewShotForge 的 in-context 前缀（≤0.02M 参数）。

### 定义 11（部署拓扑与零梯度边界）
每端口一个轻量服务（状态隔离对象：历史缓冲、账本引用、CHOBS 状态、FewShotForge 记忆）→ 共享推理后端（F22 Approach 2：并发安全、reset 幂等）。云端三件套（CloudLedger 聚合、WMA-Verify 异步、TwinGen 校准/材料板刷新）跑在同账号云主机，与 venue 关键路径仅通过只读快照通信；关键路径零依赖云端可用性。**零梯度边界**：评测进程禁用 optimizer；参数集 hash 在评测前后一致；版本切换只在评测间歇发生（hash 门 + A/B 门）。

## 4. 算法步骤

### 训练阶段（离线，评测前）
```python
# T0 TwinGen 标定（新增）
clone/reuse unitree_sim_isaaclab(G1 + dex 手); align 4-camera obs to F20 合约
theta_phys = sysid_fit(real_episodes_32k, init_theta_phys)        # 接触摩擦/夹爪迟滞/环延迟
for k in 1..32:
    strata = build_strata(k, omega_axes, psi_quartiles)            # 分层不变
    sim_eval(S, k) for S in candidate_boards                      # 孪生预评估（GPU 并行）
    real_eval(S, k) on real strata (>=8 eps/层)                    # 真机分层验证（保留！）
    rho_k = spearman(rank(sim_eval), rank(real_eval))
    tau_k = (rho_k >= 0.8 and k not in K_contact) * n_real/(n_real+n_twin)
    board_prior[k] = tau_k * sim_eval + (1-tau_k) * real_eval      # 定义 5 融合
save TwinGen(twin_env, D_twin, K_contact, sysid_theta)

# T1 孪生数据生成（新增）
D_twin = twin_rollouts(env, task_scripts(all 32) + RL_teachers, omega~P_omega,
                       shots_per_task_family, asset_swap(=unseen), hum_disturb)

# T2 预训练 + 联合训练（同 UF-V1，数据混合扩为 real+pseudo+twin）
train: backbone + 微专家 + 场景头 + 语言条件 + 任务/pivot 头 + in-context 前缀(≤0.02M)
mix_twin_weight = f(tau_k)                                            # 不信任的任务孪生权重低

# T3 材料板/排行榜离线构建（同 UF-V1，先验来源换 TwinGen）
for k: bayes_search(obj=board_prior[k] - worst_stratum_penalty, constraints=...) -> P_k(8), B_k(4)

# T4 CloudLedger 初始化: Beta(a0=kappa*tau-weighted SR, b0), Viol/Gauss 同; save ledger
# T5 CHOBS 标定: EKF Q/R, EMA 系数, 限幅分位数 99.5, 新息阈值 theta_nu（真机回放）
# T6 WMA 续训: init WMA-0-Base -> continue-train on D_twin ∪ D_real; freeze; save
# T7 FewShotForge: 双库索引(FAISS), in-context 前缀, n_meta from meta-training
# T8 UB-V2 版本审计: params_hash == before? run_client 全过(ACTION REJECTED=0)?
#    p99 延迟/规整性基线记录; Approach2 共享后端 + N 端口隔离单测
```

### 推理阶段（每步：venue 关键路径 + 云侧异步）
```python
# === venue 关键路径 (确定性, 本地推理, 延迟平稳为硬约束) ===
def get_action(obs):                                  # obs 含 language(F20)
    l = clip_text_encoder(obs["language"])            # 冻结 CLIP (OOD 检测在其中)
    o_tilde = concat(obs, l)
    s_hat = scene_head(o_tilde); beta = shrink(ctx_head(o_tilde), beta_scene[s_hat])
    i_star = LEDGER_SNAPSHOT[k][?] tournament(beta, mode="deterministic"|"thompson")   # 只读快照
    w_prior, S_star = board[k][i_star]
    cands = [chunk_from_policy(o_tilde, ctx?) for ctx in candidate_contexts]           # M<=4
    cands = [chobs_smooth_safety(c) for c in cands]        # EMA + 限幅 + 冻结帧回退
    delta_pivot = pivot_head(o_tilde) if reach_fail(o_tilde, s_hat) else NEUTRAL_PIVOT
    chunk = finalize(cands[0], delta_pivot); emit(chunk)        # 主候选立即执行
    if max_u_spread(cands) > theta_div:
        submit_async_to_cloud(cands, obs, l, s_hat)      # 非阻塞: WMA 排序结果供下一步采用
    return chunk

# === 云侧慢路径 (异步, 可全部关闭) ===
def cloud_worker():
    for job in async_queue:                              # 1) WMA-Verify
        u = world_model_score(job.cands, fixed)          # 零梯度, 确定性 seed
        if best matches venue chunk: client_cache[k][port] = best (下一步采用) else 丢弃
    for (port, k, i, y, z, lat, eng) in episode_end_stream:   # 2) CloudLedger 池化
        LEDGER_GLOBAL[k][i].conjugate_update(y, z, lat, eng, gamma=0.98)  # 原子
        push_snapshot()                                   # venue 只读快照
    if inter_session_window():                           # 3) TwinGen 重标定 + 材料板刷新
        theta_phys = sysid_fit(new_real_episodes); tau_k = recalibrate()
        refresh(board_prior, LEDGER priors); save TwinGen version
```

### 评测间歇流水线（CloudTrainer）
```python
# 新真实回合 + 孪生新样本 -> 增量微调(小 lr, 冻结主干大部分) -> A/B 门(加权分不降) ->
# 版本仓库(hash 登记) -> 下一预约时段热切换; 失败则回滚上一 hash (R-T20)
```

## 5. 复杂度分析

| 项 | 量 | 说明 |
|---|---|---|
| 参数/显存 | 主干 P + ≈0.82M（含 pivot 头 0.02M + in-context 前缀 0.02M + 六头 + 场景头）；CLIP/WMA 冻结无梯度显存 | 单实例服务 32 任务（共享后端 + N 端口） |
| 训练 FLOPs | +3%（场景/语言）+ 孪生预训（一次性 40 GPU·h，可并行） | 数据混合按 τ_k 加权 |
| 离线评估 | 孪生预评估 ≈0.8 GPU·h/任务/200 迭代；真机分层验证保留 32×12×8 回合 | 真机 GPU·h 较上轮 -40%，换孪生预算 |
| venue 关键路径（正常） | 前向 + CHOBS + 锦标赛只读快照 + EMA/限幅 < 前代 +0.5ms；**异步提交零阻塞** | p99 平稳（版本门强制） |
| venue 关键路径（分歧触发） | 采用缓存云端 chunk = +0（已算好）；无缓存则主候选 +0 | 云端不可用也退回主候选 |
| 关节环 | **不存在于参赛者进程**（F21）→ CHOBS 运行在策略帧率，0.02ms | O(n) 滤波 |
| 云侧 | WMA 排序 M≤4 chunk ≈ 4×30ms（异步）；账本聚合 O(1) | 与关键路径解耦 |
| 带宽 | 3 图 240×320 JPEG q95 ≈ 90KB/帧/step；声明最小 key 集（F20） | 可由 D 联合优化 |

## 6. 正确性论证（命题 + 论证 + 实测门）

- **命题 12（孪生先验受控性）**：若 $\rho_k\ge\rho_{\min}$ 且分布偏移由五轴参数化 $p_\omega$ 覆盖（含资产替换），则孪生先验对被评估量的秩误差 ≤ $\epsilon(\rho_k, p_{\min})$ ⇒ 帕累托前沿选择误差受控；$\tau_k\to 0$ 时单调退回纯真机先验。实测门：E17''。
- **命题 13（CloudLedger 池化收敛）**：Beta 后验方差 ~ $1/(a+b)$，跨 N 端口池化使回合等效样本 ÷N ⇒ 达同样后验精度的收敛时间 ÷N；并发归因误差由每端口独立 episode 闭环隔离。实测门：E18'' 的账本部分（伪注入前沿偏置恢复曲线 ×2 加速）。
- **命题 14（WMA-Verify 有效性与安全）**：若 WMA 排序一致率 ≥ 1-δ（对真实 chunk 结果的验证集），则 top-1 选择期望损失 ≤ δ·span(u)；分歧门 θ_div 控制附加方差；冻结权重保证评测期不变 ⇒ 合法（F16）。
- **命题 15（CHOBS 不损可达性）**：限幅阈值取自演示分布 99.5 分位 ⇒ 演示内动作不被裁剪（保真）；EMA 相位延迟 <1 控制周期；冻结帧仅在检测异常时触发（发生率 <2%，均摊损失 ≤0.02ms 等效）。
- **命题 16（§6 合规性）**：EMA + 限幅单调降低动作一阶差分方差与离群率；关键路径无云端依赖 ⇒ 延迟方差下降；自证指标上线（规整性报表）。实测门：E21''。
- **命题 17（Few-shot 单调性）**：在制造制度下 SR(n) 学习曲线单调；n=0 时语言桥接检索相对无桥接基线 +≥5pp（语义替换资产）；n=5 时相对无元先验 +≥5pp。实测门：E19''。
- **命题 18（零梯度边界与可复现）**：所有在线件（CloudLedger/CHOBS/WMA-Verify/FewShotForge 记忆）为统计/滤波/检索；确定性模式下账本快照固定 ⇒ 决策确定；参数 hash 评测前后一致。实测门：E13''（继承）。

## 7. 实验设计（继承 + 新增，判定门）

| 编号 | 实验 | 目标 | 判定门 |
|---|---|---|---|
| E0''–E16'' | 继承 UF-V1 全套（场景头校准、飞轮、材料板、避障、SRA、锦标赛、刚度…） | 回归基线 | 各门继承；CBF/刚度项改为 chunk 空间度量 |
| E17'' | **TwinGen 保真度门**：先行校准 ρ_k 分布；τ_k=0.8/0.5/0 三档对比；接触富集任务强制 τ=0 | sim/real 秩相关；材料板选择重合率 | ρ_k≥0.8 任务上 τ=0.5 版加权分 ≥ 纯真机 +3%；接触任务 τ=0 与纯真机差 ≤1pp |
| E18'' | **CloudLedger 池化 + WMA-Verify**：N=3 并发；注入前沿偏置恢复速度；自 ensemble vs 单 chunk | 收敛时间；SR/步骤分；延迟 | 恢复 ≥90% oracle 分的时间 ÷≥2；候选分歧场景 SR +≥2pp；p99 不增 |
| E19'' | **FewShotForge**：n=0/5/10/20/50 曲线（含资产替换的"未见"桶） | 学习曲线；桥接增益 | 曲线单调；n=5 +≥5pp vs 无元先验；n=0 桥接 +≥5pp vs 无桥接 |
| E20'' | **孪生预训练收益**：twin-pretrain+real-finetune vs real-only（等真实数据） | 等效真实数据节省比 | 等效节省 ≥40% 真实回合；接触任务无退化 |
| E21'' | **接口合规与部署**：run_client 全过、ACTION REJECTED=0；p99/p99Δ 延迟；动作一阶差分方差、离群率；N=3 端口状态隔离；D 联合选优 | §6 可信度 + F19/F22 | REJECTED=0；隔离 0 泄漏；规整性优于 UF-V1 基线；D 选优后总分 ≥ 默认 D |
| E22'' | **端到端加权分**：UB-V2 vs UF-V1（r2 基线）vs 官方 UnifoLM-VLA-Base 参考 | 综合 | UB-V2 ≥ UF-V1 +4%；任一单指标回退 ≤1pp；官方参考实跑对照 |

## 8. 风险表与回退

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-T1–R-T16 | 继承（伪标签/双头/延迟模型/专家崩塌/CBF→chunk 限幅误伤/长尾/板过拟合/锦标赛开销/归因噪声/场景误分/VLA OOD/元超参/角色投影） | 各自继承；R-T14 加语言桥接；CBF 项以 E21'' chunk 度量 | 各自继承 |
| R-T17 | 孪生保真度缺口→先验系统性偏置（本轮最大） | ρ_k 门 ≥0.8；τ_k 单调；接触富集 τ=0；分层真实验证保留；E17'' | τ_k≡0 → UF-V1 |
| R-T18 | WMA 幻觉排序 | 分歧门；只否决明显不可行；中位数融合；冻结；E18'' | 关闭 WMA-Verify |
| R-T19 | §6 可信度（动作不规则/延迟抖动） | 关键路径本地确定性；异步件可关；规整性自证报表；版本门 | 单进程单 chunk 最小模式 |
| R-T20 | 间歇重训负迁移 | 版本 hash + A/B 门 + 回滚 | 回滚上一 hash |
| R-T21 | pivot 误用 | 默认中性；可达性门；限幅；低接触任务才启用；孪生预演 | 中性 pivot |
| R-T22 | N 端口状态污染 | 每端点上下文对象；reset 幂等；隔离单测 | Approach 1 独立进程 |

**零等价回退链**（最终形态）：TwinGen 关 → UF-V1 数据配方；ρ 门不过 → τ=0；WMA 关 → 单 chunk；CloudLedger 关 → 本地静态锦标赛；CHOBS 关 → 原始 chunk；pivot 门败 → 中性；FewShot 关 → 任务 ID 检索；重训败 → 回滚 hash。每一环都恰好是上一版的已验证行为。

## 9. 本轮最大风险与押注

**最大风险（R-T17）**：孪生保真度缺口——我们把离线评估从真机回合搬到仿真 rollout，等于把「验证集偏移」替换成「孪生偏移」；保真度门一旦被高估或接触富集任务漏出排除名单，材料板/排行榜先验会"自信地错"，而 E-Front 在线纠偏仍靠稀缺真实回合，可能耗尽评测预算。

**押注**：**经校准的数字孪生先验（TwinGen × ρ 门 × τ_k）**——用官方 Isaac Lab 孪生把 5 个泛化轴变成可管控变量，让 32k 真实 episode 从"训练数据"升级为"校准数据"；唯一同时缓解 B1/B2/B4/B5 且风险可随 τ_k 单调回退的切入点。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# UB-V2-RL1 参赛创新研究（灵感循环 · 仿真到现实 / 云端协同 / 少样本学习）· session r3 · 第 1 轮

**本轮随机灵感词**：仿真到现实、云端协同、少样本学习
**上一轮基础**（r2·第 4 轮，SC2M-5 / TEMPO-SCOPE / UniBot-V1）：材料板稀疏主干 + 场景分层验证、E-Front 在线层次贝叶斯排行榜、JIC-Null-F 滤波阻抗控制、Scene-Ont 场景本体 + JOE 观测器组，外加 VLA 语言条件 / Small-Shot 元学习 / Role Consistency 三大增强，配零等价回退链。本轮**不推倒重来**，但顺序变了：**先用官方接口事实做一次结构性修剪（把部署不了的组件降级、把浪费掉的接口能力补上），再按三个灵感词做增量**。理由：上轮把大量设计押在一个我们并未拥有控制权的 1kHz 伺服环上，而本轮核实（F21）表明接口只给我们观测→动作块。

## 0. 赛事核实增量 v6（2026-12-06 检索；F1–F15 继承自 r2）

| # | 本轮新增/复核事实 | 来源（检索日期） | 与本轮的关联 |
|---|---|---|---|
| F19 | 提交 = 单个 policy 类（`metadata` / `get_action(obs)` / `reset()`），由 `PolicyService` 经 websocket 服务（msgpack+NumPy 传输，相机帧 JPEG q95 压缩）；评测器**按步调用** `get_action`，逐步响应延迟被记录 | github.com/unitreerobotics/unibot_submission README §1/§5/§6、policy/web_policy.py（2026-12-06） | 确认远程 API 工程形态；延迟是显式记录量（接 F23） |
| F20 | 观测目录：cam_left/right_high + cam_left/right_wrist 各 480×640×3、双臂 7+7、双夹爪开度、EE 位姿 xyz+rpy（base 系）×2、lower_body 15、**`observation.language`：每回合唯一的自然语言指令（如 "move the block to the target position."）**；`obs_delta_indices` 同时决定"下发哪些 key"与时序叠帧；`image_resize` 由评测端发送前缩放 | 同上 README §2 | 语言条件 = 官方免费注入（上轮 VLA 由设想升格为事实）；带宽/分辨率成为显式部署决策变量 |
| F21 | 动作目录：`control_space ∈ {joint, ee}` 互斥；共用键 = 双夹爪指令 + **`action.pivot` [7]（下身/pivot 目标）**；joint = 双臂 7×2，ee = 双臂位姿 6×2；`action_chunk_size ≥ 1`，按序执行至下次调用 | 同上 README §3；example/example_env.py 校验逻辑 | **接口无扭矩/阻抗控制通道**——机器人伺服环在评测端，不在参赛者代码内 → 上轮 JIC/JOE 必须降级（§1） |
| F22 | N 台测试机随机顺序评测，须逐一暴露端口 8765..8765+N-1；Approach 1 = 每端口独立进程，Approach 2 = 共享模型+服务器转发（要求并发安全、逐端口状态隔离） | 同上 README §5 | "云端协同"的官方依据：多端口并发、状态隔离、共享后端 |
| F23 | §6 可信度条款：组委会结合**逐步响应延迟及其波动**、**返回动作的统计规律性**评估成绩可信度；要求延迟平稳、动作良构、无离群、无不规则交互模式 | 同上 README §6 | 动作平滑/统计规整性 = 排名相关变量；本轮 chunk 平滑器因此有直接收益，而非"锦上添花" |
| F24 | 官方生态（均 2026-12-06 检索）：数据集 HF collection "UniBot-V1 Challenge Dataset" = 32 个 G1_Dex1_* 任务集（LeRobot v3.0、30fps、head_stereo×2+wrist×2、动作含双臂 / 夹爪 5.5→0 / lower_body 15 / waist 3 / base_command 4 / pivot 7），每任务约 1.0k 集 ≈ 32k / 169h；官方模型 UnifoLM-VLA-Base（宣称单策略 12 类任务）/ UnifoLM-WMA-0 世界模型等；官方仿真 **unitree_sim_isaaclab**（robots/ 含 G1 系与 dex 手、**sysid 系统辨识**、layeredcontrol、dds，2026-12-03 仍在更新）+ unitree_mujoco | huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset；huggingface.co/unitreerobotics/UnifoLM-VLA-Base；github.com/unitreerobotics/unitree_sim_isaaclab（2026-12-06） | 「仿真到现实」的官方弹药齐备（含 sysid）；「世界模型」有官方初始化可改造成 chunk 验证器；数据集含 pivot/base 动作 → 全身动作可训练 |
| F25 | 排行榜/主页均显示 "Coming Soon"；规则文档（飞书 docx）JS 渲染、本轮无法二次抓取，F1–F15（32 任务 / 5 泛化轴 / 计分 / 评测频率等）按继承保留；**"榜首成功率 <30%" 无法核实，仅作规划假设** | unibot.unitree.com/leaderboard.html、/index.html；scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh（2026-12-06） | 无头部实证可抄 → 策略走第一性原理：接口事实 + 数据集 + 官方孪生 |

## 1. 结构性修剪（先做减法，再做加法）

| 上轮组件 | 修剪裁决 | 依据 | 保留什么 |
|---|---|---|---|
| JIC-Null-F 1kHz 关节阻抗环 + JOE 观测器组（EKF + 动量观测器） | **降级为 CHOBS**：观测侧状态估计 + chunk 空间平滑/限幅/安全冻结 | F21：接口无扭矩通道，伺服环在评测端；τ_cmd 不可观测 → 动量观测器失去物理基础 | EKF 思想（滤掉 FK/编码器噪声、新息监测扰动）整体保留，换到观测侧；CBF 从连续控制退化为 chunk 空间安全 |
| CBF 紧急态（h(x)<ε 触发） | 降级为 **chunk 安全预算**：每 chunk 速度/能量/夹爪限幅 + 冻结帧回退 | 同上 + F23（动作必须统计规整，硬切换=不规则模式） | 安全思想保留；实现从"控制器内强力矩注入"改为"动作块筛选" |
| VLA 语言条件 | **确立为默认条件**，从增强降为基础设施 | F20：语言每回合官方注入 | 上轮定义 9/10 全部保留，检索键补孪生库（见灵感 3） |
| 下身/pivot | 上轮基本未用 → **新增 pivot 预测头**（可达性门控的全身伸展） | F24：数据集提供 pivot 7 维与 base_command 4 维（vx,vy,angle_z,height） | 新组件 P-13'，默认中性、仅越界时启用（风险 R-T21） |
| Role Consistency | **降权保留**（软投影系数默认 0，仅当审计发现角色漂移时开启） | 上轮自报风险 R-T16（软投影与任务适配冲突）；F23 要求动作规整——一致性有助于规整性，但默认关闭更稳 | 损失项保留在目标函数里，λ_r 默认 0，作为可回退正则 |

一句话：**删掉跑在"想象的伺服环"里的控制器，把力气移到我们真正拥有的三层——观测合约、动作块、云端。**

## 2. 痛点继承与新瓶颈

| 瓶颈 | 继承自 | 本轮刻画 |
|---|---|---|
| B1'''' 静态离线前沿 vs 分布漂移 | 上轮最大风险转化 | 分裂为两个更具体的问题：**B5 孪生偏移**（若先验来自仿真，偏移从"验证集→测试"变成"孪生→真机"）与 **B6 接口偏移**（§6 延迟/动作规整度、并发端口、JPEG 有损图像，都是新的失效面） |
| B2'''' 长尾样本稀缺 | F18/F24 | 9/32 长尾任务每任务 ≈1.0k 集但可标注信号稀疏；孪生可无限制造 shot（灵感 3 直接接） |
| B3''' 原始传感状态 | F17/F20 | 保留：观测侧 EKF 仍然需要（FK 噪声 σ≈0.05°） |
| B4''' 监督稀缺 + 组合爆炸 | F24 | 32k/169h 对手工配方够、对泛化不够；孪生把"数据量"问题变成"保真度"问题 |
| **B5 新：孪生保真度缺口** | 灵感 1 自身 | contact 富集任务（FoldTowel / ZipUp / SyringeWaterTransfer / ArrangeTestTubes）仿真必然有偏 → 不可信先验比没有先验更危险 |
| **B6 新：接口与云端的工程瓶颈** | F19/F22/F23 | 逐步调用延迟、JPEG 有损、N 端口并发隔离、动作统计规整性——全部是可度量的排名相关量 |

## 3. 灵感词交叉分析（直觉 → 形式化雏形）

### 灵感 1「仿真到现实」→ TwinGen：经校准的数字孪生先验
**直觉**：上轮的帕累托搜索与排行榜先验全部建立在稀缺的真机验证回合上；而官方提供了仍在更新的 Isaac Lab 仿真环境（含 G1 机器人资产、dex 手、sysid、分层控制）。5 个泛化轴（位置/干扰物/背景/未见物品/人为干扰）恰好是孪生的参数化维度——孪生不能替代真机，但可以把"离线评估"从"抽 8 个回合"变成"抽 8000 个 rollout"，并把 32k 真实 episode 的角色从"训练数据"升级为"校准数据"。关键约束是 B5：**孪生数字必须经过校准才能进入先验**——用真机子集测 sim↔real 的秩相关作为每任务的信任权重，接触富集任务进排除名单。
**雏形**：孪生五轴 $\omega=(\omega_{\rm pos},\omega_{\rm dis},\omega_{\rm bg},\omega_{\rm obj},\omega_{\rm hum})$；离线指标 $\hat v^{\rm sim}_{k,i}(\omega)=$ 孪生 rollout 均值；先验融合 $\hat v^{(0)}_{k,i} = \tau_k \hat v^{\rm sim}_{k,i} + (1-\tau_k)\hat v^{\rm real}_{k,i}$，$\tau_k = \mathbb 1[\rho_k\ge\rho_{\min}]\cdot \frac{1}{1+n^{\rm real}_k/n^{\rm sim}_k}$；$\rho_k = \rho(\text{rank}(\hat v^{\rm sim}_{k,\cdot}), \text{rank}(\hat v^{\rm real}_{k,\cdot}))$。评测间歇用新真实回合重标定（sysid 残差拟合接触/摩擦/夹爪迟滞）。

### 灵感 2「云端协同」→ CloudCopilot：把一切非前向计算外包
**直觉**：官方 README 的 N 端口 + 记录延迟 + 可信度条款，实际上是在说"你的系统是一个分布式服务，而不只是一个模型"。据此把计算切成三条流水线：(a) **关键路径**（venue 侧/就近机房）：单权重前向 + chunk 平滑，延迟平稳是硬约束；(b) **云侧慢路径**：E-Front 后验跨 N 机池化归因（R-T10 的归因噪声直接除以 N）、孪生离线预评估在后台刷新材料板先验、WMA 世界模型异步给候选 chunk 排序（推理期自 ensemble，零梯度）；(c) **评测间歇流水线**：云侧增量训练 → 版本仓库 → 下一时段热切换。云端协同的全部收益都可以用"零等价回退"兜底：任何云端件失效，venue 路径退回上一版已验证行为。
**雏形**：账本池化 $\hat v_{k,i}^{(t+1)} = f(\hat v_{k,i}^{(t)}, \{(y_e,z_e,\ell_e)_{e\in \text{all ports}}\})$；异步 chunk 排序 $c^\ast = \arg\max_{c\in \text{cands}} u_W(c)$，$W$ 冻结；版本门 $=\{$params hash 审计、run_client 全过、p99 延迟回归 ≤ 旧版 +3ms$\}$。

### 灵感 3「少样本学习」→ FewShotForge：把泛化变成可训练的"制度"
**直觉**：泛化轴里的"未见物品"没有真机数据可依（定义上不可见），但孪生可以用资产库替换无限制造"5-shot 且含未见物体"的局面——少样本不是等模型自己灵光，而是把 shot 制度造出来。三条腿：(a) 孪生按 $n\in\{0,5,10,20,50\}$ 抽子集 + 资产替换，把学习曲线训练进模型（meta-learning 的 shot 先验上轮已有，本轮供给弹药）；(b) 语言桥接检索：episode 指令（F20）给出任务语义，未见物体名在孪生库中检索同语义 episode，作为 in-context 前缀偏置动作头——绕开 CLIP 冻结带来的 OOD 死角（R-T14 的正面回应）；(c) episode 自记忆：本回合成功子轨迹即时入记忆，重试时参考自己的成功样例。
**雏形**：$n_{\rm meta} = \mathbb E[n_{\rm shot}\mid s(k),\omega_{\rm obj}]$；检索键 $[\phi(o)_{\rm tip}; l_{\rm CLIP}]$ 跨孪生+真实双库；in-context 前缀 $\le 8$ token，参数计入 0.80M 预算内。

## 4. 统一命题（SC2M-6 / TEMPO-TWIN / UB-V2）

$$\boxed{\text{一个权重集服务 32 任务（单模型）}\ \xrightarrow[\ \text{TwinGen 孪生先验}\ ]{\ \text{AFW+SRA 真实监督}\ }\ \text{五头 + 语言条件主体}}$$
$$\xrightarrow{\ \text{CloudCopilot 池化后验 + WMA 验证（零梯度）}\ }\ \text{venue 侧确定性、平稳、规整的动作块流}\ \xrightarrow{\ \text{FewShotForge 制度}\ }\ \text{经校准的持续迭代单模型}}$$

四句话（对比 SC2M-5）：主干/材料板/E-Front/Scene-Ont/AFW+SRA 全部**保留**；**JIC/JOE 降级为 CHOBS（观测侧滤波 + chunk 平滑）**；**新增 TwinGen（孪生先验）/ CloudCopilot（N 端口 + 池化账本 + WMA 异步验证 + 间歇重训）/ FewShotForge（shot 制度制造 + 语言桥接）**；角色重定义：**Commander = 场景头 + 排行榜后验头 + 语言路由**，**Doctor = CHOBS chunk 安全**，**Teacher = 经验库（真实+孪生双库）+ FewShotForge**，**Mechanic = 动作头 + pivot 头 + chunk 平滑器**。发布名 UB-V2（我们系统的第二个版本化交付；注意与赛事名 "UniBot-V1 Challenge" 的重名仅为巧合）。

## 5. 组件设计（继承映射 + 本轮增量）

| 组件 | 动机 | 一句话设计 | 资源（增量） |
|---|---|---|---|
| P-01' 语言条件材料板主干 | F20/F24 | 主干 + 微专家 + 板内 Top-2 路由不变；语言嵌入作为路由上下文；板构建先验升级为"孪生预评估 + 真机分层验证" | 0.2 人周 + 孪生评估 GPU·40h（可并行） |
| P-07'' CloudLedger（E-Front 池化版） | B1''''、F22 | Beta/Gauss 共轭后验不变；增量 = 跨 N 端口回合池化归因 + 回合末原子写 + 孪生先验刷新 | 0.3 人周 + 0 GPU |
| P-08'' CHOBS（替换 JIC/JOE） | F21/F23 | 观测侧 EKF（FK 链滤波）+ 新息监测 + chunk 空间 EMA/限幅/冻结帧；统计规整性指标上报 | 0.2 人周 + 0.2 GPU·天 |
| P-11 TwinGen 孪生数据引擎（新） | B5、F24 | 官方 Isaac Lab 孪生（G1+dex 手）+ 五轴参数化 + 合成数据 + 离线预评估 + sysid 校准 + 接触富集排除名单 + 保真度门 | 1.0 人周 + 40 GPU·h（一次性）+ 每间歇 4 GPU·h |
| P-12 WMA-Verify（新） | B1''''、F24 | 冻结世界模型（WMA-0 初始化 + 孪生/真实数据续训）在云侧异步给候选 chunk 排序；分歧门控；中位数融合保规整 | 0.5 人周 + 8 GPU·h |
| P-13' Pivot 全身头（新） | F21/F24 | 从数据集 pivot/base 动作模仿学习；可达性检查失败时启用，默认中性 + 速度限幅 | 0.2 人周 + 0.5 GPU·天 |
| P-14 FewShotForge（新） | B2''''、灵感 3 | shot 制度制造（n=0/5/10/20/50 + 资产替换）+ 语言桥接双库检索 + episode 自记忆 + in-context 前缀 | 0.4 人周 + 4 GPU·h |
| Scene-Ont / Role Consistency | 继承/降权 | Scene-Ont 不变（场景收缩先验）；Role 一致性 λ 默认 0，作可回退正则 | ~0 |

**零等价回退链**（延长）：TwinGen 关闭 → 退回真实数据配方（=UniBot-V1 数据）；保真度门不过 → 孪生先验权重置 0；WMA-Verify 关闭 → 单 chunk（=UniBot-V1）；CloudLedger 失效 → 本地静态锦标赛（=TEMPO-RANK）；CHOBS 失效 → 原始 chunk；pivot 门失败 → 中性 pivot；FewShotForge 失效 → 任务 ID 检索（=TEMPO-SCOPE）；间歇重训负迁移 → 版本仓库回滚到上一 hash。

## 6. 风险表（继承 + 升级）

| 编号 | 继承 | 风险 | 缓解 | 回退 |
|---|---|---|---|---|
| R-T1–R-T9 | 继承 | 伪标签/双头漂移/延迟模型/专家崩塌/过保守/长尾/板过拟合/锦标赛开销/JIC 数值——JIC 数值项随组件降级而消失，CBF 过保守项替换为 chunk 限幅误伤 | 各自继承；规整性指标监控 | 各自继承 |
| R-T10 | 继承 | Thompson 探索成本 / 归因噪声 | CloudLedger 池化 + 不确定度门控 + UCB 确定性模式 | 后验均值贪心 |
| R-T11–R-T16 | 继承 | 场景误分 / 观测器失效 / 账本并发 / VLA OOD / 元超参负迁移 / 角色软投影冲突 | 继承（R-T14 缓解升级为 FewShotForge 语言桥接 + OOD 检测阈值退回任务 ID 条件） | 继承 |
| R-T17 | **新（本轮最大风险转化）** | **孪生保真度缺口 → 先验系统性偏置**：sim↔real 秩相关不足的任务上，孪生先验"自信地错"，材料板组合选错；上轮"验证集偏移"被替换为"孪生偏移"，且 E-Front 在线纠偏仍需真实回合 | 保真度门（ρ≥0.8 才启用）+ 每任务信任权重 + 接触富集排除名单 + 分层真实验证保留（每层≥8 回合）+ E17' 实测门 | τ_k=0 → 退回 UniBot-V1 真实配方 |
| R-T18 | **新** | WMA 幻觉排序：世界模型对接触/形变预测失真 → 错误优选/否决 chunk | 分歧门控（候选差异小则不启用）+ 只否决"明显不可行" + 中位数融合 + 冻结权重 + E18' 一致性门 | 关闭 WMA-Verify |
| R-T19 | **新** | §6 可信度条款：异步/ensemble/pivot 引入动作统计不规则、延迟抖动 → 成绩被标注"可信度低" | 关键路径全部本地确定；异步件可降级为 0；动作一阶差分方差监控 + 限幅；版本门含规整性回归 | 单进程单 chunk 最小模式 |
| R-T20 | **新** | 评测间歇重训负迁移（伪标签/新回合混入）→ 版本退化 | 版本仓库 + hash 审计 + A/B 门（加权分不低于现版才热切换）+ 始终保留上一版 | 回滚 hash |
| R-T21 | **新** | pivot 误用：基座被锁/重心不稳/kinematics 超程 → 机器倾倒或 REJECTED | 默认中性 + 可达性门 + 速度限幅 + 仅接触占比低的任务启用 + 离线在孪生里预演 | 中性 pivot |
| R-T22 | **新** | N 端口状态污染（共享后端跨回合泄漏） | 逐端点上下文对象 + 隔离单测 + reset 幂等 | Approach 1 独立进程 |

## 7. 本轮最大风险

**一句话**：孪生保真度缺口（R-T17）——我们把"离线评估"从真机回合搬到仿真 rollout，等于把上轮的「验证集偏移」替换为「孪生偏移」；若保真度门失效（ρ_k 被高估或接触富集任务漏出排除名单），材料板与排行榜先验会"自信地错"，而 E-Front 的在线纠偏仍然只能靠稀缺的真实回合，最终可能在错误的先验上耗尽评测预算。因此孪生不是"更多数据"的免费午餐，而是一个必须以 ρ_k 门控、以 τ_k 加权、以排除名单兜底的**受信任计算**。

【本轮押注】**最值得押注：经校准的数字孪生先验（TwinGen × 保真度门控）**——用官方 Isaac Lab 孪生把 5 个泛化轴变成可管控变量，让 32k 真实 episode 从"训练数据"升级为"校准数据"，材料板/排行榜先验近乎零成本刷新；这是唯一同时缓解 B1/B2/B4/B5 且风险可用 τ_k 单调回退的切入点。
<!-- IDEA:END -->
